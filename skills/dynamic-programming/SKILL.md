---
name: dynamic-programming
description: "Use for dynamic programming design: knapsack, longest common subsequence or increasing subsequence, shortest paths on DAGs, or other optimal-substructure problems."
triggers:
  - "dynamic programming"
  - "knapsack"
  - "longest common subsequence"
  - "optimal substructure"
---
# Dynamic programming

Use DP only when you can name subproblems, a recurrence, and overlapping structure. Otherwise prefer a simpler greedy or direct method.

## Steps
1. State the decision sequence and the objective.
2. Define the state, recurrence, and base cases. Name what the state must remember.
3. Give evaluation order (bottom-up or memoized), complexity, and reconstruction of the solution if needed.
4. List states that would be wrong if a constraint is forgotten (capacity, uniqueness, order).

## Output
State, recurrence, complexity, and reconstruction notes.
