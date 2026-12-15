"""Sensors: traffic (aircraft.json), radio (stats.json) and PiAware's health (status.json)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS,
    EntityCategory,
    UnitOfLength,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import STATUS_COLORS, STATUS_COMPONENTS
from .coordinator import AircraftData, PiAwareConfigEntry, PiAwareCoordinator, StatsData, StatusData
from .entity import PiAwareEntity

PARALLEL_UPDATES = 0

DBFS = "dBFS"
MESSAGES_PER_SECOND = "msg/s"
PER_MINUTE = "/min"

type Value = float | int | str | datetime | None


@dataclass(frozen=True, kw_only=True)
class PiAwareSensorDescription[T](SensorEntityDescription):
    """A sensor read from one file's data."""

    value_fn: Callable[[T], Value]
    attr_fn: Callable[[T], dict[str, Any] | None] = lambda _data: None


AIRCRAFT_SENSORS: tuple[PiAwareSensorDescription[AircraftData], ...] = (
    PiAwareSensorDescription(
        key="aircraft",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.count,
    ),
    PiAwareSensorDescription(
        key="aircraft_with_position",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.with_position,
    ),
    PiAwareSensorDescription(
        key="aircraft_mlat",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.mlat,
    ),
    PiAwareSensorDescription(
        key="aircraft_tisb",
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.tisb,
    ),
    PiAwareSensorDescription(
        key="max_range",
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        suggested_display_precision=1,
        value_fn=lambda d: d.max_range_km,
    ),
    PiAwareSensorDescription(
        key="nearest_aircraft",
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        suggested_display_precision=1,
        value_fn=lambda d: d.nearest["distance_km"] if d.nearest else None,
        attr_fn=lambda d: d.nearest,
    ),
    PiAwareSensorDescription(
        key="messages_total",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.total_messages,
    ),
)

STATS_SENSORS: tuple[PiAwareSensorDescription[StatsData], ...] = (
    PiAwareSensorDescription(
        key="message_rate",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=MESSAGES_PER_SECOND,
        suggested_display_precision=1,
        value_fn=lambda d: d.message_rate,
    ),
    PiAwareSensorDescription(
        key="positions_rate",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PER_MINUTE,
        value_fn=lambda d: d.positions,
    ),
    PiAwareSensorDescription(
        key="signal",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=DBFS,
        suggested_display_precision=1,
        value_fn=lambda d: d.signal,
    ),
    PiAwareSensorDescription(
        key="noise",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=DBFS,
        suggested_display_precision=1,
        value_fn=lambda d: d.noise,
    ),
    PiAwareSensorDescription(
        key="peak_signal",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=DBFS,
        suggested_display_precision=1,
        value_fn=lambda d: d.peak_signal,
    ),
    PiAwareSensorDescription(
        key="strong_signals",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PER_MINUTE,
        value_fn=lambda d: d.strong_signals,
    ),
    PiAwareSensorDescription(
        key="new_tracks",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PER_MINUTE,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.tracks,
    ),
    PiAwareSensorDescription(
        key="max_distance_stats",
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        suggested_display_precision=1,
        value_fn=lambda d: d.max_distance_km,
    ),
    PiAwareSensorDescription(
        key="gain",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.gain,
    ),
)


def _component(key: str) -> PiAwareSensorDescription[StatusData]:
    def value(d: StatusData) -> str | None:
        return d.components.get(key, {}).get("status") or None

    def attrs(d: StatusData) -> dict[str, Any] | None:
        item = d.components.get(key)
        return {"message": item["message"]} if item else None

    return PiAwareSensorDescription(
        key=key,
        device_class=SensorDeviceClass.ENUM,
        options=list(STATUS_COLORS),
        value_fn=value,
        attr_fn=attrs,
    )


STATUS_SENSORS: tuple[PiAwareSensorDescription[StatusData], ...] = (
    *(_component(key) for key in STATUS_COMPONENTS.values()),
    PiAwareSensorDescription(
        key="cpu_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.cpu_temp,
    ),
    PiAwareSensorDescription(
        key="cpu_load",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.cpu_load,
    ),
    PiAwareSensorDescription(
        key="last_boot",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.boot_time,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PiAwareConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Adds the sensors of each file the receiver serves. A stats sensor is added only when the receiver's
    stats.json has its value (readsb's lacks the noise and gain dump1090-fa reports, dump1090-fa's the range)."""
    runtime = entry.runtime_data
    entities: list[SensorEntity] = [PiAwareSensor(runtime.aircraft, d) for d in AIRCRAFT_SENSORS]
    if runtime.stats is not None:
        stats = runtime.stats
        entities += [PiAwareSensor(stats, d) for d in STATS_SENSORS if d.value_fn(stats.data) is not None]
    if runtime.status is not None:
        status = runtime.status
        entities += [
            PiAwareSensor(status, d)
            for d in STATUS_SENSORS
            if d.device_class is not SensorDeviceClass.ENUM or d.key in status.data.components
        ]
    async_add_entities(entities)


class PiAwareSensor[T](PiAwareEntity[T], SensorEntity):
    """One value of the receiver."""

    entity_description: PiAwareSensorDescription[T]

    def __init__(self, coordinator: PiAwareCoordinator[T], description: PiAwareSensorDescription[T]) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Value:
        return self.entity_description.value_fn(self.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self.entity_description.attr_fn(self.data)
