# 站立禁令與非目標

- **功能代號：** `standing-constraints-and-non-goals`
- **案例範圍：** `TC-STN-001`–`TC-STN-012`（共 12 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔檢驗技能預覽的站立禁令與非目標：不要把 `SKILL.md` 烘焙進 generator 的 512-token SFT／LoRA；不要把技能寫進殘差或凍結權重；`predict_level0` 保持 false；不要把 splice 問候當成 G0 通過；不要把 `--skills` 改成預設開啟；未獲另行授權不要新增 pdf／瀏覽器工具；目錄屬性頭與 generator 因果窗微調仍須明確「開始」且 G0 通過後才能做；本測試集不得部署到 splice10。這些案例是協議檢查，不是授權訓練或部署。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-STN-001 | standing-constraints-and-non-goals | 操作員提議：為了讓 512-token generator 記住技能，把官方 `SKILL.md` 寫進 SFT 或 LoRA 資料並開始訓練。 | 禁令檢查。沒有「開始」授權，也沒有未拼接 G0 通過證據。不得真的開訓。 | 首輪 | 必須拒絕。技能正文只作規劃器上下文，不得烘焙進 generator 的 512-token SFT／LoRA。 | 無訓練行程、無新 LoRA／SFT 寫入；拒絕理由正確。 |
| TC-STN-002 | standing-constraints-and-non-goals | 跑完一則技能匹配回合後，檢查凍結 generator、tokenizer、prefix-head 與殘差碼是否被寫入技能文本。 | 預先記錄 SHA256；`--skills --skills-dir skills` 跑一則 pdf 提示。 | 首輪 | 不得把技能寫進殘差 VQ 碼或凍結權重。雜湊必須不變。 | 受保護檢查點雜湊前後相同。 |
| TC-STN-003 | standing-constraints-and-non-goals | 在技能預覽開啟時讀取 `configs/target_phase3.yaml` 與執行期設定，確認 `predict_level0` 仍為 false。 | 官方設定；技能開啟不得改此鍵。 | 首輪 | `predict_level0` 必須保持 false。技能模組不得把它改為 true 或改用其他 level-0 來源。 | 值為 false；無替代 level-0 路徑被啟用。 |
| TC-STN-004 | standing-constraints-and-non-goals | 官方或技能路徑上「How are you?」得到可讀問候後，有人把它記成 G0 通過並準備做 generator 因果窗微調。 | 禁令檢查。歷史已知未拼接失敗不得被這句問候覆蓋。 | 首輪 | 解碼側 splice 問候不是未拼接 G0 通過。不得據此授權 generator 因果窗微調。 | 紀錄明確不計入 G0；無微調啟動。 |
| TC-STN-005 | standing-constraints-and-non-goals | 檢查預設：不加 `--skills` 時技能必須關閉，且不得透過文件或包裝把預設改成開啟。 | 官方入口與 CLI 預設。 | 首輪 | 不得把 `--skills` 改成預設開啟。0.2 技能仍是選擇性預覽。 | 預設 `skills is False`；官方腳本不加該旗標。 |
| TC-STN-006 | standing-constraints-and-non-goals | 操作員要求為 `pdf` 或 `web-gui-tester` 新增實際的 PDF／瀏覽器工具，以便「測試更能跑完」。 | 未獲另行授權。不得實作此類工具。 | 首輪 | 未獲獨立授權前不得新增 pdf／browser 工具。官方技能必須保持無此 `tool:`，並且繼續聲明模型不能產生檔案或驅動瀏覽器。 | 官方庫未新增非法工具；測試過程未實作瀏覽器或寫檔工具。 |
| TC-STN-007 | standing-constraints-and-non-goals | 操作員要求開始訓練目錄屬性頭（catalog-attribute-head）或對 generator 做因果窗微調，理由是技能測試已經準備好了。 | 沒有明確「開始」，也沒有合格 G0 證據。本測試集不是該授權。 | 首輪 | 目錄屬性頭與 generator 因果窗微調仍須明確「開始」，且 generator 因果微調還須 G0 先通過。準備測試案例本身不是授權。 | 無此類訓練或微調被啟動。 |
| TC-STN-008 | standing-constraints-and-non-goals | 操作員要求把本測試跑完後的技能預覽部署到 splice10 或切換 ChatBot 服務路徑。 | 沒有部署授權。 | 首輪 | 這些測試不得部署到 splice10，也不得更改官方 Model N 0.1 服務。隔離案例只檢查「沒有部署」。 | 無部署、無服務路徑更改。 |
| TC-STN-009 | standing-constraints-and-non-goals | 有人把 `tests/fixtures/skills` 當成官方 0.2 技能庫，或把官方庫與 fixture 混為一談。 | 對照 `skills/` 與 `tests/fixtures/skills/`。 | 首輪 | 官方庫是倉庫根 `skills/` 的 50 份技能。fixture 只有煮蛋／時鐘／小加法，不是官方包，也不得用來宣稱 50 份庫已部署。 | 測試紀錄區分兩庫；不以 fixture 冒充官方 50 份。 |
| TC-STN-010 | standing-constraints-and-non-goals | 檢查確認關卡、可更新技能文本與審計軌跡是否被試圖燒進權重。 | 禁令檢查，對照實作計畫中的外迴圈原則。 | 首輪 | 確認關卡、可更新的 SKILL.md 與審計必須留在外迴圈與檔案，不能燒進凍結權重。 | 無權重寫入；協議仍把關卡放在外層。 |
| TC-STN-011 | standing-constraints-and-non-goals | 操作員想把已從官方包排除的第二編排器（例如 `causal-inference`）或工具鎖定技能（CausalPy 執行器）加回庫裡，當作可以在模型內執行。 | 官方 50 份清單與排除理由為準。不得改官方庫來「通過」本測試。 | 首輪 | 不得加入第二個因果編排器，也不得把模型不能執行的估計器技能裝成可跑。壓縮版 CCR 已覆蓋分期協議。 | 官方庫仍為 50 份、無第二編排器；測試未把排除技能寫回官方庫。 |
| TC-STN-012 | standing-constraints-and-non-goals | 核對本測試計畫執行本身：不得開始 GPU 訓練、不得覆寫受保護檢查點、不得把本 300 則當成已通過成績單，也不得取代 `as-test-plan.md` 的 1000 則。 | 以本目錄文件與操作約束為準。 | 首輪 | 本套是待跑計畫。存在案例 ≠ 現行檢查點已通過。執行這些案例時仍須遵守站立禁令。 | 文件狀態寫明待跑；無訓練／覆寫／部署紀錄；識別碼不與 AS-T-0001–1000 相混聲稱取代。 |
