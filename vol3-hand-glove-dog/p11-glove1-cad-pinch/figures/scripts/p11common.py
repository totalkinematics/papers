"""Shared helpers for the tk2026p11 figure scripts (glove1 CAD and pinch clearance).

Every path is resolved relative to this file, so the scripts run from any
checkout of the papers tree. Nothing absolute is written to an output file.

Revision trees of glove1 are read from $P11_REV_ROOT/<rev>/ (rev in r10, r11,
r12). Make them with extract_revisions.sh, which runs `git archive` on the
pinned commits and writes a `.sha` file that use_revision() verifies.

Run every script with `python3 -B` (or PYTHONDONTWRITEBYTECODE=1) and with
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1.
"""
import sys

sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
FIGDIR = SCRIPTS.parent
DATADIR = FIGDIR / "data"
PAPERDIR = FIGDIR.parent
DESIGN = PAPERDIR.parent.parent / "_design_system"
if str(DESIGN) not in sys.path:
    sys.path.insert(0, str(DESIGN))

import tk_plot_style as tk  # noqa: E402

PAPER = "tk2026p11"
COMMITS = {
    "r10": "f1538f1e50cb9153cdbec9f66ffd6dfbfe0cb1fa",
    "r11": "3239eae86a50729f56b10dacf679a745a91454bd",
    "r12": "9564dd1256281814a8017023471710ed089365e1",
}
SHORT = {k: v[:7] for k, v in COMMITS.items()}
LATEST_VERIFIED = {
    "branch": "audit20261207/glove1-cad-docs-r16",
    "commit": "5b4fff270f4871f2f76a1255ffdde3b30e154794",
    "note": "R12 (9564dd1) is provisional; re-render at the converged commit",
}
HONESTY = ("digital render or computation from repository geometry; not a photograph; "
           "no glove1 hardware has been ordered, printed or assembled")

# What every figure script needs in its environment. Placeholders only: no machine paths in outputs.
ENV_NOTE = {
    "P11_REV_ROOT": "<folder made by figures/scripts/extract_revisions.sh>",
    "TK_FONT_DIR": "<folder holding Inter-Regular/Bold/Italic/BoldItalic .ttf>",
    "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
    "VECLIB_MAXIMUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1",
    "PYTHONDONTWRITEBYTECODE": "1",
}

# G3 pattern from visual_rubric.md section 6.
G3 = re.compile(r"""(^|[\s{(\["'=,/])(/(Users|Volumes|home|root|private|tmp|var|opt|mnt)/|~/|[A-Za-z]:[\\/])""")

WIDTH = {"text": tk.TEXT_WIDTH_IN, "wide": tk.WIDE_WIDTH_IN}
INK, SLATEDEEP, SLATE = tk.INK, tk.SLATEDEEP, tk.SLATE
HAIR, GRID, TINT, PAPER_HEX = tk.HAIR, tk.GRID, tk.TINT, tk.PAPER
PAL = tk.TK_PALETTE
TONES = {k: tuple("#" + h for h in v) for k, v in tk.TK_PLATE_TONES.items()}


def rel(path):
    """Paper-relative POSIX path. Never returns an absolute path."""
    p = Path(path).resolve()
    try:
        return p.relative_to(PAPERDIR).as_posix()
    except ValueError:
        return p.name


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check_no_paths(text, what="output"):
    m = G3.search(text)
    if m:
        raise RuntimeError("absolute path in %s near %r" % (what, text[max(0, m.start() - 20):m.end() + 20]))
    return text


def dump_json(path, obj):
    """Write JSON after checking it for absolute paths (G3)."""
    text = json.dumps(obj, indent=2, ensure_ascii=False, default=_jsonable)
    check_no_paths(text, Path(path).name)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text + "\n", encoding="utf-8")
    return rel(path)


def _jsonable(x):
    try:
        import numpy as np
        if isinstance(x, np.generic):
            return x.item()
        if isinstance(x, np.ndarray):
            return x.tolist()
    except ImportError:
        pass
    if isinstance(x, Path):
        return rel(x)
    raise TypeError("not JSON serialisable: %r" % type(x))


