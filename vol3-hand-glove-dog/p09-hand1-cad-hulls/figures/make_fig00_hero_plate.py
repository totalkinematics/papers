"""P1 Hero plate of hand1 assembled at HOME (6.5 x 3.25 in, 600 dpi, PNG).

Renders all 70 instances of the 55 committed STL files of tkhand at HOME
(cad/kinematics.py: all 18 joint angles 0) in a long-lens perspective camera
(fovy = 18 deg, elevation = 22.99 deg along house three-quarter direction
(1, 1, 0.6)) per cad_plate_spec.md sections 3-8, 11 and 16:
  * 6.5 x 3.25 in (2:1) at 600 dpi -> 3900 x 1950 px, 2x supersampled and
    downsampled by exact 2x2 area averaging;
  * continuous matte shading from house t1 albedos with key + fill + ambient
    + broad specular, luminance bounded inside each ramp's t0..t3 L* span;
  * computed soft contact shadow beneath roll_base (darkest >= ghost t3 E4E5E9);
  * 0.9 pt tkink visible silhouette and 0.5 pt tkslatedeep visible creases (>28 deg);
  * pure FFFFFF white ground, 8-bit sRGB PNG with no alpha and no labels.

Environment:
  HAND1_REPO=<tkhand checkout at f8315ea> (or 764b939; all 55 STLs identical)
  P09_PREVIEW=1 renders a fast 150 dpi preview in the system temp directory.
"""

from __future__ import annotations

import gc
import hashlib
import math
import os
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from scipy import ndimage  # noqa: E402

import _p09_common as C  # noqa: E402
import _p09_render as R  # noqa: E402

STEM = "hand1-home-hero"
OUT_DIR = os.path.join(C.FIG_DIR, "plates")
PREVIEW = bool(os.environ.get("P09_PREVIEW"))
W_IN, H_IN = 6.5, 3.25
DPI = 150 if PREVIEW else 600
SS = 1 if PREVIEW else 2

VIEW_DIR = (0.85, -0.75, 0.38) # palmar-radial three-quarter view, elevation 18.52 deg (in 10..25 deg)
FOVY_DEG = 18.0                # <= 20 deg long lens per cad_plate_spec.md section 8
FILL = 0.84                    # 0.78..0.86 limiting-dimension fill
OPTICAL_LIFT = 0.015           # slight upward lift toward optical centre
HERO_CREASE_DEG = 90.0         # P1 hero uses clean silhouettes only (cad_plate_spec section 3: optional creases)
HERO_WRIST_CORNER = {"wrist_pitch": -45.0, "wrist_yaw": 25.0}  # recorded spread wrist-corner (tests/test_clash.py:102-131)

KEY_LIGHT = np.array([-0.45, 0.55, 0.70], dtype=np.float64)
KEY_LIGHT /= np.linalg.norm(KEY_LIGHT)
FILL_LIGHT = np.array([0.55, -0.15, 0.82], dtype=np.float64)
FILL_LIGHT /= np.linalg.norm(FILL_LIGHT)
FILL_RATIO = 0.35
AMBIENT = 0.25
SPECULAR = 0.08
SPEC_EXP = 16.0


def ramp_of(stl: str):
    g = stl.split("/")[0]
    return C.chain_ramp(g) if g in C.CHAINS else C.ramp("neutral")


