"""DataUpdateCoordinator for FANNconfig."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    FannConfigAuthError,
    FannConfigClient,
    FannConfigError,
    FannDeviceState,
)
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN, MIN_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class FannConfigDataUpdateCoordinator(
    DataUpdateCoordinator[dict[str, FannDeviceState]]
):
    """Coordinator polling live device status and settings from fannconfig.se."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        client: FannConfigClient,
        entry: ConfigEntry,
    ) -> None:
        self.client = client
        scan_seconds = entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            # Earlier versions allowed a shorter interval
            update_interval=timedelta(seconds=max(scan_seconds, MIN_SCAN_INTERVAL)),
        )

    async def _async_update_data(self) -> dict[str, FannDeviceState]:
        """Fetch dynamic status and settings for all account devices."""
        try:
            devices = await self.client.get_dynamic_devices()
            for dbid, device in devices.items():
                device.settings = await self.client.get_device_settings(dbid)
                device.wifi_network = await self.client.get_wifi_network(dbid)
            return devices
        except FannConfigAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except FannConfigError as err:
            raise UpdateFailed(f"Error communicating with FANNconfig: {err}") from err
