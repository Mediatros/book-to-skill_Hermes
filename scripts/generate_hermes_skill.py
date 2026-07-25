#!/usr/bin/env python3
"""Generate a deterministic Hermes skill skeleton from extraction output."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTER_HEADING = re.compile(
    r"(?m)^#{1,6}\s+"
    r"(?:Chapter|Chapitre|Kapitel|Cap[ií]tulo|Capitolo|Hoofdstuk)\s+"
    r"(?:\d+|[IVXLCDM]+)[^\n]*\n",
    re.IGNORECASE,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a Hermes Agent skill from supported documents."
    )
    parser.add_argument("inputs", nargs="+")
    parser.add_argument("--slug", required=True)
    parser.add_argument("--output-root", default=None)
    parser.add_argument("--workdir", default=None)
    parser.add_argument("--mode", choices=["technical", "text"], default="text")
    parser.add_argument(
        "--install-missing",
        choices=["yes", "no", "ask"],
        default="no",
        help="Dependency installation policy; default: no",
    )
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", args.slug):
        parser.error("slug must contain lowercase letters, digits, and hyphens only")
    return args


def yaml_string(value: str) -> str:
    """Return a JSON-quoted string, which is also a safe YAML scalar."""
    return json.dumps(value, ensure_ascii=False)


def publish_stage(stage: Path, target: Path) -> None:
    """Publish a staged directory and restore the old target if replacement fails."""
    backup = Path(
        tempfile.mkdtemp(prefix=f".{target.name}.backup.", dir=target.parent)
    )
    backup.rmdir()
    had_target = target.exists() or target.is_symlink()

    if had_target:
        target.replace(backup)
    try:
        stage.replace(target)
    except Exception:
        if had_target and backup.exists():
            backup.replace(target)
        raise
    else:
        if backup.exists():
            if backup.is_dir() and not backup.is_symlink():
                shutil.rmtree(backup)
            else:
                backup.unlink()


def build_stage(stage: Path, slug: str, text: str, metadata: dict) -> None:
    references = stage / "references"
    chapters_dir = references / "chapters"
    chapters_dir.mkdir(parents=True)

    parts = [part.strip() for part in CHAPTER_HEADING.split(text) if part.strip()]
    if not parts:
        parts = [text.strip()]
    for index, part in enumerate(parts, start=1):
        (chapters_dir / f"chapter-{index:02d}.md").write_text(
            part + "\n", encoding="utf-8"
        )

    filename = str(metadata.get("filename", "source documents"))
    description = yaml_string(
        f"Hermes Agent knowledge skill generated from {filename}."
    )
    source_label = yaml_string(filename)
    skill = (
        "---\n"
        f"name: {slug}\n"
        f"description: {description}\n"
        "version: 1.0.0\n"
        "author: Hermes Agent generated from book-to-hermes-skill\n"
        "license: Source-dependent; generated notes for personal/internal use\n"
        "metadata:\n"
        "  hermes:\n"
        "    source: book-to-hermes-skill\n"
        "    tags: [book, knowledge-base]\n"
        "---\n\n"
        f"# {slug}\n\n"
        "Generated Hermes Agent knowledge base. Read the relevant file under "
        "`references/chapters/` before answering.\n\n"
        "## Sources\n\n"
        f"- {source_label}\n"
    )
    (stage / "SKILL.md").write_text(skill, encoding="utf-8")

    supporting_files = {
        "glossary.md": "# Glossary\n\nReview and expand from the source.\n",
        "patterns.md": "# Patterns\n\nReview and expand from the source.\n",
        "cheatsheet.md": "# Cheatsheet\n\nReview and expand from the source.\n",
    }
    for name, body in supporting_files.items():
        (references / name).write_text(body, encoding="utf-8")

    manifest = {
        "skill_name": slug,
        "sources": metadata.get("sources", []),
    }
    (references / "source-manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    hermes_home = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
    output_root = Path(args.output_root) if args.output_root else hermes_home / "skills"
    output_root.mkdir(parents=True, exist_ok=True)
    target = output_root / args.slug

    if (target.exists() or target.is_symlink()) and not args.yes:
        print(
            f"ERROR: output skill already exists: {target}; use --yes to overwrite",
            file=sys.stderr,
        )
        return 2

    workdir = (
        Path(args.workdir)
        if args.workdir
        else Path(tempfile.mkdtemp(prefix="book_to_hermes_"))
    )
    owned_workdir = args.workdir is None

    try:
        workdir.mkdir(parents=True, exist_ok=True)
        os.chmod(workdir, 0o700)
        environment = os.environ.copy()
        environment["HERMES_BOOK_SKILL_WORKDIR"] = str(workdir)
        command = [
            sys.executable,
            str(ROOT / "scripts" / "extract.py"),
            *args.inputs,
            "--mode",
            args.mode,
            "--install-missing",
            args.install_missing,
        ]
        extraction = subprocess.run(command, cwd=ROOT, env=environment, text=True)
        if extraction.returncode != 0:
            return extraction.returncode

        text = (workdir / "full_text.txt").read_text(encoding="utf-8")
        metadata = json.loads(
            (workdir / "metadata.json").read_text(encoding="utf-8")
        )
        stage = Path(tempfile.mkdtemp(prefix=f".{args.slug}.stage.", dir=output_root))
        try:
            build_stage(stage, args.slug, text, metadata)
            scan = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "scan_generated_skill.py"),
                    str(stage),
                ],
                cwd=ROOT,
                text=True,
            )
            if scan.returncode != 0:
                return 1
            publish_stage(stage, target)
            print(f"Generated Hermes skill: {target}")
            return 0
        finally:
            if stage.exists():
                shutil.rmtree(stage, ignore_errors=True)
    finally:
        if owned_workdir:
            shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
