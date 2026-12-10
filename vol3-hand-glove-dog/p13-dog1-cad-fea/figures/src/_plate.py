"""Posterised line-art renderer for the Paper 13 CAD plates (fig01, fig10).

A port of the tkhand build-guide renderer (z-buffer fills under vector outlines) to the house plate
spec, cad_plate_spec.md sections 4 to 7:

* orthographic projection only; the camera is a 3x3 matrix whose rows are right, up and towards
  the viewer (house iso view (1, -1, 0.6) with Z up, or a principal elevation);
* the fill is rendered at 2x into a numpy z-buffer and reduced with a 2x2 box filter (no Lanczos),
  so ground pixels are exactly white and nothing is semi-transparent;
* key light only: tone = min(floor((1 - clip(n . L, 0, 1)) x 4), 3) picks one of the four
  TK_PLATE_TONES of the part's ramp; faces cut by a section plane take the flat cap tone;
* outlines are vectors: a mesh edge is drawn where it is a silhouette (one neighbour faces the
  camera, the other does not) or a crease sharper than 28 degrees, and only along the stretch the
  z-buffer says is visible (0.05 mm depth tolerance). Ghost parts get a slate silhouette and no
  creases. Section outlines are the exact plane/mesh intersection.

Geometry comes only from the committed STLs at the pinned dog1 commit (read through git show), plus
plain envelopes (motor cylinders, foot balls) that the calling script builds from cad/parameters.py
values and names as envelopes in its sidecar. Nothing is drawn by hand.
"""
import sys

sys.dont_write_bytecode = True

import io  # noqa: E402
import math  # noqa: E402
from dataclasses import dataclass, field  # noqa: E402
from functools import lru_cache  # noqa: E402

import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy import ndimage  # noqa: E402

import _common as C  # noqa: E402

SPEC = C.tk.PLATE_SPEC
CREASE_DEG = float(SPEC["crease_deg"])
DEPTH_EPS = 0.05          # mm an edge may sit behind the z-buffer and still count as visible
TONES = 4
SS = int(SPEC["supersample"])
LIGHT = np.asarray(SPEC["key_light_camera"], dtype=float)
LIGHT = LIGHT / np.linalg.norm(LIGHT)
RAMPS = ("neutral", "subject", "ghost", "alert", "metal")
CAP = 1 + len(RAMPS) * TONES
DENSE_CLOSE_PT = 0.5      # dense-crease cull: closing radius, points
DENSE_OPEN_PT = 0.6       # dense-crease cull: opening radius, points


def _rgb(hexstr):
    h = hexstr.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


PALETTE = np.array([_rgb(C.P["paper"])] + [_rgb(t) for r in RAMPS for t in C.T[r]] + [_rgb(C.T["cap"][0])],
                   dtype=np.int64)
LINE_STYLE = {   # kind: (colour, width pt, zorder)
    "crease": (C.P["slatedeep"], C.LW["crease"], 2.0),
    "ghost": (C.P["slate"], C.LW["crease"], 2.2),
    "sil": (C.P["ink"], C.LW["silhouette"], 3.0),
    "section": (C.P["ink"], C.LW["silhouette"], 3.2),
}


def unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


def view_matrix(direction, up=(0.0, 0.0, 1.0)):
    """Rows: camera right, camera up, towards the viewer. `direction` points at the viewer."""
    back = unit(direction)
    right = unit(np.cross(np.asarray(up, dtype=float), back))
    return np.array([right, np.cross(back, right), back])


ISO = view_matrix(SPEC["iso_direction"])
LEFT = view_matrix((0.0, 1.0, 0.0))     # left elevation: viewer on +Y, nose (+X) to the left, Z up


# --------------------------------------------------------------------------- geometry
@lru_cache(maxsize=None)
def stl(name):
    """Committed STL `stl/<name>.stl` at the pinned commit, as a processed watertight mesh."""
    blob = C.pinned_bytes("stl/%s.stl" % name)
    mesh = trimesh.load_mesh(io.BytesIO(blob), file_type="stl", process=True)
    if not (mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0):
        raise AssertionError("stl/%s.stl is not a closed outward-wound solid" % name)
    return mesh


@lru_cache(maxsize=None)
def stl_source(name):
    return C.source_record("stl/%s.stl" % name)


def pose(R=None, t=(0.0, 0.0, 0.0)):
    T = np.eye(4)
    if R is not None:
        R = np.asarray(R, dtype=float)
        if np.linalg.det(R) <= 0:
            raise AssertionError("placements must be proper rotations")
        T[:3, :3] = R
    T[:3, 3] = t
    return T