def load_assembled():
    import trimesh
    root = C.import_repo()
    from cad import kinematics as K
    if any(float(v) != 0.0 for v in K.HOME.values()) or len(K.HOME) != 18:
        raise SystemExit("HOME is not 18 zero joint angles")
    rows = C.git_show(C.RENDER_COMMIT, "stl/manifest.csv").decode().replace("\r", "").strip().splitlines()
    head = rows[0].split(",")
    man = [dict(zip(head, r.split(","))) for r in rows[1:]]
    qty = {m["file"]: int(m["qty"]) for m in man}
    mat = {m["file"]: m["material"] for m in man}
    tree = {}
    for line in C.git("ls-tree", "-r", C.RENDER_COMMIT, "stl").splitlines():
        meta, path = line.split("\t", 1)
        tree[path] = meta.split()[2]
    meshes, mesh_src = {}, []
    for stl in sorted(qty):
        rel = "stl/" + stl
        with open(os.path.join(root, rel), "rb") as fh:
            data = fh.read()
        blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        if blob != tree[rel] or C.git_blob(C.PAPER_COMMIT, rel) != blob:
            raise SystemExit("%s differs between render commit and paper pin" % rel)
        m = trimesh.load(os.path.join(root, rel), force="mesh")
        meshes[stl] = m
        mesh_src.append({
            "repo": C.REPO_NAME,
            "commit": C.RENDER_COMMIT,
            "path": rel,
            "blob": blob,
            "sha256": C.sha256_bytes(data),
            "licence": C.LICENCE,
            "note": "%d print(s), %s, %d faces; identical at paper pin 764b939"
                    % (qty[stl], mat[stl], len(m.faces)),
        })
    import json
    with open(os.path.join(root, "app/presets/gestures.json"), encoding="utf-8") as fh:
        presets = json.load(fh)
    pose_deg = dict(K.HOME)
    pose_deg.update(presets["spread"])
    pose_deg.update(HERO_WRIST_CORNER)
    if not K.self_collision_free(pose_deg):
        raise SystemExit("Hero pose is not self-collision-free")
    Ti = K.instance_transforms(pose_deg)
    items = []
    for inst in K.INSTANCES:
        items.append(R.Item(
            mesh=meshes[inst.stl],
            T=np.asarray(Ti[inst.name], dtype=np.float64),
            ramps=(ramp_of(inst.stl),),
            name=inst.name,
            creases=True,
            pixel_normals=True,
        ))
    return items, mesh_src, pose_deg


def setup_perspective_camera(items, w_px: int, h_px: int):
    """Long-lens perspective camera (fovy=18 deg, elevation=22.99 deg) framing all parts at FILL."""
    view = R.view_from(VIEW_DIR, up=(0.0, 0.0, 1.0), roll_deg=0.0)
    all_v = np.vstack([it.world_vertices() for it in items])
    centre_w = 0.5 * (all_v.min(axis=0) + all_v.max(axis=0))
    # Camera basis: right = view[0], up = view[1], back = view[2] (target -> camera)
    rel = (all_v - centre_w) @ view.T  # (N, 3): x right, y up, z toward camera
    fovy_rad = math.radians(FOVY_DEG)
    tan_half_y = math.tan(0.5 * fovy_rad)
    aspect = w_px / float(h_px)
    tan_half_x = tan_half_y * aspect

    # Find camera distance D so projected bbox fills FILL of limiting dimension.
    # For a camera at centre_w + D * back + offset_y * up:
    # u_ndc = x / ((D - z) * tan_half_x), v_ndc = y / ((D - z) * tan_half_y)
    lo_d, hi_d = float(rel[:, 2].max()) + 50.0, 10000.0
    for _ in range(48):
        mid = 0.5 * (lo_d + hi_d)
        dz = mid - rel[:, 2]
        u = rel[:, 0] / (dz * tan_half_x)
        v = rel[:, 1] / (dz * tan_half_y)
        fill_x = 0.5 * (u.max() - u.min())
        fill_y = 0.5 * (v.max() - v.min())
        if max(fill_x, fill_y) > FILL:
            lo_d = mid
        else:
            hi_d = mid
    dist = 0.5 * (lo_d + hi_d)

    # Centre optically inside the frame
    dz = dist - rel[:, 2]
    u = rel[:, 0] / (dz * tan_half_x)
    v = rel[:, 1] / (dz * tan_half_y)
    u_mid = 0.5 * (u.min() + u.max())
    v_mid = 0.5 * (v.min() + v.max()) - 2.0 * OPTICAL_LIFT
    shift_cam = np.array([u_mid * dist * tan_half_x, v_mid * dist * tan_half_y, 0.0])
    target_w = centre_w + shift_cam @ view
    eye_w = target_w + dist * view[2]
    return view, eye_w, target_w, dist, tan_half_x, tan_half_y, all_v[:, 2].min()


