"""Figure 1 (hero, Section 1): longitudinal complexity accretion under green
CI gates vs. architectural collapse via Trust-Hierarchy climbing across three
campaign episodes. Exact house hero geometry: 6.50 x 3.25 in at 600 dpi.

Panels (panel letters only; full descriptions live in the manuscript caption)
  a  hand1/firmware-app: app/main.py size per commit k = 0..68 (base b6f982c
     through R31 dc9dab3) with the R25-R31 window shaded and post-snapshot
     R32 collapse (336cc74).
  b  robotics-builds/full R9-R12: pytest cases passing (R10-R12),
     verify_servos.py and rocky_brain.py sizes (R11 -> R12) and council floor.
  c  cumulative net lines before and after strict-API collapse: hand1 R25-R32
     (app/main.py + audit tests) and tk1/sim-kinebench-ios R20-R22.

Run:  python3 -B figures/make_fig_hero_divergence_and_collapse.py
"""

from __future__ import annotations

import numpy as np
import matplotlib.ticker as mticker

import _p02_common as c

tk = c.tk
STEM = "fig_hero_divergence_and_collapse"

# Exact house hero dimensions: 6.50 x 3.25 in
H = 3.25
TOP_Y = 3.06              # panel letter baseline
FOOT_Y = 0.08             # compact marker key baseline

# Three side-by-side panels with generous vertical height (2.24 in each)
# Panel a: x = 0.52..2.60 (2.08 in wide; generous right gutter before panel b)
A_L, A_W = 0.52, 2.08
A_B, A_H = 0.58, 2.24
A_XLIM = (-2.0, 118.0)

# Panel b: x = 3.08..4.30 (1.22 in wide), three stacked strips
B_HEAD_X = 2.82
B_L, B_W = 3.08, 1.22
B_XLIM = (8.55, 12.60)
B_LOCK_X = 11.5
STRIP_FLOOR = (0.58, 0.72)
STRIP_LINES = (1.60, 0.54)
STRIP_TESTS = (2.42, 0.28)

# Panel c: x = 4.94..6.44 (1.50 in wide = 0.94 hand1 + 0.08 gap + 0.48 tk1)
C_HEAD_X = 4.62
C_L = 4.94
C_HW, C_GAP = 0.94, 0.08
C_TW = 6.44 - (C_L + C_HW + C_GAP)
C_B, C_H = 0.58, 2.24
C_HXLIM = (-0.55, 10.6)

WINDOW_FILL = c.mix(c.SUBJECT[0], 0.65)


def si_ticks(axis):
    axis.set_major_formatter(mticker.FuncFormatter(lambda v, _p: c.fmt_int(v)))


