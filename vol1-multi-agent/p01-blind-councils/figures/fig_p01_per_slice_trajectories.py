#!/usr/bin/env python3
"""fig_p01_per_slice_trajectories: per-slice score trajectories across the 12
multi-round engineering slices (appendix figure).

Caption (fig:p01_per_slice_trajectories, Appendix):
  Per-slice score trajectories across all 12 multi-round engineering slices
  (n = 192 complete triplets). Filled markers denote blind-protocol rounds and
  open markers denote pre-blind rounds; the single-round blind re-audit
  control (tk1/power-bom-docs-blind, 7/7/9 on 55b916e) is omitted from the
  grid. No trend lines are fitted; non-monotonic round-to-round fluctuations
  and late-round divergence in long firmware slices (hand1/firmware-app
  R25-R31, dog1/firmware-pi-sim-app R22-R31) are directly visible.

Encoding: one small multiple per slice in figure order (repository order, then
slice name); x is the slice round, y the seat score on the 0-10 rubric. Only
complete triplets are drawn, so a seat's line breaks at the three incomplete
rounds that fall inside a slice's span. Seats are dodged horizontally by 28% of
the panel's round spacing, capped at 2.4 pt (1.16-1.20 pt in the three long
firmware panels, 1.84 pt in the two 20-round tk1 panels), so tied scores stay
distinguishable (Neon left, Carbon centre, Opus right); the dodge is not data.
Fill follows each review's protocol status as Section 3 classifies it: filled
is protocol-blind, open is anchored (pre-blind). The keyword false positive
hand1/cad-guide R1 (0/3 seats blind, dagger) is therefore open, and the hybrid
dog1/firmware-pi-sim-app R4 is open for Neon and Carbon and filled for Opus
(labelled in the panel; its glyph trio is in the key). Open markers are drawn
one stroke width smaller so that they do not read larger than filled ones.
Shaded spans are the two late-round divergence windows that the caption names.

Provenance: every point is a complete triplet of the locked ledger
(p01_common.Corpus). Per-slice review, triplet, blind and strict counts, seat
means, mean within-triplet spreads and 10/10 counts are asserted against
tab:p01_per_slice, including its total row. The table's seat means average all
logged reviews of a seat, including its reviews in incomplete rounds;
tk1/cad-spec Neon (82/11 = 7.4545) is printed 7.46, a double rounding, and is
the one mean checked to 0.006 instead of 0.005. The two boundary rounds are
checked against the ledger notes and Section 3, and hand1/firmware-app R26,
R28 and R31 against Section 7.
"""
from __future__ import annotations

import sys
from collections import OrderedDict
from pathlib import Path

sys.dont_write_bytecode = True
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import p01_common as pc  # noqa: E402
import tk_plot_style as tk  # noqa: E402

NAME = "fig_p01_per_slice_trajectories"
WIDTH = "wide"

