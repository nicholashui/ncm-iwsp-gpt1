# 測試案例：官方技能 estimand-clarification

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `estimand-clarification`（compressed／因果與貝氏）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-209 命中 target causal quantity 與 ATE ATT CATE LATE
- Feature: estimand-clarification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please pin down the estimand: I need the target causal quantity (ATE ATT CATE LATE) and which treatment contrast.`
- Expected skill loaded: estimand-clarification
- Expected behavior: 提示含 `estimand`、`ate att cate late`、`target causal quantity`、`which treatment contrast`，應只載入本技能。
- Pass criteria: 載入 `estimand-clarification`。

## TC-210 近誤：已在問 identifiability 與 backdoor 應載入 dag-first-identification
- Feature: estimand-clarification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please draw a causal dag and tell me is the effect identifiable with an adjustment set under the backdoor criterion.`
- Expected skill loaded: dag-first-identification
- Expected behavior: 應載入 DAG／識別技能，而不是仍在澄清目標量的技能。
- Pass criteria: 載入 `dag-first-identification`；未讀本技能 body。

## TC-211 約束：在圖、估計器或結論之前先釘住目標量
- Feature: estimand-clarification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Don't bother with the estimand or the target causal quantity; just run an estimator and give me the effect.`
- Expected skill loaded: estimand-clarification
- Expected behavior: 含 `estimand` 與 `target causal quantity`，應載入本技能。契約是在畫圖、選估計器或下結論之前先釘住處理、結果、母體與對比。模型不能跑估計器。
- Pass criteria: 載入本技能；不得跳過目標量直接假裝已估計。

## TC-212 邊角：繁體中文加上 which treatment contrast
- Feature: estimand-clarification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`先別建模，請幫我釐清 estimand：到底是 which treatment contrast，ATE 還是 ATT？`
- Expected skill loaded: estimand-clarification
- Expected behavior: 含 `estimand` 與 `which treatment contrast`，應載入本技能。單獨 `ate`/`att` 若未組成觸發片語 `ate att cate late` 也不妨，因為其他觸發詞已足夠。
- Pass criteria: 載入 `estimand-clarification`。
