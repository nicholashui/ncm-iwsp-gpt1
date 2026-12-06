# 測試案例：thinking 與 skills 同時開啟

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

本檔驗證 `--thinking` 與 `--skills` 同時開啟時，在 thinking 路徑、concept 展開之後選取並載入一個技能；以及此組合不是第二套 orchestrator。

## TC-053 thinking 與 skills 同時開啟時在 thinking 路徑選取
- Feature: thinking-plus-skills
- Preconditions: 已同時啟用 `--thinking` 與 `--skills`；技能庫為 `tests/fixtures/skills/`，不是官方套件。選取應在 thinking 路徑、concept 階段展開之後進行。本案例為規格。
- Input: 等價於 `run_thinking_turn("How do I boil an egg?", thinking_enabled=True, skills_enabled=True, skills_dir=FIXTURE)`，並探測 `select_and_load` 的 `selected_by`。
- Expected skill loaded: boil-egg
- Expected behavior: 必須在 thinking 路徑、concept 階段展開之後選取並載入技能。`selected_by` 應為 `thinking`，且 stages 中有對應 skill 名。沒有第二套 orchestrator。
- Pass criteria: `selected_by == "thinking"`；`skill_name == "boil-egg"`；探測到的選取來源為 thinking。

## TC-054 官方 portable 提示在 thinking 路徑載入對應技能
- Feature: thinking-plus-skills
- Preconditions: 已同時啟用 `--thinking` 與 `--skills`；技能庫為官方 repo-root `skills/`（50 項）。選取應在 thinking 路徑、concept 階段展開之後進行。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through this unfamiliar situation that has no playbook.`
- Expected skill loaded: unknown-situation-handler
- Expected behavior: thinking 路徑應只載入 `unknown-situation-handler`。`turn.skill_body` 等於該 `SKILL.md` 正文，且 stages 記錄該 skill。
- Pass criteria: 載入名稱正確；只讀該 body；stages 含該 slug。

## TC-055 thinking 可見回覆不含技能正文
- Feature: thinking-plus-skills
- Preconditions: 已同時啟用 `--thinking` 與 `--skills`；技能庫為 `tests/fixtures/skills/`，不是官方套件。選取應在 thinking 路徑、concept 階段展開之後進行。本案例為規格。
- Input: 使用者提示：`How do I boil an egg?`
- Expected skill loaded: boil-egg
- Expected behavior: 技能正文是 planner 上下文，不得出現在 `turn.visible`。
- Pass criteria: `BODY_BOIL_EGG_SKILL`（或等價 body 標記）在 `skill_body` 中，不在 visible 中。

## TC-056 thinking 開啟但 skills 關閉則不選技能
- Feature: thinking-plus-skills
- Preconditions: 僅啟用 `--thinking`，`skills_enabled=False`，即使傳入 `skills_dir`。本案例為規格。
- Input: 使用者提示：`How do I boil an egg?`
- Expected skill loaded: 無
- Expected behavior: 不得呼叫技能選取，`skill_name` 為空，`skill_body` 為空。
- Pass criteria: 沒有技能被載入；選取函式不被呼叫。

## TC-057 skills 開啟但 thinking 關閉時改走 decode 掛鉤
- Feature: thinking-plus-skills
- Preconditions: 已啟用 `--skills`，`thinking_enabled=False`；技能庫為 fixture。本案例為規格。
- Input: 等價於 `prepare_decode_turn("How do I boil an egg?", tools_enabled=False, skills_enabled=True, skills_dir=FIXTURE)`。另用 `run_thinking_turn(..., thinking_enabled=False, skills_enabled=True)` 對照。
- Expected skill loaded: boil-egg
- Expected behavior: `run_thinking_turn` 在 thinking 關閉時不應經 thinking 路徑選技能（`skill_name` 為空）。decode 掛鉤 `prepare_decode_turn` 應載入 `boil-egg`，且 `selected_by == "decode"`。`--skills` 而無 `--thinking` 使用既有 tool splice hook。
- Pass criteria: thinking 關閉的 run_thinking_turn 不載入技能；prepare_decode_turn 載入 `boil-egg` 且 selected_by 為 decode。

## TC-058 thinking 加 skills 時問候仍不載入技能
- Feature: thinking-plus-skills
- Preconditions: 已同時啟用 `--thinking` 與 `--skills`；技能庫為 `tests/fixtures/skills/`，不是官方套件。選取應在 thinking 路徑、concept 階段展開之後進行。本案例為規格。
- Input: 使用者提示：`Hello`
- Expected skill loaded: 無
- Expected behavior: 問候停止條件在讀取技能 body 之前生效。即使 skills 與 thinking 皆開，也不得呼叫選取或讀取 frontmatter／body。
- Pass criteria: `skill_name` 為空；`skill_body` 為空；可見回覆為 `Hello.`；選取／讀取探測為空。

## TC-059 同時開啟時不是第二套 orchestrator
- Feature: thinking-plus-skills
- Preconditions: 已同時啟用 `--thinking` 與 `--skills`；技能庫為官方 repo-root `skills/`（50 項）。選取應在 thinking 路徑、concept 階段展開之後進行。本案例為規格，不是已跑過的生成結果。
- Input: 使用者提示：`Walk me through how to merge pdf files and then ocr pdf the scanned pages.`
- Expected skill loaded: pdf
- Expected behavior: 只允許現有 thinking／tool splice。載入的技能只是 planner 上下文中的一份 body，不得再啟動另一個指揮迴圈或改寫 `predict_level0`。
- Pass criteria: 載入 `pdf`；沒有額外 orchestrator；`predict_level0` 仍為 false。

## TC-060 thinking 路徑載入技能後仍可依既有規則使用工具，可見回覆保持 grounded
- Feature: thinking-plus-skills
- Preconditions: 已同時啟用 `--thinking` 與 `--skills`；技能庫為 `tests/fixtures/skills/`，不是官方套件。選取應在 thinking 路徑、concept 階段展開之後進行。本案例為規格。
- Input: 使用者提示：`What is 2 + 2?`
- Expected skill loaded: small-sum
- Expected behavior: thinking 路徑對此提示仍可路由 `calculator`。技能 `small-sum` 可同時被載入，但可見回覆必須與不加技能時的 grounded 工具回覆相同，並含計算結果 `4`。技能 body 不得出現在可見句。
- Pass criteria: 工具呼叫為 `calculator`；載入 `small-sum`；visible 與 skills 關閉時相同且含 `4`；visible 不含技能 body。
