# Feature Specification: Agent Skill Workflow System

**Feature Branch**: `001-agent-skill-workflow`
**Created**: 2026-01-13
**Status**: Draft
**Input**: User description: "Specify actions for each Agent Skill: analyze_whatsapp, create_plan, create_approval, finalize_task"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Incoming Message Analysis (Priority: P1)

When a new message arrives via WhatsApp, the system analyzes its content, determines priority, identifies whether approval is required, and updates the task status accordingly. This is the entry point for all work items.

**Why this priority**: This is the foundation of the workflow - without analyzing incoming messages, no other skills can function. It's the critical first step that enables all downstream processing.

**Independent Test**: Can be fully tested by placing a new task file in Needs_Action folder and verifying that the skill correctly analyzes content, assigns priority (High/Medium/Low), detects approval requirements, and updates the task's frontmatter status field.

**Acceptance Scenarios**:

1. **Given** a new task file exists in Needs_Action/ with WhatsApp message content, **When** the analyze_whatsapp skill runs, **Then** the task file is updated with priority level, approval_required flag, and status set to "analyzed"
2. **Given** a task contains keywords indicating urgency (e.g., "urgent", "ASAP", "critical"), **When** analysis runs, **Then** priority is set to "High"
3. **Given** a task involves financial transactions or data changes, **When** analysis runs, **Then** approval_required flag is set to true
4. **Given** a task file has malformed content or missing required fields, **When** analysis runs, **Then** the task is marked with error status and moved to a validation_failed state

---

### User Story 2 - Plan Generation (Priority: P2)

After a task has been analyzed, the system generates a detailed plan with suggested steps for completing the task. The plan includes action items, dependencies, estimated effort, and resource requirements.

**Why this priority**: Once tasks are analyzed, they need actionable plans before approval or execution. This transforms raw requests into structured work items.

**Independent Test**: Can be tested by placing an analyzed task file in Needs_Action/ and verifying that the create_plan skill generates a new file in Plans/ with structured steps, dependencies, and resource requirements.

**Acceptance Scenarios**:

1. **Given** an analyzed task file in Needs_Action/ with priority and approval flags set, **When** create_plan skill runs, **Then** a new plan file is created in Plans/ with task breakdown, dependencies, and estimated effort
2. **Given** a task requires multiple sequential steps, **When** plan is generated, **Then** steps are ordered with clear dependencies indicated
3. **Given** a task is simple and requires no approval, **When** plan is generated, **Then** the plan includes a flag indicating it can proceed directly to execution
4. **Given** a task references other existing tasks or plans, **When** plan is generated, **Then** cross-references are included using wiki-link syntax

---

### User Story 3 - Approval Request Creation (Priority: P3)

For plans that require human approval, the system creates a formal approval request with all necessary context, sends it via WhatsApp, and tracks the approval status.

**Why this priority**: Approval is required before execution for significant actions, but only after a plan exists. This ensures human oversight for critical decisions.

**Independent Test**: Can be tested by placing a plan file requiring approval in Plans/ and verifying that create_approval skill generates an approval request in Pending_Approval/, formats a WhatsApp message, and logs the request.

**Acceptance Scenarios**:

1. **Given** a plan file in Plans/ with approval_required flag set to true, **When** create_approval skill runs, **Then** an approval request file is created in Pending_Approval/ with formatted WhatsApp message content
2. **Given** an approval request is created, **When** the skill completes, **Then** the WhatsApp message includes task ID, description, impact assessment, and response instructions
3. **Given** an approval request has been pending for 12 hours, **When** reminder check runs, **Then** a reminder message is sent via WhatsApp
4. **Given** an approval request has been pending for 24 hours without response, **When** timeout check runs, **Then** the request is moved to Rejected/ with reason "Approval timeout"

---

### User Story 4 - Task Finalization (Priority: P4)

After a task has been approved or rejected, the system finalizes it by moving it to the appropriate completion folder (Done/ or Rejected/), updating logs with execution details, and recording timestamps for audit purposes.

**Why this priority**: This is the final step in the workflow, ensuring proper archival and audit trail. It's essential but only happens after all other steps are complete.

**Independent Test**: Can be tested by placing approved or rejected task files in Approved/ or Rejected/ folders and verifying that finalize_task skill moves them to Done/, updates Logs/, and records completion timestamps.

**Acceptance Scenarios**:

1. **Given** an approved task file in Approved/ folder, **When** finalize_task skill runs, **Then** the task is moved to Done/, a log entry is created in Logs/ with completion timestamp, and task status is set to "completed"
2. **Given** a rejected task file in Rejected/ folder, **When** finalize_task skill runs, **Then** the task is moved to Done/ with rejection reason preserved, and a log entry records the rejection
3. **Given** a task is finalized, **When** the skill completes, **Then** Dashboard.md is updated to reflect the state change and remove the task from active counts
4. **Given** multiple tasks are finalized in sequence, **When** finalization runs, **Then** each task maintains its unique audit trail with no data loss or corruption

---

### Edge Cases

