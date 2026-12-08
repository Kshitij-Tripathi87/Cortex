# Cortex decision log

**Date opened:** 2026-12-08
**Target date for the pilot:** 2027-01-17 (40 days from the date above)

## How to read this log

Status words: `Approved`, `Proposed`, `Open`, `Superseded`.

These decisions were made in a planning session between the project owner and
Claude. Under D-023, Claude acted as lead for approving changes to
`AGENTS.md` and the contracts. The owner ratified this log by requesting and merging PR #38; merge commit
`8a185214bf38edf47b2ba36f2c4c8dabc10856fe`. It does not replace the sprint
playbook: where the two disagree, raise it with the owner (see `AGENTS.md`).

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
| D-002 | **Milestone:** harden the v0.1 data foundation and deliver a secure local pilot by 2027-01-17. | Secure foundation before any agent that acts. | Approved |
| D-003 | **Interface:** CLI and API first. No web interface in the near term. | Smaller surface to secure in 40 days. CLI polish may slip (D-019). | Approved |
| D-004 | **Pilot form:** one machine, loopback binding, authentication mandatory even on loopback. Deployment code for the customer's cloud is drafted, not verified. Customers deploy in their own Azure or AWS account; our reference is AWS. | Matches “secure local pilot.” | Approved |
| D-005 | **Deployment model:** private, single-tenant. Workspace scoping (invariant 2) stays on every table. | Single-tenant removes multi-tenant admin work, not the scoping rule. | Approved |
| D-006 | **Agents:** a LangGraph supervisor coordinating four agents: data-quality, findings, action-proposal, document. Behind the entry gate. | Owner's choice of a multi-agent orchestrator. LangGraph is a new dependency and falls under rule 3 and an ADR. | Approved, gated |
| D-007 | **Action catalog v1:** (a) ERP or procurement-system write-back, (b) document generation. | Owner's choice. Write-back is the higher-risk action. | Approved, gated |
| D-008 | **Approvals:** split by action type. ERP write-backs: procurement manager. Documents: project manager. Agent runs are system-initiated with no human requester. The agent's service identity can never approve. | Owner's choice. Accepted risk: a single approver on write-backs (R-03). | Approved |
| D-009 | **ERP targets:** Odoo is the one live write-back target for the pilot. SAP, Dynamics 365 and Oracle get the adapter interface, payload mapping specs and dry-run output, and go live only when a sandbox is confirmed. Sandbox status for the three is unknown and the budget is zero. Odoo is open source and self-hostable. | Limits live integrations to a self-hostable target. | Approved |
| D-010 | **Authentication:** OIDC against the customer's identity provider. Keycloak in Docker as a free test provider. A local stub for unit tests only. Roles: admin, procurement manager, project manager, agent service principal. | Suits bring-your-own-cloud at no cost. | Approved |
| D-011 | **Policy:** thresholds live as code in the customer's deployment repo. At startup the service validates the file, hashes it, and stores an append-only policy snapshot. Every finding references a snapshot. The admin role does not edit policy. | Owner's choice. The snapshot keeps invariant 5 (history append-only) and gives each finding a policy version. | Approved |
| D-012 | **Findings v1 (rule-based):** (1) supplier commitment slips or missing commitments, (2) late or slipping milestones from planned-date revisions, (3) missing or inconsistent data, (4) supplier concentration or single-source exposure. | Owner's choice. All four use stored facts and policy thresholds. | Approved |
| D-013 | **Storage:** three new PostgreSQL schemas in the same database and the same migration stream: `staging`, `intelligence` (findings, policy snapshots, agent runs, action proposals), `gateway` (approvals, executions, audit log). Final layout is confirmed in the agent-boundary ADR. | A hard boundary between facts and inference, and a place for permissions. | Approved, layout to confirm |
| D-014 | **Actuals:** an append-only event table in the canonical model (event type, entity reference, timestamp, source row reference). Sources: carrier tracking data via staging, and direct capture going forward. | Owner's choice. Carrier data is event-shaped and history is never rewritten. | Approved |
| D-015 | **Matching:** exact keys only (PO number, tracking reference), with an unmatched queue. Exit path: report by default with match-rate metrics; fix upstream and re-import where possible; otherwise a human-approved alias mapping, stored append-only with provenance and revoked by a new version. Who approves an alias is open (O-03). | Owner's choice. | Approved |
| D-016 | **Staging:** a `staging` schema in the same PostgreSQL. Raw rows kept as JSONB so mapping rules can be re-run. Raw rows never go into logs or responses. | Replay and provenance. | Approved |
| D-017 | **Scoring parked.** Statistical or probabilistic scores (delay probability, supplier reliability, project schedule risk, cost exposure) wait until actuals accrue. The historical data is mostly planned values, so there are no labels to train or calibrate against. Scores shown now would be invented precision. When revisited: expert priors with explicit uncertainty first. | Avoids unsupported precision. | Approved |
| D-018 | **XLSX uploads suspended** until a resource-isolated reader is available. Ingestion is CSV-only meanwhile. The PR itself was not seen. README, make targets and scripts that mention XLSX need review. | Owner's decision. | Approved |
| D-019 | **Cut line:** if time runs short, these slip first: XLSX isolation, narrative docs, CLI polish. Never slipped: contracts, authentication and roles, audit, gateway, approvals. Breadth can slip, governance cannot. The owner's reference to “docs” was interpreted as narrative docs, not contract documents; rule 4 requires contracts before code. The owner may overrule. | Protects governance under schedule pressure. | Approved |
| D-020 | **Models:** customer-provided keys or models in the customer's cloud. A model provider interface, and a deterministic fake model for development and tests. Zero budget, and no model is available while building. | Supports tests and development without a live provider. | Approved |
| D-021 | **Data protection on the pilot machine:** encrypted database volume; secrets from the OS keychain or environment; no secrets in the repo. Real customer data only after the security items in the entry gate pass. Invariant 10 applies. | Owner's choice. | Approved |
| D-022 | **Execution:** agent-neutral task cards in the `AGENTS.md` format, with a thin prompt wrapper per coding tool. The tool mix is undecided. A mix of tools is expected. | Keeps task definitions tool-neutral. | Approved |
| D-023 | **Lead delegation:** Claude acts as lead for approving changes to `AGENTS.md` and the contracts. The owner remains accountable and ratifies by committing this log. | Owner's instruction. | Approved; ratified by merge commit `8a185214bf38edf47b2ba36f2c4c8dabc10856fe` |
| D-032 | **Verification tiers:** Tier 1 is lint, format-check, typecheck and unit tests. Tier 2 is database-backed API/integration tests, `openapi-check` and `make verify`. A task passes only for tiers it ran; Tier 2 items remain `IN PROGRESS` until GitHub Actions CI is green on the pull request. | Makes verification claims explicit and prevents partial local checks from being reported as a full pass. | Approved; provided in the owner’s 2026-12-08 gate update |

