"""Infini-attention math, the default-off official path, and a tiny pretrain step."""

from pathlib import Path

import pytest
import torch
import torch.nn.functional as F

from ncm_iwsp_gpt1.infini_attention import (
    InfiniMultiHead,
    causal_local_attention,
    mix_attention,
    retrieve_memory,
    run_infini_tokens,
    update_memory,
    zeros_state,
)
from ncm_iwsp_gpt1.infini_llama import (
    OFFICIAL_TINYLLAMA_SHA256,
    configure_planner_infini,
    reset_infini_state,
)
from ncm_iwsp_gpt1.infini_pretrain import (
    file_matches_forbidden_sha,
    refuse_banned_corpus,
    run_infini_pretrain,
)


def test_memory_retrieval_matches_equation_7():
    query = torch.randn(2, 3, 5, 4)
    memory = torch.randn(2, 3, 4, 6)
    norm = torch.rand(2, 3, 4) + 0.2
    sigma = F.elu(query) + 1
    reference = torch.matmul(sigma, memory) / torch.matmul(sigma, norm.unsqueeze(-1))
    assert torch.allclose(retrieve_memory(query, memory, norm), reference, atol=1e-5)


def test_linear_update_matches_equation_8_and_doubles_a_repeated_binding():
    key = torch.randn(1, 1, 1, 4)
    value = torch.randn(1, 1, 1, 3)
    memory = torch.zeros(1, 1, 4, 3)
    norm = torch.zeros(1, 1, 4)
    sigma = F.elu(key) + 1
    once, norm_once = update_memory(memory, norm, key, value, rule="linear")
    reference = memory + torch.matmul(sigma.transpose(-1, -2), value)
    norm_reference = norm + sigma.sum(dim=-2)
    assert torch.allclose(once, reference, atol=1e-5)
    assert torch.allclose(norm_once, norm_reference, atol=1e-5)
    twice, _ = update_memory(once, norm_once, key, value, rule="linear")
    assert torch.allclose(twice, once * 2, atol=1e-4)


def test_linear_delta_leaves_an_existing_single_token_binding():
    key = torch.randn(1, 2, 1, 5)
    value = torch.randn(1, 2, 1, 3)
    memory = torch.zeros(1, 2, 5, 3)
    norm = torch.zeros(1, 2, 5)
    once, norm_once = update_memory(memory, norm, key, value, rule="linear+delta")
    again, norm_again = update_memory(once, norm_once, key, value, rule="linear+delta")
    assert torch.allclose(again, once, atol=1e-4)
    sigma = F.elu(key) + 1
    assert torch.allclose(norm_again, norm_once + sigma.sum(dim=-2), atol=1e-5)
    linear_twice, _ = update_memory(once, norm_once, key, value, rule="linear")
    assert not torch.allclose(linear_twice, once, atol=1e-3)


def test_gate_endpoints_and_midpoint():
    memory_out = torch.randn(1, 4, 3, 2)
    local_out = torch.randn(1, 4, 3, 2)
    closed = mix_attention(memory_out, local_out, torch.full((4,), -80.0))
    opened = mix_attention(memory_out, local_out, torch.full((4,), 80.0))
    mixed = mix_attention(memory_out, local_out, torch.zeros(4))
    assert torch.allclose(closed, local_out, atol=1e-5)
    assert torch.allclose(opened, memory_out, atol=1e-5)
    assert torch.allclose(mixed, 0.5 * (memory_out + local_out), atol=1e-5)


def test_local_attention_is_causal_and_honors_paper_scale():
    torch.manual_seed(0)
    query = torch.randn(1, 1, 4, 8)
    key = torch.randn(1, 1, 4, 8)
    value = torch.randn(1, 1, 4, 8)
    d_model = 32
    scale = d_model**-0.5
    output = causal_local_attention(query, key, value, scale)
    scores = torch.matmul(query, key.transpose(-1, -2)) * scale
    causal = torch.triu(torch.ones(4, 4, dtype=torch.bool), diagonal=1)
    scores = scores.masked_fill(causal, torch.finfo(torch.float32).min)
    reference = torch.matmul(torch.softmax(scores, dim=-1), value)
    assert torch.allclose(output, reference, atol=1e-5)
    changed = value.clone()
    changed[:, :, 3, :] += 4
    later = causal_local_attention(query, key, changed, scale)
    assert torch.allclose(output[:, :, :3], later[:, :, :3], atol=1e-5)
    assert not torch.allclose(output[:, :, 3], later[:, :, 3], atol=1e-4)


