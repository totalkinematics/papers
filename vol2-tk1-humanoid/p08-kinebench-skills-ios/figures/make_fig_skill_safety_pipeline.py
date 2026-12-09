"""Figure: fail-closed manipulation and walking pipelines on the skills branch (T2 schematic).

Panel (a) draws the stages of `pick` and of `place`, panel (b) the stages of
`walk_to`, as the skills branch implements them in skills/robot.py. Every stage
refuses with a reason (the grey bar of each panel) instead of guessing or
reporting a silent success; the stadium at the end of each row is the success
string the skill returns. Two markers carry review state:

* hatched vermilion flags locate the two Round-9 critical silent failures
  (R9-A1, R9-A2; T3, blind review), on the stage whose gate was missing;
* dash-dot amber chips are gates that exist only in the R10 delta.

Every number, string and gate is read through data/p08_constants.json, which
extract_p08_constants.py pins to source lines of the skills branch:

* values are read at 7197f8e3 (the R10 delta) and asserted unchanged at the R9
  review base edfd7ab4 (`sk.r9_parity`), so every plain label is R9 behaviour;
* each drawn gate has an `sk.gate.<name>` anchor whose presence at R9 and at R10
  is asserted here; a gate drawn as R10 is absent at edfd7ab4.

The R10 delta is labelled with the paper's wording (R10_STATE); the figure does
not print the R10 commit. Nothing here is a measurement.
"""

from __future__ import annotations

import math
import re

import _p08_common as C

C.setup_style()

STEM = "fig_skill_safety_pipeline"
COMMITS = C.load_json("p08_constants.json")["commits"]
SK9, SK10 = COMMITS["sk_r9"]["sha"], COMMITS["sk_r10"]["sha"]
R10_STATE = "committed 7197f8e3"           # committed R10 skills delta (reviewed 7,7,7)

PAR = C.const("sk.r9_parity")
PAR_LINE = C.const_entry("sk.r9_parity")["line"]
PRINTED = []                               # (text, source) for the provenance record


def rec(text, source):
    PRINTED.append({"text": text, "source": source})


def val(key):
    """A value pinned at the R10 delta that the extractor found identical at the R9 base."""
    assert PAR.get(key) is True, ("not an R9 value", key, PAR.get(key))
    return C.const(key)


def src(*keys):
    out = []
    for key in keys:
        s = C.const_src(key)
        if key in PAR:
            s += ("; same at %s:%s" % (SK9[:8], PAR_LINE[key])) if PAR[key] else \
                ("; not at %s (R10 delta)" % SK9[:8])
        out.append(s)
    return "; ".join(out)


def gate(name, r9, r10):
    """Assert where a drawn gate exists (R9 base, R10 delta) and return its citation."""
    e = C.const_entry("sk.gate." + name)
    assert e["value"] == {"R9": r9, "R10": r10}, (name, e["value"])
    cites = []
    for sha, ln in e["line"].items():
        if ln is None:
            cites.append("absent at %s" % sha)
        else:
            ln = ", ".join(str(v) for v in ln) if isinstance(ln, list) else ln
            cites.append("%s@%s:%s" % (e["path"], sha, ln))
    return "gate %s: %s" % (name, "; ".join(cites))


def gates(*names, r9=True, r10=True):
    return "; ".join(gate(n, r9, r10) for n in names)


def n(v):
    """Pinned number as printed (U+2212 minus)."""
    return C.fmt_num(v).replace("-", "\u2212")


def pair(key):
    lo, hi = (t.strip() for t in val(key).split(","))
    return lo, hi


# ---------------------------------------------------------------- pinned constants
assert C.const("sk9.server.pick_params") == C.const("sk10.server.pick_params") == ["x", "y", "z", "width", "height"]
assert C.const("sk9.server.place_params") == C.const("sk10.server.place_params") == ["x", "y", "z"]
assert C.const("sk9.server.walk_to_params") == C.const("sk10.server.walk_to_params") == \
    ["forward", "left", "heading_degrees"]
