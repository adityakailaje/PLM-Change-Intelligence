# Data Dictionary

This file is the single source of truth for the prototype's tables, fields, record IDs, enumerations and integrity rules. It starts with the 14 logical entities in problem statement Section 10.2, retains all of them, and adds three entities for configuration and approved-source coverage. This is a logical schema specification; it does not create seed records.

## Entity Inventory

| Entity | Source | Purpose |
| --- | --- | --- |
| Item | Section 10.2 | Stable identity for a component or assembly. |
| ItemRevision | Section 10.2 | Controlled item version with lifecycle and date effectivity. |
| BOMLine | Section 10.2 | Parent/child item-revision structure and date effectivity. |
| Document | Section 10.2 | Controlled document identity. |
| DocumentRevision | Section 10.2 | Controlled document version. |
| Relationship | Section 10.2, refined by F-06 | Revision-level links between items, documents and suppliers. |
| Supplier | Section 10.2 | Supplier organization/site. |
| ECR | Section 10.2 | Engineering Change Request and intake state. |
| ImpactFinding | Section 10.2, refined by F-10 | Evidence-backed impact label and review routing. |
| ECO | Section 10.2 | Engineering Change Order and approval/implementation state. |
| WorkflowTask | Section 10.2 | Function-specific work assigned for an ECO. |
| Approval | Section 10.2 | Human reviewer decision for an ECO. |
| UserRole | Section 10.2 | Prototype user identity and assigned role; permissions come from the role policy. |
| AuditEvent | Section 10.2 | Immutable record of a state-changing or authorization event. |
| ProductConfiguration | Added for F-04 | Named, date-effective product variant rooted at an item revision. |
| ConfigurationItem | Added for F-04 | Explicit many-to-many membership of item revisions in configurations. |
| SupplierPart | Added for Scenario C | Supplier approval and validity for a specific item. |

## Type Conventions

| Type | Convention |
| --- | --- |
| `TEXT` | UTF-8 string; IDs and enum values are case-sensitive. |
| `INTEGER` | Whole-number count or quantity. |
| `DECIMAL` | Exact numeric engineering value; do not store measured values as floating-point when decimal precision matters. |
| `BOOLEAN` | `true` or `false`. |
| `DATE` | ISO 8601 calendar date (`YYYY-MM-DD`); effectivity is date-based only. |
| `DATETIME` | ISO 8601 UTC timestamp. |
| `JSON` | Structured JSON value, validated against the field's documented shape. |
| `PK` / `FK` | Primary key / foreign key. All non-polymorphic references must have database foreign keys. |

## ID Formats

IDs are stable, uppercase and opaque; never derive identity from a name or silently fuzzy-match a requested ID. Revision identifiers combine the owning record ID and revision code with a dot. The regular expressions below are anchors for the full value.

| Record family | Format / regular expression | Example or notes |
| --- | --- | --- |
| Item | `^[A-Z]+(-[A-Z]+)*-\d{3}$` | `GEARBOX-ASSY-001`, `GBX-HSG-001`. Use `GEARBOX-ASSY-001` as the top-level assembly ID (F-02). |
| Item revision | `^([A-Z]+(?:-[A-Z]+)*-\d{3})\.([A-Z]+)$` | Captures item ID and uppercase revision code; e.g. `GBX-HSG-001.B`. |
| Document | `^(CAD|DRW|SPEC|PP|IP|FEA|WI|PS|CERT|SUP)-[A-Z]+(-[A-Z]+)*-\d{3}$` | `CAD-HSG-001`, `SPEC-MAT-AL-001`, `SUP-CAST-001`. `SUP-` is a supplier-specification document prefix; suppliers use `VND-` (F-03). |
| Document revision | `^((?:CAD|DRW|SPEC|PP|IP|FEA|WI|PS|CERT|SUP)-[A-Z]+(?:-[A-Z]+)*-\d{3})\.([A-Z]+)$` | Captures document ID and uppercase revision code; e.g. `DRW-HSG-001.B`. |
| BOMLine | `^BOM-\d{3}$` | Stable row ID; not a part ID. |
| Relationship | `^REL-\d{3}$` | Stable relationship row ID. |
| Supplier | `^VND-\d{3}$` | Supplier organizations use `VND-`, e.g. `VND-001`. |
| ECR | `^ECR-\d{3}$` | Primary and planned scenario request IDs. |
| ECO | `^ECO-\d{3}$` | Change-order record. |
| ImpactFinding | `^ECR-\d{3}-F\d{3}$` | Stable finding ID scoped to its ECR, e.g. `ECR-024-F001`. |
| WorkflowTask | `^TASK-\d{3}$` | ECO task record. |
| Approval | `^APR-\d{3}$` | Human decision record. |
| AuditEvent | `^AUD-\d{3}$` | Audit record. |
| ProductConfiguration | `^CFG-[A-Z0-9]+-\d{3}$` | E.g. `CFG-STD-001`; configuration IDs are separate from item IDs. |
| ConfigurationItem | Composite PK: (`config_id`, `item_revision_id`) | No independent ID. |
| SupplierPart | Composite PK: (`supplier_id`, `item_id`, `valid_from`) | No independent ID; permits successive approval periods for a supplier/item pair. |
| User | `^u_[a-z0-9_]+$` | E.g. `u_viewer`; lowercase. |
| Role | `^role_[a-z0-9_]+$` | Lowercase snake case. |

Revision codes are uppercase alphabetic and progress `A` through `Z`, then `AA`, `AB`, and so on. They are unique only within their owning item or document. Item and document revision IDs are not interchangeable with their base IDs.

## Entity Fields

Each field is listed with its logical type, nullability/required status, constraints and rationale. “Required” means non-null for a persisted row unless a state-specific note says otherwise.

### Item (original entity 1 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `item_id` | `TEXT` | Yes | PK; item ID format. | `GEAR-INPUT-001` | Stable component or assembly identity. |
| `name` | `TEXT` | Yes | Non-empty. | Gearbox housing | Human-readable name. |
| `category` | `TEXT` | Yes | Enum: `component`, `assembly`. | `component` | Classifies an item as an individual component or an assembly. |
| `description` | `TEXT` | No | None. | Synthetic component description | Synthetic description only. |
| `unit` | `TEXT` | No | Use a documented unit when set. | `mm` | Unit of measure. |
| `owner_function` | `TEXT` | Yes | Must name a recognized review function or documented owning function. | `design` | Used for routing/context. |

