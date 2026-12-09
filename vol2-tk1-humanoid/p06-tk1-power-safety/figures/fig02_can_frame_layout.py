"""fig02: power-board CAN frames as coded in lowlevel/powerboard.py at commit 14990fa5.

Every field, constant and line anchor is read from the module at 14990fa5 (read-only
`git show`; nothing from the robot repository is imported or executed):

  IDs        POWER_ID 0xAA :31, HOST_ID 0xFD :32, ON/OFF 0xA1/0xA0 :34,
             VOLTS_ORDER "<H" :35 (docstring :36-43), VOLTS_RANGE :44 (docstring :45)
  Type       :131-139; types 4 and 5 are used nowhere else in the module
  Param      :142-149 (0x6004 docstring :143, 0x8003 docstring :148);
             FLOAT_PARAMS :212; OVERCURRENT_RANGE (10.0, 80.0) :242
  FAULTS     :152-168, 15 names
  builders   _frame :181-182 ((kind << 24) | target, data padded to 8 bytes),
             control :185-197 (docstring :192), auto_report :208-209,
             write_param :216-221 ("<H2x" + "<f" or "<I"), read_param :224-225
  replies    param_reply_frame :246-252 (ID 0x0700AAFD), _decode_param_reply
             :255-268 (type 7 :261, echo rejected :262-263, register :264,
             value from byte 4 :266-268; ID bits 8-23 are never read)
  matching   per-register FIFO of in-flight reads :1653-1654;
             "replies carry no sequence ID" :2189-2192
  bursts     _setup_frames :351-362; bench baseline :2241-2266 (frames :2248-2254,
             0x8003 waits for bench confirmation, docstring :2242-2244);
             re-setup _set_up_again frames :2289-2296
  STATUS     parse_status :2327-2340 (type :2328, fault word bytes 5-7 little-endian
             :2332, volts :2334-2335, current from ID bits 8-23 :2336, byte 4
             temperature :2337, bit 22 motor power :2338, bits 0-14 FAULTS :2339;
             ID bits 0-7 are never read)

Panel (c)'s decodes are computed here (author-check) and agree with the module's own
docstring at :45 ("With the wrong VOLTS_ORDER, 48.0 V reads 491.7 V"). The 15-70 V
guard is VOLTS_RANGE (:44) = lowlevel/safety.py:67-68.

The factory 0x8003 discharge default is drawn as unresolved: 58 V in
tests/test_powerboard_clamp.py:259, :270, :299 and docs/build.md:792; 60.0 V in the
code comments :2233-2234 and :2287 and in test V1B (tests :7727, :7742).
"""

import struct

import _p06_common as c

SHA = "14990fa5"
PB = "lowlevel/powerboard.py"
T = "tests/test_powerboard_clamp.py"

W, H = 6.5, 5.02


def Y(t):
    """Distance from the top edge (in) -> canvas y."""
    return H - t


# ---------------------------------------------------------------------------
# Facts from lowlevel/powerboard.py at 14990fa5
# ---------------------------------------------------------------------------
POWER_ID, HOST_ID = 0xAA, 0xFD                       # :31, :32
ON, OFF = 0xA1, 0xA0                                 # :34
TYPES = {1: "CONTROL", 2: "QUERY", 3: "STATUS", 4: "BRANCH_CURRENTS", 5: "VERSION",
         6: "AUTO_REPORT", 7: "READ_PARAM", 8: "WRITE_PARAM"}              # :131-139
HOST_TO_BOARD = (1, 2, 6, 7, 8)                      # built through _frame :181-225
BOARD_TO_HOST = ((3, "STATUS"), (7, "READ_PARAM reply"))   # :2327-2340, :255-268
ENUM_ONLY = (4, 5)                                   # no builder and no parser
PARAMS = (                                           # :142-149, FLOAT_PARAMS :212
    (0x6004, "<I", "RF remote off when 1"),
    (0x6006, "<I", "power ID"),
    (0x8001, "<f", "branch overcurrent trip, 10\u201380 A"),
    (0x8003, "<f", "full-charge voltage*"),
    (0x8004, "<f", "report interval"),
)
VMIN, VMAX = 15.0, 70.0                              # VOLTS_RANGE :44 = safety.py:67-68
RESETUP = ("R 0x8003", "R 0x8001", "W 0x8003", "W 0x8001", "W 0x6004 = 1", "AUTO_REPORT on")
BASELINE_SLOTS = (1, 3, 4, 5)                        # R 0x8001, W 0x8001, W 0x6004 = 1, AUTO_REPORT


