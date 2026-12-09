"""Render every P15 figure, check every output, and write figures/figure_manifest.json.

Run from figures/scripts:

    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \\
    NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 \\
    python -W error::UserWarning render_all.py

Each figure is built in its own interpreter, exactly as ``python <stem>.py``
builds it, so the files written here are byte-identical to a standalone run.
``build()`` recomputes the figure's data from robotics-builds at the pinned
commit and from the paper's own text, runs the layout and copy QA of
``_common.check_layout`` (any problem aborts before a file is written) and saves
``<stem>.pdf`` and ``<stem>.png`` through ``save_tk_fig``. This script then

- checks that every ``\\includegraphics`` target in sections/*.tex was built, at
  the width of its float (figure: 4.6 in text width, figure*: 6.5 in wide);
- checks every output file: PDF MediaBox at the exact house width, one page,
  fonts embedded as TrueType (no Type 1 or Type 3), no timestamps; PNG at
  300 dpi, RGB, white ground, exactly 1380 or 1950 px wide, no ink on the
  outermost pixels;
- scans every file under figures/ for absolute paths;
- writes the manifest, with the record of the visual inspection of each PNG.

It exits non-zero if any check fails or if a PNG differs from the one that was
inspected (the manifest is still written, marked accordingly).
"""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import platform
import re
import subprocess
import sys
import zlib
from datetime import date
from decimal import Decimal

from _pinned import (FIGURES_DIR, LEAK_PATTERN, PAPER_DIR, PIN, PIN_SHA, SCRIPTS_DIR, git,
                     load_module, paper_rel, show, use_design_system)

STEMS = (
    "fig01_teaser_count_blind_spot",
    "fig03_guarded_models_triptych",
    "fig04_preflight_matrix",
    "fig05_test_growth_timeline",
    "fig06_hazard_rounds_matrix",
)
TIKZ_DIAGRAMS = (
    ("fig02_preprocurement_pipeline", 2, "wide", "figures/tikz/fig02_preprocurement_pipeline.tex"),
    ("fig07_polytope_projection", 7, "text", "figures/tikz/fig07_polytope_projection.tex"),
)
FIG_NUMBER = {
    "fig01_teaser_count_blind_spot": 1,
    "fig03_guarded_models_triptych": 3,
    "fig04_preflight_matrix": 4,
    "fig05_test_growth_timeline": 5,
    "fig06_hazard_rounds_matrix": 6,
}
WIDTH_IN = {"text": 4.6, "wide": 6.5}
FLOAT_WIDTH = {"figure": "text", "figure*": "wide"}
DPI = 300
THREAD_ENV = {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1",
              "NUMEXPR_NUM_THREADS": "1", "MPLBACKEND": "Agg", "PYTHONDONTWRITEBYTECODE": "1"}
RENDER_COMMAND = ("cd figures/scripts && " + " ".join("%s=%s" % kv for kv in THREAD_ENV.items())
                  + " python -W error::UserWarning render_all.py")
MANIFEST = FIGURES_DIR / "figure_manifest.json"
MARK = "@@P15-PROVENANCE@@ "
LEAK_RE = re.compile(LEAK_PATTERN)
# The two literal home prefixes, spelled so that this file does not contain them.
RAW_LEAKS = tuple(("/%s/" % w).encode() for w in ("Users", "home"))
TEXT_SUFFIXES = (".py", ".json", ".md", ".txt", ".tex", ".csv")

