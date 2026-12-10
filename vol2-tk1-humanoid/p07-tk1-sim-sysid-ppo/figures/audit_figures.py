"""Audit the Paper 07 figures against the house rules and figures/figure_manifest.json. Writes nothing.

For every figure the sections include:
  manifest  every file record (SHA-256, bytes) matches the disk; the figures, their order, floats, widths, options and
            labels match the sections; the anchor commit, pinned artifacts, house style module, rubric and tool
            versions match this environment; and the manifest equals what gen_figures.py writes from the files on disk
  PDF       one page at the house width; no soft mask, transparency group, constant alpha below 1, smooth shading, JPEG
            or JPEG 2000 stream; Creator equal to the tk_plot_style Creator and no dates; only embedded Inter faces,
            none of them Type 3; no fill or stroke colour within half a level of a banned colour; images opaque and
            free of banned pixels; no absolute or temporary path; and no listed word in the text
  PNG       chunks IHDR, pHYs, one tEXt, IDAT and IEND only; 8-bit RGB; 600 dpi; the house width in pixels and the PDF
            page height within one pixel; the one text is Software = the tk_plot_style Creator; no absolute or
            temporary path outside the pixel data; no pixel equal to a banned colour
  sources   no figure script, sidecar, manifest or raw_materials file holds a banned colour code, an absolute or
            temporary path, or a listed word
  hygiene   figures/ and raw_materials/ hold exactly the files the driver lists (no stray file, no __pycache__), and
            the paper holds no JPEG

The banned colours and the word lists (the rubric's A6 physical-existence words, its G4 lexicon and its G4 leakage
terms) are read from the design system's visual_rubric.md at run time, and the path needles are joined from pieces, so
this file passes its own source check.

Run from the paper directory with:
  PYTHONDONTWRITEBYTECODE=1 <venv python> -B figures/audit_figures.py
It prints one line per check and a summary, and exits with status 1 if any check fails.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import importlib.metadata  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import struct  # noqa: E402
import tempfile  # noqa: E402
import zlib  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import gen_figures as G  # noqa: E402

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_CHUNKS = {"IHDR", "pHYs", "tEXt", "IDAT", "IEND"}
PPM = round(C.DPI / 0.0254)  # pixels per metre that a 600 dpi pHYs chunk holds
LEVEL = 0.5 / 255.0  # half of one 8-bit level: closer than this to a banned colour is that colour
COLOUR_OPS = {"rg", "RG", "g", "G", "k", "K", "sc", "SC", "scn", "SCN"}
NUMBER = re.compile(rb"[-+]?(?:\d+\.\d*|\.\d+|\d+)")
TOKEN = re.compile(
    rb"\((?:\\.|[^\\()])*\)"  # literal string (matplotlib escapes every parenthesis inside one)
    rb"|<<|>>|<[0-9A-Fa-f\s]*>|\[|\]"  # dictionary brackets, hex string, array brackets
    rb"|/[^\s/\[\]()<>{}%]*"  # name
    rb"|[-+]?(?:\d+\.\d*|\.\d+|\d+)"  # number
    rb"|%[^\r\n]*"  # comment
    rb"|[^\s/\[\]()<>{}%]+"  # operator
)
SUBSET = re.compile(r"^[A-Z]{6}\+")


class Report:
    def __init__(self) -> None:
        self.total = 0
        self.failed = 0

    def check(self, ok: bool, label: str, detail: str = "") -> bool:
        self.total += 1
        if ok:
            print(f"ok   {label}")
        else:
            self.failed += 1
            print(f"FAIL {label}" + (f": {detail}" if detail else ""))
        return ok


# ---------------------------------------------------------------------------------------------------------------------
# What to look for
# ---------------------------------------------------------------------------------------------------------------------
def rubric_words() -> dict[str, tuple[str, ...]]:
    """The rubric's word lists: A6 physical-existence words, the G4 lexicon and the G4 leakage terms."""
    lines = C.RUBRIC.read_text(encoding="utf-8").splitlines()
    out: dict[str, tuple[str, ...]] = {}
    a6 = [ln for ln in lines if "never describe series hardware" in ln]
    if len(a6) == 1:
        out["A6"] = tuple(re.findall(r'"([^"]+)"', a6[0]))
    lex = [i for i, ln in enumerate(lines) if ln.startswith("**Banned lexicon (G4).**")]
    if len(lex) == 1:
        body = next((ln for ln in lines[lex[0] + 1:] if ln.strip()), "")
        if body.startswith(">"):
            out["G4 lexicon"] = tuple(w.strip().strip('"') for w in body.lstrip("> ").rstrip(".").split(","))
    leak = [ln for ln in lines if ln.startswith("**Leakage terms (G4).**")]
    if len(leak) == 1:
        body = leak[0].split("**", 2)[2].strip().rstrip(".")
        out["G4 leakage"] = tuple(w.strip().strip('"') for w in body.split(","))
    for key, floor in (("A6", 5), ("G4 lexicon", 20), ("G4 leakage", 3)):
        if len(out.get(key, ())) < floor:
            raise SystemExit(f"visual_rubric.md: could not read the {key} word list")
    return out