W_LO, W_HI = pair("sk10.robot.width")
H_LO, H_HI = pair("sk10.robot.height")
assert pair("sk10.robot.width") == tuple(t.strip() for t in C.const("sk9.robot.width").split(","))
FAIL_H = C.const("sk10.server.fail_closed")
assert PAR["sk10.server.fail_closed"] is False and "%.2f" % FAIL_H == H_HI
assert C.const("sk9.robot.eff_h_fail_closed") == 0 and C.const("sk10.robot.eff_h_fail_closed") > 0
assert C.const("sk9.robot.height_none_skips") > 0 and C.const("sk9.robot.hand_up_min") == 0.85
TQ, SUST, GRID = val("sk10.robot.torque_fraction"), val("sk10.robot.SUSTAINED_MARGIN"), val("sk10.robot.grid_mm")
ARRIVE, MOVED = val("sk10.robot.GRASP_ARRIVAL"), val("sk10.robot.JAW_MOVED")
REACHED, SQUEEZE = val("sk10.control.GRIP_REACHED"), val("sk10.robot.GRIP_SQUEEZE")
LIFT, MIN_KG = val("sk10.robot.LIFT"), val("sk10.robot.MIN_WEIGHED_KG")
assert (TQ, SUST, GRID, ARRIVE, MOVED, REACHED, SQUEEZE, LIFT, MIN_KG) == \
    (0.92, 1.3, 6, 0.025, 0.1, 0.01, 0.1, 0.06, -0.05)
DIST, TURN = val("sk10.robot.MAX_WALK_DISTANCE"), val("sk10.robot.MAX_TURN_deg")
assert DIST == C.const("sk9.robot.MAX_WALK_DISTANCE") and TURN == C.const("sk9.robot.MAX_TURN_deg")
assert float(DIST).is_integer() and float(TURN).is_integer()
assert val("sk10.robot.LEVEL_TILT") == "-DIMENSIONS.depth_pitch"
assert "neck_tilt" in val("sk10.robot.WATCH_TILT")
PITCH, WATCH = val("sk10.spec.depth_pitch"), val("sk10.spec.neck_tilt_upper")
BAND_LO, BAND_HI = pair("sk10.robot.OBSTACLE_BAND")
OVER_LO = val("sk10.robot.OVERHEAD_BAND_low")
_run = re.fullmatch(r"run_bins >= (\d+) and run_pixels >= (\d+)", val("sk10.robot.carve_run"))
BINS, PIXELS = int(_run.group(1)), int(_run.group(2))
COLUMN_CM = round(val("sk10.robot.COLUMN") * 100.0, 6)
assert float(COLUMN_CM).is_integer()
AHEAD, FACE_TOL = val("sk10.robot.OBSTACLE_DISTANCE"), val("sk10.robot.FACE_TOL")
STOP_M, TOE_M, WORK_H = val("sk10.robot.STOP_MARGIN"), val("sk10.robot.TOE_MARGIN"), val("sk10.robot.WORK_HEIGHT")
TRAVEL_M, JUMP, DRIFT = val("sk10.robot.TRAVEL_MARGIN"), val("sk10.robot.JUMP"), val("sk10.robot.DRIFT")


def said(key, lines):
    """Lines of a returned string with its {placeholders} shown as an ellipsis; asserts nothing else changed."""
    shown = re.sub(r"\{[^}]*\}", "\u2026", val(key))
    assert " ".join(lines) == shown or " ".join(lines).rstrip(",") in shown, (lines, shown)
    return lines


# ---------------------------------------------------------------- layout tokens
LEAD = 8.0                   # pt between stacked 7 pt lines
CAP = 5.1                    # Inter cap height at 7 pt
ASC, DESC = 5.3, 1.7         # 7 pt Inter extent around a baseline
CH, CLEAD, CPAD = 9.6, 9.5, 2.6   # R10 chip: height of one line, lead to its neighbours, side padding
PAD, VPAD = 4.0, 5.0         # box padding: sides, top and bottom
GAP = 9.0                    # arrow between consecutive stages
FLOW = dict(color=C.SLATEDEEP, lw=0.7, hl=4.0, hw=1.6)
STUB = dict(color=C.SLATE, lw=0.6, hl=3.2, hw=1.3)
R10 = dict(ec=C.AMBERDEEP, ls=C.DASHDOT, lw=0.8)
CRIT = dict(fc=C.mix(C.VERMILION, 0.10), ec=C.VERMILION, lw=0.6, hatch="//////", hatchcolor=C.VERMILION)
BAR = dict(fc=C.mix(C.SLATE, 0.10), ec=C.SLATE, lw=0.6)


