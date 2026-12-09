"""Shared house style and a point-unit drawing canvas for the P08 figure suite.

Every figure script imports this module first. It

* locates the series design system (``papers/_design_system/tk_plot_style.py``)
  relative to this file, never through an absolute machine path;
* installs the house style with the Inter TrueType files (``TK_FONT_DIR`` or the
  usual per-user font folders) and turns every ``TkStyleWarning`` into an error,
  so a figure that departs from the house rules cannot be written;
* provides :class:`Canvas`, a full-bleed axes whose data unit is one PostScript
  point (1/72 in). Schematics are laid out in points, so 7 pt text, 0.6 pt
  rules and 4 pt arrowheads keep their exact printed size.

Nothing here reads data or prints numbers; figure scripts read their numbers
from ``figures/data/*.json`` (written by the extraction scripts).
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import warnings
from pathlib import Path

FIG_DIR = Path(__file__).resolve().parent
DATA_DIR = FIG_DIR / "data"
DESIGN_DIR = Path(__file__).resolve().parents[3] / "_design_system"
if str(DESIGN_DIR) not in sys.path:
    sys.path.insert(0, str(DESIGN_DIR))

import tk_plot_style as tk  # noqa: E402

os.environ.setdefault("MPLBACKEND", "Agg")
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.text  # noqa: E402,F401
import numpy as np  # noqa: E402
from matplotlib.font_manager import FontProperties, fontManager  # noqa: E402
from matplotlib.patches import FancyBboxPatch, PathPatch, Polygon, Rectangle  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from matplotlib.textpath import TextToPath  # noqa: E402

_TEXT2PATH = TextToPath()

# ---------------------------------------------------------------------------
# Tokens (all from tk_plot_style; nothing new is invented here)
# ---------------------------------------------------------------------------
P = tk.TK_PALETTE
INK, SLATEDEEP, SLATE = P["ink"], P["slatedeep"], P["slate"]
HAIR, GRID, TINT, PAPER = P["hair"], P["grid"], P["tint"], P["paper"]
COBALT, SKY, GREEN, MAUVE = P["cobalt"], P["sky"], P["green"], P["mauve"]
AMBER, AMBERDEEP, VERMILION = P["amber"], P["amberdeep"], P["vermilion"]
LW = tk.LINE_WIDTHS_PT
FS = tk.FONT_SIZES_PT
LABEL, TICK = FS["label"], FS["tick"]          # 8 pt, 7 pt (never smaller)

# Outline dash patterns in points (absolute; rc lines.scale_dashes is False).
DASHED = (0, (3.0, 2.0))                       # planned hardware, T3 badge
DASHDOT = (0, tuple(tk.TK_DASHES["mauve"]))    # R21 / R10 review-pending items
DOTTED = (0, (1.0, 1.6))                       # NOTE outline
GHOST = tuple("#" + c for c in tk.TK_PLATE_TONES["ghost"])       # plate tones are bare hex
NEUTRAL = tuple("#" + c for c in tk.TK_PLATE_TONES["neutral"])
ALERT = tuple("#" + c for c in tk.TK_PLATE_TONES["alert"])


def mix(colour, f):
    """`colour` blended with paper: f=1 is the colour, f=0 is white."""
    r, g, b = matplotlib.colors.to_rgb(colour)
    return (1 - f + f * r, 1 - f + f * g, 1 - f + f * b)


# Design-plan layer roles mapped onto the tk tokens (design_plan.md Section 1.1).
ROLE = {
    "client": dict(ec=COBALT, fc=mix(COBALT, 0.09)),
    "server": dict(ec=SKY, fc=mix(SKY, 0.13)),
    "skill": dict(ec=GREEN, fc=mix(GREEN, 0.09)),
    "transport": dict(ec=AMBER, fc=mix(AMBER, 0.11)),
    "ios": dict(ec=SLATEDEEP, fc=TINT),
    "sim": dict(ec=MAUVE, fc=mix(MAUVE, 0.13)),
    "hw": dict(ec=SLATE, fc=PAPER),
    "limit": dict(ec=VERMILION, fc=mix(VERMILION, 0.08)),
    "neutral": dict(ec=SLATEDEEP, fc=PAPER),
}

SANS = "Inter"
MONO = "Inconsolatazi4"
MONO_KERN = 0.0           # Inconsolatazi4 has natural sidebearings; negative kerning cramps sans/mono seams


def _font_dir_candidates():
    env = os.environ.get("TK_FONT_DIR")
    if env:
        yield Path(env)
    home = Path.home()
    for parts in (("Library", "Fonts"), (".local", "share", "fonts"), (".fonts",)):
        yield home.joinpath(*parts)
    for p in ("/Library/Fonts", "/usr/share/fonts/truetype/inter", "/usr/local/share/fonts"):
        yield Path(p)


def setup_style():
    """Install the house style with Inter; every TkStyleWarning becomes an error."""
    global MONO
    warnings.simplefilter("error", tk.TkStyleWarning)
    # A glyph missing from Inter or Inconsolatazi4 would print as tofu or a fallback face.
    warnings.filterwarnings("error", message=r"Glyph .* missing from font")
    font_dir = next((d for d in _font_dir_candidates() if (d / "Inter-Regular.ttf").is_file()), None)
    if font_dir is None:
        raise RuntimeError("Inter-Regular.ttf not found: set TK_FONT_DIR to a folder holding the Inter .ttf files")
    family = tk.apply_tk_style(font_dir=str(font_dir), strict=True)
    if family != "Inter":
        raise RuntimeError("house font resolved to %r, not Inter" % family)
    local_fonts = FIG_DIR / "fonts"
    if local_fonts.is_dir():
        for ext in ("*.otf", "*.ttf"):
            for fp in sorted(local_fonts.glob(ext)):
                fontManager.addfont(str(fp))
    names = {f.name for f in fontManager.ttflist}
    if "Inconsolatazi4" in names:
        MONO = "Inconsolatazi4"
    elif "Inconsolata" in names:
        MONO = "Inconsolata"
    else:
        raise RuntimeError("Inconsolatazi4 font not found in figures/fonts/ or system fonts")
    # Schematics draw on a bare canvas: no grid on the full-bleed axes.
    matplotlib.rcParams["axes.grid"] = False
    # Unhinted glyph advances in the raster output too, so the PNG sets text with the
    # same advances as the PDF (TrueType widths) and point-unit layout holds in both.
    matplotlib.rcParams["text.hinting"] = "no_hinting"
    return family


def font_report():
    """Font files actually used (basename only), for the manifest."""
    out = {}
    for fam in (SANS, MONO):
        for w in ("normal", "bold"):
            try:
                path = matplotlib.font_manager.findfont(FontProperties(family=fam, weight=w),
                                                        fallback_to_default=False)
                out["%s %s" % (fam, w)] = os.path.basename(path)
            except ValueError:
                pass
    return out


# ---------------------------------------------------------------------------
# Point canvas
# ---------------------------------------------------------------------------
class Canvas:
    """A figure with one full-bleed axes whose data unit is 1 pt (origin bottom-left)."""

    def __init__(self, width="wide", height_in=3.0):
        fig, ax = tk.tk_figure(width, height=height_in)
        fig.set_layout_engine("none")
        w_in, h_in = fig.get_size_inches()
        self.W, self.H = float(w_in) * 72.0, float(h_in) * 72.0
        ax.set_position([0.0, 0.0, 1.0, 1.0])
        ax.set_xlim(0.0, self.W)
        ax.set_ylim(0.0, self.H)
        ax.axis("off")
        self.fig, self.ax = fig, ax
        self.y0 = 0.0
        self._renderer = fig.canvas.get_renderer()
        self._cache = {}

    def fit_height(self, y_low, margin=3.0, step=0.72):
        """Trim the page at the bottom to end `margin` pt below `y_low` (1 unit stays 1 pt).

        The new height is rounded up to a multiple of `step` (0.72 pt = 0.01 in). Returns
        the page height in points; ``self.y0`` becomes the y of the new bottom edge.
        """
        h = math.ceil((self.H - y_low + margin) / step - 1e-9) * step
        self.fig.set_size_inches(self.W / 72.0, h / 72.0)
        self.ax.set_ylim(self.H - h, self.H)
        self.y0 = self.H - h
        return h

    # -- text ------------------------------------------------------------
    @staticmethod
    def fp(size=TICK, weight="normal", mono=False, style="normal"):
        return FontProperties(family=MONO if mono else SANS, size=size, weight=weight, style=style)

    def tw(self, s, size=TICK, weight="normal", mono=False, style="normal"):
        """Advance width of `s` in points, from unhinted TrueType metrics (as set in the PDF)."""
        key = (s, size, weight, mono, style)
        if key not in self._cache:
            w, h, d = _TEXT2PATH.get_text_width_height_descent(
                s, self.fp(size, weight, mono, style), ismath="$" in s)
            self._cache[key] = float(w)
        return self._cache[key]

    def text(self, x, y, s, size=TICK, weight="normal", color=INK, ha="left", va="baseline",
             mono=False, style="normal", z=6, bg=None, rotation=0.0, **kw):
        if size < 7.0 - 1e-6:
            raise ValueError("figure text below 7 pt: %r" % s)
        if bg is not None:
            kw["bbox"] = dict(boxstyle="square,pad=0.14", fc=bg, ec="none")
        return self.ax.text(x, y, s, fontproperties=self.fp(size, weight, mono, style), color=color,
                            ha=ha, va=va, zorder=z, rotation=rotation, **kw)

    def runs(self, x, y, parts, size=TICK, color=INK, va="baseline", z=6, ha="left", kern=MONO_KERN):
        """Draw text pieces side by side. parts: [(text, {"mono":..,"weight":..,"color":..}), ...].

        `kern` (pt, negative = tighter) is applied wherever the face switches between the
        sans and the monospace font: monospace cells centre narrow glyphs, which otherwise
        reads as an extra space at the boundary.
        """
        widths = [self.tw(t, size, o.get("weight", "normal"), o.get("mono", False), o.get("style", "normal"))
                  for t, o in parts]
        kerns = [0.0] + _boundary_kerns(parts, kern)
        total = sum(widths) + sum(kerns)
        if ha == "center":
            x -= total / 2.0
        elif ha == "right":
            x -= total
        cx = x
        for (t, o), w, k in zip(parts, widths, kerns):
            cx += k
            self.text(cx, y, t, size=size, weight=o.get("weight", "normal"), mono=o.get("mono", False),
                      style=o.get("style", "normal"), color=o.get("color", color), va=va, z=z)
            cx += w
        return total

    def runs_width(self, parts, size=TICK, kern=MONO_KERN):
        """Width that :meth:`runs` would occupy."""
        widths = [self.tw(t, size, o.get("weight", "normal"), o.get("mono", False), o.get("style", "normal"))
                  for t, o in parts]
        return sum(widths) + sum(_boundary_kerns(parts, kern))

    # -- shapes ----------------------------------------------------------
    def rect(self, x, y, w, h, fc="none", ec=INK, lw=0.6, ls="solid", r=2.5, hatch=None, z=2,
             hatchcolor=None, alpha=1.0):
        style = "round,pad=0,rounding_size=%g" % r if r > 0 else "square,pad=0"
        kw = {}
        if hatch is not None and hatchcolor is not None:
            kw["hatchcolor"] = hatchcolor
        p = FancyBboxPatch((x, y), w, h, boxstyle=style, fc=fc, ec=ec, lw=lw, ls=ls, hatch=hatch,
                           zorder=z, joinstyle="round", capstyle="butt", alpha=alpha, **kw)
        self.ax.add_patch(p)
        return p

    def poly(self, pts, fc="none", ec=INK, lw=0.6, ls="solid", z=2, closed=True, hatch=None,
             hatchcolor=None):
        kw = {}
        if hatch is not None and hatchcolor is not None:
            kw["hatchcolor"] = hatchcolor
        p = Polygon(np.asarray(pts, float), closed=closed, fc=fc, ec=ec, lw=lw, ls=ls, zorder=z,
                    joinstyle="round", hatch=hatch, **kw)
        self.ax.add_patch(p)
        return p

    def line(self, pts, color=SLATEDEEP, lw=0.6, ls="solid", z=3, r=0.0):
        path = rounded_path(pts, r)
        p = PathPatch(path, fill=False, ec=color, lw=lw, ls=ls, zorder=z, capstyle="butt", joinstyle="round")
        self.ax.add_patch(p)
        return p

    def arrow(self, pts, color=SLATEDEEP, lw=0.7, ls="solid", head=True, tail=False, r=4.0,
              hl=4.4, hw=1.75, z=3, double=False, gap=1.1):
        """Orthogonal (or any) polyline with rounded corners and filled triangular heads."""
        pts = [np.asarray(p, float) for p in pts]
        tips = []
        if head:
            u = _unit(pts[-1] - pts[-2])
            tips.append((pts[-1].copy(), u))
            pts[-1] = pts[-1] - u * hl * 0.85
        if tail:
            u = _unit(pts[0] - pts[1])
            tips.append((pts[0].copy(), u))
            pts[0] = pts[0] - u * hl * 0.85
        if double:
            for s in (+1, -1):
                self.line(_offset_polyline(pts, s * gap), color=color, lw=lw * 0.75, ls=ls, z=z, r=r)
        else:
            self.line(pts, color=color, lw=lw, ls=ls, z=z, r=r)
        for tip, u in tips:
            n = np.array([-u[1], u[0]])
            base = tip - u * hl
            w = hw * (1.45 if double else 1.0)
            self.poly([tip, base + n * w, base - n * w], fc=color, ec=color, lw=0.3, z=z + 0.1)

    def node(self, x, y, w, h, title=None, lines=(), role="neutral", lw=0.8, ls="solid", r=3.0,
             title_size=TICK, title_weight="bold", body_size=TICK, title_mono=False, align="center",
             pad=4.0, leading=None, fc=None, ec=None, z=2, text_color=INK, body_color=None,
             valign="center", hatch=None, hatchcolor=None):
        """Rounded box with an optional bold title line and body lines (each str or (str, mono))."""
        st = ROLE[role]
        self.rect(x, y, w, h, fc=fc or st["fc"], ec=ec or st["ec"], lw=lw, ls=ls, r=r, z=z,
                  hatch=hatch, hatchcolor=hatchcolor)
        leading = leading or 1.22 * body_size
        rows = []
        if title:
            rows.append((title, title_size, title_weight, title_mono, text_color))
        for item in lines:
            if isinstance(item, tuple):
                s, mono = item[0], item[1]
                col = item[2] if len(item) > 2 else (body_color or text_color)
            else:
                s, mono, col = item, False, (body_color or text_color)
            rows.append((s, body_size, "normal", mono, col))
        if not rows:
            return
        heights = [1.22 * rows[0][1]] + [leading] * (len(rows) - 1)
        block = sum(heights)
        if valign == "center":
            top = y + h / 2.0 + block / 2.0
        else:
            top = y + h - pad
        cy = top
        for (s, size, weight, mono, col), lh in zip(rows, heights):
            cy -= lh
            base = cy + 0.28 * size
            if align == "center":
                self.text(x + w / 2.0, base, s, size=size, weight=weight, mono=mono, color=col, ha="center", z=z + 4)
            else:
                self.text(x + pad, base, s, size=size, weight=weight, mono=mono, color=col, ha="left", z=z + 4)

    def chip(self, x, y, s, size=TICK, mono=False, weight="normal", fc=PAPER, ec=SLATEDEEP, lw=0.6,
             ls="solid", r=2.0, padx=3.0, h=None, color=INK, anchor="left", z=7, hatch=None,
             hatchcolor=None):
        """Auto-sized rounded label chip; (x, y) is the left/centre/right of its baseline row centre."""
        w = self.tw(s, size, weight, mono) + 2 * padx
        h = h or size * 1.55
        if anchor == "center":
            x0 = x - w / 2.0
        elif anchor == "right":
            x0 = x - w
        else:
            x0 = x
        self.rect(x0, y - h / 2.0, w, h, fc=fc, ec=ec, lw=lw, ls=ls, r=r, z=z, hatch=hatch, hatchcolor=hatchcolor)
        self.text(x0 + w / 2.0, y - 0.36 * size, s, size=size, mono=mono, weight=weight, color=color,
                  ha="center", z=z + 1)
        return x0, w, h

    def badge(self, x_right, y_top, s, kind="T2", size=TICK):
        """Evidence/honesty badge anchored at its top-right corner. Returns its left x."""
        h = size * 1.75
        padx = 3.4
        weight = "bold" if kind in ("T1",) else "normal"
        w = self.tw(s, size, weight) + 2 * padx
        x0 = x_right - w
        y0 = y_top - h
        if kind == "T1":
            self.rect(x0, y0, w, h, fc=INK, ec=INK, lw=0.6, r=2.2, z=8)
            col = PAPER
        elif kind == "T2":
            self.rect(x0, y0, w, h, fc=PAPER, ec=INK, lw=0.6, r=2.2, z=8)
            col = INK
        elif kind == "T3":
            self.rect(x0, y0, w, h, fc=PAPER, ec=INK, lw=0.6, ls=(0, (2.2, 1.4)), r=2.2, z=8)
            col = INK
        elif kind == "pending":
            self.rect(x0, y0, w, h, fc=PAPER, ec=AMBERDEEP, lw=0.8, ls=DASHDOT, r=2.2, z=8)
            col = INK
        elif kind == "honesty":
            self.rect(x0, y0, w, h, fc=GHOST[3], ec="none", lw=0.0, r=2.2, z=8)
            col = SLATEDEEP
        else:
            raise ValueError(kind)
        self.text(x0 + w / 2.0, y0 + h / 2.0 - 0.36 * size, s, size=size, weight=weight, color=col,
                  ha="center", z=9)
        return x0

    def badge_row(self, x_right, y_top, items, gap=4.0, size=TICK):
        """Right-to-left row of badges [(text, kind), ...]; returns the left x of the row."""
        x = x_right
        for s, kind in reversed(items):
            x = self.badge(x, y_top, s, kind, size=size) - gap
        return x + gap

    def badge_width(self, s, kind="T2", size=TICK):
        return self.tw(s, size, "bold" if kind == "T1" else "normal") + 6.8

    def padlock(self, x, y, s=6.0, color=SLATEDEEP, z=9):
        """Small padlock glyph, (x, y) = bottom-left of the body."""
        self.rect(x, y, s, s * 0.72, fc=color, ec=color, lw=0.4, r=0.8, z=z)
        th = np.linspace(0, np.pi, 24)
        cx, cy, rr = x + s / 2.0, y + s * 0.72, s * 0.30
        pts = np.c_[cx + rr * np.cos(th), cy + rr * np.sin(th) * 1.15]
        self.line(pts, color=color, lw=0.9, z=z)

    def diamond(self, cx, cy, w, h, fc=PAPER, ec=SLATEDEEP, lw=0.7, ls="solid", z=2):
        return self.poly([(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)],
                         fc=fc, ec=ec, lw=lw, ls=ls, z=z)

    def panel(self, x, y, letter):
        """Bold lowercase panel letter at (x, y) baseline-left."""
        return self.text(x, y, letter, size=FS["panel"], weight="bold", color=INK)


_MARKUP = re.compile(r"(`[^`]+`|\[GT\])")


def rich(s, color=INK, weight="normal"):
    """Inline markup to Canvas.runs parts: `code` sets in mono, [GT] in mono slatedeep."""
    parts = []
    for tok in _MARKUP.split(s):
        if not tok:
            continue
        if tok == "[GT]":
            parts.append((tok, {"mono": True, "color": SLATEDEEP}))
        elif tok.startswith("`") and tok.endswith("`"):
            parts.append((tok[1:-1], {"mono": True, "color": color}))
        else:
            parts.append((tok, {"color": color, "weight": weight}))
    return parts


def _boundary_kerns(parts, kern):
    """Kern between consecutive runs: only at a sans/mono switch with no space at the seam."""
    out = []
    for (ta, oa), (tb, ob) in zip(parts[:-1], parts[1:]):
        switch = bool(oa.get("mono", False)) != bool(ob.get("mono", False))
        spaced = (not ta) or (not tb) or ta[-1].isspace() or tb[0].isspace()
        out.append(kern if switch and not spaced else 0.0)
    return out


def _unit(v):
    n = float(np.hypot(v[0], v[1]))
    if n == 0:
        raise ValueError("zero-length segment")
    return np.asarray(v, float) / n


def rounded_path(pts, r=0.0):
    pts = [np.asarray(p, float) for p in pts]
    verts, codes = [pts[0]], [MPath.MOVETO]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        lin, lout = np.hypot(*(b - a)), np.hypot(*(c - b))
        rr = min(r, lin / 2.0, lout / 2.0)
        if rr <= 0.05:
            verts.append(b)
            codes.append(MPath.LINETO)
            continue
        u1, u2 = _unit(b - a), _unit(c - b)
        if abs(float(u1[0] * u2[1] - u1[1] * u2[0])) < 1e-9:     # collinear: no corner
            verts.append(b)
            codes.append(MPath.LINETO)
            continue
        pa, pb = b - u1 * rr, b + u2 * rr
        verts += [pa, b, pb]
        codes += [MPath.LINETO, MPath.CURVE3, MPath.CURVE3]
    verts.append(pts[-1])
    codes.append(MPath.LINETO)
    return MPath(np.asarray(verts), codes)


def _offset_polyline(pts, d):
    """Parallel polyline at signed distance d (miter joins)."""
    pts = [np.asarray(p, float) for p in pts]
    out = []
    for i, p in enumerate(pts):
        if i == 0:
            u = _unit(pts[1] - pts[0])
            out.append(p + d * np.array([-u[1], u[0]]))
        elif i == len(pts) - 1:
            u = _unit(pts[-1] - pts[-2])
            out.append(p + d * np.array([-u[1], u[0]]))
        else:
            u1, u2 = _unit(p - pts[i - 1]), _unit(pts[i + 1] - p)
            n1, n2 = np.array([-u1[1], u1[0]]), np.array([-u2[1], u2[0]])
            m = n1 + n2
            m = m / np.hypot(*m)
            out.append(p + m * d / max(float(np.dot(m, n1)), 0.3))
    return out


# ---------------------------------------------------------------------------
# Layout audit: text must not collide with text or leave the page
# ---------------------------------------------------------------------------
def text_boxes(fig):
    """[(text, (x0, y0, x1, y1) in points)] for every visible, non-empty text artist."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    k = 72.0 / fig.dpi
    out = []
    for t in fig.findobj(matplotlib.text.Text):
        if not t.get_visible() or not t.get_text().strip():
            continue
        bb = t.get_window_extent(r)
        out.append((t.get_text(), (bb.x0 * k, bb.y0 * k, bb.x1 * k, bb.y1 * k)))
    return out


