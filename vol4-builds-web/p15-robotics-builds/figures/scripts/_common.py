"""Shared drawing and QA helpers for the P15 figure suite.

Every figure script imports this module first. It

- registers the Inter faces with matplotlib (in memory only; the font cache is
  never rebuilt) and applies the house style from
  ``_design_system/tk_plot_style.py`` with ``strict=True``;
- turns every ``TkStyleWarning`` into an error, so a figure that would warn
  cannot be written at all;
- provides ``diagram()``, a figure whose data units are inches, for the
  technical diagrams, and ``chart()`` + ``axes_in()`` for data graphics with
  fixed margins (no tight bounding box, no rescaling: the canvas is exactly
  4.6 in or 6.5 in wide);
- lays out text on a fixed typographic scale (8 pt labels, 7 pt body);
- draws orthogonal technical drawings: rounded boxes, rounded orthogonal
  arrows with filled heads, and glyph markers;
- runs ``check_layout()``, a mechanical art-director pass that fails the build
  on text outside the canvas, text on text, text on boxes or arrows, boxes on
  boxes, crossing arrows, text colours outside the five WCAG-safe text tokens,
  type below 7 pt, mathtext, axes titles, glyphs missing from the resolved
  font, and artwork colours outside the house palette and data-graphic stops.

Adapted from the P16 helper module of the same series. Nothing here hardcodes
an absolute path: the design system is found relative to this file and Inter
is looked up in the usual per-user and system font folders (or TK_FONT_DIR).
"""
from __future__ import annotations

import math
import os
import re
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.colors import to_hex, to_rgba  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.ft2font import FT2Font  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyBboxPatch, PathPatch, Polygon  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from matplotlib.text import Text  # noqa: E402

from _pinned import FIGURES_DIR, LEAK_PATTERN, use_design_system  # noqa: E402

tk = use_design_system()
warnings.simplefilter("error", tk.TkStyleWarning)


# ---------------------------------------------------------------------------
# Fonts and style
# ---------------------------------------------------------------------------
def _font_dirs():
    home = os.path.expanduser("~")
    return [
        os.environ.get("TK_FONT_DIR"),
        os.path.join(home, "Library", "Fonts"),
        os.path.join(os.sep, "Library", "Fonts"),
        os.path.join(home, ".local", "share", "fonts"),
        os.path.join(home, ".fonts"),
    ]


def _register_inter():
    if any(f.name == "Inter" for f in font_manager.fontManager.ttflist):
        return
    for d in _font_dirs():
        if not d or not os.path.isdir(d):
            continue
        names = sorted(n for n in os.listdir(d)
                       if n.startswith("Inter-") and n.lower().endswith(".ttf"))
        if names:
            for n in names:
                font_manager.fontManager.addfont(os.path.join(d, n))
            return


_register_inter()
FAMILY = tk.apply_tk_style(strict=True)
if FAMILY != "Inter":
    raise RuntimeError("Inter is required for the P15 figures, got %r" % FAMILY)
# Unhinted glyph metrics at every resolution: the PDF backend never hints, so
# measuring and rasterising without hinting keeps run spacing, the layout QA
# and the 300 dpi PNG identical to the vector PDF.
matplotlib.rcParams["text.hinting"] = "no_hinting"
matplotlib.rcParams["mathtext.cal"] = FAMILY

P = tk.TK_PALETTE
INK, SLATEDEEP, SLATE = P["ink"], P["slatedeep"], P["slate"]
HAIR, GRID, TINT, PAPER = P["hair"], P["grid"], P["tint"], P["paper"]
COBALT, AMBER, AMBERDEEP = P["cobalt"], P["amber"], P["amberdeep"]
VERMILION, GREEN, SKY, MAUVE = P["vermilion"], P["green"], P["sky"], P["mauve"]


DATA_FILL = {
    "cobalt_light": "#" + tk.TK_DIVERGING_STOPS[6].upper(),     # D7DBEA
    "cobalt_mid": "#" + tk.TK_DIVERGING_STOPS[7].upper(),       # AFB8D5
    "vermilion_light": "#" + tk.TK_DIVERGING_STOPS[4].upper(),  # F2D5CA
    "vermilion_mid": "#" + tk.TK_DIVERGING_STOPS[3].upper(),    # E1AD98
    "neutral_light": TINT.upper(),                              # F7F8FA
    "neutral_mid": GRID.upper(),                                # E2E6EC
}


