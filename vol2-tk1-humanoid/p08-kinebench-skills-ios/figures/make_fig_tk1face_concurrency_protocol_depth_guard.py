"""Figure: TK1Face concurrency ownership, wire protocol and the R21 depth guard (T2 schematic).

Panel (a) draws who owns what in ios/TK1Face at the reviewed KineBench commit
a48b3d02 (R20): the `line-server` queue, one serial `.userInitiated` queue per
connection, the main actor and the two NSLocks of Sensors. Arrows are the hops
the code makes. Dash-dot amber chips are what the R21 commit 96587d73 (review
pending) changes.

Panel (b) draws the wire protocol between skills/phone.py and the app: one JSON
line each way on TCP 8766, the seven refusal reasons both sides share, and the
checks the robot side applies to every reply.

Panel (c) draws the checks a request line passes at R21, in order, and the R20
route that went straight to the recursive parse, with the stack overflow the two
new screens prevent (T2 code comment and test, T3 reviewers) and the cases the
R21 test asserts.

Every number and identifier is read through data/p08_constants.json, which
extract_p08_constants.py pins to source lines of both commits. The app has never
been built for or run on an iPhone: the R21 test compiles the sources with macOS
swiftc and talks to them over loopback. Nothing here is a measurement.
"""

from __future__ import annotations

import re

import _p08_common as C

C.setup_style()

STEM = "fig_tk1face_concurrency_protocol_depth_guard"
COMMITS = C.load_json("p08_constants.json")["commits"]
KB20, KB21 = COMMITS["kb_r20"]["sha"], COMMITS["kb_r21"]["sha"]
R21_STATE = "reviewed (R21)"            # committed 96587d73 (council R21 scores 9, 8, 8)
PRINTED = []                            # (text, source) for the provenance record
TEX = "sections/03_methodology.tex"


def rec(text, source):
    PRINTED.append({"text": text, "source": source})


def src(*keys):
    return "; ".join(C.const_src(k) for k in keys)


def n(v):
    """Pinned number as printed (U+2212 minus)."""
    return C.fmt_num(v).replace("-", "\u2212")


def kib(expr):
    a, b = (int(t) for t in expr.split("*"))
    assert b == 1024, expr
    return a


def same(key):
    """A value pinned at R20 that is identical at R21; returns it."""
    v = C.const(key)
    assert C.const(key + ".r21") == v, (key, v, C.const(key + ".r21"))
    return v


def decl(key, *must):
    s = same("ios.decl." + key)
    for m in must:
        assert m in s, (key, m, s)
    return src("ios.decl." + key, "ios.decl." + key + ".r21")


# ---------------------------------------------------------------- pinned constants
assert C.const("ios.LineServer.unchanged") is True          # LineServer.swift is the same file at R21
MAXC = C.const("ios.LineServer.maxConnections")
KA = tuple(C.const("ios.LineServer.keepalive" + k) for k in ("Idle", "Interval", "Count"))
IDLE = C.const("ios.LineServer.idleTimeout")
assert (MAXC, KA, IDLE) == (4, (10, 5, 3), 60)
_send = re.fullmatch(r"sendTimeout \?\? \(idleTimeout > 0 \? min\(idleTimeout, (\d+)\) : (\d+)\)",
                     C.const("ios.LineServer.sendTimeout_rule"))
SEND = int(_send.group(1))
assert SEND == int(_send.group(2)) == 10 and SEND <= IDLE
assert C.const("ios.LineServer.evict_when_full") == "if clients.count >= Self.maxConnections && !evictStaleIdle()"
assert C.const("ios.LineServer.finalMessage") == ".finalMessage"
assert C.const("ios.LineServer.oversize_drop") == "self.drop(connection)"
LINE_KIB = kib(C.const("ios.Lines.requestMax"))
assert LINE_KIB == kib(C.const("ios.Lines.r21.requestMax")) == 64
assert C.const("ios.queue.server") == "line-server" and C.const("ios.queue.connection") == "line-server.connection"
QOS = C.const("ios.queue.connection_qos")
assert QOS == ".userInitiated"
SV, SC = same("ios.project.SWIFT_VERSION"), same("ios.project.SWIFT_STRICT_CONCURRENCY")
assert (SV, SC) == ("5", "complete")

OPS = C.const("ios.ops")
assert OPS == C.const("ios.ops.r21") == ["face", "photo", "depth", "pose", "status"]
assert C.const("ios.interrupted_gate") == C.const("ios.interrupted_gate.r21") == ["photo", "depth", "pose"]
HOPS = C.const("ios.main_hops")
assert HOPS == C.const("ios.main_hops.r21") == {"sync": ["face", "battery"], "async": ["connected"]}
PORT = C.const("ios.RobotLink.port")
assert PORT == C.const("kb.phone.PORT") == 8766

