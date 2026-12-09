"""Figure 13: blind three-reviewer score trajectory, rounds R1-R32 (+ R33 in progress).

Scores are parsed from Table T8 of sections/09_appendix.tex and written to
figures/data/fig12_review_scores.csv. Reviewers A, B and C keep a fixed seat
order; in round 1 all three seats were dispatched, with only Reviewer C
recording a numeric score. R33 is drawn as an unscored vertical pending strip
with no y-axis score coordinate. Milestone annotations sit on clean white
ground above the top strip (zero tinted-strip overlap, zero italic footer).
"""

from __future__ import annotations

import csv
import re

import numpy as np
from matplotlib.patches import Rectangle

import _p14common as pc

tk = pc.setup()
C, INK, SLATEDEEP, SLATE, PAPER, TINT = pc.C, pc.INK, pc.SLATEDEEP, pc.SLATE, pc.PAPER, pc.TINT
STEM = "fig13_review_rounds"
SEATS = ("A", "B", "C")


def _off(fig, dx_pt, dy_pt):
    from matplotlib.transforms import ScaledTranslation
    return ScaledTranslation(dx_pt / 72.0, dy_pt / 72.0, fig.dpi_scale_trans)


def parse_t8():
    tex = (pc.SECTIONS_DIR / "09_appendix.tex").read_text(encoding="utf-8")
    i = tex.find("\\label{tab:T8_review_record}")
    j = tex.find("\\end{tabularx}", i)
    if j < 0:
        j = tex.find("\\end{tabular}", i)
    if i < 0 or j < 0:
        raise SystemExit("Table T8 not found in 09_appendix.tex")
    body = tex[i:j]
    scores = {}
    for m in re.finditer(r"(?:\\textbf\{)?R(\d+)\}?\s*&\s*(?:\\textbf\{)?([0-9-]+)/([0-9-]+)/([0-9-]+)\}?",
                         body):
        scores[int(m.group(1))] = tuple(None if g.startswith("-") else int(g) for g in m.groups()[1:])
    if sorted(scores) != list(range(1, 33)):
        raise SystemExit("Table T8 does not list rounds R1-R32 exactly once")
    if not re.search(r"R33\s*&\s*\\emph\{in prog\.\}", body):
        raise SystemExit("Table T8 no longer lists R33 as in progress")
    return scores


def main():
    pc.require_in_tex("across \\num{32} completed control-stack rounds",
                      "all three seats were dispatched, but only Reviewer~C recorded a numeric score",
                      "Round~27 marks the initial round reviewing end-to-end causal acknowledgements",
                      "labelled \\emph{in progress}")
    scores = parse_t8()
    if scores[1] != (None, None, 5) or scores[27] != (7, 6, 7) or scores[32] != (9, 10, 8):
        raise SystemExit("spot check against the manuscript failed")
    out = pc.DATA_DIR / "fig12_review_scores.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["round", "reviewer_A", "reviewer_B", "reviewer_C", "status"])
        for r in range(1, 33):
            w.writerow([r] + ["" if v is None else v for v in scores[r]] + ["completed"])
        w.writerow([33, "", "", "", "in progress"])

    W = tk.WIDE_WIDTH_IN
    left, right = 0.62, 0.24
    top, row, strip, gap, below = 0.06, 0.26, 0.58, 0.10, 0.44
    H = round(top + row + 3 * strip + 2 * gap + below, 3)
    fig, ax0 = tk.tk_figure("wide", height=H)
    fig.set_layout_engine("none")
    ax0.remove()
    aw = W - left - right
    x0, x1 = 0.4, 33.8
    rounds = np.arange(1, 33)
    axes = []
    y = H - top - row
    for k, seat in enumerate(SEATS):
        y -= strip
        ax = fig.add_axes((left / W, y / H, aw / W, strip / H))
        axes.append(ax)
        y -= gap
        ax.set_xlim(x0, x1)
        ax.set_ylim(4.4, 10.6)
        ax.set_yticks([6, 8, 10])
        ax.spines["left"].set_bounds(5.0, 10.0)
        ax.set_xticks([1, 5, 10, 15, 20, 25, 27, 30, 33])
        ax.set_xticks(np.arange(1, 34), minor=True)
        ax.tick_params(axis="x", which="minor", length=1.6, width=0.4)
        ax.tick_params(axis="x", labelbottom=(k == len(SEATS) - 1))
        for xc in (27, 33):
            ax.add_patch(Rectangle((xc - 0.42, 4.4), 0.84, 6.2, facecolor=TINT, edgecolor="none",
                                   zorder=0.2, clip_on=False))
        v = np.array([np.nan if scores[r][k] is None else scores[r][k] for r in rounds], float)
        ax.plot(rounds, v, color=INK, lw=0.9, linestyle="-", zorder=3, solid_joinstyle="round")
        ax.plot(rounds, v, linestyle="none", marker="o", ms=3.4, mfc=INK, mec=PAPER, mew=0.5, zorder=4)
        ax.plot([33.0, 33.0], [4.4, 10.6], color=C["mauve"], lw=1.2, linestyle=(0, (3.0, 2.0)),
                zorder=3.5, clip_on=False)
        pc.label(ax, 0.0, 7.5, seat, size=8, ha="center", va="center", clip_on=False,
                 transform=ax.get_yaxis_transform() + _off(fig, -27.0, 0.0))

    fig.canvas.draw()
    top_ax = axes[0]
    # Connect tinted bands strictly between strips, stopping at y=10.6 so annotations sit on pure white.
    for xc in (27, 33):
        for a, b in zip(axes[:-1], axes[1:]):
            ya0 = b.get_position().y1 * H
            ya1 = a.get_position().y0 * H
            fig.add_artist(Rectangle(((left + (xc - 0.42 - x0) / (x1 - x0) * aw) / W, ya0 / H),
                                     0.84 / (x1 - x0) * aw / W, (ya1 - ya0) / H, facecolor=TINT,
                                     edgecolor="none", zorder=0.1, transform=fig.transFigure))

    # Clean milestone annotations on white ground above top_ax, with short tick stems.
    y_stem0, y_stem1, y_lab = 10.75, 11.35, 11.55
    for xm, txt, ha in ((1.0, "R1: C scored only", "left"),
                        (27.0, "R27: causal acks introduced", "right"),
                        (33.0, "R33: in progress", "right")):
        top_ax.plot([xm, xm], [y_stem0, y_stem1], color=SLATE, lw=0.5, clip_on=False, zorder=4)
        tx = xm if ha == "left" else (xm + 0.3 if xm == 33.0 else xm - 0.2)
        pc.label(top_ax, tx, y_lab, txt, size=7, color=SLATEDEEP, ha=ha, va="bottom", clip_on=False)

    axes[-1].set_xlabel("Review round")
    fig.text(0.12 / W, (H - top - row - 1.5 * strip - gap) / H, "Reviewer score (out of 10)", rotation=90,
             fontsize=8, color=INK, ha="center", va="center")

    pc.save(fig, STEM, sidecar={
        "kind": "data graphic",
        "data": ["sections/09_appendix.tex (Table T8)", "figures/data/fig12_review_scores.csv"],
        "values": {"rounds_completed": 32, "round_1": "all 3 dispatched, reviewer C scored (5)",
                   "round_27": list(scores[27]), "round_32_pinned": list(scores[32]),
                   "round_33": "in progress, unscored vertical pending strip (no y-coordinate plotted)"},
        "csv_sha256": pc.sha256(out),
    })
    print("wrote %s (%.2f x %.2f in)" % (STEM, W, H))


if __name__ == "__main__":
    main()
