"""Approval entity model with status transitions and WhatsApp message formatting.

This module defines the Approval entity which represents a pending approval
for a plan requiring human decision.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional, Union

from ..utils.yaml_parser import YAMLParser


class ApprovalStatus(Enum):
    """Valid approval statuses."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


@dataclass
class Approval:
    """Approval request entity for plans requiring human decision.

    Attributes:
        id: Unique identifier (format: APPROVAL-YYYYMMDD-NNNN)
        plan_id: Reference to plan requiring approval
        task_id: Reference to original task
        request_message: Formatted WhatsApp message text
        impact_assessment: Description of what will happen if approved
        created_date: When approval request was created (ISO 8601)
        expiry_date: created_date + 24 hours (ISO 8601)
        reminder_sent: Whether 12-hour reminder was sent
        reminder_sent_at: When reminder was sent (ISO 8601, optional)
        status: Current approval status
        response_date: When human responded (ISO 8601, optional)
        response_message: Human's response text (optional)
        responder: Who approved/rejected (phone number, optional)
    """
    id: str
    plan_id: str
    task_id: str
    request_message: str
    impact_assessment: str
    created_date: str
    expiry_date: str
    status: ApprovalStatus
    reminder_sent: bool = False
    reminder_sent_at: Optional[str] = None
    response_date: Optional[str] = None
    response_message: Optional[str] = None
    responder: Optional[str] = None

    # Valid state transitions
    VALID_TRANSITIONS = {
        ApprovalStatus.PENDING: [ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.EXPIRED],
        ApprovalStatus.APPROVED: [],
        ApprovalStatus.REJECTED: [],
        ApprovalStatus.EXPIRED: []
    }

    @classmethod
    def from_file(cls, file_path: Union[str, Path]) -> "Approval":
        """Load approval from markdown file with YAML frontmatter.

        Args:
            file_path: Path to approval file

        Returns:
            Approval instance

        Raises:
            ValueError: If file format is invalid or required fields are missing
        """
        frontmatter, body = YAMLParser.parse_file(file_path)

        # Validate required fields
        required_fields = ["id", "plan_id", "task_id", "request_message",
                          "impact_assessment", "created_date", "expiry_date", "status"]
        for field_name in required_fields:
            if field_name not in frontmatter:
                raise ValueError(f"Missing required field: {field_name}")

        # Parse status
        status_str = frontmatter["status"]
        status = ApprovalStatus(status_str) if isinstance(status_str, str) else status_str

        return cls(
            id=frontmatter["id"],
            plan_id=frontmatter["plan_id"],
            task_id=frontmatter["task_id"],
            request_message=frontmatter["request_message"],
            impact_assessment=frontmatter["impact_assessment"],
            created_date=frontmatter["created_date"],
            expiry_date=frontmatter["expiry_date"],
            reminder_sent=frontmatter.get("reminder_sent", False),
            reminder_sent_at=frontmatter.get("reminder_sent_at"),
            status=status,
            response_date=frontmatter.get("response_date"),
            response_message=frontmatter.get("response_message"),
            responder=frontmatter.get("responder")
        )

    def to_file(self, file_path: Union[str, Path]) -> None:
        """Save approval to markdown file with YAML frontmatter.

        Args:
            file_path: Path to output file
        """
        frontmatter = {
            "id": self.id,
            "plan_id": self.plan_id,
            "task_id": self.task_id,
            "request_message": self.request_message,
            "impact_assessment": self.impact_assessment,
            "created_date": self.created_date,
            "expiry_date": self.expiry_date,
            "reminder_sent": self.reminder_sent,
            "status": self.status.value
        }

        if self.reminder_sent_at:
            frontmatter["reminder_sent_at"] = self.reminder_sent_at
        if self.response_date:
            frontmatter["response_date"] = self.response_date
        if self.response_message:
            frontmatter["response_message"] = self.response_message
        if self.responder:
            frontmatter["responder"] = self.responder

        # Create markdown body
        body = f"# Approval Request: {self.task_id}\n\n{self.request_message}"

        YAMLParser.write_file(file_path, frontmatter, body)

    @staticmethod
    def format_whatsapp_message(
        task_title: str,
        task_id: str,
        priority: str,
        plan_summary: str,
        impact_assessment: str,
        estimated_effort: str,
        expiry_date: str
    ) -> str:
        """Format approval request as WhatsApp message.

        Args:
            task_title: Title of the task
            task_id: Task ID
            priority: Task priority (High/Medium/Low)
            plan_summary: First 200 chars of plan steps
            impact_assessment: What will happen if approved
            estimated_effort: Estimated time to complete
            expiry_date: When approval expires (human-readable)

        Returns:
            Formatted WhatsApp message
        """
        message = f"""🔔 APPROVAL REQUIRED

Task: {task_title}
ID: {task_id}
Priority: {priority}

Plan Summary:
{plan_summary}

Impact: {impact_assessment}

Estimated Time: {estimated_effort}

Reply with:
✅ "Approved {task_id}" to approve
❌ "Rejected {task_id} [reason]" to reject

Expires: {expiry_date}"""
        return message

    @staticmethod
    def calculate_expiry_date(created_date: str, hours: int = 24) -> str:
        """Calculate expiry date from created date.

        Args:
            created_date: ISO 8601 datetime string
            hours: Hours until expiry (default: 24)

        Returns:
            ISO 8601 datetime string for expiry
        """
        created = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
        expiry = created + timedelta(hours=hours)
        return expiry.isoformat().replace('+00:00', 'Z')

    def is_expired(self) -> bool:
        """Check if approval has expired.

        Returns:
            True if current time is past expiry_date, False otherwise
        """
        now = datetime.utcnow()
        expiry = datetime.fromisoformat(self.expiry_date.replace('Z', '+00:00'))
        return now > expiry

    def should_send_reminder(self, reminder_hours: int = 12) -> bool:
        """Check if reminder should be sent.

        Args:
            reminder_hours: Hours after creation to send reminder (default: 12)

        Returns:
            True if reminder should be sent, False otherwise
        """
        if self.reminder_sent or self.status != ApprovalStatus.PENDING:
            return False

        now = datetime.utcnow()
        created = datetime.fromisoformat(self.created_date.replace('Z', '+00:00'))
        reminder_time = created + timedelta(hours=reminder_hours)

        return now >= reminder_time

    def can_transition_to(self, new_status: ApprovalStatus) -> bool:
        """Check if transition to new status is valid.

        Args:
            new_status: Target status

        Returns:
            True if transition is valid, False otherwise
        """
        valid_next_states = self.VALID_TRANSITIONS.get(self.status, [])
        return new_status in valid_next_states

    def transition_to(self, new_status: ApprovalStatus) -> None:
        """Transition approval to new status.

        Args:
            new_status: Target status

        Raises:
            ValueError: If transition is invalid
        """
        if not self.can_transition_to(new_status):
            raise ValueError(
                f"Invalid transition from {self.status.value} to {new_status.value}"
            )

        self.status = new_status

    def approve(self, responder: str, response_message: Optional[str] = None) -> None:
        """Approve the request.

        Args:
            responder: Phone number of approver
            response_message: Optional response text
        """
        self.transition_to(ApprovalStatus.APPROVED)
        self.responder = responder
        self.response_date = datetime.utcnow().isoformat() + "Z"
        self.response_message = response_message or f"Approved {self.task_id}"

    def reject(self, responder: str, reason: str) -> None:
        """Reject the request.

        Args:
            responder: Phone number of rejector
            reason: Rejection reason
        """
        self.transition_to(ApprovalStatus.REJECTED)
        self.responder = responder
        self.response_date = datetime.utcnow().isoformat() + "Z"
        self.response_message = f"Rejected {self.task_id}: {reason}"

    def to_dict(self) -> Dict[str, Any]:
        """Convert approval to dictionary."""
        return {
            "id": self.id,
            "plan_id": self.plan_id,
            "task_id": self.task_id,
            "request_message": self.request_message,
            "impact_assessment": self.impact_assessment,
            "created_date": self.created_date,
            "expiry_date": self.expiry_date,
            "reminder_sent": self.reminder_sent,
            "reminder_sent_at": self.reminder_sent_at,
            "status": self.status.value,
            "response_date": self.response_date,
            "response_message": self.response_message,
            "responder": self.responder
        }

    def __repr__(self) -> str:
        """String representation of approval."""
        return f"<Approval(id='{self.id}', task_id='{self.task_id}', status='{self.status.value}')>"
