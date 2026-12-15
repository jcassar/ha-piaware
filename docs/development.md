# Development

```bash
python -m venv .venv
.venv/bin/pip install -r requirements_test.txt
.venv/bin/pytest --cov
```

The tests use `pytest-homeassistant-custom-component` against a mocked receiver. Its files are in
`tests/fixtures/`: a PiAware's `receiver.json`, `aircraft.json`, `stats.json` and `status.json`, and a readsb's
`receiver.json` and `stats.json`. They are made up, with no real location or account in them.

GitHub Actions runs the tests on every push, on the oldest Home Assistant this integration supports and on the
newest, with `hassfest` and the HACS validation.

## How it works

- `api.py` reads the files. It finds the data folder by trying the usual paths for `receiver.json`.
- `coordinator.py` has three coordinators, one per file, each at its own pace: `aircraft.json` every 10 s,
  `stats.json` every 60 s, `status.json` every 30 s. It also turns each file into the figures the entities show.
- `sensor.py` and `binary_sensor.py` add only the entities that the receiver's files actually contain.

[← Back to the README](../README.md)
