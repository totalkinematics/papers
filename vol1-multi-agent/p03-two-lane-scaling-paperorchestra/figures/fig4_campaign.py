"""Figure 4: dispatch and turnaround regimes across the 31.10 h campaign.

Cited in sections/05_empirical_scaling_evaluation.tex (fig:campaign_latency_regimes).
a: hourly seat launches (bars) and per-launch-hour median / maximum turnaround,
   with the strict-blindness switch, the four phase windows and S1/S2;
b: the four MECE phases as box-and-whisker rows against the firmware and
   CAD/control slice-median ranges, with the seven >= 2 h tails by seat;
c: per-seat turnaround quantile CDFs and the intra-round barrier spread.
"""
from __future__ import annotations

import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator

import p03_common as c

tk = c.tk

STEM = "fig_campaign_latency_regimes"
SIZE = (6.5, 5.15)
CITED_IN = {"section": "sections/05_empirical_scaling_evaluation.tex",
            "label": "fig:campaign_latency_regimes"}
PROVENANCE = [
    "Panel a: seats launched and per-launch-hour median / maximum turnaround for the 32 "
    "hourly rows 12-07 11:00 to 12-08 18:00 (08 tab:32h_timeline; sums 625 seats and 584 "
    "reports); strict-blindness switch 15:37:13 EST (Fig. 4 caption; tab:32h_timeline note); "
    "phase windows 11:36 / 01:00 / 04:00 / 11:00 / 18:42 (tab:four_phase_natural_experiment); "
    "S1 11:50:59 and S2 18:44:10 EST (tab:host_snapshots).",
    "Panel b: n 256 / 47 / 150 / 131, median 29.57 / 26.66 / 28.40 / 35.51, p90 51.75 / "
    "40.29 / 48.23 / 70.23 and tails 1 / 0 / 0 / 6 (tab:four_phase_natural_experiment); "
    "p10, p25 and p75 from the dossier duration_distributions.by_campaign_load_regime_mece; "
    "the seven >= 2 h tails by seat and phase (08 tab:tail_outliers); firmware 24.93-25.55 "
    "and CAD/control 34.65-43.15 min slice-median ranges (tab:slice_latency_profile).",
    "Panel c: p25, median, p90 and max per seat (n 196 / 194 / 194) and for the intra-round "
    "spread of N = 188 complete triplets (tab:seat_straggler_barrier); min, p10 and p75 from "
    "the dossier duration_distributions.by_seat_uncensored and "
    "straggler_analysis_complete_3seat_single_attempt_rounds.",
]
CAVEATS = [
    "Panel c draws quantile CDFs: segments (straight on the log axis) through the min, p10, "
    "p25, median, p75, p90 and max of each distribution.",
    "min, p10, p25 and p75 are dossier values the manuscript does not print; the printed "
    "medians, p90 and maxima agree with the dossier within 0.006 min.",
    "Panel a groups reports by launch hour, so a long run counts in the hour it was "
    "launched; the 12-08 18:00 hour has only 5 completed reports.",
    "S2 (18:44:10) falls 2 min after the Phase 4 window closes (18:42).",
]

# Panel a: turnaround over launches, sharing hours after 12-07 11:00 EST.
A_X0, A_W = 0.62, 5.76
A_LAT = (A_X0, 3.60, A_W, 1.06)
A_BAR = (A_X0, 2.78, A_W, 0.56)
A_XLIM, LAT_YLIM, BAR_YLIM = (0.0, 32.0), (0.0, 160.0), (0.0, 36.0)
YLABEL_DX = -0.27          # y-label right side, inches left of the axes
XA_LABEL_TOP = 2.47
BRACKET_Y = 4.695
PHASE_Y, DESC_Y = 4.87, 4.755
EVENT_LABEL_MIN = 141.0
GUIDE_MIN = 120.0
# Panels b and c.
B_BOX = (0.55, 0.62, 1.90, 1.18)
C_BOX = (4.05, 0.62, 2.33, 1.18)
B_XLIM = (0.0, 160.0)
C_XLIM, C_YLIM = (1.0, 200.0), (-4.0, 104.0)
XLABEL_TOP = 0.40
NOTE_Y = 0.15
HEAD1_Y, HEAD2_Y = 1.98, 1.86
LETTER_TOP, LETTER_LOW = 5.00, 2.16
ROWS = {"Phase 1": 3.5, "Phase 2": 2.5, "Phase 3": 1.5, "Phase 4": 0.5}
EMPH = ("Phase 2", "Phase 4")
COL_MED, COL_P90, COL_TAILS = 2.88, 3.20, 3.42
TAIL_HEAD_X = 2.08          # centre of the tail key and its title (over the 120-150 min tails)
CURVES = {  # colour, marker, marker size, dashes (None = solid)
    "Neon": (c.COBALT, "o", 3.0, None),
    "Carbon": (c.GREEN, "s", 2.7, c.DASH["green"]),
    "Opus": (c.VERMILION, "^", 3.4, c.DASH["vermilion"]),
    "spread": (c.P["mauve"], "D", 2.7, c.DASH["mauve"]),
}
Q_IDX = (0, 1, 2, 3, 5, 6, 7)      # min, p10, p25, median, p75, p90, max
Q_PCT = (0.0, 10.0, 25.0, 50.0, 75.0, 90.0, 100.0)


