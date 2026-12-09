"""Shared helpers for the P10 figure scripts.

Every script in this folder imports this module. It
  * locates the house style (papers/_design_system/tk_plot_style.py) relative to
    this file and applies it with Inter as a hard requirement;
  * loads the extracted evidence in figures/data/ (written by extract_data.py,
    read-only against the tkhand repository);
  * provides schematic primitives drawn in a points coordinate system
    (1 data unit = 1 pt, origin bottom-left), so boxes, arrowheads and text
    keep exact sizes at the final 4.6 in or 6.5 in width;
  * audits each figure before saving: text below 7 pt, text in a colour that
    fails WCAG 2.1 contrast, text outside the canvas and overlapping text all
    fail the run, as do TkStyleWarning and missing-glyph warnings.

No absolute paths: everything is resolved from this file's location.
"""

import csv
import json
import math
import os
import subprocess
import sys
import warnings
from pathlib import Path

FIG_DIR = Path(__file__).resolve().parent
PAPER_DIR = FIG_DIR.parent
DATA = FIG_DIR / "data"
DESIGN = FIG_DIR.parents[2] / "_design_system"
TKHAND = FIG_DIR.parents[3] / "tkhand"

if str(DESIGN) not in sys.path:
    sys.path.insert(0, str(DESIGN))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.patches import FancyBboxPatch, PathPatch, Polygon, Rectangle  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from matplotlib.textpath import TextPath  # noqa: E402

import tk_plot_style as tk  # noqa: E402

P = tk.TK_PALETTE
INK = P["ink"]
SLATEDEEP = P["slatedeep"]
SLATE = P["slate"]
HAIR = P["hair"]
GRID = P["grid"]
TINT = P["tint"]
WHITE = "#FFFFFF"
COBALT = P["cobalt"]
VERMILION = P["vermilion"]
GREEN = P["green"]
MAUVE = P["mauve"]
SKY = P["sky"]
AMBER = P["amber"]
AMBERDEEP = P["amberdeep"]

# Text may only be set in these inks (each >= 4.5:1 on white, see tk_plot_style).
TEXT_INKS = {INK, SLATEDEEP, SLATE, COBALT, AMBERDEEP, WHITE}
MIN_TEXT_PT = 7.0

# Line weights (pt). Plotted data series use the house data weight; the
# schematics use lighter strokes for boxes, flows, calls and leaders.
LW_SERIES = tk.LINE_WIDTHS_PT["data"]
LW_BOX = 0.6
LW_FLOW = 0.9
LW_CALL = 0.7
LW_LEADER = tk.LINE_WIDTHS_PT["leader"]


def setup():
    """Apply the house style; Inter is mandatory (strict)."""
    font_dir = os.environ.get("TK_FONT_DIR")
    if not font_dir:
        home_fonts = Path.home() / "Library" / "Fonts"
        font_dir = str(home_fonts) if home_fonts.is_dir() else None
    family = tk.apply_tk_style(font_dir=font_dir, strict=True)
    if family != "Inter":
        raise RuntimeError("Inter is required for the series figures")
    return family


def tint(name_or_hex, alpha):
    """Colour blended with white at opacity `alpha` (hex string)."""
    h = P.get(name_or_hex, name_or_hex).lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    mix = [round(255 + (c - 255) * alpha) for c in rgb]
    return "#%02X%02X%02X" % tuple(mix)


# Role colours for schematics: (fill, edge). Text on them is always ink.
ROLE = {
    "core": (tint("green", 0.12), GREEN),
    "device": (tint("cobalt", 0.11), COBALT),
    "host": (tint("amber", 0.15), AMBER),
    "generated": (tint("sky", 0.18), SKY),
    "neutral": (TINT, SLATE),
    "plain": (WHITE, SLATEDEEP),
}


def fmt_int(n):
    return "{:,}".format(int(n))


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load_json(name):
    with open(DATA / name, encoding="utf-8") as fh:
        return json.load(fh)


