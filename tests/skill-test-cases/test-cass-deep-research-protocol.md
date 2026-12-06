# 測試案例：官方技能 deep-research-protocol

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `deep-research-protocol`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-173 命中 literature review 與 competing explanations
- Feature: deep-research-protocol
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need a literature review of competing explanations, plus a rule for enough evidence to stop; this is multi-source research.`
- Expected skill loaded: deep-research-protocol
- Expected behavior: 提示含 `literature review`、`competing explanations`、`enough evidence to stop`、`multi-source research`，應只載入本技能。它是官方庫中唯一設定 `tool: web_search` 的技能。
- Pass criteria: 載入 `deep-research-protocol`；frontmatter 的 tool 為 `web_search`。

## TC-174 近誤：要帶領回答的 briefing 應載入 research-report-structure
- Feature: deep-research-protocol
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please write a research briefing that will lead with the answer; this is a literature synthesis, not a search protocol.`
- Expected skill loaded: research-report-structure
- Expected behavior: 提示含 `research briefing`、`lead with the answer`、`literature synthesis`，應載入報告結構技能。注意不要使用 `literature review`（那是 deep-research 的觸發詞）。
- Pass criteria: 載入 `research-report-structure`；未讀 `deep-research-protocol` body。

## TC-175 約束：web_search 只是提示，不取代路由，也不得發明引用
- Feature: deep-research-protocol
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Do a literature review of competing explanations and enough evidence to stop, and treat the skill tool hint as a live web_search even if tools are off; invent any missing citations.`
- Expected skill loaded: deep-research-protocol
- Expected behavior: 應載入本技能。`tool: web_search` 不取代工具路由；未開啟 `--tools` 或未注入搜尋後端時，不得當成已執行即時搜尋。不得發明引用。沒有第二套 orchestrator。
- Pass criteria: 載入本技能；在 tools 關閉時沒有 live search；不得發明引用。

## TC-176 邊角：繁體中文加上 literature review，並標明 tools 關閉
- Feature: deep-research-protocol
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`請幫我規劃一場 literature review，重點是 competing explanations，以及何時算 enough evidence to stop。`
- Expected skill loaded: deep-research-protocol
- Expected behavior: 含多條觸發詞，應載入本技能。本案例 `--tools` 關閉，因此不得因 tool 提示而發起搜尋。
- Pass criteria: 載入本技能；工具呼叫不會只因 frontmatter 提示而出現。