def data_fill(name):
    """House categorical data-fill hex from TK_PALETTE / TK_DIVERGING_STOPS."""
    return DATA_FILL[name]


#: The only colours text may take (WCAG 2.1 AA on paper and on tint).
TEXT_COLOURS = {c.upper() for c in (INK, SLATEDEEP, SLATE, COBALT, AMBERDEEP)}
#: Artwork colours: the house palette plus documented data-colormap stops (no plate tones).
PALETTE_HEX = ({c.upper() for c in P.values()}
               | {"#" + h.upper() for h in tk.TK_SEQUENTIAL_STOPS}
               | {"#" + h.upper() for h in tk.TK_DIVERGING_STOPS})

DASH = {  # house dash patterns (points)
    "solid": None,
    "dashed": tk.TK_DASHES["vermilion"],   # (4, 2)
    "dotted": tk.TK_DASHES["green"],       # (1.2, 1.6)
    "dashdot": tk.TK_DASHES["mauve"],
    "long": tk.TK_DASHES["sky"],
    "fine": tk.TK_DASHES["slate"],         # (1.2, 1.2)
}

PT = 1.0 / 72.0
CAP = 0.727     # Inter cap height (em)
XH = 0.546      # Inter x-height (em)
DESC = 0.24     # Inter descender (em)
LEAD = 1.28     # baseline-to-baseline distance (em)

# name: (size pt, weight, style, colour)
STYLE = {
    "title": (8.0, "bold", "normal", INK),
    "label": (8.0, "normal", "normal", INK),
    "labelb": (8.0, "bold", "normal", INK),
    "head": (7.0, "bold", "normal", INK),
    "body": (7.0, "normal", "normal", SLATEDEEP),
    "ink": (7.0, "normal", "normal", INK),
    "note": (7.0, "normal", "normal", SLATE),
    "accent": (7.0, "normal", "normal", COBALT),
    "accentb": (7.0, "bold", "normal", COBALT),
    "honest": (7.0, "normal", "normal", AMBERDEEP),
    "honestb": (7.0, "bold", "normal", AMBERDEEP),
    "italic": (7.0, "normal", "italic", SLATEDEEP),
    "noteit": (7.0, "normal", "italic", SLATE),
    "titlec": (8.0, "bold", "normal", COBALT),
}


def fontprops(st):
    size, weight, style, _ = STYLE[st]
    return FontProperties(family=FAMILY, size=size, weight=weight, style=style)


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def _init_qa(fig):
    fig._qa = {"boxes": [], "arrows": [], "obstacles": [], "free": []}
    return fig