def word_pattern(words) -> re.Pattern:
    """Case-insensitive whole words; letters and digits continue a word, anything else (space, _, -) ends it."""
    parts = [r"\s+".join(re.escape(t) for t in w.split()) for w in sorted(set(words), key=len, reverse=True)]
    return re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(parts) + r")(?![A-Za-z0-9])", re.IGNORECASE)


def word_hits(text: str, pattern: re.Pattern) -> dict[str, int]:
    hits: dict[str, int] = {}
    for m in pattern.finditer(text.replace("\u2019", "'")):
        key = re.sub(r"\s+", " ", m.group(0).lower())
        hits[key] = hits.get(key, 0) + 1
    return hits


def path_needles(outputs: bool) -> tuple[str, ...]:
    """Fragments of absolute or temporary paths. They are joined from pieces so this file does not hold them; the
    anchor-export prefix is looked for only in outputs, since _common.py names it when it makes the export."""
    home, sep = Path.home(), "/"
    pieces = [sep.join(("",) + parts + ("",)) for parts in
              (("Users",), ("home",), ("var", "folders"), ("private", "var"), ("private", "tmp"), ("tmp",), (".t3",))]
    pieces += [str(home), home.name, str(C.PAPER), str(C.REPO), tempfile.gettempdir(),
               str(Path(tempfile.gettempdir()).resolve())]
    if outputs:
        pieces.append("p07" + "_anchor_")
    return tuple(dict.fromkeys(p for p in pieces if len(p) > 3))


def near_banned(rgb, banned_rgb) -> bool:
    return any(max(abs(c - b / 255.0) for c, b in zip(rgb, colour)) <= LEVEL for colour in banned_rgb)


# ---------------------------------------------------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------------------------------------------------
def file_records(node):
    if isinstance(node, dict):
        if {"file", "sha256", "bytes"} <= node.keys():
            yield node
        for value in node.values():
            yield from file_records(value)
    elif isinstance(node, list):
        for value in node:
            yield from file_records(value)


