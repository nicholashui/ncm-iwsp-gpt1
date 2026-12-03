"""Cache shape and consistency tests on the runnable (context 32) config."""

import torch
import pytest

from ncm_iwsp_gpt1.interp.cache import run_with_cache
from ncm_iwsp_gpt1.interp.code_lens import generator_concept_lens, square_decode_lens
from ncm_iwsp_gpt1.interp.loader import load_hooked_ncm
from ncm_iwsp_gpt1.interp.windows import encode_text_window
from ncm_iwsp_gpt1.levels import square_levels


@pytest.fixture(scope="module")
def model():
    return load_hooked_ncm("configs/interp_smoke.yaml", device="cpu", seed=0)


def test_loader_exposes_named_hooks(model):
    points = model.hook_points()
    assert model.levels == square_levels(32)
    assert model.n_layer == 2
    assert model.codebook_size == 64
    assert "token.ids" in points
    assert "codebook.level.0.indices" in points
    assert "square.level.5.running" in points
    assert "vq.residual.2" in points
    assert "gen.blocks.1.mlp_out" in points


def test_cache_shapes_and_official_encode_match(model, tmp_path):
    token_ids = encode_text_window(model.pretok, "The capital of France is Paris.", model.context_length)
    output, cache = run_with_cache(model, token_ids)
    cells = sum(model.levels)
    target_len = sum(model.levels[1:])
    seq = model.generator.prefix_len + target_len
    assert output.codes.shape == (1, cells)
    assert output.token_logits.shape == (1, model.context_length, model.pretok.vocab_size)
    assert output.code_logits.shape[0] == 1
    assert output.code_logits.shape[1] == target_len
    official = model.vqvae.encode(token_ids.to(model.device)).cpu()
    assert torch.equal(output.codes, official)
    shapes = cache.shapes()
    assert shapes["token.embed"] == (1, 32, model.embed_dim)
    assert shapes["token.pre_quant"] == (1, 32, model.embed_dim)
    assert shapes["codebook.indices"] == (1, cells)
    assert shapes["square.level.0.indices"] == (1, 1)
    assert shapes["square.level.5.running"] == (1, 32, model.embed_dim)
    assert shapes["vq.residual.0"] == (1, 32, model.embed_dim)
    assert shapes["gen.latents"] == (1, seq, model.embed_dim)
    assert shapes["gen.blocks.0.resid_pre"] == (1, seq, model.embed_dim)
    assert shapes["gen.blocks.0.resid_post"] == (1, seq, model.embed_dim)
    assert shapes["gen.level.1.code_logits"] == (1, 4, model.codebook_size)
    assert shapes["gen.ln_f"] == (1, seq, model.n_layer and model.embed_dim)
    path = tmp_path / "cache.pt"
    cache.save(path)
    loaded = cache.load(path)
    assert loaded.names() == cache.names()
    assert torch.equal(loaded["codebook.indices"], cache["codebook.indices"])


def test_optional_qk_and_pattern_shapes(model):
    token_ids = encode_text_window(model.pretok, "alpha beta alpha beta", model.context_length)
    _output, cache = run_with_cache(
        model,
        token_ids,
        sites=["gen.blocks.0.q", "gen.blocks.0.k", "gen.blocks.0.v", "gen.blocks.0.attn_pattern"],
    )
    seq = model.generator.prefix_len + sum(model.levels[1:])
    heads = model.generator.n_head
    dim = model.embed_dim // heads
    assert cache.shapes()["gen.blocks.0.q"] == (1, heads, seq, dim)
    assert cache.shapes()["gen.blocks.0.attn_pattern"] == (1, heads, seq, seq)


def test_code_lens_shapes(model):
    token_ids = encode_text_window(model.pretok, "The capital of France is Paris.", model.context_length)
    output, _ = run_with_cache(model, token_ids, sites=["codebook.indices"])
    square = square_decode_lens(model, output.codes, top_k=4)
    assert len(square) == len(model.levels)
    assert square[0]["finest_included"] == 0
    assert square[-1]["finest_included"] == len(model.levels) - 1
    assert square[-1]["logits"].shape == (1, 32, model.pretok.vocab_size)
    concept = generator_concept_lens(model, output.token_ids, output.codes, top_k=4)
    assert [row["site"] for row in concept] == [
        "gen.blocks.0.resid_post",
        "gen.blocks.1.resid_post",
        "gen.lm_heads",
    ]
    assert concept[-1]["code_logits"].shape[1] == sum(model.levels[1:])
