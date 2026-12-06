# 技能發現與索引（frontmatter）

- **功能代號：** `skill-discovery-and-index`
- **案例範圍：** `TC-IDX-001`–`TC-IDX-022`（共 22 則）
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑或 splice10 已經通過。
- **識別碼空間：** 本套全域唯一，前綴依功能區分；不使用 `AS-T-`，也不取代 `/workspace/as-test-plan.md` 的 1000 則。
- **語言：** 標題、任務、歷史與期望結果用繁體中文；旗標、路徑、skill slug 保持英文原樣。

本檔檢驗發現階段：索引只讀 frontmatter，不把整庫正文載入規劃器。每份 `SKILL.md` 必須有閉合 frontmatter；`name` 為小寫 kebab slug 且等於目錄名；`description` 必填；`triggers` 可選；`tool` 可選且僅限 `web_search`／`fetch_url`／`calculator`／`current_datetime`。隱藏目錄與 `__pycache__` 忽略。空正文、未閉合 frontmatter、名稱不符、未知工具、非 UTF-8、重複名稱，以及缺 `SKILL.md` 的子目錄，都會令索引失敗。

| ID | 功能 | 任務 | 前置條件 | 任務歷史 | 期望結果 | 通過準則 |
| --- | --- | --- | --- | --- | --- | --- |
| TC-IDX-001 | skill-discovery-and-index | 對倉庫根官方庫執行 `index_skills('skills')`（或等價發現 API）。 | PR #22 官方 50 份庫位於 `skills/`。技能已啟用僅為此索引檢查；不開啟 generator 訓練。 | 首輪 | 恰好索引 50 個技能；名稱唯一且按字母排序；集合包含 9 個可攜技能與壓縮後的推理／因果／演算法技能；不含 fixture 的 `boil-egg`、`hk-clock`、`small-sum`。 | 長度 50、無重複、排序正確、與官方 manifest 的 slug 集合一致。 |
| TC-IDX-002 | skill-discovery-and-index | 逐一核對官方庫每個技能的目錄名與 frontmatter `name`。 | 官方 `skills/<slug>/SKILL.md`。 | 首輪 | 每個 `name` 等於其父目錄 slug，且符合小寫 kebab（`^[a-z0-9]+(?:-[a-z0-9]+)*$`）。路徑必須是該庫的直接子目錄。 | 50 份全部 name＝目錄名；無例外。 |
| TC-IDX-003 | skill-discovery-and-index | 核對官方庫每份 frontmatter 都有非空 `description`。 | 官方庫。 | 首輪 | `description` 必填且空白無效。官方描述經空白正規化後長度不得超過協議上限（280 字元）。 | 50 份描述皆非空且 ≤280。 |
| TC-IDX-004 | skill-discovery-and-index | 在暫存庫寫一份缺 `description` 鍵（或描述為空字串）的 `SKILL.md`，然後索引。 | `--skills --skills-dir` 指向該暫存庫。不改官方庫、不寫權重。 | 首輪 | 索引必須失敗（`SkillError`，描述必填）。不得略過該檔繼續。 | 索引拋錯／行程在開啟 generator 檢查點前失敗。 |
| TC-IDX-005 | skill-discovery-and-index | 檢查官方庫的可選 `triggers` 清單（例如 `causal-command-reasoner` 含 `causal effect`、`does x cause y` 等）。 | 官方庫。 | 首輪 | `triggers` 可為字串清單。每則長度須在 3 至 80 字元；每份最多 12 則。官方庫應全部合法。 | 官方 50 份的 triggers 皆通過驗證；無超長或非字串項。 |
| TC-IDX-006 | skill-discovery-and-index | 在暫存庫建立一份只有 `name` 與 `description`、完全省略 `triggers` 與 `tool` 的合法技能，然後索引並用無關提示選擇。 | 合法最小 frontmatter；正文非空。 | 首輪 | 省略 `triggers` 合法，視為空清單。無觸發語時仍可用描述重疊或技能名匹配；皆無則不載入正文。 | 索引成功；`triggers` 為空；選擇行為符合三層規則。 |
| TC-IDX-007 | skill-discovery-and-index | 核對官方庫可選 `tool` 欄：僅 `deep-research-protocol` 設為 `web_search`，其餘 49 份省略。 | 官方庫。 | 首輪 | `tool` 可省略。若出現，必須是四個允許工具之一。官方庫不得為 office／瀏覽器技能填非法 `tool:`。 | 工具集合 ⊆ `{None, web_search}`；`web_search` 僅對應 `deep-research-protocol`。 |
| TC-IDX-008 | skill-discovery-and-index | 在暫存庫分別為 `fetch_url`、`calculator`、`current_datetime` 各寫一份合法 `tool:`，然後索引。 | 三份暫存技能；對照 fixture `hk-clock`（`current_datetime`）與 `small-sum`（`calculator`）。 | 首輪 | 四個允許工具皆可出現在 frontmatter。此欄只是提示，不取代工具路由。 | 三份（外加已知 fixture）索引成功；`tool` 值正確。 |
| TC-IDX-009 | skill-discovery-and-index | 在暫存庫把 `tool` 設為 `shell`、`browser`、`python` 或 `code_interpreter`，然後索引。 | 非法工具名；其餘 frontmatter 合法。 | 首輪 | 未知工具必須令索引失敗（`unknown tool`）。不得默許瀏覽器或程式碼執行工具。 | 每個非法值都使 `index_skills` 失敗。 |
| TC-IDX-010 | skill-discovery-and-index | 在合法庫旁加入隱藏目錄 `.hidden-skill/`（內含看似完整的 `SKILL.md`），再索引。 | 另有至少一份可見的合法技能，以免空庫。 | 首輪 | 名稱以 `.` 開頭的目錄必須忽略，即使內有 `SKILL.md`。不得因隱藏目錄缺檔或格式錯而失敗。 | 索引只含可見技能；隱藏正文未被讀入選擇池。 |
| TC-IDX-011 | skill-discovery-and-index | 在合法庫中放入 `__pycache__/` 目錄（可不含 `SKILL.md`），再索引。 | 另有合法技能。 | 首輪 | `__pycache__` 必須忽略，不得被當成缺 `SKILL.md` 的失敗子目錄。 | 索引成功且不含 `__pycache__`。 |
| TC-IDX-012 | skill-discovery-and-index | 寫一份 frontmatter 合法但正文只含空白（或閉合 `---` 後無內容）的 `SKILL.md`，然後索引。 | 暫存庫單份空正文技能。 | 首輪 | 空正文必須失敗（`empty body`）。索引在發現階段就要拒絕，不得等到選擇時才爆。 | `index_skills` 失敗，錯誤指出空正文。 |
| TC-IDX-013 | skill-discovery-and-index | 寫一份以 `---` 開頭但沒有第二道閉合 `---` 的檔案，然後索引。 | 未閉合 frontmatter。 | 首輪 | 必須失敗（`frontmatter is not closed`）。 | 索引失敗，錯誤符合未閉合 frontmatter。 |
| TC-IDX-014 | skill-discovery-and-index | 寫一份完全沒有 frontmatter（例如純 Markdown 標題與段落）的 `SKILL.md`，然後索引。 | 檔名正確但缺 `---` 開頭。 | 首輪 | 必須失敗（`missing frontmatter`）。 | 索引失敗。 |
| TC-IDX-015 | skill-discovery-and-index | 目錄名為 `pdf`，但 frontmatter `name: docx`，然後索引。 | 名稱與目錄不符。 | 首輪 | 必須失敗（`name does not match the directory`）。 | 索引失敗，不得把該檔當成 `docx` 或 `pdf` 收進索引。 |
| TC-IDX-016 | skill-discovery-and-index | 把 `SKILL.md` 寫成非 UTF-8 位元組（例如 `\xff\xfe` 開頭），然後索引。 | 非法編碼檔。 | 首輪 | 必須失敗（`not utf-8`）。不得用替換字元默默讀過。 | 索引失敗，指出非 UTF-8。 |
| TC-IDX-017 | skill-discovery-and-index | 在同一庫放入根層 `SKILL.md` 與子目錄 `same-name/SKILL.md`，兩者 `name: same-name`，然後索引。 | 重複名稱（根檔加同名資料夾）。 | 首輪 | 必須失敗（`duplicate name`）。 | 索引失敗；不得任意挑一份繼續。 |
| TC-IDX-018 | skill-discovery-and-index | 建立可見子目錄 `orphan/` 但不放 `SKILL.md`，庫內另有一份合法技能，然後索引。 | 非隱藏子目錄缺檔。 | 首輪 | 必須失敗（`missing SKILL.md`）。不得只索引合法那份而忽略缺檔目錄。 | 索引失敗，路徑指向缺檔的 `orphan/SKILL.md`。 |
| TC-IDX-019 | skill-discovery-and-index | 指向一個存在但完全沒有 `SKILL.md`（也沒有合法子技能）的空目錄並索引。 | 空目錄。 | 首輪 | 必須失敗（`skills directory has no SKILL.md`）。 | 索引失敗。 |
| TC-IDX-020 | skill-discovery-and-index | 對官方庫做索引，並以探針監視 `read_skill_body`：索引過程是否把 50 份正文載入記憶體供規劃器使用。 | 官方庫；探針或等價紀錄。協議允許發現階段檢查正文非空，但索引回傳的是 frontmatter 中繼資料。 | 首輪 | 索引結果為 `SkillMeta` 清單（name／description／triggers／tool／path），不回傳正文。之後只有選中的那一份才把正文交給規劃器。 | 索引 API 不回傳 body 欄；規劃器提示在選擇前不得含任何完整技能正文。 |
| TC-IDX-021 | skill-discovery-and-index | 分別用非法 `name` 寫暫存技能：`Pdf`（大寫）、`pdf_tool`（底線）、`pdf skill`（空白）、空字串，然後索引。 | 其餘欄位看似合法。 | 首輪 | `name` 必須是小寫 kebab slug，否則失敗（`name must be a lowercase slug`）。 | 四種非法名稱皆使索引失敗。 |
| TC-IDX-022 | skill-discovery-and-index | 分別測試：描述長於 280 字元；`triggers` 不是清單；超過 12 則觸發語；單則觸發語短於 3 或長於 80 字元；frontmatter 超過 4096 字元。 | 各用獨立暫存庫，避免一次失敗掩蓋其他規則。 | 首輪 | 上述每一項都必須使該庫索引失敗。合法官方庫不得觸犯這些上限。 | 五類無效輸入各自失敗；官方庫索引仍成功。 |
