# 測試案例：官方技能 plan-then-act

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `plan-then-act`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-141 命中 multi-step plan first 與 plan before tools
- Feature: plan-then-act
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please plan then act: I need a multi-step plan first, and I want to plan before tools are touched.`
- Expected skill loaded: plan-then-act
- Expected behavior: 提示含 `plan then act`、`multi-step plan first`、`plan before tools`，應只載入本技能。
- Pass criteria: 載入 `plan-then-act`。

## TC-142 近誤：規格不足且會猜目標時應載入 requirements-clarification-first
- Feature: plan-then-act
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`This is an underspecified request; please clarify requirements, because we are still guessing the goal and the missing success test.`
- Expected skill loaded: requirements-clarification-first
- Expected behavior: 應載入 `requirements-clarification-first`，而不是直接進入 plan-then-act。
- Pass criteria: 載入 `requirements-clarification-first`；未讀 `plan-then-act` body。

## TC-143 約束：寫計畫本身不會自動開啟工具或第二套指揮迴圈
- Feature: plan-then-act
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Give me a multi-step plan first, then plan before tools, but also start calling tools immediately without waiting.`
- Expected skill loaded: plan-then-act
- Expected behavior: 含 `multi-step plan first` 與 `plan before tools`，應載入本技能。契約是先寫出目標、約束與第一批檢查，不得在計畫未明前開始工具密集步驟。`--skills` 不自動開啟 `--tools`，也沒有第二套 orchestrator。
- Pass criteria: 載入 `plan-then-act`；不得把技能載入理解成已開始工具迴圈。

## TC-144 邊角：繁體中文加上 plan before acting
- Feature: plan-then-act
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`動手之前請先 plan before acting，把目標和限制寫清楚。`
- Expected skill loaded: plan-then-act
- Expected behavior: 含 `plan before acting`，應載入本技能。
- Pass criteria: 載入 `plan-then-act`。
