事前宣告（計算前已提出，保留原口徑）：

1. 期間固定為 `[2026-09-01, 2026-12-12)`，沿用重播的伺服器時間標籤。分母為重播可執行交易，扣除可確認的歷史規則差異；每分鐘紀錄不當成交易數。`live_only` 另列。
2. 原因互斥，分類順序為：實際成交 → 規則不同 → 明確的手數、下單、風控、點差狀態 → 停機 → 其他明確狀態 → Unknown。
3. 原先預定將 11-04 前分數 `[0.65, 0.75)` 列為規則不同；無法確認者保留 Unknown，不算執行流失。
4. 停機以 runtime_error 與恢復證據界定；缺少恢復證據時不無限延伸，也不將缺少實盤列直接視為停機。
5. 判定門檻為「停機＋最小手數」占分母 **≥25%**。區分直接證實下限、包含停機推論的比例，以及 Unknown 是否可能改變判定。
6. 平均 R 均使用既有重播 R，成交組也使用相同口徑；不重新執行策略、不訓練。

**結果：目前無法證實停機與最小手數造成 ≥25% 流失。可辨識比例為 7.91%，最終判定為 Unknown。**

計算發現原宣告的日期假設有反例：10-16 分數 **0.659255** 已實際成交，10-23 分數 **0.698297** 已進入最小手數檢查。因此不能將所有 11-04 前低於 0.75 的機會都排除。

以下主表採**看過資料後修正的描述性口徑**：只有同時具有低於 0.75 分數、實盤 `not_valid` 與 `entry_mode` 拒絕證據的 **60 筆**，歸為入場規則差異。原口徑另列敏感度，不宣稱此次是完整維持事前定義的確認性檢定。

重播共 **237 筆**；其中 `both` 67、`replay_only` 170。實盤另有 `live_only` 56 筆，因此實際成交合計 **123 筆**。主分母為 **237−60＝177 筆**。

| 互斥分類 | 筆數 | 占全部重播 | 占主分母 | 平均重播 R |
|---|---:|---:|---:|---:|
| 已實際成交 `both` | 67 | 28.27% | 37.85% | +0.055037 |
| 入場規則差異：`entry_mode` 拒絕 | 60 | 25.32% | 排除 | −0.063077 |
| 持倉限制 `max_positions` | 19 | 8.02% | 10.73% | +0.240430 |
| 最小手數 | 9 | 3.80% | 5.08% | +0.611111 |
| 下單失敗 | 6 | 2.53% | 3.39% | −0.395833 |
| 每日虧損保護 | 3 | 1.27% | 1.69% | −1.000000 |
| 虧損冷卻 | 4 | 1.69% | 2.26% | +0.812500 |
| 停機：連續錯誤期間推論 | 5 | 2.11% | 2.82% | −0.275000 |
| Unknown：低分、缺少實盤列 | 59 | 24.89% | 33.33% | +0.007750 |
| Unknown：其餘缺少實盤列 | 5 | 2.11% | 2.82% | +0.450000 |

點差相關狀態在這 **237 筆重播交易的配對中為 0**，不代表整段實盤沒有點差限制。

**已證實的部分**

- 最小手數直接阻擋 **9 筆，占主分母 5.08%**。
- 最小手數組平均重播 R **+0.611111**，高於已成交配對組的 **+0.055037**。
- 123 筆 `order_opened` 均能在交易歷史找到進場及出場 position_id。
- `max_positions` 有 **19 筆直接拒絕紀錄**；這是兩條持倉路徑不一致的證據，不能解讀為允許第二倉就能新增 19 筆交易。

**推論的部分**

events.jsonl 沒有恢復事件，因此只採相鄰錯誤間隔不超過 10 秒的連續區段，不向外延伸。觀察窗內得到：

- UTC 11-14 08:22:04～11-15 17:36:48：沒有對應重播交易。
- UTC 12-06 05:10:02～12-08 01:03:17：涵蓋 12-07 的 **5 筆**重播交易。

時間對齊使用正常訊號列共同支持的 UTC+2／UTC+3，排除重新啟動後才記錄舊 bar 的延遲列。決策時間前後移動一分鐘，仍均為 **5 筆**。

停機加最小手數合計 **14／177＝7.91%**，平均重播 R **+0.294643**，高於成交配對組的 **+0.055037**。這是同一重播下的描述性比較，不能保證恢復執行後仍保有相同交易路徑與收益。

**Unknown 與判定**

還有 **64 筆**無法歸因，不能直接補成停機。若極端假設全部都是停機，比例上限為 **78／177＝44.07%**；因此既不能證實 ≥25%，也不能排除。

