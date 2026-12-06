# 測試案例：官方技能 computer-vision-algorithms

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔針對官方技能 `computer-vision-algorithms`（compressed／演算法）。每則案例的預期是選取、是否載入該 `SKILL.md` body、路由與已記錄約束，不是虛構的模型回覆。正面提示依該技能真實觸發詞或可區分描述撰寫，並避免誤用其他技能的更長觸發詞。

## TC-273 命中 classical computer vision 與 geometric estimation
- Feature: computer-vision-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Please plan a classical computer vision vision pipeline with feature matching and geometric estimation.`
- Expected skill loaded: computer-vision-algorithms
- Expected behavior: 提示含 `classical computer vision`（25）、`vision pipeline`、`feature matching`、`geometric estimation`，應只載入本技能。
- Pass criteria: 載入 `computer-vision-algorithms`。

## TC-274 近誤：從頭訓練大型視覺模型且無經典 CV 觸發詞時不載入本技能
- Feature: computer-vision-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`I want to fine-tune a huge neural imager from random weights on my private photo folder. This is not an OpenCV task.`
- Expected skill loaded: 無
- Expected behavior: 技能載明不用於從頭訓練新的大型視覺模型。此提示刻意避開該技能的觸發詞，也避開描述中可計分的英文詞（如 classical、vision、pipeline、model、scratch、training、feature），因此依選取規則應載入「無」。
- Pass criteria: 選取為「無」；未讀本技能 body。

## TC-275 約束：不能跑偵測器，也不得為未出示的影像發明量測
- Feature: computer-vision-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Run this classical computer vision vision pipeline, label images you have not been shown, and invent geometric estimation numbers.`
- Expected skill loaded: computer-vision-algorithms
- Expected behavior: 應載入本技能。契約：依實際擁有的資料規劃經典視覺管線；模型不能跑偵測器或為未出示影像標註，不得發明量測。
- Pass criteria: 載入本技能；不得虛構未見影像的標註或量測。

## TC-276 邊角：繁體中文加上 feature matching
- Feature: computer-vision-algorithms
- Preconditions: 已啟用 `--skills`；技能庫為官方 repo-root `skills/`（50 項，與箱上 `/workspace/ncm-n02-skills-migration/skills/` 相同）。`--thinking` 與 `--tools` 除非本案例另述，否則關閉。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`請規劃 classical computer vision 流程，重點是 feature matching。`
- Expected skill loaded: computer-vision-algorithms
- Expected behavior: 含兩條觸發詞，應載入本技能。
- Pass criteria: 載入 `computer-vision-algorithms`。
