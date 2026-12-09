"""Figure 6: the browser arm statechart and its power-risk latches (dog1 app).

Provenance. Every state, edge, tick count, level, constant and latch drawn here
is read from figures/data/fig05_latches.json. figures/src/fig05_latches.py
records that file from the dog1 sources at the pinned commit and runs the real
ArmSequencer under node to record enable/resume bits per tick.

Drawing. Panel (a) is the statechart (off, tinted armed superstate containing
arming, resuming, on) with recorded waveforms. Panel (b) is the latch table
covering the four latches plus viewerIdleSafe. Hollow mauve triangles plus bold
parenthesized markers (1), (2), (3) mark the three open browser boundaries at
commit 3b88c5e.
"""

from __future__ import annotations

import json
import math

import _p14common as pc

tk = pc.setup()
C, INK, SLATEDEEP, SLATE = pc.C, pc.INK, pc.SLATEDEEP, pc.SLATE
HAIR, TINT, PAPER = pc.HAIR, pc.TINT, pc.PAPER
STEM = "fig06_app_power_risk_latches"
DATA = pc.DATA_DIR / "fig05_latches.json"
LH = 8.2
WORDS = {2: "two", 3: "three", 4: "four", 5: "five"}
DISARM_LINES = [138, 252, 308, 412, 445, 530, 564, 628, 978]
EDGE_SITES = {"E7a": [978], "E7b": [138], "E7c": [252, 308, 412, 445, 530, 564, 628]}


def _steps(rows):
    return [r for r in rows if r["op"] == "step"]


def _bits(rows, state):
    return [(r["enable"], r["resume"]) for r in _steps(rows) if r["before"] == state]


def _op(rows, i, op, before, after):
    r = rows[i]
    if (r["op"], r["before"], r["after"]) != (op, before, after):
        raise SystemExit("fig06 trace: expected %s %s->%s at %d, got %s" % (op, before, after, i, r))


def load():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    if d["pin"] != pc.PIN_FULL or d["repo"] != pc.REPO:
        raise SystemExit("fig06 data is not from %s@%s" % (pc.REPO, pc.PIN))
    sites = d["disarm_sites"]
    if ([s["line"] for s in sites] != DISARM_LINES
            or any(s["file"] != "app/src/main.js" or "arm.disarm()" not in s["text"] for s in sites)):
        raise SystemExit("fig06: arm.disarm() call sites differ from three disarm edges")
    K = {k: v["value"] for k, v in d["constants"].items()}
    low = K["lowCycles"]
    tr = d["traces"]
    if tr["low_cycles"] != low:
        raise SystemExit("fig06: traced sequencer used %s low cycles, source default is %s"
                         % (tr["low_cycles"], low))
    T = tr["traces"]
    off, idle, hold = T["off"], T["arm_from_idle"], T["arm_from_holding"]
    if _bits(off, "off") != [(False, False)] * len(_steps(off)) or not _steps(off):
        raise SystemExit("fig06: off does not send enable low")
    _op(idle, 0, "arm:idle", "off", "arming")
    arming = _bits(idle, "arming")
    if arming != [(False, False)] * low or _steps(idle)[low - 1]["after"] != "on":
        raise SystemExit("fig06: arming from Idle is not %d low ticks then on" % low)
    on_bits = set(_bits(idle, "on")) | set(_bits(hold, "on"))
    if on_bits != {(True, False)}:
        raise SystemExit("fig06: on does not hold enable high, resume low")
    want_resume = [(True, False)] * low + [(True, True)] * low
    for name, op in (("arm_from_holding", "arm:holding"), ("arm_from_active_while_off", "arm:active")):
        _op(T[name], 0, op, "off", "resuming")
        if _bits(T[name], "resuming") != want_resume:
            raise SystemExit("fig06: %s does not resume as drawn" % name)
    adopt = T["adopt_before_tick1"]
    _op(adopt, 0, "arm:idle", "off", "arming")
    _op(adopt, 1, "adopt", "arming", "resuming")
    if _bits(adopt, "resuming") != want_resume or _bits(adopt, "arming"):
        raise SystemExit("fig06: adopting before tick 1 does not resume as drawn")
    hfo = T["arm_holding_from_on"]
    k = next(i for i, r in enumerate(hfo) if r["op"] == "arm:holding")
    _op(hfo, k, "arm:holding", "on", "resuming")
    if _bits(hfo[k:], "resuming") != want_resume:
        raise SystemExit("fig06: Arm in Holding from on does not resume as drawn")
    rep = T["arm_repeat_while_arming"]
    if not any(r["op"] == "arm:idle" and r["before"] == "arming" and r["after"] == "arming" for r in rep):
        raise SystemExit("fig06: repeated Arm while arming is not a no-op")
    if not any(r["op"] == "arm:idle" and r["before"] == "on" and r["after"] == "on"
               for r in T["arm_repeat_while_on"]):
        raise SystemExit("fig06: repeated Arm while on is not a no-op")
    _op(T["arm_in_fault"], 0, "arm:fault", "off", "off")
    dis = T["disarm_from_on"]
    k = next(i for i, r in enumerate(dis) if r["op"] == "disarm")
    _op(dis, k, "disarm", "on", "off")
    if _bits(dis[k:], "off") != [(False, False)] * len(_steps(dis[k:])):
        raise SystemExit("fig06: Disarm does not return to enable low")
    return d


