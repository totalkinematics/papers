"""Shared setup for the P14 figure scripts (dog1 causal control).

Every figure script in this folder imports this module first. It

* puts the series design system (``papers/_design_system``) on ``sys.path``
  and applies the house style from ``tk_plot_style``;
* turns every ``TkStyleWarning`` into an error, so a figure that departs from
  the house style cannot be saved;
* provides the small drawing kit the schematic figures share (rounded boxes,
  orthogonal connectors with rounded corners, arrowheads, sequence glyphs),
  all in a points coordinate system so line weights, radii and type sizes are
  exact;
* checks numbers against the drafted manuscript (``sections/*.tex``) and
  writes provenance sidecars with relative paths only.

Nothing here hardcodes an absolute path: locations are derived from this file.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import warnings
from pathlib import Path

FIG_DIR = Path(__file__).resolve().parent
PAPER_DIR = FIG_DIR.parent
DATA_DIR = FIG_DIR / "data"
SECTIONS_DIR = PAPER_DIR / "sections"
DESIGN_DIR = Path(__file__).resolve().parents[3] / "_design_system"

if str(DESIGN_DIR) not in sys.path:
    sys.path.insert(0, str(DESIGN_DIR))

import tk_plot_style as tk  # noqa: E402

warnings.simplefilter("error", tk.TkStyleWarning)

PIN = "3b88c5e"
PIN_FULL = "3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a"
REPO = "dog1"

C = dict(tk.TK_PALETTE)
INK, SLATEDEEP, SLATE = C["ink"], C["slatedeep"], C["slate"]
HAIR, GRID, TINT, PAPER = C["hair"], C["grid"], C["tint"], C["paper"]

# The three sequence spaces keep one encoding across fig01, fig04, fig06 and
# fig11, as the captions state: client seq c (blue, solid), 8-bit wire seq u
# (orange, dashed) and microcontroller applied / acknowledged seq (sky blue,
# dash-dot). Text is never set in these hues; they colour strokes and fills.
SEQ = {
    "client": {"color": C["cobalt"], "dashes": (), "glyph": "c"},
    "wire": {"color": C["amber"], "dashes": (4.0, 2.0), "glyph": "u"},
    "applied": {"color": C["sky"], "dashes": (4.0, 1.6, 1.2, 1.6), "glyph": "a"},
}

FS = dict(tk.FONT_SIZES_PT)  # label 8, tick 7, legend 7, panel 8
LW = dict(tk.LINE_WIDTHS_PT)


def _inter_dir():
    """A font folder holding the static Inter TrueType files, or None.

    tk_plot_style documents TK_FONT_DIR for machines whose matplotlib font cache
    predates the Inter install; this looks in the usual font folders for it."""
    import os

    if os.environ.get("TK_FONT_DIR"):
        return os.environ["TK_FONT_DIR"]
    home = Path.home()
    for d in (home / "Library" / "Fonts", Path("/Library/Fonts"), home / ".local" / "share" / "fonts",
              home / ".fonts", Path("/usr/share/fonts/truetype/inter")):
        if (d / "Inter-Regular.ttf").is_file():
            return str(d)
    return None


def setup():
    """Apply the house style once (Inter required) and return the tk_plot_style module."""
    family = tk.apply_tk_style(font_dir=_inter_dir(), strict=True)
    import matplotlib as mpl

    if (family != "Inter" or mpl.rcParams["font.sans-serif"][0] != "Inter"
            or mpl.rcParams["pdf.fonttype"] != 42):
        raise SystemExit("house font not active: %s / fonttype %s"
                         % (family, mpl.rcParams["pdf.fonttype"]))
    return tk


# ---------------------------------------------------------------------------
# Manuscript checks
# ---------------------------------------------------------------------------
def tex_text() -> str:
    """All drafted sections plus main.tex concatenated (for number checks)."""
    files = [PAPER_DIR / "main.tex"] + sorted(SECTIONS_DIR.glob("*.tex"))
    return "\n".join(p.read_text(encoding="utf-8") for p in files if p.is_file())


def require_in_tex(*needles: str) -> None:
    """Fail loudly unless every needle appears verbatim in main.tex or sections/*.tex."""
    text = tex_text()
    missing = [n for n in needles if n not in text]
    if missing:
        raise SystemExit("not in sections/*.tex: %s" % "; ".join(repr(m) for m in missing))


def caption_of(stem: str) -> str:
    """The caption of the figure environment or \\tkteaser that includes figures/<stem>.(pdf|png)."""
    text = tex_text()
    needle = None
    for cand in ("figures/%s.pdf" % stem, "figures/plates/%s.png" % stem, "figures/%s.png" % stem):
        if cand in text:
            needle = cand
            break
    if needle is None:
        raise SystemExit("figures/%s.(pdf|png) is not included by main.tex or sections/*.tex" % stem)
    i = text.find(needle)
    # Handle \tkteaser[label]{figures/<stem>.pdf}{width}{caption}
    line_start = text.rfind("\n", 0, i) + 1
    if "\\tkteaser" in text[line_start:i]:
        pos = text.find("}", i) + 1
        # Skip the width argument {...}
        pos = text.find("{", pos)
        depth = 1
        pos += 1
        while depth and pos < len(text):
            depth += {"{": 1, "}": -1}.get(text[pos], 0)
            pos += 1
        # Now read the caption argument {...}
        j = text.find("{", pos)
        if j < 0:
            raise SystemExit("no caption in \\tkteaser for %s" % needle)
        k, depth = j + 1, 1
        while depth and k < len(text):
            depth += {"{": 1, "}": -1}.get(text[k], 0)
            k += 1
        return text[j + 1: k - 1]
    j = text.find("\\caption{", i)
    if j < 0:
        raise SystemExit("no caption after %s" % needle)
    k, depth = j + len("\\caption{"), 1
    while depth and k < len(text):
        depth += {"{": 1, "}": -1}.get(text[k], 0)
        k += 1
    return text[j + len("\\caption{"): k - 1]


# ---------------------------------------------------------------------------
# Files, hashes, sidecars
# ---------------------------------------------------------------------------
# Absolute home-directory prefixes (macOS and Linux) that must never reach a
# sidecar, PDF or PNG. Kept as a pattern so no such path is spelled out here.
HOME_PATH_RE = re.compile(r"/(?:Users|home)/")
HOME_PATH_RE_BYTES = re.compile(HOME_PATH_RE.pattern.encode("ascii"))


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path) -> str:
    """Path relative to the paper folder (sidecars never carry absolute paths)."""
    p = Path(path).resolve()
    try:
        return p.relative_to(PAPER_DIR).as_posix()
    except ValueError:
        return p.name


def write_json(path, payload) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=False, ensure_ascii=False) + "\n"
    if HOME_PATH_RE.search(text):
        raise SystemExit("absolute home path in %s" % path.name)
    path.write_text(text, encoding="utf-8")
    return path


def audit_text(fig, allow_overlap=(), min_size=7.0):
    """House-style checks on every visible string, run before saving.

    * colour is a house text token (ink, slatedeep, slate, cobalt, amberdeep);
    * size is at least 7 pt (glyph letters set inside a ring carry gid
      "glyph" and may be 6.5 pt);
    * the face is Inter;
    * the string lies inside the canvas;
    * no two strings overlap (pairs named in allow_overlap by text are exempt).
    Returns the number of strings checked."""
    import matplotlib.colors as mcolors
    from matplotlib.text import Text

    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    k = 72.0 / fig.dpi
    W, H = fig.bbox.width, fig.bbox.height
    tokens = {mcolors.to_hex(c).lower() for c in (INK, SLATEDEEP, SLATE, C["cobalt"], C["amberdeep"])}
    boxes, problems = [], []
    for t in fig.findobj(Text):
        s = t.get_text()
        if not t.get_visible() or not s.strip():
            continue
        if t.axes is not None and not t.axes.get_visible():
            continue
        name = s.replace("\n", " ")[:40]
        col = mcolors.to_hex(t.get_color()).lower()
        if col not in tokens:
            problems.append("colour %s: %r" % (col, name))
        size = t.get_fontsize()
        floor = 6.5 if t.get_gid() == "glyph" else min_size
        if size < floor - 1e-6:
            problems.append("%.1f pt: %r" % (size, name))
        if "Inter" not in t.get_fontname():
            problems.append("font %s: %r" % (t.get_fontname(), name))
        bb = t.get_window_extent(renderer=rend)
        if bb.x0 < -0.5 or bb.y0 < -0.5 or bb.x1 > W + 0.5 or bb.y1 > H + 0.5:
            problems.append("outside the canvas: %r" % name)
        boxes.append((bb, s, name))
    shrink = 0.6 / k  # 0.6 pt of tolerance on each side
    allow = {frozenset(p) for p in allow_overlap}
    for i in range(len(boxes)):
        a, sa, na = boxes[i]
        for j in range(i + 1, len(boxes)):
            b, sb, nb = boxes[j]
            if frozenset((sa, sb)) in allow:
                continue
            if (min(a.x1, b.x1) - max(a.x0, b.x0) > 2 * shrink
                    and min(a.y1, b.y1) - max(a.y0, b.y0) > 2 * shrink):
                problems.append("overlap: %r / %r" % (na, nb))
    if problems:
        raise SystemExit("text audit failed:\n  " + "\n  ".join(problems))
    return len(boxes)


def save(fig, stem: str, sidecar: dict | None = None, dpi: int = 300, allow_overlap=()):
    """Save <stem>.pdf and <stem>.png (RGB on white, 300 dpi unless the hero
    plate asks for 600) through the house saver, then verify size, dpi and
    colour mode of the PNG."""
    from PIL import Image

    if dpi < 300:
        raise SystemExit("PNG resolution below 300 dpi")
    n_text = audit_text(fig, allow_overlap)
    paths = tk.save_tk_fig(fig, FIG_DIR / stem, dpi=dpi)
    w_in, h_in = fig.get_size_inches()
    with Image.open(FIG_DIR / ("%s.png" % stem)) as im:
        got = im.info.get("dpi", (0, 0))
        px = im.size
        if im.mode != "RGB" or round(got[0]) != dpi:
            raise SystemExit("%s.png is %s at %s dpi" % (stem, im.mode, got))
        if abs(px[0] - round(w_in * dpi)) > 1 or abs(px[1] - round(h_in * dpi)) > 1:
            raise SystemExit("%s.png is %s px, not %.3f x %.3f in at %d dpi"
                             % (stem, px, w_in, h_in, dpi))
    meta = {
        "figure": stem,
        "width_in": round(float(w_in), 4),
        "height_in": round(float(h_in), 4),
        "png_px": list(px),
        "png_dpi": dpi,
        "text_audit": "%d strings: house colours, >= 7 pt, Inter, inside canvas, no overlaps" % n_text,
        "pin": PIN_FULL,
        "repo": REPO,
        "script": rel(Path(sys.argv[0]).resolve()),
    }
    if sidecar:
        meta.update(sidecar)
    write_json(FIG_DIR / ("%s.provenance.json" % stem), meta)
    return paths


# ---------------------------------------------------------------------------
# Schematic kit (coordinates in points)
# ---------------------------------------------------------------------------
def points_axes(fig, rect=(0.0, 0.0, 1.0, 1.0)):
    """An invisible axes whose data units are points of the figure at final size.

    rect is in figure fractions. Returns (ax, width_pt, height_pt)."""
    w_in, h_in = fig.get_size_inches()
    ax = fig.add_axes(rect)
    w_pt = rect[2] * w_in * 72.0
    h_pt = rect[3] * h_in * 72.0
    ax.set_xlim(0.0, w_pt)
    ax.set_ylim(0.0, h_pt)
    ax.set_axis_off()
    ax.set_aspect("equal", adjustable="box")
    return ax, w_pt, h_pt


def schematic_figure(width: str, height_in: float):
    """A house-width figure with one full-bleed points axes (no layout engine)."""
    fig, ax0 = tk.tk_figure(width, height=height_in)
    fig.set_layout_engine("none")
    ax0.remove()
    ax, w_pt, h_pt = points_axes(fig)
    return fig, ax, w_pt, h_pt


_RENDERER = {}


def text_size_pt(fig, s: str, size: float = 7.0, weight: str = "normal", style: str = "normal"):
    """Width and height in points of a one-line string as set in the house font."""
    from matplotlib.text import Text

    key = id(fig)
    if key not in _RENDERER:
        _RENDERER[key] = fig.canvas.get_renderer()
    t = Text(0, 0, s, fontsize=size, fontweight=weight, fontstyle=style, figure=fig)
    bb = t.get_window_extent(renderer=_RENDERER[key])
    k = 72.0 / fig.dpi
    return bb.width * k, bb.height * k


_ADV = {}


def text_advance_pt(s: str, size: float = 7.0, weight: str = "normal", style: str = "normal") -> float:
    """How far the pen moves, in points, after setting a one-line string in the
    house font: unhinted outline metrics (as the PDF sets them), side bearings
    and kerning included. Use it to set runs of different inks or styles back
    to back with the spacing one string would have; `text_size_pt` takes its
    extents from a hinted 150 dpi raster and can run about half a point long."""
    key = (s, size, weight, style)
    if key not in _ADV:
        from matplotlib.font_manager import FontProperties
        from matplotlib.path import Path as MPath
        from matplotlib.textpath import TextPath

        fp = FontProperties(size=size, weight=weight, style=style)

        def ink_right(t):
            p = TextPath((0, 0), t, size=size, prop=fp)
            v = p.vertices if p.codes is None else p.vertices[p.codes != MPath.CLOSEPOLY]
            return float(v[:, 0].max())

        # A trailing bar marks where the pen stops; its own extent cancels out.
        _ADV[key] = ink_right(s + "|") - ink_right("|")
    return _ADV[key]


def label(ax, x, y, s, size=7.0, color=INK, ha="center", va="center", weight="normal",
          style="normal", z=6, **kw):
    if color not in (INK, SLATEDEEP, SLATE, C["cobalt"], C["amberdeep"]):
        raise ValueError("text colour %s is not a house text token" % color)
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, fontweight=weight,
                   fontstyle=style, zorder=z, **kw)


def rbox(ax, x, y, w, h, r=4.0, lw=0.5, ec=INK, fc=PAPER, ls="-", z=2, hatch=None):
    """Rounded rectangle, lower-left corner at (x, y), radius r points."""
    from matplotlib.patches import FancyBboxPatch

    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=%g" % r,
                       linewidth=lw, edgecolor=ec, facecolor=fc, linestyle=ls,
                       zorder=z, hatch=hatch, joinstyle="round", capstyle="butt")
    ax.add_patch(p)
    return p


def sbox(ax, x, y, w, h, lw=0.5, ec=INK, fc=PAPER, ls="-", z=2, hatch=None):
    """Square-cornered rectangle (byte cells, table rules)."""
    from matplotlib.patches import Rectangle

    p = Rectangle((x, y), w, h, linewidth=lw, edgecolor=ec, facecolor=fc, linestyle=ls,
                  zorder=z, hatch=hatch, joinstyle="miter")
    ax.add_patch(p)
    return p


def _corner_path(pts, radius):
    """Path through pts with circular-ish (quadratic) fillets of `radius` at bends."""
    from matplotlib.path import Path as MPath

    pts = [tuple(map(float, p)) for p in pts]
    verts, codes = [pts[0]], [MPath.MOVETO]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        d0 = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        d1 = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        r = min(radius, d0 / 2.0, d1 / 2.0)
        if r <= 0.01 or d0 == 0 or d1 == 0:
            verts.append(p1)
            codes.append(MPath.LINETO)
            continue
        a = (p1[0] - (p1[0] - p0[0]) / d0 * r, p1[1] - (p1[1] - p0[1]) / d0 * r)
        b = (p1[0] + (p2[0] - p1[0]) / d1 * r, p1[1] + (p2[1] - p1[1]) / d1 * r)
        verts += [a, p1, b]
        codes += [MPath.LINETO, MPath.CURVE3, MPath.CURVE3]
    verts.append(pts[-1])
    codes.append(MPath.LINETO)
    return MPath(verts, codes)


def arrowhead(ax, tip, direction, color=INK, length=4.2, half_width=1.7, z=4):
    """Filled triangular arrowhead with its tip at `tip`, pointing along direction."""
    from matplotlib.patches import Polygon

    dx, dy = direction
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n, dy / n
    bx, by = tip[0] - ux * length, tip[1] - uy * length
    poly = [(tip[0], tip[1]), (bx - uy * half_width, by + ux * half_width),
            (bx + uy * half_width, by - ux * half_width)]
    p = Polygon(poly, closed=True, facecolor=color, edgecolor=color, linewidth=0.3,
                zorder=z, joinstyle="miter")
    ax.add_patch(p)
    return p


def connector(ax, pts, color=INK, lw=0.5, dashes=(), radius=3.0, head_end=True,
              head_start=False, z=3, head_len=4.2, head_hw=1.7):
    """Orthogonal (or any) polyline with rounded bends and optional arrowheads.

    The stroke stops at the base of each arrowhead so it never pokes through."""
    from matplotlib.patches import PathPatch

    pts = [tuple(map(float, p)) for p in pts]
    if len(pts) < 2:
        raise ValueError("a connector needs two points")
    draw = list(pts)
    if head_end:
        (x0, y0), (x1, y1) = draw[-2], draw[-1]
        d = math.hypot(x1 - x0, y1 - y0)
        draw[-1] = (x1 - (x1 - x0) / d * head_len * 0.85, y1 - (y1 - y0) / d * head_len * 0.85)
    if head_start:
        (x0, y0), (x1, y1) = draw[1], draw[0]
        d = math.hypot(x1 - x0, y1 - y0)
        draw[0] = (x1 - (x1 - x0) / d * head_len * 0.85, y1 - (y1 - y0) / d * head_len * 0.85)
    path = _corner_path(draw, radius)
    ls = "-" if not dashes else (0, tuple(dashes))
    patch = PathPatch(path, facecolor="none", edgecolor=color, linewidth=lw, linestyle=ls,
                      zorder=z, capstyle="butt", joinstyle="round")
    ax.add_patch(patch)
    if head_end:
        arrowhead(ax, pts[-1], (pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]), color,
                  head_len, head_hw, z + 0.1)
    if head_start:
        arrowhead(ax, pts[0], (pts[0][0] - pts[1][0], pts[0][1] - pts[1][1]), color,
                  head_len, head_hw, z + 0.1)
    return patch


def seq_glyph(ax, x, y, space: str, r=4.6, lw=0.9, size=6.5, z=7):
    """Sequence-space glyph: a ring in the space's hue and dash, ink italic letter."""
    from matplotlib.patches import Circle

    s = SEQ[space]
    ls = "-" if not s["dashes"] else (0, (2.2, 1.1) if space == "wire" else (2.2, 0.9, 0.7, 0.9))
    ax.add_patch(Circle((x, y), r, facecolor=PAPER, edgecolor=s["color"], linewidth=lw,
                        linestyle=ls, zorder=z))
    label(ax, x, y + 0.2, s["glyph"], size=size, style="italic", z=z + 0.1)


def circled(ax, x, y, n, r=4.4, size=6.0, z=8, ec=INK, fc=PAPER):
    """Circled marker number (statechart and sequence anchors)."""
    from matplotlib.patches import Circle

    ax.add_patch(Circle((x, y), r, facecolor=fc, edgecolor=ec, linewidth=0.5, zorder=z))
    label(ax, x, y + 0.1, str(n), size=size, weight="bold", z=z + 0.1)


def hollow_triangle(ax, x, y, size=5.6, color=None, lw=0.9, z=8):
    """Hollow upward triangle (open-defect marker, reddish purple)."""
    from matplotlib.patches import RegularPolygon

    color = color or C["mauve"]
    ax.add_patch(RegularPolygon((x, y), 3, radius=size / 1.6, orientation=0.0,
                                facecolor=PAPER, edgecolor=color, linewidth=lw, zorder=z))


def check_no_home_paths(*paths) -> None:
    for p in paths:
        data = Path(p).read_bytes()
        if HOME_PATH_RE_BYTES.search(data):
            raise SystemExit("absolute home path leaked into %s" % Path(p).name)


def fmt_int(n: int) -> str:
    """Thousands with a comma from four digits, matching the manuscript siunitx setup."""
    s = "%d" % n
    if len(s) < 4:
        return s
    return re.sub(r"(\d)(?=(\d{3})+$)", r"\1,", s)
