"""Annotation canvas and layout checks shared by the P09 plate figures.

`Annot` puts one transparent axes over the whole figure whose data units are
inches from the lower-left corner. Labels, leaders, scale bars and headers are
drawn there, so every check below works in one coordinate system. Leaders are
0.4 pt slatedeep polylines whose segments snap to the house angles (0, 30, 45,
60 degrees and their mirrors; never vertical), each ending in a 1.6 pt ink dot
on its anchor. `problems()` reports overlapping labels, leaders that cross a
label other than their own, and leaders that cross each other.
"""

from __future__ import annotations

import math
import os

import numpy as np

import _p09_common as C

tk = C.tk
CAP_H = 0.7275          # Inter cap height (em)
GAP_LABEL = 1.5 / 72.0  # gap between a leader's end and its label


class Annot:
    def __init__(self, fig, W, H):
        self.fig, self.W, self.H = fig, float(W), float(H)
        ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
        ax.set_xlim(0.0, W)
        ax.set_ylim(0.0, H)
        ax.set_axis_off()
        ax.set_zorder(10)
        self.ax = ax
        self.leaders = []      # (label, own text artist or None, polyline in inches)
        self.guards = []       # (name, polyline in inches): leader-free strokes (e.g. silhouettes)

    # -------------------------------------------------------------- text
    def size(self, s, fs=7.0, weight="normal"):
        """(width, height) of a one-line label in inches (fig.dpi read live)."""
        t = self.ax.text(0.0, 0.0, s, fontsize=fs, fontweight=weight)
        bb = t.get_window_extent(renderer=self.fig.canvas.get_renderer())
        t.remove()
        return bb.width / self.fig.dpi, bb.height / self.fig.dpi

    def text(self, x, y, s, fs=7.0, color=None, **kw):
        return self.ax.text(x, y, s, fontsize=fs, color=color or tk.INK, **kw)

    def header(self, x, y, letter, desc=""):
        t = self.text(x, y, letter, fs=8.0, fontweight="bold", ha="left", va="baseline")
        if not desc:
            return t
        w = self.size(letter, 8.0, "bold")[0]
        return self.text(x + w + 0.05, y, desc, color=tk.SLATEDEEP, ha="left", va="baseline")

    # -------------------------------------------------------------- leaders
    def dot(self, xy, zorder=6):
        self.ax.plot([xy[0]], [xy[1]], linestyle="none", marker="o", markersize=tk.LINE_WIDTHS_PT["dot"],
                     markeredgewidth=0.0, color=tk.INK, zorder=zorder, clip_on=False)

    def polyline(self, pts, color=None, lw=None, zorder=5, **kw):
        xs, ys = zip(*pts)
        return self.ax.plot(xs, ys, color=color or tk.SLATEDEEP, lw=lw or tk.LINE_WIDTHS_PT["leader"],
                            linestyle=kw.pop("linestyle", "-"), solid_capstyle="butt",
                            solid_joinstyle="miter", zorder=zorder, clip_on=False, **kw)

    def dogleg(self, s, anchor, label_xy, side="right", angles=(45.0, 60.0, 30.0), fs=7.0, color=None,
               dot=True, min_run=0.03, **kw):
        """Callout from `anchor` to a label whose near edge sits at label_xy (inches).
        One snapped diagonal (first angle in `angles` that leaves at least
        `min_run` in of horizontal run) and one horizontal run to the label."""
        xa, ya = float(anchor[0]), float(anchor[1])
        xl, yl = float(label_xy[0]), float(label_xy[1])
        sgn = 1.0 if side == "right" else -1.0
        xend = xl - sgn * GAP_LABEL
        dy = yl - ya
        if abs(dy) < 1e-6:
            pts = [(xa, ya), (xend, ya)]
        else:
            pts = None
            for ang in angles:
                dx = abs(dy) / math.tan(math.radians(ang))
                if sgn * (xend - (xa + sgn * dx)) >= min_run - 1e-9:
                    pts = [(xa, ya), (xa + sgn * dx, yl), (xend, yl)]
                    break
            if pts is None:
                raise SystemExit("no room for the leader of %r" % s)
        if sgn * (xend - xa) <= 0:
            raise SystemExit("label of %r is on the wrong side of its anchor" % s)
        self.polyline(pts)
        if dot:
            self.dot((xa, ya))
        t = self.text(xl, yl, s, fs=fs, color=color, ha="left" if side == "right" else "right",
                      va="center", **kw)
        self.leaders.append((s, t, pts))
        return t

    def leader_free(self, name, pts):
        self.guards.append((name, [tuple(map(float, p)) for p in pts]))

    # -------------------------------------------------------------- scale bar
    def scalebar(self, x0, x1, y, label, fs=7.0, zorder=6):
        """House scale bar: 1.2 pt bar, 0.6 pt end ticks 3 pt tall, label 3 pt above."""
        self.ax.plot([x0, x1], [y, y], color=tk.INK, lw=1.2, linestyle="-", solid_capstyle="butt",
                     zorder=zorder, clip_on=False)
        for xe in (x0, x1):
            self.ax.plot([xe, xe], [y - 1.5 / 72.0, y + 1.5 / 72.0], color=tk.INK, lw=0.6, linestyle="-",
                         solid_capstyle="butt", zorder=zorder, clip_on=False)
        return self.text((x0 + x1) / 2.0, y + 3.0 / 72.0, label, fs=fs, ha="center", va="bottom")

    # -------------------------------------------------------------- coordinates
    def to_in(self, ax, xy):
        """Data coordinates of `ax` to canvas inches (dpi-independent)."""
        p = ax.transData.transform(np.atleast_2d(np.asarray(xy, dtype=float)))
        q = self.ax.transData.inverted().transform(p)
        return q[0] if np.ndim(xy) == 1 else q

    # -------------------------------------------------------------- checks
    def problems(self, tol_px=0.5):
        return layout_problems(self.fig, self.leaders, tol_px, self.guards)

    def finish(self, stem, dpi, extra_checks=()):
        bad = self.problems() + list(extra_checks)
        if bad:
            if os.environ.get("P09_DRAFT"):
                print("DRAFT layout problems:\n  " + "\n  ".join(bad))
            else:
                raise SystemExit("layout problems:\n  " + "\n  ".join(bad))
        C.assert_text_inside(self.fig)
        return C.save(self.fig, stem, dpi=dpi)


