"""Write figures/figure_manifest.json for the P02 figure suite (Vol. I, P02,
"The Local Patch-Divergence Trap").

Run from this folder (figures/):

    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \\
    NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg \\
    python3 -B -W error::UserWarning _p02_write_manifest.py

What the manifest records, per figure
-------------------------------------
* outputs: the vector PDF and the PNG with their exact size in inches, pixel
  size, dpi, bytes and sha256, plus facts read back from the files (one page,
  embedded TrueType fonts and their names, no Type 3 fonts, no raster images
  inside the PDF, 8-bit RGB PNG on white, ink margins);
* script: the make_<figure>.py that draws it. The generator re-runs every
  script in a child process into a scratch folder: the script's own layout
  audit (labels inside the figure, >= 7 pt, accessible ink, no overlaps) and
  manuscript checks must pass again, and the scratch PDF and PNG must be
  byte-identical to the committed ones;
* manuscript use: section file, figure environment, placement, width,
  label, caption and \\ref lines, cross-checked against sections/manifest.json;
* data provenance: every field of data/p02_figure_data.json the script read
  (logged by wrapping the loaded data), mapped to its ground truth (council
  ledger under the corpus lock with the sha256 of lines 1-594 recomputed, the
  sha256 of each raw post-snapshot ledger row, the hand1 commit trajectory,
  or a manuscript constant), plus every raw LaTeX snippet the script asserted
  verbatim in sections/*.tex;
* printed values: every number, percentage, score triplet, k/n fraction and
  commit SHA in the figure text (tick labels excepted) either occurs verbatim
  in sections/*.tex (files listed) or carries an exact derivation from the
  data; values the figure only draws are asserted absent from its text;
* house style and environment: design-system version and hash, rcParams in
  force, text sizes, inks and fonts actually drawn, contrast and colour-vision
  checks, library versions, and hashes of the embedded font files;
* leaks: zero absolute home paths or account names in scripts, data, outputs
  and the manifest itself;
* visual inspection: date, method and criteria of the full-resolution
  inspection, the sha256 of the files inspected (which must equal the current
  files), and the defects found and fixed on the way.

Any failed check raises and no manifest is written. The manifest holds no
timestamps, scratch names or absolute paths, so re-running the generator on
the same inputs reproduces it byte for byte. All paths are repository-relative.
"""

import sys

sys.dont_write_bytecode = True

import ast  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import runpy  # noqa: E402
import shutil  # noqa: E402
import struct  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import zlib  # noqa: E402
from collections import Counter, OrderedDict  # noqa: E402
from concurrent.futures import ThreadPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

os.environ.setdefault("MPLBACKEND", "Agg")

HERE = Path(__file__).resolve().parent
PAPER_DIR = HERE.parent
SECTIONS_DIR = PAPER_DIR / "sections"
DESIGN_FILE = PAPER_DIR.parent.parent / "_design_system" / "tk_plot_style.py"
DATA_JSON = HERE / "data" / "p02_figure_data.json"
MANIFEST = HERE / "figure_manifest.json"
GENERATOR = Path(__file__).name

RUN_FLAG = "--instrumented-run"
RUN_TAG = "P02_MANIFEST_RUN "
# The only stderr lines a figure run may print.  The fontTools logger emits
# them when matplotlib subsets its bundled Computer Modern fonts (whose 'head'
# table timestamps are zero) for PDF embedding; only figures that typeset
# \mathcal (cmsy10) trigger them.  They are log notices, not Python warnings,
# and they do not change any output byte.
KNOWN_STDERR = ("'created' timestamp seems very low; regarding as unix timestamp",
                "'modified' timestamp seems very low; regarding as unix timestamp")
KNOWN_STDERR_NOTE = ("fontTools log notice while subsetting matplotlib's bundled Computer "
                     "Modern font for the \\mathcal glyphs (its head-table created/modified "
                     "timestamps are 0); not a Python warning; output bytes unaffected")
PYTHON_DISPLAY = "python3 -B"
PAPER_REL = "vol1-multi-agent/p02-patch-divergence-trap"
DESIGN_REL = "../../_design_system/tk_plot_style.py"      # relative to the paper folder
RUN_ENV = OrderedDict([("OMP_NUM_THREADS", "1"), ("OPENBLAS_NUM_THREADS", "1"),
                       ("VECLIB_MAXIMUM_THREADS", "1"), ("NUMEXPR_NUM_THREADS", "1"),
                       ("MPLBACKEND", "Agg")])

# (stem, section file that places it, design-system dpi constant, width attr, fig number)
# Figure 2 (fig:trust_hierarchy_mechanism) is rendered via native inline TikZ in 03_formal_theory.tex.
FIGURES = (
    ("fig_hero_divergence_and_collapse", "01_introduction.tex", "HERO_DPI", "WIDE_WIDTH_IN", 1),
    ("fig_corpus_nonmonotonic_landscape", "04_corpus_dynamics.tex", "MIN_DPI", "WIDE_WIDTH_IN", 3),
    ("fig_hand1_r25_r32_anatomy", "05_episode1_hand1.tex", "MIN_DPI", "WIDE_WIDTH_IN", 4),
    ("fig_cross_episode_phase_portrait", "06_episode2_and_episode3.tex", "MIN_DPI", "TEXT_WIDTH_IN", 5),
)
STEMS = tuple(f[0] for f in FIGURES)
HERO, CORPUS, ANATOMY, PHASE = STEMS

# ---------------------------------------------------------------------------
# Visual inspection record
# ---------------------------------------------------------------------------
INSPECTION_DATE = "2026-12-09"
# sha256 of the PNG and PDF that were inspected (PNG, PDF). The generator
# fails if the current files differ: any re-render must be re-inspected.
INSPECTED_SHA256 = OrderedDict([
    (HERO, ("8c36c74878a68b2122d4757a3045886ba74052097ab1582116dc40ad1b1a7267",
            "d69e48fa8f329613a7213bedf87b8968e37ba5b008a52e8ae03abd479d8d5920")),
    (CORPUS, ("a10e18fd24443171d9d699265a560d3318a477f2ef7e4d57e518cd15f69789b2",
              "e83592f1e567615fea9398cdc5dc7904084e23ba80965eba4970d388b7d3b441")),
    (ANATOMY, ("b789b449890a08bf63c4da6a332745d1e7a399846b0d0bf640ae5a4949391a69",
               "77384f4b5608fe255dcdc6b6b7a578e1d81dafe1b19c741a452d44e50489df5b")),
    (PHASE, ("e0dd023e06669c513c1f730bba3e303867256242286a623ae39602ab2d4ed294",
             "1d7483fa4e8fbb083fdc1ef79b0f3a71c0b567e50e5f9d5ea90751531fe28aac")),
])
INSPECTION_METHOD = (
    "Each final PNG was opened at full resolution with the agent's image reader "
    "(read_file) and checked against the criteria below; during layout every draft "
    "was rendered and read the same way, with full-resolution inspection of dense "
    "regions. The PDF comes from the same drawn figure and the same save call; its "
    "page size, embedded fonts, zero /SMask opacity, and absence of raster content "
    "are read back from the file itself (outputs.pdf), and the script's label audit "
    "runs on the drawn text before either file is written.")
INSPECTION_CRITERIA = (
    "exact native width (6.50 in wide tier for Figs. 1, 3, 4; 4.60 in text tier for Fig. 5; Fig. 1 exact 2:1 aspect 6.50 x 3.25 in), no rescaling, nothing clipped",
    "no overlapping labels, leaders or markers; every label legible at print size",
    "pure Inter TrueType throughout (zero STIXGeneral/Cmsy10 fallback), 8 pt labels and 7 pt ticks/annotations (7 pt floor)",
    "zero PDF /SMask objects and zero non-opaque alpha (all tints mixed cleanly with white)",
    "text only in the accessible inks (ink, slatedeep, slate, cobalt, amberdeep)",
    "direct labels sit next to the element they name; no boxed legends",
    "each series keeps hue + dash + marker, so it survives greyscale and CVD",
    "clear panel hierarchy: bold panel letters, ink titles, aligned panels",
    "white background, muted dashed grid, 0.6 pt axes without top/right spines",
    "hardware-honesty consolidated in monograph tkhonesty box; no redundant plot footers",
    "every printed number, triplet and SHA matches the manuscript or its data",
)
ISSUES = OrderedDict([
    ("common", (
        "Replaced all translucent alpha fills with pre-blended opaque RGB tints (mix() helper) to guarantee zero PDF /SMask transparency groups.",
        "Replaced matplotlib mathtext strings with pure Unicode Inter glyphs so embedded PDF fonts are 100% Inter TrueType with zero STIXGeneral/Cmsy10 fallbacks and zero sub-7 pt subscripts.",
        "Removed repeated per-figure hardware-honesty footers; pre-fabrication disclosure is consolidated in the unedited tkhonesty callout box before Section 1.",
        "Matched integer grouping to siunitx v3 (thin spaces for 5+ digits, ungrouped 4-digit numbers).",
        "Dropped local font folder paths from figure_manifest.json to guarantee zero home-directory or workstation path leaks.",
    )),
    (HERO, (
        "Resized hero figure to exact 2:1 aspect (6.50 x 3.25 in, 3900 x 1950 px at 600 dpi) and moved the commits 56->68 g = 3.11x callout strictly inside panel (a) >= 8.7 pt clear of the y-axis spine with zero curve or spine overlap (closes D001).",
        "Widened panel (a) x-axis to keep the R32 post-snapshot tinted label box strictly inside the post band (closes m021), positioned the base label cleanly below the flat curve, cleared strip labels in panel (b), and applied thin-space percent formatting (m017).",
        "Kept incomplete Opus R12 stub labeled 7/7/? per the 19:40 EST freeze with explicit completion note in caption and text.",
    )),
    (CORPUS, (
        "Matched Table 2 floor notation in panel (c) using pure Inter subscripts with crisp vector underbars (zero STIXGeneral fallback), spaced 'n = ...' labels, and thin-space percent formatting across all panels (closes m017).",
        "Dropped placeholder '(bin)' from 'progress quintile' (closes m018), replaced the 2-series bottom key with direct in-plot labels and leaders (closes m014), increased paired interval separation to 5.07 pt (closes m022), and enlarged the dog1 candidate box padding.",
    )),
    (ANATOMY, (
        "Increased panel (b) audit-test bar heights from 17 pt to 22.8-32.0 pt (closes m020), widened score-strip bottom margin so the Opus 3 annotation clears the spine cleanly, and applied thin-space percent formatting (m017).",
        "Replaced mathtext class headers with pure Inter Unicode, enlarged class-header boxes for crisp descender clearance, switched all chips and headers to sharp house corners, and unified the OPUS-R31-4 dagger caveat with Table 4.",
    )),
    (PHASE, (
        "Expanded panel (a) band height (0.36 in/unit) and re-offset episode tracks so every label and slim knockout clears all data markers (>= 2.2 pt) and the dashed y = 8.5 ceiling rule (>= 2.1 pt), leaving the R12 square, R28-R32 markers, and ceiling rule 100% unbroken with a clear arrowhead gap at R32 (closes D002).",
        "Removed the chart-title-like top banner and replaced it with a direct in-plot Ep. 3 R21->R22 annotation (closes m015), unified both panel y-labels to 'council floor (0-10)' (closes m019), and documented in-band offsets and y = 8.5 ceiling position in the caption (closes m016).",
    )),
])

