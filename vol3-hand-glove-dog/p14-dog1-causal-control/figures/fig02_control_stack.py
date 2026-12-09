"""Figure 2: four-tier dog1 control architecture and software-in-the-loop lane.

Provenance. Every rate, link, count and phrase of the control stack is read from
figures/data/fig01_stack.json, which figures/src/fig01_stack.py records from the
dog1 sources at the pinned commit by exact source text. The sequence rings and
strokes repeat the encoding of Figure 5, whose source anchors come from
figures/data/fig04_sequence.json. Before drawing, the caption and the body of
sections/*.tex are checked against the same records.

Drawing. Four tiers top to bottom (browser app, Pi 4 bridge, Teensy 4.1, twelve
drives). Below the bridge the stack forks into the unbuilt hardware lane (left)
and the software-in-the-loop simulation lane (right), where the simulated robot
sits on a socket pair in place of the Teensy and links the compiled C++ firmware
host library and generated MuJoCo model in one process. Down strokes carry
commands, up strokes carry telemetry and feedback; stroke colour and dash match
the sequence space carried (client seq c cobalt solid, 8-bit wire seq u amber
dashed, applied echo sky-blue dash-dot).
"""

from __future__ import annotations

import json
import re

import _p14common as pc

tk = pc.setup()
C, INK, SLATEDEEP, SLATE = pc.C, pc.INK, pc.SLATEDEEP, pc.SLATE
TINT, PAPER, SEQ = pc.TINT, pc.PAPER, pc.SEQ
STEM = "fig02_control_stack"
STACK = pc.DATA_DIR / "fig01_stack.json"
SEQUENCE = pc.DATA_DIR / "fig04_sequence.json"

H_IN = 3.10                         # exact 4.60 x 3.10 in text-width schematic
LH = 8.4                            # pitch of 7 pt lines
RING_R = 4.6                        # sequence ring radius
WORDS = {4: "four", 12: "Twelve"}

NEEDLES = {
    "app_header": ("keyboard", "and gamepad driving"),
    "app_escape": ('"escape"', "from any focus"),
    "app_gamepad_disarm": ("disarmNow()",),
    "bridge_driver": ("The first /control client is the driver", "passive"),
    "bridge_no_commands": ("never makes commands of its own",),
    "link_framing": ("SLIP framing", "CRC-16"),
    "sim_server_doc": ("the Pi's own Bridge", "socket pair that carries"),
    "sim_bridge_import": ("from dog1_pi.server import Bridge",),
    "sim_socketpair": ("socket.socketpair()",),
    "host_library_doc": ("the firmware's pure C++ code as a host library",),
    "model_generated": ("MuJoCo model", "from cad/parameters.py"),
    "sim_controller_mj_step": ("mujoco.mj_step",),
    "sim_controller_ctrl": ("data.ctrl",),
    "sim_follow_errors": ("qpos", "qvel"),
    "sim_robot_doc": ("The simulated Teensy and robot",),
    "sim_link_codec": ("from dog1_pi.link import", "SlipDecoder"),
    "sim_decodes_command": ("Command.decode(packet)",),
    "sim_applied_echo": ("self.applied_cmd_seq = self.rx_cmd_seq",),
    "sim_telemetry_send": ("self.link.send(t.encode())",),
}
FIG05_RINGS = ("app_cmd_seq_state", "app_numbers_command", "u_never_zero", "alloc_seq", "wire_pop_allocation",
               "teensy_stamps_command", "applied_cmd", "telemetry_ack_fields", "bridge_maps_back", "json_ack_out")


