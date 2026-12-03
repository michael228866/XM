# -*- coding: utf-8 -*-
from __future__ import annotations

import itertools
import os
import traceback
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, Dict, Any, List, Tuple

import numpy as np
import pandas as pd
import pytz
import MetaTrader5 as mt5
from concurrent.futures import ProcessPoolExecutor, as_completed


# =========================================================
# 使用者主設定
# =========================================================
SYMBOL = "GOLD#"
UTC = pytz.UTC

DATE_FROM = datetime(2025, 9, 1, tzinfo=UTC)
DATE_TO   = datetime(2025, 12, 31, 23, 59, tzinfo=UTC)

INITIAL_CAPITAL = 300.0
RISK_PCT = 0.01
FIXED_LOT = None
LOT_OZ = 100.0

ROUND_TURN_COST_PER_OZ = 0.40
SLIPPAGE_PER_OZ = 0.00

ALLOW_LONG = True
ALLOW_SHORT = True

USE_TIME_FILTER = True
TRADE_START_HOUR = 13
TRADE_END_HOUR = 22

ENABLE_5M_SCALP = True
ENABLE_MA_CROSS = True
ENABLE_H1_RSI_TREND = True

MAX_WORKERS = max(1, (os.cpu_count() or 4) - 1)

OUT_SUMMARY = "summary.csv"
OUT_ALL_TRADES = "all_trades.csv"
OUT_ALL_EQUITY = "all_equity.csv"
OUT_BEST_CONFIGS = "best_configs.csv"
OUT_ERRORS = "errors.csv"

# 先縮小一點，避免組合爆炸
PARAM_GRID_5M_SCALP = {
    "ema_fast": [20],
    "ema_slow": [50],
    "rsi_period": [14],
    "atr_period": [14],
    "macd_fast": [12],
    "macd_slow": [26],
    "macd_signal": [9],
    "atr_sl_mult": [1.0, 1.2],
    "tp_rr": [1.0, 1.2],
    "pullback_atr_mult": [0.25, 0.35],
    "break_even_rr": [0.6, 0.8],
    "trail_atr_mult": [0.6, 0.8],
    "max_hold_bars": [6, 8],
    "long_rsi_min": [42.0, 45.0],
    "long_rsi_max": [60.0, 62.0],
    "short_rsi_min": [35.0, 38.0],
    "short_rsi_max": [55.0],
    "use_vwap_filter": [True],
}

PARAM_GRID_MA_CROSS = {
    "fast_ma": [9, 12, 20],
    "slow_ma": [50, 96],
    "atr_period": [14],
    "atr_sl_mult": [1.2, 1.5],
    "tp_rr": [1.0, 1.2],
    "break_even_rr": [0.8, 1.0],
    "trail_atr_mult": [0.8, 1.0],
    "max_hold_bars": [12, 24],
}

PARAM_GRID_H1_RSI_TREND = {
    "rsi_period": [7, 9],
    "atr_period": [14],
    "trend_ma": [20, 50],
    "entry_level_long": [50.0, 55.0],
    "entry_level_short": [50.0, 45.0],
    "exit_high_long": [70.0, 75.0],
    "exit_low_short": [30.0, 25.0],
    "atr_sl_mult": [1.5, 2.0],
    "max_hold_bars": [24, 48],
}


# =========================================================
# 資料結構
# =========================================================
@dataclass
class Position:
    side: str
    entry_time: pd.Timestamp
    entry_price: float
    sl: float
    tp: Optional[float]
    qty_oz: float
    bars_held: int = 0
    moved_to_be: bool = False
    init_sl: float = 0.0
    init_tp: Optional[float] = None


@dataclass
class TradeRecord:
    strategy: str
    config_id: int
    side: str
    entry_time: str
    exit_time: str
    entry_price: float
    exit_price: float
    sl_init: float
    tp_init: float
    qty_oz: float
    pnl_gross: float
    cost: float
    pnl_net: float
    exit_reason: str
    bars_held: int
    balance_after: float


