# 測試案例：官方技能 graph-algorithms

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `graph-algorithms`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-253 命中 shortest path 與 minimum spanning tree
- Feature: graph-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please implement a shortest path method and also consider a minimum spanning tree, plus max flow and strongly connected components.`
- Expected skill loaded: graph-algorithms
- Expected behavior: 提示含 `shortest path`、`minimum spanning tree`、`max flow`、`strongly connected components`，應只載入本技能。
- Pass criteria: 載入 `graph-algorithms`。

## TC-254 近誤：BST 與走訪應載入 trees-and-heaps
- Feature: graph-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need a binary search tree with a standard tree traversal, not a general graph algorithm.`
- Expected skill loaded: trees-and-heaps
- Expected behavior: 含 `binary search tree` 與 `tree traversal`，應載入 `trees-and-heaps`。
- Pass criteria: 載入 `trees-and-heaps`；未讀本技能 body。

## TC-255 約束：只規劃圖算法，不得發明未提供圖上的量測
- Feature: graph-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Give me a shortest path and a minimum spanning tree, and report distances on a graph you have not been shown.`
- Expected skill loaded: graph-algorithms
- Expected behavior: 應載入本技能。只提供演算法選擇與規劃，不能在此執行基準測試或發明未提供資料上的量測結果。不是第二套 orchestrator；512-token generator 不接收技能正文。不得發明未見圖的距離或權重。
- Pass criteria: 載入本技能；不得虛構圖上的量測。

## TC-256 邊角：繁體中文加上 breadth-first search
- Feature: graph-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`連通性我想先用 breadth-first search，再用 shortest path 算距離。`
- Expected skill loaded: graph-algorithms
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `graph-algorithms`。
