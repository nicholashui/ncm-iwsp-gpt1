---
name: parameterized-algorithms
description: "Use for fixed-parameter tractable algorithms, kernels, treewidth, bidimensionality, or color coding, when the parameter is small and brute force on n is not acceptable."
triggers:
  - "fixed-parameter tractable"
  - "kernelization"
  - "treewidth"
  - "color coding"
---
# Parameterized algorithms

Consider FPT or kernel methods when a small parameter k can isolate the hardness.

## Steps
1. Name the problem, n, and the proposed parameter k, and why k is small in the intended instances.
2. Choose an approach (bounded search tree, kernelization, treewidth DP, color coding) and state the dependence on n and k.
3. If no FPT algorithm is known or k is not actually small, say so and fall back honestly.
4. Note kernel size claims and what would falsify the parameter choice.

## Output
Parameter, method, complexity in n and k, and limits.
