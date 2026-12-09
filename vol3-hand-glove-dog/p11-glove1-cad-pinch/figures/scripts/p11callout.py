"""Raster-checked callouts for the Paper 11 plates (Figs 1 and 6).

cad_plate_spec.md section 9 asks for a 1.6 pt ink dot on a visible surface of the part and
one straight 0.4 pt tkslatedeep leader at 0, 30, 45 or 60 degrees from horizontal (mirrored
angles allowed, never vertical). Labels sit in aligned columns in white space. Leaders never
cross each other or a label, and cross a silhouette only at their anchor.

A Panel wraps one rendered cell of a plate. The render's owner map (p11render.Render.owner:
the item seen at each final pixel) gives the object masks. A 1-bit raster ('blocked') collects
everything already drawn on top, each footprint grown by DRAWN_CLEAR_PT: leaders, dots, label
boxes, dimension lines, insets.

A Callout names its part (item-name patterns, or a mask for an overlay line), an optional
preferred anchor and one or more label columns ('slots'). The anchors are the part's pixels on
a GRID_IN grid (coarsened until there are at most N_ANCHORS), at least inset_pt inside the part.
Every candidate (anchor, angle, column) is costed: leader length, plus distance from the hint,
plus a small penalty for steeper angles, plus the slot's extra cost. A slot may carry a fifth
element, an extra cost in inches (the figure scripts use it to prefer columns that other labels
already use). The label-box tests are vectorised. Candidates whose box has room are then walked
in order of cost, and the first one that passes every test wins, so the choice is the cheapest
valid candidate overall. Each candidate is checked pixel by pixel:
- the leader starts on its part and may run inside it;
- it must leave the part into the ground and then keep LEADER_CLEAR_PT from every object;
- it must not touch anything already drawn;
- the label box keeps LABEL_CLEAR_PT from every object and stays inside the cell.
Panel.set_keepout() bars label boxes from given pixels, such as the enclosed pockets of a
render. A callout with no valid candidate becomes a problem that says which test stopped it,
and the figure scripts fail closed on problems. Panel.snapshot() and Panel.restore() let a script
retry a panel's callouts in another order. Nothing is placed by hand.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import p11common as pc

INK, SLATEDEEP, SLATE = pc.INK, pc.SLATEDEEP, pc.SLATE
FONT_PT = 7.0
LINESPACING = 1.12
LEADER_PT = 0.4
DOT_PT = 1.6
GAP_PT = 1.5  # leader end to text
LEADER_CLEAR_PT = 1.0  # leader centreline to every object once it is clear of its own part
LABEL_CLEAR_PT = 2.0  # label box to every object
DRAWN_CLEAR_PT = 1.5  # anything new to anything already drawn
MIN_OUT_IN = 0.05  # visible leader outside its part
MARGIN_IN = 0.02  # labels and leaders stay this far inside the cell
GRID_IN = 0.02  # anchor sampling step (coarsened for large parts, see N_ANCHORS)
N_ANCHORS = 1500  # at most this many anchors per callout
MAX_WALKS = 60000  # leaders walked per callout before it is reported as failed
ANGLES = {"R": (0, 30, 330, 45, 315, 60, 300), "L": (180, 150, 210, 135, 225, 120, 240)}
ANGLE_COST_IN = 0.03
HINT_WEIGHT = 1.5
YPREF_WEIGHT = 1.0


def _sat(mask):
    s = np.zeros((mask.shape[0] + 1, mask.shape[1] + 1), np.int64)
    s[1:, 1:] = np.cumsum(np.cumsum(mask, axis=0, dtype=np.int64), axis=1)
    return s


def _box_sum(s, u0, v0, u1, v1):
    """Count of set pixels with u0 <= u < u1 and v0 <= v < v1 (clipped to the image)."""
    H, W = s.shape[0] - 1, s.shape[1] - 1
    u0, v0 = int(max(0, math.floor(u0))), int(max(0, math.floor(v0)))
    u1, v1 = int(min(W, math.ceil(u1))), int(min(H, math.ceil(v1)))
    if u1 <= u0 or v1 <= v0:
        return 0
    return int(s[v1, u1] - s[v0, u1] - s[v1, u0] + s[v0, u0])


def _box_sum_v(s, u0, v0, u1, v1):
    """_box_sum for arrays of boxes."""
    H, W = s.shape[0] - 1, s.shape[1] - 1
    u0 = np.clip(np.floor(u0), 0, W).astype(np.int64)
    v0 = np.clip(np.floor(v0), 0, H).astype(np.int64)
    u1 = np.clip(np.ceil(u1), 0, W).astype(np.int64)
    v1 = np.clip(np.ceil(v1), 0, H).astype(np.int64)
    out = s[v1, u1] - s[v0, u1] - s[v1, u0] + s[v0, u0]
    return np.where((u1 > u0) & (v1 > v0), out, 0)


def text_box_in(fig, text, ha="left", va="center", fontsize=FONT_PT, weight="normal", style="normal"):
    """Extent of `text` drawn at a point, relative to that point, in inches with y up."""
    W, H = fig.get_size_inches()
    t = fig.text(0.5, 0.5, text, ha=ha, va=va, fontsize=fontsize, linespacing=LINESPACING,
                 fontweight=weight, fontstyle=style)
    bb = t.get_window_extent(renderer=fig.canvas.get_renderer())
    t.remove()
    d = fig.dpi
    cx, cy = 0.5 * W * d, 0.5 * H * d
    return ((bb.x0 - cx) / d, (bb.y0 - cy) / d, (bb.x1 - cx) / d, (bb.y1 - cy) / d)


@dataclass(eq=False)
class Callout:
    text: str
    own: tuple = ()  # item-name patterns (exact, or prefix + '*')
    slots: tuple = ()  # (side 'L' | 'R', column x, top y, bottom y[, extra cost in]): cell inches, top-left
    hint: tuple | None = None  # preferred anchor, cell inches from the top-left
    inset_pt: float = 1.8  # anchor at least this far inside its part
    own_mask: np.ndarray | None = None  # part given as a mask (an overlay line) instead of items
    anchor_mask: np.ndarray | None = None  # anchors only here (added to the part)
    cross_ghost: bool = False  # the leader may run over ghost context
    exit_band_pt: float | None = None  # after leaving its part, only overlap is tested this far
    start_free_pt: float = 0.0  # drawn overlays ignored this far from the anchor
    ypref: float | None = None  # preferred label y, cell inches from the top
    fontsize: float = FONT_PT
    max_len_in: float = 1.6
    n_anchors: int = N_ANCHORS


class Panel:
    """One cell of a plate: masks from its render plus everything drawn on it so far."""

    def __init__(self, key, cell, dpi, render=None, ghost_names=()):
        self.key = key
        self.cell = tuple(float(v) for v in cell)
        self.dpi = float(dpi)
        x0, y0, w, h = self.cell
        self.W, self.H = int(round(w * dpi)), int(round(h * dpi))
        self.render = render
        if render is not None:
            if render.owner.shape != (self.H, self.W):
                raise ValueError("panel %s: render %s does not cover the cell %s"
                                 % (key, render.owner.shape, (self.H, self.W)))
            gset = set(ghost_names)
            gidx = [k for k, n in enumerate(render.names) if n in gset]
            self.obj = render.owner >= 0
            self.ghost = np.isin(render.owner, gidx) if gidx else np.zeros_like(self.obj)
        else:
            self.obj = np.zeros((self.H, self.W), bool)
            self.ghost = np.zeros_like(self.obj)
        self.solid = self.obj & ~self.ghost
        self._refresh_obj()
        self.img = Image.new("L", (self.W, self.H), 0)
        self.pen = ImageDraw.Draw(self.img)
        self._blocked = None
        self._bsat = None
        self.placed = []
        self.problems = []
        self.margin = MARGIN_IN * self.dpi
        self.min_out = MIN_OUT_IN * self.dpi
        self.keepout = None  # optional: callout label boxes may not touch these pixels
        self._ksat = None

    def set_keepout(self, mask):
        """Pixels no callout label may cover (enclosed pockets of the render, say)."""
        self.keepout = None if mask is None else np.asarray(mask, bool)
        self._ksat = None if mask is None else _sat(self.keepout)

    # --- masks ---------------------------------------------------------------------------
    def _refresh_obj(self):
        self.obj_sat = _sat(self.obj)
        self.dist_obj = ndimage.distance_transform_edt(~self.obj)
        self.dist_solid = ndimage.distance_transform_edt(~self.solid)

    def add_objects(self, mask, ghost=False):
        """Treat extra pixels (an inset picture, say) as objects from now on."""
        self.obj = self.obj | mask
        if ghost:
            self.ghost = self.ghost | (mask & ~self.solid)
        else:
            self.solid = self.solid | mask
        self._refresh_obj()

    @property
    def blocked(self):
        if self._blocked is None:
            self._blocked = np.asarray(self.img, dtype=np.uint8) > 0
            self._bsat = _sat(self._blocked)
        return self._blocked

    # --- units ---------------------------------------------------------------------------
    def px(self, pt):
        return pt * self.dpi / 72.0

    def fig_xy(self, u, v):
        x0, y0, w, h = self.cell
        return (x0 + u / self.dpi, y0 + h - v / self.dpi)

    def cell_uv(self, x, y):
        """Figure inches -> cell pixels."""
        x0, y0, w, h = self.cell
        return ((x - x0) * self.dpi, (y0 + h - y) * self.dpi)

    # --- drawing reservations -----------------------------------------------------------------
    def block_line(self, pts, width_pt, clear_pt=DRAWN_CLEAR_PT):
        pts = [(float(p[0]), float(p[1])) for p in pts if np.all(np.isfinite(p))]
        if len(pts) < 2:
            return
        w = max(1, int(round(self.px(width_pt + 2.0 * clear_pt))))
        self.pen.line(pts, fill=255, width=w, joint="curve")
        r = 0.5 * w
        for p in (pts[0], pts[-1]):
            self.pen.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)
        self._blocked = None

    def block_lines(self, lines, width_pt, clear_pt=DRAWN_CLEAR_PT):
        for ln in lines:
            self.block_line(ln, width_pt, clear_pt)

    def block_box(self, box, clear_pt=DRAWN_CLEAR_PT):
        p = self.px(clear_pt)
        self.pen.rectangle([box[0] - p, box[1] - p, box[2] + p, box[3] + p], fill=255)
        self._blocked = None

    def block_disk(self, u, v, r_px, clear_pt=DRAWN_CLEAR_PT):
        r = r_px + self.px(clear_pt)
        self.pen.ellipse([u - r, v - r, u + r, v + r], fill=255)
        self._blocked = None

    def block_poly(self, pts, clear_pt=DRAWN_CLEAR_PT):
        """Reserve a filled polygon (a rotated text box, say), grown by clear_pt."""
        pts = [(float(p[0]), float(p[1])) for p in pts]
        self.pen.polygon(pts, fill=255)
        w = max(1, int(round(self.px(2.0 * clear_pt))))
        self.pen.line(pts + [pts[0]], fill=255, width=w, joint="curve")
        self._blocked = None

    def poly_free(self, pts, obj_clear_pt=LABEL_CLEAR_PT, objects=True, inside=True):
        """True if a filled polygon keeps obj_clear_pt from objects, touches nothing drawn and
        stays inside the cell margin."""
        pts = np.asarray(pts, float)
        m = self.margin
        if inside and (pts[:, 0].min() < m or pts[:, 1].min() < m or pts[:, 0].max() > self.W - m
                       or pts[:, 1].max() > self.H - m):
            return False
        mask = poly_mask((self.H, self.W), pts)
        if (mask & self.blocked).any():
            return False
        if objects and (self.dist_obj[mask] < self.px(obj_clear_pt)).any():
            return False
        return True

    def box_free(self, box, obj_clear_pt=LABEL_CLEAR_PT, inside=True, objects=True):
        u0, v0, u1, v1 = box
        m = self.margin
        if inside and (u0 < m or v0 < m or u1 > self.W - m or v1 > self.H - m):
            return False
        if objects:
            p = self.px(obj_clear_pt)
            if _box_sum(self.obj_sat, u0 - p, v0 - p, u1 + p, v1 + p):
                return False
        self.blocked  # refresh the summed-area table
        return _box_sum(self._bsat, u0, v0, u1, v1) == 0

    def line_free(self, pts, clear_pt=LEADER_CLEAR_PT, objects=True, step=1.0):
        """True if a polyline keeps clear_pt from objects and touches nothing drawn."""
        blocked = self.blocked
        clear = self.px(clear_pt)
        for a, b in zip(pts[:-1], pts[1:]):
            n = int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step)) + 1
            t = np.linspace(0.0, 1.0, n)
            u = a[0] + (b[0] - a[0]) * t
            v = a[1] + (b[1] - a[1]) * t
            if u.min() < 0 or v.min() < 0 or u.max() > self.W - 1 or v.max() > self.H - 1:
                return False
            iu, iv = u.astype(np.int64), v.astype(np.int64)
            if blocked[iv, iu].any():
                return False
            if objects and (self.dist_obj[iv, iu] < clear).any():
                return False
        return True

    # --- retries ---------------------------------------------------------------------------
    def snapshot(self):
        """Drawn reservations, placed callouts and problems (place() changes nothing else)."""
        return (self.img.copy(), list(self.placed), list(self.problems))

    def restore(self, snap):
        img, placed, problems = snap
        self.img = img.copy()
        self.pen = ImageDraw.Draw(self.img)
        self._blocked = None
        self._bsat = None
        self.placed = list(placed)
        self.problems = list(problems)

    # --- callouts -------------------------------------------------------------------------
    def _walk(self, a, e, own, other, dist, clear, band, free0, blocked):
        """Test one leader from anchor a to end e (cell px). Returns (length, None) or (None, reason)."""
        L = math.hypot(e[0] - a[0], e[1] - a[1])
        n = int(math.ceil(L)) + 1
        t = np.linspace(0.0, 1.0, n)
        u = a[0] + (e[0] - a[0]) * t
        v = a[1] + (e[1] - a[1]) * t
        m = self.margin
        if u.min() < m or v.min() < m or u.max() > self.W - 1 - m or v.max() > self.H - 1 - m:
            return None, "leaves the cell"
        iu, iv = u.astype(np.int64), v.astype(np.int64)
        ins = own[iv, iu]
        if not ins[0]:
            return None, "starts off its part"
        outs = np.flatnonzero(~ins)
        if not len(outs):
            return None, "never leaves its part"
        k0 = int(outs[0])
        if ins[k0:].any():
            return None, "re-enters its part"
        if (n - k0) < self.min_out:
            return None, "too little outside its part"
        kb = min(n, k0 + band)
        if other[iv[k0:kb], iu[k0:kb]].any():
            return None, "runs into another part"
        if kb < n and (dist[iv[kb:], iu[kb:]] < clear).any():
            return None, "passes too close to a part"
        if blocked[iv[free0:], iu[free0:]].any():
            return None, "crosses a drawn line or label"
        return L, None

    def _anchors(self, co, src):
        """Anchor pixels (u, v centres) inside src, one per grid square, at most n_anchors. An anchor
        is inset_pt inside the part, or, where the part is thinner than that (a rod, an overlay line),
        on its middle: at least 0.6 of the deepest inside distance within inset_pt of the pixel."""
        inside = ndimage.distance_transform_edt(src)
        inset = self.px(co.inset_pt)
        local = ndimage.maximum_filter(inside, size=2 * int(math.ceil(inset)) + 1)
        ok = src & (inside >= np.minimum(inset, 0.6 * local))
        vs, us = np.nonzero(ok)
        o = np.argsort(-inside[vs, us], kind="stable")  # per grid square, keep the deepest pixel
        vs, us = vs[o], us[o]
        g = max(1, int(round(GRID_IN * self.dpi)))
        while True:  # one anchor per occupied grid square, so thin parts keep theirs too
            _, first = np.unique((vs // g) * (self.W // g + 1) + us // g, return_index=True)
            if len(first) <= co.n_anchors:
                break
            g += max(1, g // 4)
        first = np.sort(first)
        return us[first] + 0.5, vs[first] + 0.5, inset

    def place(self, co, fig):
        """Place one callout (see the module docstring). Returns the record or None."""
        dpi = self.dpi
        own = co.own_mask.copy() if co.own_mask is not None else self.render.owner_of(*co.own)
        if co.anchor_mask is not None:
            own = own | co.anchor_mask
        if not own.any():
            return self._fail(co, "its part is not visible in this panel")
        au, av, inset = self._anchors(co, co.anchor_mask if co.anchor_mask is not None else own)
        if co.hint is not None:
            dh = np.hypot(au - co.hint[0] * dpi, av - co.hint[1] * dpi) / dpi
        else:
            dh = np.zeros(len(au))
        other = (self.solid if co.cross_ghost else self.obj) & ~own
        dist = self.dist_solid if co.cross_ghost else self.dist_obj
        clear = self.px(LEADER_CLEAR_PT)
        band = int(math.ceil(self.px(co.exit_band_pt if co.exit_band_pt is not None
                                     else LEADER_CLEAR_PT + 0.6)))
        free0 = int(math.ceil(self.px(co.start_free_pt)))
        blocked = self.blocked  # also refreshes the summed-area table
        gap, m, pl = self.px(GAP_PT), self.margin, self.px(LABEL_CLEAR_PT)
        stats = {"anchors": len(au), "in reach": 0, "label room": 0}
        cols = {k: [] for k in ("cost", "ai", "eu", "ev", "cu", "box", "side", "ang")}
        for side in ("R", "L"):
            S = [s_ for s_ in co.slots if s_[0] == side]
            if not S:
                continue
            ha = "left" if side == "R" else "right"
            bx0, by0, bx1, by1 = (b * dpi for b in text_box_in(fig, co.text, ha, fontsize=co.fontsize))
            cu = np.array([s_[1] for s_ in S], float) * dpi
            yt = np.array([s_[2] for s_ in S], float) * dpi
            yb = np.array([s_[3] for s_ in S], float) * dpi
            extra = np.array([float(s_[4]) if len(s_) > 4 else 0.0 for s_ in S])
            eu = cu - gap if side == "R" else cu + gap
            for rank, ang in enumerate(ANGLES[side]):
                c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                tlen = (eu[:, None] - au[None, :]) / c
                ev = av[None, :] - tlen * s
                reach = (tlen > 0) & (tlen <= co.max_len_in * dpi) & (ev >= yt[:, None]) & (ev <= yb[:, None])
                si, ai = np.nonzero(reach)
                stats["in reach"] += len(si)
                if not len(si):
                    continue
                evs, cus = ev[si, ai], cu[si]
                u0, u1, v0, v1 = cus + bx0, cus + bx1, evs - by1, evs - by0
                room = (u0 >= m) & (v0 >= m) & (u1 <= self.W - m) & (v1 <= self.H - m)
                room &= _box_sum_v(self.obj_sat, u0 - pl, v0 - pl, u1 + pl, v1 + pl) == 0
                room &= _box_sum_v(self._bsat, u0, v0, u1, v1) == 0
                if self._ksat is not None:
                    room &= _box_sum_v(self._ksat, u0, v0, u1, v1) == 0
                k = np.flatnonzero(room)
                stats["label room"] += len(k)
                if not len(k):
                    continue
                si, ai = si[k], ai[k]
                cost = tlen[si, ai] / dpi + HINT_WEIGHT * dh[ai] + ANGLE_COST_IN * rank + extra[si]
                if co.ypref is not None:
                    cost = cost + YPREF_WEIGHT * np.abs(evs[k] / dpi - co.ypref)
                cols["cost"].append(cost)
                cols["ai"].append(ai)
                cols["eu"].append(eu[si])
                cols["ev"].append(evs[k])
                cols["cu"].append(cus[k])
                cols["box"].append(np.stack([u0[k], v0[k], u1[k], v1[k]], axis=1))
                cols["side"].append(np.full(len(k), 0 if side == "R" else 1, np.int8))
                cols["ang"].append(np.full(len(k), ang, np.int64))
        if not cols["cost"]:
            return self._fail(co, "no valid anchor, angle and slot (%s)" % ", ".join(
                "%s %d" % kv for kv in stats.items()))
        C = {k: np.concatenate(v) for k, v in cols.items()}
        order = np.argsort(C["cost"], kind="stable")
        reasons = {}
        best = None
        for j in order[:MAX_WALKS]:
            a = (float(au[C["ai"][j]]), float(av[C["ai"][j]]))
            e = (float(C["eu"][j]), float(C["ev"][j]))
            L, why = self._walk(a, e, own, other, dist, clear, band, free0, blocked)
            if L is None:
                reasons[why] = reasons.get(why, 0) + 1
                continue
            best = (float(C["cost"][j]), a, e, (float(C["cu"][j]), e[1]), "left" if C["side"][j] == 0 else "right",
                    tuple(float(x) for x in C["box"][j]), int(C["ang"][j]))
            break
        if best is None:
            tried = sum(reasons.values())
            why = "; ".join("%s %d" % kv for kv in sorted(reasons.items(), key=lambda kv: -kv[1]))
            return self._fail(co, "no valid anchor, angle and slot (%s; leaders tried %d%s: %s)" % (
                ", ".join("%s %d" % kv for kv in stats.items()), tried,
                ", capped" if tried >= MAX_WALKS else "", why))
        cost, a, e, txy, ha, box, ang = best
        self.block_line([a, e], LEADER_PT)
        self.block_disk(a[0], a[1], self.px(DOT_PT / 2.0))
        self.block_box(box)
        rec = dict(text=co.text, anchor=a, end=e, text_xy=txy, ha=ha, box=box, angle=ang,
                   fontsize=co.fontsize, cost=round(cost, 4), inset_px=round(float(inset), 2),
                   walks=sum(reasons.values()) + 1)
        self.placed.append(rec)
        return rec

    def _fail(self, co, why):
        msg = "panel %s: callout %r: %s" % (self.key, co.text.replace("\n", " "), why)
        self.problems.append(msg)
        print("[callout] " + msg)
        return None

    def draw(self, ov):
        """Draw the placed callouts on the overlay axes (figure inches)."""
        for p in self.placed:
            ax_, ay_ = self.fig_xy(*p["anchor"])
            ex, ey = self.fig_xy(*p["end"])
            tx, ty = self.fig_xy(*p["text_xy"])
            ov.plot([ax_, ex], [ay_, ey], color=SLATEDEEP, lw=LEADER_PT, linestyle="-",
                    solid_capstyle="butt", zorder=20)
            ov.plot([ax_], [ay_], linestyle="none", marker="o", markersize=DOT_PT,
                    markeredgewidth=0.0, color=INK, zorder=21)
            p["artist"] = ov.text(tx, ty, p["text"], ha=p["ha"], va="center", fontsize=p["fontsize"],
                                  color=INK, linespacing=LINESPACING, zorder=21)

    def verify(self, fig, artists=()):
        """Re-measure drawn texts and test them against the object mask and the cell."""
        rnd = fig.canvas.get_renderer()
        out = []
        arts = [(p["text"], p["artist"]) for p in self.placed if "artist" in p] + list(artists)
        for text, art in arts:
            bb = art.get_window_extent(renderer=rnd)
            u0, v1 = self.cell_uv(bb.x0 / fig.dpi, bb.y0 / fig.dpi)
            u1, v0 = self.cell_uv(bb.x1 / fig.dpi, bb.y1 / fig.dpi)
            name = text.replace("\n", " ")
            if _box_sum(self.obj_sat, u0, v0, u1, v1):
                out.append("panel %s: text %r covers the render" % (self.key, name))
            if u0 < -0.5 or v0 < -0.5 or u1 > self.W + 0.5 or v1 > self.H + 0.5:
                out.append("panel %s: text %r leaves its cell" % (self.key, name))
        for m in out:
            print("[verify] " + m)
        self.problems += out
        return out

    def records(self):
        """Placed callouts for the sidecar (figure inches, rounded)."""
        out = []
        for p in self.placed:
            a = self.fig_xy(*p["anchor"])
            t = self.fig_xy(*p["text_xy"])
            out.append({"text": p["text"].replace("\n", " "), "anchor_in": [round(a[0], 3), round(a[1], 3)],
                        "label_in": [round(t[0], 3), round(t[1], 3)], "ha": p["ha"],
                        "leader_deg": p["angle"],
                        "leader_in": round(math.hypot(p["end"][0] - p["anchor"][0],
                                                      p["end"][1] - p["anchor"][1]) / self.dpi, 3)})
        return out


def overlap_problems(fig, artists):
    """Pairwise overlaps between drawn texts anywhere in the figure (figure inches)."""
    rnd = fig.canvas.get_renderer()
    ext = []
    for name, art in artists:
        bb = art.get_window_extent(renderer=rnd)
        ext.append((name.replace("\n", " "), (bb.x0, bb.y0, bb.x1, bb.y1)))
    out = []
    for i in range(len(ext)):
        for j in range(i + 1, len(ext)):
            a, b = ext[i][1], ext[j][1]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                out.append("texts overlap: %r and %r" % (ext[i][0], ext[j][0]))
    for m in out:
        print("[verify] " + m)
    return out


def poly_mask(shape, pts):
    """Boolean mask of a filled polygon (cell pixels)."""
    img = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(img).polygon([(float(p[0]), float(p[1])) for p in pts], fill=255)
    return np.asarray(img, dtype=np.uint8) > 0


def line_mask(shape, lines, width_px):
    """Boolean mask of polylines (cell pixels), drawn `width_px` wide."""
    img = Image.new("L", (shape[1], shape[0]), 0)
    pen = ImageDraw.Draw(img)
    w = max(1, int(round(width_px)))
    for ln in lines:
        pts = [(float(p[0]), float(p[1])) for p in ln if np.all(np.isfinite(p))]
        if len(pts) >= 2:
            pen.line(pts, fill=255, width=w, joint="curve")
    return np.asarray(img, dtype=np.uint8) > 0