### ItemRevision (original entity 2 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `item_revision_id` | `TEXT` | Yes | PK; `<item_id>.<revision_code>`. | `GEARBOX-ASSY-001.C` | E.g. `GEARBOX-ASSY-001.C`. |
| `item_id` | `TEXT` | Yes | FK to `Item.item_id`; unique with `revision_code`. | `GEAR-INPUT-001` | One item can have many revisions. |
| `revision_code` | `TEXT` | Yes | Uppercase alphabetic sequence. | `B` | E.g. `A`, `B`, `C`. |
| `lifecycle_state` | `TEXT` | Yes | Enum: `InWork`, `InReview`, `Released`, `Superseded`, `Obsolete`. | `Released` | Same state set as document revisions. |
| `created_at` | `DATETIME` | Yes | UTC. | `2026-12-12T00:00:00Z` | Creation timestamp. |
| `released_at` | `DATETIME` | No | Required when entering `Released`; immutable after release. | `2026-12-12T00:00:00Z` | Release timestamp. |
| `effectivity_start` | `DATE` | No | Inclusive start date. | `YYYY-MM-DD` | Date-based item-revision effectivity. |
| `effectivity_end` | `DATE` | No | Exclusive end date; later than start when both set. | `YYYY-MM-DD` | Governs which revision is current, not BOM membership. |

### BOMLine (original entity 3 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `bom_line_id` | `TEXT` | Yes | PK; BOMLine ID format. | `BOM-<sequence>` (format only) | Stable relationship row ID. |
| `parent_item_revision_id` | `TEXT` | Yes | FK to `ItemRevision.item_revision_id`. | `GEARBOX-ASSY-001.C` | Parent assembly revision. |
| `child_item_revision_id` | `TEXT` | Yes | FK to `ItemRevision.item_revision_id`. | `GBX-HSG-001.B` | Child part/subassembly revision. |
| `quantity` | `DECIMAL` | Yes | Greater than zero. | `1` | Quantity of child in parent. |
| `find_number` | `TEXT` | No | Do not add a uniqueness constraint that prevents defect fixtures; validation checks duplicates/conflicts by parent, child and find number. | `10` | BOM find number. |
| `effectivity_start` | `DATE` | No | Inclusive start date. | `YYYY-MM-DD` | BOM-line effectivity governs structure membership. |
| `effectivity_end` | `DATE` | No | Exclusive end date; later than start when both set. | `YYYY-MM-DD` | Do not duplicate item-revision effectivity here. |

### Document (original entity 4 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `document_id` | `TEXT` | Yes | PK; document ID format and approved prefix. | `CAD-HSG-001` | `SUP-CAST-001` is a supplier specification document (F-03). |
| `title` | `TEXT` | Yes | Non-empty. | Housing CAD model | Controlled document title. |
| `document_type` | `TEXT` | Yes | Enum: `CAD`, `DRW`, `SPEC`, `PP`, `IP`, `FEA`, `WI`, `PS`, `CERT`, `SUP`; must agree with ID prefix. | `CAD` | Controlled document type. |
| `owner_function` | `TEXT` | Yes | Recognized/documented function. | `design` | Accountable document function. |
| `controlled_flag` | `BOOLEAN` | Yes | Default `true` for controlled technical documents. | `true` | Whether document revision control applies. |

### DocumentRevision (original entity 5 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `document_revision_id` | `TEXT` | Yes | PK; `<document_id>.<revision_code>`. | `CAD-HSG-001.B` | Revision-specific document identifier. |
| `document_id` | `TEXT` | Yes | FK to `Document.document_id`; unique with `revision_code`. | `CAD-HSG-001` | Owning document. |
| `revision_code` | `TEXT` | Yes | Uppercase alphabetic sequence. | `B` | Same convention as item revisions. |
| `lifecycle_state` | `TEXT` | Yes | Enum: `InWork`, `InReview`, `Released`, `Superseded`, `Obsolete`. | `Released` | Same state set as item revisions. |
| `file_uri` | `TEXT` | No | Relative project path or approved URI; no secrets. | `documents/example.pdf` | Synthetic document location. |
| `checksum` | `TEXT` | No | Stable digest when content exists. | Stable digest string | Content integrity reference. |
| `issue_date` | `DATE` | No | Valid date. | `YYYY-MM-DD` | Document issue date. |

### Relationship (original entity 6 of 14; refined by F-06)

The logical Section 10.2 `source_type/id` and `target_type/id` references are implemented using typed nullable foreign-key columns so SQLite can enforce references. Exactly one source and one target column must be populated per row. The selected `relationship_type` must also match those endpoint columns and the document prefix in the relationship rules below; foreign keys alone do not enforce this cross-column rule, so backend validation is required. Design-document links connect an `ItemRevision` to a `DocumentRevision` as required by F-06; process and quality document links also use document revisions. A base item or base document ID is not a substitute for a revision ID. `supplied_by` connects a supplier-specification `DocumentRevision` to a `Supplier`.

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `relationship_id` | `TEXT` | Yes | PK; Relationship ID format. | `REL-<sequence>` (format only) | Stable stored edge ID. |
| `source_item_revision_id` | `TEXT` | One source FK | FK to `ItemRevision.item_revision_id`; mutually exclusive with source document revision. | `GEARBOX-ASSY-001.C` | Use for item-to-document links. |
| `source_document_revision_id` | `TEXT` | One source FK | FK to `DocumentRevision.document_revision_id`; mutually exclusive with source item revision. | `<supplier-specification document revision ID>` | Used for supplier specification to supplier links. |
| `target_document_revision_id` | `TEXT` | One target FK | FK to `DocumentRevision.document_revision_id`; mutually exclusive with target supplier. | `CAD-HSG-001.B` | Target for document relationships. |
| `target_supplier_id` | `TEXT` | One target FK | FK to `Supplier.supplier_id`; mutually exclusive with target document revision. | `VND-005` | Target for `supplied_by`. |
| `relationship_type` | `TEXT` | Yes | Enum: `described_by`, `specified_by`, `manufactured_by`, `inspected_by`, `validated_by`, `instructed_by`, `purchased_per`, `certified_by`, `supplied_by`; endpoint columns and document ID prefix must match the selected type. Enforce this cross-column rule in backend validation. | `described_by` | Canonical stored relationship name. |
| `provenance` | `TEXT` | Yes | Enum: `stored`, `derived`, `rule`. | `stored` | Refinement of Section 10.2 `evidence_source`; tells how the edge was established. |

### Supplier (original entity 7 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `supplier_id` | `TEXT` | Yes | PK; `VND-` supplier ID format. | `VND-005` | Supplier organization/site, not a supplier specification document. |
| `name` | `TEXT` | Yes | Non-empty. | Synthetic supplier name | Supplier organization/site name. |
| `approval_status` | `TEXT` | Yes | Descriptive supplier-level status; item-specific authorization is stored in `SupplierPart`. | `Approved` | Do not treat general status as approval for every item. |
| `commodity` | `TEXT` | No | None. | Casting | Supplier commodity. |
| `site` | `TEXT` | No | None. | Synthetic supplier site | Supplier site. |

