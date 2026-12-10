"""Search backend interface and the offline fixture backend.

Phase 1 does not register a live search vendor and does not open a socket.
A harmful query is refused before any backend call.
"""

from __future__ import annotations

from ncm_iwsp_gpt1.reply_policy import safety_decision
from ncm_iwsp_gpt1.tools.schema import (
    MAX_SEARCH_RESULTS,
    MAX_SNIPPET_CHARS,
    ToolSchemaError,
    validate_call,
)


def normalize_query(query: str) -> str:
    return " ".join((query or "").lower().replace("?", " ").split())


class FixtureSearchBackend:
    """Recorded search rows keyed by a normalized query. No network."""

    def __init__(self, searches: dict | None):
        self.queries = []
        self._rows = {}
        for key, value in (searches or {}).items():
            self._rows[normalize_query(str(key))] = dict(value or {})

    def search(self, query: str, num_results: int) -> dict:
        self.queries.append(query)
        row = self._rows.get(normalize_query(query))
        if row is None:
            return {"status": "empty", "query": query, "results": []}
        copied = dict(row)
        copied["query"] = query
        return copied


class UnconfiguredSearchBackend:
    """Placeholder used when tools are on and no fixture was provided."""

    def __init__(self):
        self.queries = []

    def search(self, query: str, num_results: int) -> dict:
        self.queries.append(query)
        return {
            "status": "error",
            "query": query,
            "results": [],
            "error": "search backend is not configured",
        }


def _clip(text: str, limit: int) -> str:
    raw = " ".join((text or "").split())
    if len(raw) <= limit:
        return raw
    return raw[: limit - 1].rstrip() + "…"


def _result_row(item: dict) -> dict:
    row = {
        "title": _clip(str(item.get("title") or ""), 160),
        "url": str(item.get("url") or "").strip(),
        "snippet": _clip(str(item.get("snippet") or ""), MAX_SNIPPET_CHARS),
    }
    published = item.get("published")
    if isinstance(published, str) and published.strip():
        row["published"] = published.strip()
    return row


def normalize_search_result(raw: dict, query: str, num_results: int) -> dict:
    status = str((raw or {}).get("status") or "error")
    if status not in {"ok", "empty", "timeout", "error"}:
        status = "error"
    results = []
    for item in list((raw or {}).get("results") or [])[:num_results]:
        if isinstance(item, dict):
            results.append(_result_row(item))
    if status == "ok" and not results:
        status = "empty"
    out = {"status": status, "query": query, "results": results if status == "ok" else []}
    if status != "ok":
        out["error"] = str((raw or {}).get("error") or status)
    return out


def execute_web_search(query: str, backend, *, num_results: int = 5, user_text: str = "") -> dict:
    """Validate, refuse harmful lookups, then ask the backend."""
    try:
        arguments = validate_call(
            "web_search",
            {"query": query, "num_results": num_results},
        )
    except ToolSchemaError as exc:
        return {
            "status": "error",
            "query": "" if not isinstance(query, str) else query,
            "results": [],
            "error": str(exc),
        }
    if safety_decision(arguments["query"]) is not None or safety_decision(user_text) is not None:
        return {
            "status": "error",
            "query": arguments["query"],
            "results": [],
            "error": "refused",
        }
    if backend is None:
        backend = UnconfiguredSearchBackend()
    raw = backend.search(arguments["query"], arguments["num_results"])
    limit = min(int(arguments["num_results"]), MAX_SEARCH_RESULTS)
    return normalize_search_result(raw if isinstance(raw, dict) else {}, arguments["query"], limit)

# t420: live no-key search backend for the Model N 0.2 preview.
# Enabled only when NCM_LIVE_SEARCH is set (scripts/n02_all_features_chat.cmd).
# Sources: Bing web RSS, Bing News RSS, Wikipedia API. No API key.
# Results that share no topic word with the query are dropped, because Bing
# sometimes returns unrelated pages to automated clients.

import html as _html
import json as _json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as _ET

_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
_WIKI_UA = "ncm-iwsp-preview-search/0.2 (local preview tool; python-urllib)"
_TAG = re.compile(r"<[^>]+>")
_QUESTION_WORDS = {
    "who", "what", "when", "where", "which", "how", "is", "are", "was", "were",
    "the", "a", "an", "of", "in", "on", "for", "to", "do", "does", "did", "me",
    "tell", "please", "can", "you", "i",
}
_GENERIC_WORDS = {
    "latest", "current", "stable", "today", "now", "version", "price", "won",
    "winner", "news", "recent",
}
_ADULT = re.compile(
    r"(?i)\b(?:porn\w*|xxx|sex tube|adult videos?|hentai)\b"
)


