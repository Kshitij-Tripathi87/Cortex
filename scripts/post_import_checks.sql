-- Post-import consistency checks for the real-data test (RDT-02, RDT-03).
--
-- WHAT THIS IS
--   Ten read-only checks over the canonical tables and the ingestion ledger.
--   Run them after every import commit in the real-data test; card RDT-03,
--   plan section 12 rule 7.
--
-- IT MAKES NO CHANGES
--   The whole file runs inside `BEGIN TRANSACTION READ ONLY;` and ends with
--   `ROLLBACK;`. A write attempted anywhere inside it is refused by
--   PostgreSQL, and the rollback discards the transaction either way.
--
-- HOW TO RUN IT
--   Development machine, database container from infra/docker-compose.yml:
--
--     docker compose -f infra/docker-compose.yml exec -T postgres \
--         psql -U nexus -d cortex_nexus -v ON_ERROR_STOP=1 \
--              -f - < scripts/post_import_checks.sql
--
--   With the cut-off date made explicit (recommended for the evidence log,
--   so the run says which date it judged "the future" against):
--
--     docker compose -f infra/docker-compose.yml exec -T postgres \
--         psql -U nexus -d cortex_nexus -v ON_ERROR_STOP=1 \
--              -v as_of="$(date +%F)" -f - < scripts/post_import_checks.sql
--
--   `as_of` is the reference date for "an actual date in the future". It
--   defaults to `current_date` when omitted. It is the only parameter.
--
-- HOW TO READ THE OUTPUT
--   Two sections, and they are recorded in two sections of the evidence log.
--
--   INVARIANT      Must return no rows. Any row is a defect in this service,
--                  not a property of the customer's data. Stop and escalate.
--   INFORMATIONAL  Expected to show rows on real data. These rows are the
--                  data-quality list the test exists to produce. They are
--                  findings about the data, never defects in the code.
--
--   A heading with no rows under it is a pass. Record the heading and the
--   row count; there is nothing else to copy.
--
-- WHAT IS PRINTED
--   Counts, labels, entity types and UUIDs only. No names, no natural keys
--   (no supplier or PO codes), no free text and no source cell values: the
--   ledger holds raw customer values (L-23, L-24). To see a record, look it
--   up through the API by the id printed here.
--
--   Plan section 8: the evidence log holds counts, ids and hashes only. Copy
--   the headings, the counts and the ids into it; leave the raw output on
--   screen. Nothing here prints a customer identifier, so the log built from
--   these results stays inside that rule.
--
-- COMPATIBILITY
--   Written for PostgreSQL 16 and expected to behave identically on any 16.x.
--   It uses only standard SQL, JSONB, LATERAL, window-free aggregation and psql
--   variables: nothing that changed between minor releases.
--
--   Measured on 16.2 only. The 16.16 image that infra/docker-compose.yml pins
--   was not run when this file was added (no 16.16 binary was reachable, and
--   building it needed bison). This is therefore an expectation, not a
--   measurement: the first run on the test machine is the real confirmation.
--   If 16.16 rejects anything here, that is a finding, and this comment is what
--   to correct.
--
-- COLUMNS
--   Every table and column named below was read from the migrations in
--   services/api/alembic/versions/ and confirmed against the migrated schema.

BEGIN TRANSACTION READ ONLY;

-- =====================================================================================
-- Reference date for the evidence log
-- =====================================================================================

-- `as_of` is either supplied (any date, e.g. -v as_of="$(date +%F)") or omitted, in
-- which case today is used. It is resolved to a real date once, here, so that the
-- one check that needs it cannot compare a string and so that a malformed date
-- fails loudly and immediately rather than deep inside check 6.
\if :{?as_of}
\else
\set as_of current_date
\endif

SELECT coalesce(nullif(:'as_of', 'current_date')::date, current_date) AS as_of_date \gset

\echo 'Post-import checks. Reference date (as_of_date):' :'as_of_date'

