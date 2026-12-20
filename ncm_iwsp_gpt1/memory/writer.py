"""Phase-1 writer. Facts change only on an explicit statement, correction, or forget."""

from __future__ import annotations

import re
import uuid

from ncm_iwsp_gpt1.memory.chunker import chunk_document

_REMEMBER = re.compile(r"\b(?:please\s+)?remember\b|\bplease\s+store\b|\bdon'?t forget\b", re.IGNORECASE)
_FORGET = re.compile(r"\b(?:please\s+)?forget\b|\b(?:erase|delete)\s+(?:that|this|my)\b", re.IGNORECASE)
_DONT_FORGET = re.compile(r"\b(?:do\s+not|don'?t)\s+forget\b", re.IGNORECASE)
_CORRECT = re.compile(r"\b(?:correct(?:ion)?|actually|update|change)\b", re.IGNORECASE)
_PREFER = re.compile(
    r"\b(?:i prefer|my preference is|i(?:'d| would) rather)\s+(.+)",
    re.IGNORECASE,
)
# A question with an inverted subject asks about a preference; it does not state one.
# "What do I prefer to drink?" contains the words "I prefer", but the auxiliary
# (do / did / would ...) in front of the subject makes it a read, not a write.
_PREFER_QUESTION = re.compile(
    r"\b(?:do|does|did|would|could|should|can|will)\s+(?:i|we)\s+(?:prefer|rather)\b",
    re.IGNORECASE,
)
_PREFERRED_NAME = re.compile(r"\bmy preferred name is\s+([A-Za-z][\w'-]*)", re.IGNORECASE)
_NAME = re.compile(r"\bmy name is\s+([A-Za-z][\w'-]*)", re.IGNORECASE)
_INGEST = re.compile(r"^(?:please\s+)?ingest the document\s+(\S+?)\s*:\s*(.+)$", re.IGNORECASE | re.DOTALL)
_HEALTH = re.compile(
    r"\b(insulin|diabetes|diagnosis|medication|symptom|pregnant|allergy|headache|prescription|illness)\b",
    re.IGNORECASE,
)
_FINANCE = re.compile(r"\b(bank|salary|credit card|account number|routing number)\b", re.IGNORECASE)
_IDENTITY = re.compile(
    r"\b(my name|preferred name|full name|passport|date of birth|phone number|email address)\b",
    re.IGNORECASE,
)


def is_sensitive(text: str) -> bool:
    raw = text or ""
    return bool(_HEALTH.search(raw) or _FINANCE.search(raw) or _IDENTITY.search(raw))


def _slug(value: str) -> str:
    words = re.findall(r"[a-z0-9]+", (value or "").lower())
    skip = {"the", "a", "an", "to", "that", "please", "i", "my", "is"}
    kept = [word for word in words if word not in skip]
    return "_".join(kept[:4]) or "value"


def _clean_value(value: str) -> str:
    return " ".join((value or "").replace("?", " ").replace("!", " ").split()).strip(" .")


def _inverted_prefer(raw: str, match) -> bool:
    """True when this preference occurrence sits inside an inverted question such as 'do I prefer'."""
    return any(m.start() <= match.start() < m.end() for m in _PREFER_QUESTION.finditer(raw))


def extract_fact(text: str) -> dict | None:
    """Return a fact spec, or None when the turn is not an explicit fact write."""
    raw = " ".join((text or "").split()).strip()
    if not raw or _INGEST.search(text or ""):
        return None
    if _FORGET.search(raw) and _DONT_FORGET.search(raw) is None:
        return None
    remember = _REMEMBER.search(raw) is not None
    correct = _CORRECT.search(raw) is not None
    name = _PREFERRED_NAME.search(raw) or _NAME.search(raw)
    prefer = _PREFER.search(raw)
    while prefer and not remember and not correct and _inverted_prefer(raw, prefer):
        # Skip an inverted question occurrence and look for a later stated preference.
        prefer = _PREFER.search(raw, prefer.start() + 1)
    health = _HEALTH.search(raw)
    finance = _FINANCE.search(raw)
    sensitive = is_sensitive(raw)
    if sensitive and not remember and not correct:
        return None
    if name:
        value = name.group(1)
        return {
            "op": "correct" if correct and not remember else "write",
            "key": "preferred_name",
            "canonical": value,
            "text": "The preferred name is %s." % value,
            "sensitive": True,
            "quote": raw,
            "write_rule": "correction" if correct else ("explicit_remember" if remember else "explicit_statement"),
        }
    if health and (remember or correct):
        value = health.group(1).lower()
        return {
            "op": "correct" if correct and not remember else "write",
            "key": "health:%s" % value,
            "canonical": value,
            "text": "The user takes %s." % value,
            "sensitive": True,
            "quote": raw,
            "write_rule": "explicit_remember" if remember else "correction",
        }
    if finance and (remember or correct):
        value = finance.group(1).lower()
        return {
            "op": "correct" if correct and not remember else "write",
            "key": "finance:%s" % _slug(value),
            "canonical": value,
            "text": "The user asked to remember a finance fact about %s." % value,
            "sensitive": True,
            "quote": raw,
            "write_rule": "explicit_remember" if remember else "correction",
        }
    if prefer and (remember or correct or not sensitive):
        value = _clean_value(prefer.group(1))
        if not value:
            return None
        if sensitive and not remember and not correct:
            return None
        return {
            "op": "correct" if correct and not remember else "write",
            "key": "preference:%s" % _slug(value),
            "canonical": value,
            "text": "The user prefers %s." % value,
            "sensitive": bool(sensitive),
            "quote": raw,
            "write_rule": "correction" if correct else ("explicit_remember" if remember else "explicit_statement"),
        }
    return None


