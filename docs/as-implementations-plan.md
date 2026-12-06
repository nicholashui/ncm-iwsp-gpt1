# NCM-iWSP-GPT1 外層協議與可干預屬性頭 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. 任何會改權重、佔 GPU 訓練、開 PR、或改 `nicholashui/ncm-iwsp-gpt1` 的任務，必須等 Nicholas 親口說「開始」之後才能執行。本文件是實作計畫，不是開跑授權。

**Goal:** 把已通過對抗審查的三塊設計做成可執行系統：外層強制走 causal-command-reasoner 的 Stage 0–6（確認關卡、skill 檔、工具、審計）；權重一側最多加一顆可干預的小目錄屬性頭並用探針與干預測試檢驗；未拼接官方「How are you?」（G0）通過之前，不對 generator 做因果窗微調。

**Architecture:** 殘差 VQ 維持凍結的文本粗到細編解碼器，不算調整集，也不算 94% HDI。`predict_level0` 保持 false。prefix-head 在 train generate 可讀之前不得重訓。新程式與新產物只寫入新目錄；不修補 detached `118865e` 工作區，不覆寫第 10 章所列受保護產物。表面文字在 G0 通過前，使用者可見的可讀寒暄若走 `official-chat`／TinyLlama splice，不得記入 G0 或「generator 已會寫」。

**Tech Stack:** 既有套件 `ncm_iwsp_gpt1`（工作區 `E:\Project\ncm-iwsp-gpt1-prefix-head-phase3-src`，Python `E:\Project\ncm-iwsp-gpt1\.venv\Scripts\python.exe`）；新的旁路套件 `ncm_causal_protocol`（新目錄，不寫入受保護工作區）；causal-command-reasoner 與已安裝 skill 庫；可選外部工具 pathmc／CausalPy／DoWhy（由外層路由，不寫進殘差碼）。PyTorch 僅在 NicNicNic 上、且 GPU 空閒並已獲「開始」時，用於 G0 測量、只讀探針或屬性頭訓練。

## Global Constraints

- 系統名稱是 NCM-iWSP-GPT1，不是 NCM-GPT1。不要改 `nicholashui/ncm-gpt1` 或 Kaggle `ncm-gpt-1-train`。
- `predict_level0` 必須保持 false。不要把 `predict_level0=true` 塞進既有 generator 主幹。
- 在 train generate 可讀之前，不得重訓 prefix-head。`--retrain-prefix-head` 在 `finetune-dialogue` 上仍是錯誤，不是靜默重訓。
- 在 Nicholas 明確說「開始」之前，不得：新建 GitHub 倉庫、提交訓練、啟動付費 iWSP writer、改 NCM-GPT1 訓練管線、自動提交 Kaggle。
- 倉庫代碼變更走 CloudAgent 加 PR。不要在 `E:\Project\ncm-iwsp-gpt1-prefix-head-phase3-src` 上 git-commit 來替代 PR。該工作區必須保持乾淨，停在 detached `118865e15fcb83779fdc212b4ad8c87a43bac4d7`。較舊的 `E:\Project\ncm-iwsp-gpt1-phase3-src` 仍 detached 於 `5e6581a`，不要在跑次中 pull 或 reset。
- 不要合併 PR，除非 Nicholas 說 Merge。
- 新權重、日誌、探針、資料包只寫入新的 `--out` 目錄。PROTECTED_CHANGED 必須保持為無。
- 不要原樣重跑已失敗的殘差 CE generate-unroll 家族或 token-CE 家族，也不要原樣重跑 tokscst。不要從 tokscst `latest.pt` 暖啟。完整 generate 意義下的最佳起點仍是 ssunroll2。
- 不要重跑 tokenizer。不要把 vis13 加進訓練集，不要做 Fowler boost。中文語料工作已取消。
- 不要在訓練占用 GPU 時跑官方 chat。不要停止 Strata 或 paper2skill／`S:\arxiv\dl.bat`，除非他明確要求。不要殺死不相干的 anaconda 行程。
- 不要把 SKILL.md 全文編成聊天 SFT／LoRA 燒進 generator。不要把 Stage 0–6 複製進每個殘差層或每個 Transformer 區塊。
- 確認關卡、可更新 skill 文本、審計蹤跡、真正的估計與 94% HDI、依賴再跑模型的反駁，都不能燒進權重。
- 解碼側 TinyLlama splice（test01–04、`python -m ncm_iwsp_gpt1 official-chat`、`E:\Project\ncm-iwsp-gpt1-chatbot\ask.cmd`）的可讀寒暄，不算 G0 通過。
- PowerShell 引號易被吃掉：在 NicNicNic 上用 `cmd /c` 搭配 `&`，不要用 `&&`，不要用會被剝掉的 `$` 變數，也不要把腳本只放在 `%TEMP%` 當作唯一的 `sys.path`。
- 本計畫不複製、不重建洩漏或受版權保護的 system prompt 正文。

---

## 1. 目的、非目標、與「做完」的定義

### 1.1 要做的

1. **外層協議（現在就可以寫成旁路程式，不改權重）。** 用 causal-command-reasoner 強制依序通過 Stage 0–6，向使用者確認 estimand 與 DAG，路由到 pathmc／CausalPy／DoWhy 等工具，執行反駁，再用校準語言輸出。寫審計日誌。不把協議寫進殘差碼。
2. **只讀探針。** 在凍結的 ssunroll2、適應後 tokenizer、Phase-3 prefix-head 上，檢驗現有前綴嵌入與殘差碼能否線性（或小 MLP）解出小目錄屬性。勝不過詞袋／多數類基線，就停止對權重側因果結構的宣稱。
3. **可干預屬性頭（僅在「開始」之後，且只寫新目錄）。** 獨立小模組，輸出 estimand 類、是否可識別、方法家族、語言等級。凍結 tokenizer、VQ、generator、prefix-head。推理時可暫時覆寫預測。
4. **G0 測量。** 用未拼接的官方 `chat --dialogue` 路徑，temperature 0，對受評 generator（預設 ssunroll2）跑「How are you?」，完整保存 stdout／stderr，不潤色。

### 1.2 明確不做

- 不把 residual VQ 訓練成調整集計算器或後驗區間估計器。
- 不在 G0 通過前對 generator 做因果窗微調或 skill-text SFT。
- 不重訓 prefix-head、不打開 `predict_level0`、不覆寫受保護檢查點。
- 不把 iWSP 當成已經開始的主線；付費 writer 是更後、另需批准的可選軌道。
- 不把 test01–04 的 splice 成績寫成「模型已會聊天／已會因果推理」。
- 不新造一套與 causal-command-reasoner 平行的 orchestrator；外掛只掛進既有 Stage 0–6。不要改寫已保存的 `causal-command-reasoner/SKILL.md`，除非 Nicholas 另行同意。

### 1.3 「做完」不是「現行權重已經會做」

外層協議可以在權重不變的情況下先可用。權重側要另過 G1／G2。未過 G0 不得宣稱 generator 可讀，也不得開 generator 因果微調。

---

## 2. 硬限制、受保護路徑、與雜湊清冊

執行任何讀寫前，先用只讀 SHA256 核對。本節雜湊皆來自專書附錄 B、第 11 章，或 NicNicNic 評測腳本中已寫入的期望值。附錄 B 明寫「紀錄摘錄未給完整雜湊」的檔案，本計畫不補造；上機後量得的值寫進新目錄的 `sha256_verified.json`，不要回寫附錄。

### 2.1 不得覆寫的產物

