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

## Traversal

All traversal functions receive an explicit `as_of` date. A date interval is active when its start is inclusive and its end is exclusive; an open boundary is unbounded. A `contains` edge is traversable only when its BOM-line effectivity includes `as_of` and its parent item revision is `Released` and effective on that date. Where-used audit mode may also include `Superseded` and `Obsolete` parent revisions that are effective on the query date. A `has_top_item` edge is traversable when its configuration effectivity and top revision are active.

### BOM explosion

Explosion walks `contains` edges downward in deterministic depth-first order. Each result row carries the one-based BOM level, the root-to-row revision path, the row's node ID, its quantity per parent and the product of quantities along the path as `extended_quantity`. Repeated nodes reached through distinct BOM paths produce separate rows. `rollup_quantities` sums extended quantities by revision.

The current recursion path is tracked separately from globally visited nodes. A cycle edge is retained as an explosion row and reported in `cycles` as a `CycleHit`; that edge is not expanded again. Defaults are a maximum depth of 20 and a maximum of 500 explosion rows. Reaching either cap truncates the result and sets `truncated=True`.

### Where-used

Where-used walks `contains` and `has_top_item` edges upward, retaining each path as ordered `Step` records from the queried revision toward its parent and then configuration. `ancestors` is the sorted distinct union of nodes appearing in those paths. `max_depth` and `max_paths` default to 20 and 500; reaching either cap returns the available bounded paths without raising. A path-local cycle guard prevents repeated nodes in one path while allowing separate valid paths to the same ancestor.

The Week 1 clean seed contains no BOM line whose child is `GBX-HSG-001.A`. Consequently, that specific record cannot demonstrate a historical parent from the real seed; the audit-mode test uses a small in-memory graph with existing IDs and a historical parent interval to test the `include_superseded` behavior without changing seed data.

`format_path(start, path)` prints the starting revision and then each ancestor with its edge type and source-row key in brackets. For example, it can render `GBX-HSG-001.B <-[contains:BOM-001]- GEARBOX-ASSY-001.C <-[has_top_item:TOP:CFG-STD-001]- CFG-STD-001`.

### Cycle inventory

`bom_cycles` considers only `contains` edges, including historical or ineffective rows, because it reports structural data cycles for validation. It returns every strongly connected component with more than one node and every self-loop component. Each component includes sorted member IDs and one deterministic example cycle; components are sorted by their member tuples. This inventory reports cycles as data and does not raise an exception.
