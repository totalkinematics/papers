"""Shared house style, manuscript constants and layout helpers for the P02 figures.

Paper: "The Local Patch-Divergence Trap" (Vol. I, P02).

Every figure in this folder is drawn by its own ``make_<figure>.py`` script on
top of this module. The module does four things:

* applies the Total Kinematics house style (``_design_system/tk_plot_style.py``)
  with Inter embedded as TrueType, and turns every ``TkStyleWarning`` into an
  error, so a figure can only be written when it is clean;
* loads the validated figure data (``data/p02_figure_data.json``), rebuilding
  it from the read-only ground-truth sources through ``_p02_extract_data``
  whenever they are present, so every plotted count is re-asserted against
  the manuscript on each run;
* lays figures out by hand in inches (no tight bounding box, no layout
  engine), so each one is exactly 6.5 in wide and never rescaled;
* audits the drawn text before saving: every label must sit inside the
  figure, be at least 7 pt, use an accessible ink colour, and not overlap
  any other label.

No absolute path appears in this file; locations are derived from
``Path(__file__)`` or from the documented environment overrides.
"""

from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent            # .../p02-patch-divergence-trap/figures
PAPER_DIR = HERE.parent                           # .../p02-patch-divergence-trap
_DESIGN_DIR = PAPER_DIR.parent.parent / "_design_system"
if str(_DESIGN_DIR) not in sys.path:
    sys.path.insert(0, str(_DESIGN_DIR))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import tk_plot_style as tk  # noqa: E402  (house style, shared design system)

DATA_DIR = HERE / "data"
DATA_JSON = DATA_DIR / "p02_figure_data.json"

# ---------------------------------------------------------------------------
# Tokens (all from the design system; nothing is redefined here)
# ---------------------------------------------------------------------------
P = tk.TK_PALETTE
INK = P["ink"]
SLATEDEEP = P["slatedeep"]
SLATE = P["slate"]
HAIR = P["hair"]
GRID = P["grid"]
TINT = P["tint"]
PAPER = P["paper"]
COBALT = P["cobalt"]
VERMILION = P["vermilion"]
GREEN = P["green"]
MAUVE = P["mauve"]
SKY = P["sky"]
AMBER = P["amber"]
AMBERDEEP = P["amberdeep"]

SUBJECT = tuple("#" + h for h in tk.TK_PLATE_TONES["subject"])    # pale cobalt ramp
ALERT = tuple("#" + h for h in tk.TK_PLATE_TONES["alert"])        # pale vermilion ramp
NEUTRAL = tuple("#" + h for h in tk.TK_PLATE_TONES["neutral"])    # pale grey ramp
GHOST = tuple("#" + h for h in tk.TK_PLATE_TONES["ghost"])

# Text may only be set in the design system's text tokens (each >= 4.5:1 on
# white): ink and slatedeep for almost everything, slate for secondary notes
# on white, cobalt for the accent, amberdeep for the hardware-honesty label.
TEXT_COLOURS = {c.upper() for c in (INK, SLATEDEEP, SLATE, COBALT, AMBERDEEP)}

FS = tk.FONT_SIZES_PT["label"]        # 8 pt labels
FS_SMALL = tk.FONT_SIZES_PT["tick"]   # 7 pt ticks and annotations (the floor)
LW_DATA = tk.LINE_WIDTHS_PT["data"]   # 1.2 pt
LW_AXIS = tk.LINE_WIDTHS_PT["axis"]   # 0.6 pt
LW_LEADER = tk.LINE_WIDTHS_PT["leader"]   # 0.4 pt
LW_GRID = tk.LINE_WIDTHS_PT["grid"]
MINUS = "\u2212"
EN = "\u2013"
ARROW = "\u2192"

LOCK_LABEL = "2026-12-08 18:58 EST lock"
HONESTY_NOTE = "Software and simulation artifacts only; no physical robot hardware exists."

