# -*- coding: utf-8 -*-
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (
    HEADER_NOTE,
    OFFICIAL_SLUGS,
    ROOT,
    choose,
    extract_prompt,
    load_metas,
    render_file,
)
from platform_cases import FILES as PLATFORM_FILES
from skill_cases import RAW
from skill_cases import file_intro as skill_intro

KIND_LABEL = {
    "portable office": "portable / office planning",
    "portable design": "portable / design planning",
    "portable GUI": "portable / GUI planning",
    "portable framing": "portable / problem framing",
    "compressed": "compressed",
    "compressed causal": "compressed / causal and Bayesian",
    "compressed algorithms": "compressed / algorithms",
}

NOTES = (
"These 300 cases cover merged PR #19 (decode-side --skills preview off by default; "
"scripts/skill_chat.sh only adds --skills on top of scripts/official_chat.sh; "
"official 0.1 chat stays temperature 0 with thinking/tools/skills off; MODEL_NAME remains Model N 0.2) "
"and PR #22 (the 50-item official library under repo-root skills/<slug>/SKILL.md). "
"Run them on a machine with a full checkpoint that is not occupying a training GPU; live skill_chat.sh "
"generation has not been run, so this directory has no invented model outputs or scores. "
"Selection order: triggers first (longer hits win), then distinctive description overlap, then skill name; "
"ties break by lexicographically first name. Discovery reads frontmatter only; after a hit, at most 1500 UTF-8 "
"characters of body load into the ~2048-token planner; the 512-token generator does not receive that body. "
"Greeting/refusal/clarification do not load skills; when --skills is off, do not read SKILL.md; "
"invalid libraries must fail before opening the generator checkpoint. "
"If NCM_TOKENIZER is unset, skill_chat.sh exits with status 2 before opening any checkpoint "
"(a recorded real failure). Office/GUI skills are planning-only and cannot produce files or drive a browser; "
"causal skills cannot run estimators; skill tool hints do not replace tool routing; there is no second orchestrator. "
"Official triggers are English; a pure Traditional Chinese prompt without those English phrases may select none---"
"that is an intentional edge case, not a broken library. "
"Do not modify GitHub, weights, the live Grok Bot skill library, or the ncm-iwsp-gpt1 repo to pass these cases."
)


def skill_files():
    out = []
    seen = set()
    for slug, kind, items in RAW:
        cases = []
        for item in items:
            prompt = item["prompt"]
            cid = item.get("id")
            if not cid:
                raise SystemExit(f"missing explicit id for skill case {slug!r} {item.get("title")!r}")
            if cid in seen:
                raise SystemExit(f"duplicate id {cid}")
            seen.add(cid)
            expected = item["expected"]
            if expected in ("\u7121", "\u65e0"):
                expected = "none"
            cases.append({
                "id": cid,
                "title": item["title"],
                "feature": slug,
                "preconditions": item["pre"],
                "input": f"User prompt:`{prompt}`",
                "expected_skill": expected,
                "expected_behavior": item["behavior"],
                "pass_criteria": item["criteria"],
                "library": "official",
                "score_prompt": prompt,
            })
        out.append({
            "filename": f"test-cass-{slug}.md",
            "title": f"Test cases: official skill {slug}",
            "intro": skill_intro(slug, KIND_LABEL.get(kind, kind)),
            "cases": cases,
            "slug": slug,
        })
    return out

def preflight(all_files, metas):
    errors = []
    official_prompts = []
    for f in all_files:
        for c in f['cases']:
            prompt = c.get('score_prompt')
            if prompt is None:
                prompt = extract_prompt(c['input'])
                c['score_prompt'] = prompt
            lib = c.get('library')
            exp = c['expected_skill']
            if c.get('skip_score') or lib != 'official' or prompt is None:
                continue
            winner, detail = choose(prompt, metas)
            expected = None if exp in ('\u7121', '\u65e0', 'none', '') else exp
            if winner != expected:
                top = sorted(((sc, slug) for slug, sc in detail.items() if sc != (0, 0, 0)), reverse=True)[:5]
                errors.append(f"{c['id']} {f['filename']}: expected {expected!r}, scored {winner!r}, prompt={prompt!r}, top={top}")
            official_prompts.append((c, prompt, winner, detail))
    return errors, official_prompts


def write_index(files):
    total = 0
    lines = ['# Model N 0.2 skill test-case index', '', HEADER_NOTE, '', '## Notes for NCM iWSP GPT1 Tester', '', NOTES, '', '## Files and case counts', '', '| File | Cases | ID range | Description |', '| --- | ---: | --- | --- |']
    for f in files:
        ids = [c['id'] for c in f['cases']]
        count = len(ids)
        total += count
        lo, hi = ids[0], ids[-1]
        note = f['title'].replace('Test cases: ', '').replace('\u6e2c\u8a66\u6848\u4f8b：', '')
        lines.append('| ' + chr(96) + f['filename'] + chr(96) + f' | {count} | {lo}–{hi} | {note} |')
    lines += [f'| **Total** | **{total}** | TC-001 onward (gaps where non-English cases were removed) | IDs preserved; non-English prompt cases removed |', '', f'Grand total: **{total}** (non-English prompt edge cases removed; remaining IDs unchanged).', '', 'Checker: check_test_cases.py in this directory. Generator sources live under _src/ and may be ignored; deliverables are this index and all test-cass-*.md files.', '']
    if total < 1:
        raise SystemExit(f'INDEX total {total} invalid')
    (ROOT / 'INDEX.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return total


def main():
    metas = load_metas()
    assert set(metas) == set(OFFICIAL_SLUGS), (set(OFFICIAL_SLUGS) - set(metas), set(metas) - set(OFFICIAL_SLUGS))
    skill_fs = skill_files()
    all_files = PLATFORM_FILES + skill_fs
    for f in all_files:
        for c in f['cases']:
            if c.get('expected_skill') in ('\u7121', '\u65e0'):
                c['expected_skill'] = 'none'
            inp = c.get('input') or ''
            if inp.startswith('\u4f7f\u7528\u8005\u63d0\u793a'):
                c['input'] = 'User prompt' + inp[len('\u4f7f\u7528\u8005\u63d0\u793a'):]
    errors, _ = preflight(all_files, metas)
    if errors:
        print('PREFLIGHT FAILURES:', len(errors))
        for e in errors:
            print(' -', e)
        raise SystemExit(1)
    ROOT.mkdir(parents=True, exist_ok=True)
    written = []
    for f in all_files:
        path = ROOT / f['filename']
        path.write_text(render_file(f['title'], f['intro'], f['cases']), encoding='utf-8')
        written.append((f['filename'], len(f['cases'])))
    write_index(all_files)
    print('wrote', len(written), 'feature files plus INDEX.md')
    for name, n in written:
        print(f'  {name}: {n}')


if __name__ == '__main__':
    main()
