#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
OUT_ROOT="\${1:-$ROOT/evidence/pcm_omega1a_evt3}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$OUT_ROOT/$STAMP"

mkdir -p "$OUT"

write_cmd() {
  local name="$1"
  shift
  {
    printf '$'
    printf ' %q' "$@"
    printf '\n'
    "$@"
  } >"$OUT/$name.txt" 2>&1 || true
}

{
  echo "PCM-Ω1A EVT-3 evidence bundle"
  echo "timestamp_utc=$STAMP"
  echo "hostname=$(hostname 2>/dev/null || true)"
  echo "kernel=$(uname -a 2>/dev/null || true)"
  echo "git_head=$(git -C "$ROOT" rev-parse HEAD 2>/dev/null || true)"
  echo "git_branch=$(git -C "$ROOT" rev-parse --abbrev-ref HEAD 2>/dev/null || true)"
} >"$OUT/manifest.txt"

if command -v vivado >/dev/null 2>&1; then
  write_cmd vivado_version vivado -version

  (
    cd "$ROOT"
    vivado -mode batch \
      -source hardware/pcm_omega1a/targets/kcu105/vivado_preflight.tcl
  ) >"$OUT/vivado_preflight.txt" 2>&1 || true

  REPORT_DIR="$ROOT/build/pcm_omega1a_kcu105_evt3/reports"
  if [ -d "$REPORT_DIR" ]; then
    cp -a "$REPORT_DIR" "$OUT/vivado_reports"
  fi
  DCP="$ROOT/build/pcm_omega1a_kcu105_evt3/pcm_omega1a_axil_control_synth.dcp"
  if [ -f "$DCP" ]; then
    cp "$DCP" "$OUT/"
  fi
else
  echo "vivado: NOT FOUND" >"$OUT/vivado_version.txt"
fi

write_cmd lspci_nnv lspci -nn -vv
write_cmd lspci_tree lspci -tv
write_cmd modules lsmod

if command -v journalctl >/dev/null 2>&1; then
  write_cmd kernel_log journalctl -k --no-pager -n 500
elif command -v dmesg >/dev/null 2>&1; then
  write_cmd kernel_log dmesg
fi

shopt -s nullglob
DEVICES=(/dev/pcm_omega1a_*)
if [ "\${#DEVICES[@]}" -gt 0 ]; then
  for dev in "\${DEVICES[@]}"; do
    safe="$(basename "$dev" | tr -c 'A-Za-z0-9_.-' '_')"
    write_cmd "device_$safe" \
      "$ROOT/hardware/pcm_omega1a/linux/pcm_omega1a_ctl" "$dev"
  done
else
  echo "No /dev/pcm_omega1a_* device nodes found." >"$OUT/pcm_devices.txt"
fi

(
  cd "$OUT"
  if command -v sha256sum >/dev/null 2>&1; then
    find . -type f ! -name SHA256SUMS.txt -print0 |
      sort -z |
      xargs -0 sha256sum >SHA256SUMS.txt
  fi
)

echo "$OUT"
