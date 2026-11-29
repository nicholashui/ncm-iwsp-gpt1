"""Datetime uses an injected clock and the Hong Kong default."""

from datetime import datetime, timedelta, timezone

import ncm_iwsp_gpt1.tools.datetime as clock_mod
from ncm_iwsp_gpt1.tools.datetime import current_datetime


def test_injected_sunday_in_hong_kong_does_not_read_the_wall_clock(monkeypatch):
    def boom(*_args, **_kwargs):
        raise AssertionError("wall clock")

    monkeypatch.setattr(clock_mod, "_system_now", boom)
    moment = datetime(2026, 11, 29, 9, 0, tzinfo=timezone(timedelta(hours=8)))
    result = current_datetime(now=moment)
    assert result["status"] == "ok"
    assert result["timezone"] == "Asia/Hong_Kong"
    assert result["weekday"] == "Sunday"
    assert result["date"] == "2026-11-29"
    assert result["time"] == "09:00"
    assert result["timestamp"] == "2026-11-29T09:00:00+08:00"
    assert result["weekend_start"] == "2026-11-28"
    assert result["weekend_start_weekday"] == "Saturday"


def test_unknown_zone_is_an_error_and_not_relabeled():
    result = current_datetime("Not/AZone", now=datetime(2026, 11, 29, 9, 0, tzinfo=timezone.utc))
    assert result["status"] == "error"
    assert result["error"] == "unknown timezone"
    assert "timestamp" not in result
    assert "UTC" not in result["error"]
