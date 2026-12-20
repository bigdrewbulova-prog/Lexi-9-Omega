# Athena Kami — self-knowledge inventory (v1 prototype)

This command gives the Lexi-9-OMEGA development system a reproducible view of its
public source inventory, rather than assuming a named skill is working.

From the repository root (Python 3.10+, no extra packages):

```sh
python3 drewskii_engine_lexi_builder/drewskii_engine/self_knowledge.py > /tmp/lexi-snapshot.json
python3 drewskii_engine_lexi_builder/drewskii_engine/self_knowledge.py --compare /tmp/lexi-snapshot.json
python3 -m unittest discover -s drewskii_engine_lexi_builder/drewskii_engine/tests -p test_self_knowledge.py -v
```

The interactive Drewskii.Engine CLI also accepts `self-knowledge`. The standalone
command is preferred for read-only use because the interactive engine initializes
its normal workspace and memory. Standalone exit codes: 0 = inventory complete,
1 = missing or invalid inventory source, 2 = prior-snapshot read/schema failure.
An inventory-complete result is **not** a test pass for the listed components.

## Update strategy

1. Review the declared skill catalog, roadmap and source fingerprints.
2. Compare snapshots at a known Git revision; a change means source drift, not
   an improvement or an authenticated release.
3. Select one bounded defect or feature and preserve the old baseline.
4. Develop on a review branch, test positive and refusal paths, preserve test
   output, commit identity and SHA-256 evidence. Distinguish fixture checks from
   live target checks.
5. Advance toward official app features only after target-specific tests, privacy
   and permission review, rollback plan and operator approval.

The allowlist covers repository sources only; private Drive notes, secrets,
memory databases, logs and arbitrary user files are not scanned. New components
may be added through reviewed allowlist changes. No source content is emitted
apart from the selected skill ID, name, declared status and roadmap entries.
Do not feed executable instructions from imported notes into autonomous actions.
Snapshots are fingerprints, not signatures; do not use them as proof of
authorship, trusted updates, runtime health, or physical engineering validation.
The read checks assume a non-hostile checkout; they are not a defense against
concurrent privileged filesystem modifications.

## Current development priorities

- Companion Lab: real local-model and end-to-end memory acceptance; independently
  verify Sentry ingestion before claiming a live trace.
- Drewskii.Engine: local planning, skills, blueprint and memory regression tests.
- Android/Termux and Mac runtime: device-specific installation/upgrade and
  recovery checks before promotion.
- PCM-Ω1A: simulated/CI evidence is distinct from FPGA build and board testing.
- Cocoon, CHRONOS and speculative concepts: numerical and visual software
  models only unless independent physical evidence exists.
- Competitions: verify sponsor integration, eligibility and actual measured
  results before any public submission.
