# Cortex decision log

**Date opened:** 2026-12-08
**Target date for the pilot:** 2027-01-17 (40 days from the date above)

## How to read this log

Status words: `Approved`, `Proposed`, `Open`, `Superseded`.

The initial decisions were made in a planning session between the project
owner and Claude. Under D-023, Claude acted as lead for approving changes to
`AGENTS.md` and the contracts. The owner ratified the original log by
requesting and merging PR #38 (merge commit
`8a185214bf38edf47b2ba36f2c4c8dabc10856fe`). Entries D-024–D-039 and the
associated risk/open-item updates were added from the owner's 2026-12-08
material; this working-tree update still requires the normal commit/PR
ratification. This log does not replace the sprint playbook: where the two
disagree, raise it with the owner (see `AGENTS.md`).

The original planning-session review covered only `README.md` and
`AGENTS.md`; claims about other files were assumptions. **Repository-path
reconciliation performed 2026-12-08:** the plan and intelligence contract
folder named below do exist. They describe an older, deterministic and
read-only intelligence scope, and materially conflict with several decisions
in this log (notably agents, actions, gateway, and ERP write-back). Those
contracts must be reconciled and signed before their corresponding code gate
can pass. No source code or existing contract has been changed by this
planning-document draft.

## Decisions

| ID | Decision | Rationale | Status |
|---|---|---|---|
| D-001 | **Product direction:** procurement intelligence for critical-equipment projects (the data-centre wedge in the repo). **Customer:** procurement and supply-chain teams across industries. New contracts use industry-neutral vocabulary; data-centre vocabulary stays in the demo data. | Keeps the repo's direction. | Approved |
| D-002 | **Milestone:** harden the v0.1 data foundation and deliver a secure pilot by 2027-01-17. The target is restricted customer access, real customer data after the security gates, and human-approved consequential decisions (D-039). | Secure foundation before any agent that acts. | Approved |
| D-003 | **Interface (historical):** CLI and API first; no web interface in the near term. | This was the original v0.2 interface assumption. | Superseded by D-037 |
| D-004 | **Pilot deployment (existing constraint):** one machine, loopback-bound API, authentication mandatory even on loopback. Deployment code for customer cloud is drafted, not verified. Customers deploy in their own Azure or AWS account; the reference is AWS. Reconcile the loopback-only API with restricted customer access before pilot exposure (O-19). | Secure-by-default deployment; Q9 and D-039 require a real customer-facing application without making an unauthenticated listener public. | Approved with access-topology follow-up O-19 |
| D-005 | **Deployment model:** private, single-tenant. Workspace scoping (invariant 2) stays on every table. | Single-tenant removes multi-tenant admin work, not the scoping rule. | Approved |
| D-006 | **Agents:** a LangGraph supervisor coordinating four agents: data-quality, findings, action-proposal, document. Behind the entry gate. | Owner's choice of a multi-agent orchestrator. LangGraph is a new dependency and falls under rule 3 and an ADR. | Approved, gated |
| D-007 | **Action catalog v1:** (a) ERP or procurement-system write-back, (b) document generation. | Owner's choice. Write-back is the higher-risk action. | Approved, gated |
| D-008 | **Approvals:** split by action type. ERP write-backs: procurement manager. Documents: project manager. Agent runs are system-initiated with no human requester. The agent's service identity can never approve. | Owner's choice. Accepted risk: a single approver on write-backs (R-03). | Approved |
| D-009 | **ERP targets (historical):** Odoo as the only live write-back target, with SAP, Dynamics 365 and Oracle in dry-run only. | Original preference for a self-hostable target. | Superseded by D-038; no candidate is selected until customer discovery and comparative evaluation |
| D-010 | **Authentication:** OIDC against the customer's identity provider. Keycloak in Docker as a free test provider. A local stub for unit tests only. Roles: admin, procurement manager, project manager, agent service principal. | Suits bring-your-own-cloud at no cost. | Approved |
| D-011 | **Policy:** thresholds live as code in the customer's deployment repo. At startup the service validates the file, hashes it, and stores an append-only policy snapshot. Every finding references a snapshot. The admin role does not edit policy. | Owner's choice. The snapshot keeps invariant 5 (history append-only) and gives each finding a policy version. | Approved |
| D-012 | **Findings v1 (rule-based):** (1) supplier commitment slips or missing commitments, (2) late or slipping milestones from planned-date revisions, (3) missing or inconsistent data, (4) supplier concentration or single-source exposure. | Owner's choice. All four use stored facts and policy thresholds. | Approved |
| D-013 | **Storage:** three new PostgreSQL schemas in the same database and the same migration stream: `staging`, `intelligence` (findings, policy snapshots, agent runs, action proposals), `gateway` (approvals, executions, audit log). Final layout is confirmed in the agent-boundary ADR. | A hard boundary between facts and inference, and a place for permissions. | Approved, layout to confirm |
| D-014 | **Actuals:** an append-only event table in the canonical model (event type, entity reference, timestamp, source row reference). Sources: carrier tracking data via staging, and direct capture going forward. | Owner's choice. Carrier data is event-shaped and history is never rewritten. | Approved |
| D-015 | **Matching:** exact keys only (PO number, tracking reference), with an unmatched queue. Exit path: report by default with match-rate metrics; fix upstream and re-import where possible; otherwise a human-approved alias mapping, stored append-only with provenance and revoked by a new version. The project manager approves alias mappings (D-033). | Owner's choice. | Approved |
| D-016 | **Staging:** a `staging` schema in the same PostgreSQL. Raw rows kept as JSONB so mapping rules can be re-run. Raw rows never go into logs or responses. | Replay and provenance. | Approved |
| D-017 | **Scoring parked.** Statistical or probabilistic scores (delay probability, supplier reliability, project schedule risk, cost exposure) wait until actuals accrue. The historical data is mostly planned values, so there are no labels to train or calibrate against. Scores shown now would be invented precision. When revisited: expert priors with explicit uncertainty first. | Avoids unsupported precision. | Approved |
| D-018 | **XLSX uploads suspended** until a resource-isolated reader is available. Ingestion is CSV-only meanwhile. The PR itself was not seen. README, make targets and scripts that mention XLSX need review. | Owner's decision. | Approved |
| D-019 | **Cut line:** if time runs short, these slip first: XLSX isolation, narrative docs, CLI polish. Never slipped: contracts, authentication and roles, audit, gateway, approvals. Breadth can slip, governance cannot. The owner's reference to “docs” was interpreted as narrative docs, not contract documents; rule 4 requires contracts before code. The owner may overrule. | Protects governance under schedule pressure. | Approved |
| D-020 | **Models:** customer-provided keys or models in the customer's cloud. A model provider interface, and a deterministic fake model for development and tests. Zero budget, and no model is available while building. | Supports tests and development without a live provider. | Approved |
| D-021 | **Data protection on the pilot machine:** encrypted database volume; secrets from the OS keychain or environment; no secrets in the repo. Real customer data only after the security items in the entry gate pass. Invariant 10 applies. | Owner's choice. | Approved |
| D-022 | **Execution:** agent-neutral task cards in the `AGENTS.md` format, with a thin prompt wrapper per coding tool. The tool mix is undecided. A mix of tools is expected. | Keeps task definitions tool-neutral. | Approved |
| D-023 | **Lead delegation:** Claude acts as lead for approving changes to `AGENTS.md` and the contracts. The owner remains accountable and ratifies by committing this log. | Owner's instruction. | Approved; ratified by merge commit `8a185214bf38edf47b2ba36f2c4c8dabc10856fe` |
| D-024 | **Review findings adopted as hardening track H (H-01 to H-08).** Source: an external review of repository state, supplied by the owner. The lead has not verified the review's line references or run its tests; each card starts with discovery (O-16). Items map to D-025 through D-034. | Fixes release gaps alongside the v0.2 plan without treating external claims as verified facts. | Approved |
| D-025 | **Workspace membership (external review finding 1; F-03, S2/S6).** Add user-to-workspace membership with per-workspace roles. A workspace id in a URL is never proof of access; tests cover every route. | The review found the URL id is compared only with one configured id. | Approved |
| D-026 | **Upload limits (external review finding 2; F-07, S9).** Add concurrency admission limits, request timeouts and rate limits to every upload endpoint, CSV included. XLSX remains suspended under D-018. Restoring XLSX requires a resource-limited process and tests asserting the limits. A 94 KB workbook was reported to take 57 seconds and 309 MB; this measurement is unverified pending O-16. | Limits resource exhaustion at the upload boundary. | Approved |
| D-027 | **Retention (external review finding 3; F-11/F-12, S8, before customer data).** The retention period is set in the customer policy file (D-011), with a conservative default (proposed: 90 days after commit, to be confirmed in C4). On expiry, raw source values are redacted while hashes and metadata remain. Only the retention routine, under a dedicated database role, may redact. This applies to the ledger, `staging` and agent runs. The audit log stores hashes, never raw rows; canonical facts are never deleted. | Preserves provenance while limiting raw-data retention. | Approved |
| D-028 | **Packaging (H-03, P8).** Source-only for the pilot: remove the misleading wheel configuration and state in README that deployment builds a container from the checkout. | The source tree is the supported deployment unit. | Approved |
| D-029 | **Coverage (H-02, P7).** CI runs coverage and enforces the measured floor, ratcheting toward 95% by the pilot. New gated code meets 95% from the start. The configured 95% floor is not yet enforced. | Prevents coverage from silently regressing. | Approved |
| D-030 | **Fixtures (H-07, P2).** Use sanitized CSV fixtures from an available vendor sandbox, never customer data. The fixture source does not select the pilot ERP; XLSX fixtures wait for the isolated reader. | Provides realistic integration fixtures while XLSX remains suspended, without conflating test setup with vendor choice. | Approved; vendor-specific assumptions superseded by D-038 |
| D-031 | **Preflight (H-01, P9, promoted).** `make doctor` is the first Track F task. It checks Python 3.12, uv, Docker Compose or reachable PostgreSQL, ports, `.env` and database connectivity, and reports which verification tier the environment supports. | Coding-agent sandboxes may lack the toolchain (R-12). | Approved |
| D-032 | **Verification model.** Tier 1 is lint, format-check, typecheck and unit tests. Tier 2 is database-dependent checks (API and integration tests, `openapi-check`, `make verify`). A task is `PASS` only for the tiers it ran. Tier 2 remains unverified until GitHub Actions CI is green on the pull request. CI is the merge gate, and every task card states its required tier. | Makes verification claims explicit and prevents partial local checks from being reported as a full pass. | Approved; provided in the owner’s 2026-12-08 gate update |
| D-033 | **Alias approval.** The project manager approves alias mappings in the unmatched queue. In Track F humans propose aliases through CLI or API; in Track G the data-quality agent may propose through the same endpoint. Approval is append-only and revocable by a new version. Findings and action proposals that depend on an alias show it as evidence. | Resolves O-03 and assigns a human owner for aliases. | Approved |
| D-034 | **Documentation fix (H-04, P3).** Correct `docs/engineering/test-strategy.md` so the historical 37-case run and current 39-case run are not conflated. | A low-cost clarification of verification history. | Approved |
| D-035 | **Track G is split in two.** G1 is dry-run: findings, gateway state machine with execution disabled, agents on the fake model and adapters in dry-run. G1 opens when C1–C10, S1, S2, S3, S6, P1, P2 and P9 pass. G2 is live execution, a real customer model and real customer data, and requires every gate item. The `gateway` schema is created in the Track F audit-log task and extended later. | G1 has no external side effect and gains schedule without weakening governance. | Approved; lead decision, owner may overrule |
| D-036 | **`scripts/compare_workbooks.py` is guarded.** It refuses to run unless `CORTEX_ALLOW_UNSAFE_WORKBOOK_TOOLS=1` is set, warns even then, and no Makefile target sets the variable. The script calls the XLSX reader directly, outside the upload suspension (found during H-06). | Retains the external comparison exercise behind explicit opt-in because the reader is not resource-isolated. | Approved |
| D-037 | **Frontend direction (Q9, selected B).** Build the production-oriented application, not a standalone visual prototype. The frontend connects to real APIs as backend capabilities become available. Define contracts before integration; build incrementally by feature; keep any demo data visibly separate from live data; implement loading, empty, error, permission and partial-data states from the start. | Production product behavior and reliable feature-by-feature delivery. | Approved; owner selected B on 2026-12-08 |
| D-038 | **ERP priority (Q10, selected E).** Evaluate SAP, Oracle, Microsoft Dynamics 365 and Odoo, then select based on customer discovery. Compare target-customer prevalence, procurement/PO data access, API maturity, complexity/licensing, supplier/equipment/delivery/milestone coverage, cost, test environments and realistic fixtures. Do not select a vendor based on developer familiarity alone. | Prevents premature vendor lock-in; motivates a shared normalized procurement contract and common adapter boundary. | Approved; owner selected E on 2026-12-08 |
| D-039 | **Pilot operating condition.** Pilot access is restricted to authorized customer users; real customer data is used only after the security and retention gates pass; consequential decisions remain human-approved. Live ERP execution remains disabled until G2 and its kill-switch/approval conditions pass. | Makes Q9/Q10's production direction consistent with the security, approval and dry-run gates. | Approved as owner-provided product direction, 2026-12-08 |


