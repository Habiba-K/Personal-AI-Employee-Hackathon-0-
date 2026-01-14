"""Logger service for structured logging and audit trail management.

This module provides the LoggerService class which handles structured logging
using structlog and manages audit trail creation in daily log files.
"""

import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union

import structlog

from ..models.log_entry import DailyLogFile, LogAction, LogActor, LogEntry, LogStatus


class LoggerService:
    """Service for structured logging and audit trail management.

    This service provides structured logging with automatic audit trail creation.
    All significant actions are logged both to console/file and to the audit trail
    in the vault's Logs/ folder.

    Usage:
        logger = LoggerService(vault_path="./vault", log_level="INFO")

        # Log with audit trail
        logger.log_skill_execution(
            skill_name="analyze_whatsapp",
            entity_id="TASK-20260113-0001",
            status="success",
            duration_ms=1250,
            input_data={"file_path": "..."},
            output_data={"priority": "High"}
        )

        # Log state transition
        logger.log_state_transition(
            entity_type="task",
            entity_id="TASK-20260113-0001",
            from_status="needs_action",
            to_status="analyzed"
        )

    Attributes:
        vault_path: Path to the Obsidian vault root
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        logger: Structlog logger instance
    """

    def __init__(
        self,
        vault_path: Union[str, Path],
        log_level: str = "INFO",
        structured: bool = True
    ):
        """Initialize logger service.

        Args:
            vault_path: Path to the Obsidian vault root
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
            structured: If True, use structured logging format
        """
        self.vault_path = Path(vault_path)
        self.log_level = log_level
        self.structured = structured

        # Configure structlog
        self._configure_structlog()

        # Get logger instance
        self.logger = structlog.get_logger()

    def _configure_structlog(self) -> None:
        """Configure structlog with appropriate processors and formatting."""
        processors = [
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
        ]

        if self.structured:
            # JSON output for structured logging
            processors.append(structlog.processors.JSONRenderer())
        else:
            # Console-friendly output
            processors.append(structlog.dev.ConsoleRenderer())

        structlog.configure(
            processors=processors,
            wrapper_class=structlog.stdlib.BoundLogger,
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
            cache_logger_on_first_use=True,
        )

    def log_skill_execution(
        self,
        skill_name: str,
        entity_id: str,
        status: str,
        duration_ms: int,
        input_data: Optional[Dict[str, Any]] = None,
        output_data: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None
    ) -> None:
        """Log skill execution with audit trail.

        Args:
            skill_name: Name of the skill that executed
            entity_id: ID of the entity processed
            status: Execution status (success, failure, error)
            duration_ms: Execution time in milliseconds
            input_data: Input parameters (optional)
            output_data: Output results (optional)
            error_message: Error details if status is error (optional)
        """
        # Parse status
        log_status = LogStatus(status) if isinstance(status, str) else status

        # Log to console/file
        log_method = self.logger.info if log_status == LogStatus.SUCCESS else self.logger.error
        log_method(
            "skill_execution",
            skill=skill_name,
            entity_id=entity_id,
            status=status,
            duration_ms=duration_ms,
            error=error_message
        )

        # Create audit trail entry
        entry = LogEntry.create(
            action=LogAction.SKILL_EXECUTION,
            actor=LogActor.SYSTEM,
            entity_type="skill",
            entity_id=entity_id,
            status=log_status,
            input_data={"skill": skill_name, **(input_data or {})},
            output_data=output_data,
            error_message=error_message,
            duration_ms=duration_ms
        )

        # Append to daily log file
        DailyLogFile.append_entry(self.vault_path, entry)

    def log_state_transition(
        self,
        entity_type: str,
        entity_id: str,
        from_status: str,
        to_status: str
    ) -> None:
        """Log state transition with audit trail.

        Args:
            entity_type: Type of entity (task, plan, approval)
            entity_id: ID of the entity
            from_status: Previous status
            to_status: New status
        """
        # Log to console/file
        self.logger.info(
            "state_transition",
            entity_type=entity_type,
            entity_id=entity_id,
            from_status=from_status,
            to_status=to_status
        )

        # Create audit trail entry
        entry = LogEntry.create(
            action=LogAction.STATE_TRANSITION,
            actor=LogActor.SYSTEM,
            entity_type=entity_type,
            entity_id=entity_id,
            status=LogStatus.SUCCESS,
            input_data={"from_status": from_status, "to_status": to_status}
        )

        # Append to daily log file
        DailyLogFile.append_entry(self.vault_path, entry)

    def log_approval_response(
        self,
        approval_id: str,
        responder: str,
        decision: str,
        response_text: str
    ) -> None:
        """Log approval response with audit trail.

        Args:
            approval_id: ID of the approval request
            responder: Phone number of responder
            decision: Decision made (approved or rejected)
            response_text: Response message text
        """
        # Log to console/file
        self.logger.info(
            "approval_response",
            approval_id=approval_id,
            responder=responder,
            decision=decision
        )

        # Create audit trail entry
        entry = LogEntry.create(
            action=LogAction.APPROVAL_RESPONSE,
            actor=LogActor.HUMAN,
            actor_id=responder,
            entity_type="approval",
            entity_id=approval_id,
            status=LogStatus.SUCCESS,
            input_data={"response_text": response_text},
            output_data={"decision": decision}
        )

        # Append to daily log file
        DailyLogFile.append_entry(self.vault_path, entry)

    def log_file_operation(
        self,
        operation: str,
        file_path: str,
        status: str = "success",
        error_message: Optional[str] = None
    ) -> None:
        """Log file operation with audit trail.

        Args:
            operation: Type of operation (created, moved, updated)
            file_path: Path to the file
            status: Operation status (success, failure, error)
            error_message: Error details if status is error (optional)
        """
        # Parse status
        log_status = LogStatus(status) if isinstance(status, str) else status

        # Determine action type
        action_map = {
            "created": LogAction.FILE_CREATED,
            "moved": LogAction.FILE_MOVED,
            "updated": LogAction.FILE_UPDATED
        }
        action = action_map.get(operation, LogAction.FILE_UPDATED)

        # Log to console/file
        log_method = self.logger.info if log_status == LogStatus.SUCCESS else self.logger.error
        log_method(
            "file_operation",
            operation=operation,
            file_path=file_path,
            status=status,
            error=error_message
        )

        # Create audit trail entry
        entry = LogEntry.create(
            action=action,
            actor=LogActor.SYSTEM,
            entity_type="file",
            entity_id=file_path,
            status=log_status,
            input_data={"operation": operation, "file_path": file_path},
            error_message=error_message
        )

        # Append to daily log file
        DailyLogFile.append_entry(self.vault_path, entry)

    def log_reminder_sent(
        self,
        approval_id: str,
        recipient: str
    ) -> None:
        """Log reminder sent with audit trail.

        Args:
            approval_id: ID of the approval request
            recipient: Phone number of recipient
        """
        # Log to console/file
        self.logger.info(
            "reminder_sent",
            approval_id=approval_id,
            recipient=recipient
        )

        # Create audit trail entry
        entry = LogEntry.create(
            action=LogAction.REMINDER_SENT,
            actor=LogActor.SYSTEM,
            entity_type="approval",
            entity_id=approval_id,
            status=LogStatus.SUCCESS,
            output_data={"recipient": recipient}
        )

        # Append to daily log file
        DailyLogFile.append_entry(self.vault_path, entry)

    def log_timeout_triggered(
        self,
        approval_id: str,
        reason: str = "24 hour expiry"
    ) -> None:
        """Log timeout triggered with audit trail.

        Args:
            approval_id: ID of the approval request
            reason: Reason for timeout
        """
        # Log to console/file
        self.logger.warning(
            "timeout_triggered",
            approval_id=approval_id,
            reason=reason
        )

        # Create audit trail entry
        entry = LogEntry.create(
            action=LogAction.TIMEOUT_TRIGGERED,
            actor=LogActor.SYSTEM,
            entity_type="approval",
            entity_id=approval_id,
            status=LogStatus.SUCCESS,
            output_data={"reason": reason}
        )

        # Append to daily log file
        DailyLogFile.append_entry(self.vault_path, entry)

    def info(self, message: str, **kwargs) -> None:
        """Log info message.

        Args:
            message: Log message
            **kwargs: Additional context fields
        """
        self.logger.info(message, **kwargs)

    def warning(self, message: str, **kwargs) -> None:
        """Log warning message.

        Args:
            message: Log message
            **kwargs: Additional context fields
        """
        self.logger.warning(message, **kwargs)

    def error(self, message: str, **kwargs) -> None:
        """Log error message.

        Args:
            message: Log message
            **kwargs: Additional context fields
        """
        self.logger.error(message, **kwargs)

    def debug(self, message: str, **kwargs) -> None:
        """Log debug message.

        Args:
            message: Log message
            **kwargs: Additional context fields
        """
        self.logger.debug(message, **kwargs)

    def __repr__(self) -> str:
        """String representation of logger service."""
        return f"<LoggerService(vault_path='{self.vault_path}', log_level='{self.log_level}')>"
