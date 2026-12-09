"""Thumb-IP servo clearance against thumb-MCP flexion past the operator ceiling (tk2026p11).

Figure: figures/fig_thumb_ip_servo_clearance_vs_thumb_mcp_onset.{pdf,png,json}, 4.6 in wide.

Only recorded values are plotted: the six R11 continuation measurements and the eight R12
onset bounds, with the verified thumb-ridge minima, the pinned floors, the 2.0 mm margin and
the 0 mm contact level. Every number is typed in below next to the lines that state it, and
the script checks the quoted text on each cited line before it writes anything. No curve is
fitted or interpolated, and the R12 values are bounds, so they are drawn as bounds.

The firmware-margin band is checked rather than assumed. thumb_mcp has no servo of its own, so
the script maps each pose through the glove1 r11 kinematics (cad/kinematics.py, servo_angles)
into the per-servo box (cad/parameters.py JOINTS, tested as in cad/check.py in_firmware_limits)
and records how far thumb_mcp can go before a servo leaves its box.

Writes figures/data/fig09_thumb_ip.json, the figure and its sidecar.
Needs P11_REV_ROOT (glove1 revisions r11 and r12).
Run from the paper folder:  python3 -B figures/scripts/fig09_thumb_ip.py
"""
import math
import re
import sys
import time

sys.dont_write_bytecode = True

from pathlib import Path  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p11common as pc  # noqa: E402

tk = pc.tk

STEM = "fig_thumb_ip_servo_clearance_vs_thumb_mcp_onset"
W_IN, H_IN = 4.6, 3.0
SECTIONS = pc.PAPERDIR / "sections"
RESULTS = SECTIONS / "06_results.tex"
APPENDIX = SECTIONS / "09_appendix.tex"
OUT_JSON = pc.DATADIR / "fig09_thumb_ip.json"

SIZES = ("M", "L")
XLIM = (55.0, 67.0)          # stated range of the figure (09:52)
YLIM = (-1.5, 3.3)           # display only
OPERATOR_MAX = 60.0          # HAND_RANGE thumb_mcp upper end
SCAN_START, SCAN_STOP, SCAN_STEP = 55.0, 200.0, 0.05


def tex(path, line, *needles):
    return ("tex", path, line, needles)


def rev(name, relpath, line, *needles):
    return ("rev", name, relpath, line, needles)


def line_of(path, lineno, *needles):
    """Paper-relative 'file:line' after checking that every needle is on that line."""
    text = Path(path).read_text(encoding="utf-8").split("\n")[lineno - 1]
    for needle in needles:
        if needle not in text:
            raise SystemExit("%s:%d does not contain %r" % (pc.rel(path), lineno, needle))
    return "%s:%d" % (pc.rel(path), lineno)


def rev_line(name, relpath, lineno, *needles):
    """'glove1@<short>:<path>:<line>' after checking the needles on that line of the pinned tree."""
    text = (pc.rev_root(name) / relpath).read_text(encoding="utf-8").split("\n")[lineno - 1]
    for needle in needles:
        if needle not in text:
            raise SystemExit("glove1@%s:%s:%d does not contain %r" % (pc.SHORT[name], relpath, lineno, needle))
    return "glove1@%s:%s:%d" % (pc.SHORT[name], relpath, lineno)


def resolve(cite):
    if cite[0] == "tex":
        return line_of(cite[1], cite[2], *cite[3])
    return rev_line(cite[1], cite[2], cite[3], *cite[4])


# --- figure frame ----------------------------------------------------------------------------
X_RANGE = tex(APPENDIX, 52, r"$\theta_{\text{thumb,mcp}} \in [\ang{55}, \ang{67}]$")
QUANTITY = tex(APPENDIX, 52, r"Minimum signed distance (\si{\milli\meter}, negative = exact-solver penetration "
                             r"depth) between \texttt{servo\_thumb\_ip} and the \texttt{index\_distal} capsule")
IP_LEVELS = tex(APPENDIX, 52, r"for $\theta_{\text{thumb,ip}} = \ang{80}$ (operator ceiling) and "
                              r"$\theta_{\text{thumb,ip}} = \ang{83}$ (firmware box limit)")

# --- R11 continuation points (3239eae) ---------------------------------------------------------
R11_TEXT = tex(APPENDIX, 56,
               r"R11 exact-solver continuation recorded \SI{+1.57}{\milli\meter} (\ang{64}), "
               r"\SI{+0.08}{\milli\meter} (\ang{65}), and \SI{-1.17}{\milli\meter} (\ang{66}) on Size~M, and "
               r"\SI{+1.74}{\milli\meter} (\ang{63}), \SI{+0.40}{\milli\meter} (\ang{64}), and "
               r"\SI{-0.78}{\milli\meter} (\ang{65}) on Size~L")
R11_CAPTION = tex(APPENDIX, 52,
                  r"(M: \ang{64} \num{+1.57}, \ang{65} \num{+0.08}, \ang{66} \SI{-1.17}{\milli\meter}; "
                  r"L: \ang{63} \num{+1.74}, \ang{64} \num{+0.40}, \ang{65} \SI{-0.78}{\milli\meter})")
R11_POINTS = {"M": [(64.0, 1.57), (65.0, 0.08), (66.0, -1.17)],
              "L": [(63.0, 1.74), (64.0, 0.40), (65.0, -0.78)]}
R11_THUMB_IP = 80.0
R11_RECORD = ("R11 independent blind review of glove1 3239eae, audit snapshot 2026-12-07, report lines 50 and "
              "93; checked by hand, file name withheld because it names the reviewer seat")
