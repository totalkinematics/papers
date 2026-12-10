"""Fig. 7: bore-slip sensitivity of the Drum B capstan gap loss, h = 2.0 mm (a) and h = 4/3 mm (b).

Plots the capstan gap loss (mm) from figures/data/fig07_bore_slip.csv against the modeled bore
clearance c (mm). Only rows with plotted = 1 are drawn; the recomputed bearing-seat value at
c = 0.025 mm, h = 2.0 mm (plotted = 0) is left out. Series with three documented values are
joined; the bearing-seat static_pinned series has documented endpoints only and is drawn as
markers with no line. The 0.800 mm gate and the hex counts come from
figures/data/extract_summary.json. The encoding follows Fig. 6: colour and dash give the boundary
condition (amber pinned, green series) and marker shape the location (square back wall, circle
bearing seat). Both panels share the y axis, so the gate margins compare directly.
"""
import sys

sys.dont_write_bytecode = True
import _common as C  # noqa: E402

import matplotlib  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter  # noqa: E402

STEM = "fig07_bore_slip"
FIG_W, FIG_H = 6.5, 2.6
BOX_A = (0.56, 0.46, 2.80, 1.86)   # axes boxes in inches: left, bottom, width, height
BOX_B = (3.66, 0.46, 2.80, 1.86)
YLIM = (0.58, 0.815)
YTICKS = (0.60, 0.65, 0.70, 0.75, 0.80)
H43 = 1.333333                     # h = 4/3 mm as stored in the CSV
C_LEVELS = (0.0, 0.025, 0.05)
BC_COLOUR = {"static_pinned": "amber", "coupled_series": "green"}
MARKER = {"bearing_seat": ("o", 4.5), "back_wall": ("s", 4.0)}
NAMES = {("back_wall", "static_pinned"): "Back wall, pinned",
         ("bearing_seat", "static_pinned"): "Bearing seat, pinned",
         ("bearing_seat", "coupled_series"): "Bearing seat, series"}
COL_W = 80.0                       # pt left of c = 0 kept free for the label column
M_RIGHT = 12.0                     # pt right of c = 0.05 inside the axes
GAP = 6.0                          # pt from a label's right end to the c = 0 marker centre
PANELS = (("a", 2.0, "2.0"), ("b", H43, "4/3"))


def load():
    """{panel: {(location, bc): {c: value}}} for plotted rows; also the rows left out."""
    out, skipped = {}, []
    for r in C.read_csv(C.DATA_DIR / "fig07_bore_slip.csv"):
        assert r["drum"] == "B", r
        if r["plotted"] != "1":
            skipped.append(r)
            continue
        key = (r["location"], r["bc"])
        d = out.setdefault(r["panel"], {}).setdefault(key, {})
        c = float(r["c_mm"])
        assert c not in d, r
        d[c] = float(r["value_mm"])
    return out, skipped


def x_limits(box, d0, d1, m_left, m_right):
    """xlim that leaves m_left / m_right points outside the data range, and the pt-per-mm scale."""
    s = (box[2] * 72.0 - m_left - m_right) / (d1 - d0)
    return (d0 - m_left / s, d1 + m_right / s), s


def place(fig, ax, box):
    ax.set_position([box[0] / FIG_W, box[1] / FIG_H, box[2] / FIG_W, box[3] / FIG_H])
    # The axes background patch has edgecolor 'none', which the PDF backend writes as a zero
    # stroke opacity (/CA 0) that C.save rejects; hiding it lets the white figure show through.
    ax.patch.set_visible(False)


def label_column(ax, items, k_y):
    """Right-aligned labels GAP pt left of c = 0, spread at least 1.15 x 7 pt apart.

    items: (y, text, colour, r_stop). A label moved by more than 1.5 pt gets a 0.4 pt slatedeep
    leader that stops r_stop pt from the marker centre (no leader when r_stop is None)."""
    P, LW, FS = C.P, C.LW, C.FS
    ys = [(y - YLIM[0]) * k_y for (y, _t, _c, _r) in items]
    placed = C.tk.spread_labels(ys, 1.15 * FS["tick"])
    for (y, text, colour, r_stop), y_pt, p in zip(items, ys, placed):
        dy = p - y_pt
        arrow = None
        if r_stop is not None and abs(dy) > 1.5:
            arrow = dict(arrowstyle="-", color=P["slatedeep"], lw=LW["leader"], shrinkA=1.0,
                         shrinkB=r_stop, relpos=(1.0, 0.5))
        ax.annotate(text, xy=(0.0, y), xycoords="data", xytext=(-GAP, dy),
                    textcoords="offset points", ha="right", va="center", fontsize=FS["tick"],
                    color=P[colour], arrowprops=arrow, annotation_clip=False)


def callout(ax, text, xy, offset, r_stop):
    """House callout (0.4 pt slatedeep leader at a house angle, ink text) that stops at the
    marker edge instead of drawing a dot on the marker."""
    P, LW, FS = C.P, C.LW, C.FS
    dx, dy = C.tk.snap_leader(*offset)
    ha = "left" if dx >= 0 else "right"
    ax.annotate(text, xy=xy, xycoords="data", xytext=(dx, dy), textcoords="offset points",
                ha=ha, va="center", fontsize=FS["tick"], color=P["ink"],
                arrowprops=dict(arrowstyle="-", color=P["slatedeep"], lw=LW["leader"],
                                shrinkA=1.5, shrinkB=r_stop,
                                relpos=(0.0 if ha == "left" else 1.0, 0.5)),
                annotation_clip=False)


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
    for ax in fig.axes:   # data-anchored labels stay right of the y axis
        left = ax.get_window_extent(r).x0
        for t in ax.texts:
            if getattr(t, "xycoords", None) == "data":
                assert t.get_window_extent(r).x0 >= left + 2.0, t.get_text()