def can_id(kind, data2, target):
    """Equation (1) of the paper; _frame :181-182 always uses data2 = 0."""
    return (kind << 24) | (data2 << 8) | target


def decode(volts):
    """True volts -> raw hundredths, wire bytes ("<H", low byte first), both readings."""
    raw = int(round(volts * 100))
    wire = struct.pack("<H", raw)
    low_first = struct.unpack("<H", wire)[0]
    high_first = struct.unpack(">H", wire)[0]
    return raw, wire, low_first / 100.0, high_first, high_first / 100.0


def self_check():
    assert can_id(7, POWER_ID, HOST_ID) == 0x0700AAFD          # param_reply_frame :252
    assert all(can_id(k, 0, POWER_ID) == (k << 24) | 0xAA for k in HOST_TO_BOARD)
    r48 = decode(48.0)
    r386 = decode(38.6)
    assert r48[0] == 4800 and r48[1] == b"\xc0\x12" and r48[3] == 0xC012 == 49170
    assert abs(r48[4] - 491.70) < 1e-9 and not VMIN <= r48[4] <= VMAX          # docstring :45
    assert r386[0] == 3860 and r386[1] == b"\x14\x0f" and r386[3] == 0x140F == 5135
    assert abs(r386[4] - 51.35) < 1e-9 and VMIN <= r386[4] <= VMAX
    return r48, r386


META = {
    "stem": "fig02_can_frame_layout",
    "width": "wide",
    "height_in": H,
    "design_height_in": 3.66,
    "height_note": "three panels with the bursts, the sequence-ID callout and the decode table "
                   "need %.2f in at 7 pt; taller than the 16:9 design height" % H,
    "tex": "sections/03_board_protocol.tex:10-16 (figure*, \\tkwidegraphic; caption :13-14)",
    "sources": [PB, T, "lowlevel/safety.py", "docs/build.md"],
    "provenance": [
        ("POWER_ID, HOST_ID", "0xAA, 0xFD", "committed-code", PB + ":31-32"),
        ("ON, OFF", "0xA1, 0xA0", "committed-code", PB + ":34"),
        ("VOLTS_ORDER", "\"<H\" (low byte first)", "committed-code", PB + ":35-43"),
        ("Type codes", "1 CONTROL, 2 QUERY, 3 STATUS, 4 BRANCH_CURRENTS, 5 VERSION, "
         "6 AUTO_REPORT, 7 READ_PARAM, 8 WRITE_PARAM", "committed-code", PB + ":131-139"),
        ("types 4 and 5", "enum entries only: no builder, no parser", "author-check",
         PB + ":131-139 (grep: no other use)"),
        ("Param registers", "0x6004, 0x6006, 0x8001, 0x8003, 0x8004; floats 0x8001/0x8003/0x8004",
         "committed-code", PB + ":142-149, :212"),
        ("0x6004 meaning", "1 disables the board's RF remote", "docstring", PB + ":143"),
        ("0x8003 meaning", "pack full-charge voltage; dumps above +6 V, stops at +2 V",
         "docstring", PB + ":148"),
        ("0x8001 accepted range", "10.0-80.0 A", "committed-code", PB + ":242"),
        ("FAULTS", "15 names, bits 0-14", "committed-code", PB + ":152-168"),
        ("host request ID", "(type << 24) | 0xAA, payload padded to 8 bytes", "committed-code",
         PB + ":181-182"),
        ("CONTROL bytes", "0 12 V, 1 motor, 2 24 V, 3 restart, 4 clear faults", "committed-code",
         PB + ":185-197"),
        ("CONTROL docstring", "byte 3 restarts, byte 4 clears; which ends a latched stop is "
         "learnt at C1", "docstring", PB + ":192"),
        ("WRITE_PARAM / READ_PARAM payloads", "\"<H2x\" + \"<f\"/\"<I\"; \"<H\"", "committed-code",
         PB + ":216-225"),
        ("reply ID", "0x0700AAFD", "committed-code", PB + ":246-252"),
        ("reply decode", "type 7; echo (low byte 0xAA) rejected; register bytes 0-1; value "
         "from byte 4; ID bits 8-23 unread", "committed-code", PB + ":255-268"),
        ("reply matching", "per-register FIFO of in-flight reads; no sequence ID",
         "committed-code", PB + ":1653-1654, :2189-2192"),
        ("re-setup burst", "R 0x8003, R 0x8001, W 0x8003, W 0x8001, W 0x6004 = 1, AUTO_REPORT",
         "committed-code", PB + ":2289-2296, :351-362"),
        ("bench baseline burst", "R 0x8001, W 0x8001, W 0x6004 = 1, AUTO_REPORT; 0x8003 waits "
         "for bench confirmation", "committed-code", PB + ":2241-2266 (docstring :2242-2244)"),
        ("STATUS layout", "volts bytes 0-1, 2-3 (/100); byte 4 temperature; fault word bytes 5-7 "
         "little-endian, bit 22 motor power; current = ID bits 8-23 / 100; ID bits 0-7 unread",
         "committed-code", PB + ":2327-2340"),
        ("48.00 V read high first", "0xC012 = 49,170 -> 491.70 V, outside 15-70 V", "author-check",
         PB + ":35, :44-45 (docstring gives 491.7 V)"),
        ("38.60 V read high first", "0x140F = 5,135 -> 51.35 V, inside 15-70 V", "author-check",
         PB + ":35, :41-43"),
        ("valid status range", "15.0-70.0 V", "committed-code", "lowlevel/safety.py:67-68"),
        ("C2 byte-order check", "settled from C1's raw log (c0 12 = low byte first)", "plan-doc",
         "docs/build.md:793"),
        ("0x8003 factory default (tests, build doc)", "58 V", "committed-test",
         T + ":259, :270, :299; docs/build.md:792"),
        ("0x8003 factory default (code comments, V1B)", "60.0 V", "docstring",
         PB + ":2233-2234, :2287; " + T + ":7727, :7742"),
    ],
    "flags": [
        "The 0x8003 factory default disagrees between sources (58 V vs 60.0 V); drawn as "
        "unresolved, as the caption says.",
    ],
}

