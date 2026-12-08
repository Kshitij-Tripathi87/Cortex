# v0.2 entry gate: governed procurement intelligence

**Date:** 2026-12-08
**Owner:** project owner
**Lead sign-off:** delegated under D-023; see decision log for ratification state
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
| **G: governed agents** | `intelligence` and `gateway` schemas, findings, gateway, agent boundary, LangGraph supervisor and four agents, ERP adapters | All C items, all S items, and P1–P3 and P7–P10 are `PASS` |

Track G depends on Track F because the gateway cannot record who approved an
action without authentication, roles and the audit log.

### Sequencing and bootstrap work

P1–P3 and P7–P10 include implementation or verification work, yet the Track G
row makes them entry conditions. The owner should confirm which are authorized
bootstrap tasks after the contract/security gates and which are Track G exit
criteria. Until that is explicit, implementation is limited to independently
allowed v0.1 hardening and the explicitly required P9 `make doctor` bootstrap;
no agent-boundary, gateway, ERP feature or new-schema migration work starts.

## 3. Allowed before the gate

Documents only: contracts, ADRs, task cards, test plans and threat notes. No
code in the agent boundary, no new dependency, and no migration for
`intelligence` or `gateway` before the applicable gate. Hardening of existing
v0.1 code and the XLSX suspension are not blocked by this gate. P9 is being
implemented as an explicit Track F prerequisite; it does not authorize other
Track F feature work before C1–C3, C4's policy-file-schema portion and C10
pass.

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
| P3 | XLSX suspension confirmed in code, docs and tests | Test-run output | NOT STARTED |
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
| R1 | Lead sign-off recorded | Sign-off block below | NOT STARTED |
| R2 | Open items O-01 to O-12 resolved or explicitly deferred | Decision log | NOT STARTED |
| R3 | Kill switch: gateway execution is disabled by default and requires an explicit setting; dry-run only until enabled | Test-run output | NOT STARTED |
| R4 | Every task card states its required verification tier | Task cards | NOT STARTED |

## 5. Proposed checkpoints

These are proposals, to be replaced by the ratified 40-day schedule.

| Date | Expectation |
|---|---|
| 2026-12-14 | ERP sandbox status known for SAP, Dynamics 365 and Oracle (O-06); C1 done; C2 and `make doctor` (P9) in progress |
| 2026-12-21 | C3 to C10 signed |
| 2027-01-03 | S1 to S7 `PASS`; Track F code complete |
| 2027-01-10 | Agents run end to end in dry-run on the fake model |
| 2027-01-17 | Secure local pilot |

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

The current repository also accepts XLSX uploads:
`services/api/app/ingestion/readers.py` contains the XLSX reader and
`docs/engineering/known-limitations.md` documents its resource limits. P3 is
not satisfied by the current implementation. The XLSX suspension requires
coordinated changes to runtime behavior, tests, README, known limitations,
make targets and scripts that mention XLSX.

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
| Lead (delegated, D-023) | Claude | — | Proposed; pending owner ratification |
| Project owner | — | — | NOT STARTED |
