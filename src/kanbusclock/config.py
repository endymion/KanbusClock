from __future__ import annotations

import os
import socket
from pathlib import Path
from typing import Any
import ipaddress

import yaml

DEFAULT_IP = "192.168.0.37"
DEFAULT_CONFIG_PATH = Path("kanbus-clock.yaml")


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


def resolve_ip(
    *,
    cli_ip: str | None,
    config_path: Path,
    env: dict[str, str] | None = None,
    default_ip: str = DEFAULT_IP,
) -> tuple[str, str]:
    if cli_ip:
        return _validate_ipv4(cli_ip, field="--ip"), "cli"

    cfg = load_config(config_path)
    cfg_ip = get_config_ip(cfg)
    if cfg_ip:
        return cfg_ip, "config"

    source_env = env or os.environ
    env_ip = source_env.get("PIXOO_DEVICE_IP") or source_env.get("PIXOO_IP")
    if env_ip:
        return _validate_ipv4(env_ip, field="env IP"), "env"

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
