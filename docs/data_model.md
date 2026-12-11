# Data Model

This logical ER diagram is derived from the [data dictionary](./data_dictionary.md). It shows the 14 Section 10.2 entities plus `ProductConfiguration`, `ConfigurationItem`, and `SupplierPart`. BOM structure is stored only in `BOMLine`; it is not represented by `Relationship`.

```mermaid
erDiagram
    Item ||--o{ ItemRevision : has
    Document ||--o{ DocumentRevision : has

    ItemRevision ||--o{ BOMLine : "is parent in"
    ItemRevision ||--o{ BOMLine : "is child in"
    ItemRevision o{--o{ Relationship : "source or target item link"
    DocumentRevision o{--o{ Relationship : "source or target document link"
    Supplier o{--o{ Relationship : "supplied_by target"

    ItemRevision ||--o{ ProductConfiguration : "roots"
    ProductConfiguration ||--o{ ConfigurationItem : "contains"
    ItemRevision ||--o{ ConfigurationItem : "selected as"

    Item ||--o{ SupplierPart : "has approved source period"
    Supplier ||--o{ SupplierPart : "supplies"

    UserRole ||--o{ ECR : "requests"
    ECR ||--o{ ImpactFinding : "produces"
    ECR o|--o{ ECO : "may convert to"
    ECO ||--o{ WorkflowTask : "assigns"
    ECO ||--o{ Approval : "receives"
    UserRole ||--o{ Approval : "decides"
    UserRole ||--o{ AuditEvent : "acts as"

    Item {
        TEXT item_id PK
        TEXT name
        TEXT category
        TEXT description
        TEXT unit
        TEXT owner_function
    }

    ItemRevision {
        TEXT item_revision_id PK
        TEXT item_id FK
        TEXT revision_code
        TEXT lifecycle_state
        DATETIME created_at
        DATETIME released_at
        DATE effectivity_start
        DATE effectivity_end
    }

    BOMLine {
        TEXT bom_line_id PK
        TEXT parent_item_revision_id FK
        TEXT child_item_revision_id FK
        DECIMAL quantity
        TEXT find_number
        DATE effectivity_start
        DATE effectivity_end
    }

    Document {
        TEXT document_id PK
        TEXT title
        TEXT document_type
        TEXT owner_function
        BOOLEAN controlled_flag
    }

    DocumentRevision {
        TEXT document_revision_id PK
        TEXT document_id FK
        TEXT revision_code
        TEXT lifecycle_state
        TEXT file_uri
        TEXT checksum
        DATE issue_date
    }

    Relationship {
        TEXT relationship_id PK
        TEXT source_item_revision_id FK
        TEXT source_document_revision_id FK
        TEXT target_document_revision_id FK
        TEXT target_supplier_id FK
        TEXT relationship_type
        TEXT provenance
    }

    Supplier {
        TEXT supplier_id PK
        TEXT name
        TEXT approval_status
        TEXT commodity
        TEXT site
    }

    ECR {
        TEXT ecr_id PK
        TEXT requester_id FK
        TEXT target_item_id FK
        TEXT change_type
        TEXT old_value
        TEXT proposed_value
        TEXT reason
        DATE effectivity_start
        DATE effectivity_end
        TEXT status
    }

    ImpactFinding {
        TEXT finding_id PK
        TEXT ecr_id FK
        TEXT target_record_type
        TEXT target_record_id
        TEXT link_basis
        TEXT revision_need
        TEXT reviewer_function
        JSON relationship_path
        TEXT rationale
        JSON evidence_refs
        TEXT evidence_status
        TEXT reviewer_status
    }

    ECO {
        TEXT eco_id PK
        TEXT ecr_id FK
        TEXT status
        DATE proposed_effectivity_start
        DATE proposed_effectivity_end
        DATETIME created_at
        DATETIME approved_at
    }

    WorkflowTask {
        TEXT task_id PK
        TEXT eco_id FK
        TEXT function
        TEXT assignee_role
        TEXT status
        DATE due_date
    }

    Approval {
        TEXT approval_id PK
        TEXT eco_id FK
        TEXT reviewer_id FK
        TEXT function
        TEXT decision
        TEXT comments
        DATETIME timestamp
    }

    UserRole {
        TEXT user_id PK
        TEXT role_id
    }

    AuditEvent {
        TEXT event_id PK
        TEXT actor_id FK
        TEXT action
        TEXT entity_type
        TEXT entity_id
        JSON before_state
        JSON after_state
        DATETIME timestamp
        TEXT correlation_type
        TEXT correlation_id
    }

    ProductConfiguration {
        TEXT config_id PK
        TEXT name
        TEXT top_item_revision_id FK
        DATE effectivity_start
        DATE effectivity_end
    }

    ConfigurationItem {
        TEXT config_id PK, FK
        TEXT item_revision_id PK, FK
    }

    SupplierPart {
        TEXT supplier_id PK, FK
        TEXT item_id PK, FK
        TEXT approval_status
        DATE valid_from PK
        DATE valid_to
    }
```

## Relationship rules

- `BOMLine` alone stores parent-child product structure. `Relationship` does not contain `part_of`, `has_revision`, or `where_used_in` values.
- `Relationship` endpoints are typed revision or supplier foreign keys. Exactly one source and one target column is populated for each edge.
- Backend validation enforces that each `relationship_type` uses its documented endpoint columns and document prefix; endpoint foreign keys alone do not enforce this rule.
- Drawing-link staleness compares a `described_by` link's item revision with the unique `Released` item revision effective on the assessment date. The data dictionary documents the lifecycle checks and the limitation that no current-drawing marker is defined.
- Polymorphic references are validated by the backend; `UserRole.role_id` and `WorkflowTask.assignee_role` resolve against the static role policy rather than a Role table.
- Effective user permissions are derived from the role policy; they are not duplicated on `UserRole`.
- Allowed relationship types are `described_by`, `specified_by`, `manufactured_by`, `inspected_by`, `validated_by`, `instructed_by`, `purchased_per`, `certified_by`, and `supplied_by`.
- `provenance` is enumerated as `stored`, `derived`, or `rule`.
- Lifecycle and effectivity rules, field constraints, and ID formats are authoritative in the [data dictionary](./data_dictionary.md).
