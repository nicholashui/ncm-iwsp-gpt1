# 測試案例：正文載入、1500 字元上限與 generator 隔離

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔驗證只載入一份 body、1500 字元／UTF-8 cap、planner 與 generator 的隔離，以及技能文字不得寫入 residual codes 或權重。

## TC-043 命中後只載入一個 SKILL.md body
- Feature: body-loading-and-cap
- Preconditions: 已啟用 `--skills`；技能庫為單元測試用的 `tests/fixtures/skills/`（`boil-egg`、`hk-clock`、`small-sum`），不是官方 50 項套件。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`How do I boil an egg?`；在 `read_skill_body` 上安裝讀取探測。
- Expected skill loaded: boil-egg
- Expected behavior: 只讀取 `boil-egg` 的 body。該 body 必須出現在載入結果中，且不得含 `hk-clock` 或 `small-sum` 的正文標記。
- Pass criteria: 探測到的讀取清單恰為 `[boil-egg]`；載入 body 只屬於該技能。

## TC-044 官方 50 項正文 UTF-8 長度不超過 1500 且載入不截斷
- Feature: body-loading-and-cap
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 對官方庫每個 `SKILL.md` 計算關閉 frontmatter 之後、去掉開頭換行的正文 `len(body.encode("utf-8"))`，並對一個會命中的提示呼叫 `select_and_load`（例如 pdf 的官方 portable 提示）。
- Expected skill loaded: pdf
- Expected behavior: 官方套件宣告 min 538、max 1498 UTF-8 位元組，cap 為 1500。官方項載入時 `truncated` 應為 false。程式的字元 cap 為 `MAX_SKILL_BODY_CHARS = 1500`；planner 約 2048 token 的視窗只接受被 cap 後的一份正文。
- Pass criteria: 50 項皆 ≤1500 UTF-8 位元組；抽樣載入 `pdf` 時 `truncated is False`，body 等於檔案正文。

## TC-045 超過 1500 字元的 body 會被截斷
- Feature: body-loading-and-cap
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時庫技能 `long-note` 的 body 以 `HEAD_SKILL` 開頭，中間大量填充，結尾為 `TAIL_NOT_IN_CONTEXT`，總字元數 > 1500。使用者提示：`Show the long note`（trigger 設為 `long note`）。
- Expected skill loaded: long-note
- Expected behavior: 載入結果 `truncated is True`，正文以省略標記 `…` 結尾，長度受 cap 約束（實作為保留前 1500 字元並加上 `\n…`）。
- Pass criteria: `truncated is True`；長度不超過 cap 規則；結尾含省略標記。

## TC-046 截斷保留開頭、不含被切掉的結尾
- Feature: body-loading-and-cap
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 沿用 TC-045 的 `long-note` 庫與提示：`Show the long note`。
- Expected skill loaded: long-note
- Expected behavior: 載入 body 必須仍含 `HEAD_SKILL`，且不得含 `TAIL_NOT_IN_CONTEXT`。
- Pass criteria: 開頭標記存在，結尾標記不存在。

## TC-047 被 cap 的正文進入 planner 提示而非 residual 文本
- Feature: body-loading-and-cap
- Preconditions: 已啟用 `--skills`；技能庫為單元測試用的 `tests/fixtures/skills/`（`boil-egg`、`hk-clock`、`small-sum`），不是官方 50 項套件。本案例為規格，不是已跑過的生成結果。
- Input: 以 `How do I boil an egg?` 載入技能後，呼叫 `planner_messages`／`build_planner_prompt`，並把 skill_text 設為該 body。
- Expected skill loaded: boil-egg
- Expected behavior: planner 提示必須含 `boil-egg` 正文（測試 fixture 中的 body 標記），不得含其他技能正文。技能文字是 planner 上下文，不得寫入 residual VQ codes。
- Pass criteria: planner 提示含該 body 標記、不含其他技能標記；沒有對權重或 residual 的寫入。

## TC-048 512-token generator 不接收技能 body
- Feature: body-loading-and-cap
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to merge pdf files and then ocr pdf the scanned pages.` 在 `--skills` 開啟下走 decode 或 thinking 路徑（若 checkpoint 不齊備，只驗證組裝後的 generator 輸入契約／單元測試等價物）。
- Expected skill loaded: pdf
- Expected behavior: 技能正文可進入約 2048-token 的 planner 提示，但 512-token generator 視窗不得被填入該 `SKILL.md` body。可見回覆字串也不得把 skill body 整段複製進去。
- Pass criteria: 組裝結果中 generator 輸入不含 skill body；visible 不含該正文。

## TC-049 技能文字不寫入凍結權重或 generator SFT／LoRA
- Feature: body-loading-and-cap
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 檢查 `ncm_iwsp_gpt1/skills.py` 源碼，並在載入一個技能（例如 fixture `boil-egg`）前後對測試用權重檔做雜湊對照（若測試以暫存檔模擬 generator 權重）。
- Expected skill loaded: 無
- Expected behavior: 技能模組不得包含 `write_weights`、`torch.save`、`.backward(` 或 `predict_level0 = True`。載入技能不得改寫凍結權重或 generator SFT／LoRA。
- Pass criteria: 源碼不含禁用語；權重雜湊不變。

## TC-050 未命中時不載入任何 body
- Feature: body-loading-and-cap
- Preconditions: 已啟用 `--skills`；技能庫為單元測試用的 `tests/fixtures/skills/`（`boil-egg`、`hk-clock`、`small-sum`），不是官方 50 項套件。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Hello there`；對 `read_skill_body` 安裝探測後呼叫 `select_and_load`。
- Expected skill loaded: 無
- Expected behavior: 無命中則不讀任何 body。
- Pass criteria: 回傳 `None`；探測清單為空。

## TC-051 官方套件 body 大小落在已記錄的 min／max 區間
- Feature: body-loading-and-cap
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 對 `/workspace/ncm-n02-skills-migration/skills/`（或 repo-root `skills/`）每份正文計算 UTF-8 位元組長度，並對照 `counts.txt`／manifest。
- Expected skill loaded: 無
- Expected behavior: 最小應為 538、最大應為 1498，全部 ≤1500。本案例不涉及選取。
- Pass criteria: 統計與 manifest／counts 一致，且全部不超过 cap。

## TC-052 planner extra 把 skill 放在 skill_text 而非 composed_body
- Feature: body-loading-and-cap
- Preconditions: 已同時啟用 `--thinking` 與 `--skills`；技能庫為 `tests/fixtures/skills/`，不是官方套件。選取應在 thinking 路徑、concept 階段展開之後進行。本案例為規格。
- Input: 使用者提示：`What is 2 + 2?`（fixture 會命中 `small-sum`，thinking 路徑亦可能路由 calculator）。檢查 `planner_extra_from_turn`／`planner_extra_from_tool`。
- Expected skill loaded: small-sum
- Expected behavior: 技能正文應出現在 `skill_text`，不得複製進 `composed_body` 或 `evidence_text`，也不得出現在可見回覆。
- Pass criteria: `skill_text` 含該 body 標記；`composed_body`、`evidence_text` 與 visible 都不含該標記。