KIND = {
    "host": (c.COBALT, c.blend(c.COBALT, 0.10), c.INK, 0.9),
    "board": (c.AMBER, c.blend(c.AMBER, 0.14), c.INK, 0.9),
    "unread": (c.HAIR, "none", c.SLATEDEEP, 0.8),
    "slot": (c.HAIR, "none", c.SLATEDEEP, 0.6),
}
INSET = 0.005


def cell(ax, x0, x1, top, h, label, kind, style="normal"):
    ec, fc, col, lw = KIND[kind]
    c.rect(ax, x0 + INSET, top - h + INSET, x1 - x0 - 2 * INSET, h - 2 * INSET, fc=fc, ec=ec,
           lw=lw, ls=(0, (2.0, 1.4)) if kind == "slot" else "-")
    if label:
        room = x1 - x0 - 2 * INSET - 0.03
        if c.text_width(ax, label, style=style) > room:
            raise c.P06FigureError("fig02: %r does not fit its %.2f in cell" % (label, room))
        c.txt(ax, (x0 + x1) / 2.0, top - h / 2.0, label, color=col, ha="center", va="center",
              style=style)


def key_box(ax, x, y_base, kind, w=0.12, h=0.085):
    """Small cell-styled swatch centred on a 7 pt line whose baseline is y_base."""
    ec, fc, _col, lw = KIND[kind]
    c.rect(ax, x, y_base - 0.008, w, h, fc=fc, ec=ec, lw=lw)


def head(ax, x, t, letter):
    c.txt(ax, x, Y(t), letter, size=c.FS_LABEL, weight="bold", va="top")


