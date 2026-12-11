# Glossary

## PLM Terms (Problem Statement Section 10.1)

| Term | Definition |
| --- | --- |
| Item / Part | Stable identity for a component or assembly, independent of any particular revision. |
| Item revision | Controlled version of an item, with its own lifecycle state and change history. |
| BOM line | Parent-child relationship placing a child item revision in an assembly, optionally with quantity, find number, reference designator or effectivity. |
| Document | Controlled information object, such as a drawing, specification, work instruction, process plan or inspection plan. |
| Document revision | Controlled version of a document, with its own revision status and release history. |
| ECR | Engineering Change Request: a proposal to modify a released or controlled product or process definition. |
| ECO | Engineering Change Order: a controlled record coordinating the approved implementation, affected records, tasks and effectivity of a change. |
| Workflow | Governed sequence of tasks, reviews, decisions and state transitions. |
| Effectivity | Rule defining when a revision or configuration applies, such as by date, serial range, lot or production unit. |
| Where-used | Query identifying parent assemblies or product configurations that use an item or revision. |
| Digital thread | Traceable links between related product information across lifecycle activities, such as design, manufacturing and inspection. |

## Project Conventions

### Revision codes

Use uppercase alphabetic revision codes in sequence: `A`, `B`, `C`, through `Z`, then `AA`, `AB`, and so on. A revision code is scoped to its item or document; it is not a globally unique record ID.

### Lifecycle states

Item revisions and document revisions use the same exact, case-sensitive state names:

| State | Meaning |
| --- | --- |
| `InWork` | Being authored or changed; not yet submitted for formal review. |
| `InReview` | Submitted and awaiting the required review decision(s). |
| `Released` | Approved for its defined effectivity and authorized use. |
| `Superseded` | Replaced by a later released revision; retained for history and traceability. |
| `Obsolete` | Withdrawn or retired and not approved for current use; this does not imply a replacement exists. |

`Superseded` and `Obsolete` are distinct: a superseded revision has a replacement, while an obsolete revision may not.

### Relationship types

Persisted `relationship_type` values use the exact lowercase `snake_case` names listed here and in `docs/data_dictionary.md`. Each edge is directed from source to target.

| Canonical name | Source to target meaning |
| --- | --- |
| `described_by` | Item revision to document revision, such as CAD or drawing. |
| `specified_by` | Item revision to applicable technical specification revision. |
| `manufactured_by` | Item revision to manufacturing process-plan revision. |
| `inspected_by` | Item revision to inspection or quality-plan revision. |
| `validated_by` | Item revision to validation or analysis evidence revision. |
| `instructed_by` | Item revision to applicable work-instruction revision. |
| `purchased_per` | Item revision to its purchase-specification revision. |
| `certified_by` | Item revision to its certificate revision. |
| `supplied_by` | Supplier-specification document revision to its supplier. |

`part_of` is represented by `BOMLine`, `has_revision` by the item/document revision foreign keys, and `where_used_in` by an upward BOM query; none is a persisted `relationship_type` value.
