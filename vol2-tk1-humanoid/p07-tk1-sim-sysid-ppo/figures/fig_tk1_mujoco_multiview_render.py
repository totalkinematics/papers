"""Figure: the tk1 simulation model in four orthographic views (fig_tk1_mujoco_multiview_render).

A digital render of repository geometry, not a photograph; no hardware is shown. Everything drawn is read at run time
from the tk1 repository at the anchor commit and checked before it is drawn:

- the MuJoCo model assets/tk1.xml (SHA-256 pinned in _common), loaded with mujoco at qpos0: the free root at its
  default pose and all 26 hinges at 0. Its 24 primitive geoms (spheres, capsules and boxes; the model has no mesh) are
  ray cast analytically in orthographic projection at 2 x 2 supersampling, with no OpenGL, and shaded in the four
  posterised tones of the design system's PLATE_SPEC key light. Silhouettes are drawn at depth discontinuities and
  creases where the surface normal turns by more than PLATE_SPEC's crease angle; where two geoms meet, mutual coverage
  decides exactly whether the line is an intersection (crease rule) or an occlusion (silhouette). Each line is
  composited at the depth of its edge, so a nearer surface hides it; where a geom's silhouette and the phone's outline
  run within COINCIDE_PX of each other they are one edge, and only the nearer of the two is drawn.
- each geom tinted by the actuator model of the joint that moves its body (spec.robot joints, spec.actuators models
  and the STS3215 bus-servo joints), the tint's chroma reduced into sRGB at the lightness of each neutral tone;
- the phone envelope: the frame and end clip of cad/phone.py, its constants parsed from the same commit and placed by
  spec.robot.PHONE in the head frame. The phone is not part of tk1.xml; it takes the geoms' depth test and is drawn
  opaque in the ghost tones, so it hides the parts of the head behind it.
- the views of cad/lib/render.py VIEWS (left, front, back and the house iso; back replaces top), all at one scale;
- in the side view, the vertical field of view of the MJCF cameras on the head, as wedges of arbitrary length.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import itertools  # noqa: E402
import math  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import _diagram as D  # noqa: E402
import numpy as np  # noqa: E402

STEM = "fig_tk1_mujoco_multiview_render"
RAW_OUT = C.RAW / "mujoco_render_geometry.json"
PLATE_OUT = C.FIGURES / f"{STEM}.plate.json"
MJCF = "assets/tk1.xml"
MJCF_LINES = 200
MODEL_COUNTS = {"ngeom": 25, "nbody": 28, "njnt": 27, "ncam": 4, "nmesh": 0, "nq": 33}
SOURCES = ("assets/tk1.xml", "sim/model.py", "spec/robot.py", "spec/actuators.py", "cad/phone.py",
           "cad/lib/render.py", "docs/plan.md")
PLATE_SOURCES = SOURCES[:6]
TAG = "digital render"
COMMAND = ("PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "
           "NUMEXPR_NUM_THREADS=1 python -B figures/fig_tk1_mujoco_multiview_render.py")

# scale and raster
S = 2.5                      # inches of page per metre of model, in every view
SS = 2                       # supersampling per axis (PLATE_SPEC["supersample"])
BUF = C.DPI * SS             # supersampled pixels per inch (1200)
PX_PER_M = BUF * S           # supersampled pixels per metre (3000)
PAD_IN = 0.03                # raster margin around each view's content
GAP_M = 0.015                # clearance between a wedge and its label
LEAD = 0.12                  # baseline step of two-line labels and headers
EPS_IN = 1.0e-6 / C.DPI      # nudges the image extents so Agg maps one raster pixel onto one page pixel

# page
Y_BASE = 0.86                # page height of the ground line (z = 0) and of the lowest point in the iso view
FRAME_BOTTOM = 0.60          # the views' frame starts here; the key and the provenance lines sit below
HEADER_GAP = 0.05
LETTER_GAP = 0.04
TOP_PAD = 0.03

# strokes (points)
SIL_PT = 0.9
CREASE_PT = 0.5
GHOST_PT = 0.5
WEDGE_PT = 0.5
DASH_PT = (4.0, 2.0)
DIM_LW = 0.4
EXT_LW = 0.4
TICK_LW = 0.6
BAR_LW = 1.2
SIL_PX = SIL_PT / 72.0 * BUF
CREASE_PX = CREASE_PT / 72.0 * BUF
GHOST_PX = GHOST_PT / 72.0 * BUF
WEDGE_HALF_PX = WEDGE_PT / 72.0 * BUF / 2.0
COINCIDE_PX = 2.5            # supersampled pixels: a silhouette and the phone's outline this close are one edge

# key and provenance
KEY_ROWS = (0.488, 0.343)
KEY_GAP = 0.2
SWATCH = 0.10
SWATCH_TEXT = 0.15
CAP_HALF = 7.0 / 72.0 * 0.727 / 2.0          # half of Inter's cap height at 7 pt
PROVENANCE_Y = (0.155, 0.035)
PROVENANCE_MAX = 6.25

# scale bar (under the back view) and dimensions (beside the back view, where both tops are visible edges)
BAR_M = 0.5
BAR_Y = 0.67
BAR_LABEL_Y = 0.715
BAR_TICK = 0.0208
BAR_TEXT = f"{BAR_M:g} m"
DIM_GAP = 0.06
DIM_PAD = 0.03
TICK = 0.0212
EXT_HALF_M = 0.005
SIL_CHECK = (0.62, 0.11)                     # (z, y) metres: the torso's right edge in the front view

VIEW_ORDER = (("a", "left", "left side"), ("b", "front", "front"), ("c", "back", "back"),
              ("d", "iso", "three-quarter"))
CAMERAS = ("eye_left", "eye_right", "depth", "phone_rear")
CAMERA_FOVY = {"eye_left": 62.0, "eye_right": 62.0, "depth": 42.5, "phone_rear": 55.0}
WEDGES = (("eyes", ("eye_left", "eye_right"), 0.18, "solid"),
          ("depth", ("depth",), 0.25, "dashed"),
          ("rear phone", ("phone_rear",), 0.14, "solid"))

CLASSES = ("RS03", "RS06", "RS02", "RS00", "EL05", "STS3215", "unactuated")
HUES = {"RS03": "cobalt", "RS06": "green", "RS02": "amber", "RS00": "vermilion", "EL05": "mauve", "STS3215": "sky"}
CHROMA = (10.0, 20.0, 23.0, 23.0)            # target CIELAB chroma of the tints, tone 0 (lit) to tone 3 (dark)
PART = {"base": "torso", "hip_yaw": "hip yaw", "thigh": "thighs", "shin": "shins", "ankle": "ankles", "foot": "feet",
        "shoulder_pitch": "shoulders", "upper_arm": "upper arms", "forearm": "forearms", "hand": "hands",
        "finger": "fingers", "head": "head"}
KEY = {"RS03": ("thighs", "shins"), "RS06": ("ankles",), "RS02": ("hip yaw", "shoulders"),
       "RS00": ("feet", "forearms"), "EL05": ("upper arms", "hands"), "STS3215": ("head", "fingers"),
       "unactuated": ("torso",)}
KEY_LABEL = {"STS3215": "STS3215 servo", "phone": "phone envelope, not in tk1.xml"}
KEY_COLUMNS = (("RS03", "RS06"), ("RS02", "RS00"), ("EL05", "STS3215"), ("unactuated", "phone"))

ENVELOPE_MM = ((43.425, -81.105, 61.975), (63.975, 79.105, 146.025))
EXTENTS = {"head_top": 1.063, "envelope_top": 1.119025, "half_span_y": 0.244, "front_x": 0.109, "back_x": -0.15}
PLAN_PATTERNS = {"phone_top_mm": r"(\d+) mm on straight legs to the top of the phone",
                 "head_top_mm": r"\((\d+) mm without it\)",
                 "shoulders_mm": r"(\d+) mm across the shoulders",
                 "front_back_mm": r"(\d+) mm front to back"}
PLAN_EXPECTED = {"phone_top_mm": 1120, "head_top_mm": 1040, "shoulders_mm": 432, "front_back_mm": 244}

MODEL_NEEDLES = ('fovy="62",', 'fovy="42.5",', "right, up, _ = PHONE.rear_camera_axes()", 'name="phone_rear",',
                 "pos=_fmt(PHONE.rear_camera),", 'fovy="55",')
PHONE_NEEDLES = ("from spec.robot import PHONE as MOUNT",
                 "CENTRE = tuple(v * 1000.0 for v in MOUNT.centre)",
                 "return CENTRE[axis] - SIZE[axis] / 2 - extra, CENTRE[axis] + SIZE[axis] / 2 + extra",
                 "x0, x1 = _span(0, CLEARANCE / 2 + WALL)",
                 "y0, y1 = _span(1, CLEARANCE + WALL)",
                 "z0, z1 = _span(2, CLEARANCE + WALL)",
                 "py0, py1 = _span(1, CLEARANCE)",
                 "body = b.box((x0, y0, z0), (x1, y1, z1))",
                 "b.box((x0 - 1.0, py1, z0 - 1.0), (x1 + 1.0, y1 + 1.0, z1 + 1.0)),",
                 "return b.cut(body, cutters)",
                 "end = CENTRE[1] + SIZE[1] / 2 + CLEARANCE",
                 "clip = b.box((x0, end, z0), (x1, end + CLIP, z1))")
RENDER_NEEDLES = ("(direction from the model toward the viewer, direction that should point up on screen)",
                  "z = toward / np.linalg.norm(toward)",
                  "y = up - z * float(up @ z)",
                  "y /= np.linalg.norm(y)",
                  "x = np.cross(y, z)")

SIGNS = tuple(itertools.product((-1.0, 1.0), repeat=3))
BOX_EDGES = tuple((i, j) for i in range(8) for j in range(i + 1, 8)
                  if sum(a != b for a, b in zip(SIGNS[i], SIGNS[j])) == 1)


# ---------------------------------------------------------------------------------------------------------------------
# Reading the anchor
# ---------------------------------------------------------------------------------------------------------------------
def module_constants(source: str, names) -> dict:
    """Literal values of module-level assignments to `names` (non-literal values are skipped)."""
    import ast

    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            continue
        for target in targets:
            if isinstance(target, ast.Name) and target.id in names:
                try:
                    found[target.id] = ast.literal_eval(value)
                except ValueError:
                    continue
    return found


def needles(rel: str, items) -> str:
    """The anchor's text of `rel`, after checking that every line this figure relies on is in it."""
    text = C.anchor_bytes(rel).decode("utf-8")
    missing = [s for s in items if s not in text]
    if missing:
        raise SystemExit(f"{rel} at {C.ANCHOR_SHORT} lacks: " + "; ".join(repr(s) for s in missing))
    return text


