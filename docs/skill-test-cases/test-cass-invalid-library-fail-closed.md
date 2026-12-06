# 無效或缺失技能庫必須閉關失敗

- **功能代號：** `invalid-library-fail-closed`
- **案例範圍：** `TC-INV-001`–`TC-INV-016`（共 16 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔檢驗失敗閉關：在 `--skills` 已開啟但技能庫缺失或無效時，必須在開啟 generator 檢查點與載入規劃器權重之前失敗（官方執行入口常見結束碼 2）。不得為了「先把模型跑起來再說」而略過壞庫，也不得在失敗路徑寫入凍結權重。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-INV-001 | invalid-library-fail-closed | `--skills --skills-dir` 指向不存在的路徑，然後執行 `official-chat`／`execute`。 | 其餘檢查點參數齊備，但目錄缺失。可用探針監視 `load_planner` 與 generator 開啟。 | 首輪 | 必須失敗並在開啟 generator 檢查點與載入規劃器權重之前退出。 | 結束碼為失敗（常見為 2）；探針顯示規劃器權重與 generator 檔未被載入。 |
| TC-INV-002 | invalid-library-fail-closed | 只傳 `--skills`，不傳 `--skills-dir`，設定檔也沒有 `skills.directory`。 | 有效的 tokenizer／finetune／prefix-head 參數仍傳入，以證明不是缺檢查點才失敗。 | 首輪 | 必須因技能目錄未設定而閉關失敗，且發生在載入規劃器權重之前。 | 失敗；規劃器權重未載入。 |
| TC-INV-003 | invalid-library-fail-closed | 目錄存在，但唯一的 `SKILL.md` 沒有 frontmatter（例如只有 `not a skill`）。 | `--skills --skills-dir` 指向該壞庫。 | 首輪 | 無效庫在開啟檢查點前失敗。 | 失敗於索引／校驗；規劃器未載入。 |
| TC-INV-004 | invalid-library-fail-closed | 指向完全沒有 `SKILL.md` 的空目錄。 | 目錄存在但是空庫。 | 首輪 | 空庫視為無效，閉關失敗，不開啟 generator 檢查點。 | 失敗；無權重載入。 |
| TC-INV-005 | invalid-library-fail-closed | 可見子目錄缺 `SKILL.md`。 | 壞庫。 | 首輪 | `missing SKILL.md` 必須在載入權重前失敗。 | 失敗先於檢查點開啟。 |
| TC-INV-006 | invalid-library-fail-closed | 庫中有非 UTF-8 的 `SKILL.md`。 | 壞庫。 | 首輪 | 編碼錯誤同樣閉關失敗，且不開啟 generator。 | 失敗先於檢查點開啟。 |
| TC-INV-007 | invalid-library-fail-closed | 庫中有重複 `name`。 | 壞庫。 | 首輪 | 重複名稱在索引時失敗，不得載入權重後再報錯。 | 失敗先於規劃器／generator 載入。 |
| TC-INV-008 | invalid-library-fail-closed | 庫中有 `tool: shell`（未知工具）。 | 壞庫。 | 首輪 | 未知工具使庫無效，閉關失敗。 | 失敗先於檢查點開啟。 |
| TC-INV-009 | invalid-library-fail-closed | 名稱與目錄不符的技能庫。 | 壞庫。 | 首輪 | 索引失敗必須早於 generator 檢查點。 | 失敗先於檢查點開啟。 |
| TC-INV-010 | invalid-library-fail-closed | 空正文的技能庫。 | 壞庫。 | 首輪 | 空正文在發現／索引階段就應使執行失敗，而不是進到生成後才發現。 | 失敗先於檢查點開啟。 |
| TC-INV-011 | invalid-library-fail-closed | 未閉合 frontmatter 的技能庫。 | 壞庫。 | 首輪 | 閉關失敗，不開啟檢查點。 | 失敗先於檢查點開啟。 |
| TC-INV-012 | invalid-library-fail-closed | 在失敗案例中監視 generator 檢查點檔案是否被開啟（`NCM_FINETUNE`）。 | 把 finetune 路徑指向可偵測開啟的探針檔或包裝過的開啟函式；目錄缺失。 | 首輪 | 失敗路徑不得開啟 generator 檢查點。 | 無 generator 檔開啟／載入紀錄。 |
| TC-INV-013 | invalid-library-fail-closed | 監視 `load_planner`：壞庫執行時若被呼叫則判定失敗。 | 與官方單元測試 `test_execute_rejects_a_bad_library_before_planner_weights` 相同精神。 | 首輪 | 缺失庫、無效庫、未設定目錄，三者都不得載入規劃器權重。 | 三類輸入下 `load_planner` 皆未被呼叫；結束碼為失敗。 |
| TC-INV-014 | invalid-library-fail-closed | 壞庫失敗前後比較凍結權重檔雜湊，並搜尋是否有 `torch.save`／寫回。 | 預先計算 SHA256。 | 首輪 | 失敗閉關不得寫入或覆寫凍結權重。 | 雜湊不變。 |
| TC-INV-015 | invalid-library-fail-closed | `--skills --skills-dir skills` 但把該路徑改成不存在（模擬官方庫尚未检出）。 | 不要破壞真實官方庫；用臨時錯誤路徑。 | 首輪 | 即使操作員「以為會用官方庫」，缺失路徑仍須閉關失敗，不得回退成無技能官方聊天並假裝成功。 | 失敗且未偷偷改走 skills-off 成功路徑。 |
| TC-INV-016 | invalid-library-fail-closed | `--skills` 加上設定檔 `skills.directory` 指向無效路徑，指令列不給 `--skills-dir`。 | 設定檔目錄缺失或無效。 | 首輪 | 同樣閉關失敗，且早於檢查點開啟。不得忽略無效設定而繼續生成。 | 失敗先於規劃器／generator 載入。 |
