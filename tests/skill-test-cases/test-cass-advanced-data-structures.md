# 測試案例：官方技能 advanced-data-structures

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `advanced-data-structures`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-245 命中 fenwick tree 與 segment tree
- Feature: advanced-data-structures
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need a fenwick tree or a segment tree for range queries, and maybe union-find for components.`
- Expected skill loaded: advanced-data-structures
- Expected behavior: 提示含 `fenwick tree`、`segment tree`、`union-find`，應只載入本技能。
- Pass criteria: 載入 `advanced-data-structures`。

## TC-246 近誤：只需普通結構時應走一般路由 algorithms
- Feature: advanced-data-structures
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I just need a hash map and a dynamic array; which data structure is the ordinary choice?`
- Expected skill loaded: algorithms
- Expected behavior: 提示含 `which data structure`，且沒有 Union-Find／Fenwick／segment／Bloom／trie 觸發詞，應載入 `algorithms`。本技能也載明：更簡單的陣列、雜湊或 heap 已足夠時不要硬用進階結構。
- Pass criteria: 載入 `algorithms`；未讀本技能 body。

## TC-247 約束：簡單結構已夠時不得硬推進階結構
- Feature: advanced-data-structures
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`For a one-shot membership test with plenty of memory, still insist on a bloom filter and a segment tree even if a hash set would do.`
- Expected skill loaded: advanced-data-structures
- Expected behavior: 含 `bloom filter` 與 `segment tree`，應載入本技能。契約：先寫出所需操作與複雜度，再選結構；簡單結構已夠時不要改用進階結構。只做規劃。
- Pass criteria: 載入本技能；契約含「簡單已夠則不要硬用進階結構」。

## TC-248 邊角：繁體中文加上 segment tree
- Feature: advanced-data-structures
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`區間查詢我想用 segment tree，也考慮 fenwick tree，請比較取捨。`
- Expected skill loaded: advanced-data-structures
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `advanced-data-structures`。
