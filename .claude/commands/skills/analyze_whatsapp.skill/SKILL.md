---
name: analyze_whatsapp
description: Analyze WhatsApp message and decide priority and approval need
inputs:
  - file_path
outputs:
  - priority
  - requires_approval
---

Read the WhatsApp message from {{file_path}}.

Rules:
- If message mentions payment or approval → requires_approval = true
- If urgent language → priority = high

Update the file metadata.
