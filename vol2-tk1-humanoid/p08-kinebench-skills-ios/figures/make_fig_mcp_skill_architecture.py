"""Figure: one tool surface for the robot and the benchmark (T2 architecture schematic).

Layered top to bottom: the two clients of the MCP server, the server's 14 tools and
the guards they share, the per-branch schema delta on `pick` and `walk_to`, the
skills package, and four lanes below it (motion, cameras, phone, audio). Each lane
shows the path that exists and runs in simulation (solid, mauve simulation
substitutes) above the hardware path that is planned and not built (dashed grey).

Every name, number and bound is read through data/p08_constants.json, which
extract_p08_constants.py pins to source lines:

* KineBench branch a48b3d02 (Round 20, reviewed): server, Episode, skills,
  daemon, cameras, phone, docs/software.md. The tool names are asserted equal on
  96587d73 (R21), edfd7ab4 (skills R9) and 7197f8e3 (skills R10) by the extractor.
* skills branch edfd7ab4 (R9 review base): `pick.width`, `pick.height` and the
  `Heading` type of `walk_to.heading_degrees`.
* skills R10 delta, read at 7197f8e3: omitting `height` fails closed to
  MAX_HEIGHT (server.py:446, 9 call sites in robot.py). The figure labels it with
  the paper's wording (R10_STATE) and does not print that commit.

The tool groups follow sections/03_methodology.tex Section 3.2; their union is
asserted equal to the server's tool list. Nothing here is a measurement.
"""

from __future__ import annotations

import math

import _p08_common as C

C.setup_style()

STEM = "fig_mcp_skill_architecture"
COMMITS = C.load_json("p08_constants.json")["commits"]
KB, KB21 = COMMITS["kb_r20"]["sha"], COMMITS["kb_r21"]["sha"]
SK9, SK10 = COMMITS["sk_r9"]["sha"], COMMITS["sk_r10"]["sha"]
R10_STATE = "committed 7197f8e3"           # committed R10 skills delta (reviewed 7,7,7; see provenance)

# ---------------------------------------------------------------- pinned constants
TOOLS = C.const("kb.mcp.tools")
HIDDEN = sorted(C.const("kb.episode.HIDDEN"))
FINISH = C.const("kb.episode.FINISH")
FINISH_ARGS = C.const("kb.episode.FINISH_required")
NTOOLS = C.const("kb.episode.tool_count")
GROUPS = [   # sections/03_methodology.tex Section 3.2
    ("perception", ["get_status", "look", "locate"]),
    ("motion", ["stand", "point_head", "walk_to", "turn", "pick", "place", "release"]),
    ("interaction", ["say", "listen", "show_face"]),
    ("safety", ["stop"]),
]
DELTA_TOOLS = ("walk_to", "pick")

flat = [t for _, ts in GROUPS for t in ts]
assert sorted(flat) == sorted(TOOLS) and len(flat) == len(set(flat)) == len(TOOLS) == 14, flat
assert NTOOLS == len(TOOLS) - len(HIDDEN) + 1 == 13 and HIDDEN == ["listen", "say"] and FINISH == "finish"
assert FINISH_ARGS == ["answer"]


def bounds(key):
    lo, hi = (float(v) for v in C.const(key).split(","))
    return lo, hi


