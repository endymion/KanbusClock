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

Clock palette behavior:
- `--night-shift` (default on): day=`sand`, night=`bronze` (sunrise/sunset when location is known; timezone-seasonal fallback otherwise)
- `--no-night-shift`: fixed `--day-band` all day
- Explicit `--clock-band <band>` disables night shift
- Optional location overrides: `--latitude`, `--longitude`

If `--ip` is omitted, `run` resolves IP with precedence:
1. CLI `--ip`
2. `PIXOO_DEVICE_IP` / `PIXOO_IP`
3. `./kanbus-clock.yaml` (`device.ip`)
4. default `192.168.0.37`

For all `run` options, precedence is:
1. CLI flag
2. environment variable
3. `run:` section in YAML
4. code default

## Config file

Default path: `./kanbus-clock.yaml`

```yaml
version: 1
device:
  ip: 192.168.0.23
run:
  upside_down: true
```

Override path with `--config /path/to/kanbus-clock.yaml`.

Supported `run:` keys:
- `fps`, `transition_ms`, `root`, `auto_info_seconds`, `history_file`
- `theme`, `theme_check_seconds`
- `night_shift`, `clock_band`, `day_band`, `night_band`
- `latitude`, `longitude`, `clock_band_check_seconds`
- `react_clock`, `react_second_hand`, `react_frame_workers`
- `upside_down`, `debug`, `no_repl`

Environment variables for `run`:
- `KANBUS_CLOCK_FPS`, `KANBUS_CLOCK_TRANSITION_MS`, `KANBUS_CLOCK_ROOT`
- `KANBUS_CLOCK_AUTO_INFO_SECONDS`, `KANBUS_CLOCK_HISTORY_FILE`
- `KANBUS_CLOCK_THEME`, `KANBUS_CLOCK_THEME_CHECK_SECONDS`
- `KANBUS_CLOCK_NIGHT_SHIFT`, `KANBUS_CLOCK_CLOCK_BAND`, `KANBUS_CLOCK_DAY_BAND`, `KANBUS_CLOCK_NIGHT_BAND`
- `KANBUS_CLOCK_LATITUDE`, `KANBUS_CLOCK_LONGITUDE`, `KANBUS_CLOCK_BAND_CHECK_SECONDS`
- `KANBUS_CLOCK_REACT_CLOCK`, `KANBUS_CLOCK_REACT_SECOND_HAND`, `KANBUS_CLOCK_REACT_FRAME_WORKERS`
- `KANBUS_CLOCK_UPSIDE_DOWN`, `KANBUS_CLOCK_DEBUG`, `KANBUS_CLOCK_NO_REPL`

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
