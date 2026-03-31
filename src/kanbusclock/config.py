from __future__ import annotations

import os
import socket
from pathlib import Path
from typing import Any
import ipaddress

import yaml

DEFAULT_IP = "192.168.0.37"
DEFAULT_CONFIG_PATH = Path("kanbus-clock.yaml")
SUPPORTED_THEMES = {"auto", "dark", "light"}
SUPPORTED_BANDS = {"auto", "sand", "bronze", "blue", "red", "yellow", "indigo", "plum"}
SUPPORTED_BANDS_NON_AUTO = {"sand", "bronze", "blue", "red", "yellow", "indigo", "plum"}
DEFAULT_RUN_SETTINGS: dict[str, Any] = {
    "fps": 5,
    "transition_ms": 1200,
    "root": ".",
    "auto_info_seconds": 30.0,
    "history_file": str(Path("~/.pypixoo/kanbus_clock_history").expanduser()),
    "theme": "dark",
    "theme_check_seconds": 5.0,
    "night_shift": True,
    "clock_band": None,
    "day_band": "sand",
    "night_band": "bronze",
    "latitude": None,
    "longitude": None,
    "clock_band_check_seconds": 60.0,
    "react_clock": True,
    "react_second_hand": True,
    "react_frame_workers": 2,
    "upside_down": False,
    "debug": False,
    "no_repl": False,
}
RUN_ENV_MAP: dict[str, tuple[str, ...]] = {
    "fps": ("KANBUS_CLOCK_FPS",),
    "transition_ms": ("KANBUS_CLOCK_TRANSITION_MS",),
    "root": ("KANBUS_CLOCK_ROOT",),
    "auto_info_seconds": ("KANBUS_CLOCK_AUTO_INFO_SECONDS",),
    "history_file": ("KANBUS_CLOCK_HISTORY_FILE",),
    "theme": ("KANBUS_CLOCK_THEME",),
    "theme_check_seconds": ("KANBUS_CLOCK_THEME_CHECK_SECONDS",),
    "night_shift": ("KANBUS_CLOCK_NIGHT_SHIFT",),
    "clock_band": ("KANBUS_CLOCK_CLOCK_BAND",),
    "day_band": ("KANBUS_CLOCK_DAY_BAND",),
    "night_band": ("KANBUS_CLOCK_NIGHT_BAND",),
    "latitude": ("KANBUS_CLOCK_LATITUDE",),
    "longitude": ("KANBUS_CLOCK_LONGITUDE",),
    "clock_band_check_seconds": ("KANBUS_CLOCK_BAND_CHECK_SECONDS", "KANBUS_CLOCK_CLOCK_BAND_CHECK_SECONDS"),
    "react_clock": ("KANBUS_CLOCK_REACT_CLOCK",),
    "react_second_hand": ("KANBUS_CLOCK_REACT_SECOND_HAND",),
    "react_frame_workers": ("KANBUS_CLOCK_REACT_FRAME_WORKERS",),
    "upside_down": ("KANBUS_CLOCK_UPSIDE_DOWN",),
    "debug": ("KANBUS_CLOCK_DEBUG",),
    "no_repl": ("KANBUS_CLOCK_NO_REPL",),
}


class ConfigError(ValueError):
    """Configuration parsing/validation error."""


def _validate_ipv4(ip: str, *, field: str) -> str:
    text = str(ip or "").strip()
    if not text:
        raise ConfigError(f"{field} is empty")
    try:
        addr = ipaddress.ip_address(text)
    except ValueError as exc:
        raise ConfigError(f"{field} must be a valid IP address: {text}") from exc
    if addr.version != 4:
        raise ConfigError(f"{field} must be an IPv4 address: {text}")
    return text


def _parse_bool(value: Any, *, field: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value or "").strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise ConfigError(f"{field} must be a boolean")


