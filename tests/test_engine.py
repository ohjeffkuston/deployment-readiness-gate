import copy
import unittest

from deployment_readiness_gate.engine import analyze


BASE = {
    "release_id": "payments-api-2026.07.19.1",
    "service": "payments-api",
    "environment": "production",
    "evaluated_at": "2026-07-19T13:00:00Z",
    "evidence_generated_at": "2026-07-19T12:30:00Z",
    "ci": {"status": "passed", "failed_tests": 0, "coverage_percent": 88},
    "security": {
        "scan_status": "completed",
        "critical_vulnerabilities": 0,
        "high_vulnerabilities": 2,
        "artifact_signed": True,
    },
    "rollback": {
        "documented": True,
        "tested": True,
        "last_tested_at": "2026-07-01T12:00:00Z",
    },
    "observability": {
        "dashboard_available": True,
        "alerts_configured": True,
        "change_window_confirmed": True,
    },
    "approvals": {"technical_owner": True},
}


class EngineTests(unittest.TestCase):
    def test_ready_release_passes_all_controls(self):
        result = analyze(copy.deepcopy(BASE))
        self.assertEqual("READY", result["decision"])
        self.assertEqual(100, result["score"])
        self.assertTrue(result["human_approval_required"])
        self.assertFalse(result["mutation_performed"])

    def test_failed_tests_block_release(self):
        payload = copy.deepcopy(BASE)
        payload["ci"]["failed_tests"] = 1
        result = analyze(payload)
        self.assertEqual("BLOCKED", result["decision"])
        self.assertIn("ci.tests", [item["control"] for item in result["blockers"]])

    def test_critical_vulnerability_blocks_release(self):
        payload = copy.deepcopy(BASE)
        payload["security"]["critical_vulnerabilities"] = 1
        result = analyze(payload)
        self.assertIn("security.critical", [item["control"] for item in result["blockers"]])

    def test_missing_rollback_blocks_release(self):
        payload = copy.deepcopy(BASE)
        payload["rollback"]["documented"] = False
        result = analyze(payload)
        self.assertEqual("BLOCKED", result["decision"])

    def test_low_coverage_is_conditional(self):
        payload = copy.deepcopy(BASE)
        payload["ci"]["coverage_percent"] = 70
        result = analyze(payload)
        self.assertEqual("CONDITIONAL", result["decision"])
        self.assertIn("ci.coverage", [item["control"] for item in result["warnings"]])

    def test_stale_evidence_is_conditional(self):
        payload = copy.deepcopy(BASE)
        payload["evidence_generated_at"] = "2026-07-17T12:00:00Z"
        result = analyze(payload)
        self.assertIn("evidence.freshness", [item["control"] for item in result["warnings"]])

    def test_production_without_owner_approval_is_blocked(self):
        payload = copy.deepcopy(BASE)
        payload["approvals"]["technical_owner"] = False
        result = analyze(payload)
        self.assertIn("approval.technical_owner", [item["control"] for item in result["blockers"]])

    def test_custom_policy_is_applied(self):
        payload = copy.deepcopy(BASE)
        payload["ci"]["coverage_percent"] = 92
        result = analyze(payload, {"minimum_test_coverage_percent": 95})
        self.assertEqual("CONDITIONAL", result["decision"])


if __name__ == "__main__":
    unittest.main()
