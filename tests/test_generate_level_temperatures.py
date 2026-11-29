"""Per-level sampling on the small CPU config. No official checkpoint."""

from __future__ import annotations

import pytest
import torch

from ncm_iwsp_gpt1.build import build_models
from ncm_iwsp_gpt1.chat import ChatError, open_session
from ncm_iwsp_gpt1.config import load_config
from ncm_iwsp_gpt1.prefix_level0 import sample_logits
from ncm_iwsp_gpt1.thinking_loop import select_sketch_checkpoints


@pytest.fixture(scope="module")
def tiny_models():
    cfg = load_config("configs/gpt1_data.yaml")
    pretok, vqvae, generator = build_models(cfg)
    return cfg, pretok, vqvae, generator


def test_omitted_schedule_matches_scalar_argmax(tiny_models):
    _cfg, _pretok, _vqvae, generator = tiny_models
    level0 = torch.zeros(1, 1, dtype=torch.long)
    prefix = torch.zeros(1, int(generator.prefix_len), dtype=torch.long)
    torch.manual_seed(0)
    baseline = generator.generate(level0, prefix, temperature=0.0)
    zeros = [0.0] * len(generator.levels)
    torch.manual_seed(0)
    scheduled = generator.generate(level0, prefix, temperature=0.0, level_temperatures=zeros)
    assert torch.equal(baseline, scheduled)
    assert int(scheduled[0, 0].item()) == int(level0[0, 0].item())
    assert scheduled.shape[1] == sum(generator.levels)
    assert load_config("configs/gpt1_data.yaml")["generator"]["predict_level0"] is False


def test_each_residual_level_receives_its_own_temperature(tiny_models):
    _cfg, _pretok, _vqvae, generator = tiny_models
    seen = []
    real = generator._sample

    def record(logits, temperature, top_k, top_p):
        seen.append(float(temperature))
        return real(logits, 0.0, top_k, top_p)

    generator._sample = record
    try:
        table = [0.0, 0.0, 0.5, 0.0, 0.0, 0.0]
        level0 = torch.zeros(1, 1, dtype=torch.long)
        prefix = torch.zeros(1, int(generator.prefix_len), dtype=torch.long)
        generator.generate(level0, prefix, temperature=0.0, level_temperatures=table)
    finally:
        generator._sample = real
    assert seen == [0.0, 0.5, 0.0, 0.0, 0.0]
    with pytest.raises(ValueError, match="level_temperatures"):
        generator.generate(level0, prefix, level_temperatures=[0.2, 0.75])


def test_positive_temperature_can_leave_argmax_while_zero_cannot(tiny_models):
    _cfg, _pretok, _vqvae, generator = tiny_models
    logits = torch.tensor([[[0.0, 5.0, 4.9, 0.1]]])
    assert int(generator._sample(logits, 0.0, 0, 1.0).item()) == 1
    assert int(sample_logits(logits[0], 0.0, 0, 1.0).item()) == 1
    left = False
    for seed in range(30):
        torch.manual_seed(seed)
        draw = int(generator._sample(logits, 5.0, 0, 1.0).item())
        if draw != 1:
            left = True
            break
    assert left


def test_sketches_keep_level_zero_as_the_coarse_snapshot(tiny_models):
    _cfg, _pretok, vqvae, generator = tiny_models
    level0 = torch.zeros(1, 1, dtype=torch.long)
    prefix = torch.zeros(1, int(generator.prefix_len), dtype=torch.long)
    sketches = []
    generator.generate(level0, prefix, temperature=0.0, sketches=sketches)
    assert [item["level"] for item in sketches] == list(range(len(generator.levels)))
    assert sketches[0]["cells"] == generator.levels[0] == 1
    assert sketches[-1]["cells"] == generator.levels[-1]
    assert sketches[0]["running"].shape[1] == generator.levels[-1]
    picked = select_sketch_checkpoints(sketches)
    assert [item["level"] for item in picked] == [0, len(sketches) // 2, sketches[-1]["level"]]

    width = sum(generator.levels)
    indices = torch.randint(0, int(vqvae.vq.embeddings[0].num_embeddings), (1, width))
    full = vqvae.vq.idx_to_z_q(indices)
    same = vqvae.vq.idx_to_z_q_upto(indices, len(generator.levels))
    coarse = vqvae.vq.idx_to_z_q_upto(indices, 1)
    assert torch.allclose(full, same)
    assert coarse.shape == full.shape
    assert not torch.equal(coarse, full)
    with pytest.raises(ValueError):
        vqvae.vq.idx_to_z_q_upto(indices, 0)


def test_session_default_table_is_all_zero_and_head_uses_index_zero(tiny_models, monkeypatch):
    session = open_session(
        load_config("configs/gpt1_data.yaml"),
        device="cpu",
        temperature=0.0,
        level0_source="packed",
    )
    assert session.thinking is False
    assert session.level_temperatures == [0.0] * len(session.generator.levels)

    thinking = open_session(
        load_config("configs/gpt1_data.yaml"),
        device="cpu",
        temperature=0.0,
        level0_source="packed",
        thinking=True,
    )
    assert thinking.thinking is True
    assert thinking.level_temperatures[0] == 0.2
    assert thinking.level_temperatures[-1] == 0.75
    assert len(thinking.level_temperatures) == len(thinking.generator.levels)

    with pytest.raises(ChatError, match="non-zero"):
        open_session(
            load_config("configs/gpt1_data.yaml"),
            device="cpu",
            temperature=0.4,
            level0_source="packed",
            thinking=True,
        )

    captured = {}

    def fake_sample(logits, temperature, top_k, top_p):
        captured["temperature"] = float(temperature)
        return torch.zeros(logits.shape[0], dtype=torch.long)

    monkeypatch.setattr("ncm_iwsp_gpt1.chat.sample_logits", fake_sample)

    class Head(torch.nn.Module):
        def forward(self, embeddings, lengths):
            return torch.zeros(embeddings.shape[0], 64)

    thinking.prefix_head = Head()
    thinking._level0_from_head([1, 2, 3])
    assert captured["temperature"] == 0.2
    thinking.unigram_probs = torch.full((64,), 1.0 / 64)
    thinking._level0_from_unigram()
    assert captured["temperature"] == 0.2

    seen = {}

    def fake_generate(level0, prefix, temperature=0.0, top_k=0, top_p=1.0, level_temperatures=None, sketches=None):
        seen["temperature"] = float(temperature)
        seen["table"] = list(level_temperatures)
        return torch.zeros(1, sum(thinking.generator.levels), dtype=torch.long)

    thinking.generator.generate = fake_generate
    thinking.vqvae.decode_logits = lambda codes: torch.zeros(1, thinking.context_length, 4)
    thinking._decode_ids(torch.zeros(1, 1, dtype=torch.long), torch.zeros(1, 1, dtype=torch.long))
    assert seen["temperature"] == 0.0
    assert seen["table"][0] == 0.2
    assert seen["table"][1:] == thinking.level_temperatures[1:]
    assert "thinking=on" not in __import__(
        "ncm_iwsp_gpt1.chat", fromlist=["startup_message"]
    ).startup_message(session)
    message = __import__("ncm_iwsp_gpt1.chat", fromlist=["startup_message"]).startup_message(thinking)
    assert "thinking=on" in message
    assert "coarsest" in message
