"""Build figures/figure_manifest.json for paper 13 (dog1 capstan-drive quadruped CAD and FE solvers).

Reads the eleven figure outputs, the two plate sidecars, figures/data, figures/src, the paper
sections and evidence files, the series design system, and the pinned dog1 commit through git.
It checks them and writes one file, figures/figure_manifest.json. Run it from the paper directory
after the figure scripts (run_order in the manifest lists the sequence).
"""
import sys

sys.dont_write_bytecode = True

import collections  # noqa: E402
import copy  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

import _common as C  # noqa: E402
from PIL import Image  # noqa: E402

tk = C.tk

# ==== PART 1: constants, pinned-source helpers, tex parsing, discrepancy records
SCHEMA = "tk-figure-manifest/1"
PAPER_ID = "tk2026p13"
CHECK_DATE = "2026-12-09"
MANIFEST = C.FIG_DIR / "figure_manifest.json"
CHECKED_OUTPUTS_DIGEST = "e4ed0e4addee52adb2ca957c37fc8ac37709e8fb80ea0c671716cdd9a4999e20"
COUNCIL_ROWS_SHA256 = "1104cebcd2c31085b8f0ec8e760af6b022130142ac5aa9f74edb51bc7be51ab3"
TIMING_FIELDS = ("timings_s", "t_instrumented_s", "t_committed_s", "wall_ms", "wall_s_this_run")
PLATE_WORD = "iso" + "metric"
MODEL_FRAGMENTS = ("cl" + "aude", "op" + "us", "gem" + "ini", "g" + "pt", "son" + "net", "ne" + "on")
STEMS = ["fig01_hero_cad_plate", "fig02_capstan_stage", "fig03_solver_pipeline", "fig04_sapcg_residuals",
         "fig05_pdas_contact", "fig06_refinement", "fig07_bore_slip", "fig08_gp_stress",
         "fig09_open_holds", "fig10_print_set", "fig11_review_rounds"]
PLATES = {"fig01_hero_cad_plate", "fig10_print_set"}
DPI = {s: (600 if s in PLATES else 300) for s in STEMS}
IMAGES = {s: (1 if s in PLATES else 0) for s in STEMS}
PRODUCERS = {
    "run_instrumented_fea.py": ["instrumented_run.json", "fig04_residuals.csv", "fig05_kkt.csv",
                                "fig05_reactions.csv", "fig05_solves.csv", "instrumented_run.log"],
    "probe_carrier_mesh.py": ["carrier_mesh.json"],
    "extract_data.py": ["extract_summary.json", "fig02_capstan.json", "fig06_refinement.csv",
                        "fig07_bore_slip.csv", "fig08_gp_stress.csv", "fig09_holds.csv", "fig09_side.csv",
                        "fig10_printset.csv", "fig11_scores.csv"],
}
STDOUT_FILES = {"instrumented_run.log": "standard output of run_instrumented_fea.py, redirected"}
PRODUCER_OF = {name: script for script, names in PRODUCERS.items() for name in names}
FIG_DIR, DATA_DIR, SRC_DIR, PAPER_DIR = C.FIG_DIR, C.DATA_DIR, C.SRC_DIR, C.PAPER_DIR


def _lines(text):
    out = text.replace("\r\n", "\n").split("\n")
    if out and out[-1] == "":
        out.pop()
    return out


# ---------------------------------------------------------------- pinned dog1 (git, read-only)
LS = [p for p in C.git("ls-tree", "-r", "--name-only", C.COMMIT).splitlines() if p]
LSSET = set(LS)
DIRS = set()
for _p in LS:
    _parts = _p.split("/")
    for _i in range(1, len(_parts)):
        DIRS.add("/".join(_parts[:_i]))
_RAW, _PL = {}, {}
CITED = {}


def raw(path):
    if path not in _RAW:
        if path not in LSSET:
            raise AssertionError("not tracked at the pinned commit: %s" % path)
        _RAW[path] = C.pinned_bytes(path)
    return _RAW[path]


def blob_sha(path):
    return C.sha256_bytes(raw(path))


def plines(path):
    if path not in _PL:
        _PL[path] = _lines(raw(path).decode("utf-8"))
    return _PL[path]


def nlines(path):
    return len(plines(path))


def fl(path, needle, start=1):
    lines = plines(path)
    for i in range(start - 1, len(lines)):
        if needle in lines[i]:
            CITED[path] = blob_sha(path)
            return i + 1
    raise AssertionError("needle not found in dog1 %s: %r" % (path, needle))


def d1(path, needle, start=1):
    return C.cite(path, fl(path, needle, start))


def d1r(path, needle_a, needle_b, start=1):
    a = fl(path, needle_a, start)
    b = fl(path, needle_b, a)
    return "%s@%s:%s:%d-%d" % (C.REPO, C.SHORT, path, a, b)


def d1f(path):
    """Whole-file citation of a tracked dog1 file."""
    CITED[path] = blob_sha(path)
    return C.cite(path)


def dec(path, def_needle):
    """Citation of the xfail decorator above a test (the decorator text itself is never copied)."""
    d = fl(path, def_needle)
    lines = plines(path)
    for i in range(d - 2, max(d - 16, 0) - 1, -1):
        s = lines[i].strip()
        if s.startswith("@") and "xfail" in s:
            return C.cite(path, i + 1)
    raise AssertionError("no xfail decorator above %s in %s" % (def_needle, path))


# ---------------------------------------------------------------- paper and design-system text
_PAPER, _DSL = {}, {}


def paper_lines(rel):
    if rel not in _PAPER:
        _PAPER[rel] = _lines((PAPER_DIR / rel).read_text(encoding="utf-8"))
    return _PAPER[rel]


def _find(lines, needle, start, what):
    for i in range(start - 1, len(lines)):
        if needle in lines[i]:
            return i + 1
    raise AssertionError("needle not found in %s: %r" % (what, needle))


def pc(rel, needle, start=1):
    return "%s:%d" % (rel, _find(paper_lines(rel), needle, start, rel))


def pcr(rel, needle_a, needle_b, start=1):
    a = _find(paper_lines(rel), needle_a, start, rel)
    return "%s:%d-%d" % (rel, a, _find(paper_lines(rel), needle_b, a, rel))


def ds_lines(name):
    if name not in _DSL:
        _DSL[name] = _lines((C.DESIGN_DIR / name).read_text(encoding="utf-8"))
    return _DSL[name]


def dsn(name, needle, start=1):
    return "_design_system/%s:%d" % (name, _find(ds_lines(name), needle, start, name))


SEC_DIR = PAPER_DIR / "sections"
TEX_FILES = sorted(p.name for p in SEC_DIR.glob("*.tex"))
assert len(TEX_FILES) == 9, TEX_FILES
TEX = {f: _lines((SEC_DIR / f).read_text(encoding="utf-8")) for f in TEX_FILES}


def tex_hits(needle, regex=False):
    pat = re.compile(needle) if regex else None
    out = []
    for f in TEX_FILES:
        for i, line in enumerate(TEX[f], 1):
            if (pat.search(line) if regex else needle in line):
                out.append("sections/%s:%d" % (f, i))
    return out


def tex_loc(ref):
    """'sections/<file>:<line>' -> (file, line)."""
    f, _, n = ref[len("sections/"):].rpartition(":")
    return f, int(n)


def brace_group(f, line_no, col):
    """Text of the brace group whose opening brace is at TEX[f][line_no-1][col]; may span lines."""
    depth, out, i, j = 0, [], line_no - 1, col
    while i < len(TEX[f]):
        s = TEX[f][i]
        while j < len(s):
            ch = s[j]
            if ch == "\\" and j + 1 < len(s):
                if depth >= 1:
                    out.append(s[j:j + 2])
                j += 2
                continue
            if ch == "%" and (j == 0 or s[j - 1] != "\\"):
                break
            if ch == "{":
                depth += 1
                if depth == 1:
                    j += 1
                    continue
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return "".join(out)
            out.append(ch)
            j += 1
        out.append(" ")
        i, j = i + 1, 0
    raise AssertionError("unbalanced braces from sections/%s:%d" % (f, line_no))


# ---------------------------------------------------------------- PDF info strings
_ESC = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f", b"(": b"(", b")": b")", b"\\": b"\\"}


def pdf_info_string(data, key):
    m = re.search(rb"/" + key + rb"\s*\(", data)
    if not m:
        return None
    i, depth, out = m.end(), 1, bytearray()
    while i < len(data):
        c = data[i:i + 1]
        if c == b"\\":
            nxt = data[i + 1:i + 2]
            if nxt in _ESC:
                out += _ESC[nxt]
                i += 2
                continue
            if nxt.isdigit():
                k = i + 1
                while k < min(i + 4, len(data)) and data[k:k + 1].isdigit():
                    k += 1
                out.append(int(data[i + 1:k], 8) & 0xFF)
                i = k
                continue
            i += 1
            continue
        if c == b"(":
            depth += 1
        elif c == b")":
            depth -= 1
            if depth == 0:
                break
        out += c
        i += 1
    return out.decode("latin-1")


# ---------------------------------------------------------------- discrepancy records
ITEMS = []
CAPTIONS = {}


def item(iid, figure, severity, summary, recommendation, tex=(), regex=(), cap_absent=(), locate=(),
         evidence=(), computed_open=None, **extra):
    """One flagged point between the sections and the figures or the repository. `open` stays true
    while the flagged text is unchanged; it does not by itself mean the text is wrong."""
    assert severity in ("fix", "check", "note"), severity
    assert not any(d["id"] == iid for d in ITEMS), iid
    needles = [{"needle": n, "hits": tex_hits(n)} for n in tex]
    needles += [{"needle": n, "regex": True, "hits": tex_hits(n, regex=True)} for n in regex]
    absent = [{"needle": n, "present": n in CAPTIONS[figure]} for n in cap_absent]
    locs = [{"needle": n, "hits": tex_hits(n)} for n in locate]
    stale = [d["needle"] for d in needles if not d["hits"]] + [d["needle"] for d in absent if d["present"]]
    live = len(needles) + len(absent) - len(stale)
    if needles or absent:
        open_ = live > 0
        basis = "tex needles"
    else:
        open_ = True
        basis = "stays open until an editor closes it"
    if computed_open is not None:
        open_ = bool(computed_open) and (open_ if (needles or absent) else True)
        basis = "computed" + (" and tex needles" if (needles or absent) else "")
    rec = {"id": iid, "figure": figure, "severity": severity, "open": open_, "open_basis": basis,
           "summary": summary, "recommendation": recommendation}
    if needles:
        rec["tex_needles"] = needles
    if absent:
        rec["caption_absent"] = absent
    if locs:
        rec["locators"] = locs
    rec["tex_stale_needles"] = stale
    if evidence:
        rec["evidence"] = list(evidence)
    rec.update(extra)
    ITEMS.append(rec)
    print("%-9s open=%-5s stale=%d" % (iid, open_, len(stale)))
    return rec
# ==== PART 1 END


# ==== PART 2: figure outputs, sidecars, tex blocks, data records and data checks
ES = C.read_json(DATA_DIR / "extract_summary.json")
RUN = C.read_json(DATA_DIR / "instrumented_run.json")
MESH = C.read_json(DATA_DIR / "carrier_mesh.json")
CAP = C.read_json(DATA_DIR / "fig02_capstan.json")
CSV = {p.name: C.read_csv(p) for p in sorted(DATA_DIR.glob("*.csv"))}
SRC_FILES = sorted(p.name for p in SRC_DIR.iterdir() if p.is_file())
SRC_TEXT = {n: (SRC_DIR / n).read_text(encoding="utf-8") for n in SRC_FILES}
DATA_FILES = sorted(p.name for p in DATA_DIR.iterdir())

# ---------------------------------------------------------------- rubric word lists (parsed, never copied)
RUB = ds_lines("visual_rubric.md")
_QUOTES = "\"'\u201c\u201d"


def _gt_line(head):
    i = _find(RUB, head, 1, "visual_rubric.md")
    for k in range(i, i + 4):
        if RUB[k].startswith("> "):
            return RUB[k][2:]
    raise AssertionError("no list line after %s" % head)


BANNED = [t.strip().strip(_QUOTES).strip() for t in _gt_line("**Banned lexicon (G4).**").split(",") if t.strip()]
_leak_line = RUB[_find(RUB, "**Leakage terms (G4).**", 1, "visual_rubric.md") - 1]
LEAK = [t.strip().strip(_QUOTES).strip() for t in _leak_line.split("**", 2)[2].strip().rstrip(".").split(",")
        if t.strip()]
EVIDENCE = [t.strip() for t in re.sub(r"\s*\([^)]*\)", "", _gt_line("**Evidence-required words")).split(",")
            if t.strip()]
assert (len(BANNED), len(LEAK), len(EVIDENCE)) == (35, 5, 13), (len(BANNED), len(LEAK), len(EVIDENCE))


def word_re(terms):
    return re.compile("|".join(r"(?<![\w-])%s(?![\w-])" % re.escape(t) for t in terms), re.I)


BANNED_RE, LEAK_RE, EVID_RE = word_re(BANNED), word_re(LEAK), word_re(EVIDENCE)
MODEL_RE = re.compile(r"\b(?:%s)\b" % "|".join(MODEL_FRAGMENTS), re.I)

# ---------------------------------------------------------------- series layout from the class file
_STY = "\n".join(ds_lines("tk_series.sty"))
TEXTWIDTH_IN = float(re.search(r"textwidth=([0-9.]+)in", _STY).group(1))
OUTSET_IN = float(re.search(r"\\setlength\\tkoutset\{([0-9.]+)in\}", _STY).group(1))
WIDE_IN = round(TEXTWIDTH_IN + 2 * OUTSET_IN, 6)
assert (TEXTWIDTH_IN, WIDE_IN) == (4.6, 6.5), (TEXTWIDTH_IN, WIDE_IN)

FLOATS = []
for _f in TEX_FILES:
    for _i, _line in enumerate(TEX[_f], 1):
        if _line.lstrip().startswith("%"):
            continue
        for _m in re.finditer(r"\\begin\{(figure\*?|tkplate)\}(?:\[([^\]]*)\])?", _line):
            FLOATS.append((_f, _i, _m.group(1), _m.group(2)))
assert len(FLOATS) == 11, FLOATS


# ---------------------------------------------------------------- scripts: helpers and data mentions
def helper_imports(name):
    return sorted(set(re.findall(r"^\s*(?:import|from)\s+(_[a-z]\w*)", SRC_TEXT[name], re.M)))


