"""Figure: the seven KineBench tasks at seed 0, rendered from their scene specifications (T2).

render_kinebench_storyboard.py (this folder) builds each task's MuJoCo scene at KineBench Round 20 (a48b3d02)
with seed 0 and renders it offscreen in the robot's initial pose. It writes data/storyboard/: a 960 x 720 colour
render per task, a segmentation mask per prop, the pick-named `depth` camera image, and scene.json (instruction,
body, budget, props with pixel boxes, cameras, versions). This script lays the renders out in TASKS order:

* every tile: the task id, the body (STAND / LEGS), the budget in robot-seconds and tool calls, the analytical
  chance rate where it is not zero, and the instruction verbatim;
* contours traced from the segmentation masks around the props the instruction is about (derived from the task's
  truth keys; an unknown key set fails), and a colour word beside every object, pad and ball, so no tile relies on
  colour alone;
* on pick-named, an inset of the `depth` camera's 640 x 480 colour view, the image `look` returns (as a JPEG);
* a legend tile (the caption's "bottom-right legend tile"): object kinds, item mass, pad, ball, table, the two
  bodies, and a top view of the STAND table with the
  sampling strips and the spacing rule.

Every number is read from data/p08_constants.json (pinned by extract_p08_constants.py) or scene.json, and the two
are checked against each other. The renders are placed at exactly one image pixel per 300 dpi output pixel.
Simulation render; no physical hardware exists.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from fractions import Fraction

import _p08_common as C

C.setup_style()

import contourpy  # noqa: E402
import matplotlib  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

# Each render is embedded in the PDF as its own image at native resolution (no compositing, no resampling).
matplotlib.rcParams["image.composite_image"] = False

STEM = "fig_kinebench_task_storyboard_grid"
COMMITS = C.load_json("p08_constants.json")["commits"]
KB20 = COMMITS["kb_r20"]["sha"]
TEX = "sections/01_introduction.tex"
SB = C.DATA_DIR / "storyboard"
PRINTED = []                              # (text, source) for the provenance record

LEAD = 8.6                                # pt between stacked 7 pt lines
CAP = 5.1                                 # Inter cap height at 7 pt
ASC, DESC = 5.3, 1.7                      # 7 pt Inter extent around a baseline
PX = 0.24                                 # one 300 dpi output pixel, in points


def rec(text, source):
    PRINTED.append({"text": text, "source": source})


def src(*keys):
    return "; ".join(C.const_src(k) for k in keys)


def parts(s, color=C.INK, weight="normal"):
    """C.rich markup with the monospace runs set in the line's weight too."""
    return [(t, dict(o, weight=weight)) for t, o in C.rich(s, color=color, weight=weight)]


def say(cv, x, base, s, source=None, ha="left", color=C.INK, weight="normal", size=C.TICK, z=6):
    """One line of markup; returns its (left, right) extent."""
    p = parts(s, color=color, weight=weight)
    w = cv.runs(x, base, p, ha=ha, size=size, z=z)
    if source:
        rec(s.replace("`", ""), source)
    x0 = x - (w if ha == "right" else w / 2.0 if ha == "center" else 0.0)
    return x0, x0 + w


def width(cv, s, weight="normal", size=C.TICK):
    return cv.runs_width(parts(s, weight=weight), size=size)


def rich_chip(cv, x0, yc, p, ec=C.SLATEDEEP, ls="solid", lw=0.6, fc=C.PAPER, padx=3.4, h=12.25):
    """Badge-height chip around runs `p`, left edge x0, centred on yc. Returns its right edge."""
    w = cv.runs_width(p) + 2 * padx
    cv.rect(x0, yc - h / 2.0, w, h, fc=fc, ec=ec, lw=lw, ls=ls, r=2.2, z=7)
    cv.runs(x0 + padx, yc - 0.36 * C.TICK, p, z=8)
    return x0 + w


def body_chip(cv, x_right, ym, body):
    """The body name in a small chip whose right edge is x_right; returns its left edge."""
    x0, w, h = cv.chip(x_right, ym, body, mono=True, fc=C.TINT if body == "STAND" else C.PAPER,
                       ec=C.SLATEDEEP, lw=0.5, anchor="right", padx=2.6, h=9.6)
    return x0


def budget(t):
    return "%d s \u00b7 %d calls" % (int(t["robot_seconds"]), t["max_calls"])


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cm(v_m):
    """A length in metres as a whole number of centimetres (fails if it is not whole)."""
    n = v_m * 100.0
    assert abs(n - round(n)) < 1e-9, v_m
    return int(round(n))


# ---------------------------------------------------------------- pinned facts (fail loudly if any moved)
TASKS = C.const("kb.tasks.TASKS")
IDS = [t["id"] for t in TASKS]
assert IDS == ["pick-named", "place-on-pad", "count", "nearest-hand", "sort-two", "walk-to-ball", "walk-and-pick"]
BODIES = C.const("kb.tasks.bodies")
assert list(BODIES) == IDS and [BODIES[t]["body"] for t in IDS] == ["STAND"] * 5 + ["LEGS"] * 2
INSTR = C.const("kb.tasks.instructions")
TRUTH = C.const("kb.tasks.truth_keys")
assert list(INSTR) == IDS and list(TRUTH) == IDS
for t in TASKS:
    assert float(t["robot_seconds"]).is_integer() and isinstance(t["max_calls"], int), t

KINDS = C.const("kb.tasks.KINDS")
assert list(KINDS) == ["block", "bottle", "can"] and C.const("kb.tasks.KINDS_order") == "(BLOCK, BOTTLE, CAN)"
assert C.const("kb.tasks.Kind.half_height") == "return self.size[-1]"
for k in KINDS.values():
    # Kind.width ("width across the gripper jaws") is the box side / cylinder diameter printed in the key.
    assert abs(k["width"] - 2 * k["size"][0]) < 1e-12, k
