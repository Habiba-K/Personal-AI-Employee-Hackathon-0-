# Quickstart Guide: Agent Skill Workflow System

**Feature**: 001-agent-skill-workflow
**Date**: 2026-01-13
**Purpose**: Get the workflow system running in under 15 minutes

## Overview

This guide walks you through setting up the Agent Skill Workflow System, which automates task processing from WhatsApp messages through a series of skills (analyze, plan, approve, finalize) using file-based state management in an Obsidian vault.

**What you'll build**: A working automation system that monitors WhatsApp messages, analyzes them, generates plans, requests approvals, and tracks everything with complete audit trails.

---

## Prerequisites

Before starting, ensure you have:

- **Python 3.13+** installed ([python.org](https://python.org))
- **Obsidian v1.10.6+** installed ([obsidian.md](https://obsidian.md))
- **Twilio Account** with WhatsApp Business API access ([twilio.com/whatsapp](https://www.twilio.com/whatsapp))
- **Git** for version control
- **Text editor** or IDE (VS Code, PyCharm, etc.)

---

## Step 1: Clone and Setup Repository

```bash
# Clone the repository
git clone <repository-url>
cd Personal-AI-Employee

# Checkout the feature branch
git checkout 001-agent-skill-workflow

# Create Python virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Unix/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## Step 2: Configure Environment Variables

Create a `.env` file in the project root:

```bash
# .env file
# Twilio WhatsApp Configuration
TWILIO_ACCOUNT_SID=your_account_sid_here
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_WHATSAPP_NUMBER=+14155238886  # Your Twilio WhatsApp number

# Vault Configuration
VAULT_PATH=./vault  # Path to Obsidian vault

# Logging Configuration
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR
STRUCTURED_LOGGING=true

# Performance Configuration
FILE_LOCK_TIMEOUT=5  # seconds
WATCHER_DEBOUNCE_MS=300  # milliseconds
SKILL_TIMEOUT=30  # seconds

# Approval Configuration
APPROVAL_EXPIRY_HOURS=24
APPROVAL_REMINDER_HOURS=12
```

**Security Note**: Never commit `.env` to version control. It's already in `.gitignore`.

---

## Step 3: Create Vault Structure

Run the setup script to create the Obsidian vault folder structure:

```bash
# Create vault directories
python scripts/setup_vault.py

# This creates:
# vault/
# ├── Needs_Action/
# ├── Plans/
# ├── Pending_Approval/
# ├── Approved/
# ├── Rejected/
# ├── Done/
# ├── Logs/
# ├── Dashboard.md
# └── skills/
```

**Manual Setup** (if script not available):

```bash
mkdir -p vault/{Needs_Action,Plans,Pending_Approval,Approved,Rejected,Done,Logs,skills}
touch vault/Dashboard.md
```

---

## Step 4: Configure Obsidian

1. **Open Obsidian** and select "Open folder as vault"
2. **Navigate** to the `vault/` directory in your project
3. **Install required plugins**:
   - Go to Settings → Community Plugins
   - Disable Safe Mode
   - Browse and install:
     - **Dataview** (for dashboard queries)
     - **Templater** (optional, for templates)
4. **Enable plugins** in Settings → Community Plugins

---

## Step 5: Configure Twilio WhatsApp Webhook

Set up webhook to receive approval responses:

1. **Log in to Twilio Console** ([console.twilio.com](https://console.twilio.com))
2. **Navigate to** Messaging → Settings → WhatsApp Sandbox Settings
3. **Set webhook URL** to your endpoint:
   ```
   https://your-domain.com/webhook/whatsapp
   ```
   (For local development, use ngrok: `ngrok http 5000`)
4. **Set HTTP Method** to POST
5. **Save configuration**

**Local Development with ngrok**:

```bash
# In a separate terminal
ngrok http 5000

# Copy the HTTPS URL (e.g., https://abc123.ngrok.io)
# Use this as your webhook URL in Twilio
```

---

## Step 6: Run the Watcher

Start the file system watcher that monitors vault folders and triggers skills:

```bash
# Start the watcher
python src/watchers/folder_watcher.py

# You should see:
# [INFO] Watcher started - monitoring vault folders
# [INFO] Watching: vault/Needs_Action
# [INFO] Watching: vault/Plans
# [INFO] Watching: vault/Pending_Approval
# [INFO] Watching: vault/Approved
# [INFO] Watching: vault/Rejected
```

**Run as background service** (optional):

```bash
# On Unix/Linux with systemd
sudo cp scripts/systemd/workflow-watcher.service /etc/systemd/system/
sudo systemctl enable workflow-watcher
sudo systemctl start workflow-watcher

# On Windows with NSSM
nssm install WorkflowWatcher "C:\path\to\venv\Scripts\python.exe" "C:\path\to\src\watchers\folder_watcher.py"
nssm start WorkflowWatcher
```

---

## Step 7: Test with Sample Task

Create a sample task to verify the workflow:

### 7.1 Create Sample Task File

Create `vault/Needs_Action/TASK-20260113-0001.md`:

```markdown
---
id: TASK-20260113-0001
title: "Test task - Process sample invoice"
description: "This is a test task to verify the workflow"
priority: Medium
status: needs_action
approval_required: false
created_date: 2026-01-13T10:00:00Z
updated_date: 2026-01-13T10:00:00Z
source:
  type: whatsapp
  sender: "+1234567890"
  sender_name: "Test User"
  message_id: "test-message-001"
  received_at: "2026-01-13T10:00:00Z"
  raw_content: "Please process the sample invoice for testing"
tags: [test]
related_tasks: []
---

# Test task - Process sample invoice

## Description
Please process the sample invoice for testing

This is a sample task to verify that the workflow system is working correctly.
```

### 7.2 Verify Skill Execution

Watch the watcher logs - you should see:

```
[INFO] File created: vault/Needs_Action/TASK-20260113-0001.md
[INFO] Triggering skill: analyze_whatsapp
[INFO] Skill analyze_whatsapp started for TASK-20260113-0001
[INFO] Priority assigned: Medium
[INFO] Approval required: false
[INFO] Status updated: needs_action → analyzed
[INFO] Skill analyze_whatsapp completed in 1.2s
```

### 7.3 Check Task File Updates

Open the task file - frontmatter should be updated:

```yaml
status: analyzed
analyzed_date: 2026-01-13T10:00:15Z
```

### 7.4 Verify Plan Generation

A plan file should appear in `vault/Plans/PLAN-20260113-0001.md`:

```markdown
---
id: PLAN-20260113-0001
task_id: TASK-20260113-0001
title: "Test task - Process sample invoice"
steps:
  - step_number: 1
    action: "Locate sample invoice document"
    expected_outcome: "Invoice file found"
    dependencies: []
    estimated_time: "5m"
  - step_number: 2
    action: "Verify invoice details"
    expected_outcome: "Details confirmed"
    dependencies: [1]
    estimated_time: "10m"
estimated_effort: "15m"
approval_required: false
created_date: 2026-01-13T10:00:20Z
---
```

### 7.5 Check Logs

Verify audit trail in `vault/Logs/2026-01-13.log.md`:

```yaml
---
entries:
  - id: LOG-20260113-000001
    timestamp: 2026-01-13T10:00:15Z
    action: skill_execution
    actor: system
    entity_type: task
    entity_id: TASK-20260113-0001
    status: success
    duration_ms: 1200
---
```

---

## Step 8: Test Approval Workflow

Create a task requiring approval:

### 8.1 Create High-Priority Task

Create `vault/Needs_Action/TASK-20260113-0002.md`:

```markdown
---
id: TASK-20260113-0002
title: "URGENT: Process payment for vendor"
description: "Process $5,000 payment to Acme Corp immediately"
priority: High
status: needs_action
approval_required: true
created_date: 2026-01-13T11:00:00Z
updated_date: 2026-01-13T11:00:00Z
source:
  type: whatsapp
  sender: "+1234567890"
  sender_name: "Manager"
  message_id: "test-message-002"
  received_at: "2026-01-13T11:00:00Z"
  raw_content: "URGENT: Process $5,000 payment to Acme Corp immediately"
tags: [urgent, payment]
---

# URGENT: Process payment for vendor

Process $5,000 payment to Acme Corp immediately
```

### 8.2 Verify Approval Request

Check `vault/Pending_Approval/APPROVAL-20260113-0001.md` is created.

### 8.3 Check WhatsApp Message

You should receive a WhatsApp message:

```
🔔 APPROVAL REQUIRED

Task: URGENT: Process payment for vendor
ID: TASK-20260113-0002
Priority: High

Plan Summary:
1. Verify invoice details
2. Check vendor payment info
3. Initiate payment

Impact: $5,000 payment will be initiated to Acme Corp

Estimated Time: 30m

Reply with:
✅ "Approved TASK-20260113-0002" to approve
❌ "Rejected TASK-20260113-0002 [reason]" to reject

Expires: Tomorrow at 11:00 AM (24 hours)
```

### 8.4 Respond to Approval

Reply via WhatsApp:

```
Approved TASK-20260113-0002
```

### 8.5 Verify Task Moves to Approved

Check that:
- File moved from `Pending_Approval/` to `Approved/`
- Status updated to `approved`
- Log entry created for approval response

---

## Step 9: Monitor Dashboard

Open `vault/Dashboard.md` in Obsidian to see real-time status:

```markdown
# Workflow Dashboard

## Summary
- **Total Tasks**: 2
- **Needs Action**: 0
- **Analyzed**: 0
- **Planned**: 0
- **Pending Approval**: 0
- **Approved**: 1
- **Rejected**: 0
- **Completed**: 1

## Recent Activity
- 11:05 AM - TASK-20260113-0002 approved by +1234567890
- 11:00 AM - APPROVAL-20260113-0001 created
- 10:00 AM - TASK-20260113-0001 completed

## Dataview Queries

### Tasks by Priority
```dataview
TABLE priority, status, created_date
FROM "Needs_Action" OR "Plans" OR "Pending_Approval" OR "Approved"
SORT priority DESC, created_date ASC
```

### Overdue Approvals (>12h)
```dataview
LIST
FROM "Pending_Approval"
WHERE date(now) - date(created_date) > dur(12 hours)
```
```

---

## Troubleshooting

### Watcher Not Detecting Files

**Problem**: Files created in vault folders are not triggering skills.

**Solutions**:
1. Check watcher is running: `ps aux | grep folder_watcher`
2. Verify vault path in `.env` is correct
3. Check file permissions on vault folders
4. Restart watcher: `pkill -f folder_watcher && python src/watchers/folder_watcher.py`

### WhatsApp Messages Not Sending

**Problem**: Approval requests not arriving via WhatsApp.

**Solutions**:
1. Verify Twilio credentials in `.env`
2. Check Twilio account balance and WhatsApp sandbox status
3. Test Twilio API directly:
   ```python
   from twilio.rest import Client
   client = Client(account_sid, auth_token)
   message = client.messages.create(
       from_='whatsapp:+14155238886',
       body='Test message',
       to='whatsapp:+1234567890'
   )
   print(message.sid)
   ```
4. Check logs for API errors: `tail -f vault/Logs/*.log.md`

### File Lock Timeouts

**Problem**: Skills failing with "Failed to acquire file lock" errors.

**Solutions**:
1. Increase `FILE_LOCK_TIMEOUT` in `.env` (default: 5 seconds)
2. Close Obsidian while testing (it may hold locks)
3. Check for orphaned lock files: `find vault -name "*.lock"`
4. Restart watcher to clear stale locks

### Skills Not Executing

**Problem**: Tasks stuck in one state, skills not running.

**Solutions**:
1. Check watcher logs for errors
2. Verify skill files exist in `src/skills/`
3. Test skill directly:
   ```bash
   python -m src.skills.analyze_whatsapp vault/Needs_Action/TASK-20260113-0001.md
   ```
4. Check Python dependencies: `pip list | grep -E "watchdog|pyyaml|twilio"`

---

## Next Steps

Now that your workflow system is running:

1. **Customize Skills**: Modify skill logic in `src/skills/` to match your needs
2. **Add Validation**: Enhance YAML schema validation in `src/utils/yaml_parser.py`
3. **Extend Dashboard**: Add custom Dataview queries to `vault/Dashboard.md`
4. **Configure Reminders**: Adjust reminder timing in `.env`
5. **Set Up Production**: Deploy watcher as systemd service or Windows service
6. **Add Monitoring**: Integrate with monitoring tools (Prometheus, Grafana)
7. **Create Tests**: Run test suite with `pytest tests/`

---

## Useful Commands

```bash
# Start watcher
python src/watchers/folder_watcher.py

# Run tests
pytest tests/ -v

# Check logs
tail -f vault/Logs/$(date +%Y-%m-%d).log.md

# Validate task file
python scripts/validate_task.py vault/Needs_Action/TASK-20260113-0001.md

# Generate sample tasks
python scripts/generate_sample_tasks.py --count 10

# Clean up completed tasks (move to archive)
python scripts/cleanup_completed.py --days 90
```

---

## Resources

- **Specification**: `specs/001-agent-skill-workflow/spec.md`
- **Data Model**: `specs/001-agent-skill-workflow/data-model.md`
- **API Contracts**: `specs/001-agent-skill-workflow/contracts/`
- **Research Decisions**: `specs/001-agent-skill-workflow/research.md`
- **Twilio WhatsApp Docs**: https://www.twilio.com/docs/whatsapp
- **Obsidian Dataview**: https://blacksmithgu.github.io/obsidian-dataview/

---

## Support

If you encounter issues:

1. Check logs in `vault/Logs/`
2. Review troubleshooting section above
3. Search existing issues on GitHub
4. Create new issue with logs and error details

**Happy automating!** 🚀
