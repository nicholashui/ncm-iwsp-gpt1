---
name: prior-elicitation
description: "Use when Bayesian prior assumptions must be elicited or checked in meaningful units — expert quantiles, prior predictive plausibility, or prior sensitivity — before trusting a posterior."
triggers:
  - "elicit priors"
  - "prior predictive"
  - "expert quantiles"
  - "prior in meaningful units"
---
# Prior elicitation

State priors in meaningful units and check that they are not silently doing the work of the data.

## When not
A descriptive or formal question with no Bayesian model. Diagnostics of an already-fitted posterior (use bayesian-estimation-gates).

## Steps
1. Name the parameter in real units and the implications of a prior on outcomes the user cares about.
2. Elicit a plausible range or quantiles; reject defaults you cannot justify.
3. Plan a prior predictive check: what data patterns would be typical before seeing the data?
4. Note sensitivity: which conclusions would flip if the prior changed within a reasonable range.

This model cannot sample a prior predictive for you. Do not invent those plots.

## Output
Priors in units, justification, predictive checks to run, and sensitivity concerns.
