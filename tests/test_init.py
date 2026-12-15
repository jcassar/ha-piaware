"""Set-up, entities, updates, failures, a readsb receiver, unloading, diagnostics."""

from __future__ import annotations

from datetime import timedelta

import aiohttp
from freezegun.api import FrozenDateTimeFactory
import pytest

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_URL, STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.piaware.const import CONF_DATA_PATH, DOMAIN, STATUS_INTERVAL
from custom_components.piaware.diagnostics import async_get_config_entry_diagnostics

from .conftest import READSB_URL, URL, load, mock_piaware, mock_readsb


def _id(hass: HomeAssistant, entry: MockConfigEntry, platform: str, key: str) -> str | None:
    """The entity_id of one of our entities, by its unique_id."""
    return er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")


def _state(hass: HomeAssistant, entry: MockConfigEntry, platform: str, key: str):
    entity_id = _id(hass, entry, platform, key)
    assert entity_id, key
    return hass.states.get(entity_id)


def _device(hass: HomeAssistant, entry: MockConfigEntry) -> dr.DeviceEntry:
    """The receiver's device (async_get_device is refused by recent Home Assistant versions)."""
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert len(devices) == 1 and devices[0].identifiers == {(DOMAIN, entry.entry_id)}
    return devices[0]


async def _tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta) -> None:
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_setup_piaware(hass: HomeAssistant, setup_integration: MockConfigEntry) -> None:
    """A PiAware: traffic, radio and health sensors on one device."""
    entry = setup_integration
    assert entry.state is ConfigEntryState.LOADED

    sensor = lambda key: _state(hass, entry, "sensor", key)  # noqa: E731
    assert sensor("aircraft").state == "5"
    assert sensor("aircraft_with_position").state == "4"
    assert sensor("aircraft_mlat").state == "1"
    assert float(sensor("max_range").state) == pytest.approx(67.3, abs=0.3)
    nearest = sensor("nearest_aircraft")
    assert float(nearest.state) == pytest.approx(10.0, abs=0.1)
    assert nearest.attributes["flight"] == "TST123" and nearest.attributes["bearing"] == 0
    assert nearest.attributes["unit_of_measurement"] == "km"

    assert sensor("message_rate").state == "20.0"
    assert sensor("positions_rate").state == "160.0"
    assert sensor("signal").state == "-14.2"
    assert sensor("noise").state == "-30.5"
    assert sensor("peak_signal").state == "-2.1"
    assert sensor("strong_signals").state == "3.0"
    assert sensor("gain").state == "49.6"
    assert _id(hass, entry, "sensor", "max_distance_stats") is None  # dump1090-fa has no range in stats

    assert sensor("piaware_status").state == "green"
    mlat = sensor("mlat_status")
    assert mlat.state == "amber" and mlat.attributes["message"].startswith("No clock")
    assert sensor("cpu_temperature").state == "45.464"
    assert sensor("cpu_load").state == "60.0"
    assert sensor("last_boot").state.endswith(":00+00:00")

    problem = _state(hass, entry, "binary_sensor", "problem")
    assert problem.state == STATE_ON and list(problem.attributes["problems"]) == ["mlat_status"]
    emergency = _state(hass, entry, "binary_sensor", "emergency")
    assert emergency.state == STATE_ON and emergency.attributes["aircraft"][0]["flight"] == "EMG77"

    # Off by default.
    for key in ("aircraft_tisb", "messages_total", "new_tracks"):
        entity_id = _id(hass, entry, "sensor", key)
        assert entity_id and hass.states.get(entity_id) is None
        assert er.async_get(hass).async_get(entity_id).disabled_by is er.RegistryEntryDisabler.INTEGRATION

    device = _device(hass, entry)
    assert device.name == "PiAware (piaware.test)"
    assert (device.manufacturer, device.model, device.sw_version) == ("FlightAware", "PiAware", "11.1")
    assert device.configuration_url == f"{URL}/skyaware/"