ERRORS = []


def check(cond, msg):
    if not cond:
        ERRORS.append(msg)
    return bool(cond)


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def jsonable(x):
    if isinstance(x, dict):
        return OrderedDict((str(k), jsonable(v)) for k, v in x.items())
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if x is None or isinstance(x, (str, bool)):
        return x
    if isinstance(x, int):
        return int(x)
    if isinstance(x, float):
        return float(x)
    try:
        import numpy as np
        if isinstance(x, np.generic):
            return x.item()
    except ImportError:
        pass
    return str(x)


def rel(path):
    """Path relative to the paper folder (forward slashes)."""
    return Path(os.path.relpath(str(path), str(PAPER_DIR))).as_posix()


# ---------------------------------------------------------------------------
# Child mode: run one figure script with the shared module instrumented
# ---------------------------------------------------------------------------
def child_main(script, outdir):
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import _p02_common as c
    from matplotlib.colors import to_hex

    log = set()
    rec = {"script": script, "source": [], "snippets": [], "texts": [], "honesty": [],
           "finalize": [], "drawn_calls": 0}
    state = {"in_finalize": False}

    def join(path, key):
        return "%s.%s" % (path, key) if path else str(key)

    class TDict(dict):
        def __getitem__(self, k):
            log.add(join(self._p, k))
            return dict.__getitem__(self, k)

        def get(self, k, default=None):
            if dict.__contains__(self, k):
                return self[k]
            log.add(join(self._p, k))
            return default

        def items(self):
            return [(k, self[k]) for k in dict.keys(self)]

        def values(self):
            return [self[k] for k in dict.keys(self)]

        def pop(self, k, *default):
            log.add(join(self._p, k))
            return dict.pop(self, k, *default)

    class TList(list):
        def _hit(self):
            log.add(self._p + "[]")

        def __getitem__(self, i):
            self._hit()
            return list.__getitem__(self, i)

        def __iter__(self):
            self._hit()
            return list.__iter__(self)

        def __reversed__(self):
            self._hit()
            return list.__reversed__(self)

        def __contains__(self, v):
            self._hit()
            return list.__contains__(self, v)

        def index(self, *a):
            self._hit()
            return list.index(self, *a)

        def count(self, v):
            self._hit()
            return list.count(self, v)

    def wrap(obj, path):
        if isinstance(obj, dict):
            t = TDict((k, wrap(v, join(path, k))) for k, v in obj.items())
            t._p = path
            return t
        if isinstance(obj, list):
            t = TList(wrap(v, path + "[]") for v in obj)
            t._p = path
            return t
        return obj

    orig_load, orig_ait = c.load_data, c.assert_in_tex
    orig_drawn, orig_note, orig_fin = c._drawn_texts, c.honesty_note, c.finalize

    def load_data():
        data = orig_load()
        rec["source"].append(dict.get(data, "_source"))
        return wrap(data, "")

    def assert_in_tex(section, *needles):
        n = orig_ait(section, *needles)
        for s in needles:
            rec["snippets"].append([section, " ".join(s.split())])
        return n

    def describe(fig, pairs):
        roles = {}
        for ax in fig.axes:
            for axis in (ax.xaxis, ax.yaxis):
                for attr in ("majorTicks", "minorTicks"):
                    for tick in vars(axis).get(attr, []):      # never builds lazy ticks
                        roles[id(tick.label1)] = "tick"
                        roles[id(tick.label2)] = "tick"
                roles[id(axis.label)] = "axis label"
                roles[id(axis.offsetText)] = "offset"
            for attr in ("title", "_left_title", "_right_title"):
                t = getattr(ax, attr, None)
                if t is not None:
                    roles[id(t)] = "title"
        W, H = fig.bbox.width, fig.bbox.height
        out = []
        for t, bb in pairs:
            s = t.get_text()
            try:
                ismath = t._preprocess_math(s)[1] is True
            except Exception:
                ismath = None
            out.append(OrderedDict([
                ("text", s), ("role", roles.get(id(t), "label")),
                ("size_pt", round(float(t.get_fontsize()), 2)),
                ("colour", to_hex(t.get_color()).upper()),
                ("font", t.get_fontname()), ("weight", str(t.get_fontweight())),
                ("style", t.get_fontstyle()), ("math", ismath),
                ("edge_gap_in", round(min(bb.x0, bb.y0, W - bb.x1, H - bb.y1) / fig.dpi, 3)),
            ]))
        return out

    def _drawn_texts(fig):
        pairs = orig_drawn(fig)
        if state["in_finalize"]:
            rec["drawn_calls"] += 1
            rec["texts"] = describe(fig, pairs)
        return pairs

    def honesty_note(*a, **k):
        t = orig_note(*a, **k)
        rec["honesty"].append([t.get_text(), to_hex(t.get_color()).upper(),
                               float(t.get_fontsize())])
        return t

    def finalize(fig, stem, *a, **k):
        state["in_finalize"] = True
        try:
            paths = orig_fin(fig, stem, *a, **k)
        finally:
            state["in_finalize"] = False
        rec["finalize"].append(stem)
        return paths

    c.load_data, c.assert_in_tex = load_data, assert_in_tex
    c._drawn_texts, c.honesty_note, c.finalize = _drawn_texts, honesty_note, finalize
    c.HERE = HERE / outdir            # finalize() writes to the scratch folder

    # log the exact font files the PDF backend subsets into the PDF
    from matplotlib.backends import backend_pdf
    orig_embed = backend_pdf.PdfFile.embedTTF
    rec["pdf_font_files"] = []

    def embedTTF(self, filename, subset_index, charmap):
        rec["pdf_font_files"].append([str(filename), int(subset_index), len(charmap)])
        return orig_embed(self, filename, subset_index, charmap)

    backend_pdf.PdfFile.embedTTF = embedTTF
    sys.argv = [script]
    runpy.run_path(str(HERE / script), run_name="__main__")
    rec["reads"] = sorted(log)
    sys.stdout.write(RUN_TAG + json.dumps(rec, sort_keys=True) + "\n")
    sys.stdout.flush()


# ---------------------------------------------------------------------------
# Parent: re-run each figure script and compare
# ---------------------------------------------------------------------------
FIN_RE = re.compile(r"^(\S+): (\d+) labels audited, (\d+) manuscript snippets verified, "
                    r"([\d.]+) x ([\d.]+) in, (\d+) dpi -> (.+)$")
EXTRA_RE = re.compile(r"^manuscript snippets verified: (\d+)")


def run_child(stem, tmp):
    script = "make_%s.py" % stem
    env = {k: v for k, v in os.environ.items() if k != "P02_DRAFT_DIR"}
    env.update(RUN_ENV)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run([sys.executable, "-W", "error::UserWarning", GENERATOR, RUN_FLAG,
                           script, tmp.name], cwd=str(HERE), env=env,
                          capture_output=True, text=True)
    out = {"stem": stem, "script": script, "returncode": proc.returncode,
           "stderr": proc.stderr, "rec": None, "fin": None, "extra": []}
    other = []
    for line in proc.stdout.splitlines():
        if line.startswith(RUN_TAG):
            out["rec"] = json.loads(line[len(RUN_TAG):])
            continue
        m = FIN_RE.match(line)
        if m:
            out["fin"] = m.groups()
            out["fin_line"] = line
            continue
        m = EXTRA_RE.match(line)
        if m:
            out["extra"].append(int(m.group(1)))
            out["extra_line"] = line
        other.append(line)
    out["other_stdout"] = other
    same = {}
    for ext in ("pdf", "png"):
        a, b = tmp / ("%s.%s" % (stem, ext)), HERE / ("%s.%s" % (stem, ext))
        same[ext] = a.is_file() and b.is_file() and a.read_bytes() == b.read_bytes()
    out["byte_identical"] = same
    return out


# ---------------------------------------------------------------------------
# File facts
# ---------------------------------------------------------------------------
def pdf_literal(b, key):
    m = re.search(rb"/" + key + rb"\s*\(", b)
    if not m:
        return None
    i, depth, out = m.end(), 1, bytearray()
    esc = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f",
           b"(": b"(", b")": b")", b"\\": b"\\"}
    while i < len(b):
        ch = b[i]
        if ch == 0x5C:
            nxt = b[i + 1:i + 2]
            if nxt in esc:
                out += esc[nxt]
                i += 2
                continue
            if nxt.isdigit():
                j = k = i + 1
                while k < len(b) and k < j + 3 and 48 <= b[k] <= 55:
                    k += 1
                out.append(int(b[j:k], 8) & 0xFF)
                i = k
                continue
            i += 1
            continue
        if ch == 0x28:
            depth += 1
        elif ch == 0x29:
            depth -= 1
            if depth == 0:
                break
        out.append(ch)
        i += 1
    raw = bytes(out)
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be")
    return raw.decode("latin-1")


def pdf_streams(b):
    """Inflated contents of every Flate stream in the file."""
    blobs = []
    for m in re.finditer(rb"stream\r?\n", b):
        if b[max(0, m.start() - 3):m.start()] == b"end":
            continue
        try:
            blobs.append(zlib.decompressobj().decompress(b[m.end():]))
        except zlib.error:
            pass
    return blobs


