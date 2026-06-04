<h1 align="center">📚 book-to-skill_Hermes</h1>

<p align="center">
  <strong>Turn technical books, document folders, or source collections into Hermes Agent skills — ready to study, reference, and use from Hermes CLI, Telegram, or project profiles.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Hermes_Agent-Skill-blueviolet?style=for-the-badge" alt="Hermes Agent Skill">
  <img src="https://img.shields.io/badge/PDF%20%E2%80%A2%20EPUB%20%E2%80%A2%20DOCX%20%E2%80%A2%20MD%20%E2%80%A2%20HTML%20%E2%80%A2%20RTF%20%E2%80%A2%20MOBI-supported-green?style=for-the-badge" alt="Formats supported">
  <img src="https://img.shields.io/badge/fork-Hermes%20adaptation-orange?style=for-the-badge" alt="Hermes adaptation">
  <img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="MIT License">
</p>

---

## Why

A technical book or internal document is useful only if the agent can reuse it at the right moment without loading the whole source into every conversation.

`book-to-skill_Hermes` converts documents into **Hermes-native skills**:

- `SKILL.md` carries the core mental models and navigation index.
- `references/chapters/` carries chapter-level synthesized knowledge loaded on demand.
- `references/glossary.md`, `references/patterns.md`, and `references/cheatsheet.md` carry supporting reference material.

The goal is not a book report. The goal is a reusable operating toolkit for Hermes.

---

## What it generates

Running the skill workflow on `your-book.pdf` or a folder/glob creates a Hermes skill under `${HERMES_HOME:-~/.hermes}/skills/<slug>/` by default:

| File | Purpose | Size target |
|------|---------|-------------|
| `SKILL.md` | Core mental models + chapter/topic index | ~4,000 tokens |
| `references/chapters/ch01-*.md` … | One synthesized file per chapter/major section | ~1,000 tokens each |
| `references/glossary.md` | Key terms, alphabetically sorted with chapter refs | ~1,500 tokens |
| `references/patterns.md` | Techniques, algorithms, design patterns | ~2,000 tokens |
| `references/cheatsheet.md` | Decision tables and quick-reference rules | ~1,000 tokens |

Reference files are loaded on demand with Hermes skill/file tooling instead of being injected into every session up front.

---

## Usage in Hermes

Install this repository as a Hermes skill, then either ask Hermes to use `book-to-hermes-skill` or run the deterministic helper directly.

### Agent workflow

```text
Use book-to-hermes-skill on ~/books/designing-data-intensive-apps.pdf with slug designing-data-intensive-apps
```

### Deterministic runner

```bash
python scripts/generate_hermes_skill.py ~/books/book.md \
  --slug book-reference \
  --output-root ~/.hermes/skills \
  --yes
```

The runner creates the Hermes layout, extraction metadata, and starter reference files. The generated notes are intentionally conservative seeds; review them before treating them as final knowledge.

Examples:

```text
Use book-to-hermes-skill on ~/papers/paper1.pdf ~/notes/export.txt with slug unified-research
Use book-to-hermes-skill on ~/workspace/project-docs/ with slug project-knowledge
Use book-to-hermes-skill on "~/books/*.epub" with slug my-library
Update the existing Hermes skill project-knowledge with ~/articles/new-paper.pdf
```

After creation, load/use the generated skill by name in Hermes. For detailed chapter content, Hermes should read `references/chapters/chNN-*.md` before answering.

---

## Install

### Default Hermes profile

```bash
git clone https://github.com/Mediatros/book-to-skill_Hermes.git \
  ~/.hermes/skills/book-to-hermes-skill
```

### Specific Hermes profile

```bash
git clone https://github.com/Mediatros/book-to-skill_Hermes.git \
  ~/.hermes/profiles/<profile>/skills/book-to-hermes-skill
```

Then start a new Hermes session or reset the current gateway/CLI session so the skill loader sees it.

---

## Requirements

The extractor tries tools in order per format and uses the first available. Plain text, Markdown, reStructuredText, and AsciiDoc need no extra dependency.

### PDF

| Book type | Tool | Install | Speed |
|-----------|------|---------|-------|
| Text-heavy prose | `pdftotext` / poppler | `sudo apt install poppler-utils` | fast |
| Text-heavy fallback | `PyPDF2` | `pip3 install PyPDF2` | fast |
| Text-heavy fallback | `pdfminer.six` | `pip3 install pdfminer.six` | fast |
| Technical content | `docling` | `pip3 install docling` | slower, structure-aware |

### Other formats

| Format | Tool | Install |
|--------|------|---------|
| EPUB | `ebooklib` + `beautifulsoup4` | `pip3 install ebooklib beautifulsoup4` |
| DOCX | `python-docx` | `pip3 install python-docx` |
| HTML | `beautifulsoup4` | `pip3 install beautifulsoup4` |
| RTF | `striprtf` | `pip3 install striprtf` |
| MOBI / AZW / AZW3 | Calibre `ebook-convert` | https://calibre-ebook.com/download |

---

## How it works

```text
PDF / EPUB / DOCX / MD / HTML / TXT / RTF / MOBI
     │
     ▼
Choose extraction mode: technical or text-heavy
     │
     ├── technical → Docling when available
     └── text      → pdftotext / parser fallback
     │
     ▼
scripts/extract.py
     │
     ├── ${HERMES_BOOK_SKILL_WORKDIR:-/tmp/book_to_hermes_skill}/full_text.txt
     └── ${HERMES_BOOK_SKILL_WORKDIR:-/tmp/book_to_hermes_skill}/metadata.json
               │
               ▼
scripts/generate_hermes_skill.py creates a deterministic Hermes skeleton
               │
               ▼
Hermes writes a generated skill:
  ${HERMES_HOME:-~/.hermes}/skills/<slug>/
               │
               ├── SKILL.md
               └── references/
                   ├── chapters/
                   ├── glossary.md
                   ├── patterns.md
                   └── cheatsheet.md
```

---

## Repository structure

```text
book-to-skill_Hermes/
├── SKILL.md                    # Hermes-native conversion workflow
├── scripts/
│   ├── extract.py              # Extraction entrypoint
│   ├── generate_hermes_skill.py # Deterministic Hermes skeleton runner
│   └── extractor/              # Format-specific extraction package
├── tests/
│   ├── test_extractor.py
│   └── test_hermes_generation.py
├── .github/workflows/test.yml
└── README.md
```

---

## Safety notes

- Do not commit generated skills from copyrighted or confidential sources to public repositories.
- Prefer concise summaries and operational patterns over verbatim extracts.
- The extractor does not install Python packages by default; use `--install-missing yes` only in a controlled environment or venv.
- Temporary extraction output uses `HERMES_BOOK_SKILL_WORKDIR` when provided; the runner creates a private `/tmp/book_to_hermes_*` workdir by default.

---

## Lineage

This is a Hermes adaptation fork of:

- Upstream: https://github.com/virgiliojr94/book-to-skill
- Fork: https://github.com/Mediatros/book-to-skill_Hermes

Core concept and extractor lineage remain from the upstream MIT-licensed project. This fork changes the agent target and generated skill layout for Hermes Agent.

---

## License

MIT — see `LICENSE.md`.
