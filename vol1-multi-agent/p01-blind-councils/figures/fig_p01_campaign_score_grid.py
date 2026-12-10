#!/usr/bin/env python3
"""fig_p01_campaign_score_grid: full campaign score atlas (Figure 3).

Caption (fig:p01_campaign_score_grid, Section 3): all 590 locked seat
reviews, 13 slices, rounds R1-R32. Rows are grouped by repository and slice,
three seat rows per slice (Neon, Carbon, Opus top to bottom); columns index
slice round numbers. Scores 3-9 sit on a sequential neutral ramp (darker =
lower), score-10 cells take the seat hue, outlined blank cells mark the
missing seats of the 7 incomplete rounds. Top brackets mark pre-blind rounds,
the dashed bracket marks the hybrid dog1/firmware-pi-sim-app R4 round, the
dagger marks the hand1/cad-guide R1 keyword false positive, and the connector
links commit 55b916e audited anchored (10/10/10) and blind (7/7/9). Every
score <= 4 sits in an Opus row; the sole unanimous 10/10/10 is pre-blind.

Provenance: every cell is one review of the locked ledger
(p01_common.Corpus, 590 reviews). Per-repository counts are asserted against
tab:p01_corpus, the cohort boundary rounds against Section 3, and each
statement of the caption is asserted before anything is drawn.

Colour: the caption asks for a neutral ramp for scores 3-9. The ramp is
p01_common.neutral_ramp(), seven monotonic levels sampled directly from the
official house ``tk_neutral`` colormap in ``tk_plot_style.py`` (#E4E8EE down
to #2B313C; L* 91.9 down to 20.2). The cobalt TK_SEQUENTIAL_STOPS ramp is not
used because it would collide with Neon's score-10 hue. Ink digits sit on
scores 6-9 and white digits on scores 3-5 (each pair checked at >= 4.91:1).
Score-10 cells carry the seat hue with no digit: in greyscale they match the
score-5/6 steps in lightness, so the missing digit is what keeps them distinct.
"""
from __future__ import annotations

import sys
from collections import OrderedDict
from pathlib import Path

sys.dont_write_bytecode = True
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import p01_common as pc  # noqa: E402
import tk_plot_style as tk  # noqa: E402

NAME = "fig_p01_campaign_score_grid"
WIDTH = "wide"

# tab:p01_corpus: slices, reviews, logged rounds, complete, blind, strict.
TAB_CORPUS = OrderedDict([
    ("tk1", (5, 183, 62, 60, 55, 55)),
    ("hand1", (2, 131, 44, 43, 40, 39)),
    ("glove1", (2, 125, 43, 40, 36, 36)),
    ("dog1", (2, 115, 39, 38, 35, 34)),
    ("robotics-builds", (1, 27, 9, 9, 9, 9)),
    ("site", (1, 9, 3, 3, 1, 1)),
])
HYBRID_SCORES, HYBRID_SHA = (10, 10, 7), "1c56657"       # Section 3, boundary case (b)
FALSE_POSITIVE_SCORES = (7, 8, 7)                         # Section 3, boundary case (a)
CONTROL_SCORES = {"anchored": (10, 10, 10), "blind": (7, 7, 9)}
MAX_ROUND = 32