def helper_closure(name):
    seen, todo = set(), [name]
    while todo:
        for h in helper_imports(todo.pop()):
            if h not in seen:
                seen.add(h)
                todo.append(h + ".py")
    return sorted(h + ".py" for h in seen)


def data_mentioned(script):
    return [d for d in DATA_FILES if d in SRC_TEXT[script]]


def pinned_paths_in(text):
    return sorted({m.group(2).rstrip("./") for m in CIT_RE.finditer(text) if m.group(1) in (C.SHORT, C.COMMIT)})


CIT_RE = re.compile(r"dog1@([0-9a-f]{7,40}):([A-Za-z0-9_./\-]+?)(?::(\d+)(?:-(\d+))?)?(?![A-Za-z0-9_/\-]|\.\w)")

SHOWS = {
    "fig01_hero_cad_plate": (
        "Hero plate rendered from the committed CAD generator: an orthographic three-quarter view of the "
        "full stand-pose assembly at the 300.0 mm stand height (a), the front-left leg module with its "
        "carrier and everything it carries in a side view (b), and a section of drum B and small drum B "
        "through the rope plane at 1.2 times the scale of (b) (c). Five review tags mark the carrier, the "
        "distal front and rear links and drums A and B."),
    "fig02_capstan_stage": (
        "Capstan stage drawn from cad/parameters.py and sections of the committed small-drum STLs: (a) the "
        "large and small drums with the rope path, the 39.626 degree tangent-point angle and the 51.6 mm "
        "free strand; (b) strand tensions for the preload, working, hard-landing and slack-out states with "
        "the net large-drum torque; a side column gives the small-drum lengths."),
    "fig03_solver_pipeline": (
        "Flow diagram of the gate-wired FE pipeline in dog1 cad/: voxel meshes, SA-PCG solves, the PDAS "
        "contact stage with its bounded-QP fallback, and the gate checks. Drawn with matplotlib (dev/3)."),
    "fig04_sapcg_residuals": (
        "True and recursive relative residual against PCG iteration for the four instrumented SA-PCG "
        "solves on the carrier mesh (127 707 and 129 534 free DOF), against the 1e-9 tolerance."),
    "fig05_pdas_contact": (
        "(a) KKT residual against iteration for the contact solves: PDAS traces of the production solves "
        "and the L-BFGS-B and polish segments of the forced-fallback solves 4224 and 4225; (b) contact "
        "reaction against axial position for the governing c = 0.05 mm solve 3957 (filled) and the bonded "
        "c = 0 state of the same case, solve 4226 (hollow)."),
    "fig06_refinement": (
        "Capstan gap loss against element size h for the carrier (a) and the hip (b), with the active "
        "0.8 mm gate (vermilion dashed); open diamonds at h = 2.0 mm carry the 1.05 factor, and five "
        "points are transcribed from the evidence dossier."),
    "fig07_bore_slip": (
        "Drum B capstan gap loss against modeled bore clearance c, by location and boundary condition, "
        "with the 0.8 mm gate."),
    "fig08_gp_stress": (
        "Gauss-point stress values of the hip cases against the active 30 MPa von Mises, 15 MPa p99.5 and "
        "18 MPa sigma_xx gates and the superseded 15 MPa sigma_xx gate (slate dotted)."),
    "fig09_open_holds": (
        "Demand-to-capacity ratios of the twelve strict-xfail holds drawn from the eight-file test suite, "
        "with a side column of the six holds that have no ratio."),
    "fig10_print_set": (
        "Print set: the 28 parts of stl/manifest.csv rendered from the committed STLs at one scale "
        "(1:10 at 6.5 in) in an orthographic three-quarter view; a filled bluish-green dot marks the six "
        "parts docs/assembly.md clears to print and a hollow dark-slate dot the 22 held parts."),
    "fig11_review_rounds": (
        "Review scores by round (2 to 10) for Reviewers 1 to 3 of the dog1 cad-docs council slice, with "
        "finding counts beneath; the round-10 scores are drawn hollow as provisional."),
}
assert set(SHOWS) == set(STEMS)


# ---------------------------------------------------------------- per-figure checks
def check_sidecar(stem, size_in, px):
    path = FIG_DIR / ("%s.plate.json" % stem)
    sc = C.read_json(path)
    text = path.read_text(encoding="utf-8")
    assert sc["schema"] == "tk-plate/1" and sc["stem"] == stem
    for s in sc["sources"]:
        assert s["repo"] == C.REPO and s["commit"] == C.COMMIT and s["sha256"] == blob_sha(s["path"]), s["path"]
        CITED[s["path"]] = s["sha256"]
    assert sc["command"] == C.command_for(stem + ".py")
    assert "digital render" in sc["honesty"] and sc["hardware_status"].startswith("none")
    assert PLATE_WORD not in text.lower()
    out = sc["output"]
    assert out["dpi"] == DPI[stem] and out["px"] == px and abs(out["width_in"] - size_in[0]) < 1e-6 \
        and abs(out["height_in"] - size_in[1]) < 1e-6, out
    checks = ["%d sources, each sha256 equal to the pinned blob" % len(sc["sources"]),
              "honesty names a digital render; hardware_status none",
              "output size, dpi and pixels equal the measured files", "command equals the recorded command"]
    if stem == "fig01_hero_cad_plate":
        assert len(sc["callouts"]) <= 6 and "693ZZ" in sc["not_drawn"]
        assert len(sc["review_tags"]["tags"]) == 5 and set(sc["scale_bars"]) <= {"b", "c"}
        assert sc["camera"]["a"]["direction"] == [1.0, -1.0, 0.6]
        assert all(sc["camera"][k]["direction"] == [0.0, 1.0, 0.0] for k in sc["scale_bars"])
        assert sc["pose"]["stand_height_mm"] == 300.0
        checks += ["%d callouts (cap 6)" % len(sc["callouts"]), "not_drawn lists the 693ZZ bearing",
                   "5 review tags", "scale bars on the principal side views (b) and (c) only",
                   "view (a) direction [1, -1, 0.6]", "stand pose 300.0 mm"]
    else:
        rows = CSV["fig10_printset.csv"]
        by_part = {r["part"]: r for r in rows}
        assert sc["data"]["path"] == "figures/data/fig10_printset.csv"
        assert sc["data"]["sha256"] == C.sha256_file(DATA_DIR / "fig10_printset.csv")
        assert sc["data"]["manifest_sha256"] == blob_sha("stl/manifest.csv") == ES["fig10"]["manifest_sha256"]
        assert sc["camera"]["direction"] == [1.0, -1.0, 0.6] and sc["camera"]["ratio"] == "1:10"
        assert len(sc["parts"]) == len(rows) == 28
        for p in sc["parts"]:
            assert p["stl_sha256"] == by_part[p["part"]]["stl_sha256"] == blob_sha(by_part[p["part"]]["stl"])
        assert sorted(sc["status"]["cleared"]) == sorted(ES["fig10"]["cleared"]) and sc["status"]["held_count"] == 22
        checks += ["data path and sha256 equal figures/data/fig10_printset.csv",
                   "manifest_sha256 equals the pinned stl/manifest.csv blob and extract_summary.json",
                   "28 parts, each stl_sha256 equal to the CSV row and the pinned blob",
                   "view direction [1, -1, 0.6], ratio 1:10", "6 cleared parts, 22 held"]
    return {"path": "figures/%s.plate.json" % stem, "sha256": C.sha256_file(path), "bytes": path.stat().st_size,
            "checks": checks}


def tex_block(stem):
    inc = tex_hits(r"\\(?:includegraphics|tkwidegraphic)(?:\[[^\]]*\])?\{figures/%s(?:\.pdf)?\}" % re.escape(stem),
                   regex=True)
    assert len(inc) == 1, (stem, inc)
    f, n = tex_loc(inc[0])
    inc_line = TEX[f][n - 1].strip()
    before = [fl_ for fl_ in FLOATS if fl_[0] == f and fl_[1] <= n]
    assert before and n - before[-1][1] <= 4, (stem, before)
    flt = before[-1]
    number = FLOATS.index(flt) + 1
    rec = {"file": "sections/%s" % f, "float": "sections/%s:%d" % (f, flt[1]), "environment": flt[2],
           "placement": flt[3], "include": inc[0], "include_markup": inc_line}
    prev = TEX[f][flt[1] - 2] if flt[1] >= 2 else ""
    m = re.search(r"\\IfFileExists\{([^}]*)\}", prev)
    rec["if_file_exists"] = ({"line": "sections/%s:%d" % (f, flt[1] - 1), "tests": m.group(1)} if m else None)
    cap_line = next(k for k in range(n, n + 6) if "\\caption{" in TEX[f][k - 1])
    col = TEX[f][cap_line - 1].index("\\caption{") + len("\\caption")
    cap = re.sub(r"\s+", " ", brace_group(f, cap_line, col)).strip()
    CAPTIONS[stem] = cap
    lab = [k for k in range(n, n + 9) if ("\\label{fig:%s}" % stem) in TEX[f][k - 1]]
    assert len(lab) == 1, (stem, lab)
    refs = tex_hits(r"\\(?:[cC]ref|ref|autoref|pageref)\{[^}]*fig:%s[^}]*\}" % re.escape(stem), regex=True)
    rec.update({
        "caption": {"line": "sections/%s:%d" % (f, cap_line), "sha256": C.sha256_bytes(cap.encode("utf-8")),
                    "characters": len(cap), "caption_start": cap[:160],
                    "fragile_commands": [c for c in ("\\footnote", "\\newline", "\\\\", "\\vspace", "\\textcolor",
                                                     "\\color{") if c in cap],
                    "banned_lexicon_hits": sorted({mm.group(0).lower() for mm in BANNED_RE.finditer(cap)})},
        "label": "sections/%s:%d" % (f, lab[0]), "refs": refs, "printed_number": number})
    return rec, inc_line


def print_block(stem, size_in, min_pt, inc_line):
    w = size_in[0]
    if "\\tkwidegraphic" in inc_line:
        now_w = WIDE_IN
    else:
        m = re.search(r"width=\\(linewidth|textwidth|columnwidth)", inc_line)
        now_w = TEXTWIDTH_IN if m else None
    assert now_w is not None, inc_line
    rec = {"native_width_in": w, "include_width_in_now": now_w, "scale_now": round(now_w / w, 4),
           "min_text_pt_now": round(min_pt * now_w / w, 2)}
    if abs(w - WIDE_IN) < 1e-6:
        if stem in PLATES:
            markup = ["\\begin{tkplate}[t]", "\\tkwidegraphic{figures/%s.pdf}" % stem, "\\caption{...}",
                      "\\label{fig:%s}" % stem, "\\end{tkplate}"]
        else:
            markup = ["\\tkwidegraphic{figures/%s.pdf}" % stem]
        rec.update({"recommended_width_in": WIDE_IN, "recommended_scale": 1.0, "min_text_pt_recommended": min_pt,
                    "recommended_markup": markup})
    else:
        assert abs(w - TEXTWIDTH_IN) < 1e-6, (stem, w)
        rec.update({"recommended_width_in": TEXTWIDTH_IN, "recommended_scale": 1.0,
                    "min_text_pt_recommended": min_pt, "recommended_markup": ["unchanged"]})
    return rec


FIGREC = {}
for stem in STEMS:
    pdf, png = FIG_DIR / ("%s.pdf" % stem), FIG_DIR / ("%s.png" % stem)
    pdata = pdf.read_bytes()
    boxes = {tuple(float(v) for v in b.decode().split())
             for b in re.findall(rb"/MediaBox\s*\[\s*([-0-9.\s]+?)\s*\]", pdata)}
    assert len(boxes) == 1, (stem, boxes)
    box = boxes.pop()
    assert box[0] == 0.0 and box[1] == 0.0, box
    pages = len(re.findall(rb"/Type\s*/Page\b", pdata))
    assert pages == 1, (stem, pages)
    rep = C.check_pdf(pdf)
    assert rep["images"] == IMAGES[stem], (stem, rep["images"])
    creator, producer = pdf_info_string(pdata, b"Creator"), pdf_info_string(pdata, b"Producer")
    assert creator and creator.startswith("tk_plot_style"), creator
    tf = [float(m.group(1)) for s in C.pdf_streams(pdata) for m in re.finditer(rb"/F\d+ ([0-9.]+) Tf", s)]
    assert tf and min(tf) >= 7.0, (stem, min(tf) if tf else None)
    size_true = (box[2] / 72.0, box[3] / 72.0)
    size_in = [round(size_true[0], 6), round(size_true[1], 6)]
    with Image.open(png) as im:
        dpi = im.info.get("dpi", (0, 0))
    assert round(dpi[0]) == DPI[stem] and round(dpi[1]) == DPI[stem], (stem, dpi)
    prep = C.check_png(png, size_true, DPI[stem])
    tex, inc_line = tex_block(stem)
    rec = {
        "stem": stem, "printed_number": tex["printed_number"], "shows": SHOWS[stem],
        "pdf": {"path": "figures/%s.pdf" % stem, "sha256": C.sha256_bytes(pdata), "bytes": len(pdata),
                "mediabox_pt": [box[2], box[3]], "size_in": size_in, "pages": pages, "fonts": rep["fonts"],
                "images": rep["images"], "creator": creator, "producer": producer, "min_text_pt": min(tf),
                "checks": "one page, one MediaBox at the origin, Inter only, no transparency or Type 3 fonts, "
                          "no home-directory fragments, text at or above 7 pt"},
        "png": {"path": "figures/%s.png" % stem, "sha256": C.sha256_file(png), "bytes": png.stat().st_size,
                "px": prep["px"], "dpi": DPI[stem], "mode": prep["mode"],
                "checks": "RGB, pixel size equal to the PDF size at the stated dpi, white corners"},
    }
    if stem in PLATES:
        rec["sidecar"] = check_sidecar(stem, size_in, prep["px"])
    script = "%s.py" % stem
    data_in = data_mentioned(script)
    cited = set()
    for d in data_in:
        cited.update(pinned_paths_in((DATA_DIR / d).read_text(encoding="utf-8")))
    if stem in PLATES:
        cited.update(s["path"] for s in C.read_json(FIG_DIR / ("%s.plate.json" % stem))["sources"])
    rec["script"] = {"path": "figures/src/%s" % script, "helpers": helper_closure(script),
                     "command": C.command_for(script), "data_inputs": ["figures/data/%s" % d for d in data_in],
                     "dog1_sources": sorted(cited)}
    rec["tex"] = tex
    rec["print"] = print_block(stem, size_in, min(tf), inc_line)
    FIGREC[stem] = rec
assert sorted(r["printed_number"] for r in FIGREC.values()) == list(range(1, 12))

