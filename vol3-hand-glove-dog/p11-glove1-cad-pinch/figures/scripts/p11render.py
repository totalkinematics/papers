"""Orthographic line-art renderer for the Paper 11 plates (Figs 1 and 6).

The algorithm is the house reference renderer's (tkhand, tools/guide/render.py), as
cad_plate_spec.md section 7 asks: orthographic projection, a numpy z-buffer over
front-facing triangles, four posterised tones from the key light only, and ink drawn
only along the stretches of mesh edges that the z-buffer says are visible (silhouettes,
and creases sharper than 28 degrees, with a 0.05 mm depth tolerance).

Changes for the series plates:
- fill tones come from TK_PLATE_TONES, one ramp per item; ghost items get a 0.5 pt
  slate silhouette and no creases (spec section 5);
- an item may carry a per-vertex scalar instead of a ramp: it is interpolated per pixel
  (barycentric) and coloured unlit through a colour map (spec section 10);
- the buffer is rendered at 2x and box-downsampled; the ground stays exactly FFFFFF;
- ink comes back as polylines in final-pixel units and is drawn as vector lines by
  matplotlib (one Line2D per ink class, NaN-separated: no collections, no alpha).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import trimesh
from scipy import ndimage

import p11common as pc

CREASE_DEG = 28.0
DEPTH_EPS = 0.05  # mm
SUPERSAMPLE = 2
TONES = 4
KEY = np.array([-0.45, 0.55, 0.70])
KEY = KEY / np.linalg.norm(KEY)
THIN_TOL = 0.5  # buffer pixels (Douglas-Peucker)
INK_PT = {"sil": 0.9, "crease": 0.5, "ghost": 0.5}
INK_HEX = {"sil": pc.INK, "crease": pc.SLATEDEEP, "ghost": pc.SLATE}


def _rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) / 255.0


RAMPS = {k: np.stack([_rgb(c) for c in v]) for k, v in pc.TONES.items() if len(v) == 4}


def view_matrix(direction, up):
    """Rows: camera right, up and towards-the-viewer axes (orthonormal)."""
    back = np.asarray(direction, float)
    back = back / np.linalg.norm(back)
    right = np.cross(np.asarray(up, float), back)
    right = right / np.linalg.norm(right)
    upv = np.cross(back, right)
    return np.array([right, upv, back])


def elevation_deg(direction, up):
    d = np.asarray(direction, float)
    u = np.asarray(up, float)
    return math.degrees(math.asin(float(d @ u) / (np.linalg.norm(d) * np.linalg.norm(u))))


@dataclass(eq=False)
class Item:
    name: str
    verts: np.ndarray  # (n, 3) world, mm
    faces: np.ndarray  # (m, 3)
    ramp: str = "neutral"  # TK_PLATE_TONES key; ignored when scalar is set
    ghost: bool = False
    scalar: np.ndarray | None = None  # (n,) per-vertex values, coloured unlit
    _adj: tuple | None = field(default=None, repr=False)

    def adjacency(self):
        if self._adj is None:
            m = trimesh.Trimesh(self.verts, self.faces, process=False)
            crease = m.face_adjacency_angles > math.radians(CREASE_DEG)
            self._adj = (np.asarray(m.face_adjacency_edges), np.asarray(m.face_adjacency), crease)
        return self._adj


def mesh_item(name, mesh, xf=None, **kw):
    v = np.asarray(mesh.vertices, float)
    if xf is not None:
        v = v @ np.asarray(xf)[:3, :3].T + np.asarray(xf)[:3, 3]
    return Item(name, v, np.asarray(mesh.faces, np.int64), **kw)


@dataclass
class Camera:
    view: np.ndarray  # 3x3
    scale: float  # final pixels per model mm
    origin: np.ndarray  # camera-space (x, y) of the top-left image corner
    w: int  # final pixels
    h: int
    dpi: float

    def project(self, p):
        """World points -> final pixel coordinates (x right, y down)."""
        c = np.atleast_2d(np.asarray(p, float)) @ self.view.T
        return np.stack([(c[:, 0] - self.origin[0]) * self.scale, (self.origin[1] - c[:, 1]) * self.scale], axis=1)

    def depth(self, p):
        return np.atleast_2d(np.asarray(p, float)) @ self.view[2]

    @property
    def mm_per_in(self):
        return self.dpi / self.scale


def bounds_cam(items, view, points=None):
    """Camera-space (x, y) bounding box of the items' vertices (and extra world points)."""
    xy = [it.verts @ view[:2].T for it in items]
    if points is not None and len(points):
        xy.append(np.asarray(points, float) @ view[:2].T)
    allv = np.vstack(xy)
    return allv.min(axis=0), allv.max(axis=0)


