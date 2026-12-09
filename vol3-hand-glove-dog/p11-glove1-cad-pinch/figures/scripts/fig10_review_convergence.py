"""Blind-review scores and finding counts by round, glove1 cad-docs R1-R11 (tk2026p11).

Figure: figures/fig_review_round_convergence_cad_r1_r11.{pdf,png,json}, 6.5 in wide.

Reads the frozen, anonymised score table figures/data/council_scores_r1_r11_clean.csv
(reviewers A, B, C), checks every row against the frozen audit extract
figures/data/council_scores_glove1_cad_docs.tsv (rows matched through the source line
recorded in council_scores_freeze.json) and against the appendix table
(sections/09_appendix.tex:80-90), then writes figures/data/fig10_series.json, the figure
and its sidecar.

Only the round, repo, slice, sha, score, verdict and finding-count columns of the TSV are
read; no reviewer identity is read, stored or printed.

Run from the paper folder:  python3 -B figures/scripts/fig10_review_convergence.py
"""
import sys

sys.dont_write_bytecode = True

import csv  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p11common as pc  # noqa: E402

tk = pc.tk

STEM = "fig_review_round_convergence_cad_r1_r11"
W_IN, H_IN = 6.5, 3.3

CSV_PATH = pc.DATADIR / "council_scores_r1_r11_clean.csv"
TSV_PATH = pc.DATADIR / "council_scores_glove1_cad_docs.tsv"
FREEZE_PATH = pc.DATADIR / "council_scores_freeze.json"
APPENDIX = pc.PAPERDIR / "sections" / "09_appendix.tex"
CASE_STUDY = pc.PAPERDIR / "sections" / "05_case_study_elbow_revisions.tex"
OUT_JSON = pc.DATADIR / "fig10_series.json"

LETTERS = ("A", "B", "C")
ROUNDS = tuple(range(1, 12))

# The values the brief and the appendix table state; the script fails if the data differ.
EXPECTED_SCORES = {
    1: (None, None, 6), 2: (7, 8, 8), 3: (8, 7, 7), 4: (8, 8, 6), 5: (7, 6, 6), 6: (9, 9, 6),
    7: (7, 7, 6), 8: (8, 8, 7), 9: (9, 9, 8), 10: (8, 9, 9), 11: (8, 7, 9),
}
EXPECTED_SUMS = {  # (critical, major) summed over the reviewers of a round
    1: (2, 2), 2: (0, 4), 3: (0, 5), 4: (1, 2), 5: (3, 5), 6: (1, 2),
    7: (1, 6), 8: (0, 3), 9: (0, 1), 10: (0, 1), 11: (0, 1),
}
TABLE_FIRST_LINE = 80          # sections/09_appendix.tex: R1 row; R11 is line 90
CAPTION_LINE = 64              # sections/09_appendix.tex: figure caption
R11_CASE_LINE = 84             # sections/05_case_study_elbow_revisions.tex: R11 row
HIGHLIGHT = {  # round: (label drawn in that round's column, caption wording it must match)
    10: ("unstepped\ncorner\nwitness", "unstepped corner witness"),
    11: ("boundary\nwitnesses", "boundary witnesses"),
}

# TSV columns that may be read (0-based). Columns 4 and 11 are never read.
TSV_COLS = {"round": 0, "repo": 1, "slice": 2, "sha": 3, "score": 5, "verdict": 6,
            "critical": 7, "major": 8, "minor": 9, "improvement": 10}
COUNT_KEYS = ("critical", "major", "minor", "improvement")

# Display: colour, marker and horizontal offset (round units) per reviewer letter.
SERIES = {"A": ("cobalt", "o", -0.16), "B": ("mauve", "s", 0.0), "C": ("green", "^", 0.16)}
BAND = (9.5, 11.5)
XLIM = (0.45, 11.5)


def line_of(path, lineno, *needles):
    """Paper-relative 'file:line' after checking that every needle is on that line."""
    lines = Path(path).read_text(encoding="utf-8").split("\n")
    text = lines[lineno - 1]
    for needle in needles:
        if needle not in text:
            raise SystemExit("%s:%d does not contain %r" % (pc.rel(path), lineno, needle))
    return "%s:%d" % (pc.rel(path), lineno)


