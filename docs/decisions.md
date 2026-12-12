# Architecture Decision Records

Record significant architecture decisions here. Keep entries append-only; supersede earlier decisions rather than rewriting their history.

## ADR-001: Require All Applicable Functional Approvals

- Status: Accepted
- Date: 2026-12-12

### Context

Section 6.2 assigns the PLM change coordinator responsibility for reviewing package completeness and coordinating the workflow. Technical assessment belongs to the design, manufacturing, quality and procurement / supplier reviewers as applicable. A coordinator-only approval would bypass those functional reviews and conflict with the human-governed approval checkpoint.

### Decision

An ECO may enter `Approved` only after every required functional reviewer has approved their assigned review task and all blocking validation issues are cleared. Required functions are determined from the change and its affected records. The PLM change coordinator verifies completeness and may reject or request rework, but cannot replace a required functional approval or approve alone. The requester cannot approve their own change. The backend enforces these checks; the AI service cannot approve or release an ECO.

### Consequences

Approval is traceable by reviewer, function and decision, and no single coordinator can bypass required reviews. The workflow must determine required functions, assign review tasks and block approval until all required decisions and validations are complete. This can add review time when several functions are affected.

## ADR-002: Use Date-Based Effectivity and Controlled Lifecycle Transitions

- Status: Accepted
- Date: 2026-12-12

### Context

The prototype needs consistent rules for determining which item revision is current and when BOM structure applies. Lifecycle progression must also be constrained so revisions cannot bypass review or release.

### Decision

Effectivity is date-based only, with inclusive start dates and exclusive end dates. `BOMLine` effectivity determines when a parent-child structure line applies; `ItemRevision` effectivity determines which revision is current. At most one `Released` revision per item may be effective on any date. ItemRevision and DocumentRevision lifecycle transitions are limited to `InWork` to `InReview`, `InReview` to `Released`, and `Released` to either `Superseded` or `Obsolete`. Backend services enforce these rules.

### Consequences

Date-based queries have consistent boundary behavior, and BOM structure effectivity remains distinct from revision effectivity. Validation must detect overlapping effective `Released` revisions for an item. Lifecycle changes that are not listed are rejected unless a future decision explicitly permits them.

## ADR-003: Isolate Structural Defect Fixtures

- Status: Accepted
- Date: 2026-12-12

### Context

F-08 identifies a conflict between keeping the primary demonstration path valid and exercising structural validation failures such as missing BOM children and cycles. Putting intentionally defective records in the clean dataset would cause ordinary analysis and readiness checks to fail.

### Decision

Keep structural validation defects in a separate fixture rooted at `GEARBOX-ASSY-900`. Load the fixture only when the explicit `--with-defects` option is selected. The clean seed and default application path must not include defect-fixture records.

### Consequences

The clean demonstration remains suitable for normal change analysis, while defect cases remain reproducible for validation. Fixture loading and tests must be opt-in and must not mutate or contaminate clean-seed data.

## ADR-004: Enforce Foreign Keys Except During Defect Overlay Import

- Status: Accepted
- Date: 2026-12-12

### Context

F-09 requires normal application data to reject invalid references, while the isolated structural defect fixture needs to represent broken references for validator testing. Disabling constraints globally would undermine data integrity and make invalid records indistinguishable from deliberate fixtures.

### Decision

Keep SQLite foreign-key enforcement enabled on normal application connections. The defect overlay loader is the only exception: it may disable foreign-key enforcement on its own dedicated connection while importing the opt-in defect fixture, and that connection must not be used as a normal application connection. Do not weaken constraints on the default seed or application path.

### Consequences

Normal reads and writes retain database-level referential-integrity checks. Defect tests can load intentionally invalid references without changing application-wide settings; the exception must remain confined to the overlay import path.

## ADR-005: Add ProductConfiguration

- Status: Accepted
- Date: 2026-12-12

### Context

F-04 identifies configurations as required by where-used analysis and Scenario C, but Section 10.2 has no configuration entity.

### Decision

Add `ProductConfiguration` with `config_id`, `name`, `top_item_revision_id` and date-based effectivity. `top_item_revision_id` references the root assembly revision. Configuration identifiers use the `CFG-` family.

### Consequences

The prototype can distinguish named product variants and determine whether a configuration applies on a date. Configuration effectivity follows the shared inclusive-start, exclusive-end date convention.

### Implementation note

For the current prototype iteration, the database is rebuilt from seed files rather than migrated. `app/database/init_db.py` intentionally drops and recreates all ORM tables; seed loading is a separate step. No migration tool is used this month, and the init script must only be run when a rebuild is intended.

## ADR-006: Add ConfigurationItem Membership

- Status: Accepted
- Date: 2026-12-12

### Context

Scenario C and F-04 require reporting affected configurations. A root assembly alone does not provide a direct many-to-many lookup from a configuration to the item revisions selected for it.

### Decision

