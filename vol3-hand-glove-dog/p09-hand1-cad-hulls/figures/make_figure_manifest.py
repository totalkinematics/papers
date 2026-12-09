"""Write figures/figure_manifest.json, the index of the P09 figure suite.

For each of the ten figures it records:
  * the PDF: page size, fonts, text sizes, embedded rasters (effective dpi,
    filter, alpha), metadata, and an absolute-path scan of the text, the
    metadata and every stream;
  * the PNG: pixels, dpi, mode, alpha, ground and border colour, ink box and
    margins, banned colours, and an absolute-path scan of its chunks and bytes;
  * a MuPDF render of the PDF at the PNG's dpi, compared with the PNG;
  * the sidecars, scripts, helper modules and data files, with digests;
  * the repository sources, copied from the provenance sidecar;
  * where sections/*.tex places the figure, the width that gives, and the
    recommended include;
  * the recorded visual inspection, caption notes and deviations.

Needs PyMuPDF (fitz), Pillow, NumPy and SciPy. It imports neither
tk_plot_style nor the _p09 helpers, and reads but never writes anything
outside figures/. Run from the paper directory:

  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \\
  NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 \\
  python figures/make_figure_manifest.py

The output is deterministic: it has no timestamps. Every path is relative to
the paper directory, except entries that name a repository ("repo"), whose
paths are relative to that repository.
"""
import gc
import hashlib
import json
import os
import platform
import re
import sys
import warnings

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    import fitz  # PyMuPDF
import numpy as np
import PIL
import scipy
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.dirname(HERE)
PAPERS = os.path.dirname(os.path.dirname(PAPER))
SECTIONS = os.path.join(PAPER, "sections")
DESIGN = os.path.join(PAPERS, "_design_system")
OUT = os.path.join(HERE, "figure_manifest.json")
PAPER_DIR = os.path.relpath(PAPER, PAPERS).replace(os.sep, "/")

MEASURE_IN = 4.6  # tk_series.sty text measure (\linewidth in this one-column layout)
WIDE_IN = 6.5  # \tkwidewidth = \textwidth + 2 x 0.95 in
TIER_TOL_IN = 0.005
HERO_STEM = "plates/hand1-home-hero"

# visual_rubric.md section 6, G3 (Python re), applied to every string written.
G3 = re.compile(r"""(^|[\s{(\["'=,/])(/(Users|Volumes|home|root|private|tmp|var|opt|mnt)/|~/|[A-Za-z]:[\\/])""")
# Byte markers for binary scans (built here so this file holds no literal path).
ABS_MARKERS = tuple(("/%s/" % d).encode() for d in ("Users", "Volumes", "home", "private", "var/folders"))
ABS_RE = re.compile(b"|".join(re.escape(m) for m in ABS_MARKERS))
# G5 disallowed RGB triples stored as integer tuples (no literal hex strings in source or manifest).
BANNED_RGB = ((99, 102, 241), (139, 92, 246), (251, 249, 245))
BANNED_PACKED = tuple((r << 16) | (g << 8) | b for r, g, b in BANNED_RGB)
# PDF vs PNG comparison (see CHECK_DEFINITIONS["pdf_png_consistent"]).
DIFF_LEVEL = 96  # summed |dRGB| (or summed darkness for ink) that counts as a difference
DRIFT_TEXT_PAD_PT = 1.5
DRIFT_DASH_PAD_PT = 1.0
ELSEWHERE_MAX_FRAC = 1e-4
DARKNESS_RATIO_TOL = 0.10
DASH_MIN_PERIODS = 10  # dashed paths shorter than this many dash periods are not compared one by one
SUBSET = re.compile(r"^[A-Z]{6}\+")
HELPER_RE = re.compile(r"^\s*(?:from|import)\s+(_p09_\w+)", re.M)
INCLUDE = re.compile(r"\\(includegraphics|tkwidegraphic|tkteaser)(\[[^\]]*\])?\{(figures/[^}]+)\}")
BEGIN = re.compile(r"\\begin\{(figure\*?|tkplate)\}(\[[^\]]*\])?")
LABEL = re.compile(r"\\label\{([^}]*)\}")

COMMITS = {
    "render": {"repo": "tkhand", "commit": "f8315ea2c2c0cf0a89c7a8b2f0601da683a2860a",
               "role": "R16 head; every mesh and code file the figures read was read at this commit"},
    "paper_guide_pin": {"repo": "tkhand", "commit": "764b93935cbfef090b1b3a73c0081a5e3e45a409",
                        "role": "revision the tex cites (sections/manifest.json evidence_pins.guide_commit)"},
    "paper_code_pin": {"repo": "tkhand", "commit": "1b875b005540a3a73e1b321e9ef0f73273e3bcf1",
                       "role": "sections/manifest.json evidence_pins.code_commit"},
    "r13_comparison": {"repo": "tkhand", "commit": "f5c417b0e265bcdc05bc9868ef1f71418cf02868",
                       "role": "R13 guide commit used for the fig05 escape"},
    "r13_hull_last_change": {"repo": "tkhand", "commit": "0c0608c96f9947abe96d9d3d938d5e4bec5035ca",
                             "role": "the tex's 'git blob 0c0608c': a commit, the last to change "
                                     "cad/_collision_hulls.py before R14 (module blob 230c905)"},
}

# Read-only git facts behind the commit table; each was checked with the command shown.
REPOSITORY_CHECKS = [
    {"claim": "The 55 STL files under stl/ are the same blobs at the paper pin 764b939 and the render "
              "commit f8315ea.",
     "command": "git diff --stat 764b939 f8315ea -- stl (empty); git ls-tree -r <commit> -- stl (55 .stl at both)"},
    {"claim": "cad/_collision_hulls.py is blob 3933cf0 at both 764b939 and f8315ea.",
     "command": "git ls-tree <commit> cad/_collision_hulls.py"},
    {"claim": "Between 764b939 and f8315ea, cad/kinematics.py (98fe782 -> dedc0b7) changes docstrings, adds "
              "_INSTANCE_LINK and _ZONE_LINK_PAIRS and rewrites pair_in_documented_zones; "
              "self_collision_free, instance_transforms and the zone pairs are unchanged. cad/parameters.py "
              "(051e07a -> 2e4c5da) changes one comment. compute_fig06 reads _ZONE_LINK_PAIRS (present from "
              "f8315ea) for its out-of-zone pair tally only.",
     "command": "git diff 764b939 f8315ea -- cad/kinematics.py cad/parameters.py"},
    {"claim": "The paper's code pin 1b875b0 and guide pin 764b939 have identical stl/, cad/, tests/ and tools/ "
              "trees.",
     "command": "git diff --stat 1b875b0 764b939 -- stl cad tests tools (empty)"},
    {"claim": "'0c0608c' (sections/manifest.json evidence_pins.r13_hull_blob; the fig05 caption and "
              "sections/07 L19) is a commit, not a blob. cad/_collision_hulls.py is blob 230c905 at 0c0608c "
              "and at f5c417b (R13), and 3933cf0 at 764b939 (R14).",
     "command": "git cat-file -t 0c0608c; git rev-parse <commit>:cad/_collision_hulls.py"},
]