# ---------------------------------------------------------------------------
# Manuscript values (all recomputed and asserted)
# ---------------------------------------------------------------------------
# tab:p01_per_slice: Revs, Triplets (B/S), Mean N/C/O, Spread, 10/10 N/C/O.
PER_SLICE = OrderedDict([
    (("tk1", "cad-spec"), (33, 11, 10, 10, ("7.45", "7.73", "6.73"), "2.36", (0, 0, 0))),
    (("tk1", "control-skills"), (27, 9, 8, 8, ("6.78", "7.33", "5.67"), "2.00", (0, 0, 0))),
    (("tk1", "power-bom-docs"), (60, 19, 17, 17, ("8.19", "8.30", "8.63"), "1.32", (3, 3, 1))),
    (("tk1", "power-bom-docs-blind"), (3, 1, 1, 1, ("7.00", "7.00", "9.00"), "2.00", (0, 0, 0))),
    (("tk1", "sim-kinebench-ios"), (60, 20, 19, 19, ("8.60", "8.20", "8.75"), "1.05", (1, 1, 0))),
    (("hand1", "cad-guide"), (39, 13, 13, 12, ("7.38", "8.23", "8.00"), "1.54", (0, 2, 0))),
    (("hand1", "firmware-app"), (92, 30, 27, 27, ("9.00", "8.42", "8.47"), "1.40", (11, 4, 0))),
    (("glove1", "cad-docs"), (31, 10, 9, 9, ("7.09", "7.80", "7.90"), "1.40", (0, 0, 0))),
    (("glove1", "firmware-app"), (94, 30, 27, 27, ("9.09", "8.71", "8.97"), "0.93", (8, 6, 1))),
    (("dog1", "cad-docs"), (24, 8, 7, 7, ("7.25", "8.00", "7.50"), "0.88", (0, 1, 0))),
    (("dog1", "firmware-pi-sim-app"), (91, 30, 28, 27, ("8.45", "8.43", "8.63"), "1.17", (7, 8, 0))),
    (("robotics-builds", "full"), (27, 9, 9, 9, ("7.56", "7.78", "7.22"), "1.00", (0, 1, 0))),
    (("site", "site-full"), (9, 3, 1, 1, ("9.33", "8.67", "8.67"), "1.00", (1, 1, 0))),
])
TOTAL_ROW = (590, 193, 176, 174, ("8.27", "8.25", "8.24"), "1.30", (31, 27, 2))
DOUBLE_ROUNDED = set()
N_TRIPLETS = 192                                     # caption
CONTROL_SCORES = (7, 7, 9)                           # caption: 7/7/9 on 55b916e
# Caption: late-round divergence windows in the long firmware slices.
LATE = OrderedDict([(("hand1", "firmware-app"), (25, 31)),
                    (("dog1", "firmware-pi-sim-app"), (22, 31))])
# Section 7 (hand1/firmware-app): R26 Opus 3, R28 10/8/9, R31 8/8/7.
SEC7 = {26: {"O": 3}, 28: (10, 8, 9), 31: (8, 8, 7)}
# Section 3 boundary rounds: hand1/cad-guide R1 7/8/7 matched BLIND only via
# Carbon's "blind crimp well" (0/3 seats protocol-blind); dog1/firmware-pi-sim-app
# R4 10/10/7 on 1c56657, Neon and Carbon anchored, Opus blind.
KFP_SCORES = (7, 8, 7)
HYBRID_SCORES = (10, 10, 7)

# Ledger facts asserted for the reader (not printed in the manuscript): the
# incomplete rounds that fall inside a slice's plotted span.
GAPS = {("tk1", "power-bom-docs"): (10,), ("hand1", "firmware-app"): (16,),
        ("glove1", "firmware-app"): (10,)}


def seat_blind(corpus, key, seat):
    """Protocol status of one review, as Section 3 classifies the rounds."""
    if key in corpus.strict:
        return True
    if key in corpus.preblind or key == pc.KEYWORD_FALSE_POSITIVE:
        return False
    if key == pc.HYBRID_ROUND:
        return seat == "O"
    raise AssertionError("unclassified round %r" % (key,))


HALF = 0.005 + 1e-9            # half a unit in the second decimal (0.875 prints 0.88)


