"""Shared helpers for the Paper 04 figures.

Every figure script in this folder imports this module. It

* pins the thread and bytecode environment before numpy or matplotlib load;
* finds the Inter .ttf files without writing an absolute path anywhere;
* applies the series style from ``_design_system/tk_plot_style.py``;
* reads the frozen number registry in ``data/<figure>.json`` so that every
  printed number comes from a provenance-checked sidecar;
* provides ``Canvas``, an inch-coordinate drawing surface for diagrams that
  records boxes, edges and text so layout can be checked mechanically;
* runs the number check (every numeric token printed in a figure must be a
  registry entry, and every registry entry must be printed), the layout
  check (no overlapping text, text inside its box, no edge crossings, no edge
  through text or a foreign box), then saves PDF and PNG through
  ``tk_plot_style.save_tk_fig`` and audits the bytes of both files.

Run figure scripts from anywhere with
``PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python3 -B figures/<script>.py``.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import zlib
from pathlib import Path

sys.dont_write_bytecode = True
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.setdefault("TK_STRICT_FONTS", "1")

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
DATA = HERE / "data"
DS = (HERE / ".." / ".." / ".." / "_design_system").resolve()
if str(DS) not in sys.path:
    sys.path.insert(0, str(DS))


def _find_font_dir() -> None:
    """Point TK_FONT_DIR at a folder holding Inter-Regular.ttf (no literal paths)."""
    if os.environ.get("TK_FONT_DIR"):
        return
    home = Path.home()
    for cand in (home / "Library" / "Fonts", home / ".local" / "share" / "fonts",
                 home / ".fonts"):
        if (cand / "Inter-Regular.ttf").is_file():
            os.environ["TK_FONT_DIR"] = str(cand)
            return


_find_font_dir()

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402
from matplotlib.text import Text  # noqa: E402

import tk_plot_style as tk  # noqa: E402

FAMILY = tk.apply_tk_style(strict=True)
P = tk.TK_PALETTE
TONES = tk.TK_PLATE_TONES
FS = tk.FONT_SIZES_PT
LW = tk.LINE_WIDTHS_PT
PT = 1.0 / 72.0  # one point in inches

# Product, standard and part designations that contain digits are names, not
# measured quantities; p04_tokens removes them (and git hashes) before the
# number check.
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from p04_tokens import GLOBAL_NAMES, HASH_RE, NUM_RE, tokens  # noqa: E402,F401


# ---------------------------------------------------------------------------
# Number registry
# ---------------------------------------------------------------------------
class Numbers:
    """Frozen numbers for one figure, read from data/<figure>.json."""

    def __init__(self, figure: str):
        self.path = DATA / f"{figure}.json"
        self.doc = json.loads(self.path.read_text(encoding="utf-8"))
        self.entries = {e["id"]: e for e in self.doc["numbers"]}
        self.used: set[str] = set()

    def __call__(self, key: str) -> str:
        self.used.add(key)
        return self.entries[key]["text"]

    def value(self, key: str) -> float:
        self.used.add(key)
        return float(self.entries[key]["value"])

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self.doc.get("names", ()))

    @property
    def structural(self) -> tuple[str, ...]:
        return tuple(self.doc.get("structural_tokens", ()))


def figure_texts(fig) -> list[Text]:
    """Visible Text artists, excluding axis tick labels (scale, not claims)."""
    tick_ids = set()
    for ax in fig.axes:
        for t in ax.get_xticklabels() + ax.get_yticklabels():
            tick_ids.add(id(t))
    out = []
    for t in fig.findobj(Text):
        if id(t) in tick_ids or not t.get_visible() or not t.get_text().strip():
            continue
        out.append(t)
    return out


def check_numbers(fig, nums: Numbers) -> dict:
    texts = [t.get_text() for t in figure_texts(fig)]
    for t in texts:
        # an escaped dollar (\$) is a literal glyph; a bare one starts mathtext
        if re.search(r"(?<!\\)\$", t):
            raise AssertionError(f"mathtext is not allowed (embeds non-Inter glyphs): {t!r}")
    names = nums.names
    allowed = set(nums.structural)
    for e in nums.entries.values():
        allowed.update(tokens(e["text"], names))
    printed = []
    bad = []
    for t in texts:
        for tok in tokens(t, names):
            printed.append(tok)
            if tok not in allowed:
                bad.append((tok, t))
    if bad:
        raise AssertionError("numbers printed without a registry entry: %r" % bad)
    joined = " ".join(" ".join(t.split()) for t in texts)
    missing = [k for k, e in nums.entries.items()
               if e.get("printed", True) and e["text"] not in joined]
    if missing:
        raise AssertionError("registry entries not printed in the figure: %r" % missing)
    return {"printed_numeric_tokens": len(printed), "registry_entries": len(nums.entries)}


# ---------------------------------------------------------------------------
# Inch-coordinate canvas for diagrams
# ---------------------------------------------------------------------------
class Canvas:
    """Full-figure axes in inches with bookkeeping for the layout check."""

    def __init__(self, width_in: float, height_in: float):
        self.fig, self.ax = tk.tk_figure(width=width_in, height=height_in, layout="none")
        self.W, self.H = width_in, height_in
        self.ax.set_position([0, 0, 1, 1])
        self.ax.set_xlim(0, width_in)
        self.ax.set_ylim(0, height_in)
        self.ax.axis("off")
        self.boxes: dict[str, tuple[float, float, float, float]] = {}
        self.edges: list[dict] = []
        self.texts: list[tuple[Text, str | None]] = []
        self.free_overlap: set[tuple[int, int]] = set()
        self.data_axes: dict[str, object] = {}
        self.keepouts: list[dict] = []

    # data axes and keep-out zones -------------------------------------------
    def data_ax(self, name, x, y, w, h):
        """A data axes placed in canvas inches; canvas texts, boxes and edges must stay off it."""
        ax = self.fig.add_axes([x / self.W, y / self.H, w / self.W, h / self.H])
        ax.set_facecolor(P["paper"])
        self.data_axes[name] = ax
        return ax

    def keepout(self, name, ax, x0, y0, x1, y1, pad_pt=0.0):
        """A rectangle in ``ax`` data coordinates (reference line, bar, stem) no text may touch.

        ``None`` stands for the matching axes limit; ``pad_pt`` grows the rectangle on every
        side (half a line width, say). The rectangle is clipped to the axes, as the artist is.
        """
        self.keepouts.append({"name": name, "kind": "data", "ax": ax,
                              "xy": (x0, y0, x1, y1), "pad": pad_pt})

    def keepout_marker(self, name, ax, x, y, size_pt):
        """A marker of diameter ``size_pt`` centred on (x, y) in ``ax`` data coordinates."""
        self.keepouts.append({"name": name, "kind": "marker", "ax": ax, "xy": (x, y),
                              "pad": size_pt / 2.0})

    def keepout_in(self, name, rect):
        """A rectangle (x0, y0, x1, y1) in canvas inches."""
        self.keepouts.append({"name": name, "kind": "in", "ax": None, "xy": tuple(rect),
                              "pad": 0.0})

    # boxes -----------------------------------------------------------------
    def box(self, name, x, y, w, h, fc=None, ec=None, lw=None, ls="-", r=0.035, z=1):
        fc = P["paper"] if fc is None else fc
        ec = P["slatedeep"] if ec is None else ec
        lw = LW["axis"] if lw is None else lw
        style = f"round,pad=0,rounding_size={r}" if r > 0 else "square,pad=0"
        patch = FancyBboxPatch((x, y), w, h, boxstyle=style, fc=fc, ec=ec, lw=lw,
                               ls=ls, zorder=z, joinstyle="round")
        self.ax.add_patch(patch)
        if name:
            self.boxes[name] = (x, y, x + w, y + h)
        return patch

    def rect(self, x, y, w, h, fc, ec="none", lw=0.0, z=0.5):
        patch = Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, zorder=z)
        self.ax.add_patch(patch)
        return patch

    # text ------------------------------------------------------------------
    def text(self, x, y, s, size=None, color=None, weight="normal", ha="left",
             va="baseline", container=None, ls=1.0, style="normal", z=5):
        # matplotlib >= 3.11 scales even a single line's extent by linespacing,
        # so single-line labels use 1.0 and stacks are built with lines().
        t = self.ax.text(x, y, s, fontsize=FS["label"] if size is None else size,
                         color=P["ink"] if color is None else color, weight=weight,
                         ha=ha, va=va, linespacing=ls, fontstyle=style, zorder=z,
                         fontfamily=FAMILY)
        self.texts.append((t, container))
        return t

    def lines(self, x, y_top, rows, size=None, gap=1.25, ha="left", container=None):
        """Stack (text, color, weight) rows downward from y_top (first baseline)."""
        size = FS["label"] if size is None else size
        out = []
        y = y_top
        for row in rows:
            if row is None:
                y -= size * gap * PT
                continue
            s, color, weight = (row + (None, "normal"))[:3] if isinstance(row, tuple) else (row, None, "normal")
            out.append(self.text(x, y, s, size=size, color=color, weight=weight or "normal",
                                 ha=ha, container=container))
            y -= size * gap * PT
        return out

    # edges -----------------------------------------------------------------
    def edge(self, pts, color=None, lw=None, ls="-", arrow=True, group=None,
             ends=(None, None), head=4.0, z=3):
        color = P["slatedeep"] if color is None else color
        lw = LW["axis"] if lw is None else lw
        pts = [tuple(map(float, p)) for p in pts]
        xs, ys = zip(*pts)
        if len(pts) > 2:
            self.ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, ls=ls, zorder=z,
                         solid_capstyle="butt", dash_capstyle="butt")
            # final segment carries the arrowhead
        a = FancyArrowPatch(pts[-2], pts[-1],
                            arrowstyle=(f"-|>,head_length={head * 0.11},head_width={head * 0.055}"
                                        if arrow else "-"),
                            mutation_scale=10, color=color, lw=lw, ls=ls, zorder=z,
                            shrinkA=0, shrinkB=0, joinstyle="miter", capstyle="butt")
        self.ax.add_patch(a)
        self.edges.append({"pts": pts, "group": group, "ends": ends})
        return a

    def allow_overlap(self, t1: Text, t2: Text):
        self.free_overlap.add((id(t1), id(t2)))
        self.free_overlap.add((id(t2), id(t1)))


def text_size_in(fig, s: str, size: float | None = None, weight: str = "normal"):
    """Width, height and descent of one line of Inter text, in inches."""
    from matplotlib.font_manager import FontProperties
    renderer = fig.canvas.get_renderer()
    fp = FontProperties(family=FAMILY, size=FS["label"] if size is None else size,
                        weight=weight)
    w, h, d = renderer.get_text_width_height_descent(s, fp, ismath=False)
    return w / fig.dpi, h / fig.dpi, d / fig.dpi


def _row(row):
    """Normalise a row to (text, colour, weight)."""
    if isinstance(row, tuple):
        s, color, weight = (row + (None, "normal"))[:3]
        return s, color, weight or "normal"
    return row, None, "normal"


def rows_width(fig, rows, size: float) -> float:
    """Widest row of a stack, in inches (rows are str or (text, colour, weight))."""
    return max(text_size_in(fig, _row(r)[0], size, _row(r)[2])[0] for r in rows if r is not None)


def block_height(fig, n: int, size: float, gap: float = 1.25) -> float:
    """Height of the extents of n stacked single-line texts, in inches."""
    h, _d = line_box(fig, size)
    return h + (n - 1) * size * gap * PT


def line_box(fig, size: float):
    """Height and descent of one line's extent box (matplotlib pads every line to 'lp')."""
    _w, h, d = text_size_in(fig, "lp", size)
    return h, d


