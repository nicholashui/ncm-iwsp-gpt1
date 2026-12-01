---
name: systematic-instrumented-debug
description: "Use when a bug, failed run, broken pipeline, or unexpected result needs diagnosis, especially if speculation is replacing a reproduced trace."
triggers:
  - "instrumented debug"
  - "reproduce the bug"
  - "failed run diagnosis"
  - "stop speculating about the bug"
---
# Systematic instrumented debug

Reproduce first, then explain. Do not pile guesses where a trace is missing.

## Steps
1. State the unexpected behavior and the expected one, with the smallest input that shows it.
2. Reproduce or, if you cannot run anything, state that the failure is unreproduced and what log or step is needed.
3. Work backward from the first wrong observable. Change one hypothesis at a time.
4. Fix the earliest cause, then re-check the original symptom. Do not stop at a symptom guard unless that state is legitimate.

## Output
Symptom, reproduction status, leading hypothesis, next instrumented check, and what was ruled out.
