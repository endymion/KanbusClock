from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys

from kanbusclock.apps.kanbus_clock import run
from kanbusclock.config import (
    DEFAULT_CONFIG_PATH,
    resolve_ip,
    resolve_run_settings,
    resolve_scan_start_ip,
    write_config_ip,
)
from kanbusclock.discovery import ScanResult, scan_pixoo_range, summarize_failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kanbus-clock", description="KanbusClock CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Run kanbus clock")
    run_p.add_argument("--ip", default=None)
    run_p.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    run_p.add_argument("--fps", type=int, default=None)
    run_p.add_argument("--transition-ms", type=int, default=None)
    run_p.add_argument("--root", default=None)
    run_p.add_argument("--auto-info-seconds", type=float, default=None)
    run_p.add_argument("--history-file", default=None)
    run_p.add_argument("--theme", choices=("auto", "dark", "light"), default=None)
    run_p.add_argument("--theme-check-seconds", type=float, default=None)
    run_p.add_argument("--night-shift", action=argparse.BooleanOptionalAction, default=None)
    run_p.add_argument(
        "--clock-band",
        choices=("auto", "sand", "bronze", "blue", "red", "yellow", "indigo", "plum"),
        default=None,
    )
    run_p.add_argument(
        "--day-band",
        choices=("sand", "bronze", "blue", "red", "yellow", "indigo", "plum"),
        default=None,
    )
    run_p.add_argument(
        "--night-band",
        choices=("sand", "bronze", "blue", "red", "yellow", "indigo", "plum"),
        default=None,
    )
    run_p.add_argument("--latitude", type=float, default=None)
    run_p.add_argument("--longitude", type=float, default=None)
    run_p.add_argument("--clock-band-check-seconds", type=float, default=None)
    run_p.add_argument("--react-clock", action=argparse.BooleanOptionalAction, default=None)
    run_p.add_argument("--react-second-hand", action=argparse.BooleanOptionalAction, default=None)
    run_p.add_argument("--react-frame-workers", type=int, default=None)
    group = run_p.add_mutually_exclusive_group()
    group.add_argument("--upside-down", dest="upside_down", action="store_true")
    group.add_argument("--right-side-up", dest="upside_down", action="store_false")
    run_p.set_defaults(upside_down=None)
    run_p.add_argument("--debug", action=argparse.BooleanOptionalAction, default=None)
    run_p.add_argument("--no-repl", action="store_true", default=None)

    scan_p = sub.add_parser("scan", help="Scan for reachable Pixoo devices")
    scan_p.add_argument("--start-ip", default=None)
    scan_p.add_argument("--count", type=int, default=254)
    scan_p.add_argument("--timeout-ms", type=int, default=350)
    scan_p.add_argument("--workers", type=int, default=32)
    scan_p.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    scan_p.add_argument("--no-save-prompt", action="store_true")
    scan_p.add_argument("--show-failures", action="store_true")
    scan_p.add_argument("--json", action="store_true")
    return parser


def _print_scan_text(
    results: list[ScanResult],
    *,
    start_ip: str,
    count: int,
    timeout_ms: int,
    failure_summary: dict[str, int],
    attempts: list[ScanResult],
    show_failures: bool,
) -> None:
    print(f"scan: start={start_ip} count={count} timeout_ms={timeout_ms}")
    if not results:
        print("scan: no reachable Pixoo devices found")
        if failure_summary:
            failures = ", ".join(f"{name}={n}" for name, n in sorted(failure_summary.items()))
            print(f"scan: failure summary: {failures}")
        if show_failures:
            details = [
                item
                for item in attempts
                if (not item.reachable) and item.summary.startswith("HTTP")
            ]
            if details:
                print("scan: HTTP failure details (possible non-Pixoo web hosts):")
                for item in details:
                    print(f"  - {item.ip}: {item.summary}")
        print("scan: hint: increase range with --count (e.g. 254) or choose a different --start-ip")
        return
    print(f"scan: found {len(results)} reachable device(s)")
    for item in results:
        print(f"- {item.ip} latency_ms={item.latency_ms:.1f} summary={item.summary}")


def _print_scan_json(
    results: list[ScanResult],
    *,
    start_ip: str,
    count: int,
    timeout_ms: int,
    attempted: int,
    failure_summary: dict[str, int],
) -> None:
    payload = {
        "start_ip": start_ip,
        "count": count,
        "timeout_ms": timeout_ms,
        "attempted": attempted,
        "failure_summary": failure_summary,
        "devices": [
            {
                "ip": item.ip,
                "latency_ms": round(item.latency_ms, 3),
                "reachable": item.reachable,
                "error_code": item.error_code,
                "summary": item.summary,
            }
            for item in results
        ],
    }
    print(json.dumps(payload, indent=2))


