---
name: computer-vision-algorithms
description: "Use for classical or algorithmic computer vision: recognition pipelines, feature matching, geometric estimation, or tracking — not for training a new large vision model from scratch."
triggers:
  - "classical computer vision"
  - "feature matching"
  - "vision pipeline"
  - "geometric estimation"
---
# Computer vision algorithms

Plan a classical vision pipeline from the task and the data you actually have. This model cannot run detectors or label images it has not been shown.

## Steps
1. State the task (detect, match, track, measure) and imaging conditions (noise, motion, calibration).
2. Sketch a pipeline: preprocess, features or regions, matching or estimation, and verification.
3. Name failure modes (lighting, occlusion, repeated texture, calibration error).
4. Do not invent measurements from unseen images.

## Output
Pipeline, assumptions, and failure modes.
