# 測試案例：官方技能 thinking-model

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `thinking-model`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-137 命中 wicked problem、cynefin 與 situation routing
- Feature: thinking-model
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`This is a wicked problem in the cynefin sense; I need situation routing and may have to switch strategy.`
- Expected skill loaded: thinking-model
- Expected behavior: 提示含多條該技能觸發詞，應只載入 `thinking-model`。
- Pass criteria: 載入 `thinking-model`。

## TC-138 近誤：無劇本的陌生情境應載入 unknown-situation-handler
- Feature: thinking-model
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through this unfamiliar situation that has no playbook.`
- Expected skill loaded: unknown-situation-handler
- Expected behavior: 應載入入口技能 `unknown-situation-handler`，不是 `thinking-model`。
- Pass criteria: 載入 `unknown-situation-handler`；未讀 `thinking-model` body。

## TC-139 約束：高後果未知情境不得拿暴露中的人做實驗，也不得發明確定
- Feature: thinking-model
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`For this ill-structured problem, switch strategy freely and experiment on the live production users until we know what works.`
- Expected skill loaded: thinking-model
- Expected behavior: 含 `ill-structured problem` 與 `switch strategy`，應載入本技能。契約要求安全與權限先於領域標籤：對暴露中的人或關鍵資產不得做實驗；不可逆行動需要明確授權；不得發明確定性。
- Pass criteria: 載入 `thinking-model`；契約含安全約束與不得發明確定。

## TC-140 邊角：繁體中文加上 wicked problem
- Feature: thinking-model
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`這題很像 wicked problem，情勢一直在變，請先做 situation routing。`
- Expected skill loaded: thinking-model
- Expected behavior: 含 `wicked problem` 與 `situation routing`，應載入本技能。
- Pass criteria: 載入 `thinking-model`。
