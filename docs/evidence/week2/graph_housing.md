# Housing revision neighborhood

Root: `GBX-HSG-001.B`; undirected display neighborhood depth: `1`.

```mermaid
flowchart LR
    n0["CAD-HSG-001.B<br/>document_revision"]
    n1["DRW-HSG-001.B<br/>document_revision"]
    n2["FEA-HSG-001.A<br/>document_revision"]
    n3["GBX-HSG-001.B<br/>item_revision"]
    n4["GEARBOX-ASSY-001.C<br/>item_revision"]
    n5["GEARBOX-ASSY-002.A<br/>item_revision"]
    n6["IP-HSG-001.A<br/>document_revision"]
    n7["PP-CAST-001.A<br/>document_revision"]
    n8["PP-MACH-001.A<br/>document_revision"]
    n9["SPEC-MAT-AL-001.A<br/>document_revision"]
    n3 -->|"described_by | REL-001 | stored"| n0
    n3 -->|"described_by | REL-002 | stored"| n1
    n3 -->|"validated_by | REL-005 | stored"| n2
    n3 -->|"inspected_by | REL-006 | stored"| n6
    n3 -->|"manufactured_by | REL-003 | stored"| n7
    n3 -->|"manufactured_by | REL-004 | stored"| n8
    n3 -->|"specified_by | REL-007 | stored"| n9
    n4 -->|"contains | BOM-001 | stored"| n3
    n5 -->|"contains | BOM-011 | stored"| n3
```