async def test_updates_and_failures(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    setup_integration: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """New readings change the states; a receiver that stops answering makes them unavailable, then back."""
    entry = setup_integration
    aircraft = load("aircraft.json")
    aircraft["aircraft"] = [a for a in aircraft["aircraft"] if a["hex"] != "abc777"]
    status = load("status.json")
    status["mlat"] = {"status": "green", "message": "Multilateration synchronized"}
    mock_piaware(aioclient_mock, aircraft=aircraft, status=status)
    await _tick(hass, freezer, STATUS_INTERVAL)
    assert _state(hass, entry, "sensor", "aircraft").state == "4"
    assert _state(hass, entry, "binary_sensor", "emergency").state == STATE_OFF
    assert _state(hass, entry, "binary_sensor", "problem").state == STATE_OFF
    assert _state(hass, entry, "sensor", "mlat_status").state == "green"

    mock_piaware(aioclient_mock, exc=aiohttp.ClientConnectionError())
    await _tick(hass, freezer, STATUS_INTERVAL)
    await _tick(hass, freezer, timedelta(seconds=60))
    for platform, key in (("sensor", "aircraft"), ("sensor", "signal"), ("binary_sensor", "problem")):
        assert _state(hass, entry, platform, key).state == STATE_UNAVAILABLE

    mock_piaware(aioclient_mock)
    await _tick(hass, freezer, timedelta(seconds=60))
    assert _state(hass, entry, "sensor", "aircraft").state == "5"
    assert _state(hass, entry, "sensor", "signal").state == "-14.2"

    # A receiver that stops writing status.json or stats.json: their entities go unavailable.
    mock_piaware(aioclient_mock, override={"stats.json": {"status": 404}, "status.json": {"status": 404}})
    await _tick(hass, freezer, timedelta(seconds=60))
    assert _state(hass, entry, "sensor", "signal").state == STATE_UNAVAILABLE
    assert _state(hass, entry, "sensor", "piaware_status").state == STATE_UNAVAILABLE
    assert _state(hass, entry, "sensor", "aircraft").state == "5"


async def test_setup_readsb(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """readsb with tar1090: no PiAware status, and only the stats readsb reports."""
    mock_readsb(aioclient_mock)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="PiAware (adsb.test)",
        data={CONF_URL: READSB_URL, CONF_DATA_PATH: "/tar1090/data"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert _state(hass, entry, "sensor", "aircraft").state == "5"
    assert _state(hass, entry, "sensor", "max_distance_stats").state == "152.0"
    assert _state(hass, entry, "sensor", "message_rate").state == "10.0"
    for key in ("noise", "gain", "piaware_status", "cpu_temperature"):
        assert _id(hass, entry, "sensor", key) is None
    assert _id(hass, entry, "binary_sensor", "problem") is None
    nearest = _state(hass, entry, "sensor", "nearest_aircraft").attributes
    assert nearest["registration"] == "N123TS" and nearest["on_ground"] is True
    assert "altitude_ft" not in nearest

    device = _device(hass, entry)
    assert (device.manufacturer, device.model) == (None, "ADS-B receiver")
    assert device.sw_version == "wiedehopf git: 3.14.1641"
    assert device.configuration_url == f"{READSB_URL}/tar1090/"


async def test_home_location_fallback(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    """A receiver without a location set measures from Home Assistant's home."""
    receiver = load("receiver.json")
    del receiver["lat"], receiver["lon"]
    mock_piaware(aioclient_mock, receiver=receiver)
    hass.config.latitude, hass.config.longitude = 47.09, -100.0
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert float(_state(hass, config_entry, "sensor", "nearest_aircraft").state) == pytest.approx(0, abs=0.01)


async def test_not_ready(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    """An unreachable receiver is retried later."""
    mock_piaware(aioclient_mock, exc=aiohttp.ClientConnectionError())
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_not_ready_aircraft(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    """receiver.json answers but aircraft.json does not: retried later too."""
    mock_piaware(aioclient_mock, override={"aircraft.json": {"status": 500}})
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload(hass: HomeAssistant, setup_integration: MockConfigEntry) -> None:
    entry = setup_integration
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_diagnostics(hass: HomeAssistant, setup_integration: MockConfigEntry) -> None:
    """The diagnostics leave out the location and the FlightAware account."""
    diag = await async_get_config_entry_diagnostics(hass, setup_integration)
    assert diag["data_path"] == "/skyaware/data"
    assert diag["receiver"]["lat"] == "**REDACTED**" and diag["home"] == "**REDACTED**"
    assert diag["status"]["data"]["site_url"] == "**REDACTED**"
    assert diag["aircraft"]["data"]["nearest"]["latitude"] == "**REDACTED**"
    assert diag["aircraft"]["data"]["count"] == 5
    assert diag["stats"]["last_update_success"] is True
    text = str(diag)
    assert "example#stats" not in text and "47.09" not in text
