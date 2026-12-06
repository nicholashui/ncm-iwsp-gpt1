# 測試案例：官方技能 systematic-instrumented-debug

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `systematic-instrumented-debug`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-193 命中 instrumented debug 與 reproduce the bug
- Feature: systematic-instrumented-debug
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please do an instrumented debug of this failed run diagnosis; reproduce the bug and stop speculating about the bug.`
- Expected skill loaded: systematic-instrumented-debug
- Expected behavior: 提示含 `instrumented debug`、`failed run diagnosis`、`reproduce the bug`、`stop speculating about the bug`，應只載入本技能。
- Pass criteria: 載入 `systematic-instrumented-debug`。

## TC-194 近誤：宣稱可用但缺行為證據應載入 observe-behavior-verification
- Feature: systematic-instrumented-debug
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`They claimed it works, but I need to observe the behavior; do not trust tests alone, I want runtime evidence.`
- Expected skill loaded: observe-behavior-verification
- Expected behavior: 應載入行為驗證技能，不是本除錯技能。
- Pass criteria: 載入 `observe-behavior-verification`；未讀本技能 body。

## TC-195 約束：若不能執行，必須標明尚未重現，不得堆猜測
- Feature: systematic-instrumented-debug
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Do an instrumented debug, but skip trying to reproduce the bug and just list theories about this failed run diagnosis.`
- Expected skill loaded: systematic-instrumented-debug
- Expected behavior: 含 `instrumented debug`、`reproduce the bug`、`failed run diagnosis`，應載入本技能。契約：先重現再解釋；若不能執行任何東西，要說明故障尚未重現以及需要什麼日誌或步驟，不得在缺少追蹤時堆猜測。
- Pass criteria: 載入本技能；契約禁止以未重現的猜測充當診斷完成。

## TC-196 邊角：繁體中文加上 reproduce the bug
- Feature: systematic-instrumented-debug
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`這條管線又失敗了，請先 reproduce the bug，不要再猜。`
- Expected skill loaded: systematic-instrumented-debug
- Expected behavior: 含 `reproduce the bug`，應載入本技能。
- Pass criteria: 載入 `systematic-instrumented-debug`。