def compute(tk) -> dict:
    import re

    import mujoco

    tree = C.use_anchor()
    robot = C.anchor_import("spec.robot")
    acts = C.anchor_import("spec.actuators")
    sha = {rel: C.sha256(tree / rel) for rel in SOURCES}
    if sha[MJCF] != C.PINNED[MJCF]:
        raise SystemExit(f"{MJCF} hashes {sha[MJCF]}, not the pinned digest")
    spec = tk.PLATE_SPEC
    if (spec["silhouette_pt"], spec["crease_pt"], spec["supersample"], spec["hero_dpi"]) != (SIL_PT, CREASE_PT, SS,
                                                                                           C.DPI):
        raise SystemExit("PLATE_SPEC strokes, supersampling or hero dpi differ from this script's constants")
    needles("sim/model.py", MODEL_NEEDLES)
    phone_src = needles("cad/phone.py", PHONE_NEEDLES)
    render_src = needles("cad/lib/render.py", RENDER_NEEDLES)
    xml = C.anchor_bytes(MJCF).decode("utf-8")
    if xml.count("\n") != MJCF_LINES:
        raise SystemExit(f"{MJCF} has {xml.count(chr(10))} lines, not {MJCF_LINES}")
    if "STS3215" not in (robot.ServoJoint.__doc__ or ""):
        raise SystemExit("spec.robot.ServoJoint no longer names the STS3215")

    m = mujoco.MjModel.from_xml_path(str(tree / MJCF))
    data = mujoco.MjData(m)
    mujoco.mj_resetData(m, data)
    mujoco.mj_forward(m, data)
    counts = {k: int(getattr(m, k)) for k in MODEL_COUNTS}
    if counts != MODEL_COUNTS:
        raise SystemExit(f"{MJCF} model counts {counts}, expected {MODEL_COUNTS}")
    qpos0 = np.array(m.qpos0, dtype=float)
    if not np.array_equal(np.array(data.qpos, dtype=float), qpos0) or np.any(qpos0[7:] != 0.0):
        raise SystemExit("the model is not at qpos0 with every hinge at 0")
    free_t, hinge_t = int(mujoco.mjtJoint.mjJNT_FREE), int(mujoco.mjtJoint.mjJNT_HINGE)
    jtype = [int(t) for t in m.jnt_type]
    free = [m.joint(j).name for j in range(m.njnt) if jtype[j] == free_t]
    hinges = [m.joint(j).name for j in range(m.njnt) if jtype[j] == hinge_t]
    if free != ["root"] or len(hinges) != 26 or len(free) + len(hinges) != m.njnt:
        raise SystemExit(f"joints: free {free}, {len(hinges)} hinges")
    if int(m.geom_type[0]) != int(mujoco.mjtGeom.mjGEOM_PLANE) or int(m.geom_bodyid[0]) != 0:
        raise SystemExit("geom 0 is not the world's floor plane")
    if not np.all(np.asarray(m.body_jntnum)[1:] == 1):
        raise SystemExit("a body carries other than one joint")

    kinds = {int(mujoco.mjtGeom.mjGEOM_SPHERE): "sphere", int(mujoco.mjtGeom.mjGEOM_CAPSULE): "capsule",
             int(mujoco.mjtGeom.mjGEOM_BOX): "box"}
    servo = {s.name for s in robot.SERVO_JOINTS}
    geoms = []
    for k in range(1, m.ngeom):
        body = int(m.geom_bodyid[k])
        joint = int(m.body_jntadr[body])
        jname = m.joint(joint).name
        if jtype[joint] == free_t:
            cls = "unactuated"
        elif jname in servo:
            cls = "STS3215"
        else:
            actuator = robot.JOINT_BY_NAME[jname].actuator
            if acts.ACTUATORS.get(actuator.model) is not actuator:
                raise SystemExit(f"{jname}: actuator {actuator.model} is not spec.actuators.ACTUATORS'")
            cls = actuator.model
        kind = kinds.get(int(m.geom_type[k]))
        if kind is None:
            raise SystemExit(f"geom {k} is not a sphere, capsule or box")
        name = m.geom(k).name
        stem = name.removeprefix("left_").removeprefix("right_").rsplit("_g", 1)[0].removesuffix("_link")
        geoms.append({"index": k, "name": name, "body": m.body(body).name, "joint": jname, "kind": kind, "class": cls,
                      "part": PART[stem], "pos": np.array(data.geom_xpos[k], dtype=float),
                      "mat": np.array(data.geom_xmat[k], dtype=float).reshape(3, 3),
                      "size": np.array(m.geom_size[k], dtype=float)})
    for cls in CLASSES:
        parts = {g["part"] for g in geoms if g["class"] == cls}
        if parts != set(KEY[cls]):
            raise SystemExit(f"{cls} moves {sorted(parts)}, the key says {KEY[cls]}")
    if {g["class"] for g in geoms} != set(CLASSES):
        raise SystemExit("a geom falls outside the key's classes")
    membership = {cls: list(KEY[cls]) for cls in CLASSES}

    head = m.body("head").id
    names = tuple(m.camera(c).name for c in range(m.ncam))
    if names != CAMERAS:
        raise SystemExit(f"cameras {names}, expected {CAMERAS}")
    cameras = {}
    for c, name in enumerate(names):
        if float(m.cam_fovy[c]) != CAMERA_FOVY[name] or int(m.cam_bodyid[c]) != head:
            raise SystemExit(f"camera {name}: fovy {float(m.cam_fovy[c])} on body {int(m.cam_bodyid[c])}")
        xmat = np.array(data.cam_xmat[c], dtype=float).reshape(3, 3)
        cameras[name] = {"pos": np.array(data.cam_xpos[c], dtype=float), "look": -xmat[:, 2], "up": xmat[:, 1].copy(),
                         "fovy_deg": float(m.cam_fovy[c]), "body": "head"}
    head_pos = np.array(data.xpos[head], dtype=float)
    head_mat = np.array(data.xmat[head], dtype=float).reshape(3, 3)
    if np.max(np.abs(head_mat - np.eye(3))) > 1e-12:
        raise SystemExit("the head frame is not aligned with the world at qpos0")
    if np.max(np.abs(cameras["phone_rear"]["pos"] - head_pos - np.array(robot.PHONE.rear_camera))) > 1e-9:
        raise SystemExit("phone_rear is not at spec.robot.PHONE.rear_camera")
    rear_mat = np.array(data.cam_xmat[names.index("phone_rear")], dtype=float).reshape(3, 3)
    if np.max(np.abs(np.column_stack(robot.PHONE.rear_camera_axes()) - rear_mat)) > 1e-12:
        raise SystemExit("phone_rear's axes are not spec.robot.PHONE.rear_camera_axes()")

    consts = module_constants(phone_src, {"SIZE", "CLEARANCE", "WALL", "CLIP", "CENTRE"})
    if set(consts) != {"SIZE", "CLEARANCE", "WALL", "CLIP"}:
        raise SystemExit(f"cad/phone.py literal constants {sorted(consts)}")
    if robot.PHONE.link != "head":
        raise SystemExit("the phone mount is not on the head")
    size, clearance, wall, clip = (consts[k] for k in ("SIZE", "CLEARANCE", "WALL", "CLIP"))
    centre = tuple(v * 1000.0 for v in robot.PHONE.centre)

    def span(axis, extra):
        return centre[axis] - size[axis] / 2 - extra, centre[axis] + size[axis] / 2 + extra

    x0, x1 = span(0, clearance / 2 + wall)
    y0, _ = span(1, clearance + wall)
    z0, z1 = span(2, clearance + wall)
    _, py1 = span(1, clearance)
    end = centre[1] + size[1] / 2 + clearance
    frame = ((x0, y0, z0), (x1, py1, z1))          # the last cutter removes everything at y >= py1
    end_clip = ((x0, end, z0), (x1, end + clip, z1))
    env_lo = np.minimum(frame[0], end_clip[0])
    env_hi = np.maximum(frame[1], end_clip[1])
    if np.max(np.abs(np.array([env_lo, env_hi]) - np.array(ENVELOPE_MM))) > 1e-9:
        raise SystemExit(f"phone envelope {env_lo}..{env_hi} mm, expected {ENVELOPE_MM}")
    phone = {"world_centre": head_pos + head_mat @ ((env_lo + env_hi) / 2000.0), "world_rot": head_mat,
             "half": (env_hi - env_lo) / 2000.0}
    phone_record = {
        "constants_mm": consts, "centre_head_mm": centre, "frame_head_mm": frame, "end_clip_head_mm": end_clip,
        "envelope_head_mm": [env_lo, env_hi],
        "envelope_world_m": [phone["world_centre"] - phone["half"], phone["world_centre"] + phone["half"]],
        "mount": {"link": robot.PHONE.link, "centre_m": robot.PHONE.centre, "rear_camera_m": robot.PHONE.rear_camera,
                  "rear_camera_axes": robot.PHONE.rear_camera_axes()},
        "note": ("bounding box of the frame and end clip of cad/phone.py; not part of tk1.xml; drawn opaque at its true "
                 "depth"),
    }

    views_src = module_constants(render_src, {"VIEWS"}).get("VIEWS")
    if not views_src:
        raise SystemExit("cad/lib/render.py has no literal VIEWS")
    if tuple(map(float, views_src["iso"][0])) != tuple(map(float, spec["iso_direction"])):
        raise SystemExit("render.py's iso view is not PLATE_SPEC's iso direction")
    bases = {}
    for _, name, _ in VIEW_ORDER:
        toward, up = views_src[name]
        bases[name] = basis(np.array(toward, dtype=float), np.array(up, dtype=float))
    for name, s_axis in (("left", (-1.0, 0.0, 0.0)), ("front", (0.0, 1.0, 0.0)), ("back", (0.0, -1.0, 0.0))):
        if not np.array_equal(bases[name][0], np.array(s_axis)):
            raise SystemExit(f"{name} view: screen right is {bases[name][0]}")

    plan = C.anchor_bytes("docs/plan.md").decode("utf-8")
    plan_values = {}
    for key, pattern in PLAN_PATTERNS.items():
        found = re.findall(pattern, plan)
        if len(found) != 1:
            raise SystemExit(f"docs/plan.md: {pattern!r} matched {len(found)} times")
        plan_values[key] = int(found[0])
    if plan_values != PLAN_EXPECTED:
        raise SystemExit(f"docs/plan.md figures {plan_values}")

    d = {"sha": sha, "counts": counts, "qpos0": qpos0, "free": free, "hinges": hinges, "geoms": geoms,
         "cameras": cameras, "phone": phone, "phone_record": phone_record, "views_src": views_src, "bases": bases,
         "plan": plan_values, "membership": membership, "head_pos": head_pos}
    prims = scene(d, np.eye(3))
    g_lo, g_hi = extent([p for p in prims if p["label"] >= 0])
    a_lo, a_hi = extent(prims)
    d["extents"] = {"head_top": float(g_hi[2]), "envelope_top": float(a_hi[2]),
                    "half_span_y": float(max(g_hi[1], -g_lo[1])), "front_x": float(g_hi[0]), "back_x": float(g_lo[0])}
    for key, value in EXTENTS.items():
        if abs(d["extents"][key] - value) > 1e-9:
            raise SystemExit(f"extent {key} = {d['extents'][key]}, expected {value}")
    d["tints"] = tint_ramps(tk)
    return d


