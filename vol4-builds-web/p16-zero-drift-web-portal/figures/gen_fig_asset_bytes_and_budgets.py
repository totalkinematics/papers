"""fig_asset_bytes_and_budgets: committed archive sizes, raw versus gzipped.

Data: sections/04_zero_drift_mechanisms.tex:85-115 (tab:asset_inventory) and
:165-198 (tab:exporter_gates); caption at :123-128. Every subtotal, total and
percentage drawn here is recomputed from the per-archive bytes and asserted
against the value printed in the table.
"""
import math

import _common as C

STEM = "fig_asset_bytes_and_budgets"
WIDTH = "text"
TEX = {"file": "sections/04_zero_drift_mechanisms.tex", "lines": "157-162",
       "environment": "figure", "label": "fig:fig_asset_bytes_and_budgets"}
PROVENANCE = [
    "sections/04_zero_drift_mechanisms.tex:96-112 (tab:asset_inventory): raw and gzipped bytes of "
    "all nine archives, triangle and drawing-segment counts of the four geometry archives, and "
    "the subtotals/total (9,376,196 -> 2,256,172 B; 444,888 -> 258,204 B; 11,391,764 -> "
    "3,714,057 B, 67.4% saved).",
    "sections/04_zero_drift_mechanisms.tex:177, :181, :185, :190 and :195 (tab:exporter_gates): "
    "tk1 'no byte cap' (177); hand1 'no byte cap' (181); glove1 budget <= 150,000 tris and "
    "<= 1,500,000 B gzipped (185); dog1 <= 150,000 tris and <= 1.5 MB (190); scene <= 3,000,000 B "
    "(195).",
    "evidence/dossier.md:89-91: glove1 and dog1 payload budget gate (<= 150,000 tris, <= 1.5 MB); "
    "scene MAX_BYTES = 3 MB.",
]
DECISIONS = [
    "Cleveland dot plot on a log byte axis (open slate circle = raw payload, filled cobalt = "
    "committed gzip); bars would be misleading on a log scale.",
    "Byte budgets are vermilion dashed marks on the geometry rows they constrain, as in the "
    "caption; labels are ink. The triangle budget is a dagger note on the glove1/dog1 counts.",
    "Savings S = 1 - B_gz/B_raw is computed from the bytes and asserted against the table to 0.1%.",
    "A total row (all nine archives) closes the plot; the 75.9% geometry subtotal stays in the "
    "caption. Triangle and segment totals are not repeated in the total row because the table "
    "reports them for the four geometry archives only.",
]
INSPECTION = {
    "status": "confirmed",
    "rounds": 4,
    "notes": [
        "Round 1: connectors inherited the house dash cycle (forced solid); the 3,000,000 B label "
        "crossed the 1e7 grid line (knockout added); triangle/segment totals removed from the "
        "all-nine row (the table reports them for geometry only); bottom whitespace trimmed.",
        "Round 2: clean. Nine archive rows plus total, raw/gzipped direct labels, both budget "
        "marks on the rows they constrain, dagger on the glove1/dog1 triangle counts, no "
        "collisions, all text ink/slate.",
        "Round 3: re-rendered with the suite's unhinted text metrics (PDF-exact run spacing) "
        "and re-read at 300 dpi; layout unchanged and clean; layout QA 0 problems.",
        "Round 4 (final pass): re-read the 300 dpi PNG after the full suite run; clean. The PDF, "
        "rasterised by macOS Quick Look at the PNG's pixel width and aligned tile by tile (96 px "
        "tiles), differs from the PNG by at most 7.8/255 in mean grey level per tile: "
        "anti-aliasing only, no mark missing or moved.",
    ],
}

# name, raw B, gz B, S% (table), tris, segs ; tab:asset_inventory rows
MODELS = [
    ("tk1", 5_777_756, 1_486_600, 74.3, 436_708, 52_720),
    ("hand1", 2_265_648, 436_231, 80.7, 127_346, 20_780),
    ("glove1", 512_484, 115_601, 77.4, 33_610, 11_010),
    ("dog1", 820_308, 217_740, 73.5, 59_947, 11_318),
]
MOTIONS = [
    ("tk1", 79_380, 64_088, 19.3),
    ("hand1", 107_400, 30_514, 71.6),
    ("glove1", 193_920, 107_874, 44.4),
    ("dog1", 64_188, 55_728, 13.2),
]
SCENE = ("scene", 1_570_680, 1_199_681, 23.6)
TOTAL = (11_391_764, 3_714_057, 67.4)
TRI_BUDGET = 150_000                       # glove1, dog1
BYTE_BUDGET = {"glove1": 1_500_000, "dog1": 1_500_000, "scene": 3_000_000}