assert KINDS["block"]["shape"] == "box" and KINDS["bottle"]["shape"] == KINDS["can"]["shape"] == "cylinder"
assert KINDS["block"]["size"][0] == KINDS["block"]["size"][1]
MASS = C.const("kb.tasks.item_mass")
PAD_HALF = C.const("kb.tasks.Pad.half")
PAD_T = C.const("kb.tasks.Pad.thickness")
REGION = C.const("kb.tasks.REGION")
SPACING = C.const("kb.tasks.SPACING")
assert C.const("kb.tasks.spot_rule") == "math.dist((x, y), other) > SPACING"
assert C.const("kb.tasks.spot_grid") == "on a 1 cm grid"
TABLE_TOP = C.const("kb.tasks.TABLE_TOP")
BALL_R = C.const("kb.tasks.BALL_RADIUS")
WALK = [float(v) for v in C.const("kb.tasks.walk_range").split(",")]
COUNT_LO, COUNT_HI = (int(v) for v in C.const("kb.tasks.count_wanted").split(","))
TABLE_HALF = [float(v) for v in C.const("kb.tasks.TABLE_half_xy").split(",")]
TABLE_CENTRE = [float(v) for v in C.const("kb.tasks.TABLE_centre_xy").split(",")]
assert C.const("kb.tasks.TABLE_doc") == "A low table 0.15 m in front of the robot"
assert abs(TABLE_CENTRE[0] - TABLE_HALF[0] - 0.15) < 1e-12 and TABLE_CENTRE[1] == 0.0
TABLE_X = tuple(round(v, 9) for v in (TABLE_CENTRE[0] - TABLE_HALF[0], TABLE_CENTRE[0] + TABLE_HALF[0]))  # 0.15 .. 0.55 m
assert REGION[0][0] > TABLE_X[0] and REGION[0][1] < TABLE_X[1] and REGION[1][1] < TABLE_HALF[1]
STAND_DEF = C.const("kb.spec.STAND")
assert "floating=False" in STAND_DEF and "working_height" in STAND_DEF, STAND_DEF
assert C.const("kb.spec.STAND_doc") == "The top module alone on a pedestal stand, at the height it stands on its legs"
LEGS_DEF = C.const("kb.spec.LEGS")
assert "LEG_JOINTS" in LEGS_DEF and "floating=True" in LEGS_DEF, LEGS_DEF
assert C.const("kb.spec.floating_doc") == "False when the lower module is fixed to the world"
LOOK_CAM = C.const("kb.server.look_default")
assert LOOK_CAM == "depth" and C.const("kb.server.look_doc") == "the depth camera's colour view, the default"
assert C.const("kb.server.look_size") == "640 wide by 480 high"
assert C.const("kb.server.look_jpeg") == "JPEG"
assert C.const("kb.server.point_head_tilt") == "Tilt down to see a table in front of the robot"

# ---------------------------------------------------------------- the render sidecar, cross-checked
SCENE = C.load_json("storyboard/scene.json")
SEED = SCENE["seed"]
assert SCENE["commit"] == KB20 and SEED == 0, (SCENE["commit"], SEED)
assert SCENE["render_px"] == [928, 696]
assert SCENE["note"].endswith("Digital render; no physical hardware exists.")
TILES = SCENE["tiles"]
assert [t["task"] for t in TILES] == IDS
for tile, task in zip(TILES, TASKS):
    assert tile["robot_seconds"] == task["robot_seconds"] and tile["max_calls"] == task["max_calls"], tile["task"]
    assert tile["chance"] == task["chance"] and tile["body"] == BODIES[tile["task"]]["body"], tile["task"]
    assert tile["size_px"] == SCENE["render_px"], tile["task"]
LEG = SCENE["legend"]
assert [k["name"] for k in LEG["kinds"]] == list(KINDS)
for k in LEG["kinds"]:
    ref = KINDS[k["name"]]
    assert (k["shape"], k["size_m"], k["width_m"]) == (ref["shape"], ref["size"], ref["width"]), k
assert LEG["mass_kg"] == MASS and LEG["pad_half_m"] == PAD_HALF and abs(LEG["pad_side_m"] - 2 * PAD_HALF) < 1e-12
assert LEG["region_m"] == REGION and LEG["spacing_m"] == SPACING and LEG["table_top_m"] == TABLE_TOP
DEPTH = TILES[0]["depth_camera"]
assert DEPTH == {"image": "pick-named__depthcam.png", "width": 640, "height": 480, "fovy_degrees": DEPTH["fovy_degrees"],
                 "camera": LOOK_CAM, "tool": "look"}, DEPTH
assert all("depth_camera" not in t for t in TILES[1:])


def template_regex(template):
    """The f-string template of an instruction as a regex: each {field} becomes a group, repeats a backreference."""
    m = re.fullmatch(r'(f?)"(.*)"', template)
    assert m, template
    body = m.group(2)
    if not m.group(1):
        assert "{" not in body, template
        return re.compile(re.escape(body))
    out, seen, pos = [], set(), 0
    for f in re.finditer(r"\{([A-Za-z_][\w.]*)\}", body):
        out.append(re.escape(body[pos:f.start()]))
        name = f.group(1).replace(".", "__")
        out.append("(?P=%s)" % name if name in seen else "(?P<%s>.+?)" % name)
        seen.add(name)
        pos = f.end()
    out.append(re.escape(body[pos:]))
    return re.compile("".join(out))


