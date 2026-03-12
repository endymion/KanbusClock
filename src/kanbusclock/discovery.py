from __future__ import annotations

from dataclasses import dataclass
import ipaddress
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from typing import Any, Callable

import requests


@dataclass(frozen=True)
class ScanResult:
    ip: str
    reachable: bool
    latency_ms: float
    error_code: int | None = None
    summary: str = ""

_PROBE_COMMANDS: tuple[dict[str, str], ...] = (
    {"Command": "Draw/GetHttpGifId"},
    {"Command": "Channel/GetIndex"},
    {"Command": "Device/GetDeviceTime"},
)


def _next_ip(start_ip: str, offset: int) -> str:
    return str(ipaddress.ip_address(start_ip) + offset)


def iter_ip_range(start_ip: str, count: int) -> list[str]:
    if count <= 0:
        return []
    base = ipaddress.ip_address(start_ip)
    if base.version != 4:
        raise ValueError("start_ip must be IPv4")
    return [str(base + i) for i in range(count)]


def probe_pixoo(ip: str, *, timeout_ms: int = 500) -> ScanResult:
    url = f"http://{ip}/post"
    timeout = max(0.05, timeout_ms / 1000.0)
    last_summary = "ConnectTimeout"
    last_error_code: int | None = None
    last_latency_ms = 0.0
    for payload in _PROBE_COMMANDS:
        started = time.perf_counter()
        try:
            response = requests.post(url, json=payload, timeout=timeout)
            last_latency_ms = (time.perf_counter() - started) * 1000.0
            data: Any
            try:
                data = response.json()
            except Exception:
                data = None
            # Treat any Pixoo-like JSON payload as reachable even when
            # non-200 or with non-zero error_code.
            if isinstance(data, dict) and "error_code" in data:
                try:
                    error_code = int(data.get("error_code"))
                except Exception:
                    error_code = None
                if data.get("PicId") is not None:
                    summary = f"PicId={data.get('PicId')}"
                else:
                    summary = str(data.get("error_message") or "pixoo-json")
                return ScanResult(
                    ip=ip,
                    reachable=True,
                    latency_ms=last_latency_ms,
                    error_code=error_code,
                    summary=summary,
                )
            last_summary = f"HTTP{response.status_code}"
            last_error_code = None
        except Exception as exc:
            last_latency_ms = (time.perf_counter() - started) * 1000.0
            last_summary = type(exc).__name__
            last_error_code = None
    return ScanResult(
        ip=ip,
        reachable=False,
        latency_ms=last_latency_ms,
        error_code=last_error_code,
        summary=last_summary,
    )


def scan_pixoo_devices(*, start_ip: str, count: int = 64, timeout_ms: int = 500) -> list[ScanResult]:
    """Return only reachable Pixoo devices from the scanned range."""

    return [
        result
        for result in scan_pixoo_range(start_ip=start_ip, count=count, timeout_ms=timeout_ms)
        if result.reachable
    ]


def scan_pixoo_range(
    *,
    start_ip: str,
    count: int = 64,
    timeout_ms: int = 500,
    workers: int = 32,
    progress_callback: Callable[[int, int], None] | None = None,
) -> list[ScanResult]:
    """Return all probe attempts (reachable and unreachable) for diagnostics."""

    ips = iter_ip_range(start_ip, count)
    total = len(ips)
    if total == 0:
        return []
    max_workers = max(1, min(int(workers), total))
    done = 0
    indexed: list[tuple[int, ScanResult]] = []

    def _mark_progress() -> None:
        if progress_callback is not None:
            progress_callback(done, total)

    if max_workers == 1:
        for index, ip in enumerate(ips):
            indexed.append((index, probe_pixoo(ip, timeout_ms=timeout_ms)))
            done += 1
            _mark_progress()
    else:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(probe_pixoo, ip, timeout_ms=timeout_ms): index
                for index, ip in enumerate(ips)
            }
            for future in as_completed(futures):
                index = futures[future]
                try:
                    result = future.result()
                except Exception as exc:  # pragma: no cover - defensive
                    result = ScanResult(
                        ip=ips[index],
                        reachable=False,
                        latency_ms=0.0,
                        error_code=None,
                        summary=type(exc).__name__,
                    )
                indexed.append((index, result))
                done += 1
                _mark_progress()

    indexed.sort(key=lambda item: item[0])
    return [result for _, result in indexed]


def summarize_failures(results: list[ScanResult]) -> dict[str, int]:
    """Summarize unreachable probe failures by summary string."""

    counts: Counter[str] = Counter()
    for result in results:
        if result.reachable:
            continue
        key = result.summary or "unknown"
        counts[key] += 1
    return dict(counts)
