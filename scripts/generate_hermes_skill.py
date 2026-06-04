#!/usr/bin/env python3
"""Generate a minimal Hermes skill layout from extracted document text."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
EXTRACT_SCRIPT = SCRIPTS_DIR / "extract.py"


class GenerationError(RuntimeError):
    """Raised when generation cannot proceed safely."""


def slugify_skill_name(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    slug = re.sub(r"-+", "-", slug)
    if not slug:
        raise GenerationError("Skill slug cannot be empty")
    return slug[:64].rstrip("-")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a minimal Hermes skill skeleton from documents.",
    )
    parser.add_argument("sources", nargs="+", help="Document file, folder, or glob input(s)")
    parser.add_argument("--slug", required=True, help="Hermes skill name/slug to create")
    parser.add_argument(
        "--output-root",
        default=str(Path.home() / ".hermes" / "skills"),
        help="Skills root directory; default: ~/.hermes/skills",
    )
    parser.add_argument(
        "--workdir",
        default=None,
        help="Extraction workdir; default: private temp dir under /tmp",
    )
    parser.add_argument("--mode", choices=["text", "technical"], default="text")
    parser.add_argument(
        "--install-missing",
        choices=["no", "ask", "yes"],
        default="no",
        help="Dependency install behavior for extract.py; default: no",
    )
    parser.add_argument("--yes", action="store_true", help="Overwrite existing output skill directory")
    parser.add_argument("--keep-workdir", action="store_true", help="Keep extraction workdir after generation")
    return parser.parse_args(argv)


def run_extract(args: argparse.Namespace, workdir: Path) -> dict:
    env = os.environ.copy()
    env["HERMES_BOOK_SKILL_WORKDIR"] = str(workdir)
    env["HERMES_BOOK_SKILL_INSTALL_MISSING"] = args.install_missing
    cmd = [
        sys.executable,
        str(EXTRACT_SCRIPT),
        *args.sources,
        "--mode",
        args.mode,
        "--install-missing",
        args.install_missing,
    ]
    result = subprocess.run(cmd, text=True, capture_output=True, env=env, cwd=SCRIPTS_DIR.parent)
    if result.returncode != 0:
        raise GenerationError(result.stderr.strip() or result.stdout.strip() or "extract.py failed")
    meta_path = workdir / "metadata.json"
    text_path = workdir / "full_text.txt"
    if not meta_path.exists() or not text_path.exists():
        raise GenerationError("Extraction finished but metadata/full_text output is missing")
    return json.loads(meta_path.read_text(encoding="utf-8"))


def safe_excerpt(text: str, limit: int = 900) -> str:
    cleaned = re.sub(r"\n{3,}", "\n\n", text.strip())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[:limit].rsplit(" ", 1)[0] + "…"


def split_chapters(text: str, max_chapters: int = 8) -> list[tuple[str, str]]:
    headings = list(re.finditer(r"(?m)^#{1,3}\s+(.+)$", text))
    if not headings:
        return [("source-overview", text)]
    chapters = []
    for idx, match in enumerate(headings[:max_chapters]):
        start = match.start()
        end = headings[idx + 1].start() if idx + 1 < len(headings) else len(text)
        title = match.group(1).strip()
        body = text[start:end].strip()
        chapters.append((title, body))
    return chapters or [("source-overview", text)]


def yaml_escape(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def write_skill(skill_dir: Path, slug: str, metadata: dict, full_text: str) -> None:
    references = skill_dir / "references"
    chapters_dir = references / "chapters"
    chapters_dir.mkdir(parents=True, exist_ok=True)

    title = metadata.get("filename", slug)
    description = f"Hermes skill generated from {title}; use it as a source-grounded operational reference."
    description = description[:1024]

    skill_md = f"""---
name: {slug}
description: {yaml_escape(description)}
version: 0.1.0
author: book-to-hermes-skill
license: Source-dependent; keep generated content private unless redistribution rights are clear.
metadata:
  hermes:
    tags: [generated, book, reference]
    source: book-to-hermes-skill
---

# {slug}

## Purpose

Use this skill when the user asks about the source material summarized in `references/`.

## Operating rules

1. Load `references/source-manifest.json` first to understand provenance.
2. Use `references/chapters/` for source-grounded context.
3. Use `references/glossary.md`, `references/patterns.md`, and `references/cheatsheet.md` for quick recall.
4. Do not claim facts that are not supported by the references.
5. Do not reproduce long verbatim passages from copyrighted or confidential sources.

## Reference map

- `references/source-manifest.json` — extraction metadata and source list.
- `references/chapters/` — chapter/section notes.
- `references/glossary.md` — terms to complete during review.
- `references/patterns.md` — reusable patterns to complete during review.
- `references/cheatsheet.md` — short operational summary.
"""
    (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")

    for idx, (title, body) in enumerate(split_chapters(full_text), start=1):
        chapter_slug = slugify_skill_name(title) or f"chapter-{idx:02d}"
        chapter_file = chapters_dir / f"chapter-{idx:02d}.md"
        chapter_file.write_text(
            f"# {title}\n\n"
            "## Extracted summary seed\n\n"
            f"{safe_excerpt(body)}\n\n"
            "## Review notes\n\n"
            "- TODO: Replace this seed with a concise source-grounded summary.\n",
            encoding="utf-8",
        )

    (references / "glossary.md").write_text(
        "# Glossary\n\n- TODO: Add important terms from the source with short definitions.\n",
        encoding="utf-8",
    )
    (references / "patterns.md").write_text(
        "# Patterns\n\n- TODO: Add reusable frameworks, methods, or procedures from the source.\n",
        encoding="utf-8",
    )
    (references / "cheatsheet.md").write_text(
        f"# Cheatsheet\n\n- Source words: {metadata.get('words', 0)}\n"
        f"- Estimated tokens: {metadata.get('estimated_tokens_human', metadata.get('estimated_tokens', 0))}\n"
        f"- ToC detected: {'yes' if metadata.get('has_toc') else 'no'}\n"
        f"- Chapters detected: {metadata.get('chapters_detected', 0)}\n",
        encoding="utf-8",
    )

    manifest = {
        "skill_name": slug,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generator": "book-to-hermes-skill",
        "metadata": {k: v for k, v in metadata.items() if k != "sources"},
        "sources": metadata.get("sources", []),
    }
    (references / "source-manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    slug = slugify_skill_name(args.slug)
    output_root = Path(args.output_root).expanduser().resolve()
    skill_dir = output_root / slug

    if skill_dir.exists() and not args.yes:
        print(f"ERROR: output skill already exists: {skill_dir}", file=sys.stderr)
        return 2

    created_temp = False
    workdir = Path(args.workdir).expanduser().resolve() if args.workdir else Path(
        tempfile.mkdtemp(prefix="book_to_hermes_")
    )
    if not args.workdir:
        created_temp = True
    workdir.mkdir(parents=True, exist_ok=True)
    workdir.chmod(0o700)

    try:
        metadata = run_extract(args, workdir)
        full_text = (workdir / "full_text.txt").read_text(encoding="utf-8")
        if skill_dir.exists():
            shutil.rmtree(skill_dir)
        skill_dir.mkdir(parents=True, exist_ok=False)
        write_skill(skill_dir, slug, metadata, full_text)
        print(f"Hermes skill generated: {skill_dir}")
        print(f"Manifest: {skill_dir / 'references' / 'source-manifest.json'}")
        if args.keep_workdir or not created_temp:
            print(f"Workdir: {workdir}")
        return 0
    except GenerationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        if created_temp and not args.keep_workdir:
            shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
