"""Fixtures: a PiAware (and a readsb/tar1090 receiver) answering on a mocked HTTP session."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
try:  # The newest test harness patches habluetooth.util.recover_adapter, which newer habluetooth releases dropped.
    import habluetooth.util as _habluetooth_util

    if not hasattr(_habluetooth_util, "recover_adapter"):  # pragma: no cover
        async def _recover_adapter(*args: Any, **kwargs: Any) -> bool:
            return False

        _habluetooth_util.recover_adapter = _recover_adapter
except ImportError:  # pragma: no cover
    pass
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.piaware.const import CONF_DATA_PATH, DOMAIN

FIXTURES = Path(__file__).parent / "fixtures"

URL = "http://piaware.test"
DATA = f"{URL}/skyaware/data"
STATUS_URL = f"{URL}/status.json"

READSB_URL = "http://adsb.test"


def load(name: str) -> dict[str, Any]:
    """A fixture file's JSON (a fresh copy each time, to change in a test)."""
    return json.loads((FIXTURES / name).read_text())


def mock_piaware(
    aioclient_mock: AiohttpClientMocker,
    *,
    aircraft: dict[str, Any] | None = None,
    stats: dict[str, Any] | None = None,
    status: dict[str, Any] | None = None,
    receiver: dict[str, Any] | None = None,
    override: dict[str, dict[str, Any]] | None = None,
    **kw: Any,
) -> None:
    """PiAware's files. kw (such as exc= or status=) replaces every answer; override replaces one file's
    answer, by file name ({"stats.json": {"status": 404}})."""
    aioclient_mock.clear_requests()
    answers = {
        "receiver.json": (f"{DATA}/receiver.json", receiver or load("receiver.json")),
        "aircraft.json": (f"{DATA}/aircraft.json", aircraft or load("aircraft.json")),
        "stats.json": (f"{DATA}/stats.json", stats or load("stats.json")),
        "status.json": (STATUS_URL, status or load("status.json")),
    }
    for name, (url, body) in answers.items():
        if override and name in override:
            aioclient_mock.get(url, **override[name])
        elif kw:
            aioclient_mock.get(url, **kw)
        else:
            aioclient_mock.get(url, json=body)


def mock_readsb(aioclient_mock: AiohttpClientMocker) -> None:
    """A readsb with tar1090: data under /tar1090/data, no status.json."""
    aioclient_mock.clear_requests()
    for path in ("/skyaware/data", "/dump1090-fa/data"):
        aioclient_mock.get(f"{READSB_URL}{path}/receiver.json", status=404)
    data = f"{READSB_URL}/tar1090/data"
    aioclient_mock.get(f"{data}/receiver.json", json=load("readsb_receiver.json"))
    aircraft = load("aircraft.json")
    for ac in aircraft["aircraft"]:
        if ac["hex"] == "a2aab5":
            ac.update(r="N123TS", t="B763", alt_baro="ground")
    aioclient_mock.get(f"{data}/aircraft.json", json=aircraft)
    aioclient_mock.get(f"{data}/stats.json", json=load("readsb_stats.json"))
    aioclient_mock.get(f"{READSB_URL}/status.json", status=404)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Loads custom_components/ in every test."""


@pytest.fixture
def mock_api(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """The PiAware answering every file."""
    mock_piaware(aioclient_mock)
    return aioclient_mock


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """The entry for the mocked PiAware (not added to hass yet)."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="PiAware (piaware.test)",
        unique_id=f"{URL}/skyaware/data",
        data={CONF_URL: URL, CONF_DATA_PATH: "/skyaware/data"},
    )


@pytest.fixture
async def setup_integration(
    hass: HomeAssistant, mock_api: AiohttpClientMocker, config_entry: MockConfigEntry
) -> MockConfigEntry:
    """The integration set up against the mocked PiAware."""
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry
