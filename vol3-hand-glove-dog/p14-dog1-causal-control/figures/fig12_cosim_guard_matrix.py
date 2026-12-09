"""Figure 12: closed-loop co-simulation causal unlock latency and regression summary.

Per-cell outcomes come from figures/data/fig08_cells.csv, written by
figures/src/fig08_cells.py from app/test/main_guards.test.mjs (lines 3071-3099)
at the pinned commit.

Panel (a) plots causal re-arm unlock time (`last_arm_click_ms`) across all 120
cells against downlink latency D (ticks include 500 ms) for U = 10 ms and
U = 300 ms across disarm times (350, 400, 600 ms), with filled markers for
Active (12) and open markers for Holding (108). Panel (b) contrasts the
historical aggregate (104/120 drops) against the pinned commit (120/120 pass),
with direct labels cleanly to the right of the bars (no bar-splitting boxes).
"""

from __future__ import annotations

import csv
import itertools
import json
import re

import numpy as np
from matplotlib.patches import Rectangle

import _p14common as pc

tk = pc.setup()
C, INK, SLATEDEEP, SLATE = pc.C, pc.INK, pc.SLATEDEEP, pc.SLATE
PAPER, HAIR, TINT = pc.PAPER, pc.HAIR, pc.TINT
GREEN, MAUVE, COBALT = C["green"], C["mauve"], C["cobalt"]
STEM = "fig12_cosim_guard_matrix"
HATCH = {"hatch": "////////////", "hatchcolor": MAUVE, "hatch_linewidth": 0.5}

ASSERTS = ("a1_no_uncommanded_limp_drop", "a2_no_uncommanded_enable_false_into_armed",
           "a3_arm_unlocks_after_causal_idle", "a4_finishes_standing")
HIST_FAIL, HIST_CELLS = 104, 120


def caption_sets():
    cap = pc.caption_of(STEM)

    def grab(pattern):
        m = re.search(pattern, cap)
        if not m:
            raise SystemExit("caption no longer states %s" % pattern)
        return [int(v.replace(",", "").strip()) for v in m.group(1).replace("{,}", "").split(",")]

    return (grab(r"U \\in \\\{([0-9, {}]+)\\\}"), grab(r"D \\in \\\{([0-9, {}]+)\\\}"),
            grab(r"disarm times \$\\\{([0-9, ]+)\\\}"), grab(r"re-arm offsets \$\+\\\{([0-9, ]+)\\\}"))


def load_cells():
    path = pc.DATA_DIR / "fig08_cells.csv"
    meta = json.loads((pc.DATA_DIR / "fig08_cells.json").read_text(encoding="utf-8"))
    if pc.sha256(path) != meta["csv_sha256"] or meta["pin"] != pc.PIN_FULL:
        raise SystemExit("fig08_cells.csv does not match fig08_cells.json; rerun src/fig08_cells.py")
    cells = {}
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = (int(r["U_ms"]), int(r["D_ms"]), int(r["disarm_ms"]), int(r["rearm_offset_ms"]))
            if key in cells:
                raise SystemExit("duplicate cell %s" % (key,))
            ok = [r[a] == "yes" for a in ASSERTS]
            if (r["all_four_pass"] == "yes") != all(ok):
                raise SystemExit("inconsistent row %s" % (key,))
            cells[key] = {
                "ok": ok,
                "unlock_ms": int(r["last_arm_click_ms"]),
                "final_mode": r["final_robot_mode"],
                "locked": r["arm_locked_at_scheduled_rearm"] == "yes",
            }
    return path, meta, cells


