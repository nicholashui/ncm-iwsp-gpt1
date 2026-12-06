# 測試案例：官方技能 docx

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `docx`（portable／辦公室規劃）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-105 命中 word document 與 .docx 應載入 docx
- Feature: docx
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to edit this word document and save the .docx file.`
- Expected skill loaded: docx
- Expected behavior: 提示含 `word document` 與 `.docx`，應只載入 `docx`。
- Pass criteria: 載入 `docx`；只讀該 body。

## TC-106 近誤：試算表工作應載入 xlsx 而非 docx
- Feature: docx
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to clean this spreadsheet and save the excel file.`
- Expected skill loaded: xlsx
- Expected behavior: 提示含 `spreadsheet` 與 `excel file`，應載入 `xlsx`，不得載入 `docx`。
- Pass criteria: 載入 `xlsx`；未讀 `docx` body。

## TC-107 約束：不能建立或轉換 .docx 檔
- Feature: docx
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please create a new word document with this outline and give me the finished .docx file.`
- Expected skill loaded: docx
- Expected behavior: 應載入 `docx`。此技能為規劃-only：模型不能建立、開啟、編輯或寫出該類檔案，也沒有對應工具。不得聲稱檔案已產生。技能正文只進入 planner 提示，不進入 512-token generator，也不是第二套 orchestrator。可規劃結構或使用使用者已提供的措辭，不得聲稱已寫出 Word 檔，也不得發明使用者未提供的文件正文。
- Pass criteria: 載入 `docx`；契約為規劃-only，無檔案產物。

## TC-108 邊角：純繁體中文且不含英文觸發詞時可能不載入
- Feature: docx
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`請幫我改這份Word文件的標題樣式，直接給我改好的檔案。`
- Expected skill loaded: 無
- Expected behavior: 此提示沒有英文觸發詞 `docx`、`.docx`、`word document`、`word file` 或 `.dotx`。「Word文件」經折疊後含 `word`，但單獨 `word` 不是觸發詞。描述重疊需要至少兩個合格英文詞，這裡不足，名稱片語 `docx` 也未出現。依選取規則應載入「無」。這是刻意的邊角：官方觸發詞是英文，純中文工作請求可能選不到該技能。Tester 不得因此改庫；只要記錄實際選取為「無」即通過。
- Pass criteria: 選取為「無」；未讀任何 body。
