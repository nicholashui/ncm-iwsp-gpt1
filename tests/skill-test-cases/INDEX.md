# Model N 0.2 skill test-case index

> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen Model N 0.2 dialogue path as the system under test.
>
> - tokenizer: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-tokenizer\full-100k-fp32-finish\model-n-0.2-tokenizer\tokenizer_iwsp.pt` (SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)
> - prefix-head: `E:\Project\ncm-iwsp-gpt1-model-n-0.2-prefix-head\prefix_level0.pt` (step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)
> - generator: `E:\Project\ncm-iwsp-gpt1-model-n-0.2\latest.pt` (adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)
> - Infini (only when a case needs it): `E:\Project\ncm-iwsp-gpt1-model-n-0.2-infini\latest.pt` (step 30000)
>
> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, that is a source-constant check, not a redirect of the system under test back to 0.1.

This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. Official 0.1 chat, splice10, and weights must not be changed by these cases. Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; do not treat expected behavior as actual model output, token counts, or scores. Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) (merge `1fc681e`, 2026-12-01 23:21 HKT) and [PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) (merge `2b4260e`, 2026-12-02 07:25 HKT).

## Notes for NCM iWSP GPT1 Tester

These cases originally numbered 300 (TC-001 to TC-300). After Nicholas ordered on 2026-12-11 that non-English cases must not be tested, the 49 Traditional Chinese prompt cases were removed, leaving 251 cases. The original cases covered merged PR #19 (decode-side --skills preview off by default; scripts/skill_chat.sh only adds --skills on top of scripts/official_chat.sh; official 0.1 chat stays temperature 0 with thinking/tools/skills off; MODEL_NAME remains Model N 0.2) and PR #22 (the 50-item official library under repo-root skills/<slug>/SKILL.md). Run them on a machine with a full checkpoint that is not occupying a training GPU; live skill_chat.sh generation has not been run, so this directory has no invented model outputs or scores. Selection order: triggers first (longer hits win), then distinctive description overlap, then skill name; ties break by lexicographically first name. Discovery reads frontmatter only; after a hit, at most 1500 UTF-8 characters of body load into the ~2048-token planner; the 512-token generator does not receive that body. Greeting/refusal/clarification do not load skills; when --skills is off, do not read SKILL.md; invalid libraries must fail before opening the generator checkpoint. If NCM_TOKENIZER is unset, skill_chat.sh exits with status 2 before opening any checkpoint (a recorded real failure). Office/GUI skills are planning-only and cannot produce files or drive a browser; causal skills cannot run estimators; skill tool hints do not replace tool routing; there is no second orchestrator. Official triggers are English. Do not modify GitHub, weights, the live Grok Bot skill library, or the ncm-iwsp-gpt1 repo to pass these cases.

## Files and case counts

| File | Cases | ID range | Description |
| --- | ---: | --- | --- |
| `test-cass-skills-flag-default-off.md` | 10 | TC-001–TC-010 | Test case: Skill flag is turned off by default |
| `test-cass-skills-dir-vs-config.md` | 10 | TC-011–TC-020 | Test Case: Skill Catalog Flags and Profiles |
| `test-cass-discovery-and-frontmatter.md` | 10 | TC-021–TC-030 | Test case: discovery and frontmatter verification |
| `test-cass-selection.md` | 12 | TC-031–TC-042 | Test case: Skill selection rules |
| `test-cass-body-loading-and-cap.md` | 10 | TC-043–TC-052 | Test case: text loading, 1500 character limit and generator isolation |
| `test-cass-thinking-plus-skills.md` | 8 | TC-053–TC-060 | Test case: thinking and skills are turned on at the same time |
| `test-cass-tools-plus-skills.md` | 10 | TC-061–TC-070 | Test case: Tools and skills are applicable at the same time |
| `test-cass-stop-conditions.md` | 8 | TC-071–TC-078 | Test Case: Greeting, Rejection and Clarification Stop Conditions |
| `test-cass-invalid-library.md` | 10 | TC-079–TC-088 | Test case: Invalid skill library |
| `test-cass-official-01-chat-unchanged.md` | 8 | TC-089–TC-096 | Test case: Official 0.1 Chat remains unchanged |
| `test-cass-skill-chat-sh-wiring.md` | 4 | TC-097–TC-100 | Test case: skill_chat.sh wiring and missing checkpoint failure mode |
| `test-cass-pdf.md` | 3 | TC-101–TC-103 | official skill pdf |
| `test-cass-docx.md` | 3 | TC-105–TC-107 | official skill docx |
| `test-cass-xlsx.md` | 3 | TC-109–TC-111 | official skill xlsx |
| `test-cass-frontend-design.md` | 3 | TC-113–TC-115 | official skill frontend-design |
| `test-cass-dataviz.md` | 3 | TC-117–TC-119 | official skill dataviz |
| `test-cass-web-gui-tester.md` | 3 | TC-121–TC-123 | official skill web-gui-tester |
| `test-cass-systems-thinking.md` | 3 | TC-125–TC-127 | official skill systems-thinking |
| `test-cass-structured-problem-framing.md` | 3 | TC-129–TC-131 | official skill structured-problem-framing |
| `test-cass-unknown-situation-handler.md` | 4 | TC-133–TC-136 | official skill unknown-situation-handler |
| `test-cass-thinking-model.md` | 3 | TC-137–TC-139 | official skill thinking-model |
| `test-cass-plan-then-act.md` | 3 | TC-141–TC-143 | official skill plan-then-act |
| `test-cass-requirements-clarification-first.md` | 3 | TC-145–TC-147 | official skill requirements-clarification-first |
| `test-cass-formal-vs-gray-inference.md` | 3 | TC-149–TC-151 | official skill formal-vs-gray-inference |
| `test-cass-evidence-gated-claims.md` | 3 | TC-153–TC-155 | official skill evidence-gated-claims |
| `test-cass-adversarial-assumption-challenge.md` | 3 | TC-157–TC-159 | official skill adversarial-assumption-challenge |
| `test-cass-reasoning-effort-selection.md` | 3 | TC-161–TC-163 | official skill reasoning-effort-selection |
| `test-cass-untrusted-content-discipline.md` | 3 | TC-165–TC-167 | official skill untrusted-content-discipline |
| `test-cass-memory-hygiene.md` | 3 | TC-169–TC-171 | official skill memory-hygiene |
| `test-cass-deep-research-protocol.md` | 3 | TC-173–TC-175 | official skill deep-research-protocol |
| `test-cass-source-evaluation-and-citation.md` | 3 | TC-177–TC-179 | official skill source-evaluation-and-citation |
| `test-cass-research-report-structure.md` | 3 | TC-181–TC-183 | official skill research-report-structure |
| `test-cass-multi-angle-review.md` | 3 | TC-185–TC-187 | official skill multi-angle-review |
| `test-cass-observe-behavior-verification.md` | 3 | TC-189–TC-191 | official skill observe-behavior-verification |
| `test-cass-systematic-instrumented-debug.md` | 3 | TC-193–TC-195 | official skill systematic-instrumented-debug |
| `test-cass-defensive-change-security-review.md` | 3 | TC-197–TC-199 | official skill defensive-change-security-review |
| `test-cass-reproducibility-hygiene.md` | 3 | TC-201–TC-203 | official skill reproducibility-hygiene |
| `test-cass-causal-command-reasoner.md` | 3 | TC-205–TC-207 | official skill causal-command-reasoner |
| `test-cass-estimand-clarification.md` | 3 | TC-209–TC-211 | official skill estimand-clarification |
| `test-cass-dag-first-identification.md` | 3 | TC-213–TC-215 | official skill dag-first-identification |
| `test-cass-calibrated-causal-language.md` | 3 | TC-217–TC-219 | official skill calibrated-causal-language |
| `test-cass-causal-detective.md` | 3 | TC-221–TC-223 | official skill causal-detective |
| `test-cass-prior-elicitation.md` | 3 | TC-225–TC-227 | official skill prior-elicitation |
| `test-cass-bayesian-estimation-gates.md` | 3 | TC-229–TC-231 | official skill bayesian-estimation-gates |
| `test-cass-bayesian-workflow.md` | 3 | TC-233–TC-235 | official skill bayesian-workflow |
| `test-cass-causal-refutation-and-sensitivity.md` | 3 | TC-237–TC-239 | official skill causal-refutation-and-sensitivity |
| `test-cass-algorithms.md` | 3 | TC-241–TC-243 | official skill algorithms |
| `test-cass-advanced-data-structures.md` | 3 | TC-245–TC-247 | official skill advanced-data-structures |
| `test-cass-sorting-algorithms.md` | 3 | TC-249–TC-251 | official skill sorting-algorithms |
| `test-cass-graph-algorithms.md` | 3 | TC-253–TC-255 | official skill graph-algorithms |
| `test-cass-string-algorithms.md` | 3 | TC-257–TC-259 | official skill string-algorithms |
| `test-cass-trees-and-heaps.md` | 3 | TC-261–TC-263 | official skill trees-and-heaps |
| `test-cass-dynamic-programming.md` | 3 | TC-265–TC-267 | official skill dynamic-programming |
| `test-cass-parameterized-algorithms.md` | 3 | TC-269–TC-271 | official skill parameterized-algorithms |
| `test-cass-computer-vision-algorithms.md` | 3 | TC-273–TC-275 | official skill computer-vision-algorithms |
| `test-cass-data-mining-algorithms.md` | 3 | TC-277–TC-279 | official skill data-mining-algorithms |
| `test-cass-game-algorithms.md` | 3 | TC-281–TC-283 | official skill game-algorithms |
| `test-cass-robotics-algorithms.md` | 3 | TC-285–TC-287 | official skill robotics-algorithms |
| `test-cass-signal-algorithms.md` | 3 | TC-289–TC-291 | official skill signal-algorithms |
| `test-cass-metaheuristics-swarm.md` | 3 | TC-293–TC-295 | official skill metaheuristics-swarm |
| `test-cass-agi-architectures.md` | 3 | TC-297–TC-299 | official skill agi-architectures |
| **Total** | **251** | TC-001 to TC-300 with 49 non-English cases removed | IDs preserved; non-English prompt cases removed |

Grand total: **251** (49 non-English prompt cases removed; remaining IDs unchanged).

Checker: check_test_cases.py in this directory. Generator sources live under _src/ and may be ignored; deliverables are this index and all test-cass-*.md files.

