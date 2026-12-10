#!/usr/bin/env python3
"""Figure verification_chain: the six verification stages, their kernels, and what each repository runs.

Stages run top to bottom in the order of physical causality (geometry, then
mechanics, firmware parity, fail-closed supervision, embodied evaluation and
pre-purchase or web checks). Each stage chip names the stage and its kernel and
harness; the band beside it lists, per repository, the coverage measured at the
pinned commits (glove1 collision rows: the cad-docs slice, whose ``cad/check.py``
runs FCL clash and pinch sweeps and certified primal-dual rod clearances for
the M and L stand-in hands). Every printed number comes from
``data/verification_chain.json``.

Run from the paper folder:
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python3 -B figures/gen_verification_chain.py
"""
from __future__ import annotations

import math

from p04_common import (LW, P, Canvas, Numbers, block_height, finish, line_box, plt,
                        rows_width, text_size_in)

STEM = "verification_chain"
W = 6.5
EDGE = 0.01
PT7 = 7.0
PAD_X, PAD_Y = 0.07, 0.05
GAP_X = 0.10          # stage chip to coverage band
STAGE_GAP = 0.13      # vertical room for the arrow between stages
REPO_GAP = 0.10       # repository name column to its evidence


def stages(N):
    """(number, name, kernel rows, [(repository, evidence), ...])."""
    return [
        ("S1", "Collision geometry",
         [f"{N('kdop')} hulls", "polygon subtraction", "FCL · primal-dual rod gaps"],
         [("hand1", f"{N('hand1_hulls')} × {N('hand1_hull_verts')} · {N('hand1_faces')} covered"
                    f" · worst {N('hand1_r14_worst')} · {N('hand1_fn')}"),
          ("glove1", "FCL clash and pinch sweeps · certified primal-dual rod gaps · M and L hands"),
          ("tk1", f"{N('tk1_poses_adj')} B-Rep sweep (cad.check)")]),
        ("S2", "Mechanics & FEA",
         ["VDI 2230 · ISO 2768-1", "Wilson Q6 FEA"],
         [("tk1", f"{N('tk1_fasteners')} · {N('tk1_parts')}"),
          ("dog1", f"up to {N('dog1_hexes')} · {N('dog1_gates')} gate keys ≤ {N('dog1_gate_limit')}"),
          ("hand1", f"{N('hand1_washer_stress')} ≤ {N('hand1_washer_cap')} stacked-washer bearing")]),
        ("S3", "Sim-to-firmware parity",
         ["differential replay", "ASan/UBSan · mutants", f"{N('dog1_fil_rate')} FIL MuJoCo"],
         [("hand1", f"{N('hand1_diff_lines')} replay lines · {N('hand1_asan')} ASan/UBSan tests"),
          ("glove1", f"{N('glove1_replies')} fuzz replies · {N('glove1_quant')} quantization"
                     f" checks · {N('glove1_mutants')} mutants"),
          ("dog1", f"{N('dog1_trot_ss')} trot with the firmware in the loop"),
          ("tk1", f"{N('tk1_walk_eval')} walk_eval · {N('tk1_overload')} overload")]),
        ("S4", "Fail-closed supervision",
         ["monotonic latches", "chaos seeds", "SLIP + CRC-16 · acks"],
         [("tk1", f"{N('tk1_seeds')} · {N('tk1_ticks')} · {N('tk1_violations')}"),
          ("hand1", f"OE-high boot · {N('hand1_stagger')} stagger · {N('hand1_poison')} USB-stall timeout"),
          ("glove1", f"≤ {N('glove1_release')} torque release"),
          ("dog1", f"{N('dog1_resyncs')} resyncs")]),
        ("S5", "Embodied evaluation",
         ["single-clock budget", f"{N('mcp_tools')} · Wilson intervals"],
         [("KineBench", f"{N('kb_tasks')} · {N('kb_pass')} validate · seer {N('kb_seer')}"
                        f" · {N('kb_llm')}"),
          ("TK1Face", f"{N('face_warn')} · Swift 5 & 6")]),
        ("S6", "Pre-purchase & web",
         ["exact-rational kinematics", "CSP hashes · layout lint"],
         [("robotics-builds", f"{N('rb_pytest')} pytest"),
          ("hand1 guide", f"{N('hand1_overflows')} overflows · {N('hand1_svgs')}"),
          ("site", f"{N('site_playwright')} Playwright checks · {N('site_smells')}")]),
    ]


