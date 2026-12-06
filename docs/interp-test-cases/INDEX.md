# Model N 0.2 / NCM-iWSP-GPT1 test-case index

Package for **NCM iWSP GPT1 Tester**. Prepared for Nicholas Hui.

- Directory: `/workspace/n02-test-cases/`
- Naming: `test-case-{feature-name}.md` (one file per feature group, numbered cases inside).
  The user typed `test-cass`; the Tester transcript had **no prior case files or prefix**.
  This pack follows the requested `test-case-` spelling.
- Language: English procedures, with hook and flag names matching the code.
- Total cases: **300**
- Code sources: `/workspace/ncm-n02-multilevel-interp` and merged `nicholashui/ncm-iwsp-gpt1` main `bbe2a6c` (PR #23).
- Transcripts: NCM iWSP GPT1 Tester `65f138ae-b34c-4d0c-92bc-56bfdfa6c097` (greeting only; no format convention yet);
  NCM iWSP GPT1 `33c2d705-83c8-4fab-af7c-b515a9ae4a6a` (architecture, preview flags, official-path constraints).

## Files and counts

| File | Feature | Cases | ID prefix |
| --- | --- | ---: | --- |
| `test-case-hook-catalog.md` | Hook catalog and named concept sites | 20 | `TC-HOOK-*` |
| `test-case-token-bpe-hooks.md` | Token / GPT-2 BPE hooks and windowing | 16 | `TC-TOKEN-*` |
| `test-case-codebook-interventions.md` | Codebook dictionary: patch, ablate, and programmed steer | 28 | `TC-CODEBOOK-*` |
| `test-case-square-scale-hierarchy.md` | Square-scale hierarchy (1, 4, …, L) | 22 | `TC-SQUARE-*` |
| `test-case-residual-vq-depth.md` | Residual VQ depth | 16 | `TC-VQ-*` |
| `test-case-square-decode-lens.md` | Square decode lens | 14 | `TC-SQLENS-*` |
| `test-case-generator-concept-lens.md` | Generator concept lens | 14 | `TC-GENLENS-*` |
| `test-case-activation-cache.md` | Activation cache (`run_with_cache`) | 18 | `TC-CACHE-*` |
| `test-case-programmed-edit-audit.md` | Interpretability audit after a programmed edit | 16 | `TC-AUDIT-*` |
| `test-case-task-windows.md` | Phase-1 task windows | 14 | `TC-TASK-*` |
| `test-case-interp-loader-and-cli.md` | Interp loader and CLI | 14 | `TC-LOAD-*` |
| `test-case-block-diagonal-attention.md` | Block-diagonal generator attention | 12 | `TC-ATTN-*` |
| `test-case-coarse-to-fine-generation.md` | Coarse-to-fine generation | 12 | `TC-C2F-*` |
| `test-case-predict-level0.md` | predict_level0 stays false | 10 | `TC-L0-*` |
| `test-case-thinking-preview.md` | Model N 0.2 thinking preview (default off) | 14 | `TC-THINK-*` |
| `test-case-tool-use.md` | Model N 0.2 read-only tools (default off) | 14 | `TC-TOOL-*` |
| `test-case-skills-preview.md` | Model N 0.2 skills preview (default off) | 10 | `TC-SKILL-*` |
| `test-case-memory-preview.md` | Model N 0.2 long-term memory preview (default off) | 8 | `TC-MEM-*` |
| `test-case-rsi-preview.md` | Model N 0.2 harness RSI preview (default off) | 8 | `TC-RSI-*` |
| `test-case-official-vs-preview-paths.md` | Official Model N 0.1 path vs N 0.2 previews | 12 | `TC-OFFICIAL-*` |
| `test-case-interp-constraints.md` | Negative constraints for interp and official artifacts | 8 | `TC-CONSTR-*` |
| **Total** |  | **300** |  |

## How to use

Start with plumbing that already has pytest coverage, on the official runnable stand-in:

```bash
cd /workspace/ncm-n02-multilevel-interp   # or a clone of ncm-iwsp-gpt1 at main bbe2a6c+
.venv/bin/python -m pytest tests/test_interp_hooks.py tests/test_interp_cache.py tests/test_interp_interventions.py
.venv/bin/python -m ncm_iwsp_gpt1.interp hooks --context 512 --n-layer 12 --deferred
.venv/bin/python -m ncm_iwsp_gpt1.interp slice --config configs/interp_smoke.yaml --out runs/interp_smoke --device cpu
```

Then walk the markdown cases. Many are reviewable from source/YAML/scripts without a GPU.
Do **not** modify `scripts/official_chat.sh`, frozen `tokenizer.pt`, `packed_windows`, splice7/8/9/10,
Model N 0.1, or `ncm-gpt1`. Do not fold Infini-attention or remaining OpenWebText experiment weights
into official N 0.2. Do not use official N 0.1 / splice10 as the default interp target.

## Cases that cannot be fully graded without a converted iWSP checkpoint

These can still have their *plumbing* checked on random smoke init, but the quality / real-weight
gate needs a checkpoint in `convert` format (or the split tokenizer/generator/finetune paths
accepted by `chat.py`), loaded with a matching `configs/target.yaml` (or a copy) from a **new**
directory. Do not overwrite official artifacts to obtain that file.

- `TC-VQ-008`
- `TC-SQLENS-010`
- `TC-GENLENS-014`
- `TC-TASK-010`
- `TC-C2F-012`
- `TC-LOAD-010`
- `TC-LOAD-014`
- `TC-CONSTR-008`

Related measurement-only cases on random init (do not treat as knowledge failures):
`TC-SQLENS-009`, `TC-TASK-009`, and the smoke numbers in `TC-AUDIT-015`.

Existing pytest already covering part of this pack includes `test_interp_hooks.py`,
`test_interp_cache.py`, and `test_interp_interventions.py` (12 tests, green on PR #23 CI).
Preview-path cases also point at existing suites (`test_tool_use_cases.py` 100 offline cases,
thinking, skills, memory, RSI, official skills, hygiene/version) rather than duplicating them.

Two task-window gaps to confirm: `TC-TASK-011` and `TC-TASK-012` (`find_span` first-match vs last cycle).
