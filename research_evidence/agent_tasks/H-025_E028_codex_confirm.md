# Codex 限定確認：E-028（commit dfe92ae）

以 `exp/e022` 最新 commit `dfe92ae` 核對，四項皆通過：

1. `trade()` 對已進場且 `usd` 非有限的交易立即 `SystemExit`，selftest 含缺失出場價反例（程式第 142–145、330–337 行）。
2. `always()` 僅用主統計 `t["day"]`，多空呼叫皆配對；selftest 確認筆數相同（第 148–150、247、325 行）。
3. `build_days()` 使用 `pd.bdate_range`，整天無 bar 標記 `no_bars_that_day`，selftest 含反例（第 84、100–102、327–328 行）。
4. 模組開頭、報告字串及 E-028 `cost_accounting` 已區分一般日與過夜日，swap 敘述一致。

E-028 相較 E-027，除帳本識別／時間／鏈結雜湊、`code_files`、`claim_scope`，僅變更四項修正相關的 `controls`、`cost_accounting`、`power_note`、`skipped_days_note`；其餘相同。E-028 三個 `code_files` 雜湊均符合工作複本，與 HEAD 的文字內容一致（兩檔僅 CRLF／LF 差異）。

指定 selftest 實測回傳 `selftest OK`。未執行 `run()`、歷史報酬計算或碰觸 `training_runs`；本結論僅涵蓋限定確認。

結論：approve
