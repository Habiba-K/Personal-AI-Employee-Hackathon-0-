# Implementation Plan: Agent Skill Workflow System

**Branch**: `001-agent-skill-workflow` | **Date**: 2026-01-13 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-agent-skill-workflow/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Build an automated workflow system that processes WhatsApp messages through a series of skills (analyze_whatsapp, create_plan, create_approval, finalize_task) to manage task lifecycle from incoming message to completion. The system uses file-based state management in an Obsidian vault with Python watchers monitoring folder changes to trigger skill execution. Human approval is required for significant actions, with WhatsApp integration for approval requests and responses.

## Technical Context

**Language/Version**: Python 3.13+
**Primary Dependencies**: watchdog (file monitoring), pyyaml (YAML parsing), python-dotenv (config), twilio (WhatsApp API), structlog (structured logging)
**Storage**: File-based markdown with YAML frontmatter in Obsidian vault structure
**Testing**: pytest with fixtures for file system operations and mocked WhatsApp API
**Target Platform**: Cross-platform (Windows/Linux/macOS) - file system based automation
**Project Type**: Single project (Python automation scripts with watcher processes)
**Performance Goals**: Task analysis <30s, plan generation <2min, approval creation <1min, dashboard updates <5s
**Constraints**: Support 50 concurrent tasks, 100% audit trail logging, idempotent skill execution, file locking for concurrent access
**Scale/Scope**: 50 concurrent tasks across workflow states, 95% completion within 48h for approved tasks, 90-day log retention

**Additional Context**:
- WhatsApp Integration: NEEDS CLARIFICATION (Twilio API vs whatsapp-web.js - need to determine which approach)
- File Locking Mechanism: NEEDS CLARIFICATION (OS-level locks vs application-level semaphores)
- Watcher Architecture: NEEDS CLARIFICATION (Single watcher monitoring all folders vs separate watchers per folder)
- Skill Invocation: NEEDS CLARIFICATION (Direct Python imports vs subprocess execution vs plugin system)
- Dashboard Generation: NEEDS CLARIFICATION (Dataview queries vs Python script vs both)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Based on constitution principles (Human-in-the-Loop Approval, Skill-Based Modularity, Markdown-First Knowledge Base, Watcher-Driven Automation, Structured Workflow States, Observability & Audit Trail):

| Principle | Compliance | Notes |
|-----------|------------|-------|
| **Human-in-the-Loop Approval** | ✅ PASS | Approval workflow explicitly designed with Pending_Approval folder and WhatsApp integration for human decisions |
| **Skill-Based Modularity** | ✅ PASS | Four distinct skills (analyze_whatsapp, create_plan, create_approval, finalize_task) with clear boundaries and dependencies |
| **Markdown-First Knowledge Base** | ✅ PASS | All entities (tasks, plans, approvals, logs) stored as markdown files with YAML frontmatter |
| **Watcher-Driven Automation** | ✅ PASS | Python watchers monitor folder changes to trigger skill execution automatically |
| **Structured Workflow States** | ✅ PASS | Clear state progression: Needs_Action → Plans → Pending_Approval → Approved/Rejected → Done |
| **Observability & Audit Trail** | ✅ PASS | Complete logging of all state transitions, skill executions, and human actions with timestamps |

**Gate Status**: ✅ PASSED - All constitution principles are satisfied. No violations requiring justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-skill-workflow/
├── spec.md              # Feature specification (already exists)
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/           # Phase 1 output (/sp.plan command)
│   ├── task-schema.yaml
│   ├── plan-schema.yaml
│   ├── approval-schema.yaml
│   └── log-schema.yaml
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
# Obsidian Vault Structure (file-based state management)
vault/
├── Needs_Action/        # Incoming tasks from WhatsApp
├── Plans/               # Generated execution plans
├── Pending_Approval/    # Approval requests awaiting human response
├── Approved/            # Approved tasks ready for execution
├── Rejected/            # Rejected tasks with reasons
├── Done/                # Completed tasks (approved or rejected)
├── Logs/                # Audit trail entries
├── Dashboard.md         # Real-time state overview
└── skills/              # Skill definitions
    ├── analyze_whatsapp.skill.md
    ├── create_plan.skill.md
    ├── create_approval.skill.md
    └── finalize_task.skill.md

