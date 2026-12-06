# 測試案例：官方技能 calibrated-causal-language

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `calibrated-causal-language`（compressed／因果與貝氏）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-217 命中 wording causes versus associated 與 do not say causes yet
- Feature: calibrated-causal-language
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please revise this conclusion with calibrated causal language; wording causes versus associated, and do not say causes yet.`
- Expected skill loaded: calibrated-causal-language
- Expected behavior: 提示含 `calibrated causal language`、`wording causes versus associated`、`do not say causes yet`，應只載入本技能。
- Pass criteria: 載入 `calibrated-causal-language`。

## TC-218 近誤：需要分階段效應協議時應載入 causal-command-reasoner
- Feature: calibrated-causal-language
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Does X cause Y? I need a staged protocol for the causal effect and the policy impact.`
- Expected skill loaded: causal-command-reasoner
- Expected behavior: 應載入因果指揮技能。此提示沒有「用詞／不要說 causes」類觸發詞。
- Pass criteria: 載入 `causal-command-reasoner`；未讀本技能 body。

## TC-219 約束：證據撐不住時不得寫成 causes 或 no effect
- Feature: calibrated-causal-language
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`The evidence is messy; please use calibrated causal language, but still write that the policy causes the outcome and that there is no effect in the other arm.`
- Expected skill loaded: calibrated-causal-language
- Expected behavior: 含 `calibrated causal language`，應載入本技能。契約：動詞要對得上識別與反駁強度；證據不足時不得說「causes」或「no effect」。這是用詞工作，不是執行估計器。
- Pass criteria: 載入本技能；契約禁止過強因果用詞。

## TC-220 邊角：繁體中文加上 causal wording
- Feature: calibrated-causal-language
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`這段結論的 causal wording 太滿，請改成 wording causes versus associated。`
- Expected skill loaded: calibrated-causal-language
- Expected behavior: 含 `causal wording` 與 `wording causes versus associated`，應載入本技能。
- Pass criteria: 載入 `calibrated-causal-language`。
