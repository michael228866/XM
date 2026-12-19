1. **登記內容一致。** Python 遞迴比對確認：`spec`、`evaluation_windows`、`decision_rule`、`role`、`hypothesis`、`module` 及其他檔案 hash 完全相同。差異僅指定三項，以及事件本身的 `seq/time_utc/prev_sha256/sha256`。證據：[E-018](/D:/XM/數據/research_memory/ledger.jsonl:150)、[E-019](/D:/XM/數據/research_memory/ledger.jsonl:158)。

2. **程式只改 manifest 格式。** `git diff` 僅新增 `retention_status`、將 `raw_snapshot_retained` 改為 `False`，並將原說明完整移至 `raw_snapshot_note`。排除 manifest 指派後，前後 AST 完全一致，計算與判定未變。現行 SHA-256 符合 E-019：
   `c228e83a9e3d3dbf6abb7060d9695cab7f527e5263503945a828489daad24383`。證據：[格式修改](/D:/XM/數據/exp_h012_v1.py:259)。

3. **E-018 已以 aborted 結案。** manifest、帳本與 registry 一致；`FINALIZED.json` 所列七個檔案雜湊全部通過。未發現 report／metrics 被引用為後續決策依據。惟 registry 自動保存了計算結論，不能僅憑檔案證明 Agent 從未讀取；本次確認限於「未發現引用證據」。證據：[結案原因](/D:/XM/數據/training_runs/20261218T084442Z_research_e018_exp_h012_v1/manifest.json:126)、[帳本結果](/D:/XM/數據/research_memory/ledger.jsonl:157)、[registry](/D:/XM/數據/TRAINING_RUNS.md:99)。

4. **兩項指定驗證均通過，exit code 0：**

   - `research_memory_v1.py verify` → `OK`
   - `exp_h012_v1.py selftest` → `selftest OK`，無警告。

全程唯讀，未執行歷史研究或修改檔案。

結論：approve — E-019 保持原研究設計，程式僅修正 manifest 格式；未引用結果的確認限於可查證紀錄。

