import os
from itertools import product

os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))
os.environ.setdefault("BOOST_COMPUTE_CACHE_PATH", os.path.join(os.getcwd(), ".boost_compute_cache"))
os.environ.setdefault("BOOST_COMPUTE_USE_OFFLINE_CACHE", "0")
os.makedirs(os.environ["BOOST_COMPUTE_CACHE_PATH"], exist_ok=True)

import numpy as np
import torch
import xgboost as xgb

from drl_train_candidate import format_stats
from drl_trading_v2 import (
    EXPERT_TRAIN_END_RATIO,
    INITIAL_BALANCE,
    SPREAD_POINTS,
    load_and_prepare_data,
)
from strategy_grid_search import combined_score, summarize


HORIZON = 240
VAL_START_RATIO = 0.80
VAL_END_RATIO = 0.85
MODEL_PATH = "gold_return_xgb.json"


def close_reward(position, entry_price, curr_price):
    pnl = curr_price - entry_price if position == 1 else entry_price - curr_price
    return (pnl * 100.0) - (SPREAD_POINTS * 0.01 * 100.0)


def simulate_prediction(
    prices,
    preds,
    threshold,
    stop_loss,
    take_profit,
    max_hold,
    close_on_opposite,
    direction_mode,
    entry_mode,
    cooldown_ticks,
):
    balance = INITIAL_BALANCE
    balance_history = [balance]
    position = 0
    entry_price = 0.0
    hold_ticks = 0
    trades = 0
    wins = 0
    rewards = []
    actions = {0: 0, 1: 0, 2: 0}
    forced = 0
    sl_count = 0
    tp_count = 0
    timeout_count = 0
    prev_signal = 0
    cooldown = 0

    for i, curr_price in enumerate(prices):
        pred = preds[i]
        signal = 0
        if pred >= threshold:
            signal = 1
        elif pred <= -threshold:
            signal = 2

        if direction_mode == "long" and signal == 2:
            signal = 0
        elif direction_mode == "short" and signal == 1:
            signal = 0

        if position == 0:
            can_enter = signal and cooldown <= 0
            if entry_mode == "cross":
                can_enter = can_enter and signal != prev_signal

            if can_enter:
                position = signal
                entry_price = curr_price
                hold_ticks = 0
                actions[signal] += 1
            else:
                actions[0] += 1
                if cooldown > 0:
                    cooldown -= 1
        else:
            hold_ticks += 1
            float_pnl = curr_price - entry_price if position == 1 else entry_price - curr_price
            exit_reason = None
            if close_on_opposite and signal and signal != position:
                exit_reason = "model"
            elif float_pnl < -stop_loss:
                exit_reason = "stop_loss"
            elif take_profit is not None and float_pnl > take_profit:
                exit_reason = "take_profit"
            elif hold_ticks > max_hold:
                exit_reason = "timeout"

            if exit_reason is None:
                actions[position] += 1
            else:
                reward = close_reward(position, entry_price, curr_price)
                balance += reward
                rewards.append(reward)
                trades += 1
                wins += int(reward > 0)
                forced += int(exit_reason != "model")
                sl_count += int(exit_reason == "stop_loss")
                tp_count += int(exit_reason == "take_profit")
                timeout_count += int(exit_reason == "timeout")
                position = 0
                entry_price = 0.0
                hold_ticks = 0
                cooldown = cooldown_ticks
                actions[0] += 1

        balance_history.append(balance)
        prev_signal = signal

    if position:
        reward = close_reward(position, entry_price, prices[-1])
        balance += reward
        rewards.append(reward)
        trades += 1
        wins += int(reward > 0)
        forced += 1
        balance_history[-1] = balance

    return summarize(balance_history, rewards, trades, wins, actions, forced, sl_count, tp_count, timeout_count)


def evaluate(params, prices, preds):
    return simulate_prediction(prices=prices, preds=preds, **params)


def evaluate_segments(params, segments):
    stats = [evaluate(params, prices, preds) for _, prices, preds in segments]
    return combined_score(stats), stats


