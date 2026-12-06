# 測試案例：無效技能庫

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔驗證缺失目錄、缺失 SKILL.md、不良 frontmatter、非法 tool、非 UTF-8、重複名稱等必須在開啟 generator checkpoint 之前失敗；隱藏目錄則被忽略。

## TC-079 技能目錄不存在則在開 checkpoint 前失敗
- Feature: invalid-library
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 等價於 `execute(parser.parse_args(REQUIRED + ["--skills", "--skills-dir", str(missing_dir)]))`，並把 `load_planner` 換成若被呼叫就失敗的探測。
- Expected skill loaded: 無
- Expected behavior: 必須回傳退出碼 2，且不得載入 planner 或開啟 generator checkpoint。
- Pass criteria: 退出碼 2；planner 探測不被呼叫。

## TC-080 目錄存在但沒有任何 SKILL.md 則失敗
- Feature: invalid-library
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 建立空目錄（沒有根層或子目錄 `SKILL.md`），以 `--skills --skills-dir` 指向它並執行。
- Expected skill loaded: 無
- Expected behavior: 必須以技能目錄無效失敗（skills directory has no SKILL.md），發生在開 checkpoint 之前，退出碼 2。
- Pass criteria: 退出碼 2；未開啟 generator checkpoint。

## TC-081 子目錄缺少 SKILL.md 則失敗
- Feature: invalid-library
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時庫含合法技能 `ok/`，另有子目錄 `broken/` 沒有 `SKILL.md`。執行索引或 `--skills` 啟動。
- Expected skill loaded: 無
- Expected behavior: 必須失敗（missing SKILL.md），不得只索引部分技能後繼續生成。
- Pass criteria: 索引或 execute 失敗；退出碼 2（若走 execute）；未開 checkpoint。

## TC-082 frontmatter 未閉合或缺失則失敗
- Feature: invalid-library
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 子目錄 `nope/SKILL.md` 內容為 `not a skill\n`（沒有閉合 `---`）。`--skills --skills-dir` 指向該庫並 `execute`。
- Expected skill loaded: 無
- Expected behavior: 必須在開 checkpoint 前失敗，退出碼 2。
- Pass criteria: 退出碼 2；planner／generator 探測不被呼叫。

## TC-083 name 與目錄不符則失敗
- Feature: invalid-library
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 目錄名為 `one-name`，frontmatter 的 `name: other-name`，其餘欄位合法。呼叫 `index_skills`。
- Expected skill loaded: 無
- Expected behavior: 必須拋出 `SkillError`（name does not match the directory），不得開 checkpoint。
- Pass criteria: 索引失敗；沒有生成步驟。

## TC-084 非法 tool 值則失敗
- Feature: invalid-library
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時技能設定 `tool: shell`（或不在允許清單中的任何值）。呼叫 `index_skills`。
- Expected skill loaded: 無
- Expected behavior: 必須拋出 `SkillError`（unknown tool）。允許值只有 `web_search`、`fetch_url`、`calculator`、`current_datetime`。
- Pass criteria: 索引失敗；未開 checkpoint。

## TC-085 非 UTF-8 的 SKILL.md 則失敗
- Feature: invalid-library
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時 `SKILL.md` 寫入無法以 UTF-8 解碼的位元組（例如 `\xff\xfe not text`）。呼叫 `index_skills`。
- Expected skill loaded: 無
- Expected behavior: 必須拋出 `SkillError`（not utf-8），發生在開 checkpoint 之前。
- Pass criteria: 索引失敗。

## TC-086 隱藏目錄被忽略而不使合法庫失敗
- Feature: invalid-library
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 合法臨時庫另含 `.hidden/`（其中 `SKILL.md` 可故意無效或缺失）。呼叫 `index_skills`。
- Expected skill loaded: 無
- Expected behavior: 隱藏目錄必須忽略。庫仍然有效，索引只含可見合法技能。此案例與 TC-030 互補，重點是「無效隱藏目錄不得把合法庫打成無效」。
- Pass criteria: 索引成功；結果不含隱藏目錄中的技能名。

## TC-087 重複技能名稱則失敗
- Feature: invalid-library
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 在庫根目錄放一份 `SKILL.md`，又在子目錄 `same-name/SKILL.md` 使用相同 `name: same-name`。呼叫 `index_skills`。
- Expected skill loaded: 無
- Expected behavior: 必須拋出 `SkillError`（duplicate）。
- Pass criteria: 索引失敗。

## TC-088 無效庫失敗時測試權重雜湊不變且未載入 planner
- Feature: invalid-library
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 準備一個暫存 generator 權重檔並記錄雜湊。以缺失目錄或損壞庫執行 `--skills` 的 `execute`，並探測 `load_planner`。
- Expected skill loaded: 無
- Expected behavior: 退出碼 2；planner 探測不被呼叫；權重檔雜湊與執行前相同。技能預覽不得寫入凍結權重。
- Pass criteria: 退出碼 2；雜湊不變；未載入 planner。