# =========================================================
# MT5
# =========================================================
def init_mt5():
    if not mt5.initialize():
        code, msg = mt5.last_error()
        raise RuntimeError(f"mt5.initialize() 失敗: {code} {msg}")

    info = mt5.terminal_info()
    version = mt5.version()
    print(f"MT5 terminal: {info.name}")
    print(f"MT5 version : {version}")


def shutdown_mt5():
    mt5.shutdown()


def ensure_symbol(symbol: str):
    sinfo = mt5.symbol_info(symbol)
    if sinfo is None:
        raise ValueError(f"找不到商品: {symbol}")

    if not sinfo.visible:
        if not mt5.symbol_select(symbol, True):
            code, msg = mt5.last_error()
            raise RuntimeError(f"symbol_select({symbol}) 失敗: {code} {msg}")


def fetch_rates(symbol: str, timeframe, date_from: datetime, date_to: datetime) -> pd.DataFrame:
    rates = mt5.copy_rates_range(symbol, timeframe, date_from, date_to)
    if rates is None:
        code, msg = mt5.last_error()
        raise RuntimeError(f"copy_rates_range() 失敗: {code} {msg}")
    if len(rates) == 0:
        raise RuntimeError("MT5 沒有回傳歷史資料")

    df = pd.DataFrame(rates)
    df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
    df = df.rename(columns={"tick_volume": "volume"})
    df = df.set_index("time").sort_index()

    keep_cols = ["open", "high", "low", "close", "volume", "spread", "real_volume"]
    for c in keep_cols:
        if c not in df.columns:
            df[c] = 0
    return df[keep_cols].copy()


# =========================================================
# 通用工具
# =========================================================
def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def rsi(series: pd.Series, period: int) -> pd.Series:
    delta = series.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    out = 100.0 - (100.0 / (1.0 + rs))
    return out.fillna(50.0)


def atr(df: pd.DataFrame, period: int) -> pd.Series:
    prev_close = df["close"].shift(1)
    tr1 = df["high"] - df["low"]
    tr2 = (df["high"] - prev_close).abs()
    tr3 = (df["low"] - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / period, adjust=False).mean()


def macd_hist(close: pd.Series, fast: int, slow: int, signal: int):
    ema_fast = ema(close, fast)
    ema_slow = ema(close, slow)
    macd_line = ema_fast - ema_slow
    signal_line = ema(macd_line, signal)
    hist = macd_line - signal_line
    return macd_line, signal_line, hist


def add_daily_vwap(df: pd.DataFrame) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3.0
    day_key = df.index.date
    pv = typical * df["volume"]
    cum_pv = pv.groupby(day_key).cumsum()
    cum_v = df["volume"].groupby(day_key).cumsum()
    return cum_pv / cum_v.replace(0, np.nan)


def in_trade_session(ts: pd.Timestamp) -> bool:
    if not USE_TIME_FILTER:
        return True
    h = ts.hour
    if TRADE_START_HOUR <= TRADE_END_HOUR:
        return TRADE_START_HOUR <= h < TRADE_END_HOUR
    return h >= TRADE_START_HOUR or h < TRADE_END_HOUR


def calc_qty_oz(balance: float, entry: float, stop: float) -> float:
    if FIXED_LOT is not None and FIXED_LOT > 0:
        return FIXED_LOT * LOT_OZ
    risk_money = balance * RISK_PCT
    stop_dist = abs(entry - stop)
    if stop_dist <= 0:
        return 0.0
    return max(risk_money / stop_dist, 0.0)


def param_grid_to_list(grid: Dict[str, List[Any]]) -> List[Dict[str, Any]]:
    keys = list(grid.keys())
    values = [grid[k] for k in keys]
    return [{k: v for k, v in zip(keys, item)} for item in itertools.product(*values)]


def score_strategy(summary_row: Dict[str, Any]) -> float:
    net_profit = float(summary_row.get("net_profit", 0.0))
    pf = float(summary_row.get("profit_factor", 0.0))
    dd = abs(float(summary_row.get("max_drawdown_pct", 0.0)))
    trades = int(summary_row.get("trades", 0))
    trade_penalty = -50.0 if trades < 20 else 0.0
    return net_profit + pf * 20.0 - dd * 1.5 + trade_penalty


