"""Analyze WhatsApp skill for incoming task analysis.

This skill analyzes incoming task files from WhatsApp messages to extract
metadata, assign priority, detect approval requirements, and prepare for planning.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union

from .base_skill import BaseSkill, SkillResult, SkillStatus
from ..models.task import Task, TaskPriority, TaskStatus
from ..services.file_service import FileService
from ..services.logger_service import LoggerService


class AnalyzeWhatsAppSkill(BaseSkill):
    """Skill for analyzing incoming WhatsApp task messages.

    This skill:
    1. Reads task file from Needs_Action folder
    2. Analyzes content to detect priority and approval requirements
    3. Updates task frontmatter with analysis results
    4. Changes status to "analyzed"
    5. Logs execution to audit trail

    Usage:
        skill = AnalyzeWhatsAppSkill(file_service, logger_service)
        result = skill.execute("vault/Needs_Action/TASK-20260113-0001.md")

    Attributes:
        file_service: FileService instance for file operations
        logger: LoggerService instance for logging
    """

    def __init__(
        self,
        file_service: FileService,
        logger_service: LoggerService
    ):
        """Initialize analyze WhatsApp skill.

        Args:
            file_service: FileService instance
            logger_service: LoggerService instance
        """
        super().__init__(
            name="analyze_whatsapp",
            display_name="Analyze WhatsApp Task",
            description="Analyzes incoming task content, assigns priority, detects approval requirements, and updates task metadata"
        )
        self.file_service = file_service
        self.logger = logger_service

    def validate_input(self, file_path: Union[str, Path]) -> bool:
        """Validate input file exists in vault.

        Args:
            file_path: Path relative to vault or absolute path

        Returns:
            True if file exists and is readable
        """
        # Resolve path relative to vault
        if not Path(file_path).is_absolute():
            full_path = self.file_service.vault_path / file_path
        else:
            full_path = Path(file_path)

        return full_path.exists() and full_path.is_file()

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

            # Check if task should be analyzed
            if not self.should_execute(file_path, task=task):
                return SkillResult(
                    status=SkillStatus.SKIPPED,
                    message=f"Task {task.id} does not need analysis (status: {task.status.value})"
                )

            # Analyze task content
            analysis_result = self._analyze_task(task)

            # Update task with analysis results
            task.priority = analysis_result["priority"]
            task.approval_required = analysis_result["approval_required"]
            task.analyzed_date = datetime.utcnow().isoformat() + "Z"

            # Transition to analyzed status
            try:
                task.transition_to(TaskStatus.ANALYZED)
            except ValueError as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Invalid state transition for task {task.id}",
                    error=str(e)
                )

            # Save updated task
            try:
                task.to_file(file_path)
            except Exception as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Failed to save updated task {task.id}",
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
                    "priority": task.priority.value,
                    "approval_required": task.approval_required,
                    "keywords_detected": analysis_result["keywords_detected"]
                }
            )

            # Log state transition
            self.logger.log_state_transition(
                entity_type="task",
                entity_id=task.id,
                from_status="needs_action",
                to_status="analyzed"
            )

            return SkillResult(
                status=SkillStatus.SUCCESS,
                message=f"Successfully analyzed task {task.id}",
                data={
                    "task_id": task.id,
                    "priority": task.priority.value,
                    "approval_required": task.approval_required,
                    "keywords_detected": analysis_result["keywords_detected"]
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
                message=f"Unexpected error analyzing task",
                error=str(e),
                duration_ms=duration_ms
            )

    def should_execute(self, file_path: Union[str, Path], **kwargs) -> bool:
        """Determine if skill should execute on this task.

        Args:
            file_path: Path to task file
            **kwargs: Additional context (task object if available)

        Returns:
            True if task needs analysis, False otherwise
        """
        task = kwargs.get("task")
        if task is None:
            return True  # Can't determine, assume it needs analysis

        # Only analyze tasks in needs_action status
        return task.status == TaskStatus.NEEDS_ACTION

    def _analyze_task(self, task: Task) -> Dict[str, Any]:
        """Analyze task content to detect priority and approval requirements.

        Args:
            task: Task instance to analyze

        Returns:
            Dictionary with analysis results
        """
        # Combine all text content for analysis
        content = f"{task.title} {task.description} {task.source.raw_content}"

        # Detect priority
        priority = Task.detect_priority(content)

        # Detect approval requirement
        approval_required = Task.detect_approval_required(content)

        # Track which keywords were detected
        keywords_detected = []

        content_lower = content.lower()

        # Check priority keywords
        if priority == TaskPriority.HIGH:
            detected = [kw for kw in Task.HIGH_PRIORITY_KEYWORDS if kw in content_lower]
            keywords_detected.extend(detected)
        elif priority == TaskPriority.MEDIUM:
            detected = [kw for kw in Task.MEDIUM_PRIORITY_KEYWORDS if kw in content_lower]
            keywords_detected.extend(detected)

        # Check approval keywords
        if approval_required:
            for keyword_list in [Task.FINANCIAL_KEYWORDS, Task.DATA_MODIFICATION_KEYWORDS, Task.EXTERNAL_SYSTEM_KEYWORDS]:
                detected = [kw for kw in keyword_list if kw in content_lower]
                keywords_detected.extend(detected)

        return {
            "priority": priority,
            "approval_required": approval_required,
            "keywords_detected": keywords_detected
        }
