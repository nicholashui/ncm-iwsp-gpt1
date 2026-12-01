"""CPU tests for Model N 0.2 planner-LoRA GRPO.

The planner is a tiny tokenwise net. No weights are downloaded and no GPU
step is run. Official chat stays the Model N 0.1 path.
"""

import json
from pathlib import Path

import pytest
import torch
import torch.nn as nn

from ncm_iwsp_gpt1.model_n_0_2.grpo import (
    group_advantages,
    grpo_token_loss,
    rejection_nll,
    sequence_logprobs,
)
from ncm_iwsp_gpt1.model_n_0_2.lora import (
    assert_lora_only,
    freeze_module,
    install_lora,
    trainable_lora_parameters,
)
from ncm_iwsp_gpt1.model_n_0_2.prompts import (
    PlannerGrpoError,
    load_reward_prompts,
    refuse_reward_source,
)
from ncm_iwsp_gpt1.model_n_0_2.rewards import score_visible_reply
from ncm_iwsp_gpt1.model_n_0_2.rollout import (
    LOGPROB_HOOK,
    alignment_decision,
    pre_splice_decoded_ids,
    rollout_group,
    rollout_one,
)
from ncm_iwsp_gpt1.model_n_0_2.train import (
    apply_update,
    assert_output_is_safe,
    describe_planner_grpo,
    run_planner_grpo,
    sha256_file,
)


class _Out:
    def __init__(self, logits):
        self.logits = logits
        self.past_key_values = None


class TokenwiseLM(nn.Module):
    """Logits at each position depend only on that position's token."""

    def __init__(self, vocab: int):
        super().__init__()
        self.embed = nn.Embedding(vocab, vocab)
        self.head = nn.Linear(vocab, vocab, bias=False)

    def forward(self, input_ids, past_key_values=None, use_cache=False):
        return _Out(self.head(self.embed(input_ids)))


class CharTok:
    def __init__(self):
        self.pad_token_id = 0
        self.eos_token_id = 1
        self.unk_token_id = 2
        chars = [chr(code) for code in range(32, 127)] + ["\n"]
        self.stoi = {char: index + 3 for index, char in enumerate(chars)}
        self.itos = {index: char for char, index in self.stoi.items()}
        self.vocab_size = 3 + len(chars)

    def encode(self, text):
        return [self.stoi.get(char, self.unk_token_id) for char in str(text)]

    def decode(self, ids, skip_special_tokens=True):
        skip = {self.pad_token_id, self.eos_token_id} if skip_special_tokens else set()
        parts = []
        for item in ids:
            tid = int(item)
            if tid in skip:
                continue
            parts.append(self.itos.get(tid, ""))
        return "".join(parts)


class ShiftedTok:
    """Same strings as CharTok, different ids, so the splice and the planner disagree."""

    def __init__(self, base: CharTok, shift: int):
        self.base = base
        self.shift = int(shift)
        self.pad_token_id = base.pad_token_id + self.shift
        self.eos_token_id = base.eos_token_id + self.shift
        self.unk_token_id = base.unk_token_id + self.shift
        self.stoi = {char: index + self.shift for char, index in base.stoi.items()}

    def encode(self, text):
        return [index + self.shift for index in self.base.encode(text)]

    def decode(self, ids, skip_special_tokens=True):
        return self.base.decode([int(item) - self.shift for item in ids], skip_special_tokens=skip_special_tokens)

    def __call__(self, text, add_special_tokens=False, return_tensors=None):
        return self.encode(text)


def install_chain(model, tok, start_char: str, text: str) -> None:
    ids = [tok.stoi[start_char]] + list(tok.encode(text))
    vocab = model.embed.weight.shape[0]
    with torch.no_grad():
        model.embed.weight.zero_()
        eye = min(vocab, model.embed.weight.shape[1])
        model.embed.weight[:eye, :eye] = torch.eye(eye)
        model.head.weight.zero_()
        for src, dst in zip(ids, ids[1:]):
            model.head.weight[dst, src] = 8.0


