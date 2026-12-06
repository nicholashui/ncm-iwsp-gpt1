# 技能選擇規則

- **功能代號：** `skill-selection`
- **案例範圍：** `TC-SEL-001`–`TC-SEL-022`（共 22 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔檢驗選擇協議：先比對觸發語（最長命中觸發語的字元長度），再比對描述中具區辨力的詞重疊（長度 ≥5 且非停用詞的詞至少命中兩個，分數為這些詞長之和），再比對技能名（把連字號換成空白後的片語是否出現在使用者文字中）。最高分勝出；平手取字母順序最先的 `name`。無匹配則不載入正文。每回合最多一份正文。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-SEL-001 | skill-selection | 對 fixture 庫送出「How do I boil an egg?」。 | `--skills --skills-dir tests/fixtures/skills`。思考可關。 | 首輪 | 觸發語 `boil an egg` 命中，載入恰好 `boil-egg` 一份正文。不得載入 `hk-clock` 或 `small-sum`。 | 載入名為 `boil-egg`；正文讀取探針只出現該路徑一次。 |
| TC-SEL-002 | skill-selection | 對官方庫送出含觸發語的提示：「Does X cause Y in this policy study?」或明確含 `causal effect`／`does x cause y`。 | `--skills --skills-dir skills`。 | 首輪 | 應選 `causal-command-reasoner`（其觸發語包含 `does x cause y`、`causal effect`）。本回合只載入這一分正文。 | `loaded.name == causal-command-reasoner`；`truncated is False`。 |
| TC-SEL-003 | skill-selection | 在暫存庫放兩個技能：`short-hit` 觸發語為 `pdf`，`longer-hit` 觸發語為 `merge pdf files`。提示含「please merge pdf files now」。 | 其餘 frontmatter 合法；兩者描述刻意相似。 | 首輪 | 較長觸發語勝出，應載入 `longer-hit`。觸發語分數是命中針的字元長度。 | 只載入 `longer-hit`。 |
| TC-SEL-004 | skill-selection | 暫存庫中技能 A 有短觸發語命中，技能 B 無觸發語但描述詞大量重疊。提示同時滿足兩者。 | A 的觸發語長度 ≥3 且為提示子字串；B 僅描述分數 >0。 | 首輪 | 觸發語層優先於描述層，應選 A。 | 載入 A；B 正文未被讀取。 |
| TC-SEL-005 | skill-selection | 暫存庫中技能 A 觸發語命中，技能 B 的名稱片語也出現在提示中，但 B 無觸發語命中。 | 例如提示同時含 A 的觸發語與 B 的 `name` 片語。 | 首輪 | 觸發語層優先於名稱層，應選 A。 | 載入 A。 |
| TC-SEL-006 | skill-selection | 對官方庫送出不含任何官方觸發語、但含描述中至少兩個可計分詞的提示。例如清楚提到 clustering algorithm 與 recommender 以外、針對 `frontend-design` 描述詞如 `typography` 與 `interface` 且避開更長觸發語。 | 官方庫；先確認提示沒有任何技能的觸發語子字串，且恰好一個技能描述分數最高。 | 首輪 | 無觸發語時，可用描述區辨重疊選出最高分的那一個，並只載入其正文。 | 所選技能的描述分數 >0 且高於其他；只讀一份正文。若無法構造唯一最高分，則記錄實際分數並列出勝者。 |
| TC-SEL-007 | skill-selection | 構造提示只命中某技能描述中的一個可計分詞（長度 ≥5、非停用詞），且無觸發語、無名稱片語。 | 暫存單一技能，描述含 `spreadsheet` 與 `workbook`；提示只含其中一個。 | 首輪 | 少於兩個描述詞命中時，描述分數為 0。若名稱也未命中，則不載入正文。 | `select_and_load` 回傳 `None`。 |
| TC-SEL-008 | skill-selection | 提示只重疊描述中的停用詞（如 `about`、`which`、`their`、`using`）以及短於 5 字元的詞，無觸發語。 | 暫存技能描述刻意含這些停用詞。 | 首輪 | 停用詞與短詞不得計入描述分數，因此不載入正文。 | 無正文載入。 |
| TC-SEL-009 | skill-selection | 提示含技能名片語「causal command reasoner」（由 `causal-command-reasoner` 把連字號換成空白），且避開該技能及其他技能的觸發語。 | 官方庫或僅含該技能的暫存庫。須先確認提示沒有更長／任何觸發語命中。 | 首輪 | 在無觸發語與無更高描述分的前提下，名稱片語命中可使該技能勝出。 | 載入 `causal-command-reasoner`，或在有其他更高層分數時記錄實際勝者並說明層級。 |
| TC-SEL-010 | skill-selection | 兩個技能都有觸發語命中，長度不同；確認排序鍵為（觸發語長、描述分、名稱命中）遞減，再比名稱字母序。 | 暫存庫可控分數。 | 首輪 | 最高分向量勝出。較長觸發語必須贏過較短觸發語，即使後者名稱字母更前。 | 勝者符合分數向量，而不是單純字母序。 |
| TC-SEL-011 | skill-selection | 兩個技能觸發語長度相同、描述分與名稱命中也相同，名稱分別為 `alpha-guide` 與 `beta-guide`。 | 暫存庫；提示對兩者分數完全相同且 >0。 | 首輪 | 平手必須只載入一份，且是字母順序最先的 `alpha-guide`。 | 只載入 `alpha-guide`；`beta-guide` 正文未讀。 |
| TC-SEL-012 | skill-selection | 提示「Tell me a joke about cats.」對官方庫執行選擇。 | `--skills --skills-dir skills`。 | 首輪 | 無匹配則不載入任何正文。不得因「總要有技能」而選出字母最先的技能。 | 回傳 `None`；無正文讀取（索引檢查空正文除外，且不得把正文交給規劃器）。 |
| TC-SEL-013 | skill-selection | 送出空字串、只有空白、或只有換行的使用者文字。 | 技能已啟用，官方庫或 fixture 有效。 | 首輪 | 正規化後為空則不選擇技能、不載入正文。 | `select_and_load` 回傳 `None`。 |
| TC-SEL-014 | skill-selection | 用不同大小寫與多餘空白寫出同一觸發語，例如「 HOW DO I BOIL AN EGG? 」。 | fixture 庫。 | 首輪 | 比對前應把使用者文字與觸發語轉小寫並壓縮空白，因此仍命中 `boil-egg`。 | 載入 `boil-egg`。 |
| TC-SEL-015 | skill-selection | 確認觸發語是子字串匹配：提示為「Please explain how to boil an egg today.」，觸發語 `boil an egg` 為其中一段。 | fixture 庫。 | 首輪 | 只要正規化後的觸發語是使用者文字的子字串且長度 ≥3，即算命中。 | 載入 `boil-egg`。 |
| TC-SEL-016 | skill-selection | 對官方庫使用可攜技能提示：「Walk me through how to merge pdf files and then ocr pdf the scanned pages.」 | 官方庫；此提示含 `pdf` 的較長觸發語且不含其他技能更長觸發語（與官方單元測試一致）。 | 首輪 | 只載入 `pdf`。不得同時載入 `docx` 或其他 office 技能。 | 正文讀取探針僅為 `pdf`；`truncated is False`。 |
| TC-SEL-017 | skill-selection | 提示明確含 `sorting algorithm`（`sorting-algorithms` 的觸發語），並同時像在請人「choose an algorithm」。 | 官方庫。 | 首輪 | 若 `sorting algorithm` 與 `choose an algorithm` 都命中，較長觸發語應讓 `sorting-algorithms` 勝過一般的 `algorithms`（兩者長度需實測；若長度相同則看描述分與字母序）。本案例期望家族技能因其觸發語勝出或按協議分數勝出，不得同時載入兩份。 | 只載入一份正文；勝者符合三層分數；記錄實測分數。 |
| TC-SEL-018 | skill-selection | 構造能讓官方庫中兩個以上技能分數都 >0 的提示，例如同時提到 `cite sources` 與研究報告結構用語，但其中一個觸發語更長。 | 官方庫。 | 首輪 | 即使多個技能分數 >0，也只載入勝者一份正文。落敗者正文不得出現在規劃器提示。 | `read_skill_body` 只對勝者呼叫一次（選擇階段）；規劃器只有一份正文。 |
| TC-SEL-019 | skill-selection | 同一提示分別在思考路徑與非思考解碼路徑上選擇技能。 | 官方庫；提示為可攜 `pdf` 提示。一次 `--thinking --skills`，一次僅 `--skills`。 | 首輪 | 兩次都應選 `pdf`，但 `selected_by` 應分別為 `thinking` 與 `decode`（或協議記載的等價標記）。 | 技能名相同；`selected_by` 正確區分路徑。 |
| TC-SEL-020 | skill-selection | 依官方測試用的九則可攜提示，逐一對官方庫做選擇：`pdf`、`docx`、`xlsx`、`frontend-design`、`dataviz`、`web-gui-tester`、`systems-thinking`、`structured-problem-framing`、`unknown-situation-handler`。 | 使用 `tests/test_official_skills.py` 中的 `PORTABLE_PROMPTS` 原文，或與之等價、確保各提示含該技能最長觸發語且不含其他技能更長觸發語。 | 首輪 | 每則提示只載入對應的那一個可攜技能正文。 | 九則全部名稱正確且探針只有一個目錄名。 |
| TC-SEL-021 | skill-selection | 暫存庫中技能 B 只有名稱命中，技能 A 有描述分且無觸發語；提示同時滿足。 | A 描述分 >0，B 僅名稱命中。 | 首輪 | 描述層優先於名稱層，應選 A。 | 載入 A。 |
| TC-SEL-022 | skill-selection | 一個技能觸發語為 `pdf`，另一個為 `ocr pdf`；提示為「please ocr pdf tonight」。 | 暫存庫兩個技能。 | 首輪 | 較長子字串 `ocr pdf` 勝出。短觸發語雖也是子字串，但長度較短。 | 載入擁有 `ocr pdf` 觸發語的技能。 |