def calc_trade_pnl(pos: Position, exit_price: float):
    if pos.side == "long":
        gross = (exit_price - pos.entry_price) * pos.qty_oz
    else:
        gross = (pos.entry_price - exit_price) * pos.qty_oz
    cost = pos.qty_oz * (ROUND_TURN_COST_PER_OZ + SLIPPAGE_PER_OZ)
    net = gross - cost
    return gross, cost, net


def summarize(strategy_name: str, config_id: int, params: Dict[str, Any], trades_df: pd.DataFrame, equity_df: pd.DataFrame) -> Dict[str, Any]:
    if trades_df.empty:
        result = {
            "strategy": strategy_name,
            "config_id": config_id,
            "trades": 0,
            "win_rate": 0.0,
            "gross_profit": 0.0,
            "gross_loss": 0.0,
            "net_profit": 0.0,
            "final_balance": INITIAL_CAPITAL,
            "return_pct": 0.0,
            "profit_factor": 0.0,
            "max_drawdown_pct": 0.0,
            "avg_trade": 0.0,
            "long_trades": 0,
            "short_trades": 0,
        }
        result.update({f"param_{k}": v for k, v in params.items()})
        result["score"] = score_strategy(result)
        return result

    wins = trades_df[trades_df["pnl_net"] > 0]
    losses = trades_df[trades_df["pnl_net"] < 0]

    gross_profit = float(wins["pnl_net"].sum())
    gross_loss = float(-losses["pnl_net"].sum())
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else (999.0 if gross_profit > 0 else 0.0)

    final_balance = float(trades_df["balance_after"].iloc[-1])
    net_profit = final_balance - INITIAL_CAPITAL
    return_pct = net_profit / INITIAL_CAPITAL * 100.0
    avg_trade = float(trades_df["pnl_net"].mean())
    win_rate = float((trades_df["pnl_net"] > 0).mean() * 100.0)

    if equity_df.empty:
        max_dd_pct = 0.0
    else:
        eq = equity_df["equity"].ffill().fillna(INITIAL_CAPITAL)
        peak = eq.cummax()
        dd = (eq - peak) / peak * 100.0
        max_dd_pct = float(dd.min())

    result = {
        "strategy": strategy_name,
        "config_id": config_id,
        "trades": int(len(trades_df)),
        "win_rate": win_rate,
        "gross_profit": gross_profit,
        "gross_loss": gross_loss,
        "net_profit": net_profit,
        "final_balance": final_balance,
        "return_pct": return_pct,
        "profit_factor": profit_factor,
        "max_drawdown_pct": max_dd_pct,
        "avg_trade": avg_trade,
        "long_trades": int((trades_df["side"] == "long").sum()),
        "short_trades": int((trades_df["side"] == "short").sum()),
    }
    result.update({f"param_{k}": v for k, v in params.items()})
    result["score"] = score_strategy(result)
    return result


# =========================================================
# 策略準備
# =========================================================
def prepare_5m_scalp(df: pd.DataFrame, p: Dict[str, Any]) -> pd.DataFrame:
    x = df.copy()
    x["ema_fast"] = ema(x["close"], p["ema_fast"])
    x["ema_slow"] = ema(x["close"], p["ema_slow"])
    x["rsi"] = rsi(x["close"], p["rsi_period"])
    x["atr"] = atr(x, p["atr_period"])
    macd_line, signal_line, hist = macd_hist(x["close"], p["macd_fast"], p["macd_slow"], p["macd_signal"])
    x["macd"] = macd_line
    x["macd_signal"] = signal_line
    x["macd_hist"] = hist
    x["vwap"] = add_daily_vwap(x)
    return x.dropna().copy()


def prepare_ma_cross(df: pd.DataFrame, p: Dict[str, Any]) -> pd.DataFrame:
    x = df.copy()
    x["fast_ma"] = ema(x["close"], p["fast_ma"])
    x["slow_ma"] = ema(x["close"], p["slow_ma"])
    x["atr"] = atr(x, p["atr_period"])
    return x.dropna().copy()


