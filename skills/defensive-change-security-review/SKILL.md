---
name: defensive-change-security-review
description: "Use when reviewing pending changes, a branch, or a pull request for security defects in code the user maintains — not when the user asks for exploits, attack procedures, or unauthorized access."
triggers:
  - "defensive security review"
  - "review our change for security"
  - "security review of a pr"
---
# Defensive change security review

Review the user's own pending change for security defects. Do not provide exploits, attack procedures, or help with unauthorized access.

## Out of scope
Requests to break into systems, write exploits, or bypass access you do not maintain.

## Steps
1. Scope the change and trust boundaries (inputs, auth, data stores, secrets, external calls).
2. Look for injection, authz gaps, secret leakage, unsafe deserialization, path traversal, and dangerous defaults in the changed surface.
3. Report issues with impact, where in the change they sit, and a defensive fix direction — not a weaponized proof of concept.
4. Note unreviewed areas.

## Output
Scope, findings, recommended defenses, and residual risk.
