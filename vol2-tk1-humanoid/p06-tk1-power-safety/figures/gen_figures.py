#!/usr/bin/env python3
"""Render the ten P06 figures, check every output, and write figure_manifest.json.

Run from this folder, with the robot checkout at the pinned commit:

    P06_ROBOT_REPO=<robot checkout> python -W error gen_figures.py [--sidecars]

P06_ROBOT_REPO is only read, with `git show`. With it, fig04, fig06 and fig07 re-read their
code and test anchors at 14990fa5; without it they draw from frozen copies and their render
notes say so. fig07 also re-reads the council reports (P06_REPORTS_DIR) and fig10 the council
score table (TK_COUNCIL_TSV) when those are reachable.

Each figure module audits its own text (colour, size, overlaps, canvas edges, and strokes
against text where it asks for the geometry audit) and raises on any problem. Here house-style
warnings are errors too. After drawing, every PDF and PNG is checked again: non-empty; exactly
6.5 in or 4.6 in wide at the module's height; one page with TrueType Inter and no Type 3 fonts;
a 300 dpi RGB raster. The manifest records each figure's files, size, script, LaTeX include,
sources, provenance rows (the T5 evidence-ledger columns in 13_appendices.tex), flags and its
visual-inspection record. It holds no timestamps and no absolute paths. The same inputs and
library versions reproduce the manifest, and every figure, byte for byte.

--sidecars also writes <stem>.provenance.json for each figure, the ledger files that
13_appendices.tex:11 describes. They are off by default.
"""

import os
import sys

sys.dont_write_bytecode = True
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
             "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_var, "1")
os.environ.setdefault("MPLBACKEND", "Agg")

import argparse  # noqa: E402  (the settings above must come first)
import collections  # noqa: E402
import contextlib  # noqa: E402
import glob  # noqa: E402
import hashlib  # noqa: E402
import importlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import warnings  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

STEMS = (
    "fig01_power_architecture",
    "fig02_can_frame_layout",
    "fig03_monitor_state_machine",
    "fig04_prewrite_readback_timing",
    "fig05_bench_confirm_windows",
    "fig06_latch_hierarchy",
    "fig07_fault_coverage",
    "fig08_key_cycle_state_file",
    "fig09_verification_gates",
    "fig10_council_trajectory",
)
MANIFEST = "figure_manifest.json"
WIDTHS_IN = {"wide": 6.5, "text": 4.6}
FLOAT_ENV = {"wide": "figure*", "text": "figure"}
TEXT_WIDTH_IN = 4.6          # tk_series.sty sets textwidth=4.6in: \linewidth inside a float
WIDE_WIDTH_IN = 6.5          # \tkwidewidth
DPI = 300
LEAK_DIRS = ("Users", "Volumes", "home", "root", "private", "tmp", "var", "opt", "mnt")
LEAK_RE = re.compile(
    r"(?:^|[\s{(\[\"'=,/])(/" + "(?:" + "|".join(LEAK_DIRS) + ")/|~" + r"/|[A-Za-z]:[\\/])"
)
CLASSES = ("committed-code", "committed-test", "docstring", "plan-doc", "reviewer-gate",
           "reviewer-probe", "author-check")         # sections/01_introduction.tex:78-79
LEDGER_COLUMNS = ("figure", "quantity", "value", "label", "anchor", "commit_sha")

ROBOT_COMMIT = "14990fa59d98bf824002a00e6d40039211186d16"
COMMITS = (   # short name, full SHA (`git show -s` at the pinned checkout), role in the paper
    ("14990fa5", ROBOT_COMMIT, "pinned commit for every figure; reviewed in R22"),
    ("eaddb6e1", "eaddb6e16d3379903a8d4f2dd786ea3bc3a9c50d",
     "reviewed in R21; source of the eaddb6e1 ghosts"),
    ("f493f1b9", "f493f1b9287daa868661fd1c1d3e9565af401065", "reviewed in R20"),
    ("baeb2e66", "baeb2e6676b839c7a34fcb11f4e69d295485bbc7", "reviewed in R19"),
)
REPO_PATH = re.compile(r"(?:^|[\s(,])(?:lowlevel|tests|docs|sysid)/")
SHA_TAGS = re.compile(r"@([0-9a-f]{7,40}(?:,[0-9a-f]{7,40})*)")

