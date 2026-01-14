"""Manual script to trigger plan generation for analyzed tasks."""

import os
from pathlib import Path
from dotenv import load_dotenv

from src.services.file_service import FileService
from src.services.logger_service import LoggerService
from src.skills.create_plan import CreatePlanSkill

# Load environment
load_dotenv()

# Configuration
vault_path = Path(os.getenv("VAULT_PATH", "./vault"))
needs_action_path = vault_path / "Needs_Action"

# Initialize services
file_service = FileService(vault_path)
logger = LoggerService(vault_path)

# Initialize skill
create_plan_skill = CreatePlanSkill(file_service, logger, vault_path)

# Find all analyzed tasks
print("=" * 60)
print("Triggering Plan Generation for Analyzed Tasks")
print("=" * 60)
print()

analyzed_tasks = []
for task_file in needs_action_path.glob("*.md"):
    # Read task metadata
    content = task_file.read_text(encoding='utf-8')
    if 'status: analyzed' in content:
        analyzed_tasks.append(task_file)

print(f"Found {len(analyzed_tasks)} analyzed tasks:")
for task_file in analyzed_tasks:
    print(f"  - {task_file.name}")
print()

# Execute create_plan skill for each task
for task_file in analyzed_tasks:
    print(f"Processing: {task_file.name}")
    try:
        result = create_plan_skill.execute(str(task_file))

        if result.is_success():
            print(f"  [OK] Plan generated successfully ({result.duration_ms}ms)")
        else:
            print(f"  [FAIL] Failed: {result.status.value}")
            if result.error:
                print(f"    Error: {result.error}")
    except Exception as e:
        print(f"  [ERROR] Exception: {str(e)}")
    print()

print("=" * 60)
print("Plan generation complete!")
print("=" * 60)
