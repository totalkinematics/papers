#!/usr/bin/env python3
"""Figure tier_matrix: the evidence tier each repository reaches at each verification stage.

Rows are the six repositories and columns the six stages of the verification
chain. A cell shows the highest computational tier that holds there: M, a
quantitative deterministic or simulation check, or V, a static structural or
schema audit. A Q badge marks a quarantined hold (a strict xfail or an owner's
hold) that still blocks fabrication, and a dash marks a stage the repository
has no kernel for. The top row is tier H, physical hardware measurement. No
part of any robot has been ordered, printed or assembled, so that row is empty
in every column. The right column counts each repository's blind review seats
in the 606-seat council ledger (``data/council_seats_606.tsv``).

``data/tier_matrix.json`` records each cell's basis and, for every hold, the
pinned file and line (robot 744e8cc0, tkhand 764b939, glove1 3239eae and
be72db4, dog1 27fecef and 3471847, robotics-builds 177f532, site 65bfe3f).
Every printed number comes from it. No hold counts are printed, because the
paper's per-repository counts do not match the pinned strict-xfail calls.

Run from the paper folder:
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python3 -B figures/gen_tier_matrix.py
"""
from __future__ import annotations

import math

from matplotlib.patches import FancyBboxPatch

from p04_common import LW, P, PT, Canvas, Numbers, finish, line_box, plt, text_size_in

STEM = "tier_matrix"
W = 4.6
EDGE = 0.02
F7, F8 = 7.0, 8.0
STEP = F7 * 1.25 * PT        # baseline pitch of the two header lines
LABEL_GAP = 0.06             # row labels to the first column
SEAT_GAP = 0.08              # last column to the seat counts
GUTTER = 0.04                # between neighbouring cells
CELL_H = 0.17
CELL_R = 0.018               # cell corner radius
HEAD_GAP = 0.05              # stage names to the hardware row
H_GAP = 0.08                 # hardware row to the first repository
TOTAL_GAP = 0.035            # last row to the rule over the total
RULE_PAD = 0.03              # rule to the top of the total's line box
KEY_GAP = 0.10               # total to the key
SW_W, SW_H = 0.22, CELL_H    # key swatch, as tall as a matrix cell
SW_TXT = 0.06                # key swatch to its text
KEY_PITCH = CELL_H + 0.03
KEY_COL_GAP = 0.20
BADGE = 0.105                # side of the Q badge
BADGE_R = 0.02
SLOT_GAP = 0.06              # tier letter to the Q badge
DASH = (0, (2.0, 1.6))       # outline of an empty hardware cell
H_LABEL = "hardware (H)"
SEATS = "seats"
TOTAL = "total"
SEAT_IDS = {"tk1": "seats_tk1", "hand1": "seats_hand1", "glove1": "seats_glove1",
            "dog1": "seats_dog1", "robotics-builds": "seats_rb", "site": "seats_site"}
KEY = (  # (column, row, glyph, text)
    (0, 0, "M", "quantitative deterministic or simulation check"),
    (1, 0, "V", "static structural or schema audit"),
    (0, 1, "Q", "quarantined hold (strict xfail or owner hold)"),
    (1, 1, "∅", "no physical hardware measurement"),
    (0, 2, "—", "no kernel of this stage in the repository"),
)


def mix(hex_color: str, frac: float, base: str = "#FFFFFF") -> str:
    """``frac`` of ``hex_color`` over ``base`` as one opaque colour (no alpha in the PDF)."""
    a = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(frac * x + (1 - frac) * y):02X}" for x, y in zip(a, b))


