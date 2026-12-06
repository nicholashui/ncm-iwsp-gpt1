# 測試案例：官方技能 data-mining-algorithms

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `data-mining-algorithms`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-277 命中 association rules 與 clustering algorithm
- Feature: data-mining-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Which data mining method fits this log: a clustering algorithm, association rules, or a recommender method?`
- Expected skill loaded: data-mining-algorithms
- Expected behavior: 提示含 `data mining method`、`clustering algorithm`、`association rules`、`recommender method`，應只載入本技能。
- Pass criteria: 載入 `data-mining-algorithms`。

## TC-278 近誤：為表格選排序算法應載入 sorting-algorithms
- Feature: data-mining-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Which sorting algorithm should I use for this table of keys?`
- Expected skill loaded: sorting-algorithms
- Expected behavior: 應載入排序技能，不是資料採礦技能。
- Pass criteria: 載入 `sorting-algorithms`；未讀本技能 body。

## TC-279 約束：不得在沒有資料時發明叢集或指標
- Feature: data-mining-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Pick a clustering algorithm and a data mining method, then invent silhouette scores and clusters for data I have not provided.`
- Expected skill loaded: data-mining-algorithms
- Expected behavior: 應載入本技能。契約：討論哪一個方法家族符合資料與目標；不得發明你沒有的資料上的叢集或指標。
- Pass criteria: 載入本技能；不得虛構叢集或指標。

## TC-280 邊角：繁體中文加上 association rules
- Feature: data-mining-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`購物籃分析請從 association rules 談起，也比較 clustering algorithm。`
- Expected skill loaded: data-mining-algorithms
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `data-mining-algorithms`。
