"""fig08: lifecycle of a persisted key-cycle obligation at 14990fa5.

Four columns, left to right: what triggers a record, how the record is written,
what blocks while it exists, and how an operator clears it. Every box is read from
committed code; nothing here has run on the robot computer.

Code anchors (lowlevel/powerboard.py at 14990fa5 unless noted):
  state file    DEFAULT_KEY_CYCLE_STATE :46, KEY_CYCLE_STATE :47, contract :48-56,
                BOOT_ID_PATH :57 (24 V rail docstring :58-61), KEY_CYCLE_MIN_SILENCE :62
  triggers      configure() :1442-1507 (reads :1459-1462, snapshot :1466, record :1477-1478,
                frame 0 rollback :1481-1486, frame 1 rollback :1487-1493);
                clamp_test() :487-526; overcurrent_test() :533-569;
                Monitor._read_reply() :2177-2208 -> _persist_record() :2157-2169
  record        record_key_cycle_owed() :1040-1083 (entry :1071-1075, refuse :1078-1080,
                merge :1081-1083); flags CLAMP/TRIP_NEEDS_KEY_CYCLE :658, :660
  write         _write_state() :881-902 (parent check :883-889, mkstemp :891,
                write/flush/fsync :895-897, chmod :898, os.replace :899); no directory fsync
  inspect       _inspect_state() :754-871, _MAX_STATE_BYTES :751, _reject_json_constant :238
  blocking      load_key_cycle_owed() :1086-1100; Monitor init :1649; L4 :2164-2169;
                board_block lowlevel/safety.py:819-833; gates lowlevel/control.py:493, :524,
                lowlevel/daemon.py:594, :620
  clearing      sysid/bench.py:31-33, :1155-1168, :1540-1590; witness_power_cycle() :948-1037;
                stage_corrupt_key_cycle_recovery() :1141-1189; acknowledge_key_cycle()
                :1192-1309; _read_and_validate_registers() :1103-1125
Finding: R22-A-4 is council seat A of round 22 (report anchor in META).
"""

import os
import re

from matplotlib.patches import Polygon

import _p06_common as c

W, H = 6.5, 3.75
PB = "lowlevel/powerboard.py"
SAFETY = "lowlevel/safety.py"
BENCH = "sysid/bench.py"
REP = "council-r%d-tk1-power-bom-docs-%s.md"
TEX = "sections/07_key_cycle_persistence.tex"

LH = 0.118            # line pitch at 7 pt (inches)
CAP = 0.0707          # Inter cap height at 7 pt
PAD_T, PAD_B, PAD_X = 0.06, 0.065, 0.07
PAD_NOTE = 0.05       # side padding of the borderless tinted callout
RUN_GAP = 0.04
TRI_W, TRI_SLOT = 0.07, 0.10
NUM_DX = 0.10         # step numeral slot in the _write_state() box
INSET = 0.05          # dashed gap box inside the _write_state() box
DOG = 0.09            # dog-ear of the file shape
GAP_LS = (0, (3.0, 1.8))
MARGIN = 0.05

COLS = {1: (0.08, 1.46), 2: (1.64, 3.14), 3: (3.32, 4.54), 4: (4.72, 6.42)}
HEADERS = ((1, "Trigger"), (2, "Atomic file update"), (3, "Blocking"), (4, "Operator clearing"))
HEAD_Y, RULE_Y, Y_TOP = H - 0.17, H - 0.23, H - 0.29
STACK_GAP, ARROW_GAP, FIN_GAP = 0.16, 0.20, 0.22
GX1 = (COLS[1][1] + COLS[2][0]) / 2.0     # gutter between columns 1 and 2
GX3 = (COLS[3][1] + COLS[4][0]) / 2.0     # gutter between columns 3 and 4
FOOTER = ("Code paths at 14990fa5. No state file has been written on the robot computer; "
          "real power-loss behavior is untested.")
FOOTER_Y = 0.08

