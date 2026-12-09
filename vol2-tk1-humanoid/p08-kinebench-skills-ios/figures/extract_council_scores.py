"""Extract the anonymized blind-review score trajectories used by fig_review_council_score_trajectory.

Reads the council score table (tab-separated; read-only), keeps the two P08 lanes of the tk1 repository,
maps the three raw reviewer seat identifiers to seats A, B and C (lexicographic order of the raw identifier),
and writes ``figures/data/council_scores_p08.json`` with only: lane, round, reviewed short SHA, seat letter,
score, verdict, critical and major counts, and which of two fixed gate phrases the row's note contains
("all 5 gates PASS" and "kinebench 21/21", in either word order). Raw seat identifiers and the free text of the
notes are never written.

Usage:
  python extract_council_scores.py --tsv <path to council_scores.tsv>   (or set P08_COUNCIL_TSV)
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "council_scores_p08.json"
LANES = {"sim-kinebench-ios": "kinebench", "control-skills": "skills"}
FIELDS = ["round", "repo", "slice", "sha", "seat_model", "score", "verdict", "critical", "major", "minor",
          "improvement", "note"]
# Fixed phrases the reviewers use to report the release gates; only the phrase names are stored, never the notes.
GATES = {
    "all_5_gates_pass": re.compile(r"\b[Aa]ll 5 gates PASS\b"),
    "kinebench_21_of_21": re.compile(r"\bkinebench 21/21\b|\b21/21 kinebench\b"),
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tsv", default=os.environ.get("P08_COUNCIL_TSV"))
    args = ap.parse_args(argv)
    if not args.tsv:
        ap.error("--tsv (or P08_COUNCIL_TSV) is required")
    raw = Path(args.tsv).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8")
    rows, skipped = [], 0
    reader = csv.reader(text.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE)
    header = next(reader)
    if header[: len(FIELDS)] != FIELDS:
        raise SystemExit("unexpected header: %r" % header)
    for rec in reader:
        if len(rec) < 10:
            skipped += 1
            continue
        d = dict(zip(FIELDS, rec))
        if d["repo"] != "tk1" or d["slice"] not in LANES:
            continue
        try:
            row = dict(lane=LANES[d["slice"]], round=int(d["round"]), sha=d["sha"].strip()[:7],
                       seat_model=d["seat_model"].strip(), score=int(d["score"]), verdict=d["verdict"].strip(),
                       critical=int(d["critical"]), major=int(d["major"]),
                       gates=[name for name, rx in GATES.items() if rx.search(d.get("note", ""))])
        except ValueError:
            skipped += 1
            continue
        rows.append(row)
    seats = sorted({r["seat_model"] for r in rows})
    if len(seats) != 3:
        raise SystemExit("expected three reviewer seats, found %d" % len(seats))
    letter = {s: "ABC"[i] for i, s in enumerate(seats)}
    out_rows, seen = [], set()
    for r in rows:
        key = (r["lane"], r["round"], letter[r["seat_model"]])
        if key in seen:
            raise SystemExit("duplicate score row for %r" % (key,))
        seen.add(key)
        out_rows.append(dict(lane=r["lane"], round=r["round"], sha=r["sha"], seat=key[2], score=r["score"],
                             verdict=r["verdict"], critical=r["critical"], major=r["major"], gates=r["gates"]))
    out_rows.sort(key=lambda r: (r["lane"], r["round"], r["seat"]))

    def get(lane, rnd, seat):
        return next(r for r in out_rows if r["lane"] == lane and r["round"] == rnd and r["seat"] == seat)

    # Anchors quoted in the manuscript (04_experiments.tex): fail loudly if the table disagrees.
    assert get("skills", 9, "A")["score"] == 4 and get("skills", 9, "A")["critical"] == 2
    assert get("kinebench", 7, "C")["verdict"] == "PASS_10"
    assert get("kinebench", 8, "B")["verdict"] == "PASS_10"
    assert get("kinebench", 20, "A")["sha"] == "a48b3d0"
    assert get("skills", 9, "A")["sha"] == "edfd7ab"
    # Section 4.2: all three seats report the release gates passing at a48b3d02 (seats B and C name 21/21 for
    # kinebench validate; seat A writes only "all 5 gates PASS").
    assert get("kinebench", 20, "A")["gates"] == ["all_5_gates_pass"]
    assert get("kinebench", 20, "B")["gates"] == ["all_5_gates_pass", "kinebench_21_of_21"]
    assert get("kinebench", 20, "C")["gates"] == ["all_5_gates_pass", "kinebench_21_of_21"]

    meta = dict(
        source="council_scores.tsv (blind-review score table of the 2026-12-07 audit; read-only)",
        source_sha256=digest,
        source_bytes=len(raw),
        rows_kept=len(out_rows),
        rows_skipped_malformed=skipped,
        seat_rule="seats A-C = lexicographic order of the raw reviewer identifiers (identifiers not stored)",
        gate_phrases={name: rx.pattern for name, rx in GATES.items()},
        lanes={v: k for k, v in LANES.items()},
        max_round={lane: max(r["round"] for r in out_rows if r["lane"] == lane) for lane in LANES.values()},
        rows=out_rows,
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print("kept %d rows (%d malformed skipped); max rounds %s; sha256 %s"
          % (len(out_rows), skipped, meta["max_round"], digest[:12]))


if __name__ == "__main__":
    main()
