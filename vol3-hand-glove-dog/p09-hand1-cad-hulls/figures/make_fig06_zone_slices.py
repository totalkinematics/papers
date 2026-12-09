"""Figure 6: guard refusal boundary against exact FCL contact on four joint-space slices.

Reads figures/data/fig06_zone_slices.npz and .json, written by
compute_fig06_zone_slices.py: FCL ground truth from trimesh/python-fcl with the
contact rule of tests/test_clash.py::contacts, and the guard as
not cad.kinematics.self_collision_free(q), on 0.5 degree grids. Each cell is
classed TN/TP/FP/FN. The ink line is the 0.5 level of the FCL contact field
(edge-padded so that it reaches the slice edge); crosses are the repository's
own test poses on each slice. Class counts, the 82,684-pose total, FN = 0 and
the three exact onsets are re-derived from the arrays and checked against the
json and the paper before anything is drawn.
"""

import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402

STEM = "fig06_zone_slices"
ORDER = ("i", "ii", "iii", "iv")
PANEL_LETTER = {"i": "a", "ii": "b", "iii": "c", "iv": "d"}
STEP = 0.5
LABEL = {
    "pinky_mcp_flex": "pinky MCP flexion (\u00b0)",
    "pinky_pip_flex": "pinky PIP flexion (\u00b0)",
    "index_mcp_abd": "index abduction (\u00b0)",
    "middle_mcp_abd": "middle abduction (\u00b0)",
    "thumb_cmc_rot": "thumb rotation (\u00b0)",
    "thumb_cmc_abd": "thumb abduction (\u00b0)",
    "index_mcp_flex": "index MCP flexion (\u00b0)",
}
FIXED_NAME = {"thumb_cmc_rot": "rotation", "thumb_mcp_flex": "MCP"}
TICKS = {
    "i": ([0, 30, 60, 90], [0, 50, 100]),
    "ii": ([-15, 0, 15], [-10, 0, 10]),
    "iii": ([0, 30, 60, 90], [0, 20, 40, 60]),
    "iv": ([0, 20, 40, 60], [0, 30, 60, 90]),
}
PAPER_TOTAL = 82684
PAPER_ONSETS = {"i": (98.38, 88.35), "iii": (9.82,)}
CLASS_NAMES = ("TN", "TP", "FP", "FN")
CONTOUR_LW = 0.45
# Slice (i) inset: 6 x 6 cells at the joint limits (MCP 90, PIP 100), where both onsets are
# defined. Its contour is drawn without edge padding, so it ends at the joint limits.
INSET_LIM = {"x": (87.25, 90.25), "y": (97.25, 100.25)}


def classes(z, k):
    f, g = z[k + "_fcl"].astype(bool), z[k + "_guard"].astype(bool)
    return np.where(f, np.where(g, 1, 3), np.where(g, 2, 0)).astype(np.uint8)


def descent_pt(fig, text_artist):
    """Descent below the baseline that matplotlib uses for va='bottom' (max of the line and 'lp')."""
    r = fig.canvas.get_renderer()
    fp = text_artist.get_fontproperties()
    d1 = r.get_text_width_height_descent(text_artist.get_text(), fp, ismath=False)[2]
    d2 = r.get_text_width_height_descent("lp", fp, ismath=False)[2]
    return max(d1, d2) * 72.0 / fig.dpi


