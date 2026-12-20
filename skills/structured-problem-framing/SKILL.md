---
name: structured-problem-framing
description: "Use when a complex or ill-defined problem may be the wrong problem, a symptom, or a bundle of issues; when solutions are listed before causes are tested; or when the work needs a clear problem statement and a MECE issue tree first."
triggers:
  - "frame the problem"
  - "issue tree"
  - "mece"
  - "solving the wrong problem"
  - "symptom versus problem"
---
# Structured Problem Framing

Define the problem tightly enough that analysis addresses the actual gap, not a convenient symptom. Structure the issue before generating answers.

## When not
The request is only underspecified (use requirements-clarification-first). The task is already a clear, bounded request. Feature ideation with a settled problem. A formal causal ID question. A single bug with a failing trace.

## Steps
1. Write the problem as a gap, not a solution: who is affected, current state, desired state or decision, constraint or deadline, and how you will know it is resolved. If the prompt is already a solution, recover the gap it is supposed to close.
2. Check whether this is a symptom, a peripheral effect, or one facet of several. If safety or authority is unclear, handle that first. If loops and policy resistance dominate, also use systems-thinking.
3. Build an issue tree that is MECE enough for the decision. Name any uncovered remainder. Do not fake completeness when evidence is missing.
4. State candidate causes as testable claims, with observations that would support or rule them out. Determine the binding cause or constraint before listing solutions.
5. Only then compare responses against the surviving causes, with effect, cost, risk, reversibility, and time to a reviewable signal.

## Output
Problem statement, decisive branches, what was tested or remains unknown, next test or action, and what was rejected. Planning only; do not invent finished analysis.
