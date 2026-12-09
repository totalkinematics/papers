"""fig03: the Monitor state machine at 14990fa5, read from lowlevel/powerboard.py.

Every drawn edge is one row of Table A1 (sections/13_appendices.tex:22-47) and
every A1 row is drawn once. The edge set, guards, from/to strings, findings and
line anchors frozen below are re-read from the table at build time when the
manuscript is reachable; the build stops on any difference.

Code anchors (lowlevel/powerboard.py at 14990fa5 unless tagged @eaddb6e):
  states   S0 poll :1876-2155; S1 :2100-2109; S2 :2110-2118; S3 :1887-1914;
           S4 :2037-2099 (S4a :2037-2078, :1813-1824; S4b :2091-2099,
           :2241-2266; S4c :1979-1983, :2011-2012); S5 :2082-2090, :2268-2306;
           S6 :2177-2227; S7 :2297-2306, :2255-2263
  pending  setup_pending :1720-1738; board_block lowlevel/safety.py:826-833
  latches  L1 :1826-1874, cleared by a silence restart :1887-1895 (:1891);
           L2 :2157-2163, cleared by :1192-1309 / :948-1037;
           L3 :1692-1718 (docs/build.md:1037-1043); L4 :2157-2169, :1682,
           message :2165-2167
  E11d     _sustained_bench_overvoltage :1789-1798 checks only source = bench,
           so the edge leaves every state while the source is the bench
  ghosts   Ghost 1 setup_pending :1721-1736@eaddb6e (expire call :1725);
           Ghost 2 :2214-2215@eaddb6e
Findings: R22-A-n / R22-B-n / R22-C-n are council seats A, B, C of round 22
(report anchors in META). [T,F] is R22-A-1, R22-B-1 and R22-C-1.
"""

import os
import re

from matplotlib.patches import Polygon

import _p06_common as c

W, H = 6.5, 4.60
DY = 0.04             # data y runs from -DY to H - DY (frees room under S4 for the key)
PB = "lowlevel/powerboard.py"
SAFETY = "lowlevel/safety.py"
REP = "council-r%d-tk1-power-bom-docs-%s.md"
OLD = "eaddb6e1"

LH = 0.118            # line pitch at 7 pt (inches)
CAP = 0.0707          # Inter cap height at 7 pt (0.727 em)
RUN_GAP = 0.04        # space between runs on one line
TRI_W = 0.07          # finding triangle (5 pt)
TRI_SLOT = 0.10       # triangle plus its gap to the id
GL_W = 0.16           # ghost glyph in the E11c note
GHOST_LS = (0, (3.0, 1.8))
PEND = c.T12["vermilion"]
MARGIN = 0.05         # minimum distance of any mark from the canvas edge

# Table A1, normalised: edge, from -> to, short guard, finding.
A1 = (
    ("E0", "start -> S3 (else S0)", "no configure reply", "---"),
    ("E1", "S0 -> S1", "every 10.0 s", "---"),
    ("E2", "S1 -> S0", "read matches", "---"),
    ("E3", "S1 -> S3", "read differs", "Open O6"),
    ("E4", "any -> S2", "board quiet", "---"),
    ("E5", "S2 -> S0", "reply, no restart", "---"),
    ("E6", "S2 -> S3", "restart detected", "---"),
    ("E7", "any -> S3", "gap > silence", "---"),
    ("E8", "S3 -> S4", "source = bench", "---"),
    ("E9", "S4a -> S4b", "baseline sent", "---"),
    ("E10", "S4 -> S5", "bench confirmed", "---"),
    ("E11a", "S4a -> S4c", "out-of-range frame", "Open O3"),
    ("E11b", "S4 -> L1", "out of range 0.8 s", "---"),
    ("E11c", "S4c -> L1", "hover 2.4 s", "Open O2; prev. eaddb6e1"),
    ("E11d", "any bench -> L1", "high 1.6 s / 3.2 s", "---"),
    ("E12", "S3 -> S5", "source = pack", "---"),
    ("E13", "S5 -> S6", "burst sent", "---"),
    ("E14", "S5/S4b -> S7", "BusError", "[T,F] origin"),
    ("E15", "S7 -> S3/S4", "retry due", "---"),
    ("E16", "S6 -> S0", "read-back matches", "Open O1 ([T,F])"),
    ("E17", "S6 -> L2", "read-back differs", "Open O4"),
    ("E18", "S6 -> L3", "written read lost", "Open O1 ([T,F])"),
    ("E19", "L2 -> L4", "persist fails", "---"),
    ("L2 exit", "L2 -> S0", "boot ID / 5 s silence", "Open O5"),
    ("Ghost 1", "S6 -> L3 (eaddb6e1)", "expired by query", "Replaced (H7)"),
    ("Ghost 2", "S5 (eaddb6e1)", "read skipped", "Replaced (H5)"),
)
# Line anchors from the A1 condition column (Ghost 1 has none in A1; ours is below).
ANCHOR = {
    "E0": ":1686-1689, 1887", "E1": ":2100-2109", "E2": ":2209-2213, 2227",
    "E3": ":2214-2226", "E4": ":2110-2118", "E5": ":1906-1908", "E6": ":1909-1914",
    "E7": ":1887-1905", "E8": ":1813-1824, 2037-2078", "E9": ":2091-2099, 2241-2266",
    "E10": ":1821-1824, 2083-2090", "E11a": ":1979-1983, 2011-2012",
    "E11b": ":1984-1993, 2007-2010", "E11c": ":1800-1811, 1855-1874, 1994-1995",
    "E11d": ":1790-1798, 1838-1853, 1984-1986", "E12": ":2082-2090", "E13": ":2289-2296",
    "E14": ":2255-2263, 2297-2306", "E15": ":2088, 2097", "E16": ":2177-2208",
    "E17": ":2157-2163, 2193-2207", "E18": ":1692-1718", "E19": ":2164-2169",
    "L2 exit": ":948-1037, 1192-1309", "Ghost 2": ":2214-2215 (eaddb6e1)",
}
GHOST1_ANCHOR = ":1721-1736@eaddb6e (expire call :1725)"

