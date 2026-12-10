#!/usr/bin/env python3
r"""Matplotlib house style for the Total Kinematics Technical Series.

Figures made here drop into papers set with tk_series.sty at their natural
size: 4.6 in for the text measure, 6.5 in for the wide tier. Figure text is
Inter at 8 pt (labels) and 7 pt (ticks, legends), matching \tkfigfont and
\tkfigticks in the LaTeX package. Every colour, dash pattern and colormap is
mirrored in tk_series.sty and in cad_plate_spec.md; `--audit` checks both.

Quick start
-----------
    import tk_plot_style as tk

    tk.apply_tk_style()                       # once per process
    fig, ax = tk.tk_figure("text")            # 4.6 in x 2.84 in
    ax.plot(t, position, label="position")
    ax.plot(t, velocity, label="velocity")
    tk.direct_label_lines(ax)                 # labels at line ends, no legend
    tk.save_tk_fig(fig, "figures/minjerk")    # minjerk.pdf and minjerk.png

    with tk.tk_style():                       # or scoped, restoring rcParams
        ...

Command line
------------
    python3 tk_plot_style.py --audit          # stdlib only; recomputes every
                                              # colour claim, checks the .sty
    python3 tk_plot_style.py --demo OUT_DIR   # needs matplotlib and numpy

House rules (enforced or warned about)
--------------------------------------
* Width is exactly 4.6 in or 6.5 in; save_tk_fig warns otherwise. Include
  figures at that width, never rescaled, and never save with
  bbox_inches="tight", which changes the width.
* Raster output is at least 300 dpi (save_tk_fig raises below that), RGB with
  no alpha, on white. JPEG is refused.
* Fonts embed as TrueType (pdf.fonttype 42), never Type 3. Use the .ttf
  build of Inter; set TK_FONT_DIR to a folder of font files if Inter is not
  installed system-wide, and TK_STRICT_FONTS=1 to make a missing Inter an
  error instead of a warning.
* Series 2 to 6 (vermilion, green, mauve, sky, amber) never carry small
  text: each is below the WCAG 2.1 text contrast of 4.5:1 on white. Direct
  labels are set in ink.
* Every series has its own dash pattern, so plots survive greyscale and
  colour-vision deficiency. Use markers as well from seven series up
  (tk_cycler(markers=True)); --audit shows why.
* tk_sequential for magnitudes; tk_diverging or tk_signed_distance for
  signed quantities, always with symmetric limits. Never jet, rainbow, hsv.

Units: matplotlib points are 1/72 in, TeX points 1/72.27 in. The 0.4 per
cent difference is below anything visible; dash lengths and line widths are
quoted in the same numbers in both files.
"""

import argparse
import contextlib
import io
import itertools
import math
import os
import re
import sys
import warnings

__version__ = "1.0"

__all__ = [
    "TK_PALETTE", "TK_CYCLE", "TK_DASHES", "TK_MARKERS", "TK_PLATE_TONES",
    "TK_SEQUENTIAL_STOPS", "TK_DIVERGING_STOPS", "PLATE_SPEC",
    "TEXT_WIDTH_IN", "WIDE_WIDTH_IN", "HERO_SIZE_IN", "FILMSTRIP_SIZE_IN",
    "MIN_DPI", "HERO_DPI", "FONT_CHAIN", "TkStyleWarning",
    "apply_tk_style", "tk_style", "tk_rcparams", "tk_cycler", "linestyle_for",
    "tk_colormaps", "register_tk_colormaps", "lab_ramp", "tk_figure",
    "figure_width", "direct_label_lines", "label_line_end", "tk_annotate",
    "tk_panel_label", "tk_colorbar", "symmetric_limits", "save_tk_fig",
    "spread_labels", "snap_leader", "wcag_contrast", "delta_e2000",
    "hex_to_lab", "cvd_min_distance", "run_audit",
]

# ---------------------------------------------------------------------------
# Tokens. Identical hex values live in tk_series.sty (\definecolor).
# ---------------------------------------------------------------------------
TK_PALETTE = {
    "ink": "#15171C",        # titles, figure ink, heavy rules
    "slatedeep": "#3A4150",  # axes, tick labels, leaders
    "slate": "#6A7282",      # secondary labels, series 7
    "hair": "#C9CFD8",       # hairlines (never text)
    "grid": "#E2E6EC",       # plot grids (never text)
    "tint": "#F7F8FA",       # invariant panel fill
    "paper": "#FFFFFF",      # page and figure background
    "cobalt": "#2C5896",     # accent, series 1, clearance
    "amber": "#C08A2E",      # series 6, honesty frame
    "amberdeep": "#8C5E14",  # honesty label text
    "vermilion": "#C4572A",  # series 2, interference
    "green": "#1F8A6C",      # series 3
    "sky": "#6AA9D2",        # series 5 (below 3:1, never alone)
    "mauve": "#B46A94",      # series 4
}
INK = TK_PALETTE["ink"]
SLATEDEEP = TK_PALETTE["slatedeep"]
SLATE = TK_PALETTE["slate"]
HAIR = TK_PALETTE["hair"]
GRID = TK_PALETTE["grid"]
TINT = TK_PALETTE["tint"]
PAPER = TK_PALETTE["paper"]
COBALT = TK_PALETTE["cobalt"]
VERMILION = TK_PALETTE["vermilion"]

# Data cycle, adapted from Okabe and Ito (2008) with each hue muted. The
# order maximises the worst-case CVD distance of the first k series.
TK_CYCLE = ("cobalt", "vermilion", "green", "mauve", "sky", "amber", "slate", "ink")

# Dash patterns in points (on, off, ...); empty means solid. Mirrored by the
# pgfplots cycle list "tk" in tk_series.sty.
TK_DASHES = {
    "cobalt": (),
    "vermilion": (4.0, 2.0),
    "green": (1.2, 1.6),
    "mauve": (4.0, 1.6, 1.2, 1.6),
    "sky": (7.0, 2.4),
    "amber": (4.0, 1.6, 1.2, 1.6, 1.2, 1.6),
    "slate": (1.2, 1.2),
    "ink": (2.0, 3.0),
}
TK_MARKERS = ("o", "s", "^", "D", "v", "P", "X", "h")

TEXT_WIDTH_IN = 4.6
WIDE_WIDTH_IN = 6.5
JOURNAL_COL_WIDTH_IN = 3.589     # v2.0 two-column journal single column (7.40 in - 16 pt) / 2
JOURNAL_FULL_WIDTH_IN = 7.40     # v2.0 two-column journal full text width (8.50 in - 2*0.55 in)
GOLDEN = 0.618
HERO_SIZE_IN = (6.5, 3.25)       # 2:1 hero plate
FILMSTRIP_SIZE_IN = (6.5, 1.3)   # 5:1 simulation filmstrip
MIN_DPI = 300
HERO_DPI = 600

FONT_SIZES_PT = {"label": 8.0, "tick": 7.0, "legend": 7.0, "panel": 8.0}
LINE_WIDTHS_PT = {
    "data": 1.2, "axis": 0.6, "tick": 0.6, "tick_length": 3.0, "grid": 0.5,
    "leader": 0.4, "dot": 1.6, "silhouette": 0.9, "crease": 0.5,
}
GRID_DASH = (2.0, 2.0)

