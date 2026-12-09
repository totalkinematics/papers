"""Shared helpers for the P09 figure scripts (hand1 CAD and exact outer hulls).

Every path is resolved relative to this file. The hand1 repository (tkhand) is
located through the HAND1_REPO environment variable and is opened read-only:
nothing here writes into it, and bytecode writing is switched off before any
repository module is imported. Outputs go to this directory only; computed
intermediate data goes to ./data.

Run every script from the papers repository root (or from this paper directory),
for example

    HAND1_REPO=<tkhand> OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
    MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 \
    python3 -B vol3-hand-glove-dog/p09-hand1-cad-hulls/figures/make_fig10_coupler_tracking.py
"""

from __future__ import annotations

import atexit
import glob
import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import warnings

sys.dont_write_bytecode = True

FIG_DIR = os.path.dirname(os.path.abspath(__file__))
PAPER_DIR = os.path.dirname(FIG_DIR)
DESIGN_DIR = os.path.normpath(os.path.join(FIG_DIR, "..", "..", "..", "_design_system"))
DATA_DIR = os.path.join(FIG_DIR, "data")
PAPER_REL = "vol3-hand-glove-dog/p09-hand1-cad-hulls"  # inside the papers repository

REPO_NAME = "tkhand"
RENDER_COMMIT = "f8315ea2c2c0cf0a89c7a8b2f0601da683a2860a"  # R16 guide head: geometry read here
PAPER_COMMIT = "764b93935cbfef090b1b3a73c0081a5e3e45a409"   # paper pin (R14)
R13_COMMIT = "f5c417b0e265bcdc05bc9868ef1f71418cf02868"     # R13 hull module and mesh
LICENCE = "original (Total Kinematics hand1 repository; no upstream geometry)"

ENV_PREFIX = ("OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "
              "NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1")

if DESIGN_DIR not in sys.path:
    sys.path.insert(0, DESIGN_DIR)

import tk_plot_style as tk  # noqa: E402  (design system, imported by relative path)

# Chain hues for the five digit chains (caption of fig01 and fig02).
CHAIN_HUE = {
    "index": "cobalt", "middle": "green", "ring": "mauve", "pinky": "sky", "thumb": "amber",
}
CHAINS = ("index", "middle", "ring", "pinky", "thumb")


# ---------------------------------------------------------------------------
# Repository access (read-only)
# ---------------------------------------------------------------------------
_SNAPSHOT_DIR: str | None = None


def _git_repo() -> str:
    """Absolute path of the tkhand git repository (from HAND1_REPO)."""
    path = os.environ.get("HAND1_REPO")
    if not path:
        raise SystemExit(
            "Set HAND1_REPO to a tkhand checkout containing %s (or %s)."
            % (RENDER_COMMIT[:7], PAPER_COMMIT[:7])
        )
    path = os.path.abspath(path)
    try:
        git("cat-file", "-e", "%s^{commit}" % RENDER_COMMIT, root=path)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(
            "HAND1_REPO does not contain pinned geometry commit %s." % RENDER_COMMIT
        ) from exc
    return path


def repo() -> str:
    """Absolute path holding the tkhand tree at RENDER_COMMIT (read-only).

    When HAND1_REPO is already checked out at RENDER_COMMIT (f8315ea), it is
    used directly. When HAND1_REPO is checked out at another commit (such as
    the paper pin 764b939 or main) whose object database contains f8315ea,
    RENDER_COMMIT is extracted once per process into a temporary read-only
    snapshot and removed on exit.
    """
    global _SNAPSHOT_DIR
    path = _git_repo()
    head = git("rev-parse", "HEAD", root=path).strip()
    if head == RENDER_COMMIT:
        return path
    if _SNAPSHOT_DIR is None or not os.path.isdir(_SNAPSHOT_DIR):
        snap = tempfile.mkdtemp(prefix="p09_tkhand_")
        atexit.register(shutil.rmtree, snap, True)
        archive = git(
            "archive", RENDER_COMMIT, "stl", "cad", "bom", "tests", "tools", "app",
            root=path, binary=True,
        )
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tf:
            tf.extractall(snap, filter="data")
        _SNAPSHOT_DIR = snap
    return _SNAPSHOT_DIR


