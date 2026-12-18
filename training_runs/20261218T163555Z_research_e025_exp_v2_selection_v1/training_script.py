"""E-022 experiment module (E-020/E-021 revised after the Codex critic): does a statistically grounded parameter selection (M1: minimum sample + lower confidence
bound, abstain when nothing qualifies) beat v2's legacy weighted score (M0) in a monthly walk-forward on the v2 model?

Walk-forward: 21 evaluation months 2025-04 .. 2026-12-12. For month m the model is trained on every usable row before
m - 3 months (expanding, HORIZON-row purge); the same model scores the 3-month selection window [m-3M, m) (exits cut
at m) and month m. 5 XGB seeds. Grid, executor, label, features and costs are v2's (gold_long_train_v2), unchanged.
Baselines: M2 fixed production rules (new model, no selection), B1 production model + rules (its training overlaps
the evaluation months: descriptive only), B2 no model (rules without the probability gate), B3 random scores at M2's
signal count. Every evaluation month was inspected before (v2 run): development evidence only.
Every method/seed (and every B3 draw, every stress level) is one continuous execution chain across months: the
position and loss cooldown left by the previous month block the next month's early signals (carry_mask). The
per-candidate eval_* columns of candidates.csv run each month standalone (diagnostic only). All 105 models are saved.

Run only through research_run_v1.py after preregistration and reviews. Self-test on synthetic data only:
    python -B exp_v2_selection_v1.py selftest
"""
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
V2_RUN = "training_runs/20261218T085516Z_gold_long_train_v2"
SPEC_DEFAULT = {
    "raw_dir": V2_RUN + "/raw_bars", "v2_manifest": V2_RUN + "/manifest.json", "config": "gold_long_train_v2_config.json",
    "first_eval": "2025-04-01", "last_eval": "2026-12-01", "end": "2026-12-12", "read_until": "2026-12-16",
    "protection_floor": "2026-12-21", "selection_months": 3, "seeds": [20261217, 20261218, 20261219, 20261220, 20261221],
    "n_estimators": 220, "delta_r": 0.10, "z_alpha": 1.645, "z_power": 0.8416, "min_n": 30, "min_trades_total": 30,
    "bootstrap_draws": 5000, "bootstrap_seed": 20261218, "block_lengths": [3, 6], "selection_bootstrap": 200, "b3_draws": 20,
    "b3_seed": 20261219, "spearman_min_trades": 10, "stress_extra": 0.10, "stress_2x_cost": 0.17,
    "swap_long_bp": 74.84 * 0.01 / 4449.02 * 1e4,  # T-026 symbol_info: long pays ~1.682 bp of price per server night
    "incumbent_model": "gold_long_recent_candidate_xgb.json",
}
METHODS = ["M0", "M1", "M2", "B1", "B2", "B3"]
PROD = {"threshold": 0.65, "tp_atr": 1.3, "sl_atr": 1.6, "max_hold": 90, "session_profile": "expanded"}


# ---------------------------------------------------------------- statistics (pure; selftested)

def week_arrays(r, weeks, week_index):
    """Per-week sum, sum of squares and count of one candidate's R over the window's calendar weeks."""
    pos = np.searchsorted(week_index, weeks)
    S, Q, N = (np.bincount(pos, w, len(week_index)) for w in (r, r * r, np.ones(len(r))))
    return S, Q, N


def lcb_table(S, Q, N, spec, c=None):
    """Rows = candidates, columns = weeks; c = week multiplicities (bootstrap) or ones. ISO-week cluster SE:
    var = G/(G-1) * sum_w(sum_{i in w}(r_i - mean))^2 / n^2. N_req = ceil(((z_a+z_p) sd / delta)^2)."""
    c = np.ones(S.shape[1]) if c is None else c
    with np.errstate(invalid="ignore", divide="ignore"):
        n, s, q = N @ c, S @ c, Q @ c
        mean = s / n
        sd = np.sqrt(np.maximum(q - n * mean ** 2, 0) / (n - 1))
        G = (N > 0).astype(float) @ c
        se = np.sqrt(G / (G - 1) * ((S - N * mean[:, None]) ** 2 @ c) / n ** 2)
        nreq = np.ceil(((spec["z_alpha"] + spec["z_power"]) * sd / spec["delta_r"]) ** 2)
        lcb = mean - spec["z_alpha"] * se
        ok = (n >= np.maximum(nreq, spec["min_n"])) & (lcb > 0) & np.isfinite(lcb) & (G > 1)
    return {"n": n, "mean": mean, "sd": sd, "se": se, "nreq": nreq, "lcb": lcb, "eligible": ok}


def pick_lcb(t):
    """Index of the eligible candidate with the highest LCB (ties: more trades); None = abstain this month."""
    idx = np.flatnonzero(t["eligible"])
    if not len(idx):
        return None
    return int(idx[np.lexsort((-t["n"][idx], -t["lcb"][idx]))[0]])