def prepare_h1_rsi_trend(df: pd.DataFrame, p: Dict[str, Any]) -> pd.DataFrame:
    x = df.copy()
    x["rsi"] = rsi(x["close"], p["rsi_period"])
    x["atr"] = atr(x, p["atr_period"])
    x["trend_ma"] = ema(x["close"], p["trend_ma"])
    return x.dropna().copy()


# =========================================================
# 策略訊號/建倉/管理
# =========================================================
def signal_5m_scalp(df: pd.DataFrame, i: int, p: Dict[str, Any]) -> Optional[str]:
    row = df.iloc[i]
    prev = df.iloc[i - 1]
    if not in_trade_session(df.index[i]):
        return None

    if ALLOW_LONG:
        trend_up = row["ema_fast"] > row["ema_slow"]
        pullback = (
            abs(row["close"] - row["ema_fast"]) <= row["atr"] * p["pullback_atr_mult"]
            or abs(row["low"] - row["ema_fast"]) <= row["atr"] * p["pullback_atr_mult"]
        )
        rsi_ok = p["long_rsi_min"] <= row["rsi"] <= p["long_rsi_max"]
        macd_ok = row["macd_hist"] > 0 and row["macd_hist"] > prev["macd_hist"]
        vwap_ok = True if not p["use_vwap_filter"] else row["close"] >= row["vwap"]
        if trend_up and pullback and rsi_ok and macd_ok and vwap_ok:
            return "long"

    if ALLOW_SHORT:
        trend_dn = row["ema_fast"] < row["ema_slow"]
        pullback = (
            abs(row["close"] - row["ema_fast"]) <= row["atr"] * p["pullback_atr_mult"]
            or abs(row["high"] - row["ema_fast"]) <= row["atr"] * p["pullback_atr_mult"]
        )
        rsi_ok = p["short_rsi_min"] <= row["rsi"] <= p["short_rsi_max"]
        macd_ok = row["macd_hist"] < 0 and row["macd_hist"] < prev["macd_hist"]
        vwap_ok = True if not p["use_vwap_filter"] else row["close"] <= row["vwap"]
        if trend_dn and pullback and rsi_ok and macd_ok and vwap_ok:
            return "short"

    return None


def make_position_5m_scalp(df: pd.DataFrame, i: int, signal: str, balance: float, p: Dict[str, Any]) -> Optional[Position]:
    row = df.iloc[i]
    next_row = df.iloc[i + 1]
    entry = next_row["open"]

    if signal == "long":
        sl = entry - row["atr"] * p["atr_sl_mult"]
        tp = entry + (entry - sl) * p["tp_rr"]
    else:
        sl = entry + row["atr"] * p["atr_sl_mult"]
        tp = entry - (sl - entry) * p["tp_rr"]

    qty_oz = calc_qty_oz(balance, entry, sl)
    if qty_oz <= 0:
        return None

    return Position(signal, df.index[i + 1], entry, sl, tp, qty_oz, init_sl=sl, init_tp=tp)


def manage_5m_scalp(pos: Position, row: pd.Series, p: Dict[str, Any]) -> Tuple[Optional[float], Optional[str]]:
    pos.bars_held += 1

    if pos.side == "long":
        hit_sl = row["low"] <= pos.sl
        hit_tp = row["high"] >= pos.tp
        if hit_sl and hit_tp:
            return pos.sl, "stop_loss"
        if hit_sl:
            return pos.sl, "stop_loss"
        if hit_tp:
            return pos.tp, "take_profit"

        init_risk = pos.entry_price - pos.init_sl
        if (not pos.moved_to_be) and (row["high"] - pos.entry_price >= init_risk * p["break_even_rr"]):
            pos.sl = max(pos.sl, pos.entry_price)
            pos.moved_to_be = True

        trail_sl = row["close"] - row["atr"] * p["trail_atr_mult"]
        pos.sl = max(pos.sl, trail_sl)

    else:
        hit_sl = row["high"] >= pos.sl
        hit_tp = row["low"] <= pos.tp
        if hit_sl and hit_tp:
            return pos.sl, "stop_loss"
        if hit_sl:
            return pos.sl, "stop_loss"
        if hit_tp:
            return pos.tp, "take_profit"

        init_risk = pos.init_sl - pos.entry_price
        if (not pos.moved_to_be) and (pos.entry_price - row["low"] >= init_risk * p["break_even_rr"]):
            pos.sl = min(pos.sl, pos.entry_price)
            pos.moved_to_be = True

        trail_sl = row["close"] + row["atr"] * p["trail_atr_mult"]
        pos.sl = min(pos.sl, trail_sl)

    if pos.bars_held >= p["max_hold_bars"]:
        return row["close"], "time_exit"

    return None, None