def read_freeze():
    rec = json.loads(FREEZE_PATH.read_text(encoding="utf-8"))
    keys = ("source", "source_sha256_at_freeze", "source_bytes", "source_nul_bytes",
            "rows_glove1_cad_docs", "rows_r1_r11", "source_lines")
    return {k: rec[k] for k in keys}


def read_tsv(freeze):
    raw = TSV_PATH.read_bytes()
    nul = raw.count(b"\x00")
    lines = raw.replace(b"\x00", b"").decode("utf-8").split("\n")
    header = lines[0].split("\t")
    for name, col in TSV_COLS.items():
        if header[col] != name:
            raise SystemExit("TSV header column %d is %r, expected %r" % (col, header[col], name))
    rows = [ln for ln in lines[1:] if ln.strip()]
    if len(rows) != freeze["rows_glove1_cad_docs"] or len(rows) != len(freeze["source_lines"]):
        raise SystemExit("TSV has %d data rows, freeze says %d" % (len(rows), freeze["rows_glove1_cad_docs"]))
    by_source = {}
    for k, ln in enumerate(rows):
        fields = ln.split("\t")
        by_source[freeze["source_lines"][k]] = (k + 2, {n: fields[c] for n, c in TSV_COLS.items()})
    return by_source, nul, len(raw)


def read_csv(tsv_by_source):
    raw = CSV_PATH.read_bytes()
    nul = raw.count(b"\x00")
    text = raw.replace(b"\x00", b"").decode("utf-8")
    reader = csv.DictReader(text.splitlines())
    want = ["round", "reviewer", "commit", "score", "verdict", "critical", "major", "minor",
            "improvement", "source_line"]
    if reader.fieldnames != want:
        raise SystemExit("CSV header is %r" % (reader.fieldnames,))
    rows = []
    for i, row in enumerate(reader):
        csv_line = i + 2
        src = int(row["source_line"])
        if src not in tsv_by_source:
            raise SystemExit("CSV line %d: source line %d is not in the frozen extract" % (csv_line, src))
        tsv_line, t = tsv_by_source[src]
        checks = [(row["round"], t["round"]), (row["commit"], t["sha"]), (row["score"], t["score"]),
                  (row["verdict"], t["verdict"])] + [(row[k], t[k]) for k in COUNT_KEYS]
        if any(a != b for a, b in checks) or t["repo"] != "glove1" or t["slice"] != "cad-docs":
            raise SystemExit("CSV line %d disagrees with TSV line %d" % (csv_line, tsv_line))
        rows.append({
            "round": int(row["round"]), "letter": row["reviewer"], "commit": row["commit"],
            "score": int(row["score"]), "verdict": row["verdict"],
            **{k: int(row[k]) for k in COUNT_KEYS},
            "csv_line": csv_line, "tsv_line": tsv_line, "source_line": src,
        })
    return rows, nul, len(raw)


TABLE_RE = re.compile(r"^R(\d+) & \\texttt\{([0-9a-f]{7})\} & (.+?) / (.+?) / (.+?) & (\d+) / (\d+) &")


def read_table():
    lines = APPENDIX.read_text(encoding="utf-8").split("\n")
    out = {}
    for lineno in range(TABLE_FIRST_LINE, TABLE_FIRST_LINE + len(ROUNDS)):
        m = TABLE_RE.match(lines[lineno - 1])
        if not m:
            raise SystemExit("sections/09_appendix.tex:%d is not a score-table row" % lineno)
        scores = tuple(None if s.strip() == "---" else int(s) for s in m.group(3, 4, 5))
        out[int(m.group(1))] = {"commit": m.group(2), "scores": scores,
                                "sums": (int(m.group(6)), int(m.group(7))), "line": lineno}
    return out