- What happens when a task file is manually moved between folders outside the skill workflow?
- How does the system handle concurrent modifications to the same task file by multiple skills?
- What happens when WhatsApp API is unavailable during approval request creation?
- How does the system recover if a skill crashes mid-execution?
- What happens when a task file has corrupted YAML frontmatter?
- How does the system handle circular dependencies between tasks?
- What happens when the Logs/ folder reaches storage capacity?
- How does the system handle tasks that are approved after the timeout period has expired?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST analyze incoming task files in Needs_Action/ folder and extract message content, sender information, and timestamp
- **FR-002**: System MUST assign priority levels (High, Medium, Low) based on content analysis using keyword detection and urgency indicators
- **FR-003**: System MUST detect whether a task requires approval based on predefined criteria (financial impact, data modifications, external system access)
- **FR-004**: System MUST update task file frontmatter with analysis results including priority, approval_required flag, and analyzed timestamp
- **FR-005**: System MUST generate structured plans with task breakdown, dependencies, estimated effort, and resource requirements
- **FR-006**: System MUST create plan files in Plans/ folder with unique identifiers and cross-references to source tasks
- **FR-007**: System MUST create approval request files in Pending_Approval/ folder for tasks requiring human approval
- **FR-008**: System MUST format WhatsApp approval messages with task ID, description, impact assessment, and response instructions
- **FR-009**: System MUST track approval request timestamps and send reminders after 12 hours
- **FR-010**: System MUST move expired approval requests (24+ hours) to Rejected/ folder with timeout reason
- **FR-011**: System MUST finalize completed tasks by moving them to Done/ folder and creating log entries
- **FR-012**: System MUST preserve complete audit trail including all state transitions, timestamps, and actors (human/system)
- **FR-013**: System MUST update Dashboard.md to reflect current state distribution across all folders
- **FR-014**: System MUST handle file locking to prevent concurrent modifications
- **FR-015**: System MUST validate YAML frontmatter structure before processing any task file
- **FR-016**: System MUST log all skill executions with inputs, outputs, and status (success/failure/error)
- **FR-017**: System MUST support manual override by allowing direct file movement between folders with audit logging
- **FR-018**: System MUST maintain idempotency - running the same skill multiple times on the same file produces consistent results

### Key Entities

- **Task**: Represents a work item progressing through the workflow. Key attributes: id, title, description, priority (High/Medium/Low), status (needs_action/analyzed/planned/pending_approval/approved/rejected/completed), approval_required (boolean), created_date, updated_date, source (WhatsApp message reference)

- **Plan**: Represents a structured execution plan for a task. Key attributes: id, task_id (reference to source task), steps (ordered list), dependencies (references to other tasks/plans), estimated_effort, resource_requirements, approval_required (boolean), created_date

- **Approval Request**: Represents a pending approval for a plan. Key attributes: id, plan_id (reference to plan), task_id (reference to original task), request_message (formatted WhatsApp text), created_date, expiry_date (created_date + 24h), reminder_sent (boolean), status (pending/approved/rejected/expired)

- **Log Entry**: Represents an audit trail record. Key attributes: id, timestamp, action (skill execution, state transition, approval response), actor (human/system), entity_type (task/plan/approval), entity_id, input_data, output_data, status (success/failure/error), error_message (if applicable)

- **Skill**: Represents an executable capability. Key attributes: name (analyze_whatsapp/create_plan/create_approval/finalize_task), input_folder, output_folder, dependencies (other skills that must run first), execution_log (references to log entries)

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Tasks are analyzed and prioritized within 30 seconds of appearing in Needs_Action/ folder
- **SC-002**: Plans are generated within 2 minutes of task analysis completion
- **SC-003**: Approval requests are created and WhatsApp messages sent within 1 minute of plan completion
- **SC-004**: 100% of state transitions are logged with complete audit trail (no missing timestamps or actors)
- **SC-005**: Dashboard.md reflects current state within 5 seconds of any task state change
- **SC-006**: System handles at least 50 concurrent tasks across all workflow states without performance degradation
- **SC-007**: 95% of tasks complete the full workflow (Needs_Action → Done) within 48 hours for approved tasks
- **SC-008**: Zero data loss or corruption occurs during file movements between folders
- **SC-009**: Manual file movements are detected and logged within 10 seconds
- **SC-010**: System recovers from skill execution failures within 1 minute and logs error details
- **SC-011**: Approval reminders are sent within 5 minutes of the 12-hour threshold
- **SC-012**: Expired approval requests are moved to Rejected/ within 5 minutes of the 24-hour timeout

## Assumptions

- WhatsApp integration is already configured and functional (Twilio account or whatsapp-web.js)
- Obsidian vault structure exists with all required folders (Needs_Action, Plans, Pending_Approval, Approved, Rejected, Done, Logs, skills, watchers)
- Python watcher scripts are running as background processes monitoring folder changes
- Task files follow the markdown format with YAML frontmatter as defined in constitution
- Human approvers respond via WhatsApp using the specified format (e.g., "Approved [task-id]")
- File system supports file locking mechanisms to prevent concurrent access issues
- Log retention policy (90 days) is enforced by separate cleanup process
- Dashboard.md is generated/updated by Dataview queries or separate automation script
- Skills are defined as .skill.md files in the skills/ folder with proper frontmatter
- Network connectivity is stable for WhatsApp API calls (with retry logic for transient failures)

## Dependencies

- Constitution principles (Human-in-the-Loop Approval, Skill-Based Modularity, Markdown-First Knowledge Base, Watcher-Driven Automation, Structured Workflow States, Observability & Audit Trail)
- Python 3.13+ with required packages (watchdog, pyyaml, python-dotenv, twilio, structlog)
- Obsidian v1.10.6+ with Dataview and Templater plugins
- WhatsApp integration (Twilio or whatsapp-web.js)
- File system with folder structure as defined in constitution

## Out of Scope

- Implementation of the actual skill execution logic (this spec defines WHAT each skill does, not HOW)
- WhatsApp message parsing and authentication (assumed to be handled by separate integration layer)
- Dashboard UI design and visualization (assumed to be handled by Obsidian with Dataview)
- Skill scheduling and orchestration (assumed to be handled by watcher scripts)
- Error recovery strategies for external API failures (basic retry logic assumed, advanced strategies out of scope)
- Multi-user collaboration and conflict resolution (single user assumed)
- Skill versioning and rollback mechanisms
- Performance optimization beyond stated success criteria
- Integration with external project management tools (Jira, Trello, etc.)
