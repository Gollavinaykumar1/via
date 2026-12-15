# VIA production rollout and rollback runbook

## Scope and safety

This is a proposal, not authorization to change live infrastructure. Production AWS resources, databases, DNS, the GitHub default branch, and Render services remain unchanged until an operator approves a specific deployment window and exact change set.

## Pre-deployment gates

1. Freeze a release-candidate commit and record its SHA; require peer review and green test/lint/container CI.
2. Run dependency and secret scans; verify no credentials, .env files, local databases, or customer data enter the image or artifact.
3. Validate target configuration without applying it. Confirm exact CORS origins, JWT rotation plan, Redis connectivity, database TLS, backups, and least-privilege tokens.
4. Run migrations against a disposable database; verify forward and rollback behavior. Do not assume destructive changes are reversible.
5. Run generated-app acceptance tests in a disposable, network-isolated sandbox.
6. Run staging smoke tests: health, login, job submission/status, WebSocket auth, generated frontend/backend, and authorized publishing/deployment adapters.
7. Capture baseline latency, error rate, worker queue depth, DB connections, memory, and CPU.
8. Obtain explicit approval for release commit, target resources, migrations, and maintenance window.

## Canary rollout

1. Deploy an immutable image identified by digest to a staging/canary service.
2. Route internal test traffic only; do not point public DNS at it.
3. Observe for at least 30 minutes: 5xx rate, p95 latency, auth failures, worker retries, queue depth, DB pool saturation, and Redis errors.
4. Promote gradually only after canary SLOs and smoke tests pass.
5. Retain the previous image digest and infrastructure configuration.

## Rollback triggers

- Any authentication/authorization regression or cross-user data exposure.
- Any secret appears in logs, generated artifacts, or client responses.
- Sustained 5xx rate above 2% for 5 minutes, p95 latency above 2x baseline for 10 minutes, or queue backlog grows continuously for 10 minutes.
- Database migration errors, data-integrity failures, or production Redis rate limiting becomes unavailable.
- Generated-code sandbox escape, unbounded resource use, or unauthorized external publish/deploy action.

## Rollback procedure

1. Stop promotion and disable new external publishing/deployment actions.
2. Route traffic back to the previous immutable image/configuration.
3. If schema changes are backward-compatible, leave additive columns in place; do not run destructive down migrations during an incident.
4. If a migration is incompatible, restore the pre-migration snapshot into a verified recovery environment and follow the approved data-reconciliation plan.
5. Verify health, login, job retrieval, WebSocket authorization, and queue processing.
6. Preserve logs/traces and incident timeline; notify stakeholders; open a corrective-action issue.
7. Resume only after root cause, regression test, and new approval.

## Recovery objectives to approve

Set explicit RPO and RTO before release. Suggested initial discussion targets: RPO <= 15 minutes and RTO <= 60 minutes. These are proposals, not measured guarantees.