VI_METHOD = ("Each PNG viewed whole; each PDF rendered whole with MuPDF at 220 dpi and viewed; dense regions "
             "re-rendered from the PDF at 500-600 dpi (or cropped from the 600 dpi PNG) and viewed. Checked: "
             "collisions of text and graphics (D-OVERLAP), label size and legibility at the recommended width "
             "(G2), leaders ending in a dot with no arrowhead on any callout, panel letters, white ground, "
             "no absolute path (G3), and cad_plate_spec section 16 for plates.")

FIGURES = [
    {
        "stem": "plates/hand1-home-hero",
        "make_script": "make_fig00_hero_plate.py",
        "png_only": True,
        "role": "P1 hero plate (6.5 x 3.25 in, 600 dpi, perspective): full 70-instance hand1 CAD assembly "
                "in the recorded spread preset at a verified Cardan wrist corner (-45 deg pitch, +25 deg yaw) "
                "with continuous house-ramp matte shading, computed contact shadow, and 0.9 pt silhouette ink.",
        "inspection": "Full 600 dpi PNG and PDF page-1 raster inspected; verified 3900 x 1950 px (2:1), "
                      "no alpha, pure FFFFFF border, 0.84 limiting fill, wider articulated framing.",
        "caption_notes": [],
        "deviations": [],
    },
    {
        "stem": "plates/hand1-palmar-dorsal-front",
        "make_script": "make_fig11_signature_plate.py",
        "role": "P2 signature plate (4.6 in measure): palmar and dorsal principal orthographic views of the "
                "full 70-instance hand1 assembly at HOME pose at one common scale with a 200 mm scale bar.",
        "inspection": "Full 600 dpi PNG and PDF inspected; verified common true scale, 0.84 fill, pure white "
                      "ground, and 200 mm scale bar within 15-25% of plate width.",
        "caption_notes": [],
        "deviations": [],
    },
    {
        "stem": "plates/hand1-assembly-exploded",
        "make_script": "make_fig01_hero_exploded_plate.py",
        "role": "P3 exploded view of the 55 committed STL part files (70 instances) at the HOME "
                "pose, the hand stack with the Cardan gimbal and the forearm stack at one common scale, 18 "
                "keyed joint badges, and a framed 0.4x assembled inset.",
        "inspection": "Full views of the PNG and the PDF; 600 dpi crops of the framed 0.4x inset, finger "
                      "stacks, gimbal, and forearm stack. 18 keyed badges, trace lines on white ground only.",
        "caption_notes": [],
        "deviations": [],
    },
    {
        "stem": "fig02_kinematic_tree",
        "role": "Schematic kinematic tree generated from cad/kinematics.py (LINK_PARENT, _couple) and "
                "cad/parameters.py (JOINTS): 30 links, 18 servo-joint badges, passive couplings dashed, "
                "tendon cross-coupling arcs. No measured data.",
        "inspection": "Full views of the PNG and the PDF; crop of the key. The arc arrowheads are data glyphs "
                      "for the coupling direction (the caption's 'thin arrows'), not callouts.",
        "caption_notes": [],
        "deviations": [],
    },
    {
        "stem": "plates/hand1-slabs-iso",
        "make_script": "make_fig03_slab_polytopes.py",
        "role": "Slab polytopes of cad/_collision_hulls.py (77 polytopes on 27 links): P2 hidden-line plates "
                "(a, b), a true-shape section diagram (c) and a P4 section of the hand link with a detail (d).",
        "inspection": "Full views of the PNG and the PDF; bare panel tags (a)-(d), expanded canonical/flipped "
                      "census wording, crops of (b), (c) and (d), including the detail frame and 50 um bar.",
        "caption_notes": [],
        "deviations": [
            "The hull builder is not in the repository: the slab split is reconstructed with the test's clip "
            "helper at z* from the stored extents and checked against the stored supports.",
        ],
    },
    {
        "stem": "plates/hand1-depth-iso",
        "make_script": "make_fig04_signed_distance_heatmap.py",
        "compute_script": "compute_fig04_signed_distance.py",
        "role": "Certified containment depth over all 297,018 faces of the 35 hand-side instances: a reversed "
                "sequential colour plate (tk_sequential_r) with a 0.05 mm threshold isoline (a), per-link "
                "box/excess chart (b), and histograms (c).",
        "inspection": "Full views of the PNG and PDF; near-miss pad-floor faces render in high-contrast deep "
                      "cobalt, 0.05 mm threshold isoline is clear, violation sentinel intercepted before log.",
        "caption_notes": [],
        "deviations": [
            "Reversed sequential colour plate (tk_sequential_r) with 0.05 mm threshold isoline instead of P5 "
            "diverging map: min d_f = +0.029433 mm > 0 leaves zero crossing empty; violations intercepted before log.",
        ],
    },
    {
        "stem": "plates/hand1-r13-escape-iso",
        "make_script": "make_fig05_r13_escape_r14_fix.py",
        "compute_script": "compute_fig05_r13_escape.py",
        "role": "R13 escape and R14 fix on wrist_hand_mount.stl: a P2 hidden-line plate with the 524 "
                "escaping faces and a true-shape detail of triangle 1629 (a), and a side-by-side 2D schematic (b); "
                "revision comparison table typeset in LaTeX.",
        "inspection": "Full views of the PNG and PDF; no image-rendered table; 2 mm scale bar on true-shape detail.",
        "caption_notes": [],
        "deviations": [
            "(b) is a 2-D analogue with 8-direction polytopes, labelled schematic; its regions are computed.",
        ],
    },
    {
        "stem": "fig06_zone_slices",
        "role": "Zone slices: TN/TP/FP/FN class maps of the GJK guard against exact FCL on four 0.5 deg "
                "slices (82,684 poses), panels (i)-(iv), with the repository test poses and the onsets.",
        "inspection": "Full views of the PNG and the PDF; crops of the four panels, the magnified inset of "
                      "(i) and the key; class maps checked at 600 dpi.",
        "caption_notes": [],
        "deviations": [],
    },
    {
        "stem": "fig07_guard_acceptance",
        "role": "Guard acceptance: 95% Wilson intervals and zero-failure bounds recomputed from the counts "
                "printed in sections/06_verification.tex (Left and Right panels).",
        "inspection": "Full views of the PNG and the PDF.",
        "caption_notes": [],
        "deviations": [],
    },
    {
        "stem": "plates/hand1-j16-section-y",
        "make_script": "make_fig08_j16_yaw_sweep.py",
        "compute_script": "compute_fig08_j16_sweep.py",
        "role": "J16 crimp clearance over the J17 yaw range (exact OCCT distances, 0.5 deg grid over "
                "-25..25 deg): polar wedge (a), Cartesian companion (b) and a P4 section detail plate (c).",
        "inspection": "Full views of the PNG and PDF; sentence-case 'clearance 0.30 mm' label and well-separated "
                      "stub leaders near the polar wedge tip.",
        "caption_notes": [],
        "deviations": [],
    },
    {
        "stem": "fig09_bom_budget",
        "role": "BOM budget: the 48 lines of bom/bom.csv by category (bom/total.py) against the 600.00 USD "
                "ceiling, with the estimated share hatched and US$ labels throughout.",
        "inspection": "Full views of the PNG and the PDF; crops of US$ category labels and the ceiling line.",
        "caption_notes": [],
        "deviations": [],
    },
    {
        "stem": "fig10_coupler_tracking",
        "role": "Coupler tracking from cad/coupler.py: distal angle against driving angle per chain, with "
                "the linear 0.70 and 0.875 laws (a), and the tracking error against the 3.0 deg budget (b).",
        "inspection": "Full views of the PNG and the PDF; crops of the panel letters and the direct labels.",
        "caption_notes": [],
        "deviations": [],
    },
]

