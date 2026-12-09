"""Neighbour-finger clearance minima by revision state, family and hand size (tk2026p11).

Figure: figures/fig_neighbor_clearance_minima_by_revision_family_and_size.{pdf,png,json},
4.6 in wide.

Every plotted number is typed in below next to the paper lines (and, for the R12 pins, the
line of the pinned glove1 revision) that state it. Before anything is written, the script
checks that each cited line still contains the quoted text. Nothing is interpolated: a
family with no stated value stays empty, and values stated as lower bounds ("at least")
are drawn as bounds, never as points.

Writes figures/data/fig07_minima.json, the figure and its sidecar.
Needs P11_REV_ROOT (glove1 revision r12, cad/parameters.py:193-194).
Run from the paper folder:  python3 -B figures/scripts/fig07_neighbor_minima.py
"""
import sys

sys.dont_write_bytecode = True

from pathlib import Path  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p11common as pc  # noqa: E402

tk = pc.tk

STEM = "fig_neighbor_clearance_minima_by_revision_family_and_size"
W_IN, H_IN = 4.6, 3.25
SECTIONS = pc.PAPERDIR / "sections"
RESULTS = SECTIONS / "06_results.tex"
CASE = SECTIONS / "05_case_study_elbow_revisions.tex"
APPENDIX = SECTIONS / "09_appendix.tex"
OUT_JSON = pc.DATADIR / "fig07_minima.json"

FAMILIES = ("F1", "F2", "F3", "F4")
SIZES = ("M", "L")
XLIM = (0.0, 6.0)
BOUND_LEN_MM = 0.45   # display length of the "at least" stroke; not data


def tex(path, line, *needles):
    return ("tex", path, line, needles)


def rev(name, relpath, line, *needles):
    return ("rev", name, relpath, line, needles)


def line_of(path, lineno, *needles):
    """Paper-relative 'file:line' after checking that every needle is on that line."""
    text = Path(path).read_text(encoding="utf-8").split("\n")[lineno - 1]
    for needle in needles:
        if needle not in text:
            raise SystemExit("%s:%d does not contain %r" % (pc.rel(path), lineno, needle))
    return "%s:%d" % (pc.rel(path), lineno)


def rev_line(name, relpath, lineno, *needles):
    """'glove1@<short>:<path>:<line>' after checking the needles on that line of the pinned tree."""
    text = (pc.rev_root(name) / relpath).read_text(encoding="utf-8").split("\n")[lineno - 1]
    for needle in needles:
        if needle not in text:
            raise SystemExit("glove1@%s:%s:%d does not contain %r" % (pc.SHORT[name], relpath, lineno, needle))
    return "glove1@%s:%s:%d" % (pc.SHORT[name], relpath, lineno)


def resolve(cite):
    if cite[0] == "tex":
        return line_of(cite[1], cite[2], *cite[3])
    return rev_line(cite[1], cite[2], cite[3], *cite[4])


FAMILY_DEF = tex(RESULTS, 41, "F1 (index flexed, middle approaching), F2 (middle flexed, index approaching), "
                 "F3 (middle flexed, ring approaching), and F4 (ring flexed, middle approaching)")

# Revision states, one sub-row each inside a family row (top to bottom = oldest to newest).
STATES = {
    "R10": {"commit": pc.SHORT["r10"], "search": "folded-corner witnesses under independent review",
            "colour": "slate", "meaning": "superseded"},
    "R11_es": {"commit": pc.SHORT["r11"], "search": "axis-seeded (1+1)-ES",
               "colour": "slate", "meaning": "superseded"},
    "R11_boundary": {"commit": pc.SHORT["r11"], "search": "boundary-seeded search on the same geometry",
                     "colour": "vermilion", "meaning": "R11 boundary breach"},
    "R12": {"commit": pc.SHORT["r12"], "search": "provisional R12 minima (review not converged)",
            "colour": "green", "meaning": "provisional"},
}
SUBROW = {"R10": -0.27, "R11_es": -0.09, "R11_boundary": 0.09, "R12": 0.27}

R11_ES_TABLE = tex(RESULTS, 60, "F1--F4 axis-seeded ES (F1/F2/F3/F4)", "2.36 / 4.57 / 2.60 / 2.66")
R11_ES_TABLE_2DEC = {"F1": 2.36, "F2": 4.57, "F3": 2.60, "F4": 2.66}
R11_BOUNDARY_ROW = tex(RESULTS, 61, "F1 / F4 boundary search", r"\textbf{0.6452} / \textbf{0.5618}",
                       r"\textbf{1.9938} (F1)")
