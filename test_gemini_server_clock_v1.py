"""Offline tests for gemini.py broker server-clock handling (no MT5 connection, no orders).

FakeMT5 copies the behaviour measured read-only on 2026-12-18 (terminal D:\\XM2, host UTC+8):
- deal.time / position.time / tick.time are server-clock seconds (signal log: order sent 01:17:00Z,
  deal.time 03:17 on 2026-12-04, winter UTC+2);
- history_deals_get uses an aware datetime's epoch as is, and reads a naive one as host local time.
"""
import csv
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

import gemini

UTC = timezone.utc
HOST = timezone(timedelta(hours=8))


def server_epoch(true_utc, offset_h):
    return int((true_utc + timedelta(hours=offset_h)).timestamp())


class FakeMT5:
    DEAL_ENTRY_IN = 0

    def __init__(self, deals=(), positions=(), tick_time=None):
        self.deals, self.positions, self.tick_time = list(deals), list(positions), tick_time

    @staticmethod
    def _epoch(value):
        return value.timestamp() if value.tzinfo else value.replace(tzinfo=HOST).timestamp()

    def history_deals_get(self, start, end):
        a, b = self._epoch(start), self._epoch(end)
        return tuple(d for d in self.deals if a <= d.time <= b)

    def positions_get(self, symbol=None):
        return tuple(self.positions)

    def symbol_info_tick(self, symbol):
        return None if self.tick_time is None else SimpleNamespace(time=self.tick_time)

    def last_error(self):
        return (0, "ok")


def deal(time, profit, entry=1, ticket=1):
    return SimpleNamespace(time=time, profit=profit, swap=0.0, commission=0.0, fee=0.0, entry=entry,
                           symbol=gemini.SYMBOL, magic=gemini.MAGIC_NUMBER, ticket=ticket, order=ticket,
                           position_id=ticket, reason=4, volume=0.01, price=1.0, comment="")


def old_daily_realized_pnl(fake, true_now):
    """The pre-fix code path: naive host-local datetime.now() and host midnight."""
    now = true_now.astimezone(HOST).replace(tzinfo=None)
    day_start = datetime(now.year, now.month, now.day)
    return sum(d.profit for d in fake.history_deals_get(day_start, now))


