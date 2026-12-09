"""Figure 9: pre-tax bill of materials against the 600 USD ceiling.

Every amount is summed by the repository's own bom/total.py (load, total,
by_category) from bom/bom.csv; bom.csv and total.py are byte-identical at the
render head and at the paper pin 764b939. The estimated share follows the
rule stated in sections/03: rows whose Note starts with "Estimate", plus the
second MG996R two-pack, whose note says its price is to be treated as an
estimate. All totals are checked against the paper before drawing.
"""

import os
import sys
from collections import OrderedDict
from decimal import Decimal

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _p09_common as C  # noqa: E402

STEM = "fig09_bom_budget"
D = Decimal
TEX = {  # sections/03_system_overview.tex (BOM paragraph and caption)
    "lines": 48, "total": D("541.48"), "ceiling": D("600.00"), "headroom": D("58.52"),
    "headroom_pct": "9.8", "estimated": D("220.17"), "estimated_pct": "40.7",
    "estimate_rows": 24, "estimate_rows_total": D("205.18"), "mg996r_second_pack": D("14.99"),
    "live": D("321.31"), "live_pct": "59.3", "oos_lines": 3, "oos_total": D("12.95"),
    "categories": OrderedDict([
        ("Power", D("105.67")), ("Actuators", D("83.94")), ("Mechanical", D("77.34")),
        ("Transmission", D("72.21")), ("Electronics", D("52.67")), ("Fasteners", D("45.97")),
        ("Shipping", D("41.50")), ("Filament", D("35.99")), ("Consumables", D("26.19"))]),
}


def pct(part, whole):
    return "%.1f" % (float(part) / float(whole) * 100.0)


def compute():
    C.import_repo()
    from bom import total as T
    lines = T.load()
    grand = T.total(lines)
    cats = T.by_category(lines)
    est_rows = [ln for ln in lines if ln.note.startswith("Estimate")]
    mg = [ln for ln in lines if ln.part.startswith("MG996R")]
    if len(mg) != 1 or mg[0].qty != 2 or "second pack" not in mg[0].note \
            or "estimate" not in mg[0].note:
        raise SystemExit("MG996R second-pack rule no longer matches bom.csv")
    est = {c: D("0.00") for c in cats}
    for ln in est_rows:
        est[ln.category] += ln.total
    est[mg[0].category] += mg[0].unit_price
    oos = [ln for ln in lines if "out of stock" in ln.note.lower()]
    est_total = sum(est.values(), D("0.00"))
    checks = {
        "lines": (len(lines), TEX["lines"]), "total": (grand, TEX["total"]),
        "headroom": (T.BUDGET - grand, TEX["headroom"]), "ceiling": (T.BUDGET, TEX["ceiling"]),
        "estimated": (est_total, TEX["estimated"]), "estimate_rows": (len(est_rows), TEX["estimate_rows"]),
        "estimate_rows_total": (sum((ln.total for ln in est_rows), D("0.00")), TEX["estimate_rows_total"]),
        "mg996r_second_pack": (mg[0].unit_price, TEX["mg996r_second_pack"]),
        "live": (grand - est_total, TEX["live"]), "oos_lines": (len(oos), TEX["oos_lines"]),
        "oos_total": (sum((ln.total for ln in oos), D("0.00")), TEX["oos_total"]),
        "headroom_pct": (pct(T.BUDGET - grand, T.BUDGET), TEX["headroom_pct"]),
        "estimated_pct": (pct(est_total, grand), TEX["estimated_pct"]),
        "live_pct": (pct(grand - est_total, grand), TEX["live_pct"]),
    }
    for c, v in TEX["categories"].items():
        checks["category " + c] = (cats.get(c), v)
    bad = {k: v for k, v in checks.items() if v[0] != v[1]}
    if bad:
        raise SystemExit("BOM numbers differ from the paper: %r" % bad)
    if {ln.supplier for ln in oos} != {"Adafruit"}:
        raise SystemExit("out-of-stock lines are not all Adafruit")
    order = sorted(cats, key=lambda c: -cats[c])
    if order != list(TEX["categories"]):
        raise SystemExit("category order changed: %r" % order)
    oos_cats = sorted({ln.category for ln in oos})
    return {"lines": lines, "grand": grand, "cats": cats, "est": est, "order": order,
            "est_total": est_total, "oos": oos, "oos_cats": oos_cats, "budget": T.BUDGET}


def money(v):
    return "US$%s" % format(v, ",.2f")


