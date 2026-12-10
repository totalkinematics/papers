"""Fig. 11: blind three-reviewer score trajectory across CAD review rounds R2 to R10.

Plots the score out of 10 that each anonymised reviewer seat gave in each round, read from
figures/data/fig11_scores.csv (rounds 2 to 10 of the council score table; rounds appended after
the paper are not in the file). Seats are dodged sideways so equal scores stay visible, and the
Round 10 points are hollow because those scores are provisional. The two rows of numbers along
the bottom are the major and critical findings of each round, summed over the three seats, from
the same file; they sit below the end of the score axis (range frame from 6 to 10, the span of
the scores) so they never read as scores. Scores are review judgements, not measurements.
"""
import sys

sys.dont_write_bytecode = True
import _common as C  # noqa: E402

import math  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")

import numpy as np  # noqa: E402
from matplotlib.ticker import FixedLocator, NullLocator  # noqa: E402

# (seat, palette colour, marker): Reviewer 1 is the reddish-purple triangle named in the caption.
SEATS = (("Reviewer 1", "mauve", "^"), ("Reviewer 2", "cobalt", "o"), ("Reviewer 3", "green", "s"))
DODGE = 0.18            # round units between neighbouring seats
PROVISIONAL = 10        # round whose scores are provisional (hollow markers)
MS = 4.4                # marker size (pt)
W, H = 6.5, 2.8         # figure (in)
LEFT, RIGHT, BOTTOM, TOP = 0.50, 1.30, 0.42, 0.08   # axes margins (in)
XLIM = (1.55, 10.45)
YLIM = (5.0, 10.3)
ROW_Y = {"major": 5.64, "critical": 5.28}


def load():
    rows = C.read_csv(C.DATA_DIR / "fig11_scores.csv")
    rounds = sorted({int(r["round"]) for r in rows})
    assert rounds == list(range(2, 11)), rounds
    seats = sorted({r["seat"] for r in rows})
    assert seats == [s for s, _, _ in SEATS], seats
    score = {(int(r["round"]), r["seat"]): int(r["score"]) for r in rows}
    assert len(score) == len(rows) == 3 * len(rounds)
    totals = {}
    for key in ("major", "critical"):
        totals[key] = {k: sum(int(r[key]) for r in rows if int(r["round"]) == k) for k in rounds}
    return rounds, score, totals


def callout(ax, text, xy, angle_deg, length_pt, shrink_pt, fontsize, colour):
    """Leader at a house angle from a marker edge to a label (no dot: the marker is the target)."""
    dx, dy = C.tk.snap_leader(length_pt * math.cos(math.radians(angle_deg)),
                              length_pt * math.sin(math.radians(angle_deg)))
    ha = "left" if dx >= 0 else "right"
    return ax.annotate(text, xy=xy, xycoords="data", xytext=(dx, dy), textcoords="offset points",
                       ha=ha, va="center", fontsize=fontsize, color=colour,
                       arrowprops=dict(arrowstyle="-", color=C.P["slatedeep"], lw=C.LW["leader"],
                                       shrinkA=1.5, shrinkB=shrink_pt,
                                       relpos=(0.0 if ha == "left" else 1.0, 0.5)),
                       annotation_clip=False)


def main():
    rounds, score, totals = load()
    C.style()
    P, LW, FS, tk = C.P, C.LW, C.FS, C.tk
    fig, ax = tk.tk_figure(width="wide", height=H)
    fig.set_layout_engine("none")
    ax.set_position([LEFT / W, BOTTOM / H, (W - LEFT - RIGHT) / W, (H - BOTTOM - TOP) / H])
    # The axes background patch has no edge colour, which the PDF backend would write as a zero
    # stroke opacity; hiding it lets the white figure show through.
    ax.patch.set_visible(False)
    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)

    x_round = np.array(rounds, dtype=float)
    final = x_round == PROVISIONAL
    ends = {}
    for i, (seat, colour, marker) in enumerate(SEATS):
        col = P[colour]
        x = x_round + (i - 1) * DODGE
        y = np.array([score[(k, seat)] for k in rounds], dtype=float)
        ax.plot(x, y, color=col, lw=LW["data"], ls=tk.linestyle_for(colour), zorder=3 + 0.1 * i,
                label="_" + seat)
        ax.plot(x[~final], y[~final], ls="none", marker=marker, ms=MS, mfc=col, mec=col, mew=0.8,
                zorder=4, label="_nolegend_")
        ax.plot(x[final], y[final], ls="none", marker=marker, ms=MS, mfc=P["paper"], mec=col,
                mew=0.9, zorder=4, label="_nolegend_")
        ends[seat] = (float(x[-1]), float(y[-1]))

    # Direct labels at the Round 10 ends. Reviewers 2 and 3 both end at 9: Reviewer 2 arrives from
    # above and is labelled above, Reviewer 3 arrives from below and is labelled below.
    shrink = MS / 2.0 + 1.0
    callout(ax, "Reviewer 1", ends["Reviewer 1"], 0.0, 12.0, shrink, FS["label"], P["ink"])
    callout(ax, "Reviewer 2", ends["Reviewer 2"], 30.0, 15.0, shrink, FS["label"], P["ink"])
    callout(ax, "Reviewer 3", ends["Reviewer 3"], 330.0, 15.0, shrink, FS["label"], P["ink"])
    ax.text(float(PROVISIONAL), 7.55, "provisional", ha="center", va="center",
            fontsize=FS["tick"], color=P["slatedeep"])

    # Findings per round, summed over the three seats.
    row_text = {"major": "Major findings, all seats", "critical": "Critical findings, all seats"}
    for key, yrow in ROW_Y.items():
        for k in rounds:
            n = totals[key][k]
            ax.text(float(k), yrow, "%d" % n, ha="center", va="center", fontsize=FS["tick"],
                    color=P["ink"] if n else P["slate"])
        ax.text(XLIM[1] + 0.12, yrow, row_text[key], ha="left", va="center", fontsize=FS["tick"],
                color=P["slatedeep"])

    ax.xaxis.set_major_locator(FixedLocator(rounds))
    ax.set_xticklabels(["R%d" % k for k in rounds])
    ax.xaxis.set_minor_locator(NullLocator())
    # The score axis covers only the score range; the findings rows sit in the strip below it.
    lo = min(score.values())
    assert lo > ROW_Y["major"] + 0.25, lo
    ax.yaxis.set_major_locator(FixedLocator(range(lo, 11)))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.spines["left"].set_bounds(lo, 10)
    ax.set_xlabel("Review round")
    ax.set_ylabel("Review score (out of 10)")

    # Everything must stay inside the canvas: the PNG is written without a tight bounding box.
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    for t in fig.findobj(matplotlib.text.Text):
        if not t.get_visible() or not t.get_text():
            continue
        bb = t.get_window_extent(renderer)
        assert bb.x0 >= 2 and bb.y0 >= 2 and bb.x1 <= W * fig.dpi - 2 and bb.y1 <= H * fig.dpi - 2, \
            (t.get_text(), bb)

    C.save(fig, "fig11_review_rounds", dpi=300)


if __name__ == "__main__":
    main()
