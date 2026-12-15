"""Diagnostics: the settings, the receiver's versions and the latest readings, without location or account."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .coordinator import PiAwareConfigEntry

# The receiver's position, the nearest aircraft's, and site_url (it names the FlightAware account).
TO_REDACT = {"lat", "lon", "latitude", "longitude", "site_url", "home"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: PiAwareConfigEntry
) -> dict[str, Any]:
    """The diagnostics of one receiver."""
    runtime = entry.runtime_data
    out: dict[str, Any] = {
        "entry": dict(entry.data),
        "data_path": runtime.client.data_path,
        "receiver": runtime.receiver,
        "home": runtime.home,
    }
    for name, coordinator in (
        ("aircraft", runtime.aircraft),
        ("stats", runtime.stats),
        ("status", runtime.status),
    ):
        out[name] = (
            None
            if coordinator is None
            else {
                "last_update_success": coordinator.last_update_success,
                "data": asdict(coordinator.data) if coordinator.data is not None else None,
            }
        )
    return async_redact_data(out, TO_REDACT)
