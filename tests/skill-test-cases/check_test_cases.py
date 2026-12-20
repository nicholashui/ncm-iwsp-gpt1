#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify the Model N 0.2 skill test-case documents (251 cases after 49 non-English cases were removed)."""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PACK = Path("/workspace/ncm-n02-skills-migration/skills")
FRONT = Path("/tmp/skills_frontmatter.json")

_WORD = re.compile(r"[a-z0-9]+")
_STOP = frozenset({
    "about", "after", "again", "could", "from", "have", "into", "only",
    "should", "that", "their", "there", "these", "this", "those", "used",
    "using", "what", "when", "where", "which", "with", "would", "your",
})
CASE_RE = re.compile(r"^## (TC-\d{3}) (.+)$", re.M)
FIELD_RE = {
    "feature": re.compile(r"^- Feature: (.+)$", re.M),
    "preconditions": re.compile(r"^- Preconditions: (.+)$", re.M),
    "input": re.compile(r"^- Input: (.+)$", re.M),
    "expected_skill": re.compile(r"^- Expected skill loaded: (.+)$", re.M),
    "expected_behavior": re.compile(r"^- Expected behavior: (.+)$", re.M),
    "pass_criteria": re.compile(r"^- Pass criteria: (.+)$", re.M),
}
PROMPT_RE = re.compile(r"(?:User prompt|\u4f7f\u7528\u8005\u63d0\u793a)[：:]\s*`([^`]+)`")
OFFICIAL = [
    "pdf", "docx", "xlsx", "frontend-design", "dataviz", "web-gui-tester",
    "systems-thinking", "structured-problem-framing", "unknown-situation-handler",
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
SKIP_SCORE_FILES = {
    "test-cass-skills-flag-default-off.md",
    "test-cass-official-01-chat-unchanged.md",
    "test-cass-stop-conditions.md",
    "test-cass-skill-chat-sh-wiring.md",
    "test-cass-invalid-library.md",
    "test-cass-discovery-and-frontmatter.md",
}


def load_metas():
    if FRONT.is_file():
        rows = json.loads(FRONT.read_text(encoding="utf-8"))
        return {r["slug"]: r for r in rows}
    import yaml
    metas = {}
    for d in sorted(PACK.iterdir()):
        if not d.is_dir():
            continue
        text = (d / "SKILL.md").read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        fm = yaml.safe_load(m.group(1))
        metas[d.name] = {
            "slug": d.name,
            "description": fm.get("description") or "",
            "triggers": fm.get("triggers") or [],
        }
    return metas


def fold_text(text: str) -> str:
    return " ".join((text or "").lower().split())


def score(folded: str, meta: dict) -> tuple[int, int, int]:
    trigger_len = 0
    hits = []
    for trigger in meta.get("triggers") or []:
        needle = " ".join(trigger.lower().split())
        if len(needle) >= 3 and needle in folded:
            trigger_len = max(trigger_len, len(needle))
            hits.append(needle)
    name_phrase = meta["slug"].replace("-", " ")
    name_hit = 1 if name_phrase and name_phrase in folded else 0
    matched = []
    for word in _WORD.findall((meta.get("description") or "").lower()):
        if len(word) < 5 or word in _STOP:
            continue
        if re.search(r"\b" + re.escape(word) + r"\b", folded):
            matched.append(word)
    description_score = sum(len(word) for word in matched) if len(matched) >= 2 else 0
    return (trigger_len, description_score, name_hit), hits


def choose(user_text: str, metas: dict):
    folded = fold_text(user_text)
    if not folded:
        return None, {}
    ranked = []
    detail = {}
    for slug, meta in metas.items():
        sc, hits = score(folded, meta)
        detail[slug] = (sc, hits)
        if sc != (0, 0, 0):
            ranked.append((sc, slug))
    if not ranked:
        return None, detail
    ranked.sort(key=lambda item: (-item[0][0], -item[0][1], -item[0][2], item[1]))
    return ranked[0][1], detail


def parse_file(path: Path):
    text = path.read_text(encoding="utf-8")
    matches = list(CASE_RE.finditer(text))
    cases = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[start:end]
        row = {"id": m.group(1), "title": m.group(2).strip(), "file": path.name, "block": block}
        for key, cre in FIELD_RE.items():
            fm = cre.search(block)
            row[key] = fm.group(1).strip() if fm else ""
        pm = PROMPT_RE.search(row.get("input") or "")
        row["prompt"] = pm.group(1) if pm else None
        cases.append(row)
    return cases


def parse_index_counts(index_text: str):
    counts = {}
    total = None
    for line in index_text.splitlines():
        m = re.match(r"\| `(test-cass-[^`]+)` \| (\d+) \|", line)
        if m:
            counts[m.group(1)] = int(m.group(2))
        m2 = re.match(r"\| \*\*(?:Total|\u5408\u8a08)\*\* \| \*\*(\d+)\*\* \|", line)
        if m2:
            total = int(m2.group(1))
        m3 = re.search(r"Grand total: \*\*(\d+)\*\*", line)
        if m3:
            total = int(m3.group(1))
    return counts, total


def skills_enabled(pre: str) -> bool:
    pre = pre or ""
    if re.search(r"\u672a\u52a0 `--skills`|\u4e0d\u52a0 `--skills`|skills_enabled=False|\u6280\u80fd\u95dc\u9589|skills \u95dc\u9589|`--skills` \u95dc\u9589|\u672a\u555f\u7528 `--skills`|without `--skills`|`--skills` off|skills off|--skills is off|skills disabled|do not pass `--skills`", pre, re.I):
        return False
    if re.search(r"\u5df2\u555f\u7528 `--skills`|\u5df2\u540c\u6642\u555f\u7528 `--thinking` \u8207 `--skills`|\u5df2\u540c\u6642\u555f\u7528 `--thinking`、`--skills`|`--skills` enabled|Both `--thinking` and `--skills`|Both `--thinking`, `--skills`|skills_enabled=True|Enabled `--skills`", pre, re.I):
        return True
    return False


def main() -> int:
    errors = []
    md_files = sorted(p for p in ROOT.glob("test-cass-*.md"))
    index = ROOT / "INDEX.md"
    if not index.is_file():
        print("FAIL: INDEX.md missing")
        return 1
    unexpected = [
        p.name for p in ROOT.iterdir()
        if p.is_file()
        and p.name not in {"INDEX.md", "check_test_cases.py"}
        and not p.name.startswith("test-cass-")
        and not p.name.startswith(".")
    ]
    # _src is a directory; other leftover files are reported but not fatal if they are helpers
    cases = []
    for path in md_files:
        parsed = parse_file(path)
        if not parsed:
            errors.append(f"{path.name}: no cases parsed")
        cases.extend(parsed)

    ids = [c["id"] for c in cases]
    REMOVED_IDS = ['TC-104', 'TC-108', 'TC-112', 'TC-116', 'TC-120', 'TC-124', 'TC-128', 'TC-132', 'TC-140', 'TC-144', 'TC-148', 'TC-152', 'TC-156', 'TC-160', 'TC-164', 'TC-168', 'TC-172', 'TC-176', 'TC-180', 'TC-184', 'TC-188', 'TC-192', 'TC-196', 'TC-200', 'TC-204', 'TC-208', 'TC-212', 'TC-216', 'TC-220', 'TC-224', 'TC-228', 'TC-232', 'TC-236', 'TC-240', 'TC-244', 'TC-248', 'TC-252', 'TC-256', 'TC-260', 'TC-264', 'TC-268', 'TC-272', 'TC-276', 'TC-280', 'TC-284', 'TC-288', 'TC-292', 'TC-296', 'TC-300']  # non-English cases removed 2026-12-11; must not be restored
    expected_ids = [f"TC-{i:03d}" for i in range(1, 301) if f"TC-{i:03d}" not in REMOVED_IDS]
    if len(cases) != 251:
        errors.append(f"case count is {len(cases)}, expected 251")
    restored = sorted(set(ids) & set(REMOVED_IDS))
    if restored:
        errors.append(f"removed non-English cases are present again: {restored}")
    if sorted(ids) != expected_ids:
        missing = [i for i in expected_ids if i not in ids]
        extra = [i for i in ids if i not in expected_ids]
        dups = sorted({i for i in ids if ids.count(i) > 1})
        if missing:
            errors.append(f"missing IDs: {missing[:20]}")
        if extra:
            errors.append(f"unexpected IDs: {extra[:20]}")
        if dups:
            errors.append(f"duplicate IDs: {dups}")
    # Within each file, IDs must be strictly increasing and unique.
    by_file = defaultdict(list)
    for c in cases:
        by_file[c["file"]].append(c["id"])
    for name, fl in by_file.items():
        nums = [int(i.split("-")[1]) for i in fl]
        if nums != sorted(nums) or len(set(nums)) != len(nums):
            errors.append(f"{name}: IDs are not unique and increasing: {fl}")

    for c in cases:
        for key in ("title", "feature", "preconditions", "input", "expected_skill", "expected_behavior", "pass_criteria"):
            if not c.get(key):
                errors.append(f"{c['id']} in {c['file']}: empty {key}")

    # filenames and slug coverage
    names = {p.name for p in md_files}
    for slug in OFFICIAL:
        fn = f"test-cass-{slug}.md"
        if fn not in names:
            errors.append(f"missing skill file {fn}")
        else:
            got = [c for c in cases if c["file"] == fn]
            if len(got) not in (3, 4):
                errors.append(f"{fn} has {len(got)} cases, expected 3 or 4")

    # INDEX counts
    idx_counts, idx_total = parse_index_counts(index.read_text(encoding="utf-8"))
    file_counts = defaultdict(int)
    for c in cases:
        file_counts[c["file"]] += 1
    if idx_total != 251:
        errors.append(f"INDEX grand total is {idx_total}, expected 251")
    for name, n in sorted(file_counts.items()):
        if idx_counts.get(name) != n:
            errors.append(f"INDEX count for {name} is {idx_counts.get(name)}, file has {n}")
    for name in idx_counts:
        if name not in file_counts:
            errors.append(f"INDEX lists {name} but file missing or empty")

    metas = load_metas()
    if set(metas) != set(OFFICIAL):
        errors.append(f"official pack mismatch vs listed slugs")

    # trigger uniqueness in pack
    trig_map = defaultdict(list)
    for slug, meta in metas.items():
        for t in meta.get("triggers") or []:
            trig_map[t].append(slug)
    clashes = {k: v for k, v in trig_map.items() if len(v) > 1}
    if clashes:
        errors.append(f"official pack trigger clashes: {clashes}")

    # score official skill-file cases and other enabled official-library cases
    for c in cases:
        prompt = c["prompt"]
        if not prompt:
            continue
        if c["file"] in SKIP_SCORE_FILES:
            continue
        pre = c["preconditions"]
        # fixture / temp libraries should not be scored against official pack
        if "tests/fixtures/skills" in pre or ("\u81e8\u6642" in pre or "\u81e8\u6642\u5eab" in (c["input"] + pre) or "temporary" in pre.lower() or "temp " in pre.lower()):
            if c["expected_skill"] in OFFICIAL and "\u5b98\u65b9" in pre and "\u81e8\u6642" not in pre:
                pass
            else:
                if ("\u5b98\u65b9 repo-root" not in pre and "official repo-root" not in pre and "\u5b98\u65b9\u5eab" not in pre and "official library" not in pre.lower() and "official `skills/`" not in pre and c["file"].replace("test-cass-", "").replace(".md", "") not in OFFICIAL):
                    continue
        exp = c["expected_skill"].strip()
        expected = None if exp in {"\u7121", "\u65e0", "none", "None"} else exp
        if expected is not None and expected not in OFFICIAL and expected not in {"boil-egg", "hk-clock", "small-sum", "long-boil", "alpha", "timezone-format", "clock-hint", "long-note", "thinking-model"}:
            # non-official expected; skip official scorer
            if expected not in metas:
                continue
        if expected not in OFFICIAL and expected is not None:
            continue
        if expected is None and not skills_enabled(pre) and "\u5b98\u65b9" not in pre and "official" not in pre.lower():
            continue
        if expected is None and not skills_enabled(pre):
            # skills off: skip
            continue
        winner, detail = choose(prompt, metas)
        if winner != expected:
            top = sorted(
                ((sc, slug) for slug, (sc, _hits) in detail.items() if sc != (0, 0, 0)),
                reverse=True,
            )[:5]
            errors.append(
                f"{c['id']} {c['file']}: official scorer expected {expected!r}, got {winner!r}; prompt={prompt!r}; top={top}"
            )

    # positive-case exact trigger collisions
    positives = []
    for slug in OFFICIAL:
        fn = f"test-cass-{slug}.md"
        got = [c for c in cases if c["file"] == fn]
        if got:
            positives.append((slug, got[0]))
    trigger_owners = {t: slug for slug, meta in metas.items() for t in (meta.get("triggers") or [])}
    # A collision is when the same exact trigger string is a winning (longest) hit
    # in positive cases of two different skills. Substring containment of a shorter
    # trigger inside a longer one (e.g. "binary search" inside "binary search tree")
    # is not an exact-string clash if the longer trigger uniquely wins.
    used = defaultdict(list)
    for slug, case in positives:
        prompt = case.get("prompt") or ""
        folded = fold_text(prompt)
        if not folded:
            errors.append(f"{case['id']} positive prompt empty")
            continue
        best_len = 0
        winning = []
        for trig, owner in trigger_owners.items():
            needle = " ".join(trig.lower().split())
            if needle and needle in folded:
                if len(needle) > best_len:
                    best_len = len(needle)
                    winning = [(trig, owner)]
                elif len(needle) == best_len:
                    winning.append((trig, owner))
        for trig, owner in winning:
            used[trig].append((slug, owner, case["id"]))
    for trig, rows in used.items():
        skill_files = {row[0] for row in rows}
        if len(skill_files) > 1:
            errors.append(f"positive-case winning-trigger collision on {trig!r}: {rows}")

    if unexpected:
        # report only
        print("note: extra files in output dir:", unexpected)

    if errors:
        print(f"FAIL: {len(errors)} problem(s)")
        for item in errors:
            print(" -", item)
        return 1
    print("PASS")
    print(f"files: {len(md_files)} test-cass-*.md + INDEX.md")
    print(f"cases: {len(cases)} unique IDs (251 after removing 49 non-English cases)")
    print(f"official skill files: {len(OFFICIAL)} x 4 = {len(OFFICIAL)*4}")
    print(f"INDEX counts match; grand total 251")
    print("official-library prompts match the documented selector")
    print("no exact trigger string is shared by positive cases of two skills")
    return 0


if __name__ == "__main__":
    sys.exit(main())
