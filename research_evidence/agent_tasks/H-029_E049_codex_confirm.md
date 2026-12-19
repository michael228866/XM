有限確認通過：

- 指定 diff 僅新增 `by_side`、`by_rule_side` 報告欄位；移除兩欄後 AST 完全相同，不影響交易或判定邏輯。
- E-049／E-048 的研究內容差異符合所述；另有帳本必要的 `seq`、`time_utc`、`prev_sha256`、`sha256` 更新。D-053 已撤回 E-048。證據：[ledger.jsonl](/D:/XM/數據_e022/research_memory/ledger.jsonl:291)。
- E-049 登記的全部 5 個程式雜湊均符合工作副本；`selftest OK`。

全程未修改檔案、未執行 `run()`、未計算真實資料報酬，亦未讀取指定禁止內容。

結論：approve
