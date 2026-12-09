"""Fig. servo-bus power budget, worn versus execution (analysis only).

Data: sections/09_appendices.tex, Table tab:appendix_power_budget, its
figure caption, and sections/03_system_overview.tex (13 x (155 + 17) mA,
13 x (318 + 17) mA; radial chain of 7 servos, ulnar chain of 6). The script
recomputes every current from the per-servo draw and asserts that the
printed two-decimal strings match. The G13 voltage ranges are the paper's
stated analysis results (equal 180 mm hops, 26-28 AWG, JST EH contacts at
10 mOhm new or 20 mOhm aged); no harness has been built or measured.
"""

import matplotlib.transforms as mt

import _p12_common as c

STEM = "fig_servo_bus_power_budget_worn_vs_execution"

STANDBY_MA = 17
N_RADIAL, N_ULNAR = 7, 6
FUSE_A = 3.0
V_MIN = 3.7

# mode -> (per-servo active mA, printed radial, printed ulnar, printed total)
MODES = [
    ("worn", 155, "1.20 A", "1.03 A", "2.24 A"),
    ("execution", 318, "2.35 A", "2.01 A", "4.36 A"),
]


def _amps(s):
    return float(s.split()[0])


for _name, _ma, _r, _u, _t in MODES:
    _per = (_ma + STANDBY_MA) / 1000.0
    assert abs(N_RADIAL * _per - _amps(_r)) <= 0.0051, (_name, N_RADIAL * _per)
    assert abs(N_ULNAR * _per - _amps(_u)) <= 0.0051, (_name, N_ULNAR * _per)
    assert abs((N_RADIAL + N_ULNAR) * _per - _amps(_t)) <= 0.0051, (_name, 13 * _per)
assert round(100 * 13 * (155 + 17) / 1000.0 / FUSE_A) == 75
assert 13 * (318 + 17) / 1000.0 > FUSE_A and 7 * (318 + 17) / 1000.0 <= FUSE_A

# G13 terminal voltage ranges (V): low end 28 AWG, high end 26 AWG.
# (row label, low, high, printed range, aged contacts, label side)
VOLTS = [
    ("worn, new (10 m\u03a9)", 4.2, 4.4, "4.2\u20134.4 V", False, "right"),
    ("worn, aged (20 m\u03a9)", 4.0, 4.2, "4.0\u20134.2 V", True, "right"),
    ("execution, new (10 m\u03a9)", 3.5, 3.7, "3.5\u20133.7 V", False, "left"),
    ("execution, aged (20 m\u03a9)", 3.1, 3.4, "3.1\u20133.4 V", True, "left"),
]
V_AGED_28AWG = 4.02

W, H = c.TEXT, 2.28
AX_X = 1.64          # left edge of axes (in)
AX_W = 2.68


def head(cv, y, letter, s):
    c.text(cv, 0.10, y, letter, size=c.FS, weight="bold", ha="left", va="baseline")
    c.text(cv, 0.26, y, s, size=c.FS_SMALL, color=c.SLATEDEEP, ha="left", va="baseline")


def ref_line(fig, cv, ax, x, label, y_label):
    """Vertical reference line, extended above the frame to its label."""
    ax.axvline(x, color=c.VERMILION, lw=0.9, ls=(0, (4.0, 2.0)), zorder=1.5)
    fx = (ax.transData + fig.dpi_scale_trans.inverted()).transform((x, 0))[0]
    top = ax.get_position().y1 * fig.get_size_inches()[1]
    cv.plot([fx, fx], [top, y_label - 0.035], color=c.VERMILION, lw=0.9,
            ls=(0, (4.0, 2.0)), zorder=1.5)
    c.text(cv, fx, y_label, label, size=c.FS_SMALL, ha="center", va="bottom")