# ---------------------------------------------------------------- data checks
_S = {int(r["solve_id"]): r for r in CSV["fig05_solves.csv"]}
_K = CSV["fig05_kkt.csv"]
_R = CSV["fig05_reactions.csv"]
_sap = [(s["nfr"], s["nrhs"], s["iterations"]) for s in RUN["sapcg"]]
assert _sap == [(129534, 2, 97), (127707, 4, 98), (127707, 14, 98), (127707, 14, 99)], _sap
assert all(s["parity_bitwise"] for s in RUN["sapcg"])
_relf = [v for s in RUN["sapcg"] for v in s["rel_final"]]
assert max(_relf) <= 1e-9
_ct = RUN["contact"]
assert (_ct["production_solves"], _ct["all_solves"], _ct["paths"], _ct["production_fallbacks"],
        _ct["production_max_pdas_iterations"], _ct["production_all_converged"]) == \
    (4224, 4227, {"pdas": 4224, "fallback": 2, "direct": 1}, 0, 7, True), _ct
assert (_ct["parity"]["calls"], _ct["parity"]["parity_checked"], _ct["parity"]["parity_fail"]) == (4227, 267, 0)
_gv, _ex = RUN["governing"], RUN["extras"]
assert _gv["c0.05"]["solve_id"] == 3957 and _gv["c0.025"]["solve_id"] == 3751
assert (_ex["forced_fallback_c0.05"]["sid"], _ex["forced_fallback_c0.05"]["source_solve_id"]) == (4224, 3957)
assert (_ex["forced_fallback_c0.025"]["sid"], _ex["forced_fallback_c0.025"]["source_solve_id"]) == (4225, 3751)
assert (_ex["bonded_c0_state_of_c0.05"]["sid"], _ex["bonded_c0_state_of_c0.05"]["source_solve_id"],
        _ex["bonded_c0_state_of_c0.05"]["gap_mm"]) == (4226, 3957, 0.0)
assert RUN["anomalies"] == [] and RUN["commit"] == C.COMMIT
assert RUN["source_sha256"] == blob_sha("cad/build_carrier.py")
assert (MESH["commit"], MESH["elements"], MESH["dof_total"], sorted(MESH["sapcg_free_dof"]), MESH["odd_cols"]) == \
    (C.COMMIT, 34369, 130083, [127707, 129534], 0), MESH
assert len(_S) == 4227
for _a, _b in ((4224, 3957), (4225, 3751)):
    assert _S[_a]["gap_loss_b_mm"] == _S[_b]["gap_loss_b_mm"] and _S[_a]["gap_loss_a_mm"] == _S[_b]["gap_loss_a_mm"]
assert _S[4226]["path"] == "direct"
_prod = [r for sid, r in _S.items() if sid < 4224]
_pinned = [r for r in _prod if r["bc"] == "static_pinned"]
assert len(_pinned) == 1056 and all(r["path"] == "pdas" and r["converged"] == "1" for r in _pinned)
_phases = collections.Counter(r["phase"] for r in _K)
assert set(_phases) == {"pdas", "lbfgsb", "polish"}, _phases
assert {int(r["solve_id"]) for r in _K if r["phase"] != "pdas"} <= {4224, 4225}
assert not any(r["solve_id"] == "4226" for r in _K)


def _rmap(sid):
    return {(r["beam"], r["i1"], r["i2"]): float(r["reaction_n"]) for r in _R if r["solve_id"] == str(sid)}


if all(_rmap(a) for a in (4224, 4225)):
    _d = []
    for _a, _b in ((4224, 3957), (4225, 3751)):
        _ma, _mb = _rmap(_a), _rmap(_b)
        assert set(_ma) == set(_mb)
        _d += [abs(_ma[k] - _mb[k]) for k in _ma]
    FORCED_DR = max(_d)
    assert FORCED_DR <= 1e-5, FORCED_DR
    FORCED_DR_NOTE = "max |reaction difference| over the forced-fallback pairs (N)"
else:
    FORCED_DR, FORCED_DR_NOTE = None, "forced-fallback reactions are not in fig05_reactions.csv"
_top = max(_prod, key=lambda r: float(r["gap_loss_b_mm"]))
assert int(_top["solve_id"]) == 3696, _top["solve_id"]
FIG05 = {"solves": len(_S), "production_static_pinned_solves": len(_pinned),
         "kkt_rows_by_phase": dict(sorted(_phases.items())),
         "forced_fallback_pairs": [[4224, 3957], [4225, 3751]],
         "forced_fallback_gap_loss": "string-equal to the source solve (B and A drums)",
         "forced_fallback_max_reaction_difference_n": FORCED_DR, "forced_fallback_note": FORCED_DR_NOTE,
         "largest_production_gap_loss": {"solve_id": 3696, "family": _top["family"], "og": _top["og"],
                                         "bc": _top["bc"], "gap_mm": float(_top["gap_mm"]),
                                         "gap_loss_b_mm": float(_top["gap_loss_b_mm"])},
         "governing": {"c0.05": 3957, "c0.025": 3751}}

for _name in ("fig06_refinement.csv", "fig07_bore_slip.csv"):
    for _r in CSV[_name]:
        if _r["rerun_mm"]:
            assert abs(float(_r["value_mm"]) - float(_r["rerun_mm"])) <= 5e-4, (_name, _r)
_f6 = CSV["fig06_refinement.csv"]
_f6_paper = [r for r in _f6 if r["source_kind"] == "paper-evidence"]
assert len(_f6) == 40 and len(_f6_paper) == 5
_f7 = CSV["fig07_bore_slip.csv"]
_f7_unplotted = [r for r in _f7 if r["plotted"] == "0"]
assert len(_f7) == 14 and len(_f7_unplotted) == 1 and _f7_unplotted[0]["source_kind"] == "recomputed"
_f10 = CSV["fig10_printset.csv"]
assert len(_f10) == 28 and sum(int(r["qty"]) for r in _f10) == 53 == ES["fig10"]["qty"]
assert sorted(r["part"] for r in _f10 if r["cleared"] == "1") == sorted(ES["fig10"]["cleared"])
assert len(ES["fig10"]["cleared"]) == 6
_vol = round(sum(float(r["volume_cm3"]) * int(r["qty"]) for r in _f10), 1)
assert abs(_vol - ES["fig10"]["volume_cm3"]) < 0.05 and abs(_vol - 4329.4) < 0.05, _vol
for _r in _f10:
    assert blob_sha(_r["stl"]) == _r["stl_sha256"] and blob_sha(_r["step"]) == _r["step_sha256"], _r["part"]
_f11 = CSV["fig11_scores.csv"]
assert len(_f11) == 27
R10 = {r["seat"]: {"score": int(r["score"]), "minor": int(r["minor"])} for r in _f11 if r["round"] == "10"}
T6_ROW = re.compile(r"^\s*R(\d+)\*?\s*&\s*\\texttt\{([0-9a-f]+)\}\s*&(.*?)&(.*?)&(.*?)&")
T6_ROWS, T6_MISMATCH = [], []
_csv_score = {(int(r["round"]), r["seat"]): int(r["score"]) for r in _f11}
for _i, _line in enumerate(TEX["08_appendices.tex"], 1):
    _m = T6_ROW.match(_line)
    if not _m:
        continue
    T6_ROWS.append("sections/08_appendices.tex:%d" % _i)
    for _k, _cell in enumerate(_m.groups()[2:5], 1):
        _sm = re.search(r"\\num\{(\d+)\}", _cell)
        _tex_score = int(_sm.group(1)) if _sm else None
        _key = (int(_m.group(1)), "Reviewer %d" % _k)
        if _key in _csv_score and _csv_score[_key] != _tex_score:
            T6_MISMATCH.append([_key[0], _key[1], _csv_score[_key], _tex_score])
assert ES["commit"] == C.COMMIT
assert (ES["fig06"]["carrier_drop_pct"]["min"], ES["fig06"]["carrier_drop_pct"]["max"]) == (18.4, 21.3)
assert len(ES["fig09"]["strict_xfail_inventory"]) == 12 and len(ES["fig09"]["not_shown"]) == 2
assert ES["fig11"]["rows_sha256"] == COUNCIL_ROWS_SHA256 and ES["fig11"]["rows_read"] == 27
SEAT_MAP_PRESENT = "seat_map" in ES["fig11"]


# ---------------------------------------------------------------- data records and pinned-blob walk
def timing_paths(obj, prefix=""):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = "%s.%s" % (prefix, k) if prefix else k
            if k in TIMING_FIELDS:
                out.append(p)
            else:
                out += timing_paths(v, p)
    elif isinstance(obj, list):
        seen = []
        for v in obj:
            for p in timing_paths(v, prefix + "[]"):
                if p not in seen:
                    seen.append(p)
        out += seen
    return out


BLOB_CHECKS = collections.Counter()


def walk_blobs(obj, where):
    if isinstance(obj, dict):
        if obj.get("repo") == C.REPO and "path" in obj and "sha256" in obj:
            assert obj["sha256"] == blob_sha(obj["path"]), (where, obj["path"])
            assert obj.get("commit", C.COMMIT) == C.COMMIT
            CITED[obj["path"]] = obj["sha256"]
            BLOB_CHECKS[where] += 1
        for pk, sk in (("stl", "sha256"), ("stl", "stl_sha256"), ("step", "step_sha256")):
            if isinstance(obj.get(pk), str) and sk in obj and obj[pk] in LSSET:
                assert obj[sk] == blob_sha(obj[pk]), (where, obj[pk])
                CITED[obj[pk]] = obj[sk]
                BLOB_CHECKS[where] += 1
        for v in obj.values():
            walk_blobs(v, where)
    elif isinstance(obj, list):
        for v in obj:
            walk_blobs(v, where)


for _n in DATA_FILES:
    if _n.endswith(".json"):
        walk_blobs(C.read_json(DATA_DIR / _n), "figures/data/" + _n)
for _s in PLATES:
    walk_blobs(C.read_json(FIG_DIR / ("%s.plate.json" % _s)), "figures/%s.plate.json" % _s)
for _r in _f10:
    CITED[_r["stl"]] = _r["stl_sha256"]
    CITED[_r["step"]] = _r["step_sha256"]
BLOB_CHECKS["figures/data/fig10_printset.csv"] += 2 * len(_f10)
CITED["cad/build_carrier.py"] = blob_sha("cad/build_carrier.py")


def data_record(name):
    p = DATA_DIR / name
    b = p.read_bytes()
    producer = PRODUCER_OF[name]
    if name not in STDOUT_FILES:
        assert name in SRC_TEXT[producer], (name, producer)
    consumers = [s for s in SRC_FILES if s not in (producer, "build_manifest.py") and name in SRC_TEXT[s]]
    rec = {"path": "figures/data/" + name, "bytes": len(b), "sha256": C.sha256_bytes(b),
           "producer": "figures/src/" + producer, "consumers": ["figures/src/" + s for s in consumers]}
    if name.endswith(".csv"):
        rows = CSV[name]
        rec["rows"] = len(rows)
        rec["columns"] = list(rows[0].keys())
        if "source_kind" in rec["columns"]:
            rec["source_kind"] = dict(sorted(collections.Counter(r["source_kind"] for r in rows).items()))
        rec["fields_that_vary"] = [c for c in rec["columns"] if c in TIMING_FIELDS]
    elif name.endswith(".json"):
        obj = C.read_json(p)
        rec["keys"] = sorted(obj)
        rec["fields_that_vary"] = timing_paths(obj)
    else:
        rec["lines"] = len(_lines(b.decode("utf-8")))
        rec["fields_that_vary"] = ["elapsed-time prefix of every line", "committed solve times"]
    if name in STDOUT_FILES:
        rec["note"] = STDOUT_FILES[name]
    if BLOB_CHECKS.get(rec["path"]):
        rec["pinned_sha256_checks"] = BLOB_CHECKS[rec["path"]]
    return rec


DATA_RECORDS = [data_record(n) for n in DATA_FILES]
# ==== PART 2 END



# ==== PART 3: discrepancy items, provenance blocks, cross-checks and the write
import ast  # noqa: E402

DS_SPEC, DS_RUB, DS_STY, DS_TK = "cad_plate_spec.md", "visual_rubric.md", "tk_series.sty", "tk_plot_style.py"
BC, BH, PAR, TA = "cad/build_carrier.py", "cad/build_hip.py", "cad/parameters.py", "tests/test_audit_20261207_cad.py"
DEC, ASM, GAIT, EXP = "docs/decisions.md", "docs/assembly.md", "firmware/src/gait.cpp", "cad/export_all.py"
DOSS, PLAN, CARBON = "evidence/dossier.md", "outlines/design_plan.md", "evidence/carbon_audit.md"
assert [s[:5] for s in STEMS] == ["fig%02d" % i for i in range(1, 12)]
F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11 = STEMS
SC01, SC10 = "figures/%s.plate.json" % F01, "figures/%s.plate.json" % F10
S01, S10 = C.read_json(FIG_DIR / ("%s.plate.json" % F01)), C.read_json(FIG_DIR / ("%s.plate.json" % F10))
_SOLVE = "def _solve_monolithic_4beam_unilateral("
_S0 = fl(BC, _SOLVE)
MIN_PT = min(FIGREC[s]["pdf"]["min_text_pt"] for s in STEMS)
SCALE_NOW = round(TEXTWIDTH_IN / WIDE_IN, 4)
PT_NOW = round(MIN_PT * TEXTWIDTH_IN / WIDE_IN, 2)
_F8CSV = [n for n in CSV if n.startswith("fig08_")]
assert len(_F8CSV) == 1, _F8CSV
_F8CSV = _F8CSV[0]


def src_line(script, needle):
    return "figures/src/%s:%d" % (script, _find(_lines(SRC_TEXT[script]), needle, 1, script))


def line_of(cite):
    return int(cite.rsplit(":", 1)[1])