# ---------------------------------------------------------------------------
# Geometry of the checks (display pixels)
# ---------------------------------------------------------------------------
def _text_poly(t, renderer):
    bb = t.get_window_extent(renderer=renderer)
    rot = t.get_rotation() % 180.0
    if min(rot, abs(rot - 90.0)) < 1e-6 or t.get_ha() != "center" or t.get_va() != "center":
        return np.array([[bb.x0, bb.y0], [bb.x1, bb.y0], [bb.x1, bb.y1], [bb.x0, bb.y1]])
    t.set_rotation(0.0)
    b0 = t.get_window_extent(renderer=renderer)
    t.set_rotation(rot)
    c = np.array([(bb.x0 + bb.x1) / 2.0, (bb.y0 + bb.y1) / 2.0])
    a = math.radians(rot)
    R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    hw, hh = b0.width / 2.0, b0.height / 2.0
    return np.array([c + R @ np.array(p) for p in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))])


def _overlap(A, B, tol):
    for poly in (A, B):
        for i in range(len(poly)):
            e = poly[(i + 1) % len(poly)] - poly[i]
            n = np.array([-e[1], e[0]])
            if not n.any():
                continue
            n = n / np.hypot(*n)
            pa, pb = A @ n, B @ n
            if pa.max() <= pb.min() + tol or pb.max() <= pa.min() + tol:
                return False
    return True


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _inside(poly, p, tol):
    sgn = 1.0 if _cross(poly[0], poly[1], poly[2]) > 0 else -1.0
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if sgn * _cross(a, b, p) / np.hypot(*(b - a)) < tol:
            return False
    return True


def _segments_cross(p1, p2, q1, q2):
    return (_cross(q1, q2, p1) * _cross(q1, q2, p2) < 0) and (_cross(p1, p2, q1) * _cross(p1, p2, q2) < 0)


