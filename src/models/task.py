"""Task entity model with state machine validation and priority detection.

This module defines the Task entity which represents a work item progressing
through the workflow from incoming WhatsApp message to completion.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from ..utils.yaml_parser import YAMLParser


class TaskStatus(Enum):
    """Valid task statuses in the workflow state machine."""
    NEEDS_ACTION = "needs_action"
    ANALYZED = "analyzed"
    PLANNED = "planned"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"


class TaskPriority(Enum):
    """Task priority levels."""
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


@dataclass
class TaskSource:
    """Source information for a task (WhatsApp message reference)."""
    type: str  # "whatsapp"
    sender: str  # Phone number
    sender_name: str
    message_id: str
    received_at: str  # ISO 8601 datetime
    raw_content: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaskSource":
        """Create TaskSource from dictionary."""
        return cls(
            type=data.get("type", "whatsapp"),
            sender=data["sender"],
            sender_name=data["sender_name"],
            message_id=data["message_id"],
            received_at=data["received_at"],
            raw_content=data["raw_content"]
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert TaskSource to dictionary."""
        return {
            "type": self.type,
            "sender": self.sender,
            "sender_name": self.sender_name,
            "message_id": self.message_id,
            "received_at": self.received_at,
            "raw_content": self.raw_content
        }


