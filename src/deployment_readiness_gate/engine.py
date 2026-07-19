"""Deterministic, read-only deployment readiness policy engine."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


DEFAULT_POLICY = {
    "minimum_test_coverage_percent": 80.0,
    "maximum_high_vulnerabilities": 5,
    "maximum_evidence_age_hours": 24.0,
    "maximum_rollback_test_age_days": 90.0,
}


def _timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def analyze(
    payload: dict[str, Any], policy: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Return an explainable readiness decision without changing any system."""

    rules = {**DEFAULT_POLICY, **(policy or {})}
    evaluated_at = _timestamp(str(payload["evaluated_at"]))
    evidence = _timestamp(str(payload["evidence_generated_at"]))
    ci = payload.get("ci", {})
    security = payload.get("security", {})
    rollback = payload.get("rollback", {})
    observability = payload.get("observability", {})
    approvals = payload.get("approvals", {})

    blockers: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    passed: list[str] = []
    recommendations: list[str] = []
    score = 100

    def block(control: str, message: str, remediation: str, penalty: int) -> None:
        nonlocal score
        blockers.append({"control": control, "message": message})
        recommendations.append(remediation)
        score -= penalty

    def warn(control: str, message: str, remediation: str, penalty: int) -> None:
        nonlocal score
        warnings.append({"control": control, "message": message})
        recommendations.append(remediation)
        score -= penalty

    if ci.get("status") != "passed" or int(ci.get("failed_tests", 0)) > 0:
        block("ci.tests", "The CI test suite is not fully passing.", "Fix failing tests and rerun CI.", 35)
    else:
        passed.append("ci.tests")

    coverage = float(ci.get("coverage_percent", 0))
    if coverage < float(rules["minimum_test_coverage_percent"]):
        warn(
            "ci.coverage",
            f"Coverage is {coverage:.1f}%, below the {rules['minimum_test_coverage_percent']:.1f}% policy.",
            "Add tests for the changed behavior before approval.",
            8,
        )
    else:
        passed.append("ci.coverage")

    if security.get("scan_status") != "completed":
        block("security.scan", "The security scan is incomplete.", "Complete the security scan.", 25)
    elif int(security.get("critical_vulnerabilities", 0)) > 0:
        block(
            "security.critical",
            "At least one critical vulnerability is present.",
            "Remediate or formally exception the critical vulnerability.",
            30,
        )
    else:
        passed.extend(["security.scan", "security.critical"])

    high = int(security.get("high_vulnerabilities", 0))
    if high > int(rules["maximum_high_vulnerabilities"]):
        warn(
            "security.high",
            f"High vulnerabilities ({high}) exceed the policy limit ({rules['maximum_high_vulnerabilities']}).",
            "Reduce high-severity findings or document approved exceptions.",
            10,
        )
    else:
        passed.append("security.high")

    if not bool(security.get("artifact_signed")):
        warn("supply_chain.signature", "The release artifact is not signed.", "Sign and verify the release artifact.", 7)
    else:
        passed.append("supply_chain.signature")

    if not bool(rollback.get("documented")):
        block("rollback.documented", "No rollback procedure is documented.", "Document a version-specific rollback procedure.", 25)
    else:
        passed.append("rollback.documented")

    if not bool(rollback.get("tested")):
        block("rollback.tested", "The rollback procedure has not been tested.", "Test rollback in a non-production environment.", 20)
    else:
        passed.append("rollback.tested")

    rollback_tested_at = rollback.get("last_tested_at")
    if rollback_tested_at:
        rollback_age = (evaluated_at - _timestamp(str(rollback_tested_at))).total_seconds() / 86400
        if rollback_age > float(rules["maximum_rollback_test_age_days"]):
            warn(
                "rollback.freshness",
                f"Rollback evidence is {rollback_age:.0f} days old.",
                "Rehearse rollback and refresh the evidence.",
                8,
            )
        else:
            passed.append("rollback.freshness")
    else:
        warn("rollback.freshness", "Rollback test time is missing.", "Record the most recent rollback test time.", 8)

    for key, label, penalty in (
        ("dashboard_available", "deployment dashboard", 5),
        ("alerts_configured", "deployment alerts", 8),
        ("change_window_confirmed", "change window", 5),
    ):
        if bool(observability.get(key)):
            passed.append(f"observability.{key}")
        else:
            warn(
                f"observability.{key}",
                f"The {label} is not confirmed.",
                f"Confirm the {label} before deployment.",
                penalty,
            )

    if payload.get("environment") == "production" and not bool(approvals.get("technical_owner")):
        block(
            "approval.technical_owner",
            "Production deployment lacks technical-owner approval.",
            "Obtain recorded technical-owner approval.",
            30,
        )
    else:
        passed.append("approval.technical_owner")

    evidence_age = (evaluated_at - evidence).total_seconds() / 3600
    if evidence_age < 0:
        block("evidence.timestamp", "Evidence timestamp is in the future.", "Correct the evidence timestamp.", 20)
    elif evidence_age > float(rules["maximum_evidence_age_hours"]):
        warn(
            "evidence.freshness",
            f"Release evidence is {evidence_age:.1f} hours old.",
            "Refresh the release evidence bundle.",
            10,
        )
    else:
        passed.append("evidence.freshness")

    decision = "BLOCKED" if blockers else "CONDITIONAL" if warnings else "READY"
    return {
        "release_id": payload.get("release_id"),
        "service": payload.get("service"),
        "environment": payload.get("environment"),
        "decision": decision,
        "score": max(0, score),
        "summary": {
            "blockers": len(blockers),
            "warnings": len(warnings),
            "passed_controls": len(passed),
        },
        "blockers": blockers,
        "warnings": warnings,
        "passed_controls": sorted(passed),
        "recommendations": recommendations,
        "human_approval_required": payload.get("environment") == "production",
        "mutation_performed": False,
    }
