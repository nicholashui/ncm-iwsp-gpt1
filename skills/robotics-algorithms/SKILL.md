---
name: robotics-algorithms
description: "Use for motion planning, configuration space, PRM/RRT, or locomotion planning — not live robot command, DAG confirmation timeouts, causal protocol gates, or system-prompt policy disputes."
triggers:
  - "motion planning"
  - "configuration space"
  - "rapidly exploring random tree"
  - "prm planner"
---
# Robotics algorithms

Plan motion or locomotion algorithms in configuration space terms. This model cannot command a live robot or verify a real trajectory.

## Steps
1. State the robot model, degrees of freedom, obstacles, and success criteria.
2. Choose a planning family (grid/graph search, PRM, RRT or variant, trajectory optimization) and why it fits the space.
3. Name safety and completeness limits, and what must be checked in simulation or on hardware later.
4. Do not claim a trajectory was executed.

## Output
Planner choice, assumptions, and safety checks still required.
