#!/usr/bin/env python3
"""fig_p01_anchoring_regressions: anchoring under blind review, normalized
campaign trajectories and adjacent-round fix regressions (Figure 6).

Caption (fig:p01_anchoring_regressions, Section 6):
  a  round-matched early rounds (r <= 4), blind triplets (n = 24) against
     pre-blind triplets (n = 17): the any-seat 10/10 rate falls from 47.1% to
     8.3% (Fisher p = 0.0083) and strict defects per round rise from 6.00 to
     13.92 (Mann-Whitney p = 1.06e-4); the inset is the identical-commit
     natural A/B on 55b916e, anchored 10/10/10 with 0 findings against blind
     7/7/9 with 8 Major, 8 Minor and 1 Improvement;
  b  normalized five-quintile progress across the 12 multi-round slices
     (n = 192 triplets): the slice-equal mean rises from 7.74 to 8.18 while
     the triplet-weighted mean peaks at 8.33 and ends at 8.27;
  c  incidence of non-monotonic regressions over the 177 strict adjacent
     transitions r -> r+1 with Wilson 95% intervals: 59.9% (106/177) show a
     Major or Minor count increase and 52.4% (22/42) regress after a
     >= 9/9/9 round.

Provenance: every plotted value is recomputed from the locked ledger
(p01_common.Corpus) and asserted against tab:p01_blind_vs_preblind (Panels A
and C), tab:p01_longitudinal_quintiles and tab:p01_adjacent_regressions. The
Mann-Whitney p-values reproduce the paper with the asymptotic two-sided test
without continuity correction. Panel a's Wilson intervals are computed here
from the counts the paper prints (8/17 and 2/24). Panel c prints exact counts
rather than percentages, except for the two rates the caption names; two
percentages in tab:p01_adjacent_regressions read as double rounded (50/177 =
28.25%, printed 28.3; 12/151 = 7.95%, printed 8.0) and are checked to 0.06.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import p01_common as pc  # noqa: E402
import tk_plot_style as tk  # noqa: E402

NAME = "fig_p01_anchoring_regressions"
WIDTH = "wide"
HEIGHT = 4.46

# ---------------------------------------------------------------------------
# Manuscript values (all recomputed and asserted)
# ---------------------------------------------------------------------------
# tab:p01_blind_vs_preblind, Panel A, Matched Early (r <= 4), blind vs pre-blind,
# and the Section 6 text (8.3% [2/24] vs 47.1% [8/17]; C+M 2.41 -> 5.42/round).
EARLY = {
    "n": (24, 17), "any10": (2, 8), "any10_pct": (8.3, 47.1), "fisher_p": "0.0083",
    "score": ("7.38", "8.63"), "score_p": "0.0012",
    "defects": ("13.92", "6.00"), "defects_p": "1.06e-04",
    "cm": ("5.42", "2.41"), "cm_p": "0.0012",
}
# tab:p01_blind_vs_preblind, Panel C, and the Embedded Same-Commit Controls text.
AB_SCORES = {"twin": (10, 10, 10), "control": (7, 7, 9)}
AB_FINDINGS = {"N": (0, 5, 3, 0), "C": (0, 3, 3, 0), "O": (0, 0, 2, 1)}   # C, M, m, i
# tab:p01_longitudinal_quintiles: triplets, slices, triplet mean, slice-equal mean.
QUINTILES = ((40, 12, "8.16", "7.74"), (37, 11, "8.23", "7.81"), (37, 12, "8.33", "8.13"),
             (37, 11, "8.32", "8.13"), (41, 12, "8.27", "8.18"))
# tab:p01_adjacent_regressions, Strict Adj. All (n = 177): count, %, Wilson 95% (%).
TRANSITIONS = (
    ("mean_drop", "mean score drops", (73, 41.2, 34.3, 48.6)),
    ("min_drop", "min score drops", (50, 28.2, 22.1, 35.3)),
    ("drop999", "drop from \u22659/9/9", (22, 12.4, 8.4, 18.1)),
    ("new_crit", "new Critical from 0", (12, 6.8, 3.9, 11.5)),
    ("major_up", "Major count rises", (69, 39.0, 32.1, 46.3)),
    ("minor_up", "Minor count rises", (72, 40.7, 33.7, 48.0)),
    ("maj_or_min_up", "Major or Minor rises", (106, 59.9, 52.5, 66.8)),
    ("any_up", "Crit, Major or Minor rises", (111, 62.7, 55.4, 69.5)),
    ("net_up", "net defect total rises", (69, 39.0, 32.1, 46.3)),
    ("sev_esc", "worst severity rises", (34, 19.2, 14.1, 25.6)),
)
# Conditional regression probabilities: hits, base, %, Wilson 95% (%).
CONDITIONALS = (
    ("min999", "\u22659/9/9 \u2192 min below 9", (22, 42, 52.4, 37.7, 66.6)),
    ("major", "Major-free \u2192 new Major", (24, 45, 53.3, 39.1, 67.1)),
    ("cm", "C/M-free \u2192 new C/M", (22, 43, 51.2, 36.8, 65.4)),
    ("crit", "Crit-free \u2192 new Critical", (12, 151, 7.9, 4.6, 13.4)),
)
DOUBLE_ROUNDED = set()
HEADLINES = {"maj_or_min_up", "min999"}       # the two rates the caption names


def _pct_1dp(value, printed, what):
    tol = 0.06 if what in DOUBLE_ROUNDED else 0.051
    pc.assert_close(value, printed, tol, what)


def _mw(a, b):
    from scipy import stats
    return float(stats.mannwhitneyu(a, b, alternative="two-sided", method="asymptotic",
                                    use_continuity=False).pvalue)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def compute(corpus):
    import numpy as np
    from scipy import stats

    # Panel a: round-matched early contrast.
    e = pc.early_round_contrast(corpus)
    b, p = e["blind"], e["preblind"]
    assert (b["n"], p["n"]) == EARLY["n"], (b["n"], p["n"])
    assert (b["any10"], p["any10"]) == EARLY["any10"], (b["any10"], p["any10"])
    for d, ref, who in ((b, EARLY["any10_pct"][0], "blind"), (p, EARLY["any10_pct"][1], "pre")):
        _pct_1dp(100.0 * d["any10"] / d["n"], ref, "any-seat 10/10 rate, " + who)
    for field in ("score", "defects", "cm"):
        src = "mean" if field == "score" else field
        got = ("%.2f" % np.mean(b[src]), "%.2f" % np.mean(p[src]))
        assert got == EARLY[field], (field, got)
    fisher = stats.fisher_exact([[b["any10"], b["n"] - b["any10"]],
                                 [p["any10"], p["n"] - p["any10"]]]).pvalue
    assert "%.4f" % fisher == EARLY["fisher_p"], fisher
    assert "%.2e" % _mw(b["defects"], p["defects"]) == EARLY["defects_p"]
    assert "%.4f" % _mw(b["mean"], p["mean"]) == EARLY["score_p"]
    assert "%.4f" % _mw(b["cm"], p["cm"]) == EARLY["cm_p"]
    early = {}
    for name, d in (("preblind", p), ("blind", b)):
        lo, hi = pc.wilson(d["any10"], d["n"])
        early[name] = {"n": d["n"], "k": d["any10"], "rate": 100.0 * d["any10"] / d["n"],
                       "ci": (100.0 * lo, 100.0 * hi), "defects": sorted(d["defects"]),
                       "mean_defects": float(np.mean(d["defects"]))}

    # Inset: the natural A/B on one commit.
    twin, control = corpus.preblind[pc.ANCHORED_TWIN], corpus.blind[pc.CONTROL_ROUND]
    for v in (twin, control):
        assert all(v[m].sha.startswith(pc.AB_COMMIT) for m in pc.SEATS)
    assert tuple(twin[m].score for m in pc.SEATS) == AB_SCORES["twin"]
    assert tuple(control[m].score for m in pc.SEATS) == AB_SCORES["control"]
    assert all((twin[m].crit, twin[m].major, twin[m].minor, twin[m].imp) == (0, 0, 0, 0)
               for m in pc.SEATS)
    found = {m: (control[m].crit, control[m].major, control[m].minor, control[m].imp)
             for m in pc.SEATS}
    assert found == AB_FINDINGS, found
    unanimous = [k for k, v in corpus.complete.items()
                 if all(v[m].score == 10 for m in pc.SEATS)]
    assert len(corpus.complete) == 193 and unanimous == [pc.ANCHORED_TWIN], unanimous
    totals = [sum(f[i] for f in found.values()) for i in range(4)]
    assert totals == [0, 8, 8, 1], totals
    ab = {"twin": AB_SCORES["twin"], "control": AB_SCORES["control"],
          "major": totals[1], "minor": totals[2], "imp": totals[3]}

    # Panel b: normalized quintiles.
    rows = pc.quintile_rows(corpus)
    assert len(rows) == 192 and len({r["slice"] for r in rows}) == 12
    trip, sleq = [], []
    for q, (n_ref, s_ref, t_ref, e_ref) in enumerate(QUINTILES):
        rq = [r for r in rows if r["q"] == q]
        per_slice = defaultdict(list)
        for r in rq:
            per_slice[r["slice"]].append(r["mean"])
        assert (len(rq), len(per_slice)) == (n_ref, s_ref), (q, len(rq), len(per_slice))
        t = float(np.mean([r["mean"] for r in rq]))
        s = float(np.mean([np.mean(v) for v in per_slice.values()]))
        assert ("%.2f" % t, "%.2f" % s) == (t_ref, e_ref), (q, t, s)
        trip.append(t)
        sleq.append(s)
    assert all(b_ > a_ for a_, b_ in zip(sleq, sleq[1:]))          # rises steadily
    assert max(range(5), key=lambda i: trip[i]) == 2               # peaks mid-campaign

    # Panel c: adjacent-round transitions.
    n, events, hits, base = pc.adjacent_transitions(corpus)
    assert n == 177, n
    regress = []
    for key, label, (k_ref, pct, lo, hi) in TRANSITIONS:
        k = events[key]
        assert k == k_ref, (key, k)
        w = pc.wilson(k, n)
        _pct_1dp(100.0 * k / n, pct, key + " %")
        _pct_1dp(100.0 * w[0], lo, key + " Wilson low")
        _pct_1dp(100.0 * w[1], hi, key + " Wilson high")
        regress.append({"key": key, "label": label, "k": k, "n": n, "rate": 100.0 * k / n,
                        "ci": (100.0 * w[0], 100.0 * w[1])})
    conditional = []
    for key, label, (k_ref, n_ref, pct, lo, hi) in CONDITIONALS:
        k, m = hits[key], base[key]
        assert (k, m) == (k_ref, n_ref), (key, k, m)
        w = pc.wilson(k, m)
        _pct_1dp(100.0 * k / m, pct, key + " %")
        _pct_1dp(100.0 * w[0], lo, key + " Wilson low")
        _pct_1dp(100.0 * w[1], hi, key + " Wilson high")
        conditional.append({"key": key, "label": label, "k": k, "n": m, "rate": 100.0 * k / m,
                            "ci": (100.0 * w[0], 100.0 * w[1])})
    assert "%.1f" % regress[6]["rate"] == "59.9" and "%.1f" % conditional[0]["rate"] == "52.4"
    return {"early": early, "ab": ab, "trip": trip, "sleq": sleq, "n_rows": len(rows),
            "n_slices": 12, "q_sizes": [q[0] for q in QUINTILES],
            "regress": regress, "conditional": conditional, "n_trans": n}


# ---------------------------------------------------------------------------
# Layout (inches, origin at the lower-left corner of the page)
# ---------------------------------------------------------------------------
X_L = 0.06
HALO = dict(boxstyle="square,pad=0.12", facecolor="#FFFFFF", edgecolor="none")
HALO_NEAR = 0.012                    # halo a label only if a grid line is this close (in)
LW_WHISKER = 0.9

# Panel a: one row per protocol, shared by the two strips and the inset.
Y_A = HEIGHT - 0.13                  # letter line
Y_COL = HEIGHT - 0.14                # inset column heads
ROW = {"preblind": HEIGHT - 0.40, "blind": HEIGHT - 0.76}
A_TOP = ROW["preblind"] + 0.14
A_AXIS = ROW["blind"] - 0.17
FOOT1, FOOT2 = A_AXIS - 0.52, A_AXIS - 0.64
ROW_WORD = {"preblind": "pre-blind", "blind": "blind"}

A1 = (0.80, 1.80)                    # any-seat 10/10 strip
A1_LIM, A1_TICKS = (0.0, 75.0), (0, 25, 50, 75)
MS_RATE = 4.6
A2 = (2.14, 3.84)                    # strict-defect dot stacks
A2_LIM, A2_TICKS = (0.0, 35.0), (0, 10, 20, 30)
STACK_D = 0.044                      # vertical pitch of stacked dots (in)
MS_OPEN, MEW_OPEN, MS_FILLED = 2.4, 0.5, 2.9
MEAN_HALF = 0.10                     # half-height of the mean tick (in)
MEAN_LABEL_DY = 0.18

A3 = (4.18, 6.26)                    # same-commit 55b916e findings strip
A3_LIM, A3_TICKS = (0.0, 25.0), (0, 5, 10, 15, 20, 25)
BAR_H = 0.125

# Panels b and c share a letter line and an x-axis baseline.
Y_B = A_AXIS - 0.88
C_X0 = 2.86                          # panel c letter
C_L = C_X0 + 0.14                    # panel c row labels
C_PITCH = 0.125
C_HEAD_DROP = 0.14                   # top baseline -> first row centre
C_GROUP_GAP = 0.13                   # last row's baseline -> next divider's cap top
C_FIRST = Y_B - C_HEAD_DROP
C_LAST_EVENT = C_FIRST - 9 * C_PITCH
C_COND_HEAD = (pc.baseline_for(C_LAST_EVENT) - C_GROUP_GAP
               - pc.CAP_EM * pc.FS_SMALL / 72.0)  # baseline of the conditional divider
C_COND_FIRST = C_COND_HEAD - C_HEAD_DROP
C_AXIS = C_COND_FIRST - 3 * C_PITCH - 0.085
C_X1 = 6.05
C_LIM, C_TICKS = (0.0, 75.0), (0, 25, 50, 75)
MS_C = 4.2

B_X0, B_X1 = 0.48, 1.90
B_TOP = Y_B - 0.08
B_LIM, B_TICKS = (7.6, 8.4), (7.6, 7.8, 8.0, 8.2, 8.4)
TAUS = (0.1, 0.3, 0.5, 0.7, 0.9)     # quintile midpoints


def c_row_y(i):
    """Centre line of row i (0-based): 10 events, then 4 conditionals."""
    return C_FIRST - i * C_PITCH if i < 10 else C_COND_FIRST - (i - 10) * C_PITCH


def mapper(x0, x1, lim):
    def X(v):
        assert lim[0] - 1e-9 <= v <= lim[1] + 1e-9, v
        return x0 + (v - lim[0]) / (lim[1] - lim[0]) * (x1 - x0)
    return X


def strip_axes(fig, x0, x1, y0, y1, lim, ticks, xlabel=None):
    """Axes that carry only the x scale (ticks, vertical grid); marks are drawn
    on the inch canvas through mapper()."""
    ax = pc.axes_in(fig, x0, y0, x1 - x0, y1 - y0)
    ax.set_xlim(*lim)
    ax.set_ylim(y0, y1)
    ax.set_xticks(ticks)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    if xlabel:
        ax.set_xlabel(xlabel)
    pc.finish_axes(ax, grid="x")
    return ax


def halo_if_crossed(t, xs=(), y_span=None, ys=(), x_span=None):
    """White ground for a label only where a grid line crosses it: xs are
    vertical grid lines spanning y_span, ys horizontal ones spanning x_span."""
    x0, y0, x1, y1 = pc.extent_in(t)
    hit = False
    if y_span is not None and y1 > y_span[0] and y0 < y_span[1]:
        hit = hit or any(x0 - HALO_NEAR <= x <= x1 + HALO_NEAR for x in xs)
    if x_span is not None and x1 > x_span[0] and x0 < x_span[1]:
        hit = hit or any(y0 - HALO_NEAR <= y <= y1 + HALO_NEAR for y in ys)
    if hit:
        t.set_bbox(HALO)
        t.set_zorder(max(t.get_zorder(), 8))
    return hit


def dot(cv, x, y, filled, ms, mew=0.0, colour=tk.SLATEDEEP, zorder=7):
    cv.plot([x], [y], linestyle="none", marker="o", markersize=ms,
            markeredgewidth=mew if not filled else 0.0, markeredgecolor=colour,
            markerfacecolor=colour if filled else "#FFFFFF", zorder=zorder)


def whisker(cv, x0, x1, y, zorder=6):
    cv.plot([x0, x1], [y, y], color=tk.SLATEDEEP, lw=LW_WHISKER, linestyle="-",
            solid_capstyle="butt", zorder=zorder)


def panel_a(fig, cv, data):
    halos = []
    # Row labels shared by the two strips and the inset.
    for row in ("preblind", "blind"):
        y = ROW[row]
        pc.text_mid(cv, X_L, y + 0.065, ROW_WORD[row], size=pc.FS)
        pc.text_mid(cv, X_L, y - 0.075, "$r$ \u2264 4, $n$ = %d" % data["early"][row]["n"],
                    color=tk.SLATE)

    # a1: any-seat 10/10 rate with Wilson whiskers.
    X1 = mapper(A1[0], A1[1], A1_LIM)
    strip_axes(fig, A1[0], A1[1], A_AXIS, A_TOP, A1_LIM, A1_TICKS, xlabel="any-seat 10/10 (%)")
    grid1 = [X1(t) for t in A1_TICKS]
    for row in ("preblind", "blind"):
        d, y = data["early"][row], ROW[row]
        whisker(cv, X1(d["ci"][0]), X1(d["ci"][1]), y)
        dot(cv, X1(d["rate"]), y, filled=(row == "blind"), ms=MS_RATE, mew=0.8)
        t = pc.text_mid(cv, X1(d["rate"]), y + 0.095, "%.1f (%d/%d)" % (d["rate"], d["k"], d["n"]),
                        ha="center", zorder=8)
        halos.append((t.get_text(), halo_if_crossed(t, grid1, (A_AXIS, A_TOP))))
    pc.text(cv, A1[0], FOOT1, "Fisher $p$ = %s" % EARLY["fisher_p"])
    pc.text(cv, A1[0], FOOT2, "whiskers: Wilson 95% CI", color=tk.SLATE)

    # a2: strict defects per round, one dot per round, stacked on ties.
    X2 = mapper(A2[0], A2[1], A2_LIM)
    strip_axes(fig, A2[0], A2[1], A_AXIS, A_TOP, A2_LIM, A2_TICKS,
               xlabel="strict defects per round (count)")
    grid2 = [X2(t) for t in A2_TICKS]
    stack_top = {}
    for row in ("preblind", "blind"):
        d, y = data["early"][row], ROW[row]
        filled = row == "blind"
        counts = Counter(d["defects"])
        for v, c in counts.items():
            for i in range(c):
                yy = y + (i - (c - 1) / 2.0) * STACK_D
                if filled:
                    dot(cv, X2(v), yy, True, MS_FILLED)
                else:
                    dot(cv, X2(v), yy, False, MS_OPEN, mew=MEW_OPEN)
        stack_top[row] = (max(counts.values()) - 1) / 2.0 * STACK_D
        xm = X2(d["mean_defects"])
        cv.plot([xm, xm], [y - MEAN_HALF, y + MEAN_HALF], color=tk.INK, lw=1.0, linestyle="-",
                solid_capstyle="butt", zorder=6.5)
        t = pc.text_mid(cv, xm, y + MEAN_LABEL_DY, "mean %.2f" % d["mean_defects"],
                        ha="center", zorder=8)
        halos.append((t.get_text(), halo_if_crossed(t, grid2, (A_AXIS, A_TOP))))
    pc.text(cv, A2[0], FOOT2, "one dot per round", color=tk.SLATE)
    # The tallest stack (dot radius included) stays below the mean label's digits.
    r_dot = MS_FILLED / 72.0 / 2.0
    cap_half = pc.CAP_EM * pc.FS_SMALL / 72.0 / 2.0
    assert all(v + r_dot + 0.015 < MEAN_LABEL_DY - cap_half for v in stack_top.values()), stack_top

    # a3: same-commit natural A/B (55b916e) as a direct-labelled findings strip.
    ab = data["ab"]
    X3 = mapper(A3[0], A3[1], A3_LIM)
    strip_axes(fig, A3[0], A3[1], A_AXIS, A_TOP, A3_LIM, A3_TICKS,
               xlabel="findings on commit %s (count)" % pc.AB_COMMIT)
    grid3 = [X3(t) for t in A3_TICKS]
    from matplotlib.patches import Rectangle
    # Pre-blind row: 0 findings, direct label with scores.
    y_pre = ROW["preblind"]
    dot(cv, X3(0), y_pre, filled=False, ms=MS_RATE, mew=0.8)
    t_pre = pc.text_mid(cv, X3(0) + 0.09, y_pre, "R3 (%s): 0 findings" % "/".join(map(str, ab["twin"])),
                        zorder=8)
    halos.append((t_pre.get_text(), halo_if_crossed(t_pre, grid3, (A_AXIS, A_TOP))))
    # Blind row: stacked bar (8 Major, 8 Minor, 1 Improvement) + direct labels.
    y_bl = ROW["blind"]
    v_cur = 0.0
    seg_texts = []
    for count, word, fill in ((ab["major"], "Major", tk.SLATEDEEP), (ab["minor"], "Minor", tk.SLATE)):
        x0, x1 = X3(v_cur), X3(v_cur + count)
        cv.add_patch(Rectangle((x0, y_bl - BAR_H / 2.0), x1 - x0, BAR_H, facecolor=fill,
                               edgecolor="none", linewidth=0.0, zorder=5))
        t = pc.text_mid(cv, 0.5 * (x0 + x1), y_bl, "%d %s" % (count, word), ha="center",
                        color=pc.text_ink_on(fill), zorder=8)
        seg_texts.append((t, (x0, y_bl - BAR_H / 2.0, x1, y_bl + BAR_H / 2.0)))
        v_cur += count
    x0, x1 = X3(v_cur), X3(v_cur + ab["imp"])
    cv.add_patch(Rectangle((x0, y_bl - BAR_H / 2.0), x1 - x0, BAR_H, facecolor=tk.HAIR,
                           edgecolor="none", linewidth=0.0, zorder=5))
    imp = pc.text_mid(cv, x1 + 0.04, y_bl, "+%d Improvement" % ab["imp"], zorder=8)
    halos.append((imp.get_text(), halo_if_crossed(imp, grid3, (A_AXIS, A_TOP))))
    t_bl = pc.text_mid(cv, X3(0), y_bl + 0.135, "R1 (%s): 17 findings" % "/".join(map(str, ab["control"])),
                       zorder=8)
    halos.append((t_bl.get_text(), halo_if_crossed(t_bl, grid3, (A_AXIS, A_TOP))))
    for t, box in seg_texts:
        pc.assert_inside([t], box, pad=(0.012, -0.05), what="its bar segment")
    pc.text(cv, A3[0], FOOT1, "R3: tk1/power-bom-docs", color=tk.SLATE)
    pc.text(cv, A3[0], FOOT2, "R1: tk1/power-bom-docs-blind", color=tk.SLATE)
    return {"halos": halos, "imp_right": pc.extent_in(imp)[2]}


def panel_b(fig, cv, data):
    import matplotlib.ticker as mticker
    ax = pc.axes_in(fig, B_X0, C_AXIS, B_X1 - B_X0, B_TOP - C_AXIS)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(*B_LIM)
    ax.set_xticks((0.0, 0.2, 0.4, 0.6, 0.8, 1.0))
    ax.set_yticks(B_TICKS)
    ax.xaxis.set_major_formatter(mticker.FormatStrFormatter("%.1f"))
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.1f"))
    ax.set_xlabel("normalized slice progress $\\tau$ (0\u20131)")
    ax.set_ylabel("mean triplet score (rubric points)")
    pc.finish_axes(ax, grid="y")
    (l_trip,) = ax.plot(TAUS, data["trip"], color=tk.INK, dashes=tk.TK_DASHES["ink"],
                        marker="o", markersize=3.8, markeredgewidth=0.0, zorder=4,
                        clip_on=False)
    (l_sleq,) = ax.plot(TAUS, data["sleq"], color=tk.TK_PALETTE["mauve"],
                        dashes=tk.TK_DASHES["mauve"], marker="D", markersize=3.4,
                        markeredgewidth=0.0, zorder=4, clip_on=False)
    labels = tk.direct_label_lines(ax, [l_trip, l_sleq], ["triplet-weighted", "slice-equal"])
    fig.canvas.draw()
    gy = [C_AXIS + (v - B_LIM[0]) / (B_LIM[1] - B_LIM[0]) * (B_TOP - C_AXIS) for v in B_TICKS]
    halos = [(t.get_text(), halo_if_crossed(t, ys=gy, x_span=(B_X0, B_X1))) for t in labels]
    sizes = data["q_sizes"]
    note = ("%d triplets in %d slices" % (data["n_rows"], data["n_slices"]),
            "%d\u2013%d per quintile" % (min(sizes), max(sizes)))
    for i, s in enumerate(note):
        pc.text(cv, B_X1 - 0.03, C_AXIS + 0.165 - 0.12 * i, s, ha="right", color=tk.SLATE)
    return {"labels": labels, "halos": halos}


def panel_c(fig, cv, data):
    rows = [(r, r["key"] in HEADLINES) for r in data["regress"]]
    conds = [(r, r["key"] in HEADLINES) for r in data["conditional"]]
    weight = lambda bold: "bold" if bold else "normal"   # noqa: E731
    label_w = max(pc.text_width_in(cv, r["label"], fontweight=weight(b)) for r, b in rows + conds)
    kn_w = max(pc.text_width_in(cv, "%d/%d" % (r["k"], r["n"]), fontweight=weight(b))
               for r, b in rows + conds)
    kn_r = C_L + label_w + 0.10 + kn_w
    p0 = kn_r + 0.10
    X = mapper(p0, C_X1, C_LIM)
    top = c_row_y(0) + 0.075
    strip_axes(fig, p0, C_X1, C_AXIS, top, C_LIM, C_TICKS, xlabel="incidence (% of transitions)")
    grid = [X(t) for t in C_TICKS]

    pc.text(cv, C_X1, Y_B, "Wilson 95% CI", ha="right", color=tk.SLATE)
    pc.text(cv, C_L, C_COND_HEAD, "conditional on round $r$", color=tk.SLATEDEEP, style="italic")
    values, halos = [], []
    for i, (r, bold) in enumerate(rows + conds):
        y = c_row_y(i)
        whisker(cv, X(r["ci"][0]), X(r["ci"][1]), y)
        dot(cv, X(r["rate"]), y, True, MS_C)
        pc.text_mid(cv, C_L, y, r["label"], fontweight=weight(bold))
        pc.text_mid(cv, kn_r, y, "%d/%d" % (r["k"], r["n"]), ha="right",
                    color=tk.INK if bold else tk.SLATEDEEP, fontweight=weight(bold))
        if bold:
            t = pc.text_mid(cv, X(r["ci"][1]) + 0.04, y, "%.1f%%" % r["rate"],
                            fontweight="bold", zorder=8)
            halos.append((t.get_text(), halo_if_crossed(t, grid, (C_AXIS, top))))
            values.append(t)
    return {"p0": p0, "kn_r": kn_r, "label_w": label_w, "values": values, "halos": halos}


def draw(data):
    fig = pc.new_figure(HEIGHT, WIDTH)
    cv = pc.canvas(fig)
    info_a = panel_a(fig, cv, data)
    info_b = panel_b(fig, cv, data)
    info_c = panel_c(fig, cv, data)
    # Draw multi-run Mann-Whitney footnote at 7 pt (matching sibling FOOT1 notes)
    # with exact unhinted PDF metrics and the exponent kept at the 7 pt floor.
    pc.rich(cv, A2[0], FOOT1,
            [("Mann\u2013Whitney ", {"fontsize": pc.FS_SMALL}),
             ("p", {"fontsize": pc.FS_SMALL, "fontstyle": "italic"}),
             (" = 1.06 \u00d7 10", {"fontsize": pc.FS_SMALL}),
             ("\u22124", {"fontsize": pc.FS_SMALL, "dx": 0.4 / 72.0, "dy": 2.6 / 72.0})],
            ha="left")
    pc.panel_letter(cv, X_L, Y_A, "a")
    pc.panel_letter(cv, X_L, Y_B, "b")
    pc.panel_letter(cv, C_X0, Y_B, "c")
    assert info_a["imp_right"] <= 6.44, info_a["imp_right"]
    # Panel b's line labels must end before panel c's letter.
    pc.assert_inside(info_b["labels"], (B_X0, C_AXIS, C_X0 - 0.12, B_TOP + 0.1), pad=(0.0, 0.0),
                     what="panel b, left of panel c")
    pc.assert_inside(info_c["values"], (info_c["p0"], C_AXIS, 6.44, Y_B), pad=(0.0, 0.0),
                     what="panel c plot area")
    return fig, {"a": info_a, "b": info_b, "c": info_c}


def main():
    pc.setup_style()
    import matplotlib.pyplot as plt
    data = compute(pc.Corpus())
    fig, info = draw(data)
    pc.audit_text(fig, white_ok=("8 Major", "8 Minor"), verbose=True)
    paths = tk.save_tk_fig(fig, pc.out_stem(NAME))
    plt.close(fig)
    print("inset text right %.3f in; panel c labels %.3f in, k/n right %.3f in, plot %.3f-%.2f in"
          % (info["a"]["imp_right"], info["c"]["label_w"], info["c"]["kn_r"], info["c"]["p0"],
             C_X1))
    print("halos:", [h for h in info["a"]["halos"] + info["b"]["halos"] + info["c"]["halos"]])
    return paths


if __name__ == "__main__":
    for p in main():
        print(Path(p).name)