def main() -> None:
    N = Numbers(STEM)
    doc = N.doc
    repos = list(doc["repos"])
    stages = list(doc["stages"].items())
    cells = doc["cells"]
    if doc["hardware"]["value"] != "empty" or len(stages) != 6:
        raise AssertionError("tier_matrix.json no longer has an empty hardware row over six stages")
    ink, sd, sl, hair, tint = P["ink"], P["slatedeep"], P["slate"], P["hair"], P["tint"]
    cobalt, amber, amberdeep, paper = P["cobalt"], P["amber"], P["amberdeep"], P["paper"]
    m_fc = mix(cobalt, 0.18)
    style = {  # glyph: (size, weight, colour)
        "M": (F8, "bold", cobalt), "V": (F8, "bold", sd), "∅": (F8, "normal", sl),
        "—": (F7, "normal", sl), "Q": (F7, "bold", amberdeep),
    }

    # ---- measure --------------------------------------------------------
    scratch = Canvas(W, 2.0)
    mf = scratch.fig
    lh7, ld7 = line_box(mf, F7)
    label_w = max([text_size_in(mf, r, F7, "bold")[0] for r in repos]
                  + [text_size_in(mf, H_LABEL, F7)[0]])
    seat_w = max(text_size_in(mf, N(SEAT_IDS[r]), F7)[0] for r in repos)
    total_w = text_size_in(mf, N("seats_total"), F7, "bold")[0]
    seats_head_w = text_size_in(mf, SEATS, F7)[0]
    total_label_w = text_size_in(mf, TOTAL, F7)[0]
    code_w = {s: text_size_in(mf, s, F7, "bold")[0] for s, _n in stages}
    name_w = {s: text_size_in(mf, n, F7)[0] for s, n in stages}
    glyph = {g: text_size_in(mf, g, *style[g][:2]) for g in style}          # (w, h, d)
    cap7 = text_size_in(mf, "H", F7, "bold")[1]
    cap7n = text_size_in(mf, "0", F7)[1]
    key_w = {g: text_size_in(mf, s, F7)[0] for _c, _r, g, s in KEY}
    plt.close(mf)

    def base_for(g: str, cy: float) -> float:
        """Baseline that centres a glyph's ink on ``cy``."""
        _w, h, d = glyph[g]
        return cy + d - h / 2.0

    # ---- horizontal layout ----------------------------------------------
    x_cells = EDGE + label_w + LABEL_GAP
    x_seat_r = W - EDGE
    seat_col = max(seat_w, total_w)
    x_cells_r = x_seat_r - seat_col - SEAT_GAP
    pitch = (x_cells_r - x_cells) / len(stages)
    cw = pitch - GUTTER

    def cell_x(j: int) -> float:
        return x_cells + j * pitch + GUTTER / 2.0

    # tier letter and Q badge sit in two fixed slots, so letters line up down a column
    pair = glyph["M"][0] + SLOT_GAP + BADGE
    slot1 = (cw - pair) / 2.0 + glyph["M"][0] / 2.0
    slot2 = (cw - pair) / 2.0 + glyph["M"][0] + SLOT_GAP + BADGE / 2.0
    if slot2 + BADGE / 2.0 > cw - 0.05:
        raise AssertionError("Q badge too close to the cell edge")
    for j in range(len(stages) - 1):
        (s0, _a), (s1, _b) = stages[j], stages[j + 1]
        clear = pitch - (name_w[s0] + name_w[s1]) / 2.0
        if clear < 0.06:
            raise AssertionError(f"stage names {s0} and {s1} only {clear:.3f} in apart")
    if cell_x(len(stages) - 1) + cw / 2.0 + code_w[stages[-1][0]] / 2.0 + 0.08 > x_seat_r - seats_head_w:
        raise AssertionError("seat header runs into the S6 heading")
    key_x2 = EDGE + SW_W + SW_TXT + max(key_w[g] for c, _r, g, _s in KEY if c == 0) + KEY_COL_GAP
    if key_x2 + SW_W + SW_TXT + max(key_w[g] for c, _r, g, _s in KEY if c == 1) > W - EDGE:
        raise AssertionError("key wider than the figure")

    # ---- vertical layout (depth below the top edge) ----------------------
    d_code = EDGE + (lh7 - ld7)
    d_name = d_code + STEP
    d_h_top = d_name + ld7 + HEAD_GAP
    d_row_top = [d_h_top + CELL_H + H_GAP + i * (CELL_H + GUTTER) for i in range(len(repos))]
    d_rule = d_row_top[-1] + CELL_H + TOTAL_GAP
    d_total = d_rule + RULE_PAD + (lh7 - ld7)
    d_key = d_total + ld7 + KEY_GAP
    n_key_rows = 1 + max(r for _c, r, _g, _s in KEY)
    d_bottom = d_key + (n_key_rows - 1) * KEY_PITCH + SW_H + EDGE
    H = math.ceil(d_bottom * 100 - 1e-9) / 100.0

    cv = Canvas(W, H)
    fig = cv.fig

    def y_of(d: float) -> float:
        return H - d

    def cell_glyph(g: str, x_center: float, cy: float, container: str | None) -> None:
        size, weight, color = style[g]
        cv.text(x_center, base_for(g, cy), g, size=size, weight=weight, color=color,
                ha="center", container=container)

    def badge(x_center: float, cy: float, container: str | None) -> None:
        cv.ax.add_patch(FancyBboxPatch((x_center - BADGE / 2.0, cy - BADGE / 2.0), BADGE, BADGE,
                                       boxstyle=f"round,pad=0,rounding_size={BADGE_R}", fc=paper,
                                       ec=amber, lw=0.8, zorder=2, joinstyle="round"))
        cell_glyph("Q", x_center, cy, container)

    def cell(name: str, x: float, top: float, w: float, tier: str) -> None:
        """One cell box; its fill and outline say which tier it holds."""
        if tier == "M":
            cv.box(name, x, top - CELL_H, w, CELL_H, fc=m_fc, ec="none", lw=0.0, r=CELL_R)
        elif tier == "V":
            cv.box(name, x, top - CELL_H, w, CELL_H, fc=tint, ec=hair, lw=LW["grid"], r=CELL_R)
        elif tier == "H":
            cv.box(name, x, top - CELL_H, w, CELL_H, fc="none", ec=sl, lw=LW["grid"], ls=DASH,
                   r=CELL_R)
        else:  # no kernel: an unpainted slot, kept for the containment check
            cv.box(name, x, top - CELL_H, w, CELL_H, fc="none", ec="none", lw=0.0, r=CELL_R)

    # ---- header ---------------------------------------------------------
    for j, (code, name) in enumerate(stages):
        xc = cell_x(j) + cw / 2.0
        cv.text(xc, y_of(d_code), code, size=F7, weight="bold", ha="center")
        cv.text(xc, y_of(d_name), name, size=F7, color=sd, ha="center")
    cv.text(x_seat_r, y_of(d_code), SEATS, size=F7, color=sd, ha="right")

    # ---- hardware row ---------------------------------------------------
    top = y_of(d_h_top)
    cy = top - CELL_H / 2.0
    cv.text(EDGE, cy - cap7 / 2.0, H_LABEL, size=F7, color=sd)
    for j, (code, _name) in enumerate(stages):
        cell(f"H {code}", cell_x(j), top, cw, "H")
        cell_glyph("∅", cell_x(j) + slot1, cy, f"H {code}")

    # ---- repository rows ------------------------------------------------
    for i, repo in enumerate(repos):
        top = y_of(d_row_top[i])
        cy = top - CELL_H / 2.0
        cv.text(EDGE, cy - cap7 / 2.0, repo, size=F7, weight="bold")
        cv.text(x_seat_r, cy - cap7n / 2.0, N(SEAT_IDS[repo]), size=F7, ha="right")
        for j, (code, _name) in enumerate(stages):
            c = cells[repo][code]
            tier = c["tier"]
            if tier not in ("M", "V", "-"):
                raise AssertionError(f"unexpected tier {tier!r} for {repo} {code}")
            name = f"{repo} {code}"
            x = cell_x(j)
            cell(name, x, top, cw, tier)
            cell_glyph("—" if tier == "-" else tier, x + slot1, cy, name)
            if c["q"]:
                if not c["q_basis"]:
                    raise AssertionError(f"hold without a recorded basis: {name}")
                badge(x + slot2, cy, name)

    # ---- total ----------------------------------------------------------
    y_rule = y_of(d_rule)
    cv.ax.plot([x_seat_r - seat_col, x_seat_r], [y_rule, y_rule], color=sl, lw=LW["axis"],
               ls="-", solid_capstyle="butt", zorder=2)
    cv.text(x_seat_r, y_of(d_total), N("seats_total"), size=F7, weight="bold", ha="right")
    cv.text(x_seat_r - total_w - 0.05, y_of(d_total), TOTAL, size=F7, color=sd, ha="right")
    if x_seat_r - total_w - 0.05 - total_label_w < cell_x(len(stages) - 1):
        raise AssertionError("total label runs under the last column's left edge")

    # ---- key ------------------------------------------------------------
    for col, row, g, label in KEY:
        x = EDGE if col == 0 else key_x2
        top = y_of(d_key + row * KEY_PITCH)
        cy = top - SW_H / 2.0
        xc = x + SW_W / 2.0
        if g == "Q":
            badge(xc, cy, None)
        elif g == "—":
            cell_glyph(g, xc, cy, None)
        else:
            tier = {"M": "M", "V": "V", "∅": "H"}[g]
            cv.box(f"key {g}", x, cy - SW_H / 2.0, SW_W, SW_H,
                   fc={"M": m_fc, "V": tint, "H": "none"}[tier],
                   ec={"M": "none", "V": hair, "H": sl}[tier],
                   lw={"M": 0.0, "V": LW["grid"], "H": LW["grid"]}[tier],
                   ls=DASH if tier == "H" else "-", r=CELL_R)
            cell_glyph(g, xc, cy, f"key {g}")
        cv.text(x + SW_W + SW_TXT, cy - cap7 / 2.0, label, size=F7, color=sd)

    finish(fig, STEM, N, canvas=cv)


if __name__ == "__main__":
    main()
