"""Figure 7: guard acceptance and false-negative bounds against FCL.

Every count and rate is taken from sections/06_verification.tex (the audit
records are not in the repository). Wilson score intervals and the exact
one-sided zero-failure bounds are recomputed here from those counts and must
round to the printed values before anything is drawn. Suites are unpooled:
each row is one sampling distribution, and both panels share the rows.
"""

import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402

STEM = "fig07_guard_acceptance"
Z95 = 1.959963984540054

# row label, detail, accepted, clear, printed rate (%), printed Wilson interval,
# colliding n with 0 FN (None = not recorded), printed bound (%)
ROWS = [
    ("Suite A, corner-biased", "1,500 poses", None, None, 94.95, None, None, None),
    ("Suite A, uniform", "600 poses", None, None, 95.79, None, None, None),
    ("Suite B", "993 of 1,063 clear", 993, 1063, 93.41, (91.76, 94.76), 937, 0.319),
    ("Suite C, seeded", "1,565 of 1,653 clear", 1565, 1653, 94.68, (93.49, 95.66), 847, 0.353),
    ("Gesture presets", "9 of 9 clear", 9, 9, 100.0, (70.09, 100.0), None, None),
]


def wilson(k, n, z=Z95):
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z / den * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return 100.0 * (centre - half), 100.0 * min(1.0, centre + half)


def fn_bound(n):
    return 100.0 * (1.0 - 0.05 ** (1.0 / n))


def check():
    out = []
    for label, detail, k, n, rate, ci, m, bound in ROWS:
        rec = {"row": label, "detail": detail, "printed_rate_pct": rate}
        if k is not None:
            r = 100.0 * k / n
            lo, hi = wilson(k, n)
            if round(r, 2) != rate or (round(lo, 2), round(hi, 2)) != ci:
                raise SystemExit("%s: %.4f [%.4f, %.4f] differs from the paper" % (label, r, lo, hi))
            rec.update(accepted=k, clear=n, wilson95_pct=[round(lo, 4), round(hi, 4)])
        if m is not None:
            if round(fn_bound(m), 3) != bound:
                raise SystemExit("%s: bound %.5f differs from the paper" % (label, fn_bound(m)))
            rec.update(colliding=m, false_negatives=0, fn_bound95_pct=round(fn_bound(m), 5))
        out.append(rec)
    return out


