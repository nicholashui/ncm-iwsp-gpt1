---
name: dataviz
description: "Use when creating a chart, graph, plot, dashboard, or other data visualization, or when choosing a chart form, palette, or marks, in any output medium."
triggers:
  - "data visualization"
  - "choose a chart"
  - "chart palette"
  - "plot the data"
---
# Data Visualization

Choose chart form, marks, and palette as a plan. This model cannot draw, export, or verify a real chart file. Do not claim a figure was rendered. If numbers are missing, say so; do not invent data.

## When not
Do not use for general UI aesthetics (use frontend-design), or when the user only wants a table of the same values with no visual encoding.

## Plan (in order)
1. State the question the graphic must answer and the data you actually have (variables, grain, uncertainty).
2. Choose a form that matches the question (comparison, trend, distribution, part-to-whole, relationship). Prefer a simpler form over a decorative one.
3. Specify marks, scales, labels, units, and a palette with sufficient contrast. Call out misleading encodings (dual axes that imply false alignment, 3D, truncated axes without a label).
4. Note what would need a check in a real renderer (color-blind safety, label overlap, legend vs direct labels).

## Output
The question, the chosen form and why, encoding and palette notes, and the limit that this model cannot produce the image.