def current_panel(fig, cv, top):
    h = 0.90
    ax = c.axes_in(fig, AX_X, top - h, AX_W, h)
    ax.set_xlim(0, 5.0)
    ax.set_ylim(1.58, -0.58)
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_yticks([])
    ax.set_xticks([0, 1, 2, 3, 4, 5])
    ax.set_xlabel("bus current (A)", fontsize=c.FS, labelpad=2)
    bar_h = 0.66
    for i, (name, ma, r_s, u_s, t_s) in enumerate(MODES):
        per = (ma + STANDBY_MA) / 1000.0
        rad, uln = N_RADIAL * per, N_ULNAR * per
        ax.barh(i, rad, left=0, height=bar_h, color=c.FILL_SUBJECT, edgecolor=c.COBALT,
                linewidth=c.LW_AXIS, zorder=3)
        ax.barh(i, uln, left=rad, height=bar_h, color="#E3E5EB", edgecolor=c.SLATEDEEP,
                linewidth=c.LW_AXIS, zorder=3)
        for x0, wdt, l1, l2 in ((0, rad, "radial \u00d7 7", r_s), (rad, uln, "ulnar \u00d7 6", u_s)):
            t = ax.text(x0 + wdt / 2, i - 0.15, l1, fontsize=c.FS_SMALL, color=c.INK,
                        ha="center", va="center", zorder=5)
            t._qa_line_ok = True   # the 3 A line runs behind the opaque bar here
            ax.text(x0 + wdt / 2, i + 0.16, l2, fontsize=c.FS_SMALL, color=c.INK,
                    ha="center", va="center", zorder=5)
    tr = mt.blended_transform_factory(fig.dpi_scale_trans, ax.transData)
    for i, mode in enumerate(MODES):
        ax.text(TOTAL_X, i, mode[4], transform=tr, fontsize=c.FS, color=c.INK,
                fontweight="bold", ha="left", va="center", zorder=5)
    rows = [("worn: 13 \u00d7 (155 + 17) mA", "75% of the 3 A fuse"),
            ("execution: 13 \u00d7 (318 + 17) mA", "fuse opens within minutes")]
    for i, (l1, l2) in enumerate(rows):
        ax.text(AX_X - 0.08, i - 0.15, l1, transform=tr, fontsize=c.FS_SMALL, color=c.INK,
                ha="right", va="center")
        ax.text(AX_X - 0.08, i + 0.16, l2, transform=tr, fontsize=c.FS_SMALL,
                color=c.SLATEDEEP, ha="right", va="center")
    return ax


def voltage_panel(fig, cv, top):
    n = len(VOLTS)
    h = 1.22
    ax = c.axes_in(fig, AX_X, top - h, AX_W, h)
    ax.set_xlim(2.6, 4.8)
    ax.set_ylim(n - 0.45, -0.55)
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=4)
    ax.set_yticks(range(n))
    ax.set_yticklabels([v[0] for v in VOLTS], fontsize=c.FS_SMALL, color=c.INK)
    ticks = [2.6, 3.0, 3.4, 3.8, 4.2, 4.6]
    ax.set_xticks(ticks)
    ax.set_xticklabels(["%.1f" % t for t in ticks])
    ax.set_xlabel("terminal voltage at G13, seventh radial servo (V)", fontsize=c.FS, labelpad=2)
    bar_h = 0.40
    for i, (label, lo, hi, s, aged, side) in enumerate(VOLTS):
        if aged:
            ax.barh(i, hi - lo, left=lo, height=bar_h, color=c.PAPER, edgecolor=c.COBALT,
                    linewidth=c.LW_AXIS, hatch="//////", zorder=3)
        else:
            ax.barh(i, hi - lo, left=lo, height=bar_h, color=c.COBALT, edgecolor=c.COBALT,
                    linewidth=c.LW_AXIS, zorder=3)
        if side == "right":
            ax.text(hi + 0.04, i, s, fontsize=c.FS_SMALL, color=c.INK, ha="left",
                    va="center", zorder=6, bbox=c.KNOCKOUT)
            if aged:
                # L-shaped callout: tick through the bar at 4.02 V, leader to the label
                y_lead = i + 0.50
                ax.plot([V_AGED_28AWG] * 2, [i - bar_h / 2 - 0.08, y_lead], color=c.INK,
                        lw=0.8, ls="-", solid_capstyle="butt", zorder=4)
                ax.plot([V_AGED_28AWG, hi + 0.012], [y_lead, y_lead], color=c.SLATEDEEP,
                        lw=c.LW_LEADER, ls="-", zorder=4)
                ax.text(hi + 0.04, y_lead, "4.02 V at 28 AWG", fontsize=c.FS_SMALL,
                        color=c.SLATEDEEP, ha="left", va="center", zorder=6, bbox=c.KNOCKOUT)
        else:
            ax.text(lo - 0.04, i, s, fontsize=c.FS_SMALL, color=c.INK, ha="right",
                    va="center", zorder=6, bbox=c.KNOCKOUT)
    return ax


def build():
    fig = c.new_figure("text", H)
    cv = c.canvas(fig)
    c.text(cv, 0.10, H - 0.18, "bar = 28 AWG (low) to 26 AWG (high)",
           size=c.FS_SMALL, color=c.SLATEDEEP, ha="left", va="center")
    c.honesty_tag(cv, W - 0.08, H - 0.18, "analysis only; no harness built", ha="right")
    top_b = H - 0.62
    ax_b = voltage_panel(fig, cv, top_b)
    ref_line(fig, cv, ax_b, V_MIN, "XL330 lowest operating voltage, 3.7 V (datasheet)",
             top_b + 0.05)
    return fig


if __name__ == "__main__":
    c.render(build, STEM)