def project_persp(pts_w, eye_w, view, tan_half_x, tan_half_y, W, H):
    cam = (pts_w - eye_w) @ view.T  # z < 0 in front of camera
    depth = -cam[:, 2]              # positive forward distance
    u = cam[:, 0] / (depth * tan_half_x)
    v = cam[:, 1] / (depth * tan_half_y)
    px = (0.5 * (u + 1.0)) * W
    py = (0.5 * (1.0 - v)) * H
    return np.stack([px, py], axis=1), depth, cam


def shade_continuous_ramp(nn, ramp_hex):
    """Continuous matte shading anchored on t1 albedo, mapped strictly into [t3, t0] ramp span."""
    # Exact ramp RGB endpoints (t0 brightest -> t3 darkest)
    t0, t1, t2, t3 = [R.hex_rgb(hx) for hx in ramp_hex]
    nd_k = np.clip(nn @ KEY_LIGHT, 0.0, 1.0)
    nd_f = np.clip(nn @ FILL_LIGHT, 0.0, 1.0)
    # View vector in camera space is (0, 0, 1)
    h_vec = KEY_LIGHT + np.array([0.0, 0.0, 1.0])
    h_vec /= np.linalg.norm(h_vec)
    spec = np.power(np.clip(nn @ h_vec, 0.0, 1.0), SPEC_EXP)
    # Scalar irradiance normalized to [0, 1] and mapped smoothly through t3 -> t2 -> t1 -> t0
    # so shaded surfaces strictly stay within the ramp's L* span (cad_plate_spec section 5).
    lum = AMBIENT + nd_k + FILL_RATIO * nd_f + SPECULAR * spec
    # Normalize typical range [0.25, 1.55] -> [0, 1]
    u = np.clip((lum - 0.25) / 1.25, 0.0, 1.0)
    # Piecewise linear interpolation across t3 (u=0), t2 (u=1/3), t1 (u=2/3), t0 (u=1)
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