def camera(view, w_in, h_in, dpi, mm_per_in, center_cam):
    """Camera of a w_in x h_in picture at `mm_per_in` model mm per inch, centred on center_cam."""
    w, h = int(round(w_in * dpi)), int(round(h_in * dpi))
    scale = dpi / mm_per_in
    cx, cy = center_cam
    origin = np.array([cx - 0.5 * w / scale, cy + 0.5 * h / scale])
    return Camera(np.asarray(view, float), scale, origin, w, h, float(dpi))


def fit_scale(items, view, w_in, h_in, fill=0.82, points=None):
    """mm per inch so the items' box fills `fill` of the limiting dimension; and the box centre."""
    lo, hi = bounds_cam(items, view, points)
    span = np.maximum(hi - lo, 1e-6)
    mm_per_in = max(span[0] / (fill * w_in), span[1] / (fill * h_in))
    return mm_per_in, 0.5 * (lo + hi)


# --- z-buffer (reference renderer, unchanged apart from dtypes) ---------------------------
def _raster(xy, z, w, h):
    zbuf = np.full(h * w, -np.inf, dtype=np.float64)
    ibuf = np.full(h * w, -1, dtype=np.int64)
    if not len(xy):
        return zbuf.reshape(h, w), ibuf.reshape(h, w)
    x0 = np.floor(xy[:, :, 0].min(axis=1)).astype(np.int64)
    y0 = np.floor(xy[:, :, 1].min(axis=1)).astype(np.int64)
    bw = np.ceil(xy[:, :, 0].max(axis=1)).astype(np.int64) - x0 + 1
    bh = np.ceil(xy[:, :, 1].max(axis=1)).astype(np.int64) - y0 + 1
    kw = np.maximum(1, np.ceil(np.log2(np.maximum(bw, 1))).astype(np.int64))
    kh = np.maximum(1, np.ceil(np.log2(np.maximum(bh, 1))).astype(np.int64))
    a, b, c = xy[:, 0], xy[:, 1], xy[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    onscreen = (x0 < w) & (y0 < h) & (x0 + bw > 0) & (y0 + bh > 0) & (area > 1e-12)
    for key in sorted(set(zip(kw[onscreen].tolist(), kh[onscreen].tolist()))):
        sel = np.flatnonzero(onscreen & (kw == key[0]) & (kh == key[1]))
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


def _thin(line, tol=THIN_TOL):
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
        dist = (np.abs(d[0] * (mid[:, 1] - p[1]) - d[1] * (mid[:, 0] - p[0])) / n if n > 1e-9
                else np.hypot(*(mid - p).T))
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[i + 1 + k] = True
            stack += [(i, i + 1 + k), (i + 1 + k, j)]
    return line[keep]


@dataclass
class Render:
    rgb: np.ndarray  # (h, w, 3) uint8, final pixels
    ink: dict  # class -> list of (k, 2) polylines in final pixels
    cam: Camera
    field: np.ndarray | None  # (H, W) buffer-resolution scalar image (NaN off scalar items)
    item_px: dict  # item name -> visible final-pixel count
    stats: dict
    owner: np.ndarray | None = None  # (h, w) int: item index seen at each final pixel's centre sample, -1 = ground
    names: list | None = None  # item names, indexed by owner
    depth: np.ndarray | None = None  # (h, w) float32 camera depth at the same samples (-inf = ground)

    def owner_of(self, *names_or_prefixes, ghost_ok=False):
        """Boolean final-pixel mask of the items whose names match (exact or prefix + '*')."""
        keep = np.zeros(len(self.names) + 1, dtype=bool)
        for k, n in enumerate(self.names):
            for pat in names_or_prefixes:
                if (pat.endswith("*") and n.startswith(pat[:-1])) or n == pat:
                    keep[k] = True
        return keep[self.owner]  # owner -1 indexes the trailing False


def render(items, cam, cmap=None, norm=None, ss=SUPERSAMPLE):
    """Render items through cam. Scalar items need cmap(norm(v)) -> RGBA."""
    W, H = cam.w * ss, cam.h * ss
    s = cam.scale * ss

    def to_px(c):
        return np.stack([(c[:, 0] - cam.origin[0]) * s, (cam.origin[1] - c[:, 1]) * s], axis=1)

    tri_xy, tri_z, tri_rgb, tri_sc, tri_item = [], [], [], [], []
    cams, fronts = [], []
    for k, it in enumerate(items):
        c = it.verts @ cam.view.T
        cams.append(c)
        p = to_px(c)
        f = it.faces
        t = p[f]
        a, b, cc = t[:, 0], t[:, 1], t[:, 2]
        area = (b[:, 0] - a[:, 0]) * (cc[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (cc[:, 0] - a[:, 0])
        front = area < -1e-9
        fronts.append(front)
        keep = np.flatnonzero(front)
        tri_xy.append(t[keep][:, ::-1])
        tri_z.append(c[f[keep]][:, ::-1, 2])
        if it.scalar is not None:
            tri_rgb.append(np.zeros((len(keep), 3), np.float32))
            tri_sc.append(np.asarray(it.scalar, float)[f[keep]][:, ::-1])
        else:
            n = np.cross(c[f[keep, 1]] - c[f[keep, 0]], c[f[keep, 2]] - c[f[keep, 0]])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            lit = np.clip(n @ KEY, 0.0, 1.0)
            tone = np.minimum(((1.0 - lit) * TONES).astype(np.int64), TONES - 1)
            tri_rgb.append(RAMPS[it.ramp][tone])
            tri_sc.append(np.full((len(keep), 3), np.nan))
        tri_item.append(np.full(len(keep), k, np.int64))
    xy, z = np.vstack(tri_xy), np.vstack(tri_z)
    rgbs, scs, owner = np.vstack(tri_rgb), np.vstack(tri_sc), np.concatenate(tri_item)
    zbuf, ibuf = _raster(xy, z, W, H)

    img = np.ones((H, W, 3), np.float32)
    hit = ibuf >= 0
    tix = ibuf[hit]
    img[hit] = rgbs[tix]
    field = None
    isc = np.isfinite(scs[:, 0])
    if isc.any():
        sel = hit.copy()
        sel[hit] = isc[tix]
        iy, ix = np.nonzero(sel)
        t = ibuf[iy, ix]
        pxc, pyc = ix + 0.5, iy + 0.5
        A, B, C = xy[t, 0], xy[t, 1], xy[t, 2]
        area = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
        w0 = (B[:, 0] - pxc) * (C[:, 1] - pyc) - (B[:, 1] - pyc) * (C[:, 0] - pxc)
        w1 = (C[:, 0] - pxc) * (A[:, 1] - pyc) - (C[:, 1] - pyc) * (A[:, 0] - pxc)
        w0, w1 = np.clip(w0 / area, 0, 1), np.clip(w1 / area, 0, 1)
        w2 = np.clip(1.0 - w0 - w1, 0, 1)
        v = w0 * scs[t, 0] + w1 * scs[t, 1] + w2 * scs[t, 2]
        img[iy, ix] = np.asarray(cmap(norm(v)))[:, :3]
        field = np.full((H, W), np.nan, np.float32)
        field[iy, ix] = v
    # box filter to final size, ground exactly white
    small = img.reshape(cam.h, ss, cam.w, ss, 3).mean(axis=(1, 3))
    rgb = np.clip(np.round(small * 255.0), 0, 255).astype(np.uint8)

    item_px = {}
    cnt = np.bincount(owner[tix], minlength=len(items)) / float(ss * ss)
    for k, it in enumerate(items):
        item_px[it.name] = item_px.get(it.name, 0.0) + float(cnt[k])

    # ink
    zfar = ndimage.minimum_filter(zbuf, size=3, mode="nearest")
    ink = {"sil": [], "crease": [], "ghost": []}
    for it, c, front in zip(items, cams, fronts):
        edges, pairs, is_crease = it.adjacency()
        if not len(edges):
            continue
        f0, f1 = front[pairs[:, 0]], front[pairs[:, 1]]
        is_sil = f0 != f1
        want = is_sil if it.ghost else (is_sil | (is_crease & (f0 | f1)))
        e = edges[want]
        kind = is_sil[want]
        if not len(e):
            continue
        p0, p1 = c[e[:, 0]], c[e[:, 1]]
        q0, q1 = to_px(p0), to_px(p1)
        n = np.maximum(2, np.ceil(np.hypot(*(q1 - q0).T)).astype(np.int64) + 1)
        for count in np.unique(n):
            m = n == count
            tt = np.linspace(0.0, 1.0, int(count))[None, :]
            sx = q0[m, 0, None] + (q1[m, 0, None] - q0[m, 0, None]) * tt
            sy = q0[m, 1, None] + (q1[m, 1, None] - q0[m, 1, None]) * tt
            sz = p0[m, 2, None] + (p1[m, 2, None] - p0[m, 2, None]) * tt
            inside = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
            ix = np.clip(sx.astype(np.int64), 0, W - 1)
            iy = np.clip(sy.astype(np.int64), 0, H - 1)
            vis = inside & (sz >= zfar[iy, ix] - DEPTH_EPS)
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
            long_enough = np.hypot(*(seg[:, 1] - seg[:, 0]).T) > 0.3
            kk = kind[m][start[:, 0]]
            if it.ghost:
                ink["ghost"].append(seg[long_enough & kk])
            else:
                ink["sil"].append(seg[long_enough & kk])
                ink["crease"].append(seg[long_enough & ~kk])
    out = {}
    for cls, segs in ink.items():
        segs = [x for x in segs if len(x)]
        lines = _chain(np.vstack(segs)) if segs else []
        out[cls] = [_thin(ln) / ss for ln in lines]
    stats = {"triangles": int(len(xy)), "buffer_px": [W, H], "final_px": [cam.w, cam.h],
             "ink_polylines": {k: len(v) for k, v in out.items()}}
    c0 = ss // 2
    ib = ibuf[c0::ss, c0::ss]
    own = np.where(ib >= 0, owner[np.maximum(ib, 0)], -1).astype(np.int32)
    dep = zbuf[c0::ss, c0::ss].astype(np.float32)
    return Render(rgb, out, cam, field, item_px, stats, own, [it.name for it in items], dep)


def ground_ok(rgb):
    """Corner pixels exactly FFFFFF."""
    return all(int(v) == 255 for v in np.concatenate([rgb[0, 0], rgb[0, -1], rgb[-1, 0], rgb[-1, -1]]))


def draw(fig, r, x_in, y_in, zorder=1.0):
    """Place a render at its exact size (lower-left corner in figure inches); returns the axes.
    Axes data units are final pixels with y down, so cam.project() output plots directly."""
    import p11plot as pp
    w_in, h_in = r.cam.w / r.cam.dpi, r.cam.h / r.cam.dpi
    ax = pp.add_axes_in(fig, x_in, y_in, w_in, h_in)
    ax.imshow(r.rgb, extent=(0, r.cam.w, r.cam.h, 0), interpolation="none", aspect="auto", zorder=zorder)
    ax.set_xlim(0, r.cam.w)
    ax.set_ylim(r.cam.h, 0)
    ax.set_axis_off()
    for cls, zo in (("ghost", 0.1), ("crease", 0.2), ("sil", 0.3)):
        polyline(ax, r.ink[cls], INK_PT[cls], INK_HEX[cls], zorder + zo)
    return ax


def polyline(ax, lines, lw, color, zorder, dashes=None):
    """Many polylines as one Line2D (NaN-separated); round caps and joins; no alpha."""
    if not lines:
        return None
    parts = []
    for ln in lines:
        parts.append(ln)
        parts.append(np.array([[np.nan, np.nan]]))
    xy = np.vstack(parts)
    kw = dict(color=color, lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=zorder,
              clip_on=False)
    if dashes is None:
        kw["linestyle"] = "-"
    else:
        kw.update(linestyle=(0, dashes), dash_capstyle="butt")
    return ax.plot(xy[:, 0], xy[:, 1], **kw)[0]
