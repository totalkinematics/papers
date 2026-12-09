"""Exact distance kernels for the tk2026p11 figures (numpy only).

Used to re-certify python-fcl clearances (which run on outward-circumscribed
capsule, ball and barrel meshes) against the smooth hand capsules, and to
colour display meshes by distance. Everything is vectorised over triangles.
"""
import sys

sys.dont_write_bytecode = True

import numpy as np  # noqa: E402

_EPS = 1e-12


def _dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def closest_point_on_triangles(p, a, b, c):
    """Closest point on each triangle (a[i], b[i], c[i]) to p (3,) or p[i] (N, 3). Ericson, RTCD 5.1.5."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    c = np.asarray(c, float)
    p = np.broadcast_to(np.asarray(p, float), a.shape)
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = _dot(ab, ap), _dot(ac, ap)
    bp = p - b
    d3, d4 = _dot(ab, bp), _dot(ac, bp)
    cp = p - c
    d5, d6 = _dot(ab, cp), _dot(ac, cp)
    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4
    out = np.empty_like(a)
    done = np.zeros(a.shape[0], bool)
    with np.errstate(divide="ignore", invalid="ignore"):
        m = (d1 <= 0) & (d2 <= 0)
        out[m] = a[m]
        done |= m
        m = ~done & (d3 >= 0) & (d4 <= d3)
        out[m] = b[m]
        done |= m
        m = ~done & (vc <= 0) & (d1 >= 0) & (d3 <= 0)
        v = d1 / (d1 - d3)
        out[m] = a[m] + v[m, None] * ab[m]
        done |= m
        m = ~done & (d6 >= 0) & (d5 <= d6)
        out[m] = c[m]
        done |= m
        m = ~done & (vb <= 0) & (d2 >= 0) & (d6 <= 0)
        w = d2 / (d2 - d6)
        out[m] = a[m] + w[m, None] * ac[m]
        done |= m
        m = ~done & (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        out[m] = b[m] + w[m, None] * (c[m] - b[m])
        done |= m
        m = ~done
        denom = 1.0 / (va + vb + vc)
        v = vb * denom
        w = vc * denom
        out[m] = a[m] + ab[m] * v[m, None] + ac[m] * w[m, None]
    bad = ~np.isfinite(out).all(axis=1)
    if bad.any():  # degenerate (zero-area) triangles: fall back to the nearest vertex
        cand = np.stack([a[bad], b[bad], c[bad]], 1)
        dd = np.linalg.norm(cand - p[bad][:, None, :], axis=2)
        out[bad] = cand[np.arange(cand.shape[0]), dd.argmin(1)]
    return out


def closest_points_segments(p1, q1, p2, q2):
    """Closest points between segments [p1, q1] and [p2, q2] (broadcast over leading dims). RTCD 5.1.9."""
    p1, q1, p2, q2 = (np.asarray(x, float) for x in (p1, q1, p2, q2))
    shape = np.broadcast_shapes(p1.shape, q1.shape, p2.shape, q2.shape)
    p1, q1, p2, q2 = (np.broadcast_to(x, shape) for x in (p1, q1, p2, q2))
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = _dot(d1, d1), _dot(d2, d2), _dot(d2, r)
    c, b = _dot(d1, r), _dot(d1, d2)
    denom = a * e - b * b
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(denom > _EPS * np.maximum(a * e, 1.0), np.clip((b * f - c * e) / denom, 0.0, 1.0), 0.0)
        t = np.where(e > _EPS, (b * s + f) / e, 0.0)
        lo, hi = t < 0.0, t > 1.0
        s = np.where(lo, np.where(a > _EPS, np.clip(-c / a, 0.0, 1.0), 0.0), s)
        s = np.where(hi, np.where(a > _EPS, np.clip((b - c) / a, 0.0, 1.0), 0.0), s)
        t = np.clip(t, 0.0, 1.0)
        # second segment degenerate
        s = np.where(e <= _EPS, np.where(a > _EPS, np.clip(-c / a, 0.0, 1.0), 0.0), s)
        # first segment degenerate
        s = np.where(a <= _EPS, 0.0, s)
        t = np.where(a <= _EPS, np.where(e > _EPS, np.clip(f / e, 0.0, 1.0), 0.0), t)
    c1 = p1 + d1 * s[..., None]
    c2 = p2 + d2 * t[..., None]
    return c1, c2


def segment_hits_triangles(p, q, a, b, c):
    """Boolean per triangle: does segment [p, q] cross it (Moller-Trumbore with t in [0, 1])."""
    d = np.asarray(q, float) - np.asarray(p, float)
    e1, e2 = b - a, c - a
    h = np.cross(d, e2)
    det = _dot(e1, h)
    ok = np.abs(det) > 1e-14
    with np.errstate(divide="ignore", invalid="ignore"):
        f = np.where(ok, 1.0 / det, 0.0)
        s = np.asarray(p, float) - a
        u = f * _dot(s, h)
        qv = np.cross(s, e1)
        v = f * _dot(np.broadcast_to(d, qv.shape), qv)
        t = f * _dot(e2, qv)
    return ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)


def segment_triangles_distance(p, q, tris):
    """Exact minimum distance between segment [p, q] and a triangle soup (N, 3, 3).

    Returns (distance, point_on_segment, point_on_mesh). Zero when the segment crosses a triangle.
    The minimum is attained at a segment end against a triangle, or at a triangle edge against the segment.
    """
    p = np.asarray(p, float)
    q = np.asarray(q, float)
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    hits = segment_hits_triangles(p, q, a, b, c)
    best = (np.inf, None, None)
    cp = closest_point_on_triangles(p, a, b, c)
    dp = np.linalg.norm(cp - p, axis=1)
    i = int(dp.argmin())
    if dp[i] < best[0]:
        best = (float(dp[i]), p.copy(), cp[i])
    cq = closest_point_on_triangles(q, a, b, c)
    dq = np.linalg.norm(cq - q, axis=1)
    i = int(dq.argmin())
    if dq[i] < best[0]:
        best = (float(dq[i]), q.copy(), cq[i])
    for u, v in ((a, b), (b, c), (c, a)):
        s1, s2 = closest_points_segments(p, q, u, v)
        dd = np.linalg.norm(s1 - s2, axis=1)
        i = int(dd.argmin())
        if dd[i] < best[0]:
            best = (float(dd[i]), s1[i], s2[i])
    if hits.any():
        i = int(np.flatnonzero(hits)[0])
        return 0.0, best[1], best[2]
    return best


def points_triangles_distance(points, tris, chunk=256):
    """Unsigned distance from each point (M, 3) to a triangle soup (N, 3, 3), with the nearest point."""
    points = np.asarray(points, float)
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    dist = np.full(points.shape[0], np.inf)
    near = np.zeros_like(points)
    n = a.shape[0]
    for s in range(0, points.shape[0], chunk):
        pts = points[s:s + chunk]
        m = pts.shape[0]
        P = np.repeat(pts, n, axis=0)
        cp = closest_point_on_triangles(P, np.tile(a, (m, 1)), np.tile(b, (m, 1)), np.tile(c, (m, 1)))
        d = np.linalg.norm(cp - P, axis=1).reshape(m, n)
        k = d.argmin(1)
        dist[s:s + m] = d[np.arange(m), k]
        near[s:s + m] = cp.reshape(m, n, 3)[np.arange(m), k]
    return dist, near


def point_segment_distance(x, p, q):
    """Distance from points x (..., 3) to segment [p, q], with the nearest point on the segment."""
    x = np.asarray(x, float)
    p = np.asarray(p, float)
    q = np.asarray(q, float)
    d = q - p
    dd = float(d @ d)
    t = np.clip(((x - p) @ d) / dd, 0.0, 1.0) if dd > _EPS else np.zeros(x.shape[:-1])
    c = p + np.asarray(t)[..., None] * d
    return np.linalg.norm(x - c, axis=-1), c


def transform_points(m, pts):
    pts = np.asarray(pts, float)
    return pts @ m[:3, :3].T + m[:3, 3]
