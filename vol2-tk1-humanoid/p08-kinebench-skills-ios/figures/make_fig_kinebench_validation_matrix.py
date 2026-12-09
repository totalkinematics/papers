"""Figure 7: T1 KineBench task validity (7 x 3 oracle/null matrix) and seer baseline at 96587d73.

Reads genuine deterministic offline T1 execution records from
``figures/data/t1_validation_96587d73.json``. Removes dashboard badge chrome (Opus M003)
and formats timing/call units with proper spacing (Opus m017).
"""

from __future__ import annotations

import hashlib

import _p08_common as C

C.setup_style()

STEM = "fig_kinebench_validation_matrix"
COMMITS = C.load_json("p08_constants.json")["commits"]
KB21 = COMMITS["kb_r21"]["sha"]
TEX = "sections/04_experiments.tex"
PRINTED = []

LEAD = 8.4
CAP = 5.1
ASC, DESC = 5.3, 1.7
X0, X1 = 4.0, 464.0

TASKS = C.const("kb.tasks.TASKS")
IDS = [t["id"] for t in TASKS]
assert IDS == ["pick-named", "place-on-pad", "count", "nearest-hand", "sort-two", "walk-to-ball", "walk-and-pick"]
BODIES = C.const("kb.tasks.bodies")
SEEDS = C.const("kb.validate.seeds_default")
assert SEEDS == 3

T1 = C.load_json("t1_validation_96587d73.json")
assert T1["commit"] == KB21, (T1["commit"], KB21)
assert T1["validate"]["ok_cells"] == 21 and T1["validate"]["total_cells"] == 21
CELL_MAP = {(c["task"], c["seed"]): c for c in T1["validate"]["cells"]}
assert len(CELL_MAP) == 21
SEER_ROWS = sorted(T1["seer"]["rows"], key=lambda r: r["seed"])
assert len(SEER_ROWS) == 6 and T1["seer"]["solved"] == 3


def rec(text, source):
    PRINTED.append({"text": text, "source": source})


def parts(s, color=C.INK, weight="normal"):
    return [(t, dict(o, weight=weight)) for t, o in C.rich(s, color=color, weight=weight)]


def say(cv, x, base, s, source=None, ha="left", color=C.INK, weight="normal", size=C.TICK):
    p = parts(s, color=color, weight=weight)
    w = cv.runs(x, base, p, ha=ha, size=size)
    if source:
        rec(s.replace("`", ""), source)
    x0 = x - (w if ha == "right" else w / 2.0 if ha == "center" else 0.0)
    return x0, x0 + w


def budget_str(t):
    return "%d s \u00b7 %d" % (int(t["robot_seconds"]), t["max_calls"])


# ---------------------------------------------------------------- geometry (points; 6.50 in = 468 pt)
ROW = 22.0
CH = 18.2
HALF_O = 56.0                  # oracle half width (fits "42.7 s · 6 calls" cleanly at 7 pt)
HALF_N = 42.0                  # null half width (fits "0 s · 1 call" cleanly at 7 pt)
CELL_W = HALF_O + HALF_N       # 98.0 pt per seed cell
GAP = 5.0
CX0 = 132.0                    # 132 + 3*98 + 2*5 = 436.0
XB = 73.0                      # body column centre
XBUD = 91.0                    # budget column left
XV = 464.0                     # validate summary right edge
PAD = 3.5
KNOCK_PAD = 1.6
PASS_FC = C.mix(C.GREEN, 0.24)
FAIL_HATCH = C.mix(C.SLATEDEEP, 0.55)


def cell_x(j):
    return CX0 + j * (CELL_W + GAP)


CELLS_X1 = cell_x(SEEDS - 1) + CELL_W
assert CELLS_X1 <= XV - 24.0, (CELLS_X1, XV)


def draw_half(cv, x, yb, w, h, passed, line1, line2):
    if passed:
        cv.rect(x, yb, w, h, fc=PASS_FC, ec="none", lw=0.0, r=0.0, z=3)
    else:
        cv.rect(x, yb, w, h, fc=C.PAPER, ec="none", lw=0.0, r=0.0, z=3, hatch="//////", hatchcolor=FAIL_HATCH)
        bw = max(cv.tw(line1, C.TICK, "bold"), cv.tw(line2, C.TICK)) + 2 * KNOCK_PAD
        bw = min(bw, w - 1.6)
        cv.rect(x + (w - bw) / 2.0, yb + 0.8, bw, h - 1.6, fc=C.PAPER, ec="none", lw=0.0, r=0.0, z=4)
    xc = x + w / 2.0
    b_top = yb + h * 0.54
    b_bot = yb + h * 0.14
    assert cv.tw(line1, C.TICK, "bold") <= w - 1.6, ("line1 too wide", line1, w)
    assert cv.tw(line2, C.TICK) <= w - 1.6, ("line2 too wide", line2, w)
    cv.text(xc, b_top, line1, weight="bold", ha="center", color=C.INK, z=7)
    cv.text(xc, b_bot, line2, ha="center", color=C.SLATEDEEP, z=7)