REASONS = C.const("kb.phone.REASONS")
_sites = C.const_entry("ios.reasons_mirror")["line"]
assert C.const("ios.reasons_mirror") is True and len(REASONS) == len(set(REASONS)) == 7
assert set(REASONS) == set(_sites[KB20[:8]]) == set(_sites[KB21[:8]])
assert C.const("ios.unknown_op") == C.const("ios.unknown_op.r21") == "unknown op \\(op)"
assert C.const("kb.phone.reason_check").endswith('reason != f"unknown op {op}")')
assert C.const("ios.Wire.precheck") == "JSONSerialization.isValidJSONObject(object)"
assert C.const("ios.Wire.nonfinite") in REASONS and C.const("ios.Wire.encode_fail") in REASONS
NOT_OBJECT = C.const("ios.harness.refused")
assert NOT_OBJECT == "the request is not a JSON object" and NOT_OBJECT in REASONS
assert C.const("ios.not_object").startswith(
    "guard let request = try? JSONSerialization.jsonObject(with: line) as? [String: Any]")
assert C.const("ios.not_object.r21") == "guard let request = Lines.parseRequest(line) else"

assert C.const("kb.phone.request_line") == 'json.dumps({"op": op, "id": request_id, **params}) + "\\n"'
assert C.const("kb.phone.strict_id") == "if type(reply_id) is not int or reply_id != request_id"
_reply = re.fullmatch(r"(\d+) << 20", C.const("kb.phone.REPLY_MAX"))
REPLY_MIB = int(_reply.group(1))
assert REPLY_MIB == 16 and C.const("kb.phone.reply_cap") == "if len(self._buffer) > REPLY_MAX"
TIMEOUT, PHOTO_T = C.const("kb.phone.timeout"), C.const("kb.phone.PHOTO_TIMEOUT")
assert (TIMEOUT, PHOTO_T) == (0.5, 2.0)
assert C.const("kb.phone.whole_deadline") == "The timeout is for the whole reply"
assert C.const("kb.phone.b64_validate") == "validate=True"
assert C.const("kb.phone.jpeg_header") == "if image.size != (intrinsics.width, intrinsics.height)"
PIX_W, PIX_H = (int(t) for t in C.const("kb.phone.PHOTO_MAX_PIXELS").split("*"))
assert (PIX_W, PIX_H) == (3840, 2880) and C.const("kb.phone.size_check") == "if width * height > PHOTO_MAX_PIXELS"
AGE, SKEW = C.const("kb.phone.FRAME_MAX_AGE"), C.const("kb.phone.FRAME_SKEW")
assert (AGE, SKEW) == (C.const("ios.SensorsState.frameMaxAge"), C.const("ios.SensorsState.frameSkew")) == (0.2, 0.02)
assert C.const("kb.phone.stale_skew") == "if age < -FRAME_SKEW" and C.const("kb.phone.stale_age") == "if age > FRAME_MAX_AGE"
assert C.const("kb.phone.session_pin") == "elif world != self._world"

# depth guard (R21) and the R21 test
JMAX = C.const("ios.Lines.r21.jsonMaxDepth")
OVF, STACK = C.const("ios.Lines.r21.overflow_depth"), C.const("ios.Lines.r21.stack_kib")
assert (JMAX, OVF, STACK) == (8, 470, 512) and C.const("ios.harness.gcd_queue") == "%d KiB" % STACK
SCREEN = C.const("ios.Lines.r21.byte_screen")
assert SCREEN == ["0x00", "0xFE", "0xFF"]
assert C.const("ios.Lines.r21.parse_order") == "guard withinJSONDepth(line, maxDepth: maxDepth) else { return nil }"
assert C.const("ios.Lines.r21.escape") == "byte == 0x5C" and C.const("ios.Lines.r21.accept") == "!inString && depth == 0"
assert C.const("ios.harness.sigbus") == "SIGBUS rc=138"
CASES = {c["name"]: c for c in C.const("ios.harness.cases")}
assert [CASES[k]["outcome"] for k in ("deep_obj_600", "deep_arr_600", "deep_obj_9", "utf16_payload")] == ["refused"] * 4
assert [CASES[k]["outcome"] for k in ("depth_8", "tricky_caption")] == ["accepted"] * 2
assert (CASES["deep_obj_600"]["bytes"], CASES["deep_arr_600"]["bytes"], CASES["utf16_payload"]["bytes"]) == \
    (3629, 1229, 7258)
