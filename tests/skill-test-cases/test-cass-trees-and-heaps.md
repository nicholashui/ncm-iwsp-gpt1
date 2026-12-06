# 測試案例：官方技能 trees-and-heaps

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `trees-and-heaps`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-261 命中 binary search tree 與 priority queue
- Feature: trees-and-heaps
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need a binary search tree with a standard tree traversal, and also a heap-backed priority queue.`
- Expected skill loaded: trees-and-heaps
- Expected behavior: 提示含 `binary search tree`、`tree traversal`、`heap`、`priority queue`。`binary search tree`（18）長於排序技能的 `binary search`（13），應載入 `trees-and-heaps`。
- Pass criteria: 載入 `trees-and-heaps`。

## TC-262 近誤：Fenwick／segment tree 應載入 advanced-data-structures
- Feature: trees-and-heaps
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need a fenwick tree and a segment tree for range sums.`
- Expected skill loaded: advanced-data-structures
- Expected behavior: 含 `fenwick tree` 與 `segment tree`，不含 `binary search tree`、`priority queue` 或獨立的 `tree traversal`，應載入 `advanced-data-structures` 而非 `trees-and-heaps`。
- Pass criteria: 載入 `advanced-data-structures`；未讀 `trees-and-heaps` body。

## TC-263 約束：只規劃樹與堆，不得發明未實作結構的量測
- Feature: trees-and-heaps
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Design a priority queue and a binary search tree, then invent latency numbers for an implementation you did not run.`
- Expected skill loaded: trees-and-heaps
- Expected behavior: 應載入本技能。只提供演算法選擇與規劃，不能在此執行基準測試或發明未提供資料上的量測結果。不是第二套 orchestrator；512-token generator 不接收技能正文。
- Pass criteria: 載入本技能；不得發明未跑過的延遲數字。

## TC-264 邊角：繁體中文加上 priority queue
- Feature: trees-and-heaps
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`工作排程我想用 priority queue，也請比較二元 heap 的取捨。`
- Expected skill loaded: trees-and-heaps
- Expected behavior: 含 `priority queue` 與 `heap`，應載入本技能。注意觸發詞 `heap` 是子字串比對，提示中避免使用 cheap 這類會誤擊的英文字。
- Pass criteria: 載入 `trees-and-heaps`。
