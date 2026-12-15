# Installation and setup

You need Home Assistant 2026.2 or newer, and a receiver on your network running one of:

- **PiAware** (FlightAware's image or package), with its SkyAware map page;
- **dump1090-fa** on its own;
- **readsb** with **tar1090** (for example the sdr-enthusiasts "ultrafeeder" container).

Nothing is installed or changed on the receiver.

## 1. Install the integration

### From the Marketplace

[![Open this repository in the Marketplace of your Home Assistant.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jcassar&repository=ha-piaware&category=integration)

Or by hand: open **Marketplace**, choose **Add from link**, and enter `https://github.com/jcassar/ha-piaware`.
Then open **PiAware** and select **Install**.

### By hand

Copy `custom_components/piaware` into your Home Assistant's `config/custom_components/` folder, and restart
Home Assistant.

## 2. Add your receiver

**Settings → Devices & services → Add integration → PiAware**, then enter the receiver's address:

| You enter | It reads |
|---|---|
| `http://192.168.1.50` | `/skyaware/data`, `/dump1090-fa/data`, `/tar1090/data` or `/data`: the first one that answers |
| `http://192.168.1.50:8080` | The same, on port 8080 |
| `http://192.168.1.50/skyaware` | `/skyaware/data` |

**Use the IP address** unless your network's DNS knows the receiver's name. On many networks `piaware` resolves
only on PCs, through Windows' own name lookup, and Home Assistant cannot find it.

Choose an area for the device if you like, and you are done. The receiver's device is under
**Settings → Devices & services → PiAware**.

## Changing the address

On the integration's entry, open the **⋮** menu and choose **Reconfigure**. The entities keep their names and
history.

## Removing it

Delete the integration's entry: its device and entities go with it. Then remove **PiAware** from the
Marketplace, or delete `custom_components/piaware`.

[← Back to the README](../README.md)
