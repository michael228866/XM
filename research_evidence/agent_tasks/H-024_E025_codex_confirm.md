# Codex 限定確認：E-025（commit 6d8b2fa，H-024 第 3 輪）

限定確認通過，未發現必改事項。

1. **修正正確、範圍單一**：[load_bars()](/D:/XM/數據_e022/exp_v2_selection_v1.py:176) 保留讀前 SHA-256 核對，解析後先檢查保護下限，再捨棄 `>= read_until` 的列。指定 diff 沒有其他邏輯變更。
2. **預先登記一致**：逐欄比較 E-022、E-025，排除新登記必然不同的身分、時間及帳本鏈結欄位，只有 `code_files.exp_v2_selection_v1.py`、`claim_scope` 附註與 `spec.input_check` 改變。[證據](/D:/XM/數據_e022/research_memory/ledger.jsonl:192)
3. **雜湊相符**：E-025 的 9 個 `code_files` 均與工作複本相符；21 個原始資料檔的集合與 SHA-256 也全部符合 v2 manifest。
4. **確實只捨棄 7 根**：Daily、H2、H3、H4、H6、H8、H12 各一根 `2026-12-16 00:00`。TREND 使用向後 rolling(20)，可用時間為開盤加週期，並以 `merge_asof(direction="backward")` 合併；因此這些末端 bar 不會影響 `2026-12-12` 以前的特徵與評估。[證據](/D:/XM/數據_e022/gold_long_train_v2.py:56)

允許的 selftest 實跑結果為 `selftest OK`；未執行 `run()`，未修改檔案。結束時另見非審查範圍的 `exp_intraday_momentum_v1.py` 出現修改，未觸碰。

結論：approve