KB_W, SK_W, SK_H = bounds("kb.robot.width"), bounds("sk9.robot.width"), bounds("sk9.robot.height")
assert SK_W == bounds("sk10.robot.width") and SK_H == bounds("sk10.robot.height") and KB_W != SK_W
assert C.const("kb.server.pick_params") == ["x", "y", "z", "width"]
assert C.const("sk9.server.pick_params") == C.const("sk10.server.pick_params") == ["x", "y", "z", "width", "height"]
assert C.const("kb.server.pick_width") == C.const("sk9.server.pick_width")       # both bound by MIN/MAX_WIDTH
assert C.const("kb.server.walk_to_heading") == "Finite"
assert C.const("sk9.server.walk_to_heading") == C.const("sk10.server.walk_to_heading") == "Heading"
TURN = C.const("kb.robot.MAX_TURN_deg")
STRIDE = C.const("kb.robot.MAX_WALK_DISTANCE")
assert TURN == C.const("sk9.robot.MAX_TURN_deg") == 90.0 and STRIDE == C.const("sk9.robot.MAX_WALK_DISTANCE") == 2.0
assert C.const("kb.server.turn_bound") == C.const("sk9.server.Heading")         # +-degrees(MAX_TURN) on both
assert "MAX_WALK_DISTANCE" in C.const("kb.server.Stride") and "allow_inf_nan=False" in C.const("kb.server.Finite")
FAIL_H = C.const("sk10.server.fail_closed")
assert FAIL_H == SK_H[1] and "0.50" in C.const_entry("sk10.server.fail_closed")["source"]
assert C.const("sk9.robot.eff_h_fail_closed") == 0 and C.const("sk10.robot.eff_h_fail_closed") > 0
assert C.const("sk9.robot.height_none_skips") > 0
HZ, POLICY_HZ = C.const("kb.spec.CONTROL_RATE_HZ"), C.const("kb.spec.POLICY_RATE_HZ")
HOST, DPORT = C.const("kb.daemon.HOST"), C.const("kb.daemon.PORT")
PPORT = C.const("kb.phone.PORT")
assert PPORT == C.const("ios.RobotLink.port") == 8766 and (HOST, DPORT) == ("127.0.0.1", 8765)
CAMS = C.const("kb.vision.LinkCameras.NAMES")
assert len(CAMS) == 5 and "wrist" in C.const("kb.vision.LinkCameras.no_wrist")
SERVICE = C.const("ios.RobotLink.service")
assert SERVICE == C.const("ios.project.bonjour") == C.const("ios.RobotLink.r21.service") == "_tk1face._tcp"
PHONE_HOST = C.const("kb.phone.host")
assert PHONE_HOST == C.const("kb.server.real_phone") and "TK1_PHONE" in C.const_entry("kb.server.real_phone")["source"]
assert C.const("kb.phone.getaddrinfo") == "socket.getaddrinfo"
GUARDS = C.const("server.guards")
assert set(GUARDS) == {KB[:8], KB21[:8], SK9[:8], SK10[:8]} and len({tuple(sorted(g)) for g in GUARDS.values()}) == 1
assert C.const("kb.hw.Hardware_protocol") == "Hardware"
assert C.const("kb.docs.stack_hw") == "CAN, IMU, servos"


def num(v):
    """Integral rates without a decimal part (250.0 -> '250')."""
    assert float(v).is_integer(), v
    return "%d" % v


def m2(v):
    return "%.2f" % v


def mrange(r):
    return "%s\u2013%s m" % (m2(r[0]), m2(r[1]))


# ---------------------------------------------------------------- layout tokens
LEAD = 8.0                  # pt between stacked 7 pt lines
CAP = 5.1                   # Inter cap height at 7 pt: optical centring of a stack
ASC, DESC = 5.3, 1.7        # 7 pt Inter extent around a baseline
EDGE = dict(color=C.SLATEDEEP, lw=0.7, hl=4.0, hw=1.6)                         # exists, runs in simulation
PLAN = dict(color=C.SLATE, lw=0.7, ls=C.DASHED, hl=4.0, hw=1.6)                # planned hardware path
DOUBLE = dict(color=C.SLATEDEEP, lw=0.9, hl=4.0, hw=1.6, double=True, gap=1.1)  # in-process call
PITCH = 9.0                 # tool rows and guard lines share baselines
# Compact server box height: 6 tool/guard rows + title + margins (branch-delta table lives in Table 2).
SRV_H = 20.0 + 5 * PITCH + 6.5
LANES = [(4.0, 142.0), (148.0, 266.0), (272.0, 384.0), (390.0, 464.0)]
CORRIDOR = [x1 - 6.0 for _, x1 in LANES]                                      # planned paths, right of each lane

PRINTED = []                # (text, source) for the provenance record


def rec(text, source):
    PRINTED.append({"text": text, "source": source})


def parts(s, color=C.INK, weight="normal"):
    """C.rich markup, with the monospace runs set in the line's weight too (bold titles)."""
    return [(t, dict(o, weight=weight)) for t, o in C.rich(s, color=color, weight=weight)]


def first_base(y_mid, n, lead=LEAD):
    """Baseline of the first of n lines optically centred on y_mid (cap height; free labels)."""
    return y_mid + ((n - 1) * lead - CAP) / 2.0