def load_csv(name):
    with open(DATA / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def git_show(sha, path):
    """Read-only `git show <sha>:<path>` from the tkhand repository (bytes)."""
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    return subprocess.run(["git", "-C", str(TKHAND), "show", "%s:%s" % (sha, path)],
                          check=True, capture_output=True, env=env).stdout


def check_source(sha, path, expect):
    """Verify printed code anchors: each (line_no, substring) in `expect` must hold
    in the committed file <sha>:<path>. Returns the file's line count."""
    text = git_show(sha, path).decode("utf-8")
    lines = text.split("\n")
    for no, sub in expect:
        if sub not in lines[no - 1]:
            raise AssertionError("%s:%d at %s does not contain %r" % (path, no, sha, sub))
    return text.count("\n")


# Guide stage bands (13), from the section headings of the committed guide
# (guide_build.json page_map); labels follow the fig06 caption.
STAGES = (
    (1, 16, "Front matter"), (17, 22, "Pre-build checks"), (23, 26, "Fingers"),
    (27, 28, "Palm"), (29, 31, "Thumb"), (32, 34, "Wrist"), (35, 50, "Forearm"),
    (51, 55, "Tendons"), (56, 60, "Wiring"), (61, 63, "Roll base"),
    (64, 68, "Calibration"), (69, 71, "Safety"), (72, 73, "Reference"),
)
_SECTION_TO_STAGE = {
    "cover": "Front matter", "Before you build": "Front matter",
    "Check before you build": "Pre-build checks", "Fingers": "Fingers", "Palm": "Palm",
    "Thumb": "Thumb", "Wrist": "Wrist", "Forearm": "Forearm", "Tendons": "Tendons",
    "Wiring": "Wiring", "Wiring steps": "Wiring", "Roll base and forearm": "Roll base",
    "Calibration and first power": "Calibration", "Calibration, continued": "Calibration",
    "Safety": "Safety", "Reference": "Reference",
}


def check_stages(page_map):
    """Assert STAGES matches the committed page map section by section."""
    for entry in page_map:
        want = _SECTION_TO_STAGE[entry["section"]]
        got = [s for a, b, s in STAGES if a <= entry["page"] <= b]
        if got != [want]:
            raise AssertionError("stage band mismatch on page %d" % entry["page"])
    return True


# ---------------------------------------------------------------------------
# Schematic canvas and primitives (points coordinates)
# ---------------------------------------------------------------------------
def manual_figure(width="wide", height_in=3.6):
    """Figure at the exact series width whose axes are placed by hand.

    The house style turns constrained layout on; with layout="none",
    Figure.savefig restores the engine from rcParams after the first save, so
    a later save would run constrained layout. A no-op placeholder engine keeps
    manual placements exact across the PDF and PNG saves.
    """
    from matplotlib.layout_engine import PlaceHolderLayoutEngine
    w_in = tk.figure_width(width)
    fig = plt.figure(figsize=(w_in, height_in), layout="none")
    fig.set_layout_engine(PlaceHolderLayoutEngine(adjust_compatible=True,
                                                  colorbar_gridspec=False))
    return fig


def canvas(width="wide", height_in=3.6):
    """Full-bleed axes in points: x in [0, W], y in [0, H], origin bottom-left."""
    w_in = tk.figure_width(width)
    fig = manual_figure(width, height_in)
    ax = fig.add_axes((0, 0, 1, 1))
    W, H = w_in * 72.0, height_in * 72.0
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_axis_off()
    ax.grid(False)
    return fig, ax, W, H


def text_width(s, size=7.0, weight="normal", style="normal"):
    """Advance width of `s` in points, set in Inter."""
    if not s:
        return 0.0
    prop = FontProperties(family="Inter", weight=weight, style=style)
    return TextPath((0, 0), s, size=size, prop=prop).get_extents().width


def box(ax, x, y, w, h, fc=WHITE, ec=SLATEDEEP, lw=LW_BOX, r=3.0, ls="-", z=2.0):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=%g" % r,
                       facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls,
                       zorder=z, joinstyle="round", capstyle="round")
    ax.add_patch(p)
    return p