def pdf_facts(path):
    b = path.read_bytes()
    m = re.match(rb"%PDF-(\d\.\d)", b)
    boxes = re.findall(rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", b)
    pages = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", b))
    subtypes = Counter(x.decode("latin-1") for x in re.findall(rb"/Subtype\s*/([A-Za-z0-9]+)", b))
    names = sorted(set(re.sub(r"^[A-Z]{6}\+", "", x.decode("latin-1"))
                       for x in re.findall(rb"/FontName\s*/([^\s/\[\]<>()]+)", b)))
    n_desc = len(re.findall(rb"/Type\s*/FontDescriptor\b", b))
    ff = {k: len(re.findall(rb"/" + k.encode() + rb"(?![0-9A-Za-z])", b))
          for k in ("FontFile", "FontFile2", "FontFile3")}
    streams = pdf_streams(b)
    facts = OrderedDict()
    facts["path"] = rel(path)
    facts["bytes"] = len(b)
    facts["sha256"] = sha256(b)
    facts["pdf_version"] = m.group(1).decode() if m else None
    facts["pages"] = pages
    if len(boxes) == 1:
        x0, y0, x1, y1 = (float(v) for v in boxes[0])
        facts["mediabox_pt"] = [x0, y0, x1, y1]
        facts["size_in"] = [round((x1 - x0) / 72.0, 4), round((y1 - y0) / 72.0, 4)]
    else:
        facts["mediabox_pt"] = None
        facts["size_in"] = None
    facts["object_subtypes"] = OrderedDict(sorted(subtypes.items()))
    facts["embedded_fonts"] = names
    facts["font_descriptors"] = n_desc
    facts["font_programs"] = OrderedDict(sorted(ff.items()))
    facts["flate_streams_inflated"] = len(streams)
    facts["creator"] = pdf_literal(b, b"Creator")
    facts["producer"] = pdf_literal(b, b"Producer")
    facts["creation_or_mod_date"] = bool(re.search(rb"/(?:CreationDate|ModDate)\b", b))
    facts["smask_objects"] = len(re.findall(rb"/SMask\b", b))
    low_alpha = sum(1 for m in re.finditer(rb"/(?:ca|CA)\s+([0-9.]+)", b)
                    if 0.0 < float(m.group(1)) < 0.999)
    facts["translucent_alpha_ops"] = low_alpha
    fallback_fonts = [n for n in names if not n.startswith("Inter")]
    facts["non_inter_fonts"] = fallback_fonts
    ok = (pages == 1 and len(boxes) == 1 and subtypes.get("Type3", 0) == 0
          and subtypes.get("Image", 0) == 0 and ff["FontFile2"] == n_desc and n_desc > 0
          and ff["FontFile"] == 0 and ff["FontFile3"] == 0
          and not facts["creation_or_mod_date"]
          and facts["smask_objects"] == 0 and low_alpha == 0 and not fallback_fonts)
    facts["checks"] = ("one page, one MediaBox; every font embedded as Inter TrueType "
                       "(FontFile2 per FontDescriptor); no Type 3 or fallback fonts; "
                       "no raster images; zero /SMask or translucent alpha (0<a<1); no creation/mod date")
    facts["checks_passed"] = ok
    check(ok, "%s: PDF structure check failed: %s" % (path.name, json.dumps(jsonable(facts))))
    return facts, b, streams


def png_facts(path):
    from PIL import Image
    import numpy as np
    b = path.read_bytes()
    check(b[:8] == b"\x89PNG\r\n\x1a\n", "%s: not a PNG" % path.name)
    i, chunks, text, ihdr, phys = 8, [], OrderedDict(), None, None
    while i + 8 <= len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]
        typ = b[i + 4:i + 8].decode("latin-1")
        body = b[i + 8:i + 8 + n]
        chunks.append(typ)
        if typ == "IHDR":
            ihdr = struct.unpack(">IIBBBBB", body)
        elif typ == "pHYs":
            phys = struct.unpack(">IIB", body)
        elif typ == "tEXt":
            k, v = body.split(b"\0", 1)
            text[k.decode("latin-1")] = v.decode("latin-1")
        i += 12 + n
        if typ == "IEND":
            break
    w, h, depth, ctype = ihdr[0], ihdr[1], ihdr[2], ihdr[3]
    dpi = (round(phys[0] * 0.0254), round(phys[1] * 0.0254)) if phys and phys[2] == 1 else None
    with Image.open(path) as im:
        mode = im.mode
        a = np.asarray(im.convert("RGB"))
    white = np.all(a == 255, axis=2)
    border = np.concatenate([white[0, :], white[-1, :], white[:, 0], white[:, -1]])
    rows = np.where(~white.all(axis=1))[0]
    cols = np.where(~white.all(axis=0))[0]
    facts = OrderedDict()
    facts["path"] = rel(path)
    facts["bytes"] = len(b)
    facts["sha256"] = sha256(b)
    facts["pixels"] = [int(w), int(h)]
    facts["dpi"] = list(dpi) if dpi else None
    facts["bit_depth"] = int(depth)
    facts["colour_type"] = int(ctype)
    facts["mode"] = mode
    facts["chunks"] = sorted(set(chunks), key=chunks.index)
    facts["text_chunks"] = text
    facts["corner_pixels_white"] = bool(white[0, 0] and white[0, -1] and white[-1, 0]
                                        and white[-1, -1])
    facts["non_white_border_pixels"] = int((~border).sum())
    if len(rows) and len(cols):
        m_px = OrderedDict([("left", int(cols[0])), ("right", int(w - 1 - cols[-1])),
                            ("top", int(rows[0])), ("bottom", int(h - 1 - rows[-1]))])
    else:
        m_px = None
    facts["ink_margins_px"] = m_px
    if m_px and dpi:
        facts["ink_margins_in"] = OrderedDict((k, round(v / float(dpi[0]), 3))
                                              for k, v in m_px.items())
    facts["white_pixel_fraction"] = round(float(white.mean()), 4)
    ok = (ctype == 2 and depth == 8 and mode == "RGB" and dpi is not None
          and dpi[0] == dpi[1] and facts["corner_pixels_white"]
          and facts["non_white_border_pixels"] == 0)
    facts["checks"] = "8-bit RGB (colour type 2), square pHYs dpi, white corners and border"
    facts["checks_passed"] = ok
    check(ok, "%s: PNG check failed: %s" % (path.name, json.dumps(jsonable(facts))))
    return facts, b


# ---------------------------------------------------------------------------
# Manuscript: figure environments and references
# ---------------------------------------------------------------------------
BEGIN_RE = re.compile(r"\\begin\{(figure\*?)\}(?:\[([^\]]*)\])?")
END_RE = re.compile(r"\\end\{(figure\*?)\}")
INC_RE = re.compile(r"\\(?:includegraphics(?:\[([^\]]*)\])?|tkwidegraphic)\{([^}]*)\}")
LABEL_RE = re.compile(r"\\label\{([^}]*)\}")
CAPTION_RE = re.compile(r"\\caption\b")
REF_RE = re.compile(r"\\(?:ref|cref|Cref|autoref|pageref|vref|nameref)\*?\{([^}]*)\}")
COMMENT_RE = re.compile(r"(?<!\\)%.*$")


def tex_files():
    return sorted(SECTIONS_DIR.glob("*.tex"))


def scan_tex():
    envs, refs = [], OrderedDict()
    for p in tex_files():
        cur = None
        for i, raw in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
            ln = COMMENT_RE.sub("", raw)
            for m in REF_RE.finditer(ln):
                for lab in m.group(1).split(","):
                    refs.setdefault(lab.strip(), []).append((p.name, i))
            mb = BEGIN_RE.search(ln)
            if mb:
                cur = OrderedDict([("section_file", p.name), ("environment", mb.group(1)),
                                   ("placement", mb.group(2)), ("begin_line", i),
                                   ("includegraphics", []), ("labels", []),
                                   ("caption_lines", [])])
            if cur is not None:
                for m in INC_RE.finditer(ln):
                    cmd = "tkwidegraphic" if "\\tkwidegraphic" in m.group(0) else "includegraphics"
                    cur["includegraphics"].append((cmd, m.group(1), m.group(2), i))
                for m in LABEL_RE.finditer(ln):
                    cur["labels"].append((m.group(1), i))
                if CAPTION_RE.search(ln):
                    cur["caption_lines"].append(i)
                if END_RE.search(ln):
                    cur["end_line"] = i
                    envs.append(cur)
                    cur = None
    return envs, refs


def manuscript_usage(stem, section, width_attr, envs, refs, paper_manifest):
    label = "fig:" + stem[4:]
    target = "figures/%s.pdf" % stem
    hits = [e for e in envs
            if any(t in (target, target[:-4]) for _, _, t, _ in e["includegraphics"])]
    out = OrderedDict()
    if not check(len(hits) == 1, "%s: expected one figure environment, found %d"
                 % (stem, len(hits))):
        return out
    e = hits[0]
    cmd, opts, tgt, inc_line = e["includegraphics"][0]
    labels = [lab for lab, _ in e["labels"]]
    sites = ["%s:%d" % (f, ln) for f, ln in refs.get(label, [])
             if not (f == e["section_file"] and e["begin_line"] <= ln <= e["end_line"])]
    out["section_file"] = "sections/" + e["section_file"]
    out["environment"] = e["environment"]
    out["placement"] = e["placement"]
    out["includegraphics"] = ("\\tkwidegraphic{%s}" % tgt if cmd == "tkwidegraphic"
                              else "\\includegraphics[%s]{%s}" % (opts, tgt))
    out["label"] = labels[0] if labels else None
    out["lines"] = OrderedDict([
        ("begin", e["begin_line"]), ("includegraphics", inc_line),
        ("caption", e["caption_lines"][0] if e["caption_lines"] else None),
        ("label", e["labels"][0][1] if e["labels"] else None), ("end", e["end_line"])])
    out["referenced_at"] = sites
    if width_attr == "WIDE_WIDTH_IN":
        inc_ok = (cmd == "tkwidegraphic" and tgt == target)
    else:
        inc_ok = (cmd == "includegraphics"
                  and re.sub(r"\s+", "", opts or "") in ("width=\\linewidth", "width=\\textwidth")
                  and tgt == target)
    ok = (e["section_file"] == section and e["environment"] == "figure"
          and e["placement"] == "tbp" and len(e["includegraphics"]) == 1
          and inc_ok and labels == [label] and len(e["caption_lines"]) == 1 and len(sites) >= 1)
    check(ok, "%s: manuscript usage check failed: %s" % (stem, json.dumps(out)))
    entry = [f for f in paper_manifest.get("figures", []) if f.get("figure_id") == stem]
    sec = [s for s in paper_manifest.get("sections", []) if s.get("file") == section]
    pm_ok = (len(entry) == 1 and entry[0].get("label") == label
             and entry[0].get("file") == target and entry[0].get("section_file") == section
             and len(sec) == 1 and label in (sec[0].get("figures_defined") or []))
    check(pm_ok, "%s: sections/manifest.json disagrees with the section files" % stem)
    out["sections_manifest_entry_matches"] = pm_ok
    out["checks"] = ("one figure [tbp] environment in the expected section file, "
                     "native-width inclusion (\\tkwidegraphic or width=\\linewidth), "
                     "target figures/<stem>.pdf, label fig:<name>, one caption, "
                     "referenced at least once outside the environment")
    out["checks_passed"] = ok
    return out


# ---------------------------------------------------------------------------
# Printed-value audit
# ---------------------------------------------------------------------------
NUM_RE = re.compile(r"(?<![0-9A-Za-z_])(?<!\d\.)(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
                    r"(?![0-9_]|\.\d|,\d{3})")
FRAC_RE = re.compile(r"(?<![0-9A-Za-z_/.])(?:\d+|\?)(?:/(?:\d+|\?)){1,2}(?![0-9A-Za-z_/])")
SHA_RE = re.compile(r"(?<![0-9A-Za-z_])(?=[0-9a-f]{0,7}\d)(?=[0-9a-f]{0,7}[a-f])"
                    r"[0-9a-f]{7,8}(?![0-9A-Za-z_])")
PCT_AFTER_RE = re.compile("[ \u2009\u202f\u00a0]?%")
NUMPAT = r"[-+\u2212]?\d[\d,]*(?:\.\d+)?"


def norm_label(s):
    s = s.replace("{,}", ",").replace("\\%", "%").replace("$", "")
    s = re.sub(r"[\u2009\u202f\u00a0]%", "%", s)
    s = re.sub(r"(\d)[\u2009\u202f](\d{3})(?!\d)", r"\1,\2", s)
    return re.sub(r"\\[A-Za-z]+", " ", s)


def norm_tex(text):
    s = "\n".join(COMMENT_RE.sub("", ln) for ln in text.split("\n"))
    s = s.replace("{,}", ",")
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r"(\d)\\,(\d{3})(?!\d)", r"\1,\2", s)
    s = re.sub(r"\\num\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\(?:SI|tkqty)\{([^}]*)\}\{\\percent\}", r"\1%", s)
    s = re.sub(r"\\(?:SI|tkqty)\{([^}]*)\}\{[^}]*\}", r"\1 ", s)
    s = re.sub(r"\]\s*(?:\\,|~)?\\%", "]%", s)
    s = re.sub(r"\[\s*(" + NUMPAT + r")\s*,\s*(" + NUMPAT + r")\s*\]%", r"[\1%, \2%]", s)
    s = re.sub(r"(\d)\s*(?:\\,|~)?\\%", r"\1%", s)
    s = s.replace("$", "")
    return re.sub(r"\\[A-Za-z]+", " ", s)


