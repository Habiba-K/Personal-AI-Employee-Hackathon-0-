"""Base watcher class for file system monitoring.

This module provides the abstract base class for file system watchers that
monitor vault folders and trigger skill execution based on file events.
"""

import time
from abc import ABC, abstractmethod
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, Optional, Set, Union

from watchdog.events import FileSystemEvent, FileSystemEventHandler


class DebouncedEventHandler(FileSystemEventHandler):
    """Event handler with debouncing to prevent duplicate events.

    File system events can fire multiple times for a single logical change
    (e.g., save operations may trigger multiple modify events). This handler
    debounces events to ensure each file change is processed only once.

    Attributes:
        callback: Function to call when debounced event fires
        debounce_ms: Debounce delay in milliseconds
        pending_events: Dictionary tracking pending events by file path
    """

    def __init__(self, callback: Callable[[str, str], None], debounce_ms: int = 300):
        """Initialize debounced event handler.

        Args:
            callback: Function(file_path, event_type) to call for events
            debounce_ms: Debounce delay in milliseconds (default: 300ms)
        """
        super().__init__()
        self.callback = callback
        self.debounce_ms = debounce_ms / 1000.0  # Convert to seconds
        self.pending_events: Dict[str, Dict] = {}
        self.last_event_time: Dict[str, float] = defaultdict(float)

    def on_created(self, event: FileSystemEvent) -> None:
        """Handle file creation events."""
        if not event.is_directory:
            self._handle_event(event.src_path, "created")

    def on_modified(self, event: FileSystemEvent) -> None:
        """Handle file modification events."""
        if not event.is_directory:
            self._handle_event(event.src_path, "modified")

    def on_moved(self, event: FileSystemEvent) -> None:
        """Handle file move events."""
        if not event.is_directory:
            # Treat move as creation in destination
            self._handle_event(event.dest_path, "created")

    def _handle_event(self, file_path: str, event_type: str) -> None:
        """Handle a file system event with debouncing.

        Args:
            file_path: Path to the file that changed
            event_type: Type of event (created, modified, moved)
        """
        current_time = time.time()
        last_time = self.last_event_time[file_path]

        # Check if enough time has passed since last event
        if current_time - last_time < self.debounce_ms:
            # Still within debounce window - update pending event
            self.pending_events[file_path] = {
                "event_type": event_type,
                "time": current_time
            }
            return

        # Debounce window passed - process event
        self.last_event_time[file_path] = current_time

        # Clear any pending event for this file
        self.pending_events.pop(file_path, None)

        # Call callback
        try:
            self.callback(file_path, event_type)
        except Exception as e:
            # Log error but don't crash the watcher
            print(f"Error processing event for {file_path}: {e}")

    def process_pending_events(self) -> None:
        """Process any pending events that have exceeded debounce window.

        This should be called periodically to ensure pending events are
        eventually processed even if no new events arrive.
        """
        current_time = time.time()
        to_process = []

        for file_path, event_data in list(self.pending_events.items()):
            if current_time - event_data["time"] >= self.debounce_ms:
                to_process.append((file_path, event_data["event_type"]))
                del self.pending_events[file_path]

        for file_path, event_type in to_process:
            self.last_event_time[file_path] = current_time
            try:
                self.callback(file_path, event_type)
            except Exception as e:
                print(f"Error processing pending event for {file_path}: {e}")


class BaseWatcher(ABC):
    """Abstract base class for file system watchers.

    Watchers monitor specific folders in the vault and trigger skill execution
    when files are created or modified. Subclasses implement the routing logic
    to determine which skills to execute for which files.

    Usage:
        class MyWatcher(BaseWatcher):
            def __init__(self, vault_path, debounce_ms=300):
                super().__init__(vault_path, debounce_ms)

            def on_file_event(self, file_path: str, event_type: str):
                # Route to appropriate skill
                if self.should_process(file_path):
                    self.execute_skill(file_path)

            def should_process(self, file_path: str) -> bool:
                # Determine if file should be processed
                return Path(file_path).suffix == ".md"

    Attributes:
        vault_path: Path to the Obsidian vault root
        debounce_ms: Debounce delay in milliseconds
        watched_folders: Set of folder paths being monitored
        is_running: Whether the watcher is currently active
    """

    def __init__(
        self,
        vault_path: Union[str, Path],
        debounce_ms: int = 300
    ):
        """Initialize base watcher.

        Args:
            vault_path: Path to the Obsidian vault root
            debounce_ms: Debounce delay in milliseconds (default: 300ms)
        """
        self.vault_path = Path(vault_path)
        self.debounce_ms = debounce_ms
        self.watched_folders: Set[Path] = set()
        self.is_running = False
        self._start_time: Optional[datetime] = None

    @abstractmethod
    def on_file_event(self, file_path: str, event_type: str) -> None:
        """Handle a file system event.

        This method is called when a file is created or modified in a watched
        folder. Subclasses must implement this to route events to appropriate
        skills.

        Args:
            file_path: Absolute path to the file that changed
            event_type: Type of event ("created" or "modified")
        """
        pass

    @abstractmethod
    def should_process(self, file_path: str) -> bool:
        """Determine if a file should be processed.

        Subclasses implement this to filter files based on extension, location,
        or other criteria.

        Args:
            file_path: Path to the file

        Returns:
            True if file should be processed, False to ignore
        """
        pass

    def add_watched_folder(self, folder_path: Union[str, Path]) -> None:
        """Add a folder to the watch list.

        Args:
            folder_path: Path to folder to watch (relative to vault_path)
        """
        full_path = self.vault_path / folder_path
        if full_path.exists() and full_path.is_dir():
            self.watched_folders.add(full_path)
        else:
            raise ValueError(f"Folder does not exist: {full_path}")

    def remove_watched_folder(self, folder_path: Union[str, Path]) -> None:
        """Remove a folder from the watch list.

        Args:
            folder_path: Path to folder to stop watching
        """
        full_path = self.vault_path / folder_path
        self.watched_folders.discard(full_path)

    def start(self) -> None:
        """Start watching folders.

        Subclasses should call this in their start() implementation.
        """
        self.is_running = True
        self._start_time = datetime.utcnow()

    def stop(self) -> None:
        """Stop watching folders.

        Subclasses should call this in their stop() implementation.
        """
        self.is_running = False

    def get_status(self) -> Dict[str, any]:
        """Get watcher status information.

        Returns:
            Dictionary with status information
        """
        uptime = None
        if self._start_time and self.is_running:
            uptime = (datetime.utcnow() - self._start_time).total_seconds()

        return {
            "is_running": self.is_running,
            "vault_path": str(self.vault_path),
            "watched_folders": [str(f) for f in self.watched_folders],
            "debounce_ms": self.debounce_ms,
            "uptime_seconds": uptime,
            "start_time": self._start_time.isoformat() if self._start_time else None
        }

    def __repr__(self) -> str:
        """String representation of watcher."""
        status = "running" if self.is_running else "stopped"
        return f"<{self.__class__.__name__}(status='{status}', folders={len(self.watched_folders)})>"
