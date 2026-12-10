"""fig01 hero CAD plate: dog1 at the stand pose (a), the front-left leg module in left elevation (b),
and a section through the joint B rope plane of that module (c).

This is a digital render of the committed STLs at the pinned dog1 commit, made with the house plate
renderer (_plate.py): orthographic projection, four posterised tones per ramp under the key light,
and vector outlines. No dog1 part has been ordered, printed, machined or assembled. Motors and foot
balls are parameter envelopes, not models of bought parts. Bearings, shafts, pins and fasteners are
not modelled solids, so they are not drawn.

Overlays in (c) come from cad/parameters.py. The rope is drawn as the two external tangents of the
effective drum circles plus the small effective circle. The large effective circle is drawn only
across the sector gap, where no drum surface shows it.

Callouts are placed by an exhaustive search over label positions in the white margin, using house
leader angles. The search rejects any leader that crosses a label, another leader, or a part other
than its target. The script checks the drawn result before it saves.
"""
import sys

sys.dont_write_bytecode = True

import math  # noqa: E402
import os  # noqa: E402
from dataclasses import dataclass  # noqa: E402

import numpy as np  # noqa: E402
from matplotlib import text as mtext  # noqa: E402
from scipy import ndimage  # noqa: E402

import _common as C  # noqa: E402
import _plate as PL  # noqa: E402
import _assembly as A  # noqa: E402

STEM = "fig01_hero_cad_plate"
SCRIPT = "fig01_hero_cad_plate.py"
DPI = C.tk.HERO_DPI
W, H = (int(round(v * DPI)) for v in C.tk.HERO_SIZE_IN)
PT = DPI / 72.0                 # canvas px per point
SS = PL.SS
PT2 = PT * SS                   # supersampled px per point
DEBUG = bool(os.environ.get("FIG01_DEBUG"))

# canvas layout (px at 600 dpi)
BOX_A = (0, 0, 1500, H)
BOX_B = (1500, 0, 1000, H)
COL_C = (2900, 0, 1000, H)
C_SCALE_RATIO = 1.2             # (c) is drawn at 1.2x the scale of (b)
C_CENTRE_Y = 985                # canvas y of the centre of the (c) subject and its effective circle
B_REGION = (1505, 30, 2825, 1800)
C_REGION_X = (2905, 3880)
C_REGION_Y = (100, 1800)
BAR_Y = 1890
BAR_RIGHT = {"b": 2800, "c": 3870}
KEY_X = 1540

# callout search (lengths in points unless named _px)
STEP = 0.5                      # ray sample step, canvas px
MIN_GROUND = 6.0                # leader run over white ground before it meets its target
LEADER_CLEAR = 1.0              # leader distance from every part until 1 pt before contact
ANCHOR_DEPTH = 2.0              # dot depth inside the target's visible region
DFOR_MIN = 1.0                  # distance from foreign parts around the contact and the dot
TEXT_CLEAR = 2.0                # label distance from every part
LABEL_GAP = 3.0
LEADER_GAP = 2.0
LEADER_RECT = 1.0
OVL_RECT = 2.0                  # label distance from overlays
OVL_LEADER = 1.0                # leader distance from other overlays
OVL_ANCHOR = 2.0                # dot distance from other overlays
OVL_END = 6.0                   # dot distance from the ends of an open overlay
OVL_HIT_CLEAR = 1.2             # dot distance from every part, for overlays drawn on the ground
ROPE_HIT_CLEAR = 3.0            # the rope dot sits well clear of both drums, so it reads as the rope
OVL_MIN_SIN = 0.5               # leader crosses its overlay at 30 degrees or more
BLOCK_RECT = 2.0
BLOCK_LEADER = 1.0
TAG_RECT = 2.0
TAG_LEADER = 1.0
LMAX = 70.0
C_LMAX_ABOVE = 100.0            # (c) labels above the drum may sit higher, on longer leaders
ANGLE_COST = {0: 0.0, 30: 6.0, 45: 9.0, 60: 12.0}
VARIANT_COST = 25.0
DIRS = [(0, 1)] + [(th, se) for th in (30, 45, 60) for se in (1, -1)]
NODE_LIMIT = 2_000_000

TAG_R = 2.0                     # review tag radius, points
TAG_EDGE = 0.4
TAG_CLEAR = 0.3                 # tag distance from the part's edge and from every drawn line


def debug(*args):
    if DEBUG:
        print(*args, file=sys.stderr)


# --------------------------------------------------------------------------- geometry helpers
def _orient(p, q, r):
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def segs_cross(a, b, c, d):
    o1, o2, o3, o4 = _orient(a, b, c), _orient(a, b, d), _orient(c, d, a), _orient(c, d, b)
    return o1 * o2 < 0 and o3 * o4 < 0


def pt_seg(q, a, b):
    q = np.asarray(q, dtype=float).reshape(-1, 2)
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = b - a
    l2 = float(d @ d)
    t = np.zeros(len(q)) if l2 == 0.0 else np.clip(((q - a) @ d) / l2, 0.0, 1.0)
    c = a + t[:, None] * d
    return np.hypot(q[:, 0] - c[:, 0], q[:, 1] - c[:, 1])


def seg_seg(a, b, c, d):
    if segs_cross(a, b, c, d):
        return 0.0
    return float(min(pt_seg([c, d], a, b).min(), pt_seg([a, b], c, d).min()))


def pt_rect(q, r):
    q = np.asarray(q, dtype=float).reshape(-1, 2)
    dx = np.maximum(np.maximum(r[0] - q[:, 0], q[:, 0] - r[2]), 0.0)
    dy = np.maximum(np.maximum(r[1] - q[:, 1], q[:, 1] - r[3]), 0.0)
    return np.hypot(dx, dy)