def _interactive_save(results: list[ScanResult], *, config_path: Path) -> None:
    if not sys.stdin.isatty():
        return
    for item in results:
        answer = input(f"Set {item.ip} as device.ip in {config_path}? [y/N] ").strip().lower()
        if answer in {"y", "yes"}:
            write_config_ip(config_path, item.ip)
            print(f"config: wrote device.ip={item.ip} to {config_path}")


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "run":
        config_path = Path(args.config).expanduser()
        ip, source = resolve_ip(
            cli_ip=args.ip,
            config_path=config_path,
        )
        run_settings = resolve_run_settings(
            cli_values={
                "fps": args.fps,
                "transition_ms": args.transition_ms,
                "root": args.root,
                "auto_info_seconds": args.auto_info_seconds,
                "history_file": args.history_file,
                "theme": args.theme,
                "theme_check_seconds": args.theme_check_seconds,
                "night_shift": args.night_shift,
                "clock_band": args.clock_band,
                "day_band": args.day_band,
                "night_band": args.night_band,
                "latitude": args.latitude,
                "longitude": args.longitude,
                "clock_band_check_seconds": args.clock_band_check_seconds,
                "react_clock": args.react_clock,
                "react_second_hand": args.react_second_hand,
                "react_frame_workers": args.react_frame_workers,
                "upside_down": args.upside_down,
                "debug": args.debug,
                "no_repl": args.no_repl,
            },
            config_path=config_path,
        )
        print(f"kanbus-clock run: using ip={ip} (source={source})")
        try:
            asyncio.run(
                run(
                    ip=ip,
                    fps=max(1, int(run_settings["fps"])),
                    transition_ms=max(1, int(run_settings["transition_ms"])),
                    root=Path(str(run_settings["root"])).expanduser().resolve(),
                    auto_info_seconds=max(0.1, float(run_settings["auto_info_seconds"])),
                    history_file=Path(str(run_settings["history_file"])).expanduser(),
                    theme=str(run_settings["theme"]),
                    theme_check_seconds=max(1.0, float(run_settings["theme_check_seconds"])),
                    night_shift=bool(run_settings["night_shift"]),
                    clock_band=run_settings["clock_band"],
                    day_band=str(run_settings["day_band"]),
                    night_band=str(run_settings["night_band"]),
                    latitude=run_settings["latitude"],
                    longitude=run_settings["longitude"],
                    clock_band_check_seconds=max(1.0, float(run_settings["clock_band_check_seconds"])),
                    react_clock=bool(run_settings["react_clock"]),
                    react_second_hand=bool(run_settings["react_second_hand"]),
                    react_frame_workers=max(1, int(run_settings["react_frame_workers"])),
                    upside_down=bool(run_settings["upside_down"]),
                    debug=bool(run_settings["debug"]),
                    no_repl=bool(run_settings["no_repl"]),
                )
            )
        except SystemExit:
            raise
        except Exception as exc:
            raise SystemExit(
                f"kanbus-clock run failed for {ip}: {type(exc).__name__}: {exc}\n"
                "Try: kanbus-clock scan --start-ip <candidate> --count 254"
            ) from exc
    elif args.command == "scan":
        config_path = Path(args.config).expanduser()
        start_ip, source = resolve_scan_start_ip(
            cli_start_ip=args.start_ip,
            config_path=config_path,
        )
        if not args.json:
            print(f"kanbus-clock scan: using start_ip={start_ip} (source={source})")
        count = max(1, int(args.count))
        timeout_ms = max(50, int(args.timeout_ms))
        workers = max(1, int(args.workers))
        if not args.json:
            print(f"scan: probing with workers={workers}")

        progress_step = max(1, count // 8)
        _progress_state = {"last": 0}

        def _progress(done: int, total: int) -> None:
            if args.json:
                return
            if done == total or (done - _progress_state["last"]) >= progress_step:
                _progress_state["last"] = done
                print(f"scan: progress {done}/{total}")

        attempts = scan_pixoo_range(
            start_ip=start_ip,
            count=count,
            timeout_ms=timeout_ms,
            workers=workers,
            progress_callback=_progress,
        )
        results = [item for item in attempts if item.reachable]
        failure_summary = summarize_failures(attempts)
        if args.json:
            _print_scan_json(
                results,
                start_ip=start_ip,
                count=count,
                timeout_ms=timeout_ms,
                attempted=len(attempts),
                failure_summary=failure_summary,
            )
        else:
            _print_scan_text(
                results,
                start_ip=start_ip,
                count=count,
                timeout_ms=timeout_ms,
                failure_summary=failure_summary,
                attempts=attempts,
                show_failures=bool(args.show_failures),
            )
        if (not args.no_save_prompt) and (not args.json):
            _interactive_save(results, config_path=config_path)


if __name__ == "__main__":
    main()