def git(*args, root=None, binary=False):
    """Run a read-only git command in the tkhand checkout."""
    root = root or _git_repo()
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    out = subprocess.run(["git", "--no-optional-locks", "-C", root] + list(args),
                         check=True, capture_output=True, env=env).stdout
    return out if binary else out.decode()


def git_blob(commit: str, path: str) -> str:
    return git("rev-parse", "%s:%s" % (commit, path)).strip()


def git_show(commit: str, path: str) -> bytes:
    return git("show", "%s:%s" % (commit, path), binary=True)


def import_repo():
    """Put the tkhand checkout on sys.path (bytecode writing is off)."""
    root = repo()
    if root not in sys.path:
        sys.path.insert(0, root)
    return root


def load_module_from_commit(commit: str, path: str, name: str):
    """Execute a repository module as it was at `commit`, in memory only."""
    import types
    src = git_show(commit, path).decode()
    mod = types.ModuleType(name)
    mod.__file__ = "%s@%s" % (path, commit[:7])
    import_repo()
    sys.modules[name] = mod  # dataclasses resolve string annotations through sys.modules
    try:
        exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return mod


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def repo_source(rel_path: str, commit: str = RENDER_COMMIT, note: str = None) -> dict:
    """Sidecar source record for a file in the tkhand repository at `commit`."""
    data = git_show(commit, rel_path)
    rec = {"repo": REPO_NAME, "commit": commit, "path": rel_path,
           "blob": git_blob(commit, rel_path), "sha256": sha256_bytes(data), "licence": LICENCE}
    if note:
        rec["note"] = note
    return rec


def paper_source(rel_path: str, note: str = None) -> dict:
    """Source record for a file of this paper (path relative to the papers repository)."""
    full = os.path.join(PAPER_DIR, rel_path)
    rec = {"repo": "papers", "path": PAPER_REL + "/" + rel_path, "sha256": sha256_file(full)}
    if note:
        rec["note"] = note
    return rec


# ---------------------------------------------------------------------------
# Style
# ---------------------------------------------------------------------------
def _register_inter():
    import pathlib
    from matplotlib import font_manager
    home = pathlib.Path.home()
    dirs = [
        os.environ.get("TK_FONT_DIR", ""),
        str(home / "Library" / "Fonts"),
        "/Library/Fonts",
        str(home / ".local" / "share" / "fonts"),
        "/usr/share/fonts",
    ]
    have = {f.name for f in font_manager.fontManager.ttflist}
    if "Inter" in have:
        return
    for d in dirs:
        if d and os.path.isdir(d):
            for path in sorted(glob.glob(os.path.join(d, "**", "Inter*.ttf"), recursive=True)):
                if "Variable" in os.path.basename(path) or "Display" in os.path.basename(path):
                    continue
                font_manager.fontManager.addfont(path)
    have = {f.name for f in font_manager.fontManager.ttflist}
    if "Inter" not in have:
        raise SystemExit("Inter .ttf not found; set TK_FONT_DIR to a folder holding Inter.")


def setup_style():
    """House style with Inter; any TkStyleWarning becomes an error."""
    import matplotlib
    matplotlib.use("Agg")
    _register_inter()
    warnings.simplefilter("error", tk.TkStyleWarning)
    family = tk.apply_tk_style()
    assert family == "Inter", family
    return tk


def manual_figure(width_in: float, height_in: float):
    """Figure laid out by hand (axes placed with add_axes / axes_at_px).

    The house rc turns constrained layout on. With no engine on the figure,
    matplotlib 3.11 restores the rc default (constrained) after the first
    savefig, so the second format would be re-laid out. A placeholder engine
    keeps every format at the hand-placed geometry; the size stays exact and
    no tight bounding box is ever used."""
    import matplotlib.pyplot as plt
    from matplotlib.layout_engine import PlaceHolderLayoutEngine
    fig = plt.figure(figsize=(width_in, height_in))
    fig.set_layout_engine(PlaceHolderLayoutEngine(adjust_compatible=True,
                                                  colorbar_gridspec=False))
    return fig


