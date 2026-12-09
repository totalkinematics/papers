r"""Non-blocking USB CDC reply transmission and \0\r\n poison framing in glove1.

Sources:
  sections/04_firmware_safety.tex (sec:fw_usb): stock arduino:samd
    availableForWrite() returns 63 unconditionally and send() spin-blocks up to
    70 ms per stalled 64 B Bulk IN packet (70-260 ms total freeze, breaching
    RELEASE_TIME_MS = 120 ms). UsbTxSink checks EP3 BK1RDY directly; ReplyTx
    holds a 2,048 B ring, writes at most one <= 63 B chunk per pass, evicts the
    oldest line after STALL_TIMEOUT_MS = 60 ms without progress, and latches a
    3-byte \0\r\n poison separator on partial-line drops so app/link.py discards
    the truncated prefix.
  figures/data/verification_results.json (glove1@be72db4, reproduced by
    scripts/run_p12_verification.py): framing fuzz runs 10,000 ReplyTx
    operations (3,011 queued lines: 224 intact, 2,285 clean whole-line drops,
    502 poisoned partial drops, 0 forged or spliced) and 5,000 dxl2 packets
    (986 valid, 4,014 rejected, 992 hardware alerts preserved, 0 false accepts)
    under ASan + UBSan with zero sanitizer reports.

This figure makes one point (non-blocking TX stall eviction and poison framing)
at text-tier width (4.6 in). Host tagged resynchronization is drawn in inline
TikZ and inbound framing checks are documented in Appendix A.1 prose. Nothing
here ran on a physical board; USB stall timing on SAMD21 silicon is a bench gate.
"""

import json
import os

from matplotlib.patches import Polygon, Rectangle

import _p12_common as c

STEM = "fig_line_protocol_robustness_tx_poison_and_tagged_resync"
B, N = "bold", "normal"

with open(os.path.join(c.HERE, "data", "verification_results.json"), "r", encoding="utf-8") as _f:
    _FF = json.load(_f)["framing_fuzz"]

# --- documented bounds + vendored framing-fuzz totals (glove1@be72db4)
TICK_MS = 10                       # CONTROL_PERIOD_MS
LINK_MS = 100                      # firmware link timer
RELEASE_MS = 120                   # RELEASE_TIME_MS
FREEZE_MS = (70, 260)              # stock blocking write, host not reading
STALL_MS = 60                      # STALL_TIMEOUT_MS
RING_B, CHUNK_B, PACKET_B, REPLY_MAX_B, SRAM_B = 2048, 63, 64, 511, 32 * 1024
FUZZ_OPS, FUZZ_PACKETS = _FF["tx_ops"], _FF["dxl2_packets"]
FUZZ_QUEUED = _FF["lines_queued"]
FUZZ_DELIVERED = _FF["frames_delivered"]
FUZZ_CLEAN = _FF["clean_whole_line_drops"]
FUZZ_POISONED = _FF["poisoned_partial_drops"]
FUZZ_FORGED = _FF["forged_or_spliced"]
assert LINK_MS + 2 * TICK_MS == RELEASE_MS
assert FREEZE_MS[0] < RELEASE_MS < FREEZE_MS[1] and STALL_MS < RELEASE_MS
assert CHUNK_B < PACKET_B and 3 * REPLY_MAX_B <= RING_B and RING_B & (RING_B - 1) == 0
assert abs(100.0 * RING_B / SRAM_B - 6.25) < 1e-9
assert FUZZ_OPS + FUZZ_PACKETS == 15_000
assert FUZZ_DELIVERED + FUZZ_CLEAN + FUZZ_POISONED == FUZZ_QUEUED
assert FUZZ_FORGED == 0 and _FF["dxl_false_accepts"] == 0

# --- layout (inches, 4.6 in text-tier width)
W = c.TEXT
H = 2.66
X0, X1 = 0.04, W - 0.04
L7 = c.FS_SMALL / 72.0 * 1.22
REQ_DASH = (0, (3.0, 2.0))
LIMIT_DASH = (0, (4.0, 2.0))

LBL_W = 1.16
AX_X0, AX_X1 = X0 + LBL_W + 0.06, X1 - 0.14
T_MAX = 300
LANE_H = 0.42
BAR_H = 0.16

Y_TOP_TAG = H - 0.12
Y_TL = H - 0.36
Y_L1_TOP = Y_TL - 0.04
Y_AX0 = Y_L1_TOP - 2 * LANE_H
Y_STRIP_HEAD = Y_AX0 - 0.56
CELL_H = 0.18
Y_CELL_TOP = Y_STRIP_HEAD - 0.08
Y_CELL_BOT = Y_CELL_TOP - CELL_H
Y_CELL_LAB = Y_CELL_BOT - 0.04 - L7 * 0.78
Y_FUZZ = Y_CELL_LAB - 0.16


