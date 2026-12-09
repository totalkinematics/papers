"""fig06: latches by protection tier at 14990fa5.

Rows are protection tiers, from software refusal down to the hardware e-stop chain;
columns are the thermal, battery and power, and watchdog and timing paths. Each entry
names a trigger and its action, then what clears it. The monitor's blocking latches L1,
L2 and L4 carry vermilion double borders and the advisory L3 a sky dashed border. Two
leaders tie a software timer to the hardware part it races. The strip lists the stand
checks of SafeRobot.reset() in code order. Everything is read from committed code and
documents at 14990fa5; none of it has run on hardware.

Anchors are in META["provenance"]. The optional live check re-reads them from a robot
checkout named by P06_ROBOT_REPO (read-only `git show`). P06_MEASURE=1 prints every line
width against its limit and the tier heights, then exits without saving.
"""

import math
import os
import re
import subprocess

import _p06_common as c

STEM = "fig06_latch_hierarchy"
W = 6.5
SHA = "14990fa59d98bf824002a00e6d40039211186d16"
SAFETY = "lowlevel/safety.py"
PB = "lowlevel/powerboard.py"
REAL = "lowlevel/real.py"
BUILD = "docs/build.md"
BOM = "docs/bom.md"
TXF = "tests/test_neon_2026_12_hardware_power.py"
REP = "council-r22-tk1-power-bom-docs-%s.md"
RA, RB, RC = REP % "opus", REP % "carbon", REP % "neon"
TEX = "sections/08_latch_hierarchy.tex"

# Type and spacing, in inches (Inter at 7 pt unless noted).
LH = 0.112                        # line pitch
CAP = 0.0707                      # cap height at 7 pt
CAP8 = 0.0808                     # cap height at 8 pt
DESC = 0.02                       # room kept under a last baseline
PAD_T, PAD_B = 0.045, 0.05        # advisory (single dashed) box
PAD_TD, PAD_BD = 0.05, 0.055      # blocking latch (double) box
PAD_X = 0.065                     # text inset from a column edge, boxed or not
ENTRY_GAP = 0.04
TIER_PAD_T = TIER_PAD_B = 0.03
RUN_GAP = 0.035
TRI_W, TRI_SLOT = 0.07, 0.10
LEAD_GAP = 0.03
MARGIN = 0.05
SKY_LS, SKY_LW = (0, (2.5, 1.5)), 0.8
LW_OUTLINE = 0.6

COLS = {"lab": (0.06, 0.78), "th": (0.86, 2.42), "ba": (2.56, 4.80), "wd": (4.93, 6.44)}
SPANS = ("lab", "th", "ba", "wd")
X_TXT = {k: x0 + (0.0 if k == "lab" else PAD_X) for k, (x0, _x1) in COLS.items()}
G1, G2 = 2.49, 4.865              # gutters the two race leaders run down
X_L, X_R = 0.06, 6.44
LABEL_W = COLS["lab"][1] - COLS["lab"][0]
HEAD_DY, RULE_DY = 0.16, 0.20
HEADERS = (("lab", "Tier"), ("th", "Thermal"), ("ba", "Battery and power"),
           ("wd", "Watchdog and timing"))

# Hardware e-stop chain
JOG_DY, CHIP_DY = 0.095, 0.165
CHIP_PAD_X, CHIP_PAD_V = 0.05, 0.042
CHIP_H = CAP + 2 * CHIP_PAD_V
CHIP_GAP_MIN = 0.16
NOTE_DY = 0.055
NOTE_R_X, NOTE_R_W = 4.62, 1.82
CHIPS = ("board 5 V", "e-stop NC 2", "cutoff 2, 100 \u00b0C", "RC relay COM\u2013NO",
         "FRM01, 0.3 s", "board e-stop")
RACE_CHIP, STOP_CHIP = 2, 4
NOTE_L = [[("f", "owner decision (C7): cutoffs 1 and 2 are one ST-22 100 \u00b0C part (\u00b15 \u00b0C);")],
          [("t", "if cutoff 2 opens first, power is cut 0.3 s later with no damping")]]
NOTE_R = [[("t", "software expects power off in 0.6 s;")],
          [("t", "the relay cuts after about 0.3 s")]]

# Stand-check strip (SafeRobot.reset() order); keys locate each check in the source.
STRIP_DY, STRIP_PITCH, STRIP_MAX_ROWS, STRIP_PAD_B = 0.145, 0.165, 3, 0.055
STRIP_X0 = X_TXT["th"]
TOK_GAP, NUM_GAP, OUT_PAD = 0.105, 0.03, 0.035
STRIP = (
    (1, "telemetry read failed", False, (844,)),
    (2, "IMU bridge silent", False, (846,)),
    (3, "dump resistor hot", False, (848,)),
    (4, "battery cut latched", False, (850,)),
    (5, "wiring_fault", False, (852, 580)),
    (6, "volts not finite", False, (852, 582)),
    (7, "setup_error", True, (852, 584)),
    (8, "outside 15\u201370 V", False, (852, 587)),
    (9, "below 43.2 V", False, (852, 588)),
    (10, "key_cycle_owed", True, (852, 594)),
    (11, "no battery report 3.0 s", False, (858,)),
    (12, "motor power off", False, (863,)),
    (13, "CAN bus fault", False, (876,)),
    (14, "0x7028 must read 100 ms", False, (925,)),
    (15, "joint, IMU or battery fault", False, (927,)),
)
STRIP_LABEL = [[("h", "Stand checks")], [("n", "in code order")], [("i", "(author-check)")]]

# Key and footer
KEY_DY, KEY_PITCH = 0.115, 0.15
KEY_SW, KEY_SH, KEY_SW_GAP, KEY_ITEM_GAP = 0.18, 0.09, 0.05, 0.15
# The advisory border needs no key entry: its tier label reads "Advisory, never blocks".
# The first key that fits on one row is drawn.
KEY_ALTS = (
    (("double", "blocking latch"), ("outline", "stand check a latch sets"),
     ("tri", "open finding or owner decision"), ("leader", "software timer racing hardware"),
     ("italic", "author's reading")),
    (("double", "blocking latch"), ("outline", "check a latch sets"),
     ("tri", "open finding or owner decision"), ("leader", "timer racing hardware"),
     ("italic", "author's reading")),
    (("double", "blocking latch"), ("outline", "check a latch sets"),
     ("tri", "finding or owner decision"), ("leader", "timer racing hardware"),
     ("italic", "author's reading")),
)
KEY = KEY_ALTS[0]
FOOT_GAP, FOOT_BL = 0.155, 0.08
FOOTER = ("Behavior as designed in code and documents at 14990fa5; none of it has run on "
          "hardware.")
CAPTION_IN, TEXTHEIGHT_IN = 2.47, 8.3                # tk_series.sty estimates
FLAG_HEIGHT = ("Height {H:.2f} in, set by the content, against the 3.66 in design height. With "
               "the caption (about 2.47 in with its skip) the float needs about {T:.2f} in: more "
               "than the 0.85 top fraction (about 7.05 in), so figure*[t] cannot place it, but it "
               "fits a float page (text height about 8.3 in); use [p] or [tp].")


