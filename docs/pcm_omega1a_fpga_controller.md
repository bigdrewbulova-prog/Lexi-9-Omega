# PCM-Ω1A FPGA Controller Specification — EVT-0

Linear: LEX-11  
Parent architecture: `docs/pcm_omega1a_architecture.md`

## Purpose

This specification defines the software-visible contract for the first PCM-Ω1A FPGA controller prototype. It is a deterministic model for architecture validation and does **not** claim native CXL hardware, real PCM timing, or fabricated FPGA behavior.

## Host-visible memory windows

| Bank | Base | Size | Intended role |
| --- | ---: | ---: | --- |
| PCM-A | `0x1000_0000` | 256 MiB | system / VM state |
| PCM-B | `0x2000_0000` | 256 MiB | AI weights |
| PCM-C | `0x3000_0000` | 256 MiB | vector memory |
| PCM-D | `0x4000_0000` | 256 MiB | experimental compute-memory |

The address map is provisional and intended for simulation, BAR planning, and FPGA register-transfer design.

## Operating policy

| Mode | Accessible banks |
| --- | --- |
| SAFE | none |
| PERSISTENT | A, C |
| AI | A, B, C |
| OMEGA | A, B, C, D |

Switching to SAFE clears active mappings in the model.

## Register block

| Offset | Register | Meaning |
| ---: | --- | --- |
| `0x0000` | CONTROL | future hardware control word |
| `0x0004` | STATUS | controller-ready status |
| `0x0008` | MODE | SAFE/PERSISTENT/AI/OMEGA mode index |
| `0x0010` | ERROR_INJECT | future hardware error-injection command |
| `0x0014` | ECC_CORRECTABLE | correctable-event counter |
| `0x0018` | ECC_UNCORRECTABLE | uncorrectable-event counter |
| `0x0020` | TEMP_MILLIC | temperature in milli-degrees Celsius |
| `0x0024` | VOLTAGE_MV | voltage in millivolts |
| `0x0028` | CURRENT_MA | current in milliamps |
| `0x0030` | JOURNAL_SEQ | latest committed journal sequence |
| `0x0040` | MAILBOX_COMMAND | future secure mailbox command |
| `0x0044` | MAILBOX_STATUS | future secure mailbox status |

## Secure control mailbox

Privileged operations require a signed approval receipt bound to principal, unique operation ID, requested action, target bank, controller identity, and firmware identity/hash.

The EVT-0 software model uses HMAC-SHA-256 so tests can verify tamper rejection deterministically. This is a development mechanism, not the production key-management design.

## Persistence journal

Each accepted mode change, map, unmap, or error-injection action creates an ordered committed journal entry. A snapshot contains controller identity, firmware identity, operating mode, mappings, journal, telemetry, and ECC counters.

Restore is rejected if controller or firmware identity differs from the snapshot. This models the requirement that a reboot or replay cannot silently broaden a previous approval.

## Acceptance coverage implemented

1. SAFE exposes no PCM banks.
2. A valid signed receipt can enter PERSISTENT mode and map PCM-A.
3. PERSISTENT mode blocks PCM-D.
4. AI mode permits PCM-B; OMEGA permits PCM-D.
5. Tampered authorization receipts are rejected.
6. Snapshot/restore preserves mappings, telemetry, ECC counters, and journal sequence.
7. Restore rejects controller identity mismatch.

## Truth boundary

These tests validate the **software contract and state machine only**. They do not satisfy the hardware portions of gate PCM-Ω1A-G1. FPGA enumeration, Linux memory exposure, physical ECC, real thermal/power telemetry, firmware signature verification on hardware, and GPU access remain unverified until executed on a physical or documented FPGA prototype.

## Next hardware slice

Translate this contract into RTL/FPGA blocks:

- PCIe endpoint and BAR decoder
- bank-window address decoder
- control/status register file
- journal metadata BRAM/NVRAM interface
- ECC wrapper and injected-fault path
- sensor/telemetry bus bridge
- authenticated mailbox front end
- host driver shim for Linux enumeration and mapping tests