Add `ConfigurationItem` with composite primary key (`config_id`, `item_revision_id`) and foreign keys to `ProductConfiguration` and `ItemRevision`. Membership represents the item revisions selected for that configuration. `BOMLine` remains authoritative for product structure; membership must agree with the effective BOM expansion and cannot silently replace or contradict BOM relationships.

### Consequences

Configuration impact queries can identify which variants include an affected revision. Validation must check membership against the configuration's root revision, BOM and effectivity.

## ADR-007: Add SupplierPart Approved-Source Records

- Status: Accepted
- Date: 2026-12-12

### Context

Scenario C changes the supplier for a bearing. A `Supplier` record alone cannot say which supplier is approved or under evaluation for a particular item, or for what date range.

### Decision

Add `SupplierPart` with `supplier_id`, `item_id`, `approval_status`, `valid_from` and `valid_to`. Use (`supplier_id`, `item_id`, `valid_from`) as its composite primary key so successive approval periods can be represented. Keep supplier-level status separate from item-specific source approval.

### Consequences

The prototype can trace current and proposed approved sources for Scenario C without inferring approval from the existence of a supplier or material record. Queries must apply validity dates when checking approval at a given date.

## ADR-008: Model Design Links as Revision-Level Relationships

- Status: Accepted
- Date: 2026-12-12

### Context

F-06 requires design-document links to connect specific item revisions to specific document revisions. Linking only base item or document identities would lose revision-level traceability. The product structure also needs a single authoritative representation.

### Decision

Store parent-child BOM structure only in `BOMLine`. Store other typed links in `Relationship`, with an enumerated `relationship_type` and typed endpoints. Design links use `described_by` from `ItemRevision` to `DocumentRevision`; other document-link types use the corresponding document prefixes and revision endpoints defined in `docs/data_dictionary.md`. `supplied_by` connects a supplier-specification `DocumentRevision` to a `Supplier`. Each relationship has a `provenance` value of `stored`, `derived` or `rule`.

### Consequences

Design and other document links retain revision-specific traceability, while BOM traversal has one authoritative source. Validation must enforce the allowed relationship types, endpoint kinds, and document prefixes. Consumers can distinguish explicitly stored links from derived links and rule-generated recommendations by provenance.

## Week 2 ADR Numbering Note

The Week 2 plan assigns ADR-006 through ADR-010 to new decisions, but the committed Week 1 decision log already uses ADR-006 through ADR-008 for configuration membership, supplier-part records and revision-level relationships. This log is append-only, so those accepted decisions keep their IDs. The Day 8 snapshot and determinism decisions are ADR-009 and ADR-010; subsequent Week 2 decisions must use the next unused IDs rather than duplicate or rewrite records. Day 10 impact classification and label errata are therefore recorded as ADR-011 and ADR-012.

The Day 11 plan asks for ADR-009 on validation severity and scoped readiness, but ADR-009 is already accepted above. To preserve the append-only decision history, the Day 11 validation decision is recorded as ADR-013.

## ADR-009: Build the Dependency Graph from a PLM Snapshot

- Status: Accepted
- Date: 2026-12-12

### Context

Graph construction needs all source rows in one adapter-level read without coupling graph logic to SQLAlchemy or persisting a second, potentially stale representation of PLM data.

### Decision

Add `get_snapshot()` as an additive adapter read operation. The graph is rebuilt in memory from the Pydantic `PLMSnapshot`; it is not persisted. Graph nodes use revision-level item and document IDs. `SupplierPart` remains an item-level lookup, not a graph edge. Missing edge endpoints become explicit placeholder nodes with `exists=False`.

### Consequences

Graph code can be tested independently from storage and vendor adapters. Snapshot rows provide a single, auditable input for the graph. The adapter contract gains one read method; existing operations remain unchanged.

## ADR-010: Make Snapshot Hashing and Graph Construction Deterministic

- Status: Accepted
- Date: 2026-12-12

### Context

Impact and validation outputs must be reproducible from the same PLM data, independent of query iteration order.

### Decision

Sort source rows by primary key, use canonical JSON with sorted keys for the SHA-256 snapshot hash, and insert nodes and edges in stable order. The hash covers snapshot data only, not an `as_of` date. Preserve parallel edges by using each BOM-line or relationship row ID as its NetworkX edge key. Graph operations will receive dates explicitly and must not consult wall-clock time.

### Consequences

The same stored rows yield a stable snapshot hash and sorted graph representation. Row identity is retained even when multiple BOM lines share endpoints. Date-specific graph behavior remains an explicit input to later traversal and policy logic.

## ADR-011: Classify Impact Findings Deterministically

- Status: Accepted
- Date: 2026-12-12

### Context

Impact reports must be reproducible and reviewable before an LLM is introduced. Record selection, classification, evidence paths, reviewer routing and revision need must therefore be explicit and testable.

### Decision

