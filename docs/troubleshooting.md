# Troubleshooting

## "Cannot reach this address"

Home Assistant got no answer at all.

- **A name such as `piaware`?** Use the receiver's IP address instead. Your PC may find the name through
  Windows' own name lookup, but Home Assistant asks your DNS, which often does not know it.
- **Open the receiver's map page from a browser** (for example `http://192.168.1.50/skyaware/`). If it does not
  load there either, the receiver or its web server is down.

## "No receiver data was found"

The address answers, but none of the usual folders holds a `receiver.json`. Add the map page's path to the
address: for example `http://192.168.1.50/skyaware` or `http://192.168.1.50:8080/tar1090`.

## The health entities are missing

They come from PiAware's `status.json`, at the web server's root (`http://192.168.1.50/status.json`). readsb and
dump1090-fa on their own do not have it, so they get no health entities.

## Nearest aircraft and Range are "Unknown"

No aircraft has sent a position in the last minute. This is normal at night or in quiet airspace.

## A status is amber

The status's `message` attribute gives PiAware's reason. The usual ones:

| Status | Message | What it means |
|---|---|---|
| Radio | "Connected to Mode S receiver, but no recent data seen" | No aircraft heard lately. Normal in quiet hours; if it lasts all day, check the antenna and the radio |
| MLAT | "No clock synchronization with nearby receivers" | Not enough other receivers hear the same aircraft. It usually clears when traffic picks up |

## Something else

Download the diagnostics (on the device page, **⋮ → Download diagnostics**). They leave out the receiver's
location, the aircraft positions and your FlightAware account. Attach the file to an
[issue](https://github.com/jcassar/ha-piaware/issues).

[← Back to the README](../README.md)