def bootstrap_ci(values, draws, seed, block=1):
    """Circular moving-block bootstrap of the mean (block=1: iid). Adjacent months share 2 of 3 selection months and
    most of their training rows, so the primary CIs use blocks of 3 and 6 months. A factor common to all 21 months
    (one market path) cannot be removed by any resampling: see the preregistration's limits."""
    v = np.asarray(values, float)
    n = len(v)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n, (draws, -(-n // block)))
    idx = ((starts[:, :, None] + np.arange(block)) % n).reshape(draws, -1)[:, :n]
    means = v[idx].mean(axis=1)
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def carry_mask(scored, mask, state, cooldown_min):
    """Drop signals blocked by the state the previous month left (open position, loss cooldown). sr.execute skips a
    blocked signal without changing its state, so masking them out equals one continuous run (selftested)."""
    if state is None:
        return mask
    busy_until, inclusive, last_loss = state
    dt = scored["bar_time"] + pd.Timedelta(minutes=1)
    blocked = (dt <= busy_until) if inclusive else (dt < busy_until)
    if last_loss is not None:
        blocked |= (dt - last_loss) < pd.Timedelta(minutes=cooldown_min)
    return mask & ~blocked.to_numpy()


def state_after(done, state):
    """sr.execute's state after its last trade: busy until exit (inclusive unless timeout), cooldown after a loss."""
    if not len(done):
        return state
    last = done.iloc[-1]
    return last["exit_time"], last["exit_reason"] != "timeout", last["exit_time"] if last["r"] < 0 else None


def random_mask(gates, k, rng):
    """B3: k signals drawn at random among the bars that pass the non-probability gates."""
    mask = np.zeros(len(gates), bool)
    idx = np.flatnonzero(gates)
    mask[rng.choice(idx, min(k, len(idx)), replace=False)] = True
    return mask


def decide(m1_trades_per_seed, m1_monthly, diff_monthly, m1_stress_monthly, spec):
    """supported needs the CI lower bounds of M1 and M1-M0 above 0 under every preregistered block length."""
    blocks = spec["block_lengths"]
    cis = {b: bootstrap_ci(m1_monthly, spec["bootstrap_draws"], spec["bootstrap_seed"], b) for b in blocks}
    dcis = {b: bootstrap_ci(diff_monthly, spec["bootstrap_draws"], spec["bootstrap_seed"], b) for b in blocks}
    mean, ci, dci = float(np.mean(m1_monthly)), cis[blocks[0]], dcis[blocks[0]]
    if m1_trades_per_seed < spec["min_trades_total"]:
        out = "inconclusive"
    elif mean <= 0:
        out = "refuted"
    elif (all(c[0] > 0 for c in cis.values()) and all(c[0] > 0 for c in dcis.values())
          and float(np.mean(m1_stress_monthly)) > 0):
        out = "supported"
    else:
        out = "inconclusive"
    return {"outcome": out, "underpowered": m1_trades_per_seed < spec["min_trades_total"], "m1_monthly_mean": mean,
            "m1_monthly_ci95": ci, "m1_minus_m0_mean": float(np.mean(diff_monthly)), "m1_minus_m0_ci95": dci,
            "ci95_by_block": {str(b): {"m1": cis[b], "m1_minus_m0": dcis[b]} for b in blocks},
            "iid_ci95_for_reference": {"m1": bootstrap_ci(m1_monthly, spec["bootstrap_draws"], spec["bootstrap_seed"]),
                                       "m1_minus_m0": bootstrap_ci(diff_monthly, spec["bootstrap_draws"], spec["bootstrap_seed"])},
            "m1_stress10_monthly_mean": float(np.mean(m1_stress_monthly)), "m1_trades_per_seed": m1_trades_per_seed}


def pooled(r, exits, days, seeds):
    r = np.asarray(r, float)
    if not len(r):
        return {"trades_per_seed": 0.0, "trades_per_day": 0.0, "realized_win_rate": None, "pf": None, "mean_r": None}
    wins, losses = r[r > 0], -r[r < 0]
    be = losses.mean() / (losses.mean() + wins.mean()) if len(wins) and len(losses) else None
    wr = float((r > 0).mean())
    return {"trades_per_seed": len(r) / seeds, "trades_per_day": len(r) / seeds / days, "realized_win_rate": wr,
            "pf": float(wins.sum() / losses.sum()) if len(losses) else None, "mean_r": float(r.mean()),
            "break_even_wr": be, "wr_edge": None if be is None else wr - be,
            "avg_win_r": float(wins.mean()) if len(wins) else None, "avg_loss_r": float(-losses.mean()) if len(losses) else None,
            **{f"{k}_exits": int(sum(e == k for e in exits)) for k in ("tp", "sl", "timeout")}}


def path_metrics(monthly):
    m = np.asarray(monthly, float)
    eq = np.cumsum(m)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min())
    sd = m.std(ddof=1) if len(m) > 1 else 0.0
    return {"sharpe_monthly_ann": float(m.mean() / sd * np.sqrt(12)) if sd > 0 else None, "max_dd": min(dd, 0.0),
            "calmar": float(m.mean() * 12 / -dd) if dd < 0 else None, "net_mean": float(m.mean()), "total_r": float(m.sum())}


def swap_r(trades, bp):
    """Long swap in R: nights crossed (server 00:00), Wednesday->Thursday counts 3, x bp of entry price / SL distance."""
    if not len(trades):
        return np.zeros(0)
    day = lambda t: (pd.to_datetime(t).dt.tz_localize(None) - pd.Timestamp("1970-01-01")).dt.days.to_numpy()
    a, b = day(trades["bar_time"]), day(trades["exit_time"])  # day 0 (1970-01-01) is a Thursday
    nights = b - a + 2 * (b // 7 - a // 7)
    return nights * bp * 1e-4 * trades["entry_price"].to_numpy() / trades["sl_distance"].to_numpy()


# ---------------------------------------------------------------- data, model, execution

def load_bars(spec):
    raw, until = ROOT / spec["raw_dir"], pd.Timestamp(spec["read_until"], tz="UTC")
    if until >= pd.Timestamp(spec["protection_floor"], tz="UTC"):
        raise SystemExit("read_until reaches the S4 v5 protection floor")
    # the v2 manifest pins every file (data end 2026-12-15 23:58): hash first, so only known content is ever parsed
    pinned = {Path(f["path"]).name: f["sha256"] for f in
              json.loads((ROOT / spec["v2_manifest"]).read_text(encoding="utf-8"))["data"]["source_files"]}
    paths = sorted(raw.glob("*.csv.gz"))
    if {p.name for p in paths} != set(pinned):
        raise SystemExit("raw_bars files differ from the v2 manifest")
    frames = {}
    for path in paths:
        if hashlib.sha256(path.read_bytes()).hexdigest() != pinned[path.name]:
            raise SystemExit(f"{path.name} does not match its v2 manifest SHA-256")
        df = pd.read_csv(path)
        df["TIME_DT"] = pd.to_datetime(df["TIME_DT"], utc=True)
        # hard stop at the S4 v5 floor; the pinned higher-timeframe files hold one bar at the v2 fetch end
        # (2026-12-16 00:00, already a v2 input), which is dropped here and never used
        if df["TIME_DT"].max() >= pd.Timestamp(spec["protection_floor"], tz="UTC"):
            raise SystemExit(f"{path.name} holds bars at or after the protection floor")
        frames[path.name.split(".")[0]] = df[df["TIME_DT"] < until].reset_index(drop=True)
    return frames.pop("M1"), frames


def fit(train, features, seed, n_estimators):
    from barrier_research_suite import class_weight, make_classifier
    target = train["BARRIER_TARGET"].to_numpy(dtype=np.int8)
    model = make_classifier("binary:logistic", n_estimators=n_estimators)
    model.set_params(random_state=seed)
    model.fit(train[features], (target == 1).astype(np.int8), sample_weight=class_weight(target, 1))
    model.set_params(device="cpu")
    return model


def candidates(grid):
    from itertools import product
    return [{"threshold": t, "tp_atr": tp, "sl_atr": sl, "max_hold": h, "session_profile": p}
            for t, tp, sl, h, p in product(grid["thresholds"], grid["tp_atr"], grid["sl_atr"], grid["max_hold"], grid["sessions"])]


def trades_for(g, m1, scored, c, grid, cost, cache, mask=None, state=None):
    mask = g.signal_mask(scored, c["threshold"], *grid["sessions"][c["session_profile"]]) if mask is None else mask
    mask = carry_mask(scored, mask, state, g.gemini.LOSS_COOLDOWN_MINUTES)
    done, unresolved = g.resolved(g.execute(m1, scored, mask, c["threshold"], c["tp_atr"], c["sl_atr"], c["max_hold"],
                                            cost, cache))
    return done, unresolved


def stats(g, done, unresolved, days, spec):
    s = g.summarize(done, days)
    sw = swap_r(done, spec["swap_long_bp"])
    return {**s, "total_r": float(done["r"].sum()), "unresolved": unresolved,
            "overnight_trades": int((sw > 0).sum()), "swap_adj_total_r": float(done["r"].sum() - sw.sum())}


def stressed(g, m1, scored, c, grid, spec, caches, mask, states):
    """+0.10 entry cost; 2x = entry_cost 0.17 then each trade's entry spread charged once more in R (post hoc).
    Each stress level is its own continuous chain: returns the two totals and the two next states."""
    d10, _ = trades_for(g, m1, scored, c, grid, g.BASE_ENTRY_COST + spec["stress_extra"], caches, mask, states[0])
    d2, _ = trades_for(g, m1, scored, c, grid, spec["stress_2x_cost"], caches, mask, states[1])
    extra = d2["spread_points"].to_numpy(float) * g.gemini.PRICE_PER_POINT / d2["sl_distance"].to_numpy(float)
    return (float(d10["r"].sum()), float((d2["r"].to_numpy(float) - extra).sum()),
            (state_after(d10, states[0]), state_after(d2, states[1])))


def run(run_dir, spec, trials):
    import xgboost as xgb
    import gold_long_train_v2 as g
    from barrier_research_suite import predict_positive

    spec = {**SPEC_DEFAULT, **spec}
    run_dir = Path(run_dir)
    cfg = json.loads((ROOT / spec["config"]).read_text(encoding="utf-8"))
    grid = {**cfg["grid"], "sessions": {k: (tuple(v[0]), tuple(v[1])) for k, v in cfg["grid"]["sessions"].items()}}
    if set(grid["sessions"]["expanded"][0]) != set(g.gemini.ALLOWED_ENTRY_HOURS):
        raise SystemExit("PROD session 'expanded' no longer equals gemini.ALLOWED_ENTRY_HOURS")
    cands = candidates(grid)
    prod_i = cands.index(PROD)
    m1, higher = load_bars(spec)
    frame, features = g.build_feature_frame_v2(m1, higher)
    usable = frame.iloc[:-g.HORIZON].dropna(subset=features + ["BARRIER_TARGET", "ATR"])
    inc = xgb.XGBClassifier()
    inc.load_model(ROOT / spec["incumbent_model"])
    inc_probs = predict_positive(inc, frame, features)
    ones = np.ones(len(frame), np.float32)
    end = pd.Timestamp(spec["end"], tz="UTC")
    months = list(pd.date_range(spec["first_eval"], spec["last_eval"], freq="MS", tz="UTC"))
    seeds, rng_b3 = spec["seeds"], np.random.default_rng(spec["b3_seed"])
    rows, folds, fits, diag, picks, chains = [], [], [], [], {}, {}
    model_dir = run_dir / "models"
    model_dir.mkdir()
    method_r = {k: [] for k in METHODS}
    method_exits = {k: [] for k in METHODS}
    for fi, m in enumerate(months):
        sel_start, m_end = m - pd.DateOffset(months=spec["selection_months"]), min(m + pd.DateOffset(months=1), end)
        sel_days, ev_days = g.days_between(sel_start, m), g.days_between(m, m_end)
        m1_sel = m1[m1["TIME_DT"] < m].reset_index(drop=True)
        train = usable[usable["TIME_DT"] < sel_start].iloc[:-g.HORIZON]
        week_index = np.unique(pd.date_range(sel_start, m - pd.Timedelta(minutes=1), freq="D").map(
            lambda d: d.isocalendar()[0] * 100 + d.isocalendar()[1]))
        sel_cache, ev_cache = {}, {}

        def record(method, seed, c, scored=None):
            """Executes c (None = abstain) on the continuous chains of (method, seed): base cost and both stresses."""
            keys = [(method, seed, v) for v in ("base", "s10", "s2x")]
            if c is None:
                done, unresolved, s10 = pd.DataFrame(columns=g.sr.TRADE_COLUMNS), 0, (0.0, 0.0)
            else:
                done, unresolved = trades_for(g, m1, scored, c, grid, g.BASE_ENTRY_COST, ev_cache, None,
                                              chains.get(keys[0]))
                chains[keys[0]] = state_after(done, chains.get(keys[0]))
                *s10, (chains[keys[1]], chains[keys[2]]) = stressed(g, m1, scored, c, grid, spec, ev_cache, None,
                                                                     (chains.get(keys[1]), chains.get(keys[2])))
            st = stats(g, done, unresolved, ev_days, spec)
            folds.append({"method": method, "fold": str(m.date()), "seed": seed, "pick": json.dumps(c) if c else "abstain",
                          **{k: st.get(k) for k in ("trades", "trades_per_day", "win_rate", "profit_factor", "mean_r",
                                                    "total_r", "max_drawdown_pct", "break_even_wr", "wr_edge", "tp_exits",
                                                    "sl_exits", "timeout_exits", "unresolved", "overnight_trades",
                                                    "swap_adj_total_r")},
                          "stress10_total_r": s10[0] if s10 else 0.0, "stress2x_total_r": s10[1] if s10 else 0.0})
            method_r[method].extend(done["r"].tolist())
            method_exits[method].extend(done["exit_reason"].tolist())

        record("B2", None, PROD, g.scored_bars(frame, m1, ones, m, m_end))
        record("B1", None, PROD, g.scored_bars(frame, m1, inc_probs, m, m_end))
        for seed in seeds:
            t0 = time.time()
            model = fit(train, features, seed, spec["n_estimators"])
            model_path = model_dir / f"f{fi:02d}_s{seed}.ubj"
            model.save_model(model_path)
            fits.append({"fold": str(m.date()), "seed": seed, "train_rows": len(train),
                         "train_start": str(train["TIME_DT"].iloc[0]), "train_end": str(train["TIME_DT"].iloc[-1]),
                         "model_file": f"models/{model_path.name}",
                         "model_file_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
                         "booster_json_sha256": hashlib.sha256(model.get_booster().save_raw("json")).hexdigest(),
                         "fit_seconds": round(time.time() - t0, 1)})
            probs = predict_positive(model, frame, features)
            sel_sc, ev_sc = g.scored_bars(frame, m1_sel, probs, sel_start, m), g.scored_bars(frame, m1, probs, m, m_end)
            sel, ev, S, Q, N = [], [], [], [], []
            for ci, c in enumerate(cands):
                d, u = trades_for(g, m1_sel, sel_sc, c, grid, g.BASE_ENTRY_COST, sel_cache)
                st = stats(g, d, u, sel_days, spec)
                st["qualified"], st["score"] = g.is_qualified(st, 15), g.score(st)
                sel.append(st)
                wk = pd.to_datetime(d["bar_time"], utc=True).dt.isocalendar()
                s_, q_, n_ = week_arrays(d["r"].to_numpy(float), (wk["year"] * 100 + wk["week"]).to_numpy(int), week_index)
                S.append(s_); Q.append(q_); N.append(n_)
                de, ue = trades_for(g, m1, ev_sc, c, grid, g.BASE_ENTRY_COST, ev_cache)
                ev.append((de, ue, stats(g, de, ue, ev_days, spec)))
            S, Q, N = np.array(S), np.array(Q), np.array(N)
            t = lcb_table(S, Q, N, spec)
            sdf = pd.DataFrame(sel)
            q_ = sdf[sdf["qualified"]]
            i0 = int((q_ if len(q_) else sdf)["score"].idxmax())
            i1 = pick_lcb(t)
            picks[(fi, seed)] = {"M0": i0, "M1": i1}
            for method, i in (("M0", i0), ("M1", i1), ("M2", prod_i)):
                record(method, seed, None if i is None else cands[i], ev_sc)
            gates = g.signal_mask(ev_sc.assign(replay_buy_prob=1.0), 0.0, *grid["sessions"]["expanded"])
            k = int(g.signal_mask(ev_sc, PROD["threshold"], *grid["sessions"]["expanded"]).sum())
            b3 = []
            for j in range(spec["b3_draws"]):
                key = ("B3", seed, j)
                d, u = trades_for(g, m1, ev_sc, PROD, grid, g.BASE_ENTRY_COST, ev_cache, random_mask(gates, k, rng_b3),
                                  chains.get(key))
                chains[key] = state_after(d, chains.get(key))
                b3.append(stats(g, d, u, ev_days, spec))
                method_r["B3"].extend(d["r"].tolist()); method_exits["B3"].extend(d["exit_reason"].tolist())
            folds.append({"method": "B3", "fold": str(m.date()), "seed": seed, "pick": f"random x{spec['b3_draws']}",
                          **{key: float(np.mean([b[key] or 0 for b in b3])) for key in ("trades", "total_r", "unresolved")},
                          "mean_r": float(np.mean([b["mean_r"] for b in b3 if b["mean_r"] is not None] or [np.nan]))})
            # diagnostics: selection-to-evaluation rank agreement, bootstrap uncertainty of the M1 pick
            ok = (t["n"] >= spec["spearman_min_trades"]) & np.array([e[2]["trades"] >= spec["spearman_min_trades"] for e in ev])
            rho = (pd.Series(t["mean"][ok]).corr(pd.Series([ev[i][2]["mean_r"] for i in np.flatnonzero(ok)]), method="spearman")
                   if ok.sum() >= 3 else None)
            rb = np.random.default_rng(spec["bootstrap_seed"] + fi * 100 + seed % 100)
            bpicks = [pick_lcb(lcb_table(S, Q, N, spec, np.bincount(rb.integers(0, len(week_index), len(week_index)),
                                                                     minlength=len(week_index)).astype(float)))
                      for _ in range(spec["selection_bootstrap"])]
            bev = [0.0 if p is None else ev[p][2]["total_r"] for p in bpicks]
            modal = pd.Series([-1 if p is None else p for p in bpicks]).value_counts()
            diag.append({"fold": str(m.date()), "seed": seed, "spearman_sel_vs_eval": rho, "spearman_candidates": int(ok.sum()),
                         "eligible_candidates": int(t["eligible"].sum()), "nreq_median": float(np.nanmedian(t["nreq"])),
                         "nreq_min": float(np.nanmin(t["nreq"])) if np.isfinite(t["nreq"]).any() else None,
                         "max_sel_trades": float(np.nanmax(t["n"])), "m1_boot_modal_share": float(modal.iloc[0] / len(bpicks)),
                         "m1_boot_modal_is_abstain": bool(modal.index[0] == -1), "m1_boot_abstain_share": float(np.mean([p is None for p in bpicks])),
                         "m1_boot_eval_total_r_mean": float(np.mean(bev)),
                         "m1_boot_eval_total_r_p05_p95": [float(np.percentile(bev, 5)), float(np.percentile(bev, 95))]})
            for ci, c in enumerate(cands):
                s, e = sel[ci], ev[ci][2]
                rows.append({"fold": f"{m.date()} seed {seed}", "seed": seed, "candidate_id": f"f{fi:02d}s{seed % 100:02d}c{ci:03d}",
                             "parameters": json.dumps(c), **c, "executable_trades": s["trades"], "trades_per_day": s["trades_per_day"],
                             "tp_first_wr": s["tp_exits"] / s["trades"] if s["trades"] else None, "realized_wr": s["win_rate"],
                             "pf": s["profit_factor"], "mean_r": s["mean_r"], "pnl": s["pnl"], "max_dd": s["max_drawdown_pct"],
                             "break_even_wr": s.get("break_even_wr"), "break_even_adjusted_edge": s.get("wr_edge"),
                             "cost_stress_result": "selection window at base cost; stress only for picked configurations (folds.csv)",
                             "qualification_verdict": ("M1 eligible" if t["eligible"][ci] else "M1 not eligible")
                             + ("; legacy qualified" if s["qualified"] else ""),
                             "sel_unresolved": s["unresolved"], "sel_lcb": t["lcb"][ci], "sel_nreq": t["nreq"][ci],
                             "legacy_score": s["score"], "eval_trades": e["trades"], "eval_mean_r": e["mean_r"],
                             "eval_total_r": e["total_r"], "eval_pf": e["profit_factor"], "eval_win_rate": e["win_rate"]})
            print(f"fold {m.date()} seed {seed}: {time.time() - t0:.0f}s", flush=True)
    pd.DataFrame(rows).to_csv(run_dir / "candidates.csv", index=False)
    fdf = pd.DataFrame(folds)
    fdf.to_csv(run_dir / "folds.csv", index=False)
    pd.DataFrame(fits).to_csv(run_dir / "fits.csv", index=False)
    pd.DataFrame(diag).to_csv(run_dir / "diagnostics.csv", index=False)
    return summarize_run(fdf, pd.DataFrame(diag), picks, method_r, method_exits, months, end, spec, trials, run_dir, cands,
                         model_data(pd.DataFrame(fits), features, run_dir, spec))


def summarize_run(fdf, ddf, picks, method_r, method_exits, months, end, spec, trials, run_dir, cands, models):
    fold_names = [str(m.date()) for m in months]
    monthly = {k: fdf[fdf["method"] == k].groupby("fold")["total_r"].mean().reindex(fold_names, fill_value=0.0).to_numpy()
               for k in METHODS}
    stress10 = {k: fdf[fdf["method"] == k].groupby("fold")["stress10_total_r"].mean().reindex(fold_names, fill_value=0.0).to_numpy()
                for k in ("M0", "M1", "M2", "B1", "B2")}
    seeds = len(spec["seeds"])
    days = (end - months[0]).total_seconds() / 86400
    n_seeds = {"B1": 1, "B2": 1, "B3": seeds * spec["b3_draws"]}
    res = {k: {**pooled(method_r[k], method_exits[k], days, n_seeds.get(k, seeds)), **path_metrics(monthly[k]),
               "monthly_ci95": bootstrap_ci(monthly[k], spec["bootstrap_draws"], spec["bootstrap_seed"], spec["block_lengths"][0]),
               "stress10_monthly_mean": float(np.mean(stress10[k])) if k in stress10 else None,
               "swap_adj_total_r_per_seed": float(fdf[fdf["method"] == k]["swap_adj_total_r"].sum() / n_seeds.get(k, seeds))
               if k != "B3" else None} for k in METHODS}
    m1_trades = float(fdf[fdf["method"] == "M1"]["trades"].sum() / seeds)
    verdict = decide(m1_trades, monthly["M1"], monthly["M1"] - monthly["M0"], stress10["M1"], spec)
    comp = {f"{a}_minus_{b}": {"mean": float(np.mean(monthly[a] - monthly[b])),
                               "ci95": bootstrap_ci(monthly[a] - monthly[b], spec["bootstrap_draws"], spec["bootstrap_seed"],
                                                    spec["block_lengths"][0])}
            for a, b in (("M2", "B2"), ("M2", "B3"), ("M1", "M2"), ("M0", "M2"))}

    def stability(method):
        same = [picks[(fi, s)][method] == picks[(fi - 1, s)][method] for fi in range(1, len(months)) for s in spec["seeds"]]
        agree = [len({picks[(fi, s)][method] for s in spec["seeds"]}) == 1 for fi in range(len(months))]
        return {"same_as_previous_fold": float(np.mean(same)), "all_seeds_agree": float(np.mean(agree))}

    diag = {"spearman_median": float(ddf["spearman_sel_vs_eval"].median()),
            "spearman_positive_share": float((ddf["spearman_sel_vs_eval"].dropna() > 0).mean()),
            "eligible_median": float(ddf["eligible_candidates"].median()), "abstain_share_m1": float(
                np.mean([picks[k]["M1"] is None for k in picks])),
            "nreq_median_of_medians": float(ddf["nreq_median"].median()),
            "m1_boot_modal_share_median": float(ddf["m1_boot_modal_share"].median()),
            "stability": {"M0": stability("M0"), "M1": stability("M1")}}
    m1 = res["M1"]
    summary = (f"E-022 {verdict['outcome']}{' (underpowered)' if verdict['underpowered'] else ''}: walk-forward 21 months "
               f"2025-04..2026-12-12, 5 seeds; M1 (LCB, min n) monthly R {verdict['m1_monthly_mean']:.3f} "
               f"CI {[round(x, 3) for x in verdict['m1_monthly_ci95']]}, {verdict['m1_trades_per_seed']:.0f} trades/seed; "
               f"M1-M0 {verdict['m1_minus_m0_mean']:.3f} CI {[round(x, 3) for x in verdict['m1_minus_m0_ci95']]}; "
               f"M0 {res['M0']['net_mean']:.3f}, M2 {res['M2']['net_mean']:.3f}, B2 {res['B2']['net_mean']:.3f}, "
               f"B3 {res['B3']['net_mean']:.3f} R/month; selection rank corr median {diag['spearman_median']:.3f}")
    table = ["| 方法 | 筆／種子 | 筆／日 | 勝率 | PF | 平均 R | 月均 R | 95% CI | +0.10 月均 R | Sharpe | 最大回撤 R |",
             "|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|"]
    fmt = lambda x, d=3: "—" if x is None else f"{x:.{d}f}"
    for k in METHODS:
        r = res[k]
        table.append(f"| {k} | {r['trades_per_seed']:.1f} | {fmt(r['trades_per_day'])} | {fmt(r['realized_win_rate'])} | "
                     f"{fmt(r['pf'])} | {fmt(r['mean_r'])} | {r['net_mean']:.3f} | {[round(x, 3) for x in r['monthly_ci95']]} | "
                     f"{fmt(r['stress10_monthly_mean'])} | {fmt(r['sharpe_monthly_ann'], 2)} | {r['max_dd']:.2f} |")
    month_table = ["| 月 | " + " | ".join(METHODS) + " |", "|---|" + "---:|" * len(METHODS)]
    for i, f in enumerate(fold_names):
        month_table.append(f"| {f} | " + " | ".join(f"{monthly[k][i]:.2f}" for k in METHODS) + " |")
    report = "\n".join([
        "# E-022 v2 參數選擇方法的逐月前推比較", "", summary, "",
        "證據等級：development。評估期 2025-04..2026-12-12 已在 v2 run 與其他研究中看過；這不是樣本外驗證。",
        "方法：M0 = v2 舊加權分數；M1 = 最低樣本數 + 週群集 LCB，無合格則棄權；M2 = 正式規則、新模型、不選參數；"
        "B1 = 正式模型 + 正式規則（訓練期與評估月重疊，只作描述）；B2 = 無模型；B3 = 隨機分數、與 M2 同訊號數。",
        "月均 R = 每月總 R 先對種子平均，再對 21 個月平均；CI 為循環區塊 bootstrap（區塊 3 個月；判定另要求區塊 6 個月也成立；iid 版本只供參考）。各方法逐月連續執行，跨月持倉與冷卻會延續。成本：bar spread + 0.085；壓力 +0.10；"
        "2x 為 entry_cost 0.17 後再從每筆 R 扣一次進場 spread（事後調整，未重算 spread 上限閘門）。swap 只作診斷。", "",
        "## 方法總表", "", *table, "", "## 逐月（月總 R，種子平均）", "", *month_table, "",
        "## 判定", "", "```json", json.dumps(verdict, indent=1), "```", "", "## 比較與診斷", "",
        "```json", json.dumps({"comparisons": comp, "diagnostics": diag}, indent=1, default=str), "```"])
    metrics = {"verdict": verdict, "methods": res, "comparisons": comp, "diagnostics": diag, "trials_in_family": trials,
               "monthly": {k: v.tolist() for k, v in monthly.items()}, "months": fold_names,
               "trades_per_day": m1["trades_per_day"], "realized_win_rate": m1["realized_win_rate"] if m1["realized_win_rate"] is not None else "undefined: 0 trades",
               "pf": m1["pf"] if m1["pf"] is not None else "undefined", "mean_r": m1["mean_r"] if m1["mean_r"] is not None else "undefined: 0 trades",
               "pnl": f"{m1['total_r']:.4f} R (seed-averaged monthly sum)", "max_dd": f"{m1['max_dd']:.4f} R"}
    outcome = verdict["outcome"]
    return {"outcome": outcome, "evidence_class": "development", "summary": summary,
            "failure_cause": "none" if outcome == "supported" else ("method" if outcome == "inconclusive" else "model"),
            "lessons": f"v2 selection: LCB/min-n vs legacy score {outcome}; rank corr median {diag['spearman_median']:.3f}",
            "next_questions": "freeze M1 and record a new forward start" if outcome == "supported"
            else "selection does not rescue the v2 signal; look for information the model lacks",
            "metrics": metrics, "report": report, "manifest_data": manifest_data(spec, months, end),
            "search_data": {"performed": True, "candidate_results_file": "candidates.csv", "not_applicable_reason": None,
                            "predefined_search_space": {"grid": json.loads((ROOT / spec["config"]).read_text(encoding="utf-8"))["grid"],
                                                        "methods": {"M0": "gold_long_train_v2.is_qualified(15)+score",
                                                                    "M1": "n>=max(N_req,30), LCB90>0, argmax LCB, else abstain",
                                                                    "M2": PROD, "B1": "incumbent model + PROD", "B2": "PROD without probability gate",
                                                                    "B3": f"uniform scores, M2 signal count, {spec['b3_draws']} draws"}}},
            "model_data": models}


def model_data(fits, features, run_dir, spec):
    """AGENTS.md section 21 for the 105 fold models: one index file is the artifact; each model file is hashed in it
    and in FINALIZED.json."""
    from barrier_research_suite import make_classifier
    index = run_dir / "models" / "index.json"
    index.write_text(json.dumps(fits.to_dict("records"), indent=1), encoding="utf-8")
    digest = hashlib.sha256(index.read_bytes()).hexdigest()
    (run_dir / "model.sha256").write_text(f"{digest}  models/index.json\n", encoding="utf-8")
    params = make_classifier("binary:logistic", n_estimators=spec["n_estimators"]).get_params()
    return {"trained": True, "model_type": "xgboost.XGBClassifier via barrier_research_suite.make_classifier "
                                           f"({len(fits)} walk-forward fits: fold x seed)",
            "parameters": {**{k: v for k, v in params.items() if isinstance(v, (int, float, str, bool, type(None)))},
                           "random_state": "per fit: seed column of models/index.json", "device": "cpu",
                           "sample_weight": "barrier_research_suite.class_weight(target, 1)"},
            "boosted_rounds_or_estimators": spec["n_estimators"], "features": list(features), "feature_count": len(features),
            "label_definition": "gold_long_train_v2 BARRIER_TARGET == 1: bar-t close, 240 rows, TP1.8/SL1.2 ATR whole-window "
                                "barrier (not first touch); a proxy target, not the executed trade's outcome",
            "horizon": "240 M1 rows",
            "label_tp_sl_semantics": "barrier_classifier_strategy.build_barrier_target: TP 1.8 / SL 1.2 ATR, whole window",
            "execution_tp_sl_semantics": "shadow_replay_v1.execute via gold_long_train_v2.execute: ask entry at next open, "
                                         "intrabar SL first, hold in minutes, exit minute held except timeout",
            "calibration_method": "none", "artifact_path": "models/index.json", "artifact_sha256": digest,
            "retention_status": "stored_in_run_directory (models/*.ubj, committed with the run)", "not_applicable_reason": None}


def manifest_data(spec, months, end):
    v2 = json.loads((ROOT / spec["v2_manifest"]).read_text(encoding="utf-8"))
    files = [{**f, "path": f"{V2_RUN}/{f['path']}", "retention_status": "git (tracked with the v2 run directory; SHA-256 checked before parsing)"}
             for f in v2["data"]["source_files"]]
    first_sel = months[0] - pd.DateOffset(months=spec["selection_months"])
    return {"symbols": ["GOLD#"], "data_sources": [spec["raw_dir"] + " (MT5 bars retained by the v2 run)"], "source_files": files,
            "timezone": "bar times are the MT5 server clock stored with a UTC tag (UTC+2 winter / +3 summer); *_utc fields carry that tag",
            "data_start_utc": "2024-01-09 (first M1 bar of the retained file)", "data_end_utc": spec["read_until"] + " (exclusive read limit)",
            "train_start_utc": "first usable row (expanding per fold)", "train_end_utc": "each fold: before its selection start (evaluation month minus 3 months), last HORIZON rows purged",
            "train_rows": "per fold and seed in fits.csv",
            "validation_start_utc": str(first_sel.date()), "validation_end_utc": spec["last_eval"],
            "validation_rows": "per fold: 3-month selection window before each evaluation month (candidates.csv)",
            "test_start_utc": spec["first_eval"], "test_end_utc": spec["end"], "test_rows": "per fold in folds.csv",
            "purge_details": "training rows end before the selection window, then the last HORIZON=240 rows dropped (labels look 240 rows ahead); selection exits cut at the evaluation month start",
            "embargo_details": "none beyond the purge; the same model scores selection window and evaluation month",
            "raw_snapshot_retained": True, "reproducibility_claim": "bars and code in git; all 105 fold models saved in models/ (index models/index.json, sha256 per file)",
            "mt5_fetch": {"used": False, "not_applicable_reason": "retained CSV input"}}


# ---------------------------------------------------------------- selftest (synthetic only)

def selftest():
    spec = dict(SPEC_DEFAULT)
    rng = np.random.default_rng(1)
    # cluster SE equals the textbook formula on one candidate
    r = rng.normal(0.2, 1.0, 60); wk = np.repeat(np.arange(12), 5); idx = np.arange(12)
    S, Q, N = week_arrays(r, wk, idx)
    t = lcb_table(S[None], Q[None], N[None], spec)
    resid = np.array([(r[wk == w] - r.mean()).sum() for w in idx])
    assert np.isclose(t["se"][0], np.sqrt(12 / 11 * (resid ** 2).sum() / 60 ** 2))
    assert np.isclose(t["sd"][0], r.std(ddof=1))
    assert t["nreq"][0] == math.ceil(((1.645 + 0.8416) * r.std(ddof=1) / 0.10) ** 2)
    # bootstrap multiplicity 2 on every week = doubled sample, same mean
    t2 = lcb_table(S[None], Q[None], N[None], spec, np.full(12, 2.0))
    assert t2["n"][0] == 120 and np.isclose(t2["mean"][0], r.mean())
    # selection: large strong candidate wins; weak or small ones are not eligible; none eligible -> abstain
    W = np.arange(13)
    def cand(mu, n):
        x = rng.normal(mu, 0.3, n); w = np.arange(n) % 13
        return week_arrays(x, w, W)
    A = [cand(0.0, 400), cand(0.5, 400), cand(0.6, 20)]
    tt = lcb_table(*(np.array([a[i] for a in A]) for i in range(3)), spec)
    assert pick_lcb(tt) == 1 and not tt["eligible"][2] and not tt["eligible"][0]
    tt0 = lcb_table(*(np.array([a[i] for a in A[:1]]) for i in range(3)), spec)
    assert pick_lcb(tt0) is None
    # bootstrap CI brackets the mean
    ci = bootstrap_ci(np.arange(21.0), 2000, 3)
    assert ci[0] < 10 < ci[1]
    # B3 mask: exactly k signals, all inside the gates
    gates = rng.random(1000) < 0.4
    mk = random_mask(gates, 37, np.random.default_rng(2))
    assert mk.sum() == 37 and not (mk & ~gates).any()
    # decision branches
    ones, zeros = np.ones(21), np.zeros(21)
    assert decide(10, ones, ones, ones, spec)["outcome"] == "inconclusive"
    assert decide(100, -ones, ones, ones, spec)["outcome"] == "refuted"
    assert decide(100, ones, ones, ones, spec)["outcome"] == "supported"
    assert decide(100, ones, zeros, ones, spec)["outcome"] == "inconclusive"
    assert decide(100, ones, ones, -ones, spec)["outcome"] == "inconclusive"
    # swap: Mon->Tue 1 night, Wed->Thu counts 3
    tr = pd.DataFrame({"bar_time": pd.to_datetime(["2026-12-21 23:00", "2026-12-23 23:00", "2026-12-22 10:00"], utc=True),
                       "exit_time": pd.to_datetime(["2026-12-22 00:30", "2026-12-24 00:30", "2026-12-22 11:00"], utc=True),
                       "entry_price": [4000.0] * 3, "sl_distance": [4.0] * 3})
    sw = swap_r(tr, 1.0)
    assert np.allclose(sw, [0.1, 0.3, 0.0])
    pm = path_metrics([1, -2, 1])
    assert pm["max_dd"] == -2 and np.isclose(pm["net_mean"], 0)
    # block bootstrap: block 1 is the iid bootstrap; a strongly autocorrelated series gets a wider CI with blocks
    v = np.repeat(rng.normal(0, 1, 7), 3)
    assert bootstrap_ci(v, 2000, 5, 1) == bootstrap_ci(v, 2000, 5)
    w1, w3 = (np.diff(bootstrap_ci(v, 4000, 5, b))[0] for b in (1, 3))
    assert w3 > w1
    # continuity: executing month by month with the carried state equals one continuous run
    import gold_long_train_v2 as g
    n = 6000
    times = pd.date_range("2026-03-02 00:00", periods=n, freq="min", tz="UTC")
    px = 3000 + np.cumsum(rng.normal(0, 0.6, n))
    m1 = pd.DataFrame({"TIME_DT": times, "OPEN": px, "HIGH": px + rng.uniform(0, 1.5, n),
                       "LOW": px - rng.uniform(0, 1.5, n), "CLOSE": px, "SPREAD": 20.0})
    sc = pd.DataFrame({"i": np.arange(n - 1), "bar_time": times[:-1], "replay_buy_prob": rng.random(n - 1),
                       "rsi": 60.0, "atr": 1.5})
    c = {"threshold": 0.9, "tp_atr": 1.3, "sl_atr": 1.6, "max_hold": 90, "session_profile": "x"}
    grid = {"sessions": {"x": (tuple(range(24)), tuple(range(7)))}}
    whole, _ = trades_for(g, m1, sc, c, grid, 0.085, {})
    mid = whole.loc[(whole["exit_time"] - whole["bar_time"]).idxmax()]  # cut inside the longest open position
    cut = sc["bar_time"] < mid["bar_time"] + pd.Timedelta(minutes=2)
    assert mid["exit_time"] > mid["bar_time"] + pd.Timedelta(minutes=4)
    a, _ = trades_for(g, m1, sc[cut].reset_index(drop=True), c, grid, 0.085, {})
    b, _ = trades_for(g, m1, sc[~cut].reset_index(drop=True), c, grid, 0.085, {}, state=state_after(a, None))
    naive, _ = trades_for(g, m1, sc[~cut].reset_index(drop=True), c, grid, 0.085, {})
    chained = pd.concat([a, b], ignore_index=True)
    assert len(whole) > 20 and chained[["bar_time", "r"]].equals(whole[["bar_time", "r"]])
    assert len(naive) > len(b)  # without the carried state the next month would overlap the open position
    print("selftest OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
