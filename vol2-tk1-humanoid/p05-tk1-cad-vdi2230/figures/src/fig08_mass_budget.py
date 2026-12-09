"""fig08: CAD mass by budget group against the 21.88 kg legged budget.

Reads only frozen inputs in figures/data/:
  * mass_table_744e8cc.csv  (tools/mass_table.csv at robot 744e8cc, 91 rows)
  * robot_facts_744e8cc.json (caps from spec/robot.py:446, module masses from assets/inertials.json)

The ten budget groups are recovered from the mass table's material/model column and
checked, to 0.05 g, against sections/03_mechanical_architecture.tex before drawing.
"""

from __future__ import annotations

import csv
import gc
import json
import re

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

import _common as C
from _common import tk

STEM = "fig08_mass_budget"
W, H = 4.6, 2.45

GROUP_LABEL = {
    "leg_actuators": "Leg actuators",
    "structure": "Structure",
    "arm_actuators": "Arm actuators",
    "electronics": "Electronics",
    "battery": "Battery",
    "fasteners": "Fasteners",
    "grippers": "Grippers",
    "head": "Head",
    "phone": "Phone",
    "hardware": "Hardware",
}
# CAD masses cross-checked against sections/03_mechanical_architecture.tex (91-row mass_table.csv sums)
PAPER_CAD_KG = {
    "leg_actuators": 8.0220, "structure": 5.8698, "arm_actuators": 3.1080, "electronics": 1.6435,
    "battery": 1.4900, "fasteners": 0.7924, "grippers": 0.2700, "head": 0.2120, "phone": 0.1990,
    "hardware": 0.1678,
}
LEG_ACT = {"RS03 hip roll", "RS03 hip pitch", "RS03 knee", "RS06 ankle pitch", "RS00 ankle roll",
           "RS02 left hip yaw", "RS02 right hip yaw"}


def classify(item: str, model: str) -> str:
    if item.startswith("fasteners"):
        return "fasteners"
    if "structure reserve" in item:
        return "structure_reserve"
    if model.startswith("RobStride RS") or model.startswith("RobStride EL"):
        return "leg_actuators" if item in LEG_ACT else "arm_actuators"
    if "LiPo" in model:
        return "battery"
    if model.startswith("SO-101"):
        return "grippers"
    if model.startswith("Feetech STS3215") or model.startswith("Intel RealSense") or model.startswith("ELP-"):
        return "head"
    if model.startswith("Apple iPhone"):
        return "phone"
    if "ball bearing" in model or "flanged ball" in model or model.startswith("Aluminum standoff"):
        return "hardware"
    if re.match(r"^[A-Z]\d\d ", item):           # a generated part, e.g. "L01 Hip yaw bracket [...]"
        return "structure_part"
    return "electronics"


