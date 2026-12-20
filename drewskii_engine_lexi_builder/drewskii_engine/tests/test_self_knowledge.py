import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from self_knowledge import COMPONENTS, ENGINE, MAX_BYTES, build_snapshot, compare_snapshots


class SelfKnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for paths in COMPONENTS.values():
            for p in paths:
                path = self.root / p
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture")
        self.skill = self.root / (ENGINE + "lexi_skills.json")
        self.skill.write_text(json.dumps({"skills": [
            {"id": "a", "name": "Example", "status": "prototype", "private": "never echo"}]}))
        (self.root / (ENGINE + "lexi_project_manifest.json")).write_text(
            json.dumps({"next_modules_to_build": ["example"]}))

    def test_complete_is_deterministic_and_not_runtime_pass(self):
        report = build_snapshot(self.root)
        self.assertEqual(report, build_snapshot(self.root))
        self.assertEqual(report["inventory_status"], "complete")
        self.assertEqual(len(report["declared_skills"]), 1)
        self.assertNotIn("never echo", json.dumps(report))
        self.assertTrue(all(c["runtime_status"] == "not_tested_by_snapshot"
                            for c in report["components"].values()))

    def test_missing_file(self):
        (self.root / "README.md").unlink()
        report = build_snapshot(self.root)
        self.assertEqual(report["inventory_status"], "incomplete")
        self.assertEqual(report["components"]["platform"]["source_status"], "incomplete")

    def test_invalid_catalog(self):
        self.skill.write_text('{"skills": [{"id": "bad"}]}')
        report = build_snapshot(self.root)
        self.assertEqual(report["inventory_status"], "incomplete")
        self.assertEqual(report["declared_skills"], [])

    def test_duplicate_skill_refused(self):
        entry = {"id": "a", "name": "A", "status": "prototype"}
        self.skill.write_text(json.dumps({"skills": [entry, entry]}))
        self.assertEqual(build_snapshot(self.root)["declared_skills"], [])

    def test_symlink_refused(self):
        target = self.root / "README.md"
        target.unlink()
        target.symlink_to(self.skill)
        self.assertIn("README.md", build_snapshot(self.root)["unavailable_or_invalid"])

    def test_oversized_file(self):
        (self.root / "README.md").write_bytes(b"x" * (MAX_BYTES + 1))
        self.assertEqual(build_snapshot(self.root)["inventory_status"], "incomplete")

    def test_drift(self):
        before = build_snapshot(self.root)
        (self.root / "README.md").write_text("changed")
        after = build_snapshot(self.root)
        self.assertEqual(compare_snapshots(before, after), {
            "added": [], "removed": [], "changed": ["README.md"]})

    def test_bad_baseline(self):
        with self.assertRaises(ValueError):
            compare_snapshots({"schema": "unknown"}, build_snapshot(self.root))

    def test_ignored_private_file(self):
        before = build_snapshot(self.root)
        (self.root / ".env").write_text("SECRET=fixture")
        self.assertEqual(before, build_snapshot(self.root))


if __name__ == "__main__":
    unittest.main()
