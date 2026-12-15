"""Three coordinators, one per file, each at its own pace: status.json, stats.json and aircraft.json."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import math
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import PiAwareClient, PiAwareError
from .const import (
    AIRCRAFT_INTERVAL,
    DOMAIN,
    EMERGENCY_SQUAWKS,
    LOGGER,
    RECENT_SECONDS,
    STATS_INTERVAL,
    STATUS_COLORS,
    STATUS_COMPONENTS,
    STATUS_INTERVAL,
)

EARTH_RADIUS_KM = 6371.0088


def as_number(value: Any) -> float | None:
    """A number, or None (readsb writes alt_baro "ground"; missing fields stay None)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def distance_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> tuple[float, float]:
    """Great-circle distance (km) and initial bearing (degrees) from point 1 to point 2."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    dist = 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return dist, (math.degrees(math.atan2(y, x)) + 360) % 360


@dataclass
class StatusData:
    """PiAware's status.json."""

    components: dict[str, dict[str, str]]  # our key: {"status": green|amber|red, "message": ...}
    cpu_temp: float | None
    cpu_load: float | None
    boot_time: datetime | None
    versions: dict[str, str]
    site_url: str | None

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> StatusData:
        components: dict[str, dict[str, str]] = {}
        for name, key in STATUS_COMPONENTS.items():
            item = raw.get(name)
            if isinstance(item, dict):
                color = str(item.get("status", "")).lower()
                components[key] = {
                    "status": color if color in STATUS_COLORS else "",
                    "message": str(item.get("message", "")),
                }
        boot = None
        now_ms, uptime = as_number(raw.get("time")), as_number(raw.get("system_uptime"))
        if now_ms and uptime is not None:
            # Rounded to the minute so the state does not move at every poll.
            boot = dt_util.utc_from_timestamp(now_ms / 1000 - uptime).replace(second=0, microsecond=0)
        return cls(
            components=components,
            cpu_temp=as_number(raw.get("cpu_temp_celcius", raw.get("cpu_temp_celsius"))),
            cpu_load=as_number(raw.get("cpu_load_percent")),
            boot_time=boot,
            versions={
                k: str(raw[k])
                for k in ("piaware_version", "dump1090_version", "dump978_version")
                if raw.get(k)
            },
            site_url=raw.get("site_url") or None,
        )

    @property
    def problems(self) -> dict[str, str]:
        """The components that are not green: their message."""
        return {k: v["message"] for k, v in self.components.items() if v["status"] != "green"}


@dataclass
class StatsData:
    """The last minute of stats.json (and the receiver's total since it started)."""

    message_rate: float | None = None
    signal: float | None = None
    noise: float | None = None
    peak_signal: float | None = None
    strong_signals: float | None = None
    gain: float | None = None
    positions: float | None = None
    max_distance_km: float | None = None
    tracks: float | None = None

    @classmethod
    def from_api(cls, raw: dict[str, Any]) -> StatsData:
        last = raw.get("last1min") or {}
        local = last.get("local") or {}
        start, end = as_number(last.get("start")), as_number(last.get("end"))
        messages = as_number(last.get("messages"))
        rate = None
        if messages is not None and start is not None and end is not None and end > start:
            rate = round(messages / (end - start), 1)
        cpr = last.get("cpr") or {}
        positions = None
        if "global_ok" in cpr or "local_ok" in cpr:
            positions = (as_number(cpr.get("global_ok")) or 0) + (as_number(cpr.get("local_ok")) or 0)
        gain = as_number(local.get("gain_db"))
        if gain is None:
            gain = as_number((last.get("adaptive") or {}).get("gain_db"))
        dist = as_number(last.get("max_distance"))  # readsb: metres
        return cls(
            message_rate=rate,
            signal=as_number(local.get("signal")),
            noise=as_number(local.get("noise")),
            peak_signal=as_number(local.get("peak_signal")),
            strong_signals=as_number(local.get("strong_signals")),
            gain=gain,
            positions=positions,
            max_distance_km=round(dist / 1000, 1) if dist is not None else None,
            tracks=as_number((last.get("tracks") or {}).get("all")),
        )


