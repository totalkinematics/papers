"""Figure: ground-truth scoring decision flow of kinebench/tasks.py (T2).

A schematic of code, not of data: every check, threshold and score below is read
from the scorers in kinebench/tasks.py at commit a48b3d02 (the R20-closed tree the
paper evaluates). The dash-dot callout is the count parser of commit 96587d73
(Round 21, review pending); that commit changes nothing else in the scorers.

Order of checks, as the code runs them:

* every physical scorer: episode.settle(SETTLE = 1.0 s), then _finite_state
  (non-finite clock, pose, joint or prop state, or a diverged simulation: 0);
  walk-to-ball and walk-and-pick then test a fall (tilt > 40 deg, or base height
  or base z < STAND_MIN_HEIGHT = 0.28 m: 0).
* count never settles: the finite guard, then the answer text alone.
* grasp (_pick_named_score_settled; nearest-hand shares it, walk-and-pick calls
  it): not lifted 3 cm above rest: 0; contact with anything but the robot, or no
  robot contact: 0; a distractor moved > 0.05 m or not upright: 0.5; safety not
  running: 0.5; walk-and-pick adds behaviour != stand: 0.5 and base speed >=
  STILL = 0.02 m/s: 0.5.
* place-on-pad (_place_score): on the pad (|dx|, |dy| < Pad.half = 0.035 m,
  |dz| < 0.01 m, speed < 0.02 m/s, upright) and still touched by the robot: 0.5;
  on the pad with safety not running: 0.5; off the pad but lifted in hand: 0.5,
  else 0. sort-two (_sort_score): k/2 for k blocks _placed (on their own pad and
  released); both placed with safety not running: 0.5.
* walk-to-ball (_walk_score): closeness c = clip(1 - (gap - 0.56)/1.2, 0, 1);
  ball moved > BALL_MOVED = 0.05 m: c/2; gap >= 0.5 + BALL_RADIUS (0.06) m: c;
  behaviour != stand, safety not running, or base speed >= 0.02 m/s: 0.5.
* upright is R33 > cos 15 deg, so "tilted >= 15 deg" is its negation.
"""

from __future__ import annotations

import re

import _p08_common as C

C.setup_style()

STEM = "fig_kinebench_scoring_decision_flow"

# ---- every printed threshold is formatted from the constants pinned by extract_p08_constants.py
K = "kb.tasks."


def _cm(key):
    return "%g cm" % round(C.const(key) * 100.0, 6)


def _deg(key):
    return "%g\u00b0" % C.const(key)


T_SETTLE = "settle %s s" % C.fmt_num(C.const(K + "SETTLE"))          # settle 1.0 s
T_LIFT = _cm(K + "lift_margin")                                     # 3 cm
T_MOVED = _cm(K + "disturbed_moved")                                # 5 cm
T_UPRIGHT = _deg(K + "upright_deg")                                 # 15 deg
T_STILL = "%g m/s" % C.const(K + "STILL")                           # 0.02 m/s
T_PAD = _cm(K + "Pad.half")                                         # 3.5 cm
T_REST = _cm(K + "resting_tol")                                     # 1 cm
T_BALL = _cm(K + "BALL_MOVED")                                      # 5 cm
T_TILT = _deg(K + "fall_tilt_deg")                                  # 40 deg
T_BASE = "%g m" % C.const(K + "STAND_MIN_HEIGHT")                   # 0.28 m
GAP_STOP = round(C.const(K + "walk_gap_stop") + C.const(K + "BALL_RADIUS"), 6)     # 0.5 + 0.06
_m = re.fullmatch(r"([\d.]+)\) / ([\d.]+)", C.const(K + "walk_closeness"))
C_CENTRE, C_SCALE = float(_m.group(1)), float(_m.group(2))           # 0.56, 1.2
assert C_CENTRE == GAP_STOP, (C_CENTRE, GAP_STOP)
_lo, _hi = (int(v) for v in C.const(K + "count_wanted").split(","))
_W = list(range(_lo, _hi))                                           # rng.integers(1, 4): 1, 2, 3
T_W = "w is %s or %d" % (", ".join(str(v) for v in _W[:-1]), _W[-1])
T_DIGITS = C.const(K + "count_max_digits")                           # 6

