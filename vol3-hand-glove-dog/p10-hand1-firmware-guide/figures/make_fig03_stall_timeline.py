"""Figure 3: the hand1 timeout ladder and a stalled-host swimlane schematic.

Top: a logarithmic ruler of the firmware and host timing constants. Filled
markers are constants defined in code; hollow markers are bounds quoted in code
comments about the core stack (TinyUSB write(), flash erase, I2C), not
measurements. Bottom: one schematic episode built from the same constants. The
host stops reading and sending at 0 ms: the 10 ms tick keeps running, ReplyTx
drops its stalled queue at 60 ms and latches the \\0\\r\\n separator, the
command timeout turns the servo outputs off at the first tick past 300 ms, and
the host resynchronises when it resumes. The 10, 60 and 300 ms marks are to
scale; the 330 ms pause length is illustrative.

Every printed constant and code anchor is checked against `git show` of the
tkhand repository at dc9dab3 (read-only); no number is hand-entered.
"""

import math

import _common as C

STEM = "fig03_stall_timeline"
SHA = "dc9dab3"
TX = "firmware/src/serial_tx.hpp"
INO = "firmware/firmware.ino"
CPP = "firmware/src/controller.cpp"
CFG = "firmware/config.h"
CLI = "app/client.py"

# (line, substring) pairs for every anchor printed in the figure.
ANCHORS = {
    CFG: ((26, "#define COMMAND_TIMEOUT_MS 300"), (27, "#define WATCHDOG_MS 1000"),
          (30, "#define CONTROL_PERIOD_MS 10"), (39, "#define RAIL_LOW_PERIODS 3")),
    INO: ((17, "static const uint32_t I2C_TIMEOUT_MS = 10;"),
          (66, "Wire.setTimeout(I2C_TIMEOUT_MS, true);"),
          (73, "rp2040.wdt_begin(WATCHDOG_MS);"), (77, "rp2040.wdt_reset();"),
          (79, "if (now - last_tick_ms >= CONTROL_PERIOD_MS) {"),
          (81, "controller.tick(now);")),
    TX: ((5, "256-byte TX FIFO"), (5, "busy-waits for 1.0 s"),
         (7, "tripping the 1 s watchdog"),
         (26, "static const uint32_t STALL_TIMEOUT_MS = 60;"),
         (52, "45-400 ms C S flash erase or 10-20 ms I2C timeout"),
         (153, "45-400 ms C S flash erase or 10-20 ms I2C"),
         (86, "if (sep_pending_ > 0 && avail > 0) {"), (87, "{'\\0', '\\r', '\\n'}"),
         (117, "!made_progress && count_ > 0"), (117, ">= STALL_TIMEOUT_MS"),
         (119, "drop_oldest_line();"),
         (132, "if (mid_line_ && sep_pending_ == 0) sep_pending_ = 3;")),
    CPP: ((163, "void Controller::stop(const char *reason) {"),
          (166, "need_pose_ = true;"), (167, "out_.all_off();"),
          (183, "if (now_ms - last_cmd_ms_ > COMMAND_TIMEOUT_MS) {"),
          (184, "stop(\"timeout\");"), (287, "} else if (!enabled_ && need_pose_) {"),
          (290, "ERR send P first: after a stop E needs a new pose")),
    CLI: ((131, "SAVE_TIMEOUT_S = 1.0"),
          (195, "timeout_s: float = 0.05"),
          (311, "self._write_all(b\"\\x00\\nV \" + seq_bytes + b\"\\n\")"),
          (334, "self._dirty_tx = False"), (389, "if b\"\\x00\" in raw:"),
          (390, "raise HandError(")),
}

# Constants, as committed (each re-checked against the anchors above).
TICK_MS, I2C_MS, RAIL_PERIODS, READ_MS = 10, 10, 3, 50
STALL_MS, CMD_MS, WDT_MS, SAVE_MS = 60, 300, 1000, 1000
I2C_FAULT = (10, 20)        # serial_tx.hpp:52, comment bound
ERASE = (45, 400)           # serial_tx.hpp:52, comment bound
BUSY_WAIT_MS = 1000         # serial_tx.hpp:5, "busy-waits for 1.0 s"
FIFO_B = 256                # serial_tx.hpp:5, "256-byte TX FIFO"

