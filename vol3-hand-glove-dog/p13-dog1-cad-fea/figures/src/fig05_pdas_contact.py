"""Fig. 5: unilateral bore-contact solves on the carrier (h = 2.0 mm): KKT residual histories (a)
and contact reactions along the four small-drum beams (b).

(a) plots kkt_mm from figures/data/fig05_kkt.csv against the iteration count for every production
solve in figures/data/fig05_solves.csv (solve_id < 4224, all on the PDAS path; hair lines), the
governing back-wall static_pinned solves 3957 (c = 0.05 mm) and 3751 (c = 0.025 mm), and their forced
fallbacks 4224 and 4225 (L-BFGS-B, then the active-set polish). x = 1 is the contact-free start of
both solvers: PDAS iteration 1 has an empty active set and L-BFGS-B row k = 0 is its zero starting
point, so L-BFGS-B iteration k sits at x = k + 1 and polish step p at x = (L-BFGS-B rows) + p. PDAS and
polish rows hold the maximum KKT violation (_check_kkt); L-BFGS-B rows hold the min-map residual of
the scaled dual; both are in mm. Exact zeros sit on a separate 0 row below an axis break. Markers
mark active-set solves (PDAS iterations and polish steps).
(b) plots reaction_n from figures/data/fig05_reactions.csv against the station position z for the
governing solve 3957 (filled) and the bonded c = 0 solve 4226 of the same state (hollow).
"""
import sys

sys.dont_write_bytecode = True
import _common as C  # noqa: E402

import collections  # noqa: E402

import matplotlib  # noqa: E402
import matplotlib.transforms as mtransforms  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.text import Text  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402

STEM = "fig05_pdas_contact"
FIG_W, FIG_H = 6.5, 2.9
BOX_A = (0.56, 0.44, 3.12, 2.18)   # axes boxes in inches: left, bottom, width, height
BOX_B = (4.36, 0.44, 2.08, 2.18)
N_PROD = 4224                      # production solves are solve_id 0 .. 4223
GOV = {0.05: 3957, 0.025: 3751}    # governing back-wall static_pinned solves
FORCED = {0.05: 4224, 0.025: 4225}  # forced fallback (force_pgs=True) of the governing solves
BONDED = 4226                      # bonded c = 0 solve of the c = 0.05 mm governing state
TOL = 1e-9                         # PDAS and polish stop tolerance on the maximum violation (mm)
XLIM_A = (0.85, 230.0)
YLIM_A = (1e-11, 10.0 ** 1.4)
ZERO = 10.0 ** -10.5               # row on which exact zeros are drawn
GAP_LO, GAP_HI = 10.0 ** -10.15, 10.0 ** -9.7   # left-spine gap between the 0 row and the log axis
XLIM_B = (-0.95, 7.85)
YLIM_B = (-190.0, 225.0)
BEAMS = ("B1", "B2", "A1", "A2")
BEAM_MARKER = {"B1": ("o", 1.0), "B2": ("s", 0.9), "A1": ("^", 1.05), "A2": ("D", 0.8)}
TAG_GOV = "governing|back_wall|static_pinned|apos_128|c=%s|s=+0"
TAG_FORCED = "extra|forced_fallback_c%s"
TAG_BONDED = "extra|bonded_c0_state_of_c0.05"
SUP = str.maketrans("-0123456789", "\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")
LINE_PT = 8.5                      # baseline-to-baseline distance of stacked 7 pt labels


def pow10(e):
    return "10" + str(int(e)).translate(SUP)


def place(ax, box):
    ax.set_position([box[0] / FIG_W, box[1] / FIG_H, box[2] / FIG_W, box[3] / FIG_H])
    # The axes background patch has edgecolor 'none', which the PDF backend writes as a zero
    # stroke opacity (/CA 0) that C.save rejects; hiding it lets the white figure show through.
    ax.patch.set_visible(False)


