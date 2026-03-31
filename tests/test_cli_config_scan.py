from __future__ import annotations

import json
from pathlib import Path

import pytest

from kanbusclock import cli
from kanbusclock.discovery import ScanResult


def test_run_uses_config_ip_when_no_cli_ip(monkeypatch, tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\ndevice:\n  ip: 192.168.0.66\n", encoding="utf-8")

    called: dict = {}

    async def _fake_run(**kwargs):
        called.update(kwargs)

    monkeypatch.setattr(cli, "run", _fake_run)
    monkeypatch.setattr(
        "sys.argv",
        [
            "kanbus-clock",
            "run",
            "--config",
            str(cfg),
            "--no-repl",
        ],
    )

    cli.main()
    assert called["ip"] == "192.168.0.66"
    assert called["theme"] == "dark"
    assert called["upside_down"] is False


def test_run_cli_ip_overrides_config(monkeypatch, tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\ndevice:\n  ip: 192.168.0.66\n", encoding="utf-8")

    called: dict = {}

    async def _fake_run(**kwargs):
        called.update(kwargs)

    monkeypatch.setattr(cli, "run", _fake_run)
    monkeypatch.setattr(
        "sys.argv",
        [
            "kanbus-clock",
            "run",
            "--config",
            str(cfg),
            "--ip",
            "192.168.0.77",
            "--no-repl",
        ],
    )

    cli.main()
    assert called["ip"] == "192.168.0.77"


def test_run_env_ip_overrides_config(monkeypatch, tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text("version: 1\ndevice:\n  ip: 192.168.0.66\n", encoding="utf-8")

    called: dict = {}

    async def _fake_run(**kwargs):
        called.update(kwargs)

    monkeypatch.setattr(cli, "run", _fake_run)
    monkeypatch.setenv("PIXOO_DEVICE_IP", "192.168.0.88")
    monkeypatch.setattr(
        "sys.argv",
        [
            "kanbus-clock",
            "run",
            "--config",
            str(cfg),
            "--no-repl",
        ],
    )

    cli.main()
    assert called["ip"] == "192.168.0.88"


def test_run_env_overrides_yaml_for_run_options(monkeypatch, tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text(
        "version: 1\n"
        "device:\n"
        "  ip: 192.168.0.66\n"
        "run:\n"
        "  theme: dark\n"
        "  upside_down: true\n",
        encoding="utf-8",
    )

    called: dict = {}

    async def _fake_run(**kwargs):
        called.update(kwargs)

    monkeypatch.setattr(cli, "run", _fake_run)
    monkeypatch.setenv("KANBUS_CLOCK_THEME", "auto")
    monkeypatch.setenv("KANBUS_CLOCK_UPSIDE_DOWN", "false")
    monkeypatch.setattr(
        "sys.argv",
        [
            "kanbus-clock",
            "run",
            "--config",
            str(cfg),
            "--no-repl",
        ],
    )

    cli.main()
    assert called["theme"] == "auto"
    assert called["upside_down"] is False


def test_run_cli_overrides_env_and_yaml(monkeypatch, tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"
    cfg.write_text(
        "version: 1\n"
        "device:\n"
        "  ip: 192.168.0.66\n"
        "run:\n"
        "  theme: dark\n",
        encoding="utf-8",
    )

    called: dict = {}

    async def _fake_run(**kwargs):
        called.update(kwargs)

    monkeypatch.setattr(cli, "run", _fake_run)
    monkeypatch.setenv("KANBUS_CLOCK_THEME", "auto")
    monkeypatch.setattr(
        "sys.argv",
        [
            "kanbus-clock",
            "run",
            "--config",
            str(cfg),
            "--theme",
            "light",
            "--no-repl",
        ],
    )

    cli.main()
    assert called["theme"] == "light"


def test_scan_lists_found_and_does_not_call_run(monkeypatch, capsys):
    def _fake_scan(**kwargs):
        return [
            ScanResult(ip="192.168.0.23", reachable=True, latency_ms=12.3, error_code=0, summary="PicId=9")
        ]

    async def _fake_run(**kwargs):  # pragma: no cover - should never be called
        raise AssertionError("run should not be invoked by scan")

    monkeypatch.setattr(cli, "scan_pixoo_range", _fake_scan)
    monkeypatch.setattr(cli, "run", _fake_run)
    monkeypatch.setattr("sys.argv", ["kanbus-clock", "scan", "--start-ip", "192.168.0.20", "--count", "4"])

    cli.main()
    out = capsys.readouterr().out
    assert "found 1 reachable device" in out
    assert "192.168.0.23" in out


def test_scan_json_output(monkeypatch, capsys):
    def _fake_scan(**kwargs):
        return [
            ScanResult(ip="192.168.0.23", reachable=True, latency_ms=1.0, error_code=0, summary="ok"),
        ]

    monkeypatch.setattr(cli, "scan_pixoo_range", _fake_scan)
    monkeypatch.setattr(
        "sys.argv",
        ["kanbus-clock", "scan", "--start-ip", "192.168.0.20", "--count", "2", "--json"],
    )
    cli.main()
    payload = json.loads(capsys.readouterr().out)
    assert payload["start_ip"] == "192.168.0.20"
    assert payload["devices"][0]["ip"] == "192.168.0.23"


def test_scan_interactive_save_last_yes_wins(monkeypatch, tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"

    def _fake_scan(**kwargs):
        return [
            ScanResult(ip="192.168.0.23", reachable=True, latency_ms=1.0, error_code=0, summary="ok"),
            ScanResult(ip="192.168.0.24", reachable=True, latency_ms=1.1, error_code=0, summary="ok"),
        ]

    answers = iter(["y", "y"])
    monkeypatch.setattr(cli, "scan_pixoo_range", _fake_scan)
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    monkeypatch.setattr(
        "sys.argv",
        ["kanbus-clock", "scan", "--start-ip", "192.168.0.20", "--count", "2", "--config", str(cfg)],
    )

    cli.main()
    text = cfg.read_text(encoding="utf-8")
    assert "ip: 192.168.0.24" in text


def test_scan_non_tty_does_not_write(monkeypatch, tmp_path: Path):
    cfg = tmp_path / "kanbus-clock.yaml"

    def _fake_scan(**kwargs):
        return [
            ScanResult(ip="192.168.0.23", reachable=True, latency_ms=1.0, error_code=0, summary="ok"),
        ]

    monkeypatch.setattr(cli, "scan_pixoo_range", _fake_scan)
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(
        "sys.argv",
        ["kanbus-clock", "scan", "--start-ip", "192.168.0.20", "--count", "2", "--config", str(cfg)],
    )

    cli.main()
    assert not cfg.exists()


def test_scan_no_reachable_shows_failure_summary(monkeypatch, capsys):
    def _fake_scan(**kwargs):
        return [
            ScanResult(ip="192.168.0.20", reachable=False, latency_ms=20.0, summary="ConnectTimeout"),
            ScanResult(ip="192.168.0.21", reachable=False, latency_ms=21.0, summary="ConnectTimeout"),
        ]

    monkeypatch.setattr(cli, "scan_pixoo_range", _fake_scan)
    monkeypatch.setattr("sys.argv", ["kanbus-clock", "scan", "--start-ip", "192.168.0.20", "--count", "2"])
    cli.main()
    out = capsys.readouterr().out
    assert "no reachable Pixoo devices found" in out
    assert "ConnectTimeout=2" in out


def test_scan_show_failures_prints_non_timeout_ips(monkeypatch, capsys):
    def _fake_scan(**kwargs):
        return [
            ScanResult(ip="192.168.0.20", reachable=False, latency_ms=20.0, summary="ConnectTimeout"),
            ScanResult(ip="192.168.0.21", reachable=False, latency_ms=21.0, summary="HTTP404"),
        ]

    monkeypatch.setattr(cli, "scan_pixoo_range", _fake_scan)
    monkeypatch.setattr(
        "sys.argv",
        ["kanbus-clock", "scan", "--start-ip", "192.168.0.20", "--count", "2", "--show-failures"],
    )
    cli.main()
    out = capsys.readouterr().out
    assert "HTTP failure details" in out
    assert "192.168.0.21: HTTP404" in out


def test_scan_defaults_cover_full_subnet(monkeypatch, capsys):
    def _fake_scan(**kwargs):
        assert kwargs["count"] == 254
        assert kwargs["timeout_ms"] == 350
        assert kwargs["workers"] == 32
        return []

    monkeypatch.setattr(cli, "scan_pixoo_range", _fake_scan)
    monkeypatch.setattr(cli, "resolve_scan_start_ip", lambda **kwargs: ("192.168.0.1", "local_subnet"))
    monkeypatch.setattr("sys.argv", ["kanbus-clock", "scan", "--no-save-prompt"])
    cli.main()
    out = capsys.readouterr().out
    assert "using start_ip=192.168.0.1 (source=local_subnet)" in out


def test_run_wraps_unexpected_exception_with_hint(monkeypatch):
    async def _fake_run(**kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr(cli, "run", _fake_run)
    monkeypatch.setattr("sys.argv", ["kanbus-clock", "run", "--ip", "192.168.0.77", "--no-repl"])
    with pytest.raises(SystemExit, match="kanbus-clock run failed for 192.168.0.77"):
        cli.main()
