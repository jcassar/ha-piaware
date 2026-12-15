"""The icon set: served and loaded in the frontend, or skipped without one."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant

from custom_components.piaware.const import ICONS_URL
from custom_components.piaware.frontend import ICONS_FILE, async_register_icons


async def test_icons_registered(hass: HomeAssistant) -> None:
    """The icon set's file is served and loaded in the frontend, with the version in its URL."""
    assert ICONS_FILE.is_file()
    assert "window.customIcons.piaware" in ICONS_FILE.read_text(encoding="utf-8")
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    hass.config.components.add("frontend")
    with patch("homeassistant.components.frontend.add_extra_js_url") as add_js:
        await async_register_icons(hass)
    [[paths], _] = hass.http.async_register_static_paths.call_args
    assert paths[0].url_path == ICONS_URL
    assert paths[0].path == str(ICONS_FILE)
    [[_, url], _] = add_js.call_args
    assert url.startswith(f"{ICONS_URL}?v=")


async def test_icons_not_registered_without_frontend(hass: HomeAssistant) -> None:
    """No web server or no frontend: nothing to register, and no error."""
    hass.http = None
    await async_register_icons(hass)
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    assert "frontend" not in hass.config.components
    await async_register_icons(hass)
    hass.http.async_register_static_paths.assert_not_called()
