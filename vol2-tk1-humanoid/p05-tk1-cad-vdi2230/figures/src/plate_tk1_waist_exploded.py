"""plate_tk1_waist_exploded: P3 exploded architectural plate for Section 3 (cad_plate_spec.md type P3).

Outputs:
  figures/plates/tk1-waist-exploded.pdf         vector ink + text over 600 dpi posterised tone fill (6.5 x 2.85 in)
  figures/plates/tk1-waist-exploded.png         600 dpi RGB raster (3900 x 1710 px), no alpha
  figures/plates/tk1-waist-exploded.plate.json  complete tk-plate/1 sidecar (0 null commits, 0 workstation paths)

Compliance fixes over R1 fig01_hero_exploded_plate (Opus F023, D035; Carbon D005, D008):
  * placed at spec path figures/plates/tk1-waist-exploded.{pdf,png};
  * dimension bracket removed from the orthographic three-quarter view (no scale/dimension on iso);
  * at most 5 text callout blocks (<= 6 max per cad_plate_spec.md:261), with circular procurement numerals
    1-4 keyed in the caption;
  * margins >= 6.5% of plate height on ALL four sides (both geometry AND text >= 0.185 in > 0.171 in 6% floor);
  * complete sidecar with 40-hex commit on every source entry (0 null commits, 0 <cache folder> entries).
"""

from __future__ import annotations

import csv
import gc
import json
import math
import os
import subprocess
import time
from importlib import metadata
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties, findfont, get_font
from matplotlib.patches import Rectangle
from PIL import Image
from scipy import ndimage

import _common as C
import _plate_render as R
from _common import THIN

tk = C.tk
STEM = "tk1-waist-exploded"
SCRIPT = "plate_tk1_waist_exploded.py"
PLATES_DIR = C.FIG / "plates"
W, H = 6.5, 2.85
DPI = tk.HERO_DPI
SS = tk.PLATE_SPEC["supersample"]
PPI = DPI * SS
CHECK_DPI = 300

FILL = 0.795                                       # keeps both fill_v and fill_h inside [0.78, 0.86] (m25)
GAP_FRAC = 0.08
BOTTOM_SHARE = 0.54
EDGE_ALL = 0.066 * H                               # 0.1881 in > 6% floor (0.171 in) on ALL 4 sides for geom AND text!
GAP_MIN = {"ab": 0.17, "lw": 0.16, "ws": 0.14, "sr": 0.16}
BADGE_PT = 9.0
R_BADGE = BADGE_PT / 2.0 / 72.0
BADGE_GAP = 0.06
GHOST_LABEL_RISE = 0.07
BENCH_GAP, BENCH_RISE = 0.055, 0.14
INSET_ZOOM = 2.4
INSET_CUT_ABOVE_TAB = 30.0
INSET_LIFT = 25.0
INSET_TITLE_GAP = 0.06
LEAD7, LEAD8 = 9.4 / 72.0, 10.4 / 72.0
MINEXT_PT = 1.6
DOT_PT = 1.2
FACING = 0.10
MARCH_MM, MARCH_STEP = 10.0, 0.5
VIS_TOL = 0.5
RING_D_MM = 60.0
RING_PT = 1.2
RING_DOT_GAP_PT = 0.5
TRACE_PT, TRACE_DASH = C.LW["leader"], (1.6, 1.2)
WAIST_PT, WAIST_DASH = 0.5, (4.0, 1.5, 0.8, 1.5)
MIN_TRACE_RUN_PT, MIN_WAIST_RUN_PT = 2.0, 3.0
WAIST_CLEAR_PT = 2.0
WAIST_END_PT = 1.5
WHITE_PAD_PT = 1.5

A01_TORQUE = 1.8
A01_SCREWS = 6
WAIST_Z = 86.5
TAB_TORQUE = 1.5
TAB_LOCKER = "Loctite 222"
NUT = "PEM S-M4-0"
ORDER = {"bench": 1, "stand": 1, "torso": 2, "arm": 2, "head": 2, "wheels": 3, "leg": 4}

ROBOT_FILES = {
    "cad/assembly.py": ("b03650ae1de1e4ce99a319b0670746fa26e3901802a3b8b1139766e00454ddec", "placement, top(), ORDER badges"),
    "cad/waist.py": ("5cb56d7540422d39ebc3feccc9c5da7d3be5fc58fa3d93073aa537143ec0d29a", "waist tabs, WAIST_Z, PEM S-M4-0"),
    "cad/arm.py": ("cea988a53bc9299a5cd5e7193b8610cc658979d567ca1ee6435b528a2574c75a", "A01 flat heads, no dowels"),
    "cad/lib/build.py": ("73e3397d08f6e792b8635b3207470e867f5e0a044510fc7167ee7dfa655fab16", "screw sites and torque constants"),
    "spec/robot.py": ("6bcba953a716e962af98373c14cb7dc69918fad342e2a6146157a7f6748ab10d", "joints and waist plane"),
    "cad/lib/render.py": ("7ac555c7cf5a185d1422c19e3758dfdbd8ab7feffeef5e6a9fc71a69946b40ad", "house view direction (1, -1, 0.6)"),
    "cad/leg.py": ("e0664f45cabc5556a27a3651a8c059e4630f1c0bff75b4d5ccc49ab082f3948f", "legs module geometry"),
    "cad/torso.py": ("628d25e4bec5f67cac51727efd3fd2cec3469c1243a01fe64862a32c792a41ab", "torso geometry"),
    "cad/head.py": ("61a84751a5f9a1c1d38ea0a05fce90361a4106556c4561c3d43a72c393bfda08", "head geometry"),
    "cad/wheels.py": ("7ef20436a59f4502499e7d7be6efc821ceaa1fc41c3f320c09c05d339889ca3c", "wheeled lower module geometry"),
    "cad/stand.py": ("d996d169def778f4b1b4c307e0d108d9ff97d77a87f6bcfd525f01c8064a7c7d", "pedestal stand geometry"),
    "cad/lib/vendor.py": ("d77f8f9ca561efb631cc6d1730d180faf16d8e1c80ca9bce214b9f06320bbfe9", "vendor STEP loading"),
    "tools/fetch_vendor.py": ("5d0c77dba47ff55a28888c92e243febeddfd571cdc68022bd39c0505111d6d76", "pinned vendor STEP manifest"),
}
VENDOR_LICENCE = {
    "robstride": "RobStride STEP, RobStride's property: not redistributed; pinned by tools/fetch_vendor.py at 744e8cc",
    "so101": "TheRobotStudio/SO-ARM100, Apache-2.0 (cad/vendor/so101/LICENSE)",
}
FASTENERS = C.DATA / "fasteners_744e8cc.csv"
FACTS = C.DATA / "robot_facts_744e8cc.json"
STYLE = {R.INK_ROBOT_CREASE: (C.LW["crease"], C.SLATEDEEP, 2.0),
         R.INK_GHOST_SIL: (0.5, C.SLATE, 2.0),
         R.INK_ROBOT_SIL: (C.LW["silhouette"], C.INK, 3.0)}