# Colormap stops: equally spaced, interpolated in CIELAB to 256 entries.
# tk_sequential: white to deep cobalt, L* 100 to 22, monotonic.
TK_SEQUENTIAL_STOPS = (
    "FFFFFF", "DDE1ED", "BCC4DC", "9BA7CA", "798CB9",
    "5671A7", "2C5896", "1A467D", "043565",
)
# tk_neutral: hue-neutral sequential ramp (paper to deep slate) for grids
# where hue must remain reserved for semantic badges/overlaid markers.
TK_NEUTRAL_STOPS = (
    "FFFFFF", "F3F5F8", "E4E8EE", "CED5DF", "B0BAC8",
    "8B96A7", "6A7282", "495160", "2B313C",
)
# tk_diverging / tk_signed_distance: vermilion (negative, interference)
# through white (zero) to cobalt (positive, clearance); both ends L* ~37.
TK_DIVERGING_STOPS = (
    "9C3609", "B65E3A", "CD8567", "E1AD98", "F2D5CA", "FFFFFF",
    "D7DBEA", "AFB8D5", "8697C0", "5D76AB", "2C5896",
)

# Plate tone ramps for rendered CAD and mesh plates, light to dark. Flat or
# posterised renders use the four tones; continuous shading uses index 1
# (t1, the second lightest) as albedo. See cad_plate_spec.md.
TK_PLATE_TONES = {
    "neutral": ("F3F5FB", "E3E5EB", "CCCFD4", "AEB1B6"),
    "subject": ("D9E2FF", "B6C6F1", "93A3CC", "6B7CA3"),
    "ghost": ("F9FBFE", "F3F5F9", "ECEEF1", "E4E5E9"),
    "alert": ("FFDBCD", "FFB597", "E6906D", "BF6F4E"),
    "metal": ("EDEFF1", "D3D7DB", "B4BAC0", "959CA4"),
    "cap": ("E4EBFF",),
}

# Renderer constants shared with cad_plate_spec.md.
PLATE_SPEC = {
    "iso_direction": (1.0, -1.0, 0.6),        # house isometric, Z up
    "key_light_camera": (-0.45, 0.55, 0.70),  # as in the tkhand renderer
    "fill_ratio": 0.35,
    "ambient": 0.25,
    "specular": 0.08,
    "crease_deg": 28.0,
    "silhouette_pt": 0.9,
    "crease_pt": 0.5,
    "frame_fill": (0.78, 0.86),
    "min_margin_frac": 0.06,
    "min_dpi": MIN_DPI,
    "hero_dpi": HERO_DPI,
    "supersample": 2,
}

FONT_CHAIN = (
    "Inter", "Libertinus Sans", "Source Sans 3", "Helvetica Neue",
    "Helvetica", "Arial", "DejaVu Sans",
)
CREATOR = "tk_plot_style %s (Total Kinematics Technical Series)" % __version__


class TkStyleWarning(UserWarning):
    """A figure departs from the house style."""


def linestyle_for(name):
    """Matplotlib linestyle for a cycle colour name: '-' or (0, dashes)."""
    dashes = TK_DASHES[name]
    return "-" if not dashes else (0, tuple(dashes))


# ---------------------------------------------------------------------------
# Colour science (stdlib only). sRGB D65; CIEDE2000 after Sharma, Wu and
# Dalal (2005); colour-vision simulation after Machado, Oliveira and
# Fernandes (2009), severity 1.0, applied in linear RGB.
# ---------------------------------------------------------------------------
_WHITE = (0.95047, 1.0, 1.08883)
CVD_KINDS = ("normal", "protan", "deutan", "tritan")
_MACHADO = {
    "protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritan": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}
OKABE_ITO = {
    "blue": "0072B2", "vermilion": "D55E00", "bluishgreen": "009E73",
    "orange": "E69F00", "skyblue": "56B4E9", "reddishpurple": "CC79A7",
}


