"""Figure 2: Little's Law capacity surface and the cost of over-provisioning.

Cited in sections/03_two_lane_capacity_model.tex (fig:rpm_littles_law_surface).
Panel a re-plots tab:rpm_batching_grid (L* and floor(0.80 L*) for 60, 100 and
120 RPM); panel b evaluates eq:task_turnaround, the throughput bound in the
proof of prop:queue_dominance and the measured per-agent resident set.
"""
from __future__ import annotations

import numpy as np
from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator

import p03_common as c

tk = c.tk

STEM = "fig_rpm_littles_law_surface"
SIZE = (6.5, 3.45)
CITED_IN = {"section": "sections/03_two_lane_capacity_model.tex",
            "label": "fig:rpm_littles_law_surface"}
PROVENANCE = [
    "Panel a lines: L* = (RPM_cap / 60) W_turn (eq:rpm_little) for 60, 100 and 120 RPM over "
    "W_turn = 10-60 s; hollow circles: the safe caps floor(0.80 L*) printed in "
    "tab:rpm_batching_grid Panel B (8/24/38/48, 13/40/64/80, 16/48/76/96).",
    "Panel a regimes: chattering 10 s, unbatched 30 s, batched 48 s, deep 60 s "
    "(tab:rpm_batching_grid Panel A); L* at 100 RPM 16.7 (chattering) and 80-100 (streaming).",
    "Panel a ceiling: Reasoning Lane (L_R) RAM ceiling floor(9.60 / 0.10) = 96 agents "
    "(eq:reason_cap), which ties the 120 RPM / 60 s cap (tab:rpm_batching_grid note b).",
    "Panel a wedge: N in [0.65 L*, 0.85 L*] (f_L in [0.65, 0.85], 03 Sec. rpm_math), drawn "
    "for the 100 RPM reference only.",
    "Panel b: max(1, N/L*) (eq:task_turnaround) and min(1, N/L*) "
    "(lambda(N) = min(N / W_turn, lambda_cap) in the proof of prop:queue_dominance) for "
    "L* = 75-100 (W_turn = 45-60 s at 100 RPM, giving unthrottled 15-20 min for K = 20 turns); "
    "1000/100 = 10.0 and 1000/75 = 13.3 give the printed 10.0x-13.3x convoy; cycle = 600 s and "
    "W_wait(1000) = 540-555 s at 100 RPM.",
    "Panel c: N x m_R for the measured m_R = 61.1-130.6 MiB (tab:unit_reconciliation); "
    "squares: P1-P5 totals 2.02 / 6.12 / 8.74 / 9.57 / 5.67 GiB at 18 / 48 / 90 / 130 / 95 "
    "agents (tab:host_sweep); host 24.0 GiB; Reasoning Lane L_R 9.60 GiB; "
    "1,000 x 61.1 MiB = 59.7 GiB (~60 GiB working set).",
    "Envelope 55-75 agents (03 Sec. rpm_math).",
]
CAVEATS = [
    "Analytical figure: 60, 100 and 120 RPM are illustrative reference ceilings from public "
    "provider documentation; institutional quota overrides are unobservable.",
    "tau_TTL has no value in the manuscript, so the prompt-cache eviction boundary is stated "
    "as the symbolic condition W_wait > tau_TTL rather than drawn at a fixed position.",
    "The f_L wedge is drawn only at 100 RPM to avoid overlapping wedges.",
    "P1 total plotted as 2.02 GiB (harmonized binary table value; raw summary rounded to 2.10 GiB).",
]

A_BOX = (0.48, 0.70, 2.04, 2.52)
BT_BOX = (3.92, 1.98, 1.44, 1.24)
BB_BOX = (3.92, 0.70, 1.44, 1.08)
LETTER_Y = 3.30
XLABEL_TOP = 0.335
WEDGE = c.mix(c.COBALT, 0.14)
COMPLETION_FILL = c.mix(c.VERMILION, 0.14)
THROUGHPUT_FILL = c.mix(c.COBALT, 0.14)
ENVELOPE_FILL = c.mix(c.SLATE, 0.10)
RPM_DASH = {60: c.DASH["vermilion"], 100: None, 120: c.DASH["mauve"]}


def _line(ax, x, y, color, dashes=None, lw=c.LW_DATA, **kw):
    if dashes:
        return ax.plot(x, y, color=color, lw=lw, dashes=dashes, solid_capstyle="butt", **kw)[0]
    return ax.plot(x, y, color=color, lw=lw, linestyle="-", solid_capstyle="butt", **kw)[0]