def _rollout(model, pretok, planner_tok, user, canvas, **kwargs):
    seen = []

    def reward(visible, prompt):
        seen.append(visible)
        return score_visible_reply(visible, prompt)

    row = rollout_one(
        planner=model,
        reference_planner=model,
        planner_tokenizer=planner_tok,
        pretok=pretok,
        user_text=user,
        prompt_record={"id": "fixture", "user": user, "reward_keyword": kwargs.pop("reward_keyword", "storm")},
        decoded_ids=canvas,
        reward_fn=reward,
        temperature=kwargs.pop("temperature", 0.0),
        plan_horizon=kwargs.pop("plan_horizon", 16),
        seq_len=int(canvas.shape[-1]),
        **kwargs,
    )
    return row, seen


def test_group_advantages_are_centered_and_tied_groups_are_zero():
    advantages = group_advantages([1.0, 3.0, 2.0])
    assert torch.allclose(advantages.mean(), torch.zeros(()), atol=1e-6)
    assert advantages[1] > advantages[2] > advantages[0]
    assert torch.equal(group_advantages([2.0, 2.0, 2.0]), torch.zeros(3))
    assert torch.equal(group_advantages([5.0]), torch.zeros(1))


def test_grpo_loss_clips_the_optimistic_ratio_and_adds_kl():
    new = torch.tensor([1.0, 0.5])
    old = torch.tensor([0.0, 0.0])
    ref = torch.zeros(2)
    loss = grpo_token_loss(new, old, ref, advantage=1.0, clip_eps=0.2, beta=0.0)
    ratio = torch.exp(new - old)
    clipped = torch.clamp(ratio, 0.8, 1.2)
    expected = (-torch.minimum(ratio, clipped)).mean()
    assert torch.allclose(loss, expected)
    assert float(loss) == pytest.approx(-1.2)

    new = torch.zeros(2)
    ref = torch.full((2,), -0.5)
    kl_loss = grpo_token_loss(new, new, ref, advantage=0.0, clip_eps=0.2, beta=1.0)
    delta = ref - new
    assert torch.allclose(kl_loss, (torch.exp(delta) - delta - 1.0).mean())


def test_rejection_nll_is_the_mean_token_logprob():
    logprobs = torch.tensor([-0.2, -0.4, -1.0])
    mask = torch.tensor([1.0, 1.0, 0.0])
    assert float(rejection_nll(logprobs, mask)) == pytest.approx(0.3)


def test_lora_matches_the_base_forward_until_b_moves():
    torch.manual_seed(0)
    model = TokenwiseLM(16)
    inputs = torch.randint(0, 16, (2, 5))
    before = model(inputs).logits.detach()
    install_lora(model, ("head",), rank=2, alpha=4)
    assert torch.allclose(model(inputs).logits, before)
    assert model.head.base.weight.requires_grad is False
    assert float(model.head.lora_B.detach().abs().sum()) == 0.0
    generator = nn.Linear(3, 3)
    freeze_module(generator)
    with pytest.raises(PlannerGrpoError):
        assert_lora_only(trainable_lora_parameters(model) + list(generator.parameters()), generator)


def test_alignment_masks_a_policy_rewrite_and_an_unaligned_roundtrip():
    kept = alignment_decision("big storm.", "big storm.", roundtrip_ok=True)
    assert kept["status"] == "aligned" and kept["loss_mask"] is True
    rewritten = alignment_decision("zzzz.", "big storm.", roundtrip_ok=True)
    assert rewritten["status"] == "policy_substituted" and rewritten["loss_mask"] is False
    forced = alignment_decision("zzzz.", "big storm.", roundtrip_ok=True, train_on_policy_substitutions=True)
    assert forced["loss_mask"] is True
    broken = alignment_decision("big storm.", "big storm.", roundtrip_ok=False)
    assert broken["status"] == "unaligned" and broken["loss_mask"] is False


