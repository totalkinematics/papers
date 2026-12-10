"""Fig. 8: Gauss-point stress at the bolted hip interface under mesh refinement (h = 2.0 -> 1.5 mm).

Dumbbells from figures/data/fig08_gp_stress.csv: hollow marker at h = 2.0 mm, filled marker at
h = 1.5 mm, for the raw von Mises peak, the p99.5 von Mises and the peak build-axis interlayer
tension +sigma_xx of the unbonded 12 x M4 bolt-only diagnostic case, and the raw von Mises peak
of the bonded core-footprint case (docs/decisions.md:2553). Gates are drawn only on their own
rows, from the gate rows of the same CSV: von Mises peak 30 MPa (cad/build_hip.py:1858), p99.5
15 MPa (:1859), +sigma_xx 18 MPa (:1861) and the superseded +sigma_xx 15 MPa that
tests/test_audit_20261207_cad.py:1005 still asserts. The CSV holds no gate for the bonded case,
so none is drawn on that row. Values and relative changes are printed in the right-hand column.
"""
import sys

sys.dont_write_bytecode = True
import _common as C  # noqa: E402

import matplotlib.transforms as mtransforms  # noqa: E402
from matplotlib.ticker import FixedLocator, NullLocator  # noqa: E402

STEM = "fig08_gp_stress"
FIG_W, FIG_H = 6.5, 2.6
BOX = (2.02, 0.46, 3.03, 2.04)     # axes box in inches: left, bottom, width, height
XLIM = (0.0, 32.0)
YLIM = (-0.5, 3.8)                 # row pitches
GROUP_X_IN = 0.06                  # left edge of the case column
VALUE_X_IN = 5.22                  # left edge of the value column
CHANGE_X_IN = 6.44                 # right edge of the change column
HALF = 0.36                        # gate segment half-height, in row pitches
MS = 5.0
BOLT, BONDED = "bolt_only_washer_pads", "core_footprint_bonded"
# Rows top to bottom: (metric, case, row label, y in row pitches).
ROWS = (
    ("vm_peak", BOLT, "von Mises peak", 3.4),
    ("vm_p995", BOLT, "von Mises p99.5", 2.4),
    ("sxx_max", BOLT, "+\u03c3\u2093\u2093 max", 1.4),
    ("vm_peak", BONDED, "von Mises peak", 0.0),
)
# Case column, on the first row of each case.
CASES = ((BOLT, (("bolt-only diagnostic", "ink"), ("12 \u00d7 M4, unbonded", "slate"))),
         (BONDED, (("bonded core", "ink"), ("footprint", "ink"))))