**Decision-history update (2026-12-08):** The owner-provided schedule and
updated decision material have been incorporated through D-039. O-16 remains
open to verify external-review claims and line references against the
repository; recorded decisions do not make those external claims verified facts.

## Risk register

| ID | Risk | Impact | Mitigation | Checkpoint |
|---|---|---|---|---|
| R-01 | Scope against 40 days: hardening, auth, staging, actuals, gateway, four agents, ERP write-back. | Late or unsafe delivery. | Governance before breadth; the cut line (D-019); proposed weekly checkpoints in the entry gate. | Weekly |
| R-02 | Customer discovery has not selected an ERP among SAP, Oracle, Microsoft Dynamics 365 and Odoo; sandbox and data-access evidence may be incomplete. | Premature lock-in, insufficient procurement coverage or an untestable connector. | Apply D-038's scorecard; keep adapters vendor-neutral and all unselected/unavailable providers in dry-run. | O-06/O-17 |
| R-03 | A single approver on ERP write-backs. | An error or compromised account approves a bad write. | Dry-run by default, per-action limits in policy, idempotency keys, audit log, and a compensation action in the catalog. | Contract C5 |
| R-04 | No development model; the customer's model arrives late. | Agent behaviour unverified against a real model. | Fake model and provider interface; an evaluation set run once a customer model is available. | Gate P2 |
| R-05 | No actuals yet. | No labels for scoring. | Scoring parked (D-017); actuals capture built (D-014). | Gate P6 |
| R-06 | Real customer data on a prototype. | Data exposure. | Authentication, roles, encrypted volume, secret scan, no real data before security items pass. | Gate S1 to S7 |
| R-07 | XLSX suspended while ERP exports are often XLSX. | Customers cannot import. | Ask customers for CSV exports; track the isolated reader. | 2027-01-03 |
| R-08 | The existing intelligence plan and contracts materially conflict with D-006–D-016; their paths are now verified to exist. | Duplicate or conflicting contracts could authorize incompatible implementations. | Reconcile the older read-only scope against the approved decisions and record which contracts are updated or superseded. | C3–C9 |
| R-09 | Prompt injection: imported rows, carrier data and supplier text are untrusted and may steer an agent. | An agent proposes a harmful action. | Agents have no direct write; the gateway validates every proposal against the catalog; humans approve; untrusted text is delimited as data. | Contract C9 |
| R-10 | Policy changes need a redeploy, so a stale policy may stay in force. | Findings use old thresholds. | Snapshot reference on every finding; startup logs the snapshot id. | Gate C4 |
| R-11 | `AGENTS.md` names the project lead as sole approver of contract changes; lead authority here is delegated. | Authority questions later. | Owner ratifies the updated log by committing it; PR #38 ratified the original entries. | Before commit |
| R-12 | Coding-agent sandboxes may lack Python 3.12, uv or PostgreSQL. | A task cannot be fully verified locally, or a false `PASS` is reported. | `make doctor` (D-031), tier model (D-032), and GitHub Actions CI as merge gate. | 2026-12-14 |
| R-13 | The alias approver (project manager) differs from the write-back approver (procurement manager). | A bad alias could point an action at the wrong PO and lead to an ERP write. | Aliases are revocable and shown as evidence in dependent proposals; the write-back approver reviews them. | C5 |
| R-14 | Retention redaction may appear to conflict with an append-only audit log. | Raw data may be retained too long or audit history may be weakened. | Redact raw payload columns only; the audit log stores hashes, never raw rows (D-027). | C3 |
| R-15 | H-06 (XLSX suspension) was merged without lead review, at the owner's request. | A flaw in the boundary check, or a broken `make seed`, may go unnoticed. | Require green CI; run `make seed` or confirm its inputs are CSV; retain a renamed-workbook `.csv` rejection test. | At merge |
| R-16 | A production frontend increases the exposed attack surface and can display stale or synthetic data as live. | Unauthorized access or a misleading procurement decision. | OIDC, per-workspace/role checks, same-origin API, explicit demo separation, state-specific UI tests and restricted deployment before customer access. | C10/C11, S1/S2/S6 |
| R-17 | ERP evaluation may be based on incomplete discovery, marketing claims or unavailable test systems. | Poor coverage, excessive integration cost or a provider choice that cannot be tested. | Score every candidate with evidence and confidence; keep selection open and live writes disabled until a sandbox and G2 proof exist. | O-06/O-17 |
| R-18 | The v0.1 loopback-only API and the customer-accessible pilot frontend have different network assumptions. | A shortcut could expose an unauthenticated API or block legitimate restricted access. | Resolve O-19 and verify the authenticated proxy/session topology before any non-loopback exposure. | Before pilot access |