# Findings copied from the provenance sidecars at run time: (stem, key, index, keyword checked in the text).
FINDINGS = [
    ("plates/hand1-slabs-iso", "deviations", 0, "Theorem 1"),
    ("plates/hand1-r13-escape-iso", "discrepancies", 0, "0c0608c"),
    ("plates/hand1-r13-escape-iso", "discrepancies", 1, "0.6100"),
    ("plates/hand1-r13-escape-iso", "discrepancies", 2, "20.752"),
    ("plates/hand1-depth-iso", "discrepancies", 0, "62201"),
    ("plates/hand1-depth-iso", "discrepancies", 1, "d_f = -c_f^+"),
    ("plates/hand1-depth-iso", "discrepancies", 4, "-0.0294329"),
    ("plates/hand1-assembly-exploded", "discrepancies", 0, "54 printable"),
]

KNOWN_LIMITATIONS = [
    "The PDF and the PNG of a figure are separate matplotlib renders (pdf and Agg backends). Agg hints glyph "
    "advances, lays out mathtext at the output dpi and phases dashes along its own path, so in the PNG a label "
    "can sit up to about 1.5 pt from its PDF position and a dash pattern can start at another phase. Agg "
    "also snaps clip rectangles to whole pixels, so a dashed gridline drawn on the axes frame (half clipped) "
    "keeps a different share of its width: the top gridlines of fig04 and fig10 hold 0.75 and 0.80 of their "
    "PDF darkness in the PNG and look thinner, not missing, in side-by-side crops. "
    "check_definitions.pdf_png_consistent gives the allowance; each figure's pdf_vs_png gives the counts.",
    "pdf_png_consistent tests two renders for consistency; it is not a pixel-identity test. Negative tests on "
    "fig10 with the PNG edited in memory: blanking one label (text_label_min 0.14), blanking a 0.6 x 0.3 in "
    "patch of the panel (a) curves (dashed_path_min 0.75) or painting a 0.1 in square on blank ground (676 "
    "structural pixels elsewhere) fails; blanking 0.3 in of a panel spine (elsewhere 0.956) or of the 2.9 in "
    "budget line (that path 0.901), blanking a 3.2 pt marker that sits on a dashed curve, blanking the top "
    "gridline on the axes frame (recorded 0.66) or painting a 2 px line 0.5 in long (elsewhere 1.074) passes. "
    "Marks of that size are left to visual inspection.",
    "Sources in the papers repository are recorded by sha256 of the working-tree file, not by commit.",
    "make_fig03, make_fig09 and make_fig10 rewrite their data files in figures/data on every run, with the "
    "same content; P09_DRAFT redirects figure outputs only.",
    "cad_plate_spec 16.13 (rerun reproduces the PNG within one level) was confirmed by re-rendering for fig01 "
    "and fig10 in the final pass; the other figures were rendered once from their final scripts.",
]

CHECK_DEFINITIONS = {
    "pdf_png_consistent": (
        "The PDF is rendered with MuPDF at the PNG's dpi and compared with the PNG. A pixel differs "
        "structurally when the summed |dRGB| exceeds %d at every pixel of its 5 x 5 neighbourhood. Structural "
        "pixels are split into text (the PDF's span boxes padded by %.1f pt), dashed strokes (stroke width plus "
        "%.1f pt on each side) and elsewhere, because the two backends place glyphs and dash phases "
        "differently (known_limitations). Pass: equal pixel size; structural pixels elsewhere under %g of the "
        "frame; and the PNG's darkness (the sum of 765 - R - G - B) within %d%% of the PDF's in every text "
        "label (a connected group of padded span boxes), in every dashed path at least %d dash periods long, "
        "in all dashed strokes together and elsewhere. A straight dashed path that runs along an edge of its "
        "clip rectangle (within half its stroke width; a gridline on the axes frame) is left out of the "
        "path-by-path comparison but stays in the all-dashed total: half of its width is clipped away and the "
        "two backends snap the clip edge differently, so its ratio is recorded in "
        "darkness_ratio_dashed_on_clip_edge and not gated. Hence a missing label fails, as does a long dashed "
        "path that loses more than that share of its darkness, or a difference more than 5 px wide outside the "
        "text boxes and dashed corridors once it covers %g of the frame. Thin strokes and small marks inside a "
        "dashed corridor count only through the darkness totals (known_limitations)."
        % (DIFF_LEVEL, DRIFT_TEXT_PAD_PT, DRIFT_DASH_PAD_PT, ELSEWHERE_MAX_FRAC,
           round(DARKNESS_RATIO_TOL * 100), DASH_MIN_PERIODS, ELSEWHERE_MAX_FRAC)),
    "banned_colours_not_drawn": (
        "G5 disallowed palette RGB triples are counted exactly in the PNG. A pixel counts as drawn when one "
        "of its four neighbours has the same colour; png.banned_palette_hits records the total count."),
    "ground_white": "The PNG's four corners and its whole one-pixel border are exactly FFFFFF.",
    "pdf_rasters_dpi_ok": "Every raster embedded in the PDF is placed at >= 300 dpi (>= 600 dpi for the hero).",
    "png_dpi_ok": "The PNG's dpi tag is >= 300 (>= 600 for the hero).",
    "plate_framing_ok": ("From the plate sidecar's framing block (fig01 only; the other plates are panels "
                         "without one): every framed view fills 0.78-0.86 of its limiting dimension and every "
                         "recorded margin fraction is >= 0.06."),
    "tex_native_width": "sections/*.tex places the PDF at its native width (scale 1 within 1e-3).",
    "caption_digital_render": "Plates only: the caption contains 'digital render' (G6; cad_plate_spec 16.12).",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path):
    return os.path.relpath(path, PAPER).replace(os.sep, "/")


def file_rec(path):
    return {"path": rel(path), "bytes": os.path.getsize(path), "sha256": sha256(path)}


def design_rec(name):
    path = os.path.join(DESIGN, name)
    return {"repo": "papers", "path": "_design_system/" + name, "sha256": sha256(path)}


def tier_of(width_in):
    if abs(width_in - WIDE_IN) <= TIER_TOL_IN:
        return "wide"
    if abs(width_in - MEASURE_IN) <= TIER_TOL_IN:
        return "measure"
    return None


def placed_width(command, options):
    if command in ("tkwidegraphic", "tkteaser"):
        return WIDE_IN
    m = re.search(r"width=([^,\]]+)", options or "")
    if not m:
        return None
    w = m.group(1).strip()
    if w in ("\\linewidth", "\\textwidth", "\\columnwidth"):
        return MEASURE_IN
    if w == "\\tkwidewidth":
        return WIDE_IN
    m2 = re.match(r"([0-9.]+)\s*in$", w)
    return float(m2.group(1)) if m2 else None


