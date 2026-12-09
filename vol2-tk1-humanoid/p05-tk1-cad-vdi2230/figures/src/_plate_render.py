"""House line-art plate renderer for the P05 plates (cad_plate_spec.md sections 4 to 8).

A numpy port of the reference algorithm in `tkhand/tools/guide/render.py`:

* orthographic projection along the house iso view (1, -1, 0.6) with +z up;
* a z-buffer rasteriser that samples pixel centres (depth grows towards the viewer);
* four posterised tones from the key light alone: lit = clip(n . L_key, 0, 1), tone = min(floor((1 - lit) * 4), 3);
* silhouettes (a front face against a back face) and creases (dihedral angle above 28 degrees, at least one face
  towards the viewer), each inked only along the stretch the z-buffer says is visible: a sample counts when its depth
  is no more than DEPTH_EPS = 0.05 mm behind the farthest depth in its 3 x 3 pixel neighbourhood;
* visible runs chained into polylines (endpoints keyed at 1/8 px, chains stop at branches) and thinned with
  Douglas-Peucker at 0.35 px.

What differs from the reference, and why:

* ink colour is tkink 15171C (the reference inks in 141414), and tones come from TK_PLATE_TONES;
* every triangle is rasterised, front and back, and a back face seen through an opening is shaded with its normal
  turned to the viewer; on the closed solids drawn here no back face is ever visible, so tones are unchanged;
* chains whose connected line network spans less than `min_extent_px` are dropped before drawing. At plate scale a
  2 to 5 mm feature (a screw hole, a chamfer) is a fraction of a point across, smaller than the 0.9 pt silhouette that
  would outline it, and would print as a blot. The fill still shows it. The threshold is recorded in the sidecar.

No randomness anywhere: the same inputs give the same pixels and the same polylines.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

VIEW = (1.0, -1.0, 0.6)          # robot/cad/lib/render.py VIEWS["iso"]; cad_plate_spec.md section 8
KEY_CAMERA = (-0.45, 0.55, 0.70)  # cad_plate_spec.md section 6, key light in camera space
CREASE_DEG = 28.0                 # cad_plate_spec.md section 7
DEPTH_EPS = 0.05                  # mm, cad_plate_spec.md section 7
TONES = 4
CHAIN_QUANT_PX = 0.125
THIN_TOL_PX = 0.35
MIN_SEG_PX = 0.3


class Camera:
    """House iso camera: rows of R are the screen right, screen up and towards-viewer axes (right-handed)."""

    def __init__(self, view=VIEW, world_up=(0.0, 0.0, 1.0)):
        back = np.asarray(view, dtype=np.float64)
        back /= np.linalg.norm(back)
        right = np.cross(-back, np.asarray(world_up, dtype=np.float64))
        right /= np.linalg.norm(right)
        up = np.cross(right, -back)
        self.view = tuple(float(v) for v in view)
        self.back, self.right, self.up = back, right, up
        self.R = np.vstack([right, up, back])
        key = np.asarray(KEY_CAMERA, dtype=np.float64)
        self.key = key / np.linalg.norm(key)
        self.elevation_deg = math.degrees(math.asin(back[2]))

    def to_camera(self, pts) -> np.ndarray:
        """(n, 3) world mm -> (n, 3) camera mm: screen x, screen y, depth (larger is nearer)."""
        return np.asarray(pts, dtype=np.float64) @ self.R.T


# ----------------------------------------------------------------------------------------------- rasteriser
def raster(P: np.ndarray, F: np.ndarray, w: int, h: int, budget: int = 3_000_000):
    """Z-buffer of triangles F over vertices P (buffer px: x right, y down; depth in mm, larger nearer).

    Returns (zbuf, ibuf): (h, w) float64 depth with -inf on background, and (h, w) int64 triangle index, -1 on
    background. A pixel belongs to a triangle when its centre (i + 0.5, j + 0.5) lies inside it (edges inclusive);
    the nearest triangle wins, ties go to the later triangle, so the result is deterministic.
    """
    zbuf = np.full(h * w, -np.inf)
    ibuf = np.full(h * w, -1, dtype=np.int64)
    if len(F) == 0:
        return zbuf.reshape(h, w), ibuf.reshape(h, w)
    T = P[F]                                            # (m, 3, 3)
    x, y, z = T[:, :, 0], T[:, :, 1], T[:, :, 2]
    ix0 = np.maximum(np.ceil(x.min(1) - 0.5), 0).astype(np.int64)
    ix1 = np.minimum(np.floor(x.max(1) - 0.5), w - 1).astype(np.int64)
    iy0 = np.maximum(np.ceil(y.min(1) - 0.5), 0).astype(np.int64)
    iy1 = np.minimum(np.floor(y.max(1) - 0.5), h - 1).astype(np.int64)
    bw, bh = ix1 - ix0 + 1, iy1 - iy0 + 1
    d = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    live = (bw > 0) & (bh > 0) & (np.abs(d) > 1e-12)
    idx_all = np.nonzero(live)[0]
    if len(idx_all) == 0:
        return zbuf.reshape(h, w), ibuf.reshape(h, w)
    kw = np.ceil(np.log2(bw[idx_all])).astype(np.int64)
    kh = np.ceil(np.log2(bh[idx_all])).astype(np.int64)
    cls = kw * 64 + kh
    order = np.argsort(cls, kind="stable")
    cls_sorted = cls[order]
    bounds = np.r_[0, np.nonzero(np.diff(cls_sorted))[0] + 1, len(order)]
    for b0, b1 in zip(bounds[:-1], bounds[1:]):
        c = int(cls_sorted[b0])
        gw, gh = 1 << (c // 64), 1 << (c % 64)
        members = idx_all[order[b0:b1]]
        step = max(1, budget // (gw * gh))
        ax_ = np.arange(gw)[None, None, :]
        ay_ = np.arange(gh)[None, :, None]
        for s0 in range(0, len(members), step):
            tid = members[s0:s0 + step]
            X = ix0[tid][:, None, None] + ax_
            Y = iy0[tid][:, None, None] + ay_
            valid = (X <= ix1[tid][:, None, None]) & (Y <= iy1[tid][:, None, None])
            px, py = X + 0.5, Y + 0.5
            x0, y0 = x[tid, 0][:, None, None], y[tid, 0][:, None, None]
            ex1, ey1 = (x[tid, 1] - x[tid, 0])[:, None, None], (y[tid, 1] - y[tid, 0])[:, None, None]
            ex2, ey2 = (x[tid, 2] - x[tid, 0])[:, None, None], (y[tid, 2] - y[tid, 0])[:, None, None]
            dd = d[tid][:, None, None]
            l1 = ((px - x0) * ey2 - ex2 * (py - y0)) / dd
            l2 = (ex1 * (py - y0) - (px - x0) * ey1) / dd
            l0 = 1.0 - l1 - l2
            eps = -1e-9
            inside = valid & (l0 >= eps) & (l1 >= eps) & (l2 >= eps)
            if not inside.any():
                continue
            zz = (l0 * z[tid, 0][:, None, None] + l1 * z[tid, 1][:, None, None] + l2 * z[tid, 2][:, None, None])
            pix = (Y * w + X)[inside]
            zz = zz[inside]
            tt = np.broadcast_to(tid[:, None, None], inside.shape)[inside]
            keep = zz > zbuf[pix]
            if not keep.any():
                continue
            pix, zz, tt = pix[keep], zz[keep], tt[keep]
            o = np.lexsort((zz, pix))
            ps = pix[o]
            last = np.r_[ps[1:] != ps[:-1], True]
            sel = o[last]
            zbuf[pix[sel]] = zz[sel]
            ibuf[pix[sel]] = tt[sel]
    return zbuf.reshape(h, w), ibuf.reshape(h, w)


def face_normals(C: np.ndarray, F: np.ndarray) -> np.ndarray:
    """Unit normals of triangles F over camera-space vertices C (outward winding gives +z towards the viewer)."""
    a, b, c = C[F[:, 0]], C[F[:, 1]], C[F[:, 2]]
    n = np.cross(b - a, c - a)
    L = np.linalg.norm(n, axis=1)
    L[L == 0] = 1.0
    return n / L[:, None]


def face_tones(normals: np.ndarray, cam: Camera) -> np.ndarray:
    """Posterised tone index 0..3 per face from the key light alone (back faces turned to the viewer)."""
    n = normals.copy()
    n[n[:, 2] < 0] *= -1.0
    lit = np.clip(n @ cam.key, 0.0, 1.0)
    return np.minimum(np.floor((1.0 - lit) * TONES), TONES - 1).astype(np.int64)


# ----------------------------------------------------------------------------------------------- edges
def feature_edges(F: np.ndarray, normals: np.ndarray, crease_deg: float = CREASE_DEG, creases: np.ndarray | None = None):
    """Candidate ink edges of a welded triangle soup.

    Returns (edges (k, 2) vertex indices, kind (k,) 0 = silhouette or open boundary, 1 = crease). `creases` is an
    optional per-face boolean: only faces where it is True may contribute creases (ghost geometry draws none).
    """
    m = len(F)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
    fid = np.tile(np.arange(m, dtype=np.int64), 3)
    e.sort(axis=1)
    nv = int(e.max()) + 1 if len(e) else 1
    key = e[:, 0] * nv + e[:, 1]
    o = np.argsort(key, kind="stable")
    ks = key[o]
    front = normals[:, 2] > 0.0
    starts = np.r_[0, np.nonzero(ks[1:] != ks[:-1])[0] + 1]
    runs = np.diff(np.r_[starts, len(ks)])
    # open boundary: an edge used by one face only
    single = starts[runs == 1]
    b_edges = e[o[single]]
    b_face = fid[o[single]]
    # shared edges: consecutive pairs inside a run
    pair = np.nonzero(ks[1:] == ks[:-1])[0]
    f0, f1 = fid[o[pair]], fid[o[pair + 1]]
    s_edges = e[o[pair]]
    sil = front[f0] != front[f1]
    cos_t = math.cos(math.radians(crease_deg))
    dot = np.einsum("ij,ij->i", normals[f0], normals[f1])
    crease = (dot < cos_t) & (front[f0] | front[f1]) & ~sil
    if creases is not None:
        crease &= creases[f0] & creases[f1]
    del b_face
    edges = np.concatenate([b_edges, s_edges[sil], s_edges[crease]])
    kind = np.concatenate([np.zeros(len(b_edges), np.int64), np.zeros(int(sil.sum()), np.int64),
                           np.ones(int(crease.sum()), np.int64)])
    return edges, kind


def visible_segments(P: np.ndarray, edges: np.ndarray, kind: np.ndarray, zbuf: np.ndarray, eps: float = DEPTH_EPS):
    """Visible runs of each edge over vertices P (buffer px, depth mm) against zbuf.

    Returns (segs (k, 2, 2) buffer px, kind (k,)). An edge is sampled at least once per pixel; a sample is visible when
    its depth is no more than `eps` behind the farthest depth of its 3 x 3 neighbourhood.
    """
    if len(edges) == 0:
        return np.zeros((0, 2, 2)), np.zeros(0, np.int64)
    h, w = zbuf.shape
    zfar = ndimage.minimum_filter(zbuf, size=3, mode="nearest")
    A, B = P[edges[:, 0]], P[edges[:, 1]]
    dxy = B[:, :2] - A[:, :2]
    L = np.hypot(dxy[:, 0], dxy[:, 1])
    n = np.maximum(2, np.ceil(L).astype(np.int64) + 1)
    out_s, out_k = [], []
    # chunk to bound memory
    ne = len(edges)
    csum = np.cumsum(n)
    lim = 4_000_000
    e0 = 0
    while e0 < ne:
        base = csum[e0 - 1] if e0 else 0
        e1 = int(np.searchsorted(csum, base + lim, side="right"))
        e1 = max(e1, e0 + 1)
        e1 = min(e1, ne)
        nn = n[e0:e1]
        idx = np.repeat(np.arange(e0, e1), nn)
        first = np.r_[0, np.cumsum(nn)[:-1]]
        off = np.arange(int(nn.sum())) - np.repeat(first, nn)
        t = off / (n[idx] - 1)
        sx = A[idx, 0] + t * dxy[idx, 0]
        sy = A[idx, 1] + t * dxy[idx, 1]
        sz = A[idx, 2] + t * (B[idx, 2] - A[idx, 2])
        ix = np.clip(np.floor(sx).astype(np.int64), 0, w - 1)
        iy = np.clip(np.floor(sy).astype(np.int64), 0, h - 1)
        vis = sz >= zfar[iy, ix] - eps
        is_first = off == 0
        is_last = off == n[idx] - 1
        prev_vis = np.r_[False, vis[:-1]]
        next_vis = np.r_[vis[1:], False]
        start = vis & (is_first | ~prev_vis)
        end = vis & (is_last | ~next_vis)
        si, ei = np.nonzero(start)[0], np.nonzero(end)[0]
        eid = idx[si]
        ta, tb = t[si], t[ei]
        pa = A[eid, :2] + ta[:, None] * dxy[eid]
        pb = A[eid, :2] + tb[:, None] * dxy[eid]
        # whole visible edges keep their exact endpoints so chains join
        whole = (ta == 0.0) & (tb == 1.0)
        pa[whole] = A[eid[whole], :2]
        pb[whole] = B[eid[whole], :2]
        seg = np.stack([pa, pb], axis=1)
        ln = np.hypot(*(pb - pa).T)
        ok = ln > MIN_SEG_PX
        out_s.append(seg[ok])
        out_k.append(kind[eid[ok]])
        e0 = e1
    return np.concatenate(out_s), np.concatenate(out_k)


def component_filter(segs: np.ndarray, min_extent_px: float, quant: float = CHAIN_QUANT_PX) -> np.ndarray:
    """Boolean mask keeping segments whose connected line network spans at least `min_extent_px` (bbox diagonal)."""
    if len(segs) == 0 or min_extent_px <= 0:
        return np.ones(len(segs), bool)
    pts = segs.reshape(-1, 2)
    key = np.round(pts / quant).astype(np.int64)
    _, node = np.unique(key, axis=0, return_inverse=True)
    node = node.reshape(-1, 2)
    nn = int(node.max()) + 1
    g = coo_matrix((np.ones(len(node)), (node[:, 0], node[:, 1])), shape=(nn, nn))
    _, lab = connected_components(g, directed=False)
    sl = lab[node[:, 0]]
    nl = int(lab.max()) + 1
    big = np.full(nl, np.inf)
    lo_x, lo_y, hi_x, hi_y = big.copy(), big.copy(), -big, -big
    for k in range(2):
        np.minimum.at(lo_x, sl, segs[:, k, 0])
        np.minimum.at(lo_y, sl, segs[:, k, 1])
        np.maximum.at(hi_x, sl, segs[:, k, 0])
        np.maximum.at(hi_y, sl, segs[:, k, 1])
    ext = np.hypot(hi_x - lo_x, hi_y - lo_y)
    return ext[sl] >= min_extent_px


def chain(segs: np.ndarray, quant: float = CHAIN_QUANT_PX) -> list[np.ndarray]:
    """Join segments that share endpoints (keyed at `quant` px) into polylines; chains stop at branch points."""
    if len(segs) == 0:
        return []
    pts = segs.reshape(-1, 2)
    key = np.round(pts / quant).astype(np.int64)
    uniq, node = np.unique(key, axis=0, return_inverse=True)
    node = node.reshape(-1, 2)
    keep = node[:, 0] != node[:, 1]
    node = node[keep]
    coords = uniq.astype(np.float64) * quant
    ns = len(node)
    nn = len(uniq)
    ends = node.ravel()
    seg_of = np.repeat(np.arange(ns), 2)
    o = np.argsort(ends, kind="stable")
    ends_s, segs_s = ends[o], seg_of[o]
    ptr = np.searchsorted(ends_s, np.arange(nn + 1))
    deg = np.diff(ptr)
    used = np.zeros(ns, bool)
    lines: list[np.ndarray] = []
    node_l = node.tolist()
    segs_l = segs_s.tolist()
    ptr_l = ptr.tolist()
    deg_l = deg.tolist()

    def walk(start_node: int, s: int) -> list[int]:
        path = [start_node]
        cur = start_node
        while True:
            used[s] = True
            a, b = node_l[s]
            nxt = b if a == cur else a
            path.append(nxt)
            cur = nxt
            if deg_l[cur] != 2:
                return path
            s2 = -1
            for j in range(ptr_l[cur], ptr_l[cur + 1]):
                cand = segs_l[j]
                if not used[cand]:
                    s2 = cand
                    break
            if s2 < 0:
                return path
            s = s2

    for v in range(nn):
        if deg_l[v] == 2 or deg_l[v] == 0:
            continue
        for j in range(ptr_l[v], ptr_l[v + 1]):
            s = segs_l[j]
            if not used[s]:
                lines.append(coords[walk(v, s)])
    for s in range(ns):
        if not used[s]:
            lines.append(coords[walk(node_l[s][0], s)])
    return lines


def thin(line: np.ndarray, tol: float = THIN_TOL_PX) -> np.ndarray:
    """Douglas-Peucker simplification of one polyline."""
    n = len(line)
    if n <= 2:
        return line
    keep = np.zeros(n, bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a = line[i]
        seg = line[j] - a
        p = line[i + 1:j] - a
        L = math.hypot(seg[0], seg[1])
        if L < 1e-12:
            dist = np.hypot(p[:, 0], p[:, 1])
        else:
            dist = np.abs(seg[0] * p[:, 1] - seg[1] * p[:, 0]) / L
        k = int(np.argmax(dist))
        if dist[k] > tol:
            m = i + 1 + k
            keep[m] = True
            stack.append((i, m))
            stack.append((m, j))
    return line[keep]


def polylines(segs: np.ndarray) -> list[np.ndarray]:
    return [thin(l) for l in chain(segs)]


# ----------------------------------------------------------------------------------------------- geometry helpers
def clip_below(V: np.ndarray, F: np.ndarray, zc: float, weld: float = 1e-4):
    """Keep the part of a triangle mesh at or below the plane z = zc (exact triangle clipping, re-welded)."""
    T = V[F]
    below = T[:, :, 2] <= zc
    nb = below.sum(1)
    out = [T[nb == 3]]
    for want in (1, 2):
        sel = T[nb == want]
        bsel = below[nb == want]
        if len(sel) == 0:
            continue
        # rotate each triangle so the odd vertex comes first (keeps winding)
        odd = np.argmax(bsel if want == 1 else ~bsel, axis=1)
        r = np.stack([np.roll(np.arange(3), -k) for k in range(3)])[odd]
        S = np.take_along_axis(sel, r[:, :, None], axis=1)
        a, b, c = S[:, 0], S[:, 1], S[:, 2]

        def cut(p, q):
            t = (zc - p[:, 2]) / (q[:, 2] - p[:, 2])
            return p + t[:, None] * (q - p)

        ab, ac = cut(a, b), cut(a, c)
        if want == 1:                       # a below, b and c above: one triangle
            out.append(np.stack([a, ab, ac], axis=1))
        else:                               # a above, b and c below: a quad, two triangles
            out.append(np.stack([ab, b, c], axis=1))
            out.append(np.stack([ab, c, ac], axis=1))
    T2 = np.concatenate(out)
    flat = T2.reshape(-1, 3)
    key = np.round(flat / weld).astype(np.int64)
    uniq, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    V2 = flat[first]
    F2 = inv.reshape(-1, 3)
    ok = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 0] != F2[:, 2])
    return V2, F2[ok]


# ----------------------------------------------------------------------------------------------- panels
INK_ROBOT_SIL, INK_ROBOT_CREASE, INK_GHOST_SIL = 0, 1, 2


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


class Panel:
    """One orthographic view of a set of solids, drawn into a shared buffer.

    Buffer pixels: gx = ax + k * screen_x_mm, gy = ay - k * screen_y_mm (y grows downwards). `parts` is a list of
    (V world mm, F local triangles, ramp name, ghost flag). Ghost parts get silhouettes only. The panel keeps its
    z-buffer so overlays (fastener dots, trace lines) can be depth-tested against the same surfaces.
    """

    def __init__(self, parts, cam: Camera, k: float, ax: float, ay: float, tones: dict, min_extent_px: float,
                 pad: int = 4, budget: int = 3_000_000):
        self.cam, self.k, self.ax, self.ay = cam, float(k), float(ax), float(ay)
        ramps = sorted({p[2] for p in parts})
        pal = np.array([[hex_rgb(t) for t in tones[r]] for r in ramps], dtype=np.uint8)   # (n_ramps, 4, 3)
        Vs, Fs, ramp_f, voffs, foffs = [], [], [], [], []
        vo = fo = 0
        for V, F, ramp, ghost in parts:
            Vs.append(np.asarray(V, dtype=np.float64))
            Fs.append(np.asarray(F, dtype=np.int64) + vo)
            ramp_f.append(np.full(len(F), ramps.index(ramp), dtype=np.int64))
            voffs.append(vo)
            foffs.append(fo)
            vo += len(V)
            fo += len(F)
        V = np.vstack(Vs)
        F = np.vstack(Fs)
        ramp_f = np.concatenate(ramp_f)
        del Vs, Fs
        C = cam.to_camera(V)
        del V
        gx = self.ax + self.k * C[:, 0]
        gy = self.ay - self.k * C[:, 1]
        self.x0 = int(math.floor(gx.min())) - pad
        self.y0 = int(math.floor(gy.min())) - pad
        self.w = int(math.ceil(gx.max())) + pad - self.x0
        self.h = int(math.ceil(gy.max())) + pad - self.y0
        P = np.column_stack([gx - self.x0, gy - self.y0, C[:, 2]])
        del gx, gy
        self.zbuf, ibuf = raster(P, F, self.w, self.h, budget)
        normals = face_normals(C, F)
        del C
        tone = face_tones(normals, cam)
        self.mask = ibuf >= 0
        self.rgb = np.full((self.h, self.w, 3), 255, dtype=np.uint8)
        self.rgb[self.mask] = pal[ramp_f[ibuf[self.mask]], tone[ibuf[self.mask]]]
        self.tone_counts = np.bincount(tone[ibuf[self.mask]], minlength=TONES).tolist()
        del ibuf, tone, ramp_f
        # candidate ink edges, one welded solid at a time
        E, K = [], []
        for (Vp, Fp, ramp, ghost), vo_, fo_ in zip(parts, voffs, foffs):
            nf = len(Fp)
            if nf == 0:
                continue
            Fl = F[fo_:fo_ + nf] - vo_
            nrm = normals[fo_:fo_ + nf]
            allow = np.zeros(nf, bool) if ghost else None
            e, kd = feature_edges(Fl, nrm, CREASE_DEG, creases=allow)
            if ghost:
                kd = np.full(len(e), INK_GHOST_SIL, dtype=np.int64)
            E.append(e + vo_)
            K.append(kd)
        del normals, F
        E = np.concatenate(E) if E else np.zeros((0, 2), np.int64)
        K = np.concatenate(K) if K else np.zeros(0, np.int64)
        segs, kind = visible_segments(P, E, K, self.zbuf)
        del P, E, K
        segs = segs + np.array([self.x0, self.y0], dtype=np.float64)
        self.n_candidate = {c: int((kind == c).sum()) for c in (0, 1, 2)}
        keep = np.zeros(len(segs), bool)
        rob = kind != INK_GHOST_SIL
        if rob.any():
            keep[rob] = component_filter(segs[rob], min_extent_px)
        if (~rob).any():
            keep[~rob] = component_filter(segs[~rob], min_extent_px)
        self.lines = {}
        for c in (INK_ROBOT_SIL, INK_ROBOT_CREASE, INK_GHOST_SIL):
            sel = keep & (kind == c)
            self.lines[c] = polylines(segs[sel]) if sel.any() else []
        self.n_drawn = {c: int((keep & (kind == c)).sum()) for c in (0, 1, 2)}
        self.n_dropped = {c: int((~keep & (kind == c)).sum()) for c in (0, 1, 2)}

    # --- overlays
    def to_px(self, world) -> np.ndarray:
        """(n, 3) world mm (already exploded) -> (n, 3): global buffer x, y and depth (mm, larger nearer)."""
        C = self.cam.to_camera(np.atleast_2d(world))
        return np.column_stack([self.ax + self.k * C[:, 0], self.ay - self.k * C[:, 1], C[:, 2]])

    def depth_at(self, gx, gy, size: int = 1) -> np.ndarray:
        """Nearest surface depth under global buffer points (min over a size x size window); -inf off geometry."""
        z = self.zbuf if size <= 1 else ndimage.minimum_filter(self.zbuf, size=size, mode="nearest")
        ix = np.floor(np.asarray(gx) - self.x0).astype(np.int64)
        iy = np.floor(np.asarray(gy) - self.y0).astype(np.int64)
        out = np.full(ix.shape, -np.inf)
        ok = (ix >= 0) & (ix < self.w) & (iy >= 0) & (iy < self.h)
        out[ok] = z[iy[ok], ix[ok]]
        return out

    def composite(self, canvas: np.ndarray) -> None:
        """Paint the tone patch onto the shared white canvas; panels must not overlap."""
        sub = canvas[self.y0:self.y0 + self.h, self.x0:self.x0 + self.w]
        if sub.shape[:2] != self.mask.shape:
            raise ValueError("panel runs off the canvas")
        if (sub[self.mask] != 255).any():
            raise ValueError("panels overlap on the canvas")
        sub[self.mask] = self.rgb[self.mask]

    def release(self) -> None:
        self.rgb = None
        self.mask = None


def downsample2(img: np.ndarray) -> np.ndarray:
    """Box-filter a (2h, 2w, 3) uint8 image to (h, w, 3), rounding half up; done in row strips."""
    H, W = img.shape[:2]
    h, w = H // 2, W // 2
    out = np.empty((h, w, 3), np.uint8)
    step = 256
    for r0 in range(0, h, step):
        r1 = min(h, r0 + step)
        blk = img[2 * r0:2 * r1].astype(np.uint16).reshape(r1 - r0, 2, w, 2, 3).sum(axis=(1, 3))
        out[r0:r1] = ((blk + 2) // 4).astype(np.uint8)
    return out