# ---------------------------------------------------------------------------
# Content. Runs: h 8 pt bold ink, b bold ink, t ink, n slatedeep, i italic slatedeep,
# f finding triangle + ink id. An entry lists alternatives; the first that fits is drawn.
# ---------------------------------------------------------------------------
def P(*lines):
    return dict(kind="plain", alts=[list(lines)])


def PA(*alts):
    return dict(kind="plain", alts=[list(a) for a in alts])


def LATCH(name, *lines):
    return dict(kind="latch", name=name, alts=[list(lines)])


def ADV(name, *lines):
    return dict(kind="adv", name=name, alts=[list(lines)])


TIERS = [
    dict(key="adv", label=[[("h", "Advisory")], [("n", "never blocks")]], cells={
        "ba": [ADV("L3", [("b", "L3"), ("t", "pre-write read-back lost \u2192 readback_lost")],
                   [("n", "clears: daemon restart"), ("f", "O1 [T,F]")])]}),
    dict(key="ref", label=[[("h", "Refusal")], [("n", "software")], [("n", "no stand;")],
                           [("n", "L1, L2, L4")], [("n", "also no walk,")],
                           [("n", "set_velocity,")], [("n", "set_arms")]], cells={
        "th": [P([("t", "dump resistor hot \u2192 stand")], [("t", "and wake refused")],
                 [("n", "clears: cutoff 1 closes")])],
        "ba": [P([("t", "pack < 43.2 V \u2192 stand refused")],
                 [("n", "clears: a reading \u2265 43.2 V")]),
               LATCH("L1", [("b", "L1"), ("t", "bench confirm fails"), ("f", "O3")],
                     [("t", "\u2192 50.4 V clamp, setup_error"), ("f", "O2")],
                     [("n", "clears: board silent > 3.0 s")]),
               LATCH("L2", [("b", "L2"), ("t", "read-back differs"), ("f", "O1 [T,F]")],
                     [("t", "\u2192 key_cycle_owed")],
                     [("n", "clears: power-key-cycled; restart"), ("f", "O5")]),
               LATCH("L4", [("b", "L4"), ("t", "L2 persist fails \u2192 sticky setup_error")],
                     [("n", "clears:"), ("i", "daemon restart")])],
        "wd": [P([("n", "see stand checks 2, 11 and 14")])]}),
    dict(key="damp", label=[[("h", "Damp")], [("n", "software")]], cells={
        "th": [P([("t", "winding > 110 \u00b0C \u2192 damp")],
                 [("n", "clears: stand at \u2264 110 \u00b0C")]),
               P([("t", "cutoff 1 open 50 ms \u2192 damp")],
                 [("n", "clears: cutoff 1 closes; stand")])],
        "ba": [P([("t", "pack < 40.8 V \u2192 damp")],
                 [("n", "clears:"), ("i", "stand at \u2265 43.2 V")]),
               P([("n", "L1, L2 and L4 also damp a running robot")])],
        "wd": [PA([[("t", "no command, feedback or IMU")],
                   [("t", "for 50 ms, gyro stale 3 \u00d7 5 ms,")],
                   [("t", "no battery report 3.0 s \u2192 damp")],
                   [("n", "clears: fresh data; stand")]],
                  [[("t", "no command, feedback or IMU")],
                   [("t", "for 50 ms; gyro stale 3 \u00d7 5 ms;")],
                   [("t", "no battery report for 3.0 s")],
                   [("t", "\u2192 damp")],
                   [("n", "clears: fresh data; stand")]])]}),
    dict(key="cut", label=[[("h", "Cut")], [("n", "software")]], cells={
        "th": [PA([[("t", "cutoff 1 open 2.0 s \u2192 power off")],
                   [("n", "clears: cutoff 1 closes; power-clear; stand")]],
                  [[("t", "cutoff 1 open 2.0 s \u2192 power off")],
                   [("n", "clears: cutoff 1 closes;")],
                   [("n", "power-clear; stand")]])],
        "ba": [P([("t", "60 s after a reading < 40.8 V \u2192 power off")],
                 [("n", "clears: a reading \u2265 43.2 V; power-clear")])],
        "wd": [P([("t", "stop pressed but power on")], [("t", "after 0.6 s \u2192 wiring_fault")],
                 [("n", "clears: daemon restart")])]}),
    dict(key="board", label=[[("h", "Board")], [("n", "firmware")]], cells={
        "th": [P([("t", "FAULTS bits 1\u20132: power-chip")], [("t", "or board overtemperature")],
                 [("n", "board action:"), ("i", "not documented")],
                 [("i", "the host only decodes them")])],
        "ba": [P([("t", "branch total > 20 or 40 A \u2192 all four off")],
                 [("n", "clears: power reapplied")]),
               P([("t", "bus > clamp + 6 V \u2192 dump into 10 \u03a9")],
                 [("n", "stops: below clamp + 2 V")]),
               PA([[("t", "board cutoff at 20 V;"), ("n", "clears:"), ("i", "not documented")]],
                  [[("t", "board's own cutoff at 20 V")], [("n", "clears:"), ("i", "not documented")]])],
        "wd": [P([("i", "none documented")])]}),
    dict(key="device", label=[[("h", "Device")], [("n", "self-protection")]], cells={
        "th": [P([("t", "actuator's own fault at")], [("t", "135\u2013145 \u00b0C")],
                 [("n", "clears:"), ("i", "not documented")])],
        "ba": [P([("t", "LRS-600-48 latches off at 55.2\u201364.8 V")],
                 [("n", "clears:"), ("i", "not documented")]),
               PA([[("t", "short \u2192 fuse opens (50, 20, 5, 3 A)")],
                   [("n", "clears: fuse replaced"), ("f", "owner decision (C5)")],
                   [("t", "5 A fuse: 1 kA vs 1.1\u20131.9 kA (strict xfail)")]],
                  [[("t", "short \u2192 fuse opens (50, 20, 5, 3 A)")],
                   [("n", "clears: fuse replaced"), ("f", "owner decision (C5)")],
                   [("t", "5 A fuse breaks 1 kA; a short draws 1.1\u20131.9 kA")],
                   [("n", "(strict xfail)")]])],
        "wd": [P([("t", "no frame for 100 ms \u2192 actuator")], [("t", "drops to reset (0x7028)")],
                 [("n", "clears: re-enabled on stand")])]}),
]
CHAIN_LABEL = [[("h", "Hardware")], [("n", "e-stop chain")]]
SHAPES = []                        # (kind, name) of every drawn latch, advisory box and token


# ---------------------------------------------------------------------------
# Text runs
# ---------------------------------------------------------------------------
_WCACHE = {}


def tw(ax, s, size=c.FS_SMALL, weight="normal", style="normal"):
    key = (s, size, weight, style)
    if key not in _WCACHE:
        _WCACHE[key] = c.text_width(ax, s, size=size, weight=weight, style=style)
    return _WCACHE[key]


