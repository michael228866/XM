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
                guard = gemini.get_runtime_risk_guard(gemini.server_clock_now())  # as the live loop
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

    def test_durations_across_dst_switch(self):
        # Codex r1 counter-examples: spring 00:50Z->01:30Z is 40 min (no close); autumn 00:20Z->02:00Z is 100 min.
        for entry, now, closes in ((datetime(2027, 3, 28, 0, 50, tzinfo=UTC), datetime(2027, 3, 28, 1, 30, tzinfo=UTC), False),
                                   (datetime(2026, 10, 25, 0, 20, tzinfo=UTC), datetime(2026, 10, 25, 2, 0, tzinfo=UTC), True)):
            off = entry.astimezone(gemini.SERVER_TIMEZONE).utcoffset()
            pos = SimpleNamespace(ticket=1, magic=gemini.MAGIC_NUMBER, time=int((entry + off).timestamp()))
            closed = []
            with self.run_at(now, FakeMT5(positions=[pos])), patch.multiple(
                    gemini, DRY_RUN=False, close_position=lambda p: closed.append(p) or True):
                gemini.manage_open_positions()
            self.assertEqual(bool(closed), closes, entry)

    def test_ledger_converts_server_clock_to_utc(self):
        from forward_trading_ledger_v1 import (build_ledger, calculate_metrics, is_legacy_gemini_capture,
                                               legacy_gemini_positions)
        from forward_test_report_v2 import build_report
        exit_true = datetime(2026, 12, 4, 1, 27, tzinfo=UTC)
        def row(i, entry, true_t, profit=0.0, new=True):
            st = datetime.fromtimestamp(server_epoch(true_t, 2), UTC)
            r = dict(deal_id=str(i), order_id=str(i), position_id="P1", deal_time=st.isoformat(),
                     time_msc=int(st.timestamp() * 1000), account_login="1", account_server="S",
                     currency="USD", symbol="GOLD#", magic=gemini.MAGIC_NUMBER, type=0 if entry == 0 else 1,
                     entry=entry, volume=0.01, price=2000, profit=profit, commission=0, swap=0, fee=0)
            r["capture_run_id"] = "run-new" if new else "run-old"
            if new:
                r["server_utc_offset_seconds"] = 7200
            return r
        entry_true = exit_true - timedelta(minutes=10)
        fresh = [row(1, 0, entry_true), row(2, 1, exit_true, -5.0)]
        old = [row(1, 0, entry_true, new=False), row(2, 1, exit_true, -5.0, new=False)]
        hour = (datetime(2026, 12, 4, 1, 0, tzinfo=UTC), datetime(2026, 12, 4, 2, 0, tzinfo=UTC))
        # Codex r2: the result must not depend on whether the pre-fix observation comes first.
        for deals in (fresh, old + fresh, fresh + old):
            ledger = build_ledger(deals)
            trade = ledger["trades"][0]
            self.assertEqual(trade["state"], "complete")
            self.assertEqual(datetime.fromisoformat(trade["exit_time"]), exit_true)
            self.assertTrue(trade["server_clock_converted"])
            m = calculate_metrics(ledger, *hour)
            self.assertEqual((m["trades"], m["trades_without_server_clock_offset"]), (1, 0))
        # Pre-fix gemini rows (no offset) are converted with the inferred Europe/Athens offset (Codex r3 #1),
        # alone, mixed with new rows in one trade, and next to a new-format trade in the same window.
        for deals in (old, [old[0], fresh[1]]):
            trade = build_ledger(deals)["trades"][0]
            self.assertEqual((trade["state"], datetime.fromisoformat(trade["exit_time"])), ("complete", exit_true))
            self.assertTrue(trade["server_clock_converted"])
        # Limited confirmation: a pre-fix manual close (magic 0) of a gemini position converts with its entry;
        # an uncaptured magic-0 row on another position stays as recorded.
        manual = [old[0], dict(old[1], magic=0)]
        trade = build_ledger(manual)["trades"][0]
        self.assertEqual((trade["state"], datetime.fromisoformat(trade["exit_time"])), ("complete", exit_true))
        bounds = build_report(manual, [], [], [], {"UTC": hour})["integrity"]["deal_time_bounds"]
        self.assertEqual(datetime.fromisoformat(bounds["UTC"]["last"]), exit_true)
        stray = dict(old[1], magic=0, position_id="P9", deal_id="99", order_id="99")
        self.assertFalse(is_legacy_gemini_capture(stray, legacy_gemini_positions(manual)))
        other = [dict(r, deal_id="9" + r["deal_id"], order_id="9" + r["order_id"], position_id="P2") for r in old]
        self.assertEqual(calculate_metrics(build_ledger(fresh + other), *hour)["trades"], 2)
        # A malformed duplicate offset is flagged, not fatal (Codex r3 #2).
        bad = build_ledger(fresh + [dict(fresh[1], server_utc_offset_seconds="bad")])["trades"][0]
        self.assertIn("invalid_server_clock_offset", bad["issues"])
        from forward_test_report_v2 import build_report
        for deals in (fresh, old):
            bounds = build_report(deals, [], [], [], {"UTC": hour})["integrity"]["deal_time_bounds"]
            self.assertEqual(list(bounds), ["UTC"])
            self.assertEqual(datetime.fromisoformat(bounds["UTC"]["last"]), exit_true)
        clash = dict(fresh[1], server_utc_offset_seconds=10800)
        self.assertIn("conflicting_server_clock_offset", build_ledger([fresh[0], fresh[1], clash])["trades"][0]["issues"])

    def test_codex_live_daily_window_is_server_day(self):
        import codex
        now = datetime(2026, 12, 4, 22, 30, tzinfo=UTC)          # 00:30 server time on 12-05
        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return now
        with patch.object(codex, "datetime", Clock):
            start, end = codex.current_day_range()
        self.assertEqual(start, datetime(2026, 12, 5, 0, 0, tzinfo=UTC))
        self.assertEqual(end, datetime(2026, 12, 5, 0, 35, tzinfo=UTC))

    def test_clock_ahead_fails_closed(self):
        now = datetime(2026, 12, 4, 10, 0, tzinfo=UTC)
        with self.run_at(now, FakeMT5(tick_time=server_epoch(now, 3))):
            with self.assertRaises(gemini.TradingSafetyError):
                gemini.check_server_clock()
        with self.run_at(now, FakeMT5(tick_time=server_epoch(now - timedelta(hours=40), 2))):
            gemini.check_server_clock()                         # stale weekend tick is fine


if __name__ == "__main__":
    unittest.main()