R12_LINKS_ROW = tex(RESULTS, 65, r"Links \& barrels (F4 / F2--F3)", "2.621 / 2.679 & 4.014")
R12_ARM_ROW = tex(RESULTS, 66, r"All-arm incl.\ saddle ball (F1/F4)", "2.165 & 2.589")
R12_LINK_PIN = rev("r12", "cad/parameters.py", 194, "NEIGHBOR_LINK_MIN_CLEARANCE_MM", "2.621", "2.679", "4.014")
R12_ARM_PIN = rev("r12", "cad/parameters.py", 193, "NEIGHBOR_ARM_MIN_CLEARANCE_MM", "2.165", "2.589")

# id, state, series (marker), size, families, kind, value, metric, cites, also stated, extra
VALUES = [
    dict(id="R10_M_F1", state="R10", series="R10", size="M", families=["F1"], kind="point", value=1.8009,
         metric="python-fcl", exact=1.8276,
         cites=[tex(RESULTS, 57, "F1 (index flex, mid approach)", "1.8009 (1.8276 ex.)")],
         also=[tex(APPENDIX, 25, r"R10\_F1\_corner", "1.8009 / 1.8276"),
               tex(CASE, 46, r"R10\_F1\_corner", "1.8009 & 1.8276"),
               tex(CASE, 21, r"\SI{1.8009}{\milli\meter} (FCL) / \SI{1.8276}{\milli\meter} (exact)")]),
    dict(id="R10_M_F4", state="R10", series="R10", size="M", families=["F4"], kind="point", value=1.5669,
         metric="python-fcl", exact=1.5944,
         cites=[tex(RESULTS, 58, "F4 (ring flex, mid approach)", "1.5669 (1.5944 ex.)")],
         also=[tex(APPENDIX, 24, r"R10\_F4\_corner", "1.5669 / 1.5944"),
               tex(CASE, 45, r"R10\_F4\_corner", "1.5669 & 1.5944"),
               tex(CASE, 21, r"\SI{1.5669}{\milli\meter} (\texttt{python-fcl}) / "
                             r"\SI{1.5944}{\milli\meter} (independent exact solver)")]),
    dict(id="R11es_M_F1", state="R11_es", series="R11_es", size="M", families=["F1"], kind="point", value=2.3598,
         metric="python-fcl", exact=2.3857,
         cites=[tex(CASE, 25, r"F1 \SI{2.3598}{\milli\meter} [exact \SI{2.3857}{\milli\meter}]")],
         also=[R11_ES_TABLE, tex(RESULTS, 45, r"(\SI{2.3598}{\milli\meter} $\to$")]),
    dict(id="R11es_M_F2", state="R11_es", series="R11_es", size="M", families=["F2"], kind="point", value=4.5746,
         metric="python-fcl (no exact value stated)", exact=None,
         cites=[tex(CASE, 25, r"F2 \SI{4.5746}{\milli\meter} [deck to \texttt{index\_proximal}]")],
         also=[R11_ES_TABLE]),
    dict(id="R11es_M_F3", state="R11_es", series="R11_es", size="M", families=["F3"], kind="point", value=2.5976,
         metric="python-fcl", exact=2.6190,
         cites=[tex(CASE, 25, r"F3 \SI{2.5976}{\milli\meter} [exact \SI{2.6190}{\milli\meter}]")],
         also=[R11_ES_TABLE]),
    dict(id="R11es_M_F4", state="R11_es", series="R11_es", size="M", families=["F4"], kind="point", value=2.6646,
         metric="python-fcl", exact=2.6945,
         cites=[tex(CASE, 25, r"F4 \SI{2.6646}{\milli\meter} [exact \SI{2.6945}{\milli\meter}]")],
         also=[R11_ES_TABLE, tex(RESULTS, 45, r"(\SI{2.6646}{\milli\meter} $\to$")]),
    dict(id="R11es_L_all", state="R11_es", series="R11_es", size="L", families=list(FAMILIES), kind="lower_bound",
         value=4.6869, metric="as stated (one bound for all four families)", exact=None,
         cites=[tex(CASE, 25, r"with Size~L $\ge \SI{4.6869}{\milli\meter}$"),
                tex(RESULTS, 60, r"& $\ge 4.6869$ &")],
         also=[tex(RESULTS, 45, r"from $\ge \SI{4.6869}{\milli\meter}$")]),
    dict(id="R11b_M_F1", state="R11_boundary", series="R11_boundary", size="M", families=["F1"], kind="point",
         value=0.6452, metric="4-decimal value, 'Exact / 4-dec' column; FCL / pinch column 0.65", exact=None,
         cites=[R11_BOUNDARY_ROW, tex(CASE, 50, r"M\_F1\_min", "Index $(-7.05", r"0.65 & \textbf{0.6452}")],
         also=[tex(APPENDIX, 28, r"M\_F1\_min", "0.65 / 0.6452"),
               tex(RESULTS, 45, r"\SI{0.6452}{\milli\meter}"), tex(RESULTS, 109, r"\SI{0.6452}{\milli\meter}")]),
    dict(id="R11b_M_F4", state="R11_boundary", series="R11_boundary", size="M", families=["F4"], kind="point",
         value=0.5618, metric="4-decimal value, 'Exact / 4-dec' column; FCL / pinch column 0.56", exact=None,
         cites=[R11_BOUNDARY_ROW, tex(CASE, 49, r"M\_F4\_min", "Ring $(+7.35", r"0.56 & \textbf{0.5618}")],
         also=[tex(APPENDIX, 27, r"M\_F4\_min", "0.56 / 0.5618"),
               tex(RESULTS, 45, r"\SI{0.5618}{\milli\meter}"), tex(RESULTS, 109, r"\SI{0.5618}{\milli\meter}")]),
    dict(id="R11b_L_F1", state="R11_boundary", series="R11_boundary", size="L", families=["F1"], kind="point",
         value=1.9938, metric="4-decimal value, 'Exact / 4-dec' column; FCL / pinch column 1.99", exact=None,
         cites=[R11_BOUNDARY_ROW, tex(CASE, 51, r"L\_F1\_min", "Index $(-8.10", r"1.99 & \textbf{1.9938}")],
         also=[tex(APPENDIX, 29, r"L\_F1\_min", "1.99 / 1.9938"),
               tex(RESULTS, 45, r"\SI{1.9938}{\milli\meter}"), tex(RESULTS, 109, r"\SI{1.9938}{\milli\meter}")]),
    dict(id="R11b_M_F2F3", state="R11_boundary", series="R11_boundary", size="M", families=["F2", "F3"],
         kind="lower_bound", value=2.60, metric="as stated (middle arm to both neighbours)", exact=None,
         cites=[tex(RESULTS, 62, "F2 / F3 (middle arm) boundary", r"& $\ge 2.60$ & $\ge 3.63$ &")],
         also=[tex(CASE, 61, r"$\ge \SI{2.60}{\milli\meter}$ (Size~M)")]),
    dict(id="R11b_L_F2F3", state="R11_boundary", series="R11_boundary", size="L", families=["F2", "F3"],
         kind="lower_bound", value=3.63, metric="as stated (middle arm to both neighbours)", exact=None,
         cites=[tex(RESULTS, 62, "F2 / F3 (middle arm) boundary", r"& $\ge 2.60$ & $\ge 3.63$ &")],
         also=[tex(CASE, 61, r"$\ge \SI{3.63}{\milli\meter}$ (Size~L)")]),
    dict(id="R12links_M_F4", state="R12", series="R12_links", size="M", families=["F4"], kind="point",
         value=2.621, metric="as stated (table: python-fcl unless marked exact)", exact=None,
         cites=[R12_LINKS_ROW, tex(RESULTS, 45, r"\SI{2.621}{\milli\meter} (M, \texttt{ring\_link1}, F4)")],
         also=[tex(CASE, 87, r"\SI{2.621}{\milli\meter} M / \SI{4.014}{\milli\meter} L links"), R12_LINK_PIN]),
    dict(id="R12links_M_F2F3", state="R12", series="R12_links", size="M", families=["F2", "F3"], kind="joint_point",
         value=2.679, metric="as stated (table: python-fcl unless marked exact)", exact=None,
         family_basis="stated: F2/F3 (06:45); one minimum over both families",
         cites=[R12_LINKS_ROW, tex(RESULTS, 45, r"\SI{2.679}{\milli\meter} (M, \texttt{middle\_link2}, F2/F3)")],
         also=[R12_LINK_PIN]),
    dict(id="R12links_L_F2F3", state="R12", series="R12_links", size="L", families=["F2", "F3"], kind="joint_point",
         value=4.014, metric="as stated (table: python-fcl unless marked exact)", exact=None,
         family_basis="inferred: no family is stated for L (06:45, 06:65); the governing body middle_link2 is "
                      "the body that 06:45 gives for the Size M F2/F3 minimum",
         cites=[R12_LINKS_ROW, tex(RESULTS, 45, r"\SI{4.014}{\milli\meter} (L, \texttt{middle\_link2})")],
         also=[tex(CASE, 87, r"\SI{2.621}{\milli\meter} M / \SI{4.014}{\milli\meter} L links"), R12_LINK_PIN]),
    dict(id="R12arm_M_F1", state="R12", series="R12_arm", size="M", families=["F1"], kind="point", value=2.165,
         metric="as stated (table: python-fcl unless marked exact)", exact=None,
         cites=[R12_ARM_ROW, tex(RESULTS, 45, r"\SI{2.165}{\milli\meter} (M, \texttt{index\_saddle\_ball}, F1)")],
         also=[R12_ARM_PIN]),
    dict(id="R12arm_L_F4", state="R12", series="R12_arm", size="L", families=["F4"], kind="point", value=2.589,
         metric="as stated (table: python-fcl unless marked exact)", exact=None,
         cites=[R12_ARM_ROW, tex(RESULTS, 45, r"\SI{2.589}{\milli\meter} (L, \texttt{ring\_saddle\_ball}, F4)")],
         also=[R12_ARM_PIN]),
]