def fmt_sec(v):
    return "0 s" if abs(v) < 1e-9 else ("%.1f s" % v)


def fmt_calls(n):
    return "1 call" if n == 1 else ("%d calls" % n)


def main():
    cv = C.Canvas("wide", 4.6)
    W, top = cv.W, cv.H
    assert abs(W - 468.0) < 1e-6

    # Clean table-style column headers (zero status/telemetry badge pills; Opus M003).
    h1 = top - 11.0
    h2 = h1 - 10.5
    for j in range(SEEDS):
        x0 = cell_x(j)
        say(cv, x0 + CELL_W / 2.0, h1, "seed %d" % j, weight="bold", ha="center")
        cv.line([(x0, h1 - 2.8), (x0 + CELL_W, h1 - 2.8)], color=C.SLATEDEEP, lw=0.5)
        say(cv, x0 + HALF_O / 2.0, h2, "`oracle`", ha="center", color=C.SLATEDEEP)
        say(cv, x0 + HALF_O + HALF_N / 2.0, h2, "`null`", ha="center", color=C.SLATEDEEP)
    say(cv, X0, h2, "task", weight="bold")
    say(cv, XB, h2, "body", weight="bold", ha="center")
    say(cv, XBUD, h2, "budget", weight="bold")
    say(cv, XV, h2, "result", weight="bold", ha="right")
    rows_top = h2 - DESC - 3.0
    cv.line([(X0, rows_top), (X1, rows_top)], color=C.SLATEDEEP, lw=0.6)

    # 7 x 3 T1 validation matrix: fill/hatch encodes pass/fail once; numeric score + exact timing/calls in cells.
    for i, t in enumerate(TASKS):
        tid = t["id"]
        ym = rows_top - PAD - ROW * (i + 0.5)
        bl = ym - CAP / 2.0
        say(cv, X0, bl, "`%s`" % tid)
        say(cv, XB, bl, "`%s`" % BODIES[tid]["body"], ha="center", color=C.SLATEDEEP)
        say(cv, XBUD, bl, budget_str(t), color=C.SLATEDEEP)
        for j in range(SEEDS):
            c = CELL_MAP[(tid, j)]
            o, n = c["oracle"], c["null"]
            cx = cell_x(j)
            yb = ym - CH / 2.0
            draw_half(cv, cx, yb, HALF_O, CH, o["success"],
                      "%.1f" % o["score"], "%s \u00b7 %s" % (fmt_sec(o["robot_seconds"]), fmt_calls(o["tool_calls"])))
            draw_half(cv, cx + HALF_O, yb, HALF_N, CH, n["success"],
                      "%.1f" % n["score"], "%s \u00b7 %s" % (fmt_sec(n["robot_seconds"]), fmt_calls(n["tool_calls"])))
            cv.rect(cx, yb, CELL_W, CH, fc="none", ec=C.SLATEDEEP, lw=0.5, r=0.0, z=5)
            cv.line([(cx + HALF_O, yb), (cx + HALF_O, yb + CH)], color=C.SLATEDEEP, lw=0.5, z=5)
        say(cv, XV, bl, "3/3", ha="right")
        if i < len(TASKS) - 1:
            yl = rows_top - PAD - ROW * (i + 1)
            cv.line([(X0, yl), (X1, yl)], color=C.GRID, lw=0.5, z=1)
    rows_bot = rows_top - 2 * PAD - ROW * len(TASKS)
    rec("21/21 validate cells ok with exact T1 score, robot_seconds, tool_calls",
        "figures/data/t1_validation_96587d73.json validate.cells")

    # T1 seer baseline row (seeds 0-5, 10 calls each)
    ys = rows_bot - 3.5
    cv.line([(X0, ys), (X1, ys)], color=C.SLATEDEEP, lw=0.6)
    base = ys - 10.5
    _, r = say(cv, X0, base, "`seer` baseline", weight="bold")
    say(cv, r + 5.0, base, "`pick-named`, seeds 0\u20135 (10 calls per episode)", color=C.SLATEDEEP)
    ym = base - DESC - 3.0 - CH / 2.0 - 1.0
    bl = ym - CAP / 2.0
    pn = next(t for t in TASKS if t["id"] == "pick-named")
    say(cv, X0, bl, "`pick-named`")
    say(cv, XB, bl, "`%s`" % BODIES["pick-named"]["body"], ha="center", color=C.SLATEDEEP)
    say(cv, XBUD, bl, budget_str(pn), color=C.SLATEDEEP)
    sgap = 3.5
    slot = (CELLS_X1 - CX0 - 5 * sgap) / 6.0
    for k, sr in enumerate(SEER_ROWS):
        sx = CX0 + k * (slot + sgap)
        yb = ym - CH / 2.0
        draw_half(cv, sx, yb, slot, CH, sr["success"],
                  "s%d: %.1f" % (k, sr["score"]), fmt_sec(sr["robot_seconds"]))
        cv.rect(sx, yb, slot, CH, fc="none", ec=C.SLATEDEEP, lw=0.5, r=0.0, z=5)
    say(cv, XV, bl, "3/6", ha="right", weight="bold")
    rec("seer pick-named seeds 0-5 T1: s0-s2 1.0 (17.5 s, 10 calls), s3 0.0 (15.9 s), s4 0.0 (4.7 s), s5 0.0 (11.6 s)",
        "figures/data/t1_validation_96587d73.json seer.rows")

    # Compact 1-line fill key
    yk = ym - CH / 2.0 - 5.5
    cv.line([(X0, yk), (X1, yk)], color=C.HAIR, lw=0.6)
    base = yk - 10.5
    sw, sh = 14.0, 7.6
    cv.rect(X0, base + CAP / 2.0 - sh / 2.0, sw, sh, fc=PASS_FC, ec=C.SLATEDEEP, lw=0.5, r=0.0, z=4)
    _, r = say(cv, X0 + sw + 3.5, base, "sage fill: `success = True` (score 1.0)")
    x2 = r + 12.0
    cv.rect(x2, base + CAP / 2.0 - sh / 2.0, sw, sh, fc=C.PAPER, ec=C.SLATEDEEP, lw=0.5, r=0.0, z=4,
            hatch="//////", hatchcolor=FAIL_HATCH)
    _, r = say(cv, x2 + sw + 3.5, base, "hatched white: `success = False` (score 0.0)")
    _, r = say(cv, r + 12.0, base, "budget = robot-s \u00b7 max calls", color=C.SLATEDEEP)
    assert r <= X1, ("key line too wide", r)

    h = cv.fit_height(base - DESC, margin=3.5)
    C.save(cv.fig, STEM)
    write_provenance(cv, h)
    print("wrote %s.pdf/.png  (%.2f x %.2f in)" % (STEM, cv.W / 72.0, h / 72.0))


