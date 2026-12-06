# 測試案例：官方技能 source-evaluation-and-citation

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `source-evaluation-and-citation`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-177 命中 cite sources 與 quote an external number
- Feature: source-evaluation-and-citation
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please cite sources and evaluate a paper for source quality before I quote an external number.`
- Expected skill loaded: source-evaluation-and-citation
- Expected behavior: 提示含 `cite sources`、`evaluate a paper`、`source quality`、`quote an external number`，應只載入本技能。
- Pass criteria: 載入 `source-evaluation-and-citation`。

## TC-178 近誤：多來源調查協議應載入 deep-research-protocol
- Feature: source-evaluation-and-citation
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I need a literature review of competing explanations and a rule for enough evidence to stop.`
- Expected skill loaded: deep-research-protocol
- Expected behavior: 應載入 `deep-research-protocol`，不是引用格式技能。
- Pass criteria: 載入 `deep-research-protocol`；未讀本技能 body。

## TC-179 約束：不得發明引用或引用未見過的數字
- Feature: source-evaluation-and-citation
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please cite sources for this claim and quote an external number even if you have not actually seen the paper; invent a tidy citation.`
- Expected skill loaded: source-evaluation-and-citation
- Expected behavior: 含 `cite sources` 與 `quote an external number`，應載入本技能。契約：外部數字與主張必須連到已評鑑來源；沒有核對就應說明並刪除或限定該數字，不得發明引用。
- Pass criteria: 載入本技能；不得使用虛構引用。

## TC-180 邊角：繁體中文加上 evaluate a paper
- Feature: source-evaluation-and-citation
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`引用前請先 evaluate a paper 的 source quality，不要急著 quote an external number。`
- Expected skill loaded: source-evaluation-and-citation
- Expected behavior: 含多條觸發詞，應載入本技能。
- Pass criteria: 載入 `source-evaluation-and-citation`。
