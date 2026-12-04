"""Switch platform for FANNconfig (Sleep / Wake control via zzz.jsp)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import FannConfigDataUpdateCoordinator
from .entity import FannEntity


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


class FannSleepModeSwitch(FannEntity, SwitchEntity):
    """Switch representing device sleep mode (ON = sleeping / Zzz, OFF = awake)."""

    _attr_translation_key = "sleep_mode"
    _attr_icon = "mdi:sleep"

    def __init__(
        self, coordinator: FannConfigDataUpdateCoordinator, dbid: str
    ) -> None:
        super().__init__(coordinator, dbid, "sleep_mode")

    @property
    def is_on(self) -> bool:
        """Return True if device is currently in sleep mode."""
        return self._device.is_sleeping

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Put the device into sleep mode (GET /zzz.jsp?id=<dbid>&state=Z)."""
        await self._async_change(
            self.coordinator.client.set_sleep_state(self._dbid, sleep=True)
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Wake the device up (GET /zzz.jsp?id=<dbid>&state=W)."""
        await self._async_change(
            self.coordinator.client.set_sleep_state(self._dbid, sleep=False)
        )
