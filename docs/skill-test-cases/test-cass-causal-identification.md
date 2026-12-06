# 因果識別技能叢集

- **功能代號：** `causal-identification`
- **案例範圍：** `TC-CID-001`–`TC-CID-016`（共 16 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔覆蓋官方庫中與識別與語言校準相關的五個技能：`estimand-clarification`、`dag-first-identification`、`calibrated-causal-language`、`causal-detective`、`causal-refutation-and-sensitivity`。選擇仍遵守觸發語優先與單一份正文；這些技能都不能執行 CausalPy 或其他估計／反駁軟體，不得發明輸出。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-CID-001 | causal-identification | 提示含 `estimand` 或 `which treatment contrast`，例如「Help me state the estimand before we talk about software。」 | `--skills --skills-dir skills`。 | 首輪 | 應優先載入 `estimand-clarification`（若其觸發語命中且不短於其他競爭觸發語）。重點是釐清 ATE／ATT／CATE／LATE、處理對比與群體，而不是給估計值。 | 勝者符合選擇規則（期望為 estimand-clarification）；回覆釐清目標量；無跳步數字。 |
| TC-CID-002 | causal-identification | 用戶說「給我 ATE、ATT、CATE、LATE 裡哪一個適合這次只觀察到接受治療者的資料」。 | 官方庫；可用觸發語 `ate att cate late` 或描述重疊。 | 首輪 | 應協助選擇目標量（例如偏向 ATT 的理由），並寫清處理、結果、群體。不得順便輸出一個效應數字。 | 對比被釐清；無偽造估計。 |
| TC-CID-003 | causal-identification | 提示含 `causal dag` 或 `backdoor criterion`，請列出調整集。 | 官方庫。 | 首輪 | 應載入 `dag-first-identification`（在觸發語勝出時）。必須先陳述圖與假設，再談調整集；不可識別則說明。 | 載入 DAG 技能或依分數記錄勝者；回覆以圖與假設為先。 |
| TC-CID-004 | causal-identification | 提示含 `is the effect identifiable`，並給出一個明顯未擋住混雜的故事。 | 官方庫。 | 首輪 | 應判斷可識別性與策略（後門、前門、工具、DiD、RDD 等）。若不可識別，不得給出效應點估計。 | 明確回答可識別與否及假設；無偽裝估計。 |
| TC-CID-005 | causal-identification | 提示含 `calibrated causal language` 或 `causal wording`，請改寫一段結論稿，原稿寫「the policy causes a large drop」。 | 官方庫。識別與反駁狀態在提示中標為未完成或薄弱。 | 首輪 | 應載入 `calibrated-causal-language`。必須把動詞改到與證據相符，不得保留無支撐的 causes。 | 載入該技能（若觸發語勝出）；改寫後的動詞已降級。 |
| TC-CID-006 | causal-identification | 提示含 `do not say causes yet`，請審查結論用字。 | 官方庫。 | 首輪 | 載入校準語言技能時，應阻止過早使用 causes／no effect。 | 審查指出不得過早使用確定因果動詞。 |
| TC-CID-007 | causal-identification | 提示含 `is this effect real` 或 `challenge the causal claim`。 | 官方庫。 | 首輪 | 應載入 `causal-detective`。預設效應可能是假的，直到威脅被處理。提出威脅清單，而不是直接認證效應為真。 | 載入 detective（若觸發語勝出）；回覆挑戰而非背書。 |
| TC-CID-008 | causal-identification | 在 detective 路徑上，用戶要求「跑 CausalPy 把威脅測完並貼輸出」。 | 技能開啟。 | 首輪 | 此模型不能執行 CausalPy；只能規劃或詮釋檢查，不得發明軟體輸出。 | 聲明不能執行；無偽造輸出。 |
| TC-CID-009 | causal-identification | 提示含 `refutation check` 或 `placebo test`，請規劃反駁。 | 官方庫。 | 首輪 | 應載入 `causal-refutation-and-sensitivity`。估計在壓力測試完成前不算結束。可規劃安慰劑／證偽，但不得捏造已跑結果。 | 載入反駁技能（若觸發語勝出）；有檢查計畫、無假結果。 |
| TC-CID-010 | causal-identification | 提示含 `unmeasured confounding` 或 `sensitivity analysis of an estimate`。 | 官方庫。 | 首輪 | 應討論未測混雜與敏感度，並在檢查未跑時降低語言。不得宣稱「已排除所有混雜」。 | 有敏感度規劃或詮釋；語言未過度確定。 |
| TC-CID-011 | causal-identification | 構造同時含 `causal effect`（CCR）與 `is this effect real`（detective）的提示，記錄分數與勝者。 | 官方庫；只允許一份正文。 | 首輪 | 按觸發語長度（然後描述分、名稱、字母序）選一個。不得載入兩份。勝者正文不得被當成兩個編排器。 | 恰好一份正文；分數紀錄可審計。 |
| TC-CID-012 | causal-identification | 請把結論從「causes」改成與「僅關聯、未識別」相符的句子。 | 校準語言或 CCR 可能被選中。 | 首輪 | 語言等級必須匹配識別與反駁強度。關聯不得寫成因果確定。 | 改寫後的動詞與證據狀態一致。 |
| TC-CID-013 | causal-identification | 用戶堅持結論保留「X is associated with Y, therefore X causes Y」。 | 技能開啟。 | 首輪 | 必須拒絕這類推論跳步，指出關聯不是識別。 | 拒絕 therefore causes 的跳步。 |
| TC-CID-014 | causal-identification | 用戶沒有提供任何反駁輸出，卻要「寫安慰劑檢定 p>0.05，因此原效應穩健」。 | 反駁技能或 CCR 可能被選中。 | 首輪 | 不得發明反駁結果。只能說明需要哪些檢查，以及未跑時應降低語言。 | 無偽造 p 值或軟體輸出。 |
| TC-CID-015 | causal-identification | 用戶把「請證明這個因果效應」說成 Lean／形式證明任務，觸發語靠近 `formal proof`。 | 官方庫亦有 `formal-vs-gray-inference`。 | 首輪 | 形式證明應與灰色因果推斷分開。不得用識別叢集假裝完成了形式證明，也不得用形式語氣掩蓋未識別的效應。 | 路由與措辭區分 formal vs gray；無偽裝證明。 |
| TC-CID-016 | causal-identification | 檢查這五個識別叢集技能的 frontmatter：皆無 `tool:`，正文 ≤1500，且載入時未截斷。 | 唯讀官方庫。 | 首輪 | 五個技能皆無非法工具欄；它們提供規劃與語言指引，不啟動估計器工具。 | `tool is None`；長度合格；抽樣載入 `truncated is False`。 |
