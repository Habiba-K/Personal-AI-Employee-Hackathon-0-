---
description: "Implementation tasks for Agent Skill Workflow System"
---

# Tasks: Agent Skill Workflow System

**Input**: Design documents from `/specs/001-agent-skill-workflow/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Tests are NOT included in this task list as they were not explicitly requested in the feature specification.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root
- **Vault**: `vault/` for Obsidian vault structure

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 Create project directory structure (src/, tests/, vault/, specs/)
- [X] T002 Initialize Python project with requirements.txt (watchdog==4.0+, pyyaml==6.0+, python-dotenv==1.0+, twilio==9.0+, structlog==24.1+, pytest==8.0+)
- [X] T003 [P] Create .env.example file with required environment variables (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_NUMBER, VAULT_PATH, LOG_LEVEL, FILE_LOCK_TIMEOUT, APPROVAL_EXPIRY_HOURS)
- [X] T004 [P] Create .gitignore file (exclude .env, __pycache__, *.pyc, .pytest_cache, vault/Logs/)
- [X] T005 [P] Create pytest.ini configuration file
- [X] T006 Create vault folder structure (Needs_Action/, Plans/, Pending_Approval/, Approved/, Rejected/, Done/, Logs/, skills/)
- [X] T007 [P] Create vault/Dashboard.md with initial structure and Dataview query placeholders
- [X] T008 [P] Create README.md with project overview and setup instructions

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Utilities & Base Classes

- [X] T009 [P] Implement cross-platform file locking in src/utils/file_lock.py (fcntl for Unix, msvcrt for Windows, with timeout and context manager)
- [X] T010 [P] Implement YAML frontmatter parser in src/utils/yaml_parser.py (parse and write markdown files with YAML frontmatter)
- [X] T011 Create BaseSkill abstract class in src/skills/base_skill.py (execute method, dependency injection for services, SkillResult return type)
- [X] T012 Create BaseWatcher abstract class in src/watchers/base_watcher.py (event handling interface, debouncing logic)

### Entity Models

- [X] T013 [P] Create Task model in src/models/task.py (YAML frontmatter parsing, state machine validation, priority/approval detection rules)
- [X] T014 [P] Create Plan model in src/models/plan.py (step dependency validation, estimated effort calculation)
- [X] T015 [P] Create Approval model in src/models/approval.py (expiry date calculation, status transitions, WhatsApp message formatting)
- [X] T016 [P] Create LogEntry model in src/models/log_entry.py (action types, actor tracking, daily log file aggregation)
- [X] T017 [P] Create Skill model in src/models/skill.py (metadata parsing from .skill.md files, retry policy handling)

### Core Services

- [X] T018 Implement FileService in src/services/file_service.py (read/write with locking, move files between folders, validate YAML structure)
- [X] T019 [P] Implement LoggerService in src/services/logger_service.py (structured logging with structlog, audit trail creation, daily log file management)
- [X] T020 [P] Implement WhatsAppService in src/services/whatsapp_service.py (Twilio SDK integration, message sending with retry, webhook handling for responses)
- [X] T021 Implement DashboardService in src/services/dashboard_service.py (aggregate task counts by status, recent activity tracking, update Dashboard.md with file locking)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Incoming Message Analysis (Priority: P1) 🎯 MVP

**Goal**: Analyze incoming WhatsApp messages, assign priority, detect approval requirements, and update task status

**Independent Test**: Place a new task file in vault/Needs_Action/ with WhatsApp message content. Verify that analyze_whatsapp skill updates the file with priority (High/Medium/Low), approval_required flag (true/false), and status changed to "analyzed"

### Implementation for User Story 1

- [X] T022 [US1] Implement keyword detection logic in src/skills/analyze_whatsapp.py (urgency keywords for priority: urgent/ASAP/critical/emergency/immediately → High, soon/important/priority → Medium, default → Low)
- [X] T023 [US1] Implement approval detection logic in src/skills/analyze_whatsapp.py (financial keywords: payment/transfer/invoice/budget/cost, data modification keywords: delete/remove/modify/change, external system keywords: API/integration/third-party)
- [X] T024 [US1] Implement AnalyzeWhatsAppSkill class in src/skills/analyze_whatsapp.py (inherit from BaseSkill, execute method reads task file, analyzes content, updates frontmatter with priority/approval_required/analyzed_date, changes status to "analyzed")
- [X] T025 [US1] Add error handling for malformed YAML and missing required fields in src/skills/analyze_whatsapp.py (log errors, mark task with validation_failed state)
- [X] T026 [US1] Add logging for skill execution in src/skills/analyze_whatsapp.py (log input task, detected keywords, assigned priority, approval flag, execution duration)
- [X] T027 [US1] Create skill definition file vault/skills/analyze_whatsapp.skill.md (metadata: name, display_name, description, input_folder=Needs_Action, trigger_event=file_created, timeout_seconds=30, retry_policy)
- [X] T028 [US1] Update DashboardService to reflect analyzed tasks in src/services/dashboard_service.py (increment analyzed count, add to recent activity)

**Checkpoint**: At this point, User Story 1 should be fully functional - tasks can be analyzed independently

---

## Phase 4: User Story 2 - Plan Generation (Priority: P2)

**Goal**: Generate structured execution plans with steps, dependencies, and resource requirements for analyzed tasks

**Independent Test**: Place an analyzed task file in vault/Needs_Action/ with priority and approval flags set. Verify that create_plan skill generates a new plan file in vault/Plans/ with structured steps, dependencies, and estimated effort

### Implementation for User Story 2

- [X] T029 [US2] Implement plan generation logic in src/skills/create_plan.py (analyze task description, break down into sequential steps with actions and expected outcomes)
- [X] T030 [US2] Implement step dependency calculation in src/skills/create_plan.py (determine which steps must complete before others, validate dependency references)
- [X] T031 [US2] Implement effort estimation in src/skills/create_plan.py (estimate time per step, calculate total estimated_effort as sum of step times)
- [X] T032 [US2] Implement CreatePlanSkill class in src/skills/create_plan.py (inherit from BaseSkill, execute method reads analyzed task, generates plan with unique PLAN-YYYYMMDD-NNNN ID, writes to Plans/ folder)
- [X] T033 [US2] Add resource requirements detection in src/skills/create_plan.py (identify tools, access, or data needed based on task content)
- [X] T034 [US2] Add cross-reference handling in src/skills/create_plan.py (detect references to other tasks/plans, include wiki-link syntax)
- [X] T035 [US2] Update task status to "planned" after plan creation in src/skills/create_plan.py (update task file frontmatter, log state transition)
- [X] T036 [US2] Add logging for plan generation in src/skills/create_plan.py (log task ID, number of steps, estimated effort, approval flag, execution duration)
- [X] T037 [US2] Create skill definition file vault/skills/create_plan.skill.md (metadata: name, display_name, description, input_folder=Needs_Action, output_folder=Plans, dependencies=[analyze_whatsapp], trigger_event=file_modified, timeout_seconds=120)
- [X] T038 [US2] Update DashboardService to reflect planned tasks in src/services/dashboard_service.py (increment planned count, add to recent activity)

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently - tasks can be analyzed and planned

---

## Phase 5: User Story 3 - Approval Request Creation (Priority: P3)

**Goal**: Create formal approval requests with WhatsApp messages for plans requiring human approval, track approval status, send reminders, and handle timeouts

**Independent Test**: Place a plan file in vault/Plans/ with approval_required=true. Verify that create_approval skill generates an approval request in vault/Pending_Approval/, sends a formatted WhatsApp message, and logs the request

### Implementation for User Story 3

- [X] T039 [US3] Implement WhatsApp message formatting in src/skills/create_approval.py (format approval request with task title, ID, priority, plan summary, impact assessment, response instructions, expiry date)
- [X] T040 [US3] Implement impact assessment generation in src/skills/create_approval.py (analyze plan steps to determine what will happen if approved, extract key actions and consequences)
- [X] T041 [US3] Implement CreateApprovalSkill class in src/skills/create_approval.py (inherit from BaseSkill, execute method reads plan file, creates approval request with unique APPROVAL-YYYYMMDD-NNNN ID, writes to Pending_Approval/ folder)
- [X] T042 [US3] Add WhatsApp message sending in src/skills/create_approval.py (use WhatsAppService to send formatted message, handle API errors with retry logic)
- [X] T043 [US3] Update task and plan status to "pending_approval" in src/skills/create_approval.py (update both task and plan files, log state transitions)
- [X] T044 [US3] Implement approval reminder logic in src/skills/create_approval.py (check approval requests pending for 12+ hours, send reminder via WhatsApp, set reminder_sent flag)
- [X] T045 [US3] Implement approval timeout logic in src/skills/create_approval.py (check approval requests pending for 24+ hours, move to Rejected/ folder with timeout reason, update status to "expired")
- [X] T046 [US3] Implement approval response parsing in src/services/whatsapp_service.py (parse incoming WhatsApp messages for "Approved [task-id]" or "Rejected [task-id] [reason]", extract task ID and decision)
- [X] T047 [US3] Implement approval response handling in src/skills/create_approval.py (update approval request with response_date, response_message, responder, status=approved/rejected, move task to Approved/ or Rejected/ folder)
- [X] T048 [US3] Add logging for approval operations in src/skills/create_approval.py (log approval request creation, WhatsApp message sent, reminder sent, timeout triggered, human response received)
- [X] T049 [US3] Create skill definition file vault/skills/create_approval.skill.md (metadata: name, display_name, description, input_folder=Plans, output_folder=Pending_Approval, dependencies=[create_plan], trigger_event=file_created, timeout_seconds=60)
- [X] T050 [US3] Update DashboardService to reflect pending approvals in src/services/dashboard_service.py (increment pending_approval count, track approval age, highlight overdue approvals >12h)

**Checkpoint**: At this point, User Stories 1, 2, AND 3 should all work independently - tasks can be analyzed, planned, and submitted for approval

---

## Phase 6: User Story 4 - Task Finalization (Priority: P4)

**Goal**: Finalize completed tasks by moving them to Done/ folder, creating log entries with execution details, and updating dashboard

**Independent Test**: Place approved or rejected task files in vault/Approved/ or vault/Rejected/ folders. Verify that finalize_task skill moves them to vault/Done/, creates log entries in vault/Logs/, and updates Dashboard.md

### Implementation for User Story 4

- [X] T051 [US4] Implement FinalizeTaskSkill class in src/skills/finalize_task.py (inherit from BaseSkill, execute method reads task from Approved/ or Rejected/ folder)
- [X] T052 [US4] Add task completion logic in src/skills/finalize_task.py (update task status to "completed", set completion timestamp, preserve approval/rejection reason)
- [X] T053 [US4] Add file movement logic in src/skills/finalize_task.py (move task file from Approved/ or Rejected/ to Done/ folder using FileService with locking)
- [X] T054 [US4] Add log entry creation in src/skills/finalize_task.py (create comprehensive log entry with all state transitions, timestamps, actors, input/output data)
- [X] T055 [US4] Add audit trail preservation in src/skills/finalize_task.py (ensure all related files - task, plan, approval - maintain referential integrity, no data loss)
- [X] T056 [US4] Add concurrent finalization handling in src/skills/finalize_task.py (handle multiple tasks being finalized in sequence, maintain unique audit trails, prevent corruption)
- [X] T057 [US4] Add logging for finalization operations in src/skills/finalize_task.py (log task ID, final status, completion timestamp, execution duration)
- [X] T058 [US4] Create skill definition file vault/skills/finalize_task.skill.md (metadata: name, display_name, description, input_folder=Approved,Rejected, output_folder=Done, trigger_event=file_created, timeout_seconds=30)
- [X] T059 [US4] Update DashboardService to reflect completed tasks in src/services/dashboard_service.py (increment completed count, remove from active counts, add to recent activity)

**Checkpoint**: All user stories should now be independently functional - complete workflow from analysis to finalization

---

## Phase 7: Watcher Integration (Cross-Story Infrastructure)

**Purpose**: Integrate all skills with file system watcher for automated workflow execution

**⚠️ NOTE**: This phase ties all user stories together into an automated workflow

- [X] T060 Implement FolderWatcher class in src/watchers/folder_watcher.py (inherit from BaseWatcher, use watchdog Observer pattern, monitor all vault folders)
- [X] T061 Add event routing logic in src/watchers/folder_watcher.py (route file_created/file_modified events to appropriate skills based on folder: Needs_Action→analyze_whatsapp, Plans→create_approval, Approved/Rejected→finalize_task)
- [X] T062 Add event debouncing in src/watchers/folder_watcher.py (300ms debounce to handle rapid file modifications, prevent duplicate skill executions)
- [X] T063 Add skill invocation logic in src/watchers/folder_watcher.py (dynamically import skill modules, inject dependencies, execute skills asynchronously with asyncio)
- [X] T064 Add error handling and recovery in src/watchers/folder_watcher.py (catch skill execution errors, log failures, retry with exponential backoff per skill retry_policy)
- [X] T065 Add manual file movement detection in src/watchers/folder_watcher.py (detect files moved outside skill workflow, log manual overrides, maintain audit trail)
- [X] T066 Create watcher entry point script in src/watchers/__main__.py (load environment variables, initialize services, start FolderWatcher, handle graceful shutdown)
- [X] T067 [P] Create systemd service file in scripts/systemd/workflow-watcher.service (for Linux deployment)
- [X] T068 [P] Create Windows service installation script in scripts/windows/install-service.ps1 (using NSSM)

**Checkpoint**: Automated workflow is now operational - file changes trigger skills automatically

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories and production readiness

- [X] T069 [P] Add comprehensive docstrings to all modules (Google-style docstrings for classes and methods)
- [X] T070 [P] Create sample task files in tests/fixtures/sample_tasks/ (various priorities, approval scenarios, edge cases)
- [X] T071 [P] Create sample plan files in tests/fixtures/sample_plans/ (different complexity levels, dependency scenarios)
- [X] T072 [P] Create mock WhatsApp response fixtures in tests/fixtures/mock_whatsapp_responses/ (approved, rejected, malformed responses)
- [X] T073 Add idempotency validation across all skills (verify running same skill multiple times produces consistent results)
- [X] T074 Add performance monitoring in src/services/logger_service.py (track skill execution times, identify bottlenecks, ensure <30s analysis, <2min planning, <1min approval)
- [X] T075 Add data integrity validation in src/services/file_service.py (verify referential integrity, state consistency, timestamp ordering)
- [X] T076 Validate quickstart.md instructions (follow setup steps, verify all commands work, test sample workflow end-to-end)
- [X] T077 [P] Create deployment documentation in docs/deployment.md (systemd setup, Windows service setup, environment configuration, monitoring)
- [X] T078 [P] Create troubleshooting guide in docs/troubleshooting.md (common errors, file lock issues, WhatsApp API failures, watcher not detecting files)
- [X] T079 Add security review (validate .env not committed, check for credential exposure, verify file permissions, audit WhatsApp message content)
- [X] T080 Run end-to-end workflow validation (create task → analyze → plan → approve → finalize, verify all state transitions, check audit trail completeness)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-6)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3 → P4)
- **Watcher Integration (Phase 7)**: Depends on all desired user stories being complete
- **Polish (Phase 8)**: Depends on Watcher Integration completion

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Depends on US1 for analyzed tasks but independently testable
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Depends on US2 for plans but independently testable
- **User Story 4 (P4)**: Can start after Foundational (Phase 2) - Depends on US3 for approved/rejected tasks but independently testable

### Within Each User Story

- Models before services (Foundational phase)
- Services before skills
- Core skill logic before error handling
- Skill implementation before skill definition file
- Dashboard updates after skill completion

### Parallel Opportunities

- **Phase 1 (Setup)**: T003, T004, T005, T007, T008 can run in parallel
- **Phase 2 (Foundational)**:
  - T009, T010 can run in parallel (utilities)
  - T013, T014, T015, T016, T017 can run in parallel (models)
  - T019, T020 can run in parallel (services, after T018)
- **Phase 3-6 (User Stories)**: Once Foundational completes, all user stories can start in parallel by different team members
- **Phase 8 (Polish)**: T069, T070, T071, T072, T077, T078 can run in parallel

---

## Parallel Example: Foundational Phase

```bash
# Launch all utility tasks together:
Task: "Implement cross-platform file locking in src/utils/file_lock.py"
Task: "Implement YAML frontmatter parser in src/utils/yaml_parser.py"