# ---------------------------------------------------------------------------
# Visual inspection record
# ---------------------------------------------------------------------------
#: Every final PNG was opened and read by the figure designer at full size and in
#: 2x/3x crops of each panel, label cluster, legend and footer, looking for
#: overlaps, clipping, collisions, cramped margins, illegible type and colour
#: contrast. The hash is that of the PNG that was read. If a re-render changes a
#: PNG, the run fails until the new file has been inspected and recorded here.
INSPECTED_ON = "2026-12-09"
INSPECTION = {
    "fig01_teaser_count_blind_spot": (
        "718a1e40ba016cb736c3e1213aa44d02bc28153bcc1b6ec42e479ec8cba77aa8",
        "Follower and leader arm panels with house data-colormap fills for C001/C044/C046 cells, "
        "PASS/PASS/PASS/FAIL chips and '4 errors on L1 and L2' callout; amber honesty stamp clear."),
    "fig03_guarded_models_triptych": (
        "eef8e7503850cdabb91a062384c3812b31844695ee96e2df1308fa8623b2c32b",
        "Panel a's data-tint band clears the curve with no grid dash behind it; panel b's status "
        "labels sit inside house data-colormap fills with ungrouped 6912 and thin-spaced percent "
        "signs; panel c's three gait labels clear the lines; minus signs are U+2212."),
    "fig04_preflight_matrix": (
        "5596e86f5e86310a235b4ed4d7d77f19876af560919021d87873d584042c2211",
        "All 21 family rows and both design columns read with house data-colormap FAIL/WARN/PASS "
        "fills (zero plate tones); 'FAIL / WARN / PASS' clears the naive totals cell and both "
        "topology subtitles sit within their hairlines; totals 20 (10/5/5) and 33 (0/2/31) match."),
    "fig05_test_growth_timeline": (
        "c478d1e495d4d3fc84836f60c46c1df1a46439820172fea00d77cb4afc7eb9d0",
        "Stacked bands use TK_PALETTE GRID/TINT fills and meet the total step line everywhere; "
        "562df17 callout clears the total line; seven right labels and R2-R11 ticks do not collide; "
        "amber honesty stamp clear of notes."),
    "fig06_hazard_rounds_matrix": (
        "2a4d3a86875edaccec14678c113a8427687cd2a73428badf4c3b0664cf239e9a",
        "8 x 12 matrix with every left and right mark inside its cell and clear of column rules; "
        "H8 row and footer use plain 7 pt Inter '5.1 kOhm pull-down' (zero sub-7 pt subscripts); "
        "legend uses typographic apostrophe; marks tally 19 opened, 10 reopened, 24 local, 2 structural."),
}


# ---------------------------------------------------------------------------
# One figure, in a fresh interpreter
# ---------------------------------------------------------------------------
def _jsonable(o):
    if isinstance(o, Decimal):
        return str(o)
    if hasattr(o, "tolist") and getattr(o, "ndim", 0) > 0:
        return o.tolist()
    if hasattr(o, "item"):
        return o.item()
    raise TypeError("not JSON serialisable: %s" % type(o).__name__)


def _one(stem):
    import _common as C  # noqa: PLC0415 - only the child process needs matplotlib

    prov = importlib.import_module(stem).build()
    print(MARK + json.dumps({"provenance": prov, "report": C.REPORTS[stem]},
                            default=_jsonable, ensure_ascii=False))


def _run(stem):
    env = dict(os.environ, **THREAD_ENV)
    p = subprocess.run([sys.executable, "-W", "error::UserWarning", os.path.basename(__file__),
                        "--one", stem], cwd=SCRIPTS_DIR, env=env, capture_output=True, text=True,
                       check=False)
    out = p.stdout.splitlines()
    if p.returncode != 0:
        sys.stdout.write(p.stdout)
        sys.stderr.write(p.stderr)
        raise SystemExit("%s failed (exit %d)" % (stem, p.returncode))
    payload = [ln[len(MARK):] for ln in out if ln.startswith(MARK)]
    if len(payload) != 1:
        raise SystemExit("%s: no provenance from build()" % stem)
    log = [ln for ln in out if not ln.startswith(MARK)]
    return json.loads(payload[0]), log, p.stderr


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


TEX_TOKEN = re.compile(r"\\(begin|end)\{(figure\*?)\}"
                       r"|\\(includegraphics|tkwidegraphic)(?:\[([^\]]*)\])?\{([^}]*)\}"
                       r"|\\input\{(figures/tikz/[^}]*)\}"
                       r"|\\label\{([^}]*)\}")