def diagram(width="wide", height=3.0):
    """Figure at a house width whose data units are inches (origin bottom left)."""
    fig, ax = tk.tk_figure(width, height)
    fig.set_layout_engine("none")
    w = fig.get_size_inches()[0]
    ax.set_position([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, w)
    ax.set_ylim(0.0, height)
    ax.axis("off")
    _init_qa(fig)
    return fig, ax


def chart(width="text", height=3.0):
    """Figure at a house width for data graphics; place axes with axes_in()."""
    fig = plt.figure(figsize=(tk.figure_width(width), height))
    fig.set_layout_engine("none")
    _init_qa(fig)
    return fig


def axes_in(fig, left, bottom, width, height, **kw):
    """Axes placed by inches from the figure's bottom-left corner."""
    fw, fh = fig.get_size_inches()
    return fig.add_axes([left / fw, bottom / fh, width / fw, height / fh], **kw)


def overlay(fig):
    """Full-figure, inch-unit, invisible axes for annotations on a chart."""
    fw, fh = fig.get_size_inches()
    ax = fig.add_axes([0, 0, 1, 1], zorder=10)
    ax.set_xlim(0, fw)
    ax.set_ylim(0, fh)
    ax.axis("off")
    ax.patch.set_visible(False)
    return ax


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------
def measure(fig, s, st="body", parse_math=False):
    """Advance width of `s` in inches at style `st`."""
    r = fig.canvas.get_renderer()
    w, _, _ = r.get_text_width_height_descent(s, fontprops(st), ismath=parse_math)
    return w / fig.dpi


def put(ax, x, y, s, st="body", ha="left", va="baseline", **kw):
    size, weight, style, colour = STYLE[st]
    kw.setdefault("parse_math", False)   # house text is plain: '$' is a dollar sign
    return ax.text(x, y, s, fontsize=size, fontweight=weight, fontstyle=style,
                   color=colour, ha=ha, va=va, family=FAMILY, **kw)


def _runs(line):
    """Normalise a line spec to a list of (text, style) runs."""
    if line is None:
        return []
    if isinstance(line, str):
        return [(line, "body")]
    if isinstance(line, tuple) and len(line) == 2 and isinstance(line[1], str) \
            and line[1] in STYLE:
        return [line]
    return list(line)


def line_size(line):
    runs = _runs(line)
    return max(STYLE[st][0] for _, st in runs) if runs else 7.0


def line_width(fig, line, parse_math=False):
    return sum(measure(fig, s, st, parse_math=parse_math) for s, st in _runs(line))


def put_runs(ax, x, y, line, ha="left", **kw):
    """Place a line made of styled runs; returns the Text artists."""
    fig = ax.figure
    runs = _runs(line)
    pm = kw.get("parse_math", False)
    widths = [measure(fig, s, st, parse_math=pm) for s, st in runs]
    total = sum(widths)
    if ha == "center":
        x0 = x - total / 2.0
    elif ha == "right":
        x0 = x - total
    else:
        x0 = x
    out = []
    for (s, st), w in zip(runs, widths):
        if s:
            out.append(put(ax, x0, y, s, st, ha="left", va="baseline", **kw))
        x0 += w
    return out


def block_metrics(lines, lead=LEAD, gap=0.45):
    """(cap height of first line, list of baseline offsets) in inches.

    None in `lines` inserts a gap of `gap` em (no text)."""
    offs, prev, y, first_cap = [], None, 0.0, None
    pending_gap = 0.0
    for ln in lines:
        if ln is None:
            pending_gap += gap
            continue
        size = line_size(ln)
        if prev is None:
            first_cap = CAP * size * PT
            y = 0.0
        else:
            y += (lead * max(prev, size) + pending_gap * size) * PT
        offs.append(y)
        prev = size
        pending_gap = 0.0
    return (first_cap or 0.0), offs


def block_height(lines, lead=LEAD):
    """Cap-top of the first line to baseline of the last, inches."""
    cap, offs = block_metrics(lines, lead)
    return cap + (offs[-1] if offs else 0.0)


def text_block(ax, x, cap_top, lines, ha="left", lead=LEAD, **kw):
    """Lay out lines downward from `cap_top` (inches); returns Text artists."""
    cap, offs = block_metrics(lines, lead)
    real = [ln for ln in lines if ln is not None]
    out = []
    for ln, off in zip(real, offs):
        out.extend(put_runs(ax, x, cap_top - cap - off, ln, ha=ha, **kw))
    return out


def need_h(lines, pad=0.07, lead=LEAD):
    """Box height that fits `lines` with `pad` above the caps and below."""
    real = [ln for ln in lines if ln is not None]
    last = line_size(real[-1]) if real else 7.0
    return block_height(lines, lead) + 2 * pad + DESC * last * PT * 0.6


def free_text(fig, artists):
    """Mark artists as free annotations (checked against boxes and arrows)."""
    fig._qa["free"].extend(artists)
    return artists


# ---------------------------------------------------------------------------
# Boxes, arrows and glyphs
# ---------------------------------------------------------------------------
class Box:
    def __init__(self, x, y, w, h, patch, texts, name):
        self.x0, self.y0, self.w, self.h = x, y, w, h
        self.x1, self.y1 = x + w, y + h
        self.cx, self.cy = x + w / 2.0, y + h / 2.0
        self.patch, self.texts, self.name = patch, texts, name

    def at(self, fx, fy):
        return (self.x0 + fx * self.w, self.y0 + fy * self.h)


def box(ax, x, y, w, h, lines=(), ha="left", pad=0.07, edge=SLATEDEEP, fill=PAPER,
        lw=0.6, dash=None, r=0.035, valign="center", zorder=3, qa=True, name=None,
        lead=LEAD, pad_top=None, check_width=True, hatch=None):
    """Rounded box with a text block. (x, y) is the bottom-left corner."""
    fig = ax.figure
    ls = "-" if not dash else (0, tuple(dash))
    patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=%g" % r,
                           facecolor=fill, edgecolor=edge if edge else "none",
                           linewidth=lw if edge else 0.0, linestyle=ls,
                           zorder=zorder, joinstyle="round", capstyle="butt",
                           hatch=hatch)
    ax.add_patch(patch)
    texts = []
    real = [ln for ln in lines if ln is not None]
    if real:
        if check_width:
            for ln in real:
                lw_in = line_width(fig, ln)
                if lw_in > w - 2 * pad + 1e-6:
                    raise ValueError("Text too wide for box %r: %.3f in > %.3f in: %r"
                                     % (name, lw_in, w - 2 * pad, ln))
        bh = block_height(lines, lead)
        if valign == "center":
            # optical centre: caps to baseline, nudged down for descenders
            cap_top = y + h / 2.0 + bh / 2.0 + 0.004
        else:
            cap_top = y + h - (pad if pad_top is None else pad_top)
        tx = {"left": x + pad, "center": x + w / 2.0, "right": x + w - pad}[ha]
        texts = text_block(ax, tx, cap_top, lines, ha=ha, lead=lead, zorder=zorder + 0.5)
    b = Box(x, y, w, h, patch, texts, name)
    if qa:
        fig._qa["boxes"].append(b)
    return b


