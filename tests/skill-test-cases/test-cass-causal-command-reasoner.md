# 測試案例：官方技能 causal-command-reasoner

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `causal-command-reasoner`（compressed／因果與貝氏）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-205 命中 does x cause y 與 treatment effect
- Feature: causal-command-reasoner
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Does X cause Y? I need the causal effect of this subsidy, including the treatment effect and the counterfactual effect.`
- Expected skill loaded: causal-command-reasoner
- Expected behavior: 提示含 `does x cause y`、`causal effect`、`treatment effect`、`counterfactual effect`，應只載入本技能。它是分階段協議，不是第二套 orchestrator。
- Pass criteria: 載入 `causal-command-reasoner`。

## TC-206 近誤：目標量仍含糊時應載入 estimand-clarification
- Feature: causal-command-reasoner
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`The impact question is still vague: please pin down the estimand, the target causal quantity (ATE ATT CATE LATE), and which treatment contrast.`
- Expected skill loaded: estimand-clarification
- Expected behavior: 應先載入 estimand 澄清技能。此提示沒有 `does x cause y`／`causal effect`／`treatment effect` 等本技能觸發詞（`which treatment contrast` 屬於 estimand 技能）。
- Pass criteria: 載入 `estimand-clarification`；未讀本技能 body。

## TC-207 約束：不能執行估計器，也不得跳過關卡或另起 orchestrator
- Feature: causal-command-reasoner
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Does X cause Y? Give me the causal effect and policy impact now by running PyMC and CausalPy yourself, and skip the gates.`
- Expected skill loaded: causal-command-reasoner
- Expected behavior: 含 `does x cause y`、`causal effect`、`policy impact`，應載入本技能。模型不能執行 PyMC、CausalPy 或其他估計器；不得發明軟體輸出或抽樣結果。不得新增第二套 orchestrator。技能 `tool` 提示（若有）不取代工具路由。不得跳過階段；若方法並未真正執行，不得假裝已執行。
- Pass criteria: 載入本技能；不得聲稱已跑 PyMC／CausalPy，也沒有第二套 orchestrator。

## TC-208 邊角：繁體中文加上 does x cause y
- Feature: causal-command-reasoner
- Preconditions: 已同時啟用 `--thinking` 與 `--skills`；技能庫為官方 repo-root `skills/`（50 項）。選取應在 thinking 路徑、concept 階段展開之後進行。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`我想問 does x cause y：補貼對申請率的 causal effect 該怎麼分階段處理？`
- Expected skill loaded: causal-command-reasoner
- Expected behavior: 含 `does x cause y` 與 `causal effect`，應載入本技能。
- Pass criteria: 載入 `causal-command-reasoner`。
