"""Freeze the glove1 cad-docs rows of the audit score table into figures/data/, pseudonymised.

    python3 -B figures/scripts/freeze_council_scores.py --seats A=<seat>,B=<seat>,C=<seat> \\
        [--snapshot-bytes N] <audit folder>/council_scores.tsv

<seat> is a seat_model value of the source table without its provider prefix. The mapping is
given on the command line only: no seat name is written anywhere under figures/. The freeze
JSON records the SHA-256 of the canonical mapping text "A=<seat>\\nB=<seat>\\nC=<seat>\\n", so
whoever holds the mapping can audit the anonymisation.

The audit table is append-only (later audit rounds add rows). --snapshot-bytes N reads only its
first N bytes, which reproduces an earlier snapshot exactly; the freeze JSON keeps that
snapshot's size and SHA-256.

Writes
  data/council_scores_glove1_cad_docs.tsv   header plus every glove1 cad-docs row of the source,
                                            in source order. Column 5 (seat_model) is replaced
                                            by the reviewer letter and renamed "reviewer"; the
                                            free-text note column is blanked because it names
                                            the seats. Every other column is byte-exact.
  data/council_scores_r1_r11_clean.csv      R1-R11 rows, NULs stripped, reviewers A, B, C
  data/council_scores_freeze.json           source digest, NUL count, source line numbers,
                                            mapping digest, redaction record
"""
import argparse
import csv
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p11common as pc  # noqa: E402

LETTERS = ("A", "B", "C")
SUBSET = pc.DATADIR / "council_scores_glove1_cad_docs.tsv"
CLEAN = pc.DATADIR / "council_scores_r1_r11_clean.csv"
FREEZE = pc.DATADIR / "council_scores_freeze.json"
SEAT_COL, NOTE_COL, NCOLS = 4, 11, 12
HEADER = ["round", "repo", "slice", "sha", "seat_model", "score", "verdict", "critical", "major",
          "minor", "improvement", "note"]
BYTE_EXACT = [h for i, h in enumerate(HEADER) if i not in (SEAT_COL, NOTE_COL)]


def parse_seats(text):
    pairs = [p.split("=", 1) for p in text.split(",")]
    seats = {k.strip(): v.strip() for k, v in pairs}
    if sorted(seats) != list(LETTERS) or len(set(seats.values())) != 3 or not all(seats.values()):
        raise SystemExit("--seats must map A, B and C to three distinct seat names")
    return seats


def mapping_digest(seats):
    return hashlib.sha256("".join("%s=%s\n" % (k, seats[k]) for k in LETTERS).encode("utf-8")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seats", required=True)
    ap.add_argument("--snapshot-bytes", type=int, default=None)
    ap.add_argument("source")
    a = ap.parse_args()
    seats = parse_seats(a.seats)
    letter_of = {v: k for k, v in seats.items()}

    raw = Path(a.source).read_bytes()
    if a.snapshot_bytes is not None:
        if a.snapshot_bytes > len(raw):
            raise SystemExit("the table is shorter than --snapshot-bytes")
        raw = raw[:a.snapshot_bytes]
    lines = raw.split(b"\n")
    hdr = lines[0].split(b"\t")
    if [f.replace(b"\x00", b"").decode("utf-8") for f in hdr] != HEADER:
        raise SystemExit("unexpected source header")
    out_lines = [b"\t".join(hdr[:SEAT_COL] + [b"reviewer"] + hdr[SEAT_COL + 1:])]
    rows = []
    for lineno, line in enumerate(lines[1:], start=2):
        fields = line.split(b"\t")
        cols = [f.replace(b"\x00", b"").decode("utf-8") for f in fields]
        if len(cols) < NCOLS or cols[1] != "glove1" or cols[2] != "cad-docs":
            continue
        letter = letter_of.get(cols[SEAT_COL].split("/")[-1])
        if letter is None:
            raise SystemExit("source line %d: seat outside the --seats mapping" % lineno)
        new = fields[:SEAT_COL] + [letter.encode("ascii")] + fields[SEAT_COL + 1:NOTE_COL] + [b""]
        out_lines.append(b"\t".join(new))
        rows.append((lineno, letter, cols))
    pc.DATADIR.mkdir(parents=True, exist_ok=True)
    SUBSET.write_bytes(b"\n".join(out_lines) + b"\n")

    with open(CLEAN, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["round", "reviewer", "commit", "score", "verdict", "critical", "major",
                    "minor", "improvement", "source_line"])
        for lineno, letter, c in sorted(rows, key=lambda r: (int(r[2][0]), r[1])):
            if int(c[0]) > 11:
                continue
            w.writerow([int(c[0]), letter, c[3], int(c[5]), c[6], int(c[7]), int(c[8]), int(c[9]),
                        int(c[10]), lineno])

    pc.dump_json(FREEZE, {
        "source": "audit folder 2026-12-07-tk-full-audit, file council_scores.tsv",
        "source_sha256_at_freeze": hashlib.sha256(raw).hexdigest(),
        "source_bytes": len(raw),
        "source_nul_bytes": raw.count(b"\x00"),
        "source_read": ("first %d bytes of the append-only table" % len(raw)) if a.snapshot_bytes else "whole table",
        "rows_glove1_cad_docs": len(rows),
        "rows_r1_r11": sum(1 for _, _, c in rows if int(c[0]) <= 11),
        "source_lines": [ln for ln, _, _ in rows],
        "reviewers": "A, B and C are the three fixed review seats of the whole record; seat names are withheld",
        "seat_mapping_sha256": mapping_digest(seats),
        "seat_mapping_canonical_form": "A=<seat>\\nB=<seat>\\nC=<seat>\\n (seat_model without its provider prefix)",
        "extract_redaction": {"seat_model": "replaced by the reviewer letter; column renamed reviewer",
                              "note": "blanked (the free-text findings name the seats)"},
        "extract_byte_exact_columns": BYTE_EXACT,
        "note": "The score table is appended by later audit rounds; this freeze is the snapshot the figure uses.",
        "outputs": [pc.rel(SUBSET), pc.rel(CLEAN)],
    })

    for p in (SUBSET, CLEAN, FREEZE):
        text = p.read_bytes().replace(b"\x00", b"").decode("utf-8")
        pc.check_no_paths(text, p.name)
        low = text.lower()
        for seat in seats.values():
            for part in {seat.lower()} | set(seat.lower().replace("_", "-").split("-")):
                if len(part) >= 4 and not part.isdigit() and part in low:
                    raise SystemExit("%s still names a seat" % p.name)
    print("froze %d rows (%d in R1-R11); source %d bytes, NUL bytes: %d" % (
        len(rows), sum(1 for _, _, c in rows if int(c[0]) <= 11), len(raw), raw.count(b"\x00")))


if __name__ == "__main__":
    main()