# Boxes: name -> (x0, y0, x1, y1, style, text lines). Runs: (kind, text) with kinds
# id (bold ink), g (ink), f (finding triangle + ink id), n (slatedeep note),
# gid / gg (ghost id / words, slatedeep), gl (ghost glyph).
BOXES = {
    "S0": (3.85, 3.56, 4.45, 4.00, "state", [[("id", "S0")], [("g", "steady")]]),
    "S1": (2.36, 3.56, 2.96, 4.00, "state", [[("id", "S1")], [("g", "verify read")]]),
    "S2": (0.94, 3.56, 1.60, 4.00, "state", [[("id", "S2")], [("g", "querying")]]),
    "S3": (0.92, 2.52, 1.62, 2.96, "pending", [[("id", "S3")], [("g", "setup owed")]]),
    "S5": (2.34, 2.52, 3.19, 2.96, "pending", [[("id", "S5")], [("g", "re-setup burst")]]),
    "S6": (3.85, 2.52, 4.45, 2.96, "half",
           [[("id", "S6")], [("g", "awaiting")], [("g", "read-back")]]),
    "S7": (1.66, 1.79, 2.16, 2.23, "pending",
           [[("id", "S7")], [("g", "BusError")], [("g", "retry")]]),
    "S4": (0.28, 0.52, 3.40, 1.50, "composite", None),
    "S4a": (0.36, 0.62, 1.04, 1.26, "inner",
            [[("id", "S4a")], [("g", "confirmation")], [("g", "window open")]]),
    "S4b": (2.06, 1.04, 3.32, 1.26, "inner", [[("id", "S4b"), ("g", "baseline sent")]]),
    "S4c": (2.06, 0.62, 3.32, 0.84, "inner", [[("id", "S4c"), ("g", "hover watch armed")]]),
    "L1": (5.33, 0.62, 6.44, 1.44, "block",
           [[("id", "L1"), ("g", "source refused")], [("g", "50.4 V clamp written")],
            [("g", "+ setup_error")], [("n", "clears on E7")]]),
    "L2": (5.33, 2.52, 6.44, 2.96, "block",
           [[("id", "L2"), ("g", "key_cycle_owed")], [("g", "persisted to state file")]]),
    "L3": (5.33, 1.80, 6.44, 2.28, "advisory",
           [[("id", "L3"), ("g", "readback_lost")], [("g", "advisory")],
            [("n", "until daemon restart")]]),
    "L4": (4.55, 3.94, 6.44, 4.48, "block",
           [[("id", "L4"), ("g", "persist error")],
            [("g", "\u201ccould not persist \u2026 shut the PC down")],
            [("g", "and pull the XT90-S key for 5 s\u201d")],
            [("n", "no reset in code")]]),
}
S4_HEADER = (0.36, 1.38, [("id", "S4"), ("g", "bench source not confirmed")])
ORIGINS = ((1.40, 4.405, "any state"),)          # the E4 / E7 bus
JUNCTIONS = ((1.27, 4.44), (1.50, 2.01), (2.40, 2.01))
# Edges allowed inside the S4 composite (they join its inner boxes).
INSIDE_S4 = {"E9", "E11a", "E11c", "E14"}


def L(x, y, ha, *lines):
    return (x, y, ha, [list(ln) for ln in lines])


