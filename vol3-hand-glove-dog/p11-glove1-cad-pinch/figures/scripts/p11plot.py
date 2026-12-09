"""Plot helpers shared by the tk2026p11 figure scripts written by the design lead.

Separate from p11common.py so that common_sha256 in every sidecar stays stable.
Leaders use exact house angles (tk_plot_style.LEADER_ANGLES_DEG); labels can be
checked for overlaps and for spilling out of their axes before saving.
"""
import math

import numpy as np

import p11common as pc

tk = pc.tk
INK, SLATEDEEP, SLATE, HAIR, GRID = pc.INK, pc.SLATEDEEP, pc.SLATE, pc.HAIR, pc.GRID
FS = tk.FONT_SIZES_PT
LW = tk.LINE_WIDTHS_PT

STAR_MS = 8.0
STAR_FILLED = dict(marker="*", markersize=STAR_MS, markerfacecolor=INK, markeredgecolor=INK,
                   markeredgewidth=0.5, linestyle="none")
STAR_OPEN = dict(marker="*", markersize=STAR_MS, markerfacecolor="#FFFFFF", markeredgecolor=INK,
                 markeredgewidth=0.75, linestyle="none")
TRIANGLE = dict(marker="^", markersize=5.0, markerfacecolor="#FFFFFF", markeredgecolor=INK,
                markeredgewidth=0.8, linestyle="none")
SEED = dict(marker="o", markersize=4.0, markerfacecolor="#FFFFFF", markeredgecolor=SLATEDEEP,
            markeredgewidth=0.7, linestyle="none")
STAR_HALF = dict(marker="*", markersize=STAR_MS, markerfacecolor=INK, markerfacecoloralt="#FFFFFF",
                 fillstyle="left", markeredgecolor=INK, markeredgewidth=0.75, linestyle="none")

# Opaque white box behind labels. Edge colour equals the face (never "none": matplotlib writes
# a /CA 0 graphics state for "none", and series PDFs carry no transparency at all).
BOX = dict(boxstyle="square,pad=0.18", facecolor="#FFFFFF", edgecolor="#FFFFFF", linewidth=0.0)


def ring_path(ms, edge_pt):
    """Marker path of an open circle drawn as a filled annulus (outer diameter `ms` points,
    ring width `edge_pt`). Use with markerfacecolor=colour and markeredgewidth=0: an open
    circle without a transparent fill."""
    from matplotlib.path import Path
    t = np.linspace(0.0, 2.0 * np.pi, 65)
    r_in = max(0.05, 1.0 - 2.0 * edge_pt / ms)
    outer = np.c_[np.cos(t), np.sin(t)]
    inner = (r_in * np.c_[np.cos(t), np.sin(t)])[::-1]
    verts = np.vstack([outer, inner])
    codes = np.full(len(verts), Path.LINETO, dtype=np.uint8)
    codes[0] = codes[len(outer)] = Path.MOVETO
    return Path(verts, codes)


def ring(ms=4.0, edge_pt=0.7, color=SLATEDEEP):
    return dict(marker=ring_path(ms, edge_pt), markersize=ms, markerfacecolor=color,
                markeredgecolor=color, markeredgewidth=0.0, linestyle="none")


RING = ring()


def solid(face, **kw):
    """Patch keywords for an opaque fill with no stroke and no 'none' colour."""
    d = dict(facecolor=face, edgecolor=face, linewidth=0.0)
    d.update(kw)
    return d


def outline_rect(ax, x0, x1, y0, y1, color=SLATEDEEP, lw=None, zorder=4.5, **kw):
    """Rectangle outline drawn as a line (a patch would need facecolor 'none')."""
    return ax.plot([x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0], color=color,
                   lw=LW["axis"] if lw is None else lw, linestyle="-", solid_joinstyle="miter",
                   zorder=zorder, **kw)


def finalize(fig):
    """Hide axes background patches (white on white): their 'none' edge writes /CA 0."""
    for a in fig.axes:
        a.patch.set_visible(False)


