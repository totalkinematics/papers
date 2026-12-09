"""Figure 4 of tk2026p11: elbow-stack plate lanes in arm-local X at R10, R11 and provisional R12.

Every plate interval is measured from the revision's STL. The mesh is cut by
planes z = const at two stations in the part frame, the cut is mapped through
the part's instance pose (cad/assembly.py instances), and its X range is
taken. The arm (carriage) frame shares its X axis and X origin with every arm
link at every pose (link frames differ by a rotation about X and a Y-Z shift);
a probe checks this at four poses. So STL X is arm-local X.

Each measured interval is cross-checked against parameter arithmetic read
from that revision (cad/parameters.py values, cad/parts.py formulas) and
against the numbers printed in the figure caption. Dowel lengths come from
docs/assembly.md at the same revision. Mismatches go to stdout and to
figures/data/fig04_plate_intervals.json.

Run from the paper folder, with P11_REV_ROOT and TK_FONT_DIR set:
    python3 -B figures/scripts/fig04_elbow_stack.py
"""
import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402

# Headless backend: the macosx default truncates figure sizes to whole pixels at figure.dpi.
matplotlib.use("Agg")
import p11common as pc  # noqa: E402

STEM = "fig_elbow_stack_lane_cross_sections_r10_r11_r12"
DATA = pc.DATADIR / "fig04_plate_intervals.json"
CAPTION_TEX = pc.PAPERDIR / "sections" / "05_case_study_elbow_revisions.tex"
REVS = ("r10", "r11", "r12")
FINGERS = ("index", "middle", "ring")
PARTS = ("link1", "link2", "coupler")
SIZE = "M"
TOL = 1e-4  # mm, agreement required between stations, parameters and caption
MARK = "@@fig04-probe@@"
PARAM_NAMES = (
    "PIN_D", "LINK1", "LINK2", "LINK_W", "HUB_R", "PLATE_LINK_T",
    "LINK1_X", "IDLER_X", "COUPLER_X", "LINK2_X",
    "ELBOW_X_STEP", "LINK1_STEP_Z", "LINK2_STEP_Z", "LINK2_ARM_T", "LINK2_ARM_TIP_R",
    "INDEX_ELBOW_X_STEP", "INDEX_LINK2_STEP_Z", "RING_ELBOW_X_STEP", "RING_LINK2_TIP_TILT_DEG",
    "COUPLER_ARM", "COUPLER_PHASE_DEG", "BALL_LINK_STEM_LEN",
)
LANE_PART = {"link1_distal": "link1", "link2_blade": "link2", "link2_hub": "link2", "link2_arm": "link2",
             "link2_at_coupler_pin": "link2", "coupler": "coupler"}


# --------------------------------------------------------------------------- probe (one revision per process)
def probe(rev):
    """Parameters, instance poses and a frame check, from the revision's own cad package."""
    import numpy as np
    R = pc.use_revision(rev)
    P, A, K = R.P, R.A, R.K
    from cad.parts import polar  # same revision as R (use_revision put it on sys.path)

    params = {k: getattr(P, k, None) for k in PARAM_NAMES}
    insts = {}
    for inst in A.instances(SIZE):
        f, _, part = inst.name.partition("_")
        if f in FINGERS and part in PARTS:
            insts[inst.name] = {"shape": inst.shape, "link": inst.link,
                                "local": np.asarray(inst.local, float).tolist()}
    rng = {k: (float(v[0]), float(v[-1])) for k, v in K.HAND_RANGE.items()}
    flex = {"%s_%s" % (f, j): rng["%s_%s" % (f, j)][1] for f in FINGERS for j in ("mcp", "pip")}
    half = {k: 0.5 * v for k, v in flex.items()}
    poses = {
        "HAND_HOME": None,
        "mcp_pip_upper_limits": flex,
        "abd_lower_limits_half_flex": {**half, **{"%s_abd" % f: rng["%s_abd" % f][0] for f in FINGERS}},
        "abd_upper_limits_half_flex": {**half, **{"%s_abd" % f: rng["%s_abd" % f][1] for f in FINGERS}},
    }
    checks, worst = {}, 0.0
    for name, q in poses.items():
        try:
            fr = A.link_frames(SIZE, q)
        except Exception as exc:  # an unreachable pose is reported, not hidden
            checks[name] = {"status": "unreachable", "error": type(exc).__name__}
            continue
        dev = 0.0
        for f in FINGERS:
            inv_c = np.linalg.inv(fr["%s_carriage" % f])
            for part in PARTS:
                key = "%s_%s" % (f, part)
                m = inv_c @ fr[key] @ np.asarray(insts[key]["local"])
                dev = max(dev, abs(m[0, 0] - 1.0), abs(m[0, 1]), abs(m[0, 2]), abs(m[1, 0]), abs(m[2, 0]),
                          abs(m[0, 3]))
        checks[name] = {"status": "ok", "q": q, "max_deviation": float(dev)}
        worst = max(worst, float(dev))
    out = {
        "rev": rev, "commit": R.commit, "params": params, "fingers": list(P.FINGERS), "sizes": list(P.SIZES),
        "instances": insts, "arm_tip_yz": [float(v) for v in polar(P.COUPLER_ARM, P.COUPLER_PHASE_DEG)],
        "frame_check": {"size": SIZE, "poses": checks, "max_deviation": worst,
                        "test": "inv(carriage) @ link @ local has unit X row and column and zero X shift"},
    }
    print(MARK)
    print(json.dumps(out))


def run_probe(rev):
    res = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--probe", rev],
                         capture_output=True, text=True)
    if res.returncode != 0 or MARK not in res.stdout:
        sys.stderr.write(res.stderr[-4000:])
        raise SystemExit("probe failed for %s" % rev)
    return json.loads(res.stdout.split(MARK, 1)[1])


# --------------------------------------------------------------------------- source provenance
_SRC = {}


def src_lines(rev, relpath):
    key = (rev, relpath)
    if key not in _SRC:
        _SRC[key] = (pc.rev_root(rev) / relpath).read_text(encoding="utf-8").splitlines()
    return _SRC[key]


def at(rev, relpath, line):
    return "%s:%d@%s" % (relpath, line, pc.SHORT[rev])