def values(d):
    K = {k: v["value"] for k, v in d["constants"].items()}
    T = d["traces"]["traces"]
    bits = {
        "off": _bits(T["off"], "off")[0],
        "arming": _bits(T["arm_from_idle"], "arming"),
        "resuming": _bits(T["arm_from_holding"], "resuming"),
        "on": _bits(T["arm_from_idle"], "on")[0],
    }
    return K, bits


def check_manuscript(d):
    K, bits = values(d)
    A = d["anchors"]
    period, low = K["command_period_ms"], K["lowCycles"]
    if 1000 % period:
        raise SystemExit("fig06: command period does not give a whole rate")
    cap = " ".join(pc.caption_of(STEM).split())
    vis = A["viewer_idle_safe"]["lines"]
    need_cap = [
        "arm statechart (\\texttt{off}, \\texttt{arming}, \\texttt{resuming}, \\texttt{on})",
        "(\\texttt{unconfirmedPowerRisk}, \\texttt{localDisarmPending}, \\texttt{awaitingSync}, and "
        "\\texttt{backgroundDisarmBlocked})",
        "\\texttt{viewerIdleSafe} (\\texttt{app/src/main.js}, lines~%d--%d)" % tuple(vis),
        "Hollow mauve triangles mark three open boundaries",
        "(1)~reconnect after unconfirmed \\texttt{Arm} from \\texttt{Idle}",
        "(2)~viewer \\texttt{Disarm} during lagging \\texttt{Idle}",
        "(3)~\\texttt{isRebootIdleFromArmed} omitting \\texttt{syncAck~===~null}",
    ]
    miss = [n for n in need_cap if n not in cap]
    if miss:
        raise SystemExit("fig06 caption lacks: %s" % "; ".join(miss))
    n_lo = sum(1 for b in bits["resuming"] if b == (True, False))
    n_hi = sum(1 for b in bits["resuming"] if b == (True, True))

    def span(key):
        a = A[key]["lines"]
        return "%d\\nobreakdash--%d" % tuple(a) if a[0] != a[1] else "%d" % a[0]

    pc.require_in_tex(
        "%s low ticks (\\tkqty{%d}{\\milli\\second})" % (WORDS[len(bits["arming"])], len(bits["arming"]) * period),
        "\\texttt{enable} on tick~%d" % (low + 1),
        "%s ticks with \\texttt{\\{enable:true,~resume:false\\}} followed by %s ticks with "
        "\\texttt{\\{enable:true,~resume:true\\}}" % (WORDS[n_lo], WORDS[n_hi]),
        "\\texttt{arm\\_confirm\\_ms}~$= \\tkqty{%d}{\\milli\\second}$" % K["arm_confirm_ms"],
        "fresh telemetry (${<}\\,\\tkqty{%d}{\\milli\\second}$ old)" % K["TELEMETRY_STALE_MS"],
        "\\tkqty{%d}{\\milli\\second} command timeout and \\tkqty{%d}{\\milli\\second} feedback timeout"
        % (K["command_timeout_ms"], K["arm_confirm_ms"] - K["command_timeout_ms"]),
        "every \\tkqty{%d}{\\milli\\second} until either" % K["SYNC_RETRY_MS"],
        "\\texttt{unconfirmedPowerRisk} (\\tkpath{main.js}:%s, %s)" % (span("decl_power_risk"), span("connect_reset")),
        "\\texttt{localDisarmPending} (\\tkpath{main.js}:%s, %s)"
        % (span("decl_local_disarm_pending"), span("disarm_now")),
        "streaming \\tkqty{%d}{\\hertz} \\texttt{enable:false}" % (1000 // period),
        "\\texttt{backgroundDisarmBlocked()} (\\tkpath{main.js}:%s)" % span("background_disarm_blocked"),
        "held across \\num{%d}~consecutive command" % K["CLEAR_FAULT_CYCLES"],
        "\\texttt{viewerIdleSafe} (\\tkpath{main.js}:%s)" % span("viewer_idle_safe"),
        "\\tkqty{100}{\\milli\\second} wall-clock debounce",
        "Reconnect immediately after an unconfirmed \\textup{\\texttt{Arm}} from \\textup{\\texttt{Idle}}:",
        "Viewer \\textup{\\texttt{Disarm}} during a lagging \\textup{\\texttt{Idle}}:",
        "False brownout disarm in \\textup{\\texttt{isRebootIdleFromArmed}}:",
    )


def main():
    d = load()
    check_manuscript(d)
    K, BITS = values(d)
    PERIOD = K["command_period_ms"]
    HZ = 1000 // PERIOD
    STALE = K["TELEMETRY_STALE_MS"]
    CONFIRM = K["arm_confirm_ms"]
    N_ARM, N_RES = len(BITS["arming"]), len(BITS["resuming"])

    rows = [
        (("power risk", "unconfirmed"),
         ["an enable frame is sent, or", "telemetry shows Active or Holding"],
         ["notices warn the robot may be", "powered; carried across",
          "reconnect and viewer demotion"],
         ["Fault, or causal Idle (ack/sync)",
          (1, "reconnect after Arm from Idle:"), (None, "lagging Idle clears it"),
          (3, "isRebootIdleFromArmed omits"), (None, "syncAck === null (emits disable)")]),
        (("local disarm", "pending"),
         ["Disarm while armed or paused, or", "robot possibly powered or unknown",
          (2, "viewer Disarm during lagging"), (None, "Idle does not set it")],
         ["enable low streamed at %d Hz;" % HZ, "Arm button locked"],
         ["Fault, or Idle with ack \u2265 disarm seq;", "also link loss, reconnect, demotion"]),
        (("awaitingSync", "(causal sync)"),
         ["Arm or Resume unconfirmed after", "%d ms, or telemetry \u2265 %d ms old" % (CONFIRM, STALE)],
         ["no commands, not even enable low;", "Sync every %d ms; Arm locked" % K["SYNC_RETRY_MS"]],
         ["ack \u2265 *c* or sync ack \u2265 *s*; also Fault,", "drop to Idle, Disarm, link loss,",
          "reconnect, demotion"]),
        (("background", "disarm blocked"),
         ["arm off, no Disarm or fault clear", "pending, robot Active or Holding,",
          "or no causal Idle or Fault yet"],
         ["the %d Hz loop sends nothing:" % HZ, "no uncommanded limp drop"],
         ["re-evaluated for every command;", "ends on Disarm, Arm, causal Idle",
          "or Fault, or Clear fault (%d cmds)" % K["CLEAR_FAULT_CYCLES"]]),
    ]
    guard = (("viewer", "demotion guard"),
             ["for a viewer demoted while power risk was set, a lagging Idle clears the risk only if the",
              "previous mode was not Idle or the frame carries an ack or sync ack (no wall-clock debounce)"])

    def n_lines(row):
        return max(len(c) for c in row)

    T = 162.0
    HEAD_RULE = T + 12.5
    heights = [LH * n_lines(r) + 4.2 for r in rows] + [LH * n_lines(guard) + 4.2]
    TABLE_END = HEAD_RULE + sum(heights)
    H_in = math.ceil((TABLE_END + 4.0) / 72.0 * 100.0) / 100.0
    fig, ax, WP, HP = pc.schematic_figure("wide", H_in)

    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Circle

    rend = fig.canvas.get_renderer()
    _, h_lp, d_lp = rend.get_text_width_height_descent("lp", FontProperties(size=7.0), ismath=False)
    BL7 = (h_lp / 2.0 - d_lp) * 72.0 / fig.dpi

    OB = []
    TX = []

    def Y(off):
        return HP - off

    SP = pc.text_advance_pt(" ")

    def adv(s, size=7.0, weight="normal", style="normal"):
        return pc.text_advance_pt(s, size, weight, style)

    def obstacle(x0, o0, x1, o1, what, clr=0.8):
        OB.append((min(x0, x1), min(o0, o1), max(x0, x1), max(o0, o1), what, clr))

    def seg(p, q, lw, what):
        (x0, o0), (x1, o1) = p, q
        h = lw / 2.0
        if abs(o0 - o1) < 1e-9:
            obstacle(x0, o0 - h, x1, o1 + h, what)
        elif abs(x0 - x1) < 1e-9:
            obstacle(x0 - h, o0, x1 + h, o1, what)
        else:
            raise SystemExit("fig06: %s is not orthogonal" % what)

    def run(x, off, parts, ha="left"):
        full = [tuple(p) + (INK, 7.0, "normal", "normal", 4.0)[len(p) - 1:] for p in parts]
        ws = [adv(s, size, wt, st) for s, _, size, wt, st, _ in full]
        total = sum(ws) + sum(p[5] for p in full[:-1])
        cx = {"left": x, "right": x - total, "center": x - total / 2.0}[ha]
        x0 = cx
        for (s, col, size, wt, st, gap), w in zip(full, ws):
            TX.append(pc.label(ax, cx, Y(off + BL7), s, size=size, color=col, ha="left", va="baseline",
                               weight=wt, style=st))
            cx += w + gap
        return x0, x0 + total

    def rich(s, color):
        parts = []
        for i, chunk in enumerate(s.split("*")):
            if not chunk:
                continue
            if chunk.startswith(" ") and parts:
                parts[-1][5] += SP
            parts.append([chunk.strip(" "), color, 7.0, "normal", "italic" if i % 2 else "normal",
                          SP if chunk.endswith(" ") else 0.0])
        return [tuple(p) for p in parts]

    def line(x, off, s, color=SLATEDEEP, ha="left"):
        return run(x, off, rich(s, color), ha=ha)

    def fit(extent, x_max, what, x_min=-1e9):
        if extent[1] > x_max + 1e-6 or extent[0] < x_min - 1e-6:
            raise SystemExit("fig06: %s runs over its slot (%.1f-%.1f pt, slot %.1f-%.1f)"
                             % (what, extent[0], extent[1], x_min, x_max))
        return extent

    def hline(x0, x1, off, color=SLATE, lw=0.5, dashes=None, z=2.6, what="rule"):
        ls = "-" if not dashes else (0, dashes)
        ax.plot([x0, x1], [Y(off), Y(off)], color=color, lw=lw, linestyle=ls, solid_capstyle="butt",
                dash_capstyle="butt", zorder=z)
        seg((x0, off), (x1, off), lw, what)

    def vline(x, off0, off1, color=SLATE, lw=0.5, dashes=None, z=2.6, what="rule"):
        ls = "-" if not dashes else (0, dashes)
        ax.plot([x, x], [Y(off0), Y(off1)], color=color, lw=lw, linestyle=ls, solid_capstyle="butt",
                dash_capstyle="butt", zorder=z)
        seg((x, off0), (x, off1), lw, what)

    def box(x0, x1, top, bot, what, r=4.0, lw=0.5, ec=INK, fc=TINT, ls="-", z=2.0):
        pc.rbox(ax, x0, Y(bot), x1 - x0, bot - top, r=r, lw=lw, ec=ec, fc=fc, ls=ls, z=z)
        for p, q in (((x0, top), (x1, top)), ((x0, bot), (x1, bot)), ((x0, top), (x0, bot)),
                     ((x1, top), (x1, bot))):
            seg(p, q, lw, what + " border")

    HEAD = (4.2, 1.7)

    def edge(pts, what):
        pc.connector(ax, [(x, Y(o)) for x, o in pts], color=INK, lw=0.6, radius=3.0,
                     head_len=HEAD[0], head_hw=HEAD[1], z=3)
        for p, q in zip(pts[:-1], pts[1:]):
            seg(p, q, 0.6, what)
        (xa, oa), (xb, ob) = pts[-2], pts[-1]
        if abs(oa - ob) < 1e-9:
            s = 1.0 if xb > xa else -1.0
            obstacle(xb - s * HEAD[0], ob - HEAD[1], xb, ob + HEAD[1], what + " arrowhead")
        else:
            s = 1.0 if ob > oa else -1.0
            obstacle(xb - HEAD[1], ob - s * HEAD[0], xb + HEAD[1], ob, what + " arrowhead")

    A_WAVE, CW = 3.0, 13.0

    def wave(x0, off, levels, what):
        pts = []
        for i, hi in enumerate(levels):
            o = off - A_WAVE if hi else off + A_WAVE
            xa = x0 + i * CW
            if pts and pts[-1][1] != o:
                pts.append((xa, o))
            elif not pts:
                pts.append((xa, o))
            pts.append((xa + CW, o))
        clean = [pts[0]]
        for p in pts[1:]:
            if p != clean[-1]:
                clean.append(p)
        xs, os_ = zip(*clean)
        ax.plot(xs, [Y(o) for o in os_], color=INK, lw=0.8, linestyle="-", solid_joinstyle="miter",
                solid_capstyle="butt", zorder=4)
        for p, q in zip(clean[:-1], clean[1:]):
            seg(p, q, 0.8, what)

    def wave_rows(lab_x, x0, rows_, levels_per_row, what):
        for (off, name), levels in zip(rows_, levels_per_row):
            run(lab_x, off, [(name, SLATEDEEP)], ha="right")
            wave(x0, off, levels, "%s %s wave" % (what, name))

    def ticks(lab_x, x0, off, n, sep_top, sep_bot, what):
        run(lab_x, off, [("tick", SLATEDEEP)], ha="right")
        for i in range(n):
            run(x0 + CW * (i + 0.5), off, [("%d" % (i + 1), SLATEDEEP)], ha="center")
        for i in range(n + 1):
            vline(x0 + CW * i, sep_top, sep_bot, color=SLATE, lw=0.5, dashes=(0.8, 1.6), z=2.5,
                  what="%s tick separator" % what)

    MARK_GAP = 2.4

    def marker(x, off, n):
        """Hollow reddish-purple triangle + bold parenthesized marker (1), (2), (3) with uniform gap."""
        tri_size = 5.8
        r_tri = tri_size / 1.6
        ty = Y(off) - 0.5
        pc.hollow_triangle(ax, x + 3.2, ty, size=tri_size, lw=0.9)
        obstacle(x + 3.2 - r_tri * 0.866, HP - (ty + r_tri), x + 3.2 + r_tri * 0.866, HP - (ty - r_tri / 2.0),
                 "open-finding triangle", 0.5)
        tag = "(%d)" % n
        run(x + 8.0, off, [(tag, INK, 7.0, "bold")])
        return x + 8.0 + adv(tag, 7.0, "bold") + MARK_GAP

    # ================================================================ panel a
    run(6.0, 12.0, [("a", INK, 8.0, "bold")])

    BOX = {"off": (6.0, 84.0, 22.0, 148.0), "arming": (214.0, 312.0, 22.0, 68.0),
           "resuming": (214.0, 312.0, 95.0, 148.0), "on": (378.0, 454.0, 22.0, 148.0)}
    SX0, SX1, ST, SB = 204.0, 462.0, 5.0, 156.0

    pc.sbox(ax, SX0, Y(SB), SX1 - SX0, SB - ST, lw=0.0, ec="none", fc=TINT, z=1.0)
    run(212.0, 13.5, [("armed", SLATEDEEP)])
    fit(run(456.0, 13.5, [("enable frame sent", INK, 7.0, "normal", "normal", SP),
                          ("/ power risk unconfirmed", SLATEDEEP)], ha="right"), 456.0, "armed header", 240.0)

    for name, (x0, x1, top, bot) in BOX.items():
        box(x0, x1, top, bot, name, fc=TINT if name == "off" else PAPER)
        run((x0 + x1) / 2.0, top + 9.0, [(name, INK, 8.0, "bold")], ha="center")

    ox0, ox1, otop, obot = BOX["off"]
    ocx = (ox0 + ox1) / 2.0
    wave_rows(40.0, 44.0, [(otop + 22.5, "enable")], [[BITS["off"][0]] * 2], "off")
    for i, s in enumerate(("sends enable low", "at %d Hz, except" % HZ, "while background", "disarm is blocked")):
        fit(line(ocx, otop + 40.5 + LH * i, s, ha="center"), ox1 - 4.0, s, ox0 + 4.0)
    for i, s in enumerate(("Every Arm needs:", "driver role,", "telemetry < %d ms," % STALE,
                           "neutral drive input,", "nothing pending")):
        fit(line(ocx, otop + 81.5 + LH * i, s, color=INK if i == 0 else SLATEDEEP, ha="center"),
            ox1 - 4.0, s, ox0 + 4.0)

    ax.add_patch(Circle((ocx, Y(11.0)), 2.2, facecolor=INK, edgecolor=INK, lw=0.3, zorder=4))
    obstacle(ocx - 2.2, 8.8, ocx + 2.2, 13.2, "initial dot")
    pc.connector(ax, [(ocx, Y(13.2)), (ocx, Y(otop))], color=INK, lw=0.6, head_len=3.6, head_hw=1.5, z=3)
    seg((ocx, 13.2), (ocx, otop), 0.6, "initial edge")
    run(ocx + 5.5, 11.0, [("connect", SLATEDEEP)])

    ax0, ax1, atop, abot = BOX["arming"]
    ticks(248.0, 252.0, atop + 20.5, N_ARM, atop + 27.5, atop + 37.5, "arming")
    wave_rows(248.0, 252.0, [(atop + 32.5, "enable")], [[b[0] for b in BITS["arming"]]], "arming")

    rx0, rx1, rtop, rbot = BOX["resuming"]
    ticks(248.0, 252.0, rtop + 20.0, N_RES, rtop + 27.0, rtop + 48.5, "resuming")
    wave_rows(248.0, 252.0, [(rtop + 32.0, "enable"), (rtop + 43.5, "resume")],
              [[b[0] for b in BITS["resuming"]], [b[1] for b in BITS["resuming"]]], "resuming")

    nx0, nx1, ntop, nbot = BOX["on"]
    ncx = (nx0 + nx1) / 2.0
    wave_rows(412.0, 416.0, [(ntop + 22.5, "enable"), (ntop + 34.5, "resume")],
              [[BITS["on"][0]] * 2, [BITS["on"][1]] * 2], "on")
    for i, s in enumerate(("sends enable high", "at %d Hz" % HZ)):
        fit(line(ncx, ntop + 49.0 + LH * i, s, ha="center"), nx1 - 4.0, s, nx0 + 4.0)
    for i, s in enumerate(("confirmed when", "ack \u2265 *c* and the", "robot is Active or",
                           "Holding (from Idle)", "or Active (Resume)")):
        fit(line(ncx, ntop + 73.5 + LH * i, s, color=INK if i == 0 else SLATEDEEP, ha="center"),
            nx1 - 4.0, s, nx0 + 4.0)

    LX, LMAX = 90.0, SX0 - 4.0

    def lane(offs_texts):
        for off, parts in offs_texts:
            fit(run(LX, off, parts), LMAX, " ".join(p[0] for p in parts))

    edge([(ox1, 34.0), (ax0, 34.0)], "Arm from Idle edge")
    lane([(28.0, [("Arm", INK, 7.0, "normal", "normal", SP), ("[Idle]", SLATEDEEP)])])
    edge([(SX0, 56.0), (ox1, 56.0)], "Disarm edge")
    lane([(42.0, [("Disarm", INK)]), (50.0, [("/ local disarm pending", SLATEDEEP)])])
    edge([(SX0, 86.5), (ox1, 86.5)], "pause edge")
    lane([(64.0, [("not confirmed in %d ms" % CONFIRM, INK)]),
          (72.0, [("or telemetry \u2265 %d ms old" % STALE, INK)]),
          (80.0, [("/ awaitingSync", SLATEDEEP)])])
    edge([(SX0, 117.0), (ox1, 117.0)], "disarm-sites edge")
    lane([(94.5, [("Fault, drop to Idle, wrong mode", INK)]),
          (102.5, [("at ack, late arm after a stall,", INK)]),
          (110.5, [("link loss, reconnect, demotion", INK)])])
    edge([(ox1, 131.0), (rx0, 131.0)], "Arm from Holding edge")
    lane([(125.0, [("Arm", INK, 7.0, "normal", "normal", SP), ("[Holding or Active]", SLATEDEEP)])])

    MX = (ax1 + nx0) / 2.0
    edge([(ax1, 45.0), (nx0, 45.0)], "arming-to-on edge")
    fit(run(MX, 30.0, [("after %d ticks" % N_ARM, INK)], ha="center"), nx0 - 3.0, "after ticks", ax1 + 3.0)
    run(MX, 38.0, [("(%d ms)" % (N_ARM * PERIOD), SLATEDEEP)], ha="center")
    edge([(nx0, 113.0), (rx1, 113.0)], "Arm in Holding edge")
    fit(run(MX, 107.0, [("Arm", INK, 7.0, "normal", "normal", SP), ("[Holding]", SLATEDEEP)], ha="center"),
        nx0 - 3.0, "Arm [Holding]", rx1 + 3.0)
    edge([(rx1, 137.0), (nx0, 137.0)], "resuming-to-on edge")
    fit(run(MX, 122.5, [("after %d ticks" % N_RES, INK)], ha="center"), nx0 - 3.0, "after ticks", rx1 + 3.0)
    run(MX, 130.5, [("(%d ms)" % (N_RES * PERIOD), SLATEDEEP)], ha="center")
    E4X = 236.0
    edge([(E4X, abot), (E4X, rtop)], "adopt edge")
    run(E4X + 6.0, 76.5, [("Active or Holding seen", INK)])
    run(E4X + 6.0, 84.5, [("[before tick 1]", SLATEDEEP)])

    # ================================================================ panel b
    cols = (6.0, 66.0, 196.0, 326.0)
    RIGHT = WP - 6.0
    slot_end = (cols[1] - 6.0, cols[2] - 6.0, cols[3] - 6.0, RIGHT)
    head_off = T + 6.0
    run(cols[0], head_off, [("b", INK, 8.0, "bold", "normal", 5.0), ("Latch", INK, 7.0, "bold")])
    for x, s in zip(cols[1:], ("set when", "while set", "cleared by")):
        run(x, head_off, [(s, INK, 7.0, "bold")])
    hline(cols[0], RIGHT, HEAD_RULE, color=SLATE, lw=0.5, what="table header rule")

    def cell(ci, top, lines_, name=False):
        cont_x = cols[ci]
        for i, ln in enumerate(lines_):
            off = top + 6.4 + LH * i
            x = cols[ci]
            if isinstance(ln, tuple):
                n, s = ln
                if n is not None:
                    x = marker(x, off, n)
                    cont_x = x
                else:
                    x = cont_x
            else:
                s = ln
                cont_x = cols[ci]
            fit(line(x, off, s, color=INK if name else SLATEDEEP), slot_end[ci], s)

    top = HEAD_RULE
    for ri, row in enumerate(rows):
        name, c1, c2, c3 = row
        cell(0, top, name, name=True)
        cell(1, top, c1)
        cell(2, top, c2)
        cell(3, top, c3)
        top += heights[ri]
        if ri < len(rows) - 1:
            hline(cols[0], RIGHT, top, color=HAIR, lw=0.5, what="table row rule")
    hline(cols[0], RIGHT, top, color=SLATE, lw=0.5, what="guard rule")
    cell(0, top, guard[0], name=True)
    for i, s in enumerate(guard[1]):
        fit(line(cols[1], top + 6.4 + LH * i, s), RIGHT, s)
    top += heights[-1]
    if abs(top - TABLE_END) > 1e-6:
        raise SystemExit("fig06: table height bookkeeping is off")
    hline(cols[0], RIGHT, top, color=SLATE, lw=0.5, what="table end rule")

    # ======================================================= layout check
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    k = 72.0 / fig.dpi
    bad = []
    for t in TX:
        bb = t.get_window_extent(renderer=rend)
        x0, x1, o0, o1 = bb.x0 * k, bb.x1 * k, HP - bb.y1 * k, HP - bb.y0 * k
        for a0, b0, a1, b1, what, clr in OB:
            if x0 < a1 + clr and a0 < x1 + clr and o0 < b1 + clr and b0 < o1 + clr:
                bad.append("%r meets %s" % (t.get_text(), what))
    if bad:
        raise SystemExit("fig06: labels too close to lines:\n  " + "\n  ".join(bad))

    A = d["anchors"]
    S = d["arm_sequencer"]

    def at(key, src=A):
        a = src[key]
        return "%s:%s" % (a["file"], "%d-%d" % tuple(a["lines"]) if a["lines"][0] != a["lines"][1]
                          else "%d" % a["lines"][0])

    site = {s["line"]: s for s in d["disarm_sites"]}
    kp = d["constants"]["command_period_ms"]
    PERIOD_AT = "%s:%d command_period_ms" % (kp["file"], kp["line"])
    elements = [
        {"id": "E1", "label": "Arm [Idle]: off -> arming",
         "anchors": [at("arm", S), at("can_arm"), at("arm_if_neutral"), at("arm_call")]},
        {"id": "E2", "label": "Arm [Holding or Active]: off -> resuming",
         "anchors": ["app/src/protocol.js:379-383 resume branch of arm()", at("can_arm")]},
        {"id": "E3", "label": "after %d ticks (%d ms): arming -> on" % (N_ARM, N_ARM * PERIOD),
         "anchors": ["app/src/protocol.js:409-412 arming branch of step()"]},
        {"id": "E4", "label": "Active or Holding seen [before tick 1]: arming -> resuming",
         "anchors": [at("adopt_holding"), at("adopt", S)]},
        {"id": "E5", "label": "after %d ticks (%d ms): resuming -> on" % (N_RES, N_RES * PERIOD),
         "anchors": ["app/src/protocol.js:414-425 resuming branch of step()"]},
        {"id": "E6", "label": "Arm [Holding]: on -> resuming",
         "anchors": ["app/src/main.js:923 canArm: on, Holding, no confirmation pending", at("arm", S)]},
        {"id": "E7a", "label": "Disarm / local disarm pending: armed -> off",
         "anchors": [at("disarm_now"), at("disarm_latches")] + ["app/src/main.js:%d %s" % (n, site[n]["event"])
                                                               for n in EDGE_SITES["E7a"]]},
        {"id": "E7b", "label": "not confirmed in %d ms or telemetry >= %d ms old / awaitingSync" % (CONFIRM, STALE),
         "anchors": [at("expire"), at("deadline"), at("stale_prelude"), at("pause")]
         + ["app/src/main.js:%d %s" % (n, site[n]["event"]) for n in EDGE_SITES["E7b"]]},
        {"id": "E7c", "label": "Fault, drop to Idle, wrong mode at ack, late arm, link loss, reconnect, demotion",
         "anchors": ["app/src/main.js:%d %s" % (n, site[n]["event"]) for n in EDGE_SITES["E7c"]]},
    ]
    covered = sorted(n for v in EDGE_SITES.values() for n in v)
    if covered != sorted(DISARM_LINES):
        raise SystemExit("fig06: disarm edges do not cover every arm.disarm() site")

    def flat(c):
        return [s if isinstance(s, str) else ("(%d) " % s[0] if s[0] else "") + s[1] for s in c]

    table = []
    members = ["unconfirmedPowerRisk", "localDisarmPending", "awaitingSync", "backgroundDisarmBlocked()"]
    for row, member in zip(rows, members):
        table.append({"latch": " ".join(row[0]), "member": member,
                      "set when": flat(row[1]), "while set": flat(row[2]), "cleared by": flat(row[3])})
    table.append({"latch": " ".join(guard[0]), "member": "viewerIdleSafe", "text": guard[1],
                  "anchors": [at("viewer_idle_safe"), at("demotion_marks"), at("idle_clears_risk")]})

    sidecar = {
        "data": {"path": pc.rel(DATA), "sha256": pc.sha256(DATA)},
        "recorder": "figures/src/fig05_latches.py",
        "source_blob_sha256": d["blob_sha256"],
        "node_version": d["node_version"],
        "constants": {k: {"value": v["value"], "at": "%s:%d" % (v["file"], v["line"]), "what": v["what"]}
                      for k, v in d["constants"].items()},
        "waveforms": {
            "source": "ArmSequencer.step() under node; one cell per %d ms command" % PERIOD,
            "off": {"enable": BITS["off"][0], "resume": BITS["off"][1]},
            "arming": [{"tick": i + 1, "enable": b[0], "resume": b[1]} for i, b in enumerate(BITS["arming"])],
            "resuming": [{"tick": i + 1, "enable": b[0], "resume": b[1]} for i, b in enumerate(BITS["resuming"])],
            "on": {"enable": BITS["on"][0], "resume": BITS["on"][1]},
            "scenarios_checked": list(d["traces"]["traces"].keys()),
        },
        "elements": elements,
        "disarm_sites": [{"at": "%s:%d" % (s["file"], s["line"]), "event": s["event"],
                          "edge": next(e for e, v in EDGE_SITES.items() if s["line"] in v)}
                         for s in d["disarm_sites"]],
        "latch_table": table,
        "open_findings": [
            {"n": 1, "where": "power risk unconfirmed / cleared by",
             "caption": "reconnect after unconfirmed Arm from Idle accepting an unacknowledged lagging Idle",
             "anchors": [at("connect_forgets_enable_seq"), at("connect_forgets_telemetry"),
                         at("idle_clear_driver_rule"), at("viewer_idle_safe")]},
            {"n": 2, "where": "local disarm pending / set when",
             "caption": "viewer Disarm during lagging Idle not setting localDisarmPending",
             "anchors": [at("needs_causal_disarm"), at("disarm_allows_send"), at("viewer_plain_stop")]},
            {"n": 3, "where": "power risk unconfirmed / cleared by",
             "caption": "isRebootIdleFromArmed omitting syncAck === null after sawDriverAck latches on sync_ack",
             "anchors": ["app/src/main.js:383-390", "app/src/main.js:616-618"]},
        ],
        "flags": [],
    }
    pc.save(fig, STEM, sidecar=sidecar)
    print("wrote %s (%.2f x %.2f in)" % (STEM, WP / 72.0, HP / 72.0))


if __name__ == "__main__":
    main()
