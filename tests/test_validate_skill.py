import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = REPO_ROOT / "tools" / "validate_skill.py"


def test_validator_defaults_to_hermes_lens(tmp_path):
    skill = tmp_path / "SKILL.md"
    skill.write_text(
        """---
name: sample-hermes-skill
description: Use when validating a Hermes Agent skill.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [test]
---

# Sample

A valid Hermes Agent skill.
""",
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(VALIDATOR), str(skill)],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "[Hermes Agent]" in result.stdout
    assert "not a recognized Hermes Agent key" not in result.stdout


def test_hermes_lens_does_not_require_foreign_tool_names(tmp_path):
    skill = tmp_path / "SKILL.md"
    skill.write_text(
        """---
name: shell-workflow
description: Use when running a bounded Hermes shell workflow.
allowed-tools: terminal read_file
---

# Workflow

```bash
python3 --version
```
""",
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(VALIDATOR), "--lens", "hermes", str(skill)],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