def param_line(rev, name):
    rx = re.compile(r"^(?:[A-Z][A-Z0-9_]*\s*,\s*)*%s(?:\s*,\s*[A-Z][A-Z0-9_]*)*\s*(?::[^=]*)?=(?!=)" % name)
    for i, s in enumerate(src_lines(rev, "cad/parameters.py")):
        if rx.match(s):
            return at(rev, "cad/parameters.py", i + 1)
    raise RuntimeError("%s not assigned in %s cad/parameters.py" % (name, rev))


def code_line(rev, fn, rx):
    lines = src_lines(rev, "cad/parts.py")
    start = next(i for i, s in enumerate(lines) if re.match(r"def %s\(" % fn, s))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("def ")), len(lines))
    for i in range(start, end):
        if re.search(rx, lines[i]):
            return at(rev, "cad/parts.py", i + 1)
    raise RuntimeError("%r not found in %s cad/parts.py %s()" % (rx, rev, fn))


def doc_find(rev, rx, relpath="docs/assembly.md"):
    """(line provenance, match) for the first line of a doc matching rx."""
    for i, s in enumerate(src_lines(rev, relpath)):
        m = re.search(rx, s)
        if m:
            return at(rev, relpath, i + 1), m
    raise RuntimeError("%r not found in %s %s" % (rx, rev, relpath))


# --------------------------------------------------------------------------- parameter arithmetic
def predict(rev, f, p):
    """Plate X intervals from the revision's parameters, with the parts.py lines that build them."""
    T = p["PLATE_LINK_T"]
    out = {}
    t_line = next(at(rev, "cad/parts.py", i + 1) for i, s in enumerate(src_lines(rev, "cad/parts.py"))
                  if s.startswith("T = P.PLATE_LINK_T"))

    def put(lane, x0, x1, formula, names, fn, *rxs):
        out[lane] = {"x0": x0, "x1": x1, "formula": formula,
                     "params": {n: p[n] for n in names},
                     "provenance": [t_line] + [param_line(rev, n) for n in names] + [code_line(rev, fn, r) for r in rxs]}

    put("coupler", p["COUPLER_X"] - T / 2, p["COUPLER_X"] + T / 2, "COUPLER_X - T/2 + [0, T]",
        ["COUPLER_X", "PLATE_LINK_T"], "coupler", r"P\.COUPLER_X - T / 2")
    if rev == "r10":
        x0, b0, a0 = p["LINK1_X"] - T / 2, p["LINK2_X"] - T / 2, p["IDLER_X"] - T / 2
        put("link1_distal", x0, x0 + T, "LINK1_X - T/2 + [0, T]", ["LINK1_X", "PLATE_LINK_T"],
            "link1", r"x0 = P\.LINK1_X - T / 2", r"bar\(\(0, 0\), \(0, P\.LINK1\)")
        put("link2_blade", b0, b0 + T, "LINK2_X - T/2 + [0, T]", ["LINK2_X", "PLATE_LINK_T"],
            "link2", r"x0, arm_x = P\.LINK2_X - T / 2, P\.IDLER_X - T / 2", r"out = box\(x0, x0 \+ T")
        put("link2_arm", a0, a0 + T, "IDLER_X - T/2 + [0, T]", ["IDLER_X", "PLATE_LINK_T"],
            "link2", r"bar\(\(0, 0\), arm_tip, P\.LINK_W, arm_x")
        put("link2_hub", a0, b0 + T, "[IDLER_X - T/2, LINK2_X + T/2]", ["IDLER_X", "LINK2_X", "PLATE_LINK_T"],
            "link2", r"cyl_x\(P\.HUB_R, arm_x, x0 \+ T\)")
        put("link2_at_coupler_pin", a0, a0 + T, "IDLER_X - T/2 + [0, T] (arm tip)", ["IDLER_X", "PLATE_LINK_T"],
            "link2", r"bar\(\(0, 0\), arm_tip, P\.LINK_W, arm_x")
    elif rev == "r11" or f == "middle":
        s = p["ELBOW_X_STEP"]
        x0, b0 = p["LINK1_X"] - T / 2 - s, p["LINK2_X"] - T / 2 - s
        a1 = p["IDLER_X"] + T / 2
        a0 = a1 - p["LINK2_ARM_T"]
        put("link1_distal", x0, x0 + T, "LINK1_X - T/2 - ELBOW_X_STEP + [0, T]",
            ["LINK1_X", "ELBOW_X_STEP", "PLATE_LINK_T"], "link1", r"x0_d = x0 - P\.ELBOW_X_STEP",
            r"bar\(\(0, z_s\), \(0, P\.LINK1\), P\.LINK_W, x0_d")
        put("link2_blade", b0, b0 + T, "LINK2_X - T/2 - ELBOW_X_STEP + [0, T]",
            ["LINK2_X", "ELBOW_X_STEP", "PLATE_LINK_T"], "link2", r"x0_p = x0 - P\.ELBOW_X_STEP",
            r"out = box\(x0_p, x0_p \+ T")
        put("link2_arm", a0, a1, "IDLER_X + T/2 - [LINK2_ARM_T, 0]", ["IDLER_X", "LINK2_ARM_T", "PLATE_LINK_T"],
            "link2", r"arm_x1 = P\.IDLER_X \+ T / 2", r"arm_x0 = arm_x1 - P\.LINK2_ARM_T")
        put("link2_hub", a0, b0 + T, "[IDLER_X + T/2 - LINK2_ARM_T, LINK2_X + T/2 - ELBOW_X_STEP]",
            ["IDLER_X", "LINK2_ARM_T", "LINK2_X", "ELBOW_X_STEP", "PLATE_LINK_T"],
            "link2", r"cyl_x\(P\.HUB_R, arm_x0, x0_p \+ T\)")
        put("link2_at_coupler_pin", a0, a1, "IDLER_X + T/2 - [LINK2_ARM_T, 0] (arm tip)",
            ["IDLER_X", "LINK2_ARM_T", "PLATE_LINK_T"], "link2", r"arm_x0 = arm_x1 - P\.LINK2_ARM_T")
    elif f == "index":
        x0, b0 = p["LINK1_X"] - T / 2 + p["INDEX_ELBOW_X_STEP"], p["LINK1_X"] - T / 2
        put("link1_distal", x0, x0 + T, "LINK1_X - T/2 + INDEX_ELBOW_X_STEP + [0, T]",
            ["LINK1_X", "INDEX_ELBOW_X_STEP", "PLATE_LINK_T"], "link1_index",
            r"x0_d = x0 \+ P\.INDEX_ELBOW_X_STEP", r"box\(x0_d, x0_d \+ T")
        for lane, rx in (("link2_blade", r"out = box\(x0_p, x0_p \+ T"),
                         ("link2_arm", r"bar\(\(0, 0\), arm_tip, P\.LINK_W, x0_p, t=T"),
                         ("link2_hub", r"cyl_x\(P\.HUB_R, x0_p, x0_p \+ T, 0\.0, 0\.0\)"),
                         ("link2_at_coupler_pin", r"bar\(\(0, 0\), arm_tip, P\.LINK_W, x0_p, t=T")):
            put(lane, b0, b0 + T, "LINK1_X - T/2 + [0, T]", ["LINK1_X", "PLATE_LINK_T"], "link2_index",
                r"x0_p = P\.LINK1_X - T / 2", rx)
    elif f == "ring":
        x0 = p["LINK1_X"] - T / 2 + p["RING_ELBOW_X_STEP"]
        b0 = (p["LINK1_X"] - T / 2) + p["RING_ELBOW_X_STEP"] - 0.5 - T
        put("link1_distal", x0, x0 + T, "LINK1_X - T/2 + RING_ELBOW_X_STEP + [0, T]",
            ["LINK1_X", "RING_ELBOW_X_STEP", "PLATE_LINK_T"], "link1_ring",
            r"x0_d = x0 \+ P\.RING_ELBOW_X_STEP", r"box\(x0_d, x0_d \+ T")
        xp = r"x0_p = \(P\.LINK1_X - T / 2\) \+ P\.RING_ELBOW_X_STEP - 0\.5 - T"
        names = ["LINK1_X", "RING_ELBOW_X_STEP", "PLATE_LINK_T"]
        form = "LINK1_X - T/2 + RING_ELBOW_X_STEP - 0.5 - T + [0, T]"
        put("link2_blade", b0, b0 + T, form, names, "link2_ring", xp, r"\(0\.0, x0_p\), \(z_lo, x0_p\)")
        put("link2_arm", b0, b0 + T, form, names, "link2_ring", xp, r"bar\(\(0, 0\), arm_tip, P\.LINK_W, x0_p, t=T")
        put("link2_hub", b0, b0 + T, form, names, "link2_ring", xp,
            r"cyl_x\(P\.HUB_R, x0_p, x0_p \+ T, 0\.0, 0\.0\)")
        put("link2_at_coupler_pin", b0, p["COUPLER_X"] - T / 2 - 0.5, "[x0_p, COUPLER_X - T/2 - 0.5] (arm and +X pin boss)",
            names + ["COUPLER_X"], "link2_ring", xp,
            r"cyl_x\(P\.LINK2_ARM_TIP_R, x0_p \+ T, P\.COUPLER_X - T / 2 - 0\.5")
    return out