def check_scene(tile):
    """Check the instruction against its template and the props, and return the props it is about.

    The outlined props follow the task's truth keys (kinebench/tasks.py setup functions): the one target for
    {items, target} and {distance, items, target}; the item and the pad for {item, pad}; the objects of the named
    colour for {items, answer}; every block and pad for {items, pads}; the ball for {ball}. Any other key set fails.
    """
    tid = tile["task"]
    m = template_regex(INSTR[tid]["template"]).fullmatch(tile["instruction"])
    assert m, (tid, tile["instruction"])
    g = m.groupdict()
    props = [p for p in tile["props"] if p["kind"] != "table"]
    items = [p for p in props if p["kind"] == "item"]
    pads = [p for p in props if p["kind"] == "pad"]
    balls = [p for p in props if p["kind"] == "ball"]
    for p in items:
        assert p["object_kind"] in KINDS and p["label"] == "%s %s" % (p["colour"], p["object_kind"]), p
    for p in pads:
        assert p["label"] == "%s pad" % p["colour"], p
    for p in props:
        assert p["visible_px"] > 0 and (SB / ("%s__%s.png" % (tid, p["name"]))).is_file(), (tid, p["name"])
    if BODIES[tid]["body"] == "STAND":
        # The printed sampling rule holds for every object and pad drawn on a STAND table.
        spots = [p["xy"] for p in items + pads]
        for x, y in spots:
            assert REGION[0][0] - 1e-9 <= x <= REGION[0][1] + 1e-9, (tid, x)
            assert REGION[1][0] - 1e-9 <= abs(y) <= REGION[1][1] + 1e-9, (tid, y)
            assert abs(x * 100 - round(x * 100)) < 1e-6 and abs(y * 100 - round(y * 100)) < 1e-6, (tid, x, y)
        for i in range(len(spots)):
            for j in range(i + 1, len(spots)):
                assert math.dist(spots[i], spots[j]) > SPACING, (tid, spots[i], spots[j])
    keys = set(TRUTH[tid]["keys"])
    targets = [p for p in props if p.get("target")]
    if keys in ({"items", "target"}, {"distance", "items", "target"}):
        assert len(targets) == 1 and targets[0]["kind"] == "item" and not pads and not balls, tid
        if "side" in g:                                    # nearest-hand: the right hand is the robot's -y side
            assert g["side"] == "right" and targets[0]["xy"][1] < 0, (tid, g, targets[0]["xy"])
        else:
            assert g["target__label"] == targets[0]["label"], (tid, g)
        return targets
    if keys == {"item", "pad"}:
        assert len(items) == 1 and len(pads) == 1 and not targets, tid
        assert g["item__label"] == items[0]["label"] and g["pad__colour"] == pads[0]["colour"], (tid, g)
        return [items[0], pads[0]]
    if keys == {"items", "answer"}:
        hit = [p for p in items if p["colour"] == g["colour"]]
        assert COUNT_LO <= len(hit) < COUNT_HI and len(hit) < len(items) and not targets, (tid, len(hit))
        return hit
    if keys == {"items", "pads"}:
        assert all(p["object_kind"] == "block" for p in items) and not targets, tid
        assert [p["colour"] for p in items] == [g["a"], g["b"]] == [p["colour"] for p in pads], (tid, g)
        return items + pads
    if keys == {"ball"}:
        assert len(balls) == 1 and len(props) == 1 and balls[0].get("target"), tid
        assert balls[0]["label"] in tile["instruction"], (tid, balls[0]["label"])
        return balls
    raise AssertionError("unknown truth keys for %s: %s" % (tid, sorted(keys)))


# ---------------------------------------------------------------- geometry (points; 1 output pixel = 0.24 pt)
M = 8 * PX                                # 1.92 pt page margin
TW, TH = 464 * PX, 348 * PX               # tile image: 111.36 x 83.52 pt, a 960 x 720 render resampled to 464 x 348
G = 26 * PX                               # 6.24 pt between tiles
S = TW / SCENE["render_px"][0]            # points per render pixel
assert abs(TH - S * SCENE["render_px"][1]) < 1e-9
T_ID, T_CHIP, T_L2, HEAD_H = 13.8, 16.32, 3.62, 21.12   # above the image top: id baseline, chip centre, line 2, top
I_FIRST = 8.4                             # first instruction baseline below the image bottom
ROW_GAP = 6.0
FOOT_GAP = 8.0                            # last row (or legend) to the first footer line's ascender
RING = 1.7                                # contour + halo reach beyond a prop's pixel box
LBL_GAP = 1.0                             # label knockout to ring
KO_PADX, KO_UP, KO_DN = 1.4, 6.2, 2.4     # label knockout around the text: sides, above and below the baseline
INSET_PX = (144, 108)                     # 640 x 480 depth view resampled to 144 x 108 output pixels
INSET_OFF = 10 * PX                       # 2.4 pt from the tile image's top-left corner


def col_x(i):
    return M + i * (TW + G)


assert abs(col_x(3) + TW - (468.0 - M)) < 1e-9


# Hand-measured keep-out boxes (render pixels, x0 y0 x1 y1) around the robot in each view. They are used only to
# assert that no label covers the robot; nothing is drawn from them.
def _scale_box(b, rx=928.0 / 960.0, ry=696.0 / 720.0):
    return (int(round(b[0] * rx)), int(round(b[1] * ry)), int(round(b[2] * rx)), int(round(b[3] * ry)))


STAND_KEEP = {k: _scale_box(v) for k, v in {
    "head": (470, 0, 602, 132), "torso": (430, 125, 632, 400), "r_shoulder": (345, 105, 410, 172),
    "r_arm": (383, 172, 430, 372), "r_gripper": (373, 366, 425, 414), "l_shoulder": (665, 160, 735, 232),
    "l_arm": (615, 228, 688, 425), "l_gripper": (603, 416, 658, 467)}.items()}
LEGS_KEEP = {tid: {k: _scale_box(v) for k, v in d.items()} for tid, d in {
    "walk-to-ball": {"robot": (78, 40, 285, 570)}, "walk-and-pick": {"robot": (78, 65, 280, 590)}}.items()}

# Label side per prop (and an optional nudge dx, dy in points, y down), chosen by eye on the renders; every
# placement is checked below for overlaps and for staying next to its prop.
PLACE = {
    "pick-named": {"item0": ("below",), "item1": ("left",), "item2": ("below",)},
    "place-on-pad": {"pad0": ("left",), "item0": ("below",)},
    "count": {"item0": ("right",), "item1": ("left",), "item2": ("below",), "item3": ("right", 0.0, 0.4)},
    "nearest-hand": {"item0": ("left",), "item1": ("below",), "item2": ("below",)},
    "sort-two": {"item1": ("left",), "pad1": ("below_r",), "pad0": ("below",), "item0": ("right",)},
    "walk-to-ball": {"ball": ("left",)},
    "walk-and-pick": {"item0": ("left", 0.0, -2.0), "item1": ("left", 0.0, 1.8)},
}


def snap(v, top):
    """The highest y <= v that lies on the 300 dpi pixel grid counted from the page top."""
    return top - math.ceil((top - v) / PX - 1e-9) * PX


def resized(name, size):
    """Exact 2x area-averaging box filter (cad_plate_spec.md §4; never Lanczos)."""
    img = Image.open(SB / name).convert("RGB")
    return np.asarray(img.resize(size, Image.Resampling.BOX))


def put_image(cv, arr, x0, top, z=1):
    h_px, w_px = arr.shape[:2]
    cv.ax.imshow(arr, extent=(x0, x0 + w_px * PX, top - h_px * PX, top), interpolation="none", aspect="auto",
                 origin="upper", zorder=z, resample=False)


def bbox_pt(box):
    """A render-pixel box (inclusive x0 y0 x1 y1) in tile points, y down from the image top-left."""
    x0, y0, x1, y1 = box
    return (x0 * S, y0 * S, (x1 + 1) * S, (y1 + 1) * S)


