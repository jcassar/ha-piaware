"""Serves the PiAware icon set (frontend/piaware-icons.js) and loads it in the frontend: piaware:logo."""

from __future__ import annotations

from pathlib import Path

from homeassistant.core import HomeAssistant

from .const import DOMAIN, ICONS_URL, LOGGER

ICONS_FILE = Path(__file__).parent / "frontend" / "piaware-icons.js"


async def async_register_icons(hass: HomeAssistant) -> None:
    """Registers the icon set's file and adds it to the frontend's extra modules, with the version in its URL so a
    new version is fetched after an update. Does nothing when the web server or the frontend is not set up."""
    if getattr(hass, "http", None) is None or "frontend" not in hass.config.components:
        LOGGER.debug("No web server or frontend: the PiAware icon set is not registered")
        return
    # Imported here: both are after_dependencies, absent in setups without a frontend.
    from homeassistant.components.frontend import add_extra_js_url  # noqa: PLC0415
    from homeassistant.components.http import StaticPathConfig  # noqa: PLC0415
    from homeassistant.loader import async_get_integration  # noqa: PLC0415

    version = (await async_get_integration(hass, DOMAIN)).version
    await hass.http.async_register_static_paths([StaticPathConfig(ICONS_URL, str(ICONS_FILE), True)])
    add_extra_js_url(hass, f"{ICONS_URL}?v={version}")