def check_sources(d):
    """Assert every plotted figure value against the manuscript .tex sources."""
    tex = d["tex"]
    t3 = {row[0]: row for row in tex["table3"]}
    base, r25, r31, rr32 = t3["Base"], t3["R25"], t3["R31"], t3["R32"]
    g = tex["hand1_growth"]
    blk = tex["r31_forensic_block"]
    s32 = tex["r32"]
    rob = tex["robotics"]
    pyt = {int(k): v for k, v in rob["pytest"].items()}
    vs, rb = rob["verify_servos"], rob["rocky_brain"]
    t1 = tex["tk1"]

    n = c.assert_in_tex(
        "01_introduction.tex",
        r"commits \num{0}--\num{%d} (shaded \mbox{R25--R31} window; \num{%d} forensic lines) and post-snapshot collapse \textup{\texttt{%s}} (\num{%d} slice net lines, \num{%d} in \textup{\texttt{app/main.py}}; N/C/O \textup{\texttt{%s}} $\to$ \textup{\texttt{%s}})"
        % (r31[1], blk[2], rr32[2], s32["diff_two_files"][2], s32["app_diff"][2],
           c.triplet(s32["scores_from"]), c.triplet(s32["scores_to"])),
        r"(\num{%d} diagnostic codes; ``?'' marks Opus's incomplete stub at the 19:40~EST freeze, later \num{7})"
        % rob["codes"],
        r"(\mbox{R21} $\to$ \mbox{R22} \textup{\texttt{%s}}, \num{%d} slice net lines)"
        % (t1["r22"][0], t1["r22_net"]),
        r"expanded \tkcode{app/main.py} \num{2.73}$\times$ from the Round~24 baseline (\num{917} lines; \num{%d} at base \tkcode{%s}) to \num{%d} lines at Round~31"
        % (base[3], base[2], r31[3]),
        r"with \num{%d}/\num{%d} passing tests" % (pyt[12], pyt[12]),
    )
    n += c.assert_in_tex(
        "05_episode1_hand1.tex",
        r"\num{%d}-commit trajectory from base commit \tkcode{%s} through the frozen Round~31 peak (\tkcode{%s})"
        % (r31[1], base[2], r31[2]),
        r"growth reached $g = %d / %d = %.2f\times$, concentrating \num{%d} of the \num{%d} cumulative net lines (\tkqty{%.1f}{\percent} of all module growth) into the final \num{%.1f} hours of a \num{%.1f}-hour branch history."
        % (r31[3], g["app_k56"], g["g_final"], g["net_final"], g["net_total"],
           g["share_pct"], g["hours_final"], g["hours_total"]),
        r"\num{%d} lines of \tkcode{app/main.py} (\tkcode{:%d}--\tkcode{%d}, \tkqty{%.1f}{\percent} of the entire GUI module)"
        % (blk[2], blk[0], blk[1], blk[3]),
        r"records \num{%d} insertions and \num{%d} deletions (\num{%d} slice net lines)"
        % tuple(s32["diff_two_files"]),
    )
    n += c.assert_in_tex(
        "06_episode2_and_episode3.tex",
        r"\tkcode{verify_servos.py} (\num{%d} $\to$ \num{%d} lines, emitting \num{%d} unique \tkcode{ValidationIssue} codes"
        % (vs[0], vs[1], rob["codes"]),
        r"\tkcode{rocky_brain.py} grew \num{%d} $\to$ \num{%d} Python lines" % (rb[0], rb[1]),
        r"(commit \tkcode{%s}, \mbox{2026-12-08} 19:34:28~EST, \num{%d} files, \num{+%d}/\num{-%d} lines"
        % (t1["r21"][0], t1["r21"][2], t1["r21"][3], t1["r21"][4]),
        r"\num{%d} files with \num{+%d} insertions and \num{-%d} deletions (\num{%d} slice net lines)"
        % (t1["r22"][2], t1["r22"][3], t1["r22"][4], t1["r22_net"]),
    )
    return n


def label(ax, text, xy, dx=0.0, dy=0.0, ha="center", va="center", colour=None, knockout=True, **kw):
    if knockout and "bbox" not in kw:
        kw["bbox"] = c.KNOCKOUT
    kw.setdefault("zorder", 6)
    return ax.annotate(text, xy, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                       fontsize=kw.pop("fontsize", c.FS_SMALL), color=colour or c.INK,
                       annotation_clip=False, **kw)


