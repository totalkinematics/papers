"""fig04: the pre-write read-back queue (Monitor._reads) on a shared simulated clock.

Each lane is one register's queue, oldest entry first. A bar is a queue entry
(_PendingRead) from the READ_PARAM that created it until a reply pops it, it expires,
or the trace ends (open right end). F = the matching WRITE_PARAM has not left the
socket; T = it has. Amber dashed sub-rows are replies on their way; the amber arrow
is the reply popping the queue's oldest entry, because replies carry no sequence ID.

Lanes, top to bottom:
  (a) order of the six-frame _set_up_again() burst (order only, both registers)
  (b) the Round 21 skip at eaddb6e, reconstructed from the R21 Seat C probe
  (c) committed test V1B          (d) committed [F,T] (timeout patched to 2.0 s)
  (d') constructed [T,T] (0x8003)  (e) Seat B [T,F] reviewer probe
  (e') Seat C reordered probe      (f) committed stall test
Bottom: the comment at lowlevel/powerboard.py:2189-2192, verbatim, and the three
uncommitted fixes. Times are simulated clock values; no board has been connected.

Code anchors (lowlevel/powerboard.py at 14990fa5): READ_REPLY_TIMEOUT :64,
BENCH_REGEN_WINDOW :1517, _setup_frames :351-362, _PendingRead :1550-1557, _reads :1653,
_expire_reads :1701-1717 (called from poll() :2036), setup_pending :1720-1738,
_read_reply :2177-2208, _prepare_pre_write_read :2229-2239, _send_bench_baseline
:2241-2253, _set_up_again :2268-2296. At eaddb6e: the skip :2214-2215, the stall expiry :1725.
Tests (tests/test_powerboard_clamp.py at 14990fa5): R22Board :7613-7673, V1B :7711-7745,
[F,T] :7824-7855, [T,T] :7857-7872, stall :7874-7902.
Findings: R22-B-1 and R22-C-1 are council seats B and C of round 22.
"""

import math
import os
import re
import subprocess

import _p06_common as c

STEM = "fig04_prewrite_readback_timing"
W = 6.5
PB = "lowlevel/powerboard.py"
TPC = "tests/test_powerboard_clamp.py"
REP = "council-r%d-tk1-power-bom-docs-%s.md"
TEX = "sections/05_prewrite_readback_fifo.tex"
SHA = "14990fa5"

MARGIN = 0.05
LH = 0.118                         # line pitch at 7 pt (inches)
CAP = 0.0707                       # Inter cap height at 7 pt

LX0, LABEL_MAX = 0.08, 1.22        # lane-label column; lines end by 1.30
T_LO, T_HI = -0.09, 2.05           # plotted span, seconds after the lane's first entry


def X(t):
    """Inches from the left edge for t seconds after the lane's first queue entry."""
    return 1.56 + 1.74 * t


X_L, X_R = X(T_LO), X(T_HI)
TL_MAX = 5.17                      # timeline labels end here
EX0, EX1 = 5.25, 6.42              # end-state column
CHIP_PAD, CHIP_H = 0.05, 0.29
BH = 0.12                          # queue-entry bar height
LANE_H, LANE_A_H, HEAD_H = 0.375, 0.50, 0.20
PAD_IN = 0.04                      # in-bar text padding
OUT_GAP = 0.05                     # outside label distance from its mark
KNOCK_X, KNOCK_Y, KNOCK_MIN = 0.025, 0.02, 0.02
PROBE_LS = (0, (3.0, 1.6))
BROWNOUT_LS = (0, (4.0, 1.5, 1.0, 1.5))
GHOST_LS = (0, (1.0, 1.3))
FRAME_PAD, FRAME_GAP, FRAME_X0 = 0.03, 0.035, 1.40
BOX_Y0, BOX_GAP = 0.21, 0.10
PADX, PADT, PADB = 0.07, 0.06, 0.065
TITLE_GAP, ITEM_GAP = 0.03, 0.025
FOOTER_Y = 0.08

QUOTE = ("Evaluate distinct written targets oldest-to-newest (ending on the latest write) so if an "
         "earlier READ_PARAM was dropped on CAN (where replies carry no sequence ID), any overlapping "
         "write whose target differed from stored still records key_cycle_owed and state_file "
         "stays aligned with the newest written target.")
BOX_L_TITLE = "Assumption (lowlevel/powerboard.py:2189\u20132192, verbatim):"
BOX_R_TITLE = "Candidate repairs (none committed; Sec. 5.5)"
FIXES = (("Cand. 1:", "loss_sensitive flag; 4/5,000 \u2192 0 on (e), fails (e\u2032) & Regime A (9 viol.)"),
         ("Cand. 2:", "ambiguous flag; 0 viol. in Regime A, fails Regime B (12 benign warn)"),
         ("Cand. 3:", "target inheritance; 6/2,000 \u2192 0 on (e\u2032), 0 in Regime A, fails Regime B"),
         (r"$|Q_p|\:\leq\:1$:", "strict serialized: 0 viol. in Regimes A & B (142 disc., 1,639 zones)"))
FOOTER = ("Times are simulated clock values from committed tests at 14990fa5 and independent probes; "
          "no power board has been connected.")

REG = []    # (printed string, counts for the number check)
FIT = []    # layout problems found while drawing


def T(ax, x, y, s, nums=True, **kw):
    """Registered figure text (the number check reads every registered string)."""
    REG.append((s, nums))
    return c.txt(ax, x, y, s, **kw)


# ---------------------------------------------------------------------------
# Lane geometry: level 2 sits above level 1; replies run on two sub-rows under the floor
# ---------------------------------------------------------------------------
def lvl_y0(top, k):
    return top - (0.14 if k == 2 else 0.28)


def lvl_mid(top, k):
    return lvl_y0(top, k) + BH / 2.0


