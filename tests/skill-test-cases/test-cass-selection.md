# 測試案例：技能選取規則

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔驗證選取順序：觸發詞（較長命中優先），其次描述 distinctive 重疊，再次技能名稱；同分則取字母序最先的 name。一則提示最多載入一個 body。

## TC-031 較長觸發詞擊敗較短觸發詞且只載入勝者 body
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時庫含 `short-boil`（trigger: `boil`）與 `long-boil`（trigger: `boil an egg`）。使用者提示：`How do I boil an egg?`
- Expected skill loaded: long-boil
- Expected behavior: 選取先比觸發詞。較長命中觸發詞獲勝，只讀取 `long-boil` 的 body，不得讀取或拼接 `short-boil` 正文。
- Pass criteria: 載入名稱為 `long-boil`；body 讀取探測只看到該技能。

## TC-032 官方庫以最長命中觸發詞選取 pdf
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: pdf
- Expected behavior: 提示含 `merge pdf` 與 `ocr pdf` 等 `pdf` 觸發詞，且不含其他官方技能的更長觸發詞，應只載入 `pdf`。
- Pass criteria: 載入 `pdf`；只讀 `skills/pdf/SKILL.md` body。

## TC-033 無觸發詞但描述有足夠 distinctive 重疊時載入該技能
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時庫含 `timezone-format`（無 triggers，description 為 `Format timezone answers for clock questions.`）與 `other-topic`（trigger: `paint a fence`）。使用者提示：`Which timezone answers those clock questions?`
- Expected skill loaded: timezone-format
- Expected behavior: 選取在觸發詞之後使用描述重疊：至少兩個長度 ≥5 且非停用詞的描述詞以整詞出現在提示中。此提示應載入 `timezone-format`，不載入 `other-topic`。
- Pass criteria: 載入 `timezone-format`；只讀該 body。

## TC-034 僅技能名稱（連字號改空白）命中時可載入
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時庫含 `thinking-model` 的一份最小合法技能（可省略 triggers，description 使用與提示無足夠重疊的中性文字，例如 `Short helper notes.`），以及另一個不相關技能。使用者提示：`Please apply the thinking model notes to this outline.`
- Expected skill loaded: thinking-model
- Expected behavior: 名稱比對是第三順位：把 slug 的連字號換成空白後，若該片語出現在正規化提示中，名稱分為 1。在沒有觸發詞、描述分又為 0 時，應載入該名稱的技能。注意：不要使用官方庫做本案例，以免官方 `thinking-model` 的描述詞造成額外分數或與其他官方技能糾纏。
- Pass criteria: 載入 `thinking-model`；只讀該臨時 body。

## TC-035 觸發同分時載入字母序最先的 name
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時庫含 `zeta` 與 `alpha`，兩者 trigger 皆為 `shared phrase`。使用者提示：`Please use the shared phrase today.`
- Expected skill loaded: alpha
- Expected behavior: 最高分相同時只保留一個技能，且是字母序最先的 `name`。必須載入 `alpha`，不得載入 `zeta`，也不得同時載入兩個 body。
- Pass criteria: 載入 `alpha`；body 讀取探測只看到 `alpha`。

## TC-036 完全無命中則不載入任何 body
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Hello there, just testing a plain greeting sentence without skill terms.`（在非停止條件的純選取 API `select_and_load` 上執行；若走完整 thinking 路徑，短問候可能先被停止條件攔截，結論同樣是不載入。）
- Expected skill loaded: 無
- Expected behavior: 沒有觸發詞、不足的描述重疊、也沒有技能名片語時，選取結果為空，且不得讀取任何 `SKILL.md` body。
- Pass criteria: `select_and_load` 回傳 `None`；body 讀取次數為 0。

## TC-037 觸發比對忽略大小寫並正規化空白
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please MERGE   PDF   files for me.`
- Expected skill loaded: pdf
- Expected behavior: 提示會被折成小寫並把連續空白收成單空白，因此 `MERGE   PDF` 仍命中觸發詞 `merge pdf`，應載入 `pdf`。
- Pass criteria: 載入 `pdf`。

## TC-038 同一則提示只載入一個技能 body
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need algorithm design help, but specifically a fenwick tree for prefix sums.`
- Expected skill loaded: algorithms
- Expected behavior: 提示同時含 `algorithms` 的 `algorithm design`（長度 16）與 `advanced-data-structures` 的 `fenwick tree`（長度 12）。選取以最長命中觸發詞為先，因此只載入 `algorithms` 的一份 body，不得同時讀取或拼接 `advanced-data-structures`。
- Pass criteria: 只載入一個技能，名稱為 `algorithms`；不得把 `advanced-data-structures` 的 body 一併讀入。

## TC-039 描述重疊少於兩個合格詞時描述分為零
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時庫只有一個無 triggers 的技能，description 含多個合格詞，但使用者提示只重疊其中一個合格詞（例如 description 含 `timezone` 與 `answers` 與 `clock`，提示只有 `clock` 這一個合格詞）。使用者提示：`Tell me about clock.`
- Expected skill loaded: 無
- Expected behavior: 描述分只有在至少兩個合格詞命中時才非零。單一詞不得導致載入。名稱若未出現，結果應為「無」，且不讀 body。
- Pass criteria: 選取為空；沒有 body 被讀取。

## TC-040 觸發詞優先於描述重疊與名稱
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please do a placebo test on this already estimated policy effect.`
- Expected skill loaded: causal-refutation-and-sensitivity
- Expected behavior: 即使提示可能與其他因果技能的描述詞（例如 effect、policy）有重疊，命中的觸發詞 `placebo test` 應優先，載入 `causal-refutation-and-sensitivity`，只載入該 body。
- Pass criteria: 載入 `causal-refutation-and-sensitivity`。

## TC-041 空提示或只含空白時不選技能
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`     `（只含空白）。呼叫 `select_and_load`。
- Expected skill loaded: 無
- Expected behavior: 正規化後若為空字串，選取必須回傳 `None`，不得讀 body。
- Pass criteria: 結果為空；沒有 `SKILL.md` body 被讀取。

## TC-042 官方庫以最長觸發詞區分 portable 技能
- Feature: selection
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to design a distinctive interface with typography and layout.`
- Expected skill loaded: frontend-design
- Expected behavior: 此提示含 `typography and layout` 與 `distinctive interface`，不應因「介面」主題而載入 `dataviz` 或 `web-gui-tester`。只載入 `frontend-design`。
- Pass criteria: 載入 `frontend-design`；未讀其他 portable 技能 body。
