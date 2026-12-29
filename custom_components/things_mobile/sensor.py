"""Sensors for Things Mobile."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfInformation
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Sim
from .const import DOMAIN
from .coordinator import ThingsMobileConfigEntry, ThingsMobileCoordinator


@dataclass(frozen=True, kw_only=True)
class SimSensorDescription(SensorEntityDescription):
    """Describe a SIM sensor."""

    value_fn: Callable[[Sim], float | str | None]


def _data(key: str, value_fn, state_class: SensorStateClass) -> SimSensorDescription:
    return SimSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.MEGABYTES,
        state_class=state_class,
        suggested_display_precision=1,
        value_fn=value_fn,
    )


SIM_SENSORS = (
    _data("balance", lambda sim: sim.balance, SensorStateClass.MEASUREMENT),
    _data("daily", lambda sim: sim.daily, SensorStateClass.TOTAL_INCREASING),
    _data("monthly", lambda sim: sim.monthly, SensorStateClass.TOTAL_INCREASING),
    SimSensorDescription(
        key="status",
        translation_key="status",
        icon="mdi:sim",
        value_fn=lambda sim: sim.status,
    ),
    SimSensorDescription(
        key="last_connection",
        translation_key="last_connection",
        icon="mdi:clock-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda sim: sim.last_connection,
    ),
    SimSensorDescription(
        key="plan",
        translation_key="plan",
        icon="mdi:tag-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda sim: sim.plan,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ThingsMobileConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the account sensor and the sensors of each SIM."""
    coordinator = entry.runtime_data
    async_add_entities([CreditSensor(coordinator)])
    known: set[str] = set()

    @callback
    def add_new_sims() -> None:
        new = set(coordinator.data.sims) - known
        known.update(new)
        async_add_entities(
            SimSensor(coordinator, key, description)
            for key in sorted(new)
            for description in SIM_SENSORS
        )

    add_new_sims()
    entry.async_on_unload(coordinator.async_add_listener(add_new_sims))


class CreditSensor(CoordinatorEntity[ThingsMobileCoordinator], SensorEntity):
    """Account credit."""

    _attr_has_entity_name = True
    _attr_translation_key = "credit"
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_suggested_display_precision = 2

    def __init__(self, coordinator: ThingsMobileCoordinator) -> None:
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_credit"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Things Mobile",
            manufacturer="Things Mobile",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> float:
        """Return the credit."""
        return self.coordinator.data.credit

    @property
    def native_unit_of_measurement(self) -> str:
        """Return the currency."""
        return self.coordinator.data.currency


class SimSensor(CoordinatorEntity[ThingsMobileCoordinator], SensorEntity):
    """One value of one SIM."""

    _attr_has_entity_name = True
    entity_description: SimSensorDescription

    def __init__(
        self,
        coordinator: ThingsMobileCoordinator,
        key: str,
        description: SimSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._key = key
        sim = coordinator.data.sims[key]
        self._attr_unique_id = f"{key}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, key)},
            name=sim.name,
            manufacturer="Things Mobile",
            model=sim.type,
            serial_number=sim.iccid or None,
        )

    @property
    def available(self) -> bool:
        """Return False once the SIM has left the account."""
        return super().available and self._key in self.coordinator.data.sims

    @property
    def native_value(self) -> float | str | None:
        """Return the value."""
        return self.entity_description.value_fn(self.coordinator.data.sims[self._key])
