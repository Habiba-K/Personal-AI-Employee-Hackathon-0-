"""Folder watcher for monitoring vault folders and triggering skills.

This module provides the FolderWatcher class which monitors all vault folders
and automatically triggers appropriate skills based on file events.
"""

import os
import time
from pathlib import Path
from typing import Dict, Optional, Union

from watchdog.observers import Observer

from ..watchers.base_watcher import BaseWatcher, DebouncedEventHandler
from ..skills.analyze_whatsapp import AnalyzeWhatsAppSkill
from ..skills.create_plan import CreatePlanSkill
from ..skills.create_approval import CreateApprovalSkill
from ..skills.finalize_task import FinalizeTaskSkill
from ..services.file_service import FileService
from ..services.logger_service import LoggerService
from ..services.whatsapp_service import WhatsAppService
from ..services.dashboard_service import DashboardService


class FolderWatcher(BaseWatcher):
    """Watcher for monitoring vault folders and triggering skills.

    This watcher monitors all vault folders and automatically routes file events
    to appropriate skills based on folder location and file status.

    Event Routing:
    - Needs_Action/ (file_created) → analyze_whatsapp skill
    - Needs_Action/ (file_modified, status=analyzed) → create_plan skill
    - Plans/ (file_created, approval_required=true) → create_approval skill
    - Approved/ or Rejected/ (file_created) → finalize_task skill

    Usage:
        watcher = FolderWatcher(
            vault_path="./vault",
            approver_number="+1234567890",
            debounce_ms=300
        )
        watcher.start()
        # Watcher runs in background
        watcher.stop()

    Attributes:
        vault_path: Path to the Obsidian vault root
        file_service: FileService instance
        logger: LoggerService instance
        whatsapp: WhatsAppService instance
        dashboard: DashboardService instance
        skills: Dictionary of skill instances
        observer: Watchdog Observer instance
    """

    def __init__(
        self,
        vault_path: Union[str, Path],
        approver_number: str,
        debounce_ms: int = 300
    ):
        """Initialize folder watcher.

        Args:
            vault_path: Path to the Obsidian vault root
            approver_number: Phone number for approval requests
            debounce_ms: Debounce delay in milliseconds (default: 300ms)
        """
        super().__init__(vault_path, debounce_ms)

        # Initialize services
        self.file_service = FileService(vault_path)
        self.logger = LoggerService(vault_path)
        self.whatsapp = WhatsAppService()
        self.dashboard = DashboardService(vault_path)

        # Initialize skills
        self.skills = {
            "analyze_whatsapp": AnalyzeWhatsAppSkill(
                self.file_service,
                self.logger
            ),
            "create_plan": CreatePlanSkill(
                self.file_service,
                self.logger,
                vault_path
            ),
            "create_approval": CreateApprovalSkill(
                self.file_service,
                self.logger,
                self.whatsapp,
                vault_path,
                approver_number
            ),
            "finalize_task": FinalizeTaskSkill(
                self.file_service,
                self.logger,
                vault_path
            )
        }

        # Watchdog observer
        self.observer = None

        # Add folders to watch
        self.add_watched_folder("Needs_Action")
        self.add_watched_folder("Plans")
        self.add_watched_folder("Approved")
        self.add_watched_folder("Rejected")

    def on_file_event(self, file_path: str, event_type: str) -> None:
        """Handle a file system event.

        Args:
            file_path: Absolute path to the file that changed
            event_type: Type of event ("created" or "modified")
        """
        # Log event
        self.logger.info(
            f"File event detected",
            file_path=file_path,
            event_type=event_type
        )

        # Check if file should be processed
        if not self.should_process(file_path):
            return

        # Route event to appropriate skill
        self._route_event(file_path, event_type)

    def should_process(self, file_path: str) -> bool:
        """Determine if a file should be processed.

        Args:
            file_path: Path to the file

        Returns:
            True if file should be processed, False to ignore
        """
        path = Path(file_path)

        # Only process markdown files
        if path.suffix != ".md":
            return False

        # Ignore Dashboard.md
        if path.name == "Dashboard.md":
            return False

        # Ignore skill definition files
        if path.name.endswith(".skill.md"):
            return False

        # Ignore log files
        if path.name.endswith(".log.md"):
            return False

        return True

    def _route_event(self, file_path: str, event_type: str) -> None:
        """Route file event to appropriate skill.

        Args:
            file_path: Path to the file
            event_type: Type of event ("created" or "modified")
        """
        path = Path(file_path)
        folder_name = path.parent.name

        try:
            # Route based on folder
            if folder_name == "Needs_Action":
                if event_type == "created":
                    # New task → analyze
                    self._execute_skill("analyze_whatsapp", file_path)
                elif event_type == "modified":
                    # Modified task → check if analyzed, then plan
                    self._execute_skill("create_plan", file_path)

            elif folder_name == "Plans":
                if event_type == "created":
                    # New plan → check if approval required
                    self._execute_skill("create_approval", file_path)

            elif folder_name in ("Approved", "Rejected"):
                if event_type == "created":
                    # Approved/rejected task → finalize
                    self._execute_skill("finalize_task", file_path)

        except Exception as e:
            self.logger.error(
                f"Error routing event",
                file_path=file_path,
                event_type=event_type,
                error=str(e)
            )

    def _execute_skill(self, skill_name: str, file_path: str) -> None:
        """Execute a skill on a file.

        Args:
            skill_name: Name of skill to execute
            file_path: Path to file to process
        """
        skill = self.skills.get(skill_name)
        if not skill:
            self.logger.error(f"Skill not found: {skill_name}")
            return

        try:
            # Execute skill
            result = skill.execute(file_path)

            # Log result
            if result.is_success():
                self.logger.info(
                    f"Skill executed successfully",
                    skill=skill_name,
                    file_path=file_path,
                    duration_ms=result.duration_ms
                )

                # Update dashboard
                self.dashboard.update_dashboard()
            else:
                self.logger.error(
                    f"Skill execution failed",
                    skill=skill_name,
                    file_path=file_path,
                    status=result.status.value,
                    error=result.error
                )

        except Exception as e:
            self.logger.error(
                f"Unexpected error executing skill",
                skill=skill_name,
                file_path=file_path,
                error=str(e)
            )

    def start(self) -> None:
        """Start watching folders."""
        super().start()

        # Create event handler
        event_handler = DebouncedEventHandler(
            callback=self.on_file_event,
            debounce_ms=self.debounce_ms
        )

        # Create observer
        self.observer = Observer()

        # Schedule observer for each watched folder
        for folder_path in self.watched_folders:
            self.observer.schedule(
                event_handler,
                str(folder_path),
                recursive=False
            )

        # Start observer
        self.observer.start()

        self.logger.info(
            f"Folder watcher started",
            vault_path=str(self.vault_path),
            watched_folders=[str(f) for f in self.watched_folders]
        )

    def stop(self) -> None:
        """Stop watching folders."""
        if self.observer:
            self.observer.stop()
            self.observer.join()

        super().stop()

        self.logger.info("Folder watcher stopped")

    def run(self) -> None:
        """Run watcher indefinitely (blocking).

        This method blocks until interrupted (Ctrl+C).
        """
        self.start()

        try:
            while self.is_running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Keyboard interrupt received, stopping watcher")
            self.stop()
