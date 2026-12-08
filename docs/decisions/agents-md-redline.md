# `AGENTS.md` redline

**Date:** 2026-12-08
**Basis:** `AGENTS.md` on `main` as read on 2026-12-07 (119 lines).
**Approval:** approved in principle by the lead (decision D-023). Final merge
into `AGENTS.md` is a separate change by the owner.
**State:** proposed; this file records the redline and does not itself amend
`AGENTS.md`.

## Conventions

- **Gated** marks a rule that applies only once the entry gate for its track
  has passed (`docs/architecture/intelligence/entry-gate.md`). Until then, it
  is a document, not a licence to write code.
- Rule and invariant numbers below are the current ones. New items continue
  the numbering.

## 1. Opening paragraphs

**Current:**

> The next phase, the Procurement Intelligence Engine v0.2, has a plan and
> contracts of its own: `docs/architecture/procurement-intelligence-engine-plan.md`
> and `docs/architecture/intelligence/`. It is gated: read
> `docs/architecture/intelligence/entry-gate.md` before writing any code for it.
> Until that gate has passed and the contracts are signed, the phase consists
> of documents only, and every rule below describes v0.1 as it is.

**Proposed:**

> The next phase, v0.2 (governed procurement intelligence), has a plan and
> contracts of its own: `docs/architecture/procurement-intelligence-engine-plan.md`,
> `docs/architecture/intelligence/` and `docs/decisions/decision-log.md`. It has
> two tracks. Track F (foundation: authentication and roles, audit, staging,
> actuals) and Track G (governed agents: findings, gateway, agents) are each
> gated: read `docs/architecture/intelligence/entry-gate.md` before writing any
> code for either. Until a track's gate items have passed, that track consists
> of documents only. Every rule below describes v0.1 as it is, except rules
> marked **gated**.

**Reason:** foundation work (authentication, staging, actuals) must be able
to start when its own contracts are signed, without waiting for the agent
items.

## 2. Existing invariants

| # | Current wording | Proposed wording | Reason |
|---|---|---|---|
| 1 | “**PostgreSQL is the source of truth.** Responses are projections of stored rows. No fixture, constant or cache answers a request.” | Same, plus: “Model or agent output never answers a request about stored facts.” | Model output must not stand in for a stored row. |
| 3 | “**Preview does not change canonical records.** It writes the ingestion ledger only.” | “**Preview does not change canonical records.** It writes the ingestion ledger and the `staging` schema only.” | Staging holds raw and matched rows before commit. |
| 8 | “**Facts and inference stay apart.** No risk score, lateness, probability or recommendation in a table, a schema or the World State.” | “**Facts and inference stay apart.** No risk score, lateness, probability, finding or recommendation in a canonical table or the World State. Inference lives only in the `intelligence` schema. Every such row records the policy snapshot, the input references and the generator version that produced it. Canonical tables never read it.” | v0.2 must store findings and proposals somewhere. This keeps the original boundary and identifies where inference may live. |
| 10 | “**Nothing leaks.** No secret, SQL, stack trace, path or submitted value in a response; no credentials or row payloads in a log line.” | Same, plus: “This covers model prompts, completions and agent state checkpoints.” | Prompts and checkpoints are new places for leaks. |

Invariants 2, 4, 5, 6, 7 and 9 remain unchanged. Invariant 2 (workspace
scoping) applies to every new table; the pilot is single-tenant, but the rule
stays.

## 3. New invariants (gated)

11. **Agents propose, humans approve, the gateway executes.** No agent calls
    an ERP, writes a canonical table or sends anything directly.
12. **Every action is a catalog entry with a schema.** An action not in the
    catalog is rejected.
13. **Every action carries an idempotency key, runs as a dry-run by default,
    and leaves an append-only audit record** (proposer, approver, input hash,
    policy snapshot, result). Live execution is off unless explicitly enabled.
14. **Separation of duties.** The agent's service principal is never an
    approver. The approver's role must match the action type in the catalog.
    The approver's identity comes from the verified OIDC token, never from a
    request body.
15. **Credentials stay out of agents.** ERP and model credentials are held by
    gateway and provider adapters, read from the OS keychain, environment or
    secret store, and never appear in prompts, agent state, checkpoints or
    logs.
16. **Untrusted input is data, not instructions.** Imported rows, carrier
    data and supplier text are delimited as data in prompts. The gateway never
    trusts agent output.
