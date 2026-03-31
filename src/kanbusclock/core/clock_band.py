from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Optional

try:  # pragma: no cover - optional dependency guard
    from astral import Observer
    from astral.sun import sun
except Exception:  # pragma: no cover - optional dependency guard
    Observer = None  # type: ignore[assignment]
    sun = None  # type: ignore[assignment]


SUPPORTED_BANDS = ("sand", "bronze", "blue", "red", "yellow", "indigo", "plum")


@dataclass(frozen=True)
class SunWindow:
    sunrise: datetime
    sunset: datetime
    source: str


@dataclass(frozen=True)
class ClockBandDecision:
    band: str
    source: str
    sunrise: Optional[datetime] = None
    sunset: Optional[datetime] = None


def normalize_band(band: str) -> str:
    normalized = (band or "").strip().lower()
    if normalized not in SUPPORTED_BANDS:
        raise ValueError(f"Unsupported clock band: {band}")
    return normalized


def _resolve_hemisphere(tz_name: str) -> str:
    south_prefixes = (
        "Australia/",
        "Antarctica/",
        "America/Argentina",
        "America/Santiago",
        "America/Montevideo",
        "America/Sao_Paulo",
        "America/Asuncion",
        "Pacific/Auckland",
        "Pacific/Chatham",
        "Pacific/Fiji",
        "Pacific/Tongatapu",
        "Pacific/Apia",
    )
    for prefix in south_prefixes:
        if tz_name.startswith(prefix):
            return "south"
    return "north"


def _float_hour_to_datetime(local_date: date, tzinfo, hour_float: float) -> datetime:
    hour_float = max(0.0, min(23.9997222222, hour_float))
    whole_hours = int(hour_float)
    minute_float = (hour_float - whole_hours) * 60.0
    whole_minutes = int(minute_float)
    second_float = (minute_float - whole_minutes) * 60.0
    whole_seconds = int(second_float)
    microseconds = int(round((second_float - whole_seconds) * 1_000_000))
    if microseconds == 1_000_000:
        whole_seconds += 1
        microseconds = 0
    return datetime.combine(
        local_date,
        time(hour=whole_hours, minute=whole_minutes, second=whole_seconds, microsecond=microseconds),
        tzinfo=tzinfo,
    )


def compute_real_sun_window(local_date: date, tzinfo, latitude: float, longitude: float) -> Optional[SunWindow]:
    if Observer is None or sun is None:
        return None
    try:
        observer = Observer(latitude=latitude, longitude=longitude)
        values = sun(observer, date=local_date, tzinfo=tzinfo)
    except Exception:
        return None
    sunrise = values.get("sunrise")
    sunset = values.get("sunset")
    if sunrise is None or sunset is None:
        return None
    return SunWindow(sunrise=sunrise, sunset=sunset, source="real_sun")


def compute_seasonal_tz_window(local_dt: datetime) -> SunWindow:
    tz_name = str(local_dt.tzinfo or "")
    hemisphere = _resolve_hemisphere(tz_name)
    day_of_year = local_dt.timetuple().tm_yday
    solstice_day = 172 if hemisphere == "north" else 355
    phase = (2.0 * math.pi * (day_of_year - solstice_day)) / 365.25
    daylight_hours = 12.0 + (2.5 * math.cos(phase))
    dst = local_dt.dst()
    dst_shift = 1.0 if dst is not None and dst != timedelta(0) else 0.0

    sunrise_hour = 12.0 - (daylight_hours / 2.0) + dst_shift
    sunset_hour = 12.0 + (daylight_hours / 2.0) + dst_shift

    sunrise = _float_hour_to_datetime(local_dt.date(), local_dt.tzinfo, sunrise_hour)
    sunset = _float_hour_to_datetime(local_dt.date(), local_dt.tzinfo, sunset_hour)
    return SunWindow(sunrise=sunrise, sunset=sunset, source="tz_seasonal")


def select_band_for_window(
    *,
    local_now: datetime,
    window: SunWindow,
    day_band: str,
    night_band: str,
) -> str:
    return day_band if window.sunrise <= local_now < window.sunset else night_band


def resolve_clock_band(
    *,
    mode: str,
    day_band: str,
    night_band: str,
    local_now: Optional[datetime] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> ClockBandDecision:
    normalized_mode = (mode or "auto").strip().lower()
    normalized_day = normalize_band(day_band)
    normalized_night = normalize_band(night_band)
    now = local_now if local_now is not None else datetime.now().astimezone()
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.now().astimezone().tzinfo)

    if normalized_mode != "auto":
        return ClockBandDecision(band=normalize_band(normalized_mode), source="explicit")

    real = None
    if latitude is not None and longitude is not None:
        real = compute_real_sun_window(
            local_date=now.date(),
            tzinfo=now.tzinfo,
            latitude=float(latitude),
            longitude=float(longitude),
        )
    if real is not None:
        return ClockBandDecision(
            band=select_band_for_window(
                local_now=now,
                window=real,
                day_band=normalized_day,
                night_band=normalized_night,
            ),
            source=real.source,
            sunrise=real.sunrise,
            sunset=real.sunset,
        )

    seasonal = compute_seasonal_tz_window(now)
    return ClockBandDecision(
        band=select_band_for_window(
            local_now=now,
            window=seasonal,
            day_band=normalized_day,
            night_band=normalized_night,
        ),
        source=seasonal.source,
        sunrise=seasonal.sunrise,
        sunset=seasonal.sunset,
    )
