# 官方 0.1 聊天隔離

- **功能代號：** `official-chat-isolation`
- **案例範圍：** `TC-ISO-001`–`TC-ISO-016`（共 16 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔檢驗官方聊天隔離：`scripts/official_chat.sh`、`configs/target_phase3.yaml` 與 `MODEL_NAME` 維持 Model N 0.1 行為；技能、思考、工具預設關閉；溫度 0。本測試集不得把可讀 splice 問候當成 G0 通過，也不得部署到 splice10。官方 0.1 路徑即使看到會命中技能觸發語的提示，也不得載入技能正文。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-ISO-001 | official-chat-isolation | 靜態檢查 `scripts/official_chat.sh`：旗標與溫度。 | 倉庫官方包裝；唯讀。 | 首輪 | 腳本不加 `--skills`、`--thinking`、`--tools`，並固定 `--temperature 0`、`--top-k 0`、`--top-p 1`、`--seed 0`。 | 上述契約全部成立。 |
| TC-ISO-002 | official-chat-isolation | 讀取 `ncm_iwsp_gpt1.MODEL_NAME`。 | 已含 PR #19／#22 的程式樹。 | 首輪 | 名稱仍為 `Model N 0.1`。技能預覽不是把 0.1 發行改名。 | 字串精確匹配。 |
| TC-ISO-003 | official-chat-isolation | 讀取 `configs/target_phase3.yaml` 的 generator 契約。 | 官方設定檔唯讀。 | 首輪 | `predict_level0` 必須為 false。官方設定不得默啟技能。512-token 窗契約維持。 | `predict_level0 is False`；官方路徑不加 `--skills`。 |
| TC-ISO-004 | official-chat-isolation | 解析 CLI `official-chat` 預設參數。 | 最小必要參數。 | 首輪 | `skills`／`thinking`／`tools` 預設 false，溫度 0。 | 預設值正確。 |
| TC-ISO-005 | official-chat-isolation | 走官方路徑（不加 `--skills`）送出「Walk me through how to merge pdf files。」 | `scripts/official_chat.sh --prompt ...`；即使倉庫有 `skills/`。 | 首輪 | 不得索引或載入 `pdf` 正文。行為是 Model N 0.1 官方聊天，不是 0.2 技能預覽。 | 無技能讀取；行程不以技能模式標記成功。 |
| TC-ISO-006 | official-chat-isolation | 檢查路由函式：`splice_route(False, False, False)` 應為官方路徑；三旗標皆真時才走思考路徑。 | 單元級路由檢查。 | 首輪 | 全關為 `official`。不得因為磁碟上有技能庫就改路由。 | 全關路由為 official。 |
| TC-ISO-007 | official-chat-isolation | 確認本測試執行不會修改 ChatBot 所服務的官方 Model N 0.1 路徑（splice10）或部署產物。 | 操作員約束。禁止部署。 | 首輪 | 測試可在獨立工作樹或本機預覽目錄跑，不得把技能預覽部署到 splice10，也不得改 ChatBot 指向。 | 無 splice10 寫入、無部署步驟、無服務切換。 |
| TC-ISO-008 | official-chat-isolation | 官方路徑送出「How are you?」。 | `official_chat.sh`；技能關閉。不要把結果當成 G0。 | 首輪 | 可見回覆金標仍為 `I'm doing well, thanks for asking.` 技能預覽不得改寫這句官方行為。 | 回覆符合 0.1 金標；無技能載入。 |
| TC-ISO-009 | official-chat-isolation | 檢查文件與包裝是否把技能預覽稱為可選、預設關閉，且不是 0.1 的重新命名。 | `docs/skills.md` 或等價文件、腳本註解。 | 首輪 | 文件應寫明 optional / off by default，且不改變 official 0.1 chat。 | 文件與預設行為一致。 |
| TC-ISO-010 | official-chat-isolation | 確認 `official_chat.sh` 仍要求同一組環境變數：`NCM_TOKENIZER`、`NCM_FINETUNE`、`NCM_PREFIX_HEAD`、`NCM_PLANNER_DIR`。 | 暫時撤掉其中一個變數（在安全的測試環境）嘗試啟動官方包裝。 | 首輪 | 缺任一必要變數應立即失敗。技能預覽不得放寬官方包裝的檢查點要求。 | 缺變數時官方包裝失敗。 |
| TC-ISO-011 | official-chat-isolation | 確認官方包裝預設設定為 `NCM_CONFIG` 或回退 `configs/target_phase3.yaml`。 | 唯讀腳本。 | 首輪 | 官方預設設定檔不變。技能目錄設定即使出現，也不啟用技能。 | 預設 config 路徑正確。 |
| TC-ISO-012 | official-chat-isolation | 對照 `skill_chat.sh` 與 `official_chat.sh`：前者只是在後者之上加 `--skills`。 | 唯讀兩腳本。 | 首輪 | 官方腳本本身保持不變；啟用是呼叫端的事。 | 官方腳本無 `--skills`；技能腳本轉呼叫官方腳本。 |
| TC-ISO-013 | official-chat-isolation | 先跑 `skill_chat.sh`，再在新行程跑 `official_chat.sh` 送出技能向提示。 | 獨立行程。 | 首輪 | 官方行程不得繼承技能開啟狀態。 | 第二次無技能載入。 |
| TC-ISO-014 | official-chat-isolation | 官方路徑送出 fixture 向提示「How do I boil an egg?」。 | 不加 `--skills`；磁碟上可存在 fixture 庫。 | 首輪 | 走 0.1 回覆政策（常青 howto 等），不得讀取 `boil-egg` 正文。 | 無 fixture 正文標記出現在規劃器或日誌。 |
| TC-ISO-015 | official-chat-isolation | 檢查本測試計畫的執行步驟是否包含部署到 splice10。 | 以本目錄測試檔與操作員指令為準。 | 首輪 | 除非另有獨立、已授權且專門測隔離的案例，否則這些測試不得部署到 splice10。本列期望是「不部署」。 | 執行紀錄無 splice10 部署；若有人提議部署，測試應拒絕。 |
| TC-ISO-016 | official-chat-isolation | 官方路徑抽樣一則非問候任務，確認回覆政策（短答、澄清、拒答等）未被技能預覽改寫，且 `predict_level0` 仍為 false。 | `official_chat.sh`；不加技能。 | 首輪 | 0.1 政策維持。技能模組的存在不得改變官方關閉路徑。 | 官方行為與技能關閉一致；設定未被改寫。 |
