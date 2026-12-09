"""fig04: friction-hold and force margins at the clamp-bound (dry) nut factor, capacity / requirement on log2.

Set at 4.6 in text measure with inline marker key, in-axes (i)-(iv) group labels (no facet titles),
labelled 1.5x arm-rule reference tick, and no connector crossing group (iii) (F015, F025).
"""

from __future__ import annotations

import gc
import math
import warnings
from decimal import ROUND_HALF_UP, Decimal

import matplotlib.pyplot as plt
from matplotlib.transforms import blended_transform_factory

import _common as C
from _common import tk

STEM = "fig04_friction_hold_margin"
W, H = 4.6, 4.45
MU_F = 0.15
DOSSIER = "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/evidence/dossier.md"
RESULTS = "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/sections/09_results.tex"
AUDIT = "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/evidence/carbon_audit.md"

GROUPS = ["i", "ii", "iii", "iv"]

ROWS = [
    ("i", "A01 + A10 → RS02, peak", "csk", "17.36", "17.0", "N·m", "1.02", "docstring",
     f"{DOSSIER}:258; {RESULTS}:42; cad/lib/build.py:159", ("fric", 6, 1.8, 0.28, 4, 24.0)),
    ("i", "A01 + A10 → RS02, arm limit", "csk", "17.36", "9.0", "N·m", "1.93", "docstring",
     f"{DOSSIER}:258; cad/lib/build.py:159-163; spec/robot.py:158", ("fric", 6, 1.8, 0.28, 4, 24.0)),
    ("i", "RS00 housings (L10/A03/W05)", "csk", "16.07", "14.0", "N·m", "1.15", "docstring",
     f"{DOSSIER}:293; {RESULTS}:42; cad/lib/build.py:178", ("fric", 6, 0.6, 0.28, 3, 50.0)),
    ("i", "RS06 housing (L08)", "csk", "58.57", "36.0", "N·m", "1.63", "docstring",
     f"{DOSSIER}:289; cad/lib/build.py:169", ("fric", 8, 1.0, 0.28, 3, 82.0)),
    ("i", "EL05 housings (A02, A05)", "csk", "13.75", "6.0", "N·m", "2.29", "docstring",
     f"{DOSSIER}:291-292; cad/lib/build.py:169", ("fric", 4, 1.0, 0.28, 3, 38.5)),
    ("i", "RS03 housings (L01, L03)", "csk", "115.50", "60.0", "N·m", "1.93", "docstring",
     f"{DOSSIER}:295-296; {RESULTS}:42; cad/lib/build.py:174", ("fric", 8, 2.2, 0.28, 4, 98.0)),
    ("i", "RS02 housings (T01/P02/A01)", "csk", "58.66", "17.0", "N·m", "3.45", "docstring",
     f"{DOSSIER}:285-287; cad/lib/build.py:169", ("fric", 9, 1.0, 0.28, 3, 73.0)),
    ("ii", "X02 → RS03, stall", "socket", "13.68", "13.0", "N·m", "1.05", "docstring",
     f"{DOSSIER}:272; {RESULTS}:43; cad/bench.py:87", None),
    ("ii", "X02 + X11 → RS02, stall", "socket", "10.80", "6.0", "N·m", None, "docstring",
     f"{DOSSIER}:273; cad/bench.py:87", ("fric", 6, 0.8, 0.20, 4, 24.0)),
    ("ii", "X02 + X10 → RS06, stall", "socket", "8.77", "8.0", "N·m", None, "docstring",
     f"{DOSSIER}:274; cad/bench.py:92", None),
    ("ii", "X01 → RS03 housing, peak", "csk", "63.00", "60.0", "N·m", "1.05", "docstring",
     f"{DOSSIER}:297; {RESULTS}:43; cad/bench.py:102", ("fric", 8, 1.2, 0.28, 4, 98.0)),
    ("ii", "X08 → RS00 housing, stall", "csk", "9.37", "3.6", "N·m", "2.60", "docstring",
     f"{DOSSIER}:294; cad/bench.py:108", ("fric", 6, 0.35, 0.28, 3, 50.0)),
    ("ii", "X08 → RS00 housing, rated", "csk", "9.37", "5.0", "N·m", "1.87", "docstring",
     f"{DOSSIER}:294; cad/bench.py:108", ("fric", 6, 0.35, 0.28, 3, 50.0)),
    ("ii", "X02 → X12, RS00 peak", "socket", "16.20", "14.0", "N·m", None, "docstring",
     f"{DOSSIER}:271; cad/bench.py:245", None),
    ("ii", "RS00 output joints, stall", "socket", "8.10", "3.6", "N·m", "2.25", "docstring",
     f"{DOSSIER}:265-267; {RESULTS}:47; cad/lib/build.py:164", ("fric", 6, 0.4, 0.20, 3, 27.0)),
    ("iii", "C4a lever on RS03, bending", "socket", "938", "877", "N", "1.07", "docstring",
     f"{DOSSIER}:275; {RESULTS}:43; cad/bench.py:97-101", ("fmin", 0.75, 0.20, 4)),
    ("iii", "C4a lever on RS02, bending", "socket", "938", "556", "N", None, "docstring",
     f"{DOSSIER}:276; cad/bench.py:97-101", ("fmin", 0.75, 0.20, 4)),
    ("iii", "EL05 outputs, 6 N·m bending", "socket", "438", "330", "N", None, "docstring",
     f"{DOSSIER}:268; cad/lib/build.py:1280-1286", ("fmin", 0.35, 0.20, 4)),
    ("iii", "Rings on X01, C4a separation", "csk", "1071", "204", "N", ">5.2", "docstring",
     f"{DOSSIER}:297; cad/bench.py:102-107", ("fmin", 1.2, 0.28, 4)),
    ("iii", "W05 mounts, wheel reaction", "socket", "600", "186.7", "N", ">3.2", "docstring",
     f"{DOSSIER}:306; cad/wheels.py:66-70", ("expr", 14.0 / 0.075)),
    ("iii", "Waist tabs, hoist catch", "socket", "1875", "272.0", "N", "6.89", "docstring",
     f"{DOSSIER}:245-247, :307; {RESULTS}:43; cad/waist.py:70-76", ("fmin", 1.5, 0.20, 4)),
    ("iv", "L14 foot tab, static roll", "probe", "8.10", "8.54", "N·m", "0.95", "reviewer-probe",
     f"{RESULTS}:50-52; {AUDIT}:90", ("expr", 213.6 * 0.040)),
    ("iv", "L14 foot tab, 1.3× GRF roll", "probe", "8.10", "11.11", "N·m", "0.73", "reviewer-probe",
     f"{RESULTS}:54; {AUDIT}:90", ("expr", 1.3 * 213.6 * 0.040)),
    ("iv", "L14 foot tab, torque limit", "probe", "8.10", "14.0", "N·m", "0.58", "reviewer-probe",
     f"{RESULTS}:49; {AUDIT}:90; cad/leg.py:854; spec/robot.py:214", None),
    ("iv", "W03/W04/W07 discs, limit", "probe", "8.10", "14.0", "N·m", "0.58", "reviewer-probe",
     f"{RESULTS}:47-49; {AUDIT}:90; cad/wheels.py:177; spec/robot.py:214", None),
]
ARM_RULE = 1.5