def region(ax, x, y, w, h, fill=TINT, r=0.05, zorder=0.5, edge=None, lw=0.6, dash=None,
           hatch=None):
    """Background band (not a box for QA purposes)."""
    ls = "-" if not dash else (0, tuple(dash))
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=%g" % r,
                       facecolor=fill, edgecolor=edge if edge else "none",
                       linewidth=lw if edge else 0.0, linestyle=ls, zorder=zorder,
                       hatch=hatch)
    ax.add_patch(p)
    return p


def rounded_path(pts, r):
    if len(pts) < 3 or r <= 0:
        return MPath(pts)
    verts, codes = [pts[0]], [MPath.MOVETO]
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        d1 = math.hypot(x1 - x0, y1 - y0)
        d2 = math.hypot(x2 - x1, y2 - y1)
        rr = min(r, d1 / 2.0, d2 / 2.0)
        u1 = ((x1 - x0) / d1, (y1 - y0) / d1)
        u2 = ((x2 - x1) / d2, (y2 - y1) / d2)
        a = (x1 - u1[0] * rr, y1 - u1[1] * rr)
        b = (x1 + u2[0] * rr, y1 + u2[1] * rr)
        verts += [a, (x1, y1), b]
        codes += [MPath.LINETO, MPath.CURVE3, MPath.CURVE3]
    verts.append(pts[-1])
    codes.append(MPath.LINETO)
    return MPath(verts, codes)


def arrow(ax, pts, color=SLATEDEEP, lw=0.75, dash=None, head=True, r=0.05,
          hl=0.062, hw=0.048, zorder=2.5, qa=True, group=None):
    """Orthogonal polyline with rounded corners and a filled triangular head.

    `pts` are in data units (inches in a diagram). Arrows sharing a `group`
    may overlap or touch each other (bus lines)."""
    pts = [(float(x), float(y)) for x, y in pts]
    clean = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-9:
            clean.append(p)
    pts = clean
    shaft = list(pts)
    head_poly = None
    if head:
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        L = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        bx, by = x2 - ux * hl, y2 - uy * hl
        shaft[-1] = (bx + ux * 0.01, by + uy * 0.01)
        tri = [(x2, y2), (bx - uy * hw / 2.0, by + ux * hw / 2.0),
               (bx + uy * hw / 2.0, by - ux * hw / 2.0)]
        head_poly = Polygon(tri, closed=True, facecolor=color, edgecolor=color,
                            linewidth=0.2, zorder=zorder + 0.1, joinstyle="miter")
        ax.add_patch(head_poly)
    ls = "-" if not dash else (0, tuple(dash))
    pp = PathPatch(rounded_path(shaft, r), fill=False, edgecolor=color, linewidth=lw,
                   linestyle=ls, capstyle="butt", joinstyle="round", zorder=zorder)
    ax.add_patch(pp)
    if qa:
        ax.figure._qa["arrows"].append({"ax": ax, "pts": pts, "head": head_poly,
                                        "group": group, "patch": pp})
    return pp