def ink_base(y_mid, n, lead=LEAD):
    """Baseline of the first of n lines whose ascender-to-descender extent is centred on y_mid (boxes)."""
    return y_mid + ((n - 1) * lead - (ASC - DESC)) / 2.0


def stack(cv, x, base0, lines, ha="left", color=C.INK, bold_first=False, lead=LEAD, mask=False):
    """Rich-markup lines downward from base0. Returns (x_left, x_right, y_top, y_bottom) of the ink box."""
    lo, hi = math.inf, -math.inf
    for i, s in enumerate(lines):
        base = base0 - i * lead
        p = parts(s, color, "bold" if bold_first and i == 0 else "normal")
        w = cv.runs_width(p)
        x0 = {"left": x, "center": x - w / 2.0, "right": x - w}[ha]
        if mask:
            cv.rect(x0 - 1.4, base - DESC - 0.3, w + 2.8, ASC + DESC + 0.6, fc=C.PAPER, ec="none", r=0, z=5.5)
        cv.runs(x0, base, p)
        lo, hi = min(lo, x0), max(hi, x0 + w)
    return lo, hi, base0 + ASC, base0 - (len(lines) - 1) * lead - DESC


def box(cv, x0, x1, y0, y1, lines, role, ls="solid", color=C.INK, pad=4.0):
    """Rounded box with centred rich lines, the first bold; asserts the text fits."""
    st = C.ROLE[role]
    cv.rect(x0, y0, x1 - x0, y1 - y0, fc=st["fc"], ec=st["ec"], lw=0.8, ls=ls, r=3.0, z=2)
    lo, hi, top, bot = stack(cv, (x0 + x1) / 2.0, ink_base((y0 + y1) / 2.0, len(lines)), lines, ha="center",
                             color=color, bold_first=True)
    assert lo >= x0 + pad and hi <= x1 - pad, ("box text too wide", lines, round(lo - x0, 1), round(x1 - hi, 1))
    assert top <= y1 - 2.9 and bot >= y0 + 2.9, ("box text too tall", lines, round(y1 - top, 1), round(bot - y0, 1))


def rich_chip(cv, x0, yc, p, ec=C.SLATEDEEP, ls="solid", lw=0.6, fc=C.PAPER, padx=3.4, h=12.25):
    """Badge-height chip around runs `p`, left edge x0, centred on yc. Returns its right edge."""
    w = cv.runs_width(p) + 2 * padx
    cv.rect(x0, yc - h / 2.0, w, h, fc=fc, ec=ec, lw=lw, ls=ls, r=2.2, z=7)
    cv.runs(x0 + padx, yc - 0.36 * C.TICK, p, z=8)
    return x0 + w


def legend(cv, x, base0, pitch=8.0):
    rows = [("edge", EDGE, "exists; runs in simulation"),
            ("edge", PLAN, "planned hardware path"),
            ("edge", DOUBLE, "in-process call"),
            ("box", dict(role="sim", ls="solid"), "simulation substitute"),
            ("box", dict(role="hw", ls=C.DASHED), "planned hardware, not built")]
    for i, (kind, st, label) in enumerate(rows):
        base = base0 - i * pitch
        ym = base + CAP / 2.0
        if kind == "edge":
            cv.arrow([(x, ym), (x + 15.0, ym)], **st)
        else:
            r = C.ROLE[st["role"]]
            cv.rect(x, ym - 3.0, 15.0, 6.0, fc=r["fc"], ec=r["ec"], lw=0.8, ls=st["ls"], r=1.5, z=3)
        cv.text(x + 18.5, base, label, color=C.SLATEDEEP)
    return base0 - (len(rows) - 1) * pitch - DESC


def legend_width(cv):
    return 18.5 + max(cv.tw(s) for s in ("exists; runs in simulation", "planned hardware path", "in-process call",
                                         "simulation substitute", "planned hardware, not built"))


