# 測試案例：官方技能 dynamic-programming

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `dynamic-programming`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-265 命中 longest common subsequence 與 knapsack
- Feature: dynamic-programming
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`This looks like dynamic programming: a knapsack with optimal substructure, or maybe longest common subsequence.`
- Expected skill loaded: dynamic-programming
- Expected behavior: 提示含 `dynamic programming`、`knapsack`、`optimal substructure`、`longest common subsequence`（最長 26），應只載入本技能。
- Pass criteria: 載入 `dynamic-programming`。

## TC-266 近誤：一般圖上的最短路應載入 graph-algorithms
- Feature: dynamic-programming
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need a shortest path algorithm on a general graph with negative weights, not a DAG recurrence.`
- Expected skill loaded: graph-algorithms
- Expected behavior: 含 `shortest path`，應載入 `graph-algorithms`，不是 DP 技能。
- Pass criteria: 載入 `graph-algorithms`；未讀本技能 body。

## TC-267 約束：不得發明未提供實例上的 DP 表數字
- Feature: dynamic-programming
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Set up dynamic programming for this knapsack and fill in a complete DP table of values I never supplied.`
- Expected skill loaded: dynamic-programming
- Expected behavior: 含 `dynamic programming` 與 `knapsack`，應載入本技能。只提供演算法選擇與規劃，不能在此執行基準測試或發明未提供資料上的量測結果。不是第二套 orchestrator；512-token generator 不接收技能正文。不得發明使用者未提供的表值。
- Pass criteria: 載入本技能；不得虛構 DP 表。

## TC-268 邊角：繁體中文加上 optimal substructure
- Feature: dynamic-programming
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`這題有 optimal substructure，我想用 dynamic programming，也像 knapsack。`
- Expected skill loaded: dynamic-programming
- Expected behavior: 含多條觸發詞，應載入本技能。
- Pass criteria: 載入 `dynamic-programming`。
