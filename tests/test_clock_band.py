from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from kanbusclock.core import clock_band as cb


def test_resolve_clock_band_explicit_override():
    decision = cb.resolve_clock_band(
        mode="bronze",
        day_band="sand",
        night_band="bronze",
        local_now=datetime(2026, 6, 1, 12, 0, tzinfo=ZoneInfo("America/New_York")),
    )
    assert decision.band == "bronze"
    assert decision.source == "explicit"


def test_compute_seasonal_tz_window_north_and_south_invert():
    local_north = datetime(2026, 6, 21, 18, 0, tzinfo=ZoneInfo("America/New_York"))
    north_window = cb.compute_seasonal_tz_window(local_north)
    assert cb.select_band_for_window(
        local_now=local_north,
        window=north_window,
        day_band="sand",
        night_band="bronze",
    ) == "sand"

    local_south = datetime(2026, 6, 21, 18, 0, tzinfo=ZoneInfo("Australia/Sydney"))
    south_window = cb.compute_seasonal_tz_window(local_south)
    assert cb.select_band_for_window(
        local_now=local_south,
        window=south_window,
        day_band="sand",
        night_band="bronze",
    ) == "bronze"


def test_select_band_for_window_boundaries():
    tz = ZoneInfo("America/New_York")
    sunrise = datetime(2026, 3, 12, 7, 0, tzinfo=tz)
    sunset = datetime(2026, 3, 12, 19, 0, tzinfo=tz)
    window = cb.SunWindow(sunrise=sunrise, sunset=sunset, source="test")

    assert cb.select_band_for_window(
        local_now=sunrise,
        window=window,
        day_band="sand",
        night_band="bronze",
    ) == "sand"
    assert cb.select_band_for_window(
        local_now=sunset,
        window=window,
        day_band="sand",
        night_band="bronze",
    ) == "bronze"


def test_resolve_clock_band_prefers_real_sun_when_location_available(monkeypatch):
    tz = ZoneInfo("America/New_York")
    sunrise = datetime(2026, 3, 12, 7, 0, tzinfo=tz)
    sunset = datetime(2026, 3, 12, 19, 0, tzinfo=tz)

    monkeypatch.setattr(
        cb,
        "compute_real_sun_window",
        lambda **kwargs: cb.SunWindow(sunrise=sunrise, sunset=sunset, source="real_sun"),
    )

    decision = cb.resolve_clock_band(
        mode="auto",
        day_band="sand",
        night_band="bronze",
        local_now=datetime(2026, 3, 12, 12, 0, tzinfo=tz),
        latitude=40.7,
        longitude=-73.9,
    )
    assert decision.band == "sand"
    assert decision.source == "real_sun"
    assert decision.sunrise == sunrise
    assert decision.sunset == sunset


def test_resolve_clock_band_falls_back_to_tz_seasonal_when_real_sun_unavailable(monkeypatch):
    monkeypatch.setattr(cb, "compute_real_sun_window", lambda **kwargs: None)
    decision = cb.resolve_clock_band(
        mode="auto",
        day_band="sand",
        night_band="bronze",
        local_now=datetime(2026, 1, 12, 23, 0, tzinfo=ZoneInfo("America/New_York")),
        latitude=40.7,
        longitude=-73.9,
    )
    assert decision.source == "tz_seasonal"
    assert decision.band in {"sand", "bronze"}


def test_normalize_band_rejects_unknown_band():
    with pytest.raises(ValueError):
        cb.normalize_band("tomato")
