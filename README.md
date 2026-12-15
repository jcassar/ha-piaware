<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/jcassar/ha-piaware/main/images/logo_wordmark_dark.png">
  <img alt="PiAware for Home Assistant" src="https://raw.githubusercontent.com/jcassar/ha-piaware/main/images/logo_wordmark.png">
</picture>

# The sky over your house, in Home Assistant ✈️

Your ADS-B receiver already hears every aircraft around you. This puts what it hears into Home Assistant: how
many aircraft, the nearest one, how far your antenna reaches, and whether PiAware is healthy.

Read straight from the receiver on your network. No account, no cloud, no YAML.

[![Latest release](https://img.shields.io/github/release/jcassar/ha-piaware.svg)](https://github.com/jcassar/ha-piaware/releases)
[![Validate](https://github.com/jcassar/ha-piaware/actions/workflows/validate.yaml/badge.svg)](https://github.com/jcassar/ha-piaware/actions/workflows/validate.yaml)
[![Tests](https://github.com/jcassar/ha-piaware/actions/workflows/tests.yaml/badge.svg)](https://github.com/jcassar/ha-piaware/actions/workflows/tests.yaml)
[![Home Assistant 2026.2 or newer](https://img.shields.io/badge/Home%20Assistant-2026.2%2B-41bdf5.svg)](https://github.com/jcassar/ha-piaware/blob/main/docs/installation.md)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](https://github.com/jcassar/ha-piaware/blob/main/LICENSE)

![A PiAware receiver's device in Home Assistant: the aircraft counts, message rate, nearest aircraft, signal and noise, and PiAware's, FlightAware's, MLAT's and the radio's statuses.](https://raw.githubusercontent.com/jcassar/ha-piaware/main/images/screenshot_device.png)

This is a PiAware in Home Assistant: one device, with its traffic, its radio and its health.
[Devices and entities](https://github.com/jcassar/ha-piaware/blob/main/docs/entities.md)

## Sound familiar?

- The antenna came loose in a storm. FlightAware's stats page told you, three weeks later.
- A plane circles low over the house. You open the map page on your phone to find out what it is.
- You changed the gain, and you are still not sure it helped.

Your receiver already knows. This brings what it knows into Home Assistant.

## What you get

**✈️ What is overhead, right now.** How many aircraft the receiver hears, how many have a position, and how many
were placed by MLAT. The nearest aircraft is a sensor too, with its flight, altitude, speed and bearing as
attributes. Put it on a dashboard, or have an automation tell you when something flies low over the house.
[Devices and entities](https://github.com/jcassar/ha-piaware/blob/main/docs/entities.md)

**📡 How well your antenna is doing.** Messages per second, positions per minute, signal, noise, peak signal,
and the range of the farthest aircraft. Keep months of history in Home Assistant, and see in a graph whether the
new antenna, the new filter or the new gain really helped.

**🩺 Whether PiAware is healthy.** PiAware, the FlightAware connection, MLAT and the radio, each green, amber or
red as on the SkyAware page, with PiAware's own message. One **Problem** sensor turns on when any of them is not
green, so one automation covers all four. CPU temperature and load come along.

**🚨 Emergency squawks.** A sensor turns on while an aircraft in range squawks 7500, 7600 or 7700.

**🛰️ Not just PiAware.** It works with dump1090-fa on its own, and with readsb and tar1090 too. It finds the
receiver's data on its own, and creates only the entities that the receiver actually reports.

**🗺️ A dashboard with the live map.** Pair it with jchisholm59's
[SkyAware Card](https://github.com/jchisholm59/adsb-monitor) for the map, the flights and their FlightAware links,
and frame it with PiAware's health, the counts, a link to your *My ADS-B Statistics* page and the history graphs.
Ready to paste: [a dashboard](https://github.com/jcassar/ha-piaware/blob/main/docs/dashboard.md)

![The PiAware dashboard: PiAware's, FlightAware's, MLAT's and the radio's statuses, links to My ADS-B Statistics, SkyAware and FlightAware's live map, the aircraft counts, message rate, range and signal, and their history. The SkyAware Card's live map, which goes between the counts and the history, is left out.](https://raw.githubusercontent.com/jcassar/ha-piaware/main/images/screenshot_dashboard.png)

## Safe to try

- **Free and open source.** GPL-3.0 licensed, no account, nothing leaves your network.
- **Read-only.** It only reads the files the receiver already serves to its map page. Nothing is installed or
  changed on the receiver, and your FlightAware account is never used.
- **Easy to remove.** Delete the integration, and its device and entities go with it.

> **This is not part of the Home Assistant project, and it is not made by FlightAware.** It is a community
> project, not made, endorsed or supported by either, and it comes as-is, without warranty. PiAware, SkyAware
> and FlightAware are trademarks of FlightAware; the names are used only to say which receiver this works with.

## Get it

You need Home Assistant 2026.2 or newer, and a PiAware, dump1090-fa or readsb receiver on your network.

[![Open this repository in the Marketplace of your Home Assistant.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jcassar&repository=ha-piaware&category=integration)

1. **Install** PiAware from the Marketplace of your Home Assistant.
2. **Add the integration**: Settings → Devices & services → Add integration → **PiAware**. Enter the receiver's
   address, for example `http://192.168.1.50`. Use the IP address unless your DNS knows the receiver's name.

Done. Your receiver is in Settings → Devices & services → PiAware.
[Installation and setup, step by step](https://github.com/jcassar/ha-piaware/blob/main/docs/installation.md)

## More

- **Something not working?** The [troubleshooting page](https://github.com/jcassar/ha-piaware/blob/main/docs/troubleshooting.md)
  covers the usual suspects; for the rest, [open an issue](https://github.com/jcassar/ha-piaware/issues).
- **Documentation:** [entities](https://github.com/jcassar/ha-piaware/blob/main/docs/entities.md),
  [installation](https://github.com/jcassar/ha-piaware/blob/main/docs/installation.md),
  [dashboard](https://github.com/jcassar/ha-piaware/blob/main/docs/dashboard.md),
  [troubleshooting](https://github.com/jcassar/ha-piaware/blob/main/docs/troubleshooting.md).
- **Privacy:** the diagnostics download leaves out the receiver's location, the aircraft positions and your
  FlightAware account.
- **Contributing:** start with the [development guide](https://github.com/jcassar/ha-piaware/blob/main/docs/development.md).
- **License:** Copyright (C) JP Cassar, Cassar & Son Industries L.L.C. This program is free software: you can
  redistribute it and/or modify it under the terms of the
  [GNU General Public License](https://github.com/jcassar/ha-piaware/blob/main/LICENSE) as published by the Free
  Software Foundation, either version 3 of the License, or (at your option) any later version. It is distributed
  in the hope that it will be useful, but WITHOUT ANY WARRANTY.