ROBOT_FILES = [
    {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "cad/lib/build.py",
     "sha256": "73e3397d08f6e792b8635b3207470e867f5e0a044510fc7167ee7dfa655fab16",
     "role": "torque docstrings with friction capacities (lines 159-182, 1280-1288)"},
    {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "cad/bench.py",
     "sha256": "7c6ffd40681042ed9a6a77cc33ff6f568b5f6ed3f6e7183bf4d7965d1ec1dc33",
     "role": "bench torque docstrings (lines 87-112, 245-250)"},
    {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "cad/wheels.py",
     "sha256": "7ef20436a59f4502499e7d7be6efc821ceaa1fc41c3f320c09c05d339889ca3c",
     "role": "W05_MOUNT_TORQUE docstring; wheel disc pins=False (line 177)"},
]

MARK = {
    "socket": ("o", 4.1, C.COBALT, C.PAPER_WHITE, 0.5),
    "csk": ("s", 3.7, C.AMBER, C.PAPER_WHITE, 0.5),
    "probe": ("^", 4.5, C.PAPER_WHITE, C.MAUVE, 1.0),
}


def dratio(cap: str, req: str) -> Decimal:
    return Decimal(cap) / Decimal(req)


def r2(x: Decimal, places: str = "0.01") -> str:
    return str(x.quantize(Decimal(places), rounding=ROUND_HALF_UP))


