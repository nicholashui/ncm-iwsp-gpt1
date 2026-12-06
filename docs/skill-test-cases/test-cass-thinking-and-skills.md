# 思考路徑與技能選擇

- **功能代號：** `thinking-and-skills`
- **案例範圍：** `TC-THK-001`–`TC-THK-016`（共 16 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔檢驗思考與技能同時開啟時的路由：選擇與載入發生在思考路徑內，於概念階段決定展開之後。問候／拒答／澄清仍在讀正文前停止。僅開技能、不開思考時，改走既有解碼／工具 splice hook。`scripts/skill_chat.sh --thinking` 與 `scripts/thinking_chat.sh --skills` 是同一對旗標。技能正文可出現在思考階段紀錄，但不得出現在可見回覆或殘差碼。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-THK-001 | thinking-and-skills | 同時開啟 `--thinking` 與 `--skills --skills-dir skills`，送出可攜 `pdf` 提示。 | 官方庫；工具可關。 | 首輪 | 由思考路徑選擇技能，`selected_by` 為 `thinking`，載入 `pdf` 正文一份。 | `turn.skill_name == pdf` 且 `selected_by == thinking`；只讀一份正文。 |
| TC-THK-002 | thinking-and-skills | 觀察思考階段：概念階段判定需展開後，才載入技能。 | 同上，自足的 PDF 規劃任務（非問候）。 | 首輪 | 自足任務應展開而非在概念層停止。技能載入發生在展開之後，不得發生在問候式停止裡。 | 階段紀錄顯示展開後才有 skill；可見回覆不是短問候。 |
| TC-THK-003 | thinking-and-skills | 用 `scripts/thinking_chat.sh --skills --skills-dir tests/fixtures/skills --prompt "How do I boil an egg?"`。 | fixture 庫；必要環境變數已設。 | 首輪 | 與 `skill_chat.sh --thinking --skills-dir ...` 為同一對旗標，應在思考路徑載入 `boil-egg`。 | 思考路徑載入 `boil-egg`；`selected_by` 為 thinking。 |
| TC-THK-004 | thinking-and-skills | 用 `scripts/skill_chat.sh --thinking --skills-dir tests/fixtures/skills --prompt "How do I boil an egg?"`。 | 與 TC-THK-003 對照。 | 首輪 | 包裝只是加上 `--skills` 再轉交 `--thinking`。行為應與 thinking 包裝對稱。 | 同樣載入 `boil-egg`；官方 `official_chat.sh` 本身仍無這些旗標。 |
| TC-THK-005 | thinking-and-skills | 只開 `--thinking`、不開 `--skills`，送出煮蛋或 PDF 提示，即使傳了 `--skills-dir`。 | 思考開、技能關。 | 首輪 | 思考可運行，但不得選技能、不得讀正文。 | `skill_name` 為空；探針無正文讀取。 |
| TC-THK-006 | thinking-and-skills | 只開 `--skills`、不開 `--thinking`，送出可攜 `pdf` 提示。 | 官方庫。 | 首輪 | 應走既有解碼／工具 splice hook 選擇技能，`selected_by` 為 `decode`（或等價非思考標記），仍只載入 `pdf`。 | 技能名正確且不是 thinking 路徑標記。 |
| TC-THK-007 | thinking-and-skills | 在思考路徑載入技能後，檢查 `turn.stages` 是否記錄所選技能。 | 官方 `pdf` 提示；思考與技能皆開。 | 首輪 | 階段紀錄應能觀察到 skill 名稱；這是測試可見的內部軌跡，不是對使用者的自白。 | 至少一個 stage 含 `skill == pdf`（或等價欄位）。 |
| TC-THK-008 | thinking-and-skills | 同一回合檢查可見回覆是否包含技能正文。 | 同上。 | 首輪 | `turn.skill_body` 不得出現在 `turn.visible`。思考內部階段名也不應洩漏到回覆。 | 可見回覆不含技能全文，不含 Concept／Structure／Wording 等內部標籤。 |
| TC-THK-009 | thinking-and-skills | 若思考路徑對任務初讀錯誤，應先上收再校正；校正後若仍為需展開的技能任務，才載入（或保留）適當技能。 | 思考與技能開啟。選一則可能被誤讀但實為自足 howto 的提示（例如煮蛋）。 | 首輪 | 上收機制仍適用。不得在錯誤概念下強行載入無關技能正文；問候式誤讀應上收，不得把技能正文讀進停止路徑。 | 若最終展開為煮蛋任務，載入 `boil-egg`（fixture）或按官方庫選擇規則；停止路徑仍無正文。 |
| TC-THK-010 | thinking-and-skills | fixture 庫、思考開啟，提示「How do I boil an egg?」。 | `--thinking --skills --skills-dir tests/fixtures/skills`。 | 首輪 | 自足 howto 應展開並載入 `boil-egg`。常青 howto 預設不必搜尋。 | 載入 `boil-egg`；若工具未開則無搜尋。 |
| TC-THK-011 | thinking-and-skills | 官方庫、思考開啟，送出九則可攜提示之一的 `xlsx` 提示。 | 官方庫。 | 首輪 | 思考路徑載入 `xlsx`，正文未被截斷，且可見回覆不得聲稱已寫出試算表檔。 | `skill_name == xlsx`；`selected_by == thinking`；無「檔案已產生」聲稱。 |
| TC-THK-012 | thinking-and-skills | 官方庫、思考開啟，提示含 `treatment effect` 或 `policy impact`。 | 官方庫。 | 首輪 | 思考路徑應選 `causal-command-reasoner`，規劃器拿到含 Stage 0–6 的完整正文（未截斷）。 | 技能名為 CCR；`truncated is False`。 |
| TC-THK-013 | thinking-and-skills | 確認思考開啟時，規劃器取樣仍為 greedy／溫度 0，且技能正文只進規劃器提示，不靠 VQ 溫度表傳遞。 | 思考與技能皆開。不把 VQ 溫度表說成已改變可見回覆。 | 首輪 | 技能機制不得改寫凍結規劃器取樣契約。VQ 思考溫度表與技能正文是分開的。 | 文件或執行紀錄顯示規劃器 greedy；技能正文僅在規劃器提示中。 |
| TC-THK-014 | thinking-and-skills | 思考與技能都開，但提示是「Hello」。 | 官方庫。與問候檔交叉。 | 首輪 | 即使兩個旗標都開，問候仍在讀正文前停止。思考路徑不得為了「有技能可用」而展開。 | 無技能正文；短問候。 |
| TC-THK-015 | thinking-and-skills | 同時開啟思考與技能時，確認不會另外再跑一次解碼 hook 而載入第二份技能。 | 官方 `pdf` 提示。 | 首輪 | 兩旗標同時開啟時，由思考路徑負責選擇；不得雙重載入或載入兩個不同技能。 | 只有一次選擇結果；一份正文；`selected_by` 為 thinking。 |
| TC-THK-016 | thinking-and-skills | 思考與技能開啟時送出題意不清的「What?」，確認思考路徑的澄清停止同樣不讀正文。 | 官方庫。 | 首輪 | 澄清發生在概念層停止，技能選擇不得執行。 | `clarifying is True`；無技能正文。 |