def tokens(s):
    """[(kind, token)] for one normalised string: sha, frac, pct, num."""
    out, spans = [], []

    def free(span):
        return all(span[1] <= a or span[0] >= b for a, b in spans)

    for m in SHA_RE.finditer(s):
        out.append(("sha", m.group(0)))
        spans.append(m.span())
    for m in FRAC_RE.finditer(s):
        if free(m.span()):
            out.append(("frac", m.group(0)))
            spans.append(m.span())
    for m in NUM_RE.finditer(s):
        if not free(m.span()):
            continue
        canon = m.group(0).replace(",", "")
        if PCT_AFTER_RE.match(s, m.end()):
            out.append(("pct", canon + "%"))
        else:
            out.append(("num", canon))
    return out


def tex_index():
    idx = OrderedDict()
    for p in tex_files():
        s = norm_tex(p.read_text(encoding="utf-8"))
        d = {"num": set(), "pct": set(), "frac": set(), "sha": set()}
        for kind, tok in tokens(s):
            d[kind].add(tok)
            if kind == "pct":
                d["num"].add(tok[:-1])
        # numbers inside fractions also count as stated numbers
        for m in FRAC_RE.finditer(s):
            d["num"].update(x for x in m.group(0).split("/") if x != "?")
        idx[p.name] = d
    return idx


def stated_files(texidx, kind, tok):
    if kind == "sha":
        return [f for f, d in texidx.items()
                if any(x.startswith(tok) or tok.startswith(x) for x in d["sha"])]
    return [f for f, d in texidx.items() if tok in d[kind]]


def derivations(c, data, segments, texidx):
    """Exact derivations (from the figure data) for printed values that the
    manuscript does not state verbatim, plus required and forbidden strings."""
    T, C, E = data["tex"], data["corpus"], data["episodes"]
    explain = OrderedDict((s, OrderedDict()) for s in STEMS)
    required = OrderedDict((s, []) for s in STEMS)
    forbidden = OrderedDict((s, []) for s in STEMS)
    fi = c.fmt_int

    def add(table, tok, why):
        cur = table.get(tok)
        if cur is None:
            table[tok] = why
        elif why not in cur.split("; "):
            table[tok] = cur + "; " + why

    def where(*toks):
        files = [f for f, d in texidx.items() if all(t in d["num"] for t in toks)]
        return ", ".join(files) if files else "not stated"

    # Episode 1 cumulative growth (app + audit-test lines) relative to R25.
    t3 = OrderedDict((r[0], r) for r in T["table3"])
    rounds = ["R%d" % k for k in range(25, 33)]
    check(all(r in t3 for r in rounds), "Table 3 rows R25-R32 missing")

    def tot(r):
        return t3[r][3] + t3[r][5]

    cum = [tot(r) - tot("R25") for r in rounds]
    r25, r31 = t3["R25"], t3["R31"]
    add(explain[HERO], str(cum[6]),
        "cumulative app/main.py + audit-test lines at R31 relative to R25: (%s + %s) - "
        "(%s + %s) = %s; Table 3 rows R25 and R31 (components stated in %s)"
        % (fi(r31[3]), fi(r31[5]), fi(r25[3]), fi(r25[5]), fi(cum[6]),
           where(str(r31[3]), str(r31[5]), str(r25[3]), str(r25[5]))))
    r21 = T["tk1"]["r21"]           # sha, time, files, plus, minus, net
    check(r21[3] - r21[4] == r21[5], "tk1 R21 diffstat inconsistent")
    add(explain[HERO], str(r21[5]),
        "net lines of the tk1/sim-kinebench-ios R21 reset commit %s: +%s/%s over %d "
        "files = +%s (diffstat stated in %s)"
        % (r21[0], fi(r21[3]), fi(-r21[4]), r21[2], fi(r21[5]),
           where(str(r21[3]), str(r21[4]))))
    d32 = T["r32"]["diff_two_files"][2]
    r22 = T["tk1"]["r22_net"]
    tk1_after_r22 = r21[5] + r22
    rob = T["robotics"]["r12_diff"]   # files, plus, minus, net
    check(rob[1] - rob[2] == rob[3], "robotics R12 diffstat inconsistent")
    required[HERO] += [fi(cum[6], True), fi(d32), fi(r21[5], True), fi(r22)]
    forbidden[HERO] += [fi(v) for v in cum[1:6]] + [fi(cum[7]), fi(tk1_after_r22, True)]
    required[PHASE] += [fi(d32), fi(r22)]
    forbidden[PHASE] += ([fi(cum[6]), fi(r21[5]), fi(rob[3]), fi(cum[7]),
                          fi(tk1_after_r22, True)] + [fi(v) for v in cum[1:6]])

    # Table 2 percentages (typeset in siunitx S columns with header (%) in 04_corpus_dynamics.tex).
    for row in C["unconditional"]:
        rate, k, _, _ = row["strict"]
        add(explain[CORPUS], "%.1f%%" % rate,
            "Table 2 adjacent regression rate (%s): %d/177 = %.1f%% (stated in S-column of 04_corpus_dynamics.tex)"
            % (row["label"], k, rate))

    # Corpus: quintiles, pooled per-slice rate, per-slice rates.
    fields = (("se_mean", "slice-equal-weighted mean score"),
              ("se_min", "slice-equal-weighted minimum score"),
              ("tw_mean", "triplet-weighted mean score"),
              ("tw_min", "triplet-weighted minimum score"))
    qn = [x["n"] for x in C["quintiles"]]
    corpus_tex = norm_tex((SECTIONS_DIR / "04_corpus_dynamics.tex").read_text(encoding="utf-8"))
    check(re.search(r"n\s*=\s*" + r",\s*".join(str(x) for x in qn) + r"(?![\d,])", corpus_tex),
          "quintile sizes n = %s are not stated in 04_corpus_dynamics.tex" % qn)
    for q in C["quintiles"]:
        for key, desc in fields:
            add(explain[CORPUS], "%.2f" % q[key],
                "progress quintile Q%d %s = %.4f over n = %d triplets, printed to 2 dp "
                "(recomputed from the locked ledger; 04_corpus_dynamics.tex states n = %s)"
                % (q["q"], desc, q[key], q["n"], ", ".join(str(x) for x in qn)))
        k = int(round(q["share999"] * q["n"] / 100.0))
        check(abs(100.0 * k / q["n"] - q["share999"]) < 0.05 + 1e-9,
              "quintile Q%d share is not a k/n count" % q["q"])
        add(explain[CORPUS], "%.1f%%" % q["share999"],
            "progress quintile Q%d share of triplets at >= 9/9/9: %d/%d = %.2f%% "
            "(locked ledger)" % (q["q"], k, q["n"], 100.0 * k / q["n"]))
    peak = max(C["quintiles"], key=lambda q: q["tw_mean"])
    ks = sum(r["k"] for r in C["per_slice"])
    ns = sum(r["n"] for r in C["per_slice"])
    pooled = c.fmt_num(100.0 * ks / ns, 1) + "%"
    add(explain[CORPUS], pooled,
        "pooled adjacent Major/Minor escalation rate over the %d multi-round slices: "
        "sum k / sum n = %d/%d = %.2f%% (locked ledger)"
        % (len(C["per_slice"]), ks, ns, 100.0 * ks / ns))
    add(explain[CORPUS], "%d/%d" % (ks, ns), "pooled per-slice escalations sum k / sum n")
    required[CORPUS] += ["pooled " + pooled, "%.2f peak (Q%d)" % (peak["tw_mean"], peak["q"])]
    for r in C["per_slice"]:
        lo, hi = r["wilson"]
        why = ("%s adjacent Major/Minor escalation rate k/n = %d/%d = %.2f%% (Wilson 95%% "
               "CI %.1f-%.1f%%; %d triplets, rounds %d-%d), locked ledger"
               % (r["slice"], r["k"], r["n"], 100.0 * r["k"] / r["n"], lo, hi,
                  r["triplets"], r["rounds"][0], r["rounds"][1]))
        add(explain[CORPUS], c.fmt_num(100.0 * r["k"] / r["n"], 1) + "%", why)
        add(explain[CORPUS], "%d/%d" % (r["k"], r["n"]), why)

    # Anatomy: the two unnamed stretches are the complement of the named
    # segments inside R31's forensic block.
    blk = T["r31_forensic_block"]
    check([(a, b) for _, a, b, _ in segments] == [(a, b) for _, a, b in T["r31_segments"]],
          "anatomy SEGMENTS disagree with tex.r31_segments")
    named = [(a, b) for lab, a, b, snip in segments if snip is not None]
    unnamed = [(a, b) for lab, a, b, snip in segments if snip is None]
    covered = set()
    for a, b in named:
        covered.update(range(a, b + 1))
    runs, start = [], None
    for ln in range(blk[0], blk[1] + 2):
        inside = ln <= blk[1] and ln not in covered
        if inside and start is None:
            start = ln
        elif not inside and start is not None:
            runs.append((start, ln - 1))
            start = None
    long_runs = [r for r in runs if r[1] - r[0] + 1 > 2]
    short = [r for r in runs if r[1] - r[0] + 1 <= 2]
    seg_lines = sum(b - a + 1 for a, b in named + unnamed)
    check(long_runs == unnamed, "unnamed anatomy stretches are not the complement")
    check(blk[1] - blk[0] + 1 == blk[2], "forensic block length")
    check(sum(b - a + 1 for a, b in short) == blk[2] - seg_lines, "segment gap lines")
    gaps = ", ".join(("%d-%d" % r) if r[0] != r[1] else str(r[0]) for r in short)
    for a, b in unnamed:
        for v, end in ((a, "first"), (b, "last")):
            add(explain[ANATOMY], str(v),
                "%s line of :%d-%d, a stretch of R31's forensic block :%d-%d that no named "
                "segment covers (complement of the named segments of the manuscript's file "
                "map; the other uncovered lines are the short gaps %s)"
                % (end, a, b, blk[0], blk[1], gaps))
    anatomy_extra = OrderedDict([("unnamed_stretches", [list(u) for u in unnamed]),
                                 ("uncovered_gap_lines", [list(s) for s in short])])
    required[ANATOMY] += ["%s:%d%s%d" % ("", a, c.EN, b) for a, b in unnamed]

    # Council triplets (N/C/O) wherever they are printed.
    trip = OrderedDict()
    for r in T["table3"]:
        if r[7] is not None:
            add(trip, c.triplet(r[7]), "hand1/firmware-app %s (%s) N/C/O scores, Table 3"
                % (r[0], r[2]))
    add(trip, c.triplet(T["r33"]["scores"]),
        "hand1/firmware-app R33 (%s) N/C/O scores, post-snapshot ledger rows"
        % T["r33"]["sha"])
    for k, (sha, sc) in T["robotics"]["rounds"].items():
        add(trip, c.triplet(sc), "robotics-builds/full R%s (%s) N/C/O scores" % (k, sha))
    add(trip, c.triplet(T["tk1"]["r20"][1]),
        "tk1/sim-kinebench-ios R20 (%s) N/C/O scores" % T["tk1"]["r20"][0])
    for k, sc in E["dog1_window"].items():
        add(trip, c.triplet(sc), "dog1/firmware-pi-sim-app R%s N/C/O scores (locked ledger)" % k)
    return explain, trip, required, forbidden, anatomy_extra


