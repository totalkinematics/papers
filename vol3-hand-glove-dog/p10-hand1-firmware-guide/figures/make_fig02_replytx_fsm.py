"""Figure 2: derived state machine of the ReplyTx transmit queue, its host-side
SerialLink mirror, and the serve_line() blocked-time credit.

ReplyTx keeps no state tag. Its states are predicates on three private fields
(count_, mid_line_, sep_pending_ = k) plus the USB DTR session flag, derived
here by reading the committed source at dc9dab3 (identical at 336cc74 and
ab2f52f):

  IDLE            count_ = 0, k = 0                 (pump() returns, :81)
  QUEUED          count_ > 0, k = 0, mid_line_ false
  MID-LINE        count_ > 0, k = 0, mid_line_ true (:108)
  SEPARATOR OWED  k >= 1 (count_ any)               (drained first, :86-100)

Every printed code anchor and constant is checked against `git show` of the
tkhand repository before drawing (read-only); no number is hand-entered.
Durations in the credit strip are illustrative (a schematic, not a trace).
"""

import _common as C

STEM = "fig02_replytx_fsm"
SHA = "dc9dab3"
TX = "firmware/src/serial_tx.hpp"
INO = "firmware/firmware.ino"
CPP = "firmware/src/controller.cpp"
HDR = "firmware/src/controller.h"
CFG = "firmware/config.h"
CLI = "app/client.py"

# (line, substring) pairs for every anchor printed in the figure.
ANCHORS = {
    TX: (
        (26, "STALL_TIMEOUT_MS = 60;"), (29, "CAPACITY = 4096;"),
        (30, "CAPACITY >= 2 * (REPLY_MAX_LEN + 2) + 3"), (32, "sep_pending_(0)"),
        (32, "count_(0)"), (40, "void drop_pending()"), (42, "drop_oldest_line();"),
        (54, "void send_line("), (59, "while (CAPACITY - count_ < need)"),
        (60, "drop_oldest_line();"), (62, "if (count_ == 0)"),
        (63, "last_progress_ms_ = now_ms;"), (64, "else if (blocked_ms > 0)"),
        (66, "last_progress_ms_ + blocked_ms"), (72, "push_byte('\\r');"),
        (73, "push_byte('\\n');"),
        (81, "if (sep_pending_ == 0 && count_ == 0) return;"),
        (86, "if (sep_pending_ > 0 && avail > 0)"), (87, "{'\\0', '\\r', '\\n'}"),
        (93, "if (sep_pending_ == 0) mid_line_ = false;"),
        (102, "while (sep_pending_ == 0 && count_ > 0 && avail > 0)"),
        (108, "mid_line_ = (buf_[head_ + wrote - 1] != '\\n');"),
        (117, "!made_progress && count_ > 0"), (117, ">= STALL_TIMEOUT_MS"),
        (119, "drop_oldest_line();"),
        (132, "if (mid_line_ && sep_pending_ == 0) sep_pending_ = 3;"),
        (52, "45-400 ms C S flash erase"), (153, "45-400 ms C S flash erase"),
        (155, "template <class ControllerT, class Sink, class Clock>"),
        (163, "const uint32_t cmd_now = now_ms();"),
        (164, "controller.handle(line, cmd_now"),
        (165, "const uint32_t tx_now = now_ms();"),
        (166, "reply_tx.send_line(reply_buf, tx_now, tx_now - cmd_now);"),
        (167, "reply_tx.pump(sink, tx_now);"),
        (181, "if (!static_cast<bool>(port))"),
        (182, "reader.discard(port, max_discard_bytes);"),
        (183, "reply_tx.drop_pending();"), (187, "if (!was_connected)"),
        (188, "reader.reset();"), (189, "was_connected = true;"),
    ),
    INO: (
        (19, "SERIAL_BYTES_PER_PASS = LINE_MAX_LEN + 2;"),
        (85, "if (!hand1::poll_serial_session(Serial, reader, reply_tx, serial_connected, "
             "SERIAL_BYTES_PER_PASS)) return;"),
        (86, "reply_tx.pump(Serial, millis());"), (99, "case hand1::LineReader::BAD_BYTE"),
        (101, "reply_tx.send_line(\"ERR bad byte in line\", tx_now);"),
        (34, "return EEPROM.commit();"),
    ),
    CPP: ((129, "if (c == '\\0') {"), (130, "bad_byte_ = true;")),
    HDR: ((62, "void discard(Source &src, size_t max_bytes)"), (63, "reset();")),
    CFG: ((8, "#define HAND1_VERSION \"0.1.0\""), (32, "#define LINE_MAX_LEN 256"),
          (33, "#define REPLY_MAX_LEN 1536")),
    CLI: (
        (213, "self._dirty_tx = True"), (214, "self._sync_seq = _fresh_sync_seq()"),
        (300, "def _flush_dirty_tx("), (311, "self._write_all(b\"\\x00\\nV \" + seq_bytes"),
        (327, "len(parts) == 4"), (331, "parts[3] == seq_bytes"),
        (334, "self._dirty_tx = False"), (353, "raise LinkError("),
        (367, "if self._dirty_tx:"), (368, "self._flush_dirty_tx(req_timeout)"),
        (370, "self._dirty_tx = True"), (388, "raise LinkError("),
        (389, "if b\"\\x00\" in raw:"), (390, "raise HandError("),
        (401, "self._dirty_tx = False"),
    ),
}

