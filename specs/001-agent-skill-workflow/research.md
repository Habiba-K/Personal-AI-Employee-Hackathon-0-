# Research: Agent Skill Workflow System

**Feature**: 001-agent-skill-workflow
**Date**: 2026-01-13
**Purpose**: Resolve technical clarifications from plan.md Technical Context

## Research Questions

This document addresses the five NEEDS CLARIFICATION items identified during planning:

1. WhatsApp Integration approach
2. File Locking Mechanism
3. Watcher Architecture
4. Skill Invocation pattern
5. Dashboard Generation strategy

---

## 1. WhatsApp Integration: Twilio API vs whatsapp-web.js

### Decision: **Twilio API for WhatsApp Business**

### Rationale:
- **Official API**: Twilio provides an official WhatsApp Business API with proper authentication and rate limiting
- **Reliability**: Production-grade service with SLA guarantees and 99.95% uptime
- **Compliance**: Meets WhatsApp's terms of service for business messaging
- **Scalability**: Handles message queuing, delivery receipts, and webhook callbacks automatically
- **Security**: OAuth-based authentication, encrypted message transport, no credential storage in browser
- **Maintenance**: No dependency on reverse-engineered protocols that break with WhatsApp updates

### Alternatives Considered:

**whatsapp-web.js (Rejected)**:
- **Why rejected**: Relies on reverse-engineered WhatsApp Web protocol, violates WhatsApp ToS for automated business use
- **Risk**: Account suspension/ban for automated messaging
- **Maintenance burden**: Frequent breaking changes when WhatsApp updates their web client
- **No SLA**: No reliability guarantees for production use
- **Session management**: Requires QR code scanning and persistent browser session

**Direct WhatsApp Business API (Rejected)**:
- **Why rejected**: Requires Facebook Business Manager setup, more complex onboarding
- **Cost**: Higher barrier to entry for small-scale use
- **Complexity**: More infrastructure requirements (webhook endpoints, SSL certificates)

### Implementation Notes:
- Use Twilio's Python SDK (`twilio` package) for message sending
- Configure webhook endpoint for receiving approval responses
- Store Twilio credentials in `.env` file (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_NUMBER)
- Implement retry logic with exponential backoff for transient API failures
- Rate limit: 80 messages per second per phone number (Twilio limit)

---

## 2. File Locking Mechanism: OS-level vs Application-level

### Decision: **OS-level file locks with Python's `fcntl` (Unix) and `msvcrt` (Windows)**

### Rationale:
- **Cross-process safety**: Prevents race conditions even if multiple watcher processes run
- **Atomic operations**: OS guarantees lock acquisition is atomic
- **Automatic cleanup**: OS releases locks if process crashes (no orphaned locks)
- **Standard library**: No external dependencies, uses Python's built-in modules
- **Performance**: Minimal overhead compared to application-level coordination

### Alternatives Considered:

**Application-level semaphores with threading.Lock (Rejected)**:
- **Why rejected**: Only works within a single Python process
- **Limitation**: Multiple watcher processes would still have race conditions
- **Scope**: Doesn't protect against manual file edits in Obsidian while skills run

**Redis-based distributed locks (Rejected)**:
- **Why rejected**: Adds external dependency (Redis server)
- **Complexity**: Overkill for single-machine file system operations
- **Failure mode**: If Redis is down, entire workflow stops

**File-based semaphores (.lock files) (Rejected)**:
- **Why rejected**: Not atomic - race condition between checking and creating lock file
- **Cleanup**: Orphaned lock files if process crashes
- **Complexity**: Need manual cleanup logic and timeout handling

### Implementation Notes:
- Create `utils/file_lock.py` with cross-platform lock context manager
- Use `fcntl.flock()` on Unix/Linux/macOS
- Use `msvcrt.locking()` on Windows
- Implement timeout with configurable wait period (default 5 seconds)
- Lock entire file during read-modify-write operations
- Release lock automatically via context manager (`with file_lock(path):`)

---

## 3. Watcher Architecture: Single vs Multiple Watchers

### Decision: **Single watcher monitoring all vault folders with event routing**

### Rationale:
- **Resource efficiency**: One process instead of 7+ separate watcher processes
- **Centralized logging**: All file system events logged in one place
- **Easier orchestration**: Single process to start/stop/monitor
- **Shared state**: Can maintain in-memory cache of task states across folders
- **Simpler deployment**: One systemd service or Windows service to manage

### Alternatives Considered:

**Separate watcher per folder (Rejected)**:
- **Why rejected**: Resource overhead - 7+ Python processes running continuously
- **Coordination**: Need inter-process communication to share state
- **Logging**: Fragmented logs across multiple processes
- **Deployment**: More complex service management

**Polling-based approach (Rejected)**:
- **Why rejected**: Higher latency - need to poll every N seconds
- **Resource waste**: Continuous directory scanning even when idle
- **Missed events**: Rapid file changes between polls might be missed

