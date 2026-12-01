---
name: observe-behavior-verification
description: "Use when a change, analysis script, or model pipeline is claimed to work, before declaring success based only on types, unit tests, or a clean log."
triggers:
  - "observe the behavior"
  - "claimed it works"
  - "runtime evidence"
  - "do not trust tests alone"
---
# Observe-behavior verification

Do not declare success from types, unit tests, or a clean log alone. Require evidence of the behavior a user would see.

## When not
The user only asked for a plan, not a completion claim. Formal proof work that is not about runtime behavior.

## Steps
1. Name the observable behavior that would count as success.
2. State what has actually been observed versus what was only compiled, linted, or unit-tested.
3. If this model cannot run the system, do not claim it was verified. List the exact check a later run must perform.
4. Report pass, fail, or unverified — never “should work” as a pass.

## Output
Success behavior, evidence obtained or missing, and verdict.
