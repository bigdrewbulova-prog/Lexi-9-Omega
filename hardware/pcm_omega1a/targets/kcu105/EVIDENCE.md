# EVT-3 Evidence Capture

Run this only on the controlled KCU105/Vivado/host test machine.

```bash
chmod +x hardware/pcm_omega1a/targets/kcu105/collect_evt3_evidence.sh
hardware/pcm_omega1a/targets/kcu105/collect_evt3_evidence.sh
```

The script creates a UTC-stamped directory under:

```text
evidence/pcm_omega1a_evt3/
```

It attempts to collect:

- repository commit/branch identity;
- Vivado version;
- Vivado preflight output;
- synthesis utilization/timing reports when generated;
- synthesized checkpoint when generated;
- `lspci -nn -vv`;
- PCIe topology;
- loaded kernel modules;
- recent kernel log;
- PCM-Ω1A userspace status/telemetry when a device node exists;
- SHA-256 hashes for all collected evidence files.

Missing tools or absent hardware are recorded as missing evidence rather than treated as success.

## Pass boundary

The presence of an evidence bundle alone is **not** an EVT-3 pass.

At minimum, a physical pass needs:

- successful Vivado synthesis/implementation;
- timing acceptance;
- generated/programmed bitstream;
- KCU105 PCIe enumeration;
- BAR0 visible with the expected aperture;
- Linux driver READY probe;
- successful GET_INFO / GET_TELEMETRY;
- privileged controls still blocked.

Do not commit machine-specific logs containing secrets, usernames, unrelated PCI device details, or other sensitive host information without reviewing/redacting them first.
