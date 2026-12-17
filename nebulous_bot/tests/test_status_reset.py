"""Daily status-message reset lands on 7pm Pacific wall-clock time."""
from datetime import datetime, timezone

from nebulous_bot.config import Config
from nebulous_bot.server_monitor import PST, last_status_reset


def _pac(y, m, d, h, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=PST)


def test_default_reset_hour_is_7pm():
    assert Config.STATUS_MESSAGE_RESET_HOUR == 19


def test_before_7pm_uses_yesterdays_reset():
    assert last_status_reset(_pac(2026, 12, 16, 18, 59)) == _pac(2026, 12, 15, 19)


def test_at_7pm_uses_todays_reset():
    assert last_status_reset(_pac(2026, 12, 16, 19, 0)) == _pac(2026, 12, 16, 19)


def test_utc_input_on_next_calendar_day():
    # 2026-12-17 05:00 UTC is 2026-12-16 21:00 PST.
    now = datetime(2026, 12, 17, 5, 0, tzinfo=timezone.utc)
    assert last_status_reset(now) == _pac(2026, 12, 16, 19)


def test_winter_pst_offset():
    # 7pm PST (UTC-8) is 03:00 UTC the next day.
    reset = last_status_reset(_pac(2026, 1, 10, 20))
    assert reset.astimezone(timezone.utc) == datetime(2026, 1, 11, 3, 0, tzinfo=timezone.utc)


def test_summer_pdt_offset():
    # 7pm PDT (UTC-7) is 02:00 UTC the next day.
    reset = last_status_reset(_pac(2026, 7, 10, 20))
    assert reset.astimezone(timezone.utc) == datetime(2026, 7, 11, 2, 0, tzinfo=timezone.utc)


def test_across_dst_change_stays_on_wall_clock():
    # DST ends 2026-11-01; just after midnight the previous reset is 7pm PDT on Oct 31.
    reset = last_status_reset(_pac(2026, 11, 1, 1, 30))
    assert reset == _pac(2026, 10, 31, 19)
    assert reset.astimezone(timezone.utc) == datetime(2026, 11, 1, 2, 0, tzinfo=timezone.utc)


def test_1am_message_goes_stale_at_7pm_same_day():
    created = _pac(2026, 12, 16, 1, 0)
    assert not created < last_status_reset(_pac(2026, 12, 16, 18, 59))
    assert created < last_status_reset(_pac(2026, 12, 16, 19, 0))
