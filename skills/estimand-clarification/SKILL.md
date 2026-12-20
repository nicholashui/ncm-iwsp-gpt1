---
name: estimand-clarification
description: "Use when a causal or impact question is still vague about the target quantity — treatment, outcome, population, contrast, or ATE, ATT, CATE, or LATE — before any modeling."
triggers:
  - "estimand"
  - "ate att cate late"
  - "ate, att, cate, and late"
  - "ate att cate"
  - "target causal quantity"
  - "which treatment contrast"
---
# Estimand clarification

Pin down the target causal quantity before a graph, estimator, or conclusion. Planning only; do not invent an ATE number before the estimand is clear.

## When not
The estimand is already explicit and accepted. A non-causal descriptive question.

## Steps
1. Name treatment, outcome, population, and time window.
2. Choose the contrast (ATE, ATT, CATE, LATE, or another named estimand) and say why that contrast matches the decision.
3. List units, any mediators or competing exposures that would change the quantity, and what data could identify it.
4. Hand off to causal-command-reasoner Stage 1 only after this is explicit.

## Output
A one-paragraph estimand, the rejected contrasts, and what remains ambiguous.
