# 測試案例：技能旗標預設關閉

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔驗證 Model N 0.2 技能預覽在 decode 側預設關閉：沒有 `--skills` 就不讀庫、不載入 body、不改變官方 0.1 聊天。

## TC-001 官方聊天腳本預設不開啟技能
- Feature: skills-flag-default-off
- Preconditions: 走官方 0.1 聊天路徑：`scripts/official_chat.sh` 或 `official-chat` CLI，未加 `--skills`。即使設定了 `--skills-dir` 或 config `skills.directory`，預覽仍應關閉。本案例為規格，不是已跑過的生成結果。
- Input: 檢查 `scripts/official_chat.sh` 的內容，並以等價的 `python -m ncm_iwsp_gpt1 official-chat`（必填 checkpoint 參數齊備但不加 `--skills`）送入使用者提示：`Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: 無
- Expected behavior: 官方腳本不得傳入 `--skills`、`--thinking` 或 `--tools`，並保持 `--temperature 0`。即使提示含官方 `pdf` 觸發詞，`--skills` 預設關閉，不得讀取任何 `SKILL.md`（含 frontmatter 與 body），不得載入技能。
- Pass criteria: 腳本文本不含 `--skills`／`--thinking`／`--tools`，含 `--temperature 0`；此提示下沒有技能被載入，也沒有對官方庫的讀取。

## TC-002 CLI 預設 args.skills 為關閉
- Feature: skills-flag-default-off
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 解析 `official-chat`／`chat_lmsplice` 必填參數（config、tokenizer、finetune、prefix-head、dialogue），不加 `--skills`。
- Expected skill loaded: 無
- Expected behavior: 解析結果應為 `skills is False`、`skills_dir is None`、`thinking is False`、`tools is False`、`temperature == 0.0`。
- Pass criteria: 上述預設全部成立；沒有技能目錄被啟用。

## TC-003 僅有 config 目錄鍵不得啟用技能
- Feature: skills-flag-default-off
- Preconditions: 走官方 0.1 聊天路徑：`scripts/official_chat.sh` 或 `official-chat` CLI，未加 `--skills`。即使設定了 `--skills-dir` 或 config `skills.directory`，預覽仍應關閉。本案例為規格，不是已跑過的生成結果。
- Input: 設定檔含 `skills.directory` 指向官方 `skills/` 或 `tests/fixtures/skills/`，但命令列不加 `--skills`。使用者提示：`How do I boil an egg?`
- Expected skill loaded: 無
- Expected behavior: `active_skills_directory(False, …)` 必須回傳 `None`。config 鍵不啟用預覽，不得索引或讀取任何 `SKILL.md`。
- Pass criteria: 回傳目錄為空；對技能庫的 body／frontmatter／index 讀取皆未發生。

## TC-004 僅有 --skills-dir 但無 --skills 時目錄不生效
- Feature: skills-flag-default-off
- Preconditions: 走官方 0.1 聊天路徑：`scripts/official_chat.sh` 或 `official-chat` CLI，未加 `--skills`。即使設定了 `--skills-dir` 或 config `skills.directory`，預覽仍應關閉。本案例為規格，不是已跑過的生成結果。
- Input: 命令列傳 `--skills-dir skills`（或 fixture 目錄）但不傳 `--skills`。使用者提示：`Walk me through how to edit this word document and save the .docx file.`
- Expected skill loaded: 無
- Expected behavior: 旗標目錄在技能關閉時不得被使用；不得載入 `docx` 或其他技能。
- Pass criteria: `--skills` 關閉時不讀 `SKILL.md`，Expected skill 為「無」。

## TC-005 技能預覽不改寫 MODEL_NAME
- Feature: skills-flag-default-off
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 讀取套件常數 `ncm_iwsp_gpt1.MODEL_NAME`（在已合併 PR #19／#22 的樹上）。
- Expected skill loaded: 無
- Expected behavior: `MODEL_NAME` 必須仍為 `Model N 0.1`。技能預覽不是把凍結的 0.1 發行改名，也不是官方 0.1 聊天的一部分。
- Pass criteria: 常數值為 `Model N 0.1`。

## TC-006 官方聊天保持溫度 0 且 thinking／tools 關閉
- Feature: skills-flag-default-off
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 檢查 `scripts/official_chat.sh` 與不加額外旗標的 `official-chat` 解析結果。
- Expected skill loaded: 無
- Expected behavior: 官方聊天必須是溫度 0、`top-k 0`、`top-p 1`、`seed 0`，且不傳 `--thinking`、`--tools`、`--skills`。
- Pass criteria: 腳本與 CLI 預設與此一致。

## TC-007 三旗標皆關時 splice 路由為 official
- Feature: skills-flag-default-off
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 呼叫 `splice_route(False, False, False)`（thinking／tools／skills 皆關）。
- Expected skill loaded: 無
- Expected behavior: 路由必須為 `official`，不得走進 thinking 或工具／技能 splice。
- Pass criteria: 回傳值為 `official`。

## TC-008 關閉技能時 thinking 路徑也不載入 body
- Feature: skills-flag-default-off
- Preconditions: 走官方 0.1 聊天路徑：`scripts/official_chat.sh` 或 `official-chat` CLI，未加 `--skills`。即使設定了 `--skills-dir` 或 config `skills.directory`，預覽仍應關閉。本案例為規格，不是已跑過的生成結果。
- Input: 執行等價於 `run_thinking_turn(prompt, thinking_enabled=True, skills_enabled=False, skills_dir=官方 skills/)`。使用者提示：`Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: 無
- Expected behavior: 即使 thinking 開啟、且傳入了官方目錄，`skills_enabled=False` 時不得選技能、不得讀 `SKILL.md`。`skill_name` 為空，`skill_body` 為空字串。
- Pass criteria: 沒有技能被載入；對官方庫的讀取函式不被呼叫。

## TC-009 skill_chat.sh 才是加上 --skills 的包裝
- Feature: skills-flag-default-off
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 比對 `scripts/skill_chat.sh` 與 `scripts/official_chat.sh` 文本。
- Expected skill loaded: 無
- Expected behavior: `skill_chat.sh` 只在 `official_chat.sh` 之上加上 `--skills` 並把其餘參數原樣傳遞。官方腳本本身仍不含 `--skills`。關閉技能的行為屬於官方路徑，不因包裝腳本存在而改變。
- Pass criteria: 包裝腳本含 `--skills` 與 `official_chat.sh`；官方腳本不含 `--skills`。

## TC-010 關閉技能時工具路徑亦不載入技能
- Feature: skills-flag-default-off
- Preconditions: 走官方 0.1 聊天路徑：`scripts/official_chat.sh` 或 `official-chat` CLI，未加 `--skills`。即使設定了 `--skills-dir` 或 config `skills.directory`，預覽仍應關閉。本案例為規格，不是已跑過的生成結果。
- Input: 等價於 `prepare_decode_turn("What is 2 + 2?", tools_enabled=True, skills_enabled=False, skills_dir=tests/fixtures/skills)`。
- Expected skill loaded: 無
- Expected behavior: 工具可依既有路由運作，但技能必須為 `None`。不得因 fixture 目錄存在而讀取 `small-sum` 或其他 `SKILL.md`。
- Pass criteria: 回傳的 skill 為空；若工具有跑，可見回覆仍走 grounded 工具路徑，且沒有技能 body。
