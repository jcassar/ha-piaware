"""The config flow: finding the receiver, errors, duplicates, reconfiguring."""

from __future__ import annotations

from unittest.mock import patch

import aiohttp
import pytest

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.piaware.const import CONF_DATA_PATH, DATA_PATHS, DOMAIN

from .conftest import READSB_URL, URL, mock_readsb


@pytest.fixture(autouse=True)
def no_setup():
    """The flow only: the entry is not set up."""
    with patch("custom_components.piaware.async_setup_entry", return_value=True):
        yield


async def _start(hass: HomeAssistant) -> str:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    assert result["data_schema"]({})[CONF_URL] == "http://piaware"
    return result["flow_id"]


async def test_user_piaware(hass: HomeAssistant, mock_api: AiohttpClientMocker) -> None:
    """A PiAware: SkyAware's folder is found; the address may lack http:// and have a trailing slash."""
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: " piaware.test/ "})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "PiAware (piaware.test)"
    assert result["data"] == {CONF_URL: URL, CONF_DATA_PATH: "/skyaware/data"}
    assert result["result"].unique_id == f"{URL}/skyaware/data"


async def test_user_readsb(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """A readsb with tar1090: the folder is found further down the list."""
    mock_readsb(aioclient_mock)
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: READSB_URL})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_DATA_PATH] == "/tar1090/data"


@pytest.mark.parametrize(
    ("url", "mock", "error"),
    [
        ("ftp://piaware.test", None, {CONF_URL: "invalid_url"}),
        ("http://", None, {CONF_URL: "invalid_url"}),
        (URL, {"exc": aiohttp.ClientConnectionError("refused")}, {"base": "cannot_connect"}),
        (URL, {"exc": TimeoutError()}, {"base": "cannot_connect"}),
        (URL, {"status": 404}, {"base": "not_found"}),
        (URL, {"text": "<html>not json</html>"}, {"base": "not_found"}),
        (URL, {"json": {"something": "else"}}, {"base": "not_found"}),
    ],
)
async def test_user_errors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    url: str,
    mock: dict | None,
    error: dict[str, str],
) -> None:
    """Each failure shows its error, and the form keeps the address typed."""
    if mock:
        for path in DATA_PATHS:
            aioclient_mock.get(f"{URL}{path}/receiver.json", **mock)
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: url})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == error
    assert result["data_schema"]({})[CONF_URL] == url


async def test_user_unexpected(hass: HomeAssistant) -> None:
    """An unexpected exception is reported as unknown."""
    flow_id = await _start(hass)
    with patch(
        "custom_components.piaware.config_flow.PiAwareClient.async_detect", side_effect=RuntimeError
    ):
        result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: URL})
    assert result["errors"] == {"base": "unknown"}


async def test_user_already_configured(
    hass: HomeAssistant, mock_api: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    """The same receiver twice is refused."""
    config_entry.add_to_hass(hass)
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, {CONF_URL: "HTTP://PiAware.test"})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"


async def test_reconfigure(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    """A new address: a bad one shows an error, a good one replaces the old."""
    config_entry.add_to_hass(hass)
    result = await config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "reconfigure"
    assert result["data_schema"]({})[CONF_URL] == URL

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: "ftp://x"})
    assert result["errors"] == {CONF_URL: "invalid_url"}

    mock_readsb(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: READSB_URL})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "reconfigure_successful"
    assert config_entry.data == {CONF_URL: READSB_URL, CONF_DATA_PATH: "/tar1090/data"}
    assert config_entry.unique_id == f"{READSB_URL}/tar1090/data"


async def test_reconfigure_to_another_entry(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    """Reconfiguring onto a receiver another entry has is refused."""
    config_entry.add_to_hass(hass)
    MockConfigEntry(
        domain=DOMAIN,
        unique_id=f"{READSB_URL}/tar1090/data",
        data={CONF_URL: READSB_URL, CONF_DATA_PATH: "/tar1090/data"},
    ).add_to_hass(hass)
    mock_readsb(aioclient_mock)
    result = await config_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: READSB_URL})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "already_configured"