def main():
    tk = C.setup_style()
    recs = check()
    pal = tk.TK_PALETTE
    blue = pal["cobalt"]
    W, H = tk.TEXT_WIDTH_IN, 2.80
    B, T = 0.92, 0.24
    AH = H - B - T
    fig = C.manual_figure(W, H)
    axl = fig.add_axes([1.20 / W, B / H, 1.36 / W, AH / H])
    axr = fig.add_axes([3.14 / W, B / H, 1.00 / W, AH / H])
    n = len(ROWS)
    ys = np.arange(n)[::-1].astype(float)
    for ax in (axl, axr):
        ax.set_ylim(-0.6, n - 0.4)
        ax.grid(False)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", left=False, labelleft=False)
        ax.set_yticks(ys)

    # Two-line row texts as separate baselines: the name sits 1.3 pt above the
    # row centre, the detail 6.4 pt below, so each pair is centred on its
    # marker and the gap inside a pair is far smaller than between rows.
    UP, DOWN, MID = 1.3, -6.4, -2.55   # baseline offsets (pt); MID centres cap height

    def row_text(ax, x, y, s, dy, xcoords="data", dx=0.0, ha="left", color=tk.INK):
        return ax.annotate(s, xy=(x, y), xycoords=(xcoords, "data"), xytext=(dx, dy),
                           textcoords="offset points", ha=ha, va="baseline", fontsize=7,
                           color=color, annotation_clip=False)

    for y, r in zip(ys, ROWS):
        row_text(axl, 0.0, y, r[0], UP, xcoords="axes fraction", dx=-5.0, ha="right")
        row_text(axl, 0.0, y, r[1], DOWN, xcoords="axes fraction", dx=-5.0, ha="right",
                 color=tk.SLATEDEEP)

    # Left: acceptance with Wilson intervals; hollow = no clear count, no interval.
    axl.set_xlim(68.0, 100.5)
    axl.set_xticks([70, 75, 80, 85, 90, 95, 100])
    axl.set_xlabel("clear-pose acceptance (%)")
    axl.axvline(90.0, color=tk.INK, lw=0.7, linestyle=(0, (4.0, 2.0)), zorder=1)
    axl.axvline(92.0, color=tk.INK, lw=0.8, linestyle=(0, (1.0, 1.6)), zorder=1)
    top = n - 0.4
    axl.annotate("90\u2009% test floor", xy=(90.0, top), xytext=(-2.0, 2.0), textcoords="offset points",
                 ha="right", va="bottom", fontsize=7, color=tk.INK, annotation_clip=False)
    axl.annotate("92\u2009% spec", xy=(92.0, top), xytext=(2.0, 2.0), textcoords="offset points",
                 ha="left", va="bottom", fontsize=7, color=tk.INK, annotation_clip=False)
    cap = 0.13
    for y, (label, detail, k, nn, rate, ci, m, bound) in zip(ys, ROWS):
        if ci is not None:
            axl.plot(ci, [y, y], color=blue, lw=1.2, linestyle="-", solid_capstyle="butt", zorder=3)
            for xc in ci:
                axl.plot([xc, xc], [y - cap, y + cap], color=blue, lw=0.8, linestyle="-", zorder=3,
                         clip_on=False)
            axl.plot([rate], [y], marker="o", ms=4.2, color=blue, mec="white", mew=0.6,
                     linestyle="none", zorder=4, clip_on=False)
        else:
            axl.plot([rate], [y], marker="o", ms=4.2, mfc="white", mec=blue, mew=1.0,
                     linestyle="none", zorder=4)
        txt = ("%.0f\u2009%%" if rate == 100.0 else "%.2f\u2009%%") % rate
        row_text(axl, 1.0, y, txt, MID, xcoords="axes fraction", dx=5.0)

    # Right: exact one-sided 95% bound with 0 observed FN, drawn as the
    # interval [0, bound] on a linear axis that starts at 0.
    lo_x = 0.0
    axr.set_xlim(lo_x, 0.6)
    axr.set_xticks([0.0, 0.2, 0.4, 0.6])
    axr.set_xticklabels(["0", "0.2", "0.4", "0.6"])
    axr.minorticks_off()
    axr.set_xlabel("FN upper bound, 0 observed (%)")
    for y, (label, detail, k, nn, rate, ci, m, bound) in zip(ys, ROWS):
        if m is None:
            continue
        b = fn_bound(m)
        axr.plot([lo_x, b], [y, y], color=blue, lw=1.2, linestyle="-", solid_capstyle="butt",
                 zorder=3, clip_on=False)
        axr.plot([b, b], [y - cap, y + cap], color=blue, lw=0.8, linestyle="-", zorder=3)
        row_text(axr, b, y, "%.3f\u2009%%" % bound, UP, dx=5.0)
        row_text(axr, b, y, "%d colliding" % m, DOWN, dx=5.0, color=tk.SLATEDEEP)
    y_a = (ys[0] + ys[1]) / 2.0
    row_text(axr, lo_x, y_a, "0 FN in all of Suite A;", UP, dx=3.0, color=tk.SLATEDEEP)
    row_text(axr, lo_x, y_a, "colliding count not recorded", DOWN, dx=3.0, color=tk.SLATEDEEP)
    row_text(axr, lo_x, ys[4], "clear poses only", MID, dx=3.0, color=tk.SLATEDEEP)

    note = ("Hollow markers: no clear-pose count was recorded, so no interval is drawn.\n"
            "Suite C's 1,119 adversarial boundary poses also gave 0 false negatives;\n"
            "their colliding count was not recorded, so no bound is drawn.")
    fig.text(0.04 / W, 0.05 / H, note, ha="left", va="bottom", fontsize=7, color=tk.SLATEDEEP,
             linespacing=1.15)
    C.assert_text_inside(fig)
    paths = C.save(fig, STEM)

    prov = {
        "figure_type": "data (counts printed in the paper; intervals recomputed)",
        "sources": [C.paper_source("sections/06_verification.tex",
                                   "Suite A/B/C list and fig07 caption; every count and rate copied from here")],
        "method": ("Wilson score interval, z = 1.959964, from accepted/clear counts; exact one-sided 95% "
                   "zero-failure bound 1 - 0.05^(1/n). Both recomputed and checked to round to the printed "
                   "values. Suite A rates have no recorded clear-pose count, so no interval is drawn; Suite A "
                   "and the 1,119 adversarial poses have no recorded colliding count, so no bound is drawn."),
        "rows": recs,
        "numbers": [{"printed": "%s %s" % (r[0], ("%.2f%%" % r[4])), "class": "copied from tex",
                     "anchor": "sections/06_verification.tex (Suite list)"} for r in ROWS] + [
            {"printed": "%s n = %d: %.3f%%" % (r[0], r[6], r[7]), "class": "recomputed; matches tex",
             "anchor": "sections/06_verification.tex"} for r in ROWS if r[6] is not None],
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(p, C.PAPER_DIR) for p in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)
    print("ok", paths)


if __name__ == "__main__":
    main()
