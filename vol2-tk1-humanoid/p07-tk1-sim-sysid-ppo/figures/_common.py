"""Shared helpers for the Paper 07 figures (tk2026p07: tk1 simulation, system identification and hardened PPO).

Every number a figure draws is read at run time from the tk1 repository at the manuscript's anchor commit (ANCHOR).
The commit is exported with `git archive` into a temporary directory that is removed at exit, and that directory goes
first on sys.path; no working tree, index or ref of the repository is touched, and modules imported from anywhere
else are refused. The house style is the design system's tk_plot_style, loaded read-only by file path with bytecode
writing disabled, so nothing is written beside it.

Run every script with:  PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
NUMEXPR_NUM_THREADS=1 <venv python> -B figures/<script>.py
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import atexit  # noqa: E402
import hashlib  # noqa: E402
import importlib  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tarfile  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_var, "1")
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
os.environ.setdefault("MPLBACKEND", "Agg")

FIGURES = Path(__file__).resolve().parent
PAPER = FIGURES.parent
RAW = PAPER / "raw_materials"
DESIGN = PAPER.parents[1] / "_design_system"
REPO = Path(os.environ.get("TK1_REPO", str(PAPER.parents[2] / "robot"))).resolve()

ANCHOR = "96587d73015638c4521bfad0fd30270375505a1e"
"""tk1 commit the manuscript is pinned to (head of audit20261207/tk1-sim-kinebench-ios-r21)."""
ANCHOR_SHORT = ANCHOR[:8]
PINNED = {
    "assets/policies/walk.onnx": "e12e541790bb5103cbfa3b382fed4d111372ab10f7d6688021a210cc0ab8c60a",
    "assets/tk1.xml": "6046ddf8d31a244f400a893806c680950d2abe4c940d79a883297f8b27623405",
    "assets/inertials.json": "62892c33a94fb6fbcc3a124b8ce16397200cd200a822321d59e334ce433893f3",
}
"""SHA-256 of the anchor artifacts the figures depend on; a mismatch stops every script."""
TK1_PACKAGES = ("cad", "kinebench", "lowlevel", "mcp_server", "sim", "skills", "spec", "sysid", "tools")
DPI = 600
WIDE = 6.5
TEXT = 4.6

_TREE: Path | None = None
_TK = None


# ---------------------------------------------------------------------------------------------------------------------
# The anchor tree
# ---------------------------------------------------------------------------------------------------------------------
def anchor_tree() -> Path:
    """The anchor commit exported read-only, once per process tree (P07_ANCHOR_TREE passes it to children)."""
    global _TREE
    if _TREE is not None:
        return _TREE
    cached = os.environ.get("P07_ANCHOR_TREE")
    if cached and (Path(cached) / ".p07_anchor").is_file():
        if (Path(cached) / ".p07_anchor").read_text().strip() == ANCHOR:
            _TREE = Path(cached).resolve()
            return _TREE
    subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", f"{ANCHOR}^{{commit}}"], check=True)
    archive = subprocess.run(
        ["git", "-C", str(REPO), "archive", "--format=tar", ANCHOR], check=True, capture_output=True
    ).stdout
    tree = Path(tempfile.mkdtemp(prefix="p07_anchor_")).resolve()
    atexit.register(shutil.rmtree, tree, True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(tree, filter="data")
    (tree / ".p07_anchor").write_text(ANCHOR + "\n")
    for rel, digest in PINNED.items():
        got = sha256(tree / rel)
        if got != digest:
            raise SystemExit(f"{rel} at {ANCHOR_SHORT} hashes {got}, not the pinned {digest}")
    os.environ["P07_ANCHOR_TREE"] = str(tree)
    _TREE = tree
    return tree


def use_anchor() -> Path:
    """Put the anchor tree first on sys.path; refuse if a tk1 package was already imported from elsewhere."""
    tree = anchor_tree()
    for name, module in list(sys.modules.items()):
        if name.split(".")[0] in TK1_PACKAGES:
            _check_inside(module, tree)
    if not sys.path or sys.path[0] != str(tree):
        sys.path.insert(0, str(tree))
    importlib.invalidate_caches()
    return tree


def _check_inside(module, tree: Path) -> None:
    origin = getattr(module, "__file__", None)
    if origin is None:  # a namespace package: every search location must be in the tree
        locations = [Path(p).resolve() for p in getattr(module, "__path__", [])]
    else:
        locations = [Path(origin).resolve()]
    for location in locations:
        if tree != location and tree not in location.parents:
            raise SystemExit(f"{module.__name__} was imported from outside the anchor export; refusing to plot it")


def anchor_import(name: str):
    """Import a tk1 module from the anchor tree and prove where it came from."""
    tree = use_anchor()
    module = importlib.import_module(name)
    _check_inside(module, tree)
    return module


def assert_all_from_anchor() -> None:
    """Every tk1 module imported so far came from the anchor export."""
    tree = anchor_tree()
    for name, module in list(sys.modules.items()):
        if name.split(".")[0] in TK1_PACKAGES:
            _check_inside(module, tree)


def anchor_bytes(rel: str) -> bytes:
    return (anchor_tree() / rel).read_bytes()


# ---------------------------------------------------------------------------------------------------------------------
# House style
# ---------------------------------------------------------------------------------------------------------------------
def tk():
    """The design system's tk_plot_style, loaded by path (no sys.path change, no bytecode written), style applied."""
    global _TK
    if _TK is not None:
        return _TK
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import font_manager

    if "Inter" not in {f.name for f in font_manager.fontManager.ttflist}:
        # A font cache older than the Inter install misses it: register the four static faces from the system's own
        # font directories (no path is written anywhere; the PDF embeds the face by its PostScript name).
        faces = {"inter-regular.ttf", "inter-bold.ttf", "inter-italic.ttf", "inter-bolditalic.ttf"}
        for found in sorted(font_manager.findSystemFonts(fontext="ttf")):
            if Path(found).name.lower() in faces:
                font_manager.fontManager.addfont(found)
    spec = importlib.util.spec_from_file_location("tk_plot_style", DESIGN / "tk_plot_style.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["tk_plot_style"] = module
    spec.loader.exec_module(module)
    module.apply_tk_style()
    matplotlib.rcParams["svg.hashsalt"] = "tk2026p07"
    matplotlib.rcParams["path.simplify"] = False
    family = font_manager.FontProperties(family=matplotlib.rcParams["font.sans-serif"]).get_name()
    if family != "Inter":
        raise SystemExit(f"house face Inter not found by matplotlib (got {family})")
    _TK = module
    return module


def palette() -> dict[str, str]:
    return dict(tk().TK_PALETTE)


def tones(name: str) -> tuple[str, ...]:
    return tuple("#" + h for h in tk().TK_PLATE_TONES[name])


RUBRIC = DESIGN / "visual_rubric.md"


def banned_colours() -> tuple[str, ...]:
    """The hex colours the visual rubric's G5 row forbids anywhere, read from the rubric at run time so that no file
    of this paper spells them out."""
    import re

    rows = [ln for ln in RUBRIC.read_text(encoding="utf-8").splitlines() if ln.startswith("| G5 |")]
    found = tuple(h.upper() for h in re.findall(r"`([0-9A-Fa-f]{6})`", rows[0])) if len(rows) == 1 else ()
    if len(found) != 3:
        raise SystemExit("visual_rubric.md: no G5 row naming three banned hex colours")
    return found


def opaque_edges(fig) -> int:
    """Give every patch drawn without an edge (an axes background, a text backdrop, a band) an opaque edge colour at
    zero width; return how many patches changed.

    Matplotlib strokes nothing for such a patch, yet its PDF backend still sets a stroke alpha of 0 (an ExtGState with
    /CA 0) before filling it. A zero-width edge is never stroked either, so neither the PDF nor the PNG changes in
    appearance, and the PDF holds no alpha below 1. A hatched patch keeps its hatch colour."""
    from matplotlib.patches import Patch
    from matplotlib.text import Text

    patches = {id(p): p for p in fig.findobj(Patch)}
    for text in fig.findobj(Text):
        if text.get_bbox_patch() is not None:
            patches[id(text.get_bbox_patch())] = text.get_bbox_patch()
    changed = 0
    for patch in patches.values():
        if patch.get_edgecolor()[3] != 0:
            continue
        hatch = patch.get_hatchcolor() if patch.get_hatch() else None
        r, g, b, _ = patch.get_facecolor()
        patch.set_edgecolor((r, g, b, 1.0))
        patch.set_linewidth(0.0)
        if hatch is not None:
            patch.set_hatchcolor(hatch)
        changed += 1
    return changed


def save(fig, stem: str) -> list[Path]:
    """<stem>.pdf and a 600 dpi RGB <stem>.png in figures/, at the figure's exact size, with no stroke alpha of 0."""
    import matplotlib.pyplot as plt

    opaque_edges(fig)
    paths = [Path(p) for p in tk().save_tk_fig(fig, FIGURES / stem, dpi=DPI)]
    plt.close(fig)
    return paths


def note(ax, text: str, x: float, y: float, ha: str = "left", va: str = "top", color: str | None = None,
         size: float = 7.0, transform=None, **kw):
    """Small house text (7 pt, slate by default) in axes fraction unless a transform is given."""
    return ax.text(x, y, text, ha=ha, va=va, fontsize=size, color=color or palette()["slate"],
                   transform=transform if transform is not None else ax.transAxes, **kw)


# ---------------------------------------------------------------------------------------------------------------------
# Data files
# ---------------------------------------------------------------------------------------------------------------------
def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def finite_or_tag(value):
    """JSON cannot hold inf or nan: they are written as the strings 'inf', '-inf' and 'nan'."""
    if isinstance(value, float) and not math.isfinite(value):
        return "nan" if math.isnan(value) else ("inf" if value > 0 else "-inf")
    if isinstance(value, dict):
        return {str(k): finite_or_tag(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [finite_or_tag(v) for v in value]
    return value


def untag(value):
    if value == "inf":
        return math.inf
    if value == "-inf":
        return -math.inf
    if value == "nan":
        return math.nan
    return value


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(finite_or_tag(obj), indent=1, allow_nan=False, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def paper_rel(path: Path) -> str:
    return Path(path).resolve().relative_to(PAPER).as_posix()