def main():
    pc.require_in_tex(
        "all \\num{120} cells pass all four assertions",
        "\\num{104}/\\num{120} at an earlier commit",
        "3-mode JavaScript model (\\texttt{SimSupervisor}), not compiled C++ firmware",
        "(i)~zero uncommanded limp drops, (ii)~zero uncommanded \\texttt{enable:false} frames sent into an "
        "armed robot, (iii)~the \\texttt{\\#arm} control unlocks cleanly once a causal \\texttt{Idle} "
        "arrives, and (iv)~the robot finishes standing",
    )
    Us, Ds, disarms, offsets = caption_sets()
    path, meta, cells = load_cells()
    grid = list(itertools.product(Us, Ds, disarms, offsets))
    if sorted(cells) != sorted(grid) or len(grid) != 120:
        raise SystemExit("recorded cells do not span the captioned 10 x 12 matrix")
    n_pass = sum(all(v["ok"]) for v in cells.values())
    if n_pass != 120 or meta["cells_all_four_pass"] != 120:
        raise SystemExit("caption says all 120 cells pass; data says %d" % n_pass)
    n_active = sum(1 for v in cells.values() if v["final_mode"] == "active")
    n_holding = sum(1 for v in cells.values() if v["final_mode"] == "holding")
    if (n_active, n_holding) != (12, 108):
        raise SystemExit("unexpected active/holding split: %s, %s" % (n_active, n_holding))

    W = tk.TEXT_WIDTH_IN
    H = 3.30
    fig, ax0 = tk.tk_figure("text", height=H)
    fig.set_layout_engine("none")
    ax0.remove()

    left, right = 0.62, 0.14
    aw = W - left - right
    ax_a = fig.add_axes((left / W, 1.50 / H, aw / W, 1.62 / H))
    ax_b = fig.add_axes((left / W, 0.48 / H, aw / W, 0.56 / H))

    # panel (a): unlock time vs D (500 ms tick included; direct annotations only).
    tk.tk_panel_label(ax_a, "a", dx_pt=-36.0, dy_pt=2.0)
    ds_arr = np.array(Ds, float)

    def series(U):
        lo = np.array([min(cells[(U, D, dis, off)]["unlock_ms"]
                           for dis in disarms for off in offsets) for D in Ds], float)
        mid = np.array([cells[(U, D, 400, 50)]["unlock_ms"] for D in Ds], float)
        hi = np.array([max(cells[(U, D, dis, off)]["unlock_ms"]
                           for dis in disarms for off in offsets) for D in Ds], float)
        return lo, mid, hi

    lo10, mid10, hi10 = series(10)
    lo300, mid300, hi300 = series(300)

    ax_a.plot(ds_arr, mid10, color=COBALT, lw=1.2, linestyle="-", zorder=4)
    ax_a.plot(ds_arr + 42.0, mid300, color=SLATEDEEP, lw=1.2, linestyle=(0, (4.0, 2.0)), zorder=3)
    for D, l1, m1, h1, l3, m3, h3 in zip(Ds, lo10, mid10, hi10, lo300, mid300, hi300):
        ax_a.plot([D, D], [l1, h1], color=COBALT, lw=0.7, zorder=3)
        ax_a.plot([D - 28, D + 28], [l1, l1], color=COBALT, lw=0.6, zorder=3)
        ax_a.plot([D - 28, D + 28], [h1, h1], color=COBALT, lw=0.6, zorder=3)
        ax_a.plot([D + 42, D + 42], [l3, h3], color=SLATEDEEP, lw=0.7, zorder=3)
        ax_a.plot([D + 14, D + 70], [l3, l3], color=SLATEDEEP, lw=0.6, zorder=3)
        ax_a.plot([D + 14, D + 70], [h3, h3], color=SLATEDEEP, lw=0.6, zorder=3)
        act = cells[(10, D, 400, 50)]["final_mode"] == "active"
        ax_a.plot([D], [m1], marker="o", ms=4.2, mfc=COBALT if act else PAPER,
                  mec=COBALT, mew=1.0, zorder=5)
        ax_a.plot([D + 42], [m3], marker="s", ms=3.8, mfc=PAPER,
                  mec=SLATEDEEP, mew=0.9, zorder=5)

    ax_a.set_xlim(180, 3220)
    ax_a.set_ylim(400, 4200)
    ax_a.set_xticks([300, 500, 700, 1000, 2000, 3000])
    ax_a.set_xticklabels(["300", "500", "700", "1,000", "2,000", "3,000"])
    ax_a.set_yticks([1000, 2000, 3000, 4000])
    ax_a.set_yticklabels(["1,000", "2,000", "3,000", "4,000"])
    ax_a.set_xlabel("Downlink latency D (ms)")
    ax_a.set_ylabel("Causal unlock time (ms)")

    tk.tk_annotate(ax_a, "U = 300 ms (open: Holding)", (1642, 2301), offset=(-24.0, 22.0), fontsize=7)
    tk.tk_annotate(ax_a, "U = 10 ms (disarm 350\u2013600 ms)", (1500, 1921), offset=(16.0, -32.0), fontsize=7)
    tk.tk_annotate(ax_a, "Active (12, filled)", (300, 721), offset=(28.0, -4.0), fontsize=7)

    # panel (b): historical vs pinned (direct labels cleanly right of bars, zero bar-splitting boxes).
    tk.tk_panel_label(ax_b, "b", dx_pt=-36.0, dy_pt=2.0)
    ax_b.set_xlim(0, 224)
    ax_b.set_ylim(-0.6, 1.6)
    ax_b.set_yticks([1.0, 0.0])
    ax_b.set_yticklabels(["Earlier\ncommit", "Pinned\n3b88c5e"])
    ax_b.tick_params(axis="y", length=0)
    ax_b.set_xticks([0, 30, 60, 90, 120])
    ax_b.spines["bottom"].set_bounds(0, 120)
    ax_b.set_xlabel("Co-simulation matrix cells")
    ax_b.xaxis.set_label_coords(0.36, -0.45)
    ax_b.grid(axis="x", which="major")
    ax_b.grid(axis="y", visible=False)

    bh = 0.56
    ax_b.add_patch(Rectangle((0, 1.0 - bh / 2), HIST_FAIL, bh, facecolor=PAPER, edgecolor=MAUVE,
                             linewidth=0.7, zorder=3, **HATCH))
    ax_b.add_patch(Rectangle((HIST_FAIL, 1.0 - bh / 2), HIST_CELLS - HIST_FAIL, bh, facecolor=PAPER,
                             edgecolor=SLATE, linewidth=0.6, zorder=3))
    ax_b.plot([126.0], [1.0], linestyle="none", marker="^", ms=5.8, mfc=PAPER,
              mec=MAUVE, mew=1.0, zorder=5)
    pc.label(ax_b, 134.0, 1.0, "104/120 limp drops", size=7, weight="bold", color=INK,
             ha="left", va="center")

    ax_b.add_patch(Rectangle((0, 0.0 - bh / 2), HIST_CELLS, bh, facecolor=GREEN, edgecolor="none",
                             zorder=3))
    pc.label(ax_b, 125.0, 0.0, "120/120 pass (0 drops)", size=7, weight="bold",
             color=INK, ha="left", va="center")

    pc.save(fig, STEM, sidecar={
        "kind": "data graphic (quantitative latency + regression bar)",
        "data": ["figures/data/fig08_cells.csv", "figures/data/fig08_cells.json",
                 "sections/06_adversarial_verification.tex (historical aggregate)"],
        "producer": "figures/src/fig08_cells.py build/dog1-3b88c5e --node node",
        "test_file": meta["test_file"],
        "test_blob": meta["test_blob"],
        "matrix_lines": meta["matrix_lines"],
        "node": meta["node"],
        "committed_file_tally": meta["committed_file_tally"],
        "provenance": {
            "panel_a": "T: per-cell causal unlock time (last_arm_click_ms) and final standing mode across all 120 cells",
            "panel_b": "R vs T: historical aggregate (104/120 limp drops at earlier commit) vs pinned commit (120/120 pass)",
        },
        "encoding": {
            "panel_a": "cobalt solid + vertical min-max whiskers = U=10 ms across disarm 350-600 ms; slate-deep dashed = U=300 ms; "
                       "filled marker = Active (12), open marker = Holding (108)",
            "panel_b": "mauve hatched + hollow triangle = 104/120 earlier-commit limp drops; green solid = 120/120 pass",
        },
        "cells": len(grid),
        "cells_all_four_pass": n_pass,
        "csv_sha256": pc.sha256(path),
    })
    print("wrote %s (%.2f x %.2f in)" % (STEM, W, H))


if __name__ == "__main__":
    main()