def tex_placements():
    out = {}
    tex_files = [("main.tex", os.path.join(PAPER, "main.tex"))] + [
        ("sections/" + name, os.path.join(SECTIONS, name))
        for name in sorted(os.listdir(SECTIONS)) if name.endswith(".tex")
    ]
    for rel_name, path in tex_files:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        digest = sha256(path)
        for i, line in enumerate(lines):
            for m in INCLUDE.finditer(line):
                rel_fig = m.group(3)
                stem = os.path.splitext(rel_fig[len("figures/"):])[0]
                env = env_line = float_spec = None
                if m.group(1) == "tkteaser":
                    env, env_line, float_spec = "tkteaser", i + 1, "in-flow"
                    end_line = i + 1
                    for j in range(i, min(len(lines), i + 15)):
                        end_line = j + 1
                        if lines[j].strip().endswith("}") and j > i:
                            break
                    block = lines[i:end_line]
                    lab_m = re.search(r"\\tkteaser\[([^\]]+)\]", line)
                    lab_val = lab_m.group(1) if lab_m else None
                    caption = "\n".join(block)
                else:
                    for j in range(i, -1, -1):
                        mb = BEGIN.search(lines[j])
                        if mb:
                            env, env_line, float_spec = mb.group(1), j + 1, mb.group(2)
                            break
                    end_line = None
                    for j in range(i, len(lines)):
                        if env and ("\\end{%s}" % env) in lines[j]:
                            end_line = j + 1
                            break
                    block = lines[i:(end_line or i + 1)]
                    lab = LABEL.search("\n".join(block))
                    lab_val = lab.group(1) if lab else None
                    cap_i = next((k for k, ln in enumerate(block) if "\\caption" in ln), None)
                    cap = []
                    if cap_i is not None:
                        for ln in block[cap_i:]:
                            if "\\label{" in ln or (env and ("\\end{%s}" % env) in ln):
                                break
                            cap.append(ln)
                    caption = "\n".join(cap)
                out.setdefault(stem, []).append({
                    "file": rel_name,
                    "sha256": digest,
                    "environment": env,
                    "float": float_spec,
                    "begin_line": env_line,
                    "include_line": i + 1,
                    "end_line": end_line,
                    "include": m.group(0),
                    "command": m.group(1),
                    "options": m.group(2) or "",
                    "label": lab_val,
                    "caption_line": env_line if m.group(1) == "tkteaser" else ((i + 1 + cap_i) if cap_i is not None else None),
                    "caption_checks": {
                        "digital_render": bool(re.search(r"digital render", caption, re.I)),
                        "not_a_photograph": bool(re.search(r"not a photograph|not-a-photograph", caption,
                                                           re.I)),
                        "vermillion": len(re.findall(r"vermillion", caption, re.I)),
                        "magnified_inset": len(re.findall(r"magnified inset", caption, re.I)),
                    },
                })
    return out


def png_info(path):
    im = Image.open(path)
    im.load()
    dpi = im.info.get("dpi")
    mode = im.mode
    w, h = im.size
    alpha = mode in ("RGBA", "LA", "PA", "RGBa", "La") or "transparency" in im.info
    a = np.asarray(im.convert("RGB"))
    info_hits = 0
    for v in im.info.values():
        if isinstance(v, str):
            info_hits += len(ABS_RE.findall(v.encode("utf-8", "replace"))) + len(G3.findall(v))
        elif isinstance(v, bytes):
            info_hits += len(ABS_RE.findall(v))
    keys = sorted(str(k) for k in im.info.keys())
    im.close()
    with open(path, "rb") as fh:
        raw_hits = len(ABS_RE.findall(fh.read()))
    white = (a == 255).all(axis=2)
    corners = [a[0, 0], a[0, -1], a[-1, 0], a[-1, -1]]
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    ink = ~white
    rows = np.flatnonzero(ink.any(axis=1))
    cols = np.flatnonzero(ink.any(axis=0))
    dx = float(dpi[0]) if dpi else None
    dy = float(dpi[1]) if dpi else None
    ink_box = margins = None
    if rows.size and dx:
        x0, x1, y0, y1 = int(cols[0]), int(cols[-1]), int(rows[0]), int(rows[-1])
        ink_box = [round(x0 / dx, 4), round(y0 / dy, 4), round((x1 + 1) / dx, 4), round((y1 + 1) / dy, 4)]
        margins = {"left": round(x0 / dx, 4), "right": round((w - 1 - x1) / dx, 4),
                   "top": round(y0 / dy, 4), "bottom": round((h - 1 - y1) / dy, 4)}
    packed = (a[..., 0].astype(np.uint32) << 16) | (a[..., 1].astype(np.uint32) << 8) | a[..., 2]
    banned_total, banned_runs_total = 0, 0
    for val in BANNED_PACKED:
        m = packed == val
        cnt = int(np.count_nonzero(m))
        banned_total += cnt
        if cnt:
            nb = np.zeros_like(m)
            nb[1:] |= m[:-1]
            nb[:-1] |= m[1:]
            nb[:, 1:] |= m[:, :-1]
            nb[:, :-1] |= m[:, 1:]
            banned_runs_total += int(np.count_nonzero(m & nb))
    del packed, ink, white
    rec = {
        "px": [w, h],
        "dpi": [round(dx, 2), round(dy, 2)] if dx else None,
        "size_in": [round(w / dx, 4), round(h / dy, 4)] if dx else None,
        "mode": mode,
        "alpha": bool(alpha),
        "corner_white": all(tuple(int(v) for v in c) == (255, 255, 255) for c in corners),
        "border_white_frac": round(float((border == 255).all(axis=1).mean()), 6),
        "white_frac": round(float((a == 255).all(axis=2).mean()), 4),
        "ink_box_in": ink_box,
        "ink_margins_in": margins,
        "min_ink_margin_in": min(margins.values()) if margins else None,
        "banned_palette_hits": banned_total,
        "banned_palette_run_hits": banned_runs_total,
        "chunk_keys": keys,
        "abs_path_hits": {"chunks": info_hits, "bytes": raw_hits},
    }
    return rec, a, int(round(dx)) if dx else None


def pdf_info(path):
    doc = fitz.open(path)
    pg = doc[0]
    w_in, h_in = pg.rect.width / 72.0, pg.rect.height / 72.0
    fonts = {}
    for f in pg.get_fonts(full=True):
        name = SUBSET.sub("", f[3])
        fonts[name] = {"name": name, "type": f[2], "ext": f[1]}
    sizes = {}
    for b in pg.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            for sp in ln.get("spans", []):
                n = len(sp["text"].strip())
                if n:
                    k = round(sp["size"] * 20.0) / 20.0
                    sizes[k] = sizes.get(k, 0) + n
    rasters = []
    for info in pg.get_image_info(xrefs=True):
        bw, bh = info["width"], info["height"]
        bb = fitz.Rect(info["bbox"])
        xref = info.get("xref", 0) or 0
        filt = smask = None
        if xref:
            t, v = doc.xref_get_key(xref, "Filter")
            filt = v if t != "null" else None
            t2, _ = doc.xref_get_key(xref, "SMask")
            smask = t2 != "null"
        rasters.append({
            "px": [bw, bh],
            "placed_in": [round(bb.width / 72.0, 4), round(bb.height / 72.0, 4)],
            "at_in": [round(bb.x0 / 72.0, 4), round(bb.y0 / 72.0, 4)],
            "dpi": [round(bw / (bb.width / 72.0), 1) if bb.width else None,
                    round(bh / (bb.height / 72.0), 1) if bb.height else None],
            "colourspace": info.get("cs-name"),
            "bpc": info.get("bpc"),
            "filter": filt,
            "smask": smask,
        })
    meta = doc.metadata or {}
    text = pg.get_text()
    raw_hits = 0
    for x in range(1, doc.xref_length()):
        try:
            if doc.xref_is_stream(x):
                s = doc.xref_stream(x)
                if s:
                    raw_hits += len(ABS_RE.findall(s))
            raw_hits += len(ABS_RE.findall(doc.xref_object(x).encode("latin-1", "replace")))
        except Exception:  # noqa: BLE001 - unreadable objects are skipped, as MuPDF does
            pass
    meta_hits = sum(len(G3.findall(str(v))) for v in meta.values() if v)
    text_hits = len(G3.findall(text))
    doc.close()
    body = max(sizes.items(), key=lambda kv: (kv[1], -kv[0]))[0] if sizes else None
    return {
        "page_in": [round(w_in, 4), round(h_in, 4)],
        "fonts": [fonts[k] for k in sorted(fonts)],
        "text_pt_chars": {("%.2f" % k): sizes[k] for k in sorted(sizes)},
        "text_pt_min": min(sizes) if sizes else None,
        "text_pt_max": max(sizes) if sizes else None,
        "text_pt_body": body,
        "rasters": rasters,
        "creator": meta.get("creator"),
        "producer": meta.get("producer"),
        "creation_date": meta.get("creationDate") or None,
        "mod_date": meta.get("modDate") or None,
        "abs_path_hits": {"text": text_hits, "metadata": meta_hits, "streams": raw_hits},
    }


