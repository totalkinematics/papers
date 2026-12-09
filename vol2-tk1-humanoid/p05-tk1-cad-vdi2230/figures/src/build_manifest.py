"""Check every figure and plate the P05 paper includes, then write figures/figure_manifest.json.

    cd <papers repo> && OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
        NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 \
        [TK_ROBOT_GEOM=<robot checkout at 744e8cc>] [TK_ROBOT_VENDOR=<robot checkout with cad/vendor>] \
        [TK_AUDIT_ROOT=<folder holding 2026-12-07-tk-full-audit>] \
        python vol2-tk1-humanoid/p05-tk1-cad-vdi2230/figures/src/build_manifest.py

The manifest holds one record per graphic included in main.tex or sections/*.tex
(\\tkteaser, \\tkwidegraphic, or \\includegraphics), covering:
  * 2 rendered CAD plates in figures/plates/ (P1 hero PNG + P3 exploded PDF/PNG);
  * 6 matplotlib data figures in figures/ (all native 4.6 in, zero vector alpha, Inter-only);
plus metadata recording the 2 inline TikZ diagrams (fig02, fig06) and booktabs table (old fig07).

The script writes nothing if any check fails.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import sys
import zlib
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import _common as C  # noqa: E402

FIG, PAPER, REPO, SRC, DATA, DESIGN = C.FIG, C.PAPER, C.REPO, C.SRC, C.DATA, C.DESIGN
PLATES = FIG / "plates"
SECTIONS = PAPER / "sections"
OUT = FIG / "figure_manifest.json"
TEXT_IN, WIDE_IN = float(C.tk.TEXT_WIDTH_IN), float(C.tk.WIDE_WIDTH_IN)
FIG_PREFIX = C.rel(FIG) + "/"
INSPECTED_ON = "2026-12-09"


class ManifestError(RuntimeError):
    """A figure or its record failed a check; nothing was written."""


INSPECTED_PNG_SHA256 = {
    "tk1-assembly-hero": "38f2d13e2459ac53a08fd406fed08573e39457c7085af08550d285bffb7dbb30",
    "tk1-waist-exploded": "ad3c16d7fcaf77a59de45eca82e7307e7bd884da5faaad824e0d9d7e128ac4cd",
    "fig03_strip_margin_census": "0dcb263e64d0c1bced05a9564e88c9722d594925e68accf5ac93aef6bddd5f61",
    "fig04_friction_hold_margin": "2405ce6004fc9ea8582b5f7c6c23eaf2db71799a2dbf96a4e15c729514ce72a4",
    "fig05_a01_torque_window": "14c37ca6753b7cc1c84160879e6626946f47a082c4f260d2113d8a009adce335",
    "fig08_mass_budget": "27d8e4701c6f8c6c275da30bca236196c8c3b1188ea0cb607cd49df3dfab0900",
    "fig09_fastener_census": "b1808f0d17e18257fac1545266ce351b493bdbe0d7554307cbcbcddb128051a4",
    "fig10_review_trajectory": "d1b9db1b0278b176e46f5f63252f50bb01cf416538568ff70dd154c2e1b56a5c",
}

INSPECTION_METHOD = (
    "PNG opened with read_file at full resolution and judged against _design_system/visual_rubric.md "
    "(type sizes and colours, overlaps, crossings, clipping, direct labels, white ground, number agreement "
    "with the paper); CAD plates also checked against _design_system/cad_plate_spec.md sections 4 to 16."
)

INSPECTION_NOTES = {
    "tk1-assembly-hero": (
        "P1 hero plate (6.5 x 3.25 in, 600 dpi, 3900 x 1950 px, 2x supersampled RGB PNG on pure white). "
        "Perspective three-quarter view (fovy=18 deg) of tk1 at pinned commit 744e8cc with alternate wheeled "
        "and pedestal lower modules ghosted behind. Continuous studio shading in house neutral/metal/ghost "
        "ramps, 0.9 pt ink silhouettes, 0.5 pt creases at exact spec depth_eps_mm=0.05, pure white ground "
        "(contact_shadow_max_hex=null), zero labels, fill_v=0.820."
    ),
    "tk1-waist-exploded": (
        "P3 exploded plate (6.5 x 2.85 in, 600 dpi tone raster under vector ink) in Section 3. "
        "Zero isometric dimension bracket, zero boxes or borders (spec section 7), unframed 2.4x waist-tab "
        "detail separated cleanly by whitespace with 'Waist-tab detail, 2.4x' label, 300 deg leadered inset "
        "callout anchored to visible P02 clinch-nut seat with zero crossings, all 7 right-column lines "
        "aligned to x0=345.21 pt, house stroke weights [0.4, 0.5, 0.9, 1.2] pt only, datum height z = 86.5 mm, "
        "circular procurement numerals 1-4, fill_h=0.8310 and fill_v=0.8032 inside [0.78, 0.86], min margin "
        "9.43% (>6% QA7 floor), complete sidecar with zero null commits."
    ),
    "fig03_strip_margin_census": (
        "Stacked 2-panel census at native 4.6 x 5.05 in with bold lowercase (a)/(b) panel letters, quantity-"
        "labelled Torque (N*m) header, direct inline marker callouts with 1.6 pt ink dots, explicit panel-(b) "
        "hollow-square key ('Flat-collar check (0.14)') in open right whitespace, zero cap-line crossings, "
        "zero leader/text collisions (including full clearance around 0.601, 0.741, 0.490, and 0.467), and "
        "non-subscripted x-axis label."
    ),
    "fig04_friction_hold_margin": (
        "Native 4.6 in friction-hold margin plot with direct inline series labels (no top legend row), "
        "paper-white grid knockouts behind all direct labels, in-axes (i)-(iv) labels, sorted group (iv), "
        "clear Friction probe callout below divider anchored to static roll, plain 'Capacity / requirement (ratio)' "
        "x-axis label, 1.5x arm-rule annotation, and zero connectors crossing group (iii)."
    ),
    "fig05_a01_torque_window": (
        "Native 4.6 in torque-window plot using pre-blended opaque tint (zero vector alpha), paper-white grid "
        "knockouts behind all labels and panel letters, physics-only labels ('K = 0.20 / flat collar' and "
        "'flat-collar overestimate'), non-straddling 12.54 N*m callout strictly left of feasible band, in-band "
        "1.763-2.079 N*m label, Nominal-head probe callout, and tkink end-of-line labels."
    ),
    "fig08_mass_budget": (
        "Native 4.6 x 2.45 in horizontal mass-budget bar chart with staircase direct bar/tick labels and "
        "paper-white grid knockouts (no top legend row, bottom notes moved to caption). Uniform 3-decimal "
        "thin-space percentages across all 10 groups and total; all CAD masses, caps, shares, and margins match "
        "Section 3 (21.7745 kg vs 21.88 kg cap). Zero vector alpha and zero leader/bar collisions."
    ),
    "fig09_fastener_census": (
        "Native 4.6 x 2.95 in stacked fastener census with direct O1-O4 segment headers, full 'Planned' / "
        "'Legged' Mass (g) column headers and direct Planned / Legged build bar labels, paper-white grid "
        "knockouts behind all bar counts and direct labels (bottom notes moved to caption), zero hairline "
        "stroke on narrow bars, and pre-blended opaque tints (zero vector alpha). Totals 730 planned pieces "
        "(534 legged)."
    ),
    "fig10_review_trajectory": (
        "Native 4.6 in 2-panel review trajectory with bold lowercase (a)/(b) panel letters, direct Seat A/B/C "
        "curve labels inside (a) (no legend box), paper-white grid knockouts behind all labels and panel "
        "letters, plain Score (out of 10), Findings (count), and CAD verification round axis labels, "
        "pre-blended opaque tint (zero vector alpha), and Critical leader strictly left of the R5 bar."
    ),
}

SCRIPT_BY_STEM = {
    "tk1-assembly-hero": "plate_tk1_assembly_hero.py",
    "tk1-waist-exploded": "plate_tk1_waist_exploded.py",
    "fig03_strip_margin_census": "fig03_strip_margin_census.py",
    "fig04_friction_hold_margin": "fig04_friction_hold_margin.py",
    "fig05_a01_torque_window": "fig05_a01_torque_window.py",
    "fig08_mass_budget": "fig08_mass_budget.py",
    "fig09_fastener_census": "fig09_fastener_census.py",
    "fig10_review_trajectory": "fig10_review_trajectory.py",
}

INC = re.compile(r"\\(includegraphics|tkwidegraphic)\*?(?:\[([^\]]*)\])?\{([^}]*)\}")
TEASER = re.compile(r"\\tkteaser(?:\[([^\]]*)\])?\{([^}]*)\}\{([^}]*)\}")
COMMENT = re.compile(r"(?<!\\)%.*")
BEGIN = re.compile(r"\\begin\{(figure\*?|tkplate)\}")
END = re.compile(r"\\end\{(figure\*?|tkplate)\}")
LABEL = re.compile(r"\\label\{([^}]*)\}")
MACRO_IN = {r"\textwidth": TEXT_IN, r"\linewidth": TEXT_IN, r"\columnwidth": TEXT_IN, r"\tkwidewidth": WIDE_IN}
UNIT_IN = {"in": 1.0, "pt": 1 / 72.27, "bp": 1 / 72.0, "mm": 1 / 25.4, "cm": 1 / 2.54}


def placed_width(cmd: str, opts: str) -> float | None:
    if cmd == "tkwidegraphic" and "width" not in opts:
        return WIDE_IN
    if cmd == "tkteaser":
        w = opts.strip()
        return MACRO_IN.get(w) if w.startswith("\\") else None
    m = re.search(r"(?<![a-z])width\s*=\s*([0-9.]*)\s*(\\[A-Za-z]+|in|pt|bp|mm|cm)", opts)
    if not m:
        return None
    factor = float(m.group(1)) if m.group(1) else 1.0
    unit = m.group(2)
    base = MACRO_IN.get(unit) if unit.startswith("\\") else UNIT_IN[unit]
    return None if base is None else round(factor * base, 4)


def includes() -> tuple[dict[str, dict], dict[str, Path]]:
    found: dict[str, dict] = {}
    paths: dict[str, Path] = {}
    tex_files = [PAPER / "main.tex"] + sorted(SECTIONS.glob("*.tex"))
    for tex in tex_files:
        lines = tex.read_text(encoding="utf-8").splitlines()
        for i, raw in enumerate(lines):
            clean = COMMENT.sub("", raw)
            for m in TEASER.finditer(clean):
                label, target, width_arg = (m.group(1) or "").strip() or None, m.group(2).strip(), m.group(3).strip()
                path = PAPER / target
                stem = path.stem
                if stem in found:
                    raise ManifestError(f"{stem} is included twice")
                found[stem] = {
                    "file": C.rel(tex), "line": i + 1, "command": "\\tkteaser", "options": width_arg,
                    "target": target, "environment": "tkteaser", "label": label, "caption_line": i + 1,
                    "placed_width_in": placed_width("tkteaser", width_arg),
                    "scale_or_height_option": False,
                }
                paths[stem] = path
            for m in INC.finditer(clean):
                cmd, opts, target = m.group(1), (m.group(2) or "").strip(), m.group(3).strip()
                env = label = caption = None
                for k in range(i, max(i - 8, -1), -1):
                    b = BEGIN.search(lines[k])
                    if b:
                        env = b.group(1)
                        break
                for k in range(i, min(i + 20, len(lines))):
                    if caption is None and "\\caption" in lines[k]:
                        caption = k + 1
                    lab = LABEL.search(lines[k])
                    if label is None and lab:
                        label = lab.group(1)
                    if END.search(lines[k]):
                        break
                path = PAPER / target
                if not path.suffix:
                    path = path.with_suffix(".pdf")
                stem = path.stem
                if stem in found:
                    raise ManifestError(f"{stem} is included twice")
                found[stem] = {
                    "file": C.rel(tex), "line": i + 1, "command": "\\" + cmd, "options": opts, "target": target,
                    "environment": env, "label": label, "caption_line": caption,
                    "placed_width_in": placed_width(cmd, opts),
                    "scale_or_height_option": bool(re.search(r"(scale|height)\s*=", opts)),
                }
                paths[stem] = path
    return found, paths


HOME = str(Path.home())
USER = Path.home().name
PERSONAL = [s.encode() for s in (HOME, USER) if len(s) >= 4]
ROOT_BYTES = [r.encode() for r in C.WORKSTATION_ROOTS]


def literal_hits(blob: bytes) -> list[str]:
    hits = [r.decode() for r in ROOT_BYTES if r in blob]
    if any(p in blob for p in PERSONAL):
        hits.append("home folder or user name")
    return hits


def text_hits(text: str) -> list[str]:
    hits = literal_hits(text.encode("utf-8"))
    for n, line in enumerate(text.splitlines(), 1):
        if C.G3_PATH.search(line):
            hits.append(f"G3 path on line {n}")
    return hits


STREAM = re.compile(rb"stream\r?\n(.*?)\r?\nendstream", re.S)
INFO = re.compile(rb"/(Creator|Producer|CreationDate|ModDate|Title|Author|Subject|Keywords)\s*\(((?:\\.|[^\\)])*)\)")
PLACE = re.compile(rb"([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+cm\s*/([A-Za-z0-9_.\-]+)\s+Do")


def inflate(blob: bytes) -> bytes:
    try:
        return zlib.decompressobj().decompress(blob)
    except zlib.error:
        return blob


def pdf_facts(path: Path) -> tuple[dict, list[str]]:
    data = path.read_bytes()
    problems: list[str] = []
    mb = re.search(rb"/MediaBox\s*\[\s*([-0-9.\s]+?)\s*\]", data)
    box = [float(v) for v in mb.group(1).split()] if mb else []
    if len(box) != 4:
        raise ManifestError(f"{path.name}: no MediaBox")
    w_pt, h_pt = box[2] - box[0], box[3] - box[1]
    pages = len(re.findall(rb"/Type\s*/Page\b", data))
    fonts = sorted({f.decode("latin-1") for f in re.findall(rb"/BaseFont\s*/([^\s/\[\]<>()]+)", data)})
    descriptors = len(re.findall(rb"/Type\s*/FontDescriptor\b", data))
    fontfiles = [f.decode() for f in re.findall(rb"/FontFile([23]?)\s", data)]
    type3 = len(re.findall(rb"/Subtype\s*/Type3\b", data))
    type1 = len(re.findall(rb"/Subtype\s*/Type1\b", data))
    families = sorted({re.sub(r"^[A-Z]{6}\+", "", f).split("-")[0] for f in fonts})

    objpos: dict[int, int] = {}
    for m in re.finditer(rb"(\d+)\s+0\s+obj\b", data):
        objpos.setdefault(int(m.group(1)), m.end())

    def obj_head(num: int) -> bytes:
        pos = objpos.get(num)
        if pos is None:
            return b""
        ends = [e for e in (data.find(b"stream", pos), data.find(b"endobj", pos)) if e != -1]
        return data[pos:min(ends)] if ends else data[pos:]

    xdicts = [m.group(1) for m in re.finditer(rb"/XObject\s*<<(.*?)>>", data, re.S)]
    xdicts += [obj_head(int(n)) for n in re.findall(rb"/XObject\s+(\d+)\s+0\s+R", data)]
    xobjects: dict[str, int] = {}
    for d in xdicts:
        for name, num in re.findall(rb"/([A-Za-z0-9_.\-]+)\s+(\d+)\s+0\s+R", d):
            xobjects[name.decode()] = int(num)
    images: dict[str, dict] = {}
    for name, num in sorted(xobjects.items()):
        head = obj_head(num)
        if not re.search(rb"/Subtype\s*/Image\b", head):
            continue
        w = re.search(rb"/Width\s+(\d+)", head)
        h = re.search(rb"/Height\s+(\d+)", head)
        cs = re.search(rb"/ColorSpace\s*/(\w+)", head)
        images[name] = {
            "name": name, "width_px": int(w.group(1)), "height_px": int(h.group(1)),
            "colorspace": cs.group(1).decode() if cs else None,
            "filters": sorted({f.decode() for f in re.findall(rb"/(\w+Decode)\b", head)}),
            "smask": b"/SMask" in head,
        }
    streams = [inflate(m.group(1)) for m in STREAM.finditer(data)]
    for s in streams:
        for m in PLACE.finditer(s):
            img = images.get(m.group(7).decode())
            if img is not None and float(m.group(1)) and float(m.group(4)):
                a, d = float(m.group(1)), float(m.group(4))
                img["placed_pt"] = [round(a, 3), round(d, 3)]
                img["effective_dpi"] = round(img["width_px"] / (abs(a) / 72.0), 2)
                img["effective_dpi_y"] = round(img["height_px"] / (abs(d) / 72.0), 2)

    # Vector partial alpha check (0 < ca/CA < 1; 0 is matplotlib's edgecolor='none')
    partial_alpha = [
        m.group(0).decode("latin-1")
        for m in re.finditer(rb"/(?:ca|CA)\s+([0-9.]+)", data)
        if 0.001 < float(m.group(1)) < 0.999
    ]

    info = {k.decode(): re.sub(rb"\\([()\\])", rb"\1", v).decode("latin-1") for k, v in INFO.findall(data)}
    leaks = literal_hits(data)
    for s in streams:
        leaks += [f"inflated stream: {h}" for h in literal_hits(s)]
    leaks += [f"Info /{k}" for k, v in info.items() if C.has_workstation_path(v)]

    if pages != 1:
        problems.append(f"{pages} pages")
    if not any(abs(w_pt - 72 * t) < 0.01 for t in (TEXT_IN, WIDE_IN)):
        problems.append(f"width {w_pt} pt is not 4.6 or 6.5 in")
    if type3 or type1 or fontfiles.count("") or fontfiles.count("3"):
        problems.append(f"fonts not all embedded TrueType (Type3 {type3}, Type1 {type1}, files {fontfiles})")
    if descriptors != fontfiles.count("2"):
        problems.append(f"{descriptors} font descriptors but {fontfiles.count('2')} FontFile2 streams")
    if any(not f.startswith("Inter") for f in families):
        problems.append(f"non-Inter font families {families}")
    if not info.get("Creator", "").startswith("tk_plot_style"):
        problems.append(f"Creator {info.get('Creator')!r}")
    if partial_alpha:
        problems.append(f"partial vector alpha {partial_alpha}")
    for img in images.values():
        if img["smask"] or {"DCTDecode", "JPXDecode"} & set(img["filters"]):
            problems.append(f"image {img['name']} has alpha or JPEG")
    if leaks:
        problems.append(f"path leak: {sorted(set(leaks))}")
    facts = {
        "path": C.rel(path), "bytes": len(data), "sha256": C.sha256(path),
        "mediabox_pt": [round(v, 3) for v in box], "width_in": round(w_pt / 72, 4), "height_in": round(h_pt / 72, 4),
        "pages": pages, "fonts": fonts, "font_families": families, "font_descriptors": descriptors,
        "fontfile2_streams": fontfiles.count("2"), "type3_fonts": type3,
        "partial_vector_alpha": len(partial_alpha),
        "images": list(images.values()), "info": info, "xmp_metadata": b"/Metadata" in data,
    }
    return facts, problems


def png_chunks(blob: bytes) -> list[tuple[str, bytes]]:
    if blob[:8] != b"\x89PNG\r\n\x1a\n":
        raise ManifestError("not a PNG")
    out, pos = [], 8
    while pos + 8 <= len(blob):
        n = int.from_bytes(blob[pos:pos + 4], "big")
        kind = blob[pos + 4:pos + 8].decode("latin-1")
        out.append((kind, blob[pos + 8:pos + 8 + n]))
        pos += 12 + n
        if kind == "IEND":
            break
    return out


def chunk_text(kind: str, body: bytes) -> str:
    key, rest = body.split(b"\0", 1)
    if kind == "tEXt":
        text = rest
    elif kind == "zTXt":
        text = zlib.decompress(rest[1:])
    else:
        flag, rest = rest[0], rest[2:]
        _lang, rest = rest.split(b"\0", 1)
        _tkey, text = rest.split(b"\0", 1)
        if flag:
            text = zlib.decompress(text)
    return key.decode("latin-1") + "=" + text.decode("utf-8", errors="replace")


def png_facts(path: Path, min_dpi: int) -> tuple[dict, list[str]]:
    blob = path.read_bytes()
    chunks = png_chunks(blob)
    kinds = [k for k, _ in chunks]
    texts = [chunk_text(k, b) for k, b in chunks if k in ("tEXt", "zTXt", "iTXt")]
    with Image.open(path) as im:
        im.load()
        mode, (w_px, h_px), dpi_raw = im.mode, im.size, im.info.get("dpi")
        rgb = np.asarray(im.convert("RGB"))
    corners = rgb[[0, 0, -1, -1], [0, -1, 0, -1]]
    edge = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    dpi = [int(round(float(v))) for v in dpi_raw] if dpi_raw else None
    problems: list[str] = []
    if mode != "RGB" or "tRNS" in kinds:
        problems.append(f"mode {mode}, tRNS {'tRNS' in kinds}")
    if not dpi or dpi[0] != dpi[1] or dpi[0] < min_dpi:
        problems.append(f"dpi {dpi} (needs {min_dpi})")
    if not bool((corners == 255).all()):
        problems.append("corners are not white")
    leaks = literal_hits(blob) + [h for t in texts for h in text_hits(t)]
    if leaks:
        problems.append(f"path leak: {sorted(set(leaks))}")
    facts = {
        "path": C.rel(path), "bytes": len(blob), "sha256": C.sha256(path), "width_px": w_px, "height_px": h_px,
        "dpi": dpi[0] if dpi else None, "dpi_raw": [round(float(v), 4) for v in dpi_raw] if dpi_raw else None,
        "width_in": round(w_px / dpi[0], 4) if dpi else None,
        "height_in": round(h_px / dpi[1], 4) if dpi else None,
        "mode": mode, "chunks": sorted(set(kinds)), "text_chunks": texts,
        "corners_white": bool((corners == 255).all()),
        "border_white_fraction": round(float((edge == 255).all(axis=1).mean()), 4),
        "white_fraction": round(float((rgb == 255).all(axis=2).mean()), 4),
    }
    del rgb
    return facts, problems


def roots() -> dict[str, Path | None]:
    def env_path(name: str) -> Path | None:
        v = os.environ.get(name)
        return Path(v).expanduser().resolve() if v else None
    geom = env_path("TK_ROBOT_GEOM")
    return {"robot": geom, "vendor": env_path("TK_ROBOT_VENDOR") or geom, "audit": env_path("TK_AUDIT_ROOT")}


def locate(src: dict, rts: dict) -> tuple[Path | None, str]:
    repo, path = src.get("repo"), src.get("path") or ""
    if repo == "papers":
        return REPO / path, "papers"
    if repo == "robot":
        key = "vendor" if path.startswith("cad/vendor/") else "robot"
        return (rts[key] / path if rts.get(key) else None), key
    if isinstance(repo, str) and repo.startswith("audit scratch"):
        return (rts["audit"] / path if rts.get("audit") else None), "audit"
    return None, "unknown"


def git_blob(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def check_source(src: dict, rts: dict) -> dict:
    rec = {k: src[k] for k in ("repo", "commit", "path", "sha256", "sha256_at_freeze", "git_blob", "bytes",
                               "licence", "role") if k in src}
    want = src.get("sha256") or src.get("sha256_at_freeze")
    if not want:
        rec["check"] = "no hash recorded"
        return rec
    path, root = locate(src, rts)
    if path is None:
        rec["check"] = f"not re-hashed ({root} root not given)"
        return rec
    if not path.is_file():
        rec["check"] = "file not found"
        return rec
    ok = C.sha256(path) == want
    if ok and "bytes" in src:
        ok = path.stat().st_size == src["bytes"]
    if ok and "git_blob" in src:
        ok = git_blob(path) == src["git_blob"]
    if ok:
        rec["check"] = "match" + (" (sha256 and git blob)" if "git_blob" in src else "")
    elif "sha256_at_freeze" in src:
        rec["check"] = "changed since freeze (live file)"
    else:
        rec["check"] = "mismatch"
    return rec


PLATE_KEYS = ("schema", "stem", "type", "honesty", "sources", "pose", "camera", "lights", "tones", "edges",
              "colormap", "output", "command", "tools")


def check_sidecar(stem: str, sc: dict, width_in: float, height_in: float, png: dict, pdf: dict | None, plate: bool) -> list[str]:
    out, problems = sc.get("output", {}), []
    if sc.get("stem") != stem:
        problems.append(f"stem {sc.get('stem')!r}")
    if abs(out.get("width_in", 0) - width_in) > 0.002 or abs(out.get("height_in", 0) - height_in) > 0.002:
        problems.append(f"size {out.get('width_in')} x {out.get('height_in')} in vs {width_in} x {height_in}")
    if out.get("dpi") != png["dpi"]:
        problems.append(f"dpi {out.get('dpi')} vs PNG {png['dpi']}")
    want_files = [pdf["path"], png["path"]] if pdf else [png["path"]]
    if out.get("files") != want_files:
        problems.append(f"output files {out.get('files')} vs {want_files}")
    if plate:
        missing = [k for k in PLATE_KEYS if k not in sc]
        if missing:
            problems.append(f"plate sidecar lacks {missing}")
        if "digital render" not in sc.get("honesty", "").lower():
            problems.append("plate honesty line lacks 'digital render'")
        for s in sc.get("sources", []):
            if not {"repo", "path", "sha256", "licence"} <= set(s):
                problems.append(f"plate source {s.get('path')} lacks repo, path, sha256 or licence")
            if s.get("commit") is None:
                problems.append(f"plate source {s.get('path')} has commit: null")
            if "<cache folder>" in str(s.get("path", "")):
                problems.append(f"plate source has <cache folder> placeholder")
    else:
        if sc.get("robot_commit") != C.ROBOT_COMMIT:
            problems.append(f"robot_commit {sc.get('robot_commit')}")
    for s in sc.get("sources", []):
        if s.get("repo") == "robot" and s.get("commit") not in (None, "", C.ROBOT_COMMIT):
            problems.append(f"robot source {s.get('path')} at commit {s.get('commit')}")
    return problems


def figure(stem: str, inc: dict, target: Path, rts: dict) -> tuple[dict, list[str], list[dict]]:
    problems: list[str] = []
    base_dir = target.parent
    plate_path = base_dir / f"{stem}.plate.json"
    prov_path = base_dir / f"{stem}.provenance.json"
    plate = plate_path.is_file()
    pdf_path = base_dir / f"{stem}.pdf"
    png_path = base_dir / f"{stem}.png"
    script = SRC / SCRIPT_BY_STEM[stem]
    sidecar_path = plate_path if plate else prov_path
    for p in (png_path, sidecar_path, script):
        if not p.is_file() or p.stat().st_size == 0:
            raise ManifestError(f"{stem}: {p.name} is missing or empty")
    sc = json.loads(sidecar_path.read_text(encoding="utf-8"))
    declared_dpi = int(sc["output"]["dpi"])
    min_dpi = max(300, declared_dpi) if plate else 300

    png, p2 = png_facts(png_path, min_dpi)
    problems += [f"PNG {m}" for m in p2]
    pdf = None
    if pdf_path.is_file():
        pdf, p1 = pdf_facts(pdf_path)
        problems += [f"PDF {m}" for m in p1]
        if abs(png["width_px"] - pdf["width_in"] * png["dpi"]) > 1 or abs(png["height_px"] - pdf["height_in"] * png["dpi"]) > 1:
            problems.append(f"PNG {png['width_px']} x {png['height_px']} px is not the PDF size at {png['dpi']} dpi")
        for img in pdf["images"]:
            eff = min(img.get("effective_dpi") or 0, img.get("effective_dpi_y") or 0)
            if eff < min_dpi - 0.5:
                problems.append(f"embedded raster {img['name']} at {eff} dpi (needs {min_dpi})")
        if plate and not pdf["images"]:
            problems.append("plate PDF embeds no tone raster")
        width_in, height_in = pdf["width_in"], pdf["height_in"]
    else:
        width_in, height_in = float(png["width_in"]), float(png["height_in"])

    problems += [f"sidecar: {m}" for m in check_sidecar(stem, sc, width_in, height_in, png, pdf, plate=plate)]
    if png["sha256"] != INSPECTED_PNG_SHA256.get(stem):
        problems.append("PNG differs from the inspected bytes: inspect it again and update INSPECTED_PNG_SHA256")

    sources = [check_source(s, rts) for s in sc.get("sources", [])]
    drift = []
    for s in sources:
        if s["check"] in ("mismatch", "file not found"):
            if s.get("repo") == "papers" and s.get("path", "").startswith(FIG_PREFIX):
                problems.append(f"source {s['path']}: {s['check']}")
            else:
                drift.append({"figure": stem, "repo": s.get("repo"), "path": s.get("path"), "check": s["check"]})

    placed = inc["placed_width_in"]
    rec = {
        "stem": stem,
        "kind": "cad plate" if plate else "data figure",
        "type": sc.get("type"),
        "include": inc,
        "placement": {
            "native_width_in": width_in, "placed_width_in": placed,
            "scale": round(placed / width_in, 4) if placed else None,
            "native_size": bool(placed and abs(placed - width_in) < 0.005),
        },
        "size_in": [width_in, height_in],
        "dpi": png["dpi"],
        "pdf": pdf,
        "png": png,
        "sidecars": [{"path": C.rel(sidecar_path), "schema": sc.get("schema"), "sha256": C.sha256(sidecar_path)}],
        "script": {"path": C.rel(script), "sha256": C.sha256(script)},
        "robot_commit": sc.get("robot_commit", C.ROBOT_COMMIT),
        "honesty": sc.get("honesty"),
        "printed_strings_with_anchor": len(sc.get("printed_numbers", [])),
        "sources": sources,
        "visual_inspection": {
            "date": INSPECTED_ON, "method": INSPECTION_METHOD, "result": "pass",
            "inspected_png_sha256": INSPECTED_PNG_SHA256.get(stem),
            "png_matches_inspected": png["sha256"] == INSPECTED_PNG_SHA256.get(stem),
            "notes": INSPECTION_NOTES[stem],
        },
    }
    if plate:
        rec["plate"] = {k: sc.get(k) for k in ("type", "pose", "camera", "edges", "tessellation", "checks",
                                               "cad_envelope_mm") if k in sc}
    return rec, problems, drift


def file_rec(path: Path, role: str | None = None) -> dict:
    rec = {"path": C.rel(path), "bytes": path.stat().st_size, "sha256": C.sha256(path)}
    if role:
        rec["role"] = role
    return rec


def main() -> None:
    rts = roots()
    found, targets = includes()
    stems = sorted(found)

    figs, problems, drift = {}, {}, []
    for stem in stems:
        rec, probs, d = figure(stem, found[stem], targets[stem], rts)
        figs[stem], drift = rec, drift + d
        if probs:
            problems[stem] = probs

    used_by: dict[str, list[str]] = {}
    for stem, rec in figs.items():
        for s in rec["sources"]:
            if s.get("repo") == "papers" and s.get("path", "").startswith(C.rel(DATA) + "/"):
                used_by.setdefault(s["path"], []).append(stem)
    data_roles = {
        "council_tk1_cad-spec_r01-r12.tsv": "council review table filtered to repo tk1, slice cad-spec, rounds 1-12",
        "fastener_geometry_744e8cc.json": "M4 head geometry and nut-factor constants at 744e8cc",
        "fasteners_744e8cc.csv": "cad/out/fasteners.csv at 744e8cc",
        "mass_table_744e8cc.csv": "tools/mass_table.csv at 744e8cc",
        "robot_facts_744e8cc.json": "facts read from the robot at 744e8cc",
    }
    frozen = []
    for p in sorted(DATA.iterdir()):
        if p.is_file():
            r = file_rec(p, data_roles.get(p.name))
            r["used_by"] = sorted(set(used_by.get(r["path"], [])))
            frozen.append(r)

    for p in sorted(FIG.rglob("*")):
        if p.is_file() and p.suffix in (".json", ".csv", ".tsv", ".py", ".txt", ".md") and p != OUT:
            hits = text_hits(p.read_text(encoding="utf-8", errors="replace"))
            if hits:
                problems.setdefault("text files", []).append(f"{C.rel(p)}: {sorted(set(hits))}")

    if problems:
        raise ManifestError("checks failed, nothing written:\n" + "\n".join(
            f"  {k}: {m}" for k, ms in problems.items() for m in ms))

    meta = json.loads((PAPER / "paper_meta.json").read_text(encoding="utf-8"))
    all_sources = [s for r in figs.values() for s in r["sources"]]
    tally: dict[str, int] = {}
    for s in all_sources:
        key = s["check"].split(" (")[0] if s["check"].startswith("match") else s["check"]
        tally[key] = tally.get(key, 0) + 1
    widths = {}
    for r in figs.values():
        widths[f"{r['size_in'][0]} in"] = widths.get(f"{r['size_in'][0]} in", 0) + 1

    pdf_figs = [r for r in figs.values() if r["pdf"] is not None]
    manifest = {
        "schema": "tk-figure-manifest/1",
        "generated": datetime.date.today().isoformat(),
        "paper": {"path": C.rel(PAPER), "volume": meta.get("volume"), "slug": meta.get("slug"),
                  "working_title": meta.get("working_title")},
        "paths_relative_to": "papers repository root for paper files; robot repository root for robot files",
        "robot": {"commit": C.ROBOT_COMMIT, "writes": "none"},
        "honesty": ("Every figure is drawn from committed code, CAD output, tests, documents and review records. "
                    "Both CAD plates are digital renders of repository geometry at commit 744e8cc, not photographs. "
                    "No tk1 hardware has been ordered, printed, machined, assembled or torqued."),
        "native_latex_visuals": [
            {"label": "fig:fig02_kcsk_wedge_mechanics", "kind": "inline TikZ diagram",
             "source": "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/sections/05_dual_bound_preload_model.tex"},
            {"label": "fig:fig06_mjcf_parity_pipeline", "kind": "inline TikZ diagram",
             "source": "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/sections/08_cad_to_simulation_parity.tex"},
            {"label": "tab:verification_stack", "kind": "booktabs table (converted from matplotlib diagram)",
             "source": "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/sections/06_census_verification.tex"},
        ],
        "design_system": [
            dict(file_rec(DESIGN / "tk_plot_style.py", "house plot style"), version=C.tk.__version__),
            file_rec(DESIGN / "tk_series.sty", "house page geometry"),
            file_rec(DESIGN / "cad_plate_spec.md", "plate specification"),
            file_rec(DESIGN / "visual_rubric.md", "visual rubric and pre-gates"),
        ],
        "frozen_data": frozen,
        "figures": [figs[s] for s in stems],
        "checks": {
            "included_graphics": len(stems),
            "cad_plates": sum(1 for r in figs.values() if r["kind"] == "cad plate"),
            "data_figures": sum(1 for r in figs.values() if r["kind"] == "data figure"),
            "every_target_exists_nonempty": True,
            "widths": widths,
            "pdf_single_page": True,
            "pdf_fonts_embedded_truetype": True,
            "pdf_type3_fonts": 0,
            "pdf_font_families": sorted({f for r in pdf_figs for f in r["pdf"]["font_families"]}),
            "pdf_creator_tk_plot_style": True,
            "pdf_no_jpeg_no_alpha": True,
            "pdf_partial_vector_alpha": sum(r["pdf"]["partial_vector_alpha"] for r in pdf_figs),
            "png_rgb_no_alpha": True,
            "png_dpi": sorted({r["dpi"] for r in figs.values()}),
            "png_white_corners": True,
            "png_matches_inspected": all(r["visual_inspection"]["png_matches_inspected"] for r in figs.values()),
            "path_leaks": 0,
            "native_size_placement": {
                "native": sum(r["placement"]["native_size"] for r in figs.values()),
                "scaled": sum(not r["placement"]["native_size"] for r in figs.values()),
            },
            "sources": tally,
            "source_drift_outside_figures": drift,
        },
        "open_flags": [],
    }

    text = json.dumps(manifest, indent=1, ensure_ascii=False) + "\n"
    hits = text_hits(text)
    if hits:
        raise ManifestError(f"manifest would hold a path: {sorted(set(hits))}")
    OUT.write_text(text, encoding="utf-8")
    back = json.loads(OUT.read_text(encoding="utf-8"))
    assert back["schema"] == "tk-figure-manifest/1" and len(back["figures"]) == len(stems)

    print(f"wrote {C.rel(OUT)} ({OUT.stat().st_size} bytes)")
    print(f"{'stem':30s} {'size in':>12s} {'dpi':>4s} {'png px':>11s} {'placed':>7s} sources")
    for s in stems:
        r = figs[s]
        n_ok = sum(x["check"].startswith("match") for x in r["sources"])
        print(f"{s:30s} {r['size_in'][0]:>5} x {r['size_in'][1]:<5} {r['dpi']:>4d} "
              f"{r['png']['width_px']:>5d}x{r['png']['height_px']:<5d} {r['placement']['placed_width_in']!s:>7} "
              f"{n_ok}/{len(r['sources'])} match")
    print("sources:", tally)
    print("drift outside figures/:", drift or "none")
    print("open flags:", manifest["open_flags"])


if __name__ == "__main__":
    try:
        main()
    except ManifestError as exc:
        raise SystemExit(f"build_manifest: {exc}")
