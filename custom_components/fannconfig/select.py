"""Select platform for FANNconfig settings."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import FannDeviceState
from .const import (
    ADVANCED_MODE_MAP,
    ADVANCED_MODE_REV,
    DELAY_START_MAP,
    DELAY_START_REV,
    DOMAIN,
    MAX_LIMIT_MAP,
    MAX_LIMIT_REV,
    MIN_LIMIT_MAP,
    MIN_LIMIT_REV,
    RUN_SCHEDULE_MAP,
    RUN_SCHEDULE_REV,
    RUNTIME_LIMIT_MAP,
    RUNTIME_LIMIT_REV,
    SOUND_MAP,
    SOUND_REV,
    TIME_ZONE_MAP,
    TIME_ZONE_REV,
)
from .coordinator import FannConfigDataUpdateCoordinator


@dataclass(frozen=True, kw_only=True)
class FannSelectEntityDescription(SelectEntityDescription):
    """Describes a FANNconfig select entity backed by a settings.jsp field."""

    param_key: str
    code_to_label: dict[str, str]
    label_to_code: dict[str, str]


SELECT_DESCRIPTIONS: tuple[FannSelectEntityDescription, ...] = (
    FannSelectEntityDescription(
        key="run_schedule",
        name="Run schedule",
        icon="mdi:calendar-clock",
        param_key="s35",
        options=list(RUN_SCHEDULE_REV.keys()),
        code_to_label=RUN_SCHEDULE_MAP,
        label_to_code=RUN_SCHEDULE_REV,
    ),
    FannSelectEntityDescription(
        key="advanced_mode",
        name="Advanced mode",
        icon="mdi:tune",
        entity_category=EntityCategory.CONFIG,
        param_key="s59",
        options=list(ADVANCED_MODE_REV.keys()),
        code_to_label=ADVANCED_MODE_MAP,
        label_to_code=ADVANCED_MODE_REV,
    ),
    FannSelectEntityDescription(
        key="sound",
        name="Sound",
        icon="mdi:volume-high",
        entity_category=EntityCategory.CONFIG,
        param_key="s55",
        options=list(SOUND_REV.keys()),
        code_to_label=SOUND_MAP,
        label_to_code=SOUND_REV,
    ),
    FannSelectEntityDescription(
        key="delay_start",
        name="Delay start",
        icon="mdi:timer-sand",
        entity_category=EntityCategory.CONFIG,
        param_key="s33",
        options=list(DELAY_START_REV.keys()),
        code_to_label=DELAY_START_MAP,
        label_to_code=DELAY_START_REV,
    ),
    FannSelectEntityDescription(
        key="min_limit",
        name="Min limit",
        icon="mdi:flash-outline",
        entity_category=EntityCategory.CONFIG,
        param_key="s24",
        options=list(MIN_LIMIT_REV.keys()),
        code_to_label=MIN_LIMIT_MAP,
        label_to_code=MIN_LIMIT_REV,
    ),
    FannSelectEntityDescription(
        key="max_limit",
        name="Max limit",
        icon="mdi:flash",
        entity_category=EntityCategory.CONFIG,
        param_key="s25",
        options=list(MAX_LIMIT_REV.keys()),
        code_to_label=MAX_LIMIT_MAP,
        label_to_code=MAX_LIMIT_REV,
    ),
    FannSelectEntityDescription(
        key="runtime_limit",
        name="Runtime limit",
        icon="mdi:clock-end",
        entity_category=EntityCategory.CONFIG,
        param_key="s34",
        options=list(RUNTIME_LIMIT_REV.keys()),
        code_to_label=RUNTIME_LIMIT_MAP,
        label_to_code=RUNTIME_LIMIT_REV,
    ),
    FannSelectEntityDescription(
        key="time_zone",
        name="Time zone",
        icon="mdi:map-clock",
        entity_category=EntityCategory.CONFIG,
        param_key="s54",
        options=list(TIME_ZONE_REV.keys()),
        code_to_label=TIME_ZONE_MAP,
        label_to_code=TIME_ZONE_REV,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FANNconfig select entities."""
    coordinator: FannConfigDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        FannSettingSelect(coordinator, dbid, desc)
        for dbid in coordinator.data
        for desc in SELECT_DESCRIPTIONS
    ]
    async_add_entities(entities)


class FannSettingSelect(
    CoordinatorEntity[FannConfigDataUpdateCoordinator], SelectEntity
):
    """Select entity representing a discrete configuration setting on settings.jsp."""

    entity_description: FannSelectEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: FannConfigDataUpdateCoordinator,
        dbid: str,
        description: FannSelectEntityDescription,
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
    def current_option(self) -> str | None:
        """Return the currently selected human-readable option."""
        raw_code = self._device.settings.get(self.entity_description.param_key)
        if raw_code is None:
            return None
        return self.entity_description.code_to_label.get(raw_code)

    async def async_select_option(self, option: str) -> None:
        """Update the setting on fannconfig.se via Read-Modify-Write POST."""
        code = self.entity_description.label_to_code[option]
        await self.coordinator.client.update_device_settings(
            self._dbid, {self.entity_description.param_key: code}
        )
        await self.coordinator.async_request_refresh()
