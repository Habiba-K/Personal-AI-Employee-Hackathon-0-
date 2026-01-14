# Data Model: Agent Skill Workflow System

**Feature**: 001-agent-skill-workflow
**Date**: 2026-01-13
**Purpose**: Define entities, attributes, relationships, and validation rules

## Entity Relationship Diagram

```
┌─────────────┐
│   Task      │
│  (source)   │
└──────┬──────┘
       │ 1
       │ creates
       │ 1
┌──────▼──────┐
│    Plan     │
└──────┬──────┘
       │ 1
       │ requires (if approval_required=true)
       │ 1
┌──────▼──────────────┐
│  Approval Request   │
└─────────────────────┘

All entities generate:
       │ *
       │ logs
       │ *
┌──────▼──────┐
│  Log Entry  │
└─────────────┘

Skills execute on entities:
┌─────────────┐
│    Skill    │
│ (metadata)  │
└─────────────┘
```

---

## 1. Task Entity

**Purpose**: Represents a work item progressing through the workflow from incoming WhatsApp message to completion.

**Storage**: Markdown file with YAML frontmatter in vault folders (Needs_Action, Plans, Approved, Rejected, Done)

### Attributes

| Attribute | Type | Required | Validation | Description |
|-----------|------|----------|------------|-------------|
| `id` | string | Yes | Format: `TASK-YYYYMMDD-NNNN` | Unique identifier (e.g., TASK-20260113-0001) |
| `title` | string | Yes | 3-100 chars | Brief task description |
| `description` | string | Yes | 10-5000 chars | Full task details from WhatsApp message |
| `priority` | enum | Yes | High \| Medium \| Low | Assigned by analyze_whatsapp skill |
| `status` | enum | Yes | See state machine below | Current workflow state |
| `approval_required` | boolean | Yes | true \| false | Whether human approval needed |
| `created_date` | datetime | Yes | ISO 8601 format | When task was created |
| `updated_date` | datetime | Yes | ISO 8601 format | Last modification timestamp |
| `analyzed_date` | datetime | No | ISO 8601 format | When analyze_whatsapp completed |
| `source` | object | Yes | See source schema | WhatsApp message reference |
| `tags` | array[string] | No | Max 10 tags | User-defined tags for categorization |
| `related_tasks` | array[string] | No | Task IDs | References to related tasks |

### Source Object Schema

```yaml
source:
  type: whatsapp
  sender: "+1234567890"
  sender_name: "John Doe"
  message_id: "wamid.HBgNMTIzNDU2Nzg5MAVCABIYIDNBMjBGRjg3QzRBMjQ5NTY4NjY3RjVBNzY4QzQwRjAyAA=="
  received_at: "2026-01-13T10:30:00Z"
  raw_content: "Original WhatsApp message text..."
```

### Status State Machine

```
needs_action → analyzed → planned → pending_approval → approved → completed
                                                      ↓
                                                   rejected → completed
```

**Valid Transitions**:
- `needs_action` → `analyzed` (via analyze_whatsapp skill)
- `analyzed` → `planned` (via create_plan skill)
- `planned` → `pending_approval` (via create_approval skill, if approval_required=true)
- `planned` → `approved` (if approval_required=false, auto-approved)
- `pending_approval` → `approved` (via human approval response)
- `pending_approval` → `rejected` (via human rejection or timeout)
- `approved` → `completed` (via finalize_task skill)
- `rejected` → `completed` (via finalize_task skill)

### Validation Rules

1. **Priority Assignment**:
   - `High`: Contains keywords ["urgent", "ASAP", "critical", "emergency", "immediately"]
   - `Medium`: Contains keywords ["soon", "important", "priority"]
   - `Low`: Default if no urgency keywords detected

2. **Approval Required Detection**:
   - `true` if: financial keywords ["payment", "transfer", "invoice", "budget", "cost"]
   - `true` if: data modification keywords ["delete", "remove", "modify", "change", "update database"]
   - `true` if: external system keywords ["API", "integration", "third-party", "external"]
   - `false` otherwise

3. **ID Format**: `TASK-YYYYMMDD-NNNN` where NNNN is zero-padded sequence number for that day

### Example YAML Frontmatter

