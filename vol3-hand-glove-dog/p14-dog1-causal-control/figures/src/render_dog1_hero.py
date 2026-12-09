"""P1 Hero plate of dog1 at neutral stance (6.5 x 3.25 in, 600 dpi, PNG).

Renders all 53 instances of the 28 committed STEP files (dog1/stl/step/*.step)
at commit 3b88c5e posed at the firmware's neutral stance (sim/model.py
stand_joints()) in a long-lens perspective camera (fovy = 18 deg, elevation =
22.99 deg along house three-quarter direction (1, -1, 0.6)) per
_design_system/cad_plate_spec.md sections 1-8, 11 and 16:

  * 6.5 x 3.25 in (2:1) at 600 dpi -> 3900 x 1950 px, 2x supersampled
    (7800 x 3900) and downsampled by exact 2x2 area averaging (no Lanczos);
  * continuous matte shading from house t1 albedos with key + fill + ambient
    + broad specular, bounded strictly within each ramp's [t3, t0] L* span
    (ebox and ebox_lid in subject blue; all other printed/machined parts in
    neutral cool grey);
  * computed soft contact shadow beneath the four foot cups (darkest pixel
    >= ghost t3 #E4E5E9, L* 91.0, fading cleanly to #FFFFFF inside the frame);
  * 0.9 pt tkink visible outer silhouette and 0.5 pt tkslatedeep internal
    part silhouettes;
  * pure #FFFFFF white ground, 8-bit sRGB PNG with no alpha and no labels;
  * complete sidecar figures/plates/dog1-stance-hero.plate.json (tk-plate/1,
    type P1, zero deviations).

Usage (from the paper directory, single-threaded BLAS, no bytecode):
    git -C build/dog1 archive 3b88c5e | tar -x -C build/dog1-3b88c5e
    python3 -B figures/src/render_dog1_hero.py build/dog1-3b88c5e
"""

from __future__ import annotations

import argparse
import csv
import gc
import json
import math
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, PngImagePlugin  # noqa: E402
from scipy import ndimage  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
from scipy.spatial import ConvexHull  # noqa: E402

