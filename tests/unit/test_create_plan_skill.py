"""
Test script for CreatePlanSkill
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.skills.create_plan import CreatePlanSkill
from src.services.file_service import FileService
from src.services.logger_service import LoggerService

def test_create_plan_skill():
    """Test CreatePlanSkill with analyzed task files"""

    # Initialize services
    vault_path = Path(__file__).parent / "vault"
    file_service = FileService(vault_path)
    logger_service = LoggerService(vault_path)

    # Initialize skill
    skill = CreatePlanSkill(file_service, logger_service)

    # Test files (absolute paths to analyzed tasks)
    test_files = [
        vault_path / "Needs_Action/TASK-20260114-0001.md",  # High priority + approval
        vault_path / "Needs_Action/TASK-20260114-0002.md",  # Medium priority + no approval
        vault_path / "Needs_Action/TASK-20260114-0003.md",  # Medium priority + approval
    ]

    print("=" * 80)
    print("Testing CreatePlanSkill")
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
            print(f"\n[Executing CreatePlanSkill...]")
            result = skill.execute(test_file)

            if result.is_success():
                print(f"[OK] Skill executed successfully")
                print(f"  Message: {result.message}")

                # Check if plan file was created
                plan_file = vault_path / "Plans" / f"{frontmatter.get('id')}-plan.md"
                if plan_file.exists():
                    print(f"\n[Plan File Created]")
                    print(f"  Path: {plan_file.relative_to(vault_path)}")

                    # Read plan file
                    plan_frontmatter, plan_body = file_service.read_file(plan_file.relative_to(vault_path))
                    print(f"  Task ID: {plan_frontmatter.get('task_id')}")
                    print(f"  Total Steps: {plan_frontmatter.get('total_steps')}")
                    print(f"  Estimated Effort: {plan_frontmatter.get('estimated_effort_hours')}h")

                    # Show first few steps
                    steps = plan_frontmatter.get('steps', [])
                    if steps:
                        print(f"\n[First 3 Steps]")
                        for i, step in enumerate(steps[:3], 1):
                            print(f"  {i}. {step.get('description')}")
                            print(f"     Effort: {step.get('estimated_minutes')}min")
                else:
                    print(f"[X] Plan file not created: {plan_file}")

                # Read updated task
                frontmatter_after, _ = file_service.read_file(test_file.relative_to(vault_path))
                print(f"\n[Updated Task]")
                print(f"  Status: {frontmatter_after.get('status')}")

                # Validate expected behavior
                print(f"\n[Validation]")
                expected_status = "planned"
                actual_status = frontmatter_after.get('status')
                if actual_status == expected_status:
                    print(f"  [OK] Status transition: {frontmatter.get('status')} -> {actual_status}")
                else:
                    print(f"  [X] Status mismatch: expected '{expected_status}', got '{actual_status}'")

            else:
                print(f"[X] Skill execution failed")
                print(f"  Status: {result.status}")
                print(f"  Error: {result.error}")

        except Exception as e:
            print(f"[X] Exception during execution: {e}")
            import traceback
            traceback.print_exc()

    print(f"\n{'=' * 80}")
    print("Testing Complete")
    print(f"{'=' * 80}")

if __name__ == "__main__":
    test_create_plan_skill()
