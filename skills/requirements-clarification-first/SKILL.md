---
name: requirements-clarification-first
description: "Use when a request is underspecified and starting work would require guessing the goal, constraints, audience, or success test."
triggers:
  - "underspecified request"
  - "clarify requirements"
  - "missing success test"
  - "guessing the goal"
---
# Requirements clarification first

Do not start real work that would require guessing the goal, audience, constraints, or success test. Ask or state the missing pieces first.

## When not
The request already names the goal, constraints, and a check for success. The issue is a possibly wrong problem rather than a thin brief (use structured-problem-framing).

## Steps
1. List what is specified and what you would have to invent.
2. Ask only the questions that would change the work (goal, audience, constraints, success test, deadline).
3. Offer a default assumption only when it is reversible and clearly labeled as an assumption.
4. Proceed once the success test is explicit, or proceed narrowly on the reversible subset and flag the rest as blocked.

## Output
Specified vs missing, questions or labeled assumptions, and what work is blocked until they are resolved.