def signal_ma_cross(df: pd.DataFrame, i: int, p: Dict[str, Any]) -> Optional[str]:
    if not in_trade_session(df.index[i]):
        return None
    row = df.iloc[i]
    prev = df.iloc[i - 1]

    if ALLOW_LONG and prev["fast_ma"] <= prev["slow_ma"] and row["fast_ma"] > row["slow_ma"]:
        return "long"
    if ALLOW_SHORT and prev["fast_ma"] >= prev["slow_ma"] and row["fast_ma"] < row["slow_ma"]:
        return "short"
    return None


def make_position_ma_cross(df: pd.DataFrame, i: int, signal: str, balance: float, p: Dict[str, Any]) -> Optional[Position]:
    row = df.iloc[i]
    next_row = df.iloc[i + 1]
    entry = next_row["open"]

    if signal == "long":
        sl = entry - row["atr"] * p["atr_sl_mult"]
        tp = entry + (entry - sl) * p["tp_rr"]
    else:
        sl = entry + row["atr"] * p["atr_sl_mult"]
        tp = entry - (sl - entry) * p["tp_rr"]

    qty_oz = calc_qty_oz(balance, entry, sl)
    if qty_oz <= 0:
        return None

    return Position(signal, df.index[i + 1], entry, sl, tp, qty_oz, init_sl=sl, init_tp=tp)


def manage_ma_cross(pos: Position, row: pd.Series, p: Dict[str, Any]) -> Tuple[Optional[float], Optional[str]]:
    pos.bars_held += 1

    if pos.side == "long":
        hit_sl = row["low"] <= pos.sl
        hit_tp = row["high"] >= pos.tp
        if hit_sl and hit_tp:
            return pos.sl, "stop_loss"
        if hit_sl:
            return pos.sl, "stop_loss"
        if hit_tp:
            return pos.tp, "take_profit"

        init_risk = pos.entry_price - pos.init_sl
        if (not pos.moved_to_be) and (row["high"] - pos.entry_price >= init_risk * p["break_even_rr"]):
            pos.sl = max(pos.sl, pos.entry_price)
            pos.moved_to_be = True

        trail_sl = row["close"] - row["atr"] * p["trail_atr_mult"]
        pos.sl = max(pos.sl, trail_sl)

    else:
        hit_sl = row["high"] >= pos.sl
        hit_tp = row["low"] <= pos.tp
        if hit_sl and hit_tp:
            return pos.sl, "stop_loss"
        if hit_sl:
            return pos.sl, "stop_loss"
        if hit_tp:
            return pos.tp, "take_profit"

        init_risk = pos.init_sl - pos.entry_price
        if (not pos.moved_to_be) and (pos.entry_price - row["low"] >= init_risk * p["break_even_rr"]):
            pos.sl = min(pos.sl, pos.entry_price)
            pos.moved_to_be = True

        trail_sl = row["close"] + row["atr"] * p["trail_atr_mult"]
        pos.sl = min(pos.sl, trail_sl)

    if pos.bars_held >= p["max_hold_bars"]:
        return row["close"], "time_exit"
    return None, None


def signal_h1_rsi_trend(df: pd.DataFrame, i: int, p: Dict[str, Any]) -> Optional[str]:
    row = df.iloc[i]
    prev = df.iloc[i - 1]

    if ALLOW_LONG:
        crossed_up = prev["rsi"] < p["entry_level_long"] and row["rsi"] >= p["entry_level_long"]
        trend_ok = row["close"] > row["trend_ma"]
        if crossed_up and trend_ok:
            return "long"

    if ALLOW_SHORT:
        crossed_down = prev["rsi"] > p["entry_level_short"] and row["rsi"] <= p["entry_level_short"]
        trend_ok = row["close"] < row["trend_ma"]
        if crossed_down and trend_ok:
            return "short"

    return None