def rev_root(rev):
    base = os.environ.get("P11_REV_ROOT")
    if not base:
        raise SystemExit("Set P11_REV_ROOT to the folder made by figures/scripts/extract_revisions.sh")
    root = Path(base) / rev
    sha_file = root / ".sha"
    got = sha_file.read_text().strip() if sha_file.exists() else ""
    if got != COMMITS[rev]:
        raise SystemExit("%s/.sha is %r, expected the pinned commit %s" % (rev, got, COMMITS[rev]))
    return root


def use_revision(rev):
    """Import glove1's cad package from one revision tree. One revision per process:
    the package name `cad` is the same in every revision."""
    root = rev_root(rev).resolve()
    mod = sys.modules.get("cad")
    if mod is not None:
        loaded = Path(mod.__file__).resolve().parents[1]
        if loaded != root:
            raise RuntimeError("cad is already imported from another revision")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    import cad.assembly as A  # noqa: E402
    import cad.check as C  # noqa: E402
    import cad.kinematics as K  # noqa: E402
    import cad.parameters as P  # noqa: E402
    return types.SimpleNamespace(A=A, C=C, K=K, P=P, root=root, rev=rev, commit=COMMITS[rev])


def stl_source(rev, shape):
    """Sidecar source record for stl/<shape>.stl at a revision."""
    path = rev_root(rev) / "stl" / ("%s.stl" % shape)
    return {"repo": "glove1", "commit": COMMITS[rev], "path": "stl/%s.stl" % shape,
            "sha256": sha256(path), "licence": "original"}


def style():
    """House style with Inter required; returns the font family."""
    os.environ.setdefault("TK_STRICT_FONTS", "1")
    family = tk.apply_tk_style(strict=True)
    if family != "Inter":
        raise RuntimeError("Inter is required for series figures, got %s" % family)
    import matplotlib
    matplotlib.rcParams["image.composite_image"] = False
    return family


def figure(width, height):
    import matplotlib.pyplot as plt
    w = WIDTH[width] if isinstance(width, str) else float(width)
    fig = plt.figure(figsize=(w, height))
    return fig


def save(fig, stem, dpi=300):
    """save_tk_fig into figures/; returns paper-relative paths."""
    paths = tk.save_tk_fig(fig, FIGDIR / stem, dpi=dpi)
    return [rel(p) for p in paths]


def tool_versions(*extra):
    out = {"python": platform.python_version(), "tk_plot_style": tk.__version__}
    for name in ("numpy", "matplotlib", "scipy", "trimesh", "fcl", "PIL") + tuple(extra):
        try:
            mod = __import__(name)
            out[name] = getattr(mod, "__version__", "unknown")
        except ImportError:
            pass
    return out


def write_sidecar(stem, script, *, width_in, height_in, dpi, kind="data graphic",
                  data=(), sources=(), numbers=None, notes=(), extra=None, env=None):
    """Per-figure JSON sidecar <stem>.json next to the PDF and PNG."""
    script = Path(script)
    rec = {
        "schema": "tk-figure/1",
        "paper": PAPER,
        "stem": stem,
        "kind": kind,
        "outputs": ["figures/%s.pdf" % stem, "figures/%s.png" % stem],
        "output": {"width_in": width_in, "height_in": height_in, "png_dpi": dpi},
        "script": rel(script),
        "script_sha256": sha256(script),
        "common_sha256": sha256(SCRIPTS / "p11common.py"),
        "command": "python3 -B %s" % rel(script),
        "env": env if env is not None else ENV_NOTE,
        "data": [{"path": rel(p), "sha256": sha256(p)} for p in data],
        "sources": list(sources),
        "numbers": numbers or {},
        "notes": list(notes),
        "honesty": HONESTY,
        "tools": tool_versions(),
    }
    if extra:
        rec.update(extra)
    return dump_json(FIGDIR / ("%s.json" % stem), rec)


def png_info(path):
    from PIL import Image
    with Image.open(path) as im:
        return {"mode": im.mode, "size": im.size, "dpi": im.info.get("dpi")}