# ---------------------------------------------------------------- items that concern every figure
_native_wide = [s for s in STEMS if abs(FIGREC[s]["print"]["native_width_in"] - WIDE_IN) < 1e-6]
_shrunk = [s for s in STEMS if FIGREC[s]["print"]["scale_now"] < 1.0]
assert F04 not in _native_wide and len(_native_wide) == 10, _native_wide
item("all/1", "all", "fix",
     "%d of the 11 figures are drawn %.1f in wide and the sections include them at \\linewidth (%.1f in), so they "
     "print at %.1f %% of their size and their smallest text, %.1f pt in the files, prints at %.2f pt, under the "
     "%d pt house minimum for ticks and legends." % (len(_native_wide), WIDE_IN, TEXTWIDTH_IN, 100 * SCALE_NOW,
                                                     MIN_PT, PT_NOW, tk.FONT_SIZES_PT["tick"]),
     "Set each %.1f in figure with \\tkwidegraphic{figures/<stem>.pdf}, which places it at \\tkwidewidth "
     "(%.1f in, \\textwidth plus two \\tkoutset); wrap the two plates in \\begin{tkplate}[t] ... \\end{tkplate}; "
     "leave fig04, drawn %.1f in wide, as it is. Captions stay %.1f in wide. The print block of each figure gives "
     "the markup." % (WIDE_IN, WIDE_IN, TEXTWIDTH_IN, TEXTWIDTH_IN),
     regex=[r"\\includegraphics\[width=\\linewidth\]\{figures/(?!fig04_)fig\d\d_"],
     evidence=[dsn(DS_STY, "textwidth=4.6in,hcentering,%"), dsn(DS_STY, "\\setlength\\tkoutset{"),
               dsn(DS_STY, "\\setlength\\tkwidewidth{"), dsn(DS_STY, "\\newcommand\\tkwidegraphic[2][]"),
               dsn(DS_STY, "\\newenvironment{tkplate}[1][tbp]"), dsn(DS_STY, "Captions stay on 4.6in."),
               dsn(DS_SPEC, "The width is exactly 4.6 in or 6.5 in"), dsn(DS_SPEC, "scaling a plate in LaTeX"),
               dsn(DS_TK, "FONT_SIZES_PT = {")],
     includes_at_linewidth=[FIGREC[s]["tex"]["include"] for s in _shrunk])
item("all/2", "all", "fix",
     "The sections spell the accent colour \"vermillion\"; the house palette, which the figures use, names it "
     "\"vermilion\".",
     "Write \"vermilion\" wherever the text names the colour.",
     tex=["vermillion"], evidence=[dsn(DS_TK, '"vermilion": "#C4572A"')])
_guard = {s: FIGREC[s]["tex"]["if_file_exists"] for s in STEMS if FIGREC[s]["tex"]["if_file_exists"]}
item("all/3", "all", "check",
     "%d figure floats sit inside \\IfFileExists, and the text says figures are omitted unless generated by a "
     "dedicated instrumented run. The files are now in figures/ and their scripts are in the run order. "
     "\\IfFileExists looks a path up through the TeX input path and the working directory, not through "
     "\\graphicspath, so a guard can drop a figure that \\includegraphics would find." % len(_guard),
     "Drop the guards and the sentence about omission, or make each guard test the path that its include resolves.",
     tex=["omitted unless generated by a dedicated instrumented run"], locate=[r"\IfFileExists"],
     evidence=[dsn(DS_STY, "\\graphicspath{{./}{figures/}{../figures/}}")], guarded_figures=_guard)
for _s in (F06, F07):
    assert "Capstan gap loss (mm)" in SRC_TEXT[_s + ".py"], _s
item("all/4", "all", "check",
     "The sections call the plotted quantity \"landing deflection\"; fig06 and fig07 label it \"Capstan gap loss "
     "(mm)\", the name dog1 uses for the quantity it gates at 0.80 times the capstan running gap.",
     "Use one name in the text and the figures, or define landing deflection as the capstan gap loss where the "
     "gate is introduced.",
     tex=["landing deflection"],
     evidence=[d1(BC, "lim = 0.80 * P.CAPSTAN_RUNNING_GAP"), d1(DEC, "**Ungrounded core-footprint bonded"),
               d1(DEC, "**12x M4 DIN 125 washer-pad BCs"), d1(DEC, "**Physical pitch-boss-anchored FBD"),
               src_line(F06 + ".py", "Capstan gap loss (mm)"), src_line(F07 + ".py", "Capstan gap loss (mm)")])
assert "centre distance" in SRC_TEXT[F02 + ".py"] and "Modeled bore clearance" in SRC_TEXT[F07 + ".py"]
item("all/5", "all", "note",
     "The sections mix American and British spellings (\"modeled\", \"centre\"). The figure labels follow the "
     "sections word for word: fig02 writes centre distance and fig07 writes modeled bore clearance.",
     "If the series settles on one spelling, change these two labels in the fig02 and fig07 scripts with the text.",
     tex=["modeled"], locate=["centre"],
     evidence=[src_line(F02 + ".py", "centre distance"), src_line(F07 + ".py", "Modeled bore clearance")])
_plan = pcr(PLAN, "| fig01 hero plate |", "| fig11 review rounds |")
_pa, _pb = (int(x) for x in _plan.rsplit(":", 1)[1].split("-"))
_prows = paper_lines(PLAN)[_pa - 1:_pb]
assert any("6.875 in" in r for r in _prows) and any("3.25 in" in r for r in _prows)
item("all/6", "all", "note",
     "The design plan sizes the figures at 6.875 in and 3.25 in. The plate spec allows exactly 4.6 in or 6.5 in, and "
     "the figures follow the spec: fig04 is 4.6 in wide and the other ten 6.5 in.",
     "Update the width column of the plan if the plan stays with the paper.",
     evidence=[_plan, dsn(DS_SPEC, "The width is exactly 4.6 in or 6.5 in")])
_pn = {s: FIGREC[s]["printed_number"] for s in STEMS}
item("all/7", "all", "note",
     "fig08 is placed ahead of fig07 in the sections, so for these two figures the file stem and the printed figure "
     "number differ. Stems are not printed, so readers see consecutive numbers.",
     "None needed; the manifest records the printed number of every figure.",
     locate=["figures/" + F08, "figures/" + F07], computed_open=_pn[F08] < _pn[F07], printed_numbers=_pn)
_hon = tex_hits("tkhonesty") + tex_hits("\\tkhardwarestatement")
_main = sorted(str(p.relative_to(PAPER_DIR)) for d in (PAPER_DIR, PAPER_DIR / "latex") for p in d.glob("*.tex"))
_main_hon = [m for m in _main if "tkhardwarestatement" in (PAPER_DIR / m).read_text(encoding="utf-8")]
item("all/8", "all", "check",
     "None of the %d section files opens the tkhonesty box with \\tkhardwarestatement, which the rubric requires "
     "before section 1, and %s." % (len(TEX_FILES), "the paper has no main .tex file yet" if not _main else
                                    "the main file (%s) %s" % (", ".join(_main),
                                                               "carries it" if _main_hon else "does not either")),
     "Open the main file with \\begin{tkhonesty}\\tkhardwarestatement\\end{tkhonesty} before section 1.",
     computed_open=not _hon and not _main_hon, honesty_box_hits=_hon, main_tex_files=_main,
     evidence=[dsn(DS_RUB, "| G6 | Honesty |"), dsn(DS_SPEC, "Every paper also carries the `tkhonesty` box"),
               dsn(DS_STY, "\\newtcolorbox{tkhonesty}"), dsn(DS_STY, "\\newcommand\\tkhardwarestatement"),
               dsn(DS_STY, "\\begin{tkhonesty}\\tkhardwarestatement\\end{tkhonesty}")])

# ---------------------------------------------------------------- fig01 hero plate
item("fig01/1", F01, "fix",
     "The fig01 caption calls the plate a render of the committed CAD generator and says that no part has been "
     "ordered, printed, machined or assembled, but it does not contain the words \"digital render\", which every "
     "plate caption must carry.",
     "Change \"This is a render of the committed CAD generator\" to \"Digital render of the committed CAD "
     "generator\" and add \"Not a photograph\", as hero captions do. The sidecar honesty field has the wording.",
     tex=["This is a render of the committed CAD generator"], cap_absent=["digital render"],
     evidence=[dsn(DS_SPEC, 'contains the words "digital render"'), dsn(DS_SPEC, "Hero plates add:"),
               dsn(DS_SPEC, "**Hero captions** add"), dsn(DS_SPEC, '12. The caption contains "digital render"'),
               dsn(DS_RUB, "| G6 | Honesty |"), SC01 + "#honesty"])
item("fig01/2", F01, "fix",
     "The fig01 caption gives a stand height of 292.960 mm, the value the sections report for the sim.model --check "
     "run. The plate is posed at the neutral foot point of the gait, set by STANDING_HEIGHT_NOM = %.1f mm, and the "
     "sections give the nominal standing height as 300.0 mm elsewhere." % S01["pose"]["stand_height_mm"],
     "Write 300.0 mm in the caption, or drop the number and refer to the neutral stance of the gait.",
     tex=[r"stand height \SI{292.960}{\milli\meter}"],
     locate=["292.960", r"nominal standing height of \SI{300.0}{\milli\meter}"],
     evidence=[d1(PAR, "STANDING_HEIGHT_NOM = 300.0"),
               d1r(GAIT, "Vec3 neutralFoot(Leg leg) {", "-param::STANDING_HEIGHT_NOM"), SC01 + "#pose"])
item("fig01/3", F01, "fix",
     "The caption points to the outboard 693ZZ bearing in view (c). Bearings are not modelled solids at the pinned "
     "commit, so the plate does not draw it; view (c) is a section of drum B and small drum B through the rope "
     "plane.",
     "Drop the bearing from the caption, or say that bearings, shafts and fasteners are not drawn.",
     tex=[r"outboard \texttt{693ZZ} bearing (c)"], evidence=[SC01 + "#not_drawn"])
_tags = S01["review_tags"]["tags"]
item("fig01/4", F01, "fix",
     "The caption says the tags mark the carrier, the small drums and the motor plate. The %d tags of the plate sit "
     "on the carrier, the distal front and rear links, and drums A and B, the parts of the front-left module that "
     "docs/assembly.md holds; the small drums and the motor plate carry no tag." % len(_tags),
     "List the tagged parts as drawn: carrier, distal front and rear links, and drums A and B.",
     tex=["(carrier, small drums, and motor plate)"],
     evidence=[d1(ASM, "**Safe to print now**"), d1(ASM, "**Hold**"), d1(ASM, "distal links (`leg_distal_front`"),
               d1(ASM, "carriers (they carry the ab/ad drums)"), SC01 + "#review_tags"],
     tagged_parts=[t.get("part", t.get("name")) for t in _tags])
_sb = S01["scale_bars"]
_ratio = round(_sb["c"]["px_per_mm"] / _sb["b"]["px_per_mm"], 2)
assert abs(_ratio - 1.2) < 0.01, _ratio
item("fig01/5", F01, "check",
     "The caption describes view (b) as the leg module with the 9.6:1 capstan stage and motor carrier, and view (c) "
     "as a close-up of one capstan stage. View (c) is a section of drum B and small drum B through the rope plane "
     "at %.1f times the scale of (b) (scale bars %.4f and %.4f px/mm), so \"close-up\" overstates the enlargement."
     % (_ratio, _sb["c"]["px_per_mm"], _sb["b"]["px_per_mm"]),
     "Call (c) a section through the rope plane at %.1f times the scale of (b)." % _ratio,
     tex=[r"\num{9.6}:1 capstan stage, and motor carrier (b)", "a close-up of one capstan stage"],
     evidence=[SC01 + "#scale_bars"])

# ---------------------------------------------------------------- fig02 capstan stage
_tan = CAP["params"]["CAPSTAN_TANGENT_DEG"]["value"]
assert round(_tan, 2) == 39.63 and "39.626" in SRC_TEXT[F02 + ".py"], _tan
item("fig02/1", F02, "fix",
     "The sections give the external tangent angle as 39.62 degrees. CAPSTAN_TANGENT_DEG evaluates to %.6f degrees, "
     "which rounds to 39.63; fig02 labels it 39.626." % _tan,
     "Write 39.63 degrees, or 39.626 to match the figure.",
     tex=[r"\SI{39.62}{\degree} external tangent angle"], locate=[r"\SI{39.62}{\degree}"],
     evidence=[d1(PAR, "CAPSTAN_TANGENT_DEG = degrees("), "figures/data/fig02_capstan.json#params",
               src_line(F02 + ".py", "39.626")])
_ts = {t["state"]: t for t in CAP["tension_states"]}
assert (_ts["32+"]["t1_n"], _ts["32+"]["t2_n"], _ts["0+"]["t1_n"], _ts["0+"]["t2_n"]) == (345.0, 32.3, 345.0, 0.0)
item("fig02/2", F02, "check",
     "The sections tie the 345 N landing tension to about 24 N m of back-drive. With the slack strand at 32.3 N, "
     "the hard-landing state fig02 draws, the large-drum torque is %.2f N m; %.2f N m needs the slack strand at "
     "zero, the slack-out state." % (_ts["32+"]["torque_large_nm"], _ts["0+"]["torque_large_nm"]),
     "Say which state the 24 N m refers to, or give both torques.",
     tex=[r"corresponding to approximately \SI{24}{\newton\meter} back-drive"],
     evidence=[d1(DEC, "back-drives a joint to 24 Nm puts about 345 N"),
               d1(BC, '("0-", (345.0 * s_th, -345.0 * c_th)),'), "figures/data/fig02_capstan.json#tension_states"],
     torque_large_nm={_ts[k]["label"]: _ts[k]["torque_large_nm"] for k in ("32+", "0+")})
_band = CAP["params"]["LARGE_DRUM_RIM_BAND"]["value"]
item("fig02/3", F02, "check",
     "The sections give a rim width of 9.0 mm. In cad/parameters.py 9.0 mm is LARGE_DRUM_RIM_THICK, the axial rim "
     "face width; the radial depth of the rim, which the planar view of fig02 draws, is LARGE_DRUM_RIM_BAND = "
     "%.1f mm." % _band,
     "Call 9.0 mm the rim face width, or give the radial band (%.1f mm) if the planar view is meant." % _band,
     tex=[r"rim width \SI{9.0}{\milli\meter}"],
     evidence=[d1(PAR, "LARGE_DRUM_RIM_THICK = 9.0"), d1(PAR, "LARGE_DRUM_RIM_BAND = 8.0"),
               src_line(F02 + ".py", 'prm["LARGE_DRUM_RIM_BAND"]')])
