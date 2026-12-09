"""Leader-label placement for map panels (tk2026p11).

Labels get a 0.4 pt leader at an exact house angle (tk_plot_style.LEADER_ANGLES_DEG)
and an opaque white box. A label may only sit on cells the caller marks free (for
the clearance maps: the hatched beyond-taper region), inside its axes, off every
marker, off other labels and off other leaders. Candidates are tried from the
cheapest (short leader, up-right) to the dearest; the first that fits is kept.
"""
import math

import numpy as np

import p11plot as pp

PENALTY = {45.0: 0.0, 30.0: 1.0, 60.0: 1.0, 0.0: 2.5, 315.0: 4.0, 330.0: 4.0, 135.0: 4.5,
           150.0: 5.0, 120.0: 5.0, 300.0: 5.5, 180.0: 6.0, 225.0: 8.0, 210.0: 8.0, 240.0: 8.0}
LENGTHS = (5.0, 7.0, 9.0, 11.0, 13.0, 15.0, 18.0, 21.0, 24.0, 28.0, 32.0, 36.0, 40.0, 45.0)
BOX_PAD = 0.18  # p11plot.BOX pad, in units of the font size


def free_cells(status, mcp, abd, allowed=(1,)):
    """free(x0, x1, y0, y1) in data units: True when every grid cell the rectangle
    touches has a status in `allowed` (cells are 1 deg x 0.25 deg, centred on the grid)."""
    dm = 0.5 * float(mcp[1] - mcp[0])
    da = 0.5 * float(abd[1] - abd[0])
    allowed = np.asarray(allowed)

    def free(x0, x1, y0, y1):
        j = np.nonzero((mcp + dm > x0) & (mcp - dm < x1))[0]
        i = np.nonzero((abd + da > y0) & (abd - da < y1))[0]
        if len(i) == 0 or len(j) == 0:
            return True
        return bool(np.isin(status[np.ix_(i, j)], allowed).all())
    return free


def _seg_hits_box(p, q, box, inset=0.3):
    x0, y0, x1, y1 = box[0] + inset, box[1] + inset, box[2] - inset, box[3] - inset
    for t in np.linspace(0.0, 1.0, 41):
        x = p[0] + t * (q[0] - p[0])
        y = p[1] + t * (q[1] - p[1])
        if x0 < x < x1 and y0 < y < y1:
            return True
    return False


def _seg_point_dist(p, q, c):
    p, q, c = (np.asarray(v, dtype=float) for v in (p, q, c))
    d = q - p
    L2 = float(d @ d)
    t = 0.0 if L2 == 0 else min(max(float((c - p) @ d) / L2, 0.0), 1.0)
    return float(np.linalg.norm(p + t * d - c))


