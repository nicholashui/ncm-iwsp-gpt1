"""Per-level temperature schedules for residual VQ sampling.

Index 0 is NCM level 0, the coarsest concept (one cell on a 512-token
window). The last index is the finest residual. "Top" means that coarse
end. "Bottom" means the fine end, not level 0.

A temperature of 0 is argmax. The official chat path broadcasts one scalar,
which stays 0, and does not load the thinking example.
"""

from __future__ import annotations

import math
from pathlib import Path

import yaml

from ncm_iwsp_gpt1.levels import GPT1_LEVELS


class ScheduleError(ValueError):
    """The temperature table cannot be resolved."""


def default_thinking_schedule_path() -> Path:
    """Example schedule shipped with the package. It is not an official default."""
    return Path(__file__).resolve().parents[1] / "configs" / "thinking_schedule.yaml"


def interpolate_temperatures(
    n_levels: int,
    coarse: float,
    fine: float,
    mode: str = "linear_level_index",
    levels=None,
) -> list[float]:
    """Return ``n_levels`` temperatures. Index 0 is the coarsest level.

    ``linear_level_index`` is the example default:
    ``T[i] = coarse + (fine - coarse) * i / (n_levels - 1)``.
    ``linear_log_cells`` is an alternative to measure, not a locked choice.
    Endpoints are pinned to ``coarse`` and ``fine``.
    """
    count = int(n_levels)
    if count < 2:
        raise ScheduleError("n_levels must be at least 2")
    start = float(coarse)
    end = float(fine)
    if start < 0 or end < 0:
        raise ScheduleError("temperature must be >= 0; 0 is argmax")
    if mode == "linear_level_index":
        span = count - 1
        values = [start + (end - start) * index / span for index in range(count)]
    elif mode == "linear_log_cells":
        widths = _cell_widths(count, levels)
        logs = [math.log(float(width)) for width in widths]
        origin = logs[0]
        limit = logs[-1]
        if limit == origin:
            values = [start for _ in range(count)]
        else:
            values = [
                start + (end - start) * (value - origin) / (limit - origin) for value in logs
            ]
    else:
        raise ScheduleError("unknown interpolation %r" % mode)
    values[0] = start
    values[-1] = end
    return values


def _cell_widths(n_levels: int, levels) -> list[int]:
    if levels is None:
        if int(n_levels) == len(GPT1_LEVELS):
            return [int(width) for width in GPT1_LEVELS]
        raise ScheduleError("linear_log_cells needs a levels list of cell counts")
    widths = [int(width) for width in levels]
    if len(widths) != int(n_levels):
        raise ScheduleError("levels length %d != %d" % (len(widths), int(n_levels)))
    if any(width < 1 for width in widths):
        raise ScheduleError("level cell counts must be positive")
    return widths


def load_thinking_schedule(path: str | Path, n_levels: int) -> list[float]:
    """Load a YAML schedule and fit it to ``n_levels`` (including level 0)."""
    target = Path(path)
    data = yaml.safe_load(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ScheduleError("thinking schedule must be a mapping")
    explicit = data.get("temperatures")
    if explicit is not None:
        try:
            values = [float(item) for item in explicit]
        except (TypeError, ValueError) as exc:
            raise ScheduleError("temperatures must be a list of numbers") from exc
        return _check_table(values, n_levels)
    if "coarse_temperature" not in data or "fine_temperature" not in data:
        raise ScheduleError(
            "schedule needs coarse_temperature and fine_temperature, or temperatures"
        )
    mode = str(data.get("interpolation") or "linear_level_index")
    return interpolate_temperatures(
        int(n_levels),
        data["coarse_temperature"],
        data["fine_temperature"],
        mode,
    )


def parse_level_temperatures(
    raw: str | None,
    n_levels: int,
    *,
    scalar: float = 0.0,
    schedule_path: str | Path | None = None,
    thinking: bool = False,
    default_schedule_path: str | Path | None = None,
) -> list[float]:
    """Resolve a length-``n_levels`` table. Index 0 is the coarsest level.

    Priority: an explicit list, then ``schedule_path``, then ``thinking``
    (the example YAML), otherwise broadcast ``scalar``. A non-zero scalar
    combined with a list, a schedule, or thinking is an error. 0 is argmax.
    """
    count = int(n_levels)
    if count < 2:
        raise ScheduleError("n_levels must be at least 2")
    scalar_value = float(scalar)
    if scalar_value < 0:
        raise ScheduleError("temperature must be >= 0; 0 is argmax")
    explicit = None if raw is None else str(raw).strip()
    if explicit == "":
        explicit = None
    scheduled = explicit is not None or schedule_path is not None or bool(thinking)
    if scalar_value != 0.0 and scheduled:
        raise ScheduleError(
            "a non-zero temperature cannot be combined with a level schedule or thinking"
        )
    if explicit is not None:
        return _parse_csv(explicit, count)
    if schedule_path is not None:
        return load_thinking_schedule(schedule_path, count)
    if thinking:
        path = default_schedule_path or default_thinking_schedule_path()
        return load_thinking_schedule(path, count)
    return [scalar_value] * count


def residual_temperatures(n_levels: int, temperature: float, level_temperatures) -> list[float]:
    """Temperatures for levels 1..K-1.

    ``level_temperatures`` may be length K (level 0 included, and ignored
    here) or length K-1. ``None`` broadcasts the scalar, which is today's
    ``generate`` behavior. Callers that sample level 0 should keep index 0
    of a length-K table for the prefix head.
    """
    count = int(n_levels)
    if count < 2:
        raise ValueError("need at least two VQ levels")
    if level_temperatures is None:
        value = float(temperature)
        if value < 0:
            raise ValueError("temperature must be >= 0; 0 is argmax")
        return [value] * (count - 1)
    table = [float(value) for value in level_temperatures]
    for value in table:
        if value < 0:
            raise ValueError("temperature must be >= 0; 0 is argmax")
    if len(table) == count:
        return table[1:]
    if len(table) == count - 1:
        return list(table)
    raise ValueError(
        "level_temperatures must have length %d (including coarsest level 0) or %d"
        % (count, count - 1)
    )


def _parse_csv(raw: str, n_levels: int) -> list[float]:
    parts = [part.strip() for part in str(raw).split(",")]
    if any(part == "" for part in parts):
        raise ScheduleError("level temperatures contain an empty entry")
    try:
        values = [float(part) for part in parts]
    except ValueError as exc:
        raise ScheduleError("level temperatures must be numbers") from exc
    return _check_table(values, n_levels)


def _check_table(values: list[float], n_levels: int) -> list[float]:
    count = int(n_levels)
    if len(values) != count:
        raise ScheduleError(
            "level temperatures length %d != %d (index 0 is the coarsest level)"
            % (len(values), count)
        )
    for value in values:
        if float(value) < 0:
            raise ScheduleError("temperature must be >= 0; 0 is argmax")
    return [float(value) for value in values]