```yaml
---
id: TASK-20260113-0001
title: "Process invoice payment for vendor"
priority: High
status: pending_approval
approval_required: true
created_date: 2026-01-13T10:30:00Z
updated_date: 2026-01-13T10:35:22Z
analyzed_date: 2026-01-13T10:30:15Z
source:
  type: whatsapp
  sender: "+1234567890"
  sender_name: "John Doe"
  message_id: "wamid.HBgNMTIzNDU2Nzg5MAVCABIYIDNBMjBGRjg3QzRBMjQ5NTY4NjY3RjVBNzY4QzQwRjAyAA=="
  received_at: "2026-01-13T10:30:00Z"
  raw_content: "Please process the invoice payment for Acme Corp - $5,000 due today"
tags: [finance, urgent, vendor-payment]
related_tasks: []
---

# Process invoice payment for vendor

## Description
Please process the invoice payment for Acme Corp - $5,000 due today

## Analysis Notes
- Priority: High (contains "today" urgency indicator)
- Approval required: Yes (financial transaction detected)
- Estimated effort: 30 minutes
```

---

## 2. Plan Entity

**Purpose**: Represents a structured execution plan for a task with steps, dependencies, and resource requirements.

**Storage**: Markdown file with YAML frontmatter in Plans/ folder

### Attributes

| Attribute | Type | Required | Validation | Description |
|-----------|------|----------|------------|-------------|
| `id` | string | Yes | Format: `PLAN-YYYYMMDD-NNNN` | Unique identifier |
| `task_id` | string | Yes | Valid Task ID | Reference to source task |
| `title` | string | Yes | 3-100 chars | Plan title (usually matches task title) |
| `steps` | array[object] | Yes | Min 1 step | Ordered list of execution steps |
| `dependencies` | array[string] | No | Task/Plan IDs | References to prerequisite tasks or plans |
| `estimated_effort` | string | Yes | Format: "Xh Ym" | Estimated time to complete (e.g., "2h 30m") |
| `resource_requirements` | array[string] | No | Max 10 items | Required resources (tools, access, data) |
| `approval_required` | boolean | Yes | true \| false | Inherited from task or determined by plan complexity |
| `created_date` | datetime | Yes | ISO 8601 format | When plan was generated |
| `updated_date` | datetime | Yes | ISO 8601 format | Last modification timestamp |

### Step Object Schema

```yaml
steps:
  - step_number: 1
    action: "Verify invoice details in accounting system"
    expected_outcome: "Invoice ID and amount confirmed"
    dependencies: []
    estimated_time: "10m"
  - step_number: 2
    action: "Initiate payment through banking portal"
    expected_outcome: "Payment confirmation number received"
    dependencies: [1]
    estimated_time: "15m"
```

### Validation Rules

1. **Step Dependencies**: Referenced step numbers must exist and be less than current step number
2. **Estimated Effort**: Must be sum of all step estimated_time values
3. **Approval Required**: Inherits from task unless plan introduces new risks (e.g., irreversible actions)

### Example YAML Frontmatter

```yaml
---
id: PLAN-20260113-0001
task_id: TASK-20260113-0001
title: "Process invoice payment for vendor"
steps:
  - step_number: 1
    action: "Verify invoice details in accounting system"
    expected_outcome: "Invoice ID and amount confirmed"
    dependencies: []
    estimated_time: "10m"
  - step_number: 2
    action: "Check vendor payment details are current"
    expected_outcome: "Bank account verified"
    dependencies: [1]
    estimated_time: "5m"
  - step_number: 3
    action: "Initiate payment through banking portal"
    expected_outcome: "Payment confirmation number received"
    dependencies: [1, 2]
    estimated_time: "15m"
dependencies: []
estimated_effort: "30m"
resource_requirements:
  - "Access to accounting system"
  - "Access to banking portal"
  - "Invoice document"
approval_required: true
created_date: 2026-01-13T10:31:00Z
updated_date: 2026-01-13T10:31:00Z
---

# Plan: Process invoice payment for vendor

[Plan details in markdown body...]
```

---

## 3. Approval Request Entity

**Purpose**: Represents a pending approval for a plan requiring human decision.

**Storage**: Markdown file with YAML frontmatter in Pending_Approval/ folder

### Attributes

| Attribute | Type | Required | Validation | Description |
|-----------|------|----------|------------|-------------|
| `id` | string | Yes | Format: `APPROVAL-YYYYMMDD-NNNN` | Unique identifier |
| `plan_id` | string | Yes | Valid Plan ID | Reference to plan requiring approval |
| `task_id` | string | Yes | Valid Task ID | Reference to original task |
| `request_message` | string | Yes | 50-1000 chars | Formatted WhatsApp message text |
| `impact_assessment` | string | Yes | 20-500 chars | Description of what will happen if approved |
| `created_date` | datetime | Yes | ISO 8601 format | When approval request was created |
| `expiry_date` | datetime | Yes | ISO 8601 format | created_date + 24 hours |
| `reminder_sent` | boolean | Yes | true \| false | Whether 12-hour reminder was sent |
| `reminder_sent_at` | datetime | No | ISO 8601 format | When reminder was sent |
| `status` | enum | Yes | pending \| approved \| rejected \| expired | Current approval status |
| `response_date` | datetime | No | ISO 8601 format | When human responded |
| `response_message` | string | No | Max 500 chars | Human's response text |
| `responder` | string | No | Phone number | Who approved/rejected |

