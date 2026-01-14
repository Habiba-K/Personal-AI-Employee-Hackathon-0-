"""Cross-platform file locking utility with timeout and context manager support.

This module provides a FileLock class that works across Windows, Linux, and macOS
using platform-specific locking mechanisms (fcntl for Unix, msvcrt for Windows).
"""

import os
import sys
import time
from pathlib import Path
from typing import Optional, Union


class FileLockError(Exception):
    """Exception raised when file locking operations fail."""
    pass


class FileLockTimeout(FileLockError):
    """Exception raised when file lock acquisition times out."""
    pass


class FileLock:
    """Cross-platform file locking with timeout and context manager support.

    This class provides exclusive file locking that works across different
    operating systems. It uses fcntl on Unix-like systems and msvcrt on Windows.

    Usage:
        # As context manager (recommended)
        with FileLock("myfile.txt", timeout=5.0) as lock:
            # File is locked here
            with open("myfile.txt", "r") as f:
                content = f.read()
        # File is automatically unlocked

        # Manual locking
        lock = FileLock("myfile.txt")
        lock.acquire(timeout=5.0)
        try:
            # Do work with locked file
            pass
        finally:
            lock.release()

    Attributes:
        file_path: Path to the file to lock
        timeout: Maximum time to wait for lock acquisition (seconds)
        lock_file_path: Path to the lock file (.lock extension)
    """

    def __init__(self, file_path: Union[str, Path], timeout: Optional[float] = None):
        """Initialize FileLock.

        Args:
            file_path: Path to the file to lock
            timeout: Maximum time to wait for lock (seconds). None means wait forever.
        """
        self.file_path = Path(file_path)
        self.timeout = timeout
        self.lock_file_path = Path(str(self.file_path) + ".lock")
        self._lock_file = None
        self._is_locked = False

        # Determine platform-specific locking module
        if sys.platform == "win32":
            import msvcrt
            self._lock_impl = msvcrt
            self._platform = "windows"
        else:
            import fcntl
            self._lock_impl = fcntl
            self._platform = "unix"

    def acquire(self, timeout: Optional[float] = None) -> None:
        """Acquire the file lock.

        Args:
            timeout: Maximum time to wait for lock (seconds).
                    If None, uses the timeout from __init__.
                    If both are None, waits forever.

        Raises:
            FileLockTimeout: If lock cannot be acquired within timeout
            FileLockError: If lock acquisition fails for other reasons
        """
        if self._is_locked:
            return  # Already locked

        lock_timeout = timeout if timeout is not None else self.timeout
        start_time = time.time()

        # Ensure parent directory exists
        self.lock_file_path.parent.mkdir(parents=True, exist_ok=True)

        while True:
            try:
                # Open lock file (create if doesn't exist)
                self._lock_file = open(self.lock_file_path, "w")

                # Try to acquire lock
                if self._platform == "windows":
                    self._acquire_windows()
                else:
                    self._acquire_unix()

                self._is_locked = True
                return

            except (IOError, OSError) as e:
                # Lock acquisition failed
                if self._lock_file:
                    self._lock_file.close()
                    self._lock_file = None

                # Check timeout
                if lock_timeout is not None:
                    elapsed = time.time() - start_time
                    if elapsed >= lock_timeout:
                        raise FileLockTimeout(
                            f"Could not acquire lock on {self.file_path} "
                            f"within {lock_timeout} seconds"
                        )

                # Wait a bit before retrying
                time.sleep(0.1)

    def _acquire_unix(self) -> None:
        """Acquire lock on Unix-like systems using fcntl."""
        try:
            self._lock_impl.flock(self._lock_file.fileno(), self._lock_impl.LOCK_EX | self._lock_impl.LOCK_NB)
        except (IOError, OSError):
            raise FileLockError("Failed to acquire lock")

    def _acquire_windows(self) -> None:
        """Acquire lock on Windows using msvcrt."""
        try:
            self._lock_impl.locking(self._lock_file.fileno(), self._lock_impl.LK_NBLCK, 1)
        except (IOError, OSError):
            raise FileLockError("Failed to acquire lock")

    def release(self) -> None:
        """Release the file lock.

        This method is idempotent - calling it multiple times is safe.
        """
        if not self._is_locked:
            return  # Not locked

        try:
            if self._lock_file:
                # Release lock
                if self._platform == "windows":
                    self._release_windows()
                else:
                    self._release_unix()

                # Close and remove lock file
                self._lock_file.close()
                self._lock_file = None

                # Remove lock file if it exists
                try:
                    self.lock_file_path.unlink(missing_ok=True)
                except OSError:
                    pass  # Ignore errors when removing lock file

        finally:
            self._is_locked = False

    def _release_unix(self) -> None:
        """Release lock on Unix-like systems using fcntl."""
        if self._lock_file:
            try:
                self._lock_impl.flock(self._lock_file.fileno(), self._lock_impl.LOCK_UN)
            except (IOError, OSError):
                pass  # Ignore errors during release

    def _release_windows(self) -> None:
        """Release lock on Windows using msvcrt."""
        if self._lock_file:
            try:
                self._lock_impl.locking(self._lock_file.fileno(), self._lock_impl.LK_UNLCK, 1)
            except (IOError, OSError):
                pass  # Ignore errors during release

    def __enter__(self):
        """Context manager entry - acquire lock."""
        self.acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - release lock."""
        self.release()
        return False  # Don't suppress exceptions

    def __del__(self):
        """Destructor - ensure lock is released."""
        self.release()

    @property
    def is_locked(self) -> bool:
        """Check if the lock is currently held."""
        return self._is_locked