REFERENCES = [
    dict(id="margin", label="2.0 mm margin", style="solid", values={"M": 2.0, "L": 2.0},
         cites=[tex(RESULTS, 41, r"\SI{2.0}{\milli\meter} pinch margin (solid)")],
         also=[tex(RESULTS, 57, r"\SI{2.00}{\milli\meter} margin"), tex(CASE, 21, r"\SI{2.0}{\milli\meter} modelling margin")]),
    dict(id="links_floor", label="links floor", style="dashed", values={"M": 2.50, "L": 3.50},
         cites=[tex(RESULTS, 41, r"links floors (\SI{2.50}{\milli\meter} M / \SI{3.50}{\milli\meter} L, dashed)"),
                tex(RESULTS, 65, r"\textbf{2.50 / 3.50}"),
                rev("r12", "cad/parameters.py", 194, 'NEIGHBOR_LINK_MIN_CLEARANCE_MM = {"M": 2.50, "L": 3.50}')],
         also=[tex(RESULTS, 45, r"(\SI{2.50}{\milli\meter} M / \SI{3.50}{\milli\meter} L)")]),
    dict(id="arm_floor", label="all-arm floor", style="dotted", values={"M": 2.10, "L": 2.50},
         cites=[tex(RESULTS, 41, r"all-arm floors (\SI{2.10}{\milli\meter} M / \SI{2.50}{\milli\meter} L, dotted)"),
                tex(RESULTS, 66, r"\textbf{2.10 / 2.50}"),
                rev("r12", "cad/parameters.py", 193, 'NEIGHBOR_ARM_MIN_CLEARANCE_MM = {"M": 2.10, "L": 2.50}')],
         also=[tex(RESULTS, 45, r"\SI{2.10}{\milli\meter} / \SI{2.50}{\milli\meter} floors")]),
]
LINE_DASH = {"solid": (), "dashed": tk.TK_DASHES["vermilion"], "dotted": tk.TK_DASHES["green"]}