### Implementation Notes:
- Use `watchdog` library's `Observer` pattern with single observer instance
- Register multiple event handlers for different folder paths
- Route events to appropriate skill based on folder:
  - `Needs_Action/` → trigger `analyze_whatsapp` skill
  - `Plans/` → trigger `create_approval` skill (if approval_required=true)
  - `Pending_Approval/` → trigger approval status check
  - `Approved/` → trigger execution (out of scope for this feature)
  - `Rejected/` → trigger `finalize_task` skill
- Implement event debouncing (300ms) to handle rapid file modifications
- Use asyncio for concurrent skill execution without blocking watcher

---

## 4. Skill Invocation: Direct Import vs Subprocess vs Plugin System

### Decision: **Direct Python imports with dynamic module loading**

### Rationale:
- **Performance**: No subprocess overhead, skills run in same process
- **Simplicity**: Standard Python import mechanism, no IPC complexity
- **Debugging**: Easier to debug with single process and shared stack traces
- **State sharing**: Skills can share services (logger, file service, WhatsApp client)
- **Type safety**: Full type checking and IDE support across skill boundaries

### Alternatives Considered:

**Subprocess execution (Rejected)**:
- **Why rejected**: High overhead - spawn new Python interpreter per skill execution
- **Latency**: 100-200ms startup time per skill invocation
- **State**: Cannot share service instances (WhatsApp client, logger)
- **Complexity**: Need IPC mechanism (stdin/stdout, pipes, or sockets)

**Plugin system with entry points (Rejected)**:
- **Why rejected**: Over-engineered for 4 known skills with stable interfaces
- **Complexity**: Need plugin discovery, registration, and lifecycle management
- **Deployment**: More complex packaging and installation
- **Benefit**: Only useful if third-party skills are expected (not in scope)

### Implementation Notes:
- Define `BaseSkill` abstract class with `execute(task_path: Path) -> SkillResult` method
- Each skill inherits from `BaseSkill` and implements `execute()`
- Watcher dynamically imports skill modules: `importlib.import_module(f"src.skills.{skill_name}")`
- Skills receive injected dependencies (logger, file_service, whatsapp_service) via constructor
- Use dependency injection pattern for testability (mock services in tests)
- Skills return structured `SkillResult` with status, output_path, and error details

---

## 5. Dashboard Generation: Dataview vs Python Script vs Both

### Decision: **Hybrid approach - Python script generates markdown, Dataview queries for real-time display**

### Rationale:
- **Separation of concerns**: Python writes static summary, Dataview provides live queries
- **Performance**: Python aggregates data once per update, Dataview queries are cached by Obsidian
- **Flexibility**: Users can customize Dataview queries without modifying Python code
- **Obsidian integration**: Leverages Obsidian's native query capabilities for rich display
- **Fallback**: Dashboard.md is readable even without Dataview plugin

### Alternatives Considered:

**Dataview queries only (Rejected)**:
- **Why rejected**: Cannot update dashboard from Python skills (Dataview is read-only)
- **Limitation**: No way to trigger dashboard refresh from watcher
- **Performance**: Complex aggregations might be slow with 50+ tasks

**Python script only (Rejected)**:
- **Why rejected**: Loses Obsidian's live query capabilities
- **User experience**: Dashboard becomes stale between Python updates
- **Flexibility**: Users cannot customize views without modifying Python code

### Implementation Notes:
- Python `dashboard_service.py` writes summary section to `Dashboard.md`:
  - Total tasks by status (counts)
  - Recent activity (last 10 state transitions)
  - Pending approvals with age
  - Performance metrics (avg time per stage)
- Dataview queries embedded in `Dashboard.md` for live views:
  - `TABLE` query for tasks by priority
  - `LIST` query for overdue approvals (>12h)
  - `TASK` query for incomplete action items
- Python updates dashboard on every skill execution completion
- Use file locking when writing to prevent corruption during Obsidian reads

---

## Technology Stack Summary

Based on research decisions above:

| Component | Technology | Version |
|-----------|-----------|---------|
| Language | Python | 3.13+ |
| File Monitoring | watchdog | 4.0+ |
| WhatsApp API | Twilio Python SDK | 9.0+ |
| YAML Parsing | PyYAML | 6.0+ |
| Logging | structlog | 24.1+ |
| Testing | pytest | 8.0+ |
| File Locking | fcntl (Unix) / msvcrt (Windows) | stdlib |
| Async | asyncio | stdlib |
| Config | python-dotenv | 1.0+ |

---

## Architectural Decisions Summary

1. **WhatsApp**: Twilio API for reliability and compliance
2. **File Locking**: OS-level locks for cross-process safety
3. **Watcher**: Single watcher with event routing for efficiency
4. **Skills**: Direct imports with dependency injection for performance
5. **Dashboard**: Hybrid Python + Dataview for flexibility

All NEEDS CLARIFICATION items from Technical Context are now resolved.
