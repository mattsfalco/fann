"""Shared fixtures for the FANNconfig tests."""

from __future__ import annotations

from collections.abc import Collection, Generator
import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)
from yarl import URL

from custom_components.fannconfig.const import BASE_URL, DOMAIN, SETTINGS_FIELD_ORDER

DBID = "123456"
SERIAL = "B00000"
USER_INPUT = {"serial": "user@example.com", "key": "secret", "scan_interval": 60}

DEVICE_CARD = f"""
<div class="dynamiclistDevice">
  <div id="banner_im"><img alt='' src="static/img/bb5.svg"></div>
  <div class="dynamiclistDeviceNickname">{SERIAL}</div>
  <div class="dynamiclistDeviceConnect">Connected</div>
  <div class="dynamiclistDeviceStatus">Status ok</div>
  <div class="dynamiclistDeviceInfo">Run schedule:Standard</div>
  <input type="hidden" name="dbid" value="{DBID}">
  <img id='i_status_{DBID}' src="/static/img/green.svg">
  <img id='i_zzz_{DBID}' src='/static/img/onButton.svg'>
</div>
"""

WIFI_STATUS = (
    "<img id='wifi_Status_im' alt='' src='static/img/wifi_green.png'>"
    '<div id="wifiStatus"><div id="wifiStatus1">Connected to set network (1):</div>'
    '<div id="wifiStatus2"> HomeNet</div></div>'
)

LOGIN_PAGE = '<form action="/login.jsp"><input id="login_password_text"></form>'


HIDDEN_FIELDS = ("dbid", "ha", "isSave", "s38", "s39")


def settings_page(
    changes: dict[str, str | None] | None = None,
    unselected: Collection[str] = (),
) -> str:
    """Build a settings.jsp form with every field the site posts back.

    `changes` gives fields another value, or leaves them out with None. The
    selects in `unselected` have no selected option.
    """
    values: dict[str, str | None] = (
        dict.fromkeys(SETTINGS_FIELD_ORDER, "A")
        | {"dbid": DBID, "ha": "null", "isSave": "true", "s39": "J", "s34": "<"}
        | (changes or {})
    )
    inputs = "".join(
        f'<input type="hidden" name="{name}" value="{values[name]}">'
        for name in HIDDEN_FIELDS
        if values[name] is not None
    )
    # The selected option is not the first, like most settings on the site
    selects = "".join(
        f'<select name="{name}">'
        f'<option value="{"B" if value == "A" else "A"}"></option>'
        f'<option value="{value}"{"" if name in unselected else " selected"}></option>'
        "</select>"
        for name, value in values.items()
        if name not in HIDDEN_FIELDS and value is not None
    )
    return f'<form method="POST" action="settings.jsp">{inputs}{selects}</form>'


@pytest.fixture(autouse=True)
def _auto_enable_custom_integrations(
    enable_custom_integrations: None,
) -> None:
    """Load the integration from custom_components in every test."""


@pytest.fixture(autouse=True)
def _frontend_without_its_files(tmp_path: Path) -> Generator[None]:
    """Set up the frontend without the large package with the built files."""
    with patch(
        "homeassistant.components.frontend._frontend_root", return_value=tmp_path
    ):
        yield


async def _login_redirect(method: str, url: URL, data) -> AiohttpClientMockResponse:
    """Answer a login like the site does, by redirecting to the device list."""
    return AiohttpClientMockResponse(
        method, URL(f"{BASE_URL}/list.jsp"), text="<html>list</html>"
    )


def wifi_response(status: str = WIFI_STATUS) -> str:
    """Build the answer to a dynamic.jsp request for the Wi-Fi status."""
    return json.dumps(
        [
            {"id": "wifiDynamic", "data": status},
            {"id": "refreshButtonDiv", "data": ""},
        ]
    )


def mock_site(
    aioclient_mock: AiohttpClientMocker,
    device_card: str = DEVICE_CARD,
    wifi: dict[str, Any] | None = None,
    settings: str | None = None,
) -> None:
    """Mock a working fannconfig.se account with one device."""
    devices = json.dumps([{"id": "dynamiclist", "data": device_card}])
    aioclient_mock.post(f"{BASE_URL}/login.jsp", side_effect=_login_redirect)
    aioclient_mock.get(
        f"{BASE_URL}/dynamic.jsp",
        params={"type": "wifi", "dbid": DBID},
        **(wifi or {"text": wifi_response()}),
    )
    aioclient_mock.get(
        f"{BASE_URL}/dynamic.jsp", params={"type": "user"}, text=devices
    )
    aioclient_mock.get(
        f"{BASE_URL}/settings.jsp",
        text=settings_page() if settings is None else settings,
    )
    aioclient_mock.post(f"{BASE_URL}/settings.jsp", text="<html>saved</html>")
    aioclient_mock.get(f"{BASE_URL}/zzz.jsp", text="ok")


@pytest.fixture
def fann_site(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """Return a mocked, working fannconfig.se."""
    mock_site(aioclient_mock)
    return aioclient_mock


@pytest.fixture
async def entry(hass: HomeAssistant, fann_site: AiohttpClientMocker) -> MockConfigEntry:
    """Set up a config entry against the mocked site."""
    config_entry = MockConfigEntry(
        domain=DOMAIN, data=USER_INPUT, unique_id="user@example.com"
    )
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry
