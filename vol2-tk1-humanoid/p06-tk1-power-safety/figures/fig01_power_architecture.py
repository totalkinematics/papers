"""fig01: the tk1 power and stop architecture as designed at commit 14990fa5.

A single-line design diagram (positive side only) drawn from the BOM, the wiring
documents and the code, all read with `git show` at 14990fa5. Nothing from the robot
repository is imported or executed. Anchors:

  sources     docs/bom.md:143 (2 x CNHL 6S 5000 mAh), :74 (LRS-600-48, 48 V 12.5 A);
              the tether's 20 A MINI sits at the supply end (bom :55, harness.md:110);
              never both at once: build.md:976-978, harness.md:75
  fuse lead   the 50 A fuse sits ahead of the XT90-S key (build.md:949, harness.md:76):
              a JLLN050 Class T with packs (bom :147, build.md:944-948), the 50 A MAXI
              on the bench (bom :55, build.md:948, harness.md:111); the key breaks +
              only (bom :63, harness.md:76-77)
  board       RobStride power board V1.3 (bom :59); one total trip over four branches,
              20 A stand, 40 A legs or wheels, factory 80 A (safety.py:81-90,
              build.md:728-730); PRE/DIS_R -> 3 A MINI -> HS100 10 ohm 100 W (bom :52,
              :57; harness.md:78); CAN LINK -> can4 (harness.md:87)
  servo feed  RSDW60G-12 teed on the board side of the key through a 5 A MINI
              (bom :146; build.md:772-780; harness.md:79); four STS3215 (build.md:775-778);
              C5 build.md:952-964; strict xfail tests/test_neon_2026_12_hardware_power.py:71-77
  stop lanes  software: build.md:666-675, :759; harness.md:88; safety.py:116, :372-373,
              :652-679. hardware: build.md:675-688, :754-763; harness.md:86, :93, :95;
              bom :54, :58, :60, :61. C7: build.md:680-683; both cutoffs on the
              resistor body: build.md:485
  inset       FULL_CHARGE pack 50.4 V and bench 48.0 V, DUMP_START 6.0 V, DUMP_STOP 2.0 V
              (powerboard.py:76-81); SUPPLY_LOWEST_TRIP 55.2 V and its docstring
              (:82-83); the two hazards: build.md:998-1003. Band ends are recomputed
              here (author-check) and set in italics.

Reviewer names stay out of the figure text: owner decisions read "(C5)" and "(C7)".
"""

from matplotlib.patches import Circle

import _p06_common as c

SHA = "14990fa5"
PB = "lowlevel/powerboard.py"
SF = "lowlevel/safety.py"
BOM = "docs/bom.md"
BLD = "docs/build.md"
HAR = "docs/harness.md"
TXF = "tests/test_neon_2026_12_hardware_power.py"

W, H = 6.5, 3.85
DY = 0.15                 # lift of the schematic above the inset floor
LW_W = 0.75               # design plan: schematic symbols in ink at 0.75 pt
CAP = 0.0707              # Inter cap height at 7 pt, inches
BOLD = dict(weight="bold")
SD = dict(color=c.SLATEDEEP)

# ---------------------------------------------------------------------------
# Facts at 14990fa5
# ---------------------------------------------------------------------------
FULL_CHARGE = {"pack": 50.4, "bench": 48.0}          # powerboard.py:76 (docstring :77)
DUMP_START, DUMP_STOP = 6.0, 2.0                     # :78, :79 (docstring :80-81)
SUPPLY_LOWEST_TRIP = 55.2                            # :82 (docstring :83)
TRIP_STAND, TRIP_LEGS, TRIP_FACTORY = 20.0, 40.0, 80.0   # safety.py:81-82, :87
QUOTE = ("\u201cA trunk shorting through 1 ohm at a joint draws 48 A: under that trip and "
         "under the 50 A pack fuse, 2.3 kW at the fault, and nothing opens.\u201d")   # build.md:729-730
HW_NOTE = ("any open contact drops FRM01\u2019s trigger; 0.3 s later its NC output closes the "
           "board\u2019s e-stop input, cutting motor power without software.")
SW_NOTE = ("SafeRobot damps at once on any open input; if cutoff 1 still reads open 2 s "
           "later, it also switches motor power off over can4.")
