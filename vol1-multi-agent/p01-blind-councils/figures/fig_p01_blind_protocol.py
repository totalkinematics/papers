#!/usr/bin/env python3
"""fig_p01_blind_protocol: strictly blind council protocol (Figure 2).

Caption (fig:p01_blind_protocol, Section 3.1): a fixer commit sigma(t) fans
out in parallel to Gemini 4 Neon, Gemini 4 Carbon and Claude Opus 5.5, each
inspecting an ephemeral read-only clone under four invariants:
  I1 commit identity (0 SHA mismatches in 193 complete triplets),
  I2 strict blindness (empty prior-report list, no sibling access),
  I3 read-only isolation with bytecode writes disabled,
  I4 neutral prompts and commit metadata stripped of anchoring labels.
The council gate opens only on a unanimous 10/10/10; otherwise the union of
seat-scoped findings returns to the fixer for the next round.
Bottom strip: 625 logged seat dispatches = 74 pre-blind + 9 transitional +
542 blind after the 2026-12-07 15:37 EST cutoff (0 raw dispatch errors,
16 retries = 2.56%).

Provenance: seat roster and reasoning budgets, the invariants and the
returned fields are taken from Section 3.1 of the manuscript. Counts are
recomputed and asserted: I1 and the gate count from the locked ledger
(p01_common.Corpus), the dispatch split from the dispatch log filtered to the
corpus lock (p01_common.dispatch_counts; the published constants are used,
and reported as such, only when the log is unavailable).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import p01_common as pc  # noqa: E402
import tk_plot_style as tk  # noqa: E402

NAME = "fig_p01_blind_protocol"
WIDTH = "wide"
HEIGHT = 3.20

# Section 3.1 (published dispatch accounting).
PUBLISHED_DISPATCH = {"total": 625, "before_cutoff": 83, "after_cutoff": 542,
                      "transitional": 9, "retries": 16, "raw_errors": 0}
BUDGET = {"N": "xhigh", "C": "high", "O": "max"}       # recorded reasoning budgets


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def compute(corpus):
    log = pc.dispatch_counts()
    if log is None:
        disp, source = dict(PUBLISHED_DISPATCH), "published constants (Section 3.1)"
    else:
        for k, v in PUBLISHED_DISPATCH.items():
            assert log[k] == v, ("dispatch log", k, log[k], v)
        disp, source = log, "dispatch log at the corpus lock"
    disp["preblind"] = disp["before_cutoff"] - disp["transitional"]
    assert (disp["preblind"], disp["transitional"], disp["after_cutoff"]) == (74, 9, 542)
    assert disp["preblind"] + disp["transitional"] + disp["after_cutoff"] == disp["total"]
    retry_pct = 100.0 * disp["retries"] / disp["total"]
    pc.assert_close(retry_pct, 2.56, 0.005, "retry rate (%)")

    # I1: every complete triplet audits one commit (0 mismatches in 193).
    assert len(corpus.complete) == 193
    mismatches = sum(len({r.sha for r in v.values()}) != 1 for v in corpus.complete.values())
    assert mismatches == 0
    # The gate needs a unanimous 10/10/10; it never opens in the blind cohort.
    assert len(corpus.blind) == 176
    openings = pc.gate_openings(corpus.blind)[frozenset(pc.SEATS)]
    assert openings == 0
    # Observed score range 3-10 (Section 3.1).
    scores = [r.score for r in corpus.reviews]
    assert (min(scores), max(scores)) == (3, 10)
    return {"disp": disp, "source": source, "retry_pct": retry_pct,
            "triplets": len(corpus.complete), "mismatches": mismatches,
            "blind": len(corpus.blind), "openings": openings}


# ---------------------------------------------------------------------------
# Layout (inches, origin at the lower-left corner of the page)
# ---------------------------------------------------------------------------
Y_MID = 2.33                          # flow axis: fixer, Carbon seat, gate
X_L, X_R = 0.06, 6.44                 # content box shared by every row
FIX_X, FIX_W, FIX_H = X_L, 0.90, 0.56
X_FAN = 2.00                          # fan-out spine
SEAT_X, SEAT_W, SEAT_H, SEAT_GAP = 2.14, 1.56, 0.34, 0.09
X_MERGE = 3.86                        # merge spine
GATE_W, GATE_H = 1.28, 0.56
GATE_X = X_R - GATE_W
Y_LOOP = 1.46                         # return path to the fixer
Y_EXIT = 3.10                         # tip of the gate-opens arrow
LINE = 0.125                          # baseline-to-baseline for 7-8 pt text

DEF_STEP = (X_R - X_L) / 4.0          # invariant definitions, four columns
DEF_X = tuple(X_L + i * DEF_STEP for i in range(4))
DEF_Y = (1.17, 1.05, 0.93)

STRIP_X, STRIP_W = X_L, X_R - X_L     # dispatch strip axes
STRIP_Y, STRIP_H = 0.43, 0.15
STRIP_LABEL_Y = 0.66
X_HEIGHT_MID = 0.027                  # half the x-height of 7 pt Inter (in)


def seat_centre(m):
    step = SEAT_H + SEAT_GAP
    return {"N": Y_MID + step, "C": Y_MID, "O": Y_MID - step}[m]


def two_lines(cv, x, yc, first, second, box, ha="left"):
    """Bold 8 pt title over a 7 pt slatedeep line, centred on yc."""
    a = pc.text(cv, x, yc + 0.025, first, size=pc.FS, ha=ha, fontweight="bold")
    b = pc.text(cv, x, yc - 0.105, second, ha=ha, color=tk.SLATEDEEP)
    pc.assert_inside([a, b], box, pad=(0.05, 0.025), what=first)
    return a, b


def draw_flow(cv, data):
    ink, deep = tk.INK, tk.SLATEDEEP

    # Fixer.
    fix_box = (FIX_X, Y_MID - FIX_H / 2, FIX_X + FIX_W, Y_MID + FIX_H / 2)
    pc.rounded_box(cv, FIX_X, fix_box[1], FIX_W, FIX_H)
    xc = FIX_X + FIX_W / 2
    runs = [pc.text(cv, xc, Y_MID + 0.09, "Fixer agent", size=pc.FS, ha="center",
                    fontweight="bold"),
            pc.text(cv, xc, Y_MID + 0.09 - LINE, r"commits $\sigma(t)$", ha="center", color=deep),
            pc.text(cv, xc, Y_MID + 0.09 - 2 * LINE, r"on slice $s$", ha="center", color=deep)]
    pc.assert_inside(runs, fix_box, pad=(0.05, 0.025), what="fixer box")

    # Trunk to the fan-out spine; the Carbon branch continues straight on.
    x_fix_r = FIX_X + FIX_W
    pc.polyline(cv, [(x_fix_r, Y_MID), (SEAT_X, Y_MID)], head_end=True)
    pc.junction(cv, X_FAN, Y_MID)
    yn, yo = seat_centre("N"), seat_centre("O")
    pc.polyline(cv, [(SEAT_X, yn), (X_FAN, yn), (X_FAN, yo), (SEAT_X, yo)],
                head_end=True, head_start=True)
    xm = (x_fix_r + X_FAN) / 2
    trunk = [pc.text(cv, xm, Y_MID + 0.05, r"$I_1$ commit $\sigma(t)$", ha="center"),
             pc.text(cv, xm, Y_MID - 0.115, r"$I_4$ neutral prompt", ha="center")]
    pc.assert_inside(trunk, (x_fix_r, Y_MID - 0.3, X_FAN, Y_MID + 0.3), pad=(0.03, 0.0),
                     what="trunk")

    # Seats.
    for m in pc.SEATS:
        yc = seat_centre(m)
        box = (SEAT_X, yc - SEAT_H / 2, SEAT_X + SEAT_W, yc + SEAT_H / 2)
        pc.rounded_box(cv, SEAT_X, box[1], SEAT_W, SEAT_H)
        cv.plot([SEAT_X + 0.13], [yc + 0.056], linestyle="none", marker=pc.SEAT_MARKER[m],
                markersize=5.0, markeredgewidth=0.0, color=pc.SEAT_COLOUR[m], zorder=7)
        two_lines(cv, SEAT_X + 0.24, yc, pc.SEAT_LONG[m], "reasoning budget " + BUDGET[m], box)
    x_mid_seats = SEAT_X + SEAT_W / 2
    head = pc.text(cv, x_mid_seats, seat_centre("N") + SEAT_H / 2 + 0.09,
                   r"$I_2$ strictly blind: no prior or sibling reports", ha="center")
    foot = pc.text(cv, x_mid_seats, seat_centre("O") - SEAT_H / 2 - 0.13,
                   r"$I_3$ fresh read-only clone per seat", ha="center")

    # Merge spine and trunk to the gate.
    x_seat_r = SEAT_X + SEAT_W
    pc.polyline(cv, [(x_seat_r, yn), (X_MERGE, yn), (X_MERGE, yo), (x_seat_r, yo)])
    pc.polyline(cv, [(x_seat_r, Y_MID), (GATE_X, Y_MID)], head_end=True)
    pc.junction(cv, X_MERGE, Y_MID)
    returns = [pc.text(cv, X_MERGE + 0.10, Y_MID - 0.115 - i * LINE, s, color=deep)
               for i, s in enumerate(("score 0\u201310, verdict,", "severity counts,",
                                      "seat-scoped finding IDs"))]
    pc.assert_inside(returns, (X_MERGE, 1.6, GATE_X, Y_MID), pad=(0.04, 0.015),
                     what="returns label")

    # Gate.
    gate_box = (GATE_X, Y_MID - GATE_H / 2, GATE_X + GATE_W, Y_MID + GATE_H / 2)
    pc.rounded_box(cv, GATE_X, gate_box[1], GATE_W, GATE_H, edge=ink, lw=pc.LW_STRUCT)
    xg = GATE_X + GATE_W / 2
    two_lines(cv, xg, Y_MID, "Council gate", "unanimous 10/10/10?", gate_box, ha="center")

    # Yes: the gate opens (never, in the blind cohort).
    pc.polyline(cv, [(xg, gate_box[3]), (xg, Y_EXIT)], head_end=True)
    pc.text(cv, xg - 0.07, 2.90, "yes: gate opens", ha="right")
    pc.text(cv, xg - 0.07, 2.90 - LINE,
            "%d of %d blind rounds" % (data["openings"], data["blind"]),
            ha="right", color=deep)

    # No: findings return to the fixer.
    pc.polyline(cv, [(xg, gate_box[1]), (xg, Y_LOOP), (xc, Y_LOOP), (xc, fix_box[1])],
                head_end=True)
    pc.text(cv, xg + 0.07, (gate_box[1] + Y_LOOP) / 2 - 0.025, "no")
    pc.text(cv, (xc + xg) / 2, Y_LOOP - 0.115,
            "union of seat-scoped findings returns to the fixer for the next round",
            ha="center")
    return head, foot


def draw_definitions(cv, data):
    rows = (
        (r"$I_1$ commit identity",
         ("%d SHA mismatches in %d" % (data["mismatches"], data["triplets"]),
          "complete triplets")),
        (r"$I_2$ strict blindness", ("empty prior-report list,", "no sibling access")),
        (r"$I_3$ read-only isolation", ("ephemeral clone, bytecode", "writes disabled")),
        (r"$I_4$ neutral prompts", ("anchoring cues purged from", "prompts and commit metadata")),
    )
    for i, (x, (title, lines)) in enumerate(zip(DEF_X, rows)):
        right = DEF_X[i + 1] if i + 1 < len(DEF_X) else X_R
        runs = [pc.text(cv, x, DEF_Y[0], title, fontweight="bold")]
        runs += [pc.text(cv, x, y, s, color=tk.SLATEDEEP) for y, s in zip(DEF_Y[1:], lines)]
        pc.assert_inside(runs, (x, 0.75, right, 1.35), pad=0.0, what=title)


def draw_strip(fig, cv, data):
    d = data["disp"]
    segments = (("pre", d["preblind"], tk.HAIR), ("trans", d["transitional"], tk.SLATE),
                ("blind", d["after_cutoff"], tk.SLATEDEEP))
    ax = pc.axes_in(fig, STRIP_X, STRIP_Y, STRIP_W, STRIP_H)
    left = 0
    for _, n, colour in segments:
        ax.barh([0], [n], left=[left], height=1.0, color=colour, linewidth=0, zorder=2)
        left += n
    total = d["total"]
    ax.set_xlim(0, total)
    ax.set_ylim(-0.5, 0.5)
    ax.set_yticks([])
    ax.set_xticks(range(0, 601, 100))
    ax.set_xlabel("logged seat dispatches (count, launch order)")
    pc.finish_axes(ax, grid=None)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    # Outline the bar so that the light pre-blind segment holds its edge on white.
    from matplotlib.patches import Rectangle
    ax.add_patch(Rectangle((0, -0.5), total, 1.0, fill=False, edgecolor=tk.SLATEDEEP,
                           linewidth=pc.LW_AXIS, zorder=3, clip_on=False))
    to_in = lambda v: STRIP_X + STRIP_W * v / float(total)  # noqa: E731
    y_mid = STRIP_Y + STRIP_H / 2
    pre_lab = pc.text_mid(cv, to_in(d["preblind"] / 2.0), y_mid, "%d pre-blind" % d["preblind"],
                          ha="center")
    blind_lab = pc.text_mid(cv, to_in(d["before_cutoff"] + d["after_cutoff"] / 2.0), y_mid,
                            "%d blind" % d["after_cutoff"], ha="center",
                            color=pc.text_ink_on(tk.SLATEDEEP))
    pc.assert_inside([pre_lab], (to_in(0), STRIP_Y, to_in(d["preblind"]), STRIP_Y + STRIP_H),
                     pad=(0.02, 0.0), what="pre-blind segment")
    assert pc.text_ink_on(tk.HAIR) == tk.INK

    # Cutoff marker and labels above the bar.
    x_cut = to_in(d["before_cutoff"])
    cv.plot([x_cut, x_cut], [STRIP_Y, STRIP_LABEL_Y + 0.075], color=tk.INK, lw=pc.LW_STRUCT,
            solid_capstyle="butt", zorder=8)
    pc.text(cv, x_cut + 0.05, STRIP_LABEL_Y, "cutoff " + pc.CUTOFF_DISPLAY)
    # House callout for the narrow transitional segment: ink dot, 60 degree
    # leader, label set on the shared label baseline.
    import math
    x_trans = to_in(d["preblind"] + d["transitional"] / 2.0)
    y_leader = STRIP_LABEL_Y + X_HEIGHT_MID
    run = (y_leader - y_mid) / math.tan(math.radians(60.0))
    cv.plot([x_trans, x_trans - run], [y_mid, y_leader], color=tk.SLATEDEEP,
            lw=pc.LW_LEADER, linestyle="-", solid_capstyle="butt", zorder=8)
    cv.plot([x_trans], [y_mid], linestyle="none", marker="o",
            markersize=tk.LINE_WIDTHS_PT["dot"], markeredgewidth=0.0, color=tk.INK, zorder=9)
    pc.text(cv, x_trans - run - 0.025, STRIP_LABEL_Y, "%d transitional" % d["transitional"],
            ha="right")
    pc.text(cv, STRIP_X + STRIP_W, STRIP_LABEL_Y,
            "%d raw dispatch errors, %d retries (%.2f%%)"
            % (d["raw_errors"], d["retries"], data["retry_pct"]),
            ha="right", color=tk.SLATEDEEP)
    return blind_lab


def draw(data):
    fig = pc.new_figure(HEIGHT, WIDTH)
    cv = pc.canvas(fig)
    draw_flow(cv, data)
    draw_definitions(cv, data)
    draw_strip(fig, cv, data)
    return fig


def verify_tikz(data):
    """Assert that native TikZ Figure 2 matches the recomputed corpus counts."""
    tikz_path = _HERE / (NAME + ".tex")
    text = tikz_path.read_text(encoding="utf-8")
    d = data["disp"]
    expected_tokens = (
        "%d of %d blind" % (data["openings"], data["blind"]),
        "%d SHA mismatches in %d" % (data["mismatches"], data["triplets"]),
        "{%d}" % d["preblind"],
        "{%d blind}" % d["after_cutoff"],
        "{%d trans.}" % d["transitional"],
        "%d raw errors, %d retries (%.2f\\%%)"
        % (d["raw_errors"], d["retries"], data["retry_pct"]),
        "/ %d.0" % d["total"],
    )
    missing = [tok for tok in expected_tokens if tok not in text]
    assert not missing, ("TikZ source %s missing tokens: %r" % (tikz_path.name, missing))
    return tikz_path


def main():
    data = compute(pc.Corpus())
    tikz_path = verify_tikz(data)
    print("dispatch source:", data["source"])
    print("verified native TikZ:", tikz_path.name)
    return [tikz_path]


if __name__ == "__main__":
    for p in main():
        print(Path(p).name)
