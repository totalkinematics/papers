"""Fig. 3: the gate-wired finite-element and unilateral-contact pipeline as a flow diagram.

Seven numbered stages run from the parametric CadQuery B-Rep solid to the pass or fail verdict of
the automated structural gates; two dashed taps mark the verification checks (the direct
sparse-LU probe on the production carrier, hanging off the solver stage, and the committed
PDAS-vs-L-BFGS-B parity test, hanging off the contact stage). No data file is read: the stage
names, code identifiers and numbers are the ones stated in the caption and text of section 4 and
the check table of section 5, which cite cad/build_carrier.py and
tests/test_audit_20261207_cad.py at dog1@27fecef.
"""
import sys

sys.dont_write_bytecode = True
import _common as C  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")

from matplotlib.patches import Circle  # noqa: E402

W, H = 6.5, 3.0                  # figure (in); the axes spans it with 1 data unit = 1 in
X_SPINE = 2.25                   # stage spine
R_MARK = 0.088                   # stage marker radius
X_TEXT = X_SPINE + 0.20          # stage text column
X_NODE = X_SPINE - R_MARK - 0.30  # tap end node
PITCH = 0.322                    # stage row pitch
LEAD = 0.122                     # extra pitch per additional description line
NAME_DROP = 0.040                # baseline below the marker centre for 8 pt text
DESC_DROP = 0.175                # first description baseline below the marker centre
THIN = "\u2009"                  # thin space for digit groups

STAGES = (
    ("Exact-volume voxelizer", "_voxelize_solid_exact",
     ("ray-parity fill with even crossings in every column; volume within 4 % of CAD",)),
    ("Q6/QM6 incompatible-mode hexahedron", "_hex8_q6_element",
     ("nine condensed bubble modes; full eight-point Gauss stress recovery",)),
    ("Two-level SA-AMG-preconditioned CG", "_SAPCGSolver",
     ("5 \u00d7 5 \u00d7 5-voxel aggregates, 6-DOF rigid-body near-nullspace, multi-RHS PCG",)),
    ("Interface compliance", "",
     ("14 work-conjugate basis loads \u2192 symmetric 12 \u00d7 12 printed interface compliance",)),
    ("Static Schur condensation", "",
     ("four 1-D two-body stepped Euler\u2013Bernoulli Hermite small-drum beams",)),
    ("Unilateral bore contact", "_solve_monolithic_4beam_unilateral",
     ("PDAS active set, then a deterministic L-BFGS-B dual-QP fallback;",
      "a legacy flag and docstring in the code still call this fallback PGS")),
    ("Automated structural gates", "",
     ("running-gap deflection \u2264 0.800 mm, pad-fixed stiffness floors, hip interlayer stress",)),
)
TAPS = {  # stage number -> (title, description lines)
    3: ("Direct sparse-LU probe",
        ("independent splu solve on the",
         "130%s083-DOF production carrier;" % THIN,
         "relative L\u2082 error 7.2 \u00d7 10\u207b\u00b9\u00b2")),
    6: ("PDAS vs. L-BFGS-B parity",
        ("committed test on a synthetic",
         "12 \u00d7 12 compliance, 32 cases;",
         "KKT \u2264 10\u207b\u2079 mm, |\u0394g| < 10\u207b\u00b9\u2070 mm")),
}
INPUT = "Parametric CadQuery B-Rep solid"
OUTPUT = "Pass or fail verdict for each gate"