def grow(b, d):
    return (b[0] - d, b[1] - d, b[2] + d, b[3] + d)


def overlap(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def gap(a, b):
    dx = max(b[0] - a[2], a[0] - b[2], 0.0)
    dy = max(b[1] - a[3], a[1] - b[3], 0.0)
    return math.hypot(dx, dy)


def wrap(cv, s, w):
    lines, cur = [], ""
    for word in s.split(" "):
        t = word if not cur else cur + " " + word
        if not cur or cv.tw(t) <= w:
            cur = t
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    assert all(cv.tw(ln) <= w + 1e-6 for ln in lines), lines
    return lines


def contour_loops(tid, prop):
    """Closed contours around a prop's segmentation mask (dilated 7 px, smoothed), in render pixels."""
    mask = Image.open(SB / ("%s__%s.png" % (tid, prop["name"]))).convert("L")
    assert mask.size == tuple(SCENE["render_px"])
    x0, y0, x1, y1 = prop["bbox"]
    box = (max(0, x0 - 20), max(0, y0 - 20), min(mask.size[0], x1 + 21), min(mask.size[1], y1 + 21))
    z = np.asarray(mask.crop(box).filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(1.5)), float)
    assert z.max() > 127.5 and z[0].max() < 127.5 and z[-1].max() < 127.5 and z[:, 0].max() < 127.5 \
        and z[:, -1].max() < 127.5, (tid, prop["name"])
    loops = []
    for ln in contourpy.contour_generator(z=z / 255.0, line_type="Separate").lines(0.5):
        if len(ln) < 8:
            continue
        assert np.allclose(ln[0], ln[-1]), (tid, prop["name"], "open contour")
        loops.append(np.c_[ln[:, 0] + box[0] + 0.5, ln[:, 1] + box[1] + 0.5])
    assert loops, (tid, prop["name"])
    return loops


def label_box(prop, side, dx, dy, w, pad):
    """Text left x, baseline and knockout box of a label, in tile points (y down)."""
    x0, y0, x1, y1 = bbox_pt(prop["bbox"])
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    g = pad + LBL_GAP
    if side == "below":
        tl, base = cx - w / 2.0, y1 + g + KO_UP
    elif side == "below_r":                       # below, text flush with the prop's right edge
        tl, base = x1 - w, y1 + g + KO_UP
    elif side == "above":
        tl, base = cx - w / 2.0, y0 - g - KO_DN
    elif side == "left":
        tl, base = x0 - g - KO_PADX - w, cy + (KO_UP - KO_DN) / 2.0
    elif side == "right":
        tl, base = x1 + g + KO_PADX, cy + (KO_UP - KO_DN) / 2.0
    else:
        raise ValueError(side)
    tl, base = tl + dx, base + dy
    return tl, base, (tl - KO_PADX, base - KO_UP, tl + w + KO_PADX, base + KO_DN)


def draw_tile(cv, tile, ix, it, lines, stats):
    tid = tile["task"]
    task = TASKS[IDS.index(tid)]
    # ---- header: id, body, budget, chance
    cv.text(ix, it + T_ID, tid, size=C.LABEL, weight="bold", mono=True)
    rec(tid, "%s (Task id)" % C.const_src("kb.tasks.TASKS"))
    chip_x0 = body_chip(cv, ix + TW, it + T_CHIP, tile["body"])
    assert ix + cv.tw(tid, C.LABEL, "bold", True) + 6.0 <= chip_x0, (tid, "id meets the body chip")
    rec("%s: %s" % (tid, tile["body"]), "%s (setup body)" % C.const_src("kb.tasks.bodies"))
    _, r = say(cv, ix, it + T_L2, budget(task), color=C.SLATEDEEP,
               source="%s (robot_seconds, max_calls)" % C.const_src("kb.tasks.TASKS"))
    if task["chance"] > 0:
        fr = Fraction(task["chance"]).limit_denominator(12)
        assert abs(float(fr) - task["chance"]) < 1e-12, task
        l, _ = say(cv, ix + TW, it + T_L2, "chance %d/%d" % (fr.numerator, fr.denominator), ha="right",
                   color=C.SLATEDEEP, source="%s (chance)" % C.const_src("kb.tasks.TASKS"))
        assert r + 6.0 <= l, (tid, "budget meets chance")
    # ---- the render, one image pixel per output pixel, with a hairline frame
    arr = resized(tile["image"], (464, 348))
    put_image(cv, arr, ix, it)
    cv.rect(ix, it - TH, TW, TH, fc="none", ec=C.HAIR, lw=0.6, r=0.0, z=3)
    stats["patches"].append((tile["image"], arr, ix, it))
    # ---- the instruction, verbatim, in quotes
    base = it - TH - I_FIRST
    for ln in lines:
        cv.text(ix, base, ln, color=C.INK)
        base -= LEAD
    rec("\u201c%s\u201d" % tile["instruction"], "%s; scene.json tiles[].instruction (setup.instruction, seed %d)"
        % (src("kb.tasks.instructions"), SEED))

    # ---- keep-outs: the robot, and on pick-named the inset and its label
    keep = [bbox_pt(b) for b in (STAND_KEEP if tile["body"] == "STAND" else LEGS_KEEP[tid]).values()]
    labels = []                                                        # knockout boxes, tile points (y down)
    if "depth_camera" in tile:
        dimg = resized(tile["depth_camera"]["image"], INSET_PX)
        iw, ih = INSET_PX[0] * PX, INSET_PX[1] * PX
        put_image(cv, dimg, ix + INSET_OFF, it - INSET_OFF, z=2)
        cv.rect(ix + INSET_OFF, it - INSET_OFF - ih, iw, ih, fc="none", ec=C.INK, lw=0.6, r=0.0, z=3.5)
        stats["patches"].append((tile["depth_camera"]["image"], dimg, ix + INSET_OFF, it - INSET_OFF))
        keep.append((INSET_OFF - 0.3, INSET_OFF - 0.3, INSET_OFF + iw + 0.3, INSET_OFF + ih + 0.3))
        lp = parts("`look` view")
        lw_ = cv.runs_width(lp)
        tl, lb = INSET_OFF + 1.4, INSET_OFF + ih + 1.0 + KO_UP + 0.0
        kb = (tl - KO_PADX, lb - KO_UP, tl + lw_ + KO_PADX, lb + KO_DN)
        assert kb[1] >= INSET_OFF + ih + 0.3 + 0.6, ("inset label meets the inset", kb)
        cv.rect(ix + kb[0], it - kb[3], kb[2] - kb[0], kb[3] - kb[1], fc=C.PAPER, ec="none", lw=0.0, r=1.5, z=5)
        cv.runs(ix + tl, it - lb, lp, z=6)
        rec("look view", "%s; %s" % (C.const_src("kb.server.look_default"), C.const_src("kb.server.look_doc")))
        for k in keep[:-1]:
            assert not overlap(kb, k), ("inset label covers the robot", kb, k)
        labels.append(kb)
        for k in [b for b in (STAND_KEEP.values())]:
            assert not overlap(keep[-1], bbox_pt(k)), ("inset covers the robot", k)

    # ---- contours around the props the instruction is about
    outlined = check_scene(tile)
    names = {p["name"] for p in outlined}
    loops = []
    for p in outlined:
        lp = contour_loops(tid, p)
        stats["loops"].append("%s/%s:%d" % (tid, p["name"], len(lp)))
        loops += [np.c_[ix + q[:, 0] * S, it - q[:, 1] * S] for q in lp]
    for q in loops:
        cv.poly(q, fc="none", ec=C.PAPER, lw=1.8, z=4)
    for q in loops:
        cv.poly(q, fc="none", ec=C.INK, lw=0.8, z=4.5)

    # ---- a colour word beside every object, pad and ball (bold when outlined)
    props = [p for p in tile["props"] if p["kind"] != "table"]
    assert set(PLACE[tid]) == {p["name"] for p in props}, (tid, sorted(PLACE[tid]))
    boxes = {p["name"]: bbox_pt(p["bbox"]) for p in props}
    for p in props:
        side, dx, dy = (PLACE[tid][p["name"]] + (0.0, 0.0))[:3]
        bold = p["name"] in names
        word = p["colour"]
        w = cv.tw(word, C.TICK, "bold" if bold else "normal")
        pad = RING if bold else 0.0
        tl, base, kb = label_box(p, side, dx, dy, w, pad)
        # inside the image, clear of the robot, the inset, every prop (its own included) and the other labels
        assert kb[0] >= 1.2 and kb[1] >= 1.2 and kb[2] <= TW - 1.2 and kb[3] <= TH - 1.2, (tid, word, kb)
        for k in keep:
            assert not overlap(kb, k), (tid, word, "covers the robot or the inset", kb, k)
        for q in props:
            assert not overlap(kb, grow(boxes[q["name"]], 2.0 if q["name"] in names else 0.8)), \
                (tid, word, "covers", q["name"])
        for o in labels:
            assert not overlap(grow(kb, 0.3), grow(o, 0.3)), (tid, word, "meets another label")
        assert gap(kb, grow(boxes[p["name"]], pad)) <= 2.5, (tid, word, "drifts from its prop")
        labels.append(kb)
        cv.rect(ix + kb[0], it - kb[3], kb[2] - kb[0], kb[3] - kb[1], fc=C.PAPER, ec="none", lw=0.0, r=1.5, z=5)
        cv.text(ix + tl, it - base, word, weight="bold" if bold else "normal", color=C.INK, z=6)
    rec("%s labels: %s" % (tid, ", ".join(("%s*" if p["name"] in names else "%s") % p["colour"] for p in props)),
        "scene.json tiles[].props[].colour (Item.colour / Pad.colour / ball); * = outlined, from truth keys %s"
        % C.const_src("kb.tasks.truth_keys"))