-- The server version goes into the evidence log: the checks were measured on
-- 16.2 and this run is the confirmation on the pinned image (plan condition 8).
SELECT version() AS server_version;


-- =====================================================================================
-- Precondition: the database must already hold something
-- =====================================================================================
--
-- Every check below is "must return no rows" or "report what is there". On a
-- database with nothing imported yet they all pass for the wrong reason: zero
-- defects because there are zero records. A clean run there means "nothing has
-- been imported", not "the import is correct".
--
-- A workspace exists from the moment the seed or the API prepares the database,
-- so the presence of at least one workspace is the signal that this is a
-- migrated, prepared database rather than an empty one. Each check also prints
-- the record counts it looked at, so an empty result can be told apart from a
-- clean one.

SELECT count(*) AS workspaces FROM workspaces;
SELECT count(*) AS milestones FROM milestones;
SELECT count(*) AS ingestion_batches FROM ingestion_batches;

\echo ''
\echo 'If workspaces = 0, STOP: nothing is imported, so every result below is'
\echo 'vacuous. Prepare the workspace and import before judging these checks.'
\echo ''


-- =====================================================================================
-- SECTION 1 OF 2: INVARIANT CHECKS
--   Every one of these must return no rows. A row is a defect.
-- =====================================================================================

\echo ''
\echo '########## INVARIANT CHECKS: expected result is NO ROWS ##########'

-- How much each invariant check actually looked at. A zero-row result over zero
-- rows proves nothing; these counts are what tell the two apart in the log.
\echo '--- Scope of the invariant checks: rows examined (context for every result below)'
SELECT (SELECT count(*) FROM purchase_order_items) AS line_items,
       (SELECT count(*) FROM purchase_orders)      AS purchase_orders,
       (SELECT count(*) FROM milestones)           AS milestones,
       (SELECT count(*) FROM milestone_plan_versions) AS plan_versions,
       (SELECT count(*) FROM supplier_commitment_versions) AS commitments,
       (SELECT count(*) FROM ingestion_rows)       AS ingestion_rows;


-- C1 ---------------------------------------------------------------------------------
-- Purpose : A line item whose equipment belongs to a different project than the
--           purchase order, or whose own project_id disagrees with either parent.
-- Clean   : no rows.
-- Class   : INVARIANT.
-- Note    : The composite foreign keys on purchase_order_items already make this
--           unrepresentable (fk_purchase_order_items_equipment and
--           fk_purchase_order_items_purchase_order each carry project_id), verified
--           in RDT-02. This check is a regression guard: it fires if a future
--           migration drops or narrows one of those keys.
-- A row means: cross-project contamination reached the canonical data.
\echo '--- C1  cross-project purchase-order line items (INVARIANT)'
SELECT i.id                AS line_item_id,
       i.workspace_id,
       i.purchase_order_id,
       i.equipment_id,
       i.project_id        AS item_project,
       po.project_id       AS order_project,
       e.project_id        AS equipment_project
FROM purchase_order_items i
JOIN purchase_orders po ON po.id = i.purchase_order_id
JOIN equipment e        ON e.id  = i.equipment_id
WHERE i.project_id  <> po.project_id
   OR i.project_id  <> e.project_id
   OR po.project_id <> e.project_id
ORDER BY i.id;