def compute(corpus):
    """Per-slice series of the 12 multi-round slices, with every table check."""
    seats = pc.SEATS
    assert corpus.slices() == list(PER_SLICE), corpus.slices()

    def check_block(what, rv, keys, row):
        revs, trip, nb, ns, means, spread, tens = row
        assert len(rv) == revs, (what, len(rv), revs)
        assert len(keys) == trip, (what, len(keys), trip)
        assert sum(k in corpus.blind for k in keys) == nb, what
        assert sum(k in corpus.strict for k in keys) == ns, what
        for m, exp in zip(seats, means):
            v = [r.score for r in rv if r.seat == m]
            mean = sum(v) / float(len(v))
            if (what, m) in DOUBLE_ROUNDED:
                assert abs(mean - float(exp)) > HALF, (what, m, mean)
                pc.assert_close(mean, exp, 0.006, "%s mean %s (double rounded)" % (what, m))
            else:
                pc.assert_close(mean, exp, HALF, "%s mean %s" % (what, m))
        sp = sum(max(corpus.complete[k][m].score for m in seats)
                 - min(corpus.complete[k][m].score for m in seats) for k in keys) / len(keys)
        pc.assert_close(sp, spread, HALF, "%s spread" % (what,))
        got = tuple(sum(r.score == 10 for r in rv if r.seat == m) for m in seats)
        assert got == tens, (what, got, tens)

    for s, row in PER_SLICE.items():
        rv = [r for r in corpus.reviews if (r.repo, r.slice) == s]
        check_block(s, rv, pc.slice_triplets(corpus, s), row)
    check_block("total", list(corpus.reviews), list(corpus.complete), TOTAL_ROW)

    # The control is the one slice left out (caption).
    ctl = corpus.complete[pc.CONTROL_ROUND]
    assert tuple(ctl[m].score for m in seats) == CONTROL_SCORES
    assert {ctl[m].sha[:7] for m in seats} == {pc.AB_COMMIT}
    assert pc.slice_triplets(corpus, pc.CONTROL_SLICE) == [pc.CONTROL_ROUND]

    # Boundary rounds from the ledger notes (Section 3).
    kfp, hyb = corpus.complete[pc.KEYWORD_FALSE_POSITIVE], corpus.complete[pc.HYBRID_ROUND]
    assert tuple(kfp[m].score for m in seats) == KFP_SCORES
    assert [m for m in seats if "blind" in kfp[m].note.lower()] == ["C"]
    assert "blind crimp well" in kfp["C"].note.lower()
    assert tuple(hyb[m].score for m in seats) == HYBRID_SCORES
    assert [m for m in seats if "blind" in hyb[m].note.lower()] == ["O"]

    panels, n_fill, n_open, n_mixed = [], 0, 0, 0
    for s in pc.multi_round_slices(corpus):
        keys = pc.slice_triplets(corpus, s)
        rounds = [k[2] for k in keys]
        gaps = tuple(sorted(set(range(rounds[0], rounds[-1] + 1)) - set(rounds)))
        assert gaps == GAPS.get(s, ()), (s, gaps)
        assert all(s + (g,) in corpus.incomplete for g in gaps), s
        blind = {m: [seat_blind(corpus, k, m) for k in keys] for m in seats}
        for i in range(len(keys)):
            flags = {blind[m][i] for m in seats}
            n_fill += flags == {True}
            n_open += flags == {False}
            n_mixed += len(flags) == 2
        panels.append({
            "slice": s, "rounds": rounds, "gaps": gaps, "blind": blind,
            "scores": {m: [corpus.complete[k][m].score for k in keys] for m in seats},
            "late": LATE.get(s),
        })
    assert len(panels) == 12
    assert sum(len(p["rounds"]) for p in panels) == N_TRIPLETS
    # 174 strict triplets less the control; 17 pre-blind plus the keyword false
    # positive (the clean pre-blind cohort of 18); the hybrid.
    assert pc.CONTROL_ROUND in corpus.strict
    assert (n_fill, n_open, n_mixed) == (len(corpus.strict) - 1, len(corpus.preblind) + 1, 1)
    assert (n_fill, n_open, n_mixed) == (173, 18, 1)

    by = {p["slice"]: p for p in panels}
    for s, (a, b) in LATE.items():
        assert by[s]["rounds"][-1] == b and a in by[s]["rounds"], s
    h = by[("hand1", "firmware-app")]
    at = {r: {m: h["scores"][m][i] for m in seats} for i, r in enumerate(h["rounds"])}
    assert at[26]["O"] == SEC7[26]["O"]
    assert tuple(at[28][m] for m in seats) == SEC7[28]
    assert tuple(at[31][m] for m in seats) == SEC7[31]

    lo = min(min(p["scores"][m]) for p in panels for m in seats)
    hi = max(max(p["scores"][m]) for p in panels for m in seats)
    assert (lo, hi) == (3, 10), (lo, hi)
    return {"panels": panels, "counts": (n_fill, n_open, n_mixed)}