# Constants quoted in the figure, re-derived from the source text.
STALL_MS, CAPACITY, REPLY_MAX, LINE_MAX = 60, 4096, 1536, 256
PER_PASS = LINE_MAX + 2
RING_MIN = 2 * (REPLY_MAX + 2) + 3


def verify_sources():
    counts = {path: C.check_source(SHA, path, exp) for path, exp in ANCHORS.items()}
    inv = C.load_json("fw_inventory.json")
    assert counts[TX] == inv["lines"][TX] == 194
    assert counts[CLI] == inv["host_lines"][CLI] == 729
    assert inv["sha"] == SHA and all(inv["firmware_identical_at"].values())
    assert (PER_PASS, RING_MIN) == (258, 3079) and CAPACITY >= RING_MIN
    return counts


def build():
    counts = verify_sources()
    fig, ax, W, H = C.canvas("wide", 4.9)
    assert abs(W - 468.0) < 1e-6

    def Y(yt):
        return H - yt

    def P(pts):
        return [(x, Y(yt)) for x, yt in pts]

    def T(x, yt, s, **kw):
        return C.label(ax, x, Y(yt), s, **kw)

    def R(x, yt, parts, ha="left", **kw):
        return C.rich(ax, x, Y(yt), parts, ha=ha, **kw)

    def trig(x, yt, trigger, anchor, ha="left", color=C.INK):
        return R(x, yt, [(trigger, color), (anchor, C.SLATEDEEP)], ha=ha)[1]

    def edge(pts, **kw):  # a transition
        C.route(ax, P(pts), color=C.INK, lw=C.LW_CALL, r=4.0, head_len=3.8, head_w=1.6,
                **kw)

    def drop_edge(pts):  # a transition that discards queued replies
        C.route(ax, P(pts), color=C.VERMILION, lw=C.LW_FLOW, r=4.0,
                ls=(0, (3.2, 1.8)), head_len=4.2, head_w=1.8)

    def wire(pts):  # bytes on the USB CDC link
        C.route(ax, P(pts), color=C.COBALT, lw=C.LW_FLOW, r=4.0, head_len=4.2, head_w=1.8)

    def state(x, yt, w, h, role, name, l1, l2):
        for s, size, wt in ((name, 7.5, "bold"), (l1, 7.0, "normal"), (l2, 7.0, "normal")):
            assert C.text_width(s, size, wt) <= w - 7.0, s
        C.role_box(ax, x, Y(yt + h), w, h, role, r=4.0)
        cx = x + w / 2.0
        T(cx, yt + 10.5, name, size=7.5, weight="bold")
        T(cx, yt + 19.5, l1)
        T(cx, yt + 28.5, l2, color=C.SLATEDEEP)

    def initial(x, yt):
        ax.plot([x], [Y(yt)], marker="o", ms=4.4, mew=0, color=C.INK, zorder=4)

    # ---------------------------------------------------------------- headers
    T(1.5, 7.5, "a", size=8, weight="bold", ha="left")
    hx0, hx1 = 354.0, 466.0
    T(hx0, 7.5, "b", size=8, weight="bold", ha="left")

    # ------------------------------------------------- connected superstate
    bw, bh = 94.0, 38.0
    lx, rx = 6.0, 188.0           # left / right state columns
    top, bot = 48.0, 132.0        # state rows (yt of box tops)
    gap_m = (top + bh + bot) / 2.0  # middle of the gap between the rows
    cx0, cx1, ct, cb = 1.5, 288.0, 15.0, bot + 60.0  # 1.5 pt trim margin
    C.box(ax, cx0, Y(cb), cx1 - cx0, cb - ct, fc=C.WHITE, ec=C.SLATE, r=6.0, z=1.0)
    w = R(6, 23, [("Connected (DTR high)", C.INK, "bold"),
                  ("pump() writes \u2264 availableForWrite() each loop() pass", C.SLATEDEEP)])[1]
    assert 6 + w <= cx1 - 6, w
    xm = (cx1 + hx0) / 2.0        # middle of the USB CDC channel
    T(xm, 23, "USB CDC", weight="bold")

    state(lx, top, bw, bh, "core", "IDLE", "count_ = 0, $k$ = 0", "pump() returns at :81")
    state(rx, top, bw, bh, "core", "QUEUED", "count_ > 0, $k$ = 0", "mid_line_ = false")
    state(rx, bot, bw, bh, "core", "MID-LINE", "count_ > 0, $k$ = 0", "mid_line_ = true")
    state(lx, bot, bw, bh, "core", "SEPARATOR OWED", "$k$ = sep_pending_ \u2265 1",
          "drains \\0\\r\\n first  :86-100")
    lr, rl = lx + bw, rx          # inner edges of the two columns
    gap_c = (lr + rl) / 2.0

    # constructor -> IDLE
    initial(20.0, 33.5)
    edge([(20.0, 36.0), (20.0, top)])
    w0 = trig(25.5, 33.5, "ReplyTx()", ":32")

    # stall with no partial line: QUEUED -> IDLE over the top
    loop_y = 40.5
    drop_edge([(250.0, top), (250.0, loop_y), (88.0, loop_y), (88.0, top)])
    w = trig(169.0, 33.5, "\u2265 %d ms stall: drop all; no partial line, $k$ stays 0" % STALL_MS,
             ":117-121", ha="center")
    assert 169.0 - w / 2 >= 25.5 + w0 + 6.0, (w0, w)

    # IDLE <-> QUEUED
    edge([(lr, 62.0), (rl, 62.0)])
    w1 = trig(gap_c, 56.5, "send_line()", ":54-74", ha="center")
    edge([(rl, 72.0), (lr, 72.0)])
    w2 = trig(gap_c, 77.5, "queue drained", ":102-115", ha="center")
    assert max(w1, w2) <= (rl - lr) - 5.0, (w1, w2, rl - lr)

    # SEPARATOR OWED -> IDLE (left, up)
    edge([(20.0, bot), (20.0, top + bh)])
    trig(25.5, gap_m - 8.5, "$k$ reaches 0", ":93")
    T(25.5, gap_m, "mid_line_ = false", ha="left", color=C.SLATEDEEP)
    T(25.5, gap_m + 8.5, "QUEUED if lines wait", ha="left", color=C.SLATEDEEP)

    # QUEUED <-> MID-LINE (right column)
    xd, xu = rx + 14.0, rx + 28.0
    edge([(xd, top + bh), (xd, bot)])
    T(xd - 5.0, gap_m - 4.25, "write ends mid-line", ha="right")
    T(xd - 5.0, gap_m + 4.25, ":108", ha="right", color=C.SLATEDEEP)
    edge([(xu, bot), (xu, top + bh)])
    T(xu + 5.0, gap_m - 4.25, "write ends at '\\n'", ha="left")
    w = trig(xu + 5.0, gap_m + 4.25, "IDLE if empty", ":108")
    assert xu + 5.0 + max(w, C.text_width("write ends at '\\n'")) <= cx1 - 5.0, w

    # MID-LINE -> SEPARATOR OWED: a partial line is dropped
    drop_edge([(rl, bot + 19.0), (lr, bot + 19.0)])
    wa = trig(gap_c, bot + 3.5, "\u2265 %d ms stall" % STALL_MS, ":117-121", ha="center")
    wb = trig(gap_c, bot + 12.0, "or ring full", ":59-61", ha="center")
    wc = trig(gap_c, bot + 27.0, "latch $k$ = 3", ":132", ha="center")
    assert max(wa, wb, wc) <= (rl - lr) - 5.0, (wa, wb, wc)

    # ring sizing (static_assert, :29-30)
    trig(cx1 - 6.0, bot + 45.0, "%s B ring \u2265 2 \u00d7 (%s + 2) + 3 = %s B"
         % (C.fmt_int(CAPACITY), C.fmt_int(REPLY_MAX), C.fmt_int(RING_MIN)), ":29-30",
         ha="right")

    # ------------------------------------------------------------ host lane
    state(hx0, top, hx1 - hx0, bh, "host", "DIRTY", "_dirty_tx = True",
          "flush before next request  :367")
    state(hx0, bot, hx1 - hx0, bh, "host", "CLEAN", "_dirty_tx = False",
          "armed :370, cleared :401")
    xf, xe = hx0 + 9.0, hx1 - 6.0
    initial(xf, 33.5)
    edge([(xf, 36.0), (xf, top)])
    trig(xf + 5.5, 33.5, "port opened", ":213-214")
    edge([(xf, top + bh), (xf, bot)])
    w1 = trig(xf + 5.0, gap_m - 13.5, "_flush_dirty_tx()", ":300-356")
    w2 = trig(xf + 5.0, gap_m - 5.0, "exact V echo", ":326-334")
    assert xf + 5.0 + max(w1, w2) <= xe - 2.5, (w1, w2)
    edge([(xe, bot), (xe, top + bh)])
    w1 = trig(xe - 5.0, gap_m + 7.0, "HandError (\\x00)", ":390", ha="right")
    w2 = trig(xe - 5.0, gap_m + 15.5, "or LinkError", ":388", ha="right")
    assert xe - 5.0 - max(w1, w2) >= xf + 2.5, (w1, w2)

    # bytes on the wire
    yv = top + bh / 2.0
    wire([(hx0, yv), (cx1, yv)])
    T(xm, yv - 5.5, "\\x00\\nV <seq>\\n", color=C.COBALT)
    T(xm, yv + 5.5, "client.py:311", color=C.SLATEDEEP)
    ys = bot + bh / 2.0
    xw = xm - 1.0
    wire([(54.0, bot + bh), (54.0, bot + 53.0), (xw, bot + 53.0), (xw, ys), (hx0, ys)])
    T((xw + hx0) / 2.0, ys - 5.5, "\\0\\r\\n", color=C.COBALT)

    note = (("NUL voids a cut-off command:", C.INK),
            ("bad_byte_  controller.cpp:129-130", C.SLATEDEEP),
            ("reply \"ERR bad byte in line\"", C.SLATEDEEP),
            ("firmware.ino:99-104", C.SLATEDEEP))
    for i, (s, col) in enumerate(note):
        assert C.text_width(s) <= hx1 - hx0, s
        T(hx0, bot + 47.0 + 8.5 * i, s, ha="left", color=col)

    # ------------------------------------------------------- DTR session edges
    band_t, band_b = cb + 16.0, cb + 48.0
    edge([(110.0, cb), (110.0, band_t)])
    trig(105.0, cb + 8.0, "DTR falls", ":181", ha="right")
    edge([(170.0, band_t), (170.0, cb)])
    trig(175.0, cb + 8.0, "DTR rises: reader.reset(), RX kept", ":187-190")

    C.box(ax, cx0, Y(band_b), cx1 - cx0, band_b - band_t, fc=C.TINT, ec=C.SLATE, r=4.0,
          z=1.0)
    rows = (
        [("Disconnected (DTR low)", C.INK, "bold"), ("loop() returns before pump()", C.INK),
         ("firmware.ino:85", C.SLATEDEEP)],
        [("reader.discard(): reset, then \u2264 %d B stale RX dropped per pass" % PER_PASS,
          C.INK), (":182", C.SLATEDEEP)],
        [("drop_pending(): queue emptied; partial line latches $k$ = 3; owed $k$ kept", C.INK),
         (":40-44", C.SLATEDEEP)],
    )
    for i, parts in enumerate(rows):
        w = R(6.0, band_t + 7.5 + 8.5 * i, parts)[1]
        assert 6.0 + w <= cx1 - 6.0, (parts[0][0], w)

    C.honesty_note(ax, W - 4.0, Y((band_t + band_b) / 2.0),
                   "Host-verified logic; TinyUSB\ntiming & (c) durations illustrative.",
                   ha="right", va="center")

    # ------------------------------------------------------ credit strip
    cs = band_b + 13.0                 # credit-strip panel row
    T(1.5, cs, "c", size=8, weight="bold", ha="left")
    xl, xc, xt = 90.0, 125.0, 265.0    # last byte accepted, cmd_now, tx_now
    s60 = 90.0                         # 60 ms in points (illustrative scale)
    x_unc = xl + s60                   # deadline if handle() time were charged
    x_cr = xt + (s60 - (xc - xl))      # deadline as built (credit applied)
    blocked_ms = (xt - xc) / s60 * STALL_MS
    assert xc < x_unc < xt and 45.0 <= blocked_ms <= 400.0 and x_cr > xt

    T(xl - 3.0, cs + 12.5, "last byte accepted", ha="right", color=C.SLATEDEEP)
    trig(xc + 3.0, cs + 12.5, "cmd_now = now_ms()", ":163")
    trig(xt + 3.0, cs + 12.5, "tx_now = now_ms()", ":165")
    ht, hb = cs + 19.0, cs + 40.0
    C.box(ax, xc, Y(hb), xt - xc, hb - ht, fc=C.TINT, ec=C.SLATE, r=2.0, z=2.0)
    for s, yt, col in (("handle(\"C S\"): EEPROM.commit()", ht + 6.1, C.INK),
                       ("erase 45\u2013400 ms, comment bound", ht + 14.9, C.SLATEDEEP)):
        assert C.text_width(s) <= (xt - xc) - 7.0, s
        T((xc + xt) / 2.0, yt, s, color=col)
    w1 = trig(xt + 5.0, ht + 6.1, "send_line(reply_buf, tx_now, tx_now \u2212 cmd_now)", ":166")
    trig(xt + 5.0, ht + 14.9, "pump(sink, tx_now)", ":167")
    assert xt + 5.0 + w1 <= W - 1.0
    r1, r2 = cs + 57.0, cs + 77.0
    for x in (xl, xc, xt):
        ax.plot([x, x], [Y(ht), Y(r2 + 4.0)], color=C.SLATE, lw=C.LW_BOX, ls=(0, (1.2, 1.6)),
                zorder=1.5)

    def tick(x, yt):
        ax.plot([x, x], [Y(yt - 3.6), Y(yt + 3.6)], color=C.VERMILION, lw=1.1, ls="-",
                zorder=4, solid_capstyle="butt")

    def bar(x0, x1, yt, solid=True):
        if solid:
            ax.plot([x0, x1], [Y(yt), Y(yt)], color=C.SLATEDEEP, lw=1.6, ls="-", zorder=3,
                    solid_capstyle="butt")
        else:
            ax.plot([x0, x1], [Y(yt), Y(yt)], color=C.SLATE, lw=C.LW_BOX, zorder=3,
                    ls=(0, (2.4, 1.6)))

    T(84.0, r1, "if uncredited", ha="right")
    bar(xl, xt, r1)
    tick(x_unc, r1)
    T(x_unc, r1 - 9.0, "%d ms" % STALL_MS)
    ax.plot([xt], [Y(r1)], marker="x", ms=5.0, mew=1.1, ls="none", color=C.VERMILION,
            zorder=5)
    s = "refused write at tx_now would drop the queue, OK C S too"
    assert xt + 7.0 + C.layout_width(s) <= W - 3.0, s
    T(xt + 7.0, r1, s, ha="left")

    trig(84.0, r2, "as built", ":64-66", ha="right")
    bar(xl, xc, r2)
    bar(xc, xt, r2, solid=False)
    bar(xt, x_cr, r2)
    tick(x_cr, r2)
    T(x_cr + 6.0, r2, "drop only once $a$ + $b$ \u2265 %d ms" % STALL_MS, ha="left")
    T((xl + xc) / 2.0, r2 - 9.5, "a", style="italic")
    T((xc + xt) / 2.0, r2 - 9.5, "tx_now \u2212 cmd_now credited", color=C.SLATEDEEP)
    T((xt + x_cr) / 2.0, r2 - 9.5, "b", style="italic")
    trig(xl, cs + 90.0, "Queue empty at tx_now: send_line() restarts the clock there", ":62-63")
    assert Y(cs + 90.0) - 3.5 >= 3.0, "bottom margin"
    return fig


if __name__ == "__main__":
    C.finish(build, STEM)
