"""Binary sensors: PiAware has a problem; an aircraft squawks an emergency."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import AircraftData, PiAwareConfigEntry, StatusData
from .entity import PiAwareEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PiAwareConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """The emergency sensor always; the problem sensor on a PiAware (status.json)."""
    runtime = entry.runtime_data
    entities: list[BinarySensorEntity] = [EmergencySensor(runtime.aircraft, "emergency")]
    if runtime.status is not None:
        entities.append(ProblemSensor(runtime.status, "problem"))
    async_add_entities(entities)


class ProblemSensor(PiAwareEntity[StatusData], BinarySensorEntity):
    """On when any of PiAware's statuses (PiAware, FlightAware, MLAT, radio) is not green."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool:
        return bool(self.data.problems)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"problems": self.data.problems}


class EmergencySensor(PiAwareEntity[AircraftData], BinarySensorEntity):
    """On while an aircraft in range squawks 7500, 7600 or 7700 or declares an emergency."""

    _attr_device_class = BinarySensorDeviceClass.SAFETY

    @property
    def is_on(self) -> bool:
        return bool(self.data.emergencies)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"aircraft": self.data.emergencies}
