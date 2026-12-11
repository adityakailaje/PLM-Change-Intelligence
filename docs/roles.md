# Role-Permission Matrix

This matrix describes the prototype's server-side authorization policy. `No` means the action is denied. `Own draft` is limited to the requester's ECR while it is in `Draft` or `NeedsClarification`. `Assigned` requires an authorized task assigned to that reviewer. `Required function` means the reviewer may approve only for their assigned function when that function is required for the change. `After approval` means the service may act only after all required functional approvals are recorded and blocking validation issues are cleared.

| Actor / persona | `submit_ecr` | `edit_ecr` | `run_analysis` | `review_task` | `approve` | `reject` | `request_rework` | `implement_eco` | `manage_users` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Requester / design engineer | Yes | Own draft | No | No | No | No | No | No | No |
| PLM change coordinator | No | No | No | Yes (completeness / coordination) | No | Yes | Yes | No | No |
| Design reviewer | No | No | No | Assigned | Required function | Assigned | Assigned | No | No |
| Manufacturing reviewer | No | No | No | Assigned | Required function | Assigned | Assigned | No | No |
| Quality reviewer | No | No | No | Assigned | Required function | Assigned | Assigned | No | No |
| Procurement / supplier reviewer | No | No | No | Assigned | Required function | Assigned | Assigned | No | No |
| PLM administrator | No | No | No | No | No | No | No | No | Yes |
| System / AI service | No | No | Yes (validated ECR only) | No | No | No | No | After approval | No |
| `u_viewer` (read-only) | No | No | No | No | No | No | No | No | No |

`u_viewer` may view records and workflow/audit history that the user is otherwise authorized to read, but cannot perform any listed state-changing or administrative action. Review decisions are limited to assigned tasks. The requester cannot approve their own change. The PLM administrator manages accounts and role assignments but receives no ECR/ECO approval authority by virtue of that administrative role.

## Seed Role IDs

These identifiers are the role keys used by `data/seed/roles.csv` and `data/seed/users.csv`; the matrix above remains the source of each role's permissions.

| Role ID | Actor / persona |
| --- | --- |
| `role_requester` | Requester / design engineer |
| `role_plm_coordinator` | PLM change coordinator |
| `role_design_reviewer` | Design reviewer |
| `role_manufacturing_reviewer` | Manufacturing reviewer |
| `role_quality_reviewer` | Quality reviewer |
| `role_procurement_reviewer` | Procurement / supplier reviewer |
| `role_plm_administrator` | PLM administrator |
| `role_viewer` | Read-only viewer |