# Edges: id, ghost?, paths [(kind, points, from box, to box)], dots, labels.
EDGES = [
    dict(id="E0", paths=[("arrow", [(0.34, 2.62), (0.92, 2.62)], None, "S3")],
         dots=[(0.34, 2.62, 5.0)],
         labels=[L(0.08, 2.47, "left", [("id", "E0")], [("g", "no configure reply")],
                   [("n", "(else start in S0)")])]),
    dict(id="E1", paths=[("arrow", [(3.85, 3.88), (2.96, 3.88)], "S0", "S1")],
         labels=[L(3.405, 3.935, "center", [("id", "E1"), ("g", "every 10.0 s")])]),
    dict(id="E2", paths=[("arrow", [(2.96, 3.68), (3.85, 3.68)], "S1", "S0")],
         labels=[L(3.405, 3.555, "center", [("id", "E2"), ("g", "read matches")])]),
    dict(id="E3", paths=[("arrow", [(2.52, 3.56), (2.52, 3.20), (1.52, 3.20), (1.52, 2.96)],
                          "S1", "S3")],
         labels=[L(1.60, 3.40, "left", [("id", "E3"), ("f", "O6")],
                   [("g", "read differs")])]),
    dict(id="E4", paths=[("arrow", [(1.27, 4.44), (1.27, 4.00)], None, "S2")],
         dots=[(1.27, 4.44, 2.6)],
         labels=[L(1.21, 4.25, "right", [("id", "E4")], [("g", "board quiet")])]),
    dict(id="E5", paths=[("arrow", [(1.60, 3.70), (2.05, 3.70), (2.05, 4.20), (4.00, 4.20),
                                    (4.00, 4.00)], "S2", "S0")],
         labels=[L(2.25, 4.255, "left", [("id", "E5"), ("g", "reply, no restart")])]),
    dict(id="E6", paths=[("arrow", [(1.27, 3.56), (1.27, 2.96)], "S2", "S3")],
         labels=[L(1.21, 3.32, "right", [("id", "E6")], [("g", "restart detected")])]),
    dict(id="E7", paths=[("arrow", [(1.36, 4.44), (0.20, 4.44), (0.20, 2.86), (0.92, 2.86)],
                          None, "S3")],
         labels=[L(0.26, 3.86, "left", [("id", "E7")], [("g", "gap > silence")])]),
    dict(id="E8", paths=[("arrow", [(1.04, 2.52), (1.04, 1.50)], "S3", "S4")],
         labels=[L(0.98, 2.02, "right", [("id", "E8")], [("g", "source = bench")])]),
    dict(id="E9", paths=[("arrow", [(1.04, 1.15), (2.06, 1.15)], "S4a", "S4b")],
         labels=[L(1.09, 1.205, "left", [("id", "E9"), ("g", "baseline sent")])]),
    dict(id="E10", paths=[("arrow", [(3.06, 1.50), (3.06, 2.52)], "S4", "S5")],
         labels=[L(3.12, 2.10, "left", [("id", "E10")], [("g", "bench confirmed")])]),
    dict(id="E11a", paths=[("arrow", [(1.04, 0.73), (2.06, 0.73)], "S4a", "S4c")],
         labels=[L(1.09, 0.97, "left", [("id", "E11a"), ("f", "O3")],
                   [("g", "out-of-range frame")])]),
    dict(id="E11b", paths=[("arrow", [(3.40, 1.34), (5.33, 1.34)], "S4", "L1")],
         labels=[L(3.48, 1.395, "left", [("id", "E11b"), ("g", "out of range 0.8 s")])]),
    dict(id="E11c", paths=[("arrow", [(3.32, 0.73), (5.33, 0.73)], "S4c", "L1")],
         labels=[L(3.48, 0.785, "left", [("id", "E11c"), ("g", "hover 2.4 s"),
                                        ("f", "O2")]),
                 L(3.48, 0.605, "left", [("gl", ""), ("n", "prev. eaddb6e1")])]),
    dict(id="E11d", paths=[("arrow", [(4.27, 1.04), (5.33, 1.04)], None, "L1")],
         labels=[L(3.48, 1.005, "left", [("n", "any bench state")]),
                 L(5.27, 1.095, "right", [("id", "E11d"), ("g", "high 1.6 s / 3.2 s")])]),
    dict(id="E12", paths=[("arrow", [(1.62, 2.74), (2.34, 2.74)], "S3", "S5")],
         labels=[L(1.98, 2.795, "center", [("id", "E12")]),
                 L(1.98, 2.610, "center", [("g", "source = pack")])]),
    dict(id="E13", paths=[("arrow", [(3.19, 2.74), (3.85, 2.74)], "S5", "S6")],
         labels=[L(3.52, 2.795, "center", [("id", "E13")]),
                 L(3.52, 2.610, "center", [("g", "burst sent")])]),
    dict(id="E14", paths=[("arrow", [(2.40, 2.52), (2.40, 2.01)], "S5", None),
                          ("arrow", [(2.40, 1.26), (2.40, 2.01)], "S4b", None),
                          ("arrow", [(2.40, 2.01), (2.16, 2.01)], None, "S7")],
         dots=[(2.40, 2.01, 2.6)],
         labels=[L(2.46, 2.13, "left", [("id", "E14")], [("g", "BusError")],
                   [("n", "[T,F] origin")])]),
    dict(id="E15", paths=[("arrow", [(1.66, 2.01), (1.50, 2.01), (1.50, 2.52)], "S7", "S3"),
                          ("arrow", [(1.50, 2.01), (1.50, 1.50)], None, "S4")],
         dots=[(1.50, 2.01, 2.6)],
         labels=[L(1.56, 1.60, "left", [("id", "E15"), ("g", "retry due")])]),
    dict(id="E16", paths=[("arrow", [(4.25, 2.96), (4.25, 3.56)], "S6", "S0")],
         labels=[L(4.31, 3.30, "left", [("id", "E16"), ("f", "O1")],
                   [("g", "read-back matches")])]),
    dict(id="E17", paths=[("arrow", [(4.45, 2.74), (5.33, 2.74)], "S6", "L2")],
         labels=[L(4.89, 2.795, "center", [("id", "E17"), ("f", "O4")]),
                 L(4.89, 2.610, "center", [("g", "read-back differs")])]),
    dict(id="E18", paths=[("arrow", [(4.33, 2.52), (4.33, 2.18), (5.33, 2.18)], "S6", "L3")],
         labels=[L(4.40, 2.42, "left", [("id", "E18"), ("f", "O1")],
                   [("g", "written read lost")])]),
    dict(id="E19", paths=[("arrow", [(6.30, 2.96), (6.30, 3.94)], "L2", "L4")],
         labels=[L(6.24, 3.50, "right", [("id", "E19")], [("g", "persist fails")])]),
    dict(id="L2 exit", paths=[("arrow", [(5.55, 2.96), (5.55, 3.84), (4.45, 3.84)], "L2", "S0")],
         labels=[L(4.51, 3.715, "left", [("id", "L2 exit"), ("f", "O5")],
                   [("g", "boot ID / 5 s silence")])]),
    dict(id="Ghost 1", ghost=True,
         paths=[("arrow", [(4.02, 2.52), (4.02, 1.90), (5.33, 1.90)], "S6", "L3")],
         labels=[L(4.08, 1.79, "left", [("gid", "Ghost 1"), ("gg", "eaddb6e1")],
                   [("gg", "expired by query")])]),
    dict(id="Ghost 2", ghost=True,
         paths=[("arrow", [(2.86, 2.96), (2.86, 3.12), (3.10, 3.12), (3.10, 2.96)], "S5", "S5")],
         labels=[L(3.16, 3.18, "left", [("gid", "Ghost 2"), ("gg", "eaddb6e1")],
                   [("gg", "read skipped")])]),
]

