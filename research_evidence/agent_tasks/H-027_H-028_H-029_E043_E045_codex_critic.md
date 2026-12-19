**E-043、E-044、E-045 均需 revise。** 已確認分支 `exp/e022`、HEAD `3f26924`、工作樹乾淨；三份登記的程式 SHA-256 全部符合目前檔案。

兩個原版 selftest 均通過；另執行合成反例。未執行 `run()`、未計算真實資料報酬、未讀取禁止的資料或結果。

上一輪 7 項修正狀態：

| 項目 | 本輪確認 |
|---|---|
| 1. 限價成交前高低點 | 已修正：盤中成交首根不計 TP |
| 2. 首根跳空停損 | 已修正：開盤成交者按不利開盤價停損 |
| 3. H-027 未來出場資料 | **未完整修正：改成事後辨識最後收盤價** |
| 4. mirror 配對與買賣價 | 計算已修正；**逐筆配對尚未保存** |
| 5. FVG 就緒與占用 | 已修正：固定 M15 收盤、實際到期時刻、邊界可重用 |
| 6. 附加成本壓力放大 | 已修正：0.085 不再放大 |
| 7. 漂移與結構效果 | 判定已加入多空各自 > 0；對照仍只能作診斷，不能識別結構因果效果 |

必須修正：

1. **H-027 的最後收盤出場仍有前視，影響 E-043／E-045。**  
   [exp_smc_structure_v1.py:163](D:/XM/數據_e022/exp_smc_structure_v1.py:163) 先查看整天是否還有 20:00 報價，再決定回到當天最後一根收盤平倉。沒有事前交易日曆，就不能在該分鐘知道它是最後一根。

   合成測試使用相同早盤與相同進場：

   | 後續資料 | 程式出場 |
   |---|---|
   | 資料停在 10:00 | 回填為 10:00 收盤平倉，價格 100 |
   | 保留相同前綴，再接 11:00、20:00 | 11:00 跳空停損，價格 95 |

   進場篩選前視已移除，但轉成了出場前視。應使用事前固定日曆，或等到 20:00 後第一個可取得的報價出場並計 swap；不能事後回填最後收盤。登記文字與程式目前相符，**兩者都需要改**。

2. **E-044 尚未完成上一輪要求的逐筆 mirror 留存。**  
   [mirror_fvg():286](D:/XM/數據_e022/exp_smc_structure_v1.py:286) 沒保留事件識別、鏡像進出場價格與出場時間；[run():386](D:/XM/數據_e022/exp_smc_structure_v1.py:386) 又只保存彙總結果。應保存可用事件時間 `t` 與原交易逐筆連接的 mirror CSV，並補進 `retention`。配對樣本、bid／ask 轉換與不占用的計算本身已修正。

3. **E-045 缺少登記要求的淨 R Spearman 週區塊 CI。**  
   [exp_cost_aware_v1.py:105](D:/XM/數據_e022/exp_cost_aware_v1.py:105) 只 bootstrap 毛 R 相關；[第 129 行](D:/XM/數據_e022/exp_cost_aware_v1.py:129) 的淨 R 相關只有點估計。登記 `controls` 要求「成本比與毛 R、淨 R 的 Spearman 相關（週區塊 CI）」，需補齊。

4. **E-045 登記有兩處會留下事後解釋空間。**  
   [ledger.jsonl:277](D:/XM/數據_e022/research_memory/ledger.jsonl:277)：
   - `cost_accounting` 仍寫「×1.5（判定）」，但 `cost_note`、`decision_rule` 與程式均為壓力只報告。須統一為 **×1.5／×2 都不參與 E-045 判定**。
   - `directional_benchmark` 寫「門檻前後……方向曝險相同」不成立。門檻可以不同比例剔除多空交易，H-028 占用釋放也會改變樣本。應改為「沿用相同方向規則，但方向曝險可能改變」，不得據此排除方向／樣本組成影響。

其餘核對結果：