def _xa(h):
    return A_X0 + (h - A_XLIM[0]) / (A_XLIM[1] - A_XLIM[0]) * A_W


def _ylat(m):
    return A_LAT[1] + (m - LAT_YLIM[0]) / (LAT_YLIM[1] - LAT_YLIM[0]) * A_LAT[3]


def _xb(m):
    return B_BOX[0] + (m - B_XLIM[0]) / (B_XLIM[1] - B_XLIM[0]) * B_BOX[2]


def _yb(row):
    return B_BOX[1] + row / 4.0 * B_BOX[3]


def _xc(m):
    return C_BOX[0] + np.log10(m / C_XLIM[0]) / np.log10(C_XLIM[1] / C_XLIM[0]) * C_BOX[2]


def _yc(p):
    return C_BOX[1] + (p - C_YLIM[0]) / (C_YLIM[1] - C_YLIM[0]) * C_BOX[3]


def _pct_per_in():
    return (C_YLIM[1] - C_YLIM[0]) / C_BOX[3]


def _xlabel(ax, box, text, top=XLABEL_TOP):
    ax.set_xlabel(text)
    ax.xaxis.set_label_coords(0.5, (top - box[1]) / box[3])
    ax.xaxis.label.set_va("top")


def _bar_fill():
    """Lightest slate tint with >= 3:1 graphic contrast on white and both lane tints."""
    for k in range(30, 101):
        col = c.mix(c.SLATE, k / 100.0)
        if min(tk.wcag_contrast(col, bg) for bg in (c.WHITE, c.LV_TINT, c.LR_TINT)) >= 3.0:
            return col
    return c.SLATE


def _phase_tint(name):
    return {"Phase 2": c.LR_TINT, "Phase 4": c.LV_TINT}.get(name)


