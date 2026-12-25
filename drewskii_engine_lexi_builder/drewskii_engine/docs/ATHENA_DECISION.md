# Athena Kami — bounded self-decision (development prototype)

Athena selects **one proposal** from a finite, documented list of safe development tasks. It uses source-inventory completeness and four caller-asserted evidence states: focused CI, parent PR review, NOVA consumer test, and independent security review. It cannot take actions.

## Decision ordering

1. Incomplete source inventory -> inspect/repair it.
2. Failed or unknown focused CI -> diagnose or run offline tests.
3. Blocked or missing parent PR review -> resolve or request review.
4. Failed or unknown NOVA consumer test -> diagnose or test the consumer.
5. Blocked or missing security review -> resolve or request review.
6. All flags passed/approved -> prepare a **human review packet**, never deploy.

The selection is deterministic, audit-friendly and fails closed on malformed input. The receipt contains only fixed task IDs, policy reasons, a source-drift fingerprint, asserted evidence states, and a digest. No arbitrary prompt or imported instruction is executed. The digest detects accidental receipt changes; it does not authenticate evidence or sign a release.

## Run locally

From the repository root:

```bash
python3 -m unittest discover -s drewskii_engine_lexi_builder/drewskii_engine/tests -p 'test_*knowledge*.py' -v
python3 drewskii_engine_lexi_builder/drewskii_engine/athena_decision.py --focused-ci passed
```

The second command reads the bounded public inventory and selects one next proposal. `--focused-ci passed` is a *caller assertion*, not independent proof. With an unreviewed PR, the predicted next proposal is `request_parent_review`. When running in CI, only set this flag after successful tests in the same job.

## Non-negotiable limits

- No network access, device actions, filesystem writes, self-modification, funding operations, surveillance, or production changes.
- No merge, signing, deployment, model replacement or rule rewriting.
- The decision receipt always reports `execution_authorized=false` and `release_authorized=false`.
- Unrecognized evidence values fail closed. Human review and signed production permits remain separate gates.
- Draft PR dependent on parent NOVA bridge PR #9 and self-knowledge PR #8. Acceptance of this prototype never constitutes approval of parent changes.

## Future development

Add separately signed, independently verified evidence receipts (commit, CI run, reviewer identity, test result) before considering even read-only automation that acts on decisions. Keep the decision engine incapable of approving its own policy or tests.