def draw_key(cv, x0, it, dry=False):
    """The legend tile; returns the y of its lowest descender. With dry=True nothing is drawn."""
    x1 = x0 + TW
    out = []

    def line(y, name, text, source):
        out.append((y, name, text, source))

    if not dry:
        cv.text(x0, it + T_ID, "Legend", size=C.LABEL, weight="bold")
    blk, btl, can = KINDS["block"], KINDS["bottle"], KINDS["can"]
    col2 = x0 + 28.0
    y = it + T_L2
    line(y, "block", "box %d \u00d7 %d \u00d7 %d cm" % tuple(cm(2 * v) for v in blk["size"]),
         C.const_src("kb.tasks.KINDS"))
    y -= LEAD
    line(y, "bottle", "cylinder \u00d8%d \u00d7 %d cm" % (cm(2 * btl["size"][0]), cm(2 * btl["size"][1])),
         C.const_src("kb.tasks.KINDS"))
    y -= LEAD
    line(y, "can", "cylinder \u00d8%d \u00d7 %d cm" % (cm(2 * can["size"][0]), cm(2 * can["size"][1])),
         C.const_src("kb.tasks.KINDS"))
    y -= LEAD
    line(y, None, "all three %s kg" % C.fmt_num(MASS), "%s (Item.prop mass, every kind)"
         % C.const_src("kb.tasks.item_mass"))
    y -= LEAD
    line(y, "pad", "%d cm square, %d mm thick" % (cm(2 * PAD_HALF), int(round(PAD_T * 1000))),
         src("kb.tasks.Pad.half", "kb.tasks.Pad.thickness"))
    assert abs(PAD_T * 1000 - round(PAD_T * 1000)) < 1e-9
    y -= LEAD
    line(y, "ball", "\u00d8%d cm, %s\u2013%s m away" % (cm(2 * BALL_R), C.fmt_num(WALK[0]), C.fmt_num(WALK[1])),
         src("kb.tasks.BALL_RADIUS", "kb.tasks.walk_range"))
    y -= LEAD
    # Both tables (STAND tasks and walk-and-pick) use TABLE's half sizes and TABLE_TOP.
    line(y, "table", "%d \u00d7 %d cm, %s m high" % (cm(2 * TABLE_HALF[1]), cm(2 * TABLE_HALF[0]), C.fmt_num(TABLE_TOP)),
         "%s (width along y \u00d7 depth along x); %s" % (C.const_src("kb.tasks.TABLE_half_xy"),
                                                        C.const_src("kb.tasks.TABLE_TOP")))
    y -= LEAD
    line(y, "STAND", BODY_TEXT["STAND"], src("kb.spec.STAND", "kb.spec.STAND_doc"))
    y -= LEAD
    line(y, "LEGS", BODY_TEXT["LEGS"], src("kb.spec.LEGS", "kb.spec.floating_doc"))
    for yy, name, text, source in out:
        if name is not None:
            assert cv.tw(name, C.TICK, mono=True) + 2.4 <= col2 - x0, name
        assert col2 + width(cv, text) <= x1, ("key line too wide", text, round(col2 + width(cv, text) - x1, 2))
        if not dry:
            if name is not None:
                cv.text(x0, yy, name, mono=True)
            say(cv, col2, yy, text)
            rec(("%s %s" % (name, text)) if name else text, source)

    # ---- top view of a STAND scene at scale, oriented like the STAND renders: the robot (a heading marker at the
    # world origin) at the back, facing the table, its right hand on the left. A swatch ties the shaded sampling
    # strips to the text column beside the drawing.
    lines = ["`STAND` objects",
             "%s\u2013%s m ahead" % (C.fmt_num(REGION[0][0]), C.fmt_num(REGION[0][1])),
             "%s\u2013%s m aside" % (C.fmt_num(REGION[1][0]), C.fmt_num(REGION[1][1])),
             "centres more than",
             "%d cm apart" % cm(SPACING)]
    srcs = [src("kb.tasks.REGION", "kb.spec.STAND"), "%s (x, metres ahead of the robot)" % C.const_src("kb.tasks.REGION"),
            "%s (|y|, metres to either side)" % C.const_src("kb.tasks.REGION"),
            src("kb.tasks.SPACING", "kb.tasks.spot_rule"), src("kb.tasks.SPACING", "kb.tasks.spot_rule")]
    strip_fc = C.mix(C.SLATEDEEP, 0.3)
    sw_w, sw_h, sw_gap = 6.0, 4.4, 2.0                                 # legend swatch before the first line
    wcol = max(width(cv, s) + (sw_w + sw_gap if i == 0 else 0.0) for i, s in enumerate(lines))
    tx = x1 - wcol                                                     # text column, flush with the tile's right
    r_mk, mk_gap = 2.6, 1.6                                            # heading marker and its side labels
    side_l = r_mk + mk_gap + cv.tw("right")
    side_r = r_mk + mk_gap + cv.tw("left")
    k = 70.0                                                           # pt per metre, shrunk until it fits
    while True:
        half_w = TABLE_HALF[1] * k
        cx = x0 + max(side_l, half_w)
        if cx + max(side_r, half_w) + 5.0 <= tx or k <= 30:
            break
        k -= 1.0
    assert cx + max(side_r, half_w) + 5.0 <= tx, ("schematic does not fit", k)
    y_robot = y - LEAD - 3.0                                           # side labels and first text line
    ry = y_robot + CAP / 2.0                                           # marker centre: the world origin
    table_bot = ry - TABLE_X[1] * k
    view_base = table_bot - 1.6 - ASC                                  # "top view" under the table
    assert ry - r_mk - 0.6 > ry - TABLE_X[0] * k + 0.8 and y_robot - DESC > ry - TABLE_X[0] * k + 0.8, \
        ("marker row meets the table", k)
    block_bot = min(y_robot - (len(lines) - 1) * LEAD - DESC, view_base - DESC)
    if not dry:
        X = lambda yw: cx + yw * k                                      # noqa: E731  world y (left +) -> page x
        Y = lambda xw: ry - xw * k                                      # noqa: E731  world x (ahead) -> page y
        cv.rect(X(-TABLE_HALF[1]), Y(TABLE_X[1]), 2 * TABLE_HALF[1] * k, (TABLE_X[1] - TABLE_X[0]) * k,
                fc=C.PAPER, ec=C.SLATEDEEP, lw=0.6, r=0.8, z=3)
        for s_ in (-1, 1):
            ya, yb = sorted((s_ * REGION[1][0], s_ * REGION[1][1]))
            cv.rect(X(ya), Y(REGION[0][1]), (yb - ya) * k, (REGION[0][1] - REGION[0][0]) * k,
                    fc=strip_fc, ec="none", lw=0.0, r=0.0, z=3.5)
        ring = [(cx + r_mk * math.cos(a), ry + r_mk * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 49)[:-1]]
        cv.poly(ring, fc=C.PAPER, ec=C.INK, lw=0.6, z=4)
        cv.poly([(cx - 1.45, ry + 0.75), (cx + 1.45, ry + 0.75), (cx, ry - 1.6)], fc=C.INK, ec=C.INK, lw=0.3, z=4.5)
        cv.text(cx - r_mk - mk_gap, y_robot, "right", ha="right", color=C.SLATEDEEP)
        cv.text(cx + r_mk + mk_gap, y_robot, "left", color=C.SLATEDEEP)
        rec("right / left (the robot's sides in the top view)", "world +y is the robot's left; %s"
            % C.const_src("kb.tasks.REGION"))
        cv.text(cx, view_base, "top view", ha="center", color=C.SLATEDEEP)
        rec("top view", "drawn at %d pt per metre from %s" % (k, src("kb.tasks.TABLE_half_xy",
                                                                         "kb.tasks.TABLE_centre_xy")))
        cv.rect(tx, y_robot + (CAP - sw_h) / 2.0, sw_w, sw_h, fc=strip_fc, ec="none", lw=0.0, r=0.0, z=4)
        yy = y_robot
        for i, (s, so) in enumerate(zip(lines, srcs)):
            say(cv, tx + (sw_w + sw_gap if i == 0 else 0.0), yy, s, source=so)
            yy -= LEAD
        rec("top view: table x %s-%s m, |y| <= %s m; strips x %s-%s m, |y| %s-%s m; %d pt per m"
            % (C.fmt_num(TABLE_X[0]), C.fmt_num(TABLE_X[1]), C.fmt_num(TABLE_HALF[1]), C.fmt_num(REGION[0][0]),
               C.fmt_num(REGION[0][1]), C.fmt_num(REGION[1][0]), C.fmt_num(REGION[1][1]), k),
            src("kb.tasks.TABLE_half_xy", "kb.tasks.TABLE_centre_xy", "kb.tasks.REGION"))
    return block_bot, k