def tx(t):
    return AX_X0 + t / float(T_MAX) * (AX_X1 - AX_X0)


def fits(s, width, size=c.FS_SMALL, weight=N):
    w = c.text_width_in(s, size, weight)
    assert w < width, (s, round(w - width, 3))
    return w


def build():
    fig = c.new_figure("text", H)
    ax = c.canvas(fig)
    ax.set_zorder(2)

    # Honesty tag (no chart title, no panel letter for single-point figure)
    c.honesty_tag(ax, X1, Y_TOP_TAG, "not run on a board; USB stall timing: bench gate", ha="right")

    yc = [Y_L1_TOP - LANE_H / 2, Y_L1_TOP - 1.5 * LANE_H]

    # Timeline axes: x ticks, x grid, bottom spine only
    tl = c.axes_in(fig, AX_X0, Y_AX0, AX_X1 - AX_X0, 2 * LANE_H)
    tl.set_zorder(1)
    tl.patch.set_alpha(0)
    tl.set_xlim(0, T_MAX)
    tl.set_ylim(0, 1)
    tl.set_yticks([])
    tl.set_xticks(range(0, T_MAX + 1, 60))
    tl.grid(False)
    tl.grid(True, axis="x")
    for side in ("left", "top", "right"):
        tl.spines[side].set_visible(False)
    tl.set_xlabel("time since USB IN endpoint stalled (ms)", fontsize=c.FS, labelpad=2)

    lanes = [
        ("Stock SAMD write", ["send() spins \u2264 70 ms", "per 64 B packet"]),
        ("glove1 ReplyTx", ["2,048 B ring, \u2264 63 B", "when BK1RDY clear"]),
    ]
    for (name, lines), y in zip(lanes, yc):
        y0 = y - 0.02 + L7
        fits(name, LBL_W, weight=B)
        c.text(ax, X0, y0, name, weight=B, ha="left", va="baseline")
        for j, s in enumerate(lines):
            fits(s, LBL_W)
            c.text(ax, X0, y0 - (j + 1) * L7, s, color=c.SLATEDEEP, ha="left", va="baseline")

    # Stock blocking lane: 70-260 ms freeze
    f0, f1 = FREEZE_MS
    yb = yc[0] - BAR_H / 2
    ax.add_patch(Rectangle((tx(0), yb), tx(f0) - tx(0), BAR_H, fc=c.FILL_ALERT,
                           ec=c.VERMILION, lw=0.6, zorder=4))
    ax.add_patch(Rectangle((tx(f0), yb), tx(f1) - tx(f0), BAR_H, fc=c.FILL_ALERT_PALE,
                           ec=c.VERMILION, lw=0.6, ls=REQ_DASH, zorder=4))
    s1 = "frozen"
    fits(s1, tx(f0) - tx(0) - 0.06)
    c.text(ax, (tx(0) + tx(f0)) / 2, yc[0], s1)
    s2 = "may stay frozen"
    fits(s2, tx(f1) - tx(RELEASE_MS) - 0.08)
    c.text(ax, (tx(RELEASE_MS) + tx(f1)) / 2, yc[0], s2)

    # Time markers over lane 1
    for t in FREEZE_MS:
        c.text(ax, tx(t), Y_TL, "%d ms" % t, ha="center", va="baseline")
        ax.plot([tx(t), tx(t)], [yb + BAR_H, Y_TL - 0.04], color=c.SLATEDEEP, lw=0.5,
                ls="-", zorder=5)
    rel = "%d ms release" % RELEASE_MS
    c.text(ax, tx(RELEASE_MS) + 0.04, Y_TL, rel, ha="left", va="baseline")
    assert tx(f0) + c.text_width_in("70 ms") / 2 < tx(RELEASE_MS) - 0.04
    assert tx(RELEASE_MS) + 0.04 + c.text_width_in(rel) < tx(f1) - c.text_width_in("260 ms") / 2 - 0.05
    ax.plot([tx(RELEASE_MS)] * 2, [Y_AX0, Y_TL + 0.07], color=c.VERMILION, lw=0.9,
            ls=LIMIT_DASH, zorder=6)

    # ReplyTx lane: 10 ms tick comb + 60 ms stall eviction
    xs, ys = [], []
    for t in range(0, T_MAX + 1, TICK_MS):
        xs += [tx(t), tx(t), float("nan")]
        ys += [yc[1] + 0.06, yc[1] + 0.13, float("nan")]
    ax.plot(xs, ys, color=c.COBALT, lw=0.8, ls="-", solid_capstyle="butt", zorder=5)
    yb2, h2 = yc[1] - 0.12, 0.14
    ax.add_patch(Rectangle((tx(0), yb2), tx(STALL_MS) - tx(0), h2, fc=c.FILL_COBALT,
                           ec=c.COBALT, lw=0.6, zorder=4))
    ax.plot([tx(STALL_MS)] * 2, [yb2 - 0.02, yb2 + h2 + 0.02], color=c.INK, lw=1.2, ls="-",
            solid_capstyle="butt", zorder=5)
    ym2 = yb2 + h2 / 2
    s_z = "0 B"
    fits(s_z, tx(STALL_MS) - tx(0) - 0.06)
    c.text(ax, (tx(0) + tx(STALL_MS)) / 2, ym2, s_z)
    s_ev = "evict"
    fits(s_ev, tx(RELEASE_MS) - tx(STALL_MS) - 0.06)
    c.text(ax, (tx(STALL_MS) + tx(RELEASE_MS)) / 2, ym2, s_ev)
    s_ok = "10 ms control ticks continue"
    fits(s_ok, tx(T_MAX) - tx(RELEASE_MS) - 0.08)
    c.text(ax, tx(RELEASE_MS) + 0.05, ym2, s_ok, ha="left", bbox=c.KNOCKOUT)

    # Poison framing wire strip
    c.text(ax, X0, Y_STRIP_HEAD, "Host RX stream after a part-sent line is evicted (3 B poison separator)",
           weight=B, color=c.SLATEDEEP, ha="left", va="baseline")
    pre_w, poi_w, nxt_w, jag = 1.62, 0.30, 1.88, 0.04
    cy = (Y_CELL_TOP + Y_CELL_BOT) / 2
    x0, x1 = X0, X0 + pre_w
    jag_pts = [(x0, Y_CELL_BOT), (x0, Y_CELL_TOP), (x1, Y_CELL_TOP),
               (x1 - jag, Y_CELL_TOP - CELL_H * 0.25), (x1, cy),
               (x1 - jag, Y_CELL_TOP - CELL_H * 0.75), (x1, Y_CELL_BOT)]
    ax.add_patch(Polygon(jag_pts, closed=True, fc=c.FILL_ALERT, ec=c.VERMILION, lw=0.6,
                         joinstyle="miter", zorder=4))
    c.text(ax, x0 + (pre_w - jag) / 2, cy, "S <ms> <en> \u2026")
    px = x1 + 0.04
    for k, tok in enumerate(("\\0", "\\r", "\\n")):
        ax.add_patch(Rectangle((px + k * poi_w, Y_CELL_BOT), poi_w, CELL_H,
                               fc=c.FILL_NEUTRAL, ec=c.SLATEDEEP, lw=0.6, zorder=4))
        c.text(ax, px + (k + 0.5) * poi_w, cy, tok, weight=B)
    nx = px + 3 * poi_w + 0.04
    ax.add_patch(Rectangle((nx, Y_CELL_BOT), nxt_w, CELL_H, fc=c.FILL_COBALT,
                           ec=c.COBALT, lw=0.6, zorder=4))
    assert nx + nxt_w <= X1 + 1e-6, nx + nxt_w
    c.text(ax, nx + nxt_w / 2, cy, "S <ms> <en> \u2026\\r\\n")

    centres = [x0 + (pre_w - jag) / 2, px + 1.5 * poi_w, nx + nxt_w / 2]
    labels = ("truncated prefix: dropped", "3 B poison", "next reply: intact")
    for xc_, lab in zip(centres, labels):
        c.text(ax, xc_, Y_CELL_LAB, lab, ha="center", va="baseline")

    # Single-line framing fuzz verification summary (be72db4)
    fuzz_s = ("be72db4: %s ReplyTx (%s intact, %s clean, %s poisoned) + "
              "%s dxl2 \u2192 0 forged" % (
                  c.fmt_int(FUZZ_OPS), c.fmt_int(FUZZ_DELIVERED),
                  c.fmt_int(FUZZ_CLEAN), c.fmt_int(FUZZ_POISONED),
                  c.fmt_int(FUZZ_PACKETS)))
    fits(fuzz_s, X1 - X0)
    c.text(ax, X0, Y_FUZZ, fuzz_s, color=c.SLATEDEEP, ha="left", va="baseline")
    assert Y_FUZZ > 0.05, Y_FUZZ
    return fig


if __name__ == "__main__":
    c.render(build, STEM)
