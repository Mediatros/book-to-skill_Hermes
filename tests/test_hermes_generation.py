import json
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"

sys.path.insert(0, str(REPO_ROOT))

from book_to_skill.config import output_dir_from_env

generator_spec = importlib.util.spec_from_file_location(
    "generate_hermes_skill",
    SCRIPTS_DIR / "generate_hermes_skill.py",
)
assert generator_spec is not None and generator_spec.loader is not None
generator = importlib.util.module_from_spec(generator_spec)
generator_spec.loader.exec_module(generator)


def test_hermes_workdir_env_alias_preferred(monkeypatch, tmp_path):
    hermes_dir = tmp_path / "hermes-workdir"
    legacy_dir = tmp_path / "legacy-workdir"
    monkeypatch.setenv("HERMES_BOOK_SKILL_WORKDIR", str(hermes_dir))
    monkeypatch.setenv("BOOK_SKILL_WORKDIR", str(legacy_dir))

    assert output_dir_from_env() == hermes_dir


def test_extract_help_is_successful_and_mentions_hermes():
    result = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "extract.py"), "--help"],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0
    assert "book-to-hermes-skill" in result.stdout
    assert "HERMES_BOOK_SKILL_WORKDIR" in result.stdout


def test_generate_hermes_skill_creates_valid_layout(tmp_path):
    source = tmp_path / "sample.md"
    source.write_text(
        "# Sample Guide\n\n"
        "## Chapter 1\n\n"
        "Use Hermes skills for reusable operational procedures.\n\n"
        "## Chapter 2\n\n"
        "Keep generated references concise and source-grounded.\n",
        encoding="utf-8",
    )
    output_root = tmp_path / "skills"
    workdir = tmp_path / "work"

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "generate_hermes_skill.py"),
            str(source),
            "--slug",
            "sample-guide",
            "--output-root",
            str(output_root),
            "--workdir",
            str(workdir),
            "--yes",
        ],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode == 0, result.stderr + result.stdout
    skill_dir = output_root / "sample-guide"
    skill_md = skill_dir / "SKILL.md"
    assert skill_md.exists()
    assert (skill_dir / "references" / "chapters" / "chapter-01.md").exists()
    assert (skill_dir / "references" / "glossary.md").exists()
    assert (skill_dir / "references" / "patterns.md").exists()
    assert (skill_dir / "references" / "cheatsheet.md").exists()
    assert (skill_dir / "references" / "source-manifest.json").exists()

    text = skill_md.read_text(encoding="utf-8")
    assert "~/.claude" not in text
    assert ".config/agents" not in text

    frontmatter = text.split("---", 2)[1]
    data = yaml.safe_load(frontmatter)
    assert data["name"] == "sample-guide"
    assert len(data["name"]) <= 64
    assert len(data["description"]) <= 1024
    assert data["metadata"]["hermes"]["source"] == "book-to-hermes-skill"

    manifest = json.loads((skill_dir / "references" / "source-manifest.json").read_text(encoding="utf-8"))
    assert manifest["skill_name"] == "sample-guide"
    assert manifest["sources"][0]["filename"] == "sample.md"


def test_generate_refuses_existing_skill_without_yes(tmp_path):
    source = tmp_path / "sample.txt"
    source.write_text("hello hermes", encoding="utf-8")
    output_root = tmp_path / "skills"
    existing = output_root / "sample"
    existing.mkdir(parents=True)
    (existing / "SKILL.md").write_text("existing", encoding="utf-8")

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "generate_hermes_skill.py"),
            str(source),
            "--slug",
            "sample",
            "--output-root",
            str(output_root),
        ],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
    )

    assert result.returncode != 0
    assert "already exists" in result.stderr


def test_supplied_workdir_is_private(tmp_path):
    source = tmp_path / "sample.txt"
    source.write_text("hello hermes", encoding="utf-8")
    workdir = tmp_path / "work"
    result = subprocess.run([
        sys.executable, str(SCRIPTS_DIR / "generate_hermes_skill.py"), str(source),
        "--slug", "private", "--output-root", str(tmp_path / "skills"),
        "--workdir", str(workdir), "--yes"], cwd=REPO_ROOT, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    assert workdir.stat().st_mode & 0o777 == 0o700


def test_untrusted_filename_is_safe_yaml_scalar(tmp_path):
    source = tmp_path / 'bad: "\nname: injected\n#.md'
    source.write_text("hello hermes", encoding="utf-8")
    result = subprocess.run([
        sys.executable, str(SCRIPTS_DIR / "generate_hermes_skill.py"), str(source),
        "--slug", "safe-name", "--output-root", str(tmp_path / "skills"), "--yes"],
        cwd=REPO_ROOT, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    data = yaml.safe_load((tmp_path / "skills/safe-name/SKILL.md").read_text().split("---", 2)[1])
    assert data["description"].startswith("Hermes Agent knowledge skill generated from")
    assert "injected" not in data


def test_failed_publish_restores_existing_target(tmp_path, monkeypatch):
    target = tmp_path / "atomic"
    target.mkdir()
    (target / "SKILL.md").write_text("OLD", encoding="utf-8")
    stage = tmp_path / ".atomic.stage"
    stage.mkdir()
    (stage / "SKILL.md").write_text("NEW", encoding="utf-8")

    original_replace = Path.replace

    def fail_stage_publish(path, destination):
        if path == stage:
            raise OSError("simulated publish failure")
        return original_replace(path, destination)

    monkeypatch.setattr(Path, "replace", fail_stage_publish)

    with pytest.raises(OSError, match="simulated publish failure"):
        generator.publish_stage(stage, target)

    assert (target / "SKILL.md").read_text(encoding="utf-8") == "OLD"
    assert (stage / "SKILL.md").read_text(encoding="utf-8") == "NEW"