### Status State Machine

```
pending → approved
        ↓
        rejected
        ↓
        expired (if no response after 24h)
```

### Validation Rules

1. **Expiry Date**: Must be exactly 24 hours after created_date
2. **Reminder Timing**: Sent at created_date + 12 hours if status still "pending"
3. **Response Required**: approved/rejected status requires response_date, response_message, and responder
4. **Timeout**: Status automatically changes to "expired" if pending for 24+ hours

### WhatsApp Message Format

```
🔔 APPROVAL REQUIRED

Task: {task_title}
ID: {task_id}
Priority: {priority}

Plan Summary:
{first 200 chars of plan steps}

Impact: {impact_assessment}

Estimated Time: {estimated_effort}

Reply with:
✅ "Approved {task_id}" to approve
❌ "Rejected {task_id} [reason]" to reject

Expires: {expiry_date in human-readable format}
```

### Example YAML Frontmatter

```yaml
---
id: APPROVAL-20260113-0001
plan_id: PLAN-20260113-0001
task_id: TASK-20260113-0001
request_message: |
  🔔 APPROVAL REQUIRED

  Task: Process invoice payment for vendor
  ID: TASK-20260113-0001
  Priority: High

  Plan Summary:
  1. Verify invoice details in accounting system
  2. Check vendor payment details are current
  3. Initiate payment through banking portal

  Impact: $5,000 payment will be initiated to Acme Corp

  Estimated Time: 30m

  Reply with:
  ✅ "Approved TASK-20260113-0001" to approve
  ❌ "Rejected TASK-20260113-0001 [reason]" to reject

  Expires: Today at 10:35 AM (24 hours)
impact_assessment: "$5,000 payment will be initiated to Acme Corp"
created_date: 2026-01-13T10:35:00Z
expiry_date: 2026-01-14T10:35:00Z
reminder_sent: false
status: pending
---

# Approval Request: Process invoice payment for vendor

[Approval details in markdown body...]
```

---

## 4. Log Entry Entity

**Purpose**: Represents an audit trail record for all system actions and state transitions.

**Storage**: Markdown file with YAML frontmatter in Logs/ folder (one file per day: `YYYY-MM-DD.log.md`)

### Attributes

| Attribute | Type | Required | Validation | Description |
|-----------|------|----------|------------|-------------|
| `id` | string | Yes | Format: `LOG-YYYYMMDD-NNNNNN` | Unique identifier (6-digit sequence) |
| `timestamp` | datetime | Yes | ISO 8601 format | When action occurred |
| `action` | enum | Yes | See action types below | Type of action performed |
| `actor` | enum | Yes | system \| human | Who performed the action |
| `actor_id` | string | No | Phone number if human | Identifier for human actors |
| `entity_type` | enum | Yes | task \| plan \| approval \| skill | Type of entity affected |
| `entity_id` | string | Yes | Valid entity ID | Reference to affected entity |
| `input_data` | object | No | JSON object | Input parameters for action |
| `output_data` | object | No | JSON object | Output results from action |
| `status` | enum | Yes | success \| failure \| error | Action outcome |
| `error_message` | string | No | Max 1000 chars | Error details if status=error |
| `duration_ms` | integer | No | Positive integer | Execution time in milliseconds |

### Action Types

- `skill_execution`: A skill was executed
- `state_transition`: Entity moved to new state
- `approval_response`: Human approved or rejected
- `file_created`: New file created
- `file_moved`: File moved between folders
- `file_updated`: File metadata updated
- `reminder_sent`: Approval reminder sent
- `timeout_triggered`: Approval expired

### Validation Rules

1. **Error Message**: Required if status="error"
2. **Actor ID**: Required if actor="human"
3. **Duration**: Required for skill_execution actions
4. **Daily Log File**: All entries for a day stored in single file `YYYY-MM-DD.log.md`

### Example Log Entries

