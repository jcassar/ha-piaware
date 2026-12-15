"""Config flow: the receiver's address; the data folder is found on its own."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import PiAwareClient, PiAwareConnectionError, PiAwareNotFoundError, normalize_url
from .const import CONF_DATA_PATH, DEFAULT_URL, DOMAIN, LOGGER


def _schema(default: str) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_URL, default=default): TextSelector(
                TextSelectorConfig(type=TextSelectorType.URL)
            )
        }
    )


async def validate(hass: HomeAssistant, raw_url: str) -> tuple[dict[str, str], dict[str, Any]]:
    """(errors, data): finds the receiver at the URL. data holds the URL and data path when it works."""
    url = normalize_url(raw_url)
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return {CONF_URL: "invalid_url"}, {}
    client = PiAwareClient(async_get_clientsession(hass), url)
    try:
        await client.async_detect()
    except PiAwareNotFoundError:
        return {"base": "not_found"}, {}
    except PiAwareConnectionError:
        return {"base": "cannot_connect"}, {}
    except Exception:  # noqa: BLE001
        LOGGER.exception("Unexpected error checking the receiver")
        return {"base": "unknown"}, {}
    return {}, {CONF_URL: url, CONF_DATA_PATH: client.data_path}


def _unique_id(data: Mapping[str, Any]) -> str:
    return f"{data[CONF_URL]}{data[CONF_DATA_PATH]}".lower()


class PiAwareConfigFlow(ConfigFlow, domain=DOMAIN):
    """Sets up a receiver."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The receiver's address."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, data = await validate(self.hass, user_input[CONF_URL])
            if not errors:
                await self.async_set_unique_id(_unique_id(data))
                self._abort_if_unique_id_configured()
                host = urlsplit(data[CONF_URL]).hostname
                return self.async_create_entry(title=f"PiAware ({host})", data=data)
        default = user_input[CONF_URL] if user_input else DEFAULT_URL
        return self.async_show_form(step_id="user", data_schema=_schema(default), errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """A new address for the same receiver."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, data = await validate(self.hass, user_input[CONF_URL])
            if not errors:
                uid = _unique_id(data)
                if any(
                    e.unique_id == uid and e.entry_id != entry.entry_id
                    for e in self._async_current_entries(include_ignore=False)
                ):
                    return self.async_abort(reason="already_configured")
                return self.async_update_reload_and_abort(entry, unique_id=uid, data=data)
        default = user_input[CONF_URL] if user_input else entry.data[CONF_URL]
        return self.async_show_form(step_id="reconfigure", data_schema=_schema(default), errors=errors)
