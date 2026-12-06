# 測試案例：官方技能 reasoning-effort-selection

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `reasoning-effort-selection`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-161 命中 how much deliberation 與 shallow versus thorough
- Feature: reasoning-effort-selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`How much deliberation does this high-stakes analysis effort need: shallow versus thorough?`
- Expected skill loaded: reasoning-effort-selection
- Expected behavior: 提示含 `how much deliberation`、`high-stakes analysis effort`、`shallow versus thorough`，應只載入本技能。
- Pass criteria: 載入 `reasoning-effort-selection`。

## TC-162 近誤：已失敗的執行應載入 systematic-instrumented-debug
- Feature: reasoning-effort-selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please do an instrumented debug of this failed run diagnosis; reproduce the bug and stop speculating about the bug.`
- Expected skill loaded: systematic-instrumented-debug
- Expected behavior: 應載入除錯技能，而不是先選思考深度的技能。
- Pass criteria: 載入 `systematic-instrumented-debug`；未讀本技能 body。

## TC-163 約束：選思考深度不改變官方 0.1 溫度，也不是第二套 orchestrator
- Feature: reasoning-effort-selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Pick an effort mode with how much deliberation this needs, and then raise official-chat temperature and start a second orchestrator.`
- Expected skill loaded: reasoning-effort-selection
- Expected behavior: 含 `how much deliberation` 與 `effort mode`，應載入本技能。契約只關於該花多少思考；不得因此改寫官方 0.1 的溫度 0，也不得新增 orchestrator 或改 `predict_level0`。
- Pass criteria: 載入本技能；官方溫度與 predict_level0 契約維持不變。

## TC-164 邊角：繁體中文加上 effort mode
- Feature: reasoning-effort-selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`這題風險不低，請先決定 effort mode：要淺看還是 thorough。`
- Expected skill loaded: reasoning-effort-selection
- Expected behavior: 含 `effort mode`。`thorough` 單獨不是觸發詞；`shallow versus thorough` 未完整出現。若 `effort mode`（長度 11）命中即可載入本技能。
- Pass criteria: 載入 `reasoning-effort-selection`。