# Python Automation Scripts
src/
├── watchers/
│   ├── __init__.py
│   ├── base_watcher.py          # Base class for file system watchers
│   ├── whatsapp_watcher.py      # Monitors incoming WhatsApp messages
│   └── folder_watcher.py        # Monitors vault folders for state changes
├── skills/
│   ├── __init__.py
│   ├── base_skill.py            # Base class for all skills
│   ├── analyze_whatsapp.py      # Skill: analyze incoming tasks
│   ├── create_plan.py           # Skill: generate execution plans
│   ├── create_approval.py       # Skill: create approval requests
│   └── finalize_task.py         # Skill: finalize completed tasks
├── models/
│   ├── __init__.py
│   ├── task.py                  # Task entity with YAML frontmatter parsing
│   ├── plan.py                  # Plan entity
│   ├── approval.py              # Approval request entity
│   └── log_entry.py             # Log entry entity
├── services/
│   ├── __init__.py
│   ├── whatsapp_service.py      # WhatsApp API integration (Twilio or whatsapp-web.js)
│   ├── file_service.py          # File operations with locking
│   ├── dashboard_service.py     # Dashboard.md generation
│   └── logger_service.py        # Structured logging with audit trail
└── utils/
    ├── __init__.py
    ├── yaml_parser.py           # YAML frontmatter parsing/writing
    └── file_lock.py             # File locking mechanism

tests/
├── unit/
│   ├── test_skills/
│   ├── test_models/
│   ├── test_services/
│   └── test_watchers/
├── integration/
│   ├── test_workflow_end_to_end.py
│   ├── test_whatsapp_integration.py
│   └── test_file_operations.py
└── fixtures/
    ├── sample_tasks/
    ├── sample_plans/
    └── mock_whatsapp_responses/

# Configuration
.env                     # Environment variables (WhatsApp API keys, vault path)
requirements.txt         # Python dependencies
pytest.ini              # Test configuration
```

**Structure Decision**: Single project structure with Python automation scripts. The vault/ directory represents the Obsidian vault with folder-based state management. Python watchers monitor folder changes and invoke skills to process tasks through the workflow. All entities are stored as markdown files with YAML frontmatter for structured metadata.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

**Status**: N/A - No constitution violations detected. All principles satisfied.

---

## Phase 0: Research Completion ✅

All NEEDS CLARIFICATION items from Technical Context have been resolved. See `research.md` for detailed decisions:

1. **WhatsApp Integration**: Twilio API selected for reliability and compliance
2. **File Locking**: OS-level locks (fcntl/msvcrt) for cross-process safety
3. **Watcher Architecture**: Single watcher with event routing for efficiency
4. **Skill Invocation**: Direct Python imports with dependency injection
5. **Dashboard Generation**: Hybrid Python + Dataview approach

**Output**: `specs/001-agent-skill-workflow/research.md`

---

## Phase 1: Design Completion ✅

### Data Model

Complete entity definitions with attributes, relationships, and validation rules documented in `data-model.md`:

- **Task Entity**: Workflow state machine with 7 states (needs_action → completed)
- **Plan Entity**: Structured execution steps with dependencies
- **Approval Request Entity**: Human approval workflow with 24h timeout
- **Log Entry Entity**: Complete audit trail for all actions
- **Skill Entity**: Metadata for executable capabilities

**Output**: `specs/001-agent-skill-workflow/data-model.md`

### API Contracts

YAML schemas for all entities defining structure, validation rules, and state transitions:

- `task-schema.yaml`: Task entity with priority/approval detection rules
- `plan-schema.yaml`: Plan entity with step dependencies
- `approval-schema.yaml`: Approval request with WhatsApp message template
- `log-schema.yaml`: Log entry with action type descriptions

**Output**: `specs/001-agent-skill-workflow/contracts/`

### Quickstart Guide

Developer onboarding guide covering:

- Environment setup (Python, Obsidian, Twilio)
- Vault structure creation
- Watcher configuration and execution
- End-to-end workflow testing
- Troubleshooting common issues

**Output**: `specs/001-agent-skill-workflow/quickstart.md`

### Agent Context Update

Agent context update attempted but encountered system resource limitation. Manual update recommended if needed.

---

## Phase 2: Next Steps

**This command stops here.** Phase 2 (task generation) is handled by the `/sp.tasks` command.

To continue implementation:

```bash
# Generate implementation tasks
/sp.tasks