def pdf_text_parts(raw):
    """The parts of a PDF that can carry text: everything outside streams, plus every stream that is not
    an image or an embedded font program (Flate streams inflated). Image and font streams are binary;
    their bytes can mimic a path by chance, so they are left out of the path check."""
    import re
    import zlib
    parts, pos = [], 0
    for m in re.finditer(rb"stream\r?\n", raw):
        if m.start() < pos or raw[max(0, m.start() - 3):m.start()] == b"end":
            continue
        head = raw[pos:m.start()]
        stop = raw.find(b"endstream", m.end())
        if stop < 0:
            break
        parts.append(head)
        d = head[head.rfind(b" obj"):] if b" obj" in head else head[-400:]
        data = raw[m.end():stop]
        if not re.search(rb"/Subtype\s*/Image|/Length1\b|/Length2\b|/Length3\b|/Subtype\s*/(CIDFontType0C|Type1C|OpenType)", d):
            if b"/FlateDecode" in d:
                try:
                    data = zlib.decompress(data)
                except zlib.error:
                    data = zlib.decompressobj().decompress(data)
            parts.append(data)
        pos = stop + len(b"endstream")
    parts.append(raw[pos:])
    return parts


def pdf_problems(path):
    """Transparency and font problems in a saved PDF (fail closed in every script)."""
    import re
    raw = open(path, "rb").read()
    out = []
    if b"/SMask" in raw:
        out.append("/SMask present")
    for key, val in re.findall(rb"/(CA|ca)\s+([0-9.]+)", raw):
        if float(val) < 1.0:
            out.append("/%s %s present" % (key.decode(), val.decode()))
    if b"/Type3" in raw:
        out.append("Type3 font present")
    name = path.name if hasattr(path, "name") else str(path)
    for part in pdf_text_parts(raw):
        pc.check_no_paths(part.decode("latin1"), name)
    return sorted(set(out))


def save_checked(fig, stem, dpi=300):
    """finalize + p11common.save + PDF transparency check (raises on any problem)."""
    finalize(fig)
    outs = pc.save(fig, stem, dpi=dpi)
    probs = pdf_problems(pc.FIGDIR / ("%s.pdf" % stem))
    if probs:
        raise SystemExit("%s.pdf: %s" % (stem, "; ".join(probs)))
    return outs


def callout(ax, text, xy, angle, length, *, fontsize=None, ha=None, va="center", box=False,
            dot=False, shrink=0.0, coords="data", color=INK, linespacing=1.12, zorder=6):
    """Label with a 0.4 pt slatedeep leader at an exact house angle (degrees).

    `length` is in points. `shrink` stops the leader short of xy (points), e.g.
    by the radius of the marker it points at. `box` puts an opaque white box
    behind the text (no transparency)."""
    if not any(abs(angle - a) < 1e-9 for a in tk.LEADER_ANGLES_DEG):
        raise ValueError("leader angle %r is not a house angle" % angle)
    rad = math.radians(angle)
    dx, dy = length * math.cos(rad), length * math.sin(rad)
    if ha is None:
        ha = "left" if dx > 1e-9 else ("right" if dx < -1e-9 else "center")
    relpos = {"left": (0.0, 0.5), "right": (1.0, 0.5), "center": (0.5, 0.0 if dy > 0 else 1.0)}[ha]
    if va != "center" and ha in ("left", "right"):
        relpos = (relpos[0], 0.0 if va == "bottom" else 1.0)
    bbox = dict(BOX) if box else None
    ann = ax.annotate(text, xy=xy, xycoords=coords, xytext=(dx, dy), textcoords="offset points",
                      ha=ha, va=va, fontsize=fontsize or FS["tick"], color=color,
                      linespacing=linespacing, bbox=bbox, zorder=zorder, annotation_clip=False,
                      arrowprops=dict(arrowstyle="-", color=SLATEDEEP, lw=LW["leader"],
                                      shrinkA=1.2, shrinkB=shrink, relpos=relpos))
    if dot:
        tr = ax.transAxes if coords == "axes fraction" else ax.transData
        ax.plot([xy[0]], [xy[1]], linestyle="none", marker="o", markersize=LW["dot"],
                markeredgewidth=0.0, color=INK, transform=tr, clip_on=False, zorder=zorder)
    return ann


