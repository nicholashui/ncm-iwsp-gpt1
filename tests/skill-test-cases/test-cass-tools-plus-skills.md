# 測試案例：工具與技能同時適用

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔驗證工具與技能並存：可見回覆維持 grounded 工具回覆；技能 `tool` 提示不取代路由；沒有第二套 orchestrator。

## TC-061 --skills 不自動開啟 --tools
- Feature: tools-plus-skills
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 解析只含 `--skills --skills-dir skills` 的命令列（另加 official-chat 必填參數），不傳 `--tools`。
- Expected skill loaded: 無
- Expected behavior: `args.tools` 必須仍為 false。`--skills` 使用既有 tool splice hook，但工具呼叫保持關閉，除非另外開啟 `--tools`（thinking 路徑既有的內建工具路由不在本案例範圍，見 TC-060）。
- Pass criteria: CLI 中 `tools is False`、`skills is True`。

## TC-062 工具與技能同時適用時可見回覆維持 grounded 工具回覆
- Feature: tools-plus-skills
- Preconditions: 已同時啟用 thinking（或 decode 工具路徑）與 `--skills`；技能庫為 fixture。本案例為規格。
- Input: 使用者提示：`What is 2 + 2?`。對照 `skills_enabled=False` 的同一提示。
- Expected skill loaded: small-sum
- Expected behavior: 可見回覆必須與不加技能時相同，並含 grounded 結果 `4`。技能可載入為 planner 上下文。
- Pass criteria: 兩次 visible 相同；含 `4`；載入 `small-sum`。

## TC-063 技能 body 不複製到可見句
- Feature: tools-plus-skills
- Preconditions: 已同時啟用 `--thinking` 與 `--skills`；技能庫為 `tests/fixtures/skills/`，不是官方套件。選取應在 thinking 路徑、concept 階段展開之後進行。本案例為規格。
- Input: 使用者提示：`What time is it?`（可用固定時鐘 2026-11-29 09:00 HKT）。
- Expected skill loaded: hk-clock
- Expected behavior: 應路由 `current_datetime` 並載入 `hk-clock`。可見回覆含時間（例如 `09:00`），不得含 `BODY_HK_CLOCK_SKILL`。
- Pass criteria: 工具為 `current_datetime`；技能為 `hk-clock`；visible 含時間、不含技能 body。

## TC-064 技能 tool 提示不取代工具路由
- Feature: tools-plus-skills
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時庫技能 `clock-hint` 的 trigger 為 `what time is it`，`tool: calculator`。使用者提示：`What time is it?`（固定時鐘 2026-11-29 09:00 HKT），thinking 與 skills 開啟。
- Expected skill loaded: clock-hint
- Expected behavior: 即使技能 frontmatter 把 tool 提示設成 `calculator`，路由仍應呼叫 `current_datetime`，不得改呼叫 `calculator`。可見回覆含 `09:00`，不含技能 body。技能提示不取代工具路由。
- Pass criteria: 呼叫清單為 `[current_datetime]`；`skill_tool` 可為 `calculator`，但不影響路由。

## TC-065 官方 deep-research-protocol 的 web_search 提示不強制搜尋
- Feature: tools-plus-skills
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 只開 `--skills`、不開 `--tools`（且不走會自行呼叫工具的 thinking 斷言時，使用 decode 掛鉤 `prepare_decode_turn(..., tools_enabled=False, skills_enabled=True)`）。使用者提示：`I need a literature review of competing explanations, with a rule for enough evidence to stop.`
- Expected skill loaded: deep-research-protocol
- Expected behavior: 應載入 `deep-research-protocol`（其 `tool: web_search` 僅為提示）。在 `tools_enabled=False` 時不得因為該提示就發起 `web_search`。沒有已註冊的 live search vendor。
- Pass criteria: 載入該技能；工具呼叫清單為空。

## TC-066 office 技能沒有 tool 欄位也不因載入而呼叫工具
- Feature: tools-plus-skills
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to merge pdf files and then ocr pdf the scanned pages.`；`prepare_decode_turn(..., tools_enabled=False, skills_enabled=True, skills_dir=官方庫)`。
- Expected skill loaded: pdf
- Expected behavior: `pdf` 沒有 `tool` 欄位。載入該技能不得產生工具呼叫，也不得聲稱已寫出 PDF。
- Pass criteria: 載入 `pdf` 且 `tool is None`；呼叫清單為空。

## TC-067 decode 掛鉤在 tools 與 skills 同時開啟時 selected_by 為 decode
- Feature: tools-plus-skills
- Preconditions: 已啟用 `--tools` 與 `--skills`；技能庫為 fixture。本案例為規格。
- Input: 等價於 `prepare_decode_turn("What is 2 + 2?", tools_enabled=True, skills_enabled=True, skills_dir=FIXTURE)`。
- Expected skill loaded: small-sum
- Expected behavior: 應載入 `small-sum`，`selected_by == "decode"`，並路由 `calculator`。可見回覆與不加技能時相同。
- Pass criteria: 上述三項全部成立。

## TC-068 搜尋與抓取預設停在 fixture，無 live vendor
- Feature: tools-plus-skills
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 查閱 `docs/skills.md` 與工具後端註冊：在未注入搜尋後端時，對需要 `web_search`／`fetch_url` 的提示（可搭配 `--tools --skills`）觀察路由。
- Expected skill loaded: 無（本案例先驗證後端契約；若提示同時命中 `deep-research-protocol` 則見 TC-065）
- Expected behavior: 文件載明：Search and fetch stay on fixtures unless a backend is injected. No live search vendor is registered。測試不得連外網，也不得把技能 tool 提示當成已執行的即時搜尋。
- Pass criteria: 未注入後端時沒有對外 live search；文件與實作一致。

## TC-069 planner extra 含工具結果但不把技能正文併入 composed_body
- Feature: tools-plus-skills
- Preconditions: 已啟用 tools 與 skills；技能庫為 fixture。本案例為規格。
- Input: 使用者提示：`What is 2 + 2?`；檢查 `planner_extra_from_tool(outcome, skill)`。
- Expected skill loaded: small-sum
- Expected behavior: `composed_body` 可含工具結果（例如 `4`），但不得含技能 body 標記。該標記只出現在 `skill_text`。
- Pass criteria: composed_body 含 `4`、不含技能 body；skill_text 含技能 body。

## TC-070 工具加技能仍不寫入 residual codes 或權重
- Feature: tools-plus-skills
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 在 fixture 上跑 `What is 2 + 2?` 的工具加技能組裝（單元測試層即可），並檢查技能模組源碼契約。
- Expected skill loaded: small-sum
- Expected behavior: 可見 grounded 回覆可存在，但技能文字不得寫入 residual VQ codes、凍結權重或 generator SFT／LoRA。`predict_level0` 仍為 false。
- Pass criteria: 無權重寫入；契約檢查通過。