R11_RECORD_SAYS = ("continuation in thumb_mcp with the ES search re-run at each step and an independent "
                   "(not python-fcl) distance, with thumb_ip at 80 deg and every other joint inside HAND_RANGE; "
                   "negative values are penetration depths")

# --- R12 onset bounds (9564dd1) ----------------------------------------------------------------
DOC_IP80 = rev("r12", "docs/safety.md", 56,
               "by `thumb_mcp` <= `63.5 deg` (M) / `62.5 deg` (L) and reaches hard contact (`<= 0 mm`) by "
               "`thumb_mcp` <= `65.0 deg` (M) / `64.5 deg` (L) at `thumb_ip = 80 deg`")
DOC_IP83 = rev("r12", "docs/safety.md", 56,
               "at the `thumb_ip = 83 deg` firmware limit crosses below `2.0 mm` by `thumb_mcp` <= `61.5 deg` (M) / "
               "`61.0 deg` (L) and reaches hard contact (`<= 0 mm`) by `thumb_mcp` <= `63.0 deg` (M) / `63.0 deg` (L)")
TXT = {
    (80.0, "pinch"): tex(APPENDIX, 56, r"crossing $< \SI{2.0}{\milli\meter}$ by $\theta_{\text{thumb,mcp}} "
                                       r"\le \ang{63.5}$ (M) / \ang{62.5} (L)"),
    (80.0, "contact"): tex(APPENDIX, 56, r"contact by $\le \ang{65.0}$ / \ang{64.5} at $\theta_{\text{thumb,ip}} "
                                         r"= \ang{80}$"),
    (83.0, "pinch"): tex(APPENDIX, 56, r"crossing $< \SI{2.0}{\milli\meter}$ by $\le \ang{61.5}$ (M) / "
                                       r"\ang{61.0} (L)"),
    (83.0, "contact"): tex(APPENDIX, 56, r"hard contact by $\le \ang{63.0}$ / \ang{63.0} at "
                                         r"$\theta_{\text{thumb,ip}} = \ang{83}$"),
}
CAPTION = {
    80.0: tex(APPENDIX, 52, r"$< \SI{2.0}{\milli\meter}$ by \ang{63.5}/\ang{62.5} and contact by "
                            r"\ang{65.0}/\ang{64.5} at IP \ang{80}"),
    83.0: tex(APPENDIX, 52, r"$< \SI{2.0}{\milli\meter}$ by \ang{61.5}/\ang{61.0} and hard contact by "
                            r"\ang{63.0}/\ang{63.0} at IP \ang{83}"),
}
RESULTS_112 = {
    80.0: tex(RESULTS, 112, r"at $\theta_{\text{thumb,mcp}} \le \ang{63.5}$ (M) / \ang{62.5} (L) for "
                            r"$\theta_{\text{thumb,ip}} = \ang{80}$ (contact by $\le \ang{65.0}$ / \ang{64.5})"),
    83.0: tex(RESULTS, 112, r"and $\le \ang{61.5}$ (M) / \ang{61.0} (L) for $\theta_{\text{thumb,ip}} = \ang{83}$ "
                            r"(hard contact by $\le \ang{63.0}$ / \ang{63.0})"),
}
TEST_FILE = "tests/test_clash.py"
TEST_TABLE = rev("r12", TEST_FILE, 1266, "oob_witnesses = {")
TEST_OUT_OF_RANGE = rev("r12", TEST_FILE, 1290, "assert not scene.admissible(qw, include_thumb_ip_fw=allow_fw)")
TEST_OTHERS_IN_RANGE = rev("r12", TEST_FILE, 1291,
                           'assert check.in_hand_range({**qw, "thumb_mcp": 60.0}, include_thumb_ip_fw=allow_fw)')
TEST_IN_BOX = rev("r12", TEST_FILE, 1292, "assert scene.feasible(qw) and check.in_firmware_limits(scene.size, qw)")
TEST_LEVEL = {"pinch": [rev("r12", TEST_FILE, 1295, "assert dw < P.PINCH_CLEARANCE")],
              "contact": [rev("r12", TEST_FILE, 1297, "assert hitw and dw <= 0.0"),
                          rev("r12", TEST_FILE, 1298, 'p == "servo_thumb_ip" and h == "index_distal" and g <= 0.0')]}
TEST_DISTANCE = [rev("r12", TEST_FILE, 1234, "def _d_srv_idx(q: dict[str, float]) -> tuple[float, bool]:"),
                 rev("r12", TEST_FILE, 1239, 'hmgr.min_distance_single(scene.meshes["servo_thumb_ip"]'),
                 rev("r12", TEST_FILE, 1293, "dw, hitw = _d_srv_idx(qw)")]
SIZE_HEADER = {"M": 1267, "L": 1277}
# size, witness label, first line in the test, thumb_ip (deg), level, onset bound on thumb_mcp (deg)
R12_BOUNDS = [
    ("M", "hr80_pinch", 1268, 80.0, "pinch", 63.5),
    ("M", "hr80_contact", 1270, 80.0, "contact", 65.0),
    ("M", "fw83_pinch", 1272, 83.0, "pinch", 61.5),
    ("M", "fw83_contact", 1274, 83.0, "contact", 63.0),
    ("L", "hr80_pinch", 1278, 80.0, "pinch", 62.5),
    ("L", "hr80_contact", 1280, 80.0, "contact", 64.5),
    ("L", "fw83_pinch", 1282, 83.0, "pinch", 61.0),
    ("L", "fw83_contact", 1284, 83.0, "contact", 63.0),
]
LEVEL = {"pinch": (2.0, "clearance below 2.0 mm (PINCH_CLEARANCE) at this thumb_mcp"),
         "contact": (0.0, "clearance at most 0 mm (contact) at this thumb_mcp")}