def tint_ramps(tk) -> dict:
    """Four tones per actuator class: the neutral tone's CIELAB lightness, the palette colour's hue, and a chroma
    reduced until the colour lies inside sRGB; the unactuated torso keeps the neutral tones, the phone the ghost."""
    P = tk.TK_PALETTE
    neutral = C.tones("neutral")
    lightness = [tk.hex_to_lab(h)[0] for h in neutral]

    def linear_rgb(L, a, b):
        fy = (L + 16.0) / 116.0
        fx, fz = fy + a / 500.0, fy - b / 200.0
        W = tk._WHITE
        return tk._xyz2lin(W[0] * tk._finv(fx), W[1] * tk._finv(fy), W[2] * tk._finv(fz))

    def max_chroma(L, hue):
        lo, hi = 0.0, 60.0
        for _ in range(60):
            mid = (lo + hi) / 2.0
            if all(0.0 <= c <= 1.0 for c in linear_rgb(L, mid * math.cos(hue), mid * math.sin(hue))):
                lo = mid
            else:
                hi = mid
        return lo

    ramps, record = {}, {}
    for cls in CLASSES[:6]:
        _, a, b = tk.hex_to_lab(P[HUES[cls]])
        hue = math.atan2(b, a)
        row, used, limits = [], [], []
        for k in range(4):
            limit = max_chroma(lightness[k], hue)
            c = min(CHROMA[k], math.floor(limit * 10.0) / 10.0)
            row.append("#" + tk._lab2hex(lightness[k], c * math.cos(hue), c * math.sin(hue)))
            used.append(c)
            limits.append(limit)
        ramps[cls] = tuple(row)
        record[cls] = {"palette": HUES[cls], "hue_deg": math.degrees(hue) % 360.0, "chroma": used,
                       "srgb_chroma_limit": limits, "tones": row}
    ramps["unactuated"] = neutral
    ramps["phone"] = C.tones("ghost")
    banned = C.banned_colours()
    for cls, row in ramps.items():
        for hexstr in row:
            if hexstr.lstrip("#").upper() in banned:
                raise SystemExit(f"{cls} tone {hexstr} is a colour the rubric bans")
    names = list(ramps)
    closest = []
    for k in range(4):
        de, p, q = min((tk.delta_e2000(ramps[p][k], ramps[q][k]), p, q)
                       for i, p in enumerate(names) for q in names[i + 1:])
        closest.append({"tone": k, "delta_e00": de, "pair": [p, q]})
    return {"ramps": ramps, "record": {"classes": record, "neutral": neutral, "ghost": ramps["phone"],
                                       "neutral_lightness": lightness, "target_chroma": CHROMA,
                                       "closest_pair_per_tone": closest}}


# ---------------------------------------------------------------------------------------------------------------------
# Geometry in view coordinates: s to the right, t up, depth toward the viewer
# ---------------------------------------------------------------------------------------------------------------------
def basis(toward: np.ndarray, up: np.ndarray) -> np.ndarray:
    """Rows: screen right, screen up and the direction toward the viewer, as cad/lib/render.py computes them."""
    z = toward / np.linalg.norm(toward)
    y = up - z * float(up @ z)
    y /= np.linalg.norm(y)
    x = np.cross(y, z)
    return np.vstack([x, y, z])


def scene(d: dict, B: np.ndarray) -> list[dict]:
    """The 24 geoms (labels 0..23) and the phone ghost (label -2, last) in the view coordinates of basis B."""
    prims = [{"kind": g["kind"], "c": B @ g["pos"], "R": B @ g["mat"], "size": g["size"], "label": k,
              "class": g["class"]} for k, g in enumerate(d["geoms"])]
    ph = d["phone"]
    prims.append({"kind": "box", "c": B @ ph["world_centre"], "R": B @ ph["world_rot"], "size": ph["half"],
                  "label": -2, "class": "phone"})
    return prims


def prim_extent(p: dict) -> tuple[np.ndarray, np.ndarray]:
    c, R, size = p["c"], p["R"], p["size"]
    if p["kind"] == "sphere":
        half = np.full(3, size[0])
    elif p["kind"] == "capsule":
        half = np.abs(R[:, 2]) * size[1] + size[0]
    else:
        half = np.abs(R) @ size[:3]
    return c - half, c + half


def extent(prims) -> tuple[np.ndarray, np.ndarray]:
    boxes = [prim_extent(p) for p in prims]
    return np.min([b[0] for b in boxes], axis=0), np.max([b[1] for b in boxes], axis=0)


def _disc_max_s(cs: float, ct: float, r: float, t0: float, t1: float):
    dt = max(t0 - ct, 0.0, ct - t1)
    if dt > r:
        return None
    return cs + math.sqrt(r * r - dt * dt)


def _segment_max_s(p, q, t0: float, t1: float):
    (s0, u0), (s1, u1) = (float(p[0]), float(p[1])), (float(q[0]), float(q[1]))
    if abs(u1 - u0) < 1e-15:
        return max(s0, s1) if t0 <= u0 <= t1 else None
    a, b = (t0 - u0) / (u1 - u0), (t1 - u0) / (u1 - u0)
    lo, hi = max(min(a, b), 0.0), min(max(a, b), 1.0)
    if lo > hi:
        return None
    return max(s0 + lo * (s1 - s0), s0 + hi * (s1 - s0))


def max_s_in_t(prims, t0: float, t1: float):
    """Exact rightmost s of the projected primitives within the band t0 <= t <= t1 (None if the band is empty)."""
    best = None

    def take(value):
        nonlocal best
        if value is not None and (best is None or value > best):
            best = value

    for p in prims:
        c, R, size = p["c"], p["R"], p["size"]
        if p["kind"] == "sphere":
            take(_disc_max_s(c[0], c[1], size[0], t0, t1))
        elif p["kind"] == "capsule":
            r, h = size[0], size[1]
            axis = R[:2, 2] * h
            e0, e1 = c[:2] - axis, c[:2] + axis
            take(_disc_max_s(e0[0], e0[1], r, t0, t1))
            take(_disc_max_s(e1[0], e1[1], r, t0, t1))
            length = float(np.hypot(*(e1 - e0)))
            if length >= 1e-12:
                n = np.array([-(e1 - e0)[1], (e1 - e0)[0]]) / length * r
                for sign in (1.0, -1.0):
                    take(_segment_max_s(e0 + sign * n, e1 + sign * n, t0, t1))
        else:
            corners = [c + R @ (np.array(sg) * size[:3]) for sg in SIGNS]
            for i, j in BOX_EDGES:
                take(_segment_max_s(corners[i][:2], corners[j][:2], t0, t1))
    return best


# ---------------------------------------------------------------------------------------------------------------------
# Camera wedges (side view only)
# ---------------------------------------------------------------------------------------------------------------------
def wedge_boundary(apex, theta: float, half: float, length: float, n: int = 4001):
    """Dense samples of the wedge outline: ray A outward, the arc, ray B inward; and their largest spacing."""
    step = max(length, 2.0 * half * length) / (n - 1)
    rho = np.linspace(0.0, length, n)
    phi = np.linspace(theta - half, theta + half, n)
    s = np.concatenate([apex[0] + rho * np.cos(theta - half), apex[0] + length * np.cos(phi),
                        apex[0] + rho[::-1] * np.cos(theta + half)])
    t = np.concatenate([apex[1] + rho * np.sin(theta - half), apex[1] + length * np.sin(phi),
                        apex[1] + rho[::-1] * np.sin(theta + half)])
    return s, t, step


