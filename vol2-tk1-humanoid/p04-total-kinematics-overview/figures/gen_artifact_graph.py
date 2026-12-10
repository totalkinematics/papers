#!/usr/bin/env python3
"""Figure artifact_graph: what each repository generates, what checks it, and where automation stops.

One lane per repository boundary. A lane runs from an upstream source to the
artifact generated from it and on to the automated check that pins that
artifact (solid arrows). A dashed arrow then ends in the documented boundary
where the chain is not automated: a modelling simplification, a frozen ledger,
a manual re-export, or a cross-repository gap. Every printed number comes from
``data/artifact_graph.json``; cell wording follows the repositories at the
pinned commits listed in the paper's appendix.

Run from the paper folder:
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python3 -B figures/gen_artifact_graph.py
"""
from __future__ import annotations

import math

from p04_common import (LW, P, Canvas, Numbers, block_height, boxed_lines, finish, line_box,
                        plt, rows_width, text_size_in)

STEM = "artifact_graph"
W = 6.5
EDGE = 0.01            # keeps outlines inside the page box
LANE_PT, BOX_PT, HEAD_PT = 8.0, 7.0, 7.0
PAD_X, PAD_Y = 0.06, 0.055
GAP_X = 0.20           # room for an arrow between boxes
LANE_GAP = 0.07
LABEL_PAD = 0.10       # lane label column to the first box column
HEADERS = ("Upstream source", "Derived artifact", "Automated check", "Documented boundary")


def lanes(N):
    """(lane label rows, source rows, artifact rows, check rows, boundary rows)."""
    return [
        (["tk1"],
         ["OCCT B-Rep CAD", f"{N('tk1_unique')} · {N('tk1_parts')}"],
         ["inertials.json", f"{N('tk1_inertials_bytes')} · {N('tk1_links')} links"],
         ["tk1.xml regenerates", "from inertials.json", f"cad.check: {N('tk1_poses')}"],
         ["runtime collision uses", "MuJoCo primitives, not", "the B-Rep solids"]),
        (["hand1"],
         ["Build123d / OCCT", "Python part sources"],
         [f"{N('hand1_stls')} · {N('hand1_hulls')}", f"{N('hand1_guide_pages')} guide",
          N("hand1_svgs")],
         [f"{N('hand1_stl_repro')} STLs identical", f"coverage ≤ {N('hand1_coverage')}",
          f"{N('hand1_overflows')} page overflows"],
         ["self_collision_free(q)", "not yet wired into", "firmware or teleop"]),
        (["glove1 →", "hand1"],
         ["OpenRB-150", f"{N('glove1_stream')} angle stream"],
         [f"hand1 {N('teleop_dofs_adj')} command", f"wrist {N('teleop_zero')}"],
         [f"{N('teleop_tests')} live cross-repo", "tests"],
         ["hand1 measures no load,", "so the glove gives", "no force feedback"]),
        (["dog1"],
         ["parametric CAD", f"{N('dog1_stls')} · {N('dog1_cad_mass')}"],
         ["Wilson Q6 FEA model", f"MuJoCo XML {N('dog1_sim_mass')}"],
         [f"{N('dog1_stl_repro')} STLs identical", f"{N('dog1_gates')} FEA gate keys"],
         ["sim mass lags CAD;", "rigid gear: no rope", "stretch, no shared bus"]),
        (["robotics-", "builds"],
         [N("rb_specs"), N("rb_cad_bins")],
         ["dashboard.html", "#bom-data JSON block"],
         [f"{N('rb_pytest')} pytest"],
         ["custom-robot ledger frozen", "pre-audit (pre-clamp",
          f"hip roll {N('tk1_hip_pre')})"]),
        (["site"],
         ["per-robot exporters", f"{N('site_robots')} · {N('site_16bit')} meshes"],
         [f"{N('site_bins')} archives", "kinebench.json"],
         [f"{N('site_playwright')} Playwright checks", "RFC 1952 header test"],
         ["manual re-export:", "snapshot lags tk1", f"({N('site_task_snapshot')} KineBench)"]),
    ]


def box_style(col: int) -> dict:
    if col == 2:   # automated check
        return dict(fc=P["paper"], ec=P["cobalt"], lw=0.8)
    if col == 3:   # documented boundary
        return dict(fc=P["tint"], ec=P["slate"], lw=LW["axis"], ls=(0, (3.0, 2.0)))
    return dict(fc=P["paper"], ec=P["slatedeep"], lw=LW["axis"])


def main() -> None:
    N = Numbers(STEM)
    L = lanes(N)

    # measure on a scratch figure, then build the real canvas at its final height
    scratch = Canvas(W, 1.0)
    mf = scratch.fig
    lab_w = max(rows_width(mf, [(s, None, "bold") for s in lane[0]], LANE_PT) for lane in L)
    need = []
    for c in range(4):
        w = max(rows_width(mf, lane[1 + c], BOX_PT) for lane in L)
        w = max(w, text_size_in(mf, HEADERS[c], HEAD_PT, "bold")[0])
        need.append(w + 2 * PAD_X + 0.02)
    x_first = EDGE + lab_w + LABEL_PAD
    spare = W - EDGE - x_first - sum(need) - GAP_X * 3
    if spare < 0:
        raise AssertionError(f"artifact graph is {-spare:.3f} in too wide")
    col_w = [w + spare / 4 for w in need]
    col_x = [x_first]
    for c in range(1, 4):
        col_x.append(col_x[-1] + col_w[c - 1] + GAP_X)
    n_rows = [max(len(r) for r in lane[1:]) for lane in L]
    lane_h = [block_height(mf, n, BOX_PT) + 2 * PAD_Y for n in n_rows]
    hh, hd = line_box(mf, HEAD_PT)
    plt.close(mf)

    head_base = EDGE + 0.015 + (hh - hd)          # inches from the top
    lanes_top = head_base + hd + 0.06
    H = lanes_top + sum(lane_h) + LANE_GAP * (len(L) - 1) + EDGE
    H = math.ceil(H * 100 - 1e-9) / 100.0

    cv = Canvas(W, H)
    fig = cv.fig
    y = lambda from_top: H - from_top  # noqa: E731

    for c, title in enumerate(HEADERS):
        cv.text(col_x[c] + col_w[c] / 2, y(head_base), title, size=HEAD_PT, weight="bold",
                color=P["slatedeep"], ha="center")

    top = lanes_top
    lh8, ld8 = line_box(fig, LANE_PT)
    for i, lane in enumerate(L):
        h = lane_h[i]
        bottom = y(top + h)
        mid = bottom + h / 2
        label = lane[0]
        first = mid + block_height(fig, len(label), LANE_PT) / 2 - (lh8 - ld8)
        cv.lines(EDGE, first, [(s, P["ink"], "bold") for s in label], size=LANE_PT)
        for c in range(4):
            color = P["slatedeep"] if c == 3 else P["ink"]
            rows = [(s, color, "normal") for s in lane[1 + c]]
            boxed_lines(cv, f"lane{i}_col{c}", col_x[c], bottom, col_w[c], h, rows, BOX_PT,
                        **box_style(c))
        for c in range(3):
            dashed = c == 2
            cv.edge([(col_x[c] + col_w[c], mid), (col_x[c + 1], mid)],
                    color=P["slate"] if dashed else P["slatedeep"],
                    ls=(0, (3.0, 2.0)) if dashed else "-",
                    ends=(f"lane{i}_col{c}", f"lane{i}_col{c + 1}"))
        top += h + LANE_GAP

    finish(fig, STEM, N, canvas=cv)


if __name__ == "__main__":
    main()