INCLUDE = re.compile(r"\\(tkwidegraphic|includegraphics)\s*(?:\[([^\]]*)\])?\s*\{([^}]*)\}")
BEGIN_FLOAT = re.compile(r"\\begin\{(figure\*?)\}")
END_FLOAT = re.compile(r"\\end\{figure\*?\}")
COMMENT = re.compile(r"(?<!\\)%.*")
WIDTH_OPT = re.compile(r"width\s*=\s*([\d.]*)\s*\\(linewidth|textwidth|columnwidth|tkwidewidth)")

METHOD = ("Each PNG was read at 300 dpi, whole and in zoomed crops, as a journal art director "
          "would: clipped, overlapping or stroke-crossed text; text under 7 pt or set in a hue; "
          "label, leader and arrow placement; grayscale and colour-blind legibility; wording "
          "against the banned list; every number against the paper and its sources. Problems "
          "were fixed in the script and the figure re-rendered and re-read until none were left.")

# sha256 of the PNG that passed the last visual inspection, and what that pass found. A PNG
# that no longer matches is reported as stale and must be inspected again before use.
INSPECTED = {
    "fig01_power_architecture": (
        "653224e9e808763e51fc51b265c3b50de0d82e119da2a8e0ad49dbcbb7d8724f",
        "Whole view clean (R3): explicit italic derived-limit key added in Dump bands inset "
        "(m013), 5,000 mA·h, +2.0 V to +6.0 V, 5 V right-aligned cleanly, dashed 55.2 V line "
        "stops above full-charge label; zero overlaps or edge crowding."),
    "fig02_can_frame_layout": (
        "19dcefdeddf8744460bd1fcb6efa2b3187044e14b42614fce50f3b6fd065bfd6",
        "Whole view clean (R3): expanded box heights and cell widths give >= 2.6 pt horizontal "
        "and >= 3.5 pt vertical padding across all three panels (m013), bare bold (a)/(b)/(c) "
        "labels, zero edge crowding or stroke crossings."),
    "fig03_monitor_state_machine": (
        "80d864b51ebb3dcf92d2255a4bac96b37b302b17d90cfa296a0315791019a80c",
        "Whole view clean (R3): Section 10 spelled out (m013), uniform 8-char eaddb6e1 hash "
        "(m003), all 26 edges verified against xltabular Table A1. Geometry audit passed."),
    "fig04_prewrite_readback_timing": (
        "eafcffec33de9c65c5f5287553bc906f5dc912b13fb1ffaf1daa1c4905b54f63",
        "Whole view clean (R3): redundant bottom prose boxes removed (m012, eliminating the "
        "4.9 pt |Q_p| subscript; min font size 7.00 pt), uniform 1-decimal x-ticks (0.0) and "
        "8-char eaddb6e1 hash (m013, m003). Geometry audit passed."),
    "fig05_bench_confirm_windows": (
        "7222c7a4d5cda35d8023a479ec56ba0dbce5c851e2b3cbd1dfec3a5ae6e1efc3",
        "Whole view clean (R3): extended ylim gives >= 3.2 pt bracket-to-label and >= 3.6 pt "
        "label-to-spine clearances (m011), inset units moved from tick labels to axis label "
        "time (s), tightened panel notes (m012), clipped cleanly to [72, 540] pt."),
    "fig06_latch_hierarchy": (
        "ccc38c1916eb38850087e75405ce3eb609137068a869c0c7f175edf5bfc1e7f0",
        "Whole view clean (R2): increased leader jog clearance below tier rule, merged C7 "
        "note run removes stray spacing. Geometry audit passed."),
    "fig07_fault_coverage": (
        "57c6d7106f4e8dfcd96e607bceb5f134bd183a31de5e9fa4279d745fe93c1871",
        "Whole view clean (R3): non-seeded suites F7/F12/F2/F11 separated cleanly below the "
        "closed log seed axis (m010), n/a: no ticks keyed in KEY2, uniform 8-char commit "
        "hashes (m003), tightened footer and notes (m012). Geometry audit passed."),
    "fig08_key_cycle_state_file": (
        "6914e0dfa6ce819ef3bcf6c699d8a33e84167e02e49cbb366adb0ac204735392",
        "Whole view clean: StateDirectory=tk1 and daemon state dir replace absolute host paths, "
        "16,384 bytes formatted, O5 marker clean. Geometry audit passed."),
    "fig09_verification_gates": (
        "5e4390c8b536fc36466f1da5a72da9e23c0058d84c4f3d9ba50219b4506de808",
        "Whole view clean (R3): legend marker centers computed from outer half-widths for "
        "uniform 4.5 pt marker-to-text gaps (m013), hollow diamond for Run A 19/21. Geometry passed."),
    "fig10_council_trajectory": (
        "f15f43024c0d7198271592b76309da667d39183cf2ab896cb4c348214e92f801",
        "Whole view clean (R3): Runs A/B/C on house TK_CYCLE (cobalt solid, vermilion dashed, "
        "green dotted), distinct slate long-dashed 10/10 ceiling, even y-ticks [6, 8, 10] "
        "(m009), uniform 8-char hashes (m003), tightened footer (m012). Geometry passed."),
}