-- C2 ---------------------------------------------------------------------------------
-- Purpose : A child row whose workspace_id differs from its parent's, for every
--           child table that carries a workspace link.
-- Clean   : no rows.
-- Class   : INVARIANT.
-- Note    : ingestion_rows has no workspace_id column of its own; it belongs to the
--           workspace of its batch, which is checked by foreign key (batch_id).
-- A row means: workspace isolation is broken at the data layer.
\echo '--- C2  child rows pointing at a parent in another workspace (INVARIANT)'
WITH pairs AS (
    SELECT 'equipment' AS link, 'equipment -> projects' AS relationship,
           e.id AS child_id, e.workspace_id AS child_workspace, p.workspace_id AS parent_workspace
      FROM equipment e JOIN projects p ON p.id = e.project_id
    UNION ALL
    SELECT 'purchase_order', 'purchase_orders -> projects',
           po.id, po.workspace_id, p.workspace_id
      FROM purchase_orders po JOIN projects p ON p.id = po.project_id
    UNION ALL
    SELECT 'purchase_order', 'purchase_orders -> suppliers',
           po.id, po.workspace_id, s.workspace_id
      FROM purchase_orders po JOIN suppliers s ON s.id = po.supplier_id
    UNION ALL
    SELECT 'purchase_order_item', 'purchase_order_items -> purchase_orders',
           i.id, i.workspace_id, po.workspace_id
      FROM purchase_order_items i JOIN purchase_orders po ON po.id = i.purchase_order_id
    UNION ALL
    SELECT 'purchase_order_item', 'purchase_order_items -> equipment',
           i.id, i.workspace_id, e.workspace_id
      FROM purchase_order_items i JOIN equipment e ON e.id = i.equipment_id
    UNION ALL
    SELECT 'milestone', 'milestones -> purchase_orders',
           m.id, m.workspace_id, po.workspace_id
      FROM milestones m JOIN purchase_orders po ON po.id = m.purchase_order_id
    UNION ALL
    SELECT 'supplier_commitment_version', 'supplier_commitment_versions -> purchase_orders',
           v.id, v.workspace_id, po.workspace_id
      FROM supplier_commitment_versions v JOIN purchase_orders po ON po.id = v.purchase_order_id
)
SELECT link, relationship, child_id, child_workspace, parent_workspace
FROM pairs
WHERE child_workspace <> parent_workspace
ORDER BY relationship, child_id;


-- C3 ---------------------------------------------------------------------------------
-- Purpose : Duplicate natural keys within one workspace, per entity.
-- Clean   : no rows.
-- Class   : INVARIANT.
-- Note    : The unique constraints make this impossible through the service; the
--           check covers a restored database, a bulk load or a dropped index.
-- A row means: two records claim one identity, and imports will fight over it.
\echo '--- C3  duplicate natural keys within a workspace (INVARIANT)'
SELECT 'project' AS entity, workspace_id, count(*) AS duplicates
  FROM projects GROUP BY workspace_id HAVING count(*) > 1
UNION ALL
SELECT 'supplier', workspace_id, count(*)
  FROM suppliers GROUP BY workspace_id, supplier_code HAVING count(*) > 1
UNION ALL
SELECT 'equipment', workspace_id, count(*)
  FROM equipment GROUP BY workspace_id, equipment_code HAVING count(*) > 1
UNION ALL
SELECT 'purchase_order', workspace_id, count(*)
  FROM purchase_orders GROUP BY workspace_id, po_number HAVING count(*) > 1
UNION ALL
SELECT 'purchase_order_item', workspace_id, count(*)
  FROM purchase_order_items GROUP BY workspace_id, purchase_order_id, equipment_id
  HAVING count(*) > 1
UNION ALL
SELECT 'milestone', workspace_id, count(*)
  FROM milestones GROUP BY workspace_id, purchase_order_id, milestone_type, sequence_no
  HAVING count(*) > 1
UNION ALL
SELECT 'milestone_plan_version', m.workspace_id, count(*)
  FROM milestone_plan_versions v JOIN milestones m ON m.id = v.milestone_id
  GROUP BY m.workspace_id, v.milestone_id, v.version_no HAVING count(*) > 1
UNION ALL
SELECT 'supplier_commitment_version', workspace_id, count(*)
  FROM supplier_commitment_versions GROUP BY workspace_id, purchase_order_id, version_no
  HAVING count(*) > 1
ORDER BY entity, workspace_id;


