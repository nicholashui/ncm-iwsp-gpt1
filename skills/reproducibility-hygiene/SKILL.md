---
name: reproducibility-hygiene
description: "Use when an analysis, notebook, or modeling run must be repeatable — seeds, environments, data snapshots, or a request for publication-grade or audit-ready work."
triggers:
  - "reproducible analysis"
  - "set the seed"
  - "audit-ready run"
  - "repeat the notebook"
---
# Reproducibility hygiene

Make a run repeatable enough that someone else could redo it. Do not treat an undocumented one-off as publication-grade.

## Checklist
1. Pin data version or snapshot, not a silent live pull.
2. Record environment, library versions, and the command or entry point.
3. Set and report seeds where randomness matters, and say what still will not be bit-identical.
4. Save outputs and diagnostics with the inputs that produced them.
5. Note steps this model cannot actually run, so a later environment can.

## Output
What was pinned, what is missing, and how a rerun should start.
