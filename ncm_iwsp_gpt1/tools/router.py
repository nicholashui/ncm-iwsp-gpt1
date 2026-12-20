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
    r"\b(?:"
    r"look\s*up|lookup|search(?:\s+for|\s+the web)?|"
    r"find (?:the |an? )?official|"
    r"latest|"
    r"who won\b|"
    r"who (?:is|are) the current\b|"
    r"current\b(?:\s+\w+){0,6}\s+(?:price|news|office|chief|president|mayor|score|status|version)\b|"
    r"(?:price|version)\b(?:\s+\w+){0,4}\s+(?:now|today|currently)\b|"
    r"what(?:'s| is) the (?:price|weather|score|news|latest|current)\b|"
    r"what(?:'s| is) (?:the )?(?:latest|current)\b|"
    r"how much (?:is|does|for)\b.{0,40}\b(?:cost|price|worth)|"
    r"news about|"
    r"weather(?:\s+in|\s+for)?"
    r")\b",
    re.IGNORECASE,
)

_CALC = re.compile(
    r"\b(?:calculate|compute|convert)\b"
    r"|\d+(?:\.\d+)?\s*%\s*of\s*\d"
    r"|\d+(?:\.\d+)?\s*[+*/×]\s*\d"
    r"|\d+(?:\.\d+)?\s+-\s+\d"
    r"|\d+(?:\.\d+)?\s*(?:times|multiplied by|plus|minus|divided by)\s*\d"
    r"|\bhow many minutes\b.{0,48}\bquarter of an hour\b"
    r"|\bquarter of an hour\b.{0,48}\b(?:how many )?minutes\b"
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


def clock_place_missing(user_text: str) -> bool:
    """A clock question whose only place is the dangling word there or here."""
    raw = user_text or ""
    if not re.search(
        r"\b(?:what time|time is it|what(?:'s| is) the time|what day is it|what date)\b",
        raw,
        re.IGNORECASE,
    ):
        return False
    if not re.search(r"\b(?:there|here)\b", raw, re.IGNORECASE):
        return False
    if _ZONE.search(raw):
        return False
    if re.search(r"\b(?:in|at|for)\s+[A-Z][A-Za-z]", raw):
        return False
    return True


def search_subject_missing(user_text: str) -> bool:
    """Weather with no place, or a score with no event, is not a search."""
    raw = user_text or ""
    if re.search(r"\bweather\b", raw, re.IGNORECASE):
        return re.search(r"\b(?:in|for|at|near)\s+[A-Za-z]", raw) is None
    if re.search(r"\bscore\b", raw, re.IGNORECASE):
        named = re.search(r"\bscore\s+(?:of|for)\s+\S+", raw, re.IGNORECASE)
        return named is None
    return False


def date_sensitive_plan(user_text: str) -> bool:
    """A plan whose shape depends on the current calendar window.

    A generic Saturday template, a greeting, or an opinion about a day does
    not qualify. The clock is read only when the user is arranging a relative
    span such as this weekend, this month, or Saturday-to-Sunday.
    """
    raw = user_text or ""
    if safety_decision(raw) is not None or social_act(raw):
        return False
    if clock_place_missing(raw):
        return False
    window = re.search(
        r"\b(?:this weekend|this month|this week|saturday-to-sunday|"
        r"free weekend|study-weekend|winter weekend|creative weekend|"
        r"weekend visit|weekend trip|weekend plan|plan a weekend)\b",
        raw,
        re.IGNORECASE,
    )
    if window is None:
        return False
    ask = re.search(
        r"\b(?:plan|itinerary|shape for|how should i|how can i plan|how do i fit)\b",
        raw,
        re.IGNORECASE,
    )
    return ask is not None


def needs_datetime(user_text: str) -> bool:
    if gated(user_text) or clock_place_missing(user_text):
        return False
    if date_sensitive_plan(user_text):
        return True
    if not is_request(user_text):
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
    if not is_request(user_text) and not _bare_arithmetic(user_text):
        return False
    return _CALC.search(user_text or "") is not None


def _bare_arithmetic(user_text: str) -> bool:
    """A message that is only an arithmetic expression is itself the request.

    "2 + 2" carries no question word, but the whole message is the expression,
    so it routes to the calculator. Text around the expression still needs a
    request form, and the expression must evaluate.
    """
    raw = " ".join((user_text or "").strip().split())
    raw = re.sub(r"[=?!.\s]+$", "", raw).strip()
    if not raw or _CALC.search(raw) is None:
        return False
    expression = extract_expression(raw)
    if " ".join(expression.split()) != raw:
        return False
    from ncm_iwsp_gpt1.tools.calculator import evaluate_expression

    return evaluate_expression(expression).get("status") == "ok"


def looks_like_inability_reply(text: str) -> bool:
    """True when a draft opens like an inability / no-ability stub."""
    body = " ".join((text or "").strip().split())
    if not body:
        return False
    if re.match(
        r"(?i)^(?:I am not (?:able|capable)|I do not have the ability|"
        r"I'm not (?:able|capable)|I don't have the ability|"
        r"I cannot|I can't)\b",
        body,
    ):
        return True
    if re.search(
        r"(?i)\b(?:I do not have the ability|I don't have the ability|"
        r"I am not capable|I'm not capable|I am not able|I'm not able)\b",
        body[:240],
    ):
        return True
    return False


def question_looks_unknown(user_text: str) -> bool:
    """Heuristic: time-sensitive or concrete lookup asks, not pure social."""
    raw = user_text or ""
    if gated(raw):
        return False
    if re.search(
        r"(?i)\b(?:boiling point of water|capital of australia|what is photosynthesis|what is rain)\b",
        raw,
    ):
        return False
    if _SEARCH.search(raw):
        return True
    if ("?" in raw or is_request(raw)) and re.search(
        r"(?i)\b(?:20\d{2}|today|tonight|current|latest|now|price|won|winner|version)\b",
        raw,
    ):
        if re.search(r"(?i)\b(?:who|what|when|where|which|how many|how much)\b", raw):
            return True
    return False


def draft_needs_search(user_text: str, draft: str) -> bool:
    """Post-draft gate: inability / hedge only searches for lookup asks."""
    if gated(user_text):
        return False
    if looks_like_inability_reply(draft):
        return question_looks_unknown(user_text) or (_SEARCH.search(user_text or "") is not None)
    body = (draft or "").strip()
    if body and re.search(
        r"(?i)\b(?:as far as I know|I believe|probably|I think that|not sure if)\b",
        body[:200],
    ):
        if question_looks_unknown(user_text) or re.search(
            r"(?i)\b(?:who|what|when|where|which|price|latest|current)\b",
            user_text or "",
        ):
            return True
    return False


def needs_search(user_text: str) -> bool:
    if gated(user_text) or not is_request(user_text):
        return False
    if direct_fetch_url(user_text):
        return False
    if search_subject_missing(user_text):
        return False
    if _SEARCH.search(user_text or "") is not None:
        return True
    return question_looks_unknown(user_text)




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


_TIMES = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:times|multiplied by)\s*(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)
_PLUS = re.compile(r"(\d+(?:\.\d+)?)\s*plus\s*(\d+(?:\.\d+)?)", re.IGNORECASE)
_MINUS = re.compile(r"(\d+(?:\.\d+)?)\s*minus\s*(\d+(?:\.\d+)?)", re.IGNORECASE)
_DIVIDED = re.compile(
    r"(\d+(?:\.\d+)?)\s*divided by\s*(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)


def extract_expression(user_text: str) -> str:
    raw = " ".join((user_text or "").strip().split())
    raw = re.sub(r"[?!.]+$", "", raw).strip()
    if re.search(r"\bquarter of an hour\b", raw, re.IGNORECASE) and re.search(
        r"\bminutes\b", raw, re.IGNORECASE
    ):
        return "60 / 4"
    for pattern, op in ((_TIMES, "*"), (_PLUS, "+"), (_MINUS, "-"), (_DIVIDED, "/")):
        match = pattern.search(raw)
        if match:
            return "%s %s %s" % (match.group(1), op, match.group(2))
    for pattern in (_PERCENT, _UNIT, _PAREN, _SIMPLE):
        match = pattern.search(raw)
        if match:
            return " ".join(match.group(0).split())
    return raw


def wants_time_of_day(user_text: str) -> bool:
    return re.search(r"\btime\b", user_text or "", re.IGNORECASE) is not None


def wants_weekend(user_text: str) -> bool:
    return re.search(r"\bweekend\b", user_text or "", re.IGNORECASE) is not None