_rt = "tests/test_rope_travel.py"
_wr, _gp = CAP["params"]["SMALL_DRUM_WRAPS"]["value"], CAP["params"]["ROPE_GROOVE_PITCH"]["value"]
assert abs(_wr * _gp - 6.5) < 1e-9, (_wr, _gp)
item("fig02/4", F02, "check",
     "The sections call 6.5 mm the core (five wraps at 1.3 mm pitch). 6.5 mm is the wrap length, SMALL_DRUM_WRAPS x "
     "ROPE_GROOVE_PITCH = %d x %.1f mm, and the test that the small-drum core holds the wraps and the travel is a "
     "strict expected failure at the pinned commit." % (_wr, _gp),
     "Call 6.5 mm the wrap length, and point to the open hold on the core length.",
     tex=[r"across a \SI{6.5}{\milli\meter} core"], locate=[r"\SI{6.5}{\milli\meter} core (5 wraps)"],
     evidence=[dec(_rt, "def test_small_drum_core_holds_the_wraps_and_the_travel"),
               d1(_rt, "core = P.SMALL_DRUM_WRAPS * P.ROPE_GROOVE_PITCH"), d1(PAR, "SMALL_DRUM_WRAPS = 5"),
               d1(PAR, "ROPE_GROOVE_PITCH = 1.3"), d1(PAR, "SMALL_DRUM_CORE_D =")],
     in_fig09_inventory="test_small_drum_core_holds_the_wraps_and_the_travel" in json.dumps(ES["fig09"]))
# ==== PART 3A END (setup, all/*, fig01, fig02)


# ---------------------------------------------------------------- fig04 SA-PCG residuals
item("fig04/1", F04, "fix",
     "The sections say fig04 is annotated with the agreement of the independent direct splu probe. fig04 has no such "
     "annotation and the instrumented run behind it records no splu comparison; the agreement value comes from the "
     "evidence dossier.",
     "Drop the clause, and quote the probe agreement in the text with its dossier source.",
     tex=[r"annotated with the independent direct-\texttt{splu} probe agreement"],
     evidence=[pc(DOSS, "**`7.2e-12`**"), "figures/data/instrumented_run.json#sapcg"])
item("fig04/2", F04, "check",
     "The sections quote %s DOF for the SA-PCG solves. %s is the total DOF of the h = 2.0 mm carrier mesh; the "
     "solves run on %s and %s free DOF, as the fig04 data record." % (C.num(130083, 0), C.num(130083, 0),
                                                                     C.num(127707, 0), C.num(129534, 0)),
     "Say that %s is the total before constraints, or quote the free DOF." % C.num(130083, 0),
     tex=[r"(\num{130083} DOF)"],
     evidence=["figures/data/carrier_mesh.json#dof_total", "figures/data/instrumented_run.json#sapcg"])
_rmax = "%.1e" % max(_relf)
item("fig04/3", F04, "note",
     "The sections quote a final relative residual of 9.9e-10. The final relative residuals of the %d right-hand "
     "sides run from %.1e to %s, under the 1e-9 tolerance%s." % (len(_relf), min(_relf), _rmax,
                                                               "; 9.9e-10 is the largest" if _rmax == "9.9e-10" else ""),
     ("None." if _rmax == "9.9e-10" else
      "None if 9.9e-10 is meant as an upper bound; otherwise quote the range %.1e to %s." % (min(_relf), _rmax)),
     tex=[r"\num{9.9e-10}"], evidence=[d1(BC, "rtol: float = 1e-9,"), "figures/data/instrumented_run.json#sapcg"],
     rel_final_range=[min(_relf), max(_relf)])

# ---------------------------------------------------------------- fig05 PDAS contact
_gaps = collections.Counter(float(r["gap_mm"]) for r in _prod)
assert sorted(_gaps) == [0.025, 0.05], _gaps
assert {float(_S[int(r["solve_id"])]["gap_mm"]) for r in _K} == {0.025, 0.05}
item("fig05/1", F05, "fix",
     "The fig05 caption says panel (a) covers gap modes c in {0, 0.025, 0.05} mm and shows PDAS and L-BFGS-B "
     "fallback segments. The production solves use c = 0.025 mm (%d solves) and 0.05 mm (%d); at c = 0 the solver "
     "returns the bonded state before any iteration, so there is no c = 0 trace. No production solve fell back: the "
     "L-BFGS-B and polish segments come from two forced re-solves (force_pgs) of solves 3957 and 3751, which the run "
     "names as governing for c = 0.05 and 0.025 mm."
     % (_gaps[0.025], _gaps[0.05]),
     "Drop c = 0 from the description of panel (a) and call the L-BFGS-B segments forced re-solves.",
     tex=[r"across gap modes $c \in \{0, 0.025, 0.05\}", "showing PDAS and L-BFGS-B fallback segments"],
     evidence=[d1r(BC, "if gap_mm == 0.0:", "return q, c_data, True, 0.0", _S0),
               d1(BC, "force_pgs: bool = False,", _S0), "figures/data/fig05_solves.csv", "figures/data/fig05_kkt.csv"],
     production_solves_by_gap_mm={"%g" % g: n for g, n in sorted(_gaps.items())},
     kkt_rows_by_phase=FIG05["kkt_rows_by_phase"])
item("fig05/2", F05, "fix",
     "The caption describes panel (b) as converged contact reactions across bore-overlap stations. Panel (b) plots "
     "contact reaction against axial position for one case: the governing c = 0.05 mm solve 3957 (filled) and its "
     "bonded c = 0 state, solve 4226 (hollow).",
     "Describe (b) as the reactions along the bore for solve 3957 and its bonded state.",
     tex=["(b) converged contact reactions across bore-overlap stations"],
     evidence=["figures/data/fig05_reactions.csv", "figures/data/instrumented_run.json#extras"])
item("fig05/3", F05, "fix",
     "The sections say PDAS falls straight through to Stage 2 on zero-gap or pinned configurations. In the run all "
     "%d production static_pinned solves converged on the PDAS path, a zero gap returns the bonded state before "
     "PDAS starts, and Stage 2 ran only in the two forced re-solves." % len(_pinned),
     "State what the run shows: PDAS converged on every production solve, in at most %d iterations, and Stage 2 "
     "appears only when forced." % _ct["production_max_pdas_iterations"],
     tex=["on zero-gap or pinned configurations where PDAS immediately falls through to Stage~2"],
     evidence=[d1r(BC, "if not changed and max_viol <= 1e-9 and (", "is_unloaded_pinned[k] or bool(actives[k])", _S0),
               d1(TA, "Direct verification that bounded-QP fallback"), "figures/data/fig05_solves.csv"])
item("fig05/4", F05, "note",
     ("The two forced L-BFGS-B re-solves give the same gap loss as their PDAS source solves (equal strings in the "
      "data) and %s; the repository test of the two paths asserts gap-loss agreement within 1e-10 mm."
      % ("the same contact reactions" if FORCED_DR == 0.0 else
         "contact reactions within %.1e N of them" % FORCED_DR)) if FORCED_DR is not None else
     ("The two forced L-BFGS-B re-solves give the same gap loss as their PDAS source solves (equal strings in the "
      "data); the repository test of the two paths asserts gap-loss agreement within 1e-10 mm."),
     "None.",
     evidence=[d1(TA, "assert abs(gb1 - gb2) < 1e-10 and abs(ga1 - ga2) < 1e-10"), "figures/data/fig05_solves.csv",
               "figures/data/fig05_reactions.csv"],
     forced_fallback={k: FIG05[k] for k in ("forced_fallback_pairs", "forced_fallback_max_reaction_difference_n")})
_lt = FIG05["largest_production_gap_loss"]
item("fig05/5", F05, "note",
     "The run names solve 3957 (c = 0.05 mm, drum B gap loss %.4f mm) as governing, and solve 3751 (%.4f mm) for "
     "c = 0.025 mm; fig05 follows solve 3957. The largest drum B gap loss among the production solves is solve "
     "3696 (%s, %s, %s, c = %g mm, %.4f mm)."
     % (float(_S[3957]["gap_loss_b_mm"]), float(_S[3751]["gap_loss_b_mm"]), _lt["family"], _lt["og"], _lt["bc"],
        _lt["gap_mm"], _lt["gap_loss_b_mm"]),
     "Where fig05 is introduced, say how the governing solve is chosen.",
     evidence=["figures/data/fig05_solves.csv", "figures/data/instrumented_run.json#governing"],
     largest_production_gap_loss=_lt)

# ---------------------------------------------------------------- fig06 refinement
_ser = collections.defaultdict(dict)
for _r in _f6:
    if _r["kind"] == "point":
        _ser[(_r["structure"], _r["family"], _r["location"], _r["bc"])][float(_r["h_mm"])] = float(_r["value_mm"])
_hip3 = {k: v for k, v in _ser.items() if k[0] == "hip_front" and len(v) == 3}
assert len(_hip3) == 7, sorted(_hip3)
_rise = sorted("%s %s" % (k[1], k[3]) for k, v in _hip3.items() if v[2.0] <= v[1.5] <= v[1.25])
_nonmono = sorted("%s %s" % (k[1], k[3]) for k in _hip3 if "%s %s" % (k[1], k[3]) not in _rise)
assert (len(_rise), _nonmono) == (5, ["A+ static_pinned", "all4 static_pinned"]), (_rise, _nonmono)
_over = [(k, h) for k, v in _ser.items() if 2.0 in v for h, x in v.items() if h < 2.0 and x > 1.05 * v[2.0] + 1e-12]
assert not _over, _over
_a4 = {bc: _ser[("hip_front", "all4", "upper_inboard_bolt_only", bc)]
       for bc in ("static_pinned", "coupled_clamped", "coupled_elast20k")}
assert max(_a4["coupled_clamped"][2.0], _a4["coupled_elast20k"][2.0]) < 0.8
assert min(_a4[b][h] for b in ("coupled_clamped", "coupled_elast20k") for h in (1.5, 1.25)) > 0.8
_D170 = pc(DOSS, "| Unconstrained `all4` `static_pinned / coupled_clamped / coupled_elast20k` (mm) |")
item("fig06/1", F06, "fix",
     "The sections say the unconstrained all4 hip values for the clamped (0.832) and elast20k (0.804 to 0.807) "
     "boundary conditions remain above 0.800 mm. In the dossier values that fig06 plots they are %.3f and %.3f mm "
     "at h = 2.0 mm, below the gate, and rise above it only at h = 1.5 and 1.25 mm."
     % (_a4["coupled_clamped"][2.0], _a4["coupled_elast20k"][2.0]),
     "Write \"rise above\" or \"exceed at h = 1.5 and 1.25 mm\" instead of \"remain above\".",
     tex=[r"remain above \SI{0.800}{\milli\meter}"], evidence=[_D170, "figures/data/fig06_refinement.csv"],
     hip_all4_mm={b: {"h%g" % h: v[h] for h in sorted(v, reverse=True)} for b, v in _a4.items()})
item("fig06/2", F06, "check",
     "The sections describe the hip refinement as non-monotonic scatter bounded by the 1.05 factor. Every value at "
     "h = 1.5 and 1.25 mm is within 1.05 times its h = 2.0 mm value, but only %d of the %d three-level hip series "
     "are non-monotonic (%s); the other %d do not fall as h shrinks."
     % (len(_nonmono), len(_hip3), " and ".join(_nonmono), len(_rise)),
     "Describe the hip values as rising with refinement within the 1.05 factor, with two series not monotonic.",
     tex=[r"showing non-monotonic scatter bounded by the $1.05\times$ factor"],
     evidence=[pc(DOSS, "| Unconstrained `all4` Drum B `static_pinned`"),
               pc(DOSS, "| Unconstrained `all4` back-wall `coupled_series`"), _D170,
               d1(BH, 'df = (1.05 if mh.get("voxel_mm", 2.0) >= 1.9'),
               d1(TA, "* 1.05 <= 0.80 * P.CAPSTAN_RUNNING_GAP"), "figures/data/fig06_refinement.csv"],
     hip_series_not_falling=_rise, hip_series_non_monotonic=_nonmono)

# ---------------------------------------------------------------- fig07 bore slip
_u = _f7_unplotted[0]
assert (_u["location"], _u["bc"], float(_u["c_mm"]), float(_u["value_mm"])) == \
    ("bearing_seat", "static_pinned", 0.025, 0.734), _u
item("fig07/1", F07, "check",
     "The sections say only endpoints are plotted where c = 0.025 mm is not reported. For the bearing-seat "
     "static_pinned series at h = 2.0 mm a c = 0.025 mm value, %.3f mm, was recomputed at the pinned commit; it is "
     "kept in the data but not plotted, so that series is drawn from its endpoints although a value exists."
     % float(_u["value_mm"]),
     "Plot the recomputed point and say so, or keep the sentence and add that the recomputed value is in the figure "
     "data.",
     tex=[r"Endpoints only are plotted where $c = \SI{0.025}{\milli\meter}$ is not reported"],
     evidence=["figures/data/fig07_bore_slip.csv"])
assert {r["drum"] for r in _f7} == {"B"}
item("fig07/2", F07, "note",
     "The sections quote 0.702 -> 0.719 mm next to fig07. Those are the dossier values for the drum A back wall; "
     "fig07 plots drum B only, so the two numbers are not in the figure.",
     "Say that 0.702 -> 0.719 mm refers to drum A.",
     tex=[r"\num{0.702} $\to$ \SI{0.719}{\milli\meter}"], evidence=[pc(DOSS, "| Back-wall sens. `A+` Drum A")])

# ---------------------------------------------------------------- fig08 Gauss-point stress
_g8 = sorted((r["kind"], r["metric"], r["case"], float(r["value_mpa"])) for r in CSV[_F8CSV]
             if r["kind"].startswith("gate"))
assert _g8 == sorted([("gate", "vm_peak", "bolt_only_washer_pads", 30.0), ("gate", "vm_p995", "bolt_only_washer_pads", 15.0),
                      ("gate", "sxx_max", "bolt_only_washer_pads", 18.0),
                      ("gate_superseded", "sxx_max", "bolt_only_washer_pads", 15.0)]), _g8
item("fig08/1", F08, "fix",
     "The sections describe the superseded 15 MPa gate as grey dashed. fig08 draws it as a slate dotted line, the "
     "house line style for slate; the active gates are the 30 MPa von Mises, 15 MPa p99.5 and 18 MPa sigma_xx lines.",
     "Write \"slate dotted\" for the superseded gate.",
     tex=[r"superseded \SI{15}{\mega\pascal} gate (grey dashed)"],
     evidence=[d1(BH, 'mh["pinned_landing_stress_gp_mpa"] <= 30.0'),
               d1(BH, 'mh["bolt_only_pinned_landing_stress_gp_mpa"] <= 30.0'),
               d1(BH, 'bolt_only_pinned_landing_stress_p995_gp_mpa"] <= 15.0'),
               d1(BH, 'bolt_only_pinned_landing_sigma_xx_max_mpa"] <= 18.0'),
               d1(TA, 'assert m["bolt_only_pinned_landing_sigma_xx_max_mpa"] <= 15.0'),
               src_line(F08 + ".py", '"%.0f MPa, superseded"')],
     gates_mpa=[{"kind": k, "metric": m, "case": c, "value": v} for k, m, c, v in _g8])
