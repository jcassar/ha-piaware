"""Constants for the PiAware integration."""

from datetime import timedelta
import logging

DOMAIN = "piaware"
LOGGER = logging.getLogger(__package__)

CONF_DATA_PATH = "data_path"

DEFAULT_URL = "http://piaware"

# The icon set (piaware:logo), served by Home Assistant.
ICONS_URL = "/piaware/piaware-icons.js"

# Where the receiver's JSON lives, relative to the URL entered: SkyAware (PiAware's dump1090-fa), dump1090-fa
# on its own, tar1090 (readsb), readsb's or dump1090's bare web server. The first that answers wins.
DATA_PATHS = ("/skyaware/data", "/dump1090-fa/data", "/tar1090/data", "/data", "/dump1090/data")

STATUS_INTERVAL = timedelta(seconds=30)  # piaware rewrites status.json every 5 s
STATS_INTERVAL = timedelta(seconds=60)  # dump1090 rewrites stats.json every minute
AIRCRAFT_INTERVAL = timedelta(seconds=10)  # aircraft.json changes every second

# An aircraft (or its position) older than this is no longer counted, as SkyAware does.
RECENT_SECONDS = 60

# PiAware's traffic-light statuses in status.json.
STATUS_COLORS = ["green", "amber", "red"]
# The components status.json reports, by the key PiAware uses: our entity key.
STATUS_COMPONENTS = {
    "piaware": "piaware_status",
    "adept": "flightaware_status",
    "mlat": "mlat_status",
    "radio": "radio_status",
}

# Emergency squawks.
EMERGENCY_SQUAWKS = {"7500": "hijack", "7600": "radio_failure", "7700": "general"}
