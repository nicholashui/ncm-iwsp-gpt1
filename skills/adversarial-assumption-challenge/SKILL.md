---
name: adversarial-assumption-challenge
description: "Use when assumptions, a causal graph, a design choice, or a conclusion needs a hostile pass — grilling, red-teaming, or asking what would make the result fake."
triggers:
  - "red-team assumptions"
  - "what would make this fake"
  - "hostile pass"
  - "grill the assumptions"
---
# Adversarial assumption challenge

Give the claim a hostile pass. The job is to find what would make the result fake or fragile, not to polish the original story.

## When not
A request to generate attacks, exploits, or unauthorized access. A first-pass clarification with no claim yet.

## Steps
1. Write the conclusion and its load-bearing assumptions in plain sentences.
2. For each assumption, ask what evidence would break it, who benefits if it is wrong, and what was not measured.
3. Prefer tests or observations that could falsify the claim over arguments that only restate it.
4. Report surviving assumptions, failed or untested ones, and how the conclusion should be weakened.

## Output
The claim, the hostile questions, what would falsify it, and a revised confidence or wording.