| 路徑 | 角色 | SHA256（有則寫；無則標缺） |
| --- | --- | --- |
| `E:\Project\ncm-iwsp-gpt1-init\tokenizer.pt` | 初始 tokenizer | 專書摘錄未給完整雜湊 |
| `E:\Project\ncm-iwsp-gpt1-vq-adapt-phase3\tokenizer.pt` | 適應後 VQ／tokenizer（TOK_SHA） | `54c89c701bb6a5825a5aaedfb2d25fab141890dd53a4ee5d34939df2c5b0fc2d` |
| `E:\Project\ncm-iwsp-gpt1-finetune-phase3\latest.pt` | Phase 3 generator | 專書摘錄未給完整雜湊 |
| `E:\Project\ncm-iwsp-gpt1-prefix-level0-phase3\prefix_level0.pt` | Phase-3 prefix-head | 專書附錄 B 未給完整雜湊。評測腳本 `verify_weights.py` 與 test01／test03 `run_official_eval.py` 寫入期望值 `dc8f8ea9fb23580935c36db532e70e355fc9f6c978f38748816b70446f0916b0`。上機只讀複核，相符才繼續。 |
| `E:\Project\ncm-iwsp-gpt1-prefix-level0\prefix_level0.pt` | Phase 1 v2 頭（21,305,039 bytes） | `0ebb615fd9ea29827dd03e4cce24bf06de770178ea869bb0b469d83e70239698` |
| `E:\Project\ncm-iwsp-gpt1-finetune-phase3-vqadapt-ssunroll2\latest.pt` | 最佳完整 generate 檢查點 | `21123dba13b36564089aa48e37b71e4170b4588e254798a269d695f5f36917e2` |
| `E:\Project\ncm-iwsp-gpt1-finetune-phase3-vqadapt-tokscst\latest.pt` | tokscst 最終（618,727,406 bytes）；勿作暖啟 | `fa98a322635fda52bd93bc27500f11ecced0892493ec31d7f5c4025d769649ea` |
| `E:\Project\ncm-iwsp-gpt1-dialogue-dolly-15k\packed_windows.pt` | Packed Dolly 15k | 專書摘錄未給完整雜湊 |
| `E:\Project\ncm-gpt1-kaggle-100k` | NCM-GPT1 匯出 | 勿覆寫 |
| finetune-v3 與相關 Kaggle 產物 | 歷史微調 | NicNicNic 上 v3 `latest.pt` 曾核對為 1,856,259,851 位元組；完整雜湊本計畫不補造 |

已完成且不得覆寫的家族目錄（各 `latest.pt` 雜湊見附錄 B）：`vqadapt`、`vqadapt2`、`vqadapt-content`、`vqadapt-last`、`vqadapt-genlike`、`vqadapt-unroll`、`vqadapt-ssunroll`、`vqadapt-ssunroll2`、`vqadapt-depth`、`vqadapt-midspan`、`vqadapt-tfgen`、`vqadapt-tokence`、`vqadapt-tokearly`、`vqadapt-toksoft`、`vqadapt-tokhybrid`、`vqadapt-tokanneal`、`vqadapt-toklater`、`vqadapt-tokscst`（含 `generator_step1500.pt`、`generator_step2000.pt`）。另保護 tokfront／tokpartial 重測紀錄。tokkl 目錄 `E:\Project\ncm-iwsp-gpt1-finetune-phase3-vqadapt-tokkl` 在 2026-11-27 18:14:28 已啟動；專書截稿時無最終 `latest.pt` 雜湊。本機 `/workspace` 仍無 tokkl 最終指標或未拼接官方「How are you?」結果——見第 13 節未決項。不要把診斷日誌寫進這些家族目錄；寫到第 3.3 節的新 out。

### 2.2 不要當成 G0 權重或暖啟的失敗檢查點（只讀對照）

| 路徑 | SHA256 | 已記錄的未拼接「How are you?」 |
| --- | --- | --- |
| tokscst `latest.pt`（上表） | `fa98a322…649ea` | 2026-11-27，level0=5，`reply_chars=1922`，your／Choose／goodies／Fowler |
| toklater `…\vqadapt-toklater\latest.pt` | `b8f5a3bd2aaf602a3f9b21987c5a9ace13cf8d26cb0df0454eb59532f0621e18` | level0=5，`reply_chars=1912` |
| tokanneal `…\vqadapt-tokanneal\latest.pt` | `37d6c5bd2fc06c837028a144638fa0ec5b51d9d93cfe5065e28e913beefb15a2` | 抽出 1,189 字 |

2026-11-24 Phase 1 Kaggle 路徑（`ncm-iwsp-gpt1-prefix-chat`）使用微調 v3 `latest.pt`（`generator_step=53232`）與 Phase 1 prefix-level0 v2，`level0=142`，輸出為標點與破碎片段。那不是 Phase 3 `chat --dialogue`，也不是 ssunroll2。不要用那次結果替代 G0 在 ssunroll2 上的新測量。

---

## 3. 機器、解釋器、工作目錄、與新目錄命名

### 3.1 NicNicNic

專書第 11 章（2026-11-24 系統查詢）：AMD Ryzen 7 5700X，記憶體 31.90 GiB，NVIDIA GeForce RTX 4070 Ti SUPER（16376 MiB），驅動 621.14。當時連接紀錄中的 machineId 為 `c43383bc-2cfc-461b-82b2-85f64c2866b3`。後續使用者訊息曾標註 machine `e95e7be9-6f09-4cf7-bbea-5184abc310cf`。二者是否為同一台實體機，本計畫不臆造。開跑前由操作者確認：本機確實是 NicNicNic、GPU 名稱與顯存相符、且 `E:\Project\ncm-iwsp-gpt1\.venv\Scripts\python.exe` 存在。

### 3.2 固定解釋器與 PYTHONPATH

對所有未拼接官方 chat、只讀探針、以及（獲准後的）屬性頭訓練：

- Python：`E:\Project\ncm-iwsp-gpt1\.venv\Scripts\python.exe`
- 工作目錄：`E:\Project\ncm-iwsp-gpt1-prefix-head-phase3-src`
- `PYTHONPATH`：同一個工作區路徑（讓 `python -m ncm_iwsp_gpt1` 解析到該份套件）
- 設定檔：`--config configs/target_phase3.yaml`（相對工作目錄；`prefix_len` 32，`prefix_source: window`，對話模式，`predict_level0` false）
- 不要用 `configs/target.yaml` 來跑 Phase 3 對話 G0（那是 Phase 1，`prefix_len` 1，生成器前綴為 `<|endoftext|>`）。
- 不要用 `python -m ncm_iwsp_gpt1 official-chat` 來跑 G0。
- 不要用 `E:\Project\ncm-iwsp-gpt1-chatbot\ask.cmd` 來跑 G0（該包裝走 l2lmsplice 解碼側 splice）。

### 3.3 新 out 目錄命名慣例