### ECR (original entity 8 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `ecr_id` | `TEXT` | Yes | PK; ECR ID format. | `ECR-024` | Request identifier. |
| `requester_id` | `TEXT` | Yes | FK to `UserRole.user_id`. | `u_req` | Requesting user. |
| `target_item_id` | `TEXT` | No at intake; required before analysis | FK to `Item.item_id` when resolved. | `GBX-HSG-001` | Unknown or ambiguous ID causes clarification; never fuzzy-match. |
| `change_type` | `TEXT` | Yes | Controlled value or explicitly captured free-text category. | `dimensional_change` | Change classification. |
| `old_value` | `TEXT` | No | Optional until extracted/confirmed. | `wall thickness: 4 mm` | Current value, not inferred from a similarly named record. |
| `proposed_value` | `TEXT` | No | Optional until extracted/confirmed. | `wall thickness: 5 mm` | Proposed value. |
| `reason` | `TEXT` | No at draft | Required before impact analysis. | Address a structural-rigidity concern. | Missing reason routes to clarification. |
| `effectivity_start` | `DATE` | No at draft | Required when the change specifies a date window. | `YYYY-MM-DD` | Requested date-based effectivity. |
| `effectivity_end` | `DATE` | No | Exclusive end date when applicable. | `YYYY-MM-DD` | Use the same date-window convention as revision/BOM effectivity. |
| `status` | `TEXT` | Yes | Enum: `Draft`, `Submitted`, `NeedsClarification`, `InAnalysis`, `Rejected`, `ConvertedToECO`. | `Draft` | Only transitions listed in `docs/process_map.md` are allowed. |

### ImpactFinding (original entity 9 of 14; refined by F-10/F-11)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `finding_id` | `TEXT` | Yes | PK; `^ECR-\d{3}-F\d{3}$`. | `ECR-024-F001` | Stable finding ID scoped to its originating ECR. |
| `ecr_id` | `TEXT` | Yes | FK to `ECR.ecr_id`. | `ECR-024` | Originating request. |
| `target_record_type` | `TEXT` | Yes | Enum of registered entity types: `Item`, `ItemRevision`, `BOMLine`, `Document`, `DocumentRevision`, `Relationship`, `Supplier`, `ECR`, `ImpactFinding`, `ECO`, `WorkflowTask`, `Approval`, `UserRole`, `AuditEvent`, `ProductConfiguration`, `ConfigurationItem`, `SupplierPart`. Part of a polymorphic reference; not a database FK. | `DocumentRevision` | Type for the polymorphic target. |
| `target_record_id` | `TEXT` | Yes | Must resolve to a row of `target_record_type`; validate both fields together in backend services. Not a database FK. | `CAD-HSG-001.B` | Exact PLM record ID. |
| `link_basis` | `TEXT` | Yes | Enum: `direct`, `derived`, `conditional`. | `direct` | Relationship/evidence basis, independent from revision need. |
| `revision_need` | `TEXT` | Yes | Enum: `confirmed`, `review_required`. | `review_required` | Whether a revision/update is known to be required. A direct link can be `review_required` (e.g. `PP-CAST-001`). |
| `reviewer_function` | `TEXT` | Yes | Enum: `design`, `manufacturing`, `quality`, `procurement_supplier`. | `design` | Required accountable function. |
| `relationship_path` | `JSON` | Yes | Ordered traversal steps, each containing `relationship_id`, `relationship_type`, `from_record_id`, and `to_record_id`; backend validation must resolve each referenced relationship and record. Keep this to graph topology, not copied record details or evidence citations. | Ordered list of relationship steps | Explainability path. JSON references are not database FKs. |
| `rationale` | `TEXT` | Yes | Non-empty. | Linked design record requires review. | Concise reason for the finding. |
| `evidence_refs` | `JSON` | Yes | List of evidence citations, each identifying a source record or a composite supplier-part key. Do not duplicate the relationship traversal. May be empty for rule-generated conditional findings or unverified hypotheses; rule-generated findings identify their policy rule separately. | `["REL-001"]` | Supporting evidence, distinct from graph path. JSON references are not database FKs. |
| `evidence_status` | `TEXT` | Yes | Enum: `verified_structured_link`, `rule_generated`, `retrieved_document_evidence`, `unverified_hypothesis`. | `verified_structured_link` | Evidence quality; hypothesis status does not establish a stored dependency. |
| `reviewer_status` | `TEXT` | Yes | Enum: `pending`, `accepted`, `rejected`, `needs_rework`. | `pending` | Review disposition is distinct from link basis and revision need. |

### ECO (original entity 10 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `eco_id` | `TEXT` | Yes | PK; ECO ID format. | `<ECO ID>` | Change order. |
| `ecr_id` | `TEXT` | Yes | FK to `ECR.ecr_id`; unique if one ECO per ECR is enforced. | `ECR-024` | Originating request. Multiple ECO policy is TODO if needed. |
| `status` | `TEXT` | Yes | Enum: `Draft`, `InReview`, `ReworkRequested`, `Approved`, `Rejected`, `Implemented`, `Closed`. | `Draft` | Only transitions listed in `docs/process_map.md` are allowed. |
| `proposed_effectivity_start` | `DATE` | No | Required before approval when effectivity is date-based. | `YYYY-MM-DD` | Approved effectivity is date-based only. |
| `proposed_effectivity_end` | `DATE` | No | Exclusive end date when applicable. | `YYYY-MM-DD` | Must be later than start. |
| `created_at` | `DATETIME` | Yes | UTC. | `2026-12-12T00:00:00Z` | Draft creation time. |
| `approved_at` | `DATETIME` | No | Required on `Approved` and later states. | `2026-12-12T00:00:00Z` | Set by the backend after all required functional approvals. |

### WorkflowTask (original entity 11 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `task_id` | `TEXT` | Yes | PK; WorkflowTask ID format. | `<WorkflowTask ID>` | Stable task identifier. |
| `eco_id` | `TEXT` | Yes | FK to `ECO.eco_id`. | `<ECO ID>` | Parent ECO. |
| `function` | `TEXT` | Yes | Enum: `design`, `manufacturing`, `quality`, `procurement_supplier`, `coordination`. | `design` | Function responsible for the task. |
| `assignee_role` | `TEXT` | Yes | Must match a role in `docs/roles.md`; validate in backend services. The documentation-backed role catalog is not a database table, so this field has no database FK. | `<authorized role ID>` | Role, not an LLM-suggested user identity. |
| `status` | `TEXT` | Yes | Enum: `pending`, `in_progress`, `completed`, `blocked`, `cancelled`. | `pending` | Task execution state; keep separate from ECO status and Approval decision. |
| `due_date` | `DATE` | No | None. | `YYYY-MM-DD` | Optional target date. |

