# book-to-hermes-skill

Hermes Agent fork of [`virgiliojr94/book-to-skill`](https://github.com/virgiliojr94/book-to-skill), synced to upstream commit `92b248f`. This fork keeps upstream extraction and adaptive chapter workflow while making the output Hermes-native: `SKILL.md` plus `references/` files, loaded on demand with `skill_view`.

## Purpose

Convert supported books and documents into actionable Hermes skills: frameworks, principles, techniques, anti-patterns, chapter references, glossary, patterns, and cheatsheet. It extracts structure rather than producing a book report.

## Install / use

Install this skill under the active Hermes skills root (normally `${HERMES_HOME:-$HOME/.hermes}/skills/book-to-hermes-skill`). No Claude Code, Amp, or Copilot path is assumed by this fork.

Extract sources with installation disabled by default:

```bash
python3 scripts/extract.py SOURCE --mode text --install-missing no
```

Generate a deterministic Hermes layout after explicit review:

```bash
python3 scripts/generate_hermes_skill.py SOURCE \
  --slug my-book-skill \
  --output-root "${HERMES_HOME:-$HOME/.hermes}/skills" \
  --install-missing no --yes
```

`--install-missing yes` is permitted only with explicit user approval in a controlled environment or virtualenv. It is never the default.

## Runtime usage

Load the master skill with Hermes `skill_view(name='book-to-hermes-skill')`. Load detailed content explicitly, for example:

```text
skill_view(name='my-book-skill', file_path='references/chapters/chapter-01.md')
```

Generated output belongs under Hermes skill roots and uses `references/chapters/`, `references/glossary.md`, `references/patterns.md`, and `references/cheatsheet.md`.

## Security and atomic publication

The generator creates work directories with mode `0700`, stages output privately under the output root, scans staged Markdown recursively before publication, rejects symlinked reference trees/files, and publishes with replacement/rollback behavior. The scanner is advisory: findings must be reviewed before loading or publishing.

## Lineage

Fork: [`Mediatros/book-to-skill_Hermes`](https://github.com/Mediatros/book-to-skill_Hermes). Upstream: [`virgiliojr94/book-to-skill`](https://github.com/virgiliojr94/book-to-skill). This repository is the Hermes Agent adaptation maintained by Mediatros; it does not claim upstream authorship.