Classify a finding as `direct` for one stored relationship or supplier-part lookup, `derived` for deterministic graph or relationship-chain consequences, and `conditional` when a policy or absence rule raises an engineering question. Merge to one finding per target record, retain every distinct path and evidence reference, and apply precedence `direct > derived > conditional`. Findings contain no acceptability or pass/fail verdict.

### Consequences

The policy matrix is versioned separately from engine code and hashed into each report. Reviewers receive deterministic candidates and evidence, while technical adequacy and authorization remain outside impact analysis.

## ADR-012: Freeze Labels and Track Errata

- Status: Accepted
- Date: 2026-12-12

### Context

Impact metrics are meaningful only when the expected findings are independent of policy tuning and corrections remain auditable.

### Decision

Label the ECR-038 holdout before writing the impact policy. Treat scenario labels as frozen; change a label only through a dated entry in `docs/label_errata.md` that records the reason and before/after values. Report metrics against the original labels and, when errata exist, against the corrected labels separately.

### Consequences

The holdout measures whether policy generalizes beyond the three primary scenarios. Scoring scripts may read labels, but application code must not. Label disagreements are reported as metrics and investigated rather than silently tuned away.

### Day 10 raw comparison

The untuned baseline misses `SUP-CAST-001` on ECR-024 and `SPEC-MAT-STL-002` on ECR-031 because neither is reached by a stored dependency or the current general rules. The policy produces extra where-used findings for ECR-031 and ECR-038, and its supplier-change parent classifications and reviewer routes disagree with parts of the ECR-037 labels. The supplier-change absence rule also flags the changed bearing as a conditional design review. These are policy/label questions for later error analysis; no labels or policy rules were changed to improve today's scores.

### Post-run owner review (2026-12-12)

The detailed classification is recorded in `docs/evidence/week2/impact_error_analysis.md`. The review identified two ECR-037 BOM-parent `link_basis` labels that contradicted the documented definition of `derived`; a dated erratum corrects those two values, preserves the original label, and reports original and corrected scores separately. The review also records one engine bug (unconstrained work-instruction candidate selection) and the remaining policy-scope/routing gaps. No policy rules or ECR-038 holdout labels were changed.

## ADR-013: Assign Validation Severity and Scope Readiness to the ECO

- Status: Accepted
- Date: 2026-12-12

### Context

Static validation can find structural or lifecycle issues anywhere in a PLM snapshot, while an ECO changes only a scoped target and affected-record package. Treating every snapshot issue as a blocker would allow an unrelated defect to prevent review of an otherwise separate change. Conversely, silently ignoring an issue that intersects the change scope would undermine controlled approval.

### Decision

Validation rules have stable IDs and configured severities. `BLOCK` issues prevent readiness only when their record set intersects the target or explicitly scoped affected-record package for that ECO. `WARN` issues remain visible for review but do not alone prevent readiness; `INFO` is informational. Severity overrides are rule-level configuration, not record-specific exceptions. Authorization denials are runtime rejections, not static validation findings. The static rule runner evaluates the supplied snapshot; readiness scoping is applied separately to the ECO.

The Day 11 plan labels this decision ADR-009, but that ID is already assigned to the accepted graph-snapshot decision. This decision therefore uses ADR-013 and does not rewrite or duplicate ADR-009.

### Consequences

The validation report can expose all snapshot issues while readiness remains correctly scoped to one change. The future readiness service must use explicit target/affected records and must not hide unrelated diagnostics or whitelist fixture IDs. Rule severities and lifecycle state sets are reviewable configuration and must be covered by tests.

## ADR-014: Apply Scored Impact-Scope Corrections Without Tuning the Holdout

- Status: Accepted
- Date: 2026-12-12

### Context

The raw impact evaluation identified excess structural/conditional findings in
ECR-031 and an emitted target record in ECR-037 that represented missing
evidence rather than a separate record. ECR-038 is reserved as a holdout and
must not guide these changes.

### Decision

Configure material changes without generic where-used expansion and without
the ancestor work-instruction conditional rule. For supplier changes, route
item-revision where-used ancestors to Design and configuration roots to
Procurement/Supplier. Remove the supplier-change missing-interchangeability
absence rule that returned the changed bearing revision itself; keep the
separate work-instruction candidate where specified by policy. Do not alter
ECR-038 labels or use its outcomes to select these changes. Preserve original
labels and the raw scorecard; apply label correction only through the dated
errata.

### Consequences

The current-policy scorecard removes the identified ECR-031 and ECR-037
false positives and aligns ECR-037 reviewer routing. ECR-024 and ECR-031
conditional false negatives remain because the source scenarios lack a
verified link or explicit candidate identity. Two ECR-038 confirmed false
positives remain visible. The policy remains a synthetic prototype decision,
not independent engineering validation; report both raw and revised scores.

## Record template

### ADR-NNN: <short title>

- Status: Proposed | Accepted | Rejected | Superseded
- Date: YYYY-MM-DD

#### Context

What problem or decision prompted this record?

#### Decision

What was decided?

#### Consequences

What trade-offs or follow-up work result from this decision?