class ServerClockTests(unittest.TestCase):
    def run_at(self, true_now, fake):
        return patch.multiple(gemini, utc_now=lambda: true_now, mt5=fake)

    def test_offsets_winter_summer_and_switch(self):
        cases = [(datetime(2026, 12, 4, 1, 30, tzinfo=UTC), 2), (datetime(2026, 7, 1, 12, 0, tzinfo=UTC), 3),
                 (datetime(2026, 10, 25, 0, 59, tzinfo=UTC), 3), (datetime(2026, 10, 25, 1, 0, tzinfo=UTC), 2),
                 (datetime(2027, 3, 28, 0, 59, tzinfo=UTC), 2), (datetime(2027, 3, 28, 1, 0, tzinfo=UTC), 3)]
        for true_now, off in cases:
            with self.run_at(true_now, FakeMT5()):
                self.assertEqual(gemini.server_clock_now(), true_now + timedelta(hours=off), true_now)

    def test_loss_in_last_three_hours_is_counted(self):
        now = datetime(2026, 12, 4, 1, 30, tzinfo=UTC)          # 2026-12-04 case, winter +2
        fake = FakeMT5([deal(server_epoch(now - timedelta(minutes=3), 2), -60.0)])
        with self.run_at(now, fake):
            self.assertEqual(gemini.get_daily_realized_pnl(), -60.0)
        self.assertEqual(old_daily_realized_pnl(fake, now), 0)  # the bug: old window misses it
        summer = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)
        fake = FakeMT5([deal(server_epoch(summer - timedelta(hours=2, minutes=50), 3), -40.0)])
        with self.run_at(summer, fake):
            self.assertEqual(gemini.get_daily_realized_pnl(), -40.0)

    def test_server_midnight_boundary(self):
        before = datetime(2026, 12, 3, 21, 59, tzinfo=UTC)     # server 23:59
        after = datetime(2026, 12, 3, 22, 1, tzinfo=UTC)       # server 00:01 next day
        fake = FakeMT5([deal(server_epoch(datetime(2026, 12, 3, 21, 50, tzinfo=UTC), 2), -30.0)])
        with self.run_at(before, fake):
            self.assertEqual(gemini.get_daily_realized_pnl(), -30.0)
        with self.run_at(after, fake):
            self.assertEqual(gemini.get_daily_realized_pnl(), 0)
        summer_after = datetime(2026, 7, 1, 21, 1, tzinfo=UTC)  # server 00:01, summer +3
        fake = FakeMT5([deal(server_epoch(datetime(2026, 7, 1, 20, 50, tzinfo=UTC), 3), -30.0)])
        with self.run_at(summer_after, fake):
            self.assertEqual(gemini.get_daily_realized_pnl(), 0)

    def test_five_percent_trigger(self):
        now = datetime(2026, 12, 4, 10, 0, tzinfo=UTC)
        balance = 1000.0
        for losses, expect in (([-30.0, -19.99], False), ([-30.0, -20.0], True)):
            fake = FakeMT5([deal(server_epoch(now - timedelta(minutes=5 + i), 2), p, ticket=i)
                            for i, p in enumerate(losses)])
            with self.run_at(now, fake):
                pnl = gemini.get_daily_realized_pnl()
            self.assertEqual(pnl <= -balance * gemini.MAX_DAILY_LOSS_PCT, expect, losses)

    def test_entry_count_uses_same_window(self):
        now = datetime(2026, 12, 4, 1, 30, tzinfo=UTC)
        fake = FakeMT5([deal(server_epoch(now - timedelta(minutes=10), 2), 0.0, entry=0)])
        with self.run_at(now, fake):
            self.assertEqual(gemini.get_daily_entry_count(), 1)

    def test_sync_sees_fresh_deal_and_cooldown_starts_at_real_exit(self):
        now = datetime(2026, 12, 4, 1, 30, tzinfo=UTC)
        exit_true = now - timedelta(minutes=3)
        fake = FakeMT5([deal(server_epoch(exit_true, 2), -60.0, ticket=7)], tick_time=server_epoch(now, 2))
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, "hist.csv")
            with self.run_at(now, fake), patch.multiple(gemini, TRADE_HISTORY_LOG_FILE=log, RUNTIME_RUN=None):
                gemini.sync_trade_history()
                with open(log, newline="", encoding="utf-8") as f:
                    self.assertEqual(len(list(csv.DictReader(f))), 1)
                guard = gemini.get_runtime_risk_guard(gemini.server_clock_now())
        self.assertFalse(guard["allow_entry"])
        self.assertAlmostEqual(guard["minutes_since_loss"], 3.0)

    def test_timeout_uses_server_clock(self):
        now = datetime(2026, 12, 4, 10, 0, tzinfo=UTC)
        for held, closes in ((gemini.MAX_HOLD_MINUTES + 1, True), (gemini.MAX_HOLD_MINUTES - 1, False)):
            pos = SimpleNamespace(ticket=1, magic=gemini.MAGIC_NUMBER, time=server_epoch(now - timedelta(minutes=held), 2))
            closed = []
            with self.run_at(now, FakeMT5(positions=[pos])), patch.multiple(
                    gemini, DRY_RUN=False, close_position=lambda p: closed.append(p) or True):
                gemini.manage_open_positions()
            self.assertEqual(bool(closed), closes, held)

    def test_clock_ahead_fails_closed(self):
        now = datetime(2026, 12, 4, 10, 0, tzinfo=UTC)
        with self.run_at(now, FakeMT5(tick_time=server_epoch(now, 3))):
            with self.assertRaises(gemini.TradingSafetyError):
                gemini.check_server_clock()
        with self.run_at(now, FakeMT5(tick_time=server_epoch(now - timedelta(hours=40), 2))):
            gemini.check_server_clock()                         # stale weekend tick is fine


if __name__ == "__main__":
    unittest.main()
