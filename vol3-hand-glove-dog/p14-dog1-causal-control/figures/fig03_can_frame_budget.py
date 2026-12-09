"""Figure 3: steady-state CAN frame budget for twelve drives at 1 Mbit/s.

Data: the committed message schedule at the pinned commit,
cad/parameters.py lines 52-59 and 74 (CAN_COMMAND_RATE_HZ 200,
ENCODER_FEEDBACK_RATE_HZ 100, IQ_POLL_RATE_HZ 25, DRIVER_HEARTBEAT_MS 100,
VBUS_POLL_RATE_HZ 2), as tabulated in the manuscript (eq. can_tx / can_rx and
Table T5). The bit-load figure is the design log's worst-case estimate
(docs/decisions.md lines 1911-1916); no bus capture exists, so the figure
shows it as an annotation, never as a bar.

Requests and replies of the polled classes are stacked first and in the same
order in both columns, so a request and its reply sit at the same height.
"""

from __future__ import annotations

import math

import _p14common as pc

tk = pc.setup()
from matplotlib.patches import Rectangle  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

STEM = "fig03_can_frame_budget"
C = pc.C
INK, SLATEDEEP, SLATE, HAIR = pc.INK, pc.SLATEDEEP, pc.SLATE, pc.HAIR

DRIVES = 12
RATE = {"setpoint": 200, "encoder": 100, "current": 25, "heartbeat": 1000 // 100, "vbus": 2}
FILL = {"encoder": C["sky"], "current": C["amber"], "setpoint": C["cobalt"],
        "heartbeat": C["green"], "vbus": C["mauve"]}

TX = (("encoder", DRIVES * RATE["encoder"], ["%s encoder requests" % pc.fmt_int(DRIVES * RATE["encoder"])]),
      ("current", DRIVES * RATE["current"], ["%s current requests" % pc.fmt_int(DRIVES * RATE["current"])]),
      ("setpoint", DRIVES * RATE["setpoint"], ["%s position setpoints" % pc.fmt_int(DRIVES * RATE["setpoint"])]),
      ("vbus", RATE["vbus"], ["2 bus-voltage requests", "to node 1"]))
RX = (("encoder", DRIVES * RATE["encoder"], ["%s encoder replies" % pc.fmt_int(DRIVES * RATE["encoder"])]),
      ("current", DRIVES * RATE["current"], ["%s current replies" % pc.fmt_int(DRIVES * RATE["current"])]),
      ("heartbeat", DRIVES * RATE["heartbeat"], ["%s heartbeats" % pc.fmt_int(DRIVES * RATE["heartbeat"])]),
      ("vbus", RATE["vbus"], ["2 bus-voltage replies", "from node 1"]))

YMAX = 4300.0
LINE_PT = 8.6
LEAD_PT = 16.0
KNOCKOUT = dict(boxstyle="square,pad=0.12", facecolor=pc.PAPER, edgecolor="none")


def check_numbers():
    tx = sum(v for _, v, _ in TX)
    rx = sum(v for _, v, _ in RX)
    if (tx, rx, tx + rx) != (3902, 1622, 5524):
        raise SystemExit("frame budget arithmetic differs from the manuscript")
    if DRIVES * (200 + 100 + 25) + 2 != tx or DRIVES * (100 + 25 + 10) + 2 != rx:
        raise SystemExit("equation terms differ")
    for kind, v, text in TX + RX:
        if not text[0].startswith("%s " % pc.fmt_int(v)):
            raise SystemExit("label %r does not show %s" % (text[0], pc.fmt_int(v)))
    pc.require_in_tex("12(200 + 100 + 25) + 2", "12(100 + 25 + 10) + 2", "\\num{3902}",
                      "\\num{1622}", "\\tkqty{5524}{\\frame\\per\\second}",
                      "\\tkqty{600}{\\kilo\\bit\\per\\second} (\\tkqty{60}{\\percent})",
                      "no physical bus capture exists", "every \\tkqty{100}{\\milli\\second}",
                      "every \\tkqty{50}{\\milli\\second}")
    return tx, rx


def spread_variable(targets, heights, pad):
    order = sorted(range(len(targets)), key=lambda i: targets[i])
    offs, acc = [], 0.0
    for k, i in enumerate(order):
        if k:
            acc += 0.5 * (heights[order[k - 1]] + heights[i]) + pad
        offs.append(acc)
    blocks = []
    for k, i in enumerate(order):
        blocks.append([targets[i] - offs[k], 1])
        while len(blocks) > 1 and blocks[-2][0] * blocks[-1][1] > blocks[-1][0] * blocks[-2][1]:
            s, c = blocks.pop()
            blocks[-1][0] += s
            blocks[-1][1] += c
    fitted = [s / c for s, c in blocks for _ in range(c)]
    out = [0.0] * len(targets)
    for k, i in enumerate(order):
        out[i] = fitted[k] + offs[k]
    return out


def leader(ax, x0, y0_pt, x1, y1_pt, k):
    dy = y1_pt - y0_pt
    sgn = 1.0 if x1 > x0 else -1.0
    pts = [(x0, y0_pt)]
    if abs(dy) > 0.3:
        run = abs(dy) / math.tan(math.radians(60.0))
        avail = abs(x1 - x0) - 5.0
        if run > avail:
            raise SystemExit("leader too steep for the zone")
        xa = x0 + sgn * 3.0
        pts += [(xa, y0_pt), (xa + sgn * run, y1_pt)]
    pts.append((x1, y1_pt))
    xs = [p[0] for p in pts]
    ys = [p[1] / k for p in pts]
    ax.add_line(Line2D(xs, ys, color=SLATEDEEP, lw=tk.LINE_WIDTHS_PT["leader"],
                       solid_joinstyle="round", solid_capstyle="butt", zorder=4))


def column(ax, x, w, stack, k, side, label_edge):
    y = 0.0
    anchors, heights, texts = [], [], []
    for kind, v, text in stack:
        ax.add_patch(Rectangle((x, y), w, v, facecolor=FILL[kind], edgecolor=pc.PAPER,
                               linewidth=0.6, zorder=2))
        anchors.append((y + 0.5 * v) * k)
        heights.append(len(text) * LINE_PT)
        texts.append(text)
        y += v
    centres = spread_variable(anchors, heights, 1.6)
    edge = x if side == "left" else x + w
    for a, cpt, text in zip(anchors, centres, texts):
        leader(ax, edge, a, label_edge + (2.0 if side == "left" else -2.0), cpt, k)
        top = cpt + 0.5 * len(text) * LINE_PT
        for n, line in enumerate(text):
            yc = top - (n + 0.5) * LINE_PT
            pc.label(ax, label_edge, yc / k, line, size=7, color=INK if n == 0 else SLATEDEEP,
                     ha="right" if side == "left" else "left", va="center", bbox=KNOCKOUT)
    return y, max(c + 0.5 * h for c, h in zip(centres, heights))


def main():
    tx, rx = check_numbers()
    W, H = tk.TEXT_WIDTH_IN, 2.52
    fig, ax0 = tk.tk_figure("text", height=H)
    fig.set_layout_engine("none")
    ax0.remove()

    left_in, right_in, bottom_in, top_in = 0.53, 0.04, 0.44, 0.05
    ax = fig.add_axes((left_in / W, bottom_in / H, (W - left_in - right_in) / W,
                       (H - bottom_in - top_in) / H))
    aw = (W - left_in - right_in) * 72.0
    ah = (H - bottom_in - top_in) * 72.0
    k = ah / YMAX
    ax.set_xlim(0.0, aw)
    ax.set_ylim(0.0, YMAX)
    ax.set_yticks([0, 1000, 2000, 3000, 4000])
    ax.set_yticklabels(["0", "1,000", "2,000", "3,000", "4,000"])
    ax.set_xticks([])
    ax.set_ylabel("Frame rate (frames/s)")
    ax.spines["bottom"].set_bounds(0.0, aw)

    tx_w = max(pc.text_size_pt(fig, t, 7)[0] for _, _, ts in TX for t in ts)
    rx_w = max(pc.text_size_pt(fig, t, 7)[0] for _, _, ts in RX for t in ts)
    cw, gap = 30.0, 26.0
    tx_lab_r = 6.0 + tx_w
    x_tx = tx_lab_r + LEAD_PT
    x_rx = x_tx + cw + gap
    rx_lab_l = x_rx + cw + LEAD_PT
    if rx_lab_l + rx_w > aw - 1.0:
        raise SystemExit("labels do not fit: need %.1f pt, have %.1f" % (rx_lab_l + rx_w, aw))

    top_tx, _ = column(ax, x_tx, cw, TX, k, "left", tx_lab_r)
    top_rx, rx_lab_top = column(ax, x_rx, cw, RX, k, "right", rx_lab_l)

    for yb in (DRIVES * RATE["encoder"], DRIVES * (RATE["encoder"] + RATE["current"])):
        ax.add_line(Line2D([x_tx + cw + 1.0, x_rx - 1.0], [yb, yb], color=SLATE, lw=0.5,
                           linestyle=(0, (1.0, 1.4)), zorder=1))

    for x, total in ((x_tx, tx), (x_rx, rx)):
        pc.label(ax, x + 0.5 * cw, total + 3.0 / k, pc.fmt_int(total), size=8, weight="bold",
                 va="bottom")

    from matplotlib.transforms import ScaledTranslation as ST
    drop = ST(0.0, -4.0 / 72.0, fig.dpi_scale_trans)
    base = ax.get_xaxis_transform() + drop
    for x, ha, head, eq in ((x_tx + cw, "right", "Transmitted, Teensy to drives",
                             "12 \u00d7 (200 + 100 + 25) + 2"),
                            (x_rx, "left", "Received, drives to Teensy",
                             "12 \u00d7 (100 + 25 + 10) + 2")):
        pc.label(ax, x, 0.0, head, size=8, ha=ha, va="top", transform=base)
        pc.label(ax, x, 0.0, eq, size=7, color=SLATEDEEP, ha=ha, va="top",
                 transform=ax.get_xaxis_transform() + ST(0.0, -15.5 / 72.0, fig.dpi_scale_trans))

    # Total and bit-load annotation, top right, clear of the right-hand labels (thin space before %).
    block = [("%s frames/s in total" % pc.fmt_int(tx + rx), 8, INK, "normal"),
             ("\u2248\u2009600 kbit/s bit load (60\u2009% of 1 Mbit/s)", 7, SLATEDEEP, "normal"),
             ("design-log worst-case estimate;", 7, SLATEDEEP, "normal"),
             ("no physical bus capture exists", 7, SLATEDEEP, "normal")]
    bx = x_tx + cw + 12.0
    by = YMAX * k - 4.0
    widest = max(pc.text_size_pt(fig, s, sz)[0] for s, sz, _, _ in block)
    if bx + widest > aw:
        raise SystemExit("annotation block too wide: %.1f > %.1f" % (bx + widest, aw))
    for n, (s, sz, col, st) in enumerate(block):
        yy = by - (0 if n == 0 else 10.4 + (n - 1) * LINE_PT)
        pc.label(ax, bx, yy / k, s, size=sz, color=col, ha="left", va="top", style=st,
                 bbox=KNOCKOUT)
    block_bottom = by - 10.4 - (len(block) - 1) * LINE_PT
    if block_bottom < rx_lab_top + 6.0:
        raise SystemExit("annotation block meets the right-hand labels")

    pc.save(fig, STEM, sidecar={
        "kind": "data graphic",
        "data": {
            "source": "cad/parameters.py at the pin, lines 52-59 and 74",
            "rates_hz_per_drive": {"Set_Input_Pos": 200, "Get_Encoder_Estimates (remote frame + reply)": 100,
                                   "Get_Iq (remote frame + reply)": 25, "Heartbeat": 10},
            "vbus_hz_node1": 2,
            "tx_frames_s": tx, "rx_frames_s": rx, "total_frames_s": tx + rx,
            "bit_load_estimate": "about 600 kbit/s, 60% of 1 Mbit/s: design-log worst-case "
                                 "estimate (docs/decisions.md lines 1911-1916); no bus capture",
        },
        "manuscript": "sections/03_system_architecture.tex eq. can_tx/can_rx; Table T5",
    })


if __name__ == "__main__":
    main()
