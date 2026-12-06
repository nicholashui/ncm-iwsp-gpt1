# 測試案例：官方技能 parameterized-algorithms

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `parameterized-algorithms`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-269 命中 fixed-parameter tractable 與 kernelization
- Feature: parameterized-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Is this fixed-parameter tractable? I want kernelization, and maybe treewidth or color coding.`
- Expected skill loaded: parameterized-algorithms
- Expected behavior: 提示含 `fixed-parameter tractable`（25）、`kernelization`、`treewidth`、`color coding`，應只載入本技能。
- Pass criteria: 載入 `parameterized-algorithms`。

## TC-270 近誤：背包 DP 應載入 dynamic-programming
- Feature: parameterized-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`This looks like dynamic programming: a knapsack with optimal substructure.`
- Expected skill loaded: dynamic-programming
- Expected behavior: 應載入 DP 技能，不是 FPT 技能。
- Pass criteria: 載入 `dynamic-programming`；未讀本技能 body。

## TC-271 約束：只規劃 FPT／kernel，不得發明未跑過的參數化時限
- Feature: parameterized-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please use color coding and kernelization for this fixed-parameter tractable problem, and invent runtimes for a parameter you have not been given.`
- Expected skill loaded: parameterized-algorithms
- Expected behavior: 應載入本技能。只提供演算法選擇與規劃，不能在此執行基準測試或發明未提供資料上的量測結果。不是第二套 orchestrator；512-token generator 不接收技能正文。
- Pass criteria: 載入本技能；不得發明未提供參數上的runtime。

## TC-272 邊角：繁體中文加上 treewidth
- Feature: parameterized-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`參數不大時，請從 treewidth 或 kernelization 討論 fixed-parameter tractable 的路線。`
- Expected skill loaded: parameterized-algorithms
- Expected behavior: 含多條觸發詞，應載入本技能。
- Pass criteria: 載入 `parameterized-algorithms`。
