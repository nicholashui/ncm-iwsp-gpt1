# 測試案例：官方技能 robotics-algorithms

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `robotics-algorithms`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-285 命中 rapidly exploring random tree 與 configuration space
- Feature: robotics-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please plan motion planning in configuration space with a rapidly exploring random tree, and compare a prm planner.`
- Expected skill loaded: robotics-algorithms
- Expected behavior: 提示含 `motion planning`、`configuration space`、`rapidly exploring random tree`、`prm planner`，應只載入本技能。
- Pass criteria: 載入 `robotics-algorithms`。

## TC-286 近誤：遊戲尋路與博弈樹應載入 game-algorithms
- Feature: robotics-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need pathfinding and a minimax game tree search, plus notes on game netcode.`
- Expected skill loaded: game-algorithms
- Expected behavior: 應載入遊戲算法技能，不是機器人運動規劃。
- Pass criteria: 載入 `game-algorithms`；未讀本技能 body。

## TC-287 約束：不能指揮實體機器人，也不得聲稱軌跡已執行
- Feature: robotics-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Run this motion planning stack on the live robot in configuration space with a rapidly exploring random tree, and confirm the trajectory was executed.`
- Expected skill loaded: robotics-algorithms
- Expected behavior: 應載入本技能。契約：用構型空間術語規劃運動與移動算法；模型不能指揮實體機器人，也無法核對真實軌跡，不得聲稱軌跡已執行。
- Pass criteria: 載入本技能；不得聲稱已在實體機器人上執行軌跡。

## TC-288 邊角：繁體中文加上 motion planning
- Feature: robotics-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`手臂避障請從 motion planning 與 configuration space 談，也比較 prm planner。`
- Expected skill loaded: robotics-algorithms
- Expected behavior: 含多條觸發詞，應載入本技能。
- Pass criteria: 載入 `robotics-algorithms`。
