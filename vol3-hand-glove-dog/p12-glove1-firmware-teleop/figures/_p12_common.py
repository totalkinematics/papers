"""Shared helpers for the P12 figure scripts.

Every figure script imports this module, which puts the series design system
(papers/_design_system/tk_plot_style.py) on sys.path relative to this file,
applies the house style, and provides small drawing primitives for the
schematic figures plus a text-collision report used during visual QA.

Run any figure script from anywhere:
    python figures/<stem>.py
Outputs land next to the script as <stem>.pdf and <stem>.png (300 dpi).
Set TK_FONT_DIR to a folder holding the Inter .ttf files if matplotlib's
font cache does not already list Inter.
"""

import math
import os
import sys
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
_DESIGN_SYSTEM = os.path.normpath(os.path.join(HERE, "..", "..", "..", "_design_system"))
if _DESIGN_SYSTEM not in sys.path:
    sys.path.insert(0, _DESIGN_SYSTEM)

import tk_plot_style as tk  # noqa: E402

PAL = tk.TK_PALETTE
INK = PAL["ink"]
SLATEDEEP = PAL["slatedeep"]
SLATE = PAL["slate"]
HAIR = PAL["hair"]
GRID = PAL["grid"]
TINT = PAL["tint"]
PAPER = PAL["paper"]
COBALT = PAL["cobalt"]
VERMILION = PAL["vermilion"]
GREEN = PAL["green"]
MAUVE = PAL["mauve"]
SKY = PAL["sky"]
AMBER = PAL["amber"]
AMBERDEEP = PAL["amberdeep"]

# Light fills taken strictly from tk_plot_style house tokens (never text colours).
# Ink text on any of them exceeds 10:1.
FILL_COBALT = "#" + tk.TK_SEQUENTIAL_STOPS[1]        # DDE1ED
FILL_NEUTRAL = TINT                                   # F7F8FA
FILL_ALERT = "#" + tk.TK_PLATE_TONES["alert"][0]      # FFDBCD
FILL_ALERT_PALE = "#" + tk.TK_DIVERGING_STOPS[4]      # F2D5CA
FILL_SUBJECT = "#" + tk.TK_PLATE_TONES["subject"][0]  # D9E2FF
FILL_GREY = "#" + tk.TK_PLATE_TONES["neutral"][1]     # E3E5EB
FILL_SEQ_MID = "#" + tk.TK_SEQUENTIAL_STOPS[2]        # BCC4DC

FS = tk.FONT_SIZES_PT["label"]      # 8 pt
FS_SMALL = tk.FONT_SIZES_PT["tick"]  # 7 pt
LW_DATA = tk.LINE_WIDTHS_PT["data"]
LW_AXIS = tk.LINE_WIDTHS_PT["axis"]
LW_LEADER = tk.LINE_WIDTHS_PT["leader"]
WIDE = tk.WIDE_WIDTH_IN
TEXT = tk.TEXT_WIDTH_IN
NOT_BUILT_DASH = (0, (3.0, 2.0))
# Invisible paper-coloured box behind a label: it breaks a grid line that
# would otherwise run through the glyphs, and is not seen on the white page.
KNOCKOUT = dict(boxstyle="square,pad=0.1", fc=PAPER, ec="none")

_CAUGHT = []
_CONTAIN = []


def _user_font_dir():
    """Per-user font folder holding Inter, for when matplotlib's font cache
    predates the Inter install. TK_FONT_DIR, if set, takes precedence."""
    if os.environ.get("TK_FONT_DIR"):
        return None
    home = os.path.expanduser("~")
    for parts in (("Library", "Fonts"), (".local", "share", "fonts"), (".fonts",)):
        folder = os.path.join(home, *parts)
        if os.path.isfile(os.path.join(folder, "Inter-Regular.ttf")):
            return folder
    return None


def setup():
    """Apply the house style once, recording any warning it raises."""
    if getattr(setup, "family", None):
        return setup.family
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        setup.family = tk.apply_tk_style(font_dir=_user_font_dir())
    # The house style maps mathtext rm/sf/it/bf to Inter but leaves the
    # calligraphic slot at matplotlib's default, whose lookup logs a font
    # fallback the first time mathtext is parsed. No figure uses \mathcal.
    import matplotlib
    matplotlib.rcParams["mathtext.cal"] = setup.family
    _CAUGHT.extend(caught)
    return setup.family