17. **Policy snapshot.** Finding thresholds come from the customer's
    deployment repo. The service validates the file at startup, hashes it,
    and stores it as an append-only snapshot. Every finding references one.
18. **No live model in tests.** All model access goes through a provider
    interface; tests use a deterministic fake model.

## 4. Existing rules of work

| # | Current wording | Proposed wording | Reason |
|---|---|---|---|
| 3 | “Do not add a dependency without stating the need first; update `uv.lock` in the same commit.” | Same, plus: “A dependency for the agent boundary (for example LangGraph) needs an ADR giving the pinned version, the licence checked, and what it replaces.” | Agent frameworks move quickly and may add many transitive dependencies. |
| 5 | “Do not create a migration unless you are the migration owner for the task. There is one migration stream.” | Same, plus: “The `staging`, `intelligence` and `gateway` schemas are created in the same stream.” | Keeps one migration stream across schemas. |
| 6 | “Do not put SQL in endpoints, HTTP in services, or database access in `app/ingestion`.” | Same, plus: “Staging persistence lives in repositories and services. Parsing and normalising stays pure in `app/ingestion`.” | Staging adds persistence beside ingestion. |
| 9 | “Do not create fake World State data or hard-coded counts.” | Same, plus: “Fake-model output never appears in the World State or the demo data.” | The fake model is a test tool only. |
| 10 | “Do not add an agent, LLM, vector store, queue or cache in this phase.” | “Do not add an agent, LLM or orchestration framework outside the agent boundary, and not before its entry gate has passed. Do not add a vector store, queue or cache in any v0.2 task.” | The owner's decision allows governed agents; the vector store, queue and cache prohibitions remain. |

Rules 1, 2, 4, 7, 8, 11, 12 and 13 remain unchanged.

## 5. New rules of work (gated unless noted)

14. Code in the agent boundary does not import repositories for canonical
    writes. It reaches the outside world only through the gateway interface.
15. Do not add an ERP adapter without a catalog entry, a payload mapping
    spec, dry-run output and a contract test (against Odoo or the mock).
16. **XLSX uploads are suspended** (applies now). Do not enable them. Ingestion
    is CSV-only until an ADR accepts a resource-isolated reader.
17. Do not use real customer data in tests, fixtures, prompts or task cards
    (applies now).
18. Foundation work (actuals events, staging, matching, unmatched queue)
    follows rule 4: the domain document changes first (applies to Track F).
19. Findings are derived only from stored rows and the current policy
    snapshot. No finding is created from model output alone.

## 6. Task card

**Current fields:** Task ID, Objective, Context, Allowed files, Forbidden
files, Contract, Required behavior, Required tests, Acceptance criteria,
Output.

**Proposed addition** (two fields, required for any task that touches the
agent boundary, gateway or ERP adapters):

```markdown
## Threat notes     (untrusted inputs, what could go wrong, how the task prevents it)
## Gate item        (the entry-gate item this task satisfies, for example S3)
```

Plus, for every task card, a one-paragraph **tool wrapper** line naming the
coding tool that will run it. The card itself stays tool-neutral.

## 7. Where the “lead” is mentioned

“Only the lead approves it, and the contract document changes before the
code does.” stays as written. Lead authority for this period is recorded in
the decision log (D-023), not in `AGENTS.md`.

## 8. Other places that contradict the new rules

These are follow-up review targets, not changes made by this redline:

| Place | Issue / action |
|---|---|
| `README.md` | States that v0.1 has no agent, LLM or risk scoring, and mentions XLSX and the one-workspace, no-auth setup. Review once amendments merge. |
| `docs/engineering/known-limitations.md` | Review and add roles, schemas and XLSX suspension. |
| `docs/architecture/domain-model.md` | Add actuals events, staging, unmatched queue and aliases, findings, policy snapshots and gateway tables before code. |
| `docs/architecture/system-boundaries.md` | Add the agent boundary and gateway. |
| `docs/architecture/procurement-intelligence-engine-plan.md` and `docs/architecture/intelligence/` | These paths exist in this checkout. Their current text specifies deterministic, read-only intelligence and excludes agents, gateway, write-back and ERP integrations. Reconcile against the decision log; do not overwrite without recording supersession. |
| `make seed`, `scripts/compare_workbooks.py` and ingestion code/tests | Review XLSX mentions and behavior against rule 16. This draft does not suspend XLSX in code. |