NOT_PLOTTED = [
    dict(what="R12 ring-barrel witness, Size M, middle PIP 20 / 30 deg: 3.2489 / 2.9874 mm",
         why="a single neighbour posture, not a family minimum; both lie above the plotted F4 "
             "links-and-barrels minimum 2.621 mm",
         cites=[tex(RESULTS, 67, "3.2489 / 2.9874")]),
    dict(what="R12-development barrel witness 1.81 mm (untilted barrel)",
         why="development geometry, not commit 9564dd1",
         cites=[tex(CASE, 53, r"R12\_F4\_barrel", "& 1.81 &")]),
    dict(what="R11 witness M_F4_simple 1.24 mm",
         why="a witness above the R11 F4 minimum 0.5618 mm, not a minimum",
         cites=[tex(CASE, 48, r"M\_F4\_simple", "& 1.24 &")]),
    dict(what="R11 ring arm to unactuated little finger: at least 19.50 mm (M) / 21.29 mm (L)",
         why="not one of the four neighbour families",
         cites=[tex(RESULTS, 63, r"$\ge 19.50$ & $\ge 21.29$")]),
]


def build():
    fam_prov = resolve(FAMILY_DEF)
    values = []
    for v in VALUES:
        rec = {k: v[k] for k in ("id", "state", "series", "size", "families", "kind", "value", "metric")}
        rec["commit"] = STATES[v["state"]]["commit"]
        if v.get("exact") is not None:
            rec["exact"] = v["exact"]
        if "family_basis" in v:
            rec["family_basis"] = v["family_basis"]
        rec["provenance"] = [resolve(c) for c in v["cites"]]
        rec["also_stated"] = [resolve(c) for c in v["also"]]
        if v["state"] == "R11_es" and v["size"] == "M":
            two = R11_ES_TABLE_2DEC[v["families"][0]]
            if abs(round(v["value"], 2) - two) > 1e-9:
                raise SystemExit("%s: %.4f does not round to the table value %.2f" % (v["id"], v["value"], two))
            rec["table_two_decimal"] = two
        values.append(rec)
    refs = []
    for r in REFERENCES:
        refs.append({"id": r["id"], "label": r["label"], "style": r["style"], "values_mm": r["values"],
                     "provenance": [resolve(c) for c in r["cites"]],
                     "also_stated": [resolve(c) for c in r["also"]]})
    not_plotted = [{"what": n["what"], "why": n["why"], "provenance": [resolve(c) for c in n["cites"]]}
                   for n in NOT_PLOTTED]

    cells = {}
    empty = []
    for size in SIZES:
        cells[size] = {}
        for fam in FAMILIES:
            cells[size][fam] = {}
            for state in STATES:
                ids = [v["id"] for v in values if v["size"] == size and v["state"] == state and fam in v["families"]]
                cells[size][fam][state] = ids
                if not ids:
                    empty.append("%s %s %s" % (size, fam, state))
    return {
        "figure": STEM,
        "paper": pc.PAPER,
        "what": "minimum neighbour-finger clearance (mm) by neighbour family (F1-F4), hand size (M, L) and "
                "revision state (R10, R11 axis-seeded ES, R11 boundary-seeded search, provisional R12)",
        "families": {
            "F1": "index flexed, middle approaching", "F2": "middle flexed, index approaching",
            "F3": "middle flexed, ring approaching", "F4": "ring flexed, middle approaching",
            "provenance": fam_prov,
        },
        "states": STATES,
        "values": values,
        "reference_lines": refs,
        "cells": cells,
        "empty_cells": empty,
        "not_plotted": not_plotted,
        "display": {
            "subrow_offset": SUBROW,
            "joint_point_rule": "a minimum stated for F2 and F3 together sits on the F2/F3 row boundary",
            "lower_bound_stroke_mm": BOUND_LEN_MM,
            "x_limits_mm": list(XLIM),
        },
    }