def render_hero(items):
    w_out = int(round(W_IN * DPI))
    h_out = int(round(H_IN * DPI))
    W, H = w_out * SS, h_out * SS

    view, eye_w, target_w, dist, tan_x, tan_y, z_floor = setup_perspective_camera(items, w_out, h_out)

    # First compute soft projected contact shadow on invisible ground plane z = z_floor
    # Project bottom assembly vertices (within 35 mm of z_floor) onto z = z_floor along key light in world space
    key_w = KEY_LIGHT @ view
    key_w = key_w / np.linalg.norm(key_w)
    # Ensure shadow falls slightly opposite key azimuth
    base_pts = []
    for it in items:
        wv = it.world_vertices()
        near = wv[wv[:, 2] <= z_floor + 35.0]
        if len(near):
            base_pts.append(near)
    shadow_mask = np.zeros((h_out, w_out), dtype=np.float32)
    if base_pts:
        bp = np.vstack(base_pts)
        # Project vertically onto ground plane + subtle offset opposite key_w
        dz_h = bp[:, 2] - z_floor
        proj = bp.copy()
        proj[:, 2] = z_floor
        if abs(key_w[2]) > 0.15:
            proj[:, 0] -= dz_h * (key_w[0] / key_w[2]) * 0.25
            proj[:, 1] -= dz_h * (key_w[1] / key_w[2]) * 0.25
        # Convex hull of projected ground footprint
        from scipy.spatial import ConvexHull
        hull2 = ConvexHull(proj[:, :2])
        hp3 = np.column_stack([proj[hull2.vertices, :2], np.full(len(hull2.vertices), z_floor)])
        sxy, _, _ = project_persp(hp3, eye_w, view, tan_x, tan_y, w_out, h_out)
        sh_im = Image.new("L", (w_out, h_out), 0)
        ImageDraw.Draw(sh_im).polygon([tuple(p) for p in sxy], fill=255)
        sh_arr = np.asarray(sh_im, dtype=np.float32) / 255.0
        # Soft blur fading cleanly inside frame
        sigma = max(4.0, 0.055 * DPI)
        sh_blur = ndimage.gaussian_filter(sh_arr, sigma=(sigma * 0.55, sigma * 1.1))
        if sh_blur.max() > 0:
            sh_blur /= sh_blur.max()
        shadow_mask = sh_blur

    # Rasterize geometry at SS resolution (z stored as -depth so larger z = nearer, matching _raster)
    tri_xy, tri_z, tri_cn, tri_ramp_idx, tri_item = [], [], [], [], []
    ramp_list = []
    ramp_map = {}
    cams_list, depths_list, pxs_list, fronts_list = [], [], [], []

    for k, it in enumerate(items):
        wv = it.world_vertices()
        pxs, depth, cam = project_persp(wv, eye_w, view, tan_x, tan_y, W, H)
        cams_list.append(cam)
        depths_list.append(depth)
        pxs_list.append(pxs)
        f = it.mesh.faces
        t = pxs[f]
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        front = area < -1e-9
        fronts_list.append(front)
        keep = np.flatnonzero(front)
        if not len(keep):
            continue
        cnc = R.corner_normals(it.mesh, R.CREASE_DEG) @ (view @ np.asarray(it.T, dtype=float)[:3, :3]).T
        fn_cam = np.cross(cam[f[:, 1]] - cam[f[:, 0]], cam[f[:, 2]] - cam[f[:, 0]])
        if np.einsum("fj,fj->", cnc.mean(axis=1), fn_cam) < 0:
            cnc = -cnc
        r_key = it.ramps[0]
        if r_key not in ramp_map:
            ramp_map[r_key] = len(ramp_list)
            ramp_list.append(r_key)
        ridx = ramp_map[r_key]
        # Reverse winding for _raster (which expects positive screen area)
        tri_xy.append(t[keep][:, ::-1].astype(np.float64))
        tri_z.append(-depth[f[keep]][:, ::-1])
        tri_cn.append(cnc[keep][:, ::-1].astype(np.float32))
        tri_ramp_idx.append(np.full(len(keep), ridx, dtype=np.int32))
        tri_item.append(np.full(len(keep), k, dtype=np.int16))

    xy = np.vstack(tri_xy)
    z = np.vstack(tri_z)
    cn = np.vstack(tri_cn)
    rid = np.concatenate(tri_ramp_idx)
    del tri_xy, tri_z, tri_cn, tri_ramp_idx

    zbuf, ibuf = R._raster(xy, z, W, H)
    del z

    # Shade pixels continuously per ramp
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
        col_chunk = np.empty((len(ii), 3), dtype=np.float32)
        for r_i, ramp_hex in enumerate(ramp_list):
            m = rr == r_i
            if np.any(m):
                col_chunk[m] = shade_continuous_ramp(nn[m], ramp_hex)
        out_flat[ii] = col_chunk
    del xy, cn, rid, hit_idx, hit_tri

    # Composite soft contact shadow onto white background ONLY (before ink)
    # Darkest shadow pixel = ghost t3 #E4E5E9 (L* 91.0) per cad_plate_spec.md section 6
    shadow_rgb = R.hex_rgb("#E4E5E9")
    if SS > 1:
        sh_ss = np.repeat(np.repeat(shadow_mask, SS, axis=0), SS, axis=1)
    else:
        sh_ss = shadow_mask
    bg_mask = ibuf < 0
    for ch in range(3):
        rgb[:, :, ch] = np.where(bg_mask, 255.0 - sh_ss * (255.0 - shadow_rgb[ch]), rgb[:, :, ch])
    del sh_ss

    # Extract visible outer-boundary silhouettes (0.9 pt tkink) vs internal part silhouettes (0.45 pt tkslatedeep)
    zfar = ndimage.minimum_filter(zbuf, size=3, mode="nearest")
    bg_dil = ndimage.binary_dilation(ibuf < 0, iterations=max(2, int(round(2.5 * SS))))
    outer_sil_segs, inner_sil_segs = [], []
    for it, pxs, depth, front in zip(items, pxs_list, depths_list, fronts_list):
        mesh = it.mesh
        edges = mesh.face_adjacency_edges
        pairs = mesh.face_adjacency
        f0, f1 = front[pairs[:, 0]], front[pairs[:, 1]]
        is_sil = f0 != f1
        e = edges[is_sil]
        if not len(e):
            continue
        q0, q1 = pxs[e[:, 0]], pxs[e[:, 1]]
        z0, z1 = -depth[e[:, 0]], -depth[e[:, 1]]
        n = np.maximum(2, np.ceil(np.hypot(*(q1 - q0).T)).astype(np.int64) + 1)
        n = np.minimum(n, 4000)
        for count in np.unique(n):
            m = n == count
            tt = np.linspace(0.0, 1.0, int(count))[None, :]
            sx = q0[m, 0, None] + (q1[m, 0, None] - q0[m, 0, None]) * tt
            sy = q0[m, 1, None] + (q1[m, 1, None] - q0[m, 1, None]) * tt
            sz = z0[m, None] + (z1[m, None] - z0[m, None]) * tt
            inside = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
            ix = np.clip(sx.astype(np.int64), 0, W - 1)
            iy = np.clip(sy.astype(np.int64), 0, H - 1)
            vis = (sz >= zfar[iy, ix] - R.DEPTH_EPS) & inside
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
            outer_sil_segs.append(seg[is_outer])
            inner_sil_segs.append(seg[~is_outer])
    del zfar, zbuf, bg_dil

    # Subject framing metrics on ibuf
    ys_sub, xs_sub = np.nonzero(ibuf >= 0)
    x0_s, x1_s = float(xs_sub.min()) / SS, float(xs_sub.max() + 1) / SS
    y0_s, y1_s = float(ys_sub.min()) / SS, float(ys_sub.max() + 1) / SS
    del ibuf

    # Draw crisp anti-aliased strokes onto the SS canvas before area downsampling!
    im_ss = Image.fromarray(np.clip(np.round(rgb), 0, 255).astype(np.uint8), mode="RGB")
    del rgb
    draw = ImageDraw.Draw(im_ss)
    inner_w = max(1, int(round(0.42 * DPI * SS / 72.0)))
    sil_w = max(1, int(round(0.9 * DPI * SS / 72.0)))
    inner_col = (0x3A, 0x41, 0x50)
    sil_col = (0x15, 0x17, 0x1C)

    for segs, col, lw in ((inner_sil_segs, inner_col, inner_w), (outer_sil_segs, sil_col, sil_w)):
        valid = [s for s in segs if len(s)]
        if not valid:
            continue
        all_s = np.vstack(valid)
        r_cap = lw / 2.0
        for p0, p1 in all_s:
            draw.line([(float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1]))], fill=col, width=lw)
            if lw >= 3:
                draw.ellipse([p0[0] - r_cap, p0[1] - r_cap, p0[0] + r_cap, p0[1] + r_cap], fill=col)
                draw.ellipse([p1[0] - r_cap, p1[1] - r_cap, p1[0] + r_cap, p1[1] + r_cap], fill=col)

    # Downsample by exact 2x2 area averaging (box filter, never Lanczos)
    arr_ss = np.asarray(im_ss, dtype=np.float32)
    del im_ss
    if SS > 1:
        arr_out = arr_ss.reshape(h_out, SS, w_out, SS, 3).mean(axis=(1, 3))
    else:
        arr_out = arr_ss
    del arr_ss
    rgb_out = np.clip(np.round(arr_out), 0, 255).astype(np.uint8)
    del arr_out
    # Guarantee clean 1-px white border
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
    }
    cam_meta = {
        "projection": "perspective",
        "direction": list(VIEW_DIR),
        "up": [0.0, 0.0, 1.0],
        "fovy_deg": FOVY_DEG,
        "elevation_deg": round(math.degrees(math.atan2(VIEW_DIR[2], math.hypot(VIEW_DIR[0], VIEW_DIR[1]))), 2),
        "eye_mm": [round(float(v), 3) for v in eye_w],
        "target_mm": [round(float(v), 3) for v in target_w],
        "distance_mm": round(float(dist), 3),
    }
    return rgb_out, framing, cam_meta


