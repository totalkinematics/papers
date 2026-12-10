"""Shared helpers for the Paper 13 figure scripts.

Paths are derived from this file, so the scripts run from any checkout. dog1 is read only at the
pinned commit, through `git show`, `git ls-tree` and `git archive`; nothing in the dog1 checkout is
touched. Every figure goes through `save()`, which wraps tk_plot_style.save_tk_fig and then checks
the PDF and PNG against the house rules (no soft masks or transparency, Inter only, exact pixel
size, white corners, no home-directory paths).
"""
import sys

sys.dont_write_bytecode = True

import os  # noqa: E402

for _key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_key, "1")
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

import matplotlib  # noqa: E402

matplotlib.use("Agg")   # file output only; a GUI backend can clamp a 600 dpi canvas to the screen size

import contextlib  # noqa: E402
import csv  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import tarfile  # noqa: E402
import tempfile  # noqa: E402
import zlib  # noqa: E402
from pathlib import Path  # noqa: E402

SRC_DIR = Path(__file__).resolve().parent
FIG_DIR = SRC_DIR.parent
DATA_DIR = FIG_DIR / "data"
PAPER_DIR = FIG_DIR.parent
PAPERS_DIR = PAPER_DIR.parent.parent
DESIGN_DIR = PAPERS_DIR / "_design_system"
PROJECTS_DIR = PAPERS_DIR.parent
DOG1_REPO = Path(os.environ.get("DOG1_REPO") or (PROJECTS_DIR / "dog1"))
COUNCIL_TSV = Path(os.environ.get("TK_COUNCIL_TSV")
                   or (PROJECTS_DIR.parent / "scratch" / "2026-12-07-tk-full-audit" / "council_scores.tsv"))
COUNCIL_TSV_LABEL = "scratch/2026-12-07-tk-full-audit/council_scores.tsv"

COMMIT = "27fecefc9ec78ef7d4d371b7d75dec090f9fc4c5"
SHORT = COMMIT[:7]
REPO = "dog1"
LICENCE = "original work; no licence file at the pinned commit"
ENV_PREFIX = ("OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "
              "NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1")

if str(DESIGN_DIR) not in sys.path:
    sys.path.insert(0, str(DESIGN_DIR))
import tk_plot_style as tk  # noqa: E402

P = tk.TK_PALETTE
T = tk.TK_PLATE_TONES
LW = tk.LINE_WIDTHS_PT
FS = tk.FONT_SIZES_PT


THIN_SPACE = "\u2009"


def num(value, decimals=None):
    """Write a number the way siunitx prints \\num with its default settings, so figure text matches
    the body text: the integer part is grouped in threes with a thin space only when it has five
    or more digits (130 083, but 4224 and 1461.2). `decimals` fixes the number of decimal places."""
    if decimals is None:
        if float(value) != int(value):
            raise ValueError("pass decimals for a non-integer value: %r" % (value,))
        text = str(int(value))
    else:
        text = "%.*f" % (decimals, value)
    sign = "-" if text.startswith("-") else ""
    whole, _, frac = text.lstrip("-").partition(".")
    if len(whole) >= 5:
        groups = []
        while whole:
            groups.insert(0, whole[-3:])
            whole = whole[:-3]
        whole = THIN_SPACE.join(groups)
    return sign + whole + ("." + frac if frac else "")


def command_for(script_name, python="python"):
    """Paper-relative command line recorded in the manifest and sidecars."""
    return "%s %s -B -W error::UserWarning figures/src/%s" % (ENV_PREFIX, python, script_name)


# --------------------------------------------------------------------------- leak patterns
def leak_patterns():
    """Byte patterns that must never appear in an output (assembled, never stored literally)."""
    pats = [("/" + "Users" + "/").encode(), ("/" + "home" + "/").encode()]
    name = Path.home().name
    if len(name) >= 4:
        pats.append(name.encode())
    return pats


def assert_no_leak(blob, what):
    if isinstance(blob, str):
        blob = blob.encode("utf-8")
    for pat in leak_patterns():
        if pat in blob:
            raise AssertionError("%s contains a home-directory path fragment" % what)


# --------------------------------------------------------------------------- pinned dog1 access
def git(*args, binary=False):
    res = subprocess.run(["git", "-C", str(DOG1_REPO), *args], check=True, capture_output=True)
    return res.stdout if binary else res.stdout.decode("utf-8")


def pinned_bytes(path):
    return git("show", "%s:%s" % (COMMIT, path), binary=True)


def pinned_text(path):
    return pinned_bytes(path).decode("utf-8").replace("\r\n", "\n")


def pinned_ls(prefix):
    return [p for p in git("ls-tree", "-r", "--name-only", COMMIT, "--", prefix).splitlines() if p]


def sha256_bytes(blob):
    return hashlib.sha256(blob).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


def source_record(path):
    return {"repo": REPO, "commit": COMMIT, "path": path, "sha256": sha256_bytes(pinned_bytes(path)),
            "licence": LICENCE}


def cite(path, line=None):
    return "%s@%s:%s%s" % (REPO, SHORT, path, "" if line is None else ":%d" % line)


def find_line(path, needle, start=1):
    """1-based line number of the first line at or after `start` containing `needle`."""
    for i, line in enumerate(pinned_text(path).split("\n"), start=1):
        if i >= start and needle in line:
            return i
    raise AssertionError("%r not found in %s" % (needle, cite(path)))