assert CASES["deep_obj_600"]["depth"] == CASES["deep_arr_600"]["depth"] == CASES["utf16_payload"]["depth"] == 601
assert CASES["deep_obj_9"]["depth"] == JMAX + 1 and CASES["depth_8"]["depth"] == JMAX
assert CASES["utf16_payload"]["nul_bytes"] * 2 == CASES["utf16_payload"]["bytes"]
assert CASES["tricky_caption"]["open_braces"] == 600
assert STACK * 1024 > 0 and CASES["deep_obj_600"]["bytes"] < LINE_KIB * 1024
assert C.const("ios.harness.same_conn") == '{"op":"pose","id":7}'
assert C.const("ios.harness.new_conn") == '{"op":"status","id":12}'
assert C.const("ios.harness.alive") == "assert app.poll() is None"
assert (C.const("ios.harness.opt"), C.const("ios.harness.swift5"), C.const("ios.harness.strict"),
        C.const("ios.harness.werror"), C.const("ios.harness.loopback")) == \
    ("-O", "5", "-strict-concurrency=complete", "-warnings-as-errors", ".loopback")


def case_src(*names):
    e = C.const_entry("ios.harness.cases")
    lines = {c["name"]: c["line"] for c in e["value"]}
    return "; ".join("%s@%s:%s (%s)" % (e["path"], e["commit"], lines[k], k) for k in names)


def comma(v):
    return "{:,}".format(v)


# ---------------------------------------------------------------- layout tokens
LEAD = 8.0                   # pt between stacked 7 pt lines
CAP = 5.1                    # Inter cap height at 7 pt
ASC, DESC = 5.3, 1.7         # 7 pt Inter extent around a baseline
CH, CLEAD, CPAD = 9.6, 9.5, 3.4   # R21 chip: height of one line, lead to its neighbours, side padding
PAD, VPAD = 4.0, 5.0         # box padding: sides, top and bottom
FLOW = dict(color=C.SLATEDEEP, lw=0.7, hl=4.0, hw=1.6)
STUB = dict(color=C.SLATE, lw=0.6, hl=3.2, hw=1.3)
R21 = dict(ec=C.AMBERDEEP, ls=C.DASHDOT, lw=0.8)
CRIT = dict(fc=C.mix(C.VERMILION, 0.10), ec=C.VERMILION, lw=0.6, hatch="//////", hatchcolor=C.VERMILION)
BAR = dict(fc=C.mix(C.SLATE, 0.10), ec=C.SLATE, lw=0.6)
BOX = dict(fc=C.PAPER, ec=C.SLATEDEEP, lw=0.8)
BAND = C.GHOST[1]
X0, X1 = 4.0, 464.0


def parts(s, color=C.INK, weight="normal"):
    """C.rich markup, with the monospace runs set in the line's weight too (bold titles)."""
    return [(t, dict(o, weight=weight)) for t, o in C.rich(s, color=color, weight=weight)]


def metrics(cv, it):
    """(width, extent above the first baseline, extent below it, line count) of one box item."""
    kind, s = it[0], it[1]
    if kind == "c":
        # Clean inline commit-96587d73 line without nested dash-dot box (Opus M005).
        w = max(cv.runs_width(parts(t, color=C.AMBERDEEP)) for t in s)
        return w, ASC, DESC + (len(s) - 1) * LEAD, len(s)
    return cv.runs_width(parts(s, weight="bold" if kind == "b" else "normal")), ASC, DESC, 1


def block(cv, items):
    """Baselines (relative to the first) and ink extent of a stack of box items."""
    rows, prev, last = [], None, 0.0
    for it in items:
        w, up, down, k = metrics(cv, it)
        b = 0.0 if prev is None else last - LEAD
        rows.append((it, w, b, up, down, k))
        prev, last = it, b - (k - 1) * LEAD
    top = rows[0][2] + rows[0][3]
    bot = rows[-1][2] - rows[-1][4]
    return rows, top, bot, max(r[1] for r in rows)


def need(cv, items):
    rows, top, bot, w = block(cv, items)
    return w + 2 * PAD, top - bot + 2 * VPAD


def draw_items(cv, xc, ym, items):
    rows, top, bot, _ = block(cv, items)
    base0 = ym - (top + bot) / 2.0
    for it, w, b, up, down, k in rows:
        y = base0 + b
        kind, s = it[0], it[1]
        if kind == "c":
            for i, t in enumerate(s):
                cv.runs(xc, y - i * LEAD, parts(t, color=C.AMBERDEEP), ha="center", z=6)
            text = " ".join(s)
        else:
            cv.runs(xc, y, parts(s, weight="bold" if kind == "b" else "normal"), ha="center", z=6)
            text = s
        if len(it) > 2 and it[2]:
            rec(text.replace("`", ""), it[2])
    return base0 + top, base0 + bot


def box(cv, x0, x1, y0, y1, items, **style):
    """Rounded box with centred items, the first bold; asserts the items fit."""
    st = dict(BOX)
    st.update(style)
    cv.rect(x0, y0, x1 - x0, y1 - y0, r=3.0, z=2, **st)
    w, h = need(cv, items)
    assert w <= x1 - x0 + 1e-6, ("box text too wide", items[0][1], round(w - (x1 - x0), 1))
    assert h <= y1 - y0 + 1e-6, ("box text too tall", items[0][1], round(h - (y1 - y0), 1))
    draw_items(cv, (x0 + x1) / 2.0, (y0 + y1) / 2.0, items)


