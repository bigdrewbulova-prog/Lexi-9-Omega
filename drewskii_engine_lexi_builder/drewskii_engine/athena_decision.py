"""Athena Kami: deterministic, proposal-only next-task selection.

No model calls, network, filesystem writes, credential access or command execution.
Caller-provided evidence is asserted metadata, not an independent attestation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from typing import Any, Mapping

SCHEMA = "lexi.athena-decision.v1"
CONTEXT_SCHEMA = "lexi.nova-knowledge.v1"
EVIDENCE_VALUES = {
    "focused_ci": frozenset({"unknown", "passed", "failed"}),
    "parent_review": frozenset({"unknown", "approved", "blocked"}),
    "nova_consumer": frozenset({"unknown", "passed", "failed"}),
    "security_review": frozenset({"unknown", "approved", "blocked"}),
}
TASKS = {
    "repair_inventory": ("P0", "Source inventory is incomplete; investigate the bounded source list."),
    "diagnose_ci_failure": ("P0", "Focused tests failed; preserve evidence and diagnose the first failure."),
    "verify_focused_ci": ("P0", "No focused CI result was supplied; run the offline test suite."),
    "resolve_parent_review": ("P0", "The parent change has an unresolved review blocker."),
    "request_parent_review": ("P0", "The parent change needs an independent code review."),
    "diagnose_nova_consumer": ("P1", "The NOVA consumer contract test failed; investigate without invoking tools."),
    "test_nova_consumer": ("P1", "The NOVA consumer contract has not been tested against a running consumer."),
    "resolve_security_review": ("P1", "An independent security review reported a blocker."),
    "request_security_review": ("P1", "Independent data-security and authorization review is outstanding."),
    "prepare_release_packet": ("P1", "Evidence assertions are complete; prepare a release packet for human evaluation only."),
}
FINGERPRINT = re.compile(r"[0-9a-f]{64}\Z")


def _validate_context(context: Mapping[str, Any]) -> None:
    if not isinstance(context, dict) or context.get("schema") != CONTEXT_SCHEMA:
        raise ValueError("invalid NOVA source context")
    if not isinstance(context.get("inventory_status"), str) or context["inventory_status"] not in {"complete", "incomplete"}:
        raise ValueError("invalid inventory status")
    digest = context.get("source_fingerprint_sha256")
    if not isinstance(digest, str) or not FINGERPRINT.fullmatch(digest):
        raise ValueError("invalid source fingerprint")
    components = context.get("component_source_statuses")
    if not isinstance(components, dict) or not components or any(
        not isinstance(k, str) or not k or not isinstance(v, str) or v not in {"present", "incomplete"}
        for k, v in components.items()
    ):
        raise ValueError("invalid component statuses")
    if context["inventory_status"] == "complete" and any(v != "present" for v in components.values()):
        raise ValueError("inconsistent inventory status")
    for key in ("runtime_verified", "execution_authorized", "release_authorized"):
        if context.get(key) is not False:
            raise ValueError("unsupported capability assertion")


def _validate_evidence(evidence: Mapping[str, str] | None) -> dict[str, str]:
    if evidence is None:
        return {key: "unknown" for key in EVIDENCE_VALUES}
    if not isinstance(evidence, dict) or set(evidence) != set(EVIDENCE_VALUES):
        raise ValueError("unexpected evidence keys")
    if any(not isinstance(evidence[key], str) or evidence[key] not in values for key, values in EVIDENCE_VALUES.items()):
        raise ValueError("invalid evidence status")
    return {key: evidence[key] for key in EVIDENCE_VALUES}


def choose_next_action(context: dict[str, Any], evidence: dict[str, str] | None = None) -> dict[str, Any]:
    """Choose one bounded next task. Never execute it or grant permissions."""
    _validate_context(context)
    observed = _validate_evidence(evidence)
    if context["inventory_status"] == "incomplete":
        task = "repair_inventory"
    elif observed["focused_ci"] == "failed":
        task = "diagnose_ci_failure"
    elif observed["focused_ci"] != "passed":
        task = "verify_focused_ci"
    elif observed["parent_review"] == "blocked":
        task = "resolve_parent_review"
    elif observed["parent_review"] != "approved":
        task = "request_parent_review"
    elif observed["nova_consumer"] == "failed":
        task = "diagnose_nova_consumer"
    elif observed["nova_consumer"] != "passed":
        task = "test_nova_consumer"
    elif observed["security_review"] == "blocked":
        task = "resolve_security_review"
    elif observed["security_review"] != "approved":
        task = "request_security_review"
    else:
        task = "prepare_release_packet"
    priority, reason = TASKS[task]
    receipt = {
        "schema": SCHEMA,
        "source_fingerprint_sha256": context["source_fingerprint_sha256"],
        "inventory_status": context["inventory_status"],
        "asserted_evidence": observed,
        "selected_task": task,
        "priority": priority,
        "reason": reason,
        "execution_mode": "proposal_only",
        "execution_authorized": False,
        "release_authorized": False,
        "human_release_gate": True,
        "evidence_note": "Input evidence is caller-asserted; this receipt is not independently verified or signed.",
    }
    encoded = json.dumps(receipt, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    receipt["decision_sha256"] = hashlib.sha256(encoded).hexdigest()
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for key, values in EVIDENCE_VALUES.items():
        parser.add_argument("--" + key.replace("_", "-"), default="unknown", choices=sorted(values))
    args = parser.parse_args()
    from nova_knowledge_bridge import build_context
    context = build_context()
    evidence = {key: getattr(args, key) for key in EVIDENCE_VALUES}
    result = choose_next_action(context, evidence)
    print(json.dumps(result, sort_keys=True, indent=2, ensure_ascii=True))
    return 0 if result["inventory_status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