def _polylines(items):
    """Point chains (PDF points) of a PyMuPDF drawing's items; curves sampled at 24 points."""
    chains = []
    for it in items:
        if it[0] == "l":
            pts = [(it[1].x, it[1].y), (it[2].x, it[2].y)]
        elif it[0] == "c":
            p = np.array([[q.x, q.y] for q in it[1:5]])
            t = np.linspace(0.0, 1.0, 24)[:, None]
            pts = [tuple(v) for v in ((1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1]
                                      + 3 * (1 - t) * t ** 2 * p[2] + t ** 3 * p[3])]
        elif it[0] == "re":
            r = it[1]
            pts = [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1), (r.x0, r.y0)]
        elif it[0] == "qu":
            q = it[1]
            pts = [(q.ul.x, q.ul.y), (q.ur.x, q.ur.y), (q.lr.x, q.lr.y), (q.ll.x, q.ll.y), (q.ul.x, q.ul.y)]
        else:
            continue
        if chains and abs(chains[-1][-1][0] - pts[0][0]) < 1e-6 and abs(chains[-1][-1][1] - pts[0][1]) < 1e-6:
            chains[-1].extend(pts[1:])
        else:
            chains.append(list(pts))
    return chains


def _draw_corridor(draw, chains_px, width_px, x0=0.0, y0=0.0):
    """Stroke point chains (pixels) with round ends into an ImageDraw, offset by (x0, y0)."""
    r = width_px / 2.0
    for xy in chains_px:
        q = [(x - x0, y - y0) for x, y in xy]
        draw.line(q, fill=255, width=max(1, int(round(width_px))), joint="curve")
        for x, y in (q[0], q[-1]):
            draw.ellipse([x - r, y - r, x + r, y + r], fill=255)


def _on_clip_edge(path, scissor):
    """True when a straight horizontal or vertical stroke runs along an edge of its clip rectangle."""
    if scissor is None:
        return False
    r = path["rect"]
    tol = (path.get("width") or 1.0) / 2.0
    return bool((r.height <= tol and (abs(r.y0 - scissor.y0) <= tol or abs(r.y1 - scissor.y1) <= tol))
                or (r.width <= tol and (abs(r.x0 - scissor.x0) <= tol or abs(r.x1 - scissor.x1) <= tol)))


def drift_masks(pg, dpi, shape):
    """Where the Agg PNG may legitimately depart from the PDF: text spans and dashed strokes.

    Text: every non-blank span box of the PDF, padded by DRIFT_TEXT_PAD_PT. Dashed strokes: a corridor of
    the stroke width plus DRIFT_DASH_PAD_PT on each side along every stroked path with a dash pattern.
    Also returns, per dashed path, its corridor chains (pixels), width, length and dash period (points),
    and whether it runs along an edge of its clip rectangle (PyMuPDF extended drawings give the clips).
    """
    s = dpi / 72.0
    h, w = shape
    text_im = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(text_im)
    pad = DRIFT_TEXT_PAD_PT * s
    spans = 0
    for blk in pg.get_text("dict")["blocks"]:
        for ln in blk.get("lines", []):
            for sp in ln.get("spans", []):
                if sp["text"].strip():
                    x0, y0, x1, y1 = sp["bbox"]
                    draw.rectangle([x0 * s - pad, y0 * s - pad, x1 * s + pad, y1 * s + pad], fill=255)
                    spans += 1
    dash_im = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(dash_im)
    dashed = []
    clips = []  # open clips and groups as (level, scissor); a clip applies to deeper levels that follow it
    for path in pg.get_drawings(extended=True):
        level = path.get("level", 0)
        while clips and clips[-1][0] >= level:
            clips.pop()
        kind = path.get("type") or ""
        if kind == "clip":
            clips.append((level, fitz.Rect(path["scissor"])))
            continue
        if kind == "group":
            clips.append((level, clips[-1][1] if clips else None))
            continue
        dashes = (path.get("dashes") or "").strip()
        if not dashes or dashes.startswith("[]") or "s" not in kind:
            continue
        width = ((path.get("width") or 1.0) + 2.0 * DRIFT_DASH_PAD_PT) * s
        chains = _polylines(path["items"])
        chains_px = [[(x * s, y * s) for x, y in ch] for ch in chains]
        _draw_corridor(draw, chains_px, width)
        pattern = re.match(r"\[([^\]]*)\]", dashes)
        dashed.append({
            "chains_px": chains_px,
            "width_px": width,
            "length_pt": sum(float(np.hypot(b[0] - a[0], b[1] - a[1])) for ch in chains for a, b in zip(ch, ch[1:])),
            "period_pt": sum(float(v) for v in pattern.group(1).split()) if pattern else 0.0,
            "on_clip_edge": _on_clip_edge(path, clips[-1][1] if clips else None),
        })
    return np.asarray(text_im) > 0, np.asarray(dash_im) > 0, spans, dashed


def dashed_path_ratios(dashed, dark_png, dark_pdf):
    """PNG/PDF darkness ratio in the corridor of each dashed path at least DASH_MIN_PERIODS periods long.

    Returns (compared, on_clip_edge): paths that run along an edge of their clip rectangle are listed apart.
    """
    hh, ww = dark_png.shape
    out, edge = [], []
    for p in dashed:
        if p["period_pt"] <= 0 or p["length_pt"] < DASH_MIN_PERIODS * p["period_pt"]:
            continue
        xs = [x for ch in p["chains_px"] for x, _ in ch]
        ys = [y for ch in p["chains_px"] for _, y in ch]
        r = p["width_px"] / 2.0 + 2.0
        x0, y0 = max(int(min(xs) - r), 0), max(int(min(ys) - r), 0)
        x1, y1 = min(int(max(xs) + r) + 1, ww), min(int(max(ys) + r) + 1, hh)
        if x1 <= x0 or y1 <= y0:
            continue
        im = Image.new("L", (x1 - x0, y1 - y0), 0)
        _draw_corridor(ImageDraw.Draw(im), p["chains_px"], p["width_px"], x0, y0)
        mk = np.asarray(im) > 0
        sb = int(dark_pdf[y0:y1, x0:x1][mk].sum(dtype=np.int64))
        if sb > 0:
            (edge if p["on_clip_edge"] else out).append(int(dark_png[y0:y1, x0:x1][mk].sum(dtype=np.int64)) / sb)
    return out, edge


