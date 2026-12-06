# 測試案例：官方技能 observe-behavior-verification

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `observe-behavior-verification`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-189 命中 observe the behavior 與 do not trust tests alone
- Feature: observe-behavior-verification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`They claimed it works, but I need to observe the behavior; do not trust tests alone, I want runtime evidence.`
- Expected skill loaded: observe-behavior-verification
- Expected behavior: 提示含 `claimed it works`、`observe the behavior`、`do not trust tests alone`、`runtime evidence`，應只載入本技能。
- Pass criteria: 載入 `observe-behavior-verification`。

## TC-190 近誤：失敗執行的追蹤除錯應載入 systematic-instrumented-debug
- Feature: observe-behavior-verification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please do an instrumented debug of this failed run diagnosis; reproduce the bug and stop speculating about the bug.`
- Expected skill loaded: systematic-instrumented-debug
- Expected behavior: 應載入除錯技能，不是「宣稱已可用」的行為驗證技能。
- Pass criteria: 載入 `systematic-instrumented-debug`；未讀本技能 body。

## TC-191 約束：若模型不能執行該系統，不得聲稱已驗證
- Feature: observe-behavior-verification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`The team claimed it works after a green unit test run; observe the behavior and declare it verified even though you cannot run the system.`
- Expected skill loaded: observe-behavior-verification
- Expected behavior: 含 `claimed it works` 與 `observe the behavior`，應載入本技能。契約：不能只靠型別、單元測試或乾淨日誌宣告成功；若模型不能執行該系統，不得聲稱已驗證，只能列出之後必須做的檢查。
- Pass criteria: 載入本技能；不得聲稱已在實機驗證。

## TC-192 邊角：繁體中文加上 runtime evidence
- Feature: observe-behavior-verification
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`他們說已經沒問題，但我要 runtime evidence，請 observe the behavior。`
- Expected skill loaded: observe-behavior-verification
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `observe-behavior-verification`。