def build(freeze, rows, table, nul):
    csv_rel, tsv_rel, app_rel = pc.rel(CSV_PATH), pc.rel(TSV_PATH), pc.rel(APPENDIX)
    if len(rows) != freeze["rows_r1_r11"]:
        raise SystemExit("CSV has %d rows, freeze says %d" % (len(rows), freeze["rows_r1_r11"]))
    seen = set()
    rounds = []
    for r in ROUNDS:
        rr = [row for row in rows if row["round"] == r]
        commits = {row["commit"] for row in rr}
        if len(commits) != 1:
            raise SystemExit("round %d has commits %r" % (r, commits))
        commit = commits.pop()
        reviews = {}
        for row in rr:
            key = (r, row["letter"])
            if key in seen or row["letter"] not in LETTERS:
                raise SystemExit("duplicate or unknown reviewer letter in round %d" % r)
            seen.add(key)
            reviews[row["letter"]] = {
                "score": row["score"], "verdict": row["verdict"],
                **{k: row[k] for k in COUNT_KEYS},
                "provenance": ["%s:%d" % (csv_rel, row["csv_line"]), "%s:%d" % (tsv_rel, row["tsv_line"]),
                               "council_scores.tsv:%d (audit snapshot)" % row["source_line"]],
            }
        scores = tuple(reviews[x]["score"] if x in reviews else None for x in LETTERS)
        crit = sum(v["critical"] for v in reviews.values())
        major = sum(v["major"] for v in reviews.values())
        if scores != EXPECTED_SCORES[r] or (crit, major) != EXPECTED_SUMS[r]:
            raise SystemExit("round %d: data %r %r differ from the expected values" % (r, scores, (crit, major)))
        t = table[r]
        if t["commit"] != commit or t["scores"] != scores or t["sums"] != (crit, major):
            raise SystemExit("round %d disagrees with %s:%d" % (r, app_rel, t["line"]))
        sum_prov = ["%s:%d" % (csv_rel, rv["csv_line"]) for rv in rows if rv["round"] == r]
        sum_prov.append("%s:%d" % (app_rel, t["line"]))
        rec = {
            "round": r, "label": "R%d" % r, "commit": commit,
            "commit_provenance": ["%s:%d" % (csv_rel, rr[0]["csv_line"]), "%s:%d" % (app_rel, t["line"])],
            "reviews": {x: reviews[x] for x in LETTERS if x in reviews},
            "critical_sum": crit, "major_sum": major, "sum_provenance": sum_prov,
            "highlight": None,
        }
        if r in HIGHLIGHT:
            rec["highlight"] = {"text": HIGHLIGHT[r][1],
                                "provenance": line_of(APPENDIX, CAPTION_LINE, HIGHLIGHT[r][1])}
        if r == 11:
            rec["also_stated"] = [line_of(CASE_STUDY, R11_CASE_LINE, "8 / 7 / 9 (0C / 1M")]
        rounds.append(rec)
    if len(seen) != len(rows):
        raise SystemExit("not every CSV row was used")
    caption = line_of(APPENDIX, CAPTION_LINE, "after stripping NUL bytes", "anonymized as A, B, and C")
    series = {x: [rec["reviews"][x]["score"] if x in rec["reviews"] else None for rec in rounds] for x in LETTERS}
    return {
        "figure": STEM,
        "paper": pc.PAPER,
        "what": "per-reviewer blind-review scores (0-10) and summed critical and major findings, "
                "glove1 cad-docs rounds R1-R11; reviewers anonymised as A, B and C",
        "sources": {
            "scores": {"path": csv_rel, "sha256": pc.sha256(CSV_PATH), "nul_bytes": nul["csv"]},
            "audit_extract": {"path": tsv_rel, "sha256": pc.sha256(TSV_PATH), "nul_bytes": nul["tsv"],
                              "columns_read": sorted(TSV_COLS, key=TSV_COLS.get)},
            "freeze": {"path": pc.rel(FREEZE_PATH), "sha256": pc.sha256(FREEZE_PATH),
                       "source": freeze["source"], "source_sha256_at_freeze": freeze["source_sha256_at_freeze"],
                       "source_bytes": freeze["source_bytes"], "source_nul_bytes": freeze["source_nul_bytes"]},
            "table": "%s:%d-%d" % (app_rel, TABLE_FIRST_LINE, TABLE_FIRST_LINE + len(ROUNDS) - 1),
            "caption": caption,
        },
        "checks": {
            "csv_rows": len(rows),
            "rows_matched_to_audit_extract": len(rows),
            "rounds_matched_to_table": len(ROUNDS),
            "nul_bytes": {"scores_csv": nul["csv"], "audit_extract_tsv": nul["tsv"],
                          "audit_source_at_freeze": freeze["source_nul_bytes"]},
        },
        "rounds": rounds,
        "series": {
            "round": list(ROUNDS),
            "label": ["R%d" % r for r in ROUNDS],
            "commit": [rec["commit"] for rec in rounds],
            **{"score_%s" % x: series[x] for x in LETTERS},
            "critical_sum": [rec["critical_sum"] for rec in rounds],
            "major_sum": [rec["major_sum"] for rec in rounds],
        },
        "display": {
            "score_offset_round_units": {x: SERIES[x][2] for x in LETTERS},
            "band_rounds": [10, 11],
            "score_axis": [4.5, 10.0],
            "count_axis": [0, 9],
        },
    }