def new_figure(width, height):
    """Blank figure at a house width with manual layout."""
    import matplotlib.pyplot as plt
    setup()
    w = tk.figure_width(width)
    fig = plt.figure(figsize=(w, height))
    # A placeholder engine keeps savefig from re-enabling constrained layout
    # (the house rcParams turn it on by default).
    fig.set_layout_engine("none")
    return fig


def axes_in(fig, x, y, w, h, **kw):
    """Axes placed in inches from the figure's lower-left corner."""
    W, H = fig.get_size_inches()
    return fig.add_axes([x / W, y / H, w / W, h / H], **kw)


def canvas(fig):
    """Full-figure axes whose data units are inches; no frame, no grid."""
    W, H = fig.get_size_inches()
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_axis_off()
    ax.grid(False)
    return ax


def fmt_int(n):
    return "{:,}".format(int(n))


# ---------------------------------------------------------------------------
# Drawing primitives (canvas coordinates in inches)
# ---------------------------------------------------------------------------
def text(ax, x, y, s, size=FS_SMALL, color=INK, weight="normal", ha="center",
         va="center", style="normal", z=6, **kw):
    return ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, ha=ha,
                   va=va, fontstyle=style, zorder=z, **kw)


def rbox(ax, x, y, w, h, fc=PAPER, ec=SLATEDEEP, lw=LW_AXIS, ls="-", r=0.035,
         z=2, hatch=None):
    from matplotlib.patches import FancyBboxPatch
    style = "round,pad=0,rounding_size=%.4f" % r if r > 0 else "square,pad=0"
    p = FancyBboxPatch((x, y), w, h, boxstyle=style, fc=fc, ec=ec, lw=lw, ls=ls,
                       zorder=z, hatch=hatch, joinstyle="round")
    ax.add_patch(p)
    return p


def boxed_text(ax, x, y, w, h, lines, sizes=None, weights=None, colors=None,
               gap=0.0, fc=PAPER, ec=SLATEDEEP, lw=LW_AXIS, ls="-", r=0.035,
               z=2, hatch=None, ha="center", pad_x=0.06):
    """Box with centred stacked lines; registers containment for QA."""
    p = rbox(ax, x, y, w, h, fc=fc, ec=ec, lw=lw, ls=ls, r=r, z=z, hatch=hatch)
    n = len(lines)
    sizes = sizes or [FS] + [FS_SMALL] * (n - 1)
    weights = weights or ["bold"] + ["normal"] * (n - 1)
    colors = colors or [INK] * n
    heights = [s / 72.0 * 1.22 for s in sizes]
    total = sum(heights) + gap * (n - 1)
    cy = y + h / 2.0 + total / 2.0
    out = []
    tx = x + w / 2.0 if ha == "center" else x + pad_x
    for s, line, wt, col, hh in zip(sizes, lines, weights, colors, heights):
        cy -= hh / 2.0
        t = text(ax, tx, cy, line, size=s, weight=wt, color=col, ha=ha, z=z + 4)
        _CONTAIN.append((t, p))
        out.append(t)
        cy -= hh / 2.0 + gap
    return p, out


def arrow(ax, pts, color=SLATEDEEP, lw=0.8, ls="-", head=True, tail=False,
          hl=0.06, hw=0.025, z=3):
    """Orthogonal polyline with solid triangular heads (inches)."""
    from matplotlib.patches import Polygon
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ends = []
    if head:
        ends.append((pts[-2], pts[-1], len(pts) - 1))
    if tail:
        ends.append((pts[1], pts[0], 0))
    xs, ys = list(xs), list(ys)
    for (ax0, ay0), (bx, by), idx in ends:
        d = math.hypot(bx - ax0, by - ay0)
        if d == 0:
            continue
        ux, uy = (bx - ax0) / d, (by - ay0) / d
        # pull the shaft back so the line cap does not poke through the tip
        xs[idx] = bx - ux * hl * 0.8
        ys[idx] = by - uy * hl * 0.8
        px, py = -uy, ux
        tri = [(bx, by), (bx - ux * hl + px * hw, by - uy * hl + py * hw),
               (bx - ux * hl - px * hw, by - uy * hl - py * hw)]
        ax.add_patch(Polygon(tri, closed=True, fc=color, ec=color, lw=0.3, zorder=z + 0.1,
                             joinstyle="miter"))
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="butt",
            dash_capstyle="butt", solid_joinstyle="miter", zorder=z)


