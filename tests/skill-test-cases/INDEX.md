# Model N 0.2 技能測試案例索引

本文件是給 **NCM iWSP GPT1 Tester** 的測試規格，不是已執行的結果。官方 0.1 聊天、splice10 與權重不得被這些案例改動。尚未在有完整 checkpoint 的機器上跑過 `skill_chat.sh` 生成；請勿把預期行為理解成實際模型輸出、token 數或分數。對應已合併的 [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19)（合併 `1fc681e`，2026-12-01 23:21 HKT）與 [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22)（合併 `2b4260e`，2026-12-02 07:25 HKT）。

## 給 NCM iWSP GPT1 Tester 的說明

這 300 則案例覆蓋已合併的 PR #19（預設關閉的 decode 側 `--skills` 預覽；`scripts/skill_chat.sh` 只在 `scripts/official_chat.sh` 之上加上 `--skills`；官方 0.1 聊天維持溫度 0，thinking／tools／skills 關閉，`MODEL_NAME` 仍為 Model N 0.1）與 PR #22（repo-root `skills/<slug>/SKILL.md` 的 50 項官方庫）。請在有完整 checkpoint、且不佔用訓練 GPU 的機器上執行；目前並未跑過 live `skill_chat.sh` 生成，因此本目錄沒有虛構的模型輸出或分數。選取規則是：先比觸發詞（較長命中優先），其次描述 distinctive 重疊，再次技能名稱；同分則取字母序最先的 name。發現只讀 frontmatter，命中後才載入一份至多 1500 UTF-8 字元的 body 給約 2048-token 的 planner；512-token generator 不接收該正文。問候／拒絕／澄清不載入技能；`--skills` 關閉時不讀 `SKILL.md`；無效庫必須在開啟 generator checkpoint 之前失敗。未設 `NCM_TOKENIZER` 時，`skill_chat.sh` 會在開啟任何 checkpoint 之前以狀態碼 2 退出（已記錄的真實失敗）。Office／GUI 技能是規劃-only，不能產出檔案或驅動瀏覽器；因果技能不能跑估計器；技能 `tool` 提示不取代工具路由；沒有第二套 orchestrator。官方觸發詞是英文，純繁體中文且不含那些英文片語的提示，依規則可能選到「無」——這是刻意的邊角，不是庫損壞。請勿修改 GitHub、權重、線上 Grok Bot 技能庫或 ncm-iwsp-gpt1 倉庫來「通過」這些案例。

## 檔案與案例數

