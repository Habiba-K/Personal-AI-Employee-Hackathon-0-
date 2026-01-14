"""Skill entity model for skill metadata and configuration.

This module defines the Skill entity which represents metadata about an
executable skill capability.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from ..utils.yaml_parser import YAMLParser


class TriggerEvent(Enum):
    """Events that can trigger skill execution."""
    FILE_CREATED = "file_created"
    FILE_MODIFIED = "file_modified"
    MANUAL = "manual"


class BackoffStrategy(Enum):
    """Retry backoff strategies."""
    EXPONENTIAL = "exponential"
    LINEAR = "linear"
    FIXED = "fixed"


@dataclass
class RetryPolicy:
    """Retry policy configuration for skill execution.

    Attributes:
        max_attempts: Maximum number of retry attempts
        backoff_strategy: How to calculate delay between retries
        initial_delay_ms: Initial delay in milliseconds
        max_delay_ms: Maximum delay in milliseconds
    """
    max_attempts: int = 3
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL
    initial_delay_ms: int = 1000
    max_delay_ms: int = 10000

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RetryPolicy":
        """Create RetryPolicy from dictionary."""
        backoff = data.get("backoff_strategy", "exponential")
        if isinstance(backoff, str):
            backoff = BackoffStrategy(backoff)

        return cls(
            max_attempts=data.get("max_attempts", 3),
            backoff_strategy=backoff,
            initial_delay_ms=data.get("initial_delay_ms", 1000),
            max_delay_ms=data.get("max_delay_ms", 10000)
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert RetryPolicy to dictionary."""
        return {
            "max_attempts": self.max_attempts,
            "backoff_strategy": self.backoff_strategy.value,
            "initial_delay_ms": self.initial_delay_ms,
            "max_delay_ms": self.max_delay_ms
        }

    def calculate_delay(self, attempt: int) -> int:
        """Calculate delay for a specific retry attempt.

        Args:
            attempt: Retry attempt number (1-based)

        Returns:
            Delay in milliseconds
        """
        if self.backoff_strategy == BackoffStrategy.FIXED:
            delay = self.initial_delay_ms
        elif self.backoff_strategy == BackoffStrategy.LINEAR:
            delay = self.initial_delay_ms * attempt
        else:  # EXPONENTIAL
            delay = self.initial_delay_ms * (2 ** (attempt - 1))

        return min(delay, self.max_delay_ms)


@dataclass
class Skill:
    """Skill entity representing metadata about an executable skill.

    Attributes:
        name: Unique skill identifier (e.g., "analyze_whatsapp")
        display_name: Human-readable name
        description: What the skill does
        input_folder: Where skill reads files from
        output_folder: Where skill writes files to (optional)
        dependencies: Other skills that must run first
        trigger_event: What triggers skill execution
        timeout_seconds: Max execution time before timeout
        retry_policy: How to handle failures
    """
    name: str
    display_name: str
    description: str
    input_folder: str
    trigger_event: TriggerEvent
    timeout_seconds: int
    retry_policy: RetryPolicy
    output_folder: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)

    @classmethod
    def from_file(cls, file_path: Union[str, Path]) -> "Skill":
        """Load skill metadata from .skill.md file.

        Args:
            file_path: Path to skill definition file

        Returns:
            Skill instance

        Raises:
            ValueError: If file format is invalid or required fields are missing
        """
        frontmatter, body = YAMLParser.parse_file(file_path)

        # Validate required fields
        required_fields = ["name", "display_name", "description", "input_folder",
                          "trigger_event", "timeout_seconds", "retry_policy"]
        for field_name in required_fields:
            if field_name not in frontmatter:
                raise ValueError(f"Missing required field: {field_name}")

        # Parse trigger event
        trigger = frontmatter["trigger_event"]
        if isinstance(trigger, str):
            trigger = TriggerEvent(trigger)

        # Parse retry policy
        retry_policy = RetryPolicy.from_dict(frontmatter["retry_policy"])

        return cls(
            name=frontmatter["name"],
            display_name=frontmatter["display_name"],
            description=frontmatter["description"],
            input_folder=frontmatter["input_folder"],
            output_folder=frontmatter.get("output_folder"),
            dependencies=frontmatter.get("dependencies", []),
            trigger_event=trigger,
            timeout_seconds=frontmatter["timeout_seconds"],
            retry_policy=retry_policy
        )

    def to_file(self, file_path: Union[str, Path]) -> None:
        """Save skill metadata to .skill.md file.

        Args:
            file_path: Path to output file
        """
        frontmatter = {
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "input_folder": self.input_folder,
            "trigger_event": self.trigger_event.value,
            "timeout_seconds": self.timeout_seconds,
            "retry_policy": self.retry_policy.to_dict(),
            "dependencies": self.dependencies
        }

        if self.output_folder:
            frontmatter["output_folder"] = self.output_folder

        # Create markdown body with skill documentation
        body = f"""# Skill: {self.display_name}

## Purpose
{self.description}

## Configuration
- **Input Folder**: `{self.input_folder}`
- **Output Folder**: `{self.output_folder or 'Same as input'}`
- **Trigger Event**: {self.trigger_event.value}
- **Timeout**: {self.timeout_seconds} seconds
- **Dependencies**: {', '.join(self.dependencies) if self.dependencies else 'None'}

## Retry Policy
- **Max Attempts**: {self.retry_policy.max_attempts}
- **Backoff Strategy**: {self.retry_policy.backoff_strategy.value}
- **Initial Delay**: {self.retry_policy.initial_delay_ms}ms
- **Max Delay**: {self.retry_policy.max_delay_ms}ms

## Usage
This skill is automatically triggered when files are {self.trigger_event.value.replace('_', ' ')} in the `{self.input_folder}` folder.
"""

        YAMLParser.write_file(file_path, frontmatter, body)

    def should_trigger_on(self, event_type: str) -> bool:
        """Check if skill should trigger on a specific event type.

        Args:
            event_type: Event type ("created" or "modified")

        Returns:
            True if skill should trigger, False otherwise
        """
        if self.trigger_event == TriggerEvent.MANUAL:
            return False

        if self.trigger_event == TriggerEvent.FILE_CREATED:
            return event_type == "created"

        if self.trigger_event == TriggerEvent.FILE_MODIFIED:
            return event_type in ("created", "modified")

        return False

    def to_dict(self) -> Dict[str, Any]:
        """Convert skill to dictionary."""
        result = {
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "input_folder": self.input_folder,
            "trigger_event": self.trigger_event.value,
            "timeout_seconds": self.timeout_seconds,
            "retry_policy": self.retry_policy.to_dict(),
            "dependencies": self.dependencies
        }

        if self.output_folder:
            result["output_folder"] = self.output_folder

        return result

    def __repr__(self) -> str:
        """String representation of skill."""
        return f"<Skill(name='{self.name}', trigger='{self.trigger_event.value}')>"