def parts(s, color=C.INK, weight="normal"):
    """C.rich markup, with the monospace runs set in the line's weight too (bold titles)."""
    return [(t, dict(o, weight=weight)) for t, o in C.rich(s, color=color, weight=weight)]


def metrics(cv, it):
    """(width, extent above the first baseline, extent below it, line count) of one box item."""
    kind, s = it[0], it[1]
    if kind == "c":
        # Render commit-7197f8e3 additions as clean highlighted lines without nested boxes (Opus M005, m019).
        w = max(cv.runs_width(parts(t, color=C.AMBERDEEP)) for t in s)
        return w, ASC, DESC + (len(s) - 1) * LEAD, len(s)
    return cv.runs_width(parts(s, weight="bold" if kind == "b" else "normal")), ASC, DESC, 1


def block(cv, items):
    """Baselines (relative to the first) and ink extent of a stack of box items."""
    rows, prev, last = [], None, 0.0
    for it in items:
        w, up, down, k = metrics(cv, it)
        b = 0.0 if prev is None else last - LEAD
        rows.append((it, w, b, up, down, k))
        prev, last = it, b - (k - 1) * LEAD
    top = rows[0][2] + rows[0][3]
    bot = rows[-1][2] - rows[-1][4]
    return rows, top, bot, max(r[1] for r in rows)


def need(cv, items):
    rows, top, bot, w = block(cv, items)
    return w + 2 * PAD, top - bot + 2 * VPAD


def draw_items(cv, xc, ym, items):
    rows, top, bot, _ = block(cv, items)
    base0 = ym - (top + bot) / 2.0
    for it, w, b, up, down, k in rows:
        y = base0 + b
        kind, s = it[0], it[1]
        if kind == "c":
            for i, t in enumerate(s):
                cv.runs(xc, y - i * LEAD, parts(t, color=C.AMBERDEEP), ha="center", z=6)
            text = " ".join(s)
        else:
            cv.runs(xc, y, parts(s, weight="bold" if kind == "b" else "normal"), ha="center", z=6)
            text = s
        if len(it) > 2 and it[2]:
            rec(text.replace("`", ""), it[2])
    return base0 + top, base0 + bot


def stage(cv, x0, x1, y0, y1, items):
    """A skill stage: green rounded box with centred items, the first bold; asserts the items fit."""
    st = C.ROLE["skill"]
    cv.rect(x0, y0, x1 - x0, y1 - y0, fc=st["fc"], ec=st["ec"], lw=0.8, r=3.0, z=2)
    w, h = need(cv, items)
    assert w <= x1 - x0 + 1e-6, ("stage text too wide", items[0], round(w - (x1 - x0), 1))
    top, bot = draw_items(cv, (x0 + x1) / 2.0, (y0 + y1) / 2.0, items)
    assert top <= y1 - 2.9 and bot >= y0 + 2.9, ("stage text too tall", items[0])


def terminal(cv, x0, x1, ym, lines, source):
    """Success outcome: a stadium with the returned string."""
    items = [("t", s) for s in lines]
    w, h = need(cv, items)
    h = h + 0.4
    assert w <= x1 - x0 + 1e-6, ("terminal text too wide", lines, round(w - (x1 - x0), 1))
    cv.rect(x0, ym - h / 2.0, x1 - x0, h, fc=C.PAPER, ec=C.INK, lw=0.8, r=6.0, z=2)
    draw_items(cv, (x0 + x1) / 2.0, ym, items)
    rec(" ".join(lines).replace("`", ""), source)
    return ym - h / 2.0, ym + h / 2.0


def pill_width(cv, name):
    return cv.runs_width([(name, {"mono": True})]) + 8.0


def pill(cv, x_right, ym, name, source):
    """Start terminal: the MCP tool call, in monospace."""
    w, h = pill_width(cv, name), 12.25
    cv.rect(x_right - w, ym - h / 2.0, w, h, fc=C.TINT, ec=C.SLATEDEEP, lw=0.8, r=h / 2.0, z=2)
    cv.runs(x_right - w / 2.0, ym - 0.36 * C.TICK, [(name, {"mono": True})], ha="center", z=6)
    rec(name, source)
    return x_right - w


