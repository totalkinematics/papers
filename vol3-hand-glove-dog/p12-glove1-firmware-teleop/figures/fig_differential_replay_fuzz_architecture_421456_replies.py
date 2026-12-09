"""Verified reply counts across the four vendored differential replay campaigns
at glove1@be72db4 (panel b of Figure 5; panel a is drawn in inline TikZ).

Data are loaded directly from figures/data/verification_results.json,
reproduced from glove1@be72db4 by scripts/run_p12_verification.py. No hardware
participates: the host-compiled C++17 firmware core (ASan + UBSan) runs against
a register-level fake bus and is compared byte for byte with Python
SimController.
"""

import json
import os

from matplotlib.patches import Rectangle

import _p12_common as c

STEM = "fig_differential_replay_fuzz_architecture_421456_replies"

DATA_PATH = os.path.join(c.HERE, "data", "verification_results.json")
with open(DATA_PATH, "r", encoding="utf-8") as _f:
    DATA = json.load(_f)

G = DATA["grammar_five_tier"]
F = DATA["fault_injection"]
WR = DATA["wraparound_boundary"]
S7 = DATA["vendored_seven_seeds"]
OR = DATA["oracle_sensitivity"]
assert G["divergences"] == 0 and F["divergences"] == 0
assert WR["divergences"] == 0 and S7["divergences"] == 0
assert G["bus_refusals"] == 0 and F["bus_refusals"] == 0
assert G["replies"] * len(G["opt_tiers"]) == G["total_build_replies"]

CAMPAIGNS = [
    ("5-tier fuzz", [G["replies"]] * len(G["opt_tiers"]),
     "%s \u00d7 5" % c.fmt_int(G["replies"]),
     "577,655 build-replies (-O0 to -Os)"),
    ("fault inject", [F["replies"]],
     c.fmt_int(F["replies"]),
     "600 scripts, 8,432 fault directives"),
    ("wrap / edge", [WR["replies"]],
     c.fmt_int(WR["replies"]),
     "120 scripts; uint32 wraps, NUL"),
    ("7-seed repo", [S7["replies"]],
     c.fmt_int(S7["replies"]),
     "7 vendored pytest seeds"),
]

W = c.TEXT          # 4.6 in (text-tier width, rubric L182)
H = 1.98
AX_X = 0.86
AX_W = 3.56
AX_Y = 0.42
AX_H = 1.32
XMAX = 185_000.0


def build():
    fig = c.new_figure("text", H)
    cv = c.canvas(fig)
    cv.set_zorder(5)

    c.text(cv, 0.04, H - 0.12, "b", size=c.FS, weight="bold", ha="left", va="baseline")
    c.text(cv, W - 0.04, H - 0.12,
           "0 divergences (4 campaigns); %d/%d oracle faults caught" % (OR["caught"], OR["seeded"]),
           size=c.FS_SMALL, color=c.SLATEDEEP, ha="right", va="baseline")

    ax = c.axes_in(fig, AX_X, AX_Y, AX_W, AX_H)
    n = len(CAMPAIGNS)
    ax.set_xlim(0.0, XMAX)
    ax.set_ylim(n - 0.45, -0.55)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=4)
    ax.set_yticks(range(n))
    ax.set_yticklabels([r[0] for r in CAMPAIGNS], fontsize=c.FS_SMALL, color=c.INK,
                       fontweight="bold")
    ticks = [0, 40_000, 80_000, 120_000, 160_000]
    ax.set_xticks(ticks)
    ax.set_xticklabels([c.fmt_int(t) for t in ticks])
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")
    ax.set_xlabel("verified replies per build tier (count)", fontsize=c.FS, labelpad=2)

    sx = AX_W / XMAX
    for i, (_, bars, val_txt, sub_txt) in enumerate(CAMPAIGNS):
        nb = len(bars)
        if nb > 1:
            bh = 0.115
            gap = 0.035
            tot = nb * bh + (nb - 1) * gap
            y0 = i - tot / 2.0
            for k, v in enumerate(bars):
                w_bar = max(v, 2200.0)
                ax.add_patch(Rectangle((0.0, y0 + k * (bh + gap)), w_bar, bh,
                                       fc=c.FILL_COBALT, ec=c.COBALT, lw=0.5, zorder=3))
        else:
            bh = 0.44
            w_bar = max(bars[0], 2200.0)
            ax.add_patch(Rectangle((0.0, i - bh / 2.0), w_bar, bh,
                                   fc=c.FILL_COBALT, ec=c.COBALT, lw=0.6, zorder=3))
        x_end = max(max(bars), 2200.0)
        x_lab = x_end + 3500.0
        if i == 0:
            # 5-tier bar reaches 115,531; put count and tier note stacked cleanly
            ax.text(x_lab, i - 0.20, val_txt, fontsize=c.FS_SMALL, fontweight="bold",
                    color=c.INK, ha="left", va="center", zorder=6, bbox=c.KNOCKOUT)
            ax.text(x_lab, i + 0.22, "5 tiers (-O0 to -Os)", fontsize=c.FS_SMALL,
                    color=c.SLATEDEEP, ha="left", va="center", zorder=6, bbox=c.KNOCKOUT)
            assert x_lab + c.text_width_in("5 tiers (-O0 to -Os)") / sx < XMAX
        else:
            lbl = "%s  (%s)" % (val_txt, sub_txt)
            ax.text(x_lab, i, lbl, fontsize=c.FS_SMALL, color=c.INK,
                    ha="left", va="center", zorder=6, bbox=c.KNOCKOUT)
            assert x_lab + c.text_width_in(lbl) / sx < XMAX, (lbl, x_lab)

    return fig


if __name__ == "__main__":
    c.render(build, STEM)
