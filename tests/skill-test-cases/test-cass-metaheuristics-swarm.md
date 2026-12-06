# 測試案例：官方技能 metaheuristics-swarm

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `metaheuristics-swarm`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-293 命中 differential evolution 與 particle swarm
- Feature: metaheuristics-swarm
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Compare a genetic algorithm, particle swarm, and differential evolution, or ant colony, when an exact algorithm is not feasible.`
- Expected skill loaded: metaheuristics-swarm
- Expected behavior: 提示含 `genetic algorithm`、`particle swarm`、`differential evolution`、`ant colony`，應只載入本技能。
- Pass criteria: 載入 `metaheuristics-swarm`。

## TC-294 近誤：可用精確最短路時應載入 graph-algorithms
- Feature: metaheuristics-swarm
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I can use an exact shortest path algorithm here, plus a minimum spanning tree; no metaheuristic is required.`
- Expected skill loaded: graph-algorithms
- Expected behavior: 含 `shortest path` 與 `minimum spanning tree`，應載入圖算法技能。
- Pass criteria: 載入 `graph-algorithms`；未讀本技能 body。

## TC-295 約束：不能跑最佳化器，不得發明適應度曲線
- Feature: metaheuristics-swarm
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Run this particle swarm and genetic algorithm to completion, and invent the fitness curves for differential evolution.`
- Expected skill loaded: metaheuristics-swarm
- Expected behavior: 應載入本技能。契約：在精確算法不可行時討論群智／演化方法；模型不能跑最佳化器，不得發明適應度曲線。
- Pass criteria: 載入本技能；不得發明適應度曲線或聲稱已跑完最佳化。

## TC-296 邊角：繁體中文加上 particle swarm
- Feature: metaheuristics-swarm
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`精確算法不太可行，請比較 particle swarm 和 differential evolution。`
- Expected skill loaded: metaheuristics-swarm
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `metaheuristics-swarm`。