def _xlabel(ax, box, text):
    ax.set_xlabel(text)
    ax.xaxis.set_label_coords(0.5, (XLABEL_TOP - box[1]) / box[3])
    ax.xaxis.label.set_va("top")


def _panel_a(fig, cv):
    ax = c.axes_in(fig, *A_BOX)
    ax.set_xlim(4, 60)
    ax.set_ylim(0, 132)
    ww = np.array([10.0, 60.0])
    ls100 = 100.0 / 60.0 * ww
    ax.fill_between(ww, c.F_L_RANGE[0] * ls100, c.F_L_RANGE[1] * ls100, color=WEDGE, lw=0,
                    zorder=1)
    ax.plot([4, 60], [c.LR_RAM_AGENTS] * 2, color=c.INK, lw=c.LW_STRUCT,
            dashes=c.DASH["ink"], zorder=2)
    lines = []
    for rpm in (120, 100, 60):
        lines.append(_line(ax, ww, rpm / 60.0 * ww, c.COBALT, RPM_DASH[rpm], zorder=3))
    for rpm in c.RPM_LEVELS:
        ax.plot(c.W_TURN, c.SAFE_CAP[rpm], linestyle="none", marker="o", ms=3.6,
                mfc=c.WHITE, mec=c.COBALT, mew=c.LW_AXIS, clip_on=False, zorder=5)
    tk.direct_label_lines(ax, lines, ["120 RPM", "100 RPM", "60 RPM"], pad_pt=6.0,
                          fontsize=c.FS_NOTE)
    ax.xaxis.set_major_locator(FixedLocator(c.W_TURN))
    ax.xaxis.set_major_formatter(FixedFormatter(
        ["%d\n%s" % (w, r) for w, r in zip(c.W_TURN, c.REGIMES)]))
    ax.yaxis.set_major_locator(FixedLocator(range(0, 121, 20)))
    # Composed Inter axis labels with 7.0 pt scripts and exact U+22C6 star (zero < 7.0 pt glyphs)
    c.rich_text(cv, A_BOX[0] + 0.5 * A_BOX[2], XLABEL_TOP,
                [("t", "turn duration "), ("i", "W"), ("sub", "turn"), ("t", " (s)")],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK, ha="center", va="top")
    c.rich_text(cv, A_BOX[0] - 0.36, A_BOX[1] + 0.5 * A_BOX[3],
                [("t", "concurrent agents "), ("i", "L"), ("star",), ("t", " (count)")],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK, ha="center", va="center", rotation=90.0)
    c.txt(ax, 5.0, 100.0, "Reasoning RAM cap: 96 agents", box=ax.patch)
    lx_a = A_BOX[0] + (5.0 - 4.0) / (60.0 - 4.0) * A_BOX[2]
    ly_85 = A_BOX[1] + 85.0 / 132.0 * A_BOX[3]
    c.rich_text(cv, lx_a, ly_85,
                [("i", "L", c.FS_LABEL), ("star",), ("t", " at 100 RPM:", c.FS_NOTE)],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK, box=ax.patch)
    c.txt(ax, 5.0, 77.5, "16.7 chattering", box=ax.patch)
    c.txt(ax, 5.0, 70.0, "80\u2013100 streaming", box=ax.patch)
    # Direct annotations replacing the former legend key (zero legend chrome).
    lx_cap = A_BOX[0] + (37.5 - 4.0) / (60.0 - 4.0) * A_BOX[2]
    ly_cap = A_BOX[1] + 15.5 / 132.0 * A_BOX[3]
    c.rich_text(cv, lx_cap, ly_cap,
                [("t", "safe cap: 0.80 ", c.FS_NOTE), ("i", "L", c.FS_LABEL), ("star",),
                 ("t", ", rounded down", c.FS_NOTE)],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK, ha="center", va="top", box=ax.patch)
    ax.annotate(
        "", xy=(48.0, 35.8), xytext=(39.0, 16.5),
        arrowprops=dict(arrowstyle="-", color=c.SLATEDEEP, lw=c.LW_LEADER, shrinkA=2, shrinkB=2),
    )
    # Direct label at the right edge of the f_L wedge (between 100 RPM and 60 RPM; zero crossing).
    fx_w = A_BOX[0] + A_BOX[2] + 6.0 / 72.0
    fy_w = A_BOX[1] + 76.0 / 132.0 * A_BOX[3]
    c.rich_text(cv, fx_w, fy_w + 0.055,
                [("i", "f", c.FS_LABEL), ("sub_i", "L"), ("t", " = 0.65" + c.EN + "0.85", c.FS_NOTE)],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK, color=c.SLATEDEEP, va="center_baseline")
    c.txt(cv, fx_w, fy_w - 0.075, "(100 RPM)", size=c.FS_NOTE, color=c.SLATEDEEP,
          va="center_baseline")
    return ax


