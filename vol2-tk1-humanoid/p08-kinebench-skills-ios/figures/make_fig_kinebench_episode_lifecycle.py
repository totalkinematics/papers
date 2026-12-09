"""Figure: anatomy of a KineBench episode, kinebench/episode.py (T2 schematic).

A UML-style sequence diagram of code, not of data. Every name, number and order
below is read from the KineBench branch at commit a48b3d02 (Round 20, reviewed)
through data/p08_constants.json, which extract_p08_constants.py pins to source
lines. Commit 96587d73 (Round 21, review pending) changes episode.py only to turn
a numeric finish answer into a string (lines 426-439), so the lifecycle drawn
here holds at both commits.

Lifelines, left to right: the agent (a model adapter, kinebench/agents.py), the
Episode (kinebench/episode.py), the MCP server (mcp_server/server.py), the skills
(skills/robot.py), the budgeted stepping link with the daemon at the control
rate, MuJoCo (sim/world.py SimRobot) and the task scorer (kinebench/tasks.py).

1. Episode.__post_init__: task.setup(default_rng(seed)) gives props and ground
   truth; SimRobot(body, props), the daemon and _BudgetSteppingLink are built.
2. Episode.tools(): _serve(mcp.server.list_tools) minus HIDDEN = {say, listen},
   plus FINISH: 14 - 2 + 1 = 13 schemas.
3. The adapter loops while not episode.done (agents.py:210, 342). Each model API
   call is timed on the monotonic clock and billed with episode.think(s)
   (agents.py:223, 345), which steps the daemon one control tick (4 ms) at a time
   while the robot holds its behaviour. Episode.call intercepts finish (answer
   kept, episode finished) before any server call; other tools run through
   _serve under the SERVING lock with mcp.LOG swapped and the episode's robot
   attached, then CLOSED attached on exit. A skill's status poll steps
   ticks_per_poll = 25 ticks (0.1 s at 250 Hz), clamped to the remaining budget;
   once the budget is spent the link raises Cancelled only while a motion skill
   is bound (robot._skill.base set).
4. Episode.stop(): error, finish, time, calls, else the model's own stop reason
   (end_turn when it stopped calling tools).
5. Scorers call episode.settle(SETTLE = 1.0 s), which runs at most once and
   freezes episode_time at its start; count's scorer never settles.
6. Scorers read MuJoCo contacts, body poses and velocities (ground truth).
7. __main__.run_one: score, then episode.record(score, ...): strict JSON
   (allow_nan=False); a diverged simulation records the error "simulation
   diverged" with score 0; errored episodes leave the success denominator.

The bottom strip is schematic: not to scale, no episode data.
"""

from __future__ import annotations

import math

import _p08_common as C

C.setup_style()

STEM = "fig_kinebench_episode_lifecycle"
A48 = C.load_json("p08_constants.json")["commits"]["kb_r20"]["sha"]
R21 = C.load_json("p08_constants.json")["commits"]["kb_r21"]["sha"]

# ---------------------------------------------------------------- pinned constants
TPP = C.const("kb.episode.ticks_per_poll")          # 25 ticks per status poll
HZ = C.const("kb.spec.CONTROL_RATE_HZ")             # 250 Hz control rate
SETTLE = C.const("kb.tasks.SETTLE")                 # 1.0 s settle window
HIDDEN = sorted(C.const("kb.episode.HIDDEN"))       # listen, say
FINISH = C.const("kb.episode.FINISH")               # "finish"
NTOOLS = C.const("kb.episode.tool_count")           # 13
TOOLS = C.const("kb.mcp.tools")                     # 14 server tools
STOP = C.const("kb.episode.stop_order")             # error, finish, time, calls, end_turn
TASKS = C.const("kb.tasks.TASKS")

assert NTOOLS == len(TOOLS) - len(HIDDEN) + 1 and set(HIDDEN) <= set(TOOLS)
assert STOP == ["error", "finish", "time", "calls", "end_turn"]
NO_SETTLE = [t["id"] for t in TASKS if not t["settles"]]
assert NO_SETTLE == ["count"], NO_SETTLE
BUDGETS = sorted({t["robot_seconds"] for t in TASKS})