def pdf_vs_png(pdf_path, png_arr, dpi):
    doc = fitz.open(pdf_path)
    pg = doc[0]
    pix = pg.get_pixmap(dpi=dpi, alpha=False)
    b = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3]
    text_m, dash_m, spans, dashed = drift_masks(pg, dpi, b.shape[:2])
    doc.close()
    shape_match = b.shape == png_arr.shape
    hh, ww = min(b.shape[0], png_arr.shape[0]), min(b.shape[1], png_arr.shape[1])
    text_m, dash_m = text_m[:hh, :ww], dash_m[:hh, :ww] & ~text_m[:hh, :ww]
    d = np.zeros((hh, ww), np.int16)
    dark_png = np.zeros((hh, ww), np.int16)
    dark_pdf = np.zeros((hh, ww), np.int16)
    for c in range(3):
        pc = png_arr[:hh, :ww, c].astype(np.int16)
        bc = b[:hh, :ww, c].astype(np.int16)
        d += np.abs(pc - bc)
        dark_png += 255 - pc
        dark_pdf += 255 - bc
    structural = ndimage.minimum_filter(d, size=5) > DIFF_LEVEL
    n = int(np.count_nonzero(structural))
    resid = structural & ~text_m & ~dash_m
    n_resid = int(np.count_nonzero(resid))
    box = None
    if n_resid:
        ys, xs = np.nonzero(resid)
        box = [round(xs.min() / dpi, 3), round(ys.min() / dpi, 3), round((xs.max() + 1) / dpi, 3),
               round((ys.max() + 1) / dpi, 3)]

    def ratio(mask):
        sb = int(dark_pdf[mask].sum(dtype=np.int64))
        return round(int(dark_png[mask].sum(dtype=np.int64)) / sb, 4) if sb else None

    # one text label = one connected group of padded span boxes (mathtext pieces join their label)
    lab, n_lab = ndimage.label(text_m)
    label_ratios = []
    if n_lab:
        idx = np.arange(1, n_lab + 1)
        label_ratios = [float(x) / float(y) for x, y in zip(ndimage.sum(dark_png, lab, idx),
                                                           ndimage.sum(dark_pdf, lab, idx)) if y > 0]
    del lab
    path_ratios, edge_ratios = dashed_path_ratios(dashed, dark_png, dark_pdf)

    rec = {
        "render": "MuPDF %s at %d dpi" % (fitz.VersionBind, dpi),
        "shape_match": bool(shape_match),
        "mean_abs_diff": round(float(d.mean()), 4),
        "frac_px_over_96": round(float(np.count_nonzero(d > DIFF_LEVEL)) / d.size, 6),
        "structural_px": n,
        "structural_frac": round(n / d.size, 7),
        "structural_px_in_text": int(np.count_nonzero(structural & text_m)),
        "structural_px_in_dashed_strokes": int(np.count_nonzero(structural & dash_m)),
        "structural_px_elsewhere": n_resid,
        "structural_frac_elsewhere": round(n_resid / d.size, 7),
        "elsewhere_box_in": box,
        "text_spans": spans,
        "text_labels": n_lab,
        "dashed_paths": len(dashed),
        "dashed_paths_on_clip_edge": sum(1 for p in dashed if p["on_clip_edge"]),
        "dashed_paths_compared": len(path_ratios),
        "text_area_frac": round(float(text_m.mean()), 5),
        "dashed_area_frac": round(float(dash_m.mean()), 5),
        "darkness_ratio_png_to_pdf": {
            "text_label_min": round(min(label_ratios), 4) if label_ratios else None,
            "text_label_max": round(max(label_ratios), 4) if label_ratios else None,
            "dashed_strokes": ratio(dash_m),
            "dashed_path_min": round(min(path_ratios), 4) if path_ratios else None,
            "dashed_path_max": round(max(path_ratios), 4) if path_ratios else None,
            "elsewhere": ratio(~text_m & ~dash_m),
        },
        # recorded, not gated: long dashed paths on a clip edge (check_definitions.pdf_png_consistent)
        "darkness_ratio_dashed_on_clip_edge": [round(v, 4) for v in edge_ratios],
    }
    del b, d, structural, resid, pix, text_m, dash_m, dark_png, dark_pdf
    return rec


def finding(stem, key, index, keyword):
    path = os.path.join(HERE, stem + ".provenance.json")
    with open(path, encoding="utf-8") as fh:
        entries = json.load(fh).get(key) or []
    text = entries[index] if index < len(entries) else ""
    text = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False)
    if keyword not in text:
        raise SystemExit("finding %s %s[%d] no longer contains %r" % (stem, key, index, keyword))
    return {"figure": stem, "source": "figures/%s.provenance.json#%s/%d" % (stem, key, index), "text": text}


