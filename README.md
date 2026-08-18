# Greek -> Russian Anki vocabulary

Vocabulary mined from Greek exam papers (KEG certification booklets), one
master list, built into a single Anki deck.

`vocab.csv` is the source of truth. Everything else is derived or input:
the PDFs and their page images are copyrighted and gitignored, and
`vocab.apkg` is rebuilt from the CSV on demand.

## Layout

| Path | What |
|---|---|
| `vocab.csv` | Master list: `Greek,Russian,Tags`. The only file worth versioning. |
| `vocab.py` | `merge` a batch into the master, `build` the master into an `.apkg`. |
| `.claude/skills/pdf-vocab/` | The pipeline for turning a new PDF into a batch. |
| `vocab.apkg` | Derived, gitignored. |

## Setup

`brew install uv`. There is no venv to create: `vocab.py` carries its
dependencies in a PEP 723 header and its shebang is `uv run --script`, so uv
builds and caches the environment on first run.

Recorded versions: uv 0.9.18, `genanki==0.13.1`, `anki==26.8.1` (pinned in
the script header, needs Python >=3.13), poppler's `pdfimages`/`pdftotext`
for page extraction (Homebrew).

## Use

```bash
./vocab.py merge batch.csv --tag keg-a1-48   # add a paper
./vocab.py build                             # -> vocab.apkg
./vocab.py selfcheck                         # assertions
open -a Anki vocab.apkg
```

To process a new PDF, ask Claude in this directory -- the `pdf-vocab` skill
covers OCR through import.

## Metadata lives in tags, not filenames

One deck, `Greek`. Level and source are tags, so `tag:A1`, `tag:keg-a1-47`, or
`tag:A1 -tag:keg-a1-47` all work as filtered-deck searches without ever
splitting the file or the deck.

## The one rule

**The Greek column is the card's identity.** Anki GUIDs are derived from it
(`guid_for(greek)`), which is what lets a rebuild update your existing cards
instead of duplicating them and wiping their review history.

- Editing **Russian** or **Tags**: safe, re-import updates in place.
- Editing **Greek**: creates a new card and orphans the old one. To fix a Greek
  typo, delete the row, add a corrected one, and delete the orphan in Anki.