def num(v):
    """Pinned number as printed: integral values without a decimal part unless given as 1.0-style floats."""
    if isinstance(v, float) and v.is_integer() and abs(v) >= 2:
        return "%d" % v
    return C.fmt_num(v)


TICK_MS = num(1000.0 / HZ)              # "4"
POLL_S = num(TPP / HZ)                  # "0.1"
HZ_S = num(HZ)                          # "250"
SETTLE_S = num(SETTLE)                  # "1.0"
assert (TICK_MS, POLL_S, HZ_S, SETTLE_S) == ("4", "0.1", "250", "1.0")

# ---------------------------------------------------------------- layout tokens
LEAD = 8.0                  # pt between stacked 7 pt label lines
LIFT = 2.7                  # label baseline above its arrow
ASC, DESC = 5.3, 1.7        # 7 pt Inter extent around a baseline
CALL = dict(color=C.INK, lw=0.7, hl=4.0, hw=1.6)
REPLY = dict(color=C.SLATEDEEP, lw=0.7, ls=(0, (2.4, 1.6)), hl=4.0, hw=1.6)
BAR_W = 5.0                 # activation bar width
X_MARK = 8.0                # step markers, left gutter

LANES = {   # key: (x, title, sub, sub is code, role)
    "agent": (42.0, "Agent", "model adapter", False, "client"),
    "episode": (134.0, "Episode", "episode.py", True, "client"),
    "mcp": (192.0, "MCP server", "server.py", True, "server"),
    "skills": (242.0, "Skills", "robot.py", True, "skill"),
    "link": (300.0, "Budget link", "daemon, %s Hz" % HZ_S, False, "sim"),
    "mujoco": (358.0, "MuJoCo", "SimRobot", True, "sim"),
    "scorer": (444.0, "Scorer", "tasks.py", True, "neutral"),
}
X = {k: v[0] for k, v in LANES.items()}


def text_width(cv, s):
    return cv.runs_width(C.rich(s))


def labels(cv, x, y_arrow, lines, ha="center", mask=True, color=C.INK, span=None, masks=None):
    """Stack rich-markup `lines` above an arrow at y_arrow; record one unified block mask.

    span=(x0, x1) asserts every line stays inside the arrow's extent. Returns (x0, x1, top).
    """
    n = len(lines)
    lo, hi = math.inf, -math.inf
    y_bot = y_arrow + LIFT - DESC
    y_top = y_arrow + LIFT + (n - 1) * LEAD + ASC
    prepared = []
    for i, s in enumerate(lines):
        base = y_arrow + LIFT + (n - 1 - i) * LEAD
        parts = C.rich(s, color=color)
        w = cv.runs_width(parts)
        x0 = {"left": x, "center": x - w / 2.0, "right": x - w}[ha]
        prepared.append((x0, base, parts))
        lo, hi = min(lo, x0), max(hi, x0 + w)
    if mask:
        box = (lo - 2.4, y_bot - 2.2, hi + 2.4, y_top + 2.2)
        cv.rect(box[0], box[1], box[2] - box[0], box[3] - box[1], fc=C.PAPER, ec="none", r=0, z=1.5)
        if masks is not None:
            masks.append(box)
    for x0, base, parts in prepared:
        cv.runs(x0, base, parts)
    if span is not None:
        assert span[0] + 2.0 <= lo and hi <= span[1] - 2.0, ("label outside its arrow", lines, round(lo, 1),
                                                             round(hi, 1), span)
    return lo, hi, y_top


