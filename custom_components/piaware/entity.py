"""The base entity: every entity belongs to the receiver's one device."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PiAwareConfigEntry, PiAwareCoordinator


def receiver_device(entry: PiAwareConfigEntry) -> DeviceInfo:
    """The receiver: PiAware when status.json answers, else a dump1090-style decoder."""
    runtime = entry.runtime_data
    status = runtime.status.data if runtime.status else None
    if status is not None:
        model = "PiAware"
        version = status.versions.get("piaware_version")
        manufacturer: str | None = "FlightAware"
    else:
        model = "ADS-B receiver"
        version = None
        manufacturer = None
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer=manufacturer,
        model=model,
        sw_version=version or str(runtime.receiver.get("version") or "") or None,
        configuration_url=runtime.client.web_url,
    )


class PiAwareEntity[T](CoordinatorEntity[PiAwareCoordinator[T]]):
    """An entity fed by one of the receiver's files."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PiAwareCoordinator[T], key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = receiver_device(entry)

    @property
    def data(self) -> T:
        """The coordinator's latest reading."""
        return self.coordinator.data