def _run_style(kind):
    """(size, colour, weight, style) of a run kind."""
    if kind == "h":
        return c.FS_LABEL, c.INK, "bold", "normal"
    if kind == "b":
        return c.FS_SMALL, c.INK, "bold", "normal"
    if kind in ("t", "f"):
        return c.FS_SMALL, c.INK, "normal", "normal"
    if kind == "n":
        return c.FS_SMALL, c.SLATEDEEP, "normal", "normal"
    if kind == "i":
        return c.FS_SMALL, c.SLATEDEEP, "normal", "italic"
    raise c.P06FigureError("fig06: unknown run kind %r" % kind)


def run_width(ax, kind, s):
    size, _col, weight, style = _run_style(kind)
    w = tw(ax, s, size, weight, style)
    return w + TRI_SLOT if kind == "f" else w


def line_width(ax, parts):
    return sum(run_width(ax, k, s) for k, s in parts) + RUN_GAP * (len(parts) - 1)


def draw_line(ax, x, y, parts):
    xx = x
    for kind, s in parts:
        size, col, weight, style = _run_style(kind)
        if kind == "f":
            c.finding(ax, xx + TRI_W / 2.0, y + CAP / 2.0)
            c.txt(ax, xx + TRI_SLOT, y, s, size=size, color=col, weight=weight, style=style)
        else:
            c.txt(ax, xx, y, s, size=size, color=col, weight=weight, style=style)
        xx += run_width(ax, kind, s) + RUN_GAP
    return xx - RUN_GAP


def flat(parts):
    return " ".join(s for _k, s in parts)


# ---------------------------------------------------------------------------
# Measurement and layout
# ---------------------------------------------------------------------------
def limit_for(col, kind):
    x0, x1 = COLS[col]
    return (x1 - x0) - (PAD_X if kind == "plain" else 2 * PAD_X)


def resolve(ax):
    """Pick, for every entry, the first alternative whose lines all fit."""
    for t in TIERS:
        for col, entries in t["cells"].items():
            lim = None
            for e in entries:
                lim = limit_for(col, e["kind"])
                for k, alt in enumerate(e["alts"]):
                    if all(line_width(ax, parts) <= lim + 1e-9 for parts in alt):
                        e["lines"], e["alt"] = alt, k
                        break
                else:
                    e["lines"], e["alt"] = e["alts"][-1], len(e["alts"]) - 1


def entry_h(e):
    n = len(e["lines"])
    if e["kind"] == "plain":
        return CAP + (n - 1) * LH + DESC
    if e["kind"] == "latch":
        return PAD_TD + CAP + (n - 1) * LH + PAD_BD
    return PAD_T + CAP + (n - 1) * LH + PAD_B


def first_off(e):
    return {"plain": CAP, "latch": PAD_TD + CAP, "adv": PAD_T + CAP}[e["kind"]]


def layout(H, n_strip, n_key):
    L = dict(H=H, head_bl=H - HEAD_DY, head_rule=H - RULE_DY)
    top = L["head_rule"]
    tiers = []
    for t in TIERS:
        tl = dict(key=t["key"], top=top, cells={})
        firsts, bottoms = [], []
        for col, entries in t["cells"].items():
            y = top - TIER_PAD_T
            if entries[0]["kind"] == "plain":
                y -= CAP8 - CAP           # 7 pt cap tops sit level with the 8 pt label's
            placed = []
            for k, e in enumerate(entries):
                if k:
                    y -= ENTRY_GAP
                h = entry_h(e)
                placed.append(dict(e=e, y1=y, y0=y - h, bl0=y - first_off(e)))
                y -= h
            firsts.append(placed[0]["bl0"])
            bottoms.append(y)
            tl["cells"][col] = placed
        tl["label_bl"] = max(firsts)
        lab_bottom = tl["label_bl"] - (len(t["label"]) - 1) * LH - DESC
        tl["bottom"] = min(bottoms + [lab_bottom]) - TIER_PAD_B
        tiers.append(tl)
        top = tl["bottom"]
    L["tiers"] = tiers
    ch = dict(top=top, jog=top - JOG_DY, chip_top=top - CHIP_DY)
    ch["chip_bot"] = ch["chip_top"] - CHIP_H
    ch["chip_bl"] = ch["chip_bot"] + CHIP_PAD_V
    ch["note_bl"] = ch["chip_bot"] - NOTE_DY - CAP
    ch["bottom"] = ch["note_bl"] - (len(NOTE_L) - 1) * LH - DESC - TIER_PAD_B
    L["chain"] = ch
    st = dict(top=ch["bottom"])
    st["rows"] = [st["top"] - STRIP_DY - k * STRIP_PITCH for k in range(n_strip)]
    st["bottom"] = st["rows"][-1] - STRIP_PAD_B
    L["strip"] = st
    L["key_rows"] = [st["bottom"] - KEY_DY - k * KEY_PITCH for k in range(n_key)]
    L["foot_bl"] = L["key_rows"][-1] - FOOT_GAP
    return L


def chip_layout(ax):
    ws = [tw(ax, s) + 2 * CHIP_PAD_X for s in CHIPS]
    x0 = COLS["th"][0]
    gap = (X_R - x0 - sum(ws)) / (len(ws) - 1)
    out = []
    for w in ws:
        out.append((x0, x0 + w))
        x0 += w + gap
    return out, gap


def strip_flow(ax):
    rows, x = [[]], STRIP_X0
    for n, s, outl, _key in STRIP:
        nw = tw(ax, str(n), weight="bold")
        w = nw + NUM_GAP + tw(ax, s)
        if rows[-1] and x + w + (OUT_PAD if outl else 0.0) > X_R + 1e-9:
            rows.append([])
            x = STRIP_X0
        rows[-1].append(dict(n=n, s=s, outl=outl, x=x, nw=nw, w=w))
        x += w + TOK_GAP
    return rows


def _key_offset(ax, kind):
    if kind == "tri":
        return TRI_SLOT
    if kind == "italic":
        return tw(ax, "italic:", style="italic") + RUN_GAP
    return KEY_SW + KEY_SW_GAP


def _key_rows(ax, items):
    rows, x = [[]], X_L
    for kind, s in items:
        off = _key_offset(ax, kind)
        w = off + tw(ax, s)
        if rows[-1] and x + w > X_R + 1e-9:
            rows.append([])
            x = X_L
        rows[-1].append(dict(kind=kind, s=s, x=x, off=off, w=w))
        x += w + KEY_ITEM_GAP
    return rows


def key_flow(ax):
    """Rows of the first key alternative that fits on one row (else the last one's rows)."""
    global KEY
    for alt in KEY_ALTS:
        rows = _key_rows(ax, alt)
        if len(rows) == 1:
            break
    KEY = alt
    return rows


