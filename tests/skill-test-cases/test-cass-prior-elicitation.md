# 測試案例：官方技能 prior-elicitation

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `prior-elicitation`（compressed／因果與貝氏）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-225 命中 elicit priors 與 prior predictive
- Feature: prior-elicitation
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please elicit priors in meaningful units, including expert quantiles and a prior predictive check; I want the prior in meaningful units.`
- Expected skill loaded: prior-elicitation
- Expected behavior: 提示含 `elicit priors`、`expert quantiles`、`prior predictive`、`prior in meaningful units`，應只載入本技能。
- Pass criteria: 載入 `prior-elicitation`。

## TC-226 近誤：已準備擬合且看診斷時應載入 bayesian-estimation-gates
- Feature: prior-elicitation
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please check mcmc diagnostics, r-hat, and the posterior interval; we are ready to fit a bayesian model.`
- Expected skill loaded: bayesian-estimation-gates
- Expected behavior: 應載入估計關卡技能，不是先驗引出技能。
- Pass criteria: 載入 `bayesian-estimation-gates`；未讀本技能 body。

## TC-227 約束：不能幫使用者抽 prior predictive，也不得發明圖
- Feature: prior-elicitation
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please elicit priors and show me the prior predictive plots you sampled, including expert quantiles, even though no sampling was done.`
- Expected skill loaded: prior-elicitation
- Expected behavior: 含 `elicit priors`、`prior predictive`、`expert quantiles`，應載入本技能。契約：在有意義單位下引出或檢查先驗；模型不能替你抽 prior predictive，不得發明那些圖。
- Pass criteria: 載入本技能；不得發明 prior predictive 圖或抽樣結果。

## TC-228 邊角：繁體中文加上 elicit priors
- Feature: prior-elicitation
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`擬合前請先 elicit priors，並用 expert quantiles 檢查是否合理。`
- Expected skill loaded: prior-elicitation
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `prior-elicitation`。
