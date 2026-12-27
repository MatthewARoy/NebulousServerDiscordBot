import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from nebulous_bot import server_monitor
from nebulous_bot.server_monitor import PST, ServerMonitor, last_status_renewal_time


def _pacific(*args):
    return datetime(*args, tzinfo=PST).astimezone(timezone.utc)


@pytest.mark.parametrize("now, expected", [
    (_pacific(2026, 12, 27, 17, 59, 59), _pacific(2026, 12, 26, 18)),
    (_pacific(2026, 12, 27, 18), _pacific(2026, 12, 27, 18)),
    (_pacific(2026, 12, 28, 0, 54), _pacific(2026, 12, 27, 18)),
    # Summer and across both DST changes: still 6pm on the local clock.
    (_pacific(2026, 7, 4, 20), _pacific(2026, 7, 4, 18)),
    (_pacific(2026, 3, 8, 12), _pacific(2026, 3, 7, 18)),
    (_pacific(2026, 11, 1, 12), _pacific(2026, 10, 31, 18)),
])
def test_last_renewal_time(now, expected):
    assert last_status_renewal_time(now) == expected


def _run_update(monkeypatch, now, created_at, tracked=True):
    """Run one status update; return (old message, channel)."""
    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    monkeypatch.setattr(server_monitor, "datetime", FrozenDatetime)

    old = SimpleNamespace(
        id=1,
        author=SimpleNamespace(id=99),
        embeds=[SimpleNamespace(title="Live Server Status")],
        created_at=created_at,
        edit=AsyncMock(),
    )

    async def history(limit):
        yield old

    channel = SimpleNamespace(
        id=5, history=history, send=AsyncMock(return_value=SimpleNamespace(id=2))
    )
    monitor = ServerMonitor.__new__(ServerMonitor)
    monitor.bot = SimpleNamespace(
        get_channel=lambda _id: channel, user=SimpleNamespace(id=99)
    )
    monitor.formatter = object()
    monitor.stable_version = None
    monitor._create_server_status_embed = lambda _formatter: "embed"
    monitor.status_messages = (
        {7: {"message": old, "created_at": created_at}} if tracked else {}
    )
    asyncio.run(monitor._update_status_message_for_server(
        {"guild_id": 7, "status_channel_id": 5}
    ))
    return old, channel


@pytest.mark.parametrize("tracked", [True, False], ids=["running", "after_restart"])
def test_message_is_edited_until_6pm_then_replaced(monkeypatch, tracked):
    created = _pacific(2026, 12, 27, 0, 54)

    old, channel = _run_update(
        monkeypatch, _pacific(2026, 12, 27, 17, 59, 30), created, tracked)
    old.edit.assert_awaited_once_with(embed="embed")
    channel.send.assert_not_awaited()

    old, channel = _run_update(
        monkeypatch, _pacific(2026, 12, 27, 18, 0, 10), created, tracked)
    old.edit.assert_not_awaited()
    channel.send.assert_awaited_once_with(embed="embed")


def test_message_survives_past_midnight(monkeypatch):
    old, channel = _run_update(
        monkeypatch, _pacific(2026, 12, 28, 0, 54), _pacific(2026, 12, 27, 18, 0, 10))
    old.edit.assert_awaited_once()
    channel.send.assert_not_awaited()