@dataclass(eq=False)
class Item:
    mesh: trimesh.Trimesh
    T: np.ndarray
    ramp: str
    name: str
    source: str           # repository-relative path, or "envelope: ..." for a primitive

    def vertices(self):
        return self.mesh.vertices @ self.T[:3, :3].T + self.T[:3, 3]


@dataclass(eq=False)
class Panel:
    items: list
    view: np.ndarray
    box: tuple                      # (x0, y0, w, h) in canvas pixels
    scale: float = None             # canvas pixels per mm; None fits the items (or window) to `fill`
    fill: float = 0.82
    lift: float = 0.02              # subject centre sits this fraction of the box height above centre
    zclip: float = None             # section: drop everything nearer the viewer than camera z = zclip
    window: tuple = None            # (u0, v0, u1, v1) camera mm framed instead of the item bounds
    cull_dense: bool = False        # drop crease segments inside dense clusters (silhouettes kept)
    dpi: int = C.tk.HERO_DPI


@dataclass(eq=False)
class Render:
    panel: Panel
    rgb: np.ndarray
    lines: dict
    scale: float
    ox: float
    oy: float
    stats: dict = field(default_factory=dict)
    owner: np.ndarray = None        # supersampled buffer: index of the visible item, -1 on the ground
    capped: np.ndarray = None       # supersampled buffer: True where a section cap is visible
    depth: np.ndarray = None        # supersampled buffer: camera z (mm) of the visible surface, -inf on the ground

    def project(self, p):
        """Body-frame mm -> canvas px."""
        c = self.panel.view @ np.asarray(p, dtype=float)
        return (float(self.ox + c[0] * self.scale), float(self.oy - c[1] * self.scale))

    def cam(self, p):
        return self.panel.view @ np.asarray(p, dtype=float)

    def ids(self, names):
        got = [i for i, it in enumerate(self.panel.items) if it.name in names]
        if len(got) != len(set(names)):
            raise AssertionError("unknown item among %s" % sorted(names))
        return got

    def visible(self, names, cap=None):
        """Supersampled mask of the visible pixels of the named items (optionally caps only / no caps)."""
        m = np.isin(self.owner, self.ids(names))
        if cap is not None:
            m &= self.capped == bool(cap)
        return m

    def anchor(self, names, near=None, depth_pt=2.0, cap=None, extra=None):
        """Canvas px of a visible pixel of the named items that lies at least `depth_pt` inside their
        visible region, the one nearest `near` (canvas px); the deepest pixel when `near` is None.
        `extra` (supersampled bool mask) further restricts the region, e.g. to one depth band.
        Returns (xy, depth_pt) so callers can assert that a leader dot sits on the part."""
        m = self.visible(names, cap)
        if extra is not None:
            m = m & extra
        if not m.any():
            raise AssertionError("anchor: %s not visible" % sorted(names))
        pt = SS * self.panel.dpi / 72.0       # supersampled px per point
        d = ndimage.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1] / pt
        x0, y0 = self.panel.box[:2]
        if near is None or not (d >= depth_pt).any():
            k = int(np.argmax(d))
            iy, ix = divmod(k, m.shape[1])
        else:
            ys, xs = np.nonzero(d >= depth_pt)
            bx, by = (near[0] - x0) * SS, (near[1] - y0) * SS
            j = int(np.argmin((xs + 0.5 - bx) ** 2 + (ys + 0.5 - by) ** 2))
            iy, ix = int(ys[j]), int(xs[j])
        return (x0 + (ix + 0.5) / SS, y0 + (iy + 0.5) / SS), float(d[iy, ix])

    def owners_along(self, p0, p1):
        """Names of the items under the straight segment p0 -> p1 (canvas px), in order of first contact."""
        x0, y0 = self.panel.box[:2]
        hb, wb = self.owner.shape
        n = int(math.ceil(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * SS)) + 2
        t = np.linspace(0.0, 1.0, n)
        bx = ((p0[0] + (p1[0] - p0[0]) * t) - x0) * SS
        by = ((p0[1] + (p1[1] - p0[1]) * t) - y0) * SS
        ok = (bx >= 0) & (bx < wb) & (by >= 0) & (by < hb)
        own = self.owner[by[ok].astype(np.int64), bx[ok].astype(np.int64)]
        seen = []
        for i in own.tolist():
            if i >= 0 and self.panel.items[i].name not in seen:
                seen.append(self.panel.items[i].name)
        return seen

    def ground(self, x_lo, y_lo, x_hi, y_hi):
        """True when the canvas-px rectangle holds no visible part pixel of this panel."""
        x0, y0 = self.panel.box[:2]
        hb, wb = self.owner.shape
        a = int(max(0, math.floor((x_lo - x0) * SS)))
        b = int(min(wb, math.ceil((x_hi - x0) * SS)))
        c = int(max(0, math.floor((y_lo - y0) * SS)))
        d = int(min(hb, math.ceil((y_hi - y0) * SS)))
        if a >= b or c >= d:
            return True
        return bool((self.owner[c:d, a:b] < 0).all())