# ---------------------------------------------------------------------------
# Layout (inches, origin at the lower-left corner of the page)
# ---------------------------------------------------------------------------
X_L, X_R = 0.06, 6.44                 # content box
PITCH_Y, CELL_H = 0.110, 0.098        # seat-row pitch and cell height
CELL_GAP = 0.012                      # white gap between neighbouring cells
GAP_SLICE, GAP_REPO = 0.042, 0.130    # gaps between slice blocks (clears bracket + dagger)
TOP_BAND = 0.186                      # header numbers and the first bracket
HEADER_BASE = 0.112                   # header baseline below the page top
FOOTER_DROP = 0.106                   # footer baseline below the last block
BRACKET_LO, BRACKET_HI = 0.011, 0.025 # bracket ticks and bar above a block top
BRACKET_INSET = 0.008
SEAT_GAP_L, SEAT_GAP_R = 0.105, 0.075 # label end -> seat letter -> first cell
N_SLICES, N_REPOS = 13, 6
BLOCK_H = CELL_H + 2 * PITCH_Y
HEIGHT = round(TOP_BAND + N_SLICES * BLOCK_H + (N_SLICES - N_REPOS) * GAP_SLICE
               + (N_REPOS - 1) * GAP_REPO + 0.162, 2)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def compute(corpus):
    slices = corpus.slices()
    assert len(slices) == N_SLICES
    assert tuple(dict.fromkeys(s[0] for s in slices)) == pc.REPO_ORDER
    grid = OrderedDict()
    for s in slices:
        rounds = sorted(k[2] for k in corpus.rounds if (k[0], k[1]) == s)
        # Logged rounds are contiguous in every slice (no unlogged gaps).
        assert rounds == list(range(rounds[0], rounds[-1] + 1)), (s, rounds)
        cells = OrderedDict()
        for r in rounds:
            seats = corpus.rounds[s + (r,)]
            cells[r] = {m: (seats[m].score if m in seats else None) for m in pc.SEATS}
        pre = [r for r in rounds if not pc.is_blind_round(corpus.rounds[s + (r,)])]
        if pre:   # pre-blind rounds open each slice as one contiguous span
            assert pre == list(range(rounds[0], rounds[0] + len(pre))), (s, pre)
        grid[s] = {"rounds": rounds, "cells": cells, "preblind": pre}

    # tab:p01_corpus, per repository.
    for repo, row in TAB_CORPUS.items():
        keys = [k for k in corpus.rounds if k[0] == repo]
        got = (len({k[1] for k in keys}),
               sum(len(corpus.rounds[k]) for k in keys), len(keys),
               sum(k in corpus.complete for k in keys), sum(k in corpus.blind for k in keys),
               sum(k in corpus.strict for k in keys))
        assert got == row, (repo, got, row)

    # Cells: 590 scored, 10 missing seats in the 7 incomplete rounds.
    scored = [(s, r, m, v) for s, g in grid.items() for r, row in g["cells"].items()
              for m, v in row.items() if v is not None]
    missing = [(s, r, m) for s, g in grid.items() for r, row in g["cells"].items()
               for m, v in row.items() if v is None]
    assert len(scored) == 590 and len(missing) == 10 and len(scored) + len(missing) == 600
    inc = OrderedDict()
    for s, r, m in missing:
        inc.setdefault(s + (r,), set()).add(m)
    assert {k: "".join(m for m in pc.SEATS if m not in v) for k, v in inc.items()} \
        == pc.EXPECTED["incomplete"]
    assert max(r for g in grid.values() for r in g["rounds"]) == MAX_ROUND
    assert {v for *_, v in scored} == set(range(3, 11))

    # 21 logged pre-blind rounds: the 17 complete pre-blind triplets plus 4
    # incomplete rounds; the hand1/cad-guide R1 false positive is tagged blind.
    pre_keys = [s + (r,) for s, g in grid.items() for r in g["preblind"]]
    assert len(pre_keys) == 21
    assert sum(k in corpus.preblind for k in pre_keys) == 17
    assert sum(k in corpus.incomplete for k in pre_keys) == 4
    assert pc.KEYWORD_FALSE_POSITIVE not in pre_keys

    # Caption: every score <= 4 sits in an Opus row.
    low = [(s, r, m, v) for s, r, m, v in scored if v <= 4]
    assert low and all(m == "O" for _, _, m, _ in low), low
    # Caption: the sole unanimous 10/10/10 is pre-blind (tk1/power-bom-docs R3).
    unanimous = [k for k, v in corpus.complete.items() if all(v[m].score == 10 for m in pc.SEATS)]
    assert unanimous == [pc.ANCHORED_TWIN] and pc.ANCHORED_TWIN in corpus.preblind
    # Connector: commit 55b916e under both protocols.
    for key, tag in ((pc.ANCHORED_TWIN, "anchored"), (pc.CONTROL_ROUND, "blind")):
        seats = corpus.complete[key]
        assert tuple(seats[m].score for m in pc.SEATS) == CONTROL_SCORES[tag], key
        assert {seats[m].sha[:7] for m in pc.SEATS} == {pc.AB_COMMIT}, key
    assert pc.CONTROL_ROUND in corpus.blind
    # Boundary rounds of Section 3.
    hyb = corpus.complete[pc.HYBRID_ROUND]
    assert tuple(hyb[m].score for m in pc.SEATS) == HYBRID_SCORES
    assert {hyb[m].sha[:7] for m in pc.SEATS} == {HYBRID_SHA}
    fp = corpus.complete[pc.KEYWORD_FALSE_POSITIVE]
    assert tuple(fp[m].score for m in pc.SEATS) == FALSE_POSITIVE_SCORES
    return {"grid": grid, "n_scored": len(scored), "n_missing": len(missing),
            "n_low": len(low), "n_ten": sum(v == 10 for *_, v in scored)}


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------
class Geo(object):
    def __init__(self, label_w, slices):
        self.label_r = X_L + label_w
        self.seat_x = self.label_r + SEAT_GAP_L
        self.gx0 = self.seat_x + SEAT_GAP_R
        self.pitch = (X_R - self.gx0) / MAX_ROUND
        self.cell_w = self.pitch - CELL_GAP
        self.tops = OrderedDict()
        y = HEIGHT - TOP_BAND
        prev = None
        for s in slices:
            if prev is not None:
                y -= GAP_REPO if s[0] != prev[0] else GAP_SLICE
            self.tops[s] = y
            y -= BLOCK_H
            prev = s
        self.bottom = y
        assert self.bottom - FOOTER_DROP > 0.04, self.bottom

    def col_left(self, r):
        return self.gx0 + (r - 1) * self.pitch + CELL_GAP / 2

    def col_centre(self, r):
        return self.col_left(r) + self.cell_w / 2

    def row_centre(self, s, m):
        return self.tops[s] - CELL_H / 2 - pc.SEATS.index(m) * PITCH_Y


