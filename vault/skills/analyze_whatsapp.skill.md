---
name: analyze_whatsapp
display_name: "Analyze WhatsApp Task"
description: "Analyzes incoming task content, assigns priority, detects approval requirements, and updates task metadata"
input_folder: "vault/Needs_Action"
output_folder: "vault/Needs_Action"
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

## Configuration
- **Input Folder**: `vault/Needs_Action`
- **Output Folder**: `vault/Needs_Action`
- **Trigger Event**: file_created
- **Timeout**: 30 seconds
- **Dependencies**: None

## Retry Policy
- **Max Attempts**: 3
- **Backoff Strategy**: exponential
- **Initial Delay**: 1000ms
- **Max Delay**: 10000ms

## Usage
This skill is automatically triggered when files are file created in the `vault/Needs_Action` folder.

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
3. Detect urgency keywords for priority assignment:
   - **High**: urgent, ASAP, critical, emergency, immediately
   - **Medium**: soon, important, priority
   - **Low**: default if no urgency keywords detected
4. Detect approval keywords for approval_required flag:
   - **Financial**: payment, transfer, invoice, budget, cost
   - **Data Modification**: delete, remove, modify, change, update database
   - **External Systems**: API, integration, third-party, external
5. Update frontmatter with analysis results
6. Write updated file back to Needs_Action/
7. Log execution to Logs/

## Error Handling
- Invalid YAML: Return error status with details
- Missing required fields: Return error status with field names
- File lock timeout: Retry with exponential backoff
- Unexpected errors: Log error and return error status

## Performance
- Target execution time: <30 seconds
- Typical execution time: 1-2 seconds