def main():
    C.style()
    P, LW, FS, tk = C.P, C.LW, C.FS, C.tk
    fig, ax = tk.tk_figure(width="wide", height=H)
    fig.set_layout_engine("none")
    ax.set_position([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_axis_off()
    ax.patch.set_visible(False)
    texts = []

    def text(x, y, s, **kw):
        t = ax.text(x, y, s, **kw)
        texts.append(t)
        return t

    # Row positions, top down.
    y_in = 2.86
    ys = [y_in - 0.30]
    for k in range(1, len(STAGES)):
        ys.append(ys[-1] - PITCH - LEAD * (len(STAGES[k - 1][2]) - 1))
    y_out = ys[-1] - 0.30 - LEAD * (len(STAGES[-1][2]) - 1)

    # Spine: input dot, segments with arrowheads between markers, output dot.
    # (Every line passes ls explicitly: the house prop cycle also cycles dash patterns.)
    dot_r = 0.024
    tops = [y_in - dot_r] + [y - R_MARK for y in ys]
    bottoms = [y + R_MARK for y in ys] + [y_out + dot_r + 0.008]
    for y0, y1 in zip(tops, bottoms):
        ax.plot([X_SPINE, X_SPINE], [y0, y1 + 0.035], color=P["slatedeep"], lw=LW["axis"],
                ls="-", solid_capstyle="butt", zorder=2)
        ax.plot([X_SPINE], [y1 + 0.024], ls="none", marker="v", ms=3.6, mew=0.0,
                color=P["slatedeep"], zorder=2)
    for y in (y_in, y_out):
        ax.plot([X_SPINE], [y], ls="none", marker="o", ms=3.2, mew=0.0, color=P["ink"], zorder=3)
    text(X_TEXT, y_in - NAME_DROP, INPUT, ha="left", va="baseline", fontsize=FS["label"],
         color=P["ink"])
    text(X_TEXT, y_out - NAME_DROP, OUTPUT, ha="left", va="baseline", fontsize=FS["label"],
         color=P["ink"])

    # Stages: numbered open marker, name (8 pt ink), identifier (7 pt slatedeep), description.
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    for k, ((name, ident, desc), y) in enumerate(zip(STAGES, ys), start=1):
        ax.add_patch(Circle((X_SPINE, y), R_MARK, facecolor=P["paper"], edgecolor=P["cobalt"],
                            lw=LW["silhouette"], zorder=4))
        text(X_SPINE, y - NAME_DROP, "%d" % k, ha="center", va="baseline", fontsize=FS["label"],
             fontweight="bold", color=P["cobalt"], zorder=5)
        t_name = text(X_TEXT, y - NAME_DROP, name, ha="left", va="baseline",
                      fontsize=FS["label"], color=P["ink"])
        if ident:
            x1 = inv.transform(t_name.get_window_extent(renderer).get_points())[1][0]
            text(x1 + 0.08, y - NAME_DROP, ident, ha="left", va="baseline", fontsize=FS["tick"],
                 color=P["slatedeep"])
        for j, line in enumerate(desc):
            text(X_TEXT, y - DESC_DROP - LEAD * j, line, ha="left", va="baseline",
                 fontsize=FS["tick"], color=P["slatedeep"])

    # Verification taps: dashed slate branch to an open node, title on the branch, lines below.
    for k, (title, lines) in TAPS.items():
        y = ys[k - 1]
        ax.plot([X_SPINE - R_MARK, X_NODE], [y, y], color=P["slate"], lw=LW["axis"],
                ls=tk.linestyle_for("slate"), zorder=2)
        ax.plot([X_NODE], [y], ls="none", marker="D", ms=3.6, mfc=P["paper"], mec=P["slate"],
                mew=LW["axis"], zorder=3)
        x_r = X_NODE - 0.075
        text(x_r, y - 0.035, title, ha="right", va="baseline", fontsize=FS["tick"],
             color=P["ink"])
        for j, line in enumerate(lines, start=1):
            text(x_r, y - 0.035 - LEAD * j, line, ha="right", va="baseline", fontsize=FS["tick"],
                 color=P["slatedeep"])

    # Layout checks: all text inside the canvas, no two labels touching.
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    boxes = [(t.get_text(), t.get_window_extent(renderer)) for t in texts]
    lim = (W * fig.dpi, H * fig.dpi)
    for s, bb in boxes:
        assert bb.x0 >= 0.10 * fig.dpi and bb.y0 >= 0.06 * fig.dpi, (s, bb)
        assert bb.x1 <= lim[0] - 0.10 * fig.dpi and bb.y1 <= lim[1] - 0.06 * fig.dpi, (s, bb)
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i][1], boxes[j][1]
            if a.x0 < b.x1 - 0.5 and b.x0 < a.x1 - 0.5 and a.y0 < b.y1 - 0.5 and b.y0 < a.y1 - 0.5:
                if {boxes[i][0], boxes[j][0]} & {"%d" % k for k in range(1, 8)}:
                    continue   # numerals sit inside their markers, away from other text
                raise AssertionError("labels overlap: %r / %r" % (boxes[i][0], boxes[j][0]))

    C.save(fig, "fig03_solver_pipeline", dpi=300)


if __name__ == "__main__":
    main()