def panel_a(fig, cv, d):
    tex = d["tex"]
    traj = d["hand1_trajectory"]
    k = np.asarray(traj["k"], dtype=float)
    app = np.asarray(traj["app"], dtype=float)
    t3 = {row[0]: row for row in tex["table3"]}
    g = tex["hand1_growth"]
    r32 = tex["r32"]
    blk = tex["r31_forensic_block"]

    rounds = [(n, row[1]) for n, row in t3.items() if n != "Base" and row[1] <= 68]
    base, r25, r31, rr32 = t3["Base"], t3["R25"], t3["R31"], t3["R32"]

    ax = c.axes_in(fig, A_L, A_B, A_W, A_H)
    c.style_axes(ax, "y")
    ax.set_xlim(*A_XLIM)
    ax.set_ylim(0, 2950)
    ax.set_yticks(np.arange(0, 2501, 500))
    si_ticks(ax.yaxis)
    ax.set_xticks([0, 20, 40, r31[1]])
    lock_x = r31[1] + 1.5
    r32_x = r31[1] + 5.5
    ax.spines["bottom"].set_bounds(A_XLIM[0], lock_x)
    ax.set_ylabel("app/main.py size (lines)", fontsize=c.FS, color=c.INK)
    ax.set_xlabel("commit index (count)", fontsize=c.FS, color=c.INK, labelpad=2.5)

    ax.axvspan(lock_x, A_XLIM[1], facecolor=c.TINT, edgecolor="none", zorder=0.2)
    ax.axvspan(r25[1], r31[1], facecolor=WINDOW_FILL, edgecolor="none", zorder=0.3)
    c.lock_divider(ax, lock_x)

    ax.plot(k, app, color=c.COBALT, lw=c.LW_DATA, zorder=3, solid_joinstyle="round")
    rk = [kk for _n, kk in rounds]
    round_marker = c.series_style("hand1", markersize=3.2, markeredgecolor=c.PAPER,
                                  markeredgewidth=0.45)
    ax.plot(rk, app[rk], ls="none", zorder=3.2, **round_marker)
    c.plot_episode(ax, "hand1", [r31[1], r32_x], [r31[3], r32["lines"]], [False, True],
                   ms=3.6, zorder=3.4)

    # Clean non-overlapping labels with opaque knockouts (0 /SMask)
    ax.text(1.5, base[3] - 85, "base %s \u00b7 %s" % (base[2], c.fmt_int(base[3])),
            ha="left", va="top", fontsize=c.FS_SMALL, color=c.SLATEDEEP,
            bbox=c.KNOCKOUT, zorder=6)
    ax.text(r25[1] - 2.0, 160, "R25%sR31" % c.EN, ha="right", va="bottom",
            fontsize=c.FS_SMALL, color=c.SLATEDEEP, bbox=c.KNOCKOUT, zorder=6)
    ax.text(r31[1] - 7.8, 2820,
            "R31 %s \u00b7 %s\n%s forensic (%s\u2009%%)"
            % (r31[2], c.fmt_int(r31[3]), c.fmt_int(blk[2]), c.fmt_num(blk[3], 1)),
            ha="right", va="top", fontsize=c.FS_SMALL, color=c.INK, linespacing=1.2,
            bbox=c.KNOCKOUT, zorder=6)
    # Placed strictly inside plot area (>= 8 pt clear of y-axis spine, zero curve overlap)
    ax.plot([g["k_from"]], [g["app_k56"]], marker="o", markersize=1.6,
            color=c.INK, zorder=5, clip_on=False)
    ann_g = ax.annotate(
        "commits %d%s%d:\ng = %s\u00d7"
        % (g["k_from"], c.ARROW, r31[1], c.fmt_num(g["g_final"], 2)),
        xy=(g["k_from"], g["app_k56"]),
        xytext=(5.0, 1520.0), textcoords="data",
        ha="left", va="center", fontsize=c.FS_SMALL, color=c.INK, linespacing=1.18,
        arrowprops=dict(arrowstyle="-", color=c.SLATEDEEP, lw=c.LW_LEADER,
                        shrinkA=2.0, shrinkB=2.5, relpos=(1.0, 0.35)),
        bbox=dict(boxstyle="square,pad=0.08", facecolor=c.PAPER, edgecolor="none"),
        zorder=6, annotation_clip=False)
    ax.text(r32_x + 3.0, 1480,
            "R32\n%s\n%s\n%s%s%s"
            % (c.fmt_int(rr32[3]), c.fmt_int(r32["app_diff"][2]),
               c.triplet(r32["scores_from"]), c.ARROW, c.triplet(r32["scores_to"])),
            ha="left", va="center", fontsize=c.FS_SMALL, color=c.INK, linespacing=1.22,
            bbox=dict(boxstyle="square,pad=0.06", facecolor=c.TINT, edgecolor="none"), zorder=6)

    x_fig = A_L + (lock_x - A_XLIM[0]) / (A_XLIM[1] - A_XLIM[0]) * A_W
    top = A_B + A_H
    cv.plot([x_fig, x_fig], [top, top + 0.10], color=c.SLATEDEEP, lw=c.LW_AXIS,
            ls=c.LOCK_LS, clip_on=False)
    cv.text(x_fig - 0.04, top + 0.03, "lock", ha="right", va="baseline",
            fontsize=c.FS_SMALL, color=c.SLATEDEEP)
    cv.text(x_fig + 0.04, top + 0.03, "post", ha="left", va="baseline",
            fontsize=c.FS_SMALL, color=c.SLATEDEEP)

    c.panel_header(cv, 0.06, TOP_Y, "a", "")
    return ax


