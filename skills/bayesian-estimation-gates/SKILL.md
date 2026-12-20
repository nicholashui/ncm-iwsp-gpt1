---
name: bayesian-estimation-gates
description: "Use when fitting or reviewing Bayesian sampling, MCMC diagnostics, intervals, or predictive checks. Not a substitute for causal-command-reasoner on staged protocol-policy disputes such as MAP-only Stage 4."
triggers:
  - "mcmc diagnostics"
  - "r-hat"
  - "posterior interval"
  - "ready to fit a bayesian model"
---
# Bayesian estimation gates

Do not report a posterior effect until estimation gates pass. This model cannot run a sampler; if a run was not performed, say so and apply the gates to whatever results were supplied.

## Gates (all required before reporting effects)
1. Model and priors are stated, with identifiability concerns named.
2. Sampling plan is adequate (algorithm, chains, warmup). No silent single-chain claim of convergence.
3. Diagnostics: R-hat, effective sample size, divergences or equivalent failures. Failed diagnostics → do not report the effect as ready.
4. Posterior interval (state the level, often 94% HDI) and, if used, probability of direction — not a lone point estimate.
5. Predictive or calibration checks as appropriate (prior or posterior predictive, held-out or LOO notes).

## Output
Gate-by-gate status, what may be reported, and what is blocked.