def panel_a(ax):
    AX = 0.06
    RLX0, U = 0.62, 0.0575

    def bx(bit):  # left edge of a bit's cell (bit 28 at the left)
        return RLX0 + (28 - bit) * U

    head(ax, AX, 0.06, "(a)")
    for hi, lo in ((28, 24), (23, 16), (15, 8), (7, 0)):
        c.txt(ax, (bx(hi) + bx(lo) + U) / 2.0, Y(0.285), "%d\u2013%d" % (hi, lo),
              color=c.SLATEDEEP, ha="center")
    top0, RH, PITCH = 0.38, 0.205, 0.255
    for k in range(30):  # one tick per bit on the first row, taller at field edges
        x = RLX0 + k * U
        tall = k in (0, 5, 13, 21, 29)
        c.line(ax, [x, x], [Y(top0), Y(top0) + (0.05 if tall else 0.028)], color=c.SLATE,
               lw=c.LW_LEADER)
    rows = (
        ("request", (((28, 24), "type", "host"), ((23, 8), "0x0000", "host"),
                     ((7, 0), "0xAA", "host"))),
        ("reply", (((28, 24), "7", "board"), ((23, 16), "0x00", "unread"),
                   ((15, 8), "0xAA", "unread"), ((7, 0), "0xFD", "board"))),
        ("STATUS", (((28, 24), "3", "board"), ((23, 8), "current, 0.01 A", "board"),
                    ((7, 0), "0xFD", "unread"))),
    )
    for i, (label, fields) in enumerate(rows):
        top = Y(top0 + i * PITCH)
        c.txt(ax, AX, top - RH / 2.0, label, va="center")
        for (hi, lo), text, kind in fields:
            cell(ax, bx(hi), bx(lo) + U, top, RH, text, kind)

    # Key for the grey fields.
    yk = Y(1.26)
    key_box(ax, AX, yk, "unread")
    c.txt(ax, AX + 0.17, yk, "grey outline: bits that no parser reads")

    # Frame types, coloured by direction.
    LP = 0.12
    t0 = 1.45
    x1, x2 = AX, 1.10
    key_box(ax, x1, Y(t0), "host")
    c.txt(ax, x1 + 0.17, Y(t0), "host \u2192 board", weight="bold")
    for j, n in enumerate(HOST_TO_BOARD):
        c.txt(ax, x1 + 0.17, Y(t0 + (j + 1) * LP), str(n))
        c.txt(ax, x1 + 0.27, Y(t0 + (j + 1) * LP), TYPES[n])
    key_box(ax, x2, Y(t0), "board")
    c.txt(ax, x2 + 0.17, Y(t0), "board \u2192 host", weight="bold")
    for j, (n, name) in enumerate(BOARD_TO_HOST):
        c.txt(ax, x2 + 0.17, Y(t0 + (j + 1) * LP), str(n))
        c.txt(ax, x2 + 0.27, Y(t0 + (j + 1) * LP), name)
    t1 = t0 + 3 * LP + 0.04
    key_box(ax, x2, Y(t1), "unread")
    c.txt(ax, x2 + 0.17, Y(t1), "enum only, no parser", weight="bold")
    for j, n in enumerate(ENUM_ONLY):
        c.txt(ax, x2 + 0.17, Y(t1 + (j + 1) * LP), str(n), color=c.SLATEDEEP)
        c.txt(ax, x2 + 0.27, Y(t1 + (j + 1) * LP), TYPES[n], color=c.SLATEDEEP)

    # Parameter registers.
    t2 = t0 + 6 * LP + 0.10
    c.runs(ax, AX, Y(t2), [("Parameter registers", dict(weight="bold")),
                           ("bytes 0\u20131 in (b)", dict(color=c.SLATEDEEP))], gap=0.06)
    for j, (reg, fmt, what) in enumerate(PARAMS):
        y = Y(t2 + (j + 1) * LP)
        c.txt(ax, AX, y, "0x%04X" % reg)
        c.txt(ax, AX + 0.43, y, fmt, color=c.SLATEDEEP)
        c.txt(ax, AX + 0.62, y, what)
    return t2 + 5 * LP


