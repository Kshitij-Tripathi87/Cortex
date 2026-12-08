# v0.2 entry gate: governed procurement intelligence

**Date:** 2026-12-08
**Owner:** project owner
**Lead sign-off:** recorded under D-023
**Related:** `docs/decisions/decision-log.md`,
`docs/decisions/agents-md-redline.md`
**Gate state:** **NOT PASSED**

This version incorporates the owner-provided gate amendments. The prior
2026-11-20 gate record is summarized at the end as historical evidence; it
does not establish the status of this two-track gate.

## 1. Purpose and verification tiers

v0.2 is gated. This document lists what must be true before code is written,
and what evidence proves it. No item is marked `PASS` from reading code or
from creating a file alone (see `AGENTS.md`, rule 12).

Status words: `NOT STARTED`, `IN PROGRESS`, `BLOCKED`, `PASS`, `DEFERRED`.

**Verification tiers (D-032).** Tier 1 is lint, format-check, typecheck and
unit tests. Tier 2 is everything that needs the database: API and integration
tests, `openapi-check` and `make verify`. A task is `PASS` only for the tiers
it ran. An item that needs Tier 2 stays `IN PROGRESS` until GitHub Actions CI
is green on the pull request.

## 2. Two tracks

| Track | Content | May start coding when |
|---|---|---|
| **F: foundation** | Authentication and roles, append-only audit log, `staging` schema, actuals events, matching and unmatched queue | C1–C3, C4's policy-file-schema portion, C10 and P9 (`make doctor`) are `PASS` |
| **G1: governed agents, dry-run** | Findings engine, gateway state machine (execution disabled), agent boundary and LangGraph supervisor with four agents on the fake model, document generation in dry-run, ERP adapters in dry-run | All C items, S1, S2, S3, S6, P1, P2 and P9 are `PASS` |
| **G2: live execution** | Live ERP write-back (Odoo, and any ERP whose sandbox is confirmed), a real customer model through the provider interface, real customer data | Every item in section 4 is `PASS` |

Track G depends on Track F because the gateway cannot record who approved an
action without authentication, roles and the audit log.

### Sequencing and gate-enabling code

Several gate items are themselves code (S1–S9, P1, P2, P5, P6, P7–P10).
Each may be built once the contract items it depends on are signed. Code that
exercises the agent boundary waits for G1, and anything with an external side
effect waits for G2. The gateway kill switch (R3) remains off until G2; G1
can produce dry-run output only.

## 3. Allowed before the gate

Documents may be written until the contract items a piece of work depends on
are signed. Hardening of existing v0.1 code and the XLSX suspension are not
blocked by this gate.

**Gate-enabling code.** Several gate items are themselves code (S1–S9, P1,
P2, P5, P6, P7–P10). Each may be built once the contract items it depends on
are signed. Code that exercises the agent boundary waits for G1, and anything
with an external side effect waits for G2. The gateway kill switch (R3) is off
until G2, so G1 can only produce dry-run output.

## 4. Gate items

### Contracts (C)

| ID | Item | Evidence | Status |
|---|---|---|---|
| C1 | Decision log approved and committed by the owner | Merge commit `8a185214bf38edf47b2ba36f2c4c8dabc10856fe` for PR #38, merged at the owner's request | PASS |
| C2 | `AGENTS.md` amendments merged | Diff in this branch; merge commit still required | IN PROGRESS |
| C3 | `domain-model.md` updated: actuals events, staging, unmatched queue and aliases, findings, policy snapshots, gateway tables, workspace membership, retention fields | Document diff, reviewed | NOT STARTED |
| C4 | Policy and finding contract signed: four finding types, fields, policy-file schema, snapshot rules, retention period | Signed document | NOT STARTED |
| C5 | Action catalog signed: two actions with payload schemas, risk class, approver role, dry-run output, compensation step | Signed document | NOT STARTED |
| C6 | Gateway spec: states (proposed, pending approval, approved, executing, executed, failed, compensated, rejected, expired), idempotency, audit record, expiry | Signed document | NOT STARTED |
| C7 | Agent-boundary ADR: path, LangGraph usage, supervisor graph and four agents, checkpoint storage in PostgreSQL, model provider interface, trigger catalog; no vector store, queue or cache | ADR merged | NOT STARTED |
| C8 | ERP adapter contract: interface, Odoo mapping, mapping specs for SAP, Dynamics 365 and Oracle | Signed document | NOT STARTED |
| C9 | Threat model: prompt injection, data exfiltration, privilege escalation, replay, stale approval | Document reviewed | NOT STARTED |
| C10 | Role-to-permission matrix for admin, procurement manager, project manager and the agent service principal, and the user-to-workspace membership model | Signed document | NOT STARTED |

### Security (S)

| ID | Item | Evidence | Status |
|---|---|---|---|
| S1 | OIDC login works against Keycloak; token validation fails closed; the local stub is reachable only in tests | Test run output | NOT STARTED |
| S2 | Roles enforced per the matrix, including the rule that the agent principal cannot approve | Permission tests | NOT STARTED |
| S3 | Audit log is append-only: update and delete are rejected at database level | Tests against the database | NOT STARTED |
| S4 | Secrets come from the OS keychain or environment; none in the repo | Secret-scan output | NOT STARTED |
| S5 | Encrypted database volume verified on the pilot machine | Written verification | NOT STARTED |
| S6 | Workspace-scoping tests cover every new table | Test-run output | NOT STARTED |
| S7 | Invariant 10 tests cover responses, logs, prompts and checkpoints | Test-run output | NOT STARTED |
| S8 | Retention routine redacts raw values after the policy period, keeps hashes, runs only under its dedicated database role; tests cover the ledger, `staging` and agent runs | Test-run output | NOT STARTED |
| S9 | Upload limits: concurrency admission, timeouts and rate limits on every upload endpoint; tests assert the limits | Test-run output | NOT STARTED |

