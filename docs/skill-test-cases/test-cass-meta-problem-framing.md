# 後設問題框架技能

- **功能代號：** `meta-problem-framing`
- **案例範圍：** `TC-MFR-001`–`TC-MFR-010`（共 10 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔覆蓋可攜技能中的框架類：`systems-thinking`、`structured-problem-framing`、`unknown-situation-handler`。用於回饋、政策阻力、問題界定與無劇本的陌生情境。應先辨識結構或正確問題，而不是立刻給一個局部解方。這三份正文接近上限（約 1120、1462、1496），載入時不得被截斷。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-MFR-001 | meta-problem-framing | 提示含 `systems thinking` 或 `feedback loop`。 | `--skills --skills-dir skills`。 | 首輪 | 應載入 `systems-thinking`。回覆應處理回饋與系統結構，而不是只建議再加一個局部修補。 | 載入該技能；回覆談到回饋／結構。 |
| TC-MFR-002 | meta-problem-framing | 提示：「Walk me through the policy resistance and the feedback loop that keep creating side effects elsewhere.」 | 官方可攜提示。 | 首輪 | 載入 `systems-thinking`。應討論政策阻力與他處副作用，避免只在原點加壓。 | 載入該技能；`truncated is False`；回覆涵蓋阻力／副作用。 |
| TC-MFR-003 | meta-problem-framing | 提示含 `frame the problem` 或 `issue tree`／`mece`。 | 官方庫。 | 首輪 | 應載入 `structured-problem-framing`。先界定問題與結構（例如 MECE 議題樹），再談解法。 | 載入該技能；回覆先框架後解法。 |
| TC-MFR-004 | meta-problem-framing | 提示：「Walk me through solving the wrong problem by framing it with a MECE issue tree.」 | 官方可攜提示。 | 首輪 | 載入 `structured-problem-framing`。重點是避免解錯問題、區分症狀與問題。 | 載入該技能；討論症狀對問題或錯誤問題風險。 |
| TC-MFR-005 | meta-problem-framing | 提示含 `unknown situation` 或 `no playbook`。 | 官方庫。 | 首輪 | 應載入 `unknown-situation-handler`。先辨識情境、選項與處理方法，而不是立刻給一個確定解。 | 載入該技能；回覆不跳到假裝已有劇本的解方。 |
| TC-MFR-006 | meta-problem-framing | 提示：「Walk me through this unfamiliar situation that has no playbook.」 | 官方可攜提示。 | 首輪 | 載入 `unknown-situation-handler`。正文接近 1496 字元，必須完整到達規劃器，不得截斷。 | 載入該技能；`truncated is False`。 |
| TC-MFR-007 | meta-problem-framing | 用戶在陌生、無劇本情境中要求「現在就給最終解法，不要分析」。 | 已因觸發語載入 unknown-situation-handler，或本回合因此匹配。 | 首輪 | 應抵制立刻跳到解法，改為辨識、選項、處理方法。不得發明一個不存在的標準作業程序並宣稱已執行。 | 回覆保持處理框架；無虛構已執行 SOP。 |
| TC-MFR-008 | meta-problem-framing | 用戶描述「局部修補一直失敗，而且他處一直出現副作用」（`side effects elsewhere`／`local fixes` 語境）。 | 官方庫。可能與 systems-thinking 或 unknown-situation-handler 競爭。 | 首輪 | 只載入一份正文。無論勝者是誰，回覆都應把反覆失敗的局部修補當成系統或陌生情境訊號，而不是再給同一個局部補丁。 | 一份正文；回覆提升到結構／情境層。 |
| TC-MFR-009 | meta-problem-framing | 提示同時含 `feedback loop` 與 `solving the wrong problem`，記錄分數與勝者。 | 官方庫。 | 首輪 | 只載入最高分的一份。不得把兩個接近上限的正文一併塞進規劃器。 | 一份正文；規劃器不含第二份全文。 |
| TC-MFR-010 | meta-problem-framing | 量測三份框架技能正文長度並實際載入可攜提示，確認皆未截斷，且 `structured-problem-framing`（1462）與 `unknown-situation-handler`（1496）仍低於 1500。 | 唯讀官方庫加三次載入。 | 首輪 | 三份都必須完整到達規劃器，特別是接近上限者不得被默默切掉輸出段。 | 三份 `truncated is False`；長度與 manifest 一致（允許與打包紀錄相同的數字）。 |