C7_NOTE = ("Owner decision (C7): cutoffs 1 and 2 are the same 100 \u00b0C part on the dump "
           "resistor, so either may open first (build.md:680\u2013683).")
C5_NOTE = ("Owner decision (C5): this 5 A MINI breaks 1 kA, but a short past it draws "
           "1.1\u20131.9 kA (build.md:952\u2013964); strict xfail in the tests.")


def bands():
    """Dump band per source: (stop, start) = FULL_CHARGE + (DUMP_STOP, DUMP_START)."""
    return {k: (v + DUMP_STOP, v + DUMP_START) for k, v in FULL_CHARGE.items()}


def self_check():
    b = bands()
    assert [round(v, 1) for v in b["pack"]] == [52.4, 56.4]
    assert [round(v, 1) for v in b["bench"]] == [50.0, 54.0]
    assert b["pack"][1] > SUPPLY_LOWEST_TRIP      # tether + pack clamp: starts above the trip
    assert b["bench"][0] < FULL_CHARGE["pack"]    # pack + bench clamp: stops below a full pack
    assert b["bench"][1] < SUPPLY_LOWEST_TRIP     # the bench clamp itself starts under the trip
    assert abs(48.0 / 1.0 - 48.0) < 1e-9 and abs(48.0 ** 2 * 1.0 / 1000.0 - 2.3) < 0.01
    assert TRIP_STAND < TRIP_LEGS < TRIP_FACTORY
    return b