def width_report(ax):
    """(what, width, limit) for every line that has a limit."""
    rep = []
    for t in TIERS:
        for k, parts in enumerate(t["label"]):
            rep.append(("%s label %d" % (t["key"], k), line_width(ax, parts), LABEL_W))
        for col, entries in t["cells"].items():
            for e in entries:
                lim = limit_for(col, e["kind"])
                for parts in e["lines"]:
                    rep.append(("%s/%s %s" % (t["key"], col, flat(parts)), line_width(ax, parts),
                                lim))
    for lines, what in ((CHAIN_LABEL, "chain label"),):
        for parts in lines:
            rep.append(("%s %s" % (what, flat(parts)), line_width(ax, parts), LABEL_W))
    for parts in STRIP_LABEL:            # no rule to its right: it may run to the first token
        rep.append(("strip label %s" % flat(parts), line_width(ax, parts),
                    STRIP_X0 - X_L - TOK_GAP))
    left_lim = NOTE_R_X - 0.10 - X_TXT["th"]
    for k, parts in enumerate(NOTE_L):
        rep.append(("left note %d" % k, line_width(ax, parts), left_lim - (TRI_SLOT if k else 0.0)))
    for k, parts in enumerate(NOTE_R):
        rep.append(("right note %d" % k, line_width(ax, parts), NOTE_R_W))
    for col, s in HEADERS:
        x0, x1 = COLS[col]
        rep.append(("header " + s, tw(ax, s, c.FS_LABEL, "bold"), x1 - X_TXT[col]))
    rep.append(("footer", tw(ax, FOOTER, style="italic"), X_R - X_L))
    return rep


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def span_rule(ax, y, color, lw, z=1.5):
    for s in SPANS:
        x0, x1 = COLS[s]
        c.line(ax, [x0, x1], [y, y], color=color, lw=lw, z=z)


def draw_headers(ax, L):
    for col, s in HEADERS:
        c.txt(ax, X_TXT[col], L["head_bl"], s, size=c.FS_LABEL, weight="bold")
    span_rule(ax, L["head_rule"], c.SLATE, c.LW_AXIS)


def draw_label(ax, lines, bl):
    for k, parts in enumerate(lines):
        draw_line(ax, X_TXT["lab"], bl - k * LH, parts)


def draw_tiers(ax, L):
    boxes = []
    for t, tl in zip(TIERS, L["tiers"]):
        draw_label(ax, t["label"], tl["label_bl"])
        for col, placed in tl["cells"].items():
            x0, x1 = COLS[col]
            for p in placed:
                e = p["e"]
                if e["kind"] == "latch":
                    c.double_rect(ax, x0, p["y0"], x1 - x0, p["y1"] - p["y0"], ec=c.VERMILION,
                                  lw=c.LW_BOX)
                    SHAPES.append(("latch", e["name"]))
                    boxes.append((e["name"], x0, p["y0"], x1, p["y1"]))
                elif e["kind"] == "adv":
                    c.rect(ax, x0, p["y0"], x1 - x0, p["y1"] - p["y0"], ec=c.SKY, lw=SKY_LW,
                           ls=SKY_LS)
                    SHAPES.append(("adv", e["name"]))
                    boxes.append((e["name"], x0, p["y0"], x1, p["y1"]))
                for k, parts in enumerate(e["lines"]):
                    draw_line(ax, X_TXT[col], p["bl0"] - k * LH, parts)
        span_rule(ax, tl["bottom"], c.HAIR, c.LW_BOX)
    return boxes


def draw_chain(ax, L, chips):
    ch = L["chain"]
    for (x0, x1), s in zip(chips, CHIPS):
        c.rect(ax, x0, ch["chip_bot"], x1 - x0, CHIP_H, ec=c.INK, lw=c.LW_BOX)
        c.txt(ax, x0 + CHIP_PAD_X, ch["chip_bl"], s)
    ym = ch["chip_bot"] + CHIP_H / 2.0
    arrows = []
    for (_a0, a1), (b0, _b1) in zip(chips[:-1], chips[1:]):
        c.arrow(ax, [(a1, ym), (b0, ym)], color=c.INK, lw=c.LW_AXIS)
        arrows.append(((a1, ym), (b0, ym)))
    draw_label(ax, CHAIN_LABEL, ch["chip_bl"])
    for k, parts in enumerate(NOTE_L):
        draw_line(ax, X_TXT["th"] + (TRI_SLOT if k else 0.0), ch["note_bl"] - k * LH, parts)
    for k, parts in enumerate(NOTE_R):
        draw_line(ax, NOTE_R_X, ch["note_bl"] - k * LH, parts)
    c.line(ax, [X_L, X_R], [ch["bottom"]] * 2, color=c.SLATE, lw=c.LW_AXIS, z=1.5)
    return arrows


def leader_paths(ax, L, chips):
    tiers = {tl["key"]: tl for tl in L["tiers"]}
    cut = tiers["cut"]
    th = cut["cells"]["th"][0]
    y_th = th["bl0"] + CAP / 2.0
    x_th = X_TXT["th"] + line_width(ax, th["e"]["lines"][0]) + LEAD_GAP
    wd = cut["cells"]["wd"][0]
    y_wd = wd["bl0"] - LH + CAP / 2.0
    ch = L["chain"]
    cx_race = sum(chips[RACE_CHIP]) / 2.0
    cx_stop = sum(chips[STOP_CHIP]) / 2.0
    return [
        ("race", [(x_th, y_th), (G1, y_th), (G1, ch["jog"]), (cx_race, ch["jog"]),
                  (cx_race, ch["chip_top"])], RACE_CHIP),
        ("stop", [(X_TXT["wd"] - LEAD_GAP, y_wd), (G2, y_wd), (G2, ch["jog"]),
                  (cx_stop, ch["jog"]), (cx_stop, ch["chip_top"])], STOP_CHIP),
    ]


def draw_leaders(ax, paths):
    for _name, pts, _chip in paths:
        c.line(ax, [p[0] for p in pts], [p[1] for p in pts], color=c.SLATEDEEP, lw=c.LW_LEADER,
               z=3)


def draw_strip(ax, L, rows):
    st = L["strip"]
    draw_label(ax, STRIP_LABEL, st["rows"][0])
    c.line(ax, [X_L, X_R], [st["bottom"]] * 2, color=c.HAIR, lw=c.LW_BOX, z=1.5)   # strip | key
    for r, row in enumerate(rows):
        bl = st["rows"][r]
        for t in row:
            c.txt(ax, t["x"], bl, str(t["n"]), weight="bold")
            c.txt(ax, t["x"] + t["nw"] + NUM_GAP, bl, t["s"])
            if t["outl"]:
                c.rect(ax, t["x"] - OUT_PAD, bl - OUT_PAD, t["w"] + 2 * OUT_PAD,
                       CAP + 2 * OUT_PAD, ec=c.VERMILION, lw=LW_OUTLINE)
                SHAPES.append(("token", t["n"]))