@dataclass
class AircraftData:
    """What aircraft.json says now, measured from the receiver."""

    total_messages: int | None = None
    count: int = 0
    with_position: int = 0
    mlat: int = 0
    tisb: int = 0
    max_range_km: float | None = None
    nearest: dict[str, Any] | None = None
    emergencies: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_api(cls, raw: dict[str, Any], home: tuple[float, float] | None) -> AircraftData:
        out = cls(total_messages=int(raw["messages"]) if as_number(raw.get("messages")) is not None else None)
        nearest_km: float | None = None
        for ac in raw.get("aircraft", []):
            if not isinstance(ac, dict):
                continue
            seen = as_number(ac.get("seen"))
            if seen is None or seen > RECENT_SECONDS:
                continue
            out.count += 1
            squawk = str(ac.get("squawk") or "")
            emergency = str(ac.get("emergency") or "none")
            if squawk in EMERGENCY_SQUAWKS or emergency != "none":
                out.emergencies.append(
                    {
                        **_describe(ac),
                        "emergency": emergency if emergency != "none" else EMERGENCY_SQUAWKS[squawk],
                    }
                )
            lat, lon, seen_pos = as_number(ac.get("lat")), as_number(ac.get("lon")), as_number(ac.get("seen_pos"))
            if lat is None or lon is None or seen_pos is None or seen_pos > RECENT_SECONDS:
                continue
            out.with_position += 1
            derived = set(ac.get("mlat") or [])
            if "lat" in derived:
                out.mlat += 1
            elif "lat" in set(ac.get("tisb") or []):
                out.tisb += 1
            if home is None:
                continue
            km, bearing = distance_bearing(home[0], home[1], lat, lon)
            if out.max_range_km is None or km > out.max_range_km:
                out.max_range_km = km
            if nearest_km is None or km < nearest_km:
                nearest_km = km
                out.nearest = {
                    **_describe(ac),
                    "distance_km": round(km, 2),
                    "bearing": round(bearing),
                    "latitude": lat,
                    "longitude": lon,
                }
        if out.max_range_km is not None:
            out.max_range_km = round(out.max_range_km, 1)
        return out


def _describe(ac: dict[str, Any]) -> dict[str, Any]:
    """The fields of one aircraft worth showing."""
    info: dict[str, Any] = {
        "icao24": str(ac.get("hex", "")).lstrip("~"),
        "flight": str(ac.get("flight") or "").strip() or None,
        "registration": ac.get("r"),
        "aircraft_type": ac.get("t"),
        "category": ac.get("category"),
        "squawk": ac.get("squawk"),
        "altitude_ft": as_number(ac.get("alt_baro")),
        "on_ground": ac.get("alt_baro") == "ground",
        "ground_speed_kt": as_number(ac.get("gs")),
        "track": as_number(ac.get("track")),
        "vertical_rate_fpm": as_number(ac.get("baro_rate", ac.get("geom_rate"))),
        "rssi": as_number(ac.get("rssi")),
    }
    return {k: v for k, v in info.items() if v is not None}


type PiAwareConfigEntry = ConfigEntry[PiAwareRuntime]


@dataclass
class PiAwareRuntime:
    """What one config entry holds while loaded."""

    client: PiAwareClient
    receiver: dict[str, Any]
    home: tuple[float, float] | None
    aircraft: PiAwareCoordinator[AircraftData]
    stats: PiAwareCoordinator[StatsData] | None = None
    status: PiAwareCoordinator[StatusData] | None = None


class PiAwareCoordinator[T](DataUpdateCoordinator[T]):
    """Polls one of the receiver's files."""

    config_entry: PiAwareConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: PiAwareConfigEntry,
        name: str,
        interval: timedelta,
        fetch: Callable[[], Awaitable[T]],
    ) -> None:
        super().__init__(
            hass, LOGGER, config_entry=entry, name=f"{DOMAIN} {name}", update_interval=interval
        )
        self._fetch = fetch
        self.file = name

    async def _async_update_data(self) -> T:
        try:
            return await self._fetch()
        except PiAwareError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_read",
                translation_placeholders={"file": self.file, "error": str(err)},
            ) from err


def make_coordinators(
    hass: HomeAssistant, entry: PiAwareConfigEntry, client: PiAwareClient, home: tuple[float, float] | None
) -> tuple[
    PiAwareCoordinator[AircraftData], PiAwareCoordinator[StatsData], PiAwareCoordinator[StatusData]
]:
    """The three coordinators (status and stats are dropped by the caller when the receiver has no such file)."""

    async def aircraft() -> AircraftData:
        return AircraftData.from_api(await client.async_get_aircraft(), home)

    async def stats() -> StatsData:
        raw = await client.async_get_stats()
        if raw is None:
            raise PiAwareError("stats.json is gone")
        return StatsData.from_api(raw)

    async def status() -> StatusData:
        raw = await client.async_get_status()
        if raw is None:
            raise PiAwareError("status.json is gone")
        return StatusData.from_api(raw)

    return (
        PiAwareCoordinator(hass, entry, "aircraft.json", AIRCRAFT_INTERVAL, aircraft),
        PiAwareCoordinator(hass, entry, "stats.json", STATS_INTERVAL, stats),
        PiAwareCoordinator(hass, entry, "status.json", STATUS_INTERVAL, status),
    )