_core = {float(r["h_mm"]): float(r["value_mpa"]) for r in CSV[_F8CSV]
         if r["kind"] == "value" and r["case"] == "core_footprint_bonded" and r["metric"] == "vm_peak"}
assert sorted(_core) == [1.5, 2.0], _core
item("fig08/2", F08, "check",
     "The sections call one fig08 series the bonded elastic-core von Mises peak. The data and the dog1 decision log "
     "name that case the ungrounded core-footprint bonded model (%.1f MPa at h = 2.0 mm, %.1f MPa at h = 1.5 mm)."
     % (_core[2.0], _core[1.5]),
     "Use the name from the decision log, or say how the elastic-core model relates to it.",
     tex=[r"bonded elastic-core von~Mises peak"],
     evidence=[d1(DEC, "**Ungrounded core-footprint bonded"), "figures/data/" + _F8CSV])

# ---------------------------------------------------------------- fig09 open holds
_tc = "tests/test_cad.py"
_fz_d, _fz = dec(_tc, "def test_the_fuse_sits_within_150_mm_of_the_adapter"), \
    d1(_tc, "def test_the_fuse_sits_within_150_mm_of_the_adapter")
_rp_d, _rp = dec(_tc, "def test_the_rope_surface_clears_the_drum_off_the_cap"), \
    d1(_tc, "def test_the_rope_surface_clears_the_drum_off_the_cap")
assert (line_of(_fz_d), line_of(_rp_d)) == (57, 194), (_fz_d, _rp_d)
item("fig09/1", F09, "fix",
     "The open-holds table gives tests/test_cad.py:194 for the unfused battery positive lead (D53). Line 194 is the "
     "expected-failure marker of the rope-surface clearance test; the marker of the fuse test is at line %d and the "
     "test at line %d." % (line_of(_fz_d), line_of(_fz)),
     "Change the reference to tests/test_cad.py:%d." % line_of(_fz_d),
     tex=[r"\texttt{tests/test\_cad.py:194} & D53 & Unfused battery positive lead"],
     locate=[r"\texttt{tests/test\_cad.py} (D55) & D55"], evidence=[_fz_d, _fz, _rp_d, _rp])
_ns = ES["fig09"]["not_shown"]
_nsd = [dec(n["test"].split("::")[0], "def %s(" % n["test"].split("::")[1]) for n in _ns]
assert _nsd == [n["decorator"] for n in _ns] and not any(n["shown"] for n in _ns), _nsd
item("fig09/2", F09, "note",
     "fig09 draws the strict expected failures of the CAD, rope and audit tests. Two more strict expected failures, "
     "in tests/test_bom.py and tests/test_firmware.py, fall outside the CAD scope of the figure and are not drawn.",
     "None, unless the text counts every strict expected failure in the suite; then give both numbers.",
     evidence=_nsd, not_shown=[n["test"] for n in _ns])

# ---------------------------------------------------------------- fig10 print set
item("fig10/1", F10, "fix",
     "The fig10 caption calls the sheet CAD renders of the committed STLs but does not contain the words \"digital "
     "render\", which every plate caption must carry.",
     "Change \"These are CAD renders of the committed STLs\" to \"Digital render of the committed STLs\"; the "
     "sidecar honesty field has the wording.",
     tex=["These are CAD renders of the committed STLs"], cap_absent=["digital render"],
     evidence=[dsn(DS_SPEC, 'contains the words "digital render"'),
               dsn(DS_SPEC, '12. The caption contains "digital render"'), dsn(DS_RUB, "| G6 | Honesty |"),
               SC10 + "#honesty"])
assert S10["status"]["meaning"] == {"filled bluish-green dot": "cleared to print", "hollow slatedeep dot": "held"}
item("fig10/2", F10, "fix",
     "The caption says bluish-green frames mark the cleared parts and grey hatched frames the held parts, "
     "transcribed from the decision log. fig10 marks the %d cleared parts with a filled bluish-green dot and the %d "
     "held parts with a hollow dark-slate dot, and takes the status from docs/assembly.md."
     % (len(S10["status"]["cleared"]), S10["status"]["held_count"]),
     "Describe the dots as drawn and name docs/assembly.md as the source of the status.",
     tex=["Bluish-green frames denote", "grey hatched frames denote", "transcribed from the decision log"],
     evidence=[d1(ASM, "**Safe to print now**"), d1(ASM, "**Hold**"), SC10 + "#status"])
_r10 = round(10 / FIGREC[F10]["print"]["scale_now"], 2)
item("fig10/3", F10, "fix",
     "The caption does not state the scale of the sheet. The parts are drawn at one scale, 1:10 at the drawn width "
     "of %.1f in; at the current \\linewidth include the sheet prints at about 1:%.2f." % (WIDE_IN, _r10),
     "Set the sheet at %.1f in (all/1) and state the 1:10 scale in the caption." % WIDE_IN,
     cap_absent=["1:10"], evidence=[dsn(DS_SPEC, "One scale (mm per inch)"), SC10 + "#camera"],
     print_ratio_now="1:%.2f" % _r10)
item("fig10/4", F10, "fix",
     "The fig10 caption reads as if the 28 STEP files were 100 percent byte-identical across two export runs. The "
     "sections say elsewhere that the STLs are byte-identical across runs and that the STEP files match apart from "
     "the ISO-10303-21 header timestamp; fig10 renders the STLs, not the STEP files.",
     "Match the wording the sections use elsewhere: STLs byte-identical across export runs, STEP files identical "
     "apart from the header timestamp.",
     tex=[r"\SI{100}{\percent} byte-identical across two export runs"],
     locate=[r"Every STL is \SI{100}{\percent} byte-identical across runs",
             "STEP files byte-identical modulo ISO-10303-21 header timestamp"],
     evidence=[d1(EXP, 'exportType="STL"'), d1(EXP, 'exportType="STEP"')])

# ---------------------------------------------------------------- fig11 review rounds
assert {k: v["score"] for k, v in R10.items()} == {"Reviewer 1": 8, "Reviewer 2": 9, "Reviewer 3": 9}, R10
item("fig11/1", F11, "fix",
     "The fig11 caption says round 10 plots the provisional score of 8. fig11 plots three provisional round-10 "
     "scores, %s for Reviewers 1 to 3, from the score table." % ", ".join(str(R10[k]["score"]) for k in sorted(R10)),
     "Say that round 10 shows the provisional scores 8, 9 and 9.",
     tex=[r"Round~10 plots the provisional score of \num{8}"], evidence=["figures/data/fig11_scores.csv"])
_lo = min(int(r["score"]) for r in _f11)
assert _lo == 6, _lo
item("fig11/2", F11, "check",
     "The caption gives the y-axis as 5 to 10. The score axis is ticked and bounded from the lowest score, %d, to "
     "10; the finding-count rows sit below it." % _lo,
     "Write that the score axis runs from %d to 10, with the finding counts beneath." % _lo,
     tex=["y-axis 5--10"],
     evidence=[src_line(F11 + ".py", "YLIM"), src_line(F11 + ".py", "FixedLocator(range(lo, 11))"),
               src_line(F11 + ".py", "set_bounds(lo, 10)")])
assert R10["Reviewer 1"]["minor"] == 5, R10
item("fig11/3", F11, "fix",
     "The caption says Reviewer 1 scored 8 provisional with 8 minor items. The score table records %d minor items "
     "for Reviewer 1 in round 10." % R10["Reviewer 1"]["minor"],
     "Change the count to %d." % R10["Reviewer 1"]["minor"],
     tex=[r"Reviewer~1 scored \num{8} provisional with \num{8} minor items"], evidence=["figures/data/fig11_scores.csv"])
item("fig11/4", F11, "fix",
     "The appendix score table disagrees with the score table behind fig11 in %d cell%s: %s." % (
         len(T6_MISMATCH), "" if len(T6_MISMATCH) == 1 else "s",
         "; ".join("round %d, %s: %s in the data, %s in the table"
                   % (r, s, a, "blank" if b is None else b) for r, s, a, b in T6_MISMATCH)),
     "Fill the appendix table from figures/data/fig11_scores.csv.",
     computed_open=bool(T6_MISMATCH), t6_rows=T6_ROWS, t6_mismatches=T6_MISMATCH)
assert "seat_map" not in SRC_TEXT[F11 + ".py"]
_xs = PRODUCER_OF["extract_summary.json"]
item("fig11/5", F11, "check",
     "The sections call the review a blind three-reviewer audit. figures/data/extract_summary.json carries a "
     "seat_map key next to the score-table fields; fig11 does not read it, but the key ships with the figure data.",
     "Drop the seat_map key in figures/src/%s if the audit is to stay blind, then re-run that script and this one."
     % _xs,
     locate=["Blind three-reviewer audit"], computed_open=SEAT_MAP_PRESENT)
_rounds = sorted({int(r["round"]) for r in _f11})
assert _rounds == list(range(2, 11)) and len(_f11) == 27, _rounds
item("fig11/6", F11, "note",
     "fig11 reads %d rows, rounds %d to %d, from the shared score table, filtered to %s, so rows from later rounds "
     "are not read. The sha256 of the rows read is recorded, so a later reader can confirm the same rows."
     % (len(_f11), _rounds[0], _rounds[-1], ES["fig11"]["filter"]),
     "None.", evidence=["figures/data/extract_summary.json#fig11", "figures/data/fig11_scores.csv"])

assert len(ITEMS) == 43, len(ITEMS)
for _s in STEMS:
    FIGREC[_s]["discrepancies"] = [d["id"] for d in ITEMS if d["figure"] == _s]
# ==== PART 3B END (fig04 to fig11 items)



# ---------------------------------------------------------------- paper identity and the pinned commit
SECMAN = C.read_json(SEC_DIR / "manifest.json")
META = C.read_json(PAPER_DIR / "paper_meta.json")
assert SECMAN["paper_id"] == PAPER_DIR.name == META["slug"], (SECMAN["paper_id"], META["slug"])
assert (SECMAN["volume"], SECMAN["title"]) == (META["volume"], META["working_title"]), SECMAN["title"]
assert SECMAN["pinned_commit"] == C.COMMIT, SECMAN["pinned_commit"]
_HH = SECMAN["hardware_honesty"]
assert _HH["physical_hardware_built"] is False, _HH
assert _HH["stl_parts_cleared_vs_total"] == "%d/%d" % (len(ES["fig10"]["cleared"]), len(_f10)), _HH
assert len(LS) == 150, len(LS)
HARDWARE_STATUS = S01["hardware_status"]
assert HARDWARE_STATUS == S10["hardware_status"] == "none: no dog1 hardware exists", HARDWARE_STATUS
DOG1 = {"repo": C.REPO, "commit": C.COMMIT, "short": C.SHORT, "pinned_branch": SECMAN["pinned_branch"],
        "licence": C.LICENCE, "tracked_files": len(LS),
        "access": "read through git at the pinned commit (git show, git ls-tree, or a temporary git archive copy "
                  "for the solver run); the working tree is never read; DOG1_REPO points at a clone that has the "
                  "commit"}

# ---------------------------------------------------------------- reference checks over every text file in figures/
TEXT_FILES = {"figures/src/" + n: SRC_TEXT[n] for n in SRC_FILES}
TEXT_FILES.update({"figures/data/" + n: (DATA_DIR / n).read_text(encoding="utf-8") for n in DATA_FILES})
TEXT_FILES.update({sc: (PAPER_DIR / sc).read_text(encoding="utf-8") for sc in (SC01, SC10)})
SHA_RE = re.compile(r"dog1@([0-9a-f]{7,40})")
PAPER_REF_RE = re.compile(r"(?<![\w/@:.-])(paper:)?((?:evidence|outlines|sections)/[A-Za-z0-9_./-]+\.(?:md|tex|json))"
                          r"(?::(\d+)(?:-(\d+))?)?")
DS_REF_RE = re.compile(r"_design_system/([A-Za-z0-9_.-]+?)(?::(\d+)(?:-(\d+))?)?(?![A-Za-z0-9_\-]|\.\w)")
FIG_REF_RE = re.compile(r"figures/((?:src|data)/[A-Za-z0-9_.-]+\.(?:py|csv|json|log)|"
                        r"fig\d\d_[A-Za-z0-9_]+(?:\.plate)?\.(?:pdf|png|json))")
# The extract_data.py docstring spells out the citation format, with the word "path" standing for a file.
FORMAT_PLACEHOLDERS = {("figures/src/extract_data.py", "path")}


def _in_range(a, b, n):
    return a is None or 1 <= int(a) <= int(b or a) <= n


def check_refs(texts, add_cited):
    """Every dog1, paper, design-system and figures/ reference resolves; line ranges sit inside the file."""
    counts, placeholders = collections.Counter(), []
    for where, text in sorted(texts.items()):
        for m in SHA_RE.finditer(text):
            assert m.group(1) in (C.SHORT, C.COMMIT), (where, m.group(0))
        for m in CIT_RE.finditer(text):
            path = m.group(2)
            if path in LSSET:
                assert _in_range(m.group(3), m.group(4), nlines(path)), (where, m.group(0))
                if add_cited:
                    CITED[path] = blob_sha(path)
                assert path in CITED, (where, path)
                counts["dog1 file"] += 1
            elif path.rstrip("/") in DIRS:
                assert m.group(3) is None, (where, m.group(0))
                counts["dog1 directory"] += 1
            else:
                assert (where, path) in FORMAT_PLACEHOLDERS, (where, m.group(0))
                placeholders.append({"file": where, "line": text.count("\n", 0, m.start()) + 1,
                                     "why": "the docstring spells out the citation format"})
        for m in PAPER_REF_RE.finditer(text):
            rel = m.group(2)
            assert (PAPER_DIR / rel).is_file(), (where, m.group(0))
            assert _in_range(m.group(3), m.group(4), len(paper_lines(rel))), (where, m.group(0))
            counts["paper file"] += 1
        for m in DS_REF_RE.finditer(text):
            assert (C.DESIGN_DIR / m.group(1)).is_file(), (where, m.group(0))
            assert _in_range(m.group(2), m.group(3), len(ds_lines(m.group(1)))), (where, m.group(0))
            counts["design-system file"] += 1
        for m in FIG_REF_RE.finditer(text):
            assert (FIG_DIR / m.group(1)).is_file(), (where, m.group(0))
            counts["figures file"] += 1
    return dict(sorted(counts.items())), placeholders


CIT_COUNTS, CIT_PLACEHOLDERS = check_refs(TEXT_FILES, add_cited=True)
assert len(CIT_PLACEHOLDERS) == 1, CIT_PLACEHOLDERS

