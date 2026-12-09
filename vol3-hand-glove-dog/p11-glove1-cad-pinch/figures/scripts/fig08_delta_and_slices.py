"""Fig. 8 (sections/09 l.37): sensitivity and trade-off checks for the provisional R12
outboard elbow-stack step (R12 9564dd1 vs R11 3239eae).

(a) R12 - R11 clearance difference for the four PIP-100 panels of Fig. 5, zero-centred
    diverging scale; (b) Size M before/after maps at flexing PIP 60, 80 and 100 (F1, F4);
(c) ring arm to pinky minimum clearance before and after the -4.5 mm ring step, against
    the R11 bounds stated in the text; (d) Size M R12 F4 maps at three middle-finger
    postures with the R12 barrel witness and Reviewer A's posture.

Every value is read from data/ (p11sweep.py, gate.py). Run from anywhere:
    python3 -B figures/scripts/fig08_delta_and_slices.py
"""
import sys

sys.dont_write_bytecode = True

import json  # noqa: E402

import numpy as np  # noqa: E402

import matplotlib  # noqa: E402

# Headless backend: the macosx default truncates figure sizes to whole pixels at figure.dpi.
matplotlib.use("Agg")
import p11common as pc  # noqa: E402
import p11plot as pp  # noqa: E402
import p11label as pl  # noqa: E402
import gate  # noqa: E402
import fig05_heatmaps as f5  # noqa: E402

STEM = "fig_clearance_delta_maps_and_pip_slices"
W_IN, H_IN = pc.WIDTH["wide"], 5.95
DPI = 300

X0 = 0.62
# (a) four difference maps
PW_A, PH_A, GA_IN, GA_OUT = 1.20, 0.80, 0.10, 0.18
# (b) 2 x 6 PIP maps
PW_B, PH_B, GB_IN, GB_OUT, GB_ROW = 0.87, 0.62, 0.06, 0.18, 0.07
# (c) pinky dot plot and (d) neighbour-posture maps
PW_C, X_D, PW_D, GD = 1.50, 2.86, 1.12, 0.10
PH_D = 0.80

Y_A = H_IN - 0.36 - PH_A                  # bottom of the (a) maps
Y_B = Y_A - 0.42 - 0.40 - (2 * PH_B + GB_ROW)  # bottom of the lower (b) row
Y_D = Y_B - 0.42 - 0.30 - PH_D            # bottom of (c) and (d)

STATED = {"M": 19.50, "L": 21.29}  # sections/05 l.61, l.66; 06 l.63; 09 l.40, l.44 (text, no repo source)
TRI_MS, STAR_MS, TRI_BIG = 5.0, 7.0, 9.5   # TRI_BIG: minimum drawn behind a witness marker (as in Fig. 5)
MAX_PIECES = 4  # a difference contour level that breaks into more pieces is flat within FCL noise
DIAMOND = dict(marker="D", markersize=4.6, markerfacecolor="#FFFFFF", markeredgecolor=pc.INK,
               markeredgewidth=0.75, linestyle="none")
NB_PANELS = ((0, 20), (20, 20), (0, 30))  # middle (MCP, PIP), degrees


def xa_col(c):
    x = X0
    for k in range(c):
        x += PW_A + (GA_OUT if k == 1 else GA_IN)
    return x


def xb_col(c):
    x = X0
    for k in range(c):
        x += PW_B + (GB_OUT if k % 2 == 1 else GB_IN)
    return x


def yb_row(r):
    return Y_B + (1 - r) * (PH_B + GB_ROW)


def xd_col(c):
    return X_D + c * (PW_D + GD)


def ticks_off(ax, left=True, bottom=True):
    if not left:
        ax.tick_params(axis="y", labelleft=False)
    if not bottom:
        ax.tick_params(axis="x", labelbottom=False)


def status_rgb(rgb, s):
    for code, hexc in ((1, "#FFFFFF"), (2, pc.HAIR), (5, pc.SLATE)):
        rgb[s == code] = (np.array(pp.hex_rgb(hexc)) * 255.0 + 0.5).astype(np.uint8)
    return np.repeat(np.repeat(rgb, f5.UPSAMPLE, axis=0), f5.UPSAMPLE, axis=1)