```yaml
---
entries:
  - id: LOG-20260113-000001
    timestamp: 2026-01-13T10:30:15Z
    action: skill_execution
    actor: system
    entity_type: task
    entity_id: TASK-20260113-0001
    input_data:
      skill: analyze_whatsapp
      file_path: "vault/Needs_Action/TASK-20260113-0001.md"
    output_data:
      priority: High
      approval_required: true
      keywords_detected: ["payment", "today"]
    status: success
    duration_ms: 1250

  - id: LOG-20260113-000002
    timestamp: 2026-01-13T10:31:00Z
    action: state_transition
    actor: system
    entity_type: task
    entity_id: TASK-20260113-0001
    input_data:
      from_status: needs_action
      to_status: analyzed
    status: success
    duration_ms: 50

  - id: LOG-20260113-000003
    timestamp: 2026-01-13T10:45:30Z
    action: approval_response
    actor: human
    actor_id: "+1234567890"
    entity_type: approval
    entity_id: APPROVAL-20260113-0001
    input_data:
      response_text: "Approved TASK-20260113-0001"
    output_data:
      decision: approved
    status: success
---

# Log: 2026-01-13

[Human-readable log entries in markdown body...]
```

---

## 5. Skill Entity (Metadata)

**Purpose**: Represents metadata about an executable skill capability.

**Storage**: Markdown file with YAML frontmatter in vault/skills/ folder

### Attributes

| Attribute | Type | Required | Validation | Description |
|-----------|------|----------|------------|-------------|
| `name` | string | Yes | Snake_case | Skill identifier (e.g., analyze_whatsapp) |
| `display_name` | string | Yes | 3-50 chars | Human-readable name |
| `description` | string | Yes | 20-500 chars | What the skill does |
| `input_folder` | string | Yes | Valid folder path | Where skill reads files from |
| `output_folder` | string | No | Valid folder path | Where skill writes files to (if different) |
| `dependencies` | array[string] | No | Skill names | Other skills that must run first |
| `trigger_event` | enum | Yes | file_created \| file_modified \| manual | What triggers skill execution |
| `timeout_seconds` | integer | Yes | 1-300 | Max execution time before timeout |
| `retry_policy` | object | Yes | See retry schema | How to handle failures |

### Retry Policy Schema

```yaml
retry_policy:
  max_attempts: 3
  backoff_strategy: exponential  # exponential | linear | fixed
  initial_delay_ms: 1000
  max_delay_ms: 10000
```

### Example Skill Definition

```yaml
---
name: analyze_whatsapp
display_name: "Analyze WhatsApp Task"
description: "Analyzes incoming task content, assigns priority, detects approval requirements, and updates task metadata"
input_folder: "vault/Needs_Action"
output_folder: "vault/Needs_Action"  # Updates in place
dependencies: []
trigger_event: file_created
timeout_seconds: 30
retry_policy:
  max_attempts: 3
  backoff_strategy: exponential
  initial_delay_ms: 1000
  max_delay_ms: 10000
---

# Skill: Analyze WhatsApp Task

## Purpose
Analyzes incoming task files from WhatsApp messages to extract metadata and prepare for planning.

## Inputs
- Task file in Needs_Action/ folder with status="needs_action"

## Outputs
- Updated task file with:
  - priority assigned (High/Medium/Low)
  - approval_required flag set
  - status changed to "analyzed"
  - analyzed_date timestamp

## Logic
1. Read task file and parse YAML frontmatter
2. Extract message content from source.raw_content
3. Detect urgency keywords for priority assignment
4. Detect approval keywords for approval_required flag
5. Update frontmatter with analysis results
6. Write updated file back to Needs_Action/
7. Log execution to Logs/

## Error Handling
- Invalid YAML: Move to validation_failed state
- Missing required fields: Log error and skip
- File lock timeout: Retry with exponential backoff
```

---

## Relationships Summary

1. **Task → Plan**: One-to-one (each task generates one plan)
2. **Plan → Approval Request**: Zero-or-one (only if approval_required=true)
3. **Task/Plan/Approval → Log Entries**: One-to-many (all actions logged)
4. **Skill → Log Entries**: One-to-many (each execution logged)
5. **Task → Task**: Many-to-many (related_tasks references)

---

## File Naming Conventions

- **Tasks**: `{task_id}.md` (e.g., `TASK-20260113-0001.md`)
- **Plans**: `{plan_id}.md` (e.g., `PLAN-20260113-0001.md`)
- **Approvals**: `{approval_id}.md` (e.g., `APPROVAL-20260113-0001.md`)
- **Logs**: `YYYY-MM-DD.log.md` (e.g., `2026-01-13.log.md`)
- **Skills**: `{skill_name}.skill.md` (e.g., `analyze_whatsapp.skill.md`)

---

## Data Integrity Rules

1. **Referential Integrity**: All ID references (task_id, plan_id) must point to existing entities
2. **State Consistency**: Entity status must match its folder location
3. **Timestamp Ordering**: updated_date >= created_date, response_date >= created_date
4. **Immutable IDs**: Once assigned, entity IDs never change
5. **Audit Trail**: Every state transition must have corresponding log entry
6. **File Locking**: All read-modify-write operations must acquire file lock first
