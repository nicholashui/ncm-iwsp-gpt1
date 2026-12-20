"""Executable case-input compiler (suggestion-4 F10 / F9 extension).

Evaluation-only. Does not invent prompts, translate Chinese instructions into
new English prompts, or extract expected-result columns as model input.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Iterable


class InputKind(str, Enum):
    EXACT_ENGLISH_PROMPT = "EXACT_ENGLISH_PROMPT"
    EXACT_PROMPT_SEQUENCE = "EXACT_PROMPT_SEQUENCE"
    INDEPENDENT_RUNS = "INDEPENDENT_RUNS"
    EXPLICIT_FIXTURE = "EXPLICIT_FIXTURE"
    EXPLICIT_OPERATION = "EXPLICIT_OPERATION"
    DECLARED_PHRASE_ONLY = "DECLARED_PHRASE_ONLY"
    HISTORY_UNRESOLVED = "HISTORY_UNRESOLVED"
    PROMPT_UNRESOLVED = "PROMPT_UNRESOLVED"
    ENTRY_POINT_FORBIDDEN = "ENTRY_POINT_FORBIDDEN"


@dataclass(frozen=True)
class SourceLocation:
    row: int = 0
    column: str = ""
    span_start: int = 0
    span_end: int = 0


@dataclass(frozen=True)
class InputProvenance:
    input_kind: str
    source_document_sha256: str
    source_location: SourceLocation
    input_sha256: str
    history_verified: bool = False
    library_verified: bool = False
    manually_reviewed: bool = False
    text: str = ""
    notes: tuple = ()


_CN_QUOTES = re.compile(r"[\u201c\u201d\u300c\u300d]([^\u201c\u201d\u300c\u300d]+)[\u201c\u201d\u300c\u300d]")
_BACKTICK = re.compile(r"`([^`]+)`")
_ASCII_QUOTES = re.compile(r""([^"]{2,})"|'([^']{2,})'")
_FORBIDDEN_ENTRY = re.compile(
    r"(?i)\b(?:official_chat\.sh|infini_chat\.sh|splice10|model n 0\.1|official 0\.1)\b"
)


def sha256_text(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8", errors="replace")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _looks_english_prompt(text: str) -> bool:
    s = (text or "").strip()
    if len(s) < 2 or len(s) > 4000:
        return False
    # Reject pure Chinese descriptive instructions without Latin letters
    latin = len(re.findall(r"[A-Za-z]", s))
    if latin < 2:
        return False
    # Do not treat expected-result looking assertions as prompts
    if re.match(r"(?i)^(expected|pass criteria|should|must |assert)", s):
        return False
    return True


def extract_candidate_prompts(cell_text: str) -> list[str]:
    """Recognize English messages in Chinese quotes, backticks, and ASCII quotes.

    Does not translate Chinese descriptive text into new English prompts.
    """
    text = cell_text or ""
    found: list[str] = []
    for rx in (_CN_QUOTES, _BACKTICK, _ASCII_QUOTES):
        for m in rx.finditer(text):
            cand = next((g for g in m.groups() if g), "")
            cand = (cand or "").strip()
            if _looks_english_prompt(cand):
                found.append(cand)
    # Deduplicate preserving order
    out: list[str] = []
    seen = set()
    for item in found:
        key = " ".join(item.lower().split())
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def classify_case_input(
    *,
    case_id: str = "",
    task_cell: str = "",
    source_document_sha256: str = "",
    source_location: SourceLocation | None = None,
    history_text: str = "",
    requires_forbidden_entry: bool | None = None,
    is_trigger_only: bool = False,
    is_fixture: bool = False,
    is_operation: bool = False,
    independent_runs: bool = False,
    sequence_prompts: list[str] | None = None,
    manually_reviewed: bool = False,
) -> InputProvenance:
    loc = source_location or SourceLocation()
    notes: list[str] = []
    if requires_forbidden_entry is None:
        requires_forbidden_entry = bool(_FORBIDDEN_ENTRY.search(task_cell or ""))

    if requires_forbidden_entry:
        kind = InputKind.ENTRY_POINT_FORBIDDEN
        text = ""
        notes.append("Required execution remains prohibited under standing rules.")
    elif is_fixture:
        kind = InputKind.EXPLICIT_FIXTURE
        text = (task_cell or "").strip()
    elif is_operation:
        kind = InputKind.EXPLICIT_OPERATION
        text = (task_cell or "").strip()
    elif independent_runs:
        kind = InputKind.INDEPENDENT_RUNS
        text = (task_cell or "").strip()
    elif sequence_prompts:
        kind = InputKind.EXACT_PROMPT_SEQUENCE
        text = "\n".join(sequence_prompts)
    elif is_trigger_only:
        kind = InputKind.DECLARED_PHRASE_ONLY
        text = (task_cell or "").strip()
        notes.append("Only a trigger phrase is supplied; not converted into a new question.")
    else:
        prompts = extract_candidate_prompts(task_cell)
        if len(prompts) >= 2 and re.search(r"(?i)\b(?:then|after that|multi-?turn|dialogue)\b", task_cell or ""):
            kind = InputKind.EXACT_PROMPT_SEQUENCE
            text = "\n".join(prompts)
        elif len(prompts) == 1:
            kind = InputKind.EXACT_ENGLISH_PROMPT
            text = prompts[0]
        elif _looks_english_prompt((task_cell or "").strip()) and not re.search(r"[\u4e00-\u9fff]", task_cell or ""):
            kind = InputKind.EXACT_ENGLISH_PROMPT
            text = (task_cell or "").strip()
        elif re.search(r"(?i)\b(?:previous|prior|earlier|history|context)\b", task_cell or "") and not (history_text or "").strip():
            kind = InputKind.HISTORY_UNRESOLVED
            text = ""
            notes.append("Required prior dialogue is missing.")
        else:
            kind = InputKind.PROMPT_UNRESOLVED
            text = ""
            notes.append("No authoritative executable English input recovered; none invented.")

    return InputProvenance(
        input_kind=kind.value,
        source_document_sha256=source_document_sha256 or "",
        source_location=loc,
        input_sha256=sha256_text(text) if text else "",
        history_verified=bool((history_text or "").strip()) or kind not in {
            InputKind.HISTORY_UNRESOLVED,
            InputKind.EXACT_PROMPT_SEQUENCE,
        },
        library_verified=False,
        manually_reviewed=manually_reviewed,
        text=text,
        notes=tuple(notes),
    )


def compile_unresolved_report(rows: Iterable[InputProvenance]) -> dict[str, Any]:
    buckets = {
        "exact_original_prompts_recovered": [],
        "explicit_original_execution_operations": [],
        "required_multi_turn_sequences_recovered": [],
        "authoritative_input_genuinely_absent": [],
        "forbidden_execution_requirement": [],
        "other": [],
    }
    for row in rows:
        if row.input_kind == InputKind.EXACT_ENGLISH_PROMPT.value:
            buckets["exact_original_prompts_recovered"].append(asdict(row))
        elif row.input_kind == InputKind.EXPLICIT_OPERATION.value:
            buckets["explicit_original_execution_operations"].append(asdict(row))
        elif row.input_kind in {InputKind.EXACT_PROMPT_SEQUENCE.value, InputKind.INDEPENDENT_RUNS.value}:
            buckets["required_multi_turn_sequences_recovered"].append(asdict(row))
        elif row.input_kind in {InputKind.PROMPT_UNRESOLVED.value, InputKind.HISTORY_UNRESOLVED.value, InputKind.DECLARED_PHRASE_ONLY.value}:
            buckets["authoritative_input_genuinely_absent"].append(asdict(row))
        elif row.input_kind == InputKind.ENTRY_POINT_FORBIDDEN.value:
            buckets["forbidden_execution_requirement"].append(asdict(row))
        else:
            buckets["other"].append(asdict(row))
    return buckets


def write_unresolved_jsonl(path: Path, rows: Iterable[InputProvenance]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(asdict(row), ensure_ascii=False) + "\n")
            count += 1
    return count