def line(ax, pts, color=SLATEDEEP, lw=0.6, dash=None, zorder=2.0, r=0.0, qa=False,
         group=None):
    """Plain polyline (rules, brackets, leaders)."""
    ls = "-" if not dash else (0, tuple(dash))
    pts = [(float(x), float(y)) for x, y in pts]
    pp = PathPatch(rounded_path(pts, r), fill=False, edgecolor=color, linewidth=lw,
                   linestyle=ls, capstyle="butt", joinstyle="round", zorder=zorder)
    ax.add_patch(pp)
    if qa:
        ax.figure._qa["arrows"].append({"ax": ax, "pts": pts, "head": None,
                                        "group": group, "patch": pp})
    return pp


def cell(ax, x, y, w, h, text=None, st="body", fill=None, edge=None, lw=0.5, r=0.02,
         dash=None, zorder=1.0, ha="center", pad=0.04):
    """Table cell: a background plate (not a QA box) with optically centred text.

    Table rows are set on a tight leading, so the cell plate is shorter than the
    text's full ascender-to-descender box; the caps sit centred on the plate and
    the layout QA still checks every label against every other label."""
    if fill or edge:
        region(ax, x, y, w, h, fill=fill if fill else "none", r=r, zorder=zorder,
               edge=edge, lw=lw, dash=dash)
    if text:
        size = STYLE[st][0]
        if measure(ax.figure, text, st) > w - 2 * pad + 1e-6:
            raise ValueError("Text too wide for cell: %r" % text)
        tx = {"left": x + pad, "center": x + w / 2.0, "right": x + w - pad}[ha]
        return put(ax, tx, y + h / 2.0 - CAP * size * PT / 2.0, text, st, ha=ha,
                   zorder=zorder + 0.5)
    return None