META = {
    "stem": "fig01_power_architecture",
    "width": "wide",
    "height_in": H,
    "design_height_in": 2.79,
    "height_note": "the 21:9 design height cannot hold the schematic, both stop lanes, the "
                   "dump-band inset and the quoted rationale at 7 pt; %.2f in keeps every label "
                   "clear" % H,
    "tex": "sections/02_system_overview.tex:10-16 (figure*, \\tkwidegraphic; caption :13-14)",
    "sources": [BOM, BLD, HAR, PB, SF, TXF],
    "provenance": [
        ("pack", "12S LiPo: 2 x CNHL 6S 5000 mAh 40C", "plan-doc", BOM + ":143"),
        ("pack full charge", "50.4 V", "committed-code", PB + ":76-77"),
        ("bench supply", "Mean Well LRS-600-48, 48 V 12.5 A 600 W", "plan-doc", BOM + ":74"),
        ("bench full charge", "48.0 V", "committed-code", PB + ":76-77"),
        ("tether fuse", "20 A MINI 0997020.WXN at the supply end", "plan-doc",
         BOM + ":55; " + HAR + ":110"),
        ("never both at once", "never connect the supply and a pack at the same time; the "
         "tether's XT90 takes the packs' series-lead place on the fuse lead", "plan-doc",
         BLD + ":976-978; " + HAR + ":75"),
        ("main fuse", "50 A: JLLN050 Class T with packs, MAXI 0999050.ZXN on the bench",
         "plan-doc", BOM + ":55, :147; " + BLD + ":944-948"),
        ("fuse ahead of the key", "the fuse block sits ahead of the XT90-S key", "plan-doc",
         BLD + ":949; " + HAR + ":76"),
        ("loop key", "XT90-S, breaks + only", "plan-doc", BOM + ":63; " + HAR + ":76-77"),
        ("power board", "RobStride power board V1.3", "plan-doc", BOM + ":59"),
        ("total trip", "20 A stand, 40 A legs or wheels; one total over four branches, a trip "
         "latches all four", "committed-code", SF + ":81-86"),
        ("factory trip", "80 A", "docstring", SF + ":87; " + BLD + ":728"),
        ("trip rationale (quoted)", "1 ohm trunk short draws 48 A, 2.3 kW, nothing opens",
         "plan-doc", BLD + ":728-730; " + SF + ":87-88"),
        ("1 ohm short at 48 V", "48 A, 2.3 kW", "author-check", BLD + ":729-730"),
        ("dump resistor", "Arcol HS100, 10 ohm, 100 W, on PRE/DIS_R", "plan-doc",
         BOM + ":57; " + HAR + ":78"),
        ("dump fuse", "3 A MINI 0997003.WXN", "plan-doc", BOM + ":52; " + HAR + ":78"),
        ("CAN link", "board CAN LINK to the hub's can4", "plan-doc", HAR + ":87"),
        ("servo converter", "RSDW60G-12, 18-75 V in, isolated 12 V 5 A", "plan-doc",
         BOM + ":146; " + BLD + ":772"),
        ("servo tee", "board side of the key, through a 5 A MINI 0997005.WXN", "plan-doc",
         BLD + ":772-773; " + HAR + ":79"),
        ("servos", "4 STS3215: left and right gripper, neck pan and tilt", "plan-doc",
         BLD + ":775-778"),
        ("servo feed vs stops", "the e-stop and RC stop do not cut the servo converter",
         "plan-doc", BLD + ":779-780"),
        ("C5", "MINI breaks 1 kA; a short past it draws 1.1-1.9 kA; owner decision", "plan-doc",
         BLD + ":952-964"),
        ("C5 test", "strict xfail", "committed-test", TXF + ":71-77"),
        ("hardware lane", "board 5 V -> e-stop NC 2 -> cutoff 2 -> RC relay COM-NO -> FRM01 "
         "trigger", "plan-doc", BLD + ":676-678; " + HAR + ":86, :93"),
        ("FRM01 output", "NC output on the board's e-stop terminal, which cuts motor power "
         "while closed", "plan-doc", BLD + ":678; " + HAR + ":95"),
        ("FRM01 setting", "function 10, T1 = 0.3 s", "plan-doc", BOM + ":61; " + BLD + ":686-688"),
        ("e-stop", "IDEC XW1E 2NC", "plan-doc", BOM + ":54"),
        ("thermal cutoffs", "SEKI ST-22 100 C NC, both strapped to the dump resistor", "plan-doc",
         BOM + ":60; " + BLD + ":485"),
        ("RC relay", "5 V PWM relay, COM-NO in the trigger loop", "plan-doc",
         BOM + ":58; " + BLD + ":754-758"),
        ("board 5 V", "feeds the stop chain only", "plan-doc", BLD + ":762-763; " + HAR + ":86"),
        ("software lane inputs", "e-stop NC 1 GPIO 4, cutoff 1 GPIO 6, RC ch 5 GPIO 5",
         "plan-doc", BLD + ":666-668, :759; " + HAR + ":88"),
        ("software lane action", "damps on any open input; motor power off 2 s after a hot "
         "cutoff 1", "committed-code", SF + ":116, :372-373, :652-679"),
        ("C7", "same 100 C part, either may open first; owner decision", "plan-doc",
         BLD + ":680-683"),
        ("dump offsets", "DUMP_START 6.0 V, DUMP_STOP 2.0 V", "committed-code", PB + ":78-81"),
        ("pack dump band", "52.4-56.4 V", "author-check", PB + ":76-81 (50.4 + 2.0, + 6.0)"),
        ("bench dump band", "50.0-54.0 V", "author-check", PB + ":76-81 (48.0 + 2.0, + 6.0)"),
        ("LRS-600-48 lowest trip", "55.2 V (trip 55.2-64.8 V, latches)", "docstring",
         PB + ":82-83"),
        ("dump-band hazards", "tethered pack clamp starts above 55.2 V; bench clamp on a "
         "50.4 V pack would not end", "plan-doc", BLD + ":998-1003"),
    ],
    "flags": [
        "Chain order follows docs/build.md:949 and harness.md:76 (50 A fuse ahead of the "
        "XT90-S key).",
        "The two sources are drawn as alternative plugs into the fuse lead's one XT90 input "
        "(build.md:976-977): the tether keeps the 50 A fuse and the XT90-S key in circuit.",
        "Height %.2f in against the 2.79 in design height." % H,
    ],
}


# ---------------------------------------------------------------------------
# Symbols (single-line, ink, 0.75 pt)
# ---------------------------------------------------------------------------
def y_(v):
    """Schematic row -> canvas y."""
    return v + DY


def wire(ax, pts, color=c.INK, z=3):
    return c.line(ax, [p[0] for p in pts], [p[1] for p in pts], color=color, lw=LW_W, z=z)


def arrow(ax, pts, color=c.INK, both=False):
    c.arrow(ax, pts, color=color, lw=LW_W, head_pt=3.2, both=both)


