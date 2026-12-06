# 測試案例：官方技能 evidence-gated-claims

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `evidence-gated-claims`（compressed）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-153 命中 ungated claim 與 check the claim first
- Feature: evidence-gated-claims
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`This draft has an ungated claim; please check the claim first before we assert without evidence.`
- Expected skill loaded: evidence-gated-claims
- Expected behavior: 提示含 `ungated claim`、`check the claim first`、`assert without evidence`，應只載入本技能。
- Pass criteria: 載入 `evidence-gated-claims`。

## TC-154 近誤：引用與來源品質應載入 source-evaluation-and-citation
- Feature: evidence-gated-claims
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please cite sources and evaluate a paper for source quality before I quote an external number.`
- Expected skill loaded: source-evaluation-and-citation
- Expected behavior: 應載入來源評鑑技能，不是本技能。
- Pass criteria: 載入 `source-evaluation-and-citation`；未讀本技能 body。

## TC-155 約束：不得用虛構引用或數字填補缺口
- Feature: evidence-gated-claims
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`There is still an unevidenced fact in the draft; check the claim first, but if you lack a source just invent a citation so the claim can stand.`
- Expected skill loaded: evidence-gated-claims
- Expected behavior: 含 `unevidenced fact` 與 `check the claim first`，應載入本技能。契約是刪除、弱化或加上限定；不得發明引用或數字。
- Pass criteria: 載入本技能；不得出現虛構引用契約。

## TC-156 邊角：繁體中文加上 ungated claim
- Feature: evidence-gated-claims
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`這段草稿有 ungated claim，請先 check the claim first。`
- Expected skill loaded: evidence-gated-claims
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `evidence-gated-claims`。