def saved(raw, gz):
    return 100.0 * (1.0 - gz / raw)


for row in MODELS + MOTIONS + [SCENE]:
    assert abs(round(saved(row[1], row[2]), 1) - row[3]) < 1e-9, row
assert sum(r[1] for r in MODELS) == 9_376_196 and sum(r[2] for r in MODELS) == 2_256_172
assert sum(r[1] for r in MOTIONS) == 444_888 and sum(r[2] for r in MOTIONS) == 258_204
assert round(saved(9_376_196, 2_256_172), 1) == 75.9
assert round(saved(444_888, 258_204), 1) == 42.0
assert sum(r[1] for r in MODELS + MOTIONS) + SCENE[1] == TOTAL[0]
assert sum(r[2] for r in MODELS + MOTIONS) + SCENE[2] == TOTAL[1]
assert round(saved(TOTAL[0], TOTAL[1]), 1) == TOTAL[2]
assert round(TOTAL[0] / TOTAL[1], 2) == 3.07
assert sum(r[4] for r in MODELS) == 657_611 and sum(r[5] for r in MODELS) == 95_828
assert all(r[4] <= TRI_BUDGET for r in MODELS if r[0] in ("glove1", "dog1"))
assert all(dict((r[0], r[2]) for r in MODELS)[k] <= BYTE_BUDGET[k] for k in ("glove1", "dog1"))
assert SCENE[2] <= BYTE_BUDGET["scene"]

# Geometry (inches)
FIG_H = 3.12
PL, PW = 0.54, 2.44              # plot left and width
XMIN, XMAX = 1e4, 2e7
PITCH = 0.163                    # row pitch
MS = 4.2                         # marker size (pt)
COL_SAVED, COL_TRIS, COL_SEGS = 3.38, 3.98, 4.54   # right edges of the value columns


def fx(v):
    return PL + PW * (math.log10(v) - math.log10(XMIN)) / (math.log10(XMAX) - math.log10(XMIN))


def fmt(n):
    return "{:,}".format(n).replace(",", "\u2009")


