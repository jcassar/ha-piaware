# PiAware for Home Assistant

A Home Assistant integration for a local ADS-B receiver: **PiAware** (FlightAware's SkyAware), **dump1090-fa**,
or **readsb** with **tar1090**. It reads the receiver's own JSON files on your network. You need no account,
no cloud service and no API key, and nothing is installed on the receiver.

<img src="custom_components/piaware/brand/icon.png" width="96" alt="">

## What you get

One device per receiver, with these entities:

**Traffic** (from `aircraft.json`, every 10 s)

| Entity | Notes |
|---|---|
| Aircraft | Aircraft heard in the last 60 s |
| Aircraft with position | Of those, the ones with a recent position |
| Aircraft by MLAT | Positions from FlightAware's multilateration |
| Aircraft by TIS-B | Off by default |
| Range | The farthest aircraft now, from the receiver |
| Nearest aircraft | Its distance. Attributes: flight, ICAO address, registration and type (readsb), altitude, speed, track, vertical rate, bearing, squawk, signal |
| Emergency squawk | On while an aircraft squawks 7500, 7600 or 7700 or declares an emergency. The attribute lists them |
| Messages | Total since the decoder started. Off by default |

**Radio** (from `stats.json`, every 60 s, over the last minute)

| Entity | Notes |
|---|---|
| Message rate | Messages per second |
| Position rate | Positions decoded per minute |
| Signal, Noise, Peak signal | In dBFS (0 is the strongest the radio can measure) |
| Strong signals | Messages per minute above -3 dBFS. Many of them mean the gain is too high |
| Gain | The radio's gain, in dB |
| Range (last minute) | readsb only |
| New tracks | Off by default |

**PiAware's health** (from PiAware's `status.json`, every 30 s; PiAware only)

| Entity | Notes |
|---|---|
| PiAware, FlightAware connection, MLAT, Radio | `green`, `amber` or `red`, as on the SkyAware page. The attribute holds the message |
| Problem | On when any of the four is not green |
| CPU temperature, CPU load, Last boot | Diagnostic |

Distances are measured from the receiver's location, as set in PiAware. A receiver with no location set uses
Home Assistant's home. Distances show in your unit system, and you can change each sensor to nautical miles.

Only the entities that the receiver's files actually contain are created. readsb has no noise or gain figure,
and dump1090-fa has no range in its stats.

## Installation

### HACS (custom repository)

1. In HACS, open the menu, choose **Custom repositories**, and add `https://github.com/jcassar/ha-piaware` as
   an **Integration**.
2. Install **PiAware** and restart Home Assistant.

### By hand

Copy `custom_components/piaware` into your Home Assistant's `config/custom_components/` and restart.

## Set-up

**Settings → Devices & services → Add integration → PiAware**, then enter the receiver's address. For example:

- `http://192.168.1.50`: the folder (`/skyaware/data`, `/dump1090-fa/data`, `/tar1090/data` or `/data`) is
  found on its own.
- `http://192.168.1.50:8080`, or `http://192.168.1.50/skyaware`: also accepted.

Use the IP address if your DNS does not know the receiver's name: `piaware` resolves on many networks only
through the PC's own name lookup, not from Home Assistant. To change the address later, choose
**Reconfigure** on the integration's entry.

## What it reads

| File | Where |
|---|---|
| `receiver.json` | `<map page>/data/receiver.json`: version and location |
| `aircraft.json` | `<map page>/data/aircraft.json` |
| `stats.json` | `<map page>/data/stats.json` |
| `status.json` | `/status.json` at the web server's root (PiAware only) |

All are plain HTTP GETs, read-only. The receiver serves them to anyone on the LAN.

## Privacy

Diagnostics downloads leave out the receiver's location, the aircraft positions and PiAware's `site_url`
(which names your FlightAware account).

## Development

```bash
python -m venv .venv
.venv/bin/pip install -r requirements_test.txt
.venv/bin/pytest --cov
```

GitHub Actions runs the tests (on the oldest and the newest Home Assistant they support), `hassfest` and the
HACS validation on every push.

## Not affiliated

This is an independent project. It is not made, endorsed or supported by FlightAware. PiAware, SkyAware and
FlightAware are FlightAware's trademarks. The names are used here only to say which receiver this works with.

## License

Copyright (C) JP Cassar, Cassar & Son Industries L.L.C.

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General
Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option)
any later version. It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; see the
[GNU General Public License](LICENSE) for more details.