# Text runs: (kind, text). b bold ink, t ink, n slatedeep, f finding triangle + ink id,
# k step numeral (slatedeep, fixed slot).
TXT = {
    "T1a": [[("b", "configure()"), ("n", "synchronous")],
            [("n", "also clamp_test() and")],
            [("n", "overcurrent_test()")],
            [("t", "read the held values,")],
            [("t", "persist the obligation,")],
            [("t", "then send WRITE_PARAM")],
            [("n", "OSError: no frame is sent")]],
    "T1b": [[("t", "BusError on the 0x8003")],
            [("t", "frame: file rolled back;")],
            [("t", "on the 0x8001 frame: trip")],
            [("t", "undone, clamp kept")]],
    "T2": [[("b", "Monitor"), ("n", "online")],
           [("t", "read-back reply differs")],
           [("t", "from a written target")]],
    "CALL": [[("b", "_inspect_state() rejects")],
             [("t", "symlinks, non-regular files,")],
             [("t", "files over 16,384 bytes,")],
             [("t", "non-finite JSON values,")],
             [("t", "keys other than clamp, trip")],
             [("n", "a rejected file is never")],
             [("n", "overwritten and still blocks")]],
    "R": [[("b", "record_key_cycle_owed()")],
          [("t", "refuses to overwrite a")],
          [("t", "rejected record; merges")],
          [("t", "clamp and trip entries")]],
    "WS": [[("b", "_write_state()")],
           [("k", "1"), ("t", "mkstemp in state dir")],
           [("k", "2"), ("t", "write, flush, fsync(fd)")],
           [("k", "3"), ("t", "chmod 0644")],
           [("k", "4"), ("t", "os.replace into place")]],
    "GAP": [[("t", "no fsync of state dir")],
            [("n", "open durability gap")]],
    "FILE": [[("b", "key-cycle-owed"), ("n", "JSON")],
             [("t", "in StateDirectory=tk1; each")],
             [("t", "entry holds wanted, reason,")],
             [("t", "optional stored and boot_id")]],
    "L4": [[("b", "L4"), ("t", "persist error")],
           [("t", "the Monitor's write")],
           [("t", "raised OSError")],
           [("n", "no reset in code")]],
    "BB": [[("b", "board_block()")],
           [("t", "refuses stand, walk,")],
           [("t", "set_velocity, set_arms")]],
    "L2": [[("b", "L2"), ("t", "key_cycle_owed")],
           [("t", "loaded at Monitor start")],
           [("t", "or set by the Monitor")]],
    "K0": [[("b", "sysid.bench power-key-cycled")],
           [("t", "runs acknowledge_key_cycle()")]],
    "K1": [[("b", "default"), ("n", "PC on the 24 V rail")],
           [("t", "the key pull reboots the PC;")],
           [("t", "boot_id must differ from every")],
           [("t", "recorded boot_id")],
           [("n", "no boot_id: operator-confirmed")]],
    "K2": [[("b", "--wait-cycle"), ("n", "wall-powered PC")],
           [("t", "\u2265 5.0 s continuous CAN silence,")],
           [("t", "then a STATUS reply, within 120 s")],
           [("f", "O5"), ("t", "an unplugged cable")],
           [("t", "or USB\u2013CAN hub also passes")]],
    "K3": [[("b", "--reset-corrupt")],
           [("t", "malformed regular file only;")],
           [("t", "with --wait-cycle: cleared after")],
           [("t", "the silence; without: replaced by")],
           [("t", "a fresh boot_id-stamped record")]],
    "FIN": [[("b", "record unlinked")],
            [("t", "once 0x8003 and 0x8001 read")],
            [("t", "back finite, in range and at")],
            [("t", "any recorded wanted value")],
            [("n", "next daemon start loads no L2")]],
}


def seg_h(n):
    return PAD_T + CAP + (n - 1) * LH + PAD_B


def layout():
    """Box geometry from the text: name -> dict(x0, y0, x1, y1, segs, hs, style)."""
    boxes = {}

    def put(name, col, top, segs, style, extra=0.0):
        x0, x1 = COLS[col]
        hs = [seg_h(len(TXT[s])) for s in segs]
        boxes[name] = dict(x0=x0, x1=x1, y1=top, y0=top - sum(hs) - extra, segs=segs, hs=hs,
                           style=style)
        return boxes[name]

    t1 = put("T1", 1, Y_TOP, ["T1a", "T1b"], "plain")
    t2 = put("T2", 1, t1["y0"] - STACK_GAP, ["T2"], "plain")
    put("CALL", 1, t2["y0"] - STACK_GAP, ["CALL"], "note")
    r = put("R", 2, Y_TOP, ["R"], "plain")
    ws = put("WS", 2, r["y0"] - ARROW_GAP, ["WS"], "write", extra=seg_h(len(TXT["GAP"])) + INSET)
    f = put("FILE", 2, ws["y0"] - ARROW_GAP, ["FILE"], "doc")
    put("L4", 3, Y_TOP, ["L4"], "block")
    f_mid = (f["y0"] + f["y1"]) / 2.0
    put("L2", 3, f_mid + seg_h(len(TXT["L2"])) / 2.0, ["L2"], "block")
    bb_mid = (boxes["L4"]["y0"] + boxes["L2"]["y1"]) / 2.0
    put("BB", 3, bb_mid + seg_h(len(TXT["BB"])) / 2.0, ["BB"], "plain")
    cont = put("CONT", 4, Y_TOP, ["K0", "K1", "K2", "K3"], "plain")
    put("FIN", 4, cont["y0"] - FIN_GAP, ["FIN"], "plain")
    return boxes


