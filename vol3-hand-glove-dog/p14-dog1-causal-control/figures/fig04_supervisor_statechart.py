"""Figure 4: the Teensy 4.1 supervisor statechart (dog1 firmware).

Provenance. Every mode, mode number, fault code, edge, guard constant, latch
and loop-order line drawn here is read from figures/data/fig03_supervisor.json.
figures/src/fig03_supervisor.py records that file from the dog1 sources at the
pinned commit, each checked against its git blob.

Drawing. Panel (a) is the four-mode statechart with the tinted armed superstate
(Active and Holding) and numbered edges 1-8 mapping to the source anchors in
the sidecar. Panel (b) shows the single-pass 1 kHz loop order and the sky-blue
tick where the applied acknowledgement advances. Panel (c) is the outage
re-latch inset (300 ms and 50 ms frame spacing to scale).
"""

from __future__ import annotations

import json
import math

import _p14common as pc

tk = pc.setup()
C, INK, SLATEDEEP, SLATE = pc.C, pc.INK, pc.SLATEDEEP, pc.SLATE
HAIR, TINT, PAPER = pc.HAIR, pc.TINT, pc.PAPER
STEM = "fig04_supervisor_statechart"
DATA = pc.DATA_DIR / "fig03_supervisor.json"

EDGES = [(1, "Idle", "Active"), (2, "Idle", "Fault"), (3, "Active", "Holding"), (4, "Holding", "Active"),
         (5, "armed", "Idle"), (6, "armed", "Fault"), (7, "Fault", "Idle"), (8, "any", "Fault")]
LATCHES = ("arm request", "resume request", "disarm request", "command timed out", "clear request",
           "turn lost", "awaiting clear", "closed loop seen")
WORDS = {8: "eight", 10: "ten", 12: "twelve"}
LH = 8.5


def ms(v):
    v = float(v)
    return "%g s" % (v / 1000.0) if v >= 1000.0 and v % 1000.0 == 0 else "%g ms" % v


def load():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    if d["pin"] != pc.PIN_FULL or d["repo"] != pc.REPO:
        raise SystemExit("fig04 data is not from %s@%s" % (pc.REPO, pc.PIN))
    if [(e["n"], e["from"], e["to"]) for e in d["edges"]] != EDGES:
        raise SystemExit("unexpected edge list in fig04 data")
    if tuple(l["latch"] for l in d["latches"]) != LATCHES:
        raise SystemExit("unexpected latch list in fig04 data")
    if d["modes"] != {"Idle": 0, "Active": 1, "Holding": 2, "Fault": 3}:
        raise SystemExit("unexpected modes in fig04 data")
    fc = d["fault_codes"]
    if len(fc) != 9 or fc.get("None") != 0 or fc.get("TurnLost") != 6:
        raise SystemExit("unexpected fault codes in fig04 data")
    ef = d["enter_fault"]
    members = {l["member"] for l in d["latches"]}
    if (set(ef["keeps"]) != {"turn_lost_", "closed_loop_seen_"} or set(ef["clears"]) & set(ef["keeps"])
            or set(ef["clears"]) | set(ef["keeps"]) != members):
        raise SystemExit("entering Fault does not split the latches as drawn")
    t = d["tick"]
    starts = [t[k]["lines"][0] for k in d["tick_order"]]
    if starts != sorted(starts) or not (t["link_read"]["lines"][0] < t["tick_gate"]["lines"][0]
                                        < t["update"]["lines"][0] < t["mode_sync"]["lines"][0]
                                        < t["applied_ack"]["lines"][0]):
        raise SystemExit("loop order in fig04 data differs from the strip")
    turn = next(l for l in d["latches"] if l["latch"] == "turn lost")
    if turn["cleared_lines"][1]:
        raise SystemExit("turn lost has a clear site; the table says reboot only")
    nodes = d["code_constants"]["kNodeCount"]
    parts = [int(p["value"]) for p in nodes["parts"]]
    if int(nodes["value"]) != parts[0] * parts[1]:
        raise SystemExit("drive count is not legs x joints")
    return d


