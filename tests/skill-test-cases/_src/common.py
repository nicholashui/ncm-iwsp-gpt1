# -*- coding: utf-8 -*-
"""Shared formatting, official-library scoring, and file writing."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path("/workspace/ncm-iwsp-gpt1-skill-test-cases")
PACK = Path("/workspace/ncm-n02-skills-migration/skills")
FRONT = Path("/tmp/skills_frontmatter.json")

_WORD = re.compile(r"[a-z0-9]+")
_STOP = frozenset(
    {
        "about", "after", "again", "could", "from", "have", "into", "only",
        "should", "that", "their", "there", "these", "this", "those", "used",
        "using", "what", "when", "where", "which", "with", "would", "your",
    }
)
FIELDS = (
    "id", "title", "feature", "preconditions", "input",
    "expected_skill", "expected_behavior", "pass_criteria",
)

PORTABLE = [
    "pdf", "docx", "xlsx", "frontend-design", "dataviz", "web-gui-tester",
    "systems-thinking", "structured-problem-framing", "unknown-situation-handler",
]
COMPRESSED = [
    "thinking-model", "plan-then-act", "requirements-clarification-first",
    "formal-vs-gray-inference", "evidence-gated-claims",
    "adversarial-assumption-challenge", "reasoning-effort-selection",
    "untrusted-content-discipline", "memory-hygiene", "deep-research-protocol",
    "source-evaluation-and-citation", "research-report-structure",
    "multi-angle-review", "observe-behavior-verification",
    "systematic-instrumented-debug", "defensive-change-security-review",
    "reproducibility-hygiene", "causal-command-reasoner",
    "estimand-clarification", "dag-first-identification",
    "calibrated-causal-language", "causal-detective", "prior-elicitation",
    "bayesian-estimation-gates", "bayesian-workflow",
    "causal-refutation-and-sensitivity", "algorithms",
    "advanced-data-structures", "sorting-algorithms", "graph-algorithms",
    "string-algorithms", "trees-and-heaps", "dynamic-programming",
    "parameterized-algorithms", "computer-vision-algorithms",
    "data-mining-algorithms", "game-algorithms", "robotics-algorithms",
    "signal-algorithms", "metaheuristics-swarm", "agi-architectures",
]
OFFICIAL_SLUGS = PORTABLE + COMPRESSED


def load_metas():
    rows = json.loads(FRONT.read_text(encoding="utf-8"))
    return {r["slug"]: r for r in rows}


def fold_text(text: str) -> str:
    return " ".join((text or "").lower().split())


def score(folded: str, meta: dict) -> tuple[int, int, int]:
    trigger_len = 0
    for trigger in meta.get("triggers") or []:
        needle = " ".join(trigger.lower().split())
        if len(needle) >= 3 and needle in folded:
            trigger_len = max(trigger_len, len(needle))
    name_phrase = meta["slug"].replace("-", " ")
    name_hit = 1 if name_phrase and name_phrase in folded else 0
    matched = []
    for word in _WORD.findall((meta.get("description") or "").lower()):
        if len(word) < 5 or word in _STOP:
            continue
        if re.search(r"\b" + re.escape(word) + r"\b", folded):
            matched.append(word)
    description_score = sum(len(word) for word in matched) if len(matched) >= 2 else 0
    return (trigger_len, description_score, name_hit)


def choose(user_text: str, metas: dict) -> tuple[str | None, dict]:
    folded = fold_text(user_text)
    if not folded:
        return None, {}
    ranked = []
    detail = {}
    for slug, meta in metas.items():
        sc = score(folded, meta)
        detail[slug] = sc
        if sc != (0, 0, 0):
            ranked.append((sc, slug))
    if not ranked:
        return None, detail
    ranked.sort(key=lambda item: (-item[0][0], -item[0][1], -item[0][2], item[1]))
    return ranked[0][1], detail


def extract_prompt(text: str) -> str | None:
    patterns = [
        r"User prompt[：:]\s*`([^`]+)`",
        r"\u4f7f\u7528\u8005\u63d0\u793a[：:]\s*`([^`]+)`",
        r"User prompt[：:]\s*「([^」]+)」",
        r"\u4f7f\u7528\u8005\u63d0\u793a[：:]\s*「([^」]+)」",
        r"User prompt[：:]\s*“([^”]+)”",
        r"\u4f7f\u7528\u8005\u63d0\u793a[：:]\s*“([^”]+)”",
        r"User prompt[：:]\s*\"([^\"]+)\"",
        r"\u4f7f\u7528\u8005\u63d0\u793a[：:]\s*\"([^\"]+)\"",
        r"prompt[：:=]\s*`([^`]+)`",
        r"--prompt\s+\"([^\"]+)\"",
        r"--prompt\s+'([^']+)'",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            return m.group(1).strip()
    return None


def render_case(case: dict) -> str:
    for key in FIELDS:
        if key not in case or str(case[key]).strip() == "":
            raise ValueError(f"missing {key} in {case.get('id')}")
    skill = case["expected_skill"]
    return (
        f"## {case['id']} {case['title']}\n"
        f"- Feature: {case['feature']}\n"
        f"- Preconditions: {case['preconditions']}\n"
        f"- Input: {case['input']}\n"
        f"- Expected skill loaded: {skill}\n"
        f"- Expected behavior: {case['expected_behavior']}\n"
        f"- Pass criteria: {case['pass_criteria']}\n"
    )


def render_file(title: str, intro: str, cases: list[dict]) -> str:
    parts = [f"# {title}\n", intro.rstrip() + "\n"]
    for case in cases:
        parts.append(render_case(case))
    return "\n".join(parts).rstrip() + "\n"


SUT_BANNER = (
    "> **System under test (from 2026-12-09): Model N 0.2.** When running this file, load Model N 0.2. "
    "Do not load the phase-3 tokenizer / prefix-head / dialogue generator, and do not treat the frozen "
    "Model N 0.2 dialogue path as the system under test.\n"
    ">\n"
    "> - tokenizer: `E:\\Project\\ncm-iwsp-gpt1-model-n-0.2-tokenizer\\full-100k-fp32-finish\\model-n-0.2-tokenizer\\tokenizer_iwsp.pt` "
    "(SHA256 `d7b595b5eb9892e99a40cb6b52ffb25e47924b7f4cd34909d80e625ef105c339`)\n"
    "> - prefix-head: `E:\\Project\\ncm-iwsp-gpt1-model-n-0.2-prefix-head\\prefix_level0.pt` "
    "(step 20000, SHA256 `ec40be37e4abf6d8a06d7343a9a1b1c85b572943c61428027905acb75fca1eb4`)\n"
    "> - generator: `E:\\Project\\ncm-iwsp-gpt1-model-n-0.2\\latest.pt` "
    "(adopted, step 108000, SHA256 `5c839e5653621f052c7383495b85ffe200dc00f87aafd4cebec61256007b7c14`)\n"
    "> - Infini (only when a case needs it): `E:\\Project\\ncm-iwsp-gpt1-model-n-0.2-infini\\latest.pt` (step 30000)\n"
    ">\n"
    "> `configs/target_phase3.yaml` is only an architecture config filename, not phase-3 weights. "
    "Recorded splice7–10 or official 0.1 scores in these files are historical and must not be rewritten. "
    "Do not modify official 0.1, `official_chat.sh`, splice10, or the frozen weights themselves. "
    "If a case still requires `MODEL_NAME` to be `Model N 0.2`, or `__version__` to be `0.1.0`, "
    "that is a source-constant check, not a redirect of the system under test back to 0.1."
)

HEADER_NOTE = (
    SUT_BANNER
    + "\n\n"
    + "This document is a test specification for **NCM iWSP GPT1 Tester**, not executed results. "
    "Official 0.1 chat, splice10, and weights must not be changed by these cases. "
    "Live `skill_chat.sh` generation has not been run yet on a machine with a full checkpoint; "
    "do not treat expected behavior as actual model output, token counts, or scores. "
    "Corresponds to merged [PR #19](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/19) "
    "(merge `1fc681e`, 2026-12-01 23:21 HKT) and "
    "[PR #22](https://github.com/nicholashui/ncm-iwsp-gpt1/pull/22) "
    "(merge `2b4260e`, 2026-12-02 07:25 HKT)."
)

PRE_OFFICIAL = (
    "`--skills` enabled; skill library is the official repo-root `skills/` (50 items, "
    "same as box path `/workspace/ncm-n02-skills-migration/skills/`). "
    "`--thinking` and `--tools` are off unless this case says otherwise. "
    "This case is a specification, not a previously run generation result."
)

PRE_OFFICIAL_THINKING = (
    "Both `--thinking` and `--skills` enabled; skill library is the official repo-root `skills/` (50 items). "
    "Selection should run after the thinking path expands the concept stage. "
    "This case is a specification, not a previously run generation result."
)

PRE_FIXTURE = (
    "`--skills` enabled; skill library is the unit-test fixture `tests/fixtures/skills/` "
    "(`boil-egg`, `hk-clock`, `small-sum`), not the official 50-item pack. "
    "This case is a specification, not a previously run generation result."
)