# --------------------------------------------------------------------------- STL measurement
def stations(pr):
    p = pr["params"]
    tip_z = pr["arm_tip_yz"][1]
    return {
        "link1_distal": (p["LINK1"] - 1.0, p["LINK1"] - 3.0),
        "link2_blade": (10.0, 12.0),
        "link2_hub": (-1.0, 1.0),
        "link2_arm": (-8.0, -9.0),
        "link2_at_coupler_pin": (tip_z + 1.0, tip_z - 1.0),
        "coupler": (p["LINK1"] - 1.0, p["LINK1"] / 2.0),
    }


_MESH = {}


def mesh_of(rev, shape):
    import trimesh
    if (rev, shape) not in _MESH:
        path = pc.rev_root(rev) / "stl" / ("%s.stl" % shape)
        _MESH[(rev, shape)] = (trimesh.load(str(path), force="mesh"), pc.sha256(path))
    return _MESH[(rev, shape)]


def section_x(mesh, local, z):
    """X range of the mesh cut by the plane z = const (part frame), mapped through the instance pose."""
    import numpy as np
    from trimesh.intersections import mesh_plane
    seg = mesh_plane(mesh, plane_normal=[0.0, 0.0, 1.0], plane_origin=[0.0, 0.0, float(z)])
    if len(seg) == 0:
        raise RuntimeError("empty section at z = %s" % z)
    pts = np.asarray(seg, float).reshape(-1, 3)
    m = np.asarray(local, float)
    xs = pts @ m[0, :3] + m[0, 3]
    return float(xs.min()), float(xs.max())


def r6(v):
    return round(float(v) + 0.0, 6)


def measure(rev, pr):
    out = {}
    st = stations(pr)
    for f in FINGERS:
        pred = predict(rev, f, pr["params"])
        for lane, zs in st.items():
            inst = pr["instances"]["%s_%s" % (f, LANE_PART[lane])]
            mesh, sha = mesh_of(rev, inst["shape"])
            cuts = [section_x(mesh, inst["local"], z) for z in zs]
            spread = max(abs(cuts[0][0] - cuts[1][0]), abs(cuts[0][1] - cuts[1][1]))
            x0, x1 = cuts[0]
            q = pred[lane]
            dev = max(abs(x0 - q["x0"]), abs(x1 - q["x1"]))
            out[(f, lane)] = {
                "revision": rev, "commit": pc.COMMITS[rev], "finger": f, "lane": lane,
                "part": inst["shape"], "instance": "%s_%s" % (f, LANE_PART[lane]),
                "stl": "stl/%s.stl" % inst["shape"], "stl_sha256": sha,
                "x0": r6(x0), "x1": r6(x1), "width": r6(x1 - x0),
                "z_stations_mm": [r6(z) for z in zs],
                "station_cuts": [[r6(a), r6(b)] for a, b in cuts], "station_spread_mm": r6(spread),
                "method": ("planar section of the STL mesh at each z station (part frame, trimesh mesh_plane), "
                           "mapped through the assembly instance pose; X range of the cut"),
                "param_x0": r6(q["x0"]), "param_x1": r6(q["x1"]), "param_formula": q["formula"],
                "param_values": q["params"], "param_provenance": q["provenance"],
                "param_deviation_mm": r6(dev), "param_match": bool(dev <= TOL and spread <= TOL),
            }
    return out