-- C4a --------------------------------------------------------------------------------
-- Purpose : A milestone with no plan version. Every milestone gets version 1 when it
--           is created, so a milestone without one has lost its baseline.
-- Clean   : no rows.
-- Class   : INVARIANT.
-- A row means: history is incomplete and the World State will show a null current plan.
\echo '--- C4a milestones with no plan version (INVARIANT)'
SELECT m.id AS milestone_id, m.workspace_id, m.purchase_order_id
FROM milestones m
WHERE NOT EXISTS (
    SELECT 1 FROM milestone_plan_versions v WHERE v.milestone_id = m.id
)
ORDER BY m.id;


-- C5 ---------------------------------------------------------------------------------
-- Purpose : version_no must run 1..n per parent, with no gap and no repeat.
-- Clean   : no rows.
-- Class   : INVARIANT.
-- A row means: the version history has a hole or a doubled version.
\echo '--- C5  version numbering gaps or duplicates (INVARIANT)'
SELECT 'milestone_plan_version' AS table_name,
       milestone_id            AS parent_id,
       count(*)                AS versions,
       min(version_no)         AS lowest,
       max(version_no)         AS highest,
       count(DISTINCT version_no) AS distinct_versions
FROM milestone_plan_versions
GROUP BY milestone_id
HAVING min(version_no) <> 1
    OR max(version_no) <> count(*)
    OR count(DISTINCT version_no) <> count(*)
UNION ALL
SELECT 'supplier_commitment_version',
       purchase_order_id,
       count(*),
       min(version_no),
       max(version_no),
       count(DISTINCT version_no)
FROM supplier_commitment_versions
GROUP BY purchase_order_id
HAVING min(version_no) <> 1
    OR max(version_no) <> count(*)
    OR count(DISTINCT version_no) <> count(*)
ORDER BY table_name, parent_id;


-- C6.1 -------------------------------------------------------------------------------
-- Purpose : The milestone state rules: an actual date belongs to a completed milestone
--           only, and a completed milestone always has one.
-- Clean   : no rows.
-- Class   : INVARIANT (first of the four invariant arms of check 6).
-- A row means: status and actual date disagree about what happened.
\echo '--- C6.1 milestone status and actual date disagree (INVARIANT)'
SELECT id AS milestone_id, workspace_id, status, actual_date
FROM milestones
WHERE (actual_date IS NOT NULL AND status <> 'COMPLETED')
   OR (status = 'COMPLETED' AND actual_date IS NULL)
ORDER BY id;


-- C6.2 -------------------------------------------------------------------------------
-- Purpose : A milestone completed before the purchase order that contains it was
--           issued.
-- Clean   : no rows.
-- Class   : INVARIANT.
-- Note    : An actual date EARLIER than the planned date is not a violation: the work
--           finished early. Only the order of the order and its completion is
--           impossible. (An earlier draft of this check compared actual to planned and
--           flagged 14 legitimate early completions in the seed data.)
-- A row means: impossible chronology.
\echo '--- C6.2 milestone completed before its purchase order was issued (INVARIANT)'
SELECT m.id AS milestone_id, m.workspace_id, m.purchase_order_id,
       m.actual_date, po.issue_date
FROM milestones m
JOIN purchase_orders po ON po.id = m.purchase_order_id
WHERE m.actual_date IS NOT NULL
  AND po.issue_date IS NOT NULL
  AND m.actual_date < po.issue_date
ORDER BY m.id;


-- C6.3 -------------------------------------------------------------------------------
-- Purpose : A planned date earlier than the issue date of the purchase order it plans.
-- Clean   : no rows.
-- Class   : INVARIANT.
-- A row means: a milestone was planned before the order that created it existed.
\echo '--- C6.3 plan version earlier than the purchase order issue date (INVARIANT)'
SELECT v.id AS plan_version_id, v.milestone_id, v.planned_date,
       m.purchase_order_id, po.issue_date
FROM milestone_plan_versions v
JOIN milestones m       ON m.id = v.milestone_id
JOIN purchase_orders po ON po.id = m.purchase_order_id
WHERE po.issue_date IS NOT NULL
  AND v.planned_date < po.issue_date
ORDER BY v.id;