def build_rows() -> list[dict]:
    rows = []
    for order, (g, label, kind, cap, req, unit, expect, prov, anchor, rec) in enumerate(ROWS):
        q = dratio(cap, req)
        text = r2(q)
        if expect is not None and expect.startswith(">"):
            assert q > Decimal(expect[1:]), (label, q, expect)
        elif expect is not None:
            places = "0.1" if len(expect.split(".")[1]) == 1 else "0.01"
            assert r2(q, places) == expect, (label, r2(q, places), expect)
        if rec is not None:
            if rec[0] == "fric":
                _, n, T, K, d, pcd = rec
                val = n * MU_F * T / (K * d * 1e-3) * pcd / 2000.0
                assert abs(val - float(cap)) <= 0.006, (label, val, cap)
            elif rec[0] == "fmin":
                _, T, K, d = rec
                val = T / (K * d * 1e-3)
                assert abs(val - float(cap)) <= 0.5 + 1e-9, (label, val, cap)
            else:
                val = rec[1]
                tol = 0.05 if "." in req and len(req.split(".")[1]) == 1 else 0.005
                assert abs(val - float(req)) <= tol + 1e-9, (label, val, req)
        rows.append({"group": g, "label": label, "kind": kind, "cap": cap, "req": req, "unit": unit,
                     "ratio": float(q), "ratio_text": text, "expect": expect, "provenance": prov,
                     "anchor": anchor, "order": order})
    return rows


