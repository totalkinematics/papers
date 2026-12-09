"""Render the P03 figure suite and write figures/figure_manifest.json.

Run from the paper root with single-threaded numerics:

    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg python figures/gen_figures.py

Options:
    --only fig3_host [fig4_campaign ...]   render a subset (manifest entries of
                                           the other figures are kept)
    --confirm STEM --note "..."            record a visual inspection of the
                                           current 600 dpi PNG of STEM

Every run first re-checks the plotted constants against sections/*.tex and the
series telemetry dossier, then draws each figure, audits its layout, saves a
vector PDF and a 600 dpi RGB PNG at the exact figure size, and checks fonts,
page size, raster geometry and path leaks in the saved files.  A visual
inspection recorded with --confirm stays valid only while the PNG is
byte-identical (same SHA-256).
"""
from __future__ import annotations

import argparse
import importlib
import json
import platform
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True  # keep figures/ free of __pycache__ (it embeds absolute paths)

import p03_common as c  # noqa: E402

MODULES = ("fig2_rpm", "fig3_host", "fig4_campaign")
MANIFEST = HERE / "figure_manifest.json"
REL = "figures/"
INSPECTION_METHOD = ("read_file of the whole 600 dpi PNG (downscaled view) plus 1:1 pixel crops "
                     "of every dense region; gaps measured from pixel runs")
INLINE_TIKZ_FIGURES = [
    {
        "id": "fig_two_lane_paperorchestra_hero",
        "source": "sections/01_introduction.tex",
        "label": "fig:two_lane_paperorchestra_hero",
        "width_in": 6.5,
        "height_in": 3.25,
        "rendering": "Compiled natively from inline TikZ by Tectonic XeTeX; no standalone mirror file.",
    },
    {
        "id": "fig_paperorchestra_pipeline",
        "source": "sections/06_multi_family_paperorchestra.tex",
        "label": "fig:paperorchestra_pipeline",
        "width_in": 6.5,
        "height_in": 3.20,
        "rendering": "Compiled natively from inline TikZ by Tectonic XeTeX; no standalone mirror file.",
    },
]


def _load_manifest():
    if MANIFEST.is_file():
        with open(MANIFEST, encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def _write_manifest(data):
    text = json.dumps(data, indent=2, ensure_ascii=True) + "\n"
    for tok in c.LEAK_TOKENS:
        if tok.decode() in text:
            raise AssertionError("manifest would leak %s" % tok.decode())
    MANIFEST.write_text(text, encoding="utf-8")


def _header(checks, n_rows, dossier):
    import matplotlib
    return {
        "suite": "P03 two-lane scaling and multi-family PaperOrchestra",
        "generator": REL + "gen_figures.py",
        "shared_module": REL + "p03_common.py",
        "style": c.tk.CREATOR,
        "style_module": "../../_design_system/tk_plot_style.py",
        "python": platform.python_version(),
        "matplotlib": matplotlib.__version__,
        "fonts": "Inter (TrueType, pdf.fonttype 42); zero fallback fonts",
        "reproduce": ("OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "
                      "NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg python3 -B figures/gen_figures.py"),
        "inline_tikz_figures": INLINE_TIKZ_FIGURES,
        "data_policy": ("Every plotted value is a constant in p03_common.py copied from "
                        "sections/*.tex; verify_against_manuscript() re-reads the sections on "
                        "every run and fails on any value the manuscript does not print. "
                        "Dossier-only quantiles (p10, p25, p75, min) are cross-checked against "
                        "the series telemetry dossier and disclosed per figure."),
        "manuscript_checks": {"internal": checks, "verified": n_rows},
        "dossier_cross_check": dossier,
    }


def render(names):
    import matplotlib.pyplot as plt

    c.setup_style()
    checks = c.internal_checks()
    n_rows = c.verify_against_manuscript()
    dossier = c.cross_check_dossier()
    print("manuscript: %d table rows and %d sentences/values verified; dossier: %s" % (
        n_rows["table_rows"], n_rows["sentences_and_values"], dossier["status"]))
    old = _load_manifest()
    valid_modules = set(MODULES)
    old_figs = {
        f["id"]: f for f in old.get("figures", [])
        if f.get("entry_point", "").split(".")[0] in valid_modules
    }
    figs = dict(old_figs)
    failed = []
    for name in names:
        mod = importlib.import_module(name)
        fig = mod.build()
        report = c.audit(fig)
        stem = HERE / mod.STEM
        c.tk.save_tk_fig(fig, stem, formats=("pdf", "png"), dpi=c.PNG_DPI)
        plt.close(fig)
        out = c.check_outputs(stem, mod.SIZE)
        prev = old_figs.get(mod.STEM, {}).get("visual_inspection", {})
        if prev.get("status") == "confirmed" and prev.get("png_sha256") == out["sha256"]["png"]:
            inspection = prev
        else:
            inspection = {"status": "pending",
                          "method": INSPECTION_METHOD}
        figs[mod.STEM] = {
            "id": mod.STEM,
            "pdf": REL + mod.STEM + ".pdf",
            "png": REL + mod.STEM + ".png",
            "cited_in": mod.CITED_IN,
            "width_in": mod.SIZE[0],
            "height_in": mod.SIZE[1],
            "png_dpi": c.PNG_DPI,
            "png_px": out["png"]["px"],
            "script": REL + name + ".py",
            "entry_point": name + ".build",
            "data_provenance": mod.PROVENANCE,
            "caveats": mod.CAVEATS,
            "layout_audit": {k: v for k, v in report.items() if k != "contrast_pairs"},
            "text_contrast_pairs": [{"text": a, "fill": b, "wcag_ratio": r}
                                    for a, b, r in report["contrast_pairs"]],
            "output_checks": {k: out[k] for k in ("pdf", "png", "path_leaks", "bytes")},
            "sha256": out["sha256"],
            "visual_inspection": inspection,
        }
        status = "clean" if not report["problems"] else "%d problems" % len(report["problems"])
        print("%-36s %s  texts=%d lines=%d markers=%d connectors=%d" % (
            mod.STEM, status, report["texts_checked"], report["line_paths_checked"],
            report["marker_sets_checked"], report["connectors_checked"]))
        for p in report["problems"]:
            print("    - " + p)
        if report["problems"]:
            failed.append(mod.STEM)
    def _rank(f):
        mod_name = f["entry_point"].split(".")[0]
        return MODULES.index(mod_name) if mod_name in MODULES else 99

    manifest = _header(checks, n_rows, dossier)
    manifest["figures"] = sorted(figs.values(), key=_rank)
    _write_manifest(manifest)
    return failed


def confirm(stem, note):
    data = _load_manifest()
    for f in data.get("figures", []):
        if f["id"] == stem:
            png = HERE.parent / f["png"]
            sha = c.sha256(png)
            if sha != f["sha256"]["png"]:
                raise SystemExit("PNG changed since the last render; re-run the generator first")
            f["visual_inspection"] = {
                "status": "confirmed",
                "method": INSPECTION_METHOD,
                "png_sha256": sha,
                "note": note,
            }
            _write_manifest(data)
            print("confirmed %s" % stem)
            return
    raise SystemExit("unknown figure %s" % stem)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", nargs="+", choices=MODULES)
    ap.add_argument("--confirm", metavar="STEM")
    ap.add_argument("--note", default="")
    args = ap.parse_args(argv)
    if args.confirm:
        if not args.note.strip():
            raise SystemExit("--confirm needs --note")
        confirm(args.confirm, args.note.strip())
        return 0
    failed = render(args.only or MODULES)
    if failed:
        print("layout problems in: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
