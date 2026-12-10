#!/usr/bin/env python3
"""Figure collision_hulls: Stage 1 collision geometry on hand1, glove1 and tk1.

(a) hand1. Worst signed distance of hand-chain mesh points to the union of
    their link's 26-DOP hulls (negative is inside). The Round 13 audit found
    every vertex of ``wrist_hand_mount`` inside (vertex-only check) while
    sampled points on straddling faces stood outside; Round 14 replaced the
    vertex check with exact half-space polygon subtraction over every hand,
    finger and thumb face. Sources: council R13 hand1 cad-guide reports
    (lines 23 and 29), council R14 hand1 cad-guide reports (lines 21 and 113)
    and ``tests/test_clash.py:316`` at tkhand 764b939 (the test tolerance).
(b) glove1. Minimum clearance of three linkage hubs to the middle finger's
    middle phalanx found by the Round 11 probe, against the
    ``PINCH_CLEARANCE`` floor of ``cad/parameters.py:84`` at glove1 3239eae.
    The note gives the Round 12 thumb_mcp bounds (glove1 9564dd1,
    ``docs/safety.md:56``; council R12 glove1 cad-docs report line 112),
    which lie outside the 606-seat ledger and are labelled R12.
(c) tk1 at robot 744e8cc0. ``cad.check`` sweeps the OpenCASCADE B-Rep solids
    (part count from ``cad/out/parts.csv``; pose count from the council R10
    tk1 cad-spec reports, line 11); ``cad/export.py`` writes their mass
    properties for all links to ``assets/inertials.json`` together with the
    primitive collision shapes of ``sim/estimate.py`` (``cad/export.py:79``),
    from which ``sim/model.py`` builds the MuJoCo model.

Every printed number comes from ``data/collision_hulls.json``. Data figure,
not a render: no hardware has been ordered, printed or assembled.

Run from the paper folder:
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python3 -B figures/gen_collision_hulls.py
"""
from __future__ import annotations

import math

from matplotlib.ticker import FixedLocator, NullFormatter

from p04_common import (LW, P, PT, Canvas, Numbers, block_height, boxed_lines, finish,
                        line_box, plt, rows_width, text_size_in)

STEM = "collision_hulls"
W = 6.5
EDGE = 0.02
F7, F8 = 7.0, 8.0
STEP = F7 * 1.25 * PT       # baseline pitch of stacked 7 pt lines
GAP = 0.10                  # label column to axes
HEAD_GAP = 0.06             # panel letter to its name

# panel a: rows at y = 1, 2, 3; one data unit is PITCH_A inches
XLIM_A, XT_A = (-0.25, 0.72), (-0.2, 0.0, 0.2, 0.4, 0.6)
YLIM_A, PITCH_A, Y_BAND = (0.45, 3.85), 0.34, 3.56
# panel b: bars at y = 3, 2, 1
XLIM_B, XT_B = (0.0, 2.4), (0.0, 0.5, 1.0, 1.5, 2.0)
YLIM_B, PITCH_B, BAR_H = (0.45, 3.55), 0.21, 0.55
GAP_AB = 0.16               # panel a's x label to the panel b/c heads
GUTTER = 0.30               # panel b to panel c
MS, MEW = 5.5, 1.0          # marker diameter and edge, pt


def mix(hex_color: str, frac: float, base: str = "#FFFFFF") -> str:
    """``frac`` of ``hex_color`` over ``base`` as one opaque colour (no alpha in the PDF)."""
    a = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(frac * x + (1 - frac) * y):02X}" for x, y in zip(a, b))


def style_axis_below(ax, xlim, ticks, xlabel):
    ax.set_xlim(*xlim)
    ax.xaxis.set_major_locator(FixedLocator(list(ticks)))
    ax.set_xlabel(xlabel)


