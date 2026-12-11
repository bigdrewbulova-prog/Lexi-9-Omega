# PCM-Ω1A NSF-Style Project Pitch Outline

This is an internal drafting outline, not a submitted NSF application.

## 1. Technical innovation

PCM-Ω1A proposes a persistent AI-compute architecture in which a deterministic FPGA controller manages host-visible memory tiers under explicit authorization and evidence rules.

The near-term prototype uses conventional volatile/storage media to emulate the persistent tier while validating:

- PCIe host integration;
- memory-window control;
- deterministic authorization;
- reboot/recovery metadata;
- Linux driver behavior;
- AI workload migration policies.

The long-term research direction is integration with packaged phase-change-memory or other persistent-memory technology after the controller architecture is validated.

## 2. Technical risk

Major unresolved technical questions include:

- whether the FPGA/PCIe control architecture meets usable latency and reliability targets;
- whether persistent-memory emulation produces meaningful restart/recovery advantages for local AI workloads;
- whether memory-tier migration can be performed without unacceptable overhead;
- how to implement production-grade authorization and anti-replay controls;
- how future PCM endurance, drift and thermal constraints affect system architecture.

These risks are appropriate R&D questions and must not be represented as solved.

## 3. Phase I technical objective

Build and validate a hardware-backed FPGA prototype that:

1. enumerates over PCIe;
2. exposes a verified control BAR;
3. supports a fail-closed Linux driver;
4. implements persistent-memory emulation;
5. records reproducible evidence for integrity, recovery, telemetry and access control;
6. measures recovery time and workload behavior against a conventional reload baseline.

## 4. Commercial opportunity

Initial customer hypotheses:

- local/private AI systems that need fast recovery and persistent model state;
- industrial/edge AI systems requiring deterministic local control;
- research platforms for persistent-memory and compute-in-memory experimentation;
- secure AI appliances where privileged hardware operations must be auditable.

These are hypotheses until customer discovery validates demand, willingness to pay and integration requirements.

## 5. Competitive distinction

The proposed differentiator is not merely nonvolatile memory.

It is the combination of:

- persistent memory-tier orchestration;
- deterministic authorization boundaries;
- evidence-producing execution;
- local-first AI integration;
- a hardware/software path from FPGA emulation to future PCM.

## 6. Phase I evidence deliverables

- reproducible FPGA build receipts;
- PCIe enumeration records;
- Linux driver test logs;
- persistent-state/restart measurements;
- integrity/error-injection results;
- telemetry captures;
- access-control receipts;
- benchmark report;
- updated commercialization/customer-discovery evidence.

## 7. Current readiness

Current repository evidence supports software/RTL readiness through the KCU105 source target and CI.

Physical FPGA synthesis, bitstream generation and on-board enumeration remain the next verification boundary.
