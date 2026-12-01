---
name: formal-vs-gray-inference
description: "Use when a question could be a formal proof or purely logical claim, versus a scientific inference under uncertainty, including requests for theorems, Lean, or whether a claim is deductively closed."
triggers:
  - "formal proof"
  - "lean theorem"
  - "purely logical claim"
  - "gray-area inference versus proof"
---
# Formal vs gray-area inference

Decide whether the question is a formal proof or an inference under uncertainty, and do not mix their standards.

## When not
A causal impact question that already needs the causal protocol (use causal-command-reasoner). Ordinary factual lookup.

## Steps
1. Classify: formal (definitions, deduction, theorem, machine-checkable proof) versus gray (data, assumptions, uncertainty, policy).
2. If formal: state definitions, what would count as a proof, and remaining gaps. Do not hide uncertainty as a proof.
3. If gray: require estimand, assumptions, evidence, and calibrated language. Do not present a statistical result as a theorem.
4. If mixed, split the formal part from the empirical part and say which standard applies to each.

## Output
Classification, the standard you will use, and what would change the classification.
