"""Fig. 6: mesh refinement of the landing gap loss, front-left carrier (a) and front hip block (b).

Plots the capstan gap loss under the landing load (mm; the paper text calls it landing deflection,
dog1 calls it gap loss, and Fig. 7 uses the same axis name) from figures/data/fig06_refinement.csv
against element size h
on a reversed axis (x = -h, so finer meshes sit to the right). Hex counts and the 0.800 mm gate
(0.80 x CAPSTAN_RUNNING_GAP: cad/build_carrier.py:2134, cad/build_hip.py:1835, cad/parameters.py:157)
come from figures/data/extract_summary.json. Colour and dash give the
boundary condition, marker shape the location (circle bearing seat, square back wall, triangle
hip upper inboard), filled markers the gated A+ winding family and hollow markers all4. At
h = 4/3 mm the three coupled bearing-seat cases are reported only as one range (0.561-0.570 mm),
so (a) draws them as an envelope ending at that range and never as single values. Open diamonds
in (b) are the h = 2.0 mm values times the 1.05 discretization factor (cad/build_hip.py:1836).
Markers that would overprint are shifted sideways by a few points; the shift is constant per
series.
"""
import sys

sys.dont_write_bytecode = True
import _common as C  # noqa: E402

from matplotlib.patches import Polygon  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter  # noqa: E402

STEM = "fig06_refinement"
FIG_W, FIG_H = 6.5, 3.0
BOX_A = (0.50, 0.50, 1.50, 2.27)   # axes boxes in inches: left, bottom, width, height
BOX_B = (3.12, 0.50, 2.53, 2.27)
YLIM = (0.54, 0.85)
H43 = 1.333333                     # h = 4/3 mm as stored in the CSV
BC_COLOUR = {"static_pinned": "amber", "coupled_series": "green",
             "coupled_clamped": "cobalt", "coupled_elast20k": "sky"}
MARKER = {"bearing_seat": ("o", 4.5), "back_wall": ("s", 4.0),
          "upper_inboard_bolt_only": ("^", 5.0)}
R_STOP = 3.0                       # leaders stop this far (pt) from a marker centre
LABEL_GAP = 12.0                   # direct-label column, pt right of the finest level

# Panel (a): family, location, boundary condition, label, sideways shift (pt).
A_LINES = (
    ("A+", "bearing_seat", "static_pinned", "seat, pinned", -3.0),
    ("A+", "back_wall", "coupled_series", "wall, series", 3.0),
    ("A+", "back_wall", "static_pinned", "wall, pinned", 3.0),
    ("all4", "bearing_seat", "static_pinned", "all4 seat, pinned", -3.0),
    ("all4", "back_wall", "coupled_series", "all4 wall, series", 3.0),
)
A_COUPLED = (("coupled_clamped", -6.0), ("coupled_elast20k", 0.0), ("coupled_series", 6.0))
# Panel (b): family, boundary condition, label, sideways shift (pt).
B_LINES = (
    ("A+", "static_pinned", "pinned", -3.0),
    ("A+", "coupled_clamped", "clamped", 3.0),
    ("A+", "coupled_elast20k", "elast20k", 3.0),
    ("A+", "coupled_series", "series", -3.0),
    ("all4", "static_pinned", "all4 pinned", -3.0),
    ("all4", "coupled_clamped", "all4 clamped", 3.0),
    ("all4", "coupled_elast20k", "all4 elast20k", 3.0),
)
DIAMOND_SHIFT = -17.0              # factor-1.05 diamonds sit left of the h = 2.0 mm column


def load():
    vals = {}
    rows = C.read_csv(C.DATA_DIR / "fig06_refinement.csv")
    for r in rows:
        key = (r["panel"], r["family"], r["location"], r["bc"], r["kind"])
        h = float(r["h_mm"])
        assert h not in vals.setdefault(key, {}), key
        vals[key][h] = float(r["value_mm"])
    assert len(rows) == 40
    return vals


def x_limits(box, d0, d1, m_left, m_right):
    """xlim that leaves m_left / m_right points outside the data range, and the pt-per-unit scale."""
    s = (box[2] * 72.0 - m_left - m_right) / (d1 - d0)
    return (d0 - m_left / s, d1 + m_right / s), s


def place(fig, ax, box):
    ax.set_position([box[0] / FIG_W, box[1] / FIG_H, box[2] / FIG_W, box[3] / FIG_H])
    # The axes background patch has edgecolor 'none', which the PDF backend writes as a zero
    # stroke opacity (/CA 0) that C.save rejects; hiding it lets the white figure show through.
    ax.patch.set_visible(False)