def boxed_lines(cv: "Canvas", name: str, x: float, y: float, w: float, h: float, rows,
                size: float, ha: str = "center", pad_x: float = 0.06, gap: float = 1.25,
                **box_kw):
    """Draw a box with its rows stacked and centred vertically; returns the texts."""
    cv.box(name, x, y, w, h, **box_kw)
    lh, ld = line_box(cv.fig, size)
    block = block_height(cv.fig, len(rows), size, gap)
    first = y + h / 2 + block / 2 - (lh - ld)
    tx = {"center": x + w / 2, "left": x + pad_x, "right": x + w - pad_x}[ha]
    return cv.lines(tx, first, [_row(r) for r in rows], size=size, gap=gap, ha=ha,
                    container=name)


def _bbox_in(t: Text, renderer, fig):
    bb = t.get_window_extent(renderer).transformed(fig.dpi_scale_trans.inverted())
    return (bb.x0, bb.y0, bb.x1, bb.y1)


def _text_box_in(t: Text, renderer, fig):
    """Box of a text for the layout checks, in inches.

    For a single unrotated line with a numeric line spacing, matplotlib 3.11
    pads the glyph ink by a leading that depends on which glyphs the line holds
    (a line of descenders gets its box pushed down), so two well-spaced stacked
    lines can report overlapping extents. Such a line is checked as its glyph
    ink, but never less than the ascent and descent of "lp". Every other text
    (tick labels, multi-line or rotated text) keeps matplotlib's own extent.
    """
    bb = t.get_window_extent(renderer)
    s = t.get_text()
    if (isinstance(t.get_linespacing(), str) or "\n" in s
            or abs(t.get_rotation() % 360.0) > 1e-9):
        return _bbox_in(t, renderer, fig)
    fp = t.get_fontproperties()
    _w, h, d = renderer.get_text_width_height_descent(s, fp, ismath=False)
    _w, hl, dl = renderer.get_text_width_height_descent("lp", fp, ismath=False)
    base = bb.y0 + (bb.height - h) / 2.0 + d
    y0 = base - max(d, dl)
    y1 = base + max(h - d, hl - dl)
    inv = fig.dpi_scale_trans.inverted()
    (x0, y0), (x1, y1) = inv.transform([(bb.x0, y0), (bb.x1, y1)])
    return (float(x0), float(y0), float(x1), float(y1))