def main():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Training return regressor; torch device visible: {device}")
    df, features = load_and_prepare_data()
    df = df.copy()
    df["FUTURE_RETURN"] = df["CLOSE"].shift(-HORIZON) - df["CLOSE"]
    df = df.dropna(subset=features + ["FUTURE_RETURN"]).reset_index(drop=True)

    expert_split = int(len(df) * EXPERT_TRAIN_END_RATIO)
    val_start = int(len(df) * VAL_START_RATIO)
    val_end = int(len(df) * VAL_END_RATIO)

    train_df = df.iloc[: max(0, expert_split - HORIZON)].copy()
    train_tail = df.iloc[expert_split:val_start].copy().reset_index(drop=True)
    val_df = df.iloc[val_start:val_end].copy().reset_index(drop=True)
    test_df = df.iloc[val_end:].copy().reset_index(drop=True)

    print(
        f"Rows | train={len(train_df):,} train_tail={len(train_tail):,} "
        f"val={len(val_df):,} test={len(test_df):,} horizon={HORIZON}"
    )
    print(
        "Target mean/std | "
        f"train={train_df['FUTURE_RETURN'].mean():.4f}/{train_df['FUTURE_RETURN'].std():.4f}, "
        f"val={val_df['FUTURE_RETURN'].mean():.4f}/{val_df['FUTURE_RETURN'].std():.4f}, "
        f"test={test_df['FUTURE_RETURN'].mean():.4f}/{test_df['FUTURE_RETURN'].std():.4f}"
    )

    model = xgb.XGBRegressor(
        objective="reg:squarederror",
        tree_method="hist",
        device="cuda" if torch.cuda.is_available() else "cpu",
        n_estimators=600,
        learning_rate=0.03,
        max_depth=6,
        min_child_weight=50,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        verbosity=1,
    )
    model.fit(train_df[features], train_df["FUTURE_RETURN"])
    model.save_model(MODEL_PATH)
    print(f"Saved regressor as {MODEL_PATH}")

    train_tail_preds = model.predict(train_tail[features]).astype(np.float32)
    val_preds = model.predict(val_df[features]).astype(np.float32)
    test_preds = model.predict(test_df[features]).astype(np.float32)
    print(
        "Pred quantiles | "
        f"train_tail={np.quantile(train_tail_preds, [0.01, 0.1, 0.5, 0.9, 0.99])}, "
        f"val={np.quantile(val_preds, [0.01, 0.1, 0.5, 0.9, 0.99])}, "
        f"test={np.quantile(test_preds, [0.01, 0.1, 0.5, 0.9, 0.99])}"
    )

    train_tail_prices = train_tail["CLOSE"].to_numpy(dtype=np.float64)
    val_prices = val_df["CLOSE"].to_numpy(dtype=np.float64)
    test_prices = test_df["CLOSE"].to_numpy(dtype=np.float64)
    validation_segments = [
        ("train_tail", train_tail_prices, train_tail_preds),
        ("validation", val_prices, val_preds),
    ]

    rough_results = []
    for threshold, close_on_opposite, direction_mode in product(
        [0.4, 0.7, 1.0, 1.5, 2.2, 3.0, 4.5, 6.0],
        [False, True],
        ["both", "long", "short"],
    ):
        params = {
            "threshold": threshold,
            "stop_loss": 1.0,
            "take_profit": None,
            "max_hold": HORIZON,
            "close_on_opposite": close_on_opposite,
            "direction_mode": direction_mode,
            "entry_mode": "cross",
            "cooldown_ticks": 0,
        }
        score, stats = evaluate_segments(params, validation_segments)
        rough_results.append((score, params, stats))

    rough_results.sort(key=lambda item: item[0], reverse=True)
    print("Top rough validation candidates:")
    for rank, (score, params, stats_list) in enumerate(rough_results[:8], start=1):
        print(f"#{rank} combined_score={score:.2f} {params}")
        for (segment_name, *_), stats in zip(validation_segments, stats_list):
            print("   " + format_stats(segment_name, stats))

    refined_results = []
    seen = set()
    for _, base_params, _ in rough_results[:8]:
        for stop_loss, take_profit, max_hold, cooldown_ticks in product(
            [0.5, 1.0, 2.0, 3.5],
            [None, 1.5, 3.0, 6.0],
            [120, 240, 480],
            [0, 60, 240, 720],
        ):
            params = dict(base_params)
            params.update(
                {
                    "stop_loss": stop_loss,
                    "take_profit": take_profit,
                    "max_hold": max_hold,
                    "cooldown_ticks": cooldown_ticks,
                }
            )
            key = tuple(sorted(params.items(), key=lambda item: item[0]))
            if key in seen:
                continue
            seen.add(key)
            score, stats = evaluate_segments(params, validation_segments)
            refined_results.append((score, params, stats))

    refined_results.sort(key=lambda item: item[0], reverse=True)
    print("Top refined validation candidates with test check:")
    for rank, (score, params, val_stats_list) in enumerate(refined_results[:12], start=1):
        test_stats = evaluate(params, test_prices, test_preds)
        print(f"#{rank} combined_score={score:.2f} params={params}")
        for (segment_name, *_), stats in zip(validation_segments, val_stats_list):
            print("   " + format_stats(segment_name, stats))
        print("   " + format_stats("test", test_stats))


if __name__ == "__main__":
    main()