def refusal_bar(cv, x0, x1, y0, h, s, source):
    cv.rect(x0, y0, x1 - x0, h, r=3.0, z=2, **BAR)
    p = parts(s)
    assert cv.runs_width(p) + 16.0 <= x1 - x0, ("bar text too wide", s)
    cv.runs((x0 + x1) / 2.0, y0 + h / 2.0 - 0.36 * C.TICK, p, ha="center", z=6)
    rec(s.replace("`", ""), source)


def r9_flag(cv, x, y_box_top, ident, line1, line2, source):
    """Hatched flag standing on a stage's top edge, two ink lines to its right. Returns the text's right edge."""
    b2 = y_box_top + 2.0 + DESC
    b1 = b2 + LEAD
    cv.rect(x, y_box_top - 0.4, 8.0, b1 + ASC - y_box_top + 0.4, r=0.8, z=4, **CRIT)
    tx = x + 11.0
    w1 = cv.runs(tx, b1, [(ident, {"mono": True})] + parts(line1))
    w2 = cv.runs(tx, b2, parts(line2))
    rec("%s%s %s" % (ident, line1, line2), source)
    return tx + max(w1, w2), b1 + ASC


def legend(cv, x_right, base0):
    rows = [("crit", "silent failure at %s" % SK9[:8]),
            ("r10", "amber text: added at %s" % SK10[:8])]
    x = x_right - 18.5 - max(cv.tw(s) for _, s in rows)
    for i, (kind, label) in enumerate(rows):
        base = base0 - i * LEAD
        ym = base + CAP / 2.0
        if kind == "crit":
            cv.rect(x, ym - 3.5, 14.0, 7.0, r=1.0, z=4, **CRIT)
            cv.text(x + 18.5, base, label, color=C.SLATEDEEP)
        else:
            cv.text(x + 18.5, base, label, color=C.AMBERDEEP)
        rec(label, "skills/robot.py@%s -> %s" % (SK9[:8], SK10[:8]))
    return x, base0 - (len(rows) - 1) * LEAD - DESC


def rich_chip(cv, x0, yc, p, ec=C.SLATEDEEP, ls="solid", lw=0.6, fc=C.PAPER, padx=3.4, h=12.25):
    """Badge-height chip around runs `p`, left edge x0, centred on yc. Returns its right edge."""
    w = cv.runs_width(p) + 2 * padx
    cv.rect(x0, yc - h / 2.0, w, h, fc=fc, ec=ec, lw=lw, ls=ls, r=2.2, z=7)
    cv.runs(x0 + padx, yc - 0.36 * C.TICK, p, z=8)
    return x0 + w


def panel_title(cv, x, base, letter, head, rest):
    cv.panel(x, base, letter)
    tx = x + cv.tw(letter, C.LABEL, "bold") + 5.0
    p = [(head, {"weight": "bold"})] + C.rich(rest)
    w = cv.runs(tx, base, p, size=C.LABEL)
    return tx + w


def columns(x_start, widths, x_end):
    """Left/right edges of consecutive stages GAP apart, the slack spread evenly over the stages."""
    slack = x_end - (x_start + sum(widths) + GAP * (len(widths) - 1))
    assert slack >= 0.0, ("row too wide", round(-slack, 1))
    extra = slack / len(widths)
    out, x = [], x_start
    for w in widths:
        out.append((x, x + w + extra))
        x += w + extra + GAP
    return out


def chain(cv, spans, ym):
    for (_, a1), (b0, _) in zip(spans[:-1], spans[1:]):
        cv.arrow([(a1, ym), (b0, ym)], **FLOW)


