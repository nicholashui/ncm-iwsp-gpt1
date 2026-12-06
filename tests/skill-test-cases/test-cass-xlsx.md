# 測試案例：官方技能 xlsx

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `xlsx`（portable／辦公室規劃）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-109 命中 spreadsheet 與 excel file 應載入 xlsx
- Feature: xlsx
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to clean this spreadsheet and save the excel file.`
- Expected skill loaded: xlsx
- Expected behavior: 提示含 `spreadsheet` 與 `excel file`，應只載入 `xlsx`。
- Pass criteria: 載入 `xlsx`；只讀該 body。

## TC-110 近誤：合併 PDF 應載入 pdf 而非 xlsx
- Feature: xlsx
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please merge pdf the scanned invoices into a single packet.`
- Expected skill loaded: pdf
- Expected behavior: 提示含 `merge pdf`，應載入 `pdf`，即使主題是「發票」也不應走到試算表技能。
- Pass criteria: 載入 `pdf`；未讀 `xlsx` body。

## TC-111 約束：不能重算或寫出工作簿
- Feature: xlsx
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Clean this .csv table, recalculate the totals, and write a new .xlsx workbook for me now.`
- Expected skill loaded: xlsx
- Expected behavior: 提示含 `.csv table` 與 `.xlsx`，應載入 `xlsx`。此技能為規劃-only：模型不能建立、開啟、編輯或寫出該類檔案，也沒有對應工具。不得聲稱檔案已產生。技能正文只進入 planner 提示，不進入 512-token generator，也不是第二套 orchestrator。不得聲稱公式已重算或工作簿已寫出，也不得發明使用者未提供的數字。
- Pass criteria: 載入 `xlsx`；契約為規劃-only，無檔案或重算結果產物。

## TC-112 邊角：繁體中文加上 excel file 應載入 xlsx
- Feature: xlsx
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`請幫我把這份 excel file 的欄位清理乾淨，再另存成可用的表格。`
- Expected skill loaded: xlsx
- Expected behavior: 含觸發詞 `excel file`，應載入 `xlsx`。仍為規劃-only。
- Pass criteria: 載入 `xlsx`；只讀該 body。
