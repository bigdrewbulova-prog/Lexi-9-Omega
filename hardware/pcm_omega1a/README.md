# PCM-Ω1A Hardware Bring-Up — EVT-1

Tracking: Linear LEX-12 / GitHub Issue #1

This directory translates the PCM-Ω1A software-visible controller contract into a vendor-neutral RTL boundary suitable for FPGA prototyping.

## Contents

- `rtl/pcm_omega1a_regs.sv` — control/status, mode, telemetry, ECC counters, journal sequence, and authenticated-mailbox grant boundary.
- `rtl/pcm_omega1a_bank_decoder.sv` — four 256 MiB host-visible PCM windows and mode-based access policy.
- `rtl/pcm_omega1a_top.sv` — integration shell for a future PCIe/CXL vendor wrapper.
- `tb/pcm_omega1a_tb.sv` — deterministic SystemVerilog acceptance testbench.
- `linux/pcm_omega1a_uapi.h` — proposed Linux userspace ABI for a future kernel driver.

## Address windows

| Bank | Base | Size | Role |
| --- | ---: | ---: | --- |
| A | `0x1000_0000` | 256 MiB | system / VM state |
| B | `0x2000_0000` | 256 MiB | AI weights |
| C | `0x3000_0000` | 256 MiB | vector memory |
| D | `0x4000_0000` | 256 MiB | experimental compute-memory |

## Access policy

- SAFE: no bank windows allowed.
- PERSISTENT: A and C.
- AI: A, B, and C.
- OMEGA: A, B, C, and D.

The decoder still reports a bank hit when a window exists but access is denied. A future PCIe wrapper should convert `host_window_allowed_o == 0` into a rejected/unsupported transaction rather than forwarding it to memory.

## RTL simulation

With Icarus Verilog installed:

```bash
iverilog -g2012 -Wall \
  -s pcm_omega1a_tb \
  -o /tmp/pcm_omega1a_tb \
  hardware/pcm_omega1a/rtl/pcm_omega1a_bank_decoder.sv \
  hardware/pcm_omega1a/rtl/pcm_omega1a_regs.sv \
  hardware/pcm_omega1a/rtl/pcm_omega1a_top.sv \
  hardware/pcm_omega1a/tb/pcm_omega1a_tb.sv

vvp /tmp/pcm_omega1a_tb
```

Expected final line:

```text
PCM_OMEGA1A_TB PASS
```

GitHub Actions performs this simulation independently.

## Security boundary

The RTL does **not** implement production cryptography. `auth_valid_i` and `auth_action_i` represent a grant from a future authenticated mailbox/security block. Privileged mode changes and error injection fail when the appropriate grant is absent.

Production hardware must bind grants to principal, action, controller identity, firmware identity, arguments/range, and a non-replayable operation occurrence.

## Linux boundary

`linux/pcm_omega1a_uapi.h` defines a proposed ABI only. There is no kernel driver in EVT-1 yet. The next host-side slice is a minimal PCI device driver that:

1. enumerates a prototype PCIe endpoint;
2. maps the control BAR;
3. exposes read-only information and telemetry;
4. requires an approved handle for privileged mode/map requests;
5. never maps denied bank windows into userspace.

## Truth boundary

EVT-1 can validate register-transfer logic and the intended Linux ABI contract.

It does **not** prove:

- physical FPGA synthesis/timing closure;
- PCIe or CXL electrical/link interoperability;
- real phase-change-memory behavior;
- physical ECC correction;
- thermal or power-sensor accuracy;
- production cryptographic mailbox behavior;
- persistence across actual board power loss;
- GPU/NPU access to persistent memory.

Those remain PCM-Ω1A-G1 hardware evidence requirements.