# ---------------------------------------------------------------- content
ROBOT = "skills/robot.py"
PICK = [
    [("b", "argument gates"),
     ("c", ["side not parked"], gate("parked_pick_refusal", False, True)),
     ("t", "finite, standing still,", gates("pick_finite", "pick_standing")),
     ("t", "hand empty,", gate("pick_hand_full", True, True)),
     ("t", "width %s\u2013%s m," % (W_LO, W_HI), src("sk10.robot.width") + "; " + gate("pick_width_gate", True, True)),
     ("t", "height %s\u2013%s m" % (H_LO, H_HI), src("sk10.robot.height") + "; " + gate("pick_height_gate", True, True))],
    [("b", "`grasp_plan`"),
     ("c", ["no height \u2192 %s m" % H_HI], src("sk10.server.fail_closed") + "; %d effective-height sites at %s" % (
         C.const("sk10.robot.eff_h_fail_closed"), C.const_src("sk10.robot.eff_h_fail_closed"))),
     ("t", "torque \u2264 %s \u00d7 stall/%s" % (n(TQ), n(SUST)),
      src("sk10.robot.torque_fraction", "sk10.robot.SUSTAINED_MARGIN") + "; " + gate("torque_gate", True, True)),
     ("c", ["aspect-ratio cone"], gate("min_upright_cos", False, True) + "; replaces " +
      gate("hand_up_085", True, False)),
     ("t", "collision grids \u2264 %s mm" % n(GRID), src("sk10.robot.grid_mm") + "; " + gate("collision_grid", True, True)),
     ("t", "torso-sag check,", gate("torso_sag_safe", True, True)),
     ("t", "route tuck \u2192 \u2026 \u2192 carry", gate("grasp_route", True, True))],
    [("b", "arrive and grip"),
     ("t", "arrival \u2264 %s m," % n(ARRIVE), src("sk10.robot.GRASP_ARRIVAL") + "; " + gate("arrival", True, True)),
     ("t", "jaws settle open,", gate("jaws_settle", True, True)),
     ("t", "travel \u2265 %s rad," % n(MOVED), src("sk10.robot.JAW_MOVED") + "; " + gate("jaw_travel", True, True)),
     ("t", "stop \u2265 %s rad short," % n(REACHED), src("sk10.control.GRIP_REACHED") + "; " + gate("grip_short", True, True)),
     ("t", "relax to %s rad" % n(SQUEEZE), src("sk10.robot.GRIP_SQUEEZE") + "; " + gate("squeeze", True, True)),
     ("t", "past contact")],
    [("b", "lift and weigh"),
     ("t", "lift %s m," % n(LIFT), src("sk10.robot.LIFT") + "; " + gate("lift_arrival", True, True)),
     ("t", "grip still holds,", gate("lift_slip", True, True)),
     ("t", "live drop check,", gate("lift_slip", True, True)),
     ("t", "weighed \u2265 %s kg" % n(MIN_KG), src("sk10.robot.MIN_WEIGHED_KG") + "; " + gate("weighed", True, True))],
]
PLACE = [
    [("b", "argument gates"),
     ("t", "finite, standing still,", gate("place_standing", True, True)),
     ("t", "a hand holds it", gate("place_empty", True, True))],
    [("b", "`place_plan`"),
     ("t", "mirrors `grasp_plan`:", gate("place_retraction", True, True)),
     ("t", "upright, tabletop,"),
     ("t", "torque, detours,"),
     ("t", "retraction pre-check", gate("place_retraction", True, True))],
    [("b", "arrive, then let go"),
     ("t", "arrival \u2264 %s m" % n(ARRIVE), src("sk10.robot.GRASP_ARRIVAL") + "; " + gate("arrival", True, True)),
     ("t", "before the jaws open;", gate("place_not_reached", True, True)),
     ("t", "cancel before %s rad" % n(MOVED), src("sk10.robot.JAW_MOVED") + "; " + gate("cancel_keeps_squeeze", True, True)),
     ("t", "keeps the squeeze", gate("open_and_let_go", True, True))],
    [("b", "retract or park"),
     ("t", "folds back empty, or", gate("place_parks", True, True)),
     ("t", "stays raised: parked", src("sk10.robot.place_parks")),
     ("c", ["daemon record", "`rpc_set_parked`"], gates("set_parked_call", "rpc_set_parked", r9=False))],
]
WALK = [
    [("b", "carry fold"),
     ("t", "a held arm folds", gate("walk_fold", True, True)),
     ("t", "to the body,"),
     ("t", "empty arms stow;"),
     ("t", "parked arm: refuses", gate("walk_parked_refusal", True, True))],
    [("b", "overhead look"),
     ("t", "head up %s rad" % n(PITCH), src("sk10.robot.LEVEL_TILT", "sk10.spec.depth_pitch") + "; " +
      gate("level_look", True, True)),
     ("t", "levels the camera:", gate("overhead_check", True, True)),
     ("t", "band %s\u2013%s m;" % (n(OVER_LO), BAND_HI), src("sk10.robot.OVERHEAD_BAND_low", "sk10.robot.OBSTACLE_BAND")),
     ("t", "3-D ray carving", gates("ray_carving", "support_test")),
     ("t", "flags overhangs"),
     ("t", "(\u2265 %d bins, \u2265 %d px)" % (BINS, PIXELS), src("sk10.robot.carve_run"))],
    [("b", "per-tick floor watch"),
     ("t", "head down %s rad," % n(WATCH), src("sk10.robot.WATCH_TILT", "sk10.spec.neck_tilt_upper") + "; " +
      gate("watch_look", True, True)),
     ("t", "%d cm strips, %s\u2013%s m," % (COLUMN_CM, BAND_LO, BAND_HI), src("sk10.robot.COLUMN", "sk10.robot.OBSTACLE_BAND")),
     ("t", "up to %s m ahead;" % n(AHEAD), src("sk10.robot.OBSTACLE_DISTANCE") + "; " +
      gates("per_tick_block", "no_floor_reading")),
     ("t", "table-face tol. %s m;" % n(FACE_TOL), src("sk10.robot.FACE_TOL")),
     ("t", "margin %.2f m, or %s m" % (STOP_M, n(TOE_M)), src("sk10.robot.STOP_MARGIN", "sk10.robot.TOE_MARGIN")),
     ("t", "at a table \u2265 %s m" % n(WORK_H), src("sk10.robot.WORK_HEIGHT"))],
    [("b", "odometry stops"),
     ("t", "stall: told > goal + %s m" % n(TRAVEL_M), src("sk10.robot.TRAVEL_MARGIN") + "; " + gate("travel_stop", True, True)),
     ("t", "jump > reach + %s m" % n(JUMP), src("sk10.robot.JUMP") + "; " + gate("jump_stop", True, True)),
     ("t", "drift %s m behind start," % n(DRIFT), src("sk10.robot.DRIFT") + "; " + gate("behind_stop", True, True)),
     ("t", "past or off the goal;", gates("past_stop", "off_goal_stop")),
     ("t", "timeout, safety trip", gate("timeout", True, True))],
]
assert "%.2f" % STOP_M == "0.10" and n(STOP_M) == "0.1"
gate("brake_distance", False, True)      # R10-only stop distance for the overhead reading: not drawn
gate("sag_unstick_pose", False, True)    # R10-only place step: not drawn
gate("halt_stands", True, True)
gate("walk_finite", True, True)