def note(cv, x, y_base, lines, mask=True, color=C.SLATEDEEP, limit=None, masks=None):
    """Left-aligned note lines, first baseline at y_base, with one unified block mask."""
    right = x
    prepared = []
    for i, s in enumerate(lines):
        parts = C.rich(s, color=color)
        w = cv.runs_width(parts)
        base = y_base - i * LEAD
        prepared.append((base, parts))
        right = max(right, x + w)
    y_top = y_base + ASC
    y_bot = y_base - (len(lines) - 1) * LEAD - DESC
    if mask:
        box = (x - 2.4, y_bot - 2.2, right + 2.4, y_top + 2.2)
        cv.rect(box[0], box[1], box[2] - box[0], box[3] - box[1], fc=C.PAPER, ec="none", r=0, z=1.5)
        if masks is not None:
            masks.append(box)
    for base, parts in prepared:
        cv.runs(x, base, parts)
    if limit is not None:
        assert right <= limit, ("note too wide", lines, round(right - limit, 1))
    return right, y_base - (len(lines) - 1) * LEAD


def message(cv, y, a, b, style=CALL, a_off=0.0, b_off=0.0):
    """Horizontal message from lane (or x) a to lane (or x) b at height y."""
    xa = X[a] if isinstance(a, str) else a
    xb = X[b] if isinstance(b, str) else b
    sgn = 1.0 if xb > xa else -1.0
    cv.arrow([(xa + sgn * a_off, y), (xb - sgn * b_off, y)], **style)
    return xa, xb


def bar(cv, lane, y_top, y_bot, role=None, fc=None, ec=None, hatch=None, hatchcolor=None, ls="solid"):
    st = C.ROLE[role] if role else {}
    cv.rect(X[lane] - BAR_W / 2.0, y_bot, BAR_W, y_top - y_bot, fc=fc or st.get("fc", C.PAPER),
            ec=ec or st.get("ec", C.SLATEDEEP), lw=0.6, r=0, z=2.5, hatch=hatch, hatchcolor=hatchcolor, ls=ls)


def marker(cv, y, n):
    """Filled step marker (n = 1..7) in the left gutter, centred at height y."""
    cv.ax.add_patch(C.matplotlib.patches.Circle((X_MARK, y), 4.7, fc=C.INK, ec="none", zorder=7))
    cv.text(X_MARK, y - 2.55, str(n), weight="bold", color=C.PAPER, ha="center", z=8)


def frame(cv, x0, y_top, x1, y_bot, tab, guard, masks=None):
    """UML combined fragment: square frame, pentagon name tab, guard text right of the tab."""
    cv.rect(x0, y_bot, x1 - x0, y_top - y_bot, fc="none", ec=C.SLATEDEEP, lw=0.7, r=0, z=2)
    tw = cv.tw(tab, C.TICK, "bold") + 8.0
    th = 10.0
    cv.poly([(x0, y_top), (x0 + tw, y_top), (x0 + tw, y_top - th + 3.2), (x0 + tw - 3.2, y_top - th),
             (x0, y_top - th)], fc=C.PAPER, ec=C.SLATEDEEP, lw=0.7, z=2.2)
    cv.text(x0 + 3.6, y_top - th + 2.9, tab, weight="bold", z=6)
    gx = x0 + tw + 4.0
    parts = C.rich(guard, color=C.INK)
    w = cv.runs_width(parts)
    box = (gx - 2.4, y_top - th + 2.9 - DESC - 2.2, gx + w + 2.4, y_top - th + 2.9 + ASC + 2.2)
    cv.rect(box[0], box[1], box[2] - box[0], box[3] - box[1], fc=C.PAPER, ec="none", r=0, z=1.5)
    if masks is not None:
        masks.append(box)
        masks.append((x0 - 1.0, y_top - th - 1.0, x0 + tw + 1.0, y_top + 1.0))
    cv.runs(gx, y_top - th + 2.9, parts)
    return y_top - th, gx + w


def _subtract_intervals(lo, hi, cuts):
    """Return disjoint sub-intervals of [lo, hi] after subtracting all (a, b) in cuts."""
    segs = [(lo, hi)]
    for a, b in cuts:
        nxt = []
        for s0, s1 in segs:
            if b <= s0 or a >= s1:
                nxt.append((s0, s1))
            else:
                if s0 < a:
                    nxt.append((s0, a))
                if b < s1:
                    nxt.append((b, s1))
        segs = nxt
    return [(s0, s1) for s0, s1 in segs if s1 - s0 >= 1.5]


