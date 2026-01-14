"""Test script to verify watcher functionality."""

import os
from pathlib import Path
from dotenv import load_dotenv

from src.services.file_service import FileService
from src.services.logger_service import LoggerService
from src.skills.analyze_whatsapp import AnalyzeWhatsAppSkill

# Load environment
load_dotenv()

# Configuration
vault_path = Path(os.getenv("VAULT_PATH", "./vault"))
test_file = vault_path / "Needs_Action" / "TEST-NEW-TASK.md"

print("=" * 60)
print("Testing Watcher Skills on Test File")
print("=" * 60)
print()

# Initialize services
file_service = FileService(vault_path)
logger = LoggerService(vault_path)

# Test analyze_whatsapp skill
print(f"Testing analyze_whatsapp skill on: {test_file.name}")
analyze_skill = AnalyzeWhatsAppSkill(file_service, logger)

try:
    result = analyze_skill.execute(str(test_file))

    if result.is_success():
        print(f"  [OK] Analysis completed ({result.duration_ms}ms)")
        print(f"  Priority: {result.data.get('priority', 'N/A')}")
        print(f"  Approval Required: {result.data.get('approval_required', 'N/A')}")
    else:
        print(f"  [FAIL] Status: {result.status.value}")
        if result.error:
            print(f"  Error: {result.error}")
except Exception as e:
    print(f"  [ERROR] {str(e)}")

print()
print("=" * 60)
print("Test Complete!")
print("=" * 60)
