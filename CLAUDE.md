@AGENTS.md

# Claude Code 補充

- 規範以 AGENTS.md 為準（含第 31 節雙 Agent 協作）；本檔不另訂規則。
- Codex 外掛（codex@openai-codex）只裝在本專案的 `.claude/settings.json`。
- Stop 審查閘門（review gate）保持關閉，避免兩個 Agent 互相觸發、無限循環。