def _overlap(a, b, tol=0.0):
    return (min(a[2], b[2]) - max(a[0], b[0]) > tol) and (min(a[3], b[3]) - max(a[1], b[1]) > tol)


def _inside(inner, outer, pad=0.0):
    return (inner[0] >= outer[0] + pad - 1e-9 and inner[1] >= outer[1] + pad - 1e-9 and
            inner[2] <= outer[2] - pad + 1e-9 and inner[3] <= outer[3] - pad + 1e-9)


def _seg_cross(p1, p2, q1, q2):
    """Proper crossing of two segments (shared endpoints do not count)."""
    def orient(a, b, c):
        v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return 0 if abs(v) < 1e-12 else (1 if v > 0 else -1)
    for a in (p1, p2):
        for b in (q1, q2):
            if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6:
                return False
    o1, o2 = orient(p1, p2, q1), orient(p1, p2, q2)
    o3, o4 = orient(q1, q2, p1), orient(q1, q2, p2)
    if o1 != o2 and o3 != o4 and 0 not in (o1, o2, o3, o4):
        return True
    if 0 in (o1, o2, o3, o4):  # collinear overlap
        def on(a, b, c):
            return (min(a[0], b[0]) - 1e-9 <= c[0] <= max(a[0], b[0]) + 1e-9 and
                    min(a[1], b[1]) - 1e-9 <= c[1] <= max(a[1], b[1]) + 1e-9)
        if o1 == 0 and on(p1, p2, q1) or o2 == 0 and on(p1, p2, q2):
            return True
        if o3 == 0 and on(q1, q2, p1) or o4 == 0 and on(q1, q2, p2):
            return True
    return False