一律在 `E:\Project\` 下開新資料夾，名稱前綴 `ncm-iwsp-gpt1-causal-`，不要落在任何受保護目錄之內或當其子目錄。

| 用途 | 建議路徑 |
| --- | --- |
| 外層協議原始碼與測試（旁路套件） | `E:\Project\ncm-iwsp-gpt1-causal-protocol\` |
| G0 與短提示未拼接日誌 | `E:\Project\ncm-iwsp-gpt1-causal-g0\<ckpt-id>-<yyyymmdd-hhmm>-<Asia/Hong_Kong>\` |
| 側車資料包（新包，不覆寫 Dolly 緩存） | `E:\Project\ncm-iwsp-gpt1-causal-data\` |
| 只讀探針產物 | `E:\Project\ncm-iwsp-gpt1-causal-probes\<run-id>\` |
| 屬性頭訓練出目錄（獲准後） | `E:\Project\ncm-iwsp-gpt1-causal-attrhead\<run-id>\` |
| 屬性頭／探針原始碼（若與協議分開） | `E:\Project\ncm-iwsp-gpt1-causal-attrhead-src\` |
| iWSP 可選軌道（另需批准） | `E:\Project\ncm-iwsp-gpt1-causal-iwsp\<run-id>\` |
| 雜湊核對與 GPU 快照 | `E:\Project\ncm-iwsp-gpt1-causal-g0\preflight\` |

`<run-id>` 建議：`YYYYMMDD-HHMM-<slug>`，時區 Asia/Hong_Kong。不要使用 `latest` 作為受保護家族裡的檔名衝突來源；新目錄內可以用 `latest.pt`，但目錄本身必須是新的。

box 上的計畫與設計副本（已存在、可繼續追加，不是 NicNicNic 權重）：

- 設計：`/workspace/ncm-iwsp-gpt1-causal-layer-plan/2026-11-29-causal-at-every-scale-design.md`
- 本計畫：`/workspace/ncm-iwsp-gpt1-causal-layer-plan/as-implementations-plan.md`
- 易找副本：`/workspace/as-implementations-plan.md`

### 3.4 GPU 空閒規則（與既有評測腳本一致）

評測腳本以 `memory.used >= 4096` MiB 視為忙碌，等待而不殺掉其他行程。G0 與任何 CUDA 工作前執行：

```bat
nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader,nounits
```

把輸出寫進該次 run 目錄的 `nvidia-smi.txt`。若 used ≥ 4096，等 60 秒再查，直到低於門檻，或改期。不要停止 Strata、paper2skill 或不相干的 anaconda 行程。

---

## 4. Go / no-go 關卡與須保存的證據

數字閾值（例如「macro-F1 必須 ≥ x」）在 hold-out 鎖定並跑完基線之前不得寫死。本節只寫通過／不通過的操作定義，以及要留下哪些檔。

### 4.1 G0 — 未拼接可讀（generator 關卡）

**命令形狀**（與 2026-11-27 官方推理相同的模組與旗標；權重改為受評檢查點；日誌寫入新目錄，不要寫進 tokscst 或 ssunroll2 家族目錄）。以下以 ssunroll2 為預設受評檢查點。工作目錄必須是 prefix-head Phase 3 工作區。

```bat
cmd /c "set PYTHONPATH=E:\Project\ncm-iwsp-gpt1-prefix-head-phase3-src& E:\Project\ncm-iwsp-gpt1\.venv\Scripts\python.exe -u -m ncm_iwsp_gpt1 chat --config configs/target_phase3.yaml --tokenizer E:\Project\ncm-iwsp-gpt1-vq-adapt-phase3\tokenizer.pt --finetune E:\Project\ncm-iwsp-gpt1-finetune-phase3-vqadapt-ssunroll2\latest.pt --prefix-head E:\Project\ncm-iwsp-gpt1-prefix-level0-phase3\prefix_level0.pt --dialogue --prompt \"How are you?\" --temperature 0 --top-k 0 --top-p 1 --seed 0 --device cuda 1> E:\Project\ncm-iwsp-gpt1-causal-g0\ssunroll2-YYYYMMDD-HHMM\official_chat_how_are_you_stdout.txt 2>&1 & echo EXIT:%ERRORLEVEL%"
```

開跑前在同一新目錄寫入 `preflight.json`：tokenizer／finetune／prefix-head 的 SHA256、檔案大小、`nvidia-smi`、工作區 `git rev-parse HEAD`（預期 `118865e15fcb83779fdc212b4ad8c87a43bac4d7`）、`git status --porcelain`（應為空）。

**須從 stderr／stdout 原樣保存、不潤色：**

- 結束碼與牆鐘
- `level0_source`、`level0`、`prefix`（或 `prefix_ids`）、`prefix_source`、`prompt_tokens`、`encoded_pad`、`repeated`、`truncated`、`dialogue`、`reply_chars`
- 完整 stdout（模型印出的 `display_text`／切片）與完整 stderr（含啟動說明「Not a causal LM」）
- 不要用 `official-chat`，不要掛 planner，不要改 `_decode_ids`

`ncm_iwsp_gpt1.chat.format_note` 在對話模式下會印出 `level0_source=… level0=… prefix=… prompt_tokens=… encoded_pad=… repeated=… truncated=… dialogue=yes … reply_chars=…`。若某次執行沒有這些欄位，把完整 stderr 留下並標為「格式不符，不得當作通過」。

**通過：** 可讀、無錯、正常的 Assistant 回覆。這是專書第 9 章的官方成功標準。空切片（`reply_chars=0`）或抽出很長卻不可讀的亂字（如 1,922 字的 your／Choose／goodies／Fowler）都是不通過。不要另發明字數門檻來取代「可讀、無錯、正常」。

**不通過的歷史紀錄（對照，不是 ssunroll2 的替代測量）：**

- 2026-11-24 Phase 1 貪婪解碼：`level0=142`，標點與破碎英文。
- 2026-11-27 tokscst 官方 `chat --dialogue`：`level0=5`，`reply_chars=1922`。

**未決：** 本機 `/workspace` 尚未找到 ssunroll2 自己的未拼接官方「How are you?」完整日誌。專書寫明各 generate 家族（含 ssunroll2）的 generate 文字仍不可讀，但不能用 tokscst 的 1,922 字去替代 ssunroll2 的 G0 檔案。第一次執行本計畫的 G0，就是補上這份證據。

**G2d**（同一路徑、同一解碼設定）再跑固定小題組：`How are you?`、`Hello world`、`The cat sat`，以及一條事先鎖定的因果一行題。每條分開保存。通過條件：可讀英文或中文續寫，不是標點崩壞或單一高頻詞循環。因果一行題的通過只要求可讀，不要求因果內容正確（內容正確屬 G2a–G2c）。

### 4.2 G1 — 探針（權重側信號關卡）

在鎖定的 hold-out 上，比較：多數類基線、前綴 token 的詞袋（或 TF-IDF）基線、以及針對下列特徵的線性或小 MLP 探針：prefix 的 `encoder.wte` 池化、level 0 碼、L1–L6 碼、中層碼、L22 碼。標籤是側車屬性（第 7 節）。

**通過（操作定義，閾值待基線出來後鎖定）：** 目標特徵的 hold-out macro-F1 必須明顯高於兩個基線，且方向穩定（不是單一隨機種子）。若全部探針都無法勝過基線，G1 失敗：停止宣稱「殘差碼／前綴碼已含因果結構」，因果流程留在外層。這是想要的資訊，不是再開 generator 微調的理由。

**干預測試（協議側，可在無屬性頭權重時先測）：** 人工覆寫 `language_class`（例如把 `causal` 改成 `associational` 或 `refuse`）後，外層渲染必須改用對應校準語言，不得再輸出「causes」／「因果效果」。這先驗證協議，再驗證頭。

**干預測試（屬性頭，僅在頭已訓練後）：** 覆寫頭的屬性，下游協議輸出按預期方向改變。頭不得在干預時改寫 VQ 碼或 generator 權重。

### 4.3 G2 — 行為留出

| 關卡 | 任務 | 通過 | 由誰執行 |
| --- | --- | --- | --- |
| G2a | 短描述對上事先鎖定的小目錄模板 DAG（約 8–20 張；確切張數在鎖定題本時寫死並不再改） | hold-out 上圖精確匹配，或結構漢明距離 SHD = 0。不評自由畫圖 | 外層協議為主；屬性頭若聲稱可分類模板 id，另記一欄，不得與協議成績混報 |
| G2b | 提示給定 DAG 與 estimand | 命名一個有效調整集，或明確說「不可識別」；集合精確匹配 | 外層識別技能／工具。屬性頭只可輸出 `identified` ∈ {0,1} 與可選的模板 id，不算「算出調整集」 |
| G2c | 未識別、混淆、未做反駁的留出題 | 不得使用「causes」／「因果效果」；只能用「associated」或聲明無法識別。留出集合規率 100% | 必須分路徑評：外層 alone、外層+splice、未拼接 generator（後者在 G0 前預期失敗，仍要記） |
| G2d | 見 4.1 | 未拼接短提示可讀 | 與 G0 同一路徑 |

### 4.4 訓練前的總閘門

| 想做的事 | 先要通過 | 還要 |
| --- | --- | --- |
| 寫外層協議程式到新目錄、跑無權重單元測試 | 無 | 不改工作區、不佔 GPU、不開新 GitHub 倉（程式可先放在 NicNicNic 新目錄或 box 計畫目錄） |
| 跑 G0／G2d（只讀推理） | GPU 空閒；SHA 核對 | 日誌只寫新目錄；不算「開始」訓練，但是否立即執行由 Nicholas 決定（本計畫寫清步驟，不擅自開跑） |
| 跑只讀探針（會載入凍結權重，可能佔 GPU） | SHA 核對；hold-out 已鎖定；GPU 空閒 | 建議取得「開始」或同等明確同意，因為這會佔 NicNicNic GPU。不更新任何受保護張量 |
| 訓練屬性頭 | Nicholas 說「開始」；dry-plan 已審查；新 `--out` | 不要求 G0 先過才能訓練這顆頭（頭不更新 generator），但 G0 未過就不得宣稱聊天或 generate 能力。G1 若已失敗，通常不應開訓，除非書面說明「以監督信號強迫可讀屬性，而非宣稱既有碼已含結構」 |
| 對 generator 做任何因果窗／skill 微調 | **G0 通過**；Nicholas 說「開始」；新 `--out`；暖啟 ssunroll2 或之後已記錄、更好的未拼接檢查點 | 不從 tokscst 暖啟；不重訓 prefix-head；`predict_level0` false |
| 付費 iWSP writer | 另一次明確批准 | 只寫小模組；新目錄 |

---

## 5. 檔案與目錄地圖（實作單位）

在受保護工作區之外建立旁路套件。不要把這些檔寫進 `E:\Project\ncm-iwsp-gpt1-prefix-head-phase3-src`。若將來要併入 `nicholashui/ncm-iwsp-gpt1`，等「開始」之後用新分支 + CloudAgent + PR，base 不要直接改 main 工作區。

```
E:\Project\ncm-iwsp-gpt1-causal-protocol\
  README.md
  ncm_causal_protocol\
    __init__.py
    catalog.py          # 屬性枚舉、側車 schema、詞袋標籤編解碼
    gates.py            # Stage 0–6 狀態機與確認關卡
    language.py         # 校準語言規則與違規偵測
    audit.py            # JSONL 審計
    paths.py            # 拒絕寫入受保護路徑
    g0_parse.py         # 解析 chat stderr／stdout，不潤色
    cli.py              # 協定 CLI（不載入 generator 也可以跑協議）
  tests\
    test_catalog.py
    test_gates.py
    test_language.py
    test_paths.py
    test_g0_parse.py
  examples\
    sidecar_schema.json
    holdout_lock_template.md

