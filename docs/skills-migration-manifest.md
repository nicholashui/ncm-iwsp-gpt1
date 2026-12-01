# Model N 0.2 skill pack manifest

Generated: 2026-12-02 07:15 HKT（香港時間）

Pack directory: `/workspace/ncm-n02-skills-migration/skills/`

Live skills under `/home/box/agent-data/workflows/` and all Cursor-managed or plugin skills were not modified. This pack is not a PR and was not written into any model weights.

## Counts

- Catalog items reviewed: **511** (the 511-item inventory)
- Live user-library skills reviewed: **68**
- Manifest rows: **579** (511 catalog + 68 live; the 9 portable skills appear in both sources)
- Included (required portable 9): **9**
- Compressed from installed: **41**
- Pack total (SKILL.md files): **50**
- Catalog excluded: **502**
- Live excluded (installed but not packed): **18**
- Body size (UTF-8, text after closing frontmatter, leading newline stripped): min 538, max 1498 (cap 1500)

### Excluded by reason bucket

| Bucket | Rows |
| --- | ---: |
| platform_locked | 229 |
| pstack_plugin | 99 |
| connector | 59 |
| duplicate | 38 |
| cursor_managed | 32 |
| site_playbook | 22 |
| book_prose | 21 |
| library_tool_locked | 7 |
| covered_by_included_skill | 6 |
| requires_unavailable_runtime | 3 |
| cursor_managed_or_plugin | 2 |
| grok_bot_or_github_only | 1 |
| not_procedure_guidance | 1 |

## Included slugs (9, required portable)

- `pdf` — 1193 UTF-8 characters
- `docx` — 1035 UTF-8 characters
- `xlsx` — 1019 UTF-8 characters
- `frontend-design` — 1084 UTF-8 characters
- `dataviz` — 1089 UTF-8 characters
- `web-gui-tester` — 1013 UTF-8 characters
- `systems-thinking` — 1120 UTF-8 characters
- `structured-problem-framing` — 1462 UTF-8 characters
- `unknown-situation-handler` — 1496 UTF-8 characters

## Compressed-from-installed slugs

- `thinking-model` — 1389 UTF-8 characters
- `plan-then-act` — 752 UTF-8 characters
- `requirements-clarification-first` — 872 UTF-8 characters
- `formal-vs-gray-inference` — 863 UTF-8 characters
- `evidence-gated-claims` — 684 UTF-8 characters
- `adversarial-assumption-challenge` — 793 UTF-8 characters
- `reasoning-effort-selection` — 751 UTF-8 characters
- `untrusted-content-discipline` — 737 UTF-8 characters
- `memory-hygiene` — 665 UTF-8 characters
- `deep-research-protocol` — 814 UTF-8 characters
- `source-evaluation-and-citation` — 640 UTF-8 characters
- `research-report-structure` — 583 UTF-8 characters
- `multi-angle-review` — 640 UTF-8 characters
- `observe-behavior-verification` — 707 UTF-8 characters
- `systematic-instrumented-debug` — 650 UTF-8 characters
- `defensive-change-security-review` — 743 UTF-8 characters
- `reproducibility-hygiene` — 605 UTF-8 characters
- `causal-command-reasoner` — 1498 UTF-8 characters
- `estimand-clarification` — 669 UTF-8 characters
- `dag-first-identification` — 817 UTF-8 characters
- `calibrated-causal-language` — 873 UTF-8 characters
- `causal-detective` — 813 UTF-8 characters
- `prior-elicitation` — 823 UTF-8 characters
- `bayesian-estimation-gates` — 883 UTF-8 characters
- `bayesian-workflow` — 860 UTF-8 characters
- `causal-refutation-and-sensitivity` — 898 UTF-8 characters
- `algorithms` — 1191 UTF-8 characters
- `advanced-data-structures` — 635 UTF-8 characters
- `sorting-algorithms` — 622 UTF-8 characters
- `graph-algorithms` — 635 UTF-8 characters
- `string-algorithms` — 538 UTF-8 characters
- `trees-and-heaps` — 561 UTF-8 characters
- `dynamic-programming` — 574 UTF-8 characters
- `parameterized-algorithms` — 572 UTF-8 characters
- `computer-vision-algorithms` — 575 UTF-8 characters
- `data-mining-algorithms` — 562 UTF-8 characters
- `game-algorithms` — 618 UTF-8 characters
- `robotics-algorithms` — 586 UTF-8 characters
- `signal-algorithms` — 593 UTF-8 characters
- `metaheuristics-swarm` — 628 UTF-8 characters
- `agi-architectures` — 716 UTF-8 characters

