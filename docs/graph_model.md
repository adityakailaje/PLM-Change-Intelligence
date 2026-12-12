# Dependency Graph Model

The dependency graph is a derived, in-memory view rebuilt on demand from a read-only `PLMSnapshot`. It is never persisted. Nodes use revision-level item and document IDs; `SupplierPart` remains an item-level, time-bounded lookup and does not become a graph edge.

## Snapshot

`PLMSnapshot` contains item revisions, document revisions, BOM lines, relationships, suppliers, supplier parts and product configurations. The adapter returns plain Pydantic rows, not ORM entities. Rows are ordered by primary key when read and again when canonicalized for the snapshot hash.

The snapshot hash is SHA-256 over compact canonical JSON with sorted object keys and rows ordered by their primary keys. It covers the data rows only; query dates and graph traversal options are not part of the hash.

## Nodes

| Kind | Node ID | Attributes |
| --- | --- | --- |
| `item_revision` | Item revision ID, e.g. `GBX-HSG-001.B` | `item_id`, `lifecycle`, `eff` (start, end), `exists=True` |
| `document_revision` | Document revision ID, e.g. `DRW-HSG-001.B` | `document_id`, `lifecycle`, `exists=True` |
| `supplier` | Supplier ID, e.g. `VND-001` | `name`, `exists=True` |
| `configuration` | Configuration ID, e.g. `CFG-STD-001` | `name`, `eff` (start, end), `exists=True` |
| `unknown` | The unresolved endpoint ID as stored | `exists=False` |

All real nodes are inserted before any edges. A missing edge endpoint is added as an `unknown` placeholder; the builder never silently drops a source row. Snapshot BOM endpoints accept either an item-revision ID or item ID so the deliberately broken D-01 endpoint can be represented as a placeholder rather than rejected during reading.

## Edges

The graph is a directed `networkx.MultiDiGraph`. Every edge has `etype` and `provenance`. Edge keys preserve source-row identity and allow parallel source records.

| Edge type | Direction | Key | Additional attributes |
| --- | --- | --- | --- |
| `contains` | BOM parent revision → child revision | `bom_line_id` | `quantity`, `find_number`, `eff` |
| `has_top_item` | Configuration → top item revision | `TOP:{config_id}` | `eff` |
| Relationship type | Stored relationship source → target, exactly as stored | `relationship_id` | None |

`Relationship` edge types are `described_by`, `specified_by`, `manufactured_by`, `inspected_by`, `validated_by`, `instructed_by`, `purchased_per`, `certified_by` and `supplied_by`. A relationship's stored provenance is retained unchanged. BOM and configuration edges use `stored` provenance.

Where-used traversal reverses `contains` and `has_top_item`; it does not rewrite the graph's authoritative edge directions. `item_index` is returned separately as a deterministic mapping from each item ID to its sorted item-revision node IDs. This is an index, not a graph edge.

## Determinism

The adapter orders each snapshot row family by primary key. The builder inserts real nodes in ID order, then configuration, BOM and relationship edges in their source-row order. Multi-edge keys are always the BOM-line or relationship row ID. Snapshot hashing sorts row families by primary key and JSON object keys canonically.

The Mermaid renderer traverses the neighborhood as undirected for display only, while drawing each edge in its original direction. It sorts node IDs and edge endpoints/keys before producing output.
