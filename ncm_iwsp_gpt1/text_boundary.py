"""Shared preview-side text-boundary scanner (suggestion-4 F15).

Distinguishes completed sentences from decimals, file extensions, abbreviations,
numbered-list markers, and incomplete headings. Uses original character offsets
when trimming repeated text so decimals and extensions keep their spelling.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_ABBREV = frozenset({
    "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "vs", "etc", "e.g", "i.e",
    "u.s", "u.k", "a.m", "p.m",
})
_EXT = frozenset({"docx", "xlsx", "pdf", "csv", "json", "txt", "py", "md", "html", "png", "jpg"})
_NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
_ARITH_EXPR = re.compile(
    rf"[+-]?{_NUMBER}"
    rf"(?:(?:\s*[+*\u00d7\u00f7]\s*|\s+[-/]\s+)"
    rf"[+-]?{_NUMBER})+"
)


@dataclass(frozen=True)
class BoundarySpan:
    start: int
    end: int
    kind: str  # completed_sentence | incomplete | list_marker | heading_list | other
    text: str


def _is_decimal_dot(text: str, index: int) -> bool:
    if index <= 0 or index >= len(text) - 1:
        return False
    left = text[index - 1]
    right = text[index + 1]
    return left.isdigit() and right.isdigit()


def _is_extension_dot(text: str, index: int) -> bool:
    if index >= len(text) - 1:
        return False
    if index > 0 and text[index - 1].isspace():
        return False
    m = re.match(r"([A-Za-z0-9]+)\b", text[index + 1 :])
    if not m:
        return False
    return m.group(1).lower() in _EXT


def _is_abbrev_dot(text: str, index: int) -> bool:
    if index <= 0:
        return False
    # look back for token before the dot
    j = index - 1
    while j >= 0 and text[j].isalpha():
        j -= 1
    token = text[j + 1 : index].lower()
    if not token:
        return False
    if token in _ABBREV:
        return True
    # single capital letter abbreviation like "A."
    if len(token) == 1 and token.isalpha():
        # Only treat as abbrev when not a finished one-letter sentence after space list context
        return True
    return False


def _is_list_marker_dot(text: str, index: int) -> bool:
    """Numbered-list marker such as '1.' or 'Plan: 1.' — not a completed sentence."""
    if index <= 0:
        return False
    j = index - 1
    while j >= 0 and text[j].isdigit():
        j -= 1
    digits = text[j + 1 : index]
    if not digits:
        return False
    # start of string or after whitespace / colon / dash
    if j < 0 or text[j].isspace() or text[j] in ":-([":
        # If next non-space is end or another digit/list, treat as marker
        k = index + 1
        while k < len(text) and text[k].isspace():
            k += 1
        if k >= len(text):
            return True  # "Plan: 1." incomplete
        # "1. Inspect the inputs." — list item start, the marker itself is not sentence end
        # for boundary purposes: the sentence continues after the marker.
        # We still should NOT split HERE as completing a sentence before the marker content.
        return True
    return False


def is_sentence_end_dot(text: str, index: int) -> bool:
    if index < 0 or index >= len(text) or text[index] != ".":
        return False
    if _is_decimal_dot(text, index):
        return False
    if _is_extension_dot(text, index):
        return False
    if _is_list_marker_dot(text, index):
        return False
    if _is_abbrev_dot(text, index):
        # Abbreviation unless followed by space + capital and looks like sentence end
        k = index + 1
        while k < len(text) and text[k].isspace():
            k += 1
        if k < len(text) and text[k].isupper():
            token_start = index - 1
            while token_start >= 0 and text[token_start].isalpha():
                token_start -= 1
            token = text[token_start + 1 : index].lower()
            if token in _ABBREV or (len(token) == 1 and token.isalpha()):
                return False
        else:
            return False
    return True


def completed_sentence_spans(text: str) -> tuple[list[BoundarySpan], str]:
    """Return completed sentence spans (original offsets) and the unfinished tail."""
    raw = text if text is not None else ""
    spans: list[BoundarySpan] = []
    start = 0
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch in ".!?":
            if ch == "." and not is_sentence_end_dot(raw, i):
                i += 1
                continue
            piece = raw[start : i + 1]
            stripped = piece.strip()
            if stripped:
                # Incomplete heading + list marker alone is not a completed instruction
                if re.fullmatch(r"(?i)(?:plan|private procedure|steps?|procedure)\s*:?\s*\d+\.", stripped):
                    # leave in tail by not advancing start? Actually include as incomplete kind
                    spans.append(BoundarySpan(start, i + 1, "heading_list", stripped))
                elif re.fullmatch(r"\d+\.", stripped):
                    spans.append(BoundarySpan(start, i + 1, "list_marker", stripped))
                else:
                    spans.append(BoundarySpan(start, i + 1, "completed_sentence", stripped))
            start = i + 1
        i += 1
    tail = raw[start:]
    # Only treat true completed_sentence as completed for stop/repeat logic
    completed = [s for s in spans if s.kind == "completed_sentence"]
    # Non-completed marker spans fold back into tail conceptually for joining
    if any(s.kind != "completed_sentence" for s in spans):
        # Rebuild: keep completed; markers become part of following content/tail
        # Simpler: if last spans were markers with no following completed, put from first marker into tail
        pass
    return completed, tail


def completed_sentences(text: str) -> tuple[list[str], str]:
    spans, tail = completed_sentence_spans(text)
    # Drop heading_list / list_marker from completed list (already filtered)
    # If the only "sentences" were markers, they should remain in unfinished text
    raw = text if text is not None else ""
    if not spans:
        # Check whether body is only an incomplete heading/list
        stripped = raw.strip()
        if re.fullmatch(r"(?i)(?:plan|private procedure|steps?|procedure)\s*:?\s*\d+\.", stripped):
            return [], raw
        if re.fullmatch(r"\d+\.", stripped):
            return [], raw
        return [], raw
    return [s.text for s in spans], tail


def trim_repeated_sentences(text: str) -> str:
    """Remove repeated completed sentences using original offsets (no join-rebuild)."""
    raw = "" if text is None else str(text)
    spans, tail = completed_sentence_spans(raw)
    if not spans:
        return raw.strip()
    kept: list[BoundarySpan] = []
    seen: set[str] = set()
    for span in spans:
        if span.text in seen:
            # Cut at the start of the repeated span
            return raw[: span.start].rstrip()
        kept.append(span)
        seen.add(span.text)
    if not kept:
        return raw.strip()
    end = kept[-1].end
    current = (tail or "").strip()
    if current and any(
        sent.text.startswith(current) or current.startswith(sent.text) for sent in kept
    ):
        return raw[:end].rstrip()
    return raw[:end].rstrip() + (tail if tail else "")


def would_repeat_sentence(text: str, *, allow_shared_opening: bool = True) -> bool:
    """True when the unfinished tail copies a prior completed sentence.

    Default allow_shared_opening=True so two different sentences that only share an
    opening prefix do not trigger a premature stop (suggestion-4 defect #1).
    """
    sentences, tail = completed_sentences(text)
    if not sentences:
        return False
    if len(sentences) >= 2 and sentences[-1] == sentences[-2]:
        return True
    if any(sentences[i] == sentences[-1] for i in range(0, len(sentences) - 1)):
        return True
    current = (tail or "").strip()
    if not current:
        return False
    for sent in sentences:
        if allow_shared_opening:
            # Stop only after the unfinished tail has already copied that sentence.
            if sent and current.startswith(sent):
                return True
            continue
        if sent.startswith(current) or current.startswith(sent):
            return True
    return False


def has_arithmetic_subject(expression_span: str) -> bool:
    text = (expression_span or "").strip()
    if not text or len(text) > 256:
        return False
    # Exclude dates / identifiers
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return False
    if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{2,4}", text):
        return False
    if re.search(r"(?i)[A-Za-z]{3,}", text) and not re.search(r"[+*\u00d7\u00f7]|\s[-/]\s", text):
        return False
    return _ARITH_EXPR.fullmatch(text) is not None


def find_arithmetic_span(user_text: str) -> str | None:
    text = (user_text or "").strip()
    if not text:
        return None
    # Prefer explicit expression after equate cues
    m = re.search(
        rf"(?i)(?:what is|what's|calculate|compute|evaluate)?\s*({_NUMBER}"
        rf"(?:(?:\s*[+*\u00d7\u00f7]\s*|\s+[-/]\s+){_NUMBER})+)\s*\??$",
        text,
    )
    if m and has_arithmetic_subject(m.group(1)):
        return m.group(1).strip()
    m2 = _ARITH_EXPR.search(text)
    if m2 and has_arithmetic_subject(m2.group(0)):
        return m2.group(0).strip()
    return None
