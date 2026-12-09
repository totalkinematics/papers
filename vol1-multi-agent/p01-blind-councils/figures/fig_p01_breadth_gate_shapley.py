#!/usr/bin/env python3
"""fig_p01_breadth_gate_shapley: breadth against gate stringency across the
seven council subsets, and exact three-player Shapley attribution (Figure 5).

Caption (fig:p01_breadth_gate_shapley, Section 5), canonical blind cohort
(n = 176 identical-commit triplets):
  a  council-relative Critical/Major coverage gamma_C(S) (upper dot strip,
     out of 139 flagged rounds) aligned above unanimous PASS_10 gate
     openings (lower bar strip, out of 176 rounds) for all seven subsets S;
     adding Opus to {N, C} adds 6/139 C/M rounds (95.7% to 100.0%) and closes
     all 10 remaining contested gate openings (10 -> 0);
  b  exact three-player Shapley shares phi_m(v) over the four
     council-relative targets: Opus leads Non-pass gate (39.2%) and
     Strict-defect explicit (37.3%), Carbon leads Critical/Major (50.5%) and
     Neon leads Critical-only (47.3%).

Provenance: every count, percentage, Wilson 95% interval and Shapley share is
recomputed from the locked ledger (p01_common.Corpus) and asserted against
tab:p01_subset_coverage and tab:p01_shapley. Within each subset size the
columns of panel a are ordered by increasing C/M coverage, which places N+C
next to N+C+O. Gate openings are the table's contested-pass counts: rounds on
which every seat of S awards 10/10 (no blind round is unanimous 10/10/10).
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

NAME = "fig_p01_breadth_gate_shapley"
WIDTH = "text"
HEIGHT = 4.95

FS_ = frozenset

# ---------------------------------------------------------------------------
# Manuscript values (all recomputed and asserted)
# ---------------------------------------------------------------------------
# tab:p01_subset_coverage, Crit/Maj Cov. (/139): count, %, Wilson 95% (%).
COVER_CM = {
    "N": (92, 66.2, 58.0, 73.5), "C": (118, 84.9, 78.0, 89.9), "O": (57, 41.0, 33.2, 49.3),
    "NC": (133, 95.7, 90.9, 98.0), "NO": (104, 74.8, 67.0, 81.3),
    "CO": (131, 94.2, 89.1, 97.1), "NCO": (139, 100.0, 97.3, 100.0),
}
# tab:p01_subset_coverage, Contested-Pass Rate (/176): count, %, Wilson 95% (%).
# These intervals are not plotted; values match the exact rounded table entries.
GATE = {
    "N": (23, 13.1, 8.9, 18.8), "C": (21, 11.9, 7.9, 17.6), "O": (1, 0.6, 0.1, 3.1),
    "NC": (10, 5.7, 3.1, 10.1), "NO": (0, 0.0, 0.0, 2.1), "CO": (0, 0.0, 0.0, 2.1),
    "NCO": (0, 0.0, 0.0, 2.1),
}
# tab:p01_subset_coverage, Def. Explicit (/174) and Crit Cov. (/25) counts.
EXPLICIT = {"N": 153, "C": 154, "O": 168, "NC": 166, "NO": 172, "CO": 172, "NCO": 174}
CRIT = {"N": 15, "C": 9, "O": 8, "NC": 19, "NO": 21, "CO": 16, "NCO": 25}
# tab:p01_shapley: label, predicate on one review, |T|, Seat 1, Delta Seat 2,
# Delta Seat 3 (all %), and (phi_N, phi_C, phi_O) in %.
TARGETS = (
    ("Non-pass gate", lambda r: r.score < 10, 176, 91.5, 6.6, 1.9, (30.1, 30.7, 39.2)),
    ("Strict-defect", lambda r: r.strict_defects > 0, 174, 91.0, 6.7, 2.3, (31.2, 31.5, 37.3)),
    ("Critical/Major", lambda r: r.cm > 0, 139, 64.0, 24.2, 11.8, (31.4, 50.5, 18.1)),
    ("Critical-only", lambda r: r.crit > 0, 25, 42.7, 32.0, 25.3, (47.3, 25.3, 27.3)),
)
COLUMN_ORDER = ("O", "N", "C", "NO", "CO", "NC", "NCO")


def _key(s):
    return "".join(m for m in pc.SEATS if m in s)


def _same_1dp(value, expected, what):
    """Table entries are printed to one decimal."""
    if "%.1f" % value != "%.1f" % expected:
        raise AssertionError("%s: recomputed %.4f, manuscript %.1f" % (what, value, expected))


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def compute(corpus):
    blind = corpus.blind
    assert len(blind) == 176

    n_cm, cm, _ = pc.coverage(blind, lambda r: r.cm > 0)
    assert n_cm == 139, n_cm
    gate = pc.gate_openings(blind)
    assert sum(all(v[m].score == 10 for m in pc.SEATS) for v in blind.values()) == 0
    cover, wil, opened = {}, {}, {}
    for s in pc.subsets():
        k = _key(s)
        count, pct, lo, hi = COVER_CM[k]
        assert cm[s] == count, (k, cm[s])
        _same_1dp(100.0 * cm[s] / n_cm, pct, "C/M coverage " + k)
        w = pc.wilson(cm[s], n_cm)
        _same_1dp(100.0 * w[0], lo, "C/M Wilson low " + k)
        _same_1dp(100.0 * w[1], hi, "C/M Wilson high " + k)
        g_count, g_pct, g_lo, g_hi = GATE[k]
        assert gate[s] == g_count, (k, gate[s])
        _same_1dp(100.0 * gate[s] / 176.0, g_pct, "contested-pass rate " + k)
        gw = pc.wilson(gate[s], 176)
        _same_1dp(100.0 * gw[0], g_lo, "contested-pass Wilson low " + k)
        _same_1dp(100.0 * gw[1], g_hi, "contested-pass Wilson high " + k)
        cover[k] = 100.0 * cm[s] / n_cm
        wil[k] = (100.0 * w[0], 100.0 * w[1])
        opened[k] = gate[s]

    order = sorted(pc.subsets(), key=lambda s: (len(s), cm[s], pc.subsets().index(s)))
    assert tuple(_key(s) for s in order) == COLUMN_ORDER, [_key(s) for s in order]
    # The caption's step: Opus added to the intra-family pair.
    nc, nco = FS_("NC"), FS_("NCO")
    assert cm[nco] - cm[nc] == 6 and gate[nc] == 10 and gate[nco] == 0
    _same_1dp(cover["NC"], 95.7, "N+C coverage")
    _same_1dp(cover["NCO"], 100.0, "N+C+O coverage")

    shapley = []
    for label, pred, n_t, seat1, d2, d3, phi_ref in TARGETS:
        n, counts, phi = pc.coverage(blind, pred)
        assert n == n_t, (label, n)
        v = {s: 100.0 * counts[s] / n for s in counts}
        singles = [v[s] for s in pc.subsets() if len(s) == 1]
        pairs = [v[s] for s in pc.subsets() if len(s) == 2]
        _same_1dp(sum(singles) / 3.0, seat1, "Seat 1, " + label)
        _same_1dp(sum(pairs) / 3.0 - sum(singles) / 3.0, d2, "Delta Seat 2, " + label)
        _same_1dp(100.0 - sum(pairs) / 3.0, d3, "Delta Seat 3, " + label)
        pct = {m: 100.0 * phi[m] for m in pc.SEATS}
        for m, ref in zip(pc.SEATS, phi_ref):
            _same_1dp(pct[m], ref, "phi_%s, %s" % (m, label))
        pc.assert_close(sum(pct.values()), 100.0, 1e-9, "Shapley efficiency, " + label)
        if label == "Strict-defect":
            assert {_key(s): c for s, c in counts.items()} == EXPLICIT, counts
        if label == "Critical-only":
            assert {_key(s): c for s, c in counts.items()} == CRIT, counts
        shapley.append({"label": label, "n": n, "phi": pct,
                        "leader": max(pc.SEATS, key=lambda m: pct[m])})
    assert [t["leader"] for t in shapley] == ["O", "O", "C", "N"]
    return {"cover": cover, "wilson": wil, "gate": opened, "n_cm": n_cm,
            "step": (cm[nco] - cm[nc], gate[nc], gate[nco]), "shapley": shapley}


# ---------------------------------------------------------------------------
# Layout (inches, origin at the lower-left corner of the page; 4.6 in measure)
# ---------------------------------------------------------------------------
X_L = 0.06
Y_LETTER_A = HEIGHT - 0.13
Y_LETTER_B = 2.18
HALO = dict(boxstyle="square,pad=0.12", facecolor="#FFFFFF", edgecolor="none")
HALO_NEAR = 0.05                     # halo a coverage label only if a grid line is this close (in)
BLOCK_PAD = 0.015                    # white ground behind the step annotation (in)
GAP_TXT = 0.035                      # mark edge -> label
MS = 4.6                             # dot size (pt)
R_MARK = MS / 72.0 / 2.0

# Panel a (top): coverage dots over gate bars over the membership matrix.
A0 = 0.56                            # left edge of both strips (y axes)
PITCH, GROUP_GAP = 0.48, 0.12
U_TOP, U_BOT = HEIGHT - 0.27, 3.70   # coverage strip
U_LIM, U_TICKS = (30.0, 104.0), (40, 60, 80, 100)
Y_LOWER_HEAD = 3.54                  # baseline of the gate-strip header
L_TOP, L_BOT = 3.38, 2.98            # gate strip
L_LIM, L_TICKS = (0.0, 25.0), (0, 10, 20)
ROW_Y = {"N": 2.85, "C": 2.73, "O": 2.61}
BRACKET_Y = 2.52
BAR_W = 0.18
LW_WHISKER = 0.9

SUB_DY = -0.022                      # vertical shift (in) for 7 pt subscripts
HEAD_LOWER = "unanimous 10/10 gate openings (rounds of 176)"
WHISKER_NOTE = "Wilson 95% CI"           # key for the whiskers, right end of the header line

# Panel b (bottom): grouped Shapley bars.
B_X0 = 0.26
B_AX1 = 4.30
B_TOP, B_BOT = 2.04, 0.38
B_LIM, B_TICKS = (0.0, 60.0), (0, 20, 40, 60)
BAR_PITCH, BAR_T = 0.115, 0.08
LETTER_GAP = 0.05                    # seat letter -> bar origin


def seat_colour(k):
    return pc.SEAT_COLOUR[k] if len(k) == 1 else tk.SLATEDEEP


def column_x():
    xs, x = {}, A0
    for deg in (1, 2, 3):
        for k in (k for k in COLUMN_ORDER if len(k) == deg):
            xs[k] = x + PITCH / 2.0
            x += PITCH
        x += GROUP_GAP
    return xs, x - GROUP_GAP


def uy(v):
    return U_BOT + (v - U_LIM[0]) / (U_LIM[1] - U_LIM[0]) * (U_TOP - U_BOT)


def ly(v):
    return L_BOT + (v - L_LIM[0]) / (L_LIM[1] - L_LIM[0]) * (L_TOP - L_BOT)


def strip_axes(fig, x0, x1, y0, y1, lim, ticks):
    ax = pc.axes_in(fig, x0, y0, x1 - x0, y1 - y0)
    ax.set_xlim(x0, x1)
    ax.set_ylim(*lim)
    ax.set_xticks([])
    ax.set_yticks(ticks)
    pc.finish_axes(ax, grid="y")
    ax.tick_params(axis="x", length=0)
    return ax


def needs_halo(v):
    """A label's halo also blanks the grid above and below its digits (the
    font's ascender box is taller than the figures), so only labels that a
    grid line actually crosses get one."""
    return any(abs(uy(t) - uy(v)) <= HALO_NEAR for t in U_TICKS)


def dot(cv, x, y, colour, zorder=7):
    cv.plot([x], [y], linestyle="none", marker="o", markersize=MS, markeredgewidth=0.0,
            color=colour, zorder=zorder)


def panel_a(fig, cv, data):
    xs, a1 = column_x()
    strip_axes(fig, A0, a1, U_BOT, U_TOP, U_LIM, U_TICKS)
    strip_axes(fig, A0, a1, L_BOT, L_TOP, L_LIM, L_TICKS)
    pc.rich(cv, A0, Y_LETTER_A,
            [("C/M coverage ", {"fontsize": pc.FS}),
             ("\u03b3", {"fontsize": pc.FS, "fontstyle": "italic"}),
             ("C", {"fontsize": pc.FS_SMALL, "fontstyle": "italic", "dy": SUB_DY}),
             ("(", {"fontsize": pc.FS}),
             ("S", {"fontsize": pc.FS, "fontstyle": "italic"}),
             (") (% of 139 rounds)", {"fontsize": pc.FS})],
            ha="left")
    pc.text(cv, a1, Y_LETTER_A, WHISKER_NOTE, ha="right", color=tk.SLATE)
    pc.text(cv, A0, Y_LOWER_HEAD, HEAD_LOWER, size=pc.FS)

    labels = []
    for k in COLUMN_ORDER:
        x, c = xs[k], seat_colour(k)
        lo, hi = data["wilson"][k]
        cv.plot([x, x], [uy(lo), uy(hi)], color=c, lw=LW_WHISKER, linestyle="-",
                solid_capstyle="butt", zorder=6)
        dot(cv, x, uy(data["cover"][k]), c)
        halo = {"bbox": HALO} if needs_halo(data["cover"][k]) else {}
        labels.append(pc.text_mid(cv, x + R_MARK + GAP_TXT, uy(data["cover"][k]),
                                  "%.1f" % data["cover"][k], zorder=8, **halo))
        n = data["gate"][k]
        if n:
            cv.add_patch(_rect(x - BAR_W / 2.0, L_BOT, BAR_W, ly(n) - L_BOT, c))
        pc.text(cv, x, ly(n) + 0.025, str(n), ha="center", va="baseline", zorder=8)

    # The caption's step: Opus added to N+C.
    plus, before, after = data["step"]
    lines = ("adding Opus to N+C:", "C/M +%d of %d" % (plus, data["n_cm"]),
             "openings %d \u2192 %d" % (before, after))
    xm = 0.5 * (xs["NC"] + xs["NCO"])
    block = [pc.text_mid(cv, xm, uy(81.0 - 10.0 * i), s, ha="center", zorder=8)
             for i, s in enumerate(lines)]
    # One white ground behind the whole block, so the grid lines it crosses
    # stop at a common edge instead of leaving stubs beside the short lines.
    ext = [pc.extent_in(t) for t in block]
    bx0, by0 = min(e[0] for e in ext) - BLOCK_PAD, min(e[1] for e in ext) - BLOCK_PAD
    bx1, by1 = max(e[2] for e in ext) + BLOCK_PAD, max(e[3] for e in ext) + BLOCK_PAD
    from matplotlib.patches import Rectangle
    cv.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, facecolor="#FFFFFF",
                           edgecolor="none", linewidth=0.0, zorder=7))
    for k in COLUMN_ORDER:                     # the ground must not hide any mark
        lo, hi = data["wilson"][k]
        y = uy(data["cover"][k])
        if bx0 - R_MARK < xs[k] < bx1 + R_MARK:
            assert min(uy(lo), y - R_MARK) > by1 or max(uy(hi), y + R_MARK) < by0, k

    # Membership matrix (rows in seat order, as in panel b and Figure 1).
    for m in pc.SEATS:
        pc.text_mid(cv, X_L, ROW_Y[m], pc.SEAT_NAME[m])
    for k in COLUMN_ORDER:
        ys = [ROW_Y[m] for m in pc.SEATS if m in k]
        if len(ys) > 1:
            cv.plot([xs[k], xs[k]], [min(ys), max(ys)], color=tk.SLATEDEEP, lw=1.0,
                    linestyle="-", solid_capstyle="butt", zorder=6)
        for m in pc.SEATS:
            member = m in k
            cv.plot([xs[k]], [ROW_Y[m]], linestyle="none", marker="o", markersize=4.4,
                    markeredgewidth=0.0, color=pc.SEAT_COLOUR[m] if member else tk.HAIR,
                    zorder=7 if member else 6)
    for deg, word in ((1, "1 seat"), (2, "2 seats"), (3, "all 3")):
        cols = [xs[k] for k in COLUMN_ORDER if len(k) == deg]
        xa, xb = min(cols) - 0.06, max(cols) + 0.06
        cv.plot([xa, xa, xb, xb], [BRACKET_Y + 0.03, BRACKET_Y, BRACKET_Y, BRACKET_Y + 0.03],
                color=tk.SLATEDEEP, lw=pc.LW_AXIS, linestyle="-", solid_joinstyle="miter",
                zorder=6)
        pc.text(cv, 0.5 * (xa + xb), BRACKET_Y - 0.105, word, ha="center")
    return xs, a1, labels, block


def _rect(x, y, w, h, colour):
    from matplotlib.patches import Rectangle
    return Rectangle((x, y), w, h, facecolor=colour, edgecolor="none", linewidth=0.0,
                     zorder=4)


def panel_b(fig, cv, data):
    label_w = max(pc.text_width_in(cv, t["label"], fontsize=pc.FS) for t in data["shapley"])
    letter_w = max(pc.text_width_in(cv, m) for m in pc.SEATS)
    x_letters = B_X0 + label_w + 0.14 + letter_w       # right edge of the seat letters
    b0 = x_letters + LETTER_GAP

    def X(v):
        assert B_LIM[0] <= v <= B_LIM[1], v
        return b0 + (v - B_LIM[0]) / (B_LIM[1] - B_LIM[0]) * (B_AX1 - b0)

    ax = pc.axes_in(fig, b0, B_BOT, B_AX1 - b0, B_TOP - B_BOT)
    ax.set_xlim(*B_LIM)
    ax.set_ylim(B_BOT, B_TOP)
    ax.set_xticks(B_TICKS)
    ax.set_yticks([])
    pc.finish_axes(ax, grid="x")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    tick_bot = min(t.get_window_extent(renderer).y0 / fig.dpi
                   for t in ax.get_xticklabels() if t.get_visible() and t.get_text())
    y_xl = tick_bot - 3.0 / 72.0 - pc.CAP_EM * pc.FS / 72.0
    pc.rich(cv, 0.5 * (b0 + B_AX1), y_xl,
            [("Shapley share ", {"fontsize": pc.FS}),
             ("\u03d5", {"fontsize": pc.FS, "fontstyle": "italic"}),
             ("m", {"fontsize": pc.FS_SMALL, "fontstyle": "italic", "dy": SUB_DY}),
             (" (%)", {"fontsize": pc.FS})],
            ha="center")

    n_groups = len(data["shapley"])
    span = 2 * BAR_PITCH + BAR_T
    gap = (B_TOP - B_BOT - 0.08 - n_groups * span) / (n_groups - 1)
    for i, t in enumerate(data["shapley"]):
        y_mid = B_TOP - 0.04 - span / 2.0 - i * (span + gap)
        pc.text_mid(cv, B_X0, y_mid + 0.068, t["label"], size=pc.FS)
        pc.text_mid(cv, B_X0, y_mid - 0.068, "$n$ = %d" % t["n"], color=tk.SLATE)
        for j, m in enumerate(pc.SEATS):
            y = y_mid + (1 - j) * BAR_PITCH
            v = t["phi"][m]
            cv.add_patch(_rect(X(0.0), y - BAR_T / 2.0, X(v) - X(0.0), BAR_T,
                               pc.SEAT_COLOUR[m]))
            pc.text_mid(cv, x_letters, y, m, ha="right", color=tk.SLATEDEEP)
            pc.text_mid(cv, X(v) + GAP_TXT, y, "%.1f" % v, bbox=HALO, zorder=8,
                        fontweight="bold" if m == t["leader"] else "normal")
    return b0, gap


def draw(data):
    fig = pc.new_figure(HEIGHT, WIDTH)
    cv = pc.canvas(fig)
    xs, a1, labels, block = panel_a(fig, cv, data)
    b0, gap = panel_b(fig, cv, data)
    pc.panel_letter(cv, X_L, Y_LETTER_A, "a")
    pc.panel_letter(cv, X_L, Y_LETTER_B, "b")
    # The step annotation stays inside the coverage strip, under the two dots.
    pc.assert_inside(block, (A0, U_BOT, a1 + 0.25, uy(88.0)), pad=(0.0, 0.0),
                     what="coverage strip below the N+C dots")
    return fig, {"a1": a1, "b0": b0, "gap": gap, "xs": xs}


def main():
    pc.setup_style()
    import matplotlib.pyplot as plt
    data = compute(pc.Corpus())
    fig, info = draw(data)
    pc.audit_text(fig, verbose=True)
    paths = tk.save_tk_fig(fig, pc.out_stem(NAME))
    plt.close(fig)
    print("panel a right %.3f in; panel b bar origin %.3f in; group gap %.3f in"
          % (info["a1"], info["b0"], info["gap"]))
    return paths


if __name__ == "__main__":
    for p in main():
        print(Path(p).name)