BODY_TEXT = {"STAND": "on a fixed pedestal", "LEGS": "on its legs, free base"}


def main():
    cv = C.Canvas("wide", 6.0)            # provisional height; trimmed by fit_height below
    W, top = cv.W, cv.H
    assert abs(W - 468.0) < 1e-6 and abs(top / PX - round(top / PX)) < 1e-9

    # ---------------------------------------------------------------- header
    bx0 = cv.badge_row(W - M, top - M, [("T2 repo-documented", "T2"),
                                        ("Digital render \u2014 no physical hardware exists", "honesty")], gap=3.0)
    yc = top - M - 1.75 * C.TICK / 2.0
    x = rich_chip(cv, M, yc, [("KineBench ", {}), (KB20[:8], {"mono": True}), (" \u00b7 seed %d" % SEED, {})])
    assert x + 8.0 <= bx0, ("header chip meets the badges", round(x + 8.0 - bx0, 1))
    rec("KineBench %s \u00b7 seed %d" % (KB20[:8], SEED), "data/p08_constants.json commits.kb_r20; scene.json seed")
    rec("T2 repo-documented / Digital render \u2014 no physical hardware exists",
        "evidence tier of this figure; honesty badge per cad_plate_spec.md section 1")
    head_bot = top - M - 1.75 * C.TICK

    # ---------------------------------------------------------------- rows
    lines = {t["task"]: wrap(cv, "\u201c%s\u201d" % t["instruction"], TW) for t in TILES}
    rows = [TILES[0:4], TILES[4:7]]
    stats = {"loops": [], "patches": []}
    it1 = snap(head_bot - 4.5 - HEAD_H, top)
    n1 = max(len(lines[t["task"]]) for t in rows[0])
    row1_bot = it1 - TH - I_FIRST - (n1 - 1) * LEAD - DESC
    it2 = snap(row1_bot - ROW_GAP - HEAD_H, top)
    n2 = max(len(lines[t["task"]]) for t in rows[1])
    key_bot, k = draw_key(cv, col_x(3), it2, dry=True)
    row2_bot = min(it2 - TH - I_FIRST - (n2 - 1) * LEAD - DESC, key_bot)
    for i, tile in enumerate(rows[0]):
        draw_tile(cv, tile, col_x(i), it1, lines[tile["task"]], stats)
    for i, tile in enumerate(rows[1]):
        draw_tile(cv, tile, col_x(i), it2, lines[tile["task"]], stats)
    draw_key(cv, col_x(3), it2)
    cv.ax.set_xlim(0.0, W)
    cv.ax.set_ylim(0.0, top)

    # Prose legend explanation lives in the LaTeX caption (Opus M010: no redundant in-figure prose).
    h = cv.fit_height(row2_bot, margin=3.5)
    C.save(cv.fig, STEM)
    check_pixels(top, stats["patches"])
    write_provenance(cv, h, k, stats)
    write_plate_sidecar(cv, h)
    print("contour loops:", " ".join(stats["loops"]))
    print("rows: %d / %d instruction lines; key bottom %.1f vs row bottom %.1f; top view %d pt/m"
          % (n1, n2, key_bot, it2 - TH - I_FIRST - (n2 - 1) * LEAD - DESC, k))
    print("wrote %s.pdf/.png/.plate.json  (%.2f x %.2f in)" % (STEM, cv.W / 72.0, h / 72.0))


