"""Fig. 9: the open design holds, encoded as strict expected failures.

Left: demand-to-capacity ratio of each numeric hold in figures/data/fig09_holds.csv (ratio =
demand / capacity, so the DE-Goodman rows plot 1.5 / SF), grouped as in the CSV. Each bar is
light grey up to the unity line and cobalt beyond it, and the CSV's three-decimal ratio label is
printed at the bar end. The group column gives the quantity that is fixed within each group.
Right: the non-numeric holds of figures/data/fig09_side.csv as plain text; the three D47
rope-travel tests share one entry.
"""
import sys

sys.dont_write_bytecode = True
import _common as C  # noqa: E402

import matplotlib.transforms as mtransforms  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402

STEM = "fig09_open_holds"
FIG_W, FIG_H = 6.5, 3.2
BOX = (2.36, 0.42, 2.00, 2.60)     # axes box in inches: left, bottom, width, height
XLIM = (0.0, 1.8)
PITCH, GAP, BAR = 12.0, 6.0, 7.4   # bar pitch, extra gap between groups, bar height (pt)
GROUP_X_IN = 0.06                  # left edge of the group column
SIDE_X_IN = 4.66                   # left edge of the non-numeric column
LINE = 8.6                         # text line pitch (pt)
ENTRY_GAP = 11.0                   # extra space between side-column entries (pt)

# CSV group: display name, the column that is fixed within the group, its display format and
# decimal places. Numbers are written as siunitx prints them in the body text (C.num): four-digit
# values are not grouped (1461.2, 2200).
GROUPS = {
    "6801 static load": ("6801 static load", "demand", ("demand {} N", 1)),
    "M4 splice bolt tension": ("M4 splice bolt tension", "capacity", ("preload {} N", 0)),
    "DE-Goodman fatigue (1.5/SF)": ("DE-Goodman fatigue", "demand", ("required SF {}", 1)),
    "Fuse lead length": ("Fuse lead length", "capacity", ("target {} mm", 0)),
    "Washer-pads-only elastic core": ("Elastic core", "capacity", ("limit {} mm", 3)),
    "BOM total": ("BOM total", "capacity", ("budget USD {}", 0)),
}
# CSV item: display label.
ITEMS = {
    "SKF 915 N": "SKF C\u2080 915 N",
    "NSK 1,040 N": "NSK C\u2080 1040 N",
    "Enduro 1,272 N": "Enduro C\u2080 1272 N",
    "outer-edge pivot": "outer-edge pivot",
    "lip-centroid pivot": "lip-centroid pivot",
    "304 SS M3 tap, bonded": "304 SS M3 tap, bonded",
    "52100 shaft": "52100 shaft",
    "adapter to fuse": "adapter to fuse",
    "h = 2.0 mm": "pads only, h = 2.0 mm",
    "h = 2.5 mm": "pads only, h = 2.5 mm",
    "as bought": "as bought",
    "with Pi 4 replacement": "Pi 4 replacement",
}
# Non-numeric holds: (CSV hold names, CSV detail, display title, display lines). The display
# lines restate the CSV detail; the D47 core is the 6.5 mm axial groove (5 wraps x 1.3 mm).
SIDE = (
    (("D47 rope travel (abad)", "D47 rope travel (joint a)", "D47 rope travel (joint b)"),
     "6.5 mm core holds the 5 wraps but no travel",
     "D47 rope travel, 3 tests",
     ("ab/ad, joint a and joint b: the 6.5 mm", "core (5 \u00d7 1.3 mm) holds the 5 wraps",
      "but leaves no travel")),
    (("Assembly catch-22",),
     "motor-first and drum-first assembly both blocked",
     "Assembly catch-22",
     ("motor-first and drum-first assembly", "both blocked")),
    (("Path (a) static overload",),
     "693ZZ / motor bearing C0 and M3 pin exceeded under D50 landing",
     "Path (a) static overload",
     ("693ZZ / motor bearing C\u2080 and M3 pin", "exceeded under D50 landing")),
    (("D55 rim-corner crossing",),
     "rope surface crosses the rim's inner corner by up to 0.195 mm",
     "D55 rim-corner crossing",
     ("rope surface crosses the rim\u2019s inner", "corner by up to 0.195 mm")),
)


def load():
    rows = C.read_csv(C.DATA_DIR / "fig09_holds.csv")
    assert len(rows) == 12
    groups = []
    for r in rows:
        if not groups or groups[-1][0] != r["group"]:
            assert r["group"] not in [g for g, _m in groups], r["group"]   # contiguous groups
            groups.append((r["group"], []))
        groups[-1][1].append(r)
        d, c, ratio = float(r["demand"]), float(r["capacity"]), float(r["ratio"])
        assert abs(d / c - ratio) < 1e-9, r["item"]
        assert abs(float(r["ratio_label"]) - ratio) <= 5e-4 + 1e-9, r["item"]
        assert ratio > 1.0, r["item"]
    assert [g for g, _m in groups] == list(GROUPS)
    assert sorted(r["item"] for r in rows) == sorted(ITEMS)

    side = C.read_csv(C.DATA_DIR / "fig09_side.csv")
    detail = {r["hold"]: r["detail"] for r in side}
    assert len(detail) == len(side) == 6
    assert sorted(detail) == sorted(h for holds, _d, _t, _l in SIDE for h in holds)
    for holds, text, _t, _l in SIDE:
        assert all(detail[h] == text for h in holds), holds
    return groups