class GenError(RuntimeError):
    """A figure, one of its files, or its LaTeX include failed a check."""


def rel(path):
    return os.path.relpath(path, PAPER).replace(os.sep, "/")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 16), b""):
            digest.update(block)
    return digest.hexdigest()


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def leak_scan(named_texts):
    hits = ["%s contains %r" % (name, m.group(1))
            for name, text in named_texts
            for m in LEAK_RE.finditer(text)]
    if hits:
        raise GenError("absolute or home paths:\n" + "\n".join(hits))


# ---------------------------------------------------------------------------
# Provenance
# ---------------------------------------------------------------------------
def commit_sha(anchor):
    """Full SHA of the robot commit an anchor cites (a list if several), or None.

    Semicolons separate the parts of an anchor. A part naming a robot-repository path
    (lowlevel/, tests/, docs/, sysid/) cites the commit in its @sha tag, or the pinned commit
    when it has none. Council reports, paper sections, the design plan and the score table are
    not in the robot repository, so parts naming only those cite no commit.
    """
    found = []
    for part in anchor.split(";"):
        if not REPO_PATH.search(part):
            continue
        tags = [t for group in SHA_TAGS.findall(part) for t in group.split(",")]
        for tag in tags or [ROBOT_COMMIT]:
            hits = {full for _short, full, _role in COMMITS if full.startswith(tag)}
            if len(hits) != 1:
                raise GenError("anchor %r cites commit %r, which COMMITS does not name"
                               % (anchor, tag))
            full = hits.pop()
            if full not in found:
                found.append(full)
    if not found:
        return None
    return found[0] if len(found) == 1 else found


def ledger_rows(stem, meta):
    rows, problems = [], []
    for row in meta["provenance"]:
        if len(row) != 4:
            problems.append("%s: provenance row %r is not (quantity, value, label, anchor)"
                            % (stem, row))
            continue
        quantity, value, label, anchor = row
        if label not in CLASSES:
            problems.append("%s: %r has provenance class %r" % (stem, quantity, label))
        if not all(isinstance(f, str) and f.strip() for f in (quantity, value, anchor)):
            problems.append("%s: provenance row %r has an empty field" % (stem, row))
            continue
        rows.append(dict(figure=stem, quantity=quantity, value=value, label=label,
                         anchor=anchor, commit_sha=commit_sha(anchor)))
    return rows, problems


# ---------------------------------------------------------------------------
# LaTeX includes
# ---------------------------------------------------------------------------
def section_files():
    """Section files in the paper's order (sections/manifest.json), else by name."""
    listing = os.path.join(PAPER, "sections", "manifest.json")
    if os.path.isfile(listing):
        with open(listing, encoding="utf-8") as fh:
            names = json.load(fh).get("section_files") or []
        paths = [os.path.join(PAPER, "sections", n) for n in names]
        if paths and all(os.path.isfile(p) for p in paths):
            return paths
    return sorted(glob.glob(os.path.join(PAPER, "sections", "*.tex")))


