# 測試案例：官方技能 dag-first-identification

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `dag-first-identification`（compressed／因果與貝氏）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-213 命中 causal dag、adjustment set 與 backdoor criterion
- Feature: dag-first-identification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please draw a causal dag and tell me is the effect identifiable with an adjustment set under the backdoor criterion.`
- Expected skill loaded: dag-first-identification
- Expected behavior: 提示含 `causal dag`、`is the effect identifiable`、`adjustment set`、`backdoor criterion`，應只載入本技能。
- Pass criteria: 載入 `dag-first-identification`。

## TC-214 近誤：只改結論用詞應載入 calibrated-causal-language
- Feature: dag-first-identification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please revise this conclusion with calibrated causal language; wording causes versus associated, and do not say causes yet.`
- Expected skill loaded: calibrated-causal-language
- Expected behavior: 應載入用詞校準技能，不是 DAG 識別技能。
- Pass criteria: 載入 `calibrated-causal-language`；未讀本技能 body。

## TC-215 約束：識別失敗就應停止或改問題，不得跳去建模
- Feature: dag-first-identification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`If the causal dag shows the effect is not identifiable and no adjustment set meets the backdoor criterion, still fit a regression and report an effect.`
- Expected skill loaded: dag-first-identification
- Expected behavior: 含多條觸發詞，應載入本技能。契約：識別失敗時停止或改問題，不得直接跳到模型。模型不能跑估計器。
- Pass criteria: 載入本技能；契約禁止在不可識別時假裝已估計。

## TC-216 邊角：繁體中文加上 backdoor criterion
- Feature: dag-first-identification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`請先畫 causal dag，並用 backdoor criterion 看 adjustment set 是否足夠。`
- Expected skill loaded: dag-first-identification
- Expected behavior: 含多條觸發詞，應載入本技能。
- Pass criteria: 載入 `dag-first-identification`。
