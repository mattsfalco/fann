"""Async HTTP client for FANNconfig (fannconfig.se)."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import json
import logging
import re
from typing import Any

import aiohttp
from bs4 import BeautifulSoup

from .const import BASE_URL, SETTINGS_FIELD_ORDER

_LOGGER = logging.getLogger(__name__)

# The site shows the serial number, like B00000, until the user names the device.
# How long one can get is unknown, so there is no upper limit on the digits.
SERIAL_NUMBER = re.compile(r"[A-Za-z]{1,3}[0-9]{5,}")


class FannConfigError(Exception):
    """Base exception for FANNconfig client errors."""


class FannConfigAuthError(FannConfigError):
    """Raised when authentication with fannconfig.se fails."""


class FannConfigConnectionError(FannConfigError):
    """Raised when network communication with fannconfig.se fails."""


@dataclass
class FannDeviceState:
    """Represents combined live status and configuration for a FANN device."""

    dbid: str
    nickname: str
    model: str | None = None
    connection: str = "Unknown"
    status_text: str = "Unknown"
    active_run_schedule: str = "Unknown"
    status_icon: str = ""
    zzz_icon: str = ""
    is_sleeping: bool = False
    is_warning: bool = False
    is_pending: bool = False
    wifi_network: str | None = None
    settings: dict[str, str] = field(default_factory=dict)

    @property
    def name(self) -> str:
        """Return the device name, without the model when it is unknown."""
        product = f"FANN {self.model}" if self.model else "FANN"
        return f"{product} ({self.nickname})"

    @property
    def serial_number(self) -> str | None:
        """Return the serial number, unless the user gave the device another name."""
        return self.nickname if SERIAL_NUMBER.fullmatch(self.nickname) else None


class FannConfigClient:
    """Asynchronous client wrapping the fannconfig.se JSP web application."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        serial: str,
        key: str,
        base_url: str = BASE_URL,
    ) -> None:
        self._session = session
        self._serial = serial
        self._key = key
        self._base_url = base_url.rstrip("/")
        self._authenticated = False
        self._write_lock = asyncio.Lock()

    @staticmethod
    def _is_login_page(html: str, final_url: str) -> bool:
        """Return True if the response bounced back to the login screen."""
        if "login.jsp" in final_url:
            return True
        return 'id="login_password_text"' in html or 'action="/login.jsp"' in html

    async def login(self) -> None:
        """Authenticate with fannconfig.se and store the JSESSIONID cookie."""
        url = f"{self._base_url}/login.jsp"
        payload = {"serial": self._serial, "key": self._key}
        try:
            async with self._session.post(
                url,
                data=payload,
                allow_redirects=True,
                timeout=aiohttp.ClientTimeout(total=20),
            ) as resp:
                text = await resp.text()
                final_url = str(resp.url)
                if resp.status >= 400:
                    raise FannConfigConnectionError(
                        f"Login HTTP error {resp.status} from {url}"
                    )
                if self._is_login_page(text, final_url):
                    self._authenticated = False
                    raise FannConfigAuthError(
                        "Invalid FANNconfig serial/email or key/password"
                    )
                self._authenticated = True
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            self._authenticated = False
            raise FannConfigConnectionError(
                f"Network error during login to {url}: {err}"
            ) from err

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        data: list[tuple[str, str]] | dict[str, Any] | None = None,
        retry_auth: bool = True,
    ) -> str:
        """Execute an authenticated HTTP request with automatic session renewal."""
        if not self._authenticated:
            await self.login()

        url = f"{self._base_url}/{path.lstrip('/')}"
        try:
            async with self._session.request(
                method,
                url,
                params=params,
                data=data,
                allow_redirects=True,
                timeout=aiohttp.ClientTimeout(total=20),
            ) as resp:
                text = await resp.text()
                final_url = str(resp.url)
                if resp.status >= 400:
                    raise FannConfigConnectionError(
                        f"HTTP {resp.status} returned for {method} {url}"
                    )

                if self._is_login_page(text, final_url):
                    self._authenticated = False
                    if retry_auth:
                        _LOGGER.debug("Session expired; re-authenticating to fannconfig.se")
                        await self.login()
                        return await self._request(
                            method,
                            path,
                            params=params,
                            data=data,
                            retry_auth=False,
                        )
                    raise FannConfigAuthError("Re-authentication failed for fannconfig.se")

                return text
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise FannConfigConnectionError(
                f"Network error requesting {method} {url}: {err}"
            ) from err

    async def get_dynamic_devices(self) -> dict[str, FannDeviceState]:
        """Fetch and parse live device status fragments from dynamic.jsp."""
        raw = await self._request(
            "GET",
            "/dynamic.jsp",
            params={"dbid": "null", "ha": "null", "type": "user", "hash": "null"},
        )
        try:
            fragments = json.loads(raw)
        except json.JSONDecodeError as err:
            raise FannConfigError(
                f"Unexpected non-JSON response from dynamic.jsp: {raw[:200]}"
            ) from err

        devices: dict[str, FannDeviceState] = {}
        for item in fragments:
            if item.get("id") != "dynamiclist":
                continue
            html_fragment = item.get("data", "")
            soup = BeautifulSoup(html_fragment, "html.parser")
            for card in soup.select(".dynamiclistDevice"):
                dbid_input = card.select_one('input[name="dbid"]')
                if not dbid_input or not dbid_input.get("value"):
                    continue
                dbid = str(dbid_input["value"]).strip()

                nickname_el = card.select_one(".dynamiclistDeviceNickname")
                nickname = nickname_el.get_text(strip=True) if nickname_el else ""

                model = None
                banner_img = card.select_one("#banner_im img")
                if banner_img and banner_img.get("src"):
                    match = re.search(r"/([a-zA-Z0-9_-]+)\.svg$", banner_img["src"])
                    if match:
                        model = match.group(1).upper()

                conn_el = card.select_one(".dynamiclistDeviceConnect")
                connection = conn_el.get_text(strip=True) if conn_el else "Unknown"

                status_el = card.select_one(".dynamiclistDeviceStatus")
                status_text = status_el.get_text(strip=True) if status_el else "Unknown"

                info_el = card.select_one(".dynamiclistDeviceInfo")
                active_schedule = "Unknown"
                if info_el:
                    info_txt = info_el.get_text(strip=True)
                    active_schedule = re.sub(
                        r"^Run schedule:\s*", "", info_txt, flags=re.IGNORECASE
                    )

                status_img = card.select_one(f"#i_status_{dbid}")
                status_icon = str(status_img.get("src", "")) if status_img else ""

                zzz_img = card.select_one(f"#i_zzz_{dbid}")
                zzz_icon = str(zzz_img.get("src", "")) if zzz_img else ""

                is_sleeping = "greenZ.svg" in status_icon or "zzz" in zzz_icon.lower()
                is_warning = "red.svg" in status_icon
                is_pending = (
                    "yellow.svg" in status_icon
                    or "changes pending" in status_text.lower()
                )

                devices[dbid] = FannDeviceState(
                    dbid=dbid,
                    nickname=nickname or dbid,
                    model=model,
                    connection=connection,
                    status_text=status_text,
                    active_run_schedule=active_schedule,
                    status_icon=status_icon,
                    zzz_icon=zzz_icon,
                    is_sleeping=is_sleeping,
                    is_warning=is_warning,
                    is_pending=is_pending,
                )

        return devices

    async def get_wifi_network(self, dbid: str) -> str | None:
        """Return the name of the Wi-Fi network the device is connected to.

        The network is only nice to have, so anything but a rejected login gives None.
        """
        try:
            raw = await self._request(
                "GET",
                "/dynamic.jsp",
                params={"dbid": dbid, "ha": "null", "type": "wifi", "hash": "0"},
            )
            fragments = {item["id"]: item["data"] for item in json.loads(raw)}
        except FannConfigAuthError:
            raise
        except (FannConfigError, ValueError, TypeError, KeyError) as err:
            _LOGGER.debug("Could not read the Wi-Fi network of %s: %s", dbid, err)
            return None

        soup = BeautifulSoup(fragments.get("wifiDynamic") or "", "html.parser")
        status = soup.select_one("#wifiStatus1")
        network = soup.select_one("#wifiStatus2")
        if not status or not network:
            return None
        # For example "Connected to set network (1):"
        if not status.get_text(strip=True).lower().startswith("connected"):
            return None
        return network.get_text(strip=True) or None

    async def get_device_settings(self, dbid: str) -> dict[str, str]:
        """Fetch and parse all form inputs and selects from settings.jsp.

        Only values the page shows are returned. A setting the page leaves out,
        or a select without a selected option, is missing from the result.
        """
        html = await self._request(
            "GET",
            "/settings.jsp",
            params={"dbid": dbid, "ha": "NULL"},
        )
        soup = BeautifulSoup(html, "html.parser")
        form = soup.select_one('form[action="settings.jsp"]')
        if not form:
            raise FannConfigError(f"Settings form not found for device dbid={dbid}")

        settings: dict[str, str] = {}

        for inp in form.select("input[name]"):
            name = str(inp.get("name", "")).strip()
            if name:
                settings[name] = str(inp.get("value", ""))

        for sel in form.select("select[name]"):
            name = str(sel.get("name", "")).strip()
            if not name:
                continue
            selected_opt = sel.select_one("option[selected]")
            if selected_opt is None or selected_opt.get("value") is None:
                # Unknown, so it is never sent back
                continue
            val = str(selected_opt["value"])
            # Normalize raw HTML '<' quirk for s34 ('Off' == 'A')
            if name == "s34" and val == "<":
                val = "A"
            settings[name] = val

        # Not device settings, but how the site knows what to save
        settings["dbid"] = str(dbid)
        settings.setdefault("ha", "null")
        settings["isSave"] = "true"
        return settings

    async def set_sleep_state(self, dbid: str, sleep: bool) -> None:
        """Put device to sleep (state=Z) or wake it up (state=W) via zzz.jsp."""
        state_code = "Z" if sleep else "W"
        async with self._write_lock:
            await self._request(
                "GET",
                "/zzz.jsp",
                params={"id": dbid, "state": state_code},
            )

    async def update_device_settings(
        self, dbid: str, updates: dict[str, str]
    ) -> dict[str, str]:
        """Perform a safe Read-Modify-Write update on settings.jsp.

        The site overwrites every setting with what is posted, so the write is
        refused when the page did not show all of them.
        """
        async with self._write_lock:
            current = await self.get_device_settings(dbid)
            missing = [key for key in SETTINGS_FIELD_ORDER if key not in current]
            if missing:
                raise FannConfigError(
                    "fannconfig.se did not show the current value of "
                    f"{', '.join(missing)}, so nothing was saved"
                )
            merged = {**current, **updates}
            merged["dbid"] = str(dbid)
            merged["ha"] = merged.get("ha") or "null"
            merged["isSave"] = "true"

            if merged.get("s34") == "<":
                merged["s34"] = "A"

            ordered_payload = [(key, str(merged[key])) for key in SETTINGS_FIELD_ORDER]
            ordered_payload += [
                (key, str(val))
                for key, val in merged.items()
                if key not in SETTINGS_FIELD_ORDER
            ]

            await self._request("POST", "/settings.jsp", data=ordered_payload)
            return merged
