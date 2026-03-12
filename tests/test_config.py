from __future__ import annotations

from pathlib import Path

import pytest

from kanbusclock.config import (
    ConfigError,
    get_config_ip,
    load_config,
    resolve_ip,
    resolve_scan_start_ip,
    subnet_start_ip,
    write_config_ip,
)


def test_load_ip_from_yaml(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\ndevice:\n  ip: 192.168.0.55\n", encoding="utf-8")
    data = load_config(cfg)
    assert get_config_ip(data) == "192.168.0.55"


def test_ip_precedence_cli_over_yaml_env(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\ndevice:\n  ip: 192.168.0.10\n", encoding="utf-8")
    ip, source = resolve_ip(
        cli_ip="192.168.0.77",
        config_path=cfg,
        env={"PIXOO_DEVICE_IP": "192.168.0.99"},
    )
    assert ip == "192.168.0.77"
    assert source == "cli"


def test_ip_precedence_yaml_over_env(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\ndevice:\n  ip: 192.168.0.10\n", encoding="utf-8")
    ip, source = resolve_ip(
        cli_ip=None,
        config_path=cfg,
        env={"PIXOO_DEVICE_IP": "192.168.0.99"},
    )
    assert ip == "192.168.0.10"
    assert source == "config"


def test_env_fallback_when_yaml_missing(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    ip, source = resolve_ip(
        cli_ip=None,
        config_path=cfg,
        env={"PIXOO_IP": "192.168.0.23"},
    )
    assert ip == "192.168.0.23"
    assert source == "env"


def test_invalid_yaml_raises(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("device: [", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(cfg)


def test_invalid_ip_in_yaml_raises(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\ndevice:\n  ip: nope\n", encoding="utf-8")
    data = load_config(cfg)
    with pytest.raises(ConfigError):
        get_config_ip(data)


def test_write_config_ip_creates_file(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    write_config_ip(cfg, "192.168.0.42")
    content = cfg.read_text(encoding="utf-8")
    assert "version: 1" in content
    assert "ip: 192.168.0.42" in content


def test_subnet_start_ip_returns_dot_one():
    assert subnet_start_ip("192.168.0.23") == "192.168.0.1"


def test_resolve_scan_start_ip_prefers_local_subnet(monkeypatch, tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\ndevice:\n  ip: 10.0.0.55\n", encoding="utf-8")
    monkeypatch.setattr("kanbusclock.config.detect_local_ipv4", lambda: "192.168.0.39")
    ip, source = resolve_scan_start_ip(cli_start_ip=None, config_path=cfg)
    assert ip == "192.168.0.1"
    assert source == "local_subnet"


def test_resolve_scan_start_ip_uses_cli_when_provided(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    ip, source = resolve_scan_start_ip(cli_start_ip="192.168.55.1", config_path=cfg)
    assert ip == "192.168.55.1"
    assert source == "cli"


def test_resolve_scan_start_ip_falls_back_to_config_subnet(monkeypatch, tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\ndevice:\n  ip: 172.16.9.20\n", encoding="utf-8")
    monkeypatch.setattr("kanbusclock.config.detect_local_ipv4", lambda: None)
    ip, source = resolve_scan_start_ip(cli_start_ip=None, config_path=cfg)
    assert ip == "172.16.9.1"
    assert source == "config_subnet"
