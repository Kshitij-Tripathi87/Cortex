# v0.2 delivery schedule

**Schedule:** 2026-12-08 to 2027-01-17 (40 calendar days)
**Date:** 2026-12-08
**Governing documents:** `docs/decisions/decision-log.md`,
`docs/architecture/intelligence/entry-gate.md`, `AGENTS.md`

## 1. Assumptions

If an assumption changes, the dates move.

1. No holiday buffer is assumed for 25 December or 1 January.
2. Two to three coding-agent streams run in parallel (hardening,
   contracts-application, Track F). Frontend work is part of the feature stream
   and starts only after its screen/API contract is signed. The tool mix is
   undecided (O-12).
3. The owner reviews pull requests within 24 hours. The lead reviews each one
   against its gate item.
4. Every pull request is green in GitHub Actions (Tier 2) before merge
   (D-032).
5. File paths taken from the external review are unverified (O-16). Every card
   starts with a discovery step and reports `BLOCKED` if the paths differ.
6. ERP candidate comparisons are evidence-based customer discovery; the
   schedule does not assume four sandboxes can be procured within the window.
   Record unavailable environments as evaluation evidence and keep those
   adapters in dry-run.
7. The delivery date is a target, not permission to skip a contract, security
   control or gate. If the selected ERP or production frontend is not ready,
   reduce the pilot scope and do not expose unauthenticated services or use
   real customer data.
8. **One migration stream and one migration owner at a time (AGENTS.md rule
   5).** Database tasks therefore run in series, in this order: F-03
   membership, F-04 audit log (creates the `gateway` schema), F-12 policy
   snapshot, F-08 staging, F-09 actuals, F-10 aliases and unmatched queue,
   F-11 retention, G-01 `intelligence` and the rest of `gateway`.

## 2. Calendar

| Week | Dates | Goal |
|---|---|---|
| 1 | 8–14 Dec | Ratify governing documents, finish P9 and hardening quick wins. Lead drafts C3/C4/C10/C11, the screen/API matrix and the vendor-neutral ERP scorecard. Begin customer discovery; do not select an ERP by familiarity. |
| 2 | 15–21 Dec | Track F opens when its gate passes. Policy loader, membership and OIDC. Sign C5–C9; settle the first frontend/API contracts. Capture comparative evidence and record sandbox availability/access for each of the four ERP candidates. |
| 3 | 22–28 Dec | Audit log, secrets, upload limits and staging; provider interface and fake model. Start the authenticated frontend shell and first real-API slice only after its contracts are signed. |
| 4 | 29 Dec–4 Jan | Actuals, matching, aliases and retention; import/staging and unmatched-queue UI; invariant 10 tests. Track F completes by 3 Jan. G1 opens only when its conditions pass. |
| 5 | 5–11 Jan | G1: deterministic findings first; gateway and agents remain dry-run on the fake model. Build findings/evidence and approval UI against the real APIs. Dry-run end to end by 10 Jan. |
| 6 | 12–17 Jan | Go/no-go on G2, the ERP supported by discovery, restricted pilot access, runbook and buffer. Use real customer data only after security gates. If ERP evidence or any gate is missing, remain in dry-run. |

## 3. Decision points

| Date | Decision |
|---|---|
| 14 Dec | Review initial customer-discovery evidence and all-four-ERP comparison matrix; no default vendor selection. C1/C2 signed; P9 `PASS`. |
| 21 Dec | C1–C11 signed or explicitly deferred; scope shrinks per D-019 if contracts slip. Record ERP evidence gaps, not a familiarity-based selection. |
| 3 Jan | Go/no-go on G1 scope: full (four agents) or reduced (fewer agents and actions); confirm the UI/API vertical slices available for dry-run. |
| 10 Jan | Dry-run end to end. If it fails, all external actions remain disabled; no vendor-specific live write-back. |
| 14 Jan | Go/no-go on G2, selected ERP readiness, restricted access and real-data gates. |

## 4. Tasks

**Class:** Core tasks never slip. Slippable tasks follow the cut line in order:
XLSX isolation, narrative docs, CLI polish.

### Contracts and documents

