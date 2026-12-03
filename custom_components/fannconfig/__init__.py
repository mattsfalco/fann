"""The FANNconfig integration."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import FannConfigClient, FannConfigError
from .const import (
    ATTR_DBID,
    ATTR_HOURS,
    CONF_KEY,
    CONF_SERIAL,
    DOMAIN,
    HOURLY_DUTY_ALIASES,
    SERVICE_SET_HOURLY_SCHEDULE,
)
from .coordinator import FannConfigDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

FRONTEND_URL_BASE = f"/{DOMAIN}"
FRONTEND_FILENAME = "fannconfig-card.js"
FRONTEND_RESOURCE_URL = f"{FRONTEND_URL_BASE}/{FRONTEND_FILENAME}"

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SERVICE_SCHEDULE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_DBID): cv.string,
        vol.Required(ATTR_HOURS): dict,
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the bundled Lovelace custom card static path and resource."""
    frontend_dir = Path(__file__).parent / "frontend"
    card_path = frontend_dir / FRONTEND_FILENAME

    if card_path.is_file():
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    url_path=FRONTEND_RESOURCE_URL,
                    path=str(card_path),
                    cache_headers=False,
                )
            ]
        )
        await _async_register_lovelace_resource(hass, FRONTEND_RESOURCE_URL)

    return True


async def _async_register_lovelace_resource(hass: HomeAssistant, url: str) -> None:
    """Automatically add the bundled Lovelace card URL if Lovelace is in storage mode."""
    lovelace = hass.data.get("lovelace")
    if lovelace is None:
        return

    resources = getattr(lovelace, "resources", None)
    if resources is None or not hasattr(resources, "async_items"):
        return

    try:
        if not resources.loaded:
            await resources.async_load()
        for item in resources.async_items():
            if item.get("url") == url:
                return
        await resources.async_create_item({"res_type": "module", "url": url})
        _LOGGER.debug("Registered Lovelace resource: %s", url)
    except Exception:  # pylint: disable=broad-except
        _LOGGER.debug(
            "Could not auto-register Lovelace resource %s (YAML mode or not ready)",
            url,
        )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up FANNconfig from a config entry."""
    session = async_create_clientsession(hass)
    client = FannConfigClient(
        session=session,
        serial=entry.data[CONF_SERIAL],
        key=entry.data[CONF_KEY],
    )

    coordinator = FannConfigDataUpdateCoordinator(hass, client, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    _async_register_services(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            hass.services.async_remove(DOMAIN, SERVICE_SET_HOURLY_SCHEDULE)
    return unload_ok


def _async_register_services(hass: HomeAssistant) -> None:
    """Register domain-level services once."""
    if hass.services.has_service(DOMAIN, SERVICE_SET_HOURLY_SCHEDULE):
        return

    async def handle_set_hourly_schedule(call: ServiceCall) -> None:
        """Update one or more hourly schedule slots (s0..s23) on a FANN device."""
        target_dbid: str | None = call.data.get(ATTR_DBID)
        raw_hours: dict[Any, Any] = call.data[ATTR_HOURS]

        updates: dict[str, str] = {}
        for hour_key, duty_val in raw_hours.items():
            try:
                hour_int = int(hour_key)
            except (TypeError, ValueError) as err:
                raise HomeAssistantError(
                    f"Invalid hour key '{hour_key}': must be an integer 0..23"
                ) from err
            if not 0 <= hour_int <= 23:
                raise HomeAssistantError(
                    f"Hour {hour_int} out of range: must be between 0 and 23"
                )

            norm_duty = str(duty_val).strip().lower()
            code = HOURLY_DUTY_ALIASES.get(norm_duty)
            if not code:
                raise HomeAssistantError(
                    f"Invalid duty cycle '{duty_val}' for hour {hour_int}. "
                    "Use 'off', '15m', '30m', '45m', or 'on'."
                )
            updates[f"s{hour_int}"] = code

        coordinators: list[FannConfigDataUpdateCoordinator] = list(
            hass.data.get(DOMAIN, {}).values()
        )
        if not coordinators:
            raise HomeAssistantError("No FANNconfig integration instances loaded")

        matched = False
        for coordinator in coordinators:
            if not coordinator.data:
                continue
            for dbid in coordinator.data:
                if target_dbid is None or str(target_dbid) == str(dbid):
                    matched = True
                    try:
                        await coordinator.client.update_device_settings(dbid, updates)
                        await coordinator.async_request_refresh()
                    except FannConfigError as err:
                        raise HomeAssistantError(
                            f"Failed updating hourly schedule for {dbid}: {err}"
                        ) from err

        if not matched:
            raise HomeAssistantError(
                f"No FANNconfig device found matching dbid={target_dbid}"
            )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_HOURLY_SCHEDULE,
        handle_set_hourly_schedule,
        schema=SERVICE_SCHEDULE_SCHEMA,
    )