def value_pattern(v):
    v = re.sub(r"(\d)[\u2009\u202f](\d{3})(?!\d)", r"\1,\2", v)
    return re.compile(r"(?<![\d,.])" + re.escape(v) + r"(?!\d|[,.]\d)")


def audit_printed(stem, texts, texidx, explain, trip, required, forbidden):
    verbatim, derived, unexplained, ticks = OrderedDict(), OrderedDict(), [], []
    n = 0
    for t in texts:
        toks = tokens(norm_label(t["text"]))
        if t["role"] == "tick":
            # numbers and percentages on ticks are axis scale; SHAs and
            # fractions on (categorical) ticks are content and are checked
            ticks.append(t["text"])
            toks = [(kind, tok) for kind, tok in toks if kind in ("sha", "frac")]
        for kind, tok in toks:
            n += 1
            files = stated_files(texidx, kind, tok)
            if files:
                verbatim.setdefault(tok, files)
            elif tok in explain:
                derived[tok] = explain[tok]
            elif kind == "frac" and tok in trip:
                derived[tok] = trip[tok]
            else:
                unexplained.append(tok)
    all_norm = [norm_label(t["text"]) for t in texts]
    req = OrderedDict((v, any(value_pattern(v).search(s) for s in all_norm))
                      for v in required)
    forb = OrderedDict((v, any(value_pattern(v).search(s) for s in all_norm))
                       for v in forbidden)
    check(not unexplained, "%s: printed values with no source: %s" % (stem, unexplained))
    check(all(req.values()), "%s: required values missing: %s"
          % (stem, [v for v, ok in req.items() if not ok]))
    check(not any(forb.values()), "%s: values that must only be drawn are printed: %s"
          % (stem, [v for v, hit in forb.items() if hit]))
    out = OrderedDict()
    out["tokens_checked"] = n
    out["verbatim_in_manuscript"] = OrderedDict(
        (k, verbatim[k]) for k in sorted(verbatim, key=lambda x: (len(x), x)))
    out["derived"] = OrderedDict((k, derived[k]) for k in sorted(derived))
    out["unexplained"] = unexplained
    out["required_present"] = req
    out["drawn_only_absent_from_text"] = OrderedDict((v, not hit) for v, hit in forb.items())
    out["tick_labels"] = ticks
    return out


def per_slice_table(c, data, texts):
    """Each slice rate: printed in the figure? stated for that slice in the text?"""
    flat = OrderedDict()
    for p in tex_files():
        s = "\n".join(COMMENT_RE.sub("", ln) for ln in p.read_text(encoding="utf-8").split("\n"))
        flat[p.name] = re.sub(r"\s+", " ", s)
    labels = [norm_label(t["text"]) for t in texts if t["role"] != "tick"]
    rows = []
    for r in data["corpus"]["per_slice"]:
        pct = 100.0 * r["k"] / r["n"]
        p1 = c.fmt_num(pct, 1)
        needles_pct = ("\\tkqty{%s}{\\percent}" % p1, "\\SI{%s}{\\percent}" % p1)
        stated = []
        for f, s in flat.items():
            found = False
            for needle in needles_pct:
                for m in re.finditer(re.escape(needle), s):
                    if r["slice"] in s[max(0, m.start() - 600):m.end() + 600]:
                        stated.append(f)
                        found = True
                        break
                if found:
                    break
        rows.append(OrderedDict([
            ("slice", r["slice"]), ("k", r["k"]), ("n", r["n"]), ("rate_pct", round(pct, 2)),
            ("wilson95_pct", [round(r["wilson"][0], 2), round(r["wilson"][1], 2)]),
            ("triplets", r["triplets"]), ("rounds", r["rounds"]),
            ("printed", OrderedDict([
                ("slice_name", any(r["slice"] in s for s in labels)),
                ("rate", any(value_pattern(p1 + "%").search(s) for s in labels)),
                ("k_over_n", any(value_pattern("%d/%d" % (r["k"], r["n"])).search(s)
                                 for s in labels))])),
            ("rate_stated_for_this_slice_in", stated),
        ]))
    return rows


# ---------------------------------------------------------------------------
# Script docstrings
# ---------------------------------------------------------------------------
ENTRY_RE = re.compile(r"^  (\S+(?: \S+)?)\s{2,}(\S.*)$")


def join_lines(lines):
    out = ""
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        if not out:
            out = ln
        elif re.search(r"[A-Za-z]-$", out):
            out += ln
        else:
            out += " " + ln
    return out


def parse_docstring(doc):
    paras = [p for p in re.split(r"\n\s*\n", doc.strip("\n")) if p.strip()]
    res = OrderedDict([("summary", join_lines(paras[0].splitlines()))])
    blocks, notes = OrderedDict(), []
    for p in paras[1:]:
        lines = p.splitlines()
        first = lines[0]
        if first.startswith("Run:"):
            res["run"] = join_lines(lines)
        elif first.startswith("Every "):
            res["provenance_statement"] = join_lines(lines)
        elif len(lines) > 1 and not first.startswith(" ") and lines[1].startswith("  "):
            entries, note, cur = OrderedDict(), [], None
            for ln in lines[1:]:
                m = ENTRY_RE.match(ln)
                if m:
                    cur = m.group(1)
                    entries[cur] = [m.group(2)]
                elif ln.startswith("     ") and cur is not None:
                    entries[cur].append(ln)
                else:
                    note.append(ln)
                    cur = None
            blk = OrderedDict((k, join_lines(v)) for k, v in entries.items())
            if note:
                blk["note"] = join_lines(note)
            blocks[first.strip().rstrip(":")] = blk
        else:
            notes.append(join_lines(lines))
    res.update(blocks)
    if notes:
        res["notes"] = notes
    return res


# ---------------------------------------------------------------------------
# Data provenance
# ---------------------------------------------------------------------------
POST_KEYS = (("episodes.post.hand1_r32", "hand1", 32),
             ("episodes.post.hand1_r33", "hand1", 33),
             ("episodes.post.robotics_r12", "robotics-builds", 12),
             ("episodes.post.tk1_r21_floor", "tk1", 21),
             ("episodes.post.tk1_r22_floor", "tk1", 22))
GROUP_ORDER = ("ledger_lock", "post_snapshot_rows", "hand1_trajectory",
               "manuscript_constants", "provenance_block", "runtime")


def tidy_reads(paths):
    def maximal(ps):
        ps = sorted(set(ps))
        return [p for p in ps
                if not any(q != p and (q.startswith(p + ".") or q.startswith(p + "["))
                           for q in ps)]

    ps = maximal(paths)
    ps = maximal([re.sub(r"(\[\])+$", "", p) for p in ps])
    groups, singles = OrderedDict(), []
    for p in ps:
        m = re.match(r"^(.*)\.(\d+)$", p)
        if m:
            groups.setdefault(m.group(1), []).append(int(m.group(2)))
        else:
            singles.append(p)
    for k, vs in groups.items():
        vs = sorted(vs)
        singles.append("%s.%d" % (k, vs[0]) if len(vs) == 1
                       else "%s.{%s}" % (k, ",".join(str(v) for v in vs)))
    return sorted(singles)


def group_of(path, post_rows):
    def under(p, prefix):
        return p == prefix or p.startswith(prefix + ".") or p.startswith(prefix + "[")

    for prefix, rows in post_rows.items():
        if under(path, prefix):
            return "post_snapshot_rows", prefix
    if under(path, "episodes.post"):
        return "post_snapshot_rows", "episodes.post"
    for prefix, g in (("episodes", "ledger_lock"), ("corpus", "ledger_lock"),
                      ("hand1_trajectory", "hand1_trajectory"),
                      ("tex", "manuscript_constants"), ("provenance", "provenance_block"),
                      ("_source", "runtime")):
        if under(path, prefix):
            return g, None
    return None, None


def extractor_assertions(ex_path):
    tree = ast.parse(ex_path.read_text(encoding="utf-8"))
    per = OrderedDict()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            n_assert = sum(isinstance(x, ast.Assert) for x in ast.walk(node))
            n_close = sum(isinstance(x, ast.Call) and isinstance(x.func, ast.Name)
                          and x.func.id == "_close" for x in ast.walk(node))
            if n_assert or n_close:
                per[node.name] = n_assert + n_close
    return per


