#!/usr/bin/env python3
"""fig_p01_agreement_family: pairwise agreement within and across model
families through four lenses (Figure 4).

Caption (fig:p01_agreement_family, Section 4), canonical blind cohort
(n = 176 identical-commit triplets). Rows compare intra-family Neon-Carbon
(blue) with cross-family Neon-Opus and Carbon-Opus (vermilion).
  a  mean absolute score difference (MAE): thick bars BCa 95% (B = 10,000),
     thin bars slice-cluster 95% (K = 13), ticks tail-trimmed MAE (n = 168,
     the 8 Opus scores <= 4 removed);
  b  quadratic-weighted kappa_QW (filled, BCa 95% bars), Spearman rho (open)
     and trimmed kappa_QW ticks; intra minus pooled cross kappa_QW = +0.168
     (p = 0.0152, Holm p = 0.0304);
  c  binary PASS_10: raw agreement (open rings, 86.4-87.5%), Cohen's kappa
     (filled) and Byrt's ceiling kappa_max (ticks: 0.948, 0.073, 0.081);
  d  binary Critical/Major flags: kappa against kappa_max (Carbon-Opus 30.8%
     of 0.381, Fisher p = 0.0594) and Jaccard J (open rings).

Provenance: every point estimate, 2x2 table, Byrt bound, Jaccard index and
Fisher p is recomputed from the locked ledger (p01_common.Corpus) and
asserted against tab:p01_pairwise_irr, tab:p01_byrt_kappa and Section 4.2.
The resampled quantities (BCa and slice-cluster intervals, the bootstrap
test of Delta kappa_QW) are quoted from tab:p01_pairwise_irr and Section 4.2.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import p01_common as pc  # noqa: E402
import tk_plot_style as tk  # noqa: E402

NAME = "fig_p01_agreement_family"
WIDTH = "wide"
HEIGHT = 1.94

NC, NO, CO = pc.PAIRS
PAIR_COLOUR = {NC: tk.COBALT, NO: tk.VERMILION, CO: tk.VERMILION}
RELATION = {NC: "intra-family", NO: "cross-family", CO: "cross-family"}

# ---------------------------------------------------------------------------
# Manuscript values
# ---------------------------------------------------------------------------
# tab:p01_pairwise_irr, Blind 176 (recomputed and asserted).
MAE = {NC: 0.761, NO: 0.898, CO: 0.966}
QWK = {NC: 0.508, NO: 0.375, CO: 0.306}
RHO = {NC: 0.493, NO: 0.497, CO: 0.333}
# Section 4.2, tail-trimmed (n = 168; recomputed and asserted). The C-O
# trimmed MAE is 137/168 = 0.8155, printed as 0.815 in Section 4.2.
MAE_TRIM = {NC: 0.762, NO: 0.732, CO: 0.8155}
QWK_TRIM = {NC: 0.490, NO: 0.472, CO: 0.299}
VETO_ROUNDS = {("hand1", "firmware-app", 7), ("hand1", "firmware-app", 26),
               ("tk1", "cad-spec", 2), ("tk1", "cad-spec", 6), ("tk1", "cad-spec", 7),
               ("tk1", "control-skills", 2), ("tk1", "control-skills", 7),
               ("tk1", "control-skills", 9)}
# tab:p01_pairwise_irr, Blind 176 (quoted: B = 10,000 paired resamples, BCa;
# slice-cluster intervals over K = 13 slices).
MAE_BCA = {NC: (0.648, 0.886), NO: (0.761, 1.080), CO: (0.830, 1.131)}
MAE_CLUSTER = {NC: (0.659, 0.879), NO: (0.662, 1.207), CO: (0.805, 1.135)}
QWK_BCA = {NC: (0.383, 0.625), NO: (0.217, 0.517), CO: (0.159, 0.458)}
# Section 4.2 and the caption (quoted): intra minus pooled cross kappa_QW,
# two-sided bootstrap p and Holm-adjusted p. The pooled cross value 0.340 is
# recomputed as the mean of the two cross-family kappa_QW.
DELTA_QWK, DELTA_P, DELTA_HOLM = 0.168, "0.0152", "0.0304"
POOLED_CROSS_QWK = 0.340
# tab:p01_byrt_kappa (recomputed and asserted): 2x2 (n11, n10, n01, n00),
# A_o, kappa, kappa_min, kappa_max, Jaccard, Fisher p.
BYRT_PASS = {
    NC: ((10, 13, 11, 142), 0.864, 0.3768, -0.1425, 0.9481, 0.294, 2.90e-5),
    NO: ((0, 23, 1, 152), 0.864, -0.0110, -0.0110, 0.0732, 0.000, 1.0),
    CO: ((0, 21, 1, 154), 0.875, -0.0110, -0.0110, 0.0809, 0.000, 1.0),
}
BYRT_CM = {
    NC: ((77, 15, 41, 43), 0.682, 0.3536, -0.6390, 0.6999, 0.579, 1.03e-6),
    NO: ((45, 47, 12, 72), 0.665, 0.3401, -0.6665, 0.6085, 0.433, 9.01e-7),
    CO: ((44, 74, 13, 45), 0.506, 0.1174, -0.7754, 0.3811, 0.336, 0.0594),
}
CM_RATIO = {NC: 50.5, NO: 55.9, CO: 30.8}       # kappa / kappa_max (%), panel B
OPUS_PASSES = 1                                  # Opus 10/10 awards in T_B


def _sig3(value, expected, what):
    """p-values are printed to three significant figures."""
    if float("%.3g" % value) != float(expected):
        raise AssertionError("%s: recomputed %r, manuscript %r" % (what, value, expected))


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def compute(corpus):
    import numpy as np
    from scipy import stats

    blind = corpus.blind
    assert len(blind) == 176
    keys = list(blind)
    s = {m: pc.seat_scores(blind, m) for m in pc.SEATS}
    cm = {m: np.array([blind[k][m].cm > 0 for k in keys], dtype=int) for m in pc.SEATS}
    veto = {k for k in keys if blind[k]["O"].score <= 4}
    assert veto == VETO_ROUNDS, sorted(veto)
    assert all(blind[k][m].score > 4 for k in keys for m in ("N", "C"))
    keep = np.array([k not in veto for k in keys])
    assert keep.sum() == 168
    assert int((s["O"] == 10).sum()) == OPUS_PASSES

    out = {}
    for p in pc.PAIRS:
        a, b = s[p[0]], s[p[1]]
        d = {
            "mae": float(np.abs(a - b).mean()),
            "mae_trim": float(np.abs(a[keep] - b[keep]).mean()),
            "qwk": float(pc.qwk(a, b)),
            "qwk_trim": float(pc.qwk(a[keep], b[keep])),
            "rho": float(stats.spearmanr(a, b).statistic),
            "pass": pc.binary_agreement(a == 10, b == 10),
            "cm": pc.binary_agreement(cm[p[0]], cm[p[1]]),
        }
        tag = pc.PAIR_SHORT[p]
        pc.assert_close(d["mae"], MAE[p], 0.0005, "MAE " + tag)
        pc.assert_close(d["mae_trim"], MAE_TRIM[p], 0.0005, "trimmed MAE " + tag)
        pc.assert_close(d["qwk"], QWK[p], 0.0005, "kappa_QW " + tag)
        pc.assert_close(d["qwk_trim"], QWK_TRIM[p], 0.0005, "trimmed kappa_QW " + tag)
        pc.assert_close(d["rho"], RHO[p], 0.0005, "Spearman rho " + tag)
        for name, ref in (("pass", BYRT_PASS[p]), ("cm", BYRT_CM[p])):
            r = d[name]
            table, ao, kappa, kmin, kmax, jac, fisher = ref
            assert r["table"] == table, (name, tag, r["table"])
            pc.assert_close(r["ao"], ao, 0.0005, "A_o %s %s" % (name, tag))
            pc.assert_close(r["kappa"], kappa, 0.00005, "kappa %s %s" % (name, tag))
            pc.assert_close(r["kmin"], kmin, 0.00005, "kappa_min %s %s" % (name, tag))
            pc.assert_close(r["kmax"], kmax, 0.00005, "kappa_max %s %s" % (name, tag))
            pc.assert_close(r["jaccard"], jac, 0.0005, "Jaccard %s %s" % (name, tag))
            _sig3(r["fisher_p"], fisher, "Fisher p %s %s" % (name, tag))
        pc.assert_close(100.0 * d["cm"]["kappa"] / d["cm"]["kmax"], CM_RATIO[p], 0.05,
                        "kappa/kappa_max C/M " + tag)
        # The quoted intervals bracket the recomputed point estimates.
        assert MAE_BCA[p][0] < d["mae"] < MAE_BCA[p][1], tag
        assert MAE_CLUSTER[p][0] < d["mae"] < MAE_CLUSTER[p][1], tag
        assert QWK_BCA[p][0] < d["qwk"] < QWK_BCA[p][1], tag
        out[p] = d
    pooled = 0.5 * (out[NO]["qwk"] + out[CO]["qwk"])
    pc.assert_close(pooled, POOLED_CROSS_QWK, 0.0006, "pooled cross kappa_QW")
    pc.assert_close(out[NC]["qwk"] - pooled, DELTA_QWK, 0.0006, "Delta kappa_QW")
    pc.assert_close(min(out[p]["pass"]["ao"] for p in pc.PAIRS), 0.864, 0.0005, "min A_o")
    pc.assert_close(max(out[p]["pass"]["ao"] for p in pc.PAIRS), 0.875, 0.0005, "max A_o")
    return out


# ---------------------------------------------------------------------------
# Layout (inches, origin at the lower-left corner of the page)
# ---------------------------------------------------------------------------
X_L, X_R = 0.06, 6.41
LABEL_GAP = 0.12                     # row labels -> first panel
PANEL_GAP = 0.25
ROW_PITCH, SUB_DROP = 0.42, 0.135    # row pitch; companion sub-row below each row
TICK_HALF = 0.055                    # half-length of the reference ticks
Y_LETTER = HEIGHT - 0.13
Y_ROW0 = HEIGHT - 0.43               # main line of the top row
Y_ROWS = {p: Y_ROW0 - i * ROW_PITCH for i, p in enumerate(pc.PAIRS)}
Y_GRID_TOP = Y_ROW0 + 0.08
Y_AX0 = Y_ROW0 - 2 * ROW_PITCH - SUB_DROP - 0.12
LABEL_RISE = 0.085                   # baseline of labels set above a row

MS = 4.6                             # marker size (pt)
LW_THICK, LW_THIN, LW_TICK, LW_HEADROOM = 2.6, 0.9, 1.0, 1.8

PANELS = (
    ("a", (0.55, 1.25), (0.6, 0.8, 1.0, 1.2), ""),
    ("b", (0.10, 0.80), (0.2, 0.4, 0.6, 0.8), ""),
    ("c", (-0.12, 1.02), (0.0, 0.5, 1.0), ""),
    ("d", (-0.12, 1.02), (0.0, 0.5, 1.0), ""),
)
SUB_DY = -0.022                      # vertical shift (in) for 7 pt subscripts
SUP_DY = 0.026                       # vertical shift (in) for 7 pt superscripts


class Panel(object):
    def __init__(self, letter, x0, w, xlim, ticks, xlabel):
        self.letter, self.x0, self.w = letter, x0, w
        self.xlim, self.ticks, self.xlabel = xlim, ticks, xlabel

    def X(self, v):
        lo, hi = self.xlim
        assert lo <= v <= hi, (self.letter, v)
        return self.x0 + (v - lo) / (hi - lo) * self.w


def _tick_labels(ticks):
    """One number of decimals per axis (0.6, 0.8, 1.0, 1.2)."""
    decimals = max(0 if abs(v - round(v)) < 1e-9 else 1 for v in ticks)
    return ["%.*f" % (decimals, v) for v in ticks]


def make_panels(fig, cv):
    label_w = max(pc.text_width_in(cv, pc.PAIR_NAME[p], fontsize=pc.FS) for p in pc.PAIRS)
    label_w = max(label_w, max(pc.text_width_in(cv, t) for t in RELATION.values()))
    label_r = X_L + label_w
    x0 = label_r + LABEL_GAP
    w = (X_R - x0 - 3 * PANEL_GAP) / 4.0
    panels = []
    for i, (letter, xlim, ticks, xlabel) in enumerate(PANELS):
        p = Panel(letter, x0 + i * (w + PANEL_GAP), w, xlim, ticks, xlabel)
        ax = pc.axes_in(fig, p.x0, Y_AX0, p.w, Y_GRID_TOP - Y_AX0)
        ax.set_xlim(*xlim)
        ax.set_ylim(0.0, 1.0)
        ax.set_xticks(ticks)
        ax.set_xticklabels(_tick_labels(ticks))
        ax.set_yticks([])
        ax.set_xlabel(xlabel)
        pc.finish_axes(ax, grid="x")
        ax.spines["left"].set_visible(False)
        p.ax = ax
        panels.append(p)
    return label_r, panels


# ---------------------------------------------------------------------------
# Marks on the inch canvas
# ---------------------------------------------------------------------------
def dot(cv, x, y, colour):
    cv.plot([x], [y], linestyle="none", marker="o", markersize=MS, markeredgewidth=0.0,
            color=colour, zorder=7)


def ring(cv, x, y, colour):
    cv.plot([x], [y], linestyle="none", marker="o", markersize=MS, markeredgewidth=1.0,
            markerfacecolor="#FFFFFF", markeredgecolor=colour, zorder=7)


def hbar(cv, x0, x1, y, colour, lw, zorder=4):
    cv.plot([x0, x1], [y, y], color=colour, lw=lw, linestyle="-", solid_capstyle="butt",
            zorder=zorder)


def vtick(cv, x, y):
    cv.plot([x, x], [y - TICK_HALF, y + TICK_HALF], color=tk.INK, lw=LW_TICK, linestyle="-",
            solid_capstyle="butt", zorder=8)


R_MARK = MS / 72.0 / 2.0             # marker radius (in)
GAP_TXT = 0.035                      # marker or bar end -> label
# In-plot labels mask the dashed grid behind them (a white box 0.84 pt
# beyond the glyph box; marks are drawn above it).
HALO = dict(boxstyle="square,pad=0.12", facecolor="#FFFFFF", edgecolor="none")
THIN = "\u2009"                       # thin space after a subscripted symbol


def label_right(cv, x, y, s):
    return pc.text_mid(cv, x + GAP_TXT, y, s, bbox=HALO)


def label_left(cv, x, y, s):
    return pc.text_mid(cv, x - GAP_TXT, y, s, ha="right", bbox=HALO)


def label_above(cv, x, y, s, ha="center"):
    return pc.text(cv, x, y + LABEL_RISE, s, ha=ha, bbox=HALO)


def panel_a(cv, p, data):
    for q in pc.PAIRS:
        y, c, d = Y_ROWS[q], PAIR_COLOUR[q], data[q]
        hbar(cv, p.X(MAE_BCA[q][0]), p.X(MAE_BCA[q][1]), y, c, LW_THICK)
        hbar(cv, p.X(MAE_CLUSTER[q][0]), p.X(MAE_CLUSTER[q][1]), y - SUB_DROP, c, LW_THIN)
        dot(cv, p.X(d["mae"]), y, c)
        vtick(cv, p.X(d["mae_trim"]), y)
    y = Y_ROWS[NC]
    label_right(cv, p.X(MAE_BCA[NC][1]), y, "BCa 95%")
    label_right(cv, p.X(MAE_CLUSTER[NC][1]), y - SUB_DROP, "cluster 95%")
    label_above(cv, p.X(data[NO]["mae_trim"]), Y_ROWS[NO], "trimmed")
    return ("trimmed: $n$ = 168, without", "the 8 Opus vetoes (\u2264 4)")


def panel_b(cv, p, data):
    for q in pc.PAIRS:
        y, c, d = Y_ROWS[q], PAIR_COLOUR[q], data[q]
        hbar(cv, p.X(QWK_BCA[q][0]), p.X(QWK_BCA[q][1]), y, c, LW_THICK)
        dot(cv, p.X(d["qwk"]), y, c)
        vtick(cv, p.X(d["qwk_trim"]), y)
        ring(cv, p.X(d["rho"]), y - SUB_DROP, c)
    y = Y_ROWS[NC]
    pc.rich_mid(cv, p.X(QWK_BCA[NC][1]) + GAP_TXT, y,
                [("\u03ba", {"fontsize": pc.FS, "fontstyle": "italic", "zorder": 8}),
                 ("QW", {"fontsize": pc.FS_SMALL, "dy": SUB_DY, "zorder": 8})],
                ha="left", size=pc.FS, halo=0.012)
    label_left(cv, p.X(data[NC]["rho"]) - R_MARK, y - SUB_DROP, r"Spearman $\rho$")
    label_above(cv, p.X(data[NO]["qwk_trim"]), Y_ROWS[NO], "trimmed")
    return (r"intra $-$ cross $\kappa$-QW: +%.3f" % DELTA_QWK,
            r"$p$ = %s (Holm %s)" % (DELTA_P, DELTA_HOLM))


def _headroom(cv, p, q, r):
    """kappa (filled) joined to its Byrt ceiling kappa_max (tick)."""
    y, c = Y_ROWS[q], PAIR_COLOUR[q]
    hbar(cv, p.X(r["kappa"]), p.X(r["kmax"]), y, tk.HAIR, LW_HEADROOM, zorder=3)
    dot(cv, p.X(r["kappa"]), y, c)
    vtick(cv, p.X(r["kmax"]), y)


def panel_c(cv, p, data):
    for q in pc.PAIRS:
        r = data[q]["pass"]
        _headroom(cv, p, q, r)
        ring(cv, p.X(r["ao"]), Y_ROWS[q] - SUB_DROP, PAIR_COLOUR[q])
    y = Y_ROWS[NC]
    r = data[NC]["pass"]
    label_left(cv, p.X(r["kappa"]) - R_MARK, y, "Cohen\u2019s " + r"$\kappa$")
    pc.rich(cv, p.X(r["kmax"]) + 0.03, y + LABEL_RISE,
            [("\u03ba", {"fontsize": pc.FS, "fontstyle": "italic", "zorder": 8}),
             ("max", {"fontsize": pc.FS_SMALL, "dy": SUB_DY, "zorder": 8}),
             (THIN + "= %.3f" % r["kmax"], {"fontsize": pc.FS_SMALL, "zorder": 8})],
            ha="right", halo=0.012)
    pc.rich_mid(cv, p.X(r["ao"]) - R_MARK - GAP_TXT, y - SUB_DROP,
                [("raw agreement ", {"fontsize": pc.FS_SMALL, "zorder": 8}),
                 ("A", {"fontsize": pc.FS, "fontstyle": "italic", "zorder": 8}),
                 ("o", {"fontsize": pc.FS_SMALL, "fontstyle": "italic", "dy": SUP_DY, "zorder": 8})],
                ha="right", halo=0.012)
    for q in (NO, CO):
        r = data[q]["pass"]
        label_above(cv, p.X(r["kmax"]), Y_ROWS[q], "%.3f" % r["kmax"])
    k_cross = max(data[q]["pass"]["kmax"] for q in (NO, CO))
    return ("Opus passes only %d of 176:" % OPUS_PASSES,
            "cross-family ceiling \u2264 %.3f" % k_cross)


def panel_d(cv, p, data):
    for q in pc.PAIRS:
        r = data[q]["cm"]
        _headroom(cv, p, q, r)
        ring(cv, p.X(r["jaccard"]), Y_ROWS[q] - SUB_DROP, PAIR_COLOUR[q])
        mid = p.X(0.5 * (r["kappa"] + r["kmax"]))
        pct = "%.1f%%" % (100.0 * r["kappa"] / r["kmax"])
        if q == NC:
            pc.rich(cv, mid, Y_ROWS[q] + LABEL_RISE,
                    [(pct + " of ", {"fontsize": pc.FS_SMALL, "zorder": 8}),
                     ("\u03ba", {"fontsize": pc.FS, "fontstyle": "italic", "zorder": 8}),
                     ("max", {"fontsize": pc.FS_SMALL, "dy": SUB_DY, "zorder": 8})],
                    ha="center", halo=0.012)
        else:
            label_above(cv, mid, Y_ROWS[q], pct)
    r = data[NC]["cm"]
    label_left(cv, p.X(r["jaccard"]) - R_MARK, Y_ROWS[NC] - SUB_DROP, r"Jaccard $J$")
    co = data[CO]["cm"]
    return (pc.PAIR_NAME[CO] + r": $\kappa$ = %.3f" % co["kappa"],
            r"Fisher $p$ = %.4f" % co["fisher_p"])


def draw(data):
    fig = pc.new_figure(HEIGHT, WIDTH)
    cv = pc.canvas(fig)
    label_r, panels = make_panels(fig, cv)

    # Row labels: pair name on the main line, its relation on the sub-row.
    for q in pc.PAIRS:
        pc.text_mid(cv, label_r, Y_ROWS[q], pc.PAIR_NAME[q], size=pc.FS, ha="right")
        pc.text_mid(cv, label_r, Y_ROWS[q] - SUB_DROP, RELATION[q], ha="right",
                    color=tk.SLATE)

    for p, fn in zip(panels, (panel_a, panel_b, panel_c, panel_d)):
        fn(cv, p, data)
    # Draw all four x-axis labels in plain Inter via pc.rich at one shared
    # baseline so every run and every panel shares an identical baseline.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    tick_bottom = min(t.get_window_extent(renderer).y0 / fig.dpi
                      for p in panels for t in p.ax.get_xticklabels() if t.get_text())
    y_xl = tick_bottom - 3.5 / 72.0 - pc.CAP_EM * pc.FS / 72.0
    pa, pb, pc_p, pd = panels
    pc.rich(cv, pa.x0 + pa.w / 2.0, y_xl,
            [("MAE (rubric points)", {"fontsize": pc.FS})],
            ha="center")
    pc.rich(cv, pb.x0 + pb.w / 2.0, y_xl,
            [("concordance (", {"fontsize": pc.FS}),
             ("\u03ba", {"fontsize": pc.FS, "fontstyle": "italic"}),
             ("QW", {"fontsize": pc.FS_SMALL, "dy": SUB_DY}),
             (", ", {"fontsize": pc.FS}),
             ("\u03c1", {"fontsize": pc.FS, "fontstyle": "italic"}),
             (")", {"fontsize": pc.FS})],
            ha="center")
    pc.rich(cv, pc_p.x0 + pc_p.w / 2.0, y_xl,
            [("10/10 agreement (", {"fontsize": pc.FS}),
             ("\u03ba", {"fontsize": pc.FS, "fontstyle": "italic"}),
             (", ", {"fontsize": pc.FS}),
             ("A", {"fontsize": pc.FS, "fontstyle": "italic"}),
             ("o", {"fontsize": pc.FS_SMALL, "fontstyle": "italic", "dy": SUP_DY}),
             (")", {"fontsize": pc.FS})],
            ha="center")
    pc.rich(cv, pd.x0 + pd.w / 2.0, y_xl,
            [("C/M agreement (", {"fontsize": pc.FS}),
             ("\u03ba", {"fontsize": pc.FS, "fontstyle": "italic"}),
             (", ", {"fontsize": pc.FS}),
             ("J", {"fontsize": pc.FS, "fontstyle": "italic"}),
             (")", {"fontsize": pc.FS})],
            ha="center")
    for p in panels:
        pc.panel_letter(cv, X_L if p.letter == "a" else p.x0, Y_LETTER, p.letter)
    return fig, panels


def main():
    pc.setup_style()
    import matplotlib.pyplot as plt
    data = compute(pc.Corpus())
    fig, panels = draw(data)
    pc.audit_text(fig, verbose=True)
    paths = tk.save_tk_fig(fig, pc.out_stem(NAME))
    plt.close(fig)
    print("panel width %.3f in; panel x0 %s" % (panels[0].w, ", ".join("%.3f" % p.x0
                                                                        for p in panels)))
    return paths


if __name__ == "__main__":
    for p in main():
        print(Path(p).name)
