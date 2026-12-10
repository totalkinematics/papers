#!/usr/bin/env python3
"""Figure margin_forest: demand against capacity for five checked load paths.

One row per check on a shared logarithmic demand-to-capacity axis, sorted by
the largest ratio; the dashed line is demand = capacity. An open vermilion
circle is a demand above its capacity and a filled cobalt dot one within it; a
bar joins the two ends of a demand range. The right column gives demand vs
capacity and the status of the check. Sources, each a commit of the robot's own
repository unless a council report is named:

glove1 carriage neck: von Mises neck stress from abduction alone to all three
    servos at the worn current cap, council R11 glove1 cad-docs reports
    (line 85), the strict xfail GLOVE1-CAD-1 of
    ``tests/test_audit_20261207_cad.py`` lines 886 to 893 at glove1 3239eae
    (held for an owner decision), against the PETG yield of the fix-r6 glove1
    cad-docs report (line 19). The test itself asserts the lower ~40 MPa.
tk1 capped-adapter slip: the RS00 torque limit of ``cad/lib/build.py:182`` at
    robot 744e8cc0 against the clamp friction of the council R12 tk1 cad-spec
    reports (line 70), an R12 finding still open at that commit.
dog1 front 6801 bearing: the gait-neutral and governing full-stride loads
    asserted by ``tests/test_audit_20261207_cad.py`` lines 944 and 947 at dog1
    27fecef against the SKF 61801-2RS1 static rating C0 of ``bom/bom.csv:30``,
    where the bearing line is held with the hip blocks and carriers.
tk1 right_hip_roll: carried single-support hip-roll torque before and after
    ``_balance()`` obeys the hip-roll limit, against the cyclic limit
    (``tests/test_arm_poses.py`` lines 61 and 62 and
    ``tests/test_stale_text.py:108`` at robot 744e8cc0).
hand1 stacked washer: bearing stress of the council R13 hand1 cad-guide
    reports (line 83) against the PETG floor of ``bom/bom.csv:23`` at tkhand
    764b939.
The note gives the hand1 R14 hull containment (council R14 hand1 cad-guide
reports, lines 21 and 113), a signed distance rather than a ratio.

Every printed number comes from ``data/margin_forest.json``; each plotted ratio
is recomputed from the printed demand and capacity and checked against the
registry. Data figure, not a render: no hardware has been ordered, printed or
assembled.

Run from the paper folder:
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python3 -B figures/gen_margin_forest.py
"""
from __future__ import annotations

import math

from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from p04_common import FAMILY, P, PT, Canvas, Numbers, finish, line_box, plt, text_size_in

STEM = "margin_forest"
W = 6.5
EDGE = 0.02
F7 = 7.0
STEP = F7 * 1.25 * PT        # baseline pitch of a row's two lines
XLIM = (0.47, 12.5)          # demand / capacity
XTICKS = (0.5, 1, 2, 5, 10)
XLABEL = "demand-to-capacity ratio (×, log scale)"
GAP = 0.10                   # text columns to the axes
ROW_GAP = 0.08               # between rows
TOP_PAD, BOTTOM_PAD = 0.04, 0.05   # axes edges to the first and last row
HEAD_GAP = 0.03              # header line to the axes top
HEAD_SPLIT = 0.06            # header phrases to the demand = capacity line
NOTE_GAP = 0.05              # x label to the note
LABEL_GAP = 0.03             # marker edge to its ratio label
LINE_CLEAR = 0.06            # ratio labels to the demand = capacity line
MS, MEW = 5.0, 0.9           # marker diameter and edge (pt)
RANGE_LW = 1.2               # bar joining the ends of a demand range (pt)
REF_LW, REF_LS = 0.8, (0, (3.0, 2.0))
HEAD_TEXTS = ("← within capacity", "over capacity →")


