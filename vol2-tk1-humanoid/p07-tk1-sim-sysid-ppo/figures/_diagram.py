"""Vector diagram primitives for the Paper 07 schematic figures, in the house style.

Each panel is an axis-free axes whose data units are inches (one unit is one inch of the page in both x and y),
placed by hand on a figure of house width, so boxes, chips and arrows keep their size on the page and nothing is
rescaled by a layout engine. Everything is opaque: fills are TK_PLATE_TONES, strokes and text are TK_PALETTE tokens,
and no artist carries an alpha.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

SOLID = "-"
DASHED = (0, (4.0, 2.0))
DOTTED = (0, (1.2, 1.6))
EDGE_LW = 0.6
BOX_LW = 0.6
TEXT_PT = 7.0


def figure(width: float, height: float):
    """A figure of house width; panels are added with inch_axes (the layout engine has nothing to place)."""
    import matplotlib.pyplot as plt

    C.tk()
    fig = plt.figure(figsize=(width, height))
    fig.set_layout_engine("none")  # the house rc turns constrained layout on; hand-placed panels need none
    return fig


def inch_axes(fig, left: float, bottom: float, width: float, height: float):
    """Axis-free axes at (left, bottom, width, height) inches whose data units are inches."""
    fw, fh = fig.get_size_inches()
    ax = fig.add_axes((left / fw, bottom / fh, width / fw, height / fh))
    ax.set_xlim(0.0, width)
    ax.set_ylim(0.0, height)
    ax.set_axis_off()
    ax.set_in_layout(False)
    ax._p07_canvas = True  # check_layout: a drawing canvas, not a data panel
    return ax


def data_axes(fig, left: float, bottom: float, width: float, height: float):
    """A data panel at (left, bottom, width, height) inches (house spines and ticks from the rc)."""
    fw, fh = fig.get_size_inches()
    ax = fig.add_axes((left / fw, bottom / fh, width / fw, height / fh))
    ax.set_in_layout(False)
    return ax


def panel_letter(fig, left: float, top: float, letter: str):
    """Bold 8 pt panel letter whose baseline box starts at (left, top) inches, as tk_panel_label sets it."""
    fw, fh = fig.get_size_inches()
    return fig.text(left / fw, top / fh, letter, ha="left", va="bottom", fontsize=8.0, fontweight="bold",
                    color=C.palette()["ink"])


def text(ax, x: float, y: float, s: str, ha: str = "center", va: str = "center", color: str = "ink",
         size: float = TEXT_PT, **kw):
    P = C.palette()
    return ax.text(x, y, s, ha=ha, va=va, fontsize=size, color=P.get(color, color), clip_on=False, **kw)


def box(ax, x0: float, y0: float, w: float, h: float, label: str = "", fill: str | None = None,
        edge: str = "slatedeep", ls=SOLID, lw: float = BOX_LW, color: str = "ink", size: float = TEXT_PT,
        hatch: str | None = None, zorder: float = 2.0, **kw):
    """Square-cornered box with lower-left corner (x0, y0) inches and centred label."""
    from matplotlib.patches import Rectangle

    P = C.palette()
    rect = Rectangle((x0, y0), w, h, facecolor=fill or P["paper"], edgecolor=P.get(edge, edge), lw=lw,
                     linestyle=ls, hatch=hatch, zorder=zorder, clip_on=False)
    ax.add_patch(rect)
    if label:
        label_text = text(ax, x0 + w / 2.0, y0 + h / 2.0, label, color=color, size=size, zorder=zorder + 0.5, **kw)
        _register(ax, rect, [label_text])
    return rect


def box_lines(ax, x0: float, y0: float, w: float, h: float, lines, fill: str | None = None, edge: str = "slatedeep",
              ls=SOLID, lw: float = BOX_LW, colors=None, size: float = TEXT_PT, leading: float = 0.118,
              zorder: float = 2.0, weights=None):
    """Box holding several centred lines, each set on its own baseline so mathtext lines sit level with plain ones."""
    rect = box(ax, x0, y0, w, h, "", fill=fill, edge=edge, ls=ls, lw=lw, zorder=zorder)
    cap = size / 72.0 * 0.727  # Inter's cap height: the block is centred on its capitals
    first = y0 + h / 2.0 + (len(lines) - 1) * leading / 2.0 - cap / 2.0
    texts = []
    for k, line_text in enumerate(lines):
        texts.append(text(ax, x0 + w / 2.0, first - k * leading, line_text, va="baseline",
                          color=colors[k] if colors else "ink", size=size, zorder=zorder + 0.5,
                          fontweight=weights[k] if weights else "normal"))
    _register(ax, rect, texts)
    return rect, texts


def _register(ax, rect, texts) -> None:
    """Remember which texts must stay inside which box, for check_layout."""
    fig = ax.figure
    if not hasattr(fig, "_p07_boxes"):
        fig._p07_boxes = []
    fig._p07_boxes.append((rect, list(texts)))


def chip(ax, x: float, y: float, label: str, fill: str, color: str = "ink", w: float = 0.22, h: float = 0.13,
         edge: str = "slatedeep", size: float = TEXT_PT, zorder: float = 4.0):
    """Small square-cornered tag centred on (x, y)."""
    return box(ax, x - w / 2.0, y - h / 2.0, w, h, label, fill=fill, edge=edge, lw=0.4, color=color, size=size,
               zorder=zorder)


def arrow(ax, points, ls=SOLID, color: str = "slatedeep", lw: float = EDGE_LW, head: bool = True,
          zorder: float = 3.0):
    """Polyline through `points` (inches) with an open-triangle head at the last point."""
    from matplotlib.patches import FancyArrowPatch

    P = C.palette()
    stroke = P.get(color, color)
    pts = [tuple(map(float, p)) for p in points]
    if len(pts) > 2:
        xs, ys = zip(*pts[:-1])
        ax.plot(xs, ys, color=stroke, lw=lw, ls=ls, solid_capstyle="butt", dash_capstyle="butt", zorder=zorder,
                clip_on=False)
    start, end = pts[-2], pts[-1]
    patch = FancyArrowPatch(start, end, arrowstyle="-|>" if head else "-", mutation_scale=6.0, lw=lw,
                            linestyle=ls, color=stroke, shrinkA=0.0, shrinkB=0.0, zorder=zorder, clip_on=False,
                            joinstyle="miter", capstyle="butt")
    ax.add_patch(patch)
    return patch


def line(ax, points, ls=SOLID, color: str = "slatedeep", lw: float = EDGE_LW, zorder: float = 3.0, **kw):
    P = C.palette()
    xs, ys = zip(*[tuple(map(float, p)) for p in points])
    return ax.plot(xs, ys, color=P.get(color, color), lw=lw, ls=ls, solid_capstyle="butt", dash_capstyle="butt",
                   zorder=zorder, clip_on=False, **kw)[0]


# ---------------------------------------------------------------------------------------------------------------------
# Layout check: run on the finished figure before it is saved
# ---------------------------------------------------------------------------------------------------------------------
def _drawn_texts(fig):
    """Every text that will be drawn: figure and axes texts, axis labels and the tick labels inside the view."""
    texts = list(fig.texts)
    for ax in fig.axes:
        if not ax.get_visible():
            continue
        texts += list(ax.texts)
        legend = ax.get_legend()
        if legend is not None:
            texts += list(legend.get_texts())
        if ax.axison:
            texts += [ax.xaxis.label, ax.yaxis.label]
            for axis, lim in ((ax.xaxis, ax.get_xlim()), (ax.yaxis, ax.get_ylim())):
                lo, hi = min(lim), max(lim)
                tol = 1.0e-9 * max(1.0, abs(hi - lo))
                for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                    loc = tick.get_loc()
                    if loc is None or not lo - tol <= loc <= hi + tol:
                        continue
                    texts += [t for t in (tick.label1, tick.label2) if t.get_visible()]
    return [t for t in texts if t.get_visible() and t.get_text().strip()]


def check_layout(fig, pad_in: float = 0.004, margin_in: float = 0.01) -> list[str]:
    """Problems a reader would see: text off the page, texts overlapping each other, a box label leaving its box, text
    running into a data panel it does not belong to, and characters the house face has no glyph for."""
    from matplotlib import font_manager
    from matplotlib.ft2font import FT2Font

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    dpi = fig.dpi
    width, height = fig.bbox.width, fig.bbox.height
    pad, margin = pad_in * dpi, margin_in * dpi
    texts = _drawn_texts(fig)
    boxes = [(t, t.get_window_extent(renderer)) for t in texts]
    name = lambda t: repr(t.get_text()[:48])  # noqa: E731
    problems = []
    for t, bb in boxes:
        if bb.x0 < margin or bb.y0 < margin or bb.x1 > width - margin or bb.y1 > height - margin:
            problems.append(f"off the page: {name(t)} at {bb.x0 / dpi:.3f}..{bb.x1 / dpi:.3f} x "
                            f"{bb.y0 / dpi:.3f}..{bb.y1 / dpi:.3f} in")
    for i in range(len(boxes)):
        ti, bi = boxes[i]
        for j in range(i + 1, len(boxes)):
            tj, bj = boxes[j]
            if (min(bi.x1, bj.x1) - max(bi.x0, bj.x0) > pad) and (min(bi.y1, bj.y1) - max(bi.y0, bj.y0) > pad):
                problems.append(f"overlap: {name(ti)} and {name(tj)}")
    for rect, inside in getattr(fig, "_p07_boxes", []):
        rb = rect.get_window_extent(renderer)
        for t in inside:
            bb = t.get_window_extent(renderer)
            if bb.x0 < rb.x0 + pad or bb.x1 > rb.x1 - pad or bb.y0 < rb.y0 + pad or bb.y1 > rb.y1 - pad:
                problems.append(f"leaves its box: {name(t)} ({(bb.x1 - bb.x0) / dpi:.3f} in wide in a "
                                f"{(rb.x1 - rb.x0) / dpi:.3f} in box)")
    panels = [ax for ax in fig.axes if ax.get_visible() and not getattr(ax, "_p07_canvas", False) and ax.axison]
    for t, bb in boxes:
        for ax in panels:
            if t.axes is ax or t in (ax.xaxis.label, ax.yaxis.label):
                continue
            ab = ax.get_window_extent(renderer)
            if (min(bb.x1, ab.x1) - max(bb.x0, ab.x0) > pad) and (min(bb.y1, ab.y1) - max(bb.y0, ab.y0) > pad):
                problems.append(f"runs into a data panel: {name(t)}")
    faces: dict[str, FT2Font] = {}
    for t in texts:
        s = t.get_text()
        if s.count("$") >= 2:
            s = "".join(part for k, part in enumerate(s.split("$")) if k % 2 == 0)
        path = font_manager.findfont(t.get_fontproperties(), fallback_to_default=False)
        face = faces.setdefault(path, FT2Font(path))
        missing = sorted({ch for ch in s if ch not in "\n\t" and face.get_char_index(ord(ch)) == 0})
        if missing:
            problems.append(f"no glyph in {font_manager.FontProperties(fname=path).get_name()} for "
                            f"{''.join(missing)!r} in {name(t)}")
    return problems


def report_layout(fig, stem: str) -> None:
    """Print check_layout's findings (the figure is still saved: the PNG review decides)."""
    problems = check_layout(fig)
    for problem in problems:
        print(f"{stem}: layout: {problem}", file=sys.stderr)
    if not problems:
        print(f"{stem}: layout clean", file=sys.stderr)
