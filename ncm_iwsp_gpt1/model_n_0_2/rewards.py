"""Reward the spliced visible reply, not the raw planner string and not the generator window."""

from __future__ import annotations


def score_visible_reply(visible: str, prompt: dict) -> float:
    """Keyword overlap on the text a person would read after the splice.

    Role labels left in that span are penalized. This is a placeholder
    reward for the synthetic prompt set, not a chatbot score and not a
    grade on an eval file.
    """
    text = "" if visible is None else str(visible)
    keyword = str((prompt or {}).get("reward_keyword") or "")
    score = 0.0
    if keyword and keyword.lower() in text.lower():
        score += 1.0
    stripped = text.strip()
    if stripped.endswith((".", "!", "?")):
        score += 0.25
    if not stripped:
        score -= 1.0
    for label in ("User:", "Assistant:", "System:"):
        if label in text:
            score -= 1.0
            break
    return float(score)