- 事前成本比分子使用已完成決策分鐘的點差；H-027 分母使用該分鐘收盤至停損距離，H-028 使用中點至停損距離。**這些輸入沒有使用未來資訊**；它是登記的成本代理值，不是保證的成交成本。
- H-027 固定每日第一事件後直接剔除，沒有另找當日下一個訊號，符合登記。H-028 加門檻重跑正確；合成測試由 `not_filled、busy` 變為 `cost_gate、not_filled`，確認拒絕掛單不占用。
- `delta_boot()` 使用兩版本週集合的聯集，同一次抽樣共同抽週，再分別計算交易平均；適合目前登記的「每筆平均淨 R 差」。不是逐筆配對，也不是每日收益差的 CI。
- `decide()` 與登記一致：必須同時滿足 Δ CI 下界 > 0、每日淨 R 不下降、門檻後每日淨 R > 0。合成「仍虧損」案例回傳 `inconclusive`；壓力結果確實未送入判定。
- 依你提供的時序，0.10 在看分布前固定；目前 commit 同時保存程式與 `power_note`，**無法單靠 Git 獨立證明這段先後順序**。除上述文字歧義外，未找到可供事後選擇其他門檻的程式路徑；不得再依四分位、單一規則或壓力結果改選主結論。

以下是程式修正草案，**未套用**。已在記憶體中編譯並執行修改版 selftest，均通過；沒有執行修改版 `run()`。採用此出場政策後，須同步更正登記並更新程式雜湊，不能覆寫原登記冒充原版本。

```diff
--- a/exp_smc_structure_v1.py
+++ b/exp_smc_structure_v1.py
@@ -150,7 +150,7 @@
 
 def run_sweeps(b, events, spec, k_mult=1.0):
     """Entry needs only what is known at the sweep close: the next minute must exist before 12:00. Exit: stop, target
-    or 20:00 (open of the first bar at or after it); on a day that ends before 20:00 the close of its last bar."""
+    or the first available open at or after 20:00, including the next day; settle charges crossed rollovers."""
     k = spec["k"] * k_mult
     rows = []
     for ev in events:
@@ -160,21 +160,19 @@
         d = np.datetime64(ev["day"], "ns")
         if i >= len(b.T) or b.T[i] - b.T[i - 1] > np.timedelta64(1, "m") or b.T[i] >= d + hm(spec["london"][1]):
             rows.append({**ev, "status": "no_entry_bar"}); continue
-        day_end = first_at_or_after(b, d + np.timedelta64(1, "D"))  # exclusive
         i_end = first_at_or_after(b, d + hm(spec["sweep_exit"]))
-        close_exit = i_end >= day_end
-        if close_exit:
-            i_end = day_end
         side = ev["side"]
         entry = b.O[i] + (b.S[i] * k if side > 0 else 0.0)
         sl, tp = ev["extreme"], ev["target"]
         risk = (entry - sl) if side > 0 else (sl - entry)
         if risk <= 0 or ((tp - entry) * side) <= 0:
             rows.append({**ev, "status": "entry_beyond_stop_or_target"}); continue
-        px, ix, why = bracket(b, i, side, sl, tp, i_end, k, timeout_close=close_exit)
+        if i_end >= len(b.T):
+            raise ValueError("data end before timeout quote; extend input, do not backdate an exit")
+        px, ix, why = bracket(b, i, side, sl, tp, i_end, k)
         res = settle(b, side, entry, px, i, ix, risk, spec, k)
         # same entry, held to the timeout without stop or target (exit mechanism diagnostic)
-        tpx, tix, _ = bracket(b, i, side, -np.inf * side, np.inf * side, i_end, k, timeout_close=close_exit)
+        tpx, tix, _ = bracket(b, i, side, -np.inf * side, np.inf * side, i_end, k)
         plain = settle(b, side, entry, tpx, i, tix, risk, spec, k)
         j = ev["i_sweep_end"]  # known at the decision: spread and close of the sweep bar's last minute
         rows.append({**ev, "status": "trade", "t_entry": pd.Timestamp(b.T[i]), "t_exit": pd.Timestamp(b.T[ix]),
@@ -283,7 +281,9 @@
         if px is None:
             continue
         res = settle(b, side, entry, px, i, ix, r.risk, spec, k)
-        rows.append({"side": side, "status": "trade", "t_entry": r.t_entry, "reason": why, **res})
+        rows.append({"t": r.t, "side": side, "status": "trade", "t_entry": r.t_entry,
+                     "t_exit": pd.Timestamp(b.T[ix]), "entry": entry, "sl": sl, "tp": tp,
+                     "risk": r.risk, "exit": px, "reason": why, **res})
     return pd.DataFrame(rows)
 
 
@@ -383,7 +383,9 @@
         t.to_csv(run_dir / "h027_days.csv", index=False)
     else:
         res[name]["events"] = int(len(fv_ev))
-        res[name]["mirror_paired_diagnostic"] = summarize(mirror_fvg(b, t, spec), n_days, spec, spec["seed"])
+        paired = mirror_fvg(b, t, spec)
+        paired.to_csv(run_dir / "h028_mirror_pairs.csv", index=False)
+        res[name]["mirror_paired_diagnostic"] = summarize(paired, n_days, spec, spec["seed"])
         ft = t[t["status"] == "trade"]
         if len(ft):
             res[name]["risk_atr_quartiles"] = [float(x) for x in ft["risk_atr"].quantile([.25, .5, .75])]
@@ -504,12 +506,16 @@
     assert bracket(b5, 0, 1, 99.0, 102.0, 5, 1.21, timeout_close=False, intrabar_fill=True)[0] == 99.0
     st = settle(b5, -1, 100.0, 100.0, 1, 2, 1.0, spec, 1.21 * 1.5)
     assert abs(st["usd"] + 0.085) < 1e-12  # the 0.085 extra cost is not scaled by the spread stress
-    # H-027: a day that ends before 20:00 exits at the close of its last bar, without looking ahead
+    # H-027: no hindsight close; wait for the next available quote and charge swap
     early = f[f["TIME_DT"] < day + pd.Timedelta(hours=11)].copy()
     early.loc[early.index[-1], "CLOSE"] = 100.3
-    b6 = Bars(early)
+    tail = pd.DataFrame({"TIME_DT": [day + pd.Timedelta(days=1, hours=1)],
+                         "OPEN": [100.0], "HIGH": [100.0], "LOW": [100.0],
+                         "CLOSE": [100.0], "SPREAD": [10]})
+    b6 = Bars(pd.concat([early, tail], ignore_index=True))
     tr6 = run_sweeps(b6, sweep_events(b6, spec, np.datetime64("2024-03-05"), np.datetime64("2024-03-06")), spec)
-    assert tr6.iloc[0]["reason"] == "time_close" and abs(tr6.iloc[0]["exit"] - (100.3 + 0.121)) < 1e-9, tr6.iloc[0]
+    assert tr6.iloc[0]["reason"] == "time" and tr6.iloc[0]["nights"] == 1, tr6.iloc[0]
+    assert tr6.iloc[0]["t_exit"] == day + pd.Timedelta(days=1, hours=1)
     print("selftest OK")
```

