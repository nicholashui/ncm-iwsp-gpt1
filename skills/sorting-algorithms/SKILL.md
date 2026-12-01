---
name: sorting-algorithms
description: "Use when choosing, implementing, or analyzing sorting or searching in ordered data, including comparison sorts, linear-time sorts, and binary search."
triggers:
  - "sorting algorithm"
  - "binary search"
  - "comparison sort"
  - "order statistics"
---
# Sorting and searching

Pick a sort or ordered-search method from the actual constraints, not from habit.

## Steps
1. Note n, key type, stability needs, memory limits, and whether data is almost sorted or integer-bounded.
2. Choose a method (for example stable merge, in-place heap or intro, counting/radix when keys allow, binary search or lower-bound on a sorted array).
3. State time/space and stability. For binary search, state the invariant and inclusive/exclusive bounds.
4. List edge cases: empties, duplicates, overflow midpoints, already-sorted input.

## Output
Method, complexity, stability, and edge cases.