def check_manifest(rep: Report, refs: dict, tk) -> None:
    rel = C.paper_rel(G.MANIFEST) if G.MANIFEST.exists() else "figures/figure_manifest.json"
    if not rep.check(G.MANIFEST.is_file(), f"{rel}: present"):
        return
    man = json.loads(G.MANIFEST.read_text(encoding="utf-8"))
    records = list(file_records(man))
    bad = []
    for rec in records:
        path = C.PAPER / rec["file"]
        if rec["file"].startswith("/") or not path.resolve().is_relative_to(C.PAPER) or not path.is_file():
            bad.append(f"{rec['file']} is absent or outside the paper")
        elif C.sha256(path) != rec["sha256"] or path.stat().st_size != rec["bytes"]:
            bad.append(f"{rec['file']} differs from its record")
    rep.check(not bad and bool(records), f"{rel}: {len(records)} file records match the disk (SHA-256 and bytes)",
              "; ".join(bad))

    figs = man.get("figures", [])
    stems = [f.get("stem") for f in figs]
    rep.check(stems == [f[0] for f in G.FIGURES] and set(stems) == set(refs),
              f"{rel}: the {len(stems)} figures the sections include, in manuscript order",
              f"manifest {stems}, sections {sorted(refs)}")
    for fig in figs:
        stem, ref = fig.get("stem"), refs.get(fig.get("stem"), {})
        flt = ref.get("float")
        width = G.WIDTH.get(flt)
        want = {"tex": ref.get("tex"), "float": flt, "tex_options": G.TEX_WIDTH.get(flt), "label": f"fig:{stem}",
                "width_in": width}
        got = {k: fig.get(k) for k in want}
        pdf, png = fig.get("pdf", {}), fig.get("png", {})
        px = png.get("px", [0, 0])
        sizes = (pdf.get("file") == f"figures/{stem}.pdf" and png.get("file") == f"figures/{stem}.png"
                 and width is not None and abs(pdf.get("page_pt", [0, 0])[0] - 72.0 * width) < 1e-6
                 and px[0] == round(width * C.DPI) and abs(fig.get("height_in", 0) * C.DPI - px[1]) < 1e-6
                 and abs(pdf.get("page_pt", [0, 0])[1] / 72.0 - px[1] / C.DPI) <= 1.0 / C.DPI)
        rep.check(got == want and ref.get("options") == G.TEX_WIDTH.get(flt) and sizes,
                  f"{rel}: {stem} at {ref.get('tex')} in {flt} [{ref.get('options')}], {width} x "
                  f"{fig.get('height_in', 0):.3f} in", f"recorded {got}, sections {want}, pdf {pdf}, png {png}")

    anchor = man.get("anchor", {})
    rep.check(anchor == {"commit": C.ANCHOR, "pinned_sha256": C.PINNED},
              f"{rel}: anchor {C.ANCHOR_SHORT} and its {len(C.PINNED)} pinned artifacts", f"{anchor}")
    style = man.get("house_style", {})
    module = C.PAPER / style.get("module", "")
    rubric = C.PAPER / style.get("rubric", "")
    style_ok = (module.resolve() == (C.DESIGN / "tk_plot_style.py").resolve() and module.is_file()
                and style.get("sha256") == C.sha256(module) and style.get("creator") == tk.CREATOR
                and rubric.resolve() == C.RUBRIC.resolve() and rubric.is_file()
                and style.get("rubric_sha256") == C.sha256(rubric))
    rep.check(style_ok, f"{rel}: house style module, Creator and rubric match the design system", f"{style}")
    env = {"python": platform.python_version(), **{t: importlib.metadata.version(t) for t in G.TOOLS}}
    rep.check(man.get("environment") == env, f"{rel}: tool versions match this environment",
              f"recorded {man.get('environment')}, here {env}")
    try:
        rebuilt = json.loads(json.dumps(C.finite_or_tag(G.manifest(refs)), allow_nan=False, ensure_ascii=False))
    except SystemExit as exc:
        rep.check(False, f"{rel}: equals a rebuild from the files on disk", str(exc))
    else:
        differ = sorted(k for k in set(rebuilt) | set(man) if rebuilt.get(k) != man.get(k))
        rep.check(not differ, f"{rel}: equals a rebuild from the files on disk", f"keys differ: {differ}")


# ---------------------------------------------------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------------------------------------------------
def colour_ops(stream: bytes):
    """(operator, operands) for every colour-setting operator in a content stream."""
    stack: list = []
    for tok in TOKEN.findall(stream):
        if tok[:1] == b"%":
            continue
        if NUMBER.fullmatch(tok):
            stack.append(float(tok))
        elif tok[:1] in b"/(<>[]":
            stack.append(tok)
        else:
            op = tok.decode("latin-1")
            if op in COLOUR_OPS:
                yield op, list(stack)
            stack.clear()


