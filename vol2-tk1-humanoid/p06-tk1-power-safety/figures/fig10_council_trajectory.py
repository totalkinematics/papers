"""fig10: longitudinal audit score trajectory for the tk1 power, BOM, and docs track (iterations 1-22).

Data: figures/data/council_tk1_power_bom_docs_r01_r22.tsv (64 scores across iterations 1-22,
runs A, B, and C, vendored inside this paper repository for archival self-containment).
Drawn at house text width (4.6 in) as three stacked small-multiple strips sharing a uniform
iteration axis, paired with a hairline-separated docstring claim strip below.
"""

import csv
import os

import numpy as np

import _p06_common as c

W, H = 4.6, 3.92
PB = "lowlevel/powerboard.py"
TSV_REL = "figures/data/council_tk1_power_bom_docs_r01_r22.tsv"
REP = "council-r%d-tk1-power-bom-docs-%s.md"

META = {
    "stem": "fig10_council_trajectory",
    "width": "text",
    "height_in": H,
    "design_height_in": 3.45,
    "height_note": "three stacked small-multiple strips plus docstring claim strip at 4.6 in "
                   "house text width",
    "tex": "sections/13_appendices.tex:120-126 (figure, width=\\linewidth; caption :123-124)",
    "sources": [TSV_REL, REP % (22, "{opus,carbon,neon}"),
                REP % (21, "{carbon,neon}"), REP % (3, "{opus,carbon,neon}"), REP % (10, "opus"),
                PB + "@eaddb6e", PB + "@14990fa5"],
    "provenance": [
        ("audit scores iter. 1-22, Runs A-C", "64 scores; iter. 1 Runs A and B have no score",
         "reviewer-gate", TSV_REL),
        ("iter. 10 Run A", "9/10 (source row verified against report)", "reviewer-gate",
         REP % (10, "opus") + ":62"),
        ("iter. 3, all three runs", "10/10 across all three runs", "reviewer-gate",
         REP % (3, "opus") + ":46-47; " + REP % (3, "carbon") + ":23-24; "
         + REP % (3, "neon") + ":36-37"),
        ("iter. 21 Run B", "10/10 at @eaddb6e", "reviewer-gate", REP % (21, "carbon") + ":26-27"),
        ("iter. 21 Run C probe (F6)", "39/200 seeds with blind 80.0 A -> 20.0 A overwrite",
         "reviewer-probe", REP % (21, "neon") + ":65"),
        ("H5 (@eaddb6e skip)", "major finding replaced at 14990fa5", "reviewer-probe",
         REP % (21, "neon") + ":31-32"),
        ("iter. 22 scores", "9 / 8 / 8 across Runs A, B, C", "reviewer-gate",
         REP % (22, "opus") + ":42-43; " + REP % (22, "carbon") + ":20-21; "
         + REP % (22, "neon") + ":21-22"),
        ("@eaddb6e docstring claim", "'always caught'", "docstring", PB + ":2208-2213@eaddb6e"),
        ("@eaddb6e claim replaced", "phrase absent at 14990fa5", "author-check", PB + "@14990fa5"),
        ("14990fa5 docstring claims", "'can never lose obligations', 'never clobber'", "docstring",
         PB + ":1552-1553, :2230-2235"),
        ("O1 [T,F] open probes", "F9, F10, F11; open at 14990fa5", "reviewer-probe",
         REP % (22, "opus") + ":55-56; " + REP % (22, "carbon") + ":26-27; "
         + REP % (22, "neon") + ":27-28"),
    ],
    "flags": [
        "Three stacked small-multiple strips at 4.6 in house text width; reads vendored TSV "
        + TSV_REL + ".",
        "Excludes post-pin iterations (> 22) and separate blind re-audit slice.",
    ],
}


