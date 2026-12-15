"""The client and the parsing of the receiver's files, on their own."""

from __future__ import annotations

import aiohttp
import pytest

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.piaware.api import (
    PiAwareClient,
    PiAwareConnectionError,
    PiAwareNotFoundError,
    normalize_url,
    origin,
)
from custom_components.piaware.const import DATA_PATHS
from custom_components.piaware.coordinator import (
    AircraftData,
    StatsData,
    StatusData,
    distance_bearing,
)

from .conftest import DATA, URL, load


@pytest.mark.parametrize(
    ("raw", "url"),
    [
        ("piaware", "http://piaware"),
        (" http://piaware/ ", "http://piaware"),
        ("HTTPS://piaware:8443/skyaware/", "https://piaware:8443/skyaware"),
        ("http://", "http://"),
    ],
)
def test_normalize_url(raw: str, url: str) -> None:
    assert normalize_url(raw) == url


def test_origin() -> None:
    assert origin("http://piaware:8080/skyaware") == "http://piaware:8080"


def test_distance_bearing() -> None:
    """One degree of latitude north is about 111 km at bearing 0; due east is 90."""
    km, bearing = distance_bearing(47.0, -100.0, 48.0, -100.0)
    assert km == pytest.approx(111.2, abs=0.1) and bearing == pytest.approx(0)
    _km, bearing = distance_bearing(0.0, 0.0, 0.0, 1.0)
    assert bearing == pytest.approx(90)