# ---------------------------------------------------------------------------
# Panel a
# ---------------------------------------------------------------------------
def _panel_a(fig, cv):
    lat = c.axes_in(fig, *A_LAT)
    bar = c.axes_in(fig, *A_BAR)
    for ax in (lat, bar):
        ax.set_xlim(*A_XLIM)
        for name, _d, h0, h1, *_r in c.PHASES:
            tint = _phase_tint(name)
            if tint:
                ax.axvspan(h0, h1, fc=tint, ec="none", lw=0, zorder=0)
    hrs = np.arange(len(c.HOURLY)) + 0.5
    # Turnaround (top).
    lat.set_ylim(*LAT_YLIM)
    lat.yaxis.set_major_locator(FixedLocator([0, 30, 60, 90, 120, 150]))
    lat.xaxis.set_major_locator(NullLocator())
    lat.tick_params(axis="x", length=0, labelbottom=False)
    lat.set_ylabel("turnaround (min)")
    lat.yaxis.set_label_coords(YLABEL_DX / A_W, 0.5)
    lat.plot(A_XLIM, [GUIDE_MIN] * 2, color=c.INK, lw=c.LW_AXIS, dashes=c.DASH["ink"],
             zorder=2, gid="2 h guide")
    lat.plot(hrs, [h[5] for h in c.HOURLY], color=c.SLATEDEEP, lw=c.LW_DATA,
             dashes=c.DASH["vermilion"], solid_joinstyle="round", zorder=3, gid="maximum")
    lat.plot(hrs, [h[4] for h in c.HOURLY], color=c.INK, lw=c.LW_DATA, linestyle="-",
             marker="o", ms=2.6, mfc=c.INK, mec=c.WHITE, mew=0.5, solid_joinstyle="round",
             zorder=4, gid="median")
    # Launches (bottom).
    bar.set_ylim(*BAR_YLIM)
    bar.yaxis.set_major_locator(FixedLocator([0, 10, 20, 30]))
    bar.set_ylabel("launches (count)")
    bar.yaxis.set_label_coords(YLABEL_DX / A_W, 0.5)
    bar.bar(hrs, [h[1] for h in c.HOURLY], width=0.72, color=_bar_fill(), ec="none", lw=0,
            zorder=2)
    clock = ("12:00", "15:00", "18:00", "21:00", "00:00", "03:00", "06:00", "09:00", "12:00",
             "15:00", "18:00")
    labels = list(clock)
    labels[0] += "\nDec 7"
    labels[4] += "\nDec 8"
    bar.xaxis.set_major_locator(FixedLocator(list(range(1, 32, 3))))
    bar.xaxis.set_major_formatter(FixedFormatter(labels))
    bar.xaxis.set_minor_locator(FixedLocator(list(range(0, 33))))
    bar.tick_params(axis="x", which="minor", length=1.8, width=0.5)
    _xlabel(bar, A_BAR, "launch hour (EST)", top=XA_LABEL_TOP)
    # Events through both axes.
    y0, y1 = A_BAR[1], A_LAT[1] + A_LAT[3]
    for h in (c.BLIND_SWITCH_H, c.S_HOURS["S1"], c.S_HOURS["S2"]):
        cv.plot([_xa(h)] * 2, [y0, y1], color=c.INK, lw=c.LW_AXIS, solid_capstyle="butt",
                zorder=5)
    ye = _ylat(EVENT_LABEL_MIN)
    c.txt(cv, _xa(c.BLIND_SWITCH_H) + 0.035, ye, "strict-blindness switch 15:37:13",
          box=lat.patch)
    c.txt(cv, _xa(c.S_HOURS["S1"]) + 0.035, ye, c.sub("S", 1), box=lat.patch,
          on=c.LV_TINT)
    c.txt(cv, _xa(c.S_HOURS["S2"]) - 0.035, ye, c.sub("S", 2), ha="right", box=lat.patch,
          on=c.LV_TINT)
    # Direct series labels.
    c.txt(cv, _xa(15.5), _ylat(59.0), "maximum", ha="center", box=lat.patch, on=c.LR_TINT)
    c.txt(cv, _xa(28.5), _ylat(68.0), "median", ha="center", box=lat.patch, on=c.LV_TINT)
    c.txt(cv, A_X0 + 0.04, _ylat(GUIDE_MIN) + 0.03, "2.0 h", box=lat.patch)
    # Phase brackets above the axes.
    last = len(c.PHASES) - 1
    for i, (name, desc, h0, h1, *_r) in enumerate(c.PHASES):
        xl = _xa(h0) + (0.006 if i else 0.0)
        xr = _xa(h1) - (0.006 if i < last else 0.0)
        cv.plot([xl, xl, xr, xr], [BRACKET_Y - 0.03, BRACKET_Y, BRACKET_Y, BRACKET_Y - 0.03],
                color=c.SLATEDEEP, lw=c.LW_AXIS, solid_joinstyle="miter",
                solid_capstyle="butt", zorder=5)
        xm = 0.5 * (xl + xr)
        c.txt(cv, xm, PHASE_Y, name, ha="center")
        c.txt(cv, xm, DESC_Y, desc, ha="center", color=c.SLATEDEEP)
    fig.align_ylabels([lat, bar])
    return lat, bar