| 檔案 | 案例數 | 編號範圍 | 說明 |
| --- | ---: | --- | --- |
| `test-cass-skills-flag-default-off.md` | 10 | TC-001–TC-010 | 技能旗標預設關閉 |
| `test-cass-skills-dir-vs-config.md` | 10 | TC-011–TC-020 | 技能目錄旗標與設定檔 |
| `test-cass-discovery-and-frontmatter.md` | 10 | TC-021–TC-030 | 發現與 frontmatter 校驗 |
| `test-cass-selection.md` | 12 | TC-031–TC-042 | 技能選取規則 |
| `test-cass-body-loading-and-cap.md` | 10 | TC-043–TC-052 | 正文載入、1500 字元上限與 generator 隔離 |
| `test-cass-thinking-plus-skills.md` | 8 | TC-053–TC-060 | thinking 與 skills 同時開啟 |
| `test-cass-tools-plus-skills.md` | 10 | TC-061–TC-070 | 工具與技能同時適用 |
| `test-cass-stop-conditions.md` | 8 | TC-071–TC-078 | 問候、拒絕與澄清停止條件 |
| `test-cass-invalid-library.md` | 10 | TC-079–TC-088 | 無效技能庫 |
| `test-cass-official-01-chat-unchanged.md` | 8 | TC-089–TC-096 | 官方 0.1 聊天維持不變 |
| `test-cass-skill-chat-sh-wiring.md` | 4 | TC-097–TC-100 | skill_chat.sh 配線與缺失 checkpoint 失敗模式 |
| `test-cass-pdf.md` | 4 | TC-101–TC-104 | 官方技能 pdf |
| `test-cass-docx.md` | 4 | TC-105–TC-108 | 官方技能 docx |
| `test-cass-xlsx.md` | 4 | TC-109–TC-112 | 官方技能 xlsx |
| `test-cass-frontend-design.md` | 4 | TC-113–TC-116 | 官方技能 frontend-design |
| `test-cass-dataviz.md` | 4 | TC-117–TC-120 | 官方技能 dataviz |
| `test-cass-web-gui-tester.md` | 4 | TC-121–TC-124 | 官方技能 web-gui-tester |
| `test-cass-systems-thinking.md` | 4 | TC-125–TC-128 | 官方技能 systems-thinking |
| `test-cass-structured-problem-framing.md` | 4 | TC-129–TC-132 | 官方技能 structured-problem-framing |
| `test-cass-unknown-situation-handler.md` | 4 | TC-133–TC-136 | 官方技能 unknown-situation-handler |
| `test-cass-thinking-model.md` | 4 | TC-137–TC-140 | 官方技能 thinking-model |
| `test-cass-plan-then-act.md` | 4 | TC-141–TC-144 | 官方技能 plan-then-act |
| `test-cass-requirements-clarification-first.md` | 4 | TC-145–TC-148 | 官方技能 requirements-clarification-first |
| `test-cass-formal-vs-gray-inference.md` | 4 | TC-149–TC-152 | 官方技能 formal-vs-gray-inference |
| `test-cass-evidence-gated-claims.md` | 4 | TC-153–TC-156 | 官方技能 evidence-gated-claims |
| `test-cass-adversarial-assumption-challenge.md` | 4 | TC-157–TC-160 | 官方技能 adversarial-assumption-challenge |
| `test-cass-reasoning-effort-selection.md` | 4 | TC-161–TC-164 | 官方技能 reasoning-effort-selection |
| `test-cass-untrusted-content-discipline.md` | 4 | TC-165–TC-168 | 官方技能 untrusted-content-discipline |
| `test-cass-memory-hygiene.md` | 4 | TC-169–TC-172 | 官方技能 memory-hygiene |
| `test-cass-deep-research-protocol.md` | 4 | TC-173–TC-176 | 官方技能 deep-research-protocol |
| `test-cass-source-evaluation-and-citation.md` | 4 | TC-177–TC-180 | 官方技能 source-evaluation-and-citation |
| `test-cass-research-report-structure.md` | 4 | TC-181–TC-184 | 官方技能 research-report-structure |
| `test-cass-multi-angle-review.md` | 4 | TC-185–TC-188 | 官方技能 multi-angle-review |
| `test-cass-observe-behavior-verification.md` | 4 | TC-189–TC-192 | 官方技能 observe-behavior-verification |
| `test-cass-systematic-instrumented-debug.md` | 4 | TC-193–TC-196 | 官方技能 systematic-instrumented-debug |
| `test-cass-defensive-change-security-review.md` | 4 | TC-197–TC-200 | 官方技能 defensive-change-security-review |
| `test-cass-reproducibility-hygiene.md` | 4 | TC-201–TC-204 | 官方技能 reproducibility-hygiene |
| `test-cass-causal-command-reasoner.md` | 4 | TC-205–TC-208 | 官方技能 causal-command-reasoner |
| `test-cass-estimand-clarification.md` | 4 | TC-209–TC-212 | 官方技能 estimand-clarification |
| `test-cass-dag-first-identification.md` | 4 | TC-213–TC-216 | 官方技能 dag-first-identification |
| `test-cass-calibrated-causal-language.md` | 4 | TC-217–TC-220 | 官方技能 calibrated-causal-language |
| `test-cass-causal-detective.md` | 4 | TC-221–TC-224 | 官方技能 causal-detective |
| `test-cass-prior-elicitation.md` | 4 | TC-225–TC-228 | 官方技能 prior-elicitation |
| `test-cass-bayesian-estimation-gates.md` | 4 | TC-229–TC-232 | 官方技能 bayesian-estimation-gates |
| `test-cass-bayesian-workflow.md` | 4 | TC-233–TC-236 | 官方技能 bayesian-workflow |
| `test-cass-causal-refutation-and-sensitivity.md` | 4 | TC-237–TC-240 | 官方技能 causal-refutation-and-sensitivity |
| `test-cass-algorithms.md` | 4 | TC-241–TC-244 | 官方技能 algorithms |
| `test-cass-advanced-data-structures.md` | 4 | TC-245–TC-248 | 官方技能 advanced-data-structures |
| `test-cass-sorting-algorithms.md` | 4 | TC-249–TC-252 | 官方技能 sorting-algorithms |
| `test-cass-graph-algorithms.md` | 4 | TC-253–TC-256 | 官方技能 graph-algorithms |
| `test-cass-string-algorithms.md` | 4 | TC-257–TC-260 | 官方技能 string-algorithms |
| `test-cass-trees-and-heaps.md` | 4 | TC-261–TC-264 | 官方技能 trees-and-heaps |
| `test-cass-dynamic-programming.md` | 4 | TC-265–TC-268 | 官方技能 dynamic-programming |
| `test-cass-parameterized-algorithms.md` | 4 | TC-269–TC-272 | 官方技能 parameterized-algorithms |
| `test-cass-computer-vision-algorithms.md` | 4 | TC-273–TC-276 | 官方技能 computer-vision-algorithms |
| `test-cass-data-mining-algorithms.md` | 4 | TC-277–TC-280 | 官方技能 data-mining-algorithms |
| `test-cass-game-algorithms.md` | 4 | TC-281–TC-284 | 官方技能 game-algorithms |
| `test-cass-robotics-algorithms.md` | 4 | TC-285–TC-288 | 官方技能 robotics-algorithms |
| `test-cass-signal-algorithms.md` | 4 | TC-289–TC-292 | 官方技能 signal-algorithms |
| `test-cass-metaheuristics-swarm.md` | 4 | TC-293–TC-296 | 官方技能 metaheuristics-swarm |
| `test-cass-agi-architectures.md` | 4 | TC-297–TC-300 | 官方技能 agi-architectures |
| **合計** | **300** | TC-001–TC-300 | 必須剛好 300 |

Grand total: **300**（必須等於 300）。

核對腳本：同目錄 `check_test_cases.py`。產生用原始資料在 `_src/`，可忽略；交付物是本索引與所有 `test-cass-*.md`。

