# v0.2 entry gate: governed procurement intelligence

**Draft date:** 2026-12-08
**Owner:** project owner
**Lead sign-off:** delegated under D-023; pending owner ratification
**Related:** `docs/decisions/decision-log.md`,
`docs/decisions/agents-md-redline.md`
**Gate state:** **NOT PASSED**

If a prior version of this file exists, reconcile it with this draft before
ratification. The existing 2026-11-20 gate record is summarized at the end of
this document as historical evidence; it does not establish the status of
this new two-track gate.

## 1. Purpose

v0.2 is gated. This document lists what must be true before code is written,
and what evidence proves it. No item is marked `PASS` from reading code or
from creating a file alone: an item passes only with the commands run and
their results (see `AGENTS.md`, rule 12).

Status words: `NOT STARTED`, `IN PROGRESS`, `BLOCKED`, `PASS`, `DEFERRED`.

## 2. Two tracks

| Track | Content | May start coding when |
|---|---|---|
| **F: foundation** | Authentication and roles, append-only audit log, `staging` schema, actuals events, matching and unmatched queue | C1–C3, the policy-file-schema portion of C4, and C10 are `PASS` |
| **G: governed agents** | `intelligence` and `gateway` schemas, findings, gateway, agent boundary, LangGraph supervisor and four agents, ERP adapters | All C items, all S items, and P1–P3 are `PASS` |

Track G depends on Track F because the gateway cannot record who approved an
action without authentication, roles and the audit log. Work in either track
remains subject to the current `AGENTS.md`, the approved contracts and the
XLSX suspension (P3).

### Sequencing issue requiring owner resolution

As currently drafted, the Track G start condition includes P1–P3, but P1
requires implementing migrations for `intelligence` and `gateway`, P2
requires implementing the provider interface and fake model, and P3 requires
an implementation change to suspend XLSX. These appear to be implementation
and verification tasks that would otherwise be blocked by the Track G gate.
Before ratification, the owner must confirm whether P1–P3 are (a) authorized
platform prerequisite work after the C and S contract/security gates, or (b)
exit criteria for a later Track G milestone rather than entry criteria. No
agent-boundary, gateway or ERP feature code should start until that sequence
is resolved. This preserves the decision log's intended governance without
silently turning a verification item into permission to code.

## 3. Allowed before the gate

Documents only: contracts, ADRs, task cards, test plans and threat notes. No
code in the agent boundary, no new dependency, and no migration for
`intelligence` or `gateway` before the applicable gate. Hardening existing
v0.1 code and the XLSX suspension are not blocked by this gate, subject to
normal ownership and contract rules.

## 4. Gate items

### Contracts (C)

| ID | Item | Evidence | Status |
|---|---|---|---|
| C1 | Decision log approved and committed by the owner | Commit hash | NOT STARTED |
| C2 | `AGENTS.md` amendments merged | Commit hash and diff | NOT STARTED |
| C3 | `domain-model.md` updated: actuals events, staging, unmatched queue and aliases, findings, policy snapshots, gateway tables | Document diff, reviewed | NOT STARTED |
| C4 | Policy and finding contract signed: four finding types, fields, policy-file schema, snapshot rules | Signed document | NOT STARTED |
| C5 | Action catalog signed: two actions with payload schemas, risk class, approver role, dry-run output, compensation step | Signed document | NOT STARTED |
| C6 | Gateway spec: states (proposed, pending approval, approved, executing, executed, failed, compensated, rejected, expired), idempotency, audit record, expiry | Signed document | NOT STARTED |
| C7 | Agent-boundary ADR: path, LangGraph usage, supervisor graph and four agents, checkpoint storage in PostgreSQL, model provider interface, trigger catalog; no vector store, queue or cache | ADR merged | NOT STARTED |
| C8 | ERP adapter contract: interface, Odoo mapping, mapping specs for SAP, Dynamics 365 and Oracle | Signed document | NOT STARTED |
| C9 | Threat model: prompt injection, data exfiltration, privilege escalation, replay, stale approval | Document reviewed | NOT STARTED |
| C10 | Role-to-permission matrix for admin, procurement manager, project manager and the agent service principal | Signed document | NOT STARTED |

### Security (S)