def test_spliced_visible_logprobs_match_the_sampled_rewrite():
    pretok = CharTok()
    model = TokenwiseLM(pretok.vocab_size)
    install_chain(model, pretok, ":", "big storm.")
    canvas = torch.full((96,), pretok.stoi["Z"])
    row, seen = _rollout(model, pretok, pretok, "Tell me about rain", canvas)
    assert row["visible_reply"] == "big storm."
    assert seen == ["big storm."]
    assert "Z" not in row["visible_reply"]
    assert "User:" not in row["visible_reply"]
    assert row["logprob_status"] == "aligned"
    assert row["logprob_hook"] == LOGPROB_HOOK
    assert row["loss_mask"] is True
    assert row["planner_forwards_during_plan"] > 0
    assert pretok.decode(row["loss_token_ids"]) == "big storm."
    sampled = torch.tensor(row["sampled_logprobs"])
    assert sampled.shape == row["old_logprobs"].shape
    assert torch.allclose(sampled, row["old_logprobs"], atol=1e-4)
    fresh = sequence_logprobs(
        model, row["prompt_token_ids"], row["loss_token_ids"], row["banned_ids"], with_grad=False,
    )
    assert torch.allclose(fresh, row["old_logprobs"], atol=1e-5)
    assert row["reward"] == pytest.approx(1.25)


def test_policy_substitution_scores_the_visible_reply_and_masks_the_loss():
    pretok = CharTok()
    model = TokenwiseLM(pretok.vocab_size)
    canvas = torch.full((512,), pretok.pad_token_id)
    row, seen = _rollout(
        model,
        pretok,
        pretok,
        "How are you?",
        canvas,
        reward_keyword="well",
        plan_horizon=96,
    )
    assert row["visible_reply"] == "I'm doing well, thanks for asking."
    assert seen == [row["visible_reply"]]
    assert row["planner_forwards_during_plan"] == 0
    assert row["logprob_status"] == "policy_substituted"
    assert row["loss_mask"] is False
    assert row["sampled_token_ids"] == []
    assert pretok.decode(row["loss_token_ids"]) == row["visible_reply"]
    fresh = sequence_logprobs(
        model, row["prompt_token_ids"], row["loss_token_ids"], row["banned_ids"], with_grad=False,
    )
    assert torch.allclose(fresh, row["old_logprobs"], atol=1e-5)
    assert row["logprob_hook"] == LOGPROB_HOOK


def test_loss_ids_are_the_planner_encoding_of_the_visible_reply():
    pretok = CharTok()
    planner_tok = ShiftedTok(pretok, shift=100)
    model = TokenwiseLM(256)
    install_chain(model, planner_tok, ":", "big storm.")
    canvas = torch.full((96,), pretok.pad_token_id)
    row, _seen = _rollout(model, pretok, planner_tok, "Tell me about rain", canvas)
    assert row["logprob_status"] == "aligned"
    assert row["visible_reply"] == "big storm."
    body = [
        token
        for token in row["official_body_ids"]
        if token not in (pretok.pad_token_id, pretok.eos_token_id)
    ]
    assert body == pretok.encode("big storm.")
    assert row["loss_token_ids"] == planner_tok.encode("big storm.")
    assert body != row["loss_token_ids"]
    assert planner_tok.decode(row["loss_token_ids"]) == row["visible_reply"]
    assert pretok.decode(body) == row["visible_reply"]


def test_pre_splice_window_is_the_generator_canvas_and_the_splice_replaces_it():
    pretok = CharTok()

    class Session:
        def __init__(self, tok):
            self.splice_attached = False
            self.pretok = tok
            self.context_length = 96
            self.prefix_len = 32
            self.history_placement = "both"
            self.history = []
            self.user_marker = "User"
            self.assistant_marker = "Assistant"
            self.system_marker = "System"
            self.device = "cpu"

        def _level0_from_head(self, head_ids):
            assert head_ids
            return torch.zeros(1, 1, dtype=torch.long)

        def _decode_ids(self, level0, prefix):
            assert int(prefix.shape[-1]) == 32
            return torch.full((self.context_length,), self.pretok.stoi["Z"])

    session = Session(pretok)
    canvas = pre_splice_decoded_ids(session, "Tell me about rain")
    assert int(canvas[0]) == pretok.stoi["Z"]
    model = TokenwiseLM(pretok.vocab_size)
    install_chain(model, pretok, ":", "big storm.")
    row, _seen = _rollout(model, pretok, pretok, "Tell me about rain", canvas)
    assert row["visible_reply"] == "big storm."
    assert "Z" not in row["visible_reply"]
    session.splice_attached = True
    with pytest.raises(PlannerGrpoError):
        pre_splice_decoded_ids(session, "Tell me about rain")