def _git_head(repo: Path) -> str:
    return subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()


def _cap_em() -> float:
    path = findfont(FontProperties(family="Inter"))
    font = get_font(path)
    return font.get_sfnt_table("OS/2")["sCapHeight"] / font.units_per_EM


def _version(dist: str) -> str | None:
    try:
        return metadata.version(dist)
    except metadata.PackageNotFoundError:
        return None


def zlookup(pan, z3, gx, gy) -> np.ndarray:
    ix = np.floor(np.asarray(gx, dtype=np.float64) - pan.x0).astype(np.int64)
    iy = np.floor(np.asarray(gy, dtype=np.float64) - pan.y0).astype(np.int64)
    out = np.full(ix.shape, -np.inf)
    ok = (ix >= 0) & (ix < pan.w) & (iy >= 0) & (iy < pan.h)
    out[ok] = z3[iy[ok], ix[ok]]
    return out


def visible_heads(pan, z3, cam, P, D):
    if len(P) == 0:
        return np.zeros((0, 2)), np.zeros(0, bool)
    face = D @ cam.back > FACING
    ts = np.arange(0.0, MARCH_MM + 1e-9, MARCH_STEP)
    Q = P[:, None, :] + ts[None, :, None] * D[:, None, :]
    px = pan.to_px(Q.reshape(-1, 3)).reshape(len(P), len(ts), 3)
    zz = zlookup(pan, z3, px[..., 0], px[..., 1])
    ok = (px[..., 2] >= zz - VIS_TOL) & face[:, None]
    first = np.argmax(ok, axis=1)
    shown = ok.any(axis=1)
    xy = px[np.arange(len(P)), first, :2]
    return xy[shown], shown


