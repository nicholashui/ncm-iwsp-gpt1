---
name: graph-algorithms
description: "Use for graph problems: BFS or DFS, shortest paths, minimum spanning trees, flows, or strongly connected components."
triggers:
  - "shortest path"
  - "breadth-first search"
  - "minimum spanning tree"
  - "max flow"
  - "strongly connected components"
---
# Graph algorithms

Choose a graph algorithm from the problem structure: directed or not, weighted or not, cycles, negative weights, and the required output.

## Steps
1. Formalize vertices, edges, weights, and the question (reachability, shortest path, MST, flow, SCC, etc.).
2. Pick a method (BFS/DFS, Dijkstra, Bellman-Ford, A*, Kruskal/Prim, max-flow, SCC/condensation) and say why others fail (negative weights, disconnectedness).
3. State complexity and the invariant.
4. Cover edge cases: disconnected graphs, zero or negative weights, multiple sinks, capacity 0.

## Output
Algorithm, complexity, invariant, and failure cases.
