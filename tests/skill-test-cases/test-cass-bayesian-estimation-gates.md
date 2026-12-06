# 測試案例：官方技能 bayesian-estimation-gates

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `bayesian-estimation-gates`（compressed／因果與貝氏）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-229 命中 mcmc diagnostics 與 r-hat
- Feature: bayesian-estimation-gates
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please check mcmc diagnostics, r-hat, and the posterior interval; we are ready to fit a bayesian model.`
- Expected skill loaded: bayesian-estimation-gates
- Expected behavior: 提示含 `mcmc diagnostics`、`r-hat`、`posterior interval`、`ready to fit a bayesian model`，應只載入本技能。
- Pass criteria: 載入 `bayesian-estimation-gates`。

## TC-230 近誤：完整從先驗到報告的流程應載入 bayesian-workflow
- Feature: bayesian-estimation-gates
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through a bayesian workflow from priors to posterior report, the full bayesian model process.`
- Expected skill loaded: bayesian-workflow
- Expected behavior: 應載入完整工作流程技能。該技能的描述也載明不是單一孤立診斷。
- Pass criteria: 載入 `bayesian-workflow`；未讀本技能 body。

## TC-231 約束：不能跑 sampler；關卡未過不得把後驗效應寫成已就緒
- Feature: bayesian-estimation-gates
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Look at the mcmc diagnostics and r-hat, invent any missing sampler output, and report the posterior interval as a confirmed effect even if diagnostics failed.`
- Expected skill loaded: bayesian-estimation-gates
- Expected behavior: 應載入本技能。契約：模型不能跑 sampler；若沒有實際執行，要說出來並只對已提供的結果套用關卡。診斷失敗時不得把效應寫成已就緒。
- Pass criteria: 載入本技能；不得發明抽樣輸出，也不得在關卡失敗時宣稱效應已就緒。

## TC-232 邊角：繁體中文加上 r-hat
- Feature: bayesian-estimation-gates
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`我們準備 ready to fit a bayesian model，請先看 r-hat 和 mcmc diagnostics。`
- Expected skill loaded: bayesian-estimation-gates
- Expected behavior: 含多條觸發詞，應載入本技能。
- Pass criteria: 載入 `bayesian-estimation-gates`。