KEY_ROWS = (
    (0.335, (("pending", "board_block refuses (setup pending)"),
            ("half", "refuses only while a written read is queued"),
            ("block", "blocking latch (board_block)"))),
    (0.195, (("advisory", "advisory, never blocks"),
            ("finding", "open issue (Section 10); O1 = [T,F]"),
            ("ghost", "replaced at 14990fa5 (prior)"))),
)
FOOTER = ("S and L labels are the author's, not code identifiers; read from powerboard.py "
          "at 14990fa5. Nothing here has run on a power board.")
FOOTER_Y = 0.038
KEY_GLYPH = 0.20
KEY_TEXT_DX = 0.25


# ---------------------------------------------------------------------------
# Checks on the frozen data
# ---------------------------------------------------------------------------
def _edge_runs(e):
    return [run for (_x, _y, _ha, lines) in e["labels"] for ln in lines for run in ln]


def self_check():
    ids = [e["id"] for e in EDGES]
    a1_ids = [row[0] for row in A1]
    if sorted(ids) != sorted(a1_ids) or len(set(ids)) != len(ids):
        raise c.P06FigureError("fig03: drawn edges %s != A1 rows %s" % (sorted(ids), sorted(a1_ids)))
    for eid, _ft, guard, _f in A1:
        if len(guard) > 18 and eid != "L2 exit":
            raise c.P06FigureError("fig03: guard %r of %s is over 18 characters" % (guard, eid))
    guards = {row[0]: row[2] for row in A1}
    finds = {row[0]: row[3] for row in A1}
    for e in EDGES:
        runs = _edge_runs(e)
        words = [s for k, s in runs if k in ("g", "gg")]
        if guards[e["id"]] not in words:
            raise c.P06FigureError("fig03: %s does not print its A1 guard %r" % (e["id"], guards[e["id"]]))
        tri = [s for k, s in runs if k == "f"]
        is_open = finds[e["id"]].startswith("Open")
        if bool(tri) != is_open:
            raise c.P06FigureError("fig03: %s triangle %r vs A1 finding %r" % (e["id"], tri, finds[e["id"]]))
        for s in tri:
            if s.replace(" ", "") not in finds[e["id"]].replace(" ", ""):
                raise c.P06FigureError("fig03: %s finding %r not in A1 %r" % (e["id"], s, finds[e["id"]]))
        if finds[e["id"]].startswith("Replaced") != bool(e.get("ghost")):
            raise c.P06FigureError("fig03: %s ghost style vs A1 %r" % (e["id"], finds[e["id"]]))
    notes = {e["id"]: [s for k, s in _edge_runs(e) if k == "n"] for e in EDGES}
    if "[T,F] origin" not in notes["E14"] or finds["E14"] != "[T,F] origin":
        raise c.P06FigureError("fig03: E14 must carry the '[T,F] origin' note")
    if not any("prev. eaddb6e1" in s for s in notes["E11c"]):
        raise c.P06FigureError("fig03: E11c must carry the previous-behavior note")
    return len(ids)


def _a1_path():
    return os.path.normpath(os.path.join(c.HERE, "..", "sections", "13_appendices.tex"))


def _norm(s):
    s = re.sub(r"\\(?:SI|tkqty)\{([^}]*)\}\{\\second\}", r"\1 s", s)
    s = re.sub(r"\\(?:SI|tkqty)\{([^}]*)\}\{\\volt\}", r"\1 V", s)
    s = s.replace("\\tfqueue{}", "[T,F]").replace("\\tfqueue", "[T,F]")
    s = s.replace("\\tflag{}", "T").replace("\\tflag", "T")
    s = s.replace("\\fflag{}", "F").replace("\\fflag", "F")
    s = s.replace("$>$", ">").replace("$\\to$", "->")
    for _ in range(4):
        s = re.sub(r"\\(?:text(?:tt|sf)|mbox)\{([^{}]*)\}", r"\1", s)
    s = s.replace("\\nobreakdash--", "-").replace("\\penalty80{}", "")
    s = s.replace("\\_", "_").replace("~", " ").replace("\\ ", " ")
    s = re.sub(r"(?<=\d)--(?=\d)", "-", s)
    return " ".join(s.split())