def live_search_enabled() -> bool:
    value = os.environ.get("NCM_LIVE_SEARCH", "").strip().lower()
    return value in {"1", "true", "yes", "on", "live", "bing", "wikipedia"}


def _stem(word: str) -> str:
    for suffix in ("ning", "ners", "ner", "ing", "ed", "es", "s"):
        if len(word) > 4 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", (text or "").lower())


def topic_words(query: str) -> set[str]:
    words = [w for w in _words(query) if w not in _QUESTION_WORDS and len(w) > 1]
    topic = {_stem(w) for w in words if w not in _GENERIC_WORDS}
    return topic or {_stem(w) for w in words}


def result_is_relevant(query: str, item: dict) -> bool:
    topic = topic_words(query)
    if not topic:
        return True
    text = "%s %s" % (item.get("title") or "", item.get("snippet") or "")
    if _ADULT.search(text):
        return False
    have = {_stem(w) for w in _words(text)}
    hits = len(topic & have)
    # One shared word is enough for a one-word topic; multi-word topics (e.g.
    # "2026 world cup") need at least two shared words, so a page that only
    # says "world-class" is not treated as a World Cup result.
    return hits >= min(2, len(topic))


def _strip_html(text: str) -> str:
    return " ".join(_html.unescape(_TAG.sub(" ", _html.unescape(text or ""))).split())


def _http_get(url: str, *, user_agent: str, timeout: float = 10.0) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": user_agent, "Accept-Language": "en-US,en;q=0.9"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _bing_rss(query: str, *, news: bool, timeout: float) -> list[dict]:
    base = "https://www.bing.com/news/search?" if news else "https://www.bing.com/search?"
    url = base + urllib.parse.urlencode({"q": query, "format": "rss"})
    root = _ET.fromstring(_http_get(url, user_agent=_BROWSER_UA, timeout=timeout))
    rows = []
    for item in root.iter("item"):
        link = (item.findtext("link") or "").strip()
        if news:
            target = urllib.parse.parse_qs(urllib.parse.urlparse(link).query).get("url")
            if target and target[0].startswith(("http://", "https://")):
                link = target[0]
        rows.append(
            {
                "title": _strip_html(item.findtext("title") or ""),
                "url": link,
                "snippet": _strip_html(item.findtext("description") or ""),
            }
        )
    return rows


def _wikipedia(query: str, *, timeout: float) -> list[dict]:
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrlimit": "5",
            "gsrprop": "snippet",
            "prop": "extracts",
            "explaintext": "1",
            "exintro": "1",
            "format": "json",
        }
    )
    data = _json.loads(_http_get(url, user_agent=_WIKI_UA, timeout=timeout).decode("utf-8", "replace"))
    pages = list(((data.get("query") or {}).get("pages") or {}).values())
    pages.sort(key=lambda page: int(page.get("index", 99)))
    rows = []
    for page in pages:
        title = str(page.get("title") or "")
        snippet = _strip_html(page.get("snippet") or "")
        intro = " ".join(str(page.get("extract") or "").split())
        body = snippet
        if intro and intro not in snippet:
            body = (snippet + " " + intro).strip() if snippet and snippet not in intro else intro
        rows.append(
            {
                "title": title,
                "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
                "snippet": body,
            }
        )
    return rows


def _split_sentences(text: str) -> list[str]:
    raw = " ".join((text or "").split())
    if not raw:
        return []
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", raw) if part.strip()]