| ID | Task | Gate item | Tier | Depends on | Window | Class |
|---|---|---|---:|---|---|---|
| C-01 | Owner ratifies and commits the decision log, entry gate and redline | C1 | n/a | none | 9 Dec | Core |
| C-02 | Apply the redline to `AGENTS.md` | C2 | 1 | C-01 | 9–10 Dec | Core |
| C-03a | Read-only baseline report for the lead | C3, C10 | none | none | 9–10 Dec | Core |
| C-03 | Update domain model, system boundaries and known limitations | C3 | 1 | C-02, C-03a | 11–14 Dec | Core |
| C-04 | Policy and finding contract, policy-file schema and retention period | C4 | 1 | C-03 | 12–16 Dec | Core |
| C-05 | Role matrix and workspace membership model | C10 | 1 | C-03 | 11–14 Dec | Core |
| C-06 | Action catalog (two actions, alias approval path) | C5 | 1 | C-04, C-05 | 15–18 Dec | Core |
| C-07 | Gateway specification | C6 | 1 | C-06 | 16–19 Dec | Core |
| C-08 | Agent-boundary ADR | C7 | 1 | C-06 | 17–20 Dec | Core |
| C-09 | Vendor-neutral ERP adapter contract, normalized mappings/capabilities for SAP, Oracle, Dynamics 365 and Odoo; discovery scorecard, no preselected provider | C8 | 1 | C-06, C-03a | 17–21 Dec | Core |
| C-10 | Threat model | C9 | 1 | C-07, C-08 | 18–21 Dec | Core |
| C-11 | Production frontend screen inventory, screen/API matrix, state behavior, live/demo separation and hosting/session boundary | C11 | 1 | C-03, C-05 | 12–16 Dec | Core |

### Hardening (Track H)

| ID | Task | Gate item | Tier | Depends on | Window | Class |
|---|---|---|---:|---|---|---|
| H-01 | Finish `make doctor` | P9 | 1 | none | 9–11 Dec | Core |
| H-02 | CI coverage: measure and enforce the floor | P7 | 2 | none | 10–12 Dec | Core |
| H-03 | Source-only packaging | P8 | 1 | none | 10–11 Dec | Core |
| H-04 | Fix the test-strategy document | D-034 | 1 | none | 9 Dec | Slippable |
| H-05 | CI as merge gate; run Tier 2 | P10 | 2 | H-02 | 12–14 Dec | Core |
| H-06 | Suspend XLSX uploads in code | P3 | 2 | none | 10–13 Dec | Core |
| H-08 | Guard `compare_workbooks.py` behind an explicit opt-in | P3 | 1 | H-06 | 10–12 Dec | Core |
| H-07 | Sanitized CSV fixtures from an available evaluated ERP sandbox; fixture source does not select the pilot vendor | D-030 | 2 | F-01 | 29 Dec–3 Jan | Slippable |

### Track F

Track F opens when C1–C3, C4's schema portion, C10 and P9 are `PASS`;
target opening date is 15 Dec.

| ID | Task | Gate item | Tier | Depends on | Window | Class |
|---|---|---|---:|---|---|---|
| F-01 | Customer-led comparison and sandbox/capability inventory for SAP, Oracle, Microsoft Dynamics 365 and Odoo; no vendor selected absent evidence | P5 | 2 | Track F open, C-09 | 15–17 Dec | Core |
| F-02 | OIDC login, Keycloak test IdP, fail closed | S1 | 2 | C-05 | 15–20 Dec | Core |
| F-03 | Workspace membership, roles and permission tests | S2, S6 | 2 | C-05 | 15–21 Dec | Core |
| F-04 | Append-only audit log; creates `gateway` schema | S3 | 2 | F-03 | 22–24 Dec | Core |
| F-05 | Secrets handling and secret scan in CI | S4 | 2 | none | 22–24 Dec | Core |
| F-06 | Encrypted-volume verification for the pilot machine | S5 | 1 | none | 23–26 Dec | Core |
| F-07 | Upload limits (concurrency, timeouts, rate) | S9 | 2 | F-02 | 24–28 Dec | Core |
| F-12 | Policy loader and append-only snapshot | C4, S8 | 2 | F-04, C-04 | 26–30 Dec | Core |
| F-08 | `staging` schema and import path | P1, P6 | 2 | F-12 | 29 Dec–1 Jan | Core |
| F-09 | Actuals events table, API and CLI | P6 | 2 | F-08 | 30 Dec–2 Jan | Core |
| F-10 | Matching, unmatched queue and alias workflow | P6 | 2 | F-09 | 1–4 Jan | Core |
| F-11 | Retention routine | S8 | 2 | F-12 | 1–4 Jan | Core |
| F-13 | CLI commands (queue, alias, actuals) | none | 1 | F-10 | 2–6 Jan | Slippable (polish) |
| F-14 | Invariant 10 tests (responses, logs, prompts, checkpoints) | S7 | 2 | F-04 | 3–5 Jan | Core |
| F-15 | Production frontend shell: OIDC/session, workspace context, API client, accessible shared loading/empty/error/permission/partial states | C11, S1/S2/S6 | 2 | C-11, F-02, F-03 | 22–28 Dec | Core |
| F-16 | Live-API CSV import and staging workbench, with demo data visibly separate | P6, C11 | 2 | F-08, F-15 | 29 Dec–4 Jan | Core |