def verify_against_a1():
    """Re-read Table A1 and compare it with the frozen rows. Returns a note."""
    path = _a1_path()
    if not os.path.isfile(path):
        return "Table A1 not reachable; frozen rows used"
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    rows = {}
    for lbl in ("\\label{tab:A1_monitor_edges}", "\\label{tab:A1b_monitor_edges}"):
        start = text.find(lbl)
        if start < 0:
            continue
        endfoot = text.find("\\endlastfoot", start)
        endlt = text.find("\\end{xltabular}", start)
        if endlt < 0:
            endlt = text.find("\\end{longtable}", start)
        if endfoot >= 0 and endlt >= 0 and endfoot < endlt:
            body = text[endfoot + len("\\endlastfoot"):endlt]
        else:
            body = text[text.find("\\midrule", start):text.find("\\bottomrule", start)]
        for raw in body.splitlines():
            raw = raw.strip()
            if not raw or raw.startswith("\\midrule"):
                continue
            raw = re.sub(r"\\\\\s*$", "", raw)
            cells = [_norm(x) for x in re.split(r"(?<!\\)&", raw)]
            if len(cells) != 5:
                raise c.P06FigureError("fig03: A1 row has %d cells: %r" % (len(cells), raw[:60]))
            rows[cells[0]] = cells
    frozen = {r[0]: r for r in A1}
    if set(rows) != set(frozen):
        raise c.P06FigureError("fig03: A1 edges %s != frozen %s" % (sorted(rows), sorted(frozen)))
    for eid, (_e, ft, guard, cond, find) in rows.items():
        _fe, fft, fguard, ffind = frozen[eid]
        if (ft, guard, find) != (fft, fguard, ffind):
            raise c.P06FigureError("fig03: A1 %s reads (%r, %r, %r), frozen (%r, %r, %r)"
                                   % (eid, ft, guard, find, fft, fguard, ffind))
        if eid in ANCHOR and ANCHOR[eid] not in cond:
            raise c.P06FigureError("fig03: A1 %s anchor %r not in %r" % (eid, ANCHOR[eid], cond))
    return "edges, guards, from/to, findings and anchors match Table A1 (%d rows)" % len(rows)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def _run_style(kind):
    color = c.SLATEDEEP if kind in ("n", "gid", "gg") else c.INK
    weight = "bold" if kind in ("id", "gid") else "normal"
    return color, weight


def _run_width(ax, kind, s):
    if kind == "gl":
        return GL_W
    _col, weight = _run_style(kind)
    w = c.text_width(ax, s, weight=weight)
    return w + TRI_SLOT if kind == "f" else w


def draw_line(ax, x, y, parts, ha="left"):
    widths = [_run_width(ax, k, s) for k, s in parts]
    total = sum(widths) + RUN_GAP * (len(parts) - 1)
    x0 = x - total / 2.0 if ha == "center" else (x - total if ha == "right" else x)
    xx = x0
    for (kind, s), w in zip(parts, widths):
        if kind == "gl":
            c.line(ax, [xx, xx + GL_W], [y + CAP / 2.0] * 2, color=c.SLATE, lw=c.LW_AXIS,
                   ls=GHOST_LS)
        elif kind == "f":
            c.finding(ax, xx + TRI_W / 2.0, y + CAP / 2.0)
            c.txt(ax, xx + TRI_SLOT, y, s)
        else:
            col, weight = _run_style(kind)
            c.txt(ax, xx, y, s, color=col, weight=weight)
        xx += w + RUN_GAP
    return x0, x0 + total


def stack(ax, x, y, lines, ha="left"):
    for k, parts in enumerate(lines):
        draw_line(ax, x, y - k * LH, parts, ha)


def draw_box(ax, name):
    x0, y0, x1, y1, style, lines = BOXES[name]
    w, h = x1 - x0, y1 - y0
    if style == "state":
        c.rect(ax, x0, y0, w, h, fc="none", ec=c.INK, lw=c.LW_BOX, z=2)
    elif style in ("pending", "composite"):
        c.rect(ax, x0, y0, w, h, fc=PEND, ec="none", lw=0, z=1)
        c.rect(ax, x0, y0, w, h, fc="none", ec=c.INK, lw=c.LW_BOX, z=2)
    elif style == "half":
        ax.add_patch(Polygon([(x0, y0), (x1, y0), (x0, y1)], closed=True, facecolor=PEND,
                             edgecolor="none", zorder=1))
        c.rect(ax, x0, y0, w, h, fc="none", ec=c.INK, lw=c.LW_BOX, z=2)
    elif style == "inner":
        c.rect(ax, x0, y0, w, h, fc="none", ec=c.INK, lw=c.LW_BOX, z=2.2)
    elif style == "block":
        c.double_rect(ax, x0, y0, w, h, ec=c.VERMILION, lw=c.LW_BOX, z=2)
    elif style == "advisory":
        c.rect(ax, x0, y0, w, h, fc="none", ec=c.SKY, lw=0.7, ls=c.dash("sky"), z=2)
    else:
        raise c.P06FigureError("fig03: unknown box style %r" % style)
    if lines:
        n = len(lines)
        mid = (y0 + y1) / 2.0
        first = mid + ((n - 1) * LH + CAP) / 2.0 - CAP
        stack(ax, (x0 + x1) / 2.0, first, lines, ha="center")


