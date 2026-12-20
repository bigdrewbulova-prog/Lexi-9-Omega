# Lexi-9-OMEGA: Evidence-Guided Engineering Agent

Aurelian Systems / Andrew Q. Westrum. Adapted from Google's Apache-2.0 plan-verify starter, upstream kit snapshot `5cf736f8b6e6f28eea71cae52de0c3bedaa88fa2`; recovered harness parent `cbe8274b2c907322ee6aed95ddf324b50e78b9fc` (not the unavailable December 8 commit).

**Candidate, not a finished contest entry.** No official dev tasks or cloud model requests were run for this revision. Do not submit until the official checks and generated artifacts pass.

## Design

One declared model, three stages: planner, worker, reviewer. The worker uses the PLE task bridge for shell, file and task-local MCP calls. Planner/reviewer can list and read task files with fixed commands and convert compatible units, but cannot directly write or execute arbitrary shell code. This makes review less powerful for complex binary/engineering outputs; inability to verify must be reported. The review is another model conversation, not an independent professional or deterministic PLE grader.

The task-specific output is produced in the evaluator's task container. `engineering_checks.py` implements bounded Decimal-based unit conversion, including squared and cubed lengths. The harness does not access dev-set graders or reference artifacts. Logs use fixed progress messages and exception class names, not task content. The supplied bridge retains upstream protocol behavior; evaluator-managed trajectories are not a harness persistence mechanism. No external telemetry.

`submission.yaml` declares `google-cloud/claude-opus-5-5`. Credentials are supplied by the evaluator or by the local proxy environment. Ollama can be used for separate non-submission development runs, never to manufacture the required sponsored-model artifacts.

## Validation

`python test_regressions.py` runs offline tests. If OpenAI SDK import is unavailable, it explicitly uses a stub only for tests; production `serve.py` still requires the pinned SDK. The synthetic loopback test checks actual file bytes and protocol framing using a scripted handler, not an AI response. Run the official kit's validate, build, check, eval, artifacts, and final readiness check on the same committed harness.

Review the official requirements at https://ple-bench.com/competition/agents and the upstream repository at https://github.com/google-research/ple before running. Keep credentials and evidence logs outside this repository. Never manually edit `artifacts/`. No physical engineering certification or measured PLE score is claimed.