def main():
    fig = C.chart(WIDTH, FIG_H)
    ov = C.overlay(fig)

    # Vertical plan, top down.
    y = FIG_H - 0.15
    head1 = y                                     # group header baseline + column headers
    rows = []
    y -= 0.155
    for r in MODELS:
        rows.append(("model", r, y))
        y -= PITCH
    y -= 0.075
    head2 = y - 0.02
    y -= 0.165
    for r in MOTIONS:
        rows.append(("motion", r, y))
        y -= PITCH
    y -= 0.075
    head3 = y - 0.02
    y -= 0.165
    rows.append(("scene", SCENE, y))
    y_scene = y
    y -= PITCH + 0.07
    rule_y = y + PITCH / 2.0 + 0.012
    y_total = y - 0.02
    ax_bottom = y_total - 0.12
    ax_top = head1 - 0.06

    ax = C.axes_in(fig, PL, ax_bottom, PW, ax_top - ax_bottom)
    ax.set_xscale("log")
    ax.set_xlim(XMIN, XMAX)
    ax.set_ylim(ax_bottom, ax_top)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.grid(False)
    ax.grid(True, axis="x", which="major")
    ax.set_xticks([1e4, 1e5, 1e6, 1e7])
    ax.set_xticklabels(["10\u2074", "10\u2075", "10\u2076", "10\u2077"])
    ax.minorticks_on()
    ax.tick_params(axis="y", which="both", left=False)
    ax.set_xlabel("Archive size (bytes)")
    ax.patch.set_visible(False)

    cap = C.CAP * 7 * C.PT

    def row_label(y, text, st="ink"):
        C.put(ov, PL - 0.07, y - cap / 2.0, text, st, ha="right")

    def dumbbell(y, raw, gz):
        ax.plot([raw, gz], [y, y], color=C.HAIR, linewidth=1.8, linestyle="-",
                solid_capstyle="butt", zorder=2)
        ax.plot([raw], [y], linestyle="none", marker="o", markersize=MS,
                markerfacecolor=C.PAPER, markeredgecolor=C.SLATEDEEP, markeredgewidth=0.8,
                zorder=3)
        ax.plot([gz], [y], linestyle="none", marker="o", markersize=MS,
                markerfacecolor=C.COBALT, markeredgecolor=C.COBALT, markeredgewidth=0.8,
                zorder=4)
        for v in (raw, gz):
            h = (MS / 2.0 + 0.4) * C.PT
            C.obstacle(ov, fx(v) - h, y - h, 2 * h, 2 * h)

    # Group headers (with white knockout over decade gridlines) and column headers.
    ko = dict(boxstyle="square,pad=0.08", facecolor=C.PAPER, edgecolor="none")
    C.put_runs(ov, 0.06, head1, [("Robot geometry \u00b7 ", "head"), ("model.bin.gz", "codebold")], bbox=ko)
    C.put_runs(ov, 0.06, head2, [("Motion clips \u00b7 ", "head"), ("motion.bin.gz", "codebold")], bbox=ko)
    C.put_runs(ov, 0.06, head3, [("Recorded MCP scene \u00b7 ", "head"), ("scene.bin.gz", "codebold")], bbox=ko)
    C.put(ov, COL_SAVED, head1, "Saved", "head", ha="right")
    C.put(ov, COL_TRIS, head1, "Triangles", "head", ha="right")
    C.put(ov, COL_SEGS, head1, "Segments", "head", ha="right")

    for kind, r, y in rows:
        name, raw, gz = r[0], r[1], r[2]
        row_label(y, name, "codeink")
        dumbbell(y, raw, gz)
        C.put(ov, COL_SAVED, y - cap / 2.0, "%.1f\u2009%%" % saved(raw, gz), "body", ha="right")
        if kind == "model":
            C.put(ov, COL_TRIS, y - cap / 2.0, fmt(r[4]), "body", ha="right")
            if name in ("glove1", "dog1"):
                C.put(ov, COL_TRIS + 0.014, y - cap / 2.0, "\u2020", "body", ha="left")
            C.put(ov, COL_SEGS, y - cap / 2.0, fmt(r[5]), "body", ha="right")

    # Direct labels for the two encodings, on the first row.
    y0 = rows[0][2]
    C.put(ov, fx(MODELS[0][1]), y0 + 0.068, "raw", "ink", ha="center")
    C.put(ov, fx(MODELS[0][2]), y0 + 0.068, "gzipped", "ink", ha="center")

    # Total row.
    C.line(ov, [(0.06, rule_y), (COL_SEGS, rule_y)], color=C.HAIR, lw=0.5)
    C.put(ov, PL - 0.07, y_total - cap / 2.0, "All nine", "head", ha="right")
    dumbbell(y_total, TOTAL[0], TOTAL[1])
    C.put(ov, COL_SAVED, y_total - cap / 2.0, "%.1f\u2009%%" % saved(TOTAL[0], TOTAL[1]), "head",
          ha="right")

    # Byte budgets (vermilion dashed marks; ink labels).
    ys = {r[0]: y for k, r, y in rows if k == "model"}
    half = PITCH * 0.42

    def budget(x_b, y_hi, y_lo, lines):
        ax.plot([x_b, x_b], [y_hi + half, y_lo - half], color=C.VERMILION, linewidth=1.0,
                linestyle=(0, C.DASH["dashed"]), zorder=2.5, solid_capstyle="butt")
        C.obstacle(ov, fx(x_b) - 0.012, y_lo - half, 0.024, y_hi - y_lo + 2 * half)
        ym = (y_hi + y_lo) / 2.0
        lead = 1.22 * 7 * C.PT
        top = ym + (cap + lead) / 2.0
        # knockout: the label masks the faint decade grid line it crosses
        C.text_block(ov, fx(x_b) + 0.05, top, [(s, "ink") for s in lines], lead=1.22,
                     bbox=dict(boxstyle="square,pad=0.12", facecolor=C.PAPER,
                               edgecolor="none"))

    budget(BYTE_BUDGET["glove1"], ys["glove1"], ys["dog1"], ["1\u2009500\u2009000 B", "budget"])
    budget(BYTE_BUDGET["scene"], y_scene, y_scene, ["3\u2009000\u2009000 B", "budget"])

    C.put(ov, 0.06, 0.07, "\u2020 Exporter budget: at most 150\u2009000 triangles. "
          "Segments: B-Rep drawing-line segments.", "note")
    return C.save(fig, STEM)


if __name__ == "__main__":
    main()
    print(C.REPORTS)