# Episode encodings shared by every figure: hue, tk dash pattern and marker,
# so each episode survives greyscale and colour-vision deficiency. Filled
# markers are records inside the corpus lock; hollow markers are
# post-snapshot verification records.
EPISODES = {
    "hand1": {"ep": "Ep. 1", "slice": "hand1/firmware-app", "cname": "cobalt",
              "colour": COBALT, "marker": "o"},
    "robotics": {"ep": "Ep. 2", "slice": "robotics-builds/full", "cname": "vermilion",
                 "colour": VERMILION, "marker": "s"},
    "tk1": {"ep": "Ep. 3", "slice": "tk1/sim-kinebench-ios", "cname": "green",
            "colour": GREEN, "marker": "^"},
    "dog1": {"ep": "candidate", "slice": "dog1/firmware-pi-sim-app", "cname": "slate",
             "colour": SLATE, "marker": "D"},
}
for _e in EPISODES.values():
    _e["ls"] = tk.linestyle_for(_e["cname"])

# Seat encodings (same as the P01 suite: Opus, the cross-family seat, takes
# vermilion; each hue keeps its tk dash and a distinct marker).
SEATS = ("N", "C", "O")
SEAT_NAME = {"N": "Neon", "C": "Carbon", "O": "Opus"}
SEAT_COLOUR = {"N": COBALT, "C": GREEN, "O": VERMILION}
SEAT_MARKER = {"N": "o", "C": "s", "O": "^"}


# ---------------------------------------------------------------------------
# Style
# ---------------------------------------------------------------------------
def _font_dir_candidates():
    env = os.environ.get("TK_FONT_DIR")
    if env:
        yield Path(env)
    home = Path.home()
    for rel in (("Library", "Fonts"), (".local", "share", "fonts"), (".fonts",)):
        yield home.joinpath(*rel)
    for sysdir in ("/Library/Fonts", "/usr/share/fonts/truetype/inter", "/usr/local/share/fonts"):
        yield Path(sysdir)


def setup_style():
    """Apply the tk house style with Inter (TrueType) and make any
    TkStyleWarning fatal. Figures avoid matplotlib mathtext so every glyph
    resolves natively to Inter TrueType at >= 7 pt with zero fallback fonts."""
    warnings.simplefilter("error", tk.TkStyleWarning)
    font_dir = None
    for cand in _font_dir_candidates():
        if (cand / "Inter-Regular.ttf").is_file():
            font_dir = str(cand)
            break
    family = tk.apply_tk_style(font_dir=font_dir, strict=True)
    if family != "Inter":
        raise RuntimeError("Inter is required for the P02 figures (got %r)" % family)
    import matplotlib
    matplotlib.rcParams["svg.hashsalt"] = "p02"
    matplotlib.rcParams["figure.constrained_layout.use"] = False
    return family


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load_data():
    """Validated figure data. Rebuilt from the read-only ground truth (council
    ledger under the corpus lock, hand1 trajectory) when available, with every
    count asserted against the manuscript; otherwise the committed snapshot
    in data/p02_figure_data.json is used."""
    import _p02_extract_data as ex
    try:
        data = ex.build()
    except FileNotFoundError:
        if not DATA_JSON.is_file():
            raise
        data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
        data["_source"] = "snapshot"
        return data
    data.pop("_ledger_physical_lines_at_build", None)
    data["_source"] = "rebuilt"
    return data


SECTIONS_DIR = PAPER_DIR / "sections"
_SNIPPETS_VERIFIED = [0]          # running total for this process, reported by finalize()


def assert_in_tex(section, *needles):
    """Assert that every raw LaTeX snippet in `needles` occurs verbatim in
    sections/<section>, so a figure label can only quote the manuscript.
    Whitespace runs are normalised; nothing else is."""
    import re
    src = (SECTIONS_DIR / section).read_text(encoding="utf-8")
    flat = re.sub(r"\s+", " ", src)
    missing = [n for n in needles if re.sub(r"\s+", " ", n) not in flat]
    if missing:
        raise AssertionError("not found in sections/%s:\n  %s" % (section, "\n  ".join(missing)))
    _SNIPPETS_VERIFIED[0] += len(needles)
    return len(needles)


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------
THIN_SPACE = "\u2009"


