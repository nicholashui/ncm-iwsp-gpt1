"""Hook catalog tests. These do not instantiate the 12/768 target."""

from ncm_iwsp_gpt1.interp.hooks import (
    CONCEPT_LEVELS,
    DEFERRED_HOOKS,
    default_sites,
    hook_level,
    hook_points_from_spec,
)
from ncm_iwsp_gpt1.levels import GPT1_GRID_CELLS, GPT1_LEVELS, square_levels


def test_target_schedule_is_the_documented_square_list():
    assert GPT1_LEVELS == [1, 4, 9, 16, 25, 36, 49, 64, 81, 100, 121, 144, 169, 196, 225, 256, 289, 324, 361, 400, 441, 484, 512]
    assert len(GPT1_LEVELS) == 23
    assert sum(GPT1_LEVELS) == GPT1_GRID_CELLS == 4307
    assert 23 * 23 not in GPT1_LEVELS


def test_smoke_and_target_hook_names_are_unique_and_leveled():
    smoke_levels = square_levels(32)
    assert smoke_levels == [1, 4, 9, 16, 25, 32]
    for levels, n_layer in ((smoke_levels, 2), (GPT1_LEVELS, 12)):
        names = hook_points_from_spec(levels, n_layer, include_deferred=True)
        assert len(names) == len(set(names))
        grouped = {level: 0 for level in CONCEPT_LEVELS}
        for name in names:
            if name in DEFERRED_HOOKS:
                continue
            grouped[hook_level(name)] += 1
        assert all(grouped[level] > 0 for level in CONCEPT_LEVELS)
        for index, width in enumerate(levels):
            assert f"square.level.{index}.indices" in names
            assert f"codebook.level.{index}.indices" in names
            assert f"vq.residual.{index}" in names
        assert f"gen.blocks.{n_layer - 1}.resid_post" in names
        assert "gen.level.1.code_logits" in names
        assert f"gen.level.{len(levels) - 1}.code_logits" in names
        assert "gen.level.0.code_logits" not in names  # level 0 is not a generator target
        for deferred in DEFERRED_HOOKS:
            assert deferred in names


def test_default_sites_skip_qk_unless_requested():
    sites = default_sites(square_levels(32), 2)
    assert "gen.blocks.0.resid_pre" in sites
    assert "gen.blocks.0.q" not in sites
    assert "vq.residual.0" in sites
    catalog = hook_points_from_spec(square_levels(32), 2)
    assert set(sites) <= set(catalog)
