"""Causal interventions and the iWSP interpretability audit hook."""

from pathlib import Path

import torch
import pytest

from ncm_iwsp_gpt1.interp.audit_report import apply_programmed_edit, write_audit
from ncm_iwsp_gpt1.interp.cache import run_with_cache
from ncm_iwsp_gpt1.interp.interventions import (
    mean_ablate_level,
    patch_levels,
    restore_codebook_entry,
    steer_codebook_entry,
    steer_running_latent,
    token_logits_from_codes,
    token_logits_from_latent,
    zero_ablate_level,
)
from ncm_iwsp_gpt1.interp.loader import load_hooked_ncm
from ncm_iwsp_gpt1.interp.metrics import as_float, cross_entropy, logit_diff
from ncm_iwsp_gpt1.interp.tasks import TASKS, materialize, score_logits


@pytest.fixture(scope="module")
def model():
    return load_hooked_ncm("configs/interp_smoke.yaml", device="cpu", seed=0)


@pytest.fixture(scope="module")
def pair(model):
    prepared = materialize(model, TASKS[0])
    clean_out, _ = run_with_cache(model, prepared["clean_ids"], sites=["codebook.indices", "token.logits"])
    corrupted_out, _ = run_with_cache(
        model, prepared["corrupted_ids"], sites=["codebook.indices", "token.logits"]
    )
    return prepared, clean_out, corrupted_out


def test_tasks_materialize_inside_the_window(model):
    for case in TASKS:
        prepared = materialize(model, case)
        assert prepared["clean_ids"].shape == (1, model.context_length)
        assert prepared["clean_position"] >= 0
        assert prepared["correct_id"] != prepared["incorrect_id"]


def test_patch_all_codes_recovers_clean_logits(model, pair):
    prepared, clean_out, corrupted_out = pair
    assert not torch.equal(clean_out.codes, corrupted_out.codes)
    patched = patch_levels(
        corrupted_out.codes.to(model.device),
        clean_out.codes.to(model.device),
        model.levels,
        "all",
    )
    logits = token_logits_from_codes(model, patched).cpu()
    assert torch.allclose(logits, clean_out.token_logits, atol=1e-5, rtol=1e-5)
    # A no-op patch leaves the corrupted reconstruction unchanged.
    none = patch_levels(
        corrupted_out.codes.to(model.device),
        clean_out.codes.to(model.device),
        model.levels,
        [],
    )
    left = token_logits_from_codes(model, none).cpu()
    assert torch.allclose(left, corrupted_out.token_logits, atol=1e-5, rtol=1e-5)


def test_zero_and_mean_ablate_change_square_level(model, pair):
    _prepared, clean_out, _ = pair
    codes = clean_out.codes.to(model.device)
    baseline = token_logits_from_codes(model, codes)
    latent = model.vqvae.vq.idx_to_z_q(codes)
    from ncm_iwsp_gpt1.interp.interventions import reconstruct_with_level_override

    # Zero vectors still go through upsample + quant_resi (Phi), so the latent
    # need not be exactly 0, but it must differ from the original codes.
    latent_zero = reconstruct_with_level_override(
        model.vqvae.vq, codes, model.levels, {level: "zero" for level in range(len(model.levels))}
    )
    again = reconstruct_with_level_override(
        model.vqvae.vq, codes, model.levels, {level: "zero" for level in range(len(model.levels))}
    )
    assert torch.allclose(latent_zero, again, atol=1e-6, rtol=1e-6)
    assert not torch.allclose(latent_zero, latent, atol=1e-5, rtol=1e-5)
    decoded_zero = token_logits_from_latent(model, latent_zero)
    assert not torch.allclose(decoded_zero, baseline, atol=1e-4, rtol=1e-4)

    level0_mean = mean_ablate_level(model.vqvae.vq, codes, model.levels, 0)
    level0_zero = zero_ablate_level(model.vqvae.vq, codes, model.levels, 0)
    assert not torch.allclose(level0_mean, latent, atol=1e-5, rtol=1e-5)
    assert not torch.allclose(level0_zero, latent, atol=1e-5, rtol=1e-5)


def test_steer_running_and_codebook_change_logits(model, pair):
    prepared, clean_out, _ = pair
    codes = clean_out.codes.to(model.device)
    baseline = token_logits_from_codes(model, codes)
    direction = torch.linspace(-1.0, 1.0, model.embed_dim, device=model.device)
    steered = steer_running_latent(model.vqvae.vq, codes, model.levels, level=0, direction=direction, scale=1.0)
    steered_logits = token_logits_from_latent(model, steered)
    assert not torch.allclose(steered_logits, baseline, atol=1e-5, rtol=1e-5)

    used = int(codes[0, 0].item())  # level 0 is the first cell
    record = steer_codebook_entry(model.vqvae.vq, level=0, entry=used, direction=direction.cpu(), scale=1.0)
    edited = token_logits_from_codes(model, codes)
    assert not torch.allclose(edited, baseline, atol=1e-5, rtol=1e-5)
    restore_codebook_entry(model.vqvae.vq, record)
    restored = token_logits_from_codes(model, codes)
    assert torch.allclose(restored, baseline, atol=1e-5, rtol=1e-5)
    # Keep the fixture model clean for later tests.
    _ = prepared


def test_programmed_edit_writes_an_audit_report(model, pair, tmp_path):
    prepared, clean_out, _ = pair
    codes = clean_out.codes.to(model.device)
    direction = torch.linspace(-1.0, 1.0, model.embed_dim)

    def evaluate():
        logits = token_logits_from_codes(model, codes).cpu()
        return {
            "logit_diff": as_float(
                logit_diff(logits, prepared["clean_position"], prepared["correct_id"], prepared["incorrect_id"])
            ),
            "token_ce": as_float(cross_entropy(logits, prepared["clean_ids"].cpu())),
        }

    def edit():
        used = int(codes[0, 0].item())
        return steer_codebook_entry(model.vqvae.vq, level=0, entry=used, direction=direction, scale=0.75)

    audit = apply_programmed_edit(
        title="toy codebook edit",
        reason="Steer one codebook atom and record the reconstruction metric delta.",
        edit_fn=edit,
        restore_fn=lambda record: restore_codebook_entry(model.vqvae.vq, record),
        evaluate_fn=evaluate,
        metadata={"seed": 0, "init": "random"},
        restore=True,
    )
    assert audit.reason.startswith("Steer")
    assert audit.changed[0]["parameter"].startswith("vq.embeddings.0.weight")
    assert audit.deltas["token_ce"] != 0.0 or audit.deltas["logit_diff"] != 0.0
    # Weights were restored: a fresh eval matches the pre-edit numbers.
    after_restore = evaluate()
    assert after_restore["token_ce"] == pytest.approx(audit.metrics_before["token_ce"], abs=1e-6)
    paths = write_audit(audit, tmp_path)
    text = Path(paths["markdown"]).read_text(encoding="utf-8")
    assert "toy codebook edit" in text
    assert "token_ce" in text
    assert "Asia/Hong_Kong" in audit.timestamp
