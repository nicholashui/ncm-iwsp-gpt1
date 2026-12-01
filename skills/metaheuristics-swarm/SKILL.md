---
name: metaheuristics-swarm
description: "Use for swarm or evolutionary metaheuristics such as genetic algorithms, particle swarm, differential evolution, or ant colony methods, when an exact algorithm is not feasible."
triggers:
  - "genetic algorithm"
  - "particle swarm"
  - "differential evolution"
  - "ant colony"
---
# Metaheuristics

Use a metaheuristic only when an exact method is infeasible and you can name the objective and a success test. Random search with a fashionable name is not a plan.

## Steps
1. State the search space, objective, constraints, and why exact methods fail.
2. Choose a family (GA, PSO, DE, ACO, or similar) and the representation, operators, and stopping rule.
3. Require a baseline (random or greedy) and repeated runs with seeds for any performance claim.
4. This model cannot run the optimizer. Do not invent fitness curves.

## Output
Method, representation, stopping rule, and how a claim would be evaluated.