def make_position_h1_rsi_trend(df: pd.DataFrame, i: int, signal: str, balance: float, p: Dict[str, Any]) -> Optional[Position]:
    row = df.iloc[i]
    next_row = df.iloc[i + 1]
    entry = next_row["open"]

    sl = entry - row["atr"] * p["atr_sl_mult"] if signal == "long" else entry + row["atr"] * p["atr_sl_mult"]
    qty_oz = calc_qty_oz(balance, entry, sl)
    if qty_oz <= 0:
        return None

    return Position(signal, df.index[i + 1], entry, sl, None, qty_oz, init_sl=sl, init_tp=None)


def manage_h1_rsi_trend(pos: Position, row: pd.Series, p: Dict[str, Any]) -> Tuple[Optional[float], Optional[str]]:
    pos.bars_held += 1

    if pos.side == "long":
        if row["low"] <= pos.sl:
            return pos.sl, "stop_loss"
        if row["rsi"] >= p["exit_high_long"]:
            return row["close"], "rsi_take_profit"
        if row["close"] < row["trend_ma"]:
            return row["close"], "trend_break_exit"
    else:
        if row["high"] >= pos.sl:
            return pos.sl, "stop_loss"
        if row["rsi"] <= p["exit_low_short"]:
            return row["close"], "rsi_take_profit"
        if row["close"] > row["trend_ma"]:
            return row["close"], "trend_break_exit"

    if pos.bars_held >= p["max_hold_bars"]:
        return row["close"], "time_exit"

    return None, None


