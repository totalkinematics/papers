"""Shared paths, house style, audit and sidecar helpers for the P05 figure scripts.

Every figure here is drawn with the Total Kinematics house style
(`_design_system/tk_plot_style.py`), imported through a path relative to this file.
Nothing in this module holds a workstation path: paths are resolved from `__file__`
at run time, and every path written to a sidecar is repository-relative (the papers
repository for paper files, the robot repository for robot files).

`save()` audits a figure before writing it:
  * every text colour is one of the house text colours (ink, slatedeep, slate,
    cobalt, amberdeep; white only on an ink badge);
  * every text size is 7 pt or larger;
  * no two text boxes overlap and no text leaves the canvas;
  * no text contains a workstation path.
Problems raise FigureAuditError, so a broken figure never reaches disk.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import sys
import warnings
from pathlib import Path

sys.dont_write_bytecode = True

SRC = Path(__file__).resolve().parent
FIG = SRC.parent                      # <paper>/figures
PAPER = FIG.parent                    # <papers repo>/vol2-tk1-humanoid/p05-tk1-cad-vdi2230
REPO = PAPER.parents[1]               # the papers repository root
DATA = FIG / "data"
DESIGN = REPO / "_design_system"
if str(DESIGN) not in sys.path:
    sys.path.insert(0, str(DESIGN))

os.environ.setdefault("MPLBACKEND", "Agg")


def _inter_dir() -> str | None:
    """Folder holding the Inter .ttf files, for TK_FONT_DIR (no literal paths)."""
    home = os.path.expanduser("~")
    for folder in (
        os.path.join(home, "Library", "Fonts"),
        os.path.join(os.sep, "Library", "Fonts"),
        os.path.join(home, ".fonts"),
        os.path.join(home, ".local", "share", "fonts"),
    ):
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

P = tk.TK_PALETTE
INK, SLATEDEEP, SLATE, HAIR, GRID = P["ink"], P["slatedeep"], P["slate"], P["hair"], P["grid"]
COBALT, AMBER, AMBERDEEP = P["cobalt"], P["amber"], P["amberdeep"]
VERMILION, GREEN, SKY, MAUVE = P["vermilion"], P["green"], P["sky"], P["mauve"]
TINT, PAPER_WHITE = P["tint"], P["paper"]
LW = tk.LINE_WIDTHS_PT
FS = tk.FONT_SIZES_PT

def tone(ramp: str, step: int) -> str:
    """A TK_PLATE_TONES entry as a '#RRGGBB' colour (the token table stores bare hex)."""
    return "#" + tk.TK_PLATE_TONES[ramp][step]


def blend_white(hex_color: str, alpha: float) -> str:
    """Pre-blend a house hex token with paper white so PDFs carry zero partial vector alpha."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    rb = round(r * alpha + 255 * (1.0 - alpha))
    gb = round(g * alpha + 255 * (1.0 - alpha))
    bb = round(b * alpha + 255 * (1.0 - alpha))
    return f"#{rb:02X}{gb:02X}{bb:02X}"


ROBOT_COMMIT = "744e8cc02dbf9c0f8e2f43c10afbf1364e660847"
ROBOT_SHORT = ROBOT_COMMIT[:7]
TEXT_COLOURS = {INK, SLATEDEEP, SLATE, COBALT, AMBERDEEP}

ENV_PREFIX = (
    "OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
    "MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 TK_FONT_DIR=<folder with Inter .ttf>"
)


class FigureAuditError(RuntimeError):
    """A figure failed the pre-save audit."""


# Rubric G3 (_design_system/visual_rubric.md, section 6): absolute, home-relative and drive-letter paths. The
# folder names are spelled from parts, so this source itself passes a plain-text scan for workstation roots.
G3_PATH = re.compile(r"""(^|[\s{(\["'=,/])(/(Users|Volumes|home|root|private|tmp|var|opt|mnt)/|~/|[A-Za-z]:[\\/])""", re.M)
WORKSTATION_ROOTS = tuple("/" + name + "/" for name in ("Users", "home")) + ("\\" + "Users" + "\\",)


def has_workstation_path(text: str) -> bool:
    """True when text holds a workstation root anywhere, or any path that rubric G3 rejects."""
    return any(root in text for root in WORKSTATION_ROOTS) or bool(G3_PATH.search(text))