def test_reward_prompts_are_synthetic_and_refuse_eval_files():
    prompts = load_reward_prompts()
    assert [item["id"] for item in prompts] == [
        "synthetic-rain",
        "synthetic-cloud",
        "synthetic-wellbeing",
        "synthetic-greeting",
    ]
    assert all(item["split"] == "reward-train-synthetic" for item in prompts)
    with pytest.raises(PlannerGrpoError):
        refuse_reward_source("qa.md")
    with pytest.raises(PlannerGrpoError):
        load_reward_prompts("notes/thinking-qa.md")
    with pytest.raises(PlannerGrpoError):
        load_reward_prompts("tests/fixtures/tools/tool-use-qa.md")
    with pytest.raises(PlannerGrpoError):
        load_reward_prompts("lucadiliello/bookcorpusopen")


def test_grpo_update_moves_lora_and_leaves_the_generator_frozen():
    torch.manual_seed(0)
    model = TokenwiseLM(32)
    reference = TokenwiseLM(32)
    reference.load_state_dict(model.state_dict())
    freeze_module(reference)
    freeze_module(model)
    install_lora(model, ("head",), rank=2, alpha=4)
    generator = nn.Linear(4, 4)
    freeze_module(generator)
    before_generator = generator.weight.detach().clone()
    before_base = model.head.base.weight.detach().clone()
    before_b = model.head.lora_B.detach().clone()
    before_reference = reference.head.weight.detach().clone()
    prompt = [3, 4, 5]
    banned = [0]
    rows = []
    for tokens, reward in (([6, 7, 8], 1.0), ([9, 10, 11], 0.0)):
        old = sequence_logprobs(model, prompt, tokens, banned, with_grad=False)
        ref = sequence_logprobs(reference, prompt, tokens, banned, with_grad=False)
        rows.append(
            {
                "prompt_token_ids": prompt,
                "loss_token_ids": tokens,
                "old_logprobs": old,
                "ref_logprobs": ref,
                "banned_ids": banned,
                "reward": reward,
                "loss_mask": True,
            }
        )
    advantages = group_advantages([row["reward"] for row in rows])
    for row, advantage in zip(rows, advantages):
        row["advantage"] = float(advantage)
    result = apply_update(model, rows, generator=generator, kind="grpo", lr=0.2, beta=0.0)
    assert result["kind"] == "grpo"
    assert not torch.equal(model.head.lora_B, before_b)
    assert torch.equal(model.head.base.weight, before_base)
    assert torch.equal(generator.weight, before_generator)
    assert generator.weight.requires_grad is False
    assert torch.equal(reference.head.weight, before_reference)

    high = sequence_logprobs(model, prompt, [6, 7, 8], banned, with_grad=False)
    expected = float(rejection_nll(high))
    both = [
        dict(rows[0], reward=1.0),
        dict(rows[1], reward=0.1),
    ]
    rejection = apply_update(
        model, both, generator=generator, kind="rejection", lr=0.0, rejection_threshold=0.5,
    )
    assert rejection["loss"] == pytest.approx(expected, abs=1e-4)