## Open items

| ID | Item |
|---|---|
| O-01 | Trigger catalog for system-initiated agent runs (for example: after an import commit, on a schedule). |
| O-02 | Role-to-permission matrix for admin, procurement manager, project manager and the agent service principal. |
| O-03 | Resolved by D-033: the project manager approves alias mappings for the unmatched queue. |
| O-04 | Default finding thresholds (slip days, concentration percentage) for the demo policy file. |
| O-05 | Retention approach is decided (D-027); default period and retention of agent runs remain open for C4. |
| O-06 | ERP customer-discovery/evaluation outcome and sandbox status for SAP, Oracle, Microsoft Dynamics 365 and Odoo. No ERP is selected yet (D-038). |
| O-07 | Agent-boundary ADR: path, graph design, checkpoint storage, provider interface. |
| O-08 | ERP adapter contract: writable fields per ERP, compensation per action. |
| O-09 | Approval expiry and what happens to a stale proposal. |
| O-10 | Pilot data source: which customer data, and in what form. |
| O-11 | README and known-limitations updates (agents, XLSX, roles, schemas). |
| O-12 | Which coding tools run the task cards, and their prompt wrappers. |
| O-13 | Default retention period (proposed: 90 days after commit). |
| O-14 | Capabilities of each coding tool's sandbox (Python 3.12, uv, PostgreSQL). |
| O-15 | Measured coverage baseline for the CI floor (D-029). |
| O-16 | Verify the external review's claims and line references against the repository. |
| O-17 | Customer-discovery sample, evaluation evidence and scorecard weighting for the four ERP candidates (D-038). |
| O-18 | Select frontend framework/toolchain and deployment/serving approach through C11; check dependency, licence, accessibility and maintenance cost. |
| O-19 | Reconcile the current loopback-only API with restricted customer access to the production frontend; define and verify origin, proxy, OIDC/session and CSRF boundaries. |

## Reconciliation note

The repository already contains `docs/architecture/procurement-intelligence-engine-plan.md`
and `docs/architecture/intelligence/`. Those files describe five deterministic
findings and explicitly exclude agents, write-back, gateway and ERP integrations.
They are not duplicates to overwrite silently: reconcile them against D-006
through D-016 and the new contracts, then record which older proposals are
superseded. Until then, the relevant contract and Track G gate items remain
`NOT STARTED`.