def audit_layout(fig, allow=(), margin=1.0, tol_x=0.8, tol_y=1.6):
    """Raise if two text boxes overlap or a box comes within `margin` pt of the page edge.

    Text boxes span the font's full ascender-descender height (about 1.21 em for Inter),
    so stacked lines at normal leading overlap by a fraction of a point without any ink
    touching; `tol_y` absorbs that, and `tol_x` absorbs the sans/mono kern in runs().
    `allow` lists (text_a, text_b) pairs whose overlap is intended.
    """
    w_pt, h_pt = (float(v) * 72.0 for v in fig.get_size_inches())
    boxes = text_boxes(fig)
    problems = []
    for s, (x0, y0, x1, y1) in boxes:
        if x0 < margin or y0 < margin or x1 > w_pt - margin or y1 > h_pt - margin:
            problems.append("off page: %r at (%.1f, %.1f, %.1f, %.1f)" % (s, x0, y0, x1, y1))
    allowed = {frozenset(p) for p in allow}
    for i in range(len(boxes)):
        sa, a = boxes[i]
        for j in range(i + 1, len(boxes)):
            sb, b = boxes[j]
            ox = min(a[2], b[2]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[1], b[1])
            if ox > tol_x and oy > tol_y and frozenset((sa, sb)) not in allowed:
                problems.append("overlap %.1fx%.1f pt: %r / %r" % (ox, oy, sa, sb))
    if problems:
        raise AssertionError("layout audit failed:\n  " + "\n  ".join(problems))
    return len(boxes)


