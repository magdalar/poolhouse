# PoolHouse Automation

HomeAssistant blueprints and scripts developed for the PoolHouse.

These come with no support.

The blueprints, what each one does, and links to their docs:
[blueprints/README.md](blueprints/README.md).

## Layout

- `blueprints/`: the blueprints, with script blueprints in `blueprints/scripts/`.
  A blueprint, or a set of blueprints that work together, can have a spec next to
  it as `<name>.md`: how to set it up and how it behaves.
- `blueprints/README.md`: the list of blueprints, with a table of contents and a
  short section for each.
- `tests/`: one `test_<name>.py` per blueprint, with shared fixtures in
  `tests/conftest.py`.

## Testing

```sh
scripts/test.sh                       # yamllint + full pytest suite, in Docker
scripts/test.sh -k startup            # extra args go to pytest
scripts/test.sh tests/test_handler.py::test_plain_toggle_turns_on_at_start
```

The script builds `tests/Dockerfile` (image `poolhouse-tests`) and runs it with the
repo mounted read-only.

Without Docker, use a venv in the checkout. It needs Python 3.14, the version
`tests/Dockerfile` uses:

```sh
python3 -m venv .venv && .venv/bin/pip install -r tests/requirements.txt
.venv/bin/yamllint -s . && .venv/bin/python -m pytest -p no:cacheprovider
```

The tests start a real in-process Home Assistant through
`pytest-homeassistant-custom-component`, load the blueprints from `blueprints/`, and
drive them with fake events, entities and webhook calls.

- **HA version:** each release of the test harness pins one exact `homeassistant`
  version, so `tests/requirements.txt` sets the HA version. Production runs
  2026.10.x, moving to 2026.11. To upgrade, pick the harness release on PyPI that
  pins the target HA, and update the `python:` base image in `tests/Dockerfile` if
  its `Requires-Python` changed.
- **Use `settle()` and `advance()` from `tests/conftest.py`, not
  `hass.async_block_till_done()`.** The latter waits for every tracked task, so it
  hangs forever while a script run is parked in a `wait_template`. Time is frozen at
  `T0` and moved with `advance()`, which also fires the minute ticks that templates
  like "off for N minutes" depend on.

## Changing a blueprint

- **Keep its spec in sync** when its behaviour changes. When you add or remove a
  blueprint, update `blueprints/README.md` too.
- **New behaviour gets a test.** Each rule in a blueprint's spec should have a test
  that fails when that rule is broken. Mutation-check new tests: break the blueprint
  on purpose and confirm a test fails. This has caught gaps here before.