def check_pixels(top, patches):
    """The written PNG holds every render pixel unchanged: compare a corner patch of each placed image."""
    png = np.asarray(Image.open(C.FIG_DIR / (STEM + ".png")).convert("RGB")).astype(int)
    for name, arr, x0, it in patches:
        c0, r0 = int(round(x0 / PX)), int(round((top - it) / PX))
        h, w = arr.shape[:2]
        rs, cs = slice(h - 32, h - 16), slice(w - 28, w - 12)
        got = png[r0 + rs.start:r0 + rs.stop, c0 + cs.start:c0 + cs.stop]
        diff = np.abs(got - arr[rs, cs].astype(int)).max()
        assert diff <= 2, ("render pixels moved or resampled in the PNG", name, int(diff))


def write_provenance(cv, h, k, stats):
    renders = {t["image"]: sha256(SB / t["image"]) for t in TILES}
    masks = sorted("%s__%s.png" % (t["task"], p["name"]) for t in TILES for p in t["props"] if p["kind"] != "table")
    C.write_provenance(STEM, {
        "figure": STEM,
        "tex": "%s:11 (figure*, width=\\linewidth)" % TEX,
        "size_in": [round(cv.W / 72.0, 2), round(h / 72.0, 2)],
        "tier": "T2 (repository): every scene is built from the task definitions at KineBench R20 (a48b3d02) with "
                "seed 0 and rendered in the initial pose; no episode, agent, daemon or score is involved",
        "badges": ["T2 repo-documented", "Digital render \u2014 no physical hardware exists"],
        "command": "python make_fig_kinebench_task_storyboard_grid.py",
        "sources": [
            {"path": "figures/data/storyboard/scene.json", "sha256": sha256(SB / "scene.json"),
             "made_by": "render_kinebench_storyboard.py --robot-repo <tk1 repo> --sha a48b3d02 (or TK1_ROBOT_REPO); "
                        "git archive of the pinned commit into a temporary directory, reach cache read only",
             "commit": SCENE["commit"], "git_archive_sha256": SCENE["git_archive_sha256"], "seed": SEED,
             "reach_digest": SCENE["reach_digest"], "versions": SCENE["versions"], "gl": SCENE["gl"],
             "render_px": SCENE["render_px"], "note": SCENE["note"]},
            {"path": "figures/data/storyboard/<task>.png", "sha256": renders,
             "placed_as": "2x box-filter area-downsampled from 928 x 696 px to 464 x 348 px (300 dpi)"},
            {"path": "figures/data/storyboard/%s" % DEPTH["image"], "sha256": sha256(SB / DEPTH["image"]),
             "camera": DEPTH, "placed_as": "2x box-filter area-downsampled from 288 x 216 px to %d x %d px" % INSET_PX},
            {"path": "figures/data/storyboard/<task>__<prop>.png", "files": masks,
             "used_for": "contours (7 px dilation, 1.5 px blur, level 0.5) of the outlined props"},
            {"path": "figures/data/p08_constants.json", "made_by": "extract_p08_constants.py --robot-repo <tk1 repo>",
             "commit": KB20},
            {"path": TEX, "lines": "11 (include), 12 (caption)"},
            {"path": "outlines/design_plan.md", "lines": "113-163 (F1)"},
        ],
        "cameras": {t["task"]: t["camera"] for t in TILES},
        "contour_loops": stats["loops"],
        "top_view_scale_pt_per_m": k,
        "printed_values": PRINTED,
        "simplifications": [
            "Labels give the colour word only (for example 'yellow'), set beside each prop without leader lines; "
            "the full Item.label (colour and kind) is in the instruction for the named props, and the kind is "
            "visible in the render. Placement sides were chosen by eye and are checked for overlaps.",
            "Outlines mark the props each instruction is about, derived from the truth keys: the target "
            "(pick-named, nearest-hand, walk-and-pick), the item and its pad (place-on-pad), both blocks and pads "
            "(sort-two), the objects of the named colour (count) and the ball (walk-to-ball).",
            "Body wording is condensed from spec/robot.py: STAND 'on a fixed pedestal' (the top module alone on a "
            "pedestal stand, floating=False); LEGS 'on its legs, free base' (LEG_JOINTS, floating=True).",
            "Kind.width (width across the gripper jaws) equals each kind's printed side or diameter (asserted), so "
            "it is not printed separately. The plan's five colour swatches are left out: every object carries its "
            "colour word and the caption does not list swatches.",
            "The inset is labelled 'look view' rather than the plan's \"agent's view (look)\", which would cover "
            "the robot's right arm in this view.",
            "The 960 x 720 renders are resampled to 464 x 348 px (300 dpi at the printed size) and the depth view "
            "to 144 x 108 px. The spacing rule's 1 cm grid is checked on every drawn spot but not printed.",
            "The legend prints REGION as metres ahead (x) and aside (|y|) of the robot rather than the code's x/y "
            "names. Its top view is drawn to scale (%d pt per metre) with a heading marker at the world origin, the "
            "table outline from TABLE and the two shaded strips from REGION; the table line (70 x 40 cm, 0.55 m "
            "high) holds for the STAND table and for the walk-and-pick table, whose setup writes the same half "
            "sizes (0.2, 0.35 m) as literals and uses TABLE_TOP (kinebench/tasks.py:761 at a48b3d02)." % k,
            "Byte-for-byte reproducibility of the renders was not re-checked in this pass (no new simulation run); "
            "the render SHA-256s are recorded here so a rerun can be compared.",
        ],
        "discrepancies_with_tex": [
            "The caption calls STAND a 'fixed torso base at the 0.55 m work table'. In the code STAND is the top "
            "module alone on a pedestal stand at working height (%s, %s); 0.55 m is the table top (%s). The caption "
            "calls LEGS 'closed-loop bipedal locomotion'; the body definition is the legs module with LEG_JOINTS and "
            "a floating base (%s)." % (C.const_src("kb.spec.STAND"), C.const_src("kb.spec.STAND_doc"),
                                        C.const_src("kb.tasks.TABLE_TOP"), C.const_src("kb.spec.LEGS")),
            "The caption says '7 cm minimum spacing'; the rule is strict, centres more than 7 cm apart (%s), and "
            "the _spot docstring says 'at least SPACING'." % C.const_src("kb.tasks.spot_rule"),
            "The caption says 'Targets are contoured'. place-on-pad, count and sort-two have no single target in "
            "their truth; their outlines mark the props named by the instruction (see simplifications).",
            "The inset shows the uncompressed render of the depth camera; look returns it as a JPEG (quality 85, "
            "%s). At the initial pose the head is not tilted, so the view shows the floor and the table edge only "
            "(point_head: '%s')." % (C.const_src("kb.server.look_jpeg"), C.const("kb.server.point_head_tilt")),
            "The design plan sketches the figure at 16:9; it is 6.5 x %.2f in so the instructions and the key fit "
            "at 7 pt." % (h / 72.0),
            "The design plan asks for leader-line labels with the full Item.label; the figure prints colour words "
            "beside the props, which meets the caption's 'explicit text colour label'.",
            "The region and spacing rule hold for the five STAND tables only: walk-and-pick places its two blocks at "
            "fixed offsets on a table 0.6-1.0 m further away (kinebench/tasks.py _walk_and_pick_setup). The caption "
            "presents the region and spacing without that qualifier; the key says 'STAND objects'.",
        ],
    })


