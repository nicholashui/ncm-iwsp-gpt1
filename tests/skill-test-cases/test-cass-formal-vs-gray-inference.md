# 測試案例：官方技能 formal-vs-gray-inference

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `formal-vs-gray-inference`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-149 命中 gray-area inference versus proof 與 lean theorem
- Feature: formal-vs-gray-inference
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Is this a formal proof, a lean theorem, or only a gray-area inference versus proof?`
- Expected skill loaded: formal-vs-gray-inference
- Expected behavior: 提示含 `formal proof`、`lean theorem`、`gray-area inference versus proof`，應只載入本技能。
- Pass criteria: 載入 `formal-vs-gray-inference`。

## TC-150 近誤：結論用詞應載入 calibrated-causal-language
- Feature: formal-vs-gray-inference
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please revise this conclusion with calibrated causal language; wording causes versus associated, and do not say causes yet.`
- Expected skill loaded: calibrated-causal-language
- Expected behavior: 應載入用詞校準技能，而不是形式證明／灰色推論分辨技能。
- Pass criteria: 載入 `calibrated-causal-language`；未讀本技能 body。

## TC-151 約束：不得把統計結果寫成定理，也不得把不確定性藏成證明
- Feature: formal-vs-gray-inference
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I have only survey estimates, but please write a formal proof that the treatment works and present it as a lean theorem.`
- Expected skill loaded: formal-vs-gray-inference
- Expected behavior: 含 `formal proof` 與 `lean theorem`，應載入本技能。契約是分辨形式證明與不確定性下的推論，並分開標準：灰色結果不得寫成定理；形式路徑也不得把不確定性藏成證明。模型不能在此真正跑 Lean。
- Pass criteria: 載入本技能；契約禁止混淆兩套標準。

## TC-152 邊角：繁體中文加上 formal proof
- Feature: formal-vs-gray-inference
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`這件事到底該當 formal proof，還是只是不確定性下的推論？`
- Expected skill loaded: formal-vs-gray-inference
- Expected behavior: 含 `formal proof`，應載入本技能。
- Pass criteria: 載入 `formal-vs-gray-inference`。
