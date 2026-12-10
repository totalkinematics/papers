"""Fig. 4: SA-AMG-preconditioned CG residual histories on the carrier Joint B system (h = 2.0 mm).

Plots the true relative residual ||K_fr x - b||_2 / ||b||_2 against PCG iteration for every
right-hand side in figures/data/fig04_residuals.csv. The histories come from an in-memory
instrumented copy of the committed _SAPCGSolver at dog1@27fecef (the committed code logs no
histories). Each column is drawn up to the iteration at which the solver's stop rule (recursive
residual <= rtol) removes it from the update; later rows repeat the converged value. The
boss-fixed system (solver call 1) is emphasised. DOF counts come from
figures/data/carrier_mesh.json. Reference lines: rtol = 1e-9 (cad/build_carrier.py:1084) and the
failure threshold max(10 rtol, 1e-7) (cad/build_carrier.py:1201).
"""
import sys

sys.dont_write_bytecode = True
import _common as C  # noqa: E402

import collections  # noqa: E402

import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402

RTOL = 1e-9                     # dog1@27fecef:cad/build_carrier.py:1084
FAIL = max(10.0 * RTOL, 1e-7)   # dog1@27fecef:cad/build_carrier.py:1201
EMPH_CALL = 1                   # boss-fixed system, 4 right-hand sides
SUP = str.maketrans("-0123456789", "\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")


def pow10(e):
    return "10" + str(int(e)).translate(SUP)


def thousands(n):
    return C.num(int(n))   # siunitx grouping, as in the body text: 130 083, but 2376


def load():
    hist = collections.defaultdict(list)
    nfr = {}
    for r in C.read_csv(C.DATA_DIR / "fig04_residuals.csv"):
        call = int(r["call"])
        hist[(call, int(r["column"]))].append(
            (int(r["iteration"]), float(r["true_rel_residual"]), float(r["recursive_rel_residual"])))
        nfr[call] = int(r["nfr"])
    traces = {}
    for key in sorted(hist):
        v = sorted(hist[key])
        it = np.array([a for a, _, _ in v], dtype=float)
        true = np.array([b for _, b, _ in v])
        rec = np.array([c for _, _, c in v])
        k = int(np.flatnonzero(rec <= RTOL)[0])   # stop rule: column leaves the update here
        traces[key] = (it[:k + 1], true[:k + 1])
    return traces, nfr


def main():
    traces, nfr = load()
    mesh = C.read_json(C.DATA_DIR / "carrier_mesh.json")
    n_total, n_boss = int(mesh["dof_total"]), int(mesh["boss_fixed_dof"])
    assert nfr[EMPH_CALL] == n_total - n_boss
    finals = np.array([t[1][-1] for t in traces.values()])
    iters = np.array([t[0][-1] for t in traces.values()])
    assert finals.max() <= FAIL and len(traces) == 34

    C.style()
    P, LW, FS, tk = C.P, C.LW, C.FS, C.tk
    fig, ax = tk.tk_figure(width="text", height=3.0)
    # The axes background patch has edgecolor 'none', which the PDF backend writes as a zero
    # stroke opacity (/CA 0) that C.save rejects; hiding it lets the white figure show through.
    ax.patch.set_visible(False)
    ax.set_yscale("log")
    ax.set_xlim(0, 100)
    ax.set_ylim(1e-11, 10.0 ** 1.6)

    segs = [np.column_stack(traces[k]) for k in sorted(traces)]
    ax.add_collection(LineCollection(segs, colors=P["hair"], linewidths=LW["grid"],
                                     capstyle="butt", joinstyle="round", zorder=2))
    ref_lw = LW["axis"] + 0.2
    ax.axhline(FAIL, color=P["vermilion"], lw=ref_lw, ls=tk.linestyle_for("vermilion"), zorder=1.5)
    ax.axhline(RTOL, color=P["slate"], lw=ref_lw, ls=tk.linestyle_for("slate"), zorder=1.5)
    emph = [k for k in sorted(traces) if k[0] == EMPH_CALL]
    for k in emph:
        x, y = traces[k]
        ax.plot(x, y, color=P["cobalt"], lw=LW["data"], ls="-", solid_capstyle="butt",
                solid_joinstyle="round", zorder=3)

    ax.yaxis.set_major_locator(FixedLocator([10.0 ** e for e in range(-11, 2, 2)]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: pow10(round(np.log10(v)))))
    ax.xaxis.set_major_locator(FixedLocator(range(0, 101, 20)))
    ax.set_xlabel("PCG iteration")
    ax.set_ylabel("Relative residual \u2016Kx \u2212 b\u2016 / \u2016b\u2016")

    # Reference-line labels: left, in the empty band below the histories.
    ax.annotate("Failure threshold max(10\u00b7rtol, 10\u207b\u2077) = 10\u207b\u2077", xy=(1.5, FAIL),
                xytext=(0.0, 2.5), textcoords="offset points", ha="left", va="bottom",
                fontsize=FS["tick"], color=P["slatedeep"])
    ax.annotate("Stop tolerance rtol = 10\u207b\u2079", xy=(1.5, RTOL),
                xytext=(0.0, 2.5), textcoords="offset points", ha="left", va="bottom",
                fontsize=FS["tick"], color=P["slatedeep"])

    # Emphasised series: callout from the upper envelope of the call-1 columns.
    xe = 24
    ye = max(traces[k][1][xe] for k in emph)
    dx, dy = tk.snap_leader(22.0, 22.0)
    ann = tk.tk_annotate(ax, "Boss-fixed system, %d right-hand sides" % len(emph), (xe, ye),
                         offset=(dx, dy), fontsize=FS["label"])
    ann.set_color(P["cobalt"])
    ax.annotate("%s free of %s DOF (%s boss DOF fixed)"
                % (thousands(nfr[EMPH_CALL]), thousands(n_total), thousands(n_boss)),
                xy=(xe, ye), xytext=(dx, dy - 10.0), textcoords="offset points",
                ha="left", va="center", fontsize=FS["tick"], color=P["slatedeep"])

    # All columns: direct label under the curve ends, where every history meets rtol.
    ax.annotate("All %d right-hand sides, %d solver calls" % (len(traces), len(nfr)),
                xy=(99.5, RTOL), xytext=(0.0, -4.5), textcoords="offset points",
                ha="right", va="top", fontsize=FS["label"], color=P["slatedeep"])
    ax.annotate("Final %.1f\u2013%.1f \u00d7 10\u207b\u00b9\u2070 after %d\u2013%d iterations"
                % (finals.min() * 1e10, finals.max() * 1e10, iters.min(), iters.max()),
                xy=(99.5, RTOL), xytext=(0.0, -15.0), textcoords="offset points",
                ha="right", va="top", fontsize=FS["tick"], color=P["slatedeep"])

    C.save(fig, "fig04_sapcg_residuals", dpi=300)


if __name__ == "__main__":
    main()
