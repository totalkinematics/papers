#!/usr/bin/env python3
"""fig_p01_teaser_means_gates: similar means, different misses (Figure 1).

Caption (fig:p01_teaser_means_gates, Section 1), canonical blind cohort
(n = 176 identical-commit triplets):
  a  per-seat score distributions: means 8.26 / 8.19 / 8.22 (Friedman
     chi2_F = 4.21, p = 0.122) against 23 / 21 / 1 awards of 10/10
     (Cochran's Q = 25.37, p = 3.10e-6); Opus places 102/176 scores at 9/10
     and issues all 8 scores <= 4;
  b  UpSet of Critical/Major flags over the 139 council-flagged rounds
     (37 unflagged): all three seats on 38, one seat on 49 (35 Carbon,
     8 Neon, 6 Opus);
  c  rounds by the subset of seats awarding 10/10: none unanimous, and Opus
     withholds on all 10 rounds where both Gemini seats award 10/10.

Every count is recomputed from the locked ledger (p01_common) and asserted
against the manuscript: Section 4 (tab:p01_seat_profiles), Appendix B
(tab:p01_omnibus_holm) and Section 5 (tab:p01_venn_decompositions).
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import p01_common as pc  # noqa: E402
import tk_plot_style as tk  # noqa: E402

NAME = "fig_p01_teaser_means_gates"
WIDTH = "wide"
HEIGHT = 2.74

FS = frozenset
ALL_SIGNATURES = (FS(), FS("N"), FS("C"), FS("O"), FS("NC"), FS("NO"), FS("CO"), FS("NCO"))


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def compute(corpus):
    import numpy as np
    from scipy import stats

    blind = corpus.blind
    assert len(blind) == 176
    scores = {m: pc.seat_scores(blind, m) for m in pc.SEATS}
    hist = {m: Counter(int(s) for s in scores[m]) for m in pc.SEATS}
    expected_hist = {                                   # tab:p01_seat_profiles
        "N": {5: 4, 6: 11, 7: 28, 8: 49, 9: 61, 10: 23},
        "C": {5: 1, 6: 8, 7: 28, 8: 80, 9: 38, 10: 21},
        "O": {3: 6, 4: 2, 6: 2, 7: 23, 8: 40, 9: 102, 10: 1},
    }
    for m in pc.SEATS:
        assert dict(hist[m]) == expected_hist[m], (m, dict(hist[m]))
    means = {m: float(scores[m].mean()) for m in pc.SEATS}
    for m, e in zip(pc.SEATS, (8.26, 8.19, 8.22)):
        pc.assert_close(means[m], e, 0.005, "blind mean score, " + m)

    friedman = stats.friedmanchisquare(*(scores[m] for m in pc.SEATS))
    pc.assert_close(friedman.statistic, 4.21, 0.005, "Friedman chi2_F")
    pc.assert_close(friedman.pvalue, 0.122, 0.0005, "Friedman p")

    # Cochran's Q on the per-seat PASS_10 indicators (tab:p01_omnibus_holm).
    x = np.column_stack([(scores[m] == 10).astype(int) for m in pc.SEATS])
    k = x.shape[1]
    col, row = x.sum(axis=0), x.sum(axis=1)
    q = (k - 1) * (k * (col ** 2).sum() - col.sum() ** 2) / float(k * row.sum() - (row ** 2).sum())
    q_p = float(stats.chi2.sf(q, k - 1))
    pc.assert_close(q, 25.37, 0.005, "Cochran's Q")
    pc.assert_close(q_p, 3.10e-6, 0.005e-6, "Cochran's Q p")

    low = [(key, m) for key, v in blind.items() for m in pc.SEATS if v[m].score <= 4]
    assert len(low) == 8 and all(m == "O" for _, m in low), low
    assert hist["O"][9] == 102

    cm = pc.signature_counts(blind, lambda r: r.cm > 0)
    p10 = pc.signature_counts(blind, lambda r: r.score == 10)
    expected_cm = dict(zip(ALL_SIGNATURES, (37, 8, 35, 6, 39, 7, 6, 38)))
    expected_p10 = dict(zip(ALL_SIGNATURES, (141, 13, 11, 1, 10, 0, 0, 0)))
    assert {s: cm.get(s, 0) for s in ALL_SIGNATURES} == expected_cm, cm
    assert {s: p10.get(s, 0) for s in ALL_SIGNATURES} == expected_p10, p10
    cm_tot = {m: sum(c for s, c in cm.items() if m in s) for m in pc.SEATS}
    p10_tot = {m: sum(c for s, c in p10.items() if m in s) for m in pc.SEATS}
    assert cm_tot == {"N": 92, "C": 118, "O": 57}, cm_tot
    assert p10_tot == {"N": 23, "C": 21, "O": 1}, p10_tot
    assert sum(cm.values()) - cm[FS()] == 139

    return {"hist": hist, "means": means, "cm": cm, "p10": p10,
            "cm_tot": cm_tot, "p10_tot": p10_tot}


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
Y_LETTER = 2.60
Y_TOP = 2.44

# Panel a: three stacked histograms.
A_LEFT, A_WIDTH = 0.42, 1.83
A_BOTTOM, A_GAP = 0.42, 0.14
A_YMAX = 195.0

# Panels b and c: UpSet bars over a three-row membership matrix.
U_PITCH, U_GROUP_GAP, U_BAR_W = 0.155, 0.05, 0.105
U_BARS_BOTTOM = 0.85
U_ROW_Y = {"N": 0.615, "C": 0.485, "O": 0.355}
U_BRACKET_Y = 0.255

# House white halo for labels crossed by a muted dashed y-grid line.
HALO = dict(boxstyle="square,pad=0.10", facecolor="#FFFFFF", edgecolor="none")
HALO_NEAR = 0.012  # inches


def _halo_if_crossed_y(ax, t, yticks):
    """Apply the house white halo when a horizontal y-grid line passes through
    or within HALO_NEAR inches of text object `t`."""
    fig = ax.figure
    fig.canvas.draw()
    _, y0, _, y1 = pc.extent_in(t)
    gys = [ax.transData.transform((0.0, yv))[1] / fig.dpi for yv in yticks if yv > 0]
    if any(y0 - HALO_NEAR <= gy <= y1 + HALO_NEAR for gy in gys):
        t.set_bbox(HALO)
        t.set_zorder(max(t.get_zorder(), 8))
        return True
    return False


def panel_a(fig, cv, data):
    h = (Y_TOP - A_BOTTOM - 2 * A_GAP) / 3.0
    xs = list(range(3, 11))
    for i, m in enumerate(pc.SEATS):
        bottom = Y_TOP - (i + 1) * h - i * A_GAP
        ax = pc.axes_in(fig, A_LEFT, bottom, A_WIDTH, h)
        counts = [data["hist"][m].get(s, 0) for s in xs]
        ax.bar(xs, counts, width=0.72, color=pc.SEAT_COLOUR[m], linewidth=0, zorder=2)
        ax.set_xlim(2.4, 10.6)
        ax.set_ylim(0, A_YMAX)
        ax.set_xticks(xs)
        ax.set_yticks([0, 50, 100])
        pc.finish_axes(ax, grid="y")
        if m != "O":
            ax.tick_params(labelbottom=False)
        else:
            ax.set_xlabel("score (rubric points)")
        ax.text(0.04, 0.97, pc.SEAT_NAME[m], transform=ax.transAxes, ha="left", va="top",
                fontsize=pc.FS, color=tk.INK)
        # Mean marker on the score axis, labelled to its left with >= 8 pt
        # clearance from Opus's "102" bar count at x = 9.
        mu = data["means"][m]
        y_mark = A_YMAX - 4.0
        ax.plot([mu], [y_mark], linestyle="none", marker="v", markersize=4.6,
                markeredgewidth=0.0, color=tk.INK, clip_on=False, zorder=4)
        ax.text(mu - 0.30, y_mark, "mean %.2f" % mu, ha="right", va="center",
                fontsize=pc.FS_SMALL, color=tk.INK)
        # Counts that the caption quotes: every 10/10 bar, Opus's 9/10 bar.
        labelled = [10] + ([9] if m == "O" else [])
        for s in labelled:
            c = data["hist"][m].get(s, 0)
            t = ax.text(s, c + 5.0, str(c), ha="center", va="bottom", fontsize=pc.FS_SMALL,
                        color=tk.INK, clip_on=False, zorder=8)
            _halo_if_crossed_y(ax, t, [0, 50, 100])
        if m == "O":
            # All eight scores <= 4 belong to Opus (>= 2.5 pt clear above bracket).
            yb = 14.0
            ax.plot([2.64, 2.64, 4.36, 4.36], [yb - 4.0, yb, yb, yb - 4.0], color=tk.SLATEDEEP,
                    linestyle="-", lw=pc.LW_AXIS, solid_joinstyle="miter", zorder=3)
            n_low = data["hist"]["O"].get(3, 0) + data["hist"]["O"].get(4, 0)
            t_low = ax.text(2.55, yb + 22.0, "%d scores \u2264 4" % n_low, ha="left",
                            va="baseline", fontsize=pc.FS_SMALL, color=tk.INK, zorder=8)
            _halo_if_crossed_y(ax, t_low, [0, 50, 100])
    cv.text(0.10, (A_BOTTOM + Y_TOP) / 2.0, "blind rounds (count)", rotation=90,
            ha="center", va="center", fontsize=pc.FS, color=tk.INK)


def _upset_order(counts):
    table = [s for s in ALL_SIGNATURES if s]
    return sorted(table, key=lambda s: (len(s), -counts.get(s, 0), table.index(s)))


def panel_upset(fig, cv, x_lab, x0, counts, totals, ymax, yticks, ylabel, note=None):
    order = _upset_order(counts)
    xs, x = {}, x0
    for deg in (1, 2, 3):
        for s in (s for s in order if len(s) == deg):
            xs[s] = x + U_PITCH / 2.0
            x += U_PITCH
        x += U_GROUP_GAP
    width = x - U_GROUP_GAP - x0

    ax = pc.axes_in(fig, x0, U_BARS_BOTTOM, width, Y_TOP - U_BARS_BOTTOM)
    ax.set_xlim(0.0, width)
    ax.set_ylim(0.0, ymax)
    pad = ymax * 0.018
    bar_texts = []
    for s in order:
        c = counts.get(s, 0)
        colour = pc.SEAT_COLOUR[next(iter(s))] if len(s) == 1 else tk.SLATEDEEP
        if c:
            ax.bar(xs[s] - x0, c, width=U_BAR_W, color=colour, linewidth=0, zorder=2)
        t = ax.text(xs[s] - x0, c + pad, str(c), ha="center", va="bottom",
                    fontsize=pc.FS_SMALL, color=tk.INK, clip_on=False, zorder=8)
        bar_texts.append(t)
    ax.set_xticks([])
    ax.set_yticks(yticks)
    ax.set_ylabel(ylabel)
    pc.finish_axes(ax, grid="y")
    ax.tick_params(axis="x", length=0)
    for t in bar_texts:
        _halo_if_crossed_y(ax, t, yticks)

    # Membership matrix: seat names on the left, seat totals on the right.
    x_tot = x0 + width + 0.20
    pc.text(cv, x_tot, U_ROW_Y["N"] + 0.125, "total", ha="right", va="center",
            color=tk.SLATE)
    for m in pc.SEATS:
        y = U_ROW_Y[m]
        pc.text(cv, x_lab, y, pc.SEAT_NAME[m], va="center")
        pc.text(cv, x_tot, y, str(totals[m]), ha="right", va="center", color=tk.SLATEDEEP)
    for s in order:
        ys = [U_ROW_Y[m] for m in pc.SEATS if m in s]
        if len(ys) > 1:
            cv.plot([xs[s], xs[s]], [min(ys), max(ys)], color=tk.SLATEDEEP, lw=1.0,
                    solid_capstyle="butt", zorder=6)
        for m in pc.SEATS:
            member = m in s
            cv.plot([xs[s]], [U_ROW_Y[m]], linestyle="none", marker="o", markersize=4.4,
                    markeredgewidth=0.0, color=pc.SEAT_COLOUR[m] if member else tk.HAIR,
                    zorder=7 if member else 6)

    # Degree brackets with group totals.
    for deg, word in ((1, "1 seat"), (2, "2 seats"), (3, "all 3")):
        cols = [xs[s] for s in order if len(s) == deg]
        xa, xb = min(cols) - 0.045, max(cols) + 0.045
        yb = U_BRACKET_Y
        cv.plot([xa, xa, xb, xb], [yb + 0.03, yb, yb, yb + 0.03], color=tk.SLATEDEEP,
                lw=pc.LW_AXIS, solid_joinstyle="miter", zorder=6)
        xm = (xa + xb) / 2.0
        total = sum(counts.get(s, 0) for s in order if len(s) == deg)
        pc.text(cv, xm, yb - 0.105, word, ha="center")
        pc.text(cv, xm, yb - 0.215, str(total), ha="center", color=tk.SLATEDEEP)

    return ax, xs


def draw(data):
    fig = pc.new_figure(HEIGHT, WIDTH)
    cv = pc.canvas(fig)

    panel_a(fig, cv, data)

    xb_lab, xb0 = 2.52, 2.93
    panel_upset(fig, cv, xb_lab, xb0, data["cm"], data["cm_tot"], ymax=45.0,
                yticks=[0, 20, 40], ylabel="flagged rounds (count)")

    xc_lab, xc0 = 4.50, 4.91
    ax_c, xs_c = panel_upset(fig, cv, xc_lab, xc0, data["p10"], data["p10_tot"], ymax=25.0,
                             yticks=[0, 10, 20], ylabel="rounds (count)")
    # Callout beside the Neon+Carbon column with a 45-degree house leader so it
    # clears the bar's "10" count label and both horizontal gridlines (10, 20).
    n_nc = data["p10"][FS("NC")]
    x_bar_r = xs_c[FS("NC")] + U_BAR_W / 2.0
    y_bar_pt = U_BARS_BOTTOM + (n_nc - 1.0) / 25.0 * (Y_TOP - U_BARS_BOTTOM)
    dx_lead = 0.215
    cv.plot([x_bar_r + 0.015, x_bar_r + 0.015 + dx_lead],
            [y_bar_pt, y_bar_pt + dx_lead],
            color=tk.SLATEDEEP, lw=pc.LW_LEADER, linestyle="-",
            solid_capstyle="butt", zorder=6)
    cv.plot([x_bar_r + 0.015], [y_bar_pt], linestyle="none", marker="o",
            markersize=tk.LINE_WIDTHS_PT["dot"], markeredgewidth=0.0,
            color=tk.SLATEDEEP, zorder=7)
    cv.text(x_bar_r + 0.015 + dx_lead + 0.03, y_bar_pt + dx_lead + 0.085,
            "Opus\nwithholds\non all %d" % n_nc,
            ha="left", va="center", fontsize=pc.FS_SMALL, color=tk.INK,
            linespacing=1.15, zorder=8)

    for x, letter in ((0.02, "a"), (xb_lab, "b"), (xc_lab, "c")):
        pc.panel_letter(cv, x, Y_LETTER, letter)
    return fig


def main():
    pc.setup_style()
    import matplotlib.pyplot as plt
    data = compute(pc.Corpus())
    fig = draw(data)
    pc.audit_text(fig, verbose=True)
    paths = tk.save_tk_fig(fig, pc.out_stem(NAME))
    plt.close(fig)
    return paths


if __name__ == "__main__":
    for p in main():
        print(Path(p).name)