def main() -> None:
    N = Numbers(STEM)
    ST = stages(N)

    scratch = Canvas(W, 1.0)
    mf = scratch.fig
    num_w = max(text_size_in(mf, s[0], PT7, "bold")[0] for s in ST)
    num_gap = 0.045
    chip_need = max(max(num_w + num_gap + text_size_in(mf, s[1], PT7, "bold")[0],
                        rows_width(mf, s[2], PT7)) for s in ST)
    chip_w = chip_need + 2 * PAD_X + 0.02
    repo_w = max(text_size_in(mf, r, PT7, "bold")[0] for s in ST for r, _ in s[3])
    ev_w = max(text_size_in(mf, e, PT7)[0] for s in ST for _, e in s[3])
    band_x = EDGE + chip_w + GAP_X
    band_w = W - EDGE - band_x
    spare = band_w - (2 * PAD_X + repo_w + REPO_GAP + ev_w + 0.02)
    if spare < 0:
        raise AssertionError(f"coverage band is {-spare:.3f} in too narrow")
    n_lines = [max(1 + len(s[2]), len(s[3])) for s in ST]
    heights = [block_height(mf, n, PT7) + 2 * PAD_Y for n in n_lines]
    lh, ld = line_box(mf, PT7)
    plt.close(mf)

    H = EDGE + sum(heights) + STAGE_GAP * (len(ST) - 1) + EDGE
    H = math.ceil(H * 100 - 1e-9) / 100.0
    cv = Canvas(W, H)
    fig = cv.fig
    step = PT7 * 1.25 / 72.0

    top = H - EDGE
    chips = []
    for i, (num, name, kernel, cover) in enumerate(ST):
        h = heights[i]
        bottom = top - h
        chip, band = f"stage{i}", f"band{i}"
        cv.box(chip, EDGE, bottom, chip_w, h, fc=P["tint"], ec=P["cobalt"], lw=0.8)
        cv.box(band, band_x, bottom, band_w, h, fc=P["paper"], ec=P["hair"], lw=LW["axis"])
        chips.append((chip, bottom, top))

        # chip: stage number and name, then the kernel rows
        n_chip = 1 + len(kernel)
        first = bottom + h / 2 + block_height(fig, n_chip, PT7) / 2 - (lh - ld)
        x = EDGE + PAD_X
        cv.text(x, first, num, size=PT7, weight="bold", color=P["cobalt"], container=chip)
        cv.text(x + num_w + num_gap, first, name, size=PT7, weight="bold", container=chip)
        for k, row in enumerate(kernel, start=1):
            cv.text(x, first - k * step, row, size=PT7, color=P["slatedeep"], container=chip)

        # band: one row per repository
        first = bottom + h / 2 + block_height(fig, len(cover), PT7) / 2 - (lh - ld)
        for k, (repo, evidence) in enumerate(cover):
            yb = first - k * step
            cv.text(band_x + PAD_X, yb, repo, size=PT7, weight="bold", container=band)
            cv.text(band_x + PAD_X + repo_w + REPO_GAP, yb, evidence, size=PT7, container=band)
        top = bottom - STAGE_GAP

    cx = EDGE + chip_w / 2
    for (a, a_bottom, _), (b, _, b_top) in zip(chips[:-1], chips[1:]):
        cv.edge([(cx, a_bottom), (cx, b_top)], color=P["cobalt"], lw=0.8, ends=(a, b))

    finish(fig, STEM, N, canvas=cv)


if __name__ == "__main__":
    main()