B = layout()


def _mid(name):
    b = B[name]
    return (b["y0"] + b["y1"]) / 2.0


def _cx(name):
    b = B[name]
    return (b["x0"] + b["x1"]) / 2.0


def _gap_box():
    ws = B["WS"]
    top = ws["y1"] - ws["hs"][0]
    return ws["x0"] + INSET, top - seg_h(len(TXT["GAP"])), ws["x1"] - INSET, top


Y_FLOW = _mid("R")                         # T1 -> R and R -> L4 share this level
Y_FILE = _mid("FILE")                      # FILE -> L2 and L2 -> clearing start here
Y_K0 = B["CONT"]["y1"] - B["CONT"]["hs"][0] / 2.0
Y_LEADER = B["CALL"]["y1"] - PAD_T - CAP / 2.0

# Connectors: id, kind, points, from box, to box. Junctions are where a line may meet another.
EDGES = [
    ("T1-R", "arrow", [(B["T1"]["x1"], Y_FLOW), (B["R"]["x0"], Y_FLOW)], "T1", "R"),
    ("T2-join", "line", [(B["T2"]["x1"], _mid("T2")), (GX1, _mid("T2")), (GX1, Y_FLOW)], "T2", None),
    ("R-WS", "arrow", [(_cx("R"), B["R"]["y0"]), (_cx("R"), B["WS"]["y1"])], "R", "WS"),
    ("WS-FILE", "arrow", [(_cx("WS"), B["WS"]["y0"]), (_cx("WS"), B["FILE"]["y1"])], "WS", "FILE"),
    ("R-L4", "arrow", [(B["R"]["x1"], Y_FLOW), (B["L4"]["x0"], Y_FLOW)], "R", "L4"),
    ("FILE-L2", "arrow", [(B["FILE"]["x1"], Y_FILE), (B["L2"]["x0"], Y_FILE)], "FILE", "L2"),
    ("L4-BB", "arrow", [(_cx("L4"), B["L4"]["y0"]), (_cx("L4"), B["BB"]["y1"])], "L4", "BB"),
    ("L2-BB", "arrow", [(_cx("L2"), B["L2"]["y1"]), (_cx("L2"), B["BB"]["y0"])], "L2", "BB"),
    ("L2-CONT", "arrow", [(B["L2"]["x1"], Y_FILE), (GX3, Y_FILE), (GX3, Y_K0), (B["CONT"]["x0"], Y_K0)],
     "L2", "CONT"),
    ("CONT-FIN", "arrow", [(_cx("CONT"), B["CONT"]["y0"]), (_cx("CONT"), B["FIN"]["y1"])], "CONT", "FIN"),
    ("CALL-FILE", "leader", [(B["CALL"]["x1"], Y_LEADER), (B["FILE"]["x0"], Y_LEADER)], "CALL", "FILE"),
]
JUNCTIONS = ((GX1, Y_FLOW),)


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------
def _run_style(kind):
    color = c.SLATEDEEP if kind in ("n", "k") else c.INK
    weight = "bold" if kind == "b" else "normal"
    return color, weight


def _run_width(ax, kind, s):
    if kind == "k":
        return NUM_DX - RUN_GAP
    _col, weight = _run_style(kind)
    w = c.text_width(ax, s, weight=weight)
    return w + TRI_SLOT if kind == "f" else w


def line_width(ax, parts):
    return sum(_run_width(ax, k, s) for k, s in parts) + RUN_GAP * (len(parts) - 1)