async def test_path_in_url(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """An address that already ends in the map page's path finds its /data folder; web_url is the page."""
    aioclient_mock.get(f"{URL}/skyaware/skyaware/data/receiver.json", status=404)
    aioclient_mock.get(f"{URL}/skyaware/dump1090-fa/data/receiver.json", status=404)
    aioclient_mock.get(f"{URL}/skyaware/tar1090/data/receiver.json", status=404)
    aioclient_mock.get(f"{DATA}/receiver.json", json=load("receiver.json"))
    client = PiAwareClient(async_get_clientsession(hass), f"{URL}/skyaware/")
    receiver = await client.async_detect()
    assert receiver["version"] == "11.1"
    assert client.data_path == "/data"
    assert client.web_url == f"{URL}/skyaware/"


async def test_detect_on_first_read(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """A client without a data path finds it on its first read; a stale path is tried first, then the rest."""
    aioclient_mock.get(f"{URL}/old/receiver.json", status=404)
    aioclient_mock.get(f"{DATA}/receiver.json", json=load("receiver.json"))
    aioclient_mock.get(f"{DATA}/stats.json", json=load("stats.json"))
    aioclient_mock.get(f"{DATA}/aircraft.json", json=load("aircraft.json"))
    session = async_get_clientsession(hass)
    client = PiAwareClient(session, URL)
    assert (await client.async_get_stats())["last1min"]["messages"] == 1200
    assert client.data_path == "/skyaware/data"
    client = PiAwareClient(session, URL)
    assert len((await client.async_get_aircraft())["aircraft"]) == 6
    client = PiAwareClient(session, URL, "/old")
    await client.async_detect()
    assert client.data_path == "/skyaware/data"


async def test_not_found(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    for path in ("/x", *DATA_PATHS):
        aioclient_mock.get(f"{URL}{path}/receiver.json", status=404)
    client = PiAwareClient(async_get_clientsession(hass), URL, "/x")
    with pytest.raises(PiAwareNotFoundError):
        await client.async_detect()


async def test_bad_answers(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """A missing file, a file that is not JSON, aircraft.json without aircraft, a stats.json error."""
    aioclient_mock.get(f"{DATA}/receiver.json", status=500)
    aioclient_mock.get(f"{DATA}/aircraft.json", json={"now": 1})
    aioclient_mock.get(f"{DATA}/stats.json", status=500)
    aioclient_mock.get(f"{URL}/status.json", text="not json")
    client = PiAwareClient(async_get_clientsession(hass), URL, "/skyaware/data")
    with pytest.raises(PiAwareConnectionError, match=r"receiver\.json"):
        await client.async_get_receiver()
    with pytest.raises(PiAwareConnectionError, match="no aircraft list"):
        await client.async_get_aircraft()
    with pytest.raises(PiAwareConnectionError, match=r"stats\.json"):
        await client.async_get_stats()
    with pytest.raises(PiAwareConnectionError, match=r"status\.json"):
        await client.async_get_status()


async def test_status_of_something_else(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """A status.json that is not PiAware's is ignored."""
    aioclient_mock.get(f"{URL}/status.json", json={"ok": True})
    client = PiAwareClient(async_get_clientsession(hass), URL, "/skyaware/data")
    assert await client.async_get_status() is None


async def test_connection_error(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(f"{DATA}/receiver.json", exc=aiohttp.ClientConnectionError())
    client = PiAwareClient(async_get_clientsession(hass), URL, "/skyaware/data")
    with pytest.raises(PiAwareConnectionError, match="ClientConnectionError"):
        await client.async_get_receiver()


def test_aircraft_parsing() -> None:
    """Counting, MLAT and TIS-B, nearest, range, emergencies; nothing measured without a home."""
    data = AircraftData.from_api(load("aircraft.json"), (47.0, -100.0))
    assert (data.count, data.with_position, data.mlat, data.tisb) == (5, 4, 1, 1)
    assert data.total_messages == 20804511
    assert data.nearest["icao24"] == "a2aab5" and data.nearest["flight"] == "TST123"
    assert data.nearest["distance_km"] == pytest.approx(10.0, abs=0.1)
    assert data.nearest["bearing"] == 0 and data.nearest["altitude_ft"] == 25250
    assert data.max_range_km == pytest.approx(67.3, abs=0.3)
    assert [e["icao24"] for e in data.emergencies] == ["abc777"]
    assert data.emergencies[0]["emergency"] == "general"

    raw = load("aircraft.json")
    raw["aircraft"].append("junk")
    raw["aircraft"].append({"hex": "def000", "seen": 1, "squawk": "7600"})
    raw.pop("messages")
    data = AircraftData.from_api(raw, None)
    assert data.nearest is None and data.max_range_km is None and data.total_messages is None
    assert data.count == 6
    assert {e["emergency"] for e in data.emergencies} == {"general", "radio_failure"}


def test_stats_parsing() -> None:
    data = StatsData.from_api(load("stats.json"))
    assert data.message_rate == 20.0 and data.positions == 160
    assert (data.signal, data.noise, data.peak_signal) == (-14.2, -30.5, -2.1)
    assert data.strong_signals == 3 and data.gain == 49.6 and data.tracks == 7
    assert data.max_distance_km is None

    readsb = StatsData.from_api(load("readsb_stats.json"))
    assert readsb.max_distance_km == 152.0 and readsb.noise is None and readsb.gain is None

    raw = load("stats.json")
    del raw["last1min"]["local"]["gain_db"]
    raw["last1min"]["end"] = raw["last1min"]["start"]
    data = StatsData.from_api(raw)
    assert data.gain == 49.6  # from the adaptive gain
    assert data.message_rate is None
    assert StatsData.from_api({}) == StatsData()


def test_status_parsing() -> None:
    data = StatusData.from_api(load("status.json"))
    assert data.components["piaware_status"]["status"] == "green"
    assert data.problems == {"mlat_status": "No clock synchronization with nearby receivers"}
    assert data.cpu_temp == 45.464 and data.cpu_load == 60
    assert data.boot_time is not None and data.boot_time.second == 0
    assert data.versions["piaware_version"] == "11.1"

    raw = load("status.json")
    raw["radio"]["status"] = "purple"
    del raw["system_uptime"]
    data = StatusData.from_api(raw)
    assert data.components["radio_status"]["status"] == ""
    assert "radio_status" in data.problems and data.boot_time is None
