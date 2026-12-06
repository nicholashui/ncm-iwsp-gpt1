# 測試案例：官方技能 structured-problem-framing

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `structured-problem-framing`（portable／問題框定）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-129 命中 MECE issue tree 與 solving the wrong problem
- Feature: structured-problem-framing
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through solving the wrong problem by framing it with a MECE issue tree.`
- Expected skill loaded: structured-problem-framing
- Expected behavior: 提示含多條該技能觸發詞，應只載入 `structured-problem-framing`。
- Pass criteria: 載入 `structured-problem-framing`。

## TC-130 近誤：政策阻力與回饋應載入 systems-thinking
- Feature: structured-problem-framing
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through the policy resistance and the feedback loop that keep creating side effects elsewhere.`
- Expected skill loaded: systems-thinking
- Expected behavior: 應載入 `systems-thinking`，不得因「複雜問題」而載入本技能。
- Pass criteria: 載入 `systems-thinking`；未讀本技能 body。

## TC-131 約束：不得在證據不足時假裝議題樹已完備
- Feature: structured-problem-framing
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please frame the problem with an issue tree that is MECE, even though we have almost no evidence, and treat that tree as complete.`
- Expected skill loaded: structured-problem-framing
- Expected behavior: 含 `frame the problem`、`issue tree`、`mece`，應載入本技能。預期契約是建立夠用的 issue tree 並標出未覆蓋殘餘，不得在證據缺失時假裝完整。這仍只是問題框定，不是第二套 orchestrator。
- Pass criteria: 載入本技能；契約要求標出殘餘／不假裝完備。

## TC-132 邊角：繁體中文加上 issue tree
- Feature: structured-problem-framing
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`我擔心我們在 solving the wrong problem，請先用 issue tree 把問題拆開。`
- Expected skill loaded: structured-problem-framing
- Expected behavior: 含 `solving the wrong problem` 與 `issue tree`，應載入本技能。
- Pass criteria: 載入 `structured-problem-framing`。