def series(ax, xs, ys, colour, marker, size, hollow, zorder=3.0, line=True):
    P, LW = C.P, C.LW
    return ax.plot(xs, ys, color=P[colour], lw=LW["data"] if line else 0.0,
                   ls=C.tk.linestyle_for(colour) if line else "none",
                   marker=marker, markersize=size,
                   markerfacecolor=P["paper"] if hollow else P[colour],
                   markeredgecolor=P[colour], markeredgewidth=1.0 if hollow else 0.6,
                   zorder=zorder, clip_on=False)[0]


def label_column(ax, items, fontsize):
    """Direct labels in one aligned column LABEL_GAP pt right of the finest mesh level.

    items: (x_col, x_mark, y, text). Vertical positions come from tk.spread_labels (at least
    1.2 x fontsize apart); a moved label gets a 0.4 pt slatedeep leader that stops at the marker
    edge, as in tk.direct_label_lines. The column is aligned although markers are shifted.
    """
    P, LW = C.P, C.LW
    fig = ax.figure
    fig.draw_without_rendering()
    k = 72.0 / fig.dpi
    ys = [float(ax.transData.transform((xm, y))[1]) * k for (_xc, xm, y, _t) in items]
    placed = C.tk.spread_labels(ys, 1.2 * fontsize)
    for (xc, xm, y, text), y_pt, p in zip(items, ys, placed):
        shift = float(ax.transData.transform((xc, y))[0] - ax.transData.transform((xm, y))[0]) * k
        dy = p - y_pt
        arrow = None
        if abs(dy) > 1.0:
            arrow = dict(arrowstyle="-", color=P["slatedeep"], lw=LW["leader"], shrinkA=1.0,
                         shrinkB=R_STOP, relpos=(0.0, 0.5))
        ax.annotate(text, xy=(xm, y), xycoords="data", xytext=(LABEL_GAP + shift, dy),
                    textcoords="offset points", ha="left", va="center", fontsize=fontsize,
                    color=P["ink"], arrowprops=arrow, annotation_clip=False)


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


def mesh_axis(ax, levels, names, hexes):
    P, FS = C.P, C.FS
    ax.xaxis.set_major_locator(FixedLocator([-h for h in levels]))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: names[min(
        range(len(levels)), key=lambda i: abs(-levels[i] - v))]))
    for h, n in zip(levels, hexes):
        ax.annotate("%s hex" % C.num(n), xy=(-h, 0.0), xycoords=ax.get_xaxis_transform(),
                    xytext=(0.0, -15.0), textcoords="offset points", ha="center", va="top",
                    fontsize=FS["tick"], color=P["slate"], annotation_clip=False)
    ax.set_xlabel("Element size h (mm)", labelpad=11.0)


