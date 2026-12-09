"""Shared helpers for the P06 figure scripts.

Every figure in this folder is drawn with the Total Kinematics house style
(`_design_system/tk_plot_style.py`), imported through a path relative to this
file. Diagrams are laid out on an inch canvas: one axes covering the whole
figure with data units equal to inches, so positions are in inches and type
sizes in points (1 pt = 1/72 in).

Before saving, `save()` audits the figure:
  * every text colour is ink (#15171C) or slatedeep (#3A4150);
  * every text size is 7 pt or more;
  * no two text boxes overlap and no text leaves the canvas;
  * no text contains a workstation path.
Problems are raised as P06FigureError so gen_figures.py fails loudly.
"""

import os
import sys
import warnings

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "..", "_design_system"))
if DESIGN_DIR not in sys.path:
    sys.path.insert(0, DESIGN_DIR)


def _inter_dir():
    """Folder holding the Inter .ttf files, for TK_FONT_DIR (no literal paths)."""
    home = os.path.expanduser("~")
    candidates = (
        os.path.join(home, "Library", "Fonts"),
        os.path.join(os.sep, "Library", "Fonts"),
        os.path.join(home, ".fonts"),
        os.path.join(home, ".local", "share", "fonts"),
        os.path.join(os.sep, "usr", "share", "fonts", "truetype", "inter"),
    )
    for folder in candidates:
        if os.path.isfile(os.path.join(folder, "Inter-Regular.ttf")):
            return folder
    return None


if not os.environ.get("TK_FONT_DIR"):
    _found = _inter_dir()
    if _found:
        os.environ["TK_FONT_DIR"] = _found

import matplotlib  # noqa: E402

matplotlib.use("Agg")

import tk_plot_style as tk  # noqa: E402

FAMILY = tk.apply_tk_style()

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import to_hex, to_rgb  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle  # noqa: E402
from matplotlib.text import Text  # noqa: E402

P = tk.TK_PALETTE
INK = P["ink"]
SLATEDEEP = P["slatedeep"]
SLATE = P["slate"]
HAIR = P["hair"]
GRID = P["grid"]
TINT = P["tint"]
PAPER = P["paper"]
COBALT = P["cobalt"]
AMBER = P["amber"]
AMBERDEEP = P["amberdeep"]
VERMILION = P["vermilion"]
GREEN = P["green"]
SKY = P["sky"]
MAUVE = P["mauve"]

GHOST = HAIR                      # design plan "Grey 2": older code, timeout bars
LW_DATA = tk.LINE_WIDTHS_PT["data"]
LW_AXIS = tk.LINE_WIDTHS_PT["axis"]
LW_LEADER = tk.LINE_WIDTHS_PT["leader"]
LW_BOX = 0.5                      # design plan 1.4: square corners, 0.5 pt ink
FS_LABEL = 8.0
FS_TICK = 7.0
FS_SMALL = 7.0                    # house minimum for figure text

TEXT_OK = {INK.upper(), SLATEDEEP.upper()}


class P06FigureError(RuntimeError):
    """A figure broke a house rule caught by the pre-save audit."""


def dash(name):
    """Matplotlib linestyle for a tk cycle colour name."""
    return tk.linestyle_for(name)


def blend(colour, alpha):
    """Opaque mix of `colour` over white (alpha 0..1), as a hex string."""
    r, g, b = to_rgb(colour)
    return to_hex((1 - alpha + alpha * r, 1 - alpha + alpha * g, 1 - alpha + alpha * b)).upper()


T12 = {k: blend(v, 0.12) for k, v in P.items()}   # 12 % tints (bands, bars)
T45 = {k: blend(v, 0.45) for k, v in P.items()}   # 45 % tints (secondary fills)


# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------
def canvas(width="wide", height=3.66):
    """Figure at a house width with one full-bleed axes in inch units."""
    fig, ax = tk.tk_figure(width, height=height, layout="none")
    ax.set_position([0.0, 0.0, 1.0, 1.0])
    w = fig.get_size_inches()[0]
    ax.set_xlim(0.0, w)
    ax.set_ylim(0.0, height)
    ax.set_axis_off()
    ax.grid(False)
    return fig, ax


def axes_in(fig, x, y, w, h, **kw):
    """Axes placed in inches from the lower-left corner of the figure."""
    fw, fh = fig.get_size_inches()
    return fig.add_axes([x / fw, y / fh, w / fw, h / fh], **kw)


