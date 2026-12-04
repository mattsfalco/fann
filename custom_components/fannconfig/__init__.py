"""The FANNconfig integration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components.frontend import add_extra_js_url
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

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

FRONTEND_FILENAME = "fannconfig-card.js"
FRONTEND_URL = f"/{DOMAIN}/{FRONTEND_FILENAME}"

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SERVICE_SCHEDULE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_DBID): cv.string,
        vol.Required(ATTR_HOURS): dict,
    }
)


def _error(key: str, **placeholders: object) -> HomeAssistantError:
    """Build an error that Home Assistant shows in the language of the user."""
    return HomeAssistantError(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders={
            name: str(value) for name, value in placeholders.items()
        },
    )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Make the bundled dashboard card available."""
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                url_path=FRONTEND_URL,
                path=str(Path(__file__).parent / "frontend" / FRONTEND_FILENAME),
                cache_headers=False,
            )
        ]
    )
    add_extra_js_url(hass, FRONTEND_URL)
    return True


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
                raise _error("invalid_hour", hour=hour_key) from err
            if not 0 <= hour_int <= 23:
                raise _error("invalid_hour", hour=hour_key)

            norm_duty = str(duty_val).strip().lower()
            code = HOURLY_DUTY_ALIASES.get(norm_duty)
            if not code:
                raise _error("invalid_duty_cycle", duty_cycle=duty_val, hour=hour_int)
            updates[f"s{hour_int}"] = code

        coordinators: list[FannConfigDataUpdateCoordinator] = list(
            hass.data.get(DOMAIN, {}).values()
        )
        if not coordinators:
            raise _error("not_set_up")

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
                        raise _error(
                            "schedule_failed",
                            device=coordinator.data[dbid].name,
                            error=err,
                        ) from err

        if not matched:
            raise _error("device_not_found", dbid=target_dbid)

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_HOURLY_SCHEDULE,
        handle_set_hourly_schedule,
        schema=SERVICE_SCHEDULE_SCHEMA,
    )