def panel_b(ax):
    BX0 = 2.58
    CX0, CW = 3.38, 0.38
    XR = CX0 + 8 * CW

    def bx(i):
        return CX0 + i * CW

    head(ax, BX0, 0.06, "(b)")
    c.txt(ax, CX0 - 0.05, Y(0.285), "byte", color=c.SLATEDEEP, ha="right")
    for i in range(8):
        c.txt(ax, bx(i) + CW / 2.0, Y(0.285), str(i), color=c.SLATEDEEP, ha="center")
    top0, RH, PITCH = 0.38, 0.205, 0.255
    rows = (
        ("READ_PARAM", (((0, 1), "register", "host"), ((2, 7), "zero padding", "unread"))),
        ("WRITE_PARAM", (((0, 1), "register", "host"), ((2, 3), "padding", "unread"),
                         ((4, 7), "value, <f or <I by register", "host"))),
        ("reply (type 7)", (((0, 1), "register", "board"), ((2, 3), "padding", "unread"),
                            ((4, 7), "value", "board"))),
        ("CONTROL", (((0, 0), "12 V", "host"), ((1, 1), "motor", "host"), ((2, 2), "24 V", "host"),
                     ((3, 3), "restart", "host"), ((4, 4), "clear", "host"),
                     ((5, 7), "zero padding", "unread"))),
    )
    for i, (label, fields) in enumerate(rows):
        top = Y(top0 + i * PITCH)
        c.txt(ax, BX0, top - RH / 2.0, label, va="center")
        for (a, b), text, kind in fields:
            cell(ax, bx(a), bx(b) + CW, top, RH, text, kind)

    LP = 0.12
    tn = top0 + 3 * PITCH + RH + 0.13
    notes = (
        "reply: an ID ending 0xAA is the host\u2019s own echo and is dropped (:262\u2013263).",
        "CONTROL: 0xA1 on, 0xA0 off (:34). \u201cByte 3 restarts the board, byte 4 clears",
        "its faults. Which of them ends a latched stop is learnt at C1.\u201d (:192)",
    )
    for j, s in enumerate(notes):
        c.txt(ax, BX0, Y(tn + j * LP), s, color=c.SLATEDEEP if j else c.SLATEDEEP)

    # Bursts: blocks sized to their words; the baseline row reuses the slots.
    tb = tn + 2 * LP + 0.16
    c.runs(ax, BX0, Y(tb), [("re-setup burst", dict(weight="bold")),
                            ("6 frames (:2289\u20132296)", dict(color=c.SLATEDEEP))], gap=0.06)
    pad, gap = 0.035, 0.02
    widths = [c.text_width(ax, s) + 2 * pad for s in RESETUP]
    total = sum(widths) + gap * (len(widths) - 1)
    if BX0 + total > W - 0.06:
        raise c.P06FigureError("fig02: burst row is %.2f in wide" % total)
    xs = []
    x = BX0
    for wdt in widths:
        xs.append(x)
        x += wdt + gap
    BH = 0.205
    r1 = Y(tb + 0.05)
    r2 = r1 - BH - 0.05
    for k, s in enumerate(RESETUP):
        cell(ax, xs[k], xs[k] + widths[k], r1, BH, s, "host")
        if k in BASELINE_SLOTS:
            cell(ax, xs[k], xs[k] + widths[k], r2, BH, s, "host")
        else:
            cell(ax, xs[k], xs[k] + widths[k], r2, BH, "", "slot")
    tl = H - (r2 - BH) + 0.12
    c.runs(ax, BX0, Y(tl), [("bench baseline burst", dict(weight="bold")),
                            ("4 frames (:2248\u20132254)", dict(color=c.SLATEDEEP))], gap=0.06)
    c.txt(ax, BX0, Y(tl + LP), "dashed slots: 0x8003 waits until the bench voltage is "
          "confirmed (:2242\u20132244)", color=c.SLATEDEEP)

    # Callout: no sequence ID on any reply.
    tc = tl + LP + 0.09
    bh = 0.30
    c.rect(ax, BX0, Y(tc + bh), XR - BX0, bh, fc=c.PAPER, ec=c.INK, lw=c.LW_BOX)
    c.runs(ax, BX0 + 0.07, Y(tc + 0.125), [("No sequence ID:", dict(weight="bold")),
                                           ("a reply is matched to the oldest outstanding read",
                                            {})], gap=0.05)
    c.txt(ax, BX0 + 0.07, Y(tc + 0.245),
          "of its register (per-register FIFO, :1653\u20131654; :2189\u20132192).")
    return tc + bh