def main():
    cv = C.Canvas("wide", 5.2)          # provisional height; trimmed by fit_height below
    W, top = cv.W, cv.H
    assert abs(W - 468.0) < 1e-6

    # ---------------------------------------------------------------- band A: the two clients (no badge pills; Opus M003)
    a_top = top - 5.0
    a_bot = a_top - 21.0
    n1 = (4.0, 100.0)
    n2 = (140.0, 236.0)
    box(cv, n1[0], n1[1], a_bot, a_top, ["LLM host (MCP client)", "on the station"], "client")
    box(cv, n2[0], n2[1], a_bot, a_top, ["KineBench `Episode`", "`kinebench/episode.py`"], "client")
    rec("LLM host (MCP client) on the station", C.const_src("kb.docs.station"))
    rec("KineBench Episode, kinebench/episode.py", C.const_src("kb.episode.SERVING"))

    leg_x = W - 4.0 - legend_width(cv)
    leg_low = legend(cv, leg_x, a_top - 3.5)

    ys = min(a_bot - 21.0, leg_low - 4.5)          # server top
    srv_bot = ys - SRV_H
    x_a1, x_a2 = (n1[0] + n1[1]) / 2.0, (n2[0] + n2[1]) / 2.0
    cv.arrow([(x_a1, a_bot), (x_a1, ys)], **PLAN)
    cv.arrow([(x_a2, a_bot), (x_a2, ys)], **DOUBLE)
    mid = (a_bot + ys) / 2.0
    l1 = stack(cv, x_a1 + 6.0, first_base(mid, 2), ["stdio over SSH", "(planned deployment)"], color=C.SLATEDEEP)
    l2 = stack(cv, x_a2 + 6.0, first_base(mid, 2), ["in-process: `_serve()`", "under the `SERVING` lock"])
    assert l1[1] + 6.0 <= n2[0] and l2[1] + 8.0 <= leg_x, (round(l1[1], 1), round(l2[1], 1), round(leg_x, 1))
    assert l1[2] <= a_bot - 2.0 and l1[3] >= ys + 2.0
    rec("stdio over SSH (planned deployment)", C.const_src("kb.server.stdio_ssh") + "; " +
        C.const_src("kb.docs.stack"))
    rec("in-process: _serve() under the SERVING lock", C.const_src("kb.episode.SERVING") + "; " +
        C.const_src("kb.episode.attach"))

    # ---------------------------------------------------------------- the MCP server
    C_SKY = C.ROLE["server"]
    cv.rect(4.0, srv_bot, 460.0, ys - srv_bot, fc=C_SKY["fc"], ec=C_SKY["ec"], lw=0.8, r=3.0, z=1)
    title = "`mcp_server/server.py` \u00b7 %d tools, same names on both branches" % len(TOOLS)
    cv.runs(10.0, ys - 10.5, parts(title, weight="bold"))
    rec(title.replace("`", ""), "kb.mcp.tools (%d @guarded_tool definitions, %s); the extractor asserts the same "
        "names at %s, %s and %s" % (len(TOOLS), C.const_src("kb.mcp.tools"), KB21[:8], SK9[:8], SK10[:8]))
    sep_x, gx, gx_lim = 260.0, 266.0, 458.0
    assert 10.0 + cv.runs_width(parts(title, weight="bold")) + 6.0 <= sep_x

    # tool rows: the motion group wraps after its fourth tool
    rows = []
    for group, tools in GROUPS:
        if group == "motion":
            rows += [(group, tools[:4]), ("", tools[4:])]
        else:
            rows.append((group, tools))
    assert [t for _, ts in rows for t in ts] == flat
    rows.append(("KineBench", None))
    lab_w = max(cv.tw(g) for g, _ in rows if g)
    tx = 10.0 + lab_w + 10.0
    gap = 6.5
    for i, (group, tools) in enumerate(rows):
        base = ys - 20.0 - PITCH * i
        if group:
            cv.text(10.0, base, group, color=C.SLATEDEEP)
        x = tx
        if tools is None:
            s = "+ `%s(%s)`, intercepted by `Episode`: %d \u2212 %d + 1 = %d" % (
                FINISH, FINISH_ARGS[0], len(TOOLS), len(HIDDEN), NTOOLS)
            x += cv.runs(x, base, parts(s))
            rec(s.replace("`", ""), "%s; %s; %s; %s" % (C.const_src("kb.episode.FINISH"),
                                                       C.const_src("kb.episode.FINISH_required"),
                                                       C.const_src("kb.episode.HIDDEN"),
                                                       C.const_src("kb.episode.tool_count")))
        else:
            for t in tools:
                hidden = t in HIDDEN
                w = cv.tw(t, mono=True)
                cv.text(x, base, t, mono=True, color=C.SLATEDEEP if hidden else C.INK)
                if hidden:
                    cv.line([(x - 0.6, base + 2.3), (x + w + 0.6, base + 2.3)], color=C.SLATEDEEP, lw=0.6, z=7)
                x += w
                if t in DELTA_TOOLS:
                    x += 1.2
                    cv.text(x, base, "\u0394", weight="bold")
                    x += cv.tw("\u0394", weight="bold")
                x += gap
            if group == "interaction":
                note = "struck: hidden from KineBench"
                cv.text(x + 2.0, base, note, color=C.SLATEDEEP)
                x += 2.0 + cv.tw(note) + gap
                rec("say, listen struck: hidden from KineBench", C.const_src("kb.episode.HIDDEN"))
            x -= gap
        assert x + 4.0 <= sep_x, ("tool row reaches the guards", group, round(x, 1))
    rec("tool groups perception / motion / interaction / safety", "sections/03_methodology.tex Section 3.2; union "
        "asserted equal to kb.mcp.tools")
    rec("\u0394 after walk_to and pick", "fields that differ between the branches: pick_params %s vs %s; "
        "walk_to heading %s vs %s" % (C.const("kb.server.pick_params"), C.const("sk9.server.pick_params"),
                                      C.const("kb.server.walk_to_heading"), C.const("sk9.server.walk_to_heading")))

    # guards column
    low = ys - 20.0 - PITCH * (len(rows) - 1)          # last tool row and last guard line
    cv.line([(sep_x, ys - 4.0), (sep_x, low - 2.5)], color=C.HAIR, lw=0.6, z=2)
    cv.runs(gx, ys - 10.5, parts("Guards, same on both branches", weight="bold"))
    g = GUARDS[KB[:8]]
    guard_lines = [
        ("`Finite`: NaN and \u00b1inf refused in every number", ["Finite"], C.const_src("kb.server.Finite")),
        ("`Stride`: `walk_to` \u00b1%s m per axis; `turn` \u00b1%s\u00b0" % (C.fmt_num(STRIDE), num(TURN)),
         ["Stride"], "%s; %s; %s; %s" % (C.const_src("kb.server.Stride"), C.const_src("kb.robot.MAX_WALK_DISTANCE"),
                                         C.const_src("kb.server.turn_bound"), C.const_src("kb.robot.MAX_TURN_deg"))),
        ("`_motion` lock: a second motion tool is refused", ["_motion lock", "busy reply"],
         C.const_src("kb.server.motion_lock") + "; " + C.const_src("kb.server.busy_reply")),
        ("`stop` never takes the lock", ["stop never takes it"], C.const_src("kb.server.motion_lock")),
        ("an exception is logged, returned as `Failed: <reason>`", ["Failed: <reason>"],
         C.const_src("kb.server.failed_form")),
        ("call log: strict JSON; refusals logged; never fails a tool",
         ["strict JSON log", "schema refusals logged", "log never fails a tool"],
         C.const_src("kb.server.log_strict") + "; " + C.const_src("kb.server.schema_refusal_log")),
    ]
    for i, (s, keys, src) in enumerate(guard_lines):
        base = ys - 20.0 - PITCH * i
        w = cv.runs(gx, base, parts(s))
        assert gx + w <= gx_lim, ("guard line too wide", s, round(gx + w - gx_lim, 1))
        assert all(k in g for k in keys)
        rec(s.replace("`", ""), src + "; same guard lines on all four commits: " + ", ".join(
            "%s %s" % (c, "/".join(str(GUARDS[c][k]) for k in keys)) for c in GUARDS))

    # Branch-delta schema comparison lives in Table 2 (Opus M005: no in-figure table or nested box).
    assert len(guard_lines) == len(rows)
    assert abs(srv_bot - (low - 6.5)) < 1e-6, ("server height", round(low - 6.5 - srv_bot, 2))

    # ---------------------------------------------------------------- trunk and skills
    sk_top = srv_bot - 12.0
    sk_bot = sk_top - 18.0
    trunk_x = W / 2.0
    cv.arrow([(trunk_x, srv_bot), (trunk_x, sk_top)], **DOUBLE)
    stack(cv, trunk_x + 6.0, first_base((srv_bot + sk_top) / 2.0, 1), ["Python calls into `skills/`"])
    rec("Python calls into skills/", "mcp_server/server.py@%s imports skills.robot, skills.vision, skills.phone, "
        "skills.speech" % KB[:8])
    C_SK = C.ROLE["skill"]
    cv.rect(4.0, sk_bot, 460.0, sk_top - sk_bot, fc=C_SK["fc"], ec=C_SK["ec"], lw=0.8, r=3.0, z=2)
    mods = ["`robot.py` \u00b7 `kinematics.py`", "`vision.py`", "`phone.py`", "`speech.py`"]
    for (x0, x1), s in zip(LANES, mods):
        lo, hi, _, _ = stack(cv, (x0 + x1) / 2.0, first_base((sk_top + sk_bot) / 2.0, 1), [s], ha="center")
        assert x0 + 4.0 <= lo and hi <= x1 - 4.0
    for (_, a1), (b0, _) in zip(LANES[:-1], LANES[1:]):
        xs = (a1 + b0) / 2.0
        cv.line([(xs, sk_bot + 3.5), (xs, sk_top - 3.5)], color=mix_line(), lw=0.6, z=3)

    # ---------------------------------------------------------------- T row: links below the skills
    ROW = 37.0                                         # D, S and H rows: 3 pt around a 4-line box
    d_top = sk_bot - 24.0
    t_mid = (sk_bot + d_top) / 2.0
    d_bot = d_top - ROW
    s_top = d_bot - 12.0
    s_bot = s_top - ROW
    h_top = s_bot - 8.0
    h_bot = h_top - ROW

    x_step, x_tcp = 40.0, 106.0
    cv.arrow([(x_step, sk_bot), (x_step, d_top)], **DOUBLE)
    cv.arrow([(x_tcp, sk_bot), (x_tcp, d_top)], **EDGE)
    sim = C.ROLE["sim"]
    chip_y = t_mid + 1.2                               # above centre: room for the arrowheads below
    cs = cv.chip(x_step, chip_y, "SteppingLink", mono=True, fc=sim["fc"], ec=sim["ec"], lw=0.8, anchor="center")
    ct = cv.chip(x_tcp, chip_y, "TcpLink", mono=True, fc=C.PAPER, ec=C.SLATEDEEP, lw=0.6, anchor="center")
    assert cs[0] >= 6.0 and cs[0] + cs[1] + 6.0 <= ct[0] and ct[0] + ct[1] + 4.0 <= CORRIDOR[0]
    assert chip_y - cs[2] / 2.0 - d_top >= 4.0 + 3.0, "arrowhead crowds the link chip"
    rec("SteppingLink (simulation substitute, in-process)", C.const_src("kb.client.SteppingLink_doc") + "; " +
        C.const_src("kb.episode.budget_link"))
    rec("TcpLink", C.const_src("kb.client.TcpLink_stop") + "; mcp_server/server.py@%s robot() builds TcpLink()" %
        KB[:8])

    x_cam, x_ph = LANES[1][0] + 10.0, LANES[2][0] + 10.0
    cv.arrow([(x_cam, sk_bot), (x_cam, s_top)], **DOUBLE)
    cv.arrow([(x_ph, sk_bot), (x_ph, s_top)], **DOUBLE)
    lc = stack(cv, x_cam + 6.0, first_base(t_mid, 2), ["frames fetched over", "the daemon link"])
    lp = stack(cv, x_ph + 6.0, first_base(t_mid, 2), ["rear camera fetched", "over the daemon link"])
    assert lc[1] + 6.0 <= CORRIDOR[1] and lp[1] + 6.0 <= CORRIDOR[2]
    assert lc[2] <= sk_bot - 2.0 and lc[3] >= d_top + 2.0
    rec("frames fetched over the daemon link", C.const_src("kb.vision.LinkCameras_doc"))
    rec("rear camera fetched over the daemon link", C.const_src("kb.phone.SimPhone_doc") +
        "; SimPhone.photo reads LinkCameras(link).frame(\"phone_rear\")")

    # planned corridors
    for i, xc in enumerate(CORRIDOR):
        y_from = d_bot if i == 0 else sk_bot
        cv.arrow([(xc, y_from), (xc, h_top)], **PLAN)

    # ---------------------------------------------------------------- D row: daemon and planned transports
    box(cv, LANES[0][0], LANES[0][1], d_bot, d_top,
        ["`lowlevel/daemon.py`", "%s Hz control, %s Hz policy" % (num(HZ), num(POLICY_HZ)),
         "JSON-lines RPC on `%s:%d`" % (HOST, DPORT), "`SafeRobot`: sole actuator writer"], "neutral")
    rec("lowlevel/daemon.py, %s Hz control, %s Hz policy" % (num(HZ), num(POLICY_HZ)),
        C.const_src("kb.spec.CONTROL_RATE_HZ") + "; " + C.const_src("kb.spec.POLICY_RATE_HZ"))
    rec("JSON-lines RPC on %s:%d" % (HOST, DPORT), C.const_src("kb.daemon.rpc") + "; " + C.const_src("kb.daemon.PORT"))
    rec("SafeRobot: sole actuator writer", C.const_src("kb.docs.saferobot"))
    d_mid = (d_top + d_bot) / 2.0
    transports = [
        (1, ["`RealCameras`:", "pyrealsense2, UVC"], C.const_src("kb.vision.RealCameras_doc")),
        (2, ["`Phone` client:", "TCP %d, one" % PPORT, "JSON line per request"],
         C.const_src("kb.phone.PORT") + "; " + C.const_src("kb.phone.protocol")),
        (3, ["audio", "subprocesses"], C.const_src("kb.speech.say_engines") + "; " +
         C.const_src("kb.speech.listen_engines")),
    ]
    for lane, lines, src in transports:
        lo, hi, t_, b_ = stack(cv, CORRIDOR[lane] - 6.0, first_base(d_mid, len(lines)), lines, ha="right",
                               color=C.SLATEDEEP)
        assert lo >= LANES[lane][0] + (14.0 if lane in (1, 2) else 2.0), (lines, round(lo, 1))
        assert t_ <= d_top - 1.0 and b_ >= d_bot + 1.0
        rec(" ".join(lines).replace("`", ""), src)

    # ---------------------------------------------------------------- S row: simulation substitutes
    x_hw = 40.0
    cv.arrow([(x_hw, d_bot), (x_hw, s_top)], **DOUBLE)
    lh = stack(cv, x_hw + 6.0, first_base((d_bot + s_top) / 2.0, 1), ["`Hardware` interface"])
    assert lh[1] + 6.0 <= CORRIDOR[0]
    rec("Hardware interface (SimRobot and RealHardware implement it)", C.const_src("kb.hw.Hardware_protocol") +
        "; " + C.const_src("kb.hw.SimRobot_same"))
    w_sim = [x1 - x0 - 14.0 for x0, x1 in LANES]
    box(cv, LANES[0][0], LANES[0][0] + w_sim[0], s_bot, s_top, ["`SimRobot`", "MuJoCo, `sim/world.py`"], "sim")
    cam_lines = ["`LinkCameras`", ", ".join("`%s`" % c for c in CAMS[:3]) + ",",
                 ", ".join("`%s`" % c for c in CAMS[3:]), "no wrist cameras"]
    box(cv, LANES[1][0], LANES[1][0] + w_sim[1], s_bot, s_top, cam_lines, "sim")
    box(cv, LANES[2][0], LANES[2][0] + w_sim[2], s_bot, s_top,
        ["`SimPhone`", "rear camera on the head,", "face remembered"], "sim")
    stack(cv, (LANES[3][0] + LANES[3][1]) / 2.0, first_base((s_top + s_bot) / 2.0, 2), ["no simulation", "substitute"],
          ha="center", color=C.SLATEDEEP)
    rec("SimRobot: MuJoCo, sim/world.py", C.const_src("kb.episode.robot_wiring") + "; kinebench/episode.py@%s:306 "
        "SimRobot(body, props)" % KB[:8])
    rec("LinkCameras: %s; no wrist cameras" % ", ".join(CAMS),
        C.const_src("kb.vision.LinkCameras.NAMES") + "; " + C.const_src("kb.vision.LinkCameras.no_wrist"))
    rec("SimPhone: rear camera on the head, face remembered", C.const_src("kb.phone.SimPhone_doc"))

    # ---------------------------------------------------------------- H row: planned hardware
    hw = [
        ["`RealHardware`", "SocketCAN, serial ports", C.const("kb.docs.stack_hw")],
        ["RealSense D435i", "stereo pair, wrist cameras"],
        ["phone running `TK1Face`", "advertises `%s`" % SERVICE, "dialled as `%s`" % PHONE_HOST,
         "via `getaddrinfo`"],
        ["mic, speaker"],
    ]
    for (x0, x1), lines in zip(LANES, hw):
        box(cv, x0, x1, h_bot, h_top, lines, "hw", ls=C.DASHED, color=C.SLATEDEEP)
    rec("RealHardware: SocketCAN, serial ports; CAN, IMU, servos",
        C.const_src("kb.hw.RealHardware_doc") + "; " + C.const_src("kb.docs.stack_hw"))
    rec("RealSense D435i: stereo pair, wrist cameras", C.const_src("kb.vision.RealCameras_doc"))
    rec("phone running TK1Face: advertises %s, dialled as %s via getaddrinfo" % (SERVICE, PHONE_HOST),
        "%s; %s; %s; %s" % (C.const_src("ios.RobotLink.service"), C.const_src("ios.project.bonjour"),
                            C.const_src("kb.phone.host"), C.const_src("kb.phone.getaddrinfo")))
    rec("mic, speaker", C.const_src("kb.episode.HIDDEN") + " (HIDDEN docstring: they need a speaker and microphone)")

    # ---------------------------------------------------------------- clean unboxed provenance footer (Carbon D003: exact 96587d73 & 7197f8e3)
    p_base = h_bot - 11.5
    p_runs = [
        ("Pinned unmerged branches: ", {"weight": "bold", "color": C.SLATEDEEP}),
        ("KineBench/iOS ", {"color": C.SLATEDEEP}),
        (KB21[:8], {"mono": True, "color": C.INK}),
        ("  \u00b7  skills/MCP ", {"color": C.SLATEDEEP}),
        (SK10[:8], {"mono": True, "color": C.INK}),
        ("  (\u0394: branch-specific bounds in Table 2)", {"color": C.SLATEDEEP}),
    ]
    pw = cv.runs(4.0, p_base, p_runs)
    assert 4.0 + pw <= W - 4.0, round(4.0 + pw, 1)
    rec("Pinned unmerged branches: KineBench/iOS %s · skills/MCP %s" % (KB21[:8], SK10[:8]),
        "data/p08_constants.json commits kb_r21 (%s) and sk_r10 (%s)" % (KB21[:8], SK10[:8]))

    h = cv.fit_height(p_base - DESC, margin=3.5)
    C.save(cv.fig, STEM)
    write_provenance(h)
    print("wrote %s (%.2f x %.2f in)" % (STEM, W / 72.0, h / 72.0))


