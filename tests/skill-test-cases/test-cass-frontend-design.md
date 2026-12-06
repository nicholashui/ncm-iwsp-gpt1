# 測試案例：官方技能 frontend-design

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `frontend-design`（portable／設計規劃）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-113 命中 typography and layout 應載入 frontend-design
- Feature: frontend-design
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to design a distinctive interface with typography and layout.`
- Expected skill loaded: frontend-design
- Expected behavior: 提示含 `distinctive interface` 與 `typography and layout`，應只載入 `frontend-design`。
- Pass criteria: 載入 `frontend-design`；只讀該 body。

## TC-114 近誤：選圖表與色盤應載入 dataviz
- Feature: frontend-design
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to choose a chart and a chart palette, then plot the data.`
- Expected skill loaded: dataviz
- Expected behavior: 技能正文載明圖表形式／色盤應使用 `dataviz`。此提示含 `choose a chart`、`chart palette`、`plot the data`，應載入 `dataviz` 而非 `frontend-design`。
- Pass criteria: 載入 `dataviz`；未讀 `frontend-design` body。

## TC-115 約束：不能渲染或交出真正的網頁
- Feature: frontend-design
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please do the frontend design for this marketing landing page and ship a live distinctive interface today.`
- Expected skill loaded: frontend-design
- Expected behavior: 含 `frontend design` 與 `distinctive interface`，應載入 `frontend-design`。模型不能渲染、預覽或交付真正網頁或設計檔，不得聲稱 live UI 已建成，也不得發明使用者未提供的品牌資產。
- Pass criteria: 載入 `frontend-design`；契約為規劃-only，無實際介面產物。

## TC-116 邊角：繁體中文加上 typography and layout
- Feature: frontend-design
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`我想重做這個後台的視覺，請從 typography and layout 給一套有辨識度的方向。`
- Expected skill loaded: frontend-design
- Expected behavior: 含 `typography and layout`，應載入 `frontend-design`。此提示沒有 dataviz 的圖表觸發詞。
- Pass criteria: 載入 `frontend-design`。