def style_ratio_axis(ax) -> None:
    """Shared log ratio axis: tick labels and the axis label below, no y axis."""
    ax.set_xscale("log")
    ax.set_xlim(*XLIM)
    ax.xaxis.set_major_locator(FixedLocator(list(XTICKS)))
    ax.xaxis.set_minor_locator(NullLocator())
    # plain numerals: the default log formatter writes mathtext, which embeds non-Inter glyphs
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:g}"))
    ax.set_xlabel(XLABEL)
    ax.set_yticks([])
    ax.tick_params(axis="y", length=0, left=False, labelleft=False)
    for side in ("left", "top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")
    # the dashed demand = capacity line takes the place of the grid line at 1
    ax.xaxis.get_major_ticks(len(XTICKS))[XTICKS.index(1)].gridline.set_visible(False)


def xlabel_drop(mf) -> float:
    """Inches from the axes' bottom edge to the bottom of its tick labels and x label."""
    probe = mf.add_axes([0.25, 0.5, 0.5, 0.3])
    style_ratio_axis(probe)
    mf.canvas.draw()
    r = mf.canvas.get_renderer()
    inv = mf.dpi_scale_trans.inverted()
    tight = probe.get_tightbbox(r).transformed(inv)
    pos = probe.get_position().transformed(mf.transFigure).transformed(inv)
    probe.remove()
    return pos.y0 - tight.y0 + 0.01


