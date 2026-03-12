# KanbusClock

Standalone Kanbus clock application extracted from PyPixoo.

## Quick start

```bash
cd /Users/ryan.porter/Projects/KanbusClock

# 1) Find device(s) on your local subnet
python demos/kanbus_clock.py scan

# 2) Run the clock (uses YAML/env/default IP precedence)
python demos/kanbus_clock.py run --root /Users/ryan.porter/Projects
```

## Run

```bash
python demos/kanbus_clock.py run --root /Users/ryan.porter/Projects --ip 192.168.0.23 --theme dark --upside-down --auto-info-seconds 30 --no-repl
```

If `--ip` is omitted, `run` resolves IP with precedence:
1. CLI `--ip`
2. `./kanbus-clock.yaml` (`device.ip`)
3. `PIXOO_DEVICE_IP` / `PIXOO_IP`
4. default `192.168.0.37`

## Config file

Default path: `./kanbus-clock.yaml`

```yaml
version: 1
device:
  ip: 192.168.0.23
```

Override path with `--config /path/to/kanbus-clock.yaml`.

## Scan for devices

```bash
python demos/kanbus_clock.py scan
```

Default scan behavior:
- `--start-ip`: local host subnet start (`x.y.z.1`)
- `--count`: `254`
- `--timeout-ms`: `350`
- `--workers`: `32`

Common options:
- `--start-ip 192.168.0.1` override start IP.
- `--count 254` number of addresses to probe.
- `--timeout-ms 350` probe timeout per IP.
- `--workers 32` parallel scan workers.
- `--json` machine-readable output.
- `--no-save-prompt` disable interactive save prompts.
- `--show-failures` print HTTP-only failures for debugging.

In TTY mode, `scan` prompts per detected device to optionally set `device.ip` in config.

## Runtime assets

```bash
npm --prefix storybook-app run build-pixoo-runtime
```
