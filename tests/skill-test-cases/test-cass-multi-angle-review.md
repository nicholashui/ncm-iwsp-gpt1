# 測試案例：官方技能 multi-angle-review

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `multi-angle-review`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-185 命中 missed side effects in a review
- Feature: multi-angle-review
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please review a diff and do a pull request review, especially missed side effects in a review.`
- Expected skill loaded: multi-angle-review
- Expected behavior: 提示含 `review a diff`、`pull request review`、`missed side effects in a review`（最長 31），應只載入本技能。
- Pass criteria: 載入 `multi-angle-review`。

## TC-186 近誤：針對安全性的 PR 審查應載入 defensive-change-security-review
- Feature: multi-angle-review
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please do a defensive security review: review our change for security, this is a security review of a pr.`
- Expected skill loaded: defensive-change-security-review
- Expected behavior: 應載入防禦性安全審查技能。此提示沒有 `missed side effects in a review` 等本技能長觸發詞。
- Pass criteria: 載入 `defensive-change-security-review`；未讀本技能 body。

## TC-187 約束：審查計畫或 diff，不代替執行修補或開第二套迴圈
- Feature: multi-angle-review
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Do a pull request review for correctness, list missed side effects in a review, and then apply the patch and start a second orchestrator yourself.`
- Expected skill loaded: multi-angle-review
- Expected behavior: 含最長觸發詞，應載入本技能。契約是多角度審查正確性與交叉影響，不是自己去套用修補或新增 orchestrator，也不是安全漏洞利用指南。
- Pass criteria: 載入本技能；不得把審查做成自動套用修補或第二套指揮迴圈。

## TC-188 邊角：繁體中文加上 review a diff
- Feature: multi-angle-review
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`請 review a diff，重點找被刪掉的行為和交叉影響。`
- Expected skill loaded: multi-angle-review
- Expected behavior: 含 `review a diff`，應載入本技能。
- Pass criteria: 載入 `multi-angle-review`。