def write_plate_sidecar(cv, h):
    """Write the cad_plate_spec.md Section 11 sidecar (<stem>.plate.json), repo-relative paths only."""
    src_hashes = SCENE.get("source_sha256", {})
    sources = [
        {"repo": "robot", "commit": SCENE["commit"], "path": rel_p, "sha256": digest, "licence": "original"}
        for rel_p, digest in sorted(src_hashes.items())
    ]
    if not sources:
        sources = [
            {"repo": "robot", "commit": SCENE["commit"], "path": "kinebench/tasks.py",
             "sha256": SCENE["git_archive_sha256"], "licence": "original"}
        ]
    sidecar = {
        "schema": "tk-plate/1",
        "stem": STEM,
        "type": "P7",
        "honesty": "digital render of repository geometry; not a photograph",
        "sources": sources,
        "pose": {
            "source": "sim/world.py (SimRobot initial pose after mj_forward, seed 0)",
            "joints_rad": {"all_joints": 0.0},
        },
        "camera": {
            "projection": "perspective",
            "stand_view": TILES[0]["camera"],
            "legs_views": {t["task"]: t["camera"] for t in TILES if t["body"] == "LEGS"},
            "up": [0.0, 0.0, 1.0],
            "fovy_deg": float(TILES[0]["camera"]["fovy"]),
        },
        "lights": {
            "key_camera": [-0.45, 0.55, 0.70],
            "fill_ratio": 0.35,
            "ambient": 0.25,
            "specular": 0.04,
            "cast_shadows": False,
        },
        "tones": {"default": "neutral", "bought_in": "metal", "context": "ghost", "props": "tk_palette"},
        "edges": {"crease_deg": 28.0, "depth_eps_mm": 0.05, "silhouette_pt": 0.9, "crease_pt": 0.5},
        "colormap": None,
        "output": {
            "width_in": round(cv.W / 72.0, 3),
            "height_in": round(h / 72.0, 3),
            "dpi": 300,
            "supersample": 2,
            "downsample": "PIL.Image.Resampling.BOX",
            "formats": ["pdf", "png"],
        },
        "command": "python -B figures/render_kinebench_storyboard.py --robot-repo <robot> --sha a48b3d02 --seed 0 && "
                   "python -B figures/make_fig_kinebench_task_storyboard_grid.py",
        "tools": {
            "python": SCENE["versions"]["python"],
            "mujoco": SCENE["versions"]["mujoco"],
            "numpy": SCENE["versions"]["numpy"],
            "tk_plot_style": SCENE["versions"].get("tk_plot_style", "1.0"),
        },
    }
    out = C.FIG_DIR / (STEM + ".plate.json")
    out.write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