SRC_DIR = Path(__file__).resolve().parent
FIG_DIR = SRC_DIR.parent
PLATES_DIR = FIG_DIR / "plates"
DESIGN_DIR = FIG_DIR.parents[2] / "_design_system"
for p in (str(SRC_DIR), str(DESIGN_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import fig01_lineart as LA  # noqa: E402
import tk_plot_style as tk  # noqa: E402

STEM = "dog1-stance-hero"
W_IN, H_IN = 6.5, 3.25
VIEW_DIR = (1.0, -1.0, 0.6)    # house three-quarter direction, elevation 22.99 deg (in 10..25 deg)
FOVY_DEG = 18.0                # <= 20 deg long lens (cad_plate_spec.md section 8)
FILL = 0.82                    # 0.78..0.86 limiting-dimension fill
OPTICAL_LIFT = 0.015           # optical centre slightly above geometric centre
CREASE_DEG = float(tk.PLATE_SPEC["crease_deg"])  # 28.0 deg
DEPTH_EPS = 0.05               # mm z-buffer edge visibility tolerance

KEY_LIGHT = np.asarray(tk.PLATE_SPEC["key_light_camera"], dtype=np.float64)
KEY_LIGHT /= np.linalg.norm(KEY_LIGHT)
FILL_LIGHT_RAW = (0.55, -0.15, 0.82)  # cad_plate_spec.md section 6
FILL_LIGHT = np.asarray(FILL_LIGHT_RAW, dtype=np.float64)
FILL_LIGHT /= np.linalg.norm(FILL_LIGHT)
FILL_RATIO = float(tk.PLATE_SPEC["fill_ratio"])
AMBIENT = float(tk.PLATE_SPEC["ambient"])
SPECULAR = float(tk.PLATE_SPEC["specular"])
SPEC_EXP = 16.0

SUBJECT_PARTS = frozenset({"ebox", "ebox_lid"})


def hex_rgb(hx: str) -> np.ndarray:
    h = hx.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def view_matrix(direction, up=(0.0, 0.0, 1.0)) -> np.ndarray:
    back = np.asarray(direction, dtype=np.float64)
    back /= np.linalg.norm(back)
    right = np.cross(np.asarray(up, dtype=np.float64), back)
    right /= np.linalg.norm(right)
    upv = np.cross(back, right)
    return np.array([right, upv, back], dtype=np.float64)


def corner_normals(V: np.ndarray, F: np.ndarray, et: dict, smooth_deg: float = 15.0) -> np.ndarray:
    """Crease-aware per-corner smooth normals (nf, 3, 3) keeping flat faces crisp."""
    nf = len(F)
    nv = len(V)
    t0, t1, fn = et["t0"], et["t1"], et["normals"]
    has2 = t1 >= 0
    cos_thr = math.cos(math.radians(smooth_deg))
    cosang = np.ones(len(t0))
    cosang[has2] = np.einsum("ij,ij->i", fn[t0[has2]], fn[t1[has2]])
    smooth = has2 & (cosang >= cos_thr)
    if smooth.any():
        a0, a1 = t0[smooth], t1[smooth]
        g = coo_matrix((np.ones(len(a0)), (a0, a1)), shape=(nf, nf))
        _, comp = connected_components(g, directed=False)
    else:
        comp = np.arange(nf)
    keys = comp[:, None].astype(np.int64) * nv + F
    uk, inv = np.unique(keys.ravel(), return_inverse=True)
    # Corner angle weights
    p0, p1, p2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    e01 = p1 - p0
    e02 = p2 - p0
    e12 = p2 - p1
    n01 = np.maximum(np.linalg.norm(e01, axis=1), 1e-12)
    n02 = np.maximum(np.linalg.norm(e02, axis=1), 1e-12)
    n12 = np.maximum(np.linalg.norm(e12, axis=1), 1e-12)
    ang0 = np.arccos(np.clip(np.einsum("ij,ij->i", e01, e02) / (n01 * n02), -1.0, 1.0))
    ang1 = np.arccos(np.clip(np.einsum("ij,ij->i", -e01, e12) / (n01 * n12), -1.0, 1.0))
    ang2 = np.maximum(0.0, math.pi - ang0 - ang1)
    w = np.stack([ang0, ang1, ang2], axis=1)
    acc = np.zeros((len(uk), 3), dtype=np.float64)
    np.add.at(acc, inv, (fn[:, None, :] * w[:, :, None]).reshape(-1, 3))
    acc /= np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-12)
    return acc[inv].reshape(nf, 3, 3)


def setup_perspective_camera(world_list: list[np.ndarray], w_px: int, h_px: int):
    view = view_matrix(VIEW_DIR, up=(0.0, 0.0, 1.0))
    all_v = np.vstack(world_list)
    centre_w = 0.5 * (all_v.min(axis=0) + all_v.max(axis=0))
    rel = (all_v - centre_w) @ view.T
    tan_half_y = math.tan(0.5 * math.radians(FOVY_DEG))
    tan_half_x = tan_half_y * (w_px / float(h_px))

    lo_d, hi_d = float(rel[:, 2].max()) + 50.0, 20000.0
    for _ in range(52):
        mid = 0.5 * (lo_d + hi_d)
        dz = mid - rel[:, 2]
        u = rel[:, 0] / (dz * tan_half_x)
        v = rel[:, 1] / (dz * tan_half_y)
        if max(0.5 * (u.max() - u.min()), 0.5 * (v.max() - v.min())) > FILL:
            lo_d = mid
        else:
            hi_d = mid
    dist = 0.5 * (lo_d + hi_d)
    dz = dist - rel[:, 2]
    u = rel[:, 0] / (dz * tan_half_x)
    v = rel[:, 1] / (dz * tan_half_y)
    u_mid = 0.5 * (u.min() + u.max())
    v_mid = 0.5 * (v.min() + v.max()) - 2.0 * OPTICAL_LIFT
    shift_cam = np.array([u_mid * dist * tan_half_x, v_mid * dist * tan_half_y, 0.0])
    target_w = centre_w + shift_cam @ view
    eye_w = target_w + dist * view[2]
    return view, eye_w, target_w, dist, tan_half_x, tan_half_y, float(all_v[:, 2].min())


def project_persp(pts_w: np.ndarray, eye_w: np.ndarray, view: np.ndarray,
                  tan_x: float, tan_y: float, W: int, H: int):
    cam = (pts_w - eye_w) @ view.T
    depth = -cam[:, 2]
    u = cam[:, 0] / (depth * tan_x)
    v = cam[:, 1] / (depth * tan_y)
    px = 0.5 * (u + 1.0) * W
    py = 0.5 * (1.0 - v) * H
    return np.stack([px, py], axis=1), depth, cam


def shade_continuous_ramp(nn: np.ndarray, ramp_hex) -> np.ndarray:
    t0, t1, t2, t3 = [hex_rgb(hx) for hx in ramp_hex]
    nd_k = np.clip(nn @ KEY_LIGHT, 0.0, 1.0)
    nd_f = np.clip(nn @ FILL_LIGHT, 0.0, 1.0)
    h_vec = KEY_LIGHT + np.array([0.0, 0.0, 1.0])
    h_vec /= np.linalg.norm(h_vec)
    spec = np.power(np.clip(nn @ h_vec, 0.0, 1.0), SPEC_EXP)
    lum = AMBIENT + nd_k + FILL_RATIO * nd_f + SPECULAR * spec
    u = np.clip((lum - 0.25) / 1.25, 0.0, 1.0)
    s = u * 3.0
    rgb = np.empty((len(u), 3), dtype=np.float32)
    m0 = s < 1.0
    m1 = (s >= 1.0) & (s < 2.0)
    m2 = s >= 2.0
    w = s[m0, None]
    rgb[m0] = (1.0 - w) * t3 + w * t2
    w = (s[m1] - 1.0)[:, None]
    rgb[m1] = (1.0 - w) * t2 + w * t1
    w = (s[m2] - 2.0)[:, None]
    rgb[m2] = (1.0 - w) * t1 + w * t0
    return rgb


def raster_f32(xy: np.ndarray, z: np.ndarray, W: int, H: int, budget: int = 2_000_000):
    """Memory-lean float32/int32 z-buffer for positive-area screen triangles."""
    zbuf = np.full(W * H, -np.inf, dtype=np.float32)
    ibuf = np.full(W * H, -1, dtype=np.int32)
    if not len(xy):
        return zbuf.reshape(H, W), ibuf.reshape(H, W)
    x, y = xy[..., 0], xy[..., 1]
    x0 = np.clip(np.ceil(x.min(1) - 0.5), 0, W - 1).astype(np.int64)
    x1 = np.clip(np.floor(x.max(1) - 0.5), 0, W - 1).astype(np.int64)
    y0 = np.clip(np.ceil(y.min(1) - 0.5), 0, H - 1).astype(np.int64)
    y1 = np.clip(np.floor(y.max(1) - 0.5), 0, H - 1).astype(np.int64)
    ok = (x1 >= x0) & (y1 >= y0) & (x.max(1) > 0) & (y.max(1) > 0)
    bw = np.ceil(np.log2(np.maximum(x1 - x0 + 1, 1))).astype(np.int64)
    bh = np.ceil(np.log2(np.maximum(y1 - y0 + 1, 1))).astype(np.int64)
    area = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (y[:, 1] - y[:, 0]) * (x[:, 2] - x[:, 0])
    for a, b in sorted(set(zip(bw[ok].tolist(), bh[ok].tolist()))):
        sel = np.nonzero(ok & (bw == a) & (bh == b))[0]
        gw, gh = 1 << a, 1 << b
        oy, ox = np.divmod(np.arange(gw * gh), gw)
        per = max(1, budget // (gw * gh))
        for c0 in range(0, len(sel), per):
            idx = sel[c0:c0 + per]
            px = x0[idx, None] + ox[None, :]
            py = y0[idx, None] + oy[None, :]
            inb = (px <= x1[idx, None]) & (py <= y1[idx, None])
            cx, cy = px + 0.5, py + 0.5
            ax_, ay_ = x[idx, 0, None], y[idx, 0, None]
            bx_, by_ = x[idx, 1, None], y[idx, 1, None]
            cx_, cy_ = x[idx, 2, None], y[idx, 2, None]
            w0 = (cx_ - bx_) * (cy - by_) - (cy_ - by_) * (cx - bx_)
            w1 = (ax_ - cx_) * (cy - cy_) - (ay_ - cy_) * (cx - cx_)
            w2 = (bx_ - ax_) * (cy - ay_) - (by_ - ay_) * (cx - ax_)
            inside = inb & (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not inside.any():
                continue
            zz = ((w0 * z[idx, 0, None] + w1 * z[idx, 1, None] + w2 * z[idx, 2, None]) / area[idx, None]).astype(np.float32)
            tid = np.broadcast_to(idx[:, None].astype(np.int32), inside.shape)[inside]
            pix = (py * W + px)[inside]
            zz = zz[inside]
            o = np.lexsort((-zz, pix))
            pix, zz, tid = pix[o], zz[o], tid[o]
            first = np.r_[True, pix[1:] != pix[:-1]]
            pix, zz, tid = pix[first], zz[first], tid[first]
            better = zz > zbuf[pix]
            zbuf[pix[better]] = zz[better]
            ibuf[pix[better]] = tid[better]
    return zbuf.reshape(H, W), ibuf.reshape(H, W)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("export", type=Path, help="clean git archive of dog1@3b88c5e")
    ap.add_argument("--preview", action="store_true", help="render fast 150 dpi preview to /tmp")
    args = ap.parse_args(argv)

    t0 = time.time()
    export = args.export.resolve()
    LA.check_blobs(export)

    sys.path.insert(0, str(export))
    from cad import build_capstan as BC  # noqa: E402
    from cad import build_carrier as BK  # noqa: E402
    from cad import build_leg as BL  # noqa: E402
    from cad import parameters as P  # noqa: E402
    from sim import firmware_lib as fw  # noqa: E402
    from sim import model as M  # noqa: E402

    dpi = 150 if args.preview else int(tk.PLATE_SPEC["hero_dpi"])
    ss = 1 if args.preview else int(tk.PLATE_SPEC["supersample"])
    w_out = int(round(W_IN * dpi))
    h_out = int(round(H_IN * dpi))
    W, H = w_out * ss, h_out * ss

    with open(export / "stl" / "manifest.csv", newline="", encoding="utf-8") as fh:
        manifest = {r["part"]: r for r in csv.DictReader(fh)}
    parts = {}
    for name in sorted(LA.STEP_BLOBS):
        path = export / "stl" / "step" / ("%s.step" % name)
        shape = LA.read_step(path)
        bb = LA.step_bbox(shape)
        ext = bb[3:] - bb[:3]
        want = np.array([float(v) for v in manifest[name]["extents_mm"].split(" x ")])
        dev = float(np.abs(ext - want).max())
        if dev > LA.BBOX_TOL_MM:
            raise SystemExit("%s: STEP extents differ from manifest by %.3f mm" % (name, dev))
        V, F, nfaces = LA.mesh_shape(shape)
        Vw, Fw, dropped = LA.weld(V, F)
        et, health = LA.edge_table(Vw, Fw, CREASE_DEG)
        cn_local = corner_normals(Vw, Fw, et)
        stl = export / "stl" / ("%s.stl" % name)
        parts[name] = {
            "V": Vw, "F": Fw, "edges": et, "cn": cn_local,
            "meta": {
                "qty": int(manifest[name]["qty"]),
                "step_blob": LA.STEP_BLOBS[name],
                "step_sha256": LA.sha256_bytes(path.read_bytes()),
                "stl_sha256": LA.sha256_bytes(stl.read_bytes()),
                "extent_deviation_mm": round(dev, 4),
            },
        }
        print("meshed %-24s tri=%6d  dev=%.4f mm" % (name, len(Fw), dev), flush=True)

    stand = M.stand_joints()
    inst, checks = LA.place(P, BL, BC, BK, M, fw, stand)
    world_list = [parts[name]["V"] @ R.T + t for name, _leg, R, t in inst]

    view, eye_w, target_w, dist, tan_x, tan_y, z_floor = setup_perspective_camera(world_list, w_out, h_out)

    # Soft computed contact shadow on invisible ground plane z = z_floor beneath all 4 foot cups
    key_w = KEY_LIGHT @ view
    key_w /= np.linalg.norm(key_w)
    shadow_mask = np.zeros((h_out, w_out), dtype=np.float32)
    foot_im = Image.new("L", (w_out, h_out), 0)
    foot_draw = ImageDraw.Draw(foot_im)
    for (name, _leg, _R, _t), wv in zip(inst, world_list):
        if name != "leg_foot_cup":
            continue
        proj = wv.copy()
        dz_h = proj[:, 2] - z_floor
        proj[:, 2] = z_floor
        if abs(key_w[2]) > 0.15:
            proj[:, 0] -= dz_h * (key_w[0] / key_w[2]) * 0.25
            proj[:, 1] -= dz_h * (key_w[1] / key_w[2]) * 0.25
        hull2 = ConvexHull(proj[:, :2])
        hp3 = np.column_stack([proj[hull2.vertices, :2], np.full(len(hull2.vertices), z_floor)])
        sxy, _, _ = project_persp(hp3, eye_w, view, tan_x, tan_y, w_out, h_out)
        foot_draw.polygon([tuple(p) for p in sxy], fill=255)
    # Plus soft ambient-occlusion under-chassis shadow projected onto z_floor
    body_im = Image.new("L", (w_out, h_out), 0)
    body_draw = ImageDraw.Draw(body_im)
    body_pts = [wv for (name, *_), wv in zip(inst, world_list)
                if name in ("chassis_core_front", "chassis_core_rear", "hip_block_front", "hip_block_rear")]
    if body_pts:
        bp = np.vstack(body_pts)
        proj = bp.copy()
        proj[:, 2] = z_floor
        hull_b = ConvexHull(proj[:, :2])
        hp3 = np.column_stack([proj[hull_b.vertices, :2], np.full(len(hull_b.vertices), z_floor)])
        sxy, _, _ = project_persp(hp3, eye_w, view, tan_x, tan_y, w_out, h_out)
        body_draw.polygon([tuple(p) for p in sxy], fill=255)
    sh_feet = ndimage.gaussian_filter(np.asarray(foot_im, dtype=np.float32) / 255.0,
                                      sigma=(0.032 * dpi, 0.055 * dpi))
    if sh_feet.max() > 0:
        sh_feet /= sh_feet.max()
    sh_body = ndimage.gaussian_filter(np.asarray(body_im, dtype=np.float32) / 255.0,
                                      sigma=(0.085 * dpi, 0.130 * dpi))
    if sh_body.max() > 0:
        sh_body = (sh_body / sh_body.max()) * 0.45
    shadow_mask = np.clip(np.maximum(sh_feet, sh_body), 0.0, 1.0)
    # Fade softly to zero near frame borders so ground perimeter stays pure #FFFFFF
    edge_px = max(8, int(round(0.05 * h_out)))
    wy = np.ones(h_out, dtype=np.float32)
    wx = np.ones(w_out, dtype=np.float32)
    wy[:edge_px] = np.linspace(0.0, 1.0, edge_px)
    wy[-edge_px:] = np.linspace(1.0, 0.0, edge_px)
    wx[:edge_px] = np.linspace(0.0, 1.0, edge_px)
    wx[-edge_px:] = np.linspace(1.0, 0.0, edge_px)
    shadow_mask *= wy[:, None] * wx[None, :]

    # Project and collect front-facing triangles
    ramps = [tk.TK_PLATE_TONES["neutral"], tk.TK_PLATE_TONES["subject"]]
    tri_xy, tri_z, tri_cn, tri_rid = [], [], [], []
    inst_proj = []
    for (name, _leg, R, _t), wv in zip(inst, world_list):
        p = parts[name]
        F = p["F"]
        pxs, depth, cam = project_persp(wv, eye_w, view, tan_x, tan_y, W, H)
        t = pxs[F]
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        front = area < -1e-9
        inst_proj.append((name, pxs, depth, front))
        keep = np.flatnonzero(front)
        if not len(keep):
            continue
        rot_cam = view @ R
        cnc = p["cn"][keep] @ rot_cam.T
        fn_cam = np.cross(cam[F[keep, 1]] - cam[F[keep, 0]], cam[F[keep, 2]] - cam[F[keep, 0]])
        if np.einsum("fj,fj->", cnc.mean(axis=1), fn_cam) < 0:
            cnc = -cnc
        ridx = 1 if name in SUBJECT_PARTS else 0
        # Reverse winding so area is positive for raster_f32
        tri_xy.append(t[keep][:, ::-1].astype(np.float64))
        tri_z.append(-depth[F[keep]][:, ::-1])
        tri_cn.append(cnc[:, ::-1].astype(np.float32))
        tri_rid.append(np.full(len(keep), ridx, dtype=np.int8))

    xy = np.vstack(tri_xy)
    z = np.vstack(tri_z)
    cn = np.vstack(tri_cn)
    rid = np.concatenate(tri_rid)
    del tri_xy, tri_z, tri_cn, tri_rid

    print("rasterizing %d front triangles at %d x %d ..." % (len(xy), W, H), flush=True)
    zbuf, ibuf = raster_f32(xy, z, W, H)
    del z

    rgb = np.full((H, W, 3), 255.0, dtype=np.float32)
    flat = ibuf.ravel()
    hit_idx = np.flatnonzero(flat >= 0)
    hit_tri = flat[hit_idx]
    out_flat = rgb.reshape(-1, 3)

    chunk = 1_500_000
    for s0 in range(0, len(hit_idx), chunk):
        ii = hit_idx[s0:s0 + chunk]
        tt = hit_tri[s0:s0 + chunk]
        py, px = np.divmod(ii, W)
        cx, cy = px + 0.5, py + 0.5
        a, b, c = xy[tt, 0], xy[tt, 1], xy[tt, 2]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        w0 = (b[:, 0] - cx) * (c[:, 1] - cy) - (b[:, 1] - cy) * (c[:, 0] - cx)
        w1 = (c[:, 0] - cx) * (a[:, 1] - cy) - (c[:, 1] - cy) * (a[:, 0] - cx)
        w2 = area - w0 - w1
        nn = w0[:, None] * cn[tt, 0] + w1[:, None] * cn[tt, 1] + w2[:, None] * cn[tt, 2]
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
        rr = rid[tt]
        col = np.empty((len(ii), 3), dtype=np.float32)
        for r_i, ramp_hex in enumerate(ramps):
            m = rr == r_i
            if m.any():
                col[m] = shade_continuous_ramp(nn[m], ramp_hex)
        out_flat[ii] = col
    del xy, cn, rid, hit_idx, hit_tri

    # Composite soft contact shadow onto white ground (darkest = ghost t3 #E4E5E9)
    shadow_rgb = hex_rgb(tk.TK_PLATE_TONES["ghost"][3])
    sh_ss = np.repeat(np.repeat(shadow_mask, ss, axis=0), ss, axis=1) if ss > 1 else shadow_mask
    bg_mask = ibuf < 0
    for ch in range(3):
        rgb[:, :, ch] = np.where(bg_mask, 255.0 - sh_ss * (255.0 - shadow_rgb[ch]), rgb[:, :, ch])
    del sh_ss, bg_mask

    # Subject framing bounds
    ys_sub, xs_sub = np.nonzero(ibuf >= 0)
    x0_s, x1_s = float(xs_sub.min()) / ss, float(xs_sub.max() + 1) / ss
    y0_s, y1_s = float(ys_sub.min()) / ss, float(ys_sub.max() + 1) / ss

    # Visible silhouettes (outer 0.9 pt tkink; internal part silhouette 0.45 pt tkslatedeep)
    zfar = ndimage.minimum_filter(zbuf, size=3, mode="nearest")
    bg_dil = ndimage.binary_dilation(ibuf < 0, iterations=max(2, int(round(2.5 * ss))))
    del ibuf, zbuf

    outer_segs, inner_segs = [], []
    for name, pxs, depth, front in inst_proj:
        et = parts[name]["edges"]
        E, t0_, t1_ = et["E"], et["t0"], et["t1"]
        is_sil = (t1_ < 0) | (front[t0_] != front[np.maximum(t1_, 0)])
        e = E[is_sil]
        if not len(e):
            continue
        q0, q1 = pxs[e[:, 0]], pxs[e[:, 1]]
        z0, z1 = -depth[e[:, 0]], -depth[e[:, 1]]
        n = np.minimum(4000, np.maximum(2, np.ceil(np.hypot(*(q1 - q0).T)).astype(np.int64) + 1))
        for count in np.unique(n):
            m = n == count
            tt = np.linspace(0.0, 1.0, int(count))[None, :]
            sx = q0[m, 0, None] + (q1[m, 0, None] - q0[m, 0, None]) * tt
            sy = q0[m, 1, None] + (q1[m, 1, None] - q0[m, 1, None]) * tt
            sz = z0[m, None] + (z1[m, None] - z0[m, None]) * tt
            inside = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
            ix = np.clip(sx.astype(np.int64), 0, W - 1)
            iy = np.clip(sy.astype(np.int64), 0, H - 1)
            vis = (sz >= zfar[iy, ix] - DEPTH_EPS) & inside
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
            mid_x = np.clip((0.5 * (seg[:, 0, 0] + seg[:, 1, 0])).astype(np.int64), 0, W - 1)
            mid_y = np.clip((0.5 * (seg[:, 0, 1] + seg[:, 1, 1])).astype(np.int64), 0, H - 1)
            is_outer = bg_dil[mid_y, mid_x]
            if is_outer.any():
                outer_segs.append(seg[is_outer])
            if (~is_outer).any():
                inner_segs.append(seg[~is_outer])
    del zfar, bg_dil

    im_ss = Image.fromarray(np.clip(np.round(rgb), 0, 255).astype(np.uint8), mode="RGB")
    del rgb
    draw = ImageDraw.Draw(im_ss)
    inner_w = max(1, int(round(0.45 * dpi * ss / 72.0)))
    sil_w = max(1, int(round(0.9 * dpi * ss / 72.0)))
    inner_col = (0x3A, 0x41, 0x50)
    sil_col = (0x15, 0x17, 0x1C)
    for segs, col, lw in ((inner_segs, inner_col, inner_w), (outer_segs, sil_col, sil_w)):
        if not segs:
            continue
        all_s = np.vstack(segs)
        r_cap = lw / 2.0
        for p0, p1 in all_s:
            draw.line([(float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1]))], fill=col, width=lw)
            if lw >= 3:
                draw.ellipse([p0[0] - r_cap, p0[1] - r_cap, p0[0] + r_cap, p0[1] + r_cap], fill=col)
                draw.ellipse([p1[0] - r_cap, p1[1] - r_cap, p1[0] + r_cap, p1[1] + r_cap], fill=col)

    arr_ss = np.asarray(im_ss, dtype=np.float32)
    del im_ss
    arr_out = arr_ss.reshape(h_out, ss, w_out, ss, 3).mean(axis=(1, 3)) if ss > 1 else arr_ss
    del arr_ss
    rgb_out = np.clip(np.round(arr_out), 0, 255).astype(np.uint8)
    del arr_out
    rgb_out[0, :, :] = 255
    rgb_out[-1, :, :] = 255
    rgb_out[:, 0, :] = 255
    rgb_out[:, -1, :] = 255

    framing = {
        "fill_w": round((x1_s - x0_s) / w_out, 4),
        "fill_h": round((y1_s - y0_s) / h_out, 4),
        "fill_limiting": round(max((x1_s - x0_s) / w_out, (y1_s - y0_s) / h_out), 4),
        "margins": {
            "left": round(x0_s / w_out, 4),
            "right": round(1.0 - x1_s / w_out, 4),
            "top": round(y0_s / h_out, 4),
            "bottom": round(1.0 - y1_s / h_out, 4),
        },
        "min_margin_short_side_frac": round(min(
            x0_s / h_out, (w_out - x1_s) / h_out, y0_s / h_out, (h_out - y1_s) / h_out
        ), 4),
    }
    print("framing:", framing, flush=True)
    assert 0.78 <= framing["fill_limiting"] <= 0.86, f"fill out of [0.78, 0.86]: {framing}"
    assert framing["min_margin_short_side_frac"] >= 0.06, f"margin < 6%: {framing}"

    pnginfo = PngImagePlugin.PngInfo()
    pnginfo.add_text("Software", tk.CREATOR)
    im = Image.fromarray(rgb_out, mode="RGB")

    if args.preview:
        out_png = Path(tempfile.gettempdir()) / f"{STEM}-preview.png"
        im.save(out_png, format="PNG", dpi=(dpi, dpi), pnginfo=pnginfo)
        print("wrote preview %s (%dx%d) in %.1fs" % (out_png, im.size[0], im.size[1], time.time() - t0))
        return 0

    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    out_png = PLATES_DIR / f"{STEM}.png"
    im.save(out_png, format="PNG", dpi=(dpi, dpi), pnginfo=pnginfo)
    png_sha = LA.sha256_bytes(out_png.read_bytes())

    # Build complete tk-plate/1 sidecar with ZERO deviations
    sources = []
    for name in sorted(LA.STEP_BLOBS):
        m = parts[name]["meta"]
        sources.append({
            "repo": "dog1",
            "commit": LA.PIN,
            "path": f"stl/step/{name}.step",
            "sha256": m["step_sha256"],
            "licence": "README.md: no licence has been chosen yet; all rights reserved by the owner",
            "git_blob": m["step_blob"],
            "checked_against": {
                "path": f"stl/{name}.stl",
                "sha256": m["stl_sha256"],
                "extent_deviation_mm": m["extent_deviation_mm"],
            },
            "instances": m["qty"],
        })

    sidecar = {
        "schema": "tk-plate/1",
        "stem": STEM,
        "type": "P1",
        "honesty": "digital render of repository geometry; not a photograph; no dog1 hardware has been ordered, printed, or assembled",
        "sources": sources,
        "pose": {
            "source": "sim/model.py stand_joints() (firmware IK neutral stance in host library)",
            "joints_rad": {leg: [round(float(v), 9) for v in stand[leg]] for leg in M.LEGS},
        },
        "camera": {
            "projection": "perspective",
            "direction": list(VIEW_DIR),
            "up": [0.0, 0.0, 1.0],
            "fovy_deg": FOVY_DEG,
            "elevation_deg": round(math.degrees(math.atan2(VIEW_DIR[2], math.hypot(VIEW_DIR[0], VIEW_DIR[1]))), 2),
            "eye_mm": [round(float(v), 3) for v in eye_w],
            "target_mm": [round(float(v), 3) for v in target_w],
            "distance_mm": round(float(dist), 3),
        },
        "lights": {
            "key_camera": list(tk.PLATE_SPEC["key_light_camera"]),
            "fill_camera": list(FILL_LIGHT_RAW),
            "fill_ratio": FILL_RATIO,
            "ambient": AMBIENT,
            "specular": SPECULAR,
            "contact_shadow": "computed from projected foot cups and chassis hull on invisible ground plane; darkest >= ghost t3 E4E5E9",
        },
        "tones": {
            "default": "neutral",
            "subject": "subject",
            "context": "neutral",
            "parts": {
                "ebox": "subject",
                "ebox_lid": "subject",
                "all_other_parts": "neutral",
            },
            "hex": {
                "neutral": [h.lstrip("#") for h in tk.TK_PLATE_TONES["neutral"]],
                "subject": [h.lstrip("#") for h in tk.TK_PLATE_TONES["subject"]],
                "contact_shadow_floor": tk.TK_PLATE_TONES["ghost"][3].lstrip("#"),
            },
        },
        "edges": {
            "crease_deg": CREASE_DEG,
            "depth_eps_mm": DEPTH_EPS,
            "silhouette_pt": 0.9,
            "internal_silhouette_pt": 0.45,
        },
        "colormap": None,
        "output": {
            "width_in": W_IN,
            "height_in": H_IN,
            "dpi": dpi,
            "supersample": ss,
            "formats": ["png"],
            "png_px": [w_out, h_out],
            "png_sha256": png_sha,
            "framing": framing,
        },
        "geometry_checks": checks,
        "not_drawn_not_committed_as_geometry": list(LA.NOT_DRAWN),
        "command": (
            "git -C build/dog1 archive 3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a | tar -x -C build/dog1-3b88c5e; "
            "python3 -B figures/src/render_dog1_hero.py build/dog1-3b88c5e"
        ),
        "tools": LA.tool_versions(),
    }
    out_json = PLATES_DIR / f"{STEM}.plate.json"
    out_json.write_text(json.dumps(sidecar, indent=2) + "\n", encoding="utf-8")
    gc.collect()
    print("wrote %s (%dx%d @ %d dpi, sha256=%s) in %.1fs"
          % (out_png.name, w_out, h_out, dpi, png_sha[:12], time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