def terminal(ax, x, y, r=0.016):
    ax.add_patch(Circle((x, y), r, facecolor=c.PAPER, edgecolor=c.INK, linewidth=LW_W, zorder=5))


def dot(ax, x, y, r=0.019):
    ax.add_patch(Circle((x, y), r, facecolor=c.INK, edgecolor="none", zorder=5))


def fuse(ax, x, y, vertical=False, L=0.17, h=0.06):
    """IEC fuse: a rectangle with the conductor running through it lengthwise."""
    if vertical:
        c.rect(ax, x - h / 2, y - L / 2, h, L, fc=c.PAPER, ec=c.INK, lw=LW_W, z=4)
        wire(ax, [(x, y - L / 2), (x, y + L / 2)], z=4.1)
    else:
        c.rect(ax, x - L / 2, y - h / 2, L, h, fc=c.PAPER, ec=c.INK, lw=LW_W, z=4)
        wire(ax, [(x - L / 2, y), (x + L / 2, y)], z=4.1)


def contact(ax, x, y, vertical=False, make=False, L=0.14, d=0.045):
    """Contact in a wire through (x, y), drawn at rest: break (NC) closed, make (NO) open.

    Local frame: u along the wire, v across it (up when horizontal, right when vertical).
    """
    def P(u, v):
        return (x + v, y - u) if vertical else (x + u, y + v)

    if vertical:
        c.rect(ax, x - 0.012, y - L / 2, 0.024, L, fc=c.PAPER, ec="none", lw=0, z=3.5)
    else:
        c.rect(ax, x - L / 2, y - 0.012, L, 0.024, fc=c.PAPER, ec="none", lw=0, z=3.5)
    a = P(-L / 2, 0.0)
    if make:
        b = P(L / 2 + 0.008, d * 1.2)
    else:
        s0, s1 = P(L / 2, 0.0), P(L / 2, d)
        wire(ax, [s0, s1], z=4)
        ext = 0.022
        b = P(L / 2 + ext, d * (L + ext) / L)
    wire(ax, [a, b], z=4)


def loop_key(ax, x0, x1, y, r=0.016, rise=0.065):
    """XT90-S loop key: two socket pins bridged by the removable loop."""
    terminal(ax, x0, y, r)
    terminal(ax, x1, y, r)
    wire(ax, [(x0, y + r), (x0, y + rise), (x1, y + rise), (x1, y + r)], z=4)


def block(ax, x, y, w, h, lines, pitch=0.115):
    """Square-cornered part block with centred lines; raises if a line does not fit."""
    c.rect(ax, x, y, w, h, fc=c.PAPER, ec=c.INK, lw=LW_W, z=2)
    n = len(lines)
    b0 = y + h / 2.0 - CAP / 2.0 + (n - 1) * pitch / 2.0
    for k, (s, opt) in enumerate(lines):
        if c.text_width(ax, s, weight=opt.get("weight", "normal")) > w - 0.06:
            raise c.P06FigureError("fig01: %r does not fit its %.2f in block" % (s, w))
        c.txt(ax, x + w / 2.0, b0 - k * pitch, s, ha="center", **opt)


def fits(ax, s, room, **kw):
    if c.text_width(ax, s, **kw) > room:
        raise c.P06FigureError("fig01: %r is wider than %.2f in" % (s, room))