### Approval (original entity 12 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `approval_id` | `TEXT` | Yes | PK; Approval ID format. | `<Approval ID>` | Stable decision identifier. |
| `eco_id` | `TEXT` | Yes | FK to `ECO.eco_id`. | `<ECO ID>` | ECO being reviewed. |
| `reviewer_id` | `TEXT` | Yes | FK to `UserRole.user_id`. | `u_design` | Human reviewer; system/AI service cannot approve. |
| `function` | `TEXT` | Yes | Enum: `design`, `manufacturing`, `quality`, `procurement_supplier`; must be required for the change. | `design` | Must match the review task and actor's authorization. |
| `decision` | `TEXT` | Yes | Enum: `approve`, `reject`, `request_rework`. | `approve` | Recorded human decision. |
| `comments` | `TEXT` | No | None. | Review rationale or open items | Rationale/open items. |
| `timestamp` | `DATETIME` | Yes | UTC. | `2026-12-12T00:00:00Z` | Decision time. |

### UserRole (original entity 13 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `user_id` | `TEXT` | Yes | PK; User ID format. | `u_req` | Week 1 prototype assigns one primary role per user. |
| `role_id` | `TEXT` | Yes | Role ID format; must match a role in `docs/roles.md`. The role catalog is documentation-backed, not a database table, so validate in the backend; this field has no database FK. | `<role ID>` | Role assignment. Effective permissions come from the authoritative role policy. |

### AuditEvent (original entity 14 of 14)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `event_id` | `TEXT` | Yes | PK; AuditEvent ID format. | `<AuditEvent ID>` | Stable audit identifier. |
| `actor_id` | `TEXT` | Yes | FK to `UserRole.user_id`; system service has a registered service identity. | `u_coord` | Actor initiating the event. |
| `action` | `TEXT` | Yes | Controlled action name from backend policy. | `submit_ecr` | Include attempted and denied state-changing actions. |
| `entity_type` | `TEXT` | Yes | Enum of registered entity types: `Item`, `ItemRevision`, `BOMLine`, `Document`, `DocumentRevision`, `Relationship`, `Supplier`, `ECR`, `ImpactFinding`, `ECO`, `WorkflowTask`, `Approval`, `UserRole`, `AuditEvent`, `ProductConfiguration`, `ConfigurationItem`, `SupplierPart`. Part of a polymorphic reference; not a database FK. | `ECR` | Type for the polymorphic entity reference. |
| `entity_id` | `TEXT` | Yes | Must resolve to a row of `entity_type`; validate both fields together in backend services. Not a database FK. | `ECR-024` | Affected record. |
| `before_state` | `JSON` | No | Snapshot before mutation. | `{"status":"Draft"}` | Null for create attempts. |
| `after_state` | `JSON` | No | Snapshot after mutation. | `{"status":"Submitted"}` | Null for denied actions. |
| `timestamp` | `DATETIME` | Yes | UTC. | `2026-12-12T00:00:00Z` | Append-only event time. |
| `correlation_type` | `TEXT` | Yes | Enum: `ECR`, `ECO`, `WorkflowTask`; identifies the target entity for `correlation_id`. Part of a polymorphic reference; not a database FK. | `ECR` | Use the top-level request or workflow record that groups the related events. |
| `correlation_id` | `TEXT` | Yes | Must resolve to a row of `correlation_type`; validate the pair in backend services. Not a database FK. | `ECR-024` | Connect related events to their request or workflow. |

### ProductConfiguration (addition for F-04)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `config_id` | `TEXT` | Yes | PK; ProductConfiguration ID format. | `CFG-STD-001` | E.g. `CFG-STD-001`, `CFG-HD-001`. |
| `name` | `TEXT` | Yes | Non-empty. | Standard gearbox configuration | Human-readable variant name. |
| `top_item_revision_id` | `TEXT` | Yes | FK to `ItemRevision.item_revision_id`. | `GEARBOX-ASSY-001.C` | Root revision for the configuration. |
| `effectivity_start` | `DATE` | No | Inclusive start date. | `YYYY-MM-DD` | Date-based configuration effectivity. |
| `effectivity_end` | `DATE` | No | Exclusive end date; later than start when both set. | `YYYY-MM-DD` | Maps the requested `effectivity` field to the shared date-range convention. |

### ConfigurationItem (addition for F-04)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `config_id` | `TEXT` | Yes | FK to `ProductConfiguration.config_id`; composite PK with `item_revision_id`. | `CFG-STD-001` | Configuration membership. |
| `item_revision_id` | `TEXT` | Yes | FK to `ItemRevision.item_revision_id`; composite PK with `config_id`. | `GEARBOX-ASSY-001.C` | Explicit item revision selected in the variant. |

Membership must be consistent with the configuration root's effective BOM expansion. `BOMLine` remains the authoritative product-structure relationship; `ConfigurationItem` records which revisions apply to the named configuration and supports configuration queries (F-04/F-05).

### SupplierPart (addition for Scenario C)

| Field | Type | Required | Constraint | Example | Notes |
| --- | --- | --- | --- | --- | --- |
| `supplier_id` | `TEXT` | Yes | FK to `Supplier.supplier_id`; composite PK with `item_id` and `valid_from`. | `VND-005` | Supplier side of approved-source association. |
| `item_id` | `TEXT` | Yes | FK to `Item.item_id`; composite PK with `supplier_id` and `valid_from`. | `GEAR-INPUT-001` | Stable item identity, not a particular revision. |
| `approval_status` | `TEXT` | Yes | Enum: `Approved`, `UnderEvaluation`, `Rejected`. | `Approved` | `VND-005`/`VND-006` Scenario C statuses are examples in the Week 1 plan. |
| `valid_from` | `DATE` | Yes | Inclusive start date; part of composite PK. | `YYYY-MM-DD` | Date supplier approval becomes effective. |
| `valid_to` | `DATE` | No | Exclusive end date; later than `valid_from` when both set. | `YYYY-MM-DD` | Expiry is derived from date range; do not invent a separate status. |
## Enumerations and Rules

### Lifecycle and effectivity