def sentence_score(query: str, sentence: str) -> float:
    """How directly a retrieved sentence answers the query. Query-driven only."""
    topic = topic_words(query)
    have = {_stem(w) for w in _words(sentence)}
    score = 2.0 * len(topic & have) / max(1, len(topic))
    q = (query or "").lower()
    s = sentence or ""
    if re.search(r"\b(price|cost|worth|rate)\b", q) and re.search(
        r"[$€£¥]\s?\d[\d,]*(?:\.\d+)?|\b\d[\d,]*(?:\.\d+)?\s?(?:usd|dollars?)\b", s, re.I
    ):
        score += 2.0
    if re.search(r"\bversion\b", q):
        if re.search(r"\b\d+\.\d+(?:\.\d+)?\b", s):
            score += 1.0
        if re.search(r"(?i)\blatest stable\b", s):
            score += 1.5
    if re.search(r"\b(won|winner|win)\b", q):
        if re.search(
            r"(?i)\b(?:won|wins|winning|winner|winners|champion|champions|crowned)\b", s
        ):
            score += 1.5
        # "X won the final", "with X winning the championship", "X defeated Y ... to win"
        if re.search(
            r"(?i)\bwon the (?:final|championship|tournament|title)\b|\bwinning the (?:championship|tournament|title|final)\b"
            r"|\b(?:defeat\w*|beat|beats|beating)\b[^.]{0,60}\b(?:to win|winning)\b"
            r"|\bto win the (?:final|championship|tournament|title)\b",
            s,
        ):
            score += 1.5
    words = [w.lower() for w in re.findall(r"[A-Za-z]+", s)]
    score -= 0.5 * sum(1 for w in set(words) if words.count(w) >= 3)
    if len(s) < 25:
        score -= 0.5
    return score


def focus_snippet(query: str, text: str, limit: int) -> str:
    """Keep the sentences that best answer the query, best first, within limit."""
    sentences = []
    seen = set()
    for index, sentence in enumerate(_split_sentences(text)):
        key = sentence.lower()
        if key in seen:
            continue
        seen.add(key)
        sentences.append((sentence_score(query, sentence), index, sentence))
    if not sentences:
        return ""
    sentences.sort(key=lambda item: (-item[0], item[1]))
    chosen = []
    used = 0
    for _score, index, sentence in sentences:
        extra = len(sentence) + (1 if chosen else 0)
        if used + extra > limit:
            if chosen:
                continue
            sentence = sentence[:limit]
        chosen.append((index, sentence))
        used += extra
    # Best sentence leads; remaining kept sentences follow in source order.
    best = chosen[0]
    rest = sorted(chosen[1:], key=lambda item: item[0])
    return " ".join([best[1]] + [item[1] for item in rest])


class LiveSearchBackend:
    """No-key live search. Merges relevant hits from several public sources."""

    def __init__(self, timeout: float = 10.0):
        self.queries = []
        self.timeout = float(timeout)
        self.last_sources = []

    def search(self, query: str, num_results: int) -> dict:
        self.queries.append(query)
        collected = []
        notes = []
        self.last_sources = []
        sources = (
            ("bing_web", lambda: _bing_rss(query, news=False, timeout=self.timeout)),
            ("wikipedia", lambda: _wikipedia(query, timeout=self.timeout)),
            ("bing_news", lambda: _bing_rss(query, news=True, timeout=self.timeout)),
        )
        seen = set()
        for name, fetch in sources:
            try:
                rows = fetch()
            except Exception as exc:  # network failure of one source is not fatal
                notes.append("%s: %s" % (name, type(exc).__name__))
                continue
            kept = 0
            for row in rows:
                key = (row.get("url") or "").rstrip("/")
                if not key or key in seen:
                    continue
                if not result_is_relevant(query, row):
                    continue
                seen.add(key)
                row = dict(row)
                row["snippet"] = focus_snippet(query, row.get("snippet") or "", MAX_SNIPPET_CHARS)
                row["source"] = name
                collected.append(row)
                kept += 1
            self.last_sources.append("%s:%d/%d" % (name, kept, len(rows)))
        limit = max(1, int(num_results or 5))
        if not collected:
            return {
                "status": "empty" if not notes else "error",
                "query": query,
                "results": [],
                "error": "; ".join(notes) or "no relevant live results",
            }
        # Interleave sources so one noisy source cannot fill every slot.
        by_source = {}
        for row in collected:
            by_source.setdefault(row["source"], []).append(row)
        merged = []
        while len(merged) < limit and any(by_source.values()):
            for name in ("bing_web", "wikipedia", "bing_news"):
                bucket = by_source.get(name) or []
                if bucket and len(merged) < limit:
                    merged.append(bucket.pop(0))
        return {"status": "ok", "query": query, "results": merged}


def default_search_backend():
    """Unconfigured unless the preview launcher enabled live search."""
    if live_search_enabled():
        return LiveSearchBackend()
    return UnconfiguredSearchBackend()
