#!/usr/bin/env python3
"""Render P2 geometry plate of the committed public/hand1/ tkmodel archive.

Decodes public/hand1/{model,motion}.{json,bin.gz} directly via the tkmodel
algorithm (stride-3 modular prefix sums + per-mesh 16-bit dequantization),
rasterizes a 2x-supersampled 4-tone posterised orthographic three-quarter view
using a numpy z-buffer, and overlays z-culled vector silhouettes (0.9 pt tkink)
and OpenCASCADE B-Rep drawing edges (0.5 pt tkslatedeep) with Inter callouts.

Usage (from the paper root, with repository-relative paths):
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
        NUMEXPR_NUM_THREADS=1 python figures/gen_plate_hand1_tkmodel.py \
        --asset-dir "${TOTALKINEMATICS_PORTAL_REPO:-../../../totalkinematics.tech}/public/hand1"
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

import matplotlib  # noqa: E402
import numpy as np  # noqa: E402
import scipy  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from scipy import ndimage  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402

import _common as C  # noqa: E402
import tk_plot_style as tk  # noqa: E402

GRID = 65535
TONES = 4
PLATE_W_IN = tk.TEXT_WIDTH_IN                          # 4.6 in
DPI = tk.MIN_DPI                                       # 300 dpi
OUT_W_PX = round(PLATE_W_IN * DPI)                     # 1380 px
OUT_H_PX = round(PLATE_W_IN * tk.GOLDEN * DPI)         # 853 px
PLATE_H_IN = OUT_H_PX / DPI                            # exact 853/300 = 2.8433 in (matches raster px)
SS = tk.PLATE_SPEC["supersample"]                      # 2x supersampling
BUF_W_PX = OUT_W_PX * SS                               # 2760 px
BUF_H_PX = OUT_H_PX * SS                               # 1706 px

ISO_DIR = np.array(tk.PLATE_SPEC["iso_direction"], dtype=np.float64)
KEY_LIGHT = np.array(tk.PLATE_SPEC["key_light_camera"], dtype=np.float64)
KEY_LIGHT = KEY_LIGHT / np.linalg.norm(KEY_LIGHT)

PORTAL_COMMIT = "65bfe3ff23459f53cadc77438bb33fa7ee69eec7"
STEM = "hand1-tkmodel-iso"


# ---------------------------------------------------------------------------
# Self-contained tkmodel decoder (identical to scripts/tkmodel.py Written)
# ---------------------------------------------------------------------------
def _sums(stepped: np.ndarray) -> np.ndarray:
    return np.cumsum(stepped.astype(np.int64), axis=0).astype(stepped.dtype)


def _quat_matrix(q: np.ndarray) -> np.ndarray:
    x, y, z, w = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
        [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
        [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float64)


def load_tkmodel(folder: Path, frame: int = 0):
    manifest = json.loads((folder / "model.json").read_text(encoding="utf-8"))
    header = json.loads((folder / "motion.json").read_text(encoding="utf-8"))
    geom = gzip.decompress((folder / "model.bin.gz").read_bytes())
    mbytes = gzip.decompress((folder / "motion.bin.gz").read_bytes())

    m_off, m_cnt = header["motion"]
    motion = np.frombuffer(mbytes, np.float32, m_cnt, m_off).reshape(
        header["frames"], len(header["links"]), 7
    )
    pose_map = dict(zip(header["links"], motion[frame % header["frames"]]))
    joints_rad = {}
    if "jointData" in header and "joints" in header:
        j_off, j_cnt = header["jointData"]
        j_arr = np.frombuffer(mbytes, np.float32, j_cnt, j_off).reshape(
            header["frames"], len(header["joints"])
        )
        for jspec, deg_val in zip(header["joints"], j_arr[frame % header["frames"]]):
            joints_rad[jspec["name"]] = round(float(math.radians(float(deg_val))), 6)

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
        if link["mesh"] is not None:
            v, t, l, is_wide = cache[link["mesh"]]
            ramp = "subject" if is_wide else "neutral"
            items.append((link["name"], ramp, v @ world[:3, :3].T + world[:3, 3],
                          t, l @ world[:3, :3].T + world[:3, 3]))
        for inst in link["instances"]:
            local = np.array(inst["matrix"], dtype=np.float64).reshape(4, 4).T
            m = world @ local
            v, t, l, _ = cache[inst["mesh"]]
            # Mesh 3 is the canonical MG90S servo envelope (15 placements); meshes 0..2 are repeated CAD parts.
            ramp = "metal" if inst["mesh"] == 3 else "neutral"
            items.append((link["name"] + "_inst", ramp, v @ m[:3, :3].T + m[:3, 3],
                          t, l @ m[:3, :3].T + m[:3, 3]))
    return manifest, header, items, joints_rad


# ---------------------------------------------------------------------------
# Camera, numpy z-buffer, silhouette and B-Rep edge visibility
# ---------------------------------------------------------------------------
def house_iso_matrix() -> np.ndarray:
    """Orthographic camera matrix along house iso direction (1, -1, 0.6), Z up."""
    back = ISO_DIR / np.linalg.norm(ISO_DIR)
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(world_up, back)
    right /= np.linalg.norm(right)
    upv = np.cross(back, right)
    return np.array([right, upv, back], dtype=np.float64)


def rasterize_zbuf(xy: np.ndarray, z: np.ndarray, w: int, h: int):
    """Exact numpy z-buffer (adapted from tkhand/tools/guide/render.py)."""
    zbuf = np.full(h * w, -np.inf, dtype=np.float64)
    ibuf = np.full(h * w, -1, dtype=np.int64)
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
        sel = np.flatnonzero((kw == key[0]) & (kh == key[1]) & (area > 1e-9))
        if not len(sel):
            continue
        gw, gh = 1 << key[0], 1 << key[1]
        step = max(1, 3_000_000 // (gw * gh))
        ox, oy = np.meshgrid(np.arange(gw), np.arange(gh))
        ox, oy = ox.ravel(), oy.ravel()
        for s in range(0, len(sel), step):
            t = sel[s:s + step]
            px = x0[t, None] + ox[None, :]
            py = y0[t, None] + oy[None, :]
            cx, cy = px + 0.5, py + 0.5
            ax_, ay_ = a[t, 0, None], a[t, 1, None]
            bx_, by_ = b[t, 0, None], b[t, 1, None]
            cx_, cy_ = c[t, 0, None], c[t, 1, None]
            w0 = (bx_ - cx) * (cy_ - cy) - (by_ - cy) * (cx_ - cx)
            w1 = (cx_ - cx) * (ay_ - cy) - (cy_ - cy) * (ax_ - cx)
            w2 = area[t, None] - w0 - w1
            ok = (w0 >= 0) & (w1 >= 0) & (w2 >= 0) & (px >= 0) & (px < w) & (py >= 0) & (py < h)
            if not ok.any():
                continue
            zz = (w0 * z[t, 0, None] + w1 * z[t, 1, None] + w2 * z[t, 2, None]) / area[t, None]
            pix = (py * w + px)[ok]
            zz = zz[ok]
            tri = np.broadcast_to(t[:, None], ok.shape)[ok]
            keep = zz > zbuf[pix]
            pix, zz, tri = pix[keep], zz[keep], tri[keep]
            order = np.argsort(zz, kind="stable")
            zbuf[pix[order]] = zz[order]
            ibuf[pix[order]] = tri[order]
    return zbuf.reshape(h, w), ibuf.reshape(h, w)


def silhouette_edges_np(verts: np.ndarray, tris: np.ndarray, front: np.ndarray) -> np.ndarray:
    """Find triangle edges where one adjacent face is front-facing and the other back-facing."""
    if not len(tris):
        return np.zeros((0, 2), dtype=np.int64)
    # Weld spatially coincident vertices (B-Rep tessellations duplicate vertices across face seams)
    q = np.round(verts * 1e5).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    ft = inv[tris]
    e01 = np.sort(ft[:, [0, 1]], axis=1)
    e12 = np.sort(ft[:, [1, 2]], axis=1)
    e20 = np.sort(ft[:, [2, 0]], axis=1)
    edges_w = np.vstack([e01, e12, e20])
    orig_e = np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    faces_id = np.tile(np.arange(len(tris)), 3)

    # Sort by welded edge pair to pair adjacent faces
    max_v = int(edges_w.max()) + 1
    keys = edges_w[:, 0].astype(np.int64) * max_v + edges_w[:, 1].astype(np.int64)
    order = np.argsort(keys, kind="mergesort")
    ks = keys[order]
    same = ks[:-1] == ks[1:]
    idx0 = order[:-1][same]
    idx1 = order[1:][same]
    f0 = front[faces_id[idx0]]
    f1 = front[faces_id[idx1]]
    is_sil = f0 != f1
    return orig_e[idx0[is_sil]]


def cull_segments(p0_cam: np.ndarray, p1_cam: np.ndarray, q0_px: np.ndarray, q1_px: np.ndarray,
                  zfar: np.ndarray, w: int, h: int, depth_eps: float) -> list[np.ndarray]:
    """Return visible sub-segments in pixel coordinates against the supersampled z-buffer."""
    if not len(p0_cam):
        return []
    n = np.maximum(2, np.ceil(np.hypot(*(q1_px - q0_px).T)).astype(np.int64) + 1)
    out = []
    for count in np.unique(n):
        m = n == count
        tt = np.linspace(0.0, 1.0, int(count))[None, :]
        sx = q0_px[m, 0, None] + (q1_px[m, 0, None] - q0_px[m, 0, None]) * tt
        sy = q0_px[m, 1, None] + (q1_px[m, 1, None] - q0_px[m, 1, None]) * tt
        sz = p0_cam[m, 2, None] + (p1_cam[m, 2, None] - p0_cam[m, 2, None]) * tt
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
        keep = np.hypot(*(seg[:, 1] - seg[:, 0]).T) > 0.8
        if keep.any():
            out.append(seg[keep])
    return out


def hex_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


def render_plate(asset_dir: Path, out_dir: Path):
    manifest, header, items, joints_rad = load_tkmodel(asset_dir, frame=0)
    view = house_iso_matrix()

    cams = []
    cam_lines = []
    for name, ramp, v, t, l in items:
        vc = v @ view.T
        lc = l @ view.T if len(l) else np.zeros((0, 2, 3), dtype=np.float64)
        cams.append((name, ramp, vc, t, lc))
        cam_lines.append(lc)

    all_xy = np.vstack([c[2][:, :2] for c in cams])
    lo, hi = all_xy.min(axis=0), all_xy.max(axis=0)
    span = hi - lo
    # Frame subject to ~82% of limiting dimension with calm margin for right-hand callouts.
    # Place subject slightly left of horizontal centre so right-column leaders sit cleanly in white space.
    fill_target = 0.82
    scale_x = (BUF_W_PX * 0.64) / span[0]
    scale_y = (BUF_H_PX * fill_target) / span[1]
    scale = min(scale_x, scale_y)
    # Check framing fill against full frame
    subj_w_frac = (span[0] * scale) / BUF_W_PX
    subj_h_frac = (span[1] * scale) / BUF_H_PX
    assert 0.78 <= max(subj_w_frac, subj_h_frac) <= 0.86, (subj_w_frac, subj_h_frac)

    cx_world = 0.5 * (lo[0] + hi[0])
    cy_world = 0.5 * (lo[1] + hi[1])
    # Optical centre: slightly above vertical midpoint, gently left of centre so right callouts sit balanced.
    cx_px = BUF_W_PX * 0.44
    cy_px = BUF_H_PX * 0.48

    def to_px(c: np.ndarray) -> np.ndarray:
        return np.stack([
            cx_px + (c[:, 0] - cx_world) * scale,
            cy_px - (c[:, 1] - cy_world) * scale,
        ], axis=1)

    ramps = ("neutral", "subject", "metal")
    palette_rgb = [hex_rgb("FFFFFF")]
    for rname in ramps:
        for hx in tk.TK_PLATE_TONES[rname]:
            palette_rgb.append(hex_rgb(hx))
    palette_arr = np.array(palette_rgb, dtype=np.uint8)

    tri_xy, tri_z, tri_col = [], [], []
    front_list = []
    for name, ramp, vc, tris, _ in cams:
        p = to_px(vc)
        t_px = p[tris]
        a, b, c = t_px[:, 0], t_px[:, 1], t_px[:, 2]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        front = area < -1e-9
        front_list.append(front)
        n = np.cross(vc[tris[:, 1]] - vc[tris[:, 0]], vc[tris[:, 2]] - vc[tris[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        lit = np.clip(n @ KEY_LIGHT, 0.0, 1.0)
        tone = np.minimum(((1.0 - lit) * TONES).astype(np.int64), TONES - 1)
        keep = np.flatnonzero(front)
        tri_xy.append(t_px[keep][:, ::-1])
        tri_z.append(vc[tris[keep]][:, ::-1, 2])
        tri_col.append(ramps.index(ramp) * TONES + tone[keep] + 1)

    xy_all = np.vstack(tri_xy)
    z_all = np.vstack(tri_z)
    col_all = np.concatenate(tri_col)
    zbuf, ibuf = rasterize_zbuf(xy_all, z_all, BUF_W_PX, BUF_H_PX)

    col_idx = np.where(ibuf >= 0, col_all[np.maximum(ibuf, 0)], 0)
    rgb_ss = palette_arr[col_idx]
    img_ss = Image.fromarray(rgb_ss, mode="RGB")
    img_300 = img_ss.resize((OUT_W_PX, OUT_H_PX), resample=Image.Resampling.BOX)

    # Verify corner pixels are pure white FFFFFF
    arr300 = np.asarray(img_300)
    for (ry, rx) in ((0, 0), (0, OUT_W_PX - 1), (OUT_H_PX - 1, 0), (OUT_H_PX - 1, OUT_W_PX - 1)):
        assert tuple(arr300[ry, rx]) == (255, 255, 255), (ry, rx, arr300[ry, rx])

    # Extract visible silhouettes (0.9 pt tkink) and visible B-Rep drawing edges (0.5 pt tkslatedeep)
    zfar = ndimage.minimum_filter(zbuf, size=3, mode="nearest")
    sil_segs, brep_segs = [], []
    # Anchor points for callouts (in inch coordinates)
    anchors = {}
    for (name, ramp, vc, tris, lc), front in zip(cams, front_list):
        se = silhouette_edges_np(vc, tris, front)
        if len(se):
            p0, p1 = vc[se[:, 0]], vc[se[:, 1]]
            q0, q1 = to_px(p0), to_px(p1)
            sil_segs.extend(cull_segments(p0, p1, q0, q1, zfar, BUF_W_PX, BUF_H_PX, 1.5e-4))
        if len(lc):
            p0, p1 = lc[:, 0], lc[:, 1]
            q0, q1 = to_px(p0), to_px(p1)
            brep_segs.extend(cull_segments(p0, p1, q0, q1, zfar, BUF_W_PX, BUF_H_PX, 3.5e-4))

    def px_to_in(segs_list):
        if not segs_list:
            return []
        s = np.vstack(segs_list)
        out = np.empty_like(s)
        out[:, :, 0] = s[:, :, 0] / (DPI * SS)
        out[:, :, 1] = PLATE_H_IN - s[:, :, 1] / (DPI * SS)
        return out

    sil_in = px_to_in(sil_segs)
    brep_in = px_to_in(brep_segs)

    # Rasterize silhouette and B-Rep ink in the 2x buffer so callout anchors land strictly on visible
    # un-inked part faces (away from dark ink outlines, per cad_plate_spec.md sec. 9).
    ink_img = Image.new("L", (BUF_W_PX, BUF_H_PX), 0)
    ink_draw = ImageDraw.Draw(ink_img)
    for arr in sil_segs:
        for s in arr:
            ink_draw.line([(float(s[0, 0]), float(s[0, 1])), (float(s[1, 0]), float(s[1, 1]))],
                          fill=255, width=10)
    for arr in brep_segs:
        for s in arr:
            ink_draw.line([(float(s[0, 0]), float(s[0, 1])), (float(s[1, 0]), float(s[1, 1]))],
                          fill=255, width=6)
    ink_mask = np.asarray(ink_img) > 0

    # Pick deterministic visible surface anchor points strictly inside un-inked fill regions
    def pick_anchor(ramp_name: str, y_frac_lo: float, y_frac_hi: float, side: str = "right"):
        ridx = ramps.index(ramp_name)
        mask = (col_idx >= ridx * TONES + 1) & (col_idx <= (ridx + 1) * TONES) & (~ink_mask)
        dist = ndimage.distance_transform_edt(mask)
        y_lo = int(BUF_H_PX * y_frac_lo)
        y_hi = int(BUF_H_PX * y_frac_hi)
        sub_dist = np.zeros_like(dist)
        sub_dist[y_lo:y_hi + 1, :] = dist[y_lo:y_hi + 1, :]
        # Prefer light tones (t0/t1) when open surface clearance is comparable so the tkink dot reads crisply
        light_mask = (col_idx >= ridx * TONES + 1) & (col_idx <= ridx * TONES + 2) & (sub_dist >= 5.0)
        cand = light_mask if light_mask.any() else (sub_dist >= 4.0)
        assert cand.any(), (ramp_name, y_frac_lo, y_frac_hi)
        ys, xs = np.nonzero(cand)
        ds = sub_dist[ys, xs]
        if side == "right":
            # Favor interior face points with high clearance toward the right side of the band
            score = ds + 0.08 * (xs - xs.min())
        else:
            score = ds + 0.08 * (xs.max() - xs)
        best = int(np.argmax(score))
        px_x, px_y = float(xs[best]), float(ys[best])
        assert dist[int(px_y), int(px_x)] >= 4.0, (ramp_name, dist[int(px_y), int(px_x)])
        return (px_x / (DPI * SS), PLATE_H_IN - px_y / (DPI * SS))

    a_fingers = pick_anchor("neutral", 0.12, 0.28, "right")
    a_servos = pick_anchor("metal", 0.44, 0.58, "right")
    a_body = pick_anchor("subject", 0.78, 0.88, "right")
    a_brep = pick_anchor("subject", 0.27, 0.36, "left")

    # Assemble final vector+raster plate in Matplotlib at exact 4.6 x 2.843 in
    fig, ax = C.diagram("text", PLATE_H_IN)
    ax.imshow(arr300, extent=[0.0, PLATE_W_IN, 0.0, PLATE_H_IN],
              interpolation="none", zorder=1)
    if len(brep_in):
        ax.add_collection(LineCollection(
            brep_in, colors=C.SLATEDEEP, linewidths=tk.LINE_WIDTHS_PT["crease"],
            capstyle="round", joinstyle="round", zorder=2,
        ))
    if len(sil_in):
        ax.add_collection(LineCollection(
            sil_in, colors=C.INK, linewidths=tk.LINE_WIDTHS_PT["silhouette"],
            capstyle="round", joinstyle="round", zorder=3,
        ))

    # Aligned right-column callouts + one balanced left-column callout (4 total, <= 6 limit)
    # Primary labels in 8 pt Inter bold (cad_plate_spec.md sec. 9), secondary notes in 7 pt Inter.
    label_x = 2.74
    callouts = [
        (a_fingers, "Articulated finger links", [("Uint16", "code"), (" indices, 22 links", "body")]),
        (a_servos,  "Instanced MG90S servos", [("1 shared mesh, 15 placements", "body")]),
        (a_body,    "Forearm and palm body", [("wide: true", "code"), (" (78\u2009046 verts, ", "body"), ("Uint32", "code"), (")", "body")]),
    ]
    ys_target = [c[0][1] for c in callouts]
    ys_placed = tk.spread_labels(ys_target, min_gap=0.58)
    ys_placed = [max(0.32, min(PLATE_H_IN - 0.34, yv)) for yv in ys_placed]

    for (ax_pt, head_line, sub_runs), ly in zip(callouts, ys_placed):
        dy = ly - ax_pt[1]
        if abs(dy) < 0.03:
            pts = [ax_pt, (label_x - 0.06, ly)]
        else:
            dx_diag = abs(dy) / math.tan(math.radians(30.0))
            x_knee = min(ax_pt[0] + dx_diag, label_x - 0.14)
            pts = [ax_pt, (x_knee, ly), (label_x - 0.06, ly)]
        C.line(ax, pts, color=C.SLATEDEEP, lw=tk.LINE_WIDTHS_PT["leader"], zorder=5)
        ax.plot([ax_pt[0]], [ax_pt[1]], marker="o", markersize=tk.LINE_WIDTHS_PT["dot"],
                markerfacecolor=C.INK, markeredgecolor=C.INK, linestyle="none", zorder=6)
        assert label_x + max(C.measure(fig, head_line, "title"),
                             C.line_width(fig, sub_runs)) < PLATE_W_IN - 0.06, (head_line, sub_runs)
        C.put(ax, label_x, ly + 0.018, head_line, "title", ha="left", va="baseline", zorder=6)
        C.put_runs(ax, label_x, ly - 0.106, sub_runs, ha="left", zorder=6)

    # Left-side callout for OpenCASCADE B-Rep drawing edges (aligned right edge at x = 1.60 in)
    left_x = 1.60
    ly_brep = a_brep[1]
    C.line(ax, [a_brep, (left_x + 0.06, ly_brep)], color=C.SLATEDEEP,
           lw=tk.LINE_WIDTHS_PT["leader"], zorder=5)
    ax.plot([a_brep[0]], [a_brep[1]], marker="o", markersize=tk.LINE_WIDTHS_PT["dot"],
            markerfacecolor=C.INK, markeredgecolor=C.INK, linestyle="none", zorder=6)
    l_lines = ("B-Rep drawing edges", "20\u2009780 segments, no seams")
    assert left_x - max(C.measure(fig, l_lines[0], "title"),
                        C.measure(fig, l_lines[1], "body")) > 0.10, l_lines
    C.put(ax, left_x, ly_brep + 0.018, l_lines[0], "title", ha="right", va="baseline", zorder=6)
    C.put(ax, left_x, ly_brep - 0.106, l_lines[1], "body", ha="right", va="baseline", zorder=6)

    # Axis triad at lower left (0.25 in arms, 0.9 pt, X vermilion, Y green, Z cobalt, italic 7 pt ink)
    ox, oy = 0.34, 0.36
    arm = 0.24
    basis = np.eye(3) @ view.T
    for idx, (lbl, col) in enumerate((("x", C.VERMILION), ("y", C.GREEN), ("z", C.COBALT))):
        dx, dy = basis[idx, 0], basis[idx, 1]
        norm = math.hypot(dx, dy)
        if norm > 1e-6:
            ex, ey = ox + arm * dx, oy + arm * dy
            C.line(ax, [(ox, oy), (ex, ey)], color=col, lw=0.9, zorder=5)
            lx, ly_ = ox + (arm + 0.09) * (dx / norm), oy + (arm + 0.09) * (dy / norm)
            ax.text(lx, ly_, lbl, fontsize=7.0, fontstyle="italic", color=C.INK,
                    family=C.FAMILY, ha="center", va="center", zorder=6)

    out_dir.mkdir(parents=True, exist_ok=True)
    stem_path = out_dir / STEM
    tk.save_tk_fig(fig, str(stem_path), dpi=DPI)
    import matplotlib.pyplot as plt_
    plt_.close(fig)

    # Verify final saved PNG corner pixels & RGB no-alpha
    with Image.open(out_dir / f"{STEM}.png") as im:
        assert im.mode == "RGB", im.mode
        assert abs(im.size[0] - OUT_W_PX) <= 1 and abs(im.size[1] - OUT_H_PX) <= 1, im.size
        px = np.asarray(im)
        ih, iw = px.shape[:2]
        for (ry, rx) in ((0, 0), (0, iw - 1), (ih - 1, 0), (ih - 1, iw - 1)):
            assert tuple(px[ry, rx]) == (255, 255, 255), (ry, rx, px[ry, rx])

    # Write tk-plate/1 sidecar (repository-relative paths only, zero machine paths)
    def fsha(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    sidecar = {
        "schema": "tk-plate/1",
        "stem": STEM,
        "type": "P2",
        "honesty": "digital render of repository geometry; not a photograph",
        "sources": [
            {
                "repo": "totalkinematics.tech",
                "commit": PORTAL_COMMIT,
                "path": f"public/hand1/{fn}",
                "sha256": fsha(asset_dir / fn),
                "licence": "original",
            }
            for fn in ("model.json", "model.bin.gz", "motion.json", "motion.bin.gz")
        ],
        "upstream_pin": {
            "repo": manifest["source"]["repository"],
            "commit": manifest["source"]["commit"],
        },
        "pose": {
            "source": "public/hand1/motion.bin.gz (frame 0 of 150 at 30 Hz, open-hand preset)",
            "joints_rad": joints_rad,
        },
        "camera": {
            "projection": "orthographic",
            "direction": list(tk.PLATE_SPEC["iso_direction"]),
            "up": [0.0, 0.0, 1.0],
            "fovy_deg": None,
        },
        "lights": {
            "key_camera": list(tk.PLATE_SPEC["key_light_camera"]),
            "fill_ratio": 0.0,
            "ambient": 0.0,
            "specular": 0.0,
        },
        "tones": {
            "default": "neutral",
            "subject": "subject",
            "bought_in": "metal",
        },
        "edges": {
            "crease_deg": None,
            "brep_segments": manifest["segments"],
            "depth_eps_mm": 0.05,
            "silhouette_pt": tk.LINE_WIDTHS_PT["silhouette"],
            "crease_pt": tk.LINE_WIDTHS_PT["crease"],
        },
        "colormap": None,
        "output": {
            "width_in": PLATE_W_IN,
            "height_in": round(PLATE_H_IN, 4),
            "dpi": DPI,
            "supersample": SS,
            "formats": ["pdf", "png"],
        },
        "command": (
            "PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 "
            "VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python -B figures/gen_plate_hand1_tkmodel.py "
            "--asset-dir \"${TOTALKINEMATICS_PORTAL_REPO:-../../../totalkinematics.tech}/public/hand1\""
        ),
        "tools": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "matplotlib": matplotlib.__version__,
            "pillow": Image.__version__,
            "tk_plot_style": tk.__version__,
        },
    }
    sidecar_path = out_dir / f"{STEM}.plate.json"
    sidecar_path.write_text(json.dumps(sidecar, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"wrote {stem_path}.pdf, {stem_path}.png ({OUT_W_PX}x{OUT_H_PX} RGB), {sidecar_path}")
    print(f"framing fill: w={subj_w_frac:.3f}, h={subj_h_frac:.3f}, sil_segs={len(sil_in)}, brep_segs={len(brep_in)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--asset-dir", type=Path, required=True,
                        help="Path to public/hand1 directory at pinned commit 65bfe3f")
    parser.add_argument("--out-dir", type=Path, default=HERE / "plates")
    args = parser.parse_args()
    render_plate(args.asset_dir, args.out_dir)


if __name__ == "__main__":
    main()