def corner_tag(ax, marker_kw, text, *, pad_pt=2.0, gap_pt=2.0, inner_pt=1.3, fontsize=None, zorder=6):
    """A marker (or none) and a short text in the top-right corner of an axes, on one
    opaque white box (no leader). Returns (text artist, box in figure points)."""
    from matplotlib.patches import Rectangle
    fig = ax.figure
    fs = fontsize or FS["tick"]
    x0, y0, x1, y1 = axes_box_pt(ax)
    aw, ah = x1 - x0, y1 - y0
    probe = ax.text(0.0, 0.0, text, fontsize=fs, transform=ax.transAxes)
    tb = text_extent_pt(fig, probe)
    probe.remove()
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    ms = float(marker_kw.get("markersize", 5.0)) if marker_kw else 0.0
    bw = inner_pt + (ms + gap_pt if marker_kw else 0.0) + tw + inner_pt
    bh = max(th, ms) + 2.0 * inner_pt
    ax.add_patch(Rectangle((1.0 - (pad_pt + bw) / aw, 1.0 - (pad_pt + bh) / ah), bw / aw, bh / ah,
                           transform=ax.transAxes, clip_on=False, zorder=zorder, **solid("#FFFFFF")))
    yc = 1.0 - (pad_pt + 0.5 * bh) / ah
    t = ax.text(1.0 - (pad_pt + inner_pt) / aw, yc, text, transform=ax.transAxes, ha="right", va="center",
                fontsize=fs, color=INK, zorder=zorder + 0.1, clip_on=False)
    mx = 1.0 - (pad_pt + bw - inner_pt - 0.5 * ms) / aw
    if marker_kw:
        ax.plot([mx], [yc], transform=ax.transAxes, clip_on=False, zorder=zorder + 0.1, **marker_kw)
    return t, (x1 - pad_pt - bw, y1 - pad_pt - bh, x1 - pad_pt, y1 - pad_pt)


def text_extent_pt(fig, artist):
    """Window extent of a text (or annotation text, without its leader) in figure points."""
    from matplotlib.text import Text
    r = fig.canvas.get_renderer()
    bb = Text.get_window_extent(artist, renderer=r)
    s = 72.0 / fig.dpi
    return (bb.x0 * s, bb.y0 * s, bb.x1 * s, bb.y1 * s)


def check_labels(fig, labels, points=(), boxes=(), pad=0.8, name=""):
    """Report overlaps between labels, labels covering points (x_pt, y_pt, r_pt)
    and labels leaving their boxes. Returns a list of problems (strings)."""
    fig.canvas.draw()
    ext = [(lab.get_text().replace("\n", " / "), text_extent_pt(fig, lab)) for lab in labels]
    out = []
    for i in range(len(ext)):
        for j in range(i + 1, len(ext)):
            a, b = ext[i][1], ext[j][1]
            if a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad:
                out.append("overlap: %r and %r" % (ext[i][0], ext[j][0]))
        for (x, y, r) in points:
            a = ext[i][1]
            if a[0] - r < x < a[2] + r and a[1] - r < y < a[3] + r:
                out.append("label %r covers point (%.1f, %.1f) pt" % (ext[i][0], x, y))
    W, H = fig.get_size_inches() * 72.0
    for t, a in ext:
        if a[0] < 0 or a[1] < 0 or a[2] > W or a[3] > H:
            out.append("label %r leaves the figure: %s" % (t, tuple(round(v, 1) for v in a)))
    for (lab_idx, box) in boxes:
        a = ext[lab_idx][1]
        if a[0] < box[0] or a[1] < box[1] or a[2] > box[2] or a[3] > box[3]:
            out.append("label %r leaves its box" % ext[lab_idx][0])
    for p in out:
        print("[labels%s] %s" % (" " + name if name else "", p))
    return out


def data_to_pt(ax, xy):
    fig = ax.figure
    p = ax.transData.transform(np.asarray(xy, dtype=float).reshape(-1, 2))
    return p * (72.0 / fig.dpi)


def axes_box_pt(ax):
    fig = ax.figure
    bb = ax.get_window_extent()
    s = 72.0 / fig.dpi
    return (bb.x0 * s, bb.y0 * s, bb.x1 * s, bb.y1 * s)


def add_axes_in(fig, left, bottom, width, height, **kw):
    """Axes placed in inches (figure layout engine must be off)."""
    W, H = fig.get_size_inches()
    return fig.add_axes([left / W, bottom / H, width / W, height / H], **kw)