def floor_y(top):
    return top - 0.305


def row_y(top, k):
    return top - (0.33 if k == 1 else 0.355)


STYLES = {   # kind: (fill if T, fill if F, outline, outline style, text colour)
    "committed": (c.T45["cobalt"], c.PAPER, c.COBALT, "-", c.INK),
    "probe": (c.blend(c.COBALT, 0.25), c.PAPER, c.COBALT, PROBE_LS, c.INK),
    "recon": (c.PAPER, c.PAPER, c.SLATE, PROBE_LS, c.SLATEDEEP),
}


def bar(ax, kind, written, x0, x1, top, k, left=None, right=None, right_at=None,
        open_end=False):
    """A queue entry. open_end: still queued when the trace ends (no right edge)."""
    fill_t, fill_f, ec, ls, ink = STYLES[kind]
    fc = fill_t if written else fill_f
    y0 = lvl_y0(top, k)
    if open_end:
        c.rect(ax, x0, y0, x1 - x0, BH, fc=fc, ec="none", lw=0.0, z=3)
        c.line(ax, [x1, x0, x0, x1], [y0 + BH, y0 + BH, y0, y0], color=ec, lw=0.6, ls=ls, z=3.05)
    else:
        c.rect(ax, x0, y0, x1 - x0, BH, fc=fc, ec=ec, lw=0.6, ls=ls, z=3)
    ym = y0 + BH / 2.0
    used = 2.0 * PAD_IN
    if left:
        T(ax, x0 + PAD_IN, ym, left, color=ink, va="center", z=4)
        used += c.text_width(ax, left)
    if right:
        xr = right_at if right_at is not None else x1 - PAD_IN
        T(ax, xr, ym, right, color=ink, ha="right", va="center", z=4)
        used += c.text_width(ax, right) + (0.06 if left else 0.0) + (x1 - PAD_IN - xr)
    if (left or right) and used > (x1 - x0) + 1e-9:
        FIT.append("fig04: bar text %r / %r needs %.3f in; the bar is %.3f in"
                   % (left, right, used, x1 - x0))


def slot(ax, x0, w, top, k):
    """The read that the eaddb6e code skipped: an empty dashed entry."""
    c.rect(ax, x0, lvl_y0(top, k), w, BH, fc=c.PAPER, ec=c.SLATE, lw=0.6, ls=PROBE_LS, z=3)


def reply(ax, top, t_sent, t_arr, row, k, inflight=True):
    """Reply on its way (amber dashed sub-row), then the pop of the oldest entry."""
    xa, yr = X(t_arr), row_y(top, row)
    if inflight:
        c.line(ax, [X(t_sent), xa], [yr, yr], color=c.AMBER, lw=0.8, ls=c.dash("amber"), z=2.5)
    c.arrow(ax, [(xa, yr), (xa, lvl_y0(top, k))], color=c.AMBER, lw=0.7, head_pt=3.2, z=4)


def failed_write(ax, x_entry, top, k):
    """WRITE_PARAM that never left the socket (BusError / ENOBUFS)."""
    ax.plot([x_entry - 0.055], [lvl_mid(top, k)], ls="none", marker="x", ms=4.0,
            mec=c.VERMILION, mew=0.9, zorder=5)


def label(ax, x, top, k, s, ha="left"):
    T(ax, x, lvl_mid(top, k), s, va="center", ha=ha)
    x1 = x + c.text_width(ax, s) if ha == "left" else x
    if x1 > TL_MAX + 1e-9:
        FIT.append("fig04: label %r ends at %.3f in (limit %.2f)" % (s, x1, TL_MAX))


def lane_label(ax, top, lines):
    for j, s in enumerate(lines):
        bold = j == 0
        T(ax, LX0, top - 0.10 - j * LH, s, weight="bold" if bold else "normal",
          color=c.INK if bold else c.SLATEDEEP)
        w = c.text_width(ax, s, weight="bold" if bold else "normal")
        if w > LABEL_MAX + 1e-9:
            FIT.append("fig04: lane label %r is %.3f in (limit %.2f)" % (s, w, LABEL_MAX))


def end_chip(ax, top, kept, line1, line2, finding=None):
    """End state: green outline = obligation kept; vermilion dashed = obligation lost."""
    y1 = top - 0.04
    if kept:
        c.rect(ax, EX0, y1 - CHIP_H, EX1 - EX0, CHIP_H, fc=c.PAPER, ec=c.GREEN, lw=0.8, z=3)
    else:
        c.rect(ax, EX0, y1 - CHIP_H, EX1 - EX0, CHIP_H, fc=c.PAPER, ec=c.VERMILION, lw=0.8,
               ls=c.dash("vermilion"), z=3)
    xt, b1 = EX0 + CHIP_PAD, y1 - 0.055 - CAP
    T(ax, xt, b1, line1, weight="bold")
    end = xt + c.text_width(ax, line1, weight="bold")
    if finding:
        mx = end + 0.095
        c.finding(ax, mx, b1 + CAP / 2.0)
        T(ax, mx + 0.065, b1, finding, nums=False)
        end = mx + 0.065 + c.text_width(ax, finding)
    T(ax, xt, b1 - LH, line2, color=c.SLATEDEEP)
    end2 = xt + c.text_width(ax, line2)
    if max(end, end2) > EX1 - CHIP_PAD + 1e-9:
        FIT.append("fig04: end chip %r / %r ends at %.3f in" % (line1, line2, max(end, end2)))


def brownout_label(ax, top, s):
    label(ax, X(0.025) + 0.04, top, 2, s)


