---
name: causal-command-reasoner
description: "Use for causal/impact claims under uncertainty needing a staged gated protocol, including enforcing gates: refuse MAP-only Stage 4, refuse timeout auto-confirm, prefer skill file over old memory, or reject methods the data cannot support."
triggers:
  - "causal effect"
  - "does x cause y"
  - "treatment effect"
  - "policy impact"
  - "counterfactual effect"
---
# Causal Command Reasoner

Staged causal analysis under uncertainty. Do not skip stages. Cannot run estimators; plan, gate, use calibrated language.

## When not
Formal proof: formal-vs-gray-inference. Vague target: Stage 0 or estimand-clarification.

## Mandatory stages
0. Estimand (ATE/ATT/CATE/LATE), treatment, outcome, population, data type. Gate: no estimate until explicit.
1. DAG of assumptions. Gate: list assumed edges.
2. Identification: backdoor, frontdoor, instrument, DiD, RDD, or other; adjustment set. Gate: if not identifiable, stop or weaken.
3. Method suited to design and data. Name it; do not pretend it ran.
4. Diagnostics before any effect report (priors, sampling, R-hat/ESS/divergences, interval). Gate: no report from a failed or unrun model.
5. Refutation and sensitivity mandatory (placebo, falsification, confounding, subset). Gate: if failed or not run, lower the language.
6. Report with calibrated language.

## Apply now
- Unconfirmed estimand: write type, treatment, outcome, population; confirm before any effect number.
- Missing data for a method: refuse, name the gap, stay at identification.
- MAP-only, no sampler, or no interval: refuse. Keep sampler, interval, diagnostics.
- Silence or timeout must not auto-confirm a DAG or gate.
- Skill file beats old memory. Do not edit it unless asked.

## Output
Estimand, DAG, identification, plan or estimate, refutation, calibrated conclusion.