```diff
--- a/exp_cost_aware_v1.py
+++ b/exp_cost_aware_v1.py
@@ -102,10 +102,11 @@
     uw, inv = np.unique(wa, return_inverse=True)
     groups = [np.flatnonzero(inv == k) for k in range(len(uw))]
     rng = np.random.default_rng(S)
-    boots = []
+    boots, boots_net = [], []
     for _ in range(1000):
         ix = np.concatenate([groups[p] for p in rng.integers(0, len(uw), len(uw))])
         boots.append(sp(rr[ix], gr[ix]))
+        boots_net.append(sp(rr[ix], nr[ix]))
     q = np.quantile(base["ratio"], [0.25, 0.5, 0.75, 0.9])
     by_q = {str(k): side_stats(v, n_days) for k, v in base.groupby(pd.qcut(base["ratio"], 4, labels=False))}
     removed = base[(base["rule"] == "H-027") & (base["ratio"] > spec["max_cost_ratio"])]
@@ -126,7 +127,9 @@
                               "gated": side_stats(gated[gated["rule"] == name], n_days)} for name in ("H-027", "H-028")},
            "ratio_quantiles": [float(x) for x in q], "share_above_gate": float((base["ratio"] > spec["max_cost_ratio"]).mean()),
            "spearman_ratio_gross_r": sp(rr, gr), "spearman_ratio_gross_r_ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
-           "spearman_ratio_net_r": sp(rr, nr), "by_ratio_quartile": by_q,
+           "spearman_ratio_net_r": sp(rr, nr),
+           "spearman_ratio_net_r_ci95": [float(np.percentile(boots_net, 2.5)), float(np.percentile(boots_net, 97.5))],
+           "by_ratio_quartile": by_q,
            "h027_removed": side_stats(removed, n_days),
            "h028_gate_status": {str(k): int(v) for k, v in fv_g["status"].value_counts().items()},
            "h028_trades_only_with_gate": int(len(set(fv_g.loc[fv_g["status"] == "trade", "t"]) - set(fv.loc[fv["status"] == "trade", "t"]))),
```

本輪僅確認登記、程式機制與合成案例；未驗證真實資料上的影響，審查通過也不代表策略可部署。

結論：revise（E-043：revise，必修 1；E-044：revise，必修 2；E-045：revise，必修 1、3、4）
