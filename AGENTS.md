# KanbusClock Agent Notes

## CLI defaults

Use the standalone demo entrypoint:

```bash
python demos/kanbus_clock.py <command>
```

### `scan` (device discovery only)

Default command:

```bash
python demos/kanbus_clock.py scan
```

Default behavior:
- start IP: local subnet start (`x.y.z.1`)
- count: `254`
- timeout: `350ms`
- workers: `32`
- no clock runtime is started

Useful flags:
- `--show-failures` show HTTP-only failures for diagnostics
- `--no-save-prompt` disable interactive config writes
- `--json` machine-readable output
- `--config <path>` alternate config file path

### `run` (clock runtime)

Default command:

```bash
python demos/kanbus_clock.py run --root /Users/ryan.porter/Projects
```

IP resolution precedence:
1. `--ip`
2. `./kanbus-clock.yaml` (`device.ip`)
3. `PIXOO_DEVICE_IP` / `PIXOO_IP`
4. `192.168.0.37`

Useful flags:
- `--theme auto|dark|light`
- `--upside-down` / `--right-side-up`
- `--auto-info-seconds <n>`
- `--no-repl`
- `--debug`
