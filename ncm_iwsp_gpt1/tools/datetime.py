"""Timezone-aware clock for the read-only tool loop.

The default zone is Asia/Hong_Kong. An unknown zone is an error. Tests pass
an injected ``now`` so they do not read the wall clock.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ncm_iwsp_gpt1.tools.schema import DEFAULT_TIMEZONE

_WEEKDAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


def _zone(name: str):
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return None


def _stamp(moment: datetime) -> str:
    offset = moment.utcoffset() or timedelta(0)
    total = int(offset.total_seconds())
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    hours, rem = divmod(total, 3600)
    minutes = rem // 60
    base = moment.replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M:%S")
    return "%s%s%02d:%02d" % (base, sign, hours, minutes)


def _weekend(moment: datetime) -> tuple[str, str, str, str]:
    weekday = moment.weekday()
    if weekday >= 5:
        start = moment.date() - timedelta(days=weekday - 5)
    else:
        start = moment.date() + timedelta(days=5 - weekday)
    end = start + timedelta(days=1)
    return (
        start.isoformat(),
        _WEEKDAYS[start.weekday()],
        end.isoformat(),
        _WEEKDAYS[end.weekday()],
    )


def _system_now(zone):
    """Wall clock in ``zone``. Tests replace this; tool cases pass ``now`` instead."""
    return datetime.now(zone)


def current_datetime(timezone_name: str | None = None, *, now: datetime | None = None) -> dict:
    """Return the current moment in an IANA timezone.

    ``now`` is the injected clock. When it is omitted, the system clock is read
    in the requested zone. A naive ``now`` is rejected so the zone is never
    guessed.
    """
    name = timezone_name or DEFAULT_TIMEZONE
    if not isinstance(name, str) or not name.strip() or any(char.isspace() for char in name):
        return {"status": "error", "error": "unknown timezone"}
    name = name.strip()
    zone = _zone(name)
    if zone is None:
        return {"status": "error", "error": "unknown timezone", "timezone": name}
    if now is None:
        moment = _system_now(zone)
    else:
        if now.tzinfo is None or now.utcoffset() is None:
            return {"status": "error", "error": "clock must include a timezone", "timezone": name}
        moment = now.astimezone(zone)
    start, start_name, end, end_name = _weekend(moment)
    return {
        "status": "ok",
        "timestamp": _stamp(moment),
        "date": moment.date().isoformat(),
        "time": moment.strftime("%H:%M"),
        "weekday": _WEEKDAYS[moment.weekday()],
        "timezone": name,
        "weekend_start": start,
        "weekend_start_weekday": start_name,
        "weekend_end": end,
        "weekend_end_weekday": end_name,
    }
