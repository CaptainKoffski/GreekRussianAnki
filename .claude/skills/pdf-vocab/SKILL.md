---
name: pdf-vocab
description: Use when turning a Greek exam PDF (KEG papers, textbook scans) into Anki cards - extracts vocabulary from photographed pages by OCR, translates to Russian, merges into vocab.csv, and builds vocab.apkg. Triggers on "add this PDF to the deck", "extract words from", "new exam paper", "process this booklet".
---

# Greek PDF -> Anki vocabulary

Adds one PDF's worth of vocabulary to the master list. Greek -> Russian only;
to change the language pair, edit the translation conventions in step 4 and
`DECK_NAME` in `vocab.py`.

## Before you start

Pick the source tag now -- kebab-case, identifies the paper for the rest of
time, e.g. `keg-a1-47`. It goes on every card this run produces.

Ask the user for the CEFR level tag (`A1`, `A2`, ...) if the PDF doesn't say.
Do not guess it from difficulty.

## 1. Extract page images

These PDFs are photographs with no text layer. Confirm, then extract:

```bash
pdftotext "$PDF" - | head          # empty output => no text layer, OCR needed
pdfimages -j "$PDF" "$SCRATCH/pg"  # one JPEG per page
```

Everything goes in the scratchpad. Never copy the PDF or its images into the
repo -- they are copyrighted and `.gitignore`d for that reason.

## 2. OCR, twice, independently

Split the pages into batches of ~6 and dispatch agents to read them visually.
Then **do it a second time with fresh agents** that have not seen pass A's
output. Two independent passes are the point: OCR on photographed pages drops
words silently, and a single pass gives you no way to know what it missed.

Each agent returns the Greek words it can see on its pages, verbatim as
printed (inflected forms are fine here -- lemmatization happens in step 4).

## 3. Diff the two passes

Compare the two Greek word sets.

- In both passes -> accept.
- In one pass only -> re-read *just those pages* yourself and adjudicate. This
  is the recall check and the only step that reliably finds silent drops.

Report the disagreement count. A high one means the scan quality is poor and
the batch deserves a closer look before merging.

## 4. Lemmatize and translate

Do this centrally, in one pass over the whole word list, so conventions stay
consistent across batches:

- **Nouns:** nominative singular with the article -- `το σπίτι`, `η θάλασσα`,
  `οι διακοπές` (plural-only nouns stay plural).
- **Verbs:** 1st person singular present -- `διαβάζω`, `κολυμπάω`.
- **Adjectives:** masculine nominative singular -- `μοντέρνος`.
- **Include** proper names (people and places, transliterated: `Στέλλα` ->
  `Стелла`, `η Κρήτη` -> `Крит`) and exam-admin words (`ο υποψήφιος`,
  `ο εξεταστής`). They appear on the exam even when they look out of level.
- **Skip** articles, prepositions, pronouns, conjunctions, particles.
- **Russian glosses** are specific, not context-dependent. Where a word has two
  genuinely distinct senses, give both separated by a semicolon:
  `ο καιρός` -> `погода; время (долгое)`.

Write the result to a batch CSV in the scratchpad, `Greek,Russian,Tags` with
the level tag in column 3 (`A1`).

## 5. Merge and build

```bash
.venv/bin/python vocab.py merge "$SCRATCH/batch.csv" --tag keg-a1-47
.venv/bin/python vocab.py build
```

`merge` skips lemmas already in `vocab.csv` and prints what it skipped. Show
the user that count -- it is the honest answer to "how much new vocabulary did
this paper actually carry", and on a second paper from the same level it is
normally most of the batch.

Already-known words keep their existing translation and tags. If the new batch
has a better gloss for an existing word, edit `vocab.csv` by hand -- editing the
Russian column is always safe.

## 6. Verify on the real target, then import

Import into a **throwaway temp collection** and render sample cards. Never
verify against the user's live profile.

```python
from anki.collection import Collection
from anki.import_export_pb2 import ImportAnkiPackageRequest, ImportAnkiPackageOptions
col = Collection("/tmp/verify/collection.anki2")          # temp, discarded after
col.import_anki_package(ImportAnkiPackageRequest(
    package_path="vocab.apkg", options=ImportAnkiPackageOptions()))
# then: note count, tag counts, and card.render_output() on a few notes --
# check Greek diacritics, Cyrillic, semicolons and parentheses survive.
```

Only then hand it to the user's Anki:

```bash
open -a Anki vocab.apkg
```

## Gotchas

- **Never edit the Greek column of a shipped row.** It is the Anki GUID via
  `guid_for(greek)`. Changing it creates a new card and orphans the old one,
  losing its review history. Fix a Greek typo by deleting the row, adding a
  corrected one, and deleting the orphan in Anki by hand.
- The Russian and Tags columns are free to edit -- re-import updates in place.
- The master CSV has a header row. Anki's GUI CSV importer will not detect it
  and will create a junk `Greek/Russian` note. Import the `.apkg`, not the CSV.
- `merge` is idempotent. Re-running a batch is harmless.