def draw_line(ax, x, y, parts):
    xx = x
    for kind, s in parts:
        w = _run_width(ax, kind, s)
        if kind == "f":
            c.finding(ax, xx + TRI_W / 2.0, y + CAP / 2.0)
            c.txt(ax, xx + TRI_SLOT, y, s)
        else:
            col, weight = _run_style(kind)
            c.txt(ax, xx, y, s, color=col, weight=weight)
        xx += w + RUN_GAP


def draw_text(ax, x, top, key):
    first = top - PAD_T - CAP
    for k, parts in enumerate(TXT[key]):
        draw_line(ax, x, first - k * LH, parts)


def _pad(name):
    return PAD_NOTE if B[name]["style"] == "note" else PAD_X


def width_problems(ax):
    """Every line must fit its box: inner width, the gap inset, and the file's dog-ear."""
    probs = []
    for name, b in B.items():
        inner = b["x1"] - b["x0"] - 2 * _pad(name)
        for key in b["segs"]:
            for k, parts in enumerate(TXT[key]):
                w = line_width(ax, parts)
                limit = inner
                if name == "FILE" and k == 0:
                    limit = inner - DOG - 0.03
                if w > limit + 1e-9:
                    probs.append("fig08: %s line %r is %.3f in (limit %.3f)"
                                 % (name, "".join(s for _k, s in parts), w, limit))
    gx0, _gy0, gx1, _gy1 = _gap_box()
    for parts in TXT["GAP"]:
        w = line_width(ax, parts)
        if w > gx1 - gx0 - 2 * PAD_X + 1e-9:
            probs.append("fig08: gap line %r is %.3f in" % ("".join(s for _k, s in parts), w))
    return probs


# ---------------------------------------------------------------------------
# Shapes
# ---------------------------------------------------------------------------
def draw_box(ax, name):
    b = B[name]
    x0, y0, x1, y1, style = b["x0"], b["y0"], b["x1"], b["y1"], b["style"]
    w, h = x1 - x0, y1 - y0
    if style in ("plain", "write"):
        c.rect(ax, x0, y0, w, h, fc="none", ec=c.INK, lw=c.LW_BOX, z=2)
    elif style == "block":
        c.double_rect(ax, x0, y0, w, h, ec=c.VERMILION, lw=c.LW_BOX, z=2)
    elif style == "note":
        c.rect(ax, x0, y0, w, h, fc=c.T12["slate"], ec="none", lw=0.0, z=1)
    elif style == "doc":
        pts = [(x0, y0), (x1, y0), (x1, y1 - DOG), (x1 - DOG, y1), (x0, y1)]
        ax.add_patch(Polygon(pts, closed=True, facecolor="none", edgecolor=c.INK,
                             linewidth=c.LW_BOX, joinstyle="miter", zorder=2))
        c.line(ax, [x1 - DOG, x1 - DOG, x1], [y1, y1 - DOG, y1 - DOG], color=c.INK, lw=c.LW_BOX,
               z=2)
    else:
        raise c.P06FigureError("fig08: unknown box style %r" % style)
    top = y1
    for k, (key, hseg) in enumerate(zip(b["segs"], b["hs"])):
        if k > 0:
            c.line(ax, [x0, x1], [top, top], color=c.HAIR, lw=c.LW_AXIS, z=2.1)
        draw_text(ax, x0 + _pad(name), top, key)
        top -= hseg
    if style == "write":
        gx0, gy0, gx1, gy1 = _gap_box()
        c.rect(ax, gx0, gy0, gx1 - gx0, gy1 - gy0, fc="none", ec=c.SLATE, lw=c.LW_AXIS, ls=GAP_LS,
               z=2.2)
        draw_text(ax, gx0 + PAD_X, gy1, "GAP")


def draw_edges(ax):
    for _eid, kind, pts, _src, _dst in EDGES:
        if kind == "arrow":
            c.arrow(ax, pts, color=c.INK, lw=c.LW_AXIS, z=3)
        elif kind == "line":
            c.line(ax, [p[0] for p in pts], [p[1] for p in pts], color=c.INK, lw=c.LW_AXIS, z=3)
        else:
            c.line(ax, [p[0] for p in pts], [p[1] for p in pts], color=c.SLATEDEEP,
                   lw=c.LW_LEADER, z=3)
    for x, y in JUNCTIONS:
        ax.plot([x], [y], ls="none", marker="o", ms=3.0, mfc=c.INK, mec=c.INK, mew=0.0, zorder=5)


