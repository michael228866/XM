"""Offline test: the H1 runner reconnects to MT5 after the IPC link drops, instead of looping on errors."""
import sys
import types
import unittest
from unittest.mock import patch

from test_demo_trading_foundation_v1 import FakeMT5

fake = FakeMT5()
with patch.dict(sys.modules, {"MetaTrader5": fake}):
    import h1_runner_v1 as runner


class Stop(Exception):
    pass


class ReconnectTests(unittest.TestCase):
    def test_reconnects_when_terminal_link_is_lost(self):
        calls = []
        links = iter([None, object(), object()])  # 1st poll: link lost; afterwards: up
        mt5 = types.SimpleNamespace(
            terminal_info=lambda: next(links),
            shutdown=lambda: calls.append("shutdown"),
            initialize=lambda **kw: calls.append("initialize") or True,
            TIMEFRAME_H1="H1", copy_rates_from_pos=lambda *a: None, positions_get=lambda **kw: (), last_error=lambda: (0, ""))
        sleeps = iter(range(2))

        def sleep(_):
            if next(sleeps, None) is None:
                raise Stop

        logged = []
        with patch.object(runner, "mt5", mt5), patch.object(runner, "require_demo_account"), \
                patch.object(runner, "load_frozen", return_value=({"spec": {"hold": 48}, "threshold": 0.6}, None, None)), \
                patch.object(runner, "log", logged.append), patch.object(runner.time, "sleep", sleep):
            with self.assertRaises(Stop):
                runner.main([])
        # startup connect, then one reconnect on the lost link; no error rows
        self.assertEqual(calls, ["initialize", "shutdown", "initialize"])
        self.assertEqual(logged, [])

    def test_failed_reconnect_is_logged_and_retried(self):
        mt5 = types.SimpleNamespace(terminal_info=lambda: None, shutdown=lambda: None,
                                    initialize=lambda **kw: False, last_error=lambda: (-10001, "IPC send failed"))
        logged = []
        with patch.object(runner, "mt5", mt5), patch.object(runner, "log", logged.append):
            with self.assertRaises(runner.TradingSafetyError):
                runner.connect()


if __name__ == "__main__":
    unittest.main()