# --------------------------------------------------------------------------- data
def load_solves():
    rows = {int(r["solve_id"]): r for r in C.read_csv(C.DATA_DIR / "fig05_solves.csv")}
    prod = [rows[i] for i in range(N_PROD)]
    assert sorted(rows) == list(range(N_PROD + 3))
    assert all(r["og"] != "extra" and r["path"] == "pdas" for r in prod)
    assert all(r["converged"] == "1" and float(r["max_viol_mm"]) == 0.0 for r in prod)
    assert all(r["force_fallback"] == "0" and r["n_lbfgsb"] == "0" for r in prod)
    assert {r["gap_mm"] for r in prod} == {"0.05", "0.025"}   # c = 0 never enters this solver
    hist = collections.Counter(int(r["n_pdas"]) for r in prod)
    assert hist == {1: 774, 2: 143, 3: 1167, 4: 827, 5: 386, 6: 924, 7: 3}, hist
    for c, sid in GOV.items():
        r = rows[sid]
        assert (r["og"], r["bc"], r["family"], float(r["gap_mm"])) == (
            "back_wall", "static_pinned", "apos_128", c)
        f = rows[FORCED[c]]
        assert f["path"] == "fallback" and f["force_fallback"] == "1" and f["converged"] == "1"
        assert f["gap_loss_b_mm"] == r["gap_loss_b_mm"]      # fallback reproduces PDAS exactly
    b = rows[BONDED]
    assert b["path"] == "direct" and float(b["gap_mm"]) == 0.0 and b["n_active_final"] == "64"
    return rows, hist


def load_kkt():
    """{solve_id: (x, y, phase)}: x = 1 is the contact-free start of either solver."""
    raw = collections.defaultdict(list)
    for r in C.read_csv(C.DATA_DIR / "fig05_kkt.csv"):
        raw[int(r["solve_id"])].append((r["phase"], int(r["iteration"]), float(r["kkt_mm"])))
    out = {}
    for sid, rows in raw.items():
        xs, n_lb = [], sum(1 for p, _i, _v in rows if p == "lbfgsb")
        for p, i, _v in rows:
            xs.append({"pdas": i, "lbfgsb": i + 1, "polish": n_lb + i}[p])
        assert xs == list(range(1, len(xs) + 1)), sid
        out[sid] = (np.array(xs, dtype=float), np.array([v for _p, _i, v in rows]),
                    np.array([p for p, _i, _v in rows]))
    assert BONDED not in out
    for sid in range(N_PROD):
        assert set(out[sid][2]) == {"pdas"}, sid
    for sid in FORCED.values():   # L-BFGS-B from its zero start, then the polish
        ph = list(out[sid][2])
        n_lb = ph.count("lbfgsb")
        assert ph == ["lbfgsb"] * n_lb + ["polish"] * (len(ph) - n_lb), sid
    return out


def load_reactions():
    """{tag: {beam: [(z, reaction_n, active)]}} sorted by z."""
    out, sids = {}, {}
    for r in C.read_csv(C.DATA_DIR / "fig05_reactions.csv"):
        assert r["z1_mm"] == r["z2_mm"]
        d = out.setdefault(r["tag"], {}).setdefault(r["beam"], [])
        d.append((float(r["z1_mm"]), float(r["reaction_n"]), r["active"] == "1"))
        sids.setdefault(r["tag"], set()).add(int(r["solve_id"]))
    for tag in out:
        for beam in out[tag]:
            out[tag][beam].sort()
    return out, {t: s.pop() for t, s in sids.items() if len(s) == 1}


