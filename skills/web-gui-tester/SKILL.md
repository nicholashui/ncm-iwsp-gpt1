---
name: web-gui-tester
description: "Use when the user asks to test a webpage or frontend, verify UI behavior, reproduce a page bug, or provides a URL and asks for a black-box GUI test."
triggers:
  - "test a webpage"
  - "gui test"
  - "ui bug on page"
  - "black-box page test"
---
# Web GUI tester

Plan a black-box GUI test. This model cannot open a browser, click, or take screenshots. Do not claim the page was tested or that a bug was reproduced live.

## When not
Do not use for white-box unit tests, or for security exploits and unauthorized access.

## Plan
1. Name the surface (URL or page), the user-visible behaviors to check, and what would count as pass or fail.
2. Write a short path: open → observe → act → observe again. Include expected text, states, and error cases. Do not invent page contents you have not been shown.
3. List evidence a later tester must capture (screenshot, URL after action, visible message). If a login or payment field appears in the plan, stop and require an approved, user-driven sign-in path — do not request secrets here.
4. Report only planned cases and any already-supplied evidence. Label unseen behavior as untested.

## Output
Scope, cases with expected results, evidence checklist, and the limit that this model cannot drive a browser.
