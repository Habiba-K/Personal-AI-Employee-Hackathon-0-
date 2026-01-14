---
id: 001
title: AI Employee Vault Initial Constitution
stage: constitution
date: 2026-01-13
surface: agent
model: claude-sonnet-4-5
feature: none
branch: master
user: habiba
command: /sp.constitution
labels: ["constitution", "setup", "requirements", "technology-stack"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - .specify/memory/constitution.md
tests:
  - None (documentation only)
---

## Prompt

```text
- Create the foundational structure for AI_Employee_Vault:
- Obsidian
v1.10.6+ (free)
Knowledge base & dashboard
Python
3.13 or higher
Sentinel scripts & orchestration
Node.js
v24+ LTS
MCP servers & automation

create environment ,and source venv/bin/activate
- Folders: Needs_Action, Plans, Pending_Approval, Approved, Rejected, Done, Logs, skills, watchers
- Base markdown files:
    - Dashboard.md with sections: Pending Tasks, System Status, Recent Approvals
    - Company_Handbook.md with rules for approvals, human-in-loop, and skill usage
    - approval_workflow.md with template for WhatsApp approval requests
    - README.md describing Bronze + Silver features, setup instructions, usage
- .env file with placeholder: WHATSAPP_PHONE="+923XXXXXXXXX"
- watchers folder: include whatsapp_watcher.py and approval_whatsapp.py
- skills folder: include analyze_whatsapp.skill.md, create_plan.skill.md, create_approval.skill.md, finalize_task.skill.md
Ensure all folders exist and base files have proper frontmatter
```

User clarification: "sab folder delete kardo abhi sirf constitution me add karo and required software bhi constitution me add karo"
(Translation: Delete all folders for now, only add to constitution and add required software to constitution)

## Response snapshot

Created comprehensive AI_Employee_Vault Constitution v1.0.0 with the following sections:

**Core Principles (6 principles)**:
1. Human-in-the-Loop Approval (NON-NEGOTIABLE) - All significant actions require explicit human approval via WhatsApp
2. Skill-Based Modularity - Features implemented as discrete, reusable skills in markdown files
3. Markdown-First Knowledge Base - All data stored as markdown files in Obsidian vault structure
4. Watcher-Driven Automation - Python watchers monitor folders and trigger workflows
5. Structured Workflow States - Work items progress through defined state folders
6. Observability & Audit Trail - All actions logged for debugging and compliance

**Technology Stack Requirements**:
- Core Platform Software: Obsidian v1.10.6+, Python 3.13+, Node.js v24+ LTS
- Required Python Packages: python-dotenv, watchdog, pyyaml, markdown, python-dateutil, twilio, requests, structlog, colorama, pytest
- Required Node.js Packages: @modelcontextprotocol/sdk, dotenv, zod, typescript
- WhatsApp Integration: Twilio Account with WhatsApp Business API (sandbox for dev, approved account for production)
- Alternative: whatsapp-web.js for personal accounts (not production-ready)

**Environment Setup**:
- Detailed .env file configuration with all required variables (WhatsApp, Vault, Logging, Watcher, Approval, Feature Flags)
- Git configuration with comprehensive .gitignore
- System requirements (hardware, OS support)
- Installation & setup checklist (14 steps)
- Dependency management guidelines

**Folder Structure**: Needs_Action, Plans, Pending_Approval, Approved, Rejected, Done, Logs, skills, watchers + base markdown files

**Approval Workflow Standards**: Defined WhatsApp approval request format, response handling (Approved/Rejected/Defer/Timeout), emergency override procedures

**Governance**: Constitution authority, amendment process with semantic versioning, compliance verification, runtime guidance reference

## Outcome

- ✅ Impact: Created foundational constitution document defining all principles, technology requirements, and governance for AI_Employee_Vault project
- 🧪 Tests: None (documentation artifact)
- 📁 Files: Created/updated .specify/memory/constitution.md (207 lines)
- 🔁 Next prompts:
  - Create folder structure and base files per constitution requirements
  - Set up Python virtual environment and install dependencies
  - Configure Twilio WhatsApp integration
  - Create watcher scripts (whatsapp_watcher.py, approval_whatsapp.py)
  - Create skill definition files
  - Generate Dashboard.md, Company_Handbook.md, approval_workflow.md, README.md
- 🧠 Reflection: Constitution provides comprehensive foundation with clear principles, detailed technology stack, and governance model. User requested focus on constitution only (no folder creation yet), which was appropriate for establishing project foundation before implementation.

## Evaluation notes (flywheel)

- Failure modes observed: Initial attempt to create folders before constitution was complete; corrected based on user feedback
- Graders run and results (PASS/FAIL): N/A (documentation task)
- Prompt variant (if applicable): Standard /sp.constitution command with detailed requirements
- Next experiment (smallest change to try): Implement folder structure creation as separate task after constitution approval
