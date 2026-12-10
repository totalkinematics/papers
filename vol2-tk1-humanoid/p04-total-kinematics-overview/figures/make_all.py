#!/usr/bin/env python3
"""Rebuild every Paper 04 figure and write ``figures/figure_manifest.json``.

Runs the eight figure scripts, each in a fresh interpreter with bytecode off,
the BLAS thread counts pinned and a fixed hash seed, then records the SHA-256,
byte size and dimensions of every PDF and PNG, together with the hashes of each
figure's QA sidecar, generator and frozen number registry, the shared helpers,
the series style file and the Inter fonts.

Two things are hashed but never rebuilt here:

* the hero plate ``plates/tk1-ecosystem-hero.png`` and its ``.plate.json``, a
  slow digital render made once by ``gen_plate_ecosystem_hero.py``;
* the frozen data sidecars in ``data/``, written once by ``freeze_provenance.py``.

Usage, from the paper folder::

    python3 -B figures/make_all.py           # build once, write the manifest
    python3 -B figures/make_all.py --twice   # build twice, require identical bytes

Paths in the manifest are relative to the paper folder and it holds no
timestamps, so two clean builds write the same manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import struct
import subprocess
import sys
from importlib import metadata
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
DS_STYLE = HERE / ".." / ".." / ".." / "_design_system" / "tk_plot_style.py"
MANIFEST = HERE / "figure_manifest.json"

# (stem, section file and float it is wired into) in the order the paper shows them
FIGURES = (
    ("ecosystem_hero", "sections/01_introduction.tex", "figure*"),
    ("artifact_graph", "sections/03_system_architecture.tex", "figure*"),
    ("verification_chain", "sections/04_verification_chain.tex", "figure*"),
    ("collision_hulls", "sections/04_verification_chain.tex", "figure*"),
    ("parity_patterns", "sections/04_verification_chain.tex", "figure"),
    ("timing_ladders", "sections/04_verification_chain.tex", "figure*"),
    ("tier_matrix", "sections/05_cross_platform_evidence.tex", "figure"),
    ("margin_forest", "sections/05_cross_platform_evidence.tex", "figure*"),
)
PLATE = (HERE / "plates" / "tk1-ecosystem-hero.png",
         HERE / "plates" / "tk1-ecosystem-hero.plate.json")
SHARED = ("p04_common.py", "p04_tokens.py", "make_all.py", "freeze_provenance.py",
          "gen_plate_ecosystem_hero.py")
INPUTS = ("data/council_seats_606.tsv", "data/provenance_summary.json")
FONTS = ("Inter-Regular.ttf", "Inter-Bold.ttf")
PINS = {
    "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
    "MPLBACKEND": "Agg", "TK_STRICT_FONTS": "1",
}
PACKAGES = ("matplotlib", "numpy", "pillow", "fonttools")


def rel(path: Path) -> str:
    """A path relative to the paper folder, with forward slashes (never absolute)."""
    return Path(os.path.relpath(path.resolve(), PAPER.resolve())).as_posix()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_entry(path: Path) -> dict:
    return {"path": rel(path), "sha256": sha256(path), "bytes": path.stat().st_size}


def pdf_entry(path: Path) -> dict:
    out = file_entry(path)
    m = re.search(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", path.read_bytes())
    if not m:
        raise SystemExit(f"{rel(path)}: no MediaBox")
    out["width_in"] = round(float(m.group(1)) / 72.0, 4)
    out["height_in"] = round(float(m.group(2)) / 72.0, 4)
    return out


def png_entry(path: Path) -> dict:
    """Size from IHDR and resolution from pHYs, read with the standard library."""
    out = file_entry(path)
    b = path.read_bytes()
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"{rel(path)}: not a PNG")
    out["width_px"], out["height_px"] = struct.unpack(">II", b[16:24])
    out["dpi"] = None
    i = 8
    while i + 8 <= len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]
        kind = b[i + 4:i + 8]
        if kind == b"pHYs":
            ppx, _ppy, unit = struct.unpack(">IIB", b[i + 8:i + 17])
            if unit == 1:
                out["dpi"] = round(ppx * 0.0254)
        if kind in (b"IDAT", b"IEND"):
            break
        i += 12 + n
    return out


def font_dir() -> Path | None:
    """The folder p04_common uses for Inter (TK_FONT_DIR or the usual user font folders)."""
    if os.environ.get("TK_FONT_DIR"):
        return Path(os.environ["TK_FONT_DIR"])
    home = Path.home()
    for cand in (home / "Library" / "Fonts", home / ".local" / "share" / "fonts", home / ".fonts"):
        if (cand / FONTS[0]).is_file():
            return cand
    return None


def build_once() -> None:
    env = dict(os.environ)
    env.update(PINS)
    for stem, _tex, _float in FIGURES:
        script = f"figures/gen_{stem}.py"
        proc = subprocess.run([sys.executable, "-B", script], cwd=PAPER, env=env,
                              capture_output=True, text=True)
        sys.stdout.write(proc.stdout)
        if proc.returncode != 0:
            sys.stderr.write(proc.stderr)
            raise SystemExit(f"{script} failed with exit code {proc.returncode}")


def output_hashes() -> dict[str, str]:
    out = {}
    for stem, _tex, _float in FIGURES:
        for ext in ("pdf", "png"):
            p = HERE / f"{stem}.{ext}"
            out[rel(p)] = sha256(p)
    return out


def manifest() -> dict:
    figures = {}
    for stem, tex, flt in FIGURES:
        figures[stem] = {
            "pdf": pdf_entry(HERE / f"{stem}.pdf"),
            "png": png_entry(HERE / f"{stem}.png"),
            "qa": file_entry(HERE / "data" / f"{stem}.qa.json"),
            "generator": file_entry(HERE / f"gen_{stem}.py"),
            "registry": file_entry(HERE / "data" / f"{stem}.json"),
            "wired_into": {"file": tex, "float": flt},
        }
    plate_png, plate_json = PLATE
    fonts = {}
    fdir = font_dir()
    for name in FONTS:
        if fdir is not None and (fdir / name).is_file():
            fonts[name] = sha256(fdir / name)
    versions = {}
    for pkg in PACKAGES:
        try:
            versions[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            versions[pkg] = None
    return {
        "schema": "tk-p04-figure-manifest/1",
        "paper": "tk2026p04",
        "figures": figures,
        "plate": {
            "png": png_entry(plate_png),
            "sidecar": file_entry(plate_json),
            "generator": file_entry(HERE / "gen_plate_ecosystem_hero.py"),
            "note": "digital render made once by its generator; hashed here, never re-rendered",
        },
        "shared": {name: file_entry(HERE / name) for name in SHARED},
        "inputs": {name: file_entry(HERE / name) for name in INPUTS},
        "style": file_entry(DS_STYLE),
        "fonts_sha256": fonts,
        "build": {
            "command": "python3 -B figures/make_all.py",
            "env": PINS,
            "python": platform.python_version(),
            "packages": versions,
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--twice", action="store_true",
                    help="build twice and fail unless every PDF and PNG is byte-identical")
    args = ap.parse_args()

    build_once()
    first = output_hashes()
    if args.twice:
        build_once()
        second = output_hashes()
        diff = sorted(k for k in first if first[k] != second[k])
        if diff:
            raise SystemExit(f"outputs differ between two builds: {diff}")
        print(f"two builds: all {len(first)} PDFs and PNGs byte-identical")
    doc = manifest()
    text = json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    # tokens built by concatenation (as _design_system/validate_bib.py does) so a
    # plain grep of the figure scripts for home-directory paths stays empty
    for leak in ("/" + "Users/", "/" + "home/", "~" + "/"):
        if leak in text:
            raise SystemExit(f"manifest would hold an absolute path ({leak})")
    MANIFEST.write_text(text, encoding="utf-8")
    print(f"wrote {rel(MANIFEST)}: {len(doc['figures'])} figures, plate, "
          f"{len(doc['shared'])} shared helpers, {len(doc['inputs'])} inputs, "
          f"style module")


if __name__ == "__main__":
    main()