### Track G

| ID | Task | Gate item | Tier | Depends on | Window | Class |
|---|---|---|---:|---|---|---|
| G-02 | Model provider interface and fake model | P2 | 1 | C-08 | 22–26 Dec | Core |
| G-01 | `intelligence` schema and remaining `gateway` tables | P1 | 2 | F-04, C-07 | 29 Dec–2 Jan | Core |
| G-03 | Findings engine: four rule-based findings | G1 | 2 | F-12, G-01 | 5–8 Jan | Core |
| G-04 | Gateway: states, idempotency, approvals, kill switch | G1 | 2 | G-01, F-03 | 5–9 Jan | Core |
| G-05 | Common ERP adapter conformance tests and dry-run mappings for evaluated candidates; selected provider only when customer evidence is signed | P5 | 2 | C-09, F-01 | 5–10 Jan | Core |
| G-06 | Document-generation action | G1 | 2 | G-04 | 8–10 Jan | Core |
| G-07 | Agent boundary and LangGraph supervisor, checkpoints in PostgreSQL | G1 | 2 | C-08, G-02 | 6–10 Jan | Core |
| G-08 | Four agents on the fake model | G1 | 2 | G-03, G-07 | 8–11 Jan | Shrinks first |
| G-09 | Prompt-injection and privilege tests | C9 | 2 | G-08 | 10–12 Jan | Core |
| G-10 | End-to-end dry-run on synthetic data | G1 | 2 | G-06, G-08 | 10–12 Jan | Core |
| G-11 | Live write-back through the customer-discovery-selected adapter, only after approval and every G2 gate passes | G2 | 2 | G-10, all gate items, selected sandbox | 13–15 Jan | Shrinks to dry-run |
| G-12 | Findings/evidence and approval-inbox frontend slices wired to signed APIs; no mock-only action controls | G1, C11 | 2 | F-15, G-03, G-04 | 8–12 Jan | Core |

### Pilot

| ID | Task | Gate item | Tier | Depends on | Window | Class |
|---|---|---|---:|---|---|---|
| P-01 | Container from checkout with production frontend and controlled customer-access topology; deployment code remains verified only in its stated environments | O-18/O-19 | 1 | H-03, C-11 | 5–11 Jan | Slippable |
| P-02 | Runbook, README and known-limitations refresh | O-11 | 1 | most | 11–15 Jan | Slippable |
| P-03 | Gate review and sign-off | R1 | n/a | all | 15–16 Jan | Core |
| P-04 | Buffer | none | n/a | none | 16–17 Jan | Core |

## 5. Where this is tight

1. **G1 has eight days (5–12 Jan)** for the findings engine, gateway,
   LangGraph, four agents and adapters. That is the main schedule risk. The
   3 Jan decision point exists to shrink the agent count early.
2. **The migration stream serializes eight database tasks.** A late migration
   moves everything after it.
3. **The review load is about one pull request per task, roughly 45.** If
   review is slower than 24 hours, tasks queue.

## 6. Working agreement

- A card is handed to a coding tool with the wrapper intended to be in
  `task-cards/README.md`. That path was not found in this checkout; verify it
  under O-16/C-03a, and report `BLOCKED` for a card if its required path differs.
- The tool reports with the card's `Output` section: files changed, exact
  commands run and their results, the verification tier reached, and open
  issues.
- Statuses are `NOT STARTED`, `IN PROGRESS`, `BLOCKED`, `PASS`, `DEFERRED`.
  Tier 2 work stays `IN PROGRESS` until CI is green.
- The lead reviews the diff against the card's contract and gate item before
  the owner merges.