def inset_canvas(fig, x, y, w, h):
    """Inch-unit axes (no frame) covering a sub-rectangle of the figure."""
    ax = axes_in(fig, x, y, w, h)
    ax.set_xlim(0.0, w)
    ax.set_ylim(0.0, h)
    ax.set_axis_off()
    ax.grid(False)
    return ax


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------
def txt(ax, x, y, s, size=FS_SMALL, color=INK, ha="left", va="baseline",
        weight="normal", style="normal", z=6, **kw):
    """Figure text; only ink or slatedeep, never below 7 pt."""
    if to_hex(color).upper() not in TEXT_OK:
        raise P06FigureError("text colour %s is not ink/slatedeep: %r" % (color, s))
    if size < FS_SMALL - 1e-6:
        raise P06FigureError("text below 7 pt: %r" % s)
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va,
                   fontweight=weight, fontstyle=style, zorder=z, **kw)


def mono(ax, x, y, s, size=FS_SMALL, color=INK, **kw):
    """Code identifiers stay in Inter (the house figure face), set upright."""
    return txt(ax, x, y, s, size=size, color=color, **kw)


def text_width(ax, s, size=FS_SMALL, weight="normal", style="normal"):
    """Rendered width of `s` in inches (for laying out runs on inch canvases)."""
    fig = ax.figure
    r = fig.canvas.get_renderer()
    t = ax.text(0.0, 0.0, s, fontsize=size, fontweight=weight, fontstyle=style)
    w = t.get_window_extent(r).width / fig.dpi
    t.remove()
    return w


def wrap_lines(ax, s, max_w, size=FS_SMALL, weight="normal", style="normal"):
    """Greedy word wrap of `s` into lines no wider than `max_w` inches."""
    out, cur = [], ""
    for word in s.split():
        trial = word if not cur else cur + " " + word
        if cur and text_width(ax, trial, size=size, weight=weight, style=style) > max_w:
            out.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        out.append(cur)
    return out


def para(ax, x, y, s, max_w, pitch=0.118, size=FS_SMALL, color=INK, weight="normal",
         style="normal", ha="left", z=6):
    """Wrapped paragraph; first baseline at y, later lines `pitch` inches lower.

    Returns the baseline y of the last line.
    """
    lines = wrap_lines(ax, s, max_w, size=size, weight=weight, style=style)
    for k, ln in enumerate(lines):
        txt(ax, x, y - k * pitch, ln, size=size, color=color, weight=weight, style=style,
            ha=ha, va="baseline", z=z)
    return y - (len(lines) - 1) * pitch


def runs(ax, x, y, parts, gap=0.045, va="baseline", z=6):
    """Text runs on one baseline of an inch canvas; returns the x where the last run ends.

    `parts` is a sequence of (text, options) with options for `txt` (size, color,
    weight, style). Runs are separated by `gap` inches.
    """
    for k, (s, opt) in enumerate(parts):
        opt = dict(opt)
        size = opt.pop("size", FS_SMALL)
        weight = opt.get("weight", "normal")
        style = opt.get("style", "normal")
        txt(ax, x, y, s, size=size, va=va, z=z, **opt)
        x += text_width(ax, s, size=size, weight=weight, style=style)
        if k < len(parts) - 1:
            x += gap
    return x


def rich_para(ax, x, y, parts, max_w, pitch=0.118, z=6):
    """Wrapped paragraph of styled runs (a bold lead-in, say); returns the last baseline y.

    `parts` is a sequence of (text, options) as for `runs`. Words are wrapped greedily
    by measured width, and consecutive words of one style on a line are set as one text.
    """
    def opts(o):
        return (o.get("size", FS_SMALL), o.get("weight", "normal"), o.get("style", "normal"),
                to_hex(o.get("color", INK)).upper())

    def width(s, o):
        size, weight, style, _ = opts(o)
        return text_width(ax, s, size=size, weight=weight, style=style)

    def space(o):
        return width("x x", o) - width("xx", o)

    lines, cur, cur_w = [], [], 0.0
    for s, o in parts:
        for word in s.split():
            ww = width(word, o)
            add = ww if not cur else space(o) + ww
            if cur and cur_w + add > max_w:
                lines.append(cur)
                cur, cur_w, add = [], 0.0, ww
            cur.append((word, o))
            cur_w += add
    if cur:
        lines.append(cur)
    for k, ln in enumerate(lines):
        groups = []
        for word, o in ln:
            if groups and opts(groups[-1][1]) == opts(o):
                groups[-1][0].append(word)
            else:
                groups.append(([word], o))
        xx, yy = x, y - k * pitch
        for j, (ws, o) in enumerate(groups):
            s = " ".join(ws)
            size, weight, style, color = opts(o)
            txt(ax, xx, yy, s, size=size, color=color, weight=weight, style=style,
                va="baseline", z=z)
            xx += width(s, o)
            if j < len(groups) - 1:
                xx += space(groups[j + 1][1])
    return y - (len(lines) - 1) * pitch


