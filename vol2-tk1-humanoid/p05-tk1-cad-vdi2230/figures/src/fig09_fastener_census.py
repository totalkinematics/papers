"""fig09: planned fastener census by standard family and procurement order, with mass.

Reads only the frozen copy of cad/out/fasteners.csv at robot 744e8cc (60 rows) in figures/data/.
Families come from the leading text of the `fastener` column. Nyloc nuts and DIN 125 washers are
not rows of their own: they are named inside screw rows ("with M3 nyloc nut", "on two DIN 125
washers"), so they are counted from that text and drawn as secondary bars outside the 730 total
using pre-blended opaque tints (zero vector alpha).
"""

from __future__ import annotations

import csv
import gc

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

import _common as C
from _common import tk

STEM = "fig09_fastener_census"
W, H = 4.6, 2.95
ORDERS = ("order_1", "order_2", "order_3", "order_4")
ORDER_TONES = (C.HAIR, C.tone("neutral", 3), C.SLATE, C.SLATEDEEP)   # light to dark, house tokens
ORDER_TONES_TINT = tuple(C.blend_white(c, 0.45) for c in ORDER_TONES)  # opaque pre-blended tints
PLANNED_FILL, LEGGED_FILL = C.tone("neutral", 1), C.tone("neutral", 3)

FAMILIES = [  # (key, label, swatch colour)
    ("iso10642", "ISO 10642 flat head", C.AMBER),
    ("iso4762", "ISO 4762 socket head", C.COBALT),
    ("iso2338", "ISO 2338 dowel pin", C.tone("neutral", 3)),
    ("iso7380", "ISO 7380 button head", C.tone("neutral", 3)),
    ("din988", "DIN 988 shim washer", C.tone("neutral", 3)),
    ("pem", "PEM clinch nut", C.tone("neutral", 3)),
    ("other", "Other", C.tone("neutral", 3)),
]
OTHER_KINDS = [  # (label used in the footnote, test on the fastener text)
    ("small-head socket", lambda f: f.startswith("Small-head")),
    ("steel pan", lambda f: f.startswith("ISO 7045")),
    ("self-tapping", lambda f: "self-tapping" in f),
    ("nylon pan", lambda f: "nylon pan head" in f),
    ("hex (eye nut)", lambda f: f.startswith("ISO 4017")),
    ("spacers", lambda f: "spacer" in f),
    ("inserts", lambda f: "heat-set insert" in f),
    ("T-nut screws", lambda f: f.startswith("Misumi")),
]


def family(f: str) -> str:
    for key, prefix in (("iso10642", "ISO 10642 "), ("iso4762", "ISO 4762 "), ("iso2338", "ISO 2338 "),
                        ("iso7380", "ISO 7380 "), ("din988", "DIN 988 "), ("pem", "PEM ")):
        if f.startswith(prefix):
            return key
    return "other"


def nylocs_each(f: str) -> int:
    return 1 if "nyloc nut" in f else 0


def washers_each(f: str) -> int:
    if "two DIN 125 washers" in f:
        return 2
    return 1 if "DIN 125 washer" in f else 0


