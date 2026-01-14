"""YAML frontmatter parser for markdown files.

This module provides utilities for parsing and writing markdown files with
YAML frontmatter, which is the standard format used in the Obsidian vault
for storing structured metadata.
"""

import re
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

import yaml


class YAMLParserError(Exception):
    """Exception raised when YAML parsing fails."""
    pass


class YAMLParser:
    """Parser for markdown files with YAML frontmatter.

    YAML frontmatter is a block of YAML at the beginning of a markdown file,
    delimited by triple dashes (---). Example:

        ---
        id: TASK-20260113-0001
        title: "Sample task"
        status: needs_action
        ---

        # Task content here

        This is the markdown body.

    Usage:
        # Parse a file
        parser = YAMLParser()
        frontmatter, body = parser.parse_file("task.md")

        # Parse a string
        frontmatter, body = parser.parse_string(content)

        # Write a file
        parser.write_file("task.md", frontmatter, body)

        # Generate markdown string
        content = parser.to_string(frontmatter, body)
    """

    # Regex pattern to match YAML frontmatter
    # Matches: --- at start, YAML content, --- delimiter, then body
    FRONTMATTER_PATTERN = re.compile(
        r'^---\s*\n(.*?)\n---\s*\n(.*)$',
        re.DOTALL | re.MULTILINE
    )

    @staticmethod
    def parse_string(content: str) -> Tuple[Dict[str, Any], str]:
        """Parse markdown string with YAML frontmatter.

        Args:
            content: Markdown string with YAML frontmatter

        Returns:
            Tuple of (frontmatter_dict, body_string)

        Raises:
            YAMLParserError: If parsing fails
        """
        if not content or not content.strip():
            return {}, ""

        # Try to match frontmatter pattern
        match = YAMLParser.FRONTMATTER_PATTERN.match(content)

        if not match:
            # No frontmatter found - treat entire content as body
            return {}, content

        yaml_content = match.group(1)
        body = match.group(2)

        # Parse YAML
        try:
            frontmatter = yaml.safe_load(yaml_content)
            if frontmatter is None:
                frontmatter = {}
            elif not isinstance(frontmatter, dict):
                raise YAMLParserError(
                    f"Frontmatter must be a dictionary, got {type(frontmatter)}"
                )
        except yaml.YAMLError as e:
            raise YAMLParserError(f"Failed to parse YAML frontmatter: {e}")

        return frontmatter, body.strip()

    @staticmethod
    def parse_file(file_path: Union[str, Path]) -> Tuple[Dict[str, Any], str]:
        """Parse markdown file with YAML frontmatter.

        Args:
            file_path: Path to markdown file

        Returns:
            Tuple of (frontmatter_dict, body_string)

        Raises:
            YAMLParserError: If parsing fails
            FileNotFoundError: If file doesn't exist
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except IOError as e:
            raise YAMLParserError(f"Failed to read file {file_path}: {e}")

        return YAMLParser.parse_string(content)

    @staticmethod
    def to_string(frontmatter: Dict[str, Any], body: str) -> str:
        """Generate markdown string with YAML frontmatter.

        Args:
            frontmatter: Dictionary of frontmatter data
            body: Markdown body content

        Returns:
            Complete markdown string with frontmatter

        Raises:
            YAMLParserError: If YAML serialization fails
        """
        if not frontmatter:
            # No frontmatter - return body only
            return body

        try:
            # Serialize frontmatter to YAML
            yaml_content = yaml.safe_dump(
                frontmatter,
                default_flow_style=False,
                allow_unicode=True,
                sort_keys=False
            )
        except yaml.YAMLError as e:
            raise YAMLParserError(f"Failed to serialize frontmatter to YAML: {e}")

        # Combine frontmatter and body
        body_stripped = body.strip() if body else ""
        return f"---\n{yaml_content}---\n\n{body_stripped}\n"

    @staticmethod
    def write_file(
        file_path: Union[str, Path],
        frontmatter: Dict[str, Any],
        body: str
    ) -> None:
        """Write markdown file with YAML frontmatter.

        Args:
            file_path: Path to output file
            frontmatter: Dictionary of frontmatter data
            body: Markdown body content

        Raises:
            YAMLParserError: If writing fails
        """
        file_path = Path(file_path)

        # Ensure parent directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Generate content
        content = YAMLParser.to_string(frontmatter, body)

        # Write to file
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
        except IOError as e:
            raise YAMLParserError(f"Failed to write file {file_path}: {e}")

    @staticmethod
    def update_frontmatter(
        file_path: Union[str, Path],
        updates: Dict[str, Any],
        merge: bool = True
    ) -> None:
        """Update frontmatter in an existing file.

        Args:
            file_path: Path to markdown file
            updates: Dictionary of frontmatter fields to update
            merge: If True, merge with existing frontmatter.
                  If False, replace frontmatter entirely.

        Raises:
            YAMLParserError: If update fails
            FileNotFoundError: If file doesn't exist
        """
        # Read existing file
        frontmatter, body = YAMLParser.parse_file(file_path)

        # Update frontmatter
        if merge:
            frontmatter.update(updates)
        else:
            frontmatter = updates

        # Write back
        YAMLParser.write_file(file_path, frontmatter, body)

    @staticmethod
    def validate_frontmatter(
        frontmatter: Dict[str, Any],
        required_fields: Optional[list] = None
    ) -> bool:
        """Validate frontmatter has required fields.

        Args:
            frontmatter: Dictionary of frontmatter data
            required_fields: List of required field names

        Returns:
            True if valid, False otherwise
        """
        if required_fields is None:
            return True

        for field in required_fields:
            if field not in frontmatter:
                return False

        return True