# --------------------------------------------------------------------------- z-buffer
def _raster(xy, z, w, h, zmax=None):
    """Depth and triangle-index buffers. xy (n, 3, 2) pixels with positive winding area, z (n, 3) with
    larger values nearer the viewer. Fragments nearer than `zmax` are discarded (section mode)."""
    zbuf = np.full(h * w, -np.inf, dtype=np.float64)
    ibuf = np.full(h * w, -1, dtype=np.int64)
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
            if zmax is not None:
                ok &= zz <= zmax
            pix = (py * w + px)[ok]
            zz = zz[ok]
            tri = np.broadcast_to(t[:, None], ok.shape)[ok]
            keep = zz > zbuf[pix]
            pix, zz, tri = pix[keep], zz[keep], tri[keep]
            order = np.argsort(zz, kind="stable")   # the nearest fragment is written last and stays
            zbuf[pix[order]] = zz[order]
            ibuf[pix[order]] = tri[order]
    return zbuf.reshape(h, w), ibuf.reshape(h, w)


# --------------------------------------------------------------------------- outlines
def _runs(q0, q1, z0, z1, visible):
    """Visible stretches of segments q0->q1 (buffer px), sampled once per pixel. Returns (m, 2, 2)
    segments and the index of the source segment for each."""
    if not len(q0):
        return np.zeros((0, 2, 2)), np.zeros(0, dtype=np.int64)
    n = np.maximum(2, np.ceil(np.hypot(*(q1 - q0).T)).astype(np.int64) + 1)
    segs, idx = [], []
    for count in np.unique(n):
        m = np.flatnonzero(n == count)
        tt = np.linspace(0.0, 1.0, int(count))[None, :]
        sx = q0[m, 0, None] + (q1[m, 0, None] - q0[m, 0, None]) * tt
        sy = q0[m, 1, None] + (q1[m, 1, None] - q0[m, 1, None]) * tt
        sz = z0[m, None] + (z1[m, None] - z0[m, None]) * tt
        vis = visible(sx, sy, sz)
        padv = np.zeros((len(m), int(count) + 2), dtype=bool)
        padv[:, 1:-1] = vis
        start = np.argwhere(padv[:, 1:-1] & ~padv[:, :-2])
        stop = np.argwhere(padv[:, 1:-1] & ~padv[:, 2:])
        if not len(start):
            continue
        seg = np.stack([np.stack([sx[start[:, 0], start[:, 1]], sy[start[:, 0], start[:, 1]]], axis=1),
                        np.stack([sx[stop[:, 0], stop[:, 1]], sy[stop[:, 0], stop[:, 1]]], axis=1)], axis=1)
        ok = np.hypot(*(seg[:, 1] - seg[:, 0]).T) > 0.3
        segs.append(seg[ok])
        idx.append(m[start[:, 0]][ok])
    if not segs:
        return np.zeros((0, 2, 2)), np.zeros(0, dtype=np.int64)
    return np.vstack(segs), np.concatenate(idx)


def _chain(segs):
    """Join segments (n, 2, 2) that share an end point into polylines; stop at branches."""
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
    """Douglas-Peucker: drop points within `tol` buffer pixels of the simplified line."""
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