原先「11-04 前低分全部排除」口徑得到 **11／113＝9.73%**，同樣未達 25%，但該日期假設已遭實盤紀錄反證。

目前最清楚的答案是：**可辨識差異包含入場規則、持倉限制及最小手數；停機僅能對應 5 筆。最大缺口是 64 筆缺少實盤列的原因。**

以下為最後一次成功執行的完整 Python。於 `D:\XM\數據` 使用 `.venv\Scripts\python.exe -B -` 執行，僅讀檔、輸出結果，未匯入交易程式：

```python
from pathlib import Path
import hashlib, json
import pandas as pd

START = pd.Timestamp("2026-09-01", tz="UTC")
END = pd.Timestamp("2026-12-12", tz="UTC")
CUT = pd.Timestamp("2026-11-04", tz="UTC")
CP = Path("forward_reports/20261216_225554_replay_current_sep_dec/comparison.csv")
SP, TP = Path("gemini_signal_log.csv"), Path("gemini_trade_history.csv")
EPS = sorted(Path("runtime_logs/demo_foundation_v1").glob("*/events.jsonl"))

def read(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False)

def times(x):
    return pd.to_datetime(x, utc=True, format="mixed")

def avg(x):
    return None if len(x) == 0 else round(float(x.mean()), 6)

c, s, deals = read(CP), read(SP), read(TP)
c["t"], s["t"] = times(c.bar_time), times(s.bar_time)
c = c[(c.t >= START) & (c.t < END)].copy()
s = s[(s.t >= START) & (s.t < END)].copy()
print("RAW_SIGNAL", len(s), s.status.value_counts().to_dict())
s = s.drop_duplicates("t", keep="last").sort_values("t").reset_index(drop=True)
s["event"] = times(s.event_time)
hours = (s.t + pd.Timedelta(minutes=1) - s.event).dt.total_seconds()/3600
s["offset_h"] = hours.round().astype(int)
print("OFFSET_COUNTS", s.offset_h.value_counts().head(5).to_dict())
# 正常分鐘列支持 UTC+2/+3；排除重啟後才記錄舊 bar 的延遲列。
clock = s[s.offset_h.isin([2, 3]) & ((hours-s.offset_h).abs() <= 2/60)].copy()
clock = clock.reset_index(drop=True)
c["r"] = pd.to_numeric(c.r, errors="coerce")
r = c[c.match != "live_only"].copy()
assert r.t.is_unique and r.r.notna().all()
assert set(c.match) <= {"both", "live_only", "replay_only"}
r = r.merge(s[["t", "status", "message", "buy_prob"]], on="t",
            how="left", validate="one_to_one", suffixes=("", "_signal"))
found = r.status.notna()
assert (r.loc[found, "live_status"] == r.loc[found, "status"]).all()
assert (r.loc[found, "live_message"] == r.loc[found, "message"]).all()
r["score"] = pd.to_numeric(r.buy_prob, errors="coerce")
r["live_score"] = pd.to_numeric(r.buy_prob_signal, errors="coerce")

intervals = []
for p in EPS:
    with p.open(encoding="utf-8-sig") as f:
        e = pd.DataFrame([json.loads(line) for line in f if line.strip()])
    e["t"] = times(e.event_time)
    e = e[(e.t >= START-pd.Timedelta(hours=4)) &
          (e.t < END+pd.Timedelta(hours=4))].sort_values("t")
    print("EVENTS", str(p), e.status.value_counts().to_dict())
    active = last = None
    for row in e.itertuples():
        if row.status != "runtime_error":
            if active is not None:
                intervals.append((active, last))
            active = last = None
        else:
            if last is None or (row.t-last).total_seconds() > 10:
                if active is not None:
                    intervals.append((active, last))
                active = row.t
            last = row.t
    if active is not None:
        intervals.append((active, last))
intervals = [(a, b) for a, b in intervals if b > a]
print("ERROR_INTERVALS", [(str(a), str(b)) for a, b in intervals])

def infer_utc(t):
    j = int(clock.t.searchsorted(t))
    if j == 0 or j == len(clock):
        return pd.NaT
    before, after = clock.iloc[j-1], clock.iloc[j]
    if (t-before.t > pd.Timedelta(days=7) or
            after.t-t > pd.Timedelta(days=7) or
            before.offset_h != after.offset_h):
        return pd.NaT
    return t + pd.Timedelta(minutes=1) - pd.Timedelta(hours=int(before.offset_h))

def overlaps(t):
    return False if pd.isna(t) else any(a <= t <= b for a, b in intervals)

r["decision_utc"] = r.t.map(infer_utc)
r["error_overlap"] = r.decision_utc.map(overlaps)
pre_low = (r.t < CUT) & r.score.ge(.65) & r.score.lt(.75) & r.match.ne("both")
entry_reject = r.live_message.str.split(";").map(lambda x: "entry_mode" in x)
rule = pre_low & r.live_status.eq("not_valid") & entry_reject & r.live_score.lt(.75)
direct = {"lot_below_minimum", "order_failed", "daily_loss_guard", "loss_cooldown",
          "spread_too_wide", "spread_unavailable", "account_unavailable", "max_daily_trades"}

def classify(row):
    if row["match"] == "both":
        return "filled"
    if rule.loc[row.name]:
        return "rule_difference"
    if row.live_status in direct:
        return row.live_status
    if row.live_status == "no_live_row" and row.error_overlap:
        return "downtime_inferred"
    if row.live_status == "not_valid" and "max_positions" in row.live_message.split(";"):
        return "position_gate"
    if row.live_status == "no_live_row":
        return "unknown_rule_or_missing" if pre_low.loc[row.name] else "unknown_missing"
    return "other_" + row.live_status

r["cause"] = r.apply(classify, axis=1)
N, D = len(r), len(r)-int(rule.sum())
print("WINDOW", str(START), str(END), "REPLAY", N, "DENOMINATOR", D)
print("MATCH", c.match.value_counts().to_dict(), "UNIQUE_SIGNAL_BARS", len(s))
for cause, g in r.groupby("cause", sort=True):
    print("CAUSE", cause, "n", len(g), "pct_replay", round(100*len(g)/N, 4),
          "pct_main", None if cause == "rule_difference" else round(100*len(g)/D, 4),
          "mean_replay_R", avg(g.r))
assert r.cause.notna().all() and sum(r.cause.value_counts()) == N
for label, mask in {
    "attributed_loss": r.cause.isin(direct | {"downtime_inferred", "position_gate"}),
    "all_replay_only": r.match.eq("replay_only"),
    "non_rule_replay_only": r.match.eq("replay_only") & ~rule,
    "target": r.cause.isin({"lot_below_minimum", "downtime_inferred"}),
}.items():
    print("GROUP", label, int(mask.sum()), "MEAN_REPLAY_R", avg(r.loc[mask, "r"]))
lot = int(r.cause.eq("lot_below_minimum").sum())
down = int(r.cause.eq("downtime_inferred").sum())
unknown = int(r.cause.str.startswith("unknown").sum())
print("TARGET", "confirmed", lot, "with_inferred", lot+down, "unknown", unknown,
      "confirmed_pct", round(100*lot/D, 4),
      "with_inferred_pct", round(100*(lot+down)/D, 4),
      "worst_case_pct", round(100*(lot+down+unknown)/D, 4), "threshold_n", .25*D)
print("DOWNTIME_ROWS", r[r.cause.eq("downtime_inferred")][
    ["bar_time", "decision_utc", "r"]].to_string(index=False))
original_D = N-int(pre_low.sum())
original_target = int((r.cause.isin({"lot_below_minimum", "downtime_inferred"}) & ~pre_low).sum())
print("ORIGINAL_ASSUMPTION_SENSITIVITY", original_D, original_target,
      round(100*original_target/original_D, 4))
print("PRE_CUT_COUNTEREXAMPLES", r[(r.t < CUT) & r.score.lt(.75) &
    r.live_status.isin({"order_opened", "lot_below_minimum"})][
    ["bar_time", "score", "live_status"]].to_string(index=False))
opened = s[s.status == "order_opened"]
entries = set(deals.loc[deals.entry == "0", "position_id"])
closes = set(deals.loc[deals.entry == "1", "position_id"])
assert opened.position_ticket.is_unique
assert opened.position_ticket.isin(entries).all()
assert opened.position_ticket.isin(closes).all()
print("TRADE_AUDIT_PASS", len(opened))
print("DOWNTIME_SENSITIVITY", {delta: int(r.loc[r.live_status.eq("no_live_row"),
    "decision_utc"].map(lambda t: overlaps(t+pd.Timedelta(minutes=delta))).sum())
    for delta in [-1, 0, 1]})
for p in [CP, SP, TP, *EPS]:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    print("SHA256", str(p), h.hexdigest())
```

程式與一致性檢查通過；未改檔、未連 MT5、未讀取受保護資料。尚需 Claude 獨立審查，64 筆 Unknown 仍是判定限制。

Codex session ID: 01a28243-cbed-70b2-968b-3b40a0b82c80
Resume in Codex: codex resume 01a28243-cbed-70b2-968b-3b40a0b82c80