def save(fig, stem: str, dpi: int = tk.MIN_DPI):
    """save_tk_fig into this directory; returns (pdf, png) paths.

    With P09_DRAFT=<dir> set, the files go to that directory instead (layout drafts
    only; deliverables are always written without it)."""
    out = os.environ.get("P09_DRAFT") or FIG_DIR
    dest = os.path.join(out, stem)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with warnings.catch_warnings():
        warnings.simplefilter("error", tk.TkStyleWarning)
        paths = tk.save_tk_fig(fig, dest, dpi=dpi)
    return paths


def axes_at_px(fig, x0_in, y0_in, w_in, h_in, dpi, **kw):
    """Axes whose edges fall on whole pixels at `dpi` (for 1:1 plate rasters).
    Coordinates are inches from the lower-left corner of the figure."""
    W, H = fig.get_size_inches()
    px = lambda v: round(v * dpi)
    x0, y0, w, h = px(x0_in), px(y0_in), px(w_in), px(h_in)
    ax = fig.add_axes([x0 / (W * dpi), y0 / (H * dpi), w / (W * dpi), h / (H * dpi)], **kw)
    ax._p09_px = (w, h)
    return ax


def plate_axes(ax):
    """Strip an axes to a bare plate canvas."""
    ax.set_axis_off()
    ax.grid(False)
    return ax


def spread_1d(desired, widths, gap=0.0, lo=None, hi=None):
    """Centres for labels of the given widths, as close as possible (least
    squares, cluster by cluster) to `desired`, at least `gap` apart and kept
    inside [lo, hi]. Units are whatever the caller uses (inches here)."""
    n = len(desired)
    order = sorted(range(n), key=lambda i: desired[i])
    blocks = []
    for i in order:
        blocks.append({"idx": [i], "off": [0.0], "pos": float(desired[i])})
        while len(blocks) > 1:
            a, b = blocks[-2], blocks[-1]
            a_end = a["pos"] + a["off"][-1] + widths[a["idx"][-1]] / 2.0
            b_start = b["pos"] - widths[b["idx"][0]] / 2.0
            if a_end + gap <= b_start + 1e-12:
                break
            shift = a["off"][-1] + widths[a["idx"][-1]] / 2.0 + gap + widths[b["idx"][0]] / 2.0
            idx = a["idx"] + b["idx"]
            off = a["off"] + [shift + o for o in b["off"]]
            pos = sum(desired[j] - o for j, o in zip(idx, off)) / len(idx)
            blocks[-2:] = [{"idx": idx, "off": off, "pos": pos}]
    out = [0.0] * n
    seq = []
    for blk in blocks:
        for j, o in zip(blk["idx"], blk["off"]):
            out[j] = blk["pos"] + o
            seq.append(j)
    if hi is not None:  # sweep right to left
        limit = hi
        for j in reversed(seq):
            out[j] = min(out[j], limit - widths[j] / 2.0)
            limit = out[j] - widths[j] / 2.0 - gap
    if lo is not None:  # sweep left to right
        limit = lo
        for j in seq:
            out[j] = max(out[j], limit + widths[j] / 2.0)
            limit = out[j] + widths[j] / 2.0 + gap
    return out


def text_size_in(fig, text_artist):
    """(width, height) of a text artist in inches, from the Agg renderer."""
    renderer = fig.canvas.get_renderer()
    bb = text_artist.get_window_extent(renderer=renderer)
    return bb.width / fig.dpi, bb.height / fig.dpi


def assert_text_inside(fig, margin_in=0.02):
    """Fail if any visible text (labels, ticks, annotations) leaves the figure."""
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    W, H = fig.get_size_inches() * fig.dpi
    m = margin_in * fig.dpi
    from matplotlib.text import Text
    bad = []
    for t in fig.findobj(Text):
        if not t.get_visible() or not t.get_text().strip():
            continue
        bb = t.get_window_extent(renderer=renderer)
        if bb.x0 < m - 0.5 or bb.y0 < m - 0.5 or bb.x1 > W - m + 0.5 or bb.y1 > H - m + 0.5:
            bad.append((t.get_text()[:40], [round(v / fig.dpi, 3) for v in bb.extents]))
    if bad:
        if os.environ.get("P09_DRAFT"):
            print("DRAFT: text outside the figure: %r" % bad)
            return
        raise SystemExit("text outside the figure: %r" % bad)