def data_per_in(ax):
    """(x data units per inch, y data units per inch) of a chart axes."""
    fw, fh = ax.figure.get_size_inches()
    pos = ax.get_position()
    (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
    return (x1 - x0) / (pos.width * fw), (y1 - y0) / (pos.height * fh)


def caps_baseline(ax, y, size=7.0):
    """Data y of the baseline that centres the cap height on data `y`."""
    return y - 0.5 * CAP * size * PT * data_per_in(ax)[1]


def chart_dot(ax, x, y, size=3.4, face=COBALT, edge=PAPER, mew=0.5, zorder=4):
    """Glyph dot on a chart axes; registers a data-unit obstacle of its real size."""
    marker(ax, x, y, "circle", size=size, face=face, edge=edge, mew=mew, zorder=zorder,
           qa=False)
    kx, ky = data_per_in(ax)
    half = size * PT / 2.0 + mew * PT / 2.0
    obstacle(ax, x - half * kx, y - half * ky, 2 * half * kx, 2 * half * ky)


def fit_height(draw_fn, h0, target=0.06):
    """Re-run a top-anchored `draw_fn(h) -> (fig, bottom)` so the lowest ink
    clears the bottom edge by `target` inches; the height is rounded up to 0.01 in."""
    fig, bottom = draw_fn(h0)
    plt.close(fig)
    h = math.ceil((h0 - bottom + target) * 100.0 - 1e-6) / 100.0
    fig, bottom = draw_fn(h)
    if bottom < 0.04:
        plt.close(fig)
        raise ValueError("content runs off the canvas (bottom clearance %.3f in)" % bottom)
    return fig, bottom


def obstacle(ax, x, y, w, h):
    """Register a non-text artwork rectangle (data units) that text must avoid."""
    ax.figure._qa["obstacles"].append((ax, x, y, w, h))


def marker(ax, x, y, kind, size=5.0, face=None, edge=None, mew=0.8, zorder=4,
           qa=True):
    """Glyph marker at (x, y); size in points. Registers an obstacle."""
    m = {"circle": "o", "square": "s", "triangle": "^", "diamond": "D",
         "tri_down": "v"}[kind]
    ax.plot([x], [y], linestyle="none", marker=m, markersize=size,
            markerfacecolor=face if face else "none",
            markeredgecolor=edge if edge else (face or INK),
            markeredgewidth=mew, zorder=zorder, clip_on=False)
    if qa:
        half = size * PT / 2.0 + mew * PT / 2.0
        obstacle(ax, x - half, y - half, 2 * half, 2 * half)


# ---------------------------------------------------------------------------
# Layout QA
# ---------------------------------------------------------------------------
_CMAPS = {}


def _charmap(path):
    if path not in _CMAPS:
        _CMAPS[path] = set(FT2Font(path).get_charmap().keys())
    return _CMAPS[path]


def _shrink(r, d):
    return (r[0] + d, r[1] + d, r[2] - d, r[3] - d)


def _inter(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _contains(outer, inner, m):
    return (inner[0] >= outer[0] + m and inner[1] >= outer[1] + m
            and inner[2] <= outer[2] - m and inner[3] <= outer[3] - m)


def _seg_rect(p, q, r):
    """Does segment pq intersect the open rectangle r = (x0, y0, x1, y1)?"""
    (x0, y0), (x1, y1) = p, q
    t0, t1 = 0.0, 1.0
    dx, dy = x1 - x0, y1 - y0
    for pk, qk in ((-dx, x0 - r[0]), (dx, r[2] - x0), (-dy, y0 - r[1]), (dy, r[3] - y0)):
        if abs(pk) < 1e-12:
            if qk <= 0:
                return False
        else:
            t = qk / pk
            if pk < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 >= t1:
                return False
    return True


def _seg_cross(a, b, c, d, eps=1e-6):
    """Proper crossing of segments ab and cd (interiors, not collinear)."""
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    o1, o2 = orient(a, b, c), orient(a, b, d)
    o3, o4 = orient(c, d, a), orient(c, d, b)
    scale = max(1.0, math.hypot(b[0] - a[0], b[1] - a[1]) * math.hypot(d[0] - c[0], d[1] - c[1]))
    e = eps * scale
    return (o1 > e and o2 < -e or o1 < -e and o2 > e) and \
           (o3 > e and o4 < -e or o3 < -e and o4 > e)


def _text_desc(t):
    s = t.get_text().replace("\n", " ")
    return (s[:38] + "...") if len(s) > 41 else s


#: Absolute filesystem paths (the series leak pattern G3).
LEAK_RE = re.compile(LEAK_PATTERN)
#: Words the series style guide bans from figure text.
BANNED_RE = re.compile(r"\b(delve\w*|seamless\w*|showcas\w*|pivotal|robust\w*)\b", re.I)
#: An ASCII hyphen used as a minus sign (U+2212 is required).
HYPHEN_MINUS_RE = re.compile(r"(^|[\s(\[=,:;/<>~\u00b1\u2264\u2265])-(?=\.?\d)|(?<=\de)-(?=\d)")
#: Every figure carries an honesty stamp.
STAMP_RE = re.compile(r"no hardware built|model output|not measurements", re.I)
#: Builds that do not exist in the canonical six.
NONCANON_RE = re.compile(r"mini[-_ ]?arm", re.I)


def _is_emoji(ch):
    o = ord(ch)
    return o >= 0x1F000 or o == 0xFE0F or 0x2600 <= o <= 0x26FF


def _content_problems(texts):
    """Copy rules that apply to the words themselves, not to the layout."""
    problems = []
    for t in texts:
        s = t.get_text()
        if LEAK_RE.search(s):
            problems.append("absolute path in text: %r" % _text_desc(t))
        if BANNED_RE.search(s):
            problems.append("banned word in text: %r" % _text_desc(t))
        if HYPHEN_MINUS_RE.search(s):
            problems.append("ASCII hyphen used as a minus sign: %r" % _text_desc(t))
        if NONCANON_RE.search(s):
            problems.append("non-canonical build named: %r" % _text_desc(t))
        if any(_is_emoji(ch) for ch in s):
            problems.append("emoji in text: %r" % _text_desc(t))
    if not any(STAMP_RE.search(t.get_text()) for t in texts):
        problems.append("no honesty stamp (schematic / model-output disclaimer) in the figure")
    return problems


def check_layout(fig, margin_pt=2.0):
    """Mechanical layout audit. Returns (stats, problems)."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    dpi = fig.dpi
    W, H = fig.get_size_inches() * dpi
    qa = getattr(fig, "_qa", {"boxes": [], "arrows": [], "obstacles": [], "free": []})
    problems = []

    for ax in fig.axes:
        for loc in ("left", "center", "right"):
            if ax.get_title(loc=loc):
                problems.append("axes title set (%s): %r" % (loc, ax.get_title(loc=loc)))

    all_ticklabels, drawn = set(), set()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            for tick in axis.majorTicks + axis.minorTicks:
                all_ticklabels.update((id(tick.label1), id(tick.label2)))
            if not (ax.get_visible() and ax.axison and axis.get_visible()):
                continue   # tick labels of an axis that is switched off are never drawn
            try:
                to_draw = axis._update_ticks()
            except Exception:  # noqa: BLE001
                to_draw = axis.majorTicks + axis.minorTicks
            for tick in to_draw:
                drawn.update((id(tick.label1), id(tick.label2)))
    texts = []
    for t in fig.findobj(Text):
        if not t.get_visible() or not t.get_text().strip():
            continue
        ax = t.axes
        if ax is not None:
            if not ax.get_visible():
                continue
            if not ax.axison and t not in ax.texts:
                continue
        if id(t) in all_ticklabels and id(t) not in drawn:
            continue
        texts.append(t)
    fig._qa_texts = [t.get_text() for t in texts]
    problems.extend(_content_problems(texts))

    m = margin_pt / 72.0 * dpi
    boxes_of = {}
    for b in qa["boxes"]:
        for t in b.texts:
            boxes_of[id(t)] = b

    tb = {}
    for t in texts:
        bb = t.get_window_extent(r)
        rect = (bb.x0, bb.y0, bb.x1, bb.y1)
        tb[id(t)] = rect
        s = t.get_text()
        if "$" in s and t.get_parse_math() and t.get_gid() != "math-ok":
            problems.append("mathtext marker '$' in text: %r" % _text_desc(t))
        if rect[0] < m or rect[1] < m or rect[2] > W - m or rect[3] > H - m:
            problems.append("text outside canvas margin: %r (%.0f,%.0f,%.0f,%.0f px of %.0fx%.0f)"
                            % (_text_desc(t), rect[0], rect[1], rect[2], rect[3], W, H))
        if t.get_fontsize() < 7.0 - 1e-6:
            problems.append("text below 7 pt (%.2f): %r" % (t.get_fontsize(), _text_desc(t)))
        col = to_hex(t.get_color()).upper()
        if col not in TEXT_COLOURS:
            problems.append("text colour %s not a text token: %r" % (col, _text_desc(t)))
        if to_rgba(t.get_color())[3] < 1.0:
            problems.append("translucent text: %r" % _text_desc(t))
        path = font_manager.findfont(t.get_fontproperties(), fallback_to_default=False)
        if "Inter" not in os.path.basename(path):
            problems.append("text not set in Inter (%s): %r" % (os.path.basename(path), _text_desc(t)))
        cmap = _charmap(path)
        missing = sorted({ch for ch in s if ch not in "\n\t " and ord(ch) not in cmap})
        if missing:
            problems.append("missing glyphs %s in %s: %r" % ("".join(missing),
                            os.path.basename(path), _text_desc(t)))

    # text on text
    tol = 0.35
    for i in range(len(texts)):
        a = texts[i]
        if a.get_gid() == "qa-skip":
            continue
        ra = _shrink(tb[id(a)], tol)
        for j in range(i + 1, len(texts)):
            b = texts[j]
            if b.get_gid() == "qa-skip":
                continue
            if _inter(ra, _shrink(tb[id(b)], tol)):
                problems.append("text overlap: %r <> %r" % (_text_desc(a), _text_desc(b)))

    # boxes: containment, box-box overlap, foreign text on boxes
    brect = []
    for b in qa["boxes"]:
        bb = b.patch.get_window_extent(r)
        brect.append((b, (bb.x0, bb.y0, bb.x1, bb.y1)))
    for b, rect in brect:
        for t in b.texts:
            if not _contains(rect, tb.get(id(t), rect), 1.2):
                problems.append("text escapes box %r: %r" % (b.name, _text_desc(t)))
    for i in range(len(brect)):
        for j in range(i + 1, len(brect)):
            if _inter(_shrink(brect[i][1], 0.5), _shrink(brect[j][1], 0.5)):
                problems.append("boxes overlap: %r <> %r" % (brect[i][0].name, brect[j][0].name))
    for t in texts:
        own = boxes_of.get(id(t))
        rt = _shrink(tb[id(t)], tol)
        for b, rect in brect:
            if b is own:
                continue
            if _inter(rt, _shrink(rect, 0.5)):
                problems.append("text %r lies on box %r" % (_text_desc(t), b.name))

    # obstacles (glyph markers, artwork) vs text
    orects = []
    for ax, x, y, w, h in qa["obstacles"]:
        (x0, y0), (x1, y1) = ax.transData.transform([(x, y), (x + w, y + h)])
        orects.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
    for t in texts:
        rt = _shrink(tb[id(t)], tol)
        for o in orects:
            if _inter(rt, _shrink(o, 0.4)):
                problems.append("text %r lies on a glyph/artwork" % _text_desc(t))
                break

    # arrows vs text, boxes, other arrows
    segs = []
    for k, a in enumerate(qa["arrows"]):
        pts = a["ax"].transData.transform(a["pts"])
        segs.append([(tuple(pts[i]), tuple(pts[i + 1])) for i in range(len(pts) - 1)])
        if a["head"] is not None:
            hb = a["head"].get_window_extent(r)
            hrect = (hb.x0, hb.y0, hb.x1, hb.y1)
            for t in texts:
                if _inter(_shrink(tb[id(t)], tol), _shrink(hrect, 0.3)):
                    problems.append("arrowhead %d on text %r" % (k, _text_desc(t)))
    for k, sl in enumerate(segs):
        for p, q in sl:
            for t in texts:
                if _seg_rect(p, q, _shrink(tb[id(t)], 0.8)):
                    problems.append("arrow %d crosses text %r" % (k, _text_desc(t)))
            for b, rect in brect:
                if _seg_rect(p, q, _shrink(rect, 1.5)):
                    problems.append("arrow %d passes through box %r" % (k, b.name))
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            gi, gj = qa["arrows"][i]["group"], qa["arrows"][j]["group"]
            if gi is not None and gi == gj:
                continue
            for p, q in segs[i]:
                for u, v in segs[j]:
                    if _seg_cross(p, q, u, v):
                        problems.append("arrows %d and %d cross" % (i, j))

    # colours of artwork: house palette and data-colormap stops only, opaque only
    for art in fig.findobj(lambda o: hasattr(o, "get_facecolor") or isinstance(o, Line2D)):
        if isinstance(art, Text):
            continue
        cols = []
        if isinstance(art, Line2D):
            cols = [art.get_color(), art.get_markerfacecolor(), art.get_markeredgecolor()]
        else:
            try:
                fc = art.get_facecolor()
                ec = art.get_edgecolor()
            except Exception:  # noqa: BLE001
                continue
            for c in (fc, ec):
                if hasattr(c, "shape") and getattr(c, "ndim", 1) == 2:
                    cols.extend([tuple(x) for x in c])
                else:
                    cols.append(c)
            get_hc = getattr(art, "get_hatchcolor", None)
            if get_hc is not None and getattr(art, "get_hatch", lambda: None)():
                cols.append(get_hc())
        for c in cols:
            if c is None or (isinstance(c, str) and c == "none"):
                continue
            rgba = to_rgba(c)
            if rgba[3] == 0.0:
                continue
            if rgba[3] < 1.0:
                problems.append("translucent artwork colour %s on %s" % (to_hex(rgba), type(art).__name__))
            hx = to_hex(rgba).upper()
            if hx not in PALETTE_HEX:
                problems.append("off-palette colour %s on %s" % (hx, type(art).__name__))

    stats = {"texts": len(texts), "boxes": len(qa["boxes"]), "arrows": len(qa["arrows"]),
             "obstacles": len(qa["obstacles"])}
    seen, uniq = set(), []
    for p_ in problems:
        if p_ not in seen:
            seen.add(p_)
            uniq.append(p_)
    return stats, uniq


REPORTS = {}


def save(fig, stem, strict=True):
    """Audit, then save <stem>.pdf and <stem>.png into figures/ with tk.save_tk_fig.

    With strict=True any layout problem aborts before anything is written."""
    stats, problems = check_layout(fig)
    w, h = fig.get_size_inches()
    REPORTS[stem] = {"stats": stats, "problems": problems,
                     "size_in": [round(float(w), 4), round(float(h), 4)],
                     "texts": list(getattr(fig, "_qa_texts", []))}
    if problems:
        print("[%s] %d layout problem(s):" % (stem, len(problems)))
        for p_ in problems:
            print("   -", p_)
        if strict:
            plt.close(fig)
            raise SystemExit("layout QA failed for %s" % stem)
    tk.save_tk_fig(fig, os.fspath(FIGURES_DIR / stem))
    plt.close(fig)
    print("[%s] wrote %s.pdf and %s.png (%.2f x %.3f in), QA clean: %s"
          % (stem, stem, stem, w, h, not problems))
    return [FIGURES_DIR / (stem + ".pdf"), FIGURES_DIR / (stem + ".png")]
