from __future__ import annotations

from types import SimpleNamespace

import requests

from kanbusclock.discovery import iter_ip_range, probe_pixoo, scan_pixoo_devices


def test_iter_ip_range_start_count():
    ips = iter_ip_range("192.168.0.10", 3)
    assert ips == ["192.168.0.10", "192.168.0.11", "192.168.0.12"]


def test_probe_pixoo_success(monkeypatch):
    class _Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"error_code": 0, "PicId": 123}

    monkeypatch.setattr(requests, "post", lambda *a, **k: _Resp())
    result = probe_pixoo("192.168.0.23", timeout_ms=100)
    assert result.reachable is True
    assert result.error_code == 0
    assert "PicId=123" in result.summary


def test_probe_pixoo_timeout(monkeypatch):
    def _raise(*args, **kwargs):
        raise requests.exceptions.ConnectTimeout("timeout")

    monkeypatch.setattr(requests, "post", _raise)
    result = probe_pixoo("192.168.0.23", timeout_ms=100)
    assert result.reachable is False
    assert result.summary == "ConnectTimeout"


def test_scan_filters_only_reachable(monkeypatch):
    def _fake_probe(ip: str, *, timeout_ms: int):
        reachable = ip.endswith(".11") or ip.endswith(".13")
        return SimpleNamespace(
            ip=ip,
            reachable=reachable,
            latency_ms=1.0,
            error_code=0 if reachable else None,
            summary="ok" if reachable else "timeout",
        )

    monkeypatch.setattr("kanbusclock.discovery.probe_pixoo", _fake_probe)
    results = scan_pixoo_devices(start_ip="192.168.0.10", count=5, timeout_ms=100)
    assert [r.ip for r in results] == ["192.168.0.11", "192.168.0.13"]