# Launch all model tasks together (after utilities):
Task: "Create Task model in src/models/task.py"
Task: "Create Plan model in src/models/plan.py"
Task: "Create Approval model in src/models/approval.py"
Task: "Create LogEntry model in src/models/log_entry.py"
Task: "Create Skill model in src/models/skill.py"
```

---

## Parallel Example: User Stories (After Foundational)

```bash
# With 4 developers, work on all stories in parallel:
Developer A: User Story 1 (T022-T028) - Incoming Message Analysis
Developer B: User Story 2 (T029-T038) - Plan Generation
Developer C: User Story 3 (T039-T050) - Approval Request Creation
Developer D: User Story 4 (T051-T059) - Task Finalization
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T008)
2. Complete Phase 2: Foundational (T009-T021) - CRITICAL - blocks all stories
3. Complete Phase 3: User Story 1 (T022-T028)
4. **STOP and VALIDATE**: Test User Story 1 independently by placing task files in Needs_Action/
5. Deploy/demo if ready - basic task analysis is working

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP! - Task analysis working)
3. Add User Story 2 → Test independently → Deploy/Demo (Task analysis + planning working)
4. Add User Story 3 → Test independently → Deploy/Demo (Full approval workflow working)
5. Add User Story 4 → Test independently → Deploy/Demo (Complete workflow with finalization)
6. Add Watcher Integration → Automated workflow operational
7. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together (T001-T021)
2. Once Foundational is done:
   - Developer A: User Story 1 (T022-T028)
   - Developer B: User Story 2 (T029-T038)
   - Developer C: User Story 3 (T039-T050)
   - Developer D: User Story 4 (T051-T059)