| ID | Item | Evidence | Status |
|---|---|---|---|
| S1 | OIDC login works against Keycloak; token validation fails closed; the local stub is reachable only in tests | Test run output | NOT STARTED |
| S2 | Roles enforced per the matrix, including the rule that the agent principal cannot approve | Permission-test output | NOT STARTED |
| S3 | Audit log is append-only: update and delete are rejected at database level | Tests against the database | NOT STARTED |
| S4 | Secrets come from the OS keychain or environment; none in the repo | Secret-scan output | NOT STARTED |
| S5 | Encrypted database volume verified on the pilot machine | Written verification | NOT STARTED |
| S6 | Workspace-scoping tests cover every new table | Test-run output | NOT STARTED |
| S7 | Invariant 10 tests cover responses, logs, prompts and checkpoints | Test-run output | NOT STARTED |

### Platform (P)

| ID | Item | Evidence | Status |
|---|---|---|---|
| P1 | Migrations for `staging`, `intelligence` and `gateway` in one stream, reviewed by hand | Review note | NOT STARTED |
| P2 | Model provider interface and a deterministic fake model, with contract tests | Test-run output | NOT STARTED |
| P3 | XLSX suspension confirmed in code, docs and tests | Test-run output | NOT STARTED |
| P4 | `make verify` green on `main` | Exact command output and commit | NOT STARTED |
| P5 | Odoo sandbox in Docker; adapter contract tests pass; dry-run works for the other three ERPs | Test-run output | NOT STARTED |
| P6 | Actuals events and staging import path, with unmatched queue and match-rate report | Test-run output | NOT STARTED |

### Process (R)

| ID | Item | Evidence | Status |
|---|---|---|---|
| R1 | Lead sign-off recorded | Sign-off block below | NOT STARTED |
| R2 | Open items O-01 to O-12 resolved or explicitly deferred | Decision log | NOT STARTED |
| R3 | Kill switch: gateway execution is disabled by default and requires an explicit setting; dry-run only until enabled | Test-run output | NOT STARTED |

## 5. Proposed checkpoints

These are proposals, not completed commitments. Replace them with the
ratified 40-day schedule.

| Date | Expectation |
|---|---|
| 2026-12-14 | ERP sandbox status known for SAP, Dynamics 365 and Oracle (O-06); C1 and C2 done |
| 2026-12-21 | C3 to C10 signed |
| 2027-01-03 | S1 to S7 `PASS`; Track F code complete |
| 2027-01-10 | Agents run end to end in dry-run on the fake model |
| 2027-01-17 | Secure local pilot |

## 6. If the gate does not pass

The cut line in decision D-019 applies. In order: XLSX isolation, narrative
docs and CLI polish slip first; then the number of agents and actions shrinks;
live ERP write-back falls back to dry-run. Contracts, authentication, roles,
audit, gateway and approvals do not slip. A track with any required item
`BLOCKED` writes no code for that track. The sequencing issue in §2 must be
resolved before the gate's entry conditions are treated as executable policy.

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
through C9 therefore remain `NOT STARTED` until the differences are reviewed,
resolved, and recorded as updated or superseded contracts. The files were not
rewritten as part of this gate draft.

The current repository also accepts XLSX uploads: `services/api/app/ingestion/readers.py`
contains the XLSX reader and `docs/engineering/known-limitations.md` documents
its resource limits. P3 is not satisfied by the current implementation. The
XLSX suspension requires coordinated changes to runtime behavior, tests,
README, known limitations, make targets and scripts that mention XLSX.

## 8. Historical gate record (2026-11-20)

The previous version of this file recorded a six-condition gate for PR #28,
which attempted to harden XLSX imports. It documented an independent agent
review with four blocking findings and four additional findings, including
workbook resource-limit regressions; it required a human review, resolution or
acceptance of findings, merge, green `main`, release-gate sign-off, a named
baseline and a model/schema reconciliation. It explicitly said not to merge
PR #28 as part of that work or branch from its unmerged head.

That record also compared crafted XLSX cases against the then-current `main`
and PR #28 readers, and documented protections lost by the PR. Its measured
results and PR states are historical, not assertions about the repository or
GitHub state on 2026-12-08. The old record's practical concern remains
relevant: accepting XLSX requires weighing every workbook part before parsing
and resource isolation. Decision D-018 now suspends XLSX until an isolated
reader is available; P3 tracks the current implementation change.

## 9. Sign-off

| Role | Name | Date | Decision |
|---|---|---|---|
| Lead (delegated, D-023) | Claude | — | Proposed; pending owner ratification |
| Project owner | — | — | NOT STARTED |
