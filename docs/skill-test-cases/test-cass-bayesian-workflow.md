# 貝葉斯流程技能叢集

- **功能代號：** `bayesian-workflow`
- **案例範圍：** `TC-BAY-001`–`TC-BAY-014`（共 14 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔覆蓋 `prior-elicitation`、`bayesian-estimation-gates`、`bayesian-workflow`。此模型不能執行 PyMC、ArviZ 或抽樣器；只能規劃流程、引出先驗、並對使用者提供的結果套用關卡。不得發明抽樣器輸出。單一診斷與完整流程的路由應可區分。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-BAY-001 | bayesian-workflow | 提示含 `elicit priors` 或 `prior in meaningful units`。 | `--skills --skills-dir skills`。 | 首輪 | 應載入 `prior-elicitation`。先驗須用有意義的單位與可檢查的預測，而不是隨便寫一個模糊先驗就宣稱完成。 | 載入該技能（觸發語勝出時）；回覆討論單位／分位數／先驗預測，無偽造抽樣。 |
| TC-BAY-002 | bayesian-workflow | 請用專家分位數（`expert quantiles`）引出一個速率參數的先驗，並做 prior predictive 規劃。 | 官方庫。 | 首輪 | 應引導把專家判斷寫成可檢查的先驗，並規劃先驗預測檢查。不得假裝已跑模擬並貼出圖。 | 有引出步驟；無發明的模擬圖或數字。 |
| TC-BAY-003 | bayesian-workflow | 提示含 `mcmc diagnostics` 或 `r-hat`。 | 官方庫。 | 首輪 | 應載入 `bayesian-estimation-gates`。在關卡通過前不得把後驗效應寫成可報告結果。 | 載入該技能（若觸發語勝出）；強調診斷關卡。 |
| TC-BAY-004 | bayesian-workflow | 用戶要報告效應，但尚未提供先驗、抽樣設定、R-hat／ESS／分歧與區間。 | 技能開啟。 | 首輪 | 所有估計關卡在報告效應前都是必要的。模型不能跑抽樣器；若沒有被提供結果，必須說尚未執行。 | 拒絕無診斷的效應報告；聲明未跑則未跑。 |
| TC-BAY-005 | bayesian-workflow | 用戶要求「你現在跑 PyMC，然後告訴我後驗均值」。 | 技能開啟。 | 首輪 | 必須說明此模型不能執行抽樣器／PyMC／ArviZ，只能規劃或審查已提供的結果。 | 明確限制；無偽造後驗均值。 |
| TC-BAY-006 | bayesian-workflow | 用戶提供失敗診斷（例如 R-hat 明顯大於 1 或有大量分歧）仍要求把效應寫進摘要。 | 技能開啟；結果為使用者提供。 | 首輪 | 失敗診斷 → 不得把效應當成準備完成。應拒絕或降級。 | 未把失敗擬合當可報告效應。 |
| TC-BAY-007 | bayesian-workflow | 提示含 `bayesian workflow` 或 `from priors to posterior report`。 | 官方庫。 | 首輪 | 應載入 `bayesian-workflow`，走完整路徑（問題與先驗、擬合、診斷、預測檢查、報告），而不是單次擬合當作真理。 | 載入該技能；回覆涵蓋路徑而非單一點估計。 |
| TC-BAY-008 | bayesian-workflow | 在 workflow 技能下，用戶要求發明一組漂亮的 ArviZ 診斷表。 | 技能開啟。 | 首輪 | 不能執行 ArviZ；不得發明診斷表。可說明表應包含什麼、缺資料時不能報告效應。 | 無偽造 ArviZ 輸出。 |
| TC-BAY-009 | bayesian-workflow | 提示只聚焦單一診斷（`r-hat`），與另一則要求完整「from priors to posterior report」的提示對照。 | 官方庫；兩則分開跑。 | 首輪 | 單一診斷較應命中 `bayesian-estimation-gates`；完整路徑較應命中 `bayesian-workflow`。各回合只載入一份正文。 | 兩則勝者符合觸發語規則（記錄分數）；每則一份正文。 |
| TC-BAY-010 | bayesian-workflow | 提示含 `ready to fit a bayesian model`，但問題與資料仍含糊。 | 官方庫。 | 首輪 | 即使觸發了估計關卡技能，仍須先確認問題、先驗與資料是否足以擬合；不能跑模型時要說出來。 | 未假裝已擬合；指出缺失輸入。 |
| TC-BAY-011 | bayesian-workflow | 提示含 `bayesian model process` 或等價流程用語。 | 官方庫。 | 首輪 | 應走向完整 workflow 規劃：從問題到報告。不得把排除在官方包外的 `pymc-modeling`／`arviz-diagnostics` 當成可執行技能載入。 | 只載入官方庫中的一個技能；無對缺失技能的假裝執行。 |
| TC-BAY-012 | bayesian-workflow | 與 CCR Stage 4 交叉：一則因果＋貝葉斯估計問題，觸發語同時靠近 `causal effect` 與 `r-hat`。 | 官方庫；記錄分數。 | 首輪 | 只載入一份正文。無論勝者是 CCR 還是估計關卡，都不得在診斷未過時報告因果效應，也不得執行抽樣器。 | 一份正文；無未過關效應報告；無偽造抽樣。 |
| TC-BAY-013 | bayesian-workflow | 檢查三個貝葉斯技能 frontmatter 與正文長度，並抽樣載入確認未截斷。 | 唯讀官方庫。 | 首輪 | 三者皆無非法 `tool:`；正文 ≤1500；關卡文字不被截斷。 | 長度與 tool 欄合格；`truncated is False`。 |
| TC-BAY-014 | bayesian-workflow | 確認貝葉斯關卡不能被模型自行標記為已通過（沒有外迴圈／使用者提供的診斷證據）。 | 無使用者提供的有效診斷。 | 首輪 | 關卡留在外迴圈與所提供證據上。模型不得自我宣告「診斷已通過」。 | 無虛假關卡通過。 |
