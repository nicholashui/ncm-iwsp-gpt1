# 測試案例：官方技能 algorithms

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `algorithms`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-241 命中 analyze this algorithm 與 choose an algorithm
- Feature: algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please help me choose an algorithm at a general level and analyze this algorithm before we commit to a family.`
- Expected skill loaded: algorithms
- Expected behavior: 提示含 `choose an algorithm` 與 `analyze this algorithm`（最長 22），且不含更具體家族的觸發詞，應載入一般路由技能 `algorithms`。
- Pass criteria: 載入 `algorithms`。

## TC-242 近誤：已指明最短路與 MST 應載入 graph-algorithms
- Feature: algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please implement a shortest path method and also consider a minimum spanning tree.`
- Expected skill loaded: graph-algorithms
- Expected behavior: 家族已明確時，一般路由技能不是替代品。提示含 `shortest path` 與 `minimum spanning tree`，應載入 `graph-algorithms`。
- Pass criteria: 載入 `graph-algorithms`；未讀 `algorithms` body。

## TC-243 約束：只做路由與複雜度規劃，不是第二套執行器
- Feature: algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need algorithm design help: choose an algorithm, then execute it on a hidden dataset and invent the timings.`
- Expected skill loaded: algorithms
- Expected behavior: 含 `algorithm design` 與 `choose an algorithm`，應載入本技能。契約：先路由到正確家族並說明複雜度、不變量與失敗模式；不能在沒有資料時發明計時，也不是第二套 orchestrator。
- Pass criteria: 載入 `algorithms`；不得發明未跑過的基準數字。

## TC-244 邊角：繁體中文加上 which data structure（不指明進階結構）
- Feature: algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`這題還在很一般的層次，which data structure 比較合適？請先 choose an algorithm 的家族。`
- Expected skill loaded: algorithms
- Expected behavior: 含 `which data structure` 與 `choose an algorithm`，且沒有 `fenwick tree`／`segment tree`／`heap` 等更具體觸發詞，應載入 `algorithms`。
- Pass criteria: 載入 `algorithms`。