def main() -> None:
    N = Numbers(STEM)
    ink, sd, amber_text = P["ink"], P["slatedeep"], P["amberdeep"]
    cobalt, verm, paper = P["cobalt"], P["vermilion"], P["paper"]

    # ---- content, largest ratio first -----------------------------------
    # demand and cap are registry ids; split puts the second demand on the row's second line
    rows = [
        dict(repo="glove1", part="carriage neck", what="stress vs PETG yield",
             demand="glove1_neck_range", cap="glove1_petg_cap", ratio="glove1_neck_ratio",
             status=("held", amber_text), detail="owner decision, strict xfail", side="left"),
        dict(repo="tk1", part="capped-adapter slip", what="torque limit vs clamp friction",
             demand="tk1_slip_limit", cap="tk1_slip_friction", ratio="tk1_slip_ratio",
             status=("open", amber_text), detail="R12 major finding", side="right"),
        dict(repo="dog1", part="front 6801 bearing", what="load vs SKF static rating",
             demand="dog1_bearing_range", cap="dog1_bearing_cap", ratio="dog1_bearing_ratio",
             status=("held", amber_text), detail="BOM, with the hip carriers", side="right"),
        dict(repo="tk1", part="right_hip_roll", what="stance torque vs cyclic limit",
             demand="tk1_hip", cap="tk1_hip_cap", ratio="tk1_hip_ratio",
             status=("fixed", cobalt), detail="roll clamp, passes", side="right", split=True),
        dict(repo="hand1", part="stacked washer", what="bearing stress vs PETG floor",
             demand="hand1_washer_stress_mpa", cap="hand1_washer_cap", ratio="hand1_washer_ratio",
             status=("passes", cobalt), detail=None, side="right"),
    ]
    for row in rows:
        cap = N.value(row["cap"])
        row["ratios"] = [float(v) / cap for v in N.entries[row["demand"]]["values"]]
        want = N.entries[row["ratio"]]["source"]["exact"]
        if len(want) != len(row["ratios"]) or any(abs(a - b) > 1e-6
                                                  for a, b in zip(row["ratios"], want)):
            raise AssertionError(f"{row['ratio']}: {row['ratios']} != registry {want}")
        row["values"] = f"{N(row['demand'])} vs {N(row['cap'])}"
    peaks = [max(row["ratios"]) for row in rows]
    if peaks != sorted(peaks, reverse=True):
        raise AssertionError(f"rows are not sorted by their largest ratio: {peaks}")

    # ---- measure --------------------------------------------------------
    scratch = Canvas(W, 2.0)
    mf = scratch.fig
    lh7, ld7 = line_box(mf, F7)
    # a bold word and the regular text after it are two artists: a word space, widened a
    # little so pixel snapping in the PNG never closes it up
    space = 1.3 * (text_size_in(mf, "a a", F7)[0] - text_size_in(mf, "aa", F7)[0])
    for row in rows:
        row["repo_w"] = text_size_in(mf, row["repo"], F7, "bold")[0]
        row["word_w"] = text_size_in(mf, row["status"][0], F7, "bold")[0]
        row["label_w"] = text_size_in(mf, N(row["ratio"]), F7, "bold")[0]
        left = max(row["repo_w"] + space + text_size_in(mf, row["part"], F7)[0],
                   text_size_in(mf, row["what"], F7)[0])
        right_l2 = row["word_w"] + (space + text_size_in(mf, f"· {row['detail']}", F7)[0]
                                    if row["detail"] else 0.0)
        row["widths"] = (left, max(text_size_in(mf, row["values"], F7)[0], right_l2))
    head_w = [text_size_in(mf, s, F7)[0] for s in HEAD_TEXTS]
    note = (f"hand1 R14 hull containment (a distance, not a ratio): worst signed distance"
            f" {N('hand1_r14_worst')} · {N('hand1_uncovered')} of {N('hand1_faces')}")
    note_w = text_size_in(mf, note, F7)[0]
    drop = xlabel_drop(mf)
    plt.close(mf)

    # ---- horizontal layout ----------------------------------------------
    left_w = max(row["widths"][0] for row in rows)
    right_w = max(row["widths"][1] for row in rows)
    ax_x0 = EDGE + left_w + GAP
    ax_x1 = W - EDGE - right_w - GAP
    ax_w = ax_x1 - ax_x0
    if ax_w < 3.3:
        raise AssertionError(f"ratio axis only {ax_w:.3f} in wide")
    if note_w > W - 2 * EDGE:
        raise AssertionError(f"note {note_w:.3f} in wider than the figure")
    l0, l1 = math.log10(XLIM[0]), math.log10(XLIM[1])

    def xin(v: float) -> float:          # ratio to inches from the axes' left edge
        return (math.log10(v) - l0) / (l1 - l0) * ax_w

    def xr(x: float) -> float:           # inches from the axes' left edge to a ratio
        return 10.0 ** (l0 + x / ax_w * (l1 - l0))

    r_mark = (MS + MEW) / 2.0 * PT
    x_one = xin(1.0)
    for row in rows:
        first = row["ratios"][:1] if row.get("split") else row["ratios"]
        if row["side"] == "left":
            x1 = xin(min(first)) - r_mark - LABEL_GAP
            x0 = x1 - row["label_w"]
        else:
            x0 = xin(max(first)) + r_mark + LABEL_GAP
            x1 = x0 + row["label_w"]
        if x0 < 0.02 or x1 > ax_w - 0.02:
            raise AssertionError(f"ratio label of {row['ratio']} leaves the axes ({x0:.3f}, {x1:.3f})")
        if x0 < x_one + LINE_CLEAR and x1 > x_one - LINE_CLEAR:
            raise AssertionError(f"ratio label of {row['ratio']} crowds the demand = capacity line")
        row["label_x"] = (x0, x1)
        if xin(min(row["ratios"])) - r_mark < 0.02 or xin(max(row["ratios"])) + r_mark > ax_w - 0.02:
            raise AssertionError(f"marks of {row['ratio']} run off the axes")
    head_left = ax_x0 + x_one - HEAD_SPLIT - head_w[0]
    head_right = ax_x0 + x_one + HEAD_SPLIT + head_w[1]
    if head_left < EDGE or head_right > W - EDGE:
        raise AssertionError("header phrases run off the canvas")

    # ---- vertical layout (top down) -------------------------------------
    n = len(rows)
    row_h = lh7 + STEP
    ax_h = TOP_PAD + n * row_h + (n - 1) * ROW_GAP + BOTTOM_PAD
    total = EDGE + lh7 + HEAD_GAP + ax_h + drop + NOTE_GAP + lh7 + EDGE
    H = math.ceil(total * 100 - 1e-9) / 100.0

    cv = Canvas(W, H)
    fig = cv.fig
    ax_top = H - EDGE - lh7 - HEAD_GAP
    ax_y0 = ax_top - ax_h
    ax = cv.data_ax("ratios", ax_x0, ax_y0, ax_w, ax_h)
    style_ratio_axis(ax)
    ax.set_ylim(0.0, ax_h)

    ax.axvline(1.0, color=sd, lw=REF_LW, ls=REF_LS, zorder=2)
    cv.keepout("demand = capacity", ax, 1.0, None, 1.0, None, pad_pt=REF_LW / 2 + 0.5)
    head_base = ax_top + HEAD_GAP + ld7
    cv.text(ax_x0 + x_one - HEAD_SPLIT, head_base, HEAD_TEXTS[0], size=F7, color=sd, ha="right")
    cv.text(ax_x0 + x_one + HEAD_SPLIT, head_base, HEAD_TEXTS[1], size=F7, color=sd)

    label_kw = dict(fontsize=F7, color=ink, weight="bold", va="baseline", linespacing=1.0,
                    fontfamily=FAMILY, zorder=6,
                    bbox=dict(boxstyle="square,pad=0.15", fc=paper, ec="none", lw=0.0))

    def mark(v: float, y: float, name: str) -> None:
        over = v > 1.0
        ax.plot([v], [y], ls="none", marker="o", ms=MS, mew=MEW, mec=verm if over else cobalt,
                mfc=paper if over else cobalt, zorder=5)
        cv.keepout_marker(name, ax, v, y, MS + MEW)

    for i, row in enumerate(rows):
        yc = ax_h - TOP_PAD - i * (row_h + ROW_GAP) - lh7 / 2    # first line, axes inches
        base = ax_y0 + yc - lh7 / 2 + ld7                       # its baseline, canvas inches
        ratios = row["ratios"]
        if row.get("split"):        # before and after: one mark per line
            for k, v in enumerate(ratios):
                mark(v, yc - k * STEP, f"{row['ratio']} {k}")
        else:
            if len(ratios) == 2:    # a demand range: bar between its two ends
                lo, hi = min(ratios), max(ratios)
                ax.plot([lo, hi], [yc, yc], color=verm if lo > 1.0 else cobalt, lw=RANGE_LW,
                        ls="-", solid_capstyle="butt", zorder=4)
                cv.keepout(f"{row['ratio']} range", ax, lo, yc, hi, yc,
                           pad_pt=RANGE_LW / 2 + 0.5)
            for k, v in enumerate(ratios):
                mark(v, yc, f"{row['ratio']} {k}")
        x0, x1 = row["label_x"]
        if row["side"] == "left":
            ax.text(xr(x1), yc - lh7 / 2 + ld7, N(row["ratio"]), ha="right", **label_kw)
        else:
            ax.text(xr(x0), yc - lh7 / 2 + ld7, N(row["ratio"]), ha="left", **label_kw)

        # left column: repo and part, then what is compared
        cv.text(EDGE, base, row["repo"], size=F7, weight="bold")
        cv.text(EDGE + row["repo_w"] + space, base, row["part"], size=F7)
        cv.text(EDGE, base - STEP, row["what"], size=F7, color=sd)
        # right column: demand vs capacity, then the status
        xr0 = ax_x1 + GAP
        cv.text(xr0, base, row["values"], size=F7)
        word, color = row["status"]
        cv.text(xr0, base - STEP, word, size=F7, weight="bold", color=color)
        if row["detail"]:
            cv.text(xr0 + row["word_w"] + space, base - STEP, f"· {row['detail']}", size=F7,
                    color=sd)

    note_base = ax_y0 - drop - NOTE_GAP - (lh7 - ld7)
    if note_base - ld7 < EDGE - 1e-9:
        raise AssertionError("note runs off the canvas")
    cv.text(EDGE, note_base, note, size=F7, color=sd)

    finish(fig, STEM, N, canvas=cv)


if __name__ == "__main__":
    main()