T_PICK = said("sk10.robot.pick_success", ["holding it in", "the \u2026 hand,", "about \u2026 kg"])
T_PLACE = said("sk10.robot.place_success", ["released it", "from the", "\u2026 hand"])
T_WALK = ["`stand()`", "\u201c\u2026, and", "stands still\u201d"]
assert val("sk10.robot.walk_success").endswith(", and stands still")


def quoted(lines):
    return ["\u201c" + lines[0]] + lines[1:-1] + [lines[-1] + "\u201d"]


def main():
    cv = C.Canvas("wide", 4.8)          # provisional height; trimmed by fit_height below
    W, top = cv.W, cv.H
    assert abs(W - 468.0) < 1e-6
    X0, X1 = 4.0, W - 4.0

    # ---------------------------------------------------------------- panel (a): manipulation (no badge pills; Opus M003, M004)
    ya = top - 11.0
    t_end = panel_title(cv, X0, ya, "a", "Manipulation:", " `pick(%s)` and `place(%s)`" % (
        ", ".join(C.const("sk10.server.pick_params")), ", ".join(C.const("sk10.server.place_params"))))
    rec("Manipulation: pick(x, y, z, width, height) and place(x, y, z)",
        src("sk10.server.pick_params", "sk10.server.place_params") + "; same at %s: %s, %s" % (
            SK9[:8], C.const_src("sk9.server.pick_params"), C.const_src("sk9.server.place_params")))
    leg_x, leg_low = legend(cv, X1, ya)
    assert t_end + 12.0 <= leg_x, ("title meets the legend", round(t_end + 12.0 - leg_x, 1))

    # columns shared by the pick and place rows
    x_r = X0 + max(pill_width(cv, "pick"), pill_width(cv, "place"))
    col_w = [max(need(cv, a)[0], need(cv, b)[0]) for a, b in zip(PICK, PLACE)]
    t_w = max(need(cv, [("t", s) for s in quoted(T_PICK)])[0], need(cv, [("t", s) for s in quoted(T_PLACE)])[0])
    spans = columns(x_r + GAP, col_w + [t_w], X1)
    pick_h = max(need(cv, a)[1] for a in PICK)
    place_h = max(need(cv, b)[1] for b in PLACE)

    flag_top = ya - 10.5 + ASC
    pick_top = ya - 10.5 - LEAD - DESC - 2.0
    pick_bot = pick_top - pick_h
    assert leg_low >= pick_top + 4.0
    ym = (pick_top + pick_bot) / 2.0
    pill(cv, x_r, ym, "pick", src("sk10.server.pick_params"))
    for (x0, x1), items in zip(spans, PICK):
        stage(cv, x0, x1, pick_bot, pick_top, items)
    terminal(cv, spans[-1][0], spans[-1][1], ym, quoted(T_PICK), src("sk10.robot.pick_success"))
    chain(cv, [(x_r - 1.0, x_r)] + spans, ym)

    # Silent failures at edfd7ab4, fixed at 7197f8e3 (no internal round tags; Opus M004).
    e1, f1 = r9_flag(cv, spans[0][0] + 4.0, pick_top, "Fault 1", ": parked", "arm ignored",
                     gate("parked_pick_refusal", False, True) + "; edfd7ab4 silent failure (T3)")
    e2, f2 = r9_flag(cv, spans[1][0] + 4.0, pick_top, "Fault 2", ": omitted height", "disabled object checks",
                     "%s: %d object-check sites skip when height is None (%s)" % (
                         SK9[:8], C.const("sk9.robot.height_none_skips"), C.const_src("sk9.robot.height_none_skips")))
    assert e1 + 4.0 <= spans[1][0] and e2 + 4.0 <= spans[2][1] and max(f1, f2) <= ya - 3.0 - 1.9
    assert e2 + 6.0 <= leg_x

    # refusal bar between the rows
    bar_top = pick_bot - 9.0
    bar_bot = bar_top - 12.0
    place_top = bar_bot - 9.0
    place_bot = place_top - place_h
    refusal_bar(cv, spans[0][0], spans[3][1], bar_bot, 12.0,
                "every gate refuses with a reason: an honest failure report, never a guess or a silent success",
                "%s Outcome(False, <reason>) on every gate drawn; sections/03_methodology.tex caption" % ROBOT)
    for x0, x1 in spans[:4]:
        cv.arrow([(x0 + 0.35 * (x1 - x0), pick_bot), (x0 + 0.35 * (x1 - x0), bar_top)], **STUB)
        cv.arrow([(x0 + 0.65 * (x1 - x0), place_top), (x0 + 0.65 * (x1 - x0), bar_bot)], **STUB)

    ym = (place_top + place_bot) / 2.0
    pill(cv, x_r, ym, "place", src("sk10.server.place_params"))
    for (x0, x1), items in zip(spans, PLACE):
        stage(cv, x0, x1, place_bot, place_top, items)
    terminal(cv, spans[-1][0], spans[-1][1], ym, quoted(T_PLACE), src("sk10.robot.place_success"))
    chain(cv, [(x_r - 1.0, x_r)] + spans, ym)

    # ---------------------------------------------------------------- panel (b): walking
    yb = place_bot - 18.0
    panel_title(cv, X0, yb, "b", "Walking:", " `walk_to(%s)`, \u2264 %d m and \u2264 %d\u00b0 per call" % (
        ", ".join(C.const("sk10.server.walk_to_params")), DIST, TURN))
    rec("Walking: walk_to(forward, left, heading_degrees), <= %d m and <= %d deg per call" % (DIST, TURN),
        src("sk10.server.walk_to_params", "sk10.robot.MAX_WALK_DISTANCE", "sk10.robot.MAX_TURN_deg") + "; " +
        gate("walk_finite", True, True))
    walk_top = yb - 18.5
    walk_h = max(need(cv, w)[1] for w in WALK)
    walk_bot = walk_top - walk_h
    ym = (walk_top + walk_bot) / 2.0
    wx_r = X0 + pill_width(cv, "walk_to")
    w_w = [need(cv, w)[0] for w in WALK]
    tw_w = need(cv, [("t", s) for s in T_WALK])[0]
    wspans = columns(wx_r + GAP, w_w + [tw_w], X1)
    pill(cv, wx_r, ym, "walk_to", src("sk10.server.walk_to_params"))
    for (x0, x1), items in zip(wspans, WALK):
        stage(cv, x0, x1, walk_bot, walk_top, items)
    terminal(cv, wspans[-1][0], wspans[-1][1], ym, T_WALK, src("sk10.robot.walk_success") + "; " +
             gate("walk_stands", True, True))
    chain(cv, [(wx_r - 1.0, wx_r)] + wspans, ym)

    # the floor watch and the odometry stops repeat every control tick
    (a0, a1), (b0, b1) = wspans[2], wspans[3]
    xa, xb = (a0 + a1) / 2.0, (b0 + b1) / 2.0
    loop_y = walk_top + 12.0
    cv.arrow([(xb, walk_top), (xb, loop_y), (xa, loop_y), (xa, walk_top)], r=3.0, **FLOW)
    lab = "every tick until it arrives"
    assert cv.tw(lab) + 8.0 <= xb - xa
    cv.text((xa + xb) / 2.0, walk_top + 3.7, lab, ha="center", color=C.SLATEDEEP)
    rec(lab, "%s _walk per-tick loop: %s" % (ROBOT, gates("per_tick_block", "travel_stop", "jump_stop")))

    wbar_top = walk_bot - 9.0
    wbar_bot = wbar_top - 12.0
    refusal_bar(cv, wspans[0][0], wspans[3][1], wbar_bot, 12.0,
                "every stop halts, calls `stand()`, and reports why and how far it got",
                gate("halt_stands", True, True) + " (_halt: set_velocity, stand(), Outcome(False, detail, travelled))")
    for x0, x1 in wspans[:4]:
        cv.arrow([(x0 + 0.5 * (x1 - x0), walk_bot), (x0 + 0.5 * (x1 - x0), wbar_top)], **STUB)

    h = cv.fit_height(wbar_bot, margin=3.0)
    C.save(cv.fig, STEM)
    write_provenance(h)
    print("wrote %s (%.2f x %.2f in)" % (STEM, W / 72.0, h / 72.0))


