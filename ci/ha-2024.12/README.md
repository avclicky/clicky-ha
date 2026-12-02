# Home Assistant 2024.12 test shim

Runs the test suite against Home Assistant 2024.12, the oldest version in
`hacs.json`. That release predates the `pytest-homeassistant` package, so the
job installs `pytest-homeassistant-custom-component` instead. The files here
adapt it:

- `pytest_homeassistant/` maps the `pytest_homeassistant.common` imports used
  by the tests onto `pytest_homeassistant_custom_component.common`.
- `compat_plugin.py` enables custom integrations for every test and turns off
  the lingering timer check, which flags Home Assistant's own delayed storage
  writes in this older harness.
- `requirements.txt` pins the harness and keeps `pycares` below 4.9. Newer
  `pycares` leaves a shutdown thread running that the harness reports as a
  leak.

Run locally with Python 3.12:

```sh
uv venv -p 3.12 .venv-ha-2024.12
VIRTUAL_ENV=.venv-ha-2024.12 uv pip install -r ci/ha-2024.12/requirements.txt
PYTHONPATH=ci/ha-2024.12 .venv-ha-2024.12/bin/python -m pytest -p compat_plugin
```