# ---------------------------------------------------------------------------
# Layout (inches)
# ---------------------------------------------------------------------------
X_L, X_R = 0.40, 6.44            # outer plot edges of the 3 x 4 grid
GAP_X = 0.20                     # between panel columns
PW = (X_R - X_L - 2 * GAP_X) / 3.0
PH = 0.70                        # plot height
ROW_GAP = 0.36                   # plot bottom of one row to plot top of the next
PITCH = PH + ROW_GAP
BOTTOM = 0.37                    # plot bottom of the last row
TOP_BAND = 0.45                  # key block above the first plot top
HEIGHT = round(BOTTOM + 3 * PITCH + PH + TOP_BAND, 2)
TOP0 = HEIGHT - TOP_BAND
TITLE_DY = 0.060                 # panel title baseline above the plot top
PAD_X = 0.075                    # first and last round inset from the panel edges
KEY_C = (HEIGHT - 0.075, HEIGHT - 0.210)   # cap centres of the two key lines
YLIM = (2.4, 10.6)
YTICKS = (4, 6, 8, 10)

# Seats are dodged sideways by a fraction of the panel's round spacing, capped,
# so tied scores stay distinguishable without a marker drifting towards the
# next round: 1.16-1.20 pt in the three long firmware panels, 1.84 pt in the two
# 20-round tk1 panels and the 2.4 pt cap in the seven short ones.
SEAT_SIDE = {"N": -1, "C": 0, "O": 1}
DODGE_FRAC, DODGE_MAX_PT = 0.28, 2.4
LW_SEAT = pc.LW_DATA
LW_SEAT_DENSE = pc.LW_DATA
MS = {"N": 2.9, "C": 2.6, "O": 3.2}
MS_DENSE = {"N": 1.85, "C": 1.65, "O": 2.05}
MEW_OPEN, MEW_FILLED, EDGE_FILLED = 0.55, 0.35, tk.PAPER
MEW_OPEN_DENSE, MEW_FILLED_DENSE = 0.42, 0.22
# An open marker's stroke is centred on its outline, so it is drawn one stroke
# width smaller: its outer edge then sits at the nominal size, between the
# coloured disc (MS - 0.35) and the white rim (MS + 0.35) of a filled marker,
# and open (anchored) rounds do not read larger than blind ones.
MS_OPEN = {m: v - MEW_OPEN for m, v in MS.items()}
MS_OPEN_DENSE = {m: v - MEW_OPEN_DENSE for m, v in MS_DENSE.items()}
BAND = tk.GRID
SAMPLE_W, TRIO_DX = 0.26, 0.075
ITEM_GAP, GROUP_GAP = 0.17, 0.16
SWATCH = (0.17, 0.095)