SERIES_STYLE = {
    # marker, size (pt), face, edge, edge width
    "R10": ("o", 4.6, pc.SLATE, pc.SLATE, 0.6),
    "R11_es": ("s", 4.2, pc.SLATE, pc.SLATE, 0.6),
    "R11_boundary": ("D", 4.0, pc.PAL["vermilion"], pc.PAL["vermilion"], 0.6),
    "R12_links": ("o", 4.8, pc.PAPER_HEX, pc.PAL["green"], 1.0),
    "R12_arm": ("^", 5.4, pc.PAPER_HEX, pc.PAL["green"], 1.0),
}
LEGEND_LABEL = {
    "R10": "R10 (f1538f1)",
    "R11_es": "R11 axis-seeded ES",
    "R11_boundary": "R11 boundary-seeded",
    "R12_links": "R12 links and barrels",
    "R12_arm": "R12 all-arm (saddle ball)",
}


def plot(data):
    pc.style()
    import matplotlib.pyplot as plt  # noqa: F401
    from matplotlib.lines import Line2D
    from matplotlib.ticker import FixedLocator

    fig = pc.figure(W_IN, H_IN)
    fig.set_layout_engine("none")
    left, right, bottom, gap, h = 0.43, 0.10, 0.40, 0.20, 2.20
    w = (W_IN - left - right - gap) / 2.0

    def box(x, y, ww, hh):
        return [x / W_IN, y / H_IN, ww / W_IN, hh / H_IN]

    axes = {"M": fig.add_axes(box(left, bottom, w, h))}
    axes["L"] = fig.add_axes(box(left + w + gap, bottom, w, h), sharey=axes["M"])
    fs = tk.FONT_SIZES_PT["tick"]
    for size, ax in axes.items():
        ax.grid(False)
        ax.set_xlim(*XLIM)
        ax.xaxis.set_major_locator(FixedLocator(range(int(XLIM[0]), int(XLIM[1]) + 1)))
        ax.set_xlabel("clearance, size %s (mm)" % size)
        for yy in (1.5, 2.5, 3.5):
            ax.axhline(yy, color=pc.HAIR, linewidth=0.5, zorder=0)
        for r in data["reference_lines"]:
            ax.axvline(r["values_mm"][size], color=pc.SLATEDEEP, linewidth=0.8,
                       linestyle=(0, LINE_DASH[r["style"]]) if LINE_DASH[r["style"]] else "-", zorder=1)
    axm, axl = axes["M"], axes["L"]
    axm.set_ylim(4.5, 0.5)
    axm.yaxis.set_major_locator(FixedLocator([1, 2, 3, 4]))
    axm.set_yticklabels(list(FAMILIES))
    axm.set_ylabel("neighbour family")
    axl.tick_params(axis="y", which="both", length=0, labelleft=False)

    for rec in data["values"]:
        ax = axes[rec["size"]]
        marker, ms, face, edge, mew = SERIES_STYLE[rec["series"]]
        x = rec["value"]
        if rec["kind"] == "joint_point":
            first, second = (FAMILIES.index(f) + 1 for f in rec["families"])
            ys = [(first + second) / 2.0]          # on the boundary between the two family rows
        else:
            ys = [FAMILIES.index(f) + 1 + SUBROW[rec["state"]] for f in rec["families"]]
        for y in ys:
            if rec["kind"] == "lower_bound":
                ax.plot([x, x + BOUND_LEN_MM], [y, y], color=edge, linewidth=tk.LINE_WIDTHS_PT["data"],
                        linestyle="-", solid_capstyle="butt", zorder=2)
                ax.annotate("\u2265", xy=(x, y), xytext=(-ms / 2.0 - 1.6, 0), textcoords="offset points",
                            ha="right", va="center_baseline", fontsize=fs, color=pc.SLATEDEEP)
            ax.plot([x], [y], linestyle="none", marker=marker, markersize=ms, markerfacecolor=face,
                    markeredgecolor=edge, markeredgewidth=mew, zorder=3, clip_on=False)
            if rec["kind"] == "joint_point":
                ax.annotate("F2\u2013F3", xy=(x, y), xytext=(ms / 2.0 + 2.0, 0), textcoords="offset points",
                            ha="left", va="center_baseline", fontsize=fs, color=pc.SLATEDEEP, zorder=3,
                            bbox=dict(boxstyle="square,pad=0.12", facecolor=pc.PAPER_HEX, edgecolor=pc.PAPER_HEX,
                                      linewidth=0.0))

    tk.tk_panel_label(axm, "a")
    tk.tk_panel_label(axl, "b")

    handles, labels = [], []
    for key in ("R10", "R11_es", "R11_boundary", "R12_links", "R12_arm"):
        marker, ms, face, edge, mew = SERIES_STYLE[key]
        handles.append(Line2D([], [], linestyle="none", marker=marker, markersize=ms, markerfacecolor=face,
                              markeredgecolor=edge, markeredgewidth=mew))
        labels.append(LEGEND_LABEL[key])
    handles.append(Line2D([], [], linestyle="none"))
    labels.append("")
    for r in data["reference_lines"]:
        dash = LINE_DASH[r["style"]]
        handles.append(Line2D([], [], color=pc.SLATEDEEP, linewidth=0.8,
                              linestyle=(0, dash) if dash else "-"))
        labels.append(r["label"])
    centre = (left + (W_IN - left - right) / 2.0) / W_IN
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(centre, 1.0 - 0.03 / H_IN), ncol=3,
               frameon=False, fontsize=tk.FONT_SIZES_PT["legend"], handlelength=2.4, columnspacing=1.1,
               borderaxespad=0.0)
    return fig