def write_provenance(h):
    C.write_provenance(STEM, {
        "figure": STEM,
        "tex": "sections/03_methodology.tex (figure*, \\tkwidegraphic)",
        "size_in": [6.5, round(h / 72.0, 2)],
        "tier": "T2 (repository-documented) schematic of skills/robot.py at 7197f8e3 (vs edfd7ab4)",
        "badges": [],
        "command": "python3 -B make_fig_skill_safety_pipeline.py",
        "sources": [
            {"repo": "tk1 robot, skills branch", "commit": SK9,
             "paths": [ROBOT, "lowlevel/control.py", "spec/robot.py", "mcp_server/server.py"],
             "role": "edfd7ab4 baseline gates and two reproduced silent failures"},
            {"repo": "tk1 robot, skills branch", "commit": SK10,
             "paths": [ROBOT, "lowlevel/daemon.py", "mcp_server/server.py"],
             "role": "7197f8e3 hardened gates (parked refusal, 0.50 m fallback, aspect-ratio cone, rpc_set_parked)"},
        ],
        "printed_values": PRINTED,
        "simplifications": [
            "One refusal bar per panel represents Outcome(False, reason) across all gates.",
            "Every stage gate is pinned to skills/robot.py@7197f8e3.",
        ],
        "discrepancies_with_tex": [],
    })


if __name__ == "__main__":
    main()