def fmt_int(n, sign=False):
    """siunitx-consistent integer formatting: 4-digit numbers ungrouped,
    5+ digit numbers grouped with thin spaces, typographic minus."""
    n = int(round(n))
    a = abs(n)
    if a < 10000:
        s = str(a)
    else:
        s = "{:,}".format(a).replace(",", THIN_SPACE)
    if n < 0:
        return MINUS + s
    return ("+" + s) if (sign and n > 0) else s


def mix(colour, t):
    """Opaque hex blend of a design-system colour at weight t on white paper,
    keeping PDFs free of /SMask and alpha transparency groups."""
    from matplotlib.colors import to_hex, to_rgb
    return to_hex(tuple(t * v + (1.0 - t) for v in to_rgb(colour)))


def fmt_num(x, nd=1, sign=False):
    s = ("{:.%df}" % nd).format(abs(x))
    if x < 0:
        return MINUS + s
    return ("+" + s) if (sign and x > 0) else s


def triplet(scores):
    """'8/8/7' (N/C/O). A seat whose report was incomplete at audit freeze
    is written '?', the manuscript's own notation (robotics R12 '7/7/?')."""
    return "/".join("?" if s is None else str(int(s)) for s in scores)


def floor_of(scores):
    """Council floor: the minimum over the reported seats."""
    return min(int(s) for s in scores if s is not None)


# ---------------------------------------------------------------------------
# Layout (inches, origin at the lower-left corner of the figure)
# ---------------------------------------------------------------------------
def new_figure(height, tier="wide"):
    """A blank figure on the house wide (6.5 in) or text (4.6 in) tier."""
    fig, ax = tk.tk_figure(tier, height=height, layout="none")
    ax.remove()
    return fig


def axes_in(fig, left, bottom, width, height, **kw):
    fw, fh = fig.get_size_inches()
    return fig.add_axes((left / fw, bottom / fh, width / fw, height / fh), **kw)


def canvas(fig, zorder=5):
    """Transparent full-figure axes in inch coordinates, for diagrams,
    panel letters and cross-panel annotation."""
    fw, fh = fig.get_size_inches()
    ax = axes_in(fig, 0.0, 0.0, fw, fh, zorder=zorder)
    ax.set_xlim(0.0, fw)
    ax.set_ylim(0.0, fh)
    ax.set_axis_off()
    ax.patch.set_alpha(0.0)
    return ax


def panel_header(cv, x, y, letter, title, title_dx=0.16):
    """Bold panel letter and an ink title on one baseline, at inch (x, y)."""
    cv.text(x, y, letter, ha="left", va="baseline", fontsize=tk.FONT_SIZES_PT["panel"],
            fontweight="bold", color=INK)
    if title:
        cv.text(x + title_dx, y, title, ha="left", va="baseline", fontsize=FS, color=INK)


def style_axes(ax, grid="y"):
    ax.grid(False)
    if grid in ("x", "y", "both"):
        ax.grid(True, axis=grid)
    ax.tick_params(labelsize=FS_SMALL)
    return ax


LOCK_LS = tk.linestyle_for("vermilion")    # house (4.0, 2.0) dashed rule
KNOCKOUT = dict(boxstyle="square,pad=0.12", facecolor=PAPER, edgecolor="none")


def lock_divider(ax, x, ymin=0.0, ymax=1.0, **kw):
    """Vertical dashed divider at data x between the corpus-lock records and
    post-snapshot verification records (axes-fraction y extent)."""
    style = dict(color=SLATEDEEP, lw=LW_AXIS, ls=LOCK_LS, zorder=1.5)
    style.update(kw)
    return ax.axvline(x, ymin=ymin, ymax=ymax, **style)


def honesty_note(cv, x, y, ha="left", text=HONESTY_NOTE):
    """The hardware-honesty statement (amberdeep text, design-system token)."""
    return cv.text(x, y, text, ha=ha, va="baseline", fontsize=FS_SMALL, color=AMBERDEEP)


