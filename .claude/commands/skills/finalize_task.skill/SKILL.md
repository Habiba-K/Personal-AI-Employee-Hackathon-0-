---
name: finalize_task
description: Complete task after approval
inputs:
  - approval_file
---

If file is in /Approved:
- Mark task complete
- Move related files to /Done

If file is in /Rejected:
- Log rejection
- Close task
