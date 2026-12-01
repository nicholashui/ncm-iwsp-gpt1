---
name: dag-first-identification
description: "Use when a causal question needs a graph of assumptions, an adjustment set, or a decision about whether an effect is identifiable, including backdoor, front-door, instrument, DiD, or RDD strategies."
triggers:
  - "causal dag"
  - "adjustment set"
  - "backdoor criterion"
  - "is the effect identifiable"
---
# DAG-first identification

Draw the assumption graph first, then ask whether the estimand is identifiable.

## When not
The estimand itself is still undefined (use estimand-clarification). You already have an estimate that must be stress-tested (use causal-refutation-and-sensitivity).

## Steps
1. Restate the estimand.
2. Propose a DAG: treatment, outcome, confounders, mediators, colliders, instruments. Label assumed omitted edges.
3. Choose an identification strategy (backdoor, frontdoor, instrument, DiD, RDD, or none) and the adjustment or design set.
4. If identification fails, stop or change the question. Do not skip ahead to a model.

A DAG is a hypothesis, not evidence. Treat it as assumptions to be challenged.

## Output
DAG (text or mermaid), strategy, adjustment set, and identifiability verdict.