# --- horizontal lines --------------------------------------------------------------------------
LINES = [
    dict(id="ridge_min", label="ridge min", style="solid", values={"M": 2.4188, "L": 2.6223},
         range_stated={"M": [2.4188, 2.4200], "L": [2.6223, 2.6228]},
         drawn_over_deg=[XLIM[0], OPERATOR_MAX],
         cites=[tex(APPENDIX, 56, r"maintains verified clearances of \num{2.4188}--\SI{2.4200}{\milli\meter} "
                                  r"(Size~M) and \num{2.6223}--\SI{2.6228}{\milli\meter} (Size~L)"),
                tex(RESULTS, 69, r"2.4188--2.4200 & 2.6223--2.6228")],
         also=[tex(APPENDIX, 52, r"verified thumb-ridge minima (\SI{2.4188}{\milli\meter} M / "
                                 r"\SI{2.6223}{\milli\meter} L)"),
               tex(RESULTS, 45, r"\num{2.4188}--\SI{2.4200}{\milli\meter} (M) and "
                                r"\num{2.6223}--\SI{2.6228}{\milli\meter} (L)")]),
    dict(id="floor", label="floor", style="dashed", values={"M": 2.40, "L": 2.60},
         drawn_over_deg=[OPERATOR_MAX, XLIM[1]],
         role_text="test floor: the servo_thumb_ip clearance at every admissible witness pose must be at least this "
                   "value; it is not a limit inside the firmware margin",
         role=[rev("r12", TEST_FILE, 1053, "pinch_floor = P.PINCH_MIN_CLEARANCE_MM[scene.size]"),
               rev("r12", TEST_FILE, 1059, "if not scene.admissible(q, include_thumb_ip_fw=allow_fw_ip):"),
               rev("r12", TEST_FILE, 1070, "assert ds >= pinch_floor")],
         cites=[rev("r12", "cad/parameters.py", 260, 'PINCH_MIN_CLEARANCE_MM = {"M": 2.40, "L": 2.60}'),
                tex(RESULTS, 69, r"\textbf{2.40 / 2.60}")],
         also=[tex(APPENDIX, 52, r"pinned floors (\SI{2.40}{\milli\meter} / \SI{2.60}{\milli\meter})"),
               tex(APPENDIX, 56, r"above the pinned \SI{2.40}{\milli\meter} and \SI{2.60}{\milli\meter} ridge floors"),
               tex(RESULTS, 45, r"against pinned ridge floors of \SI{2.40}{\milli\meter} and "
                                r"\SI{2.60}{\milli\meter}")]),
    dict(id="margin", label="2.0 mm margin", style="dotted", values={"M": 2.0, "L": 2.0},
         drawn_over_deg=list(XLIM),
         cites=[rev("r12", "cad/parameters.py", 84, "PINCH_CLEARANCE = 2.0"),
                rev("r12", "docs/safety.md", 56, "crosses below `PINCH_CLEARANCE` (2.0 mm)")],
         also=[tex(APPENDIX, 56, r"does signed clearance drop below \SI{2.0}{\milli\meter}")]),
    dict(id="contact", label="0 mm (contact)", style="solid thin", values={"M": 0.0, "L": 0.0},
         drawn_over_deg=list(XLIM),
         cites=[rev("r12", "docs/safety.md", 56, "reaches hard contact (`<= 0 mm`)")],
         also=[QUANTITY]),
]
RIDGE_PIN_COMMENT = rev("r12", "cad/parameters.py", 260, "2.4189", "2.6222")
DOTTED, DASHED = tk.TK_DASHES["green"], tk.TK_DASHES["vermilion"]