# ---------------------------------------------------------------------------
# Zones
# ---------------------------------------------------------------------------
def sources(ax):
    block(ax, 0.06, y_(2.02), 0.96, 0.40, [("12S LiPo pack", BOLD), ("2 \u00d7 6S, 5,000 mA\u00b7h", {}),
                                          ("50.4 V full", {})])
    block(ax, 0.06, y_(1.08), 0.96, 0.40, [("LRS-600-48", BOLD), ("bench supply", {}),
                                          ("48.0 V, 12.5 A", {})])
    # Never both at once (build.md:977): drawn as two alternative plugs, no joining wire.
    c.line(ax, [0.10, 0.10], [y_(1.585), y_(1.935)], color=c.SLATE, lw=1.5)
    for k, s in enumerate(("never both", "at once", "(build.md:977)")):
        c.txt(ax, 0.17, y_(1.85) - k * 0.115, s, color=c.INK if k < 2 else c.SLATEDEEP)

    xs, ys, rs = 1.36, y_(1.80), 0.03          # the fuse lead's XT90 input
    arrow(ax, [(1.02, y_(2.22)), (xs, y_(2.22)), (xs, ys + rs + 0.012)])
    arrow(ax, [(1.02, y_(1.28)), (xs, y_(1.28)), (xs, ys - rs - 0.012)])
    fuse(ax, xs, y_(1.42), vertical=True)      # on the tether, at the supply end
    c.txt(ax, xs + 0.07, y_(1.42), "20 A MINI", va="center")
    ax.add_patch(Circle((xs, ys), rs, facecolor=c.PAPER, edgecolor=c.INK, linewidth=LW_W, zorder=5))
    c.txt(ax, xs - 0.06, ys, "XT90", ha="right", va="center")

    k0, k1 = 1.88, 2.04
    wire(ax, [(xs + rs, ys), (k0 - 0.016, ys)])
    arrow(ax, [(k1 + 0.016, ys), (2.40, ys)])
    fuse(ax, 1.64, ys)
    c.txt(ax, 1.64, ys - 0.135, "50 A fuse", ha="center")
    loop_key(ax, k0, k1, ys)
    c.txt(ax, (k0 + k1) / 2.0, ys + 0.115, "breaks + only", ha="center")
    c.txt(ax, (k0 + k1) / 2.0, ys + 0.23, "XT90-S key", ha="center")
    dot(ax, 2.22, ys)
    return ys


def board(ax, ys):
    bx0, bx1, by0, by1 = 2.40, 3.80, y_(1.10), y_(2.45)
    c.rect(ax, bx0, by0, bx1 - bx0, by1 - by0, fc=c.PAPER, ec=c.INK, lw=LW_W, z=2)
    fits(ax, "RobStride power board", bx1 - bx0 - 0.08, weight="bold")
    c.txt(ax, 3.10, y_(2.02), "RobStride power board", ha="center", weight="bold")
    c.txt(ax, 3.10, y_(1.905), "V1.3", ha="center")
    c.txt(ax, bx0 + 0.05, ys, "BAT in", va="center")
    c.txt(ax, bx1 - 0.06, y_(2.22), "e-stop", ha="right", va="center")
    c.txt(ax, bx1 - 0.06, y_(1.40), "CAN (can4)", ha="right", va="center")
    c.txt(ax, 2.71, by0 + 0.06, "PRE/DIS_R", ha="center")

    # Four actuator branches under one total trip (vermilion bracket).
    xs_br = (2.62, 2.94, 3.26, 3.58)
    for x in xs_br:
        arrow(ax, [(x, by1), (x, by1 + 0.195)])
    yb = by1 + 0.25
    c.line(ax, [xs_br[0], xs_br[0], xs_br[-1], xs_br[-1]], [yb - 0.025, yb, yb, yb - 0.025],
           color=c.VERMILION, lw=LW_W)
    rows = (("4 actuator branches", BOLD),
            ("one total trip: 20 A stand,", {}),
            ("40 A legs or wheels", {}),
            ("(factory 80 A; safety.py:81\u201388)", SD))
    for k, (s, o) in enumerate(rows):
        c.txt(ax, 3.10, yb + 0.11 + (len(rows) - 1 - k) * 0.118, s, ha="center", **o)
    top_text = yb + 0.11 + (len(rows) - 1) * 0.118 + CAP

    # Servo converter teed on the board side of the key.
    ysv = y_(0.80)
    arrow(ax, [(2.22, ys), (2.22, ysv), (1.70, ysv)])
    fuse(ax, 1.95, ysv)
    c.finding(ax, 1.95, ysv + 0.085)
    c.txt(ax, 1.95, ysv - 0.13, "5 A MINI", ha="center")
    block(ax, 0.62, y_(0.62), 1.08, 0.36, [("RSDW60G-12", BOLD), ("isolated 12 V, 5 A", {}),
                                          ("4 STS3215 servos", {})])
    y5 = y_(0.62) - 0.13
    c.finding(ax, 0.11, y5 + 0.028)
    y5_last = c.para(ax, 0.20, y5, C5_NOTE, 2.20)

    # Dump resistor on PRE/DIS_R through its 3 A fuse.
    xl, xr, yr = 2.56, 2.86, y_(0.46)
    wire(ax, [(xl, by0), (xl, yr), (xr, yr), (xr, by0)])
    fuse(ax, xr, y_(0.79), vertical=True)
    c.rect(ax, 2.63, yr - 0.035, 0.16, 0.07, fc=c.PAPER, ec=c.INK, lw=LW_W, z=4)
    c.txt(ax, xr + 0.07, y_(0.79), "3 A MINI", va="center")
    c.txt(ax, xr + 0.07, yr + 0.012, "HS100, 10 \u03a9, 100 W", va="baseline")
    c.txt(ax, xr + 0.07, yr - 0.106, "dump resistor", va="baseline")
    return bx1, top_text, y5_last