# ---------------------------------------------------------------------------
# Knockouts: rules stop short of any text they would cross
# ---------------------------------------------------------------------------
def text_boxes(fig):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    out = []
    for t in c._drawn_texts(fig):
        bb = t.get_window_extent(r)
        pad = 0.12 * bb.height
        out.append((bb.x0 / fig.dpi, (bb.y0 + pad) / fig.dpi, bb.x1 / fig.dpi,
                    (bb.y1 - pad) / fig.dpi))
    return out


def vrule(ax, x, y0, y1, boxes, **kw):
    gaps = []
    for bx0, by0, bx1, by1 in boxes:
        if bx0 - KNOCK_X < x < bx1 + KNOCK_X:
            lo, hi = by0 - KNOCK_Y, by1 + KNOCK_Y
            if hi > y0 and lo < y1:
                gaps.append((max(lo, y0), min(hi, y1)))
    gaps.sort()
    cur, n = y0, 0
    for lo, hi in gaps + [(y1, y1)]:
        if lo - cur >= KNOCK_MIN:
            c.line(ax, [x, x], [cur, lo], **kw)
            n += 1
        cur = max(cur, hi)
    return n


# ---------------------------------------------------------------------------
# Lanes
# ---------------------------------------------------------------------------
def lane_a(ax, top):
    lane_label(ax, top, ("(a) nominal burst", "_set_up_again()", "order only", "R read, W write"))
    frames = ("R 0x8003", "R 0x8001", "W 0x8003", "W 0x8001", "W 0x6004 = 1", "auto_report(True)")
    y0f, y1f = top - 0.43, top - 0.305
    x, cx = FRAME_X0, []
    for s in frames:
        w = c.text_width(ax, s) + 2.0 * FRAME_PAD
        c.rect(ax, x, y0f, w, y1f - y0f, fc=c.PAPER, ec=c.INK, lw=0.5, z=3)
        T(ax, x + w / 2.0, (y0f + y1f) / 2.0, s, ha="center", va="center", z=4)
        cx.append(x + w / 2.0)
        x += w + FRAME_GAP
    row_end = x - FRAME_GAP
    xr1 = row_end + 0.07
    xr2 = xr1 + 0.09
    bar(ax, "committed", False, cx[0], cx[2], top, 2, left="0x8003 E0 F")
    bar(ax, "committed", True, cx[2], xr2, top, 2, left="T: W 0x8003 left the socket")
    bar(ax, "committed", False, cx[1], cx[3], top, 1, left="0x8001 E0 F")
    bar(ax, "committed", True, cx[3], xr1, top, 1, left="T: W 0x8001 left the socket")
    # replies nest so no line crosses another: the outer reply pops the upper queue
    c.line(ax, [cx[0], cx[0], xr2], [y0f, top - 0.48, top - 0.48], color=c.AMBER, lw=0.8,
           ls=c.dash("amber"), z=2.5)
    c.arrow(ax, [(xr2, top - 0.48), (xr2, lvl_y0(top, 2))], color=c.AMBER, lw=0.7, head_pt=3.2, z=4)
    c.line(ax, [cx[1], cx[1], xr1], [y0f, top - 0.455, top - 0.455], color=c.AMBER, lw=0.8,
           ls=c.dash("amber"), z=2.5)
    c.arrow(ax, [(xr1, top - 0.455), (xr1, lvl_y0(top, 1))], color=c.AMBER, lw=0.7, head_pt=3.2,
            z=4)
    xn = xr2 + 0.08
    for k, s in ((2, "each reply pops its"), (1, "queue\u2019s oldest entry")):
        T(ax, xn, lvl_mid(top, k), s, va="center", color=c.SLATEDEEP)
        if xn + c.text_width(ax, s) > EX1 + 1e-9:
            FIT.append("fig04: lane (a) note %r runs past %.2f in" % (s, EX1))
    if row_end > TL_MAX + 0.05:
        FIT.append("fig04: lane (a) frame row ends at %.3f in" % row_end)
    return cx


def lane_b(ax, top):
    lane_label(ax, top, ("(b) skip @eaddb6e", "reconstruction", "t = 0 at 10.00 s"))
    bar(ax, "recon", True, X(0.0), X(0.85), top, 1, left="E0 T", right="20.0 A: agrees")
    reply(ax, top, 0.0, 0.85, 1, 1)
    brownout_label(ax, top, "brownout: 80.0 A")
    slot(ax, X(0.80), 0.20, top, 2)
    label(ax, X(0.80) + 0.20 + 0.04, top, 2, "read skipped; W 20 A over 80 A, blind")
    end_chip(ax, top, False, "blind overwrite", "39/200 probe seeds")


def lane_c(ax, top):
    lane_label(ax, top, ("(c) V1B", "committed test", "t = 0 at 10.00 s"))
    bar(ax, "committed", True, X(0.0), X(0.85), top, 1, left="E0 T", right="20.0 A: agrees")
    bar(ax, "committed", True, X(0.80), X(1.20), top, 2, left="E1 T")
    reply(ax, top, 0.0, 0.85, 1, 1)
    reply(ax, top, 0.80, 1.20, 2, 2)
    brownout_label(ax, top, "brownout: 60.0 V / 80.0 A")
    label(ax, X(1.20) + OUT_GAP, top, 2, "80.0 A \u2260 20 A: owed")
    end_chip(ax, top, True, "obligation kept", "owed 80 A, 60.0 V")


def lane_d(ax, top):
    lane_label(ax, top, ("(d) [F,T]", "committed, 2.0 s timeout", "t = 0 at 5.00 s"))
    failed_write(ax, X(0.0), top, 1)
    bar(ax, "committed", False, X(0.0), X(1.05), top, 1, left="E0 F \u00b7 BusError, reply dropped")
    bar(ax, "committed", True, X(1.00), X_R, top, 2, left="E1 T, retry, stays queued",
        open_end=True)
    reply(ax, top, 1.00, 1.05, 1, 1)
    label(ax, X(1.05) + OUT_GAP, top, 1, "80 A pops E0, checks E1: owed")
    end_chip(ax, top, True, "obligation kept", "owed 80 A, file: trip")


