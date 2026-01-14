"""Create plan skill for generating structured execution plans.

This skill generates structured execution plans with steps, dependencies, and
resource requirements for analyzed tasks.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from .base_skill import BaseSkill, SkillResult, SkillStatus
from ..models.task import Task, TaskStatus
from ..models.plan import Plan, PlanStep
from ..services.file_service import FileService
from ..services.logger_service import LoggerService


class CreatePlanSkill(BaseSkill):
    """Skill for generating execution plans for tasks.

    This skill:
    1. Reads analyzed task from Needs_Action folder
    2. Analyzes task description to generate execution steps
    3. Determines step dependencies
    4. Estimates effort for each step
    5. Creates plan file in Plans/ folder
    6. Updates task status to "planned"
    7. Logs execution to audit trail

    Usage:
        skill = CreatePlanSkill(file_service, logger_service, vault_path)
        result = skill.execute("vault/Needs_Action/TASK-20260113-0001.md")

    Attributes:
        file_service: FileService instance for file operations
        logger: LoggerService instance for logging
        vault_path: Path to vault root
    """

    def __init__(
        self,
        file_service: FileService,
        logger_service: LoggerService,
        vault_path: Union[str, Path]
    ):
        """Initialize create plan skill.

        Args:
            file_service: FileService instance
            logger_service: LoggerService instance
            vault_path: Path to vault root
        """
        super().__init__(
            name="create_plan",
            display_name="Create Execution Plan",
            description="Generates structured execution plans with steps, dependencies, and resource requirements"
        )
        self.file_service = file_service
        self.logger = logger_service
        self.vault_path = Path(vault_path)

    def execute(self, file_path: Union[str, Path], **kwargs) -> SkillResult:
        """Execute skill on a task file.

        Args:
            file_path: Path to task file in Needs_Action folder
            **kwargs: Additional arguments (unused)

        Returns:
            SkillResult with execution status and data
        """
        start_time = datetime.utcnow()

        try:
            # Validate input
            if not self.validate_input(file_path):
                return SkillResult(
                    status=SkillStatus.FAILURE,
                    message=f"Invalid input file: {file_path}",
                    error="File does not exist or is not readable"
                )

            # Load task
            try:
                task = Task.from_file(file_path)
            except Exception as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Failed to parse task file: {file_path}",
                    error=str(e)
                )

            # Check if task should be planned
            if not self.should_execute(file_path, task=task):
                return SkillResult(
                    status=SkillStatus.SKIPPED,
                    message=f"Task {task.id} does not need planning (status: {task.status.value})"
                )

            # Generate plan
            plan = self._generate_plan(task)

            # Validate plan
            if not plan.validate_steps():
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Generated plan has invalid step dependencies",
                    error="Step dependency validation failed"
                )

            # Save plan to Plans/ folder
            plan_filename = f"{plan.id}.md"
            plan_path = self.vault_path / "Plans" / plan_filename
            try:
                plan.to_file(plan_path)
            except Exception as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Failed to save plan {plan.id}",
                    error=str(e)
                )

            # Update task status to planned
            try:
                task.transition_to(TaskStatus.PLANNED)
                task.to_file(file_path)
            except Exception as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Failed to update task {task.id} status",
                    error=str(e)
                )

            # Calculate execution time
            end_time = datetime.utcnow()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)

            # Log execution
            self.logger.log_skill_execution(
                skill_name=self.name,
                entity_id=task.id,
                status="success",
                duration_ms=duration_ms,
                input_data={"file_path": str(file_path)},
                output_data={
                    "plan_id": plan.id,
                    "num_steps": len(plan.steps),
                    "estimated_effort": plan.estimated_effort,
                    "approval_required": plan.approval_required
                }
            )

            # Log state transition
            self.logger.log_state_transition(
                entity_type="task",
                entity_id=task.id,
                from_status="analyzed",
                to_status="planned"
            )

            # Log file creation
            self.logger.log_file_operation(
                operation="created",
                file_path=str(plan_path),
                status="success"
            )

            return SkillResult(
                status=SkillStatus.SUCCESS,
                message=f"Successfully created plan {plan.id} for task {task.id}",
                data={
                    "task_id": task.id,
                    "plan_id": plan.id,
                    "num_steps": len(plan.steps),
                    "estimated_effort": plan.estimated_effort,
                    "approval_required": plan.approval_required
                },
                duration_ms=duration_ms
            )

        except Exception as e:
            # Unexpected error
            end_time = datetime.utcnow()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)

            self.logger.error(
                f"Unexpected error in {self.name}",
                file_path=str(file_path),
                error=str(e)
            )

            return SkillResult(
                status=SkillStatus.ERROR,
                message=f"Unexpected error creating plan",
                error=str(e),
                duration_ms=duration_ms
            )

    def should_execute(self, file_path: Union[str, Path], **kwargs) -> bool:
        """Determine if skill should execute on this task.

        Args:
            file_path: Path to task file
            **kwargs: Additional context (task object if available)

        Returns:
            True if task needs planning, False otherwise
        """
        task = kwargs.get("task")
        if task is None:
            return True  # Can't determine, assume it needs planning

        # Only plan tasks in analyzed status
        return task.status == TaskStatus.ANALYZED

    def _generate_plan(self, task: Task) -> Plan:
        """Generate execution plan for a task.

        Args:
            task: Task instance to plan

        Returns:
            Plan instance with generated steps
        """
        # Generate plan ID
        now = datetime.utcnow()
        date_str = now.strftime("%Y%m%d")
        sequence = str(now.microsecond)[:4].zfill(4)
        plan_id = f"PLAN-{date_str}-{sequence}"

        # Generate steps based on task content
        steps = self._generate_steps(task)

        # Calculate total estimated effort
        total_minutes = sum(self._parse_time_to_minutes(step.estimated_time) for step in steps)
        estimated_effort = self._format_minutes_to_time(total_minutes)

        # Detect resource requirements
        resource_requirements = self._detect_resource_requirements(task)

        # Determine if approval is required (inherit from task or add based on plan complexity)
        approval_required = task.approval_required or len(steps) > 5

        # Create plan
        plan = Plan(
            id=plan_id,
            task_id=task.id,
            title=task.title,
            steps=steps,
            dependencies=[],
            estimated_effort=estimated_effort,
            resource_requirements=resource_requirements,
            approval_required=approval_required,
            created_date=now.isoformat() + "Z",
            updated_date=now.isoformat() + "Z"
        )

        return plan

    def _generate_steps(self, task: Task) -> List[PlanStep]:
        """Generate execution steps for a task.

        This is a simplified implementation. In production, this could use
        AI/LLM to generate more sophisticated plans.

        Args:
            task: Task instance

        Returns:
            List of PlanStep instances
        """
        steps = []

        # Step 1: Review and understand requirements
        steps.append(PlanStep(
            step_number=1,
            action="Review task requirements and gather necessary information",
            expected_outcome="Clear understanding of what needs to be done",
            dependencies=[],
            estimated_time="10m"
        ))

        # Step 2: Prepare resources
        steps.append(PlanStep(
            step_number=2,
            action="Prepare required resources and access",
            expected_outcome="All necessary resources are available",
            dependencies=[1],
            estimated_time="5m"
        ))

        # Step 3: Execute main task
        steps.append(PlanStep(
            step_number=3,
            action=f"Execute: {task.title}",
            expected_outcome="Task completed successfully",
            dependencies=[1, 2],
            estimated_time="15m"
        ))

        # Step 4: Verify results
        steps.append(PlanStep(
            step_number=4,
            action="Verify results and check for errors",
            expected_outcome="Results verified and validated",
            dependencies=[3],
            estimated_time="5m"
        ))

        # Add approval-specific step if needed
        if task.approval_required:
            steps.append(PlanStep(
                step_number=5,
                action="Document changes and prepare approval request",
                expected_outcome="Approval request ready with impact assessment",
                dependencies=[4],
                estimated_time="5m"
            ))

        return steps

    def _detect_resource_requirements(self, task: Task) -> List[str]:
        """Detect required resources based on task content.

        Args:
            task: Task instance

        Returns:
            List of resource requirement strings
        """
        resources = []
        content_lower = task.description.lower()

        # Check for common resource keywords
        if any(kw in content_lower for kw in ["database", "db", "sql"]):
            resources.append("Database access")

        if any(kw in content_lower for kw in ["api", "endpoint", "integration"]):
            resources.append("API credentials")

        if any(kw in content_lower for kw in ["file", "document", "report"]):
            resources.append("File access")

        if any(kw in content_lower for kw in ["payment", "invoice", "financial"]):
            resources.append("Financial system access")

        if any(kw in content_lower for kw in ["email", "notification", "message"]):
            resources.append("Communication system access")

        # Default resource if none detected
        if not resources:
            resources.append("Standard system access")

        return resources

    @staticmethod
    def _parse_time_to_minutes(time_str: str) -> int:
        """Parse time string to minutes.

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

    @staticmethod
    def _format_minutes_to_time(minutes: int) -> str:
        """Format minutes to time string.

        Args:
            minutes: Total minutes

        Returns:
            Formatted time string (e.g., "2h 30m", "45m")
        """
        if minutes < 60:
            return f"{minutes}m"

        hours = minutes // 60
        remaining_minutes = minutes % 60

        if remaining_minutes == 0:
            return f"{hours}h"

        return f"{hours}h {remaining_minutes}m"
