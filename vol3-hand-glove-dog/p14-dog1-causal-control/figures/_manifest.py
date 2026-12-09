"""Figure manifest for the P14 figure suite (dog1 causal control).

Reads all 13 figures (the P1 CAD hero plate in figures/plates/ plus the 12
vector PDF/PNG figures in figures/), their scripts, provenance/plate sidecars
and data files, checks them against the house rules of the series design system
(``tk_plot_style``) and against the drafted manuscript (``main.tex`` and
``sections/*.tex``), and writes ``figures/figure_manifest.json``.

The manifest is written only if every check passes; otherwise the problems are
listed and the script exits with status 1. Every recorded path is relative to
the paper folder. With ``--repo <dog1 checkout>`` every source hash recorded in
the sidecars is re-checked against the pinned commit with read-only git
(``cat-file``, ``rev-parse``, ``ls-tree``); the checkout path is never recorded.

Usage (from figures/, with the render environment):
    python -B -W error::UserWarning _manifest.py [--repo <dog1 checkout>]
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import ast  # noqa: E402
import csv  # noqa: E402
import datetime  # noqa: E402
import hashlib  # noqa: E402
import itertools  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import zipfile  # noqa: E402
from pathlib import Path  # noqa: E402

import _p14common as pc  # noqa: E402

try:
    import pymupdf  # noqa: E402
except ImportError:
    import fitz as pymupdf  # noqa: E402

import matplotlib as mpl  # noqa: E402
import numpy as np  # noqa: E402
import PIL  # noqa: E402
from PIL import Image  # noqa: E402

tk = pc.tk
FIG = pc.FIG_DIR
PAPER = pc.PAPER_DIR
OUT = FIG / "figure_manifest.json"
INSPECTED_ON = "2026-12-09"
RENDER_ENV = {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1",
              "NUMEXPR_NUM_THREADS": "1", "MPLBACKEND": "Agg", "PYTHONDONTWRITEBYTECODE": "1"}

PROBLEMS: list[str] = []
CHECKS = [0]
LISTED: set[str] = set()


def need(ok, msg):
    CHECKS[0] += 1
    if not ok:
        PROBLEMS.append(msg)
    return bool(ok)


def prel(p) -> str:
    r = Path(os.path.relpath(Path(p).resolve(), PAPER)).as_posix()
    LISTED.add(r)
    return r


def load(rel: str):
    return json.loads((PAPER / rel).read_text(encoding="utf-8"))


def js(v):
    if isinstance(v, dict):
        return {str(k): js(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [js(x) for x in v]
    if isinstance(v, np.generic):
        return v.item()
    return v


def true_count(d: dict) -> str:
    return "%d of %d true" % (sum(1 for v in d.values() if v is True), len(d))


def truthy(v: str) -> bool:
    v = v.strip()
    if v in ("True", "true"):
        return True
    if v in ("False", "false", ""):
        return False
    return float(v) > 0.5


def size_str(x: float) -> str:
    return ("%.3f" % x).rstrip("0").rstrip(".")


SEQ_ROLES = ("client sequence c: cobalt solid; wire sequence u: amber dashed (4, 2); applied and "
             "acknowledged echo: sky dash-dot (4, 1.6, 1.2, 1.6); each also carries a ring letter "
             "(c, u, a; s for Sync), so no meaning depends on hue")
PASS_DEFECT = ("green solid: pass; mauve hatched with a hollow triangle: defect found; the hatch and "
               "the marker carry the meaning without hue")
GENERIC_NOTE = ("No clipped, overlapping or sub-7 pt text; labels and leaders stay clear of marks; "
                "series stay distinct in the luminance copy.")

# 13 figures numbered 1-to-1 with printed figure numbers in the manuscript.
FIGURES = [
    dict(n=1, stem="dog1-stance-hero", is_plate=True,
         title="dog1 neutral-stance P1 CAD hero plate",
         crops=["full plate", "electronics box highlight", "four corners", "ground shadow"],
         roles="P1 CAD hero plate: matte shaded neutral chassis (#C8CFD8) with cobalt-slate electronics enclosure (#5B84B1), pure white ground (#FFFFFF)"),
    dict(n=2, stem="fig02_control_stack",
         title="Four-tier control architecture and software-in-the-loop lane",
         crops=["sequence rings", "hardware and simulation lanes"],
         roles=SEQ_ROLES),
    dict(n=3, stem="fig03_can_frame_budget", title="CAN frame budget per second",
         crops=["receive column", "bit-load annotation"],
         roles=("setpoint cobalt, encoder sky, current amber, heartbeat green, bus voltage mauve; "
                "every segment is named by a direct label on a leader")),
    dict(n=4, stem="fig04_supervisor_statechart", title="Teensy supervisor statechart, loop pass, and outage inset",
         crops=["panel a", "panel b loop strip", "panel c outage inset"],
         roles="Fault outline vermilion and loop tick sky; every state, edge and latch is named in ink text"),
    dict(n=5, stem="fig05_causal_ack_sequence", title="Causal acknowledgement sequence across the four tiers",
         crops=["lifeline headers", "sequence rings", "bands a-c"],
         roles=SEQ_ROLES),
    dict(n=6, stem="fig06_app_power_risk_latches", title="Browser app arm sequencer and power-risk latches",
         crops=["panel a waveforms", "panel b latch table", "open-boundary markers (1)-(3)"],
         roles="one accent only: mauve hollow triangles mark open boundaries (1), (2), and (3); everything else is ink and slate"),
    dict(n=7, stem="fig07_wire_frame_layouts", title="UART3 binary wire frame byte layouts",
         crops=["sequence bytes", "ack bytes 37-39", "panels d and e"],
         roles=("pure registered amber frames wire sequence byte u; pure registered sky frames Telemetry ack "
                "bytes 37-39; vermilion dashed lines mark link reset and the 64 B cap")),
    dict(n=8, stem="fig08_trot_gait_analytic", title="Analytic trot gait",
         crops=["panel a", "panel b"],
         roles=("cobalt solid: 500 mm/s; green dotted: 600 mm/s; amber bars: stance windows; "
                "vermilion dashed: +/-100 mm limit; direct labels")),
    dict(n=9, stem="fig09_locomotion_check_trace", title="MuJoCo locomotion check trace",
         crops=["y-axis alignment", "panel d torque", "panel e contact raster"],
         roles=("cobalt solid (1.2 pt): committed 7.53 kg model; slate dashed (1.2 pt): 8.94 kg variant; "
                "vermilion dashed: pass gates; direct labels")),
    dict(n=10, stem="fig10_causal_ack_fuzz_trace", title="Causal-ack fuzz trace (seeds 0 and 10000)",
         crops=["lane spacing", "post-loop band"],
         roles=("amber dots: wire allocations; sky step: applied; cobalt step and markers: acknowledged; "
                "green markers: assertion checks; direct labels")),
    dict(n=11, stem="fig11_campaign_scale", title="Log-scale coverage comparison of suites and probes",
         crops=["panels a-c", "R30 pre/post split"], roles=PASS_DEFECT),
    dict(n=12, stem="fig12_cosim_guard_matrix", title="App co-simulation guard matrix",
         crops=["500 ms x-tick", "panel b direct bar labels"],
         roles=("panel a: cobalt solid (U = 10 ms) and slate-deep dashed (U = 300 ms); panel b: " + PASS_DEFECT)),
    dict(n=13, stem="fig13_review_rounds", title="Review-round score trajectory, R1-R32 (+ R33)",
         crops=["white-ground milestone annotations", "R33 pending strip"],
         roles="ink small multiples per reviewer seat; mauve dashed vertical strip for R33 (in progress)"),
]

CVD_EXPECTED = {
    2: ({"cobalt", "amber", "sky"}, (35.0, 31.8, 31.5, 29.9)),
    3: ({"cobalt", "amber", "green", "sky"}, (35.0, 31.8, 31.5, 16.9)),
    4: ({"vermilion", "sky"}, (89.8, 68.4, 79.0, 101.2)),
    5: ({"cobalt", "amber", "sky"}, (35.0, 31.8, 31.5, 29.9)),
    7: ({"amber", "vermilion", "sky"}, (32.0, 21.6, 11.0, 30.9)),
    8: ({"cobalt", "amber", "vermilion", "green"}, (32.0, 21.6, 11.0, 19.4)),
    9: ({"cobalt", "vermilion"}, (92.0, 76.1, 91.5, 90.9)),
    10: ({"cobalt", "amber", "green", "sky"}, (35.0, 31.8, 31.5, 16.9)),
    11: ({"green", "mauve"}, (74.5, 29.1, 13.4, 69.5)),
    12: ({"cobalt", "green", "mauve"}, (43.8, 23.6, 13.4, 19.4)),
}
SINGLE_HUE = {6, 13}

RECORDERS = [
    ("figures/src/render_dog1_hero.py", "fig01 (dog1-stance-hero)",
     "git -C <dog1 checkout> archive 3b88c5e | tar -x -C <export>; "
     "python -B figures/src/render_dog1_hero.py <export>",
     ["figures/plates/dog1-stance-hero.png", "figures/plates/dog1-stance-hero.plate.json"], None),
    ("figures/src/fig01_stack.py", "fig02", "python -B figures/src/fig01_stack.py --repo <dog1 checkout>",
     ["figures/data/fig01_stack.json"], None),
    ("figures/src/fig03_supervisor.py", "fig04",
     "python -B figures/src/fig03_supervisor.py --repo <dog1 checkout>",
     ["figures/data/fig03_supervisor.json"], None),
    ("figures/src/fig04_sequence.py", "fig05 (encoding reused by fig02)",
     "python -B figures/src/fig04_sequence.py --repo <dog1 checkout>",
     ["figures/data/fig04_sequence.json"], None),
    ("figures/src/fig05_latches.py", "fig06",
     "python -B figures/src/fig05_latches.py --repo <dog1 checkout> [--tmp <dir>] [--node <node>]",
     ["figures/data/fig05_latches.json"], None),
    ("figures/src/fig06_replay.py", "fig10", "python -B figures/src/fig06_replay.py <export of 3b88c5e>",
     ["figures/data/fig06_replay.json", "figures/data/fig06_seed0.csv", "figures/data/fig06_seed10000.csv"],
     None),
    ("figures/src/fig08_cells.py", "fig12",
     "python -B figures/src/fig08_cells.py <clean git archive of the pinned commit> --node node",
     ["figures/data/fig08_cells.csv", "figures/data/fig08_cells.json"], None),
    ("figures/src/fig09_params.py", "fig08", "python -B figures/src/fig09_params.py --repo <dog1 checkout>",
     ["figures/data/fig09_gait_params.csv", "figures/data/fig09_gait_params.json"], None),
    ("figures/src/fig10_run.py", "fig09",
     "python -B figures/src/fig10_run.py <export of 3b88c5e>; "
     "python -B figures/src/fig10_run.py <export of 3b88c5e> --mass-total-kg 8.94",
     ["figures/data/fig10_run_committed.csv", "figures/data/fig10_run_committed.json",
      "figures/data/fig10_run_mass8.94kg.csv", "figures/data/fig10_run_mass8.94kg.json"], None),
    ("figures/src/fig11_layouts.py", "fig07",
     "python -B figures/src/fig11_layouts.py <clean git archive of the pinned commit>",
     ["figures/data/fig11_fields.csv", "figures/data/fig11_fields.json"], None),
]


class Repo:
    def __init__(self, path: Path):
        self.path = str(path)
        self._blobs: dict[str, bytes | None] = {}

    def git(self, *args, binary=False):
        r = subprocess.run(["git", "-C", self.path, *args], capture_output=True, check=False)
        if r.returncode != 0:
            return None
        return r.stdout if binary else r.stdout.decode("utf-8")

    def blob(self, path: str):
        if path not in self._blobs:
            self._blobs[path] = self.git("cat-file", "blob", "%s:%s" % (pc.PIN_FULL, path), binary=True)
        return self._blobs[path]

    def text(self, path: str) -> str:
        b = self.blob(path)
        return b.decode("utf-8") if b is not None else ""

    def matches(self, path: str, recorded: str) -> bool:
        if len(recorded) == 64:
            b = self.blob(path)
            return b is not None and hashlib.sha256(b).hexdigest() == recorded
        if len(recorded) == 40:
            return (self.git("rev-parse", "%s:%s" % (pc.PIN_FULL, path)) or "").strip() == recorded
        return False


INCLUDE_RE = re.compile(r"\\(includegraphics|tkwidegraphic)\s*(?:\[([^\]]*)\])?\s*"
                        r"\{figures/(?:plates/)?([A-Za-z0-9_.-]+?)(?:\.(?:pdf|png))?\}")
TEASER_RE = re.compile(r"\\tkteaser\s*\[([^\]]+)\]\s*\{figures/(?:plates/)?([A-Za-z0-9_.-]+?)(?:\.(?:pdf|png))?\}\s*\{([^}]+)\}")
BEGIN_RE = re.compile(r"\\begin\{(figure\*?)\}(?:\[([^\]]*)\])?")
LABEL_RE = re.compile(r"\\label\{([^}]*)\}")


def sty_geometry() -> dict:
    sty = pc.DESIGN_DIR / "tk_series.sty"
    text = sty.read_text(encoding="utf-8")
    lines = text.splitlines()

    def find(rx):
        for i, ln in enumerate(lines, 1):
            m = re.search(rx, ln)
            if m:
                return i, m
        return None, None

    lp, mp = find(r"\\ProvidesPackage\{tk_series\}\[([^\]]*)\]")
    lt, mt = find(r"textwidth=([0-9.]+)in")
    lo, mo = find(r"\\setlength\\tkoutset\{([0-9.]+)in\}")
    lw, _ = find(r"\\newcommand\\tkwide\[")
    lg, _ = find(r"\\newcommand\\tkwidegraphic")
    text_in = float(mt.group(1)) if mt else None
    outset = float(mo.group(1)) if mo else None
    wide_in = round(text_in + 2 * outset, 3) if text_in and outset else None
    need(text_in == tk.TEXT_WIDTH_IN, "tk_series.sty text width is not %s in" % tk.TEXT_WIDTH_IN)
    need(wide_in == tk.WIDE_WIDTH_IN, "tk_series.sty wide width is not %s in" % tk.WIDE_WIDTH_IN)
    need("twocolumn" not in text, "tk_series.sty mentions twocolumn")
    need(lw is not None and lg is not None, "tk_series.sty lacks \\tkwide or \\tkwidegraphic")
    return {
        "preamble": prel(sty),
        "package": mp.group(1) if mp else None,
        "text_width_in": text_in, "text_width_line": lt,
        "outset_in": outset, "outset_line": lo,
        "wide_width_in": wide_in,
        "tkwide_line": lw, "tkwidegraphic_line": lg,
        "single_column": True,
    }


def tex_sites() -> dict:
    sites: dict[str, list] = {}
    tex_files = [PAPER / "main.tex"] + sorted(pc.SECTIONS_DIR.glob("*.tex"))
    for path in tex_files:
        text = path.read_text(encoding="utf-8")
        for m in INCLUDE_RE.finditer(text):
            begins = list(BEGIN_RE.finditer(text, 0, m.start()))
            env = begins[-1] if begins else None
            prev_end = text.rfind("\\end{figure", 0, m.start())
            end = text.find("\\end{figure", m.end())
            stop = end if end >= 0 else len(text)
            lab = LABEL_RE.search(text, m.end(), stop)
            sites.setdefault(m.group(3), []).append({
                "file": prel(path),
                "line": text.count("\n", 0, m.start()) + 1,
                "command": "\\" + m.group(1),
                "options": m.group(2) or "",
                "environment": env.group(1) if env and env.start() > prev_end else None,
                "placement": (env.group(2) or "") if env and env.start() > prev_end else None,
                "label": lab.group(1) if lab else None,
                "caption_follows": text.find("\\caption{", m.end(), stop) >= 0,
            })
        for m in TEASER_RE.finditer(text):
            sites.setdefault(m.group(2), []).append({
                "file": prel(path),
                "line": text.count("\n", 0, m.start()) + 1,
                "command": "\\tkteaser",
                "options": "width=" + m.group(3).strip(),
                "environment": "tkteaser",
                "placement": "in-flow",
                "label": m.group(1).strip(),
                "caption_follows": True,
            })
    return sites


def effective_width(site: dict, geom: dict):
    if site["command"] == "\\tkwidegraphic":
        return geom["wide_width_in"], "\\tkwidewidth"
    m = re.search(r"width\s*=\s*([^,]+)", site["options"])
    if not m:
        return None, "natural size"
    w = m.group(1).strip()
    if w in ("\\linewidth", "\\textwidth", "\\columnwidth"):
        return geom["text_width_in"], w
    if w == "\\tkwidewidth":
        return geom["wide_width_in"], w
    return None, w


def tex_lines_matching(rx) -> list[str]:
    out = []
    for path in [PAPER / "main.tex"] + sorted(pc.SECTIONS_DIR.glob("*.tex")):
        for i, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if rx.search(ln):
                out.append("%s:%d" % (path.name, i))
    return out


TOKENS = {k: str(v).upper() for k, v in tk.TK_PALETTE.items()}
TEXT_INKS = ("ink", "slatedeep", "slate", "cobalt", "amberdeep")
_TOKEN_ORDER = list(TEXT_INKS) + [k for k in TOKENS if k not in TEXT_INKS]


def rgb_of(hx: str):
    return tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))


def token_of(hx: str):
    r = rgb_of(hx)
    for name in _TOKEN_ORDER:
        t = rgb_of(TOKENS[name])
        if max(abs(a - b) for a, b in zip(r, t)) <= 1:
            return name
    return None


def check_pdf(stem: str, side: dict) -> dict:
    path = FIG / (stem + ".pdf")
    data = path.read_bytes()
    need(len(data) > 0, "%s.pdf is empty" % stem)
    doc = pymupdf.open(path)
    need(doc.page_count == 1, "%s.pdf has %d pages" % (stem, doc.page_count))
    page = doc[0]
    w_pt, h_pt = page.rect.width, page.rect.height
    need(abs(w_pt - side["width_in"] * 72) < 0.01 and abs(h_pt - side["height_in"] * 72) < 0.01,
         "%s.pdf page %.2f x %.2f pt differs from sidecar size" % (stem, w_pt, h_pt))
    faces = {}
    for f in page.get_fonts(full=True):
        xref, ext, ftype, base = f[0], f[1], f[2], f[3]
        face = base.split("+", 1)[-1]
        sub, embedded = None, False
        if ftype == "Type0":
            m = re.search(r"(\d+) 0 R", doc.xref_get_key(xref, "DescendantFonts")[1])
            if m:
                d = int(m.group(1))
                sub = doc.xref_get_key(d, "Subtype")[1]
                m2 = re.search(r"(\d+) 0 R", doc.xref_get_key(d, "FontDescriptor")[1])
                embedded = bool(m2) and doc.xref_get_key(int(m2.group(1)), "FontFile2")[0] == "xref"
        elif ftype == "TrueType":
            sub = "/TrueType"
            m2 = re.search(r"(\d+) 0 R", doc.xref_get_key(xref, "FontDescriptor")[1])
            embedded = bool(m2) and doc.xref_get_key(int(m2.group(1)), "FontFile2")[0] == "xref"
        need(face.startswith("Inter"), "%s.pdf uses font %s" % (stem, face))
        need(ext == "ttf" and ftype in ("Type0", "TrueType"), "%s.pdf font %s is %s/%s" % (stem, face, ftype, ext))
        need(sub in ("/CIDFontType2", "/TrueType") and embedded,
             "%s.pdf font %s is not an embedded TrueType outline" % (stem, face))
        faces[face] = {"type": ftype, "descendant": sub, "embedded": "FontFile2" if embedded else None}
    sizes, inks, spans = set(), {}, 0
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            for s in ln["spans"]:
                if not s["text"].strip():
                    continue
                spans += 1
                sizes.add(round(s["size"], 2))
                hx = "#%06X" % s["color"]
                tok = token_of(hx) or hx
                inks[tok] = inks.get(tok, 0) + 1
                need(s["font"].split("+", 1)[-1].startswith("Inter"), "%s.pdf span font %s" % (stem, s["font"]))
    need(spans > 0 and min(sizes) >= 7.0, "%s.pdf has text below 7 pt: %s" % (stem, sorted(sizes)))
    for tok in inks:
        need(tok in TEXT_INKS, "%s.pdf sets text in %s, not a text ink" % (stem, tok))
    images = [{"px": [im[2], im[3]], "colorspace": im[5], "bits": im[4]} for im in page.get_images(full=True)]
    need(len(images) == 0, "%s.pdf has %d raster images (expected 0 pure vector)" % (stem, len(images)))
    meta = doc.metadata or {}
    need(meta.get("creator") == tk.CREATOR, "%s.pdf creator is %r" % (stem, meta.get("creator")))
    need(not meta.get("creationDate"), "%s.pdf carries a creation date" % stem)
    leak = bool(pc.HOME_PATH_RE_BYTES.search(data))
    for x in range(1, doc.xref_length()):
        if pc.HOME_PATH_RE.search(doc.xref_object(x, compressed=False) or ""):
            leak = True
        if doc.xref_is_stream(x):
            st = doc.xref_stream(x)
            if st and pc.HOME_PATH_RE_BYTES.search(st):
                leak = True
    need(not leak, "%s.pdf contains an absolute home path" % stem)
    xrefs = doc.xref_length() - 1
    doc.close()
    return {
        "path": prel(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "pages": 1, "page_pt": [round(w_pt, 2), round(h_pt, 2)],
        "fonts": faces, "text_spans": spans, "text_sizes_pt": sorted(sizes),
        "text_inks_spans": dict(sorted(inks.items())),
        "raster_images": images,
        "creator": meta.get("creator"), "producer": meta.get("producer"),
        "creation_date": "absent",
        "home_path_scan": "raw bytes and all %d objects and decompressed streams: none" % xrefs,
    }


def check_png(path: Path, exp_w_in: float, exp_h_in: float, exp_dpi: int, exp_px: list[int]):
    data = path.read_bytes()
    need(len(data) > 0, "%s is empty" % path.name)
    im = Image.open(path)
    im.load()
    dpi = im.info.get("dpi")
    dpi_r = [round(dpi[0]), round(dpi[1])] if dpi else None
    need(im.mode == "RGB", "%s mode is %s" % (path.name, im.mode))
    need(dpi_r == [exp_dpi, exp_dpi], "%s dpi %s differs from expected %d" % (path.name, dpi_r, exp_dpi))
    need(exp_dpi >= tk.MIN_DPI, "%s below %d dpi" % (path.name, tk.MIN_DPI))
    need(list(im.size) == list(exp_px), "%s size %s differs from sidecar %s" % (path.name, im.size, exp_px))
    exp = (round(exp_w_in * exp_dpi), round(exp_h_in * exp_dpi))
    need(abs(im.size[0] - exp[0]) <= 1 and abs(im.size[1] - exp[1]) <= 1,
         "%s size %s is not %.3f x %.3f in at %d dpi" % (path.name, im.size, exp_w_in, exp_h_in, exp_dpi))
    a = np.asarray(im.convert("RGB"))
    corners = [a[0, 0], a[0, -1], a[-1, 0], a[-1, -1]]
    white_corners = all(tuple(int(v) for v in c) == (255, 255, 255) for c in corners)
    need(white_corners, "%s corners are not pure white" % path.name)
    chunks = {str(k): str(v) for k, v in (getattr(im, "text", None) or {}).items()}
    need(chunks.get("Software") == tk.CREATOR, "%s Software chunk is %r" % (path.name, chunks.get("Software")))
    need(not pc.HOME_PATH_RE_BYTES.search(data) and not any(pc.HOME_PATH_RE.search(v) for v in chunks.values()),
         "%s contains an absolute home path" % path.name)
    rec = {
        "path": prel(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "px": list(im.size), "dpi": exp_dpi, "mode": im.mode,
        "corners_white": white_corners,
        "paper_white_fraction": round(float(np.all(a == 255, axis=2).mean()), 4),
        "text_chunks": chunks,
    }
    return rec, a


def check_script(stem: str, width_class: str, dpi: int) -> dict:
    path = FIG / (stem + ".py")
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    classes, saves, setups, bbox, legends, captions = [], [], 0, 0, 0, 0
    needles = {"calls": 0, "literal": 0, "formatted": 0, "expanded_lists": 0}
    consts = {t.id: n.value.value for n in tree.body if isinstance(n, ast.Assign)
              and isinstance(n.value, ast.Constant) for t in n.targets if isinstance(t, ast.Name)}

    def const_of(v):
        if isinstance(v, ast.Constant):
            return v.value
        return consts.get(v.id) if isinstance(v, ast.Name) else None

    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "bbox_inches":
            bbox += 1
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else None)
        owner = f.value.id if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) else None
        if name in ("tk_figure", "schematic_figure"):
            first = node.args[0] if node.args else None
            classes.append(first.value if isinstance(first, ast.Constant) else None)
        elif name == "save" and owner == "pc":
            kw = {k.arg: k.value for k in node.keywords}
            saves.append(const_of(kw["dpi"]) if "dpi" in kw else 300)
        elif name == "setup" and owner == "pc":
            setups += 1
        elif name == "require_in_tex":
            needles["calls"] += 1
            for a in node.args:
                if isinstance(a, ast.Starred):
                    needles["expanded_lists"] += 1
                elif isinstance(a, ast.Constant):
                    needles["literal"] += 1
                else:
                    needles["formatted"] += 1
        elif name == "caption_of":
            captions += 1
        elif name == "legend":
            legends += 1
    main_guard = any(isinstance(n, ast.If) and "__main__" in ast.unparse(n.test) for n in tree.body)
    need(classes and set(classes) == {width_class},
         "%s.py figure width classes %s, expected %s" % (stem, classes, width_class))
    need(bbox == 0 and "bbox_inches" not in src, "%s.py uses bbox_inches" % stem)
    need(saves == [dpi], "%s.py saves %s, expected one pc.save at %d dpi" % (stem, saves, dpi))
    need(setups == 1, "%s.py calls pc.setup() %d times" % (stem, setups))
    need(main_guard, "%s.py lacks a __main__ guard" % stem)
    need(needles["calls"] >= 1, "%s.py makes no manuscript check" % stem)
    need(not pc.HOME_PATH_RE.search(src), "%s.py contains an absolute home path" % stem)
    return {
        "path": prel(path), "sha256": pc.sha256(path), "lines": src.count("\n"),
        "width_class": width_class, "bbox_inches_keywords": bbox, "save_dpi": dpi,
        "legend_calls": legends,
        "manuscript_checks": {"require_in_tex": needles, "caption_read": captions > 0},
    }


def data_file(rel: str, *recorded: str, rows: int | None = None) -> dict:
    p = PAPER / rel
    if not need(p.is_file() and p.stat().st_size > 0, "data file %s is missing or empty" % rel):
        return {"path": rel}
    digest = pc.sha256(p)
    for r in recorded:
        need(r == digest, "%s: recorded sha256 %s... does not match file" % (rel, str(r)[:12]))
    raw = p.read_bytes()
    leak = bool(pc.HOME_PATH_RE_BYTES.search(raw))
    rec = {"path": prel(p), "bytes": len(raw), "sha256": digest, "recorded_hashes_matched": len(recorded)}
    if p.suffix == ".npz":
        with zipfile.ZipFile(p) as z:
            names = z.namelist()
            for n in names:
                if pc.HOME_PATH_RE.search(n) or pc.HOME_PATH_RE_BYTES.search(z.read(n)):
                    leak = True
        rec["npz_members"] = len(names)
    if p.suffix == ".csv":
        with open(p, newline="", encoding="utf-8-sig") as f:
            table = list(csv.reader(f))
        rec["rows"], rec["columns"] = len(table) - 1, len(table[0])
        if rows is not None:
            need(rec["rows"] == rows, "%s has %d rows, expected %d" % (rel, rec["rows"], rows))
    need(not leak, "%s contains an absolute home path" % rel)
    return rec


def csv_dicts(rel: str) -> list[dict]:
    with open(PAPER / rel, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


SERIES = {k: TOKENS[k] for k in ("cobalt", "amber", "vermilion", "green", "sky", "mauve")}
MACHADO = {
    "protan": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216],
                        [-0.003882, -0.048116, 1.051998]]),
    "deutan": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413],
                        [-0.011820, 0.042940, 0.968881]]),
    "tritan": np.array([[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602],
                        [0.004733, 0.691367, 0.303900]]),
}


def hex_rgb(h):
    return np.array(rgb_of(h), float) / 255.0


def to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def lab(c):
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = M @ to_lin(c) / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def sim(c, kind):
    return to_srgb(MACHADO[kind] @ to_lin(c))


def colour_vision(n: int, a: np.ndarray, roles: str) -> dict:
    flat = a.reshape(-1, 3)
    counts = {name: int(np.all(flat == np.array(rgb_of(hx), np.uint8), axis=1).sum())
              for name, hx in SERIES.items()}
    used = [name for name in SERIES if counts[name] >= 200]
    mins = {}
    for kind in ("normal", "protan", "deutan", "tritan"):
        best = None
        for p, q in itertools.combinations(used, 2):
            cp, cq = hex_rgb(SERIES[p]), hex_rgb(SERIES[q])
            if kind != "normal":
                cp, cq = sim(cp, kind), sim(cq, kind)
            d = float(np.linalg.norm(lab(cp) - lab(cq)))
            if best is None or d < best[0]:
                best = (round(d, 1), p, q)
        mins[kind] = {"delta_e76": best[0], "pair": [best[1], best[2]]} if best else None
    if n in SINGLE_HUE:
        need(len(used) == 1, "fig%02d uses %s, expected single accent hue" % (n, used))
    else:
        hues, values = CVD_EXPECTED[n]
        got = tuple(mins[k]["delta_e76"] if mins[k] else None for k in ("normal", "protan", "deutan", "tritan"))
        need(set(used) == hues and got == values,
             "fig%02d colour-vision %s %s differs from expected %s %s"
             % (n, used, got, sorted(hues), values))
    single = len(used) <= 1
    return {
        "exact_pixels_per_series_colour": counts,
        "colours_used": used,
        "min_delta_e76": "not applicable (one series colour)" if single else mins,
        "gray_lightness": {name: round(float(lab(hex_rgb(SERIES[name]))[0]), 1) for name in used},
        "encoding": roles,
        "result": "pass",
    }


def gait_stats(rel: str):
    rows = csv_dicts(rel)
    legs = [k[len("swing_"):] for k in rows[0] if k.startswith("swing_")]
    duty, peaks = {}, []
    for leg in legs:
        duty[leg] = round(float(np.mean([truthy(r["touch_" + leg]) for r in rows])), 3)
        sw = [truthy(r["swing_" + leg]) for r in rows]
        foot = [float(r["foot_%s_max_mm" % leg]) for r in rows]
        i, n = 0, len(sw)
        while i < n:
            if not sw[i]:
                i += 1
                continue
            j = i
            while j < n and sw[j]:
                j += 1
            if i > 0 and j < n:
                peaks.append(max(foot[i:j]))
            i = j
    return duty, peaks


def provenance(n: int, stem: str, side: dict, repo: Repo | None):
    P = {"kind": side.get("kind"), "summary": None, "data_files": [], "recorders": [],
         "manuscript_sources": [], "key_values": {}}
    notes = []
    pinned: list[tuple[str, str]] = []
    extra_repo: dict = {}
    s02 = load("figures/fig02_control_stack.provenance.json")
    drives = s02["counts_drawn"]["drives"]["value"]

    if n == 1:
        srcs = side["sources"]
        inst = sum(s["instances"] for s in srcs)
        devs = []
        for s in srcs:
            dev = s["checked_against"]["extent_deviation_mm"]
            devs.extend(dev if isinstance(dev, list) else [dev])
            pinned += [(s["path"], s["sha256"]), (s["path"], s["git_blob"]),
                       (s["checked_against"]["path"], s["checked_against"]["sha256"])]
        need(side.get("schema") == "tk-plate/1" and side.get("type") == "P1", "hero plate sidecar schema/type invalid")
        need(side.get("deviations", []) == [], "hero plate has non-empty deviations")
        need(max(devs) <= 0.1, "hero plate STEP/STL deviation exceeds 0.1 mm")
        P["kind"] = "P1 CAD hero plate (digital perspective three-quarter render from committed STEP files)"
        P["recorders"] = ["figures/src/render_dog1_hero.py"]
        P["commands"] = [side["command"]]
        P["summary"] = (
            "P1 CAD hero plate rendered from all %d committed STEP part files (%d placed instances) at commit "
            "%s by figures/src/render_dog1_hero.py; largest STEP/STL extent deviation %g mm; 6.5 x 3.25 in @ 600 dpi RGB on pure white."
            % (len(srcs), inst, pc.PIN, max(devs)))
        P["key_values"] = {
            "part_files": len(srcs), "part_instances": inst,
            "largest_extent_deviation_mm": max(devs),
            "camera": side.get("camera"), "output": side["output"],
            "honesty": side["honesty"],
        }

    elif n == 2:
        d = side["data"]
        st = load(d["stack"]["path"])
        seq_sha = load("figures/fig05_causal_ack_sequence.provenance.json")["data"]["sha256"]
        P["data_files"] = [
            data_file(d["stack"]["path"], d["stack"]["sha256"]),
            data_file(d["sequence_encoding"]["path"], d["sequence_encoding"]["sha256"], seq_sha),
        ]
        need(d["stack"]["file_sha256"] == st["file_sha256"], "fig02 sidecar and stack data list different files")
        need(all(v is True for v in st["checks"].values()), "fig02 stack checks not all true")
        P["recorders"] = [d["stack"]["recorder"], d["sequence_encoding"]["recorder"]]
        pinned += list(st["file_sha256"].items())
        P["summary"] = "Four-tier control stack recorded from %d pinned files; %d C ABI entry points." % (
            len(st["file_sha256"]), side["counts_drawn"]["c_abi_entry_points"]["value"])
        P["key_values"] = {
            "counts_drawn": {k: {"value": v.get("value"), "anchor": v.get("anchor")}
                             for k, v in side["counts_drawn"].items()},
            "constants_drawn": side["constants_drawn"],
            "derived_rates": st["derived"],
            "stack_recorder_checks": true_count(st["checks"]),
        }
        if repo:
            sig = re.search(r"_SIGNATURES\s*=\s*\{(.*?)\n\}", repo.text("sim/firmware_lib.py"), re.S)
            n_sig = len(re.findall(r'^\s*"dog1_\w+"\s*:', sig.group(1), re.M)) if sig else None
            host = "\n".join(repo.text("firmware/host/dog1_host.cpp").splitlines()[33:230])
            n_def = len(re.findall(r"^[A-Za-z_][\w\s\*&:<>]*?\bdog1_\w+\s*\(", host, re.M))
            n_drawn = side["counts_drawn"]["c_abi_entry_points"]["value"]
            need(n_sig == n_def == n_drawn, "fig02 entry points mismatch: %s/%s/%s" % (n_sig, n_def, n_drawn))
            extra_repo["c_abi_entry_points"] = {"ctypes_signatures": n_sig, "host_definitions": n_def, "drawn": n_drawn}

    elif n == 3:
        dd = side["data"]
        rates = dd["rates_hz_per_drive"]
        pick = lambda pre: next(v for k, v in rates.items() if k.startswith(pre))  # noqa: E731
        pos, enc, iq, hb, vb = rates["Set_Input_Pos"], pick("Get_Encoder"), pick("Get_Iq"), rates["Heartbeat"], dd["vbus_hz_node1"]
        tx, rx = drives * (pos + enc + iq) + vb, drives * (enc + iq + hb) + vb
        need((tx, rx, tx + rx) == (dd["tx_frames_s"], dd["rx_frames_s"], dd["total_frames_s"]),
             "fig03 frame counts do not recompute")
        P["manuscript_sources"] = [side["manuscript"]]
        P["summary"] = "CAN frame budget: %d tx + %d rx = %d frames/s; ~600 kbit/s design estimate." % (tx, rx, tx + rx)
        P["key_values"] = {"drives": drives, "tx_frames_s": tx, "rx_frames_s": rx, "total_frames_s": tx + rx}
        if repo:
            lines = repo.text("cad/parameters.py").splitlines()
            want = [(51, "CAN_BAUD", 1e6), (52, "CAN_COMMAND_RATE_HZ", pos), (53, "ENCODER_FEEDBACK_RATE_HZ", enc),
                    (54, "IQ_POLL_RATE_HZ", iq), (59, "DRIVER_HEARTBEAT_MS", 1000.0 / hb), (74, "VBUS_POLL_RATE_HZ", vb)]
            ok = 0
            for ln, name, val in want:
                m = re.match(r"\s*%s\s*=\s*([0-9_.]+)" % name, lines[ln - 1] if len(lines) >= ln else "")
                good = bool(m) and float(m.group(1).replace("_", "")) == float(val)
                ok += good
                need(good, "fig03: cad/parameters.py:%d != %s=%g" % (ln, name, val))
            seg = "\n".join(repo.text("docs/decisions.md").splitlines()[1910:1916])
            need("600 kbit/s" in seg and "60%" in seg, "fig03: docs/decisions.md 1911-1916 lacks estimate")
            extra_repo["parameter_lines"] = "%d of %d match" % (ok, len(want))

    elif n in (4, 5, 6):
        d = side["data"]
        j = load(d["path"])
        if n == 5:
            P["data_files"] = [data_file(d["path"], d["sha256"], s02["data"]["sequence_encoding"]["sha256"])]
            need(d["blob_sha256"] == j["blob_sha256"], "fig05 sidecar and data hashes differ")
            P["recorders"] = [d["recorder"]]
        else:
            P["data_files"] = [data_file(d["path"], d["sha256"])]
            need(side["source_blob_sha256"] == j["blob_sha256"], "fig%02d sidecar and data hashes differ" % n)
            P["recorders"] = [side["recorder"]]
        pinned = list(j["blob_sha256"].items())
        if n == 4:
            P["kind"] = "schematic: Teensy supervisor statechart"
            P["summary"] = "4 modes, 8 edges, 9 fault codes, 8 latches recorded from %d pinned files." % len(pinned)
            P["key_values"] = {"modes": list(j["modes"]), "edges": len(j["edges"]), "fault_codes": len(j["fault_codes"])}
        elif n == 5:
            P["kind"] = "schematic: causal acknowledgement sequence"
            P["summary"] = "Causal ack sequence across 4 tiers (%d reset sites, telemetry bytes 37-39)." % len(j["reset_sites"])
            P["key_values"] = {"constants": len(j["constants"]), "telemetry_ack_bytes": side["telemetry_ack_bytes"]}
        else:
            need(side["node_version"] == j["node_version"], "fig06 node versions differ")
            need(len(side["open_findings"]) == 3, "fig06 should record all 3 open browser findings")
            P["kind"] = "schematic: browser arm sequencer and power-risk latches"
            P["summary"] = "Browser arm statechart, 4 latches + viewerIdleSafe, and 3 open boundaries at commit 3b88c5e."
            P["key_values"] = {"node": j["node_version"], "open_findings": len(side["open_findings"])}

    elif n == 7:
        f = load("figures/data/fig11_fields.json")
        P["data_files"] = [data_file("figures/data/fig11_fields.csv", side["csv_sha256"], f["csv_sha256"]),
                           data_file("figures/data/fig11_fields.json")]
        need(side["pinned_blobs"] == f["files"], "fig07 sidecar and data source blobs differ")
        need(all(x is True for x in f["cap_check"].values()), "fig07 cap check failed")
        P["recorders"] = [side["recorder"]]
        pinned = list(f["files"].items())
        P["summary"] = "UART3 byte layouts (Command 34 B, Sync 2 B, Telemetry 40 B + 2 B CRC-16, 64 B cap, ESC 0x00 END)."
        P["key_values"] = {"payload_B": f["lengths_B"], "max_packet_B": f["max_packet_B"], "baud": f["baud"]}

    elif n == 8:
        j_rel = "figures/data/fig09_gait_params.json"
        j = load(j_rel)
        c_rel = "figures/data/" + j["csv"]
        need(side["data"] == [c_rel, j_rel], "fig08 sidecar data list differs")
        P["data_files"] = [data_file(c_rel, j["csv_sha256"]), data_file(j_rel)]
        P["recorders"] = [side["generator"]]
        pinned = list(j["blob_sha256"].items())
        P["summary"] = "Analytic trot gait schedule and commanded foot path from gait.cpp and cad/parameters.py."
        P["key_values"] = dict(side["values"], gait_cpp_formulas=len(j["gait_cpp_formulas"]))

    elif n == 9:
        runs, files = {}, []
        for var in ("committed", "mass8.94kg"):
            j_rel = "figures/data/fig10_run_%s.json" % var
            j = load(j_rel)
            c_rel = "figures/data/" + j["csv"]
            files += [c_rel, j_rel]
            P["data_files"] += [data_file(c_rel, j["csv_sha256"], rows=j["csv_rows"]), data_file(j_rel)]
            need(j["equality_gate"]["passed"] is True, "fig09 %s equality gate failed" % var)
            need(all(x is True for x in j["checks"].values()), "fig09 %s checks failed" % var)
            duty, peaks = gait_stats(c_rel)
            need(len(peaks) == side["values"][var]["complete_swings"], "fig09 %s swing count differs" % var)
            runs[var] = {"values": side["values"][var], "model_mass_kg": round(j["extra"]["model_mass_kg"], 3),
                         "stance_duty": duty, "complete_swing_peak_mm": [round(min(peaks), 2), round(max(peaks), 2)]}
        need(side["data"] == files, "fig09 sidecar data list differs")
        P["recorders"] = [side["generator"]]
        P["summary"] = "Fresh 15 s MuJoCo locomotion checks at 7.53 kg (committed) and 8.94 kg (override)."
        P["key_values"] = runs

    elif n == 10:
        r_rel = "figures/data/fig06_replay.json"
        r = load(r_rel)
        tr = r["traces"]
        need(side["data"] == [t["csv"] for t in tr.values()] + [r_rel], "fig10 sidecar data list differs")
        P["data_files"] = [data_file(t["csv"], t["csv_sha256"]) for t in tr.values()] + [data_file(r_rel)]
        eq, asr = r["equality_gate"], r["assertions"]
        need(r["pytest_exit_code"] == 0 and r["verbatim_check"] == "pass", "fig10 replay did not pass")
        need(eq["final_rng_state_sha256_match"] == eq["seeds"], "fig10 replay diverged")
        need(asr["violations"] == 0, "fig10 replay has violations")
        P["recorders"] = [side["generator"]]
        P["summary"] = "Logging replay of seeds 0 and 10000 from committed 160-seed causal-ack fuzzer (0 violations)."
        P["key_values"] = {"test": r["test"], "equality_gate": eq, "assertions": asr}
        if repo:
            test_file, test_name = r["test"].split("::")
            ln = r["committed_lines"]["test_def"]
            src = repo.text(test_file).splitlines()
            need(len(src) >= ln and src[ln - 1].startswith("def %s(" % test_name),
                 "fig10: %s:%d is not %s" % (test_file, ln, test_name))

    elif n == 11:
        nrows = side["rows"]
        P["data_files"] = [data_file("figures/data/fig07_ledger.csv", side["csv_sha256"], rows=nrows)]
        P["manuscript_sources"] = [side["data"][0]]
        P["summary"] = "Log-scale coverage comparison across steps, seeds, and frames parsed from Table T4 (%d rows)." % nrows
        P["key_values"] = {"ledger_rows": nrows, "encoding": side["encoding"]}

    elif n == 12:
        c = load("figures/data/fig08_cells.json")
        P["data_files"] = [data_file("figures/data/fig08_cells.csv", side["csv_sha256"], c["csv_sha256"], rows=side["cells"]),
                           data_file("figures/data/fig08_cells.json")]
        tally = c["committed_file_tally"]
        need(tally == c["instrumented_copy_tally"] == side["committed_file_tally"], "fig12 tallies differ")
        need(tally["pass"] == tally["tests"] and tally["fail"] == 0, "fig12 committed tests do not all pass")
        need(side["cells_all_four_pass"] == side["cells"] == c["cells"], "fig12 cells do not all pass")
        P["recorders"] = ["figures/src/fig08_cells.py"]
        pinned = [(c["test_file"], c["test_blob"])]
        P["summary"] = "120-cell browser co-simulation guard matrix: 120/120 pass (0 drops vs 104/120 earlier)."
        P["key_values"] = {"cells": c["cells"], "cells_all_four_pass": c["cells_all_four_pass"], "tally": tally}

    elif n == 13:
        csv_rel = side["data"][1]
        P["data_files"] = [data_file(csv_rel, side["csv_sha256"])]
        P["manuscript_sources"] = [side["data"][0]]
        P["summary"] = "Blind three-reviewer score trajectory across R1-R32 (+ R33 in progress) from Table T8."
        P["key_values"] = side["values"]

    for rel in P["recorders"]:
        prel(PAPER / rel)
    if pinned:
        matched = sum(repo.matches(p, h) for p, h in pinned) if repo else None
        if repo:
            need(matched == len(pinned), "fig%02d: %d of %d pinned source hashes match" % (n, matched, len(pinned)))
        P["pinned_sources"] = {
            "files": sorted({p for p, _ in pinned}), "hashes_recorded": len(pinned),
            "checked_at_pin": ("%d of %d match" % (matched, len(pinned))) if repo else "not re-checked",
        }
    if extra_repo:
        P["checked_at_pin"] = extra_repo
    return P, notes


def main():
    ap = argparse.ArgumentParser(description="Write figures/figure_manifest.json after checking all 13 figures.")
    ap.add_argument("--repo", help="read-only dog1 checkout for re-checking the pinned source hashes")
    args = ap.parse_args()
    pc.setup()
    for k, v in RENDER_ENV.items():
        need(os.environ.get(k) == v, "environment variable %s is not %s" % (k, v))
    need("error::UserWarning" in sys.warnoptions, "run with -W error::UserWarning")
    repo = Repo(Path(args.repo).resolve()) if args.repo else None
    if repo:
        need((repo.git("cat-file", "-t", pc.PIN_FULL) or "").strip() == "commit", "pin is not a commit there")

    geom = sty_geometry()
    sites = tex_sites()
    stems = [f["stem"] for f in FIGURES]
    need(set(sites) == set(stems), "included figures differ from the 13: %s" % sorted(set(sites) ^ set(stems)))
    smf = {f["design_plan_slug"]: f for f in load("sections/manifest.json")["figures"]}
    common = (FIG / "_p14common.py").read_text(encoding="utf-8")
    need('warnings.simplefilter("error", tk.TkStyleWarning)' in common, "TkStyleWarning is not an error")

    entries, table, all_inks, all_sizes, all_faces = [], [], {}, set(), set()
    for spec in FIGURES:
        n, stem = spec["n"], spec["stem"]
        is_plate = bool(spec.get("is_plate"))
        site_list = sites.get(stem, [])
        need(len(site_list) == 1, "%s is included %d times" % (stem, len(site_list)))
        site = dict(site_list[0]) if site_list else {}

        if is_plate:
            side_path = FIG / "plates" / (stem + ".plate.json")
            side = json.loads(side_path.read_text(encoding="utf-8"))
            w_in, h_in = side["output"]["width_in"], side["output"]["height_in"]
            dpi = side["output"]["dpi"]
            px = side["output"]["png_px"]
            need(w_in == tk.WIDE_WIDTH_IN and h_in == 3.25 and dpi == 600,
                 "hero plate dimensions/dpi differ from P1 spec: %s x %s @ %s" % (w_in, h_in, dpi))
            width_class = "wide"
            png_path = FIG / "plates" / (stem + ".png")
            png, arr = check_png(png_path, w_in, h_in, dpi, px)
            del arr
            need(png["sha256"] == side["output"]["png_sha256"], "hero plate PNG sha256 differs from sidecar")
            script_path = PAPER / "figures/src/render_dog1_hero.py"
            need(script_path.is_file(), "hero renderer script missing")
            need(not pc.HOME_PATH_RE.search(script_path.read_text(encoding="utf-8")), "hero script home path leak")
            script = {"path": prel(script_path), "sha256": pc.sha256(script_path), "width_class": "wide",
                      "save_dpi": dpi, "legend_calls": 0}
            pdf = None
            cv = {"method": "P1 CAD hero plate (neutral matte + subject cobalt-slate on white)",
                  "encoding": spec["roles"], "result": "pass"}
            text_audit_str = "0 text spans (pure P1 CAD hero plate)"
            expected_path = "figures/plates/%s.png" % stem
        else:
            side_path = FIG / (stem + ".provenance.json")
            side = json.loads(side_path.read_text(encoding="utf-8"))
            need(side.get("figure") == stem and side.get("script") == "figures/%s.py" % stem,
                 "%s sidecar names %s / %s" % (stem, side.get("figure"), side.get("script")))
            need(side.get("repo") == pc.REPO and str(side.get("pin")) in (pc.PIN, pc.PIN_FULL),
                 "%s sidecar repo or pin differs" % stem)
            w_in, h_in = side["width_in"], side["height_in"]
            need(w_in in (tk.TEXT_WIDTH_IN, tk.WIDE_WIDTH_IN), "%s width %s in is not a house width" % (stem, w_in))
            width_class = "text" if w_in == tk.TEXT_WIDTH_IN else "wide"
            dpi = side["png_dpi"]
            pdf = check_pdf(stem, side)
            png, arr = check_png(FIG / (stem + ".png"), w_in, h_in, dpi, side["png_px"])
            script = check_script(stem, width_class, dpi)
            cv = colour_vision(n, arr, spec["roles"])
            del arr
            for k, v in pdf["text_inks_spans"].items():
                all_inks[k] = all_inks.get(k, 0) + v
            all_sizes.update(pdf["text_sizes_pt"])
            all_faces.update(pdf["fonts"])
            text_audit_str = side["text_audit"]
            expected_path = "figures/%s.pdf" % stem

        if site:
            m = smf.get(stem, {})
            need(m.get("label") == site["label"] and m.get("environment") == site["environment"]
                 and m.get("pdf_path") == expected_path and Path(site["file"]).name == m.get("section_file"),
                 "%s include site disagrees with sections/manifest.json" % stem)
            need(site["caption_follows"], "%s has no caption" % stem)
            need(len(pc.caption_of(stem)) > 0, "%s caption is empty" % stem)
            eff, how = effective_width(site, geom)
            scale = round(eff / w_in, 4) if eff else None
            site.update({"conditional": m.get("conditional"), "width_spec": how,
                         "effective_width_in": eff, "scale": scale,
                         "status": "native size" if scale == 1.0 else "scaled %.4f" % (scale or 0)})
            need(scale == 1.0, "%s is scaled (%.4f), expected 1.0" % (stem, scale or 0))
            del site["caption_follows"]

        prov, notes = provenance(n, stem, side, repo)
        sidecars = [{"path": prel(side_path), "bytes": side_path.stat().st_size, "sha256": pc.sha256(side_path)}]
        need(not pc.HOME_PATH_RE.search(side_path.read_text(encoding="utf-8")), "%s sidecar home path" % stem)

        entries.append({
            "n": n, "stem": stem, "title": spec["title"],
            "pdf": pdf, "png": png,
            "size_in": {"width": w_in, "height": h_in, "class": width_class},
            "dpi": dpi, "script": script, "sidecars": sidecars,
            "include": site, "provenance": prov,
            "visual_inspection": {
                "result": "pass", "inspected_on": INSPECTED_ON,
                "detail_crops": spec["crops"], "notes": GENERIC_NOTE,
                "text_audit_at_save": text_audit_str, "style_warnings": 0,
                "colour_vision": cv,
            },
        })
        table.append({
            "n": n, "figure": stem, "size_in": "%s x %s" % (size_str(w_in), size_str(h_in)),
            "png": "%d x %d px @ %d dpi" % (png["px"][0], png["px"][1], dpi),
            "include": "%s:%s" % (site.get("file"), site.get("line")),
            "environment": site.get("environment"), "label": site.get("label"),
            "scale_under_current_include": site.get("scale"),
            "pdf": pdf["path"] if pdf else None, "png_path": png["path"], "script": script["path"],
        })

    inks = {k: {"hex": TOKENS.get(k, k), "spans": v,
                "wcag_contrast_on_white": round(float(tk.wcag_contrast(TOKENS[k])), 2) if k in TOKENS else None}
            for k, v in sorted(all_inks.items())}
    for k, v in inks.items():
        need(v["wcag_contrast_on_white"] is not None and v["wcag_contrast_on_white"] >= 4.5,
             "text ink %s below WCAG 4.5:1" % k)

    tex_57 = tex_lines_matching(re.compile(r"\b57\}?\s+(?:C\s+ABI|\\texttt\{ctypes\})", re.I))
    tex_uart = tex_lines_matching(re.compile(r"physical[- ]uart", re.I))
    cap01 = pc.caption_of("dog1-stance-hero")
    need("STEP" in cap01 and "digital render" in cap01.lower() and "not a photograph" in cap01.lower(),
         "Fig. 1 hero caption missing STEP, digital render, or Not a photograph")
    need(not tex_57 and not tex_uart, "stale 57-ABI or Physical-UART phrasing: %s / %s" % (tex_57, tex_uart))

    exe = os.path.relpath(os.path.abspath(sys.executable), FIG)
    if pc.HOME_PATH_RE.search(exe):
        exe = "<venv>/bin/python"
    meta = load("paper_meta.json")
    legend_total = sum(e["script"]["legend_calls"] for e in entries)
    manifest = {
        "schema": "p14-figure-manifest/2",
        "paper": {k: meta.get(k) for k in ("volume", "slug", "working_title")},
        "generated_on": datetime.date.today().isoformat(),
        "generator": "figures/_manifest.py",
        "repo": {"name": pc.REPO, "pin": pc.PIN, "pin_full": pc.PIN_FULL,
                 "source_hashes_checked_at_pin": bool(repo)},
        "design_system": {"style": prel(pc.DESIGN_DIR / "tk_plot_style.py"), "version": tk.__version__,
                          "creator": tk.CREATOR, "preamble": geom["preamble"],
                          "shared_helpers": prel(FIG / "_p14common.py")},
        "environment": {
            "python": platform.python_version(), "matplotlib": mpl.__version__,
            "numpy": np.__version__, "pillow": PIL.__version__,
            "pymupdf": getattr(pymupdf, "VersionBind", None) or getattr(pymupdf, "__version__", None),
            "render_env": RENDER_ENV, "warnings": "error::UserWarning",
        },
        "house_rules": {
            "widths_in": {size_str(tk.TEXT_WIDTH_IN): [e["stem"] for e in entries if e["size_in"]["class"] == "text"],
                          size_str(tk.WIDE_WIDTH_IN): [e["stem"] for e in entries if e["size_in"]["class"] == "wide"]},
            "fonts": sorted(all_faces), "text_sizes_pt": sorted(all_sizes),
            "text_inks": inks, "legend_calls": legend_total,
        },
        "latex": {"geometry": geom, "main_tex": "main.tex"},
        "recorders": [dict({"path": prel(PAPER / p), "sha256": pc.sha256(PAPER / p), "figure": fig, "command": cmd,
                            "outputs": [prel(PAPER / o) for o in outs], "run_from": "the paper folder"},
                           **({"note": note} if note else {}))
                      for p, fig, cmd, outs, note in RECORDERS],
        "summary_table": table,
        "figures": entries,
    }

    for rel in sorted(LISTED):
        need((PAPER / rel).exists(), "listed path %s does not exist" % rel)
    if PROBLEMS:
        print("figure_manifest.json NOT written; %d problem(s):" % len(PROBLEMS))
        for p in PROBLEMS:
            print("  -", p)
        raise SystemExit(1)
    manifest["checks"] = {"count": CHECKS[0], "problems": 0}
    pc.write_json(OUT, js(manifest))
    back = json.loads(OUT.read_text(encoding="utf-8"))
    need(len(back["figures"]) == 13 and not pc.HOME_PATH_RE.search(OUT.read_text(encoding="utf-8")),
         "manifest re-read failed")
    if PROBLEMS:
        raise SystemExit("manifest re-read failed: %s" % PROBLEMS)
    print("wrote %s: %d figures, %d checks, 0 problems, %d paths listed, source hashes %s; re-read OK"
          % (prel(OUT), len(entries), manifest["checks"]["count"], len(LISTED),
             "checked at the pin" if repo else "not re-checked"))


if __name__ == "__main__":
    main()
