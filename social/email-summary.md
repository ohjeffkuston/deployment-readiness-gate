# Day 3 — Deployment Readiness Gate

To: ohjeffkuston@yahoo.ca

## Project objective

Deployment Readiness Gate turns fragmented CI, security, rollback, observability, approval, and evidence-freshness signals into one deterministic release decision. It produces READY, CONDITIONAL, or BLOCKED and never performs a production change.

## Architecture walkthrough

1. Release systems export a normalized JSON evidence bundle.
2. The Python policy engine evaluates explicit controls and thresholds.
3. The engine produces a structured scorecard with blockers, warnings, passed controls, and remediation.
4. A human reviews the report and retains production approval authority.

The architecture image is in `docs/architecture.png` and the sample contract is in `examples/sample.json`.

## Code walkthrough

`src/deployment_readiness_gate/engine.py` contains:

- `DEFAULT_POLICY`, which defines coverage, vulnerability, evidence-age, and rollback-age thresholds;
- `_timestamp`, which normalizes ISO-8601 timestamps to UTC;
- `analyze`, which evaluates the evidence without making external calls;
- helper functions that record blockers and warnings consistently;
- a final decision calculation and machine-readable report.

`src/deployment_readiness_gate/__main__.py` provides the command-line interface. It reads one JSON file and prints the report.

`tests/test_engine.py` covers eight behavior paths, including failed CI, critical vulnerabilities, rollback gaps, stale evidence, missing production approval, and custom policies.

## Run it

From the repository root:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m deployment_readiness_gate examples/sample.json
```

## Deploy it safely

1. Run the evaluator after CI, security scanning, and artifact signing.
2. Build the evidence bundle from read-only exports.
3. Store the readiness report as a CI artifact.
4. Add a protected production environment that requires human approval.
5. Keep deployment credentials away from the evaluator.

For production hardening, add schema validation, authenticated adapters, signed attestations, exception expiry, role-based policy administration, and an immutable audit record.

## What to understand deeply

- Why missing evidence is not the same as passing evidence.
- Why deterministic rules are appropriate for mandatory controls.
- Why AI should explain the report but not silently change the control outcome.
- How the same policy engine can be inserted into GitHub Actions, Jenkins, Argo CD, or a change-management workflow.
- Why the evaluator is deliberately separated from production credentials.

## Interview positioning

Use this concise explanation:

“I built a deterministic deployment-readiness control that normalizes CI, security, rollback, observability, and approval evidence into an auditable decision. The system keeps hard controls outside the language model, allows AI to explain findings, and retains a human approval boundary for production.”

Follow with the trade-off:

“The reference implementation uses normalized JSON. In production I would add trusted source adapters, evidence signatures, schema versioning, exception expiry, and an immutable audit log without giving the evaluator deployment credentials.”

## Practice extensions

- Add JSON Schema validation.
- Export SARIF findings for GitHub code scanning.
- Add policy profiles for development, staging, and production.
- Add an AI-generated executive summary that cannot modify the deterministic decision.
- Integrate the report with an n8n approval workflow while preserving the human gate.

Repository: https://github.com/ohjeffkuston/deployment-readiness-gate
