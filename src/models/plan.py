"""Plan entity model with step dependency validation.

This module defines the Plan entity which represents a structured execution
plan for a task with steps, dependencies, and resource requirements.
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from ..utils.yaml_parser import YAMLParser


@dataclass
class PlanStep:
    """A single step in an execution plan.

    Attributes:
        step_number: Sequential step number (1-based)
        action: Description of what to do
        expected_outcome: What should result from this step
        dependencies: List of step numbers that must complete first
        estimated_time: Estimated time to complete (e.g., "10m", "2h")
    """
    step_number: int
    action: str
    expected_outcome: str
    dependencies: List[int] = field(default_factory=list)
    estimated_time: str = "0m"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PlanStep":
        """Create PlanStep from dictionary."""
        return cls(
            step_number=data["step_number"],
            action=data["action"],
            expected_outcome=data["expected_outcome"],
            dependencies=data.get("dependencies", []),
            estimated_time=data.get("estimated_time", "0m")
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert PlanStep to dictionary."""
        return {
            "step_number": self.step_number,
            "action": self.action,
            "expected_outcome": self.expected_outcome,
            "dependencies": self.dependencies,
            "estimated_time": self.estimated_time
        }

    def validate_dependencies(self, max_step: int) -> bool:
        """Validate that all dependencies reference valid step numbers.

        Args:
            max_step: Maximum valid step number

        Returns:
            True if all dependencies are valid, False otherwise
        """
        for dep in self.dependencies:
            if dep >= self.step_number:
                return False  # Can't depend on self or future steps
            if dep < 1 or dep > max_step:
                return False  # Invalid step number
        return True


@dataclass
class Plan:
    """Plan entity representing a structured execution plan for a task.

    Attributes:
        id: Unique identifier (format: PLAN-YYYYMMDD-NNNN)
        task_id: Reference to source task
        title: Plan title (usually matches task title)
        steps: Ordered list of execution steps
        dependencies: References to prerequisite tasks or plans
        estimated_effort: Estimated time to complete (e.g., "2h 30m")
        resource_requirements: Required resources (tools, access, data)
        approval_required: Whether human approval is needed
        created_date: When plan was generated (ISO 8601)
        updated_date: Last modification timestamp (ISO 8601)
    """
    id: str
    task_id: str
    title: str
    steps: List[PlanStep]
    estimated_effort: str
    approval_required: bool
    created_date: str
    updated_date: str
    dependencies: List[str] = field(default_factory=list)
    resource_requirements: List[str] = field(default_factory=list)

    @classmethod
    def from_file(cls, file_path: Union[str, Path]) -> "Plan":
        """Load plan from markdown file with YAML frontmatter.

        Args:
            file_path: Path to plan file

        Returns:
            Plan instance

        Raises:
            ValueError: If file format is invalid or required fields are missing
        """
        frontmatter, body = YAMLParser.parse_file(file_path)

        # Validate required fields
        required_fields = ["id", "task_id", "title", "steps", "estimated_effort",
                          "approval_required", "created_date", "updated_date"]
        for field_name in required_fields:
            if field_name not in frontmatter:
                raise ValueError(f"Missing required field: {field_name}")

        # Parse steps
        steps = [PlanStep.from_dict(step_data) for step_data in frontmatter["steps"]]

        return cls(
            id=frontmatter["id"],
            task_id=frontmatter["task_id"],
            title=frontmatter["title"],
            steps=steps,
            dependencies=frontmatter.get("dependencies", []),
            estimated_effort=frontmatter["estimated_effort"],
            resource_requirements=frontmatter.get("resource_requirements", []),
            approval_required=frontmatter["approval_required"],
            created_date=frontmatter["created_date"],
            updated_date=frontmatter["updated_date"]
        )

    def to_file(self, file_path: Union[str, Path]) -> None:
        """Save plan to markdown file with YAML frontmatter.

        Args:
            file_path: Path to output file
        """
        frontmatter = {
            "id": self.id,
            "task_id": self.task_id,
            "title": self.title,
            "steps": [step.to_dict() for step in self.steps],
            "dependencies": self.dependencies,
            "estimated_effort": self.estimated_effort,
            "resource_requirements": self.resource_requirements,
            "approval_required": self.approval_required,
            "created_date": self.created_date,
            "updated_date": self.updated_date
        }

        # Create markdown body with formatted steps
        body_lines = [f"# Plan: {self.title}", "", "## Execution Steps", ""]
        for step in self.steps:
            body_lines.append(f"### Step {step.step_number}: {step.action}")
            body_lines.append(f"**Expected Outcome**: {step.expected_outcome}")
            body_lines.append(f"**Estimated Time**: {step.estimated_time}")
            if step.dependencies:
                deps_str = ", ".join(str(d) for d in step.dependencies)
                body_lines.append(f"**Dependencies**: Steps {deps_str}")
            body_lines.append("")

        if self.resource_requirements:
            body_lines.append("## Resource Requirements")
            for resource in self.resource_requirements:
                body_lines.append(f"- {resource}")
            body_lines.append("")

        body = "\n".join(body_lines)
        YAMLParser.write_file(file_path, frontmatter, body)

    def validate_steps(self) -> bool:
        """Validate that all step dependencies are valid.

        Returns:
            True if all steps are valid, False otherwise
        """
        if not self.steps:
            return False

        max_step = len(self.steps)
        for step in self.steps:
            if not step.validate_dependencies(max_step):
                return False

        return True

    def calculate_total_effort(self) -> int:
        """Calculate total estimated effort in minutes.

        Returns:
            Total minutes from all steps
        """
        total_minutes = 0
        for step in self.steps:
            minutes = self._parse_time_string(step.estimated_time)
            total_minutes += minutes
        return total_minutes

    @staticmethod
    def _parse_time_string(time_str: str) -> int:
        """Parse time string like '2h 30m' into minutes.

        Args:
            time_str: Time string (e.g., "2h 30m", "45m", "1h")

        Returns:
            Total minutes
        """
        total_minutes = 0
        time_str = time_str.lower().strip()

        # Parse hours
        if 'h' in time_str:
            parts = time_str.split('h')
            try:
                hours = int(parts[0].strip())
                total_minutes += hours * 60
                time_str = parts[1].strip() if len(parts) > 1 else ""
            except ValueError:
                pass

        # Parse minutes
        if 'm' in time_str:
            parts = time_str.split('m')
            try:
                minutes = int(parts[0].strip())
                total_minutes += minutes
            except ValueError:
                pass

        return total_minutes

    def to_dict(self) -> Dict[str, Any]:
        """Convert plan to dictionary."""
        return {
            "id": self.id,
            "task_id": self.task_id,
            "title": self.title,
            "steps": [step.to_dict() for step in self.steps],
            "dependencies": self.dependencies,
            "estimated_effort": self.estimated_effort,
            "resource_requirements": self.resource_requirements,
            "approval_required": self.approval_required,
            "created_date": self.created_date,
            "updated_date": self.updated_date
        }

    def __repr__(self) -> str:
        """String representation of plan."""
        return f"<Plan(id='{self.id}', task_id='{self.task_id}', steps={len(self.steps)})>"