def draw_headers(ax):
    for col, s in HEADERS:
        x0, x1 = COLS[col]
        c.txt(ax, x0, HEAD_Y, s, size=c.FS_LABEL, weight="bold")
        c.line(ax, [x0, x1], [RULE_Y, RULE_Y], color=c.HAIR, lw=c.LW_BOX, z=2)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def _box_rect(name):
    b = B[name]
    return b["x0"], b["y0"], b["x1"], b["y1"]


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
    x0, y0, x1, y1 = _box_rect(name)
    x, y = pt
    on_v = (abs(x - x0) < eps or abs(x - x1) < eps) and y0 - eps <= y <= y1 + eps
    on_h = (abs(y - y0) < eps or abs(y - y1) < eps) and x0 - eps <= x <= x1 + eps
    if name == "FILE" and on_h and abs(y - y1) < eps and x > x1 - DOG + eps:
        return False                       # the dog-ear has no top edge there
    return on_v or on_h


def edge_problems():
    probs, segs = [], []
    for eid, _kind, pts, src, dst in EDGES:
        for a, b in zip(pts[:-1], pts[1:]):
            if abs(a[0] - b[0]) > 1e-9 and abs(a[1] - b[1]) > 1e-9:
                probs.append("fig08: %s segment %s-%s is not orthogonal" % (eid, a, b))
            segs.append((eid, a, b))
        if src and not _on_border(pts[0], src):
            probs.append("fig08: %s does not start on %s" % (eid, src))
        if dst and not _on_border(pts[-1], dst):
            probs.append("fig08: %s does not end on %s" % (eid, dst))
    for i in range(len(segs)):
        ei, a, b = segs[i]
        for j in range(i + 1, len(segs)):
            ej, p, q = segs[j]
            if ei == ej:
                continue
            for pt in _ortho_inter(a, b, p, q):
                if not any(abs(pt[0] - jx) < 1e-6 and abs(pt[1] - jy) < 1e-6 for jx, jy in JUNCTIONS):
                    probs.append("fig08: %s meets %s at (%.2f, %.2f)" % (ei, ej, pt[0], pt[1]))
    shrink = 0.01
    for eid, a, b in segs:
        for name in B:
            x0, y0, x1, y1 = _box_rect(name)
            if c._seg_hits_box(a[0], a[1], b[0], b[1], x0 + shrink, y0 + shrink, x1 - shrink,
                               y1 - shrink):
                probs.append("fig08: %s crosses the inside of %s" % (eid, name))
    names = list(B)
    for i, n1 in enumerate(names):
        a0, b0, a1, b1 = _box_rect(n1)
        for n2 in names[i + 1:]:
            p0, q0, p1, q1 = _box_rect(n2)
            if a0 < p1 and p0 < a1 and b0 < q1 and q0 < b1:
                probs.append("fig08: boxes %s and %s overlap" % (n1, n2))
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
            probs.append("fig08: %s is %.3f in from the canvas edge" % (what, m))

    for t in c._drawn_texts(fig):
        check("text %r" % t.get_text(), t.get_window_extent(r))
    for p in ax.patches:
        check("patch at %s" % (p.get_window_extent(r).bounds,), p.get_window_extent(r))
    for ln in ax.lines:
        check("line", ln.get_window_extent(r))
    return probs


NUM_RE = re.compile(r"(?<![\w.,\-])(0x[0-9A-Fa-f]+|\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
                    r"(?![\w.]|,\d)")


def printed_numbers():
    nums = set()
    for key, lines in TXT.items():
        for parts in lines:
            for kind, s in parts:
                if kind in ("k", "f"):
                    continue
                nums.update(NUM_RE.findall(s))
    return nums


def self_check():
    """Each printed number must appear in a provenance value; the plan's six claims must print."""
    vals = " | ".join("%s %s" % (q, v) for q, v, _l, _a in META["provenance"])
    missing = sorted(n for n in printed_numbers() if not re.search(r"(?<![\w.])%s(?![\w])"
                                                                   % re.escape(n), vals))
    if missing:
        raise c.P06FigureError("fig08: printed numbers without provenance rows: %s" % missing)
    flat = " ".join(s for lines in TXT.values() for parts in lines for _k, s in parts)
    for must in ("16,384", "0644", "5.0 s", "120 s", "O5", "mkstemp", "os.replace",
                 "fsync(fd)", "board_block()", "power-key-cycled", "--wait-cycle", "--reset-corrupt",
                 "boot_id", "symlinks", "non-regular", "non-finite JSON", "open durability gap"):
        if must not in flat:
            raise c.P06FigureError("fig08: the figure does not print %r" % must)
    return len(printed_numbers())