# =========================================================
# 回測核心
# =========================================================
def run_backtest_generic(
    df: pd.DataFrame,
    strategy_name: str,
    config_id: int,
    params: Dict[str, Any],
    signal_func,
    make_position_func,
    manage_func,
    warmup: int,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:

    balance = INITIAL_CAPITAL
    equity_curve = []
    trades = []
    pos: Optional[Position] = None

    for i in range(warmup, len(df) - 1):
        ts = df.index[i]
        row = df.iloc[i]

        if pos is None:
            equity_curve.append({"time": ts, "strategy": strategy_name, "config_id": config_id, "balance": balance, "equity": balance})
        else:
            floating = (row["close"] - pos.entry_price) * pos.qty_oz if pos.side == "long" else (pos.entry_price - row["close"]) * pos.qty_oz
            equity_curve.append({"time": ts, "strategy": strategy_name, "config_id": config_id, "balance": balance, "equity": balance + floating})

        if pos is not None:
            exit_px, exit_reason = manage_func(pos, row, params)
            if exit_px is not None:
                gross, cost, net = calc_trade_pnl(pos, exit_px)
                balance += net
                trades.append(TradeRecord(
                    strategy_name, config_id, pos.side, str(pos.entry_time), str(ts),
                    round(pos.entry_price, 5), round(exit_px, 5),
                    round(pos.init_sl, 5), round(pos.init_tp if pos.init_tp is not None else 0.0, 5),
                    round(pos.qty_oz, 5), round(gross, 5), round(cost, 5), round(net, 5),
                    exit_reason, pos.bars_held, round(balance, 5)
                ))
                pos = None
                continue

        if pos is None:
            sig = signal_func(df, i, params)
            if sig is not None:
                pos = make_position_func(df, i, sig, balance, params)

    if pos is not None:
        last_ts = df.index[-1]
        last_close = df.iloc[-1]["close"]
        gross, cost, net = calc_trade_pnl(pos, last_close)
        balance += net
        trades.append(TradeRecord(
            strategy_name, config_id, pos.side, str(pos.entry_time), str(last_ts),
            round(pos.entry_price, 5), round(last_close, 5),
            round(pos.init_sl, 5), round(pos.init_tp if pos.init_tp is not None else 0.0, 5),
            round(pos.qty_oz, 5), round(gross, 5), round(cost, 5), round(net, 5),
            "final_exit", pos.bars_held, round(balance, 5)
        ))

    trades_df = pd.DataFrame([asdict(t) for t in trades])
    equity_df = pd.DataFrame(equity_curve)
    summary = summarize(strategy_name, config_id, params, trades_df, equity_df)
    return trades_df, equity_df, summary


# =========================================================
# Worker
# =========================================================
def worker_run(task: Dict[str, Any]) -> Dict[str, Any]:
    try:
        strategy = task["strategy"]
        config_id = task["config_id"]
        params = task["params"]
        df = pd.DataFrame(task["data"])
        df.index = pd.to_datetime(task["index"], utc=True)

        if strategy == "5m_scalp":
            x = prepare_5m_scalp(df, params)
            warmup = max(params["ema_slow"] + 5, params["atr_period"] + 5, params["macd_slow"] + params["macd_signal"] + 5)
            trades_df, equity_df, summary = run_backtest_generic(
                x, strategy, config_id, params,
                signal_5m_scalp, make_position_5m_scalp, manage_5m_scalp, warmup
            )
        elif strategy == "ma_cross":
            x = prepare_ma_cross(df, params)
            warmup = max(params["slow_ma"] + 5, params["atr_period"] + 5)
            trades_df, equity_df, summary = run_backtest_generic(
                x, strategy, config_id, params,
                signal_ma_cross, make_position_ma_cross, manage_ma_cross, warmup
            )
        elif strategy == "h1_rsi_trend":
            x = prepare_h1_rsi_trend(df, params)
            warmup = max(params["trend_ma"] + 5, params["atr_period"] + 5, params["rsi_period"] + 5)
            trades_df, equity_df, summary = run_backtest_generic(
                x, strategy, config_id, params,
                signal_h1_rsi_trend, make_position_h1_rsi_trend, manage_h1_rsi_trend, warmup
            )
        else:
            raise ValueError(f"未知策略: {strategy}")

        return {
            "ok": True,
            "strategy": strategy,
            "config_id": config_id,
            "summary": summary,
            "trades": trades_df.to_dict("records"),
            "equity": equity_df.to_dict("records"),
        }

    except Exception as e:
        return {
            "ok": False,
            "strategy": task.get("strategy"),
            "config_id": task.get("config_id"),
            "error": str(e),
            "traceback": traceback.format_exc(),
        }


# =========================================================
# 輸出工具
# =========================================================
def append_csv(path: str, rows: List[Dict[str, Any]]):
    if not rows:
        return
    df = pd.DataFrame(rows)
    write_header = not os.path.exists(path)
    df.to_csv(path, mode="a", index=False, header=write_header, encoding="utf-8-sig")


def build_tasks(df_m5: pd.DataFrame, df_h1: pd.DataFrame) -> List[Dict[str, Any]]:
    tasks = []

    if ENABLE_5M_SCALP:
        combos = param_grid_to_list(PARAM_GRID_5M_SCALP)
        cid = 1
        for p in combos:
            if p["ema_fast"] >= p["ema_slow"]:
                continue
            if p["long_rsi_min"] >= p["long_rsi_max"]:
                continue
            if p["short_rsi_min"] >= p["short_rsi_max"]:
                continue
            tasks.append({
                "strategy": "5m_scalp",
                "config_id": cid,
                "params": p,
                "data": df_m5.reset_index(drop=True).to_dict("list"),
                "index": df_m5.index.astype(str).tolist(),
            })
            cid += 1

    if ENABLE_MA_CROSS:
        combos = param_grid_to_list(PARAM_GRID_MA_CROSS)
        cid = 1
        for p in combos:
            if p["fast_ma"] >= p["slow_ma"]:
                continue
            tasks.append({
                "strategy": "ma_cross",
                "config_id": cid,
                "params": p,
                "data": df_m5.reset_index(drop=True).to_dict("list"),
                "index": df_m5.index.astype(str).tolist(),
            })
            cid += 1

    if ENABLE_H1_RSI_TREND:
        combos = param_grid_to_list(PARAM_GRID_H1_RSI_TREND)
        cid = 1
        for p in combos:
            tasks.append({
                "strategy": "h1_rsi_trend",
                "config_id": cid,
                "params": p,
                "data": df_h1.reset_index(drop=True).to_dict("list"),
                "index": df_h1.index.astype(str).tolist(),
            })
            cid += 1

    return tasks


def finalize_best_configs():
    if not os.path.exists(OUT_SUMMARY):
        print("沒有 summary.csv，略過 best_configs.csv")
        return

    summary_df = pd.read_csv(OUT_SUMMARY, encoding="utf-8-sig")
    if summary_df.empty:
        return

    summary_df = summary_df.sort_values(
        by=["score", "net_profit", "profit_factor", "max_drawdown_pct"],
        ascending=[False, False, False, False]
    ).reset_index(drop=True)

    best_configs_df = (
        summary_df.sort_values("score", ascending=False)
        .groupby("strategy", as_index=False)
        .head(1)
        .reset_index(drop=True)
    )
    summary_df.to_csv(OUT_SUMMARY, index=False, encoding="utf-8-sig")
    best_configs_df.to_csv(OUT_BEST_CONFIGS, index=False, encoding="utf-8-sig")

    print("\n========== Top 10 ==========")
    show_cols = [
        "strategy", "config_id", "trades", "win_rate",
        "net_profit", "return_pct", "profit_factor",
        "max_drawdown_pct", "score"
    ]
    print(summary_df[show_cols].head(10).to_string(index=False))

    print("\n====== 每個策略最佳設定 ======")
    print(best_configs_df[show_cols].to_string(index=False))


# =========================================================
# 主程式
# =========================================================
def main():
    for f in [OUT_SUMMARY, OUT_ALL_TRADES, OUT_ALL_EQUITY, OUT_BEST_CONFIGS, OUT_ERRORS]:
        if os.path.exists(f):
            os.remove(f)

    init_mt5()
    try:
        ensure_symbol(SYMBOL)

        print(f"下載歷史資料: {SYMBOL}")
        df_m5 = fetch_rates(SYMBOL, mt5.TIMEFRAME_M5, DATE_FROM, DATE_TO)
        df_h1 = fetch_rates(SYMBOL, mt5.TIMEFRAME_H1, DATE_FROM, DATE_TO)

        print(f"M5 資料筆數: {len(df_m5):,}")
        print(f"H1 資料筆數: {len(df_h1):,}")
        print(f"M5 區間: {df_m5.index.min()} ~ {df_m5.index.max()}")
        print(f"H1 區間: {df_h1.index.min()} ~ {df_h1.index.max()}")

    finally:
        shutdown_mt5()

    tasks = build_tasks(df_m5, df_h1)
    total = len(tasks)
    print(f"總任務數: {total}")
    print(f"平行進程數: {MAX_WORKERS}")

    done_count = 0
    ok_count = 0
    fail_count = 0

    with ProcessPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(worker_run, t) for t in tasks]

        for future in as_completed(futures):
            done_count += 1
            result = future.result()

            if result["ok"]:
                ok_count += 1
                append_csv(OUT_SUMMARY, [result["summary"]])
                append_csv(OUT_ALL_TRADES, result["trades"])
                append_csv(OUT_ALL_EQUITY, result["equity"])
            else:
                fail_count += 1
                append_csv(OUT_ERRORS, [{
                    "strategy": result.get("strategy"),
                    "config_id": result.get("config_id"),
                    "error": result.get("error"),
                    "traceback": result.get("traceback"),
                }])

            if done_count % 10 == 0 or done_count == total:
                print(f"進度: {done_count}/{total} | 成功: {ok_count} | 失敗: {fail_count}")

    finalize_best_configs()

    print("\n================ 回測完成 ================")
    print(f"summary         : {OUT_SUMMARY}")
    print(f"all_trades      : {OUT_ALL_TRADES}")
    print(f"all_equity      : {OUT_ALL_EQUITY}")
    print(f"best_configs    : {OUT_BEST_CONFIGS}")
    print(f"errors          : {OUT_ERRORS}")


if __name__ == "__main__":
    main()