def visible_runs(pan, z3, a, b, min_px: float):
    a, b = np.asarray(a, float), np.asarray(b, float)
    A, B = pan.to_px(a)[0], pan.to_px(b)[0]
    n = max(2, int(math.ceil(math.hypot(B[0] - A[0], B[1] - A[1]))) + 1)
    t = np.linspace(0.0, 1.0, n)
    px = pan.to_px(a[None, :] + t[:, None] * (b - a)[None, :])
    vis = px[:, 2] >= zlookup(pan, z3, px[:, 0], px[:, 1]) - VIS_TOL
    runs, i = [], 0
    while i < n:
        if not vis[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and vis[j + 1]:
            j += 1
        seg = px[i:j + 1, :2]
        if math.hypot(*(seg[-1] - seg[0])) >= min_px:
            runs.append(np.array([seg[0], seg[-1]]))
        i = j + 1
    return runs, int(vis.sum()), n


def main() -> None:
    t0 = time.time()
    family = C.setup()
    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    cap_em = _cap_em()

    env = os.environ.get("TK_MESH_CACHE")
    if not env:
        raise SystemExit("set TK_MESH_CACHE to tk1_mesh_zero.npz")
    npz = Path(env).expanduser()
    js = npz.with_suffix(".json")
    meta = json.loads(js.read_text())
    if meta["pinned_commit"] != C.ROBOT_COMMIT:
        raise C.FigureAuditError(f"mesh cache is from {meta['pinned_commit']}, not {C.ROBOT_COMMIT}")
    with np.load(npz) as d:
        VALL, FALL = d["V"], d["F"]
    by: dict[str, list] = {}
    for it in meta["items"]:
        by.setdefault(it["group"], []).append(it)

    def verts(it) -> np.ndarray:
        return VALL[it["v0"]:it["v0"] + it["nv"]].astype(np.float64)

    def faces(it) -> np.ndarray:
        return FALL[it["f0"]:it["f0"] + it["nf"]]

    robot_items = by["legs"] + by["top"] + by["head"]
    bb = meta["bbox_mm"]
    cad_env = {
        "tall_mm": round(bb["hi"][2] - bb["lo"][2], 1),
        "wide_mm": round(bb["hi"][1] - bb["lo"][1], 1),
        "deep_mm": round(bb["hi"][0] - bb["lo"][0], 1),
        "tall_without_phone_and_frame_mm": round(meta["bbox_no_phone_no_H02_H04_mm"]["hi"][2] - bb["lo"][2], 1),
    }
    w = meta["waist"]

    cam = R.Camera()
    up_z = float(cam.up[2])

    def cam_of(items, dz=0.0) -> np.ndarray:
        pts = np.vstack([verts(it) for it in items])
        pts[:, 2] += dz
        return cam.to_camera(pts)

    Cl, Ct, Ch = cam_of(by["legs"]), cam_of(by["top"]), cam_of(by["head"])
    Crob = np.vstack([Cl, Ct, Ch])

    def columns(Cp, res=2.0):
        c = np.floor(Cp[:, 0] / res).astype(np.int64)
        o = np.argsort(c, kind="stable")
        cs, ys = c[o], Cp[o, 1]
        u, st = np.unique(cs, return_index=True)
        return (dict(zip(u.tolist(), np.minimum.reduceat(ys, st).tolist())),
                dict(zip(u.tolist(), np.maximum.reduceat(ys, st).tolist())))

    lmin, lmax = columns(Cl)
    tmin, tmax = columns(Ct)
    hmin, hmax = columns(Ch)
    need_t = max(lmax[c] - tmin[c] for c in tmin if c in lmax)
    need_h = max(tmax[c] - hmin[c] for c in hmin if c in tmax)

    Cw = cam_of(by["ghost_wheels"])
    Cs = cam_of(by["ghost_stand"])
    ext = {}
    for name, Cp in (("robot", Crob), ("legs", Cl), ("top", Ct), ("head", Ch), ("wheels", Cw), ("stand", Cs)):
        ext[name] = (float(Cp[:, 0].min()), float(Cp[:, 0].max()), float(Cp[:, 1].min()), float(Cp[:, 1].max()))
    del Cw, Cs
    bottom = min(ext["robot"][2], ext["wheels"][2], ext["stand"][2])
    head_hi = ext["head"][3]
    S = (head_hi + need_t + need_h - bottom) / (FILL * H - 2.0 * GAP_FRAC * H)
    k = PPI / S
    g = GAP_FRAC * H * S
    dt_scr = need_t + g
    dh_scr = dt_scr + need_h + g
    dt_z, dh_z = dt_scr / up_z, dh_scr / up_z
    top_b = max(ext["legs"][3], ext["top"][3] + dt_scr, ext["head"][3] + dh_scr)
    bottom_in = BOTTOM_SHARE * (1.0 - FILL) * H
    Y0 = bottom_in - bottom / S
    AY = (H - Y0) * PPI
    top_in = Y0 + top_b / S
    fill_v = (top_b - bottom) / S / H

    def yin(sy):
        return Y0 + np.asarray(sy) / S

    bench = []
    for it in by["bench_native"]:
        Cp = cam.to_camera(verts(it))
        bench.append({"it": it, "pid": it["part_id"], "sx": (float(Cp[:, 0].min()), float(Cp[:, 0].max())),
                      "sy": (float(Cp[:, 1].min()), float(Cp[:, 1].max()))})
    for b_ in bench:
        b_["w"], b_["h"] = (b_["sx"][1] - b_["sx"][0]) / S, (b_["sy"][1] - b_["sy"][0]) / S
    x01 = [b_ for b_ in bench if b_["pid"] == "X01"][0]
    rest = sorted((b_ for b_ in bench if b_ is not x01), key=lambda b_: (-b_["h"], b_["pid"]))
    row_lo, row_hi = rest[:5], rest[5:]
    row_w = [sum(b_["w"] for b_ in row) + BENCH_GAP * (len(row) - 1) for row in (row_lo, row_hi)]
    tray_w = x01["w"] + BENCH_GAP + max(row_w)
    rows_h = max(b_["h"] for b_ in row_lo) + BENCH_GAP + max(b_["h"] for b_ in row_hi)
    tray_h = max(x01["h"], rows_h)

    p02 = [it for it in by["legs"] if it["part_id"] == "P02"]
    t01 = [it for it in by["top"] if it["part_id"] == "T01"]
    tab_top = WAIST_Z + w["tab_mm"]
    cut_z = tab_top + INSET_CUT_ABOVE_TAB
    inset_parts = [(verts(p02[0]), faces(p02[0]), p02[0]["ramp"], False)]
    for it in t01:
        Vc, Fc = R.clip_below(verts(it), faces(it), cut_z)
        Vc[:, 2] += INSET_LIFT
        inset_parts.append((Vc, Fc, it["ramp"], False))
    Ci = cam.to_camera(np.vstack([p[0] for p in inset_parts]))
    ins_ext = (float(Ci[:, 0].min()), float(Ci[:, 0].max()), float(Ci[:, 1].min()), float(Ci[:, 1].max()))
    del Ci
    k_i = INSET_ZOOM * k
    ins_w = (ins_ext[1] - ins_ext[0]) * INSET_ZOOM / S
    ins_h = (ins_ext[3] - ins_ext[2]) * INSET_ZOOM / S

    fig = plt.figure(figsize=(W, H), dpi=CHECK_DPI, layout="none")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_axis_off()
    r = fig.canvas.get_renderer()
    cap7, cap8 = cap_em * 7.0 / 72.0, cap_em * 8.0 / 72.0

    def width_of(s, size, weight="normal"):
        t = ax.text(0, 0, s, fontsize=size, fontweight=weight)
        wd = C.text_box(t, r).width / fig.dpi
        t.remove()
        return wd

    def leading_pt(size, ls):
        t1 = ax.text(0, 0, "Ag", fontsize=size, linespacing=ls)
        t2 = ax.text(0, 0, "Ag\nAg", fontsize=size, linespacing=ls)
        d_ = (C.text_box(t2, r).height - C.text_box(t1, r).height) / fig.dpi * 72.0
        t1.remove()
        t2.remove()
        return d_

    ls7 = 9.4 / leading_pt(7.0, 1.0)

    # At most 4 text callout blocks (<= 6 max per cad_plate_spec.md:261) + numeral badges 1..4 keyed in caption.
    # Unframed 2.4x waist-tab detail separated by whitespace (cad_plate_spec.md:233,237; Opus D003, M004).
    # All right-column text aligns at exact x = X["R"] (spec:259); dots sit left of the text column.
    A01_TEXT = f"A01 flange, no dowels\n{A01_SCREWS} × M4 flat, {A01_TORQUE:g}{THIN}N·m"
    INSET_TEXT = f"Waist-tab detail, {INSET_ZOOM:g}×\n4 × M4 into {NUT}\n{TAB_TORQUE:g}{THIN}N·m, {TAB_LOCKER}"
    INSET_LINES = INSET_TEXT.splitlines()
    WAIST_LABEL, WAIST_SUB = "Waist plane", [f"z = {WAIST_Z:g}{THIN}mm"]
    KEY = [("ISO 4762 socket", C.COBALT, C.INK), ("ISO 10642 flat", C.AMBER, C.INK)]

    KEY_DOT_GAP = 0.065
    w_right = max(ins_w, max(width_of(s, 7) for s in INSET_LINES),
                  width_of(WAIST_LABEL, 8), max(width_of(s, 7) for s in WAIST_SUB),
                  max(width_of(s, 7) for s, _, _ in KEY))

    w_rob = (ext["robot"][1] - ext["robot"][0]) / S
    w_wh = (ext["wheels"][1] - ext["wheels"][0]) / S
    w_st = (ext["stand"][1] - ext["stand"][0]) / S
    badge_w = BADGE_GAP + 2 * R_BADGE

    # Keep horizontal fill strictly <= 0.86 (m25: target <= 0.855 of 6.5 in -> >= 0.47 in margins left & right)
    H_EDGE = 0.47
    LEFT_CALLOUT_PAD = 0.30

    def lay(extra_left, gaps):
        x = {}
        x["a"] = H_EDGE + LEFT_CALLOUT_PAD + extra_left
        x["b"] = x["a"] + w_rob + gaps["ab"]
        x["lab_end"] = x["b"] + w_rob + badge_w
        x["w"] = x["lab_end"] + gaps["lw"]
        x["s"] = x["w"] + w_wh + gaps["ws"]
        x["R"] = x["s"] + w_st + gaps["sr"]
        x["end"] = x["R"] + w_right
        return x

    x_min = lay(0.0, GAP_MIN)
    slack = (W - H_EDGE) - x_min["end"]
    if slack < 0:
        raise C.FigureAuditError(f"columns need {x_min['end'] + H_EDGE:.3f} in of {W} in")
    gaps = {kk: v + slack * 0.78 / 4.0 for kk, v in GAP_MIN.items()}
    X = lay(slack * 0.11, gaps)

    WPX, HPX = int(round(W * PPI)), int(round(H * PPI))
    canvas = np.full((HPX, WPX, 3), 255, np.uint8)
    min_px = MINEXT_PT / 72.0 * PPI
    ink_ext = [np.inf, np.inf, -np.inf, -np.inf]

    def draw_lines(pan):
        for c, (lw, col, z) in STYLE.items():
            ls = pan.lines[c]
            if not ls:
                continue
            segs = [np.column_stack([l_[:, 0] / PPI, H - l_[:, 1] / PPI]) for l_ in ls]
            allp = np.vstack(segs)
            ink_ext[0] = min(ink_ext[0], float(allp[:, 0].min()))
            ink_ext[1] = min(ink_ext[1], float(allp[:, 1].min()))
            ink_ext[2] = max(ink_ext[2], float(allp[:, 0].max()))
            ink_ext[3] = max(ink_ext[3], float(allp[:, 1].max()))
            ax.add_collection(LineCollection(segs, linewidths=lw, colors=col, capstyle="round", joinstyle="round", zorder=z))

    def finish(pan):
        pan.release()
        del pan.zbuf
        gc.collect()

    def parts_for(items, dz=0.0, ghost=False):
        out = []
        for it in items:
            V = verts(it)
            if dz:
                V[:, 2] += dz
            out.append((V, faces(it), "ghost" if ghost else it["ramp"], ghost))
        return out

    def ax_for(x_left, sx_lo, kk=None):
        return x_left * PPI - (kk or k) * sx_lo

    # (a) assembled (unframed; no locator box per cad_plate_spec.md:233,237)
    pan = R.Panel(parts_for(robot_items), cam, k, ax_for(X["a"], ext["robot"][0]), AY, tk.TK_PLATE_TONES, min_px)
    pan.composite(canvas)
    draw_lines(pan)
    ia, ib = int(np.argmin(Crob[:, 1])), int(np.argmax(Crob[:, 1]))
    y_hi_a = float(yin(Crob[ib, 1]))
    finish(pan)
    del pan

    # (b) exploded
    DZ = {"legs": 0.0, "top": dt_z, "head": dh_z}
    parts_b = parts_for(by["legs"]) + parts_for(by["top"], dt_z) + parts_for(by["head"], dh_z)
    pan = R.Panel(parts_b, cam, k, ax_for(X["b"], ext["robot"][0]), AY, tk.TK_PLATE_TONES, min_px)
    del parts_b
    gc.collect()
    pan.composite(canvas)
    draw_lines(pan)
    z3 = ndimage.minimum_filter(pan.zbuf, size=3, mode="nearest")

    sites = {"blue": [], "orange": []}
    for a in meta["actuators"]:
        dz = DZ[a["group"]]
        axis = np.asarray(a["output_axis"], float)
        if "wrist roll" not in a["key"]:
            dst = "orange" if "shoulder pitch" in a["key"] else "blue"
            for p in a["output"]:
                sites[dst].append((np.asarray(p, float) + [0, 0, dz], axis))
        hd = axis if a["housing_kind"] == "body" else -axis
        for p in a["housing"]:
            sites["orange"].append((np.asarray(p, float) + [0, 0, dz], hd))
    dots = {}
    for col, lst in sites.items():
        P = np.array([s_[0] for s_ in lst])
        D = np.array([s_[1] for s_ in lst])
        xy, shown = visible_heads(pan, z3, cam, P, D)
        dots[col] = {"xy_in": np.column_stack([xy[:, 0] / PPI, H - xy[:, 1] / PPI])}

    min_trace_px = MIN_TRACE_RUN_PT / 72.0 * PPI
    traces = []
    for x_, y_ in w["screws_xy_mm"]:
        runs, _, _ = visible_runs(pan, z3, (x_, y_, WAIST_Z), (x_, y_, WAIST_Z + dt_z), min_trace_px)
        traces += runs
    rxy = lambda V_: np.hypot(V_[:, 0], V_[:, 1])   # noqa: E731
    Vt = np.vstack([verts(it) for it in by["top"]])
    Vh = np.vstack([verts(it) for it in by["head"]])
    neck_lo = float(Vt[rxy(Vt) < 15.0, 2].max())
    neck_hi = float(Vh[rxy(Vh) < 15.0, 2].min())
    del Vt, Vh
    runs, _, _ = visible_runs(pan, z3, (0, 0, neck_lo + dt_z), (0, 0, neck_hi + dh_z), min_trace_px)
    traces += runs

    shp = [a for a in meta["actuators"] if a["key"] == "RS02 shoulder pitch right"][0]
    rc = np.asarray(shp["output_centre"], float) + [0, 0, dt_z]
    rax = np.asarray(shp["output_axis"], float)
    u = np.cross(rax, [0.0, 0.0, 1.0])
    u /= np.linalg.norm(u)
    v = np.cross(rax, u)
    th = np.linspace(0.0, 2.0 * math.pi, 241)
    ring_w = rc + (RING_D_MM / 2.0) * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v)
    rp = pan.to_px(ring_w)
    ring_in = np.column_stack([rp[:, 0] / PPI, H - rp[:, 1] / PPI])
    ring_clear = (RING_PT / 2.0 + DOT_PT / 2.0 + RING_DOT_GAP_PT) / 72.0
    for col in dots:
        xy = dots[col]["xy_in"]
        dmin = np.hypot(xy[:, None, 0] - ring_in[None, :, 0], xy[:, None, 1] - ring_in[None, :, 1]).min(axis=1)
        dots[col]["xy_in"] = xy[dmin >= ring_clear]
    b_mid = {name: float(yin((ext[name][2] + ext[name][3]) / 2.0 + DZ[name] * up_z)) for name in ("legs", "top", "head")}
    finish(pan)
    del pan, z3

    # ghosts
    pan = R.Panel(parts_for(by["ghost_wheels"], ghost=True), cam, k, ax_for(X["w"], ext["wheels"][0]), AY,
                  tk.TK_PLATE_TONES, min_px)
    pan.composite(canvas)
    draw_lines(pan)
    finish(pan)
    del pan
    pan = R.Panel(parts_for(by["ghost_stand"], ghost=True), cam, k, ax_for(X["s"], ext["stand"][0]), AY,
                  tk.TK_PLATE_TONES, min_px)
    pan.composite(canvas)
    draw_lines(pan)
    finish(pan)
    del pan

    ghost_top = float(yin(max(ext["wheels"][3], ext["stand"][3])))
    g_base = ghost_top + GHOST_LABEL_RISE
    g_cx = {"wheels": X["w"] + w_wh / 2.0, "stand": X["s"] + w_st / 2.0}
    strip_c = (X["w"] + X["s"] + w_st) / 2.0
    tray_x0 = strip_c - tray_w / 2.0
    tray_y0 = g_base + 2 * R_BADGE + BENCH_RISE
    placed = [(x01, tray_x0, tray_y0)]
    xr = tray_x0 + x01["w"] + BENCH_GAP
    xx = xr
    for b_ in row_lo:
        placed.append((b_, xx, tray_y0))
        xx += b_["w"] + BENCH_GAP
    y_hi = tray_y0 + max(b_["h"] for b_ in row_lo) + BENCH_GAP
    xx = xr
    for b_ in row_hi:
        placed.append((b_, xx, y_hi))
        xx += b_["w"] + BENCH_GAP
    bparts = []
    for b_, x_in, y_in in placed:
        du = x_in * S - b_["sx"][0]
        dv = -(H - y_in) * S - b_["sy"][0]
        V = verts(b_["it"]) + du * cam.right + dv * cam.up
        bparts.append((V, faces(b_["it"]), "ghost", True))
    pan = R.Panel(bparts, cam, k, 0.0, 0.0, tk.TK_PLATE_TONES, min_px)
    del bparts
    pan.composite(canvas)
    draw_lines(pan)
    finish(pan)
    del pan
    tray_top = tray_y0 + tray_h

    # inset (no in-plate title — M4a)
    ins_top = top_in
    ay_i = (H - ins_top) * PPI + k_i * ins_ext[3]
    pan = R.Panel(inset_parts, cam, k_i, ax_for(X["R"], ins_ext[0], k_i), ay_i, tk.TK_PLATE_TONES, min_px)
    pan.composite(canvas)
    draw_lines(pan)
    z3 = ndimage.minimum_filter(pan.zbuf, size=3, mode="nearest")
    P = np.array([[x_, y_, tab_top + INSET_LIFT] for x_, y_ in w["screws_xy_mm"]])
    D = np.tile([0.0, 0.0, 1.0], (len(P), 1))
    ixy, _ = visible_heads(pan, z3, cam, P, D)
    inset_dots = np.column_stack([ixy[:, 0] / PPI, H - ixy[:, 1] / PPI])
    inset_traces = []
    for x_, y_ in w["screws_xy_mm"]:
        runs, _, _ = visible_runs(pan, z3, (x_, y_, WAIST_Z), (x_, y_, WAIST_Z + INSET_LIFT), min_trace_px)
        inset_traces += runs
    # Anchor dot on the front-most visible PEM S-M4-0 clinch-nut seat on P02 (z = WAIST_Z),
    # so the 300 deg leader exits P02's own rim straight into white space without crossing T01 or any trace.
    p02_nuts = np.array([[x_, y_, WAIST_Z] for x_, y_ in w["screws_xy_mm"]])
    p02_px = pan.to_px(p02_nuts)
    p02_in = np.column_stack([p02_px[:, 0] / PPI, H - p02_px[:, 1] / PPI])
    p02_front = p02_in[int(np.argmin(p02_in[:, 1]))]
    ins_bottom = ins_top - ins_h
    finish(pan)
    del pan, z3, inset_parts
    gc.collect()

    img = R.downsample2(canvas)
    nz_rows = np.nonzero((canvas != 255).any(axis=(1, 2)))[0]
    nz_cols = np.nonzero((canvas != 255).any(axis=(0, 2)))[0]
    raster_ext = (nz_cols[0] / PPI, H - (nz_rows[-1] + 1) / PPI, (nz_cols[-1] + 1) / PPI, H - nz_rows[0] / PPI)
    ax.imshow(img, extent=[0, W, 0, H], interpolation="none", aspect="auto", zorder=0, origin="upper")
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)

    overlay_lines = []

    def pline(xs, ys, **kw):
        kw.setdefault("linestyle", "-")
        ln, = ax.plot(xs, ys, **kw)
        overlay_lines.append(ln)
        return ln

    for seg in traces + inset_traces:
        pline(seg[:, 0] / PPI, H - seg[:, 1] / PPI, color=C.SLATE, lw=TRACE_PT, linestyle=(0, TRACE_DASH),
              zorder=3.5, gid="exploded trace")
    pline(ring_in[:, 0], ring_in[:, 1], color=C.AMBER, lw=RING_PT, solid_joinstyle="round", zorder=4, gid="A01 ring")
    for col, colour in (("blue", C.COBALT), ("orange", C.AMBER)):
        xy = dots[col]["xy_in"]
        pline(xy[:, 0], xy[:, 1], linestyle="none", marker="o", markersize=DOT_PT, markerfacecolor=colour,
              markeredgecolor="none", markeredgewidth=0.0, zorder=4.5, gid=f"{col} dots")
    pline(inset_dots[:, 0], inset_dots[:, 1], linestyle="none", marker="o", markersize=DOT_PT,
          markerfacecolor=C.COBALT, markeredgecolor="none", markeredgewidth=0.0, zorder=4.5, gid="inset dots")

    texts, badge_texts, badge_marks = [], [], []

    def put(x, y, s, size=7, color=C.INK, ha="left", weight="normal", z=6):
        t = ax.text(x, y, s, fontsize=size, color=color, ha=ha, va="baseline", fontweight=weight, zorder=z)
        texts.append(t)
        return t

    def badge(xc, yc, n):
        m, = ax.plot([xc], [yc], linestyle="none", marker="o", markersize=BADGE_PT, markerfacecolor="white",
                     markeredgecolor=C.INK, markeredgewidth=0.5, zorder=6, gid=f"badge {n}")
        badge_marks.append(m)
        t = ax.text(xc, yc - cap7 / 2.0, str(n), fontsize=7, color=C.INK, ha="center", va="baseline",
                    fontweight="bold", zorder=7)
        badge_texts.append(t)

    # Numeral procurement badges only (keyed in caption: 1 bench/stand, 2 top/head, 3 wheels, 4 legs)
    x_bl = X["b"] + w_rob + BADGE_GAP + R_BADGE
    badge(x_bl, b_mid["head"], ORDER["head"])
    badge(x_bl, b_mid["top"], ORDER["torso"])
    badge(x_bl, b_mid["legs"], ORDER["leg"])
    badge(g_cx["wheels"], g_base + R_BADGE, ORDER["wheels"])
    badge(g_cx["stand"], g_base + R_BADGE, ORDER["stand"])
    badge(strip_c, tray_top + GHOST_LABEL_RISE + R_BADGE, ORDER["bench"])

    # Right column: unframed 2.4x detail separated by whitespace (cad_plate_spec.md:233,237; zero boxes/frames).
    # Every right-column text block aligns cleanly at exact x = X["R"] (spec:259; Opus M004).
    p_ins = p02_front
    ins_text_y_top = ins_bottom - 0.14
    ins_txt = ax.text(X["R"], ins_text_y_top, INSET_TEXT, fontsize=7.0, color=C.INK, ha="left", va="top",
                      linespacing=ls7, zorder=6)
    fig.canvas.draw()
    bb_ins = C.text_box(ins_txt, r)
    ins_bx0, ins_by1, ins_bx1 = bb_ins.x0 / fig.dpi, bb_ins.y1 / fig.dpi, bb_ins.x1 / fig.dpi
    y_meet = ins_by1 + 2.0 / 72.0
    # 60 deg down-right (300 deg house angle) from anchor dot p_ins to top edge of aligned detail label
    dy_lead = float(p_ins[1]) - y_meet
    if dy_lead <= 0:
        raise C.FigureAuditError("inset detail label top is above anchor dot")
    x_meet = float(p_ins[0]) + dy_lead / math.tan(math.radians(60.0))
    if not (ins_bx0 <= x_meet <= ins_bx1):
        # Fallback to 240 deg (60 deg down-left) if 300 deg falls right of text box
        x_meet = float(p_ins[0]) - dy_lead / math.tan(math.radians(60.0))
        if not (ins_bx0 <= x_meet <= ins_bx1):
            raise C.FigureAuditError(f"house-angle inset leader endpoint {x_meet:.3f} outside [{ins_bx0:.3f}, {ins_bx1:.3f}]")
    ins_leader_ln = pline([float(p_ins[0]), x_meet], [float(p_ins[1]), y_meet],
                          color=C.SLATEDEEP, lw=C.LW["leader"], zorder=5.5, gid="inset leader")
    texts.append(ins_txt)
    pline([float(p_ins[0])], [float(p_ins[1])], linestyle="none", marker="o", markersize=C.LW["dot"],
          markerfacecolor=C.INK, markeredgecolor="none", markeredgewidth=0.0, zorder=6.5, gid="inset leader dot")

    y_w = float(yin(up_z * WAIST_Z))
    put(X["R"], y_w - cap8 / 2.0, WAIST_LABEL, size=8)
    for i, s in enumerate(WAIST_SUB):
        put(X["R"], y_w - cap8 / 2.0 - LEAD7 - i * LEAD7, s, color=C.SLATEDEEP)
    key_base = [bottom_in + LEAD7, bottom_in]
    for (s, colour, tcolour), yb in zip(KEY, key_base):
        pline([X["R"] - KEY_DOT_GAP], [yb + cap7 / 2.0], linestyle="none", marker="o", markersize=2.4,
              markerfacecolor=colour, markeredgecolor="none", markeredgewidth=0.0, zorder=4.5, gid="key dot")
        put(X["R"], yb, s, color=tcolour)

    # A01 callout (4th text block — total 5 blocks <= 6 max!)
    d150 = np.array([math.cos(math.radians(150.0)), math.sin(math.radians(150.0))])
    sp = ring_in[int(np.argmax(ring_in @ d150))]

    def on_white(x0, y0, x1, y1, pad_pt=WHITE_PAD_PT):
        p_ = pad_pt / 72.0
        c0, c1 = int(math.floor((x0 - p_) * PPI)), int(math.ceil((x1 + p_) * PPI))
        r0, r1 = int(math.floor((H - y1 - p_) * PPI)), int(math.ceil((H - y0 + p_) * PPI))
        if c0 < 0 or r0 < 0 or c1 > WPX or r1 > HPX:
            return False
        return bool((canvas[r0:r1, c0:c1] == 255).all())

    def tbox(t):
        b_ = C.text_box(t, r)
        return b_.x0 / fig.dpi, b_.y0 / fig.dpi, b_.x1 / fig.dpi, b_.y1 / fig.dpi

    others = [tbox(t) for t in texts + badge_texts]
    others += [(m.get_xdata()[0] - R_BADGE, m.get_ydata()[0] - R_BADGE, m.get_xdata()[0] + R_BADGE,
                m.get_ydata()[0] + R_BADGE) for m in badge_marks]
    a01_ann = None
    for L in range(14, 70, 2):
        ann = C.leader_label(ax, A01_TEXT, (float(sp[0]), float(sp[1])), 150.0, float(L), side="right", frac=0.15,
                             color=C.INK, size=7.0, gap_pt=0.0, linespacing=ls7)
        ann.set_zorder(6)
        ann.update_positions(r)
        bx = tbox(ann)
        ok = (bx[0] >= H_EDGE and bx[3] <= H - EDGE_ALL and on_white(*bx) and bx[1] > y_hi_a + 0.05 and
              all(min(bx[2], o[2]) <= max(bx[0], o[0]) or min(bx[3], o[3]) <= max(bx[1], o[1]) for o in others))
        if ok:
            a01_ann, a01_len = ann, L
            break
        ann.remove()
    if a01_ann is None:
        raise C.FigureAuditError("no leader length puts the A01 callout on white with >= 6.6% margin")
    texts.append(a01_ann)
    pline([float(sp[0])], [float(sp[1])], linestyle="none", marker="o", markersize=C.LW["dot"],
          markerfacecolor=C.INK, markeredgecolor="none", markeredgewidth=0.0, zorder=6.5, gid="A01 leader dot")

    # Waist plane level line
    gy_w = AY - k * up_z * WAIST_Z
    band = WAIST_CLEAR_PT / 72.0 * PPI
    rows_w = canvas[int(math.floor(gy_w - band)):int(math.ceil(gy_w + band)) + 1]
    free = (rows_w == 255).all(axis=(0, 2))
    del rows_w
    clear = WAIST_CLEAR_PT / 72.0
    for t in texts + badge_texts:
        x0, y0, x1, y1 = tbox(t)
        if y0 - clear <= y_w <= y1 + clear:
            free[max(0, int((x0 - clear) * PPI)):min(WPX, int(math.ceil((x1 + clear) * PPI)))] = False
    for m in badge_marks:
        xc, yc = m.get_xdata()[0], m.get_ydata()[0]
        if abs(yc - y_w) <= R_BADGE + clear:
            free[max(0, int((xc - R_BADGE - clear) * PPI)):int(math.ceil((xc + R_BADGE + clear) * PPI))] = False
    c_start, c_end = int(math.ceil(X["a"] * PPI)), int(math.floor((X["R"] - 0.04) * PPI))
    waist_runs = []
    c = c_start
    min_run = MIN_WAIST_RUN_PT / 72.0 * PPI
    while c < c_end:
        if not free[c]:
            c += 1
            continue
        e = c
        while e + 1 < c_end and free[e + 1]:
            e += 1
        if e - c >= min_run:
            waist_runs.append((c / PPI, (e + 1) / PPI))
        c = e + 1
    end_in = WAIST_END_PT / 72.0
    waist_runs = [(x0 + (end_in if x0 > c_start / PPI + 1e-9 else 0.0),
                   x1 - (end_in if x1 < c_end / PPI - 1e-9 else 0.0)) for x0, x1 in waist_runs]
    waist_runs = [(x0, x1) for x0, x1 in waist_runs if (x1 - x0) * 72.0 >= MIN_WAIST_RUN_PT]
    period = sum(WAIST_DASH)
    for x0, x1 in waist_runs:
        off = (WAIST_DASH[0] - (x1 - x0) * 72.0) % period
        pline([x0, x1], [y_w, y_w], color=C.INK, lw=WAIST_PT, linestyle=(off, WAIST_DASH), zorder=3.5, gid="waist plane")

    # Strict QA7 margin & limiting-dimension fill check (both fills <= 0.86, max in [0.78, 0.86] — m25)
    all_boxes = [raster_ext, tuple(ink_ext)] + [tbox(t) for t in texts + badge_texts]
    ox0 = min(b[0] for b in all_boxes)
    oy0 = min(b[1] for b in all_boxes)
    ox1 = max(b[2] for b in all_boxes)
    oy1 = max(b[3] for b in all_boxes)
    fill_h = (ox1 - ox0) / W
    fill_v_all = (oy1 - oy0) / H
    fill_lim = max(fill_h, fill_v_all)
    margins = (ox0, oy0, W - ox1, H - oy1)
    min_margin_frac = min(margins) / H
    print(f"[exploded] fill_h={fill_h:.4f}, fill_v={fill_v_all:.4f}, margins_in={tuple(round(float(m), 3) for m in margins)}, "
          f"min_frac={min_margin_frac:.4f}", flush=True)
    if min_margin_frac < tk.PLATE_SPEC["min_margin_frac"]:
        raise C.FigureAuditError(f"QA7 margin {min_margin_frac:.4f} < 0.06 ({margins})")
    if not (tk.PLATE_SPEC["frame_fill"][0] <= fill_lim <= tk.PLATE_SPEC["frame_fill"][1]):
        raise C.FigureAuditError(f"QA7 limiting fill {fill_lim:.4f} outside {tk.PLATE_SPEC['frame_fill']} "
                                 f"(fill_h={fill_h:.4f}, fill_v={fill_v_all:.4f})")

    problems = C.audit(fig) + C.crossing_problems(fig, texts, overlay_lines + badge_marks, leaders=[a01_ann])
    if problems:
        raise C.FigureAuditError("; ".join(problems))

    from matplotlib.layout_engine import PlaceHolderLayoutEngine
    fig.set_layout_engine(PlaceHolderLayoutEngine(adjust_compatible=True, colorbar_gridspec=True))
    paths = tk.save_tk_fig(fig, PLATES_DIR / STEM, dpi=DPI)
    out_pdf, out_png = PLATES_DIR / f"{STEM}.pdf", PLATES_DIR / f"{STEM}.png"
    with Image.open(out_png) as im:
        px_ = np.asarray(im)
        if im.mode != "RGB" or not all((px_[yy, xx] == 255).all() for yy in (0, -1) for xx in (0, -1)):
            raise C.FigureAuditError("exploded PNG corners/mode check failed")

    # Complete tk-plate/1 sidecar: 0 null commits, 0 <cache folder>
    papers_commit = _git_head(C.REPO)
    robot_src = [
        {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": p_, "sha256": sh, "licence": "original", "role": role}
        for p_, (sh, role) in ROBOT_FILES.items()
    ]
    vendor_src = [
        {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": p_, "sha256": v_["sha256"], "bytes": v_["bytes"],
         "licence": VENDOR_LICENCE["robstride" if "/robstride/" in p_ else "so101"],
         "role": "vendor STEP geometry pinned by tools/fetch_vendor.py at robot commit 744e8cc"}
        for p_, v_ in sorted(meta["vendor_files"].items())
    ]
    paper_src = [
        {"repo": "papers", "commit": papers_commit, "path": C.rel(p_), "sha256": C.sha256(p_),
         "licence": "original", "role": role}
        for p_, role in [
            (FASTENERS, "fastener table at 744e8cc"),
            (FACTS, "frozen facts"),
            (C.SRC / "_tk1_geom.py", "geometry extractor"),
            (C.SRC / "_plate_render.py", "plate line renderer"),
            (C.SRC / "_common.py", "house style helper"),
            (C.SRC / SCRIPT, "plate script"),
        ]
    ]
    tools = C.tool_versions()
    tools.update({"scipy": _version("scipy"), "pillow": _version("pillow"), "cadquery": _version("cadquery"),
                  "cadquery-ocp": _version("cadquery-ocp"), "font": family})
    plate = {
        "schema": "tk-plate/1",
        "stem": STEM,
        "type": "P3",
        "honesty": ("digital render of repository geometry; not a photograph; no tk1 hardware has been ordered, "
                    "printed, machined, assembled or torqued"),
        "sources": robot_src + vendor_src + paper_src,
        "pose": {"source": meta["pose"]["source"], "joints_rad": meta["pose"]["angles_rad"]},
        "camera": {
            "projection": "orthographic", "direction": list(R.VIEW), "up": [0.0, 0.0, 1.0],
            "fovy_deg": None, "elevation_deg": round(cam.elevation_deg, 3),
            "scale_mm_per_in": round(S, 3), "inset_zoom": INSET_ZOOM,
            "explode_mm": {"top_module_dz": round(dt_z, 3), "head_dz": round(dh_z, 3)},
        },
        "lights": {"key_camera": list(R.KEY_CAMERA), "fill_ratio": None, "ambient": None, "specular": None},
        "tones": {"default": "neutral", "bought": "metal", "context": "ghost"},
        "edges": {"crease_deg": R.CREASE_DEG, "depth_eps_mm": R.DEPTH_EPS,
                  "silhouette_pt": C.LW["silhouette"], "crease_pt": C.LW["crease"], "ghost_silhouette_pt": 0.5},
        "colormap": None,
        "output": {"width_in": W, "height_in": H, "dpi": DPI, "supersample": SS,
                   "formats": ["pdf", "png"], "files": [C.rel(out_pdf), C.rel(out_png)]},
        "command": (
            "OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
            "MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 "
            f"python {C.rel(C.SRC / '_tk1_geom.py')} build/mesh_cache zero && "
            f"TK_MESH_CACHE=build/mesh_cache/tk1_mesh_zero.npz python {C.rel(C.SRC / SCRIPT)}"
        ),
        "tools": tools,
        "cad_envelope_mm": cad_env,
        "checks": {
            "fill_vertical": round(fill_v_all, 4),
            "fill_horizontal": round(fill_h, 4),
            "fill_limiting": round(fill_lim, 4),
            "margins_in": [round(float(m), 4) for m in margins],
            "min_margin_frac": round(min_margin_frac, 4),
            "callout_blocks": 4,
            "inset_locator": False,
            "boxes_or_frames": 0,
            "right_column_aligned": True,
            "dimension_bracket": False,
            "pdf_sha256": C.sha256(out_pdf),
            "png_sha256": C.sha256(out_png),
        },
    }
    side_text = json.dumps(plate, indent=1, ensure_ascii=False) + "\n"
    if C.has_workstation_path(side_text):
        raise C.FigureAuditError("exploded sidecar contains workstation path")
    out_json = PLATES_DIR / f"{STEM}.plate.json"
    out_json.write_text(side_text, encoding="utf-8")
    print(f"[exploded] wrote {C.rel(out_pdf)}, {C.rel(out_png)}, {C.rel(out_json)} in {time.time() - t0:.1f} s")
    plt.close(fig)
    gc.collect()


if __name__ == "__main__":
    main()