def _log_axes(ax, xlim, ylim, yticks, ylabels):
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.xaxis.set_major_locator(FixedLocator([10, 100, 1000]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_locator(FixedLocator(yticks))
    ax.yaxis.set_major_formatter(FixedFormatter(ylabels))
    ax.yaxis.set_minor_locator(NullLocator())


def _panel_b(fig, cv):
    lo, hi = c.POOL
    n = np.geomspace(10, 1000, 400)
    top = c.axes_in(fig, *BT_BOX)
    _log_axes(top, (10, 1000), (0.07, 60), [0.1, 1, 10], ["0.1", "1", "10"])
    top.set_xticklabels([])
    top.axvspan(*c.ENVELOPE, color=ENVELOPE_FILL, lw=0, zorder=0.5)
    slow, fast = np.maximum(1, n / hi), np.maximum(1, n / lo)
    top.fill_between(n, slow, fast, color=COMPLETION_FILL, lw=0, zorder=1)
    for y in (slow, fast):
        _line(top, n, y, c.VERMILION, c.DASH["vermilion"], zorder=3)
    tlo, thi = np.minimum(1, n / hi), np.minimum(1, n / lo)
    top.fill_between(n, tlo, thi, color=THROUGHPUT_FILL, lw=0, zorder=1)
    for y in (tlo, thi):
        _line(top, n, y, c.COBALT, None, zorder=3)
    top.set_ylabel(r"normalized ratio ($\times$)")
    c.txt(top, 11.5, 19.0, "completion time", box=top.patch)
    bx_l = _x_in(BT_BOX, (10, 1000), 11.5)
    bx_r = _x_in(BT_BOX, (10, 1000), 880.0)
    c.rich_text(cv, bx_l, _y_in(BT_BOX, (0.07, 60), 8.8),
                [("t", "max(1, ", c.FS_NOTE), ("i", "N/L", c.FS_LABEL), ("star",), ("t", ")", c.FS_NOTE)],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK, box=top.patch)
    c.rich_text(cv, bx_l, _y_in(BT_BOX, (0.07, 60), 3.8),
                [("i", "L", c.FS_LABEL), ("star",), ("t", " = 75" + c.EN + "100", c.FS_NOTE)],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK, box=top.patch)
    c.txt(top, 880, 0.36, "throughput", ha="right", box=top.patch)
    c.rich_text(cv, bx_r, _y_in(BT_BOX, (0.07, 60), 0.16),
                [("t", "min(1, ", c.FS_NOTE), ("i", "N/L", c.FS_LABEL), ("star",), ("t", ")", c.FS_NOTE)],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK, ha="right", box=top.patch)

    bot = c.axes_in(fig, *BB_BOX)
    _log_axes(bot, (10, 1000), (0.5, 200), [1, 10, 100], ["1", "10", "100"])
    bot.xaxis.set_major_formatter(FixedFormatter(["10", "100", "1000"]))
    bot.axvspan(*c.ENVELOPE, color=ENVELOPE_FILL, lw=0, zorder=0.5)
    m_lo, m_hi = (v / 1024.0 for v in c.LR_MIB)
    bot.fill_between(n, n * m_lo, n * m_hi, color=THROUGHPUT_FILL, lw=0, zorder=1)
    for m in (m_lo, m_hi):
        _line(bot, n, n * m, c.COBALT, None, lw=c.LW_DATA, zorder=3)
    _line(bot, [10, 1000], [c.HOST_GIB] * 2, c.INK, None, lw=c.LW_STRUCT, zorder=2)
    _line(bot, [10, 1000], [c.LR_GIB] * 2, c.INK, c.DASH["ink"], lw=c.LW_STRUCT, zorder=2)
    procs = [s[1] for s in c.SWEEP]
    gib = [s[2] for s in c.SWEEP]
    bot.plot(procs, gib, linestyle="none", marker="s", ms=4.0, mfc=c.INK, mec=c.WHITE,
             mew=c.LW_AXIS, zorder=6)
    bot.plot([c.SWARM_N], [c.SWARM_N * m_lo], linestyle="none", marker="o",
             ms=tk.LINE_WIDTHS_PT["dot"] * 1.6, mfc=c.INK, mec=c.INK, mew=0, clip_on=False,
             zorder=6)
    _xlabel(bot, BB_BOX, r"live agents $N$ (count)")
    bot.set_ylabel("working set (GiB)")
    for ax in (top, bot):
        ax.yaxis.set_label_coords(-0.22, 0.5)
    c.rich_text(cv, _x_in(BB_BOX, (10, 1000), 11.5), 1.645,
                [("t", "measured ", c.FS_NOTE), ("i", "m", c.FS_LABEL), ("sub_i", "R")],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK, box=bot.patch)
    c.txt(bot, 11.5, 0.5 * 10 ** ((1.485 - BB_BOX[1]) / (BB_BOX[3] / np.log10(400))),
          "61.1" + c.EN + "130.6 MiB", box=bot.patch)
    # Direct annotation pointing to the P5 measured square (replaces standalone legend mark).
    bot.annotate(
        c.sub("P", 1) + c.EN + c.sub("P", 5) + " measured",
        xy=(101.0, 5.15), xytext=(220.0, 1.05), ha="left", va="center",
        fontsize=c.FS_NOTE, color=c.INK,
        arrowprops=dict(arrowstyle="-", color=c.SLATEDEEP, lw=c.LW_LEADER, shrinkA=2, shrinkB=2),
    )
    fig.canvas.draw()
    return top, bot


def _y_in(box, ylim, v):
    d = np.log10(ylim[1] / ylim[0])
    return box[1] + np.log10(v / ylim[0]) / d * box[3]


def _x_in(box, xlim, v):
    d = np.log10(xlim[1] / xlim[0])
    return box[0] + np.log10(v / xlim[0]) / d * box[2]


def _margin_notes(fig, cv, bot):
    lo, hi = c.POOL
    xr = BT_BOX[0] + BT_BOX[2]
    y10 = _y_in(BT_BOX, (0.07, 60), c.SWARM_N / hi)
    y13 = _y_in(BT_BOX, (0.07, 60), c.SWARM_N / lo)
    tx = xr + 0.06
    yc = 0.5 * (y10 + y13) - 0.02
    c.txt(cv, tx, yc + 0.28, "600 s cycle (100 RPM)")
    c.rich_text(cv, tx, yc + 0.14,
                [("bar_i", "W", c.FS_LABEL), ("sub", "wait"), ("t", " = 540" + c.EN + "555 s", c.FS_NOTE)],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK)
    c.txt(cv, tx, yc - 0.01, "10.0" + c.TIMES + c.EN + "13.3" + c.TIMES + " convoy")
    c.txt(cv, tx, yc - 0.165, "TTL eviction if", color=c.SLATEDEEP)
    c.rich_text(cv, tx, yc - 0.315,
                [("bar_i", "W", c.FS_LABEL), ("sub", "wait"), ("t", " > ", c.FS_NOTE),
                 ("i", "\u03c4", c.FS_LABEL), ("sub", "TTL")],
                base_size=c.FS_LABEL, sub_size=c.FS_TICK, color=c.SLATEDEEP)
    for v, s in ((c.SWARM_N * c.LR_MIB[0] / 1024.0, "\u224860 GiB"),
                 (c.HOST_GIB, "host 24.0 GiB"),
                 (c.LR_GIB, "Reasoning 9.60 GiB")):
        c.txt(cv, xr + 0.06, _y_in(BB_BOX, (0.5, 200), v), s, va="center_baseline")
    xm = _x_in(BT_BOX, (10, 1000), np.sqrt(c.ENVELOPE[0] * c.ENVELOPE[1]))
    c.txt(cv, xm, BT_BOX[1] + BT_BOX[3] + 0.055, "envelope 55" + c.EN + "75", ha="center",
          color=c.SLATEDEEP)


def build():
    fig = c.new_figure(SIZE[1])
    cv = c.canvas(fig)
    _panel_a(fig, cv)
    top, bot = _panel_b(fig, cv)
    _margin_notes(fig, cv, bot)
    c.txt(cv, 0.06, LETTER_Y, "a", size=c.FS_LABEL, weight="bold")
    c.txt(cv, 3.50, LETTER_Y, "b", size=c.FS_LABEL, weight="bold")
    c.txt(cv, 3.50, BB_BOX[1] + BB_BOX[3] + 0.04, "c", size=c.FS_LABEL, weight="bold")
    return fig
