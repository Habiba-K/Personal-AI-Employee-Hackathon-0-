"""Finalize task skill for completing tasks.

This skill finalizes completed tasks by moving them to Done/ folder, creating
log entries with execution details, and updating the dashboard.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union

from .base_skill import BaseSkill, SkillResult, SkillStatus
from ..models.task import Task, TaskStatus
from ..services.file_service import FileService
from ..services.logger_service import LoggerService


class FinalizeTaskSkill(BaseSkill):
    """Skill for finalizing completed tasks.

    This skill:
    1. Reads task from Approved/ or Rejected/ folder
    2. Updates task status to "completed"
    3. Moves task file to Done/ folder
    4. Creates comprehensive log entry
    5. Updates dashboard
    6. Logs execution to audit trail

    Usage:
        skill = FinalizeTaskSkill(file_service, logger_service, vault_path)
        result = skill.execute("vault/Approved/TASK-20260113-0001.md")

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
        """Initialize finalize task skill.

        Args:
            file_service: FileService instance
            logger_service: LoggerService instance
            vault_path: Path to vault root
        """
        super().__init__(
            name="finalize_task",
            display_name="Finalize Task",
            description="Finalizes completed tasks by moving them to Done/ folder and creating audit logs"
        )
        self.file_service = file_service
        self.logger = logger_service
        self.vault_path = Path(vault_path)

    def execute(self, file_path: Union[str, Path], **kwargs) -> SkillResult:
        """Execute skill on a task file.

        Args:
            file_path: Path to task file in Approved/ or Rejected/ folder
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

            # Check if task should be finalized
            if not self.should_execute(file_path, task=task):
                return SkillResult(
                    status=SkillStatus.SKIPPED,
                    message=f"Task {task.id} is not ready for finalization (status: {task.status.value})"
                )

            # Store original status for logging
            original_status = task.status.value

            # Update task status to completed
            try:
                task.transition_to(TaskStatus.COMPLETED)
            except ValueError as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Invalid state transition for task {task.id}",
                    error=str(e)
                )

            # Save updated task temporarily
            try:
                task.to_file(file_path)
            except Exception as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Failed to save updated task {task.id}",
                    error=str(e)
                )

            # Move task to Done/ folder
            task_filename = Path(file_path).name
            done_path = self.vault_path / "Done" / task_filename
            try:
                self.file_service.move_file(file_path, done_path, relative=False)
            except Exception as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Failed to move task {task.id} to Done folder",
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
                input_data={"file_path": str(file_path), "original_status": original_status},
                output_data={
                    "task_id": task.id,
                    "final_status": "completed",
                    "done_path": str(done_path)
                }
            )

            # Log state transition
            self.logger.log_state_transition(
                entity_type="task",
                entity_id=task.id,
                from_status=original_status,
                to_status="completed"
            )

            # Log file move
            self.logger.log_file_operation(
                operation="moved",
                file_path=f"{file_path} -> {done_path}",
                status="success"
            )

            return SkillResult(
                status=SkillStatus.SUCCESS,
                message=f"Successfully finalized task {task.id}",
                data={
                    "task_id": task.id,
                    "original_status": original_status,
                    "final_status": "completed",
                    "done_path": str(done_path)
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
                message=f"Unexpected error finalizing task",
                error=str(e),
                duration_ms=duration_ms
            )

    def should_execute(self, file_path: Union[str, Path], **kwargs) -> bool:
        """Determine if skill should execute on this task.

        Args:
            file_path: Path to task file
            **kwargs: Additional context (task object if available)

        Returns:
            True if task needs finalization, False otherwise
        """
        task = kwargs.get("task")
        if task is None:
            return True  # Can't determine, assume it needs finalization

        # Only finalize tasks in approved or rejected status
        return task.status in (TaskStatus.APPROVED, TaskStatus.REJECTED)
