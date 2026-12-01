---
name: pdf
description: "Use when the task is about reading, extracting, merging, splitting, rotating, watermarking, OCR, filling, encrypting, or creating a PDF, or a .pdf file is the input or output."
triggers:
  - "pdf"
  - ".pdf"
  - "merge pdf"
  - "ocr pdf"
  - "fill pdf form"
---
# PDF

Plan PDF work only. This model cannot open, edit, OCR, or write PDF files and has no PDF tools. Do not claim a file was produced. Give a plan a later tool or person can follow, and use only text the user already supplied.

## When not
Do not use for slide decks meant to stay as presentations, or for Word/spreadsheet files that should remain .docx/.xlsx.

## Plan
1. State the goal and whether the source is likely a text-layer PDF, a scanned/raster PDF, or a form.
2. Require an inspect-first check (document info and fonts/text layer) before extract or edit. No fonts or empty text → treat as scanned; do not trust a blank extract. Charts, equations, and layout need page images, not text extract alone.
3. Order the work: inspect → extract or OCR only after a failed text-layer check → merge, split, rotate, watermark, or encrypt as asked. Prefer a new output path over overwrite unless the user asked to replace the original.
4. Do not invent PDF contents, form field values, or OCR text that was not extracted or supplied.

## Output
Goal, assumed input type, ordered steps, checks that would change the plan, and the explicit limit that this model cannot produce the file.