def test_position_embedding_does_not_enter_compressive_memory():
    torch.manual_seed(1)
    query = torch.randn(1, 2, 3, 4)
    key = torch.randn(1, 2, 3, 4)
    value = torch.randn(1, 2, 3, 4)
    beta = torch.zeros(2)
    state = zeros_state(1, 2, 4, 4, query.device, query.dtype)

    def shift(q_i, k_local):
        return q_i + 0.4, k_local - 0.7

    _, plain = run_infini_tokens(query, key, value, state, beta, 0.5, segment_len=8, rope_fn=None)
    _, rotated = run_infini_tokens(query, key, value, state, beta, 0.5, segment_len=8, rope_fn=shift)
    assert torch.allclose(plain.memory, rotated.memory, atol=1e-6)
    assert torch.allclose(plain.norm, rotated.norm, atol=1e-6)
    context_plain, _ = run_infini_tokens(query, key, value, state, beta, 0.5, segment_len=8, rope_fn=None)
    context_rotated, _ = run_infini_tokens(query, key, value, state, beta, 0.5, segment_len=8, rope_fn=shift)
    assert not torch.allclose(context_plain, context_rotated, atol=1e-3)


def test_current_segment_is_written_after_it_is_read():
    torch.manual_seed(2)
    query = torch.randn(1, 1, 3, 4)
    key = torch.randn(1, 1, 3, 4)
    value = torch.randn(1, 1, 3, 4)
    state = zeros_state(1, 1, 4, 4, query.device, query.dtype)
    opened = torch.full((1,), 80.0)
    context, updated = run_infini_tokens(query, key, value, state, opened, 0.5, segment_len=3)
    assert torch.allclose(context, torch.zeros_like(context), atol=1e-5)
    assert float(updated.memory.abs().sum()) > 0
    assert updated.local_tokens() == 0
    follow, _ = run_infini_tokens(query, key, value, updated, opened, 0.5, segment_len=3)
    assert float(follow.abs().sum()) > 0


def test_compressive_memory_footprint_stays_bounded_as_segments_grow():
    torch.manual_seed(3)
    segment = 4
    layer = InfiniMultiHead(d_model=16, n_heads=4, segment_len=segment, update_rule="linear", use_rope=True)
    hidden = torch.randn(2, segment * 3, 16)
    _, state = layer(hidden)
    one = zeros_state(2, 4, 4, 4, hidden.device, hidden.dtype).compressive_numel()
    assert state.compressive_numel() == one
    assert state.local_tokens() <= segment
    longer = torch.randn(2, segment * 11, 16)
    _, grown = layer(longer)
    assert grown.compressive_numel() == one
    assert grown.memory.shape == state.memory.shape
    assert grown.norm.shape == state.norm.shape
    assert grown.local_tokens() <= segment


def test_later_segment_sends_gradient_through_memory_to_earlier_values():
    torch.manual_seed(4)
    query_1 = torch.randn(1, 1, 2, 4, requires_grad=True)
    key_1 = torch.randn(1, 1, 2, 4, requires_grad=True)
    value_1 = torch.randn(1, 1, 2, 4, requires_grad=True)
    query_2 = torch.randn(1, 1, 2, 4, requires_grad=True)
    key_2 = torch.randn(1, 1, 2, 4, requires_grad=True)
    value_2 = torch.randn(1, 1, 2, 4, requires_grad=True)
    beta = torch.zeros(1, requires_grad=True)
    state = zeros_state(1, 1, 4, 4, query_1.device, query_1.dtype)
    _, carried = run_infini_tokens(query_1, key_1, value_1, state, beta, 0.5, segment_len=2)
    context, _ = run_infini_tokens(query_2, key_2, value_2, carried, beta, 0.5, segment_len=2)
    context.sum().backward()
    assert value_1.grad is not None
    assert float(value_1.grad.abs().sum()) > 0
    assert beta.grad is not None