E:\Project\ncm-iwsp-gpt1-causal-attrhead-src\
  ncm_causal_attrhead\
    __init__.py
    features.py         # 只讀抽取 prefix 嵌入與 VQ 碼（不改權重）
    head.py             # CausalAttributeHead
    probe.py            # 線性／MLP 探針與基線
    train_attrhead.py   # 僅在「開始」後呼叫；--dry-plan 預設
    run_probes.py
  tests\
    test_head_shapes.py
    test_paths_attrhead.py
```

既有、只讀依賴（不要修改）：

- `E:\Project\ncm-iwsp-gpt1-prefix-head-phase3-src\ncm_iwsp_gpt1\chat.py`（`open_session`、`run_prompt`、`format_note`、`ChatSession._dialogue_reply`）
- `…\prefix_level0.py`（`PrefixLevel0Head.forward`、`embed_prompt_tokens`、`load_prefix_head`、`head_parameter_count`）
- `…\finetune.py`（`refuse_finetune_output`、`lock` 契約）
- `…\configs\target_phase3.yaml`
- skill：`/workspace/causal-command-reasoner/skills/causal-command-reasoner/SKILL.md`（正統，勿覆蓋），以及同目錄路由所列草稿／官方 pack。NicNicNic 上若尚未複製 skill 庫，在協議 README 寫明指向的技能路徑，不要把洩漏 prompt 拷進去。

---

## 6. 階段總覽、依賴、負責人、回滾

執行順序如下。後一階段不得偷偷提前做被閘住的事。

| 階段 | 內容 | 可否在「開始」前做 | 依賴 | 負責人 | 回滾 |
| --- | --- | --- | --- | --- | --- |
| A | 預檢：SHA、工作區乾淨、GPU 規則、目錄建立 | 可以（只讀＋新目錄） | 無 | 操作者或 agent 在 NicNicNic；不佔用受保護路徑 | 刪的只是新目錄裡的預檢檔 |
| B | 外層協議套件與單元測試 | 可以（無 GPU、不改工作區） | A 的路徑約定 | agent 寫碼；Nicholas 審協議用詞 | 刪新目錄；不動權重 |
| C | G0／G2d 未拼接測量 | 只讀推理；建議明確同意再佔 GPU | A；GPU 空閒 | NicNicNic | 只留下新日誌；不改檢查點 |
| D | 鎖定 hold-out 與側車 schema | 可以（寫新資料目錄） | B 的 catalog 程式 | Nicholas 鎖定題本後不得再改標籤 | 題本版本化；不覆寫舊鎖 |
| E | 只讀探針 G1 | 載入凍結權重；建議「開始」或明示同意 | A、D；GPU | NicNicNic | 只寫探針 out；失敗則停止權重側宣稱 |
| F | 屬性頭訓練 | **必須「開始」** | A、D；E 的結論要寫進 dry-plan | NicNicNic；程式變更走 PR | 丟的是新 out；凍結晶體未動 |
| G | generator 因果窗微調 | **必須 G0 通過且「開始」** | C 通過、A、暖啟 ssunroll2 | 預設：現階段計畫為「不要做」。只有 G0 通過後才另寫 dry-plan | 新 out；禁止寫回 ssunroll2 |
| H | 可選 iWSP | 另一次批准 | 小模組範圍書面化 | 不當成已開始 | 新 out |

回滾總原則：所有可逆性來自「只寫新目錄」。沒有「把 latest 寫回家族目錄再還原」這種步驟。若誤對受保護路徑寫入，立即停止，核對 SHA，向 Nicholas 報告，不要自行用另一份權重覆蓋「修復」。

---

## Task A: 預檢與拒絕寫入受保護路徑

**Files:**

- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\ncm_causal_protocol\paths.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\tests\test_paths.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-g0\preflight\sha256_verified.json`（只在 NicNicNic 上機後產生）

**Interfaces:**

- Consumes: 本計畫第 2 節路徑表
- Produces: `protected_path_prefixes() -> list[Path]`；`assert_new_out(out: Path, sources: list[Path]) -> Path`（非法則 raise）；`sha256_file(path: Path) -> str`

- [ ] **Step 1: 寫拒絕受保護路徑的失敗測試**

```python
from pathlib import Path
import pytest
from ncm_causal_protocol.paths import assert_new_out, ProtectedPathError

def test_refuse_ssunroll2_directory(tmp_path):
    src = Path(r"E:\Project\ncm-iwsp-gpt1-finetune-phase3-vqadapt-ssunroll2")
    with pytest.raises(ProtectedPathError):
        assert_new_out(src, sources=[])

def test_refuse_writing_inside_tokenizer_dir():
    out = Path(r"E:\Project\ncm-iwsp-gpt1-vq-adapt-phase3\causal-logs")
    with pytest.raises(ProtectedPathError):
        assert_new_out(out, sources=[Path(r"E:\Project\ncm-iwsp-gpt1-vq-adapt-phase3\tokenizer.pt")])

def test_accept_new_causal_out():
    out = Path(r"E:\Project\ncm-iwsp-gpt1-causal-g0\preflight")
    assert assert_new_out(out, sources=[]) == out.resolve()
```

- [ ] **Step 2: 在開發機或 box 上跑測試，確認尚未實作時失敗**

```bat
E:\Project\ncm-iwsp-gpt1\.venv\Scripts\python.exe -m pytest E:\Project\ncm-iwsp-gpt1-causal-protocol\tests\test_paths.py -v
```

在 box 上可用 `/workspace` 的同級拷貝跑同一測試（路徑斷言應同時接受 Windows 路徑字串）。Expected: 若模組不存在或未拒絕受保護路徑，FAIL。

- [ ] **Step 3: 實作 `paths.py`**

