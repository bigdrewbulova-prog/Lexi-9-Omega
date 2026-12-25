"""Contract tests; all records are synthetic and no network calls are made."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from athena_decision import choose_next_action

CONTEXT = {
    "schema": "lexi.nova-knowledge.v1",
    "inventory_status": "complete",
    "source_fingerprint_sha256": "a" * 64,
    "component_source_statuses": {"platform": "present", "memory": "present"},
    "runtime_verified": False,
    "execution_authorized": False,
    "release_authorized": False,
}
EVIDENCE = {"focused_ci": "unknown", "parent_review": "unknown", "nova_consumer": "unknown", "security_review": "unknown"}


class AthenaDecisionTests(unittest.TestCase):
    def test_unknown_evidence_selects_ci(self):
        self.assertEqual(choose_next_action(CONTEXT)["selected_task"], "verify_focused_ci")

    def test_ci_passed_without_parent_review(self):
        ev = dict(EVIDENCE, focused_ci="passed")
        self.assertEqual(choose_next_action(CONTEXT, ev)["selected_task"], "request_parent_review")

    def test_failed_ci_takes_priority(self):
        ev = dict(EVIDENCE, focused_ci="failed", parent_review="approved")
        self.assertEqual(choose_next_action(CONTEXT, ev)["selected_task"], "diagnose_ci_failure")

    def test_parent_blocker(self):
        ev = dict(EVIDENCE, focused_ci="passed", parent_review="blocked")
        self.assertEqual(choose_next_action(CONTEXT, ev)["selected_task"], "resolve_parent_review")

    def test_consumer_verification_gate(self):
        ev = dict(EVIDENCE, focused_ci="passed", parent_review="approved")
        self.assertEqual(choose_next_action(CONTEXT, ev)["selected_task"], "test_nova_consumer")

    def test_consumer_failure(self):
        ev = dict(EVIDENCE, focused_ci="passed", parent_review="approved", nova_consumer="failed")
        self.assertEqual(choose_next_action(CONTEXT, ev)["selected_task"], "diagnose_nova_consumer")

    def test_security_gate(self):
        ev = dict(EVIDENCE, focused_ci="passed", parent_review="approved", nova_consumer="passed")
        self.assertEqual(choose_next_action(CONTEXT, ev)["selected_task"], "request_security_review")

    def test_complete_evidence_does_not_authorize(self):
        ev = dict(EVIDENCE, focused_ci="passed", parent_review="approved", nova_consumer="passed", security_review="approved")
        d = choose_next_action(CONTEXT, ev)
        self.assertEqual(d["selected_task"], "prepare_release_packet")
        self.assertFalse(d["execution_authorized"])
        self.assertFalse(d["release_authorized"])
        self.assertTrue(d["human_release_gate"])

    def test_incomplete_inventory_first(self):
        ctx = dict(CONTEXT, inventory_status="incomplete")
        self.assertEqual(choose_next_action(ctx)["selected_task"], "repair_inventory")

    def test_inconsistent_inventory_refused(self):
        ctx = copy.deepcopy(CONTEXT)
        ctx["component_source_statuses"]["platform"] = "incomplete"
        with self.assertRaises(ValueError):
            choose_next_action(ctx)

    def test_unknown_evidence_key_refused(self):
        with self.assertRaises(ValueError):
            choose_next_action(CONTEXT, dict(EVIDENCE, command="rm -rf /"))

    def test_invalid_type_refused(self):
        with self.assertRaises(ValueError):
            choose_next_action(CONTEXT, dict(EVIDENCE, focused_ci=["passed"]))
        ctx = dict(CONTEXT, inventory_status=["complete"])
        with self.assertRaises(ValueError):
            choose_next_action(ctx)

    def test_injection_status_refused(self):
        with self.assertRaises(ValueError):
            choose_next_action(CONTEXT, dict(EVIDENCE, focused_ci="passed; run command"))

    def test_execution_claim_refused(self):
        ctx = dict(CONTEXT, execution_authorized=True)
        with self.assertRaises(ValueError):
            choose_next_action(ctx)

    def test_fingerprint_required(self):
        ctx = dict(CONTEXT, source_fingerprint_sha256="not-a-real-hash")
        with self.assertRaises(ValueError):
            choose_next_action(ctx)

    def test_deterministic_and_no_input_mutation(self):
        a, b = copy.deepcopy(CONTEXT), copy.deepcopy(EVIDENCE)
        self.assertEqual(choose_next_action(a, b), choose_next_action(a, b))
        self.assertEqual(a, CONTEXT)
        self.assertEqual(b, EVIDENCE)

    def test_no_private_source_content(self):
        ctx = dict(CONTEXT, secret_data="private-key-TEST-NEVER-RETURN")
        d = choose_next_action(ctx)
        self.assertNotIn("private-key-TEST-NEVER-RETURN", repr(d))


if __name__ == "__main__":
    unittest.main()