# --- bands -------------------------------------------------------------------------------------
BANDS = [
    dict(id="operator", label="operator range", span_deg=[XLIM[0], OPERATOR_MAX], tone="tint",
         meaning="thumb_mcp inside HAND_RANGE (0 to 60 deg)",
         cites=[rev("r11", "cad/parameters.py", 149, "THUMB_OPP, THUMB_ABD, THUMB_MCP, THUMB_IP = (15.0, 80.0), "
                                                     "(0.0, 50.0), (0.0, 60.0), (0.0, 80.0)"),
                rev("r11", "cad/kinematics.py", 36, '"thumb_mcp": P.THUMB_MCP'),
                tex(APPENDIX, 52, r"Shaded bands denote the operator $\theta_{\text{thumb,mcp}} \le \ang{60}$ "
                                  r"ceiling and the out-of-range firmware margin")],
         also=[rev("r12", "docs/safety.md", 56, "when `thumb_mcp` exceeds `HAND_RANGE` (60 deg)"),
               tex(APPENDIX, 56, r"Across the entire operator domain ($\theta_{\text{thumb,mcp}} \le \ang{60.0}$")]),
    dict(id="firmware_margin", label="firmware margin", span_deg=[OPERATOR_MAX, XLIM[1]], tone="grid",
         meaning="thumb_mcp past HAND_RANGE with every servo angle inside P.JOINTS; the band continues past "
                 "the plotted 67 deg (see firmware_box)",
         cites=[rev("r11", "cad/check.py", 716, "s = K.servo_angles(P.HANDS[size], q)"),
                rev("r11", "cad/check.py", 717, "except K.Unreachable:"),
                rev("r11", "cad/check.py", 719, "return all(j.lo <= s[j.name] <= j.hi for j in P.JOINTS)"),
                rev("r11", "cad/parameters.py", 301, 'Joint("G10", "thumb_yaw", 10, -29.0, 17.0, 1)'),
                rev("r11", "cad/parameters.py", 302, 'Joint("G11", "thumb_shoulder", 11, -31.0, 30.0, 1)'),
                rev("r11", "cad/parameters.py", 303, 'Joint("G12", "thumb_elbow", 12, -21.0, 67.0, 1)'),
                rev("r11", "cad/parameters.py", 304, 'Joint("G13", "thumb_ip", 13, -13.0, 73.0, -1)'),
                rev("r11", "cad/kinematics.py", 282, "def servo_angles(hand: P.Hand, q"),
                rev("r11", "cad/kinematics.py", 297, 'out["thumb_ip"] = q["thumb_ip"] - HAND_HOME["thumb_ip"]'),
                rev("r11", "cad/kinematics.py", 29,
                    '"thumb_opp": 30.0, "thumb_abd": 20.0, "thumb_mcp": 10.0, "thumb_ip": 10.0,')],
         also=[X_RANGE, tex(RESULTS, 45, r"$\theta_{\text{thumb,ip}} \in [\ang{-3}, \ang{+83}]$")]),
]
R12_THUMB_JOINTS = [
    rev("r12", "cad/parameters.py", 307, 'Joint("G10", "thumb_yaw", 10, -29.0, 17.0, 1)'),
    rev("r12", "cad/parameters.py", 308, 'Joint("G11", "thumb_shoulder", 11, -31.0, 30.0, 1)'),
    rev("r12", "cad/parameters.py", 309, 'Joint("G12", "thumb_elbow", 12, -21.0, 67.0, 1)'),
    rev("r12", "cad/parameters.py", 310, 'Joint("G13", "thumb_ip", 13, -13.0, 73.0, -1)'),
]


def parse_witness(size, label, start):
    """Joint values of one R12 out-of-range witness (two source lines) and their provenance."""
    lines = (pc.rev_root("r12") / TEST_FILE).read_text(encoding="utf-8").split("\n")
    where = "glove1@%s:%s:%d" % (pc.SHORT["r12"], TEST_FILE, start)
    if lines[SIZE_HEADER[size] - 1].strip() != '"%s": {' % size:
        raise SystemExit("%s: size header for %s moved" % (where, size))
    m = re.match(r'\s*"(\w+)": \{(.*)$', lines[start - 1])
    if not m or m.group(1) != label or not lines[start].rstrip().endswith("},"):
        raise SystemExit("%s is not the %s %s witness" % (where, size, label))
    body = m.group(2) + " " + lines[start]
    q = {k: float(v) for k, v in re.findall(r'"(\w+)": (-?\d+(?:\.\d+)?)', body)}
    return q, "%s-%d" % (where, start + 1)


# --- firmware box ------------------------------------------------------------------------------
def load_kinematics():
    root = pc.rev_root("r11").resolve()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    import cad.kinematics as K  # noqa: E402
    import cad.parameters as P  # noqa: E402
    if Path(K.__file__).resolve().parents[1] != root:
        raise SystemExit("cad was imported from another tree")
    return K, P


def servo_box(K, P, size, q):
    """Servos outside P.JOINTS for pose q (the test of cad/check.py:716-719), with their angles."""
    try:
        s = K.servo_angles(P.HANDS[size], q)
    except K.Unreachable:
        return [{"servo": "unreachable"}], None
    bad = [{"servo": j.name, "angle_deg": round(s[j.name], 3), "limits_deg": [j.lo, j.hi]}
           for j in P.JOINTS if not (j.lo <= s[j.name] <= j.hi)]
    return bad, s


def scan_thumb_mcp(K, P, size, base):
    """Step thumb_mcp up from SCAN_START with every other joint at `base`; stop at the first pose
    whose servo angles leave the box."""
    last = None
    for k in range(int(round((SCAN_STOP - SCAN_START) / SCAN_STEP)) + 1):
        t = round(SCAN_START + k * SCAN_STEP, 2)
        bad, _ = servo_box(K, P, size, {**base, "thumb_mcp": t})
        if bad:
            return {"in_box_from_deg": SCAN_START if last is not None else None, "last_in_box_deg": last,
                    "first_out_deg": t, "first_out_servos": bad}
        last = t
    return {"in_box_from_deg": SCAN_START, "last_in_box_deg": last, "first_out_deg": None,
            "first_out_servos": [], "note": "in the box up to the end of the scan"}