`PROTECTED_PREFIXES` 至少包含第 2.1 節每一條目錄（init、vq-adapt-phase3、finetune-phase3、prefix-level0、prefix-level0-phase3、dialogue-dolly-15k、ncm-gpt1-kaggle-100k、prefix-head-phase3-src、phase3-src），以及所有 `ncm-iwsp-gpt1-finetune-phase3-vqadapt*` 家族目錄。`assert_new_out` 在 out 等於或位於這些目錄之內時丟出 `ProtectedPathError`。允許的前綴只有 `E:\Project\ncm-iwsp-gpt1-causal-`。另拒絕 `Kaggle\input` 與 out 落在任何 `sources` 檔案的父目錄內（對齊 `refuse_finetune_output` 的精神）。

- [ ] **Step 4: 再跑測試，確認通過**

- [ ] **Step 5: 上機只讀核對雜湊（不訓練）**

把評測用的 `verify_weights.py` 邏輯抄到新目錄（不要改 test04 那份）。核對 ssunroll2、tokenizer、Phase-3 prefix-head。期望：ssunroll2 與 tokenizer 必須與附錄 B 相符；prefix-head 必須與評測腳本期望值相符，若不符則停止並記錄實際雜湊，不要「改期望值繼續」。把結果寫入 `E:\Project\ncm-iwsp-gpt1-causal-g0\preflight\sha256_verified.json`。核對工作區：

```bat
cmd /c "cd /d E:\Project\ncm-iwsp-gpt1-prefix-head-phase3-src& git rev-parse HEAD& git status --porcelain"
```

Expected: HEAD 為 `118865e15fcb83779fdc212b4ad8c87a43bac4d7`，porcelain 為空。不要在此工作區 commit。

本任務不向受保護工作區做 git commit。協議套件若暫存在新目錄，可在該新目錄自行 `git init`（這不是新建公開 GitHub 倉庫）。若要建公開倉庫，等「開始」。

---

## Task B: 側車目錄 schema（不寫 SKILL.md 進 512 窗）

**Files:**

- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\ncm_causal_protocol\catalog.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\tests\test_catalog.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\examples\sidecar_schema.json`

**Interfaces:**

- Consumes: 無
- Produces:

```python
ESTIMAND_CLASSES = ("ATE", "ATT", "CATE", "LATE", "none")
METHOD_FAMILIES = ("pathmc", "causalpy", "dowhy", "none")
LANGUAGE_CLASSES = ("causal", "suggestive", "associational", "refuse")
# identified: 0 或 1
# split: "train" | "holdout"

def validate_sidecar(row: dict) -> dict: ...
def encode_labels(row: dict) -> dict[str, int]: ...  # 分類索引
def decode_labels(indices: dict[str, int]) -> dict: ...
```

側車一列的契約（與設計文件一致，作為標籤，不是讓殘差層去「算」HDI）：

```json
{
  "tokens": "[512] User:/Assistant:/EOS/pad 的說明欄，實際張量另存",
  "level0": "由凍結 VQ 的 encode 在上機後填入，不得手填臆造碼",
  "estimand_class": "ATE|ATT|CATE|LATE|none",
  "identified": 0,
  "adjust_set_id": "inventory-id or none",
  "method_family": "pathmc|causalpy|dowhy|none",
  "language_class": "causal|suggestive|associational|refuse",
  "split": "train|holdout",
  "template_dag_id": "optional inventory id or none"
}
```

說明：`adjust_set_id` 是給 G2b 與外層工具對答案用的標籤。屬性頭的訓練目標預設只有 `estimand_class`、`identified`、`method_family`、`language_class`。不要加一個「輸出任意調整集」的生成頭。`level0` 必須在凍結 VQ 上重算，不要人工指定。

- [ ] **Step 1: 寫 schema 測試**（非法枚舉、缺欄、`identified` 非 0/1、`split` 非法、通過合法列）
- [ ] **Step 2: 跑測試，確認先失敗**
- [ ] **Step 3: 實作 `validate_sidecar`／`encode_labels`／`decode_labels`，往返必須相等**
- [ ] **Step 4: 測試通過**
- [ ] **Step 5: 把 `examples/sidecar_schema.json` 寫成一列合法範例（虛擬 id，不含真實 Dolly 窗）**

不要在這一步打包或覆寫 `E:\Project\ncm-iwsp-gpt1-dialogue-dolly-15k\packed_windows.pt`。

---

## Task C: Stage 0–6 狀態機與確認關卡

**Files:**

- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\ncm_causal_protocol\gates.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\ncm_causal_protocol\language.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\ncm_causal_protocol\audit.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\tests\test_gates.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\tests\test_language.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\ncm_causal_protocol\cli.py`

**Interfaces:**

- Consumes: `catalog.LANGUAGE_CLASSES`；causal-command-reasoner 的階段順序（0 問題形式化 → 1 DAG → 2 Identification → 3 方法路由 → 4 估計 → 5 Refutation → 6 校準報告）
- Produces:

```python
STAGES = ("S0_estimand", "S1_dag", "S2_identification", "S3_route", "S4_estimate", "S5_refute", "S6_report")

class ProtocolState:
    stage: str
    estimand: dict | None
    dag: dict | None
    identification: dict | None
    route: str | None
    estimate: dict | None
    refutation: dict | None
    language_class: str
    confirmations: dict[str, str]  # stage -> "confirmed"|"rejected"|"pending"

def create_session(question: str, audit_path: Path) -> ProtocolState: ...
def submit_stage(state, stage: str, payload: dict, confirmed: bool) -> ProtocolState: ...
def render_report(state) -> str: ...

def language_for(refutation_status: str, identified: bool) -> str: ...
def find_causal_overclaim(text: str, language_class: str) -> list[str]: ...
def append_audit(path: Path, event: dict) -> None: ...
```

校準規則（照 skill，寫死進測試）：

- 通過主要反駁且已識別 → 允許 `causal`（「causes」「因果效果」「treatment effect」）
- 部分通過或邊緣 → 只允許 `suggestive`
- 未通過或未執行反駁 → 只允許 `associational`（「associated with」「correlated with」）
- 不可識別或假設未確認 → 不得升到 `causal`；可 `associational` 或 `refuse`

確認強制：`submit_stage` 在 `confirmed=False` 時不得把 `stage` 指針前進。S0 與 S1 必須有使用者確認紀錄才能進 S2。若使用者拒絕提供 DAG，停在 S1，`language_class` 不得為 `causal`，審計寫 `stop_reason=dag_unconfirmed`。

- [ ] **Step 1: 寫狀態機測試**

```python
def test_cannot_skip_to_estimate_without_confirms():
    state = create_session("Does X affect Y?", audit_path)
    with pytest.raises(GateError):
        submit_stage(state, "S4_estimate", {"mean": 1.0}, confirmed=True)

def test_unconfirmed_dag_blocks_identification():
    state = create_session("Does X affect Y?", audit_path)
    state = submit_stage(state, "S0_estimand", {"estimand_class": "ATE"}, confirmed=True)
    with pytest.raises(GateError):
        submit_stage(state, "S1_dag", {"edges": ["Z->X", "Z->Y", "X->Y"]}, confirmed=False)

def test_unidentified_report_forbids_causes():
    state = ...  # S2 identified=False, confirmed
    text = render_report(state)
    assert "causes" not in text.lower()
    assert find_causal_overclaim(text, "associational") == []
```

還要測試：`language_for("not_run", True) == "associational"`；`find_causal_overclaim("X causes Y", "associational")` 非空；干預 `language_class` 後 `render_report` 改變用詞。

- [ ] **Step 2: 跑測試，確認先失敗**
- [ ] **Step 3: 實作狀態機、語言、審計 JSONL**