# ---------------------------------------------------------------- scripts
_PIN_CALL = re.compile(r"\bC\.(?:pinned_bytes|pinned_text|pinned_ls|pinned_tree|git)\(")
_FIG_SCRIPTS = {s + ".py": s for s in STEMS}
EXPECTED_SRC = sorted(["_assembly.py", "_common.py", "_plate.py", "build_manifest.py", "extract_data.py",
                       "probe_carrier_mesh.py", "run_instrumented_fea.py"] + list(_FIG_SCRIPTS))
assert SRC_FILES == EXPECTED_SRC, SRC_FILES


def _role(name):
    doc = ast.get_docstring(ast.parse(SRC_TEXT[name])) or ""
    para = " ".join(doc.strip().split("\n\n")[0].split())
    assert para, name
    return para


def script_record(name):
    helpers = helper_closure(name)
    if name in PRODUCERS:
        writes = ["figures/data/" + n for n in PRODUCERS[name]]
    elif name in _FIG_SCRIPTS:
        s = _FIG_SCRIPTS[name]
        writes = ["figures/%s.pdf" % s, "figures/%s.png" % s] + (["figures/%s.plate.json" % s] if s in PLATES else [])
    elif name == "build_manifest.py":
        writes = ["figures/" + MANIFEST.name]
    else:
        writes = []
    own = set(PRODUCERS.get(name, []))
    reads = ["figures/data/" + d for d in data_mentioned(name) if d not in own]
    pin = any(_PIN_CALL.search(SRC_TEXT[n]) for n in [name] + [h for h in helpers if h != "_common.py"])
    if name.startswith("_"):
        cmd = None
    elif name == "run_instrumented_fea.py":
        cmd = C.command_for(name) + " > figures/data/instrumented_run.log"
    else:
        cmd = C.command_for(name)
    p = SRC_DIR / name
    return {"path": "figures/src/" + name, "role": _role(name), "sha256": C.sha256_file(p),
            "bytes": p.stat().st_size, "lines": len(_lines(SRC_TEXT[name])), "imports": helpers,
            "reads_data": reads, "writes": writes, "reads_pinned_dog1": pin, "command": cmd}


SCRIPTS = [script_record(n) for n in SRC_FILES]
SCRIPT_CMD = {r["path"].rsplit("/", 1)[1]: r["command"] for r in SCRIPTS}
assert {n for n in SRC_FILES if not n.startswith("_") and n != "build_manifest.py"} <= \
    {n for n, r in zip(SRC_FILES, SCRIPTS) if r["reads_pinned_dog1"]} | set(_FIG_SCRIPTS)


# ---------------------------------------------------------------- inputs outside figures/
def _frec(path, label, **extra):
    b = Path(path).read_bytes()
    rec = {"path": label, "sha256": C.sha256_bytes(b), "bytes": len(b)}
    rec.update(extra)
    return rec


assert C.COUNCIL_TSV_LABEL == ES["fig11"]["tsv"], ES["fig11"]["tsv"]
INPUTS = {
    "design_system": {"files": [_frec(C.DESIGN_DIR / n, "_design_system/" + n, lines=len(ds_lines(n)))
                                for n in (DS_SPEC, DS_RUB, DS_STY, DS_TK)],
                      "tk_plot_style_version": tk.__version__},
    "paper": [_frec(PAPER_DIR / rel, rel) for rel in [DOSS, CARBON, PLAN, "paper_meta.json"]
              + ["sections/" + f for f in TEX_FILES] + ["sections/manifest.json"]],
    "score_table": {"label": C.COUNCIL_TSV_LABEL, "environment_variable": "TK_COUNCIL_TSV",
                    "filter": ES["fig11"]["filter"], "rows_read": ES["fig11"]["rows_read"],
                    "rows_sha256": ES["fig11"]["rows_sha256"],
                    "rows_sha256_definition": "figures/data/extract_summary.json#fig11.rows_sha256_definition",
                    "whole_file_hash": ES["fig11"]["whole_file_hash"], "later_rounds": ES["fig11"]["later_rounds"],
                    "seat_map_key_present": SEAT_MAP_PRESENT},
}

# ---------------------------------------------------------------- house audit, outputs digest, independent check
_AOUT = io.StringIO()
_ARC = tk.run_audit(out=_AOUT)
_ALINES = [ln.strip() for ln in _AOUT.getvalue().splitlines() if ln.strip()]
assert _ARC == 0 and _ALINES and _ALINES[-1] == "73 checks, 0 failed", (_ARC, _ALINES[-3:])
AUDIT = {"command": "python -B _design_system/tk_plot_style.py --audit",
         "run_here_as": "tk_plot_style.run_audit(), in the same process as this build",
         "exit_status": _ARC, "result": _ALINES[-1], "tk_plot_style_version": tk.__version__}

_OUTS = sorted(p.name for p in FIG_DIR.iterdir() if p.is_file() and p.suffix in (".pdf", ".png"))
assert _OUTS == sorted("%s.%s" % (s, e) for s in STEMS for e in ("pdf", "png")), _OUTS
_OUT_SHA = {n: C.sha256_file(FIG_DIR / n) for n in _OUTS}
for _s in STEMS:
    assert FIGREC[_s]["pdf"]["sha256"] == _OUT_SHA[_s + ".pdf"] and FIGREC[_s]["png"]["sha256"] == _OUT_SHA[_s + ".png"]
_DIG = C.sha256_bytes("".join("%s %s\n" % (n, _OUT_SHA[n]) for n in _OUTS).encode("utf-8"))
assert _DIG == CHECKED_OUTPUTS_DIGEST, _DIG
OUTPUTS_DIGEST = {"sha256": _DIG, "files": len(_OUTS),
                  "definition": "sha256 of UTF-8 text with one line \"<file name> <sha256 of the file>\" per pdf "
                                "and png output, each line ended by a newline, lines sorted by file name"}
INDEPENDENT = {"what": "a separate checker, kept outside figures/, re-read every pdf and png pair with PyMuPDF and "
                       "Pillow and every text file under figures/, and looked for the banned lexicon, the leak "
                       "fragments and stray caches",
               "runs": ["2026-12-09 13:54 EST", "2026-12-09 14:58 EST"], "problems": 0, "min_text_pt": 7.0,
               "outputs_digest": CHECKED_OUTPUTS_DIGEST, "matches_current_outputs": _DIG == CHECKED_OUTPUTS_DIGEST}
DETERMINISM = {
    "environment": C.ENV_PREFIX.strip() + ", python -B",
    "figure_scripts": "each of the 11 figure scripts was run twice; the pdf and png bytes matched",
    "extract_data": "extract_data.py was run twice; its outputs matched byte for byte",
    "plate_sidecars": "the fig10 sidecar matched across runs; a re-run of the fig01 script (14:27 to 14:32 EST) "
                      "reproduced its outputs byte for byte",
    "solver_run": "run_instrumented_fea.py was run once for the committed data; fields_that_vary in each data "
                  "record lists the timing fields that differ from run to run",
    "manifest": "two runs of build_manifest.py write byte-identical files",
}

# ---------------------------------------------------------------- layout and conventions
LAYOUT = {
    "textwidth_in": TEXTWIDTH_IN, "outset_in": OUTSET_IN, "wide_in": WIDE_IN, "min_dpi": tk.MIN_DPI,
    "png_dpi": {"plates": DPI[F01], "plots": DPI[F04]}, "font_sizes_pt": dict(tk.FONT_SIZES_PT),
    "min_text_pt_in_files": MIN_PT, "scale_at_linewidth": SCALE_NOW, "min_text_pt_at_linewidth": PT_NOW,
    "float_placements": [{"float": "sections/%s:%d" % (f, i), "environment": env, "placement": pl}
                         for f, i, env, pl in FLOATS],
    "no_h_floats": not any(pl and set(pl) & set("hH") for _f, _i, _e, pl in FLOATS),
    "section_order": ["sections/" + f for f in TEX_FILES],
    "printed_order": sorted(STEMS, key=lambda s: _pn[s]),
    "evidence": [dsn(DS_STY, "No [h] or [H] floats"), dsn(DS_TK, "MIN_DPI = 300"),
                 dsn(DS_SPEC, "Resolution is at least 300 dpi")],
}
_COLOURS = {"green": "cleared to print (fig10 filled dots)", "slatedeep": "held (fig10 hollow dots)",
            "mauve": "review tags on the fig01 plate",
            "vermilion": "gate lines (fig06, fig07, fig08) and the ratio-1 limit (fig09)",
            "slate": "superseded gate (fig08, dotted)"}
assert set(_COLOURS) <= set(C.P), set(_COLOURS) - set(C.P)
assert S10["status"]["meaning"] == {"filled bluish-green dot": "cleared to print", "hollow slatedeep dot": "held"}
_G8 = {}
for _r in CSV[_F8CSV]:
    if _r["kind"] in ("gate", "gate_superseded"):
        _g = {"kind": _r["kind"], "metric": _r["metric"], "case": _r["case"], "value_mpa": float(_r["value_mpa"]),
              "citation": _r["citation"]}
        assert _G8.setdefault((_r["kind"], _r["metric"]), _g)["value_mpa"] == _g["value_mpa"], _g
assert {k: v["value_mpa"] for k, v in _G8.items()} == {
    ("gate", "vm_peak"): 30.0, ("gate", "vm_p995"): 15.0, ("gate", "sxx_max"): 18.0,
    ("gate_superseded", "sxx_max"): 15.0}, _G8
CONVENTIONS = {
    "numbers": {"helper": "num() in figures/src/_common.py; digit groups are separated by a thin space (U+2009)",
                "examples": {"34369": C.num(34369), "4329.4": C.num(4329.4, 1)}},
    "colours": {k: {"hex": C.P[k], "meaning": v} for k, v in _COLOURS.items()},
    "palette_source": dsn(DS_TK, "TK_PALETTE = "),
    "gates": {"capstan_gap_mm": ES["fig06"]["gate_mm"], "capstan_gap_rule": ES["fig06"]["gate_rule"],
              "capstan_gap_citations": ES["fig06"]["gate_citation"],
              "hip_stress_mpa": [_G8[k] for k in sorted(_G8)]},
}

# ---------------------------------------------------------------- honesty statements
assert {"motor", "ball"} <= {e["part"] for e in S01["envelopes"]}, S01["envelopes"]
assert S01["honesty"] == S10["honesty"] and S01["honesty"].startswith("digital render"), S01["honesty"]
_SK = sorted({k for r in DATA_RECORDS for k in r.get("source_kind", {})})
assert _SK == ["derived", "dog1", "paper-evidence", "recomputed"], _SK
HONESTY = [
    {"statement": "fig01 and fig10 are digital renders of repository geometry, not photographs.",
     "basis": [SC01 + "#honesty", SC10 + "#honesty"]},
    {"statement": "Motors are drawn as plain cylinders of the motor diameter and height, and the foot ball as a "
                  "sphere of its diameter, from the parameters file; they are envelopes, not vendor models.",
     "basis": [SC01 + "#envelopes", d1r(PAR, "MOTOR_DIA = 56.0", "MOTOR_HEIGHT = 30.7"),
               d1(PAR, "FOOT_BALL_DIAMETER = 40.0")]},
    {"statement": "Bearings (including the outboard 693ZZ), shafts, pins, fasteners and rope terminations are not "
                  "drawn; they are not modelled solids at the pinned commit.",
     "basis": [SC01 + "#not_drawn"]},
    {"statement": "No dog1 part has been ordered, printed, machined or assembled, and no dog1 hardware exists; "
                  "nothing in the figures is a photograph or a measurement of hardware.",
     "basis": ["sections/manifest.json#hardware_honesty", SC01 + "#hardware_status", SC10 + "#hardware_status"]},
    {"statement": "A BOM row noted \"owned\" is an item the owner already has; bom/total.py prices it at 0.00 as "
                  "bought and checks the budget again at its replacement price. The note is a costing rule, not a "
                  "record that any dog1 part has been made or assembled.",
     "basis": [d1r("bom/total.py", 'A row whose note is "owned"', "total with every owned part"),
               d1f("bom/bom.csv")]},
    {"statement": "Plotted values are solver outputs (fig04, fig05 and the recomputed rows), values read from the "
                  "pinned repository or derived from them, transcriptions from the paper's evidence files, or "
                  "review scores from the shared score table (fig11); none is a physical measurement. Where a data "
                  "file has a source_kind column, it names the source of each row.",
     "basis": [r["path"] for r in DATA_RECORDS if "source_kind" in r], "source_kinds": _SK},
]