def test_closed_gate_matches_local_attention_inside_one_segment():
    torch.manual_seed(5)
    query = torch.randn(1, 2, 5, 4)
    key = torch.randn(1, 2, 5, 4)
    value = torch.randn(1, 2, 5, 4)
    memory = torch.randn(1, 2, 4, 4)
    norm = torch.rand(1, 2, 4) + 0.3
    state = zeros_state(1, 2, 4, 4, query.device, query.dtype)
    state.memory = memory
    state.norm = norm
    closed = torch.full((2,), -80.0)
    context, _ = run_infini_tokens(query, key, value, state, closed, 0.25, segment_len=8)
    local = causal_local_attention(query, key, value, 0.25)
    assert torch.allclose(context, local, atol=1e-5)


def test_official_path_keeps_infini_off_and_does_not_change_the_shell():
    import ncm_iwsp_gpt1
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
    args = build_parser().parse_args(required)
    assert args.infini_attention is False
    assert args.infini_checkpoint is None
    assert args.temperature == 0.0
    assert args.tools is False
    assert args.thinking is False
    enabled = build_parser().parse_args(required + ["--infini-attention", "--infini-update", "linear+delta"])
    assert enabled.infini_attention is True
    assert enabled.infini_update == "linear+delta"
    cli_args = build_cli().parse_args(["official-chat", *required])
    assert cli_args.infini_attention is False
    official = Path("scripts/official_chat.sh").read_text(encoding="utf-8")
    assert "--infini-attention" not in official
    assert "--temperature 0" in official
    assert ncm_iwsp_gpt1.MODEL_NAME == "Model N 0.1"
    assert OFFICIAL_TINYLLAMA_SHA256 == "6e6001da2106d4757498752a021df6c2bdc332c650aae4bae6b0c004dcf14933"


def test_flag_off_does_not_change_a_llama_forward():
    transformers = pytest.importorskip("transformers")
    from transformers import LlamaConfig, LlamaForCausalLM

    config = LlamaConfig(
        hidden_size=32,
        intermediate_size=64,
        num_attention_heads=4,
        num_key_value_heads=2,
        num_hidden_layers=2,
        vocab_size=128,
        max_position_embeddings=64,
        bos_token_id=1,
        eos_token_id=2,
    )
    torch.manual_seed(6)
    model = LlamaForCausalLM(config)
    model.eval()
    untouched = LlamaForCausalLM(config)
    untouched.load_state_dict(model.state_dict())
    untouched.eval()
    configure_planner_infini(model, enabled=False)
    ids = torch.randint(0, 128, (1, 6))
    with torch.no_grad():
        before = untouched(ids).logits
        after = model(ids).logits
    assert torch.allclose(before, after, atol=1e-6)
    assert not any(name.endswith("infini_beta") for name, _ in model.named_parameters())
    del transformers


def test_closed_gate_matches_llama_inside_one_segment():
    pytest.importorskip("transformers")
    from transformers import LlamaConfig, LlamaForCausalLM

    config = LlamaConfig(
        hidden_size=32,
        intermediate_size=64,
        num_attention_heads=4,
        num_key_value_heads=2,
        num_hidden_layers=2,
        vocab_size=128,
        max_position_embeddings=64,
        bos_token_id=1,
        eos_token_id=2,
    )
    torch.manual_seed(7)
    baseline = LlamaForCausalLM(config).eval()
    adapted = LlamaForCausalLM(config).eval()
    adapted.load_state_dict(baseline.state_dict())
    configure_planner_infini(adapted, enabled=True, segment_len=32, gate_init=-80.0, checkpoint_segments=False)
    ids = torch.randint(0, 128, (1, 7))
    with torch.no_grad():
        reference = baseline(ids).logits
        got = adapted(ids).logits
    assert torch.allclose(reference, got, atol=1e-4, rtol=1e-4)


def test_streaming_segments_match_a_single_forward_and_stay_bounded():
    pytest.importorskip("transformers")
    from transformers import LlamaConfig, LlamaForCausalLM

    config = LlamaConfig(
        hidden_size=32,
        intermediate_size=64,
        num_attention_heads=4,
        num_key_value_heads=2,
        num_hidden_layers=2,
        vocab_size=128,
        max_position_embeddings=64,
        bos_token_id=1,
        eos_token_id=2,
    )
    torch.manual_seed(8)
    model = LlamaForCausalLM(config).eval()
    configure_planner_infini(model, enabled=True, segment_len=4, gate_init=0.0, checkpoint_segments=False)
    ids = torch.randint(0, 128, (1, 12))
    with torch.no_grad():
        whole = model(ids).logits
        reset_infini_state(model)
        first = model(ids[:, :8], use_cache=True)
        second = model(ids[:, 8:], past_key_values=first.past_key_values, use_cache=True)
    streamed = torch.cat((first.logits, second.logits), dim=1)
    assert torch.allclose(whole, streamed, atol=1e-4, rtol=1e-4)
    sizes = []
    for module in model.modules():
        state = getattr(module, "_infini_state", None)
        if state is None:
            continue
        sizes.append(state.compressive_numel())
        assert state.local_tokens() <= 4
    assert sizes
    assert len(set(sizes)) == 1


