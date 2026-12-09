"""Figure 5 (Section 6): cross-episode phase portrait of autonomous repair
trajectories. Redrawn at exact 4.60 in text-measure width (two-panel figure),
pure Inter >= 7 pt (zero mathtext fallbacks), panel letters only.

Run:  python3 -B figures/make_fig_cross_episode_phase_portrait.py
"""

from __future__ import annotations

import math

from matplotlib.patches import Polygon, Rectangle
from matplotlib.ticker import FixedLocator, NullFormatter

import _p02_common as c

tk = c.tk
STEM = "fig_cross_episode_phase_portrait"
SEC3 = "03_formal_theory.tex"
SEC5 = "05_episode1_hand1.tex"
SEC6 = "06_episode2_and_episode3.tex"

# Exact 4.60 in text measure
W = tk.TEXT_WIDTH_IN           # 4.60 in
RIGHT = 4.54
BASE_DY = 0.035
AX_L, AX_R = 0.48, 4.50
CAP = 8
MS = {"o": 4.0, "s": 3.7, "^": 4.4, "D": 3.5}

# Panel b (bottom): floors per round without a full LOC trace
B_B = 0.45
B_BAND = 0.195
B_YLIM = (5.5, 9.5)
B_XLIM = (-0.55, 14.45)
DOG_X0 = 4.9
FRAME_X = (4.4, 14.4)
B_TOP = B_B + B_BAND * (B_YLIM[1] - B_YLIM[0])
B_HEAD = B_TOP + 0.08

# Panel a (top): phase portrait (direct labels replace episode key and top banner)
BAND = 0.345
A_YLIM = (2.5, 9.58)
A_XLIM = (-460.0, 5600.0)
OFFSET = {"tk1": 0.20, "hand1": -0.10, "robotics": -0.32}
A_B = B_HEAD + 0.45
A_TOP = A_B + BAND * (A_YLIM[1] - A_YLIM[0])
A_HEAD = A_TOP + 0.10
H = round(A_HEAD + 0.13, 2)    # ~4.40 in at exact 4.60 in width (shares page cleanly with text)

H_ROUNDS = ["R%d" % r for r in range(25, 33)]


def xin(x):
    return AX_L + (x - A_XLIM[0]) / (A_XLIM[1] - A_XLIM[0]) * (AX_R - AX_L)


def yin(y):
    return A_B + (y - A_YLIM[0]) * BAND


def bxin(s):
    return AX_L + (s - B_XLIM[0]) / (B_XLIM[1] - B_XLIM[0]) * (AX_R - AX_L)


def byin(y):
    return B_B + (y - B_YLIM[0]) * B_BAND


def rect(cv, x, y, w, h, fc, ec="none", lw=0.0, ls="solid", z=2.0, r=None):
    p = Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls,
                  joinstyle="miter", zorder=z, clip_on=False)
    cv.add_patch(p)
    return p


def text(cv, x, y, s, ha="left", colour=None, fs=None, bold=False, z=6, **kw):
    return cv.text(x, y, s, ha=ha, va="baseline", fontsize=fs or c.FS_SMALL,
                   fontweight="bold" if bold else "normal", color=colour or c.INK,
                   zorder=z, **kw)


def extent_in(t):
    fig = t.figure
    bb = t.get_window_extent(fig.canvas.get_renderer())
    return bb.x0 / fig.dpi, bb.x1 / fig.dpi, bb.y0 / fig.dpi, bb.y1 / fig.dpi


def fits(t, x_max, x_min=None):
    x0, x1, _y0, _y1 = extent_in(t)
    if x1 > x_max + 1e-3 or (x_min is not None and x0 < x_min - 1e-3):
        raise AssertionError("%r spans %.3f-%.3f in, outside %s-%.3f in"
                             % (t.get_text(), x0, x1, x_min, x_max))
    return x1 - x0


def leader(cv, xs, ys, colour=None, ls="-", lw=None, z=5):
    cv.plot(xs, ys, color=colour or c.SLATEDEEP, lw=lw or c.LW_LEADER, ls=ls,
            solid_capstyle="butt", clip_on=False, zorder=z)


