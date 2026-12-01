"""Meaningful consistency and privacy tests for the optional local record checker."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_review_record import MAX_BYTES, check_record


class ReviewRecordTest(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((ROOT / "templates" / "review-record.example.json").read_text(encoding="utf-8"))

    def codes(self, value=None):
        return {item["code"] for item in check_record(self.record if value is None else value)["issues"]}

    def test_synthetic_remediable_issue_is_consistent(self):
        self.assertEqual(self.codes(), set())

    def test_strong_paper_needs_no_criticism_or_roadmap(self):
        record = {"schema_version": "spre-review-record/1", "scope": "full", "recommendation": "Accept", "findings": []}
        self.assertEqual(self.codes(record), set())

    def test_positive_decision_conflicts_with_active_major(self):
        self.record["recommendation"] = "Accept"
        self.assertIn("decision_major_conflict", self.codes())

    def test_withdrawn_concern_cannot_drive_adverse_decision(self):
        self.record["findings"][0]["state"] = "withdrawn"
        self.record["findings"][0]["adjudication"]["outcome"] = "withdrawn"
        self.assertIn("decision_basis_inactive", self.codes())
        self.assertIn("closed_required_action", self.codes())

    def test_missing_external_access_is_not_a_defect(self):
        self.record["findings"][0]["evidence_status"] = "D"
        self.assertIn("unavailable_is_not_defect", self.codes())

    def test_claim_link_must_refer_to_actual_finding(self):
        self.record["claims"][0]["finding_ids"] = ["F-999"]
        self.assertIn("claim_finding_link", self.codes())

    def test_supported_claim_requires_declared_evidence_anchor(self):
        self.record["claims"][0].update(support="supported", evidence_anchors=[])
        self.assertIn("support_without_anchor", self.codes())

    def test_revision_closure_requires_revised_evidence_and_consistent_state(self):
        self.record["revisions"] = [{"finding_id": "F-001", "disposition": "resolved", "basis": "Letter says fixed."}]
        self.assertIn("revision_evidence_missing", self.codes())
        self.assertIn("revision_state_conflict", self.codes())

    def test_roadmap_dependency_cycles_are_detected(self):
        extra = copy.deepcopy(self.record["findings"][0]); extra["id"] = "F-002"
        self.record["findings"].append(extra)
        self.record["roadmap"][0]["depends_on"] = ["F-002"]
        self.record["roadmap"].append({"finding_id": "F-002", "required": True, "completion_evidence": "Evidence inspected.", "depends_on": ["F-001"]})
        self.assertIn("roadmap_cycle", self.codes())

    def test_malformed_nested_types_do_not_crash(self):
        self.record["findings"][0]["severity"] = []
        self.record["findings"][0]["state"] = {"bad": "value"}
        self.record["recommendation"] = []
        self.record["claims"] = [None]
        self.assertIn("severity", self.codes())
        self.assertIn("claim_object", self.codes())

    def run_cli(self, content):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.json"
            path.write_bytes(content)
            return subprocess.run([sys.executable, str(ROOT / "scripts" / "check_review_record.py"), str(path)], capture_output=True, text=True, check=False)

    def test_cli_reports_ids_without_private_text(self):
        marker = "PRIVATE_SYNTHETIC_PHRASE_71399"
        self.record["findings"][0]["observation"] = marker
        self.record["findings"][0]["id"] = marker
        result = self.run_cli(json.dumps(self.record).encode())
        self.assertEqual(result.returncode, 1)
        self.assertNotIn(marker, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "NEEDS_RECONCILIATION")

    def test_duplicate_keys_nonfinite_and_oversized_input_are_rejected(self):
        for content in [b'{"scope":"full","scope":"revision"}', b'{"x":NaN}', b"x" * (MAX_BYTES + 1)]:
            with self.subTest(length=len(content)):
                result = self.run_cli(content)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(json.loads(result.stdout)["status"], "INVALID_INPUT")


if __name__ == "__main__":
    unittest.main()