def write_provenance(cv, h):
    t1_path = C.DATA_DIR / "t1_validation_96587d73.json"
    t1_sha = hashlib.sha256(t1_path.read_bytes()).hexdigest()
    C.write_provenance(STEM, {
        "figure": STEM,
        "tex": "%s (figure*, \\tkwidegraphic)" % TEX,
        "size_in": [round(cv.W / 72.0, 2), round(h / 72.0, 2)],
        "tier": "T1 (re-executed offline MuJoCo validation and seer baseline at 96587d73) + T2 (task bodies/budgets)",
        "badges": [],
        "command": "python3 -B make_fig_kinebench_validation_matrix.py",
        "sources": [
            {"path": "figures/data/t1_validation_96587d73.json", "sha256": t1_sha,
             "commit": KB21, "reach_digest": T1["reach_digest"], "versions": T1["versions"]},
            {"path": "figures/data/p08_constants.json", "commit": KB21},
            {"path": TEX, "lines": "60-80"},
        ],
        "printed_values": PRINTED,
        "simplifications": [
            "All 21 oracle/null cells and all 6 seer pick-named episodes come verbatim from T1 execution at 96587d73.",
            "Every seer episode ran 10 tool calls (stand, point_head, look, 5x locate, pick, finish).",
        ],
        "discrepancies_with_tex": [],
    })


if __name__ == "__main__":
    main()
