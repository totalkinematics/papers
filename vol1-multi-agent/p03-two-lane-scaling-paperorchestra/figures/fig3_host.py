"""Figure 3: measured host envelope of the Verification and Reasoning Lanes.

Cited in sections/05_empirical_scaling_evaluation.tex (fig:host_sweep_envelope).
a: per-process resident set of Verification Lane workers and Reasoning Lane agents;
b: 1-minute load average across the five-point sweep and the S1/S2 snapshots;
c: per-agent resident set across the sweep (page-compression curve).
"""
from __future__ import annotations

import numpy as np
from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator

import p03_common as c

tk = c.tk

STEM = "fig_host_sweep_envelope"
SIZE = (6.5, 2.85)
CITED_IN = {"section": "sections/05_empirical_scaling_evaluation.tex",
            "label": "fig:host_sweep_envelope"}
PROVENANCE = [
    "Panel a: the five largest Verification Lane (L_V) processes 2426.5 / 1818.2 / 1389.7 / "
    "865.0 / 598.6 MiB and 1.00-2.87 cores (03 Sec. host_asymmetry; tab:host_asymmetry); "
    "Reasoning Lane (L_R) per-agent means 115.0 / 130.6 / 99.4 / 75.4 / 61.1 MiB (P1-P5) and "
    "85.2 / 100.1 MiB (S1/S2), < 0.1 core (tab:host_sweep, tab:host_snapshots); ratios 18.6x "
    "(vs P2) to 39.7x (vs P5) and > 28.7x CPU.",
    "Panel b: 1-minute load of P1-P5 = 7.89 / 10.85 / 5.74 / 20.43 / 10.44 at 18 / 48 / 90 / "
    "130 / 95 agents; S1 (21 agents) 15.01 -> 29.41 and S2 (18 agents) 35.27 -> 74.60 as 1-min "
    "-> 15-min load (tab:host_sweep, tab:host_snapshots); 15-core knee; sole HTTP 429 point at P4.",
    "Panel c: per-agent resident set of P1-P5 and S1/S2; free unified RAM 41% (P2), 39% (P3), "
    "34% (P4), and 33% (P5) from tab:host_sweep; 53.2% reduction from 130.6 MiB (P2) to "
    "61.1 MiB (P5).",
]
CAVEATS = [
    "P1 free-RAM percentage was not recorded and is omitted.",
    "Reasoning Lane points are per-snapshot means (GiB x 1,024 / processes), not single "
    "processes; Verification Lane points are individual processes.",
    "In panels b and c the sweep is connected in time order P1 -> P5; S1 and S2 were captured "
    "later the same day under afternoon Verification Lane contention.",
    "P3 and S2 (99.4 and 100.1 MiB) are offset horizontally in panel a so both stay visible.",
]

AX_Y, AX_H = 0.55, 2.0
A_BOX = (0.60, AX_Y, 1.45, AX_H)
B_BOX = (2.62, AX_Y, 1.70, AX_H)
C_BOX = (4.90, AX_Y, 1.50, AX_H)
LETTER_Y = 2.70
A_XLIM, A_YLIM = (-0.45, 1.45), (30.0, 4000.0)
B_XLIM, B_YLIM = (0.0, 140.0), (3.0, 120.0)
C_XLIM, C_YLIM = (0.0, 140.0), (40.0, 150.0)
XLABEL_TOP = 0.315
MS = 3.8
B_FILL = c.COBALT
S_FILL = c.VERMILION


def _xin(box, lim, v, log=False):
    if log:
        return box[0] + np.log10(v / lim[0]) / np.log10(lim[1] / lim[0]) * box[2]
    return box[0] + (v - lim[0]) / (lim[1] - lim[0]) * box[2]


def _yin(box, lim, v, log=False):
    if log:
        return box[1] + np.log10(v / lim[0]) / np.log10(lim[1] / lim[0]) * box[3]
    return box[1] + (v - lim[0]) / (lim[1] - lim[0]) * box[3]


def _pt(ax, x, y, color, marker="o", ms=MS, zorder=6, **kw):
    return ax.plot([x], [y], linestyle="none", marker=marker, ms=ms, mfc=color, mec=c.WHITE,
                   mew=0.6, zorder=zorder, clip_on=False, **kw)[0]


def _xlabel(ax, box, text):
    ax.set_xlabel(text)
    ax.xaxis.set_label_coords(0.5, (XLABEL_TOP - box[1]) / box[3])
    ax.xaxis.label.set_va("top")