def wedge_specs(d: dict, B: np.ndarray) -> list[dict]:
    specs = []
    for label, names, length, style in WEDGES:
        cams = [d["cameras"][n] for n in names]
        apex, look, up = B @ cams[0]["pos"], B @ cams[0]["look"], B @ cams[0]["up"]
        for cam in cams[1:]:
            if (np.max(np.abs((B @ cam["pos"])[:2] - apex[:2])) > 1e-12
                    or np.max(np.abs(B @ cam["look"] - look)) > 1e-12 or cam["fovy_deg"] != cams[0]["fovy_deg"]):
                raise SystemExit(f"{label}: the cameras {names} do not coincide in the side view")
        if abs(look[2]) > 1e-12 or abs(up[2]) > 1e-12:
            raise SystemExit(f"{label}: the vertical field of view does not lie in the side view's plane")
        specs.append({"label": label, "cameras": names, "apex": apex[:2].copy(), "theta": math.atan2(look[1], look[0]),
                      "half": math.radians(cams[0]["fovy_deg"] / 2.0), "fovy_deg": cams[0]["fovy_deg"],
                      "length": length, "style": style})
    return specs


def wedge_max_t_over_s(w: dict, s0: float, s1: float):
    sel = (w["s"] >= s0) & (w["s"] <= s1)
    if not sel.any():
        return None
    return float(w["t"][sel].max()) + w["step"] / 2.0


# ---------------------------------------------------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------------------------------------------------
def angle_text(fovy: float) -> str:
    return f"{fovy:g}\u00b0"


def dim_texts(d: dict) -> tuple[str, str]:
    return (f"{d['extents']['head_top']:.3f} m to head box top",
            f"{d['extents']['envelope_top']:.3f} m to phone frame top")


def key_entries() -> list[list[tuple[str, str]]]:
    entries = []
    for column in KEY_COLUMNS:
        col = []
        for cls in column:
            text = KEY_LABEL[cls] if cls == "phone" else f"{KEY_LABEL.get(cls, cls)}: {', '.join(KEY[cls])}"
            col.append((cls, text))
        entries.append(col)
    return entries


def provenance(d: dict) -> tuple[str, str]:
    return (f"Digital render of {MJCF} (SHA-256 {d['sha'][MJCF][:8]}, commit {C.ANCHOR_SHORT}) at qpos0, all hinges "
            f"at 0; orthographic, one scale.",
            "Simulation model only, no hardware. Phone envelope: frame and end clip of cad/phone.py at the same commit.")


def strings(d: dict) -> list[tuple[str, float, str]]:
    keys = [("lp", 7.0, "normal"), ("lp", 8.0, "bold"), (TAG, 7.0, "normal"), (BAR_TEXT, 7.0, "normal")]
    for letter, _, title in VIEW_ORDER:
        keys += [(letter, 8.0, "bold"), (title, 7.0, "normal")]
    for label, names, _, _ in WEDGES:
        keys += [(label, 7.0, "normal"), (angle_text(d["cameras"][names[0]]["fovy_deg"]), 7.0, "normal")]
    keys += [(t, 7.0, "normal") for t in dim_texts(d)]
    keys += [(t, 7.0, "normal") for col in key_entries() for _, t in col]
    keys += [(t, 7.0, "normal") for t in provenance(d)]
    return keys