# ---------------------------------------------------------------------------
# I/O
# ---------------------------------------------------------------------------
def load_json(name):
    with open(DATA_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


_CONSTANTS = None


def const_entry(key):
    """Full record {value, commit, path, line, source} of a constant pinned by
    extract_p08_constants.py (data/p08_constants.json)."""
    global _CONSTANTS
    if _CONSTANTS is None:
        _CONSTANTS = load_json("p08_constants.json")["constants"]
    if key not in _CONSTANTS:
        raise KeyError("constant %r is not pinned in data/p08_constants.json; add it to "
                       "extract_p08_constants.py" % key)
    return _CONSTANTS[key]


def const(key):
    """Value of a code constant pinned by extract_p08_constants.py."""
    return const_entry(key)["value"]


def const_src(key):
    """'path@commit:line' citation of a pinned constant, for provenance records."""
    e = const_entry(key)
    line = e.get("line")
    if isinstance(line, list):
        line = ", ".join(str(v) for v in line)
    return "%s@%s%s" % (e["path"], e["commit"], (":%s" % line) if line is not None else "")


def fmt_num(v):
    """Shortest plain rendering of a pinned number (1.0 -> '1.0', 0.25 -> '0.25', 25 -> '25')."""
    if isinstance(v, bool):
        raise TypeError(v)
    if isinstance(v, int):
        return str(v)
    return repr(float(v))


def write_provenance(stem, info):
    """Record what a figure shows and where each printed number comes from.

    Written to figures/data/provenance/<stem>.json; make_all.py merges these into
    figures/figure_manifest.json.
    """
    out = DATA_DIR / "provenance"
    out.mkdir(parents=True, exist_ok=True)
    with open(out / (stem + ".json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=2, ensure_ascii=False, sort_keys=False)
        fh.write("\n")


def save(fig, stem, audit=True, allow=(), margin=1.0):
    """Audit the layout, then save <stem>.pdf and <stem>.png (300 dpi, RGB on white) at the exact size."""
    if audit:
        audit_layout(fig, allow=allow, margin=margin)
    paths = tk.save_tk_fig(fig, FIG_DIR / stem, formats=("pdf", "png"), dpi=tk.MIN_DPI)
    plt.close(fig)
    return [Path(p) for p in paths]