def draw_key(ax, L, rows):
    for r, row in enumerate(rows):
        bl = L["key_rows"][r]
        sy = bl + CAP / 2.0 - KEY_SH / 2.0
        for it in row:
            x, kind = it["x"], it["kind"]
            if kind == "double":
                c.double_rect(ax, x, sy, KEY_SW, KEY_SH, ec=c.VERMILION, lw=c.LW_BOX)
            elif kind == "adv":
                c.rect(ax, x, sy, KEY_SW, KEY_SH, ec=c.SKY, lw=SKY_LW, ls=SKY_LS)
            elif kind == "outline":
                c.rect(ax, x, sy, KEY_SW, KEY_SH, ec=c.VERMILION, lw=LW_OUTLINE)
            elif kind == "tri":
                c.finding(ax, x + TRI_W / 2.0, bl + CAP / 2.0)
            elif kind == "leader":
                c.line(ax, [x, x + KEY_SW], [bl + CAP / 2.0] * 2, color=c.SLATEDEEP,
                       lw=c.LW_LEADER)
            elif kind == "italic":
                c.txt(ax, x, bl, "italic:", color=c.SLATEDEEP, style="italic")
            c.txt(ax, x + it["off"], bl, it["s"])


# ---------------------------------------------------------------------------
# Checks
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


def rule_segments(L):
    segs = []
    ys = [L["head_rule"]] + [tl["bottom"] for tl in L["tiers"]]
    for y in ys:
        for s in SPANS:
            x0, x1 = COLS[s]
            segs.append(((x0, y), (x1, y)))
    segs.append(((X_L, L["chain"]["bottom"]), (X_R, L["chain"]["bottom"])))
    return segs


def leader_problems(L, paths, arrows, boxes, chips):
    probs = []
    rules = rule_segments(L)
    ch = L["chain"]
    chip_boxes = [("chip %d" % (k + 1), x0, ch["chip_bot"], x1, ch["chip_top"])
                  for k, (x0, x1) in enumerate(chips)]
    shrink = 0.01
    segs = []
    for name, pts, chip in paths:
        for a, b in zip(pts[:-1], pts[1:]):
            if abs(a[0] - b[0]) > 1e-9 and abs(a[1] - b[1]) > 1e-9:
                probs.append("fig06: %s leader segment %s-%s is not orthogonal" % (name, a, b))
            if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.02:
                probs.append("fig06: %s leader has a stub %s-%s" % (name, a, b))
            segs.append((name, a, b))
            for p, q in rules + arrows:
                if _ortho_inter(a, b, p, q):
                    probs.append("fig06: %s leader meets a rule or arrow at %s-%s" % (name, p, q))
            for bname, x0, y0, x1, y1 in boxes + chip_boxes:
                if c._seg_hits_box(a[0], a[1], b[0], b[1], x0 + shrink, y0 + shrink,
                                   x1 - shrink, y1 - shrink):
                    probs.append("fig06: %s leader crosses the inside of %s" % (name, bname))
        ex, ey = pts[-1]
        x0, x1 = chips[chip]
        if abs(ey - ch["chip_top"]) > 1e-9 or not x0 + 0.02 < ex < x1 - 0.02:
            probs.append("fig06: %s leader does not end on the top of chip %d" % (name, chip + 1))
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            if segs[i][0] != segs[j][0] and _ortho_inter(segs[i][1], segs[i][2], segs[j][1],
                                                         segs[j][2]):
                probs.append("fig06: the %s and %s leaders meet" % (segs[i][0], segs[j][0]))
    return probs


def shape_problems(ax):
    probs = []
    kinds = [k for k, _n in SHAPES]
    want = {"latch": 3, "adv": 1, "token": 2}
    for k, n in want.items():
        if kinds.count(k) != n:
            probs.append("fig06: %d %s shapes drawn, %d expected" % (kinds.count(k), k, n))
    if sorted(n for k, n in SHAPES if k == "latch") != ["L1", "L2", "L4"]:
        probs.append("fig06: the double borders are not exactly L1, L2 and L4")
    if [n for k, n in SHAPES if k == "token"] != [7, 10]:
        probs.append("fig06: the outlined stand checks are not 7 and 10")
    verm = c.to_hex(c.VERMILION) if hasattr(c, "to_hex") else None
    n_verm = 0
    for p in ax.patches:
        ec = p.get_edgecolor()
        if p.get_linewidth() > 0 and ec[3] > 0 and verm is not None:
            if c.to_hex(ec[:3]).upper() == verm.upper():
                n_verm += 1
    if verm is not None and n_verm != 11:
        probs.append("fig06: %d vermilion-edged patches, 11 expected (3 x 2 latch strokes, "
                     "2 tokens, 3 key strokes)" % n_verm)
    return probs


def strip_problems():
    keys = [k for _n, _s, _o, k in STRIP]
    probs = []
    if [n for n, _s, _o, _k in STRIP] != list(range(1, 16)):
        probs.append("fig06: the strip is not numbered 1-15")
    if any(not a < b for a, b in zip(keys[:-1], keys[1:])):
        probs.append("fig06: the stand-check anchors are not in source order")
    if [k[1] for k in keys if len(k) == 2] != sorted(k[1] for k in keys if len(k) == 2):
        probs.append("fig06: the blocked() checks are not in source order")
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
            probs.append("fig06: %s is %.3f in from the canvas edge" % (what, m))

    for t in c._drawn_texts(fig):
        check("text %r" % t.get_text(), t.get_window_extent(r))
    for p in ax.patches:
        check("patch at %s" % (p.get_window_extent(r).bounds,), p.get_window_extent(r))
    for ln in ax.lines:
        check("line", ln.get_window_extent(r))
    return probs


NUM_RE = re.compile(r"(?<![\w.\-])(0x[0-9A-Fa-f]+|\d+(?:\.\d+)?)(?![\w.])")


def printed_strings():
    out = []
    for t in TIERS:
        for parts in t["label"]:
            out.extend(s for k, s in parts)
        for entries in t["cells"].values():
            for e in entries:
                for parts in e["lines"]:
                    out.extend(s for k, s in parts if k != "f")
    for lines in (CHAIN_LABEL, STRIP_LABEL, NOTE_L, NOTE_R):
        for parts in lines:
            out.extend(s for k, s in parts if k != "f")
    out.extend(CHIPS)
    out.extend(s for _n, s, _o, _k in STRIP)
    out.extend(s for _k, s in KEY)
    out.extend(s for _c, s in HEADERS)
    out.append(FOOTER)
    return out


def all_printed():
    """Every printed string, finding ids and strip numerals included."""
    out = printed_strings()
    for t in TIERS:
        for entries in t["cells"].values():
            for e in entries:
                for parts in e["lines"]:
                    out.extend(s for k, s in parts if k == "f")
    for parts in NOTE_L:
        out.extend(s for k, s in parts if k == "f")
    out.extend(str(n) for n, _s, _o, _k in STRIP)
    return out