# This will create:
# - specs/001-agent-skill-workflow/tasks.md
# - Testable tasks with acceptance criteria
# - Dependency-ordered implementation steps
```

---

## Implementation Roadmap

### Phase 2: Task Generation (via /sp.tasks)
- Break down implementation into testable tasks
- Define acceptance criteria for each task
- Order tasks by dependencies
- Estimate effort per task

### Phase 3: Implementation (via /sp.implement)
- Implement base classes (BaseSkill, BaseWatcher)
- Build entity models with YAML parsing
- Create file service with locking
- Implement four skills (analyze, plan, approve, finalize)
- Build watcher with event routing
- Integrate WhatsApp service (Twilio)
- Create dashboard generation service
- Write comprehensive tests

### Phase 4: Testing & Validation
- Unit tests for all components
- Integration tests for workflow
- End-to-end testing with sample tasks
- Performance testing (50 concurrent tasks)
- WhatsApp integration testing

### Phase 5: Deployment
- Production environment setup
- Systemd/Windows service configuration
- Monitoring and alerting setup
- Documentation finalization

---

## Architectural Decision Records (ADRs)

The following architectural decisions were made during planning and should be documented:

📋 **Suggested ADRs** (run `/sp.adr <title>` to create):

1. **ADR: WhatsApp Integration via Twilio API**
   - Decision: Use Twilio API instead of whatsapp-web.js
   - Rationale: Production reliability, compliance, official support
   - Tradeoffs: Cost vs stability, vendor lock-in vs maintenance burden

2. **ADR: File-Based State Management with Obsidian**
   - Decision: Use markdown files with YAML frontmatter instead of database
   - Rationale: Human-readable, version-controllable, Obsidian integration
   - Tradeoffs: File system performance vs query flexibility

3. **ADR: Single Watcher with Event Routing**
   - Decision: One watcher process monitoring all folders
   - Rationale: Resource efficiency, centralized logging, simpler orchestration
   - Tradeoffs: Single point of failure vs operational complexity

4. **ADR: Direct Skill Invocation vs Subprocess**
   - Decision: Direct Python imports with dependency injection
   - Rationale: Performance, debugging simplicity, state sharing
   - Tradeoffs: Process isolation vs execution overhead

---

## References

- **Feature Specification**: `specs/001-agent-skill-workflow/spec.md`
- **Research Decisions**: `specs/001-agent-skill-workflow/research.md`
- **Data Model**: `specs/001-agent-skill-workflow/data-model.md`
- **API Contracts**: `specs/001-agent-skill-workflow/contracts/*.yaml`
- **Quickstart Guide**: `specs/001-agent-skill-workflow/quickstart.md`
- **Branch**: `001-agent-skill-workflow`

---

## Plan Status

**Phase 0 (Research)**: ✅ Complete
**Phase 1 (Design)**: ✅ Complete
**Phase 2 (Tasks)**: ⏳ Pending - Run `/sp.tasks` to continue

**Last Updated**: 2026-01-13
**Plan Version**: 1.0
