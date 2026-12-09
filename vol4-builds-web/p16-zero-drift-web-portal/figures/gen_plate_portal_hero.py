#!/usr/bin/env python3
"""Render P1 hero plate of all four committed portal robots (tk1, hand1, glove1, dog1).

Decodes public/{tk1,hand1,glove1,dog1}/{model,motion}.{json,bin.gz} at pinned
portal commit 65bfe3ff23459f53cadc77438bb33fa7ee69eec7 via the exact tkmodel
algorithm (stride-3 modular prefix sums + per-mesh 16-bit dequantization),
places all four robots at true 1:1 physical scale on a shared z = 0 plane, and
renders a 6.5 x 3.25 in (3900 x 1950 px, 600 dpi, 2x supersampled) perspective
P1 hero PNG with continuous house-ramp shading (t1 albedos clamped inside each
ramp's t0..t3 L* span), 0.9 pt tkink silhouettes, 0.5 pt tkslatedeep B-Rep
edges, and a soft computed ground contact shadow (>= E4E5E9 fading to FFFFFF).

Usage (from the paper root, with repository-relative paths):
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
        VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python -B \
        figures/gen_plate_portal_hero.py \
        --public-dir "${TOTALKINEMATICS_PORTAL_REPO:-../../../totalkinematics.tech}/public"
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import os
import platform
import sys
from pathlib import Path

sys.dont_write_bytecode = True
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
os.environ.setdefault("MPLBACKEND", "Agg")

HERE = Path(__file__).resolve().parent
DS = (HERE / ".." / ".." / ".." / "_design_system").resolve()
if str(DS) not in sys.path:
    sys.path.insert(0, str(DS))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
import scipy  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402
from scipy import ndimage  # noqa: E402

import tk_plot_style as tk  # noqa: E402

GRID = 65535
PLATE_W_IN = tk.WIDE_WIDTH_IN          # 6.5 in
PLATE_H_IN = 3.25                      # 2:1 hero aspect
DPI = tk.HERO_DPI                      # 600 dpi
OUT_W_PX = round(PLATE_W_IN * DPI)     # 3900 px
OUT_H_PX = round(PLATE_H_IN * DPI)     # 1950 px
SS = tk.PLATE_SPEC["supersample"]      # 2x supersampling
BUF_W_PX = OUT_W_PX * SS               # 7800 px
BUF_H_PX = OUT_H_PX * SS               # 3900 px

FOVY_DEG = 16.0                        # <= 20 deg long-lens perspective
ELEV_DEG = 16.0                        # within 10..25 deg hero spec
AZIM_DEG = -32.0                       # front-left three-quarter look angle

KEY_LIGHT = np.array(tk.PLATE_SPEC["key_light_camera"], dtype=np.float64)
KEY_LIGHT /= np.linalg.norm(KEY_LIGHT)
FILL_LIGHT = np.array((0.55, -0.15, 0.82), dtype=np.float64)  # cad_plate_spec.md sec. 6
FILL_LIGHT /= np.linalg.norm(FILL_LIGHT)
FILL_RATIO = float(tk.PLATE_SPEC["fill_ratio"])
AMBIENT = float(tk.PLATE_SPEC["ambient"])
SPECULAR = float(tk.PLATE_SPEC["specular"])

PORTAL_COMMIT = "65bfe3ff23459f53cadc77438bb33fa7ee69eec7"
TK1_UPSTREAM_COMMIT = "167fc7ea797dfa9ff0da4bd24c9c9eb73943a87b"
STEM = "tk1-portal-hero"
ROBOTS = ("tk1", "dog1", "hand1", "glove1")
# Exact 0.9 pt silhouette at 600 dpi (7.50 px) = 15 px in 2x buffer (radius 7.0 px around 1-px contour)
SIL_RADIUS_2X = 7.0
# Exact 0.5 pt ghost silhouette / crease at 600 dpi (4.17 px) = 8 px in 2x buffer
GHOST_RADIUS_2X = 3.7
CREASE_WIDTH_2X = 8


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


def load_robot(folder: Path, robot: str, frame: int = 0):
    manifest = json.loads((folder / "model.json").read_text(encoding="utf-8"))
    header = json.loads((folder / "motion.json").read_text(encoding="utf-8"))
    geom = gzip.decompress((folder / "model.bin.gz").read_bytes())
    mbytes = gzip.decompress((folder / "motion.bin.gz").read_bytes())

    m_off, m_cnt = header["motion"]
    motion = np.frombuffer(mbytes, np.float32, m_cnt, m_off).reshape(
        header["frames"], len(header["links"]), 7
    )
    pose_map = dict(zip(header["links"], motion[frame % header["frames"]]))
    joints_rad = None
    if "jointData" in header and "joints" in header:
        j_off, j_cnt = header["jointData"]
        j_arr = np.frombuffer(mbytes, np.float32, j_cnt, j_off).reshape(
            header["frames"], len(header["joints"])
        )
        joints_rad = {}
        for jspec, deg_val in zip(header["joints"], j_arr[frame % header["frames"]]):
            val = math.radians(float(deg_val))
            joints_rad[jspec["name"]] = 0.0 if abs(val) < 1e-12 else round(val, 6)
    elif "servoDeg" in header and "joints" in header:
        j_off, j_cnt = header["servoDeg"]
        j_arr = np.frombuffer(mbytes, np.float32, j_cnt, j_off).reshape(
            header["frames"], len(header["joints"])
        )
        joints_rad = {}
        for jspec, deg_val in zip(header["joints"], j_arr[frame % header["frames"]]):
            val = math.radians(float(deg_val))
            joints_rad[jspec["name"]] = 0.0 if abs(val) < 1e-12 else round(val, 6)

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
        loff, lcnt = e["lines"]
        if lcnt > 0:
            lgrid = _sums(np.frombuffer(geom, np.uint16, lcnt, loff).reshape(-1, 3))
            lines = (low + (lgrid / GRID) * span).reshape(-1, 2, 3)
        else:
            lines = np.zeros((0, 2, 3), dtype=np.float64)
        return verts, tris, lines, bool(e["wide"])

    cache = {i: decode_mesh(i) for i in range(len(manifest["meshes"]))}
    items = []
    for link in manifest["links"]:
        p = pose_map[link["name"]]
        world = np.eye(4, dtype=np.float64)
        world[:3, :3] = _quat_matrix(p[3:])
        world[:3, 3] = p[:3]
        grp = link.get("group", "")
        if link["mesh"] is not None:
            v, t, l, is_wide = cache[link["mesh"]]
            if robot == "hand1" and is_wide:
                ramp = "subject"
            elif robot == "glove1" and grp == "wearer":
                ramp = "ghost"
            else:
                ramp = "neutral"
            items.append((ramp, v @ world[:3, :3].T + world[:3, 3],
                          t, l @ world[:3, :3].T + world[:3, 3]))
        for inst in link["instances"]:
            local = np.array(inst["matrix"], dtype=np.float64).reshape(4, 4).T
            m = world @ local
            v, t, l, _ = cache[inst["mesh"]]
            if robot == "tk1":
                ramp = "metal"
            elif robot == "hand1" and inst["mesh"] == 3:
                ramp = "metal"
            elif robot == "glove1" and grp == "wearer":
                ramp = "ghost"
            elif robot == "glove1" and grp == "deck":
                ramp = "metal"
            else:
                ramp = "neutral"
            items.append((ramp, v @ m[:3, :3].T + m[:3, 3],
                          t, l @ m[:3, :3].T + m[:3, 3]))
    return manifest, header, items, joints_rad


def hex_rgb_f(hx: str) -> np.ndarray:
    hx = hx.lstrip("#")
    return np.array([int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)], dtype=np.float64)


def make_ramp_lut(ramp_name: str, n: int = 256) -> np.ndarray:
    """Continuous 256-entry RGB LUT strictly bounded between ramp t3 (dark) and t0 (light)."""
    tones = [hex_rgb_f(hx) for hx in tk.TK_PLATE_TONES[ramp_name]]  # [t0, t1, t2, t3]
    # Parameter u in [0, 1]: 0 -> t3 (darkest), 0.35 -> t2, 0.70 -> t1 (albedo), 1.0 -> t0 (lightest)
    anchors_u = np.array([0.0, 0.35, 0.70, 1.0])
    anchors_rgb = np.array([tones[3], tones[2], tones[1], tones[0]])
    us = np.linspace(0.0, 1.0, n)
    lut = np.empty((n, 3), dtype=np.uint8)
    for ch in range(3):
        lut[:, ch] = np.clip(np.round(np.interp(us, anchors_u, anchors_rgb[:, ch])), 0, 254).astype(np.uint8)
    return lut


def silhouette_edges_np(verts: np.ndarray, tris: np.ndarray, front: np.ndarray) -> np.ndarray:
    if not len(tris):
        return np.zeros((0, 2), dtype=np.int64)
    q = np.round(verts * 1e5).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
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
    idx0 = order[:-1][same]
    idx1 = order[1:][same]
    is_sil = front[faces_id[idx0]] != front[faces_id[idx1]]
    return orig_e[idx0[is_sil]]


def rasterize_zbuf_f32(xy: np.ndarray, z: np.ndarray, w: int, h: int):
    """Memory-lean float32/int32 numpy z-buffer for 7800 x 3900 supersampled hero."""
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


def cull_segments_f32(p0_z: np.ndarray, p1_z: np.ndarray, q0_px: np.ndarray, q1_px: np.ndarray,
                      zfar: np.ndarray, w: int, h: int, depth_eps: float) -> list[np.ndarray]:
    if not len(p0_z):
        return []
    dist = np.hypot(q1_px[:, 0] - q0_px[:, 0], q1_px[:, 1] - q0_px[:, 1])
    # Sub-sample along segments every ~2 px in the 2x supersampled buffer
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


def render_hero(public_dir: Path, out_dir: Path):
    # True 1:1 physical-scale lineup on z = 0 ground plane, front-three-quarter facing camera.
    # Order left-to-right: tk1 (1.11 m), dog1 (0.51 m x 0.62 m), hand1 (0.56 m), glove1 (0.20 m).
    placements = [
        ("tk1",    -0.66,  0.00,  -125.0),
        ("dog1",    0.08, -0.02,   -20.0),
        ("hand1",   0.66,  0.02,    25.0),
        ("glove1",  1.00,  0.04,   155.0),
    ]

    all_items = []
    sources_meta = []
    upstream_pins = {}
    joints_by_robot = {}
    for robot, tx, ty, yaw_deg in placements:
        rdir = public_dir / robot
        manifest, header, items, j_rad = load_robot(rdir, robot, frame=0)
        joints_by_robot[robot] = j_rad
        if robot == "tk1":
            upstream_pins[robot] = {
                "repository": manifest["source"]["repository"],
                "commit": TK1_UPSTREAM_COMMIT,
                "manifest_commit_raw": manifest["source"]["commit"],
            }
        else:
            upstream_pins[robot] = manifest["source"]
        for fn in ("model.json", "model.bin.gz", "motion.json", "motion.bin.gz"):
            p = rdir / fn
            sources_meta.append({
                "repo": "totalkinematics.tech",
                "commit": PORTAL_COMMIT,
                "path": f"public/{robot}/{fn}",
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "licence": "original (vendor RobStride and SO-101 parts in tk1; MG90S/XL330 envelopes in hand1/glove1)"
                if robot in ("tk1", "hand1", "glove1") else "original",
            })
        # Ground each robot so min z = 0, centered on its own x/y midpoint, then rotate + place
        v_cat = np.vstack([it[1] for it in items])
        cx, cy, zmin = 0.5 * (v_cat[:, 0].min() + v_cat[:, 0].max()), 0.5 * (v_cat[:, 1].min() + v_cat[:, 1].max()), v_cat[:, 2].min()
        R = _rot_z(yaw_deg)
        offset = np.array([tx, ty, 0.0])
        for ramp, v, t, l in items:
            v0 = v - np.array([cx, cy, zmin])
            vw = v0 @ R.T + offset
            if len(l):
                l0 = l - np.array([cx, cy, zmin])
                lw = l0 @ R.T + offset
            else:
                lw = l
            all_items.append((robot, ramp, vw, t, lw))

    # Build perspective camera looking from front-left-above (+Y/-Y? Check robot +X forward -> camera along (+X, -Y, +Z))
    v_all = np.vstack([it[2] for it in all_items])
    lo, hi = v_all.min(axis=0), v_all.max(axis=0)
    target = np.array([0.5 * (lo[0] + hi[0]), 0.5 * (lo[1] + hi[1]), 0.46 * hi[2]])

    el = math.radians(ELEV_DEG)
    az = math.radians(AZIM_DEG)
    # Camera sits roughly along -Y (looking toward +Y) rotated by AZIM_DEG around Z, elevated by ELEV_DEG
    cam_dir = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)], dtype=np.float64)
    cam_dir /= np.linalg.norm(cam_dir)
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(world_up, cam_dir)
    right /= np.linalg.norm(right)
    upv = np.cross(cam_dir, right)
    cam_rot = np.array([right, upv, cam_dir], dtype=np.float64)  # x=right, y=up, z=towards camera

    fovy = math.radians(FOVY_DEG)
    f_px = (BUF_H_PX / 2.0) / math.tan(fovy / 2.0)

    # Solve exact camera distance so the projected bounding box fills ~82% of limiting dimension (within 78..86%)
    def project_pts(pts_w: np.ndarray, cam_pos: np.ndarray, cx_p: float, cy_p: float):
        vc = (pts_w - cam_pos) @ cam_rot.T
        depth = -vc[:, 2]  # positive forward distance from camera
        px = cx_p + f_px * (vc[:, 0] / depth)
        py = cy_p - f_px * (vc[:, 1] / depth)
        return vc, np.stack([px, py], axis=1), depth

    # Binary search distance for exact 82% limiting-dimension fill
    dist_lo, dist_hi = 1.5, 20.0
    for _ in range(40):
        dist_mid = 0.5 * (dist_lo + dist_hi)
        cpos = target + cam_dir * dist_mid
        _, p2, _ = project_pts(v_all, cpos, BUF_W_PX * 0.5, BUF_H_PX * 0.5)
        w_frac = (p2[:, 0].max() - p2[:, 0].min()) / BUF_W_PX
        h_frac = (p2[:, 1].max() - p2[:, 1].min()) / BUF_H_PX
        if max(w_frac, h_frac) > 0.82:
            dist_lo = dist_mid
        else:
            dist_hi = dist_mid
    cam_dist = 0.5 * (dist_lo + dist_hi)
    cam_pos = target + cam_dir * cam_dist

    # Center the projected bounding box at optical centre (49.0% y) with >= 8% vertical margins
    _, p2_init, _ = project_pts(v_all, cam_pos, BUF_W_PX * 0.5, BUF_H_PX * 0.5)
    dx_shift = BUF_W_PX * 0.50 - 0.5 * (p2_init[:, 0].min() + p2_init[:, 0].max())
    dy_shift = BUF_H_PX * 0.495 - 0.5 * (p2_init[:, 1].min() + p2_init[:, 1].max())
    cx_px = BUF_W_PX * 0.50 + dx_shift
    cy_px = BUF_H_PX * 0.495 + dy_shift

    _, p2_chk, _ = project_pts(v_all, cam_pos, cx_px, cy_px)
    subj_w_frac = (p2_chk[:, 0].max() - p2_chk[:, 0].min()) / BUF_W_PX
    subj_h_frac = (p2_chk[:, 1].max() - p2_chk[:, 1].min()) / BUF_H_PX
    min_margin_px = min(p2_chk[:, 0].min(), BUF_W_PX - p2_chk[:, 0].max(),
                        p2_chk[:, 1].min(), BUF_H_PX - p2_chk[:, 1].max())
    min_margin_frac = min_margin_px / min(BUF_W_PX, BUF_H_PX)
    assert 0.78 <= max(subj_w_frac, subj_h_frac) <= 0.86, (subj_w_frac, subj_h_frac)
    assert min_margin_frac >= 0.06, min_margin_frac

    # Build continuous house-ramp LUTs
    ramp_names = ("neutral", "subject", "metal", "ghost")
    luts = {rn: make_ramp_lut(rn, 256) for rn in ramp_names}

    # Prepare triangles and continuous shading
    tri_xy_list, tri_z_list, tri_rgb_list, tri_ghost_list = [], [], [], []
    cam_items = []
    half_vec = KEY_LIGHT + np.array([0.0, 0.0, 1.0])
    half_vec /= np.linalg.norm(half_vec)

    for robot, ramp, vw, tris, lw in all_items:
        vc, px, _ = project_pts(vw, cam_pos, cx_px, cy_px)
        t_px = px[tris]
        a, b, c = t_px[:, 0], t_px[:, 1], t_px[:, 2]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        front = area < -1e-6
        keep = np.flatnonzero(front)
        cam_items.append((robot, ramp, vc, px, tris, front, lw))
        if not len(keep):
            continue
        tk_tris = tris[keep]
        n = np.cross(vc[tk_tris[:, 1]] - vc[tk_tris[:, 0]], vc[tk_tris[:, 2]] - vc[tk_tris[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        nd_key = np.clip(n @ KEY_LIGHT, 0.0, 1.0)
        nd_fill = np.clip(n @ FILL_LIGHT, 0.0, 1.0)
        spec = np.power(np.clip(n @ half_vec, 0.0, 1.0), 12.0)
        # Continuous intensity mapped strictly onto ramp [t3..t0] (no clipped white, matches t1 albedo)
        inten = AMBIENT + 1.0 * nd_key + FILL_RATIO * nd_fill + SPECULAR * spec
        u = np.clip((inten - 0.25) / 1.28, 0.0, 1.0)
        idx = np.clip(np.round(u * 255.0).astype(np.int64), 0, 255)
        tri_xy_list.append(t_px[keep][:, ::-1].astype(np.float32))
        tri_z_list.append(vc[tk_tris][:, ::-1, 2].astype(np.float32))
        tri_rgb_list.append(luts[ramp][idx])
        tri_ghost_list.append(np.full(len(keep), ramp == "ghost", dtype=bool))

    xy_all = np.vstack(tri_xy_list)
    z_all = np.vstack(tri_z_list)
    rgb_all = np.vstack(tri_rgb_list)
    ghost_all = np.concatenate(tri_ghost_list)
    zbuf, ibuf = rasterize_zbuf_f32(xy_all, z_all, BUF_W_PX, BUF_H_PX)

    # Compute soft contact shadow on z = 0 ground plane (darkest >= ghost t3 E4E5E9, fades to FFFFFF)
    shadow_w, shadow_h = OUT_W_PX // 4, OUT_H_PX // 4  # 975 x 487 fast ground-shadow buffer
    s_mask = np.zeros((shadow_h, shadow_w), dtype=np.float32)
    scale_s = shadow_w / BUF_W_PX
    for _, ramp, vw, _, _ in all_items:
        if ramp == "ghost":
            continue
        # Vertices near the ground plane (z <= 0.28 m) contribute to contact AO shadow
        near = vw[:, 2] <= 0.28
        if not np.any(near):
            continue
        vg = vw[near].copy()
        weight = np.exp(-vg[:, 2] / 0.09).astype(np.float32)
        vg[:, 2] = 0.0
        _, pg, _ = project_pts(vg, cam_pos, cx_px, cy_px)
        ix = np.clip(np.round(pg[:, 0] * scale_s).astype(np.int64), 0, shadow_w - 1)
        iy = np.clip(np.round(pg[:, 1] * scale_s).astype(np.int64), 0, shadow_h - 1)
        np.maximum.at(s_mask, (iy, ix), weight)
    # Dilate slightly and blur smoothly so shadow fades well inside the frame
    s_img = Image.fromarray(np.clip(s_mask * 255.0, 0, 255).astype(np.uint8), mode="L")
    s_img = s_img.filter(ImageFilter.MaxFilter(5))
    s_img = s_img.filter(ImageFilter.GaussianBlur(radius=14))
    s_full = np.asarray(s_img.resize((BUF_W_PX, BUF_H_PX), resample=Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    # Zero out any trace shadow near the outer 4% border so ground corners/margins stay exact FFFFFF
    bx = int(BUF_W_PX * 0.04)
    by = int(BUF_H_PX * 0.04)
    s_full[:by, :] = 0.0
    s_full[-by:, :] = 0.0
    s_full[:, :bx] = 0.0
    s_full[:, -bx:] = 0.0
    # Blend white FFFFFF toward ghost t3 E4E5E9 (max alpha 0.85 so darkest shadow is lighter than E4E5E9)
    ghost_t3 = hex_rgb_f(tk.TK_PLATE_TONES["ghost"][3])  # (228, 229, 233)
    s_alpha = np.clip(s_full * 0.78, 0.0, 0.82)[:, :, None]
    bg_rgb = np.round(255.0 * (1.0 - s_alpha) + ghost_t3[None, None, :] * s_alpha).astype(np.uint8)

    # Composite shaded robot triangles onto white + soft contact shadow
    hit = ibuf >= 0
    hit_ghost = hit & ghost_all[np.maximum(ibuf, 0)]
    hit_solid = hit & (~hit_ghost)
    rgb_buf = bg_rgb
    rgb_buf[hit] = rgb_all[ibuf[hit]]

    # Deduplicated image-space silhouettes from z-buffer (exact 0.9 pt = 15 px in 2x 600 dpi buffer,
    # 7.50 px at 600 dpi) plus z-culled interior B-Rep creases (0.5 pt = 8 px in 2x buffer).
    # Computing the 1-px outer contour and major inter-part depth-jump contour (>= 25 mm) in image
    # space prevents overlapping per-triangle silhouette segments on fine meshes (hand1, glove1)
    # from stacking past the 7.5 +/- 1 px QA6 tolerance.
    outer_1px = hit_solid & (~ndimage.binary_erosion(hit_solid))
    d_outer = ndimage.distance_transform_edt(~outer_1px)

    z_fg = np.where(hit_solid, zbuf, np.float32(1e30))
    z_fg_min = ndimage.minimum_filter(z_fg, size=3, mode="nearest")
    dz_occl = np.where(hit_solid & (z_fg_min < 1e20), zbuf - z_fg_min, np.float32(0.0))
    # Only promote major inter-part occlusions (>= 25 mm depth step) well clear of the outer contour
    occl_1px = (dz_occl >= 0.025) & (d_outer > 22.0)

    sil_1px = outer_1px | occl_1px
    d_sil = ndimage.distance_transform_edt(~sil_1px)
    sil_mask = d_sil <= SIL_RADIUS_2X

    # Ghost human-hand reference silhouette (0.5 pt = 8 px in 2x buffer in tkslate)
    ghost_outer_1px = hit_ghost & (~ndimage.binary_erosion(hit_ghost)) & (~ndimage.binary_dilation(hit_solid, iterations=1))
    d_ghost = ndimage.distance_transform_edt(~ghost_outer_1px)
    ghost_sil_mask = (d_ghost <= GHOST_RADIUS_2X) & (~sil_mask)

    # Interior B-Rep drawing creases (0.5 pt = 8 px in 2x buffer), tightly z-culled and clipped clear of outer silhouette
    zfar = ndimage.minimum_filter(zbuf, size=3, mode="nearest")
    brep_segs = []
    for robot, ramp, vc, px, tris, front, lw in cam_items:
        if len(lw) and ramp != "ghost":
            l0_vc, l0_px, _ = project_pts(lw[:, 0], cam_pos, cx_px, cy_px)
            l1_vc, l1_px, _ = project_pts(lw[:, 1], cam_pos, cx_px, cy_px)
            brep_segs.extend(cull_segments_f32(l0_vc[:, 2], l1_vc[:, 2], l0_px, l1_px,
                                               zfar, BUF_W_PX, BUF_H_PX, 2.0e-4))

    crease_mask_img = Image.new("L", (BUF_W_PX, BUF_H_PX), 0)
    crease_draw = ImageDraw.Draw(crease_mask_img)
    for arr in brep_segs:
        for s in arr:
            crease_draw.line([(float(s[0, 0]), float(s[0, 1])), (float(s[1, 0]), float(s[1, 1]))],
                             fill=255, width=CREASE_WIDTH_2X)
    # Keep B-Rep creases strictly inside solid parts and clear of the outer silhouette band
    crease_mask = (np.asarray(crease_mask_img) > 0) & hit_solid & (d_outer > 13.0)

    col_crease = hex_rgb_f(tk.TK_PALETTE["slatedeep"]).astype(np.uint8)
    col_ghost = hex_rgb_f(tk.TK_PALETTE["slate"]).astype(np.uint8)
    col_ink = hex_rgb_f(tk.TK_PALETTE["ink"]).astype(np.uint8)

    rgb_buf[crease_mask] = col_crease
    rgb_buf[ghost_sil_mask] = col_ghost
    rgb_buf[sil_mask] = col_ink

    img_ss = Image.fromarray(rgb_buf, mode="RGB")

    # Area-averaging (BOX) downsample 2x -> exact 3900 x 1950 at 600 dpi, RGB no-alpha
    img_600 = img_ss.resize((OUT_W_PX, OUT_H_PX), resample=Image.Resampling.BOX)

    arr600 = np.asarray(img_600)
    for (ry, rx) in ((0, 0), (0, OUT_W_PX - 1), (OUT_H_PX - 1, 0), (OUT_H_PX - 1, OUT_W_PX - 1)):
        assert tuple(arr600[ry, rx]) == (255, 255, 255), (ry, rx, arr600[ry, rx])

    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / f"{STEM}.png"
    img_600.save(png_path, format="PNG", dpi=(DPI, DPI), optimize=True)

    sidecar = {
        "schema": "tk-plate/1",
        "stem": STEM,
        "type": "P1",
        "honesty": "digital render of repository geometry; not a photograph",
        "sources": sources_meta,
        "upstream_pins": upstream_pins,
        "pose": {
            "source": "public/{tk1,dog1,hand1,glove1}/motion.bin.gz (frame 0 of each committed portal archive; true 1:1 physical scale on z = 0)",
            "joints_rad": {
                "tk1": None,
                "dog1": joints_by_robot["dog1"],
                "hand1": joints_by_robot["hand1"],
                "glove1": joints_by_robot["glove1"],
            },
            "tk1_pose_note": "public/tk1/motion.bin.gz stores 27 rigid link world poses at frame 0 rather than generalized joint angles",
        },
        "camera": {
            "projection": "perspective",
            "direction": [round(float(x), 4) for x in cam_dir],
            "up": [0.0, 0.0, 1.0],
            "fovy_deg": FOVY_DEG,
            "elevation_deg": ELEV_DEG,
            "azimuth_deg": AZIM_DEG,
        },
        "lights": {
            "key_camera": list(tk.PLATE_SPEC["key_light_camera"]),
            "fill_ratio": FILL_RATIO,
            "ambient": AMBIENT,
            "specular": SPECULAR,
        },
        "tones": {
            "default": "neutral",
            "subject": "subject",
            "bought_in": "metal",
            "context": "ghost",
        },
        "edges": {
            "crease_deg": None,
            "brep_edges": True,
            "depth_eps_mm": 0.05,
            "silhouette_pt": tk.LINE_WIDTHS_PT["silhouette"],
            "crease_pt": tk.LINE_WIDTHS_PT["crease"],
        },
        "colormap": None,
        "output": {
            "width_in": PLATE_W_IN,
            "height_in": PLATE_H_IN,
            "dpi": DPI,
            "supersample": SS,
            "formats": ["png"],
        },
        "command": (
            "PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 "
            "VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python -B figures/gen_plate_portal_hero.py "
            "--public-dir \"${TOTALKINEMATICS_PORTAL_REPO:-../../../totalkinematics.tech}/public\""
        ),
        "tools": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "pillow": Image.__version__,
            "tk_plot_style": tk.__version__,
        },
    }
    sidecar_path = out_dir / f"{STEM}.plate.json"
    sidecar_path.write_text(json.dumps(sidecar, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"wrote {png_path} ({OUT_W_PX}x{OUT_H_PX} RGB @ {DPI} dpi), {sidecar_path}")
    print(f"framing fill: w={subj_w_frac:.3f}, h={subj_h_frac:.3f}, min_margin={min_margin_frac:.3f}, "
          f"sil_px={int(sil_1px.sum())}, brep_segs={sum(len(a) for a in brep_segs)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--public-dir", type=Path, required=True,
                        help="Path to totalkinematics.tech/public at pinned commit 65bfe3f")
    parser.add_argument("--out-dir", type=Path, default=HERE / "plates")
    args = parser.parse_args()
    render_hero(args.public_dir, args.out_dir)


if __name__ == "__main__":
    main()
