"""Temperature-table parsing. No checkpoints and no network."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ncm_iwsp_gpt1.levels import GPT1_LEVELS, square_levels
from ncm_iwsp_gpt1.thinking_schedule import (
    ScheduleError,
    default_thinking_schedule_path,
    interpolate_temperatures,
    load_thinking_schedule,
    parse_level_temperatures,
    residual_temperatures,
)


def test_square_levels_still_start_at_one_and_end_at_512():
    levels = square_levels(512)
    assert levels == GPT1_LEVELS
    assert len(levels) == 23
    assert levels[0] == 1
    assert levels[-2] == 484
    assert levels[-1] == 512


def test_scalar_zero_broadcasts_argmax():
    table = parse_level_temperatures(None, 23, scalar=0.0)
    assert table == [0.0] * 23


def test_linear_level_index_pins_coarse_and_fine_ends():
    table = interpolate_temperatures(23, 0.2, 0.75, mode="linear_level_index")
    assert table[0] == 0.2
    assert table[-1] == 0.75
    assert all(table[index] <= table[index + 1] + 1e-12 for index in range(22))
    assert table[1] > table[0]


def test_log_cell_interpolation_uses_level_zero_as_the_coarse_end():
    table = interpolate_temperatures(23, 0.2, 0.75, mode="linear_log_cells")
    assert table[0] == 0.2
    assert table[-1] == 0.75
    assert all(table[index] <= table[index + 1] + 1e-12 for index in range(22))
    by_index = interpolate_temperatures(23, 0.2, 0.75, mode="linear_level_index")
    assert table[1] != pytest.approx(by_index[1])


def test_bad_tables_fail():
    with pytest.raises(ScheduleError):
        parse_level_temperatures("0.2,0.3", 23)
    with pytest.raises(ScheduleError):
        parse_level_temperatures("0.2,-0.1," + ",".join(["0.3"] * 21), 23)
    with pytest.raises(ScheduleError):
        parse_level_temperatures("0.2,0.3", 23, scalar=0.4)
    with pytest.raises(ScheduleError):
        parse_level_temperatures(None, 23, scalar=0.5, thinking=True)
    with pytest.raises(ScheduleError):
        interpolate_temperatures(4, 0.2, 0.75, mode="linear_log_cells")


def test_explicit_yaml_length_must_match(tmp_path):
    schedule = load_thinking_schedule(default_thinking_schedule_path(), 23)
    assert len(schedule) == 23
    assert schedule[0] == 0.2
    assert schedule[-1] == 0.75
    short = load_thinking_schedule(default_thinking_schedule_path(), 6)
    assert len(short) == 6
    assert short[0] == 0.2
    assert short[-1] == 0.75

    path = Path("configs/thinking_schedule.yaml")
    broken = yaml.safe_load(path.read_text(encoding="utf-8"))
    broken["temperatures"] = [0.2, 0.75]
    target = tmp_path / "broken_schedule.yaml"
    target.write_text(yaml.safe_dump(broken), encoding="utf-8")
    with pytest.raises(ScheduleError, match="length"):
        load_thinking_schedule(target, 23)


def test_residual_table_accepts_length_k_and_rejects_other_lengths():
    assert residual_temperatures(4, 0.0, None) == [0.0, 0.0, 0.0]
    assert residual_temperatures(4, 0.0, [0.2, 0.3, 0.4, 0.75]) == [0.3, 0.4, 0.75]
    assert residual_temperatures(4, 0.0, [0.3, 0.4, 0.75]) == [0.3, 0.4, 0.75]
    with pytest.raises(ValueError):
        residual_temperatures(4, 0.0, [0.2, 0.75])


def test_official_parser_stays_temperature_zero_without_thinking():
    from ncm_iwsp_gpt1.chat_lmsplice import build_parser
    from ncm_iwsp_gpt1.cli import build_parser as build_cli

    required = [
        "--config",
        "configs/target_phase3.yaml",
        "--tokenizer",
        "tokenizer.pt",
        "--finetune",
        "latest.pt",
        "--prefix-head",
        "prefix_level0.pt",
        "--dialogue",
    ]
    parser = build_parser()
    args = parser.parse_args(required)
    assert args.temperature == 0.0
    assert args.thinking is False
    assert args.tools is False
    assert args.level_temperatures is None
    assert args.thinking_schedule is None
    help_text = parser.format_help().lower()
    assert "coarsest" in help_text
    assert "packed" not in help_text

    thinking = parser.parse_args(required + ["--thinking"])
    assert thinking.thinking is True
    assert thinking.temperature == 0.0

    cli_args = build_cli().parse_args(["official-chat", *required])
    assert cli_args.thinking is False
    assert cli_args.temperature == 0.0
    assert cli_args.tools is False

    official = Path("scripts/official_chat.sh").read_text(encoding="utf-8")
    wrapper = Path("scripts/thinking_chat.sh").read_text(encoding="utf-8")
    assert "--thinking" not in official
    assert "--tools" not in official
    assert "--temperature 0" in official
    assert "--thinking" in wrapper
    assert "official_chat.sh" in wrapper


def test_thinking_on_loads_the_example_schedule_only_when_asked():
    quiet = parse_level_temperatures(None, 23, scalar=0.0, thinking=False)
    assert quiet == [0.0] * 23
    active = parse_level_temperatures(None, 23, scalar=0.0, thinking=True)
    assert active[0] == 0.2
    assert active[-1] == 0.75
    explicit = parse_level_temperatures(
        ",".join(str(value) for value in active),
        23,
        scalar=0.0,
        thinking=True,
    )
    assert explicit == active