# ---------------------------------------------------------------- deviations from the house rules
assert sorted(S01["scale_bars"]) == ["b", "c"] and {v["mm"] for v in S01["scale_bars"].values()} == {50}
assert {v["projection"] for v in S01["camera"].values()} == {"orthographic"}, S01["camera"]
assert S10["camera"]["projection"] == "orthographic" and S10["camera"]["mm_per_inch"] == 254.0
DEVIATIONS = [
    {"id": "dev/1", "figures": [F01, F10],
     "rule": "The plate spec renders from STEP when a part exists as both STEP and STL, with its own tessellation "
             "settings.",
     "what": "fig01 and fig10 render the committed STL files.",
     "why": "cad/export_all.py exports the STL and the STEP of each part from the same CadQuery solid, with an STL "
            "chordal tolerance of 0.05 mm and an angular tolerance of 0.2 rad; the STLs are the committed print "
            "files, so the plates show the facets a slicer would receive.",
     "evidence": [dsn(DS_SPEC, "When a part exists as both STEP and STL, render from the STEP"),
                  dsn(DS_SPEC, "**Tessellation.** Tessellate STEP with an angular deflection"),
                  dsn(DS_SPEC, "**Source files.** Render from `stl/step`"),
                  d1(EXP, 'exportType="STL"'), d1(EXP, 'exportType="STEP"'),
                  d1r(PAR, "STL_LINEAR_TOL = 0.05", "STL_ANGULAR_TOL = 0.2"),
                  SC01 + "#stl_vs_step", SC10 + "#stl_vs_step"]},
    {"id": "dev/2", "figures": [F01, F10],
     "rule": "The plate spec files plates under figures/plates/ with robot-subject-view names.",
     "what": "The two plates keep their figNN_ stems in figures/, next to the nine plots.",
     "why": "The sections include every figure as figures/<stem>.pdf; keeping that path for the plates leaves the "
            "tex as it is.",
     "evidence": [dsn(DS_SPEC, "**Path.** `figures/plates/"), FIGREC[F01]["tex"]["include"],
                  FIGREC[F10]["tex"]["include"]]},
    {"id": "dev/3", "figures": [F02, F03],
     "rule": "The rubric asks for diagrams in TikZ in the house styles.",
     "what": "fig03, the solver pipeline, and panel (a) of fig02 are drawn with matplotlib patches in the house "
             "palette and fonts.",
     "why": "The paper's design plan assigns fig02a and fig03 to matplotlib patches, which keeps every figure in one "
            "Python build with the house fonts, palette and checks.",
     "evidence": [dsn(DS_RUB, "Diagrams are TikZ in the house styles"), pc(PLAN, "**Diagram job.**"),
                  "figures/src/%s.py" % F02, "figures/src/%s.py" % F03]},
    {"id": "dev/4", "figures": [F01],
     "rule": "The plate spec draws the hero plate (P1) in perspective; technical plates are orthographic, and scale "
             "bars go only on principal orthographic views.",
     "what": "fig01 uses the hero canvas but draws P2 orthographic line art (panels a and b) with a P4 section panel "
             "(c); the 50 mm scale bars sit on panels b and c only.",
     "why": "Orthographic views keep the plate measurable, so the leg module and the section carry scale bars; a "
            "perspective hero view could carry none.",
     "evidence": [dsn(DS_SPEC, "**Hero (P1).**"), dsn(DS_SPEC, "Perspective with a vertical field of view of 20"),
                  dsn(DS_SPEC, "**Projection.** Every technical plate is orthographic."),
                  dsn(DS_SPEC, "Only on principal orthographic views"), SC01 + "#type", SC01 + "#scale_bars"]},
    {"id": "dev/5", "figures": [F10],
     "rule": "The plate spec's contact sheet (P8) sets out views of a part at one scale in a third-angle "
             "arrangement.",
     "what": "fig10 shows each of the %d committed STLs once, all in the house three-quarter orthographic view at "
             "one scale (%s, %.0f mm per inch at the native width), packed in rows."
             % (len(_f10), S10["camera"]["ratio"], S10["camera"]["mm_per_inch"]),
     "why": "The figure's job is the print set (%d parts, %d cleared to print), which needs every part once at one "
            "scale rather than three views of one part." % (len(_f10), len(ES["fig10"]["cleared"])),
     "evidence": [dsn(DS_SPEC, "**Contact sheets (P8).**"), dsn(DS_SPEC, "One scale (mm per inch)"),
                  dsn(DS_SPEC, "Third-angle arrangement:"), SC10 + "#type", SC10 + "#camera"]},
]

# ---------------------------------------------------------------- notes on the paper's evidence files
_CL = pc(CARBON, "Every quantitative metric in")
_CTXT = paper_lines(CARBON)[line_of(_CL) - 1]
assert "19,930" in _CTXT and "55,028" in _CTXT, _CL
assert (ES["fig06"]["carrier_hex"]["h2.0"], ES["fig06"]["hip_hex"]["h2.0"]) == (34369, 58681)
_HEXC = ES["fig06"]["carrier_hex"]["citation"]
_HEXC = (_HEXC if isinstance(_HEXC, list) else [_HEXC]) + [ES["fig06"]["hip_hex"]["citation"]]
EVIDENCE_NOTES = [
    {"source": _CL,
     "note": "The carbon audit quotes element counts of %s and %s. The pinned carrier and hip meshes at h = 2.0 mm "
             "have %s and %s hexahedra (figures/data/extract_summary.json#fig06). Check which meshes the audit "
             "counts describe before they are quoted next to the figures."
             % (C.num(19930), C.num(55028), C.num(34369), C.num(58681)),
     "pinned_citations": _HEXC}]

# ---------------------------------------------------------------- run order, environment, data checks, counts
RUN_ORDER = [
    {"step": 1, "commands": [SCRIPT_CMD["run_instrumented_fea.py"]],
     "note": "solver re-run for fig04 and fig05; about 7 minutes on the machine in solver_run_environment"},
    {"step": 2, "commands": [SCRIPT_CMD["probe_carrier_mesh.py"], SCRIPT_CMD["extract_data.py"]],
     "note": "carrier mesh probe, then the extraction of the numbers plotted in fig02 and fig06 to fig11"},
    {"step": 3, "commands": [SCRIPT_CMD[s + ".py"] for s in STEMS], "note": "the eleven figures, in any order"},
    {"step": 4, "commands": [AUDIT["command"]], "note": "house style audit"},
    {"step": 5, "commands": [SCRIPT_CMD["build_manifest.py"]], "note": "this file"},
]
ENV_VARS = {
    "DOG1_REPO": "a dog1 clone that has the pinned commit, read through git only; defaults to dog1 next to the "
                 "papers directory",
    "TK_FONT_DIR": "directory that holds the house fonts; defaults to the per-user Library/Fonts directory",
    "TK_COUNCIL_TSV": "the shared score table (%s); read by extract_data.py" % C.COUNCIL_TSV_LABEL,
}
DATA_CHECKS = {
    "sapcg": {"systems": [{"free_dof": a, "right_hand_sides": b, "iterations": c} for a, b, c in _sap],
              "parity_bitwise": all(s["parity_bitwise"] for s in RUN["sapcg"]),
              "max_final_relative_residual": max(_relf)},
    "contact": dict({k: _ct[k] for k in ("production_solves", "all_solves", "paths", "production_fallbacks",
                                         "production_max_pdas_iterations", "production_all_converged")},
                    parity={k: _ct["parity"][k] for k in ("calls", "parity_checked", "parity_fail")}),
    "carrier_mesh": {"elements": MESH["elements"], "dof_total": MESH["dof_total"],
                     "sapcg_free_dof": sorted(MESH["sapcg_free_dof"]), "odd_cols": MESH["odd_cols"]},
    "fig05": FIG05,
    "fig06": {"rows": len(_f6), "paper_evidence_rows": len(_f6_paper), "rerun_tolerance_mm": 5e-4,
              "finer_mesh_bound": "no value on a finer mesh exceeds 1.05 times the h = 2.0 mm value of its series",
              "hip_three_level_series": len(_hip3), "hip_rising_with_refinement": _rise,
              "hip_non_monotonic": _nonmono},
    "fig07": {"rows": len(_f7), "unplotted_rows": len(_f7_unplotted), "rerun_tolerance_mm": 5e-4},
    "fig10": {"parts": len(_f10), "quantity": sum(int(r["qty"]) for r in _f10), "volume_cm3": _vol,
              "cleared": len(ES["fig10"]["cleared"]), "pinned_sha256_checks": 2 * len(_f10)},
    "fig11": {"rows": len(_f11), "rounds": [_rounds[0], _rounds[-1]], "rows_sha256": ES["fig11"]["rows_sha256"]},
    "pinned_blob_checks": dict(sorted(BLOB_CHECKS.items())),
}
_BYFIG = collections.Counter(d["figure"] for d in ITEMS)
assert set(_BYFIG) <= {"all"} | set(STEMS), _BYFIG
DCOUNT = {"total": len(ITEMS), "open": sum(1 for d in ITEMS if d["open"]),
          "stale_needles": sum(len(d["tex_stale_needles"]) for d in ITEMS),
          "by_severity": {sv: {"total": sum(1 for d in ITEMS if d["severity"] == sv),
                               "open": sum(1 for d in ITEMS if d["severity"] == sv and d["open"])}
                          for sv in ("fix", "check", "note")},
          "by_figure": {k: _BYFIG[k] for k in ["all"] + STEMS if _BYFIG[k]}}
HOW_TO_READ = {
    "discrepancies": "points where the sections disagree with a figure, the data, the pinned repository or a house "
                     "rule, each with a recommendation",
    "open": "true while the flagged text is unchanged: a tex needle is still found, or a caption still lacks the "
            "words it needs; items without needles stay open until an editor closes them. Open does not by itself "
            "mean the text is wrong.",
    "open_basis": "\"tex needles\"; \"computed\" (re-derived from the data on each build, together with any "
                  "needles); or \"stays open until an editor closes it\"",
    "severity": {"fix": "the text or a figure disagrees with the data, the repository or a house rule",
                 "check": "an editor should confirm a wording or a reading of the data",
                 "note": "context for a reader"},
    "tex_stale_needles": "needles no longer found in the sections, or caption words now present; the text was "
                         "probably edited after this build",
    "citations": "dog1@<short sha>:<path>:<line> cites the pinned commit, read through git; paths that start with "
                 "sections/, evidence/ or outlines/ are paper files; _design_system/<file> are series files; "
                 "<file>#<key> points into a JSON file",
}
# ==== PART 3C END (blocks)



# ---------------------------------------------------------------- the manifest
M = {
    "schema": SCHEMA, "paper_id": PAPER_ID, "paper_slug": META["slug"], "volume": META["volume"],
    "title": META["working_title"], "checked": CHECK_DATE, "hardware_status": HARDWARE_STATUS,
    "how_to_read": HOW_TO_READ, "dog1": DOG1,
    "figures": [FIGREC[s] for s in STEMS],
    "discrepancy_counts": DCOUNT, "discrepancies": ITEMS,
    "deviations": DEVIATIONS, "honesty": HONESTY, "layout": LAYOUT, "conventions": CONVENTIONS,
    "data": DATA_RECORDS, "data_checks": DATA_CHECKS, "scripts": SCRIPTS, "run_order": RUN_ORDER,
    "environment_variables": ENV_VARS, "tools": ES["tools"], "solver_run_environment": RUN["environment"],
    "inputs": INPUTS, "dog1_files_cited": dict(sorted(CITED.items())),
    "citation_checks": {"scope": "every file under figures/src and figures/data and both plate sidecars; this "
                                 "file passes the same check before it is written",
                        "references_by_kind": CIT_COUNTS, "format_placeholders": CIT_PLACEHOLDERS},
    "audit": AUDIT, "outputs_digest": OUTPUTS_DIGEST, "independent_check": INDEPENDENT,
    "determinism": DETERMINISM, "evidence_notes": EVIDENCE_NOTES,
}
_BLANK_KEYS = ("needle", "caption_start", "include_markup", "tex_stale_needles", "banned_lexicon_hits")


def _blank(obj):
    """Copy with the fields that quote the sections blanked, for the word checks."""
    if isinstance(obj, dict):
        return {k: (None if k in _BLANK_KEYS else _blank(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_blank(v) for v in obj]
    return obj


def _hits(rx, text):
    return sorted({m.group(0) for m in rx.finditer(text)})


# ---------------------------------------------------------------- checks on figures/ before the write
_TF_PROBLEMS = []
for _w, _t in sorted(TEXT_FILES.items()):
    for _rx in (BANNED_RE, LEAK_RE):
        if _hits(_rx, _t):
            _TF_PROBLEMS.append((_w, _hits(_rx, _t)))
    if PLATE_WORD in _t.lower():
        _TF_PROBLEMS.append((_w, "plate word"))
    C.assert_no_leak(_t, _w)
assert not _TF_PROBLEMS, _TF_PROBLEMS
_STRAY = sorted(str(p.relative_to(FIG_DIR)) for p in FIG_DIR.rglob("*")
                if p.name == "__pycache__" or p.suffix == ".pyc" or p.name.startswith(".pin-"))
assert not _STRAY, _STRAY
_TOPLEVEL = sorted(p.name for p in FIG_DIR.iterdir() if p.name != MANIFEST.name)
assert _TOPLEVEL == sorted(_OUTS + [Path(SC01).name, Path(SC10).name, "data", "src"]), _TOPLEVEL
assert SRC_FILES == EXPECTED_SRC and DATA_FILES == sorted(PRODUCER_OF), (SRC_FILES, DATA_FILES)
assert not [(s, f) for s in STEMS for f in TIMING_FIELDS if f in SRC_TEXT[s + ".py"]]

M["checks"] = [
    "pdf and png outputs re-read and checked (figures[].pdf.checks, figures[].png.checks); plate sidecars "
    "checked against their outputs",
    "every discrepancy re-derived from the sections, the data and the pinned commit on each build",
    "every data file traced to its producer and consumers; solver, mesh and extraction values re-checked "
    "(data_checks); sha256 values in the data compared with the pinned blobs",
    "every dog1, paper, design-system and figures/ reference under figures/ resolves, with line ranges inside the "
    "file (citation_checks); this file passes the same check",
    "house audit: %s (audit)" % AUDIT["result"],
    "pdf and png bytes equal to the checked outputs digest (outputs_digest)",
    "no banned, leakage or evidence-required words outside the fields that quote the sections (%s); no model "
    "names and no home-directory paths anywhere in this file" % ", ".join(_BLANK_KEYS),
    "figures/ holds the 22 outputs, the 2 plate sidecars, data/ and src/ and nothing else; no bytecode caches",
]

# ---------------------------------------------------------------- checks on the manifest text, then the write
json.dumps(M, allow_nan=False)
TEXT = json.dumps(M, indent=2, ensure_ascii=False) + "\n"
_BL = json.dumps(_blank(M), indent=2, ensure_ascii=False)
_PROBLEMS = [(what, _hits(rx, _BL)) for what, rx in (("banned", BANNED_RE), ("leak", LEAK_RE),
                                                      ("evidence-required", EVID_RE)) if _hits(rx, _BL)]
if _hits(MODEL_RE, TEXT):
    _PROBLEMS.append(("model name", _hits(MODEL_RE, TEXT)))
if PLATE_WORD in TEXT.lower():
    _PROBLEMS.append(("plate word", TEXT.lower().count(PLATE_WORD)))
assert not _PROBLEMS, _PROBLEMS
C.assert_no_leak(TEXT, MANIFEST.name)
SELF_COUNTS, SELF_PLACEHOLDERS = check_refs({"figures/" + MANIFEST.name: TEXT}, add_cited=False)
assert not SELF_PLACEHOLDERS and SELF_COUNTS.get("dog1 file", 0) > 0, (SELF_COUNTS, SELF_PLACEHOLDERS)
assert len(CITED) == len(M["dog1_files_cited"]), "a dog1 file was cited after the cited-file list was taken"
C.write_json(MANIFEST, M)
assert MANIFEST.read_text(encoding="utf-8") == TEXT
print("%s: %d figures, %d discrepancies (%d open; fix %d, check %d, note %d; %d stale needles), %d dog1 files "
      "cited, references in this file %s, sha256 %s"
      % (MANIFEST.name, len(STEMS), DCOUNT["total"], DCOUNT["open"], DCOUNT["by_severity"]["fix"]["total"],
         DCOUNT["by_severity"]["check"]["total"], DCOUNT["by_severity"]["note"]["total"], DCOUNT["stale_needles"],
         len(CITED), json.dumps(SELF_COUNTS), C.sha256_bytes(TEXT.encode("utf-8"))))
# ==== PART 3 END
