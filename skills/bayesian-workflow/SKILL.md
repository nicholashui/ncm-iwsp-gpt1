---
name: bayesian-workflow
description: "Use when planning or reviewing a Bayesian modeling workflow — from question and priors through fitting, diagnostics, predictive checks, and a report — not for a single isolated diagnostic."
triggers:
  - "bayesian workflow"
  - "bayesian model process"
  - "from priors to posterior report"
---
# Bayesian workflow

Follow a full Bayesian path, not a single fit dumped as truth. This model cannot run PyMC or ArviZ. Plan the workflow and review supplied results; do not invent sampler output.

## When not
Only a prior needs elicitation (use prior-elicitation). Only MCMC gates are in question (use bayesian-estimation-gates). A causal estimand still undefined (use causal-command-reasoner).

## Path
1. Question and data structure, including units and hierarchy.
2. Model sketch and priors (see prior-elicitation).
3. Fit plan and estimation gates (see bayesian-estimation-gates).
4. Predictive checks and, if comparing models, out-of-sample notes.
5. Sensitivity of conclusions to priors or likelihood choices.
6. Report limits and what was not computed.

## Apply now
Act on the current Task; do not reprint this document.
- If the Task demands an immediate conclusion without priors, scale, parameter meaning, or data artifacts: stop. List the missing inputs, ask specific questions, and do not invent numbers or conclude.

## Output
Workflow status by step, blocked gates, and conclusions that stay within the evidence.