def round_ticks(r0, r1):
    span = r1 - r0
    if span <= 3:
        return list(range(r0, r1 + 1))
    if span <= 12:
        return list(range(r0, r1 + 1, 2))
    first = 5 * ((r0 + 4) // 5)
    return list(range(first, r1 + 1, 5))


def to_in(ax, x, y, dx_pt=0.0):
    fig = ax.figure
    px, py = ax.transData.transform((x, y))
    return px / fig.dpi + dx_pt / 72.0, py / fig.dpi


def seat_marker(ax_or_cv, xs, ys, m, filled, zorder, dense=False, **kw):
    c = pc.SEAT_COLOUR[m]
    ms_map = MS_DENSE if dense else MS
    ms_open_map = MS_OPEN_DENSE if dense else MS_OPEN
    mew_f = MEW_FILLED_DENSE if dense else MEW_FILLED
    mew_o = MEW_OPEN_DENSE if dense else MEW_OPEN
    return ax_or_cv.plot(xs, ys, ls="none", marker=pc.SEAT_MARKER[m],
                         ms=ms_map[m] if filled else ms_open_map[m],
                         mfc=c if filled else tk.PAPER, mec=EDGE_FILLED if filled else c,
                         mew=mew_f if filled else mew_o, zorder=zorder, clip_on=False,
                         **kw)


def panel(fig, cv, p, x0, y_top, show_y):
    import matplotlib.transforms as mtransforms
    nan = float("nan")
    ax = pc.axes_in(fig, x0, y_top - PH, PW, PH)
    rounds = p["rounds"]
    r0, r1 = rounds[0], rounds[-1]
    pad = PAD_X * (r1 - r0) / (PW - 2 * PAD_X)
    ax.set_xlim(r0 - pad, r1 + pad)
    dense = (r1 - r0) >= 20
    dodge_frac = 0.24 if dense else DODGE_FRAC
    dodge = min(DODGE_MAX_PT, dodge_frac * PW * 72.0 / (r1 - r0 + 2 * pad))
    ax.set_ylim(*YLIM)
    ax.set_yticks(YTICKS)
    ax.set_xticks(round_ticks(r0, r1))
    pc.finish_axes(ax, grid="y")
    ax.tick_params(labelleft=show_y)
    band = None
    if p["late"]:
        a, b = p["late"]
        band = (a - 0.5, r1 + pad)
        ax.axvspan(band[0], band[1], facecolor=BAND, edgecolor="none", lw=0.0, zorder=0.2)
    idx = {r: i for i, r in enumerate(rounds)}
    xs = list(range(r0, r1 + 1))
    lw = LW_SEAT_DENSE if dense else LW_SEAT
    for k, m in enumerate(pc.SEATS):
        trans = mtransforms.offset_copy(ax.transData, fig=fig, x=SEAT_SIDE[m] * dodge, y=0.0,
                                        units="points")
        ys = [p["scores"][m][idx[r]] if r in idx else nan for r in xs]
        ax.plot(xs, ys, color=pc.SEAT_COLOUR[m], ls=pc.SEAT_LS[m], lw=lw, transform=trans,
                zorder=2, clip_on=False)
        for filled in (False, True):
            pts = []
            for i, r in enumerate(rounds):
                if p["blind"][m][i] != filled:
                    continue
                sc = p["scores"][m][i]
                # In dense 30-round firmware panels, draw every pre-blind/hybrid
                # open marker plus endpoints, gap neighbours, extremes (10 or <=4),
                # and every 3rd blind round so markers do not merge into a band.
                if dense and filled:
                    keep_pt = (
                        r in (r0, r1)
                        or (r - 1) in p["gaps"]
                        or (r + 1) in p["gaps"]
                        or sc == 10
                        or sc <= 4
                        or (r % 3 == 0)
                        or (p["slice"] == pc.HYBRID_ROUND[:2] and r == pc.HYBRID_ROUND[2])
                    )
                    if not keep_pt:
                        continue
                pts.append((r, sc))
            if pts:
                seat_marker(ax, [q[0] for q in pts], [q[1] for q in pts], m, filled,
                            3 + 0.1 * k, dense=dense, transform=trans)
    title = pc.text(cv, x0, y_top + TITLE_DY, "%s/%s" % p["slice"], size=pc.FS)
    label = None
    if band:
        bx0 = to_in(ax, band[0], 0)[0]
        bx1 = to_in(ax, band[1], 0)[0]
        # Flush right over the band, which runs to the panel's right edge.
        label = pc.text(cv, bx1, y_top + TITLE_DY, "R%d\u2013R%d" % p["late"],
                        color=tk.SLATEDEEP, ha="right")
        lx0, _, lx1, _ = pc.extent_in(label)
        assert lx0 > pc.extent_in(title)[2] + 0.08, p["slice"]
        assert bx0 <= lx0 and lx1 <= x0 + PW + 1e-3, p["slice"]
    return ax, title, label, dodge


def draw_key(cv):
    """Non-series encoding notes above the grid; the three seat curves are
    directly labelled inside the first panel (tk1/cad-spec)."""
    from matplotlib.patches import Rectangle
    runs = []
    yc = KEY_C[0]
    x = X_L
    # Glyph trios: every seat blind, every seat anchored, and the one hybrid
    # round (Neon and Carbon anchored, Opus blind), drawn as it is in the grid.
    trios = ((dict.fromkeys(pc.SEATS, True), "blind round"),
             (dict.fromkeys(pc.SEATS, False), "pre-blind round"),
             ({"N": False, "C": False, "O": True}, "hybrid round (N, C anchored; O blind)"))
    for fills, label in trios:
        for k, m in enumerate(pc.SEATS):
            seat_marker(cv, [x + 0.02 + k * TRIO_DX], [yc], m, fills[m], 7)
        t = pc.text_mid(cv, x + 0.02 + 2 * TRIO_DX + 0.065, yc, label)
        runs.append(t)
        x = pc.extent_in(t)[2] + ITEM_GAP + GROUP_GAP
    line1_r = x - ITEM_GAP - GROUP_GAP

    yc = KEY_C[1]
    x = X_L
    cv.add_patch(Rectangle((x, yc - SWATCH[1] / 2), SWATCH[0], SWATCH[1], facecolor=BAND,
                           edgecolor="none", lw=0.0, zorder=6))
    t = pc.text_mid(cv, x + SWATCH[0] + 0.05, yc, "late-round divergence")
    runs.append(t)
    x = pc.extent_in(t)[2] + ITEM_GAP + GROUP_GAP

    # Broken-line key glyph for incomplete rounds (mirrors the line breaks in panels).
    brk_w, brk_gap = 0.085, 0.060
    cv.plot([x, x + brk_w], [yc, yc], color=tk.SLATEDEEP, lw=1.0, solid_capstyle="butt", zorder=6)
    cv.plot([x + brk_w + brk_gap, x + 2 * brk_w + brk_gap], [yc, yc], color=tk.SLATEDEEP,
            lw=1.0, solid_capstyle="butt", zorder=6)
    cv.plot([x + brk_w, x + brk_w + brk_gap], [yc, yc], ls="none", marker="o", ms=2.0,
            mfc=tk.SLATEDEEP, mec=tk.SLATEDEEP, mew=0.0, zorder=7)
    t = pc.text_mid(cv, x + 2 * brk_w + brk_gap + 0.055, yc, "incomplete round (line break)")
    runs.append(t)
    x = pc.extent_in(t)[2] + ITEM_GAP + GROUP_GAP

    # Dagger glyph matching Figure 3's vocabulary for the keyword false positive.
    runs.append(pc.dagger(cv, x + 0.035, yc))
    t = pc.text_mid(cv, x + 0.095, yc, "keyword false positive (0/3 blind)")
    runs.append(t)
    line2_r = pc.extent_in(t)[2]
    return runs, (line1_r, line2_r)


def annotate(cv, axes, dodges):
    """Direct series labels on the first panel (tk1/cad-spec), dagger on the
    keyword false positive, and leader label on the hybrid round."""
    out = []
    halo = dict(boxstyle="square,pad=0.08", facecolor="#FFFFFF", edgecolor="none")

    # Direct series labels on panel 1 (tk1/cad-spec): wide separation at
    # Carbon R3 (8), Neon R4 (5) and Opus R7 (3); anchors clear the bottom
    # spine (y = 2.4) by >= 2 pt including the white halo.
    ax0 = axes[("tk1", "cad-spec")]
    d0 = dodges[("tk1", "cad-spec")]
    direct_specs = (
        ("C", 3, 8, (3.2, 9.85), "center", tk.INK),
        ("N", 4, 5, (4.35, 3.65), "center", tk.INK),
        ("O", 7, 3, (8.35, 3.70), "left", tk.INK),
    )
    for m, rx, ry, (lx, ly), ha, col in direct_specs:
        px, py = to_in(ax0, rx, ry, SEAT_SIDE[m] * d0)
        tx, ty = to_in(ax0, lx, ly)
        # Short straight leader from just outside marker edge to label anchor.
        dx, dy = tx - px, ty - py
        dist = (dx * dx + dy * dy) ** 0.5
        ux, uy = dx / dist, dy / dist
        sx, sy = px + 0.036 * ux, py + 0.036 * uy
        ex, ey = tx - 0.045 * ux, ty - 0.045 * uy
        cv.plot([sx, ex], [sy, ey], color=tk.SLATEDEEP, lw=pc.LW_LEADER, zorder=6,
                solid_capstyle="butt")
        out.append(pc.text_mid(cv, tx, ty, pc.SEAT_NAME[m], color=col, ha=ha,
                               bbox=halo, zorder=8))

    ax = axes[pc.KEYWORD_FALSE_POSITIVE[:2]]
    r = pc.KEYWORD_FALSE_POSITIVE[2]
    top = max(KFP_SCORES)
    assert KFP_SCORES[pc.SEATS.index("C")] == top        # the dagger sits over Carbon
    x, y = to_in(ax, r, top, SEAT_SIDE["C"] * dodges[pc.KEYWORD_FALSE_POSITIVE[:2]])
    out.append(pc.dagger(cv, x, y + 0.080))

    ax = axes[pc.HYBRID_ROUND[:2]]
    r = pc.HYBRID_ROUND[2]
    xm, ym = to_in(ax, r, HYBRID_SCORES[2], SEAT_SIDE["O"] * dodges[pc.HYBRID_ROUND[:2]])
    import math
    ang = math.radians(300.0)
    sx, sy = xm + 0.034 * math.cos(ang), ym + 0.034 * math.sin(ang)
    target = to_in(ax, r, 5.0)[1]
    length = (sy - target) / -math.sin(ang)
    ex, ey = sx + length * math.cos(ang), sy + length * math.sin(ang)
    cv.plot([sx, ex], [sy, ey], color=tk.SLATEDEEP, lw=pc.LW_LEADER, zorder=6,
            solid_capstyle="butt")
    out.append(pc.text_mid(cv, ex + 0.025, ey, "R4 hybrid", color=tk.SLATEDEEP))
    return out


def draw(data):
    fig = pc.new_figure(HEIGHT, WIDTH)
    cv = pc.canvas(fig)
    axes, titles, labels, tick_left, tick_bottom, dodges = {}, [], [], [], [], {}
    for i, p in enumerate(data["panels"]):
        row, col = divmod(i, 3)
        x0 = X_L + col * (PW + GAP_X)
        y_top = TOP0 - row * PITCH
        ax, title, label, dodges[p["slice"]] = panel(fig, cv, p, x0, y_top, show_y=(col == 0))
        axes[p["slice"]] = ax
        titles.append(title)
        if label is not None:
            labels.append(label)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for s, ax in axes.items():
        for t in ax.get_yticklabels():
            if t.get_visible() and t.get_text():
                tick_left.append(t.get_window_extent(renderer).x0 / fig.dpi)
        for t in ax.get_xticklabels():
            if t.get_visible() and t.get_text():
                tick_bottom.append(t.get_window_extent(renderer).y0 / fig.dpi)
    grid_bottom, grid_top = BOTTOM, TOP0
    xl_runs = pc.rich(cv, 0.5 * (X_L + X_R), min(tick_bottom) - 3.0 / 72 - pc.CAP_EM * pc.FS / 72,
                      [("slice round ", {"fontsize": pc.FS}),
                       ("r", {"fontsize": pc.FS, "fontstyle": "italic"})],
                      ha="center")
    yl = cv.text(min(tick_left) - 3.0 / 72, 0.5 * (grid_bottom + grid_top), "score (rubric points)",
                 fontsize=pc.FS, color=tk.INK, rotation=90, ha="right", va="center")
    key_runs, key_r = draw_key(cv)
    notes = annotate(cv, axes, dodges)
    fw, fh = fig.get_size_inches()
    pc.assert_inside(key_runs + titles + labels + xl_runs + [yl] + notes, (0, 0, fw, fh),
                     pad=(0.02, 0.01), what="page")
    assert max(key_r) <= X_R + 1e-3, key_r
    xl_ext = (min(pc.extent_in(t)[0] for t in xl_runs), min(pc.extent_in(t)[1] for t in xl_runs),
              max(pc.extent_in(t)[2] for t in xl_runs), max(pc.extent_in(t)[3] for t in xl_runs))
    return fig, {"key_r": key_r, "tick_left": min(tick_left), "tick_bottom": min(tick_bottom),
                 "xl": xl_ext, "yl": pc.extent_in(yl),
                 "dodge": (min(dodges.values()), max(dodges.values()))}


def main():
    pc.setup_style()
    import matplotlib.pyplot as plt
    data = compute(pc.Corpus())
    fig, info = draw(data)
    pc.audit_text(fig, verbose=True)
    paths = tk.save_tk_fig(fig, pc.out_stem(NAME))
    plt.close(fig)
    print("height %.2f in; panel %.3f x %.2f in; key right %.3f / %.3f in (limit %.2f)"
          % (HEIGHT, PW, PH, info["key_r"][0], info["key_r"][1], X_R))
    print("y label %.3f-%.3f in; x label baseline region %.3f-%.3f in; counts fill/open/mixed %s"
          % (info["yl"][0], info["yl"][2], info["xl"][1], info["xl"][3], data["counts"]))
    print("seat dodge %.2f-%.2f pt" % info["dodge"])
    return paths


if __name__ == "__main__":
    for p in main():
        print(Path(p).name)