def text_metrics(keys) -> dict:
    """(width, ascent, descent) in inches of each (text, size, weight), as matplotlib lays them out at 600 dpi."""
    import matplotlib.pyplot as plt

    fig = D.figure(C.WIDE, 2.0)
    fig.set_dpi(C.DPI)
    ax = D.inch_axes(fig, 0.0, 0.0, C.WIDE, 2.0)
    renderer = fig.canvas.get_renderer()
    out = {}
    for key in sorted(set(keys), key=repr):
        s, size, weight = key
        t = D.text(ax, 1.0, 1.0, s, ha="left", va="baseline", size=size, fontweight=weight)
        bb = t.get_window_extent(renderer)
        out[key] = (bb.width / C.DPI, bb.y1 / C.DPI - 1.0, 1.0 - bb.y0 / C.DPI)
        t.remove()
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Page layout (all decided before any pixel is cast; problems stop the script here)
# ---------------------------------------------------------------------------------------------------------------------
def layout(d: dict, M: dict, tk) -> dict:
    spec = tk.PLATE_SPEC
    texts, lines, rects = [], [], []

    def add_text(items, x, y, s, size=7.0, weight="normal", ha="center", va="baseline", color="ink", rotation=0):
        w, a, de = M[(s, size, weight)]
        if rotation == 90:
            if (ha, va) != ("center", "bottom"):
                raise ValueError("rotated labels are set centred on their bottom edge")
            span = (x - (a + de), x, y - w / 2.0, y + w / 2.0)
        else:
            x0 = {"left": x, "center": x - w / 2.0, "right": x - w}[ha]
            y0 = {"baseline": y - de, "bottom": y, "top": y - a - de, "center": y - (a + de) / 2.0}[va]
            span = (x0, x0 + w, y0, y0 + a + de)
        items.append({"x": x, "y": y, "s": s, "size": size, "weight": weight, "ha": ha, "va": va, "color": color,
                      "rotation": rotation, "span": span})

    def add_line(items, points, color, lw):
        pts = [(float(x), float(y)) for x, y in points]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        pad = lw / 144.0
        items.append({"points": pts, "color": color, "lw": lw,
                      "span": (min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad)})

    views = []
    for letter, name, title in VIEW_ORDER:
        B = d["bases"][name]
        prims = scene(d, B)
        lo, hi = extent(prims)
        if name == "iso":
            oy = Y_BASE - S * float(lo[1])
        else:
            if not np.array_equal(B[1], np.array([0.0, 0.0, 1.0])) or abs(lo[1]) > 1e-9:
                raise SystemExit(f"{name}: screen up is not world Z, or the model does not stand on z = 0")
            oy = Y_BASE
        views.append({"letter": letter, "name": name, "title": title, "B": B, "prims": prims, "oy": oy,
                      "s_lo": float(lo[0]), "s_hi": float(hi[0]), "t_lo": float(lo[1]), "t_hi": float(hi[1]),
                      "geom_top": oy + S * float(hi[1]), "geom_bottom": oy + S * float(lo[1]),
                      "texts": [], "lines": [], "wedges": []})

    # (a) side view: camera wedges and their labels
    left = views[0]
    oy = left["oy"]
    wedges = {}
    for w in wedge_specs(d, left["B"]):
        s, t, step = wedge_boundary(w["apex"], w["theta"], w["half"], w["length"])
        w.update(s=s, t=t, step=step, angle=angle_text(w["fovy_deg"]))
        wedges[w["label"]] = w
        left["wedges"].append(w)
    eyes, depth, rear = wedges["eyes"], wedges["depth"], wedges["rear phone"]
    x_r = S * (float(eyes["s"].min()) - GAP_M)
    wl = max(M[("eyes", 7.0, "normal")][0], M[(eyes["angle"], 7.0, "normal")][0])
    top = wedge_max_t_over_s(depth, (x_r - wl) / S, x_r / S)
    if top is None:
        top = float(eyes["apex"][1])
    b2 = oy + S * (top + GAP_M) + M[(eyes["angle"], 7.0, "normal")][2]
    add_text(left["texts"], x_r, b2 + LEAD, "eyes", ha="right")
    add_text(left["texts"], x_r, b2, eyes["angle"], ha="right", color="slatedeep")
    phi = min((depth["theta"] - depth["half"], depth["theta"] + depth["half"]), key=lambda a: float(np.sin(a)))
    cs = float(depth["apex"][0] + depth["length"] * np.cos(phi))
    ct = float(depth["apex"][1] + depth["length"] * np.sin(phi))
    if abs(ct - float(depth["t"].min())) > 1e-12:
        raise SystemExit("the depth wedge's lowest point is not its lower corner")
    b1 = oy + S * (ct - GAP_M) - M[("depth", 7.0, "normal")][1]
    add_text(left["texts"], S * cs, b1, "depth")
    add_text(left["texts"], S * cs, b1 - LEAD, depth["angle"], color="slatedeep")
    xr = S * (float(rear["s"].max()) + GAP_M)
    asc = M[("rear phone", 7.0, "normal")][1]
    desc = M[(rear["angle"], 7.0, "normal")][2]
    b1 = oy + S * float(rear["apex"][1]) - (asc - LEAD - desc) / 2.0
    add_text(left["texts"], xr, b1, "rear phone", ha="left")
    add_text(left["texts"], xr, b1 - LEAD, rear["angle"], ha="left", color="slatedeep")
    for w in left["wedges"]:
        left["s_lo"] = min(left["s_lo"], float(w["s"].min()) - w["step"])
        left["s_hi"] = max(left["s_hi"], float(w["s"].max()) + w["step"])
        left["t_lo"] = min(left["t_lo"], float(w["t"].min()) - w["step"])
        left["t_hi"] = max(left["t_hi"], float(w["t"].max()) + w["step"])
    wedge_top = oy + S * left["t_hi"]

    # (c) back view: the two heights as dimensions. From behind, the head box top and the phone top are both visible
    # edges; from the front, the phone hides the head box top.
    back = views[2]
    oy = back["oy"]
    z_head, z_env = d["extents"]["head_top"], d["extents"]["envelope_top"]
    t_head, t_env = dim_texts(d)
    h7 = max(M[(t, 7.0, "normal")][1] + M[(t, 7.0, "normal")][2] for t in (t_head, t_env))
    w1 = M[(t_head, 7.0, "normal")][0]
    q1 = max_s_in_t(back["prims"], z_head / 2.0 - w1 / (2.0 * S), z_head / 2.0 + w1 / (2.0 * S))
    d1 = max(S * q1 + DIM_GAP + h7 + DIM_PAD, S * back["s_hi"] + DIM_GAP)
    d2 = d1 + DIM_GAP + h7
    for x, z, text in ((d1, z_head, t_head), (d2, z_env, t_env)):
        add_line(back["lines"], [(x, oy), (x, oy + S * z)], "slatedeep", DIM_LW)
        for y in (oy, oy + S * z):
            add_line(back["lines"], [(x - TICK, y - TICK), (x + TICK, y + TICK)], "ink", TICK_LW)
        add_text(back["texts"], x - DIM_PAD, oy + S * z / 2.0, text, ha="center", va="bottom", rotation=90)
    for z, x in ((0.0, d2), (z_env, d2), (z_head, d1)):
        q = max_s_in_t(back["prims"], z - EXT_HALF_M, z + EXT_HALF_M)
        add_line(back["lines"], [(S * q + DIM_PAD, oy + S * z), (x + DIM_PAD, oy + S * z)], "slate", EXT_LW)

    # (c) back view: the scale bar
    half = S * BAR_M / 2.0
    add_line(back["lines"], [(-half, BAR_Y), (half, BAR_Y)], "ink", BAR_LW)
    for x in (-half, half):
        add_line(back["lines"], [(x, BAR_Y - BAR_TICK), (x, BAR_Y + BAR_TICK)], "ink", TICK_LW)
    add_text(back["texts"], 0.0, BAR_LABEL_Y, BAR_TEXT, va="bottom")

    # slots: content plus margins, widened to the header if it is the wider
    for v in views:
        spans = [it["span"] for it in v["texts"] + v["lines"]]
        lo = min([S * v["s_lo"] - PAD_IN] + [sp[0] for sp in spans])
        hi = max([S * v["s_hi"] + PAD_IN] + [sp[1] for sp in spans])
        header = (M[(v["letter"], 8.0, "bold")][0] + LETTER_GAP
                  + max(M[(v["title"], 7.0, "normal")][0], M[(TAG, 7.0, "normal")][0]))
        if hi - lo < header:
            extra = (header - (hi - lo)) / 2.0
            lo, hi = lo - extra, hi + extra
        v.update(lo=lo, hi=hi, width=hi - lo, header_w=header)
    total = sum(v["width"] for v in views)
    gap = (C.WIDE - total) / (len(views) + 1)
    x = gap
    for v in views:
        v["slot_left"] = x
        v["cx"] = x - v["lo"]
        x += v["width"] + gap

    top_in = max(v["geom_top"] for v in views)
    hb2 = top_in + HEADER_GAP + M[(TAG, 7.0, "normal")][2]
    hb1 = hb2 + LEAD
    head_asc = max(max(M[(v["letter"], 8.0, "bold")][1], M[(v["title"], 7.0, "normal")][1]) for v in views)
    H = math.ceil((hb1 + head_asc + TOP_PAD) * 8.0) / 8.0

    for v in views:
        v["px"] = (math.floor(C.DPI * (v["cx"] + S * v["s_lo"] - PAD_IN)),
                   math.ceil(C.DPI * (v["cx"] + S * v["s_hi"] + PAD_IN)),
                   math.floor(C.DPI * (v["oy"] + S * v["t_lo"] - PAD_IN)),
                   math.ceil(C.DPI * (v["oy"] + S * v["t_hi"] + PAD_IN)))
        cx = v["cx"]
        for t in v["texts"]:
            x0, x1, y0, y1 = t["span"]
            texts.append(dict(t, x=t["x"] + cx, span=(x0 + cx, x1 + cx, y0, y1)))
        for ln in v["lines"]:
            x0, x1, y0, y1 = ln["span"]
            lines.append(dict(ln, points=[(px + cx, py) for px, py in ln["points"]], span=(x0 + cx, x1 + cx, y0, y1)))
        wl = M[(v["letter"], 8.0, "bold")][0]
        add_text(texts, v["slot_left"], hb1, v["letter"], size=8.0, weight="bold", ha="left")
        add_text(texts, v["slot_left"] + wl + LETTER_GAP, hb1, v["title"], ha="left")
        add_text(texts, v["slot_left"] + wl + LETTER_GAP, hb2, TAG, ha="left", color="slate")

    ramps = d["tints"]["ramps"]
    entries = key_entries()
    col_w = [SWATCH_TEXT + max(M[(t, 7.0, "normal")][0] for _, t in col) for col in entries]
    key_w = sum(col_w) + KEY_GAP * (len(col_w) - 1)
    x = (C.WIDE - key_w) / 2.0
    for col, w in zip(entries, col_w):
        for (cls, t), row in zip(col, KEY_ROWS):
            rects.append({"x": x, "y": row + CAP_HALF - SWATCH / 2.0, "w": SWATCH, "h": SWATCH,
                          "fill": ramps[cls][1], "edge": "slate" if cls == "phone" else "ink", "lw": 0.5})
            add_text(texts, x + SWATCH_TEXT, row, t, ha="left")
        x += w + KEY_GAP
    prov = provenance(d)
    for t, y in zip(prov, PROVENANCE_Y):
        add_text(texts, C.WIDE / 2.0, y, t, va="bottom", color="slate")

    margin = spec["min_margin_frac"] * (H - FRAME_BOTTOM)
    fill_h = total / C.WIDE
    fill_v = (top_in - Y_BASE) / (H - FRAME_BOTTOM)
    fill = max(fill_h, fill_v)
    fill_lo, fill_hi = spec["frame_fill"]
    problems = []
    if gap < max(0.125, margin):
        problems.append(f"gap between views {gap:.3f} in is under {max(0.125, margin):.3f} in")
    if not fill_lo <= fill <= fill_hi:
        problems.append(f"frame fill {fill:.3f} outside {spec['frame_fill']}")
    if H - max(top_in, wedge_top) < margin:
        problems.append(f"top margin {H - max(top_in, wedge_top):.3f} in under {margin:.3f} in")
    if min(v["geom_bottom"] for v in views) - FRAME_BOTTOM < margin:
        problems.append("bottom margin under the plate minimum")
    for i, a in enumerate(views):
        for b in views[i + 1:]:
            if min(a["px"][1], b["px"][1]) > max(a["px"][0], b["px"][0]) and \
                    min(a["px"][3], b["px"][3]) > max(a["px"][2], b["px"][2]):
                problems.append(f"rasters of {a['name']} and {b['name']} overlap")
    for t in prov:
        if M[(t, 7.0, "normal")][0] > PROVENANCE_MAX:
            problems.append(f"provenance line {M[(t, 7.0, 'normal')][0]:.3f} in wide: {t[:40]!r}")
    if key_w > PROVENANCE_MAX:
        problems.append(f"key {key_w:.3f} in wide")
    record = {"height_in": H, "width_in": C.WIDE, "scale_in_per_m": S, "gap_in": gap, "fill": fill,
              "fill_horizontal": fill_h, "fill_vertical": fill_v, "frame_fill": spec["frame_fill"],
              "margin_in": margin, "ground_in": Y_BASE, "frame_bottom_in": FRAME_BOTTOM,
              "slot_left_in": [v["slot_left"] for v in views], "slot_width_in": [v["width"] for v in views],
              "geometry_top_in": top_in, "header_baselines_in": [hb1, hb2], "left_wedge_top_in": wedge_top,
              "left_wedge_overlay": ("the side view's rear-phone wedge rises above the headers' tag baseline; the "
                                     "header is left-aligned in its slot and every vector artist is checked to lie on "
                                     "unrendered pixels"),
              "dimensions_in": {"inner": d1, "outer": d2, "label_band_max_s_m": q1}, "key_width_in": key_w}
    if problems:
        for problem in problems:
            print(f"{STEM}: layout: {problem}", file=sys.stderr)
        raise SystemExit(1)
    return {"H": H, "views": views, "texts": texts, "lines": lines, "rects": rects, "record": record}


# ---------------------------------------------------------------------------------------------------------------------
# Ray casting (orthographic rays along -depth; the visible point is the largest depth)
# ---------------------------------------------------------------------------------------------------------------------
def _sphere(ws, wt, cz, r):
    q = r * r - ws * ws - wt * wt
    hit = q >= 0.0
    dz = np.sqrt(np.where(hit, q, 0.0))
    lam = np.where(hit, cz + dz, -np.inf)
    return hit, lam, np.stack([ws, wt, dz], axis=-1) / r


def _cylinder(ws, wt, cz, a, r, h):
    A = 1.0 - a[2] * a[2]
    if A < 1e-12:
        return None
    wa = ws * a[0] + wt * a[1]
    B = -2.0 * a[2] * wa
    Cc = ws * ws + wt * wt - wa * wa - r * r
    disc = B * B - 4.0 * A * Cc
    ok = disc >= 0.0
    zeta = (-B + np.sqrt(np.where(ok, disc, 0.0))) / (2.0 * A)
    u = wa + zeta * a[2]
    hit = ok & (np.abs(u) <= h)
    lam = np.where(hit, cz + zeta, -np.inf)
    return hit, lam, np.stack([ws - u * a[0], wt - u * a[1], zeta - u * a[2]], axis=-1) / r


def _union(parts):
    hit = np.zeros(parts[0][0].shape, dtype=bool)
    lam = np.full(parts[0][1].shape, -np.inf)
    nrm = np.zeros(parts[0][2].shape)
    for h_, l_, n_ in parts:
        upd = h_ & (l_ > lam)
        hit |= h_
        lam = np.where(upd, l_, lam)
        nrm[upd] = n_[upd]
    return hit, lam, nrm


