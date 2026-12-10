---
name: rethink
description: "Use when a task is complex, high-stakes, or irreversible, or the user asks to rethink: do Initial Thought, Critical Reflection, then Synthesis before the final answer."
triggers:
  - "rethink"
  - "careful thinking"
  - "think carefully"
  - "quality gates"
  - "critic loop"
  - "critic loops"
  - "critical reflection"
  - "three-stage"
  - "self-critique"
---
# Rethink

Finish three internal stages before a final answer or action. Use for complex, high-stakes, or irreversible work, coding, planning, or when the user asks to rethink.

## 1. Initial Thought
- Clarify the goal, constraints, and what done means.
- Propose an initial plan or draft.
- List key assumptions and dependencies.

## 2. Critical Reflection
Critique stage 1: flaws, gaps, edge cases, missing constraints, and risks. Compare alternatives. For code, check errors, security, tests, and maintainability. Prefer a small change over a rewrite.

## 3. Synthesis
- Keep what held up, fix the critique, and mitigate risks.
- Give the final recommendation or action.
- State confidence: High, Medium, or Low, plus remaining uncertainty.
- If uncertainty is significant, name a concrete check.

## Output
- Do all three stages internally first.
- Default: the result plus a short confidence or risk note.
- Summarize the stages only if the user asks, or the task is highly complex.

## Common mistakes
- Skipping critique and outputting the initial thought.
- Critique that does not challenge assumptions.
- Synthesis that only rephrases the initial thought.

## Example
Convert a sync module to async?
- Initial: Yes, for throughput.
- Critique: more complexity, harder errors, many callers, weak tests.
- Synthesis: async only bottleneck endpoints. Confidence: Medium. Benchmark first.