### Platform (P)

| ID | Item | Evidence | Status |
|---|---|---|---|
| P1 | Migrations for `staging`, `intelligence` and `gateway` in one stream, reviewed by hand | Review note | NOT STARTED |
| P2 | Model provider interface and a deterministic fake model, with contract tests | Test-run output | NOT STARTED |
| P3 | XLSX suspension confirmed in code, docs and tests | In progress: upload/service guard, README and known-limitations updates, and API/unit tests are in the working tree. `python3 -m compileall` and `git diff --check` passed. `make test-api` could not run because `uv` is unavailable; Tier 2 evidence and green PR CI are still required | IN PROGRESS |
| P4 | `make verify` green on `main` | Exact command output | NOT STARTED |
| P5 | Odoo sandbox in Docker; adapter contract tests pass; dry-run works for the other three ERPs | Test-run output | NOT STARTED |
| P6 | Actuals events and staging import path, with unmatched queue and match-rate report | Test-run output | NOT STARTED |
| P7 | CI runs coverage and enforces the measured floor, with the ratchet toward 95% | CI output | NOT STARTED |
| P8 | Source-only packaging: wheel configuration removed, README states deployment builds a container from the checkout | Diff and README | NOT STARTED |
| P9 | `make doctor` reports prerequisite readiness and the supported verification tier | H-01 report: outputs from minimal and uv-present PATHs; PR CI run 47996815122 passed Tier 1 and the full verification workflow | PASS |
| P10 | GitHub Actions CI is the merge gate and runs Tier 2 | Workflow run | NOT STARTED |

### Process (R)

| ID | Item | Evidence | Status |
|---|---|---|---|
| R1 | Lead sign-off recorded | D-023, as recorded in `docs/decisions/decision-log.md` and confirmed by the owner-provided gate update | PASS |
| R2 | Open items O-01 to O-12 resolved or explicitly deferred | Decision log | NOT STARTED |
| R3 | Kill switch: gateway execution is disabled by default and requires an explicit setting; dry-run only until enabled | Test-run output | NOT STARTED |
| R4 | Every task card states its required verification tier | Task cards | NOT STARTED |

## 5. Delivery schedule

The 40-calendar-day delivery plan, task dependencies, windows, decision points
and working agreement are recorded in
[`40-day-schedule.md`](40-day-schedule.md). That schedule supersedes the
checkpoint proposals previously listed here.

## 6. If the gate does not pass

The cut line in decision D-019 applies. In order: XLSX isolation, narrative
docs and CLI polish slip first; then the number of agents and actions shrinks;
live ERP write-back falls back to dry-run. Contracts, authentication, roles,
audit, gateway and approvals do not slip. A track with any item `BLOCKED`
writes no code for that track.

## 7. Repository reconciliation (2026-12-08)

The planning session initially stated that `docs/architecture/` had not been
read and that the plan/contracts might not exist. Inspection of this checkout
confirmed that the following files do exist:

- `docs/architecture/procurement-intelligence-engine-plan.md`
- `docs/architecture/intelligence/README.md`
- `docs/architecture/intelligence/canonical-input-mapping.md`
- `docs/architecture/intelligence/entry-gate.md` (the prior gate)
- `docs/architecture/intelligence/finding-contract.md`
- `docs/architecture/intelligence/policy-v1.md`
- `docs/architecture/intelligence/task-cards.md`

The existing plan and contracts specify five deterministic findings and a
read-only engine, and explicitly exclude agents, write-back, a gateway and ERP
integrations. D-006 through D-016 describe a materially different scope. C3
through C9 remain `NOT STARTED` until the differences are reviewed, resolved,
and recorded as updated or superseded contracts. The existing contracts have
not been rewritten as part of this update.

The upload endpoint now rejects `.xlsx` filenames and workbook signatures
before a reader runs; `make seed` uses the same service path and inherits the
suspension. The H-05 implementation, tests, README and known-limitations
changes are in the working tree, but API tests could not run locally because
`uv` is unavailable, so P3 remains `IN PROGRESS` pending Tier 2 evidence and
green PR CI. The local `scripts/compare_workbooks.py` utility calls the XLSX
reader directly and is not an upload route; it remains outside the suspension
and must not be used on untrusted/customer workbooks. Its separate
reader-safety path requires follow-up before pilot use.

## 8. Historical gate record (2026-11-20)

The previous version of this file recorded a six-condition gate for PR #28,
which attempted to harden XLSX imports. It documented an independent agent
review with four blocking findings and four additional findings, including
workbook resource-limit regressions; it required a human review, resolution or
acceptance of findings, merge, green `main`, release-gate sign-off, a named
baseline and a model/schema reconciliation. It explicitly said not to merge
PR #28 as part of that work or branch from its unmerged head.

That record compared crafted XLSX cases against the then-current `main` and
PR #28 readers. Its measured results and PR states are historical, not
assertions about GitHub on 2026-12-08. The practical concern remains relevant:
accepting XLSX requires weighing every workbook part before parsing and
resource isolation. D-018 suspends XLSX until an isolated reader is available;
P3 tracks the current implementation change.

## 9. Sign-off

| Role | Name | Date | Decision |
|---|---|---|---|
| Lead (delegated, D-023) | Claude | 2026-12-08 | Signed; see D-023 |
| Project owner | Project owner | 2026-12-08 | Owner-provided gate update |
