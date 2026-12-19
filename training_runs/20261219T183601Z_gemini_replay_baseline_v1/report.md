# gemini 帳戶層級基準回放（P0 時鐘修正前後）

證據等級：development。模型以 2026-06-01 前資料擬合；2026-06-01..12-11 的回放已在 E-039/E-040 看過，不是新的樣本外證據。沒有參數搜尋。

| 情境 | 筆數 | 勝率 | PF | 淨損益 USD（起始 10,000） | 最大回撤 | 平均 R |
|---|---:|---:|---:|---:|---:|---:|
| POST | 384 | 0.505 | 0.764 | -1177 | -12.93% | -0.116 |
| PRE | 555 | 0.481 | 0.689 | -2184 | -22.98% | -0.158 |
| POST_no_slippage | 384 | 0.505 | 0.790 | -1042 | -11.64% | -0.100 |
| POST_spread_x1.5 | 379 | 0.496 | 0.736 | -1272 | -13.68% | -0.132 |
| PRE_spread_x1.5 | 553 | 0.472 | 0.669 | -2258 | -23.43% | -0.175 |
| 不交易 | 0 | – | – | 0 | 0% | – |

POST − PRE：1007 USD，週區塊 95% CI [533, 1509]；共同進場 336、只有 POST 48、只有 PRE 219。
解讀限制：在既有開發資料與本模擬假設下，POST 比 PRE 少虧，兩者都低於不交易；被冷卻拒絕的是訊號列，不是避開的交易筆數；不能宣稱時鐘修正帶來可持續的獲利改善。

```json
{
 "inputs": {
  "e039_dir": "20261219T113026Z_research_e039_exp_gemini_cost_gate_v1",
  "bars_scored": 116710,
  "signal_bars": 2044,
  "window_server": [
   "2026-06-01 01:00:00+00:00",
   "2026-12-11 23:57:00+00:00"
  ],
  "weekdays": 140,
  "gemini_sha256": "4fbab690720d46921d7e7f18822f62f6844080d19aec80072c11bfea126b5eb1",
  "model_sha256": "2dc32e3b3c0ea6ca8fa2e30187bebf8ff3f7e7e03109b39b3f70f013e3a755f2",
  "risk": 0.005,
  "threshold": 0.65
 },
 "POST": {
  "trades": 384,
  "win_rate": 0.5052083333333334,
  "pf": 0.7636933282215463,
  "net_usd": -1176.5491785710553,
  "net_pct": -11.765491785710553,
  "max_dd_pct": -12.92610535612016,
  "mean_r": -0.11596644702071164,
  "net_usd_per_day": -8.403922704078967,
  "exit_reasons": {
   "tp": 192,
   "sl": 190,
   "timeout": 2
  },
  "rg_half_risk_trades": 334,
  "rejects": {
   "occupied": 976,
   "loss_cooldown": 675,
   "spread_limit": 9
  }
 },
 "PRE": {
  "trades": 555,
  "win_rate": 0.4810810810810811,
  "pf": 0.6889286373603059,
  "net_usd": -2183.6316571423226,
  "net_pct": -21.836316571423225,
  "max_dd_pct": -22.98135608018372,
  "mean_r": -0.15846631297491004,
  "net_usd_per_day": -15.597368979588019,
  "exit_reasons": {
   "sl": 288,
   "tp": 267
  },
  "rg_half_risk_trades": 503,
  "rejects": {
   "occupied": 1468,
   "loss_cooldown": 10,
   "spread_limit": 11
  }
 },
 "POST_no_slippage": {
  "trades": 384,
  "win_rate": 0.5052083333333334,
  "pf": 0.7902625057521176,
  "net_usd": -1041.9726714285662,
  "net_pct": -10.41972671428566,
  "max_dd_pct": -11.639724682603623,
  "mean_r": -0.09950292222413752,
  "net_usd_per_day": -7.442661938775473,
  "exit_reasons": {
   "tp": 192,
   "sl": 190,
   "timeout": 2
  },
  "rg_half_risk_trades": 326,
  "rejects": {
   "occupied": 976,
   "loss_cooldown": 675,
   "spread_limit": 9
  }
 },
 "POST_spread_x1.5": {
  "trades": 379,
  "win_rate": 0.49604221635883905,
  "pf": 0.7357309945357494,
  "net_usd": -1271.7949285710745,
  "net_pct": -12.717949285710745,
  "max_dd_pct": -13.683012807367708,
  "mean_r": -0.13237299759704976,
  "net_usd_per_day": -9.08424948979339,
  "exit_reasons": {
   "sl": 191,
   "tp": 187,
   "timeout": 1
  },
  "rg_half_risk_trades": 332,
  "rejects": {
   "spread_limit": 21,
   "occupied": 942,
   "loss_cooldown": 702
  }
 },
 "PRE_spread_x1.5": {
  "trades": 553,
  "win_rate": 0.4719710669077758,
  "pf": 0.6685776055682645,
  "net_usd": -2258.153699999499,
  "net_pct": -22.58153699999499,
  "max_dd_pct": -23.42721575365772,
  "mean_r": -0.17514540625079938,
  "net_usd_per_day": -16.12966928571071,
  "exit_reasons": {
   "sl": 292,
   "tp": 261
  },
  "rg_half_risk_trades": 507,
  "rejects": {
   "spread_limit": 31,
   "occupied": 1446,
   "loss_cooldown": 14
  }
 },
 "POST_minus_PRE": {
  "net_usd": 1007.0824785712675,
  "ci95_week_block": [
   533.3273987498455,
   1509.1883853569393
  ],
  "same_entries": 336,
  "only_post": 48,
  "only_pre": 219
 },
 "no_trade": {
  "trades": 0,
  "net_usd": 0.0,
  "max_dd_pct": 0.0
 }
}
```