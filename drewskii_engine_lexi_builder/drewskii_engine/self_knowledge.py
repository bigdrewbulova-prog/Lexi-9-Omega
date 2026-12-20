"""Read-only, dependency-free self-knowledge snapshot for Lexi-9-OMEGA."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
ENGINE = "drewskii_engine_lexi_builder/drewskii_engine/"
MAX_BYTES = 2 * 1024 * 1024
SCHEMA = "lexi.self-knowledge.v1"

# A deliberately bounded, public-source-only inventory. No databases, logs,
# credentials, home-directory scans, network calls, or downloaded Drive data.
COMPONENTS = {
    "platform": ("README.md",),
    "drewskii_engine": (ENGINE + "main.py", ENGINE + "lexi_identity.json",
                        ENGINE + "lexi_project_manifest.json", ENGINE + "lexi_skills.json",
                        ENGINE + "docs/LOCAL_FIRST_INTELLIGENCE_STACK.md"),
    "self_knowledge": (ENGINE + "self_knowledge.py", ENGINE + "tests/test_self_knowledge.py",
                       ENGINE + "docs/SELF_KNOWLEDGE.md"),
    "model_profiles": tuple(ENGINE + "model_profiles/" + x + ".json"
                            for x in ("lexi_phys", "drewskii_engine", "cortana_phys")),
    "memory_blueprint": (ENGINE + "brain/memory.py", ENGINE + "brain/blueprint_forge.py"),
    "android_termux": (ENGINE + "android/termux_helpers.py",),
    "cocoon_simulation": (ENGINE + "docs/experiments/Transcendent_Cocoon_V3.md",),
    "companion_sentry": ("LexiAI/companion_lab/app/services/ollama.py",
                         "LexiAI/companion_lab/competition/README.md",
                         "LexiAI/companion_lab/competition/AEGIS-test-receipt.txt"),
    "mac_starter": ("LexiAI/lexi_phys_mac_ai_starter/README.md",),
    "hackathon": ("LEXI-9-OMEGA-HACKATHON/README.md",),
    "chronos_simulation": ("CHRONOS-VII-The-Circlet/README.md",),
    "pcm_omega1a": ("hardware/pcm_omega1a/README.md",),
    "desktop_companion": ("lexi_ai_desktop_companion/README.md",),
    "documentary": ("LEXI-9-OMEGA-Documentary/README.md",),
}


def read_source(root: Path, relative: str) -> bytes:
    """Read only an allowlisted path, refusing redirected or oversized files."""
    path = root
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise ValueError("symlink refused")
    if not path.is_file():
        raise ValueError("missing or not a regular file")
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("source exceeds size limit")
    return data


def build_snapshot(root: Path = ROOT) -> dict[str, Any]:
    sources: dict[str, dict[str, Any]] = {}
    components = {}
    catalog: list[dict[str, str]] = []
    roadmap: list[str] = []
    errors: list[str] = []
    for component, paths in COMPONENTS.items():
        for relative in paths:
            try:
                data = read_source(root, relative)
                sources[relative] = {
                    "status": "present", "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
                if relative == ENGINE + "lexi_skills.json":
                    entries = json.loads(data)["skills"]
                    if not isinstance(entries, list) or not entries:
                        raise ValueError("skills must be a list")
                    seen: set[str] = set()
                    for entry in entries:
                        item = {key: entry[key] for key in ("id", "name", "status")}
                        if not all(isinstance(value, str) and value.strip() for value in item.values()):
                            raise ValueError("invalid skill metadata")
                        if item["id"] in seen:
                            raise ValueError("duplicate skill id")
                        seen.add(item["id"])
                        catalog.append(item)
                elif relative == ENGINE + "lexi_project_manifest.json":
                    modules = json.loads(data)["next_modules_to_build"]
                    if not isinstance(modules, list) or not all(isinstance(x, str) for x in modules):
                        raise ValueError("invalid roadmap")
                    roadmap = modules
            except (OSError, ValueError, TypeError, KeyError, UnicodeError):
                sources[relative] = {"status": "unavailable_or_invalid"}
                errors.append(relative)
        components[component] = {
            "source_status": "present" if all(sources[p]["status"] == "present" for p in paths)
            else "incomplete",
            "runtime_status": "not_tested_by_snapshot",
            "sources": list(paths),
        }
    if sources[ENGINE + "lexi_skills.json"]["status"] != "present":
        catalog = []
    return {
        "schema": SCHEMA,
        "inventory_status": "complete" if not errors else "incomplete",
        "scope": "bounded repository source inventory; not a runtime or safety certification",
        "components": components, "sources": sources,
        "declared_skills": catalog, "declared_roadmap": roadmap,
        "unavailable_or_invalid": errors,
        "promotion_rule": "Require fresh target-specific acceptance evidence and human approval for release.",
    }


def compare_snapshots(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, list[str]]:
    if not isinstance(previous, dict) or previous.get("schema") != SCHEMA:
        raise ValueError("invalid snapshot schema")
    old = previous.get("sources")
    if not isinstance(old, dict) or not all(isinstance(v, dict) for v in old.values()):
        raise ValueError("invalid snapshot sources")
    new = current["sources"]
    return {
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "changed": sorted(key for key in old.keys() & new.keys() if old[key] != new[key]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", type=Path, help="compare against an explicitly supplied prior JSON snapshot")
    args = parser.parse_args()
    current = build_snapshot()
    if args.compare:
        try:
            with args.compare.open("rb") as source:
                data = source.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError("prior snapshot too large")
            current["drift"] = compare_snapshots(json.loads(data), current)
        except (OSError, ValueError, TypeError, UnicodeError) as exc:
            print("Cannot compare prior snapshot: " + type(exc).__name__, file=sys.stderr)
            return 2
    print(json.dumps(current, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if current["inventory_status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