# ---------------------------------------------------------------------------
# Panel b
# ---------------------------------------------------------------------------
def _panel_b(fig, cv):
    ax = c.axes_in(fig, *B_BOX)
    ax.set_xlim(*B_XLIM)
    ax.set_ylim(0.0, 4.0)
    ax.xaxis.set_major_locator(FixedLocator([0, 30, 60, 90, 120, 150]))
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")
    ax.yaxis.set_major_locator(FixedLocator([ROWS[p[0]] for p in c.PHASES]))
    ax.yaxis.set_major_formatter(FixedFormatter(
        ["%s\n$n$ = %d" % (p[0], p[4]) for p in c.PHASES]))
    ax.tick_params(axis="y", length=0)
    _xlabel(ax, B_BOX, "turnaround (min)")
    flo, fhi = min(c.FIRMWARE_MED.values()), max(c.FIRMWARE_MED.values())
    clo, chi = min(c.CADCTRL_MED.values()), max(c.CADCTRL_MED.values())
    ax.axvspan(clo, chi, fc=c.LV_TINT, ec="none", lw=0, zorder=0)
    ax.axvspan(flo, fhi, fc=c.mix(c.COBALT, 0.28), ec="none", lw=0, zorder=0)
    ax.plot([GUIDE_MIN] * 2, [0.0, 4.0], color=c.INK, lw=c.LW_AXIS, dashes=c.DASH["ink"],
            zorder=1, gid="2 h guide")
    for name, _d, _h0, _h1, _n, med, _mean, p90, _mx, _tails in c.PHASES:
        y = ROWS[name]
        q = [v / 60.0 for v in c.PHASE_Q_S[name]]
        p10, p25, p75 = q[1], q[2], q[5]
        strong = name in EMPH
        for xs in ((p10, p25), (p75, p90)):
            ax.plot(xs, [y, y], color=c.SLATEDEEP, lw=c.LW_DATA, solid_capstyle="butt",
                    zorder=3)
        for xv in (p10, p90):
            ax.plot([xv, xv], [y - 0.12, y + 0.12], color=c.SLATEDEEP, lw=c.LW_DATA,
                    solid_capstyle="butt", zorder=3)
        ax.add_patch(Rectangle((p25, y - 0.2), p75 - p25, 0.4, fc="none",
                               ec=c.INK if strong else c.SLATE,
                               lw=c.LW_DATA, zorder=4))
        ax.plot([med, med], [y - 0.2, y + 0.2], color=c.INK, lw=1.6, solid_capstyle="butt",
                zorder=5)
    for _slc, _rnd, seat, phase, minutes, _launch, _sec in c.TAILS:
        y = ROWS["Phase %d" % phase] + (0.17 if seat == "Opus" else -0.17)
        c.seat_marker(ax, minutes, y, seat, size=3.6, zorder=6)
    # Header: slice classes, 2 h threshold, and summary table columns (direct labels replace legend).
    c.txt(cv, _xb(flo), HEAD1_Y, "firmware", ha="right")
    c.txt(cv, _xb(flo), HEAD2_Y, "%.2f%s%.2f" % (flo, c.EN, fhi), ha="right",
          color=c.SLATEDEEP)
    c.txt(cv, _xb(clo), HEAD1_Y, "CAD/control", ha="left")
    c.txt(cv, _xb(clo), HEAD2_Y, "%.2f%s%.2f" % (clo, c.EN, chi), ha="left",
          color=c.SLATEDEEP)
    c.txt(cv, _xb(GUIDE_MIN), HEAD2_Y, "\u2265 2.0 h", ha="center", color=c.SLATEDEEP)
    # Direct seat labels on the tail markers themselves (zero mini-legend).
    c.txt(cv, _xb(126.5), _yb(3.67), "Opus", ha="left", va="center_baseline", box=ax.patch)
    ax.annotate(
        "Carbon",
        xy=(148.20, 0.42), xytext=(144.0, 1.32), ha="center", va="bottom",
        fontsize=c.FS_NOTE, color=c.INK,
        arrowprops=dict(arrowstyle="-", color=c.SLATEDEEP, lw=c.LW_LEADER, shrinkA=1.5, shrinkB=1.5),
    )
    c.txt(cv, COL_MED, HEAD2_Y, "median", ha="right", color=c.SLATEDEEP)
    c.txt(cv, COL_P90, HEAD2_Y, "p90", ha="right", color=c.SLATEDEEP)
    c.txt(cv, COL_TAILS, HEAD2_Y, "tails", ha="center", color=c.SLATEDEEP)
    for name, _d, _h0, _h1, _n, med, _mean, p90, _mx, tails in c.PHASES:
        yy = _yb(ROWS[name])
        w = "bold" if name in EMPH else "normal"
        c.txt(cv, COL_MED, yy, "%.2f" % med, ha="right", va="center_baseline", weight=w)
        c.txt(cv, COL_P90, yy, "%.2f" % p90, ha="right", va="center_baseline", weight=w)
        c.txt(cv, COL_TAILS, yy, "%d" % tails, ha="center", va="center_baseline", weight=w)
    c.txt(cv, B_BOX[0] + 0.5 * B_BOX[2], NOTE_Y,
          "box p25%sp75 \u00b7 whiskers p10%sp90 \u00b7 bands: slice medians" % (c.EN, c.EN),
          ha="center", color=c.SLATEDEEP)
    return ax