LEAD = 8.0          # pt between stacked 7 pt label lines
ASC, DESC = 5.3, 1.7   # 7 pt Inter ascender / descender extent around a baseline
DW, DH = 8.0, 10.0  # decision diamond (w, h)
CH = 10.4           # score chip height
GAP = 3.4           # clear space between a chip or diamond and the next label block
FLOW = dict(color=C.SLATEDEEP, lw=0.75)
EXIT = dict(color=C.SLATEDEEP, lw=0.6, hl=3.8, hw=1.5)

A48 = "a48b3d02649b2ea608e3700e3c405b91ffa68a55"
R21 = "96587d73015638c4521bfad0fd30270375505a1e"


def chip_width(cv, s):
    return cv.tw(s, C.TICK, "bold") + 6.4


def score_chip(cv, x, y, s, anchor="right"):
    """Outcome chip. 0: vermilion outline; partial: slate outline; 1.0: solid ink."""
    w = chip_width(cv, s)
    x0 = {"right": x - w, "center": x - w / 2.0, "left": x}[anchor]
    if s == "0":
        fc, ec, lw, col = C.PAPER, C.VERMILION, 0.9, C.INK
    elif s == "1.0":
        fc, ec, lw, col = C.INK, C.INK, 0.6, C.PAPER
    else:
        fc, ec, lw, col = C.PAPER, C.SLATEDEEP, 0.6, C.INK
    cv.rect(x0, y - CH / 2.0, w, CH, fc=fc, ec=ec, lw=lw, r=2.0, z=7)
    cv.text(x0 + w / 2.0, y - 0.36 * C.TICK, s, weight="bold", color=col, ha="center", z=8)
    return x0, w


def decision(cv, x, y):
    cv.diamond(x, y, DW, DH, fc=C.PAPER, ec=C.SLATEDEEP, lw=0.75, z=5)


LIFT = 3.0                      # baseline of a label's last line above its branch line
LIFT_OVER = DH / 2.0 + DESC + 1.2   # same, for a label centred over a diamond: clears its top tip


def label_block(cv, x, y_line, lines, ha="left", lift=LIFT):
    """Label lines stacked above a branch line at y_line; returns (max width, top y)."""
    n = len(lines)
    wmax = 0.0
    for i, s in enumerate(lines):
        base = y_line + lift + (n - 1 - i) * LEAD
        wmax = max(wmax, cv.runs(x, base, C.rich(s), ha=ha))
    return wmax, y_line + lift + (n - 1) * LEAD + ASC


def block_height(n, lift=LIFT):
    """Height a block of n label lines needs above its branch line."""
    return lift + (n - 1) * LEAD + ASC


def ladder(cv, x0, x1, y_top, header, rungs, final="all checks passed", notes=(), entry=True):
    """One task family: header, failure checks top to bottom, the pass exit, notes.

    rungs: [(label lines, score)]. A check that holds exits right with its score;
    otherwise the episode continues down the spine. With entry=False the caller draws
    the arrow into the first check. Returns (lowest y drawn, y of the first check's top).
    """
    spine, lab = x0 + 4.0, x0 + 10.0
    y = y_top - 10.8
    cv.text(lab, y, header[0], size=C.LABEL, weight="bold")
    assert lab + cv.tw(header[0], C.LABEL, "bold") <= x1, header[0]
    for s in header[1:]:
        y -= 8.4
        w = cv.runs(lab, y, C.rich(s, color=C.SLATEDEEP))
        assert lab + w <= x1, ("header too wide", s, round(lab + w - x1, 1))
    prev = y - DESC
    ys = []
    for lines, score in rungs:
        yr = prev - GAP - block_height(len(lines))
        decision(cv, spine, yr)
        cx0, _ = score_chip(cv, x1, yr, score)
        for i, s in enumerate(lines):
            w = cv.runs_width(C.rich(s))
            limit = cx0 - GAP if i == len(lines) - 1 else x1
            assert lab + w <= limit, ("rung label too wide", s, round(lab + w - limit, 1))
        label_block(cv, lab, yr, lines)
        cv.arrow([(spine + DW / 2.0, yr), (cx0, yr)], **EXIT)
        ys.append(yr)
        prev = yr - CH / 2.0
    yf = prev - GAP - block_height(1)
    cx0, _ = score_chip(cv, x1, yf, "1.0")
    assert lab + cv.tw(final) <= cx0 - GAP, final
    cv.text(lab, yf + 3.0, final, color=C.SLATEDEEP)
    if entry:
        cv.arrow([(spine, y_top), (spine, ys[0] + DH / 2.0)], hl=3.8, hw=1.5, **FLOW)
    for a, b in zip(ys[:-1], ys[1:]):
        cv.line([(spine, a - DH / 2.0), (spine, b + DH / 2.0)], **FLOW)
    cv.arrow([(spine, ys[-1] - DH / 2.0), (spine, yf), (cx0, yf)], r=3.0, hl=3.8, hw=1.5, **FLOW)
    low = yf - CH / 2.0
    if notes:
        y = low - GAP - ASC - 1.0
        for s in notes:
            w = cv.runs(lab - 6.0, y, C.rich(s, color=C.SLATEDEEP))
            assert lab - 6.0 + w <= x1, ("note too wide", s, round(lab - 6.0 + w - x1, 1))
            y -= LEAD
        low = y + LEAD - DESC
    return low, ys[0] + DH / 2.0