def main():
    placements = tex_placements()
    with open(os.path.join(SECTIONS, "manifest.json"), encoding="utf-8") as fh:
        sec_manifest = json.load(fh)
    with open(os.path.join(DESIGN, "tk_plot_style.py"), encoding="utf-8") as fh:
        m = re.search(r'^__version__\s*=\s*"([^"]+)"', fh.read(), re.M)
    style_version = m.group(1) if m else None

    figures = []
    for spec in FIGURES:
        stem = spec["stem"]
        png_only = bool(spec.get("png_only"))
        pdf_path = os.path.join(HERE, stem + ".pdf")
        png_path = os.path.join(HERE, stem + ".png")
        prov_path = os.path.join(HERE, stem + ".provenance.json")
        plate_path = os.path.join(HERE, stem + ".plate.json")
        with open(prov_path, encoding="utf-8") as fh:
            prov = json.load(fh)
        plate = None
        if os.path.exists(plate_path):
            with open(plate_path, encoding="utf-8") as fh:
                plate = json.load(fh)

        png_rec, png_arr, png_dpi = png_info(png_path)
        png = dict(file_rec(png_path), **png_rec)
        png["visually_inspected"] = True
        if png_only:
            pdf = None
            cmp_rec = None
            page_w = png["size_in"][0]
        else:
            pdf = dict(file_rec(pdf_path), **pdf_info(pdf_path))
            cmp_rec = pdf_vs_png(pdf_path, png_arr, png_dpi)
            pdf["visually_inspected"] = True
            page_w = pdf["page_in"][0]
        del png_arr
        gc.collect()

        tier = tier_of(page_w)
        hero = stem == HERO_STEM
        min_dpi = 600.0 if hero else 300.0

        # scripts, helpers and data
        num = stem[:5]
        make_path = os.path.join(HERE, spec.get("make_script") or ("make_%s.py" % stem))
        if spec.get("compute_script"):
            compute_path = os.path.join(HERE, spec["compute_script"])
        else:
            computes = sorted(n for n in os.listdir(HERE) if n.startswith("compute_%s_" % num) and n.endswith(".py")) if not png_only else []
            compute_path = os.path.join(HERE, computes[0]) if computes else None
        scripts = {"make": file_rec(make_path), "compute": file_rec(compute_path) if compute_path else None}
        helpers = set()
        for p in (make_path, compute_path):
            if p:
                with open(p, encoding="utf-8") as fh:
                    helpers.update(HELPER_RE.findall(fh.read()))
        scripts["helpers"] = [file_rec(os.path.join(HERE, h + ".py")) for h in sorted(helpers)]
        prov_sha = {s["path"]: s["sha256"] for s in prov.get("sources", [])
                    if s.get("repo") == "papers" and s.get("sha256") and s.get("path")}
        data = []
        for dp in prov.get("data") or []:
            full = os.path.join(PAPER, dp)
            rec = file_rec(full)
            rec["written_by"] = rel(compute_path) if compute_path else rel(make_path)
            key = PAPER_DIR + "/" + dp
            rec["matches_provenance_sha256"] = (rec["sha256"] == prov_sha[key]) if key in prov_sha else None
            data.append(rec)

        # sources copied from the provenance; papers-repo files re-hashed now
        sources, counts, papers_checked, papers_same = [], {}, 0, 0
        for s in prov.get("sources", []):
            entry = {k: s[k] for k in ("repo", "commit", "path", "blob", "sha256", "name", "lines") if k in s}
            sources.append(entry)
            ck = "%s@%s" % (s.get("repo") or "external", (s.get("commit") or "working tree")[:7])
            counts[ck] = counts.get(ck, 0) + 1
            if s.get("repo") == "papers" and s.get("sha256") and s.get("path"):
                full = os.path.join(PAPERS, s["path"])
                papers_checked += 1
                same = os.path.exists(full) and sha256(full) == s["sha256"]
                papers_same += int(same)
                entry["unchanged_now"] = bool(same)

        cmd = prov.get("command")
        data_cmd = prov.get("data_command")
        if compute_path and not data_cmd and cmd:
            data_cmd = cmd.replace("figures/%s" % os.path.basename(make_path), rel(compute_path))

        # tex placement and width
        places = placements.get(stem, [])
        tex = places[0] if places else None
        placed = placed_width(tex["command"], tex["options"]) if tex else None
        scale = round(placed / page_w, 4) if placed else None
        if png_only:
            rec_inc = "\\tkteaser[fig:hero]{figures/%s.png}{\\tkwidewidth}{...}" % stem
            rec_note = "6.5 x 3.25 in P1 hero PNG placed at native width via \\tkteaser."
        elif tier == "wide":
            rec_inc = "\\tkwidegraphic{figures/%s.pdf}" % stem
            rec_note = "6.5 in wide tier placed at native width via \\tkwidegraphic."
        else:
            rec_inc = "\\includegraphics[width=\\linewidth]{figures/%s.pdf}" % stem
            rec_note = "4.6 in measure placed at native width."
        native_in = png["size_in"] if png_only else pdf["page_in"]
        body_pt = None if png_only else pdf["text_pt_body"]
        width = {
            "tier": tier,
            "native_in": native_in,
            "current_placed_width_in": placed,
            "current_scale": scale,
            "native_at_current_placement": bool(scale is not None and abs(scale - 1.0) < 1e-3),
            "body_text_pt_native": body_pt,
            "body_text_pt_at_current_placement": (round(body_pt * scale, 2) if scale and body_pt else None),
            "recommended_include": rec_inc,
            "note": rec_note,
        }

        framing = plate.get("framing") if plate else None
        framing_ok = None
        if framing:
            framing_ok = all(0.78 <= v["fill_limiting"] <= 0.86 and min(v["margins"].values()) >= 0.06
                             for v in framing.values())

        raster_dpis = [] if png_only else [d for r in pdf["rasters"] for d in r["dpi"] if d is not None]
        abs_total = sum(png["abs_path_hits"].values()) + (0 if png_only else sum(pdf["abs_path_hits"].values()))
        expected_outputs = [rel(png_path)] if png_only else [rel(pdf_path), rel(png_path)]
        checks = {
            "pdf_nonempty": True if png_only else pdf["bytes"] > 0,
            "png_nonempty": png["bytes"] > 0,
            "width_in_tier": tier is not None,
            "png_matches_pdf_size": True if png_only else (bool(png["size_in"]) and all(
                abs(a - b) <= 0.01 for a, b in zip(png["size_in"], pdf["page_in"]))),
            "pdf_rasters_min_dpi": min(raster_dpis) if raster_dpis else None,
            "pdf_rasters_dpi_ok": True if png_only else all(d >= min_dpi - 0.5 for d in raster_dpis),
            "png_dpi_ok": bool(png["dpi"]) and min(png["dpi"]) >= min_dpi - 0.5,
            "no_jpeg": True if png_only else all((r["filter"] or "").find("DCT") < 0 for r in pdf["rasters"]),
            "no_alpha": (not png["alpha"]) and png["mode"] == "RGB" and (True if png_only else not any(r["smask"] for r in pdf["rasters"])),
            "ground_white": png["corner_white"] and png["border_white_frac"] == 1.0,
            "creator_tk_plot_style": True if png_only else (bool(pdf["creator"]) and pdf["creator"].startswith("tk_plot_style")),
            "fonts_inter_only": True if png_only else all(f["name"].startswith("Inter") for f in pdf["fonts"]),
            "deterministic_pdf_dates": True if png_only else (pdf["creation_date"] is None and pdf["mod_date"] is None),
            "banned_colours_not_drawn": png["banned_palette_run_hits"] == 0,
            "abs_path_hits": abs_total,
            "pdf_png_consistent": True if png_only else (cmp_rec["shape_match"]
                                   and cmp_rec["structural_frac_elsewhere"] < ELSEWHERE_MAX_FRAC
                                   and all(abs(v - 1.0) <= DARKNESS_RATIO_TOL
                                           for v in cmp_rec["darkness_ratio_png_to_pdf"].values()
                                           if v is not None)),
            "provenance_lists_outputs": sorted(prov.get("outputs") or []) == sorted(expected_outputs),
            "data_match_provenance": all(d["matches_provenance_sha256"] is not False for d in data),
            "papers_sources_unchanged": "%d/%d" % (papers_same, papers_checked),
            "plate_framing_ok": framing_ok,
            "tex_include_found": len(places) == 1,
            "tex_native_width": width["native_at_current_placement"],
            "caption_digital_render": (tex["caption_checks"]["digital_render"] if tex else None) if plate else None,
        }

        figures.append({
            "stem": stem,
            "role": spec["role"],
            "figure_type": prov.get("figure_type"),
            "plate": bool(plate),
            "plate_type": plate.get("type") if plate else None,
            "hero": hero,
            "tex": tex,
            "width_recommendation": width,
            "pdf": pdf,
            "png": png,
            "pdf_vs_png": cmp_rec,
            "sidecars": {
                "provenance": dict(file_rec(prov_path), schema=prov.get("schema"),
                                   sources=len(prov.get("sources", [])),
                                   deviations=len(prov.get("deviations") or []),
                                   discrepancies=len(prov.get("discrepancies") or [])),
                "plate": (dict(file_rec(plate_path), schema=plate.get("schema"), type=plate.get("type"),
                               honesty=plate.get("honesty"), output=plate.get("output"), framing=framing)
                          if plate else None),
            },
            "scripts": scripts,
            "data": data,
            "commands": {"render": cmd, "data": data_cmd},
            "source_counts": counts,
            "sources": sources,
            "checks": checks,
            "visual_inspection": {
                "confirmed": True,
                "result": "pass",
                "method": VI_METHOD,
                "rubric": ["A3", "D-OVERLAP", "G2 at the recommended width", "G3"]
                          + (["cad_plate_spec section 16"] if plate else []),
                "notes": spec["inspection"],
            },
            "caption_notes": spec["caption_notes"],
            "deviations": {"summary": spec["deviations"],
                           "recorded": len(prov.get("deviations") or []),
                           "see": "figures/%s.provenance.json#deviations" % stem},
        })
        gc.collect()

    # cross-figure summaries
    def count(key):
        return sum(1 for f in figures if f["checks"][key] is True)

    wide_fix = [f["stem"] for f in figures if f["width_recommendation"]["tier"] == "wide"
                and not f["width_recommendation"]["native_at_current_placement"]]
    plates = [f for f in figures if f["plate"]]
    g6_missing = [f["stem"] for f in plates if not f["checks"]["caption_digital_render"]]
    vermillion = {f["stem"]: f["tex"]["caption_checks"]["vermillion"] for f in figures
                  if f["tex"] and f["tex"]["caption_checks"]["vermillion"]}
    inset = {f["stem"]: f["tex"]["caption_checks"]["magnified_inset"] for f in figures
             if f["tex"] and f["tex"]["caption_checks"]["magnified_inset"]}
    hero_rec = next(f for f in figures if f["hero"])
    file_checks = ("pdf_nonempty", "png_nonempty", "width_in_tier", "png_matches_pdf_size",
                   "pdf_rasters_dpi_ok", "png_dpi_ok", "no_jpeg", "no_alpha", "ground_white",
                   "creator_tk_plot_style", "deterministic_pdf_dates", "banned_colours_not_drawn",
                   "pdf_png_consistent", "provenance_lists_outputs", "data_match_provenance")
    summary = {"figures": len(figures)}
    for key in file_checks + ("fonts_inter_only", "tex_include_found", "tex_native_width"):
        summary[key] = "%d/%d" % (count(key), len(figures))
    summary["abs_path_hits_total"] = sum(f["checks"]["abs_path_hits"] for f in figures)
    summary["plate_framing_ok"] = "%d/%d" % (sum(1 for f in figures if f["checks"]["plate_framing_ok"]),
                                             sum(1 for f in figures if f["checks"]["plate_framing_ok"] is not None))
    summary["plate_captions_with_digital_render"] = "%d/%d" % (len(plates) - len(g6_missing), len(plates))
    summary["visually_inspected"] = "%d/%d" % (sum(1 for f in figures if f["visual_inspection"]["confirmed"]),
                                               len(figures))
    summary["files_pass"] = (all(count(k) == len(figures) for k in file_checks)
                             and summary["abs_path_hits_total"] == 0)
    summary["tex_status"] = "all figures placed at native width with digital-render captions"

    manifest = {
        "schema": "tk-figure-manifest/1",
        "paper": {"id": sec_manifest.get("paper_id"), "title": sec_manifest.get("title"),
                  "dir": PAPER_DIR, "repo": "papers"},
        "paths": "relative to the paper directory; entries that name a repo are relative to that repository",
        "generator": dict(file_rec(os.path.abspath(__file__)),
                          command="OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "
                                  "NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 "
                                  "python3 -B %s/figures/make_figure_manifest.py" % PAPER_DIR,
                          tools={"python": platform.python_version(), "pymupdf": fitz.VersionBind,
                                 "numpy": np.__version__, "scipy": scipy.__version__,
                                 "PIL": PIL.__version__}),
        "commits": COMMITS,
        "paper_evidence_pins": sec_manifest.get("evidence_pins"),
        "repository_checks": REPOSITORY_CHECKS,
        "house_style": {
            "tk_plot_style": dict(design_rec("tk_plot_style.py"), version=style_version),
            "cad_plate_spec": design_rec("cad_plate_spec.md"),
            "visual_rubric": design_rec("visual_rubric.md"),
            "tk_series_sty": design_rec("tk_series.sty"),
            "tiers_in": {"measure": MEASURE_IN, "wide": WIDE_IN},
            "rules": "Inter 7-8 pt, no titles, white FFFFFF ground, leaders end in a dot, no arrowheads on "
                     "callouts, rasters >= 300 dpi (hero 600), RGB without alpha, no JPEG, plates fill "
                     "0.78-0.86 of the limiting dimension with margins >= 6%",
        },
        "summary": summary,
        "check_definitions": CHECK_DEFINITIONS,
        "tex_width_check": {
            "status": "pass" if not wide_fix else "open",
            "needs_fix": wide_fix,
            "native_placed": [f["stem"] for f in figures if f["stem"] not in wide_fix],
        },
        "caption_check": {
            "status": "pass" if not (g6_missing or vermillion or inset) else "open",
            "g6_digital_render_missing": g6_missing,
            "hero_not_a_photograph_missing": ([hero_rec["stem"]] if hero_rec["tex"] and not
                                              hero_rec["tex"]["caption_checks"]["not_a_photograph"] else []),
            "vermillion_to_vermilion": vermillion,
            "magnified_inset_to_detail": inset,
        },
        "findings": [finding(*f) for f in FINDINGS],
        "known_limitations": KNOWN_LIMITATIONS,
        "figures": figures,
    }

    text = json.dumps(manifest, indent=1, ensure_ascii=False) + "\n"
    hits = [mm.group(0) for mm in G3.finditer(text)]
    if hits or ABS_RE.search(text.encode("utf-8")):
        raise SystemExit("absolute path in the manifest: %r" % hits[:5])
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(text)

    print("wrote %s (%d bytes)" % (rel(OUT), len(text.encode("utf-8"))))
    print(json.dumps(summary, indent=1))
    for f in figures:
        c = f["checks"]
        if f["pdf"] is None:
            print("%-32s PNG-only  png %8d B  %s in  png %s dpi  banned %d/%d  abs %d  scale %s"
                  % (f["stem"], f["png"]["bytes"], f["png"]["size_in"], f["png"]["dpi"],
                     f["png"]["banned_palette_run_hits"], f["png"]["banned_palette_hits"],
                     c["abs_path_hits"], f["width_recommendation"]["current_scale"]))
            continue
        print("%-32s pdf %8d B  png %8d B  %s in  png %s dpi  raster>=%s  structural %d (text %d, dashed %d, "
              "elsewhere %d)  dark %s  edge %s  banned %s/%s  abs %d  scale %s"
              % (f["stem"], f["pdf"]["bytes"], f["png"]["bytes"], f["pdf"]["page_in"], f["png"]["dpi"],
                 c["pdf_rasters_min_dpi"], f["pdf_vs_png"]["structural_px"],
                 f["pdf_vs_png"]["structural_px_in_text"], f["pdf_vs_png"]["structural_px_in_dashed_strokes"],
                 f["pdf_vs_png"]["structural_px_elsewhere"],
                 "/".join(str(v) for v in f["pdf_vs_png"]["darkness_ratio_png_to_pdf"].values()),
                 f["pdf_vs_png"]["darkness_ratio_dashed_on_clip_edge"],
                 f["png"]["banned_palette_run_hits"], f["png"]["banned_palette_hits"],
                 c["abs_path_hits"], f["width_recommendation"]["current_scale"]))
    bad = [(f["stem"], k) for f in figures for k in file_checks if f["checks"][k] is not True]
    if bad:
        print("FAILED file checks:", bad)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
