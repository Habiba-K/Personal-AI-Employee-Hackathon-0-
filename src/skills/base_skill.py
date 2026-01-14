"""Base skill class for all workflow skills.

This module provides the abstract base class that all skills must inherit from,
along with result types and status enums for skill execution.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional, Union


class SkillStatus(Enum):
    """Status of skill execution."""
    SUCCESS = "success"
    FAILURE = "failure"
    ERROR = "error"
    SKIPPED = "skipped"


@dataclass
class SkillResult:
    """Result of skill execution.

    Attributes:
        status: Execution status (success, failure, error, skipped)
        message: Human-readable message describing the result
        data: Optional dictionary of output data
        error: Optional error message if status is ERROR
        duration_ms: Execution time in milliseconds
        timestamp: When the skill completed execution
    """
    status: SkillStatus
    message: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    duration_ms: Optional[int] = None
    timestamp: Optional[datetime] = None

    def __post_init__(self):
        """Set timestamp if not provided."""
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

    def is_success(self) -> bool:
        """Check if execution was successful."""
        return self.status == SkillStatus.SUCCESS

    def is_failure(self) -> bool:
        """Check if execution failed."""
        return self.status in (SkillStatus.FAILURE, SkillStatus.ERROR)


class BaseSkill(ABC):
    """Abstract base class for all workflow skills.

    All skills must inherit from this class and implement the execute() method.
    Skills receive dependencies through constructor injection and return
    SkillResult objects from execution.

    Usage:
        class MySkill(BaseSkill):
            def __init__(self, file_service, logger_service):
                super().__init__("my_skill")
                self.file_service = file_service
                self.logger = logger_service

            def execute(self, file_path: Path, **kwargs) -> SkillResult:
                # Skill implementation
                return SkillResult(
                    status=SkillStatus.SUCCESS,
                    message="Skill executed successfully"
                )

    Attributes:
        name: Unique identifier for the skill
        display_name: Human-readable name
        description: What the skill does
    """

    def __init__(
        self,
        name: str,
        display_name: Optional[str] = None,
        description: Optional[str] = None
    ):
        """Initialize base skill.

        Args:
            name: Unique skill identifier (e.g., "analyze_whatsapp")
            display_name: Human-readable name (defaults to name)
            description: Brief description of what the skill does
        """
        self.name = name
        self.display_name = display_name or name
        self.description = description or ""

    @abstractmethod
    def execute(self, file_path: Union[str, Path], **kwargs) -> SkillResult:
        """Execute the skill on a file.

        This is the main entry point for skill execution. Subclasses must
        implement this method with their specific logic.

        Args:
            file_path: Path to the file to process
            **kwargs: Additional keyword arguments specific to the skill

        Returns:
            SkillResult object with execution status and data

        Raises:
            Exception: Skills should catch exceptions and return SkillResult
                      with ERROR status rather than raising exceptions.
        """
        pass

    def validate_input(self, file_path: Union[str, Path]) -> bool:
        """Validate input file before execution.

        Default implementation checks if file exists. Subclasses can override
        to add additional validation.

        Args:
            file_path: Path to the file to validate

        Returns:
            True if input is valid, False otherwise
        """
        path = Path(file_path)
        return path.exists() and path.is_file()

    def should_execute(self, file_path: Union[str, Path], **kwargs) -> bool:
        """Determine if skill should execute on this file.

        Default implementation returns True. Subclasses can override to add
        conditional execution logic (e.g., only execute if certain conditions
        are met).

        Args:
            file_path: Path to the file
            **kwargs: Additional context for decision

        Returns:
            True if skill should execute, False to skip
        """
        return True

    def get_metadata(self) -> Dict[str, Any]:
        """Get skill metadata.

        Returns:
            Dictionary with skill name, display_name, and description
        """
        return {
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description
        }

    def __repr__(self) -> str:
        """String representation of skill."""
        return f"<{self.__class__.__name__}(name='{self.name}')>"
