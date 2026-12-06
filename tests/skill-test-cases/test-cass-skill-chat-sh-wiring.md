# 測試案例：skill_chat.sh 配線與缺失 checkpoint 失敗模式

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔驗證 `scripts/skill_chat.sh` 只在官方包裝之上加上 `--skills`，以及未設 `NCM_TOKENIZER` 時在開啟任何 checkpoint 之前以狀態碼 2 退出（已記錄的真實失敗模式）。

## TC-097 skill_chat.sh 只在 official_chat.sh 之上加上 --skills
- Feature: skill-chat-sh-wiring
- Preconditions: 在套件工作目錄檢查腳本、CLI 與設定；不必開啟 generator checkpoint。不得改動官方 0.1 權重、splice10 或程式庫。
- Input: 讀取 `scripts/skill_chat.sh`。
- Expected skill loaded: 無
- Expected behavior: 腳本應以 `set -eu` 執行，並 `exec` 同一目錄的 `official_chat.sh --skills "$@"`。它不得自行改溫度、自行開啟 `--thinking`／`--tools`，也不得改變 checkpoint 環境變數名稱。
- Pass criteria: 文本含對 `official_chat.sh` 的 exec，且在其參數前加上 `--skills`。

## TC-098 未設 NCM_TOKENIZER 時在開啟任何 checkpoint 前以狀態碼 2 退出
- Feature: skill-chat-sh-wiring
- Preconditions: 未設定環境變數 `NCM_TOKENIZER`。不必準備真實 checkpoint。本案例對應已記錄的真實失敗模式。
- Input: 在清空 `NCM_TOKENIZER` 的環境中執行：`scripts/skill_chat.sh --skills-dir skills --prompt "How do I boil an egg?"`（其他 checkpoint 變數可有可無；本案例只保證 tokenizer 未設）。
- Expected skill loaded: 無
- Expected behavior: `official_chat.sh` 以 `: "${NCM_TOKENIZER:?set NCM_TOKENIZER to the frozen tokenizer checkpoint}"` 檢查變數，因此 `skill_chat.sh` 必須在開啟任何 checkpoint 之前以狀態碼 2 退出，並在錯誤訊息中指出 `NCM_TOKENIZER`。這是已記錄的真實失敗，不是捏造的生成結果。
- Pass criteria: 退出碼為 2；標準錯誤指出 `NCM_TOKENIZER`；沒有 tokenizer／finetune／prefix-head／planner 檔被開啟。

## TC-099 其他必填 checkpoint 環境變數缺失時同樣在開啟前失敗
- Feature: skill-chat-sh-wiring
- Preconditions: 已設定 `NCM_TOKENIZER` 為某個路徑字串，但未設定 `NCM_FINETUNE`、或未設定 `NCM_PREFIX_HEAD`、或未設定 `NCM_PLANNER_DIR`（分三個小步驟，每次只缺一個）。
- Input: 執行 `scripts/skill_chat.sh --skills-dir skills --prompt "How do I boil an egg?"`。
- Expected skill loaded: 無
- Expected behavior: 官方腳本對 `NCM_FINETUNE`、`NCM_PREFIX_HEAD`、`NCM_PLANNER_DIR` 同樣使用 `${VAR:?...}`。缺失時必須在開啟 checkpoint 前以狀態碼 2 退出，並指出所缺變數。
- Pass criteria: 三種缺失各自退出碼為 2，錯誤訊息指出對應變數；沒有後續 checkpoint 被開啟。

## TC-100 本文件集不是已執行的 skill_chat.sh 生成結果
- Feature: skill-chat-sh-wiring
- Preconditions: 目前環境可能仍缺少完整 checkpoint；不得假裝已經生成。
- Input: 檢視本測試目錄的 300 則案例與 `INDEX.md`，確認沒有填入虛構的模型輸出、token 數或通過分數。
- Expected skill loaded: 無
- Expected behavior: 這些案例是給 Tester 稍後在有完整 checkpoint、且不佔用訓練 GPU 的機器上執行的規格。缺少 checkpoint 時的正確行為是像 TC-098 那樣失敗，而不是發明回覆。本案例本身通過條件是規格文件沒有捏造已跑結果。
- Pass criteria: 規格文件的預期欄位只談選取、是否載入 body、路由、錯誤與已記錄約束；沒有虛構生成文本或分數。