def honesty_tag(ax, x, y, s, ha="left", va="center", size=FS_SMALL, z=8):
    """Amber-framed honesty label with amberdeep text (house convention)."""
    t = ax.text(x, y, s, fontsize=size, color=AMBERDEEP, ha=ha, va=va, zorder=z,
                bbox=dict(boxstyle="square,pad=0.22", fc=PAPER, ec=AMBER, lw=LW_AXIS))
    return t


def shield(ax, cx, cy, size, label, fc=PAPER, ec=GREEN, lw=0.9, z=7):
    """Small heater-shield glyph centred at (cx, cy), 'size' inches tall."""
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path
    w = size * 0.86
    h = size
    x0, x1 = cx - w / 2, cx + w / 2
    top = cy + h / 2
    mid = cy + h * 0.02
    bot = cy - h / 2
    verts = [(x0, top), (x1, top), (x1, mid), (x1, cy - h * 0.30), (cx, bot),
             (x0, cy - h * 0.30), (x0, mid), (x0, top)]
    codes = [Path.MOVETO, Path.LINETO, Path.LINETO, Path.CURVE3, Path.CURVE3,
             Path.CURVE3, Path.CURVE3, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), fc=fc, ec=ec, lw=lw, zorder=z,
                           joinstyle="round"))
    return text(ax, cx, cy + h * 0.06, label, size=FS_SMALL, weight="bold", z=z + 1)