def lane_d2(ax, top):
    lane_label(ax, top, ("(d\u2032) [T,T], 0x8003", "committed, constructed", "t = 0 at 5.00 s"))
    bar(ax, "committed", True, X(0.0), X(1.05), top, 1, left="E0 T, wants 48.0 V")
    bar(ax, "committed", True, X(1.00), X_R, top, 2, left="E1 T, wants 50.4 V, stays queued",
        open_end=True)
    reply(ax, top, None, 1.05, 2, 1, inflight=False)      # reply injected by the test
    label(ax, X(1.05) + OUT_GAP, top, 1, "48.0 V pops E0, checks E1: owed")
    end_chip(ax, top, True, "obligation kept", "file wants 50.4 V")


def enobufs(ax, top):
    failed_write(ax, X(0.80), top, 2)
    label(ax, X(0.80) - 0.055 - 0.028 - OUT_GAP, top, 2, "ENOBUFS", ha="right")


def lane_e(ax, top):
    lane_label(ax, top, ("(e) [T,F] drop", "probe trace (e)", "t = 0 at 5.00 s"))
    bar(ax, "probe", True, X(0.0), X(0.85), top, 1, left="E0 T, reply dropped")
    enobufs(ax, top)
    bar(ax, "probe", False, X(0.80), X(1.80), top, 2, left="E1 F", right="expires silently")
    reply(ax, top, 0.80, 0.85, 1, 1)
    label(ax, X(0.85) + OUT_GAP, top, 1, "E1\u2019s 20.0 A reply pops E0: clean")
    end_chip(ax, top, False, "silent loss", "four indicators empty", finding="O1")


def lane_e2(ax, top):
    lane_label(ax, top, ("(e\u2032) [T,F] reordered", "probe trace (e\u2032)", "t = 0 at 5.00 s"))
    bar(ax, "probe", True, X(0.0), X(0.85), top, 1, left="E0 T")
    enobufs(ax, top)
    bar(ax, "probe", False, X(0.80), X(0.90), top, 2, left="F")
    reply(ax, top, 0.80, 0.85, 1, 1)
    reply(ax, top, 0.0, 0.90, 2, 2)
    label(ax, X(0.90) + OUT_GAP, top, 1, "E1\u2019s 20.0 A reply pops E0: clean")
    label(ax, X(0.90) + OUT_GAP, top, 2, "E0\u2019s 80.0 A reply pops E1: discarded")
    end_chip(ax, top, False, "silent loss", "zero dropped frames", finding="O1")


def lane_f(ax, top):
    lane_label(ax, top, ("(f) stall", "committed test", "t = 0 at 8.50 s"))
    bar(ax, "committed", True, X(0.0), X(1.30), top, 2, left="E0 T",
        right="@eaddb6e expired it here", right_at=X(1.0) - 0.04)
    y0 = lvl_y0(top, 2)
    c.line(ax, [X(1.0), X(1.0)], [y0 - 0.015, y0 + BH + 0.015], color=c.SLATE, lw=0.8,
           ls=GHOST_LS, z=4.5)
    reply(ax, top, 0.0, 1.30, 2, 2)
    calls = [round(0.1 * i, 1) for i in range(1, 14)]          # 8.6 s .. 9.8 s
    ax.plot([X(t) for t in calls], [floor_y(top)] * len(calls), ls="none", marker="o", ms=2.0,
            mfc=c.INK, mec=c.INK, mew=0.0, zorder=5)
    label(ax, X(0.1), top, 1, "%d board_block() / report() calls, no poll()" % len(calls))
    label(ax, X(1.30) + OUT_GAP, top, 1, "poll() drains 80.0 A: owed")
    end_chip(ax, top, True, "obligation kept", "board_block() = owed")
    return len(calls)


# ---------------------------------------------------------------------------
# Axis, header and the bottom callouts
# ---------------------------------------------------------------------------
def axis(ax, y):
    c.line(ax, [X_L, X_R], [y, y], color=c.SLATEDEEP, lw=c.LW_AXIS, z=2)
    for i in range(0, 21):
        t = i / 10.0
        major = i % 5 == 0
        c.line(ax, [X(t), X(t)], [y, y - (0.04 if major else 0.022)], color=c.SLATEDEEP,
               lw=c.LW_AXIS, z=2)
        if major:
            T(ax, X(t), y - 0.145, "0" if i == 0 else "%.1f" % t, nums=False, size=c.FS_TICK,
              color=c.SLATEDEEP, ha="center")
    T(ax, X(1.0), y - 0.275, "time since the lane\u2019s first queue entry (s)", size=c.FS_LABEL,
      ha="center")


def header(ax, y0):
    b = y0 + 0.06
    T(ax, LX0, b, "0x8001 queue unless noted", color=c.SLATEDEEP)
    T(ax, X(0.8) - 0.04, b, "0.8 s bench regen window", ha="right")
    T(ax, X(1.0) + 0.04, b, "1.0 s READ_REPLY_TIMEOUT")
    T(ax, EX0, b, "end state", weight="bold")
    if X(1.0) + 0.04 + c.text_width(ax, "1.0 s READ_REPLY_TIMEOUT") > EX0 - 0.08:
        FIT.append("fig04: header runs into the end-state column")


def _fix_parts(lead, rest):
    return [(lead, {"weight": "bold"}), (rest, {})]


