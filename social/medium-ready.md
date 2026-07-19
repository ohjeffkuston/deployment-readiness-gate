# Deployment Readiness Gate: Turning Fragmented Release Evidence into an Auditable Decision

![Deployment Readiness Gate architecture](../docs/architecture.png)

Release approval is often treated as a single decision, but the evidence behind it rarely lives in one place.

Test results may be in a CI platform. Vulnerability findings may be in a scanner. Artifact signatures live in a registry. Rollback plans are often maintained in documents, while change windows, dashboards, alerts, and technical approvals are spread across several operational tools.

This creates a subtle reliability problem: when delivery pressure is high, missing evidence can be mistaken for passing evidence.

For Day 3 of my Cloud + AI portfolio series, I built **Deployment Readiness Gate**, a deterministic and approval-first DevOps control that converts a normalized release evidence bundle into an explainable deployment decision.

## What the project does

The tool accepts JSON describing a release and evaluates controls across seven areas:

- CI status, failed tests, and test coverage
- Completed security scanning and vulnerability counts
- Artifact-signing evidence
- Documented, tested, and current rollback capability
- Dashboards, alerts, and the approved change window
- Technical-owner approval for production
- Evidence freshness and timestamp integrity

It then returns one of three decisions:

- **READY** — all configured controls passed
- **CONDITIONAL** — no blocker exists, but warnings require attention
- **BLOCKED** — at least one mandatory control failed

The result also includes a readiness score, exact blocker and warning records, passed controls, and specific remediation guidance.

## Why the decision is deterministic

This project deliberately keeps the release decision outside a language model.

Release controls need to be testable, repeatable, reviewable, and easy to audit. A deterministic policy engine provides those properties: the same evidence and policy thresholds always produce the same outcome.

AI can still add value around the control. It could summarize a long report, explain the findings to different audiences, correlate historical patterns, or draft a change-review brief. But it should not silently reinterpret a critical vulnerability or invent an approval.

That separation creates a useful orchestration pattern:

1. Systems produce evidence.
2. Deterministic policy evaluates the evidence.
3. AI may explain the decision.
4. A human retains authority over the production action.

## The architecture

The architecture is intentionally small. A release evidence bundle enters a policy engine, which creates a readiness report for human review. The evaluator contains no cloud credentials and performs no production mutation.

That makes the tool safe to run as a CI stage. A team could upload the report as a build artifact and combine it with GitHub environment protection, a change-management approval, or another human-controlled production gate.

## Controls and trade-offs

Some controls are blocking. Failed tests, critical vulnerabilities, an incomplete security scan, missing rollback documentation, an untested rollback, or missing technical-owner approval for production will stop the release.

Other controls are warnings. Low coverage, an unsigned artifact, too many high-severity findings, stale rollback evidence, missing operational dashboards, absent alerts, an unconfirmed change window, or stale evidence produce a conditional result.

Those defaults are examples, not universal truth. The engine accepts policy overrides so teams can set thresholds appropriate to their environment while keeping the evaluation transparent.

## Testing the important behavior

The unit tests cover the decision paths that matter most:

- a fully evidenced release is ready;
- failed tests block;
- critical vulnerabilities block;
- missing rollback evidence blocks;
- low coverage produces a conditional decision;
- stale evidence is detected;
- production requires technical-owner approval;
- custom policy thresholds are honored.

GitHub Actions runs the same test suite on every push and pull request.

## Production hardening

A production implementation would need more than a policy function. I would add authenticated adapters for each evidence source, a versioned schema, provenance and signatures for evidence, exception expiry, role-based policy changes, and an immutable audit store.

I would also keep one boundary unchanged: the evaluator would not receive credentials capable of deploying or mutating infrastructure.

## What I learned

The project reinforced a principle that applies beyond deployment pipelines: automation becomes more trustworthy when decision evidence and action authority are separated.

The strongest AI-first workflows are not necessarily autonomous. They are designed so deterministic controls handle hard rules, AI handles interpretation, and people remain accountable for consequential decisions.

Repository: https://github.com/ohjeffkuston/deployment-readiness-gate

What evidence is most often missing when your organization is under pressure to release?