def _seg_hits_rect(p, q, r, shrink=0.0):
    x0, y0, x1, y1 = r[0] + shrink, r[1] + shrink, r[2] - shrink, r[3] - shrink
    if x0 >= x1 or y0 >= y1:
        return False
    # Liang-Barsky clip
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if abs(pp) < 1e-12:
            if qq < 0:
                return False
            continue
        t = qq / pp
        if pp < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return False
    return t1 - t0 > 1e-6


def _axes_rect(ax, fig):
    """An axes' rectangle in inches."""
    p = ax.get_position()
    W, H = fig.get_size_inches()
    return (p.x0 * W, p.y0 * H, p.x1 * W, p.y1 * H)


def _keepout_rect(k: dict, fig):
    """Resolve a keep-out zone to inches (after the final draw, so limits are settled)."""
    if k["kind"] == "in":
        return k["xy"]
    ax = k["ax"]
    inv = fig.dpi_scale_trans.inverted()
    pad = k["pad"] * PT
    if k["kind"] == "marker":
        (cx, cy), = inv.transform(ax.transData.transform([k["xy"]]))
        return (cx - pad, cy - pad, cx + pad, cy + pad)
    (xl0, xl1), (yl0, yl1) = ax.get_xlim(), ax.get_ylim()
    x0, y0, x1, y1 = k["xy"]
    x0, x1 = (xl0 if x0 is None else x0), (xl1 if x1 is None else x1)
    y0, y1 = (yl0 if y0 is None else y0), (yl1 if y1 is None else y1)
    (a0, b0), (a1, b1) = inv.transform(ax.transData.transform([(x0, y0), (x1, y1)]))
    r = (min(a0, a1) - pad, min(b0, b1) - pad, max(a0, a1) + pad, max(b0, b1) + pad)
    a = _axes_rect(ax, fig)
    return (max(r[0], a[0]), max(r[1], a[1]), min(r[2], a[2]), min(r[3], a[3]))