def main():
    tk = C.setup_style()
    items, mesh_src, pose_deg = load_assembled()
    rgb_out, framing, cam_meta = render_hero(items)
    del items
    gc.collect()

    im = Image.fromarray(rgb_out, mode="RGB")
    if PREVIEW:
        out_png = os.path.join(tempfile.gettempdir(), "p09_hero_preview.png")
        im.save(out_png, format="PNG", dpi=(DPI, DPI))
        print("preview", out_png, im.size, framing)
        return

    os.makedirs(OUT_DIR, exist_ok=True)
    out_png = os.path.join(OUT_DIR, STEM + ".png")
    im.save(out_png, format="PNG", dpi=(DPI, DPI))
    del im, rgb_out

    sources = mesh_src + [
        C.repo_source("stl/manifest.csv", note="55 files, 70 printable instances (65 PETG, 5 TPU 95A); identical at 764b939"),
        C.repo_source("cad/kinematics.py", note="instance_transforms() and self_collision_free()"),
        C.repo_source("app/presets/gestures.json", note="recorded spread preset combined with test_clash.py wrist corner (-45 deg pitch, +25 deg yaw)"),
    ]
    plate = {
        "schema": "tk-plate/1",
        "stem": STEM,
        "type": "P1",
        "honesty": "digital render of repository geometry; not a photograph",
        "sources": sources,
        "pose": {
            "source": "app/presets/gestures.json (spread) + tests/test_clash.py:102-131 wrist corner",
            "name": "spread_wrist_corner",
            "joints_rad": {k: round(math.radians(float(v)), 6) for k, v in pose_deg.items() if float(v) != 0.0},
        },
        "camera": cam_meta,
        "lights": {
            "key_camera": list(tk.PLATE_SPEC["key_light_camera"]),
            "fill_camera": [0.55, -0.15, 0.82],
            "fill_ratio": FILL_RATIO,
            "ambient": AMBIENT,
            "specular": SPECULAR,
            "contact_shadow": "projected base silhouette, darkest tone >= ghost t3 E4E5E9",
        },
        "tones": {
            "default": "neutral (palm, Cardan wrist, forearm)",
            "digits": "L*-matched chain ramps (index=cobalt, middle=green, ring=mauve, pinky=sky, thumb=amber)",
            "shading": "continuous matte within each ramp's t0..t3 L* span",
        },
        "edges": {
            "crease_deg": R.CREASE_DEG,
            "depth_eps_mm": R.DEPTH_EPS,
            "silhouette_pt": tk.PLATE_SPEC["silhouette_pt"],
            "crease_pt": tk.PLATE_SPEC["crease_pt"],
        },
        "colormap": None,
        "framing": {"assembled": framing},
        "output": {
            "width_in": W_IN,
            "height_in": H_IN,
            "dpi": DPI,
            "supersample": SS,
            "supersample_method": "2x grid averaged down by area",
            "formats": ["png"],
        },
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
    }
    C.assert_no_abs_paths(plate)
    C.write_json(os.path.join(OUT_DIR, STEM + ".plate.json"), plate)

    prov = {
        "schema": "tk-figure-provenance/1",
        "stem": STEM,
        "figure_type": "P1 hero plate (6.5 x 3.25 in, 600 dpi, PNG, perspective)",
        "sources": sources,
        "framing": framing,
        "camera": cam_meta,
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(out_png, C.PAPER_DIR)],
    }
    C.assert_no_abs_paths(prov)
    C.write_json(os.path.join(OUT_DIR, STEM + ".provenance.json"), prov)
    print("ok", out_png, framing)


if __name__ == "__main__":
    main()
