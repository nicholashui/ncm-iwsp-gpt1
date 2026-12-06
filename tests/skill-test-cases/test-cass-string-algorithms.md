# 測試案例：官方技能 string-algorithms

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `string-algorithms`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-257 命中 suffix array、fm-index 與 edit distance
- Feature: string-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need string matching with a suffix array or an fm-index, and I also want the edit distance.`
- Expected skill loaded: string-algorithms
- Expected behavior: 提示含 `string matching`、`suffix array`、`fm-index`、`edit distance`，應只載入本技能。
- Pass criteria: 載入 `string-algorithms`。

## TC-258 近誤：前綴搜尋的 trie 應載入 advanced-data-structures
- Feature: string-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need a trie for prefix search over keys.`
- Expected skill loaded: advanced-data-structures
- Expected behavior: 含觸發詞 `trie`，且不含 `suffix array`、`string matching`、`fm-index` 或 `edit distance`，應載入 `advanced-data-structures` 而非 `string-algorithms`。
- Pass criteria: 載入 `advanced-data-structures`；未讀 `string-algorithms` body。

## TC-259 約束：不得在未見語料上發明執行時間
- Feature: string-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please design a string matching method with a suffix array, and invent runtimes on a corpus I have not provided.`
- Expected skill loaded: string-algorithms
- Expected behavior: 應載入本技能。只提供演算法選擇與規劃，不能在此執行基準測試或發明未提供資料上的量測結果。不是第二套 orchestrator；512-token generator 不接收技能正文。
- Pass criteria: 載入本技能；不得發明未提供語料上的runtime。

## TC-260 邊角：繁體中文加上 edit distance
- Feature: string-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`模糊搜尋請從 edit distance 著手，也比較一下 fm-index。`
- Expected skill loaded: string-algorithms
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `string-algorithms`。
