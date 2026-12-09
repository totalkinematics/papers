"""Figure 5: causal acknowledgement across three links (dog1).

Provenance. Every rate, constant, byte offset and wire value drawn here is read
from figures/data/fig04_sequence.json. figures/src/fig04_sequence.py records
that file from the dog1 sources at the pinned commit by exact source text and
stores the git blob hash of every file it read.

Drawing. Four lifelines (browser app, Pi 4 bridge, Teensy 4.1, twelve drives)
crossed by three bands: (a) command confirmation, (b) Sync barrier after an
unconfirmed Arm, (c) link reset. Stroke hue and dash match the sequence space
carried; event order only, not to time scale.
"""

from __future__ import annotations

import json
import math

import _p14common as pc

tk = pc.setup()
C, INK, SLATEDEEP, SLATE = pc.C, pc.INK, pc.SLATEDEEP, pc.SLATE
HAIR, TINT, PAPER, SEQ = pc.HAIR, pc.TINT, pc.PAPER, pc.SEQ
STEM = "fig05_causal_ack_sequence"
DATA = pc.DATA_DIR / "fig04_sequence.json"
FIG03 = pc.DATA_DIR / "fig03_supervisor.json"
WORDS = {12: "Twelve"}
LH = 8.5
RING_R = 4.6
RESET_EVENTS = ("link close", "serial link lost", "serial link reopened", "new driver", "takeover",
                "driver disconnect")


def load():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    if d["pin"] != pc.PIN_FULL or d["repo"] != pc.REPO:
        raise SystemExit("fig05 data is not from %s@%s" % (pc.REPO, pc.PIN))
    K = {k: v["value"] for k, v in d["constants"].items()}
    tb = d["telemetry_ack_bytes"]
    if not (tb["cmd_ack"] == tb["ack_flags"] + 1 and tb["sync_ack"] == tb["ack_flags"] + 2
            and tb["length_without_crc"] == tb["sync_ack"] + 1):
        raise SystemExit("telemetry ack bytes are not the last three bytes before the CRC")
    if sorted(s["event"] for s in d["reset_sites"]) != sorted(RESET_EVENTS):
        raise SystemExit("unexpected reset call sites in fig05 data")
    if K["TYPE_SYNC"].lower() != "0x02" or K["END"].upper() != "0XC0" or K["ESC"].upper() != "0XDB":
        raise SystemExit("unexpected wire constants in fig05 data")
    if 1000 % K["APP_COMMAND_PERIOD_MS"] or 1000 % K["DRIVER_HEARTBEAT_MS"]:
        raise SystemExit("periods do not give whole rates")
    d3 = json.loads(FIG03.read_text(encoding="utf-8"))
    if d3["pin"] != pc.PIN_FULL:
        raise SystemExit("fig03 data (drive count) is not from the same pin")
    nodes = int(d3["code_constants"]["kNodeCount"]["value"])
    return d, K, tb, nodes