def verify_against_tex():
    """The caption's numbers and names must be in the section text when it is reachable."""
    path = os.path.normpath(os.path.join(c.HERE, "..", TEX))
    if not os.path.isfile(path):
        return "section 07 not reachable; frozen text used"
    with open(path, encoding="utf-8") as fh:
        tex = fh.read()
    want = ("\\tkqty{16384}{\\byte}", "0o644", "\\tkqty{5.0}{\\second}", "\\tkqty{120.0}{\\second}",
            "O5", "power-key-cycled", "--wait-cycle", "--reset-corrupt",
            "\\_inspect\\_state()", "mkstemp", "os.replace", "StateDirectory=tk1",
            "0x8003", "0x8001", "\\tkqty{24}{\\volt}", "14990fa5")
    absent = [w for w in want if w not in tex]
    if absent:
        raise c.P06FigureError("fig08: section 07 no longer contains %s" % absent)
    return "caption and section 07 carry all %d checked strings" % len(want)


META = {
    "stem": "fig08_key_cycle_state_file",
    "width": "wide",
    "height_in": H,
    "design_height_in": 2.79,
    "height_note": "taller than the 21:9 design height so the four columns keep 7 pt text, "
                   "orthogonal connectors and no overlaps",
    "tex": TEX + ":11-17 (figure*, \\tkwidegraphic; caption :14-15)",
    "sources": [PB + "@14990fa5", SAFETY + "@14990fa5", BENCH + "@14990fa5",
                "lowlevel/control.py@14990fa5", "lowlevel/daemon.py@14990fa5",
                "docs/build.md@14990fa5", TEX, REP % (22, "opus"), REP % (13, "{opus,carbon}")],
    "provenance": [
        ("state file path", "key-cycle-owed in systemd StateDirectory=tk1", "committed-code", PB + ":46-47"),
        ("state file contract", "persisted before WRITE_PARAM; cleared only by "
         "acknowledge_key_cycle()", "docstring", PB + ":48-56"),
        ("configure() reads the held 0x8003 and 0x8001", "validate=False", "committed-code",
         PB + ":1459-1462"),
        ("configure() persists before the first frame", "record_key_cycle_owed() then bus.send",
         "committed-code", PB + ":1466-1482"),
        ("clamp_test() persists before its 0x8003 write", "record :509, send :511, rollback "
         ":512-515", "committed-code", PB + ":487-526"),
        ("overcurrent_test() persists before its 0x8001 write", "record :552, send :554, "
         "rollback :555-558", "committed-code", PB + ":533-569"),
        ("OSError while persisting", "raised before any bus.send (no frame is sent)",
         "committed-code", PB + ":1477-1482, :1078-1080"),
        ("BusError on the 0x8003 frame", "snapshot restored", "committed-code", PB + ":1481-1486"),
        ("BusError on the 0x8001 frame", "snapshot restored, clamp re-recorded (trip undone, "
         "clamp kept)", "committed-code", PB + ":1487-1493"),
        ("Monitor persists on a differing read-back reply", "_read_reply() -> _persist_record()",
         "committed-code", PB + ":2177-2208, :2157-2163"),
        ("record_key_cycle_owed() on a rejected record", "raises OSError (refusing to overwrite)",
         "committed-code", PB + ":1078-1080"),
        ("record_key_cycle_owed() merge", "clamp and trip entries merged", "committed-code",
         PB + ":1081-1083"),
        ("entry fields", "wanted, reason; stored if known; boot_id if known and the flag is set",
         "committed-code", PB + ":1071-1075"),
        ("CLAMP_NEEDS_KEY_CYCLE / TRIP_NEEDS_KEY_CYCLE", "True / True", "committed-code",
         PB + ":658, :660"),
        ("_write_state() steps", "mkstemp in daemon state dir, write, flush, fsync(fd), chmod 0644, "
         "os.replace", "committed-code", PB + ":881-902 (mkstemp :891, fsync :895-897, "
         "chmod :898, replace :899)"),
        ("file mode", "0644", "committed-code", PB + ":898"),
        ("parent state directory must exist (default path)", "raises otherwise",
         "committed-code", PB + ":883-889"),
        ("parent-directory fsync", "absent", "committed-code", PB + ":881-902"),
        ("'open durability gap'", "the paper's stated limitation", "plan-doc", TEX + ":48"),
        ("_MAX_STATE_BYTES", "16,384 bytes", "committed-code", PB + ":751"),
        ("_inspect_state() rejects symlinks", "O_NOFOLLOW -> ELOOP", "committed-code",
         PB + ":765-770"),
        ("_inspect_state() rejects non-regular files", "EOPNOTSUPP / ENXIO; S_ISREG",
         "committed-code", PB + ":771-772, :791-792"),
        ("_inspect_state() rejects files over the limit", "over 16,384 bytes", "committed-code",
         PB + ":795-818"),
        ("_inspect_state() rejects non-finite JSON values", "parse_constant=_reject_json_constant",
         "committed-code", PB + ":820-821, :238"),
        ("_inspect_state() rejects other keys", "keys must be a non-empty subset of clamp, trip",
         "committed-code", PB + ":828"),
        ("a rejected file still blocks", "load_key_cycle_owed() returns the error",
         "committed-code", PB + ":1090-1092"),
        ("L2 key_cycle_owed loaded at Monitor start", "load_key_cycle_owed()", "committed-code",
         PB + ":1649"),
        ("L2 set by the Monitor", "_persist_record()", "committed-code", PB + ":2158"),
        ("L4 persist error", "the Monitor's record raised OSError", "committed-code",
         PB + ":2164-2169"),
        ("L4 reset", "none in code (sticky setup_error)", "committed-code", PB + ":1682, :1769-1772"),
        ("board_block()", "setup_error or key_cycle_owed", "committed-code", SAFETY + ":819-833"),
        ("board_block() gates", "stand, walk, set_velocity, set_arms", "committed-code",
         "lowlevel/control.py:493, :524; lowlevel/daemon.py:594, :620"),
        ("sysid.bench power-key-cycled", "runs acknowledge_key_cycle()", "committed-code",
         BENCH + ":31-33, :1540-1590"),
        ("24 V rail", "PC on the board's 24 V output; the key pull reboots it", "docstring",
         PB + ":58-61"),
        ("default path boot_id check", "refuse if the current boot_id equals a recorded one",
         "committed-code", PB + ":1291-1301"),
        ("no boot_id: operator-confirmed", "boot ID unavailable, or the record had none",
         "committed-code", PB + ":1302-1307"),
        ("--wait-cycle", "wall-powered PC (or PC powered ahead of the key)", "committed-code",
         BENCH + ":1155-1161"),
        ("KEY_CYCLE_MIN_SILENCE", "5.0 s", "committed-code", PB + ":62"),
        ("witness timeout", "120 s (120.0)", "committed-code", PB + ":954, :1201"),
        ("STATUS reply after the silence", "required", "committed-code", PB + ":1000-1015"),
        ("--wait-cycle skips the boot_id check", "evidence is the witnessed silence",
         "committed-code", PB + ":1284-1285"),
        ("R22-A-4", "any CAN outage of 5.0 s or more passes as a key pull (open)",
         "reviewer-probe", REP % (22, "opus") + ":156"),
        ("--reset-corrupt", "malformed regular file only", "committed-code",
         BENCH + ":1162-1168; " + PB + ":1217-1223"),
        ("--reset-corrupt with --wait-cycle", "witness, read registers, unlink", "committed-code",
         PB + ":1232-1236"),
        ("--reset-corrupt without --wait-cycle", "fresh boot_id-stamped pending record",
         "committed-code", PB + ":1141-1189; " + BENCH + ":1540-1590"),
        ("record unlinked", "after 0x8003 and 0x8001 read back finite, in range and at any "
         "recorded wanted value", "committed-code", PB + ":1103-1125, :1247-1283, :1308"),
        ("CLAMP_TOLERANCE (wanted-value match)", "0.05", "committed-code", PB + ":656"),
        ("registers", "0x8003 discharge (clamp), 0x8001 overcurrent (trip)", "committed-code",
         PB + ":146-147"),
        ("next daemon start loads no L2", "restart procedure after power-key-cycled",
         "committed-code", PB + ":1649; docs/build.md:1008-1017"),
        ("footer", "no state file written on the robot computer; power-loss behavior untested",
         "author-check", TEX + ":14"),
        ("R13 Seat A on the directory fsync", "called the missing fsync harmless", "reviewer-gate",
         REP % (13, "opus") + ":207"),
    ],
    "flags": [
        "Height 3.75 in against the 2.79 in (21:9) design height so all four columns keep 7 pt "
        "text, orthogonal connectors and no overlaps.",
        "witness_power_cycle() needs min_silent_probes = max(2, int(5.0 // 0.5)) = 10 unanswered "
        "probes at the 5.0 s default (lowlevel/powerboard.py:963); 07_key_cycle_persistence.tex:42 "
        "says 'at least 2'. The figure prints neither count.",
        "The default path accepts 'operator-confirmed' evidence when the boot ID is unavailable or "
        "the record has none (lowlevel/powerboard.py:1302-1307); drawn as a slatedeep note.",
        "With --wait-cycle the boot_id check is skipped (lowlevel/powerboard.py:1284-1285): the "
        "witnessed silence is the only evidence. --wait-cycle also covers a PC powered ahead of the "
        "key (sysid/bench.py:1155-1161); the row says 'wall-powered PC'.",
        "board_block() gates four commands: stand, walk, set_velocity and set_arms "
        "(lowlevel/control.py:493, :524; lowlevel/daemon.py:594, :620). The paper and the code's "
        "own refusal message (lowlevel/powerboard.py:1270, docs/build.md:1026) name only stand, "
        "walk and set_arms.",
        "The caption cites lowlevel/powerboard.py:47-56; the path constant starts at :46 "
        "(DEFAULT_KEY_CYCLE_STATE), as 07_key_cycle_persistence.tex:22 cites (:46-56).",
        "The missing parent-directory fsync is drawn as an open durability gap (slate dashed, no "
        "triangle: it is the paper's stated limitation, not an open council finding). Round 13 "
        "Seat A called it harmless (council-r13-...-opus.md:207); Round 13 Seat B claimed a "
        "directory fsync exists (council-r13-...-carbon.md:173), which the code does not do.",
        "L4 (persist error) is drawn although the caption omits it: it is how a failed Monitor "
        "persist blocks (lowlevel/powerboard.py:2164-2169; lowlevel/safety.py:819-833).",
        "L2 in memory clears only at the next daemon start (Monitor.key_cycle_owed is set at "
        ":1649 and :2158 and never cleared in process; docs/build.md:1008-1017 restarts the "
        "daemon); 07_key_cycle_persistence.tex:38 says L2 clears only through "
        "acknowledge_key_cycle().",
        "The text's limitation that a plain 'sudo reboot' rotates boot_id "
        "(07_key_cycle_persistence.tex:49) is not drawn.",
        "07_key_cycle_persistence.tex:26 cites the rollback as :1481-1499; the rollback is "
        ":1481-1493 and :1494-1499 raise PowerSetupFailed.",
        "--reset-corrupt without --wait-cycle does not unlink: it writes a boot_id-stamped pending "
        "record (lowlevel/powerboard.py:1141-1189) that the default path clears after a reboot. "
        "The row says so; the arrow to 'record unlinked' is the shared end state.",
    ],
}


def main():
    n_nums = self_check()
    note = verify_against_tex()
    fig, ax = c.canvas("wide", H)
    probs = width_problems(ax)
    if probs:
        raise c.P06FigureError("fig08: text overflows:\n  " + "\n  ".join(probs))
    draw_headers(ax)
    for name in B:
        draw_box(ax, name)
    draw_edges(ax)
    fw = c.text_width(ax, FOOTER, style="italic")
    if 0.08 + fw > W - 0.08:
        raise c.P06FigureError("fig08: footer is %.2f in wide" % fw)
    if min(b["y0"] for b in B.values()) < FOOTER_Y + 0.17:
        raise c.P06FigureError("fig08: boxes run into the footer band")
    c.footer(ax, 0.08, FOOTER_Y, FOOTER)
    extra = edge_problems() + margin_problems(fig, ax)
    c.save(fig, META["stem"], geometry=True, extra_problems=extra)
    return "fig08: %d boxes, %d connectors, %d printed numbers with provenance; %s" % (
        len(B), len(EDGES), n_nums, note)


if __name__ == "__main__":
    c.run_main(lambda: print(main()))