def firmware_box(witnesses):
    K, P = load_kinematics()
    names = [j.name for j in P.JOINTS]
    if "thumb_mcp" in names:
        raise SystemExit("P.JOINTS now has a thumb_mcp servo; revisit the band")
    if tuple(P.THUMB_MCP) != (0.0, OPERATOR_MAX) or tuple(K.HAND_RANGE["thumb_mcp"]) != (0.0, OPERATOR_MAX):
        raise SystemExit("HAND_RANGE thumb_mcp is not (0, 60) at r11")
    g13 = next(j for j in P.JOINTS if j.name == "thumb_ip")
    ip_span = [g13.lo + K.HAND_HOME["thumb_ip"], g13.hi + K.HAND_HOME["thumb_ip"]]
    if ip_span != [-3.0, 83.0]:
        raise SystemExit("thumb_ip firmware span is %r, expected [-3, 83]" % ip_span)
    k11 = pc.sha256(pc.rev_root("r11") / "cad" / "kinematics.py")
    k12 = pc.sha256(pc.rev_root("r12") / "cad" / "kinematics.py")
    if k11 != k12:
        raise SystemExit("cad/kinematics.py differs between r11 and r12")

    t0 = time.perf_counter()
    K.servo_angles(P.HANDS["M"], {"thumb_mcp": 63.0})
    per_call_ms = (time.perf_counter() - t0) * 1e3

    home = {size: scan_thumb_mcp(K, P, size, dict(K.HAND_HOME)) for size in SIZES}
    per_witness = {}
    for w in witnesses:
        bad, s = servo_box(K, P, w["size"], w["q"])
        if bad:
            raise SystemExit("R12 witness %s %s is outside the firmware box at r11: %r" % (w["size"], w["label"], bad))
        scan = scan_thumb_mcp(K, P, w["size"], w["q"])
        if scan["last_in_box_deg"] is None or scan["last_in_box_deg"] < XLIM[1]:
            raise SystemExit("%s %s leaves the box inside the plotted range: %r" % (w["size"], w["label"], scan))
        scan["thumb_servo_angles_at_witness_deg"] = {k: round(v, 3) for k, v in s.items() if k.startswith("thumb")}
        per_witness["%s %s" % (w["size"], w["label"])] = scan
    for size in SIZES:
        if home[size]["last_in_box_deg"] is None or home[size]["last_in_box_deg"] < XLIM[1]:
            raise SystemExit("HAND_HOME pose leaves the box inside the plotted range: %r" % home[size])
    summary = {}
    for size in SIZES:
        ends = [v["last_in_box_deg"] for k, v in per_witness.items() if k.startswith(size + " ")]
        summary[size] = {"hand_home_last_in_box_deg": home[size]["last_in_box_deg"],
                         "r12_witnesses_last_in_box_deg": [min(ends), max(ends)]}
    binding = sorted({b["servo"] for v in list(per_witness.values()) + list(home.values())
                      for b in v["first_out_servos"]})
    print("servo_angles: %.2f ms per call (first call)" % per_call_ms)
    return {
        "question": "does the firmware box end the thumb_mcp range inside the plotted 55-67 deg?",
        "answer": "no: with the other joints at HAND_HOME or at any of the eight R12 witnesses, every thumb_mcp "
                  "from 55 deg to past 131 deg maps to servo angles inside P.JOINTS",
        "method": "glove1 r11 cad/kinematics.py servo_angles and the P.JOINTS box test of cad/check.py:716-719, "
                  "thumb_mcp stepped by %.2f deg from %.0f deg with every other joint fixed; the scan stops at "
                  "the first pose outside the box (or unreachable)" % (SCAN_STEP, SCAN_START),
        "thumb_mcp_servo": "none: P.JOINTS has no thumb_mcp servo; thumb_mcp moves the thumb arm, whose servos "
                           "are thumb_yaw, thumb_shoulder and thumb_elbow (G10-G12); thumb_ip has G13",
        "g12_thumb_elbow_limits_deg": [next(j.lo for j in P.JOINTS if j.name == "thumb_elbow"),
                                       next(j.hi for j in P.JOINTS if j.name == "thumb_elbow")],
        "g12_note": "67 is the upper limit of the thumb_elbow servo angle (degrees from home), not a thumb_mcp limit",
        "thumb_ip_firmware_span_deg": ip_span,
        "kinematics_r11_equals_r12": True,
        "kinematics_sha256": k11,
        "binding_servos": binding,
        "summary": summary,
        "hand_home": home,
        "r12_witnesses": per_witness,
    }


