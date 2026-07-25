---
hide:
  - navigation
  - toc
---

# book-to-hermes-skill

Hermes Agent fork maintained by **Mediatros**, synchronized with [`virgiliojr94/book-to-skill`](https://github.com/virgiliojr94/book-to-skill).

Convert books and documents into Hermes-native, on-demand skills: `SKILL.md`, `references/chapters/`, glossary, patterns, cheatsheet, and source manifest. The goal is reusable frameworks and decision rules—not a book report.

[Get started](guide.md){ .md-button .md-button--primary }
[Skill reference](skill-reference.md){ .md-button }
[Hermes fork](https://github.com/Mediatros/book-to-skill_Hermes){ .md-button }

---

## Why this Hermes fork

- **Hermes-native layout:** generated knowledge lives under `references/` and is loaded with `skill_view`.
- **Multi-format local extraction:** PDF, EPUB, DOCX, HTML, Markdown, RTF, MOBI/AZW via optional Calibre.
- **Fail-closed generation:** private work directory, staged output, recursive security scan, then atomic publication.
- **No automatic dependencies:** optional packages are not installed unless `--install-missing yes` is explicitly supplied.
- **Traceable lineage:** upstream algorithms and security improvements are preserved; Hermes-specific changes are identified in this fork.

## Install in Hermes Agent

```bash
git clone https://github.com/Mediatros/book-to-skill_Hermes.git \
  "${HERMES_HOME:-$HOME/.hermes}/skills/book-to-hermes-skill"
```

Start a new Hermes session or use `/reset` so the skill loader refreshes.

## Deterministic generator

```bash
python3 scripts/generate_hermes_skill.py /path/to/book.pdf \
  --slug my-book \
  --output-root "${HERMES_HOME:-$HOME/.hermes}/skills"
```

The richer conversion workflow remains defined in `SKILL.md`; the deterministic generator provides a secure skeleton and extraction path.
