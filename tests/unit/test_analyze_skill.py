"""
Test script for AnalyzeWhatsAppSkill
"""
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.skills.analyze_whatsapp import AnalyzeWhatsAppSkill
from src.services.file_service import FileService
from src.services.logger_service import LoggerService

def test_analyze_skill():
    """Test AnalyzeWhatsAppSkill with sample task files"""

    # Initialize services
    vault_path = Path(__file__).parent / "vault"
    file_service = FileService(vault_path)
    logger_service = LoggerService(vault_path)

    # Initialize skill
    skill = AnalyzeWhatsAppSkill(file_service, logger_service)

    # Test files (absolute paths)
    test_files = [
        vault_path / "Needs_Action/TASK-20260114-0001.md",  # High priority + approval
        vault_path / "Needs_Action/TASK-20260114-0002.md",  # Low priority + no approval
        vault_path / "Needs_Action/TASK-20260114-0003.md",  # Medium priority + approval
    ]

    print("=" * 80)
    print("Testing AnalyzeWhatsAppSkill")
    print("=" * 80)

    for test_file in test_files:
        print(f"\n{'=' * 80}")
        print(f"Testing: {test_file.name}")
        print(f"{'=' * 80}")

        # Check if file exists
        if not test_file.exists():
            print(f"[X] File not found: {test_file}")
            continue

        # Read original task
        try:
            frontmatter, body = file_service.read_file(test_file.relative_to(vault_path))
            print(f"\n[Original Task]")
            print(f"  ID: {frontmatter.get('id')}")
            print(f"  Title: {frontmatter.get('title')}")
            print(f"  Status: {frontmatter.get('status')}")
            print(f"  Priority: {frontmatter.get('priority')}")
            print(f"  Approval Required: {frontmatter.get('approval_required')}")
        except Exception as e:
            print(f"[X] Error reading file: {e}")
            continue

        # Execute skill
        try:
            print(f"\n[Executing AnalyzeWhatsAppSkill...]")
            result = skill.execute(test_file)

            if result.is_success():
                print(f"[OK] Skill executed successfully")
                print(f"  Message: {result.message}")

                # Read updated task
                frontmatter_after, _ = file_service.read_file(test_file.relative_to(vault_path))
                print(f"\n[Updated Task]")
                print(f"  Status: {frontmatter_after.get('status')}")
                print(f"  Priority: {frontmatter_after.get('priority')}")
                print(f"  Approval Required: {frontmatter_after.get('approval_required')}")

                # Validate expected behavior
                print(f"\n[Validation]")
                expected_status = "analyzed"
                actual_status = frontmatter_after.get('status')
                if actual_status == expected_status:
                    print(f"  [OK] Status transition: {frontmatter.get('status')} -> {actual_status}")
                else:
                    print(f"  [X] Status mismatch: expected '{expected_status}', got '{actual_status}'")

            else:
                print(f"[X] Skill execution failed")
                print(f"  Error: {result.error}")

        except Exception as e:
            print(f"[X] Exception during execution: {e}")
            import traceback
            traceback.print_exc()

    print(f"\n{'=' * 80}")
    print("Testing Complete")
    print(f"{'=' * 80}")

if __name__ == "__main__":
    test_analyze_skill()
