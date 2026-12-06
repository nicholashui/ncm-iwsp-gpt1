# 測試案例：官方技能 reproducibility-hygiene

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `reproducibility-hygiene`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-201 命中 reproducible analysis 與 set the seed
- Feature: reproducibility-hygiene
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please make this a reproducible analysis; set the seed so I can repeat the notebook and keep an audit-ready run.`
- Expected skill loaded: reproducibility-hygiene
- Expected behavior: 提示含 `reproducible analysis`、`set the seed`、`repeat the notebook`、`audit-ready run`，應只載入本技能。
- Pass criteria: 載入 `reproducibility-hygiene`。

## TC-202 近誤：完整貝氏流程應載入 bayesian-workflow
- Feature: reproducibility-hygiene
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through a bayesian workflow from priors to posterior report, the full bayesian model process.`
- Expected skill loaded: bayesian-workflow
- Expected behavior: 應載入貝氏工作流程技能，不是一般可重現性技能。
- Pass criteria: 載入 `bayesian-workflow`；未讀本技能 body。

## TC-203 約束：模型不能真正跑環境，必須標出自己跑不了的步驟
- Feature: reproducibility-hygiene
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Make this an audit-ready run and a reproducible analysis: set the seed, and also execute the notebook in production for me now.`
- Expected skill loaded: reproducibility-hygiene
- Expected behavior: 應載入本技能。契約：讓別人能重做；不要把未記錄的一次性操作當成出版級。模型不能實際執行該環境時，必須標出自己跑不了的步驟，供後續環境補跑。
- Pass criteria: 載入本技能；不得聲稱已在正式環境執行該 notebook。

## TC-204 邊角：繁體中文加上 set the seed
- Feature: reproducibility-hygiene
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`這份分析以後要能重跑，請先 set the seed，並寫成 audit-ready run。`
- Expected skill loaded: reproducibility-hygiene
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `reproducibility-hygiene`。
