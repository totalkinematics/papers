#!/usr/bin/env python3
"""Render the P1 ecosystem hero plate: tk1, hand1, glove1 and dog1, left to right.

Source geometry is the committed portal archives of totalkinematics.tech at
commit 65bfe3ff23459f53cadc77438bb33fa7ee69eec7:
public/{tk1,hand1,glove1,dog1}/{model,motion}.{json,bin.gz}. They are read
straight from git (``git show <commit>:<path>``), so no checkout is touched,
and decoded with the portal's own algorithm (stride-3 prefix sums and
per-mesh 16-bit dequantisation).

Each robot is drawn at its own uniform scale, not at a common scale: its
height is set relative to tk1 (REL_HEIGHT) so that the hand-sized robots stay
legible next to a 1.1 m humanoid. All four stand on one z = 0 plane at equal
depth along the camera's ground-plane right vector and share one perspective
camera, one light rig and one tone mapping. The plate follows
_design_system/cad_plate_spec.md for P1: 6.5 x 3.25 in, 3900 x 1950 px RGB at
600 dpi, rendered at 2x and box-downsampled, continuous ramp shading (albedo
t1), 0.9 pt tkink silhouettes, 0.5 pt tkslatedeep creases wherever adjacent
triangles meet at more than 28 degrees, edges kept only where the z-buffer
says they are visible to 0.05 mm (the rule of tkhand/tools/guide/render.py),
0.5 pt tkslate ghost silhouettes and one computed contact shadow no darker
than ghost t3. The plate carries no labels; the figure script
gen_ecosystem_hero.py sets them as vector text from the per-robot bounding
boxes recorded in the sidecar.

Usage, from the paper folder (repository-relative paths only):
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
        VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \\
        python3 -B figures/gen_plate_ecosystem_hero.py
Options: --portal-repo (default: the totalkinematics.tech checkout beside the
papers folder, or $TK_PORTAL_REPO), --public-dir (read an extracted public/
tree instead of git), --preview OUT_DIR (quarter-size draft for choosing
yaws; never written into the paper folder).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
os.environ.setdefault("MPLBACKEND", "Agg")

HERE = Path(__file__).resolve().parent
DS = (HERE / ".." / ".." / ".." / "_design_system").resolve()
if str(DS) not in sys.path:
    sys.path.insert(0, str(DS))

import numpy as np  # noqa: E402
import scipy  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402
from scipy import ndimage  # noqa: E402

import tk_plot_style as tk  # noqa: E402

GRID = 65535
PLATE_W_IN = tk.WIDE_WIDTH_IN          # 6.5 in
PLATE_H_IN = 3.25                      # P1 hero, 2:1
DPI = tk.HERO_DPI                      # 600 dpi
SS = tk.PLATE_SPEC["supersample"]      # 2x, box downsample

FOVY_DEG = 16.0                        # long lens (spec: <= 20 deg)
ELEV_DEG = 16.0                        # spec: 10..25 deg
AZIM_DEG = -32.0                       # front-left three-quarter
FILL_TARGET = 0.85                     # spec: 0.78..0.86 of the limiting dimension
CENTRE_Y = 0.495                       # a little above the geometric centre

KEY_LIGHT = np.array(tk.PLATE_SPEC["key_light_camera"], dtype=np.float64)
KEY_LIGHT /= np.linalg.norm(KEY_LIGHT)
FILL_LIGHT = np.array((0.55, -0.15, 0.82), dtype=np.float64)   # spec section 6
FILL_LIGHT /= np.linalg.norm(FILL_LIGHT)
FILL_RATIO = float(tk.PLATE_SPEC["fill_ratio"])
AMBIENT = float(tk.PLATE_SPEC["ambient"])
SPECULAR = float(tk.PLATE_SPEC["specular"])

PORTAL_REPO_NAME = "totalkinematics.tech"
PORTAL_COMMIT = "65bfe3ff23459f53cadc77438bb33fa7ee69eec7"
STEM = "tk1-ecosystem-hero"
ROBOTS = ("tk1", "hand1", "glove1", "dog1")      # left to right
# Drawn height relative to tk1. Each robot keeps its own uniform scale.
REL_HEIGHT = {"tk1": 1.00, "hand1": 0.86, "glove1": 0.50, "dog1": 0.56}
# Yaw about +Z (degrees) applied before placement; chosen from quarter-size previews.
YAW_DEG = {"tk1": -125.0, "hand1": 70.0, "glove1": 110.0, "dog1": -20.0}
GAP_FRAC = 0.26                        # gap between neighbours, in tk1 heights
CREASE_DEG = float(tk.PLATE_SPEC.get("crease_deg", 28.0))   # spec section 7
DEPTH_EPS_MM = 0.05                    # spec section 7, in each robot's model millimetres
SHADOW_MASK_W = 244                    # contact-shadow mask width (px), fixed for every render size
SHADOW_BLUR_PX = 3.5                   # Gaussian blur radius on that mask (px)
LICENCE = {
    "tk1": "original (vendor RobStride actuator and SO-101 gripper geometry modelled in tk1)",
    "hand1": "original (MG90S and MG996R servo envelopes modelled in hand1)",
    "glove1": "original (DYNAMIXEL XL330 servo envelopes modelled in glove1; wearer hand is a reference mesh)",
    "dog1": "original",
}


def _sums(stepped: np.ndarray) -> np.ndarray:
    return np.cumsum(stepped.astype(np.int64), axis=0).astype(stepped.dtype)


def _quat_matrix(q: np.ndarray) -> np.ndarray:
    x, y, z, w = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
        [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
        [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float64)


def _rot_z(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)


class Archive:
    """Reads public/<robot>/<file> from git at the pinned commit, or from a folder."""

    def __init__(self, portal_repo: Path | None, public_dir: Path | None):
        self.portal_repo = portal_repo
        self.public_dir = public_dir

    def read(self, robot: str, name: str) -> bytes:
        if self.public_dir is not None:
            return (self.public_dir / robot / name).read_bytes()
        out = subprocess.run(
            ["git", "-C", str(self.portal_repo), "show", f"{PORTAL_COMMIT}:public/{robot}/{name}"],
            check=True, capture_output=True)
        return out.stdout


def mesh_edges(verts: np.ndarray, tris: np.ndarray):
    """Every edge shared by two triangles: (vertex pairs, face 0, face 1, is-crease).

    Vertices are welded at 0.01 mm before matching, so split normals in the index
    buffer do not break adjacency. A crease is a shared edge whose triangles meet at
    more than CREASE_DEG. Computed once per mesh in its own model frame (rotation and
    uniform scale do not change dihedral angles).
    """
    empty = (np.zeros((0, 2), np.int64), np.zeros(0, np.int64), np.zeros(0, np.int64),
             np.zeros(0, bool))
    if not len(tris):
        return empty
    q = np.round(verts * 1e5).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    ft = inv[tris]
    edges_w = np.vstack([np.sort(ft[:, [0, 1]], axis=1),
                         np.sort(ft[:, [1, 2]], axis=1),
                         np.sort(ft[:, [2, 0]], axis=1)])
    orig_e = np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    faces_id = np.tile(np.arange(len(tris)), 3)
    max_v = int(edges_w.max()) + 1
    keys = edges_w[:, 0].astype(np.int64) * max_v + edges_w[:, 1].astype(np.int64)
    order = np.argsort(keys, kind="mergesort")
    ks = keys[order]
    same = ks[:-1] == ks[1:]
    if not same.any():
        return empty
    idx0 = order[:-1][same]
    idx1 = order[1:][same]
    f0, f1 = faces_id[idx0], faces_id[idx1]
    n = np.cross(verts[tris[:, 1]] - verts[tris[:, 0]], verts[tris[:, 2]] - verts[tris[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-18)
    cosang = np.clip(np.einsum("ij,ij->i", n[f0], n[f1]), -1.0, 1.0)
    crease = cosang < math.cos(math.radians(CREASE_DEG))
    return orig_e[idx0], f0, f1, crease


def load_robot(arc: Archive, robot: str, frame: int = 0):
    raw = {fn: arc.read(robot, fn) for fn in ("model.json", "model.bin.gz",
                                               "motion.json", "motion.bin.gz")}
    manifest = json.loads(raw["model.json"].decode("utf-8"))
    header = json.loads(raw["motion.json"].decode("utf-8"))
    geom = gzip.decompress(raw["model.bin.gz"])
    mbytes = gzip.decompress(raw["motion.bin.gz"])

    m_off, m_cnt = header["motion"]
    motion = np.frombuffer(mbytes, np.float32, m_cnt, m_off).reshape(
        header["frames"], len(header["links"]), 7)
    pose_map = dict(zip(header["links"], motion[frame % header["frames"]]))

    def decode_mesh(idx: int):
        e = manifest["meshes"][idx]
        low = np.array(e["low"], dtype=np.float64)
        span = np.array(e["span"], dtype=np.float64)
        poff, pcnt = e["position"]
        vgrid = _sums(np.frombuffer(geom, np.uint16, pcnt, poff).reshape(-1, 3))
        verts = low + (vgrid / GRID) * span
        ioff, icnt = e["index"]
        ikind = np.uint32 if e["wide"] else np.uint16
        tris = _sums(np.frombuffer(geom, ikind, icnt, ioff).reshape(-1, 3)).astype(np.int64)
        return verts, tris, mesh_edges(verts, tris)

    cache = {i: decode_mesh(i) for i in range(len(manifest["meshes"]))}
    items = []
    mirrored = 0

    def placed(mesh_idx: int, m: np.ndarray):
        nonlocal mirrored
        v, t, edges = cache[mesh_idx]
        if np.linalg.det(m[:3, :3]) < 0.0:      # a mirrored instance: keep faces outward
            mirrored += 1
            t = t[:, ::-1]
        return v @ m[:3, :3].T + m[:3, 3], t, edges

    for link in manifest["links"]:
        p = pose_map[link["name"]]
        world = np.eye(4, dtype=np.float64)
        world[:3, :3] = _quat_matrix(p[3:])
        world[:3, 3] = p[:3]
        grp = link.get("group", "")
        if link["mesh"] is not None:
            ramp = "ghost" if (robot == "glove1" and grp == "wearer") else "neutral"
            items.append((ramp, *placed(link["mesh"], world)))
        for inst in link["instances"]:
            local = np.array(inst["matrix"], dtype=np.float64).reshape(4, 4).T
            m = world @ local
            if robot == "tk1":
                ramp = "metal"                     # RobStride actuators, bought-in
            elif robot == "hand1" and inst["mesh"] == 3:
                ramp = "metal"                     # servo bodies
            elif robot == "glove1" and grp == "wearer":
                ramp = "ghost"
            elif robot == "glove1" and grp == "deck":
                ramp = "metal"                     # XL330 servos on the deck
            else:
                ramp = "neutral"
            items.append((ramp, *placed(inst["mesh"], m)))
    digests = {fn: hashlib.sha256(b).hexdigest() for fn, b in raw.items()}
    return manifest, header, items, digests, mirrored


def hex_rgb_f(hx: str) -> np.ndarray:
    hx = hx.lstrip("#")
    return np.array([int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)], dtype=np.float64)


def make_ramp_lut(ramp_name: str, n: int = 256) -> np.ndarray:
    """256-entry RGB LUT bounded by the ramp's t3 (dark) and t0 (light); never FFFFFF."""
    tones = [hex_rgb_f(hx) for hx in tk.TK_PLATE_TONES[ramp_name]]  # t0..t3
    anchors_u = np.array([0.0, 0.35, 0.70, 1.0])
    anchors_rgb = np.array([tones[3], tones[2], tones[1], tones[0]])
    us = np.linspace(0.0, 1.0, n)
    lut = np.empty((n, 3), dtype=np.uint8)
    for ch in range(3):
        lut[:, ch] = np.clip(np.round(np.interp(us, anchors_u, anchors_rgb[:, ch])), 0, 254).astype(np.uint8)
    return lut


