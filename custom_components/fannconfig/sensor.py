"""Sensor platform for FANNconfig."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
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
class FannSensorEntityDescription(SensorEntityDescription):
    """Describes a FANNconfig diagnostic/status sensor."""

    value_fn: Callable[[FannDeviceState], str | None]


SENSOR_DESCRIPTIONS: tuple[FannSensorEntityDescription, ...] = (
    FannSensorEntityDescription(
        key="connection_status",
        name="Connection status",
        icon="mdi:wifi-check",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda dev: dev.connection,
    ),
    FannSensorEntityDescription(
        key="status_info",
        name="Status info",
        icon="mdi:information-outline",
        value_fn=lambda dev: dev.status_text,
    ),
    FannSensorEntityDescription(
        key="active_run_schedule",
        name="Active run schedule",
        icon="mdi:calendar-check",
        value_fn=lambda dev: dev.active_run_schedule,
    ),
    FannSensorEntityDescription(
        key="wifi_network",
        name="WiFi network",
        icon="mdi:wifi",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda dev: dev.wifi_network,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FANNconfig sensor entities."""
    coordinator: FannConfigDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        FannStatusSensor(coordinator, dbid, desc)
        for dbid in coordinator.data
        for desc in SENSOR_DESCRIPTIONS
    ]
    async_add_entities(entities)


class FannStatusSensor(
    CoordinatorEntity[FannConfigDataUpdateCoordinator], SensorEntity
):
    """Sensor reporting live status fields from dynamic.jsp."""

    entity_description: FannSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: FannConfigDataUpdateCoordinator,
        dbid: str,
        description: FannSensorEntityDescription,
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
    def native_value(self) -> str | None:
        """Return the sensor value."""
        return self.entity_description.value_fn(self._device)