def as_rgb(op: str, operands: list):
    nums = [v for v in operands if isinstance(v, float)]
    if op in ("rg", "RG", "sc", "SC", "scn", "SCN") and len(nums) == 3:
        return nums
    if op in ("g", "G") and len(nums) == 1:
        return nums * 3
    if op in ("k", "K") and len(nums) == 4:
        c, m, y, k = nums
        return [(1 - c) * (1 - k), (1 - m) * (1 - k), (1 - y) * (1 - k)]
    return None


def check_pdf(rep: Report, stem: str, width: float, creator: str, banned: tuple, banned_rgb: list,
              words: re.Pattern, needles: tuple) -> float | None:
    """Check figures/<stem>.pdf; return its page height in inches (None if it cannot be read)."""
    import numpy as np
    import pymupdf

    rel = f"figures/{stem}.pdf"
    path = C.PAPER / rel
    if not rep.check(path.is_file(), f"{rel}: present"):
        return None
    data = path.read_bytes()
    doc = pymupdf.open(stream=data, filetype="pdf")
    box = doc[0].mediabox if doc.page_count else None
    height = box.height / 72.0 if box is not None else None
    rep.check(doc.page_count == 1 and box is not None and abs(box.width - 72.0 * width) < 1e-3,
              f"{rel}: one page, {box.width:.3f} x {box.height:.3f} pt ({width} in wide)" if box is not None
              else f"{rel}: one page", f"{doc.page_count} pages, box {box}")

    objs = {}
    for x in range(1, doc.xref_length()):
        try:
            objs[x] = doc.xref_object(x, compressed=False)
        except Exception:  # noqa: BLE001 - a free or broken entry has no object to read
            objs[x] = ""
    streams = {x: doc.xref_stream(x) or b"" for x in objs if doc.xref_is_stream(x)}
    alltext = "\n".join(objs.values())

    smask = len(re.findall(r"/SMask\b", alltext)) + len(re.findall(rb"/SMask\b", data))
    group = len(re.findall(r"/S\s*/Transparency\b", alltext))
    alphas = [float(v) for _, v in re.findall(r"/(CA|ca)\s+([-+]?[\d.]+)", alltext)]
    rep.check(smask == 0 and group == 0 and all(a == 1.0 for a in alphas),
              f"{rel}: no /SMask, no transparency group, every /CA and /ca is 1 ({len(alphas)} entries)",
              f"/SMask {smask}, groups {group}, alphas {sorted(set(alphas))}")
    shading = len(re.findall(r"/ShadingType\b", alltext))
    rep.check(shading == 0, f"{rel}: no smooth shading", f"{shading} shading objects (their colours are not read)")
    jpeg = len(re.findall(r"/(?:DCTDecode|JPXDecode)\b", alltext)) + len(re.findall(rb"/(?:DCTDecode|JPXDecode)", data))
    rep.check(jpeg == 0, f"{rel}: no JPEG or JPEG 2000 stream", f"{jpeg} filters")

    meta = doc.metadata or {}
    dates = len(re.findall(r"/(?:CreationDate|ModDate)\b", alltext))
    undated = not meta.get("creationDate") and not meta.get("modDate") and dates == 0
    rep.check(meta.get("creator") == creator and undated,
              f"{rel}: Creator is the tk_plot_style Creator; no creation or modification date",
              f"creator {meta.get('creator')!r}, dates {dates}")

    fonts = doc[0].get_fonts(full=True)
    names = sorted({SUBSET.sub("", f[3]) for f in fonts})
    declared = {SUBSET.sub("", n) for _, n in re.findall(r"/(BaseFont|FontName)\s*/([^\s/\[\]<>()]+)", alltext)}
    type3 = len(re.findall(r"/Subtype\s*/Type3\b", alltext))
    fonts_ok = (bool(fonts) and all(n.startswith("Inter") for n in set(names) | declared)
                and all(f[1] not in ("", "n/a") for f in fonts) and all(f[2] != "Type3" for f in fonts) and type3 == 0)
    rep.check(fonts_ok, f"{rel}: {len(fonts)} fonts, all embedded Inter, none Type 3 ({', '.join(names)})",
              f"fonts {[(f[1], f[2], f[3]) for f in fonts]}, declared {sorted(declared)}, Type 3 {type3}")

    blobs = [data, alltext.encode("utf-8", "replace"), json.dumps(meta).encode("utf-8"), *streams.values()]
    leaks = sorted({n for n in needles for b in blobs if n.encode("utf-8") in b})
    hexes = sorted({h for h in banned for b in blobs[1:3] if h.encode() in b.upper()})
    rep.check(not leaks and not hexes,
              f"{rel}: no absolute or temporary path and no banned colour code in bytes, objects, streams or metadata",
              f"paths {leaks}, colour codes {hexes}")

    content = set()
    for page in doc:
        content.update(page.get_contents())
    content.update(x for x, o in objs.items() if x in streams and (re.search(r"/Subtype\s*/Form\b", o)
                                                                 or re.search(r"/PatternType\s+1\b", o)))
    ops = checked = 0
    near = []
    for x in sorted(content):
        for op, operands in colour_ops(streams.get(x, b"")):
            ops += 1
            rgb = as_rgb(op, operands)
            if rgb is None:
                continue
            checked += 1
            if near_banned(rgb, banned_rgb):
                near.append(f"{op} {rgb} in object {x}")
    rep.check(not near and ops > 0,
              f"{rel}: {ops} colour operators in {len(content)} content streams, none within half a level of a "
              f"banned colour ({checked} read as RGB)", "; ".join(near[:5]) or "no colour operator found")

    images = [x for x, o in objs.items() if re.search(r"/Subtype\s*/Image\b", o)]
    problems = []
    targets = np.array([(r << 16) | (g << 8) | b for r, g, b in banned_rgb], dtype=np.uint32)
    for x in images:
        pix = pymupdf.Pixmap(doc, x)
        if pix.alpha or pix.n not in (1, 3):
            problems.append(f"object {x}: {pix.n} channels, alpha {pix.alpha}")
            continue
        arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.stride)[:, :pix.width * pix.n]
        arr = arr.reshape(pix.height, pix.width, pix.n).astype(np.uint32)
        if pix.n == 1:
            arr = np.repeat(arr, 3, axis=2)
        hits = int(np.isin((arr[..., 0] << 16) | (arr[..., 1] << 8) | arr[..., 2], targets).sum())
        if hits:
            problems.append(f"object {x}: {hits} banned pixels")
    rep.check(not problems, f"{rel}: {len(images)} images, opaque, no banned pixel", "; ".join(problems))

    text = re.sub(r"\s+", " ", " ".join(page.get_text("text") for page in doc)).strip()
    hits = word_hits(text, words)
    hexes = [h for h in banned if h in text.upper()]
    rep.check(bool(text) and not hits and not hexes,
              f"{rel}: text holds no listed word and no banned colour code ({len(text)} characters read)",
              f"words {hits}, colour codes {hexes}" if text else "no text could be read")
    doc.close()
    return height


