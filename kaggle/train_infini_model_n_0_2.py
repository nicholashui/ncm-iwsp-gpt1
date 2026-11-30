#!/usr/bin/env python3
"""Kaggle entry for Model N 0.2 Infini-attention continual pre-training.

Reads a copy of TinyLlama/TinyLlama-1.1B-Chat-v1.0. Writes only under
``/kaggle/working/model-n-0.2-infini`` (or ``--out``). Does not overwrite
Model N 0.1 artifacts or the official TinyLlama ``model.safetensors``.
Does not publish weights. Does not submit a Kaggle job by itself.

Default corpus is PG19 (``emozilla/pg19``; Project Gutenberg books, dataset card Apache-2.0).
Pass ``--confirm`` only after the printed source and output paths are right.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def repo_root() -> Path:
    here = Path(__file__).resolve()
    candidates = [here.parents[1], Path.cwd()]
    kaggle_input = Path("/kaggle/input")
    if kaggle_input.is_dir():
        candidates.extend(path for path in kaggle_input.iterdir() if path.is_dir())
    for root in candidates:
        if (root / "ncm_iwsp_gpt1" / "infini_pretrain.py").is_file():
            return root
    raise SystemExit(
        "Cannot import ncm_iwsp_gpt1. Attach this repository as a Kaggle input "
        "or run the script from a checkout."
    )


def _looks_like_llama(path: Path) -> bool:
    return path.is_dir() and (path / "config.json").is_file() and (
        (path / "model.safetensors").is_file() or (path / "pytorch_model.bin").is_file()
    )


def find_source(explicit: str | None) -> str | None:
    if explicit:
        return explicit
    kaggle_input = Path("/kaggle/input")
    if not kaggle_input.is_dir():
        return None
    matches = [path for path in kaggle_input.rglob("config.json") if _looks_like_llama(path.parent)]
    if len(matches) == 1:
        return str(matches[0].parent)
    return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=None, help="read-only TinyLlama directory")
    parser.add_argument("--model-id", default="TinyLlama/TinyLlama-1.1B-Chat-v1.0")
    parser.add_argument("--out", default=None)
    parser.add_argument("--dataset-id", default="emozilla/pg19")
    parser.add_argument("--text-dir", default=None)
    parser.add_argument("--dry-plan", action="store_true")
    parser.add_argument("--confirm", action="store_true")
    parser.add_argument("--max-steps", type=int, default=200)
    parser.add_argument("--max-hours", type=float, default=9.0)
    parser.add_argument("--segment-len", type=int, default=512)
    parser.add_argument("--seq-len", type=int, default=2048)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--update-rule", default="linear", choices=("linear", "linear+delta"))
    parser.add_argument("--resume", default="auto")
    parser.add_argument("--device", default="auto")
    parser.add_argument("--max-docs", type=int, default=0)
    return parser


def main(argv=None) -> int:
    root = repo_root()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    args = build_parser().parse_args(argv)
    out = args.out
    if not out:
        working = Path("/kaggle/working")
        if working.is_dir():
            out = str(working / "model-n-0.2-infini")
        elif args.dry_plan:
            out = "model-n-0.2-infini"
        else:
            raise SystemExit("pass --out. On Kaggle the destination is /kaggle/working/model-n-0.2-infini")
    source = find_source(args.source) or args.model_id
    command = [
        "infini-pretrain",
        "--source" if Path(str(source)).is_dir() else "--model-id",
        str(source),
        "--out",
        out,
        "--dataset-id",
        args.dataset_id,
        "--max-steps",
        str(args.max_steps),
        "--max-hours",
        str(args.max_hours),
        "--segment-len",
        str(args.segment_len),
        "--seq-len",
        str(args.seq_len),
        "--grad-accum",
        str(args.grad_accum),
        "--update-rule",
        args.update_rule,
        "--resume",
        args.resume,
        "--device",
        args.device,
        "--max-docs",
        str(args.max_docs),
    ]
    if args.text_dir:
        command.extend(["--text-dir", args.text_dir])
    if args.dry_plan:
        command.append("--dry-plan")
    if args.confirm:
        command.append("--confirm")
    print("OUT", out, flush=True)
    print("SOURCE", source, flush=True)
    print(
        "WARNING: write only this Model N 0.2 directory. "
        "Do not overwrite Model N 0.1 or official TinyLlama model.safetensors.",
        flush=True,
    )
    from ncm_iwsp_gpt1.cli import main as cli_main

    return int(cli_main(command))


if __name__ == "__main__":
    raise SystemExit(main())