def draw_delta(ax, p11, p12, vmax, cmap):
    """R12 - R11 on cells that are ok in both revisions; status cells as in Fig. 5."""
    from matplotlib.patches import Polygon
    if not (p11["s"] == p12["s"]).all():
        raise SystemExit("%s / %s: status maps differ between revisions" % (p11["tag"], p12["tag"]))
    if not (np.array_equal(p11["mcp"], p12["mcp"]) and np.array_equal(p11["abd"], p12["abd"])):
        raise SystemExit("%s / %s: grids differ" % (p11["tag"], p12["tag"]))
    s, mcp, abd = p11["s"], p11["mcp"], p11["abd"]
    ok = s == 0
    d = np.where(ok, p12["d"] - p11["d"], np.nan)

    def nrm(v):
        return np.clip(0.5 + 0.5 * np.asarray(v, dtype=float) / vmax, 0.0, 1.0)

    rgb = status_rgb(pp.rgb_from_cmap(d, cmap, nrm, bad_rgb=(1.0, 1.0, 1.0)), s)
    dm, da = 0.5 * (mcp[1] - mcp[0]), 0.5 * (abd[1] - abd[0])
    ext = (mcp[0] - dm, mcp[-1] + dm, abd[0] - da, abd[-1] + da)
    ax.imshow(rgb, extent=ext, origin="lower", interpolation="none", aspect="auto", zorder=0)
    ax.add_patch(Polygon(f5.hatch_polygon(p11), closed=True, zorder=1, hatch="////", hatchcolor=pc.SLATE,
                         **pp.solid("#FFFFFF")))
    import contourpy
    X, Y = np.meshgrid(mcp, abd)
    dmask = np.ma.masked_where(~ok, d)
    lo, hi = float(np.nanmin(d)), float(np.nanmax(d))
    cands = [v for v in (1.0, 2.0, 3.0, 4.0, 5.0) if lo < v < hi]
    gen = contourpy.contour_generator(X, Y, dmask)
    pieces = {v: len(gen.lines(v)) for v in cands}
    levels = [v for v in cands if pieces[v] <= MAX_PIECES]
    omitted = [v for v in cands if pieces[v] > MAX_PIECES]
    if levels:
        ax.contour(X, Y, dmask, levels=levels, colors=[pc.SLATEDEEP], linewidths=0.35, linestyles="solid",
                   zorder=2)
    unchanged = 0.01
    if lo < unchanged < hi:
        ax.contour(X, Y, dmask, levels=[unchanged], colors=[pc.INK], linewidths=0.6, linestyles="solid",
                   zorder=2.1)
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    return d, dict(min=lo, max=hi, median=float(np.nanmedian(d)), n_ok=int(ok.sum()),
                   n_unchanged=int((np.abs(d) < unchanged).sum()), n_negative=int((d < 0).sum()),
                   n_below_minus_1um=int((d < -1e-6).sum()), contour_levels=levels, unchanged_level=unchanged,
                   contour_pieces={str(k): v for k, v in pieces.items()}, omitted_noisy_levels=omitted)


def head(fig, x_in, y_in, text, *, bold=False, size=None, ha="center"):
    return fig.text(x_in / W_IN, y_in / H_IN, text, ha=ha, va="bottom", fontsize=size or pp.FS["tick"],
                    fontweight="bold" if bold else "normal", color=pc.INK)


def rule(fig, xa, xb, y):
    from matplotlib.lines import Line2D
    fig.add_artist(Line2D([xa / W_IN, xb / W_IN], [y / H_IN] * 2, transform=fig.transFigure, color=pc.HAIR,
                          lw=pp.LW["axis"], linestyle="-", solid_capstyle="butt"))


def letter(fig, y_in, text):
    return fig.text(0.06 / W_IN, y_in / H_IN, text, ha="left", va="bottom", fontsize=pp.FS["panel"],
                    fontweight="bold", color=pc.INK)