# ---------------------------------------------------------------------------
# Shapes
# ---------------------------------------------------------------------------
def rect(ax, x, y, w, h, fc="none", ec=INK, lw=LW_BOX, ls="-", z=2, rounding=0.0):
    if rounding > 0:
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=%g" % rounding,
                           facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls,
                           zorder=z, joinstyle="round")
    else:
        p = Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw,
                      linestyle=ls, zorder=z, joinstyle="miter")
    ax.add_patch(p)
    return p


def double_rect(ax, x, y, w, h, ec=VERMILION, fc="none", lw=LW_BOX, gap_pt=1.0, z=2):
    """Blocking latch border: two 0.5 pt strokes 1 pt apart (design plan 1.4)."""
    g = (gap_pt + lw) / 72.0
    rect(ax, x, y, w, h, fc=fc, ec=ec, lw=lw, z=z)
    rect(ax, x + g, y + g, w - 2 * g, h - 2 * g, fc="none", ec=ec, lw=lw, z=z + 0.05)


def line(ax, xs, ys, color=INK, lw=LW_AXIS, ls="-", z=3, **kw):
    return ax.plot(xs, ys, color=color, lw=lw, ls=ls, zorder=z,
                   solid_capstyle="butt", dash_capstyle="butt",
                   solid_joinstyle="miter", **kw)[0]


def head(ax, tip, frm, color=INK, length_pt=3.0, width_pt=2.6, z=4):
    """Filled arrowhead with its tip at `tip`, pointing away from `frm`."""
    import math
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n, dy / n
    L, W = length_pt / 72.0, width_pt / 72.0 / 2.0
    bx, by = tip[0] - ux * L, tip[1] - uy * L
    pts = [(tip[0], tip[1]), (bx - uy * W, by + ux * W), (bx + uy * W, by - ux * W)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor="none", zorder=z))