def bracket(cv, x0, x1, y_top, dashed=False):
    """Pre-blind (solid) or hybrid (dashed, house slate pattern) bracket above a cell span."""
    lo, hi = y_top + BRACKET_LO, y_top + BRACKET_HI
    pc.polyline(cv, [(x0, lo), (x0, hi), (x1, hi), (x1, lo)], color=tk.INK, lw=pc.LW_STRUCT,
                linestyle=tk.linestyle_for("slate") if dashed else "-", zorder=8)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def draw_cells(cv, geo, data, ramp, white):
    from matplotlib.collections import PatchCollection
    from matplotlib.patches import Rectangle
    fills, colours, outlines = [], [], []
    inset = pc.LW_AXIS / 72.0 / 2.0           # keep outlined cells the same visual size
    for s, g in data["grid"].items():
        for r, row in g["cells"].items():
            x = geo.col_left(r)
            for m in pc.SEATS:
                yc = geo.row_centre(s, m)
                v = row[m]
                if v is None:
                    outlines.append(Rectangle((x + inset, yc - CELL_H / 2 + inset),
                                              geo.cell_w - 2 * inset, CELL_H - 2 * inset))
                    continue
                fill = pc.SEAT_COLOUR[m] if v == 10 else ramp[v]
                fills.append(Rectangle((x, yc - CELL_H / 2), geo.cell_w, CELL_H))
                colours.append(fill)
                if v < 10:
                    t = pc.text_mid(cv, x + geo.cell_w / 2, yc, str(v), ha="center",
                                    color=pc.text_ink_on(fill), zorder=6)
                    if t.get_color() == "#FFFFFF":
                        white.append(t)
    cv.add_collection(PatchCollection(fills, facecolors=colours, edgecolors="none",
                                      linewidths=0.0, zorder=3))
    cv.add_collection(PatchCollection(outlines, facecolors="#FFFFFF", edgecolors=tk.SLATEDEEP,
                                      linewidths=pc.LW_AXIS, zorder=3))
    return len(fills), len(outlines)