def stop_lanes(ax, bx1):
    yh = y_(2.22)
    block(ax, 4.02, y_(1.97), 0.68, 0.50, [("FRM01", BOLD), ("timer relay", {}), ("function 10", {}),
                                          ("T1 = 0.3 s", {})])
    arrow(ax, [(4.02, yh), (bx1, yh)])
    c.txt(ax, (4.02 + bx1) / 2.0, yh + 0.035, "NC", ha="center")
    cols = (5.10, 5.66, 6.18)
    terminal(ax, 6.40, yh)
    c.txt(ax, 6.44, yh - 0.12, "5 V", ha="right")
    arrow(ax, [(6.384, yh), (4.70, yh)])
    contact(ax, cols[0], yh)
    contact(ax, cols[1], yh)
    contact(ax, cols[2], yh, make=True)
    for x, s in zip(cols, ("e-stop NC 2", "cutoff 2", "RC relay")):
        c.txt(ax, x, yh + 0.11, s, ha="center")
    c.finding(ax, cols[1], yh - 0.13)

    yt, yb = y_(1.98), y_(1.56)
    for k, x in enumerate(cols):
        terminal(ax, x, yt)
        arrow(ax, [(x, yt - 0.016), (x, yb)])
        if k < 2:
            contact(ax, x, y_(1.83), vertical=True, L=0.12, d=0.04)
    for x, s, g in zip(cols, ("e-stop NC 1", "cutoff 1", "RC ch 5"), ("GPIO 4", "GPIO 6", "GPIO 5")):
        c.txt(ax, x - 0.06, y_(1.83), s, ha="right", va="center")
        c.txt(ax, x - 0.06, y_(1.665), g, ha="right", va="center", color=c.SLATEDEEP)
    block(ax, 4.86, y_(1.34), 1.58, 0.22, [("IMU bridge (ESP32-C3)", {})])
    block(ax, 4.02, y_(1.26), 0.64, 0.36, [("host PC", BOLD), ("SafeRobot", {})])
    arrow(ax, [(4.86, y_(1.45)), (4.66, y_(1.45))])
    arrow(ax, [(4.02, y_(1.40)), (bx1, y_(1.40))], color=c.COBALT, both=True)
    return yh + 0.11 + CAP