-- C6.4 -------------------------------------------------------------------------------
-- Purpose : An actual date later than the reference date: a completion that has not
--           happened yet.
-- Clean   : no rows.
-- Class   : INVARIANT, against the supplied as_of date.
-- Note    : `as_of` defaults to current_date and is the only parameter in this file.
--           Supply it explicitly (see the header) so the evidence log records which
--           date the run used.
-- A row means: a future date was recorded as an actual completion.
\echo '--- C6.4 actual date after the reference date (INVARIANT)'
SELECT id AS milestone_id, workspace_id, status, actual_date,
       :'as_of_date'::date AS reference_date
FROM milestones
WHERE actual_date IS NOT NULL
  AND actual_date > :'as_of_date'::date
ORDER BY id;


-- C8a --------------------------------------------------------------------------------
-- Purpose : The ingestion batch invariants that the schema states in CHECK constraints:
--           FAILED always carries a failure code, COMMITTED always carries a commit
--           timestamp, and the preview counters add up.
-- Clean   : no rows.
-- Class   : INVARIANT (8's failed-batch arm).
-- Note    : Checked in the database as well as by constraint, because a restored or
--           bulk-loaded database may not have been written through the service.
-- A row means: a batch record that no client can interpret.
\echo '--- C8a batch state, failure code and counters agree (INVARIANT)'
SELECT id AS batch_id, workspace_id, status, failure_code, committed_at,
       total_rows, valid_rows, invalid_rows
FROM ingestion_batches
WHERE (status = 'FAILED'    AND failure_code IS NULL)
   OR (status = 'COMMITTED' AND committed_at IS NULL)
   OR (status <> 'FAILED'   AND failure_code IS NOT NULL)
   OR (status <> 'COMMITTED' AND committed_at IS NOT NULL)
   OR valid_rows + invalid_rows <> total_rows
ORDER BY id;


-- C10 --------------------------------------------------------------------------------
-- Purpose : Orphaned children, and ledger rows whose canonical link points at a record
--           that does not exist.
-- Clean   : no rows.
-- Class   : INVARIANT.
-- Note    : The canonical link cannot be a foreign key (seven target tables), so this
--           is the only thing that verifies it.
-- A row means: broken provenance; a source row names a record that is not there.
\echo '--- C10 orphans and dangling canonical links (INVARIANT)'
SELECT 'purchase_order_item: no purchase order' AS problem,
       i.id AS record_id, i.workspace_id
  FROM purchase_order_items i
 WHERE NOT EXISTS (SELECT 1 FROM purchase_orders po WHERE po.id = i.purchase_order_id)
UNION ALL
SELECT 'milestone: no purchase order', m.id, m.workspace_id
  FROM milestones m
 WHERE NOT EXISTS (SELECT 1 FROM purchase_orders po WHERE po.id = m.purchase_order_id)
UNION ALL
SELECT 'supplier_commitment_version: no purchase order', v.id, v.workspace_id
  FROM supplier_commitment_versions v
 WHERE NOT EXISTS (SELECT 1 FROM purchase_orders po WHERE po.id = v.purchase_order_id)
UNION ALL
SELECT 'milestone_plan_version: no milestone', v.id,
       (SELECT m.workspace_id FROM milestones m WHERE m.id IN (
            SELECT milestone_id FROM milestone_plan_versions x WHERE x.id = v.id))
  FROM milestone_plan_versions v
 WHERE NOT EXISTS (SELECT 1 FROM milestones m WHERE m.id = v.milestone_id)
UNION ALL
SELECT 'ingestion_row: canonical link points nowhere', r.id, b.workspace_id
  FROM ingestion_rows r
  JOIN ingestion_batches b ON b.id = r.batch_id
 WHERE r.canonical_entity_id IS NOT NULL
   AND NOT (
          (r.canonical_entity_type = 'project'
            AND EXISTS (SELECT 1 FROM projects x WHERE x.id = r.canonical_entity_id))
       OR (r.canonical_entity_type = 'supplier'
            AND EXISTS (SELECT 1 FROM suppliers x WHERE x.id = r.canonical_entity_id))
       OR (r.canonical_entity_type = 'equipment'
            AND EXISTS (SELECT 1 FROM equipment x WHERE x.id = r.canonical_entity_id))
       OR (r.canonical_entity_type = 'purchase_order'
            AND EXISTS (SELECT 1 FROM purchase_orders x WHERE x.id = r.canonical_entity_id))
       OR (r.canonical_entity_type = 'purchase_order_item'
            AND EXISTS (SELECT 1 FROM purchase_order_items x WHERE x.id = r.canonical_entity_id))
       OR (r.canonical_entity_type = 'milestone'
            AND EXISTS (SELECT 1 FROM milestones x WHERE x.id = r.canonical_entity_id))
       OR (r.canonical_entity_type = 'supplier_commitment_version'
            AND EXISTS (SELECT 1 FROM supplier_commitment_versions x
                         WHERE x.id = r.canonical_entity_id))
       )
ORDER BY problem, record_id;


-- =====================================================================================
-- SECTION 2 OF 2: INFORMATIONAL CHECKS
--   Expected to show rows on real data. These are the data-quality list, not defects.
--   Copy them into the informational section of the evidence log.
-- =====================================================================================

\echo ''
\echo '########## INFORMATIONAL CHECKS: rows here are DATA FINDINGS, not defects ##########'


-- C4b --------------------------------------------------------------------------------
-- Purpose : Purchase orders with no supplier commitment.
-- Class   : INFORMATIONAL. Not a defect: an order may legitimately have no commitment
--           yet. In the seed data exactly one order has none.
-- Use     : a gap in the customer's data, and an input to the finding contracts.
\echo '--- C4b purchase orders with no commitment version (INFORMATIONAL)'
SELECT po.id AS purchase_order_id, po.workspace_id, po.status
FROM purchase_orders po
WHERE NOT EXISTS (
    SELECT 1 FROM supplier_commitment_versions v WHERE v.purchase_order_id = po.id
)
ORDER BY po.id;


-- C6.5 -------------------------------------------------------------------------------
-- Purpose : Milestones of one purchase order completed out of lifecycle order, for
--           example delivery recorded before dispatch.
-- Class   : INFORMATIONAL. Out-of-order completion is a fact about the world, not a
--           data error; it is recorded and reported, never judged.
-- Use     : a data-quality observation for the debrief.
-- Note    : The rank below is the declaration order of MilestoneType in
--           services/api/app/models/enums.py, which is the single source of truth for
--           lifecycle order. It is written out because SQL cannot read the Python
--           enum. A type that is missing from this list is deliberately dropped from
--           the comparison rather than ranked last: a check must never invent a
--           finding about a milestone type it does not know. When a milestone type is
--           added, add it here in its lifecycle position.
-- A row means: two milestones of one order were completed against their lifecycle order.
\echo '--- C6.5 milestones completed out of lifecycle order (INFORMATIONAL)'
WITH lifecycle(milestone_type, rank) AS (
    VALUES ('PO_ACKNOWLEDGEMENT', 1),
           ('DRAWING_SUBMISSION', 2),
           ('DRAWING_APPROVAL', 3),
           ('MANUFACTURING_START', 4),
           ('FACTORY_ACCEPTANCE_TEST', 5),
           ('DISPATCH', 6),
           ('DELIVERY', 7),
           ('INSTALLATION', 8)
)
SELECT a.purchase_order_id,
       a.id AS earlier_milestone_id, a.milestone_type AS earlier_type,
       a.actual_date AS earlier_date,
       b.id AS later_milestone_id,   b.milestone_type AS later_type,
       b.actual_date AS later_date
FROM milestones a
JOIN milestones b
  ON b.purchase_order_id = a.purchase_order_id
 AND b.id <> a.id
JOIN lifecycle la ON la.milestone_type = a.milestone_type
JOIN lifecycle lb ON lb.milestone_type = b.milestone_type
WHERE a.actual_date IS NOT NULL
  AND b.actual_date IS NOT NULL
  AND a.actual_date < b.actual_date
  AND la.rank > lb.rank
ORDER BY a.purchase_order_id, a.actual_date;


-- C7 ---------------------------------------------------------------------------------
-- Purpose : Counts per entity per workspace, for the evidence log.
-- Class   : INFORMATIONAL. Always returns one row per workspace.
-- Use     : the baseline. Run it before the first import and after every commit; the
--           deltas are the proof of what the import did.
\echo '--- C7  counts per entity per workspace (INFORMATIONAL, always returns rows)'
SELECT w.id AS workspace_id,
       (SELECT count(*) FROM projects p                     WHERE p.workspace_id = w.id) AS projects,
       (SELECT count(*) FROM suppliers s                    WHERE s.workspace_id = w.id) AS suppliers,
       (SELECT count(*) FROM equipment e                    WHERE e.workspace_id = w.id) AS equipment,
       (SELECT count(*) FROM purchase_orders po             WHERE po.workspace_id = w.id) AS purchase_orders,
       (SELECT count(*) FROM purchase_order_items i         WHERE i.workspace_id = w.id) AS purchase_order_items,
       (SELECT count(*) FROM milestones m                   WHERE m.workspace_id = w.id) AS milestones,
       (SELECT count(*) FROM milestone_plan_versions v
          JOIN milestones m ON m.id = v.milestone_id       WHERE m.workspace_id = w.id) AS milestone_plan_versions,
       (SELECT count(*) FROM supplier_commitment_versions v WHERE v.workspace_id = w.id) AS supplier_commitment_versions,
       (SELECT count(*) FROM ingestion_batches b            WHERE b.workspace_id = w.id) AS ingestion_batches,
       (SELECT count(*) FROM ingestion_rows r
          JOIN ingestion_batches b ON b.id = r.batch_id    WHERE b.workspace_id = w.id) AS ingestion_rows
FROM workspaces w
ORDER BY w.id;


-- C8b --------------------------------------------------------------------------------
-- Purpose : Batches that are not COMMITTED, with their age, and every FAILED batch with
--           its failure code.
-- Class   : INFORMATIONAL (8's stale-batch arm). A batch left PREVIEWED is normal
--           between preview and commit; one left for hours means a commit was lost or
--           a client gave up. A FAILED batch is a batch that wrote nothing.
-- Use     : reconcile against the evidence log of batch ids. Plan section 12 rule 4
--           says to read a batch's state before retrying; this is the same question
--           asked of the whole ledger.
\echo '--- C8b unfinished and failed batches, with age (INFORMATIONAL)'
SELECT id AS batch_id, workspace_id, status, failure_code,
       created_at,
       round(extract(epoch FROM (now() - created_at)) / 3600.0, 2) AS age_hours
FROM ingestion_batches
WHERE status <> 'COMMITTED'
ORDER BY created_at;


-- C9 ---------------------------------------------------------------------------------
-- Purpose : Ingestion rows that failed validation, grouped by error code.
-- Class   : INFORMATIONAL. On real data this is the deliverable: the customer's data
--           problems, named and counted.
-- Use     : the debrief list. For the rows behind one code, read the batch through
--           the API (GET /ingestion/{batch_id}); the ledger holds raw source values
--           that must not be copied into the evidence log.
\echo '--- C9  ingestion-row errors by code (INFORMATIONAL)'
SELECT issue->>'code'              AS error_code,
       count(*)                    AS rows,
       count(DISTINCT b.workspace_id) AS workspaces
FROM ingestion_rows r
JOIN ingestion_batches b ON b.id = r.batch_id,
     LATERAL jsonb_array_elements(r.validation_errors) AS issue
GROUP BY issue->>'code'
ORDER BY rows DESC, error_code;


-- =====================================================================================
-- End of checks. Nothing above wrote anything; this discards the read-only transaction.
-- =====================================================================================

\echo ''
\echo 'Done. No changes were made.'

ROLLBACK;