def role_box(ax, x, y, w, h, role, r=3.0, lw=LW_BOX, ls="-", z=2.0):
    fc, ec = ROLE[role]
    return box(ax, x, y, w, h, fc=fc, ec=ec, lw=lw, r=r, ls=ls, z=z)


def label(ax, x, y, s, size=7.0, color=INK, weight="normal", ha="center", va="center",
          z=6.0, style="normal", **kw):
    return ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, ha=ha, va=va,
                   zorder=z, fontstyle=style, **kw)


_T2P = None


def layout_width(s, size=7.0, weight="normal"):
    """Unhinted layout (advance) width of `s` in points, set in Inter: the width
    the PDF backend uses, independent of the raster resolution."""
    global _T2P
    if _T2P is None:
        from matplotlib.textpath import TextToPath
        _T2P = TextToPath()
    prop = FontProperties(family="Inter", weight=weight, size=size)
    ismath = True if ("$" in s and s.count("$") >= 2) else False
    return _T2P.get_text_width_height_descent(s, prop, ismath=ismath)[0]


def rich(ax, x, y, parts, ha="left", va="center", size=7.0, gap=3.2, z=6.0):
    """One line set from parts (text, colour[, weight[, size]]) placed side by side
    with `gap` pt between them, e.g. a trigger in ink followed by its code anchor
    in slatedeep. Widths are unhinted layout widths, so spacing is identical in
    the PDF and the PNG. Only for points-coordinate axes (canvas()).
    Returns (texts, width_pt)."""
    texts, widths = [], []
    for part in parts:
        txt, col = part[0], part[1]
        wt = part[2] if len(part) > 2 else "normal"
        sz = part[3] if len(part) > 3 else size
        t = ax.text(0.0, y, txt, fontsize=sz, color=col, fontweight=wt, ha="left", va=va,
                    zorder=z)
        texts.append(t)
        widths.append(layout_width(txt, sz, wt))
    total = sum(widths) + gap * (len(parts) - 1)
    x0 = {"left": x, "center": x - total / 2.0, "right": x - total}[ha]
    for t, w in zip(texts, widths):
        t.set_x(x0)
        x0 += w + gap
    return texts, total


def two_line(ax, cx, cy, top, bottom, top_size=7.5, bottom_size=7.0, gap=4.5,
             top_weight="normal", ha="center"):
    """Name over anchor, centred on (cx, cy)."""
    a = label(ax, cx, cy + gap, top, size=top_size, weight=top_weight, ha=ha)
    b = label(ax, cx, cy - gap, bottom, size=bottom_size, color=SLATEDEEP, ha=ha)
    return a, b


def arrowhead(ax, tip, direction, color=INK, length=4.2, half_width=1.8, z=3.1,
              hollow=False, lw=LW_BOX):
    ux, uy = direction
    n = math.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    nx, ny = -uy, ux
    bx, by = tip[0] - ux * length, tip[1] - uy * length
    pts = [tip, (bx + nx * half_width, by + ny * half_width),
           (bx - nx * half_width, by - ny * half_width)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=WHITE if hollow else color,
                         edgecolor=color if hollow else "none", linewidth=lw,
                         zorder=z, joinstyle="miter"))