def test_tiny_run_updates_lora_and_writes_only_an_adapter(tmp_path):
    pretok = CharTok()
    model = TokenwiseLM(pretok.vocab_size)
    install_chain(model, pretok, ":", "big storm.")
    before_head = model.head.weight.detach().clone()
    before_embed = model.embed.weight.detach().clone()
    generator = nn.Linear(4, 4)
    before_generator = generator.weight.detach().clone()
    out = tmp_path / "model-n-0.2-planner-grpo"
    report = run_planner_grpo(
        out_dir=out,
        confirm=True,
        planner=model,
        planner_tokenizer=pretok,
        pretok=pretok,
        generator=generator,
        prompts=load_reward_prompts(),
        seq_len=96,
        group_size=2,
        max_steps=2,
        temperature=0.0,
        lr=0.2,
        lora_rank=2,
        lora_alpha=4.0,
        lora_targets=("head",),
        rejection_warmup_steps=1,
        rejection_threshold=0.5,
        plan_horizon=16,
        seed=0,
    )
    assert [item["kind"] for item in report["updates"]] == ["rejection", "grpo"]
    assert report["trains_generator"] is False
    assert report["generator_changed"] is False
    assert report["generator_window"] == "blank"
    assert report["logprob_hook"] == LOGPROB_HOOK
    assert torch.equal(generator.weight, before_generator)
    assert generator.weight.requires_grad is False
    assert torch.equal(model.head.base.weight, before_head)
    assert torch.equal(model.embed.weight, before_embed)
    assert not torch.equal(model.head.lora_B, torch.zeros_like(model.head.lora_B))
    assert (out / "report.json").is_file()
    saved = torch.load(out / "adapter.pt", weights_only=True)
    assert saved["format"] == "ncm-iwsp-gpt1-model-n-0.2-planner-lora"
    assert "head.lora_A" in saved["lora"]
    assert "head.lora_B" in saved["lora"]
    blob = (out / "adapter.pt").read_bytes()
    assert b"generator" not in blob


def test_output_dir_refuses_the_source_planner_and_the_official_file(tmp_path):
    source = tmp_path / "planner"
    source.mkdir()
    with pytest.raises(PlannerGrpoError):
        assert_output_is_safe(source, source / "model-n-0.2-planner-grpo")
    official = tmp_path / "out"
    official.mkdir()
    weight = official / "model.safetensors"
    weight.write_bytes(b"not-the-real-checkpoint")
    with pytest.raises(PlannerGrpoError):
        assert_output_is_safe(None, official, forbidden_sha=sha256_file(weight))
    with pytest.raises(PlannerGrpoError):
        describe_planner_grpo({"prompts_path": "qa.md", "out_dir": tmp_path / "fresh"})


def test_dry_plan_and_official_chat_do_not_enable_grpo(capsys):
    from ncm_iwsp_gpt1.chat_lmsplice import build_parser
    from ncm_iwsp_gpt1.cli import main
    import ncm_iwsp_gpt1

    code = main(["planner-grpo", "--out", "model-n-0.2-planner-grpo", "--dry-plan"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["method"] == "custom-grpo"
    assert payload["trains_generator"] is False
    assert payload["art_dependency"] is False
    assert payload["logprob_hook"] == LOGPROB_HOOK
    assert "synthetic-rain" in payload["prompt_ids"]
    assert "ssunroll" in payload["logprob_note"]
    with pytest.raises(SystemExit) as missing_confirm:
        main(["planner-grpo", "--out", "model-n-0.2-planner-grpo"])
    assert "confirm" in str(missing_confirm.value)
    with pytest.raises(SystemExit) as banned:
        main(["planner-grpo", "--out", "model-n-0.2-planner-grpo", "--dry-plan", "--prompts", "thinking-qa.md"])
    assert "thinking-qa.md" in str(banned.value)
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
    assert args.temperature == 0.0
    assert args.tools is False
    assert args.thinking is False
    assert not getattr(args, "planner_grpo", False)
    official = Path("scripts/official_chat.sh").read_text(encoding="utf-8")
    assert "planner-grpo" not in official
    assert "--grpo" not in official
    assert "--temperature 0" in official
    assert ncm_iwsp_gpt1.MODEL_NAME == "Model N 0.1"
    assert ncm_iwsp_gpt1.__version__ == "0.1.0"
    package = Path("ncm_iwsp_gpt1/model_n_0_2")
    for path in package.rglob("*.py"):
        text = path.read_text(encoding="utf-8").lower()
        assert "openpipe" not in text
        assert "import art" not in text
    requirements = Path("requirements.txt").read_text(encoding="utf-8").lower()
    assert "openpipe" not in requirements
    dry = describe_planner_grpo({"out_dir": "model-n-0.2-planner-grpo"})
    assert dry["dry_plan"] if "dry_plan" in dry else dry["trains_generator"] is False
    with pytest.raises(PlannerGrpoError):
        run_planner_grpo(out_dir="model-n-0.2-planner-grpo", confirm=False)