def main():
    pc.style()
    gate.require("witness")
    gate.require("slices")
    import matplotlib
    from matplotlib.lines import Line2D

    margin, floors = f5.r12_constants()
    if margin != 2.0 or floors != {"M": 2.50, "L": 3.50}:
        raise SystemExit("R12 margin/floors differ from the caption: %r %r" % (margin, floors))
    cmap = matplotlib.colormaps["tk_diverging"]
    W = json.loads((pc.DATADIR / "witnesses.json").read_text())["witnesses"]

    fig = pc.figure(W_IN, H_IN)
    fig.set_layout_engine("none")
    texts, labels_all, corner_tags, problems, data_paths = [], [], [], [], []
    numbers = {"a": {}, "b": {}, "c": {}, "d": {}}

    # ---------------------------------------------------------------- (a) R12 - R11
    pairs = [(size, fam) for size in ("M", "L") for fam in ("F1", "F4")]
    loaded = {}
    for size, fam in pairs:
        for rev in ("r11", "r12"):
            p = f5.load_panel(rev, size, fam)
            loaded[(rev, size, fam)] = p
            data_paths += [p["npz"], p["json"]]
    allv = []
    for size, fam in pairs:
        a, b = loaded[("r11", size, fam)], loaded[("r12", size, fam)]
        ok = (a["s"] == 0) & (b["s"] == 0)
        allv.append((b["d"] - a["d"])[ok])
    vmax = float(pc.tk.symmetric_limits(np.concatenate(allv))[1])
    top_a = Y_A + PH_A
    texts.append(letter(fig, top_a + 0.06, "a"))
    for c, (size, fam) in enumerate(pairs):
        ax = pp.add_axes_in(fig, xa_col(c), Y_A, PW_A, PH_A)
        ax.grid(False)
        d, st = draw_delta(ax, loaded[("r11", size, fam)], loaded[("r12", size, fam)], vmax, cmap)
        ax.set_xticks([0, 20, 40, 60, 80])
        ax.set_yticks([0, 5, 10, 15])
        ticks_off(ax, left=(c == 0))
        texts.append(head(fig, xa_col(c) + 0.5 * PW_A, top_a + 0.05,
                          "Size %s · %s" % (size, f5.ROW_LABEL[fam].replace(" arm", ""))))
        tag_txt = "min Δ %.3f" % (abs(st["min"]) if abs(st["min"]) < 5e-4 else st["min"])
        ctag, _ = pp.corner_tag(ax, None, tag_txt)
        corner_tags.append(ctag)
        numbers["a"]["%s_%s" % (size, fam)] = st
    texts.append(fig.text(0.20 / W_IN, (Y_A + 0.5 * PH_A) / H_IN, "inward\nabduction (°)", rotation=90,
                          ha="center", va="center", fontsize=pp.FS["label"], color=pc.INK, linespacing=1.1))
    texts.append(fig.text((X0 + 0.5 * (xa_col(3) + PW_A - X0)) / W_IN, (Y_A - 0.20) / H_IN,
                          "MCP flexion of the flexing finger (°)", ha="center", va="top",
                          fontsize=pp.FS["label"], color=pc.INK))
    dbar_ticks = [-5, -2.5, 0, 2.5, 5]
    _, dlab = pp.image_colorbar(fig, xa_col(3) + PW_A + 0.10, Y_A, 0.075, PH_A, cmap,
                                lambda v: 0.5 + 0.5 * v / vmax, dbar_ticks,
                                ticklabels=["−5", "−2.5", "0", "2.5", "5"], label="R12 − R11 (mm)",
                                vertical=True)
    texts.append(dlab)

    # ---------------------------------------------------------------- (b) PIP slices
    top_b = yb_row(0) + PH_B
    texts.append(letter(fig, top_b + 0.20, "b"))
    for g, pip in enumerate((60, 80, 100)):
        xa_, xb_ = xb_col(2 * g), xb_col(2 * g + 1) + PW_B
        texts.append(head(fig, 0.5 * (xa_ + xb_), top_b + 0.215, "flexing PIP %d°" % pip, bold=True,
                          size=pp.FS["tick"]))
        rule(fig, xa_, xb_, top_b + 0.19)
    for r, fam in enumerate(("F1", "F4")):
        for c in range(6):
            pip = (60, 80, 100)[c // 2]
            rev = ("r11", "r12")[c % 2]
            ax = pp.add_axes_in(fig, xb_col(c), yb_row(r), PW_B, PH_B)
            ax.grid(False)
            p = f5.load_panel(rev, "M", fam, pip=pip)
            if pip != 100:
                data_paths += [p["npz"], p["json"]]
            drawn, (lo, hi) = f5.draw_map(ax, p, cmap, floors["M"], margin, step=1.0)
            ax.set_xticks([0, 40, 80])
            ax.set_yticks([0, 15])
            ticks_off(ax, left=(c == 0), bottom=(r == 1))
            ref = p["meta"]["refined"]
            ax.plot([ref["mcp"]], [ref["abd_inward"]], zorder=5, clip_on=False,
                    **dict(pp.TRIANGLE, markersize=TRI_MS))
            ctag, _ = pp.corner_tag(ax, dict(pp.TRIANGLE, markersize=4.2), "%.3f" % ref["d_links_fcl"],
                                    pad_pt=1.5, gap_pt=1.5, inner_pt=1.0)
            corner_tags.append(ctag)
            if r == 0:
                texts.append(head(fig, xb_col(c) + 0.5 * PW_B, top_b + 0.04,
                                  "before · R11" if rev == "r11" else "after · R12"))
            numbers["b"][p["tag"]] = {
                "revision": rev, "commit": pc.COMMITS[rev], "family": fam, "flex_pip": pip,
                "ok_range_mm": [lo, hi], "contours_drawn": drawn, "counts": p["meta"]["counts"],
                "refined_min": {k: ref[k] for k in ("mcp", "abd_inward", "nb_abd", "d_links_fcl", "d_links_exact",
                                                    "item", "seg")}}
    for r, fam in enumerate(("F1", "F4")):
        texts.append(fig.text(0.07 / W_IN, (yb_row(r) + 0.5 * PH_B) / H_IN, f5.ROW_LABEL[fam].replace(" arm", ""),
                              rotation=90, ha="left", va="center", fontsize=pp.FS["tick"], fontweight="bold",
                              color=pc.INK))
    texts.append(fig.text(0.27 / W_IN, (Y_B + PH_B + 0.5 * GB_ROW) / H_IN, "inward abduction (°)", rotation=90,
                          ha="left", va="center", fontsize=pp.FS["label"], color=pc.INK))
    texts.append(fig.text((X0 + 0.5 * (xb_col(5) + PW_B - X0)) / W_IN, (Y_B - 0.20) / H_IN,
                          "MCP flexion of the flexing finger (°), Size M", ha="center", va="top",
                          fontsize=pp.FS["label"], color=pc.INK))
    # which PIP binds, per revision and family
    bind = {}
    for fam in ("F1", "F4"):
        for rev in ("r11", "r12"):
            vals = {pip: numbers["b"]["%s_M_%s_pip%d_nbmcp-10_nbpip0" % (rev, fam, pip)]["refined_min"]["d_links_fcl"]
                    for pip in (60, 80, 100)}
            bind["%s_%s" % (rev, fam)] = {"minima_fcl": vals, "binding_pip": min(vals, key=vals.get)}
    numbers["b"]["binding"] = bind

    # ---------------------------------------------------------------- (c) pinky
    axc = pp.add_axes_in(fig, X0, Y_D, PW_C, PH_D)
    top_d = Y_D + PH_D
    texts.append(letter(fig, top_d + 0.12, "c"))
    texts.append(head(fig, X0 + 0.5 * PW_C, top_d + 0.11, "ring arm to pinky"))
    pinky = {}
    for size in ("M", "L"):
        for rev in ("r11", "r12"):
            jp = pc.DATADIR / "sweeps" / ("pinky_%s_%s.json" % (rev, size))
            m = json.loads(jp.read_text())
            if m["rev"] != rev or m["commit"] != pc.COMMITS[rev] or m["size"] != size:
                raise SystemExit("%s: header does not match its name" % jp.name)
            pinky[(rev, size)] = m
            data_paths += [jp, jp.with_suffix(".csv")]
    ymap = {"M": 1.0, "L": 0.0}
    sq = dict(marker="s", markersize=4.6, markerfacecolor=pc.SLATE, markeredgecolor=pc.SLATE,
              markeredgewidth=0.0, linestyle="none")
    circ = pp.ring(ms=5.2, edge_pt=1.0, color=pc.PAL["green"])
    c_labels = []
    for size in ("M", "L"):
        y = ymap[size]
        v11 = pinky[("r11", size)]["min_links_fcl"]
        v12 = pinky[("r12", size)]["min_links_fcl"]
        axc.plot([v11, v12], [y, y], color=pc.SLATEDEEP, lw=0.6, linestyle="-", zorder=2,
                 solid_capstyle="butt")
        axc.plot([v11], [y], zorder=3, **sq)
        axc.plot([v12], [y], zorder=3, **circ)
        st = STATED[size]
        axc.plot([st, st], [y - 0.18, y + 0.18], color=pc.INK, lw=0.9, linestyle="-", zorder=2,
                 solid_capstyle="butt")
        if not v12 < v11:
            raise SystemExit("(c) label layout assumes R12 < R11 for Size %s" % size)
        c_labels.append(axc.annotate("%.2f" % v12, (v12, y), xytext=(2.0, -4.5), textcoords="offset points",
                                     ha="right", va="top", fontsize=pp.FS["tick"], color=pc.INK))
        c_labels.append(axc.annotate("%.2f" % v11, (v11, y), xytext=(-2.0, -4.5), textcoords="offset points",
                                     ha="left", va="top", fontsize=pp.FS["tick"], color=pc.INK))
        c_labels.append(axc.annotate("R11 stated ≥ %.2f" % st, (st, y + 0.18), xytext=(0, 1.5),
                                     textcoords="offset points", ha="center" if size == "M" else "right",
                                     va="bottom", fontsize=pp.FS["tick"], color=pc.SLATEDEEP))
        numbers["c"][size] = {
            "r11_min_links_fcl": v11, "r12_min_links_fcl": v12, "change_mm": v12 - v11,
            "r11_min_links_exact": pinky[("r11", size)]["min_links_exact"],
            "r12_min_links_exact": pinky[("r12", size)]["min_links_exact"],
            "all_arm_min_fcl": {r: pinky[(r, size)]["min_all_fcl"] for r in ("r11", "r12")},
            "argmin": {r: pinky[(r, size)]["argmin"] for r in ("r11", "r12")},
            "stated_r11_bound_text": st, "r11_below_stated_by_mm": st - v11,
            "grid": pinky[("r11", size)]["grid"], "held": pinky[("r11", size)]["held"],
            "n_admissible": pinky[("r11", size)]["n_admissible"]}
    axc.set_ylim(-0.45, 1.45)
    axc.set_yticks([1.0, 0.0])
    axc.set_yticklabels(["Size M", "Size L"])
    axc.set_xlim(17.6, 21.9)
    axc.set_xticks([18, 19, 20, 21])
    axc.tick_params(axis="y", length=0)
    axc.grid(False)
    axc.spines["left"].set_visible(False)
    c_xlab = fig.text((X0 + 0.5 * PW_C) / W_IN, (Y_D - 0.20) / H_IN, "links-to-pinky clearance (mm)",
                      ha="center", va="top", fontsize=pp.FS["label"], color=pc.INK)
    texts.append(c_xlab)

    # ---------------------------------------------------------------- (d) neighbour postures
    texts.append(fig.text((X_D - 0.06) / W_IN, (top_d + 0.12) / H_IN, "d", ha="right", va="bottom",
                          fontsize=pp.FS["panel"], fontweight="bold", color=pc.INK))
    barrel, rva = W["r12_M_F4_barrel"], W["r12_M_F4_pip30"]
    for c, (nm, npip) in enumerate(NB_PANELS):
        ax = pp.add_axes_in(fig, xd_col(c), Y_D, PW_D, PH_D)
        ax.grid(False)
        p = f5.load_panel("r12", "M", "F4", nbmcp=nm, nbpip=npip)
        data_paths += [p["npz"], p["json"]]
        drawn, (lo, hi) = f5.draw_map(ax, p, cmap, floors["M"], margin, step=1.0)
        ax.set_xticks([0, 20, 40, 60, 80])
        ax.set_yticks([0, 5, 10, 15])
        ticks_off(ax, left=(c == 0))
        texts.append(head(fig, xd_col(c) + 0.5 * PW_D, top_d + 0.11, "middle MCP %d°, PIP %d°" % (nm, npip)))
        ref = p["meta"]["refined"]
        placer = pl.Placer(ax, free=pl.free_cells(p["s"], p["mcp"], p["abd"]))
        mark = None
        if (nm, npip) == (0, 20):
            mark = ("barrel", barrel, dict(pp.STAR_OPEN, markersize=STAR_MS), 0.5 * STAR_MS)
        elif (nm, npip) == (0, 30):
            mark = ("reviewer_a", rva, DIAMOND, 2.9)
        tri_xy = (ref["mcp"], ref["abd_inward"])
        tri_ms, sep_pt = TRI_MS, None
        if mark:
            mq = mark[1]["q"]
            a_pt = pp.data_to_pt(ax, np.array([tri_xy, (mq["ring_mcp"], mq["ring_abd"])]))
            sep_pt = float(np.hypot(*(a_pt[0] - a_pt[1])))
            if sep_pt < 0.5 * TRI_MS + mark[3]:
                tri_ms = TRI_BIG
        ax.plot([tri_xy[0]], [tri_xy[1]], zorder=5, clip_on=False, **dict(pp.TRIANGLE, markersize=tri_ms))
        placer.add_marker(tri_xy, 0.5 * tri_ms + 0.5)
        ctag, cbox = pp.corner_tag(ax, dict(pp.TRIANGLE, markersize=TRI_MS), "%.3f" % ref["d_links_fcl"])
        placer.add_box_pt(cbox)
        corner_tags.append(ctag)
        entry = {"nb_mcp": nm, "nb_pip": npip, "counts": p["meta"]["counts"], "ok_range_mm": [lo, hi],
                 "contours_drawn": drawn,
                 "refined_min": {k: ref[k] for k in ("mcp", "abd_inward", "nb_abd", "d_links_fcl",
                                                     "d_links_exact", "item", "seg", "q")},
                 "minimum_marker_size_pt": tri_ms, "minimum_to_witness_pt": sep_pt}
        if mark:
            name, w, kw, r_pt = mark
            q = w["q"]
            x, y = q["ring_mcp"], q["ring_abd"]
            ax.plot([x], [y], zorder=5.2, clip_on=False, **kw)
            r_pt = max(r_pt, (0.5 * tri_ms + 0.5 + sep_pt) if tri_ms == TRI_BIG else 0.0)
            placer.add_marker((x, y), r_pt)
            v = w["by_revision"]["r12"]["d_links_fcl"]
            placer.place("%.4f" % v, (x, y), shrink=r_pt + 0.6, tag=p["tag"] + " " + name)
            j = int(np.argmin(np.abs(p["mcp"] - x)))
            i = int(np.argmin(np.abs(p["abd"] - y)))
            nb_grid = np.load(p["npz"])["nb_abd"]
            entry["marker"] = {"name": name, "q": q, "d_links_fcl_r12": v,
                               "d_links_exact_r12": w["by_revision"]["r12"]["d_links_exact"],
                               "nearest_cell": {"mcp": float(p["mcp"][j]), "abd": float(p["abd"][i]),
                                                "status": int(p["s"][i, j]), "d_links": float(p["d"][i, j]),
                                                "nb_abd": (float(nb_grid[i, j]) if np.isfinite(nb_grid[i, j])
                                                           else None)}}
            if name == "barrel":
                entry["marker"]["untilted_barrel_fcl"] = w["by_revision"]["r12"].get("untilted_barrel_fcl")
        labels_all += placer.labels
        problems += placer.problems
        numbers["d"][p["tag"]] = entry
    texts.append(fig.text((X_D - 0.50) / W_IN, (Y_D + 0.5 * PH_D) / H_IN, "inward\nabduction (°)", rotation=90,
                          ha="center", va="center", fontsize=pp.FS["label"], color=pc.INK, linespacing=1.1))
    texts.append(fig.text((X_D + 0.5 * (xd_col(2) + PW_D - X_D)) / W_IN, (Y_D - 0.20) / H_IN,
                          "ring MCP flexion (°), Size M, R12", ha="center", va="top",
                          fontsize=pp.FS["label"], color=pc.INK))

    # ---------------------------------------------------------------- key strip
    _, cb_lab = pp.image_colorbar(fig, X0, 0.36, 1.30, 0.075, cmap, f5.norm, [0, 1, 2, 3, 4, 5, 6],
                                  label="link clearance (mm), b and d", extend_max=True)
    texts.append(cb_lab)
    texts.append(fig.text(X0 / W_IN, 0.08 / H_IN, "R12 panels are provisional", ha="left", va="center",
                          fontsize=pp.FS["legend"], color=pc.SLATEDEEP))
    rows_y = (0.58, 0.44, 0.30, 0.16)
    k1, k2, k3 = 2.33, 3.57, 4.90   # right edge of the key at about 6.42 in, flush with the (d) maps
    keys = [
        pp.key_entry(fig, k1, rows_y[0], dict(pp.STAR_OPEN, markersize=STAR_MS), "R12 barrel witness"),
        pp.key_entry(fig, k1, rows_y[1], DIAMOND, "Reviewer A posture"),
        pp.key_entry(fig, k1, rows_y[2], dict(pp.TRIANGLE, markersize=TRI_MS), "panel minimum"),
        pp.key_entry(fig, k1, rows_y[3], sq, "R11 recomputed (c)"),
        pp.key_entry(fig, k2, rows_y[0], None, "2.0 mm pinch margin",
                     line=dict(color=pc.INK, lw=pp.LW["data"], linestyle="-", solid_capstyle="butt")),
        pp.key_entry(fig, k2, rows_y[1], None, "links floor 2.50 mm",
                     line=dict(color=pc.INK, lw=0.9, linestyle=(0, tuple(pc.tk.TK_DASHES["ink"])))),
        pp.key_entry(fig, k2, rows_y[2], None, "1 mm contours",
                     line=dict(color=pc.SLATEDEEP, lw=0.35, linestyle="-")),
        pp.key_entry(fig, k2, rows_y[3], None, "Δ = 0.01 mm contour (a)",
                     line=dict(color=pc.INK, lw=0.6, linestyle="-")),
        pp.key_entry(fig, k3, rows_y[0], None, "beyond abduction taper",
                     swatch=dict(hatch="////", hatchcolor=pc.SLATE, facecolor="#FFFFFF", edgecolor=pc.SLATE,
                                 linewidth=0.4)),
        pp.key_entry(fig, k3, rows_y[1], None, "no feasible middle placement", swatch=pp.solid(pc.HAIR)),
        pp.key_entry(fig, k3, rows_y[2], None, "rider through a digit", swatch=pp.solid(pc.SLATE)),
        pp.key_entry(fig, k3, rows_y[3], circ, "R12 (c)"),
    ]

    probs = pp.check_labels(fig, texts + keys, name="layout")
    probs += pp.check_labels(fig, texts + keys + labels_all + corner_tags + c_labels, name="all")
    problems += probs

    outs = pp.save_checked(fig, STEM, dpi=DPI)
    numbers["delta_vmax_mm"] = vmax
    numbers["pinch_margin_mm"] = margin
    numbers["links_floor_mm"] = floors
    numbers["label_problems"] = problems
    sources = [{"repo": "glove1", "commit": pc.COMMITS["r12"], "path": "cad/parameters.py", "lines": "84, 194",
                "sha256": pc.sha256(pc.rev_root("r12") / "cad" / "parameters.py")},
               {"paper": "sections/09_appendix.tex", "lines": "37-44",
                "note": "stated R11 ring-to-pinky bounds >= 19.50 mm M / >= 21.29 mm L (also sections/05 l.61, "
                        "l.66; sections/06 l.63); no source for these values was found in the glove1 repository"}]
    notes = [
        "(a) R12 minus R11 on cells that are ok in both revisions (status maps are identical); symmetric limits "
        "+/-%.3f mm from the data (tk_plot_style.symmetric_limits); thin contours every 1 mm; ink contour at "
        "+0.01 mm encloses the cells whose clearance is unchanged. A 1-mm level that breaks into more than %d "
        "pieces lies on a plateau that is flat within FCL faceting noise and is not drawn (Size M F4: the 3 mm "
        "level, 36 pieces; see numbers.a.*.omitted_noisy_levels). The smallest difference in any panel is "
        "-3e-15 mm (floating-point noise): the outboard step lowers d_links nowhere in the four slices."
        % (vmax, MAX_PIECES),
        "(b) Same scale and recipe as Fig. 5 (Size M, flexing PIP 60/80/100, middle MCP -10 / PIP 0, far finger "
        "15 deg away); contours every 1 mm. Corner values are the refined panel minima (FCL). At R11 PIP 100 "
        "binds for both families; at R12 the F4 minimum is at the plateau corner (90, 0) for every PIP, and the "
        "F1 minimum at PIP 80 (2.913 mm) is 0.008 mm below PIP 100 (2.921 mm): PIP 100 is not universally "
        "binding at R12.",
        "(c) Minimum d_links between the ring arm (links and link2 barrel) and the three pinky capsules over an "
        "admissible grid (ring abd -15..15 step 1, MCP -10..90 step 5, PIP 0..100 step 10; index abd +15; middle "
        "MCP 0 / PIP 0, abd bisected away from the ring when needed; pinky follows the ring in the hand model). "
        "Recomputed R11 minima (19.04 mm M, 19.87 mm L) are below the R11 bounds stated in the text "
        "(>= 19.50 / >= 21.29); see figure_manifest open_flags.",
        "(d) Size M, R12, F4 with the middle finger at the stated MCP/PIP and abduction bisected to contact; open "
        "star: R12 barrel witness (ring 20 deg / 15 deg, middle 0 / 20) at its recorded q; diamond: Reviewer A's "
        "posture (middle 0.165 / 30.012, ring 19.995 / 15.0 / PIP 99.976) drawn on the middle 0 / 30 panel. "
        "Labels print the R12 FCL value at the exact q. Where the panel minimum lies within a marker radius of "
        "the witness marker it is drawn as the large triangle behind it (as in Fig. 5); its value is the corner "
        "tag.",
        "Status colours as in Fig. 5: grey = no feasible middle placement, dark grey = a strapped rider passes "
        "through a digit (Scene.feasible false).",
    ]
    pc.write_sidecar(STEM, __file__, width_in=W_IN, height_in=H_IN, dpi=DPI,
                     data=data_paths + [pc.DATADIR / "witnesses.json", pc.DATADIR / "gate_log.json"],
                     sources=sources, numbers=numbers, notes=notes,
                     extra={"gate": {"witness": True, "slices": True},
                            "imports": {"fig05_heatmaps.py": pc.sha256(pc.SCRIPTS / "fig05_heatmaps.py")}})
    print("wrote", outs, "label problems:", len(problems))
    print(json.dumps(bind, indent=1))
    for k, v in numbers["d"].items():
        print(k, v["refined_min"]["d_links_fcl"], v.get("marker", {}).get("nearest_cell"))


if __name__ == "__main__":
    main()
