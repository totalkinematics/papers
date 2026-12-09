#!/usr/bin/env python3
"""Regenerate the P01 figure suite: 7 figures, each as a vector PDF and a
300 dpi RGB PNG, written next to this file.

Run from this directory with the robot workspace interpreter, single-threaded
and headless:

    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg \\
    <t3>/projects/robot/.venv/bin/python -W error::UserWarning gen_figures.py [name ...]

With no arguments every figure is rendered in manuscript order. Otherwise
only the named figures are rendered; a name is a stem from FIGURES, with or
without the "fig_p01_" prefix or a ".py" suffix, or any unambiguous start of
one ("teaser", "anchoring").

Each figure script recomputes its numbers from the locked council ledger and
asserts them against the manuscript, audits its own text (ink colours, the
7 pt floor, overlaps, page margins) and cannot save while a house-style
warning is pending. This driver adds three checks of its own:

* every UserWarning is fatal;
* each figure writes exactly <name>.pdf and <name>.png here, both non-empty,
  6.5 in wide, with an RGB PNG of at least 300 dpi and no absolute local path
  in either file;
* when figure_manifest.json is present, its size, dpi and pixel fields must
  match the files just written, and any file whose SHA-256 differs from the
  visually inspected render recorded there is named for re-inspection (a
  notice, not an error: other font or library builds change the bytes).

Data: the council ledger <t3>/scratch/2026-12-07-tk-full-audit/council_scores.tsv
(override with P01_COUNCIL_TSV), read under the corpus lock of
2026-12-08 18:58:26 EST. Figure 2 also reads the dispatch log
council_tasks.json next to the ledger (override with P01_COUNCIL_TASKS).
"""

from __future__ import annotations

import hashlib
import importlib
import json
import re
import sys
import time
import warnings
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

FIGURES = (
    "fig_p01_teaser_means_gates",        # Figure 1 (Section 1, 6.5 in wide)
    "fig_p01_campaign_score_grid",       # Figure 3 (Section 3, 6.5 in wide)
    "fig_p01_agreement_family",          # Figure 4 (Section 4, 6.5 in wide)
    "fig_p01_breadth_gate_shapley",      # Figure 5 (Section 5, 4.6 in text measure)
    "fig_p01_anchoring_regressions",     # Figure 6 (Section 6, 6.5 in wide)
    "fig_p01_per_slice_trajectories",    # Figure 7 (Appendix B, 6.5 in wide)
)
EXPECTED_WIDTH_PT = {
    "fig_p01_teaser_means_gates": 468.0,
    "fig_p01_campaign_score_grid": 468.0,
    "fig_p01_agreement_family": 468.0,
    "fig_p01_breadth_gate_shapley": 331.2,
    "fig_p01_anchoring_regressions": 468.0,
    "fig_p01_per_slice_trajectories": 468.0,
}
MANIFEST = HERE / "figure_manifest.json"
MIN_DPI = 300
_MEDIABOX = re.compile(rb"/MediaBox\s*\[\s*0\s+0\s+([0-9.]+)\s+([0-9.]+)\s*\]")


def resolve(names):
    """Map command-line names to figure stems, in manuscript order."""
    if not names:
        return list(FIGURES)
    wanted = set()
    for raw in names:
        stem = Path(raw).name
        if stem.endswith(".py"):
            stem = stem[:-3]
        if not stem.startswith("fig_p01_"):
            stem = "fig_p01_" + stem
        hits = [name for name in FIGURES if name == stem] or \
               [name for name in FIGURES if name.startswith(stem)]
        if len(hits) != 1:
            raise SystemExit("%s figure %r; choose from:\n  %s"
                             % ("ambiguous" if hits else "unknown", raw, "\n  ".join(FIGURES)))
        wanted.add(hits[0])
    return [name for name in FIGURES if name in wanted]


def measure(name):
    """Size of the written files: PDF MediaBox in inches, PNG pixels and dpi."""
    from PIL import Image

    pdf, png = HERE / (name + ".pdf"), HERE / (name + ".png")
    boxes = _MEDIABOX.findall(pdf.read_bytes())
    if len(boxes) != 1:
        raise RuntimeError("%s: expected one page, found %d MediaBox entries" % (pdf.name, len(boxes)))
    w_pt, h_pt = (float(v) for v in boxes[0])
    with Image.open(png) as im:
        mode, (w_px, h_px) = im.mode, im.size
        dpi = min(float(d) for d in im.info.get("dpi", (0.0, 0.0)))
    return {"width_in": round(w_pt / 72.0, 4), "height_in": round(h_pt / 72.0, 4),
            "width_pt": w_pt, "height_pt": h_pt, "png_px": [w_px, h_px],
            "png_mode": mode, "dpi": dpi}