def self_check():
    """Each printed number needs a provenance row; the caption's names must print."""
    nums = set()
    for s in printed_strings():
        nums.update(NUM_RE.findall(s))
    vals = " | ".join("%s %s" % (q, v) for q, v, _l, _a in META["provenance"])
    missing = sorted(n for n in nums if not re.search(r"(?<![\w.])%s(?![\w])" % re.escape(n),
                                                       vals))
    if missing:
        raise c.P06FigureError("fig06: printed numbers without provenance rows: %s" % missing)
    text = " ".join(all_printed())
    for must in ("readback_lost", "key_cycle_owed", "setup_error", "wiring_fault", "0x7028",
                 "ST-22", "FRM01", "strict xfail", "owner decision (C5)", "owner decision (C7)",
                 "O1 [T,F]", "O2", "O3", "O5", "not documented", "0.6 s",
                 "0.3 s", "2.0 s", "100 \u00b0C", "14990fa5"):
        if must not in text:
            raise c.P06FigureError("fig06: the figure does not print %r" % must)
    for bad in ("Opus", "Carbon", "Neon", "Fable", "coverage", "validated", "proven",
                "guaranteed", "safe", "measured", "built", "prototype", "deployed"):
        if re.search(r"\b%s" % bad, text, flags=re.I):
            raise c.P06FigureError("fig06: banned word %r in the figure text" % bad)
    return len(nums)


def verify_against_tex():
    path = os.path.normpath(os.path.join(c.HERE, "..", TEX))
    if not os.path.isfile(path):
        return "section 08 not reachable; frozen text used"
    with open(path, encoding="utf-8") as fh:
        tex = fh.read()
    want = ("Six protection tiers", "\\tkqty{100}{\\celsius}", "ST-22", "\\tkqty{0.6}{\\second}",
            "wiring\\_fault", "FRM01", "C5", "14990fa5",
            "\\tkqty{2.0}{\\second}", "\\tkqty{0.3}{\\second}")
    absent = [w for w in want if w not in tex]
    if absent:
        raise c.P06FigureError("fig06: section 08 no longer contains %s" % absent)
    return "caption and section 08 carry all %d checked strings" % len(want)


# (path, first line, last line, text that must appear in those lines, joined)
LIVE = (
    (SAFETY, 28, 28, "command_timeout: float = 0.050"),
    (SAFETY, 30, 30, "actuator_watchdog: float = 0.100"),
    (SAFETY, 31, 33, "0x7028"),
    (SAFETY, 40, 40, "feedback_timeout: float = 0.050"),
    (SAFETY, 41, 41, "imu_timeout"),
    (SAFETY, 47, 47, "temperature_trip: float = 110.0"),
    (SAFETY, 48, 48, "135 to 145"),
    (SAFETY, 63, 63, "battery_trip: float = 40.8"),
    (SAFETY, 65, 65, "battery_low: float = 43.2"),
    (SAFETY, 67, 67, "battery_min: float = 15.0"),
    (SAFETY, 68, 68, "battery_max: float = 70.0"),
    (SAFETY, 71, 71, "battery_timeout: float = 3.0"),
    (SAFETY, 81, 81, "stand: float = 20.0"),
    (SAFETY, 82, 82, "legs: float = 40.0"),
    (SAFETY, 83, 90, "latches all four branches off until power is reapplied"),
    (SAFETY, 91, 91, "battery_cut_after: float = 60.0"),
    (SAFETY, 92, 96, "own cutoff is 20 V"),
    (SAFETY, 100, 100, "stop_cut_timeout: float = 0.6"),
    (SAFETY, 101, 102, "about 0.3 s"),
    (SAFETY, 107, 107, "bridge_gyro_stale_periods: int = 3"),
    (SAFETY, 111, 111, "resistor_hot_packets: int = 10"),
    (SAFETY, 116, 116, "resistor_cut_after: float = 2.0"),
    (SAFETY, 299, 300, "Latched until the daemon restarts"),
    (SAFETY, 380, 380, "battery.volts < limits.battery_trip"),
    (SAFETY, 398, 398, "state.temperature > limits.temperature_trip"),
    (SAFETY, 579, 580, "wiring_fault"),
    (SAFETY, 581, 582, "not a number"),
    (SAFETY, 583, 584, "setup_error"),
    (SAFETY, 585, 587, "_battery_out_of_range"),
    (SAFETY, 588, 588, "battery_low"),
    (SAFETY, 593, 594, "key_cycle_owed"),
    (SAFETY, 773, 776, "board_fault = setup_error or owed"),
    (SAFETY, 843, 844, "TELEMETRY_FAILED"),
    (SAFETY, 845, 846, "BRIDGE_SILENT"),
    (SAFETY, 847, 848, "RESISTOR_HOT"),
    (SAFETY, 849, 850, "battery_cut"),
    (SAFETY, 852, 852, "self.supervisor.blocked("),
    (SAFETY, 858, 858, "battery_missing"),
    (SAFETY, 863, 875, "latched the stop"),
    (SAFETY, 876, 878, "CAN bus"),
    (SAFETY, 879, 925, "0x7028"),
    (SAFETY, 927, 927, "self.supervisor.reset("),
    (PB, 76, 76, "PowerSource.PACK: 50.4"),
    (PB, 78, 78, "DUMP_START = 6.0"),
    (PB, 79, 79, "DUMP_STOP = 2.0"),
    (PB, 82, 82, "55.2"),
    (PB, 83, 83, "64.8"),
    (BUILD, 680, 683, "plus or minus 5 C"),
    (BUILD, 683, 683, "C7"),
    (BUILD, 686, 688, "T1 = 0.3 s"),
    (BOM, 60, 60, "ST-22 100 C"),
)


def verify_live():
    """Optional: re-read every anchor from a robot checkout named by P06_ROBOT_REPO."""
    repo = os.environ.get("P06_ROBOT_REPO")
    if not repo:
        return "anchors frozen (set P06_ROBOT_REPO to re-read them at %s)" % SHA[:8]
    cache, bad = {}, []
    for path, lo, hi, want in LIVE:
        if path not in cache:
            cache[path] = subprocess.run(
                ["git", "--no-optional-locks", "-C", repo, "show", "%s:%s" % (SHA, path)],
                capture_output=True, text=True, check=True).stdout.splitlines()
        got = " ".join(" ".join(ln.split()) for ln in cache[path][lo - 1:hi])
        if want not in got:
            bad.append("%s:%d-%d lacks %r" % (path, lo, hi, want))
    if bad:
        raise c.P06FigureError("fig06: anchors moved at %s:\n  %s" % (SHA[:8], "\n  ".join(bad)))
    return "all %d anchors re-read at %s" % (len(LIVE), SHA[:8])


