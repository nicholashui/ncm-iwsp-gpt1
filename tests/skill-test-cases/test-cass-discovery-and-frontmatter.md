# 測試案例：發現與 frontmatter 校驗

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔驗證發現階段只讀 frontmatter、官方庫 metadata 契約，以及 name／description／triggers／tool 規則。

## TC-021 索引只讀 frontmatter、不載入 body
- Feature: discovery-and-frontmatter
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 對官方 `skills/` 呼叫 `index_skills`，並在測試中把 `read_skill_body` 換成若被呼叫就失敗的探測。
- Expected skill loaded: 無
- Expected behavior: 發現階段只掃描各 `SKILL.md` 的閉合 YAML frontmatter（以及確認 body 非空的檢查，但不把 body 全文留給選取結果）。索引過程不得把任何技能 body 提供給 planner 或 generator。
- Pass criteria: 索引成功得到 50 筆 metadata；body 探測若僅針對「把 body 載入為選取結果」則不被觸發，或僅存在非空檢查而不把正文交給生成器。選取尚未發生，故 Expected skill 為「無」。

## TC-022 官方庫索引為 50 個唯一小寫 slug 且按名稱排序
- Feature: discovery-and-frontmatter
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 呼叫 `index_skills(Path("skills"))` 並收集 `name`。
- Expected skill loaded: 無
- Expected behavior: 必須剛好 50 項、名稱唯一、等於其所在目錄 slug、依字母排序。必須包含 9 個 portable slug；不得包含測試 fixture 的 `boil-egg`、`hk-clock`、`small-sum`。
- Pass criteria: 數量、唯一性、排序與名稱／目錄一致性全部成立。

## TC-023 每份 SKILL.md 必須有閉合的 --- YAML
- Feature: discovery-and-frontmatter
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 讀取官方庫每一個 `skills/<slug>/SKILL.md` 的開頭與 frontmatter 分隔。
- Expected skill loaded: 無
- Expected behavior: 每個檔案必須以 `---` 開頭，且有第二道 `---` 關閉 frontmatter，其後有非空正文。未閉合者不得被當成合法庫。
- Pass criteria: 50 份皆通過閉合 frontmatter 與非空 body 檢查。

## TC-024 description 為必填
- Feature: discovery-and-frontmatter
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 確認官方 50 項皆有非空 `description`；另用臨時庫寫一份缺 `description` 的 `SKILL.md` 並呼叫 `index_skills`。
- Expected skill loaded: 無
- Expected behavior: 官方項皆有 description。缺 description 的臨時庫必須在開 checkpoint 前以 `SkillError`（description is required）失敗。
- Pass criteria: 官方庫通過；缺 description 的庫索引失敗。

## TC-025 triggers 可選；官方 50 項皆有且無完全相同觸發字串衝突
- Feature: discovery-and-frontmatter
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 收集官方 50 項 frontmatter 的 `triggers` 清單，檢查字串集合是否有跨技能完全相同的觸發語。
- Expected skill loaded: 無
- Expected behavior: `triggers` 可省略；若出現必須是字串清單。遷移紀錄與單元測試要求：這 50 項之間沒有 exact-string 觸發衝突。本套件應重述並核對此事實。
- Pass criteria: 無兩個不同技能共享同一條完全相同的 trigger 字串；每項 trigger 長度合法（不少於 3 個字元）。

## TC-026 tool 僅能為四個允許值；官方只有 deep-research-protocol 設定
- Feature: discovery-and-frontmatter
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 讀取官方 50 項的 `tool` 欄位。
- Expected skill loaded: 無
- Expected behavior: `tool` 可省略。若出現，只能是 `web_search`、`fetch_url`、`calculator`、`current_datetime` 之一。官方庫中只有 `deep-research-protocol` 設 `tool: web_search`；其餘 49 項（含全部 office／GUI 技能）沒有 `tool` 欄位。該提示不取代工具路由。
- Pass criteria: 工具集合 ⊆ {None, web_search}；`web_search` 僅對應 `deep-research-protocol`；49 項為 None。

## TC-027 name 必須是小寫 slug 且與目錄名相符
- Feature: discovery-and-frontmatter
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 核對官方 50 項 `name ==` 目錄名，並符合小寫 slug 規則；另用臨時庫把目錄叫 `pdf` 但 name 寫成 `PDF` 或 `other`。
- Expected skill loaded: 無
- Expected behavior: 官方項全部相符。不符者 `index_skills` 必須失敗（name does not match 或 name must be a lowercase slug），且發生在開 checkpoint 之前。
- Pass criteria: 官方庫通過；不符的臨時庫索引失敗。

## TC-028 空 body 使庫無效
- Feature: discovery-and-frontmatter
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 臨時庫中建立合法 frontmatter 但關閉 `---` 之後沒有可見正文的 `SKILL.md`，呼叫 `index_skills`。
- Expected skill loaded: 無
- Expected behavior: 必須以 `SkillError`（empty body）失敗，不得把空技能交給選取或 planner。
- Pass criteria: 索引失敗；沒有 checkpoint 被開啟。

## TC-029 發現階段不把技能正文送進 generator
- Feature: discovery-and-frontmatter
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 只執行 `index_skills(官方目錄)`，不呼叫 `select_and_load`，也不啟動 decode／thinking 生成。
- Expected skill loaded: 無
- Expected behavior: 512-token generator 不得接收任何 `SKILL.md` body。發現只為選取準備 frontmatter。`predict_level0` 仍為 false。
- Pass criteria: 沒有生成步驟被呼叫；沒有技能正文進入 generator 視窗。

## TC-030 索引時忽略隱藏目錄與 __pycache__
- Feature: discovery-and-frontmatter
- Preconditions: 已啟用 `--skills`；技能庫為本案例所述的臨時測試目錄（非官方 50 項）。無效庫必須在開啟 generator checkpoint 之前失敗。本案例為規格。
- Input: 在一個另外含 1 個合法技能的臨時庫中，加入 `.hidden/SKILL.md`（可故意寫成無效）與 `__pycache__/`。呼叫 `index_skills`。
- Expected skill loaded: 無
- Expected behavior: 名稱以 `.` 開頭的目錄與 `__pycache__` 必須被忽略。不得因隱藏目錄缺少合法 `SKILL.md` 而把整個庫判無效。索引結果只含可見的合法技能。
- Pass criteria: 索引成功且不含隱藏目錄中的名稱；無效的隱藏檔未被讀成失敗原因。