# ---------------------------------------------------------------------------------------------------------------------
# PNG
# ---------------------------------------------------------------------------------------------------------------------
def png_chunks(data: bytes) -> list[tuple[bytes, bytes]]:
    if data[:8] != PNG_SIGNATURE:
        raise ValueError("no PNG signature")
    chunks, pos = [], 8
    while True:
        if pos + 8 > len(data):
            raise ValueError("ends before IEND")
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body, crc = data[pos + 8:pos + 8 + n], data[pos + 8 + n:pos + 12 + n]
        if len(body) != n or len(crc) != 4 or struct.unpack(">I", crc)[0] != zlib.crc32(kind + body):
            raise ValueError(f"bad {kind!r} chunk at byte {pos}")
        chunks.append((kind, body))
        pos += 12 + n
        if kind == b"IEND":
            break
    if pos != len(data):
        raise ValueError(f"{len(data) - pos} bytes after IEND")
    return chunks


def png_texts(chunks) -> list[tuple[str, str]]:
    out = []
    for kind, body in chunks:
        key, _, rest = body.partition(b"\0")
        if kind == b"tEXt":
            out.append((key.decode("latin-1"), rest.decode("latin-1")))
        elif kind == b"zTXt":
            out.append((key.decode("latin-1"), zlib.decompress(rest[1:]).decode("latin-1")))
        elif kind == b"iTXt":
            flag, rest = rest[0], rest[2:]
            _, _, rest = rest.partition(b"\0")  # language tag
            _, _, text = rest.partition(b"\0")  # translated keyword
            out.append((key.decode("latin-1"), (zlib.decompress(text) if flag else text).decode("utf-8")))
    return out