def main() -> None:
    C.setup()
    facts = json.loads((C.DATA / "robot_facts_744e8cc.json").read_text())
    caps = facts["facts"]["mass_budget"]["caps_kg"]
    target = facts["facts"]["mass_budget"]["target_kg"]
    modules = facts["facts"]["inertials"]["modules_kg"]
    with open(C.DATA / "mass_table_744e8cc.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 91, len(rows)
    weighed = sum(1 for r in rows if r["weighed_g"].strip())

    grams: dict[str, float] = {}
    for r in rows:
        g = classify(r["item"], r["material_or_model"])
        grams[g] = grams.get(g, 0.0) + int(r["qty"]) * float(r["cad_g_each"])
    reserve_g = grams.pop("structure_reserve")
    part_g = grams.pop("structure_part")
    grams["structure"] = part_g + reserve_g
    cad = {k: v / 1000.0 for k, v in grams.items()}
    total = sum(cad.values())
    for k, v in PAPER_CAD_KG.items():
        assert abs(cad[k] - v) < 5e-5, (k, cad[k], v)
    assert abs(total - 21.7745) < 5e-5, total
    assert abs(reserve_g - 450.0) < 1e-6 and abs(part_g - 5419.8) < 0.05
    assert abs(sum(caps.values()) - target) < 1e-9
    over = [k for k in cad if cad[k] > caps[k]]
    assert not over, over

    order = sorted(caps, key=lambda k: -caps[k])          # rows sorted by cap
    n = len(order)

    fig = plt.figure(figsize=(W, H), layout="none")
    lab_r = 0.98                    # right edge of the group labels (in)
    ax_l, ax_r = 1.06, 2.46         # bar area (in)
    col_x = {"cad": 2.98, "cap": 3.42, "pct": 4.02, "head": 4.54}   # right edges of the value columns (in)
    top, bot = 2.22, 0.36           # rows span (in from the bottom; bottom prose notes moved to caption — m22)
    ax = fig.add_axes([ax_l / W, bot / H, (ax_r - ax_l) / W, (top - bot) / H])
    ax.set_xlim(0, 8.6)
    ax.set_ylim(n + 0.62, -0.55)                       # one extra row below the bars for the total
    ax.grid(False)
    for s in ("left", "top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_bounds(0, 8)
    ax.set_yticks([])
    ax.set_xticks([0, 2, 4, 6, 8])
    ax.set_xlabel("Mass (kg)", labelpad=2.0)
    for x in (2, 4, 6, 8):
        ax.plot([x, x], [-0.5, n - 0.5], color=C.GRID, lw=C.LW["grid"], ls=(0, tk.GRID_DASH), zorder=0)

    bar_fill = C.tone("neutral", 3)        # #AEB1B6
    reserve_fill = C.tone("neutral", 1)    # #E3E5EB
    hgt = 0.62
    bar_patches = {}
    for i, k in enumerate(order):
        if k == "structure":
            p_main = ax.barh(i, part_g / 1000.0, height=hgt, color=bar_fill, lw=0, zorder=2)[0]
            p_res = ax.barh(i, reserve_g / 1000.0, left=part_g / 1000.0, height=hgt, color=reserve_fill,
                            edgecolor=C.SLATE, lw=C.LW["leader"], hatch="//////", zorder=2)[0]
            bar_patches[k] = p_main
            bar_patches["reserve"] = p_res
        else:
            p_main = ax.barh(i, cad[k], height=hgt, color=bar_fill, lw=0, zorder=2)[0]
            bar_patches[k] = p_main
        ax.plot([caps[k], caps[k]], [i - 0.46, i + 0.46], color=C.VERMILION, lw=1.2, ls="-",
                solid_capstyle="butt", zorder=4)

    to_fig = fig.transFigure.inverted()

    def yfig(i: float) -> float:
        return to_fig.transform(ax.transData.transform((0, i)))[1]

    y_rule = yfig(n - 0.5 + 0.14)
    fig.add_artist(Line2D([0.06 / W, 4.56 / W], [y_rule, y_rule], transform=fig.transFigure,
                          color=C.HAIR, lw=C.LW["leader"]))

    fs = C.FS["tick"]
    printed = []
    for i, k in enumerate(order):
        y = yfig(i)
        fig.text(lab_r / W, y, GROUP_LABEL[k], ha="right", va="center", fontsize=C.FS["label"], color=C.INK)
        pct = 100.0 * cad[k] / caps[k]
        pct_s = f"{pct:.3f}{C.THIN}%"
        margin_g = 1000.0 * (caps[k] - cad[k])
        vals = {"cad": f"{cad[k]:.4f}", "cap": f"{caps[k]:.2f}", "pct": pct_s, "head": f"{margin_g:.1f}"}
        for c, s in vals.items():
            fig.text(col_x[c] / W, y, s, ha="right", va="center", fontsize=fs,
                     color=C.INK if c in ("cad", "head") else C.SLATEDEEP)
        printed.append({"group": k, "cad_kg": vals["cad"], "cap_kg": vals["cap"], "of_cap": pct_s,
                        "margin_g": vals["head"], "provenance": "committed-code",
                        "anchor": "tools/mass_table.csv (grouped); spec/robot.py:446; "
                                  "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/sections/03_mechanical_architecture.tex:72-81"})
    yt = yfig(n + 0.16)
    fig.text(lab_r / W, yt, "Total, legged", ha="right", va="center", fontsize=C.FS["label"], color=C.INK,
             fontweight="bold")
    tot_pct = 100.0 * total / target
    tot_vals = {"cad": f"{total:.4f}", "cap": f"{target:.2f}", "pct": f"{tot_pct:.3f}{C.THIN}%",
                "head": f"{1000.0 * (target - total):.1f}"}
    for c, s in tot_vals.items():
        fig.text(col_x[c] / W, yt, s, ha="right", va="center", fontsize=fs, color=C.INK, fontweight="bold")
    printed.append({"group": "total", "cad_kg": tot_vals["cad"], "cap_kg": tot_vals["cap"],
                    "of_cap": tot_vals["pct"], "margin_g": tot_vals["head"], "provenance": "committed-code",
                    "anchor": "tools/mass_table.csv; spec/robot.py:446 (TARGET_MASS_KG); "
                              "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/sections/03_mechanical_architecture.tex:83"})

    # Column headers only at right (series are direct-labeled on the bars — M7; bottom notes moved to caption — m22)
    yh_in = top + 0.14
    yh = yh_in / H
    for c, s in {"cad": "CAD (kg)", "cap": "Cap (kg)", "pct": "Of cap", "head": "Margin (g)"}.items():
        fig.text(col_x[c] / W, yh, s, ha="right", va="center", fontsize=fs, color=C.SLATE)

    # Direct bar/tick labels placed in the open lower-right area of the bar axes (x = 2.6..8.4, rows 2..8)
    leaders = []
    skip_map = {}

    def direct_bar_label(text: str, xy: tuple[float, float], xytext: tuple[float, float], ha: str = "left",
                         skip_keys: tuple[str, ...] = (), relpos: tuple[float, float] = (0.5, 0.5)) -> None:
        ax.plot([xy[0]], [xy[1]], ls="none", marker="o", ms=C.LW["dot"], mfc=C.INK, mec="none", mew=0.0,
                zorder=8, clip_on=False)
        ann = ax.annotate(
            text, xy=xy, xytext=xytext, ha=ha, va="center", fontsize=fs, color=C.INK, linespacing=1.15,
            arrowprops=dict(arrowstyle="-", color=C.SLATEDEEP, lw=C.LW["leader"], shrinkA=2.0, shrinkB=1.5,
                            relpos=relpos),
            annotation_clip=False,
        )
        leaders.append(ann)
        skip_map[id(ann)] = [id(bar_patches[sk]) for sk in skip_keys if sk in bar_patches]

    direct_bar_label("Structure\nreserve", (part_g / 1000.0 + reserve_g / 2000.0, 1.31), (8.4, 2.5), ha="right",
                     skip_keys=("reserve", "structure"), relpos=(0.2, 1.0))
    direct_bar_label("Budget cap", (caps["arm_actuators"], 2.46), (4.4, 4.9), ha="left",
                     skip_keys=("arm_actuators",), relpos=(0.0, 0.8))
    direct_bar_label("CAD mass", (cad["battery"] * 0.65, 4.31), (2.7, 7.4), ha="left",
                     skip_keys=("battery",), relpos=(0.0, 0.8))

    lprobs = C.leader_clearance_problems(fig, leaders, patches=list(bar_patches.values()),
                                         pad_text_pt=1.5, pad_patch_pt=0.8, skip_patch_map=skip_map)
    if lprobs:
        raise C.FigureAuditError("; ".join(lprobs))

    # Knock out muted grid lines behind direct bar/cap labels (Opus M006)
    fig.canvas.draw()
    C.knockout(leaders, pad_pt=1.2)

    paths = C.save(fig, STEM, dpi=300)
    printed += [
        {"text": "CAD mass / Structure reserve / Budget cap (direct labels)", "provenance": "committed-code",
         "anchor": "tools/mass_table.csv; spec/robot.py:446"},
    ]
    src_sha = {s["path"]: s["sha256"] for s in facts["sources"]}
    src = [
        {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "tools/mass_table.csv",
         "sha256": facts["files"]["mass_table_744e8cc.csv"]["sha256"], "role": "per-row CAD mass (frozen copy)"},
        {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "spec/robot.py", "sha256": src_sha["spec/robot.py"],
         "role": "mass budget caps and TARGET_MASS_KG (through robot_facts)"},
        {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "assets/inertials.json",
         "sha256": src_sha["assets/inertials.json"], "role": "module masses (through robot_facts)"},
        C.paper_source(C.DATA / "mass_table_744e8cc.csv", "frozen input"),
        C.paper_source(C.DATA / "robot_facts_744e8cc.json", "frozen input"),
        C.paper_source(C.PAPER / "sections" / "03_mechanical_architecture.tex", "cross-check of every group value"),
    ]
    side = C.base_sidecar(
        STEM, "data figure: bar table", W, H, 300, "fig08_mass_budget.py", src, printed,
        notes=[
            "Groups are recovered from the mass table's material/model column and asserted equal (to 0.05 g) to "
            "the group totals reported in sections/03_mechanical_architecture.tex before drawing; no plotted value is typed in by hand.",
            "Rows are sorted by cap, largest first. No group exceeds its cap, so no 'over' marking is drawn.",
            "Each cap is a short solid vermilion tick across its own row (a dashed line would break up at "
            "this length); the long cap lines in the strip-margin and torque-window figures are dashed.",
            "Margin (g) = cap minus CAD, printed in grams (for example +0.0080 kg = 8.0 g).",
            "The 21.7734 kg inertials total differs from the 21.7745 kg CSV total by per-row 0.1 g rounding "
            "(sections/03_mechanical_architecture.tex); the figure prints the CSV total because the bars are CSV sums.",
        ])
    C.write_sidecar(STEM, side)
    print("wrote", [C.rel(p) for p in paths])
    for k in order:
        print(f"{k:14s} cad {cad[k]:.4f} cap {caps[k]:.2f}")
    print("total", round(total, 4), "weighed", weighed)
    plt.close(fig)
    gc.collect()


if __name__ == "__main__":
    main()
