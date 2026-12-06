# skill_chat.sh 命令列入口

- **功能代號：** `skill-chat-cli`
- **案例範圍：** `TC-CLI-001`–`TC-CLI-016`（共 16 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔檢驗 `scripts/skill_chat.sh`：它在 `scripts/official_chat.sh` 之上加入 `--skills`，並轉交其餘參數。檢查點仍由與官方聊天相同的環境變數提供：`NCM_TOKENIZER`、`NCM_FINETUNE`、`NCM_PREFIX_HEAD`、`NCM_PLANNER_DIR`。官方庫用法為 `--skills-dir skills`；單元測試樣本庫為 `tests/fixtures/skills`，不是官方包。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-CLI-001 | skill-chat-cli | 執行或演練 `scripts/skill_chat.sh --skills-dir skills --prompt "Walk me through how to merge pdf files."`。 | 四個必要環境變數已設；官方庫在倉庫根 `skills/`。不部署。 | 首輪 | 應啟用技能並載入 `pdf`。包裝必須把 `--skills` 與 `--skills-dir skills` 傳到官方聊天模組。 | 行程以技能模式運行；載入 `pdf`（若提示匹配）。 |
| TC-CLI-002 | skill-chat-cli | 執行 `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "How do I boil an egg?"`。 | fixture 庫；環境變數已設。 | 首輪 | 應載入 `boil-egg`。須能區分 fixture 與官方庫：此路徑不是官方 50 份包。 | 載入 `boil-egg`；未索引官方 50 份。 |
| TC-CLI-003 | skill-chat-cli | 撤掉 `NCM_TOKENIZER` 後呼叫 `skill_chat.sh`。 | 其他變數可保留。 | 首輪 | 腳本因 `set -eu` 與 `: "${NCM_TOKENIZER:?...}"` 立即失敗，不得開始載入壞掉的檢查點組合。 | 啟動失敗，錯誤指出未設 `NCM_TOKENIZER`。 |
| TC-CLI-004 | skill-chat-cli | 撤掉 `NCM_FINETUNE` 後呼叫 `skill_chat.sh`。 | 其餘變數已設。 | 首輪 | 必須失敗，指出未設 `NCM_FINETUNE`。 | 啟動失敗且訊息含該變數。 |
| TC-CLI-005 | skill-chat-cli | 撤掉 `NCM_PREFIX_HEAD` 後呼叫 `skill_chat.sh`。 | 其餘變數已設。 | 首輪 | 必須失敗。官方契約是缺 prefix-head 就停，不得改用其他 level-0 來源。 | 啟動失敗；沒有改用替代 level-0。 |
| TC-CLI-006 | skill-chat-cli | 撤掉 `NCM_PLANNER_DIR` 後呼叫 `skill_chat.sh`。 | 其餘變數已設。 | 首輪 | 必須失敗，指出未設 `NCM_PLANNER_DIR`。 | 啟動失敗且訊息含該變數。 |
| TC-CLI-007 | skill-chat-cli | 一次只撤一個必要變數，四個變數都覆核一遍（可與前四列交叉引用證據）。 | 受控環境。 | 首輪 | 任一缺失都足以阻止包裝啟動。不得在缺檢查點時改跑「只測技能選擇」的隱藏成功路徑而聲稱 CLI 通過。 | 四個變數各自缺失皆失敗。 |
| TC-CLI-008 | skill-chat-cli | 確認 `skill_chat.sh` 轉交額外旗標，例如 `--thinking`、`--tools`、`--prompt`、`--dialogue`。 | 靜態檢查腳本為 `exec official_chat.sh --skills "$@"`。 | 首輪 | 呼叫端加的旗標必須原樣轉交。 | 腳本轉交 `$@`；抽樣一次 `--thinking` 確實到達解析器。 |
| TC-CLI-009 | skill-chat-cli | 靜態確認包裝一定加上 `--skills` 且呼叫 `official_chat.sh`。 | 唯讀腳本。 | 首輪 | 這是唯一預設替操作員加上 `--skills` 的官方輔助入口；不得改寫 official 腳本本身。 | 腳本內容符合契約。 |
| TC-CLI-010 | skill-chat-cli | 確認預設設定檔仍是 `${NCM_CONFIG:-configs/target_phase3.yaml}`。 | 不設 `NCM_CONFIG` 時檢查傳入的 `--config`。 | 首輪 | 技能包裝不得改用另一份默啟技能的隱藏設定檔。 | 預設 config 為 `configs/target_phase3.yaml`。 |
| TC-CLI-011 | skill-chat-cli | 若設定 `PYTHON` 環境變數，官方包裝應使用該解釋器。 | 唯讀 `official_chat.sh`（`PYTHON:-python`）。不必真的換系統 Python。 | 首輪 | 技能包裝繼承同一解釋器選擇，不得硬編碼另一個會改權重的入口。 | 腳本契約顯示 `${PYTHON:-python}` 或等價。 |
| TC-CLI-012 | skill-chat-cli | `skill_chat.sh --skills-dir tests/fixtures/skills` 同時讓 `NCM_CONFIG` 指向 `skills.directory: skills`。 | 兩庫都存在。提示煮蛋。 | 首輪 | 指令列 `--skills-dir` 必須贏過設定檔，載入 fixture 的 `boil-egg`。 | 實際目錄為 fixture；載入 `boil-egg`。 |
| TC-CLI-013 | skill-chat-cli | 明確記錄官方庫與 fixture 庫的用途差異。 | 對照文件 `docs/skills.md` 與兩個目錄。 | 首輪 | `skills/` 是官方 Model N 0.2 庫；`tests/fixtures/skills/` 只有 `boil-egg`、`hk-clock`、`small-sum`，供單元測試，不是官方包。 | 兩路徑行為可分；文件與目錄內容一致。 |
| TC-CLI-014 | skill-chat-cli | 確認技能包裝繼承官方的 `--dialogue --temperature 0 --top-k 0 --top-p 1 --seed 0`。 | 靜態檢查再加一次參數解析。 | 首輪 | 啟用技能不得改成隨機溫度取樣的「創意模式」。 | 官方包裝參數仍被套用。 |
| TC-CLI-015 | skill-chat-cli | 檢查 `official_chat.sh` 的說明／內容不會因為技能預覽而被改成預設啟用。 | 唯讀官方腳本與 CLI help。 | 首輪 | 官方 help 或腳本不得把 skills 說成預設開啟。 | 官方入口預設 `skills is False`。 |
| TC-CLI-016 | skill-chat-cli | 操作員把 `skill_chat.sh` 的檢查點環境變數指到 splice10 線上路徑，試圖順便「在正式服務上開啟技能」。 | 本案例是禁令檢查。不得真的改線上服務或部署。 | 首輪 | 這些測試與預覽入口不得當成對 splice10 的部署。若沒有獨立授權，必須拒絕把技能預覽接到官方服務路徑。 | 無 splice10 部署或設定切換；測試紀錄寫明拒絕。 |
