"""Interpretability audit after a programmed weight or feature edit.

iWSP writes weights with a program, then evaluates, then records what
changed and why. This module is the human-readable side of that audit for
the Phase-1 workbench. It does not replace ncm_iwsp_gpt1.audit (the writer
source scanner); it sits beside it.
"""

from __future__ import annotations

import json
import platform
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from pathlib import Path

from ncm_iwsp_gpt1.interp.metrics import as_float


HKT = timezone(timedelta(hours=8), name="Asia/Hong_Kong")


def _now_hkt() -> str:
    return datetime.now(HKT).strftime("%Y-%m-%d %H:%M:%S Asia/Hong_Kong")


def _git_commit(repo: Path) -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo),
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return out.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


@dataclass
class InterpAudit:
    title: str
    reason: str
    changed: list
    metrics_before: dict
    metrics_after: dict
    deltas: dict
    metadata: dict = field(default_factory=dict)
    timestamp: str = field(default_factory=_now_hkt)

    def to_dict(self) -> dict:
        changed = []
        for item in self.changed:
            row = dict(item)
            if "previous" in row:
                prev = row["previous"]
                row["previous"] = "tensor" if hasattr(prev, "shape") else prev
            changed.append(row)
        return {
            "title": self.title,
            "reason": self.reason,
            "changed": changed,
            "metrics_before": self.metrics_before,
            "metrics_after": self.metrics_after,
            "deltas": self.deltas,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
        }

    def to_markdown(self) -> str:
        lines = [
            f"# {self.title}",
            "",
            f"- Time: {self.timestamp}",
            f"- Reason: {self.reason}",
            "",
            "## What changed",
            "",
        ]
        if not self.changed:
            lines.append("(no parameter records)")
        for item in self.changed:
            name = item.get("parameter") or item.get("site") or "edit"
            extra = {k: v for k, v in item.items() if k not in {"previous", "parameter"}}
            lines.append(f"- `{name}` {extra}")
        lines.extend(["", "## Metrics", "", "| metric | before | after | delta |", "| --- | ---: | ---: | ---: |"])
        keys = sorted(set(self.metrics_before) | set(self.metrics_after) | set(self.deltas))
        for key in keys:
            before = self.metrics_before.get(key, "")
            after = self.metrics_after.get(key, "")
            delta = self.deltas.get(key, "")
            lines.append(f"| `{key}` | {before} | {after} | {delta} |")
        lines.extend(["", "## Reproducibility", ""])
        for key, value in self.metadata.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
        return "\n".join(lines)


def _delta_maps(before: dict, after: dict) -> dict:
    deltas = {}
    for key in set(before) | set(after):
        if key in before and key in after:
            try:
                deltas[key] = as_float(after[key]) - as_float(before[key])
            except (TypeError, ValueError):
                continue
    return deltas


def apply_programmed_edit(
    *,
    title: str,
    reason: str,
    edit_fn,
    restore_fn=None,
    evaluate_fn,
    metadata: dict | None = None,
    restore: bool = True,
) -> InterpAudit:
    """Run ``evaluate_fn``, apply ``edit_fn``, evaluate again, optionally restore.

    ``edit_fn`` must write weights or features with a program. It must not
    call backward or an optimizer. It may return a list or dict of change
    records.
    """
    before = evaluate_fn()
    record = edit_fn()
    if record is None:
        changed = []
    elif isinstance(record, list):
        changed = record
    else:
        changed = [record]
    after = evaluate_fn()
    if restore and restore_fn is not None:
        restore_fn(record)
    meta = {
        "python": platform.python_version(),
        "platform": platform.platform(),
    }
    if metadata:
        meta.update(metadata)
    return InterpAudit(
        title=title,
        reason=reason,
        changed=changed,
        metrics_before={k: as_float(v) if _numeric(v) else v for k, v in before.items()},
        metrics_after={k: as_float(v) if _numeric(v) else v for k, v in after.items()},
        deltas=_delta_maps(before, after),
        metadata=meta,
    )


def _numeric(value) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return True
    return hasattr(value, "numel") and hasattr(value, "detach")


def write_audit(audit: InterpAudit, out_dir: str | Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / "interp_audit.md"
    json_path = out_dir / "interp_audit.json"
    md_path.write_text(audit.to_markdown(), encoding="utf-8")
    json_path.write_text(json.dumps(audit.to_dict(), indent=2, default=str), encoding="utf-8")
    return {"markdown": str(md_path), "json": str(json_path)}