# --------------------------------------------------------------------------- drawing helpers
def label(ax, lines, xy, offset, r_stop=0.0, attach=0, coords="data"):
    """House direct label: a 0.4 pt slatedeep leader at a house angle from xy to line `attach`
    of a stack of 7 pt lines [(text, colour)]; the other lines stack LINE_PT apart."""
    P, LW, FS = C.P, C.LW, C.FS
    dx, dy = C.tk.snap_leader(*offset)
    ha = "left" if dx >= 0 else "right"
    for i, (text, colour) in enumerate(lines):
        arrow = None
        if i == attach:
            arrow = dict(arrowstyle="-", color=P["slatedeep"], lw=LW["leader"], shrinkA=1.5,
                         shrinkB=r_stop, relpos=(0.0 if ha == "left" else 1.0, 0.5))
        ax.annotate(text, xy=xy, xycoords=coords, xytext=(dx, dy + (attach - i) * LINE_PT),
                    textcoords="offset points", ha=ha, va="center", fontsize=FS["tick"],
                    color=P[colour], arrowprops=arrow, annotation_clip=False)


def note(ax, lines, xy, ha="left"):
    """Stacked 7 pt text lines [(text, colour)] with the first line centred on xy (data)."""
    P, FS = C.P, C.FS
    for i, (text, colour) in enumerate(lines):
        ax.annotate(text, xy=xy, xycoords="data", xytext=(0.0, -i * LINE_PT),
                    textcoords="offset points", ha=ha, va="center", fontsize=FS["tick"],
                    color=P[colour], annotation_clip=False)


def manual_grid(ax, values, x0, x1):
    """House y grid drawn over [x0, x1] only, so it never runs through label columns."""
    rc = matplotlib.rcParams
    ax.grid(False)
    for yv in values:
        ax.plot([x0, x1], [yv, yv], color=rc["grid.color"], lw=rc["grid.linewidth"],
                ls=rc["grid.linestyle"], zorder=0.8)


def broken_left_spine(fig, ax):
    """Left spine with a gap between the exact-zero row and the log axis, marked by slanted ticks."""
    P, LW = C.P, C.LW
    y0, y1 = ax.get_ylim()
    ax.spines["left"].set_bounds(GAP_HI, y1)
    blend = mtransforms.blended_transform_factory(ax.transAxes, ax.transData)
    ax.add_line(Line2D([0.0, 0.0], [y0, GAP_LO], transform=blend, color=P["slatedeep"],
                       lw=LW["axis"], solid_capstyle="butt", clip_on=False, zorder=2.5))
    to_fig = fig.transFigure.inverted()
    hx, hy = 2.4 / 72.0 / FIG_W, 1.4 / 72.0 / FIG_H     # half-extent of a break tick (figure frac)
    for yv in (GAP_LO, GAP_HI):
        fx, fy = to_fig.transform(blend.transform((0.0, yv)))
        fig.add_artist(Line2D([fx - hx, fx + hx], [fy - hy, fy + hy], transform=fig.transFigure,
                              color=P["slatedeep"], lw=LW["axis"], solid_capstyle="butt"))


def check_inside(fig):
    """Fail if any drawn text runs past the canvas (the PNG is written without a tight bbox) or
    if two texts overlap."""
    fig.draw_without_rendering()
    r = fig.canvas.get_renderer()
    texts = list(fig.texts)
    for ax in fig.axes:
        texts += list(ax.texts) + ax.get_xticklabels() + ax.get_yticklabels()
        texts += [ax.xaxis.label, ax.yaxis.label]
    texts = [t for t in texts if t.get_visible() and t.get_text().strip()]
    # Text extents only: an Annotation's own extent also covers its leader.
    boxes = [Text.get_window_extent(t, r) for t in texts]
    for t, b in zip(texts, boxes):
        assert b.x0 >= 0 and b.y0 >= 0, t.get_text()
        assert b.x1 <= fig.bbox.width and b.y1 <= fig.bbox.height, t.get_text()
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            a, b = boxes[i], boxes[j]
            ov = min(a.x1, b.x1) - max(a.x0, b.x0), min(a.y1, b.y1) - max(a.y0, b.y0)
            assert min(ov) <= 0.0, (texts[i].get_text(), texts[j].get_text())
    for ax in fig.axes:   # data-anchored labels stay right of the y axis
        left = ax.get_window_extent(r).x0
        for t in ax.texts:
            if getattr(t, "xycoords", None) == "data":
                assert Text.get_window_extent(t, r).x0 >= left + 2.0, t.get_text()