@dataclass
class Task:
    """Task entity representing a work item in the workflow.

    Attributes:
        id: Unique identifier (format: TASK-YYYYMMDD-NNNN)
        title: Brief task description (3-100 chars)
        description: Full task details (10-5000 chars)
        priority: Task priority (High, Medium, Low)
        status: Current workflow state
        approval_required: Whether human approval is needed
        created_date: When task was created (ISO 8601)
        updated_date: Last modification timestamp (ISO 8601)
        analyzed_date: When analysis completed (ISO 8601, optional)
        source: WhatsApp message reference
        tags: User-defined tags for categorization
        related_tasks: References to related task IDs
    """
    id: str
    title: str
    description: str
    priority: TaskPriority
    status: TaskStatus
    approval_required: bool
    created_date: str
    updated_date: str
    source: TaskSource
    analyzed_date: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    related_tasks: List[str] = field(default_factory=list)

    # Keywords for priority detection
    HIGH_PRIORITY_KEYWORDS = ["urgent", "asap", "critical", "emergency", "immediately"]
    MEDIUM_PRIORITY_KEYWORDS = ["soon", "important", "priority"]

    # Keywords for approval detection
    FINANCIAL_KEYWORDS = ["payment", "transfer", "invoice", "budget", "cost"]
    DATA_MODIFICATION_KEYWORDS = ["delete", "remove", "modify", "change", "update database"]
    EXTERNAL_SYSTEM_KEYWORDS = ["api", "integration", "third-party", "external"]

    # Valid state transitions
    VALID_TRANSITIONS = {
        TaskStatus.NEEDS_ACTION: [TaskStatus.ANALYZED],
        TaskStatus.ANALYZED: [TaskStatus.PLANNED],
        TaskStatus.PLANNED: [TaskStatus.PENDING_APPROVAL, TaskStatus.APPROVED],
        TaskStatus.PENDING_APPROVAL: [TaskStatus.APPROVED, TaskStatus.REJECTED],
        TaskStatus.APPROVED: [TaskStatus.COMPLETED],
        TaskStatus.REJECTED: [TaskStatus.COMPLETED]
    }

    @classmethod
    def from_file(cls, file_path: Union[str, Path]) -> "Task":
        """Load task from markdown file with YAML frontmatter.

        Args:
            file_path: Path to task file

        Returns:
            Task instance

        Raises:
            ValueError: If file format is invalid or required fields are missing
        """
        frontmatter, body = YAMLParser.parse_file(file_path)

        # Validate required fields
        required_fields = ["id", "title", "priority", "status", "approval_required",
                          "created_date", "updated_date", "source"]
        for field_name in required_fields:
            if field_name not in frontmatter:
                raise ValueError(f"Missing required field: {field_name}")

        # Parse source
        source = TaskSource.from_dict(frontmatter["source"])

        # Parse priority
        priority_str = frontmatter["priority"]
        priority = TaskPriority[priority_str.upper()] if isinstance(priority_str, str) else priority_str

        # Parse status
        status_str = frontmatter["status"]
        status = TaskStatus(status_str) if isinstance(status_str, str) else status_str

        # Use body as description if description not in frontmatter
        description = frontmatter.get("description", body.strip())

        return cls(
            id=frontmatter["id"],
            title=frontmatter["title"],
            description=description,
            priority=priority,
            status=status,
            approval_required=frontmatter["approval_required"],
            created_date=frontmatter["created_date"],
            updated_date=frontmatter["updated_date"],
            analyzed_date=frontmatter.get("analyzed_date"),
            source=source,
            tags=frontmatter.get("tags", []),
            related_tasks=frontmatter.get("related_tasks", [])
        )

    def to_file(self, file_path: Union[str, Path]) -> None:
        """Save task to markdown file with YAML frontmatter.

        Args:
            file_path: Path to output file
        """
        frontmatter = {
            "id": self.id,
            "title": self.title,
            "priority": self.priority.value,
            "status": self.status.value,
            "approval_required": self.approval_required,
            "created_date": self.created_date,
            "updated_date": self.updated_date,
            "source": self.source.to_dict(),
            "tags": self.tags,
            "related_tasks": self.related_tasks
        }

        if self.analyzed_date:
            frontmatter["analyzed_date"] = self.analyzed_date

        # Create markdown body
        body = f"# {self.title}\n\n## Description\n{self.description}"

        YAMLParser.write_file(file_path, frontmatter, body)

    @staticmethod
    def detect_priority(content: str) -> TaskPriority:
        """Detect task priority from content based on keywords.

        Args:
            content: Task content to analyze

        Returns:
            Detected priority level
        """
        content_lower = content.lower()

        # Check for high priority keywords
        if any(keyword in content_lower for keyword in Task.HIGH_PRIORITY_KEYWORDS):
            return TaskPriority.HIGH

        # Check for medium priority keywords
        if any(keyword in content_lower for keyword in Task.MEDIUM_PRIORITY_KEYWORDS):
            return TaskPriority.MEDIUM

        # Default to low priority
        return TaskPriority.LOW

    @staticmethod
    def detect_approval_required(content: str) -> bool:
        """Detect if approval is required based on content keywords.

        Args:
            content: Task content to analyze

        Returns:
            True if approval is required, False otherwise
        """
        content_lower = content.lower()

        # Check for financial keywords
        if any(keyword in content_lower for keyword in Task.FINANCIAL_KEYWORDS):
            return True

        # Check for data modification keywords
        if any(keyword in content_lower for keyword in Task.DATA_MODIFICATION_KEYWORDS):
            return True

        # Check for external system keywords
        if any(keyword in content_lower for keyword in Task.EXTERNAL_SYSTEM_KEYWORDS):
            return True

        return False

    def can_transition_to(self, new_status: TaskStatus) -> bool:
        """Check if transition to new status is valid.

        Args:
            new_status: Target status

        Returns:
            True if transition is valid, False otherwise
        """
        valid_next_states = self.VALID_TRANSITIONS.get(self.status, [])
        return new_status in valid_next_states

    def transition_to(self, new_status: TaskStatus) -> None:
        """Transition task to new status.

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
        self.updated_date = datetime.utcnow().isoformat() + "Z"

    def to_dict(self) -> Dict[str, Any]:
        """Convert task to dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority.value,
            "status": self.status.value,
            "approval_required": self.approval_required,
            "created_date": self.created_date,
            "updated_date": self.updated_date,
            "analyzed_date": self.analyzed_date,
            "source": self.source.to_dict(),
            "tags": self.tags,
            "related_tasks": self.related_tasks
        }

    def __repr__(self) -> str:
        """String representation of task."""
        return f"<Task(id='{self.id}', status='{self.status.value}', priority='{self.priority.value}')>"