def data_checks(ex, data, post_rows):
    out = OrderedDict()
    snap_text = DATA_JSON.read_text(encoding="utf-8")
    snap = json.loads(snap_text)
    out["figure_data"] = OrderedDict([
        ("path", rel(DATA_JSON)), ("sha256", sha256(DATA_JSON.read_bytes())),
        ("built_by", "figures/_p02_extract_data.py")])
    try:
        built = ex.build()
        tsv = ex.tsv_path()
        metrics = ex.metrics_path()
    except FileNotFoundError:
        out["ground_truth_present"] = False
        out["note"] = ("ground-truth files not present on this machine: the committed "
                       "snapshot was used as is and could not be re-derived")
        return out
    built.pop("_ledger_physical_lines_at_build", None)
    same = built == snap
    check(same, "rebuilt figure data differ from data/p02_figure_data.json")
    out["ground_truth_present"] = True
    out["figure_data"]["rebuilt_from_ground_truth_equals_snapshot"] = same
    lines = tsv.read_bytes().split(b"\n")
    lock = data["provenance"]["lock"]
    lock_sha = sha256(b"\n".join(lines[:ex.LOCK_PHYS_LINES]) + b"\n")
    check(lock_sha == lock["sha256_of_lines_1_594"], "corpus-lock sha256 changed")
    gt = OrderedDict()
    gt["council_ledger"] = OrderedDict([
        ("path", ex.TSV_DISPLAY),
        ("corpus_lock", "%s: physical lines 1-%d (header + %d raw data lines)"
         % (ex.LOCK_TIMESTAMP, ex.LOCK_PHYS_LINES, ex.LOCK_PHYS_LINES - 1)),
        ("excluded_malformed_lines", OrderedDict((str(k), v) for k, v in ex.EXCLUDED_LINES.items())),
        ("sha256_of_lines_1_594", lock_sha),
        ("sha256_recomputed_now_matches_snapshot", lock_sha == lock["sha256_of_lines_1_594"]),
        ("note", "the ledger keeps growing after the lock; only lines 1-594 and the "
                 "individually listed post-snapshot rows are read")])
    used = OrderedDict()
    for prefix, rows in post_rows.items():
        for phys in rows:
            v = ex.POST_LOCK_ROWS[phys]
            used[str(phys)] = OrderedDict([
                ("row", data["provenance"]["post_snapshot_rows_used"][str(phys)]),
                ("feeds", prefix), ("raw_row_sha256", sha256(lines[phys - 1])),
                ("asserted_fields", "round %d, %s/%s, sha %s, seat %s, score %d%s"
                 % (v[0], v[1], v[2], v[3], v[4], v[5],
                    (", C/M/m/I %s" % "/".join(str(x) for x in v[6])) if v[6] else ""))])
    gt["post_snapshot_rows_used"] = used
    gt["post_snapshot_rows_not_plotted"] = OrderedDict(
        (str(k), OrderedDict([("reason", why), ("raw_row_sha256", sha256(lines[k - 1]))]))
        for k, why in ex.POST_LOCK_EXCLUDED.items())
    m = json.loads(metrics.read_bytes())[ex.METRICS_KEY]
    traj = data["hand1_trajectory"]
    n_tr = len(traj["k"])
    t05 = norm_tex((SECTIONS_DIR / "05_episode1_hand1.tex").read_text(encoding="utf-8"))
    r31_sha = [r[2] for r in data["tex"]["table3"] if r[0] == "R31"]
    check(re.search(r"%d-commit trajectory from base commit\s+\{%s\}" % (n_tr - 1, traj["sha"][0]), t05)
          and r31_sha == [traj["sha"][-1]],
          "hand1 trajectory span disagrees with 05_episode1_hand1.tex / Table 3")
    gt["hand1_trajectory"] = OrderedDict([
        ("path", ex.METRICS_DISPLAY), ("key", ex.METRICS_KEY),
        ("entries", n_tr),
        ("span", "k = 0 (base commit %s) to k = %d (%s, Table 3 R31); 05_episode1_hand1.tex "
                 "calls this the %d-commit trajectory from base commit %s"
         % (traj["sha"][0], n_tr - 1, traj["sha"][-1], n_tr - 1, traj["sha"][0])),
        ("sha256_of_key_canonical_json", sha256(json.dumps(
            m, sort_keys=True, separators=(",", ":")).encode("utf-8"))),
        ("override", data["provenance"]["trajectory_override"])])
    gt["manuscript"] = OrderedDict([
        ("path", "sections/*.tex"),
        ("constants", "_p02_extract_data.TEX: file maps, diffstats, gate counts, the R31 "
                      "defect partition and tiers; each is asserted against the "
                      "recomputation where the ground truth allows it")])
    out["ground_truth"] = gt
    per = extractor_assertions(HERE / "_p02_extract_data.py")
    out["extractor_assertions"] = OrderedDict([
        ("total", sum(per.values())), ("per_function", per),
        ("covers", [
            "ledger header, 12 fields per row, the three malformed lines, length beyond the lock",
            "corpus: 590 reviews (N 200 / C 196 / O 194), 6 repos, 13 slice keys, 60 PASS_10 "
            "rows, no duplicates, 200 groups, 193 triplets, any/all-blind counts",
            "Table 2 k values and rates, conditional k/n, per-slice k/n (sum k = 106), 12 "
            "slices and 192 triplets, quintile values to the stated decimals, Q3 peak, "
            "non-increasing >= 9/9/9 share",
            "episodes: hand1 R24-R31 SHAs and triplets, robotics R3-R11 floors (none >= 9, "
            "no round with C+M = 0, 1 critical / 61 major), R9-R11 SHAs, triplets and "
            "defects, tk1 R20, dog1 R22-R31 window",
            "post-snapshot rows field by field (hand1 R32/R33, robotics R12 with the Opus "
            "stub excluded, tk1 R21), equal to Table 3 and the text",
            "hand1 trajectory: 69 entries (base + 68 commits), Table 3 anchors, growth "
            "statistics (1,700 of 1,923 net lines = 88.4% in the final 10.9 h of 27.6 h; "
            "growth factors 3.11x over k = 56-68 and 2.49x over R25-R31), R32 diffs, the "
            "1,288-line forensic block at 51.4%",
            "diffstats: robotics R12 1,662 - 565 = 1,097; tk1 R21 1,441 - 235 = 1,206",
        ])])
    return out


# ---------------------------------------------------------------------------
# House style, environment, inputs, leaks
# ---------------------------------------------------------------------------
def house_style(c, tk, family):
    import matplotlib as mpl
    from matplotlib.colors import to_hex
    rc = mpl.rcParams
    keys = ("font.family", "font.sans-serif", "font.size", "pdf.fonttype", "ps.fonttype",
            "svg.fonttype", "axes.labelsize", "axes.titlesize", "xtick.labelsize",
            "ytick.labelsize", "legend.fontsize", "axes.linewidth", "axes.edgecolor",
            "axes.labelcolor", "axes.spines.top", "axes.spines.right", "axes.spines.left",
            "axes.spines.bottom", "axes.facecolor", "figure.facecolor", "savefig.facecolor",
            "savefig.transparent", "savefig.bbox", "axes.grid", "grid.color",
            "grid.linestyle", "grid.linewidth", "xtick.color", "ytick.color",
            "xtick.major.width", "ytick.major.width", "lines.linewidth", "mathtext.fontset",
            "mathtext.cal", "mathtext.fallback", "figure.constrained_layout.use",
            "svg.hashsalt", "text.usetex")
    rcd = OrderedDict((k, jsonable(rc[k])) for k in keys if k in rc)
    P = tk.TK_PALETTE
    rules = OrderedDict([
        ("font is Inter (TrueType, pdf.fonttype 42)", family == "Inter" and rc["pdf.fonttype"] == 42),
        ("labels 8 pt, ticks 7 pt", float(rc["axes.labelsize"]) == tk.FONT_SIZES_PT["label"]
         and float(rc["xtick.labelsize"]) == tk.FONT_SIZES_PT["tick"]
         and float(rc["ytick.labelsize"]) == tk.FONT_SIZES_PT["tick"]),
        ("axes 0.6 pt, no top/right spines", float(rc["axes.linewidth"]) == 0.6
         and not rc["axes.spines.top"] and not rc["axes.spines.right"]),
        ("white figure and savefig background", to_hex(rc["figure.facecolor"]).upper() == "#FFFFFF"
         and to_hex(rc["savefig.facecolor"]).upper() == "#FFFFFF"),
        ("grid #E2E6EC, dashed", to_hex(rc["grid.color"]).upper() == "#E2E6EC"
         and rc["grid.linestyle"] not in ("-", "solid")),
        ("no tight bounding box (savefig.bbox standard)", rc["savefig.bbox"] in (None, "standard")),
        ("no layout engine (figures laid out in inches)", not rc["figure.constrained_layout.use"]),
    ])
    for name, ok in rules.items():
        check(ok, "house style rule failed: " + name)
    text_tokens = ("ink", "slatedeep", "slate", "cobalt", "amberdeep")
    contrast = OrderedDict((n, round(tk.wcag_contrast(P[n]), 2)) for n in text_tokens)
    check(all(v >= 4.5 for v in contrast.values()), "a text token is below 4.5:1")
    buf = io.StringIO()
    audit_rc = tk.run_audit(buf)
    audit_lines = [ln.strip() for ln in buf.getvalue().splitlines() if ln.strip()]
    check(audit_rc == 0, "design-system colour audit failed")

    def cvd(names):
        names = list(names)
        dE, a, b, kind = tk.cvd_min_distance(names)
        return OrderedDict([("hues", list(names)), ("min_delta_e2000", round(dE, 1)),
                            ("closest_pair", [a, b]), ("condition", kind)])

    eps = OrderedDict()
    for k, e in c.EPISODES.items():
        eps[k] = OrderedDict([("label", e["ep"]), ("slice", e["slice"]), ("hue", e["cname"]),
                              ("hex", e["colour"].upper()), ("dash_pt", list(tk.TK_DASHES[e["cname"]])),
                              ("marker", e["marker"])])
    seats = OrderedDict((s, OrderedDict([("name", c.SEAT_NAME[s]), ("hex", c.SEAT_COLOUR[s].upper()),
                                         ("marker", c.SEAT_MARKER[s])])) for s in c.SEATS)
    out = OrderedDict()
    out["design_system"] = OrderedDict([
        ("path", DESIGN_REL), ("version", tk.__version__), ("creator_tag", tk.CREATOR),
        ("sha256", sha256(DESIGN_FILE.read_bytes())),
        ("applied_by", "figures/_p02_common.py setup_style(): apply_tk_style(strict=True), "
                       "TkStyleWarning fatal, pure Unicode Inter labels (no mathtext fallback), layout engine off")])
    out["tokens"] = OrderedDict([
        ("widths_in", OrderedDict([("text", tk.TEXT_WIDTH_IN), ("wide", tk.WIDE_WIDTH_IN)])),
        ("dpi", OrderedDict([("minimum", tk.MIN_DPI), ("hero", tk.HERO_DPI)])),
        ("font_sizes_pt", jsonable(tk.FONT_SIZES_PT)),
        ("line_widths_pt", jsonable(tk.LINE_WIDTHS_PT)),
        ("grid_dash_pt", list(tk.GRID_DASH)),
        ("cycle", list(tk.TK_CYCLE)),
        ("dashes_pt", OrderedDict((k, list(v)) for k, v in tk.TK_DASHES.items())),
        ("text_inks", OrderedDict((n, P[n].upper()) for n in text_tokens))])
    out["rcparams_in_force"] = rcd
    out["rules"] = rules
    out["text_contrast_on_white"] = contrast
    out["episode_encoding"] = eps
    out["seat_encoding"] = seats
    out["colour_vision"] = OrderedDict([
        ("episode_hues", cvd(e["cname"] for e in c.EPISODES.values())),
        ("seat_hues", cvd(("cobalt", "green", "vermilion"))),
        ("note", "minimum CIEDE2000 distance over normal vision and simulated protanopia, "
                 "deuteranopia and tritanopia; every series also differs in dash and marker")])
    out["design_system_audit"] = OrderedDict([("exit_code", audit_rc),
                                              ("summary", audit_lines[-1] if audit_lines else None)])
    return out


def text_stats(c, tk, texts):
    sizes = Counter(t["size_pt"] for t in texts)
    colours = Counter(t["colour"] for t in texts)
    fonts = Counter(t["font"] for t in texts)
    roles = Counter(t["role"] for t in texts)
    out = OrderedDict()
    out["labels"] = len(texts)
    out["by_role"] = OrderedDict(sorted(roles.items()))
    out["sizes_pt"] = OrderedDict((str(k), v) for k, v in sorted(sizes.items()))
    out["min_size_pt"] = min(sizes) if sizes else None
    out["inks"] = OrderedDict(sorted(colours.items()))
    out["ink_contrast_on_white"] = OrderedDict((k, round(tk.wcag_contrast(k), 2))
                                               for k in sorted(colours))
    out["fonts"] = OrderedDict(sorted(fonts.items()))
    out["math_labels"] = sum(1 for t in texts if t["math"])
    out["min_gap_to_figure_edge_in"] = min(t["edge_gap_in"] for t in texts) if texts else None
    ok = (bool(texts) and min(sizes) >= tk.FONT_SIZES_PT["tick"] - 1e-6
          and set(colours) <= c.TEXT_COLOURS and set(fonts) == {"Inter"}
          and out["min_gap_to_figure_edge_in"] >= -0.01)
    out["checks"] = ("every drawn label >= 7 pt, in an accessible ink token, set in Inter, "
                     "inside the figure")
    out["checks_passed"] = ok
    return out, ok