def load():
    S = json.loads(STACK.read_text(encoding="utf-8"))
    Q = json.loads(SEQUENCE.read_text(encoding="utf-8"))
    for name, d in (("stack", S), ("sequence", Q)):
        if d["pin"] != pc.PIN_FULL or d["repo"] != pc.REPO:
            raise SystemExit("fig02: the %s record is not from %s@%s" % (name, pc.REPO, pc.PIN))
    bad = [k for k, ok in S["checks"].items() if ok is not True]
    if bad:
        raise SystemExit("fig02: stack record checks failed: %s" % bad)
    K = {k: v["value"] for k, v in S["constants"].items()}
    for key, rec in S["limits_json"].items():
        name = rec["what"].split()[-1]
        if rec["value"] != K[name]:
            raise SystemExit("fig02: app limits %s = %r, %s = %r" % (key, rec["value"], name, K[name]))
    for k, v in Q["constants"].items():
        if k in K and v["value"] != K[k]:
            raise SystemExit("fig02: %s differs between stack and sequence records" % k)
    A, D = S["anchors"], S["derived"]
    if 1000 % K["APP_COMMAND_PERIOD_MS"] or 1000 % K["TOF_PERIOD_MS"]:
        raise SystemExit("fig02: periods do not give whole rates")
    if (D["app_command_rate_hz"] != 1000 // K["APP_COMMAND_PERIOD_MS"]
            or D["tof_rate_hz"] != 1000 // K["TOF_PERIOD_MS"]
            or D["mode_count"] != len(A["teensy_modes"]["names"])
            or D["drive_count"] != A["drive_count"]["value"]
            or D["entry_point_count"] != A["host_entry_points"]["count"]):
        raise SystemExit("fig02: derived stack values disagree with their anchors")
    cs = A["host_entry_points"]["ctypes_signatures"]
    if cs["count"] != A["host_entry_points"]["count"] or cs["missing_from_signatures"] or cs["not_defined"]:
        raise SystemExit("fig02: C entry points and ctypes signatures disagree")
    for key, needles in NEEDLES.items():
        rec = A[key]
        hay = " ".join(rec["text"]) if "text" in rec else rec["contains"]
        miss = [n for n in needles if n not in hay]
        if miss:
            raise SystemExit("fig02: anchor %s no longer says %s" % (key, miss))
    miss = [k for k in FIG05_RINGS if k not in Q["anchors"]]
    if miss:
        raise SystemExit("fig02: sequence anchors missing: %s" % miss)
    return S, Q, K


def check_manuscript(K, D):
    cap = " ".join(pc.caption_of(STEM).split())
    need = ["Four asynchronous tiers", "three sequence spaces", "twelve CAN drives",
            "software-in-the-loop lane", "compiled C++ firmware", "generated MuJoCo model",
            "unmodified Pi~4 bridge and browser app", "never been flashed or wired"]
    miss = [n for n in need if n.lower() not in cap.lower()]
    if miss:
        raise SystemExit("fig02 caption lacks: %s" % "; ".join(miss))
    m = re.search(r"\\num\{(\d+)\}[~ ]C[~ ]ABI entry points", cap)
    if not m:
        raise SystemExit("fig02 caption no longer states the C ABI entry point count")
    stated = int(m.group(1))
    if stated != D["entry_point_count"]:
        raise SystemExit("fig02 caption says %d C ABI entry points, code has %d" % (stated, D["entry_point_count"]))
    pc.require_in_tex(
        "\\tkqty{%g}{\\kilo\\hertz} control loop" % (K["CONTROL_RATE_HZ"] / 1000.0),
        "\\tkqty{%g}{\\mega\\bit\\per\\second} CAN bus" % (K["CAN_BAUD"] / 1e6),
        "\\tkqty{%g}{\\second} hardware watchdogs" % K["DRIVER_WATCHDOG_S"],
        "framed with SLIP",
        "%s motor drives" % WORDS[D["drive_count"]].lower(),
        "%s-mode, nine-fault Teensy~4.1 supervisor" % WORDS[D["mode_count"]],
        "8\\nobreakdash-bit non-zero wire sequence space",
        "every \\tkqty{%d}{\\milli\\second} (\\tkqty{%d}{\\hertz}" % (K["APP_COMMAND_PERIOD_MS"], D["app_command_rate_hz"]),
        "port~%d" % K["STREAM_PORT"],
        "\\tkqty{%d}{\\baud}" % K["LINK_BAUD"],
        "\\tkqty{%d}{\\hertz} telemetry frames" % K["TELEMETRY_RATE_HZ"],
        "(\\tkqty{%d}{\\hertz} game rotation vector)" % K["IMU_RATE_HZ"],
        "every \\tkqty{%d}{\\milli\\second} (\\tkqty{%d}{\\hertz})" % (K["TOF_PERIOD_MS"], D["tof_rate_hz"]),
        "\\tkqty{%d}{\\hertz} position setpoints" % K["CAN_COMMAND_RATE_HZ"],
        "\\tkqty{%d}{\\milli\\second} command outage" % K["COMMAND_TIMEOUT_MS"],
    )
    return stated