def say(cv, x, base, s, source=None, ha="left", color=C.INK, weight="normal"):
    """One line of markup; returns its (left, right) extent."""
    p = parts(s, color=color, weight=weight)
    w = cv.runs(x, base, p, ha=ha)
    if source:
        rec(s.replace("`", ""), source)
    x0 = x - (w if ha == "right" else w / 2.0 if ha == "center" else 0.0)
    return x0, x0 + w


def rich_chip(cv, x0, yc, p, ec=C.SLATEDEEP, ls="solid", lw=0.6, fc=C.PAPER, padx=3.4, h=12.25):
    """Badge-height chip around runs `p`, left edge x0, centred on yc. Returns its right edge."""
    w = cv.runs_width(p) + 2 * padx
    cv.rect(x0, yc - h / 2.0, w, h, fc=fc, ec=ec, lw=lw, ls=ls, r=2.2, z=7)
    cv.runs(x0 + padx, yc - 0.36 * C.TICK, p, z=8)
    return x0 + w


def panel_title(cv, x, base, letter, head, rest):
    cv.panel(x, base, letter)
    tx = x + cv.tw(letter, C.LABEL, "bold") + 5.0
    p = [(head, {"weight": "bold"})] + C.rich(rest)
    w = cv.runs(tx, base, p, size=C.LABEL)
    return tx + w


def lane(cv, x, y_top, y_bot, lines, source):
    """Lane label: a bold first line and slate lines under it, centred on the band."""
    ym = (y_top + y_bot) / 2.0
    b0 = ym + (len(lines) - 1) * LEAD / 2.0 - CAP / 2.0
    right = x
    for i, s in enumerate(lines):
        bold = i == 0
        _, r = say(cv, x, b0 - i * LEAD, s, color=C.INK if bold else C.SLATEDEEP, weight="bold" if bold else "normal")
        right = max(right, r)
    assert b0 + ASC <= y_top - 1.0 and b0 - (len(lines) - 1) * LEAD - DESC >= y_bot + 1.0, ("lane label", lines)
    rec(" ".join(lines).replace("`", ""), source)
    return right


def badges_left(cv, x_left, y_top, items, gap=3.0):
    """Row of badges whose left edge is x_left; returns the row's right edge."""
    w = sum(cv.badge_width(s, k) for s, k in items) + gap * (len(items) - 1)
    cv.badge_row(x_left + w, y_top, items, gap=gap)
    return x_left + w


# ---------------------------------------------------------------- content: panel (a)
LS_ITEMS = [
    ("b", "LineServer `@unchecked` `Sendable`", decl("LineServer", "@unchecked Sendable")),
    ("t", "\u2264 %d clients \u00b7 keepalive %d/%d/%d s \u00b7 %d s send deadline" % ((MAXC,) + KA + (SEND,)),
     src("ios.LineServer.maxConnections", "ios.LineServer.keepaliveIdle", "ios.LineServer.keepaliveInterval",
         "ios.LineServer.keepaliveCount", "ios.LineServer.sendTimeout_rule")),
    ("t", "evicts the stalest client idle \u2265 %d s when full \u00b7 half-close drain" % IDLE,
     src("ios.LineServer.idleTimeout", "ios.LineServer.evictStaleIdle", "ios.LineServer.evict_when_full",
         "ios.LineServer.finalMessage")),
]
LN_ITEMS = [
    ("b", "Lines `Sendable` struct", decl("Lines", "struct Lines: Sendable")),
    ("t", "line > %d KiB drops connection" % LINE_KIB,
     src("ios.Lines.requestMax", "ios.LineServer.oversize_drop")),
    ("c", ["`96587d73`: `parseRequest`, panel b"], src("ios.not_object.r21", "ios.Lines.r21.parse_order")),
]
ANS_ITEMS = [
    ("b", "RobotLink `@unchecked` `Sendable`", decl("RobotLink", "@unchecked Sendable")),
    ("t", "`answer`: parse \u2192 interrupted gate \u2192 %d ops" % len(OPS),
     src("ios.LineServer.one_line", "ios.not_object", "ios.interrupted_gate", "ios.ops")),
    ("c", ["`96587d73`: `RobotResponder` (`Sendable`)"], src("ios.decl.RobotResponder")),
]
WIRE_ITEMS = [
    ("b", "Wire `enum`", decl("Wire", "enum Wire")),
    ("t", "`isValidJSONObject`", src("ios.Wire.precheck")),
    ("t", "or a fixed refusal", src("ios.Wire.nonfinite", "ios.Wire.encode_fail")),
]
FACE_HEAD = "Face `@MainActor` `@Observable`"
FACE_REST = ": expression, caption, connected dot"
assert C.const("ios.decl.Face").startswith("@MainActor @Observable")


