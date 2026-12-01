---
name: xlsx
description: "Use when a spreadsheet is the primary input or output — creating, reading, editing, fixing, charting, or converting .xlsx, .xlsm, .csv, or .tsv files, or cleaning tabular data into a spreadsheet."
triggers:
  - "xlsx"
  - "spreadsheet"
  - "excel file"
  - ".csv table"
  - ".xlsx"
---
# XLSX

Plan spreadsheet work only. This model cannot create, recalculate, or write workbook files and has no spreadsheet tools. Do not claim a file was written or that formulas were recalculated.

## When not
Do not use for Word documents, PDFs, or slide decks as the primary artifact.

## Plan
1. State the grid: sheets, header row, types, and whether formulas must remain live.
2. Prefer formulas over precomputed values when the user will change inputs. Warn that un-recalculated formula results are stale.
3. Call out formula pitfalls: dates, percentages, mixed types, and volatile functions. After any formula change, the plan must include a full recalculation step in a real spreadsheet app, then a check of values.
4. Do not invent numbers, cross-sheet links, or chart data the user did not supply. Prefer a new output file over overwrite unless asked.

## Output
Sheet plan, formula/value decisions, recalculation and check steps, and the explicit limit that this model cannot produce or recalculate the file.