def main():
    tk = C.setup_style()
    d = compute()
    pal = tk.TK_PALETTE
    W, H = tk.TEXT_WIDTH_IN, 2.18
    L, R, B = 0.16, 0.10, 0.56
    AW, AH = W - L - R, 1.56
    fig = C.manual_figure(W, H)
    ax = fig.add_axes([L / W, B / H, AW / W, AH / H])
    ax.grid(False)
    for side in ("left", "right", "top"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", left=False, labelleft=False)
    ax.set_ylim(0.0, AH)  # y data = inches above the axis line

    budget = float(d["budget"])
    grand = float(d["grand"])
    headroom = budget - grand
    # Right-hand block next to the ceiling decides the dollar scale.
    block_txt = "ceiling %s\nheadroom %s" % (money(d["budget"]), money(d["budget"] - d["grand"]))
    probe = ax.text(0, 0, block_txt, fontsize=7, linespacing=1.25)
    block_w, _ = C.text_size_in(fig, probe)
    probe.remove()
    GAP_IN = 5.0 / 72.0
    scale = (AW - block_w - GAP_IN - 0.02) / budget      # inches per dollar
    XMAX = AW / scale
    ax.set_xlim(0.0, XMAX)
    to_in = lambda x: x * scale

    y0, h = 0.86, 0.38            # main bar
    ty, th = 0.30, 0.13           # thin price-basis bar
    tones = ("#" + tk.TK_PLATE_TONES["neutral"][3], "#" + tk.TK_PLATE_TONES["neutral"][1])
    from matplotlib.patches import Rectangle
    start = 0.0
    seg = []
    for i, c in enumerate(d["order"]):
        v, e = float(d["cats"][c]), float(d["est"][c])
        ax.add_patch(Rectangle((start, y0), v, h, facecolor=tones[i % 2], edgecolor="none", zorder=2))
        if e > 0:
            ax.add_patch(Rectangle((start + v - e, y0), e, h, facecolor="none", edgecolor="none",
                                   hatch="//////", hatchcolor=tk.SLATE, zorder=3))
        seg.append((c, start, start + v))
        start += v
    solid = dict(linestyle="-", solid_capstyle="butt")
    for _, s0, _ in seg[1:]:
        ax.plot([s0, s0], [y0, y0 + h], color="white", lw=0.9, zorder=4, **solid)

    # Category labels: odd-ranked above, even-ranked below, spread so none touch.
    # Name and amount are separate texts on fixed baselines (7 pt, 1.2 leading).
    dag = set(d["oos_cats"])
    lead = 1.2 * 7.0 / 72.0
    cap = 0.73 * 7.0 / 72.0
    desc = 0.22 * 7.0 / 72.0
    texts = {"above": [], "below": []}
    for i, (c, s0, s1) in enumerate(seg):
        where = "above" if i % 2 == 0 else "below"
        name = c + ("\u2020" if c in dag else "")
        if where == "above":
            y_val = y0 + h + 0.05 + desc
            y_name = y_val + lead
        else:
            y_name = y0 - 0.05 - cap
            y_val = y_name - lead
        cx = (s0 + s1) / 2.0
        pair = [ax.text(cx, y_name, name, ha="center", va="baseline", fontsize=7, color=tk.INK, zorder=5),
                ax.text(cx, y_val, money(d["cats"][c]), ha="center", va="baseline", fontsize=7,
                        color=tk.INK, zorder=5)]
        texts[where].append((pair, cx))
    for where, items in texts.items():
        widths = [max(C.text_size_in(fig, t)[0] for t in pair) for pair, _ in items]
        want = [to_in(x) for _, x in items]
        got = C.spread_1d(want, widths, gap=0.055, lo=-L + 0.03, hi=AW + 0.04)
        for (pair, _), g in zip(items, got):
            for t in pair:
                t.set_x(g / scale)

    # Ceiling, headroom bracket and their labels.
    ax.plot([budget, budget], [y0 - 0.04, y0 + h + 0.03], color=pal["vermilion"], lw=0.9,
            linestyle=tk.linestyle_for("vermilion"), zorder=5)
    ym = y0 + h / 2.0
    ax.plot([grand, budget], [ym, ym], color=tk.SLATEDEEP, lw=0.5, zorder=5, **solid)
    tick = 0.05
    for x in (grand, budget):
        ax.plot([x, x], [ym - tick, ym + tick], color=tk.SLATEDEEP, lw=0.5, zorder=5, **solid)
    ax.annotate(block_txt, xy=(budget, ym), xytext=(5.0, 0.0), textcoords="offset points",
                ha="left", va="center", fontsize=7, color=tk.INK, linespacing=1.25)

    # Price basis: live-checked versus estimated, hatched as above.
    live = float(d["grand"] - d["est_total"])
    ax.add_patch(Rectangle((0.0, ty), grand, th, facecolor=tones[1], edgecolor="none", zorder=2))
    ax.add_patch(Rectangle((live, ty), grand - live, th, facecolor="none", edgecolor="none",
                           hatch="//////", hatchcolor=tk.SLATE, zorder=3))
    ax.plot([live, live], [ty, ty + th], color="white", lw=0.9, zorder=4, **solid)
    ax.text(0.0, ty - 0.04, "live-checked %s (%s\u2009%%)" % (money(d["grand"] - d["est_total"]),
                                                      pct(d["grand"] - d["est_total"], d["grand"])),
            ha="left", va="top", fontsize=7, color=tk.INK)
    ax.text(live + 2.0 / 72.0 / scale, ty - 0.04, "estimated %s (%s\u2009%%)" % (
        money(d["est_total"]), pct(d["est_total"], d["grand"])),
        ha="left", va="top", fontsize=7, color=tk.INK)
    ax.annotate("total %s, %d lines" % (money(d["grand"]), len(d["lines"])), xy=(grand, ty + th / 2.0),
                xytext=(5.0, 0.0), textcoords="offset points", ha="left", va="center",
                fontsize=7, color=tk.INK)

    ax.spines["bottom"].set_bounds(0.0, budget)
    ax.set_xticks([0, 100, 200, 300, 400, 500, 600])
    ax.set_xlabel("pre-tax cost (US$)")
    ax.xaxis.set_label_coords(to_in(300.0) / AW, -0.20 / AH)
    oos_txt = "\u2020 Includes %d out-of-stock Adafruit lines (%s)." % (
        len(d["oos"]), money(sum((ln.total for ln in d["oos"]), D("0.00"))))
    fig.text(L / W, 0.05 / H, oos_txt, ha="left", va="bottom", fontsize=7, color=tk.SLATEDEEP)
    C.assert_text_inside(fig)
    paths = C.save(fig, STEM)

    # Data and provenance.
    os.makedirs(C.DATA_DIR, exist_ok=True)
    with open(os.path.join(C.DATA_DIR, "fig09_bom_categories.csv"), "w") as fh:
        fh.write("category,total_usd,estimated_usd,live_checked_usd,share_pct,out_of_stock_lines\n")
        for c in d["order"]:
            n_oos = sum(1 for ln in d["oos"] if ln.category == c)
            fh.write("%s,%s,%s,%s,%s,%d\n" % (c, d["cats"][c], d["est"][c], d["cats"][c] - d["est"][c],
                                              pct(d["cats"][c], d["grand"]), n_oos))
    prov = {
        "figure_type": "data (computed from repository BOM)",
        "sources": [C.repo_source("bom/bom.csv", note="blob identical at 764b939"),
                    C.repo_source("bom/total.py", note="load, total, by_category; blob identical at 764b939"),
                    C.paper_source("sections/03_system_overview.tex",
                                   "caption and BOM paragraph; every printed amount checked before drawing")],
        "method": ("Line totals and category subtotals from bom/total.py. Estimated share = rows whose "
                   "Note starts with 'Estimate' (24 rows) plus one unit of the MG996R two-pack line "
                   "(its note: the second pack's price is to be treated as an estimate). Out-of-stock = "
                   "notes containing 'out of stock' (all Adafruit). Hatching marks the estimated amount "
                   "of each category, drawn at the right end of its segment."),
        "numbers": [{"printed": "%s %s" % (c, money(d["cats"][c])), "class": "computed; matches tex",
                     "anchor": "sections/03_system_overview.tex (BOM paragraph)"} for c in d["order"]] + [
            {"printed": "ceiling US$600.00", "class": "repository constant", "anchor": "bom/total.py BUDGET"},
            {"printed": "headroom US$58.52", "class": "computed; matches tex",
             "anchor": "sections/03_system_overview.tex"},
            {"printed": "live-checked US$321.31 (59.3%)", "class": "computed; matches tex",
             "anchor": "sections/03_system_overview.tex"},
            {"printed": "estimated US$220.17 (40.7%)", "class": "computed; matches tex",
             "anchor": "sections/03_system_overview.tex"},
            {"printed": "total US$541.48, 48 lines", "class": "computed; matches tex",
             "anchor": "sections/03_system_overview.tex caption"},
            {"printed": "3 out-of-stock Adafruit lines (US$12.95)", "class": "computed; matches tex",
             "anchor": "sections/03_system_overview.tex caption"}],
        "data": ["figures/data/fig09_bom_categories.csv"],
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(p, C.PAPER_DIR) for p in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)
    print("ok", paths, "xmax %.1f" % XMAX)


if __name__ == "__main__":
    main()