# Ladder rows: (name, anchor, value or (lo, hi), filled).
LADDER = (
    ("control tick", "config.h:30", TICK_MS, True),
    ("I\u00b2C timeout", "firmware.ino:17", I2C_MS, True),
    ("rail-low stop, 3 ticks", "config.h:39", RAIL_PERIODS * TICK_MS, True),
    ("host read timeout", "client.py:195", READ_MS, True),
    ("ReplyTx stall drop", "serial_tx.hpp:26", STALL_MS, True),
    ("command timeout", "config.h:26", CMD_MS, True),
    ("RP2040 watchdog", "config.h:27", WDT_MS, True),
    ("cal. save timeout", "client.py:131", SAVE_MS, True),
    ("I\u00b2C timeout in handle()", "serial_tx.hpp:52", I2C_FAULT, False),
    ("cal. flash erase", "serial_tx.hpp:52", ERASE, False),
    ("write() busy-wait", "serial_tx.hpp:5", BUSY_WAIT_MS, False),
)

PAUSE_MS = 330.0            # illustrative: long enough for both deadlines to pass


def verify_sources():
    for path, exp in ANCHORS.items():
        C.check_source(SHA, path, exp)
    inv = C.load_json("fw_inventory.json")
    assert inv["sha"] == SHA and all(inv["firmware_identical_at"].values())
    # The ordering the ladder shows (section 4, eq. timeout_ladder).
    filled = [v for _, _, v, f in LADDER if f]
    assert filled == sorted(filled) and filled == [10, 10, 30, 50, 60, 300, 1000, 1000]
    assert TICK_MS < RAIL_PERIODS * TICK_MS < READ_MS < STALL_MS < CMD_MS < WDT_MS
    # The episode needs the pause to outlast the command timeout plus one tick.
    stop_ms = (CMD_MS // TICK_MS + 1) * TICK_MS
    assert stop_ms == 310 and stop_ms < PAUSE_MS
    return stop_ms


def build():
    stop_ms = verify_sources()
    fig, ax, W, H = C.canvas("text", 4.46)
    assert abs(W - 331.2) < 1e-6

    def Y(yt):
        return H - yt

    def T(x, yt, s, **kw):
        return C.label(ax, x, Y(yt), s, **kw)

    def R(x, yt, parts, ha="left", **kw):
        return C.rich(ax, x, Y(yt), parts, ha=ha, **kw)

    def hline(x0, x1, yt, **kw):
        ax.plot([x0, x1], [Y(yt), Y(yt)], **kw)

    def vline(x, yt0, yt1, **kw):
        ax.plot([x, x], [Y(yt0), Y(yt1)], **kw)

    grid = dict(color=C.GRID, lw=0.5, ls=(0, (2, 2)), zorder=0.5)
    axis = dict(color=C.SLATEDEEP, lw=0.6, ls="-", zorder=3, solid_capstyle="butt")

    # ============================================================ ladder (top)
    XL = 1.5                                # trim margin of the left column
    T(XL, 7.0, "a", size=8, weight="bold", ha="left")
    ax0, ax1 = 144.0, 326.0
    lo, hi = 5.0, 2000.0

    def LX(ms):
        return ax0 + (ax1 - ax0) * (math.log10(ms) - math.log10(lo)) \
            / (math.log10(hi) - math.log10(lo))

    pitch, gap = 9.0, 9.0
    rows_yt = []
    yt = 15.0
    for i, row in enumerate(LADDER):
        if i and LADDER[i - 1][3] and not row[3]:
            yt += gap
        rows_yt.append(yt)
        yt += pitch
    y_axis = rows_yt[-1] + 7.0

    # Pre-register direct-label callouts so row and decade grids break cleanly around them
    lbl_code = ("code constants", LX(300), rows_yt[2])
    lbl_comm = ("comment bounds", LX(195), rows_yt[8] - 4.5)
    direct_boxes = []
    for txt_d, cx_d, yr_d in (lbl_code, lbl_comm):
        tw_d = C.layout_width(txt_d)
        direct_boxes.append((cx_d - 0.5 * tw_d - 2.5, cx_d + 0.5 * tw_d + 2.5, yr_d))

    knock = list(direct_boxes)              # value-label & direct-label spans: (x0, x1, row yt)
    for (name, anchor, val, filled), yr in zip(LADDER, rows_yt):
        key = name == "ReplyTx stall drop"
        name_col = C.INK if filled else C.SLATEDEEP
        w = R(ax0 - 8.0, yr, [(name, name_col, "bold" if key else "normal"),
                              (anchor, C.SLATEDEEP)], ha="right")[1]
        assert ax0 - 8.0 - w >= 1.0, (name, w)
        col = C.VERMILION if key else C.INK
        if isinstance(val, tuple):
            a, b = LX(val[0]), LX(val[1])
            hline(a, b, yr, color=C.SLATE, lw=C.LW_SERIES, ls="-", zorder=3,
                  solid_capstyle="butt")
            ax.plot([a, b], [Y(yr), Y(yr)], ls="none", marker="o", ms=4.0, mew=0.9,
                    mfc=C.WHITE, mec=C.SLATE, zorder=4)
            text = u"%d\u2013%d ms" % val
            x_end = b
        elif filled:
            ax.plot([LX(val)], [Y(yr)], ls="none", marker="o", ms=4.4, mew=0,
                    color=col, zorder=4)
            text = "%s ms" % C.fmt_int(val)
            x_end = LX(val)
        else:
            ax.plot([LX(val)], [Y(yr)], ls="none", marker="o", ms=4.0, mew=0.9,
                    mfc=C.WHITE, mec=C.SLATE, zorder=4)
            text = "%s ms" % C.fmt_int(val)
            x_end = LX(val)
        tw = C.layout_width(text)
        if x_end + 4.5 + tw <= ax1 + 4.0:
            lx0 = x_end + 4.5
        else:
            lx0 = x_end - 4.5 - tw
        T(lx0, yr, text, ha="left")
        knock.append((lx0 - 2.5, lx0 + tw + 2.5, yr))
        # row guide stops short of both value label and any direct label on this row
        row_blocks = sorted([(lx0 - 2.5, lx0 + tw + 2.5)] +
                            [(x0_, x1_) for x0_, x1_, y_ in direct_boxes if abs(y_ - yr) < 1e-6])
        cur = ax0
        for b0, b1 in row_blocks:
            if b0 - cur > 1.0:
                hline(cur, b0, yr, **grid)
            cur = max(cur, b1)
        if ax1 - cur > 1.0:
            hline(cur, ax1, yr, **grid)

    # Direct labels for filled vs hollow marker groups (replaces top key)
    T(lbl_code[1], lbl_code[2], lbl_code[0], ha="center", color=C.SLATEDEEP)
    vline(LX(300), lbl_code[2] + 4.6, rows_yt[5] - 3.6, color=C.SLATEDEEP, lw=C.LW_LEADER,
          ls="-", zorder=3)
    T(lbl_comm[1], lbl_comm[2], lbl_comm[0], ha="center", color=C.SLATEDEEP)
    vline(LX(195), lbl_comm[2] + 4.6, rows_yt[9] - 1.4, color=C.SLATEDEEP, lw=C.LW_LEADER,
          ls="-", zorder=3)

    # decade grid, broken where a value label crosses it
    for ms in (10, 100, 1000):
        x = LX(ms)
        y0 = rows_yt[0] - 5.5
        for x0_, x1_, yr in sorted(knock, key=lambda k: k[2]):
            if x0_ <= x <= x1_:
                vline(x, y0, yr - 5.0, **grid)
                y0 = yr + 5.0
        vline(x, y0, y_axis, **grid)

    hline(ax0, ax1, y_axis, **axis)
    for k in range(0, 4):
        for m in range(1, 10):
            ms = m * 10 ** k
            if lo <= ms <= hi:
                major = m == 1
                vline(LX(ms), y_axis, y_axis + (3.0 if major else 1.8), color=C.SLATEDEEP,
                      lw=0.6 if major else 0.5, ls="-", zorder=3, solid_capstyle="butt")
    for ms in (10, 100, 1000):
        T(LX(ms), y_axis + 9.5, C.fmt_int(ms), color=C.SLATEDEEP)
    T((ax0 + ax1) / 2.0, y_axis + 19.0, "timeout (ms)", size=8.0)

    # ======================================================= swimlane (bottom)
    s_top = y_axis + 34.0
    T(XL, s_top, "b", size=8, weight="bold", ha="left")

    # lane labels (left column) and what each lane does once the host resumes
    # (right column); the timeline takes the width in between.
    LANES = (
        ("Host app", "client.py",
         ([("HandError on \\x00", C.INK), (":389-390", C.SLATEDEEP)],
          [("\\x00\\nV <seq>\\n resync", C.INK), (":311", C.SLATEDEEP)])),
        ("USB TX FIFO", "%d B" % FIFO_B, ([("prefix, then \\0\\r\\n", C.INK)],)),
        ("ReplyTx", "serial_tx.hpp",
         ([("\\0\\r\\n goes first", C.INK), (":86-100", C.SLATEDEEP)],)),
        ("loop()", "firmware.ino",
         ([("kept ticking", C.INK), (":79-81", C.SLATEDEEP)],
          [("watchdog fed each pass", C.INK), (":77", C.SLATEDEEP)])),
        ("Servos", "controller.cpp",
         ([("off until P, then E", C.INK), (":287-290", C.SLATEDEEP)],)),
    )

    def parts_width(parts, gap=3.2):
        return sum(C.layout_width(p[0]) for p in parts) + gap * (len(parts) - 1)

    w_lab = max(max(C.layout_width(a), C.layout_width(b)) for a, b, _ in LANES)
    w_out = max(parts_width(p) for _, _, out in LANES for p in out)
    tx0 = math.ceil(XL + w_lab + 5.0)
    xo = W - 1.0 - w_out                # outcome column
    tx1 = xo - 5.5

    def X(ms):
        return tx0 + (tx1 - tx0) * ms / PAUSE_MS

    y_glab = s_top + 12.0              # guide labels and column header
    pitch_l, bar_h = 22.0, 11.0
    lanes = [y_glab + 16.0 + pitch_l * i for i in range(5)]
    y_ax2 = lanes[-1] + bar_h / 2.0 + 6.0
    g_top = y_glab + 5.0

    # deadlines and the resume line
    T(X(STALL_MS), y_glab, "%d ms" % STALL_MS)
    T(X(CMD_MS), y_glab, "%d ms" % CMD_MS)
    vline(X(STALL_MS), g_top, y_ax2, color=C.VERMILION, lw=0.7, ls=(0, (3.0, 2.0)),
          zorder=1.2)
    vline(X(CMD_MS), g_top, y_ax2, color=C.SLATEDEEP, lw=0.7, ls=(0, (3.0, 2.0)),
          zorder=1.2)
    vline(tx1, g_top, y_ax2, color=C.SLATEDEEP, lw=0.6, ls="-", zorder=1.2)
    T(xo, y_glab, "after the host resumes", ha="left", weight="bold")

    def lane_label(i):
        name, src, out = LANES[i]
        T(XL, lanes[i] - 4.25, name, ha="left")
        T(XL, lanes[i] + 4.25, src, ha="left", color=C.SLATEDEEP)
        outcome(i, out)

    def bar(i, ms0, ms1, role=None, fc=None, ec=None, ls="-"):
        if role is not None:
            fc, ec = C.ROLE[role]
        x0, x1 = X(ms0), X(ms1)
        C.box(ax, x0, Y(lanes[i] + bar_h / 2.0), x1 - x0, bar_h, fc=fc, ec=ec, r=2.0,
              ls=ls, z=2.0)
        return x0, x1

    def outcome(i, lines):
        n = len(lines)
        for j, parts in enumerate(lines):
            yl = lanes[i] + (j - (n - 1) / 2.0) * 8.5
            w = R(xo, yl, parts)[1]
            assert xo + w <= W - 1.0 + 1e-6, (parts[0][0], w)

    def inbar(x, yt, parts, ha="left", room=None):
        w = R(x, yt, parts, ha=ha)[1]
        if room is not None:
            assert w <= room, (parts[0][0], w, room)
        return w

    # lane 1: host app
    lane_label(0)
    x0, x1 = bar(0, 0.0, PAUSE_MS, role="host")
    inbar(x0 + 4.0, lanes[0], [("paused: no reads, no commands; DTR stays high", C.INK)],
          room=x1 - x0 - 8.0)

    # lane 2: TinyUSB TX FIFO
    lane_label(1)
    x0, x1 = bar(1, 0.0, PAUSE_MS, role="neutral")
    inbar(x0 + 4.0, lanes[1], [("full: availableForWrite() = 0, holds a line prefix",
                                C.INK)], room=x1 - x0 - 8.0)

    # lane 3: ReplyTx
    lane_label(2)
    x0, x1 = bar(2, 0.0, STALL_MS, role="core")
    inbar((x0 + x1) / 2.0, lanes[2], [("mid-line", C.INK)], ha="center", room=x1 - x0 - 5.0)
    x0, x1 = bar(2, STALL_MS, PAUSE_MS, fc=C.WHITE, ec=C.SLATE, ls=(0, (2.4, 1.6)))
    inbar(x0 + 6.0, lanes[2], [("all dropped; k = 3 owed", C.INK),
                               (":117-121, :132", C.SLATEDEEP)], room=x1 - x0 - 9.0)
    # the stall deadline fires on the boundary: a vermilion tick, as in lane 5
    vline(X(STALL_MS), lanes[2] - bar_h / 2.0 - 1.5, lanes[2] + bar_h / 2.0 + 1.5,
          color=C.VERMILION, lw=C.LW_SERIES, ls="-", zorder=4, solid_capstyle="butt")

    # lane 4: loop() and the 10 ms tick
    lane_label(3)
    n_ticks = int(PAUSE_MS // TICK_MS)
    for k in range(n_ticks):             # the tick at the resume line is omitted
        ms = k * TICK_MS
        hit = ms == stop_ms
        half = 5.5 if hit else 4.0
        vline(X(ms), lanes[3] - half, lanes[3] + half,
              color=C.VERMILION if hit else C.INK, lw=C.LW_SERIES if hit else 0.6, ls="-",
              zorder=3, solid_capstyle="butt")

    # lane 5: servo outputs
    lane_label(4)
    x0, x1 = bar(4, 0.0, stop_ms, role="device")
    w1 = inbar(x0 + 4.0, lanes[4], [("outputs on", C.INK)])
    w2 = inbar(x1 - 4.0, lanes[4], [("stop(\"timeout\")", C.INK), (":183-184", C.SLATEDEEP)],
               ha="right")
    assert w1 + w2 + 8.0 + 6.0 <= x1 - x0, (w1, w2)
    bar(4, stop_ms, PAUSE_MS, fc=C.WHITE, ec=C.SLATE, ls=(0, (2.4, 1.6)))
    vline(X(stop_ms), lanes[4] - bar_h / 2.0 - 1.5, lanes[4] + bar_h / 2.0 + 1.5,
          color=C.VERMILION, lw=C.LW_SERIES, ls="-", zorder=4, solid_capstyle="butt")

    # time axis
    hline(X(0), X(PAUSE_MS), y_ax2, **axis)
    for ms in (0, 100, 200, 300):
        vline(X(ms), y_ax2, y_ax2 + 3.0, color=C.SLATEDEEP, lw=0.6, ls="-", zorder=3,
              solid_capstyle="butt")
        T(X(ms), y_ax2 + 9.5, "%d" % ms, color=C.SLATEDEEP)
    note_lines = ("Schematic of verified design", "constants, not a hardware",
                  "oscilloscope trace.")
    note_x0 = W - 4.0 - max(C.layout_width(s) for s in note_lines) - 2 * 0.38 * 7.0
    xlab = "time after the host pauses (ms)"
    xc = min((X(0) + X(PAUSE_MS)) / 2.0, note_x0 - 5.0 - C.layout_width(xlab, 8.0) / 2.0)
    assert xc - C.layout_width(xlab, 8.0) / 2.0 >= XL
    T(xc, y_ax2 + 19.5, xlab, size=8.0)
    C.honesty_note(ax, W - 4.0, Y(y_ax2 + 4.0), "\n".join(note_lines), ha="right", va="top")
    return fig


if __name__ == "__main__":
    C.finish(build, STEM)
