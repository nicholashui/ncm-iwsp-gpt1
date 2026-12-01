---
name: docx
description: "Use when the task is about creating, reading, editing, commenting on, or converting a Word document, or a .docx or .dotx file is the input or output."
triggers:
  - "docx"
  - ".docx"
  - "word document"
  - "word file"
  - ".dotx"
---
# DOCX

Plan Word document work only. This model cannot create, edit, or convert .docx files and has no document tools. Do not claim a file was written. Output a plan and any wording the user supplied.

## When not
Do not use for PDFs, spreadsheets, or slide decks that should stay in those formats.

## Plan
1. State whether the job is create, edit, comment, or convert, and what the user must still have at the end (body text, comments, tracked changes, styles).
2. For a new document: outline heading structure, styles, and any comments or revision marks before listing assembly steps.
3. For an existing document: plan a read-then-edit path that preserves unseen XML/formatting; do not recommend pretty-printing or rewriting the whole file if a surgical edit is enough.
4. Plan a visual check (export or preview) before treating the work as done. Do not invent document text the user did not supply.

## Output
Goal, structure or edit list, verification steps, and the explicit limit that this model cannot produce the .docx file.