def _disk(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return (x * x + y * y) <= r * r


def _dense_mask(segs, w, h, dpi):
    """Canvas-resolution mask of crease clusters: rasterised creases, closed then opened."""
    img = np.zeros((h, w), dtype=bool)
    if len(segs):
        n = np.maximum(2, np.ceil(2.0 * np.hypot(*(segs[:, 1] - segs[:, 0]).T)).astype(np.int64) + 1)
        for count in np.unique(n):
            m = n == count
            tt = np.linspace(0.0, 1.0, int(count))[None, :]
            sx = segs[m, 0, 0, None] + (segs[m, 1, 0, None] - segs[m, 0, 0, None]) * tt
            sy = segs[m, 0, 1, None] + (segs[m, 1, 1, None] - segs[m, 0, 1, None]) * tt
            img[np.clip(sy.astype(np.int64), 0, h - 1), np.clip(sx.astype(np.int64), 0, w - 1)] = True
    rc = max(1, int(round(DENSE_CLOSE_PT * dpi / 72.0)))
    ro = max(1, int(round(DENSE_OPEN_PT * dpi / 72.0)))
    return ndimage.binary_opening(ndimage.binary_closing(img, structure=_disk(rc)), structure=_disk(ro))


def dense_rule(dpi):
    rc = max(1, int(round(DENSE_CLOSE_PT * dpi / 72.0)))
    ro = max(1, int(round(DENSE_OPEN_PT * dpi / 72.0)))
    return ("crease segments whose midpoints fall inside a crease cluster are dropped; clusters are the "
            "rasterised crease segments closed with a %d px disc and opened with a %d px disc at %d dpi "
            "(%.1f pt and %.1f pt); silhouettes and section outlines are never dropped"
            % (rc, ro, dpi, DENSE_CLOSE_PT, DENSE_OPEN_PT))


# --------------------------------------------------------------------------- render
def render(panel):
    x0, y0, w, h = (int(v) for v in panel.box)
    W, H = w * SS, h * SS
    view = np.asarray(panel.view, dtype=float)
    cams = [it.vertices() @ view.T for it in panel.items]
    if panel.window is None:
        allv = np.vstack([c[:, :2] for c in cams])
        lo, hi = allv.min(axis=0), allv.max(axis=0)
    else:
        lo, hi = np.asarray(panel.window[:2], dtype=float), np.asarray(panel.window[2:], dtype=float)
    span = np.maximum(hi - lo, 1e-6)
    s = float(panel.scale) if panel.scale else panel.fill * min(w / span[0], h / span[1])
    mid = 0.5 * (lo + hi)
    ox = x0 + 0.5 * w - mid[0] * s
    oy = y0 + 0.5 * h - panel.lift * h + mid[1] * s

    def to_buf(c):
        return np.stack([(c[:, 0] * s + ox - x0) * SS, (oy - c[:, 1] * s - y0) * SS], axis=1)

    zclip = panel.zclip
    tri_xy, tri_z, tri_col, tri_own, fronts = [], [], [], [], []
    for i_item, (it, cam) in enumerate(zip(panel.items, cams)):
        f = it.mesh.faces
        t = to_buf(cam)[f]
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        front = area < -1e-9    # y runs down in pixels, so a counter-clockwise face has negative area
        fronts.append(front)
        n = np.cross(cam[f[:, 1]] - cam[f[:, 0]], cam[f[:, 2]] - cam[f[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        lit = np.clip(n @ LIGHT, 0.0, 1.0)
        tone = np.minimum(((1.0 - lit) * TONES).astype(np.int64), TONES - 1)
        base = 1 + RAMPS.index(it.ramp) * TONES
        inside = ((t[:, :, 0].max(axis=1) >= 0) & (t[:, :, 0].min(axis=1) < W)
                  & (t[:, :, 1].max(axis=1) >= 0) & (t[:, :, 1].min(axis=1) < H))
        if zclip is not None:
            inside &= cam[f][:, :, 2].min(axis=1) <= zclip
        keep = np.flatnonzero(front & inside)
        tri_xy.append(t[keep][:, ::-1])
        tri_z.append(cam[f[keep]][:, ::-1, 2])
        tri_col.append(base + tone[keep])
        tri_own.append(np.full(len(keep), i_item, dtype=np.int64))
        if zclip is not None and it.ramp != "ghost":
            back = np.flatnonzero((area > 1e-9) & inside)
            tri_xy.append(t[back])
            tri_z.append(cam[f[back]][:, :, 2])
            tri_col.append(np.full(len(back), CAP, dtype=np.int64))
            tri_own.append(np.full(len(back), i_item, dtype=np.int64))
    xy, z = np.vstack(tri_xy), np.vstack(tri_z)
    colour = np.concatenate(tri_col)
    owner_of = np.concatenate(tri_own)
    zbuf, ibuf = _raster(xy, z, W, H, zmax=zclip)
    index = np.where(ibuf >= 0, colour[np.maximum(ibuf, 0)], 0)
    owner = np.where(ibuf >= 0, owner_of[np.maximum(ibuf, 0)], -1).astype(np.int32)
    rgb = PALETTE[index].reshape(h, SS, w, SS, 3).sum(axis=(1, 3))
    rgb = ((rgb + (SS * SS) // 2) // (SS * SS)).astype(np.uint8)

    zvis = zbuf.copy()
    if zclip is not None:
        zvis[index == CAP] = zclip
    zfar = ndimage.minimum_filter(zvis, size=3, mode="nearest")

    def visible(sx, sy, sz):
        inb = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
        ix = np.clip(sx.astype(np.int64), 0, W - 1)
        iy = np.clip(sy.astype(np.int64), 0, H - 1)
        v = inb & (sz >= zfar[iy, ix] - DEPTH_EPS)
        if zclip is not None:
            v &= sz <= zclip + 1e-9
        return v

    def inbox(sx, sy, sz):
        return (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)

    raw = {"sil": [], "crease": [], "ghost": [], "section": []}
    crease_angle = math.radians(CREASE_DEG)
    for it, cam, front in zip(panel.items, cams, fronts):
        mesh = it.mesh
        edges, pairs = mesh.face_adjacency_edges, mesh.face_adjacency
        is_crease = mesh.face_adjacency_angles > crease_angle
        f0, f1 = front[pairs[:, 0]], front[pairs[:, 1]]
        is_sil = f0 != f1
        ghost = it.ramp == "ghost"
        want = is_sil if ghost else (is_sil | (is_crease & (f0 | f1)))
        e = edges[want]
        kind = is_sil[want]
        if len(e):
            p0, p1 = cam[e[:, 0]], cam[e[:, 1]]
            segs, src = _runs(to_buf(p0), to_buf(p1), p0[:, 2], p1[:, 2], visible)
            k = kind[src]
            if ghost:
                raw["ghost"].append(segs[k])
            else:
                raw["sil"].append(segs[k])
                raw["crease"].append(segs[~k])
        if zclip is not None and not ghost:
            cut = trimesh.Trimesh(vertices=cam, faces=mesh.faces, process=False)
            sec = np.asarray(trimesh.intersections.mesh_plane(cut, plane_normal=[0.0, 0.0, 1.0],
                                                              plane_origin=[0.0, 0.0, zclip]))
            if len(sec):
                q0, q1 = to_buf(sec[:, 0]), to_buf(sec[:, 1])
                segs, _ = _runs(q0, q1, sec[:, 0, 2], sec[:, 1, 2], inbox)
                raw["section"].append(segs)

    stats = {"faces": int(sum(len(it.mesh.faces) for it in panel.items)), "scale_px_per_mm": s}
    merged = {k: (np.vstack(v) if v else np.zeros((0, 2, 2))) for k, v in raw.items()}
    if panel.cull_dense and len(merged["crease"]):
        cseg = merged["crease"] / SS
        dense = _dense_mask(cseg, w, h, panel.dpi)
        midp = 0.5 * (cseg[:, 0] + cseg[:, 1])
        hit = dense[np.clip(midp[:, 1].astype(np.int64), 0, h - 1), np.clip(midp[:, 0].astype(np.int64), 0, w - 1)]
        stats["crease_segments_culled"] = int(hit.sum())
        merged["crease"] = merged["crease"][~hit]
    lines = {}
    for k, segs in merged.items():
        stats["%s_segments" % k] = int(len(segs))
        lines[k] = [np.column_stack([x0 + ln[:, 0] / SS, y0 + ln[:, 1] / SS]) for ln in
                    (_thin(c) for c in _chain(segs))]
    out = Render(panel, rgb, lines, s, ox, oy, stats, owner=owner, capped=(index == CAP),
                 depth=zbuf.astype(np.float32))
    out.stats.update(measure(out))
    return out


def measure(r):
    """Subject bounding box (fill and outlines) against the panel box, for the sidecar."""
    x0, y0, w, h = (int(v) for v in r.panel.box)
    mask = (r.rgb != 255).any(axis=2)
    rows, cols = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    if not len(rows):
        return {}
    bx0, bx1, by0, by1 = x0 + cols[0], x0 + cols[-1] + 1, y0 + rows[0], y0 + rows[-1] + 1
    half = 0.5 * C.LW["silhouette"] * r.panel.dpi / 72.0
    for ln in (ln for v in r.lines.values() for ln in v):
        bx0, bx1 = min(bx0, ln[:, 0].min() - half), max(bx1, ln[:, 0].max() + half)
        by0, by1 = min(by0, ln[:, 1].min() - half), max(by1, ln[:, 1].max() + half)
    bw, bh = bx1 - bx0, by1 - by0
    margins = [bx0 - x0, x0 + w - bx1, by0 - y0, y0 + h - by1]
    return {"bbox_px": [round(float(v), 1) for v in (bx0, by0, bx1, by1)],
            "fill_limiting": round(float(max(bw / w, bh / h)), 4),
            "min_margin_frac_of_short_side": round(float(min(margins) / min(w, h)), 4),
            "centre_offset_frac_of_height": round(float(((y0 + h / 2) - (by0 + by1) / 2) / h), 4)}


def compose(renders, size):
    """Paste each panel's non-white pixels onto a white RGB canvas of `size` (W, H)."""
    W, H = size
    canvas = np.full((H, W, 3), 255, dtype=np.uint8)
    for r in renders:
        x0, y0, w, h = (int(v) for v in r.panel.box)
        region = canvas[y0:y0 + h, x0:x0 + w]
        mask = (r.rgb != 255).any(axis=2)
        region[mask] = r.rgb[mask]
    return canvas


# --------------------------------------------------------------------------- figure
def plate_figure(canvas, dpi):
    """Wide house figure with the fill raster mapped 1:1 onto its pixels; data units are canvas px."""
    H, W = canvas.shape[:2]
    if W != int(round(C.tk.WIDE_WIDTH_IN * dpi)):
        raise AssertionError("plate canvas must be 6.5 in wide at %d dpi" % dpi)
    fig, ax = C.tk.tk_figure("wide", H / dpi)
    fig.set_layout_engine("none")
    ax.set_position([0.0, 0.0, 1.0, 1.0])
    ax.set_axis_off()
    ax.imshow(canvas, extent=(0, W, H, 0), interpolation="none", resample=False, origin="upper")
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.set_aspect("auto")
    ax.patch.set_visible(False)   # an invisible axes patch is written with /CA 0; drop it
    return fig, ax


def draw_lines(ax, r):
    from matplotlib.collections import LineCollection
    for kind in ("crease", "ghost", "sil", "section"):
        lines = r.lines.get(kind) or []
        if not lines:
            continue
        colour, lw, z = LINE_STYLE[kind]
        ax.add_collection(LineCollection(lines, colors=[colour], linewidths=[lw], capstyle="round",
                                         joinstyle="round", zorder=z), autolim=False)


def panel_letter(fig, box, size, letter, dx_pt=0.0, dy_pt=-9.0):
    """House panel letter at the top-left corner of a panel box (inside it when dy_pt < 0)."""
    W, H = size
    x0, y0, w, h = box
    sub = fig.add_axes([x0 / W, 1.0 - (y0 + h) / H, w / W, h / H])
    sub.set_axis_off()
    sub.patch.set_visible(False)
    return C.tk.tk_panel_label(sub, letter, dx_pt=dx_pt, dy_pt=dy_pt)


def nice_bar_mm(px_per_mm, width_px, lo=0.15, hi=0.25):
    """Largest 1/2/5 x 10^n mm bar whose length is 15-25 % of `width_px` (else the closest to 20 %)."""
    cands = [m * 10 ** e for e in range(-1, 4) for m in (1, 2, 5)]
    ok = [c for c in cands if lo <= c * px_per_mm / width_px <= hi]
    if ok:
        return max(ok)
    return min(cands, key=lambda c: abs(c * px_per_mm / width_px - 0.2))


def scale_bar(ax, x_right, y, mm, px_per_mm, dpi):
    """Scale bar: 1.2 pt ink bar ending at x_right, 0.6 pt end ticks 3 pt tall, 7 pt label above."""
    pt = dpi / 72.0
    x_left = x_right - mm * px_per_mm
    ax.plot([x_left, x_right], [y, y], color=C.P["ink"], linewidth=C.LW["data"], linestyle="-",
            solid_capstyle="butt", zorder=6)
    half = 0.5 * C.LW["tick_length"] * pt
    for x in (x_left, x_right):
        ax.plot([x, x], [y - half, y + half], color=C.P["ink"], linewidth=C.LW["tick"], linestyle="-",
                solid_capstyle="butt", zorder=6)
    label = ("%g mm" % mm)
    ax.annotate(label, xy=(0.5 * (x_left + x_right), y - half), xycoords="data", xytext=(0.0, 1.5),
                textcoords="offset points", ha="center", va="bottom", fontsize=C.FS["tick"],
                color=C.P["ink"], annotation_clip=False)
    return label