def check_manuscript(d, K, tb):
    A = d["anchors"]
    cap = " ".join(pc.caption_of(STEM).split())
    need_cap = [
        "four lifelines (browser app, Pi~4 bridge, Teensy~4.1, and twelve CAN drives)",
        "client command and sync counters $c, s$ (solid)",
        "wire-allocated 8-bit sequence $u \\in [1,255]$ (dashed)",
        "telemetry bytes~%d--%d (dash-dot)" % (tb["ack_flags"], tb["sync_ack"]),
        "requiring $\\operatorname{ack} \\ge c$",
        "microcontroller holdback during pending arm requests",
        "\\tkqty{%.1f}{\\second} telemetry-observation-gated stale-byte quarantine" % K["STALE_ACK_TTL_S"],
        "side-effect-free \\texttt{Sync} (\\texttt{%s}) barrier retried every \\tkqty{%d}{\\milli\\second} after an "
        "unconfirmed \\texttt{Arm}" % (K["TYPE_SYNC"], K["SYNC_RETRY_MS"]),
        "annulling a partially written UART frame with \\texttt{ESC~0x00~END}",
    ]
    miss = [n for n in need_cap if n not in cap]
    if miss:
        raise SystemExit("fig05 caption lacks: %s" % "; ".join(miss))
    rate = 1000 // K["APP_COMMAND_PERIOD_MS"]
    pc.require_in_tex(
        "capacity \\num{%d}" % K["TX_MAX"],
        "capped at \\num{%d} entries" % K["_ACK_WINDOW_MAX"],
        "Observation-gated sticky-ack TTL (\\tkqty{%.1f}{\\second})" % K["STALE_ACK_TTL_S"],
        "t_q \\le t_{\\text{tel}} - \\tkqty{%.1f}{\\second}" % K["STALE_ACK_TTL_S"],
        "\\tkqty{%g}{\\second} at \\tkqty{%d}{\\hertz}" % (255 / rate, rate),
        "\\tkpath{firmware/src/main.cpp}:%d\\nobreakdash--" % A["teensy_stamps_command"]["lines"][0],
        "\\tkpath{main.cpp}:%d\\nobreakdash--" % A["update"]["lines"][0],
        "(\\tkpath{server.py}:%d\\nobreakdash--" % A["alloc_seq"]["lines"][0],
        "(\\tkpath{server.py}:%d\\nobreakdash--%d)" % (A["bound_stale"]["lines"][0], A["prune_stale"]["lines"][1]),
        "(\\tkpath{server.py}:%d\\nobreakdash--" % A["reset_acks"]["lines"][0],
        "\\texttt{arm\\_confirm\\_ms}~$= \\tkqty{%d}{\\milli\\second}$" % K["arm_confirm_ms"],
        "fresh telemetry (${<}\\,\\tkqty{%d}{\\milli\\second}$ old)" % K["TELEMETRY_STALE_MS"],
        "every \\tkqty{%d}{\\milli\\second} until either" % K["SYNC_RETRY_MS"],
        "\\tkqty{%d}{\\baud}" % K["LINK_BAUD"],
        "\\tkqty{%g}{\\mega\\bit\\per\\second} CAN bus" % (K["CAN_BAUD"] / 1e6),
        "\\tkqty{%d}{\\hertz} position setpoints" % K["CAN_COMMAND_RATE_HZ"],
        "\\tkqty{%d}{\\hertz} heartbeats" % (1000 // K["DRIVER_HEARTBEAT_MS"]),
        "\\tkqty{%d}{\\hertz} telemetry frames" % K["TELEMETRY_RATE_HZ"],
        "\\tkqty{%g}{\\kilo\\hertz}" % (K["CONTROL_RATE_HZ"] / 1000.0),
    )


def anchor(rec):
    a, b = rec["lines"]
    return "%s:%d" % (rec["file"], a) if a == b else "%s:%d-%d" % (rec["file"], a, b)


def main():
    d, K, tb, nodes = load()
    check_manuscript(d, K, tb)
    A = d["anchors"]

    from matplotlib.backends.backend_agg import RendererAgg
    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Circle, Polygon

    HEAD = 38.0
    STRIP = 11.0
    B1, B2, B3 = 111.0, 121.0, 52.0
    s1 = HEAD + STRIP
    s2 = s1 + B1 + STRIP
    s3 = s2 + B2 + STRIP
    END = s3 + B3
    H_in = math.ceil((END + 5.0) / 72.0 * 100.0) / 100.0
    fig, ax, WP, HP = pc.schematic_figure("wide", H_in)

    rend = RendererAgg(16, 16, 720)

    def width(s, size=7.0, weight="normal", style="normal"):
        w, _, _ = rend.get_text_width_height_descent(s, FontProperties(size=size, weight=weight, style=style),
                                                     ismath=False)
        return w * 0.1

    def centre_to_base(size=7.0, weight="normal"):
        _, h, dsc = rend.get_text_width_height_descent("lp", FontProperties(size=size, weight=weight),
                                                       ismath=False)
        return (h / 2.0 - dsc) * 0.1

    BL7, BL8 = centre_to_base(), centre_to_base(8.0, "bold")

    def Y(off):
        return HP - off

    def run(x, base, parts, ha="left"):
        full = [tuple(p) + (INK, 7.0, "normal", "normal")[len(p) - 1:] for p in parts]
        ws = [pc.text_advance_pt(s, size, wt, st) for s, _, size, wt, st in full]
        total = sum(ws)
        cx = {"left": x, "right": x - total, "center": x - total / 2.0}[ha]
        x0 = cx
        for (s, col, size, wt, st), w in zip(full, ws):
            pc.label(ax, cx, Y(base), s, size=size, color=col, ha="left", va="baseline", weight=wt, style=st)
            cx += w
        return x0, x0 + total

    def rich(x, base, s, color=INK, ha="left"):
        parts = [(seg, color, 7.0, "normal", "italic" if i % 2 else "normal")
                 for i, seg in enumerate(s.split("*")) if seg]
        return run(x, base, parts, ha)

    def fit(extent, lo, hi, what, cross=False):
        if extent[0] < lo - 1e-6 or extent[1] > hi + 1e-6:
            raise SystemExit("fig05: %r runs over its slot (%.1f-%.1f pt, slot %.1f-%.1f)"
                             % (what, extent[0], extent[1], lo, hi))
        if not cross:
            hit = [x for x in LIFELINES if extent[0] - 2.0 < x < extent[1] + 2.0]
            if hit:
                raise SystemExit("fig05: %r crosses the lifeline at %.1f pt" % (what, hit[0]))
        return extent

    def note(x, off_first, lines, ha, lo, hi, color=SLATEDEEP):
        for i, s in enumerate(lines):
            fit(rich(x, off_first + i * LH + BL7, s, color, ha), lo, hi, s)

    def hline(x0, x1, off, color=SLATE, lw=0.5, z=2.6):
        ax.plot([x0, x1], [Y(off), Y(off)], color=color, lw=lw, linestyle="-", solid_capstyle="butt", zorder=z)

    def ring(x, off, letter):
        space = {"c": "client", "u": "wire", "a": "applied", "s": "client"}[letter]
        sp = SEQ[space]
        ls = "-" if not sp["dashes"] else (0, (2.2, 1.1) if space == "wire" else (2.2, 0.9, 0.7, 0.9))
        ax.add_patch(Circle((x, Y(off)), RING_R, facecolor=PAPER, edgecolor=sp["color"], linewidth=0.9,
                            linestyle=ls, zorder=7))
        pc.label(ax, x, Y(off) + 0.2, letter, size=7.0, style="italic", z=7.1)

    XA, XB, XT, XD = 38.0, 180.0, 330.0, 430.0
    LIFELINES = (XA, XB, XT, XD)
    LIFE_TOP = 26.0
    for x in LIFELINES:
        ax.plot([x, x], [Y(LIFE_TOP), Y(END)], color=HAIR, lw=0.75, linestyle="-", solid_capstyle="butt",
                zorder=1)

    names = ("Browser app", "Pi 4 bridge", "Teensy 4.1", "%s drives" % WORDS[nodes])
    for x, name in zip(LIFELINES, names):
        fit(run(x, 9.0 + BL8, [(name, INK, 8.0, "bold")], ha="center"), 3.0, WP - 3.0, name, cross=True)

    subs = ((XA, "c", "client seq"), (XB, "u", "8-bit wire seq, 1\u2013255"), (XT, "a", "applied seq echo"),
            (XD, None, "%d Hz setpoints" % K["CAN_COMMAND_RATE_HZ"]))
    for x, letter, s in subs:
        w = width(s) + (2 * RING_R + 3.0 if letter else 0.0)
        x0 = x - w / 2.0
        if letter:
            ring(x0 + RING_R, 19.5, letter)
            x0 += 2 * RING_R + 3.0
        fit(run(x0, 19.5 + BL7, [(s, SLATEDEEP)]), 3.0, WP - 3.0, s, cross=True)

    lanes = ((XA, XB, "WebSocket JSON, %d Hz commands" % (1000 // K["APP_COMMAND_PERIOD_MS"])),
             (XB, XT, "UART, %s baud" % pc.fmt_int(K["LINK_BAUD"])),
             (XT, XD, "CAN, %g Mbit/s" % (K["CAN_BAUD"] / 1e6)))
    for x0, x1, s in lanes:
        e = run((x0 + x1) / 2.0, 31.0 + BL7, [(s, SLATEDEEP)], ha="center")
        fit(e, x0 + 8.0, x1 - 8.0, s)
        hline(x0, e[0] - 4.0, 31.0)
        hline(e[1] + 4.0, x1, 31.0)

    def strip(top, letter, desc):
        pc.sbox(ax, 0.0, Y(top + STRIP), WP, STRIP, lw=0.0, ec="none", fc=TINT, z=4)
        run(6.0, top + STRIP / 2.0 + BL7, [(letter, INK, 8.0, "bold"), ("  " + desc, SLATEDEEP, 7.0, "normal")])

    def msg(x0, x1, off, space, text=None, letter=None, lo=None, hi=None):
        dirn = 1.0 if x1 > x0 else -1.0
        if space == "can":
            col, dash, lw = INK, (), 0.6
        else:
            col, dash, lw = SEQ[space]["color"], SEQ[space]["dashes"], 1.0
        pc.connector(ax, [(x0, Y(off)), (x1, Y(off))], color=col, lw=lw, dashes=dash, head_len=5.0,
                     head_hw=2.0, z=3)
        xt = x0 + dirn * 6.0
        if letter:
            rx = x0 + dirn * 11.0
            ring(rx, off, letter)
            xt = rx + dirn * (RING_R + 3.0)
        if text:
            e = rich(xt, off - 2.6, text, INK, "left" if dirn > 0 else "right")
            lo = min(x0, x1) + 4.0 if lo is None else lo
            hi = max(x0, x1) - 6.0 if hi is None else hi
            fit(e, lo, hi, text)

    TTL, WIN, TXMAX = K["STALE_ACK_TTL_S"], K["_ACK_WINDOW_MAX"], K["TX_MAX"]
    hb_hz = 1000 // K["DRIVER_HEARTBEAT_MS"]
    tick = K["CONTROL_RATE_HZ"] / 1000.0

    # Band a: command confirmation
    strip(HEAD, "a", "command confirmation")
    r = lambda v: s1 + v  # noqa: E731
    msg(XA, XB, r(13), "client", "Arm command numbered *c*", "c")
    note(XB + 6.0, r(13), ["queued (\u2264 %d), no wire seq yet" % TXMAX], "left", XB + 4.0, XT - 6.0)
    msg(XB, XT, r(28), "wire", "allocated as the frame leaves", "u")
    note(XT + 6.0, r(28), ["*u* stamped on read"], "left", XT + 4.0, XD - 5.0)
    msg(XD, XT, r(43), "can", "heartbeats, %d Hz" % hb_hz)
    note(XT - 6.0, r(38), ["next %g kHz tick: supervisor" % tick, "update, mode sync, ack \u2190 *u*",
                           "unless an arm is pending"], "right", XB + 6.0, XT - 4.0)
    note(XB - 6.0, r(38), ["\u2264 %d wire seqs in flight;" % WIN, "a stale *u* is freed only when",
                           "telemetry \u2265 %.1f s newer arrives" % TTL], "right", XA + 6.0, XB - 4.0)
    msg(XT, XD, r(57), "can", "targets, then closed loop")
    msg(XT, XB, r(72), "applied", "%d Hz telemetry, bytes %d\u2013%d" % (K["TELEMETRY_RATE_HZ"], tb["ack_flags"],
                                                                        tb["sync_ack"]), "a")
    note(XB - 6.0, r(72), ["echoed *u* mapped back to *c*"], "right", XA + 6.0, XB - 4.0)
    msg(XB, XA, r(87), "client", "telemetry, ack as client seq", "c")
    note(XA + 8.0, r(97), ["Arm or Resume confirmed only", "once ack \u2265 *c* and the mode agrees"], "left",
         XA + 6.0, XB - 6.0)

    # Band b: Sync barrier after an unconfirmed Arm
    strip(s2 - STRIP, "b", "Sync barrier after an unconfirmed Arm")
    r = lambda v: s2 + v  # noqa: E731
    note(XA + 8.0, r(12), ["not confirmed within %d ms: disarm" % K["arm_confirm_ms"],
                           "locally, send no disable, lock Arm"], "left", XA + 6.0, XB - 6.0)
    fx0, fx1, ftop, fbot = XA - 8.0, XT + 8.0, r(28), r(70)
    pc.sbox(ax, fx0, Y(fbot), fx1 - fx0, fbot - ftop, lw=0.5, ec=SLATE, fc="none", z=2.5)
    tw, th = width("loop", 7.0, "bold") + 9.0, 10.0
    ax.add_patch(Polygon([(fx0, Y(ftop)), (fx0 + tw, Y(ftop)), (fx0 + tw, Y(ftop + th - 3.0)),
                          (fx0 + tw - 3.0, Y(ftop + th)), (fx0, Y(ftop + th))], closed=True, facecolor=PAPER,
                         edgecolor=SLATE, linewidth=0.5, zorder=4, joinstyle="miter"))
    run(fx0 + 3.5, ftop + th / 2.0 + BL7, [("loop", INK, 7.0, "bold")])
    fit(run(fx0 + tw + 5.0, ftop + th / 2.0 + BL7,
            [("[every %d ms until resolved]" % K["SYNC_RETRY_MS"], SLATEDEEP)]), fx0, XB - 6.0, "guard")
    msg(XA, XB, r(49), "client", "Sync (%s) numbered *s*" % K["TYPE_SYNC"], "s")
    msg(XB, XT, r(63), "wire", "Sync frame, its own *u* counter", "u")
    note(XT + 14.0, r(49), ["never touches the", "supervisor, command", "buffer or actuators;",
                            "sync ack \u2190 *u*, under", "the same holdback"], "left", fx1 + 4.0, XD - 5.0)
    msg(XT, XB, r(83), "applied", "sync ack in byte %d" % tb["sync_ack"], "a")
    msg(XB, XA, r(97), "client", "sync ack mapped to *s*", "s")
    note(XA + 8.0, r(107), ["resolved once ack \u2265 *c* or", "sync ack \u2265 *s*; Arm unlocks"], "left",
         XA + 6.0, XB - 6.0)

    # Band c: link reset
    strip(s3 - STRIP, "c", "link reset")
    r = lambda v: s3 + v  # noqa: E731
    ax.add_patch(Circle((XB, Y(r(12))), 2.4, facecolor=INK, edgecolor=INK, linewidth=0.4, zorder=5))
    note(XB - 8.0, r(8), ["reset when a driver connects or", "leaves, on takeover or serial reopen"], "right",
         XA + 6.0, XB - 6.0)
    m11 = r(28)
    msg(XB, XT, m11, "wire")
    cx = XB + 9.0
    for s in ("ESC", "0x00", "END"):
        w = width(s) + 5.0
        pc.sbox(ax, cx, Y(m11) - 5.0, w, 10.0, lw=0.6, ec=SEQ["wire"]["color"], fc=PAPER, z=5)
        run(cx + w / 2.0, m11 + BL7, [(s, INK)], ha="center")
        cx += w
    fit(rich(cx + 4.0, m11 - 2.6, "ends a started frame"), XB, XT - 6.0, "ends a started frame")
    note(XT + 6.0, m11, ["decoder drops the frame"], "left", XT + 4.0, XD - 5.0)
    note(XB - 8.0, r(29), ["unstarted energizing, clear and", "Sync frames dropped; plain stops",
                           "kept without their client seq"], "right", XA + 6.0, XB - 6.0)

    def anchors(*keys):
        return [anchor(A[k]) for k in keys]

    elements = [
        ("band a", "Arm command numbered c (client seq, cobalt solid)", anchors("app_numbers_command",
                                                                                "app_cmd_seq_state")),
        ("band a", "queued (<= %d), no wire seq yet" % TXMAX, anchors("bridge_queues_without_u", "bridge_write",
                                                                      "tx_max_eviction")),
        ("band a", "u allocated as the frame leaves (wire seq, amber dashed)",
         anchors("wire_pop_allocation", "alloc_seq", "u_never_zero")),
        ("band a", "u stamped on read", anchors("teensy_stamps_command", "rx_cmd_seq")),
        ("band a", "heartbeats, %d Hz" % hb_hz, ["%s:%d" % (d["constants"]["DRIVER_HEARTBEAT_MS"]["file"],
                                                            d["constants"]["DRIVER_HEARTBEAT_MS"]["line"])]
         + anchors("arm_pending")),
        ("band a", "next 1 kHz tick: supervisor update, mode sync, ack <- u unless an arm is pending",
         anchors("tick", "update", "mode_sync", "holdback", "applied_cmd", "arm_pending")),
        ("band a", "<= %d wire seqs in flight; stale u freed only when telemetry >= %.1f s newer arrives"
         % (WIN, TTL), anchors("window_check", "prune_stale", "ttl_cutoff", "bound_stale", "finish_tx_buf")),
        ("band a", "targets, then closed loop", anchors("targets_then_closed_loop", "closed_loop_request")),
        ("band a", "50 Hz telemetry, bytes %d-%d (applied echo, sky dash-dot)" % (tb["ack_flags"], tb["sync_ack"]),
         anchors("telemetry_ack_fields") + [anchor(tb["pack_order"]),
                                            "%s:%d" % (tb["struct"]["file"], tb["struct"]["line"])]),
        ("band a", "echoed u mapped back to c", anchors("bridge_maps_back", "telemetry_acks")),
        ("band a", "telemetry, ack as client seq", anchors("json_ack_out")),
        ("band a", "Arm or Resume confirmed only once ack >= c and the mode agrees",
         anchors("app_reads_acks", "app_confirms")),
        ("band b", "not confirmed within %d ms: disarm locally, send no disable, lock Arm" % K["arm_confirm_ms"],
         anchors("app_deadline", "app_expire", "app_pause")),
        ("band b", "loop [every %d ms until resolved]" % K["SYNC_RETRY_MS"], anchors("app_retry")),
        ("band b", "Sync (0x02) numbered s", anchors("app_pause")),
        ("band b", "Sync frame, its own u counter", anchors("bridge_sync_alloc")),
        ("band b", "never touches supervisor, command buffer or actuators; sync ack <- u under holdback",
         anchors("teensy_stamps_sync", "sync_side_effect_free", "holdback", "applied_sync")),
        ("band b", "sync ack in byte %d" % tb["sync_ack"], anchors("telemetry_ack_fields")),
        ("band b", "sync ack mapped to s", anchors("telemetry_acks", "json_ack_out")),
        ("band b", "resolved once ack >= c or sync ack >= s; Arm unlocks", anchors("app_resolves")),
        ("band c", "reset when a driver connects or leaves, on takeover or serial reopen",
         anchors("reset_acks") + ["%s:%d (%s)" % (s["file"], s["line"], s["event"]) for s in d["reset_sites"]]),
        ("band c", "ESC 0x00 END ends a started frame", anchors("tx_buf_scrub", "annul_trailer")),
        ("band c", "decoder drops the frame", anchors("slip_decoder_cpp", "slip_decoder_py")),
        ("band c", "unstarted energizing, clear and Sync frames dropped; plain stops kept without client seq",
         anchors("tx_queue_scrub")),
    ]
    sidecar = {
        "data": {"path": pc.rel(DATA), "sha256": pc.sha256(DATA), "recorder": "figures/src/fig04_sequence.py",
                 "recorded_from": "dog1@%s by read-only git show; anchors found by exact source text"
                                  % pc.PIN_FULL,
                 "blob_sha256": d["blob_sha256"],
                 "drive_count_from": "%s (kNodeCount)" % pc.rel(FIG03)},
        "constants_drawn": {k: {"value": v["value"], "anchor": "%s:%d" % (v["file"], v["line"])}
                            for k, v in d["constants"].items()},
        "telemetry_ack_bytes": {"ack_flags": tb["ack_flags"], "cmd_ack": tb["cmd_ack"], "sync_ack": tb["sync_ack"],
                                "from_struct": tb["struct"]["value"]},
        "elements": [{"band": b, "drawn": s, "anchors": a} for b, s, a in elements],
        "reset_sites": d["reset_sites"],
        "encoding": {"client seq c and Sync seq s": "cobalt, solid, 1.0 pt", "wire seq u": "amber, dash (4, 2)",
                     "applied echo": "sky blue, dash-dot (4, 1.6, 1.2, 1.6)", "CAN traffic": "ink, 0.6 pt",
                     "ring": "names the number a stroke carries", "notes": "slate-deep text beside a lifeline"},
        "flags": [],
    }
    pc.save(fig, STEM, sidecar)
    pc.check_no_home_paths(pc.FIG_DIR / ("%s.pdf" % STEM), pc.FIG_DIR / ("%s.png" % STEM),
                           pc.FIG_DIR / ("%s.provenance.json" % STEM))
    print("%s: %.2f x %.2f in" % (STEM, WP / 72.0, HP / 72.0))


if __name__ == "__main__":
    main()
