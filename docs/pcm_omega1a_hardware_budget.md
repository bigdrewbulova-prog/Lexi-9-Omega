# PCM-Ω1A Hardware Validation Budget — Planning Estimate

This is a planning model, not a quotation or purchase authorization.

## Baseline target

Recommended first validation round: **$15,000–$25,000**

## Budget bands

| Category | Low | High | Notes |
| --- | ---: | ---: | --- |
| FPGA board / lab access | $1,500 | $7,500 | Buy, used equipment, alternate board, or lab-access cost |
| Host/workstation upgrades | $0 | $2,000 | Existing HP workstation preferred if PCIe/PSU/OS are adequate |
| Bench/ESD/test accessories | $500 | $1,500 | ESD protection, cables, adapters, measurement accessories |
| Memory/storage/prototype modules | $500 | $2,000 | NVMe/DRAM and prototype persistent-memory emulation components |
| PCB/interposer prototype reserve | $1,500 | $4,000 | Only after FPGA validation |
| Software/tooling/test infrastructure | $0 | $2,000 | Prefer free/evaluation/academic access where legitimate |
| Legal/IP/accounting/commercialization | $1,000 | $3,000 | Entity, IP strategy, contracts, bookkeeping, grant support |
| Demo/campaign production | $500 | $1,500 | Only after real prototype evidence exists |
| Contingency/replacement reserve | $1,500 | $3,000 | Development hardware failures and iteration |

The line-item ranges intentionally overlap with the round target. The exact allocation should be frozen only after obtaining current quotes and confirming what equipment/lab access is already available.

## Purchase gates

### Gate P0 — spend nothing on FPGA hardware

Required first:

- EVT-3 CI green;
- Vivado preflight runnable on a supported machine;
- confirmed physical PCIe host;
- target board decision.

### Gate P1 — FPGA access

Acquire or borrow a board only when:

- the target part and toolchain are confirmed;
- the bitstream integration path is documented;
- the host has a compatible PCIe slot and power arrangement;
- the experiment has an evidence-capture procedure.

### Gate P2 — custom PCB spending

No custom PCM motherboard/interposer spending until:

- FPGA endpoint enumerates;
- Linux BAR0 probe passes;
- reboot/recovery behavior is characterized;
- persistent-memory emulation works;
- architecture changes from FPGA testing are incorporated.

## Existing-device assignment

- HP workstation tower: preferred physical PCIe host.
- Alienware laptop: software/Linux development and remote control; not direct PCIe-card host unless a supported external PCIe chassis exists.
- Intel MacBook Air systems: repository/docs/lightweight tooling; not the intended current Vivado/PCIe hardware host.
- Android/Termux devices: source control, scripts and monitoring; not FPGA synthesis or direct PCIe-card testing.