def main():
    data, skipped = load()
    summ = C.read_json(C.DATA_DIR / "extract_summary.json")["fig06"]
    gate = float(summ["gate_mm"])
    assert abs(gate - 0.8) < 1e-12
    hexes = {"a": int(summ["carrier_hex"]["h2.0"]), "b": int(summ["carrier_hex"]["h4/3"])}
    # The one recomputed value is not drawn; every plotted value is from the dog1 decision log.
    assert [(r["panel"], r["location"], r["bc"], r["c_mm"]) for r in skipped] == [
        ("a", "bearing_seat", "static_pinned", "0.025")]
    assert set(data["a"]) == set(NAMES)
    assert set(data["b"]) == {("back_wall", "static_pinned"), ("bearing_seat", "static_pinned")}
    for panel in data.values():
        for key, d in panel.items():
            want = [0.0, 0.05] if key == ("bearing_seat", "static_pinned") else list(C_LEVELS)
            assert sorted(d) == want, key
            assert max(d.values()) < gate, key

    C.style()
    P, LW, FS, tk = C.P, C.LW, C.FS, C.tk
    fig, axes = tk.tk_figure(width="wide", height=FIG_H, ncols=2, sharey=True, layout="none")
    k_y = BOX_A[3] * 72.0 / (YLIM[1] - YLIM[0])   # pt per mm, the same in both panels
    margin_text = {}
    for ax, box, (panel, h, h_text) in zip(axes, (BOX_A, BOX_B), PANELS):
        place(fig, ax, box)
        ax.set_ylim(*YLIM)
        lim, s = x_limits(box, 0.0, 0.05, COL_W, M_RIGHT)
        ax.set_xlim(*lim)
        series = data[panel]
        # House grid, drawn over the data range only so it never runs through the label column.
        ax.grid(False)
        rc = matplotlib.rcParams
        for yv in YTICKS:
            if abs(yv - gate) > 1e-9:
                ax.plot([0.0, lim[1]], [yv, yv], color=rc["grid.color"], lw=rc["grid.linewidth"],
                        ls=rc["grid.linestyle"], zorder=0.8)

        # Gate: starts just right of its label in the label column.
        ax.plot([-(GAP - 2.5) / s, lim[1]], [gate, gate], color=P["vermilion"],
                lw=LW["axis"] + 0.2, ls=tk.linestyle_for("vermilion"), zorder=1.5)
        items = [(gate, "%.3f mm gate" % gate, "slatedeep", None)]
        for key in sorted(series, key=lambda k: -series[k][0.0]):
            loc, bc = key
            cs = sorted(series[key])
            colour = BC_COLOUR[bc]
            mk, ms = MARKER[loc]
            joined = len(cs) == 3
            ax.plot(cs, [series[key][c] for c in cs], color=P[colour],
                    lw=LW["data"] if joined else 0.0,
                    ls=tk.linestyle_for(colour) if joined else "none",
                    marker=mk, markersize=ms, markerfacecolor=P[colour],
                    markeredgecolor=P[colour], markeredgewidth=0.6, zorder=3, clip_on=False)
            items.append((series[key][0.0], NAMES[key], "ink", 0.5 * ms + 0.8))
        label_column(ax, items, k_y)

        # Margin of the back-wall series to the gate at the largest clearance.
        v = series[("back_wall", "static_pinned")][0.05]
        um = int(round((gate - v) * 1000.0))
        margin_text[panel] = (v, um)
        offset = (-20.0, -20.0) if panel == "a" else (-13.0, 22.5)
        callout(ax, "%.3f mm, %d \u00b5m below gate" % (v, um), (0.05, v), offset,
                0.5 * MARKER["back_wall"][1] + 0.8)

        ax.xaxis.set_major_locator(FixedLocator(C_LEVELS))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda val, _p: "%g" % round(val, 4)))
        ax.set_xlabel("Modeled bore clearance c (mm)", x=(0.025 - lim[0]) / (lim[1] - lim[0]))
        tk.tk_panel_label(ax, panel)
        ax.annotate("h = %s mm mesh, %s hex" % (h_text, C.num(hexes[panel])),
                    xy=(0.0, 1.0), xycoords="axes fraction", xytext=(10.0, 6.0),
                    textcoords="offset points", ha="left", va="bottom", fontsize=FS["tick"],
                    color=P["slatedeep"], annotation_clip=False)
    assert margin_text == {"a": (0.798, 2), "b": (0.63, 170)}, margin_text

    axes[0].yaxis.set_major_locator(FixedLocator(YTICKS))
    axes[0].yaxis.set_major_formatter(FuncFormatter(lambda val, _p: "%.2f" % val))
    axes[0].set_ylabel("Capstan gap loss (mm)")
    check_inside(fig)
    C.save(fig, STEM, dpi=300)


if __name__ == "__main__":
    main()