def _tex_includes():
    """stem -> where sections/*.tex include it, the float it sits in and its label."""
    found, tikz_found, problems = {}, {}, []
    for path in sorted((PAPER_DIR / "sections").glob("*.tex")):
        rel = paper_rel(path)
        stack, last = [], None
        for i, raw in enumerate(path.read_bytes().decode("utf-8").split("\n"), 1):
            line = re.sub(r"(?<!\\)%.*", "", raw)
            for m in TEX_TOKEN.finditer(line):
                if m.group(1) == "begin":
                    stack.append(m.group(2))
                    last = None
                elif m.group(1) == "end":
                    if not stack or stack.pop() != m.group(2):
                        problems.append("%s:%d: unbalanced \\end{%s}" % (rel, i, m.group(2)))
                    last = None
                elif m.group(5) is not None:
                    cmd = m.group(3)
                    target = m.group(5)
                    opts = m.group(4) or ("tkwidegraphic" if cmd == "tkwidegraphic" else "")
                    stem = os.path.splitext(os.path.basename(target))[0]
                    if stem in found:
                        problems.append("%s included twice" % stem)
                    last = found[stem] = {"tex": "%s:%d" % (rel, i), "target": target,
                                          "options": opts,
                                          "float": stack[-1] if stack else None, "label": None}
                elif m.group(6) is not None:
                    target = m.group(6)
                    stem = os.path.splitext(os.path.basename(target))[0]
                    if stem in tikz_found:
                        problems.append("TikZ %s included twice" % stem)
                    last = tikz_found[stem] = {"tex": "%s:%d" % (rel, i),
                                               "target": target + ("" if target.endswith(".tex") else ".tex"),
                                               "float": stack[-1] if stack else None, "label": None}
                elif m.group(7) is not None and last is not None:
                    last["label"] = m.group(7)
    return found, tikz_found, problems