GRASP = (["Grasp", "`pick-named`, `nearest-hand`,", "`walk-and-pick`"], [
    (["not lifted > %s, or not held" % T_LIFT, "by the robot alone [GT]"], "0"),
    (["a distractor moved > %s" % T_MOVED, "or tilted \u2265 %s [GT], or" % T_UPRIGHT, "safety \u2260 running"],
     "0.5"),
    (["`walk-and-pick`: behaviour \u2260", "stand, or base speed", "\u2265 %s [GT]" % T_STILL], "0.5"),
], ())
PLACE = (["Placement", "`place-on-pad`, `sort-two`"], [
    (["not on pad [GT];", "0.5 if still held up"], "0 / 0.5"),
    (["still in hand [GT]"], "0.5"),
    (["safety \u2260 running"], "0.5"),
], ["on pad: |dx|, |dy| < %s," % T_PAD, "|dz| < %s, < %s," % (T_REST, T_STILL), "upright (tilt < %s)" % T_UPRIGHT])
WALK = (["Walking", "`walk-to-ball`"], [
    (["ball moved", "> %s [GT]" % T_BALL], "c/2"),
    (["gap \u2265 %g m [GT]" % GAP_STOP], "c"),
    (["behaviour \u2260 stand, safety", "\u2260 running, or base speed", "\u2265 %s [GT]" % T_STILL], "0.5"),
], ["c = 1 \u2212 (gap \u2212 %g)/%g," % (C_CENTRE, C_SCALE), "clipped to [0, 1]; gap: base", "to ball centre"])
COUNT_LABEL = ["non-finite [GT], or not one", "integer of \u2264 %d digits equal to w" % T_DIGITS]
FOOTER = [
    "[GT] MuJoCo ground-truth contacts, poses, and velocities (never daemon belief)",
]


