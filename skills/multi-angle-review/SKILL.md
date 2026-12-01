---
name: multi-angle-review
description: "Use when reviewing a diff, pull request, analysis report, or plan for correctness, and a single linear read-through is likely to miss removed behavior or cross-cutting effects."
triggers:
  - "review a diff"
  - "pull request review"
  - "review the plan for correctness"
  - "missed side effects in a review"
---
# Multi-angle review

Review from more than one angle so a linear read does not miss removed behavior or cross-cutting effects.

## When not
A typo-only glance the user asked to keep short. Generating exploit steps.

## Angles
1. Intent: does the change do what the request asked, and only that?
2. Removals: what behavior, checks, or cases disappeared?
3. Boundaries: errors, empty inputs, permissions, concurrency, and rollback.
4. Cross-cutting: callers, data, configs, or reports outside the diff.
5. Evidence: what was actually run or observed versus only asserted.

## Output
Findings by angle, severity, and what remains unreviewed.