def main():
    cv = C.Canvas("wide", 5.2)          # provisional height; trimmed by fit_height below
    W, top = cv.W, cv.H
    assert abs(W - 468.0) < 1e-6

    # ---------------------------------------------------------------- panel (a): concurrency ownership (no badge pills or round tags; Opus M003, M004, M005)
    ya = top - 11.0
    panel_title(cv, X0, ya, "a", "Concurrency ownership", " under `SWIFT_VERSION=%s`, `SWIFT_STRICT_CONCURRENCY=%s`" % (SV, SC))
    rec("Concurrency ownership under SWIFT_VERSION=%s, SWIFT_STRICT_CONCURRENCY=%s" % (SV, SC),
        src("ios.project.SWIFT_VERSION", "ios.project.SWIFT_STRICT_CONCURRENCY",
            "ios.project.SWIFT_VERSION.r21", "ios.project.SWIFT_STRICT_CONCURRENCY.r21"))

    LBX, BX0, BX1 = 10.0, 84.0, 458.0
    LS_X1, LN_X0 = 300.0, 318.0                  # row 1: LineServer | Lines
    WI_X0, WI_X1, AN_X0 = 186.0, 270.0, 296.0    # row 2: Wire | answer
    FACE_X1 = 326.0                              # row 3
    X_ASYNC, X_SYNC, X_SENS = 92.0, 311.0, 338.0  # vertical hops

    def rows(top_band, h):
        r_top = top_band - 3.0
        return r_top, r_top - h, r_top - h - 3.0

    b1_top = ya - 7.0
    r1_top, r1_bot, b1_bot = rows(b1_top, max(need(cv, LS_ITEMS)[1], need(cv, LN_ITEMS)[1]))
    b2_top = b1_bot - 12.0
    r2_top, r2_bot, b2_bot = rows(b2_top, max(need(cv, ANS_ITEMS)[1], need(cv, WIRE_ITEMS)[1], 2 * LEAD + ASC + DESC + 4.0))
    b3_top = b2_bot - 12.0
    face_items = [("t", "x")]
    r3_top, r3_bot, b3_bot = rows(b3_top, need(cv, face_items)[1])
    b4_top = b3_bot - 8.0
    s_h = max(LEAD + ASC + DESC + 2 * VPAD, CH + LEAD + 2 * 4.0)
    r4_top, r4_bot, b4_bot = rows(b4_top, s_h)

    for t, b in ((b1_top, b1_bot), (b2_top, b2_bot), (b3_top, b3_bot), (b4_top, b4_bot)):
        cv.rect(X0, b, X1 - X0, t - b, fc=BAND, ec="none", lw=0.0, r=3.0, z=1)
    lab_r = [
        lane(cv, LBX, b1_top, b1_bot, ["serial queue", "`%s`" % C.const("ios.queue.server")], src("ios.queue.server")),
        lane(cv, LBX, b2_top, b2_bot, ["serial queue", "one per connection,", "`%s`" % QOS],
             src("ios.queue.connection", "ios.queue.connection_qos")),
        lane(cv, LBX, b3_top, b3_bot, ["main actor"], src("ios.decl.Face", "ios.RobotLink.start_mainactor")),
        lane(cv, LBX, b4_top, b4_bot, ["guarded by", "`NSLock`"], src("ios.Sensors.lock", "ios.Sensors.photoLock")),
    ]
    assert max(lab_r) + 6.0 <= BX0, ("lane labels meet the boxes", round(max(lab_r) + 6.0 - BX0, 1))

    # row 1: LineServer, Lines
    box(cv, BX0, LS_X1, r1_bot, r1_top, LS_ITEMS)
    box(cv, LN_X0, BX1, r1_bot, r1_top, LN_ITEMS)
    y1 = (r1_top + r1_bot) / 2.0
    cv.arrow([(LS_X1, y1), (LN_X0, y1)], **FLOW)

    # row 2: Wire, answer
    box(cv, WI_X0, WI_X1, r2_bot, r2_top, WIRE_ITEMS)
    box(cv, AN_X0, BX1, r2_bot, r2_top, ANS_ITEMS)
    y2 = (r2_top + r2_bot) / 2.0
    cv.arrow([(AN_X0, y2), (WI_X1, y2)], **FLOW)
    lx0, lx1 = say(cv, (AN_X0 + WI_X1) / 2.0, y2 + 3.0, "reply", "%s; %s" % (
        src("ios.LineServer.one_line"), "RobotLink.swift@%s answer() returns Wire.line(reply, id:)" % KB20[:8]),
        ha="center", color=C.SLATEDEEP)
    assert lx0 >= WI_X1 + 2.5 and lx1 <= AN_X0 - 2.5

    # gap 1-2: work.async down to answer, queue.async up from Wire
    g12 = (b1_bot + b2_top) / 2.0 - CAP / 2.0
    x_work = (LN_X0 + BX1) / 2.0
    cv.arrow([(x_work, r1_bot), (x_work, r2_top)], **FLOW)
    say(cv, x_work + 4.0, g12, "`work.async`", src("ios.queue.connection", "ios.LineServer.one_line"), color=C.SLATEDEEP)
    x_send = (WI_X0 + WI_X1) / 2.0
    cv.arrow([(x_send, r2_top), (x_send, r1_bot)], **FLOW)
    _, e = say(cv, x_send + 4.0, g12, "`queue.async`: send", src("ios.queue.server", "ios.LineServer.armSend",
                                                                  "ios.LineServer.contentProcessed"), color=C.SLATEDEEP)
    assert e + 6.0 <= x_work and x_send <= LS_X1 - 6.0

    # row 3: Face; hops to the main actor and to Sensors
    face_x1 = FACE_X1
    w_face = cv.runs_width(parts(FACE_HEAD, weight="bold")) + cv.runs_width(parts(FACE_REST))
    assert w_face + 2 * PAD <= face_x1 - BX0, ("face box too narrow", round(w_face + 2 * PAD - (face_x1 - BX0), 1))
    cv.rect(BX0, r3_bot, face_x1 - BX0, r3_top - r3_bot, r=3.0, z=2, **BOX)
    y3 = (r3_top + r3_bot) / 2.0
    xf = (BX0 + face_x1) / 2.0 - w_face / 2.0
    xf += cv.runs(xf, y3 - CAP / 2.0, parts(FACE_HEAD, weight="bold"))
    cv.runs(xf, y3 - CAP / 2.0, parts(FACE_REST))
    rec("Face @MainActor @Observable: expression, caption, connected dot",
        decl("Face", "@MainActor @Observable", "final class Face"))

    cv.arrow([(X_ASYNC, r1_bot), (X_ASYNC, r3_top)], **FLOW)
    _, e = say(cv, X_ASYNC + 4.0, y2 - CAP / 2.0, "`main.async`: connected", src("ios.main_hops"), color=C.SLATEDEEP)
    assert e + 6.0 <= WI_X0, ("main.async label meets Wire", round(e + 6.0 - WI_X0, 1))

    cv.arrow([(X_SYNC, r2_bot), (X_SYNC, r3_top)], **FLOW)
    g23 = (b2_bot + b3_top) / 2.0 - CAP / 2.0
    s0, _ = say(cv, X_SYNC - 4.0, g23, "`main.sync`: `face` op, battery", src("ios.main_hops"), ha="right",
                color=C.SLATEDEEP)
    assert s0 >= X_ASYNC + 6.0 and AN_X0 + 5.0 <= X_SYNC <= face_x1 - 8.0

    cv.arrow([(X_SENS, r2_bot), (X_SENS, r4_top)], **FLOW)
    _, e = say(cv, X_SENS + 4.0, y3 - CAP / 2.0, " ".join("`%s`" % o for o in OPS if o != "face"),
               src("ios.ops", "ios.interrupted_gate"), color=C.SLATEDEEP)
    assert X_SENS >= face_x1 + 8.0 and e <= BX1

    # row 4: Sensors and its two locks (plain words, no padlock icons or nested box; Opus M005)
    cv.rect(BX0, r4_bot, BX1 - BX0, r4_top - r4_bot, r=3.0, z=2, **BOX)
    y4 = (r4_top + r4_bot) / 2.0
    b_hi = y4 + LEAD / 2.0 - CAP / 2.0
    b_lo = b_hi - LEAD
    cx = BX0 + 6.0
    _, e1 = say(cv, cx, b_hi, "Sensors", weight="bold")
    _, e2 = say(cv, cx, b_lo, "`@unchecked` `Sendable`")
    rec("Sensors @unchecked Sendable", decl("Sensors", "@unchecked Sendable"))
    note_lines = ["`96587d73`: state & lock move to", "`SensorsController<Frame>`"]
    assert "SensorsController<Frame>" in C.const("ios.decl.SensorsController")
    nw = max(cv.runs_width(parts(t, color=C.AMBERDEEP)) for t in note_lines)
    note_x0 = BX1 - 6.0 - nw
    for i, t in enumerate(note_lines):
        cv.runs(note_x0, b_hi - i * LEAD, parts(t, color=C.AMBERDEEP), z=6)
    rec(" ".join(note_lines).replace("`", ""), src("ios.decl.SensorsController", "ios.SensorsController.lock",
                                                     "ios.Sensors.r21.photoLock"))
    px = max(e1, e2) + 12.0
    lock_lines = [("`lock`: `SensorsState`, latest frame, world", src("ios.Sensors.lock", "ios.decl.SensorsState")),
                  ("`photoLock`: one JPEG encode at a time", src("ios.Sensors.photoLock"))]
    ends = []
    for (s, source), base in zip(lock_lines, (b_hi, b_lo)):
        ends.append(say(cv, px, base, s, source)[1])
    assert max(ends) + 6.0 <= note_x0, ("sensors columns collide", round(max(ends) + 6.0 - note_x0, 1))
    assert max(ends) + 3.0 <= X_SENS <= note_x0 - 3.0, ("Sensors arrow lands on text", X_SENS, max(ends), note_x0)

    # ---------------------------------------------------------------- panel (b): depth guard (wire protocol lives in Table 12; Opus M005 & m014)
    yb = b4_bot - 16.0
    panel_title(cv, X0, yb, "b", "Depth guard", " before recursive `JSONSerialization` (wire protocol in Appendix D)")
    rec("Depth guard before recursive JSONSerialization", src("ios.Lines.r21.parse_order", "ios.Lines.r21.withinJSONDepth"))
    XR = X0 + 10.0                     # refusal rail
    RX0, RX1 = XR + 10.0, 182.0        # rungs (generous full-width panel!)
    XB = RX1 + 10.0                    # a48b3d02 bypass route
    TX = XB + 8.0                      # right column: overflow hazard & test cases
    RH, RG = 12.25, 9.0
    r_top = yb - 10.0
    rungs = [
        ("line \u2264 %d KiB, else dropped" % LINE_KIB, {}, src("ios.Lines.r21.requestMax", "ios.LineServer.oversize_drop")),
        ("`96587d73`: no " + " ".join("`%s`" % b for b in SCREEN) + " byte", R21, src("ios.Lines.r21.byte_screen")),
        ("`96587d73`: depth \u2264 %d, string-aware" % JMAX, R21,
         src("ios.Lines.r21.jsonMaxDepth", "ios.Lines.r21.depth_limit", "ios.Lines.r21.escape", "ios.Lines.r21.accept")),
        ("`JSONSerialization`", {}, src("ios.not_object", "ios.Lines.r21.parse_order")),
        ("cast to `[String:` `Any]`", {}, src("ios.not_object", "ios.not_object.r21")),
    ]
    ycs = []
    for i, (s, style, source) in enumerate(rungs):
        t = r_top - i * (RH + RG)
        st = dict(BOX, lw=0.7)
        st.update(style)
        cv.rect(RX0, t - RH, RX1 - RX0, RH, r=2.2, z=2, **st)
        p = parts(s)
        assert cv.runs_width(p) + 2 * PAD <= RX1 - RX0, ("rung text too wide", s, round(cv.runs_width(p) + 2 * PAD - (RX1 - RX0), 1))
        cv.runs((RX0 + RX1) / 2.0, t - RH / 2.0 - 0.36 * C.TICK, p, ha="center", z=6)
        rec(s.replace("`", ""), source)
        ycs.append(t - RH / 2.0)
    xm = (RX0 + RX1) / 2.0
    for i in range(len(rungs) - 1):
        cv.arrow([(xm, ycs[i] - RH / 2.0), (xm, ycs[i + 1] + RH / 2.0)], **FLOW)

    # Refusal rail on left collecting failures from byte screen through cast
    bar_top = ycs[-1] - RH / 2.0 - RG
    bar_bot = bar_top - 12.25
    cv.rect(X0, bar_bot, RX1 - X0, bar_top - bar_bot, r=3.0, z=2, **BAR)
    bp = parts("\u201c%s\u201d" % NOT_OBJECT)
    assert cv.runs_width(bp) + 12.0 <= RX1 - X0
    cv.runs((X0 + RX1) / 2.0, (bar_top + bar_bot) / 2.0 - 0.36 * C.TICK, bp, ha="center", z=6)
    rec("\u201c%s\u201d" % NOT_OBJECT, src("ios.not_object", "ios.not_object.r21", "ios.harness.refused"))
    cv.arrow([(RX0, ycs[1]), (XR, ycs[1]), (XR, bar_top)], r=2.5, **STUB)
    for yv in ycs[2:]:
        cv.line([(RX0, yv), (XR, yv)], color=C.SLATE, lw=0.6)

    # Prior commit a48b3d02 bypass arrow to recursive parse
    cv.arrow([(RX1, ycs[0]), (XB, ycs[0]), (XB, ycs[3]), (RX1, ycs[3])], r=3.0, **FLOW)
    yl = r_top - 4.0
    say(cv, TX, yl, "`%s` skipped both screens" % KB20[:8], weight="bold")
    rec("%s skipped both screens" % KB20[:8], src("ios.not_object") + "; " + src("ios.Lines.requestMax"))

    # Stack overflow hazard with true approximation sign (Opus m018: depth ≈ 470, no badge pills)
    hz = ["%s nested objects (%s B) overflow the %d KiB worker stack" % (
              CASES["deep_obj_600"]["depth"] - 1, comma(CASES["deep_obj_600"]["bytes"]), STACK),
          "near depth \u2248 %d (`SIGBUS`), dropping robot odometry" % OVF]
    hb0 = yl - 12.0
    cv.rect(TX, hb0 - (len(hz) - 1) * LEAD - DESC - 0.5, 6.5, (len(hz) - 1) * LEAD + ASC + DESC + 1.0, r=0.8, z=4, **CRIT)
    ends = [say(cv, TX + 10.5, hb0 - i * LEAD, s)[1] for i, s in enumerate(hz)]
    assert max(ends) <= X1, ("hazard text too wide", round(max(ends) - X1, 1))
    rec(" ".join(hz).replace("`", ""), case_src("deep_obj_600"))

    # Loopback harness test matrix (no badge pills, no round tags)
    yh = hb0 - len(hz) * LEAD - 9.0
    say(cv, TX, yh, "Loopback `swiftc` harness assertions (`%s`)" % KB21[:8], weight="bold")
    left_cases = [
        ("%d nested objects, %s B" % (600, comma(CASES["deep_obj_600"]["bytes"])), case_src("deep_obj_600")),
        ("%d nested arrays, %s B" % (600, comma(CASES["deep_arr_600"]["bytes"])), case_src("deep_arr_600")),
        ("depth-%d object" % CASES["deep_obj_9"]["depth"], case_src("deep_obj_9")),
        ("same in UTF-16LE, %s B" % comma(CASES["utf16_payload"]["bytes"]), case_src("utf16_payload")),
    ]
    right_cases = [
        ("depth-%d object" % CASES["depth_8"]["depth"], case_src("depth_8")),
        ("caption with %d `{` and `\\\"`" % CASES["tricky_caption"]["open_braces"], case_src("tricky_caption")),
        ("follow-up `pose` & `status` ok", C.const_src("ios.harness.same_conn")),
    ]
    col2 = TX + 128.0
    ys = yh - 10.5
    for xx, head_lbl, items in ((TX, "Refused:", left_cases), (col2, "Accepted:", right_cases)):
        say(cv, xx, ys, head_lbl, color=C.SLATEDEEP, weight="bold")
        for i, (s, source) in enumerate(items):
            _, e = say(cv, xx + 4.0, ys - (i + 1) * LEAD, s, source)
            assert e <= (col2 - 6.0 if xx == TX else X1), ("harness line too wide", s)
    y_note = min(bar_bot, ys - (len(left_cases) + 1) * LEAD) - 10.5
    _, e_note = say(cv, X0, y_note, "Harness: macOS `swiftc -O` (Swift %s, `%s`, `%s`); never run on an iPhone." % (
        C.const("ios.harness.swift5"), C.const("ios.harness.strict"), C.const("ios.harness.werror")),
        color=C.SLATEDEEP)
    assert e_note <= X1, ("harness note too wide", round(e_note - X1, 1))
    c_low = y_note - DESC

    h = cv.fit_height(c_low, margin=3.5)
    C.save(cv.fig, STEM)
    write_provenance(h, c_low, c_low)
    print("wrote %s (%.2f x %.2f in)" % (STEM, W / 72.0, h / 72.0))