def _parse_int(value: Any, *, field: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{field} must be an integer") from exc


def _parse_float(value: Any, *, field: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{field} must be a float") from exc


def _parse_choice(value: Any, *, field: str, choices: set[str]) -> str:
    text = str(value or "").strip().lower()
    if text not in choices:
        raise ConfigError(f"{field} must be one of: {', '.join(sorted(choices))}")
    return text


def _parse_optional_choice(value: Any, *, field: str, choices: set[str]) -> str | None:
    if value is None:
        return None
    text = str(value or "").strip().lower()
    if text in {"", "none", "null"}:
        return None
    if text not in choices:
        raise ConfigError(f"{field} must be one of: {', '.join(sorted(choices))}")
    return text


def _parse_optional_float(value: Any, *, field: str) -> float | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    if text in {"", "none", "null"}:
        return None
    return _parse_float(value, field=field)


def load_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML at {path}: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"Config root must be a mapping at {path}")
    version = data.get("version")
    if version is not None and int(version) != 1:
        raise ConfigError(f"Unsupported config version at {path}: {version}")
    return data


def get_config_ip(config: dict[str, Any]) -> str | None:
    device = config.get("device")
    if device is None:
        return None
    if not isinstance(device, dict):
        raise ConfigError("device must be a mapping")
    ip = device.get("ip")
    if ip is None:
        return None
    return _validate_ipv4(str(ip), field="device.ip")


def get_run_config(config: dict[str, Any]) -> dict[str, Any]:
    run = config.get("run")
    if run is None:
        return {}
    if not isinstance(run, dict):
        raise ConfigError("run must be a mapping")

    parsed: dict[str, Any] = {}
    for key, value in run.items():
        if key not in DEFAULT_RUN_SETTINGS:
            continue
        field = f"run.{key}"
        if key in {"fps", "transition_ms", "react_frame_workers"}:
            parsed[key] = _parse_int(value, field=field)
        elif key in {"auto_info_seconds", "theme_check_seconds", "clock_band_check_seconds"}:
            parsed[key] = _parse_float(value, field=field)
        elif key in {"night_shift", "react_clock", "react_second_hand", "upside_down", "debug", "no_repl"}:
            parsed[key] = _parse_bool(value, field=field)
        elif key in {"theme"}:
            parsed[key] = _parse_choice(value, field=field, choices=SUPPORTED_THEMES)
        elif key in {"clock_band"}:
            parsed[key] = _parse_optional_choice(value, field=field, choices=SUPPORTED_BANDS)
        elif key in {"day_band", "night_band"}:
            parsed[key] = _parse_choice(value, field=field, choices=SUPPORTED_BANDS_NON_AUTO)
        elif key in {"latitude", "longitude"}:
            parsed[key] = _parse_optional_float(value, field=field)
        else:
            parsed[key] = str(value)
    return parsed


def resolve_ip(
    *,
    cli_ip: str | None,
    config_path: Path,
    env: dict[str, str] | None = None,
    default_ip: str = DEFAULT_IP,
) -> tuple[str, str]:
    if cli_ip:
        return _validate_ipv4(cli_ip, field="--ip"), "cli"

    source_env = env or os.environ
    env_ip = source_env.get("PIXOO_DEVICE_IP") or source_env.get("PIXOO_IP")
    if env_ip:
        return _validate_ipv4(env_ip, field="env IP"), "env"

    cfg = load_config(config_path)
    cfg_ip = get_config_ip(cfg)
    if cfg_ip:
        return cfg_ip, "config"

    return _validate_ipv4(default_ip, field="default IP"), "default"


def write_config_ip(path: Path, ip: str) -> None:
    valid_ip = _validate_ipv4(ip, field="device.ip")
    payload = {
        "version": 1,
        "device": {"ip": valid_ip},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")


def subnet_start_ip(ip: str) -> str:
    """Return /24 subnet start address (x.y.z.1) for a given IPv4."""

    valid_ip = _validate_ipv4(ip, field="ip")
    parts = valid_ip.split(".")
    return f"{parts[0]}.{parts[1]}.{parts[2]}.1"


def detect_local_ipv4() -> str | None:
    """Best-effort local IPv4 detection from active network route."""

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # No packets are sent; this asks OS routing which interface would be used.
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        return _validate_ipv4(ip, field="local ip")
    except Exception:
        return None
    finally:
        sock.close()


def resolve_scan_start_ip(
    *,
    cli_start_ip: str | None,
    config_path: Path,
    env: dict[str, str] | None = None,
    default_ip: str = DEFAULT_IP,
) -> tuple[str, str]:
    """Resolve scan start IP with local-subnet-first behavior.

    Precedence:
    1) CLI --start-ip
    2) Local host subnet start (x.y.z.1)
    3) Subnet start derived from resolved device IP (config/env/default)
    """

    if cli_start_ip:
        return _validate_ipv4(cli_start_ip, field="--start-ip"), "cli"

    local_ip = detect_local_ipv4()
    if local_ip:
        return subnet_start_ip(local_ip), "local_subnet"

    resolved_ip, source = resolve_ip(
        cli_ip=None,
        config_path=config_path,
        env=env,
        default_ip=default_ip,
    )
    return subnet_start_ip(resolved_ip), f"{source}_subnet"


def _env_value(env: dict[str, str], keys: tuple[str, ...]) -> str | None:
    for key in keys:
        value = env.get(key)
        if value is not None and str(value).strip() != "":
            return value
    return None


def resolve_run_settings(
    *,
    cli_values: dict[str, Any],
    config_path: Path,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    env_map = env or os.environ
    cfg = load_config(config_path)
    run_cfg = get_run_config(cfg)
    resolved: dict[str, Any] = {}

    for key, default in DEFAULT_RUN_SETTINGS.items():
        cli_value = cli_values.get(key)
        if cli_value is not None:
            resolved[key] = cli_value
            continue

        raw_env = _env_value(env_map, RUN_ENV_MAP.get(key, ()))
        if raw_env is not None:
            field = f"env:{RUN_ENV_MAP[key][0]}"
            if key in {"fps", "transition_ms", "react_frame_workers"}:
                resolved[key] = _parse_int(raw_env, field=field)
            elif key in {"auto_info_seconds", "theme_check_seconds", "clock_band_check_seconds"}:
                resolved[key] = _parse_float(raw_env, field=field)
            elif key in {"night_shift", "react_clock", "react_second_hand", "upside_down", "debug", "no_repl"}:
                resolved[key] = _parse_bool(raw_env, field=field)
            elif key in {"theme"}:
                resolved[key] = _parse_choice(raw_env, field=field, choices=SUPPORTED_THEMES)
            elif key in {"clock_band"}:
                resolved[key] = _parse_optional_choice(raw_env, field=field, choices=SUPPORTED_BANDS)
            elif key in {"day_band", "night_band"}:
                resolved[key] = _parse_choice(raw_env, field=field, choices=SUPPORTED_BANDS_NON_AUTO)
            elif key in {"latitude", "longitude"}:
                resolved[key] = _parse_optional_float(raw_env, field=field)
            else:
                resolved[key] = str(raw_env)
            continue

        if key in run_cfg:
            resolved[key] = run_cfg[key]
            continue

        resolved[key] = default

    return resolved