def series_style(ep, post=False, **kw):
    """Line and marker keywords for one episode; post-snapshot points hollow."""
    e = EPISODES[ep]
    style = dict(color=e["colour"], marker=e["marker"], markersize=4.2,
                 markeredgecolor=e["colour"], markeredgewidth=0.9,
                 markerfacecolor=PAPER if post else e["colour"])
    style.update(kw)
    return style


# Segments that end on a post-snapshot record use the house ink dash pattern
# (2.0, 3.0) at 1.2 pt data weight; the record itself is a hollow marker.
POST_LS = tk.linestyle_for("ink")
LW_POST = LW_DATA


def plot_episode(ax, ep, xs, ys, posts, ms=4.2, zorder=3, **kw):
    """Draw one episode trajectory: lock segments in the episode's house
    dash at 1.2 pt, segments ending on a post-snapshot record short-dashed
    at 0.9 pt, filled markers inside the lock and hollow markers after it."""
    e = EPISODES[ep]
    for i in range(1, len(xs)):
        post = posts[i]
        ax.plot(xs[i - 1:i + 1], ys[i - 1:i + 1], color=e["colour"],
                lw=LW_POST if post else LW_DATA, ls=POST_LS if post else e["ls"],
                zorder=zorder, solid_capstyle="round", **kw)
    for x, y, post in zip(xs, ys, posts):
        # Records are never clipped by a tight strip edge.
        ax.plot([x], [y], ls="none", zorder=zorder + 0.1, clip_on=False,
                **series_style(ep, post=post, markersize=ms))


KEY_ITEMS = (("filled", "corpus-lock record"),
             ("hollow", "post-snapshot record"))


def marker_key(cv, x, y, fontsize=None, colour=None, gap=0.22, items=KEY_ITEMS, align="left"):
    """Footer key (inch coordinates, on baseline y): filled marker = record
    inside the corpus lock, hollow marker = post-snapshot record, optional
    dashed rule = lock divider. With align="right", x is the right edge.
    Returns the (left, right) extent in inches."""
    fs = fontsize or FS_SMALL
    col = colour or SLATEDEEP
    fig = cv.figure
    if align == "right":
        width = sum((0.09 if k == "rule" else 0.10) + text_size_in(fig, lab, fs)[0]
                    for k, lab in items) + gap * (len(items) - 1)
        x = x - width
    x0 = x
    yc = y + 0.035
    for kind, label in items:
        if kind == "rule":
            cv.plot([x + 0.03, x + 0.03], [yc - 0.055, yc + 0.055], color=SLATEDEEP,
                    lw=LW_AXIS, ls=LOCK_LS, clip_on=False)
            x += 0.09
        else:
            cv.plot([x + 0.035], [yc], ls="none", marker="o", markersize=4.0,
                    markeredgewidth=0.9, markeredgecolor=SLATEDEEP,
                    markerfacecolor=SLATEDEEP if kind == "filled" else PAPER, clip_on=False)
            x += 0.10
        t = cv.text(x, y, label, ha="left", va="baseline", fontsize=fs, color=col)
        x += text_size_in(fig, t)[0] + gap
    return x0, x - gap


def text_size_in(fig, text_or_string, fontsize=None):
    """Rendered (width, height) in inches of a Text artist, or of a string
    at `fontsize`."""
    renderer = fig.canvas.get_renderer()
    if isinstance(text_or_string, str):
        t = fig.text(0, 0, text_or_string, fontsize=fontsize or FS_SMALL)
        bb = t.get_window_extent(renderer)
        t.remove()
    else:
        bb = text_or_string.get_window_extent(renderer)
    return bb.width / fig.dpi, bb.height / fig.dpi