@contextlib.contextmanager
def pinned_tree(prefixes=("cad",)):
    """Extract the pinned commit's `prefixes` into a temporary directory under figures/ and put it
    first on sys.path. The directory and every module imported from it are removed on exit."""
    blob = git("archive", "--format=tar", COMMIT, "--", *prefixes, binary=True)
    tops = sorted({p.split("/")[0] for p in prefixes})
    with tempfile.TemporaryDirectory(dir=str(FIG_DIR), prefix=".pin-") as tmp:
        with tarfile.open(fileobj=io.BytesIO(blob)) as tf:
            tf.extractall(tmp, filter="data")
        sys.path.insert(0, tmp)
        try:
            yield Path(tmp)
        finally:
            sys.path.remove(tmp)
            for name in list(sys.modules):
                if name.split(".")[0] in tops:
                    del sys.modules[name]


# --------------------------------------------------------------------------- house style
def style():
    font_dir = os.environ.get("TK_FONT_DIR") or str(Path.home() / "Library" / "Fonts")
    family = tk.apply_tk_style(font_dir=font_dir, strict=True)
    if family != "Inter":
        raise RuntimeError("Inter is required for series figures")
    return family


def tool_versions():
    import matplotlib
    import numpy
    out = {"python": platform.python_version(), "numpy": numpy.__version__,
           "matplotlib": matplotlib.__version__, "tk_plot_style": tk.__version__}
    for mod in ("scipy", "trimesh", "cadquery", "PIL"):
        try:
            out[mod] = __import__(mod).__version__
        except ImportError:
            pass
    return out


# --------------------------------------------------------------------------- data files
def _fmt(v):
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, float):
        return repr(v)
    return "" if v is None else str(v)


def write_csv(path, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    for r in rows:
        w.writerow([_fmt(v) for v in r])
    text = buf.getvalue()
    assert_no_leak(text, Path(path).name)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_json(path, obj):
    text = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    assert_no_leak(text, Path(path).name)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- output checks
_STREAM = re.compile(rb"stream\r?\n")


def pdf_streams(data):
    """Yield the inflated content of every Flate stream in a PDF (best effort, no dependencies)."""
    for m in _STREAM.finditer(data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0:
            continue
        chunk = data[start:end]
        try:
            yield zlib.decompress(chunk)
        except zlib.error:
            try:
                yield zlib.decompressobj().decompress(chunk)
            except zlib.error:
                continue


def check_pdf(path):
    data = Path(path).read_bytes()
    report = {"bytes": len(data)}
    blobs = [data] + list(pdf_streams(data))
    for blob in blobs:
        for bad in (b"/SMask", b"/Transparency", b"/Type3", b"/Subtype /Type3"):
            if bad in blob:
                raise AssertionError("%s contains %s" % (Path(path).name, bad.decode()))
        for m in re.finditer(rb"/(CA|ca) ([0-9.]+)", blob):
            if float(m.group(2)) != 1.0:
                raise AssertionError("%s uses alpha %s" % (Path(path).name, m.group(2).decode()))
        assert_no_leak(blob, Path(path).name)
    fonts = sorted({m.group(1).decode() for blob in blobs for m in re.finditer(rb"/BaseFont /([A-Za-z0-9+_.-]+)", blob)})
    for f in fonts:
        if "Inter" not in f:
            raise AssertionError("%s embeds non-Inter font %s" % (Path(path).name, f))
    report["fonts"] = fonts
    report["images"] = len(re.findall(rb"/Subtype /Image", data))
    return report


def check_png(path, size_in, dpi):
    from PIL import Image
    with Image.open(path) as im:
        im.load()
        mode, size, info = im.mode, im.size, dict(im.info)
        text = dict(getattr(im, "text", {}) or {})
        corners = [im.getpixel(p) for p in ((0, 0), (size[0] - 1, 0), (0, size[1] - 1), (size[0] - 1, size[1] - 1))]
    want = (int(round(size_in[0] * dpi)), int(round(size_in[1] * dpi)))
    if mode != "RGB":
        raise AssertionError("%s is %s, not RGB" % (Path(path).name, mode))
    if size != want:
        raise AssertionError("%s is %s px, expected %s" % (Path(path).name, size, want))
    got_dpi = info.get("dpi", (0, 0))
    if abs(got_dpi[0] - dpi) > 0.5 or abs(got_dpi[1] - dpi) > 0.5:
        raise AssertionError("%s dpi %s, expected %d" % (Path(path).name, got_dpi, dpi))
    if any(c != (255, 255, 255) for c in corners):
        raise AssertionError("%s corners are not white: %s" % (Path(path).name, corners))
    for v in text.values():
        assert_no_leak(str(v), Path(path).name)
    assert_no_leak(Path(path).read_bytes(), Path(path).name)
    return {"px": list(size), "dpi": dpi, "mode": mode}


def save(fig, stem, dpi=tk.MIN_DPI):
    """Save <stem>.pdf and <stem>.png through the house writer, then check both files."""
    size_in = tuple(float(v) for v in fig.get_size_inches())
    tk.save_tk_fig(fig, FIG_DIR / stem, formats=("pdf", "png"), dpi=dpi)
    rep_pdf = check_pdf(FIG_DIR / ("%s.pdf" % stem))
    rep_png = check_png(FIG_DIR / ("%s.png" % stem), size_in, dpi)
    import matplotlib.pyplot as plt
    plt.close(fig)
    return {"pdf": rep_pdf, "png": rep_png, "size_in": list(size_in)}


def write_sidecar(stem, payload):
    write_json(FIG_DIR / ("%s.plate.json" % stem), payload)