def check_png(rep: Report, stem: str, width: float, page_height: float | None, creator: str, banned_rgb: list,
              needles: tuple) -> None:
    import numpy as np
    from PIL import Image

    rel = f"figures/{stem}.png"
    path = C.PAPER / rel
    if not rep.check(path.is_file(), f"{rel}: present"):
        return
    data = path.read_bytes()
    try:
        chunks = png_chunks(data)
    except ValueError as exc:
        rep.check(False, f"{rel}: chunk structure", str(exc))
        return
    kinds = [k.decode("latin-1") for k, _ in chunks]
    ihdr = (dict(zip(("width", "height", "depth", "colour", "compression", "filter", "interlace"),
                     struct.unpack(">IIBBBBB", chunks[0][1]))) if kinds[0] == "IHDR" else {})
    rep.check(set(kinds) <= PNG_CHUNKS and kinds.count("IHDR") == 1 and kinds.count("pHYs") == 1
              and ihdr.get("depth") == 8 and ihdr.get("colour") == 2,
              f"{rel}: chunks {', '.join(sorted(set(kinds)))} only; 8-bit RGB (no alpha, no tRNS)",
              f"chunks {kinds[:6]}..., IHDR {ihdr}")
    phys = [struct.unpack(">IIB", b) for k, b in chunks if k == b"pHYs"]
    rep.check(phys == [(PPM, PPM, 1)], f"{rel}: pHYs {PPM} px per metre on both axes ({C.DPI} dpi)", f"{phys}")
    w, h = ihdr.get("width", 0), ihdr.get("height", 0)
    rep.check(w == round(width * C.DPI) and page_height is not None and abs(h - page_height * C.DPI) <= 1.0,
              f"{rel}: {w} x {h} px = {w / C.DPI:.3f} x {h / C.DPI:.3f} in, the PDF page within one pixel",
              f"expected width {round(width * C.DPI)} px, PDF height {page_height} in")
    texts = png_texts(chunks)
    rep.check(texts == [("Software", creator)], f"{rel}: one text, Software = the tk_plot_style Creator", f"{texts}")
    meta = b"".join(b for k, b in chunks if k != b"IDAT") + "\n".join(t for kv in texts for t in kv).encode("utf-8")
    leaks = sorted(n for n in needles if n.encode("utf-8") in meta)
    rep.check(not leaks, f"{rel}: no absolute or temporary path outside the pixel data", f"{leaks}")
    with Image.open(path) as im:
        arr = np.asarray(im.convert("RGB"), dtype=np.uint32)
    targets = np.array([(r << 16) | (g << 8) | b for r, g, b in banned_rgb], dtype=np.uint32)
    hits = int(np.isin((arr[..., 0] << 16) | (arr[..., 1] << 8) | arr[..., 2], targets).sum())
    rep.check(hits == 0, f"{rel}: no pixel equal to a banned colour ({arr.shape[0] * arr.shape[1]} pixels)",
              f"{hits} pixels")


