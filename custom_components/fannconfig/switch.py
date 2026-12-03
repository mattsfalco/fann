"""Switch platform for FANNconfig (Sleep / Wake control via zzz.jsp)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import FannDeviceState
from .const import DOMAIN
from .coordinator import FannConfigDataUpdateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FANNconfig switch entities."""
    coordinator: FannConfigDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        FannSleepModeSwitch(coordinator, dbid) for dbid in coordinator.data
    ]
    async_add_entities(entities)


class FannSleepModeSwitch(
    CoordinatorEntity[FannConfigDataUpdateCoordinator], SwitchEntity
):
    """Switch representing device sleep mode (ON = sleeping / Zzz, OFF = awake)."""

    _attr_has_entity_name = True
    _attr_name = "Sleep mode"
    _attr_icon = "mdi:sleep"

    def __init__(
        self, coordinator: FannConfigDataUpdateCoordinator, dbid: str
    ) -> None:
        super().__init__(coordinator)
        self._dbid = dbid
        device = self._device
        self._attr_unique_id = f"fannconfig_{dbid}_sleep_mode"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, dbid)},
            name=device.name,
            manufacturer="FANN VA-teknik",
            model=device.model,
            serial_number=device.serial_number,
        )

    @property
    def _device(self) -> FannDeviceState:
        return self.coordinator.data[self._dbid]

    @property
    def is_on(self) -> bool:
        """Return True if device is currently in sleep mode."""
        return self._device.is_sleeping

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Put the device into sleep mode (GET /zzz.jsp?id=<dbid>&state=Z)."""
        await self.coordinator.client.set_sleep_state(self._dbid, sleep=True)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Wake the device up (GET /zzz.jsp?id=<dbid>&state=W)."""
        await self.coordinator.client.set_sleep_state(self._dbid, sleep=False)
        await self.coordinator.async_request_refresh()