# --------------------------------------------------------------------------- panels
def panel_a(fig, ax, kkt, hist):
    P, LW, FS, tk = C.P, C.LW, C.FS, C.tk
    place(ax, BOX_A)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(*XLIM_A)
    ax.set_ylim(*YLIM_A)

    # Production solves: positive part of each distinct history as a hair line; exact zeros on
    # the 0 row. Every history ends at exactly 0 and has no zero before its last iteration.
    uniq = {}
    ends = set()
    for sid in range(N_PROD):
        x, y, _ph = kkt[sid]
        assert y[-1] == 0.0 and np.all(y[:-1] > 0.0), sid
        ends.add(int(x[-1]))
        if len(y) > 1:
            uniq.setdefault(tuple(y[:-1]), x[:-1])
    assert ends == set(hist)
    lines = [np.column_stack((x, y)) for y, x in ((np.array(k), v) for k, v in uniq.items())]
    ax.add_collection(LineCollection([s for s in lines if len(s) > 1], colors=P["hair"],
                                     linewidths=LW["grid"], capstyle="butt", joinstyle="round",
                                     zorder=1.2))
    singles = np.array([s[0] for s in lines if len(s) == 1])
    ax.plot(singles[:, 0], singles[:, 1], ls="none", marker="o", markersize=1.6,
            markerfacecolor=P["hair"], markeredgecolor=P["hair"], markeredgewidth=0.0, zorder=1.2)
    ax.plot(sorted(ends), [ZERO] * len(ends), ls="none", marker="o", markersize=2.4,
            markerfacecolor=P["hair"], markeredgecolor=P["hair"], markeredgewidth=0.0, zorder=1.3,
            clip_on=False)

    ax.axhline(TOL, color=P["slate"], lw=LW["axis"] + 0.2, ls=tk.linestyle_for("slate"), zorder=1.1)

    # Highlighted solves. Markers mark active-set solves: PDAS iterations and polish steps.
    spec = [  # (solve, colour, marker, size, marker x range, zorder)
        (FORCED[0.025], "mauve", "D", 3.4, None, 2.0),
        (FORCED[0.05], "green", "^", 3.6, "polish", 2.1),
        (GOV[0.025], "vermilion", "s", 4.2, "all", 2.2),
        (GOV[0.05], "cobalt", "o", 3.5, "all", 2.3),
    ]
    for sid, colour, mk, ms, where, z in spec:
        x, y, ph = kkt[sid]
        assert y[-1] == 0.0 and np.all(y[:-1] > 0.0), sid
        xp, yp = x[:-1], y[:-1]
        ax.plot(xp, yp, color=P[colour], lw=LW["data"], ls=tk.linestyle_for(colour),
                solid_joinstyle="round", dash_joinstyle="round", zorder=z)
        if where == "all":
            ax.plot(xp, yp, ls="none", marker=mk, markersize=ms, markerfacecolor=P[colour],
                    markeredgecolor=P[colour], markeredgewidth=0.6, zorder=z + 0.05)
        elif where == "polish":
            sel = ph[:-1] == "polish"
            ax.plot(xp[sel], yp[sel], ls="none", marker=mk, markersize=ms * 0.85,
                    markerfacecolor=P[colour], markeredgecolor=P[colour], markeredgewidth=0.6,
                    zorder=z + 0.05)
        ax.plot([x[-1]], [ZERO], ls="none", marker=mk, markersize=ms, markerfacecolor=P[colour],
                markeredgecolor=P[colour], markeredgewidth=0.6, zorder=z + 0.05, clip_on=False)

    ax.xaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20, 50, 100, 200]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: "%d" % round(v)))
    ax.yaxis.set_major_locator(FixedLocator([ZERO, 1e-9, 1e-6, 1e-3, 1.0]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(
        lambda v, _p: "0" if v < 10 ** -10.0 else pow10(round(np.log10(v)))))
    manual_grid(ax, (1e-6, 1e-3, 1.0), *XLIM_A)
    broken_left_spine(fig, ax)
    ax.set_xlabel("Iteration")
    ax.set_ylabel("KKT residual (mm)")
    tk.tk_panel_label(ax, "a")

    # Direct labels.
    def at(sid, xv):
        x, y, _ph = kkt[sid]
        return (xv, float(y[int(np.flatnonzero(x == xv)[0])]))

    def steps(sid):
        ph = list(kkt[sid][2])
        return ph.count("lbfgsb") - 1, ph.count("polish")   # L-BFGS-B iterations, polish steps

    label(ax, [("Governing, c = 0.05 mm", "ink")], at(GOV[0.05], 5.0), (16.0, -10.0), r_stop=2.6)
    label(ax, [("Governing, c = 0.025 mm", "ink")], at(GOV[0.025], 5.0), (16.0, -16.0),
          r_stop=2.9)
    label(ax, [("Forced fallback, c = 0.05 mm", "ink"),
               ("L-BFGS-B, then active-set polish", "slatedeep")],
          at(FORCED[0.05], 9.0), (12.7, 22.0), attach=1)
    n_it, n_pol = steps(FORCED[0.05])
    assert (n_it, n_pol) == (10, 5)
    n_it, n_pol = steps(FORCED[0.025])
    assert (n_it, n_pol) == (184, 1)
    label(ax, [("Forced fallback, c = 0.025 mm", "ink")], at(FORCED[0.025], 177.0), (-10.0, 0.0))
    last = sorted(float(kkt[s][1][5]) for s in range(N_PROD) if len(kkt[s][1]) == 7)
    assert len(last) == hist[7] == 3
    label(ax, [("%s production solves:" % C.num(N_PROD), "ink"),
               ("PDAS only, at most %d iterations" % max(hist), "slatedeep")],
          (6.0, last[1]), (10.0, 0.0), attach=0)
    ax.annotate("Active-set stop tolerance 10\u207b\u2079 mm", xy=(1.1, TOL), xytext=(0.0, -2.0),
                textcoords="offset points", ha="left", va="top", fontsize=FS["tick"],
                color=P["slatedeep"])


def panel_b(ax, rx, sids):
    P, LW, FS, tk = C.P, C.LW, C.FS, C.tk
    place(ax, BOX_B)
    ax.set_xlim(*XLIM_B)
    ax.set_ylim(*YLIM_B)
    gov = rx[TAG_GOV % "0.05"]
    bond = rx[TAG_BONDED]
    assert sids[TAG_GOV % "0.05"] == GOV[0.05] and sids[TAG_GOV % "0.025"] == GOV[0.025]
    assert sids[TAG_FORCED % "0.05"] == FORCED[0.05] and sids[TAG_FORCED % "0.025"] == FORCED[0.025]
    assert sids[TAG_BONDED] == BONDED
    # Governing state: contact at the z = 7.0 mm station only, on every beam; the c = 0.025 mm
    # solve and both forced fallbacks carry the same reactions.
    worst = 0.0
    for beam in BEAMS:
        rows = gov[beam]
        assert len(rows) == 16 and [z for z, _r, a in rows if a] == [7.0]
        assert all(r == 0.0 for z, r, a in rows if z != 7.0)
        for tag in (TAG_GOV % "0.025", TAG_FORCED % "0.05", TAG_FORCED % "0.025"):
            other = rx[tag][beam]
            assert [z for z, _r, a in other if a] == [7.0]
            worst = max(worst, max(abs(a[1] - b[1]) for a, b in zip(rows, other)))
        assert len(bond[beam]) == 16 and all(a for _z, _r, a in bond[beam])
    assert worst < 3e-6, worst

    manual_grid(ax, (-100.0, 100.0, 200.0), 0.0, 7.0)
    ax.plot([0.0, 7.0], [0.0, 0.0], color=P["hair"], lw=LW["axis"], ls="-", zorder=0.9)
    for beam in BEAMS:
        mk, scale = BEAM_MARKER[beam]
        z = [r[0] for r in bond[beam]]
        v = [r[1] for r in bond[beam]]
        ax.plot(z, v, color=P["amber"], lw=LW["data"], ls=tk.linestyle_for("amber"),
                marker=mk, markersize=3.4 * scale, markerfacecolor=P["paper"],
                markeredgecolor=P["amber"], markeredgewidth=0.7, zorder=2, clip_on=False)
    zeros = sorted({z for beam in BEAMS for z, _r, a in gov[beam] if not a})
    ax.plot(zeros, [0.0] * len(zeros), ls="none", marker="o", markersize=2.0,
            markerfacecolor=P["cobalt"], markeredgecolor=P["cobalt"], markeredgewidth=0.0, zorder=3)
    for beam in BEAMS:   # white edges keep the B1 and B2 markers apart where they overlap
        mk, scale = BEAM_MARKER[beam]
        z7 = [r for r in gov[beam] if r[2]][0]
        ax.plot([z7[0]], [z7[1]], ls="none", marker=mk, markersize=4.8 * scale,
                markerfacecolor=P["cobalt"], markeredgecolor=P["paper"], markeredgewidth=0.6,
                zorder=4, clip_on=False)

    # Beam labels: bonded solve at the left end, governing solve at the right end.
    k_y = BOX_B[3] * 72.0 / (YLIM_B[1] - YLIM_B[0])
    for side, src, z0, gap in (("left", bond, 0.0, -4.5), ("right", gov, 7.0, 5.0)):
        ys = []
        for beam in BEAMS:
            r = [row for row in src[beam] if row[0] == z0][0]
            ys.append((r[1], beam))
        ys.sort()
        placed = tk.spread_labels([(v - YLIM_B[0]) * k_y for v, _b in ys], LINE_PT + 0.1)
        for (v, beam), p in zip(ys, placed):
            dy = p - (v - YLIM_B[0]) * k_y
            ax.annotate(beam, xy=(z0, v), xycoords="data", xytext=(gap, dy),
                        textcoords="offset points", ha="right" if side == "left" else "left",
                        va="center", fontsize=FS["tick"], color=P["ink"], annotation_clip=False)

    note(ax, [("Governing, c = 0.05 mm:", "cobalt"), ("contact at z = 7.0 mm only", "cobalt")],
         (6.55, 178.0), ha="right")
    note(ax, [("Bonded, c = 0 mm:", "amberdeep"), ("all 16 stations carry load", "amberdeep")],
         (1.35, -124.0), ha="left")

    ax.xaxis.set_major_locator(FixedLocator(range(0, 8)))
    ax.yaxis.set_major_locator(FixedLocator((-100.0, 0.0, 100.0, 200.0)))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: ("%d" % round(v)).replace("-", "\u2212")))
    ax.set_xlabel("Axial position z (mm)", x=(3.5 - XLIM_B[0]) / (XLIM_B[1] - XLIM_B[0]))
    ax.set_ylabel("Contact reaction (N)")
    tk.tk_panel_label(ax, "b")
    return worst


def main():
    _rows, hist = load_solves()
    kkt = load_kkt()
    rx, sids = load_reactions()
    C.style()
    fig, axes = C.tk.tk_figure(width="wide", height=FIG_H, ncols=2, layout="none")
    panel_a(fig, axes[0], kkt, hist)
    panel_b(axes[1], rx, sids)
    check_inside(fig)
    C.save(fig, STEM, dpi=300)


if __name__ == "__main__":
    main()