def seg_rect(a, b, r):
    if (pt_rect([a, b], r) == 0.0).any():
        return 0.0
    corners = [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
    for i in range(4):
        if segs_cross(a, b, corners[i], corners[(i + 1) % 4]):
            return 0.0
    return float(min(pt_rect([a, b], r).min(), pt_seg(corners, a, b).min()))


def rect_gap(r, s):
    dx = max(r[0] - s[2], s[0] - r[2], 0.0)
    dy = max(r[1] - s[3], s[1] - r[3], 0.0)
    return math.hypot(dx, dy)


def longest_circular_run(mask):
    """(start, length) of the longest run of True in a circular boolean array."""
    n = len(mask)
    if mask.all():
        return 0, n
    best, start = (0, 0), None
    for i in range(2 * n):
        if mask[i % n]:
            if start is None:
                start = i
            if i - start + 1 > best[1] and i - start + 1 <= n:
                best = (start % n, i - start + 1)
        else:
            start = None
    return best


# --------------------------------------------------------------------------- layout state
class Layout:
    """Global supersampled owner map of all panels plus everything a label must keep clear of."""

    def __init__(self, renders):
        self.renders = renders
        own = np.full((H * SS, W * SS), -1, dtype=np.int16)
        for pi, r in enumerate(renders):
            x0, y0, w, h = (int(v) for v in r.panel.box)
            sub = own[y0 * SS:(y0 + h) * SS, x0 * SS:(x0 + w) * SS]
            m = r.owner >= 0
            if (sub[m] >= 0).any():
                raise AssertionError("panel %d overlaps another panel" % pi)
            sub[m] = (100 * pi + r.owner[m]).astype(np.int16)
        self.own = own
        self.part = (own >= 0).reshape(H, SS, W, SS).any(axis=(1, 3))
        self.d_any = (ndimage.distance_transform_edt(~self.part) / PT).astype(np.float32)
        ii = np.zeros((H + 1, W + 1), dtype=np.int64)
        ii[1:, 1:] = self.part.astype(np.int64).cumsum(axis=0).cumsum(axis=1)
        self.ii = ii
        self.overlays = {}
        self.blocks = {}
        self.tags = []

    def name_of(self, oid):
        pi, i = divmod(int(oid), 100)
        return self.renders[pi].panel.items[i].name

    def part_count(self, x0, y0, x1, y1):
        a = np.clip(np.floor(x0).astype(np.int64), 0, W)
        b = np.clip(np.ceil(x1).astype(np.int64), 0, W)
        c = np.clip(np.floor(y0).astype(np.int64), 0, H)
        d = np.clip(np.ceil(y1).astype(np.int64), 0, H)
        b, d = np.maximum(a, b), np.maximum(c, d)
        return self.ii[d, b] - self.ii[c, b] - self.ii[d, a] + self.ii[c, a]

    def own_at(self, X, Y):
        ix = np.floor(np.asarray(X) * SS).astype(np.int64)
        iy = np.floor(np.asarray(Y) * SS).astype(np.int64)
        inb = (ix >= 0) & (ix < W * SS) & (iy >= 0) & (iy < H * SS)
        got = self.own[np.clip(iy, 0, H * SS - 1), np.clip(ix, 0, W * SS - 1)]
        return np.where(inb, got, -1)

    def d_at(self, X, Y):
        ix = np.clip(np.floor(np.asarray(X)).astype(np.int64), 0, W - 1)
        iy = np.clip(np.floor(np.asarray(Y)).astype(np.int64), 0, H - 1)
        return self.d_any[iy, ix]

    def owners_along(self, p0, p1):
        n = int(math.ceil(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / STEP)) + 2
        t = np.linspace(0.0, 1.0, n)
        own = self.own_at(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
        seen = []
        for i in own.tolist():
            if i >= 0 and self.name_of(i) not in seen:
                seen.append(self.name_of(i))
        return seen

    def add_overlay(self, key, pts, closed):
        pts = np.asarray(pts, dtype=float)
        P = np.vstack([pts, pts[:1]]) if closed else pts
        dense = []
        for a, b in zip(P[:-1], P[1:]):
            n = max(2, int(math.ceil(math.hypot(*(b - a)) / STEP)) + 1)
            dense.append(a + np.linspace(0.0, 1.0, n)[:, None] * (b - a))
        self.overlays[key] = {"poly": pts, "closed": closed, "dense": np.vstack(dense)}

    def overlay_points(self, exclude=()):
        arr = [ov["dense"] for k, ov in self.overlays.items() if k not in exclude]
        return np.vstack(arr) if arr else np.zeros((0, 2))


# --------------------------------------------------------------------------- callout targets
def _samples(ax, ay, d, n):
    t = np.arange(n) * STEP
    return t, ax[:, None] + d[0] * t[None, :], ay[:, None] + d[1] * t[None, :]


class PartTarget:
    """Visible pixels of named items of one panel. A leader must meet them first, after at least
    MIN_GROUND of white ground, and its dot sits ANCHOR_DEPTH inside them."""
    kind = "part"

    def __init__(self, L, pi, names):
        r = L.renders[pi]
        self.names = list(names)
        self.pi = pi
        self.ids = np.array([100 * pi + i for i in r.ids(names)], dtype=np.int16)
        vis = np.isin(L.own, self.ids)
        ys, xs = np.nonzero(vis)
        if not len(xs):
            raise AssertionError("%s not visible" % self.names)
        m = 120
        self.cx0, self.cy0 = int(max(0, xs.min() - m)), int(max(0, ys.min() - m))
        cx1, cy1 = int(min(W * SS, xs.max() + m + 1)), int(min(H * SS, ys.max() + m + 1))
        cv = vis[self.cy0:cy1, self.cx0:cx1]
        foreign = (L.own[self.cy0:cy1, self.cx0:cx1] >= 0) & ~cv
        self.vis = cv
        self.depth = (ndimage.distance_transform_edt(np.pad(cv, 1))[1:-1, 1:-1] / PT2).astype(np.float32)
        if foreign.any():
            self.dfor = (ndimage.distance_transform_edt(~foreign) / PT2).astype(np.float32)
        else:
            self.dfor = np.full(cv.shape, np.inf, dtype=np.float32)

    def lookup(self, X, Y):
        jx = np.floor(X * SS).astype(np.int64) - self.cx0
        jy = np.floor(Y * SS).astype(np.int64) - self.cy0
        inc = (jx >= 0) & (jx < self.vis.shape[1]) & (jy >= 0) & (jy < self.vis.shape[0])
        jx, jy = np.clip(jx, 0, self.vis.shape[1] - 1), np.clip(jy, 0, self.vis.shape[0] - 1)
        return (inc & self.vis[jy, jx], np.where(inc, self.depth[jy, jx], 0.0),
                np.where(inc, self.dfor[jy, jx], np.inf))

    def cast(self, L, ax, ay, d, lmax):
        n = int(lmax / STEP) + 1
        t, X, Y = _samples(ax, ay, d, n)
        own = L.own_at(X, Y)
        hit = own >= 0
        rows = np.arange(len(ax))
        kc = np.argmax(hit, axis=1)
        ok = hit.any(axis=1) & np.isin(own[rows, kc], self.ids)
        tc = t[kc]
        ok &= tc >= MIN_GROUND * PT
        before = t[None, :] <= (tc - PT)[:, None]
        ok &= ~((L.d_at(X, Y) < LEADER_CLEAR) & before).any(axis=1)
        vis, dep, dfo = self.lookup(X, Y)
        K = np.arange(n)[None, :]
        after = K >= kc[:, None]
        gone = after & ~vis
        ke = np.where(gone.any(axis=1), np.argmax(gone, axis=1), n)
        cand = after & (K < ke[:, None]) & (dep >= ANCHOR_DEPTH)
        ok &= cand.any(axis=1)
        ka = np.argmax(cand, axis=1)
        win = (t[None, :] >= (tc - PT)[:, None]) & (K <= ka[:, None])
        ok &= ~((dfo < DFOR_MIN) & win).any(axis=1)
        return {"ok": ok, "x": X[rows, ka], "y": Y[rows, ka], "len": t[ka], "depth": dep[rows, ka]}

    def describe(self):
        return {"kind": "part", "items": self.names}


class OverlayTarget:
    """Overlay polylines. The leader meets one at 30 degrees or more and its dot sits on the line,
    clear of the other overlays. Without `support` the whole leader runs on white ground; with it,
    the leader runs on ground until it meets the support item, then stays on it."""
    kind = "overlay"

    def __init__(self, L, keys, support=None, hit_clear=OVL_HIT_CLEAR):
        self.keys = list(keys)
        self.hit_clear = float(hit_clear)
        A_, B_, S0, TOT, CL = [], [], [], [], []
        for k in self.keys:
            ov = L.overlays[k]
            P = np.vstack([ov["poly"], ov["poly"][:1]]) if ov["closed"] else ov["poly"]
            seg = np.hypot(*(P[1:] - P[:-1]).T)
            s0 = np.concatenate([[0.0], np.cumsum(seg)[:-1]])
            A_.append(P[:-1])
            B_.append(P[1:])
            S0.append(s0)
            TOT.append(np.full(len(seg), seg.sum()))
            CL.append(np.full(len(seg), ov["closed"]))
        self.A, self.B = np.vstack(A_), np.vstack(B_)
        self.S0, self.TOT, self.CL = np.concatenate(S0), np.concatenate(TOT), np.concatenate(CL)
        self.others = L.overlay_points(exclude=self.keys)
        self.support = None
        if support is not None:
            pi, names = support
            self.support = list(names)
            self.support_ids = np.array([100 * pi + i for i in L.renders[pi].ids(names)], dtype=np.int16)

    def cast(self, L, ax, ay, d, lmax):
        N = len(ax)
        e = self.B - self.A
        det = -d[0] * e[:, 1] + e[:, 0] * d[1]
        good = np.abs(det) > 1e-12
        sdet = np.where(good, det, 1.0)
        w0 = self.A[None, :, 0] - ax[:, None]
        w1 = self.A[None, :, 1] - ay[:, None]
        t = (e[None, :, 0] * w1 - e[None, :, 1] * w0) / sdet[None, :]
        u = (d[0] * w1 - d[1] * w0) / sdet[None, :]
        valid = good[None, :] & (t > 0.0) & (t <= lmax) & (u >= 0.0) & (u <= 1.0)
        tt = np.where(valid, t, np.inf)
        j = np.argmin(tt, axis=1)
        rows = np.arange(N)
        th = tt[rows, j]
        ok = np.isfinite(th)
        th = np.where(ok, th, 0.0)
        uj = u[rows, j]
        hx, hy = ax + d[0] * th, ay + d[1] * th
        seglen = np.hypot(e[j, 0], e[j, 1])
        s = self.S0[j] + uj * seglen
        ends = np.minimum(s, self.TOT[j] - s)
        ok &= self.CL[j] | (ends >= OVL_END * PT)
        sin = np.abs(d[0] * e[j, 1] - d[1] * e[j, 0]) / np.maximum(seglen, 1e-12)
        ok &= sin >= OVL_MIN_SIN
        n = int(lmax / STEP) + 2
        ts, X, Y = _samples(ax, ay, d, n)
        inside = ts[None, :] <= th[:, None]
        own = L.own_at(X, Y)
        dA = L.d_at(X, Y)
        if self.support is None:
            ok &= ~((own >= 0) & inside).any(axis=1)
            ok &= ~((dA < LEADER_CLEAR) & inside).any(axis=1)
            ok &= L.d_at(hx, hy) >= self.hit_clear
        else:
            hit = (own >= 0) & inside
            kc = np.argmax(hit, axis=1)
            ok &= hit.any(axis=1) & np.isin(own[rows, kc], self.support_ids)
            tc = ts[kc]
            ok &= tc >= MIN_GROUND * PT
            before = ts[None, :] <= (tc - PT)[:, None]
            ok &= ~((dA < LEADER_CLEAR) & before).any(axis=1)
            after = inside & (ts[None, :] >= tc[:, None])
            ok &= ~(after & ~np.isin(own, self.support_ids)).any(axis=1)
            ok &= np.isin(L.own_at(hx, hy), self.support_ids)
        if len(self.others):
            for i in np.flatnonzero(ok):
                if pt_seg(self.others, (ax[i], ay[i]), (hx[i], hy[i])).min() < OVL_LEADER * PT:
                    ok[i] = False
                elif np.hypot(self.others[:, 0] - hx[i], self.others[:, 1] - hy[i]).min() < OVL_ANCHOR * PT:
                    ok[i] = False
        return {"ok": ok, "x": hx, "y": hy, "len": th, "depth": np.full(N, np.nan)}

    def describe(self):
        out = {"kind": "overlay", "overlays": self.keys}
        if self.support:
            out["over_item"] = self.support
        else:
            out["dot_clear_of_parts_pt"] = self.hit_clear
        return out


# --------------------------------------------------------------------------- callout search
@dataclass(eq=False)
class Label:
    key: str
    texts: list
    target: object
    sides: tuple
    region: tuple
    xs: dict
    ystep: int = 5
    lmax: float = LMAX              # longest leader, points


@dataclass(eq=False)
class Cand:
    label: Label
    vi: int
    text: str
    fontsize: float
    side: int
    attach: tuple
    theta: int
    sense: int
    rect: tuple
    anchor: tuple
    length: float
    depth: float
    score: float


def leader_static_ok(L, attach, anchor, target):
    for b in L.blocks.values():
        if seg_rect(attach, anchor, b) < BLOCK_LEADER * PT:
            return False
    for (tx, ty, tr) in L.tags:
        if pt_seg([(tx, ty)], attach, anchor)[0] < tr + TAG_LEADER * PT:
            return False
    if target.kind == "part":
        ovp = L.overlay_points()
        if len(ovp) and pt_seg(ovp, attach, anchor).min() < OVL_LEADER * PT:
            return False
    return True


def gen_candidates(L, lab, sizes, fontsize):
    out = []
    ovp = L.overlay_points()
    rx0, ry0, rx1, ry1 = lab.region
    clear = TEXT_CLEAR * PT
    for vi, text in enumerate(lab.texts):
        tw, th = sizes[(text, fontsize)]
        ys = np.arange(math.ceil(ry0 + th / 2), math.floor(ry1 - th / 2) + 1, lab.ystep, dtype=float)
        if not len(ys):
            continue
        for side in lab.sides:
            for x in lab.xs[side]:
                xa, xb = (x, x + tw) if side > 0 else (x - tw, x)
                if xa < rx0 or xb > rx1:
                    continue
                ya, yb = ys - th / 2, ys + th / 2
                ok = L.part_count(np.full_like(ys, xa - clear), ya - clear, np.full_like(ys, xb + clear),
                                  yb + clear) == 0
                if len(ovp) and ok.any():
                    dx = np.maximum(np.maximum(xa - ovp[:, 0], ovp[:, 0] - xb), 0.0)
                    dy = np.maximum(np.maximum(ya[:, None] - ovp[None, :, 1], ovp[None, :, 1] - yb[:, None]), 0.0)
                    ok &= np.hypot(dx[None, :], dy).min(axis=1) >= OVL_RECT * PT
                for b in L.blocks.values():
                    gx = max(b[0] - xb, xa - b[2], 0.0)
                    gy = np.maximum(np.maximum(b[1] - yb, ya - b[3]), 0.0)
                    ok &= np.hypot(gx, gy) >= BLOCK_RECT * PT
                for (tx, ty, tr) in L.tags:
                    gx = max(xa - tx, tx - xb, 0.0)
                    gy = np.maximum(np.maximum(ya - ty, ty - yb), 0.0)
                    ok &= np.hypot(gx, gy) >= tr + TAG_RECT * PT
                if not ok.any():
                    continue
                yy = ys[ok]
                for th_deg, sense in DIRS:
                    a = math.radians(th_deg)
                    d = np.array([-side * math.cos(a), -sense * math.sin(a)])
                    res = lab.target.cast(L, np.full_like(yy, float(x)), yy, d, lab.lmax * PT)
                    for j in np.flatnonzero(res["ok"]):
                        attach = (float(x), float(yy[j]))
                        anchor = (float(res["x"][j]), float(res["y"][j]))
                        if not leader_static_ok(L, attach, anchor, lab.target):
                            continue
                        length = float(res["len"][j])
                        out.append(Cand(lab, vi, text, fontsize, side, attach, th_deg, sense,
                                        (float(xa), float(yy[j] - th / 2), float(xb), float(yy[j] + th / 2)),
                                        anchor, length, float(res["depth"][j]),
                                        length / PT + ANGLE_COST[th_deg] + VARIANT_COST * vi))
    out.sort(key=lambda c: (round(c.score, 6), c.attach[1], c.attach[0], c.theta, c.sense, c.vi, c.side))
    return out


def compatible(c, o):
    if rect_gap(c.rect, o.rect) < LABEL_GAP * PT:
        return False
    if seg_rect(c.attach, c.anchor, o.rect) < LEADER_RECT * PT:
        return False
    if seg_rect(o.attach, o.anchor, c.rect) < LEADER_RECT * PT:
        return False
    return seg_seg(c.attach, c.anchor, o.attach, o.anchor) >= LEADER_GAP * PT


def solve_group(cands, fixed):
    """Minimum total score, one candidate per label; labels on the same side share a column."""
    cands = [[c for c in cl if all(compatible(c, o) for o in fixed)] for cl in cands]
    n = len(cands)
    if any(not cl for cl in cands):
        return None
    order = sorted(range(n), key=lambda i: (len(cands[i]), i))
    tail = [sum(cands[i][0].score for i in order[k:]) for k in range(n + 1)]
    best = {"cost": math.inf, "pick": None}
    nodes = [0]

    def rec(k, chosen, cost):
        if k == n:
            if cost < best["cost"] - 1e-9:
                best["cost"], best["pick"] = cost, list(chosen)
            return
        for c in cands[order[k]]:
            if cost + c.score + tail[k + 1] >= best["cost"] - 1e-9:
                break
            nodes[0] += 1
            if nodes[0] > NODE_LIMIT:
                raise AssertionError("callout search exceeded its node limit")
            if any(o.side == c.side and o.attach[0] != c.attach[0] for o in chosen):
                continue
            if all(compatible(c, o) for o in chosen):
                chosen.append(c)
                rec(k + 1, chosen, cost + c.score)
                chosen.pop()

    rec(0, [], 0.0)
    if best["pick"] is None:
        return None
    by_label = {id(c.label): c for c in best["pick"]}
    return [by_label[id(cl[0].label)] for cl in cands]


def place_groups(L, groups, sizes):
    """Every callout at one size: the house label size when all groups place cleanly, else the tick size."""
    failed = None
    for fs in (C.FS["label"], C.FS["tick"]):
        placed, failed = [], None
        for name, labels in groups:
            cands = [gen_candidates(L, lab, sizes, fs) for lab in labels]
            debug(name, fs, [len(c) for c in cands])
            pick = solve_group(cands, placed)
            if pick is None:
                failed = name
                break
            placed.extend(pick)
        if failed is None:
            return placed
        debug("callouts at %g pt fail in group %s" % (fs, failed))
    raise AssertionError("no clean placement for callout group %s" % failed)


# --------------------------------------------------------------------------- drawing helpers
def text_size(fig, renderer, text, fontsize):
    t = fig.text(0.0, 0.0, text, fontsize=fontsize, color=C.P["ink"], ha="left", va="center")
    bb = t.get_window_extent(renderer)
    t.remove()
    k = DPI / fig.dpi
    return bb.width * k, bb.height * k


def canvas_bbox(fig, renderer, artist, text_only=False):
    bb = (mtext.Text.get_window_extent(artist, renderer) if text_only else artist.get_window_extent(renderer))
    k = DPI / fig.dpi
    fh = fig.bbox.height
    return (bb.x0 * k, (fh - bb.y1) * k, bb.x1 * k, (fh - bb.y0) * k)


def draw_tag(ax, xy):
    ax.plot([xy[0]], [xy[1]], linestyle="none", marker="o", markersize=2.0 * TAG_R,
            markerfacecolor=C.P["mauve"], markeredgecolor=C.P["ink"], markeredgewidth=TAG_EDGE,
            zorder=5.5, clip_on=False)


def near_lines(rr, half_pt):
    """Supersampled mask of panel `rr`: True within `half_pt` of the centre line of any drawn outline."""
    x0, y0, w, h = (int(val) for val in rr.panel.box)
    img = np.zeros((h * SS, w * SS), dtype=bool)
    segs = [np.stack([ln[:-1], ln[1:]], axis=1) for kind in rr.lines.values() for ln in kind if len(ln) > 1]
    if segs:
        sg = (np.vstack(segs) - np.array([x0, y0], dtype=float)) * SS
        n = np.maximum(2, np.ceil(2.0 * np.hypot(*(sg[:, 1] - sg[:, 0]).T)).astype(np.int64) + 1)
        for count in np.unique(n):
            m = n == count
            tt = np.linspace(0.0, 1.0, int(count))[None, :]
            sx = sg[m, 0, 0, None] + (sg[m, 1, 0, None] - sg[m, 0, 0, None]) * tt
            sy = sg[m, 0, 1, None] + (sg[m, 1, 1, None] - sg[m, 0, 1, None]) * tt
            img[np.clip(sy.astype(np.int64), 0, h * SS - 1), np.clip(sx.astype(np.int64), 0, w * SS - 1)] = True
    return ndimage.distance_transform_edt(~img) / PT2 < half_pt + 1.0 / PT2   # one supersampled px of slack


def tag_anchor(rr, name, extra, need):
    """Review-tag spot of item `name` in panel `rr` (canvas px), its clear depth (pt) and the number of
    pieces its clear region falls into. Only the largest 8-connected piece of the visible region (cut by
    `extra`) counts, so a tag never lands on a glimpse of the part through a hole in another part. Among
    the pixels within 0.5 pt of the deepest (and at least `need` deep when possible), the one nearest the
    piece's centroid wins, so a long part is tagged near mid-length."""
    m = rr.visible([name]) & extra
    if not m.any():
        return None, 0.0, 0.0, 0
    lab, n = ndimage.label(m, structure=np.ones((3, 3), dtype=bool))
    counts = np.bincount(lab.ravel())
    counts[0] = 0
    piece = lab == int(np.argmax(counts))
    d = ndimage.distance_transform_edt(np.pad(piece, 1))[1:-1, 1:-1] / PT2
    dmax = float(d.max())
    thr = dmax - 0.5 if dmax < need else max(dmax - 0.5, need)
    ys, xs = np.nonzero(piece & (d >= thr))
    cy, cx = ndimage.center_of_mass(piece)
    j = int(np.argmin((xs - cx) ** 2 + (ys - cy) ** 2))
    iy, ix = int(ys[j]), int(xs[j])
    x0, y0 = rr.panel.box[:2]
    return (x0 + (ix + 0.5) / SS, y0 + (iy + 0.5) / SS), float(d[iy, ix]), dmax, int(n)


def fmt_mm(x):
    return ("%.1f" % x).rstrip("0").rstrip(".") if abs(x - round(x)) < 1e-9 else "%.1f" % x


def jsonable(x):
    """Plain Python types for the sidecar (numpy scalars and arrays, tuples)."""
    if isinstance(x, dict):
        return {str(k): jsonable(val) for k, val in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(val) for val in x]
    if isinstance(x, np.ndarray):
        return [jsonable(val) for val in x.tolist()]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, np.floating):
        return round(float(x), 6)
    return x


# --------------------------------------------------------------------------- figure
def main():
    C.style()
    asm = A.build()
    v = asm["params"]
    leg = asm["legs"]["FL"]
    if v["LEG_UPPER_LINK_C"] != 120.0 or v["LEG_LOWER_LINK_D"] != 180.0:
        raise AssertionError("link lengths differ from the caption (120 mm and 180 mm)")
    hip = np.asarray(leg["hip"], dtype=float)
    module = A.leg_module(asm, "FL")
    cut_names = ("FL/drum B", "FL/small drum B")
    cut = [it for it in module if it.name in cut_names]
    y_cut = v["ROPE_PLANE_B_Y"]

    # ---- geometry of the joint B capstan in the rope plane (body x, z)
    R = 0.5 * v["CAPSTAN_LARGE_DRUM_D_EFF"]
    r = 0.5 * v["CAPSTAN_SMALL_DRUM_D_EFF"]
    uw_b = np.asarray(leg["motor_axes_uw"]["B"], dtype=float)
    ch = np.array([hip[0], y_cut, hip[2]])
    cb = np.array([hip[0] + uw_b[0], y_cut, hip[2] + uw_b[1]])
    dist = float(np.hypot(*uw_b))
    if abs(dist - v["CAPSTAN_CENTRE_DIST"]) > 1e-9:
        raise AssertionError("motor B axis is not at CAPSTAN_CENTRE_DIST")
    beta = math.acos((R - r) / dist)
    if abs(math.degrees(beta) - v["CAPSTAN_TANGENT_DEG"]) > 1e-6:
        raise AssertionError("tangent angle differs from CAPSTAN_TANGENT_DEG")
    dhat = uw_b / dist

    def body(c, uw):
        return np.array([c[0] + uw[0], y_cut, c[2] + uw[1]])

    # ---- renders
    ra = PL.render(PL.Panel(asm["items"], PL.ISO, BOX_A, cull_dense=True))
    rb = PL.render(PL.Panel(module, PL.LEFT, BOX_B))
    s_c = C_SCALE_RATIO * rb.scale
    cam = np.vstack([it.vertices() @ PL.LEFT.T for it in cut])
    hc = PL.LEFT @ ch
    win = (min(cam[:, 0].min(), hc[0] - R), min(cam[:, 1].min(), hc[1] - R),
           max(cam[:, 0].max(), hc[0] + R), cam[:, 1].max())
    half = int(min(C_CENTRE_Y, H - C_CENTRE_Y)) - 10
    box_c = (COL_C[0], C_CENTRE_Y - half, COL_C[2], 2 * half)
    rc = PL.render(PL.Panel(cut, PL.LEFT, box_c, scale=s_c, window=win, lift=0.0, zclip=y_cut))
    renders = [ra, rb, rc]

    canvas = PL.compose(renders, (W, H))
    fig, ax = PL.plate_figure(canvas, DPI)
    for rr in renders:
        PL.draw_lines(ax, rr)
    renderer = fig.canvas.get_renderer()
    L = Layout(renders)

    # ---- overlays in (c)
    strands = {}
    for sgn, key in ((1, "rope strand 1"), (-1, "rope strand 2")):
        n = A.rotate(dhat, sgn * beta)
        p_big, p_small = rc.project(body(ch, R * n)), rc.project(body(cb, r * n))
        strands[key] = np.array([p_small, p_big])
        L.add_overlay(key, strands[key], closed=False)
    phis = np.linspace(0.0, 2.0 * math.pi, 1440, endpoint=False)
    small = np.array([rc.project(body(cb, (r * math.cos(p), r * math.sin(p)))) for p in phis])
    L.add_overlay("small effective circle", small, closed=True)
    phis = np.linspace(0.0, 2.0 * math.pi, 2880, endpoint=False)
    big = np.array([rc.project(body(ch, (R * math.cos(p), R * math.sin(p)))) for p in phis])
    free = (L.own_at(big[:, 0], big[:, 1]) < 0) & (L.d_at(big[:, 0], big[:, 1]) >= LEADER_CLEAR)
    k0, klen = longest_circular_run(free)
    arc_deg = 360.0 * klen / len(phis)
    if not 90.0 < arc_deg < 140.0:
        raise AssertionError("effective-circle run across the sector gap is %.1f deg" % arc_deg)
    arc = big[(k0 + np.arange(klen)) % len(phis)]
    L.add_overlay("large effective circle (sector gap)", arc, closed=False)
    rope_kw = dict(color=C.P["cobalt"], linewidth=C.LW["data"], linestyle="-", solid_capstyle="round",
                   solid_joinstyle="round", zorder=4)
    for key in strands:
        ax.plot(strands[key][:, 0], strands[key][:, 1], **rope_kw)
    ring = np.vstack([small, small[:1]])
    ax.plot(ring[:, 0], ring[:, 1], **rope_kw)
    ax.plot(arc[:, 0], arc[:, 1], color=C.P["slate"], linewidth=C.LW["data"],
            linestyle=C.tk.linestyle_for("slate"), dash_capstyle="butt", zorder=4)

    # ---- review tags in (b): one on every held printed part of the module with room for it
    # (docs/assembly.md clears six parts to print and holds the rest; envelopes are bought parts).
    # A tag sits in a flat tone area: at least TAG_CLEAR from the part's edge and from every drawn line.
    tag_px = TAG_R * PT
    need = TAG_R + 0.5 * TAG_EDGE + TAG_CLEAR
    off_lines = ~near_lines(rb, 0.5 * C.LW["silhouette"])
    cleared = set(C.read_json(C.DATA_DIR / "extract_summary.json")["fig10"]["cleared"])
    tags, untagged = {}, []
    for it in module:
        if not it.source.startswith("stl/"):
            continue
        part = it.source[len("stl/"):-len(".stl")]
        if part in cleared:
            continue
        xy, dep, dmax, pieces = tag_anchor(rb, it.name, off_lines, need)
        debug("tag", it.name, part, pieces, round(dep, 2), round(dmax, 2), xy)
        if dep < need:
            untagged.append({"item": it.name, "part": part, "largest_clear_depth_pt": round(dmax, 2)})
            continue
        tags[it.name] = (part, xy, dep)
    if "FL/carrier" not in tags:
        raise AssertionError("the carrier must carry a review tag")
    names = list(tags)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a_, b_ = tags[names[i]][1], tags[names[j]][1]
            if math.hypot(a_[0] - b_[0], a_[1] - b_[1]) < 2 * tag_px + PT:
                raise AssertionError("review tags %s and %s touch" % (names[i], names[j]))
    for name in names:
        draw_tag(ax, tags[name][1])
        L.tags.append((tags[name][1][0], tags[name][1][1], tag_px))

    # ---- key, scale bars, panel letters (fixed blocks)
    key_text = "held for review"
    kx, ky = KEY_X, BAR_Y
    draw_tag(ax, (kx, ky))
    kt = ax.text(kx + tag_px + 3.0 * PT, ky, key_text, fontsize=C.FS["legend"], color=C.P["ink"],
                 ha="left", va="center", zorder=6)
    fig.canvas.draw()
    kb = canvas_bbox(fig, renderer, kt)
    L.blocks["key"] = (kx - tag_px, min(kb[1], ky - tag_px), kb[2], max(kb[3], ky + tag_px))
    bars = {}
    for p, rr in (("b", rb), ("c", rc)):
        mm = PL.nice_bar_mm(rr.scale, rr.panel.box[2])
        frac = mm * rr.scale / rr.panel.box[2]
        if not 0.15 <= frac <= 0.25:
            raise AssertionError("panel %s scale bar is %.1f %% of the panel width" % (p, 100 * frac))
        PL.scale_bar(ax, BAR_RIGHT[p], BAR_Y, mm, rr.scale, DPI)
        bars[p] = {"mm": mm, "px_per_mm": round(float(rr.scale), 4), "fraction_of_panel_width": round(frac, 4),
                   "right_px": BAR_RIGHT[p], "y_px": BAR_Y}
        left = BAR_RIGHT[p] - mm * rr.scale
        L.blocks["bar " + p] = (left - 2 * PT, BAR_Y - 0.5 * C.LW["tick_length"] * PT - 13 * PT,
                                BAR_RIGHT[p] + 2 * PT, BAR_Y + 0.5 * C.LW["tick_length"] * PT + 2 * PT)
    letters = {}
    for letter, box in (("a", BOX_A), ("b", BOX_B), ("c", COL_C)):
        t = PL.panel_letter(fig, box, (W, H), letter, dx_pt=0.0, dy_pt=-10.0)
        letters[letter] = t
    fig.canvas.draw()
    for letter, t in letters.items():
        bb = canvas_bbox(fig, renderer, t)
        if bb[0] < 0 or bb[1] < 0:
            raise AssertionError("panel letter %s leaves the canvas" % letter)
        L.blocks["letter " + letter] = (bb[0] - PT, bb[1] - PT, bb[2] + PT, bb[3] + PT)

    # ---- callouts
    link_c, link_d = fmt_mm(v["LEG_UPPER_LINK_C"]), fmt_mm(v["LEG_LOWER_LINK_D"])
    d_small, d_large = fmt_mm(v["CAPSTAN_SMALL_DRUM_D_EFF"]), fmt_mm(v["CAPSTAN_LARGE_DRUM_D_EFF"])
    rope = "%.1f" % v["ROPE_DIAMETER"]
    t_crank = ["%s mm crank" % link_c]
    t_link = ["%s mm distal link" % link_d, "%s mm\ndistal link" % link_d]
    t_carrier = ["motor carrier"]
    t_small = ["\u00d8%s mm effective" % d_small, "\u00d8%s mm\neffective" % d_small]
    t_rope = ["%s mm Dyneema rope" % rope, "%s mm\nDyneema rope" % rope]
    t_large = ["\u00d8%s mm effective" % d_large, "\u00d8%s mm\neffective" % d_large]
    sizes = {}
    for tl in (t_crank, t_link, t_carrier, t_small, t_rope, t_large):
        for t in tl:
            for fs in (C.FS["label"], C.FS["tick"]):
                sizes[(t, fs)] = text_size(fig, renderer, t, fs)
    yc = np.nonzero(rc.visible(["FL/drum B"]))[0]
    drum_top = box_c[1] + yc.min() / SS
    drum_bottom = box_c[1] + (yc.max() + 1) / SS
    xs_b = {1: list(range(2100, 2441, 10))}
    xs_c = {1: list(range(C_REGION_X[0], C_REGION_X[1] + 1, 10)),
            -1: list(range(C_REGION_X[0], C_REGION_X[1] + 1, 10))}
    above = (C_REGION_X[0], C_REGION_Y[0], C_REGION_X[1], drum_top - 2.0 * PT)
    below = (C_REGION_X[0], drum_bottom + 2.0 * PT, C_REGION_X[1], C_REGION_Y[1])
    groups = [
        ("b", [Label("crank", t_crank, PartTarget(L, 1, ["FL/crank A", "FL/crank B"]), (1,), B_REGION, xs_b),
               Label("distal link", t_link, PartTarget(L, 1, ["FL/distal front", "FL/distal rear"]), (1,),
                     B_REGION, xs_b),
               Label("carrier", t_carrier, PartTarget(L, 1, ["FL/carrier"]), (1,), B_REGION, xs_b)]),
        ("c above", [Label("small drum", t_small,
                           OverlayTarget(L, ["small effective circle"], support=(2, ["FL/small drum B"])),
                           (1, -1), above, xs_c, lmax=C_LMAX_ABOVE),
                     Label("rope", t_rope, OverlayTarget(L, ["rope strand 1", "rope strand 2"],
                                                         hit_clear=ROPE_HIT_CLEAR), (1, -1),
                           above, xs_c, lmax=C_LMAX_ABOVE)]),
        ("c below", [Label("large drum", t_large, OverlayTarget(L, ["large effective circle (sector gap)"]),
                           (1, -1), below, xs_c)]),
    ]
    placed = place_groups(L, groups, sizes)
    anns = []
    for c in placed:
        off = ((c.attach[0] - c.anchor[0]) / PT, (c.anchor[1] - c.attach[1]) / PT)
        ann = C.tk.tk_annotate(ax, c.text, c.anchor, offset=off, fontsize=c.fontsize)
        ann.set_zorder(6)
        anns.append(ann)

    # ---- checks on the drawn result
    fig.canvas.draw()
    rects = []
    for c, ann in zip(placed, anns):
        bb = canvas_bbox(fig, renderer, ann, text_only=True)
        if max(abs(bb[i] - c.rect[i]) for i in range(4)) > 2.0:
            raise AssertionError("label %r drawn at %s, planned %s" % (c.text, bb, c.rect))
        rx0, ry0, rx1, ry1 = c.label.region
        if bb[0] < rx0 - 1 or bb[2] > rx1 + 1 or bb[1] < ry0 - 1 or bb[3] > ry1 + 1:
            raise AssertionError("label %r leaves its region" % c.text)
        if L.part_count(np.array([bb[0]]), np.array([bb[1]]), np.array([bb[2]]), np.array([bb[3]]))[0]:
            raise AssertionError("label %r sits on a part" % c.text)
        ang = math.degrees(math.atan2(c.anchor[1] - c.attach[1], c.attach[0] - c.anchor[0])) % 360.0
        if min(abs(ang - a) % 360.0 for a in C.tk.LEADER_ANGLES_DEG) > 1e-6:
            raise AssertionError("label %r leader is at %.4f deg" % (c.text, ang))
        start = (c.attach[0] + (c.anchor[0] - c.attach[0]) * 1.5 * PT / c.length,
                 c.attach[1] + (c.anchor[1] - c.attach[1]) * 1.5 * PT / c.length)
        under = L.owners_along(start, c.anchor)
        tgt = c.label.target
        allowed = tgt.names if tgt.kind == "part" else (tgt.support or [])
        if any(n not in allowed for n in under) or (tgt.kind == "part" and not under):
            raise AssertionError("label %r leader crosses %s" % (c.text, under))
        pi = 1 if c.label in groups[0][1] else 2
        under_r = L.renders[pi].owners_along(start, c.anchor)
        if any(n not in allowed for n in under_r):
            raise AssertionError("label %r leader crosses %s (panel buffer)" % (c.text, under_r))
        if tgt.kind == "part":
            vis, dep, _ = tgt.lookup(np.array([c.anchor[0]]), np.array([c.anchor[1]]))
            if not vis[0] or dep[0] < 1.0:
                raise AssertionError("label %r dot is not on its part" % c.text)
        for b in L.blocks.values():
            if rect_gap(bb, b) < 1.0 * PT:
                raise AssertionError("label %r touches a fixed block" % c.text)
        rects.append(bb)
    for i in range(len(placed)):
        for j in range(i + 1, len(placed)):
            if rect_gap(rects[i], rects[j]) < LABEL_GAP * PT - 1.0:
                raise AssertionError("labels %r and %r are too close" % (placed[i].text, placed[j].text))
            if seg_seg(placed[i].attach, placed[i].anchor, placed[j].attach, placed[j].anchor) < LEADER_GAP * PT:
                raise AssertionError("leaders of %r and %r meet" % (placed[i].text, placed[j].text))
    columns = {}
    for c in placed:
        columns.setdefault((c.label.region, c.side, c.attach[0]), []).append(c)
    for col in columns.values():
        ys = [c.attach[1] for c in col]
        gap = max((c.rect[3] - c.rect[1]) for c in col) + LABEL_GAP * PT
        if any(abs(a - b) > 1e-6 for a, b in zip(C.tk.spread_labels(ys, gap), ys)):
            raise AssertionError("labels in a column are not spread")
    if len(placed) > 6:
        raise AssertionError("more than six callouts")

    report = C.save(fig, STEM, dpi=DPI)

    # ---- sidecar
    def panel_stats(rr):
        return jsonable(rr.stats)

    callouts = []
    for c in placed:
        callouts.append({
            "text": c.text.replace("\n", " "), "lines": c.text.count("\n") + 1, "fontsize_pt": c.fontsize,
            "target": c.label.target.describe(), "anchor_px": [round(c.anchor[0], 2), round(c.anchor[1], 2)],
            "text_attach_px": [round(c.attach[0], 2), round(c.attach[1], 2)],
            "side": "right of the dot" if c.side > 0 else "left of the dot",
            "leader_angle_deg": c.theta, "leader_pt": round(c.length / PT, 2),
            "dot_depth_pt": None if not np.isfinite(c.depth) else round(c.depth, 2)})
    tag_out = [{"item": name, "part": part, "xy_px": [round(xy[0], 2), round(xy[1], 2)], "depth_pt": round(dep, 2)}
               for name, (part, xy, dep) in tags.items()]
    find = C.find_line
    prm = A.PARAMS
    amd = "docs/assembly.md"
    hold_cites = {"cleared_to_print": C.cite(amd, find(amd, "**Safe to print now**")),
                  "hold_distal_links": C.cite(amd, find(amd, "distal links (`leg_distal_front`")),
                  "hold_carriers_drums": C.cite(amd, find(amd, "carriers (they carry the ab/ad drums)"))}
    exp = "cad/export_all.py"
    tol = C.read_json(C.DATA_DIR / "extract_summary.json")["fig10"]["stl_tolerance"]
    stl_vs_step = ("rendered from the committed STLs, not the STEP files; %s exports both from the same "
                   "CadQuery solid (STL %s, STEP %s) with an STL chordal tolerance of %s mm and an angular "
                   "tolerance of %s rad (%s)"
                   % (exp, C.cite(exp, find(exp, 'exportType="STL"')), C.cite(exp, find(exp, 'exportType="STEP"')),
                      "%g" % tol["linear_mm"], "%g" % tol["angular_rad"], tol["citation"]))
    overlay_cites = {
        "small effective diameter": C.cite(prm, find(prm, "CAPSTAN_SMALL_DRUM_D_EFF = ")),
        "large effective diameter": C.cite(prm, find(prm, "CAPSTAN_LARGE_DRUM_D_EFF = ")),
        "rope diameter": C.cite(prm, find(prm, "ROPE_DIAMETER = ")),
        "centre distance": C.cite(prm, find(prm, "CAPSTAN_CENTRE_DIST = ")),
        "tangent angle": C.cite(prm, find(prm, "CAPSTAN_TANGENT_DEG = ")),
        "rope plane": C.cite(prm, find(prm, "ROPE_PLANE_B_Y = ")),
    }
    payload = {
        "schema": "tk-plate/1",
        "stem": STEM,
        "type": "P2 line art (orthographic, four posterised tones) with a P4 section panel, on the hero canvas",
        "honesty": ("digital render of repository geometry; not a photograph. No dog1 part has been ordered, "
                    "printed, machined or assembled."),
        "hardware_status": "none: no dog1 hardware exists",
        "sources": A.sources(asm["items"]),
        "envelopes": [{"part": p, "model": s} for p, s in A.envelopes(asm["items"])],
        "not_drawn": "bearings (including the outboard 693ZZ), shafts, pins, fasteners and rope terminations "
                     "are not modelled solids at the pinned commit",
        "pose": {"source": A.citations()["pose"], "stand_height_mm": v["STANDING_HEIGHT_NOM"],
                 "note": "gait neutral foot point at STANDING_HEIGHT_NOM; ab/ad at zero",
                 "joints_rad": {lg: {k: round(x, 9) for k, x in g["joints_rad"].items()}
                                for lg, g in asm["legs"].items()},
                 "drum_sector_check_deg": {lg: g["sector_check_deg"] for lg, g in asm["legs"].items()}},
        "camera": {
            "a": {"projection": "orthographic", "direction": list(C.tk.PLATE_SPEC["iso_direction"]),
                  "up": [0.0, 0.0, 1.0], "fovy_deg": None, "items": "full stand-pose assembly",
                  "scale_px_per_mm": round(float(ra.scale), 4)},
            "b": {"projection": "orthographic", "direction": [0.0, 1.0, 0.0], "up": [0.0, 0.0, 1.0],
                  "fovy_deg": None, "items": "front-left leg module (carrier and everything it carries)",
                  "scale_px_per_mm": round(float(rb.scale), 4)},
            "c": {"projection": "orthographic", "direction": [0.0, 1.0, 0.0], "up": [0.0, 0.0, 1.0],
                  "fovy_deg": None, "items": list(cut_names),
                  "section": {"plane": "body y = %.2f mm (ROPE_PLANE_B_Y)" % y_cut,
                              "kept": "material at y <= %.2f mm; cut faces in the cap tone" % y_cut},
                  "scale_px_per_mm": round(float(rc.scale), 4),
                  "scale_vs_b": C_SCALE_RATIO},
        },
        "lights": {"key_camera": list(C.tk.PLATE_SPEC["key_light_camera"]), "fill_ratio": None,
                   "ambient": None, "specular": None,
                   "model": "key light only, posterised: tone = min(floor((1 - clip(n.L, 0, 1)) x 4), 3)"},
        "tones": {"default": "neutral", "subject": "subject (drums)", "envelopes": "metal", "cap": "cap",
                  "context": None},
        "edges": {"crease_deg": PL.CREASE_DEG, "depth_eps_mm": PL.DEPTH_EPS, "silhouette_pt": C.LW["silhouette"],
                  "crease_pt": C.LW["crease"], "section_pt": C.LW["silhouette"],
                  "dense_crease_rule_panel_a": PL.dense_rule(DPI)},
        "colormap": None,
        "overlays": {
            "rope": {"colour": "cobalt", "width_pt": C.LW["data"], "dash": "solid",
                     "geometry": ("two external tangents between the effective circles (R %.2f mm about the "
                                  "joint axis, r %.3f mm about the motor B axis, centre distance %.2f mm, "
                                  "tangent-point angle %.6f deg) plus the small effective circle"
                                  % (R, r, dist, math.degrees(beta)))},
            "large effective circle": {"colour": "slate", "width_pt": C.LW["data"],
                                       "dash": list(C.tk.TK_DASHES["slate"]),
                                       "geometry": ("R %.2f mm about the joint axis, drawn only on the longest "
                                                    "run of white ground at least %.1f pt from every part "
                                                    "(%.1f deg, the sector gap)" % (R, LEADER_CLEAR, arc_deg))},
            "citations": overlay_cites,
        },
        "callouts": callouts,
        "review_tags": {"meaning": key_text, "colour": "mauve", "radius_pt": TAG_R, "panel": "b",
                        "rule": ("one tag on every printed part of the front-left module that docs/assembly.md does "
                                 "not clear to print, placed in the largest connected piece of that part's visible "
                                 "region clear of every drawn outline, at the pixel nearest the piece's centroid among "
                                 "those within 0.5 pt of the largest clearance, when that clearance is at least %.1f pt "
                                 "(tag radius plus half its edge plus %.1f pt); cranks and foot cups are cleared; "
                                 "motors and balls are bought-part envelopes; the motor plate is a feature of the "
                                 "carrier" % (need, TAG_CLEAR)),
                        "cleared_parts": sorted(cleared), "citations": hold_cites,
                        "tags": tag_out, "held_but_untagged": untagged},
        "scale_bars": bars,
        "output": {"width_in": C.tk.HERO_SIZE_IN[0], "height_in": C.tk.HERO_SIZE_IN[1], "dpi": DPI,
                   "px": [W, H], "supersample": SS, "formats": ["pdf", "png"]},
        "panels_px": {"a": list(BOX_A), "b": list(BOX_B), "c_column": list(COL_C), "c_render_box": list(box_c)},
        "stats": {"a": panel_stats(ra), "b": panel_stats(rb), "c": panel_stats(rc),
                  "checks": report},
        "stl_vs_step": stl_vs_step,
        "citations": A.citations(),
        "command": C.command_for(SCRIPT),
        "tools": C.tool_versions(),
    }
    C.write_sidecar(STEM, jsonable(payload))
    debug("placed", [(c.text, c.attach, c.anchor, c.theta, round(c.score, 1)) for c in placed])


if __name__ == "__main__":
    main()