def rasterize_zbuf_f32(xy: np.ndarray, z: np.ndarray, w: int, h: int):
    """float32/int32 numpy z-buffer (largest z wins; camera looks down -z)."""
    zbuf = np.full(h * w, -1e30, dtype=np.float32)
    ibuf = np.full(h * w, -1, dtype=np.int32)
    x0 = np.floor(xy[:, :, 0].min(axis=1)).astype(np.int64)
    y0 = np.floor(xy[:, :, 1].min(axis=1)).astype(np.int64)
    bw = np.ceil(xy[:, :, 0].max(axis=1)).astype(np.int64) - x0 + 1
    bh = np.ceil(xy[:, :, 1].max(axis=1)).astype(np.int64) - y0 + 1
    valid = (bw > 0) & (bh > 0)
    if not valid.any():
        return zbuf.reshape(h, w), ibuf.reshape(h, w)
    kw = np.maximum(1, np.ceil(np.log2(np.maximum(bw, 1))).astype(np.int64))
    kh = np.maximum(1, np.ceil(np.log2(np.maximum(bh, 1))).astype(np.int64))
    a, b, c = xy[:, 0], xy[:, 1], xy[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    for key in sorted(set(zip(kw.tolist(), kh.tolist()))):
        sel = np.flatnonzero((kw == key[0]) & (kh == key[1]) & (area > 1e-6))
        if not len(sel):
            continue
        gw, gh = 1 << key[0], 1 << key[1]
        step = max(1, 2_500_000 // (gw * gh))
        ox, oy = np.meshgrid(np.arange(gw, dtype=np.int64), np.arange(gh, dtype=np.int64))
        ox, oy = ox.ravel(), oy.ravel()
        for s in range(0, len(sel), step):
            t = sel[s:s + step]
            px = x0[t, None] + ox[None, :]
            py = y0[t, None] + oy[None, :]
            cx = px + 0.5
            cy = py + 0.5
            ax_, ay_ = a[t, 0, None], a[t, 1, None]
            bx_, by_ = b[t, 0, None], b[t, 1, None]
            cx_, cy_ = c[t, 0, None], c[t, 1, None]
            w0 = (bx_ - cx) * (cy_ - cy) - (by_ - cy) * (cx_ - cx)
            w1 = (cx_ - cx) * (ay_ - cy) - (cy_ - cy) * (ax_ - cx)
            w2 = area[t, None] - w0 - w1
            ok = (w0 >= 0) & (w1 >= 0) & (w2 >= 0) & (px >= 0) & (px < w) & (py >= 0) & (py < h)
            if not ok.any():
                continue
            zz = ((w0 * z[t, 0, None] + w1 * z[t, 1, None] + w2 * z[t, 2, None]) / area[t, None]).astype(np.float32)
            pix = (py * w + px)[ok]
            zz = zz[ok]
            tri = np.broadcast_to(t[:, None].astype(np.int32), ok.shape)[ok]
            keep = zz > zbuf[pix]
            if not keep.any():
                continue
            pix, zz, tri = pix[keep], zz[keep], tri[keep]
            order = np.argsort(zz, kind="stable")
            zbuf[pix[order]] = zz[order]
            ibuf[pix[order]] = tri[order]
    return zbuf.reshape(h, w), ibuf.reshape(h, w)


def cull_segments_f32(p0_z, p1_z, q0_px, q1_px, g0, g1, zfar, ibuf, w: int, h: int,
                      depth_eps: float):
    """Split projected edges into the stretches that are visible.

    A sample is visible when it lies no more than depth_eps behind the farthest depth
    in its 3 x 3 neighbourhood (the rule of tkhand/tools/guide/render.py, spec section
    7), or when the front-most triangle at its pixel is one of the edge's own two
    triangles (g0, g1: ids in the raster's triangle list, -2 for a back face), which
    keeps concave creases unbroken without letting hidden edges through.
    """
    if not len(p0_z):
        return []
    dist = np.hypot(q1_px[:, 0] - q0_px[:, 0], q1_px[:, 1] - q0_px[:, 1])
    n = np.maximum(2, np.ceil(dist / 2.0).astype(np.int64) + 1)
    out = []
    for count in np.unique(n):
        m = n == count
        tt = np.linspace(0.0, 1.0, int(count))[None, :]
        sx = q0_px[m, 0, None] + (q1_px[m, 0, None] - q0_px[m, 0, None]) * tt
        sy = q0_px[m, 1, None] + (q1_px[m, 1, None] - q0_px[m, 1, None]) * tt
        sz = p0_z[m, None] + (p1_z[m, None] - p0_z[m, None]) * tt
        ix = np.clip(sx.astype(np.int64), 0, w - 1)
        iy = np.clip(sy.astype(np.int64), 0, h - 1)
        vis = sz >= zfar[iy, ix] - depth_eps
        ib = ibuf[iy, ix]
        vis |= (ib == g0[m, None]) | (ib == g1[m, None])
        padv = np.zeros((vis.shape[0], vis.shape[1] + 2), dtype=bool)
        padv[:, 1:-1] = vis
        start = np.argwhere(padv[:, 1:-1] & ~padv[:, :-2])
        stop = np.argwhere(padv[:, 1:-1] & ~padv[:, 2:])
        if not len(start):
            continue
        seg = np.stack([
            np.stack([sx[start[:, 0], start[:, 1]], sy[start[:, 0], start[:, 1]]], axis=1),
            np.stack([sx[stop[:, 0], stop[:, 1]], sy[stop[:, 0], stop[:, 1]]], axis=1),
        ], axis=1)
        keep = np.hypot(seg[:, 1, 0] - seg[:, 0, 0], seg[:, 1, 1] - seg[:, 0, 1]) > 1.2
        if keep.any():
            out.append(seg[keep])
    return out


def render(arc: Archive, out_dir: Path, preview: bool, command: str):
    out_w = round(PLATE_W_IN * DPI)            # 3900 px
    out_h = round(PLATE_H_IN * DPI)            # 1950 px
    ss = SS
    if preview:                                # quarter-size draft, no supersampling
        out_w, out_h, ss = out_w // 4, out_h // 4, 1
    buf_w, buf_h = out_w * ss, out_h * ss
    px_per_pt = (out_w / (PLATE_W_IN * 72.0)) * ss
    sil_px = max(1, round(tk.LINE_WIDTHS_PT["silhouette"] * px_per_pt))     # 15 at 2x
    crease_px = max(1, round(tk.LINE_WIDTHS_PT["crease"] * px_per_pt))      # 8 at 2x
    ghost_px = crease_px                                                     # 0.5 pt

    # Camera basis (shared by placement and projection).
    el, az = math.radians(ELEV_DEG), math.radians(AZIM_DEG)
    cam_dir = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
    cam_dir /= np.linalg.norm(cam_dir)
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(world_up, cam_dir)
    right /= np.linalg.norm(right)
    upv = np.cross(cam_dir, right)
    fwd_ground = np.array([cam_dir[0], cam_dir[1], 0.0])
    fwd_ground /= np.linalg.norm(fwd_ground)
    cam_rot = np.array([right, upv, cam_dir], dtype=np.float64)

    # Load, ground, scale and yaw each robot about its own footprint centre.
    loaded = {}
    for robot in ROBOTS:
        manifest, header, items, digests, mirrored = load_robot(arc, robot, frame=0)
        v_cat = np.vstack([it[1] for it in items])
        lo, hi = v_cat.min(axis=0), v_cat.max(axis=0)
        loaded[robot] = dict(manifest=manifest, header=header, items=items, digests=digests,
                             lo=lo, hi=hi, height=float(hi[2] - lo[2]), mirrored=mirrored)
    h_ref = loaded["tk1"]["height"]
    cursor = 0.0
    gap = GAP_FRAC * h_ref
    all_items = []
    layout = {}
    for robot in ROBOTS:
        d = loaded[robot]
        scale = REL_HEIGHT[robot] * h_ref / d["height"]
        centre = np.array([0.5 * (d["lo"][0] + d["hi"][0]), 0.5 * (d["lo"][1] + d["hi"][1]), d["lo"][2]])
        R = _rot_z(YAW_DEG[robot])
        posed = []
        for ramp, v, t, edges in d["items"]:
            vw = ((v - centre) * scale) @ R.T
            posed.append((ramp, vw, t, edges))
        v_all = np.vstack([p[1] for p in posed])
        r_proj = v_all @ right
        f_proj = v_all @ fwd_ground
        r_lo, r_hi = float(r_proj.min()), float(r_proj.max())
        f_mid = 0.5 * float(f_proj.min() + f_proj.max())
        offset = (cursor - r_lo) * right - f_mid * fwd_ground
        cursor += (r_hi - r_lo) + gap
        eps = DEPTH_EPS_MM * 1e-3 * scale       # 0.05 model-mm in plate metres
        for ramp, vw, t, edges in posed:
            all_items.append((robot, ramp, vw + offset, t, edges, eps))
        layout[robot] = {"scale": round(scale, 6), "height_m": round(d["height"], 4),
                         "rel_height": REL_HEIGHT[robot], "yaw_deg": YAW_DEG[robot]}

    v_all = np.vstack([it[2] for it in all_items])
    lo, hi = v_all.min(axis=0), v_all.max(axis=0)
    target = np.array([0.5 * (lo[0] + hi[0]), 0.5 * (lo[1] + hi[1]), 0.46 * hi[2]])
    fovy = math.radians(FOVY_DEG)
    f_px = (buf_h / 2.0) / math.tan(fovy / 2.0)

    def project(pts_w, cam_pos, cx_p, cy_p):
        vc = (pts_w - cam_pos) @ cam_rot.T
        depth = -vc[:, 2]
        px = cx_p + f_px * (vc[:, 0] / depth)
        py = cy_p - f_px * (vc[:, 1] / depth)
        return vc, np.stack([px, py], axis=1), depth

    d_lo, d_hi = 0.5, 60.0
    for _ in range(50):
        d_mid = 0.5 * (d_lo + d_hi)
        _, p2, _ = project(v_all, target + cam_dir * d_mid, buf_w * 0.5, buf_h * 0.5)
        frac = max((p2[:, 0].max() - p2[:, 0].min()) / buf_w, (p2[:, 1].max() - p2[:, 1].min()) / buf_h)
        if frac > FILL_TARGET:
            d_lo = d_mid
        else:
            d_hi = d_mid
    cam_pos = target + cam_dir * (0.5 * (d_lo + d_hi))
    _, p2, _ = project(v_all, cam_pos, buf_w * 0.5, buf_h * 0.5)
    cx_px = buf_w * 0.5 + (buf_w * 0.50 - 0.5 * (p2[:, 0].min() + p2[:, 0].max()))
    cy_px = buf_h * 0.5 + (buf_h * CENTRE_Y - 0.5 * (p2[:, 1].min() + p2[:, 1].max()))
    _, p2, _ = project(v_all, cam_pos, cx_px, cy_px)
    w_frac = (p2[:, 0].max() - p2[:, 0].min()) / buf_w
    h_frac = (p2[:, 1].max() - p2[:, 1].min()) / buf_h
    margin = min(p2[:, 0].min(), buf_w - p2[:, 0].max(), p2[:, 1].min(), buf_h - p2[:, 1].max())
    margin_frac = margin / min(buf_w, buf_h)
    assert 0.78 <= max(w_frac, h_frac) <= 0.86, (w_frac, h_frac)
    assert margin_frac >= 0.06, margin_frac

    # Per-robot projected boxes in output pixels and inches (for the label row).
    for robot in ROBOTS:
        pts = np.vstack([it[2] for it in all_items if it[0] == robot])
        _, pp, _ = project(pts, cam_pos, cx_px, cy_px)
        x0, x1 = pp[:, 0].min() / ss, pp[:, 0].max() / ss
        y0, y1 = pp[:, 1].min() / ss, pp[:, 1].max() / ss
        k = PLATE_W_IN / out_w
        layout[robot].update({
            "bbox_px": [round(float(v), 1) for v in (x0, y0, x1, y1)],
            "centre_x_in": round(float(0.5 * (x0 + x1) * k), 4),
            "left_in": round(float(x0 * k), 4), "right_in": round(float(x1 * k), 4),
            "bottom_in_from_top": round(float(y1 * k), 4),
        })

    luts = {rn: make_ramp_lut(rn, 256) for rn in ("neutral", "metal", "ghost")}
    tri_xy, tri_z, tri_rgb, cam_items = [], [], [], []
    half_vec = KEY_LIGHT + np.array([0.0, 0.0, 1.0])
    half_vec /= np.linalg.norm(half_vec)
    base = 0
    for robot, ramp, vw, tris, edges, eps in all_items:
        vc, px, _ = project(vw, cam_pos, cx_px, cy_px)
        t_px = px[tris]
        a, b, c = t_px[:, 0], t_px[:, 1], t_px[:, 2]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        front = area < -1e-6
        keep = np.flatnonzero(front)
        gid = np.full(len(tris), -2, dtype=np.int64)
        gid[keep] = base + np.arange(len(keep))
        base += len(keep)
        cam_items.append((robot, ramp, vc, px, front, gid, edges, eps))
        if not len(keep):
            continue
        kt = tris[keep]
        n = np.cross(vc[kt[:, 1]] - vc[kt[:, 0]], vc[kt[:, 2]] - vc[kt[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        nd_key = np.clip(n @ KEY_LIGHT, 0.0, 1.0)
        nd_fill = np.clip(n @ FILL_LIGHT, 0.0, 1.0)
        spec = np.power(np.clip(n @ half_vec, 0.0, 1.0), 12.0)
        inten = AMBIENT + 1.0 * nd_key + FILL_RATIO * nd_fill + SPECULAR * spec
        u = np.clip((inten - 0.25) / 1.28, 0.0, 1.0)
        idx = np.clip(np.round(u * 255.0).astype(np.int64), 0, 255)
        tri_xy.append(t_px[keep][:, ::-1].astype(np.float32))
        tri_z.append(vc[kt][:, ::-1, 2].astype(np.float32))
        tri_rgb.append(luts[ramp][idx])
    zbuf, ibuf = rasterize_zbuf_f32(np.vstack(tri_xy), np.vstack(tri_z), buf_w, buf_h)
    rgb_all = np.vstack(tri_rgb)
    del tri_xy, tri_z, tri_rgb

    # Contact shadow: vertices near z = 0 splatted onto the ground, dilated and blurred.
    # The mask has a fixed resolution so preview and full renders get the same shadow.
    sw = SHADOW_MASK_W
    sh = max(4, int(round(SHADOW_MASK_W * out_h / out_w)))
    s_mask = np.zeros((sh, sw), dtype=np.float32)
    scale_s = sw / buf_w
    near_z = 0.28 * h_ref / 1.11          # tk1-relative band (0.28 m on a 1.11 m robot)
    for _, ramp, vw, _, _, _ in all_items:
        if ramp == "ghost":
            continue
        near = vw[:, 2] <= near_z
        if not np.any(near):
            continue
        vg = vw[near].copy()
        weight = np.exp(-vg[:, 2] / (0.09 * h_ref / 1.11)).astype(np.float32)
        vg[:, 2] = 0.0
        _, pg, _ = project(vg, cam_pos, cx_px, cy_px)
        ix = np.clip(np.round(pg[:, 0] * scale_s).astype(np.int64), 0, sw - 1)
        iy = np.clip(np.round(pg[:, 1] * scale_s).astype(np.int64), 0, sh - 1)
        np.maximum.at(s_mask, (iy, ix), weight)
    s_img = Image.fromarray(np.clip(s_mask * 255.0, 0, 255).astype(np.uint8), mode="L")
    s_img = s_img.filter(ImageFilter.MaxFilter(5))
    s_img = s_img.filter(ImageFilter.GaussianBlur(radius=SHADOW_BLUR_PX))
    s_full = np.asarray(s_img.resize((buf_w, buf_h), resample=Image.Resampling.BILINEAR),
                        dtype=np.float32) / 255.0
    bx, by = int(buf_w * 0.04), int(buf_h * 0.04)
    s_full[:by, :] = 0.0
    s_full[-by:, :] = 0.0
    s_full[:, :bx] = 0.0
    s_full[:, -bx:] = 0.0
    ghost_t3 = hex_rgb_f(tk.TK_PLATE_TONES["ghost"][3])        # E4E5E9, the darkest allowed
    s_alpha = np.clip(s_full * 0.78, 0.0, 0.82)[:, :, None]
    rgb_buf = np.round(255.0 * (1.0 - s_alpha) + ghost_t3[None, None, :] * s_alpha).astype(np.uint8)
    del s_full, s_alpha
    hit = ibuf >= 0
    shadow_darkest = rgb_buf[~hit].min(axis=0)                 # ground pixels only
    assert np.all(shadow_darkest >= ghost_t3), shadow_darkest
    shadow_darkest_hex = "#" + "".join(f"{int(v):02X}" for v in shadow_darkest)
    rgb_buf[hit] = rgb_all[ibuf[hit]]

    zfar = ndimage.minimum_filter(zbuf, size=3, mode="nearest")
    sil_segs, ghost_segs, crease_segs = [], [], []
    n_sil_edges = n_crease_edges = 0
    for robot, ramp, vc, px, front, gid, edges, eps in cam_items:
        e, f0, f1, is_crease = edges
        if not len(e):
            continue
        fr0, fr1 = front[f0], front[f1]
        is_sil = fr0 != fr1
        want_c = is_crease & fr0 & fr1 if ramp != "ghost" else np.zeros_like(is_sil)
        for sel, bucket in ((is_sil, ghost_segs if ramp == "ghost" else sil_segs),
                            (want_c, crease_segs)):
            if not sel.any():
                continue
            es = e[sel]
            segs = cull_segments_f32(vc[es[:, 0], 2], vc[es[:, 1], 2], px[es[:, 0]], px[es[:, 1]],
                                     gid[f0[sel]], gid[f1[sel]], zfar, ibuf, buf_w, buf_h, eps)
            bucket.extend(segs)
        n_sil_edges += int(is_sil.sum())
        n_crease_edges += int(want_c.sum())
    img = Image.fromarray(rgb_buf, mode="RGB")
    draw = ImageDraw.Draw(img)

    def draw_segs(seg_list, color_hex: str, width_px: int):
        col = tuple(int(c) for c in hex_rgb_f(color_hex))
        for arr in seg_list:
            for s in arr:
                draw.line([(float(s[0, 0]), float(s[0, 1])), (float(s[1, 0]), float(s[1, 1]))],
                          fill=col, width=width_px)

    draw_segs(crease_segs, tk.TK_PALETTE["slatedeep"], crease_px)
    draw_segs(ghost_segs, tk.TK_PALETTE["slate"], ghost_px)
    draw_segs(sil_segs, tk.TK_PALETTE["ink"], sil_px)
    if ss > 1:
        img = img.resize((out_w, out_h), resample=Image.Resampling.BOX)
    arr = np.asarray(img)
    for ry, rx in ((0, 0), (0, out_w - 1), (out_h - 1, 0), (out_h - 1, out_w - 1)):
        assert tuple(arr[ry, rx]) == (255, 255, 255), (ry, rx, arr[ry, rx])

    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / f"{STEM}.png"
    img.save(png_path, format="PNG", dpi=(DPI if not preview else DPI // 4,) * 2, optimize=True)
    print(f"wrote {png_path.name} ({out_w}x{out_h} RGB); fill w={w_frac:.3f} h={h_frac:.3f} "
          f"margin={margin_frac:.3f}; silhouette edges={n_sil_edges} crease edges={n_crease_edges}; "
          f"visible runs: silhouette={sum(len(a) for a in sil_segs)} "
          f"ghost={sum(len(a) for a in ghost_segs)} crease={sum(len(a) for a in crease_segs)}; "
          f"shadow darkest {shadow_darkest_hex}")
    for robot in ROBOTS:
        print(f"  {robot}: mirrored instances {loaded[robot]['mirrored']}; {layout[robot]}")
    if preview:
        return

    sources, upstream = [], {}
    for robot in ROBOTS:
        upstream[robot] = loaded[robot]["manifest"]["source"]
        for fn in ("model.json", "model.bin.gz", "motion.json", "motion.bin.gz"):
            sources.append({"repo": PORTAL_REPO_NAME, "commit": PORTAL_COMMIT,
                            "path": f"public/{robot}/{fn}",
                            "sha256": loaded[robot]["digests"][fn],
                            "licence": LICENCE[robot]})
    sidecar = {
        "schema": "tk-plate/1",
        "stem": STEM,
        "type": "P1",
        "honesty": "digital render of repository geometry; not a photograph",
        "sources": sources,
        "upstream_pins": upstream,
        "pose": {
            "source": "public/{tk1,hand1,glove1,dog1}/motion.bin.gz, frame 0 of each committed portal archive",
            "joints_rad": {"tk1": "frame 0", "hand1": "frame 0", "glove1": "frame 0", "dog1": "frame 0"},
            "scale": "each robot at its own uniform scale (height relative to tk1); not a common scale",
        },
        "layout": {
            "order": list(ROBOTS),
            "placement": "equal depth along the camera ground-plane right vector, all on z = 0",
            "gap_tk1_heights": GAP_FRAC,
            "robots": layout,
        },
        "camera": {
            "projection": "perspective",
            "direction": [round(float(x), 4) for x in cam_dir],
            "up": [0.0, 0.0, 1.0],
            "fovy_deg": FOVY_DEG,
            "elevation_deg": ELEV_DEG,
            "azimuth_deg": AZIM_DEG,
            "frame_fill": round(float(max(w_frac, h_frac)), 4),
            "min_margin_frac": round(float(margin_frac), 4),
        },
        "lights": {
            "key_camera": list(tk.PLATE_SPEC["key_light_camera"]),
            "fill_camera": [0.55, -0.15, 0.82],
            "fill_ratio": FILL_RATIO,
            "ambient": AMBIENT,
            "specular": SPECULAR,
        },
        "tones": {"default": "neutral", "bought_in": "metal", "context": "ghost",
                  "subject": "none (overview plate; no part under discussion)"},
        "edges": {
            "crease_deg": CREASE_DEG,
            "crease_source": "shared triangle edges whose faces meet at more than crease_deg "
                             "(vertices welded at 0.01 mm)",
            "depth_eps_mm": DEPTH_EPS_MM,
            "depth_eps_units": "each robot's model millimetres (scaled with the robot)",
            "visibility": "sampled every buffer 2 px; visible if within depth_eps of the farthest "
                          "depth in the 3 x 3 neighbourhood (tkhand/tools/guide/render.py) or if "
                          "one of the edge's own triangles is front-most at the sample",
            "silhouette_pt": tk.LINE_WIDTHS_PT["silhouette"],
            "crease_pt": tk.LINE_WIDTHS_PT["crease"],
            "ghost_silhouette_pt": tk.LINE_WIDTHS_PT["crease"],
            "buffer_px": {"silhouette": sil_px, "crease": crease_px, "ghost": ghost_px},
            "edge_counts": {"silhouette_edges": n_sil_edges, "crease_edges": n_crease_edges},
        },
        "shadow": {"type": "computed contact shadow (near-ground vertices, dilated and blurred)",
                   "mask_px": [SHADOW_MASK_W, int(round(SHADOW_MASK_W * out_h / out_w))],
                   "dilation_px": 5,
                   "blur_radius_px": SHADOW_BLUR_PX,
                   "darkest_allowed": "#" + tk.TK_PLATE_TONES["ghost"][3].lstrip("#"),
                   "darkest_rendered": shadow_darkest_hex},
        "colormap": None,
        "output": {
            "width_in": PLATE_W_IN,
            "height_in": PLATE_H_IN,
            "width_px": out_w,
            "height_px": out_h,
            "dpi": DPI,
            "supersample": SS,
            "supersample_method": "2x buffer, box (area) downsample",
            "formats": ["png"],
        },
        "command": command,
        "tools": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "pillow": Image.__version__,
            "tk_plot_style": tk.__version__,
        },
    }
    side = out_dir / f"{STEM}.plate.json"
    side.write_text(json.dumps(sidecar, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"wrote {side.name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--portal-repo", type=Path, default=None,
                    help="totalkinematics.tech checkout (default: $TK_PORTAL_REPO or the "
                         "checkout beside the papers folder)")
    ap.add_argument("--public-dir", type=Path, default=None,
                    help="read an extracted public/ tree at commit 65bfe3f instead of git")
    ap.add_argument("--preview", type=Path, default=None, metavar="OUT_DIR",
                    help="write a quarter-size draft to OUT_DIR (outside the paper folder)")
    ap.add_argument("--out-dir", type=Path, default=None,
                    help="write the full plate here instead of figures/plates (determinism checks)")
    args = ap.parse_args()
    portal = args.portal_repo
    if portal is None and args.public_dir is None:
        portal = Path(os.environ.get("TK_PORTAL_REPO", HERE.parents[3] / PORTAL_REPO_NAME))
    arc = Archive(portal, args.public_dir)
    command = ("PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 "
               "VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
               "python3 -B figures/gen_plate_ecosystem_hero.py")
    if args.preview is not None:
        render(arc, args.preview, preview=True, command=command)
    else:
        render(arc, args.out_dir or (HERE / "plates"), preview=False, command=command)


if __name__ == "__main__":
    main()
