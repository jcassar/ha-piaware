"""A small client for a PiAware receiver's JSON: SkyAware's data files and PiAware's status.json.

Works with dump1090-fa (PiAware, SkyAware) and with readsb/tar1090, which write the same files. Nothing here
needs authentication: the files are served read-only by the receiver's web server.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

import aiohttp

from .const import DATA_PATHS

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=10)


class PiAwareError(Exception):
    """Any failure reading the receiver."""


class PiAwareConnectionError(PiAwareError):
    """The receiver could not be reached, or answered something that is not its JSON."""


class PiAwareNotFoundError(PiAwareError):
    """The server answered, but none of the usual paths holds a receiver's JSON."""


def normalize_url(url: str) -> str:
    """The URL without a trailing slash; http:// added when no scheme is given."""
    url = url.strip()
    scheme, sep, rest = url.partition("://")
    if not sep:
        scheme, rest = "http", url
    return f"{scheme.lower()}://{rest.rstrip('/')}"


def origin(url: str) -> str:
    """scheme://host[:port] of a URL: where PiAware serves status.json."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


class PiAwareClient:
    """Reads receiver.json, aircraft.json, stats.json and status.json."""

    def __init__(self, session: aiohttp.ClientSession, url: str, data_path: str | None = None) -> None:
        self._session = session
        self._url = normalize_url(url)
        self.data_path = data_path

    @property
    def web_url(self) -> str:
        """The receiver's map page (SkyAware, tar1090...): the data folder's parent."""
        path = self.data_path or ""
        if path.endswith("/data"):
            path = path[: -len("/data")]
        return f"{self._url}{path}/"

    async def _get(self, url: str) -> tuple[int, Any]:
        try:
            async with self._session.get(
                url,
                timeout=REQUEST_TIMEOUT,
                headers={"Accept": "application/json"},
                allow_redirects=True,
            ) as resp:
                if resp.status != 200:
                    return resp.status, None
                try:
                    return resp.status, await resp.json(content_type=None)
                except ValueError:
                    return resp.status, None
        except (aiohttp.ClientError, TimeoutError) as err:
            raise PiAwareConnectionError(str(err) or type(err).__name__) from err

    async def _get_data(self, name: str) -> dict[str, Any]:
        if self.data_path is None:
            await self.async_detect()
        status, data = await self._get(f"{self._url}{self.data_path}/{name}")
        if status != 200 or not isinstance(data, dict):
            raise PiAwareConnectionError(f"{name}: unexpected answer (HTTP {status})")
        return data

    async def async_detect(self) -> dict[str, Any]:
        """Finds the data folder (sets data_path) and returns receiver.json."""
        paths = [self.data_path] if self.data_path is not None else []
        paths += [p for p in DATA_PATHS if p != self.data_path]
        for path in paths:
            status, data = await self._get(f"{self._url}{path}/receiver.json")
            if status == 200 and isinstance(data, dict) and ("refresh" in data or "version" in data):
                self.data_path = path
                return data
        raise PiAwareNotFoundError("no receiver.json under the usual paths")

    async def async_get_receiver(self) -> dict[str, Any]:
        """receiver.json: version, refresh, history, and the location when one is set."""
        return await self._get_data("receiver.json")

    async def async_get_aircraft(self) -> dict[str, Any]:
        """aircraft.json: now, messages, and the aircraft seen lately."""
        data = await self._get_data("aircraft.json")
        if not isinstance(data.get("aircraft"), list):
            raise PiAwareConnectionError("aircraft.json has no aircraft list")
        return data

    async def async_get_stats(self) -> dict[str, Any] | None:
        """stats.json, or None when the receiver does not write one."""
        if self.data_path is None:
            await self.async_detect()
        status, data = await self._get(f"{self._url}{self.data_path}/stats.json")
        if status == 404:
            return None
        if status != 200 or not isinstance(data, dict):
            raise PiAwareConnectionError(f"stats.json: unexpected answer (HTTP {status})")
        return data

    async def async_get_status(self) -> dict[str, Any] | None:
        """PiAware's status.json (at the web server's root), or None when this is not a PiAware."""
        status, data = await self._get(f"{origin(self._url)}/status.json")
        if status == 404:
            return None
        if status != 200 or not isinstance(data, dict):
            raise PiAwareConnectionError(f"status.json: unexpected answer (HTTP {status})")
        if "piaware" not in data and "radio" not in data:
            return None  # some other status.json
        return data
