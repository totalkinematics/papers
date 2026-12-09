r"""Audit of every tk2026p11 figure output: files, sizes, transparency, fonts, rasters, provenance, leaks.

Checks, per figure (the ten stems included by sections/*.tex):
- the PDF, the PNG and the <stem>.json sidecar exist (plus <stem>.plate.json for colour plates);
- the sidecar is current: its script, p11common.py, helper and data SHA-256s match the files on disk;
- the script selects the headless Agg backend (the macosx default truncates figure sizes to whole pixels at
  figure.dpi, so the output would no longer match the size the script asked for);
- the outputs are newer than the script and every local module it imports, recursively (file mtimes; skip with
  --no-mtime on a fresh checkout, where mtimes carry no information);
- PDF: one page; MediaBox exactly 468 pt or 331.2 pt wide and as tall as the sidecar says; no /SMask, no /CA or
  /ca below 1, no Type 3 font; every font is Inter, embedded as TrueType (FontFile2); Creator is tk_plot_style;
- PNG: RGB without alpha, at least 300 dpi (600 dpi for plates), pixel size equal to the sidecar size times the
  dpi, all four corner pixels exactly FFFFFF, and no ink within EDGE_PT of any edge (nothing clipped at the trim);
- how sections/*.tex includes the figure (\includegraphics or the series macro \tkwidegraphic, and the width),
  reported as a flag, never edited here. A 6.5 in figure prints at its own size only through \tkwidegraphic
  (or width=\tkwidewidth inside \tkwide{}), because tk_series.sty sets \textwidth to 4.6 in.
The manifest (figures/figure_manifest.json, written by build_manifest.py): it exists, has schema
tk-figure-manifest/1 and this paper, lists exactly the included stems, and every output, script, local import,
datum, paper section, builder and audit SHA-256 (and byte count, where recorded) it lists matches the disk, so
it has to be rebuilt after any output, script, data or section change and after any edit to this file; its
open_flags is a list with unique ids, flags and figures name each other consistently, and every include this
audit flags is covered by an open flag of type include.
Across figures/ (every file, recursively): no absolute paths (p11common.G3) in text files or in the text parts of
PDFs, none of the banned hexes, no reviewer codenames, no stray files (drafts, caches, editor files). The only
top-level files besides the figure outputs are figure_manifest.json and figure_audit.json (this audit's record).

Usage:
    python3 -B figures/scripts/audit_figures.py [--json OUT] [--no-mtime]
The series record is written with --json figures/figure_audit.json (from figures/scripts: ../figure_audit.json).
Needs PyMuPDF (fitz) and Pillow. Exits 1 if any check fails. Writes nothing unless --json is given.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import re
import sys
import warnings
from pathlib import Path

import p11common as pc

warnings.filterwarnings("ignore", category=FutureWarning)

WIDTH_PT = {"wide": 468.0, "text": 331.2}
EDGE_PT = 1.0  # paper-white band required around every PNG (ink closer than this to the trim reads as clipped)
# Built from pieces so that this file does not itself contain the strings it searches for.
BANNED_HEX = ["6366" + "F1", "8B5C" + "F6", "FBF9" + "F5"]
CODENAMES = [w[::-1] for w in ("supo", "nobrac", "noen", "inimeg", "tpg", "edualc", "tennos", "xedoc")]
BANNED_HEX_RE = re.compile("|".join(BANNED_HEX), re.I)
CODENAME_RE = re.compile("|".join(CODENAMES), re.I)
TEXT_SUFFIXES = {".py", ".json", ".csv", ".tsv", ".sh", ".md", ".txt", ".tex"}
BINARY_SUFFIXES = {".pdf", ".png", ".npz"}
INCLUDE_RE = re.compile(r"\\(?P<cmd>includegraphics|tkwidegraphic)(?:\[(?P<opts>[^\]]*)\])?"
                        r"\{figures/(?P<stem>[^}]+?)(?:\.pdf)?\}")
AGG_RE = re.compile(r"^\s*matplotlib\.use\(\s*[\"']Agg[\"']", re.M)
LOCAL = {p.stem: p for p in pc.SCRIPTS.glob("*.py")}
MANIFEST_SCHEMA = "tk-figure-manifest/1"


def local_imports(path, seen=None):
    """Names of the figures/scripts modules that path imports, recursively."""
    seen = set() if seen is None else seen
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names = [n.name.split(".")[0] for n in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            names = [node.module.split(".")[0]]
        else:
            continue
        for name in names:
            if name in LOCAL and name not in seen:
                seen.add(name)
                local_imports(LOCAL[name], seen)
    return seen


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Audit:
    def __init__(self):
        self.rows = []

    def check(self, scope, name, ok, detail=""):
        self.rows.append({"scope": scope, "check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            print("[FAIL] %s: %s %s" % (scope, name, detail))
        return ok

    def failures(self):
        return [r for r in self.rows if not r["ok"]]


def includes():
    """stem -> {tex, line, command, width, wrapped, text} for every \\includegraphics or \\tkwidegraphic of a
    figures/ file. width is the width= option, else \\tkwidewidth for \\tkwidegraphic (its built-in width);
    wrapped says whether an \\includegraphics sits inside \\tkwide{} on the same line."""
    out = {}
    for tex in sorted((pc.PAPERDIR / "sections").glob("*.tex")):
        for i, line in enumerate(tex.read_text().splitlines(), 1):
            if line.lstrip().startswith("%"):
                continue
            for m in INCLUDE_RE.finditer(line):
                w = re.search(r"width=([^,\]]+)", m.group("opts") or "")
                width = w.group(1).strip() if w else ("\\tkwidewidth" if m.group("cmd") == "tkwidegraphic" else None)
                out[m.group("stem")] = {"tex": "sections/" + tex.name, "line": i, "command": m.group("cmd"),
                                        "width": width, "wrapped": "\\tkwide{" in line[:m.start()],
                                        "text": m.group(0)}
    return out


def include_flag(inc, key):
    """How a figure's include prints it, as a flag text, or None when it prints at the size it was drawn.
    key is the sidecar width class: wide (6.5 in) or text (4.6 in)."""
    at = "%s:%d" % (inc["tex"], inc["line"])
    w = inc.get("width")
    if key == "wide":
        if w == "\\tkwidewidth" and (inc.get("command") == "tkwidegraphic" or inc.get("wrapped")):
            return None
        if w == "\\tkwidewidth":
            return ("%s includes this 6.5 in figure at width=\\tkwidewidth outside \\tkwide{}, so it overhangs the "
                    "right margin only; use \\tkwidegraphic{figures/<stem>.pdf} (tk_series.sty)" % at)
        return ("%s includes this 6.5 in figure at width=%s, which is 4.6 in under tk_series.sty (scaled to 71%%); "
                "use \\tkwidegraphic{figures/<stem>.pdf} (tk_series.sty), which centres it at \\tkwidewidth"
                % (at, w))
    if w in ("\\linewidth", "\\textwidth"):
        return None
    return "%s includes this 4.6 in figure at width=%s" % (at, w)


def pdf_checks(a, stem, path, side):
    import fitz
    import p11plot as pp
    raw = path.read_bytes()
    a.check(stem, "pdf: no /SMask", b"/SMask" not in raw)
    low = [(k.decode(), v.decode()) for k, v in re.findall(rb"/(CA|ca)\s+([0-9.]+)", raw) if float(v) < 1.0]
    a.check(stem, "pdf: no /CA or /ca below 1", not low, str(low[:4]) if low else "")
    a.check(stem, "pdf: no Type 3 font", b"/Type3" not in raw)
    text = "\n".join(p.decode("latin1") for p in pp.pdf_text_parts(raw))
    m = pc.G3.search(text)
    a.check(stem, "pdf: no absolute path in the text parts", m is None, repr(m.group(0)) if m else "")
    m = BANNED_HEX_RE.search(text)
    a.check(stem, "pdf: no banned hex", m is None, m.group(0) if m else "")
    m = CODENAME_RE.search(text)
    a.check(stem, "pdf: no reviewer codename", m is None, "hit" if m else "")
    doc = fitz.open(str(path))
    try:
        a.check(stem, "pdf: one page", doc.page_count == 1, str(doc.page_count))
        page = doc[0]
        w_pt, h_pt = float(page.mediabox.width), float(page.mediabox.height)
        want_w = WIDTH_PT[side["width_key"]]
        a.check(stem, "pdf: MediaBox width %.1f pt" % want_w, abs(w_pt - want_w) < 0.01, "%.3f pt" % w_pt)
        want_h = 72.0 * float(side["output"]["height_in"])
        a.check(stem, "pdf: MediaBox height %.2f pt (sidecar)" % want_h, abs(h_pt - want_h) < 0.01, "%.3f pt" % h_pt)
        fonts = page.get_fonts(full=True)
        bad = [(f[3], f[1], f[2]) for f in fonts if "Inter" not in f[3] or f[1] != "ttf"]
        a.check(stem, "pdf: %d fonts, all Inter embedded as TrueType (FontFile2)" % len(fonts),
                len(fonts) > 0 and not bad, str(bad[:4]) if bad else "")
        creator = (doc.metadata or {}).get("creator") or ""
        a.check(stem, "pdf: Creator is tk_plot_style", creator.startswith("tk_plot_style"), creator)
        return {"mediabox_pt": [round(w_pt, 3), round(h_pt, 3)], "fonts": sorted({f[3] for f in fonts}),
                "creator": creator}
    finally:
        doc.close()


def png_checks(a, stem, path, side):
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        mode, size, dpi = im.mode, im.size, im.info.get("dpi")
        rgb = im.convert("RGB")
        corners = [rgb.getpixel(p) for p in ((0, 0), (size[0] - 1, 0), (0, size[1] - 1), (size[0] - 1, size[1] - 1))]
        arr = np.asarray(rgb)
    a.check(stem, "png: RGB without alpha", mode == "RGB", mode)
    want_dpi = float(side["output"]["png_dpi"])
    floor = 600.0 if side.get("kind") == "plate" else 300.0
    got = float(min(dpi)) if dpi else 0.0
    a.check(stem, "png: at least %g dpi" % floor, got >= floor - 0.01 and want_dpi >= floor, "%.4f" % got)
    want = (round(float(side["output"]["width_in"]) * want_dpi), round(float(side["output"]["height_in"]) * want_dpi))
    a.check(stem, "png: %d x %d px (sidecar size x dpi)" % want, tuple(size) == want, str(size))
    a.check(stem, "png: corner pixels exactly FFFFFF", all(c == (255, 255, 255) for c in corners), str(corners))
    # Nothing may touch the trim: a band of EDGE_PT around the image must be paper white, else ink is clipped.
    band = max(1, int(math.ceil(got * EDGE_PT / 72.0)))
    edges = {"left": arr[:, :band], "right": arr[:, -band:], "bottom": arr[-band:, :], "top": arr[:band, :]}
    inked = {k: int((v != 255).any(axis=-1).sum()) for k, v in edges.items()}
    a.check(stem, "png: no ink within %.1f pt (%d px) of any edge" % (EDGE_PT, band), not any(inked.values()),
            str({k: n for k, n in inked.items() if n}))
    rows = np.flatnonzero((arr != 255).any(axis=-1).any(axis=1))
    cols = np.flatnonzero((arr != 255).any(axis=-1).any(axis=0))
    ink_margin_pt = None
    if rows.size:
        px = [cols[0], arr.shape[1] - 1 - cols[-1], rows[0], arr.shape[0] - 1 - rows[-1]]
        ink_margin_pt = [round(72.0 * p / got, 2) for p in px]
    return {"mode": mode, "size": list(size), "dpi": round(got, 4), "ink_margin_pt_l_r_t_b": ink_margin_pt}


def provenance_checks(a, stem, side, outputs, check_mtime=True):
    scr = pc.PAPERDIR / side["script"]
    a.check(stem, "sidecar: script %s exists" % side["script"], scr.exists())
    mods = []
    if scr.exists():
        a.check(stem, "sidecar: script SHA-256 matches the script on disk", sha256(scr) == side["script_sha256"])
        a.check(stem, "script selects the headless Agg backend", AGG_RE.search(scr.read_text()) is not None)
        mods = sorted(local_imports(scr) - {scr.stem})
        if check_mtime:
            inputs = [scr] + [LOCAL[m] for m in mods]
            newest = max(inputs, key=lambda p: p.stat().st_mtime)
            oldest = min(p.stat().st_mtime for p in outputs)
            a.check(stem, "outputs are newer than the script and its %d local imports (mtime)" % len(mods),
                    oldest >= newest.stat().st_mtime, "" if oldest >= newest.stat().st_mtime else
                    "%s edited after the outputs were written" % newest.name)
    a.check(stem, "sidecar: p11common.py SHA-256 matches", sha256(pc.SCRIPTS / "p11common.py") == side["common_sha256"])
    for d in side.get("data", []):
        p = pc.PAPERDIR / d["path"]
        a.check(stem, "sidecar: data %s SHA-256 matches" % d["path"], p.exists() and sha256(p) == d["sha256"])
    helpers = side.get("helpers_sha256") or {}
    for name, h in sorted(helpers.items()):
        p = pc.SCRIPTS / name
        a.check(stem, "sidecar: helper %s SHA-256 matches" % name, p.exists() and sha256(p) == h)
    return {"script": side["script"], "helpers_checked": len(helpers), "data_checked": len(side.get("data", [])),
            "local_imports": mods}


def manifest_checks(a, stems, flagged=()):
    """figures/figure_manifest.json agrees with the included stems and with every file it records.
    flagged: the stems whose include this audit flags; each must carry an open flag of type include."""
    path = pc.FIGDIR / "figure_manifest.json"
    if not a.check("manifest", "figure_manifest.json exists", path.exists()):
        return None
    man = json.loads(path.read_text())
    a.check("manifest", "schema %s and paper %s" % (MANIFEST_SCHEMA, pc.PAPER),
            man.get("schema") == MANIFEST_SCHEMA and man.get("paper") == pc.PAPER,
            "%s / %s" % (man.get("schema"), man.get("paper")))
    figs = man.get("figures") or []
    listed = [f.get("stem") for f in figs]
    a.check("manifest", "lists exactly the %d included stems, once each" % len(stems),
            sorted(listed) == sorted(stems), str(sorted(set(listed) ^ set(stems))[:4]))
    stale, n = [], 0

    def same(rel_path, digest, size=None):
        nonlocal n
        n += 1
        p = pc.PAPERDIR / str(rel_path)
        if not p.is_file() or sha256(p) != digest or (size is not None and p.stat().st_size != size):
            stale.append(str(rel_path))

    for f in figs:
        for o in (f.get("outputs") or {}).values():
            same(o.get("path"), o.get("sha256"), o.get("bytes"))
        same((f.get("script") or {}).get("path"), (f.get("script") or {}).get("sha256"))
        for name, digest in sorted((f.get("local_imports") or {}).items()):
            same("figures/scripts/" + name, digest)
        for d in f.get("data") or []:
            same(d.get("path"), d.get("sha256"))
    for d in man.get("data_files") or []:
        same(d.get("path"), d.get("sha256"), d.get("bytes"))
    for d in man.get("paper_sections") or []:
        same(d.get("path"), d.get("sha256"))
    for key in ("builder", "audit"):
        same((man.get(key) or {}).get("path"), (man.get(key) or {}).get("sha256"))
    a.check("manifest", "%d recorded SHA-256s (outputs, scripts, imports, data, paper sections, builder, this audit) "
            "match the disk" % n, n > 0 and not stale, str(stale[:6]))
    flags = man.get("open_flags")
    ids = [x.get("id") for x in flags if isinstance(x, dict)] if isinstance(flags, list) else []
    a.check("manifest", "open_flags is a list of flags with unique ids",
            isinstance(flags, list) and len(ids) == len(flags) and len(set(ids)) == len(ids))
    dangling = sorted({i for f in figs for i in (f.get("open_flags") or [])} - set(ids))
    a.check("manifest", "every flag id a figure lists is defined in open_flags", not dangling, str(dangling[:4]))
    by_id = {x.get("id"): x for x in flags if isinstance(x, dict)} if isinstance(flags, list) else {}
    listed_by = {(f.get("number"), i) for f in figs for i in (f.get("open_flags") or [])}
    named_in = {(num, x.get("id")) for x in by_id.values() for num in (x.get("figures") or [])}
    a.check("manifest", "flags and figures name each other (flag.figures and figure.open_flags agree)",
            listed_by == named_in, str(sorted(listed_by ^ named_in, key=str)[:4]))
    uncovered = sorted(f.get("stem") for f in figs if f.get("stem") in set(flagged)
                       and not any((by_id.get(i) or {}).get("type") == "include" for i in (f.get("open_flags") or [])))
    a.check("manifest", "every include this audit flags (%d) has an open flag of type include" % len(set(flagged)),
            not uncovered, str(uncovered[:4]))
    return {"path": pc.rel(path), "sha256": sha256(path), "figures": len(figs),
            "data_files": len(man.get("data_files") or []), "open_flags": len(ids), "sha256_checked": n,
            "stale": stale}


def tree_checks(a, expected):
    """Every file under figures/: text leaks, and anything that is not an expected output, script or datum."""
    hits = {"paths": [], "hex": [], "codenames": [], "stray": []}
    for p in sorted(pc.FIGDIR.rglob("*")):
        if p.is_dir():
            if p.name == "__pycache__" or p.name.startswith("."):
                hits["stray"].append(pc.rel(p))
            continue
        r = pc.rel(p)
        if p.name.startswith(".") or p.name.endswith("~") or "draft" in p.name.lower():
            hits["stray"].append(r)
        top = p.relative_to(pc.FIGDIR).parts
        if len(top) == 1 and p.name not in expected:
            hits["stray"].append(r)
        if p.suffix in BINARY_SUFFIXES:
            if p.suffix == ".png":
                from PIL import Image
                with Image.open(p) as im:
                    meta = " ".join(str(v) for v in im.info.values() if isinstance(v, str))
                for key, rx in (("paths", pc.G3), ("hex", BANNED_HEX_RE), ("codenames", CODENAME_RE)):
                    if rx.search(meta):
                        hits[key].append(r + " (png text)")
            if p.suffix == ".npz" and top[0] != "data":
                hits["stray"].append(r)
            if p.suffix == ".npz":
                import numpy as np
                with np.load(p, allow_pickle=False) as z:
                    meta = " ".join(str(z[k]) for k in z.files if z[k].dtype.kind in "US")
                for key, rx in (("paths", pc.G3), ("hex", BANNED_HEX_RE), ("codenames", CODENAME_RE)):
                    if rx.search(meta):
                        hits[key].append(r + " (npz strings)")
            continue
        if p.suffix not in TEXT_SUFFIXES:
            hits["stray"].append(r)
            continue
        text = p.read_text(errors="replace")
        for key, rx in (("paths", pc.G3), ("hex", BANNED_HEX_RE), ("codenames", CODENAME_RE)):
            m = rx.search(text)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                hits[key].append("%s:%d" % (r, line))
    a.check("figures/", "no absolute paths in any text file or PNG text", not hits["paths"], str(hits["paths"][:6]))
    a.check("figures/", "no banned hex in any file", not hits["hex"], str(hits["hex"][:6]))
    a.check("figures/", "no reviewer codename in any file", not hits["codenames"], str(hits["codenames"][:6]))
    a.check("figures/", "no stray files (drafts, caches, unlisted outputs)", not hits["stray"], str(hits["stray"][:8]))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", help="write the audit record here (paper-relative paths only)")
    ap.add_argument("--no-mtime", action="store_true", help="skip the output-newer-than-inputs check")
    args = ap.parse_args()
    a = Audit()
    inc = includes()
    stems = sorted(inc)
    a.check("paper", "sections/*.tex include 10 figures", len(stems) == 10, str(len(stems)))
    expected = {"figure_manifest.json", "figure_audit.json"}
    per = {}
    for stem in stems:
        rec = {"include": inc[stem]}
        files = {ext: pc.FIGDIR / ("%s.%s" % (stem, ext)) for ext in ("pdf", "png", "json")}
        for ext, p in files.items():
            a.check(stem, "%s exists" % ext, p.exists())
            expected.add(p.name)
        if not all(p.exists() for p in files.values()):
            per[stem] = rec
            continue
        side = json.loads(files["json"].read_text())
        a.check(stem, "sidecar: schema tk-figure/1 and stem", side.get("schema") == "tk-figure/1"
                and side.get("stem") == stem)
        w_in = float(side["output"]["width_in"])
        key = "wide" if abs(w_in - pc.WIDTH["wide"]) < 1e-6 else "text" if abs(w_in - pc.WIDTH["text"]) < 1e-6 else None
        a.check(stem, "sidecar: width is 6.5 in or 4.6 in", key is not None, "%g in" % w_in)
        side["width_key"] = key or "wide"
        rec["width_in"], rec["height_in"] = w_in, float(side["output"]["height_in"])
        rec["kind"] = side.get("kind")
        nums = side.get("numbers") or {}
        recorded = list(nums.get("label_problems") or []) + (["qa problems: %s" % nums["qa"]["problems"]]
                                                             if (nums.get("qa") or {}).get("problems") else [])
        a.check(stem, "sidecar: the script recorded no label or layout problems", not recorded, str(recorded[:3]))
        if side.get("kind") == "plate":
            pj = pc.FIGDIR / ("%s.plate.json" % stem)
            expected.add(pj.name)
            ok = pj.exists()
            a.check(stem, "plate.json exists", ok)
            if ok:
                plate = json.loads(pj.read_text())
                a.check(stem, "plate.json: schema tk-plate/1 and stem", plate.get("schema") == "tk-plate/1"
                        and plate.get("stem") == stem)
                a.check(stem, "plate.json: honesty says digital render, not a photograph",
                        "digital render" in plate.get("honesty", "") and "not a photograph" in plate.get("honesty", ""))
        rec["pdf"] = pdf_checks(a, stem, files["pdf"], side)
        rec["png"] = png_checks(a, stem, files["png"], side)
        outs = list(files.values()) + ([pc.FIGDIR / ("%s.plate.json" % stem)] if side.get("kind") == "plate" else [])
        rec["provenance"] = provenance_checks(a, stem, side, [p for p in outs if p.exists()], not args.no_mtime)
        rec["include_flag"] = include_flag(inc[stem], key)
        per[stem] = rec
    manifest = manifest_checks(a, stems, [s for s, r in per.items() if r.get("include_flag")])
    hits = tree_checks(a, expected)
    fails = a.failures()
    n = len(a.rows)
    print("[audit] %d checks, %d failed; %d figures" % (n, len(fails), len(per)))
    for stem, rec in per.items():
        bad = [r["check"] for r in a.rows if r["scope"] == stem and not r["ok"]]
        print("  %-92s %s" % (stem, "PASS" if not bad else "FAIL (%d)" % len(bad)))
        if rec.get("include_flag"):
            print("    flag: " + rec["include_flag"])
    bad = [r["check"] for r in a.rows if r["scope"] == "manifest" and not r["ok"]]
    print("  %-92s %s" % ("figure_manifest.json" + (" (%d open flags, %d SHA-256s checked)"
                                                    % (manifest["open_flags"], manifest["sha256_checked"])
                                                    if manifest else ""),
                          "PASS" if not bad else "FAIL (%d)" % len(bad)))
    if args.json:
        out = {"schema": "tk-p11-figure-audit/1", "paper": pc.PAPER, "checks_total": n, "checks_failed": len(fails),
               "figures": per, "manifest": manifest, "tree": hits, "failures": fails, "checks": a.rows}
        pc.dump_json(Path(args.json), out)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