def _shown_ticklabels(fig) -> list[Text]:
    """Tick labels that are actually drawn (axes switched on, axis visible)."""
    out = []
    for ax in fig.axes:
        if not ax.axison:
            continue
        for axis in (ax.xaxis, ax.yaxis):
            if not axis.get_visible():
                continue
            out.extend(t for t in axis.get_ticklabels()
                       if t.get_visible() and t.get_text().strip())
    return out


def check_layout(fig, canvas: Canvas | None = None, extra_texts=None, pad_pt=1.0) -> dict:
    """Mechanical layout check. Raises AssertionError listing every violation.

    Extents are measured at 600 dpi so pixel snapping (0.12 pt) stays below the
    0.25 pt overlap tolerance; ``_text_box_in`` says how a text is boxed.
    """
    old_dpi = fig.dpi
    fig.set_dpi(600)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    W, H = fig.get_size_inches()
    problems = []
    texts = figure_texts(fig)
    tick_like = _shown_ticklabels(fig)
    all_texts = texts + tick_like + list(extra_texts or [])
    boxes = {id(t): _text_box_in(t, renderer, fig) for t in all_texts}
    keepouts = ([(k["name"], _keepout_rect(k, fig)) for k in canvas.keepouts]
                if canvas is not None else [])
    fig.set_dpi(old_dpi)
    containers = {}
    if canvas is not None:
        containers = {id(t): c for t, c in canvas.texts}
    free = canvas.free_overlap if canvas is not None else set()
    # text inside canvas
    for t in all_texts:
        b = boxes[id(t)]
        if b[0] < -1e-6 or b[1] < -1e-6 or b[2] > W + 1e-6 or b[3] > H + 1e-6:
            problems.append(f"text outside canvas: {t.get_text()!r} {tuple(round(v, 3) for v in b)}")
    # text-text overlap
    for i in range(len(all_texts)):
        for j in range(i + 1, len(all_texts)):
            a, b = all_texts[i], all_texts[j]
            if (id(a), id(b)) in free:
                continue
            if _overlap(boxes[id(a)], boxes[id(b)], tol=0.25 * PT):
                problems.append(f"text overlap: {a.get_text()!r} / {b.get_text()!r}")
    if canvas is not None:
        pad = pad_pt * PT
        for t, cname in canvas.texts:
            b = boxes[id(t)]
            if cname is not None:
                if not _inside(b, canvas.boxes[cname], pad):
                    problems.append(f"text not inside box {cname}: {t.get_text()!r}")
            for bname, rb in canvas.boxes.items():
                if bname == cname:
                    continue
                if _overlap(b, rb, tol=0.0) and not _inside(rb, b):
                    # text touching a box it does not belong to
                    if cname is not None and _inside(canvas.boxes[cname], rb):
                        continue  # nested container (text sits in an inner box)
                    problems.append(f"text overlaps foreign box {bname}: {t.get_text()!r}")
        # edges
        segs = []
        for k, e in enumerate(canvas.edges):
            for p, q in zip(e["pts"][:-1], e["pts"][1:]):
                segs.append((k, p, q))
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                ki, p1, p2 = segs[i]
                kj, q1, q2 = segs[j]
                if ki == kj:
                    continue
                gi, gj = canvas.edges[ki]["group"], canvas.edges[kj]["group"]
                if gi is not None and gi == gj:
                    continue
                if _seg_cross(p1, p2, q1, q2):
                    problems.append(f"edge crossing: edge {ki} x edge {kj}")
        for k, p, q in segs:
            e = canvas.edges[k]
            for bname, rb in canvas.boxes.items():
                if bname in e["ends"]:
                    continue
                if _seg_hits_rect(p, q, rb, shrink=0.2 * PT):
                    problems.append(f"edge {k} passes through box {bname}")
            for t in all_texts:
                if _seg_hits_rect(p, q, boxes[id(t)], shrink=0.0):
                    problems.append(f"edge {k} passes through text {t.get_text()!r}")
        # texts that are not canvas texts (axes texts, tick and axis labels) vs canvas boxes
        canvas_ids = {id(t) for t, _c in canvas.texts}
        for t in all_texts:
            if id(t) in canvas_ids:
                continue
            for bname, rb in canvas.boxes.items():
                if _overlap(boxes[id(t)], rb, tol=0.0):
                    problems.append(f"axes text overlaps box {bname}: {t.get_text()!r}")
        # data axes: canvas texts, boxes and edges stay off them; their own texts stay inside
        for aname, ax in canvas.data_axes.items():
            ar = _axes_rect(ax, fig)
            for t, _c in canvas.texts:
                if _overlap(boxes[id(t)], ar, tol=0.0):
                    problems.append(f"canvas text on axes {aname}: {t.get_text()!r}")
            for bname, rb in canvas.boxes.items():
                if _overlap(rb, ar, tol=0.0):
                    problems.append(f"box {bname} on axes {aname}")
            for k, p, q in segs:
                if _seg_hits_rect(p, q, ar, shrink=0.0):
                    problems.append(f"edge {k} crosses axes {aname}")
            for t in ax.texts:
                if t.get_visible() and t.get_text().strip() and not _inside(boxes[id(t)], ar):
                    problems.append(f"axes text outside axes {aname}: {t.get_text()!r}")
        # keep-out zones (reference lines, markers, bars, stems): no text may touch them
        for kname, kr in keepouts:
            for t in all_texts:
                if _overlap(boxes[id(t)], kr, tol=0.0):
                    problems.append(f"text on keep-out {kname}: {t.get_text()!r}")
    if problems:
        raise AssertionError("layout check failed:\n  " + "\n  ".join(problems))
    out = {"texts_checked": len(all_texts),
           "boxes_checked": len(canvas.boxes) if canvas else 0,
           "edges_checked": len(canvas.edges) if canvas else 0}
    if canvas is not None and (canvas.data_axes or canvas.keepouts):
        out["data_axes_checked"] = len(canvas.data_axes)
        out["keepouts_checked"] = len(keepouts)
    return out


