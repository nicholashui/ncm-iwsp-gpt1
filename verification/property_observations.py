"""Named property observations for the F19 evaluator. Evaluation-only.

A missing observation is NOT_OBSERVED. It is never treated as a successful
negative property.
"""
from __future__ import annotations

OBSERVED_TRUE = "OBSERVED_TRUE"
OBSERVED_FALSE = "OBSERVED_FALSE"
NOT_OBSERVED = "NOT_OBSERVED"

_ALLOWED = (OBSERVED_TRUE, OBSERVED_FALSE, NOT_OBSERVED)


def normalize_observation(value) -> str:
    text = "" if value is None else str(value).strip()
    if text in _ALLOWED:
        return text
    return NOT_OBSERVED


def observation_of(observations, name: str) -> str:
    if not isinstance(observations, dict) or name not in observations:
        return NOT_OBSERVED
    return normalize_observation(observations.get(name))


def required_properties_observed_true(required, observations) -> bool:
    names = tuple(required or ())
    if not names:
        return False
    for name in names:
        if observation_of(observations, name) != OBSERVED_TRUE:
            return False
    return True