def rich_line_count(ax, parts, max_w, cache):
    """Line count of c.rich_para for these parts (same greedy rule)."""
    def width(s, o):
        key = (s, o.get("weight", "normal"))
        if key not in cache:
            cache[key] = c.text_width(ax, s, weight=o.get("weight", "normal"))
        return cache[key]

    def space(o):
        return width("x x", o) - width("xx", o)

    n, cur, cur_w = 0, 0, 0.0
    for s, o in parts:
        for word in s.split():
            ww = width(word, o)
            add = ww if not cur else space(o) + ww
            if cur and cur_w + add > max_w:
                n += 1
                cur, cur_w, add = 0, 0.0, ww
            cur += 1
            cur_w += add
    return n + (1 if cur else 0)


def box_height(blocks):
    """Box height for a bold title and blocks of n lines (first gap TITLE_GAP, then ITEM_GAP)."""
    h = PADT + CAP
    for j, n in enumerate(blocks):
        h += LH + (TITLE_GAP if j == 0 else ITEM_GAP) + (n - 1) * LH
    return h + PADB


def balance(ax):
    """Split 6.24 in between the two callouts so the taller one is as short as possible."""
    total = (W - 0.08 - LX0) - BOX_GAP
    t_l = c.text_width(ax, BOX_L_TITLE, weight="bold")
    t_r = c.text_width(ax, BOX_R_TITLE, weight="bold")
    body = "\u201c" + QUOTE + "\u201d"
    cache, best = {}, None
    for j in range(0, 111):
        wr = 2.00 + 0.02 * j
        wl = total - wr
        if wl - 2 * PADX < t_l or wr - 2 * PADX < t_r:
            continue
        n_l = len(c.wrap_lines(ax, body, wl - 2 * PADX))
        n_r = [rich_line_count(ax, _fix_parts(a, b), wr - 2 * PADX, cache) for a, b in FIXES]
        hl, hr = box_height([n_l]), box_height(n_r)
        key = (round(max(hl, hr), 4), round(abs(hl - hr), 4), -wl)
        if best is None or key < best[0]:
            best = (key, wl, wr, hl, hr)
    if best is None:
        raise c.P06FigureError("fig04: no callout split fits both titles")
    return best[1], best[2], best[3], best[4]


def callouts(ax, wl, wr, hl, hr):
    h = max(hl, hr)
    xl, xr = LX0, LX0 + wl + BOX_GAP
    top = BOX_Y0 + h
    b0 = top - PADT - CAP
    # Top-align each box to its snug height if they differ by more than one line pitch.
    h_draw_l = hl if h - hl > LH else h
    h_draw_r = hr if h - hr > LH else h
    c.rect(ax, xl, top - h_draw_l, wl, h_draw_l, fc=c.PAPER, ec=c.INK, lw=c.LW_BOX, z=2)
    T(ax, xl + PADX, b0, BOX_L_TITLE, weight="bold")
    lines = c.wrap_lines(ax, "\u201c" + QUOTE + "\u201d", wl - 2 * PADX)
    for j, s in enumerate(lines):
        T(ax, xl + PADX, b0 - LH - TITLE_GAP - j * LH, s)
    c.rect(ax, xr, top - h_draw_r, wr, h_draw_r, fc=c.PAPER, ec=c.INK, lw=c.LW_BOX, z=2)
    T(ax, xr + PADX, b0, BOX_R_TITLE, weight="bold")
    y = b0 - LH - TITLE_GAP
    last = y
    for lead, rest in FIXES:
        REG.append((lead + " " + rest, True))
        last = c.rich_para(ax, xr + PADX, y, _fix_parts(lead, rest), wr - 2 * PADX)
        y = last - LH - ITEM_GAP
    if b0 - LH - TITLE_GAP - (len(lines) - 1) * LH - PADB < top - h_draw_l - 1e-6:
        FIT.append("fig04: left callout text runs below its box")
    if last - PADB < top - h_draw_r - 1e-6:
        FIT.append("fig04: right callout text runs below its box")
    return len(lines)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def margin_problems(fig, ax):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    dpi = fig.dpi
    fw, fh = fig.get_size_inches()
    probs = []

    def check(what, bb):
        m = min(bb.x0 / dpi, bb.y0 / dpi, fw - bb.x1 / dpi, fh - bb.y1 / dpi)
        if m < MARGIN - 1e-9:
            probs.append("fig04: %s is %.3f in from the canvas edge" % (what, m))

    for t in c._drawn_texts(fig):
        check("text %r" % t.get_text(), t.get_window_extent(r))
    for p in ax.patches:
        check("patch at %s" % (p.get_window_extent(r).bounds,), p.get_window_extent(r))
    for ln in ax.lines:
        check("line", ln.get_window_extent(r))
    return probs


NUM_RE = re.compile(r"(?<![\w.\-])(0x[0-9A-Fa-f]+|\d+(?:\.\d+)?)(?![\w.])")
MUSTS = ("0.8 s", "1.0 s", "39/200", "O1", "2189\u20132192", "13 ", "20.0 A",
         "80.0 A", "48.0 V", "50.4 V", "ENOBUFS", "BusError", "[F,T]", "[T,T]", "[T,F]", "V1B",
         "@eaddb6e", "14990fa5", "4/5,000", "6/2,000", "READ_REPLY_TIMEOUT", "2.0 s timeout",
         "142 disc.", "1,639 zones")


def printed_numbers():
    nums = set()
    for s, counted in REG:
        if counted:
            nums.update(NUM_RE.findall(s))
    return nums


def self_check():
    """Each printed number must appear in a provenance value; the caption's claims must print."""
    vals = " | ".join("%s %s" % (q, v) for q, v, _l, _a in META["provenance"])
    missing = sorted(n for n in printed_numbers()
                     if not re.search(r"(?<![\w.])%s(?![\w])" % re.escape(n), vals))
    if missing:
        raise c.P06FigureError("fig04: printed numbers without provenance rows: %s" % missing)
    flat = " | ".join(s for s, _n in REG)
    absent = [m for m in MUSTS if m not in flat]
    if absent:
        raise c.P06FigureError("fig04: the figure does not print %s" % absent)
    return len(printed_numbers())


