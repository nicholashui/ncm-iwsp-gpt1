# Model N 0.2 Agent Skills test case index

- **Location:** `/workspace/ncm-n02-skill-test-cases/`
- **Document status:** Test plan to be run, not a scorecard. The existence of any case does not mean that the current Model N 0.2 checkpoint, the official 0.1 path, unspliced G0, or splice10 has passed.
- **Scope:** The protocol and library behavior of PR #19 (decoding-side `--skills`, off by default) and PR #22 (the official 50-skill library at the repository root `skills/`).
- **Total number of cases:** Exactly **300** cases, listed in the `test-cass-*.md` files below (spelled cass, as requested by the user). Do not combine the 300 cases into a single file.
- **Does not replace:** `/workspace/as-test-plan.md` (`AS-T-0001`–`AS-T-1000`) is still a separate plan; this set uses `TC-…` identifiers, and the two must not be conflated as the same scorecard.
- **Language:** Titles, tasks, history, and expected results are in English; flags, paths, and skill slugs remain in English.
- **How to enable (when ready to run):** `scripts/skill_chat.sh --skills-dir skills`; a fixture example is `scripts/skill_chat.sh --skills-dir tests/fixtures/skills --prompt "How do I boil an egg?"`. Required environment variables: `NCM_TOKENIZER`, `NCM_FINETUNE`, `NCM_PREFIX_HEAD`, `NCM_PLANNER_DIR`.
- **Repository:** https://github.com/nicholashui/ncm-iwsp-gpt1 ; PR #19 was merged at 2026-12-01 23:21 (Hong Kong time) as `1fc681e`; PR #22 was merged at 2026-12-02 07:25 (Hong Kong time) as `2b4260e`.
- **Execution prohibitions:** When running these cases, do not deploy to splice10, do not train or change weights, and do not count a splice greeting as a G0 pass.

## Files and case counts

| File | Feature title | Identifier range | Cases |
| --- | --- | --- | ---: |
| `test-cass-skills-default-off.md` | Skill default off and enable flags | `TC-DFL-001–TC-DFL-018` | 18 |
| `test-cass-skill-discovery-and-index.md` | Skill discovery and indexing (frontmatter) | `TC-IDX-001–TC-IDX-022` | 22 |
| `test-cass-skill-selection.md` | Skill selection rules | `TC-SEL-001–TC-SEL-022` | 22 |
| `test-cass-skill-body-budget.md` | Skill body budget and planner / generator boundary | `TC-BDG-001–TC-BDG-016` | 16 |
| `test-cass-greeting-refusal-clarification.md` | Greetings, refusals, and clarifications must not read skill bodies | `TC-GRC-001–TC-GRC-016` | 16 |
| `test-cass-thinking-and-skills.md` | Thinking path and skill selection | `TC-THK-001–TC-THK-016` | 16 |
| `test-cass-tools-and-skills.md` | Using tools and skills together | `TC-TOL-001–TC-TOL-016` | 16 |
| `test-cass-invalid-library-fail-closed.md` | Invalid or missing skill libraries must fail closed | `TC-INV-001–TC-INV-016` | 16 |
| `test-cass-official-chat-isolation.md` | Official 0.1 chat isolation | `TC-ISO-001–TC-ISO-016` | 16 |
| `test-cass-skill-chat-cli.md` | skill_chat.sh command-line entry point | `TC-CLI-001–TC-CLI-016` | 16 |
| `test-cass-causal-command-reasoner.md` | Causal Command Reasoner (compressed Stage 0–6) | `TC-CCR-001–TC-CCR-026` | 26 |
| `test-cass-causal-identification.md` | Causal identification skill cluster | `TC-CID-001–TC-CID-016` | 16 |
| `test-cass-bayesian-workflow.md` | Bayesian workflow skill cluster | `TC-BAY-001–TC-BAY-014` | 14 |
| `test-cass-reasoning-and-review.md` | Reasoning, research, and review skill cluster | `TC-RRV-001–TC-RRV-018` | 18 |
| `test-cass-algorithms.md` | Algorithm and data structure skill cluster | `TC-ALG-001–TC-ALG-016` | 16 |
| `test-cass-planning-only-office-gui.md` | Office and interface skills are for planning only | `TC-PLN-001–TC-PLN-014` | 14 |
| `test-cass-meta-problem-framing.md` | Meta-problem framing skills | `TC-MFR-001–TC-MFR-010` | 10 |
| `test-cass-standing-constraints-and-non-goals.md` | Standing prohibitions and non-goals | `TC-STN-001–TC-STN-012` | 12 |
| **Total** |  |  | **300** |

## How to use

1. First read the short introduction of each file, then execute according to the rows in the table: read the prerequisites and task history, then pose the task or perform the specified static / probe check.
2. Compare against the "Expected result" and "Pass criteria" and tick off. If not run, mark "not yet measured". It is forbidden to treat this directory itself as proof of passing, and it is also forbidden to fabricate scores.
3. The expected results are written according to the protocol / official library contract, and do not claim that the current checkpoint has already achieved them.

