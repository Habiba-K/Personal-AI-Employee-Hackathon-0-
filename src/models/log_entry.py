"""Log entry entity model for audit trail tracking.

This module defines the LogEntry entity which represents an audit trail record
for all system actions and state transitions.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from ..utils.yaml_parser import YAMLParser


class LogAction(Enum):
    """Types of actions that can be logged."""
    SKILL_EXECUTION = "skill_execution"
    STATE_TRANSITION = "state_transition"
    APPROVAL_RESPONSE = "approval_response"
    FILE_CREATED = "file_created"
    FILE_MOVED = "file_moved"
    FILE_UPDATED = "file_updated"
    REMINDER_SENT = "reminder_sent"
    TIMEOUT_TRIGGERED = "timeout_triggered"


class LogActor(Enum):
    """Who performed the action."""
    SYSTEM = "system"
    HUMAN = "human"


class LogStatus(Enum):
    """Outcome of the action."""
    SUCCESS = "success"
    FAILURE = "failure"
    ERROR = "error"


@dataclass
class LogEntry:
    """Log entry entity for audit trail.

    Attributes:
        id: Unique identifier (format: LOG-YYYYMMDD-NNNNNN)
        timestamp: When action occurred (ISO 8601)
        action: Type of action performed
        actor: Who performed the action (system or human)
        actor_id: Identifier for human actors (phone number, optional)
        entity_type: Type of entity affected (task, plan, approval, skill)
        entity_id: Reference to affected entity
        input_data: Input parameters for action (optional)
        output_data: Output results from action (optional)
        status: Action outcome (success, failure, error)
        error_message: Error details if status=error (optional)
        duration_ms: Execution time in milliseconds (optional)
    """
    id: str
    timestamp: str
    action: LogAction
    actor: LogActor
    entity_type: str
    entity_id: str
    status: LogStatus
    actor_id: Optional[str] = None
    input_data: Optional[Dict[str, Any]] = None
    output_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    duration_ms: Optional[int] = None

    @classmethod
    def create(
        cls,
        action: LogAction,
        actor: LogActor,
        entity_type: str,
        entity_id: str,
        status: LogStatus,
        actor_id: Optional[str] = None,
        input_data: Optional[Dict[str, Any]] = None,
        output_data: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None,
        duration_ms: Optional[int] = None
    ) -> "LogEntry":
        """Create a new log entry with auto-generated ID and timestamp.

        Args:
            action: Type of action performed
            actor: Who performed the action
            entity_type: Type of entity affected
            entity_id: Reference to affected entity
            status: Action outcome
            actor_id: Identifier for human actors (optional)
            input_data: Input parameters (optional)
            output_data: Output results (optional)
            error_message: Error details (optional)
            duration_ms: Execution time (optional)

        Returns:
            New LogEntry instance
        """
        now = datetime.utcnow()
        timestamp = now.isoformat() + "Z"

        # Generate ID: LOG-YYYYMMDD-NNNNNN
        date_str = now.strftime("%Y%m%d")
        # In production, NNNNNN would be a sequence number
        # For now, use timestamp microseconds as a simple unique identifier
        sequence = str(now.microsecond).zfill(6)
        log_id = f"LOG-{date_str}-{sequence}"

        return cls(
            id=log_id,
            timestamp=timestamp,
            action=action,
            actor=actor,
            entity_type=entity_type,
            entity_id=entity_id,
            status=status,
            actor_id=actor_id,
            input_data=input_data,
            output_data=output_data,
            error_message=error_message,
            duration_ms=duration_ms
        )

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LogEntry":
        """Create LogEntry from dictionary.

        Args:
            data: Dictionary with log entry data

        Returns:
            LogEntry instance
        """
        # Parse enums
        action = LogAction(data["action"]) if isinstance(data["action"], str) else data["action"]
        actor = LogActor(data["actor"]) if isinstance(data["actor"], str) else data["actor"]
        status = LogStatus(data["status"]) if isinstance(data["status"], str) else data["status"]

        return cls(
            id=data["id"],
            timestamp=data["timestamp"],
            action=action,
            actor=actor,
            entity_type=data["entity_type"],
            entity_id=data["entity_id"],
            status=status,
            actor_id=data.get("actor_id"),
            input_data=data.get("input_data"),
            output_data=data.get("output_data"),
            error_message=data.get("error_message"),
            duration_ms=data.get("duration_ms")
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert log entry to dictionary."""
        result = {
            "id": self.id,
            "timestamp": self.timestamp,
            "action": self.action.value,
            "actor": self.actor.value,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "status": self.status.value
        }

        if self.actor_id:
            result["actor_id"] = self.actor_id
        if self.input_data:
            result["input_data"] = self.input_data
        if self.output_data:
            result["output_data"] = self.output_data
        if self.error_message:
            result["error_message"] = self.error_message
        if self.duration_ms is not None:
            result["duration_ms"] = self.duration_ms

        return result

    def validate(self) -> bool:
        """Validate log entry data.

        Returns:
            True if valid, False otherwise
        """
        # Error message required if status is ERROR
        if self.status == LogStatus.ERROR and not self.error_message:
            return False

        # Actor ID required if actor is HUMAN
        if self.actor == LogActor.HUMAN and not self.actor_id:
            return False

        # Duration required for skill execution
        if self.action == LogAction.SKILL_EXECUTION and self.duration_ms is None:
            return False

        return True

    def __repr__(self) -> str:
        """String representation of log entry."""
        return f"<LogEntry(id='{self.id}', action='{self.action.value}', status='{self.status.value}')>"