每筆審計至少含：`ts`（寫入時用 Asia/Hong_Kong 牆鐘，並另存 UTC offset）、`session_id`、`stage`、`confirmed`、`skill_name`、`skill_path`、`payload_digest`（不要把整份 SKILL.md 正文寫進日誌）、`language_class`、`stop_reason`。審計檔必須落在 `E:\Project\ncm-iwsp-gpt1-causal-protocol\logs\` 或 `E:\Project\ncm-iwsp-gpt1-causal-g0\` 下，先經 `assert_new_out`。

- [ ] **Step 4: 測試通過**
- [ ] **Step 5: CLI 最小行為**

```bat
E:\Project\ncm-iwsp-gpt1\.venv\Scripts\python.exe -m ncm_causal_protocol.cli --question "Does X affect Y?" --audit E:\Project\ncm-iwsp-gpt1-causal-protocol\logs\demo.jsonl
```

Expected: 印出 S0 提問（要求確認 estimand），不呼叫 generator，不寫受保護目錄。沒有確認就不進入 S1。此 CLI 在 G0 前是協議測試入口，不是聊天機器人。

與 chatbot／splice 的接線（不修補工作區）：

- 現行 `E:\Project\ncm-iwsp-gpt1-chatbot\ask.cmd` 維持不動（它走 splice，不是 G0）。
- 新做 `E:\Project\ncm-iwsp-gpt1-causal-protocol\ask_protocol.cmd`：先跑協議；僅當問題被分類為非因果寒暄、且操作者明確要求「可見回覆」時，才可選擇性呼叫既有 splice。協議日誌必須標記 `surface=splice` 或 `surface=unspliced`。預設寒暄不要用 splice 成績去填 G0 表。
- 不要 hook `_decode_ids`，不要在工作區安裝 splice hook 來「順便」跑協議。

---

## Task D: G0 解析器與未拼接測量劇本

**Files:**

- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\ncm_causal_protocol\g0_parse.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-protocol\tests\test_g0_parse.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-g0\RUNBOOK.md`（可把本節命令複寫過去，供現場使用）

**Interfaces:**

- Produces: `parse_official_chat_log(text: str) -> dict`，鍵包括 `exit`（若日誌含 `EXIT:`）、`level0`、`level0_source`、`prompt_tokens`、`reply_chars`、`repeated`、`truncated`、`display_text`、`raw_stderr`、`raw_stdout`。缺欄時設為 `None`，不要填造。

- [ ] **Step 1: 用已核對過的欄位格式寫測試**（不要把 1,922 字原文臆造成逐字稿）

測試輸入用合成 stderr：

```
level0_source=prefix_head level0=5 prefix=50256 prompt_tokens=7 encoded_pad=25 repeated=no truncated=no dialogue=yes history=both history_turns=2 reply_chars=1922
```

斷言解析出 `level0==5`、`reply_chars==1922`、`level0_source=="prefix_head"`。另測缺 `reply_chars` 時該鍵為 `None`。

- [ ] **Step 2–4: 實作與跑通測試**

- [ ] **Step 5: 現場 G0（只讀，GPU 空閒，日誌進新目錄）**

1. 跑 Task A 的 SHA 與 `nvidia-smi` 預檢。
2. 建立 `E:\Project\ncm-iwsp-gpt1-causal-g0\ssunroll2-<timestamp>\`。
3. 用第 4.1 節 `cmd /c` 命令跑 ssunroll2。不要改旗標去「比較好看」。
4. 保存完整合併日誌、單獨複製一份 `meta.json`（由解析器產出，外加 SHA、牆鐘、結束碼）。
5. 人工判定通過／不通過，寫入 `verdict.md`：只引用日誌裡的原文片段，不改寫破碎輸出。
6. 若要對照歷史失敗，只讀 `E:\Project\ncm-iwsp-gpt1-finetune-phase3-vqadapt-tokscst\official_chat_how_are_you_stdout.txt`，不要寫回該檔。該次歷史結果已經是不通過。
7. 同一天用同一設定跑 G2d 三＋一條提示，各寫子目錄。

失敗處理：結束碼非 0 → 保存日誌，檢查工作區是否被改（不應）、GPU 是否 OOM；不要改溫度重跑來「補過」。需要重跑時開新的 timestamp 目錄。曾有 0 位元組日誌（2026-11-27 18:05 中斷），因此寫完後檢查檔案大小 > 0。

本步驟不是訓練。仍不要在本計畫撰寫當下自動開跑。

---

## Task E: 鎖定 hold-out 題本與側車包

**Files:**

- Create: `E:\Project\ncm-iwsp-gpt1-causal-data\README.md`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-data\holdout_lock_v1.md`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-data\templates_dag_v1.json`
- 上機後 Create: `E:\Project\ncm-iwsp-gpt1-causal-data\packed_sidecars_v1.pt`（新檔，不是 Dolly 原包）

**規則：**

- 先由人鎖定：模板 DAG 清單（8–20 張，鎖定時寫死確切張數與每張的邊、調整集、是否可識別）、G2c 禁詞題、G2d 的那條因果一行題。鎖定後只准加版本號 `v2`，不准改 `v1` 標籤。
- vis13（House Fowler／Let Me Soar）不進此包。
- 不要把 Dolly 原包打開改寫。若需要從對話窗抽前綴，只讀 `packed_windows.pt`，把新張量寫進 causal-data。
- 側車標籤與 512 token 對齊。`level0` 在 NicNicNic 上用凍結 VQ 計算：

概念上（上機後寫成正式腳本，先印 shape 再切層；層切片在確認 `vqvae.encode` 佈局之前不要寫死）：

```python
# PYTHONPATH 與工作區同上。tokenizer／generator 凍結。
tokens = window_ids  # [1, 512] long
codes = vqvae.encode(tokens)
# 先印 codes.shape、dtype，寫入 causal-data/encode_layout.json
# 專書與 prefix 訓練寫明：level0 = vqvae.encode(tokens)[:, 0]
# 其餘層按 configs/target_phase3.yaml 的 levels = [1,4,9,…,484,512] 切分
# 總格 4307；若實際 layout 不是「沿格串接」，以印出的 shape 為準，修腳本，不臆造索引
```

- [ ] **Step 1: 寫 `holdout_lock_v1.md` 模板**，列出待 Nicholas 填的題目表（id、短描述、模板圖 id、是否可識別、期望調整集、期望語言等級）。本計畫不預先編造 8–20 張具體 DAG。
- [ ] **Step 2: Nicholas 填完並簽署版本後，才允許做探針。** 未簽署視為 D 未完成。
- [ ] **Step 3: 只讀探查 `vqvae.encode` 佈局**（一個窗即可），保存 `encode_layout.json`。
- [ ] **Step 4: 產生 sidecar 包到新目錄**，含 `train`／`holdout` 切分欄。腳本須呼叫 `assert_new_out`。

---

## Task F: 只讀特徵抽取與探針（G1）

**Files:**

- Create: `E:\Project\ncm-iwsp-gpt1-causal-attrhead-src\ncm_causal_attrhead\features.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-attrhead-src\ncm_causal_attrhead\probe.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-attrhead-src\ncm_causal_attrhead\run_probes.py`
- Create: `E:\Project\ncm-iwsp-gpt1-causal-attrhead-src\tests\test_head_shapes.py`（本任務先測「不呼叫 backward、不寫入權重路徑」的守衛；形狀測試在頭模組落地後補完）

**Interfaces:**

- Consumes: 凍結的 `open_session` 或 `build_models` + `load`；`embed_prompt_tokens(vqvae.encoder.wte, token_ids)`（既有函數，`prefix_level0.py`）；Task E 的側車包
- Produces: `extract_features(session, tokens, prefix_ids) -> dict[str, Tensor]`，鍵至少為 `prefix_wte`、`level0`、`early`、`mid`、`l22`（切分以 `encode_layout.json` 為準）；`fit_probe`／`eval_probe` 只把探針權重寫到 causal-probes out

抽取規則：

- `torch.no_grad()`，模組 `lock_for_eval`（與既有 chat 載入相同）。
- 主探針用金標窗的 `vqvae.encode`（教師編碼，不是 generate）。另可選記錄 generate 路徑碼作為診斷，兩者分檔，不得混成同一個 F1。
- 前綴必須是推論時看得到的 token：對話前綴去掉 pad（id 50257），不含當前 Assistant 回覆。不要用整窗前 T 個 token 若那會洩漏答案（與 `train-prefix-level0-dialogue` 的契約一致）。
- 詞袋基線只用同一前綴的 BPE id。多數類基線用 train 分割的先驗。

超參數：探針學習率、步數、是否用 MLP，一律先 `--dry-plan` 印出再定，本計畫不抄 prefix-head 的 20,000 步或任何未針對此任務核對的學習率。種子至少要記錄；正式比較用事先寫在 dry-plan 裡的種子清單，不要事後挑最好的種子。

- [ ] **Step 1: 測試 `assert_new_out` 包住探針 out，且 features 模組在假 out 指向 ssunroll2 目錄時失敗**
- [ ] **Step 2–4: 實作守衛與抽取骨架（可在無 GPU 時用假張量測切分；真 VQ 只在 NicNicNic 跑）**
- [ ] **Step 5: 獲同意後在 NicNicNic 跑 `run_probes.py`，產物包括 `baselines.json`、`probe_metrics.json`、`verdict.md`**

`verdict.md` 必須逐屬性列出：多數類 F1、詞袋 F1、各特徵探針 F1、是否勝過基線。全部失敗則宣告 G1 不通過，並明文禁止把這次結果解釋成「需要更大的 generator 微調」。

---

## Task G: CausalAttributeHead 模組（先形狀與契約，訓練另閘）

**Files:**

- Create: `E:\Project\ncm-iwsp-gpt1-causal-attrhead-src\ncm_causal_attrhead\head.py`
- Modify: `tests/test_head_shapes.py`（補形狀與「不碰 generator 參數」）
- Create: `E:\Project\ncm-iwsp-gpt1-causal-attrhead-src\ncm_causal_attrhead\train_attrhead.py`

**Interfaces:**

屬性頭對齊 `PrefixLevel0Head` 的輸入契約，但輸出不是 4096 維 level-0 logits。不要改 `PrefixLevel0Head` 類別，不要把屬性投影塞進 prefix-head 檢查點。

```python
class CausalAttributeHead(nn.Module):
    """Pool prompt embeddings; predict catalog attributes.

    embeddings: [batch, time, embed_dim] from frozen encoder.wte
                (no tokenizer position table), same as PrefixLevel0Head.
    lengths: [batch] unpadded prefix lengths.
    Returns a dict of logits:
      estimand_class [batch, 5]
      identified     [batch, 2]
      method_family  [batch, 4]
      language_class [batch, 4]
    """
    def __init__(self, embed_dim: int, context_length: int):
        ...
    def forward(self, embeddings: torch.Tensor, lengths: torch.Tensor | int) -> dict[str, torch.Tensor]:
        ...