def load_rounds():
    """Read vendored TSV and return list of (iter, sha, score_A, score_B, score_C)."""
    path = os.path.join(c.HERE, "data", "council_tk1_power_bom_docs_r01_r22.tsv")
    if not os.path.isfile(path):
        raise c.P06FigureError("fig10: missing vendored TSV %s" % path)
    by_iter = {}
    n_rows = 0
    with open(path, newline="", encoding="utf-8") as fh:
        rdr = csv.DictReader(fh, delimiter="\t")
        for row in rdr:
            it = int(row["iteration"])
            sha = row["sha"]
            run = row["run"]
            sc = int(row["score"])
            rec = by_iter.setdefault(it, {"sha": sha, "A": None, "B": None, "C": None})
            rec[run] = sc
            n_rows += 1
    if n_rows != 64 or sorted(by_iter) != list(range(1, 23)):
        raise c.P06FigureError("fig10: expected 64 rows across iterations 1-22, got %d" % n_rows)
    out = [(it, by_iter[it]["sha"], by_iter[it]["A"], by_iter[it]["B"], by_iter[it]["C"])
           for it in range(1, 23)]
    return out, "loaded %d scores from %s" % (n_rows, TSV_REL)


def main():
    rounds_data, note = load_rounds()
    fig, base = c.canvas("text", H)

    AX_X, AX_W = 0.50, 3.98
    X0, X1 = 0.35, 22.65
    Y0, Y1 = 4.5, 10.6
    SH, SG = 0.56, 0.20
    # Strip bottom y-positions (top-to-bottom: Run A, Run B, Run C).
    strip_y = (2.82, 2.06, 1.30)
    top_y = strip_y[0] + SH

    def xin(r):
        return AX_X + (r - X0) / (X1 - X0) * AX_W

    # Continuous vertical highlight bands behind the three strips (and down into claim strip
    # for iterations 21 and 22).
    band_half = 0.36 * AX_W / (X1 - X0)
    for r, ybot in ((3, strip_y[2]), (21, 0.27), (22, 0.27)):
        c.rect(base, xin(r) - band_half, ybot, 2 * band_half, top_y - ybot,
               fc=c.blend(c.COBALT, 0.08), ec="none", lw=0, z=0.4)

    rounds = np.array([r[0] for r in rounds_data], dtype=float)
    runs = (
        ("Run A", 2, "-", "o", 3.6, c.INK),
        ("Run B", 3, (0, (4.0, 2.0)), "s", 3.3, c.COBALT),
        ("Run C", 4, (0, (1.2, 1.6)), "^", 4.0, c.AMBERDEEP),
    )
    xticks = [1, 4, 7, 10, 13, 16, 19, 22]

    for idx, ((label, col, ls, mk, ms, hue), y0) in enumerate(zip(runs, strip_y)):
        ax = c.axes_in(fig, AX_X, y0, AX_W, SH)
        ax.patch.set_facecolor("none")
        ax.set_xlim(X0, X1)
        ax.set_ylim(Y0, Y1)
        ax.axhline(10.0, color=c.GREEN, lw=0.8, ls=c.dash("green"), zorder=1)
        pts = [(r[0], r[col]) for r in rounds_data if r[col] is not None]
        xs = np.array([p[0] for p in pts], dtype=float)
        ys = np.array([p[1] for p in pts], dtype=float)
        ax.plot(xs, ys, color=hue, lw=c.LW_DATA, ls=ls, marker=mk, ms=ms,
                mfc=hue, mec=hue, mew=0.0, zorder=4, clip_on=False)
        ax.set_yticks([5, 8, 10])
        ax.set_xticks(xticks)
        ax.tick_params(axis="x", labelsize=c.FS_TICK, pad=2.0, labelbottom=(idx == 2))
        ax.tick_params(axis="y", labelsize=c.FS_TICK, pad=2.0)
        ax.grid(axis="y")
        # Bold per-strip identifier sits cleanly above the top spine (zero data overlap).
        c.txt(base, AX_X, y0 + SH + 0.035, label, size=c.FS_SMALL, weight="bold")
        if idx == 0:
            c.txt(base, 2.35, y0 + SH + 0.035, "10/10 ceiling (dashed)",
                  size=c.FS_SMALL, color=c.SLATEDEEP, ha="center")

    # Shared axis titles.
    y_mid = (strip_y[2] + top_y) / 2.0
    c.txt(base, 0.12, y_mid, "audit score (of 10)", size=c.FS_LABEL, rotation=90,
          ha="center", va="center")
    c.txt(base, AX_X + AX_W / 2.0, strip_y[2] - 0.30, "audit iteration", size=c.FS_LABEL,
          ha="center")

    # Non-overlapping key-iteration callouts above the top strip with clear leader lines.
    c.txt(base, xin(3) - 0.04, 3.76, "iter. 3 \u00b7 55b916e", size=c.FS_SMALL, weight="bold")
    c.txt(base, xin(3) - 0.04, 3.64, "all 3 runs at 10/10", size=c.FS_SMALL)
    c.line(base, [xin(3), xin(3)], [top_y + 0.02, 3.59], color=c.SLATEDEEP, lw=c.LW_LEADER)

    c.txt(base, 3.44, 3.76, "iter. 21 \u00b7 eaddb6e", size=c.FS_SMALL, weight="bold", ha="right")
    c.txt(base, 3.44, 3.64, "B 10/10; F6 39/200", size=c.FS_SMALL, ha="right")
    c.line(base, [3.22, 3.22, xin(21), xin(21)], [3.59, 3.515, 3.515, top_y + 0.02],
           color=c.SLATEDEEP, lw=c.LW_LEADER)

    c.txt(base, 4.52, 3.76, "iter. 22 \u00b7 14990fa5", size=c.FS_SMALL, weight="bold", ha="right")
    c.txt(base, 4.52, 3.64, "9 / 8 / 8; O1 open", size=c.FS_SMALL, ha="right")
    c.line(base, [xin(22), xin(22)], [top_y + 0.02, 3.59], color=c.SLATEDEEP, lw=c.LW_LEADER)

    # Hairline-separated docstring claim strip (no redundant in-figure title; explained in caption).
    x_strip = 0.08
    c.line(base, [x_strip, W - 0.08], [0.85, 0.85], color=c.HAIR, lw=c.LW_BOX)
    xr21, xr22 = xin(21), xin(22)
    rows = (
        (0.695, 0.580,
         "@eaddb6e: \u201calways caught\u201d (:2208\u20132213)",
         "falsified by F6; replaced at 14990fa5", xr21, c.SLATE),
        (0.425, 0.310,
         "14990fa5: \u201ccan never lose obligations\u201d (:1552\u20131553)",
         "falsified by O1 [T,F] probes (F9\u2013F11); open", xr22, c.MAUVE),
    )
    for ya, yb, claim, verdict, xm, col in rows:
        t = c.txt(base, x_strip, ya, claim)
        c.txt(base, x_strip, yb, verdict, color=c.SLATEDEEP)
        fig.canvas.draw()
        bb = t.get_window_extent(fig.canvas.get_renderer())
        x_end = bb.x1 / fig.dpi
        ymark = ya + 0.032
        c.line(base, [x_end + 0.05, xm - 0.06], [ymark, ymark], color=c.SLATE,
               lw=c.LW_LEADER, ls=(0, (1.0, 1.6)))
        c.finding(base, xm, ymark, color=col)
    c.arrow(base, [(xr21 + 0.06, 0.727), (xr22, 0.727), (xr22, 0.51)], color=c.SLATEDEEP,
            lw=c.LW_LEADER, head_pt=2.5)

    c.footer(base, x_strip, 0.08,
             "Scores reflect audit judgments across differing gate scopes; lines join iterations "
             "for readability.")
    c.save(fig, META["stem"], geometry=True)
    return note


if __name__ == "__main__":
    c.run_main(lambda: print(main()))