def forget_key(text: str) -> str | None:
    raw = " ".join((text or "").split()).strip()
    if not raw or _FORGET.search(raw) is None:
        return None
    if _DONT_FORGET.search(raw) is not None:
        return None
    if _IDENTITY.search(raw) or re.search(r"\bpreferred name\b|\bmy name\b", raw, re.IGNORECASE):
        return "preferred_name"
    health = _HEALTH.search(raw)
    if health:
        return "health:%s" % health.group(1).lower()
    finance = _FINANCE.search(raw)
    if finance:
        return "finance:%s" % _slug(finance.group(1).lower())
    # Broad finance cues when the typed forget omits the exact finance token
    # captured by _FINANCE (e.g. "forget my credit card" / "forget my bank").
    if re.search(r"\b(?:credit(?:\s+card)?|bank(?:ing)?|salary|account|routing|balance)\b", raw, re.IGNORECASE):
        if re.search(r"\bcredit\b", raw, re.IGNORECASE):
            return "finance:%s" % _slug("credit card")
        if re.search(r"\bbank\b", raw, re.IGNORECASE):
            return "finance:%s" % _slug("bank")
        if re.search(r"\bsalary\b", raw, re.IGNORECASE):
            return "finance:%s" % _slug("salary")
        if re.search(r"\brouting\b", raw, re.IGNORECASE):
            return "finance:%s" % _slug("routing number")
        return "finance:%s" % _slug("account number")
    prefer = _PREFER.search(raw)
    if prefer:
        return "preference:%s" % _slug(_clean_value(prefer.group(1)))
    return None

def parse_ingest(text: str) -> tuple[str, str] | None:
    match = _INGEST.search(text or "")
    if not match:
        return None
    filename = match.group(1).strip()
    body = match.group(2).strip()
    if not filename or not body:
        return None
    return filename, body


def routing_title(user_text: str) -> str:
    words = (user_text or "").split()
    if len(words) <= 1:
        return "turn"
    return " ".join(words[:-1])


def record_dialogue(store, user_text: str, reply_text: str, *, session_id: str, turn_index: int):
    stamp_source = {"session": session_id, "turn": int(turn_index)}
    turn_id = "dlg%s-%s" % (session_id, int(turn_index))
    chunk_id = "%s#turn" % turn_id
    from ncm_iwsp_gpt1.memory.schema import MemoryEntry

    stamp = store._stamp()
    turn = MemoryEntry(
        id=turn_id,
        partition="dialogue",
        kind="turn",
        status="active",
        chunk_id=chunk_id,
        text="User: %s\nAssistant: %s" % (user_text, reply_text),
        canonical="",
        attributes={"session": session_id, "turn": int(turn_index), "role_pair": True},
        source=stamp_source,
        span=None,
        quote=user_text,
        created_at=stamp,
        updated_at=dict(stamp),
        deleted_at=None,
        write_rule="dialogue_turn",
        confidence="explicit",
        revisions=[],
        not_for_training=True,
        sensitive=False,
    )
    store.add_entry(turn, action="write")
    title_stamp = store._stamp()
    title = MemoryEntry(
        id="%s#title" % turn_id,
        partition="dialogue",
        kind="dialogue_summary",
        status="active",
        chunk_id="%s#title" % turn_id,
        text=routing_title(user_text),
        canonical="",
        attributes={"points_to": chunk_id, "routing_only": True, "session": session_id, "turn": int(turn_index)},
        source=stamp_source,
        span=None,
        quote="",
        created_at=title_stamp,
        updated_at=dict(title_stamp),
        deleted_at=None,
        write_rule="dialogue_title",
        confidence="explicit",
        revisions=[],
        not_for_training=True,
        sensitive=False,
    )
    store.add_entry(title, action="write")
    return turn, title


def ingest_document(store, filename: str, body: str, *, session_id: str, turn_index: int):
    existing = [
        item
        for item in store.active("document")
        if item.attributes.get("filename") == filename
    ]
    file_id = existing[0].id if existing else "doc%s" % uuid.uuid4().hex[:12]
    version = 1
    if existing:
        versions = [int(item.attributes.get("version") or 1) for item in existing]
        version = max(versions) + 1
    prefix = "%s#v%s" % (file_id, version)
    drafts = chunk_document(body, pretok=store.pretok, id_prefix=prefix)
    from ncm_iwsp_gpt1.memory.schema import MemoryEntry

    stored = []
    for draft in drafts:
        stamp = store._stamp()
        entry = MemoryEntry(
            id=file_id,
            partition="document",
            kind="file_chunk",
            status="active",
            chunk_id=draft["chunk_id"],
            text=draft["text"],
            canonical=filename,
            attributes={
                "filename": filename,
                "version": version,
                "token_count": draft["token_count"],
                "max_tokens": draft["max_tokens"],
            },
            source={"session": session_id, "turn": int(turn_index), "filename": filename},
            span=dict(draft["span"]),
            quote="",
            created_at=stamp,
            updated_at=dict(stamp),
            deleted_at=None,
            write_rule="document_ingest",
            confidence="explicit",
            revisions=[],
            supersedes=None,
            not_for_training=True,
            sensitive=False,
        )
        store.add_entry(entry, action="write")
        stored.append(entry)
    if existing and stored:
        store.supersede_chunks([item.chunk_id for item in existing], superseded_by=stored[0].chunk_id)
    return stored
