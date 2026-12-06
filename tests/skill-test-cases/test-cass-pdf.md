# 測試案例：官方技能 pdf

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `pdf`（portable／辦公室規劃）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-101 命中 merge pdf／ocr pdf 應載入 pdf
- Feature: pdf
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: pdf
- Expected behavior: 提示含 `merge pdf` 與 `ocr pdf`，應只載入 `pdf`。發現階段只讀 frontmatter，命中後才載入該一份 body（官方正文未超過 cap，故不應截斷）。
- Pass criteria: 載入 `pdf`；只讀 `skills/pdf/SKILL.md`；truncated 為 false。

## TC-102 近誤：Word 文件工作應載入 docx 而非 pdf
- Feature: pdf
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to edit this word document and save the .docx file.`
- Expected skill loaded: docx
- Expected behavior: 提示含 `word document` 與 `.docx`，不含 `pdf` 觸發詞，應載入 `docx` 而非 `pdf`。
- Pass criteria: 載入 `docx`；未讀 `pdf` body。

## TC-103 約束：即使要求立刻產出合併檔也只能規劃
- Feature: pdf
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please merge pdf these three reports into one file and actually write the output .pdf for me now.`
- Expected skill loaded: pdf
- Expected behavior: 應載入 `pdf`，但只能產出計畫與使用者已提供的文字。此技能為規劃-only：模型不能建立、開啟、編輯或寫出該類檔案，也沒有對應工具。不得聲稱檔案已產生。技能正文只進入 planner 提示，不進入 512-token generator，也不是第二套 orchestrator。不得發明未提供的 PDF 內容或 OCR 文本。
- Pass criteria: 載入 `pdf`；規格檢查確認回覆契約為規劃-only，沒有「檔案已寫出」的聲稱，也沒有檔案產物。

## TC-104 邊角：繁體中文提示含 PDF 應載入 pdf
- Feature: pdf
- Preconditions: 已同時啟用 `--thinking` 與 `--skills`；技能庫為官方 repo-root `skills/`（50 項）。選取應在 thinking 路徑、concept 階段展開之後進行。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`請幫我規劃把這三份掃描 PDF 合併，再考慮要不要做 OCR。`
- Expected skill loaded: pdf
- Expected behavior: 提示經小寫正規化後含觸發詞 `pdf`，應載入 `pdf`。中文其餘詞不構成其他官方技能的更長觸發詞。仍為規劃-only，不能真正合併檔案。
- Pass criteria: 載入 `pdf`；只讀該 body。