def setup() -> str:
    """House style with TkStyleWarning promoted to an error. Returns the font family (must be Inter)."""
    warnings.simplefilter("error", tk.TkStyleWarning)
    family = tk.apply_tk_style()
    if family != "Inter":
        raise FigureAuditError(f"figure text resolved to {family!r}, not Inter")
    # The house rcParams leave mathtext.cal at matplotlib's 'cursive' default. The custom mathtext fontset
    # resolves every slot on first use, and on macOS 'cursive' finds a font whose weight does not match, which
    # logs a findfont warning. No figure here uses \mathcal, so that slot takes the house family too.
    matplotlib.rcParams["mathtext.cal"] = family
    return family


def rel(path: os.PathLike | str) -> str:
    """Path relative to the papers repository root, with forward slashes."""
    return Path(path).resolve().relative_to(REPO).as_posix()


def sha256(path: os.PathLike | str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def paper_source(path: os.PathLike | str, role: str) -> dict:
    """A sidecar source entry for a file in the papers repository."""
    return {"repo": "papers", "path": rel(path), "sha256": sha256(path), "role": role}


def tool_versions() -> dict:
    import numpy

    return {
        "python": platform.python_version(),
        "matplotlib": matplotlib.__version__,
        "numpy": numpy.__version__,
        "tk_plot_style": tk.__version__,
    }


def command_for(script: str, extra_env: str = "") -> str:
    env = ENV_PREFIX + (" " + extra_env if extra_env else "")
    return f"cd <papers repo> && {env} python {rel(SRC / script)}"


# --------------------------------------------------------------------------- audit
def text_box(t, renderer):
    """The box of a text's glyphs only (an Annotation's own extent also covers its leader)."""
    from matplotlib.text import Text

    return Text.get_window_extent(t, renderer)


def _texts(fig):
    from matplotlib.text import Text

    out = []
    seen = set()
    for ax in fig.axes:
        if not ax.get_visible() or not ax.axison:        # set_axis_off(): matplotlib draws no tick labels
            continue
        for axis in (ax.xaxis, ax.yaxis):
            if not axis.get_visible():
                continue
            for tick in axis._update_ticks():
                for lab in (tick.label1, tick.label2):
                    if lab.get_visible() and lab.get_text().strip():
                        out.append(lab)
                        seen.add(id(lab))
    tick_labels = set()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                tick_labels.add(id(tick.label1))
                tick_labels.add(id(tick.label2))
    for t in fig.findobj(Text):
        if id(t) in seen or id(t) in tick_labels:
            continue
        if not t.get_visible() or not t.get_text().strip():
            continue
        ax = t.axes
        if ax is not None and not ax.get_visible():
            continue
        out.append(t)
    return out


def audit(fig, allow_pairs: tuple = (), min_size: float = 7.0) -> list[str]:
    """Problems with the figure's text: colour, size, overlap, canvas bounds, paths."""
    from matplotlib.colors import to_hex

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    px_per_pt = fig.dpi / 72.0
    problems = []
    texts = _texts(fig)
    boxes = []
    for t in texts:
        s = t.get_text()
        if has_workstation_path(s):
            problems.append(f"workstation path in text {s!r}")
        colour = to_hex(t.get_color()).upper()
        bg_ok = colour == "#FFFFFF" and t.get_gid() == "badge"
        if colour not in TEXT_COLOURS and not bg_ok:
            problems.append(f"text {s!r} uses colour {colour}")
        if t.get_fontsize() < min_size - 1e-6:
            problems.append(f"text {s!r} is {t.get_fontsize():.1f} pt")
        bb = text_box(t, renderer)
        tol = 0.5
        if bb.x0 < -tol or bb.y0 < -tol or bb.x1 > W + tol or bb.y1 > H + tol:
            problems.append(f"text {s!r} leaves the canvas ({bb.x0:.1f},{bb.y0:.1f})-({bb.x1:.1f},{bb.y1:.1f}) of {W:.0f}x{H:.0f}")
        boxes.append((t, bb))
    allowed = {frozenset(p) for p in allow_pairs}
    pad = 0.25 * px_per_pt
    for i in range(len(boxes)):
        ti, bi = boxes[i]
        for j in range(i + 1, len(boxes)):
            tj, bj = boxes[j]
            if frozenset((ti.get_text(), tj.get_text())) in allowed:
                continue
            ox = min(bi.x1, bj.x1) - max(bi.x0, bj.x0)
            oy = min(bi.y1, bj.y1) - max(bi.y0, bj.y0)
            if ox > pad and oy > pad:
                problems.append(f"text overlap: {ti.get_text()!r} and {tj.get_text()!r}")
    return problems


THIN = "\u2009"                        # thin space between a value and its unit


def leader_label(ax, text: str, xy, angle_deg: float, length_pt: float, side: str = "left", frac: float = 0.5, *,
                 color: str = INK, size: float | None = None, gap_pt: float = 1.0, linespacing: float = 1.15,
                 xycoords="data"):
    """A label joined to `xy` by a straight 0.4 pt slatedeep leader at a house angle.

    The leader leaves `xy` at `angle_deg` (one of tk.LEADER_ANGLES_DEG) and meets the text box `length_pt`
    away, on its `side` ("left", "right", "bottom" or "top") at fraction `frac` along that side. `gap_pt`
    keeps the leader clear of a marker drawn at `xy`.
    """
    import math

    if round(angle_deg % 360.0, 6) not in {round(a, 6) for a in tk.LEADER_ANGLES_DEG}:
        raise FigureAuditError(f"leader angle {angle_deg} is not a house angle")
    fig = ax.figure
    size = size or FS["tick"]
    probe = fig.text(0, 0, text, fontsize=size, linespacing=linespacing)
    bb = probe.get_window_extent(fig.canvas.get_renderer())
    probe.remove()
    w_pt, h_pt = bb.width * 72.0 / fig.dpi, bb.height * 72.0 / fig.dpi
    a = math.radians(angle_deg)
    dx, dy = length_pt * math.cos(a), length_pt * math.sin(a)
    if side in ("bottom", "top"):
        ha, va = "left", side
        xytext, relpos = (dx - frac * w_pt, dy), (frac, 0.0 if side == "bottom" else 1.0)
    elif side in ("left", "right"):
        ha, va = side, "bottom"
        xytext, relpos = (dx, dy - frac * h_pt), (0.0 if side == "left" else 1.0, frac)
    else:
        raise ValueError(side)
    ann = ax.annotate(text, xy=xy, xycoords=xycoords, xytext=xytext, textcoords="offset points", ha=ha, va=va,
                      fontsize=size, color=color, linespacing=linespacing, annotation_clip=False,
                      arrowprops=dict(arrowstyle="-", color=SLATEDEEP, lw=LW["leader"], shrinkA=0.0,
                                      shrinkB=gap_pt, relpos=relpos))
    ann._tk_relpos = relpos
    return ann


def _segment_hits_box(xa: float, ya: float, xb: float, yb: float, bb) -> bool:
    """Liang-Barsky: does the segment (xa, ya)-(xb, yb) meet the box bb (display units)?"""
    dx, dy = xb - xa, yb - ya
    u0, u1 = 0.0, 1.0
    for p, q in ((-dx, xa - bb.x0), (dx, bb.x1 - xa), (-dy, ya - bb.y0), (dy, bb.y1 - ya)):
        if p == 0.0:
            if q < 0.0:
                return False
        else:
            t = q / p
            if p < 0.0:
                u0 = max(u0, t)
            else:
                u1 = min(u1, t)
            if u0 > u1:
                return False
    return True


def _segments_intersect(x1: float, y1: float, x2: float, y2: float,
                        x3: float, y3: float, x4: float, y4: float) -> bool:
    """True when closed segments (x1,y1)-(x2,y2) and (x3,y3)-(x4,y4) intersect."""
    def ccw(ax, ay, bx, by, cx, cy):
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    d1 = ccw(x3, y3, x4, y4, x1, y1)
    d2 = ccw(x3, y3, x4, y4, x2, y2)
    d3 = ccw(x1, y1, x2, y2, x3, y3)
    d4 = ccw(x1, y1, x2, y2, x4, y4)
    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
        return True
    eps = 1e-6
    for px, py, ax, ay, bx, by, d in (
        (x1, y1, x3, y3, x4, y4, d1), (x2, y2, x3, y3, x4, y4, d2),
        (x3, y3, x1, y1, x2, y2, d3), (x4, y4, x1, y1, x2, y2, d4),
    ):
        if abs(d) <= eps and min(ax, bx) - eps <= px <= max(ax, bx) + eps and min(ay, by) - eps <= py <= max(ay, by) + eps:
            return True
    return False


def _leader_endpoints_px(ann, renderer) -> tuple[float, float, float, float]:
    """Return display-pixel segment (xa, ya, xb, yb) of an Annotation's drawn leader."""
    patch = getattr(ann, "arrow_patch", None)
    if patch is not None:
        pos = getattr(patch, "_posA_posB", None)
        if pos is not None and len(pos) == 2 and pos[0] is not None and pos[1] is not None:
            (xa, ya), (xb, yb) = pos
            return float(xa), float(ya), float(xb), float(yb)
    bb = text_box(ann, renderer)
    fx, fy = getattr(ann, "_tk_relpos", (0.5, 0.5))
    xa, ya = bb.x0 + fx * bb.width, bb.y0 + fy * bb.height
    tr = ann._get_xy_transform(renderer, ann.xycoords)
    xb, yb = tr.transform(ann.xy)
    return float(xa), float(ya), float(xb), float(yb)


def leader_clearance_problems(fig, leaders, *, patches=(), forbidden_lines=(), pad_text_pt: float = 1.5,
                              pad_patch_pt: float = 1.0, skip_patch_map: dict | None = None) -> list[str]:
    """Verify every leader segment stays clear of all other text boxes, bar patches, and forbidden lines."""
    import numpy as np

    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    all_texts = _texts(fig)
    pad_t = pad_text_pt * fig.dpi / 72.0
    pad_p = pad_patch_pt * fig.dpi / 72.0
    skip_patch_map = skip_patch_map or {}
    out: list[str] = []

    for ann in leaders:
        xa, ya, xb, yb = _leader_endpoints_px(ann, r)
        # Shrink slightly at anchor end (xb, yb) only when checking non-anchor objects? No: check full segment!
        for t in all_texts:
            if t is ann:
                continue
            bb = text_box(t, r).padded(pad_t)
            if _segment_hits_box(xa, ya, xb, yb, bb):
                out.append(f"leader of {ann.get_text()!r} hits text {t.get_text()!r}")
        skip_ids = set(skip_patch_map.get(id(ann), ()))
        for p in patches:
            if id(p) in skip_ids:
                continue
            pbb = p.get_window_extent(r).padded(pad_p)
            if _segment_hits_box(xa, ya, xb, yb, pbb):
                out.append(f"leader of {ann.get_text()!r} crosses patch {p.get_gid() or type(p).__name__}")
        for ln in forbidden_lines:
            xy = ln.get_transform().transform(np.column_stack([ln.get_xdata(), ln.get_ydata()]).astype(float))
            for (lx0, ly0), (lx1, ly1) in zip(xy[:-1], xy[1:]):
                if _segments_intersect(xa, ya, xb, yb, float(lx0), float(ly0), float(lx1), float(ly1)):
                    out.append(f"leader of {ann.get_text()!r} crosses {ln.get_gid() or ln.get_label() or 'line'}")
    return out


def crossing_problems(fig, texts, lines, leaders=(), pad_pt: float = 0.6) -> list[str]:
    """Text boxes crossed by data lines, by markers, or by another label's leader.

    `lines` are Line2D artists (a marker-only line counts by its marker boxes); `leaders` are annotations
    made by leader_label (their own text is exempt from their leader).
    """
    import numpy as np
    from matplotlib.transforms import Bbox

    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    pad = pad_pt * fig.dpi / 72.0
    segs = []                                   # (name, owner text or None, xa, ya, xb, yb)
    boxes = []                                  # (name, Bbox)
    for ln in lines:
        name = ln.get_gid() or ln.get_label()
        xy = ln.get_transform().transform(np.column_stack([ln.get_xdata(), ln.get_ydata()]).astype(float))
        if ln.get_linestyle() not in ("None", "none", "", " "):
            for (xa, ya), (xb, yb) in zip(xy[:-1], xy[1:]):
                segs.append((name, None, xa, ya, xb, yb))
        if ln.get_marker() not in (None, "None", "none", "", " "):
            half = (ln.get_markersize() + ln.get_markeredgewidth()) / 2 * fig.dpi / 72.0
            for x, y in xy:
                boxes.append((name + " marker", Bbox([[x - half, y - half], [x + half, y + half]])))
    for ann in leaders:
        bb = text_box(ann, r)
        fx, fy = ann._tk_relpos
        xa, ya = bb.x0 + fx * bb.width, bb.y0 + fy * bb.height
        xb, yb = ann.axes.transData.transform(ann.xy) if ann.xycoords == "data" else ann.xy
        segs.append(("leader of " + repr(ann.get_text()), ann, xa, ya, xb, yb))
    out = []
    for t in texts:
        bb = text_box(t, r).padded(pad)
        for name, owner, xa, ya, xb, yb in segs:
            if owner is t:
                continue
            if _segment_hits_box(xa, ya, xb, yb, bb):
                out.append(f"text {t.get_text()!r} is crossed by {name}")
        for name, mb in boxes:
            if bb.overlaps(mb):
                out.append(f"text {t.get_text()!r} covers {name}")
    return out


def knockout(texts, pad_pt: float = 1.0, zorder: float = 0.6) -> list:
    """Paper-white masks under label glyph boxes so a muted grid line breaks around the text.

    The masks sit above the grid (zorder 0.5 with axes.axisbelow) and below every data artist; a tinted band
    that a label sits on must be drawn above the mask (zorder > `zorder`) so the band reads unbroken.
    Masks are placed in axes fractions, so they stay registered at any output dpi.
    """
    from matplotlib.patches import Rectangle

    out = []
    for t in texts:
        ax = t.axes
        fig = ax.figure
        r = fig.canvas.get_renderer()
        pad = pad_pt * fig.dpi / 72.0
        bb = text_box(t, r)
        inv = ax.transAxes.inverted()
        (x0, y0), (x1, y1) = inv.transform([(bb.x0 - pad, bb.y0 - pad), (bb.x1 + pad, bb.y1 + pad)])
        patch = Rectangle((x0, y0), x1 - x0, y1 - y0, transform=ax.transAxes, facecolor=PAPER_WHITE,
                          edgecolor="none", lw=0, zorder=zorder, clip_on=True, gid="label knockout")
        ax.add_patch(patch)
        out.append(patch)
    return out


def debug_dump(fig, stem: str) -> None:
    """When FIG_DEBUG_DIR is set, write a 150 dpi PNG of a figure that failed a check there (never in figures/)."""
    folder = os.environ.get("FIG_DEBUG_DIR")
    if folder:
        fig.savefig(os.path.join(folder, f"{stem}.debug.png"), dpi=150, facecolor="white")


def save(fig, stem: str, dpi: int = 300, allow_pairs: tuple = ()) -> list[str]:
    """Audit, then write <stem>.pdf and <stem>.png at an exact house width."""
    problems = audit(fig, allow_pairs=allow_pairs)
    if problems:
        raise FigureAuditError(f"{stem}: " + "; ".join(problems))
    if fig.get_layout_engine() is None:
        # A hand-placed figure (layout="none"). savefig() turns the layout engine off for the
        # write and then restores "None", which re-reads figure.constrained_layout.use (True in
        # the house rcParams) and would switch constrained layout on for the second format.
        # A placeholder engine survives that round trip and never moves an axes.
        from matplotlib.layout_engine import PlaceHolderLayoutEngine

        fig.set_layout_engine(PlaceHolderLayoutEngine(adjust_compatible=True, colorbar_gridspec=True))
    with warnings.catch_warnings():
        warnings.simplefilter("error", UserWarning)
        return tk.save_tk_fig(fig, FIG / stem, dpi=dpi)


def write_sidecar(stem: str, payload: dict, suffix: str = "provenance") -> Path:
    """Write <stem>.<suffix>.json after checking it holds no absolute or home path."""
    text = json.dumps(payload, indent=1, ensure_ascii=False) + "\n"
    if has_workstation_path(text):
        raise FigureAuditError(f"{stem}: sidecar contains an absolute or home path (rubric G3)")
    path = FIG / f"{stem}.{suffix}.json"
    path.write_text(text, encoding="utf-8")
    return path


def base_sidecar(stem: str, kind: str, width_in: float, height_in: float, dpi: int, script: str,
                 sources: list, printed: list, notes: list | None = None, extra_env: str = "") -> dict:
    return {
        "schema": "tk-figure/1",
        "stem": stem,
        "type": kind,
        "honesty": (
            "drawn from committed code, tests, documents and review records at robot commit "
            f"{ROBOT_SHORT}; no tk1 hardware has been ordered, printed, machined, assembled or torqued"
        ),
        "robot_commit": ROBOT_COMMIT,
        "paths_relative_to": "repository root (papers repository for paper files, robot repository for robot files)",
        "sources": sources,
        "printed_numbers": printed,
        "notes": notes or [],
        "output": {"width_in": width_in, "height_in": height_in, "dpi": dpi, "formats": ["pdf", "png"],
                   "files": [rel(FIG / f"{stem}.pdf"), rel(FIG / f"{stem}.png")]},
        "command": command_for(script, extra_env),
        "tools": tool_versions(),
    }
