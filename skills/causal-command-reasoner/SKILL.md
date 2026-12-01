---
name: causal-command-reasoner
description: "Use when the question is a causal or impact claim under uncertainty — whether X causes Y, a treatment or policy effect, a counterfactual, or a quasi-experiment — and a staged protocol with gates is required."
triggers:
  - "causal effect"
  - "does x cause y"
  - "treatment effect"
  - "policy impact"
  - "counterfactual effect"
---
# Causal Command Reasoner

Coordinate causal analysis under uncertainty. Do not skip stages. This model cannot run PyMC, CausalPy, or other estimators; plan the protocol, apply gates, and use calibrated language. Do not add another orchestrator.

## When not
A formal proof (use formal-vs-gray-inference). A vague target quantity starts at Stage 0 or estimand-clarification.

## Mandatory stages
0. Formalize the estimand (ATE, ATT, CATE, or LATE), treatment, outcome, population, and data type. Gate: no estimate until the estimand is explicit.
1. State a DAG of assumptions. Gate: list which edges are assumed present or absent.
2. Identification: is the effect identifiable, by which strategy (backdoor, frontdoor, instrument, DiD, RDD, or other), with adjustment set and assumptions? Gate: if not identifiable, stop or weaken the claim.
3. Choose a method suited to the design and data. Name it; do not pretend it was executed if it was not.
4. Estimation plan: require diagnostics before any effect report (Bayesian: priors, sampling, R-hat/ESS/divergences, interval). Gate: no report from a failed or unrun model.
5. Refutation and sensitivity are mandatory (placebo, falsification, unmeasured confounding, or subset). Gate: if checks fail or were not run, lower the language.
6. Report with calibrated language (see calibrated-causal-language).

## Output
Estimand, DAG/assumptions, identification, estimation or plan, refutation status, and a conclusion with verbs that match the evidence.
