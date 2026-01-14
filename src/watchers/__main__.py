"""Main entry point for the folder watcher.

This script starts the folder watcher which monitors vault folders and
automatically triggers skills based on file events.

Usage:
    python -m src.watchers.folder_watcher

Environment Variables:
    VAULT_PATH: Path to Obsidian vault (default: ./vault)
    APPROVER_NUMBER: Phone number for approval requests (required)
    WATCHER_DEBOUNCE_MS: Debounce delay in milliseconds (default: 300)
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from .folder_watcher import FolderWatcher


def main():
    """Main entry point for folder watcher."""
    # Load environment variables
    load_dotenv()

    # Get configuration from environment
    vault_path = os.getenv("VAULT_PATH", "./vault")
    approver_number = os.getenv("APPROVER_NUMBER")
    debounce_ms = int(os.getenv("WATCHER_DEBOUNCE_MS", "300"))

    # Validate configuration
    if not approver_number:
        print("ERROR: APPROVER_NUMBER environment variable is required")
        print("Set it in .env file or export it: export APPROVER_NUMBER=+1234567890")
        sys.exit(1)

    vault_path = Path(vault_path)
    if not vault_path.exists():
        print(f"ERROR: Vault path does not exist: {vault_path}")
        sys.exit(1)

    # Print configuration
    print("=" * 60)
    print("Agent Skill Workflow System - Folder Watcher")
    print("=" * 60)
    print(f"Vault Path: {vault_path.absolute()}")
    print(f"Approver Number: {approver_number}")
    print(f"Debounce Delay: {debounce_ms}ms")
    print("=" * 60)
    print()
    print("Starting watcher... (Press Ctrl+C to stop)")
    print()

    # Create and start watcher
    watcher = FolderWatcher(
        vault_path=vault_path,
        approver_number=approver_number,
        debounce_ms=debounce_ms
    )

    # Run watcher (blocking)
    watcher.run()


if __name__ == "__main__":
    main()