def font_file_info(path, _cache={}):
    """Basename, PostScript name and sha256 of one embedded font file (no host paths)."""
    from matplotlib import ft2font
    p = Path(path).resolve()
    if p not in _cache:
        _cache[p] = OrderedDict([("file", p.name),
                                 ("postscript_name", ft2font.FT2Font(str(p)).postscript_name),
                                 ("sha256", sha256(p.read_bytes()))])
    return _cache[p]


def environment(font_uses):
    import matplotlib
    import numpy
    import PIL
    out = OrderedDict()
    out["python"] = "%s %s" % (platform.python_implementation(), platform.python_version())
    out["matplotlib"] = matplotlib.__version__
    out["numpy"] = numpy.__version__
    out["pillow"] = PIL.__version__
    out["platform"] = "%s %s (%s)" % (platform.system(), platform.release(), platform.machine())
    out["interpreter"] = PYTHON_DISPLAY
    out["environment_variables"] = RUN_ENV
    out["embedded_font_files"] = OrderedDict(sorted(font_uses.items()))
    out["embedded_font_files_note"] = (
        "exact Inter TrueType font files matplotlib subset into the PDFs, logged from "
        "the PDF backend during the generator's re-runs (zero fallback fonts)")
    return out


def leak_needles(include_text_only=False):
    needles = ["/".join(("", "Users", "")), "/".join(("", "home", ""))]
    name = Path.home().name
    if len(name) >= 6:
        needles.append(name)
    if include_text_only:
        needles += ["~" + "/", "<" + "t3>/"]
    return needles


def count_leaks(blob, needles):
    low = blob.lower()
    return sum(low.count(n.lower().encode(enc)) for n in needles
               for enc in ("utf-8", "utf-16-le", "utf-16-be"))