def tilt_deg(rev, pr, f, z0=38.0, z1=44.0):
    """Blade tilt from two sections beyond the bend: slope of the cut mid-plane in X."""
    inst = pr["instances"]["%s_link2" % f]
    mesh, _ = mesh_of(rev, inst["shape"])
    a, b = section_x(mesh, inst["local"], z0), section_x(mesh, inst["local"], z1)
    return math.degrees(math.atan2(0.5 * (b[0] + b[1]) - 0.5 * (a[0] + a[1]), z1 - z0)), (z0, z1)


def hull(*ivs):
    return min(i[0] for i in ivs), max(i[1] for i in ivs)


def gap(a, b):
    return max(b[0] - a[1], a[0] - b[1])


# --------------------------------------------------------------------------- dowels from docs/assembly.md
DOWEL_RX = {
    "r10": {"elbow": {f: r"(\d+) mm \(3x elbow\)" for f in FINGERS},
            "coupler": {f: r"(\d+) mm \(6x finger coupler\)" for f in FINGERS}},
    "r11": {"elbow": {f: r"(\d+) mm \(3x elbow\)" for f in FINGERS},
            "coupler": {f: r"(\d+) mm \(6x finger coupler\)" for f in FINGERS}},
    "r12": {"elbow": {"index": r"(\d+) mm \(7x: 2x index/ring elbow",
                      "middle": r"(\d+) mm \(1x middle elbow\)",
                      "ring": r"(\d+) mm \(7x: 2x index/ring elbow"},
            "coupler": {"index": r"(\d+) mm \(7x: 2x index/ring elbow \+ 5x idler/middle/index coupler\)",
                        "middle": r"(\d+) mm \(7x: 2x index/ring elbow \+ 5x idler/middle/index coupler\)",
                        "ring": r"(\d+) mm \(1x ring link2 coupler\)"}},
}
# What each revision's docs say about the stacks, checked against the measured stacks.
DOC_STACK_CLAIMS = {
    "r10": [("coupler", None, r"seated inside the (\d+(?:\.\d+)?) mm stack")],
    "r11": [("elbow", None, r"inside the (\d+(?:\.\d+)?) mm stepped elbow stack `x = \[-3\.75, \+2\.75\]`"),
            ("coupler", None, r"fit flush inside `link2`'s (\d+(?:\.\d+)?) mm coupler stack")],
    "r12": [("elbow", "middle", r"middle 6 mm elbow dowel fits inside the (\d+(?:\.\d+)?) mm stepped stack"),
            ("elbow", "index", r"index and ring 5 mm elbow dowels fit inside their (\d+(?:\.\d+)?) mm outboard"),
            ("elbow", "ring", r"index and ring 5 mm elbow dowels fit inside their (\d+(?:\.\d+)?) mm outboard"),
            ("coupler", "middle", r"5 mm coupler dowels fit flush inside middle `link2`'s (\d+(?:\.\d+)?) mm stack"),
            ("coupler", "index", r"inside the (\d+(?:\.\d+)?) mm `idler`/`link2_index` stacks"),
            ("coupler", "ring", r"coupler dowel fits flush inside its (\d+(?:\.\d+)?) mm `\[-5\.75, \+1\.25\]` stack")],
}


def dowels(rev):
    out = {}
    prov_d, m_d = doc_find(rev, r"\*\*(\d+) mm stainless dowel\*\*")
    for joint, per in DOWEL_RX[rev].items():
        for f, rx in per.items():
            prov, m = doc_find(rev, rx)
            out[(f, joint)] = {"length_mm": int(m.group(1)), "diameter_mm": int(m_d.group(1)),
                               "provenance": [prov, prov_d]}
    return out


# --------------------------------------------------------------------------- caption
def caption_line():
    lines = CAPTION_TEX.read_text(encoding="utf-8").splitlines()
    for i, s in enumerate(lines):
        if r"\caption{Arm-local" in s:
            return i + 1, s
    raise RuntimeError("Figure 4 caption not found")


# (revision, fingers, quantity, expected, caption fragment that must be present)
CAPTION_EXPECT = [
    ("r10", FINGERS, "link1_distal", (1.75, 4.25), "distal $[+1.75, +4.25]"),
    ("r10", FINGERS, "elbow_stack_width", None, "total R10 stack width to be measured"),
    ("r11", FINGERS, "link1_distal", (0.25, 2.75), r"\texttt{link1} $[+0.25, +2.75]$"),
    ("r11", FINGERS, "link2_blade", (-2.75, -0.25), r"\texttt{link2} blade $[-2.75, -0.25]$"),
    ("r11", FINGERS, "link2_arm", (-3.75, -1.75), "coupler arm $[-3.75, -1.75]$"),
    ("r11", FINGERS, "link2_arm_thickness", 2.0, r"\SI{2.0}{\milli\meter} coupler arm"),
    ("r11", FINGERS, "elbow_stack_width", 6.5, r"\SI{6.5}{\milli\meter} stack"),
    ("r11", FINGERS, "elbow_dowel", 6, r"\SI{6}{\milli\meter}"),
    ("r11", FINGERS, "step_from_r10", -1.5, r"\SI{-1.5}{\milli\meter} step"),
    ("r12", ("index",), "link1_distal", (4.75, 7.25), r"index \texttt{link1} $[+4.75, +7.25]$"),
    ("r12", ("index",), "link2_blade", (1.75, 4.25), r"\texttt{link2} $[+1.75, +4.25]$"),
    ("r12", ("index",), "link2_arm", (1.75, 4.25), r"\texttt{link2} $[+1.75, +4.25]$"),
    ("r12", ("index",), "elbow_stack_width", 5.5, r"\SI{5.5}{\milli\meter} stacks"),
    ("r12", ("index",), "coupler_stack_width", 5.5, r"\SI{5.5}{\milli\meter} stacks"),
    ("r12", ("index",), "elbow_dowel", 5, r"\SI{5}{\milli\meter} dowels"),
    ("r12", ("index",), "coupler_dowel", 5, r"\SI{5}{\milli\meter} dowels"),
    ("r12", ("middle",), "same_as_r11", None, "middle unchanged from R11"),
    ("r12", ("ring",), "link1_distal", (-2.75, -0.25), r"ring \texttt{link1} $[-2.75,"),
    ("r12", ("ring",), "link2_blade", (-5.75, -3.25), r"\texttt{link2} $[-5.75, -3.25]$"),
    ("r12", ("ring",), "link2_arm", (-5.75, -3.25), r"\texttt{link2} $[-5.75, -3.25]$"),
    ("r12", ("ring",), "tip_tilt_deg", 8.0, r"\ang{+8.0} distal tip tilt"),
    ("r12", ("ring",), "elbow_stack_width", 5.5, r"\SI{5.5}{\milli\meter} elbow stack"),
    ("r12", ("ring",), "elbow_dowel", 5, r"\SI{5}{\milli\meter} dowel;"),
    ("r12", ("ring",), "coupler_stack_width", 7.0, r"\SI{7.0}{\milli\meter} coupler stack"),
    ("r12", ("ring",), "coupler_dowel", 7, r"\SI{7}{\milli\meter}"),
]