def main() -> None:
    C.setup()
    path = C.DATA / "fasteners_744e8cc.csv"
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 60, len(rows)
    for r in rows:
        assert int(r["qty_on_robot"]) == sum(int(r[o]) for o in ORDERS), r["fastener"]
        assert "ISO 7089" not in r["fastener"]

    fam = {k: {"rows": 0, "orders": [0, 0, 0, 0], "qty": 0, "legged": 0, "g_all": 0.0, "g_legged": 0.0}
           for k, _, _ in FAMILIES}
    comp = {k: {"orders": [0, 0, 0, 0], "qty": 0, "legged": 0} for k in ("nyloc", "washer")}
    other_counts = {lab: 0 for lab, _ in OTHER_KINDS}
    for r in rows:
        f = r["fastener"]
        k = family(f)
        q = int(r["qty_on_robot"])
        ql = int(r["qty_legged"])
        m = float(r["mass_g_each"])
        d = fam[k]
        d["rows"] += 1
        d["qty"] += q
        d["legged"] += ql
        d["g_all"] += q * m
        d["g_legged"] += ql * m
        for i, o in enumerate(ORDERS):
            d["orders"][i] += int(r[o])
        for ck, each in (("nyloc", nylocs_each(f)), ("washer", washers_each(f))):
            if each:
                comp[ck]["qty"] += each * q
                comp[ck]["legged"] += each * ql
                for i, o in enumerate(ORDERS):
                    comp[ck]["orders"][i] += each * int(r[o])
        if k == "other":
            hits = [lab for lab, test in OTHER_KINDS if test(f)]
            assert len(hits) == 1, (f, hits)
            other_counts[hits[0]] += q

    order_tot = [sum(int(r[o]) for r in rows) for o in ORDERS]
    total = sum(order_tot)
    legged = sum(int(r["qty_legged"]) for r in rows)
    g_all = sum(int(r["qty_on_robot"]) * float(r["mass_g_each"]) for r in rows)
    g_leg = sum(int(r["qty_legged"]) * float(r["mass_g_each"]) for r in rows)
    assert order_tot == [97, 294, 58, 281] and total == 730 and legged == 534, (order_tot, total, legged)
    assert round(g_leg) == round(792.4), g_leg
    assert sum(other_counts.values()) == fam["other"]["qty"]
    assert sum(d["rows"] for d in fam.values()) == 60

    # ------------------------------------------------------------------ layout (4.6 in measure; bottom notes moved to caption — m22)
    fig = plt.figure(figsize=(W, H), layout="none")
    sw = 5.5 / 72.0
    lab_x = 0.16
    cnt_l, cnt_r = 1.24, 2.66
    mas_l, mas_r = 3.02, 3.68
    col_planned, col_legged = 4.11, 4.56
    top, bot = 2.62, 0.38
    rows_fam = list(range(len(FAMILIES)))
    y_total = len(FAMILIES) + 0.18
    y_sub = len(FAMILIES) + 1.18
    y_comp = [len(FAMILIES) + 2.08, len(FAMILIES) + 3.08]
    y_lo, y_hi = y_comp[-1] + 0.55, -0.95

    def mk_axes(l, r):
        ax = fig.add_axes([l / W, bot / H, (r - l) / W, (top - bot) / H])
        ax.set_ylim(y_lo, y_hi)
        ax.grid(False)
        ax.patch.set_visible(False)
        for s in ("left", "top", "right"):
            ax.spines[s].set_visible(False)
        ax.set_yticks([])
        return ax

    axc = mk_axes(cnt_l, cnt_r)
    axc.set_xlim(0, 310)
    axc.spines["bottom"].set_bounds(0, 300)
    axc.set_xticks([0, 100, 200, 300])
    axc.set_xlabel("Pieces", labelpad=2.0)
    axm = mk_axes(mas_l, mas_r)
    axm.set_xlim(0, 600)
    axm.spines["bottom"].set_bounds(0, 600)
    axm.set_xticks([0, 300, 600])
    axm.set_xlabel("Mass (g)", labelpad=2.0)
    for ax, xs in ((axc, (100, 200, 300)), (axm, (300, 600))):
        for x in xs:
            spans = [(-0.5, len(FAMILIES) - 0.5)]
            if ax is axc:
                spans.append((y_comp[0] - 0.5, y_comp[-1] + 0.5))
            for y0, y1 in spans:
                ax.plot([x, x], [y0, y1], color=C.GRID, lw=C.LW["grid"], ls=(0, tk.GRID_DASH), zorder=0)

    hgt = 0.64
    to_fig = fig.transFigure.inverted()

    def yfig(y: float) -> float:
        return to_fig.transform(axc.transData.transform((0, y)))[1]

    def xfig_c(x: float) -> float:
        return to_fig.transform(axc.transData.transform((x, 0)))[0]

    def stack(ax, y, orders, tones=ORDER_TONES):
        left = 0
        for i, n in enumerate(orders):
            if n:
                # Avoid white hairline barcode borders on narrow (< 8 piece) segments (m22)
                lw_seg = 0.45 if n >= 8 else 0.0
                ax.barh(y, n, left=left, height=hgt, color=tones[i], edgecolor=C.PAPER_WHITE, lw=lw_seg, zorder=2)
            left += n
        return left

    fs = C.FS["tick"]
    printed = []
    ko_texts = []
    for y, (k, label, swatch) in zip(rows_fam, FAMILIES):
        d = fam[k]
        yf = yfig(y)
        fig.add_artist(Rectangle(((lab_x - sw - 0.045) / W, yf - sw / 2 / H), sw / W, sw / H,
                                 transform=fig.transFigure, facecolor=swatch, edgecolor="none"))
        fig.text(lab_x / W, yf, label, ha="left", va="center", fontsize=fs, color=C.INK)
        end = stack(axc, y, d["orders"])
        assert end == d["qty"]
        ko_texts.append(axc.text(end + 6, y, f"{d['qty']}", ha="left", va="center", fontsize=fs, color=C.INK))
        axm.barh(y, d["g_all"], height=hgt, color=PLANNED_FILL, edgecolor=C.HAIR, lw=C.LW["leader"], zorder=2)
        axm.barh(y, d["g_legged"], height=hgt * 0.56, color=LEGGED_FILL, lw=0, zorder=3)
        fig.text(col_planned / W, yf, f"{d['g_all']:.0f}", ha="right", va="center", fontsize=fs, color=C.SLATEDEEP)
        fig.text(col_legged / W, yf, f"{d['g_legged']:.0f}", ha="right", va="center", fontsize=fs, color=C.INK)
        printed.append({"text": f"{label}: {d['qty']} pieces; {d['g_all']:.0f} g planned, {d['g_legged']:.0f} g legged",
                        "rows": d["rows"], "by_order": d["orders"], "qty_legged": d["legged"],
                        "mass_g_planned": round(d["g_all"], 2), "mass_g_legged": round(d["g_legged"], 2),
                        "provenance": "committed-code",
                        "anchor": "cad/out/fasteners.csv (columns fastener, qty_on_robot, order_1..order_4, "
                                  "mass_g_each, qty_legged), grouped by leading standard"})

    # total row
    y_rule = yfig(len(FAMILIES) - 0.5 + 0.12)
    fig.add_artist(Line2D([0.04 / W, 4.56 / W], [y_rule, y_rule], transform=fig.transFigure,
                          color=C.HAIR, lw=C.LW["leader"]))
    yt = yfig(y_total)
    fig.text(lab_x / W, yt, "All 60 rows", ha="left", va="center", fontsize=fs, color=C.INK, fontweight="bold")
    tot_txt = f"{total} total ({legged} legged)"
    fig.text(xfig_c(0), yt, tot_txt, ha="left", va="center", fontsize=fs, color=C.INK, fontweight="bold")
    fig.text(col_planned / W, yt, f"{g_all:.0f}", ha="right", va="center", fontsize=fs, color=C.INK,
             fontweight="bold")
    fig.text(col_legged / W, yt, f"{g_leg:.0f}", ha="right", va="center", fontsize=fs, color=C.INK,
             fontweight="bold")
    printed += [
        {"text": tot_txt, "provenance": "committed-code",
         "anchor": "cad/out/fasteners.csv sums; vol2-tk1-humanoid/p05-tk1-cad-vdi2230/sections/03_mechanical_architecture.tex"},
        {"text": f"{g_all:.0f} g planned (all {total} pieces)", "value_g": round(g_all, 2), "provenance": "committed-code",
         "anchor": "cad/out/fasteners.csv: sum of qty_on_robot x mass_g_each"},
        {"text": f"{g_leg:.0f} g legged", "value_g": round(g_leg, 2), "provenance": "committed-code",
         "anchor": "cad/out/fasteners.csv: sum of qty_legged x mass_g_each (792.16 g); tools/mass_table.csv row "
                   "'fasteners [every link]' 792.4 g; both print as 792 g"},
    ]

    # companion parts named inside screw rows (secondary bars, pre-blended opaque tints)
    ys = yfig(y_sub)
    fig.text(0.04 / W, ys, "Named in screw rows (outside 730):", ha="left", va="center", fontsize=fs, color=C.SLATE)
    for y, (ck, label) in zip(y_comp, (("nyloc", "Nyloc nuts"), ("washer", "DIN 125 washers"))):
        d = comp[ck]
        yf = yfig(y)
        fig.text(lab_x / W, yf, label, ha="left", va="center", fontsize=fs, color=C.SLATEDEEP)
        end = stack(axc, y, d["orders"], tones=ORDER_TONES_TINT)
        ko_texts.append(axc.text(end + 6, y, f"{d['qty']}", ha="left", va="center", fontsize=fs, color=C.SLATEDEEP))
        fig.text(col_legged / W, yf, "mass in screw rows", ha="right", va="center", fontsize=fs, color=C.SLATE)
        printed.append({"text": f"{label}: {d['qty']}", "by_order": d["orders"], "qty_legged": d["legged"],
                        "provenance": "committed-code",
                        "anchor": "cad/out/fasteners.csv fastener text: 'nyloc nut' = 1 per piece; "
                                  "'DIN 125 washer' = 1, 'two DIN 125 washers' = 2 per piece"})

    # Direct order labels above row 0 segments (replaces O1-O4 legend row — M7)
    leaders = []
    o_row0 = fam["iso10642"]["orders"]
    left_c = 0
    for idx_o, n_o in enumerate(o_row0):
        mid_o = left_c + n_o / 2.0
        left_c += n_o
        ann_o = axc.annotate(
            f"O{idx_o + 1}",
            xy=(mid_o, -hgt / 2.0),
            xytext=(mid_o, -0.82),
            ha="center",
            va="center",
            fontsize=fs,
            color=C.INK,
            arrowprops=dict(arrowstyle="-", color=C.SLATEDEEP, lw=C.LW["leader"], shrinkA=1.0, shrinkB=1.0),
            annotation_clip=False,
        )
        leaders.append(ann_o)

    # Direct mass-bar labels in the open areas of the mass axes (replaces Plan/Leg swatch legend — M7, m22)
    ann_plan = axm.annotate(
        "Planned",
        xy=(fam["iso4762"]["g_all"] * 0.82, 1 + hgt / 2.0),
        xytext=(150, 2.25),
        ha="left",
        va="center",
        fontsize=fs,
        color=C.INK,
        arrowprops=dict(arrowstyle="-", color=C.SLATEDEEP, lw=C.LW["leader"], shrinkA=1.5, shrinkB=1.0),
        annotation_clip=False,
    )
    ann_leg = axm.annotate(
        "Legged\nbuild",
        xy=(fam["other"]["g_legged"] * 0.75, 6 - hgt * 0.28),
        xytext=(160, 4.65),
        ha="left",
        va="center",
        fontsize=fs,
        color=C.INK,
        linespacing=1.10,
        arrowprops=dict(arrowstyle="-", color=C.SLATEDEEP, lw=C.LW["leader"], shrinkA=1.5, shrinkB=1.0),
        annotation_clip=False,
    )
    leaders.extend([ann_plan, ann_leg])

    # Clean numeric column headers only (no legend swatches; consistent Planned/Legged wording)
    yh_in = top + 0.08
    yh = yh_in / H
    fig.text(col_planned / W, yh, "Planned", ha="right", va="center", fontsize=fs, color=C.SLATE)
    fig.text(col_legged / W, yh, "Legged", ha="right", va="center", fontsize=fs, color=C.SLATE)
    y_span = yh_in + 0.15
    fig.text(((col_planned - 0.36 + col_legged) / 2) / W, y_span / H, "Mass (g)", ha="center", va="center",
             fontsize=fs, color=C.SLATE)
    fig.add_artist(Line2D([(col_planned - 0.36) / W, col_legged / W], [(y_span - 0.07) / H] * 2,
                          transform=fig.transFigure, color=C.HAIR, lw=C.LW["leader"]))

    lprobs = C.leader_clearance_problems(fig, leaders, pad_text_pt=1.5)
    if lprobs:
        raise C.FigureAuditError("; ".join(lprobs))

    # Knock out muted grid lines behind count labels and Planned/Legged labels (Opus M006)
    fig.canvas.draw()
    C.knockout(ko_texts + [ann_plan, ann_leg], pad_pt=1.2)

    paths = C.save(fig, STEM, dpi=300)
    src = [
        {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "cad/out/fasteners.csv", "sha256": C.sha256(path),
         "role": "fastener rows, order split, mass per piece, legged quantity (frozen copy, byte-identical)"},
        C.paper_source(path, "frozen input"),
        C.paper_source(C.PAPER / "sections" / "03_mechanical_architecture.tex", "cross-check of 730 / 97-294-58-281 / 534"),
    ]
    side = C.base_sidecar(
        STEM, "data figure: stacked bar census (4.6 in measure, direct labels, zero vector alpha)", W, H, 300,
        "fig09_fastener_census.py", src, printed,
        notes=[
            "Set at 4.6 in text measure with direct O1-O4 and Planned/Legged build labels (no legend row, M7/m22).",
            "Families are the leading standard in the fastener text; bottom explanatory notes moved to the caption (m22).",
            "Legged mass from CSV rows is 792.16 g vs 792.4 g in tools/mass_table.csv; both print as 792 g.",
        ])
    C.write_sidecar(STEM, side)
    print("wrote", [C.rel(p) for p in paths])
    plt.close(fig)
    gc.collect()


if __name__ == "__main__":
    main()
