# `AGENTS.md` amendment record

**Date:** 2026-12-08
**Basis:** `AGENTS.md` on `main` as read on 2026-12-07.
**Authority:** lead delegation D-023; the owner directed this amendment on the
current implementation branch.
**State:** applied in the working tree; C2 remains `IN PROGRESS` until the
change is reviewed and merged. This record does not mark any implementation
gate item as passed.

## Scope

The amendment establishes the two v0.2 tracks, keeps their code gated, and
adds security, retention, upload, packaging and verification rules. Every v0.1
rule remains in force unless a new rule is explicitly marked **gated** or
**applies now**. Changes to shared contracts still follow the rule that the
domain/contract document changes before code.

## Applied invariant amendments

1. Invariant 1 now states that model or agent output never answers a request
   about stored facts.
2. Invariant 3 preserves the current v0.1 preview rule (ledger only) and marks
   `staging` writes as gated Track F behavior; preview never writes canonical
   facts.
3. Invariant 8 keeps findings and inferences out of canonical tables and the
   World State. Inference storage in `intelligence`, including policy snapshot,
   input-reference and generator-version provenance, is gated Track G work.
4. Invariant 10 extends the no-leak rule to prompts, completions and agent
   checkpoints once Track G is open.
5. New gated invariants 11–18 govern agent proposals, the action catalog,
   idempotency, dry-run, append-only audit, separation of duties, credential
   boundaries, untrusted input, policy snapshots and deterministic fake-model
   tests.
6. New invariant 19 requires verified identity and workspace membership
   before workspace-scoped requests; it applies to Track F. A workspace URL
   parameter is never authorization.

## Applied rules of work

- Rule 3 requires an ADR for agent-boundary dependencies, including pinned
  version, licence check and what the dependency replaces.
- Rule 5 keeps one migration stream for the `staging`, `intelligence` and
  `gateway` schemas.
- Rule 6 places staging persistence in repositories/services and keeps parsing
  and normalization pure in `app/ingestion`.
- Rule 9 forbids fake-model output in World State and demo data.
- Rule 10 permits orchestration only inside the gated agent boundary and keeps
  vector stores, queues and caches prohibited in v0.2.
- Rules 14–19 cover gated gateway boundaries, ERP adapter prerequisites,
  foundation contract-first work and findings derived only from stored rows
  and the current policy snapshot. Rules 16 (XLSX suspension) and 17 (no real
  customer data) apply now.
- Rule 20 applies now: report exact checks and verification tiers; Tier 2 is
  not verified until GitHub Actions CI is green on the PR.
- Rule 21 gates raw-value redaction to the dedicated retention routine and
  database role.
- Rule 22 applies now: every upload endpoint needs size, concurrency and
  timeout limits, including CSV.
- Rule 23 applies now: source-only deployment from a container built from the
  checkout; no wheel packaging without an ADR.

## Task-card amendments

Every task card must state its **Verification tier** and a one-paragraph
**Tool wrapper** naming the coding tool that will run the card. Cards touching
the agent boundary, gateway or ERP adapters must also include **Threat notes**
and **Gate item**. The task-card template in `AGENTS.md` contains these fields.

## Opening paragraph

`AGENTS.md` now describes v0.2 as governed procurement intelligence, points
to the decision log and entry gate, and names Track F (foundation) and Track G
(governed agents). Code in either track stays blocked until that track's gate
conditions pass.

## Related follow-up work

This amendment establishes rules; it does not implement their runtime
requirements. The gate records remaining work, including XLSX suspension
(P3), upload admission/timeouts/rate limits (S9), source-only packaging (P8),
authentication and membership, and the new schemas. Those items must not be
reported as passed until their evidence is available.

The existing v0.2 plan and intelligence contracts describe a deterministic,
read-only scope that excludes agents, gateway, write-back and ERP integrations.
They must be reconciled against the decision log before the corresponding
Track G implementation begins.
