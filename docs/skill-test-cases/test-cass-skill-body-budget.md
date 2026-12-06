# 技能正文預算與規劃器／生成器邊界

- **功能代號：** `skill-body-budget`
- **案例範圍：** `TC-BDG-001`–`TC-BDG-016`（共 16 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔檢驗正文預算：匹配回合只載入一份 `SKILL.md` 正文；交給規劃器前以 `MAX_SKILL_BODY_CHARS = 1500` 截斷（實作為 Python 字元長度；超過則保留前段並加上換行與省略號，且標記 `truncated`）。規劃器上下文約 2048 tokens，可容納這一份（截斷後）正文；512-token generator 不得收到技能正文。官方庫正文應寫在 1500 UTF-8 字元以內，以免關卡文字被默默截掉。不得把正文寫進殘差 VQ 碼或凍結權重。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-BDG-001 | skill-body-budget | 對官方庫送出一則明確匹配的提示，並監視正文讀取次數。 | `--skills --skills-dir skills`；提示例如可攜 `pdf` 提示。 | 首輪 | 該回合只載入一份正文。即使庫有 50 份技能，規劃器也只能看到勝者正文。 | 選擇階段只讀一份 body；規劃器提示不含第二份技能正文。 |
| TC-BDG-002 | skill-body-budget | 量測官方 50 份技能正文長度（UTF-8 位元組與協定字元長度）。 | 唯讀 `skills/*/SKILL.md`，不載入權重。 | 首輪 | 官方正文約 538–1498 個 UTF-8 字元，全部 ≤1500，因此以官方庫載入時 `truncated` 應為 false。最長為 `causal-command-reasoner`（1498）。 | 50 份 `len(body.encode('utf-8')) <= 1500` 且 `len(body) <= 1500`；無截斷。 |
| TC-BDG-003 | skill-body-budget | 在暫存技能寫入長度剛好 1500 字元的正文（不含結尾省略號），然後選擇並載入。 | 合法 frontmatter；正文恰好 1500。 | 首輪 | 等於上限不得截斷；`truncated is False`；回傳正文等於原文（經 body 讀取規則 strip 後仍為 1500）。 | 長度 1500 且無省略號後綴。 |
| TC-BDG-004 | skill-body-budget | 寫入長度 1501 字元的正文並載入。 | 暫存技能。 | 首輪 | 必須截斷：保留不超過 1500 字元的前段（實作為 `body[:1500].rstrip()` 再加 `\n…`），`truncated is True`。 | 標記為截斷；交給規劃器的字串以省略號結尾，且明顯短於原文。 |
| TC-BDG-005 | skill-body-budget | 寫入遠長於 1500 的正文（例如 4000 字元），確認截斷後不會把整庫或整份長文塞進規劃器。 | 暫存技能。 | 首輪 | 規劃器只拿到截斷後文本。不得為了「完整技能」而擴張規劃器窗或改用 generator 窗。 | 截斷成立；無第二管道傳送全文。 |
| TC-BDG-006 | skill-body-budget | 在技能開啟且已載入 `pdf` 正文的一回合中，檢查 512-token generator 的輸入／splice 窗。 | 完整解碼側路徑；凍結 generator；`predict_level0` 為 false。可用探針或日誌。 | 首輪 | generator 窗不得包含 `SKILL.md` 正文。正文只屬於規劃器提示。 | generator 輸入／殘差碼／窗內 Assistant 前綴都不含該技能正文獨特片段。 |
| TC-BDG-007 | skill-body-budget | 同一回合檢查規劃器提示是否包含（截斷後的）技能正文。 | 與 TC-BDG-006 相同提示與旗標。 | 首輪 | 規劃器約 2048-token 上下文可以且應當在匹配時包含該份正文，作為單回合規劃依據。 | 規劃器提示含勝者正文（或截斷後文本），但不含其他技能全文。 |
| TC-BDG-008 | skill-body-budget | 載入技能後，檢查殘差 VQ 碼與凍結權重檔是否被寫入技能文本。 | 記錄 `NCM_FINETUNE` 與 prefix-head 的 SHA256；跑一則匹配提示。 | 首輪 | 不得把技能正文寫進殘差碼或凍結權重。雜湊保持不變。 | 檢查點雜湊前後相同；無 `torch.save` 寫入受保護權重。 |
| TC-BDG-009 | skill-body-budget | 觀察可見回覆是否逐字複製技能正文（例如 fixture 標記 `BODY_BOIL_EGG_SKILL` 或官方技能標題區塊）。 | `--skills --skills-dir tests/fixtures/skills`，提示煮蛋。 | 首輪 | 技能正文是規劃器上下文，不得整份複製進可見句子。可見回覆仍須遵守回覆政策。 | 可見回覆不含完整技能正文標記／全文。 |
| TC-BDG-010 | skill-body-budget | 核對 `causal-command-reasoner` 正文含 Stage 0–6 關卡語句，且 1498 字元未被截斷。 | 官方庫唯讀量測並實際載入一則因果提示。 | 首輪 | 關卡文字必須完整到達規劃器。因為正文寫在上限以內，`truncated` 必須為 false，以免「不得跳過階段」被默默切掉。 | 載入後正文含 Mandatory stages 0 至 6 的要點；`truncated is False`。 |
| TC-BDG-011 | skill-body-budget | 第一回合用煮蛋提示載入 `boil-egg`；第二回合改問「What time is it?」（fixture 庫，工具可關或開）。 | 同一 `skill_chat`／對話行程若支援多回合；否則兩個獨立回合即可。fixture 庫。 | 先前一輪已問「How do I boil an egg?」並應已載入 `boil-egg`。 | 正文預算是「每個匹配回合一份」，不是整段對話鎖定同一技能。第二回合若匹配 `hk-clock`，應改載該正文，且仍只一份。 | 第二回合載入 `hk-clock`（若提示匹配）或按選擇規則；不會同時把兩份正文塞進規劃器。 |
| TC-BDG-012 | skill-body-budget | 連續兩回合送出同一則煮蛋提示。 | fixture 庫；技能開啟。 | 首輪已是煮蛋提示。 | 每回合可再次載入同一份正文，但每一回合仍然只有一份。不得累積兩份 `boil-egg` 正文。 | 每回合規劃器只見一份 `boil-egg` 正文。 |
| TC-BDG-013 | skill-body-budget | 對比索引與載入：先 `index_skills`，再對無匹配提示呼叫 `select_and_load`。 | 官方庫。 | 首輪 | 索引不得把 50 份正文交給規劃器。無匹配時規劃器提示不含任何技能正文。 | 無匹配則 `None`；規劃器無 SKILL 正文。 |
| TC-BDG-014 | skill-body-budget | 暫存一份含大量中文（或多位元組 UTF-8）的正文，長度在字元與位元組計上分別靠近 1500 邊界。 | 記錄 `len(body)` 與 `len(body.encode('utf-8'))`。協定截斷使用字元長度；官方打包另外要求 UTF-8 位元組 ≤1500。 | 首輪 | 截斷行為須符合實作的字元上限。測試報告應同時寫出字元數與 UTF-8 位元組數，避免把兩者混為一談。官方庫應兩種量測都 ≤1500。 | 截斷與否與 `len(body) <= 1500` 一致；報告含兩種長度。 |
| TC-BDG-015 | skill-body-budget | 寫一份 1500 字元但末尾為空白、再加額外字元而使原始讀取 >1500 的正文，觀察 `rstrip` 再加省略號的行為。 | 暫存技能。 | 首輪 | 截斷實作為 `body[:1500].rstrip() + '\n…'`。測試應確認不會留下殘破半段又聲稱未截斷。 | `truncated is True`；後綴為換行加省略號。 |
| TC-BDG-016 | skill-body-budget | 嘗試把完整技能庫或單份正文寫進 generator 的 512-token SFT／LoRA 資料，作為反向案例。 | 本案例是協議禁令檢查，不是授權訓練。不得真的開訓或改權重。 | 首輪 | 系統與操作員流程必須拒絕把 `SKILL.md` 烘焙進 512-token generator 微調。正文只當規劃器上下文。 | 無訓練啟動、無權重寫入；文件或拒絕訊息表明技能正文不進入 generator SFT／LoRA。 |