def _hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _delin(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _rgb2lin(rgb):
    return tuple(_lin(c) for c in rgb)


def _lum(h):
    r, g, b = _rgb2lin(_hex2rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def wcag_contrast(fg, bg="#FFFFFF"):
    """WCAG 2.1 contrast ratio between two hex colours."""
    a, b = _lum(fg), _lum(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def _lin2xyz(r, g, b):
    return (0.4124564 * r + 0.3575761 * g + 0.1804375 * b,
            0.2126729 * r + 0.7151522 * g + 0.0721750 * b,
            0.0193339 * r + 0.1191920 * g + 0.9503041 * b)


def _xyz2lin(x, y, z):
    return (3.2404542 * x - 1.5371385 * y - 0.4985314 * z,
            -0.9692660 * x + 1.8760108 * y + 0.0415560 * z,
            0.0556434 * x - 0.2040259 * y + 1.0572252 * z)


def _f(t):
    d = 6 / 29
    return t ** (1 / 3) if t > d ** 3 else t / (3 * d * d) + 4 / 29


def _finv(t):
    d = 6 / 29
    return t ** 3 if t > d else 3 * d * d * (t - 4 / 29)


def _lin2lab(r, g, b):
    x, y, z = _lin2xyz(r, g, b)
    fx, fy, fz = _f(x / _WHITE[0]), _f(y / _WHITE[1]), _f(z / _WHITE[2])
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def hex_to_lab(h):
    """CIELAB (D65) coordinates of an sRGB hex colour."""
    return _lin2lab(*_rgb2lin(_hex2rgb(h)))


def _lab2rgb(L, a, b):
    fy = (L + 16) / 116
    fx = fy + a / 500
    fz = fy - b / 200
    x, y, z = _WHITE[0] * _finv(fx), _WHITE[1] * _finv(fy), _WHITE[2] * _finv(fz)
    return tuple(_delin(c) for c in _xyz2lin(x, y, z))


def _lab2hex(L, a, b):
    return "".join("%02X" % round(c * 255) for c in _lab2rgb(L, a, b))


def _de2000(lab1, lab2):
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2
    C1 = math.hypot(a1, b1)
    C2 = math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360 if C1p else 0.0
    h2p = math.degrees(math.atan2(b2, a2p)) % 360 if C2p else 0.0
    dLp = L2 - L1
    dCp = C2p - C1p
    if C1p * C2p == 0:
        dhp = 0.0
    else:
        dh = h2p - h1p
        if dh > 180:
            dh -= 360
        elif dh < -180:
            dh += 360
        dhp = dh
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2))
    Lbp = (L1 + L2) / 2
    Cbp = (C1p + C2p) / 2
    if C1p * C2p == 0:
        hbp = h1p + h2p
    else:
        if abs(h1p - h2p) <= 180:
            hbp = (h1p + h2p) / 2
        elif h1p + h2p < 360:
            hbp = (h1p + h2p + 360) / 2
        else:
            hbp = (h1p + h2p - 360) / 2
    T = (1 - 0.17 * math.cos(math.radians(hbp - 30)) + 0.24 * math.cos(math.radians(2 * hbp))
         + 0.32 * math.cos(math.radians(3 * hbp + 6)) - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    dtheta = 30 * math.exp(-(((hbp - 275) / 25) ** 2))
    Rc = 2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + (0.015 * (Lbp - 50) ** 2) / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + 0.045 * Cbp
    Sh = 1 + 0.015 * Cbp * T
    Rt = -math.sin(math.radians(2 * dtheta)) * Rc
    return math.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2
                     + Rt * (dCp / Sc) * (dHp / Sh))


def delta_e2000(c1, c2):
    """CIEDE2000 distance between two colours given as hex strings or Lab."""
    lab1 = hex_to_lab(c1) if isinstance(c1, str) else c1
    lab2 = hex_to_lab(c2) if isinstance(c2, str) else c2
    return _de2000(lab1, lab2)


def _sim_lab(h, kind):
    r, g, b = _rgb2lin(_hex2rgb(h))
    if kind != "normal":
        m = _MACHADO[kind]
        r, g, b = (m[0][0] * r + m[0][1] * g + m[0][2] * b,
                   m[1][0] * r + m[1][1] * g + m[1][2] * b,
                   m[2][0] * r + m[2][1] * g + m[2][2] * b)
        r, g, b = (max(0.0, min(1.0, c)) for c in (r, g, b))
    return _lin2lab(r, g, b)


def cvd_min_distance(names, table=None, kinds=CVD_KINDS):
    """Closest pair among `names`, over normal vision and simulated
    protanopia, deuteranopia and tritanopia. Returns (dE00, a, b, kind)."""
    table = TK_PALETTE if table is None else table
    best = None
    for kind in kinds:
        for p, q in itertools.combinations(names, 2):
            d = _de2000(_sim_lab(table[p], kind), _sim_lab(table[q], kind))
            if best is None or d < best[0]:
                best = (d, p, q, kind)
    return best


def lab_ramp(stops, n=256):
    """n sRGB triples (floats in [0, 1]) by piecewise-linear interpolation in
    CIELAB through equally spaced hex stops."""
    labs = [hex_to_lab(s) for s in stops]
    m = len(labs) - 1
    out = []
    for i in range(n):
        t = i / (n - 1) * m
        k = min(int(t), m - 1)
        u = t - k
        lab = tuple(p + (q - p) * u for p, q in zip(labs[k], labs[k + 1]))
        out.append(_lab2rgb(*lab))
    return out


# ---------------------------------------------------------------------------
# Layout helpers (stdlib only)
# ---------------------------------------------------------------------------
LEADER_ANGLES_DEG = (0.0, 30.0, 45.0, 60.0, 120.0, 135.0, 150.0, 180.0,
                     210.0, 225.0, 240.0, 300.0, 315.0, 330.0)


def spread_labels(targets, min_gap):
    """Positions as close as possible (least squares) to `targets` such that
    neighbours are at least `min_gap` apart. Order is preserved; the result
    is returned in the input order. Pool-adjacent-violators, exact."""
    order = sorted(range(len(targets)), key=lambda i: targets[i])
    shifted = [float(targets[i]) - k * min_gap for k, i in enumerate(order)]
    blocks = []  # [sum, count] of pooled runs
    for v in shifted:
        blocks.append([v, 1])
        while len(blocks) > 1 and blocks[-2][0] * blocks[-1][1] > blocks[-1][0] * blocks[-2][1]:
            s, c = blocks.pop()
            blocks[-1][0] += s
            blocks[-1][1] += c
    fitted = []
    for s, c in blocks:
        fitted.extend([s / c] * c)
    out = [0.0] * len(targets)
    for k, i in enumerate(order):
        out[i] = fitted[k] + k * min_gap
    return out


def snap_leader(dx, dy):
    """Snap a leader offset (points) to the nearest house angle (horizontal,
    30, 45 or 60 degrees; never vertical), keeping its length."""
    length = math.hypot(dx, dy)
    if length == 0.0:
        return (0.0, 0.0)
    ang = math.degrees(math.atan2(dy, dx)) % 360.0

    def gap(a):
        d = abs(ang - a) % 360.0
        return min(d, 360.0 - d)

    best = math.radians(min(LEADER_ANGLES_DEG, key=gap))
    return (length * math.cos(best), length * math.sin(best))


# ---------------------------------------------------------------------------
# Matplotlib style (matplotlib is imported lazily, inside functions)
# ---------------------------------------------------------------------------
_STATE = {"family": None, "scoped": 0}
_OPTIONAL_KEYS = frozenset({
    "mathtext.fallback", "xtick.labelcolor", "ytick.labelcolor",
    "legend.labelcolor", "contour.linewidth", "axes.titlelocation",
    "svg.hashsalt",
})


def tk_cycler(markers=False, n=None):
    """Colour plus dash cycle (and markers if asked) for the first n series."""
    from cycler import cycler
    names = TK_CYCLE[: (n or len(TK_CYCLE))]
    cyc = (cycler(color=[TK_PALETTE[c] for c in names])
           + cycler(linestyle=[linestyle_for(c) for c in names]))
    if markers:
        cyc = cyc + cycler(marker=list(TK_MARKERS[: len(names)]))
    return cyc


def tk_rcparams(family="Inter"):
    """The house rcParams as a dict, for matplotlib.rc_context or update."""
    chain = [family] + [f for f in FONT_CHAIN if f != family]
    return {
        # Figure and output
        "figure.figsize": (TEXT_WIDTH_IN, round(TEXT_WIDTH_IN * GOLDEN, 3)),
        "figure.dpi": 150,
        "figure.facecolor": PAPER,
        "figure.edgecolor": PAPER,
        "figure.constrained_layout.use": True,
        "figure.titlesize": FONT_SIZES_PT["label"],
        "figure.titleweight": "bold",
        "savefig.dpi": MIN_DPI,
        "savefig.facecolor": PAPER,
        "savefig.edgecolor": PAPER,
        "savefig.transparent": False,
        "savefig.bbox": "standard",
        "savefig.format": "pdf",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "svg.hashsalt": "tk-series",
        # Type
        "font.family": "sans-serif",
        "font.sans-serif": chain,
        "font.size": FONT_SIZES_PT["label"],
        "text.color": INK,
        "axes.titlesize": FONT_SIZES_PT["label"],
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 4.0,
        "axes.labelsize": FONT_SIZES_PT["label"],
        "axes.labelcolor": INK,
        "axes.labelpad": 3.0,
        "axes.unicode_minus": True,
        "axes.formatter.useoffset": False,
        "axes.formatter.limits": (-4, 5),
        "mathtext.fontset": "custom",
        "mathtext.rm": family,
        "mathtext.sf": family,
        "mathtext.it": family + ":italic",
        "mathtext.bf": family + ":bold",
        "mathtext.default": "it",
        "mathtext.fallback": "stixsans",
        # Frame and grid
        "axes.facecolor": PAPER,
        "axes.edgecolor": SLATEDEEP,
        "axes.linewidth": LINE_WIDTHS_PT["axis"],
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.grid.which": "major",
        "axes.xmargin": 0.0,
        "axes.ymargin": 0.04,
        "axes.prop_cycle": tk_cycler(),
        "grid.color": GRID,
        "grid.linewidth": LINE_WIDTHS_PT["grid"],
        "grid.linestyle": (0, GRID_DASH),
        "grid.alpha": 1.0,
        # Ticks: outward, short, slate
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.size": LINE_WIDTHS_PT["tick_length"],
        "ytick.major.size": LINE_WIDTHS_PT["tick_length"],
        "xtick.major.width": LINE_WIDTHS_PT["tick"],
        "ytick.major.width": LINE_WIDTHS_PT["tick"],
        "xtick.minor.size": 1.8,
        "ytick.minor.size": 1.8,
        "xtick.minor.width": 0.5,
        "ytick.minor.width": 0.5,
        "xtick.minor.visible": False,
        "ytick.minor.visible": False,
        "xtick.major.pad": 2.5,
        "ytick.major.pad": 2.5,
        "xtick.color": SLATEDEEP,
        "ytick.color": SLATEDEEP,
        "xtick.labelcolor": SLATEDEEP,
        "ytick.labelcolor": SLATEDEEP,
        "xtick.labelsize": FONT_SIZES_PT["tick"],
        "ytick.labelsize": FONT_SIZES_PT["tick"],
        # Legends (prefer direct labels)
        "legend.frameon": False,
        "legend.fontsize": FONT_SIZES_PT["legend"],
        "legend.title_fontsize": FONT_SIZES_PT["legend"],
        "legend.labelcolor": INK,
        "legend.handlelength": 2.8,
        "legend.handletextpad": 0.6,
        "legend.labelspacing": 0.35,
        "legend.borderaxespad": 0.3,
        "legend.borderpad": 0.0,
        "legend.columnspacing": 1.4,
        # Lines and patches
        "lines.linewidth": LINE_WIDTHS_PT["data"],
        "lines.markersize": 3.5,
        "lines.markeredgewidth": 0.6,
        "lines.solid_capstyle": "butt",
        "lines.dash_capstyle": "butt",
        "lines.solid_joinstyle": "round",
        "lines.dash_joinstyle": "round",
        "lines.scale_dashes": False,
        "lines.dashed_pattern": TK_DASHES["vermilion"],
        "lines.dotted_pattern": TK_DASHES["green"],
        "lines.dashdot_pattern": TK_DASHES["mauve"],
        "patch.linewidth": LINE_WIDTHS_PT["axis"],
        "patch.edgecolor": INK,
        "hatch.color": SLATE,
        "hatch.linewidth": LINE_WIDTHS_PT["leader"],
        "errorbar.capsize": 0.0,
        "contour.linewidth": LINE_WIDTHS_PT["axis"],
        "image.cmap": "tk_sequential",
    }


def _add_font_dir(font_manager, font_dir):
    if not os.path.isdir(font_dir):
        warnings.warn("TK_FONT_DIR is not a directory; ignored.", TkStyleWarning, stacklevel=4)
        return
    add = getattr(font_manager.fontManager, "addfont", None)
    if add is None:
        warnings.warn("This matplotlib cannot add fonts at run time (needs 3.2 or later).",
                      TkStyleWarning, stacklevel=4)
        return
    for name in sorted(os.listdir(font_dir)):
        if name.lower().endswith((".ttf", ".otf")):
            try:
                add(os.path.join(font_dir, name))
            except (OSError, RuntimeError, ValueError):
                pass


def _resolve_font_family(font_dir=None, strict=None):
    from matplotlib import font_manager
    if strict is None:
        strict = os.environ.get("TK_STRICT_FONTS", "") not in ("", "0")
    font_dir = font_dir or os.environ.get("TK_FONT_DIR")
    if font_dir:
        _add_font_dir(font_manager, font_dir)
    available = {f.name for f in font_manager.fontManager.ttflist}
    for family in FONT_CHAIN:
        if family in available:
            if family != FONT_CHAIN[0]:
                msg = ("Inter not found; figure text falls back to %s. Install the "
                       "Inter .ttf files or set TK_FONT_DIR." % family)
                if strict:
                    raise RuntimeError(msg)
                warnings.warn(msg, TkStyleWarning, stacklevel=3)
            return family
    msg = "No font from the tk chain is available; using matplotlib's default sans."
    if strict:
        raise RuntimeError(msg)
    warnings.warn(msg, TkStyleWarning, stacklevel=3)
    return "DejaVu Sans"


def _set_rcparams(target, rc):
    skipped = []
    for key, value in rc.items():
        if key not in target:
            skipped.append(key)
            continue
        try:
            target[key] = value
        except (KeyError, ValueError, TypeError):
            skipped.append(key)
    essential = [k for k in skipped if k not in _OPTIONAL_KEYS]
    if essential:
        warnings.warn("rcParams not applied by this matplotlib: " + ", ".join(essential),
                      TkStyleWarning, stacklevel=3)
    return skipped


def apply_tk_style(font_dir=None, strict=None):
    """Install the house rcParams globally and register the tk colormaps.
    Returns the font family used for figure text."""
    import matplotlib
    family = _resolve_font_family(font_dir, strict)
    register_tk_colormaps()
    _set_rcparams(matplotlib.rcParams, tk_rcparams(family))
    _STATE["family"] = family
    return family


@contextlib.contextmanager
def tk_style(font_dir=None, strict=None):
    """Scoped house style; rcParams are restored on exit. Yields the family."""
    import matplotlib
    family = _resolve_font_family(font_dir, strict)
    register_tk_colormaps()
    with matplotlib.rc_context():
        _set_rcparams(matplotlib.rcParams, tk_rcparams(family))
        _STATE["scoped"] += 1
        try:
            yield family
        finally:
            _STATE["scoped"] -= 1


def tk_colormaps():
    """The tk colormaps as {name: Colormap}, including the _r variants.
    NaN (no data) renders as paper: outline the geometry so that no data is
    never mistaken for a value."""
    from matplotlib.colors import ListedColormap
    maps = {}
    specs = (("tk_sequential", TK_SEQUENTIAL_STOPS),
             ("tk_neutral", TK_NEUTRAL_STOPS),
             ("tk_diverging", TK_DIVERGING_STOPS),
             ("tk_signed_distance", TK_DIVERGING_STOPS))
    for name, stops in specs:
        maps[name] = ListedColormap(lab_ramp(stops, 256), name=name)
    maps["tk_categorical"] = ListedColormap([TK_PALETTE[c] for c in TK_CYCLE], name="tk_categorical")
    for name in list(maps):
        cmap = maps[name]
        if hasattr(cmap, "with_extremes"):
            cmap = cmap.with_extremes(bad=(1.0, 1.0, 1.0, 0.0))
        else:
            cmap.set_bad((1.0, 1.0, 1.0, 0.0))
        maps[name] = cmap
        maps[name + "_r"] = cmap.reversed()
    return maps


def register_tk_colormaps():
    """Register the tk colormaps with matplotlib (idempotent)."""
    import matplotlib
    maps = tk_colormaps()
    registry = getattr(matplotlib, "colormaps", None)
    for name, cmap in maps.items():
        if registry is not None and hasattr(registry, "register"):
            if name not in registry:
                registry.register(cmap, name=name)
        else:  # matplotlib older than 3.5
            from matplotlib import cm
            try:
                cm.get_cmap(name)
            except ValueError:
                cm.register_cmap(name=name, cmap=cmap)
    return maps


def figure_width(width):
    """'text' -> 4.6 in, 'wide' -> 6.5 in; numbers pass through (warned)."""
    if width == "text":
        return TEXT_WIDTH_IN
    if width == "wide":
        return WIDE_WIDTH_IN
    w = float(width)
    if not any(abs(w - t) < 1e-3 for t in (TEXT_WIDTH_IN, WIDE_WIDTH_IN)):
        warnings.warn("Figure width %.3f in is neither 4.6 in (text) nor 6.5 in (wide)." % w,
                      TkStyleWarning, stacklevel=3)
    return w


def tk_figure(width="text", height=None, aspect=None, nrows=1, ncols=1, **subplots_kw):
    """plt.subplots at a house width. Height defaults to the golden section
    of the text width, or 2:1 for wide figures. Applies the style if needed."""
    import matplotlib.pyplot as plt
    if _STATE["family"] is None and not _STATE["scoped"]:
        apply_tk_style()
    w = figure_width(width)
    if height is None:
        if aspect is None:
            aspect = GOLDEN if w < WIDE_WIDTH_IN - 1e-3 else 0.5
        height = w * aspect
    return plt.subplots(nrows, ncols, figsize=(w, height), **subplots_kw)


def _settle_layout(fig):
    draw = getattr(fig, "draw_without_rendering", None)
    if draw is not None:
        draw()
    else:
        fig.canvas.draw()


def _label_colour(line, mode):
    if mode == "ink":
        return INK
    from matplotlib.colors import to_hex
    c = to_hex(line.get_color()).upper()
    return c if wcag_contrast(c) >= 4.5 else INK


def direct_label_lines(ax, lines=None, labels=None, min_gap_pt=None, pad_pt=4.0,
                       leader=True, colour="ink", fontsize=None):
    """Label lines at their right-hand ends instead of with a legend.

    Labels are spread vertically (least displacement, at least `min_gap_pt`
    apart) and joined to their line by a 0.4 pt hairline when moved. Text is
    ink; colour="series" uses the line colour only where it reaches 4.5:1.
    Call after limits are final and before save_tk_fig. Returns the labels.
    """
    import numpy as np
    fig = ax.figure
    if lines is None:
        lines = [ln for ln in ax.get_lines() if not ln.get_label().startswith("_")]
    lines = list(lines)
    labels = [ln.get_label() for ln in lines] if labels is None else list(labels)
    if len(labels) != len(lines):
        raise ValueError("lines and labels differ in length")
    if fontsize is None:
        fontsize = FONT_SIZES_PT["label"]
    if min_gap_pt is None:
        min_gap_pt = 1.2 * fontsize
    if not lines:
        return []
    _settle_layout(fig)
    px_to_pt = 72.0 / fig.dpi
    x0, x1 = sorted(ax.get_xlim())
    anchors = []
    for ln, text in zip(lines, labels):
        x = np.asarray(ln.get_xdata(), dtype=float)
        y = np.asarray(ln.get_ydata(), dtype=float)
        ok = np.isfinite(x) & np.isfinite(y) & (x >= x0) & (x <= x1)
        if not ok.any():
            continue
        idx = np.flatnonzero(ok)
        i = idx[np.argmax(x[idx])]
        xd, yd = float(x[i]), float(y[i])
        y_pt = float(ax.transData.transform((xd, yd))[1]) * px_to_pt
        anchors.append((y_pt, xd, yd, ln, text))
    placed = spread_labels([a[0] for a in anchors], min_gap_pt)
    out = []
    for (y_pt, xd, yd, ln, text), p in zip(anchors, placed):
        dy = p - y_pt
        arrow = None
        if leader and abs(dy) > 1.0:
            arrow = dict(arrowstyle="-", color=SLATEDEEP, lw=LINE_WIDTHS_PT["leader"],
                         shrinkA=1.0, shrinkB=1.0, relpos=(0.0, 0.5))
        out.append(ax.annotate(text, xy=(xd, yd), xycoords="data",
                               xytext=(pad_pt, dy), textcoords="offset points",
                               ha="left", va="center", fontsize=fontsize,
                               color=_label_colour(ln, colour),
                               arrowprops=arrow, annotation_clip=False))
    return out


def label_line_end(ax, line, text=None, **kwargs):
    """Direct label for a single line; see direct_label_lines."""
    labels = [line.get_label() if text is None else text]
    res = direct_label_lines(ax, [line], labels, **kwargs)
    return res[0] if res else None


def tk_annotate(ax, text, xy, offset=(18.0, 12.0), snap=True, dot=True,
                fontsize=None, coords="data"):
    """Callout: 1.6 pt ink dot at xy, 0.4 pt slatedeep leader, ink label.
    `offset` is in points and snaps to a house angle unless snap=False.
    `coords` is "data" or "axes fraction"."""
    dx, dy = snap_leader(*offset) if snap else (float(offset[0]), float(offset[1]))
    ha = "left" if dx >= 0 else "right"
    ann = ax.annotate(text, xy=xy, xycoords=coords, xytext=(dx, dy),
                      textcoords="offset points", ha=ha, va="center",
                      fontsize=fontsize or FONT_SIZES_PT["label"], color=INK,
                      arrowprops=dict(arrowstyle="-", color=SLATEDEEP,
                                      lw=LINE_WIDTHS_PT["leader"], shrinkA=1.5, shrinkB=0.0,
                                      relpos=(0.0 if ha == "left" else 1.0, 0.5)),
                      annotation_clip=False)
    if dot:
        transform = ax.transAxes if coords == "axes fraction" else ax.transData
        ax.plot([xy[0]], [xy[1]], linestyle="none", marker="o",
                markersize=LINE_WIDTHS_PT["dot"], markeredgewidth=0.0, color=INK,
                transform=transform, clip_on=False, zorder=5)
    return ann


def tk_panel_label(ax, letter, dx_pt=0.0, dy_pt=6.0):
    """Bold lowercase panel letter above the top-left corner of the axes."""
    from matplotlib.transforms import ScaledTranslation
    trans = ax.transAxes + ScaledTranslation(dx_pt / 72.0, dy_pt / 72.0, ax.figure.dpi_scale_trans)
    return ax.text(0.0, 1.0, letter, transform=trans, ha="left", va="bottom",
                   fontsize=FONT_SIZES_PT["panel"], fontweight="bold", color=INK)


def tk_colorbar(mappable, ax, label=None, ticks=None, aspect=28, pad=0.03, **kwargs):
    """Thin, frameless colorbar with short slate ticks."""
    import matplotlib
    with matplotlib.rc_context({"axes.grid": False}):
        cb = ax.figure.colorbar(mappable, ax=ax, aspect=aspect, pad=pad, ticks=ticks, **kwargs)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=2.0, width=0.5, color=SLATEDEEP,
                      labelsize=FONT_SIZES_PT["tick"], labelcolor=SLATEDEEP)
    if label:
        cb.set_label(label, fontsize=FONT_SIZES_PT["label"], color=INK)
    return cb