def panel_b(fig, cv, d):
    rob = d["tex"]["robotics"]
    R = [9, 10, 11, 12]
    trip = {r: rob["rounds"][str(r)][1] for r in R}
    floors = {r: c.floor_of(trip[r]) for r in R}
    pyt = {int(k): v for k, v in rob["pytest"].items()}
    vs, rb = rob["verify_servos"], rob["rocky_brain"]
    post = {r: r == 12 for r in R}

    def strip(geom, ylim, axis=False):
        bottom, height = geom
        ax = c.axes_in(fig, B_L, bottom, B_W, height)
        c.style_axes(ax, "y" if axis else None)
        ax.set_xlim(*B_XLIM)
        ax.set_ylim(*ylim)
        ax.set_xticks(R)
        c.lock_divider(ax, B_LOCK_X)
        if not axis:
            for side in ("left", "bottom"):
                ax.spines[side].set_visible(False)
            ax.tick_params(axis="both", which="both", length=0, labelleft=False,
                           labelbottom=False)
        return ax

    # Strip 1: passing pytest cases
    a1 = strip(STRIP_TESTS, (870, 1020))
    xs = [10, 11, 12]
    c.plot_episode(a1, "robotics", xs, [pyt[r] for r in xs], [post[r] for r in xs], ms=3.5)
    label(a1, "%d" % pyt[10], (10, pyt[10]), dy=6.2, va="bottom")
    label(a1, "%d" % pyt[11], (11, pyt[11]), dy=6.2, va="bottom")
    label(a1, "%d" % pyt[12], (12, pyt[12]), dy=6.2, va="bottom")
    cv.text(B_L, STRIP_TESTS[0] + STRIP_TESTS[1] + 0.20, "passing pytest (count)",
            ha="left", va="baseline", fontsize=c.FS_SMALL, color=c.INK)

    # Strip 2: parser tool sizes R11 -> R12
    a2 = strip(STRIP_LINES, (1150, 3150))
    for vals, fname in ((vs, "verify"), (rb, "rocky")):
        c.plot_episode(a2, "robotics", [11, 12], vals, [False, True], ms=3.5)
        label(a2, "%s %s" % (fname, c.fmt_int(vals[0])), (11, vals[0]), dx=-4.0, ha="right")
        label(a2, c.fmt_int(vals[1]), (12, vals[1]), dx=4.0, ha="left")
    cv.text(B_L, STRIP_LINES[0] + STRIP_LINES[1] + 0.06, "tool size (lines, R11%sR12)" % c.ARROW,
            ha="left", va="baseline", fontsize=c.FS_SMALL, color=c.INK)

    # Strip 3: council floor (clear of y-tick "8" at R9, closes m17)
    a3 = strip(STRIP_FLOOR, (4.5, 11.2), axis=True)
    a3.set_yticks([6, 8, 10])
    a3.axhspan(9, 11.2, facecolor=c.NEUTRAL[0], edgecolor="none", zorder=0.3)
    a3.text(10.5, 10.0, "floor \u2265 9", ha="center", va="center", fontsize=c.FS_SMALL,
            color=c.SLATEDEEP,
            bbox=dict(boxstyle="square,pad=0.08", facecolor=c.NEUTRAL[0], edgecolor="none"),
            zorder=6)
    c.plot_episode(a3, "robotics", R, [floors[r] for r in R], [post[r] for r in R], ms=3.5)
    for r in R:
        dx = 3.5 if r == 9 else 0.0
        dy = 6.8 if r != 10 else 7.2
        label(a3, c.triplet(trip[r]), (r, floors[r]), dx=dx, dy=dy, va="bottom")
    a3.set_xticklabels(["R%d" % r for r in R], fontsize=c.FS_SMALL)
    a3.set_xlabel("review round (index)", fontsize=c.FS, color=c.INK, labelpad=2.5)
    a3.set_ylabel("floor (0%s10)" % c.EN, fontsize=c.FS, color=c.INK, labelpad=2.0)
    a3.spines["bottom"].set_bounds(B_XLIM[0], 12.4)

    c.panel_header(cv, B_HEAD_X, TOP_Y, "b", "")
    return a1, a2, a3