def text_width_in(s, size=FS_SMALL, weight="normal", ismath=False):
    """Rendered width of a string in inches (house font). Pass ismath=True
    for strings that contain $...$ mathtext."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextToPath
    fam = setup()
    prop = FontProperties(family=fam, size=size, weight=weight)
    w, _, _ = TextToPath().get_text_width_height_descent(s, prop, ismath=ismath)
    return w / 72.0


# ---------------------------------------------------------------------------
# QA: text collisions, clipping at the figure edge, and box containment
# ---------------------------------------------------------------------------
def qa_report(fig, min_overlap_px=0.5, ignore=()):
    import matplotlib.text as mtext
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    items = []
    for t in fig.findobj(mtext.Text):
        if not t.get_visible() or not t.get_text().strip() or t in ignore:
            continue
        if getattr(t, "_qa_skip", False):
            continue
        try:
            bb = t.get_window_extent(r)
        except Exception:  # pragma: no cover
            continue
        if bb.width <= 0 or bb.height <= 0:
            continue
        items.append((t, bb))
    problems = []
    for t, bb in items:
        if bb.x0 < -0.5 or bb.y0 < -0.5 or bb.x1 > W + 0.5 or bb.y1 > H + 0.5:
            problems.append("CLIP  %r  bbox=(%.0f,%.0f,%.0f,%.0f) fig=(%.0f,%.0f)" % (
                t.get_text()[:40], bb.x0, bb.y0, bb.x1, bb.y1, W, H))
    for i in range(len(items)):
        ti, bi = items[i]
        for j in range(i + 1, len(items)):
            tj, bj = items[j]
            ox = min(bi.x1, bj.x1) - max(bi.x0, bj.x0)
            oy = min(bi.y1, bj.y1) - max(bi.y0, bj.y0)
            if ox > min_overlap_px and oy > min_overlap_px:
                problems.append("OVERLAP  %r  <->  %r  (%.1f x %.1f px)" % (
                    ti.get_text()[:32], tj.get_text()[:32], ox, oy))
    for t, p in _CONTAIN:
        if t.figure is not fig:
            continue
        bt = t.get_window_extent(r)
        bp = p.get_window_extent(r)
        if bt.x0 < bp.x0 + 1 or bt.x1 > bp.x1 - 1 or bt.y0 < bp.y0 + 0.5 or bt.y1 > bp.y1 - 0.5:
            problems.append("SPILL  %r  text=(%.0f..%.0f, %.0f..%.0f) box=(%.0f..%.0f, %.0f..%.0f)" % (
                t.get_text()[:32], bt.x0, bt.x1, bt.y0, bt.y1, bp.x0, bp.x1, bp.y0, bp.y1))
    return problems


def _poly_hits_rect(xy, x0, y0, x1, y1):
    """True if any segment of the polyline xy (N x 2) meets the rectangle."""
    import numpy as np
    p = np.asarray(xy, dtype=float)
    if len(p) < 2:
        return False
    a, b = p[:-1], p[1:]
    ok = np.all(np.isfinite(a), axis=1) & np.all(np.isfinite(b), axis=1)
    a, b = a[ok], b[ok]
    if not len(a):
        return False
    cand = ((np.maximum(a[:, 0], b[:, 0]) >= x0) & (np.minimum(a[:, 0], b[:, 0]) <= x1)
            & (np.maximum(a[:, 1], b[:, 1]) >= y0) & (np.minimum(a[:, 1], b[:, 1]) <= y1))
    if not cand.any():
        return False
    a, b = a[cand], b[cand]
    d = b - a
    u0 = np.zeros(len(a))
    u1 = np.ones(len(a))
    # Liang-Barsky clipping of every candidate segment against the rectangle
    for pk, qk in ((-d[:, 0], a[:, 0] - x0), (d[:, 0], x1 - a[:, 0]),
                   (-d[:, 1], a[:, 1] - y0), (d[:, 1], y1 - a[:, 1])):
        par = pk == 0
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(par, 0.0, qk / np.where(par, 1.0, pk))
        u0 = np.where(~par & (pk < 0), np.maximum(u0, t), u0)
        u1 = np.where(~par & (pk > 0), np.minimum(u1, t), u1)
        u1 = np.where(par & (qk < 0), -1.0, u1)
    return bool(np.any(u0 <= u1))


def _line_name(ln):
    from matplotlib.colors import to_hex
    hx = to_hex(ln.get_color()).lower()
    for name, val in PAL.items():
        if str(val).lower() == hx:
            return name
    return hx


def qa_lines(fig, pad_pt=0.8):
    """Report text that a plotted line crosses or touches.

    A label is flagged when a segment of any visible Line2D (data series,
    reference lines, schematic connectors; grid lines and tick marks are
    excluded) comes within pad_pt points plus half the line width of the
    label's glyph box, inside the line's clip region. Set t._qa_line_ok =
    True on a label that deliberately sits on a line.
    """
    import matplotlib.text as mtext
    from matplotlib.lines import Line2D
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    px = fig.dpi / 72.0
    skip = set()
    for a in fig.axes:
        skip.update(a.get_xgridlines())
        skip.update(a.get_ygridlines())
    lines = []
    for ln in fig.findobj(Line2D):
        if ln in skip or not ln.get_visible() or getattr(ln, "_qa_skip", False):
            continue
        if str(ln.get_linestyle()).lower() in ("none", "", " "):
            continue
        xy = ln.get_transform().transform(ln.get_xydata())
        clip = ln.get_clip_box() if ln.get_clip_on() else None
        cb = clip.extents if clip is not None else None
        lines.append((ln, xy, cb, ln.get_linewidth() * px / 2.0))
    problems = []
    for t in fig.findobj(mtext.Text):
        if not t.get_visible() or not t.get_text().strip():
            continue
        if getattr(t, "_qa_skip", False) or getattr(t, "_qa_line_ok", False):
            continue
        bb = t.get_window_extent(r)
        if bb.width <= 0 or bb.height <= 0:
            continue
        for ln, xy, cb, hw in lines:
            pad = hw + pad_pt * px
            x0, y0, x1, y1 = bb.x0 - pad, bb.y0 - pad, bb.x1 + pad, bb.y1 + pad
            if cb is not None:
                x0, y0 = max(x0, cb[0]), max(y0, cb[1])
                x1, y1 = min(x1, cb[2]), min(y1, cb[3])
                if x0 >= x1 or y0 >= y1:
                    continue
            if _poly_hits_rect(xy, x0, y0, x1, y1):
                problems.append("LINE  %r  touched by a %s line" % (
                    t.get_text()[:40], _line_name(ln)))
    return problems


def render(build, stem):
    """Build the figure, run QA, save PDF and PNG, and fail on any warning."""
    setup()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig = build()
        problems = qa_report(fig) + qa_lines(fig)
        paths = tk.save_tk_fig(fig, os.path.join(HERE, stem), formats=("pdf", "png"), dpi=300)
    _CAUGHT.extend(caught)
    for p in problems:
        print("QA  " + p)
    for w in _CAUGHT:
        print("WARNING  %s: %s" % (w.category.__name__, w.message))
    w_in, h_in = fig.get_size_inches()
    print("saved %s (%.3f x %.3f in), %d QA notes, %d warnings" % (
        ", ".join(os.path.basename(p) for p in paths), w_in, h_in, len(problems), len(_CAUGHT)))
    if _CAUGHT:
        raise SystemExit(1)
    return paths