## Wanted to include from the live library but could not

| Skill | Bucket | Reason |
| --- | --- | --- |
| `load-skills-from-github` | grok_bot_or_github_only | Loads skills from GitHub with install paths this model does not have; cannot be rewritten as N 0.2 guidance without inventing a new loader. |
| `subagent-phase-workflows` | requires_unavailable_runtime | Depends on dispatching subagents, which N 0.2 does not provide. |
| `model-council-synthesis` | requires_unavailable_runtime | Depends on multiple model backends; N 0.2 is a single model. |
| `chat-skill` | not_procedure_guidance | Casual small-talk skill; would compete for the single loaded slot and is not procedure/reasoning guidance for N 0.2. |
| `video-consistency-reverse` | requires_unavailable_runtime | Needs media/video tools this model does not have; cannot usefully become a text-only procedure. |
| `pymc-mlflow` | library_tool_locked | MLflow tracking workflow this model cannot run; logging guidance is covered at a high level by reproducibility-hygiene. |
| `pytensor-workflows` | library_tool_locked | PyTensor compile/debug workflow this model cannot run. |
| `example-datasets` | library_tool_locked | Package dataset loader this model cannot execute. |
| `amortized-workflow` | library_tool_locked | BayesFlow training workflow this model cannot run. |
| `pathmc` | covered_by_included_skill | PathMC DSL this model cannot run; causal staging is in causal-command-reasoner. |
| `pathmc-structural-models` | covered_by_included_skill | PathMC structural models cannot be executed here; covered by causal-command-reasoner. |
| `pymc-modeling` | covered_by_included_skill | PyMC implementation skill; method guidance is compressed into bayesian-workflow and bayesian-estimation-gates. |
| `arviz-diagnostics` | covered_by_included_skill | ArviZ-specific diagnostics; gates are in bayesian-estimation-gates. |
| `causal-inference` | covered_by_included_skill | Overlaps the causal orchestrator; not included as a second orchestrator. Use causal-command-reasoner. |
| `causalpy-quasi-experiments` | library_tool_locked | CausalPy experiment classes this model cannot run; design choice stays in causal-command-reasoner Stage 3. |
| `choosing-causalpy-methods` | library_tool_locked | CausalPy method picker this model cannot execute; covered by causal-command-reasoner Stage 3. |
| `running-causalpy-experiments` | library_tool_locked | CausalPy runner this model cannot execute. |
| `running-placebo-analysis` | covered_by_included_skill | Placebo analysis is covered by causal-refutation-and-sensitivity. |

## Validation

All pack SKILL.md files have closed frontmatter, `name` equal to the directory slug, a non-empty body, legal or omitted `tool`, and body length ≤ 1500 UTF-8 characters (Python `len(body.encode('utf-8'))`).

N 0.2 tools allowed in frontmatter only: `web_search`, `fetch_url`, `calculator`, `current_datetime`. Only `deep-research-protocol` sets `tool: web_search`. Office and browser skills have no `tool` field and state that this model cannot produce files or drive a browser.

## Catalog and live rows

See `manifest.json` for one row per catalog item and one row per live skill, with disposition and reason.
