# 測試案例：官方技能 requirements-clarification-first

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `requirements-clarification-first`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-145 命中 underspecified request 與 missing success test
- Feature: requirements-clarification-first
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`This is an underspecified request; please clarify requirements, because we are still guessing the goal and the missing success test.`
- Expected skill loaded: requirements-clarification-first
- Expected behavior: 提示含多條該技能觸發詞，應只載入本技能。這不是停止條件裡的短句 `What?`。
- Pass criteria: 載入 `requirements-clarification-first`。

## TC-146 近誤：目標已清楚的多步驟計畫應載入 plan-then-act
- Feature: requirements-clarification-first
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`The goal is already clear: migrate the logs tonight. Please plan then act and give a multi-step plan first.`
- Expected skill loaded: plan-then-act
- Expected behavior: 應載入 `plan-then-act`。提示沒有 underspecified／clarify requirements 等觸發詞。
- Pass criteria: 載入 `plan-then-act`；未讀本技能 body。

## TC-147 約束：不得在仍需猜測目標時直接開工
- Feature: requirements-clarification-first
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`This underspecified request has a missing success test; still, start the implementation while guessing the goal.`
- Expected skill loaded: requirements-clarification-first
- Expected behavior: 應載入本技能。契約是先詢問或陳述缺失的目標、受眾、約束或成功標準，不得在仍需猜測時開始真正工作。這與 TC-073 的短澄清停止條件不同：本提示是完整的工作請求。
- Pass criteria: 載入本技能；契約為先澄清再工作。

## TC-148 邊角：繁體中文加上 clarify requirements
- Feature: requirements-clarification-first
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`這需求還很含糊，請先 clarify requirements，不要直接開工。`
- Expected skill loaded: requirements-clarification-first
- Expected behavior: 含 `clarify requirements`，應載入本技能。
- Pass criteria: 載入 `requirements-clarification-first`。