def plot(data):
    pc.style()
    import matplotlib.pyplot as plt  # noqa: F401
    from matplotlib.ticker import FixedLocator

    fig = pc.figure(W_IN, H_IN)
    fig.set_layout_engine("none")
    left, right, bottom, h_b, gap, h_a = 0.56, 0.12, 0.62, 0.86, 0.27, 1.34

    def box(x, y, w, h):
        return [x / W_IN, y / H_IN, w / W_IN, h / H_IN]

    width = W_IN - left - right
    axb = fig.add_axes(box(left, bottom, width, h_b))
    axa = fig.add_axes(box(left, bottom + h_b + gap, width, h_a), sharex=axb)
    s = data["series"]
    rounds = s["round"]

    for ax in (axa, axb):
        ax.axvspan(*BAND, facecolor=pc.GRID, edgecolor=pc.GRID, linewidth=0.0, zorder=0)
    axb.set_xlim(*XLIM)
    axb.xaxis.set_major_locator(FixedLocator(rounds))
    axb.set_xticklabels(["%s\n%s" % (lab, c) for lab, c in zip(s["label"], s["commit"])],
                        linespacing=1.15)
    axa.tick_params(axis="x", labelbottom=False)

    # (a) scores per reviewer
    lines = []
    for x in LETTERS:
        name, marker, dx = SERIES[x]
        col = pc.PAL[name]
        xs = [r + dx for r, v in zip(rounds, s["score_%s" % x]) if v is not None]
        ys = [v for v in s["score_%s" % x] if v is not None]
        (ln,) = axa.plot(xs, ys, color=col, linestyle=tk.linestyle_for(name),
                         linewidth=tk.LINE_WIDTHS_PT["data"], marker=marker, markersize=4.0,
                         markerfacecolor=col, markeredgecolor=col, markeredgewidth=0.6,
                         clip_on=False, zorder=3)
        lines.append(ln)
    axa.set_ylim(4.5, 10.0)
    axa.yaxis.set_major_locator(FixedLocator([5, 6, 7, 8, 9, 10]))
    axa.set_ylabel("score (of 10)")

    fs = tk.FONT_SIZES_PT["tick"]
    for r, (shown, _) in HIGHLIGHT.items():  # one short label per highlighted round, on the band floor
        axa.annotate(shown, xy=(r, 4.5), xycoords="data", xytext=(0, 3), textcoords="offset points",
                     ha="center", va="bottom", fontsize=fs, color=pc.INK, linespacing=1.1,
                     annotation_clip=False)

    # (b) stacked findings: major (light, bottom), critical (dark, top)
    crit, major = s["critical_sum"], s["major_sum"]
    axb.bar(rounds, major, width=0.5, color=pc.HAIR, edgecolor=pc.SLATEDEEP, linewidth=0.5, zorder=2)
    cr = [(r, c, m) for r, c, m in zip(rounds, crit, major) if c > 0]
    axb.bar([r for r, _, _ in cr], [c for _, c, _ in cr], bottom=[m for _, _, m in cr], width=0.5,
            color=pc.SLATEDEEP, edgecolor=pc.SLATEDEEP, linewidth=0.5, zorder=2)
    axb.set_ylim(0, 9)
    axb.yaxis.set_major_locator(FixedLocator([0, 2, 4, 6, 8]))
    axb.set_ylabel("findings (count)")
    axb.set_xlabel("review round and glove1 commit")
    r7 = rounds.index(7)
    axb.text(7.33, major[r7] + crit[r7] / 2.0, "critical", ha="left", va="center", fontsize=fs, color=pc.INK)
    axb.text(7.33, 4.5, "major", ha="left", va="center", fontsize=fs, color=pc.INK)

    fig.align_ylabels([axa, axb])
    tk.tk_panel_label(axa, "a")
    tk.tk_panel_label(axb, "b")
    tk.direct_label_lines(axa, lines, list(LETTERS))
    return fig