def key_arrow(cv, x, y, style, label):
    """One legend entry: a 14 pt sample arrow, then its label. Returns the right x."""
    cv.arrow([(x, y + 2.4), (x + 14.0, y + 2.4)], **style)
    cv.text(x + 16.5, y, label, color=C.SLATEDEEP)
    return x + 16.5 + cv.tw(label)


def key_width(cv, labels_):
    return sum(16.5 + cv.tw(s) for s in labels_) + 8.0 * (len(labels_) - 1)


def main():
    cv = C.Canvas("wide", 4.4)          # provisional height; trimmed by fit_height below
    W, top = cv.W, cv.H

    # ---------------------------------------------------------------- lifeline heads (no badge pills or title; Opus M003, M004)
    box_top, box_h = top - 4.0, 19.0
    box_bot = box_top - box_h
    extents = []
    for key, (x, title, sub, mono, role) in LANES.items():
        w = max(cv.tw(title, C.TICK, "bold"), cv.tw(sub, C.TICK, mono=mono)) + 7.0
        cv.node(x - w / 2.0, box_bot, w, box_h, title, [(sub, mono)], role=role, lw=0.8, leading=8.4, z=3)
        extents.append((x - w / 2.0, x + w / 2.0))
    for (a0, a1), (b0, b1) in zip(extents[:-1], extents[1:]):
        assert b0 - a1 >= 6.0, ("lifeline heads too close", round(b0 - a1, 1))
    assert extents[0][0] >= X_MARK + 5.0 and extents[-1][1] <= W - 2.0

    # ---------------------------------------------------------------- 1: setup
    y = box_bot - 11.5
    labels(cv, (X["episode"] + X["mujoco"]) / 2.0, y,
           ["`setup(rng(seed))`: props and ground truth in `SimRobot`"], span=(X["episode"], X["mujoco"]))
    message(cv, y, "episode", "mujoco")
    marker(cv, y + 3.5, 1)
    y1 = y

    # ---------------------------------------------------------------- 2: tools
    # One label over both replies: the server's list, filtered by Episode.tools().
    y = y1 - 19.5
    labels(cv, (X["agent"] + X["mcp"]) / 2.0, y,
           ["`tools()` = `list_tools()`",
            "\u2212 {`%s`} + `%s`: %d schemas" % ("`, `".join(sorted(HIDDEN, reverse=True)), FINISH, NTOOLS)],
           span=(X["agent"], X["mcp"]))
    message(cv, y, "mcp", "episode", REPLY)
    message(cv, y, "episode", "agent", REPLY)
    marker(cv, y + 7.5, 2)
    y2 = y

    # ---------------------------------------------------------------- 3: the loop
    loop_x0, loop_x1 = 18.0, X["mujoco"] + 52.0
    assert loop_x1 + 8.0 <= X["scorer"] - BAR_W
    loop_top = y2 - 7.0           # the frame itself is drawn once its bottom is known
    y = loop_top - 10.0 - 17.5
    think_lines = ["s = timed model API call, billed as robot time:",
                   "`step(1)` per %s ms tick, behaviour held" % TICK_MS]
    labels(cv, (X["agent"] + X["episode"]) / 2.0, y, ["`think(s)`"], span=(X["agent"], X["episode"]))
    labels(cv, (X["episode"] + X["link"]) / 2.0, y, think_lines, span=(X["episode"], X["link"]))
    message(cv, y, "agent", "episode")
    message(cv, y, "episode", "link", b_off=BAR_W / 2.0)
    bar(cv, "link", y + 1.6, y - 7.0, fc=C.PAPER, ec=C.SLATEDEEP, hatch="/////", hatchcolor=C.SLATE)
    y_think = y

    y = y_think - 12.5
    labels(cv, (X["agent"] + X["episode"]) / 2.0, y, ["`call(tool, args)`"], span=(X["agent"], X["episode"]))
    message(cv, y, "agent", "episode")
    # finish: a self-message on the Episode lifeline, leaving just below the incoming call
    sx, drop, y_s = X["episode"] + 13.0, 6.5, y - 1.8
    cv.arrow([(X["episode"], y_s), (sx, y_s), (sx, y_s - drop), (X["episode"] + 0.6, y_s - drop)], r=2.2, **CALL)
    fin_right, _ = note(cv, sx + 4.5, y_s - drop / 2.0 - 2.4,
                        ["`%s`: intercepted here, never sent to the server; the episode ends" % FINISH],
                        color=C.INK, limit=loop_x1 - 4.0)
    y_call = y

    # critical fragment: one robot tool call under SERVING
    crit_x0, crit_x1 = X["episode"] - 12.0, X["mujoco"] + 46.0
    crit_top = y_s - drop - 5.0
    y = crit_top - 10.0 - 10.5
    labels(cv, (X["episode"] + X["mcp"]) / 2.0, y, ["`call_tool`"], span=(X["episode"], X["mcp"]))
    labels(cv, (X["mcp"] + X["skills"]) / 2.0, y, ["skill"], span=(X["mcp"], X["skills"]))
    message(cv, y, "episode", "mcp", b_off=BAR_W / 2.0)
    message(cv, y, "mcp", "skills", a_off=BAR_W / 2.0, b_off=BAR_W / 2.0)
    y_c1 = y

    y = y_c1 - 12.5
    labels(cv, (X["skills"] + X["link"]) / 2.0, y, ["status poll"], span=(X["skills"], X["link"]))
    labels(cv, (X["link"] + X["mujoco"]) / 2.0, y, ["`step(n)`"], span=(X["link"], X["mujoco"]))
    message(cv, y, "skills", "link", a_off=BAR_W / 2.0)
    message(cv, y, "link", "mujoco")
    y_c2 = y
    poll_lines = ["n = %d ticks (%s s), clamped to the budget;" % (TPP, POLL_S),
                  "spent: only a motion skill is `Cancelled`"]
    _, poll_low = note(cv, X["skills"] + 6.0, y_c2 - 9.0, poll_lines, limit=crit_x1 - 3.0)

    y = poll_low - 10.0 + 2.5     # exit note one short paragraph below the poll note
    labels(cv, (X["agent"] + X["episode"]) / 2.0, y, ["tool result"], span=(X["agent"], X["episode"]))
    message(cv, y, "skills", "agent", REPLY, a_off=BAR_W / 2.0)
    note(cv, X["skills"] + 6.0, y - 2.5, ["on exit: `attach(CLOSED)`, `mcp.LOG` restored"],
         limit=crit_x1 - 3.0)
    y_c3 = y
    bar(cv, "mcp", y_c1 + 2.0, y_c3, role="server")
    bar(cv, "skills", y_c1 + 2.0, y_c3, role="skill")

    crit_bot = y_c3 - 8.0
    loop_bot = crit_bot - 4.5
    frame(cv, crit_x0, crit_top, crit_x1, crit_bot, "critical",
          "[`SERVING` lock] `attach(robot)`, `mcp.LOG` swapped")
    tab_bot, guard_right = frame(cv, loop_x0, loop_top, loop_x1, loop_bot, "loop", "[while not `episode.done`]")
    think_top_x0 = (X["episode"] + X["link"]) / 2.0 - text_width(cv, think_lines[0]) / 2.0
    assert guard_right + 4.0 <= think_top_x0 or y_think + LIFT + LEAD + ASC <= tab_bot - 1.0, \
        "loop guard meets the think label"
    marker(cv, loop_top - 5.0, 3)

    # ---------------------------------------------------------------- 4: stop reason, on loop exit
    y = loop_bot - 9.0
    stop_line = ("stop reason, first that holds: " + " \u203a ".join("`%s`" % s for s in STOP[:-1])
                 + " \u203a the model\u2019s own, e.g. `%s`" % STOP[-1])
    stop_right, _ = note(cv, loop_x0 + 2.0, y, [stop_line], color=C.INK, limit=X["link"] + 40.0)
    marker(cv, y + 2.0, 4)
    y_stop = y

    # ---------------------------------------------------------------- 5-7: settle, score, record
    y = y_stop - 14.0             # markers 4 and 5 keep a 3 pt gap
    settle_lbl = labels(cv, (X["link"] + X["scorer"]) / 2.0, y, ["`settle(%s s)`, once" % SETTLE_S],
                        span=(X["link"], X["scorer"]))
    # the stop line and the settle label sit on different rows (gap >= 3 pt between their text boxes)
    assert stop_right <= settle_lbl[0] or (y_stop - DESC) - settle_lbl[2] >= 3.0
    message(cv, y, "scorer", "link", a_off=BAR_W / 2.0, b_off=BAR_W / 2.0)
    bar(cv, "link", y + 1.6, y - 7.0, fc=C.NEUTRAL[1], ec=C.SLATE)
    marker(cv, y + 3.5, 5)
    y5 = y

    y = y5 - 19.0
    labels(cv, (X["mujoco"] + X["scorer"]) / 2.0, y, ["contacts, poses,", "velocities [GT]"],
           span=(X["mujoco"], X["scorer"] - BAR_W / 2.0 - 6.0))
    message(cv, y, "mujoco", "scorer", REPLY, b_off=BAR_W / 2.0)
    marker(cv, y + 7.5, 6)
    y6 = y

    y = y6 - 19.0
    labels(cv, (X["episode"] + X["scorer"]) / 2.0, y,
           ["`record(score)`: strict JSON; diverged \u2192 error, score 0",
            "errored episodes leave the success denominator"], span=(X["episode"], X["scorer"]))
    message(cv, y, "scorer", "episode", a_off=BAR_W / 2.0)
    marker(cv, y + 7.5, 7)
    y7 = y
    bar(cv, "scorer", y5 + 2.0, y7 - 2.0, role="neutral")

    # ---------------------------------------------------------------- robot-time strip (schematic)
    # Break every dashed lifeline cleanly around every rendered text extent (+2.2 pt pad)
    # so zero lifeline dashes ever enter or touch any label, note, or inter-line gap (D008).
    life_bot = y7 - 6.0
    # Defer lifeline drawing until after all text is placed, then clip against actual text boxes!
    bh = 8.0
    row_a = life_bot - 3.0 - ASC          # baseline of the 'stop' label and the arrow key
    yb = row_a - bh / 2.0 - 4.0           # bar centre
    yk = yb - bh / 2.0 - 6.5              # dimension lines
    row_c = yk - 2.5                      # baseline of the dimension labels

    title_w = max(cv.tw("robot time", C.TICK, "bold"), cv.tw("not to scale"))
    cv.text(loop_x0 + 2.0, yb - 2.5, "robot time", weight="bold")
    cv.text(loop_x0 + 2.0, row_c, "not to scale", color=C.SLATEDEEP)
    x_bar = loop_x0 + 2.0 + title_w + 5.0
    segs = [("tool calls", 56.0), ("think", 32.0), ("tool calls", 44.0), ("think", 32.0)]
    x = x_bar
    for s, w in segs:
        sw = cv.tw(s)
        if s == "think":
            # hatched like the held-behaviour bar above; the label sits in a cleared window
            cv.rect(x, yb - bh / 2.0, w, bh, fc=C.PAPER, ec="none", lw=0.0, r=0, z=3,
                    hatch="/////", hatchcolor=C.SLATE)
            cv.rect(x + w / 2.0 - sw / 2.0 - 2.0, yb - bh / 2.0 + 0.5, sw + 4.0, bh - 1.0, fc=C.PAPER,
                    ec="none", lw=0.0, r=0, z=3.5)
            cv.rect(x, yb - bh / 2.0, w, bh, fc="none", ec=C.SLATEDEEP, lw=0.5, r=0, z=4)
            assert sw + 4.0 + 2 * 5.0 <= w, ("think window leaves under 5 pt of hatch", w)
        else:
            cv.rect(x, yb - bh / 2.0, w, bh, fc=C.mix(C.GREEN, 0.12), ec=C.GREEN, lw=0.6, r=0, z=3)
            assert sw + 4.0 <= w, ("segment label too wide", s)
        cv.text(x + w / 2.0, yb - 2.5, s, ha="center", z=6)
        x += w
    x_stop = x
    settle_w = 50.0
    cv.rect(x_stop, yb - bh / 2.0, settle_w, bh, fc=C.NEUTRAL[1], ec=C.SLATE, lw=0.5, r=0, z=3)
    s = "settle %s s" % SETTLE_S
    assert cv.tw(s) + 4.0 <= settle_w
    cv.text(x_stop + settle_w / 2.0, yb - 2.5, s, ha="center", color=C.SLATEDEEP, z=6)
    cv.line([(x_stop, yb - bh / 2.0 - 2.0), (x_stop, yb + bh / 2.0 + 2.5)], color=C.INK, lw=1.2, z=5)
    cv.text(x_stop, row_a, "stop", weight="bold", ha="center", z=6)
    note_right, _ = note(cv, x_stop + settle_w + 6.0, yb - 2.5,
                         ["`episode_time` frozen at the stop; `count` never settles"], mask=False)
    assert note_right <= W - 3.0, ("strip note too wide", round(note_right - W + 3.0, 1))

    # dimension lines under the bar: billed | not billed, each label set into its line
    spans = [(x_bar, x_stop - 1.2, "billed to the budget, %s to %s robot-s" % (num(BUDGETS[0]), num(BUDGETS[-1]))),
             (x_stop + 1.2, x_stop + settle_w, "not billed")]
    for x0, x1, lbl in spans:
        w = cv.tw(lbl)
        xm = (x0 + x1) / 2.0
        stub = (x1 - x0 - w) / 2.0 - 2.5
        assert stub >= 5.0, ("dimension label too wide", lbl, round(stub, 1))
        for a, b in ((x0, xm - w / 2.0 - 2.5), (xm + w / 2.0 + 2.5, x1)):
            cv.line([(a, yk), (b, yk)], color=C.SLATEDEEP, lw=0.6, z=3)
        for xe in (x0, x1):
            cv.line([(xe, yk - 1.8), (xe, yk + 1.8)], color=C.SLATEDEEP, lw=0.6, z=3)
        cv.text(xm, row_c, lbl, ha="center", color=C.SLATEDEEP)

    # arrow key, right end of the 'stop' row
    kx = W - 3.0 - key_width(cv, ["call", "reply or read"])
    assert kx >= x_stop + cv.tw("stop", C.TICK, "bold") + 20.0
    kx = key_arrow(cv, kx, row_a, CALL, "call") + 8.0
    key_arrow(cv, kx, row_a, REPLY, "reply or read")
    h = cv.fit_height(row_c - DESC, margin=3.0)

    # Measure every rendered text box on the final fitted canvas and break every lifeline around it
    # with >= 2.2 pt clearance on all sides (so zero lifeline segments enter any label or inter-line gap).
    tboxes = C.text_boxes(cv.fig)
    # Also group multi-line text boxes that sit close vertically (<= 11 pt) on the same column block
    # so no stray 1-2 pt dash appears between stacked lines of a single label or note.
    y_off = cv.y0
    pad_x, pad_y = 2.4, 2.2
    # Convert text_boxes (page coords from bottom=0) into axes data coords (add y_off)
    dboxes = [(s, (b[0], b[1] + y_off, b[2], b[3] + y_off)) for s, b in tboxes]
    lifeline_segs = []
    for key in LANES:
        lx = X[key]
        # Find all text boxes whose horizontal extent comes within pad_x of lx
        cuts = []
        for s, (bx0, by0, bx1, by1) in dboxes:
            if bx0 - pad_x <= lx <= bx1 + pad_x and by1 <= box_bot + 1.0:
                cuts.append((by0 - pad_y, by1 + pad_y))
        # Merge cuts that are within 4.0 pt of each other (multi-line label inter-line gaps!)
        cuts.sort()
        merged = []
        for a, b in cuts:
            if merged and a <= merged[-1][1] + 4.0:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        for s0, s1 in _subtract_intervals(life_bot, box_bot, merged):
            cv.line([(lx, s0), (lx, s1)], color=C.SLATE, lw=0.5, ls=(0, (1.6, 1.8)), z=1)
            lifeline_segs.append((key, lx, s0, s1))

    # Strict geometric assertion: no visible lifeline segment lies within 2.0 pt of ANY body text extent
    # (header box labels sit inside the rounded header boxes above box_bot where lifelines originate).
    for key, lx, s0, s1 in lifeline_segs:
        for s, (bx0, by0, bx1, by1) in dboxes:
            if by0 >= box_bot:
                continue
            if (bx0 - 2.0) < lx < (bx1 + 2.0) and max(s0, by0 - 2.0) < min(s1, by1 + 2.0):
                raise AssertionError("lifeline %s (x=%.1f, y=%.1f..%.1f) within 2 pt of %r (%.1f..%.1f, %.1f..%.1f)"
                                     % (key, lx, s0, s1, s, bx0, bx1, by0, by1))

    C.save(cv.fig, STEM)
    write_provenance(h)
    print("wrote %s (%.2f x %.2f in)" % (STEM, W / 72.0, h / 72.0))