def main() -> None:
    C.setup()
    warnings.simplefilter("error", UserWarning)
    rows = build_rows()
    by_group = {g: [r for r in rows if r["group"] == g] for g in GROUPS}
    assert [len(by_group[g]) for g in GROUPS] == [7, 8, 6, 4]

    fig = plt.figure(figsize=(W, H), layout="none")
    renderer = fig.canvas.get_renderer()
    fs = C.FS["tick"]

    def tw(s: str, size: float = fs) -> float:
        t = fig.text(0, 0, s, fontsize=size)
        w = t.get_window_extent(renderer).width / fig.dpi
        t.remove()
        return w

    def half(kind: str) -> float:
        _m, ms, _fc, _ec, mew = MARK[kind]
        return (ms + mew) / 2 / 72

    # Horizontal layout inside 4.6 in
    M_L, M_R = 0.04, 0.04
    G_GL, G_LP, G_PR = 0.05, 0.09, 0.10
    for r in rows:
        r["ratio_label"] = f"{r['ratio_text']}×"
    grp_w = tw("(iii)") + 0.04
    lab_w = max(tw(r["label"]) for r in rows)
    rat_w = max([tw(r["ratio_label"]) for r in rows] + [tw("Ratio")])
    x_grp = M_L
    x_lab = M_L + grp_w + G_GL + lab_w
    plot_l = x_lab + G_LP
    x_rat = W - M_R
    plot_r = x_rat - rat_w - G_PR
    plot_w = plot_r - plot_l
    X0, X1 = 0.45, 8.0

    # Vertical layout (inches from top): compact column header, 4 row blocks with clean hairlines (no legend row — M7)
    TOP, BOTTOM = 0.20, 0.42
    GAP = 0.11
    n_rows = len(rows)
    p = (H - TOP - BOTTOM - (len(GROUPS) - 1) * GAP) / n_rows
    y = TOP
    gap_y, block = [], {}
    for gi, g in enumerate(GROUPS):
        if gi:
            gap_y.append(y + GAP / 2)
            y += GAP
        first = y
        for r in by_group[g]:
            r["y"] = y + p / 2
            y += p
        block[g] = (first, y)
    y_end = y

    ax = fig.add_axes([plot_l / W, BOTTOM / H, plot_w / W, (H - BOTTOM - TOP) / H])
    ax.set_xscale("log", base=2)
    ax.set_xlim(X0, X1)
    ax.set_ylim(y_end, TOP)
    ax.grid(False)
    ax.patch.set_visible(False)
    for side in ("left", "top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", which="both", left=False, labelleft=False)
    ticks = [0.5, 1, 2, 4, 8]
    ax.set_xticks(ticks)
    ax.set_xticks([], minor=True)
    ax.set_xticklabels(["0.5×", "1×", "2×", "4×", "8×"])
    ax.set_xlabel("Capacity / requirement (ratio)", labelpad=2.0)
    lab_tr = blended_transform_factory(fig.dpi_scale_trans, ax.transData)

    # Right column header only (marker types are direct-labeled on the data below — M7)
    y_key = 1.0 - 0.09 / H
    fig.text(x_rat / W, y_key, "Ratio", ha="right", va="center", fontsize=fs, color=C.SLATE)

    # Group dividers and in-axes (i)-(iv) labels (no external facet titles — F025)
    for yy in gap_y:
        ax.plot([M_L, W - M_R], [yy, yy], transform=lab_tr, color=C.HAIR, lw=C.LW["grid"], ls="-",
                clip_on=False, zorder=1)
    ref_lines = []
    for gi, g in enumerate(GROUPS):
        y0, y1 = block[g]
        y1_line = y_end if gi == len(GROUPS) - 1 else y1
        for t in (2, 4):
            ax.plot([t, t], [y0, y1_line], color=C.GRID, lw=C.LW["grid"], ls=(0, tk.GRID_DASH), zorder=0)
        ref_ln, = ax.plot([1, 1], [y0, y1_line], color=C.INK, lw=0.8, ls="-", zorder=2, solid_capstyle="butt",
                          gid=f"unity line ({g})")
        ref_lines.append(ref_ln)
        ax.text(x_grp, y0 + p * 0.5, f"({g})", transform=lab_tr, ha="left", va="center",
                fontsize=fs, fontweight="bold", color=C.SLATEDEEP)

    # Rows (NO grey connector crossing group iii — F025!)
    printed = []
    for r in rows:
        mk, ms, fc, ec, mew = MARK[r["kind"]]
        ax.text(x_lab, r["y"], r["label"], transform=lab_tr, ha="right", va="center", fontsize=fs, color=C.INK)
        ax.plot([r["ratio"]], [r["y"]], ls="none", marker=mk, ms=ms, mfc=fc, mec=ec, mew=mew, zorder=6, clip_on=False)
        ax.text(x_rat, r["y"], r["ratio_label"], transform=lab_tr, ha="right", va="center", fontsize=fs, color=C.INK)
        printed.append({"text": f"{r['cap']}/{r['req']} {r['unit']} ({r['ratio_label']})", "row": r["label"],
                        "group": r["group"], "provenance": r["provenance"], "anchor": r["anchor"]})

    # Direct series labels on the data (M7, M5) + A01 / arm-rule annotations
    leaders = []
    ko_texts = []

    def add_callout(text: str, xy: tuple[float, float], xytext: tuple[float, float], ha: str = "left",
                    color: str = C.INK, dot: bool = True):
        if dot:
            ax.plot([xy[0]], [xy[1]], ls="none", marker="o", ms=C.LW["dot"], mfc=C.INK, mec="none", mew=0.0,
                    zorder=8, clip_on=False)
        ann = ax.annotate(
            text, xy=xy, xytext=xytext, ha=ha, va="center", fontsize=fs, color=color, linespacing=1.15,
            arrowprops=dict(arrowstyle="-", color=C.SLATEDEEP, lw=C.LW["leader"], shrinkA=2.0, shrinkB=2.0),
            annotation_clip=False,
        )
        leaders.append(ann)
        ko_texts.append(ann)
        return ann

    a01 = rows[0]
    ko_texts.append(ax.annotate("tightest pass", xy=(a01["ratio"], a01["y"]), xytext=((half("csk") + 0.04) * 72, 0),
                                textcoords="offset points", ha="left", va="center", fontsize=fs, color=C.SLATEDEEP))
    arm = rows[1]
    ax.plot([ARM_RULE, ARM_RULE], [arm["y"] - 0.36 * p, arm["y"] + 0.36 * p], color=C.VERMILION, lw=0.9,
            ls=(0, (2.0, 1.5)), zorder=5, solid_capstyle="butt")
    add_callout("1.5× arm rule", (ARM_RULE, arm["y"] + 0.36 * p), (2.45, arm["y"] + 0.85 * p),
                ha="left", color=C.SLATEDEEP, dot=False)

    # Direct labels for the three marker series (replacing top legend row — M7, M5)
    csk_row = next(r for r in rows if r["label"] == "RS03 housings (L01, L03)")
    add_callout("ISO 10642 csk", (csk_row["ratio"], csk_row["y"]), (3.0, csk_row["y"]), ha="left", color=C.INK)
    sock_row = next(r for r in rows if r["label"] == "X02 + X11 → RS02, stall")
    add_callout("ISO 4762 socket", (sock_row["ratio"], sock_row["y"]), (2.7, sock_row["y"] + 0.55 * p),
                ha="left", color=C.INK)
    probe_row = next(r for r in rows if r["label"] == "L14 foot tab, static roll")
    iv0, iv1 = block["iv"]
    add_callout("Friction\nprobe", (probe_row["ratio"], probe_row["y"]), (0.45, iv0 + 1.05 * p),
                ha="left", color=C.INK)

    # Non-crossing cross-reference between (ii) RS00 stall and (iv) undowelled probe (no ampersand — m31)
    rs00_stall = next(r for r in rows if r["label"] == "RS00 output joints, stall")
    ko_texts.append(ax.annotate("8.10 N·m → (iv)", xy=(rs00_stall["ratio"], rs00_stall["y"]),
                                xytext=((half("socket") + 0.04) * 72, 0), textcoords="offset points",
                                ha="left", va="center", fontsize=fs, color=C.SLATEDEEP))
    ko_texts.append(ax.text(1.18, (iv0 + iv1) / 2, "Same 8.10 N·m capacity:\npasses stall in (ii), fails\ntorque limit and roll here.",
                            ha="left", va="center", fontsize=fs, color=C.SLATEDEEP, linespacing=1.15))

    lprobs = C.leader_clearance_problems(fig, leaders, forbidden_lines=ref_lines, pad_text_pt=1.5)
    if lprobs:
        raise C.FigureAuditError("; ".join(lprobs))

    # Knock out muted grid lines behind all direct labels (Opus M006)
    fig.canvas.draw()
    C.knockout(ko_texts, pad_pt=1.2)

    paths = C.save(fig, STEM, dpi=300)
    src = ROBOT_FILES + [
        C.paper_source(C.PAPER / "evidence" / "dossier.md", "capacity/requirement rows"),
        C.paper_source(C.PAPER / "sections" / "09_results.tex", "fig04 caption and undowelled RS00 probe"),
    ]
    side = C.base_sidecar(
        STEM, "data figure: dry clamp-bound friction/force margins (4.6 in, direct labels, no crossing connector)",
        W, H, 300, "fig04_friction_hold_margin.py", src, printed,
        notes=["Set at 4.6 in measure with direct inline series labels (no legend row), in-axes (i)-(iv) labels, "
               "1.5x arm rule, and non-crossing cross-reference from (ii) to (iv)."])
    C.write_sidecar(STEM, side)
    print("wrote", [C.rel(p) for p in paths])
    plt.close(fig)
    gc.collect()


if __name__ == "__main__":
    main()