def _panel_a(fig, cv):
    ax = c.axes_in(fig, *A_BOX)
    ax.set_yscale("log")
    ax.set_xlim(*A_XLIM)
    ax.set_ylim(*A_YLIM)
    ax.yaxis.set_major_locator(FixedLocator([50, 100, 200, 500, 1000, 2000]))
    ax.yaxis.set_major_formatter(FixedFormatter(["50", "100", "200", "500", "1000", "2000"]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_locator(FixedLocator([0, 1]))
    ax.xaxis.set_major_formatter(FixedFormatter([
        "Verification\n1.00" + c.EN + "2.87 cores",
        "Reasoning\n<0.1 core",
    ]))
    ax.tick_params(axis="x", length=0)
    ax.grid(False, axis="x")
    ax.set_ylabel("resident set per process (MiB)")
    a_vals = c.LV_MIB
    ax.plot([0, 0], [min(a_vals), max(a_vals)], color=c.SLATEDEEP, lw=c.LW_DATA,
            solid_capstyle="butt", zorder=3)
    for v in a_vals:
        _pt(ax, 0, v, c.SLATEDEEP)
    ax.plot([1, 1], list(c.LR_MIB), color=c.COBALT, lw=c.LW_DATA, solid_capstyle="butt",
            zorder=3)
    jitter = {"P3": -0.075, "S2": 0.075}
    for sid, _n, _g, mib, _l, _f in c.SWEEP:
        _pt(ax, 1 + jitter.get(sid, 0.0), mib, B_FILL)
    for sid, _clock, _n, _g, mib, _l in c.SNAPS:
        _pt(ax, 1 + jitter.get(sid, 0.0), mib, S_FILL, marker="s", ms=MS - 0.4)
    ys = [_yin(A_BOX, A_YLIM, v, True) for v in a_vals]
    placed = tk.spread_labels(ys, 0.118)
    xl = _xin(A_BOX, A_XLIM, 0) + 0.07
    for v, y in zip(a_vals, placed):
        c.txt(cv, xl, y, "%.1f" % v, va="center_baseline", box=ax.patch)
    # Left side: P2, P3, P4, P5 (sweep dots) cleanly separated with crisp leaders
    _lkw = dict(ha="right", va="center_baseline", fontsize=c.FS_NOTE, color=c.INK,
                arrowprops=dict(arrowstyle="-", color=c.SLATEDEEP, lw=c.LW_LEADER,
                                shrinkA=1.5, shrinkB=2.8))
    ax.annotate("130.6 (" + c.sub("P", 2) + ")", xy=(1.0, 130.6), xytext=(0.76, 158.0), **_lkw)
    ax.annotate(c.sub("P", 3), xy=(0.925, 99.4), xytext=(0.76, 108.0), **_lkw)
    ax.annotate(c.sub("P", 4), xy=(1.0, 75.4), xytext=(0.76, 75.4), **_lkw)
    ax.annotate("61.1 (" + c.sub("P", 5) + ")", xy=(1.0, 61.1), xytext=(0.76, 51.0), **_lkw)
    # Right side: P1 (sweep dot) and S2/S1 (vermilion squares) with explicit crisp leaders
    # so every Reasoning Lane point is unambiguously identified.
    _rkw = dict(ha="left", va="center_baseline", fontsize=c.FS_NOTE, color=c.INK,
                arrowprops=dict(arrowstyle="-", color=c.SLATEDEEP, lw=c.LW_LEADER,
                                shrinkA=1.5, shrinkB=2.8))
    ax.annotate(c.sub("P", 1), xy=(1.0, 115.0), xytext=(1.22, 150.0), **_rkw)
    ax.annotate(c.sub("S", 2), xy=(1.075, 100.1), xytext=(1.22, 104.0), **_rkw)
    ax.annotate(c.sub("S", 1), xy=(1.0, 85.2), xytext=(1.22, 72.0), **_rkw)
    x1 = _xin(A_BOX, A_XLIM, 1)
    y_top = _yin(A_BOX, A_YLIM, max(a_vals), True)
    y_bot = _yin(A_BOX, A_YLIM, c.LR_MIB[1], True) + 0.06
    c.double_arrow(cv, (x1, y_bot), (x1, y_top), lw=c.LW_AXIS,
                   name="Verification / Reasoning ratio")
    gx0 = xl + 0.40
    cv.plot([gx0, x1 + 0.05], [y_top, y_top], color=c.SLATEDEEP, lw=c.LW_LEADER,
            dashes=(1.2, 1.2), zorder=3)
    xt = x1 - 0.06
    c.txt(cv, xt, 1.56, "memory 18.6" + c.TIMES + c.EN + "39.7" + c.TIMES, ha="right",
          box=ax.patch)
    c.txt(cv, xt, 1.43, "CPU > 28.7" + c.TIMES, ha="right", box=ax.patch)
    return ax


def _panel_b(fig, cv):
    ax = c.axes_in(fig, *B_BOX)
    ax.set_yscale("log")
    ax.set_xlim(*B_XLIM)
    ax.set_ylim(*B_YLIM)
    ax.yaxis.set_major_locator(FixedLocator([5, 10, 20, 50, 100]))
    ax.yaxis.set_major_formatter(FixedFormatter(["5", "10", "20", "50", "100"]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_locator(FixedLocator([0, 40, 80, 120]))
    ax.set_ylabel("1-min load average (runnable threads)")
    _xlabel(ax, B_BOX, "live agent processes (count)")
    ax.plot(B_XLIM, [c.KNEE] * 2, color=c.INK, lw=c.LW_STRUCT, dashes=c.DASH["ink"], zorder=2)
    for sid, _clock, n, _g, _m, loads in c.SNAPS:
        ax.plot([n, n], [loads[0], loads[2]], color=S_FILL, lw=c.LW_DATA,
                solid_capstyle="butt", zorder=3)
        ax.plot([n - 1.6, n + 1.6], [loads[2]] * 2, color=S_FILL, lw=c.LW_DATA,
                solid_capstyle="butt", zorder=3)
        _pt(ax, n, loads[0], S_FILL, marker="s", ms=MS - 0.4)
    pts = {}
    for sid, n, _g, _m, load, _f in c.SWEEP:
        _pt(ax, n, load, B_FILL)
        pts[sid] = (_xin(B_BOX, B_XLIM, n), _yin(B_BOX, B_YLIM, load, True))
    p4x, p4y = pts["P4"]
    ax.plot([130], [c.SWEEP[3][4]], linestyle="none", marker="o", ms=8.2, mfc="none",
            mec=c.INK, mew=c.LW_AXIS, zorder=5, clip_on=False)
    c.txt(cv, pts["P1"][0] - 0.06, pts["P1"][1], c.sub("P", 1), ha="right",
          va="center_baseline", box=ax.patch)
    c.txt(cv, pts["P2"][0], pts["P2"][1] + 0.055, c.sub("P", 2), ha="center", box=ax.patch)
    c.txt(cv, pts["P5"][0] + 0.06, pts["P5"][1], c.sub("P", 5), va="center_baseline",
          box=ax.patch)
    c.txt(cv, pts["P3"][0], pts["P3"][1] - 0.135, c.sub("P", 3) + " \u00b7 90 agents",
          ha="center", box=ax.patch)
    c.txt(cv, pts["P3"][0], pts["P3"][1] - 0.26, "load 5.74", ha="center", box=ax.patch)
    c.txt(cv, B_BOX[0] + B_BOX[2] - 0.04, p4y + 0.235, c.sub("P", 4) + " \u00b7 130 agents",
          ha="right", box=ax.patch)
    c.txt(cv, B_BOX[0] + B_BOX[2] - 0.04, p4y + 0.105, "sole 429 point", ha="right", box=ax.patch)
    knee_y = _yin(B_BOX, B_YLIM, c.KNEE, True)
    c.txt(cv, _xin(B_BOX, B_XLIM, 64), knee_y + 0.035, "15-core knee", box=ax.patch)
    xs = _xin(B_BOX, B_XLIM, 25)
    y2 = _yin(B_BOX, B_YLIM, 52.0, True)
    c.txt(cv, xs, y2 + 0.01, c.sub("S", 2) + " \u00b7 18 agents", box=ax.patch)
    c.txt(cv, xs, y2 - 0.12, "load 35.27 (15-min 74.60)", box=ax.patch)
    y1 = _yin(B_BOX, B_YLIM, 21.0, True)
    c.txt(cv, xs, y1, c.sub("S", 1) + " \u00b7 21 agents", box=ax.patch)
    return ax


def _panel_c(fig, cv):
    ax = c.axes_in(fig, *C_BOX)
    ax.set_xlim(*C_XLIM)
    ax.set_ylim(*C_YLIM)
    ax.yaxis.set_major_locator(FixedLocator([50, 75, 100, 125, 150]))
    ax.xaxis.set_major_locator(FixedLocator([0, 40, 80, 120]))
    ax.set_ylabel("resident set per agent (MiB)")
    _xlabel(ax, C_BOX, "live agent processes (count)")
    xs = [s[1] for s in c.SWEEP]
    ys = [s[3] for s in c.SWEEP]
    ax.plot(xs, ys, color=c.COBALT, lw=c.LW_DATA, linestyle="-", solid_joinstyle="round",
            zorder=3)
    pts = {}
    for sid, n, _g, mib, _l, free in c.SWEEP:
        _pt(ax, n, mib, B_FILL)
        pts[sid] = (_xin(C_BOX, C_XLIM, n), _yin(C_BOX, C_YLIM, mib))
    # Crisp directional arrowheads along P1 -> P2 -> P3 -> P4 -> P5 (clarifying P4 -> P5 reversal)
    from matplotlib.patches import Polygon as _Poly
    for a_id, b_id, frac in (("P1", "P2", 0.56), ("P2", "P3", 0.54),
                             ("P3", "P4", 0.56), ("P4", "P5", 0.58)):
        pa = np.array(pts[a_id], dtype=float)
        pb = np.array(pts[b_id], dtype=float)
        seg = pb - pa
        u = seg / float(np.linalg.norm(seg))
        nrm = np.array([-u[1], u[0]])
        tip = pa + frac * seg + 0.025 * u
        base = tip - 0.056 * u
        cv.add_patch(_Poly([tip, base + 0.026 * nrm, base - 0.026 * nrm],
                           closed=True, fc=c.COBALT, ec="none", lw=0, zorder=5))
    for sid, _clock, n, _g, mib, _l in c.SNAPS:
        _pt(ax, n, mib, S_FILL, marker="s", ms=MS - 0.4)
        pts[sid] = (_xin(C_BOX, C_XLIM, n), _yin(C_BOX, C_YLIM, mib))
    free = {s[0]: s[5] for s in c.SWEEP}
    c.txt(cv, pts["P1"][0] - 0.06, pts["P1"][1], c.sub("P", 1), ha="right",
          va="center_baseline", box=ax.patch)
    c.txt(cv, pts["P2"][0], pts["P2"][1] + 0.065, c.sub("P", 2) + " \u00b7 %d\u2009%%" % free["P2"],
          ha="center", box=ax.patch)
    c.txt(cv, pts["P3"][0] + 0.045, pts["P3"][1] + 0.06,
          c.sub("P", 3) + " \u00b7 %d\u2009%%" % free["P3"], box=ax.patch)
    (x3, y3), (x4, y4), (x5, y5) = pts["P3"], pts["P4"], pts["P5"]
    xr = x4 - 0.105
    y_up = y4 + (x4 - xr) / (x4 - x3) * (y3 - y4)
    y_lo = y4 - (x4 - xr) / (x4 - x5) * (y4 - y5)
    c.txt(cv, xr, 0.5 * (y_up + y_lo), c.sub("P", 4) + " \u00b7 %d\u2009%%" % free["P4"],
          ha="right", va="center", box=ax.patch)
    c.txt(cv, pts["P5"][0], pts["P5"][1] - 0.13, c.sub("P", 5) + " \u00b7 %d\u2009%%" % free["P5"],
          ha="center", box=ax.patch)
    for sid in ("S1", "S2"):
        c.txt(cv, pts[sid][0] + 0.06, pts[sid][1], c.sub("S", sid[1]), va="center_baseline",
              box=ax.patch)
    x0 = C_BOX[0] + 0.07
    c.txt(cv, x0, 0.98, MINUS_PCT, box=ax.patch)
    c.txt(cv, x0, 0.85, c.sub("P", 2) + " \u2192 " + c.sub("P", 5), box=ax.patch)
    c.txt(cv, x0, 0.66, "%: free unified RAM", color=c.SLATEDEEP, box=ax.patch)
    return ax


MINUS_PCT = c.MINUS + "53.2\u2009% per agent"


def build():
    fig = c.new_figure(SIZE[1])
    cv = c.canvas(fig)
    _panel_a(fig, cv)
    _panel_b(fig, cv)
    _panel_c(fig, cv)
    for x, s in ((0.06, "a"), (2.20, "b"), (4.48, "c")):
        c.txt(cv, x, LETTER_Y, s, size=c.FS_LABEL, weight="bold")
    return fig