def write_provenance(h, b_low, c_low):
    C.write_provenance(STEM, {
        "figure": STEM,
        "tex": "%s (figure*, \\tkwidegraphic)" % TEX,
        "size_in": [6.5, round(h / 72.0, 2)],
        "tier": "T2 (repository-documented) schematic of ios/TK1Face at a48b3d02 and 96587d73 (T1 iPhoneOS typechecked)",
        "badges": [],
        "command": "python3 -B make_fig_tk1face_concurrency_protocol_depth_guard.py",
        "sources": [
            {"repo": "tk1 robot, KineBench/iOS branch", "commit": KB21,
             "paths": ["ios/TK1Face/LineServer.swift", "ios/TK1Face/Lines.swift", "ios/TK1Face/Wire.swift",
                       "ios/TK1Face/RobotLink.swift", "ios/TK1Face/RobotProtocol.swift", "ios/TK1Face/Face.swift",
                       "ios/TK1Face/Sensors.swift", "ios/TK1Face/SensorsState.swift", "ios/project.yml",
                       "tests/test_audit_20261207_sim_kb_ios.py"],
             "role": "Concurrency ownership (a) and allocation-free depth guard / loopback assertions (b)"},
        ],
        "printed_values": PRINTED,
        "simplifications": [
            "Wire protocol and 7-string refusal allowlist appear in Appendix D (eliminating duplication).",
            "No nested boxes or padlock icons; commit 96587d73 additions shown inline in amber text.",
        ],
        "discrepancies_with_tex": [],
    })


if __name__ == "__main__":
    main()
