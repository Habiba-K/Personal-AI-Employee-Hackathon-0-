# Agent Skill Workflow System

**Automated workflow system for processing WhatsApp messages through a series of skills to manage task lifecycle from incoming message to completion.**

## Overview

This system automates task processing using:
- **File-based state management** in an Obsidian vault
- **Python watchers** monitoring folder changes
- **Skill-based execution** (analyze, plan, approve, finalize)
- **WhatsApp integration** for approval requests via Twilio
- **Complete audit trail** for all state transitions

## Features

- ✅ Automatic task analysis with priority detection
- ✅ Structured plan generation with dependencies
- ✅ Human-in-the-loop approval workflow
- ✅ WhatsApp notifications and reminders
- ✅ Complete audit logging
- ✅ Real-time dashboard updates

## Quick Start

### Prerequisites

- Python 3.13+
- Obsidian v1.10.6+ (optional, for vault visualization)
- Twilio account with WhatsApp Business API

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd Personal-AI-Employee

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Unix/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Twilio credentials
```

### Configuration

Edit `.env` file with your settings:

```bash
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_WHATSAPP_NUMBER=+14155238886
VAULT_PATH=./vault
LOG_LEVEL=INFO
```

### Running the System

```bash
# Start the watcher (monitors vault folders and triggers skills)
python -m src.watchers.folder_watcher

# The watcher will automatically:
# 1. Analyze new tasks in Needs_Action/
# 2. Generate plans in Plans/
# 3. Create approval requests in Pending_Approval/
# 4. Send WhatsApp messages for approvals
# 5. Finalize completed tasks in Done/
```

### Testing the Workflow

Create a sample task file in `vault/Needs_Action/`:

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

This is a sample task to verify that the workflow system is working correctly.
```

Watch the watcher logs to see the task being analyzed automatically.

## Project Structure

```
.
├── src/
│   ├── watchers/          # File system watchers
│   ├── skills/            # Skill implementations
│   ├── models/            # Entity models
│   ├── services/          # Core services
│   └── utils/             # Utilities
├── tests/
│   ├── unit/              # Unit tests
│   ├── integration/       # Integration tests
│   └── fixtures/          # Test fixtures
├── vault/                 # Obsidian vault
│   ├── Needs_Action/      # Incoming tasks
│   ├── Plans/             # Generated plans
│   ├── Pending_Approval/  # Approval requests
│   ├── Approved/          # Approved tasks
│   ├── Rejected/          # Rejected tasks
│   ├── Done/              # Completed tasks
│   ├── Logs/              # Audit logs
│   ├── skills/            # Skill definitions
│   └── Dashboard.md       # Real-time dashboard
└── specs/                 # Feature specifications

```

## Architecture

### Workflow States

```
Needs_Action → Analyzed → Planned → Pending_Approval → Approved → Completed
                                                      ↓
                                                   Rejected → Completed
```

### Skills

1. **analyze_whatsapp**: Analyzes incoming messages, assigns priority, detects approval requirements
2. **create_plan**: Generates structured execution plans with steps and dependencies
3. **create_approval**: Creates approval requests and sends WhatsApp messages
4. **finalize_task**: Finalizes completed tasks and creates audit logs

### Services

- **FileService**: File operations with locking
- **LoggerService**: Structured logging and audit trails
- **WhatsAppService**: Twilio integration for messaging
- **DashboardService**: Real-time dashboard updates

## Documentation

- **Feature Specification**: `specs/001-agent-skill-workflow/spec.md`
- **Implementation Plan**: `specs/001-agent-skill-workflow/plan.md`
- **Data Model**: `specs/001-agent-skill-workflow/data-model.md`
- **API Contracts**: `specs/001-agent-skill-workflow/contracts/`
- **Quickstart Guide**: `specs/001-agent-skill-workflow/quickstart.md`
- **Tasks**: `specs/001-agent-skill-workflow/tasks.md`

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run unit tests only
pytest tests/unit -m unit

# Run integration tests
pytest tests/integration -m integration

# Run with coverage
pytest --cov=src --cov-report=html
```

### Code Style

This project follows PEP 8 style guidelines. Use `black` for formatting and `flake8` for linting.

## Troubleshooting

See `docs/troubleshooting.md` for common issues and solutions.

## Contributing

1. Create a feature branch from `main`
2. Implement changes following the task breakdown in `specs/001-agent-skill-workflow/tasks.md`
3. Write tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

[Add license information]

## Support

For issues and questions, please create an issue on GitHub.
