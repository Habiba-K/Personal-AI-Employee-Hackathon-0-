---
name: create_approval
description: Create approval request file
inputs:
  - plan_file
outputs:
  - approval_file
---

Create an approval request in /Pending_Approval.

Include:
- action
- reason
- status: pending

Do not perform the action.
