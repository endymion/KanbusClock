from __future__ import annotations

from pathlib import Path

import pytest

from kanbusclock.config import (
    ConfigError,
    get_run_config,
    get_config_ip,
    load_config,
    resolve_ip,
    resolve_run_settings,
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


def test_ip_precedence_env_over_yaml(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\ndevice:\n  ip: 192.168.0.10\n", encoding="utf-8")
    ip, source = resolve_ip(
        cli_ip=None,
        config_path=cfg,
        env={"PIXOO_DEVICE_IP": "192.168.0.99"},
    )
    assert ip == "192.168.0.99"
    assert source == "env"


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


def test_get_run_config_parses_types(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text(
        "\n".join(
            [
                "version: 1",
                "run:",
                "  fps: 7",
                "  transition_ms: 1500",
                "  root: /tmp/workspace",
                "  auto_info_seconds: 12.5",
                "  history_file: ~/.pypixoo/custom_history",
                "  theme: auto",
                "  theme_check_seconds: 9",
                "  night_shift: false",
                "  clock_band: bronze",
                "  day_band: sand",
                "  night_band: bronze",
                "  latitude: 40.71",
                "  longitude: -73.98",
                "  clock_band_check_seconds: 90",
                "  react_clock: true",
                "  react_second_hand: false",
                "  react_frame_workers: 4",
                "  upside_down: true",
                "  debug: true",
                "  no_repl: true",
            ]
        ),
        encoding="utf-8",
    )
    data = load_config(cfg)
    run_cfg = get_run_config(data)
    assert run_cfg["fps"] == 7
    assert run_cfg["auto_info_seconds"] == 12.5
    assert run_cfg["theme"] == "auto"
    assert run_cfg["night_shift"] is False
    assert run_cfg["clock_band"] == "bronze"
    assert run_cfg["latitude"] == 40.71
    assert run_cfg["react_second_hand"] is False
    assert run_cfg["upside_down"] is True


def test_resolve_run_settings_cli_env_yaml_defaults(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text(
        "\n".join(
            [
                "version: 1",
                "run:",
                "  fps: 7",
                "  theme: dark",
                "  root: /tmp/yaml-root",
                "  upside_down: true",
            ]
        ),
        encoding="utf-8",
    )

    resolved = resolve_run_settings(
        cli_values={
            "fps": 9,
            "transition_ms": None,
            "root": None,
            "auto_info_seconds": None,
            "history_file": None,
            "theme": None,
            "theme_check_seconds": None,
            "night_shift": None,
            "clock_band": None,
            "day_band": None,
            "night_band": None,
            "latitude": None,
            "longitude": None,
            "clock_band_check_seconds": None,
            "react_clock": None,
            "react_second_hand": None,
            "react_frame_workers": None,
            "upside_down": None,
            "debug": None,
            "no_repl": None,
        },
        config_path=cfg,
        env={
            "KANBUS_CLOCK_THEME": "auto",
            "KANBUS_CLOCK_ROOT": "/tmp/env-root",
            "KANBUS_CLOCK_UPSIDE_DOWN": "false",
        },
    )
    # CLI
    assert resolved["fps"] == 9
    # env over yaml
    assert resolved["theme"] == "auto"
    assert resolved["root"] == "/tmp/env-root"
    assert resolved["upside_down"] is False
    # defaults still present
    assert resolved["day_band"] == "sand"
    assert resolved["night_band"] == "bronze"


def test_resolve_run_settings_invalid_env_raises(tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        resolve_run_settings(
            cli_values={key: None for key in (
                "fps",
                "transition_ms",
                "root",
                "auto_info_seconds",
                "history_file",
                "theme",
                "theme_check_seconds",
                "night_shift",
                "clock_band",
                "day_band",
                "night_band",
                "latitude",
                "longitude",
                "clock_band_check_seconds",
                "react_clock",
                "react_second_hand",
                "react_frame_workers",
                "upside_down",
                "debug",
                "no_repl",
            )},
            config_path=cfg,
            env={"KANBUS_CLOCK_FPS": "not-a-number"},
        )