# ---------------------------------------------------------------------------
# Panel c
# ---------------------------------------------------------------------------
def _curve(key):
    q = c.SEAT_Q_S[key]
    return [q[i] / 60.0 for i in Q_IDX], list(Q_PCT)


def _x_at(xs, ys, p):
    for i in range(len(ys) - 1):
        if ys[i] <= p <= ys[i + 1]:
            t = (p - ys[i]) / (ys[i + 1] - ys[i])
            return 10 ** (np.log10(xs[i]) + t * (np.log10(xs[i + 1]) - np.log10(xs[i])))
    return None


def _bound(p_lo, p_hi, side):
    vals = []
    for key in CURVES:
        xs, ys = _curve(key)
        for p in np.linspace(p_lo, p_hi, 61):
            v = _x_at(xs, ys, p)
            if v is not None:
                vals.append(v)
    return max(vals) if side == "right" else min(vals)


def _panel_c(fig, cv):
    ax = c.axes_in(fig, *C_BOX)
    ax.set_xscale("log")
    ax.set_xlim(*C_XLIM)
    ax.set_ylim(*C_YLIM)
    ax.xaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20, 50, 100, 200]))
    ax.xaxis.set_major_formatter(FixedFormatter(["1", "2", "5", "10", "20", "50", "100", "200"]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_locator(FixedLocator([0, 25, 50, 75, 100]))
    ax.set_ylabel("cumulative share (%)")
    _xlabel(ax, C_BOX, "turnaround or barrier spread (min)")
    for z, key in enumerate(("spread", "Opus", "Carbon", "Neon")):
        col, mk, ms, dashes = CURVES[key]
        xs, ys = _curve(key)
        style = {"linestyle": "-"} if dashes is None else {"dashes": dashes}
        ax.plot(xs, ys, color=col, lw=c.LW_DATA, marker=mk, ms=ms, mfc=col, mec=c.WHITE,
                mew=0.4, solid_joinstyle="round", clip_on=False, zorder=3 + z, gid=key,
                **style)
    meds = {k: c.SEAT_TABLE[k][2] for k in ("Neon", "Carbon", "Opus", "spread")}
    labels = (  # key, text, side, target centre (%)
        ("Neon", "Neon %.2f" % meds["Neon"], "left", 93.0),
        ("spread", "barrier spread %.2f" % meds["spread"], "left", 45.0),
        ("Opus", "Opus %.2f" % meds["Opus"], "right", 45.0),
        ("Carbon", "Carbon %.2f" % meds["Carbon"], "right", 14.0),
    )
    rend = fig.canvas.get_renderer()
    mk_w, gap_mt, gap = 0.055, 0.035, 0.05
    for key, text, side, p in labels:
        col, mk, ms, _d = CURVES[key]
        t = c.txt(cv, 0.0, _yc(p), text, va="center", box=ax.patch)
        bb = t.get_window_extent(rend)
        w_in, h_in = bb.width / fig.dpi, bb.height / fig.dpi
        half = 0.5 * h_in * _pct_per_in()
        b = _bound(p - half, p + half, side)
        if side == "right":
            x0 = _xc(b) + gap
        else:
            x0 = _xc(b) - gap - (mk_w + gap_mt + w_in)
        cv.plot([x0 + 0.5 * mk_w], [_yc(p)], linestyle="none", marker=mk, ms=ms, mfc=col,
                mec=col, mew=0.4, clip_on=False, zorder=6)
        t.set_x(x0 + mk_w + gap_mt)
    c.txt(cv, C_BOX[0] + 0.5 * C_BOX[2], NOTE_Y,
          "lines join min, p10, p25, median, p75, p90, max", ha="center", color=c.SLATEDEEP)
    return ax


def build():
    fig = c.new_figure(SIZE[1])
    cv = c.canvas(fig)
    _panel_a(fig, cv)
    _panel_b(fig, cv)
    _panel_c(fig, cv)
    for x, y, s in ((0.06, LETTER_TOP, "a"), (0.06, LETTER_LOW, "b"), (3.62, LETTER_LOW, "c")):
        c.txt(cv, x, y, s, size=c.FS_LABEL, weight="bold")
    return fig
