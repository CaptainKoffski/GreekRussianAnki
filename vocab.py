#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.13"
# dependencies = ["genanki==0.13.1", "anki==26.8.1"]
# ///
"""Greek -> Russian vocabulary master list -> Anki deck.

    ./vocab.py merge batch.csv --tag keg-a1-47   # append new lemmas to vocab.csv
    ./vocab.py build                             # vocab.csv -> vocab.apkg
    ./vocab.py selfcheck                         # assert merge still behaves

uv reads the header above and builds the environment on first run.

The Greek column is the note identity (Anki GUID). Read the README before
editing it -- editing a Greek lemma orphans the existing card.
"""
import argparse
import csv
import pathlib

HERE = pathlib.Path(__file__).parent
MASTER = HERE / "vocab.csv"
HEADER = ["Greek", "Russian", "Tags"]

DECK_NAME = "Greek"
MODEL_ID = 1607392319  # fixed: re-import must map onto the same notetype
DECK_ID = 2059400110   # fixed: re-import must map onto the same deck


def read(path):
    """Rows as [greek, russian, tags], header and blank lines dropped."""
    with open(path, encoding="utf-8") as f:
        rows = list(csv.reader(f))
    if rows and rows[0] == HEADER:
        del rows[0]
    return [r for r in rows if r and r[0].strip()]


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)


def merge(batch_path, tag, master=MASTER):
    """Append rows from batch whose Greek lemma is not already known.

    Returns (added, skipped) as lists of Greek lemmas. Skipped rows are left
    entirely alone -- an already-known word keeps its original translation and
    tags, so re-running a batch never rewrites curated text.
    """
    master = pathlib.Path(master)
    rows = read(master) if master.exists() else []
    known = {r[0] for r in rows}
    added, skipped = [], []
    for greek, russian, *rest in read(batch_path):
        if greek in known:
            skipped.append(greek)
            continue
        known.add(greek)
        existing = (rest[0] if rest else "").split()
        tags = " ".join(dict.fromkeys(existing + [tag]))  # dedupe, keep order
        rows.append([greek, russian, tags])
        added.append(greek)
    write(master, rows)
    return added, skipped


def build(out=None):
    import genanki

    rows = read(MASTER)
    model = genanki.Model(
        MODEL_ID,
        "Basic (Greek)",
        fields=[{"name": "Front"}, {"name": "Back"}],
        templates=[{
            "name": "Card 1",
            "qfmt": "{{Front}}",
            "afmt": '{{FrontSide}}<hr id="answer">{{Back}}',
        }],
    )
    deck = genanki.Deck(DECK_ID, DECK_NAME)
    for greek, russian, *rest in rows:
        deck.add_note(genanki.Note(
            model=model,
            fields=[greek, russian],
            tags=(rest[0] if rest else "").split(),
            guid=genanki.guid_for(greek),  # stable -> re-import updates in place
        ))
    out = pathlib.Path(out) if out else HERE / "vocab.apkg"
    genanki.Package(deck).write_to_file(out)
    return len(rows), out


def selfcheck():
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        m, b = pathlib.Path(d) / "m.csv", pathlib.Path(d) / "b.csv"
        write(m, [["το σπίτι", "дом", "A1 keg-a1-47"]])
        write(b, [["το σπίτι", "домик", ""],      # known -> must not overwrite
                  ["η θάλασσα", "море", ""],      # new
                  ["η θάλασσα", "море", ""]])     # dupe inside the batch

        added, skipped = merge(b, "keg-a1-48", m)
        assert added == ["η θάλασσα"], added
        assert skipped == ["το σπίτι", "η θάλασσα"], skipped

        again = merge(b, "keg-a1-48", m)
        assert again[0] == [], f"merge not idempotent: {again[0]}"

        rows = read(m)
        assert len(rows) == 2, rows
        assert rows[0] == ["το σπίτι", "дом", "A1 keg-a1-47"], rows[0]
        assert rows[1] == ["η θάλασσα", "море", "keg-a1-48"], rows[1]
        assert all(c.strip() for r in rows for c in r[:2]), rows
    print("selfcheck ok")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("merge", help="append a batch CSV to the master list")
    m.add_argument("batch")
    m.add_argument("--tag", required=True, help="source tag, e.g. keg-a1-47")

    sub.add_parser("build", help="master list -> vocab.apkg")
    sub.add_parser("selfcheck", help="run the assertions")

    a = p.parse_args()
    if a.cmd == "merge":
        added, skipped = merge(a.batch, a.tag)
        print(f"added {len(added)}, skipped {len(skipped)} (already known)")
        for g in skipped:
            print(f"  skip {g}")
    elif a.cmd == "build":
        n, out = build()
        print(f"wrote {n} notes to {out}")
    else:
        selfcheck()
