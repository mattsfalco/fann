"""Base entity for FANNconfig."""

from __future__ import annotations

from collections.abc import Awaitable

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import FannConfigError, FannDeviceState
from .const import DOMAIN
from .coordinator import FannConfigDataUpdateCoordinator


class FannEntity(CoordinatorEntity[FannConfigDataUpdateCoordinator]):
    """Entity of one FANN device."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: FannConfigDataUpdateCoordinator, dbid: str, key: str
    ) -> None:
        super().__init__(coordinator)
        self._dbid = dbid
        device = self._device
        self._attr_unique_id = f"fannconfig_{dbid}_{key}"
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
    def available(self) -> bool:
        """Return False while the site leaves out the device."""
        return super().available and self._dbid in self.coordinator.data

    async def _async_change(self, request: Awaitable[object]) -> None:
        """Send a change to the site and read back the result."""
        try:
            await request
        except FannConfigError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="change_failed",
                translation_placeholders={
                    "device": self._device.name,
                    "error": str(err),
                },
            ) from err
        await self.coordinator.async_request_refresh()