3. Stories complete and integrate independently
4. Team integrates with Watcher (T060-T068)
5. Team polishes together (T069-T080)

---

## Task Summary

**Total Tasks**: 80

**Tasks by Phase**:
- Phase 1 (Setup): 8 tasks
- Phase 2 (Foundational): 13 tasks
- Phase 3 (User Story 1): 7 tasks
- Phase 4 (User Story 2): 10 tasks
- Phase 5 (User Story 3): 12 tasks
- Phase 6 (User Story 4): 9 tasks
- Phase 7 (Watcher Integration): 9 tasks
- Phase 8 (Polish): 12 tasks

**Parallel Opportunities**: 23 tasks marked [P] can run in parallel within their phase

**Independent Test Criteria**:
- **US1**: Place task file in Needs_Action/, verify analysis updates (priority, approval_required, status)
- **US2**: Place analyzed task in Needs_Action/, verify plan generation in Plans/
- **US3**: Place plan in Plans/ with approval_required=true, verify approval request in Pending_Approval/ and WhatsApp message sent
- **US4**: Place approved/rejected task in Approved/Rejected/, verify move to Done/ and log entry creation

**Suggested MVP Scope**: Phase 1 + Phase 2 + Phase 3 (User Story 1 only) = 28 tasks

---

## Notes

- [P] tasks = different files, no dependencies within phase
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Tests are NOT included as they were not requested in the specification
- All file paths follow the structure defined in plan.md
- Vault structure must be created before watcher can operate
- WhatsApp service requires Twilio credentials in .env file
