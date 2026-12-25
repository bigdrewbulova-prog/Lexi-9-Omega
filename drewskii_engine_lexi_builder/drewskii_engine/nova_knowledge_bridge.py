"""Read-only Athena Kami inventory view for NOVA; never executes sources."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from self_knowledge import COMPONENTS, ROOT, SCHEMA, build_snapshot

BRIDGE_SCHEMA = "lexi.nova-knowledge.v1"
SKILL_STATUSES = frozenset({
    "prototype", "documented", "roadmap", "restricted-design", "research roadmap"
})
IDENTIFIER = re.compile(r"[a-z][a-z0-9_.-]{0,63}\Z")


def sanitized_context(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Only expose bounded public inventory metadata, never file contents."""
    if not isinstance(snapshot, dict) or snapshot.get("schema") != SCHEMA:
        raise ValueError("unsupported snapshot schema")
    components = snapshot.get("components")
    sources = snapshot.get("sources")
    skills = snapshot.get("declared_skills")
    if not isinstance(components, dict) or not isinstance(sources, dict) or not isinstance(skills, list):
        raise ValueError("invalid snapshot structure")
    statuses: dict[str, str] = {}
    for name in sorted(COMPONENTS):
        entry = components.get(name)
        if not isinstance(entry, dict):
            raise ValueError("missing component")
        source_status = entry.get("source_status")
        runtime_status = entry.get("runtime_status")
        if source_status not in {"present", "incomplete"} or runtime_status != "not_tested_by_snapshot":
            raise ValueError("invalid component status")
        statuses[name] = source_status
    safe_skills = []
    seen: set[str] = set()
    for skill in skills:
        if not isinstance(skill, dict):
            raise ValueError("invalid skill")
        sid, status = skill.get("id"), skill.get("status")
        if not isinstance(sid, str) or not IDENTIFIER.fullmatch(sid) or status not in SKILL_STATUSES:
            raise ValueError("invalid skill metadata")
        if sid in seen:
            raise ValueError("duplicate skill")
        seen.add(sid)
        safe_skills.append({"id": sid, "declared_status": status})
    # Hashes are *drift indicators*, not signatures or evidence of runtime health.
    serialized = json.dumps(sources, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    fingerprint = hashlib.sha256(serialized.encode("ascii")).hexdigest()
    inventory_status = "complete" if all(s == "present" for s in statuses.values()) and snapshot.get("inventory_status") == "complete" else "incomplete"
    return {
        "schema": BRIDGE_SCHEMA,
        "inventory_status": inventory_status,
        "source_fingerprint_sha256": fingerprint,
        "component_source_statuses": statuses,
        "declared_skills": safe_skills,
        "runtime_verified": False,
        "execution_authorized": False,
        "release_authorized": False,
        "evidence_boundary": "Public repository metadata only. No network, model, device, secrets, or local memory access.",
    }


def build_context(root: Path = ROOT) -> dict[str, Any]:
    return sanitized_context(build_snapshot(root))


def main() -> int:
    context = build_context()
    print(json.dumps(context, sort_keys=True, indent=2, ensure_ascii=True))
    return 0 if context["inventory_status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
