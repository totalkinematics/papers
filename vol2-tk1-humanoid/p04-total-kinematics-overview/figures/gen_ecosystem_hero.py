#!/usr/bin/env python3
"""Figure ecosystem_hero: the four robots in one digital render, directly labelled.

The image is the committed plate ``plates/tk1-ecosystem-hero.png`` (a perspective
digital render of the meshes the site publishes; not a photograph), shown pixel
for pixel at 600 dpi with only its empty top margin trimmed. Robot labels sit on
the plate's white floor under each robot; a strip below names the four
cross-repository interfaces. Every printed number comes from
``data/ecosystem_hero.json``.

Run from the paper folder:
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python3 -B figures/gen_ecosystem_hero.py
"""
from __future__ import annotations

import json
import math

from p04_common import HERE, P, PT, Canvas, Numbers, finish, text_size_in

import numpy as np  # noqa: E402  (p04_common pins the thread env first)
from PIL import Image  # noqa: E402

STEM = "ecosystem_hero"
PLATE = HERE / "plates" / "tk1-ecosystem-hero.png"
PLATE_JSON = HERE / "plates" / "tk1-ecosystem-hero.plate.json"
W = 6.5
CROP_IN = 0.40          # empty white margin trimmed from the top of the plate
WHITE = 250             # a plate pixel is floor when every channel is >= this
NAME_PT, ROW_PT = 8.0, 7.0
NAME_TO_ROW = 0.130     # baseline step from the bold name to the first row (in)
ROW_STEP = ROW_PT * 1.25 * PT
CELL_GAP, CELL_PAD = 0.08, 0.07
EDGE = 0.01             # keeps the cell outlines inside the page box


def main() -> None:
    N = Numbers(STEM)
    meta = json.loads(PLATE_JSON.read_text(encoding="utf-8"))
    out = meta["output"]
    dpi = int(out["dpi"])
    plate = np.asarray(Image.open(PLATE).convert("RGB"))
    if plate.shape != (out["height_px"], out["width_px"], 3) or out["width_in"] != W:
        raise AssertionError("plate does not match its plate.json output block")
    ink = (plate < WHITE).any(axis=2)
    ink_rows = np.flatnonzero(ink.any(axis=1))
    crop_px = int(round(CROP_IN * dpi))
    if ink_rows.min() - crop_px < 0.1 * dpi:
        raise AssertionError("trimming would bring a robot within 0.1 in of the top edge")
    shown = plate[crop_px:]
    shown_h = shown.shape[0] / dpi
    floor_top = (ink_rows.max() + 1) / dpi - CROP_IN   # first all-white row, from the top

    robots = meta["layout"]["robots"]
    labels = {
        "tk1": [(f"{N('tk1_dof')} humanoid", "slatedeep"),
                (f"{N('tk1_mass')} CAD mass", "slatedeep")],
        "hand1": [(f"{N('hand1_dof')} tendon hand", "slatedeep"),
                  (f"+ {N('hand1_passive')} joints", "slatedeep")],
        "glove1": [(f"{N('glove1_dof')} exoskeleton", "slatedeep"),
                   ("OpenRB-150 controller", "slatedeep"),
                   ("pale hand = wearer reference", "slate")],
        "dog1": [(f"{N('dog1_dof')} quadruped", "slatedeep"),
                 (f"{N('dog1_capstan')} rope capstans", "slatedeep"),
                 (f"{N('dog1_cad_mass')} CAD mass", "slatedeep")],
    }
    cells = [
        ("tk1 → KineBench · TK1Face", f"{N('kb_tasks')} · {N('mcp_tools')}"),
        ("glove1 → hand1 teleoperation",
         f"{N('teleop_angles')} → {N('teleop_dofs')} · {N('teleop_tests')} tests"),
        ("robotics-builds", f"{N('rb_builds')} · {N('rb_pytest')} pytest"),
        ("all four → totalkinematics.tech", f"{N('site_16bit')} quantized .bin.gz meshes"),
    ]

    # vertical plan in inches from the figure top
    cap = 0.727 * NAME_PT * PT                     # Inter cap height
    name_base = floor_top + 0.06 + cap
    max_rows = max(len(v) for v in labels.values())
    label_bottom = name_base + NAME_TO_ROW + (max_rows - 1) * ROW_STEP + 0.26 * ROW_PT * PT
    strip_top = label_bottom + 0.10
    cell_h = 0.075 + 0.727 * ROW_PT * PT + ROW_STEP + 0.26 * ROW_PT * PT + 0.065
    H = math.ceil((strip_top + cell_h + 0.02) * 100 - 1e-9) / 100.0

    cv = Canvas(W, H)
    fig = cv.fig
    ax_img = fig.add_axes([0.0, (H - shown_h) / H, 1.0, shown_h / H])
    ax_img.imshow(shown, interpolation="none", aspect="auto")
    ax_img.set_axis_off()
    ax_img.set_zorder(0)       # the plate sits under the labelling canvas
    cv.ax.set_zorder(1)
    y = lambda from_top: H - from_top  # noqa: E731

    label_texts = []
    for key, rows in labels.items():
        cx = float(robots[key]["centre_x_in"])
        label_texts.append(cv.text(cx, y(name_base), key, size=NAME_PT, weight="bold",
                                   ha="center"))
        base = name_base + NAME_TO_ROW
        for s, color in rows:
            label_texts.append(cv.text(cx, y(base), s, size=ROW_PT, color=P[color],
                                       ha="center"))
            base += ROW_STEP

    # interface strip: cells sized to their text, spare width shared equally
    need = [max(text_size_in(fig, t, ROW_PT, "bold")[0], text_size_in(fig, d, ROW_PT)[0])
            + 2 * CELL_PAD for t, d in cells]
    spare = W - 2 * EDGE - sum(need) - CELL_GAP * (len(cells) - 1)
    if spare < 0:
        raise AssertionError(f"interface strip is {-spare:.3f} in too wide")
    x = EDGE
    for i, ((title, detail), w) in enumerate(zip(cells, need)):
        w += spare / len(cells)
        name = f"cell{i}"
        cv.box(name, x, y(strip_top + cell_h), w, cell_h, fc=P["tint"], ec=P["hair"])
        t_base = strip_top + 0.075 + 0.727 * ROW_PT * PT
        cv.text(x + w / 2, y(t_base), title, size=ROW_PT, weight="bold", ha="center",
                container=name)
        cv.text(x + w / 2, y(t_base + ROW_STEP), detail, size=ROW_PT, color=P["slatedeep"],
                ha="center", container=name)
        x += w + CELL_GAP

    # labels must sit on plate floor: every plate pixel under a label is white
    old_dpi = fig.dpi
    fig.set_dpi(600)
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    for t in label_texts:
        bb = t.get_window_extent(r).transformed(fig.dpi_scale_trans.inverted())
        top_from_top, bot_from_top = H - bb.y1, H - bb.y0
        if bot_from_top <= 0 or top_from_top >= shown_h:
            continue
        r0 = max(0, int(math.floor(top_from_top * dpi)))
        r1 = min(shown.shape[0], int(math.ceil(bot_from_top * dpi)))
        c0, c1 = int(math.floor(bb.x0 * dpi)), int(math.ceil(bb.x1 * dpi))
        if shown[r0:r1, c0:c1].min() < WHITE:
            raise AssertionError(f"label {t.get_text()!r} overlaps plate ink")
    fig.set_dpi(old_dpi)

    finish(fig, STEM, N, canvas=cv, png_dpi=600)


if __name__ == "__main__":
    main()
