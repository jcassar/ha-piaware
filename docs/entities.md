# Devices and entities

Each receiver is one device, named after its address (for example **PiAware (192.168.1.50)**). It shows the
receiver's software version, and links to its map page (SkyAware or tar1090).

Only the entities that the receiver's files actually contain are created. readsb has no noise or gain figure,
dump1090-fa has no range in its stats, and only a PiAware has the health entities.

## Traffic

Read from `aircraft.json` every 10 seconds.

| Entity | What it says |
|---|---|
| **Aircraft** | Aircraft heard in the last 60 seconds |
| **Aircraft with position** | Of those, the ones with a position from the last 60 seconds |
| **Aircraft by MLAT** | Positions worked out by FlightAware's multilateration (aircraft that do not send their own position) |
| **Aircraft by TIS-B** | Positions relayed by the ground stations. Off by default |
| **Range** | The farthest aircraft with a position, now |
| **Nearest aircraft** | The closest aircraft's distance. Its attributes are listed below |
| **Emergency squawk** | On while an aircraft squawks 7500 (hijack), 7600 (radio failure) or 7700 (emergency), or declares an emergency. The `aircraft` attribute lists them |
| **Messages** | Messages decoded since the receiver started. Off by default |

The **Nearest aircraft** attributes are, when the aircraft sends them:

- `flight` (the callsign) and `icao24` (the aircraft's address);
- `registration` and `aircraft_type` (readsb only);
- `altitude_ft`, `on_ground`, `ground_speed_kt`, `track` and `vertical_rate_fpm`;
- `bearing` (from the receiver, in degrees), `distance_km`, `latitude` and `longitude`;
- `squawk`, `category` and `rssi` (the signal level, in dBFS).

## Radio

Read from `stats.json` every 60 seconds. The figures cover the last minute.

| Entity | What it says |
|---|---|
| **Message rate** | Messages decoded per second |
| **Position rate** | Positions decoded per minute |
| **Signal** | The average signal level, in dBFS (0 is the loudest the radio can measure) |
| **Noise** | The background noise level, in dBFS |
| **Peak signal** | The loudest message, in dBFS |
| **Strong signals** | Messages per minute louder than -3 dBFS. A steady number of them means the gain is too high |
| **Gain** | The radio's gain, in dB. Diagnostic |
| **Range (last minute)** | The farthest position decoded. readsb only |
| **New tracks** | Aircraft first heard during the minute. Off by default |

## PiAware's health

Read from PiAware's `status.json` every 30 seconds. Only a PiAware has them.

| Entity | What it says |
|---|---|
| **PiAware** | PiAware itself is running |
| **FlightAware connection** | PiAware is connected and logged in to FlightAware |
| **MLAT** | Multilateration is synchronized with nearby receivers |
| **Radio** | The decoder is getting data from the radio |
| **Problem** | On when any of the four above is not green. The `problems` attribute says which ones, and why |
| **CPU temperature**, **CPU load**, **Last boot** | The Raspberry Pi's. Diagnostic |

The four statuses are `green`, `amber` or `red`, as the SkyAware page shows them, and are shown as **OK**,
**Warning** and **Error**. Each has PiAware's own message as its `message` attribute.

## Distances

Distances are measured from the receiver's location, as set in PiAware (or readsb). A receiver with no location
uses Home Assistant's home location instead. They show in your unit system. To show nautical miles, open the
sensor's settings and change its unit.

[← Back to the README](../README.md)
