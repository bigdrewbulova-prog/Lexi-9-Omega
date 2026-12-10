# PCM-Ω1A EVT-3 Target — AMD KCU105

Status: source target selected; physical board validation not yet performed.

## Why KCU105

The KCU105 uses the Kintex UltraScale XCKU040-2FFVA1156E and provides an eight-lane PCI Express edge connector. AMD documents the board/device as supporting PCIe Gen3 x8 and continues to list KCU105 as a supported UltraScale PCIe reference platform.

Official references:

- https://www.amd.com/en/products/adaptive-socs-and-fpgas/evaluation-boards/kcu105.html
- https://docs.amd.com/r/en-US/pg156-ultrascale-pcie-gen3/Supported-Devices
- https://docs.amd.com/r/en-US/xdma

This selection is a **reference implementation target**, not a requirement that production PCM-Ω1 hardware use KCU105.

## EVT-3 scope

EVT-3 brings up only the host control plane:

```text
Host PCIe
   |
AMD XDMA / PCIe IP
   |
32-bit AXI4-Lite Master
   |
pcm_omega1a_axil_control
   |
PCM-Ω1A register block
```

The physical BAR2 persistent-memory aperture remains disabled for EVT-3. That keeps first hardware bring-up limited to enumeration, READY/status reads, telemetry reads, and a fail-closed privileged control boundary.

## Intended XDMA integration

Use the AMD DMA/Bridge Subsystem for PCI Express supported by the installed Vivado release.

Target behavior:

- PCIe: Gen3 x8 where timing/device/IP configuration permits.
- Host control: enable the 32-bit AXI4-Lite Master interface.
- Connect AXI4-Lite Master to `pcm_omega1a_axil_control`.
- Map the host control BAR to the PCM-Ω1A 64 KiB register aperture.
- Do not expose the BAR2 PCM memory path during EVT-3.
- Keep privileged writes dependent on the separate authenticated-grant boundary.

Exact IP property names vary by Vivado/XDMA version and are intentionally not hard-coded until the installed tool version is known.

## Required physical evidence

EVT-3 is not complete until a real KCU105 produces:

1. a successful Vivado synthesis/implementation result;
2. a generated bitstream;
3. PCIe link/enumeration evidence from the host;
4. `lspci -nn -vv` capture for the endpoint;
5. BAR0 size/resource evidence;
6. Linux PCM-Ω1A probe log showing READY;
7. userspace GET_INFO and GET_TELEMETRY output;
8. evidence that privileged SET_MODE/MAP_BANK remain blocked.

## Safety / truth boundary

Do not modify motherboard PCIe rails, reference clocks, or FPGA power hardware for this phase. Use the evaluation board's documented PCIe edge connector and normal development flow.

EVT-3 does not claim:

- a completed bitstream;
- timing closure;
- real PCIe enumeration;
- CXL capability;
- real phase-change memory;
- persistent memory across power loss;
- GPU peer-to-peer access.

Those require later physical evidence.