def load():
    vals, gates, old = {}, {}, {}
    for r in C.read_csv(C.DATA_DIR / "fig08_gp_stress.csv"):
        key = (r["metric"], r["case"])
        v = float(r["value_mpa"])
        if r["kind"] == "value":
            vals.setdefault(key, {})[float(r["h_mm"])] = v
        elif r["kind"] == "gate":
            gates[key] = v
        elif r["kind"] == "gate_superseded":
            old[key] = v
        else:
            raise AssertionError(r["kind"])
    assert len(vals) == 4 and all(sorted(d) == [1.5, 2.0] for d in vals.values())
    assert set(gates) == {("vm_peak", BOLT), ("vm_p995", BOLT), ("sxx_max", BOLT)}
    assert set(old) == {("sxx_max", BOLT)}
    return vals, gates, old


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
    vals, gates, old = load()
    C.style()
    P, LW, FS, tk = C.P, C.LW, C.FS, C.tk
    fig, ax = tk.tk_figure(width="wide", height=FIG_H, layout="none")
    ax.set_position([BOX[0] / FIG_W, BOX[1] / FIG_H, BOX[2] / FIG_W, BOX[3] / FIG_H])
    # The axes background patch has edgecolor 'none', which the PDF backend writes as a zero
    # stroke opacity (/CA 0) that C.save rejects; hiding it lets the white figure show through.
    ax.patch.set_visible(False)
    ax.grid(False)
    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_locator(FixedLocator([0, 5, 10, 15, 20, 25, 30]))
    ax.set_xlabel("Gauss-point stress (MPa)")
    ax.yaxis.set_major_locator(FixedLocator([r[3] for r in ROWS]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_yticklabels([r[2] for r in ROWS])
    ax.tick_params(axis="y", length=0.0, pad=6.0)

    def gate_line(x, y, colour, text, side, text_colour):
        ax.plot([x, x], [y - HALF, y + HALF], color=P[colour], lw=LW["axis"] + 0.2,
                ls=tk.linestyle_for(colour), solid_capstyle="butt", zorder=1.5)
        ax.annotate(text, xy=(x, y + HALF), xycoords="data",
                    xytext=(-3.0 if side == "left" else 3.0, -3.5), textcoords="offset points",
                    ha="right" if side == "left" else "left", va="center",
                    fontsize=FS["tick"], color=P[text_colour])

    by_y = mtransforms.blended_transform_factory(fig.transFigure, ax.transData)
    for metric, case, _label, y in ROWS:
        d = vals[(metric, case)]
        a, b = d[2.0], d[1.5]
        # ls is explicit: the house prop cycle would otherwise give each row its own dash.
        ax.plot([a, b], [y, y], color=P["cobalt"], lw=LW["data"], ls="-", solid_capstyle="butt",
                zorder=3)
        ax.plot([a], [y], ls="none", marker="o", markersize=MS, markerfacecolor=P["paper"],
                markeredgecolor=P["cobalt"], markeredgewidth=1.0, zorder=4)
        ax.plot([b], [y], ls="none", marker="o", markersize=MS, markerfacecolor=P["cobalt"],
                markeredgecolor=P["cobalt"], markeredgewidth=0.6, zorder=5)
        ax.text(VALUE_X_IN / FIG_W, y, "%.1f \u2192 %.1f MPa" % (a, b), transform=by_y,
                ha="left", va="center", fontsize=FS["tick"], color=P["ink"])
        ax.text(CHANGE_X_IN / FIG_W, y, "+%.0f%%" % (100.0 * (b - a) / a), transform=by_y,
                ha="right", va="center", fontsize=FS["tick"], color=P["ink"])
        key = (metric, case)
        if key in gates and key in old:
            gate_line(gates[key], y, "vermilion", "%.0f MPa gate" % gates[key], "right",
                      "slatedeep")
            gate_line(old[key], y, "slate", "%.0f MPa, superseded" % old[key], "left", "slate")
        elif key in gates:
            gate_line(gates[key], y, "vermilion", "%.0f MPa gate" % gates[key], "left",
                      "slatedeep")

    for case, lines in CASES:
        y = max(r[3] for r in ROWS if r[1] == case)
        for i, (text, colour) in enumerate(lines):
            ax.annotate(text, xy=(GROUP_X_IN / FIG_W, y), xycoords=by_y,
                        xytext=(0.0, 4.5 - 9.0 * i), textcoords="offset points", ha="left",
                        va="center", fontsize=FS["tick"], color=P[colour])

    # Key, in line with the first row: hollow h = 2.0 mm, filled h = 1.5 mm.
    d, y1 = vals[ROWS[0][:2]], ROWS[0][3]
    off = 0.5 * MS + 3.0
    ax.annotate("h = 2.0 mm", xy=(d[2.0], y1), xytext=(-off, 0.0), textcoords="offset points",
                ha="right", va="center", fontsize=FS["tick"], color=P["slatedeep"])
    ax.annotate("h = 1.5 mm", xy=(d[1.5], y1), xytext=(off, 0.0), textcoords="offset points",
                ha="left", va="center", fontsize=FS["tick"], color=P["slatedeep"])

    check_inside(fig)
    C.save(fig, STEM, dpi=300)


if __name__ == "__main__":
    main()