def panel_c(fig, cv, d):
    tex = d["tex"]
    t3 = {row[0]: row for row in tex["table3"]}
    names = ["R%d" % r for r in range(25, 33)]
    two = [t3[n][3] + t3[n][5] for n in names]
    cum = [v - two[0] for v in two]
    t1 = tex["tk1"]
    t_cum = [0, t1["r21"][5], t1["r21"][5] + t1["r22_net"]]

    ylim = (-580, 5850)
    yt = np.arange(0, 5001, 1000)
    t_l = C_L + C_HW + C_GAP

    ah = c.axes_in(fig, C_L, C_B, C_HW, C_H)
    c.style_axes(ah, "y")
    ah.set_xlim(*C_HXLIM)
    ah.set_ylim(*ylim)
    ah.set_yticks(yt)
    si_ticks(ah.yaxis)
    ah.set_xticks([0, 3, 6])
    ah.set_xticklabels(["R25", "R28", "R31"], fontsize=c.FS_SMALL)
    ah.set_ylabel("slice net change (lines)", fontsize=c.FS, color=c.INK, labelpad=2.0)
    i31 = names.index("R31")
    h_xs = list(range(len(names) - 1)) + [7.3]
    c.lock_divider(ah, i31 + 0.5)
    c.plot_episode(ah, "hand1", h_xs, cum, [n == "R32" for n in names], ms=3.3)
    label(ah, c.fmt_int(cum[i31], sign=True), (i31, cum[i31]), dx=-4.0, dy=4.5, ha="right",
          va="bottom")
    # Strictly right of x = 6.5 lock divider and clear of the R32 marker (closes D001)
    label(ah, "R32\n%s" % c.fmt_int(cum[-1] - cum[i31]), (7.3, cum[-1]), dx=-2.0, dy=-9.5,
          ha="left", va="top")
    cv.text(C_L, C_B + C_H + 0.05, "Ep. 1", ha="left", va="baseline", fontsize=c.FS_SMALL,
            color=c.INK)

    at = c.axes_in(fig, t_l, C_B, C_TW, C_H)
    c.style_axes(at, "y")
    at.set_xlim(-0.35, 2.65)
    at.set_ylim(*ylim)
    at.set_yticks(yt)
    at.tick_params(axis="y", labelleft=False, length=0)
    at.set_xticks([0, 2])
    at.set_xticklabels(["R20", "R22"], fontsize=c.FS_SMALL)
    c.lock_divider(at, 0.5)
    c.plot_episode(at, "tk1", [0, 1, 2], t_cum, [False, True, True], ms=3.5)
    # Strictly right of x = 0.5 lock divider (closes D002)
    label(at, c.fmt_int(t_cum[1], sign=True), (1, t_cum[1]), dx=-2.0, dy=6.0, ha="left",
          va="bottom")
    label(at, c.fmt_int(t1["r22_net"]), (1.65, -340), ha="center", va="center")
    cv.text(t_l, C_B + C_H + 0.05, "Ep. 3", ha="left", va="baseline", fontsize=c.FS_SMALL,
            color=c.INK)

    cv.text(0.5 * (C_L + 6.44), 0.25, "review round (index)", ha="center", va="baseline",
            fontsize=c.FS, color=c.INK)
    c.panel_header(cv, C_HEAD_X, TOP_Y, "c", "")
    return ah, at


def main():
    c.setup_style()
    d = c.load_data()
    print("manuscript snippets verified: %d" % check_sources(d))
    fig = c.new_figure(H, tier="wide")
    cv = c.canvas(fig)
    panel_a(fig, cv, d)
    panel_b(fig, cv, d)
    panel_c(fig, cv, d)
    c.marker_key(cv, 6.42, FOOT_Y, align="right",
                 items=(("filled", "corpus-lock record"),
                        ("hollow", "post-snapshot record"),
                        ("rule", "18:58 EST lock")))
    c.finalize(fig, STEM, dpi=tk.HERO_DPI)


if __name__ == "__main__":
    main()
