"""One memory row. ``id`` stays stable across corrections. ``chunk_id`` does not."""

from __future__ import annotations

from dataclasses import dataclass, field


def _copy_stamp(stamp):
    if not isinstance(stamp, dict):
        return None
    return {"wall": stamp.get("wall"), "offset": stamp.get("offset")}


@dataclass
class MemoryEntry:
    id: str
    partition: str
    kind: str
    status: str
    chunk_id: str
    text: str
    canonical: str
    attributes: dict = field(default_factory=dict)
    source: dict = field(default_factory=dict)
    span: dict | None = None
    quote: str = ""
    created_at: dict = field(default_factory=dict)
    updated_at: dict = field(default_factory=dict)
    deleted_at: dict | None = None
    write_rule: str = "explicit_statement"
    confidence: str = "explicit"
    revisions: list = field(default_factory=list)
    supersedes: str | None = None
    superseded_by: str | None = None
    not_for_training: bool = True
    sensitive: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "partition": self.partition,
            "kind": self.kind,
            "status": self.status,
            "chunk_id": self.chunk_id,
            "text": self.text,
            "canonical": self.canonical,
            "attributes": dict(self.attributes),
            "source": dict(self.source) if isinstance(self.source, dict) else self.source,
            "span": None if self.span is None else dict(self.span),
            "quote": self.quote,
            "created_at": _copy_stamp(self.created_at),
            "updated_at": _copy_stamp(self.updated_at),
            "deleted_at": _copy_stamp(self.deleted_at),
            "write_rule": self.write_rule,
            "confidence": self.confidence,
            "revisions": list(self.revisions),
            "supersedes": self.supersedes,
            "superseded_by": self.superseded_by,
            "not_for_training": True,
            "sensitive": bool(self.sensitive),
        }

    @classmethod
    def from_dict(cls, raw: dict) -> "MemoryEntry":
        data = dict(raw)
        data["not_for_training"] = True
        data["attributes"] = dict(data.get("attributes") or {})
        data["revisions"] = list(data.get("revisions") or [])
        return cls(**{key: data[key] for key in cls.__dataclass_fields__ if key in data})