def arrow(ax, pts, color=INK, lw=LW_AXIS, ls="-", z=3, head_pt=3.0, both=False):
    """Orthogonal polyline through `pts` with a 3 pt filled head at the end."""
    import math
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    L = head_pt / 72.0 * 0.85

    def trim(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1.0
        return (b[0] - dx / n * L, b[1] - dy / n * L)

    xs2, ys2 = list(xs), list(ys)
    ex, ey = trim(pts[-2], pts[-1])
    xs2[-1], ys2[-1] = ex, ey
    if both:
        sx, sy = trim(pts[1], pts[0])
        xs2[0], ys2[0] = sx, sy
    line(ax, xs2, ys2, color=color, lw=lw, ls=ls, z=z)
    head(ax, pts[-1], pts[-2], color=color, length_pt=head_pt, width_pt=head_pt * 0.87, z=z + 0.1)
    if both:
        head(ax, pts[0], pts[1], color=color, length_pt=head_pt, width_pt=head_pt * 0.87, z=z + 0.1)


def finding(ax, x, y, ms=5.0, z=7, color=MAUVE):
    """Hollow reddish-purple triangle: open finding, probe or owner decision."""
    ax.plot([x], [y], ls="none", marker="^", ms=ms, mfc=PAPER, mec=color, mew=0.9,
            zorder=z, clip_on=False)


def committed(ax, x, y, color=INK, ms=4.0, z=7):
    """Filled circle: committed repository test."""
    ax.plot([x], [y], ls="none", marker="o", ms=ms, mfc=color, mec=color, mew=0.0,
            zorder=z, clip_on=False)


def gate(ax, x, y, ms=4.2, z=7):
    """Filled ink diamond: reviewer gate."""
    ax.plot([x], [y], ls="none", marker="D", ms=ms, mfc=INK, mec=INK, mew=0.0,
            zorder=z, clip_on=False)


def swatch(ax, x, y, color, w=0.09, h=0.09, z=6, ec="none"):
    """Small square swatch of an outcome hue placed beside ink words."""
    return rect(ax, x, y - h / 2.0, w, h, fc=color, ec=ec, lw=0.0 if ec == "none" else 0.5, z=z)


def bracket_h(ax, x0, x1, y, depth=0.05, color=SLATEDEEP, lw=LW_LEADER, up=True):
    """Horizontal square bracket from x0 to x1 at y, ticks pointing up or down."""
    d = depth if up else -depth
    line(ax, [x0, x0, x1, x1], [y + d, y, y, y + d], color=color, lw=lw)


def bracket_v(ax, x, y0, y1, depth=0.05, color=SLATEDEEP, lw=LW_LEADER, right=True):
    d = depth if right else -depth
    line(ax, [x + d, x, x, x + d], [y0, y0, y1, y1], color=color, lw=lw)


def footer(ax, x, y, s, size=FS_SMALL, ha="left"):
    """Italic slatedeep honesty footer."""
    return txt(ax, x, y, s, size=size, color=SLATEDEEP, style="italic", ha=ha, va="baseline")


# ---------------------------------------------------------------------------
# Audit and save
# ---------------------------------------------------------------------------
def _drawn_texts(fig):
    out = [t for t in fig.texts]
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        out.extend(ax.texts)
        out.append(ax.title)
        out.append(getattr(ax, "_left_title", None))
        out.append(getattr(ax, "_right_title", None))
        if ax.axison:
            for axis in (ax.xaxis, ax.yaxis):
                if not axis.get_visible():
                    continue
                out.append(axis.label)
                try:
                    ticks = axis._update_ticks()
                except Exception:  # pragma: no cover - private API changed
                    ticks = axis.get_major_ticks()
                for tick in ticks:
                    for lab in (tick.label1, tick.label2):
                        if lab.get_visible():
                            out.append(lab)
    return [t for t in out if isinstance(t, Text) and t.get_visible() and t.get_text().strip()]


def audit(fig, name, overlap_px=1.0, allow_pairs=()):
    """Return a list of house-rule problems found in `fig`."""
    problems = []
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    texts = _drawn_texts(fig)
    boxes = []
    for t in texts:
        s = t.get_text()
        col = to_hex(t.get_color()).upper()
        if col not in TEXT_OK:
            problems.append("%s: text %r colour %s" % (name, s, col))
        if t.get_fontsize() < FS_SMALL - 1e-6:
            problems.append("%s: text %r at %.1f pt" % (name, s, t.get_fontsize()))
        for leak in tuple("/" + d + "/" for d in ("Users", "Volumes", "home", "root", "private",
                                                  "tmp", "var", "opt", "mnt")) + ("~" + "/",):
            if leak in s:
                problems.append("%s: path leak in %r" % (name, s))
        bb = t.get_window_extent(renderer)
        if bb.x0 < 0.5 or bb.y0 < 0.5 or bb.x1 > W - 0.5 or bb.y1 > H - 0.5:
            problems.append("%s: text %r leaves the canvas (%.0f,%.0f)-(%.0f,%.0f) of %.0fx%.0f"
                            % (name, s, bb.x0, bb.y0, bb.x1, bb.y1, W, H))
        # Trim the line-box padding a little so stacked lines do not trip it.
        pad = 0.12 * bb.height / max(1, s.count("\n") + 1)
        boxes.append((t, bb.x0, bb.y0 + pad, bb.x1, bb.y1 - pad))
    allowed = {frozenset(p) for p in allow_pairs}
    for i in range(len(boxes)):
        ti, ax0, ay0, ax1, ay1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            tj, bx0, by0, bx1, by1 = boxes[j]
            ox = min(ax1, bx1) - max(ax0, bx0)
            oy = min(ay1, by1) - max(ay0, by0)
            if ox > overlap_px and oy > overlap_px:
                pair = frozenset((ti.get_text(), tj.get_text()))
                if pair in allowed:
                    continue
                problems.append("%s: overlap %r <-> %r (%.1f x %.1f px)"
                                % (name, ti.get_text(), tj.get_text(), ox, oy))
    return problems


def _seg_hits_box(x0, y0, x1, y1, bx0, by0, bx1, by1):
    """Liang-Barsky: does segment (x0,y0)-(x1,y1) touch the open box?"""
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - bx0), (dx, bx1 - x0), (-dy, y0 - by0), (dy, by1 - y0)):
        if abs(p) < 1e-12:
            if q <= 0:
                return False
            continue
        r = q / p
        if p < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return False
    return True