def _box(ws, wt, cz, R, half):
    o = [R[0, k] * ws + R[1, k] * wt for k in range(3)]     # local coordinates of (s, t, cz)
    dv = R[2, :]                                            # local direction of +depth
    lower = np.full(ws.shape, -np.inf)
    upper = np.full(ws.shape, np.inf)
    face = np.zeros(ws.shape, dtype=np.int64)
    inside = np.ones(ws.shape, dtype=bool)
    for k in range(3):
        if abs(dv[k]) < 1e-12:
            inside &= np.abs(o[k]) <= half[k]
            continue
        za, zb = (-half[k] - o[k]) / dv[k], (half[k] - o[k]) / dv[k]
        lower = np.maximum(lower, np.minimum(za, zb))
        hi_k = np.maximum(za, zb)
        better = hi_k < upper
        face = np.where(better, k, face)
        upper = np.where(better, hi_k, upper)
    hit = inside & (lower <= upper) & np.isfinite(upper)
    lam = np.where(hit, cz + upper, -np.inf)
    sign = np.sign(dv)[face]
    return hit, lam, R.T[face] * sign[..., None]


def cast(p: dict, Sg, Tg):
    c, R, size = p["c"], p["R"], p["size"]
    ws, wt = Sg - c[0], Tg - c[1]
    if p["kind"] == "sphere":
        return _sphere(ws, wt, c[2], size[0])
    if p["kind"] == "capsule":
        r, h = size[0], size[1]
        a = R[:, 2]
        parts = [_sphere(ws - sg * h * a[0], wt - sg * h * a[1], c[2] + sg * h * a[2], r) for sg in (1.0, -1.0)]
        side = _cylinder(ws, wt, c[2], a, r, h)
        if side is not None:
            parts.append(side)
        return _union(parts)
    return _box(ws, wt, c[2], R, size[:3])


def covered(hits: dict, labels, ii, jj):
    """Whether geom labels[k] covers pixel (ii[k], jj[k]), hidden or not."""
    out = np.zeros(labels.shape, dtype=bool)
    for lab in np.unique(labels):
        sel = labels == lab
        i0, i1, j0, j1, hit = hits[int(lab)]
        pi, pj = ii[sel], jj[sel]
        inside = (pi >= i0) & (pi < i1) & (pj >= j0) & (pj < j1)
        res = np.zeros(pi.shape, dtype=bool)
        res[inside] = hit[pi[inside] - i0, pj[inside] - j0]
        out[sel] = res
    return out


def stroke(seed, width_px: float, edge_depth=None):
    """Coverage of a stroke `width_px` wide centred on the edges marked by seed pixel pairs. Given edge_depth (the
    depth of each seed's edge), also returns the edge depth of the nearest seed at every pixel (-inf beyond reach)."""
    from scipy import ndimage

    cov = np.zeros(seed.shape, dtype=np.float32)
    at = None if edge_depth is None else np.full(seed.shape, -np.inf)
    if seed.any():
        ii, jj = np.nonzero(seed)
        m = int(math.ceil(width_px / 2.0)) + 2
        i0, i1 = max(int(ii.min()) - m, 0), min(int(ii.max()) + m + 1, seed.shape[0])
        j0, j1 = max(int(jj.min()) - m, 0), min(int(jj.max()) + m + 1, seed.shape[1])
        if at is None:
            dist = ndimage.distance_transform_edt(~seed[i0:i1, j0:j1])
        else:
            dist, (ni, nj) = ndimage.distance_transform_edt(~seed[i0:i1, j0:j1], return_indices=True)
            at[i0:i1, j0:j1] = edge_depth[i0:i1, j0:j1][ni, nj]
        cov[i0:i1, j0:j1] = np.clip(width_px / 2.0 - dist, 0.0, 1.0)
    return cov if at is None else (cov, at)


def drop_coincident(seed, seed_depth, other_seed, other_depth):
    """Seed pixels with no edge of other_seed nearer to the viewer within COINCIDE_PX of them."""
    from scipy import ndimage

    r = int(math.floor(COINCIDE_PX))
    di, dj = np.mgrid[-r:r + 1, -r:r + 1]
    disc = di * di + dj * dj <= COINCIDE_PX * COINCIDE_PX
    near = ndimage.maximum_filter(np.where(other_seed, other_depth, -np.inf), footprint=disc, mode="constant",
                                  cval=-np.inf)
    return seed & ~(near > seed_depth)


def rgb(hexstr: str) -> np.ndarray:
    h = hexstr.lstrip("#")
    return np.array([int(h[k:k + 2], 16) for k in (0, 2, 4)], dtype=np.float32) / 255.0


