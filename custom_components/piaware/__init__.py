"""The PiAware integration: a local ADS-B receiver's traffic, signal and health in Home Assistant."""

from __future__ import annotations

from homeassistant.const import CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import PiAwareClient, PiAwareError
from .const import CONF_DATA_PATH, DOMAIN
from .coordinator import PiAwareConfigEntry, PiAwareRuntime, as_number, make_coordinators
from .frontend import async_register_icons

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Loads the icon set in the frontend: piaware:logo."""
    await async_register_icons(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PiAwareConfigEntry) -> bool:
    """Connects to one receiver."""
    client = PiAwareClient(
        async_get_clientsession(hass), entry.data[CONF_URL], entry.data.get(CONF_DATA_PATH)
    )
    try:
        receiver = await client.async_detect()
        has_stats = await client.async_get_stats() is not None
        has_status = await client.async_get_status() is not None
    except PiAwareError as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="cannot_connect",
            translation_placeholders={"error": str(err)},
        ) from err
    # Distances are measured from the receiver's own location, else from Home Assistant's home.
    lat, lon = as_number(receiver.get("lat")), as_number(receiver.get("lon"))
    home = (lat, lon) if lat is not None and lon is not None else (
        hass.config.latitude,
        hass.config.longitude,
    )
    aircraft, stats, status = make_coordinators(hass, entry, client, home)
    runtime = PiAwareRuntime(
        client=client,
        receiver=receiver,
        home=home,
        aircraft=aircraft,
        stats=stats if has_stats else None,
        status=status if has_status else None,
    )
    for coordinator in (runtime.aircraft, runtime.stats, runtime.status):
        if coordinator is not None:
            await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = runtime
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PiAwareConfigEntry) -> bool:
    """Disconnects."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