# ---------------------------------------------------------------------------------------------------------------------
# Sources and hygiene
# ---------------------------------------------------------------------------------------------------------------------
def check_sources(rep: Report, banned: tuple, words: re.Pattern) -> None:
    files = sorted(C.FIGURES.glob("*.py")) + sorted(C.FIGURES.glob("*.json")) + sorted(C.RAW.glob("*.json"))
    code, outputs = path_needles(False), path_needles(True)
    hexes, leaks, listed = [], [], []
    for p in files:
        rel = C.paper_rel(p)
        text = p.read_text(encoding="utf-8")
        found = [h for h in banned if h in text.upper()]
        if found:
            hexes.append(f"{rel} {found}")
        found = [n for n in (code if p.suffix == ".py" else outputs) if n in text]
        if found:
            leaks.append(f"{rel} {found}")
        hits = word_hits(text, words)
        if hits:
            listed.append(f"{rel} {hits}")
    scope = f"{len(files)} scripts, sidecars and raw_materials files"
    rep.check(not hexes, f"sources: no banned colour code in {scope}", "; ".join(hexes))
    rep.check(not leaks, f"sources: no absolute or temporary path in {scope}", "; ".join(leaks))
    rep.check(not listed, f"sources: no listed word in {scope}", "; ".join(listed))


def check_hygiene(rep: Report) -> None:
    want_fig = {Path(s).name for s in G.SHARED} | {G.MANIFEST.name}
    want_raw = {Path(r).name for r in G.DUMP[1]}
    reads = set()
    for stem, writes, read in G.FIGURES:
        want_fig |= {f"{stem}.py", f"{stem}.pdf", f"{stem}.png"}
        want_fig |= {Path(w).name for w in writes if w.startswith("figures/")}
        want_raw |= {Path(w).name for w in writes if w.startswith("raw_materials/")}
        reads |= set(read)
    for base, want in ((C.FIGURES, want_fig), (C.RAW, want_raw)):
        have = {p.name for p in base.iterdir()}
        dirs = sorted(p.name for p in base.iterdir() if p.is_dir())
        rel = C.paper_rel(base)
        rep.check(have == want and not dirs, f"{rel}/: exactly the {len(want)} files the driver lists, no directory",
                  f"missing {sorted(want - have)}, extra {sorted(have - want)}, directories {dirs}")
    rep.check(reads <= set(G.DUMP[1]), "raw_materials/: every file a figure reads is written by the walk dump",
              f"{sorted(reads - set(G.DUMP[1]))}")
    jpegs = sorted(C.paper_rel(p) for p in C.PAPER.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg"))
    rep.check(not jpegs, "paper: no JPEG file", f"{jpegs}")


# ---------------------------------------------------------------------------------------------------------------------
def main() -> int:
    rep = Report()
    tk = C.tk()
    banned = C.banned_colours()
    banned_rgb = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in banned]
    lists = rubric_words()
    words = word_pattern([w for ws in lists.values() for w in ws])
    print(f"rubric: {len(banned)} banned colours; " + ", ".join(f"{k} {len(v)} words" for k, v in lists.items()))
    refs = G.references()
    try:
        G.check_references(refs)
        placed = ""
    except SystemExit as exc:
        placed = str(exc)
    rep.check(not placed, f"sections: {len(refs)} figures included, each at its float's width with its fig: label",
              placed)
    check_manifest(rep, refs, tk)
    pdf_needles = path_needles(True)
    for stem, _, _ in G.FIGURES:
        flt = refs.get(stem, {}).get("float", "figure*")
        width = G.WIDTH[flt]
        height = check_pdf(rep, stem, width, tk.CREATOR, banned, banned_rgb, words, pdf_needles)
        check_png(rep, stem, width, height, tk.CREATOR, banned_rgb, pdf_needles)
    check_sources(rep, banned, words)
    check_hygiene(rep)
    print(f"{rep.total} checks, {rep.failed} failures")
    return 1 if rep.failed else 0


if __name__ == "__main__":
    sys.exit(main())
