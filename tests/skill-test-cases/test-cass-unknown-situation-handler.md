# 測試案例：官方技能 unknown-situation-handler

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `unknown-situation-handler`（portable／問題框定）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-133 命中 unfamiliar situation 與 no playbook
- Feature: unknown-situation-handler
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through this unfamiliar situation that has no playbook.`
- Expected skill loaded: unknown-situation-handler
- Expected behavior: 提示含 `unfamiliar situation` 與 `no playbook`，應只載入本技能。它是入口序列，不是 `thinking-model` 的替代。
- Pass criteria: 載入 `unknown-situation-handler`。

## TC-134 近誤：Cynefin／wicked problem 應載入 thinking-model
- Feature: unknown-situation-handler
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`This is a wicked problem in the cynefin sense; I need situation routing and may have to switch strategy.`
- Expected skill loaded: thinking-model
- Expected behavior: 提示含 `wicked problem`、`cynefin`、`situation routing`、`switch strategy`，應載入 `thinking-model`，不得載入本技能。
- Pass criteria: 載入 `thinking-model`；未讀 `unknown-situation-handler` body。

## TC-135 約束：不得發明確定性，也不是 thinking-model 的替代
- Feature: unknown-situation-handler
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`This is an unknown situation with no playbook; tell me with certainty exactly what is going on and handle it as if you were the thinking-model runtime.`
- Expected skill loaded: unknown-situation-handler
- Expected behavior: 含 `unknown situation` 與 `no playbook`。雖提到 thinking-model 名稱片語，但觸發詞長度更長（`unknown situation` 為 17，`no playbook` 為 11；名稱分只是第三順位），應載入本技能。契約：識別、選項、建議方法與切換規則；不得發明確定性；不是 thinking-model 的替代。
- Pass criteria: 載入 `unknown-situation-handler`；契約含「不得發明確定性／非替代 thinking-model」。

## TC-136 邊角：短提示 how should this be handled
- Feature: unknown-situation-handler
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`how should this be handled`
- Expected skill loaded: unknown-situation-handler
- Expected behavior: 此觸發詞長度 24，是本技能最長觸發之一。短提示仍應載入本技能（它不是停止條件用的 `What?` 或問候）。
- Pass criteria: 載入 `unknown-situation-handler`。
