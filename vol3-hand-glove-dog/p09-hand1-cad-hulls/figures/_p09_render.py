"""Posterised hidden-line plate renderer for the P09 figures.

Adapted from tkhand tools/guide/render.py (the house line-art renderer named in
cad_plate_spec.md section 13): orthographic projection, a z-buffer for
visibility, one flat tone per face from the key light only, and vector
outlines drawn only where a mesh edge is a silhouette or a crease sharper than
28 degrees and only along the stretch the z-buffer says is visible. Changes
from the reference: float32/int32 buffers, 2x supersampled fills averaged down
to the output grid, plate tone ramps from tk_plot_style, optional per-face
classes (alert) and unlit per-face colours (colour plates), ghost items, and
optional per-pixel posterisation from crease-aware interpolated normals (the
same tone rule; bands follow the true surface instead of the triangulation;
tone changes coincide with inked creases, which still use the true faces).
Every pixel and line comes from repository meshes; nothing is drawn by hand.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import trimesh
from scipy import ndimage

CREASE_DEG = 28.0
DEPTH_EPS = 0.05  # mm
TONES = 4
LIGHT = np.array([-0.45, 0.55, 0.70])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def view_from(direction, up=(0.0, 0.0, 1.0), roll_deg=0.0):
    """Rows: camera right, up, towards-the-viewer. `direction` points from the
    subject to the camera. `roll_deg` turns the picture in its own plane
    (positive turns the up axis towards the right)."""
    back = np.asarray(direction, dtype=float)
    back = back / np.linalg.norm(back)
    right = np.cross(np.asarray(up, dtype=float), back)
    right /= np.linalg.norm(right)
    upv = np.cross(back, right)
    r = math.radians(roll_deg)
    right, upv = math.cos(r) * right + math.sin(r) * upv, -math.sin(r) * right + math.cos(r) * upv
    return np.array([right, upv, back])


@dataclass(eq=False)
class Item:
    mesh: trimesh.Trimesh
    T: np.ndarray
    ramps: tuple = (("#F3F5FB", "#E3E5EB", "#CCCFD4", "#AEB1B6"),)  # list of 4-tone ramps
    face_class: np.ndarray | None = None   # (nf,) index into ramps
    face_rgb: np.ndarray | None = None     # (nf, 3) 0-255 unlit colours (overrides ramps)
    ghost: bool = False
    name: str = ""
    creases: bool = True
    class_outline: bool = False            # ink outline where face_class changes
    pixel_normals: bool = False            # posterise per pixel from crease-aware interpolated normals

    def world_vertices(self):
        return trimesh.transform_points(self.mesh.vertices, self.T)


@dataclass
class Frame:
    w: int            # output pixels
    h: int
    scale: float      # output pixels per model millimetre
    origin: np.ndarray  # camera-space (x, y) of output pixel (0, 0)
    view: np.ndarray

    def cam_to_px(self, cam):
        cam = np.atleast_2d(cam)
        return np.stack([(cam[:, 0] - self.origin[0]) * self.scale,
                         (self.origin[1] - cam[:, 1]) * self.scale], axis=1)

    def project(self, p):
        p = np.atleast_2d(np.asarray(p, dtype=float))
        out = self.cam_to_px(p @ self.view.T)
        return out[0] if out.shape[0] == 1 else out

    def depth(self, p):
        return np.atleast_2d(np.asarray(p, dtype=float)) @ self.view[2]


def corner_normals(mesh, crease_deg=CREASE_DEG):
    """(nf, 3, 3) unit normal at each face corner: the corner-angle-weighted mean of the
    normals of the faces that share the corner's vertex inside the same smooth patch
    (faces joined across edges flatter than `crease_deg`). Patches break at creases, so
    tone changes there coincide with the inked crease lines."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    F = np.asarray(mesh.faces)
    nf = len(F)
    adj = np.asarray(mesh.face_adjacency)
    ok = np.asarray(mesh.face_adjacency_angles) < math.radians(crease_deg)
    a = adj[ok]
    graph = coo_matrix((np.ones(len(a)), (a[:, 0], a[:, 1])), shape=(nf, nf))
    _, comp = connected_components(graph, directed=False)
    keys = comp[:, None].astype(np.int64) * len(mesh.vertices) + F
    uk, inv = np.unique(keys.ravel(), return_inverse=True)
    fn = np.asarray(mesh.face_normals, dtype=float)
    w = np.nan_to_num(np.asarray(mesh.face_angles, dtype=float))
    acc = np.zeros((len(uk), 3))
    np.add.at(acc, inv, (fn[:, None, :] * w[:, :, None]).reshape(-1, 3))
    acc /= np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-12)
    return acc[inv].reshape(nf, 3, 3)