META = {
    "stem": STEM,
    "width": "wide",
    "height_in": None,             # set by main() from the content
    "design_height_in": 3.66,
    "height_note": "taller than the 3.66 in design height: six tiers in three columns, the "
                   "e-stop chain, the 15-check strip and the key need the room at 7 pt with no "
                   "overlaps",
    "tex": TEX + ":12-18 (figure*, \\tkwidegraphic; caption :15-16)",
    "sources": [SAFETY + "@14990fa5", PB + "@14990fa5", REAL + "@14990fa5",
                "lowlevel/control.py@14990fa5", "lowlevel/daemon.py@14990fa5",
                BUILD + "@14990fa5", BOM + "@14990fa5", TXF + "@14990fa5", TEX, RA, RB, RC],
    "provenance": [
        # advisory
        ("L3 readback_lost", "pre-write read-back lost; advisory, never blocks", "committed-code",
         PB + ":1692-1718"),
        ("L3 clears", "daemon restart (restart tk1-daemon)", "plan-doc", BUILD + ":1037-1043"),
        ("[T,F] queue-loss finding (R22-A-1, R22-B-1, R22-C-1)", "open, all three seats",
         "reviewer-probe", RA + ":55; " + RB + ":26; " + RC + ":27"),
        # refusal
        ("dump resistor hot", "RESISTOR_HOT refuses stand and wake until cutoff 1 closes",
         "committed-code", SAFETY + ":847-848"),
        ("battery_low", "43.2 V: a pack below it refuses stand (blocked() via reset())",
         "committed-code", SAFETY + ":65, :588-592, :531-550"),
        ("battery_low clears", "a reading at or above 43.2 V", "committed-code",
         SAFETY + ":588-592"),
        ("L1 bench refusal", "bench confirm fails -> 50.4 V clamp (pack full charge) and "
         "setup_error", "committed-code", PB + ":1826-1838, :76"),
        ("R22-A-2", "open", "reviewer-probe", RA + ":121-129"),
        ("R22-B-2 / R22-C-2", "open", "reviewer-probe", RB + ":76; " + RC + ":67"),
        ("L1 clears", "board silent for more than 3.0 s", "committed-code",
         PB + ":1887-1895; " + REAL + ":237-241"),
        ("L2 key_cycle_owed", "a read-back reply differs from the written target",
         "committed-code", PB + ":2193-2207"),
        ("L2 clears", "sysid.bench power-key-cycled, then the next daemon start",
         "committed-code", PB + ":1192-1309, :1649"),
        ("R22-A-4", "open", "reviewer-probe", RA + ":156"),
        ("L4 sticky setup_error", "the Monitor's persist of L2 raised OSError", "committed-code",
         PB + ":2157-2169, :1682, :1769-1772"),
        ("L4 clears", "daemon restart (no reset in code)", "author-check",
         PB + ":1682, :1769-1772"),
        ("board_block() refusals (L1, L2, L4)", "stand, walk, set_velocity, set_arms",
         "committed-code", SAFETY + ":819-833; lowlevel/control.py:493, :524; "
         "lowlevel/daemon.py:594, :620"),
        ("watchdog-path stand checks", "checks 2, 11 and 14 (IMU bridge, battery report, "
         "0x7028)", "author-check", SAFETY + ":845-846, :858-860, :879-925"),
        # damp
        ("temperature_trip", "110 C; a winding above it damps", "committed-code",
         SAFETY + ":47, :398"),
        ("winding trip clears", "stand at or below 110 C (the trip is a strict >)",
         "committed-code", SAFETY + ":398, :531-550"),
        ("cutoff 1 open", "10 packets = 50 ms at 200 per s, then damp", "committed-code",
         SAFETY + ":111-115, :769-770; " + BUILD + ":671-672"),
        ("cutoff 1 damp clears", "cutoff 1 closes; stand", "committed-code",
         SAFETY + ":847-848, :531-550"),
        ("battery_trip", "40.8 V; a pack below it damps", "committed-code",
         SAFETY + ":63, :380"),
        ("battery damp clears", "stand at or above 43.2 V", "author-check",
         SAFETY + ":531-550, :588-592"),
        ("L1, L2 and L4 damp a running robot", "board_fault = setup_error or owed",
         "committed-code", SAFETY + ":773-776"),
        ("command, feedback and IMU timeouts", "0.050 s = 50 ms each", "committed-code",
         SAFETY + ":28, :40-41, :385, :389, :407"),
        ("bridge_gyro_stale_periods", "3 periods of 5 ms; the bridge then goes silent and the "
         "IMU timeout damps", "committed-code", SAFETY + ":107-110"),
        ("battery_timeout", "3.0 s without a battery report damps", "committed-code",
         SAFETY + ":71, :374-376"),
        ("data faults clear", "fresh data; stand", "committed-code", SAFETY + ":531-550"),
        # cut
        ("resistor_cut_after", "2.0 s with cutoff 1 open, then power off", "committed-code",
         SAFETY + ":116-120, :650-675; " + BUILD + ":673-674"),
        ("resistor cut clears", "cutoff 1 closes; power-clear; stand", "plan-doc",
         BUILD + ":673-674"),
        ("battery_cut_after", "60 s after the first fresh reading below 40.8 V", "committed-code",
         SAFETY + ":91-96, :606-648"),
        ("battery cut clears", "a fresh reading at or above 43.2 V; power-clear",
         "committed-code", SAFETY + ":606-626, :849-850"),
        ("stop_cut_timeout", "0.6 s: stop pressed and power still on latches wiring_fault",
         "committed-code", SAFETY + ":100-102, :688-707"),
        ("wiring_fault clears", "daemon restart", "committed-code",
         SAFETY + ":299-300, :704-705"),
        # board firmware
        ("FAULTS bits 1 and 2", "power-chip overtemperature (bit 1), board overtemperature "
         "(bit 2)", "committed-code", PB + ":152-168"),
        ("FAULTS on the host", "decoded only; the board's own action is not documented",
         "author-check", PB + ":2339, :2345"),
        ("branch_overcurrent_stand / branch_overcurrent_legs", "20 A / 40 A, a total over all "
         "four branches; all four latch off until power is reapplied", "docstring",
         SAFETY + ":81-90"),
        ("DUMP_START / DUMP_STOP", "dump above clamp + 6 V (6.0); stop below clamp + 2 V (2.0)",
         "committed-code", PB + ":78-81"),
        ("dump resistor", "HS100 10 ohm", "plan-doc", BOM + ":57"),
        ("board's own cutoff", "20 V; its clear is not documented", "docstring",
         SAFETY + ":92-96"),
        # device self-protection
        ("actuator's own fault", "135 to 145 C; its clear is not documented", "docstring",
         SAFETY + ":48"),
        ("LRS-600-48 overvoltage trip", "55.2 to 64.8 V, latches; its clear is not documented",
         "docstring", PB + ":82-83"),
        ("fuses", "50 A pack Class T; 50 A MAXI and 20 A MINI (tether); 5 A servo-feed MINI; "
         "3 A dump", "plan-doc", BOM + ":147, :55, :148, :52"),
        ("5 A servo-feed fuse", "breaks 1 kA; a short past it draws 1.1 to 1.9 kA "
         "(strict xfail)", "committed-test", TXF + ":71-80; " + BOM + ":148"),
        ("owner decision (C5)", "the strict xfail on the 5 A fuse's interrupt rating",
         "committed-test", TXF + ":71-80"),
        ("actuator_watchdog", "0.100 s = 100 ms at 0x7028; the actuator drops to reset; "
         "re-enabled on stand", "committed-code", SAFETY + ":30-33, :879-925"),
        # hardware e-stop chain
        ("e-stop chain", "board 5 V -> e-stop NC 2 -> cutoff 2 (100 C) -> RC relay COM-NO -> "
         "FRM01 (T1 = 0.3 s) -> board e-stop terminal", "plan-doc",
         BUILD + ":675-678; " + BOM + ":54, :58, :60, :61"),
        ("cutoffs 1 and 2", "one SEKI ST-22 100 C part, plus or minus 5 C", "plan-doc",
         BUILD + ":680-683; " + BOM + ":60"),
        ("owner decision (C7)", "if cutoff 2 opens first, power is cut 0.3 s later with no "
         "damping", "plan-doc", BUILD + ":680-683"),
        ("FRM01 off-delay relay", "function 10, T1 = 0.3 s", "plan-doc",
         BUILD + ":686-688; " + BOM + ":61"),
        ("stop cut timing", "software expects power off within 0.6 s; the relay cuts after "
         "about 0.3 s", "committed-code", SAFETY + ":100-102"),
        # stand-check strip
        ("stand-check order (1 to 15)", "SafeRobot.reset() checks in source order; 5 to 10 are "
         "Supervisor.blocked() called at :852", "author-check", SAFETY + ":835-927, :570-595"),
        ("check 1", "telemetry read failed (TELEMETRY_FAILED)", "committed-code",
         SAFETY + ":843-844"),
        ("check 2", "IMU bridge silent (BRIDGE_SILENT)", "committed-code", SAFETY + ":845-846"),
        ("check 3", "dump resistor hot (RESISTOR_HOT)", "committed-code", SAFETY + ":847-848"),
        ("check 4", "battery cut latched", "committed-code", SAFETY + ":849-850"),
        ("check 5", "wiring_fault", "committed-code", SAFETY + ":579-580"),
        ("check 6", "volts not finite (not math.isfinite(battery.volts))", "committed-code",
         SAFETY + ":581-582"),
        ("check 7", "setup_error (L1, L4)", "committed-code", SAFETY + ":583-584"),
        ("check 8", "battery outside 15 to 70 V", "committed-code",
         SAFETY + ":67-68, :585-587"),
        ("check 9", "below 43.2 V (battery_low)", "committed-code", SAFETY + ":588-592"),
        ("check 10", "key_cycle_owed (L2)", "committed-code", SAFETY + ":593-594"),
        ("check 11", "no battery report within 3.0 s (battery_missing)", "committed-code",
         SAFETY + ":858-860"),
        ("check 12", "motor power off (the power board latched the stop)", "committed-code",
         SAFETY + ":861-875"),
        ("check 13", "CAN bus fault", "committed-code", SAFETY + ":876-878"),
        ("check 14", "0x7028 must read 100 ms", "committed-code", SAFETY + ":879-925"),
        ("check 15", "joint, IMU or battery fault (Supervisor.reset())", "committed-code",
         SAFETY + ":927, :531-550"),
        ("footer", "designed behavior at 14990fa5; none of it has run on hardware",
         "author-check", TEX + ":17"),
    ],
    "flags": [
        FLAG_HEIGHT,
        "Trip values are set in ink, and all labels meet the 7 pt house minimum.",
        "Open issues use Table 5 identifiers (O1-O5) and owner decisions (C5, C7).",
        "The advisory row (L3) is drawn above the six tiers and is not counted as one.",
        "The strip follows SafeRobot.reset() in source order (lowlevel/safety.py:835-927).",
    ],
}