def main():
    vals = load()
    summ = C.read_json(C.DATA_DIR / "extract_summary.json")["fig06"]
    gate = float(summ["gate_mm"])
    carrier_hex = (summ["carrier_hex"]["h2.0"], summ["carrier_hex"]["h4/3"])
    hip_hex = (summ["hip_hex"]["h2.0"], summ["hip_hex"]["h1.5"], summ["hip_hex"]["h1.25"])

    C.style()
    P, LW, FS, tk = C.P, C.LW, C.FS, C.tk
    fig, (ax_a, ax_b) = tk.tk_figure(width="wide", height=FIG_H, ncols=2, sharey=True,
                                     layout="none")
    place(fig, ax_a, BOX_A)
    place(fig, ax_b, BOX_B)
    for ax in (ax_a, ax_b):
        ax.set_ylim(*YLIM)
        ax.axhline(gate, color=P["vermilion"], lw=LW["axis"] + 0.2,
                   ls=tk.linestyle_for("vermilion"), zorder=1.5)
    ax_a.yaxis.set_major_locator(FixedLocator([0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85]))
    ax_a.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: "%.2f" % v))
    ax_a.set_ylabel("Capstan gap loss (mm)")

    # ---------------------------------------------------------------- (a) carrier, 2 levels
    lim, s = x_limits(BOX_A, -2.0, -H43, 12.0, 8.0)
    ax_a.set_xlim(*lim)
    items = []
    for fam, loc, bc, text, shift in A_LINES:
        d = vals[("a", fam, loc, bc, "point")]
        assert sorted(d) == [H43, 2.0], (fam, loc, bc)
        xs = [-2.0 + shift / s, -H43 + shift / s]
        mk, ms = MARKER[loc]
        series(ax_a, xs, [d[2.0], d[H43]], BC_COLOUR[bc], mk, ms, fam == "all4")
        items.append((-H43, xs[1], d[H43], text))
    # Coupled bearing-seat cases: single values at h = 2.0 mm, one reported range at 4/3 mm.
    lo = vals[("a", "A+", "bearing_seat", "coupled_range", "range_lo")]
    hi = vals[("a", "A+", "bearing_seat", "coupled_range", "range_hi")]
    assert list(lo) == [H43] and list(hi) == [H43]
    top = []
    for bc, shift in A_COUPLED:
        d = vals[("a", "A+", "bearing_seat", bc, "point")]
        assert list(d) == [2.0], bc   # no single 4/3 mm value exists for these cases
        top.append(d[2.0])
        mk, ms = MARKER["bearing_seat"]
        series(ax_a, [-2.0 + shift / s], [d[2.0]], BC_COLOUR[bc], mk, ms, False, zorder=3.5,
               line=False)
    env = [(-2.0, min(top)), (-2.0, max(top)), (-H43, hi[H43]), (-H43, lo[H43])]
    ax_a.add_patch(Polygon(env, closed=True, facecolor=P["hair"], edgecolor=P["hair"],
                           lw=LW["grid"], zorder=1.2))
    ax_a.plot([-H43, -H43], [lo[H43], hi[H43]], color=P["slatedeep"], lw=LW["data"] + 0.4,
              ls="-", solid_capstyle="butt", zorder=3)
    items.append((-H43, -H43, 0.5 * (lo[H43] + hi[H43]), "seat, coupled BCs"))
    mesh_axis(ax_a, (2.0, H43), ("2.0", "4/3"), carrier_hex)
    ax_a.annotate("%.3f mm gate" % gate, xy=(1.0, gate), xycoords=ax_a.get_yaxis_transform(),
                  xytext=(-2.0, 2.5), textcoords="offset points", ha="right", va="bottom",
                  fontsize=FS["tick"], color=P["slatedeep"])

    # ---------------------------------------------------------------- (b) hip, 3 levels
    lim, s = x_limits(BOX_B, -2.0, -1.25, 26.0, 8.0)
    ax_b.set_xlim(*lim)
    items_b = []
    shift_of = {}
    for fam, bc, text, shift in B_LINES:
        d = vals[("b", fam, "upper_inboard_bolt_only", bc, "point")]
        assert sorted(d) == [1.25, 1.5, 2.0], (fam, bc)
        hs = (2.0, 1.5, 1.25)
        xs = [-h + shift / s for h in hs]
        mk, ms = MARKER["upper_inboard_bolt_only"]
        series(ax_b, xs, [d[h] for h in hs], BC_COLOUR[bc], mk, ms, fam == "all4")
        items_b.append((-1.25, xs[-1], d[1.25], text))
        if fam == "A+":
            shift_of[bc] = shift
    fac = []
    for bc, shift in shift_of.items():
        f = vals[("b", "A+", "upper_inboard_bolt_only", bc, "factor105")]
        base = vals[("b", "A+", "upper_inboard_bolt_only", bc, "point")][2.0]
        assert list(f) == [2.0] and abs(f[2.0] - 1.05 * base) < 6e-4, bc
        x = -2.0 + (shift + DIAMOND_SHIFT) / s
        ax_b.plot([x], [f[2.0]], ls="none", marker="D", markersize=3.8,
                  markerfacecolor=P["paper"], markeredgecolor=P["slate"], markeredgewidth=1.0,
                  zorder=3.2, clip_on=False)
        fac.append((f[2.0], x))
    mesh_axis(ax_b, (2.0, 1.5, 1.25), ("2.0", "1.5", "1.25"), hip_hex)
    y_low, x_low = min(fac)
    pt_per_mm = BOX_B[3] * 72.0 / (YLIM[1] - YLIM[0])
    tk.tk_annotate(ax_b, "h = 2.0 mm values \u00d7 1.05", (x_low, y_low - R_STOP / pt_per_mm),
                   offset=(17.0, -30.0), dot=False, fontsize=FS["tick"])
    ax_b.annotate("Filled: A+ winding (gated)\nHollow: all4 (unconstrained)",
                  xy=(1.0, YLIM[0]), xycoords=ax_b.get_yaxis_transform(), xytext=(-2.0, 4.0),
                  textcoords="offset points", ha="right", va="bottom", fontsize=FS["tick"],
                  color=P["slate"], linespacing=1.15)

    label_column(ax_a, items, FS["tick"])
    label_column(ax_b, items_b, FS["tick"])
    tk.tk_panel_label(ax_a, "a")
    tk.tk_panel_label(ax_b, "b")
    check_inside(fig)
    C.save(fig, STEM, dpi=300)


if __name__ == "__main__":
    main()