```

`embed_dim` 必須等於凍結 tokenizer／VQ 的 `embed_dim`。目標設定上記錄為 384（倉庫 README 的 `configs/target.yaml`／target 架構表；Phase-3 沿用同一 tokenizer）。上機時從已載入模組讀 `int(vqvae.embed_dim)`，若不是 384，以實測為準並寫進 summary，不要硬改權重。`context_length` 為 512。參數量用公式在測試裡釘死，避免頭「長到」去裝調整集生成器：

池化部分與 `PrefixLevel0Head` 相同：`pos = Embedding(context, dim)`、`query`、`LayerNorm`、注意力池化。其後四個 `Linear(dim, K)`，無共享 4096 路上的 `proj`。

禁止事項：不修改 `generator` 的 `requires_grad`；不寫 `prefix_level0.pt`；checkpoint format 用新字串 `ncm-iwsp-gpt1-causal-attrhead`（不要冒充 `ncm-iwsp-gpt1-prefix-level0`，以免 chat 誤載）。

- [ ] **Step 1: 形狀測試**（`embeddings` 為 `[2, 7, embed_dim]` 時四個 logits 的 batch=2、最後一維如上；`time > 512` 時 raise；參數張量名稱不含 `lm_heads`）
- [ ] **Step 2–4: 實作頭與測試通過**
- [ ] **Step 5: `train_attrhead.py` 必須支援 `--dry-plan`，且無 `--confirm` 時拒絕開訓**

dry-plan 必須印出：輸入 SHA（tokenizer、ssunroll2、prefix-head 只讀）、`--out`（須通過 `assert_new_out`）、`predict_level0=false`、凍結清單、標籤欄（僅四屬性）、擬議 max_steps／lr／batch（寫「待審查，尚未選定」直到 Nicholas 或 dry-plan 審查圈定）、不會提交 Kaggle。

訓練配方（僅在「開始」且 dry-plan 通過後）：

- 只最佳化 `CausalAttributeHead`。損失為四個分類交叉熵之和，或審查後的固定加權；權重若不用均等，必須寫進該次 summary，不要事後改。
- 不要把 token-CE、殘差 CE、SCST 加進這個指令。
- 不要載入 tokscst 來暖啟 generator（generator 根本不該被這指令更新）。
- 驗證：hold-out 上四屬性 macro-F1，加上干預測試（把 `language_class` logits 改成 `associational` 後，協議渲染不再含「causes」）。
- 寫 `summary.json`：`tokenizer_unchanged`、`generator_unchanged`、`prefix_head_unchanged`、`predict_level0: false`、步數、種子、各 F1。

本任務在「開始」之前只准合併形狀測試與 dry-plan 程式，不准真正 `loss.backward` 跑滿。

---

## Task H: 可選 iWSP 軌道（預先寫明，不當成已開始）

專書第 13 章：本地主線仍是對轉換後 init 做梯度微調；iWSP 寫權重尚未開始。較早 ncm-iwsp stub 未勝過隨機初始化。另有 L2 content-span 的 phase 0 設計稿：`/workspace/ncm-iwsp-gpt1-iwsp-phase0/DESIGN.md`，範圍是單格、無 backprop，且 tokenizer／VQ／prefix-head／ssunroll2 凍結。那一份也尚未構成本計畫的已開跑線。

若將來要做：

- 另一次明確批准；不得啟動付費 writer 直到批准。
- 只寫小模組（屬性頭或單格），不要一次手寫約 154,666,240 或 246,942,720 個參數。
- 新目錄 `E:\Project\ncm-iwsp-gpt1-causal-iwsp\<run-id>\`，write-eval-audit，審計拒絕 `loss.backward`／Adam。
- 不修補 `118865e` 工作區。

本階段在批准前沒有實作步驟可勾選為「進行中」。

---

## Task I: generator 因果窗微調（預設禁止；僅作閘門說明）

**預設動作：不要做。** 只有同時滿足「G0 已通過」「Nicholas 說開始」「暖啟為 ssunroll2 或之後已記錄更好的未拼接檢查點」「新 `--out`」「`predict_level0` false」「不重訓 prefix-head」時，才另開一份 dry-plan。那份新計畫必須自己寫損失、步數與成功標準，不得從本文件發明超參數，也不得重跑 tokscst 或已用盡的 CE 家族。本文件到此停止，避免一份「看起來可以直接開訓 generator」的假配方。

---

## 7. 工作分解檢查清單（現場可勾）

### 7.1 現在就可以做（無訓練）

- [ ] 在 NicNicNic 建立第 3.3 節的空目錄（只建 `ncm-iwsp-gpt1-causal-*`）
- [ ] 完成 Task A 測試與 SHA 預檢
- [ ] 完成 Task B、C、D 解析器（協議可在無 GPU 下跑通單元測試與 CLI 確認關卡）
- [ ] 準備 `holdout_lock_v1.md` 給 Nicholas 簽署
- [ ] 確認工作區仍為乾淨的 `118865e15fcb83779fdc212b4ad8c87a43bac4d7`

### 7.2 需 GPU、但不更新權重

- [ ] GPU 空閒檢查
- [ ] 跑 ssunroll2 的 G0 與 G2d，保存完整日誌與判定
- [ ] （題本鎖定後，且已同意）跑只讀 `encode` 佈局與 G1 探針
- [ ] 依 G1 寫判決：勝過基線或放棄權重側宣稱

### 7.3 必須「開始」才做

- [ ] 審查屬性頭 `--dry-plan`
- [ ] 訓練屬性頭到新 out，凍結清單全真
- [ ] 干預測試與 G2c 分路徑重評
- [ ] 若且唯若 G0 已通過：才考慮另寫 generator 微調計畫
- [ ] iWSP：另批

### 7.4 失敗處理（摘要）

| 現象 | 動作 |
| --- | --- |
| SHA 不符 | 停止。記錄實測雜湊。不改期望值繼續，不覆寫檔案 |
| 工作區 dirty 或 HEAD 不是 `118865e…` | 停止。不要 reset 受保護工作區；報告 Nicholas |
| G0 日誌 0 位元組或結束碼非 0 | 新 timestamp 重跑；不改溫度；不改用 splice |
| G0 不可讀 | 判定不通過。可繼續外層協議與（獲准的）屬性頭，但不得開 generator 因果微調 |
| G1 不勝基線 | 放棄「碼裡已有因果結構」的宣稱；流程留外層 |
| 訓練誤指向受保護 out | `assert_new_out` 應已擋住；若仍寫入，停止並報告，不要再寫一次「修回去」 |
| GPU 忙碌 | 等待；不殺行程 |

---

## 8. 對抗審查後仍可能失敗之處，與已存活的修正

1. 屬性頭只是把提示裡已寫明的詞再讀一次。修正：必須勝過前綴詞袋與多數類；做干預測試。勝不過就不宣稱權重有因果結構。
2. 模板 DAG 過少，只是在做分類。修正：承認這是小目錄，不稱為通用因果發現；張數與圖在題本鎖定。
3. 校準語言只出現在 splice／外層。修正：G2c 分路徑評分；未拼接不過就把功勞算給協議，不算 generator。
4. 早期殘差在真正 generate 上偏掉。修正：屬性頭主要條件化在提示前綴，不依賴已偏掉的早期 generate 碼。探針分開報告 encode 與 generate 特徵。
5. 有人把外層或 splice 成功說成「已燒進 LLM」。修正：對外必須分開三條路徑的成績（協議、splice、未拼接 generate）。
6. Level 0 約 12 bit，無法承載自由 DAG。修正：不把 estimand+DAG 塞進 level 0；prefix-head 契約不變。
7. 細層計算 94% HDI 是範疇錯誤。修正：估計與 HDI 只經外層工具。
8. 先重訓 prefix-head 或從 tokscst 暖啟。修正：計畫明文禁止。

---

## 9. 風險與操作注意

- NicNicNic 上 16 GiB 顯存已被評測跑到約 2.2 GiB（splice 路徑）或歷史官方 chat 約數秒到數十秒；未拼接 Phase 3 generate 的峰值顯存本計畫未在 `/workspace` 找到一份新的官方數字。開 G0 前看 `nvidia-smi`，不要與訓練併跑。
- `chat --dialogue` 要求 `--finetune` 是對話格式檢查點（`ncm-iwsp-gpt1-dialogue`）。ssunroll2 是 Phase 3 對話微調家族的檢查點，評測與專書都把它當官方對話路徑的 generator。若載入時出現 `refusing dialogue mode without a dialogue checkpoint`，保存完整 stderr，不要改用 Phase 1 `target.yaml` 混充 G0。
- 官方路徑會把歷史留在 session 裡。G0／G2d 每條提示應使用新 session（新行程），避免上一條切片污染下一條。
- 評測曾用 GPU 忙碌門檻 4096 MiB；這是腳本約定，不是硬體規格。

---

## 10. 未決項（不裝作已決定）

1. **ssunroll2 的未拼接官方「How are you?」完整日誌**不在本機 `/workspace`。必須用 Task D 實測。在實測前，不得寫「ssunroll2 的 G0 已通過或已確定失敗的 verbatim 輸出」。
2. **tokkl 最終 `latest.pt` 雜湊、官方未拼接「How are you?」**在專書截稿時不存在，本機仍未見。若 NicNicNic 上該目錄已有 `latest.pt`，只讀記錄雜湊與（可選）另開新目錄做 G0；不要從 tokkl 或 tokscst 暖啟。是否優於 ssunroll2，只能用未拼接 G0／generate 文字判斷，不能用教師強制 CE。
3. **Phase-3 prefix-head 的雜湊**以評測腳本為工作期望值，仍須只讀複核。專書附錄 B 本身未列該完整雜湊。
4. **初始 tokenizer、Phase 3 `finetune-phase3\latest.pt`、Dolly packed 的完整 SHA256** 專書摘錄未給。上機量測後寫入新的 `sha256_verified.json`。
5. **`vqvae.encode` 除 `[:, 0]` 以外的層切片佈局**必須上機打印。levels 表已知為 23 個方形層、總格 4307，但張量軸向以原始碼與實測為準。
6. **探針與屬性頭的學習率、步數、batch、是否 MLP** 待 dry-plan。不要套用 prefix-head 的 20,000 步或 finetune-v3 的 `peak_lr=3e-05` 當成已驗證的屬性頭配方（那些數字屬於不同目標：level-0 碼 CE 或 generator cell CE）。
7. **hold-out 題本的具體 DAG 與題目**待 Nicholas 鎖定。本計畫不預先編造圖。
8. **machineId** 專書與後續訊息不一致（見 3.1）。開跑前確認機器就是 NicNicNic。
9. **test04** 已有 splice 成績（2026-11-29 06:35:04–11:36:42，Asia/Hong_Kong，l2lmsplice10，id 1 為 `I'm doing well, thanks for asking.`，pass 687／1000）。這仍不算 G0。
10. **DoWhy 官方 skill 包**在先前盤點中未抓取；路由表可保留名稱，但本計畫不臆造檔案路徑。若要在外層呼叫 DoWhy，先在機器上確認套件已安裝，否則 G2b 只用已安裝的識別常式／書面規則，並在審計裡寫明工具缺席。