# ---------------------------------------------------------------------------
# Text audit (run before every save)
# ---------------------------------------------------------------------------
def _drawn_texts(fig):
    """Draw the figure once and return [(text, bbox)] for every visible,
    non-empty Text that the renderer actually drew."""
    import matplotlib.text as mtext
    drawn = []
    original = mtext.Text.draw

    def recording_draw(self, renderer, *args, **kwargs):
        out = original(self, renderer, *args, **kwargs)
        if self.get_visible() and self.get_text().strip():
            drawn.append((self, renderer))
        return out

    mtext.Text.draw = recording_draw
    try:
        fig.canvas.draw()
    finally:
        mtext.Text.draw = original
    out = []
    seen = set()
    for t, renderer in drawn:
        if id(t) in seen:
            continue
        seen.add(id(t))
        # Text-only extent (an Annotation's own extent also spans its leader).
        out.append((t, mtext.Text.get_window_extent(t, renderer)))
    return out


def audit_layout(fig, allow_pairs=(), tol_px=0.6, raise_on_error=True):
    """Raise if any drawn label overlaps another, leaves the figure, is set
    below 7 pt or in a colour outside the accessible text tokens."""
    from matplotlib.colors import to_hex
    texts = _drawn_texts(fig)
    W, H = fig.bbox.width, fig.bbox.height
    problems = []
    for t, bb in texts:
        s = t.get_text().replace("\n", " | ")
        if bb.x0 < -tol_px or bb.y0 < -tol_px or bb.x1 > W + tol_px or bb.y1 > H + tol_px:
            problems.append("outside figure: %r %s" % (s, bb.bounds))
        if t.get_fontsize() < FS_SMALL - 1e-6:
            problems.append("below 7 pt (%.2f): %r" % (t.get_fontsize(), s))
        colour = to_hex(t.get_color()).upper()
        if colour not in TEXT_COLOURS:
            problems.append("text colour %s not an accessible text token: %r" % (colour, s))
    allow = {frozenset(p) for p in allow_pairs}
    for i in range(len(texts)):
        ti, bi = texts[i]
        for j in range(i + 1, len(texts)):
            tj, bj = texts[j]
            w = min(bi.x1, bj.x1) - max(bi.x0, bj.x0)
            h = min(bi.y1, bj.y1) - max(bi.y0, bj.y0)
            if w > tol_px and h > tol_px:
                pair = frozenset((ti.get_text(), tj.get_text()))
                if pair in allow:
                    continue
                problems.append("overlap (%.1f x %.1f px): %r <> %r"
                                % (w, h, ti.get_text(), tj.get_text()))
    if problems:
        msg = "layout audit failed:\n  " + "\n  ".join(problems)
        if raise_on_error:
            raise AssertionError(msg)
        print(msg)
    return len(texts)


def finalize(fig, stem, allow_pairs=(), dpi=None):
    """Audit the drawn text, then save PDF and PNG (300 dpi, or the house
    hero 600 dpi when asked) through the house saver at the exact figure
    size. Any warning raised while saving is fatal.

    With the environment variable P02_DRAFT_DIR set, a draft PNG is written
    there instead and audit problems are printed rather than raised (layout
    iteration only; deliverables are never written in draft mode)."""
    draft_dir = os.environ.get("P02_DRAFT_DIR")
    if draft_dir:
        audit_layout(fig, allow_pairs=allow_pairs, raise_on_error=False)
        out = Path(draft_dir) / (stem + "_draft.png")
        fig.savefig(out, dpi=200, facecolor=PAPER)
        print("draft:", out.name)
        return [out]
    n = audit_layout(fig, allow_pairs=allow_pairs)
    w, h = fig.get_size_inches()
    if abs(w - tk.WIDE_WIDTH_IN) > 1e-6 and abs(w - tk.TEXT_WIDTH_IN) > 1e-6:
        raise AssertionError("figure width %.4f in is not 6.5 in or 4.6 in" % w)
    dpi = dpi or tk.MIN_DPI
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        paths = tk.save_tk_fig(fig, HERE / stem, formats=("pdf", "png"), dpi=dpi)
    if caught:
        raise RuntimeError("warnings while saving %s: %s"
                           % (stem, "; ".join(str(c.message) for c in caught)))
    print("%s: %d labels audited, %d manuscript snippets verified, %.2f x %.2f in, %d dpi -> %s"
          % (stem, n, _SNIPPETS_VERIFIED[0], w, h, dpi, ", ".join(Path(p).name for p in paths)))
    return paths
