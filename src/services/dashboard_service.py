"""Dashboard service for real-time dashboard updates.

This module provides the DashboardService class which aggregates task counts,
tracks recent activity, and updates the Dashboard.md file with current status.
"""

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from ..services.file_service import FileService


class DashboardServiceError(Exception):
    """Exception raised when dashboard service operations fail."""
    pass


class DashboardService:
    """Service for dashboard generation and updates.

    This service aggregates task statistics from vault folders and updates
    the Dashboard.md file with current workflow status.

    Usage:
        dashboard = DashboardService(vault_path="./vault")

        # Update dashboard with current stats
        dashboard.update_dashboard()

        # Get current statistics
        stats = dashboard.get_statistics()

    Attributes:
        vault_path: Path to the Obsidian vault root
        file_service: FileService instance for file operations
        dashboard_path: Path to Dashboard.md file
    """

    def __init__(self, vault_path: Union[str, Path]):
        """Initialize dashboard service.

        Args:
            vault_path: Path to the Obsidian vault root
        """
        self.vault_path = Path(vault_path)
        self.file_service = FileService(vault_path)
        self.dashboard_path = self.vault_path / "Dashboard.md"

    def get_statistics(self) -> Dict[str, Any]:
        """Get current workflow statistics.

        Returns:
            Dictionary with task counts and metrics
        """
        stats = {
            "total_tasks": 0,
            "needs_action": 0,
            "analyzed": 0,
            "planned": 0,
            "pending_approval": 0,
            "approved": 0,
            "rejected": 0,
            "completed": 0,
            "recent_activity": [],
            "pending_approvals": [],
            "overdue_approvals": []
        }

        # Count tasks in each folder
        folders = {
            "needs_action": "Needs_Action",
            "planned": "Plans",
            "pending_approval": "Pending_Approval",
            "approved": "Approved",
            "rejected": "Rejected",
            "completed": "Done"
        }

        for stat_key, folder_name in folders.items():
            files = self.file_service.list_files(folder_name, pattern="*.md")
            count = len(files)
            stats[stat_key] = count
            stats["total_tasks"] += count

        # Get recent activity (last 10 completed tasks)
        stats["recent_activity"] = self._get_recent_activity()

        # Get pending approvals with age
        stats["pending_approvals"] = self._get_pending_approvals()

        # Get overdue approvals (>12 hours)
        stats["overdue_approvals"] = self._get_overdue_approvals()

        return stats

    def _get_recent_activity(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent completed tasks.

        Args:
            limit: Maximum number of tasks to return

        Returns:
            List of task information dictionaries
        """
        recent = []

        # Get files from Done folder
        done_files = self.file_service.list_files("Done", pattern="*.md")

        # Sort by modification time (most recent first)
        done_files_with_time = []
        for file_path in done_files:
            full_path = self.vault_path / file_path
            if full_path.exists():
                mtime = full_path.stat().st_mtime
                done_files_with_time.append((file_path, mtime))

        done_files_with_time.sort(key=lambda x: x[1], reverse=True)

        # Get task info for most recent files
        for file_path, _ in done_files_with_time[:limit]:
            try:
                frontmatter, _ = self.file_service.read_file(file_path)
                recent.append({
                    "id": frontmatter.get("id", "Unknown"),
                    "title": frontmatter.get("title", "Unknown"),
                    "status": frontmatter.get("status", "completed"),
                    "updated_date": frontmatter.get("updated_date", "Unknown")
                })
            except Exception:
                # Skip files that can't be read
                continue

        return recent

    def _get_pending_approvals(self) -> List[Dict[str, Any]]:
        """Get pending approval requests with age.

        Returns:
            List of approval information dictionaries
        """
        pending = []

        # Get files from Pending_Approval folder
        approval_files = self.file_service.list_files("Pending_Approval", pattern="*.md")

        for file_path in approval_files:
            try:
                frontmatter, _ = self.file_service.read_file(file_path)

                # Calculate age in hours
                created_date = frontmatter.get("created_date", "")
                age_hours = self._calculate_age_hours(created_date)

                pending.append({
                    "id": frontmatter.get("id", "Unknown"),
                    "task_id": frontmatter.get("task_id", "Unknown"),
                    "created_date": created_date,
                    "age_hours": age_hours,
                    "status": frontmatter.get("status", "pending")
                })
            except Exception:
                # Skip files that can't be read
                continue

        # Sort by age (oldest first)
        pending.sort(key=lambda x: x["age_hours"], reverse=True)

        return pending

    def _get_overdue_approvals(self) -> List[Dict[str, Any]]:
        """Get overdue approval requests (>12 hours).

        Returns:
            List of overdue approval information dictionaries
        """
        pending = self._get_pending_approvals()
        return [a for a in pending if a["age_hours"] > 12]

    @staticmethod
    def _calculate_age_hours(created_date: str) -> float:
        """Calculate age in hours from ISO 8601 datetime string.

        Args:
            created_date: ISO 8601 datetime string

        Returns:
            Age in hours
        """
        try:
            created = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
            now = datetime.utcnow()
            delta = now - created.replace(tzinfo=None)
            return delta.total_seconds() / 3600
        except Exception:
            return 0.0

    def update_dashboard(self) -> None:
        """Update Dashboard.md with current statistics.

        Raises:
            DashboardServiceError: If update fails
        """
        try:
            # Get current statistics
            stats = self.get_statistics()

            # Generate dashboard content
            content = self._generate_dashboard_content(stats)

            # Write to Dashboard.md
            with open(self.dashboard_path, 'w', encoding='utf-8') as f:
                f.write(content)

        except Exception as e:
            raise DashboardServiceError(f"Failed to update dashboard: {e}")

    def _generate_dashboard_content(self, stats: Dict[str, Any]) -> str:
        """Generate dashboard markdown content.

        Args:
            stats: Statistics dictionary

        Returns:
            Markdown content for dashboard
        """
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

        lines = [
            "# Workflow Dashboard",
            "",
            f"**Last Updated**: {now}",
            "",
            "## Summary",
            "",
            f"- **Total Tasks**: {stats['total_tasks']}",
            f"- **Needs Action**: {stats['needs_action']}",
            f"- **Analyzed**: {stats['analyzed']}",
            f"- **Planned**: {stats['planned']}",
            f"- **Pending Approval**: {stats['pending_approval']}",
            f"- **Approved**: {stats['approved']}",
            f"- **Rejected**: {stats['rejected']}",
            f"- **Completed**: {stats['completed']}",
            ""
        ]

        # Recent activity section
        lines.append("## Recent Activity")
        lines.append("")
        if stats['recent_activity']:
            for activity in stats['recent_activity']:
                lines.append(f"- **{activity['id']}**: {activity['title']} ({activity['status']})")
        else:
            lines.append("_No recent activity_")
        lines.append("")

        # Pending approvals section
        lines.append("## Pending Approvals")
        lines.append("")
        if stats['pending_approvals']:
            for approval in stats['pending_approvals']:
                age_str = f"{approval['age_hours']:.1f}h"
                overdue = " ⚠️ OVERDUE" if approval['age_hours'] > 12 else ""
                lines.append(f"- **{approval['task_id']}**: Pending for {age_str}{overdue}")
        else:
            lines.append("_No pending approvals_")
        lines.append("")

        # Performance metrics section
        lines.append("## Performance Metrics")
        lines.append("")
        lines.append("- **Average Analysis Time**: N/A")
        lines.append("- **Average Planning Time**: N/A")
        lines.append("- **Average Approval Time**: N/A")
        lines.append("")

        # Dataview queries section
        lines.extend([
            "---",
            "",
            "## Dataview Queries",
            "",
            "### Tasks by Priority",
            "",
            "```dataview",
            "TABLE priority, status, created_date",
            'FROM "Needs_Action" OR "Plans" OR "Pending_Approval" OR "Approved"',
            "SORT priority DESC, created_date ASC",
            "```",
            "",
            "### Overdue Approvals (>12h)",
            "",
            "```dataview",
            "LIST",
            'FROM "Pending_Approval"',
            "WHERE date(now) - date(created_date) > dur(12 hours)",
            "```",
            "",
            "### Recent Completions",
            "",
            "```dataview",
            "TABLE status, updated_date",
            'FROM "Done"',
            "SORT updated_date DESC",
            "LIMIT 10",
            "```",
            ""
        ])

        return "\n".join(lines)

    def increment_count(self, status: str) -> None:
        """Increment count for a specific status (for real-time updates).

        Args:
            status: Status to increment (needs_action, analyzed, etc.)
        """
        # This is a simplified version - in production, you might want to
        # maintain counts in memory and update dashboard periodically
        self.update_dashboard()

    def add_recent_activity(self, task_id: str, title: str, status: str) -> None:
        """Add entry to recent activity (for real-time updates).

        Args:
            task_id: Task ID
            title: Task title
            status: Task status
        """
        # This is a simplified version - in production, you might want to
        # maintain activity list in memory and update dashboard periodically
        self.update_dashboard()

    def __repr__(self) -> str:
        """String representation of dashboard service."""
        return f"<DashboardService(vault_path='{self.vault_path}')>"