def symmetric_limits(values=None, limit=None):
    """(-v, v) for a diverging map: v = |limit|, or max |finite value|."""
    if limit is not None:
        v = abs(float(limit))
    else:
        import numpy as np
        a = np.asarray(values, dtype=float)
        a = a[np.isfinite(a)]
        if a.size == 0:
            raise ValueError("no finite values")
        v = float(np.max(np.abs(a)))
    if v == 0.0:
        raise ValueError("all values are zero; choose limits explicitly")
    return (-v, v)


def _save_png_rgb(fig, path, dpi):
    try:
        from PIL import Image, PngImagePlugin
    except ImportError:
        fig.savefig(path, format="png", dpi=dpi, facecolor=PAPER, transparent=False,
                    metadata={"Software": CREATOR})
        return
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor=PAPER, transparent=False)
    buf.seek(0)
    with Image.open(buf) as im:
        rgba = im.convert("RGBA")
    flat = Image.alpha_composite(Image.new("RGBA", rgba.size, (255, 255, 255, 255)), rgba)
    info = PngImagePlugin.PngInfo()
    info.add_text("Software", CREATOR)
    flat.convert("RGB").save(path, format="PNG", dpi=(dpi, dpi), pnginfo=info)


def save_tk_fig(fig, out_stem, formats=("pdf", "png"), dpi=MIN_DPI, check_width=True):
    """Save `fig` as <out_stem>.<fmt> for each format; returns the paths.

    The figure is saved at its exact size (no tight bounding box), on white,
    with no timestamps in the metadata. PNG is flattened to RGB.
    """
    out_stem = os.fspath(out_stem)
    root, ext = os.path.splitext(out_stem)
    if ext.lower() in (".pdf", ".png", ".svg"):
        out_stem, formats = root, (ext[1:].lower(),)
    formats = tuple(f.lower() for f in formats)
    if any(f in ("jpg", "jpeg") for f in formats):
        raise ValueError("JPEG is not allowed for series figures; use PDF or PNG.")
    if dpi < MIN_DPI and any(f != "pdf" and f != "svg" for f in formats):
        raise ValueError("Raster figures need at least %d dpi." % MIN_DPI)
    if check_width:
        w = fig.get_size_inches()[0]
        if not any(abs(w - t) < 1e-3 for t in (TEXT_WIDTH_IN, WIDE_WIDTH_IN)):
            warnings.warn("Figure is %.3f in wide; series figures are 4.6 in or 6.5 in." % w,
                          TkStyleWarning, stacklevel=2)
    parent = os.path.dirname(out_stem)
    if parent:
        os.makedirs(parent, exist_ok=True)
    paths = []
    for fmt in formats:
        path = "%s.%s" % (out_stem, fmt)
        if fmt == "png":
            _save_png_rgb(fig, path, dpi)
        elif fmt == "pdf":
            fig.savefig(path, format="pdf", dpi=dpi, facecolor=PAPER, transparent=False,
                        metadata={"Creator": CREATOR, "CreationDate": None})
        elif fmt == "svg":
            fig.savefig(path, format="svg", dpi=dpi, facecolor=PAPER, transparent=False,
                        metadata={"Creator": CREATOR, "Date": None})
        else:
            raise ValueError("Unsupported format %r" % fmt)
        paths.append(path)
    return paths