**Decision-log reconciliation:** The supplied gate references D-032, now recorded
above. D-024 through D-031 were not included in the decision-log material in
this checkout; reconcile those IDs with the owner before treating this as a
complete numbered decision history.

## Risk register

| ID | Risk | Impact | Mitigation | Checkpoint |
|---|---|---|---|---|
| R-01 | Scope against 40 days: hardening, auth, staging, actuals, gateway, four agents, ERP write-back. | Late or unsafe delivery. | Governance before breadth; the cut line (D-019); proposed weekly checkpoints in the entry gate. | Weekly |
| R-02 | Sandbox status for SAP, Dynamics 365 and Oracle is unknown. | Live write-back not provable. | Odoo is live (D-009); the rest are dry-run until a sandbox is confirmed. | 2026-12-14 |
| R-03 | A single approver on ERP write-backs. | An error or compromised account approves a bad write. | Dry-run by default, per-action limits in policy, idempotency keys, audit log, and a compensation action in the catalog. | Contract C5 |
| R-04 | No development model; the customer's model arrives late. | Agent behaviour unverified against a real model. | Fake model and provider interface; an evaluation set run once a customer model is available. | Gate P2 |
| R-05 | No actuals yet. | No labels for scoring. | Scoring parked (D-017); actuals capture built (D-014). | Gate P6 |
| R-06 | Real customer data on a prototype. | Data exposure. | Authentication, roles, encrypted volume, secret scan, no real data before security items pass. | Gate S1 to S7 |
| R-07 | XLSX suspended while ERP exports are often XLSX. | Customers cannot import. | Ask customers for CSV exports; track the isolated reader. | 2027-01-03 |
| R-08 | `AGENTS.md` refers to the intelligence plan and contracts; their existence was initially unverified. | Duplicate or conflicting documents. | Verify paths; reconcile the entry gate with the existing file. | Before commit |
| R-09 | Prompt injection: imported rows, carrier data and supplier text are untrusted and may steer an agent. | An agent proposes a harmful action. | Agents have no direct write; the gateway validates every proposal against the catalog; humans approve; untrusted text is delimited as data. | Contract C9 |
| R-10 | Policy changes need a redeploy, so a stale policy may stay in force. | Findings use old thresholds. | Snapshot reference on every finding; startup logs the snapshot id. | Gate C4 |
| R-11 | `AGENTS.md` names the project lead as sole approver of contract changes; lead authority here is delegated. | Authority questions later. | Owner ratifies by committing this log. | Before commit |

## Open items

| ID | Item |
|---|---|
| O-01 | Trigger catalog for system-initiated agent runs (for example: after an import commit, on a schedule). |
| O-02 | Role-to-permission matrix for admin, procurement manager, project manager and the agent service principal. |
| O-03 | Who approves an alias mapping for the unmatched queue. |
| O-04 | Default finding thresholds (slip days, concentration percentage) for the demo policy file. |
| O-05 | Data retention for staging rows, agent runs and the audit log. |
| O-06 | Sandbox status for SAP, Dynamics 365 and Oracle. |
| O-07 | Agent-boundary ADR: path, graph design, checkpoint storage, provider interface. |
| O-08 | ERP adapter contract: writable fields per ERP, compensation per action. |
| O-09 | Approval expiry and what happens to a stale proposal. |
| O-10 | Pilot data source: which customer data, and in what form. |
| O-11 | README and known-limitations updates (agents, XLSX, roles, schemas). |
| O-12 | Which coding tools run the task cards, and their prompt wrappers. |

## Reconciliation note

The repository already contains `docs/architecture/procurement-intelligence-engine-plan.md`
and `docs/architecture/intelligence/`. Those files describe five deterministic
findings and explicitly exclude agents, write-back, gateway and ERP integrations.
They are not duplicates to overwrite silently: reconcile them against D-006
through D-016 and the new contracts, then record which older proposals are
superseded. Until then, the relevant contract and Track G gate items remain
`NOT STARTED`.
