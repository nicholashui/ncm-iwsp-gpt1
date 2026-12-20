"""Three-way recount of recorded case statuses. Evaluation-only.

The three counts use different methods. They are not a test run.
"""
from __future__ import annotations

from collections import Counter


def _status(row) -> str:
    if isinstance(row, dict):
        return str(row.get("status") or "").strip().upper()
    return str(row or "").strip().upper()


def count_by_counter(rows) -> dict:
    counts = Counter(_status(row) for row in (rows or ()))
    return dict(counts)


def count_by_scan(rows) -> dict:
    counts = {}
    for row in rows or ():
        status = _status(row)
        counts[status] = counts.get(status, 0) + 1
    return counts


def count_by_groups(rows) -> dict:
    buckets = {}
    for row in rows or ():
        buckets.setdefault(_status(row), []).append(row)
    return {status: len(items) for status, items in buckets.items()}


def three_way_recount(rows) -> dict:
    first = count_by_counter(rows)
    second = count_by_scan(rows)
    third = count_by_groups(rows)
    agree = first == second == third
    return {
        "counter": first,
        "scan": second,
        "groups": third,
        "agree": agree,
        "total": len(list(rows or ())),
    }