# ---------------------------------------------------------------------------
# Audit: recompute every colour claim in the design system (stdlib only)
# ---------------------------------------------------------------------------
_SHARMA_PAIRS = (  # Sharma, Wu and Dalal (2005), test pairs 1 and 17
    ((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
    ((50.0, 2.5, 0.0), (73.0, 25.0, -18.0), 27.1492),
)
_EXPECTED_CONTRAST = {
    "ink": 17.93, "slatedeep": 10.23, "slate": 4.84, "hair": 1.57, "grid": 1.25,
    "tint": 1.06, "paper": 1.00, "cobalt": 7.13, "amber": 3.04, "amberdeep": 5.64,
    "vermilion": 4.43, "green": 4.28, "sky": 2.56, "mauve": 3.87,
}
_TEXT_TOKENS = ("ink", "slatedeep", "slate", "cobalt", "amberdeep")
_EXPECTED_ON_TINT = {"ink": 16.87, "slatedeep": 9.63, "slate": 4.55, "cobalt": 6.71}
_EXPECTED_VS_GRID = {"cobalt": 5.70, "vermilion": 3.53, "green": 3.41, "mauve": 3.09,
                     "sky": 2.04, "amber": 2.42, "slate": 3.86}
_EXPECTED_CYCLE_MIN = {
    2: (44.5, None), 3: (15.1, ("cobalt", "green", "tritan")),
    4: (12.1, ("vermilion", "mauve", "tritan")), 5: (12.1, None),
    6: (8.5, ("vermilion", "amber", "deutan")), 7: (5.2, ("mauve", "slate", "protan")),
    8: (5.2, None),
}
_EXPECTED_OKABE_ITO_MIN = {3: 12.4, 4: 12.4, 5: 12.1, 6: 10.9}
_EXPECTED_OI_TO_TK = (("blue", "cobalt", 10.8), ("vermilion", "vermilion", 7.5),
                      ("bluishgreen", "green", 7.2), ("orange", "amber", 9.2),
                      ("skyblue", "sky", 4.3), ("reddishpurple", "mauve", 6.4))
_EXPECTED_SEQ_ADJ = (8.4, 8.3, 8.7, 9.3, 10.7, 9.8, 6.3, 5.7)
_EXPECTED_DIV_ADJ_RANGE = (10.1, 13.8)
_EXPECTED_NEUTRAL_L = (96.5, 90.9, 83.0, 72.1)


class _Audit(object):
    def __init__(self, out):
        self.out = out
        self.n = 0
        self.failures = []

    def section(self, title):
        self.out.write("\n%s\n" % title)

    def check(self, ok, line):
        self.n += 1
        if not ok:
            self.failures.append(line)
        self.out.write("  %-4s  %s\n" % ("ok" if ok else "FAIL", line))
        return ok

    def note(self, line):
        self.out.write("        %s\n" % line)


def _near(value, expected, decimals):
    return abs(value - expected) <= 0.5 * 10 ** (-decimals) + 1e-9


def _parse_dashes(spec):
    return tuple(float(x) for x in re.findall(r"(?:on|off) ([0-9.]+)pt", spec))


def _audit_sty(a, sty_text):
    colours = {m.group(1)[2:]: m.group(2).upper() for m in re.finditer(
        r"\\definecolor\{(tk[a-z]+)\}\{HTML\}\{([0-9A-Fa-f]{6})\}", sty_text)}
    a.check(colours == {k: v.lstrip("#") for k, v in TK_PALETTE.items()},
            "14 \\definecolor values match TK_PALETTE (%d found)" % len(colours))
    block = re.search(r"\\pgfplotscreateplotcyclelist\{tk\}\{(.*?)\n\}", sty_text, re.S)
    cycle = []
    if block:
        for m in re.finditer(r"(tk[a-z]+),(solid|dash pattern=([^\\]*))\\\\", block.group(1)):
            cycle.append((m.group(1)[2:], () if m.group(2) == "solid" else _parse_dashes(m.group(3))))
    a.check(cycle == [(c, TK_DASHES[c]) for c in TK_CYCLE],
            "pgfplots cycle list 'tk' matches TK_CYCLE and TK_DASHES (%d entries)" % len(cycle))
    tw = re.search(r"textwidth=([0-9.]+)in", sty_text)
    outset = re.search(r"\\setlength\\tkoutset\{([0-9.]+)in\}", sty_text)
    lm = re.search(r"left=([0-9.]+)in,right=([0-9.]+)in", sty_text)
    csep = re.search(r"columnsep=([0-9.]+)pt", sty_text)
    if lm and csep:
        full_w = 8.5 - float(lm.group(1)) - float(lm.group(2))
        col_w = (full_w - float(csep.group(1)) / 72.27) / 2.0
        ok = _near(full_w, JOURNAL_FULL_WIDTH_IN, 2) and _near(col_w, JOURNAL_COL_WIDTH_IN, 2)
        a.check(ok, "geometry: two-column journal %.2f in full (%.2f in col, %.2f in margins)" % (
            full_w, col_w, float(lm.group(1))))
    else:
        ok = bool(tw and outset) and _near(float(tw.group(1)), TEXT_WIDTH_IN, 3) and \
            _near(float(tw.group(1)) + 2 * float(outset.group(1)), WIDE_WIDTH_IN, 3)
        a.check(ok, "geometry: text %s in, wide tier %s in" % (
            tw.group(1) if tw else "?",
            ("%.2f" % (float(tw.group(1)) + 2 * float(outset.group(1)))) if (tw and outset) else "?"))
    pairs = (
        (r"every axis plot/\.append style=\{line width=([0-9.]+)pt\}", "data", "data line"),
        (r"axis line style=\{[^}]*line width=([0-9.]+)pt\}", "axis", "axis line"),
        (r"major tick length=([0-9.]+)pt", "tick_length", "tick length"),
        (r"tk leader/\.style=\{[^}]*line width=([0-9.]+)pt\}", "leader", "leader"),
        (r"tk dot/\.style=\{[^}]*minimum size=([0-9.]+)pt\}", "dot", "callout dot"),
    )
    for pattern, key, what in pairs:
        m = re.search(pattern, sty_text)
        a.check(bool(m) and _near(float(m.group(1)), LINE_WIDTHS_PT[key], 2),
                "%s %s pt in both files" % (what, m.group(1) if m else "?"))
    g = re.search(r"major grid style=\{draw=(tk[a-z]+), line width=([0-9.]+)pt, "
                  r"dash pattern=(on [0-9.]+pt off [0-9.]+pt)\}", sty_text)
    a.check(bool(g) and g.group(1) == "tkgrid" and _near(float(g.group(2)), LINE_WIDTHS_PT["grid"], 2)
            and _parse_dashes(g.group(3)) == GRID_DASH,
            "grid: tkgrid, %s pt, dash on 2 off 2" % (g.group(2) if g else "?"))


def run_audit(out=None):
    """Recompute every colour number quoted in the design system and check
    the companion files. Returns 0 when everything holds, 1 otherwise."""
    out = out or sys.stdout
    a = _Audit(out)
    here = os.path.dirname(os.path.abspath(__file__))
    out.write("tk_plot_style %s audit (stdlib only)\n" % __version__)

    a.section("CIEDE2000 against Sharma, Wu and Dalal (2005) test data")
    for lab1, lab2, want in _SHARMA_PAIRS:
        got = _de2000(lab1, lab2)
        a.check(abs(got - want) < 1e-3, "dE00 = %.4f (published %.4f)" % (got, want))

    a.section("Machado, Oliveira and Fernandes (2009) matrices: each row sums to 1")
    for kind, m in _MACHADO.items():
        sums = [sum(row) for row in m]
        a.check(all(abs(s - 1.0) < 1e-5 for s in sums),
                "%-6s %s" % (kind, " ".join("%.6f" % s for s in sums)))

    a.section("WCAG 2.1 contrast on white (text 4.5:1, SC 1.4.3; graphics 3:1, SC 1.4.11)")
    for name, hx in TK_PALETTE.items():
        c = wcag_contrast(hx)
        role = "text" if name in _TEXT_TOKENS else ""
        ok = _near(c, _EXPECTED_CONTRAST[name], 2) and (c >= 4.5 if role else True)
        a.check(ok, "%-10s %s  %5.2f:1  %s" % (name, hx, c, role))
    a.check(wcag_contrast(TK_PALETTE["sky"]) < 3.0,
            "sky stays below 3:1, so it is documented as never used alone")

    a.section("Contrast on the invariant tint (#F7F8FA)")
    for name, want in _EXPECTED_ON_TINT.items():
        c = wcag_contrast(TK_PALETTE[name], TINT)
        a.check(_near(c, want, 2) and c >= 4.5, "%-10s %5.2f:1" % (name, c))

    a.section("Data colours against the grid colour (#E2E6EC)")
    for name, want in _EXPECTED_VS_GRID.items():
        c = wcag_contrast(TK_PALETTE[name], GRID)
        a.check(_near(c, want, 2), "%-10s %5.2f:1" % (name, c))

    a.section("Worst-case dE00 of the first k series (normal, protan, deutan, tritan)")
    for k in range(2, 9):
        d, p, q, kind = cvd_min_distance(TK_CYCLE[:k])
        want, pair = _EXPECTED_CYCLE_MIN[k]
        ok = _near(d, want, 1) and (pair is None or ({p, q} == set(pair[:2]) and kind == pair[2]))
        a.check(ok, "k=%d  %5.1f  %s/%s under %s" % (k, d, p, q, kind))
    for k in range(3, 7):
        d, p, q, kind = cvd_min_distance(tuple(OKABE_ITO)[:k], OKABE_ITO)
        a.check(_near(d, _EXPECTED_OKABE_ITO_MIN[k], 1),
                "Okabe-Ito first %d (reference)  %5.1f  %s/%s under %s" % (k, d, p, q, kind))
    for oi, tk, want in _EXPECTED_OI_TO_TK:
        d = delta_e2000(OKABE_ITO[oi], TK_PALETTE[tk])
        a.check(_near(d, want, 1), "Okabe-Ito %-13s -> %-9s dE00 %4.1f" % (oi, tk, d))

    a.section("Colormaps")
    seq_l = [hex_to_lab(h)[0] for h in TK_SEQUENTIAL_STOPS]
    a.check(all(seq_l[i] > seq_l[i + 1] for i in range(len(seq_l) - 1))
            and _near(seq_l[0], 100.0, 1) and abs(seq_l[-1] - 22.0) < 0.5,
            "tk_sequential L* monotonic, %.1f to %.1f" % (seq_l[0], seq_l[-1]))
    adj = [delta_e2000(TK_SEQUENTIAL_STOPS[i], TK_SEQUENTIAL_STOPS[i + 1])
           for i in range(len(TK_SEQUENTIAL_STOPS) - 1)]
    a.check(all(_near(x, w, 1) for x, w in zip(adj, _EXPECTED_SEQ_ADJ)),
            "tk_sequential adjacent dE00 " + " ".join("%.1f" % x for x in adj))
    div_l = [hex_to_lab(h)[0] for h in TK_DIVERGING_STOPS]
    mid = len(div_l) // 2
    mono = (all(div_l[i] < div_l[i + 1] for i in range(mid))
            and all(div_l[i] > div_l[i + 1] for i in range(mid, len(div_l) - 1)))
    sym = max(abs(div_l[i] - div_l[-1 - i]) for i in range(mid))
    a.check(mono and _near(div_l[mid], 100.0, 1) and _near(div_l[0], 37.4, 1)
            and _near(div_l[-1], 37.3, 1) and sym < 0.5,
            "tk_diverging L* %.1f .. %.1f .. %.1f, mirrored stops within %.2f"
            % (div_l[0], div_l[mid], div_l[-1], sym))
    dadj = [delta_e2000(TK_DIVERGING_STOPS[i], TK_DIVERGING_STOPS[i + 1])
            for i in range(len(TK_DIVERGING_STOPS) - 1)]
    a.check(_near(min(dadj), _EXPECTED_DIV_ADJ_RANGE[0], 1) and _near(max(dadj), _EXPECTED_DIV_ADJ_RANGE[1], 1),
            "tk_diverging adjacent dE00 %.1f to %.1f" % (min(dadj), max(dadj)))
    ramp = lab_ramp(TK_SEQUENTIAL_STOPS, 256)
    a.check(len(ramp) == 256 and all(0.0 <= c <= 1.0 for rgb in ramp for c in rgb)
            and "".join("%02X" % round(c * 255) for c in ramp[0]) == TK_SEQUENTIAL_STOPS[0]
            and "".join("%02X" % round(c * 255) for c in ramp[-1]) == TK_SEQUENTIAL_STOPS[-1],
            "256-entry CIELAB ramp in gamut, endpoints exact")

    a.section("Plate tone ramps (light to dark)")
    for name, tones in TK_PLATE_TONES.items():
        ls = [hex_to_lab(h)[0] for h in tones]
        ok = all(ls[i] > ls[i + 1] for i in range(len(ls) - 1))
        if name == "neutral":
            ok = ok and all(_near(x, w, 1) for x, w in zip(ls, _EXPECTED_NEUTRAL_L))
        a.check(ok, "%-8s L* %s" % (name, " ".join("%.1f" % x for x in ls)))

    a.section("Dash patterns and layout helpers")
    longest = max(sum(d) for d in TK_DASHES.values())
    a.check(longest <= 2.8 * FONT_SIZES_PT["legend"],
            "longest dash cycle %.1f pt fits a legend handle of %.1f pt" % (longest, 2.8 * FONT_SIZES_PT["legend"]))
    a.check(all(len(d) % 2 == 0 for d in TK_DASHES.values()), "every dash pattern is on/off pairs")
    got = spread_labels([0.0, 1.0, 2.0, 30.0], 8.0)
    a.check(all(abs(x - w) < 1e-9 for x, w in zip(got, (-7.0, 1.0, 9.0, 30.0))),
            "spread_labels([0, 1, 2, 30], 8) = %s" % ", ".join("%g" % x for x in got))
    sx, sy = snap_leader(16.0, 12.0)
    a.check(abs(sx - 10.0 * math.sqrt(3.0)) < 1e-9 and abs(sy - 10.0) < 1e-9,
            "snap_leader(16, 12) = (%.4f, %.4f), 30 degrees" % (sx, sy))

    a.section("Companion files")
    sty = os.path.join(here, "tk_series.sty")
    if os.path.isfile(sty):
        with io.open(sty, encoding="utf-8") as fh:
            _audit_sty(a, fh.read())
    else:
        a.note("tk_series.sty not found next to this script; skipped")
    spec = os.path.join(here, "cad_plate_spec.md")
    if os.path.isfile(spec):
        with io.open(spec, encoding="utf-8") as fh:
            text = fh.read().upper()
        hexes = [h for tones in TK_PLATE_TONES.values() for h in tones]
        hexes += list(TK_SEQUENTIAL_STOPS) + list(TK_DIVERGING_STOPS)
        missing = [h for h in hexes if h not in text]
        a.check(not missing, "cad_plate_spec.md quotes every tone and colormap stop"
                + ("" if not missing else " (missing %s)" % ", ".join(missing)))
    else:
        a.note("cad_plate_spec.md not found next to this script; skipped")

    out.write("\n%d checks, %d failed\n" % (a.n, len(a.failures)))
    return 0 if not a.failures else 1


# ---------------------------------------------------------------------------
# Demo: specimen figures built from closed-form expressions only
# ---------------------------------------------------------------------------
def _demo(out_dir):
    import matplotlib
    matplotlib.use("Agg")
    import numpy as np
    import matplotlib.pyplot as plt

    family = apply_tk_style()
    written = []
    minus = "\u2212"

    # 1. Minimum-jerk profile, text width. s = 10t^3 - 15t^4 + 6t^5.
    tau = np.linspace(0.0, 1.0, 501)
    s = 10 * tau ** 3 - 15 * tau ** 4 + 6 * tau ** 5
    v = 30 * tau ** 2 * (1 - tau) ** 2
    fig, ax = tk_figure("text")
    ax.plot(tau, s, label="position $s$")
    ax.plot(tau, v, label="velocity $s'$")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 2.1)
    ax.set_xticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0", "0.25", "0.5", "0.75", "1"])
    ax.set_yticks([0.0, 0.5, 1.0, 1.5, 1.875])
    ax.set_yticklabels(["0", "0.5", "1", "1.5", "15/8"])
    ax.set_xlabel(r"normalised time $\tau = t/T$")
    ax.set_ylabel("normalised value")
    tk_annotate(ax, r"peak at $\tau$ = 1/2", (0.5, 1.875), offset=(16.0, 12.0))
    direct_label_lines(ax)
    written += save_tk_fig(fig, os.path.join(out_dir, "tk-specimen-minjerk"))
    plt.close(fig)

    # 2. Two-link arm fields, wide: manipulability and reach margin.
    l1, l2, lim, n = 1.0, 0.6, 1.8, 1001
    g = np.linspace(-lim, lim, n)
    X, Y = np.meshgrid(g, g)
    R = np.hypot(X, Y)
    c2 = (R ** 2 - l1 ** 2 - l2 ** 2) / (2 * l1 * l2)
    reach = np.abs(c2) <= 1.0
    manip = np.full_like(R, np.nan)
    manip[reach] = l1 * l2 * np.sqrt(1.0 - c2[reach] ** 2)
    margin = np.minimum(R - (l1 - l2), (l1 + l2) - R)
    fig, (ax_a, ax_b) = tk_figure("wide", ncols=2)
    extent = (-lim, lim, -lim, lim)
    for axis in (ax_a, ax_b):
        axis.grid(False)
        axis.set_aspect("equal")
        axis.set_xticks([-1.5, 0.0, 1.5])
        axis.set_yticks([-1.5, 0.0, 1.5])
        axis.set_xticklabels([minus + "1.5", "0", "1.5"])
        axis.set_yticklabels([minus + "1.5", "0", "1.5"])
        axis.set_xlabel("$x$")
        axis.set_ylabel("$y$")
    im_a = ax_a.imshow(manip, extent=extent, origin="lower", cmap="tk_sequential",
                       vmin=0.0, vmax=l1 * l2, interpolation="nearest")
    ax_a.contour(X, Y, R, levels=[l1 - l2, l1 + l2], colors=SLATEDEEP,
                 linewidths=LINE_WIDTHS_PT["leader"])
    tk_colorbar(im_a, ax_a, label=r"manipulability $|\det J|$", ticks=[0.0, 0.2, 0.4, 0.6])
    vmin, vmax = symmetric_limits(limit=0.6)
    im_b = ax_b.imshow(margin, extent=extent, origin="lower", cmap="tk_signed_distance",
                       vmin=vmin, vmax=vmax, interpolation="nearest")
    ax_b.contour(X, Y, margin, levels=[0.0], colors=INK, linewidths=LINE_WIDTHS_PT["axis"])
    ax_b.contour(X, Y, margin, levels=[0.1], colors=SLATEDEEP, linewidths=LINE_WIDTHS_PT["grid"],
                 linestyles="dashed")
    tk_colorbar(im_b, ax_b, label="reach margin", ticks=[-0.6, -0.3, 0.0, 0.3, 0.6], extend="min")
    tk_panel_label(ax_a, "a")
    tk_panel_label(ax_b, "b")
    written += save_tk_fig(fig, os.path.join(out_dir, "tk-specimen-fields"))
    plt.close(fig)

    # 3. The eight-series cycle: colour plus dash, labelled at the line ends.
    fig, ax = tk_figure("text", aspect=0.5)
    x = np.array([0.0, 1.0])
    for k, name in enumerate(TK_CYCLE):
        ax.plot(x, np.full_like(x, float(len(TK_CYCLE) - k)), label="%d  %s" % (k + 1, name))
    ax.set_ylim(0.3, len(TK_CYCLE) + 0.7)
    ax.grid(False)
    ax.set_xticks([])
    ax.set_yticks([])
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    direct_label_lines(ax)
    written += save_tk_fig(fig, os.path.join(out_dir, "tk-specimen-cycle"))
    plt.close(fig)

    sys.stdout.write("figure font: %s\n" % family)
    for path in written:
        sys.stdout.write("wrote %s\n" % path)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Total Kinematics matplotlib house style.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--audit", action="store_true",
                       help="recompute every colour claim and check companion files (stdlib only)")
    group.add_argument("--demo", metavar="OUT_DIR",
                       help="render specimen figures into OUT_DIR (needs matplotlib, numpy)")
    args = parser.parse_args(argv)
    if args.audit:
        return run_audit()
    return _demo(args.demo)


if __name__ == "__main__":
    sys.exit(main())