def values(d):
    K = {k: v["value"] for k, v in d["constants"].items()}
    CC = {k: v["value"] for k, v in d["code_constants"].items()}
    return K, CC


def check_manuscript(d):
    K, CC = values(d)
    cap = " ".join(pc.caption_of(STEM).split())
    need_cap = ["\\texttt{%s~(%d)}" % (m, n) for m, n in d["modes"].items()]
    need_cap += [
        "\\texttt{TurnLost}",
        "re-latching outage freshness inset",
        "\\tkqty{%d}{\\milli\\second} command outage" % K["COMMAND_TIMEOUT_MS"],
        "sky-blue loop tick",
        "strictly after supervisor update and mode synchronization",
        "only while no arm request is pending",
        "on a host and in simulation",
    ]
    miss = [n for n in need_cap if n not in cap]
    if miss:
        raise SystemExit("fig04 caption lacks: %s" % "; ".join(miss))
    e5 = next(e for e in d["edges"] if e["n"] == 5)
    e3 = next(e for e in d["edges"] if e["n"] == 3)
    active_disarm = next(a for a in e5["anchors"] if a["what"].startswith("Active"))
    rl = d["relatch_on_outage"]
    nodes = int(CC["kNodeCount"])
    pc.require_in_tex(
        "\\tkqty{%d}{\\milli\\second} command watchdog" % K["COMMAND_TIMEOUT_MS"],
        "\\tkqty{%d}{\\milli\\second} without heartbeat" % K["DRIVER_FEEDBACK_TIMEOUT_MS"],
        "fails to enter within \\tkqty{%d}{\\milli\\second}" % K["DRIVER_FEEDBACK_TIMEOUT_MS"],
        "$\\theta_{\\text{tilt}} > \\tkqty{%g}{\\degree}$" % K["TILT_FAULT_DEG"],
        "stale/non-finite for \\tkqty{%d}{\\milli\\second}" % K["TILT_FAULT_MS"],
        "> \\tkqty{%g}{\\radian}$ across %s \\tkqty{%d}{\\milli\\second} elapsed-time slots (a \\tkqty{%g}{\\second} rolling window)"
        % (K["FOLLOW_ERROR_MAX_RAD"], WORDS[K["FOLLOW_ERROR_WINDOW_MS"] // K["FOLLOW_ERROR_MS"]],
           K["FOLLOW_ERROR_MS"], K["FOLLOW_ERROR_WINDOW_MS"] / 1000.0),
        "faulting at ${\\ge}\\,\\tkqty{%d}{\\milli\\second}$ cumulative violation" % K["FOLLOW_ERROR_MS"],
        "\\tkqty{%s}{\\milli\\second} \\texttt{awaiting\\_clear\\_} CAN drain" % CC["kClearDrainMs"],
        "\\texttt{jointPoseAllowed(leg, %g\\,q)}" % K["ARM_POSE_SCALE"],
        "within \\tkqty{%d}{\\milli\\second} and indicates body inclination ${\\le}\\,\\tkqty{%g}{\\degree}$"
        % (K["IMU_STALE_MS"], K["TILT_FAULT_DEG"]),
        "returning after a gap ${\\ge}\\,\\tkqty{%d}{\\milli\\second}$" % K["DRIVER_RESTART_GAP_MS"],
        "watchdog bit (\\texttt{%s})" % CC["kWatchdogExpired"],
        "\\texttt{axis\\_state~==~%s}" % CC["kAxisClosedLoop"],
        "All %s drives report zero error" % WORDS[nodes],
        "single \\tkqty{%g}{\\kilo\\hertz} tick" % (K["CONTROL_RATE_HZ"] / 1000.0),
        "\\tkpath{safety.cpp}:%d\\nobreakdash--%d, %d\\nobreakdash--%d, %d\\nobreakdash--%d" % tuple(x for a in rl for x in a["lines"]),
        "\\tkpath{safety.cpp}:%d\\nobreakdash--%d" % (active_disarm["lines"][0], e3["anchors"][0]["lines"][1]),
        *["\\texttt{%s~(%d)}" % (name, n) for name, n in d["fault_codes"].items() if n > 0],
    )


def main():
    d = load()
    check_manuscript(d)
    K, CC = values(d)
    NODES = int(CC["kNodeCount"])
    DRAIN = int(CC["kClearDrainMs"])
    T_CMD = K["COMMAND_TIMEOUT_MS"]
    FB = K["DRIVER_FEEDBACK_TIMEOUT_MS"]
    PERIOD = d["app_command_period_ms"]["value"]

    T = 204.0                      # top of band 2 (panels b and c)
    BOT_END = T + 78.0             # clean bottom edge (no italic footer)
    H_in = math.ceil((BOT_END + 4.0) / 72.0 * 100.0) / 100.0
    fig, ax, WP, HP = pc.schematic_figure("wide", H_in)

    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Circle

    rend = fig.canvas.get_renderer()
    _, h_lp, d_lp = rend.get_text_width_height_descent("lp", FontProperties(size=7.0), ismath=False)
    BL7 = (h_lp / 2.0 - d_lp) * 72.0 / fig.dpi

    def Y(off):
        return HP - off

    def width(s, size=7.0, weight="normal", style="normal"):
        return pc.text_size_pt(fig, s, size, weight, style)[0]

    def run(x, off, parts, ha="left"):
        full = [tuple(p) + (INK, 7.0, "normal", "normal", 4.0)[len(p) - 1:] for p in parts]
        ws = [pc.text_advance_pt(s, size, wt, st) for s, _, size, wt, st, _ in full]
        total = sum(ws) + sum(p[5] for p in full[:-1])
        cx = {"left": x, "right": x - total, "center": x - total / 2.0}[ha]
        x0 = cx
        for (s, col, size, wt, st, gap), w in zip(full, ws):
            pc.label(ax, cx, Y(off + BL7), s, size=size, color=col, ha="left", va="baseline",
                     weight=wt, style=st)
            cx += w + gap
        return x0, x0 + total

    def fit(extent, x_max, what, x_min=-1e9):
        if extent[1] > x_max + 1e-6 or extent[0] < x_min - 1e-6:
            raise SystemExit("fig04: %s runs over its slot (%.1f-%.1f pt, slot %.1f-%.1f)"
                             % (what, extent[0], extent[1], x_min, x_max))
        return extent

    def rise_icon(x, off):
        yb = Y(off + BL7)
        ax.plot([x, x + 2.2, x + 2.2, x + 4.4], [yb, yb, yb + 4.2, yb + 4.2], color=INK, lw=0.6,
                linestyle="-", solid_joinstyle="miter", solid_capstyle="butt", zorder=6)

    def icon_run(x, off, s, color=INK, ha="left"):
        w = 4.4 + 2.2 + width(s)
        x0 = x if ha == "left" else x - w
        rise_icon(x0, off)
        run(x0 + 6.6, off, [(s, color)])
        return x0, x0 + w

    def hline(x0, x1, off, color=SLATE, lw=0.5, dashes=None, z=2.6):
        ls = "-" if not dashes else (0, dashes)
        ax.plot([x0, x1], [Y(off), Y(off)], color=color, lw=lw, linestyle=ls, solid_capstyle="butt",
                dash_capstyle="butt", zorder=z)

    def vline(x, off0, off1, color=SLATE, lw=0.5, dashes=None, z=2.6):
        ls = "-" if not dashes else (0, dashes)
        ax.plot([x, x], [Y(off0), Y(off1)], color=color, lw=lw, linestyle=ls, solid_capstyle="butt",
                dash_capstyle="butt", zorder=z)

    def edge(pts, lw=0.6, head=(4.2, 1.7)):
        pc.connector(ax, [(x, Y(o)) for x, o in pts], color=INK, lw=lw, radius=3.0,
                     head_len=head[0], head_hw=head[1], z=3)

    def num(x, off, n):
        pc.circled(ax, x, Y(off), n, size=7)

    # ================================================================ panel a
    run(6.0, 9.0, [("a", INK, 8.0, "bold")])

    BOX = {"Idle": (6.0, 96.0, 20.0, 54.0), "Fault": (6.0, 96.0, 110.0, 144.0),
           "Active": (304.0, 450.0, 20.0, 54.0), "Holding": (304.0, 450.0, 110.0, 144.0)}
    DESC = {"Idle": "drives limp", "Active": "tracking commands", "Holding": "holding last targets",
            "Fault": "e-stop all, latched"}

    pc.sbox(ax, 292.0, Y(150.0), 170.0, 146.0, lw=0.0, ec="none", fc=TINT, z=1.0)
    run(298.0, 12.0, [("armed: drives in closed loop", SLATEDEEP)])

    for name, (x0, x1, top, bot) in BOX.items():
        fault = name == "Fault"
        armed = name in ("Active", "Holding")
        pc.rbox(ax, x0, Y(bot), x1 - x0, bot - top, r=4.0, lw=1.0 if fault else 0.5,
                ec=C["vermilion"] if fault else INK, fc=PAPER if armed else TINT, z=2)
        cx = (x0 + x1) / 2.0
        run(cx, top + 12.5, [(name, INK, 8.0, "bold", "normal", 2.6), ("(%d)" % d["modes"][name], SLATEDEEP)],
            ha="center")
        fit(run(cx, top + 23.5, [(DESC[name], SLATEDEEP)], ha="center"), x1 - 3.0, DESC[name], x0 + 3.0)

    # Boot pseudo-state (shifted right of panel label 'a').
    ax.add_patch(Circle((24.0, Y(9.0)), 2.2, facecolor=INK, edgecolor=INK, lw=0.3, zorder=4))
    edge([(24.0, 11.2), (24.0, 20.0)], head=(3.6, 1.5))
    run(29.5, 9.0, [("boot", SLATEDEEP)])

    # (5) armed -> Idle
    edge([(292.0, 26.0), (96.0, 26.0)])
    run(104.0, 11.0, [("enable low (latched)", INK)])
    run(104.0, 19.5, [("checked before the outage", SLATEDEEP)])
    num(270.0, 26.0, 5)

    # (1) Idle -> Active
    edge([(96.0, 48.0), (304.0, 48.0)])
    icon_run(104.0, 41.0, "enable")
    guards = [
        "[%d drives fresh and error free]" % NODES,
        "[each heard \u2265 %d ms after a clear; else wait]" % DRAIN,
        "[%g \u00d7 pose inside the joint envelope]" % K["ARM_POSE_SCALE"],
        "[IMU fresh within %s, tilt \u2264 %g\u00b0]" % (ms(K["IMU_STALE_MS"]), K["TILT_FAULT_DEG"]),
    ]
    for i, g in enumerate(guards):
        fit(run(104.0, 55.5 + LH * i, [(g, SLATEDEEP)]), 262.0, g)
    run(104.0, 55.5 + LH * 4, [("/ ordered closed-loop handoff", SLATEDEEP)])
    num(270.0, 48.0, 1)

    # (6) armed -> Fault
    edge([(292.0, 127.0), (96.0, 127.0)])
    run(104.0, 135.5, [("runtime fault while armed", INK)])
    faults = [
        "drive silent for %s, or drive error" % ms(FB),
        "drive leaves closed loop (or not in it by %s)" % ms(FB),
        "tilt > %g\u00b0 or IMU stale for %s" % (K["TILT_FAULT_DEG"], ms(K["TILT_FAULT_MS"])),
        "following error > %g rad for %s in %s" % (K["FOLLOW_ERROR_MAX_RAD"], ms(K["FOLLOW_ERROR_MS"]),
                                                    ms(K["FOLLOW_ERROR_WINDOW_MS"])),
    ]
    for i, f in enumerate(faults):
        fit(run(104.0, 144.0 + LH * i, [(f, SLATEDEEP)]), 286.0, f)
    num(270.0, 127.0, 6)

    # (3) Active -> Holding
    edge([(322.0, 54.0), (322.0, 110.0)])
    num(322.0, 64.0, 3)
    run(329.0, 64.0, [("outage \u2265 %s" % ms(T_CMD), INK)])
    run(329.0, 72.5, [("/ re-latch enable, resume", SLATEDEEP)])

    # (4) Holding -> Active
    edge([(432.0, 110.0), (432.0, 54.0)])
    num(432.0, 88.0, 4)
    icon_run(425.0, 88.0, "resume", ha="right")
    run(425.0, 96.5, [("[enable high, no disarm]", SLATEDEEP)], ha="right")

    # (2) Idle -> Fault
    edge([(16.0, 54.0), (16.0, 110.0)])
    num(16.0, 62.0, 2)
    run(23.0, 62.0, [("arm refused", INK)])
    run(23.0, 70.5, [("[a guard fails]", SLATEDEEP)])

    # (7) Fault -> Idle
    edge([(88.0, 110.0), (88.0, 54.0)])
    num(88.0, 82.0, 7)
    run(81.0, 82.0, [("clear fault", INK)], ha="right")
    run(81.0, 90.5, [("[turn not lost,", SLATEDEEP)], ha="right")
    run(81.0, 99.0, [("all drives answer]", SLATEDEEP)], ha="right")

    # (8) any mode -> Fault
    ax.add_patch(Circle((51.0, Y(190.0)), 2.6, facecolor=INK, edgecolor=INK, lw=0.3, zorder=4))
    edge([(51.0, 187.4), (51.0, 144.0)], lw=1.0, head=(5.0, 2.1))
    num(51.0, 165.0, 8)
    run(45.5, 190.0, [("any mode", SLATEDEEP)], ha="right")
    run(57.0, 190.0, [("drive restart: permanent until reboot", INK)])

    # ================================================================ panels b & c
    hline(6.0, WP - 6.0, T - 4.0, color=HAIR, lw=0.5)
    rows = [
        ("rising enable in Idle", "used; enable low; outage"),
        ("rising resume in Holding", "used; enable low; outage"),
        ("enable low while armed", "Idle reached"),
        ("first frame after \u2265 %s, Active" % ms(T_CMD), "next update"),
        ("clear fault in Fault, turn kept", "next update"),
        ("heartbeat returns after \u2265 %s gap, or back without %s"
         % (ms(K["DRIVER_RESTART_GAP_MS"]), CC["kWatchdogExpired"]),
         "never; reboot only"),
        ("Fault \u2192 Idle clear", "heartbeat \u2265 %d ms later" % DRAIN),
        ("closed-loop heartbeat while armed", "next arm"),
    ]

    # Panel b: Order within one loop pass (bold panel letter 'b', no bold chart title).
    run(6.0, T + 9.0 - BL7, [("b", INK, 8.0, "bold", "normal", 4.5), ("single loop pass", SLATEDEEP)])
    xs = (26.0, 74.0, 122.0, 174.0)
    bx0, bx1, boff = 50.0, 200.0, T + 22.0
    tick_label = "%g kHz tick" % (K["CONTROL_RATE_HZ"] / 1000.0)
    lx = run((bx0 + bx1) / 2.0, boff, [(tick_label, SLATEDEEP)], ha="center")
    hline(bx0, lx[0] - 3.0, boff, color=SLATEDEEP, lw=0.5)
    hline(lx[1] + 3.0, bx1, boff, color=SLATEDEEP, lw=0.5)
    vline(bx0, boff, boff + 2.5, color=SLATEDEEP, lw=0.5)
    vline(bx1, boff, boff + 2.5, color=SLATEDEEP, lw=0.5)
    pc.connector(ax, [(6.0, Y(T + 34.0)), (214.0, Y(T + 34.0))], color=SLATEDEEP, lw=0.6, head_len=3.6,
                 head_hw=1.5, z=3)
    for x in xs[:3]:
        vline(x, T + 31.5, T + 36.5, color=INK, lw=0.6, z=4)
    vline(xs[3], T + 28.5, T + 39.5, color=C["sky"], lw=1.8, z=4)
    run(xs[0], T + 46.0, [("read link", INK)], ha="center")
    run(xs[1], T + 46.0, [("update", INK)], ha="center")
    run(xs[2], T + 46.0, [("mode sync", INK)], ha="center")
    run(xs[3], T + 46.0, [("ack \u2190", INK, 7.0, "normal", "normal", 2.0), ("u", INK, 7.0, "normal", "italic")],
        ha="center")
    run(xs[0], T + 55.0, [("stamp", SLATEDEEP, 7.0, "normal", "normal", 2.0),
                          ("u", SLATEDEEP, 7.0, "normal", "italic")], ha="center")
    fit(run(xs[3], T + 55.0, [("if no arm pending", SLATEDEEP)], ha="center"), 220.0, "if no arm pending")
    note_b = fit(run(6.0, T + 71.0, [("Fault clears 6 latches (keeps turn lost, closed loop).", SLATEDEEP)]),
                 220.0, "fault latch note")

    # Panel c: Outage re-latch inset (>= 24 pt clear of note_b).
    ix0, xw0, xw1 = 248.0, 304.0, 458.0
    if ix0 - note_b[1] < 20.0:
        raise SystemExit("fig04: gap between panel b and c bottom notes is %.1f pt (< 20 pt)" % (ix0 - note_b[1]))
    pt_per_ms = 50.0 / T_CMD
    xL = 326.0
    xR = xL + T_CMD * pt_per_ms
    xF = xL + 1.5 * T_CMD * pt_per_ms
    run(ix0, T + 9.0 - BL7, [("c", INK, 8.0, "bold", "normal", 4.5), ("outage re-latch", SLATEDEEP)])
    fit(run(xF, T + 9.0 - BL7, [("first frame back", SLATEDEEP)], ha="center"), WP - 4.0, "first frame back")
    r1, r2, r3, a = T + 22.0, T + 35.0, T + 48.0, 3.0
    for off, s in ((r1, "enable sent"), (r2, "fresh"), (r3, "stored enable")):
        run(300.0, off, [(s, SLATEDEEP)], ha="right")

    def wave(points, off):
        xs_, ys_ = zip(*[(x, Y(off + (a if lvl == 0 else -a))) for x, lvl in points])
        ax.plot(xs_, ys_, color=INK, lw=0.8, linestyle="-", solid_joinstyle="miter",
                solid_capstyle="butt", zorder=4)

    wave([(xw0, 0), (xL, 0)], r1)
    wave([(xF, 1), (xw1, 1)], r1)
    step = PERIOD * pt_per_ms
    for k in range(3):
        ax.add_patch(Circle((xL - k * step, Y(r1 + a)), 1.2, facecolor=INK, edgecolor="none", zorder=5))
    k = 0
    while xF + k * step <= xw1 - 1.0:
        ax.add_patch(Circle((xF + k * step, Y(r1 - a)), 1.2, facecolor=INK, edgecolor="none", zorder=5))
        k += 1
    fit(run((xL + xR) / 2.0, r1, [("no frames", SLATEDEEP)], ha="center"), xR - 2.0, "no frames", xL + 2.0)
    wave([(xw0, 1), (xR, 1), (xR, 0), (xF, 0), (xF, 1), (xw1, 1)], r2)
    wave([(xw0, 0), (xR, 0), (xR, 1), (xw1, 1)], r3)
    vline(xL, T + 13.0, T + 59.5, color=SLATE, lw=0.5, dashes=(0.8, 1.6), z=2.5)
    vline(xR, T + 13.0, T + 59.5, color=SLATE, lw=0.5, dashes=(0.8, 1.6), z=2.5)
    vline(xF, T + 13.0, T + 52.0, color=SLATEDEEP, lw=0.6, dashes=(2.5, 1.5), z=2.5)
    pc.connector(ax, [(xL, Y(T + 57.0)), (xR, Y(T + 57.0))], color=SLATEDEEP, lw=0.5, head_start=True,
                 head_len=3.0, head_hw=1.2, z=3)
    run((xL + xR) / 2.0, T + 63.0, [(ms(T_CMD), SLATEDEEP)], ha="center")
    fit(run(ix0, T + 71.0, [("Re-latch sets enable/resume high; first frame cannot rise.", SLATEDEEP)]),
        WP - 4.0, "relatch summary")

    def anchors(e):
        return ["%s:%s %s" % (a["file"], "%d-%d" % tuple(a["lines"]) if a["lines"][0] != a["lines"][1]
                              else "%d" % a["lines"][0], a["what"]) for a in e["anchors"]]

    plain = {1: "enable rises in Idle; four guards; ordered closed-loop handoff",
             2: "arm refused: a guard fails", 3: "outage >= %d ms; re-latch enable and resume" % T_CMD,
             4: "resume rises; enable high, no disarm pending", 5: "enable low while armed (latched)",
             6: "runtime fault while armed", 7: "clear fault; turn not lost, all drives answer",
             8: "any mode: drive restart (turn lost), permanent until reboot"}
    sidecar = {
        "data": {"path": pc.rel(DATA), "sha256": pc.sha256(DATA)},
        "recorder": "figures/src/fig03_supervisor.py",
        "source_blob_sha256": d["blob_sha256"],
        "edges": [{"n": e["n"], "from": e["from"], "to": e["to"], "label": plain[e["n"]],
                   "anchors": anchors(e)} for e in d["edges"]],
        "latch_table": [{"latch": l["latch"], "member": l["member"], "set_when": r[0], "cleared_when": r[1],
                         "set_at": "%s:%d" % tuple(l["set_line"]),
                         "cleared_at": "%s:%s" % (l["cleared_lines"][0],
                                                  ",".join(str(n) for n in l["cleared_lines"][1]) or "none")}
                        for l, r in zip(d["latches"], rows)],
        "enter_fault": {"anchor": "%s:%d-%d" % ((d["enter_fault"]["anchor"]["file"],)
                                                + tuple(d["enter_fault"]["anchor"]["lines"])),
                        "clears": d["enter_fault"]["clears"], "keeps": d["enter_fault"]["keeps"]},
        "fault_codes": d["fault_codes"],
        "fault_codes_anchor": "%s:%d-%d" % ((d["fault_codes_anchor"]["file"],)
                                            + tuple(d["fault_codes_anchor"]["lines"])),
        "constants": {k: {"value": v["value"], "cad/parameters.py line": v["parameters_py_line"],
                          "generated header line": v["generated_header_line"]}
                      for k, v in d["constants"].items()},
        "code_constants": {k: {"value": v["value"],
                               "at": ("%s:%s" % (v["file"], v["line"])) if "line" in v else
                               "%s, product of %s" % (v["file"], " x ".join(
                                   "%s:%d (%s)" % (p["file"], p["line"], p["what"]) for p in v["parts"]))}
                           for k, v in d["code_constants"].items()},
        "app_command_period_ms": d["app_command_period_ms"],
        "loop_order": [{"step": k, "at": "%s:%s" % (d["tick"][k]["file"], "-".join(
            str(n) for n in sorted(set(d["tick"][k]["lines"]))))} for k in d["tick_order"]],
        "flags": [],
    }
    pc.save(fig, STEM, sidecar=sidecar)
    print("wrote %s (%.2f x %.2f in)" % (STEM, WP / 72.0, HP / 72.0))


if __name__ == "__main__":
    main()