def draw_edge(ax, e):
    col = c.SLATE if e.get("ghost") else c.INK
    ls = GHOST_LS if e.get("ghost") else "-"
    for kind, pts, _src, _dst in e["paths"]:
        if kind == "arrow":
            c.arrow(ax, pts, color=col, lw=c.LW_AXIS, ls=ls, z=3)
        else:
            c.line(ax, [p[0] for p in pts], [p[1] for p in pts], color=col, lw=c.LW_AXIS,
                   ls=ls, z=3)
    for x, y, ms in e.get("dots", ()):
        ax.plot([x], [y], ls="none", marker="o", ms=ms, mfc=c.INK, mec=c.INK, mew=0.0,
                zorder=5)
    for x, y, ha, lines in e["labels"]:
        stack(ax, x, y, lines, ha)


def _key_glyph(ax, kind, x, y):
    yc = y + CAP / 2.0
    g, h = KEY_GLYPH, 0.10
    if kind == "pending":
        c.rect(ax, x, yc - h / 2, g, h, fc=PEND, ec="none", lw=0, z=1)
        c.rect(ax, x, yc - h / 2, g, h, fc="none", ec=c.INK, lw=c.LW_BOX, z=2)
    elif kind == "half":
        ax.add_patch(Polygon([(x, yc - h / 2), (x + g, yc - h / 2), (x, yc + h / 2)], closed=True,
                             facecolor=PEND, edgecolor="none", zorder=1))
        c.rect(ax, x, yc - h / 2, g, h, fc="none", ec=c.INK, lw=c.LW_BOX, z=2)
    elif kind == "block":
        c.double_rect(ax, x, yc - h / 2, g, h, ec=c.VERMILION, lw=c.LW_BOX, z=2)
    elif kind == "advisory":
        c.rect(ax, x, yc - h / 2, g, h, fc="none", ec=c.SKY, lw=0.7, ls=c.dash("sky"), z=2)
    elif kind == "finding":
        c.finding(ax, x + g / 2.0, yc)
    elif kind == "ghost":
        c.arrow(ax, [(x, yc), (x + g, yc)], color=c.SLATE, lw=c.LW_AXIS, ls=GHOST_LS, z=3)


def draw_key(ax):
    """Three key columns on two rows, columns sized from the measured texts."""
    ncol = 3
    widths = [max(c.text_width(ax, row[1][k][1]) for row in KEY_ROWS) for k in range(ncol)]
    used = sum(KEY_TEXT_DX + w for w in widths)
    x_left, x_right = 0.08, W - 0.08
    gap = (x_right - x_left - used) / (ncol - 1)
    if gap < 0.12:
        raise c.P06FigureError("fig03: key columns too tight (gap %.3f in)" % gap)
    xs, x = [], x_left
    for w in widths:
        xs.append(x)
        x += KEY_TEXT_DX + w + gap
    for y, items in KEY_ROWS:
        for (kind, s), x in zip(items, xs):
            _key_glyph(ax, kind, x, y)
            c.txt(ax, x + KEY_TEXT_DX, y, s)


# ---------------------------------------------------------------------------
# Geometry checks (edges against edges and boxes; margins)
# ---------------------------------------------------------------------------
def _ortho_inter(a, b, p, q, eps=1e-9):
    ah, ph = abs(a[1] - b[1]) < eps, abs(p[1] - q[1]) < eps
    ax0, ax1 = sorted((a[0], b[0]))
    ay0, ay1 = sorted((a[1], b[1]))
    px0, px1 = sorted((p[0], q[0]))
    py0, py1 = sorted((p[1], q[1]))
    if ah != ph:
        (hx0, hx1, hy), (vx, vy0, vy1) = (((ax0, ax1, a[1]), (p[0], py0, py1)) if ah
                                          else ((px0, px1, p[1]), (a[0], ay0, ay1)))
        if hx0 - eps <= vx <= hx1 + eps and vy0 - eps <= hy <= vy1 + eps:
            return [(vx, hy)]
        return []
    if ah:
        if abs(a[1] - p[1]) > eps:
            return []
        lo, hi = max(ax0, px0), min(ax1, px1)
        return [(lo, a[1]), (hi, a[1])] if lo <= hi + eps else []
    if abs(a[0] - p[0]) > eps:
        return []
    lo, hi = max(ay0, py0), min(ay1, py1)
    return [(a[0], lo), (a[0], hi)] if lo <= hi + eps else []


def _on_border(pt, name, eps=1e-9):
    x0, y0, x1, y1 = BOXES[name][:4]
    x, y = pt
    on_v = (abs(x - x0) < eps or abs(x - x1) < eps) and y0 - eps <= y <= y1 + eps
    on_h = (abs(y - y0) < eps or abs(y - y1) < eps) and x0 - eps <= x <= x1 + eps
    return on_v or on_h