def render_view(v: dict, d: dict, tk) -> dict:
    P = C.palette()
    ramps = d["tints"]["ramps"]
    px0, px1, py0, py1 = v["px"]
    W, Hh = (px1 - px0) * SS, (py1 - py0) * SS
    sx = (px0 / C.DPI + (np.arange(W) + 0.5) / BUF - v["cx"]) / S
    ty = (py1 / C.DPI - (np.arange(Hh) + 0.5) / BUF - v["oy"]) / S
    neg_ty = -ty

    def crop(s_lo, s_hi, t_lo, t_hi):
        return (int(np.searchsorted(neg_ty, -t_hi)), int(np.searchsorted(neg_ty, -t_lo, side="right")),
                int(np.searchsorted(sx, s_lo)), int(np.searchsorted(sx, s_hi, side="right")))

    if v["prims"][-1]["label"] != -2 or any(p["label"] < 0 for p in v["prims"][:-1]):
        raise SystemExit("the phone envelope must be the last primitive and the only one with a negative label")
    depth = np.full((Hh, W), -np.inf)
    label = np.full((Hh, W), -1, dtype=np.int16)
    normal = np.zeros((Hh, W, 3), dtype=np.float32)
    hits = {}
    for p in v["prims"]:
        lo, hi = prim_extent(p)
        i0, i1, j0, j1 = crop(lo[0], hi[0], lo[1], hi[1])
        if not (0 < j0 < j1 < W and 0 < i0 < i1 < Hh):
            raise SystemExit(f"{v['name']}: primitive {p['label']} leaves its raster")
        Sg, Tg = np.meshgrid(sx[j0:j1], ty[i0:i1])
        hit, lam, nrm = cast(p, Sg, Tg)
        hits[p["label"]] = (i0, i1, j0, j1, hit)
        sub_label = label[i0:i1, j0:j1]
        sub_normal = normal[i0:i1, j0:j1]
        sub_depth = depth[i0:i1, j0:j1]
        upd = hit & (lam > sub_depth)          # the phone envelope takes the same depth test as the geoms
        sub_depth[upd] = lam[upd]
        sub_label[upd] = p["label"]
        sub_normal[upd] = nrm[upd]

    key = np.array(tk.PLATE_SPEC["key_light_camera"], dtype=float)
    key = (key / np.linalg.norm(key)).astype(np.float32)
    lit = np.clip(normal @ key, 0.0, 1.0)
    tone = np.minimum(np.floor((1.0 - lit) * 4.0), 3).astype(np.int64)

    geo = label >= 0
    gst = label == -2
    cos_c = math.cos(math.radians(tk.PLATE_SPEC["crease_deg"]))
    sil_seed = np.zeros((Hh, W), dtype=bool)
    crease_seed = np.zeros((Hh, W), dtype=bool)
    ghost_seed = np.zeros((Hh, W), dtype=bool)
    sil_depth = np.full((Hh, W), -np.inf)       # depth of the nearer surface at each seed's edge
    ghost_depth = np.full((Hh, W), -np.inf)
    for axis in (0, 1):
        if axis == 0:
            a_sl, b_sl = (slice(0, -1), slice(None)), (slice(1, None), slice(None))
        else:
            a_sl, b_sl = (slice(None), slice(0, -1)), (slice(None), slice(1, None))
        la, lb = label[a_sl], label[b_sl]
        ga, gb = geo[a_sl], geo[b_sl]
        ha, hb = gst[a_sl], gst[b_sl]
        diff = ga & gb & (la != lb)
        inter = np.zeros(diff.shape, dtype=bool)
        if diff.any():
            ii, jj = np.nonzero(diff)
            bi, bj = (ii + 1, jj) if axis == 0 else (ii, jj + 1)
            inter[ii, jj] = covered(hits, la[ii, jj], bi, bj) & covered(hits, lb[ii, jj], ii, jj)
        # where a geom meets the envelope, the envelope is the nearer surface exactly when the geom runs on under it:
        # the edge is then the envelope's outline, not the geom's silhouette
        mixed = (ha & gb) | (ga & hb)
        over = np.zeros(mixed.shape, dtype=bool)
        if mixed.any():
            ii, jj = np.nonzero(mixed)
            bi, bj = (ii + 1, jj) if axis == 0 else (ii, jj + 1)
            first = ha[ii, jj]
            over[ii, jj] = covered(hits, np.where(first, lb[ii, jj], la[ii, jj]),
                                   np.where(first, ii, bi), np.where(first, jj, bj))
        sil = ((ga ^ gb) & ~over) | (diff & ~inter)
        dot = np.einsum("ijk,ijk->ij", normal[a_sl], normal[b_sl])
        crease = ga & gb & (dot < cos_c) & ((la == lb) | inter)
        ghost = (ha & (lb == -1)) | ((la == -1) & hb) | over
        for seed, edge in ((sil_seed, sil), (crease_seed, crease), (ghost_seed, ghost)):
            seed[a_sl] |= edge
            seed[b_sl] |= edge
        near = np.maximum(depth[a_sl], depth[b_sl])
        for acc, edge in ((sil_depth, sil), (ghost_depth, ghost)):
            for sl in (a_sl, b_sl):
                acc[sl] = np.where(edge, np.maximum(acc[sl], near), acc[sl])
    # a silhouette within COINCIDE_PX of a nearer phone outline (or the reverse) is the same edge seen twice: in the
    # iso view the head's back top edge projects a tenth of a pixel above the phone's, and the head's sub-pixel sliver
    # would otherwise leave a row of dots along the phone; only the nearer outline is drawn
    sil_keep = drop_coincident(sil_seed, sil_depth, ghost_seed, ghost_depth)
    ghost_keep = drop_coincident(ghost_seed, ghost_depth, sil_seed, sil_depth)
    coincident = {"silhouette": int((sil_seed & ~sil_keep).sum()), "envelope": int((ghost_seed & ~ghost_keep).sum())}
    sil_seed, ghost_seed = sil_keep, ghost_keep
    sil_cov, sil_at = stroke(sil_seed, SIL_PX, sil_depth)
    crease_cov = stroke(crease_seed, CREASE_PX) * geo
    ghost_cov, ghost_at = stroke(ghost_seed, GHOST_PX, ghost_depth)
    # every line is composited at the depth of its edge: the envelope hides the geom lines behind it, a nearer geom
    # hides the envelope's outline, and where both lines are drawn the nearer edge's line goes on top
    sil_cov[gst & (depth > sil_at)] = 0.0
    ghost_cov[geo & (depth > ghost_at)] = 0.0
    ink_on_top = sil_at >= ghost_at

    bg = label == -1
    w_inside = np.zeros((Hh, W), dtype=bool)
    w_cov = np.zeros((Hh, W), dtype=np.float32)
    for w in v["wedges"]:
        margin = (WEDGE_HALF_PX + 2.0) / PX_PER_M + w["step"]
        i0, i1, j0, j1 = crop(float(w["s"].min()) - margin, float(w["s"].max()) + margin,
                              float(w["t"].min()) - margin, float(w["t"].max()) + margin)
        if not (0 < j0 < j1 < W and 0 < i0 < i1 < Hh):
            raise SystemExit(f"wedge {w['label']} leaves its raster")
        Sg, Tg = np.meshgrid(sx[j0:j1], ty[i0:i1])
        ds, dt = Sg - w["apex"][0], Tg - w["apex"][1]
        rho = np.hypot(ds, dt)
        delta = (np.arctan2(dt, ds) - w["theta"] + np.pi) % (2.0 * np.pi) - np.pi
        R, h = w["length"], w["half"]
        inside = (rho <= R) & (np.abs(delta) <= h)

        def ray(phi):
            ux, uy = math.cos(phi), math.sin(phi)
            tau = np.clip(ds * ux + dt * uy, 0.0, R)
            return np.hypot(ds - tau * ux, dt - tau * uy), tau

        d_a, tau_a = ray(w["theta"] - h)
        d_b, tau_b = ray(w["theta"] + h)
        d_arc = np.where(np.abs(delta) <= h, np.abs(rho - R), np.inf)
        dist = np.minimum(np.minimum(d_a, d_b), d_arc)
        cov = np.clip(WEDGE_HALF_PX + 0.5 - dist * PX_PER_M, 0.0, 1.0)
        if w["style"] == "dashed":
            path = 2.0 * R + 2.0 * h * R
            n = max(round(path / ((sum(DASH_PT) / 72.0) / S)), 1)
            period = path / n
            dash = period * DASH_PT[0] / sum(DASH_PT)
            which = np.argmin(np.stack([d_a, d_arc, d_b]), axis=0)
            param = np.choose(which, [tau_a, R + R * (np.clip(delta, -h, h) + h), path - tau_b])
            cov = cov * (((param + dash / 2.0) % period) < dash)
        w_inside[i0:i1, j0:j1] |= inside
        w_cov[i0:i1, j0:j1] = np.maximum(w_cov[i0:i1, j0:j1], cov)

    img = np.ones((Hh, W, 3), dtype=np.float32)

    def blend(cov, color):
        sel = cov > 0
        c = cov[sel][:, None].astype(np.float32)
        img[sel] = img[sel] * (1.0 - c) + color * c

    ghost_lut = np.array([rgb(hx) for hx in ramps["phone"]], dtype=np.float32)
    lut = np.array([rgb(ramps[cls][k]) for cls in CLASSES for k in range(4)], dtype=np.float32)
    cls_of = np.array([CLASSES.index(g["class"]) for g in d["geoms"]], dtype=np.int64)
    img[w_inside & bg] = ghost_lut[1]
    blend(w_cov * bg, rgb(P["slatedeep"]))
    img[gst] = ghost_lut[tone[gst]]
    img[geo] = lut[cls_of[label[geo]] * 4 + tone[geo]]
    blend(crease_cov, rgb(P["slatedeep"]))
    blend(ghost_cov * ink_on_top, rgb(P["slate"]))
    blend(sil_cov, rgb(P["ink"]))
    blend(ghost_cov * ~ink_on_top, rgb(P["slate"]))

    h2, w2 = Hh // SS, W // SS
    image = np.rint(img.reshape(h2, SS, w2, SS, 3).mean(axis=(1, 3)) * 255.0).astype(np.uint8)
    subject = (label != -1).reshape(h2, SS, w2, SS).any(axis=(1, 3))
    wedge = (w_inside | (w_cov > 0)).reshape(h2, SS, w2, SS).any(axis=(1, 3))
    per_geom = np.bincount(label[geo].astype(np.int64), minlength=len(d["geoms"]))
    class_px = {cls: int(sum(per_geom[k] for k, g in enumerate(d["geoms"]) if g["class"] == cls)) for cls in CLASSES}
    problems = [f"{v['name']}: class {cls} has no visible pixel" for cls, n in class_px.items() if n == 0]
    stats = {"supersampled_px": [W, Hh], "class_px": class_px, "ghost_px": int((label == -2).sum()),
             "silhouette_seed_px": int(sil_seed.sum()), "crease_seed_px": int(crease_seed.sum()),
             "coincident_seed_px_dropped": coincident}
    return {"image": image, "subject": subject, "wedge": wedge, "stats": stats, "problems": problems}


# ---------------------------------------------------------------------------------------------------------------------
# Drawing and checks
# ---------------------------------------------------------------------------------------------------------------------
def draw(L: dict, renders: list[dict]):
    from matplotlib.patches import Rectangle

    P = C.palette()
    fig = D.figure(C.WIDE, L["H"])
    fig.set_dpi(C.DPI)
    fig.suppressComposite = True
    ax = D.inch_axes(fig, 0.0, 0.0, C.WIDE, L["H"])
    for v, r in zip(L["views"], renders):
        px0, px1, py0, py1 = v["px"]
        ax.imshow(r["image"], extent=(px0 / C.DPI + EPS_IN, px1 / C.DPI - EPS_IN, py0 / C.DPI - EPS_IN,
                                      py1 / C.DPI - 2.0 * EPS_IN),
                  interpolation="none", aspect="auto", resample=False, origin="upper", zorder=0)
    ax.set_xlim(0.0, C.WIDE)
    ax.set_ylim(0.0, L["H"])
    for ln in L["lines"]:
        D.line(ax, ln["points"], ls=D.SOLID, color=ln["color"], lw=ln["lw"])
    for rc in L["rects"]:
        ax.add_patch(Rectangle((rc["x"], rc["y"]), rc["w"], rc["h"], facecolor=rc["fill"], edgecolor=P[rc["edge"]],
                               lw=rc["lw"], clip_on=False, zorder=3))
    for t in L["texts"]:
        D.text(ax, t["x"], t["y"], t["s"], ha=t["ha"], va=t["va"], color=t["color"], size=t["size"],
               fontweight=t["weight"], rotation=t["rotation"], rotation_mode="anchor", zorder=4)
    return fig


def page_size(L: dict) -> tuple[int, int]:
    return round(L["H"] * C.DPI), round(C.WIDE * C.DPI)


def vector_regions(fig, L: dict, renders: list[dict]):
    """Every text, line and swatch must sit on pixels the renders left white; returns problems and their mask."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    Hpx, Wpx = page_size(L)
    page = np.full((Hpx, Wpx), 255, dtype=np.uint8)
    for v, r in zip(L["views"], renders):
        px0, px1, py0, py1 = v["px"]
        page[Hpx - py1:Hpx - py0, px0:px1] = r["image"].min(axis=2)
    mask = np.zeros((Hpx, Wpx), dtype=bool)
    problems = []
    ax = fig.axes[0]
    artists = ([(t, 0.0, t.get_text()) for t in ax.texts] + [(ln, ln.get_linewidth(), "line") for ln in ax.lines]
               + [(p, p.get_linewidth(), "swatch") for p in ax.patches])
    for art, lw, name in artists:
        bb = art.get_window_extent(renderer)
        pad = lw * C.DPI / 72.0 / 2.0
        c0, c1 = max(math.floor(bb.x0 - pad), 0), min(math.ceil(bb.x1 + pad), Wpx)
        r0, r1 = max(Hpx - math.ceil(bb.y1 + pad), 0), min(Hpx - math.floor(bb.y0 - pad), Hpx)
        if (page[r0:r1, c0:c1] != 255).any():
            problems.append(f"vector artist on rendered pixels: {name[:40]!r}")
        mask[max(r0 - 3, 0):r1 + 3, max(c0 - 3, 0):c1 + 3] = True
    return problems, mask


def verify_png(path: Path, L: dict, renders: list[dict], vmask, d: dict):
    """The saved PNG: size, dpi, white corners, every view copied pixel for pixel, nothing stray, and the
    silhouette's width on the page."""
    from PIL import Image
    from scipy import ndimage

    problems = []
    with Image.open(path) as im:
        mode, size, dpi = im.mode, im.size, im.info.get("dpi", (0.0, 0.0))
        a = np.asarray(im.convert("RGB"), dtype=np.int16)
    Hpx, Wpx = page_size(L)
    if mode != "RGB":
        problems.append(f"PNG mode {mode}")
    if size != (Wpx, Hpx):
        problems.append(f"PNG size {size}, expected {(Wpx, Hpx)}")
    if any(abs(float(x) - C.DPI) > 0.01 for x in dpi):
        problems.append(f"PNG dpi {dpi}")
    if any((a[r, c] != 255).any() for r in (0, -1) for c in (0, -1)):
        problems.append("a PNG corner is not white")
    subject = np.zeros((Hpx, Wpx), dtype=bool)
    max_diff = {}
    for v, r in zip(L["views"], renders):
        px0, px1, py0, py1 = v["px"]
        region = (slice(Hpx - py1, Hpx - py0), slice(px0, px1))
        diff = np.abs(a[region] - r["image"].astype(np.int16)).max(axis=2)
        outside = ~vmask[region]
        max_diff[v["name"]] = int(diff[outside].max()) if outside.any() else 0
        if max_diff[v["name"]] > 1:
            problems.append(f"{v['name']}: PNG differs from the render by {max_diff[v['name']]}")
        subject[region] |= r["subject"] | r["wedge"]
    allowed = vmask | ndimage.binary_dilation(subject, structure=np.ones((11, 11), dtype=bool))
    stray = int(((a < 255).any(axis=2) & ~allowed).sum())
    if stray:
        problems.append(f"{stray} non-white PNG pixels outside the views and the vector artists")
    width = silhouette_width(a, L, d)
    if abs(width - SIL_PT / 72.0 * C.DPI) > 1.0:
        problems.append(f"silhouette prints {width:.2f} px wide, not {SIL_PT / 72.0 * C.DPI:.2f}")
    return problems, {"max_diff_outside_vectors": max_diff, "stray_px": stray, "silhouette_width_px": width,
                      "silhouette_width_expected_px": SIL_PT / 72.0 * C.DPI}


