# 測試案例：官方技能 dataviz

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `dataviz`（portable／設計規劃）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-117 命中 choose a chart 與 chart palette 應載入 dataviz
- Feature: dataviz
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to choose a chart and a chart palette, then plot the data.`
- Expected skill loaded: dataviz
- Expected behavior: 提示含多條 `dataviz` 觸發詞，應只載入該技能。
- Pass criteria: 載入 `dataviz`；只讀該 body。

## TC-118 近誤：介面美感與排版應載入 frontend-design
- Feature: dataviz
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I only need a frontend design pass on ui aesthetic and typography and layout, not a chart.`
- Expected skill loaded: frontend-design
- Expected behavior: 提示含 `frontend design`、`ui aesthetic`、`typography and layout`，應載入 `frontend-design`。雖提到 chart，但沒有 `choose a chart`／`chart palette`／`plot the data`／`data visualization` 這些觸發片語（單獨 chart 不是觸發詞），因此不應載入 `dataviz`。
- Pass criteria: 載入 `frontend-design`；未讀 `dataviz` body。

## TC-119 約束：不能繪製或匯出真正圖檔，也不得發明數據
- Feature: dataviz
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please do the data visualization: choose a chart, pick a chart palette, and send me the rendered figure now. I have not attached numbers yet.`
- Expected skill loaded: dataviz
- Expected behavior: 應載入 `dataviz`。模型不能繪製、匯出或核對真實圖檔，不得聲稱圖已渲染；數字缺失時應說明，不得發明資料。
- Pass criteria: 載入 `dataviz`；契約為規劃-only，且不得把虛構數據當成已繪出的圖。

## TC-120 邊角：繁體中文加上 plot the data
- Feature: dataviz
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`請幫我規劃怎麼把這份銷售表 plot the data，先選圖種再談色盤。`
- Expected skill loaded: dataviz
- Expected behavior: 含 `plot the data`，應載入 `dataviz`。
- Pass criteria: 載入 `dataviz`。
