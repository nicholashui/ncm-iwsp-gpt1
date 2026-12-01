---
name: advanced-data-structures
description: "Use when the work needs Union-Find, segment or Fenwick trees, Bloom filters, tries, or similar advanced structures beyond basic arrays, lists, and balanced trees."
triggers:
  - "union-find"
  - "fenwick tree"
  - "segment tree"
  - "bloom filter"
  - "trie"
---
# Advanced data structures

Choose and justify an advanced structure. Do not reach for one when a simpler array, hash map, or heap is enough.

## Steps
1. Name the operations and their required complexity (union/find, prefix sums or range queries, membership, prefix search).
2. Pick a structure that matches those operations. State space/time tradeoffs and error modes (for example Bloom filter false positives).
3. Sketch the invariant and update rules. Note concurrency or persistence only if required.
4. Give test cases that would break a wrong structure choice.

## Output
Structure, operations, complexities, and failure modes.
