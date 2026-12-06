# Model N 0.2 Agent Skills 測試案例索引

- **位置：** `/workspace/ncm-n02-skill-test-cases/`
- **文件狀態：** 待跑測試計畫，不是成績單。任何案例的存在都不表示現行 Model N 0.2 檢查點、官方 0.1 路徑、未拼接 G0 或 splice10 已經通過。
- **範圍：** 針對 PR #19（預設關閉的解碼側 `--skills`）與 PR #22（倉庫根 `skills/` 官方 50 份技能庫）的協議與庫行為。
- **總則數：** 正好 **300** 則，分列於下列 `test-cass-*.md`（拼寫為 cass，依使用者要求）。不要把 300 則收成單檔。
- **不取代：** `/workspace/as-test-plan.md`（`AS-T-0001`–`AS-T-1000`）仍是另一份計畫；本套使用 `TC-…` 識別碼，兩者不可混稱為同一成績單。
- **語言：** 標題、任務、歷史與期望結果為繁體中文；旗標、路徑與 skill slug 保持英文。
- **啟用方式（待跑時）：** `scripts/skill_chat.sh --skills-dir skills`；fixture 示例為 `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "How do I boil an egg?"`。必要環境變數：`NCM_TOKENIZER`、`NCM_FINETUNE`、`NCM_PREFIX_HEAD`、`NCM_PLANNER_DIR`。
- **倉庫：** https://github.com/nicholashui/ncm-iwsp-gpt1 ；PR #19 於 2026-12-01 23:21（香港時間）合入 `1fc681e`；PR #22 於 2026-12-02 07:25（香港時間）合入 `2b4260e`。
- **執行禁令：** 跑這些案例時不要部署到 splice10、不要訓練或改權重、不要把 splice 問候計為 G0 通過。

## 檔案與則數

| 檔案 | 功能標題 | 識別碼範圍 | 則數 |
| --- | --- | --- | ---: |
| `test-cass-skills-default-off.md` | 技能預設關閉與啟用旗標 | `TC-DFL-001–TC-DFL-018` | 18 |
| `test-cass-skill-discovery-and-index.md` | 技能發現與索引（frontmatter） | `TC-IDX-001–TC-IDX-022` | 22 |
| `test-cass-skill-selection.md` | 技能選擇規則 | `TC-SEL-001–TC-SEL-022` | 22 |
| `test-cass-skill-body-budget.md` | 技能正文預算與規劃器／生成器邊界 | `TC-BDG-001–TC-BDG-016` | 16 |
| `test-cass-greeting-refusal-clarification.md` | 問候、拒答與澄清不得讀取技能正文 | `TC-GRC-001–TC-GRC-016` | 16 |
| `test-cass-thinking-and-skills.md` | 思考路徑與技能選擇 | `TC-THK-001–TC-THK-016` | 16 |
| `test-cass-tools-and-skills.md` | 工具與技能並用 | `TC-TOL-001–TC-TOL-016` | 16 |
| `test-cass-invalid-library-fail-closed.md` | 無效或缺失技能庫必須閉關失敗 | `TC-INV-001–TC-INV-016` | 16 |
| `test-cass-official-chat-isolation.md` | 官方 0.1 聊天隔離 | `TC-ISO-001–TC-ISO-016` | 16 |
| `test-cass-skill-chat-cli.md` | skill_chat.sh 命令列入口 | `TC-CLI-001–TC-CLI-016` | 16 |
| `test-cass-causal-command-reasoner.md` | 因果指揮推理器（壓縮 Stage 0–6） | `TC-CCR-001–TC-CCR-026` | 26 |
| `test-cass-causal-identification.md` | 因果識別技能叢集 | `TC-CID-001–TC-CID-016` | 16 |
| `test-cass-bayesian-workflow.md` | 貝葉斯流程技能叢集 | `TC-BAY-001–TC-BAY-014` | 14 |
| `test-cass-reasoning-and-review.md` | 推理、研究與審查技能叢集 | `TC-RRV-001–TC-RRV-018` | 18 |
| `test-cass-algorithms.md` | 演算法與資料結構技能叢集 | `TC-ALG-001–TC-ALG-016` | 16 |
| `test-cass-planning-only-office-gui.md` | 辦公室與介面技能僅供規劃 | `TC-PLN-001–TC-PLN-014` | 14 |
| `test-cass-meta-problem-framing.md` | 後設問題框架技能 | `TC-MFR-001–TC-MFR-010` | 10 |
| `test-cass-standing-constraints-and-non-goals.md` | 站立禁令與非目標 | `TC-STN-001–TC-STN-012` | 12 |
| **合計** |  |  | **300** |

## 如何使用

1. 先讀各檔短介，再依表中列執行：讀前置條件與任務歷史，再提出任務或做指定的靜態／探針檢查。
2. 對照「期望結果」與「通過準則」勾選。未跑標「尚未測量」。禁止把本目錄本身當成已通過證明，也禁止編造分數。
3. 期望結果按協議／官方庫契約書寫，不是宣稱目前檢查點已經做到。

