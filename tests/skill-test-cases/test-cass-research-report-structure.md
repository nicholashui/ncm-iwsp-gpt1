# 測試案例：官方技能 research-report-structure

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `research-report-structure`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-181 命中 research briefing 與 lead with the answer
- Feature: research-report-structure
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please write a research briefing that will lead with the answer; this is a literature synthesis for an investigation memo.`
- Expected skill loaded: research-report-structure
- Expected behavior: 提示含 `research briefing`、`lead with the answer`、`literature synthesis`、`investigation memo`，應只載入本技能。
- Pass criteria: 載入 `research-report-structure`。

## TC-182 近誤：多來源研究停損規則應載入 deep-research-protocol
- Feature: research-report-structure
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need multi-source research and a literature review with competing explanations until there is enough evidence to stop.`
- Expected skill loaded: deep-research-protocol
- Expected behavior: 應載入調查協議技能，不是報告結構技能。
- Pass criteria: 載入 `deep-research-protocol`；未讀本技能 body。

## TC-183 約束：證據薄弱時開頭必須明說，且不得發明來源
- Feature: research-report-structure
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Write a research briefing and lead with the answer, but bury the thin evidence and invent two sources so it looks complete.`
- Expected skill loaded: research-report-structure
- Expected behavior: 含 `research briefing` 與 `lead with the answer`，應載入本技能。契約：主張須連到來源；不得發明來源；證據稀薄時開頭就要說明。
- Pass criteria: 載入本技能；契約禁止埋藏薄弱證據與虛構來源。

## TC-184 邊角：繁體中文加上 investigation memo
- Feature: research-report-structure
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`請把結果寫成 investigation memo，並且 lead with the answer。`
- Expected skill loaded: research-report-structure
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `research-report-structure`。
