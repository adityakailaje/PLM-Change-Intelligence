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

The Week 2 plan assigns ADR-006 through ADR-010 to new decisions, but the committed Week 1 decision log already uses ADR-006 through ADR-008 for configuration membership, supplier-part records and revision-level relationships. This log is append-only, so those accepted decisions keep their IDs. The Day 8 snapshot and determinism decisions are ADR-009 and ADR-010; subsequent Week 2 decisions must use the next unused IDs rather than duplicate or rewrite records.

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
