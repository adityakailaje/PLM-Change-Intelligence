# ECR-to-ECO Process Map

The main path follows the ten stages in problem statement Section 6.1. Clarification and review outcomes are shown as branches around those stages.

```mermaid
flowchart TD
    S1["1. Raise ECR<br/>Requester describes change, affected part if known, reason, proposed value and effectivity"]
    S2["2. Intake validation<br/>Extract fields; check completeness and resolve item"]
    C["Clarify request<br/>Requester supplies missing or corrected information"]
    S3["3. Retrieve current product context<br/>Item revision, BOM, where-used and linked records"]
    S4["4. Analyse dependencies<br/>Deterministically classify direct, derived and conditional impact findings"]
    S5["5. Collect evidence<br/>Record all graph paths, relationship / BOM / supplier-part references and rule IDs"]
    S6["6. Validate<br/>Check BOM, revisions, lifecycle, effectivity and permissions"]
    S7["7. Prepare ECO<br/>Draft affected records, tasks, risks, questions and evidence"]
    S8["8. Human review<br/>Pause and persist workflow until an authorized reviewer decides"]
    D{"Required approvals complete?"}
    S9["9. Simulated implementation<br/>Record approved outcome and permitted revision/lifecycle updates"]
    S10["10. Audit and report<br/>Impact summary, decisions, validation and audit history"]
    R["Controlled rejection<br/>Record reason and audit event"]

    S1 --> S2
    S2 -->|Complete| S3
    S2 -->|Clarification needed| C
    C -->|Resubmit| S2
    S3 --> S4
    S4 --> S5
    S5 --> S6
    S6 --> S7
    S7 --> S8
    S8 --> D
    D -->|Approve| S9
    S9 --> S10
    D -->|Rework| S7
    D -->|Reject| R
```



## ECR State Machine

Initial state: `Draft`. `ConvertedToECO` is reached when the linked ECO draft is prepared; the ECR then remains linked to that ECO.

| From-state | Action | To-state | Permitted role |
| --- | --- | --- | --- |
| Draft | Submit ECR | Submitted | Requester / design engineer |
| Submitted | Request clarification for missing or ambiguous information | NeedsClarification | System / AI service |
| NeedsClarification | Submit corrected information | Submitted | Requester / design engineer |
| Submitted | Start analysis after intake validation | InAnalysis | System / AI service |
| Submitted | Reject invalid or unresolvable request | Rejected | PLM change coordinator |
| InAnalysis | Reject request after assessment | Rejected | PLM change coordinator |
| InAnalysis | Prepare linked ECO draft | ConvertedToECO | System / AI service |

`Rejected` and `ConvertedToECO` are terminal ECR states.

## ECO State Machine

Initial state: `Draft`. An ECO draft is linked to its originating ECR.

| From-state | Action | To-state | Permitted role |
| --- | --- | --- | --- |
| Draft | Submit ECO package for review | InReview | PLM change coordinator |
| InReview | Request changes to the package | ReworkRequested | Assigned authorized design, manufacturing, quality or procurement / supplier reviewer; or PLM change coordinator |
| ReworkRequested | Resubmit revised package | InReview | PLM change coordinator |
| InReview | Record final required approvals after blocking validation issues are cleared | Approved | Assigned authorized reviewers for all required functions |
| InReview | Reject ECO | Rejected | Assigned authorized reviewer or PLM change coordinator |
| Approved | Implement approved ECO and record permitted changes | Implemented | System / AI service, after required approvals |
| Implemented | Close after audit and reporting are complete | Closed | PLM change coordinator |

`Rejected` and `Closed` are terminal ECO states. A reviewer can approve only within their assigned function and authorization; the ECO reaches `Approved` only when every required approval is recorded and blocking validation issues are cleared. Implementation is simulated and must not imply technical adequacy of the proposed change.

## Transition Rule

Any transition not listed in these tables is forbidden.