def draw_rows(cv, geo):
    """Slice labels (ink, centred on the Carbon row) and seat letters."""
    labels = []
    for s in geo.tops:
        labels.append(pc.text_mid(cv, geo.label_r, geo.row_centre(s, "C"), "%s/%s" % s,
                                  ha="right"))
        for m in pc.SEATS:
            pc.text_mid(cv, geo.seat_x, geo.row_centre(s, m), m, ha="center", color=tk.SLATE)
    for t in labels:
        assert pc.extent_in(t)[0] >= X_L - 1e-3, t.get_text()
    return labels


def draw_axes(cv, geo):
    """Round numbers above and below the grid; the axis label is set flush
    right with the slice labels."""
    for y in (HEIGHT - HEADER_BASE, geo.bottom - FOOTER_DROP):
        for r in range(1, MAX_ROUND + 1):
            pc.text(cv, geo.col_centre(r), y, str(r), ha="center", color=tk.SLATEDEEP)
        pc.rich(cv, geo.label_r, y,
                [("slice round ", {"fontsize": pc.FS}),
                 ("r", {"fontsize": pc.FS, "fontstyle": "italic"})],
                ha="right")


def draw_marks(cv, geo, data):
    """Pre-blind brackets, the hybrid bracket, the dagger and the 55b916e connector."""
    grid = data["grid"]
    for s, g in grid.items():
        pre = g["preblind"]
        if pre:
            bracket(cv, geo.col_left(pre[0]) + BRACKET_INSET,
                    geo.col_left(pre[-1]) + geo.cell_w - BRACKET_INSET, geo.tops[s])
    hs, hr = pc.HYBRID_ROUND[:2], pc.HYBRID_ROUND[2]
    assert hr == grid[hs]["preblind"][-1] + 1
    bracket(cv, geo.col_left(hr) + BRACKET_INSET, geo.col_left(hr) + geo.cell_w - BRACKET_INSET,
            geo.tops[hs], dashed=True)
    fs, fr = pc.KEYWORD_FALSE_POSITIVE[:2], pc.KEYWORD_FALSE_POSITIVE[2]
    # Consistent with Fig. 7: hand1/cad-guide R1 is 0/3 protocol-blind, so it
    # keeps the solid pre-blind bracket and adds the dagger cleanly above it
    # (>= 1.5 pt clear of both the bracket bar and the slice block above).
    bracket(cv, geo.col_left(fr) + BRACKET_INSET, geo.col_left(fr) + geo.cell_w - BRACKET_INSET,
            geo.tops[fs])
    pc.dagger(cv, geo.col_centre(fr), geo.tops[fs] + BRACKET_HI + 0.050, size=pc.FS_SMALL)

    # Connector: anchored 10/10/10 (pre-blind R3) -> blind re-audit R1 (7/7/9),
    # terminating in a 3-seat right-facing bracket spanning Neon, Carbon, Opus.
    a_s, a_r = pc.ANCHORED_TWIN[:2], pc.ANCHORED_TWIN[2]
    b_s, b_r = pc.CONTROL_ROUND[:2], pc.CONTROL_ROUND[2]
    assert grid[b_s]["rounds"] == [b_r] and a_r > b_r + 1
    x_a = geo.col_centre(a_r)
    y_start = geo.row_centre(a_s, "O") - CELL_H / 2
    y_end = geo.row_centre(b_s, "C")
    x_tick = geo.col_left(b_r) + geo.cell_w + 0.014
    x_brk = x_tick + 0.022
    y_brk_hi = geo.row_centre(b_s, "N") + CELL_H / 2 - 0.008
    y_brk_lo = geo.row_centre(b_s, "O") - CELL_H / 2 + 0.008
    pc.polyline(cv, [(x_tick, y_brk_hi), (x_brk, y_brk_hi), (x_brk, y_brk_lo), (x_tick, y_brk_lo)],
                color=tk.INK, lw=pc.LW_STRUCT, zorder=8)
    pc.polyline(cv, [(x_a, y_start), (x_a, y_end), (x_brk, y_end)], color=tk.INK,
                lw=pc.LW_STRUCT, head_end=True, zorder=8)
    x_txt = geo.col_left(a_r + 1) + 0.03
    lines = (("same commit %s" % pc.AB_COMMIT, "bold"),
             ("anchored, pre-blind R%d: %s" % (a_r, "/".join(map(str, CONTROL_SCORES["anchored"]))),
              "normal"),
             ("strictly blind re-audit R%d: %s" % (b_r, "/".join(map(str, CONTROL_SCORES["blind"]))),
              "normal"))
    runs = [pc.text_mid(cv, x_txt, geo.row_centre(b_s, m), s, fontweight=w)
            for m, (s, w) in zip(pc.SEATS, lines)]
    # The label stays inside the empty part of the control slice's rows (its
    # text boxes may reach into the white gaps above and below the block).
    last = max(grid[b_s]["rounds"])
    free_right = geo.col_left(21) + geo.cell_w
    pc.assert_inside(runs, (geo.col_left(last + 1), geo.tops[b_s] - BLOCK_H - 0.03, free_right,
                            geo.tops[b_s] + 0.03), pad=(0.0, 0.0), what="connector label")