def main():
    cv = C.Canvas("text", 4.4)          # provisional height; trimmed by fit_height below
    W, top = cv.W, cv.H

    # ---------------------------------------------------------------- row 2: entry (no badge pills; Opus M003)
    y1 = top - 22.0                      # count row
    y2 = top - 66.0                      # physical tasks row
    root_w = cv.tw("episode ends", C.TICK, "bold") + 9.0
    rx0, rx1 = 4.0, 4.0 + root_w
    cv.node(rx0, y2 - 7.5, root_w, 15.0, "episode ends", role="neutral", lw=0.8)

    sx0 = rx1 + 13.0
    settle_w = max(cv.tw(T_SETTLE, C.TICK, "bold"), cv.tw("objects come to rest")) + 9.0
    sx1 = sx0 + settle_w
    cv.node(sx0, y2 - 10.5, settle_w, 21.0, T_SETTLE, ["objects come to rest"], role="neutral",
            lw=0.8, leading=8.0)
    cv.arrow([(rx1, y2), (sx0, y2)], hl=3.8, hw=1.5, **FLOW)

    # Shared checks after the settle window.
    d1 = sx1 + 30.0
    d2 = d1 + 54.0
    for x, lines in ((d1, ["non-finite or", "diverged [GT]"]), (d2, ["legged tasks:", "fell [GT]"])):
        decision(cv, x, y2)
        label_block(cv, x, y2, lines, ha="center", lift=LIFT_OVER)
        cv.arrow([(x, y2 - DH / 2.0), (x, y2 - 15.0 + CH / 2.0)], **EXIT)
        score_chip(cv, x, y2 - 15.0, "0", anchor="center")
    l1 = max(cv.runs_width(C.rich(s)) for s in ["non-finite or", "diverged [GT]"])
    l2 = max(cv.runs_width(C.rich(s)) for s in ["legged tasks:", "fell [GT]"])
    assert d1 - l1 / 2.0 >= sx1 + 2.5 and d1 + l1 / 2.0 + 4.0 <= d2 - l2 / 2.0
    cx = d2 + chip_width(cv, "0") / 2.0 + 3.5
    cv.text(cx, y2 - 11.0, "tilt > %s or" % T_TILT, color=C.SLATEDEEP)
    cv.text(cx, y2 - 19.0, "base < %s" % T_BASE, color=C.SLATEDEEP)
    cv.line([(sx1, y2), (d1 - DW / 2.0, y2)], **FLOW)
    cv.line([(d1 + DW / 2.0, y2), (d2 - DW / 2.0, y2)], **FLOW)

    # ---------------------------------------------------------------- columns
    gut = 6.0
    xs = [6.0]
    widths = [110.0, 98.0]
    for w in widths:
        xs.append(xs[-1] + w + gut)
    cols = [(xs[0], xs[0] + widths[0]), (xs[1], xs[1] + widths[1]), (xs[2], W - 4.0)]
    spines = [c[0] + 4.0 for c in cols]
    y_bus = y2 - 28.0
    x_turn = W - 24.0
    assert cx + cv.tw("base < %s" % T_BASE) + 4.0 < x_turn
    for sx in spines[1:]:
        cv.ax.add_patch(C.matplotlib.patches.Circle((sx, y_bus), 1.35, fc=C.SLATEDEEP, ec="none", zorder=4))

    lows = []
    for i, (col, (head, rungs, notes)) in enumerate(zip(cols, (GRASP, PLACE, WALK))):
        low, first = ladder(cv, *col, y_bus, head, rungs, notes=notes, entry=i > 0)
        lows.append(low)
        if i == 0:      # the bus turns down into the first column with a rounded corner
            cv.arrow([(d2 + DW / 2.0, y2), (x_turn, y2), (x_turn, y_bus), (spines[0], y_bus), (spines[0], first)],
                     r=4.0, hl=3.8, hw=1.5, **FLOW)

    # ---------------------------------------------------------------- row 1: count (italic math w matching text; Opus m019/m020)
    x_up = rx0 + 12.0
    count_runs_1 = C.rich("non-finite [GT], or not one")
    count_runs_2 = [("integer of \u2264 %d digits equal to " % T_DIGITS, {}), ("w", {"style": "italic"})]
    wc = max(cv.runs_width(count_runs_1), cv.runs_width(count_runs_2))
    xc = x_up + 4.0 + wc + 4.0 + DW / 2.0
    cv.arrow([(x_up, y2 + 7.5), (x_up, y1), (xc - DW / 2.0, y1)], r=4.0, head=False, **FLOW)
    cv.runs(x_up + 5.0, y1 - 10.5, C.rich("`count`: no settle;"))
    t_w_runs = [("w", {"style": "italic", "color": C.SLATEDEEP}),
                (" is %s or %d" % (", ".join(str(v) for v in _W[:-1]), _W[-1]), {"color": C.SLATEDEEP})]
    cv.runs(x_up + 5.0, y1 - 18.5, t_w_runs)
    decision(cv, xc, y1)
    cv.runs(xc - DW / 2.0 - 4.0, y1 + LIFT + LEAD, count_runs_1, ha="right")
    cv.runs(xc - DW / 2.0 - 4.0, y1 + LIFT, count_runs_2, ha="right")
    cv.arrow([(xc, y1 - DH / 2.0), (xc, y1 - 16.0 + CH / 2.0)], **EXIT)
    score_chip(cv, xc, y1 - 16.0, "0", anchor="center")
    seg_w = max(cv.runs_width(C.rich("`count`: no settle;")), cv.runs_width(t_w_runs))
    assert x_up + 5.0 + seg_w + 3.0 < xc - chip_width(cv, "0") / 2.0, "count segment label hits its exit"
    one_x0 = xc + DW / 2.0 + 12.0
    cv.arrow([(xc + DW / 2.0, y1), (one_x0, y1)], hl=3.8, hw=1.5, **FLOW)
    _, one_w = score_chip(cv, one_x0, y1, "1.0", anchor="left")

    # 96587d73 callout (dash-dot, no round tag; Opus M004), tied to the count pass exit.
    kx1 = W - 2.0
    k_lines = [
        [("96587d73", {"mono": True}), (": ", {}), ("count", {"mono": True}),
         (" accepts", {})],
        [("2.0", {"mono": True}), (" and ", {}), ("The answer is 2.", {"mono": True}), ("; rejects", {})],
        [("2.5", {"mono": True}), (", ", {}), (".2", {"mono": True}), (", ", {}), (".0", {"mono": True}),
         (", negatives and ", {}), ("1, 2 or 3", {"mono": True})],
    ]
    k_w = 2 * 5.5 + max(cv.runs_width(parts) for parts in k_lines)
    kx0 = kx1 - k_w
    assert kx0 >= one_x0 + one_w + 8.0, ("callout leader too short", round(kx0 - one_x0 - one_w, 1))
    k_top = top - 4.0
    k_h = 2 * 4.2 + (len(k_lines) - 1) * LEAD + ASC + DESC + 1.0
    k_bot = k_top - k_h
    cv.rect(kx0, k_bot, k_w, k_h, fc=C.PAPER, ec=C.AMBERDEEP, lw=0.8, ls=C.DASHDOT, r=3.0, z=1)
    y = k_top - 4.2 - ASC
    for parts in k_lines:
        cv.runs(kx0 + 5.5, y, parts)
        y -= LEAD
    cv.line([(one_x0 + one_w, y1), (kx0, y1)], color=C.AMBERDEEP, lw=0.7, ls=C.DASHDOT)
    assert k_bot + 4.0 <= y1 <= k_top - 4.0, "the leader must meet the callout's side, clear of its corners"
    top_d1 = y2 + block_height(2, LIFT_OVER)
    assert k_bot >= top_d1 + 3.0, ("callout too low over the settle checks", round(k_bot - top_d1, 1))

    # ---------------------------------------------------------------- footer
    y = min(lows) - 6.0 - ASC
    for s in FOOTER:
        w = cv.runs(4.0, y, C.rich(s, color=C.SLATEDEEP))
        assert 4.0 + w <= W - 3.0, ("footer too wide", s, round(4.0 + w - W + 3.0, 1))
        y -= LEAD + 0.6
    h = cv.fit_height(y + LEAD + 0.6 - DESC, margin=3.0)

    C.save(cv.fig, STEM)
    write_provenance(h)
    print("wrote %s (%.2f x %.2f in)" % (STEM, W / 72.0, h / 72.0))


def write_provenance(h):
    src = "kinebench/tasks.py@" + R21[:8]
    C.write_provenance(STEM, {
        "figure": STEM,
        "tex": "sections/03_methodology.tex (figure, width=\\linewidth)",
        "size_in": [4.6, round(h / 72.0, 2)],
        "tier": "T2 (repository-documented); schematic of kinebench/tasks.py scorers at 96587d73",
        "badges": [],
        "command": "python3 -B make_fig_kinebench_scoring_decision_flow.py",
        "sources": [
            {"repo": "tk1 robot, branch tk1-sim-kinebench-ios", "commit": R21, "path": "kinebench/tasks.py",
             "role": "all physical scorers and 96587d73 two-stage count parser (lines 571-585)"},
        ],
        "printed_values": [
            {"text": T_SETTLE, "source": C.const_src(K + "SETTLE")},
            {"text": "count: no settle; w in {1, 2, 3}; 96587d73 two-stage parser", "source": src + ":571-585"},
            {"text": "grasp / placement / walking ground-truth checks", "source": src},
        ],
        "simplifications": [
            "Non-finite or diverged states return score 0; errored episodes leave the success denominator.",
        ],
        "discrepancies_with_tex": [],
    })


if __name__ == "__main__":
    main()
