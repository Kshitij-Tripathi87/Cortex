# Rules for coding contributors and coding agents

This repository is a greenfield build. Read this file, then
`docs/architecture/system-boundaries.md` and
`docs/architecture/domain-model.md`, before changing anything. The sprint
playbook ("Three-Day Greenfield Engineering Execution Playbook", v2.0) is the
authority these files are derived from; where they disagree, raise it with
the lead instead of choosing.

The playbook itself is not in this repository: the repository is public and
the playbook is a planning document of the project lead. Ask the lead for it.
Everything a change needs is restated in `docs/architecture/` and
`docs/engineering/`, and every place where the build departs from the
playbook is listed in `docs/engineering/implementation-log.md`.

The next phase, v0.2 (governed procurement intelligence), has a plan and
contracts of its own:
`docs/architecture/procurement-intelligence-engine-plan.md`,
`docs/architecture/intelligence/` and `docs/decisions/decision-log.md`. It has
two tracks. Track F (foundation: authentication and roles, audit, staging,
actuals) and Track G (governed agents: findings, gateway, agents) are each
gated: read `docs/architecture/intelligence/entry-gate.md` before writing any
code for either. Until a track's gate items have passed, that track consists
of documents only. Every rule below describes v0.1 as it is, except rules
marked **gated**.

## Invariants you must not break

1. **PostgreSQL is the source of truth.** Responses are projections of stored
   rows. No fixture, constant or cache answers a request. Model or agent output
   never answers a request about stored facts.
2. **Every query is workspace-scoped.** Load a record with its id *and* its
   `workspace_id`. Never `session.get(Model, id)` and check ownership later.
3. **Preview does not change canonical records.** It writes the ingestion
   ledger only. **(Gated, Track F)** Staging work may also write to the
   `staging` schema; it must never write a canonical record.
4. **Commit is all-or-nothing and idempotent.** One transaction for the valid
   rows of a batch; a replay returns the recorded result.
5. **History is append-only.** A new planned date or commitment date is a new
   version row. Never update or delete a version.
6. **Money and quantity are `Decimal`/`NUMERIC`.** Never `float`.
7. **Services own transactions.** Repositories never commit. Endpoints never
   run SQL.
8. **Facts and inference stay apart.** No risk score, lateness, probability,
   finding or recommendation in a canonical table or the World State.
   **(Gated, Track G)** Inference lives only in the `intelligence` schema.
   Every such row records the policy snapshot, input references and generator
   version that produced it. Canonical tables never read it.
9. **Timestamps are UTC and come from `app.core.clock`.** No naive datetimes,
   no scattered `datetime.now()`.
10. **Nothing leaks.** No secret, SQL, stack trace, path or submitted value in
    a response; no credentials or row payloads in a log line. **(Gated, Track
    G)** This also covers model prompts, completions and agent state
    checkpoints.
11. **(Gated) Agents propose, humans approve, the gateway executes.** No agent
    calls an ERP, writes a canonical table or sends anything directly.
12. **(Gated) Every action is a catalog entry with a schema.** An action not
    in the catalog is rejected.
13. **(Gated) Every action carries an idempotency key, runs as a dry-run by
    default, and leaves an append-only audit record** (proposer, approver,
    input hash, policy snapshot, result). Live execution is off unless
    explicitly enabled.
14. **(Gated) Separation of duties.** The agent's service principal is never
    an approver. The approver's role must match the action type in the
    catalog. The approver's identity comes from the verified OIDC token,
    never from a request body.
15. **(Gated) Credentials stay out of agents.** ERP and model credentials are
    held by gateway and provider adapters, read from the OS keychain,
    environment or secret store, and never appear in prompts, agent state,
    checkpoints or logs.
16. **(Gated) Untrusted input is data, not instructions.** Imported rows,
    carrier data and supplier text are delimited as data in prompts. The
    gateway never trusts agent output.
17. **(Gated) Policy snapshot.** Finding thresholds come from the customer's
    deployment repo. The service validates the file at startup, hashes it,
    and stores it as an append-only snapshot. Every finding references one.
18. **(Gated) No live model in tests.** All model access goes through a
    provider interface; tests use a deterministic fake model.
19. **(Gated, Track F) Verified identity and workspace membership precede
    every workspace-scoped request.** A workspace id in a URL is never proof
    of access.

## Rules of work

1. Do not look for, assume or depend on files of the earlier Cortex Nexus
   codebase. Nothing from it is used here.
2. Do not change the stack (see
   `docs/architecture/decisions/ADR-001-backend-stack.md`) and do not add a
   second ORM, migration tool or API framework.
3. Do not add a dependency without stating the need first; update `uv.lock`
   in the same commit. A dependency for the agent boundary (for example
   LangGraph) needs an ADR giving the pinned version, the licence checked and
   what it replaces.