def edge_problems():
    probs, segs = [], []
    for e in EDGES:
        for _kind, pts, src, dst in e["paths"]:
            for a, b in zip(pts[:-1], pts[1:]):
                if abs(a[0] - b[0]) > 1e-9 and abs(a[1] - b[1]) > 1e-9:
                    probs.append("fig03: %s segment %s-%s is not orthogonal" % (e["id"], a, b))
                segs.append((e["id"], a, b))
            if src and not _on_border(pts[0], src):
                probs.append("fig03: %s does not start on %s" % (e["id"], src))
            if dst and not _on_border(pts[-1], dst):
                probs.append("fig03: %s does not end on %s" % (e["id"], dst))
    for i in range(len(segs)):
        ei, a, b = segs[i]
        for j in range(i + 1, len(segs)):
            ej, p, q = segs[j]
            if ei == ej:
                continue
            for pt in _ortho_inter(a, b, p, q):
                if not any(abs(pt[0] - jx) < 1e-6 and abs(pt[1] - jy) < 1e-6
                           for jx, jy in JUNCTIONS):
                    probs.append("fig03: %s meets %s at (%.2f, %.2f)" % (ei, ej, pt[0], pt[1]))
    shrink = 0.01
    for eid, a, b in segs:
        for name, (x0, y0, x1, y1, _st, _ln) in BOXES.items():
            if name == "S4" and eid in INSIDE_S4:
                continue
            if c._seg_hits_box(a[0], a[1], b[0], b[1], x0 + shrink, y0 + shrink,
                               x1 - shrink, y1 - shrink):
                probs.append("fig03: %s crosses the inside of %s" % (eid, name))
    return probs


def margin_problems(fig, ax):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    dpi = fig.dpi
    fw, fh = fig.get_size_inches()
    probs = []

    def check(what, bb):
        m = min(bb.x0 / dpi, bb.y0 / dpi, fw - bb.x1 / dpi, fh - bb.y1 / dpi)
        if m < MARGIN - 1e-9:
            probs.append("fig03: %s is %.3f in from the canvas edge" % (what, m))

    for t in c._drawn_texts(fig):
        check("text %r" % t.get_text(), t.get_window_extent(r))
    for p in ax.patches:
        check("patch at %s" % (p.get_window_extent(r).bounds,), p.get_window_extent(r))
    for ln in ax.lines:
        check("line", ln.get_window_extent(r))
    return probs