def build():
    r11_prov = resolve(R11_TEXT)
    r11_also = [resolve(R11_CAPTION)]
    r11 = {
        "commit": pc.SHORT["r11"],
        "thumb_ip_deg": R11_THUMB_IP,
        "thumb_ip_basis": "not stated in the paper (09:52, 09:56); from the R11 review record",
        "thumb_ip_source_hand_checked": R11_RECORD,
        "record_says": R11_RECORD_SAYS,
        "points": {size: [{"thumb_mcp_deg": x, "clearance_mm": y} for x, y in R11_POINTS[size]] for size in SIZES},
        "provenance": [r11_prov],
        "also_stated": r11_also,
        "connectors": "straight segments between consecutive points of one size; display only, not a model",
    }

    witnesses, bounds = [], []
    for size, label, start, ip, level, onset in R12_BOUNDS:
        q, wprov = parse_witness(size, label, start)
        if q.get("thumb_mcp") != onset or q.get("thumb_ip") != ip:
            raise SystemExit("%s: witness %s %s has thumb_mcp %r / thumb_ip %r, expected %r / %r"
                             % (wprov, size, label, q.get("thumb_mcp"), q.get("thumb_ip"), onset, ip))
        witnesses.append({"size": size, "label": label, "q": q})
        level_mm, meaning = LEVEL[level]
        bounds.append({
            "id": "%s_%s" % (size, label), "size": size, "commit": pc.SHORT["r12"], "thumb_ip_deg": ip,
            "level": level, "level_mm": level_mm, "thumb_mcp_deg": onset,
            "kind": "upper bound on the onset angle",
            "meaning": meaning + "; the onset is at or before this thumb_mcp",
            "witness_joints_deg": q,
            "provenance": [resolve(DOC_IP80 if ip == 80.0 else DOC_IP83), wprov],
            "test_asserts": [resolve(TEST_OUT_OF_RANGE), resolve(TEST_OTHERS_IN_RANGE), resolve(TEST_IN_BOX)]
                            + [resolve(c) for c in TEST_LEVEL[level]],
            "test_distance": {"text": "minimum distance between the servo_thumb_ip mesh and the index_distal capsule "
                                      "from the scene collision manager; hit = in collision",
                              "provenance": [resolve(c) for c in TEST_DISTANCE]},
            "also_stated": [resolve(TXT[ip, level]), resolve(CAPTION[ip]), resolve(RESULTS_112[ip])],
        })
    resolve(TEST_TABLE)

    lines = []
    for ln in LINES:
        rec = {"id": ln["id"], "label": ln["label"], "style": ln["style"], "values_mm": ln["values"],
               "drawn_over_deg": ln["drawn_over_deg"], "provenance": [resolve(c) for c in ln["cites"]],
               "also_stated": [resolve(c) for c in ln["also"]]}
        if "range_stated" in ln:
            rec["range_stated_mm"] = ln["range_stated"]
        if "role" in ln:
            rec["role"] = {"text": ln["role_text"], "provenance": [resolve(c) for c in ln["role"]]}
        lines.append(rec)
    pin_comment = resolve(RIDGE_PIN_COMMENT)
    bands = [{"id": b["id"], "label": b["label"], "span_deg": b["span_deg"], "tone": b["tone"],
              "meaning": b["meaning"], "provenance": [resolve(c) for c in b["cites"]],
              "also_stated": [resolve(c) for c in b["also"]]} for b in BANDS]
    r12_joints = [resolve(c) for c in R12_THUMB_JOINTS]
    fw = firmware_box(witnesses)
    fw["r12_thumb_joints_unchanged"] = r12_joints

    return {
        "figure": STEM,
        "paper": pc.PAPER,
        "what": "minimum signed distance (mm) between servo_thumb_ip and the index_distal capsule against thumb_mcp "
                "(deg) past the operator ceiling, sizes M and L: R11 continuation points and R12 onset bounds",
        "quantity": {"text": "signed clearance, mm; negative = penetration depth", "provenance": resolve(QUANTITY)},
        "x_range_deg": {"value": list(XLIM), "provenance": resolve(X_RANGE)},
        "thumb_ip_levels": {"value_deg": [80.0, 83.0], "provenance": resolve(IP_LEVELS)},
        "r11_continuation": r11,
        "r12_onset_bounds": bounds,
        "lines": lines,
        "ridge_pin_comment": {"stated_mm": {"M": 2.4189, "L": 2.6222}, "provenance": pin_comment,
                              "note": "the comment on the floor pin quotes the ridge minima as 2.4189 / 2.6222 mm; "
                                      "the paper gives 2.4188 / 2.6223 mm"},
        "bands": bands,
        "firmware_box": fw,
        "display": {"y_limits_mm": list(YLIM), "x_limits_deg": list(XLIM),
                    "bound_glyph": "triangle hanging below the level it bounds; open = thumb_ip 80, "
                                   "filled = thumb_ip 83"},
    }


# --- drawing -----------------------------------------------------------------------------------
TONE = {"tint": pc.TINT, "grid": pc.GRID}
R11_MS = 3.6
CONNECTOR_PT = 0.8
TRI_MS, TRI_MEW = 9.0, 0.7


def hanging_triangle():
    """Marker path whose top edge sits on the data point and whose tip points down."""
    from matplotlib.path import Path as MPath
    return MPath([(-0.6, 0.0), (0.6, 0.0), (0.0, -1.0), (-0.6, 0.0)],
                 [MPath.MOVETO, MPath.LINETO, MPath.LINETO, MPath.CLOSEPOLY])