def draw_key(cv, geo, data, ramp, white):
    """Key in the empty tk1 region right of round 21."""
    from matplotlib.patches import Rectangle
    tk1 = [s for s in geo.tops if s[0] == "tk1"]
    longest = max(max(data["grid"][s]["rounds"]) for s in tk1)
    region = (geo.col_left(longest + 1) + 0.06, geo.tops[tk1[-1]] - BLOCK_H,
              X_R, geo.tops[tk1[0]] + 0.01)
    x0 = region[0]
    # Seat letters sit as far from their key cells as they do in the grid.
    kx_letter = x0 + max(pc.text_width_in(cv, m) for m in pc.SEATS) / 2.0 + 0.004
    kx_cell = kx_letter + (geo.col_left(1) - geo.seat_x)
    kx_text = kx_cell + geo.cell_w + 0.06
    runs = []
    # Neutral ramp colorbar for scores 3-9 (framed with ticks, limits and units).
    y = geo.row_centre(tk1[0], "N") - 0.004
    runs.append(pc.text_mid(cv, kx_cell, y, "score (rubric points)"))
    ramp_w = 0.158
    bar_h = 0.098
    y -= 0.068 + bar_h / 2
    bar_w = 7 * ramp_w
    for i, v in enumerate(range(3, 10)):
        x = kx_cell + i * ramp_w
        cv.add_patch(Rectangle((x, y - bar_h / 2), ramp_w, bar_h, facecolor=ramp[v],
                               edgecolor="none", zorder=3))
        tx = x + ramp_w / 2
        cv.plot([tx, tx], [y - bar_h / 2, y - bar_h / 2 - 0.028], color=tk.SLATEDEEP,
                lw=pc.LW_AXIS, solid_capstyle="butt", zorder=5)
        runs.append(pc.text(cv, tx, y - bar_h / 2 - 0.112, str(v), ha="center",
                            color=tk.SLATEDEEP, zorder=6))
    cv.add_patch(Rectangle((kx_cell, y - bar_h / 2), bar_w, bar_h, fill=False,
                           edgecolor=tk.SLATEDEEP, linewidth=pc.LW_AXIS, zorder=5))
    # Score 10 in the seat hue: a three-row seat block that also decodes N, C, O.
    y -= bar_h / 2 + 0.195
    runs.append(pc.text_mid(cv, kx_cell, y, "score 10 (seat hue, no digit)"))
    y -= 0.068 + CELL_H / 2
    for m in pc.SEATS:
        cv.add_patch(Rectangle((kx_cell, y - CELL_H / 2), geo.cell_w, CELL_H,
                               facecolor=pc.SEAT_COLOUR[m], edgecolor="none", zorder=3))
        runs.append(pc.text_mid(cv, kx_letter, y, m, ha="center", color=tk.SLATE))
        runs.append(pc.text_mid(cv, kx_text, y, pc.SEAT_LONG[m]))
        y -= PITCH_Y
    # Uniform visual air between key entries below the 3-row score-10 block.
    y_cursor = (y + PITCH_Y) - CELL_H / 2.0
    key_gap = 0.048
    h_two, h_one = 0.190, 0.092
    # Missing seat (2-line label).
    y = y_cursor - key_gap - h_two / 2.0
    inset = pc.LW_AXIS / 72.0 / 2.0
    cv.add_patch(Rectangle((kx_cell + inset, y - CELL_H / 2 + inset), geo.cell_w - 2 * inset,
                           CELL_H - 2 * inset, facecolor="#FFFFFF", edgecolor=tk.SLATEDEEP,
                           linewidth=pc.LW_AXIS, zorder=3))
    runs += two_line_label(cv, kx_text, y, "incomplete round", "(seat not logged)")
    y_cursor = y - h_two / 2.0
    # Pre-blind bracket (1-line label).
    y = y_cursor - key_gap - h_one / 2.0
    bracket(cv, kx_cell + BRACKET_INSET, kx_cell + geo.cell_w - BRACKET_INSET,
            y - 0.5 * (BRACKET_LO + BRACKET_HI))
    runs.append(pc.text_mid(cv, kx_text, y, "pre-blind round"))
    y_cursor = y - h_one / 2.0
    # Hybrid bracket (2-line label).
    y = y_cursor - key_gap - h_two / 2.0
    bracket(cv, kx_cell + BRACKET_INSET, kx_cell + geo.cell_w - BRACKET_INSET,
            y - 0.5 * (BRACKET_LO + BRACKET_HI), dashed=True)
    runs += two_line_label(cv, kx_text, y, "hybrid round", "(N, C anchored; O blind)")
    y_cursor = y - h_two / 2.0
    # Keyword false positive: solid pre-blind bracket + dagger (matches grid & Fig. 7).
    y = y_cursor - key_gap - h_two / 2.0
    bracket(cv, kx_cell + BRACKET_INSET, kx_cell + geo.cell_w - BRACKET_INSET,
            y - 0.040 - 0.5 * (BRACKET_LO + BRACKET_HI))
    runs.append(pc.dagger(cv, kx_cell + geo.cell_w / 2, y + 0.030, size=pc.FS_SMALL))
    runs += two_line_label(cv, kx_text, y, "keyword false positive", "(0/3 blind)")
    pc.assert_inside(runs, region, pad=(0.0, 0.0), what="key")
    return region


