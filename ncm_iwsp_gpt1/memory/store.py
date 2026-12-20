"""Append-only memory store. Status changes add a line. They do not rewrite text."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from ncm_iwsp_gpt1.memory.index import blend_scores, bm25_scores, semantic_scores, tokenize
from ncm_iwsp_gpt1.memory.paths import MemoryError
from ncm_iwsp_gpt1.memory.schema import MemoryEntry
from ncm_iwsp_gpt1.pretok import GPT2BPE

HK = ZoneInfo("Asia/Hong_Kong")


def _new_id() -> str:
    return "mem%s" % uuid.uuid4().hex[:16]


class MemoryStore:
    def __init__(self, path, *, clock=None, pretok=None, embedder=None):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        notice = self.path / "NOT_FOR_TRAINING.txt"
        if not notice.exists():
            notice.write_text(
                "This directory is memory for a Model N 0.2 preview. Do not train on it.\n",
                encoding="utf-8",
            )
        self.entries_path = self.path / "entries.jsonl"
        self.audit_path = self.path / "audit.jsonl"
        self.clock = clock or (lambda: datetime.now(HK))
        self.pretok = pretok or GPT2BPE()
        self.embedder = embedder
        self._offset = 0
        self._lines: list[dict] = []
        self._audit: list[dict] = []
        self._load()

    def _now_wall(self) -> str:
        wall = self.clock()
        if wall.tzinfo is None:
            wall = wall.replace(tzinfo=HK)
        else:
            wall = wall.astimezone(HK)
        return wall.isoformat(timespec="seconds")

    def _stamp(self) -> dict:
        stamp = {"wall": self._now_wall(), "offset": self._offset}
        self._offset += 1
        return stamp

    def _load(self) -> None:
        if self.entries_path.exists():
            for line in self.entries_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self._lines.append(json.loads(line))
        if self.audit_path.exists():
            for line in self.audit_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self._audit.append(json.loads(line))
        offsets = []
        for row in self._lines + self._audit:
            for key in ("created_at", "updated_at", "deleted_at"):
                stamp = row.get(key)
                if isinstance(stamp, dict) and isinstance(stamp.get("offset"), int):
                    offsets.append(stamp["offset"])
            if isinstance(row.get("store_offset"), int):
                offsets.append(row["store_offset"])
        self._offset = (max(offsets) + 1) if offsets else 0

    def _append_line(self, entry: MemoryEntry) -> None:
        payload = entry.to_dict()
        self._lines.append(payload)
        with self.entries_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")

    def audit(self, action: str, **fields) -> None:
        stamp = self._stamp()
        row = {"action": action, "store_offset": stamp["offset"], "at": stamp}
        row.update(fields)
        self._audit.append(row)
        with self.audit_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    def audit_records(self) -> list[dict]:
        return [dict(row) for row in self._audit]

    def raw_records(self) -> list[dict]:
        return [dict(row) for row in self._lines]

    def _latest_map(self) -> dict[str, MemoryEntry]:
        found: dict[str, MemoryEntry] = {}
        for row in self._lines:
            found[row["chunk_id"]] = MemoryEntry.from_dict(row)
        return found

    def active(self, partition: str | None = None) -> list[MemoryEntry]:
        rows = []
        for entry in self._latest_map().values():
            if entry.status != "active":
                continue
            if partition is not None and entry.partition != partition:
                continue
            rows.append(entry)
        rows.sort(key=lambda item: int((item.created_at or {}).get("offset") or 0))
        return rows

    def active_fact(self, key: str) -> MemoryEntry | None:
        matches = [item for item in self.active("fact") if item.attributes.get("key") == key]
        if not matches:
            return None
        return matches[-1]

    def get_chunk(self, chunk_id: str) -> MemoryEntry | None:
        return self._latest_map().get(chunk_id)

    def add_fact(
        self,
        *,
        key,
        text,
        canonical,
        sensitive,
        quote,
        write_rule,
        source,
        confidence="explicit",
        kind=None,
        entry_id=None,
    ) -> MemoryEntry:
        existing = self.active_fact(key)
        if existing is not None and existing.confidence == "explicit" and confidence != "explicit":
            raise MemoryError("planner extracts must not overwrite explicit memory")
        if existing is not None:
            entry = self._supersede_fact(
                existing,
                key=key,
                text=text,
                canonical=canonical,
                sensitive=sensitive,
                quote=quote,
                write_rule=write_rule,
                source=source,
                confidence=confidence,
                kind=kind,
            )
            self._supersede_sibling_preferences(key, entry.chunk_id, write_rule=write_rule)
            return entry
        stamp = self._stamp()
        fact_id = entry_id or _new_id()
        chunk_id = "%s#r1" % fact_id
        entry = MemoryEntry(
            id=fact_id,
            partition="fact",
            kind=kind or _fact_kind(key),
            status="active",
            chunk_id=chunk_id,
            text=str(text),
            canonical=str(canonical),
            attributes={"key": key},
            source=dict(source or {}),
            span=None,
            quote=str(quote or ""),
            created_at=stamp,
            updated_at=dict(stamp),
            deleted_at=None,
            write_rule=write_rule,
            confidence=confidence,
            revisions=[],
            supersedes=None,
            superseded_by=None,
            not_for_training=True,
            sensitive=bool(sensitive),
        )
        self._append_line(entry)
        self.audit("write", chunk_id=chunk_id, entry_id=fact_id, partition="fact", key=key)
        self._supersede_sibling_preferences(key, chunk_id, write_rule=write_rule)
        return entry

    def _supersede_sibling_preferences(self, key, superseded_by: str, *, write_rule: str) -> None:
        """On preference corrections, retire other active preference:* keys.

        Preference facts use key preference:<slug>, so correcting dark->light
        would otherwise leave the old dark_mode row active under a different key.
        """
        if write_rule != "correction":
            return
        key = str(key or "")
        if not key.startswith("preference:"):
            return
        others = []
        for item in self.active("fact"):
            other_key = str((item.attributes or {}).get("key") or "")
            if other_key.startswith("preference:") and other_key != key:
                others.append(item.chunk_id)
        if others:
            self.supersede_chunks(others, superseded_by=superseded_by)

    def _supersede_fact(self, existing: MemoryEntry, **fields) -> MemoryEntry:
        stamp = self._stamp()
        revision = len(existing.revisions) + 2
        chunk_id = "%s#r%s" % (existing.id, revision)
        entry = MemoryEntry(
            id=existing.id,
            partition="fact",
            kind=fields.get("kind") or existing.kind,
            status="active",
            chunk_id=chunk_id,
            text=str(fields["text"]),
            canonical=str(fields["canonical"]),
            attributes={"key": fields["key"]},
            source=dict(fields.get("source") or {}),
            span=None,
            quote=str(fields.get("quote") or ""),
            created_at=dict(existing.created_at),
            updated_at=stamp,
            deleted_at=None,
            write_rule=fields["write_rule"],
            confidence=fields.get("confidence") or "explicit",
            revisions=list(existing.revisions) + [existing.chunk_id],
            supersedes=existing.chunk_id,
            superseded_by=None,
            not_for_training=True,
            sensitive=bool(fields["sensitive"]),
        )
        self._append_line(entry)
        self._mark(existing.chunk_id, status="superseded", superseded_by=chunk_id, updated_at=stamp)
        self.audit(
            "correct",
            chunk_id=chunk_id,
            entry_id=existing.id,
            partition="fact",
            supersedes=existing.chunk_id,
            key=fields["key"],
        )
        return entry

    def add_entry(self, entry: MemoryEntry, *, action="write") -> MemoryEntry:
        entry.not_for_training = True
        if entry.created_at is None or not entry.created_at:
            stamp = self._stamp()
            entry.created_at = stamp
            entry.updated_at = dict(stamp)
        self._append_line(entry)
        self.audit(action, chunk_id=entry.chunk_id, entry_id=entry.id, partition=entry.partition)
        return entry

    def soft_delete(self, chunk_id: str) -> MemoryEntry:
        current = self.get_chunk(chunk_id)
        if current is None:
            raise MemoryError("unknown chunk")
        stamp = self._stamp()
        self._mark(chunk_id, status="deleted", deleted_at=stamp, updated_at=stamp)
        self.audit("delete", chunk_id=chunk_id, entry_id=current.id, partition=current.partition)
        deleted = self.get_chunk(chunk_id)
        return deleted

    def supersede_chunks(self, chunk_ids, *, superseded_by: str) -> None:
        stamp = self._stamp()
        for chunk_id in chunk_ids:
            self._mark(chunk_id, status="superseded", superseded_by=superseded_by, updated_at=dict(stamp))
        self.audit("correct", chunk_id=superseded_by, supersedes=list(chunk_ids), partition="document")

    def _mark(self, chunk_id: str, **changes) -> None:
        current = self.get_chunk(chunk_id)
        if current is None:
            raise MemoryError("unknown chunk")
        payload = current.to_dict()
        payload["text"] = current.text
        payload.update(changes)
        if "updated_at" not in changes:
            payload["updated_at"] = self._stamp()
        self._append_line(MemoryEntry.from_dict(payload))

    def search(self, query: str, *, partitions, limit: int = 5) -> list[MemoryEntry]:
        chosen = {str(part) for part in partitions}
        rows = [item for item in self.active() if item.partition in chosen]
        if not rows:
            return []
        documents = [tokenize(item.text) for item in rows]
        lexical = bm25_scores(query, documents)
        semantic = semantic_scores(query, [item.text for item in rows], self.embedder)
        scores = blend_scores(lexical, semantic)
        ranked = []
        for entry, score in zip(rows, scores):
            if score <= 0.0:
                continue
            ranked.append((score, int((entry.updated_at or entry.created_at or {}).get("offset") or 0), entry))
        ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [item[2] for item in ranked[: int(limit)]]


def _fact_kind(key: str) -> str:
    if key == "preferred_name":
        return "profile_fact"
    if str(key).startswith("health:") or str(key).startswith("finance:"):
        return "profile_fact"
    return "preference"