def arrow_head(cv, frm, to, colour, back=0.0, length=0.055, width=0.042, z=6.5):
    (x0, y0), (x1, y1) = frm, to
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    tx, ty = x1 - ux * back, y1 - uy * back
    bx, by = tx - ux * length, ty - uy * length
    px, py = -uy * width / 2.0, ux * width / 2.0
    cv.add_patch(Polygon([(tx, ty), (bx + px, by + py), (bx - px, by - py)], closed=True,
                         facecolor=colour, edgecolor=colour, linewidth=0.3, joinstyle="miter",
                         zorder=z, clip_on=False))
    return bx, by


def ceiling(ax):
    ax.axhline(CAP + 0.5, color=c.SLATEDEEP, lw=c.LW_AXIS, ls=(0, (4.0, 2.0)), zorder=1.6)


def bands(ax, lo, hi):
    ax.set_yticks(range(lo, hi + 1))
    ax.set_yticklabels([str(k) for k in range(lo, hi + 1)])
    ax.yaxis.set_minor_locator(FixedLocator([k + 0.5 for k in range(lo, hi + 1)]))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.tick_params(axis="y", which="both", length=0, pad=3.5)
    ax.grid(True, axis="y", which="minor")


def tracks(d):
    tex, ep = d["tex"], d["episodes"]
    t3 = {r[0]: r for r in tex["table3"]}
    two = [t3[n][3] + t3[n][5] for n in H_ROUNDS]
    rob, t1 = tex["robotics"], tex["tk1"]
    r_rounds = list(range(9, 13))
    d_rounds = list(range(tex["dog1_window"][0], tex["dog1_window"][1] + 1))
    return {
        "h_x": [v - two[0] for v in two],
        "h_floor": [c.floor_of(t3[n][7]) for n in H_ROUNDS],
        "h_post": [n == "R32" for n in H_ROUNDS],
        "r_rounds": r_rounds,
        "r_floor": [c.floor_of(rob["rounds"][str(r)][1]) for r in r_rounds],
        "r_post": [r == 12 for r in r_rounds],
        "r_x": [0, rob["r12_diff"][3]],
        "t_floor": [c.floor_of(t1["r20"][1]), ep["post"]["tk1_r21_floor"],
                    ep["post"]["tk1_r22_floor"]],
        "t_x": [0, t1["r21"][5], t1["r21"][5] + t1["r22_net"]],
        "t_x22": t1["r21"][5] + t1["r22_net"],
        "d_rounds": d_rounds,
        "d_floor": [c.floor_of(ep["dog1_window"][str(r)]) for r in d_rounds],
    }


def check_sources(d, T):
    tex = d["tex"]
    s32 = tex["r32"]
    rob, t1 = tex["robotics"], tex["tk1"]
    plus, minus, net = s32["diff_two_files"]
    files, ins, dels, _rnet = rob["r12_diff"]
    sha21, _time21, f21, i21, d21, _n21 = t1["r21"]

    n = c.assert_in_tex(
        SEC6,
        r"beneath the floor ceiling $x_{\mathrm{cap}} = %d$" % CAP,
        r"(\textup{\texttt{hand1}} \mbox{R25--R32}: \num{%d} slice net lines, \num{%d} in \textup{\texttt{app/main.py}}, floor \num{%d} $\to$ \num{%d}, mean \num{%.2f} $\to$ \num{%.2f})"
        % (net, s32["app_diff"][2], s32["floor_from"], s32["floor_to"],
           s32["mean_from"], s32["mean_to"]),
        r"(\textup{\texttt{tk1}} \mbox{R20--R22} \textup{\texttt{%s}}: \num{%d} slice net lines, floor \num{8} $\to$ \num{9}, \textup{\texttt{9/10/9}})"
        % (t1["r22"][0], t1["r22_net"]),
        r"diffstat \tkcode{569a0af..177f532}: \num{%d} files, \num{+%d}/\num{-%d} lines"
        % (files, ins, dels),
        r"(commit \tkcode{%s}, \mbox{2026-12-08} 19:34:28~EST, \num{%d} files, \num{+%d}/\num{-%d} lines"
        % (sha21, f21, i21, d21),
    )
    n += c.assert_in_tex(
        SEC5,
        r"records \num{%d} insertions and \num{%d} deletions (\num{%d} slice net lines)"
        % (plus, minus, net),
    )
    return n