def bbox_cam(items, view, points=None):
    lo = np.full(2, np.inf)
    hi = np.full(2, -np.inf)
    for it in items:
        c = it.world_vertices() @ view.T[:, :2]
        lo = np.minimum(lo, c.min(axis=0))
        hi = np.maximum(hi, c.max(axis=0))
    if points is not None and len(points):
        c = np.asarray(points, dtype=float) @ view.T[:, :2]
        lo = np.minimum(lo, c.min(axis=0))
        hi = np.maximum(hi, c.max(axis=0))
    return lo, hi


def fit_frame(items, view, w, h, fill=0.82, points=None, scale=None, centre=None, bbox=None):
    """Frame of w x h output pixels whose subject bounding box fills `fill` of
    the limiting dimension, centred (or centred on camera-space `centre`)."""
    lo, hi = bbox if bbox is not None else bbox_cam(items, view, points)
    span = np.maximum(hi - lo, 1e-9)
    if scale is None:
        scale = fill * min(w / span[0], h / span[1])
    c = (lo + hi) / 2.0 if centre is None else np.asarray(centre, dtype=float)
    origin = np.array([c[0] - w / 2.0 / scale, c[1] + h / 2.0 / scale])
    return Frame(int(w), int(h), float(scale), origin, view)


def _raster(xy, z, w, h, chunk=1_500_000):
    """Depth and triangle-index buffers (float32/int32) for front-facing
    triangles; xy (n, 3, 2) pixels with positive area, z (n, 3), larger nearer."""
    zbuf = np.full(h * w, -np.inf, dtype=np.float32)
    ibuf = np.full(h * w, -1, dtype=np.int32)
    if not len(xy):
        return zbuf.reshape(h, w), ibuf.reshape(h, w)
    x0 = np.floor(xy[:, :, 0].min(axis=1)).astype(np.int64)
    y0 = np.floor(xy[:, :, 1].min(axis=1)).astype(np.int64)
    bw = np.ceil(xy[:, :, 0].max(axis=1)).astype(np.int64) - x0 + 1
    bh = np.ceil(xy[:, :, 1].max(axis=1)).astype(np.int64) - y0 + 1
    kw = np.maximum(1, np.ceil(np.log2(bw)).astype(np.int64))
    kh = np.maximum(1, np.ceil(np.log2(bh)).astype(np.int64))
    a, b, c = xy[:, 0], xy[:, 1], xy[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    for key in sorted(set(zip(kw.tolist(), kh.tolist()))):
        sel = np.flatnonzero((kw == key[0]) & (kh == key[1]))
        gw, gh = 1 << key[0], 1 << key[1]
        step = max(1, chunk // (gw * gh))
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
            zz = zz[ok].astype(np.float32)
            tri = np.broadcast_to(t[:, None], ok.shape)[ok]
            del px, py, cx, cy, w0, w1, w2, ok
            keep = zz > zbuf[pix]
            pix, zz, tri = pix[keep], zz[keep], tri[keep]
            order = np.argsort(zz, kind="stable")
            zbuf[pix[order]] = zz[order]
            ibuf[pix[order]] = tri[order].astype(np.int32)
    return zbuf.reshape(h, w), ibuf.reshape(h, w)


def _chain(segs):
    if not len(segs):
        return []
    keys = np.round(segs * 8).astype(np.int64)
    ends = {}
    for i, (p, q) in enumerate(keys.tolist()):
        ends.setdefault(tuple(p), []).append(i)
        ends.setdefault(tuple(q), []).append(i)
    used = np.zeros(len(segs), dtype=bool)
    out = []
    for i in range(len(segs)):
        if used[i]:
            continue
        used[i] = True
        line = [segs[i, 0], segs[i, 1]]
        tips = [tuple(keys[i, 0].tolist()), tuple(keys[i, 1].tolist())]
        for side in (1, 0):
            while True:
                nxt = [j for j in ends[tips[side]] if not used[j]]
                if len(nxt) != 1:
                    break
                j = nxt[0]
                used[j] = True
                kp, kq = tuple(keys[j, 0].tolist()), tuple(keys[j, 1].tolist())
                far, tip = (segs[j, 1], kq) if kp == tips[side] else (segs[j, 0], kp)
                if side:
                    line.append(far)
                else:
                    line.insert(0, far)
                tips[side] = tip
        out.append(np.array(line))
    return out


def _thin(line, tol=0.35):
    if len(line) < 3:
        return line
    keep = np.zeros(len(line), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(line) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        p, q = line[i], line[j]
        d = q - p
        n = math.hypot(*d)
        mid = line[i + 1:j]
        if n > 1e-9:
            dist = np.abs(d[0] * (mid[:, 1] - p[1]) - d[1] * (mid[:, 0] - p[0])) / n
        else:
            dist = np.hypot(*(mid - p).T)
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[i + 1 + k] = True
            stack += [(i, i + 1 + k), (i + 1 + k, j)]
    return line[keep]


@dataclass
class Render:
    rgb: np.ndarray            # (h, w, 3) uint8 at output resolution
    frame: Frame
    sil: list = field(default_factory=list)        # polylines, output pixels
    crease: list = field(default_factory=list)
    ghost_sil: list = field(default_factory=list)
    outline: list = field(default_factory=list)    # face-class boundaries
    item_buf: np.ndarray | None = None             # (h*ss, w*ss) int16 item index, -1 ground
    tri_buf: np.ndarray | None = None              # (h*ss, w*ss) int32 face index within item
    ss: int = 2

    @property
    def w(self):
        return self.frame.w

    @property
    def h(self):
        return self.frame.h

    def project(self, p):
        return self.frame.project(p)

    def visible_counts(self, n_items):
        ib = self.item_buf[self.item_buf >= 0]
        return np.bincount(ib.astype(np.int64), minlength=n_items)

    def visible_pixels(self, k):
        """(x, y) output-pixel coordinates of the samples where item k is visible."""
        ys, xs = np.nonzero(self.item_buf == k)
        return np.stack([(xs + 0.5) / self.ss, (ys + 0.5) / self.ss], axis=1)


def render(items, frame, ss=2, crease_deg=CREASE_DEG, depth_eps=DEPTH_EPS, keep_buffers=True,
           edge_pixels_min=0.3):
    W, H = frame.w * ss, frame.h * ss
    s = frame.scale * ss
    org = frame.origin
    view = frame.view

    def to_px(c):
        return np.stack([(c[:, 0] - org[0]) * s, (org[1] - c[:, 1]) * s], axis=1)

    tri_xy, tri_z, tri_col, tri_item, tri_face = [], [], [], [], []
    tri_cn, tri_rid, tri_pix, tables = [], [], [], []
    cams, fronts = [], []
    for k, it in enumerate(items):
        cam = it.world_vertices() @ view.T
        cams.append(cam)
        f = it.mesh.faces
        p = to_px(cam)
        t = p[f]
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        front = area < -1e-9
        fronts.append(front)
        keep = np.flatnonzero(front)
        cn = np.zeros((len(keep), 3, 3), dtype=np.float32)
        rid = np.zeros(len(keep), dtype=np.int32)
        pix = np.zeros(len(keep), dtype=bool)
        if it.face_rgb is not None:
            col = np.asarray(it.face_rgb, dtype=np.float32)[keep]
        else:
            n = np.cross(cam[f[:, 1]] - cam[f[:, 0]], cam[f[:, 2]] - cam[f[:, 0]])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            lit = np.clip(n @ LIGHT, 0.0, 1.0)
            tone = np.minimum(((1.0 - lit) * TONES).astype(np.int64), TONES - 1)
            ramps = it.ramps
            if it.ghost:
                ramps = (("#F9FBFE", "#F3F5F9", "#ECEEF1", "#E4E5E9"),)
            table = np.array([[hex_rgb(hx) for hx in r] for r in ramps], dtype=np.float32)
            cls = np.zeros(len(f), dtype=np.int64) if (it.face_class is None or it.ghost) else np.asarray(it.face_class)
            col = table[cls[keep], tone[keep]]
            rid[:] = len(tables) + cls[keep]
            tables.extend(table)
            if it.pixel_normals:
                cnc = corner_normals(it.mesh, crease_deg) @ (view @ np.asarray(it.T, dtype=float)[:3, :3]).T
                if np.einsum("fj,fj->", cnc.mean(axis=1), n) < 0:   # mirrored transform
                    cnc = -cnc
                cn = cnc[keep][:, ::-1].astype(np.float32)
                pix[:] = True
        tri_xy.append(t[keep][:, ::-1].astype(np.float64))
        tri_z.append(cam[f[keep]][:, ::-1, 2])
        tri_col.append(col)
        tri_item.append(np.full(len(keep), k, dtype=np.int16))
        tri_face.append(keep.astype(np.int32))
        tri_cn.append(cn)
        tri_rid.append(rid)
        tri_pix.append(pix)
    xy = np.vstack(tri_xy)
    z = np.vstack(tri_z)
    del tri_xy, tri_z
    zbuf, ibuf = _raster(xy, z, W, H)
    del z
    col = np.vstack(tri_col)
    titem = np.concatenate(tri_item)
    tface = np.concatenate(tri_face)
    tpix = np.concatenate(tri_pix)
    del tri_col, tri_item, tri_face, tri_pix
    hit = ibuf >= 0
    rgb = np.full((H, W, 3), 255.0, dtype=np.float32)
    rgb[hit] = col[ibuf[hit]]
    if tpix.any():
        _shade_pixels(rgb, ibuf, xy, np.vstack(tri_cn), np.concatenate(tri_rid), tpix,
                      np.array(tables, dtype=np.float32), W)
    del xy, tri_cn, tri_rid
    rgb = rgb.reshape(frame.h, ss, frame.w, ss, 3).mean(axis=(1, 3))
    rgb8 = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    del rgb
    item_buf = np.where(hit, titem[np.maximum(ibuf, 0)], -1).astype(np.int16)
    tri_buf = np.where(hit, tface[np.maximum(ibuf, 0)], -1).astype(np.int32) if keep_buffers else None
    del ibuf, col

    zfar = ndimage.minimum_filter(zbuf, size=3, mode="nearest")
    out = {"sil": [], "crease": [], "ghost": [], "outline": []}
    crease_rad = math.radians(crease_deg)
    for it, cam, front in zip(items, cams, fronts):
        mesh = it.mesh
        edges = mesh.face_adjacency_edges
        pairs = mesh.face_adjacency
        f0, f1 = front[pairs[:, 0]], front[pairs[:, 1]]
        is_sil = f0 != f1
        is_crease = (mesh.face_adjacency_angles > crease_rad) & (f0 | f1) & ~is_sil
        if it.ghost or not it.creases:
            is_crease[:] = False
        is_out = np.zeros(len(pairs), dtype=bool)
        if it.class_outline and it.face_class is not None:
            fc = np.asarray(it.face_class)
            is_out = (fc[pairs[:, 0]] != fc[pairs[:, 1]]) & (f0 | f1) & ~is_sil
            is_crease &= ~is_out
        kind = np.full(len(pairs), -1, dtype=np.int8)
        kind[is_crease] = 1
        kind[is_out] = 2
        kind[is_sil] = 0
        want = kind >= 0
        e = edges[want]
        kd = kind[want]
        if not len(e):
            continue
        p0, p1 = cam[e[:, 0]], cam[e[:, 1]]
        q0, q1 = to_px(p0), to_px(p1)
        n = np.maximum(2, np.ceil(np.hypot(*(q1 - q0).T)).astype(np.int64) + 1)
        n = np.minimum(n, 4000)
        for count in np.unique(n):
            m = n == count
            tt = np.linspace(0.0, 1.0, int(count))[None, :]
            sx = q0[m, 0, None] + (q1[m, 0, None] - q0[m, 0, None]) * tt
            sy = q0[m, 1, None] + (q1[m, 1, None] - q0[m, 1, None]) * tt
            sz = p0[m, 2, None] + (p1[m, 2, None] - p0[m, 2, None]) * tt
            inside = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
            ix = np.clip(sx.astype(np.int64), 0, W - 1)
            iy = np.clip(sy.astype(np.int64), 0, H - 1)
            vis = (sz >= zfar[iy, ix] - depth_eps) & inside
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
            longe = np.hypot(*(seg[:, 1] - seg[:, 0]).T) > edge_pixels_min * ss
            k = kd[m][start[:, 0]]
            if it.ghost:
                out["ghost"].append(seg[longe & (k == 0)])
            else:
                out["sil"].append(seg[longe & (k == 0)])
                out["crease"].append(seg[longe & (k == 1)])
                out["outline"].append(seg[longe & (k == 2)])
    del zfar

    def finish(segs):
        if not segs:
            return []
        segs = [x for x in segs if len(x)]
        if not segs:
            return []
        lines = _chain(np.vstack(segs) / ss)
        return [_thin(ln, 0.35 / ss * 2) for ln in lines]

    r = Render(rgb8, frame, finish(out["sil"]), finish(out["crease"]), finish(out["ghost"]),
               finish(out["outline"]), item_buf if keep_buffers else None, tri_buf, ss)
    r.zbuf = zbuf if keep_buffers else None
    return r


def _shade_pixels(rgb, ibuf, xy, cn, rid, tpix, tables, W, chunk=2_000_000):
    """Posterise each sample of a pixel-normal triangle from its barycentric normal
    (same edge functions as _raster), in place."""
    flat = ibuf.ravel()
    idx = np.flatnonzero(flat >= 0)
    tri = flat[idx]
    m = tpix[tri]
    idx, tri = idx[m], tri[m]
    out = rgb.reshape(-1, 3)
    for s0 in range(0, len(idx), chunk):
        ii, tt = idx[s0:s0 + chunk], tri[s0:s0 + chunk]
        py, px = np.divmod(ii, W)
        cx, cy = px + 0.5, py + 0.5
        a, b, c = xy[tt, 0], xy[tt, 1], xy[tt, 2]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        w0 = (b[:, 0] - cx) * (c[:, 1] - cy) - (b[:, 1] - cy) * (c[:, 0] - cx)
        w1 = (c[:, 0] - cx) * (a[:, 1] - cy) - (c[:, 1] - cy) * (a[:, 0] - cx)
        w2 = area - w0 - w1
        nn = w0[:, None] * cn[tt, 0] + w1[:, None] * cn[tt, 1] + w2[:, None] * cn[tt, 2]
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
        lit = np.clip(nn @ LIGHT, 0.0, 1.0)
        tone = np.minimum(((1.0 - lit) * TONES).astype(np.int64), TONES - 1)
        out[ii] = tables[rid[tt], tone]


def draw(ax, r, sil_pt=0.9, crease_pt=0.5, ghost_pt=0.5, outline_pt=0.5, ink="#15171C",
         crease_colour="#3A4150", ghost_colour="#6A7282", zorder=1):
    """Place a render in `ax` at 1:1 pixels (axes must be r.w x r.h output pixels)."""
    from matplotlib.collections import LineCollection
    ax.imshow(r.rgb, extent=(0, r.w, r.h, 0), interpolation="none", zorder=zorder,
              resample=False)
    common = dict(capstyle="round", joinstyle="round")
    if r.crease:
        ax.add_collection(LineCollection(r.crease, linewidths=crease_pt, colors=crease_colour,
                                         zorder=zorder + 1, **common))
    if r.ghost_sil:
        ax.add_collection(LineCollection(r.ghost_sil, linewidths=ghost_pt, colors=ghost_colour,
                                         zorder=zorder + 1, **common))
    if r.outline:
        ax.add_collection(LineCollection(r.outline, linewidths=outline_pt, colors=ink,
                                         zorder=zorder + 2, **common))
    if r.sil:
        ax.add_collection(LineCollection(r.sil, linewidths=sil_pt, colors=ink,
                                         zorder=zorder + 3, **common))
    ax.set_xlim(0, r.w)
    ax.set_ylim(r.h, 0)
    ax.set_axis_off()
    return ax


def subject_bbox_px(r):
    """Output-pixel bounding box (x0, y0, x1, y1) of the rendered subject."""
    ys, xs = np.nonzero(r.item_buf >= 0)
    return (xs.min() / r.ss, ys.min() / r.ss, (xs.max() + 1) / r.ss, (ys.max() + 1) / r.ss)


def framing_report(r, extra_lines=()):
    """Fill fraction of the limiting dimension and the four margins (fractions)."""
    x0, y0, x1, y1 = subject_bbox_px(r)
    for ln in list(r.sil) + list(extra_lines):
        x0, y0 = min(x0, ln[:, 0].min()), min(y0, ln[:, 1].min())
        x1, y1 = max(x1, ln[:, 0].max()), max(y1, ln[:, 1].max())
    fw, fh = (x1 - x0) / r.w, (y1 - y0) / r.h
    return {"fill_w": round(fw, 4), "fill_h": round(fh, 4), "fill_limiting": round(max(fw, fh), 4),
            "margins": {"left": round(x0 / r.w, 4), "right": round(1 - x1 / r.w, 4),
                        "top": round(y0 / r.h, 4), "bottom": round(1 - y1 / r.h, 4)}}
