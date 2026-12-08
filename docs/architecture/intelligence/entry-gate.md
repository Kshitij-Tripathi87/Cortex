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
| **G2: live execution** | Live ERP write-back through the customer-discovery-selected adapter, a real customer model through the provider interface, real customer data and human-approved decisions | Every item in section 4 is `PASS` |
| **UI: production frontend** | Actual customer application, connected to real APIs feature by feature; demo data remains visibly and technically separate | C11 plus the authentication/authorization and API contracts for each vertical slice are signed; implement a feature only when its backend API capability is available |

Track G depends on Track F because the gateway cannot record who approved an
action without authentication, roles and the audit log.

### Sequencing and gate-enabling code

Several gate items are themselves code (S1–S9, P1, P2, P5, P6, P7–P10).
Each may be built once the contract items it depends on are signed. Code that
exercises the agent boundary waits for G1, and anything with an external side
effect waits for G2. The gateway kill switch (R3) remains off until G2; G1
can produce dry-run output only. The production UI is a cross-track workstream,
not a disconnected prototype: screen/API contracts and their loading, empty,
error, permission and partial-data states are agreed before each integration.
Demo fixtures remain explicitly separate from live API data.

## 3. Allowed before the gate

Documents may be written until the contract items a piece of work depends on
are signed. Hardening of existing v0.1 code and the XLSX suspension are not
blocked by this gate.

**Gate-enabling code.** Several gate items are themselves code (S1–S9, P1,
P2, P5, P6, P7–P10). Each may be built once the contract items it depends on
are signed. Code that exercises the agent boundary waits for G1, and anything
with an external side effect waits for G2. The gateway kill switch (R3) is off
until G2, so G1 can only produce dry-run output. Production UI work is also
contract-first: sign C11 and the relevant API/auth contract before integrating
a feature, and keep any demo data visibly separate from live data.

## 4. Gate items

### Contracts (C)

| ID | Item | Evidence | Status |
|---|---|---|---|
| C1 | Current decision log, including D-037–D-039, approved and committed by the owner | PR #38 ratified the earlier log; these additions remain proposed pending normal review/PR ratification | IN PROGRESS |
| C2 | `AGENTS.md` amendments merged | Diff in this branch; merge commit still required | IN PROGRESS |
| C3 | `domain-model.md` updated: actuals events, staging, unmatched queue and aliases, findings, policy snapshots, gateway tables, workspace membership, retention fields | Document diff, reviewed | NOT STARTED |
| C4 | Policy and finding contract signed: four finding types, fields, policy-file schema, snapshot rules, retention period | Signed document | NOT STARTED |
| C5 | Action catalog signed: two actions with payload schemas, risk class, approver role, dry-run output, compensation step | Signed document | NOT STARTED |
| C6 | Gateway spec: states (proposed, pending approval, approved, executing, executed, failed, compensated, rejected, expired), idempotency, audit record, expiry | Signed document | NOT STARTED |
| C7 | Agent-boundary ADR: path, LangGraph usage, supervisor graph and four agents, checkpoint storage in PostgreSQL, model provider interface, trigger catalog; no vector store, queue or cache | ADR merged | NOT STARTED |
| C8 | Vendor-neutral ERP adapter contract: common normalized data/action protocol, capability and mapping specs for SAP, Oracle, Microsoft Dynamics 365 and Odoo, plus customer-evidence evaluation criteria; no ERP is preselected | Signed document | NOT STARTED |
| C9 | Threat model: prompt injection, data exfiltration, privilege escalation, replay, stale approval | Document reviewed | NOT STARTED |
| C10 | Role-to-permission matrix for admin, procurement manager, project manager and the agent service principal, and the user-to-workspace membership model | Signed document | NOT STARTED |
| C11 | Production frontend contract: screen inventory, screen-to-API matrix, live/demo data separation, loading/empty/error/permission/partial-data states, frontend stack and restricted deployment/session boundaries | Signed document | NOT STARTED |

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
| P3 | XLSX suspension confirmed in code, docs and tests | PR #41 merged at `1ed56726527ecb18978a02e7b06829bc91e258c8`; CI run `48005386762` passed the API, integration, unit, lint, format and type checks, including H-08's opt-in guard | PASS |
| P4 | `make verify` green on `main` | Exact command output | NOT STARTED |
| P5 | Vendor-neutral evaluation of SAP, Oracle, Microsoft Dynamics 365 and Odoo; selected adapter has sandbox/conformance evidence, and unavailable candidates remain dry-run | Customer-discovery scorecard, sandbox record and adapter contract-test output | NOT STARTED |
| P6 | Actuals events and staging import path, with unmatched queue and match-rate report | Test-run output | NOT STARTED |
| P7 | CI runs coverage and enforces the measured floor, with the ratchet toward 95% | CI output | NOT STARTED |
| P8 | Source-only packaging: wheel configuration removed, README states deployment builds a container from the checkout | Diff and README | NOT STARTED |
| P9 | `make doctor` reports prerequisite readiness and the supported verification tier | H-01 report: outputs from minimal and uv-present PATHs; PR CI run 47996815122 passed Tier 1 and the full verification workflow | PASS |
| P10 | GitHub Actions CI is the merge gate and runs Tier 2 | Workflow run | NOT STARTED |

### Process (R)

| ID | Item | Evidence | Status |
|---|---|---|---|
| R1 | Lead sign-off recorded | D-023, as recorded in `docs/decisions/decision-log.md` and confirmed by the owner-provided gate update | PASS |
| R2 | Open items O-01 to O-19 resolved or explicitly deferred | Decision log | NOT STARTED |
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

The existing intelligence plan and contracts describe a five-finding,
read-only engine and explicitly exclude a frontend, agents, write-back, a
gateway and ERP integrations. D-006–D-016 and the Q9/Q10 decisions now set a
different product direction. `docs/architecture/v0.2-product-architecture-blueprint.md`
records the proposed reconciliation: deterministic evidence first, governed
agents alongside it behind G1/G2, a production API-connected frontend, and a
vendor-neutral ERP boundary. The older plan is marked historical; its detailed
finding and data contracts still require review and signature. C3–C11 remain
`NOT STARTED` until reconciled, signed and evidenced.

The XLSX upload suspension and H-08 utility guard were merged in PR #41 at
`1ed56726527ecb18978a02e7b06829bc91e258c8`. CI run `48005386762` passed the
API, integration, unit, lint, format and type checks, so P3 is `PASS`. The
local comparison utility remains an explicit opt-in because its reader is not
resource-isolated; use only workbooks created by the operator.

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
