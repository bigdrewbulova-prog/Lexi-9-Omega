# PCM-Ω1A Hardware Bring-Up — EVT-2

Tracking: Linear LEX-12 / GitHub Issue #1

EVT-2 extends the PCM-Ω1A software/RTL contract into the first host-enumeration layer: a vendor-neutral PCIe BAR bridge, a read-only Linux PCI probe driver, and a userspace telemetry/status reader.

## Contents

### RTL

- `rtl/pcm_omega1a_regs.sv` — control/status, mode, telemetry, ECC counters, journal sequence, and authenticated-mailbox grant boundary.
- `rtl/pcm_omega1a_bank_decoder.sv` — four 256 MiB host-visible PCM windows and mode-based access policy.
- `rtl/pcm_omega1a_top.sv` — controller core.
- `rtl/pcm_omega1a_pcie_endpoint.sv` — vendor-neutral normalized PCIe endpoint/BAR bridge.

### Testbenches

- `tb/pcm_omega1a_tb.sv` — controller/register acceptance testbench.
- `tb/pcm_omega1a_pcie_tb.sv` — BAR0/BAR2 transaction and deny-policy acceptance testbench.

### Linux

- `linux/pcm_omega1a_uapi.h` — shared kernel/userspace ABI.
- `linux/pcm_omega1a_pci.c` — read-only PCI probe driver.
- `linux/pcm_omega1a_ctl.c` — userspace status/telemetry reader.
- `linux/Makefile` — out-of-tree kernel-module build file.

## PCIe contract

The bridge intentionally uses a normalized request interface rather than vendor-specific PCIe hard-IP ports.

- BAR0: control/status register block.
- BAR2: PCM bank-window traffic.
- Unsupported BARs: rejected.
- Denied bank windows: rejected locally and never forwarded to the memory backend.

The next FPGA-specific wrapper can translate AMD/Xilinx, Intel/Altera, Lattice, or another PCIe hard-IP interface into this normalized request contract.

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

## Linux probe behavior

The EVT-2 PCI driver is intentionally fail-closed.

It currently:

1. enables PCI memory resources;
2. validates BAR0 exists and is large enough for the register map;
3. maps BAR0 only;
4. checks the controller READY bit;
5. registers a root-only misc device;
6. exposes read-only `GET_INFO` and `GET_TELEMETRY` ioctls;
7. returns `-EOPNOTSUPP` for privileged mode-change and bank-map requests;
8. leaves BAR2 completely unmapped from userspace.

The static PCI ID is deliberately `ffff:ffff`, which should not bind to production hardware. During controlled lab bring-up, either replace it with the assigned FPGA endpoint IDs or use Linux's dynamic PCI `new_id` mechanism after identifying the prototype board.

## Local validation completed

The Linux probe module was compiled successfully against a Linux 6.12 kernel-header tree.

The userspace ABI/control utility was compiled with:

```bash
gcc -std=c11 -Wall -Wextra -Werror \
  -Ihardware/pcm_omega1a/linux \
  hardware/pcm_omega1a/linux/pcm_omega1a_ctl.c \
  -o /tmp/pcm_omega1a_ctl
```

The current runtime did not have an HDL compiler installed, and outbound package installation was unavailable. RTL simulation is therefore a CI gate and is not claimed as a local pass.

## RTL simulation

Controller contract:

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

PCIe bridge contract:

```bash
iverilog -g2012 -Wall \
  -s pcm_omega1a_pcie_tb \
  -o /tmp/pcm_omega1a_pcie_tb \
  hardware/pcm_omega1a/rtl/pcm_omega1a_bank_decoder.sv \
  hardware/pcm_omega1a/rtl/pcm_omega1a_regs.sv \
  hardware/pcm_omega1a/rtl/pcm_omega1a_top.sv \
  hardware/pcm_omega1a/rtl/pcm_omega1a_pcie_endpoint.sv \
  hardware/pcm_omega1a/tb/pcm_omega1a_pcie_tb.sv

vvp /tmp/pcm_omega1a_pcie_tb
```

Expected final line:

```text
PCM_OMEGA1A_PCIE_TB PASS
```

## Kernel module build

Example:

```bash
KDIR=/path/to/linux-headers
make -C "$KDIR" M="$PWD/hardware/pcm_omega1a/linux" modules
```

Do not load the module against unrelated PCI devices. The driver is for controlled prototype bring-up only.

## Security boundary

The RTL does **not** implement production cryptography. `auth_valid_i` and `auth_action_i` represent a grant from a future authenticated mailbox/security block.

The Linux driver deliberately refuses privileged operations until approval-handle validation exists. No userspace caller can use EVT-2 to enable a PCM mode or map a PCM bank.

Production hardware must bind grants to principal, action, controller identity, firmware identity, arguments/range, and a non-replayable operation occurrence.

## Truth boundary

EVT-2 validates the source-level host/RTL contract and Linux probe buildability.

It does **not** prove:

- physical FPGA synthesis or timing closure;
- actual PCIe enumeration;
- PCIe/CXL electrical or protocol interoperability;
- real PCM persistence or endurance;
- physical ECC correction;
- sensor accuracy;
- production mailbox cryptography;
- persistence across board power loss;
- GPU/NPU access to persistent memory.

Those remain PCM-Ω1A-G1 hardware evidence requirements.

## Next phase

EVT-3 should select a concrete FPGA board/PCIe hard-IP target, replace the placeholder PCI ID, implement the vendor adapter, produce a bitstream, and capture the first real Linux `lspci` + driver-probe evidence.


## EVT-3 KCU105 reference target

EVT-3 selects the AMD KCU105 / Kintex UltraScale XCKU040-2FFVA1156E as the first board-specific reference target.

Added:

- `rtl/pcm_omega1a_axil_control.sv` — 32-bit AXI4-Lite slave bridge for XDMA host control traffic.
- `tb/pcm_omega1a_axil_tb.sv` — AXI4-Lite acceptance testbench.
- `targets/kcu105/target.json` — machine-readable target manifest.
- `targets/kcu105/README.md` — board-specific integration plan.
- `targets/kcu105/vivado_preflight.tcl` — out-of-context Vivado synthesis preflight.

EVT-3 enables only the BAR0 control plane. The BAR2 persistent-memory aperture remains disabled until a real endpoint enumerates reliably and the fail-closed Linux probe path has been verified on hardware.

The next evidence gate is a Vivado synthesis/implementation result followed by a real KCU105 bitstream and host `lspci`/driver-probe capture.