class Placer:
    """Places labels in one axes. Register every marker first (add_marker)."""

    def __init__(self, ax, free=None, fontsize=None, margin_pt=0.6):
        self.ax = ax
        self.fig = ax.figure
        self.renderer = self.fig.canvas.get_renderer()
        self.k = 72.0 / self.fig.dpi
        self.free = free
        self.fontsize = fontsize or pp.FS["tick"]
        self.margin = margin_pt
        self.boxes = []
        self.segs = []
        self.markers = []
        self.labels = []
        self.problems = []
        self.log = []

    def pt(self, xy):
        return pp.data_to_pt(self.ax, xy)[0]

    def add_marker(self, xy, r_pt):
        x, y = self.pt(xy)
        self.markers.append((float(x), float(y), float(r_pt)))

    def add_box_pt(self, box):
        """Reserve a region (x0, y0, x1, y1) in points, e.g. a label placed by hand."""
        self.boxes.append(tuple(box))

    def _extent(self, text, anchor_pt, ha, va, linespacing):
        from matplotlib.transforms import IdentityTransform
        t = self.fig.text(anchor_pt[0] / self.k, anchor_pt[1] / self.k, text,
                          transform=IdentityTransform(), ha=ha, va=va, fontsize=self.fontsize,
                          linespacing=linespacing)
        bb = t.get_window_extent(renderer=self.renderer)
        t.remove()
        pad = BOX_PAD * self.fontsize
        return (bb.x0 * self.k - pad, bb.y0 * self.k - pad, bb.x1 * self.k + pad, bb.y1 * self.k + pad)

    def candidates(self, angles=None, lengths=LENGTHS, modes=("side", "end")):
        angles = PENALTY.keys() if angles is None else angles
        out = []
        for a in angles:
            for L in lengths:
                for m in modes:
                    if m == "end" and a in (0.0, 180.0):
                        continue
                    out.append((L + 2.0 * PENALTY.get(a, 9.0) + (1.5 if m == "end" else 0.0), a, L, m))
        out.sort()
        return [(a, L, m) for (_, a, L, m) in out]

    def fits(self, text, xy, angle, length, mode, shrink, linespacing, own=None):
        xs, ys = self.pt(xy)
        rad = math.radians(angle)
        ux, uy = math.cos(rad), math.sin(rad)
        dx, dy = length * ux, length * uy
        if mode == "side":
            ha = "left" if dx > 1e-9 else ("right" if dx < -1e-9 else "center")
            va = "center"
        else:
            ha, va = "center", ("bottom" if dy > 0 else "top")
        anchor = (xs + dx, ys + dy)
        box = self._extent(text, anchor, ha, va, linespacing)
        ax0, ay0, ax1, ay1 = pp.axes_box_pt(self.ax)
        m = self.margin
        if box[0] < ax0 + m or box[1] < ay0 + m or box[2] > ax1 - m or box[3] > ay1 - m:
            return None
        if self.free is not None:
            inv = self.ax.transData.inverted()
            (x0, y0), (x1, y1) = inv.transform(np.array([[box[0], box[1]], [box[2], box[3]]]) / self.k)
            if not self.free(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)):
                return None
        for (x, y, r) in self.markers:
            if box[0] - r < x < box[2] + r and box[1] - r < y < box[3] + r:
                return None
        for b in self.boxes:
            if box[0] < b[2] + m and b[0] < box[2] + m and box[1] < b[3] + m and b[1] < box[3] + m:
                return None
        start = (xs + shrink * ux, ys + shrink * uy)
        if mode == "side":
            attach = (box[0] if ha == "left" else box[2] if ha == "right" else 0.5 * (box[0] + box[2]),
                      0.5 * (box[1] + box[3]))
        else:
            attach = (0.5 * (box[0] + box[2]), box[1] if va == "bottom" else box[3])
        for b in self.boxes:
            if _seg_hits_box(start, attach, b):
                return None
        for (x, y, r) in self.markers:
            if own is not None and abs(x - own[0]) < 1e-6 and abs(y - own[1]) < 1e-6:
                continue
            if _seg_point_dist(start, attach, (x, y)) < r + 0.4:
                return None
        for (p, q) in self.segs:
            if _seg_hits_box(p, q, box, inset=-0.4):
                return None
        return dict(ha=ha, va=va, box=box, seg=(start, attach))

    def place(self, text, xy, *, shrink=3.5, angles=None, lengths=LENGTHS, modes=("side", "end"),
              linespacing=1.12, alternatives=(), tag=""):
        """Place `text` (or the first alternative that fits) pointing at xy. Returns the
        annotation or None (and records a problem)."""
        own = tuple(self.pt(xy))
        for txt in (text,) + tuple(alternatives):
            for (a, L, mode) in self.candidates(angles, lengths, modes):
                f = self.fits(txt, xy, a, L, mode, shrink, linespacing, own=own)
                if f is None:
                    continue
                ann = pp.callout(self.ax, txt, xy, a, L, box=True, shrink=shrink, ha=f["ha"], va=f["va"],
                                 fontsize=self.fontsize, linespacing=linespacing)
                self.boxes.append(f["box"])
                self.segs.append(f["seg"])
                self.labels.append(ann)
                self.log.append({"tag": tag, "text": txt, "angle_deg": a, "leader_pt": L, "mode": mode})
                return ann
        self.problems.append("no room for label %r (%s)" % (text, tag))
        print("[place] no room for label %r (%s)" % (text, tag))
        return None
