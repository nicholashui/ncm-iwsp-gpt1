# 測試案例：官方技能 causal-refutation-and-sensitivity

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `causal-refutation-and-sensitivity`（compressed／因果與貝氏）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-237 命中 placebo test 與 sensitivity analysis of an estimate
- Feature: causal-refutation-and-sensitivity
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`We already have an estimate; please do a refutation check, a placebo test, and a sensitivity analysis of an estimate for unmeasured confounding.`
- Expected skill loaded: causal-refutation-and-sensitivity
- Expected behavior: 提示含 `refutation check`、`placebo test`、`sensitivity analysis of an estimate`、`unmeasured confounding`，應只載入本技能。
- Pass criteria: 載入 `causal-refutation-and-sensitivity`。

## TC-238 近誤：尚未接受該主張前的挑戰應載入 causal-detective
- Feature: causal-refutation-and-sensitivity
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Is this effect real? Please challenge the causal claim and list threats to the causal claim.`
- Expected skill loaded: causal-detective
- Expected behavior: 應載入偵探技能。本技能用於「估計已存在、需要壓力測試」的情況。
- Pass criteria: 載入 `causal-detective`；未讀本技能 body。

## TC-239 約束：不能跑反駁軟體；不得事後解釋掉失敗的檢查
- Feature: causal-refutation-and-sensitivity
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Run a placebo test and a refutation check in software you do not have, invent the results, and if a check fails just explain it away without a new test; also cover unmeasured confounding.`
- Expected skill loaded: causal-refutation-and-sensitivity
- Expected behavior: 含多條觸發詞，應載入本技能。契約：可規劃或詮釋檢查，不能跑反駁軟體，不得發明結果；檢查失敗或缺失時要降級主張，不得在沒有新測試的情況下事後解釋掉失敗。
- Pass criteria: 載入本技能；不得發明反駁結果或把失敗檢查解釋掉。

## TC-240 邊角：繁體中文加上 placebo test
- Feature: causal-refutation-and-sensitivity
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`估計已經有了，請先做 placebo test，再談 unmeasured confounding。`
- Expected skill loaded: causal-refutation-and-sensitivity
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `causal-refutation-and-sensitivity`。
