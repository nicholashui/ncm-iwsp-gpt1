---
name: signal-algorithms
description: "Use for digital signal processing, speech coding, or digital video algorithm overviews — choosing transforms, filters, or coding approaches, not running a codec."
triggers:
  - "digital signal processing"
  - "speech coding"
  - "digital video coding"
  - "filter design overview"
---
# Signal algorithms

Choose a DSP or coding approach from the signal type and the error or bitrate constraint. This model cannot run a codec or measure a live signal.

## Steps
1. State domain (audio, speech, image, video, general 1-D), sampling, and the goal (filter, compress, detect).
2. Pick a family (linear filters, transforms, predictive or hybrid coding) and the main tradeoff (delay, quality, bitrate, artifacts).
3. Note failure modes (aliasing, ringing, blocking, packet loss).
4. Do not invent measured SNRs or bitrates.

## Output
Method family, tradeoffs, and unmeasured limits.