def two_line_label(cv, x, yc, first, second):
    """Two 7 pt lines centred on yc (second line in slatedeep)."""
    return [pc.text_mid(cv, x, yc + 0.058, first),
            pc.text_mid(cv, x, yc - 0.058, second, color=tk.SLATEDEEP)]


def draw(data):
    fig = pc.new_figure(HEIGHT, WIDTH)
    cv = pc.canvas(fig)
    slices = list(data["grid"])
    label_w = max(pc.text_width_in(cv, "%s/%s" % s) for s in slices)
    geo = Geo(label_w, slices)
    ramp = dict(zip(range(9, 2, -1), pc.neutral_ramp()))      # 9 lightest ... 3 darkest
    white = []
    n_fill, n_out = draw_cells(cv, geo, data, ramp, white)
    assert (n_fill, n_out) == (data["n_scored"], data["n_missing"])
    draw_rows(cv, geo)
    draw_axes(cv, geo)
    draw_marks(cv, geo, data)
    draw_key(cv, geo, data, ramp, white)
    # Every white text is a digit on a dark ramp step (contrast checked when drawn).
    white_ids = {id(t) for t in white}
    for t in cv.texts:
        if t.get_color() == "#FFFFFF":
            assert id(t) in white_ids and t.get_text() in {"3", "4", "5"}, t.get_text()
    return fig, geo


def main():
    pc.setup_style()
    import matplotlib.pyplot as plt
    data = compute(pc.Corpus())
    fig, geo = draw(data)
    pc.audit_text(fig, white_ok=("3", "4", "5"), verbose=True)
    paths = tk.save_tk_fig(fig, pc.out_stem(NAME))
    plt.close(fig)
    print("height %.2f in, grid x %.3f..%.3f in, pitch %.4f in, %d scored + %d missing cells,"
          " %d scores <= 4, %d tens" % (HEIGHT, geo.gx0, X_R, geo.pitch, data["n_scored"],
                                         data["n_missing"], data["n_low"], data["n_ten"]))
    return paths


if __name__ == "__main__":
    for p in main():
        print(Path(p).name)