def plot(data):
    pc.style()
    import matplotlib.pyplot as plt  # noqa: F401
    from matplotlib.ticker import FixedLocator

    fig = pc.figure(W_IN, H_IN)
    fig.set_layout_engine("none")
    left, right, bottom, gap, h = 0.45, 0.08, 0.44, 0.18, 2.30
    w = (W_IN - left - right - gap) / 2.0

    def box(x, y, ww, hh):
        return [x / W_IN, y / H_IN, ww / W_IN, hh / H_IN]

    axes = {"M": fig.add_axes(box(left, bottom, w, h))}
    axes["L"] = fig.add_axes(box(left + w + gap, bottom, w, h), sharey=axes["M"])
    pt_per_mm = h * 72.0 / (YLIM[1] - YLIM[0])
    tip_mm = 0.5 * TRI_MS / pt_per_mm          # depth of the hanging triangle below its level
    tri = hanging_triangle()
    fs = tk.FONT_SIZES_PT["tick"]
    lines = {ln["id"]: ln for ln in data["lines"]}
    green = pc.PAL["green"]

    for size, ax in axes.items():
        ax.grid(False)
        ax.set_xlim(*XLIM)
        ax.set_ylim(*YLIM)
        ax.xaxis.set_major_locator(FixedLocator([56, 58, 60, 62, 64, 66]))
        ax.xaxis.set_minor_locator(FixedLocator(list(range(int(XLIM[0]), int(XLIM[1]) + 1))))
        ax.set_xlabel("thumb MCP flexion, size %s (\u00b0)" % size)
        for band in data["bands"]:
            ax.axvspan(*band["span_deg"], facecolor=TONE[band["tone"]], edgecolor=TONE[band["tone"]], linewidth=0.0,
                       zorder=0)
        ax.axhline(0.0, color=pc.SLATEDEEP, linewidth=0.6, linestyle="-", zorder=1)
        ax.axhline(2.0, color=pc.SLATEDEEP, linewidth=0.8, linestyle=(0, DOTTED), zorder=1)
        ridge, floor = lines["ridge_min"], lines["floor"]
        ax.plot(ridge["drawn_over_deg"], [ridge["values_mm"][size]] * 2, color=pc.SLATEDEEP,
                linewidth=tk.LINE_WIDTHS_PT["data"], linestyle="-", solid_capstyle="butt", zorder=1)
        ax.plot(floor["drawn_over_deg"], [floor["values_mm"][size]] * 2, color=pc.SLATEDEEP, linewidth=0.8,
                linestyle=(0, DASHED), zorder=1)

        pts = data["r11_continuation"]["points"][size]
        xs, ys = [p["thumb_mcp_deg"] for p in pts], [p["clearance_mm"] for p in pts]
        ax.plot(xs, ys, color=pc.SLATE, linewidth=CONNECTOR_PT, linestyle="-", solid_capstyle="butt", zorder=2)
        ax.plot(xs, ys, linestyle="none", marker="o", markersize=R11_MS, markerfacecolor=pc.SLATE,
                markeredgecolor=pc.SLATE, markeredgewidth=0.0, zorder=4)
        for b in data["r12_onset_bounds"]:
            if b["size"] != size:
                continue
            face = pc.PAPER_HEX if b["thumb_ip_deg"] == 80.0 else green
            ax.plot([b["thumb_mcp_deg"]], [b["level_mm"]], linestyle="none", marker=tri, markersize=TRI_MS,
                    markerfacecolor=face, markeredgecolor=green, markeredgewidth=TRI_MEW, zorder=3)

    axm, axl = axes["M"], axes["L"]
    axm.yaxis.set_major_locator(FixedLocator([-1, 0, 1, 2, 3]))
    axm.set_ylabel("signed clearance (mm)")
    axl.tick_params(axis="y", which="both", length=0, labelleft=False)

    def line_label(ax, x, y, text, ha="left"):
        ax.annotate(text, xy=(x, y), xytext=(0.0, 2.0), textcoords="offset points", ha=ha, va="bottom",
                    fontsize=fs, color=pc.SLATEDEEP, zorder=5)

    x_left, x_right = XLIM[0] + 0.25, XLIM[1] - 0.2
    line_label(axm, x_left, 0.0, lines["contact"]["label"])
    line_label(axm, x_left, 2.0, lines["margin"]["label"])
    for size, ax in axes.items():
        line_label(ax, x_left, lines["ridge_min"]["values_mm"][size],
                   "ridge min %.4f mm" % lines["ridge_min"]["values_mm"][size])
        line_label(ax, x_right, lines["floor"]["values_mm"][size],
                   "floor %.2f mm" % lines["floor"]["values_mm"][size], ha="right")
    for band in data["bands"]:
        lo, hi = band["span_deg"]
        text = band["label"] + (" \u2192" if band["id"] == "firmware_margin" else "")
        axm.annotate(text, xy=((lo + hi) / 2.0, 1.0), xycoords=("data", "axes fraction"), xytext=(0.0, -3.0),
                     textcoords="offset points", ha="center", va="top", fontsize=fs, color=pc.SLATEDEEP)

    def callout(ax, text, xy, angle_deg, length_pt=16.0):
        a = math.radians(angle_deg)
        tk.tk_annotate(ax, text, xy, offset=(length_pt * math.cos(a), length_pt * math.sin(a)), snap=True,
                       dot=False, fontsize=fs)

    bl = {(b["thumb_ip_deg"], b["level"]): b for b in data["r12_onset_bounds"] if b["size"] == "L"}
    b80, b83 = bl[80.0, "pinch"], bl[83.0, "contact"]
    callout(axl, "R12 bound, IP 80\u00b0", (b80["thumb_mcp_deg"], b80["level_mm"] - tip_mm), 210.0)
    callout(axl, "R12 bound, IP 83\u00b0", (b83["thumb_mcp_deg"], b83["level_mm"] - tip_mm), 210.0)
    last = data["r11_continuation"]["points"]["L"][-1]
    callout(axl, "R11 continuation, IP 80\u00b0", (last["thumb_mcp_deg"], last["clearance_mm"]), 180.0)

    tk.tk_panel_label(axm, "a")
    tk.tk_panel_label(axl, "b")
    return fig


