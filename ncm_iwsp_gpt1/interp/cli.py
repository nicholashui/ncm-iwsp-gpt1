"""CLI for the Phase-1 multi-level interpretability slice."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from ncm_iwsp_gpt1.interp.audit_report import apply_programmed_edit, write_audit, _git_commit
from ncm_iwsp_gpt1.interp.cache import run_with_cache
from ncm_iwsp_gpt1.interp.code_lens import format_square_lens_text, generator_concept_lens, square_decode_lens
from ncm_iwsp_gpt1.interp.hooks import hook_points_from_spec
from ncm_iwsp_gpt1.interp.interventions import (
    mean_ablate_level,
    patch_levels,
    restore_codebook_entry,
    steer_codebook_entry,
    token_logits_from_codes,
    token_logits_from_latent,
    zero_ablate_level,
)
from ncm_iwsp_gpt1.interp.loader import REPO_ROOT, load_hooked_ncm
from ncm_iwsp_gpt1.interp.metrics import as_float, cross_entropy
from ncm_iwsp_gpt1.interp.tasks import TASKS, materialize, score_logits
from ncm_iwsp_gpt1.levels import GPT1_LEVELS, square_levels


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ncm_iwsp_gpt1.interp")
    sub = parser.add_subparsers(dest="cmd", required=True)
    hooks = sub.add_parser("hooks", help="Print named hook points for a square schedule")
    hooks.add_argument("--context", type=int, default=512)
    hooks.add_argument("--n-layer", type=int, default=12)
    hooks.add_argument("--deferred", action="store_true")
    slice_p = sub.add_parser("slice", help="Run the Phase-1 vertical slice")
    slice_p.add_argument("--config", default="configs/interp_smoke.yaml")
    slice_p.add_argument("--out", default="runs/interp_smoke")
    slice_p.add_argument("--device", default=None)
    return parser


def cmd_hooks(args) -> int:
    context = int(args.context)
    levels = GPT1_LEVELS if context == 512 else square_levels(context)
    names = hook_points_from_spec(levels, int(args.n_layer), include_deferred=bool(args.deferred))
    for name in names:
        print(name)
    print(f"# {len(names)} hook points, levels={levels}", file=__import__("sys").stderr)
    return 0


def _task_report(model, case) -> dict:
    prepared = materialize(model, case)
    clean_out, clean_cache = run_with_cache(
        model, prepared["clean_ids"], sites=["token.ids", "codebook.indices", "token.logits"]
    )
    corrupted_out, _ = run_with_cache(
        model, prepared["corrupted_ids"], sites=["token.ids", "codebook.indices", "token.logits"]
    )
    position = prepared["clean_position"]
    scores = {
        "clean": score_logits(clean_out.token_logits, prepared, "clean_position"),
        "corrupted": score_logits(corrupted_out.token_logits, prepared, "corrupted_position"),
    }
    interventions = {}
    levels = model.levels
    clean_codes = clean_out.codes.to(model.device)
    corrupted_codes = corrupted_out.codes.to(model.device)
    # Patch every level: reconstruction must match the clean window.
    all_patched = patch_levels(corrupted_codes, clean_codes, levels, "all")
    all_logits = token_logits_from_codes(model, all_patched).cpu()
    interventions["patch_all_levels"] = {
        "max_abs_logit_err_vs_clean": as_float((all_logits - clean_out.token_logits).abs().max()),
        "scores": score_logits(all_logits, prepared, "clean_position"),
    }
    for level in range(len(levels)):
        patched = patch_levels(corrupted_codes, clean_codes, levels, [level])
        logits = token_logits_from_codes(model, patched).cpu()
        interventions[f"patch_level_{level}"] = score_logits(logits, prepared, "clean_position")
        zero_latent = zero_ablate_level(model.vqvae.vq, clean_codes, levels, level)
        mean_latent = mean_ablate_level(model.vqvae.vq, clean_codes, levels, level)
        interventions[f"zero_ablate_level_{level}"] = score_logits(
            token_logits_from_latent(model, zero_latent).cpu(), prepared, "clean_position"
        )
        interventions[f"mean_ablate_level_{level}"] = score_logits(
            token_logits_from_latent(model, mean_latent).cpu(), prepared, "clean_position"
        )
    lens = square_decode_lens(model, clean_codes, top_k=3)
    concept = generator_concept_lens(model, clean_out.token_ids, clean_out.codes, top_k=3)
    return {
        "name": case.name,
        "kind": case.kind,
        "note": case.note,
        "clean_text": case.clean_text,
        "corrupted_text": case.corrupted_text,
        "position": position,
        "scores": scores,
        "interventions": interventions,
        "square_lens": format_square_lens_text(model, lens, position, model.pretok),
        "concept_lens_sites": [row["site"] for row in concept],
        "cache_names": clean_cache.names(),
    }


def cmd_slice(args) -> int:
    model = load_hooked_ncm(args.config, device=args.device)
    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = REPO_ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    reports = [_task_report(model, case) for case in TASKS]

    # One programmed codebook write, audited, then restored.
    probe = materialize(model, TASKS[0])
    probe_out, _ = run_with_cache(model, probe["clean_ids"], sites=["codebook.indices", "token.logits"])

    def evaluate():
        logits = token_logits_from_codes(model, probe_out.codes.to(model.device))
        ce = cross_entropy(logits, probe["clean_ids"].to(model.device))
        scored = score_logits(logits.cpu(), probe, "clean_position")
        scored["token_ce"] = as_float(ce)
        return scored

    direction = torch.linspace(-1.0, 1.0, model.embed_dim)
    record_holder = {}

    def edit():
        used = int(probe_out.codes[0, 0].item())
        record = steer_codebook_entry(model.vqvae.vq, level=0, entry=used, direction=direction, scale=0.5)
        record_holder["record"] = record
        return record

    def restore(record):
        restore_codebook_entry(model.vqvae.vq, record)

    audit = apply_programmed_edit(
        title="Phase-1 codebook steer audit",
        reason=(
            "Add 0.5 times a linspace(-1, 1) direction to the level-0 codebook "
            "entry actually used by the probe window, then measure the change in "
            "reconstruction token CE and capital-token logit difference. "
            "This is a programmed feature edit, not a gradient step."
        ),
        edit_fn=edit,
        restore_fn=restore,
        evaluate_fn=evaluate,
        metadata={
            "git_commit": _git_commit(REPO_ROOT),
            "model_config": model.source.get("model_config"),
            "init": model.source.get("init"),
            "seed": model.source.get("seed"),
            "device": str(model.device),
            "levels": list(model.levels),
            "n_layer": model.n_layer,
            "context_length": model.context_length,
            "codebook_size": model.codebook_size,
        },
        restore=True,
    )
    paths = write_audit(audit, out_dir)

    payload = {
        "model": model.source,
        "levels": list(model.levels),
        "n_layer": model.n_layer,
        "hook_points": model.hook_points(include_deferred=True),
        "tasks": reports,
        "audit": audit.to_dict(),
        "audit_files": paths,
    }
    (out_dir / "slice_report.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    md = [
        "# Model N 0.2 Phase-1 interpretability slice",
        "",
        f"- Init: {model.source.get('init')}",
        f"- Config: {model.source.get('model_config')}",
        f"- Levels: {model.levels}",
        f"- Generator layers: {model.n_layer}",
        "",
        "See `docs/n02_multilevel_interpretability.md` for the workbench mapping.",
        "",
    ]
    for report in reports:
        md.append(f"## {report['name']} ({report['kind']})")
        md.append("")
        md.append(report["note"])
        md.append("")
        md.append(f"- Clean logit_diff: {report['scores']['clean']['logit_diff']}")
        md.append(f"- Corrupted logit_diff: {report['scores']['corrupted']['logit_diff']}")
        md.append(
            "- Patch-all max abs logit error vs clean: "
            f"{report['interventions']['patch_all_levels']['max_abs_logit_err_vs_clean']}"
        )
        md.append("")
        md.append("```")
        md.append(report["square_lens"])
        md.append("```")
        md.append("")
    md.append("The programmed-edit audit is in `interp_audit.md`.")
    md.append("")
    (out_dir / "slice_report.md").write_text("\n".join(md), encoding="utf-8")
    print(f"wrote {out_dir / 'slice_report.md'}")
    print(f"wrote {paths['markdown']}")
    return 0


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    if args.cmd == "hooks":
        return cmd_hooks(args)
    if args.cmd == "slice":
        return cmd_slice(args)
    raise SystemExit(f"unknown command {args.cmd}")