def episode_key(cv, fig, x0, y1, y2):
    row1 = [("hand1", "Ep. 1 hand1/firmware-app"), ("robotics", "Ep. 2 robotics-builds/full")]
    row2 = [("tk1", "Ep. 3 tk1/sim-kinebench-ios"), (None, "post-snapshot record")]
    for y, items in ((y1, row1), (y2, row2)):
        x = x0
        yc = y + 0.028
        for ep, s in items:
            if ep:
                m = c.EPISODES[ep]["marker"]
                cv.plot([x + 0.035], [yc], ls="none", clip_on=False, zorder=6,
                        **c.series_style(ep, markersize=MS[m]))
            else:
                cv.plot([x + 0.035], [yc], ls="none", marker="o", markersize=MS["o"],
                        markerfacecolor=c.PAPER, markeredgecolor=c.SLATEDEEP, markeredgewidth=0.9,
                        clip_on=False, zorder=6)
            t = text(cv, x + 0.10, y, s, colour=c.SLATEDEEP)
            x += 0.10 + c.text_size_in(fig, t)[0] + 0.18


def panel_a(fig, cv, d, T):
    tex = d["tex"]
    s32 = tex["r32"]
    t3 = {r[0]: r for r in tex["table3"]}

    ax = c.axes_in(fig, AX_L, A_B, AX_R - AX_L, A_TOP - A_B)
    c.style_axes(ax, None)
    ax.set_xlim(*A_XLIM)
    ax.set_ylim(*A_YLIM)
    bands(ax, 3, 9)
    xt = list(range(0, 5001, 1000))
    ax.set_xticks(xt)
    ax.set_xticklabels([c.fmt_int(v) for v in xt])
    ax.tick_params(axis="x", length=2.5)
    ax.grid(True, axis="x", which="major")
    ax.set_ylabel("council floor (0%s10)" % c.EN, fontsize=c.FS, color=c.INK, labelpad=4.0)
    ceiling(ax)

    def ys(ep, floors):
        return [f + OFFSET[ep] for f in floors]

    c.plot_episode(ax, "robotics", T["r_x"], ys("robotics", T["r_floor"][2:]), [False, True],
                   ms=MS["s"], zorder=3.0)
    c.plot_episode(ax, "tk1", T["t_x"], ys("tk1", T["t_floor"]), [False, True, True], ms=MS["^"],
                   zorder=3.1)
    hy = ys("hand1", T["h_floor"])
    c.plot_episode(ax, "hand1", T["h_x"], hy, T["h_post"], ms=MS["o"], zorder=3.2)

    p31 = (xin(T["h_x"][-2]), yin(hy[-2]))
    p32 = (xin(T["h_x"][-1]), yin(hy[-1]))
    r_marker = (MS["o"] / 2.0 + 0.45) / 72.0
    arrow_head(cv, p31, p32, c.COBALT, back=r_marker + 0.025)
    ty = ys("tk1", T["t_floor"])
    p21 = (xin(T["t_x"][1]), yin(ty[1]))
    p22 = (xin(T["t_x"][2]), yin(ty[2]))
    arrow_head(cv, p21, p22, c.GREEN, back=r_marker + 0.028)

    # Slim opaque knockout for gridlines only; every label sits >= 2.0 pt clear
    # of all data markers, arrowheads, and the dashed y = 8.5 ceiling rule.
    slim_ko = dict(boxstyle="square,pad=0.05", facecolor=c.PAPER, edgecolor="none")

    def lab(s, x, y, dx, dy, ha, va="center", knockout=True):
        kw = dict(bbox=slim_ko) if knockout else {}
        return cv.text(xin(x) + dx, yin(y) + dy, s, ha=ha, va=va, fontsize=c.FS_SMALL,
                       color=c.INK, zorder=6, **kw)

    hx = dict(zip(H_ROUNDS, zip(T["h_x"], hy)))
    # At BAND = 0.36 in (25.92 pt/unit) and hand1 offset -0.10:
    #   band-8 markers sit at y = 7.90 (15.55 pt below y = 8.5 ceiling).
    #   up = +0.122 in (+8.8 pt) -> box bottom ~5.0 pt above center (>= 2.5 pt clear of marker),
    #                               box top ~12.6 pt above center (>= 2.9 pt clear of ceiling).
    up, down = 0.118, -0.126
    lab("R25", *hx["R25"], -0.090, -0.022, "right")
    t26 = lab("R26 (Opus %d: stale rebase)" % min(t3["R26"][7]), *hx["R26"], 0.088, 0.0, "left")
    lab("R27", *hx["R27"], 0.055, -0.125, "left")
    for name in ("R28", "R30", "R32"):
        lab(name, *hx[name], 0.0, up, "center")
    for name in ("R29", "R31"):
        lab(name, *hx[name], 0.0, down, "center")
    ry = ys("robotics", T["r_floor"][2:])
    lab("R20", T["t_x"][0], ty[0], -0.090, 0.0, "right")
    lab("R21", T["t_x"][1], ty[1], 0.090, 0.0, "left")
    lab("R22", T["t_x"][2], ty[2], -0.090, 0.0, "right")
    lab("R11", T["r_x"][0], ry[0], -0.090, 0.0, "right")
    lab("R12\u2021", T["r_x"][1], ry[1], 0.0, -0.132, "center")
    fits(t26, AX_R)

    # Direct Ep. 3 transition annotation inside band 9 (replaces chart-title-like top banner)
    t1 = tex["tk1"]
    e3_x = xin(1850)
    e3_y = yin(9.18)
    e3_t = cv.text(
        e3_x, e3_y,
        "Ep. 3 (tk1) R21 %s R22 (%s):\n%s slice lines; floor 8 %s 9 (9/10/9)"
        % (c.ARROW, t1["r22"][0], c.fmt_int(t1["r22_net"]), c.ARROW),
        ha="left", va="center", fontsize=c.FS_SMALL, color=c.INK, linespacing=1.18,
        bbox=slim_ko, zorder=6)
    fits(e3_t, AX_R - 0.02)
    xm_tk = 0.5 * (p21[0] + p22[0])
    ym_tk = 0.5 * (p21[1] + p22[1])
    leader(cv, [xm_tk + 0.04, e3_x - 0.04], [ym_tk + 0.04, e3_y],
           colour=c.GREEN, ls=tk.linestyle_for("green"))

    # Direct trajectory labels (replacing episode key; completely clear of all lines)
    ep1_t = text(cv, xin(1850), yin(4.55), "Ep. 1: hand1/firmware-app",
                 ha="left", colour=c.INK, bbox=slim_ko)
    fits(ep1_t, AX_R)
    leader(cv, [xin(1820), xin(1260)], [yin(4.55) + 0.03, yin(5.05)])

    ep2_t = text(cv, xin(720), yin(7.32), "Ep. 2\nrobotics-builds",
                 ha="center", colour=c.INK, linespacing=1.05, bbox=slim_ko)
    leader(cv, [xin(720), xin(720)], [yin(7.32) - 0.025, yin(ry[0]) + 0.025])

    t = text(cv, AX_R - 0.03, yin(CAP + 0.5) + 0.055,
             "floor ceiling = %d" % CAP, ha="right", colour=c.SLATEDEEP, bbox=slim_ko)
    fits(t, AX_R)

    xm = 0.5 * (p31[0] + p32[0])
    ym = 0.5 * (p31[1] + p32[1])
    l1 = yin(5.85)
    l2 = l1 - 0.13
    n1 = text(cv, xm - 0.18, l1, "R31 %s R32 (%s): Tier-1 climb" % (c.ARROW, t3["R32"][2]),
              ha="center", bold=True, bbox=slim_ko)
    n2 = text(cv, xm - 0.18, l2, "slice %s (%s app); floor %d %s %d"
              % (c.fmt_int(s32["diff_two_files"][2]), c.fmt_int(s32["app_diff"][2]),
                 s32["floor_from"], c.ARROW, s32["floor_to"]), ha="center", bbox=slim_ko)
    for t in (n1, n2):
        fits(t, AX_R, AX_L)
    leader(cv, [xm, xm], [ym - 0.025, extent_in(n1)[3] + 0.03])

    text(cv, 0.5 * (AX_L + AX_R), A_B - 0.31,
         "cumulative slice net growth, module + tests (lines)", ha="center", fs=c.FS)
    return ax