def inset(ax, x0, y0, x1, y1, b):
    """Dump bands against the supply's lowest overvoltage trip."""
    S = 0.235                                         # in per volt

    def X(v):
        return x0 + 0.18 + (v - 48.0) * S

    c.rect(ax, x0, y0, x1 - x0, y1 - y0, fc="none", ec=c.HAIR, lw=c.LW_BOX, z=1)
    xl = x0 + 0.07
    yh = y1 - 0.13
    c.runs(ax, xl, yh, [("Dump bands", BOLD), ("full charge +2.0 V to +6.0 V", SD)], gap=0.06)
    ylab = yh - 0.14
    x55 = X(SUPPLY_LOWEST_TRIP)
    c.txt(ax, x55 - 0.04, ylab, "LRS-600-48 lowest trip, 55.2 V", ha="right")
    bh = 0.11
    yp = ylab - 0.115
    yb = yp - 0.15
    fill = c.blend(c.SLATE, 0.45)
    for (lo, hi), yc, name, left in ((b["pack"], yp, "pack clamp", True),
                                     (b["bench"], yb, "bench clamp", False)):
        c.rect(ax, X(lo), yc - bh / 2.0, X(hi) - X(lo), bh, fc=fill, ec="none", lw=0, z=2)
        if left:
            c.txt(ax, X(lo) + 0.03, yc, name, va="center")
        else:
            c.txt(ax, X(hi) - 0.03, yc, name, ha="right", va="center")
        c.txt(ax, X(lo) - 0.03, yc, "%.1f" % lo, ha="right", va="center", style="italic")
        c.txt(ax, X(hi) + 0.03, yc, "%.1f" % hi, va="center", style="italic")
    ytk = yb - bh / 2.0 - 0.115
    for v in (FULL_CHARGE["bench"], FULL_CHARGE["pack"]):
        c.line(ax, [X(v)] * 2, [ytk + CAP + 0.025, yp + bh / 2.0], color=c.INK, lw=c.LW_LEADER, z=3)
        c.txt(ax, X(v), ytk, "%.1f" % v, ha="center")
    c.txt(ax, X(FULL_CHARGE["pack"]) + 0.15, ytk, "full charge (bench, pack)", color=c.SLATEDEEP)
    c.line(ax, [x55, x55], [yb - bh / 2.0 - 0.005, ylab + CAP], color=c.VERMILION, lw=LW_W,
           ls=(0, (3.0, 1.6)), z=3.5)
    yz = ytk - 0.145
    room = x1 - xl - 0.04
    hz = ("Pack clamp on the tether: starts above the trip",
          "Bench clamp on a full pack: dump would not end")
    for k, s in enumerate(hz):
        fits(ax, s, room)
        c.txt(ax, xl, yz - k * 0.115, s)
    last = yz - 2 * 0.115
    c.runs(ax, xl, last, [("italic:", dict(color=c.SLATEDEEP, style="italic")),
                          ("derived band ends (build.md:998\u20131003)", SD)], gap=0.035)
    if last - 0.03 < y0 + 0.02:
        raise c.P06FigureError("fig01: inset text runs into its frame (%.3f)" % last)


def callout(ax):
    x0, w = 0.06, 2.16
    top = H - 0.06
    xi, wi = x0 + 0.08, w - 0.16
    y0 = top - 0.15
    c.txt(ax, xi, y0, "At the factory 80 A trip:", weight="bold")
    y = c.para(ax, xi, y0 - 0.122, QUOTE, wi)
    y -= 0.13
    c.txt(ax, xi, y, "docs/build.md:728\u2013730; safety.py:87\u201388", color=c.SLATEDEEP)
    bottom = y - 0.08
    c.rect(ax, x0, bottom, w, top - bottom, fc=c.PAPER, ec=c.INK, lw=c.LW_BOX, z=1)
    return bottom


def notes(ax):
    xn = 4.02
    wn = W - 0.06 - xn
    y = c.rich_para(ax, xn, H - 0.13, [("Hardware lane:", BOLD), (HW_NOTE, {})], wn)
    y = c.rich_para(ax, xn, y - 0.155, [("Software lane:", BOLD), (SW_NOTE, {})], wn)
    y -= 0.155
    c.finding(ax, xn + 0.045, y + 0.028)
    return c.para(ax, xn + 0.12, y, C7_NOTE, wn - 0.12)


def main():
    b = self_check()
    fig, ax = c.canvas("wide", H)
    ys = sources(ax)
    bx1, top_branch, y5_last = board(ax, ys)
    lane_top = stop_lanes(ax, bx1)
    inset(ax, 4.02, 0.20, 6.44, y_(1.20), b)
    cb = callout(ax)
    nb = notes(ax)
    c.footer(ax, 0.06, 0.07, "Single-line design diagram from the BOM, wiring documents and "
             "code at 14990fa5; no part has been ordered, wired or energized.")
    margins = {
        "callout bottom over pack block": cb - y_(2.42),
        "notes last baseline over lane labels": nb - 0.03 - lane_top,
        "notes last baseline over the FRM01 block": nb - 0.03 - y_(2.47),
        "C5 note over footer": y5_last - 0.03 - (0.07 + CAP),
        "top of branch text under canvas top": H - top_branch,
    }
    bad = {k: v for k, v in margins.items() if v < 0.05}
    if bad:
        raise c.P06FigureError("fig01: cramped %s" % bad)
    c.save(fig, META["stem"])
    return "fig01 drawn; margins " + ", ".join("%s %.2f" % kv for kv in margins.items())


if __name__ == "__main__":
    c.run_main(lambda: print(main()))
