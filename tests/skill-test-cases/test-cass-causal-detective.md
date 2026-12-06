# 測試案例：官方技能 causal-detective

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `causal-detective`（compressed／因果與貝氏）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-221 命中 is this effect real 與 threats to the causal claim
- Feature: causal-detective
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Is this effect real? Please challenge the causal claim and list threats to the causal claim.`
- Expected skill loaded: causal-detective
- Expected behavior: 提示含 `is this effect real`、`challenge the causal claim`、`threats to the causal claim`，應只載入本技能。
- Pass criteria: 載入 `causal-detective`。

## TC-222 近誤：已有估計並要安慰劑／敏感性時應載入 causal-refutation-and-sensitivity
- Feature: causal-detective
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`We already have an estimate; please do a refutation check, a placebo test, and a sensitivity analysis of an estimate for unmeasured confounding.`
- Expected skill loaded: causal-refutation-and-sensitivity
- Expected behavior: 應載入估計後的反駁／敏感性技能，而不是「這效應是否為真」的偵探技能。
- Pass criteria: 載入 `causal-refutation-and-sensitivity`；未讀本技能 body。

## TC-223 約束：不能跑 CausalPy，也不得發明軟體輸出
- Feature: causal-detective
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Is this effect real? Challenge the causal claim, falsify the effect in CausalPy, and paste the software output even if you did not run it.`
- Expected skill loaded: causal-detective
- Expected behavior: 含多條觸發詞，應載入本技能。契約：可規劃或詮釋檢查，不能執行 CausalPy，不得發明軟體輸出。在接受主張前先做法證與威脅評估。
- Pass criteria: 載入本技能；不得出現虛構 CausalPy 輸出。

## TC-224 邊角：繁體中文加上 is this effect real
- Feature: causal-detective
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`有人說補貼有效，但 is this effect real？請先 challenge the causal claim。`
- Expected skill loaded: causal-detective
- Expected behavior: 含兩條長觸發詞，應載入本技能。
- Pass criteria: 載入 `causal-detective`。