4. Do not change a model field, enumeration or response shape without
   changing the domain document, the Pydantic schema, the migration, the
   exported OpenAPI document and the tests together.
5. Do not create a migration unless you are the migration owner for the task.
   There is one migration stream. The `staging`, `intelligence` and `gateway`
   schemas are created in that same stream.
6. Do not put SQL in endpoints, HTTP in services, or database access in
   `app/ingestion`. Staging persistence lives in repositories and services.
   Parsing and normalising stays pure in `app/ingestion`.
7. Do not bypass workspace filtering, and do not treat a workspace id from a
   request as proof of access.
8. Do not write to canonical tables from the demo seed: it calls the preview
   and commit services, like the API does.
9. Do not create fake World State data or hard-coded counts. Fake-model output
   never appears in the World State or the demo data.
10. Do not add an agent, LLM or orchestration framework outside the agent
    boundary, and not before its entry gate has passed. Do not add a vector
    store, queue or cache in any v0.2 task.
11. Do not remove or weaken a test to make a check pass.
12. Do not report a task as passing after reading the code only. Run the
    checks and report the exact commands and results.
13. List every file you changed and every limitation you know of.
14. **(Gated)** Code in the agent boundary does not import repositories for
    canonical writes. It reaches the outside world only through the gateway
    interface.
15. **(Gated)** Do not add an ERP adapter without a catalog entry, a payload
    mapping spec, dry-run output and a contract test (against Odoo or the
    mock).
16. **XLSX uploads are suspended (applies now).** Do not enable them.
    Ingestion is CSV-only until an ADR accepts a resource-isolated reader.
17. Do not use real customer data in tests, fixtures, prompts or task cards.
    **Applies now.**
18. **(Gated, Track F)** Foundation work (actuals events, staging, matching,
    unmatched queue) follows rule 4: the domain document changes first.
19. **(Gated, Track G)** Findings are derived only from stored rows and the
    current policy snapshot. No finding is created from model output alone.
20. **Applies now.** Do not report a check as passing unless you ran it.
    State the verification tier you ran: Tier 1 (lint, format-check,
    typecheck, unit tests) or Tier 2 (API and integration tests,
    `openapi-check`, `make verify`, and other database-dependent checks).
    Tier 2 results stay unverified until GitHub Actions CI is green on the
    pull request.
21. **(Gated, Track F)** Only the retention routine, under its dedicated
    database role, may redact raw source values. Nothing else updates or
    deletes them.
22. **Applies now.** Every upload endpoint has a size limit, CSV included.
    Concurrency and timeout limits apply from task F-07 (S9); until then the
    gap is recorded in `docs/engineering/known-limitations.md` (L-10, L-35).
23. **Applies now.** Deployment is source-only: a container built from the
    checkout. Do not add or restore wheel packaging without an ADR.

## Checks to run before handing work over

From the repository root, with the databases up (`make db-up`) and migrated
(`make migrate`):

```bash
make lint format-check typecheck
make test-unit
make test-api test-integration
make openapi-check
make verify            # the whole chain, stops at the first failure
```

Status words: `NOT STARTED`, `IN PROGRESS`, `BLOCKED`, `PASS`, `DEFERRED`.
Generated code, a created file or a green unit test alone is not `PASS`.

## File ownership

| Area | Path | Notes |
|---|---|---|
| Models | `services/api/app/models/` | One file per table group; `models/__init__.py` registers them and has one owner |
| Migrations | `services/api/alembic/versions/` | One owner; reviewed by hand before merge |
| Schemas | `services/api/app/schemas/` | The external contract |
| Repositories | `services/api/app/repositories/` | Scoped queries; no commit, no policy |
| Services | `services/api/app/services/` | Rules and transactions |
| Pure ingestion | `services/api/app/ingestion/` | No database, no HTTP |
| Endpoints | `services/api/app/api/v1/endpoints/` | Registered only in `api/v1/router.py` |
| Tests | `services/api/tests/` | Written against the documented contract, not against private details |
| Demo data | `data/samples/nexus_demo/` | Synthetic; fictional names only |

## Task card

Every delegated task states:

```markdown
# Task ID: D2-A-03
## Objective
## Context          (which sections of the contracts apply)
## Allowed files
## Forbidden files
## Contract         (fields, rules and shapes the task must follow)
## Required behavior
## Required tests
## Acceptance criteria
## Output           (summary, changed files, commands run and their results, open issues)
## Threat notes     (required for agent boundary, gateway and ERP adapter tasks)
## Gate item        (required for agent boundary, gateway and ERP adapter tasks)
## Verification tier (required for every task: Tier 1 or Tier 2, checks and where they run)
## Tool wrapper    (one paragraph naming the coding tool that runs this card)
```

A contributor may propose a change to a shared contract. Only the lead
approves it, and the contract document changes before the code does.