def anchor(rec):
    a, b = rec["lines"]
    return "%s:%d" % (rec["file"], a) if a == b else "%s:%d-%d" % (rec["file"], a, b)


def main():
    S, Q, K = load()
    A, D = S["anchors"], S["derived"]
    check_manuscript(K, D)
    A4 = Q["anchors"]

    from matplotlib.backends.backend_agg import RendererAgg
    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Circle

    fig, ax, WP, HP = pc.schematic_figure("text", H_IN)
    rend = RendererAgg(16, 16, 720)

    def metrics(s, size=7.0, weight="normal"):
        w, h, d = rend.get_text_width_height_descent(s, FontProperties(size=size, weight=weight), ismath=False)
        return w * 0.1, h * 0.1, d * 0.1

    _, lp_h, lp_d = metrics("lp")
    BL7 = lp_h / 2.0 - lp_d
    DESC7 = lp_d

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

    def fit(extent, lo, hi, what):
        if extent[0] < lo - 1e-6 or extent[1] > hi + 1e-6:
            raise SystemExit("fig02: %r runs over its slot (%.1f-%.1f pt, slot %.1f-%.1f)"
                             % (what, extent[0], extent[1], lo, hi))
        return extent

    def ring(x, off, letter):
        space = {"c": "client", "u": "wire", "a": "applied"}[letter]
        sp = SEQ[space]
        ls = "-" if not sp["dashes"] else (0, (2.2, 1.1) if space == "wire" else (2.2, 0.9, 0.7, 0.9))
        ax.add_patch(Circle((x, Y(off)), RING_R, facecolor=PAPER, edgecolor=sp["color"], linewidth=0.9,
                            linestyle=ls, zorder=7))
        pc.label(ax, x, Y(off) + 0.2, letter, size=7.0, style="italic", z=7.1)

    # Geometry across 4.60 in = 331.2 pt canvas.
    PB0 = 5.0
    XR = WP - 5.0                      # 326.2 pt
    XE = XR - 5.0                      # 321.2 pt
    W_S = 114.0                        # simulation boxes width
    SB0 = XR - (W_S + 10.0)            # 202.2 pt
    SX = SB0 + 5.0                     # 207.2 pt
    RB1 = SB0 - 10.0                   # 192.2 pt
    RX = PB0 + 5.0                     # 10.0 pt
    W_R = RB1 - 5.0 - RX               # 177.2 pt
    W_T = XE - RX                      # 311.2 pt

    APP_T, BR_T, R1_T, R2_T = 5.0, 47.0, 111.0, 171.0
    BND_T, BND_B, BND_LABEL = 104.0, 220.0, 215.0
    if HP - BND_B < 2.0:
        raise SystemExit("fig02: lane boundaries run into bottom margin (HP=%.1f, BND_B=%.1f)" % (HP, BND_B))

    def box(x, top, w, title, facts, tag=None, fill=TINT):
        h = 17.5 + LH * len(facts)
        pc.rbox(ax, x, Y(top + h), w, h, r=4.0, lw=0.5, ec=INK, fc=fill, z=2)
        lo, hi = x + 3.0, x + w - 4.0
        e = fit(run(x + 6.0, top + 10.5, [(title, INK, 8.0, "bold")]), lo, hi, title)
        if tag:
            letter, text = tag
            cx = x + 72.0
            if e[1] + 3.0 > cx - RING_R:
                raise SystemExit("fig02: the %r ring collides with its title" % title)
            ring(cx, top + 10.5 - BL7, letter)
            fit(run(cx + RING_R + 3.0, top + 10.5, [(text, SLATEDEEP)]), lo, hi, text)
        for i, s in enumerate(facts):
            fit(run(x + 6.0, top + 20.5 + LH * i, [(s, SLATEDEEP)]), lo, hi, s)
        return top + h

    CLIENT = (SEQ["client"]["color"], SEQ["client"]["dashes"], 1.0)
    WIRE = (SEQ["wire"]["color"], SEQ["wire"]["dashes"], 1.0)
    APPLIED = (SEQ["applied"]["color"], SEQ["applied"]["dashes"], 1.0)
    PLAIN = (INK, (), 0.6)

    def gap(x, top, bottom, down, up, texts, c, lo, hi):
        for xs, y0, y1, (col, dash, lw) in ((x + 16.0, top, bottom, down), (x + 28.0, bottom, top, up)):
            pc.connector(ax, [(xs, Y(y0)), (xs, Y(y1))], color=col, lw=lw, dashes=dash, head_len=5.0,
                         head_hw=2.0, z=3)
        n = len(texts)
        for i, s in enumerate(texts):
            fit(run(x + 38.0, c + (i - (n - 1) / 2.0) * LH + BL7, [(s, SLATEDEEP)]), lo, hi, s)
        return c + (n - 1) / 2.0 * LH + BL7 + DESC7

    app_rate = 1000 // K["APP_COMMAND_PERIOD_MS"]
    modes = A["teensy_modes"]["names"]
    T = {
        "app": "keyboard and gamepad driving; Escape disarms from any focus",
        "bridge1": "WebSocket server, port %d; one driver, passive viewers" % K["STREAM_PORT"],
        "bridge2": "never makes commands of its own; simulator imports the same bridge",
        "ws": "WebSocket JSON, %d Hz commands" % app_rate,
        "uart": "UART, %s baud, SLIP, CRC-16" % pc.fmt_int(K["LINK_BAUD"]),
        "tel": "%d Hz telemetry" % K["TELEMETRY_RATE_HZ"],
        "loop": "%g kHz loop, %s-mode supervisor" % (K["CONTROL_RATE_HZ"] / 1000.0, WORDS[len(modes)]),
        "wd": "%d ms command watchdog" % K["COMMAND_TIMEOUT_MS"],
        "sense": "IMU %d Hz, time of flight %d Hz" % (K["IMU_RATE_HZ"], 1000 // K["TOF_PERIOD_MS"]),
        "can": "CAN, %g Mbit/s" % (K["CAN_BAUD"] / 1e6),
        "drives": "%s drives" % WORDS[A["drive_count"]["value"]],
        "setp": "%d Hz position setpoints" % K["CAN_COMMAND_RATE_HZ"],
        "dwd": "%g s watchdog on each drive" % K["DRIVER_WATCHDOG_S"],
        "lib1": "firmware\u2019s pure C++ code",
        "lib2": "compiled as a host library",
        "lib3": "%d C ABI entry points" % A["host_entry_points"]["count"],
        "sock": ("socket pair,", "same link bytes"),
        "inproc": "in-process calls",
        "model1": "generated from the",
        "model2": "CAD parameters",
        "robot_lane": "robot hardware: never flashed or wired",
        "sim_lane": "software-in-the-loop simulation",
    }

    box(RX, APP_T, W_T, "Browser app", [T["app"]], ("c", "client seq"), fill=TINT)
    box(RX, BR_T, W_T, "Pi 4 bridge", [T["bridge1"], T["bridge2"]], ("u", "8-bit wire seq, 1\u2013255"), fill=TINT)
    box(RX, R1_T, W_R, "Teensy 4.1", [T["loop"], T["wd"], T["sense"]], ("a", "applied seq echo"), fill=PAPER)
    box(RX, R2_T, W_R, T["drives"], [T["setp"], T["dwd"]], fill=PAPER)
    box(SX, R1_T, W_S, "Simulated robot", [T["lib1"], T["lib2"], T["lib3"]], fill=PAPER)
    box(SX, R2_T, W_S, "MuJoCo model", [T["model1"], T["model2"]], fill=PAPER)

    app_b, br_b, r1_b = APP_T + 17.5 + LH, BR_T + 17.5 + 2 * LH, R1_T + 17.5 + 3 * LH
    gap(RX, app_b, BR_T, CLIENT, CLIENT, [T["ws"]], (app_b + BR_T) / 2.0, RX + 34.0, XE - 4.0)
    c2 = (br_b + BND_T) / 2.0
    last = gap(RX, br_b, R1_T, WIRE, APPLIED, [T["uart"], T["tel"]], c2, RX + 34.0, SX + 10.0)
    if last > BND_T - 1.5:
        raise SystemExit("fig02: the UART label runs into the lane boundary")
    last = gap(SX, br_b, R1_T, WIRE, APPLIED, list(T["sock"]), c2, SX + 34.0, XR - 3.0)
    if last > BND_T - 1.5:
        raise SystemExit("fig02: the socket-pair label runs into the lane boundary")
    c3 = (r1_b + R2_T) / 2.0
    gap(RX, r1_b, R2_T, PLAIN, PLAIN, [T["can"]], c3, RX + 34.0, RX + W_R)
    gap(SX, r1_b, R2_T, PLAIN, PLAIN, [T["inproc"]], c3, SX + 34.0, XR - 3.0)

    # Borderless tinted lane backdrops (avoids nested box borders per rubric A2).
    for x0, x1, s in ((PB0, RB1, T["robot_lane"]), (SB0, XR, T["sim_lane"])):
        pc.sbox(ax, x0, Y(BND_B), x1 - x0, BND_B - BND_T, lw=0.0, ec="none", fc=TINT, z=1.0)
        fit(run(x0 + 6.0, BND_LABEL, [(s, SLATEDEEP)]), x0 + 3.0, x1 - 3.0, s)

    def consts(*names):
        return ["%s:%d (%s)" % (S["constants"][k]["file"], S["constants"][k]["line"], k) for k in names]

    def lim(key):
        rec = S["limits_json"][key]
        return "%s (%s)" % (anchor(rec), key)

    def an(*keys):
        return [anchor(A[k]) for k in keys]

    def an4(*keys):
        return [anchor(A4[k]) + " (sequence record)" for k in keys]

    ep = A["host_entry_points"]
    drawn = ("CONTROL_RATE_HZ", "CAN_BAUD", "CAN_COMMAND_RATE_HZ", "COMMAND_TIMEOUT_MS", "LINK_BAUD",
             "TELEMETRY_RATE_HZ", "STREAM_PORT", "APP_COMMAND_PERIOD_MS", "IMU_RATE_HZ", "TOF_PERIOD_MS",
             "DRIVER_WATCHDOG_S")
    elements = [
        ("Browser app: client seq c; " + T["app"],
         an("app_header", "app_escape", "app_gamepad_disarm") + an4("app_cmd_seq_state", "app_numbers_command")),
        (T["ws"] + " (cobalt both ways)", consts("APP_COMMAND_PERIOD_MS") + [lim("command_period_ms")]
         + an4("app_numbers_command", "json_ack_out")),
        ("Pi 4 bridge: 8-bit wire seq u, 1-255", an4("u_never_zero", "alloc_seq", "wire_pop_allocation")),
        (T["bridge1"], consts("STREAM_PORT") + [lim("stream_port")] + an("bridge_driver")),
        (T["bridge2"], an("bridge_no_commands", "sim_bridge_import", "sim_bridge_instance", "sim_server_doc")),
        ("%s / %s" % (T["uart"], T["tel"]),
         consts("LINK_BAUD", "TELEMETRY_RATE_HZ") + [lim("telemetry_rate_hz")] + an("link_framing")
         + an4("wire_pop_allocation", "teensy_stamps_command", "applied_cmd", "telemetry_ack_fields",
               "bridge_maps_back")),
        ("Teensy 4.1: applied seq echo a", an4("teensy_stamps_command", "applied_cmd", "telemetry_ack_fields")),
        (T["loop"], consts("CONTROL_RATE_HZ") + an("teensy_modes")),
        (T["wd"], consts("COMMAND_TIMEOUT_MS") + [lim("command_timeout_ms")]),
        (T["sense"], consts("IMU_RATE_HZ", "TOF_PERIOD_MS")),
        (T["can"], consts("CAN_BAUD")),
        ("%s: %s; %s" % (T["drives"], T["setp"], T["dwd"]),
         an("drive_count") + consts("CAN_COMMAND_RATE_HZ", "DRIVER_WATCHDOG_S")),
        ("socket pair, same link bytes",
         an("sim_socketpair", "sim_server_doc", "sim_link_codec", "sim_decodes_command", "sim_decodes_sync",
            "sim_holdback", "sim_applied_echo", "sim_telemetry_send")),
        ("Simulated robot: %s %s; %s" % (T["lib1"], T["lib2"], T["lib3"]),
         an("sim_robot_doc", "host_library_doc", "host_library_same_code", "host_library_shim",
            "host_library_sources", "host_library_ctypes")
         + ["%s (%s)" % (anchor(ep), ep["rule"])]),
        ("MuJoCo model: %s %s" % (T["model1"], T["model2"]), an("model_generated")),
    ]
    sidecar = {
        "kind": "schematic: four-tier control stack recorded from the pinned sources",
        "data": {
            "stack": {"path": pc.rel(STACK), "sha256": pc.sha256(STACK), "recorder": "figures/src/fig01_stack.py",
                      "command": S["command"], "file_sha256": S["file_sha256"]},
            "sequence_encoding": {"path": pc.rel(SEQUENCE), "sha256": pc.sha256(SEQUENCE),
                                  "recorder": "figures/src/fig04_sequence.py"},
            "recorded_from": "dog1@%s by read-only git show; anchors found by exact source text" % pc.PIN_FULL,
        },
        "constants_drawn": {k: {"value": S["constants"][k]["value"],
                                "anchor": "%s:%d" % (S["constants"][k]["file"], S["constants"][k]["line"])}
                            for k in drawn},
        "counts_drawn": {"supervisor_modes": {"value": len(modes), "names": modes,
                                              "anchor": anchor(A["teensy_modes"])},
                         "drives": {"value": A["drive_count"]["value"], "anchor": anchor(A["drive_count"])},
                         "c_abi_entry_points": {"value": ep["count"], "anchor": anchor(ep), "rule": ep["rule"]}},
        "elements": [{"drawn": s, "anchors": a} for s, a in elements],
        "flags": [],
    }
    pc.save(fig, STEM, sidecar=sidecar)
    pc.check_no_home_paths(pc.FIG_DIR / ("%s.pdf" % STEM), pc.FIG_DIR / ("%s.png" % STEM),
                           pc.FIG_DIR / ("%s.provenance.json" % STEM))
    print("wrote %s (%.2f x %.2f in)" % (STEM, WP / 72.0, HP / 72.0))


if __name__ == "__main__":
    main()
