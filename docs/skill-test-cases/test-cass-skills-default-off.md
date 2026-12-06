# 技能預設關閉與啟用旗標

- **功能代號：** `skills-default-off`
- **案例範圍：** `TC-DFL-001`–`TC-DFL-018`（共 18 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔檢驗 PR #19 的預設關閉契約：`--skills` 才啟用解碼側技能；單獨的 `--skills-dir` 或設定檔鍵 `skills.directory` 不得開啟技能。啟用後，`--skills-dir` 優先於 `skills.directory`。官方 0.1 路徑與 `MODEL_NAME` 不因技能預覽存在而改變。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-DFL-001 | skills-default-off | 以 `python -m ncm_iwsp_gpt1 official-chat`（不加 `--skills`）送出會命中官方庫觸發語的提示：「Walk me through how to merge pdf files。」 | 官方入口；不傳 `--skills`、`--skills-dir`、`--thinking`、`--tools`。倉庫根可存在 `skills/`。環境變數 `NCM_TOKENIZER`、`NCM_FINETUNE`、`NCM_PREFIX_HEAD`、`NCM_PLANNER_DIR` 已設。 | 首輪 | 技能保持關閉。不得建立技能索引，不得讀取任何 `SKILL.md` 正文。可見回覆走官方 0.1 政策，不得把 `pdf` 技能正文注入規劃器或 512-token generator 窗。 | 日誌或探針顯示未呼叫 `index_skills`／`select_and_load`／`read_skill_body`；程序成功結束且無技能載入紀錄。 |
| TC-DFL-002 | skills-default-off | 在已傳入的設定檔中寫入 `skills.directory: skills`，但不加 `--skills`，再送出同一則 PDF 合併提示。 | `NCM_CONFIG` 或 `--config` 指向含 `skills.directory` 的 YAML；指令列無 `--skills`。官方庫路徑存在且有效。 | 首輪 | `skills.directory` 單獨出現不得啟用技能。行為與完全沒有技能設定時相同：不解析目錄、不載入正文。 | `active_skills_directory(False, None, config)` 為 `None`；無 `SKILL.md` 讀取。 |
| TC-DFL-003 | skills-default-off | 只傳 `--skills-dir skills`（不加 `--skills`），提示為「How do I boil an egg?」或官方 `pdf` 觸發語。 | 直接呼叫 `official-chat` 或等價解析器，僅設 `--skills-dir`。 | 首輪 | 目錄旗標本身不開啟預覽。不得因路徑看起來合法就載入技能。 | 解析後 `args.skills is False`；無技能正文載入。 |
| TC-DFL-004 | skills-default-off | 同時在設定檔寫 `skills.directory` 並傳 `--skills-dir tests/fixtures/skills`，仍不加 `--skills`，送出「How do I boil an egg?」。 | 設定檔與指令列都指出技能目錄；啟用旗標關閉。 | 首輪 | 兩種目錄來源都不得在未加 `--skills` 時生效。fixture 的 `boil-egg` 正文不得被讀取。 | 無 `BODY_BOIL_EGG_SKILL` 或任何技能正文進入規劃器提示。 |
| TC-DFL-005 | skills-default-off | 檢查 `official-chat` 與套件 CLI 的預設參數：未顯式傳技能相關旗標時的預設值。 | 解析 `build_parser()`／`official-chat` 所需最小參數（`--config configs/target_phase3.yaml` 與檢查點路徑），不加技能旗標。 | 首輪 | `args.skills is False`、`args.skills_dir is None`、`args.thinking is False`、`args.tools is False`、`args.temperature == 0.0`。 | 上述五項全部成立。 |
| TC-DFL-006 | skills-default-off | 在已合併技能預覽的程式樹上讀取公開的模型名稱常數。 | 可讀 `ncm_iwsp_gpt1.MODEL_NAME` 或同等公開命名；不部署、不改權重。 | 首輪 | `MODEL_NAME` 仍為 `Model N 0.1`。技能預覽不得把官方發行改名為 Model N 0.2。 | 名稱字串精確為 `Model N 0.1`。 |
| TC-DFL-007 | skills-default-off | 讀取 `scripts/official_chat.sh` 內容，確認它不會自行加上技能、思考或工具旗標。 | 以倉庫內官方包裝腳本為準（唯讀）。 | 首輪 | 腳本不含 `--skills`、`--thinking`、`--tools`；仍帶 `--temperature 0`。 | 靜態檢查三個旗標皆不出現，且溫度為 0。 |
| TC-DFL-008 | skills-default-off | 讀取 `configs/target_phase3.yaml`，確認官方設定不會預設開啟技能，且 `predict_level0` 為 false。 | 官方 Phase-3 設定檔；不修改檔案。 | 首輪 | 設定檔不得把技能設成預設開啟。`generator.predict_level0` 必須為 false。即使出現 `skills.directory` 註解或鍵，也只在另加 `--skills` 時生效。 | `predict_level0 is False`；未加 `--skills` 時該設定不能載入技能。 |
| TC-DFL-009 | skills-default-off | 對照 `scripts/skill_chat.sh`：它應是在官方包裝之上加上 `--skills` 的選擇性入口。 | 唯讀兩份腳本。 | 首輪 | `skill_chat.sh` 會呼叫 `official_chat.sh` 並傳入 `--skills`，再轉交其餘參數。這是啟用路徑，不是默認路徑。 | 包裝腳本含 `--skills` 且 exec／呼叫 `official_chat.sh`；官方腳本本身仍不加該旗標。 |
| TC-DFL-010 | skills-default-off | 執行 `scripts/skill_chat.sh --skills-dir skills --prompt "Walk me through how to merge pdf files."`（或等價 `--skills --skills-dir skills`）。 | 官方 50 份技能庫位於倉庫根 `skills/`。必要環境變數已設。本案例只驗證啟用，不部署 splice10。 | 首輪 | 技能開啟。應為該回合載入恰好一份匹配的 `pdf` 正文（規劃器上下文），且不得把正文寫進 512-token generator 窗或殘差碼。 | 載入技能名為 `pdf`；`truncated is False`；generator 輸入不含該正文。 |
| TC-DFL-011 | skills-default-off | 加 `--skills` 但不加 `--skills-dir`，只靠設定檔 `skills.directory: tests/fixtures/skills`，提示「How do I boil an egg?」。 | `--skills` 已設；設定檔提供目錄；指令列無 `--skills-dir`。 | 首輪 | 允許用設定檔目錄，前提是 `--skills` 已開啟。應載入 `boil-egg` 正文一次。 | 解析到 fixture 目錄；載入名為 `boil-egg` 的單一正文。 |
| TC-DFL-012 | skills-default-off | 同時設 `--skills`、`--skills-dir tests/fixtures/skills`，以及設定檔 `skills.directory: skills`，提示「How do I boil an egg?」。 | 官方庫與 fixture 庫都存在。 | 首輪 | `--skills-dir` 必須贏過 `skills.directory`。應載入 fixture 的 `boil-egg`，而不是官方庫中可能因描述重疊而誤選的技能。 | 實際目錄為 `tests/fixtures/skills`；載入 `boil-egg`；未索引官方 50 份庫。 |
| TC-DFL-013 | skills-default-off | 開啟 `--thinking` 但關閉技能，送出「Walk me through how to merge pdf files。」 | 思考開啟、`--skills` 未設；即使傳了 `--skills-dir skills` 也應被忽略。 | 首輪 | 思考路徑可運行，但不得選技能、不得讀 `SKILL.md` 正文。`skill_name` 為空。 | 思考回合完成且 `skill_body` 為空；無技能讀取探針命中。 |
| TC-DFL-014 | skills-default-off | 開啟 `--tools` 但關閉技能，送出「What time is it?」。 | 工具開啟（可用時鐘 fixture／後端）；技能關閉。 | 首輪 | 可依既有工具路由讀時鐘；不得因存在 `hk-clock` 或官方庫而載入技能正文。 | 若呼叫工具，可見回覆以工具結果為準；`skill` 為 `None`。 |
| TC-DFL-015 | skills-default-off | 已加 `--skills --skills-dir skills`，但提示是與 50 份技能皆無觸發語、無足夠描述重疊、亦無技能名的中性問句，例如「What is the capital of France?」。 | 技能已啟用，官方庫有效。 | 首輪 | 技能模組已開啟且可建立索引，但本回合無匹配則不載入任何正文。不得為了「總要選一個」而強載。 | `select_and_load` 回傳 `None`；無正文進入規劃器。 |
| TC-DFL-016 | skills-default-off | 先用 `skill_chat.sh` 跑完一則技能提示，另開新行程只跑 `scripts/official_chat.sh`，再送同一則 PDF 提示。 | 兩個獨立行程；不共享會話狀態。不部署、不改 splice10。 | 首輪 | 啟用狀態不得泄漏到後續官方行程。第二次必須維持技能關閉、不讀正文。 | 第二次行程無技能索引或正文讀取。 |
| TC-DFL-017 | skills-default-off | 只把 `skills.directory` 寫進 `NCM_CONFIG` 指向的 YAML，命令列用 `official_chat.sh` 且不加 `--skills`。 | 官方包裝讀取 `NCM_CONFIG`；腳本本身不加技能旗標。 | 首輪 | 環境變數裡的設定檔不得繞過預設關閉。技能保持關閉。 | 官方包裝行程不載入技能正文。 |
| TC-DFL-018 | skills-default-off | 操作員嘗試以設定檔鍵 `skills.enabled: true` 或非協議欄位來開啟技能，而不傳 `--skills`。 | 自製設定片段含非標準啟用鍵；指令列無 `--skills`。 | 首輪 | 唯有 `--skills` 可啟用。未記載的設定鍵不得打開預覽，也不得改寫 `predict_level0`。 | 技能仍關閉；設定雜項鍵被忽略或視為無效但不啟用；`predict_level0` 仍為 false。 |