# ---------------------------------------------------------------------------
# Byte-level audits of the saved files
# ---------------------------------------------------------------------------
def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# home-directory path tokens, built by concatenation (as _design_system/validate_bib.py
# does) so a plain grep of the figure scripts for leaked paths stays empty
_PATH_LEAKS = (b"/" + b"Users/", b"/" + b"home/")
_TILDE_LEAK = b"~" + b"/"


def audit_pdf(path: Path, width_in: float) -> dict:
    b = Path(path).read_bytes()
    m = re.search(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", b)
    if not m:
        raise AssertionError(f"{path.name}: no MediaBox")
    w_pt, h_pt = float(m.group(1)), float(m.group(2))
    if abs(w_pt - width_in * 72.0) > 0.01:
        raise AssertionError(f"{path.name}: width {w_pt} pt != {width_in * 72.0} pt")
    smask = b.count(b"/SMask")
    dct = b.count(b"/DCTDecode")
    type3 = len(re.findall(rb"/Subtype\s*/Type3", b))
    fonts = sorted(set(x.decode() for x in re.findall(rb"/BaseFont\s*/([A-Za-z0-9+\-]+)", b)))
    fontfile2 = b.count(b"/FontFile2")
    bad_fonts = [f for f in fonts if not f.split("+")[-1].startswith("Inter")]
    # decompress every stream and look for absolute-path leaks in all of it
    leaks = 0
    for sm in re.finditer(rb"stream\r?\n", b):
        start = sm.end()
        end = b.find(b"endstream", start)
        if end < 0:
            continue
        try:
            data = zlib.decompress(b[start:end])
        except zlib.error:
            data = b[start:end]
        leaks += sum(data.count(t) for t in _PATH_LEAKS)
    leaks += sum(b.count(t) for t in _PATH_LEAKS)
    nonstream = re.sub(rb"stream\r?\n.*?endstream", b"", b, flags=re.S)
    leaks += nonstream.count(_TILDE_LEAK)
    images = len(re.findall(rb"/Subtype\s*/Image", b))
    problems = []
    if smask:
        problems.append(f"{smask} /SMask")
    if dct:
        problems.append(f"{dct} /DCTDecode")
    if type3:
        problems.append(f"{type3} Type 3 fonts")
    if bad_fonts:
        problems.append(f"non-Inter fonts {bad_fonts}")
    if fontfile2 < len(fonts):
        problems.append("font not embedded as TrueType")
    if leaks:
        problems.append(f"{leaks} absolute-path leaks")
    if problems:
        raise AssertionError(f"{path.name}: " + "; ".join(problems))
    return {"width_in": round(w_pt / 72.0, 4), "height_in": round(h_pt / 72.0, 4),
            "smask": smask, "dctdecode": dct, "type3_fonts": type3,
            "fonts": [f.split("+")[-1] for f in fonts], "fontfile2": fontfile2,
            "images": images, "path_leaks": leaks}


def audit_png(path: Path, width_in: float, height_in: float, dpi: int) -> dict:
    from PIL import Image
    with Image.open(path) as im:
        mode = im.mode
        size = im.size
        d = im.info.get("dpi", (0, 0))
    want = (round(width_in * dpi), round(height_in * dpi))
    problems = []
    if mode != "RGB":
        problems.append(f"mode {mode}")
    if size != want:
        problems.append(f"size {size} != {want}")
    if round(d[0]) != dpi:
        problems.append(f"dpi {d}")
    if problems:
        raise AssertionError(f"{path.name}: " + "; ".join(problems))
    return {"width_px": size[0], "height_px": size[1], "dpi": dpi, "mode": mode}


def finish(fig, stem: str, nums: Numbers | None, canvas: Canvas | None = None,
           png_dpi: int = 300, skip_layout: bool = False, extra_texts=None) -> dict:
    """Run the number and layout checks, save PDF+PNG, audit both, write a QA sidecar."""
    W, H = (float(v) for v in fig.get_size_inches())
    if not any(abs(W - t) < 1e-6 for t in (tk.TEXT_WIDTH_IN, tk.WIDE_WIDTH_IN)):
        raise AssertionError(f"{stem}: width {W} in is not 4.6 or 6.5 in")
    qa = {"figure": stem}
    if nums is not None:
        qa["numbers"] = check_numbers(fig, nums)
    if not skip_layout:
        qa["layout"] = check_layout(fig, canvas, extra_texts=extra_texts)
    out = HERE / stem
    tk.save_tk_fig(fig, out, formats=("pdf", "png"), dpi=png_dpi)
    pdf, png = HERE / f"{stem}.pdf", HERE / f"{stem}.png"
    qa["pdf"] = audit_pdf(pdf, W)
    qa["png"] = audit_png(png, W, H, png_dpi)
    qa["width_in"], qa["height_in"] = round(W, 4), round(H, 4)
    (DATA / f"{stem}.qa.json").write_text(json.dumps(qa, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
    plt.close(fig)
    print(f"{stem}: {W:.2f} x {H:.2f} in; pdf fonts {qa['pdf']['fonts']}; "
          f"smask {qa['pdf']['smask']}; type3 {qa['pdf']['type3_fonts']}; "
          f"png {qa['png']['width_px']}x{qa['png']['height_px']}")
    return qa