# --------------------------------------------------------------------------- figure
def draw(meas, stacks, dws, tilt):
    import matplotlib.patches as mpatches
    from matplotlib.lines import Line2D

    pc.style()
    W = 468.0
    LAB_R, PX0, GUT = 75.0, 81.0, 10.0
    PW = (W - 6.0 - PX0 - 2 * GUT) / 3.0
    XMIN, XMAX = -7.0, 8.0
    S = PW / (XMAX - XMIN)
    HDR, PITCH, DIM, RGAP = 11.0, 9.0, 9.0, 9.0
    BAR_H, DOWEL_H = 5.0, 3.0
    TOP_BLOCK = 26.0
    lanes = [("lane", "link1_distal", "link1 distal"), ("lane", "link2_hub", "link2 hub"),
             ("lane", "elbow_dowel", "elbow dowel"), ("dim", "elbow_dim", None),
             ("lane", "link2_blade", "link2 blade"), ("lane", "link2_arm", "link2 coupler arm"),
             ("lane", "coupler", "coupler"), ("lane", "coupler_dowel", "coupler dowel"), ("dim", "coupler_dim", None)]
    row_h = HDR + sum(PITCH if k == "lane" else DIM for k, _, _ in lanes)
    bottom = 27.0
    H = TOP_BLOCK + 3 * row_h + 2 * RGAP + bottom
    H_in = math.ceil(H / 72.0 * 100.0) / 100.0
    H = H_in * 72.0

    fig = pc.figure(6.5, H_in)
    fig.set_layout_engine("none")  # one full-figure axes laid out in pt by hand
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    renderer = fig.canvas.get_renderer()
    texts, boxes, vlines = [], [], []
    plate_fc, boss_fc = pc.TONES["neutral"][1], pc.TONES["neutral"][0]
    dowel_fc = pc.TONES["metal"][2]
    green = pc.PAL["green"]

    def px(col, xmm):
        return PX0 + col * (PW + GUT) + (xmm - XMIN) * S

    def text(x, y, s, size=7.0, color=pc.INK, weight="normal", ha="left", va="center", bg=False, z=5):
        kw = {"bbox": dict(boxstyle="square,pad=0.12", fc="white", ec="white", lw=0)} if bg else {}
        t = ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, ha=ha, va=va, zorder=z, **kw)
        texts.append(t)
        return t

    def width_pt(s, size=7.0, weight="normal"):
        t = ax.text(0, 0, s, fontsize=size, fontweight=weight)
        bb = t.get_window_extent(renderer)
        t.remove()
        return bb.width * 72.0 / fig.dpi

    def bar(col, x0, x1, yc, h, fc, ec=pc.INK, lw=0.5):
        r = mpatches.Rectangle((px(col, x0), yc - h / 2), (x1 - x0) * S, h, fc=fc, ec=ec, lw=lw, zorder=3,
                               joinstyle="miter")
        ax.add_patch(r)
        boxes.append((px(col, x0), yc - h / 2, px(col, x1), yc + h / 2))

    def vline(x, y0, y1, color=pc.INK, lw=0.5, z=4, check=True):
        ax.add_line(Line2D([x, x], [y0, y1], color=color, lw=lw, zorder=z, solid_capstyle="butt"))
        if check:
            vlines.append((x, min(y0, y1), max(y0, y1)))

    # column heads and the direction glyph
    y_head = H - 3.0
    y_dir = H - 18.0
    for col, f in enumerate(FINGERS):
        cx = px(col, 0.5 * (XMIN + XMAX))
        text(cx, y_head, f, size=8.0, weight="bold", ha="center", va="top")
        if f == "middle":
            continue
        lab = "toward middle"
        tw, alen = width_pt(lab), 14.0
        x_left = cx - 0.5 * (tw + 3.0 + alen)
        if f == "index":  # middle is at -X of the index arm
            a0, a1, tx = x_left + alen, x_left, x_left + alen + 3.0
        else:  # middle is at +X of the ring arm
            tx = x_left
            a0, a1 = x_left + tw + 3.0, x_left + tw + 3.0 + alen
        text(tx, y_dir, lab)
        ax.annotate("", xy=(a1, y_dir), xytext=(a0, y_dir), zorder=5,
                    arrowprops=dict(arrowstyle="->,head_length=0.35,head_width=0.22", color=pc.SLATEDEEP,
                                    lw=0.6, shrinkA=0, shrinkB=0))
        boxes.append((min(a0, a1), y_dir - 1.5, max(a0, a1), y_dir + 1.5))

    row_labels = {"r10": ("R10", pc.SHORT["r10"]), "r11": ("R11", pc.SHORT["r11"]),
                  "r12": ("R12", "%s, provisional" % pc.SHORT["r12"])}
    y = H - TOP_BLOCK
    grid_spans = []
    for rev in REVS:
        name, sub = row_labels[rev]
        yh = y - HDR / 2
        text(3.0, yh, name, size=8.0, weight="bold")
        text(3.0 + width_pt(name, 8.0, "bold") + 4.0, yh, sub, color=pc.SLATEDEEP)
        if rev == "r12":
            lab = "index- and ring-specific part"
            tw = width_pt(lab)
            xs = px(2, XMAX) - tw - 3.0 - 10.0
            ax.add_patch(mpatches.Rectangle((xs, yh - BAR_H / 2), 10.0, BAR_H, fc=plate_fc, ec=green, lw=0.8,
                                            zorder=3))
            boxes.append((xs, yh - BAR_H / 2, xs + 10.0, yh + BAR_H / 2))
            text(xs + 13.0, yh, lab)
        y -= HDR
        centres = {}
        for kind, key, label in lanes:
            h = PITCH if kind == "lane" else DIM
            centres[key] = y - h / 2
            y -= h
        y_rows_top, y_rows_bot = centres["link1_distal"] + PITCH / 2, y
        grid_spans.append((y_rows_top, y_rows_bot))
        for kind, key, label in lanes:
            if kind == "lane":
                text(LAB_R, centres[key], label, ha="right")
        for col, f in enumerate(FINGERS):
            def ec_of(shape):
                return (green, 0.8) if rev == "r12" and shape.endswith(("_index", "_ring")) else (pc.INK, 0.5)

            for lane in ("link1_distal", "link2_hub", "link2_blade", "coupler"):
                m = meas[rev][(f, lane)]
                ec, lw = ec_of(m["part"])
                bar(col, m["x0"], m["x1"], centres[lane], BAR_H, plate_fc, ec, lw)
            arm, pin_ = meas[rev][(f, "link2_arm")], meas[rev][(f, "link2_at_coupler_pin")]
            ec, lw = ec_of(arm["part"])
            bar(col, pin_["x0"], arm["x1"], centres["link2_arm"], BAR_H, plate_fc, ec, lw)
            if pin_["x1"] > arm["x1"] + TOL:  # +X pin boss at the arm tip (R12 ring)
                bar(col, arm["x1"], pin_["x1"], centres["link2_arm"], BAR_H, boss_fc, ec, lw)
                text(px(col, pin_["x1"]) + 2.0, centres["link2_arm"], "pin boss", bg=True)
            if rev == "r12" and f == "ring":
                bl = meas[rev][(f, "link2_blade")]
                text(px(col, bl["x1"]) + 2.5, centres["link2_blade"], "%+.1f\u00b0 tip tilt" % tilt, bg=True)
            for joint, members, dlane in (
                    ("elbow", (("link1_distal", "link1_distal"), ("link2_hub", "link2_hub")), "elbow_dowel"),
                    ("coupler", (("link2_at_coupler_pin", "link2_arm"), ("coupler", "coupler")), "coupler_dowel")):
                st = stacks[rev][(f, joint)]
                d = dws[rev][(f, joint)]
                bar(col, d["drawn_x0"], d["drawn_x1"], centres[dlane], DOWEL_H, dowel_fc)
                y_bot = centres[dlane] - DOWEL_H / 2 - 1.0
                for xm in (st["x0"], st["x1"]):
                    # a face line runs from the highest bar that sets this face down past the dowel
                    lane = next(dl for k, dl in members
                                if min(abs(meas[rev][(f, k)]["x0"] - xm), abs(meas[rev][(f, k)]["x1"] - xm)) <= TOL)
                    vline(px(col, xm), y_bot, centres[lane] + BAR_H / 2 + 1.0)
                s = "%.1f mm stack, %d mm dowel" % (st["width"], d["length_mm"])
                tw = width_pt(s)
                cx = px(col, 0.5 * (st["x0"] + st["x1"]))
                lo, hi = px(col, XMIN) + 0.5 * tw + 1.0, px(col, XMAX) - 0.5 * tw - 1.0
                text(min(max(cx, lo), hi), centres[joint + "_dim"], s, ha="center", bg=True)
        y -= RGAP
    y_axis = grid_spans[-1][1] - 1.0

    # muted grid (2 mm), axis line, ticks, tick labels, axis label
    ticks = [v for v in range(-6, 9, 2)]
    for col in range(3):
        for v in ticks:
            for (ya, yb) in grid_spans:
                ax.add_line(Line2D([px(col, v)] * 2, [yb, ya], color=pc.GRID, lw=0.5, ls=(0, (2, 2)), zorder=1))
        ax.add_line(Line2D([px(col, XMIN), px(col, XMAX)], [y_axis, y_axis], color=pc.SLATEDEEP, lw=0.6, zorder=2))
        for v in ticks:
            ax.add_line(Line2D([px(col, v)] * 2, [y_axis, y_axis - 2.5], color=pc.SLATEDEEP, lw=0.6, zorder=2))
            text(px(col, v), y_axis - 4.0, ("%d" % v).replace("-", "\u2212"), color=pc.SLATEDEEP,
                 ha="center", va="top")
    text(px(1, 0.5 * (XMIN + XMAX)), y_axis - 13.5, "arm-local X (mm)", size=8.0, ha="center", va="top")

    # layout check: no text overlaps text, bars, glyphs or stack lines; everything inside the page
    fig.canvas.draw()
    inv = ax.transData.inverted()
    tb = []
    for t in texts:
        bb = t.get_window_extent(renderer)
        (x0, y0), (x1, y1) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])
        tb.append((x0, y0, x1, y1, t.get_text()))
    problems = []

    def hit(a, b, pad=0.0):
        return a[0] < b[2] - pad and b[0] < a[2] - pad and a[1] < b[3] - pad and b[1] < a[3] - pad

    for i, a in enumerate(tb):
        if a[0] < 1.0 or a[2] > W - 1.0 or a[1] < 1.0 or a[3] > H - 1.0:
            problems.append("outside page: %r" % a[4])
        for b in tb[i + 1:]:
            if hit(a, b):
                problems.append("text overlap: %r / %r" % (a[4], b[4]))
        for b in boxes:
            if hit(a, b):
                problems.append("text on a bar: %r" % a[4])
        for x, ya, yb in vlines:
            if a[0] < x < a[2] and a[1] < yb and ya < a[3]:
                problems.append("text on a stack line: %r" % a[4])
    if problems:
        raise SystemExit("layout check failed:\n  " + "\n  ".join(sorted(set(problems))))
    return fig, H_in, {"pt_per_mm": S, "x_range_mm": [XMIN, XMAX], "panel_width_pt": PW, "gutter_pt": GUT}


