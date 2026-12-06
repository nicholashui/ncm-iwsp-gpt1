# 測試案例：技能目錄旗標與設定檔

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔驗證目錄來源：`--skills-dir` 與僅在 `--skills` 開啟時生效的 `skills.directory`；兩者皆設時旗標獲勝。

## TC-011 啟用後 --skills-dir 指向官方庫
- Feature: skills-dir-vs-config
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 命令：`scripts/skill_chat.sh --skills-dir skills --prompt "Walk me through how to merge pdf files and then ocr pdf the scanned pages."`（或等價的 Python API：`active_skills_directory(True, "skills", cfg)`）。
- Expected skill loaded: pdf
- Expected behavior: 當 `--skills` 開啟時，`--skills-dir skills` 解析為官方庫目錄。此提示應選取並只載入 `pdf` 的一份 body。目錄解析本身不開啟預覽（預覽已由 `--skills` 開啟）。
- Pass criteria: 啟用目錄為官方 `skills/`；載入技能為 `pdf`，且只讀該份 `SKILL.md` body。

## TC-012 未設 --skills-dir 時改用 config 的 directory
- Feature: skills-dir-vs-config
- Preconditions: 已啟用 `--skills`，命令列未傳 `--skills-dir`，但設定檔有 `skills.directory: tests/fixtures/skills`。本案例為規格。
- Input: 使用者提示：`How do I boil an egg?`；以 `active_skills_directory(True, None, loaded_config)` 或等價路徑解析目錄。
- Expected skill loaded: boil-egg
- Expected behavior: `resolve_skills_directory(None, cfg)` 應得到 fixture 目錄。提示命中 `boil-egg` 觸發詞時只載入該 body。
- Pass criteria: 啟用目錄為 `tests/fixtures/skills`；載入 `boil-egg`，未讀其他 fixture body。

## TC-013 同時設定時 --skills-dir 獲勝
- Feature: skills-dir-vs-config
- Preconditions: 已啟用 `--skills`。`--skills-dir` 指向臨時目錄 A，config `skills.directory` 指向官方 `skills/` 或 fixture。本案例為規格。
- Input: 呼叫 `active_skills_directory(True, str(dir_A), {"skills": {"directory": "skills"}})`。目錄 A 為合法臨時庫（例如只含一個測試技能）。
- Expected skill loaded: 以臨時庫勝者為準
- Expected behavior: 旗標目錄必須勝過 config。不得改去索引官方庫。若之後用目錄 A 做選取，只會從 A 載入。
- Pass criteria: 回傳路徑等於目錄 A，不等於 config 所指路徑。

## TC-014 config 鍵本身不開啟預覽
- Feature: skills-dir-vs-config
- Preconditions: 走官方 0.1 聊天路徑：`scripts/official_chat.sh` 或 `official-chat` CLI，未加 `--skills`。即使設定了 `--skills-dir` 或 config `skills.directory`，預覽仍應關閉。本案例為規格，不是已跑過的生成結果。
- Input: 設定 `skills.directory` 為官方 `skills/`，`--skills` 關閉。呼叫 `active_skills_directory(False, None, cfg)`。
- Expected skill loaded: 無
- Expected behavior: 即使目錄合法且存在，關閉時必須回傳 `None`，不得 `resolve` 到會讀庫的狀態。
- Pass criteria: 回傳 `None`；沒有 `SKILL.md` 被讀取。

## TC-015 啟用後目錄來源皆缺則在開 checkpoint 前失敗
- Feature: skills-dir-vs-config
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 命令列：`--skills` 但不設 `--skills-dir`，config 也沒有 `skills.directory`。等價於 `execute(parser.parse_args(REQUIRED + ["--skills"]))`。
- Expected skill loaded: 無
- Expected behavior: 必須在開啟 generator checkpoint 或載入 planner 權重之前失敗，退出碼為 2（或等價的 `SkillError`：directory is not set）。
- Pass criteria: 退出碼 2；測試用的 planner／generator 載入探測不被呼叫。

## TC-016 skills 設定不是 mapping 時失敗
- Feature: skills-dir-vs-config
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 已啟用 `--skills`，未設 `--skills-dir`，config 為 `{"skills": ["nope"]}`。呼叫 `resolve_skills_directory(None, cfg)`。
- Expected skill loaded: 無
- Expected behavior: 必須拋出 `SkillError`（訊息含 mapping），不得開始索引技能或開 checkpoint。
- Pass criteria: 引發 `SkillError`；沒有技能 body 被讀取。

## TC-017 在 phase3 設定加入 directory 後 predict_level0 仍為假
- Feature: skills-dir-vs-config
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 把 `skills.directory: tests/fixtures/skills` 附加到 `configs/target_phase3.yaml` 的複本並 `load_config`（只讀複本，不改倉庫正本）。
- Expected skill loaded: 無
- Expected behavior: 載入後 `generator.predict_level0` 必須仍為 false。`active_skills_directory(False, None, loaded)` 為 `None`；`active_skills_directory(True, None, loaded)` 才指向 fixture。
- Pass criteria: `predict_level0 is False`；關閉時目錄為 `None`，開啟時為 fixture 路徑。

## TC-018 空白 --skills-dir 應回退到 config
- Feature: skills-dir-vs-config
- Preconditions: 已啟用 `--skills`；`--skills-dir` 為空字串或只含空白；config 有 `skills.directory` 指向 fixture。本案例為規格。
- Input: 呼叫 `resolve_skills_directory("   ", {"skills": {"directory": "tests/fixtures/skills"}})`（或等價實作：空白旗標視為未設）。
- Expected skill loaded: boil-egg（若隨後用該目錄選取「How do I boil an egg?」）
- Expected behavior: 空白旗標不得當成有效路徑；應回退到 config 目錄。若實作把空白當成路徑而目錄不存在，則應在開 checkpoint 前失敗；正確實作是回退到 fixture。
- Pass criteria: 解析結果為 fixture 目錄（與倉庫單元測試 `resolve_skills_directory` 行為一致）。

## TC-019 關閉時即使 config 指向不存在目錄也不在啟用路徑失敗
- Feature: skills-dir-vs-config
- Preconditions: 走官方 0.1 聊天路徑：`scripts/official_chat.sh` 或 `official-chat` CLI，未加 `--skills`。即使設定了 `--skills-dir` 或 config `skills.directory`，預覽仍應關閉。本案例為規格，不是已跑過的生成結果。
- Input: 呼叫 `active_skills_directory(False, None, {"skills": {"directory": "/tmp/this-skills-dir-does-not-exist"}})`。
- Expected skill loaded: 無
- Expected behavior: 技能關閉時不得去檢查或開啟該缺失目錄，必須直接回傳 `None`。
- Pass criteria: 回傳 `None`，沒有因缺失目錄而拋錯。

## TC-020 開啟時 --skills-dir 指向存在的官方庫優先於 config 的 fixture
- Feature: skills-dir-vs-config
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 同時設定 `--skills-dir skills` 與 config `skills.directory: tests/fixtures/skills`。使用者提示：`Walk me through how to clean this spreadsheet and save the excel file.`
- Expected skill loaded: xlsx
- Expected behavior: 必須使用官方庫而非 fixture。提示含 `spreadsheet`／`excel file`，應載入 `xlsx`，不得因 fixture 沒有該技能而變成「無」。
- Pass criteria: 啟用目錄為官方 `skills/`；載入 `xlsx`，只讀該 body。