def check_outputs(name, paths):
    """Verify what one figure script wrote; returns the measured sizes."""
    got = sorted(Path(p).resolve() for p in paths)
    want = sorted(HERE / (name + ext) for ext in (".pdf", ".png"))
    if got != want:
        raise RuntimeError("%s wrote %s; expected %s" % (name, [p.name for p in got],
                                                         [p.name for p in want]))
    markers = sorted({str(Path.home()), str(HERE)}, key=len, reverse=True)
    for path in want:
        data = path.read_bytes()
        if not data:
            raise RuntimeError("%s is empty" % path.name)
        for marker in markers:
            if marker.encode("utf-8") in data:
                raise RuntimeError("%s embeds a local absolute path" % path.name)
    m = measure(name)
    want_w = EXPECTED_WIDTH_PT[name]
    if abs(m["width_pt"] - want_w) > 0.05:
        raise RuntimeError("%s is %.2f pt wide; expected %.1f pt" % (name, m["width_pt"], want_w))
    if m["png_mode"] != "RGB" or m["dpi"] < MIN_DPI - 0.5:
        raise RuntimeError("%s.png is %s at %.1f dpi; expected RGB at >= %d dpi"
                           % (name, m["png_mode"], m["dpi"], MIN_DPI))
    if m["png_px"][0] != round(m["width_in"] * MIN_DPI):
        raise RuntimeError("%s.png is %d px wide; expected %d"
                           % (name, m["png_px"][0], round(m["width_in"] * MIN_DPI)))
    import p01_common as pc
    allow_pdf = (("\u2020", "7"),) if name == "fig_p01_campaign_score_grid" else ()
    pc.audit_pdf_spans(HERE / (name + ".pdf"), allow_overlaps=allow_pdf)
    return m


def check_manifest(measured):
    """Compare the manifest's measurable fields with the files just written."""
    if not MANIFEST.is_file():
        print("(no %s yet; manifest check skipped)" % MANIFEST.name)
        return
    entries = {e["id"]: e for e in json.loads(MANIFEST.read_text(encoding="utf-8"))["figures"]
               if e.get("format", "matplotlib") == "matplotlib"}
    changed = []
    if set(entries) != set(FIGURES):
        raise RuntimeError("%s lists %s; expected %s" % (MANIFEST.name, sorted(entries),
                                                         sorted(FIGURES)))
    for name, m in measured.items():
        e = entries[name]
        problems = []
        if abs(e["size_in"]["width"] - m["width_in"]) > 5e-3:
            problems.append("width %s vs %.4f in" % (e["size_in"]["width"], m["width_in"]))
        if abs(e["size_in"]["height"] - m["height_in"]) > 5e-3:
            problems.append("height %s vs %.4f in" % (e["size_in"]["height"], m["height_in"]))
        if list(e["png_px"]) != m["png_px"]:
            problems.append("png_px %s vs %s" % (e["png_px"], m["png_px"]))
        if e["dpi"] > m["dpi"] + 0.5:
            problems.append("dpi %s vs %.1f" % (e["dpi"], m["dpi"]))
        for key, ext in (("pdf", ".pdf"), ("png", ".png"), ("script", ".py")):
            if Path(e[key]).name != name + ext:
                problems.append("%s path %s" % (key, e[key]))
        if problems:
            raise RuntimeError("%s entry %s is stale: %s" % (MANIFEST.name, name, "; ".join(problems)))
        for ext, digest in sorted(e.get("inspected_sha256", {}).items()):
            path = HERE / (name + "." + ext)
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                changed.append(path.name)
    print("%s matches the %d figure(s) written" % (MANIFEST.name, len(measured)))
    if changed:
        print("notice: %s differ(s) from the inspected render; inspect again and update "
              "inspected_sha256 in %s" % (", ".join(changed), MANIFEST.name))
    else:
        print("every file is byte-identical to its inspected render")


def main(argv):
    warnings.simplefilter("error", UserWarning)
    names = resolve(argv)
    start = time.perf_counter()
    measured = {}
    for name in names:
        t0 = time.perf_counter()
        print("== %s" % name, flush=True)
        paths = importlib.import_module(name).main()
        m = measured[name] = check_outputs(name, paths)
        sizes = ", ".join("%s %.0f kB" % (ext, (HERE / (name + ext)).stat().st_size / 1024.0)
                          for ext in (".pdf", ".png"))
        print("   ok: %.2f x %.2f in, %d x %d px at %.0f dpi; %s; %.1f s"
              % (m["width_in"], m["height_in"], m["png_px"][0], m["png_px"][1], m["dpi"],
                 sizes, time.perf_counter() - t0), flush=True)
    check_manifest(measured)
    print("%d figure(s) written in %.1f s" % (len(names), time.perf_counter() - start))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