def main():
    data = build()
    data_rel = pc.dump_json(OUT_JSON, data)
    fig = plot(data)
    for a_ in fig.axes:  # axes background patches have a 'none' edge, which writes /CA 0
        a_.patch.set_visible(False)
    outputs = pc.save(fig, STEM)

    numbers = {size: {fam: [] for fam in FAMILIES} for size in SIZES}
    for rec in data["values"]:
        for fam in rec["families"]:
            shown = ("\u2265 %g" % rec["value"]) if rec["kind"] == "lower_bound" else rec["value"]
            numbers[rec["size"]][fam].append({"state": rec["state"], "series": rec["series"], "value": shown,
                                              "joint_F2_F3": rec["kind"] == "joint_point"})
    numbers = {"minima_mm": numbers,
               "reference_lines_mm": {r["id"]: r["values_mm"] for r in data["reference_lines"]},
               "empty_cells": len(data["empty_cells"])}
    notes = [
        "Each value is typed into the script next to the paper lines that state it; the script checks the "
        "quoted text on every cited line before plotting. Provenance per value is in %s." % data_rel,
        "No interpolation: a family, size and revision state with no stated value is left empty (%d of 32 "
        "cells, listed in the data file)." % len(data["empty_cells"]),
        "A marker with a short stroke to the right and a '\u2265' sign is a lower bound as stated in the paper, "
        "not a point estimate; the stroke length (0.45 mm) is display only.",
        "Size L, R11 axis-seeded ES: the paper states one bound, \u2265 4.6869 mm, for all four families "
        "(05:25, 06:60); it is drawn once in each family row. The later boundary-seeded search found 1.9938 mm "
        "in F1 on the same geometry.",
        "R11 boundary-seeded F2/F3: \u2265 2.60 mm (M) and \u2265 3.63 mm (L) are bounds for the middle arm to "
        "both neighbours (06:62, 05:61) and are drawn in both rows.",
        "R12 links and barrels: 2.679 mm (M) is one minimum over F2 and F3 together (06:45), so it sits on the "
        "F2/F3 row boundary, labelled F2\u2013F3; each family's own minimum is at least this value. 4.014 mm (L) "
        "is drawn the same way, but its family is inferred: 06:45 and 06:65 give only the governing body "
        "middle_link2, which is the body of the Size M F2/F3 minimum.",
        "Metrics: R10 and R11 axis-seeded values are python-fcl minima (exact-solver values, where stated, are "
        "in the data file). The R11 boundary values 0.6452, 0.5618 and 1.9938 mm are the 4-decimal values of "
        "the 'Exact / 4-dec' column (05:42), whose FCL / pinch column gives 0.65, 0.56 and 1.99 mm; the "
        "appendix (09:21) heads the same column 'Exact', while table 06:49 says python-fcl unless marked exact. "
        "The differences are at most 0.03 mm and do not show at this scale. R12 values carry no metric mark.",
        "Colour: grey = superseded states (R10 f1538f1, R11 3239eae axis-seeded ES), vermilion = R11 "
        "boundary-seeded search (the breach), green open markers = provisional R12 9564dd1 (review not "
        "converged). Open circle = links and barrels; open triangle = all-arm including the fixed saddle ball.",
        "Within a family row, the four sub-rows (R10, R11 ES, R11 boundary, R12, top to bottom) are display "
        "offsets only.",
        "Reference lines: 2.0 mm margin (solid), links floors 2.50 mm M / 3.50 mm L (dashed), all-arm floors "
        "2.10 mm M / 2.50 mm L (dotted); the floors are the R12 pins at glove1 9564dd1 cad/parameters.py:193-194.",
        "Not plotted: " + "; ".join("%s (%s)" % (n["what"], n["why"]) for n in data["not_plotted"]) + ".",
    ]
    sources = sorted({p for rec in data["values"] for p in rec["provenance"]}
                     | {p for r in data["reference_lines"] for p in r["provenance"]}
                     | {data["families"]["provenance"]})
    pc.write_sidecar(STEM, __file__, width_in=W_IN, height_in=H_IN, dpi=300, data=[OUT_JSON],
                     sources=sources, numbers=numbers, notes=notes, extra={"data_file": data_rel})
    print("wrote", data_rel, *outputs, "figures/%s.json" % STEM)


if __name__ == "__main__":
    main()