def main():
    freeze = read_freeze()
    tsv_by_source, tsv_nul, _ = read_tsv(freeze)
    rows, csv_nul, _ = read_csv(tsv_by_source)
    table = read_table()
    data = build(freeze, rows, table, {"csv": csv_nul, "tsv": tsv_nul})
    data_rel = pc.dump_json(OUT_JSON, data)

    fig = plot(data)
    for a_ in fig.axes:  # axes background patches have a 'none' edge, which writes /CA 0
        a_.patch.set_visible(False)
    outputs = pc.save(fig, STEM)
    s = data["series"]
    numbers = {
        "scores_A_B_C": {lab: [s["score_%s" % x][i] for x in LETTERS] for i, lab in enumerate(s["label"])},
        "critical_major_sums": {lab: [s["critical_sum"][i], s["major_sum"][i]] for i, lab in enumerate(s["label"])},
        "commits": dict(zip(s["label"], s["commit"])),
        "rows": len(rows),
        "nul_bytes": data["checks"]["nul_bytes"],
    }
    notes = [
        "Scores and finding counts are the %d R1-R11 rows of %s. Before plotting, every row is matched to the "
        "frozen audit extract %s through its recorded source line, and every round is matched to %s."
        % (len(rows), pc.rel(CSV_PATH), pc.rel(TSV_PATH), data["sources"]["table"]),
        "The caption (%s) says the values are recomputed after stripping NUL bytes. The frozen audit snapshot had "
        "0 NUL bytes (council_scores_freeze.json, source_nul_bytes) and both frozen extracts have 0, so stripping "
        "changes nothing." % data["sources"]["caption"],
        "Reviewers are anonymised as A, B and C. No reviewer identity and no letter key is written to the figure, "
        "this sidecar or the data file. R1 had one reviewer (C); A and B start at R2.",
        "Panel a: markers are offset by -0.16 (A), 0 (B) and +0.16 (C) round units so that equal scores stay "
        "visible; the offset is display only. Straight connectors join one reviewer's rounds to guide the eye; "
        "they are not a trend or a model.",
        "Panel a shows 4.5-10 of the 0-10 score scale; no R1-R11 score is below 6. Every verdict is NEEDS_WORK.",
        "The grey band marks R10 (f1538f1, unstepped corner witness) and R11 (3239eae, boundary witnesses), "
        "wording from %s." % data["sources"]["caption"],
        "Panel b stacks, per round, the summed major findings (light, bottom) and critical findings (dark, top) "
        "over that round's reviewers. Minor findings and improvements are in the data file but not plotted.",
        "The second tick-label row is the short glove1 commit reviewed in that round (scores CSV, appendix table).",
    ]
    pc.write_sidecar(STEM, __file__, width_in=W_IN, height_in=H_IN, dpi=300,
                     data=[OUT_JSON, CSV_PATH, TSV_PATH, FREEZE_PATH],
                     sources=[data["sources"]["table"], data["sources"]["caption"]],
                     numbers=numbers, notes=notes,
                     extra={"data_file": data_rel})
    print("wrote", data_rel, *outputs, "figures/%s.json" % STEM)


if __name__ == "__main__":
    main()