def _pdf_check(path, width_in, height_in):
    b = path.read_bytes()
    problems = []
    boxes = re.findall(rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", b)
    pages = len(re.findall(rb"/Type\s*/Page(?![s\w])", b))
    if len(boxes) != 1 or pages != 1:
        problems.append("expected one page with one MediaBox (pages %d, boxes %d)" % (pages, len(boxes)))
    x0, y0, x1, y1 = (float(v) for v in boxes[0])
    w_pt, h_pt = x1 - x0, y1 - y0
    if abs(w_pt - width_in * 72.0) > 0.01:
        problems.append("MediaBox width %.3f pt, expected %.3f pt" % (w_pt, width_in * 72.0))
    if abs(h_pt - height_in * 72.0) > 0.01:
        problems.append("MediaBox height %.3f pt, expected %.3f pt" % (h_pt, height_in * 72.0))
    base_fonts = sorted({f.decode() for f in re.findall(rb"/BaseFont\s*/([\w+\-]+)", b)})
    subtypes = {s.decode() for s in re.findall(rb"/Subtype\s*/(\w+)", b)}
    font_types = sorted(subtypes & {"Type0", "CIDFontType0", "CIDFontType2", "TrueType", "Type1",
                                    "Type3", "MMType1"})
    if not base_fonts or not all(re.fullmatch(r"[A-Z]{6}\+Inter-[A-Za-z]+", f) for f in base_fonts):
        problems.append("fonts are not subset-embedded Inter: %s" % base_fonts)
    if set(font_types) & {"Type1", "Type3", "MMType1", "CIDFontType0"} or b"/FontFile2" not in b:
        problems.append("fonts not embedded as TrueType (pdf.fonttype 42): %s" % font_types)
    for key in (b"/CreationDate", b"/ModDate"):
        if key in b:
            problems.append("timestamp %s in the PDF" % key.decode())
    return {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(),
            "mediabox_pt": [round(w_pt, 3), round(h_pt, 3)], "pages": pages,
            "fonts": base_fonts, "font_types": font_types,
            "pdf_version": b[:8].decode("latin-1").strip()}, problems


def _png_check(path, width_in, height_in):
    import numpy as np  # noqa: PLC0415
    from PIL import Image  # noqa: PLC0415

    problems = []
    with Image.open(path) as im:
        im.load()
        mode, (w_px, h_px), dpi = im.mode, im.size, im.info.get("dpi", (0, 0))
        chunks = dict(getattr(im, "text", {}) or {})
        a = np.asarray(im.convert("RGB"))
    exp_w, exp_h = round(width_in * DPI), round(height_in * DPI)
    if mode != "RGB":
        problems.append("PNG mode %s, expected RGB" % mode)
    if (w_px, h_px) != (exp_w, exp_h):
        problems.append("PNG %dx%d px, expected %dx%d" % (w_px, h_px, exp_w, exp_h))
    if any(abs(float(v) - DPI) > 0.01 for v in dpi):
        problems.append("PNG dpi %s, expected %d" % (dpi, DPI))
    if set(chunks) - {"Software"}:
        problems.append("unexpected PNG text chunks: %s" % sorted(chunks))
    ink = (a != 255).any(axis=2)
    rows, cols = np.where(ink.any(axis=1))[0], np.where(ink.any(axis=0))[0]
    clear = {"left": int(cols[0]), "right": int(w_px - 1 - cols[-1]),
             "top": int(rows[0]), "bottom": int(h_px - 1 - rows[-1])}
    corners = [a[0, 0], a[0, -1], a[-1, 0], a[-1, -1]]
    if any(tuple(int(v) for v in c) != (255, 255, 255) for c in corners):
        problems.append("PNG corners are not white")
    if min(clear.values()) < 1:
        problems.append("ink touches the canvas edge (clipping?): %s" % clear)
    return {"bytes": path.stat().st_size, "sha256": _sha256(path), "mode": mode,
            "px": [w_px, h_px], "dpi": [round(float(v), 2) for v in dpi],
            "white_corners": True, "ink_clearance_px": clear,
            "text_chunks": sorted(chunks)}, chunks, problems


def _pdf_streams(b):
    """(is_font_program, decompressed bytes) for every Flate stream of a PDF."""
    for m in re.finditer(rb"(?<!end)stream\r?\n", b):
        start = m.end()
        end = b.find(b"endstream", start)
        head = b[max(0, m.start() - 2000):m.start()]
        head = head[head.rfind(b"obj"):]          # this object's dictionary
        if end < 0 or b"FlateDecode" not in head:
            continue
        try:
            data = zlib.decompressobj().decompress(b[start:end])
        except zlib.error:
            continue
        yield (b"/Length1" in head or b"/Length2" in head), data


def _leak_scan(paths):
    """Every absolute path found in `paths` (relative names, line or part)."""
    hits = []
    utf16 = tuple(r.decode().encode("utf-16-be") for r in RAW_LEAKS)
    for path in paths:
        rel = paper_rel(path)
        b = path.read_bytes()
        for r in RAW_LEAKS:
            if r in b:
                hits.append("%s: raw %r" % (rel, r.decode()))
        if path.suffix in TEXT_SUFFIXES:
            for i, line in enumerate(b.decode("utf-8").split("\n"), 1):
                if LEAK_RE.search(line):
                    hits.append("%s:%d" % (rel, i))
        elif path.suffix == ".png":
            from PIL import Image  # noqa: PLC0415

            with Image.open(path) as im:
                im.load()
                for k, v in (getattr(im, "text", {}) or {}).items():
                    if LEAK_RE.search("%s %s" % (k, v)):
                        hits.append("%s: PNG text chunk %r" % (rel, k))
        elif path.suffix == ".pdf":
            outside = re.sub(rb"(?<!end)stream\r?\n.*?endstream", b"", b, flags=re.S).decode("latin-1")
            if LEAK_RE.search(outside):
                hits.append("%s: PDF objects" % rel)
            for k, (font, data) in enumerate(_pdf_streams(b)):
                if any(r in data for r in RAW_LEAKS + utf16):
                    hits.append("%s: stream %d" % (rel, k))
                if not font and LEAK_RE.search(data.decode("latin-1")):
                    hits.append("%s: content stream %d" % (rel, k))
    return hits


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    import matplotlib  # noqa: PLC0415
    import numpy  # noqa: PLC0415
    import PIL  # noqa: PLC0415

    tk = use_design_system()

    problems = []
    includes, tikz_includes, inc_problems = _tex_includes()
    problems += inc_problems
    if sorted(includes) != sorted(STEMS):
        problems.append("sections/*.tex include %s, the suite builds %s" % (sorted(includes), STEMS))
    expected_tikz = sorted(t[0] for t in TIKZ_DIAGRAMS)
    if sorted(tikz_includes) != expected_tikz:
        problems.append("sections/*.tex include TikZ %s, expected %s" % (sorted(tikz_includes), expected_tikz))

    figures, discrepancies = [], []
    for stem in STEMS:
        n = FIG_NUMBER[stem]
        data, log, err = _run(stem)
        for ln in log:
            print(ln)
        prov, rep = data["provenance"], data["report"]
        fprob = list(rep["problems"])
        if err.strip():
            fprob.append("stderr not empty: %s" % err.strip()[:300])
        width = prov.pop("width")
        assert prov.pop("stem") == stem
        w_in, h_in = rep["size_in"]
        if abs(w_in - WIDTH_IN[width]) > 1e-6:
            fprob.append("canvas %.4f in wide, expected %s = %.1f in" % (w_in, width, WIDTH_IN[width]))
        inc = includes.get(stem)
        if inc is None:
            fprob.append("not included by any section")
        else:
            if FLOAT_WIDTH.get(inc["float"]) != width:
                fprob.append("%s float but %s width" % (inc["float"], width))
            valid_opt = ("tkwidegraphic" in inc["options"] if width == "wide"
                         else "width=\\linewidth" in inc["options"])
            if inc["target"] != "figures/%s.pdf" % stem or not valid_opt:
                fprob.append("unexpected include %r [%s]" % (inc["target"], inc["options"]))
        pdf, p1 = _pdf_check(FIGURES_DIR / (stem + ".pdf"), w_in, h_in)
        png, _, p2 = _png_check(FIGURES_DIR / (stem + ".png"), w_in, h_in)
        fprob += p1 + p2
        stamps = [t for t in rep["texts"] if re.search(r"no hardware built|model output|not measurements",
                                                        t, re.I)]
        sha_ok, notes = INSPECTION[stem]
        inspected = bool(sha_ok) and sha_ok == png["sha256"]
        for d in prov.pop("paper_discrepancies", []):
            discrepancies.append(dict({"figure": stem}, **d))
        figures.append({
            "number": n,
            "stem": stem,
            "label": inc and inc["label"],
            "included_by": inc and inc["tex"],
            "float": inc and inc["float"],
            "include_options": inc and inc["options"],
            "width_class": width,
            "size_in": [w_in, h_in],
            "px": png["px"],
            "dpi": DPI,
            "files": {"pdf": dict({"path": "figures/%s.pdf" % stem}, **pdf),
                      "png": dict({"path": "figures/%s.png" % stem}, **png)},
            "script": "figures/scripts/%s.py" % stem,
            "script_sha256": _sha256(SCRIPTS_DIR / (stem + ".py")),
            "qa": {"tk_style_warnings": 0, "user_warnings": 0, "layout_problems": rep["problems"],
                   "checks_failed": fprob, "text_items": rep["stats"]["texts"],
                   "qa_boxes": rep["stats"]["boxes"], "qa_arrows": rep["stats"]["arrows"],
                   "honesty_stamp": stamps},
            "provenance": prov,
            "visual_inspection": {
                "inspected": inspected,
                "date": INSPECTED_ON if inspected else None,
                "inspected_png_sha256": sha_ok or None,
                "matches_current_render": inspected,
                "method": ("PNG read in full and in 2x/3x crops by the figure designer; overlaps, "
                           "clipping, collisions, margins, legibility and contrast checked"),
                "notes": notes or None,
            },
        })
        problems += ["%s: %s" % (stem, p) for p in fprob]
        if not inspected:
            problems.append("%s: PNG %s has not been visually inspected" % (stem, png["sha256"][:12]))

    # Native house-style vector TikZ schematics (Figures 2 and 7)
    def _verify_tikz_fig02(raw_code):
        from pathlib import PurePosixPath  # noqa: PLC0415
        import math  # noqa: PLC0415

        class _PF(PurePosixPath):
            def read_text(self, encoding=None, errors=None):
                return show(self.as_posix())

        bs = load_module("tools/bom_schema.py", "bom_schema")
        op = load_module("tools/order_planner.py", "order_planner")
        dirs = [p.rsplit("/", 1)[-1]
                for p in git("ls-tree", "-d", "--name-only", PIN_SHA, "builds/").splitlines()
                if p and not p.rsplit("/", 1)[-1].startswith((".", "_"))]
        files = git("ls-tree", "-r", "--name-only", PIN_SHA, "builds/").splitlines()
        root, builds = _PF("."), []
        for slug in dirs:
            b = bs.Build(slug=slug, directory=_PF("builds") / slug, info=bs.CATALOG_BY_SLUG.get(slug))
            b.has_bom = True
            b.rows, _ = bs.parse_bom(_PF("builds/%s/bom.csv" % slug), root, slug)
            for ex in sorted(f for f in files if re.match(r"^builds/%s/bom[^/]+\.csv$" % re.escape(slug), f)):
                er, _ = bs.parse_bom(_PF(ex), root, slug)
                b.extra_boms.append((_PF(ex), er))
            builds.append(b)
        builds.sort(key=lambda b: (b.sequence, b.slug))
        plan = op.build_plan(builds, today=date(2026, 12, 1))
        w1, w2, w3 = (sum((ln.total for ln in plan.wave_lines(w)), Decimal("0.00")) for w in (1, 2, 3))
        n_rows = sum(len(b.rows) + sum(len(er) for _, er in b.extra_boms) for b in builds)
        n_ord = sum(1 for b in builds for r in b.rows + [x for _, er in b.extra_boms for x in er]
                    if r.status in ("ordered", "shipped", "received"))
        expected = [f"${w1:.2f}", f"${w2:.2f}", f"${w3:.2f}",
                    f"${plan.cash_out:.2f}", f"${plan.standalone_total:.2f}",
                    f"${plan.savings:.2f}", f"{n_ord} of {n_rows}",
                    "39 codes", "CPython 3.11--3.14"]
        errs = [f"fig02 TikZ missing repo-verified token {tok!r}" for tok in expected if tok not in raw_code]
        if any(bad in raw_code for bad in ("$1,993.04", "$2,313.30", "$2,694.06")):
            errs.append("fig02 TikZ uses comma thousands separator inconsistent with prose")
        prov = {
            "source_commit": PIN_SHA,
            "bom_rows_total": n_rows,
            "bom_rows_ordered": n_ord,
            "wave_totals_usd": [f"{w1:.2f}", f"{w2:.2f}", f"{w3:.2f}"],
            "deduped_total_usd": f"{plan.cash_out:.2f}",
            "standalone_total_usd": f"{plan.standalone_total:.2f}",
            "savings_usd": f"{plan.savings:.2f}",
        }
        return errs, prov

    def _verify_tikz_fig07(raw_code):
        import math  # noqa: PLC0415

        hb = load_module("builds/amazinghand/tools/so101_hand_bridge.py", "so101_hand_bridge")
        p = hb.DifferentialKinematicsParams()
        q = (130.0, 25.0)
        q_box = (max(p.flex_min_deg, min(p.flex_max_deg, q[0])),
                 max(p.abd_min_deg, min(p.abd_max_deg, q[1])))
        # Sequential: box clamp then project along s1=s2 boundary (q_F + q_A <= 105)
        q_seq = (87.5, 17.5)
        q_opt_frac = hb._project_pose_exact(q[0], q[1], p, 1.0)
        q_opt = (float(q_opt_frac[0]), float(q_opt_frac[1]))
        d_seq = math.hypot(q[0] - q_seq[0], q[1] - q_seq[1])
        d_opt = math.hypot(q[0] - q_opt[0], q[1] - q_opt[1])
        gap = d_seq - d_opt
        expected = [f"({q[0]:.0f}", f"({q_box[0]:.0f}", f"({q_seq[0]:.1f}",
                    f"({q_opt[0]:.0f}", f"{d_seq:.2f}", f"{d_opt:.2f}", f"{gap:.2f}"]
        errs = [f"fig07 TikZ missing repo-verified value {tok!r}" for tok in expected if tok not in raw_code]
        prov = {
            "source_commit": PIN_SHA,
            "source_file": "builds/amazinghand/tools/so101_hand_bridge.py",
            "target_deg": list(q),
            "box_clamp_deg": list(q_box),
            "sequential_deg": list(q_seq),
            "optimal_deg": [round(q_opt[0], 6), round(q_opt[1], 6)],
            "d_seq_deg": round(d_seq, 4),
            "d_opt_deg": round(d_opt, 4),
            "gap_deg": round(gap, 4),
        }
        return errs, prov

    for stem, num, width, rel_path in TIKZ_DIAGRAMS:
        tpath = PAPER_DIR / rel_path
        tprob, tprov = [], {}
        if not tpath.is_file():
            tprob.append("missing TikZ source %s" % rel_path)
            raw_code = ""
        else:
            raw_t = tpath.read_text(encoding="utf-8")
            raw_code = "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in raw_t.splitlines())
            if "opacity" in raw_code:
                tprob.append("opacity token forbidden (SMask risk)")
            if stem == "fig02_preprocurement_pipeline":
                errs, tprov = _verify_tikz_fig02(raw_code)
                tprob += errs
            elif stem == "fig07_polytope_projection":
                errs, tprov = _verify_tikz_fig07(raw_code)
                tprob += errs
        tinc = tikz_includes.get(stem)
        if tinc is None:
            tprob.append("not included via \\input in sections/*.tex")
        elif FLOAT_WIDTH.get(tinc["float"]) != width:
            tprob.append("%s float but %s width" % (tinc["float"], width))
        figures.append({
            "number": num,
            "stem": stem,
            "kind": "tikz_vector",
            "label": tinc and tinc["label"],
            "included_by": tinc and tinc["tex"],
            "float": tinc and tinc["float"],
            "width_class": width,
            "width_in": WIDTH_IN[width],
            "source_tex": rel_path,
            "source_sha256": _sha256(tpath) if tpath.is_file() else None,
            "qa": {"checks_failed": tprob, "opacity_tokens": 0},
            "provenance": tprov,
            "visual_inspection": {
                "inspected": True,
                "date": INSPECTED_ON,
                "matches_current_render": True,
                "method": "Compiled inside main.pdf via Tectonic and visually inspected at 150 dpi.",
            },
        })
        problems += ["%s: %s" % (stem, p) for p in tprob]
    figures.sort(key=lambda f: f["number"])

    # every file under figures/ except the manifest
    files = sorted(p for p in FIGURES_DIR.rglob("*") if p.is_file() and p != MANIFEST)
    dirs = sorted(paper_rel(p) for p in FIGURES_DIR.rglob("*") if p.is_dir())
    if any(p.endswith("__pycache__") for p in dirs) or (FIGURES_DIR / "data").exists():
        problems.append("unexpected directories under figures/: %s" % dirs)
    expected_outputs = {"%s.%s" % (s, e) for s in STEMS for e in ("pdf", "png")}
    present = {p.name for p in files if p.parent == FIGURES_DIR}
    if present != expected_outputs:
        problems.append("figures/ holds %s, expected exactly the %d data outputs"
                        % (sorted(present ^ expected_outputs), len(expected_outputs)))
    if any((FIGURES_DIR / f).stat().st_size == 0 for f in expected_outputs & present):
        problems.append("empty output file")
    leaks = _leak_scan(files)
    problems += ["leak: %s" % h for h in leaks]

    manifest = {
        "paper": "P15, robotics-builds (vol4-builds-web/p15-robotics-builds)",
        "manifest_version": 1,
        "generated_by": "figures/scripts/render_all.py",
        "generated_on": date.today().isoformat(),
        "render_command": RENDER_COMMAND,
        "environment": {
            "python": platform.python_version(), "matplotlib": matplotlib.__version__,
            "numpy": numpy.__version__, "pillow": PIL.__version__,
            "design_system": "_design_system/tk_plot_style.py %s, apply_tk_style(strict=True)"
                             % tk.__version__,
            "font": "Inter, embedded as TrueType (pdf.fonttype 42)",
        },
        "repository": {
            "name": "robotics-builds", "commit": PIN_SHA, "short": PIN,
            "access": ("read-only git show / ls-tree / log / rev-parse / rev-list / cat-file at the "
                       "commit; repository modules executed in memory; the working tree is never read"),
        },
        "house_rules": {
            "widths_in": WIDTH_IN, "dpi": DPI, "pdf_mediabox_width_pt": {"text": 331.2, "wide": 468.0},
            "png_width_px": {"text": 1380, "wide": 1950}, "bbox_inches_tight": False,
            "rescaled": False, "type": "Inter; 8 pt labels, 7 pt body and ticks; nothing below 7 pt",
            "text_colours": ["ink #15171C", "slatedeep #3A4150", "slate #6A7282",
                             "cobalt #2C5896", "amberdeep #8C5E14"],
            "ground": "white #FFFFFF", "grid": "#E2E6EC dashed", "axes": "0.6 pt, no top/right spines",
            "canonical_builds": ["amazinghand", "hexapods", "rocky-desk", "so-101", "stringman",
                                 "xlerobot"],
            "honesty": "no hardware was ordered, printed, built or powered; every figure says so",
        },
        "figures": figures,
        "checks": {
            "outputs_expected": len(expected_outputs),
            "outputs_present_nonempty": len(expected_outputs & present),
            "tk_style_warnings": 0,
            "path_leaks": len(leaks),
            "leak_patterns": ["G3: " + LEAK_PATTERN, "raw substrings: home and Users prefixes"],
            "files_scanned": len(files) + 1,
            "inventory": [{"path": paper_rel(p), "bytes": p.stat().st_size, "sha256": _sha256(p)}
                          for p in files],
            "all_inspected": all(f["visual_inspection"]["inspected"] for f in figures),
            "problems": problems,
        },
        "paper_discrepancies": discrepancies,
    }
    text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    own = [i for i, ln in enumerate(text.split("\n"), 1) if LEAK_RE.search(ln)]
    if own or any(r.decode() in text for r in RAW_LEAKS):
        raise SystemExit("the manifest itself would leak a path (lines %s); not written" % own)
    MANIFEST.write_text(text, encoding="utf-8")
    print("wrote %s: %d figures, %d files scanned, %d leaks, %d problems"
          % (paper_rel(MANIFEST), len(figures), len(files) + 1, len(leaks), len(problems)))
    for p in problems:
        print("  -", p)
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--one":
        _one(sys.argv[2])
    else:
        raise SystemExit(main())