def xlabel_drop(mf) -> float:
    """Inches from an axes' bottom edge to the bottom of its tick labels and x label."""
    probe = mf.add_axes([0.2, 0.5, 0.6, 0.3])
    style_axis_below(probe, XLIM_A, XT_A, "worst signed distance (mm)")
    mf.canvas.draw()
    r = mf.canvas.get_renderer()
    inv = mf.dpi_scale_trans.inverted()
    tight = probe.get_tightbbox(r).transformed(inv)
    pos = probe.get_position().transformed(mf.transFigure).transformed(inv)
    return pos.y0 - tight.y0 + 0.01


def centred_first(y_mid: float, n: int, size: float, fig) -> float:
    """First baseline of an n-line stack centred on y_mid."""
    lh, ld = line_box(fig, size)
    return y_mid + block_height(fig, n, size) / 2 - (lh - ld)


def main() -> None:
    N = Numbers(STEM)
    ink, sd, sl = P["ink"], P["slatedeep"], P["slate"]

    # ---- content --------------------------------------------------------
    r13_sampled = float(N("hand1_r13_sampled").replace("+", ""))
    rows_a = [  # (y, left rows, x, marker (edge, face), right rows)
        (3.0, [("R13 · vertices only", ink), ("wrist_hand_mount", sl)],
         N.value("hand1_r13_vert"), (sl, P["paper"]),
         [(f"{N('hand1_r13_vert')} mm", ink, "bold"), ("every vertex inside", sl)]),
        (2.0, [("R13 · sampled face points", ink), ("wrist_hand_mount", sl)],
         r13_sampled, (P["vermilion"], P["paper"]),
         [(f"{N('hand1_r13_sampled')} mm", ink, "bold"),
          (f"{N('hand1_r13_faces')} with sampled points outside", sl)]),
        (1.0, [("R14 · exact polygon subtraction", ink), ("all hand-chain faces", sl)],
         N.value("hand1_r14_worst"), (P["cobalt"], P["cobalt"]),
         [(N("hand1_r14_worst"), ink, "bold"),
          (f"{N('hand1_uncovered')} of {N('hand1_faces')}", sl),
          (f"test tolerance ≤ {N('hand1_coverage')}", sl)]),
    ]
    rows_b = [  # (y, name, value)
        (3.0, "Size M · ring_link1", "glove1_m_ring"),
        (2.0, "Size M · index_link2", "glove1_m_index"),
        (1.0, "Size L · index_link2", "glove1_l_index"),
    ]
    floor = N.value("glove1_pinch_clearance")
    floor_label = f"PINCH_CLEARANCE {N('glove1_pinch_clearance')}"
    note_b = [(f"R12 · pinch onset at thumb_mcp ≤ {N('glove1_pinch_m')} (M),"
               f" ≤ {N('glove1_pinch_l')} (L)", sl),
              ("beyond HAND_RANGE, at the thumb_ip firmware limit", sl)]
    top_rows = [("OCCT B-Rep solids", ink, "bold"),
                (f"{N('tk1_parts')} · {N('tk1_poses')}", sd),
                ("offline cad.check sweep", sd)]
    bot_rows = [("MuJoCo model", ink, "bold"),
                ("box · capsule · sphere primitives", sd),
                ("shapes from sim/estimate.py", sd)]
    arrow_rows = [(f"inertials.json · {N('tk1_links')} links", ink),
                  ("CAD mass, center of mass, inertia", sl)]

    # ---- measure --------------------------------------------------------
    scratch = Canvas(W, 2.0)
    mf = scratch.fig
    lh7, ld7 = line_box(mf, F7)
    lh8, ld8 = line_box(mf, F8)
    left_a = rows_width(mf, [r for row in rows_a for r in row[1]], F7)
    right_a = rows_width(mf, [r for row in rows_a for r in row[4]], F7)
    name_b = rows_width(mf, [r[1] for r in rows_b], F7)
    val_b = rows_width(mf, [(f"{N(k)} mm", ink, "bold") for _, _, k in rows_b], F7)
    floor_w = text_size_in(mf, floor_label, F7)[0]
    note_w = rows_width(mf, note_b, F7)
    box_w = max(rows_width(mf, top_rows, F7), rows_width(mf, bot_rows, F7)) + 2 * 0.08
    arrow_w = rows_width(mf, arrow_rows, F7)
    head_w = {k: text_size_in(mf, k, F8, "bold")[0] for k in "abc"}
    blk2, blk3 = block_height(mf, 2, F7), block_height(mf, 3, F7)
    drop = xlabel_drop(mf)
    plt.close(mf)

    # ---- horizontal layout ----------------------------------------------
    ax_a_x0 = EDGE + left_a + GAP
    ax_a_x1 = W - EDGE - right_a - GAP
    if ax_a_x1 - ax_a_x0 < 2.0:
        raise AssertionError("panel a axes narrower than 2.0 in")
    c_w = max(box_w, box_w / 2 + 0.07 + arrow_w)
    c_x0 = W - EDGE - c_w
    ax_b_x0 = EDGE + name_b + 0.08 + val_b + GAP
    ax_b_x1 = c_x0 - GUTTER
    if ax_b_x1 - ax_b_x0 < 1.8 or note_w > ax_b_x1 - EDGE:
        raise AssertionError("panel b too narrow")

    # ---- vertical layout (top down) -------------------------------------
    ax_a_h = (YLIM_A[1] - YLIM_A[0]) * PITCH_A
    ax_b_h = (YLIM_B[1] - YLIM_B[0]) * PITCH_B
    box_h = blk3 + 2 * 0.06
    gap_c = blk2 + 2 * 0.06
    below_heads = max(0.05 + ax_b_h + drop + 0.05 + blk2, 0.06 + 2 * box_h + gap_c)
    total = EDGE + ax_a_h + drop + GAP_AB + lh8 + below_heads + EDGE
    H = math.ceil(total * 100 - 1e-9) / 100.0

    cv = Canvas(W, H)
    fig = cv.fig
    ax_a_top = H - EDGE
    ax_a_y0 = ax_a_top - ax_a_h
    head_b = ax_a_y0 - drop - GAP_AB - (lh8 - ld8)
    ax_b_top = head_b - ld8 - 0.05
    ax_b_y0 = ax_b_top - ax_b_h

    def head(x, y, letter, name):
        cv.text(x, y, letter, size=F8, weight="bold")
        cv.text(x + head_w[letter] + HEAD_GAP, y, name, size=F8)

    # ---- panel a: hand1 hull containment --------------------------------
    axa = cv.data_ax("hand1", ax_a_x0, ax_a_y0, ax_a_x1 - ax_a_x0, ax_a_h)
    style_axis_below(axa, XLIM_A, XT_A, "worst signed distance to the hulls (mm)")
    axa.set_ylim(*YLIM_A)
    axa.yaxis.set_major_locator(FixedLocator([1.0, 2.0, 3.0]))
    axa.yaxis.set_major_formatter(NullFormatter())
    axa.tick_params(axis="y", length=0)
    axa.spines["left"].set_visible(False)
    axa.grid(True, axis="both")
    axa.axvline(0.0, color=sd, lw=LW["axis"], zorder=2)
    cv.keepout("zero line", axa, 0.0, None, 0.0, None, pad_pt=LW["axis"] / 2 + 0.5)
    for xt in XT_A:
        if xt != 0.0:
            cv.keepout(f"grid {xt}", axa, xt, None, xt, None, pad_pt=LW["grid"] / 2 + 0.5)
    lhead = ax_a_top - (lh8 - ld8)
    head(EDGE, lhead, "a", "hand1")

    per_in = (XLIM_A[1] - XLIM_A[0]) / (ax_a_x1 - ax_a_x0)
    nudge = 3.0 * PT * per_in
    axa.text(-nudge, Y_BAND, "← inside", fontsize=F7, color=sd, ha="right", va="center")
    axa.text(nudge, Y_BAND, "outside →", fontsize=F7, color=sd, ha="left", va="center")

    for y, left, x, (edge, face), right in rows_a:
        axa.plot([0.0, x], [y, y], color=edge, lw=1.0, ls="-", zorder=3, solid_capstyle="butt")
        axa.plot([x], [y], ls="none", marker="o", ms=MS, mew=MEW, mec=edge, mfc=face, zorder=4)
        cv.keepout(f"stem {y}", axa, min(0.0, x), y, max(0.0, x), y, pad_pt=1.0)
        cv.keepout_marker(f"marker {y}", axa, x, y, MS + MEW)
        # first line of each stack sits on the row; detail lines hang below it
        base = ax_a_y0 + (y - YLIM_A[0]) * PITCH_A - lh7 / 2 + ld7
        cv.lines(ax_a_x0 - GAP, base, left, size=F7, ha="right")
        cv.lines(ax_a_x1 + GAP, base, right, size=F7)

    # ---- panel b: glove1 pinch clearance --------------------------------
    axb = cv.data_ax("glove1", ax_b_x0, ax_b_y0, ax_b_x1 - ax_b_x0, ax_b_h)
    style_axis_below(axb, XLIM_B, XT_B, "minimum hub clearance to middle_middle (mm)")
    axb.set_ylim(*YLIM_B)
    axb.set_yticks([])
    axb.grid(False, axis="y")
    axb.grid(True, axis="x")
    fill = mix(P["vermilion"], 0.30)
    for y, name, key in rows_b:
        v = N.value(key)
        axb.barh([y], [v], height=BAR_H, color=fill, edgecolor=P["vermilion"], linewidth=0.8,
                 zorder=2)
        cv.keepout(f"bar {key}", axb, 0.0, y - BAR_H / 2, v, y + BAR_H / 2, pad_pt=0.4)
        y_in = ax_b_y0 + (y - YLIM_B[0]) * PITCH_B
        base = y_in - lh7 / 2 + ld7
        cv.text(EDGE, base, name, size=F7)
        cv.text(ax_b_x0 - GAP, base, f"{N(key)} mm", size=F7, weight="bold", ha="right")
    axb.axvline(floor, color=sd, lw=0.8, ls=(0, (3.0, 2.0)), zorder=3)
    cv.keepout("PINCH_CLEARANCE", axb, floor, None, floor, None, pad_pt=0.9)
    head(EDGE, head_b, "b", "glove1")
    x_floor = ax_b_x0 + (floor - XLIM_B[0]) / (XLIM_B[1] - XLIM_B[0]) * (ax_b_x1 - ax_b_x0)
    if x_floor - floor_w < EDGE + head_w["b"] + 0.6:
        raise AssertionError("floor label runs into the panel b head")
    cv.text(x_floor, head_b, floor_label, size=F7, color=sd, ha="right")
    cv.lines(EDGE, ax_b_y0 - drop - 0.05 - (lh7 - ld7), note_b, size=F7)

    # ---- panel c: tk1 collision models ----------------------------------
    head(c_x0, head_b, "c", "tk1")
    y_top_box = head_b - ld8 - 0.06 - box_h
    y_bot_box = y_top_box - gap_c - box_h
    if y_bot_box < EDGE - 1e-9:
        raise AssertionError("panel c runs off the canvas")
    boxed_lines(cv, "brep", c_x0, y_top_box, box_w, box_h, top_rows, F7, ha="center",
                fc=P["tint"], ec=sd, lw=LW["axis"])
    boxed_lines(cv, "mujoco", c_x0, y_bot_box, box_w, box_h, bot_rows, F7, ha="center",
                fc=P["tint"], ec=sd, lw=LW["axis"])
    x_arrow = c_x0 + box_w / 2
    cv.edge([(x_arrow, y_top_box), (x_arrow, y_bot_box + box_h)], color=P["cobalt"], lw=0.8,
            ends=("brep", "mujoco"))
    mid = y_bot_box + box_h + gap_c / 2
    cv.lines(x_arrow + 0.07, centred_first(mid, len(arrow_rows), F7, fig), arrow_rows, size=F7)

    finish(fig, STEM, N, canvas=cv)


if __name__ == "__main__":
    main()