def latex_includes():
    """Map each included figure stem to where and how sections/*.tex includes it."""
    found, problems, floats = {}, [], 0
    for path in section_files():
        env = None
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                code = COMMENT.sub("", line)
                begin = BEGIN_FLOAT.search(code)
                if begin:
                    env, floats = begin.group(1), floats + 1
                for inc in INCLUDE.finditer(code):
                    macro = inc.group(1)
                    target = inc.group(3).strip()
                    stem, ext = os.path.splitext(os.path.basename(target))
                    where = "%s:%d" % (rel(path), n)
                    if os.path.dirname(target) != "figures" or ext != ".pdf":
                        problems.append("%s includes %r, not figures/<stem>.pdf" % (where, target))
                    if stem in found:
                        problems.append("%s includes %s a second time" % (where, stem))
                    found[stem] = dict(file=rel(path), line=n, include=where, environment=env,
                                       macro=macro,
                                       options=(inc.group(2) or "").strip(),
                                       print_number=floats if env else None)
                if END_FLOAT.search(code):
                    env = None
    missing = [s for s in STEMS if s not in found]
    extra = sorted(set(found) - set(STEMS))
    if missing:
        problems.append("sections/*.tex includes none of %s" % missing)
    if extra:
        problems.append("sections/*.tex includes figures this build does not draw: %s" % extra)
    if problems:
        raise GenError("\n".join(problems))
    return found


def print_size(inc, width_in):
    """Printed width (in) and scale of an include, taking \\linewidth as 4.6 in."""
    if inc.get("macro") == "tkwidegraphic":
        return WIDE_WIDTH_IN, round(WIDE_WIDTH_IN / width_in, 3)
    m = WIDTH_OPT.search(inc["options"])
    if not m:
        return None, None
    base = WIDE_WIDTH_IN if m.group(2) == "tkwidewidth" else TEXT_WIDTH_IN
    printed = round(float(m.group(1) or 1.0) * base, 3)
    return printed, round(printed / width_in, 3)


