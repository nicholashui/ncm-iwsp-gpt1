---
name: algorithms
description: "Use when designing, implementing, choosing, or analyzing an algorithm or data structure and you need a general routing skill before a more specific family."
triggers:
  - "choose an algorithm"
  - "algorithm design"
  - "which data structure"
  - "analyze this algorithm"
---
# Algorithms

Route algorithm work to the right family, then state complexity, invariants, and failure modes. This is the general router, not a substitute for a more specific skill when the family is already known.

## Route
- Ordering or search in arrays → sorting-algorithms
- Linked structure, BST, heap, or priority queue → trees-and-heaps
- Union-find, Fenwick, segment tree, trie, Bloom filter → advanced-data-structures
- Paths, flows, connectivity, or graphs → graph-algorithms
- Strings, pattern matching, or edit distance → string-algorithms
- Optimal substructure / overlapping subproblems → dynamic-programming
- FPT, kernels, treewidth → parameterized-algorithms
- Other families have their own skills (vision, mining, games, robotics, signal, metaheuristics).

## Steps
1. Name the input, required output, and constraints (time, memory, online vs batch, worst case vs average).
2. Pick a family and a candidate method; state why others were rejected.
3. Give complexity and the invariant or proof sketch at a level that can be checked.
4. List edge cases and what would disprove the choice.

## Output
Chosen method, rejected alternatives, complexity, and risks.
