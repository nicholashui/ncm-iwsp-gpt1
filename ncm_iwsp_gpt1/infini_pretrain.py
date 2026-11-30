"""Continual pre-training of a TinyLlama copy with Infini-attention.

This is Model N 0.2 only. It reads a TinyLlama 1.1B Chat checkpoint and
writes a new directory. It does not modify Model N 0.1 artifacts, the
frozen generator, the prefix head, or the official TinyLlama weight file.

The first-session budget is a Kaggle T4 run, not the paper's 30,000-step
batch-64 continual pre-training. The default corpus is PG19 via
``emozilla/pg19`` (Project Gutenberg books; the dataset card is Apache-2.0).
qa.md, thinking-qa.md, WebText, and BookCorpus are refused.
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

import torch

from ncm_iwsp_gpt1.infini_llama import (
    FORMAT_NAME,
    OFFICIAL_TINYLLAMA_SHA256,
    install_infini_attention,
    load_infini_weights,
)

BASE_MODEL_ID = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
DEFAULT_DATASET_ID = "emozilla/pg19"
OUTPUT_DIR_NAME = "model-n-0.2-infini"
WARNING = (
    "Model N 0.2 Infini-attention weights. Do not copy these files over "
    "Model N 0.1, the official chat planner, or TinyLlama model.safetensors "
    "(SHA256 %s). Do not publish them to Hugging Face from this script."
    % OFFICIAL_TINYLLAMA_SHA256
)

# One Kaggle GPU session is about 9-12 hours. These defaults target that
# clock on a 16GB T4: batch 1, short segments, gradient accumulation, and a
# hard time reserve so the run can checkpoint and resume.
SESSION_DEFAULTS = {
    "segment_len": 512,
    "seq_len": 2048,
    "batch_size": 1,
    "grad_accum": 4,
    "max_steps": 200,
    "lr": 1e-4,
    "min_lr_ratio": 0.1,
    "warmup_steps": 20,
    "weight_decay": 0.0,
    "max_hours": 9.0,
    "reserve_minutes": 20.0,
    "update_rule": "linear",
    "gate_init": -5.0,
    "optimizer": "adafactor",
    "dataset_id": DEFAULT_DATASET_ID,
    "base_model_id": BASE_MODEL_ID,
    "log_every": 1,
    "save_every": 25,
    "grad_clip": 1.0,
}

BANNED_CORPUS_MARKERS = (
    "qa.md",
    "thinking-qa.md",
    "bookcorpus",
    "webtext",
)


class InfiniPretrainError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def refuse_banned_corpus(name: str) -> None:
    text = "" if name is None else str(name).replace("\\", "/").lower()
    for marker in BANNED_CORPUS_MARKERS:
        if marker in text:
            raise InfiniPretrainError(
                "refusing corpus %r. Model N 0.2 continual pre-training uses PG19 "
                "or another public-domain long-text source, not %s."
                % (name, marker)
            )


def assert_output_is_safe(source: Path | None, out_dir: Path) -> None:
    """Keep Model N 0.2 writes off the source planner directory and the official file."""
    destination = Path(out_dir).resolve()
    if source is not None:
        origin = Path(source).resolve()
        if destination == origin or origin in destination.parents or destination in origin.parents:
            raise InfiniPretrainError(
                "refusing to write Model N 0.2 outputs into the source planner directory (%s). "
                "Official TinyLlama weights stay read-only." % origin
            )
    if not destination.exists():
        return
    for path in destination.rglob("*"):
        if not path.is_file():
            continue
        if path.name not in {"model.safetensors", "pytorch_model.bin"}:
            continue
        if sha256_file(path) == OFFICIAL_TINYLLAMA_SHA256:
            raise InfiniPretrainError(
                "refusing to overwrite official TinyLlama weights at %s" % path
            )


def file_matches_forbidden_sha(path: Path, forbidden_sha: str) -> bool:
    path = Path(path)
    if not path.is_file():
        return False
    return sha256_file(path) == str(forbidden_sha)


def describe_infini_run(options: dict | None = None) -> dict:
    plan = dict(SESSION_DEFAULTS)
    if options:
        plan.update({key: value for key, value in options.items() if value is not None})
    refuse_banned_corpus(str(plan.get("dataset_id") or ""))
    if plan.get("text_dir"):
        refuse_banned_corpus(str(plan["text_dir"]))
    seq_len = int(plan["seq_len"])
    segment_len = int(plan["segment_len"])
    if segment_len < 1 or seq_len < 1:
        raise InfiniPretrainError("seq_len and segment_len must be positive")
    if seq_len < segment_len * 2:
        raise InfiniPretrainError(
            "seq_len (%s) must cover at least two segments of %s so the compressive memory is trained"
            % (seq_len, segment_len)
        )
    steps = int(plan["max_steps"])
    accum = int(plan["grad_accum"])
    batch = int(plan["batch_size"])
    tokens_per_step = batch * accum * seq_len
    plan.update(
        {
            "format": FORMAT_NAME,
            "model_release": "Model N 0.2",
            "warning": WARNING,
            "official_tinyllama_sha256": OFFICIAL_TINYLLAMA_SHA256,
            "segments_per_sequence": seq_len // segment_len,
            "tokens_per_optimizer_step": tokens_per_step,
            "tokens_at_max_steps": tokens_per_step * steps,
            "paper_reference": "https://arxiv.org/abs/2404.07143",
            "paper_llm_budget_not_this_session": {
                "steps": 30000,
                "batch_size": 64,
                "note": (
                    "The 1B continual pre-training run in the paper is not a "
                    "single Kaggle T4 session. This plan is the first-session budget."
                ),
            },
            "session_note": (
                "Defaults assume one 16GB T4, batch 1, gradient accumulation, "
                "segment checkpointing, and fp16 (bf16 when the GPU supports it). "
                "A 9 hour cap stops the run early and leaves latest.pt for resume. "
                "Expect on the order of one to a few minutes per optimizer step; "
                "200 steps may finish in one session or spill into the next."
            ),
        }
    )
    return plan


def _lr_at(step: int, warmup: int, total: int, peak: float, floor_ratio: float) -> float:
    if step < warmup:
        return float(peak) * float(step + 1) / float(max(int(warmup), 1))
    span = max(int(total) - int(warmup), 1)
    progress = min(max((step - warmup) / float(span), 0.0), 1.0)
    cosine = 0.5 * (1.0 + math.cos(math.pi * progress))
    floor = float(peak) * float(floor_ratio)
    return floor + (float(peak) - floor) * cosine


def select_compute_dtype(device: torch.device) -> torch.dtype:
    if device.type == "cuda" and torch.cuda.is_bf16_supported():
        return torch.bfloat16
    if device.type == "cuda":
        return torch.float16
    return torch.float32


def iter_packed_token_rows(rows, seq_len: int, eos_id: int | None = None):
    """Pack token-id rows into exact ``seq_len`` windows. No corpus is opened here."""
    buffer: list[int] = []
    target = int(seq_len)
    for row in rows:
        buffer.extend(int(token) for token in row)
        if eos_id is not None:
            buffer.append(int(eos_id))
        while len(buffer) >= target:
            yield buffer[:target]
            del buffer[:target]


def iter_text_files(text_dir: Path):
    root = Path(text_dir)
    files = sorted(path for path in root.rglob("*.txt") if path.is_file())
    if not files:
        raise InfiniPretrainError("no .txt files under %s" % root)
    for path in files:
        yield path.read_text(encoding="utf-8", errors="ignore")


def iter_pg19_texts(dataset_id: str, split: str = "train", text_dir: str | None = None):
    refuse_banned_corpus(dataset_id)
    if text_dir:
        refuse_banned_corpus(text_dir)
        yield from iter_text_files(Path(text_dir))
        return
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise InfiniPretrainError(
            "pip install datasets  # required to stream %s" % dataset_id
        ) from exc
    dataset = load_dataset(dataset_id, split=split, streaming=True)
    for row in dataset:
        if not isinstance(row, dict):
            continue
        text = row.get("text") or row.get("content") or ""
        if text:
            yield str(text)


def iter_token_windows(tokenizer, texts, seq_len: int):
    """Pack tokenizer ids across documents. Short books share a window."""
    eos_id = getattr(tokenizer, "eos_token_id", None)
    buffer: list[int] = []
    target = int(seq_len)
    for text in texts:
        encoded = tokenizer(str(text), add_special_tokens=False, return_attention_mask=False)
        ids = encoded["input_ids"] if isinstance(encoded, dict) else list(encoded)
        if hasattr(ids, "tolist"):
            ids = ids.tolist()
        if ids and isinstance(ids[0], list):
            ids = ids[0]
        buffer.extend(int(token) for token in ids)
        if eos_id is not None:
            buffer.append(int(eos_id))
        while len(buffer) >= target:
            yield buffer[:target]
            del buffer[:target]


def _load_base(source: str):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    path = Path(source)
    kwargs = {"trust_remote_code": True}
    if path.is_dir():
        kwargs["local_files_only"] = True
        location = str(path)
    else:
        location = str(source)
    model = AutoModelForCausalLM.from_pretrained(location, **kwargs)
    tokenizer = AutoTokenizer.from_pretrained(location, **kwargs)
    return model, tokenizer


def _load_resume(path: Path, model):
    try:
        payload = torch.load(path, map_location="cpu", weights_only=False)
    except TypeError:
        payload = torch.load(path, map_location="cpu")
    if not isinstance(payload, dict) or "state_dict" not in payload:
        raise InfiniPretrainError("resume file is not a Model N 0.2 checkpoint: %s" % path)
    if payload.get("format") != FORMAT_NAME:
        raise InfiniPretrainError("resume file format is not %s" % FORMAT_NAME)
    load_infini_weights(model, path, strict=True)
    return payload


def _save_checkpoint(path: Path, model, optimizer, step: int, plan: dict, scaler) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.name in {"model.safetensors", "pytorch_model.bin"}:
        raise InfiniPretrainError("refusing to save Model N 0.2 over a base weight filename")
    payload = {
        "format": FORMAT_NAME,
        "model_release": "Model N 0.2",
        "warning": WARNING,
        "base_model_id": BASE_MODEL_ID,
        "step": int(step),
        "segment_len": int(plan["segment_len"]),
        "update_rule": plan["update_rule"],
        "gate_init": plan["gate_init"],
        "plan": {key: value for key, value in plan.items() if key != "warning"},
        "state_dict": {key: value.detach().cpu() for key, value in model.state_dict().items()},
        "optimizer": optimizer.state_dict(),
        "scaler": None if scaler is None else scaler.state_dict(),
    }
    temporary = path.with_suffix(path.suffix + ".tmp")
    torch.save(payload, temporary)
    temporary.replace(path)


def _write_report(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def run_infini_pretrain(
    source,
    out_dir,
    *,
    confirm: bool = False,
    dataset_id: str = DEFAULT_DATASET_ID,
    text_dir: str | None = None,
    split: str = "train",
    segment_len: int = SESSION_DEFAULTS["segment_len"],
    seq_len: int = SESSION_DEFAULTS["seq_len"],
    batch_size: int = SESSION_DEFAULTS["batch_size"],
    grad_accum: int = SESSION_DEFAULTS["grad_accum"],
    max_steps: int = SESSION_DEFAULTS["max_steps"],
    lr: float = SESSION_DEFAULTS["lr"],
    min_lr_ratio: float = SESSION_DEFAULTS["min_lr_ratio"],
    warmup_steps: int = SESSION_DEFAULTS["warmup_steps"],
    weight_decay: float = SESSION_DEFAULTS["weight_decay"],
    max_hours: float | None = SESSION_DEFAULTS["max_hours"],
    reserve_minutes: float = SESSION_DEFAULTS["reserve_minutes"],
    update_rule: str = SESSION_DEFAULTS["update_rule"],
    gate_init: float = SESSION_DEFAULTS["gate_init"],
    log_every: int = SESSION_DEFAULTS["log_every"],
    save_every: int = SESSION_DEFAULTS["save_every"],
    grad_clip: float = SESSION_DEFAULTS["grad_clip"],
    device: str = "auto",
    seed: int = 0,
    resume: str = "auto",
    checkpoint_segments: bool = True,
    token_rows=None,
    max_docs: int | None = None,
):
    """Train a copy. ``source`` is read. Checkpoints land only in ``out_dir``."""
    if not confirm:
        raise InfiniPretrainError(
            "Pass confirm after checking that the output directory is a new Model N 0.2 path. "
            "This does not submit a Kaggle job and does not publish weights."
        )
    if int(batch_size) != 1:
        raise InfiniPretrainError("the T4 session budget uses batch_size 1; raise grad_accum instead")
    plan = describe_infini_run(
        {
            "segment_len": segment_len,
            "seq_len": seq_len,
            "batch_size": batch_size,
            "grad_accum": grad_accum,
            "max_steps": max_steps,
            "lr": lr,
            "min_lr_ratio": min_lr_ratio,
            "warmup_steps": warmup_steps,
            "weight_decay": weight_decay,
            "max_hours": max_hours,
            "reserve_minutes": reserve_minutes,
            "update_rule": update_rule,
            "gate_init": gate_init,
            "dataset_id": dataset_id,
            "text_dir": text_dir,
            "source": str(source),
            "out_dir": str(out_dir),
        }
    )
    source_path = Path(source) if Path(source).exists() else None
    destination = Path(out_dir)
    assert_output_is_safe(source_path, destination)
    destination.mkdir(parents=True, exist_ok=True)
    assert_output_is_safe(source_path, destination)

    from ncm_iwsp_gpt1.device import resolve_device

    torch.manual_seed(int(seed))
    device_t = resolve_device(device)
    dtype = select_compute_dtype(device_t)
    if token_rows is not None:
        from transformers import AutoModelForCausalLM

        load_kwargs = {"trust_remote_code": True}
        if Path(source).is_dir():
            load_kwargs["local_files_only"] = True
        model = AutoModelForCausalLM.from_pretrained(str(source), **load_kwargs)
        tokenizer = None
    else:
        model, tokenizer = _load_base(str(source))
    install_infini_attention(
        model,
        segment_len=int(segment_len),
        update_rule=update_rule,
        gate_init=float(gate_init),
        checkpoint_segments=bool(checkpoint_segments),
    )
    if checkpoint_segments and hasattr(model, "activation_checkpointing_enable"):
        model.activation_checkpointing_enable()
    elif checkpoint_segments and hasattr(model, "gradient_checkpointing_enable"):
        model.gradient_checkpointing_enable()
    model.config.use_cache = False

    latest = destination / "latest.pt"
    resume_path = None
    if resume and str(resume) not in {"none", "off"}:
        if str(resume) == "auto" and latest.is_file():
            resume_path = latest
        elif str(resume) != "auto":
            resume_path = Path(resume)
    start_step = 0
    resume_payload = None
    if resume_path is not None:
        if file_matches_forbidden_sha(resume_path, OFFICIAL_TINYLLAMA_SHA256):
            raise InfiniPretrainError("refusing to resume from the official TinyLlama weight file")
        resume_payload = _load_resume(resume_path, model)
        start_step = int(resume_payload.get("step") or 0)

    if dtype == torch.float32:
        model.to(device_t)
    else:
        model.to(device=device_t, dtype=dtype)
    optimizer = torch.optim.Adafactor(
        model.parameters(),
        lr=float(lr),
        weight_decay=float(weight_decay),
    )
    scaler = torch.amp.GradScaler(device_t.type, enabled=dtype == torch.float16)
    if resume_payload and resume_payload.get("optimizer"):
        optimizer.load_state_dict(resume_payload["optimizer"])
        for state in optimizer.state.values():
            for key, value in list(state.items()):
                if torch.is_tensor(value):
                    state[key] = value.to(device_t)
    if resume_payload and resume_payload.get("scaler") and dtype == torch.float16:
        scaler.load_state_dict(resume_payload["scaler"])

    if token_rows is not None:
        windows = iter_packed_token_rows(token_rows, int(seq_len), eos_id=None)
    else:
        texts = iter_pg19_texts(dataset_id, split=split, text_dir=text_dir)
        if max_docs:
            def _capped():
                for index, text in enumerate(texts):
                    if index >= int(max_docs):
                        break
                    yield text
            texts = _capped()
        windows = iter_token_windows(tokenizer, texts, int(seq_len))
    window_iter = iter(windows)

    log_path = destination / "train_log.jsonl"
    deadline = None
    if max_hours not in (None, 0):
        deadline = time.monotonic() + float(max_hours) * 3600.0 - float(reserve_minutes) * 60.0
    started = time.monotonic()
    model.train()
    step = start_step
    last_loss = None
    reason = "max_steps"
    tokens_seen = 0
    while step < int(max_steps):
        if deadline is not None and time.monotonic() >= deadline:
            reason = "time_budget"
            break
        optimizer.zero_grad(set_to_none=True)
        current_lr = _lr_at(step, int(warmup_steps), int(max_steps), float(lr), float(min_lr_ratio))
        for group in optimizer.param_groups:
            group["lr"] = current_lr
        micro_losses = []
        exhausted = False
        for _micro in range(int(grad_accum)):
            try:
                window = next(window_iter)
            except StopIteration:
                exhausted = True
                break
            if len(window) != int(seq_len):
                raise InfiniPretrainError("packed window length %s != seq_len %s" % (len(window), seq_len))
            input_ids = torch.tensor([window], dtype=torch.long, device=device_t)
            with torch.autocast(device_type=device_t.type, dtype=dtype, enabled=dtype != torch.float32):
                loss = model(input_ids=input_ids, labels=input_ids).loss
                scaled = loss / float(grad_accum)
            scaler.scale(scaled).backward()
            micro_losses.append(float(loss.detach().item()))
            tokens_seen += int(seq_len)
        if not micro_losses:
            reason = "data_exhausted"
            break
        if float(grad_clip) > 0:
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), float(grad_clip))
        scaler.step(optimizer)
        scaler.update()
        step += 1
        last_loss = sum(micro_losses) / len(micro_losses)
        if int(log_every) > 0 and (step % int(log_every) == 0 or step == int(max_steps)):
            record = {
                "step": step,
                "loss": last_loss,
                "lr": current_lr,
                "tokens": tokens_seen,
                "elapsed_sec": round(time.monotonic() - started, 3),
                "micro_batches": len(micro_losses),
            }
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
        if int(save_every) > 0 and step % int(save_every) == 0:
            _save_checkpoint(latest, model, optimizer, step, plan, scaler if dtype == torch.float16 else None)
        if exhausted:
            reason = "data_exhausted"
            break

    _save_checkpoint(latest, model, optimizer, step, plan, scaler if dtype == torch.float16 else None)
    report = {
        "format": FORMAT_NAME,
        "model_release": "Model N 0.2",
        "warning": WARNING,
        "official_tinyllama_sha256": OFFICIAL_TINYLLAMA_SHA256,
        "source": str(source),
        "out_dir": str(destination),
        "steps_completed": step,
        "steps_this_session": step - start_step,
        "last_loss": last_loss,
        "stopped_reason": reason,
        "elapsed_sec": round(time.monotonic() - started, 3),
        "compute_dtype": str(dtype).replace("torch.", ""),
        "device": str(device_t),
        "checkpoint": str(latest),
        "plan": plan,
    }
    _write_report(destination / "report.json", report)
    return report