def silhouette_width(a, L: dict, d: dict) -> float:
    """Ink-equivalent width (600 dpi pixels) of the front view's torso silhouette at z = SIL_CHECK[0]."""
    P = C.palette()
    front = L["views"][1]
    Hpx = a.shape[0]
    z, s = SIL_CHECK
    row = math.floor(Hpx - (front["oy"] + S * z) * C.DPI)
    x_edge = (front["cx"] + S * s) * C.DPI
    inside = rgb(d["tints"]["ramps"]["unactuated"][1]).astype(float)
    white = np.ones(3)
    ink = rgb(P["ink"]).astype(float)
    total = 0.0
    for col in range(round(x_edge) - 20, round(x_edge) + 21):
        bg = inside if col + 0.5 < x_edge else white
        total += float(np.mean((bg - a[row, col] / 255.0) / (bg - ink)))
    return total


# ---------------------------------------------------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------------------------------------------------
def tidy(value):
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        x = round(float(value), 9)
        return 0.0 if x == 0.0 else x
    if isinstance(value, np.ndarray):
        return tidy(value.tolist())
    if isinstance(value, dict):
        return {str(k): tidy(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [tidy(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted(tidy(v) for v in value)
    return value


def raw_record(d: dict, L: dict, renders: list[dict], verification: dict) -> dict:
    views = []
    for v, r in zip(L["views"], renders):
        views.append({"panel": v["letter"], "view": v["name"], "title": v["title"],
                      "toward": d["views_src"][v["name"]][0], "up": d["views_src"][v["name"]][1], "basis": v["B"],
                      "origin_in": [v["cx"], v["oy"]], "slot_in": [v["slot_left"], v["width"]],
                      "raster_px_600dpi": v["px"], "extent_m": {"s": [v["s_lo"], v["s_hi"]],
                                                                "t": [v["t_lo"], v["t_hi"]]},
                      "stats": r["stats"]})
    wedges = [{"label": w["label"], "cameras": list(w["cameras"]), "apex_side_view_m": w["apex"],
               "theta_deg": math.degrees(w["theta"]), "fovy_deg": w["fovy_deg"], "length_m": w["length"],
               "style": w["style"]} for w in L["views"][0]["wedges"]]
    ext = d["extents"]
    render_mm = {"phone_top_mm": 1000.0 * ext["envelope_top"], "head_top_mm": 1000.0 * ext["head_top"],
                 "shoulders_mm": 2000.0 * ext["half_span_y"], "front_back_mm": 1000.0 * (ext["front_x"] - ext["back_x"])}
    return tidy({
        "figure": STEM,
        "commit": C.ANCHOR,
        "honesty": ("digital render of repository geometry: the MJCF primitives of assets/tk1.xml at qpos0 and the "
                    "phone envelope of cad/phone.py; simulation model only, no hardware; not a photograph"),
        "sources": {rel: d["sha"][rel] for rel in SOURCES},
        "mjcf": {"path": MJCF, "lines": MJCF_LINES, "counts": d["counts"], "qpos0": d["qpos0"], "free": d["free"],
                 "hinges": d["hinges"]},
        "geoms": [{k: g[k] for k in ("index", "name", "body", "joint", "kind", "class", "part", "pos", "mat", "size")}
                  for g in d["geoms"]],
        "cameras": d["cameras"],
        "phone": d["phone_record"],
        "views": views,
        "wedges": wedges,
        "wedge_note": "wedge lengths are arbitrary; a wedge shows a camera's vertical field of view (fovy), not a range",
        "tints": d["tints"]["record"],
        "membership": d["membership"],
        "membership_rule": "a geom takes the actuator model of the joint that moves its body; the free root is "
                           "unactuated; neck and gripper joints are STS3215 bus servos",
        "extents_m": ext,
        "repository_text_vs_render": {
            "docs/plan.md": d["plan"], "render": render_mm,
            "note": ("docs/plan.md's prose sizes are the repository's own text; the render reports the MJCF primitives "
                     "at qpos0 and the phone envelope. The phone-top height agrees to 1 mm; the head top, the width "
                     "across the shoulders and the front-to-back depth differ.")},
        "layout": L["record"],
        "verification": verification,
    })


def plate_record(d: dict, L: dict, tk) -> dict:
    import platform

    import matplotlib
    import mujoco
    import PIL
    import scipy

    spec = tk.PLATE_SPEC
    ramps = d["tints"]["ramps"]
    return tidy({
        "schema": "tk-plate/1",
        "figure": STEM,
        "type": "P8",
        "honesty": "digital render of repository geometry; not a photograph",
        "sources": [{"repo": "tk1", "commit": C.ANCHOR, "path": rel, "sha256": d["sha"][rel], "licence": "original"}
                    for rel in PLATE_SOURCES],
        "pose": {"qpos0": d["qpos0"], "joints_rad": 0.0, "root_qpos": d["qpos0"][:7]},
        "camera": {"projection": "orthographic", "hero_view": "iso", "up": [0.0, 0.0, 1.0], "fovy": None,
                   "views": [{"panel": v["letter"], "view": v["name"], "toward": d["views_src"][v["name"]][0],
                              "up": d["views_src"][v["name"]][1]} for v in L["views"]],
                   "scale_in_per_m": S},
        "lights": {"key_camera": spec["key_light_camera"], "fill": 0.0, "ambient": 0.0, "specular": 0.0,
                   "note": "posterised plates use the key only"},
        "tones": {"neutral": ramps["unactuated"], "classes": {cls: ramps[cls] for cls in CLASSES[:6]},
                  "ghost": ramps["phone"]},
        "edges": {"crease_deg": spec["crease_deg"], "depth_eps_mm": None,
                  "depth_note": ("analytic primitives: silhouettes where the visible geom changes, an intersection "
                                 "or an occlusion decided by mutual coverage, so no depth threshold is used"),
                  "silhouette_pt": SIL_PT, "crease_pt": CREASE_PT, "ghost_pt": GHOST_PT},
        "colormap": None,
        "output": {"width_in": C.WIDE, "height_in": L["H"], "dpi": C.DPI, "supersample": SS, "formats": ["pdf", "png"],
                   "downsample": "2x2 box"},
        "command": COMMAND,
        "tk1_repo": "../../../robot (TK1_REPO overrides)",
        "tools": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
                  "mujoco": mujoco.__version__, "matplotlib": matplotlib.__version__, "pillow": PIL.__version__,
                  "tk_plot_style": tk.__version__},
    })


def main() -> list[Path]:
    tk = C.tk()
    d = compute(tk)
    M = text_metrics(strings(d))
    L = layout(d, M, tk)
    print(f"{STEM}: H {L['H']:.3f} in, gap {L['record']['gap_in']:.3f} in, fill {L['record']['fill']:.3f}, slots "
          + ", ".join(f"{w:.3f}" for w in L["record"]["slot_width_in"]), file=sys.stderr)
    renders = [render_view(v, d, tk) for v in L["views"]]
    problems = [p for r in renders for p in r["problems"]]
    fig = draw(L, renders)
    problems += D.check_layout(fig)
    vector_problems, vmask = vector_regions(fig, L, renders)
    problems += vector_problems
    if problems:
        for problem in problems:
            print(f"{STEM}: {problem}", file=sys.stderr)
        raise SystemExit(1)
    C.assert_all_from_anchor()
    paths = C.save(fig, STEM)
    problems, verification = verify_png(paths[1], L, renders, vmask, d)
    if problems:
        for problem in problems:
            print(f"{STEM}: {problem}", file=sys.stderr)
        raise SystemExit(1)
    print(f"{STEM}: layout clean; silhouette {verification['silhouette_width_px']:.2f} px; max diff "
          f"{verification['max_diff_outside_vectors']}", file=sys.stderr)
    C.write_json(RAW_OUT, raw_record(d, L, renders, verification))
    C.write_json(PLATE_OUT, plate_record(d, L, tk))
    return paths


if __name__ == "__main__":
    for path in main():
        print(C.paper_rel(path))