class DailyLogFile:
    """Manager for daily log files that aggregate multiple log entries.

    Log entries for a single day are stored in one file: YYYY-MM-DD.log.md
    """

    @staticmethod
    def get_log_file_path(vault_path: Path, date: Optional[datetime] = None) -> Path:
        """Get path to log file for a specific date.

        Args:
            vault_path: Path to vault root
            date: Date for log file (defaults to today)

        Returns:
            Path to log file
        """
        if date is None:
            date = datetime.utcnow()

        date_str = date.strftime("%Y-%m-%d")
        return vault_path / "Logs" / f"{date_str}.log.md"

    @staticmethod
    def load_entries(file_path: Union[str, Path]) -> List[LogEntry]:
        """Load all log entries from a daily log file.

        Args:
            file_path: Path to log file

        Returns:
            List of LogEntry instances
        """
        file_path = Path(file_path)
        if not file_path.exists():
            return []

        frontmatter, body = YAMLParser.parse_file(file_path)

        entries_data = frontmatter.get("entries", [])
        return [LogEntry.from_dict(entry_data) for entry_data in entries_data]

    @staticmethod
    def save_entries(file_path: Union[str, Path], entries: List[LogEntry]) -> None:
        """Save log entries to a daily log file.

        Args:
            file_path: Path to log file
            entries: List of LogEntry instances
        """
        frontmatter = {
            "entries": [entry.to_dict() for entry in entries]
        }

        # Create markdown body with human-readable log
        body_lines = [f"# Log: {Path(file_path).stem}", ""]

        for entry in entries:
            body_lines.append(f"## {entry.timestamp} - {entry.action.value}")
            body_lines.append(f"- **ID**: {entry.id}")
            body_lines.append(f"- **Actor**: {entry.actor.value}")
            if entry.actor_id:
                body_lines.append(f"- **Actor ID**: {entry.actor_id}")
            body_lines.append(f"- **Entity**: {entry.entity_type} ({entry.entity_id})")
            body_lines.append(f"- **Status**: {entry.status.value}")
            if entry.duration_ms is not None:
                body_lines.append(f"- **Duration**: {entry.duration_ms}ms")
            if entry.error_message:
                body_lines.append(f"- **Error**: {entry.error_message}")
            body_lines.append("")

        body = "\n".join(body_lines)
        YAMLParser.write_file(file_path, frontmatter, body)

    @staticmethod
    def append_entry(vault_path: Path, entry: LogEntry) -> None:
        """Append a log entry to today's log file.

        Args:
            vault_path: Path to vault root
            entry: LogEntry to append
        """
        log_file = DailyLogFile.get_log_file_path(vault_path)

        # Load existing entries
        entries = DailyLogFile.load_entries(log_file)

        # Append new entry
        entries.append(entry)

        # Save back
        DailyLogFile.save_entries(log_file, entries)