META = {
    "stem": "fig03_monitor_state_machine",
    "width": "wide",
    "height_in": H,
    "design_height_in": 3.66,
    "height_note": "taller than the 16:9 design height so all 26 edges keep a direct label "
                   "with no crossings",
    "tex": "sections/04_monitor_state_machine.tex:11-17 (figure*, \\tkwidegraphic; caption :14-15)",
    "sources": [PB + "@14990fa5", PB + "@eaddb6e", SAFETY + "@14990fa5", "docs/build.md@14990fa5",
                "sections/13_appendices.tex (Table A1)", REP % (22, "{opus,carbon,neon}"),
                REP % (21, "{opus,neon}")],
    "provenance": (
        [("S0 steady", "set up, nothing pending", "committed-code", PB + ":1876-2155"),
         ("S1 verify read", "every VERIFY_EVERY", "committed-code", PB + ":2100-2109"),
         ("S2 querying", "at most every QUERY_EVERY", "committed-code", PB + ":2110-2118"),
         ("S3 setup owed", "after a restart or a silence", "committed-code", PB + ":1887-1914"),
         ("S4 bench source not confirmed", "composite of S4a, S4b, S4c", "committed-code",
          PB + ":2037-2099"),
         ("S4a confirmation window open", "-", "committed-code", PB + ":2037-2078, :1813-1824"),
         ("S4b baseline sent", "flag", "committed-code", PB + ":2091-2099, :2241-2266"),
         ("S4c hover watch armed", "flag", "committed-code", PB + ":1979-1983, :2011-2012"),
         ("S5 re-setup burst", "-", "committed-code", PB + ":2082-2090, :2268-2306"),
         ("S6 awaiting read-back", "-", "committed-code", PB + ":2177-2227"),
         ("S7 BusError retry", "every QUERY_EVERY", "committed-code", PB + ":2297-2306, :2255-2263"),
         ("pending fill", "S3, S4, S5, S7; S6 while a written read is queued", "committed-code",
          PB + ":1720-1738, :1769-1772; " + SAFETY + ":826-833"),
         ("L1 source refused", "50.4 V clamp + setup_error; cleared by a silence restart (E7)",
          "committed-code", PB + ":1826-1874, :1887-1895 (clear :1891)"),
         ("L2 key_cycle_owed", "persisted; cleared by acknowledge_key_cycle or --wait-cycle",
          "committed-code", PB + ":2157-2163, :1192-1309, :948-1037"),
         ("L3 readback_lost", "advisory; until daemon restart", "committed-code",
          PB + ":1692-1718; docs/build.md:1037-1043"),
         ("L4 persist error", "no reset in code", "committed-code", PB + ":2157-2169, :1682"),
         ("L4 quoted message", "could not persist ... shut the PC down and pull the XT90-S key "
          "for 5 s", "committed-code", PB + ":2165-2167"),
         ("blocking latches", "L1, L2, L4 through board_block", "committed-code",
          SAFETY + ":826-833"),
         ("board_block gates", "stand, walk, set_velocity, set_arms", "committed-code",
          "lowlevel/control.py:493, :524; lowlevel/daemon.py:594, :620"),
         ("E11d origin", "any state while source = bench", "committed-code", PB + ":1789-1798")]
        + [("%s %s" % (eid, guard), ft, "committed-code",
            PB + (":2214-2215@eaddb6e" if eid == "Ghost 2" else (ANCHOR[eid] if eid in ANCHOR else GHOST1_ANCHOR)))
           for eid, ft, guard, _f in A1]
        + [("VERIFY_EVERY", "10.0 s", "committed-code", PB + ":1514"),
           ("QUERY_EVERY", "1.0 s", "committed-code", PB + ":1510"),
           ("BENCH_REGEN_WINDOW", "0.8 s", "committed-code", PB + ":1517"),
           ("BENCH_CONFIRM_TIMEOUT", "2.4 s", "committed-code", PB + ":1523"),
           ("BENCH_HIGH_DUTY_MIN / BENCH_HIGH_WINDOW", "1.6 s / 3.2 s", "committed-code",
            PB + ":1532, :1529"),
           ("KEY_CYCLE_MIN_SILENCE", "5.0 s", "committed-code", PB + ":62"),
           ("FULL_CHARGE[PACK]", "50.4 V", "committed-code", PB + ":76"),
           ("R22-A-5 on E3", "open", "reviewer-probe", REP % (22, "opus") + ":170"),
           ("R22-A-2 on E11a", "open", "reviewer-probe", REP % (22, "opus") + ":121"),
           ("R22-B-2 / C-2 on E11c", "open", "reviewer-probe",
            REP % (22, "carbon") + ":76; " + REP % (22, "neon") + ":67"),
           ("[T,F] on E16 and E18 (R22-A-1, B-1, C-1)", "open, all three seats",
            "reviewer-probe", REP % (22, "opus") + ":55; " + REP % (22, "carbon") + ":26; "
            + REP % (22, "neon") + ":27"),
           ("R22-A-3 on E17", "open", "reviewer-probe", REP % (22, "opus") + ":146"),
           ("R22-A-4 on L2 exit", "open", "reviewer-probe", REP % (22, "opus") + ":156"),
           ("R21-A-1 (Ghost 1)", "replaced at 14990fa5", "reviewer-probe",
            REP % (21, "opus") + ":49-56"),
           ("R21-C-1 (Ghost 2)", "replaced at 14990fa5", "reviewer-probe",
            REP % (21, "neon") + ":31"),
           ("R21-A-2 (note under E11c)", "hover-timeout message at eaddb6e", "reviewer-probe",
            REP % (21, "opus") + ":101")]
    ),
    "flags": [
        "Finding ids are set in ink beside the mauve hollow triangle (house text-colour rule), "
        "not in purple as the design plan asks.",
        "Height 4.60 in against the 3.66 in design height, so every edge keeps a direct label.",
        "Layout departs from the plan's grid and fig03_layout.json is not produced: latches run "
        "L4 (top right), L2, L3, L1 so no edges cross; E15 is drawn as a fork, E14 as a merge, "
        "and E4/E7 as one 'any state' bus.",
        "L2 exit's guard 'boot ID / 5 s silence' is 21 characters (plan limit 18), as in Table A1.",
        "The [T,F] triangles on E16 and E18 are abbreviated; the key defines [T,F] as R22-A-1, "
        "B-1, C-1 (Table A1: 'Open [T,F] (all 3 seats)').",
        "Ghost edges carry no triangle; R21-A-2 (a diagnostics finding, not an edge) is a "
        "slatedeep note under E11c.",
        "Ghosts are drawn slate dashed rather than hair grey: hair has 1.57:1 contrast on white, "
        "slate 4.84:1 (WCAG 1.4.11 asks 3:1 for graphics).",
        "S6's partial pending fill is a lower-left half fill, explained in the key.",
        "board_block is cited as lowlevel/safety.py:826-833; 04_monitor_state_machine.tex:69 "
        "cites safety.py:819-833 (which adds _board_reasons :819-824).",
        "E11d leaves an 'any bench state' origin: _sustained_bench_overvoltage (:1789-1798) runs "
        "whenever source = bench, not only inside S4.",
        "L1, L3 and L4 clearing actions are written inside their boxes, not drawn as exit "
        "arrows: only L2's exit is a Table A1 row, and the caption promises one edge per row.",
        "The double-border key reads 'blocking latch (board_block)', as the caption does. "
        "board_block gates stand, walk, set_velocity and set_arms (lowlevel/control.py:493, "
        ":524; lowlevel/daemon.py:594, :620); 04_monitor_state_machine.tex:76 names only "
        "stand, walk and set_arms while citing daemon.py:594, which is rpc_set_velocity.",
    ],
}


def main():
    n_edges = self_check()
    note = verify_against_a1()
    fig, ax = c.canvas("wide", H)
    ax.set_ylim(-DY, H - DY)
    for name in BOXES:
        draw_box(ax, name)
    x, y, parts = S4_HEADER
    draw_line(ax, x, y, parts)
    for x, y, s in ORIGINS:
        c.txt(ax, x, y, s, color=c.SLATEDEEP)
    drawn = {}
    for e in EDGES:
        draw_edge(ax, e)
        drawn[e["id"]] = drawn.get(e["id"], 0) + 1
    if any(v != 1 for v in drawn.values()):
        raise c.P06FigureError("fig03: edges drawn more than once: %r" % drawn)
    draw_key(ax)
    fw = c.text_width(ax, FOOTER, style="italic")
    if 0.08 + fw > W - 0.08:
        raise c.P06FigureError("fig03: footer is %.2f in wide" % fw)
    c.footer(ax, 0.08, FOOTER_Y, FOOTER)
    extra = edge_problems() + margin_problems(fig, ax)
    c.save(fig, META["stem"], geometry=True, extra_problems=extra)
    return "fig03: %d edges; %s" % (n_edges, note)


if __name__ == "__main__":
    c.run_main(lambda: print(main()))