def key_entry(fig, x_in, y_in, marker_kw, text, *, line=None, fontsize=None, gap_in=0.10,
              swatch=None):
    """One legend entry in figure inches: a marker, a short line or a swatch, then text."""
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle
    W, H = fig.get_size_inches()
    if swatch is not None:
        w, h = 0.16, 0.085
        fig.add_artist(Rectangle(((x_in - w / 2) / W, (y_in - h / 2) / H), w / W, h / H,
                                 transform=fig.transFigure, **swatch))
        tx = x_in + w / 2 + 0.05
    elif line is not None:
        fig.add_artist(Line2D([(x_in - 0.09) / W, (x_in + 0.09) / W], [y_in / H, y_in / H],
                              transform=fig.transFigure, **line))
        tx = x_in + 0.09 + 0.05
    else:
        kw = dict(marker_kw)
        fig.add_artist(Line2D([x_in / W], [y_in / H], transform=fig.transFigure, **kw))
        tx = x_in + gap_in
    return fig.text(tx / W, y_in / H, text, ha="left", va="center", fontsize=fontsize or FS["legend"],
                    color=INK)


def image_colorbar(fig, x_in, y_in, w_in, h_in, cmap, normf, ticks, *, ticklabels=None, label=None,
                   vertical=False, extend_max=False, label_gap_in=0.05):
    """Colour bar drawn as an opaque RGB image (no pcolormesh, no 'none' edges), optional
    solid extension triangle at the top end. Returns (axes, label text or None)."""
    import matplotlib.colors as mcolors
    from matplotlib.patches import Polygon
    W, H = fig.get_size_inches()
    cax = add_axes_in(fig, x_in, y_in, w_in, h_in)
    u = np.linspace(0.0, 1.0, 1024)
    grad = (cmap(u)[:, :3] * 255.0 + 0.5).astype(np.uint8)
    img = grad[:, None, :].repeat(4, axis=1) if vertical else grad[None, :, :].repeat(4, axis=0)
    cax.imshow(img, extent=(0, 1, 0, 1), origin="lower", interpolation="none", aspect="auto", zorder=0)
    if extend_max:
        e = 0.055 * (w_in / h_in if vertical else 1.0)
        tri = [(0.0, 1.0), (0.5, 1.0 + e), (1.0, 1.0)] if vertical else [(1.0, 0.0), (1.0 + 0.055, 0.5), (1.0, 1.0)]
        cax.add_patch(Polygon(tri, closed=True, clip_on=False, zorder=1, **solid(mcolors.to_hex(cmap(1.0)))))
    cax.set_xlim(0.0, 1.0)
    cax.set_ylim(0.0, 1.0)
    pos = [float(normf(t)) for t in ticks]
    labs = ticklabels if ticklabels is not None else ["%g" % t for t in ticks]
    if vertical:
        cax.set_xticks([])
        cax.yaxis.tick_right()
        cax.set_yticks(pos)
        cax.set_yticklabels(labs)
    else:
        cax.set_yticks([])
        cax.set_xticks(pos)
        cax.set_xticklabels(labs)
    for sp in cax.spines.values():
        sp.set_visible(False)
    cax.tick_params(axis="both", length=2.0, width=0.5, color=SLATEDEEP, labelsize=FS["tick"],
                    labelcolor=SLATEDEEP, pad=1.5)
    cax.grid(False)
    lab = None
    if label:
        if vertical:
            lab = fig.text((x_in + w_in + 0.30) / W, (y_in + 0.5 * h_in) / H, label, rotation=90,
                           ha="left", va="center", fontsize=FS["label"], color=INK)
        else:
            lab = fig.text(x_in / W, (y_in + h_in + label_gap_in) / H, label, ha="left", va="bottom",
                           fontsize=FS["label"], color=INK)
    return cax, lab


def rgb_from_cmap(values, cmap, norm, bad_rgb=(1.0, 1.0, 1.0)):
    """Opaque RGB uint8 image from values (NaN -> bad_rgb). Never passes NaN to imshow."""
    v = np.asarray(values, dtype=float)
    rgba = cmap(norm(np.where(np.isfinite(v), v, 0.0)))
    rgb = rgba[..., :3].copy()
    rgb[~np.isfinite(v)] = bad_rgb
    return (np.clip(rgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