def verify_against_tex():
    """The caption's numbers and names must be in section 05 when it is reachable."""
    path = os.path.normpath(os.path.join(c.HERE, "..", TEX))
    if not os.path.isfile(path):
        return "section 05 not reachable; frozen text used"
    with open(path, encoding="utf-8") as fh:
        tex = fh.read().replace("\\nobreakdash--", "--")
    want = ("\\tkqty{0.8}{\\second}", "READ\\_REPLY\\_TIMEOUT", "39 of 200",
            "7711--7745", "7824--7855", "7874--7902", "2187--2188",
            "\\tkqty{9.80}{\\second}", "14990fa5", "\\tkqty{48.0}{\\volt}", "\\tkqty{50.4}{\\volt}",
            "\\tkqty{5.85}{\\second}", "\\tkqty{5.90}{\\second}", "\\tkqty{6.80}{\\second}",
            "\\tkqty{11.20}{\\second}", "\\tkqty{8.50}{\\second}",
            "4/5,000", "6/2,000", "ENOBUFS", "142", "1639", "2221",
            "\\tkqty{2.0}{\\second}", "\\tkqty{20.0}{\\ampere}", "\\tkqty{80.0}{\\ampere}")
    absent = [w for w in want if w not in tex]
    if absent:
        raise c.P06FigureError("fig04: section 05 no longer contains %s" % absent)
    return "caption and section 05 carry all %d checked strings" % len(want)


def verify_quote():
    """Optional: re-read the quoted comment from a robot checkout named by P06_ROBOT_REPO."""
    repo = os.environ.get("P06_ROBOT_REPO")
    if not repo:
        return "quote frozen (set P06_ROBOT_REPO to re-read it at %s)" % SHA
    src = subprocess.run(["git", "--no-optional-locks", "-C", repo, "show", "%s:%s" % (SHA, PB)],
                         capture_output=True, text=True, check=True).stdout.splitlines()
    got = " ".join(ln.strip().lstrip("#").strip() for ln in src[2188:2192]).replace("`", "")
    if got != QUOTE:
        raise c.P06FigureError("fig04: %s:2189-2192 at %s is now %r" % (PB, SHA, got))
    return "quote matches %s:2189-2192 at %s" % (PB, SHA)