# --------------------------------------------------------------------------- main
def main():
    probes = {rev: run_probe(rev) for rev in REVS}
    for rev, pr in probes.items():
        if tuple(pr["fingers"]) != FINGERS:
            raise SystemExit("%s FINGERS is %r" % (rev, pr["fingers"]))
        if pr["frame_check"]["max_deviation"] > 1e-9:
            raise SystemExit("%s: link X axis differs from the arm X axis (%g)" % (rev, pr["frame_check"]["max_deviation"]))
    meas = {rev: measure(rev, probes[rev]) for rev in REVS}
    mismatches = []
    for rev in REVS:
        for (f, lane), m in meas[rev].items():
            if not m["param_match"]:
                mismatches.append({"kind": "STL vs parameters", "revision": rev, "finger": f, "lane": lane,
                                   "measured": [m["x0"], m["x1"]], "parameters": [m["param_x0"], m["param_x1"]],
                                   "station_spread_mm": m["station_spread_mm"]})

    stacks, dws, dowel_rows, stack_rows = {}, {}, [], []
    for rev in REVS:
        stacks[rev], dws[rev] = {}, {}
        dw = dowels(rev)
        for f in FINGERS:
            mm = meas[rev]
            for joint, members in (("elbow", ("link1_distal", "link2_hub")),
                                   ("coupler", ("link2_at_coupler_pin", "coupler"))):
                ivs = [(mm[(f, k)]["x0"], mm[(f, k)]["x1"]) for k in members]
                x0, x1 = hull(*ivs)
                st = {"revision": rev, "finger": f, "joint": joint, "members": [mm[(f, k)]["part"] + ":" + k for k in members],
                      "x0": r6(x0), "x1": r6(x1), "width": r6(x1 - x0), "running_gap_mm": r6(gap(*ivs)),
                      "method": "hull of the measured member intervals"}
                stacks[rev][(f, joint)] = st
                stack_rows.append(st)
                d = dict(dw[(f, joint)])
                c, L = 0.5 * (x0 + x1), d["length_mm"]
                d.update({"revision": rev, "finger": f, "joint": joint, "stack_width_mm": r6(x1 - x0),
                          "dowel_minus_stack_mm": r6(L - (x1 - x0)),
                          "drawn_x0": r6(c - L / 2), "drawn_x1": r6(c + L / 2),
                          "placement_drawn": "centred in the measured stack (assumption; docs allow flush or centred)",
                          "engagement_if_centred_mm": {mm[(f, k)]["part"] + ":" + k: r6(max(0.0, min(c + L / 2, iv[1]) - max(c - L / 2, iv[0])))
                                                       for k, iv in zip(members, ivs)}})
                dws[rev][(f, joint)] = d
                dowel_rows.append(d)
                if L - (x1 - x0) > TOL:
                    mismatches.append({"kind": "dowel longer than stack", "revision": rev, "finger": f, "joint": joint,
                                       "dowel_mm": L, "stack_mm": r6(x1 - x0), "excess_mm": r6(L - (x1 - x0)),
                                       "provenance": d["provenance"]})

    # what the docs say about the stacks
    doc_rows = []
    for rev, claims in DOC_STACK_CLAIMS.items():
        for joint, finger, rx in claims:
            prov, m = doc_find(rev, rx)
            claimed = float(m.group(1))
            for f in ([finger] if finger else FINGERS):
                got = stacks[rev][(f, joint)]["width"]
                ok = abs(got - claimed) <= TOL
                doc_rows.append({"revision": rev, "finger": f, "joint": joint, "doc_stack_mm": claimed,
                                 "measured_stack_mm": got, "match": ok, "provenance": prov})
                if not ok:
                    mismatches.append({"kind": "docs vs STL", "revision": rev, "finger": f, "joint": joint,
                                       "docs_mm": claimed, "measured_mm": got, "provenance": prov})

    tilt, tilt_z = tilt_deg("r12", probes["r12"], "ring")
    tilt_param = probes["r12"]["params"]["RING_LINK2_TIP_TILT_DEG"]

    # caption comparison
    cap_n, cap = caption_line()
    cap_prov = "%s:%d" % (pc.rel(CAPTION_TEX), cap_n)
    caption_rows = []
    for rev, fs, qty, exp, frag in CAPTION_EXPECT:
        if frag not in cap:
            raise SystemExit("caption fragment %r not found in %s; update CAPTION_EXPECT" % (frag, cap_prov))
        for f in fs:
            mm = meas[rev]
            if qty in ("link1_distal", "link2_blade", "link2_arm"):
                got = [mm[(f, qty)]["x0"], mm[(f, qty)]["x1"]]
                ok = abs(got[0] - exp[0]) <= TOL and abs(got[1] - exp[1]) <= TOL
            elif qty == "link2_arm_thickness":
                got = mm[(f, "link2_arm")]["width"]
                ok = abs(got - exp) <= TOL
            elif qty in ("elbow_stack_width", "coupler_stack_width"):
                got = stacks[rev][(f, qty.split("_")[0])]["width"]
                ok = exp is None or abs(got - exp) <= TOL
            elif qty in ("elbow_dowel", "coupler_dowel"):
                got = dws[rev][(f, qty.split("_")[0])]["length_mm"]
                ok = got == exp
            elif qty == "step_from_r10":
                got = r6(mm[(f, "link1_distal")]["x0"] - meas["r10"][(f, "link1_distal")]["x0"])
                got_b = r6(mm[(f, "link2_blade")]["x0"] - meas["r10"][(f, "link2_blade")]["x0"])
                ok = abs(got - exp) <= TOL and abs(got_b - exp) <= TOL
                got = {"link1_distal": got, "link2_blade": got_b}
            elif qty == "same_as_r11":
                diffs = {lane: [mm[(f, lane)]["x0"] - meas["r11"][(f, lane)]["x0"],
                                mm[(f, lane)]["x1"] - meas["r11"][(f, lane)]["x1"]] for lane in LANE_PART}
                got = max(abs(v) for pair in diffs.values() for v in pair)
                ok = got <= TOL
            elif qty == "tip_tilt_deg":
                got = {"measured": r6(tilt), "parameter": tilt_param}
                ok = abs(tilt - exp) <= 1e-3 and abs(tilt_param - exp) <= TOL
            else:
                raise RuntimeError(qty)
            row = {"revision": rev, "finger": f, "quantity": qty, "caption": exp, "measured": got,
                   "match": bool(ok) if exp is not None or qty == "same_as_r11" else None,
                   "caption_fragment": frag, "provenance": cap_prov}
            if exp is None and qty != "same_as_r11":
                row["note"] = "caption leaves this to be measured"
            caption_rows.append(row)
            if row["match"] is False:
                mismatches.append({"kind": "caption vs STL", **{k: row[k] for k in ("revision", "finger", "quantity", "caption", "measured")},
                                   "provenance": cap_prov})

    # R10 and R11 use one shared STL per part for all fingers
    shared = {rev: {part: sorted({probes[rev]["instances"]["%s_%s" % (f, part)]["shape"] for f in FINGERS})
                    for part in PARTS} for rev in REVS}

    fig, H_in, geom = draw(meas, stacks, dws, tilt)
    outs = pc.save(fig, STEM)

    bars = [m for rev in REVS for m in meas[rev].values()]
    data = {
        "figure": STEM, "paper": pc.PAPER,
        "revisions": {rev: {"commit": pc.COMMITS[rev], "short": pc.SHORT[rev],
                            "status": "provisional" if rev == "r12" else "pinned"} for rev in REVS},
        "latest_verified": pc.LATEST_VERIFIED,
        "size": SIZE, "tolerance_mm": TOL,
        "frame": {"statement": "STL X equals arm-local (carriage) X for link1, link2 and coupler",
                  "evidence": ["cad/kinematics.py arm_frames: link frames are carriage @ trans(0, y, z) @ rot_x",
                               "cad/assembly.py link_frames: coupler takes link1's rotation at an idler point with x = 0",
                               "cad/assembly.py instances: arm parts sit at the identity pose in their link frame"],
                  "probe": {rev: probes[rev]["frame_check"] for rev in REVS}},
        "shared_shapes": shared,
        "parameters": {rev: {k: {"value": v, "provenance": param_line(rev, k) if v is not None else None}
                             for k, v in probes[rev]["params"].items()} for rev in REVS},
        "bars": bars,
        "stacks": stack_rows,
        "dowels": dowel_rows,
        "doc_stack_claims": doc_rows,
        "r12_ring_tip_tilt": {"measured_deg": r6(tilt), "parameter_deg": tilt_param,
                              "parameter_provenance": param_line("r12", "RING_LINK2_TIP_TILT_DEG"),
                              "method": "slope of the cut mid-plane between planar sections at z = %g and %g mm" % tilt_z},
        "caption_check": caption_rows,
        "mismatches": mismatches,
        "drawing": {"lanes": "schematic: vertical position separates parts and is not Y", **geom,
                    "plate_fill": pc.TONES["neutral"][1], "dowel_fill": pc.TONES["metal"][2],
                    "r12_specific_outline": pc.PAL["green"]},
    }
    data_rel = pc.dump_json(DATA, data)

    sources = []
    for rev in REVS:
        for shape in sorted({m["part"] for m in meas[rev].values()}):
            sources.append(pc.stl_source(rev, shape))
        for rel_path in ("cad/parameters.py", "cad/parts.py", "cad/assembly.py", "cad/kinematics.py", "docs/assembly.md"):
            sources.append({"repo": "glove1", "commit": pc.COMMITS[rev], "path": rel_path,
                            "sha256": pc.sha256(pc.rev_root(rev) / rel_path), "licence": "original"})
    numbers = {}
    for rev in REVS:
        for f in FINGERS:
            for joint in ("elbow", "coupler"):
                numbers["%s_%s_%s_stack_mm" % (rev, f, joint)] = stacks[rev][(f, joint)]["width"]
                numbers["%s_%s_%s_dowel_mm" % (rev, f, joint)] = dws[rev][(f, joint)]["length_mm"]
    numbers.update({"r10_elbow_dowel_minus_stack_mm": dws["r10"][("middle", "elbow")]["dowel_minus_stack_mm"],
                    "r12_ring_tip_tilt_measured_deg": r6(tilt),
                    "frame_check_max_deviation": max(probes[r]["frame_check"]["max_deviation"] for r in REVS),
                    "mismatch_count": len(mismatches)})
    notes = [
        "Lanes are schematic: vertical position separates parts and is not the Y coordinate.",
        "Each bar is the X range of a planar section of the revision's STL at two z stations in the part frame "
        "(stations per bar in the data file), mapped through the assembly instance pose; stations agree within 1e-4 mm.",
        "STL X equals arm-local X: inv(carriage) @ link @ local has a unit X row and column and zero X shift at four poses.",
        "Elbow stack = link1 distal plus link2 hub; coupler stack = link2 at the coupler pin plus coupler.",
        "Dowels are drawn centred in the measured stack; docs/assembly.md allows flush or centred for the coupler dowels.",
        "R10 elbow: docs/assembly.md specifies a 9 mm dowel for the measured 8.5 mm stack (0.5 mm longer).",
        "The caption says bluish-green; the R12 outlines use the house green %s." % pc.PAL["green"],
        "The caption calls the figure X-Y cross-sections and says vertical lines denote dowels; here dowels are metal-tone "
        "bars and the vertical lines mark stack faces.",
        "R12 (%s) is provisional; re-render at the converged commit %s (%s)." % (
            pc.SHORT["r12"], pc.LATEST_VERIFIED["commit"][:7], pc.LATEST_VERIFIED["branch"]),
    ]
    pc.write_sidecar(STEM, __file__, width_in=6.5, height_in=H_in, dpi=300, kind="CAD schematic",
                     data=[DATA], sources=sources, numbers=numbers, notes=notes)

    print("wrote", ", ".join(outs + [data_rel, "figures/%s.json" % STEM]))
    print("height %.2f in" % H_in)
    print("%-4s %-7s %-22s %-14s %9s %9s %7s  %s" % ("rev", "finger", "lane", "part", "x0", "x1", "width", "param"))
    for m in bars:
        print("%-4s %-7s %-22s %-14s %9.4f %9.4f %7.4f  %s" % (m["revision"], m["finger"], m["lane"], m["part"],
                                                         m["x0"], m["x1"], m["width"], "ok" if m["param_match"] else "MISMATCH"))
    for st in stack_rows:
        d = dws[st["revision"]][(st["finger"], st["joint"])]
        print("stack %s %-6s %-7s [%7.3f, %7.3f] %.3f mm, gap %.3f, dowel %d mm (%+.2f)" % (
            st["revision"], st["finger"], st["joint"], st["x0"], st["x1"], st["width"], st["running_gap_mm"],
            d["length_mm"], d["dowel_minus_stack_mm"]))
    print("r12 ring tip tilt measured %.4f deg (parameter %.1f)" % (tilt, tilt_param))
    print("mismatches: %d" % len(mismatches))
    for mm_ in mismatches:
        print("  ", json.dumps(mm_))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--probe":
        probe(sys.argv[2])
    else:
        main()
