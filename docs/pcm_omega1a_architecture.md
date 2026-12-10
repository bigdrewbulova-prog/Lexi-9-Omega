# LEXI.PHYS PCM-Ω1A — Architecture Prototype

Status: EVT-0 / Gate PCM-Ω1A-G1 open
Linear: LEX-11

## Objective

Validate the persistent-memory architecture for the Lexi.PHYS next-generation computer before committing to a custom 16-layer motherboard or custom PCM silicon.

## Prototype topology

```text
CPU / SoC
├── DDR5 working memory
├── PCIe/CXL-capable fabric
│   └── FPGA memory controller
│       ├── PCM-A — OS / VM state
│       ├── PCM-B — AI weights
│       ├── PCM-C — vector memory
│       └── PCM-D — experimental compute-memory region
├── NVMe backing store
├── GPU / NPU accelerator
└── BMC + security controller
```

## Operating states

- SAFE — persistent tier disabled; DDR + NVMe only.
- PERSISTENT — selected objects mapped into the persistent tier.
- AI — model weights, embeddings, and approved state migrate between DDR and the persistent tier.
- Ω EXPERIMENTAL — PCM-D reserved for future compute-in-memory research.

## Prototype implementation

Use an existing x86-64 or ARM64 host platform with DDR5, an FPGA-based PCIe/CXL-capable controller, and DRAM/NVMe-backed persistent-memory emulation until packaged PCM hardware is available.

The first prototype must validate the architecture rather than claim native PCM performance.

## Memory-controller responsibilities

1. Host enumeration and address-window configuration.
2. Persistent-region mapping.
3. ECC / integrity pipeline and error-injection hooks.
4. Metadata journaling and recovery.
5. DDR ↔ persistent-tier migration policy.
6. Temperature, voltage, current, and link telemetry.
7. Signed firmware verification.
8. Deterministic privileged-operation authorization.

## Security boundary

No AI model may grant itself access to controller configuration, persistent-memory mappings, firmware updates, or gate-signing authority.

Every privileged operation must produce a signed receipt bound to:

- principal / approving identity
- immutable operation occurrence
- arguments and address range
- allowed tool / capability set
- controller and firmware identity/hash
- target memory bank
- local/cloud execution context when applicable

Replay or restart must never broaden a prior approval.

## Gate PCM-Ω1A-G1

- [ ] FPGA enumerates correctly
- [ ] Persistent region exposed to Linux
- [ ] Read/write integrity test passes
- [ ] ECC/error-injection test passes
- [ ] Reboot persistence passes
- [ ] Thermal and power telemetry works
- [ ] Security controller verifies firmware
- [ ] GPU/AI workload can access an approved persistent region

## Definition of done

Gate PCM-Ω1A-G1 may be signed only when architecture, persistence, security, thermal, and data-integrity validation pass on physical hardware or a documented FPGA prototype. Simulation alone is not sufficient.

## Next implementation slice

Build the FPGA memory-controller specification:

- PCIe/CXL-facing endpoint abstraction
- host-visible BAR/address map
- four logical PCM-bank windows
- persistence metadata journal
- ECC/error injection path
- telemetry register block
- secure control mailbox
- test harness for reboot-persistence and access-control checks