- ItemRevision and DocumentRevision use `InWork`, `InReview`, `Released`, `Superseded`, `Obsolete`.
- Allowed lifecycle progression is `InWork` to `InReview` to `Released` to either `Superseded` or `Obsolete`. No other transitions are allowed without an explicit future decision; enforce transitions in backend services.
- Effectivity is date-based only. Windows use inclusive `start` and exclusive `end`; null start/end means unbounded on that side.
- `BOMLine` effectivity governs whether a parent-child structure line applies. ItemRevision effectivity governs which revision is current. At most one `Released` revision per item may be effective on any date (F-07).
- ProductConfiguration effectivity governs whether the variant is selectable. SupplierPart validity dates govern whether that supplier is an approved source for that item on a date.

### BOM and configuration

- BOM structure is stored only in `BOMLine`; `part_of` is a conceptual reading of a BOMLine, not a stored Relationship type.
- Both BOMLine endpoints are item-revision IDs. Quantity must be greater than zero. Detect missing references, duplicate/conflicting lines and cycles; do not silently repair them.
- `where_used_in` is a query/traversal over BOMLine, not a stored relationship type.
- `has_revision` is represented by `ItemRevision.item_id` and `DocumentRevision.document_id` foreign keys, not a stored relationship type.
- `ConfigurationItem` membership must be reproducible from the effective BOM/configuration selection and must not silently contradict the BOM.

### Relationship types and provenance

BOM structure lives only in `BOMLine`; it is never stored as a `Relationship`. All other relationship types are enumerated, use lowercase `snake_case`, and have the following endpoint and document-prefix constraints. These combinations are cross-column constraints and must be validated by backend services in addition to the endpoint foreign keys. The item/document relationships require only `source_item_revision_id` and `target_document_revision_id`; `supplied_by` requires only `source_document_revision_id` and `target_supplier_id`.

| `relationship_type` | Source | Target | Required document/supplier prefix | Meaning |
| --- | --- | --- | --- | --- |
| `described_by` | ItemRevision | DocumentRevision | `CAD`, `DRW` | CAD model or drawing describes an item revision. |
| `specified_by` | ItemRevision | DocumentRevision | `SPEC` | Technical specification applies to the item revision. |
| `manufactured_by` | ItemRevision | DocumentRevision | `PP` | Manufacturing process plan applies to the item revision. |
| `inspected_by` | ItemRevision | DocumentRevision | `IP` | Inspection/quality plan applies to the item revision. |
| `validated_by` | ItemRevision | DocumentRevision | `FEA` | Validation or analysis evidence supports the item revision. |
| `instructed_by` | ItemRevision | DocumentRevision | `WI` | Work instruction applies to the item revision. |
| `purchased_per` | ItemRevision | DocumentRevision | `PS` | Purchase specification applies to the item revision. |
| `certified_by` | ItemRevision | DocumentRevision | `CERT` | Certificate supports the item revision. |
| `supplied_by` | DocumentRevision | Supplier | `SUP` source document; `VND` supplier target | Supplier specification is associated with its supplier. |

`provenance` is an enumerated value: `stored` (explicit record), `derived` (deterministic traversal), or `rule` (documented rule-generated recommendation). A stored edge is not automatically a confirmed revision need; F-10 fields remain independent.

### Drawing-link validation

For an assessment date, validate each `described_by` relationship whose target document has the `DRW` prefix against the source item's effective released revision:

- Resolve the item's `ItemRevision` records and determine the `Released` revision effective on the assessment date using inclusive-start/exclusive-end effectivity. If the relationship's source revision is not that revision, flag a stale item-revision-to-drawing link. This detects a released drawing linked to an earlier item revision (D-03); it does not require adding a new entity.
- If there is no unique effective `Released` item revision, report the lifecycle/effectivity inconsistency and mark the link check indeterminate rather than selecting a revision arbitrarily.
- Flag a target drawing revision with lifecycle state `Superseded` or `Obsolete` as stale. An `InWork` or `InReview` drawing is not a released drawing and must not be reported as current released evidence.

TODO: The schema does not record drawing-revision effectivity or an explicit current-drawing marker. Do not infer the current drawing revision from revision-code ordering or `issue_date`; define that rule before adding checks that claim a different `Released` drawing revision is newer/current.

### ECR, ECO and permissions

- ECR statuses: `Draft`, `Submitted`, `NeedsClarification`, `InAnalysis`, `Rejected`, `ConvertedToECO`.
- ECO statuses: `Draft`, `InReview`, `ReworkRequested`, `Approved`, `Rejected`, `Implemented`, `Closed`.
- Item categories are `component` and `assembly`.
- WorkflowTask statuses are `pending` (not started), `in_progress` (work started), `completed` (task work finished), `blocked` (cannot proceed), and `cancelled` (no longer required). Recording a task as `completed` does not itself approve an ECO; human decisions remain in `Approval`.
- ImpactFinding reviewer statuses are `pending` (awaiting review), `accepted` (finding accepted), `rejected` (finding not accepted), and `needs_rework` (more evidence or analysis is required). This is a finding-level disposition, not an ECO status or an Approval decision.
- Only transitions listed in `docs/process_map.md` are allowed; unlisted transitions are forbidden.
- Only authorized human reviewers can approve/reject/request rework. ECO approval requires every applicable functional approval and cleared blocking validations, per `docs/decisions.md` ADR-001. The coordinator cannot substitute for a functional reviewer; the AI has no approval authority.
- Unknown IDs are rejected or routed to clarification; never fuzzy-match or create identifiers. Authorization and state changes are checked in backend services, not prompts or UI.
- `UserRole.role_id` and `WorkflowTask.assignee_role` resolve against the static policy in `docs/roles.md`; backend services validate them because the role catalog is not a database entity. Effective permitted actions are derived from that policy, not duplicated on `UserRole`.
- Required functions are `design`, `manufacturing`, `quality`, and `procurement_supplier`; coordination is workflow administration, not a functional technical approval.

### Impact labels and evaluation

- `link_basis` is `direct`, `derived`, or `conditional`; `revision_need` is independently `confirmed` or `review_required` (F-10).
- Confirmed-link evaluation includes `direct` and `derived`; conditional-recommendation evaluation includes `conditional`. Report these separately per scenario (F-11), following `docs/evaluation_protocol.md`.
- Example: `PP-CAST-001` is `direct` + `review_required` when a stored link exists but manufacturing review must decide whether the plan needs revision.
- `reviewer_function` is mandatory on each ImpactFinding and identifies the accountable function, not the coordinator by default.

### Seed and validation boundaries

- The clean seed contains only scenario and filler records. Structural validation defects belong in the separate `GEARBOX-ASSY-900` fixture, loaded only with `--with-defects` (F-08).
- Normal application connections enforce SQLite foreign keys and checks. Only the defect overlay import may relax them, on its own SQLite connection (F-09).
- Never invent IDs, revisions, BOM lines or relationships in `data/seed`; maintain the ID registry below when the synthetic schema/scenarios change.