def check(d, z):
    """Everything printed or drawn is re-derived here first."""
    S = {s["key"]: s for s in d["slices"]}
    total, out = 0, {}
    for k in ORDER:
        s = S[k]
        cls = classes(z, k)
        x, y = z[k + "_x"], z[k + "_y"]
        if cls.shape != (s["ny"], s["nx"]) or len(x) != s["nx"] or len(y) != s["ny"]:
            raise SystemExit("slice %s: array shape differs from the json" % k)
        if not (np.allclose(np.diff(x), STEP) and np.allclose(np.diff(y), STEP)):
            raise SystemExit("slice %s: grid step is not %.1f deg" % (k, STEP))
        counts = {n: int((cls == i).sum()) for i, n in enumerate(CLASS_NAMES)}
        if counts != s["counts"]:
            raise SystemExit("slice %s: counts %r differ from the json %r" % (k, counts, s["counts"]))
        if counts["FN"] != 0:
            raise SystemExit("slice %s has false negatives" % k)
        # test poses that fall on the grid must agree with the FCL field
        for t in s["test_poses"]:
            ix, iy = (t["x"] - x[0]) / STEP, (t["y"] - y[0]) / STEP
            if abs(ix - round(ix)) < 1e-9 and abs(iy - round(iy)) < 1e-9:
                if bool(z[k + "_fcl"][int(round(iy)), int(round(ix))]) != bool(t["contact"]):
                    raise SystemExit("slice %s: test pose %r disagrees with the grid" % (k, t))
        total += cls.size
        out[k] = counts
    if total != PAPER_TOTAL or total != d["total_poses"] or d["false_negatives"] != 0:
        raise SystemExit("total %d poses / FN %d differ from the paper" % (total, d["false_negatives"]))
    if d["fcl_contacts_outside_documented_pairs"] != 0:
        raise SystemExit("FCL contacts outside the documented zone pairs")
    onsets = {}
    for k, want in PAPER_ONSETS.items():
        got = [o["fcl_onset_deg"] for o in S[k]["onsets"]]
        if len(got) != len(want) or any(round(g, 2) != w for g, w in zip(got, want)):
            raise SystemExit("slice %s: onsets %r differ from the paper %r" % (k, got, want))
        if any(o["bracket_width_deg"] > 1e-5 for o in S[k]["onsets"]):
            raise SystemExit("slice %s: onset bracket too wide" % k)
        onsets[k] = got
    if round(S["iii"]["onsets"][0]["fcl_onset_deg"], 4) != 9.8185:
        raise SystemExit("rotation onset differs from the paper's 9.8185 deg")
    return S, out, total, onsets


