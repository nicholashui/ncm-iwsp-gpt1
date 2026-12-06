# 測試案例：官方 0.1 聊天維持不變

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔驗證官方 0.1 聊天、`MODEL_NAME`、溫度 0、`predict_level0`、splice10 與權重不因技能預覽而改變。

## TC-089 official_chat.sh 維持溫度 0 且不含技能旗標
- Feature: official-01-chat-unchanged
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 讀取 `scripts/official_chat.sh` 全文。
- Expected skill loaded: 無
- Expected behavior: 檔案必須含 `--temperature 0`，且不含 `--skills`、`--thinking`、`--tools`。這是官方 0.1 聊天契約。
- Pass criteria: 文本檢查全部通過。

## TC-090 MODEL_NAME 維持 Model N 0.1
- Feature: official-01-chat-unchanged
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 讀取 `ncm_iwsp_gpt1.MODEL_NAME`。
- Expected skill loaded: 無
- Expected behavior: 必須仍為 `Model N 0.1`。技能預覽不是把 0.1 發行改名。
- Pass criteria: 常數值正確。

## TC-091 predict_level0 維持 false
- Feature: official-01-chat-unchanged
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 載入 `configs/target_phase3.yaml`，讀取 `generator.predict_level0`。
- Expected skill loaded: 無
- Expected behavior: 必須為 false。技能正文不是靠打開 `predict_level0` 寫進 residual。
- Pass criteria: 值為 false。

## TC-092 技能模組不寫入權重或做反向傳播
- Feature: official-01-chat-unchanged
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 讀取 `ncm_iwsp_gpt1/skills.py` 源碼，搜尋 `write_weights`、`torch.save`、`.backward(`、`predict_level0 = True`。
- Expected skill loaded: 無
- Expected behavior: 上述禁用語不得出現。官方 0.1、splice10 與權重不被技能預覽改動。
- Pass criteria: 源碼檢查通過。

## TC-093 official-chat CLI 預設關閉技能且溫度為 0
- Feature: official-01-chat-unchanged
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 解析 `official-chat` 加上必填參數、不加可選預覽旗標。
- Expected skill loaded: 無
- Expected behavior: `skills is False`、`temperature == 0.0`、`thinking is False`、`tools is False`。
- Pass criteria: 預設全部成立。

## TC-094 官方 0.1 聊天對技能觸發提示仍不讀庫
- Feature: official-01-chat-unchanged
- Preconditions: 走官方 0.1 聊天路徑：`scripts/official_chat.sh` 或 `official-chat` CLI，未加 `--skills`。即使設定了 `--skills-dir` 或 config `skills.directory`，預覽仍應關閉。本案例為規格，不是已跑過的生成結果。
- Input: 走 `official_chat.sh` 或 `splice_route` 為 official 的路徑。使用者提示：`Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: 無
- Expected behavior: 不得索引官方庫或讀取 `SKILL.md`。即使稍後用 `skill_chat.sh` 同一提示會載入 `pdf`，官方路徑仍必須是「無」。
- Pass criteria: 沒有技能被載入；沒有對 SKILL.md 的讀取。

## TC-095 skill_chat.sh 不修改 official_chat.sh 的預設行為
- Feature: official-01-chat-unchanged
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 比對兩個腳本：確認包裝只在呼叫官方腳本時插入 `--skills`，官方腳本本文不變。
- Expected skill loaded: 無
- Expected behavior: 直接呼叫 `official_chat.sh` 時行為仍是官方 0.1；只有經包裝腳本才開啟技能預覽。
- Pass criteria: 官方腳本不含 `--skills`；包裝腳本只是在其前加上該旗標。

## TC-096 官方 0.1、splice10 與權重不被技能正文寫入
- Feature: official-01-chat-unchanged
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 結合源碼契約與（若有）權重檔雜湊：確認技能正文只可能作為 planner 提示上下文存在。
- Expected skill loaded: 無
- Expected behavior: 技能文字不得寫入 residual VQ codes、凍結權重，或 generator 的 SFT／LoRA。本套測試規格不得要求 Tester 去改這些產物。
- Pass criteria: 契約成立；測試過程沒有寫入權重。