def inputs_record():
    out = OrderedDict()
    for p in sorted(HERE.glob("*.py")):
        b = p.read_bytes()
        out[rel(p)] = OrderedDict([("bytes", len(b)), ("sha256", sha256(b))])
    out[rel(DATA_JSON)] = OrderedDict([("bytes", DATA_JSON.stat().st_size),
                                       ("sha256", sha256(DATA_JSON.read_bytes()))])
    for p in tex_files() + [SECTIONS_DIR / "manifest.json"]:
        b = p.read_bytes()
        out[rel(p)] = OrderedDict([("bytes", len(b)), ("sha256", sha256(b))])
    b = DESIGN_FILE.read_bytes()
    out[DESIGN_REL] = OrderedDict([("bytes", len(b)), ("sha256", sha256(b))])
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    for p in HERE.glob(".p02_manifest_*"):
        shutil.rmtree(str(p), ignore_errors=True)
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import _p02_common as c
    import _p02_extract_data as ex
    tk = c.tk
    family = c.setup_style()
    data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    paper_manifest = json.loads((SECTIONS_DIR / "manifest.json").read_text(encoding="utf-8"))
    texidx = tex_index()
    envs, refs = scan_tex()
    segments = runpy.run_path(str(HERE / ("make_%s.py" % ANATOMY)),
                              run_name="p02_manifest_probe")["SEGMENTS"]
    explain, trip, required, forbidden, anatomy_extra = derivations(c, data, segments, texidx)
    post_rows = OrderedDict()
    for prefix, repo, rnd in POST_KEYS:
        post_rows[prefix] = [k for k, v in ex.POST_LOCK_ROWS.items() if v[1] == repo and v[0] == rnd]
    check(sorted(k for v in post_rows.values() for k in v) == sorted(ex.POST_LOCK_ROWS),
          "post-snapshot row groups do not cover the extractor's rows")
    provenance = data_checks(ex, data, post_rows)

    tmp = Path(tempfile.mkdtemp(dir=str(HERE), prefix=".p02_manifest_"))
    try:
        with ThreadPoolExecutor(max_workers=len(FIGURES)) as pool:
            futures = OrderedDict((stem, pool.submit(run_child, stem, tmp)) for stem in STEMS)
            runs = OrderedDict((stem, f.result()) for stem, f in futures.items())
    finally:
        shutil.rmtree(str(tmp), ignore_errors=True)

    gt = provenance.get("ground_truth", {})
    lock_sha = data["provenance"]["lock"]["sha256_of_lines_1_594"]
    group_refs = OrderedDict([
        ("ledger_lock", "%s, corpus lock (lines 1-594, sha256 %s...)"
         % (ex.TSV_DISPLAY, lock_sha[:16])),
        ("hand1_trajectory", "%s :: %s" % (ex.METRICS_DISPLAY, ex.METRICS_KEY)),
        ("manuscript_constants", "sections/*.tex via _p02_extract_data.TEX"),
        ("provenance_block", "figures/data/p02_figure_data.json provenance block"),
        ("runtime", "load_data(): 'rebuilt' = recomputed from the ground truth this run"),
    ])

    figures, summary_rows, font_uses = [], [], OrderedDict()
    totals = Counter()
    for stem, section, dpi_name, width_attr, num in FIGURES:
        run = runs[stem]
        rec = run["rec"]
        if not check(run["returncode"] == 0 and rec is not None and run["fin"] is not None,
                     "%s: child run failed (exit %s):\n%s" % (stem, run["returncode"], run["stderr"][-3000:])):
            continue
        err_lines = [ln for ln in run["stderr"].splitlines() if ln.strip()]
        err_unknown = [ln for ln in err_lines if ln not in KNOWN_STDERR]
        err_known = [ln for ln in err_lines if ln in KNOWN_STDERR]
        check(not err_unknown, "%s: child run wrote to stderr:\n%s"
              % (stem, "\n".join(err_unknown)[-2000:]))
        f_stem, f_lab, f_snip, f_w, f_h, f_dpi, f_out = run["fin"]
        texts = rec["texts"]
        check(f_stem == stem and rec["finalize"] == [stem], "%s: finalize record" % stem)
        check(int(f_lab) == len(texts) and rec["drawn_calls"] == 1,
              "%s: %s labels audited but %d described" % (stem, f_lab, len(texts)))
        check(int(f_snip) == len(rec["snippets"]),
              "%s: %s snippets reported, %d logged" % (stem, f_snip, len(rec["snippets"])))
        check(all(x == int(f_snip) for x in run["extra"]),
              "%s: script-level snippet count %s differs from %s" % (stem, run["extra"], f_snip))
        check(f_out == "%s.pdf, %s.png" % (stem, stem), "%s: outputs %s" % (stem, f_out))
        check(rec["source"] == ["rebuilt"] or not provenance.get("ground_truth_present"),
              "%s: data source %s" % (stem, rec["source"]))
        check(all(run["byte_identical"].values()),
              "%s: re-run is not byte-identical to the committed files %s" % (stem, run["byte_identical"]))
        pdf, pdf_bytes, streams = pdf_facts(HERE / (stem + ".pdf"))
        png, png_bytes = png_facts(HERE / (stem + ".png"))
        ffiles = OrderedDict()
        for fname, _sub, nglyph in rec.get("pdf_font_files", []):
            info = font_file_info(fname)
            e = ffiles.setdefault(info["file"], OrderedDict(list(info.items()) + [("glyphs", 0)]))
            e["glyphs"] += nglyph
            use = font_uses.setdefault(info["file"], OrderedDict(list(info.items()) + [("figures", [])]))
            if stem not in use["figures"]:
                use["figures"].append(stem)
        pdf["embedded_font_files"] = list(ffiles.values())
        check(sorted(set(f["postscript_name"] for f in ffiles.values())) == sorted(pdf["embedded_fonts"]),
              "%s: logged font files %s disagree with the PDF font names %s"
              % (stem, sorted(ffiles), pdf["embedded_fonts"]))
        cm_fonts = [n for n in pdf["embedded_fonts"] if n.lower().startswith("cm")]
        check(not err_known or cm_fonts,
              "%s: fontTools timestamp notice without an embedded Computer Modern font" % stem)
        exp_dpi = getattr(tk, dpi_name)
        exp_w = getattr(tk, width_attr)
        W, H = png["pixels"]
        dpi = png["dpi"][0] if png["dpi"] else None
        check(dpi == exp_dpi and int(f_dpi) == exp_dpi, "%s: dpi %s, expected %s" % (stem, dpi, exp_dpi))
        size_ok = (pdf["size_in"] is not None and abs(pdf["size_in"][0] - exp_w) < 1e-9
                   and dpi and W == int(round(exp_w * dpi))
                   and abs(H / float(dpi) - pdf["size_in"][1]) <= 1.0 / dpi + 1e-9
                   and abs(float(f_w) - exp_w) < 1e-9
                   and abs(float(f_h) - pdf["size_in"][1]) <= 0.005 + 1e-9)
        check(size_ok, "%s: size mismatch pdf %s png %s reported %s x %s (expected w=%.2f)"
              % (stem, pdf["size_in"], png["pixels"], f_w, f_h, exp_w))
        check(pdf["creator"] == tk.CREATOR and png["text_chunks"].get("Software") == tk.CREATOR,
              "%s: creator tag" % stem)
        insp_png, insp_pdf = INSPECTED_SHA256[stem]
        insp_ok = insp_png == png["sha256"] and insp_pdf == pdf["sha256"]
        check(insp_ok, "%s: current files differ from the inspected files; re-inspect" % stem)

        # data provenance
        reads = tidy_reads(rec["reads"])
        fields = OrderedDict()
        for p in reads:
            g, sub = group_of(p, post_rows)
            if not check(g is not None, "%s: unmapped data read %s" % (stem, p)):
                continue
            fields.setdefault(g, []).append((p, sub))
        fr = OrderedDict()
        for g in GROUP_ORDER:
            if g not in fields:
                continue
            if g == "post_snapshot_rows":
                rows = OrderedDict()
                for p, sub in fields[g]:
                    ids = (post_rows[sub] if sub in post_rows
                           else [k for v in post_rows.values() for k in v])
                    rows[p] = OrderedDict([
                        ("ledger_physical_lines", ids),
                        ("rows", [gt.get("post_snapshot_rows_used", {}).get(str(k), {}).get("row")
                                  for k in ids])])
                fr[g] = OrderedDict([("ground_truth", "%s, rows after the corpus lock read by "
                                      "physical line number (raw-row sha256 in data_provenance)"
                                      % ex.TSV_DISPLAY), ("fields", rows)])
            else:
                fr[g] = OrderedDict([("ground_truth", group_refs[g]),
                                     ("fields", [p for p, _ in fields[g]])])
        doc = parse_docstring(ast.get_docstring(ast.parse(
            (HERE / run["script"]).read_text(encoding="utf-8"))) or "")
        prov = OrderedDict()
        prov["statement"] = doc.get("provenance_statement")
        prov["figure_data"] = rel(DATA_JSON)
        prov["data_source_this_run"] = rec["source"][0] if rec["source"] else None
        prov["fields_read"] = fr
        prov["manuscript_snippets_verified"] = len(rec["snippets"])
        prov["manuscript_snippets"] = rec["snippets"]

        printed = audit_printed(stem, texts, texidx, explain[stem], trip,
                                required[stem], forbidden[stem])
        printed["rule"] = (
            "Every number, percentage, N/C/O score triplet or k/n fraction and commit SHA in "
            "the figure text is extracted after normalising TeX markup (on tick labels only "
            "SHAs and fractions count; tick numbers and percentages are axis scale). It is "
            "verbatim_in_manuscript when the same token occurs in a "
            "comment-stripped, normalised sections/*.tex file; otherwise it must have an "
            "exact derivation from the figure data (derived), or the generator fails. A "
            "verbatim occurrence is necessary, not sufficient: what each label means is "
            "pinned by the script's manuscript snippets and the extractor's assertions.")
        printed.move_to_end("rule", last=False)
        if stem == CORPUS:
            ps = per_slice_table(c, data, texts)
            printed["per_slice"] = ps
            coincid = [r["slice"] for r in ps
                       if not r["rate_stated_for_this_slice_in"]
                       and stated_files(texidx, "pct", c.fmt_num(100.0 * r["k"] / r["n"], 1) + "%")]
            printed["per_slice_note"] = (
                "Only the rates listed under rate_stated_for_this_slice_in are stated for that "
                "slice in the text; every other per-slice rate is derived from the locked "
                "ledger (k/n above). Rates that also occur verbatim for a different statistic "
                "or slice: %s." % (", ".join(coincid) if coincid else "none"))
        if stem == ANATOMY:
            printed["segment_complement"] = anatomy_extra
        tstats, tok = text_stats(c, tk, texts)
        check(tok, "%s: drawn text violates the house text rules: %s" % (stem, json.dumps(tstats)))

        usage = manuscript_usage(stem, section, width_attr, envs, refs, paper_manifest)
        fig = OrderedDict()
        fig["number"] = num
        fig["id"] = stem
        fig["label"] = usage.get("label")
        fig["title"] = doc.get("summary")
        fig["pdf"] = rel(HERE / (stem + ".pdf"))
        fig["png"] = rel(HERE / (stem + ".png"))
        fig["size_in"] = [exp_w, pdf["size_in"][1] if pdf["size_in"] else None]
        fig["width_tier"] = ("wide (6.50 in, \\tkwidegraphic)" if width_attr == "WIDE_WIDTH_IN"
                             else "text (4.60 in, \\includegraphics[width=\\linewidth])")
        fig["dpi"] = dpi
        fig["png_pixels"] = png["pixels"]
        fig["script"] = rel(HERE / run["script"])
        fig["script_sha256"] = sha256((HERE / run["script"]).read_bytes())
        fig["data_provenance"] = prov
        fig["visual_inspection"] = OrderedDict([
            ("status", "inspected at full resolution; no open defects"),
            ("date", INSPECTION_DATE),
            ("inspected_sha256", OrderedDict([("png", insp_png), ("pdf", insp_pdf)])),
            ("matches_current_files", insp_ok),
            ("defects_found_and_fixed", list(ISSUES[stem])),
        ])
        fig["manuscript_usage"] = usage
        fig["printed_values"] = printed
        fig["outputs"] = OrderedDict([("pdf", pdf), ("png", png)])
        fig["reproduction"] = OrderedDict([
            ("command", "%s -W error::UserWarning %s" % (PYTHON_DISPLAY, run["script"])),
            ("rerun_by_generator", "child process, scratch output folder, run environment"),
            ("script_report", run["fin_line"]),
            ("labels_audited", int(f_lab)),
            ("manuscript_snippets_verified", int(f_snip)),
            ("byte_identical_to_committed", run["byte_identical"]),
            ("other_stdout", run["other_stdout"]),
            ("stderr", OrderedDict([
                ("unexpected_lines", err_unknown),
                ("known_notices", err_known),
                ("known_notice_cause", (KNOWN_STDERR_NOTE + "; embedded: " + ", ".join(cm_fonts))
                 if err_known else None)])),
        ])
        fig["drawn_text"] = tstats
        fig["drawn_text"]["honesty_note"] = "consolidated in monograph tkhonesty box before Section 1"
        fig["drawn_text"]["all_labels"] = [[t["text"], t["role"], t["size_pt"], t["colour"]]
                                           for t in texts]
        fig["description"] = OrderedDict((k, v) for k, v in doc.items()
                                         if k not in ("summary", "provenance_statement"))
        figures.append(fig)
        n_ver = len(printed["verbatim_in_manuscript"])
        n_der = len(printed["derived"])
        totals.update(labels=len(texts), snippets=len(rec["snippets"]), tokens=printed["tokens_checked"])
        summary_rows.append(OrderedDict([
            ("number", num), ("figure", stem), ("section", section),
            ("size_in", "%.2f x %.2f" % (exp_w, pdf["size_in"][1])),
            ("png_pixels", "%d x %d" % tuple(png["pixels"])), ("dpi", dpi),
            ("pdf_bytes", pdf["bytes"]), ("png_bytes", png["bytes"]),
            ("labels_audited", len(texts)), ("manuscript_snippets", len(rec["snippets"])),
            ("printed_tokens", printed["tokens_checked"]),
            ("distinct_verbatim", n_ver), ("distinct_derived", n_der),
            ("unexplained", len(printed["unexplained"])),
            ("rerun_byte_identical", all(run["byte_identical"].values())),
            ("inspected", insp_ok)]))

    # leaks and forbidden layout calls
    needles_bin = leak_needles(include_text_only=False)
    needles_txt = leak_needles(include_text_only=True)
    bad_calls = ["bbox" + "_inches", "tight" + "_layout"]
    scanned = OrderedDict()
    for p in sorted(HERE.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p.name.startswith(".p02_manifest_"):
            continue
        if p == MANIFEST:
            continue
        b = p.read_bytes()
        if p.suffix in (".py", ".json", ".tex", ".md", ".txt"):
            blobs = [b]
            hits = sum(count_leaks(x, needles_txt) for x in blobs)
        elif p.suffix == ".pdf":
            blobs = [b] + pdf_streams(b)
            hits = sum(count_leaks(x, needles_bin) for x in blobs)
        else:
            hits = count_leaks(b, needles_bin)
        scanned[rel(p)] = hits
        check(hits == 0, "%s: %d absolute-path or account-name hits" % (rel(p), hits))
    call_hits = OrderedDict()
    for p in sorted(HERE.glob("*.py")):
        s = p.read_text(encoding="utf-8")
        call_hits[rel(p)] = sum(s.count(n) for n in bad_calls)
        check(call_hits[rel(p)] == 0, "%s uses a tight bounding box or tight layout" % p.name)
    caches = sorted(rel(p) for p in HERE.rglob("__pycache__"))

    manifest = OrderedDict()
    manifest["manifest"] = "P02 figure suite: outputs, provenance, checks and visual inspection"
    manifest["paper"] = OrderedDict([
        ("paper_id", paper_manifest.get("paper_id")), ("volume", paper_manifest.get("volume")),
        ("series_position", paper_manifest.get("series_position")),
        ("title", paper_manifest.get("title")), ("folder", PAPER_REL)])
    manifest["generator"] = OrderedDict([
        ("script", rel(HERE / GENERATOR)),
        ("run", "cd figures && %s %s -W error::UserWarning %s"
         % (" ".join("%s=%s" % kv for kv in RUN_ENV.items()), PYTHON_DISPLAY, GENERATOR)),
        ("figure_scripts_run", "cd figures && %s %s -W error::UserWarning make_<figure>.py"
         % (" ".join("%s=%s" % kv for kv in RUN_ENV.items()), PYTHON_DISPLAY)),
        ("deterministic", "no timestamps, scratch names, home-directory prefixes, or absolute paths; all paths are repository-relative"),
        ("all_checks_passed", True)])
    manifest["summary"] = OrderedDict([
        ("figures_matplotlib", len(figures)),
        ("figures_tikz_inline", 1),
        ("figures_total", len(figures) + 1),
        ("totals", OrderedDict([("labels_audited", totals["labels"]),
                                ("manuscript_snippets_verified", totals["snippets"]),
                                ("printed_tokens_checked", totals["tokens"])])),
        ("table", summary_rows)])
    manifest["figures"] = figures
    manifest["native_tikz_figures"] = [OrderedDict([
        ("number", 2),
        ("id", "fig_trust_hierarchy_mechanism"),
        ("label", "fig:trust_hierarchy_mechanism"),
        ("section_file", "sections/03_formal_theory.tex"),
        ("renderer", "native inline TikZ (tk_series.sty tokens, opaque tints, zero opacity)"),
        ("width_tier", "text (4.60 in)"),
    ])]
    manifest["data_provenance"] = provenance
    manifest["house_style"] = house_style(c, tk, family)
    manifest["environment"] = environment(font_uses)
    manifest["inputs"] = inputs_record()
    manifest["leak_scan"] = OrderedDict([
        ("needles", "absolute user-home prefixes (the macOS and Linux home roots) and the "
                    "local account name, in UTF-8 and UTF-16, case-insensitive; PDFs also "
                    "scanned after inflating every stream"),
        ("files_scanned", scanned),
        ("total_hits", sum(scanned.values())),
        ("manifest_itself", "scanned before writing and re-read after writing: 0 hits"),
        ("forbidden_layout_calls", OrderedDict([
            ("searched_for", "the savefig tight bounding-box keyword and the tight-layout "
                             "call, in every script of the figures folder"),
            ("hits_per_script", call_hits)])),
        ("bytecode_caches_present", caches)])
    manifest["visual_inspection"] = OrderedDict([
        ("date", INSPECTION_DATE), ("method", INSPECTION_METHOD),
        ("criteria", list(INSPECTION_CRITERIA)),
        ("defects_fixed_in_shared_code", list(ISSUES["common"]))])
    check(len(figures) == len(FIGURES), "only %d of %d figures processed" % (len(figures), len(FIGURES)))

    text = json.dumps(manifest, indent=1, ensure_ascii=False) + "\n"
    check(count_leaks(text.encode("utf-8"), needles_txt) == 0, "manifest text contains a leak")
    if ERRORS:
        sys.stderr.write("figure_manifest.json NOT written; %d check(s) failed:\n  %s\n"
                         % (len(ERRORS), "\n  ".join(ERRORS)))
        return 1
    MANIFEST.write_text(text, encoding="utf-8")
    back = MANIFEST.read_bytes()
    if count_leaks(back, needles_txt) or back.decode("utf-8") != text:
        sys.stderr.write("manifest re-read check failed\n")
        return 1
    print("%-36s %-12s %-11s %4s %8s %9s %6s %5s %6s %8s %9s"
          % ("figure", "size (in)", "pixels", "dpi", "pdf B", "png B", "labels", "snip",
             "tokens", "rerun==", "inspected"))
    for r in summary_rows:
        print("%-36s %-12s %-11s %4d %8d %9d %6d %5d %6d %8s %9s"
              % (r["figure"], r["size_in"], r["png_pixels"], r["dpi"], r["pdf_bytes"],
                 r["png_bytes"], r["labels_audited"], r["manuscript_snippets"],
                 r["printed_tokens"], r["rerun_byte_identical"], r["inspected"]))
    print("totals: %d labels, %d manuscript snippets, %d printed tokens; leak hits %d"
          % (totals["labels"], totals["snippets"], totals["tokens"], sum(scanned.values())))
    print("wrote %s (%d bytes, sha256 %s)" % (rel(MANIFEST), len(back), sha256(back)))
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == RUN_FLAG:
        child_main(sys.argv[2], sys.argv[3])
    else:
        sys.exit(main())
