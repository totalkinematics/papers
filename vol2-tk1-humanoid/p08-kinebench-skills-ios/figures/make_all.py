#!/usr/bin/env python3
"""Rebuild the P08 figure suite, check it against the house rules and write figure_manifest.json.

  python make_all.py                    render the nine figures from figures/data, check them, write the manifest
  python make_all.py --check-only       check the existing PDF and PNG files and rewrite the manifest
  python make_all.py --robot-repo REPO  first re-pin the code constants    (extract_p08_constants.py)
  python make_all.py --tsv TABLE        first re-extract the council scores (extract_council_scores.py)
  python make_all.py --render-scenes --robot-repo REPO
                                        first re-render the storyboard scenes (render_kinebench_storyboard.py)

TK1_ROBOT_REPO and P08_COUNCIL_TSV stand in for --robot-repo and --tsv. Every script runs in its own process
with single-threaded BLAS and the Agg backend; a non-zero exit or a warning on stderr stops the build.

Checks on every figure: one PDF page exactly 4.6 in or 6.5 in wide; only Inter and Inconsolatazi4, embedded as
TrueType, no Type 3 fonts; every text span at least 7 pt, in an allowed ink, and at least 4.5:1 (WCAG 2.1 AA)
against the pixels under it in the PNG; PNG in RGB at 300 dpi with a white background; no machine paths in any
script, data file, PDF or PNG. The manifest marks a figure as visually inspected only while its PNG and PDF are
byte-identical to the files recorded in data/visual_inspection.json, so a changed figure asks for a new look.

Exit status: 0 all checks pass, 1 a build step or check failed, 3 a figure changed since it was last inspected.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import datetime as _dt  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import matplotlib  # noqa: E402
import numpy as np  # noqa: E402
import PIL  # noqa: E402
from PIL import Image  # noqa: E402

import _p08_common as C  # noqa: E402

try:
    import pymupdf  # PyMuPDF, optional: enables the per-span text audit
except ImportError:  # pragma: no cover
    pymupdf = None

FIG_DIR = C.FIG_DIR
PAPER_DIR = FIG_DIR.parent
SECTIONS = PAPER_DIR / "sections"
STY = C.DESIGN_DIR / "tk_series.sty"
MANIFEST = FIG_DIR / "figure_manifest.json"
INSPECTION = C.DATA_DIR / "visual_inspection.json"

# Printed figure order matching main.pdf verbatim (Opus m022).
# Tuple: (id, stem, rel_dir, script_name_or_None)
FIGURES = [
    ("F1", "tk1-kinebench-iso", "plates", "render_tk1_kinebench_plate.py"),
    ("F2", "fig_mcp_skill_architecture", "", "make_fig_mcp_skill_architecture.py"),
    ("F3", "fig_skill_safety_pipeline", "", "make_fig_skill_safety_pipeline.py"),
    ("F4", "fig_kinebench_episode_lifecycle", "", "make_fig_kinebench_episode_lifecycle.py"),
    ("F5", "fig_kinebench_scoring_decision_flow", "", "make_fig_kinebench_scoring_decision_flow.py"),
    ("F6", "fig_tk1face_concurrency_protocol_depth_guard", "", "make_fig_tk1face_concurrency_protocol_depth_guard.py"),
    ("F7", "fig_kinebench_validation_matrix", "", "make_fig_kinebench_validation_matrix.py"),
    ("F8", "fig_arkit_sensor_lifecycle_state_machine", "", "make_fig_arkit_sensor_lifecycle_state_machine.py"),
    ("F9", "fig_review_council_score_trajectory", "", "make_fig_review_council_score_trajectory.py"),
]
TIERS_IN = {"text": C.tk.TEXT_WIDTH_IN, "wide": C.tk.WIDE_WIDTH_IN}
DPI = C.tk.MIN_DPI
MIN_PT = C.TICK
FONTS_OK = {"Inter-Regular", "Inter-Bold", "Inter-Italic", "Inconsolatazi4-Regular", "Inconsolatazi4-Bold"}
# Text inks the house rules allow; paper-white text passes only where it measures at least 4.5:1.
INKS = {"ink": C.INK, "slatedeep": C.SLATEDEEP, "cobalt": C.COBALT, "amberdeep": C.AMBERDEEP, "paper": C.PAPER}
BANNED_INKS = {"vermilion": C.VERMILION, "green": C.GREEN, "mauve": C.MAUVE, "sky": C.SKY, "amber": C.AMBER}
WCAG_AA = 4.5
# Machine-path markers that must appear nowhere. Built from parts so that this file does not contain them.
LEAKS = tuple("/%s/" % part for part in ("Users", "home"))
ENV = dict(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1", NUMEXPR_NUM_THREADS="1",
           MPLBACKEND="Agg", PYTHONDONTWRITEBYTECODE="1")
# Keys of a provenance record that the manifest lifts to the figure entry.
LIFTED = ("figure", "tex", "size_in", "tier", "badges", "command")


def _rgb(hex_colour):
    return tuple(int(round(255 * v)) for v in matplotlib.colors.to_rgb(hex_colour))


INK_NAMES = {_rgb(v): k for k, v in {**INKS, **BANNED_INKS}.items()}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rel(path):
    """Path relative to the paper folder, the form every record in the manifest uses."""
    return Path(path).resolve().relative_to(PAPER_DIR).as_posix()


def run(cmd, what):
    """Run one build step from the figures folder; stop on a non-zero exit or any warning on stderr."""
    proc = subprocess.run(cmd, cwd=FIG_DIR, env=dict(os.environ, **ENV), capture_output=True, text=True)
    out, err = (proc.stdout or "").strip(), (proc.stderr or "").strip()
    if proc.returncode != 0 or re.search(r"warn", err, re.I):
        sys.stderr.write("%s failed (exit %d)\n%s\n%s\n" % (what, proc.returncode, out[-3000:], err[-3000:]))
        raise SystemExit(1)
    return out


# ---------------------------------------------------------------------------
# Measurements
# ---------------------------------------------------------------------------
def _lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def contrast(a, b):
    """WCAG 2.1 contrast ratio of two sRGB colours (0-255 per channel)."""
    la, lb = (0.2126 * _lin(c[0]) + 0.7152 * _lin(c[1]) + 0.0722 * _lin(c[2]) for c in (a, b))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def pdf_facts(path):
    """Page size and fonts, read from the PDF objects (matplotlib writes them uncompressed)."""
    raw = Path(path).read_bytes()
    boxes = re.findall(rb"/MediaBox\s*\[\s*([-\d.\s]+?)\s*\]", raw)
    x0, y0, x1, y1 = (float(v) for v in boxes[0].split())
    names = {re.sub(rb"^[A-Z]{6}\+", b"", m).decode("ascii", "replace")
             for m in re.findall(rb"/BaseFont\s*/([^\s/<>\[\]()]+)", raw)}
    return {
        "pages": len(re.findall(rb"/Type\s*/Page[\s/>]", raw)),
        "width_pt": round(x1 - x0, 3),
        "height_pt": round(y1 - y0, 3),
        "fonts": sorted(names),
        "truetype_font_files": len(re.findall(rb"/FontFile2\b", raw)),
        "type1_or_cff_font_files": len(re.findall(rb"/FontFile3?\b", raw)),
        "type3_fonts": len(re.findall(rb"/Subtype\s*/Type3\b", raw)),
        "raster_images": len(re.findall(rb"/Subtype\s*/Image\b", raw)),
        "raw_path_leaks": sum(raw.count(m.encode()) for m in LEAKS),
    }


def png_facts(path):
    with Image.open(path) as im:
        mode, size, dpi = im.mode, im.size, im.info.get("dpi")
        chunks = [str(v) for k, v in im.info.items() if isinstance(v, (str, bytes))]
        arr = np.asarray(im.convert("RGB"))
    packed = (arr[..., 0].astype(np.uint32) << 16) | (arr[..., 1].astype(np.uint32) << 8) | arr[..., 2]
    vals, counts = np.unique(packed, return_counts=True)
    modal = int(vals[counts.argmax()])
    corners = {tuple(int(v) for v in arr[r, c]) for r in (0, -1) for c in (0, -1)}
    return {
        "mode": mode,
        "px": list(size),
        "dpi": [round(float(v), 3) for v in dpi] if dpi else None,
        "background": "#%06X" % modal,
        "background_share": round(float(counts.max()) / packed.size, 3),
        "corners_white": corners == {(255, 255, 255)},
        "metadata_path_leaks": sum(s.count(m) for s in chunks for m in LEAKS),
    }, arr


def text_audit(pdf, img):
    """Every text span: size, ink, and WCAG contrast against the modal PNG colour under its box."""
    if pymupdf is None:
        return {"skipped": "PyMuPDF not installed; sizes and inks were checked by the figure scripts only"}
    doc = pymupdf.open(pdf)
    try:
        page = doc[0]
        s = img.shape[1] / page.rect.width
        sizes, inks, texts, worst = [], {}, [], None
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for sp in line["spans"]:
                    if not sp["text"].strip():
                        continue
                    texts.append(sp["text"])
                    sizes.append(sp["size"])
                    tc = ((sp["color"] >> 16) & 255, (sp["color"] >> 8) & 255, sp["color"] & 255)
                    name = INK_NAMES.get(tc, "#%02X%02X%02X" % tc)
                    inks[name] = inks.get(name, 0) + 1
                    bx0, by0, bx1, by1 = sp["bbox"]
                    region = img[max(0, int(by0 * s)):int(np.ceil(by1 * s)),
                                 max(0, int(bx0 * s)):int(np.ceil(bx1 * s))].reshape(-1, 3)
                    if not len(region):
                        continue
                    vals, counts = np.unique(region, axis=0, return_counts=True)
                    bg = tuple(int(v) for v in vals[counts.argmax()])
                    ratio = contrast(tc, bg)
                    if worst is None or ratio < worst[0]:
                        worst = (ratio, sp["text"].strip()[:48], name, "#%02X%02X%02X" % bg)
    finally:
        doc.close()
    joined = "\n".join(texts)
    return {
        "spans": len(sizes),
        "min_size_pt": round(min(sizes), 2),
        "max_size_pt": round(max(sizes), 2),
        "inks": dict(sorted(inks.items(), key=lambda kv: -kv[1])),
        "min_contrast": round(worst[0], 2),
        "min_contrast_span": {"text": worst[1], "ink": worst[2], "background": worst[3]},
        "path_leaks": sum(joined.count(m) for m in LEAKS),
    }


def sty_widths():
    """Text measure, wide tier and the \\tkwidegraphic line of the series template (tk_series.sty)."""
    t = STY.read_text(encoding="utf-8")
    text_in = float(re.search(r"textwidth=([0-9.]+)in", t).group(1))
    outset = float(re.search(r"\\setlength\\tkoutset\{([0-9.]+)in\}", t).group(1))
    line = t[:re.search(r"\\newcommand\\tkwidegraphic", t).start()].count("\n") + 1
    return text_in, round(text_in + 2 * outset, 3), line


def tex_includes():
    """Every \\includegraphics / \\tkwidegraphic in sections/*.tex, with its float and options."""
    found = {}
    for tex in sorted(SECTIONS.glob("*.tex")):
        env = None
        for i, line in enumerate(tex.read_text(encoding="utf-8").splitlines(), 1):
            m = re.search(r"\\begin\{(figure\*?|tkplate)\}", line)
            if m:
                env = m.group(1)
            for g in re.finditer(r"\\(includegraphics|tkwidegraphic)\s*(?:\[([^\]]*)\])?\s*\{([^}]+)\}", line):
                found.setdefault(Path(g.group(3)).stem, []).append(
                    {"at": "%s:%d" % (rel(tex), i), "float": env, "command": g.group(1), "options": g.group(2) or "",
                     "target": g.group(3)})
            if re.search(r"\\end\{(figure\*?|tkplate)\}", line):
                env = None
    return found


def printed_scale(inc, width_in, text_in, wide_in):
    """Scale at which the figure prints under tk_series.sty, where \\linewidth is the 4.6 in measure in both
    figure and figure* (the template is single-column)."""
    opts = inc["options"].replace(" ", "")
    if inc["command"] == "tkwidegraphic":
        target = wide_in
    elif re.search(r"width=\\(linewidth|textwidth|columnwidth)", opts):
        target = text_in
    elif "width=" in opts or "scale=" in opts:
        return None
    else:
        return 1.0
    return round(target / width_in, 4)


def inspection_record(stem, pdf_sha, png_sha, records):
    rec = records.get("figures", {}).get(stem)
    if not rec:
        return {"visually_inspected": False, "status": "not inspected: view the PNG and record it in "
                                                         "figures/data/visual_inspection.json"}
    same = rec.get("png_sha256") == png_sha and rec.get("pdf_sha256") == pdf_sha
    return {
        "visually_inspected": same,
        "status": ("inspected; the PNG and PDF are byte-identical to the inspected files" if same else
                   "changed since inspection: view the PNG again and update figures/data/visual_inspection.json"),
        "inspected_on": rec.get("inspected_on"),
        "method": records.get("method"),
        "notes": rec.get("notes"),
    }


# ---------------------------------------------------------------------------
# Build and record
# ---------------------------------------------------------------------------
def data_records():
    out = []
    cp = C.load_json("p08_constants.json")
    out.append({
        "path": rel(C.DATA_DIR / "p08_constants.json"), "sha256": sha256(C.DATA_DIR / "p08_constants.json"),
        "made_by": "figures/extract_p08_constants.py --robot-repo <tk1 repository>",
        "read_with": "git show <commit>:<path> at the pinned commits (the working tree is never read)",
        "generated_at": cp["generated_at"], "constants": len(cp["constants"]),
        "commits": {k: {"sha": v["sha"][:8], "label": v["label"]} for k, v in cp["commits"].items()},
    })
    cs = C.load_json("council_scores_p08.json")
    out.append({
        "path": rel(C.DATA_DIR / "council_scores_p08.json"), "sha256": sha256(C.DATA_DIR / "council_scores_p08.json"),
        "made_by": "figures/extract_council_scores.py --tsv <council_scores.tsv>",
        "source": cs["source"], "source_sha256": cs["source_sha256"], "rows_kept": cs["rows_kept"],
        "rows_skipped_malformed": cs["rows_skipped_malformed"], "max_round": cs["max_round"],
        "anonymization": cs["seat_rule"],
    })
    sb = C.DATA_DIR / "storyboard"
    scene = C.load_json("storyboard/scene.json")
    pngs = sorted(sb.glob("*.png"))
    digest = hashlib.sha256("".join("%s %s\n" % (p.name, sha256(p)) for p in pngs).encode()).hexdigest()
    out.append({
        "path": rel(sb / "scene.json"), "sha256": sha256(sb / "scene.json"),
        "made_by": "figures/render_kinebench_storyboard.py --robot-repo <tk1 repository> --sha a48b3d02 --seed 0",
        "commit": scene["commit"][:8], "git_archive_sha256": scene["git_archive_sha256"], "seed": scene["seed"],
        "reach_digest": scene["reach_digest"], "versions": scene["versions"], "render_px": scene["render_px"],
        "images": {"path": rel(sb) + "/*.png", "count": len(pngs), "sha256_of_name_hash_list": digest},
        "note": scene["note"],
    })
    t1_path = C.DATA_DIR / "t1_validation_96587d73.json"
    if t1_path.is_file():
        t1 = C.load_json("t1_validation_96587d73.json")
        out.append({
            "path": rel(t1_path), "sha256": sha256(t1_path),
            "commit": t1["commit"][:8], "git_archive_sha256": t1["git_archive_sha256"],
            "reach_digest": t1["reach_digest"], "versions": t1["versions"],
            "validate_ok": "%d/%d" % (t1["validate"]["ok_cells"], t1["validate"]["total_cells"]),
            "seer_solved": "%d/%d" % (t1["seer"]["solved"], t1["seer"]["total"]),
            "swift_typecheck": t1["swift_typecheck"],
            "note": t1["note"],
        })
    xb_path = C.DATA_DIR / "t1_cross_branch_audit.json"
    if xb_path.is_file():
        xb = C.load_json("t1_cross_branch_audit.json")
        out.append({
            "path": rel(xb_path), "sha256": sha256(xb_path),
            "kb_commit": xb["kb_commit"][:8], "sk_commit": xb["sk_commit"][:8],
            "summary": xb["summary"], "note": xb["note"],
        })
    return out


def check_figure(fid, stem, sub, script_name, includes, records, sty):
    text_in, wide_in, sty_line = sty
    base_dir = FIG_DIR / sub if sub else FIG_DIR
    pdf, png, script = base_dir / (stem + ".pdf"), base_dir / (stem + ".png"), FIG_DIR / script_name
    prov_path = C.DATA_DIR / "provenance" / (stem + ".json")
    missing = [p.name for p in (pdf, png, script, prov_path) if not p.is_file() or p.stat().st_size == 0]
    if missing:
        sys.stderr.write("%s: missing or empty: %s\n" % (fid, missing))
        raise SystemExit(1)
    prov = C.load_json("provenance/%s.json" % stem)
    problems = []
    if sub == "plates":
        sidecar_path = base_dir / (stem + ".plate.json")
        if not sidecar_path.is_file():
            problems.append("missing plate sidecar %s" % sidecar_path.name)
        else:
            sc = json.loads(sidecar_path.read_text(encoding="utf-8"))
            if sc.get("schema") != "tk-plate/1" or sc.get("type") not in ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8"):
                problems.append("invalid plate schema/type: %s/%s" % (sc.get("schema"), sc.get("type")))
            if "<" in sc.get("command", "") or ">" in sc.get("command", ""):
                problems.append("unfilled angle-bracket placeholder in plate sidecar command")
            if "direction" not in sc.get("camera", {}):
                problems.append("missing camera.direction in plate sidecar")
    pf = pdf_facts(pdf)
    width_in, height_in = pf["width_pt"] / 72.0, pf["height_pt"] / 72.0
    tier = next((k for k, v in TIERS_IN.items() if abs(width_in - v) < 1e-3), None)
    if tier is None:
        problems.append("PDF is %.3f in wide, not 4.6 or 6.5 in" % width_in)
    if pf["pages"] != 1:
        problems.append("PDF has %d pages" % pf["pages"])
    if pf["type3_fonts"] or pf["type1_or_cff_font_files"] or not pf["truetype_font_files"]:
        problems.append("fonts are not all embedded TrueType: %s" % pf)
    if not set(pf["fonts"]) <= FONTS_OK:
        problems.append("unexpected fonts: %s" % sorted(set(pf["fonts"]) - FONTS_OK))
    pg, img = png_facts(png)
    want_px = [int(round(width_in * DPI)), int(round(height_in * DPI))]
    if pg["mode"] != "RGB":
        problems.append("PNG mode %s" % pg["mode"])
    if not pg["dpi"] or any(abs(v - DPI) > 0.01 for v in pg["dpi"]):
        problems.append("PNG dpi %s" % pg["dpi"])
    if pg["px"][0] != want_px[0] or abs(pg["px"][1] - want_px[1]) > 1:
        problems.append("PNG is %s px, expected %s" % (pg["px"], want_px))
    if pg["background"] != "#FFFFFF" or not pg["corners_white"]:
        problems.append("PNG background %s, corners white %s" % (pg["background"], pg["corners_white"]))
    ta = text_audit(pdf, img)
    if "skipped" not in ta:
        if ta["min_size_pt"] < MIN_PT - 0.01:
            problems.append("text below %g pt: %s" % (MIN_PT, ta["min_size_pt"]))
        bad = sorted(set(ta["inks"]) - set(INKS))
        if bad:
            problems.append("text in inks outside the allowed set: %s" % bad)
        if ta["min_contrast"] < WCAG_AA:
            problems.append("text contrast %.2f:1 below %.1f:1 (%s)" % (ta["min_contrast"], WCAG_AA,
                                                                        ta["min_contrast_span"]))
    leaks = pf["raw_path_leaks"] + pg["metadata_path_leaks"] + ta.get("path_leaks", 0)
    if leaks:
        problems.append("machine paths in the PDF or PNG")
    if abs(prov["size_in"][0] - round(width_in, 2)) > 1e-6 or abs(prov["size_in"][1] - round(height_in, 2)) > 1e-6:
        problems.append("provenance size %s differs from the PDF (%.2f x %.2f in)" % (prov["size_in"], width_in,
                                                                                   height_in))
    incs = includes.get(stem, [])
    if not incs:
        problems.append("not included by any sections/*.tex")
    tex_notes = []
    for inc in incs:
        inc["printed_scale_under_tk_series"] = sc = printed_scale(inc, width_in, text_in, wide_in)
        if sc is not None and abs(sc - 1.0) > 1e-3:
            tex_notes.append(
                "%s sets this %.1f in figure with [%s] inside %s. tk_series.sty is single-column (\\linewidth = "
                "%.1f in in figure and figure*), so it would print at %.1f%% and 7 pt text at %.2f pt. Include it at "
                "its own width with \\tkwidegraphic{%s} (tk_series.sty:%d)." % (
                    inc["at"], width_in, inc["options"], inc["float"], text_in, 100 * sc, MIN_PT * sc, inc["target"],
                    sty_line))
    pdf_sha, png_sha = sha256(pdf), sha256(png)
    label_stem = stem[len("fig_"):] if stem.startswith("fig_") else stem.replace("-", "_")
    entry = {
        "id": fid,
        "figure_id": stem,
        "label": "fig:" + label_stem,
        "pdf": rel(pdf),
        "png": rel(png),
        "script": rel(script),
        "command": prov.get("command", "python3 -B %s" % rel(script)),
        "included_by": incs,
        "width_tier": tier,
        "size_in": [round(width_in, 3), round(height_in, 3)],
        "size_pt": [pf["width_pt"], pf["height_pt"]],
        "dpi": DPI,
        "png_px": pg["px"],
        "bytes": {"pdf": pdf.stat().st_size, "png": png.stat().st_size},
        "sha256": {"pdf": pdf_sha, "png": png_sha},
        "evidence_tier": prov.get("tier"),
        "badges": prov.get("badges", []),
        "checks": {"passed": not problems, "problems": problems, "pdf": pf, "png": pg, "text": ta,
                   "tex_inclusion_notes": tex_notes},
        "visual_inspection": inspection_record(stem, pdf_sha, png_sha, records),
        "provenance": {k: v for k, v in prov.items() if k not in LIFTED},
    }
    return entry


def scan_tree_for_leaks():
    hits = []
    files = sorted(FIG_DIR.glob("*.py")) + sorted(p for p in FIG_DIR.rglob("*.json") if p != MANIFEST)
    for p in files:
        text = p.read_text(encoding="utf-8", errors="replace")
        hits += ["%s: %s" % (rel(p), m) for m in LEAKS if m in text]
    style_hits = ["%s: bbox_inches" % rel(p) for p in sorted(FIG_DIR.glob("*.py"))
                  if re.search(r"bbox_inches\s*=", p.read_text(encoding="utf-8"))]
    return {"files_scanned": len(files), "path_leaks": hits, "bbox_inches_uses": style_hits}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--robot-repo", default=os.environ.get("TK1_ROBOT_REPO"),
                    help="tk1 robot repository; re-pins figures/data/p08_constants.json first")
    ap.add_argument("--tsv", default=os.environ.get("P08_COUNCIL_TSV"),
                    help="council score table; re-extracts figures/data/council_scores_p08.json first")
    ap.add_argument("--render-scenes", action="store_true",
                    help="re-render the storyboard scenes with MuJoCo first (needs --robot-repo)")
    ap.add_argument("--check-only", action="store_true", help="do not run the figure scripts")
    a = ap.parse_args(argv)

    py = sys.executable
    steps = []
    if a.robot_repo:
        run([py, "extract_p08_constants.py", "--robot-repo", a.robot_repo], "extract_p08_constants.py")
        steps.append("extract_p08_constants.py")
    if a.tsv:
        run([py, "extract_council_scores.py", "--tsv", a.tsv], "extract_council_scores.py")
        steps.append("extract_council_scores.py")
    if a.render_scenes:
        if not a.robot_repo:
            ap.error("--render-scenes needs --robot-repo (or TK1_ROBOT_REPO)")
        run([py, "render_kinebench_storyboard.py", "--robot-repo", a.robot_repo], "render_kinebench_storyboard.py")
        steps.append("render_kinebench_storyboard.py")
    if not a.check_only:
        for fid, stem, sub, script_name in FIGURES:
            if sub == "plates":
                cmd = [py, "-B", script_name]
                if a.robot_repo:
                    cmd += ["--robot-repo", a.robot_repo]
                out = run(cmd, script_name)
            else:
                out = run([py, "-B", script_name], script_name)
            last = out.splitlines()[-1] if out else ""
            print("%s  %s" % (fid, last))
            steps.append(script_name)

    family = C.setup_style()
    sty = sty_widths()
    text_in, wide_in = sty[:2]
    includes = tex_includes()
    records = json.loads(INSPECTION.read_text(encoding="utf-8")) if INSPECTION.is_file() else {}
    entries = [check_figure(fid, stem, sub, script_name, includes, records, sty) for fid, stem, sub, script_name in FIGURES]
    orphans = sorted(set(includes) - {stem for _, stem, _, _ in FIGURES})
    tree = scan_tree_for_leaks()

    failed = [e["id"] for e in entries if not e["checks"]["passed"]]
    if orphans:
        failed.append("tex targets without a figure script: %s" % orphans)
    if tree["path_leaks"] or tree["bbox_inches_uses"]:
        failed.append("scripts or data: %s" % (tree["path_leaks"] + tree["bbox_inches_uses"]))
    uninspected = [e["id"] for e in entries if not e["visual_inspection"]["visually_inspected"]]

    manifest = {
        "paper": PAPER_DIR.name,
        "generated_by": "figures/make_all.py",
        "generated_at": _dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "steps_run": steps or ["checks only"],
        "house_style": {
            "design_system": "papers/_design_system/tk_plot_style.py (apply_tk_style via figures/_p08_common.py)",
            "design_system_sha256": sha256(C.DESIGN_DIR / "tk_plot_style.py"),
            "widths_in": TIERS_IN,
            "template": "papers/_design_system/tk_series.sty: text measure %.1f in, wide tier %.1f in" % (
                text_in, wide_in),
            "dpi": DPI, "pdf_fonttype": 42, "font_family": family, "label_pt": C.LABEL, "tick_pt": C.TICK,
            "min_text_pt": MIN_PT, "background": C.PAPER, "allowed_text_inks": INKS,
            "wcag_min_contrast": WCAG_AA,
            "bbox_inches": "never used; every figure is saved at its exact size",
        },
        "environment": {
            "python": platform.python_version(), "matplotlib": matplotlib.__version__, "numpy": np.__version__,
            "pillow": PIL.__version__, "pymupdf": getattr(pymupdf, "__version__", None) if pymupdf else None,
            "system": "%s %s" % (platform.system(), platform.machine()),
            "fonts": C.font_report(),
        },
        "data": data_records(),
        "figures": entries,
        "tex_inclusion_notes": [n for e in entries for n in e["checks"]["tex_inclusion_notes"]],
        "checks": {
            "figures": len(entries),
            "all_passed": not failed,
            "failed": failed,
            "visually_inspected": len(entries) - len(uninspected),
            "not_inspected_or_changed": uninspected,
            # Every TkStyleWarning is an error inside the figure scripts (_p08_common.setup_style), and run()
            # stops on any warning on stderr, so reaching this point after a full build means none occurred.
            "tk_style_warnings": "not re-run (--check-only)" if a.check_only else 0,
            "tree_scan": tree,
        },
    }
    text = json.dumps(manifest, indent=1, ensure_ascii=False) + "\n"
    manifest_leaks = [m for m in LEAKS if m in text]
    if manifest_leaks:
        failed.append("manifest would contain machine paths")
        manifest["checks"]["all_passed"] = False
        text = json.dumps(manifest, indent=1, ensure_ascii=False) + "\n"
    MANIFEST.write_text(text, encoding="utf-8")

    print("\n%-3s %-46s %-12s %-6s %-10s %-6s %-8s %s" % ("id", "figure", "size in", "tier", "PNG px", "min pt",
                                                         "contrast", "inspected"))
    for e in entries:
        t = e["checks"]["text"]
        print("%-3s %-46s %-12s %-6s %-10s %-6s %-8s %s%s" % (
            e["id"], e["figure_id"], "%.2f x %.2f" % tuple(e["size_in"]), e["width_tier"],
            "%dx%d" % tuple(e["png_px"]), t.get("min_size_pt", "-"), t.get("min_contrast", "-"),
            "yes" if e["visual_inspection"]["visually_inspected"] else "NO",
            "" if e["checks"]["passed"] else "  FAIL: " + "; ".join(e["checks"]["problems"])))
    for n in manifest["tex_inclusion_notes"]:
        print("note: " + n)
    print("wrote %s" % rel(MANIFEST))
    if failed:
        sys.stderr.write("checks failed: %s\n" % failed)
        return 1
    if uninspected:
        sys.stderr.write("view these figures and record them in %s: %s\n" % (rel(INSPECTION), uninspected))
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
