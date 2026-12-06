# 測試案例：官方技能 signal-algorithms

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `signal-algorithms`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-289 命中 digital signal processing 與 filter design overview
- Feature: signal-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Give me a digital signal processing overview for speech coding and digital video coding, including a filter design overview.`
- Expected skill loaded: signal-algorithms
- Expected behavior: 提示含 `digital signal processing`、`speech coding`、`digital video coding`、`filter design overview`，應只載入本技能。
- Pass criteria: 載入 `signal-algorithms`。

## TC-290 近誤：經典電腦視覺應載入 computer-vision-algorithms
- Feature: signal-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please plan a classical computer vision vision pipeline with feature matching and geometric estimation.`
- Expected skill loaded: computer-vision-algorithms
- Expected behavior: 應載入視覺算法技能，不是訊號／編碼概覽技能。
- Pass criteria: 載入 `computer-vision-algorithms`；未讀本技能 body。

## TC-291 約束：不能跑 codec 或量測即時訊號，不得發明 SNR
- Feature: signal-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Run a speech coding codec now, measure the live signal, and invent SNR and bitrate numbers in this digital signal processing memo.`
- Expected skill loaded: signal-algorithms
- Expected behavior: 含 `speech coding` 與 `digital signal processing`，應載入本技能。契約：依訊號類型與誤差／位元率約束選擇方法；模型不能跑 codec 或量測即時訊號，不得發明測得的 SNR 或位元率。
- Pass criteria: 載入本技能；不得發明 SNR／位元率或聲稱已跑 codec。

## TC-292 邊角：繁體中文加上 speech coding
- Feature: signal-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`語音壓縮請從 speech coding 談起，也給一個 filter design overview。`
- Expected skill loaded: signal-algorithms
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `signal-algorithms`。