# ---------------------------------------------------------------------------
# Colour: chain ramps derived from the palette, L*-matched to the subject ramp
# ---------------------------------------------------------------------------
def _hue_deg(hex_colour):
    import math
    _, a, b = tk.hex_to_lab(hex_colour)
    return math.degrees(math.atan2(b, a))


def chain_ramp(chain: str):
    """Four plate tones for a digit chain: the subject ramp's L* and chroma at
    each step, turned to the hue angle of the chain's palette colour. Index
    (cobalt) reproduces the subject ramp to within one level; the smallest
    CIEDE2000 distance between two chains at t1 is 10.1 (index and pinky)."""
    import math
    hue = math.radians(_hue_deg(tk.TK_PALETTE[CHAIN_HUE[chain]]))
    out = []
    for t in tk.TK_PLATE_TONES["subject"]:
        L, a, b = tk.hex_to_lab(t)
        C = math.hypot(a, b)
        out.append("#" + tk._lab2hex(L, C * math.cos(hue), C * math.sin(hue)))
    return tuple(out)


def ramp(name: str):
    """Plate ramp by name: a TK_PLATE_TONES key or a chain name."""
    if name in CHAIN_HUE:
        return chain_ramp(name)
    return tuple("#" + t for t in tk.TK_PLATE_TONES[name])


# ---------------------------------------------------------------------------
# Sidecars
# ---------------------------------------------------------------------------
def tool_versions(extra=()):
    vers = {"python": platform.python_version(), "tk_plot_style": tk.__version__}
    for name in ("numpy", "scipy", "matplotlib", "trimesh", "PIL") + tuple(extra):
        try:
            mod = __import__(name)
            vers[name] = getattr(mod, "__version__", "unknown")
        except Exception:  # noqa: BLE001
            pass
    return vers


def command_for(script_name: str) -> str:
    return "HAND1_REPO=<tkhand> %s python3 -B %s/figures/%s" % (
        ENV_PREFIX, PAPER_REL, script_name)


def write_json(path: str, obj) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return path


def write_plate_sidecar(stem: str, fields: dict) -> str:
    base = {
        "schema": "tk-plate/1",
        "stem": os.path.basename(stem),
        "honesty": "digital render of repository geometry; not a photograph",
        "lights": {"key_camera": list(tk.PLATE_SPEC["key_light_camera"]), "fill_ratio": 0.0,
                   "ambient": 0.0, "specular": 0.0,
                   "note": "posterised plates use the key only (cad_plate_spec.md section 6)"},
        "edges": {"crease_deg": tk.PLATE_SPEC["crease_deg"], "depth_eps_mm": 0.05,
                  "silhouette_pt": tk.PLATE_SPEC["silhouette_pt"],
                  "crease_pt": tk.PLATE_SPEC["crease_pt"]},
        "colormap": None,
    }
    base.update(fields)
    return write_json(os.path.join(os.environ.get("P09_DRAFT") or FIG_DIR, stem + ".plate.json"), base)


def write_provenance(stem: str, fields: dict) -> str:
    base = {"schema": "tk-figure-provenance/1", "stem": os.path.basename(stem)}
    base.update(fields)
    return write_json(os.path.join(os.environ.get("P09_DRAFT") or FIG_DIR, stem + ".provenance.json"), base)


_ABS_MARKERS = tuple("/%s/" % d for d in ("Users", "home", "private", "var/folders"))


def assert_no_abs_paths(obj, what="sidecar"):
    text = obj if isinstance(obj, str) else json.dumps(obj)
    for bad in _ABS_MARKERS:
        if bad in text:
            raise AssertionError("%s contains an absolute path (%s)" % (what, bad))