def write_provenance(h):
    ep = "kinebench/episode.py@" + A48[:8]
    rng = C.const("kb.episode.ranges")

    def lines(name):
        a, b = rng[name]
        return "%s:%d-%d" % (ep, a, b)

    C.write_provenance(STEM, {
        "figure": STEM,
        "tex": "sections/03_methodology.tex (figure*, \\tkwidegraphic)",
        "size_in": [6.5, round(h / 72.0, 2)],
        "tier": "T2 (repository-documented); schematic of kinebench/episode.py at 96587d73",
        "badges": [],
        "command": "python3 -B make_fig_kinebench_episode_lifecycle.py",
        "sources": [
            {"repo": "tk1 robot, branch tk1-sim-kinebench-ios", "commit": R21, "path": "kinebench/episode.py",
             "role": "lifecycle (identical structure across a48b3d02 and 96587d73)"},
            {"repo": "tk1 robot, branch tk1-sim-kinebench-ios", "commit": R21, "path": "kinebench/agents.py",
             "lines": "210-223, 342-345", "role": "loop guard `while not episode.done`; think billing"},
            {"repo": "tk1 robot, branch tk1-sim-kinebench-ios", "commit": R21, "path": "kinebench/__main__.py",
             "lines": "141-163", "role": "run_one: agent.run, task.score, episode.record, close"},
            {"repo": "tk1 robot, branch tk1-sim-kinebench-ios", "commit": R21, "path": "kinebench/tasks.py",
             "role": "settle calls in the scorers; count never settles; per-task budgets"},
        ],
        "printed_values": [
            {"text": "setup(rng(seed)): props and ground truth in SimRobot", "source": lines("__post_init__")},
            {"text": "tools() = list_tools() \u2212 {say, listen} + finish: %d schemas" % NTOOLS,
             "source": "%s (HIDDEN), %s (FINISH)" % (C.const_src("kb.episode.HIDDEN"), C.const_src("kb.episode.FINISH"))},
            {"text": "think(s); step(1) per %s ms tick, behaviour held" % TICK_MS,
             "source": "%s; 1000 / %s" % (lines("think"), HZ_S)},
            {"text": "n = %d ticks (%s s), clamped to the budget" % (TPP, POLL_S),
             "source": "%s; %s" % (C.const_src("kb.episode.ticks_per_poll"), lines("_BudgetSteppingLink"))},
            {"text": "settle(%s s), once; count never settles" % SETTLE_S, "source": C.const_src("kb.tasks.SETTLE")},
        ],
        "simplifications": [
            "All dashed lifelines are broken around every rendered text box with >= 2.0 pt clearance.",
            "The robot-time strip is schematic: segment lengths carry no data.",
        ],
        "discrepancies_with_tex": [],
    })


if __name__ == "__main__":
    main()
