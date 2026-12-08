# Implementation task cards

These cards track bootstrap work needed by the ratified v0.2 gate. Each card
states the verification tier required by D-032 and the corresponding gate
item. They do not authorize work on a gated track unless its entry conditions
are satisfied.

## P9-01 — Local verification readiness diagnostic

### Objective

Add `make doctor` to report whether the repository environment is ready for
Tier 1 or Tier 2 verification, without installing dependencies, changing a
database, or printing credential-bearing configuration.

### Context

`docs/architecture/intelligence/entry-gate.md` P9; decision D-032; `AGENTS.md`
verification and no-leak invariants.

### Allowed files

- `scripts/doctor.py`
- `services/api/tests/unit/test_doctor.py`
- `Makefile`
- `README.md`
- `docs/architecture/intelligence/entry-gate.md`
- `docs/decisions/decision-log.md`
- `docs/decisions/implementation-task-cards.md`

### Forbidden files

Canonical models, migrations, authentication, ingestion behavior, agent or
gateway code, dependencies, and database contents.

### Contract

- Tier 1 readiness requires `uv`, GNU Make, the locked dependency environment
  with Python 3.12, Ruff and mypy.
- Tier 2 additionally requires distinct development and `_test` database
  targets and successful TCP connections to both configured endpoints.
- The diagnostic uses only the standard library and is runnable before
  project dependencies are installed.
- It does not print URLs or credentials. A TCP probe is not evidence that
  PostgreSQL is migrated or that tests pass.
- Missing prerequisites are reported with actionable guidance; the doctor
  command itself exits successfully as a diagnostic.

### Required behavior

`make doctor` prints each prerequisite, Tier 1 and Tier 2 readiness, the
highest ready tier, and the limitation of the TCP-only check. Environment
variables override values from `.env`.

### Required tests

- Valid and malformed database URLs are parsed without exposing credentials.
- Complete mocked prerequisites report Tier 2 ready.
- Database or safe-test-database failures leave Tier 2 not ready while Tier 1
  can remain ready.
- Missing `uv` is reported and cannot yield a ready tier.
- Run the command in two distinct environments before P9 is marked `PASS`.

### Required verification tier

Tier 1 locally: Ruff lint/format, strict typecheck, unit tests, and the
`make doctor` command. Tier 2: GitHub Actions CI green on the pull request.
P9's gate evidence additionally requires command output from two distinct
environments, as stated in the gate.

### Gate item

P9. This is prerequisite/bootstrap work; it does not mean Track F feature
implementation has started.

### Acceptance criteria

- `make doctor` runs with Python's standard library alone and does not install
  packages or change databases.
- Unit tests cover both ready and incomplete environments.
- Output contains no database URL, username or password.
- Two environment outputs and the exact verification results are recorded
  before changing P9 to `PASS`.

### Tool wrapper

Arena Agent Mode coding tool: implement the repository diagnostic with the
standard library, preserve credential secrecy, and do not claim the two-
environment gate evidence before it exists.

### Output

At hand-over: summary, changed files, exact commands and results, tier evidence,
and known limitations.

## C2-01 — Apply the approved `AGENTS.md` redline

### Objective

Apply the owner-provided 2026-12-08 amendment to `AGENTS.md` while preserving
v0.1 invariants and marking v0.2-only behavior as gated.

### Context

`docs/decisions/agents-md-redline.md`, decision D-023, and C2 in
`docs/architecture/intelligence/entry-gate.md`.

### Allowed files

- `AGENTS.md`
- `docs/decisions/agents-md-redline.md`
- `docs/decisions/implementation-task-cards.md`
- `docs/architecture/intelligence/entry-gate.md` (C2 status only)

### Forbidden files

Application code, dependencies, migrations, generated OpenAPI, and changes to
unrelated contracts.

### Contract

The applied rules must match the owner-provided redline. New Track F/G behavior
is marked gated; rules explicitly marked “applies now” are not gated. The
redline record must state that C2 remains in progress until the amendment is
merged.

### Required behavior

The contributor instructions state the two-track gate, all invariants and
rules in the supplied redline, the task-card fields and the existing check
commands without weakening v0.1 requirements.

### Required tests

Review the full diff against the redline; verify all referenced document paths
exist; run `git diff --check`.

### Required verification tier

Tier 1 documentation review: `git diff --check` and path/reference checks.
Tier 2: not applicable; this task changes no executable or database behavior.

### Gate item

C2. The item remains `IN PROGRESS` until a reviewed PR containing the diff is
merged.

### Acceptance criteria

- Every added behavior is marked as gated or applies-now as specified.
- The existing v0.1 rules remain represented.
- The redline record and entry-gate status agree with the working tree.
- `git diff --check` passes.

### Tool wrapper

Arena Agent Mode coding tool: apply the approved redline as a minimal,
reviewable documentation change; do not claim runtime requirements are met by
updating contributor instructions.

### Output

At hand-over: changed files, exact checks and results, C2 status, and runtime
requirements still outstanding.