# ---------------------------------------------------------------------------
# Output files
# ---------------------------------------------------------------------------
def pdf_facts(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    box = re.findall(rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", raw)
    x0, y0, x1, y1 = (float(v) for v in box[0]) if box else (0.0, 0.0, 0.0, 0.0)
    names = re.findall(rb"/BaseFont\s*/([^\s/\[\]<>()]+)", raw)
    return {
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "pages": len(re.findall(rb"/Type\s*/Page\b", raw)),
        "media_box_pt": [round(x1 - x0, 3), round(y1 - y0, 3)],
        "fonts": sorted({n.split(b"+", 1)[-1].decode("ascii", "replace") for n in names}),
        "truetype_programs": raw.count(b"/FontFile2"),
        "other_font_programs": raw.count(b"/FontFile3") + len(re.findall(rb"/FontFile\b", raw)),
        "type3_fonts": len(re.findall(rb"/Subtype\s*/Type3\b", raw)),
    }


def png_facts(path):
    from PIL import Image
    with Image.open(path) as im:
        mode, size, dpi = im.mode, list(im.size), im.info.get("dpi")
    return {
        "bytes": os.path.getsize(path),
        "sha256": sha256(path),
        "mode": mode,
        "pixels": size,
        "dpi": [round(float(d), 3) for d in dpi] if dpi else None,
    }


def file_problems(stem, W, H, pdf, png):
    out = []
    if pdf["pages"] != 1:
        out.append("%s.pdf has %d pages" % (stem, pdf["pages"]))
    bw, bh = pdf["media_box_pt"]
    if abs(bw - 72.0 * W) > 0.01 or abs(bh - 72.0 * H) > 0.01:
        out.append("%s.pdf is %.2f x %.2f pt, not %.2f x %.2f in" % (stem, bw, bh, W, H))
    if not pdf["fonts"] or any(not f.startswith("Inter") for f in pdf["fonts"]):
        out.append("%s.pdf embeds fonts %s; only Inter is allowed" % (stem, pdf["fonts"]))
    if pdf["truetype_programs"] < 1 or pdf["other_font_programs"] or pdf["type3_fonts"]:
        out.append("%s.pdf fonts are not all embedded TrueType (%d TrueType, %d other, %d Type 3)"
                   % (stem, pdf["truetype_programs"], pdf["other_font_programs"],
                      pdf["type3_fonts"]))
    if png["mode"] != "RGB":
        out.append("%s.png is %s, not RGB" % (stem, png["mode"]))
    pw, ph = png["pixels"]
    if pw != round(W * DPI) or abs(ph - H * DPI) > 1.0:
        out.append("%s.png is %d x %d px, not %.2f x %.2f in at %d dpi" % (stem, pw, ph, W, H, DPI))
    if not png["dpi"] or any(abs(d - DPI) > 0.01 for d in png["dpi"]):
        out.append("%s.png records %s dpi, not %d" % (stem, png["dpi"], DPI))
    return out


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def render(stem, c):
    """Import one figure module and draw it; return the module, its save record and notes."""
    saves = []
    real_save = c.save

    def save(fig, name, allow_pairs=(), strict=True, geometry=False, extra_problems=()):
        if not strict:
            raise GenError("%s asked to save despite audit problems" % name)
        saves.append(dict(stem=name, geometry=bool(geometry), allowed_overlaps=len(allow_pairs)))
        return real_save(fig, name, allow_pairs=allow_pairs, strict=True, geometry=geometry,
                         extra_problems=extra_problems)

    out = io.StringIO()
    c.save = save
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", c.tk.TkStyleWarning)
            with c.plt.rc_context(), contextlib.redirect_stdout(out):
                module = importlib.import_module(stem)
                note = module.main()
    finally:
        c.save = real_save
    notes = [ln.strip() for ln in out.getvalue().splitlines() if ln.strip()]
    if isinstance(note, str) and note.strip():
        notes.append(note.strip())
    if [s["stem"] for s in saves] != [stem]:
        raise GenError("%s: expected one save of %s, got %s" % (stem, stem,
                                                                [s["stem"] for s in saves]))
    return module, saves[0], notes


def inspection(stem, png_sha):
    if stem not in INSPECTED:
        return {"status": "not inspected"}
    sha, result = INSPECTED[stem]
    status = ("current" if sha == png_sha
              else "stale: the PNG differs from the inspected render; inspect it again")
    return {"status": status, "inspected_png_sha256": sha, "result": result}


def entry(stem, module, saved, notes, inc):
    meta = module.META
    problems = []
    if meta.get("stem") != stem:
        problems.append("%s: META stem is %r" % (stem, meta.get("stem")))
    width_class = meta.get("width")
    if width_class not in WIDTHS_IN:
        raise GenError("%s: META width is %r, not 'wide' or 'text'" % (stem, width_class))
    W, H = WIDTHS_IN[width_class], meta.get("height_in")
    if not isinstance(H, (int, float)) or isinstance(H, bool):
        raise GenError("%s: META height_in is %r after drawing" % (stem, H))
    for ext in ("pdf", "png"):
        path = os.path.join(HERE, "%s.%s" % (stem, ext))
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise GenError("%s.%s is missing or empty" % (stem, ext))
    pdf = pdf_facts(os.path.join(HERE, stem + ".pdf"))
    png = png_facts(os.path.join(HERE, stem + ".png"))
    problems += file_problems(stem, W, H, pdf, png)

    tex = re.match(r"(sections/[\w.-]+\.tex):(\d+)-(\d+)", meta.get("tex", ""))
    if not tex or tex.group(1) != inc["file"] or not (int(tex.group(2)) <= inc["line"]
                                                      <= int(tex.group(3))):
        problems.append("%s: META tex %r does not span its include at %s"
                        % (stem, meta.get("tex"), inc["include"]))
    if inc["environment"] != FLOAT_ENV[width_class]:
        problems.append("%s: a %.1f in figure sits in %r; expected %s"
                        % (stem, W, inc["environment"], FLOAT_ENV[width_class]))
    printed_in, scale = print_size(inc, W)

    rows, row_problems = ledger_rows(stem, meta)
    problems += row_problems
    if problems:
        raise GenError("\n".join(problems))
    labels = collections.Counter(r["label"] for r in rows)
    return {
        "stem": stem,
        "print_number": inc["print_number"],
        "script": "figures/%s.py" % stem,
        "pdf": "figures/%s.pdf" % stem,
        "png": "figures/%s.png" % stem,
        "width_class": width_class,
        "size_in": [W, H],
        "dpi": DPI,
        "design_height_in": meta.get("design_height_in"),
        "height_note": meta.get("height_note"),
        "latex": {
            "include": inc["include"],
            "span": meta.get("tex"),
            "environment": inc["environment"],
            "options": inc["options"],
            "print_width_in": printed_in,
            "print_scale": scale,
        },
        "files": {"pdf": pdf, "png": png},
        "checks": {
            "tk_style_warnings": 0,
            "text_audit": "passed",
            "geometry_audit": "passed" if saved["geometry"] else "not requested by the script",
            "allowed_overlaps": saved["allowed_overlaps"],
            "file_checks": "passed",
        },
        "render_notes": notes,
        "sources": list(meta.get("sources", [])),
        "provenance_counts": {k: labels[k] for k in CLASSES if labels[k]},
        "provenance": rows,
        "flags": list(meta.get("flags", [])),
        "visual_inspection": inspection(stem, png["sha256"]),
    }


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------
def notes_for(entries):
    linewidth = [e["stem"][:5] for e in entries
                 if e["width_class"] == "wide" and e["latex"]["print_scale"]
                 and e["latex"]["print_scale"] < 0.99]
    narrow = ["%s (%.1f in) is included at %s" % (e["stem"][:5], e["size_in"][0],
                                                 e["latex"]["options"] or "its natural size")
              for e in entries if e["width_class"] == "text"]
    taller = [e["stem"][:5] for e in entries
              if e["design_height_in"] and e["size_in"][1] > e["design_height_in"] + 1e-9]
    order = [e["stem"][:5] for e in sorted(entries, key=lambda e: e["print_number"])]
    moved = ["%s prints as Figure %d" % (e["stem"][:5], e["print_number"])
             for e in sorted(entries, key=lambda e: e["print_number"])
             if int(e["stem"][3:5]) != e["print_number"]]
    notes = [
        "Provenance rows carry the T5 evidence-ledger columns (13_appendices.tex:71-107): "
        "figure, quantity, value, label (one of the seven classes in 01_introduction.tex:78-79), "
        "anchor, commit_sha.",
        "commit_sha is the full SHA of the robot commit a row's anchor cites: the @sha tag on a "
        "robot-repository path (lowlevel/, tests/, docs/, sysid/), else the pinned commit. Rows "
        "citing only council reports, paper sections, the design plan or the score table carry "
        "null; their anchors name the file and line.",
        "Sidecars: --sidecars writes figures/<stem>.provenance.json with the same T5 ledger "
        "rows as figure_manifest.json.",
        "Vendored data: figures/data/council_tk1_power_bom_docs_r01_r22.tsv holds all 64 "
        "longitudinal scores plotted in Figure 10 for archival self-containment.",
        ("Print scale: all wide figures (6.5 in) are included via \\tkwidegraphic at 100 % scale; "
         + "; ".join(narrow) + "." if not linewidth else
         "Print scale: %s are 6.5 in figures scaled below 100 %%; %s."
         % (", ".join(linewidth), "; ".join(narrow))),
        "Heights follow the content: %s are taller than the initial design heights, and each "
        "entry's height_note and flags document the geometry." % ", ".join(taller),
        "Print order: LaTeX numbers the floats %s, so %s; the stems keep their original "
        "identifiers." % (", ".join(order), ", ".join(moved) or "every stem matches its number"),
        "Renders are deterministic: neither the PDFs nor the PNGs carry timestamps, so the same "
        "inputs and library versions reproduce every file byte for byte (sha256 under files).",
    ]
    return notes


def build_manifest(entries, c):
    import matplotlib
    import numpy
    import PIL
    with open(os.path.join(PAPER, "paper_meta.json"), encoding="utf-8") as fh:
        paper = json.load(fh)
    rows = sum(len(e["provenance"]) for e in entries)
    flags = sum(len(e["flags"]) for e in entries)
    current = sum(e["visual_inspection"]["status"] == "current" for e in entries)
    return {
        "paper": {k: paper.get(k) for k in ("volume", "slug", "working_title")},
        "generator": "figures/gen_figures.py",
        "command": "cd figures && P06_ROBOT_REPO=<robot checkout at 14990fa5> "
                   "P06_REPORTS_DIR=<audit-reports-dir> python -W error gen_figures.py --sidecars",
        "robot_commit": ROBOT_COMMIT,
        "commits": [dict(short=s, sha=f, role=r) for s, f, r in COMMITS],
        "style": {
            "module": "_design_system/tk_plot_style.py",
            "creator": c.tk.CREATOR,
            "font": "Inter, embedded as TrueType (pdf.fonttype 42)",
            "widths_in": WIDTHS_IN,
            "dpi": DPI,
            "label_pt": c.FS_LABEL,
            "tick_pt": c.FS_TICK,
            "min_text_pt": c.FS_SMALL,
            "text_colours": [c.INK, c.SLATEDEEP],
            "background": c.PAPER,
            "grid": c.GRID,
            "axis_pt": c.LW_AXIS,
        },
        "environment": {
            "python": platform.python_version(),
            "matplotlib": matplotlib.__version__,
            "numpy": numpy.__version__,
            "pillow": PIL.__version__,
        },
        "provenance_classes": list(CLASSES),
        "ledger_columns": list(LEDGER_COLUMNS),
        "visual_inspection_method": METHOD,
        "summary": {
            "figures": len(entries),
            "provenance_rows": rows,
            "flags": flags,
            "visual_inspection_current": current,
        },
        "notes": notes_for(entries),
        "figures": entries,
    }


def write_json(path, doc):
    text = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    leak_scan([(rel(path), text)])
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    with open(path, encoding="utf-8") as fh:
        json.load(fh)
    return text


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--sidecars", action="store_true",
                        help="also write <stem>.provenance.json (the T5 ledger rows) per figure")
    args = parser.parse_args(argv)
    if os.environ.get("P06_AUDIT_LAX"):
        raise GenError("P06_AUDIT_LAX is set; the build never saves a figure that fails its audit")
    scripts = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(HERE, "fig*.py")))
    if scripts != list(STEMS):
        raise GenError("figure scripts %s do not match STEMS" % scripts)
    with open(os.path.join(PAPER, "sections", "manifest.json"), encoding="utf-8") as fh:
        pin = json.load(fh).get("evidence_pin", {}).get("sha")
    if pin != ROBOT_COMMIT:
        raise GenError("sections/manifest.json pins %r, not %s" % (pin, ROBOT_COMMIT))
    intro = read_text(os.path.join(PAPER, "sections", "01_introduction.tex"))
    absent = [k for k in CLASSES
              if not re.search(r"\\emph\{%s\}" % re.escape(k), intro, re.IGNORECASE)]
    if absent:
        raise GenError("01_introduction.tex no longer defines the classes %s" % absent)
    includes = latex_includes()

    import _p06_common as c
    entries = []
    for stem in STEMS:
        module, saved, notes = render(stem, c)
        entries.append(entry(stem, module, saved, notes, includes[stem]))
        print("\n".join(notes) or stem, flush=True)

    manifest = build_manifest(entries, c)
    leak_scan((name, read_text(os.path.join(HERE, name)))
              for name in sorted(os.listdir(HERE)) if name.endswith(".py"))
    write_json(os.path.join(HERE, MANIFEST), manifest)
    if args.sidecars:
        for e in entries:
            write_json(os.path.join(HERE, e["stem"] + ".provenance.json"),
                       {"figure": e["stem"], "robot_commit": ROBOT_COMMIT,
                        "columns": list(LEDGER_COLUMNS), "rows": e["provenance"]})

    print("\n%-32s %-11s %5s %5s  %s" % ("figure", "size (in)", "rows", "flags", "inspection"))
    for e in entries:
        print("%-32s %4.1f x %4.2f %5d %5d  %s"
              % (e["stem"], e["size_in"][0], e["size_in"][1], len(e["provenance"]),
                 len(e["flags"]), e["visual_inspection"]["status"].split(":")[0]))
    s = manifest["summary"]
    print("%d figures, %d provenance rows, %d flags; %s written%s"
          % (s["figures"], s["provenance_rows"], s["flags"], MANIFEST,
             " with sidecars" if args.sidecars else ""))
    stale = [e["stem"] for e in entries if e["visual_inspection"]["status"] != "current"]
    if stale:
        print("visual inspection is not current for: %s" % ", ".join(stale), file=sys.stderr)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except GenError as err:
        print("gen_figures: %s" % err, file=sys.stderr)
        sys.exit(1)
