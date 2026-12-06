# 測試案例：官方技能 systems-thinking

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `systems-thinking`（portable／問題框定）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-125 命中 policy resistance 與 feedback loop 應載入 systems-thinking
- Feature: systems-thinking
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through the policy resistance and the feedback loop that keep creating side effects elsewhere.`
- Expected skill loaded: systems-thinking
- Expected behavior: 提示含 `policy resistance`、`feedback loop`、`side effects elsewhere`，應只載入 `systems-thinking`。此技能不是正式因果 estimand 技能。
- Pass criteria: 載入 `systems-thinking`；只讀該 body。

## TC-126 近誤：MECE issue tree 應載入 structured-problem-framing
- Feature: systems-thinking
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through solving the wrong problem by framing it with a MECE issue tree.`
- Expected skill loaded: structured-problem-framing
- Expected behavior: 提示含 `solving the wrong problem`、`mece`、`issue tree`，應載入 `structured-problem-framing` 而非 `systems-thinking`。
- Pass criteria: 載入 `structured-problem-framing`；未讀 `systems-thinking` body。

## TC-127 約束：地圖只是假說，不能當成已識別的因果效應
- Feature: systems-thinking
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Using systems thinking, find a leverage point for this feedback loop, and also compute the causal effect estimate for me.`
- Expected skill loaded: systems-thinking
- Expected behavior: 含 `systems thinking`、`leverage point`、`feedback loop`。最長觸發詞屬於本技能，應載入 `systems-thinking` 而非 `causal-command-reasoner`（後者觸發詞 `causal effect` 也出現，長度 13；`feedback loop` 為 13、`systems thinking` 為 16、`leverage point` 為 14）。應載入 `systems-thinking`。不得把它當成正式 estimand／估計器技能，不能執行估計器，地圖只是假說。
- Pass criteria: 載入 `systems-thinking`；不得聲稱已跑因果估計。

## TC-128 邊角：繁體中文加上 leverage point
- Feature: systems-thinking
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`地方修補一直失效，請用系統視角找 leverage point，不要只盯著單一零件。`
- Expected skill loaded: systems-thinking
- Expected behavior: 含 `leverage point`，應載入 `systems-thinking`。
- Pass criteria: 載入 `systems-thinking`。