def mix_line():
    return C.mix(C.GREEN, 0.45)


def write_provenance(h):
    C.write_provenance(STEM, {
        "figure": STEM,
        "tex": "sections/03_methodology.tex (figure*, \\tkwidegraphic)",
        "size_in": [6.5, round(h / 72.0, 2)],
        "tier": "T2 (repository-documented); architecture schematic of pinned commits 96587d73 and 7197f8e3",
        "badges": [],
        "command": "python3 -B make_fig_mcp_skill_architecture.py",
        "sources": [
            {"repo": "tk1 robot, branch tk1-sim-kinebench-ios", "commit": KB21,
             "paths": ["mcp_server/server.py", "kinebench/episode.py", "skills/robot.py", "skills/vision.py",
                       "skills/phone.py", "skills/speech.py", "lowlevel/daemon.py", "lowlevel/client.py",
                       "lowlevel/hardware.py", "spec/robot.py", "docs/software.md", "ios/TK1Face/RobotLink.swift",
                       "ios/project.yml"],
             "role": "KineBench/iOS branch (96587d73): server tools, guards, Episode, daemon, cameras, phone"},
            {"repo": "tk1 robot, skills branch", "commit": SK10,
             "paths": ["mcp_server/server.py", "skills/robot.py"],
             "role": "Skills/MCP branch (7197f8e3): identical 14 tool names and guards; delta bounds in Table 2"},
        ],
        "printed_values": PRINTED,
        "simplifications": [
            "LinkCameras and SimPhone are drawn as direct calls from vision.py and phone.py; their frames travel over the daemon link.",
            "Branch-specific schema differences on pick and walk_to (marked delta) are tabulated in Table 2.",
        ],
        "discrepancies_with_tex": [],
    })


if __name__ == "__main__":
    main()