def main():
    data = build()
    data_rel = pc.dump_json(OUT_JSON, data)
    fig = plot(data)
    for a_ in fig.axes:  # axes background patches have a 'none' edge, which writes /CA 0
        a_.patch.set_visible(False)
    outputs = pc.save(fig, STEM)

    fw = data["firmware_box"]["summary"]
    numbers = {
        "r11_continuation_mm": {size: {"%g" % p["thumb_mcp_deg"]: p["clearance_mm"]
                                       for p in data["r11_continuation"]["points"][size]} for size in SIZES},
        "r11_thumb_ip_deg": R11_THUMB_IP,
        "r12_onset_bound_thumb_mcp_deg": {
            size: {"ip%g_%s" % (b["thumb_ip_deg"], b["level"]): b["thumb_mcp_deg"]
                   for b in data["r12_onset_bounds"] if b["size"] == size} for size in SIZES},
        "ridge_min_mm": lines_value(data, "ridge_min"),
        "floor_mm": lines_value(data, "floor"),
        "margin_mm": 2.0,
        "operator_ceiling_deg": OPERATOR_MAX,
        "x_range_deg": list(XLIM),
        "firmware_box_thumb_mcp_last_in_box_deg": fw,
    }
    notes = [
        "Every plotted number is typed into the script next to the lines that state it; the script checks the "
        "quoted text on each cited line before plotting. Provenance per value is in %s." % data_rel,
        "R11 points (grey circles) are the six continuation measurements of 09:56 / 09:52 on glove1 3239eae. The "
        "paper does not say which thumb_ip they were taken at. Source: %s. It records them as %s. They are "
        "therefore thumb_ip 80 deg values; no R11 point exists for thumb_ip 83 deg." % (R11_RECORD, R11_RECORD_SAYS),
        "The thin grey segments between consecutive R11 points of one size are straight connectors for reading "
        "order only; they are not a model, a fit or an interpolation.",
        "R12 bounds (green triangles) are the eight multi-joint witnesses of glove1 9564dd1 tests/test_clash.py:"
        "1268-1285 (docs/safety.md:56). Each triangle hangs below the level it bounds: at that thumb_mcp the "
        "witness already has clearance below 2.0 mm (pinch level, test line 1295) or at most 0 mm (contact "
        "level, test lines 1297-1298), so the onset is at or before that angle. They are bounds, not measurements "
        "of the clearance curve. Open = thumb_ip 80 deg, filled = thumb_ip 83 deg. The witnesses' other joints "
        "are in the data file; the test asserts each one is outside the admissible domain only through thumb_mcp, "
        "feasible and inside the firmware box (lines 1290-1292).",
        "The two series come from different revisions and methods (R11: ES continuation with an independent "
        "distance; R12: fixed witnesses checked with the scene collision-manager distance of test lines "
        "1234-1241), so they are not one curve.",
        "Ridge minimum (solid, 1.2 pt): the verified minimum over the admissible domain (thumb_mcp up to 60 deg, "
        "thumb_ip up to 83 deg) is 2.4188-2.4200 mm (M) and 2.6223-2.6228 mm (L) (09:56, 06:69); the lower end is "
        "drawn across the operator range only, as a bound, not as a curve.",
        "Floors (dashed): the pinned 2.40 / 2.60 mm (glove1 9564dd1 cad/parameters.py:260) lie 0.019 / 0.022 mm "
        "below the ridge minima (under 1 pt at this scale), which would hide them under the ridge line, so they "
        "are drawn across the firmware margin only, as a reference level. The floor is the clearance that every "
        "admissible witness pose must keep in the R12 tests (tests/test_clash.py:1053, 1059, 1070); it is not a "
        "limit inside the margin. The comment on that pin "
        "quotes the ridge minima as 2.4189 / 2.6222 mm; the paper and the R11 review give 2.4188 / 2.6223 mm.",
        "Bands: operator range = thumb_mcp inside HAND_RANGE (0-60 deg, glove1 3239eae cad/parameters.py:149); "
        "firmware margin = past HAND_RANGE with every servo inside P.JOINTS. There is no thumb_mcp servo: "
        "thumb_mcp moves the thumb arm, whose servos are G10-G12, and G13 drives thumb_ip (servo = thumb_ip - 10, "
        "so thumb_ip spans -3 to 83 deg).",
        "Firmware margin checked with glove1 3239eae cad/kinematics.py (byte-identical at 9564dd1, thumb rows of "
        "P.JOINTS unchanged) in %.2f deg steps: with the other joints at HAND_HOME, thumb_mcp stays in the box "
        "from 55 deg to %.2f deg (M) / %.2f deg (L); with the other joints at each R12 witness, to %.2f-%.2f deg "
        "(M) / %.2f-%.2f deg (L). The first servo to leave is %s (G10, below its -29 deg limit). So the band "
        "continues past the plotted 67 deg "
        "(arrow); 67 is not a thumb_mcp limit (the only 67 in P.JOINTS is the G12 thumb_elbow servo limit, in "
        "degrees from home)." % (
            SCAN_STEP, fw["M"]["hand_home_last_in_box_deg"], fw["L"]["hand_home_last_in_box_deg"],
            fw["M"]["r12_witnesses_last_in_box_deg"][0], fw["M"]["r12_witnesses_last_in_box_deg"][1],
            fw["L"]["r12_witnesses_last_in_box_deg"][0], fw["L"]["r12_witnesses_last_in_box_deg"][1],
            " and ".join(data["firmware_box"]["binding_servos"])),
        "09:56 cites tests/test_clash.py:1268--1280 for the R12 bounds; the Size L thumb_ip 83 deg witnesses are "
        "on lines 1282-1285.",
        "Colour: grey = R11 (superseded), green = provisional R12 (review not converged). Panel a = Size M, "
        "panel b = Size L, same axes. Series are labelled directly in panel b and apply to both panels.",
    ]
    sources = sorted({data["r11_continuation"]["provenance"][0]}
                     | {p for b in data["r12_onset_bounds"]
                        for p in b["provenance"] + b["test_asserts"] + b["test_distance"]["provenance"]}
                     | {p for ln in data["lines"] for p in ln["provenance"] + ln.get("role", {}).get("provenance", [])}
                     | {p for b in data["bands"] for p in b["provenance"]}
                     | {data["x_range_deg"]["provenance"], data["quantity"]["provenance"]})
    pc.write_sidecar(STEM, __file__, width_in=W_IN, height_in=H_IN, dpi=300, data=[OUT_JSON], sources=sources,
                     numbers=numbers, notes=notes, extra={"data_file": data_rel})
    print("wrote", data_rel, *outputs, "figures/%s.json" % STEM)


def lines_value(data, key):
    return next(ln["values_mm"] for ln in data["lines"] if ln["id"] == key)


if __name__ == "__main__":
    main()