def panel_c(ax, t_top, r48, r386):
    AX = 0.06
    head(ax, AX, t_top, "(c)")
    CX0, CW = 0.62, 0.32

    def bx(i):
        return CX0 + i * CW

    ti = t_top + 0.235
    c.txt(ax, CX0 - 0.05, Y(ti), "byte", color=c.SLATEDEEP, ha="right")
    for i in range(8):
        c.txt(ax, bx(i) + CW / 2.0, Y(ti), str(i), color=c.SLATEDEEP, ha="center")
    RH = 0.205
    top = Y(ti + 0.065)
    c.txt(ax, AX, top - RH / 2.0, "STATUS", va="center")
    for (a, b), text in (((0, 1), "battery V"), ((2, 3), "motor-bus V"), ((4, 4), "temp."),
                         ((5, 7), "fault bits")):
        cell(ax, bx(a), bx(b) + CW, top, RH, text, "board")
    xn = bx(8) + 0.20
    LP = 0.12
    notes = (
        "0\u20131, 2\u20133: volts \u00d7 100, read in VOLTS_ORDER = \"<H\" (:35)",
        "4: temperature;  5\u20137: fault word, little-endian:",
        "bits 0\u201314 are the 15 FAULTS (:152\u2013168), bit 22 is motor power on",
    )
    for j, s in enumerate(notes):
        c.txt(ax, xn, top - RH / 2.0 + (1 - j) * LP, s, color=c.SLATEDEEP, va="center")

    # Decode table.
    cols = (AX, 0.66, 1.50, 2.22, 2.98, 4.62)
    heads = ("true", "raw (0.01 V)", "on the wire", "read low first", "read high first",
             "15\u201370 V guard")
    th = ti + 0.065 + RH + 0.22
    for x, s in zip(cols, heads):
        c.txt(ax, x, Y(th), s, color=c.SLATEDEEP)
    c.line(ax, [AX, W - 0.06], [Y(th + 0.045)] * 2, color=c.INK, lw=c.LW_AXIS)
    RP = 0.205
    for k, (volts, res, ok_word, hue) in enumerate(
            ((48.0, r48, "rejected: fails closed", c.GREEN),
             (38.6, r386, "accepted: silent misread", c.VERMILION))):
        raw, wire, low_v, hi_raw, hi_v = res
        yc = Y(th + 0.045 + (k + 0.5) * RP)
        c.txt(ax, cols[0], yc, "%.2f V" % volts, va="center")
        c.txt(ax, cols[1], yc, "%d = 0x%04X" % (raw, raw), va="center", style="italic")
        for j, byte in enumerate(wire):
            cx = cols[2] + j * 0.25
            cell(ax, cx, cx + 0.25, yc + 0.095, 0.19, "%02x" % byte, "board", style="italic")
        c.txt(ax, cols[3], yc, "%.2f V" % low_v, va="center", style="italic")
        c.txt(ax, cols[4], yc, "0x%04X = %s \u2192 %.2f V" % (hi_raw, format(hi_raw, ","), hi_v),
              va="center", style="italic")
        c.swatch(ax, cols[5], yc, hue)
        c.txt(ax, cols[5] + 0.14, yc, ok_word, va="center")
    tb = th + 0.045 + 2 * RP + 0.02
    c.line(ax, [AX, W - 0.06], [Y(tb)] * 2, color=c.HAIR, lw=c.LW_LEADER)
    c.txt(ax, AX, Y(tb + 0.135),
          "Docstring :45: \u201cWith the wrong VOLTS_ORDER, 48.0 V reads 491.7 V.\u201d  "
          ":43: \u201c38.6 V read as 41 to 69 V, which clears the battery cut latch.\u201d",
          color=c.SLATEDEEP)
    c.txt(ax, AX, Y(tb + 0.255),
          "Bench check C2 settles the byte order from C1\u2019s raw log: c0 12 is low byte first "
          "(docs/build.md:793).", color=c.SLATEDEEP)
    return tb + 0.255


def main():
    r48, r386 = self_check()
    fig, ax = c.canvas("wide", H)
    ta = panel_a(ax)
    tb = panel_b(ax)
    tc = panel_c(ax, max(ta, tb) + 0.16, r48, r386)
    y = c.para(ax, 0.06, Y(tc + 0.17),
               "* Factory 0x8003 default unresolved: 58 V (tests :259, :299; docs/build.md:792) or "
               "60.0 V (comments :2233\u20132234, :2287; test V1B).",
               W - 0.12, color=c.SLATEDEEP, style="italic")
    y = c.para(ax, 0.06, y - 0.12,
               "Coded from the vendor manual; byte order, reply order and bus timing unmeasured "
               "until C1 and C2; no board has been powered.",
               W - 0.12, color=c.SLATEDEEP, style="italic")
    c.save(fig, META["stem"])
    return "fig02 drawn; last baseline %.2f in above the bottom of %.2f" % (y, H)


if __name__ == "__main__":
    c.run_main(lambda: print(main()))
