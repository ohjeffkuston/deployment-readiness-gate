# Deployment Readiness Gate

A deterministic, approval-first DevOps control that converts fragmented release evidence into an explainable deployment decision.

![Deployment Readiness Gate architecture](docs/architecture.png)

## The problem

Release approval often happens while evidence is scattered across CI, vulnerability scanners, artifact registries, rollback records, observability tools, and chat. Under time pressure, a missing control can look like a harmless omission.

Deployment Readiness Gate normalizes that evidence into one JSON contract and applies transparent policy rules. It returns `READY`, `CONDITIONAL`, or `BLOCKED`, along with a score, exact findings, passed controls, and remediation guidance.

It never deploys, rolls back, or modifies infrastructure. Production approval remains a human decision.

## Controls evaluated

| Domain | Examples | Effect |
| --- | --- | --- |
| CI | Test status, failed tests, coverage | Failed tests block; low coverage warns |
| Security | Scan completion, critical/high vulnerabilities | Critical findings block |
| Supply chain | Artifact signature | Missing signature warns |
| Rollback | Documented, tested, recent | Missing or untested rollback blocks |
| Observability | Dashboard, alerts, change window | Missing evidence warns |
| Approval | Technical-owner approval | Required for production |
| Freshness | Age of the evidence bundle | Stale or future-dated evidence is flagged |

## Architecture

1. CI, security, rollback, and observability systems produce a release evidence bundle.
2. The deterministic policy engine evaluates explicit controls.
3. The engine generates a machine-readable readiness report.
4. A human reviews the evidence and retains the production approval decision.

The engine is intentionally deterministic: the same evidence and policy produce the same result. An AI layer can later summarize the report, but it does not control the release decision.

## Run locally

Python 3.10+ is sufficient; the project has no third-party runtime dependency.

```bash
PYTHONPATH=src python -m deployment_readiness_gate examples/sample.json
```

Run the tests:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Example decision:

```json
{
  "decision": "READY",
  "score": 100,
  "human_approval_required": true,
  "mutation_performed": false
}
```

## Policy customization

Call `analyze(evidence, policy)` to override selected thresholds:

```python
from deployment_readiness_gate import analyze

result = analyze(evidence, {
    "minimum_test_coverage_percent": 90,
    "maximum_high_vulnerabilities": 2,
    "maximum_evidence_age_hours": 12,
    "maximum_rollback_test_age_days": 60,
})
```

## Safe deployment pattern

- Run this tool in CI after tests, security scanning, and artifact signing.
- Build the evidence JSON from read-only outputs or exported reports.
- Store the generated readiness report as a CI artifact.
- Require an environment protection rule or change-management approval for production.
- Do not connect the evaluator directly to `kubectl`, Terraform apply, cloud mutation APIs, or deployment credentials.

## What this demonstrates

- Python automation and policy-as-code
- DevOps release engineering and CI gates
- Security and software-supply-chain awareness
- Evidence normalization and explainable decisions
- Human-in-the-loop AI orchestration boundaries
- Unit testing and GitHub Actions CI

## Limitations

This reference implementation consumes a normalized JSON bundle. A production integration would need trusted adapters, schema validation, evidence provenance, signed attestations, exception expiry, and an immutable audit store. The sample data is synthetic.

## License

MIT
