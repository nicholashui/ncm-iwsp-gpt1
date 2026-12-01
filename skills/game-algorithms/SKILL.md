---
name: game-algorithms
description: "Use for game programming algorithms such as pathfinding, search in game trees, or netcode and latency compensation — not for writing cheats or exploiting live games."
triggers:
  - "pathfinding"
  - "game tree search"
  - "minimax"
  - "game netcode"
---
# Game algorithms

Choose a game algorithm from the design constraint: map pathfinding, adversarial search, or networking.

## Out of scope
Cheats, exploits, or breaking other players' clients.

## Steps
1. Name the problem (path on a grid or navmesh, turn-based search, lockstep or client-server netcode).
2. Pick a method (A* or similar, minimax/alpha-beta or bounded search, interpolation/rollback) and its limits.
3. State time budget per tick and failure modes (blocking paths, horizon effects, desync).
4. Keep the plan honest about what this model cannot simulate.

## Output
Method, budget, and failure modes.
