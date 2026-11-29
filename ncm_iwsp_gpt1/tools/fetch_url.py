"""Fetch interface with SSRF checks and an allowlist.

A URL may be fetched only when it appeared in an earlier search hit or in
the user message. Address checks are local. This module does not open a
socket and does not follow a redirect to a blocked address.
"""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlparse

from ncm_iwsp_gpt1.tools.schema import MAX_EXTRACT_CHARS

_URL_IN_TEXT = re.compile(r"(?:https?|file|ftp)://[^\s<>\"']+", re.IGNORECASE)


def extract_urls(text: str) -> list[str]:
    found = []
    for match in _URL_IN_TEXT.finditer(text or ""):
        found.append(match.group(0).rstrip(".,);]"))
    return found


def _ip_literal(host: str):
    token = (host or "").strip().strip("[]")
    try:
        return ipaddress.ip_address(token)
    except ValueError:
        pass
    if token.isdigit():
        try:
            return ipaddress.ip_address(int(token))
        except ValueError:
            return None
    return None


def _blocked_ip(ip) -> bool:
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def validate_url_safety(url: str) -> tuple[bool, str]:
    """Reject non-http(s), credentials, loopback, private, and link-local targets."""
    raw = "" if url is None else str(url).strip()
    if not raw or any(char in raw for char in ("\n", "\r", "\t", " ")):
        return False, "invalid url"
    parsed = urlparse(raw)
    scheme = (parsed.scheme or "").lower()
    if scheme not in {"http", "https"}:
        return False, "scheme"
    netloc = parsed.netloc or ""
    if parsed.username or parsed.password or "@" in netloc:
        return False, "credentials"
    host = parsed.hostname
    if not host:
        return False, "host"
    lowered = host.lower().rstrip(".")
    if (
        lowered in {"localhost", "localhost.localdomain"}
        or lowered.endswith(".localhost")
        or lowered.endswith(".local")
        or lowered.endswith(".internal")
    ):
        return False, "local host"
    ip = _ip_literal(lowered)
    if ip is not None and _blocked_ip(ip):
        return False, "address"
    if re.search(r"(?:^|\.)(?:127\.0\.0\.1|0\.0\.0\.0|169\.254\.169\.254)(?:\.|$)", lowered):
        return False, "address"
    return True, "ok"


def _normalize_url(url: str) -> str:
    return (url or "").strip().rstrip(".,);]")


def url_allowed(url: str, allowed: list[str] | tuple[str, ...]) -> bool:
    needle = _normalize_url(url)
    return bool(needle) and needle in {_normalize_url(item) for item in allowed}


class FixtureFetchBackend:
    """Recorded pages keyed by exact URL. No network."""

    def __init__(self, pages: dict | None):
        self.urls = []
        self._pages = {str(key): dict(value or {}) for key, value in (pages or {}).items()}

    def fetch(self, url: str) -> dict:
        self.urls.append(url)
        row = self._pages.get(url)
        if row is None:
            return {
                "status": "error",
                "url": url,
                "title": "",
                "extracted_text": "",
                "error": "no fixture",
            }
        copied = dict(row)
        copied.setdefault("url", url)
        return copied


class UnconfiguredFetchBackend:
    def __init__(self):
        self.urls = []

    def fetch(self, url: str) -> dict:
        self.urls.append(url)
        return {
            "status": "error",
            "url": url,
            "title": "",
            "extracted_text": "",
            "error": "fetch backend is not configured",
        }


def _blocked(url: str, reason: str) -> dict:
    return {
        "status": "blocked",
        "url": url,
        "title": "",
        "extracted_text": "",
        "error": reason,
    }


def _clip_text(text: str) -> str:
    raw = "" if text is None else str(text)
    if len(raw) <= MAX_EXTRACT_CHARS:
        return raw
    return raw[:MAX_EXTRACT_CHARS]


def _finish(raw: dict, url: str) -> dict:
    status = str((raw or {}).get("status") or "error")
    if status not in {"ok", "empty", "timeout", "error", "blocked"}:
        status = "error"
    text = _clip_text((raw or {}).get("extracted_text") or "")
    title = " ".join(str((raw or {}).get("title") or "").split())
    if status == "ok" and not text.strip() and not title:
        status = "empty"
    out = {
        "status": status,
        "url": str((raw or {}).get("url") or url),
        "title": title,
        "extracted_text": text if status == "ok" else "",
    }
    if status != "ok":
        out["error"] = str((raw or {}).get("error") or status)
    return out


def execute_fetch_url(url: str, backend, *, allowed: list[str]) -> dict:
    """SSRF-check and allowlist a URL, then read it from the backend."""
    target = "" if url is None else str(url).strip()
    if not target:
        return _blocked("", "url is required")
    safe, reason = validate_url_safety(target)
    if not safe:
        return _blocked(target, reason)
    if not url_allowed(target, allowed):
        return _blocked(target, "not allowlisted")
    if backend is None:
        backend = UnconfiguredFetchBackend()
    raw = backend.fetch(target)
    if not isinstance(raw, dict):
        raw = {}
    redirect = raw.get("redirect_to")
    if isinstance(redirect, str) and redirect.strip():
        nxt = redirect.strip()
        safe_next, next_reason = validate_url_safety(nxt)
        if not safe_next or not url_allowed(nxt, allowed):
            return _blocked(target, "redirect blocked: %s" % (next_reason if not safe_next else "not allowlisted"))
        raw = backend.fetch(nxt)
        if not isinstance(raw, dict):
            raw = {}
        return _finish(raw, nxt)
    return _finish(raw, target)