def layout_problems(fig, leaders, tol_px=0.5, guards=()):
    from matplotlib.text import Text
    fig.draw_without_rendering()
    r = fig.canvas.get_renderer()
    dpi = fig.dpi
    polys = [(t, _text_poly(t, r)) for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    bad = []
    for i in range(len(polys)):
        for j in range(i + 1, len(polys)):
            if _overlap(polys[i][1], polys[j][1], tol_px):
                bad.append("text overlap: %r / %r" % (polys[i][0].get_text()[:28], polys[j][0].get_text()[:28]))
    for name, own, pts in leaders:
        P = np.asarray(pts, dtype=float) * dpi
        for t, poly in polys:
            if t is own:
                continue
            hit = False
            for a, b in zip(P[:-1], P[1:]):
                n = max(2, int(np.hypot(*(b - a)) / 1.5) + 1)
                if any(_inside(poly, a + s * (b - a), tol_px) for s in np.linspace(0.0, 1.0, n)):
                    hit = True
                    break
            if hit:
                bad.append("leader of %r crosses text %r" % (name[:24], t.get_text()[:24]))
    for i in range(len(leaders)):
        for j in range(i + 1, len(leaders)):
            Pi, Pj = np.asarray(leaders[i][2]), np.asarray(leaders[j][2])
            if any(_segments_cross(a, b, c, e) for a, b in zip(Pi[:-1], Pi[1:]) for c, e in zip(Pj[:-1], Pj[1:])):
                bad.append("leaders cross: %r / %r" % (leaders[i][0][:24], leaders[j][0][:24]))
    for gname, g in guards:
        G = np.asarray(g, dtype=float)
        for name, _, pts in leaders:
            P = np.asarray(pts, dtype=float)
            # the first leader segment may touch a guard at its anchor; any proper crossing is a fault
            if any(_segments_cross(a, b, c, e) for a, b in zip(P[:-1], P[1:]) for c, e in zip(G[:-1], G[1:])):
                bad.append("leader of %r crosses %s" % (name[:24], gname))
    return bad


def leader_over_render(r, origin_px, leaders, dpi, skip_in=0.025):
    """Samples of each leader (except within `skip_in` of its anchor) that land on
    the rendered subject of render `r`, whose output pixel (0, 0) is the top-left
    corner at canvas pixel `origin_px` (x0_px, y_top_px) at `dpi`."""
    out = []
    H = r.item_buf.shape[0]
    Wd = r.item_buf.shape[1]
    for name, _, pts in leaders:
        P = np.asarray(pts, dtype=float)
        anchor = P[0]
        hits = 0
        for a, b in zip(P[:-1], P[1:]):
            n = max(2, int(np.hypot(*(b - a)) * dpi * 2) + 1)
            for s in np.linspace(0.0, 1.0, n):
                p = a + s * (b - a)
                if np.hypot(*(p - anchor)) < skip_in:
                    continue
                px = (p[0] * dpi - origin_px[0]) * r.ss
                py = (origin_px[1] - p[1] * dpi) * r.ss
                ix, iy = int(px), int(py)
                if 0 <= ix < Wd and 0 <= iy < H and r.item_buf[iy, ix] >= 0:
                    hits += 1
        if hits:
            out.append("leader of %r runs over the render (%d samples)" % (name[:24], hits))
    return out


def closed_ring(points, ccw):
    r = np.asarray(points, dtype=float)
    if np.allclose(r[0], r[-1]):
        r = r[:-1]
    area = 0.5 * float(np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]))
    return r if (area > 0) == ccw else r[::-1]


def rings_path(rings):
    """Compound matplotlib Path from closed rings already oriented (outer CCW, holes CW)."""
    from matplotlib.path import Path
    verts, codes = [], []
    for r_ in rings:
        verts += [tuple(p) for p in r_] + [tuple(r_[0])]
        codes += [Path.MOVETO] + [Path.LINETO] * (len(r_) - 1) + [Path.CLOSEPOLY]
    return Path(verts, codes)