def route(ax, pts, color=INK, lw=LW_FLOW, r=4.0, head="end", ls="-", z=3.0,
          head_len=4.2, head_w=1.8, hollow=False):
    """Orthogonal polyline through `pts` with rounded corners and filled
    arrowheads (head = "end", "start", "both" or None)."""
    pts = [(float(a), float(b)) for a, b in pts]

    def unit(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy)
        return (dx / d, dy / d), d

    if head in ("end", "both"):
        (ux, uy), _ = unit(pts[-2], pts[-1])
        tip = pts[-1]
        arrowhead(ax, tip, (ux, uy), color, head_len, head_w, z + 0.1, hollow=hollow)
        back = head_len * (1.0 if hollow else 0.85)
        pts[-1] = (tip[0] - ux * back, tip[1] - uy * back)
    if head in ("start", "both"):
        (ux, uy), _ = unit(pts[1], pts[0])
        tip = pts[0]
        arrowhead(ax, tip, (ux, uy), color, head_len, head_w, z + 0.1, hollow=hollow)
        back = head_len * (1.0 if hollow else 0.85)
        pts[0] = (tip[0] - ux * back, tip[1] - uy * back)
    verts, codes = [pts[0]], [MPath.MOVETO]
    for i in range(1, len(pts) - 1):
        a, v, b = pts[i - 1], pts[i], pts[i + 1]
        (u1x, u1y), d1 = unit(a, v)
        (u2x, u2y), d2 = unit(v, b)
        rr = min(r, d1 * (1.0 if i == 1 else 0.5), d2 * (1.0 if i == len(pts) - 2 else 0.5))
        verts += [(v[0] - u1x * rr, v[1] - u1y * rr), v, (v[0] + u2x * rr, v[1] + u2y * rr)]
        codes += [MPath.LINETO, MPath.CURVE3, MPath.CURVE3]
    verts.append(pts[-1])
    codes.append(MPath.LINETO)
    patch = PathPatch(MPath(verts, codes), facecolor="none", edgecolor=color, linewidth=lw,
                      linestyle=ls, zorder=z, capstyle="butt", joinstyle="round")
    ax.add_patch(patch)
    return patch


def diamond(ax, cx, cy, w, h, fc=WHITE, ec=SLATEDEEP, lw=LW_BOX, z=2.0):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw,
                         zorder=z, joinstyle="round"))


def honesty_note(ax, x, y, s, ha="left", va="bottom", size=7.0, transform=None, z=8.0,
                 **kw):
    """Amber hairline frame, amberdeep text: the series' honesty label."""
    if transform is not None:
        kw["transform"] = transform
    kw.setdefault("multialignment", "left")
    return ax.text(x, y, s, fontsize=size, color=AMBERDEEP, ha=ha, va=va, zorder=z,
                   bbox=dict(boxstyle="round,pad=0.38,rounding_size=0.3", facecolor=WHITE,
                             edgecolor=AMBER, linewidth=LW_BOX),
                   **kw)


def axes_honesty_note(ax, s, x=1.0, y=1.0, ha="right", va="top", size=7.0):
    return honesty_note(ax, x, y, s, ha=ha, va=va, size=size, transform=ax.transAxes)


# ---------------------------------------------------------------------------
# Audit and save
# ---------------------------------------------------------------------------
def _texts(fig):
    out = list(fig.texts)
    for ax in fig.axes:
        out += list(ax.texts)
        if ax.axison:
            out += list(ax.get_xticklabels()) + list(ax.get_yticklabels())
            out += [ax.xaxis.label, ax.yaxis.label, ax.title, ax._left_title, ax._right_title]
            out += [ax.xaxis.get_offset_text(), ax.yaxis.get_offset_text()]
        leg = ax.get_legend()
        if leg is not None:
            out += list(leg.get_texts())
    seen, uniq = set(), []
    for t in out:
        if id(t) in seen:
            continue
        seen.add(id(t))
        if t.get_visible() and t.get_text().strip():
            uniq.append(t)
    return uniq


def audit_layout(fig, allow_overlap=(), dpi=300, allow_marker=()):
    """Problems with the text of `fig` (list of strings); empty means clean.

    Text extents are measured at the PNG resolution (300 dpi): at the 150 dpi
    screen default, glyph hinting widens long 7 pt strings by up to 2 %, which
    neither the vector PDF nor the 300 dpi PNG shows. Besides text against
    text, every text box is tested against the square extent of every drawn
    plot marker (`allow_marker` lists texts that may sit on a marker)."""
    dpi0 = fig.dpi
    fig.set_dpi(dpi)
    try:
        return _audit(fig, allow_overlap, allow_marker)
    finally:
        fig.set_dpi(dpi0)


