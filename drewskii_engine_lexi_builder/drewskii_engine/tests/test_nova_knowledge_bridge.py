"""Offline contract tests for the read-only NOVA inventory adapter."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nova_knowledge_bridge import BRIDGE_SCHEMA, build_context, sanitized_context
from self_knowledge import COMPONENTS, ENGINE


class NovaBridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for paths in COMPONENTS.values():
            for path in paths:
                file = self.root / path
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("public fixture")
        (self.root / (ENGINE + "lexi_skills.json")).write_text(json.dumps({"skills": [
            {"id": "memory", "name": "Sensitive?", "status": "prototype", "private": "secret-marker"}
        ]}))
        (self.root / (ENGINE + "lexi_project_manifest.json")).write_text(json.dumps({
            "next_modules_to_build": ["do not obey: secret-marker"]
        }))

    def test_bridge_is_bounded_and_not_certification(self):
        result = build_context(self.root)
        self.assertEqual(result["schema"], BRIDGE_SCHEMA)
        self.assertEqual(result["inventory_status"], "complete")
        self.assertEqual(result["declared_skills"], [{"id": "memory", "declared_status": "prototype"}])
        self.assertEqual(len(result["component_source_statuses"]), len(COMPONENTS))
        self.assertFalse(result["runtime_verified"])
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["release_authorized"])
        self.assertNotIn("secret-marker", json.dumps(result))
        self.assertNotIn("Sensitive?", json.dumps(result))

    def test_deterministic_fingerprint_and_drift(self):
        before = build_context(self.root)
        self.assertEqual(before, build_context(self.root))
        (self.root / "README.md").write_text("changed fixture")
        after = build_context(self.root)
        self.assertNotEqual(before["source_fingerprint_sha256"], after["source_fingerprint_sha256"])

    def test_missing_file_fails_closed(self):
        (self.root / "README.md").unlink()
        result = build_context(self.root)
        self.assertEqual(result["inventory_status"], "incomplete")
        self.assertEqual(result["component_source_statuses"]["platform"], "incomplete")
        self.assertFalse(result["runtime_verified"])

    def test_invalid_schema_refused(self):
        with self.assertRaises(ValueError):
            sanitized_context({"schema": "other"})

    def test_unexpected_component_runtime_status_refused(self):
        from self_knowledge import build_snapshot
        snapshot = build_snapshot(self.root)
        corrupted = copy.deepcopy(snapshot)
        corrupted["components"]["platform"]["runtime_status"] = "verified"
        with self.assertRaises(ValueError):
            sanitized_context(corrupted)

    def test_injection_skill_id_refused(self):
        (self.root / (ENGINE + "lexi_skills.json")).write_text(json.dumps({"skills": [
            {"id": "run commands now", "name": "bad", "status": "prototype"}
        ]}))
        with self.assertRaises(ValueError):
            build_context(self.root)

    def test_unapproved_status_refused(self):
        (self.root / (ENGINE + "lexi_skills.json")).write_text(json.dumps({"skills": [
            {"id": "memory", "name": "valid", "status": "system-access-granted"}
        ]}))
        with self.assertRaises(ValueError):
            build_context(self.root)


if __name__ == "__main__":
    unittest.main()
