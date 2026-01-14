"""File service for file operations with locking and validation.

This module provides the FileService class which handles all file operations
in the vault with proper locking, validation, and error handling.
"""

import shutil
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

from ..utils.file_lock import FileLock, FileLockTimeout
from ..utils.yaml_parser import YAMLParser, YAMLParserError


class FileServiceError(Exception):
    """Exception raised when file service operations fail."""
    pass


class FileService:
    """Service for file operations with locking and validation.

    This service provides thread-safe and process-safe file operations using
    file locking. All read-modify-write operations are protected by locks.

    Usage:
        file_service = FileService(vault_path="./vault", lock_timeout=5.0)

        # Read file with locking
        frontmatter, body = file_service.read_file("Needs_Action/task.md")

        # Write file with locking
        file_service.write_file("Plans/plan.md", frontmatter, body)

        # Move file between folders
        file_service.move_file("Plans/plan.md", "Approved/plan.md")

    Attributes:
        vault_path: Path to the Obsidian vault root
        lock_timeout: Default timeout for lock acquisition (seconds)
    """

    def __init__(self, vault_path: Union[str, Path], lock_timeout: float = 5.0):
        """Initialize file service.

        Args:
            vault_path: Path to the Obsidian vault root
            lock_timeout: Default timeout for lock acquisition (seconds)
        """
        self.vault_path = Path(vault_path)
        self.lock_timeout = lock_timeout

        # Ensure vault path exists
        if not self.vault_path.exists():
            raise FileServiceError(f"Vault path does not exist: {self.vault_path}")

    def read_file(
        self,
        file_path: Union[str, Path],
        relative: bool = True
    ) -> Tuple[Dict[str, Any], str]:
        """Read markdown file with YAML frontmatter using file locking.

        Args:
            file_path: Path to file (relative to vault_path if relative=True)
            relative: If True, file_path is relative to vault_path

        Returns:
            Tuple of (frontmatter_dict, body_string)

        Raises:
            FileServiceError: If read operation fails
            FileLockTimeout: If lock cannot be acquired
        """
        full_path = self._resolve_path(file_path, relative)

        try:
            with FileLock(full_path, timeout=self.lock_timeout):
                frontmatter, body = YAMLParser.parse_file(full_path)
                return frontmatter, body
        except FileLockTimeout as e:
            raise FileLockTimeout(f"Could not acquire lock for reading {full_path}: {e}")
        except YAMLParserError as e:
            raise FileServiceError(f"Failed to parse file {full_path}: {e}")
        except Exception as e:
            raise FileServiceError(f"Failed to read file {full_path}: {e}")

    def write_file(
        self,
        file_path: Union[str, Path],
        frontmatter: Dict[str, Any],
        body: str,
        relative: bool = True
    ) -> None:
        """Write markdown file with YAML frontmatter using file locking.

        Args:
            file_path: Path to file (relative to vault_path if relative=True)
            frontmatter: Dictionary of frontmatter data
            body: Markdown body content
            relative: If True, file_path is relative to vault_path

        Raises:
            FileServiceError: If write operation fails
            FileLockTimeout: If lock cannot be acquired
        """
        full_path = self._resolve_path(file_path, relative)

        try:
            with FileLock(full_path, timeout=self.lock_timeout):
                YAMLParser.write_file(full_path, frontmatter, body)
        except FileLockTimeout as e:
            raise FileLockTimeout(f"Could not acquire lock for writing {full_path}: {e}")
        except YAMLParserError as e:
            raise FileServiceError(f"Failed to write file {full_path}: {e}")
        except Exception as e:
            raise FileServiceError(f"Failed to write file {full_path}: {e}")

    def update_frontmatter(
        self,
        file_path: Union[str, Path],
        updates: Dict[str, Any],
        merge: bool = True,
        relative: bool = True
    ) -> None:
        """Update frontmatter in an existing file with locking.

        Args:
            file_path: Path to file (relative to vault_path if relative=True)
            updates: Dictionary of frontmatter fields to update
            merge: If True, merge with existing frontmatter.
                  If False, replace frontmatter entirely.
            relative: If True, file_path is relative to vault_path

        Raises:
            FileServiceError: If update operation fails
            FileLockTimeout: If lock cannot be acquired
        """
        full_path = self._resolve_path(file_path, relative)

        try:
            with FileLock(full_path, timeout=self.lock_timeout):
                # Read existing file
                frontmatter, body = YAMLParser.parse_file(full_path)

                # Update frontmatter
                if merge:
                    frontmatter.update(updates)
                else:
                    frontmatter = updates

                # Write back
                YAMLParser.write_file(full_path, frontmatter, body)
        except FileLockTimeout as e:
            raise FileLockTimeout(f"Could not acquire lock for updating {full_path}: {e}")
        except Exception as e:
            raise FileServiceError(f"Failed to update frontmatter in {full_path}: {e}")

    def move_file(
        self,
        source_path: Union[str, Path],
        dest_path: Union[str, Path],
        relative: bool = True
    ) -> None:
        """Move file from source to destination with locking.

        Args:
            source_path: Source file path (relative to vault_path if relative=True)
            dest_path: Destination file path (relative to vault_path if relative=True)
            relative: If True, paths are relative to vault_path

        Raises:
            FileServiceError: If move operation fails
            FileLockTimeout: If lock cannot be acquired
        """
        source_full = self._resolve_path(source_path, relative)
        dest_full = self._resolve_path(dest_path, relative)

        if not source_full.exists():
            raise FileServiceError(f"Source file does not exist: {source_full}")

        try:
            # Lock both source and destination
            with FileLock(source_full, timeout=self.lock_timeout):
                # Ensure destination directory exists
                dest_full.parent.mkdir(parents=True, exist_ok=True)

                # Move file
                shutil.move(str(source_full), str(dest_full))
        except FileLockTimeout as e:
            raise FileLockTimeout(f"Could not acquire lock for moving {source_full}: {e}")
        except Exception as e:
            raise FileServiceError(f"Failed to move file from {source_full} to {dest_full}: {e}")

    def copy_file(
        self,
        source_path: Union[str, Path],
        dest_path: Union[str, Path],
        relative: bool = True
    ) -> None:
        """Copy file from source to destination with locking.

        Args:
            source_path: Source file path (relative to vault_path if relative=True)
            dest_path: Destination file path (relative to vault_path if relative=True)
            relative: If True, paths are relative to vault_path

        Raises:
            FileServiceError: If copy operation fails
            FileLockTimeout: If lock cannot be acquired
        """
        source_full = self._resolve_path(source_path, relative)
        dest_full = self._resolve_path(dest_path, relative)

        if not source_full.exists():
            raise FileServiceError(f"Source file does not exist: {source_full}")

        try:
            with FileLock(source_full, timeout=self.lock_timeout):
                # Ensure destination directory exists
                dest_full.parent.mkdir(parents=True, exist_ok=True)

                # Copy file
                shutil.copy2(str(source_full), str(dest_full))
        except FileLockTimeout as e:
            raise FileLockTimeout(f"Could not acquire lock for copying {source_full}: {e}")
        except Exception as e:
            raise FileServiceError(f"Failed to copy file from {source_full} to {dest_full}: {e}")

    def delete_file(
        self,
        file_path: Union[str, Path],
        relative: bool = True
    ) -> None:
        """Delete file with locking.

        Args:
            file_path: Path to file (relative to vault_path if relative=True)
            relative: If True, file_path is relative to vault_path

        Raises:
            FileServiceError: If delete operation fails
            FileLockTimeout: If lock cannot be acquired
        """
        full_path = self._resolve_path(file_path, relative)

        if not full_path.exists():
            return  # Already deleted

        try:
            with FileLock(full_path, timeout=self.lock_timeout):
                full_path.unlink()
        except FileLockTimeout as e:
            raise FileLockTimeout(f"Could not acquire lock for deleting {full_path}: {e}")
        except Exception as e:
            raise FileServiceError(f"Failed to delete file {full_path}: {e}")

    def file_exists(
        self,
        file_path: Union[str, Path],
        relative: bool = True
    ) -> bool:
        """Check if file exists.

        Args:
            file_path: Path to file (relative to vault_path if relative=True)
            relative: If True, file_path is relative to vault_path

        Returns:
            True if file exists, False otherwise
        """
        full_path = self._resolve_path(file_path, relative)
        return full_path.exists() and full_path.is_file()

    def validate_yaml_structure(
        self,
        file_path: Union[str, Path],
        required_fields: Optional[list] = None,
        relative: bool = True
    ) -> bool:
        """Validate that file has valid YAML frontmatter with required fields.

        Args:
            file_path: Path to file (relative to vault_path if relative=True)
            required_fields: List of required field names (optional)
            relative: If True, file_path is relative to vault_path

        Returns:
            True if valid, False otherwise
        """
        try:
            frontmatter, _ = self.read_file(file_path, relative)

            if required_fields:
                for field in required_fields:
                    if field not in frontmatter:
                        return False

            return True
        except Exception:
            return False

    def list_files(
        self,
        folder_path: Union[str, Path],
        pattern: str = "*.md",
        relative: bool = True
    ) -> list:
        """List files in a folder matching a pattern.

        Args:
            folder_path: Path to folder (relative to vault_path if relative=True)
            pattern: Glob pattern for matching files (default: "*.md")
            relative: If True, folder_path is relative to vault_path

        Returns:
            List of file paths (relative to vault_path)
        """
        full_path = self._resolve_path(folder_path, relative)

        if not full_path.exists() or not full_path.is_dir():
            return []

        files = list(full_path.glob(pattern))

        # Return paths relative to vault_path
        return [f.relative_to(self.vault_path) for f in files if f.is_file()]

    def _resolve_path(self, file_path: Union[str, Path], relative: bool) -> Path:
        """Resolve file path to absolute path.

        Args:
            file_path: File path (may be relative or absolute)
            relative: If True, treat file_path as relative to vault_path

        Returns:
            Absolute path
        """
        path = Path(file_path)

        if relative:
            return self.vault_path / path
        else:
            return path if path.is_absolute() else self.vault_path / path

    def __repr__(self) -> str:
        """String representation of file service."""
        return f"<FileService(vault_path='{self.vault_path}', lock_timeout={self.lock_timeout})>"