def geometry_clashes(fig, name, clearance_in=0.012, solid_max_in=0.12):
    """Strokes and small solids that cut through or graze text, as problem strings.

    audit() only compares text with text. This compares every drawn text box (line-box
    padding trimmed as in audit(), then grown by `clearance_in`) with
      * every segment of every visible Line2D (edges, rules, leaders),
      * every marker of every Line2D (finding triangles, junction dots),
      * every visible patch border (boxes, swatches), and
      * every small filled patch without a border (arrowheads), as a solid box.
    Large borderless fills (tints) are skipped: text is meant to sit on them.
    """
    import numpy as np
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    grow = clearance_in * fig.dpi
    texts = []
    for t in _drawn_texts(fig):
        s = t.get_text()
        bb = t.get_window_extent(r)
        pad = 0.12 * bb.height / max(1, s.count("\n") + 1)
        texts.append((s, bb.x0 - grow, bb.y0 + pad - grow, bb.x1 + grow, bb.y1 - pad + grow))
    segs, solids = [], []
    for ax in fig.axes:
        for ln in ax.lines:
            if not ln.get_visible():
                continue
            xy = ln.get_transform().transform(
                np.column_stack([np.asarray(ln.get_xdata(), float),
                                 np.asarray(ln.get_ydata(), float)]))
            if ln.get_linestyle() not in ("None", "none", "", " ") and ln.get_linewidth() > 0:
                for a, b in zip(xy[:-1], xy[1:]):
                    segs.append(("line", a[0], a[1], b[0], b[1]))
            if ln.get_marker() not in (None, "None", "none", "", " "):
                half = ln.get_markersize() * fig.dpi / 72.0 / 2.0
                for p in xy:
                    solids.append(("marker", p[0] - half, p[1] - half, p[0] + half, p[1] + half))
        for p in ax.patches:
            if not p.get_visible():
                continue
            polys = p.get_path().to_polygons(p.get_transform())
            edge_on = p.get_edgecolor()[3] > 0 and p.get_linewidth() > 0
            face_on = p.get_facecolor()[3] > 0
            for poly in polys:
                if len(poly) < 2:
                    continue
                if edge_on:
                    for a, b in zip(poly[:-1], poly[1:]):
                        segs.append(("border", a[0], a[1], b[0], b[1]))
                elif face_on:
                    x0, y0 = poly.min(axis=0)
                    x1, y1 = poly.max(axis=0)
                    lim = solid_max_in * fig.dpi
                    if (x1 - x0) < lim and (y1 - y0) < lim:
                        solids.append(("solid", x0, y0, x1, y1))
    problems = []
    for s, tx0, ty0, tx1, ty1 in texts:
        for kind, x0, y0, x1, y1 in segs:
            if _seg_hits_box(x0, y0, x1, y1, tx0, ty0, tx1, ty1):
                problems.append("%s: %s (%.2f,%.2f)-(%.2f,%.2f) in touches text %r"
                                % (name, kind, x0 / fig.dpi, y0 / fig.dpi, x1 / fig.dpi,
                                   y1 / fig.dpi, s))
                break
        for kind, x0, y0, x1, y1 in solids:
            if min(x1, tx1) - max(x0, tx0) > 0 and min(y1, ty1) - max(y0, ty0) > 0:
                problems.append("%s: %s at (%.2f,%.2f) in touches text %r"
                                % (name, kind, (x0 + x1) / 2 / fig.dpi, (y0 + y1) / 2 / fig.dpi, s))
                break
    return problems


def save(fig, stem, allow_pairs=(), strict=True, geometry=False, extra_problems=()):
    """Audit, then save <stem>.pdf and <stem>.png (300 dpi) next to this file.

    geometry=True adds geometry_clashes() (strokes against text) to the audit;
    extra_problems carries figure-specific checks (edge crossings, say).
    """
    problems = audit(fig, stem, allow_pairs=allow_pairs)
    if geometry:
        problems += geometry_clashes(fig, stem)
    problems += list(extra_problems)
    if os.environ.get("P06_AUDIT_LAX"):  # iteration aid only; gen_figures.py never sets it
        strict = False
    if problems:
        msg = "\n".join(problems)
        if strict:
            plt.close(fig)
            raise P06FigureError(msg)
        print(msg)
    paths = tk.save_tk_fig(fig, os.path.join(HERE, stem), formats=("pdf", "png"), dpi=300)
    plt.close(fig)
    return paths


def run_main(main):
    """Standalone entry point: escalate house-style warnings to errors."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", tk.TkStyleWarning)
        main()