def main():
    tk = C.setup_style()
    pal = tk.TK_PALETTE
    with open(os.path.join(C.DATA_DIR, "fig06_zone_slices.json")) as fh:
        d = json.load(fh)
    z = np.load(os.path.join(C.DATA_DIR, "fig06_zone_slices.npz"))
    S, counts, total, onsets = check(d, z)

    from matplotlib.colors import ListedColormap
    from matplotlib.transforms import ScaledTranslation
    colours = ["#FFFFFF", "#" + tk.TK_PLATE_TONES["neutral"][2], pal["sky"], pal["vermilion"]]
    cmap = ListedColormap(colours)

    W, H = tk.WIDE_WIDTH_IN, 2.25
    LM, GAPP, RM = 0.45, 0.53, 0.09
    PW = (W - LM - 3 * GAPP - RM) / 4.0
    PH = 1.16          # the longest y label (index MCP flexion) is 1.12 in at 8 pt
    B = 0.78
    fig = C.manual_figure(W, H)
    over = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    over.set_xlim(0.0, W)
    over.set_ylim(0.0, H)
    over.set_axis_off()

    def extent(k):
        x, y = z[k + "_x"], z[k + "_y"]
        h = STEP / 2.0
        return (float(x[0] - h), float(x[-1] + h), float(y[0] - h), float(y[-1] + h))

    def draw_slice(ax, k, pad=True):
        x, y = z[k + "_x"], z[k + "_y"]
        ext = extent(k)
        # "nearest" resamples the class grid at the save dpi in the PDF as well (600 dpi,
        # cells stay hard-edged); "none" would embed the raw 0.5 deg grid at 10-170 dpi,
        # below the 300 dpi floor (rubric G2) and smoothed by some PDF viewers.
        ax.imshow(classes(z, k), cmap=cmap, vmin=-0.5, vmax=3.5, origin="lower", extent=ext,
                  interpolation="nearest", aspect="auto", zorder=1)
        if pad:
            f = np.pad(z[k + "_fcl"].astype(float), 1, mode="edge")
            xp = np.concatenate([[x[0] - STEP], x, [x[-1] + STEP]])
            yp = np.concatenate([[y[0] - STEP], y, [y[-1] + STEP]])
        else:
            f, xp, yp = z[k + "_fcl"].astype(float), x, y
        ax.contour(xp, yp, f, levels=[0.5], colors=[tk.INK], linewidths=CONTOUR_LW,
                   linestyles="solid", zorder=3)
        ax.set_xlim(ext[0], ext[1])
        ax.set_ylim(ext[2], ext[3])
        ax.grid(False)
        return ext

    def crosses(ax, k):
        for t in S[k]["test_poses"]:
            ax.plot([t["x"]], [t["y"]], marker="x", ms=4.0, mew=0.8, color=tk.INK,
                    linestyle="none", clip_on=False, zorder=6)

    axes, x0s = {}, {}
    for n, k in enumerate(ORDER):
        x0 = LM + n * (PW + GAPP)
        x0s[k] = x0
        ax = fig.add_axes([x0 / W, B / H, PW / W, PH / H])
        axes[k] = ax
        ext = draw_slice(ax, k)
        if k != "i":
            crosses(ax, k)
        # top and right edges of the sampled domain (hairline; the axes keep no top/right spines)
        ax.plot([ext[0], ext[1], ext[1]], [ext[3], ext[3], ext[2]], color=tk.HAIR, lw=0.5,
                linestyle="-", solid_joinstyle="miter", clip_on=False, zorder=4)
        s = S[k]
        ax.set_xlabel(LABEL[s["x_joint"]])
        ax.set_ylabel(LABEL[s["y_joint"]])
        ax.set_xticks(TICKS[k][0])
        ax.set_yticks(TICKS[k][1])
        lab = tk.tk_panel_label(ax, "(%s)" % PANEL_LETTER[k], dx_pt=0.0, dy_pt=4.0)
        if s["fixed"]:
            # single baseline matching all panels: compact fixed-joint note beside panel letter
            w_lab = C.text_size_in(fig, lab)[0]
            base_pt = 4.0 + descent_pt(fig, lab)
            if len(s["fixed"]) == 1:
                j, v = next(iter(s["fixed"].items()))
                note_s = "thumb %s %g\u00b0" % (FIXED_NAME[j], v)
            else:
                note_s = "rot %g\u00b0, MCP %g\u00b0" % (
                    s["fixed"]["thumb_cmc_rot"], s["fixed"]["thumb_mcp_flex"])
            trans = ax.transAxes + ScaledTranslation(w_lab + 0.05, base_pt / 72.0, fig.dpi_scale_trans)
            ax.text(0.0, 1.0, note_s, transform=trans, ha="left", va="baseline", fontsize=7,
                    color=tk.SLATEDEEP)

    # ---- slice (i): the whole contact set is a 10-cell corner, so magnify it ------------
    ax = axes["i"]
    ix0, iy0, iw = 0.10, 0.12, 0.58
    axin = fig.add_axes([(x0s["i"] + ix0) / W, (B + iy0) / H, iw / W, iw / H])
    draw_slice(axin, "i", pad=False)
    crosses(axin, "i")
    axin.set_xlim(*INSET_LIM["x"])
    axin.set_ylim(*INSET_LIM["y"])
    for sp in axin.spines.values():
        sp.set_visible(True)
        sp.set_color(tk.SLATE)
        sp.set_linewidth(0.5)
    pip_on, mcp_on = onsets["i"]
    axin.set_xticks([mcp_on])
    axin.set_xticklabels(["%.2f\u00b0" % mcp_on])
    axin.set_yticks([pip_on])
    axin.set_yticklabels(["%.2f\u00b0" % pip_on])
    axin.tick_params(axis="x", which="both", bottom=False, labelbottom=False, top=True, labeltop=True,
                     labelsize=7, labelcolor=tk.INK, color=tk.INK, length=3.0, width=0.6, pad=1.5)
    axin.tick_params(axis="y", which="both", left=False, labelleft=False, right=True, labelright=True,
                     labelsize=7, labelcolor=tk.INK, color=tk.INK, length=3.0, width=0.6, pad=1.5)
    axin.minorticks_off()
    from matplotlib.patches import Rectangle
    (zx0, zx1), (zy0, zy1) = INSET_LIM["x"], INSET_LIM["y"]
    ax.add_patch(Rectangle((zx0, zy0), zx1 - zx0, zy1 - zy0, fill=False, ec=tk.SLATE, lw=0.5,
                           clip_on=False, zorder=5))
    ext = extent("i")
    corner = (ext[0] + (ix0 + iw) / PW * (ext[1] - ext[0]), ext[2] + (iy0 + iw) / PH * (ext[3] - ext[2]))
    ax.plot([zx0, corner[0]], [zy0, corner[1]], color=tk.SLATE, lw=0.4, linestyle="-", zorder=5,
            clip_on=False)

    # ---- slice (iii): exact rotation onset at abduction 0 --------------------------------
    # 45 degree leader: it passes between the test poses at (30, 18) and (45, 18) and the
    # label sits in the clear field above the refusal band.
    lead = 30.0 * PH / (extent("iii")[3] - extent("iii")[2]) * 72.0
    tk.tk_annotate(axes["iii"], "onset\n%.2f\u00b0" % onsets["iii"][0], (onsets["iii"][0], 0.0),
                   offset=(lead, lead), dot=False, fontsize=7)

    # ---- key ------------------------------------------------------------------------------
    SWW, SWH, TXG, COLG = 0.13, 0.085, 0.05, 0.22
    CAPH = 0.7275 * 7.0 / 72.0
    row1 = [("patch", 0, "TN: both clear"), ("patch", 1, "TP: both in contact"),
            ("patch", 2, "FP: guard refuses a clear pose"), ("patch", 3, "FN: guard accepts a contact")]
    row2 = [("line", None, "FCL boundary"), ("marker", None, "repository test pose")]
    summary = "%d FN in %s poses" % (d["false_negatives"], format(total, ","))
    renderer = fig.canvas.get_renderer()

    def width(s, size=7.0):
        t = over.text(0, 0, s, fontsize=size)
        w = t.get_window_extent(renderer=renderer).width / fig.dpi
        t.remove()
        return w

    colw = []
    for c in range(4):
        ws = [width(row1[c][2])] + ([width(row2[c][2])] if c < len(row2) else [])
        colw.append(max(ws))
    xs = [LM]
    for c in range(1, 4):
        xs.append(xs[-1] + SWW + TXG + colw[c - 1] + COLG)
    if xs[-1] + SWW + TXG + colw[-1] > W - RM:
        raise SystemExit("key too wide")
    y1, y2 = 0.215, 0.075
    for c, (kind, ci, s) in enumerate(row1):
        ym = y1 + CAPH / 2.0
        over.add_patch(Rectangle((xs[c], ym - SWH / 2.0), SWW, SWH, fc=colours[ci],
                                 ec=tk.HAIR if ci == 0 else colours[ci], lw=0.5, zorder=3))
        over.text(xs[c] + SWW + TXG, y1, s, fontsize=7, color=tk.INK, va="baseline")
    for c, (kind, ci, s) in enumerate(row2):
        ym = y2 + CAPH / 2.0
        if kind == "line":
            over.plot([xs[c], xs[c] + SWW], [ym, ym], color=tk.INK, lw=CONTOUR_LW * 1.6,
                      linestyle="-", solid_capstyle="butt")
        else:
            over.plot([xs[c] + SWW / 2.0], [ym], marker="x", ms=4.0, mew=0.8, color=tk.INK,
                      linestyle="none")
        over.text(xs[c] + SWW + TXG, y2, s, fontsize=7, color=tk.INK, va="baseline")
    over.text(W - RM, y2, summary, fontsize=7, color=tk.INK, ha="right", va="baseline")

    # y labels must not run past their axes
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    for k, a in axes.items():
        bb = a.yaxis.label.get_window_extent(renderer=renderer)
        pos = a.get_window_extent(renderer=renderer)
        if bb.y0 < pos.y0 - 2 or bb.y1 > pos.y1 + 2:
            raise SystemExit("y label of (%s) is longer than its axes: label y %.1f..%.1f px, axes y %.1f..%.1f px"
                             % (k, bb.y0, bb.y1, pos.y0, pos.y1))
    C.assert_text_inside(fig)
    paths = C.save(fig, STEM, dpi=600)

    prov = {
        "figure_type": "data (computed from repository geometry and code)",
        "sources": d["sources"] + [
            C.paper_source("sections/06_verification.tex",
                           "caption: class colours, 0.5 deg grids, 82,684 poses; onsets 98.38/88.35/9.82 deg"),
            C.paper_source("sections/10_appendix.tex", "Table tab11_zones onsets"),
        ],
        "data": ["figures/data/fig06_zone_slices.npz", "figures/data/fig06_zone_slices.json"],
        "data_command": d["command"],
        "method": ("Classes per cell: TN = both clear, TP = both contact, FP = guard refuses an FCL-clear "
                   "pose, FN = guard accepts an FCL contact. Ink line: 0.5 level of the 0/1 FCL contact "
                   "field on the cell-centred grid, edge-padded by one cell so it meets the slice edge "
                   "(the sampled boundary is uncertain by half a cell, 0.25 deg); the slice (i) inset uses "
                   "the unpadded field, so its line ends at the joint limits MCP 90 deg / PIP 100 deg. "
                   "Crosses: test poses of tests/test_clash.py on each slice (slice (i): drawn in the "
                   "magnified inset only). Onsets: bisection of the FCL contact to < 1e-5 deg along the "
                   "slice edge (data json). The PNG is written at 600 dpi because a 0.5 deg cell is about "
                   "2 px wide at 300 dpi; the PDF embeds the class maps resampled (nearest) at the same "
                   "600 dpi. The top and right hairlines mark the sampled domain edge."),
        "checks": {"class_counts": counts, "total_poses": total, "false_negatives": d["false_negatives"],
                   "fcl_contacts_outside_documented_pairs": d["fcl_contacts_outside_documented_pairs"],
                   "onsets_deg": onsets, "geometry_identical_to_paper_commit":
                       d["geometry_identical_to_paper_commit"]},
        "numbers": [
            {"printed": "%.2f\u00b0" % onsets["i"][0], "value": onsets["i"][0], "class": "computed; matches tex",
             "anchor": "sections/06_verification.tex (98.38 deg exact onset); tab11_zones"},
            {"printed": "%.2f\u00b0" % onsets["i"][1], "value": onsets["i"][1], "class": "computed; matches tex",
             "anchor": "sections/06_verification.tex (88.35 deg onset); tab11_zones"},
            {"printed": "onset %.2f\u00b0" % onsets["iii"][0], "value": onsets["iii"][0],
             "class": "computed; matches tex", "anchor": "sections/06_verification.tex (9.82 deg, 9.8185 deg)"},
            {"printed": summary, "class": "computed; matches tex",
             "anchor": "sections/06_verification.tex caption (82684 total poses; 0 FN observed)"},
        ],
        "colours": dict(zip(CLASS_NAMES, colours)),
        "layout": {"width_in": W, "height_in": H, "panel_w_in": round(PW, 4), "panel_h_in": PH,
                   "dpi_png": 600},
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(p, C.PAPER_DIR) for p in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)
    print("ok", paths, counts, total)


if __name__ == "__main__":
    main()