def _marker_boxes(fig, s):
    """Square extents (pt) of every drawn marker: half side (ms + mew) / 2."""
    out = []
    for ax in fig.axes:
        win = ax.bbox
        for ln in ax.get_lines():
            if not ln.get_visible() or ln.get_marker() in (None, "None", "none", "", " "):
                continue
            h = 0.5 * (ln.get_markersize() + ln.get_markeredgewidth())
            for px, py in ln.get_transform().transform(ln.get_xydata()):
                if ln.get_clip_on() and not (win.x0 - 0.5 <= px <= win.x1 + 0.5
                                             and win.y0 - 0.5 <= py <= win.y1 + 0.5):
                    continue
                out.append((px * s - h, py * s - h, px * s + h, py * s + h))
    return out


def _audit(fig, allow_overlap, allow_marker=()):
    from matplotlib.colors import to_hex
    from matplotlib.text import Text
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    s = 72.0 / fig.dpi
    W, H = fig.bbox.width * s, fig.bbox.height * s
    probs, boxes, glyphs = [], [], []
    for t in _texts(fig):
        txt = t.get_text().replace("\n", " | ")
        if t.get_fontsize() < MIN_TEXT_PT - 1e-6:
            probs.append("small text %.2f pt: %r" % (t.get_fontsize(), txt))
        col = to_hex(t.get_color()).upper()
        if col not in TEXT_INKS:
            probs.append("text colour %s fails the text-ink rule: %r" % (col, txt))
        bb = t.get_window_extent(r)          # an annotation's box includes its leader
        gb = Text.get_window_extent(t, r)    # the glyphs alone, for the marker test
        patch = t.get_bbox_patch()
        if patch is not None:
            bb = gb = patch.get_window_extent(r)
        x0, y0, x1, y1 = bb.x0 * s, bb.y0 * s, bb.x1 * s, bb.y1 * s
        if x0 < -0.25 or y0 < -0.25 or x1 > W + 0.25 or y1 > H + 0.25:
            probs.append("text outside canvas (%.1f, %.1f, %.1f, %.1f): %r"
                         % (x0, y0, x1, y1, txt))
        boxes.append((txt, x0, y0, x1, y1))
        glyphs.append((txt, gb.x0 * s, gb.y0 * s, gb.x1 * s, gb.y1 * s))
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            ix = min(a[3], b[3]) - max(a[1], b[1])
            iy = min(a[4], b[4]) - max(a[2], b[2])
            if ix > 0.3 and iy > 0.3:
                pair = (a[0], b[0])
                if pair in allow_overlap or pair[::-1] in allow_overlap:
                    continue
                probs.append("overlap %.1fx%.1f pt: %r <> %r" % (ix, iy, a[0], b[0]))
    marks = _marker_boxes(fig, s)
    for txt, x0, y0, x1, y1 in glyphs:
        if txt in allow_marker:
            continue
        for a0, b0, a1, b1 in marks:
            ix, iy = min(x1, a1) - max(x0, a0), min(y1, b1) - max(y0, b0)
            if ix > 0.3 and iy > 0.3:
                probs.append("text on a marker at (%.1f, %.1f) pt, %.1fx%.1f: %r"
                             % (0.5 * (a0 + a1), 0.5 * (b0 + b1), ix, iy, txt))
    return probs


def finish(build, stem, allow_overlap=(), allow_marker=()):
    """Build, audit and save one figure; exit non-zero on any style problem."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        setup()
        fig = build()
        probs = audit_layout(fig, allow_overlap, allow_marker=allow_marker)
        paths = tk.save_tk_fig(fig, FIG_DIR / stem)
        size = fig.get_size_inches()
        plt.close(fig)
    bad = []
    for w in caught:
        msg = "%s: %s" % (w.category.__name__, w.message)
        print("warning:", msg)
        if issubclass(w.category, tk.TkStyleWarning) or "Glyph" in str(w.message) \
                or "missing from" in str(w.message):
            bad.append(msg)
    for p in probs:
        print("layout:", p)
    for p in paths:
        print("wrote %s (%d B)" % (os.path.relpath(p, FIG_DIR), os.path.getsize(p)))
    print("size %.3f x %.3f in; style warnings %d; layout problems %d"
          % (size[0], size[1], len(bad), len(probs)))
    if bad or probs:
        sys.exit(1)