## ID Registry

The table lists named identifiers in the supplied problem statement, Week 1 plan, and scenario files. It distinguishes PLM record IDs from scenario, requirement, validation, and source aliases. Identifiers marked expected-missing or scenario-only are not clean-seed records. `ASM-GBX-001` is the assembly alias in the problem statement; use `GEARBOX-ASSY-001` as the canonical top-level Item ID (F-02). Defect fixtures are isolated and load only with `--with-defects`.

| ID | Record type | Notes |
| --- | --- | --- |
| `ECR-024` | ECR | Primary scenario: gearbox housing wall thickness. |
| `ECR-031` | ECR | Primary scenario: input gear material grade. |
| `ECR-037` | ECR | Primary scenario: bearing supplier change. |
| `ASM-GBX-001` | Item (source alias) | Problem-statement assembly alias; canonical Item ID is GEARBOX-ASSY-001. |
| `GEARBOX-ASSY-001` | Item | Canonical top-level gearbox assembly (F-02). |
| `GEARBOX-ASSY-002` | Item | Heavy-duty variant assembly. |
| `GBX-HSG-001` | Item | Gearbox housing. |
| `GEAR-INPUT-001` | Item | Input gear. |
| `GEAR-OUTPUT-001` | Item | Output gear. |
| `BEARING-001` | Item | Bearing. |
| `SHAFT-001` | Item | Input shaft. |
| `SHAFT-002` | Item | Output shaft. |
| `FASTENER-001` | Item | Fastener. |
| `SA-INSHAFT-001` | Item | Input-shaft subassembly. |
| `SA-OUTSHAFT-001` | Item | Output-shaft subassembly. |
| `GEARBOX-ASSY-900` | Item (defect fixture) | Fixture assembly; load only with defect overlay. |
| `PART-GHOST-999` | Item ID (expected missing) | Expected-missing child; not a fixture record. |
| `FIX-PIN-001` | Item (defect fixture) | Obsolete fixture item. |
| `FIX-PLATE-001` | Item (defect fixture) | Fixture item. |
| `FIX-BRKT-001` | Item (defect fixture) | Fixture item with overlapping revisions. |
| `SA-FIX-A-900` | Item (defect fixture) | Fixture subassembly in BOM cycle. |
| `SA-FIX-B-900` | Item (defect fixture) | Fixture subassembly in BOM cycle. |
| `CFG-STD-001` | ProductConfiguration | Standard gearbox configuration. |
| `CFG-HD-001` | ProductConfiguration | Heavy-duty gearbox configuration. |
| `CAD-HSG-001` | Document | Housing CAD model. |
| `DRW-HSG-001` | Document | Housing drawing. |
| `PP-CAST-001` | Document | Casting process plan. |
| `PP-MACH-001` | Document | Machining process plan. |
| `FEA-HSG-001` | Document | Housing structural-analysis record. |
| `IP-HSG-001` | Document | Housing inspection plan. |
| `SUP-CAST-001` | Document | Casting supplier specification; not a Supplier ID (F-03). |
| `SPEC-MAT-AL-001` | Document | Housing material specification. |
| `CAD-GIN-001` | Document | Input-gear CAD model. |
| `DRW-GIN-001` | Document | Input-gear drawing. |
| `SPEC-MAT-STL-001` | Document | Specification record for neutral label STL-G1. |
| `SPEC-MAT-STL-002` | Document | Specification record for neutral label STL-G2. |
| `SPEC-HT-001` | Document | Heat-treatment specification. |
| `PP-GEAR-001` | Document | Gear process plan. |
| `IP-GIN-001` | Document | Input-gear inspection plan. |
| `PS-BRG-001` | Document | Bearing purchase specification. |
| `IP-BRG-001` | Document | Bearing incoming inspection plan. |
| `CERT-BRG-001` | Document | Bearing conformity certificate. |
| `WI-ASSY-001` | Document | Assembly work instruction. |
| `DRW-FIX-001` | Document (defect fixture) | Fixture drawing. |
| `IP-FIX-001` | Document (defect fixture) | Fixture inspection plan. |
| `VND-001` | Supplier | Casting supplier. |
| `VND-003` | Supplier | Input-gear supplier. |
| `VND-005` | Supplier | Approved bearing source. |
| `VND-006` | Supplier | Bearing source under evaluation. |
| `STL-G1` | Material-grade label | Current value in ECR-031; synthetic label, not a PLM record ID. |
| `STL-G2` | Material-grade label | Proposed value in ECR-031; synthetic label, not a PLM record ID. |
| `u_req` | UserRole user ID | Requester / design engineer. |
| `u_coord` | UserRole user ID | PLM change coordinator. |
| `u_design` | UserRole user ID | Design reviewer. |
| `u_mfg` | UserRole user ID | Manufacturing reviewer. |
| `u_quality` | UserRole user ID | Quality reviewer. |
| `u_proc` | UserRole user ID | Procurement / supplier reviewer. |
| `u_admin` | UserRole user ID | PLM administrator. |
| `u_viewer` | UserRole user ID | Read-only persona. |
| `GEARBOX-ASSY-001.C` | ItemRevision | Top assembly revision. |
| `GEARBOX-ASSY-001.B` | ItemRevision | Superseded top assembly revision. |
| `GEARBOX-ASSY-002.A` | ItemRevision | Heavy-duty configuration root. |
| `GBX-HSG-001.A` | ItemRevision | Superseded housing revision. |
| `GBX-HSG-001.B` | ItemRevision | Current housing revision. |
| `GEAR-INPUT-001.A` | ItemRevision | Input gear revision. |
| `GEAR-OUTPUT-001.B` | ItemRevision | Output gear revision. |
| `BEARING-001.A` | ItemRevision | Superseded bearing revision. |
| `BEARING-001.B` | ItemRevision | Superseded bearing revision. |
| `BEARING-001.C` | ItemRevision | Current bearing revision. |
| `SHAFT-001.B` | ItemRevision | Input shaft revision. |
| `SHAFT-002.A` | ItemRevision | Output shaft revision. |
| `FASTENER-001.A` | ItemRevision | Fastener revision. |
| `SA-INSHAFT-001.A` | ItemRevision | Input-shaft subassembly revision. |
| `SA-OUTSHAFT-001.A` | ItemRevision | Output-shaft subassembly revision. |
| `CAD-HSG-001.B` | DocumentRevision | Housing CAD revision. |
| `DRW-HSG-001.B` | DocumentRevision | Housing drawing revision. |
| `PP-CAST-001.A` | DocumentRevision | Casting process-plan revision. |
| `PP-MACH-001.A` | DocumentRevision | Machining process-plan revision. |
| `FEA-HSG-001.A` | DocumentRevision | Structural-analysis revision. |
| `IP-HSG-001.A` | DocumentRevision | Inspection-plan revision. |
| `SPEC-MAT-AL-001.A` | DocumentRevision | Housing material-specification revision. |
| `FIX-PLATE-001.A` | ItemRevision (defect fixture) | Fixture revision in drawing-link mismatch. |
| `DRW-FIX-001.B` | DocumentRevision (defect fixture) | Released fixture drawing revision. |
| `FIX-PIN-001.A` | ItemRevision (defect fixture) | Obsolete fixture revision. |
| `FIX-BRKT-001.A` | ItemRevision (defect fixture) | Fixture revision in effectivity-overlap defect. |
| `FIX-BRKT-001.B` | ItemRevision (defect fixture) | Fixture revision in effectivity-overlap defect. |
| `SA-FIX-A-900.A` | ItemRevision (defect fixture) | Fixture revision in BOM cycle. |
| `SA-FIX-B-900.A` | ItemRevision (defect fixture) | Fixture revision in BOM cycle. |
| `ECR-901` | ECR scenario | Planned validation scenario; not a seeded ECR. |
| `ECR-902` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-903` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-904` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-905` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-906` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-907` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-908` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-909` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-910` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-911` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-912` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-913` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-914` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-915` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-916` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-917` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `ECR-918` | ECR scenario | Planned validation/boundary scenario; not a seeded ECR. |
| `D-01` | Defect identifier | Missing BOM child. |
| `D-02` | Defect identifier | Obsolete revision used. |
| `D-03` | Defect identifier | Released drawing linked to previous item revision. |
| `D-04` | Defect identifier | Overlapping active revision effectivity. |
| `D-05` | Defect identifier | BOM cycle. |
| `D-06` | Defect identifier | Stale inspection plan. |
| `D-07` | Defect identifier | Invalid BOM quantity. |
| `D-08` | Defect identifier | Duplicate BOM line. |
| `D-09` | Defect identifier | Unauthorized approval attempt. |
| `BOM-MISSING-CHILD` | Validation rule identifier | Rule for D-01. |
| `REV-OBSOLETE-USE` | Validation rule identifier | Rule for D-02. |
| `REV-DOC-MISMATCH` | Validation rule identifier | Rule for D-03. |
| `EFF-OVERLAP` | Validation rule identifier | Rule for D-04. |
| `BOM-CYCLE` | Validation rule identifier | Rule for D-05. |
| `QUAL-STALE-PLAN` | Validation rule identifier | Rule for D-06. |
| `BOM-QTY-INVALID` | Validation rule identifier | Rule for D-07. |
| `BOM-DUPLICATE` | Validation rule identifier | Rule for D-08. |
| `AUTH-DENIED` | Validation rule identifier | Rule for D-09. |
| `TC-01` | Test case | Numbered identifier from source material. |
| `TC-02` | Test case | Numbered identifier from source material. |
| `TC-03` | Test case | Numbered identifier from source material. |
| `TC-04` | Test case | Numbered identifier from source material. |
| `TC-05` | Test case | Numbered identifier from source material. |
| `TC-06` | Test case | Numbered identifier from source material. |
| `TC-07` | Test case | Numbered identifier from source material. |
| `TC-08` | Test case | Numbered identifier from source material. |
| `TC-09` | Test case | Numbered identifier from source material. |
| `TC-10` | Test case | Numbered identifier from source material. |
| `FR-01` | Functional requirement | Numbered identifier from source material. |
| `FR-02` | Functional requirement | Numbered identifier from source material. |
| `FR-03` | Functional requirement | Numbered identifier from source material. |
| `FR-04` | Functional requirement | Numbered identifier from source material. |
| `FR-05` | Functional requirement | Numbered identifier from source material. |
| `FR-06` | Functional requirement | Numbered identifier from source material. |
| `FR-07` | Functional requirement | Numbered identifier from source material. |
| `FR-08` | Functional requirement | Numbered identifier from source material. |
| `FR-09` | Functional requirement | Numbered identifier from source material. |
| `FR-10` | Functional requirement | Numbered identifier from source material. |
| `FR-11` | Functional requirement | Numbered identifier from source material. |
| `FR-12` | Functional requirement | Numbered identifier from source material. |
| `FR-13` | Functional requirement | Numbered identifier from source material. |
| `FR-14` | Functional requirement | Numbered identifier from source material. |
| `FR-15` | Functional requirement | Numbered identifier from source material. |
| `FR-16` | Functional requirement | Numbered identifier from source material. |
| `FR-17` | Functional requirement | Numbered identifier from source material. |
| `FR-18` | Functional requirement | Numbered identifier from source material. |
| `FR-19` | Functional requirement | Numbered identifier from source material. |
| `FR-20` | Functional requirement | Numbered identifier from source material. |
| `FR-21` | Functional requirement | Numbered identifier from source material. |
| `FR-22` | Functional requirement | Numbered identifier from source material. |
| `NFR-01` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-02` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-03` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-04` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-05` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-06` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-07` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-08` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-09` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-10` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-11` | Non-functional requirement | Numbered identifier from source material. |
| `NFR-12` | Non-functional requirement | Numbered identifier from source material. |
| `AC-01` | Acceptance criterion | Numbered identifier from source material. |
| `AC-02` | Acceptance criterion | Numbered identifier from source material. |
| `AC-03` | Acceptance criterion | Numbered identifier from source material. |
| `AC-04` | Acceptance criterion | Numbered identifier from source material. |
| `AC-05` | Acceptance criterion | Numbered identifier from source material. |
| `AC-06` | Acceptance criterion | Numbered identifier from source material. |
| `AC-07` | Acceptance criterion | Numbered identifier from source material. |
| `AC-08` | Acceptance criterion | Numbered identifier from source material. |
| `AC-09` | Acceptance criterion | Numbered identifier from source material. |
| `AC-10` | Acceptance criterion | Numbered identifier from source material. |
| `AC-11` | Acceptance criterion | Numbered identifier from source material. |
| `AC-12` | Acceptance criterion | Numbered identifier from source material. |
| `F-01` | Problem-statement finding | Numbered identifier from source material. |
| `F-02` | Problem-statement finding | Numbered identifier from source material. |
| `F-03` | Problem-statement finding | Numbered identifier from source material. |
| `F-04` | Problem-statement finding | Numbered identifier from source material. |
| `F-05` | Problem-statement finding | Numbered identifier from source material. |
| `F-06` | Problem-statement finding | Numbered identifier from source material. |
| `F-07` | Problem-statement finding | Numbered identifier from source material. |
| `F-08` | Problem-statement finding | Numbered identifier from source material. |
| `F-09` | Problem-statement finding | Numbered identifier from source material. |
| `F-10` | Problem-statement finding | Numbered identifier from source material. |
| `F-11` | Problem-statement finding | Numbered identifier from source material. |
| `F-12` | Problem-statement finding | Numbered identifier from source material. |
| `F-13` | Problem-statement finding | Numbered identifier from source material. |
| `W1-01` | Week 1 plan task | Numbered task identifier from the Week 1 plan. |
| `W1-02` | Week 1 plan task | Numbered task identifier from the Week 1 plan. |
| `W1-03` | Week 1 plan task | Numbered task identifier from the Week 1 plan. |
| `W1-04` | Week 1 plan task | Numbered task identifier from the Week 1 plan. |
| `W1-05` | Week 1 plan task | Numbered task identifier from the Week 1 plan. |
| `W1-06` | Week 1 plan task | Numbered task identifier from the Week 1 plan. |
| `W1-07` | Week 1 plan task | Numbered task identifier from the Week 1 plan. |
| `W1-08` | Week 1 plan task | Numbered task identifier from the Week 1 plan. |
| `W1-09` | Week 1 plan task | Numbered task identifier from the Week 1 plan. |
| `W1-10` | Week 1 plan task | Numbered task identifier from the Week 1 plan. |
| `ADR-001` | Architecture Decision Record | Numbered decision referenced by the Week 1 plan. |
| `ADR-002` | Architecture Decision Record | Numbered decision referenced by the Week 1 plan. |
| `ADR-003` | Architecture Decision Record | Numbered decision referenced by the Week 1 plan. |
| `ADR-004` | Architecture Decision Record | Numbered decision referenced by the Week 1 plan. |
| `ADR-005` | Architecture Decision Record | Numbered decision referenced by the Week 1 plan. |

### Day 5 clean-seed IDs

The following IDs are allocated to the source-specified clean-seed records. `BOMLine` and `Relationship` IDs are stable row IDs assigned sequentially to the plan's explicitly enumerated rows; document revision `.A` IDs are the initial revisions of named documents whose revision code was not specified.

| ID | Record type | Notes |
| --- | --- | --- |
| `PP-CAST-001.A` | DocumentRevision | Initial revision; linked to GBX-HSG-001.B. |
| `PP-MACH-001.A` | DocumentRevision | Initial revision; linked to GBX-HSG-001.B. |
| `FEA-HSG-001.A` | DocumentRevision | Initial revision; linked to GBX-HSG-001.B. |
| `IP-HSG-001.A` | DocumentRevision | Initial revision; linked to GBX-HSG-001.B. |
| `SUP-CAST-001.A` | DocumentRevision | Initial supplier-specification revision. |
| `CAD-GIN-001.A` | DocumentRevision | Initial input-gear CAD revision. |
| `DRW-GIN-001.A` | DocumentRevision | Initial input-gear drawing revision. |
| `SPEC-MAT-STL-001.A` | DocumentRevision | Initial STL-G1 specification revision. |
| `SPEC-MAT-STL-002.A` | DocumentRevision | Initial unlinked STL-G2 specification revision. |
| `SPEC-HT-001.A` | DocumentRevision | Initial heat-treatment specification revision. |
| `PP-GEAR-001.A` | DocumentRevision | Initial input-gear process-plan revision. |
| `IP-GIN-001.A` | DocumentRevision | Initial input-gear inspection-plan revision. |
| `PS-BRG-001.A` | DocumentRevision | Initial bearing purchase-specification revision. |
| `IP-BRG-001.A` | DocumentRevision | Initial bearing inspection-plan revision. |
| `CERT-BRG-001.A` | DocumentRevision | Initial bearing certificate revision. |
| `WI-ASSY-001.A` | DocumentRevision | Initial assembly work-instruction revision; no stored item link. |
| `BOM-001` through `BOM-014` | BOMLine | Sequential IDs for the 14 specified standard and heavy-duty structure lines. |
| `REL-001` through `REL-007` | Relationship | Housing links to its seven specified technical document revisions. |
| `REL-008` through `REL-013` | Relationship | Input-gear links to its six specified document revisions. |
| `REL-014` through `REL-016` | Relationship | Bearing links to its three specified document revisions. |
| `REL-017` | Relationship | SUP-CAST-001.A supplied_by VND-001. |
| `role_requester` | Role | Seed role for u_req. |
| `role_plm_coordinator` | Role | Seed role for u_coord. |
| `role_design_reviewer` | Role | Seed role for u_design. |
| `role_manufacturing_reviewer` | Role | Seed role for u_mfg. |
| `role_quality_reviewer` | Role | Seed role for u_quality. |
| `role_procurement_reviewer` | Role | Seed role for u_proc. |
| `role_plm_administrator` | Role | Seed role for u_admin. |
| `role_viewer` | Role | Seed role for u_viewer. |

### Deterministic filler allocation

Filler records are generated from the following reserved ranges; the checked-in CSVs are the source rows consumed by the ordinary seed command:

| Allocation | Record type | Notes |
| --- | --- | --- |
| `FILLER-PART-001` through `FILLER-PART-039` | Item | Synthetic components used only as filler BOM children and supplier parts. |
| `FILLER-PART-001.A` through `FILLER-PART-031.B`; `FILLER-PART-032.A` through `FILLER-PART-039.C` | ItemRevision | Revisions A/B for the first 31 components and A/B/C for the last eight. |
| `CAD-FILLER-001` through `CAD-FILLER-028`; `DRW-FILLER-001` through `DRW-FILLER-028` | Document | Filler CAD and drawing records. |
| `SPEC-FILLER-001` through `SPEC-FILLER-011` | Document | Filler technical specifications. |
| `PP-FILLER-001` through `PP-FILLER-007`; `IP-FILLER-001` through `IP-FILLER-007` | Document | Filler process and inspection plans. |
| `BOM-015` through `BOM-070` | BOMLine | Filler BOM rows; their only non-filler endpoints are the two listed subassembly parents. |
| `REL-018` through `REL-098` | Relationship | Filler item-revision to document-revision links. |
| `VND-002`, `VND-004`, `VND-007`, `VND-008` | Supplier | Filler supplier allocations. |

`ConfigurationItem` rows use the composite primary key (`config_id`, `item_revision_id`) and therefore have no additional ID. All clean-seed records, expected-impact labels, and scenario references use `GEARBOX-ASSY-001` for the top-level gearbox assembly. Add a new ID here before referencing it in seed or scenario data.