def test_token_windows_span_short_rows():
    from ncm_iwsp_gpt1.infini_pretrain import iter_packed_token_rows

    windows = list(iter_packed_token_rows([[1, 2], [3, 4, 5]], seq_len=4, eos_id=9))
    assert windows == [[1, 2, 9, 3]]


def test_banned_corpora_and_official_hash_guard(tmp_path):
    from ncm_iwsp_gpt1.infini_pretrain import InfiniPretrainError, assert_output_is_safe

    for name in ("qa.md", "notes/thinking-qa.md", "lucadiliello/bookcorpusopen", "openwebtext"):
        with pytest.raises(InfiniPretrainError):
            refuse_banned_corpus(name)
    refuse_banned_corpus("emozilla/pg19")
    from ncm_iwsp_gpt1.infini_pretrain import describe_infini_run

    plan = describe_infini_run({})
    assert plan["max_steps"] == 200
    assert plan["batch_size"] == 1
    assert plan["seq_len"] == 2048
    assert plan["segment_len"] == 512
    assert plan["segments_per_sequence"] >= 2
    assert "9 hour" in plan["session_note"]
    assert plan["paper_llm_budget_not_this_session"]["steps"] == 30000
    payload = tmp_path / "weights.bin"
    payload.write_bytes(b"not-the-official-file")
    digest = __import__("hashlib").sha256(payload.read_bytes()).hexdigest()
    assert file_matches_forbidden_sha(payload, digest) is True
    assert file_matches_forbidden_sha(payload, OFFICIAL_TINYLLAMA_SHA256) is False
    source = tmp_path / "source"
    source.mkdir()
    with pytest.raises(InfiniPretrainError):
        assert_output_is_safe(source, source)


def test_tiny_pretrain_step_writes_a_new_directory_and_resumes(tmp_path):
    pytest.importorskip("transformers")
    from transformers import LlamaConfig, LlamaForCausalLM

    config = LlamaConfig(
        hidden_size=32,
        intermediate_size=64,
        num_attention_heads=4,
        num_key_value_heads=2,
        num_hidden_layers=2,
        vocab_size=64,
        max_position_embeddings=64,
        bos_token_id=1,
        eos_token_id=2,
    )
    source = tmp_path / "tinyllama-source"
    out = tmp_path / "model-n-0.2-infini"
    torch.manual_seed(9)
    LlamaForCausalLM(config).save_pretrained(source)
    source_files = {path.name: path.read_bytes() for path in source.iterdir() if path.is_file()}
    rows = [list(range(16)) for _ in range(4)]
    report = run_infini_pretrain(
        source,
        out,
        confirm=True,
        token_rows=rows,
        segment_len=8,
        seq_len=16,
        batch_size=1,
        grad_accum=1,
        max_steps=1,
        lr=1e-3,
        warmup_steps=0,
        max_hours=None,
        update_rule="linear+delta",
        device="cpu",
        resume="none",
        save_every=1,
        dataset_id="emozilla/pg19",
    )
    assert report["steps_completed"] == 1
    assert report["model_release"] == "Model N 0.2"
    assert (out / "latest.pt").is_file()
    assert (out / "report.json").is_file()
    assert (out / "train_log.jsonl").is_file()
    assert "Do not copy these files over" in (out / "report.json").read_text(encoding="utf-8")
    for name, blob in source_files.items():
        assert (source / name).read_bytes() == blob
    resumed = run_infini_pretrain(
        source,
        out,
        confirm=True,
        token_rows=rows,
        segment_len=8,
        seq_len=16,
        batch_size=1,
        grad_accum=1,
        max_steps=2,
        lr=1e-3,
        warmup_steps=0,
        max_hours=None,
        update_rule="linear+delta",
        device="cpu",
        resume="auto",
        save_every=1,
        dataset_id="emozilla/pg19",
    )
    assert resumed["steps_completed"] == 2
    assert resumed["steps_this_session"] == 1