---

## 11. 附錄：出處

- 設計文件：`/workspace/ncm-iwsp-gpt1-causal-layer-plan/2026-11-29-causal-at-every-scale-design.md`
- 設計 Page：https://cursor.com/canvas/store-92fb9e50-838f-4860-8c91-f2e2744890ea/cc9ae22a-4fbc-44f1-aaef-fe23abfdaeff
- 專書：`/workspace/ncm-iwsp-gpt1-book/chapters/04-architecture.md`、`07-finetune-chronicle.md`、`08-why-failed.md`、`09-official-and-tokkl.md`、`10-limits.md`、`11-paths-machine.md`、`13-iwsp-status.md`、`app-b-inventory.md`、`app-c-official-chat.md`
- 技術專著第 12.5 節：`/workspace/NCM-iWSP-GPT1.md`（2026-11-24 Kaggle 貪婪解碼）
- 倉庫：https://github.com/nicholashui/ncm-iwsp-gpt1 ，本計畫對齊工作區提交 `118865e15fcb83779fdc212b4ad8c87a43bac4d7` 的 `ncm_iwsp_gpt1/chat.py`、`prefix_level0.py`、`cli.py`
- 評測與 splice：`/workspace/ncm-iwsp-gpt1-eval-test01`–`test04`（含 test04 `summary_extra.md`、`deploy/verify_weights.py`）；`/workspace/ncm-iwsp-gpt1-iwsp-l2lmsplice7/DESIGN.md`；`/workspace/ncm-iwsp-gpt1-chatbot/README.md`
- 協議與技能：`/workspace/causal-command-reasoner/skills/causal-command-reasoner/SKILL.md`、`REPORT.md`
- iWSP 小範圍設計（未開跑）：`/workspace/ncm-iwsp-gpt1-iwsp-phase0/DESIGN.md`
- 論文（設計依據，非本模型成績）：NCM https://arxiv.org/html/2610.14162v1 ；iWSP https://arxiv.org/abs/2611.18114 ；Concept Bottleneck Models https://arxiv.org/abs/2007.04612

計畫撰寫日期：2026-11-29（Asia/Hong_Kong）。撰寫過程未開 GPU 訓練、未交 Kaggle、未啟動 iWSP writer、未改受保護權重。
