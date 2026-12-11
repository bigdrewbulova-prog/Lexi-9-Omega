# PCM-Ω1A Funding Readiness — EVT-4

Status: planning / funding-readiness phase  
Parent engineering gate: EVT-3 KCU105 source target  
Verified software/RTL CI: green on GitHub runs #26 and #27  
Physical FPGA evidence: not yet completed

## Purpose

Convert PCM-Ω1A from an engineering prototype into a fundable development program with explicit milestones, evidence gates, budget ranges, and non-dilutive/crowdfunding paths.

## Current verified position

Verified in repository/CI:

- controller state model;
- deterministic authorization model;
- register RTL;
- normalized PCIe endpoint RTL;
- AXI4-Lite control bridge;
- Linux UAPI/userspace utility;
- Linux PCI probe module build;
- KCU105 target manifest;
- KCU105 source-level integration plan;
- GitHub CI success for controller, RTL, Linux, and target-manifest checks.

Not yet verified:

- Vivado synthesis/implementation;
- timing closure;
- generated bitstream;
- physical KCU105 programming;
- PCIe enumeration on a real host;
- Linux probe against real FPGA hardware;
- real PCM persistence;
- physical ECC or telemetry accuracy;
- accelerator access to persistent memory.

## Funding thesis

PCM-Ω1A should be presented as a staged R&D program for a persistent AI-compute architecture, not as a finished next-generation computer.

The development thesis is:

1. prove a deterministic host/controller contract;
2. prove FPGA PCIe enumeration and Linux integration;
3. prove persistent-memory emulation under controlled policies;
4. integrate packaged persistent-memory hardware when available;
5. evaluate future compute-in-memory acceleration.

## Funding ladder

### Track A — no/low-cost validation

Goal: reduce technical and commercial uncertainty before buying expensive FPGA hardware.

Actions:

- use existing HP workstation as the intended PCIe host;
- run Vivado preflight on a supported x86-64 Windows/Linux machine;
- use Innovate Springfield / SBDC advising for business planning and capital strategy;
- pursue university/lab access or equipment borrowing before purchasing a KCU105;
- collect customer-discovery evidence around local AI, persistent model state, and deterministic hardware control.

### Track B — first hardware validation round

Planning target: **$15,000–$25,000**.

This is an internal planning estimate, not a vendor quote.

Use of funds:

- FPGA development hardware or equivalent lab access;
- PCIe-capable Linux test workstation upgrades if required;
- ESD-safe bench equipment and measurement accessories;
- storage/memory modules and prototype interconnects;
- PCB/interposer prototype work after FPGA validation;
- software/tooling and test infrastructure;
- legal/IP/accounting/commercialization support;
- contingency for replacement hardware and fabrication iterations.

Success criterion:

A real FPGA endpoint enumerates, BAR0 is visible, the Linux driver probes READY, telemetry is readable, and privileged operations remain fail-closed.

### Track C — non-dilutive R&D

Primary target: NSF SBIR/STTR.

Current NSF program material states:

- Phase I: up to $305,000 for prototype/proof-of-concept R&D;
- Phase II: up to $1,250,000 for continued R&D after a Phase I award;
- additional supplements may be available.

Program:
https://seedfund.nsf.gov/our-program/

Recommended technical framing:

> A deterministic persistent-memory control architecture for local AI systems that combines FPGA-based memory-tier orchestration, verifiable privileged-operation gating, Linux host integration, and a migration path toward phase-change-memory acceleration.

Do not claim real PCM performance until physical PCM hardware has been tested.

### Track D — Illinois leverage

Illinois DCEO currently lists an SBIR/STTR Match Program with an application deadline of June 30, 2027.

Current opportunities:
https://dceo.illinois.gov/aboutdceo/grantopportunities/grants.html

This path becomes relevant after securing a qualifying federal SBIR/STTR award.

### Track E — Springfield commercialization support

Innovate Springfield is the University of Illinois Springfield business incubator and now hosts an Illinois SBDC office.

Relevant support includes:

- no-cost confidential small-business advising through the SBDC;
- business planning;
- capital acquisition guidance;
- customer and marketing development;
- incubation, mentorship, workshops and pitch events.

Sources:
https://www.uis.edu/innovation/
https://www.uis.edu/news/illinois-small-business-development-center-and-innovate-springfield-expand-entrepreneur-support

### Track F — crowdfunding

Crowdfunding should begin only after a demonstrable prototype exists.

Kickstarter's current Design & Technology rules require prototype demonstrations to reflect actual functionality and require undeveloped hardware/software dependencies to be disclosed.

Rules:
https://www.kickstarter.com/rules

Current U.S. Kickstarter fee structure:
- 5% platform fee;
- payment processing generally 3% + $0.30 per pledge, with special micropledge pricing.

Fees:
https://www.kickstarter.com/help/fees?lang=en

Current Indiegogo fee structure:
- 5% platform fee;
- 3% + $0.20 payment processing per transaction.

Fees:
https://help.indiegogo.com/article/596-fees

Do not spend heavily on paid ads before a real prototype, credible video evidence, a waitlist, and a defined bill of materials exist.

## Evidence-first campaign rule

Every public claim should be labeled as one of:

- VERIFIED — backed by a reproducible test/receipt;
- IMPLEMENTED / NOT PHYSICALLY VERIFIED — source exists but hardware proof is pending;
- PROPOSED — design target;
- RESEARCH DIRECTION — speculative or longer-term.

## Immediate funding milestone

The first fundable package should ask for enough to cross one concrete boundary:

**EVT-3 physical FPGA validation → EVT-4 persistent-memory emulation on hardware.**

The pitch should explain exactly what funding buys and what evidence the backer/grant reviewer will receive when that gate is complete.
