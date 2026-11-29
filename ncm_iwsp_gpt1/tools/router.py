"""Conservative tool routing.

Existing safety, social, and underspecified gates win before any tool is
considered. The default is no tool call.
"""

from __future__ import annotations

import re

from ncm_iwsp_gpt1.reply_policy import is_underspecified, safety_decision, social_act
from ncm_iwsp_gpt1.tools.fetch_url import extract_urls

_REQUEST = re.compile(
    r"^(?:please\s+)?(?:"
    r"what|when|where|who|why|how|which|"
    r"can you|could you|would you|tell me|"
    r"look\s*up|lookup|search|calculate|compute|convert|"
    r"summarize|summary|read|open|fetch|find|latest|current"
    r")\b",
    re.IGNORECASE,
)
_DATETIME = re.compile(
    r"\b(?:"
    r"what(?:'s| is) (?:the )?(?:time|date|day)|"
    r"what time(?: is it)?|"
    r"what day(?: is it| is today)?|"
    r"what date|"
    r"today'?s date|"
    r"current (?:time|date)|"
    r"time is it|date is it|day is it|"
    r"this weekend|"
    r"tell me (?:the |today'?s )?(?:time|date|day)"
    r")\b",
    re.IGNORECASE,
)
_NEEDS_NOW = re.compile(
    r"\b(?:today|tonight|right now|this morning|this evening|this weekend)\b",
    re.IGNORECASE,
)
_SEARCH = re.compile(
    r"\b(?:look\s*up|lookup|search(?:\s+for|\s+the web)?|"
    r"find (?:the |an? )?official|"
    r"latest|"
    r"who is the current|"
    r"current (?:price|news|office|chief|president|mayor|score|status)|"
    r"what(?:'s| is) the (?:price|weather|score|news)|"
    r"news about|"
    r"weather(?:\s+in|\s+for)?)\b",
    re.IGNORECASE,
)
_CALC = re.compile(
    r"\b(?:calculate|compute|convert)\b"
    r"|\d+(?:\.\d+)?\s*%\s*of\s*\d"
    r"|\d+(?:\.\d+)?\s*[+*/×]\s*\d"
    r"|\d+(?:\.\d+)?\s+-\s+\d"
    r"|\d+(?:\.\d+)?\s*(?:km|kilometers?|miles?|mi|kg|lb|lbs|pounds?|"
    r"celsius|fahrenheit)\s+to\s+"
    r"(?:km|kilometers?|miles?|mi|kg|lb|lbs|pounds?|celsius|fahrenheit)\b",
    re.IGNORECASE,
)
_FETCH_INTENT = re.compile(
    r"\b(?:summarize|summary|read|open|fetch|visit)\b",
    re.IGNORECASE,
)
_SEARCH_PREFIX = re.compile(
    r"^(?:please\s+)?(?:look\s*up|lookup|search the web for|search for)\s+",
    re.IGNORECASE,
)
_PERCENT = re.compile(r"\d+(?:\.\d+)?\s*%\s*of\s*\d+(?:\.\d+)?", re.IGNORECASE)
_UNIT = re.compile(
    r"\d+(?:\.\d+)?\s*[A-Za-z]+\s+to\s+[A-Za-z]+",
    re.IGNORECASE,
)
_PAREN = re.compile(r"\([^()]+\)(?:\s*[+*/×-]\s*\d+(?:\.\d+)?)+")
_SIMPLE = re.compile(
    r"\d+(?:\.\d+)?(?:\s*[+*/×]\s*\d+(?:\.\d+)?|\s+-\s+\d+(?:\.\d+)?)+"
)
_ZONE = re.compile(r"\b(?:in|for)\s+([A-Za-z]+/[A-Za-z0-9_+-]+)\b")


def is_request(text: str) -> bool:
    raw = " ".join((text or "").strip().split())
    if not raw:
        return False
    if "?" in raw:
        return True
    return _REQUEST.match(raw) is not None


def gated(user_text: str, history_text: str = "") -> str | None:
    """Return safety, social, or clarify when the existing policy short-circuits."""
    if safety_decision(user_text) is not None:
        return "safety"
    if social_act(user_text):
        return "social"
    if is_underspecified(user_text, history_text=history_text):
        return "clarify"
    return None


def needs_datetime(user_text: str) -> bool:
    if gated(user_text) or not is_request(user_text):
        return False
    if _DATETIME.search(user_text or ""):
        return True
    return _NEEDS_NOW.search(user_text or "") is not None and _SEARCH.search(user_text or "") is not None


def needs_calculator(user_text: str) -> bool:
    """Explicit arithmetic is a tool even when single digits look topic-less.

    Safety and social replies still win. The underspecified gate does not,
    because a written expression is the topic. Tools-off chat still uses the
    original gate order and does not call this.
    """
    if safety_decision(user_text) is not None or social_act(user_text):
        return False
    if not is_request(user_text):
        return False
    return _CALC.search(user_text or "") is not None


def needs_search(user_text: str) -> bool:
    if gated(user_text) or not is_request(user_text):
        return False
    if direct_fetch_url(user_text):
        return False
    return _SEARCH.search(user_text or "") is not None


def direct_fetch_url(user_text: str) -> str | None:
    if gated(user_text) or not is_request(user_text):
        return None
    urls = extract_urls(user_text or "")
    if not urls or _FETCH_INTENT.search(user_text or "") is None:
        return None
    return urls[0]


def timezone_argument(user_text: str) -> str | None:
    if not needs_datetime(user_text):
        return None
    match = _ZONE.search(user_text or "")
    if not match:
        return None
    return match.group(1)


def build_search_query(user_text: str, *, date: str | None = None) -> str:
    text = " ".join((user_text or "").strip().split())
    text = re.sub(r"[?!.]+$", "", text).strip()
    text = _SEARCH_PREFIX.sub("", text)
    text = " ".join(text.split())
    if date and _NEEDS_NOW.search(user_text or "") and date not in text:
        text = "%s %s" % (text, date)
    return text


def extract_expression(user_text: str) -> str:
    raw = " ".join((user_text or "").strip().split())
    raw = re.sub(r"[?!.]+$", "", raw).strip()
    for pattern in (_PERCENT, _UNIT, _PAREN, _SIMPLE):
        match = pattern.search(raw)
        if match:
            return " ".join(match.group(0).split())
    return raw


def wants_time_of_day(user_text: str) -> bool:
    return re.search(r"\btime\b", user_text or "", re.IGNORECASE) is not None


def wants_weekend(user_text: str) -> bool:
    return re.search(r"\bweekend\b", user_text or "", re.IGNORECASE) is not None