META = {
    "stem": STEM,
    "width": "wide",
    "height_in": None,             # set by main() from the callout heights
    "design_height_in": 4.33,
    "height_note": "taller than the 3:2 design height: eight lanes keep 0.12 in bars, two reply "
                   "sub-rows and 7 pt text, and the two callouts sit under the time axis",
    "tex": TEX + ":11-18 (figure*, \\tkwidegraphic; caption :14-16)",
    "sources": [PB + "@14990fa5", PB + "@eaddb6e", TPC + "@14990fa5", TEX,
                REP % (22, "carbon"), REP % (22, "neon"), REP % (22, "opus"),
                REP % (21, "neon"), REP % (21, "opus")],
    "provenance": [
        ("READ_REPLY_TIMEOUT", "1.0 s", "committed-code", PB + ":64"),
        ("BENCH_REGEN_WINDOW", "0.8 s", "committed-code", PB + ":1517"),
        ("_setup_frames() writes", "W 0x8003, W 0x8001, W 0x6004 = 1, auto_report(True)",
         "committed-code", PB + ":351-362"),
        ("_set_up_again() reads both registers before the burst", "R 0x8003, R 0x8001 "
         "(targets 0x8003, 0x8001)", "committed-code", PB + ":2268-2291 (:2289-2290)"),
        ("_PendingRead fields", "wanted, sent_at, written", "committed-code", PB + ":1550-1557"),
        ("Monitor._reads", "one deque per register, oldest entry first", "committed-code",
         PB + ":1653"),
        ("_prepare_pre_write_read()", "always sends READ_PARAM and appends an F entry",
         "committed-code", PB + ":2229-2239"),
        ("T after the baseline 0x8001 write leaves the socket", "pending_trip.written = True",
         "committed-code", PB + ":2252-2253"),
        ("T after each re-setup write leaves the socket", "pending_reads[idx].written = True",
         "committed-code", PB + ":2293-2296"),
        ("each reply pops the oldest entry", "queue.popleft()", "committed-code", PB + ":2183"),
        ("reply with no written entry left", "return without a record (discarded)",
         "committed-code", PB + ":2186-2188"),
        ("bottom-left callout", "lowlevel/powerboard.py:2189\u20132192 quoted verbatim",
         "committed-code", PB + ":2189-2192"),
        ("_expire_reads()", "pops head entries at READ_REPLY_TIMEOUT; an F entry sets nothing",
         "committed-code", PB + ":1701-1717"),
        ("expiry runs only in poll()", "after the received replies are handled",
         "committed-code", PB + ":1876, :2036"),
        ("setup_pending at 14990fa5", "no expiry", "committed-code", PB + ":1720-1738"),
        ("second read skipped at eaddb6e", "if param in self._reads: return", "committed-code",
         PB + "@eaddb6e:2214-2215"),
        ("eaddb6e docstring", "'always caught'", "committed-code", PB + "@eaddb6e:2208-2213"),
        ("stall expiry at eaddb6e", "setup_pending called _expire_reads(self._now())",
         "committed-code", PB + "@eaddb6e:1725"),
        ("R22Board test double", "replies carry the register value at send time; defaults "
         "clamp 48.0, trip 20.0; drop, delay, hold and ENOBUFS hooks", "committed-test",
         TPC + ":7613-7673"),
        ("V1B trip", "overcurrent = 20.0 (20 A)", "committed-test", TPC + ":7718"),
        ("V1B first entry", "now = 10.0 (t = 0 at 10.00 s)", "committed-test", TPC + ":7724"),
        ("V1B first reply", "20.0 A, delayed to 10.85 (t = 0.85)", "committed-test",
         TPC + ":7723"),
        ("V1B brownout", "board falls back to 60.0 V / 80.0 A", "committed-test",
         TPC + ":7727-7728"),
        ("V1B re-setup", "10.80 (t = 0.80); second reply 80.0 A delayed to 11.20 (t = 1.20)",
         "committed-test", TPC + ":7733-7734"),
        ("V1B read times", "[10.0, 10.8]", "committed-test", TPC + ":7737"),
        ("V1B polls", "10.85, 11.05, 11.20", "committed-test", TPC + ":7738-7741"),
        ("V1B end state", "key_cycle_owed names 80 A and 60.0 V; readback_lost None; state "
         "file {clamp, trip}; board_block set", "committed-test", TPC + ":7742-7745"),
        ("[F,T] timeout", "READ_REPLY_TIMEOUT patched to 2.0 s", "committed-test", TPC + ":7826"),
        ("[F,T] board", "R22Board(trip=80.0): 80.0 A replies", "committed-test", TPC + ":7828"),
        ("[F,T] first entry", "now = 5.0 (t = 0 at 5.00 s); reply dropped; BusError on the "
         "write, so E0 F", "committed-test", TPC + ":7838"),
        ("[F,T] retry entry", "hold_all_reads; now = 6.0 (t = 1.00); E1 T", "committed-test",
         TPC + ":7843"),
        ("[F,T] poll", "held 80.0 A reply polled at 6.05 (t = 1.05): pops E0, checks E1; owed "
         "'80 A'", "committed-test", TPC + ":7849-7853"),
        ("[F,T] end", "state file has trip; E1 stays queued", "committed-test",
         TPC + ":7854-7855"),
        ("[T,T] queue (0x8003)", "48.0 V @ 5.00 T, 50.4 V @ 6.00 T, built directly",
         "committed-test", TPC + ":7865-7866"),
        ("[T,T] reply", "48.0 V reply injected with no read, polled at 6.05: owed 48.0 V and "
         "50.4 V; file clamp wants 50.4", "committed-test", TPC + ":7867-7872"),
        ("stall board", "R22Board(clamp=60.0, trip=80.0)", "committed-test", TPC + ":7876"),
        ("stall start", "now = 8.5 (t = 0 at 8.50 s), both replies already received",
         "committed-test", TPC + ":7885"),
        ("stall calls", "13 board_block()/report() calls, 8.6 s to 9.8 s, no poll()",
         "committed-test", TPC + ":7891-7896"),
        ("stall drain", "poll() at 9.8 s (t = 1.30) handles 80.0 A: owed; board_block() = owed",
         "committed-test", TPC + ":7898-7902"),
        ("(b) R21 Seat C V1B_DELAYED probe", "39/200 BENCH seeds: W 20 A over 80 A with the "
         "read skipped, reply 20.0 A agrees", "reviewer-probe", REP % (21, "neon") + ":31-65"),
        ("(f) stall expiry ghost at eaddb6e", "expired at 1.0 s by setup_pending",
         "reviewer-probe", REP % (21, "opus") + ":49, :74-80"),
        ("(e) Seat B [T,F] trace", "E0 at 5.0 (reply dropped); re-setup 5.80 with ENOBUFS on "
         "the 0x8001 write; 20.0 A reply at 5.85 pops E0 clean; E1 F expires at 6.80 (t = 1.80); "
         "four indicators empty", "reviewer-probe", REP % (22, "carbon") + ":26-74"),
        ("Candidate 1 (loss_sensitive)", "silent losses 4/5,000 -> 0 on (e); fails (e') & Regime A (9 viol.)",
         "reviewer-probe", REP % (22, "carbon") + ":74; figures/verify_fifo_bmc.py"),
        ("(e\u2032) reordered trace", "E1's 20.0 A reply at 5.85 pops E0; E0's 80.0 A "
         "reply at 5.90 pops E1 (F) and is discarded; zero dropped frames", "reviewer-probe",
         REP % (22, "neon") + ":42-45"),
        ("Candidate 3 (target inheritance)", "false cleans 6/2,000 -> 0 on (e'); 0 viol. in Regime A, fails Regime B (9 viol.)",
         "reviewer-probe", REP % (22, "neon") + ":47, :49-65; figures/verify_fifo_bmc.py"),
        ("Candidate 2 (ambiguous flag)", "0 viol. in Regime A, fails Regime B (9 viol., 12 benign warn)",
         "reviewer-probe", REP % (22, "opus") + ":55-108; figures/verify_fifo_bmc.py"),
        ("Strict serialized (|Q_p| <= 1)", "0 viol. in Regimes A & B (142 disc. states, 1,639 Regime-A zones, 2,221 Regime-B zones; Sec. 5.5)",
         "author-check", "figures/verify_fifo_bmc.py; " + TEX + " (Table 2)"),
        ("R22-B-1, R22-C-1", "open findings (major): silent obligation loss", "reviewer-probe",
         REP % (22, "carbon") + ", " + REP % (22, "neon")),
        ("lane origins", "t = 0 at 10.00 s (b, c), 5.00 s (d to e\u2032), 8.50 s (f)",
         "author-check", TPC + ":7724, :7838, :7885"),
        ("(b) drawing", "reconstruction of the eaddb6e path on the V1B clock", "author-check",
         PB + "@eaddb6e:2214-2215"),
        ("brownout mark", "drawn at t = 0.025, between the 10.00 and 10.05 polls",
         "author-check", TPC + ":7724-7729"),
    ],
    "flags": [
        "Height is set from the callouts (about 4.8 in) against the 4.33 in design height: "
        "eight lanes keep 0.12 in bars, two reply sub-rows and 7 pt text.",
        "Queue entries are drawn as lifeline bars instead of the plan's per-event chip rows, "
        "which collided at 7 pt; reply-window bands were dropped because no key or caption "
        "explains them.",
        "Per-event absolute times are replaced by one origin per lane (printed under the lane "
        "name) and a shared relative axis.",
        "Lane (b) is an author-check reconstruction of the eaddb6e path from the Round 21 Seat C "
        "V1B_DELAYED probe; eaddb6e already had _PendingRead.written.",
        "Lanes (b)-(f) show only the 0x8001 queue except (d') (0x8003); lane (a) shows both. "
        "The 0x8003 results (60.0 V) appear only in the end chips.",
        "The brownout is drawn at t = 0.025, between the 10.00 and 10.05 polls; the R21 probe "
        "says 'during the 0.8 s confirm'.",
        "(d') runs under the 2.0 s patch with a reply the test injects, so it has no in-flight "
        "line.",
        "The plan cites the Seat C fix as neon :65; it spans council-r22-...-neon.md:49-65.",
        "Section 05 cites the stall drain as :1721-1725, a docstring; the drain is poll() "
        "(:1876) and its expiry call (:2036).",
        "The plan's 'also compared' continuations are written as text on the lanes.",
        "The retry burst after 6.80 in (e) is not drawn.",
        "Seat A's fifo_probe4 case (c) (ENOBUFS on W 0x8003) is not drawn; (e) follows Seat B "
        "(ENOBUFS on W 0x8001).",
        "Pop arrows are 0.7 pt rather than the plan's 0.4 pt so they read at print size.",
        "Probe T bars use a 25 % cobalt tint and a dashed outline so probes never look committed.",
        "The (b) end chip is vermilion ('blind overwrite') rather than the plan's grey "
        "'no record'.",
        "In (f) the entry sits on the upper level so the 13 call dots sit under their label; the "
        "13th call and the poll share t = 1.30, so the pop arrow passes the last dot.",
        "In (d) and (d') the retry entry E1 is drawn with an open right end: it is still queued "
        "when the test ends.",
        "13_appendices.tex:11 promises figures/*.provenance.json sidecars; provenance lives in "
        "figure_manifest.json (gen_figures.py --sidecars writes them on request).",
    ],
}


