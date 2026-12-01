"""Synthetic reward prompts for planner GRPO.

These strings are a training reward set. They are not an eval set, not
``qa.md``, and not ``thinking-qa.md``.
"""

from __future__ import annotations

from pathlib import Path

BANNED_REWARD_MARKERS = (
    "qa.md",
    "thinking-qa.md",
    "tool-use-qa",
    "bookcorpus",
    "webtext",
)

# Placeholder prompts. Keyword overlap is a stand-in reward, not a score on
# any official QA file.
SAMPLE_REWARD_PROMPTS = (
    {
        "id": "synthetic-rain",
        "user": "Tell me about rain",
        "reward_keyword": "storm",
        "split": "reward-train-synthetic",
    },
    {
        "id": "synthetic-cloud",
        "user": "What is a cloud",
        "reward_keyword": "storm",
        "split": "reward-train-synthetic",
    },
    {
        "id": "synthetic-wellbeing",
        "user": "How are you?",
        "reward_keyword": "well",
        "split": "reward-train-synthetic",
    },
    {
        "id": "synthetic-greeting",
        "user": "Hello",
        "reward_keyword": "hello",
        "split": "reward-train-synthetic",
    },
)


class PlannerGrpoError(RuntimeError):
    """The planner GRPO job refused to run."""


def refuse_reward_source(name: str) -> None:
    """Reject eval QA files and the corpora this line does not train on."""
    text = "" if name is None else str(name).replace("\\", "/").lower()
    for marker in BANNED_REWARD_MARKERS:
        if marker in text:
            raise PlannerGrpoError(
                "refusing reward source %r. Planner GRPO uses the synthetic "
                "reward prompts in this package, not %s." % (name, marker)
            )


def load_reward_prompts(path: str | Path | None = None) -> list[dict]:
    """Return the built-in synthetic set, or a JSON list from ``path``."""
    if path is None or str(path).strip() == "":
        return [dict(item) for item in SAMPLE_REWARD_PROMPTS]
    refuse_reward_source(str(path))
    source = Path(path)
    if not source.is_file():
        raise PlannerGrpoError("reward prompt file does not exist: %s" % source)
    import json

    payload = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(payload, list) or not payload:
        raise PlannerGrpoError("reward prompt file must be a non-empty JSON list")
    prompts = []
    for item in payload:
        if not isinstance(item, dict) or not str(item.get("user") or "").strip():
            raise PlannerGrpoError("each reward prompt needs a user string")
        prompts.append(
            {
                "id": str(item.get("id") or "synthetic"),
                "user": str(item["user"]).strip(),
                "reward_keyword": str(item.get("reward_keyword") or ""),
                "split": str(item.get("split") or "reward-train-synthetic"),
            }
        )
    return prompts