def main():
    del SHAPES[:]
    note_tex = verify_against_tex()
    note_live = verify_live()
    m_fig, m_ax = c.canvas("wide", 5.0)
    resolve(m_ax)
    rep = width_report(m_ax)
    chips, chip_gap = chip_layout(m_ax)
    srows = strip_flow(m_ax)
    krows = key_flow(m_ax)
    lw0 = line_width(m_ax, TIERS[3]["cells"]["th"][0]["lines"][0])
    c.plt.close(m_fig)

    L0 = layout(0.0, len(srows), len(krows))
    H = math.ceil((FOOT_BL - L0["foot_bl"]) * 100.0 - 1e-6) / 100.0
    META["height_in"] = H
    META["flags"][0] = FLAG_HEIGHT.format(H=H, T=H + CAPTION_IN)
    fit = ["fig06: %s is %.3f in (limit %.3f)" % (w, v, lim) for w, v, lim in rep
           if v > lim + 1e-9]
    if chip_gap < CHIP_GAP_MIN:
        fit.append("fig06: chain arrows are %.3f in (minimum %.2f)" % (chip_gap, CHIP_GAP_MIN))
    if len(srows) > STRIP_MAX_ROWS:
        fit.append("fig06: the strip needs %d rows" % len(srows))
    if X_TXT["th"] + lw0 + LEAD_GAP > G1 - 0.03:
        fit.append("fig06: the race leader has no room after the cut row's first line")
    fit += strip_problems()

    if os.environ.get("P06_MEASURE"):
        for w, v, lim in rep:
            print("%s %6.3f / %6.3f  %s" % ("!!" if v > lim + 1e-9 else "  ", v, lim, w))
        prev = L0["head_rule"]
        for tl in L0["tiers"]:
            print("tier %-7s %.3f in" % (tl["key"], prev - tl["bottom"]))
            prev = tl["bottom"]
        ch, st = L0["chain"], L0["strip"]
        print("chain %.3f, strip %.3f (%d rows), key %d rows, chip gap %.3f" % (
            ch["top"] - ch["bottom"], st["top"] - st["bottom"], len(srows), len(krows), chip_gap))
        print("alts:", [(t["key"], col, e.get("alt")) for t in TIERS
                        for col, es in t["cells"].items() for e in es if len(e["alts"]) > 1])
        print("key rows:", [[it["s"] for it in row] for row in krows])
        print("strip rows:", [[t["n"] for t in row] for row in srows])
        print("H = %.2f in" % H)
        print("\n".join(fit) or "no fit problems")
        return "fig06: measured only"

    if fit:
        raise c.P06FigureError("\n".join(fit))
    if H + CAPTION_IN > TEXTHEIGHT_IN:
        raise c.P06FigureError("fig06: %.2f in plus the caption no longer fits a page" % H)
    n_nums = self_check()
    L = layout(H, len(srows), len(krows))
    fig, ax = c.canvas("wide", H)
    draw_headers(ax, L)
    boxes = draw_tiers(ax, L)
    arrows = draw_chain(ax, L, chips)
    paths = leader_paths(ax, L, chips)
    draw_leaders(ax, paths)
    draw_strip(ax, L, srows)
    draw_key(ax, L, krows)
    c.footer(ax, X_L, L["foot_bl"], FOOTER)
    extra = (leader_problems(L, paths, arrows, boxes, chips) + shape_problems(ax)
             + margin_problems(fig, ax))
    c.save(fig, STEM, geometry=True, extra_problems=extra)
    return ("fig06: H %.2f in, %d tiers + chain, %d strip rows, %d key rows, %d printed numbers "
            "with provenance; %s; %s" % (H, len(TIERS) - 1, len(srows), len(krows), n_nums,
                                          note_tex, note_live))


if __name__ == "__main__":
    c.run_main(lambda: print(main()))
