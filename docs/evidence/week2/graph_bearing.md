# Bearing revision neighborhood

Root: `BEARING-001.C`; undirected display neighborhood depth: `1`.

```mermaid
flowchart LR
    n0["BEARING-001.C<br/>item_revision"]
    n1["CERT-BRG-001.A<br/>document_revision"]
    n2["IP-BRG-001.A<br/>document_revision"]
    n3["PS-BRG-001.A<br/>document_revision"]
    n4["SA-INSHAFT-001.A<br/>item_revision"]
    n5["SA-OUTSHAFT-001.A<br/>item_revision"]
    n0 -->|"certified_by | REL-016 | stored"| n1
    n0 -->|"inspected_by | REL-015 | stored"| n2
    n0 -->|"purchased_per | REL-014 | stored"| n3
    n4 -->|"contains | BOM-005 | stored"| n0
    n5 -->|"contains | BOM-009 | stored"| n0
```