def main():
    del REG[:]
    del FIT[:]
    note_tex = verify_against_tex()
    note_quote = verify_quote()
    rc_math = {
        "mathtext.fontset": "custom",
        "mathtext.rm": "Inter",
        "mathtext.it": "Inter:italic",
        "mathtext.bf": "Inter:bold",
        "mathtext.cal": "Inter:italic",
        "mathtext.tt": "Inter",
        "mathtext.sf": "Inter",
    }
    with c.plt.rc_context(rc_math):
        m_fig, m_ax = c.canvas("wide", 2.0)
        wl, wr, hl, hr = balance(m_ax)
        box_h = max(hl, hr)
        c.plt.close(m_fig)

        y_axis = BOX_Y0 + box_h + 0.34
        lane_b_top = y_axis + 0.02 + 7 * LANE_H
        lane_a_top = lane_b_top + HEAD_H + LANE_A_H
        H = math.ceil((lane_a_top + 0.06) * 100.0 - 1e-6) / 100.0
        META["height_in"] = H

        fig, ax = c.canvas("wide", H)
        tops = [lane_b_top - i * LANE_H for i in range(7)]
        for y in tops + [lane_b_top + HEAD_H]:
            c.line(ax, [LX0, EX1], [y, y], color=c.GRID, lw=0.5, z=0.8)
        for top in tops:
            c.line(ax, [X_L, X_R], [floor_y(top), floor_y(top)], color=c.HAIR, lw=0.5, z=0.9)

        lane_a(ax, lane_a_top)
        header(ax, lane_b_top)
        lane_b(ax, tops[0])
        lane_c(ax, tops[1])
        lane_d(ax, tops[2])
        lane_d2(ax, tops[3])
        lane_e(ax, tops[4])
        lane_e2(ax, tops[5])
        n_calls = lane_f(ax, tops[6])
        axis(ax, y_axis)
        n_quote = callouts(ax, wl, wr, hl, hr)
        REG.append((FOOTER, True))
        if LX0 + c.text_width(ax, FOOTER, style="italic") > EX1 + 1e-9:
            FIT.append("fig04: footer runs past %.2f in" % EX1)
        c.footer(ax, LX0, FOOTER_Y, FOOTER)

        # rules last, knocked out around every text they would cross
        boxes = text_boxes(fig)
        for top in tops[:2]:
            vrule(ax, X(0.025), floor_y(top), top - 0.01, boxes, color=c.VERMILION, lw=0.7,
                  ls=BROWNOUT_LS, z=1.3)
        y_top = lane_b_top + 0.16
        vrule(ax, X(0.8), y_axis, y_top, boxes, color=c.SLATE, lw=0.6, ls="-", z=1.2)
        vrule(ax, X(1.0), y_axis, y_top, boxes, color=c.VERMILION, lw=0.7, ls=c.dash("vermilion"),
              z=1.2)

        n_nums = self_check()
        if FIT:
            c.plt.close(fig)
            raise c.P06FigureError("\n".join(FIT))
        c.save(fig, STEM, geometry=True, extra_problems=margin_problems(fig, ax))
    return ("fig04: H %.2f in, callouts %.2f + %.2f in (hl=%.2f hr=%.2f, quote %d lines), %d stall calls, %d printed "
            "numbers with provenance; %s; %s" % (H, wl, wr, hl, hr, n_quote, n_calls, n_nums, note_tex,
                                                  note_quote))


if __name__ == "__main__":
    c.run_main(lambda: print(main()))
