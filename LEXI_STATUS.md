# Lexi PLE experiment — preliminary, not a competition submission

This is an adaptation of Google's `sample_submissions/plan-verify` at upstream
commit `5cf736f8b6e6f28eea71cae52de0c3bedaa88fa2`, licensed Apache-2.0.
The only behavioral changes add planning guidance for sources, assumptions,
units and constraints, and ask the worker to report limitations and not invent
evidence. The existing agent loop, tools and protocol remain upstream code.
It is not an integration of Lexi.PHYS or AEGIS and records no AEGIS receipts.

No PLE development tasks were run in this environment. There are no measured
scores, cost plots, failure breakdowns, or completed competition artifacts.
Local validation on 2026-12-08: Python compilation succeeded and four simulated
dispatch unit tests passed. `python -m kit check` passed the submission.yaml
configuration stage, then failed because MODEL_PROXY_URL and MODEL_PROXY_KEY
were not configured. Docker was unavailable; no official runtime or task was run.
The included model is a proposed Stage 2 configuration, not an observed result.
An unrestricted `bash` tool is available to all roles: prompt instructions
alone do not enforce read-only behavior for planner or verifier.

For the actual task runs follow https://github.com/google-research/ple and the
competition guide. Review the gated dataset terms and secure access first. Run
the official kit checks and benchmark; compare baseline to this variant across
at least two models. Generate plots only from recorded genuine measurements.
Do not expose credentials in artifacts or Git commits. Verify current Kaggle
rules before submission. Cloud API use can incur charges.