def check_inside(fig):
    """Fail if any drawn text runs past the canvas (the PNG is written without a tight bbox)."""
    fig.draw_without_rendering()
    r = fig.canvas.get_renderer()
    texts = list(fig.texts)
    for ax in fig.axes:
        texts += list(ax.texts) + ax.get_xticklabels() + ax.get_yticklabels()
        texts += [ax.xaxis.label, ax.yaxis.label]
    for t in texts:
        if t.get_visible() and t.get_text().strip():
            b = t.get_window_extent(r)
            assert b.x0 >= 0 and b.y0 >= 0, t.get_text()
            assert b.x1 <= fig.bbox.width and b.y1 <= fig.bbox.height, t.get_text()


def main():
    groups = load()
    C.style()
    P, LW, FS, tk = C.P, C.LW, C.FS, C.tk
    fig, ax = tk.tk_figure(width="wide", height=FIG_H, layout="none")
    ax.set_position([BOX[0] / FIG_W, BOX[1] / FIG_H, BOX[2] / FIG_W, BOX[3] / FIG_H])
    # The axes background patch has edgecolor 'none', which the PDF backend writes as a zero
    # stroke opacity (/CA 0) that C.save rejects; hiding it lets the white figure show through.
    ax.patch.set_visible(False)
    ax.grid(False)

    # y is in points below the first bar, so text offsets can be written in data units.
    ys, names, k = [], [], 0
    by_y = mtransforms.blended_transform_factory(fig.transFigure, ax.transData)
    for gi, (g, members) in enumerate(groups):
        name, col, fmt = GROUPS[g]
        fixed = {float(m[col]) for m in members}
        assert len(fixed) == 1, g
        gy = []
        for m in members:
            y = -(k * PITCH + gi * GAP)
            k += 1
            ratio = float(m["ratio"])
            ax.barh(y, 1.0, left=0.0, height=BAR, color=P["hair"], edgecolor=P["hair"],
                    linewidth=0.0, zorder=2)
            ax.barh(y, ratio - 1.0, left=1.0, height=BAR, color=P["cobalt"],
                    edgecolor=P["cobalt"], linewidth=0.0, zorder=2)
            ax.annotate(m["ratio_label"], xy=(ratio, y), xytext=(3.0, 0.0),
                        textcoords="offset points", ha="left", va="center",
                        fontsize=FS["tick"], color=P["ink"])
            ys.append(y)
            names.append(ITEMS[m["item"]])
            gy.append(y)
        yc = 0.5 * (gy[0] + gy[-1])
        ax.text(GROUP_X_IN / FIG_W, yc + 0.5 * LINE, name, transform=by_y, ha="left",
                va="center", fontsize=FS["tick"], color=P["ink"])
        ax.text(GROUP_X_IN / FIG_W, yc - 0.5 * LINE, fmt[0].format(C.num(fixed.pop(), fmt[1])), transform=by_y,
                ha="left", va="center", fontsize=FS["tick"], color=P["slate"])

    span = BOX[3] * 72.0
    content = (ys[0] - ys[-1]) + PITCH
    pad = 0.5 * (span - content)
    assert pad > 0.0
    ax.set_ylim(ys[-1] - 0.5 * PITCH - pad, ys[0] + 0.5 * PITCH + pad)
    ax.set_xlim(*XLIM)
    ax.yaxis.set_major_locator(FixedLocator(ys))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_yticklabels(names)
    ax.tick_params(axis="y", length=0.0, pad=4.0)
    ax.xaxis.set_major_locator(FixedLocator([0.0, 0.5, 1.0, 1.5]))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: "0" if v == 0 else "%.1f" % v))
    ax.set_xlabel("Demand-to-capacity ratio")

    ax.axvline(1.0, color=P["vermilion"], lw=LW["axis"] + 0.2, ls=tk.linestyle_for("vermilion"),
               zorder=3)
    ax.annotate("demand = capacity", xy=(1.0, 1.0), xycoords=ax.get_xaxis_transform(),
                xytext=(0.0, 3.0), textcoords="offset points", ha="center", va="bottom",
                fontsize=FS["tick"], color=P["slatedeep"])

    # Non-numeric holds, plain text in a right-hand column.
    top = ax.get_ylim()[1]
    ax.annotate("Non-numeric holds", xy=(SIDE_X_IN / FIG_W, top), xycoords=by_y,
                xytext=(0.0, 3.0), textcoords="offset points", ha="left", va="bottom",
                fontsize=FS["label"], color=P["ink"])
    y = ys[0]
    for _holds, _text, title, lines in SIDE:
        ax.text(SIDE_X_IN / FIG_W, y, title, transform=by_y, ha="left", va="center",
                fontsize=FS["tick"], color=P["ink"])
        for line in lines:
            y -= LINE
            ax.text(SIDE_X_IN / FIG_W, y, line, transform=by_y, ha="left", va="center",
                    fontsize=FS["tick"], color=P["slate"])
        y -= LINE + ENTRY_GAP

    check_inside(fig)
    C.save(fig, STEM, dpi=300)


if __name__ == "__main__":
    main()
