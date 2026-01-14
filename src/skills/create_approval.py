"""Create approval skill for generating approval requests.

This skill creates formal approval requests with WhatsApp messages for plans
requiring human approval, tracks approval status, sends reminders, and handles timeouts.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union

from .base_skill import BaseSkill, SkillResult, SkillStatus
from ..models.task import Task
from ..models.plan import Plan
from ..models.approval import Approval, ApprovalStatus
from ..services.file_service import FileService
from ..services.logger_service import LoggerService
from ..services.whatsapp_service import WhatsAppService


class CreateApprovalSkill(BaseSkill):
    """Skill for creating approval requests for plans.

    This skill:
    1. Reads plan file from Plans/ folder
    2. Generates impact assessment from plan steps
    3. Formats WhatsApp approval message
    4. Creates approval request file in Pending_Approval/ folder
    5. Sends WhatsApp message to approver
    6. Updates task and plan status to "pending_approval"
    7. Logs execution to audit trail

    Usage:
        skill = CreateApprovalSkill(file_service, logger_service, whatsapp_service, vault_path)
        result = skill.execute("vault/Plans/PLAN-20260113-0001.md")

    Attributes:
        file_service: FileService instance for file operations
        logger: LoggerService instance for logging
        whatsapp_service: WhatsAppService instance for messaging
        vault_path: Path to vault root
        approver_number: Phone number of approver
    """

    def __init__(
        self,
        file_service: FileService,
        logger_service: LoggerService,
        whatsapp_service: WhatsAppService,
        vault_path: Union[str, Path],
        approver_number: str
    ):
        """Initialize create approval skill.

        Args:
            file_service: FileService instance
            logger_service: LoggerService instance
            whatsapp_service: WhatsAppService instance
            vault_path: Path to vault root
            approver_number: Phone number of approver (e.g., +1234567890)
        """
        super().__init__(
            name="create_approval",
            display_name="Create Approval Request",
            description="Creates formal approval requests with WhatsApp messages for plans requiring human approval"
        )
        self.file_service = file_service
        self.logger = logger_service
        self.whatsapp = whatsapp_service
        self.vault_path = Path(vault_path)
        self.approver_number = approver_number

    def execute(self, file_path: Union[str, Path], **kwargs) -> SkillResult:
        """Execute skill on a plan file.

        Args:
            file_path: Path to plan file in Plans/ folder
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

            # Load plan
            try:
                plan = Plan.from_file(file_path)
            except Exception as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Failed to parse plan file: {file_path}",
                    error=str(e)
                )

            # Check if approval is required
            if not plan.approval_required:
                return SkillResult(
                    status=SkillStatus.SKIPPED,
                    message=f"Plan {plan.id} does not require approval"
                )

            # Load associated task
            task_path = self._find_task_file(plan.task_id)
            if not task_path:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Task file not found for task {plan.task_id}",
                    error="Associated task file does not exist"
                )

            try:
                task = Task.from_file(task_path)
            except Exception as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Failed to parse task file: {task_path}",
                    error=str(e)
                )

            # Generate impact assessment
            impact_assessment = self._generate_impact_assessment(plan)

            # Generate plan summary (first 200 chars of steps)
            plan_summary = self._generate_plan_summary(plan)

            # Format WhatsApp message
            expiry_date_human = self._format_expiry_date_human(24)
            whatsapp_message = Approval.format_whatsapp_message(
                task_title=task.title,
                task_id=task.id,
                priority=task.priority.value,
                plan_summary=plan_summary,
                impact_assessment=impact_assessment,
                estimated_effort=plan.estimated_effort,
                expiry_date=expiry_date_human
            )

            # Create approval request
            approval = self._create_approval(plan, task, whatsapp_message, impact_assessment)

            # Save approval to Pending_Approval/ folder
            approval_filename = f"{approval.id}.md"
            approval_path = self.vault_path / "Pending_Approval" / approval_filename
            try:
                approval.to_file(approval_path)
            except Exception as e:
                return SkillResult(
                    status=SkillStatus.ERROR,
                    message=f"Failed to save approval {approval.id}",
                    error=str(e)
                )

            # Send WhatsApp message
            try:
                message_sid = self.whatsapp.send_message(
                    to_number=self.approver_number,
                    message=whatsapp_message
                )
            except Exception as e:
                # Log error but don't fail - approval is created
                self.logger.error(
                    f"Failed to send WhatsApp message for approval {approval.id}",
                    error=str(e)
                )
                message_sid = None

            # Move plan to Pending_Approval folder
            plan_dest = self.vault_path / "Pending_Approval" / Path(file_path).name
            try:
                self.file_service.move_file(file_path, plan_dest, relative=False)
            except Exception as e:
                self.logger.warning(
                    f"Failed to move plan file to Pending_Approval",
                    error=str(e)
                )

            # Calculate execution time
            end_time = datetime.utcnow()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)

            # Log execution
            self.logger.log_skill_execution(
                skill_name=self.name,
                entity_id=approval.id,
                status="success",
                duration_ms=duration_ms,
                input_data={"plan_id": plan.id, "task_id": task.id},
                output_data={
                    "approval_id": approval.id,
                    "message_sid": message_sid,
                    "approver": self.approver_number
                }
            )

            # Log file creation
            self.logger.log_file_operation(
                operation="created",
                file_path=str(approval_path),
                status="success"
            )

            return SkillResult(
                status=SkillStatus.SUCCESS,
                message=f"Successfully created approval request {approval.id}",
                data={
                    "approval_id": approval.id,
                    "task_id": task.id,
                    "plan_id": plan.id,
                    "message_sid": message_sid,
                    "approver": self.approver_number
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
                message=f"Unexpected error creating approval request",
                error=str(e),
                duration_ms=duration_ms
            )

    def _find_task_file(self, task_id: str) -> Optional[Path]:
        """Find task file by ID.

        Args:
            task_id: Task ID to search for

        Returns:
            Path to task file if found, None otherwise
        """
        # Search in common folders
        folders = ["Needs_Action", "Plans", "Approved", "Rejected"]

        for folder in folders:
            task_files = self.file_service.list_files(folder, pattern=f"{task_id}.md")
            if task_files:
                return self.vault_path / task_files[0]

        return None

    def _generate_impact_assessment(self, plan: Plan) -> str:
        """Generate impact assessment from plan steps.

        Args:
            plan: Plan instance

        Returns:
            Impact assessment string
        """
        # Extract key actions from steps
        key_actions = []
        for step in plan.steps[:3]:  # First 3 steps
            key_actions.append(step.action)

        if len(plan.steps) > 3:
            key_actions.append(f"...and {len(plan.steps) - 3} more steps")

        impact = "This plan will: " + "; ".join(key_actions)
        return impact[:200]  # Limit to 200 chars

    def _generate_plan_summary(self, plan: Plan) -> str:
        """Generate plan summary (first 200 chars of steps).

        Args:
            plan: Plan instance

        Returns:
            Plan summary string
        """
        summary_lines = []
        for i, step in enumerate(plan.steps[:3], 1):
            summary_lines.append(f"{i}. {step.action}")

        if len(plan.steps) > 3:
            summary_lines.append(f"...and {len(plan.steps) - 3} more steps")

        summary = "\n".join(summary_lines)
        return summary[:200]

    def _format_expiry_date_human(self, hours: int) -> str:
        """Format expiry date in human-readable format.

        Args:
            hours: Hours until expiry

        Returns:
            Human-readable expiry date
        """
        from datetime import timedelta
        expiry = datetime.utcnow() + timedelta(hours=hours)
        return expiry.strftime("%Y-%m-%d at %H:%M UTC")

    def _create_approval(
        self,
        plan: Plan,
        task: Task,
        whatsapp_message: str,
        impact_assessment: str
    ) -> Approval:
        """Create approval request instance.

        Args:
            plan: Plan instance
            task: Task instance
            whatsapp_message: Formatted WhatsApp message
            impact_assessment: Impact assessment string

        Returns:
            Approval instance
        """
        now = datetime.utcnow()
        date_str = now.strftime("%Y%m%d")
        sequence = str(now.microsecond)[:4].zfill(4)
        approval_id = f"APPROVAL-{date_str}-{sequence}"

        created_date = now.isoformat() + "Z"
        expiry_date = Approval.calculate_expiry_date(created_date, hours=24)

        return Approval(
            id=approval_id,
            plan_id=plan.id,
            task_id=task.id,
            request_message=whatsapp_message,
            impact_assessment=impact_assessment,
            created_date=created_date,
            expiry_date=expiry_date,
            status=ApprovalStatus.PENDING,
            reminder_sent=False
        )