def panel_b(fig, cv, d, T):
    ax = c.axes_in(fig, AX_L, B_B, AX_R - AX_L, B_TOP - B_B)
    c.style_axes(ax, None)
    ax.set_xlim(*B_XLIM)
    ax.set_ylim(*B_YLIM)
    bands(ax, 6, 9)
    ceiling(ax)
    r_slots = list(range(len(T["r_rounds"])))
    d_slots = [DOG_X0 + (r - T["d_rounds"][0]) for r in T["d_rounds"]]
    names = ["R%d" % r for r in T["r_rounds"]]
    names[-1] += "\u2021"
    ax.set_xticks(r_slots + d_slots)
    d_labels = ["R%d" % r if r % 2 == 0 or r == 31 else "" for r in T["d_rounds"]]
    ax.set_xticklabels(names + d_labels)
    ax.tick_params(axis="x", length=2.5)
    ax.set_ylabel("council floor (0%s10)" % c.EN, fontsize=c.FS, color=c.INK, labelpad=4.0)
    c.plot_episode(ax, "robotics", r_slots, T["r_floor"], T["r_post"], ms=MS["s"])
    c.plot_episode(ax, "dog1", d_slots, T["d_floor"], [False] * len(d_slots), ms=MS["D"])

    # Axis-break double-slash mark on bottom spine between R12 and R22 (closes F-A3-08)
    xb = bxin(3.85)
    cv.add_patch(Rectangle((xb - 0.038, B_B - 0.025), 0.076, 0.050, facecolor=c.PAPER,
                           edgecolor="none", zorder=5, clip_on=False))
    for dx in (-0.018, 0.018):
        cv.plot([xb + dx - 0.016, xb + dx + 0.016], [B_B - 0.032, B_B + 0.032],
                color=c.SLATEDEEP, lw=c.LW_AXIS, ls="-", clip_on=False, zorder=6)

    fx0, fx1 = bxin(FRAME_X[0]), bxin(FRAME_X[1])
    gy = byin(9) - BASE_DY
    t = text(cv, bxin(-0.45), gy, "Ep. 2 R9%sR12" % c.EN)
    fits(t, fx0 - 0.05)
    t = text(cv, fx0 + 0.06, gy, "dog1 R22%sR31: unverified candidate" % c.EN)
    fits(t, fx1 - 0.04)

    fig.canvas.draw()
    lows = [extent_in(t)[2] for t in ax.get_xticklabels() if t.get_text()]
    y0 = min(lows) - 0.03
    rect(cv, fx0, y0, fx1 - fx0, B_TOP - y0, "none", ec=c.AMBER, lw=c.LW_AXIS, z=4)
    text(cv, 0.5 * (AX_L + AX_R), 0.06, "review round (index)", ha="center", fs=c.FS)
    c.panel_header(cv, 0.06, B_HEAD, "b", "")
    return ax, y0


def main():
    c.setup_style()
    d = c.load_data()
    T = tracks(d)
    n_checks = check_sources(d, T)
    fig = c.new_figure(H, tier="text")
    cv = c.canvas(fig)
    panel_a(fig, cv, d, T)
    c.panel_header(cv, 0.06, A_HEAD, "a", "")
    text(cv, RIGHT, A_HEAD, "hollow: post-snapshot \u00b7 offset inside floor bands",
         ha="right", colour=c.SLATE)
    panel_b(fig, cv, d, T)
    print("manuscript snippets verified: %d; size %.2f x %.2f in" % (n_checks, W, H))
    c.finalize(fig, STEM)


if __name__ == "__main__":
    main()
