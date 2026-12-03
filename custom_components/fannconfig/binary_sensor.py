"""Binary sensor platform for FANNconfig."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import FannDeviceState
from .const import DOMAIN
from .coordinator import FannConfigDataUpdateCoordinator


@dataclass(frozen=True, kw_only=True)
class FannBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describes a FANNconfig binary sensor."""

    is_on_fn: Callable[[FannDeviceState], bool]


BINARY_SENSOR_DESCRIPTIONS: tuple[FannBinarySensorEntityDescription, ...] = (
    FannBinarySensorEntityDescription(
        key="problem",
        name="Warning",
        device_class=BinarySensorDeviceClass.PROBLEM,
        is_on_fn=lambda dev: dev.is_warning,
    ),
    FannBinarySensorEntityDescription(
        key="changes_pending",
        name="Changes pending",
        device_class=BinarySensorDeviceClass.UPDATE,
        entity_category=EntityCategory.DIAGNOSTIC,
        is_on_fn=lambda dev: dev.is_pending,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FANNconfig binary sensor entities."""
    coordinator: FannConfigDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        FannBinarySensor(coordinator, dbid, desc)
        for dbid in coordinator.data
        for desc in BINARY_SENSOR_DESCRIPTIONS
    ]
    async_add_entities(entities)


class FannBinarySensor(
    CoordinatorEntity[FannConfigDataUpdateCoordinator], BinarySensorEntity
):
    """Binary sensor reflecting device warning and pending sync states."""

    entity_description: FannBinarySensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: FannConfigDataUpdateCoordinator,
        dbid: str,
        description: FannBinarySensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._dbid = dbid
        device = self._device
        self._attr_unique_id = f"fannconfig_{dbid}_{description.key}"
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
        """Return True if binary sensor condition is active."""
        return self.entity_description.is_on_fn(self._device)
