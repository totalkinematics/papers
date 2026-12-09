"""Fig. 5 (sections/06 l.14): clearance d_links between an outer finger's links and
barrels and the middle-finger capsules over the flexed-and-abducted slice, before
(R11 3239eae) and after (provisional R12 9564dd1) the outboard elbow-stack step.

Rows F1 (index arm vs middle finger) and F4 (ring arm vs middle finger); columns
Size M R11, Size M R12, Size L R11, Size L R12. Every cell, panel minimum and
witness value is read from data/ (p11sweep.py, gate.py); the 2.0 mm margin and the
2.50 / 3.50 mm links floors are parsed from cad/parameters.py at R12.

Run from the paper folder:  python3 -B figures/scripts/fig05_heatmaps.py
"""
import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import re  # noqa: E402

import numpy as np  # noqa: E402

import matplotlib  # noqa: E402

# Headless backend: the macosx default truncates figure sizes to whole pixels at figure.dpi.
matplotlib.use("Agg")
import p11common as pc  # noqa: E402
import p11plot as pp  # noqa: E402
import p11label as pl  # noqa: E402
import gate  # noqa: E402

STEM = "fig_outer_finger_flexed_abducted_pinch_clearance_heatmap_before_after_outboard_elbow_step"
W_IN, H_IN = pc.WIDTH["wide"], 3.80
DPI = 300
UPSAMPLE = 6

ROWS = ("F1", "F4")
COLS = (("M", "r11"), ("M", "r12"), ("L", "r11"), ("L", "r12"))
FLEX = {"F1": "index", "F4": "ring"}
OTHER = {"F1": "ring", "F4": "index"}
ROW_LABEL = {"F1": "F1 · index arm", "F4": "F4 · ring arm"}

# Witnesses drawn as stars, with the value printed in the paper at R11. Only witnesses that
# follow the slice recipe are cells of this slice; M_F4_simple (index at HAND_HOME, middle
# abduction -0.5 deg, not bisected) is not, so it appears in Fig. 3 only (see NOTES).
STARS = {
    ("M", "F1"): (("r11_M_F1_min", "M_F1_min", "0.6452"),),
    ("M", "F4"): (("r11_M_F4_min", "M_F4_min", "0.5618"),),
    ("L", "F1"): (("r11_L_F1_min", "L_F1_min", "1.9938"),),
    ("L", "F4"): (),
}
AWAY = {"F1": -15.0, "F4": 15.0}  # far finger splayed away from the middle finger (ring -, index +)

# Layout (inches)
X0, PW, G_IN, G_OUT = 0.60, 1.35, 0.10, 0.24
PH, ROW_GAP, B_ROW = 1.08, 0.12, 1.10
STAR_MS, TRI_MS, TRI_BIG = 7.0, 5.5, 9.5


def col_x(c):
    x = X0
    for k in range(c):
        x += PW + (G_OUT if k == 1 else G_IN)
    return x


def row_y(r):
    return B_ROW + (1 - r) * (PH + ROW_GAP)


def r12_constants():
    """PINCH_CLEARANCE (l.84) and NEIGHBOR_LINK_MIN_CLEARANCE_MM (l.194) at R12."""
    lines = (pc.rev_root("r12") / "cad" / "parameters.py").read_text().splitlines()
    m = re.match(r"PINCH_CLEARANCE = ([\d.]+)\s", lines[83])
    f = re.match(r'NEIGHBOR_LINK_MIN_CLEARANCE_MM = \{"M": ([\d.]+), "L": ([\d.]+)\}', lines[193])
    if not (m and f):
        raise SystemExit("R12 parameters.py l.84 / l.194 changed: %r / %r" % (lines[83][:60], lines[193][:80]))
    return float(m.group(1)), {"M": float(f.group(1)), "L": float(f.group(2))}


def norm(v):
    """Piecewise-linear diverging scale: 0-2 mm -> 0-0.5, 2-6 mm -> 0.5-1 (clipped)."""
    v = np.asarray(v, dtype=float)
    u = np.where(v < 2.0, 0.25 * v, 0.5 + 0.125 * (v - 2.0))
    return np.clip(u, 0.0, 1.0)


def panel_path(rev, size, fam, pip=100, nbmcp=-10, nbpip=0):
    tag = "%s_%s_%s_pip%d_nbmcp%+d_nbpip%d" % (rev, size, fam, pip, nbmcp, nbpip)
    return pc.DATADIR / "sweeps" / (tag + ".npz"), pc.DATADIR / "sweeps" / (tag + ".json"), tag


def load_panel(rev, size, fam, **kw):
    npz, js, tag = panel_path(rev, size, fam, **kw)
    z = np.load(npz)
    meta = json.loads(js.read_text())
    if meta["rev"] != rev or meta["commit"] != pc.COMMITS[rev] or meta["size"] != size or meta["family"] != fam:
        raise SystemExit("%s: header does not match its name" % tag)
    s = z["status"]
    if np.isin(s, (3, 4)).any():
        raise SystemExit("%s: cells outside HAND_RANGE or the firmware box" % tag)
    ok = s == 0
    if not np.isfinite(z["d_links"][ok]).all():
        raise SystemExit("%s: non-finite clearance in an ok cell" % tag)
    return dict(tag=tag, npz=npz, json=js, mcp=z["mcp"], abd=z["abd"], d=z["d_links"], s=s, meta=meta)


def panel_rgb(p, cmap):
    vals = np.where(p["s"] == 0, p["d"], np.nan)
    rgb = pp.rgb_from_cmap(vals, cmap, norm, bad_rgb=(1.0, 1.0, 1.0))
    for code, hexc in ((1, "#FFFFFF"), (2, pc.HAIR), (5, pc.SLATE)):
        rgb[p["s"] == code] = (np.array(pp.hex_rgb(hexc)) * 255.0 + 0.5).astype(np.uint8)
    return np.repeat(np.repeat(rgb, UPSAMPLE, axis=0), UPSAMPLE, axis=1)


def hatch_polygon(p):
    """Staircase outline of the beyond-taper cells (status 1), contiguous from the top."""
    s, mcp, abd = p["s"], p["mcp"], p["abd"]
    dm, da = 0.5 * (mcp[1] - mcp[0]), 0.5 * (abd[1] - abd[0])
    cols = [j for j in range(s.shape[1]) if (s[:, j] == 1).any()]
    if cols != list(range(cols[0], cols[-1] + 1)):
        raise SystemExit("%s: beyond-taper columns are not contiguous" % p["tag"])
    top = abd[-1] + da
    verts = [(mcp[cols[0]] - dm, top), (mcp[cols[-1]] + dm, top)]
    for j in reversed(cols):
        i1 = int(np.argmax(s[:, j] == 1))
        if not (s[i1:, j] == 1).all():
            raise SystemExit("%s: beyond-taper cells not contiguous in column %d" % (p["tag"], j))
        verts += [(mcp[j] + dm, abd[i1] - da), (mcp[j] - dm, abd[i1] - da)]
    return verts


def draw_map(ax, p, cmap, floor, margin, step=0.5):
    from matplotlib.patches import Polygon
    mcp, abd = p["mcp"], p["abd"]
    dm, da = 0.5 * (mcp[1] - mcp[0]), 0.5 * (abd[1] - abd[0])
    ext = (mcp[0] - dm, mcp[-1] + dm, abd[0] - da, abd[-1] + da)
    ax.imshow(panel_rgb(p, cmap), extent=ext, origin="lower", interpolation="none", aspect="auto", zorder=0)
    ax.add_patch(Polygon(hatch_polygon(p), closed=True, zorder=1, hatch="////", hatchcolor=pc.SLATE,
                         **pp.solid("#FFFFFF")))
    ok = p["s"] == 0
    dmask = np.ma.masked_where(~ok, p["d"])
    lo, hi = float(p["d"][ok].min()), float(p["d"][ok].max())
    X, Y = np.meshgrid(mcp, abd)
    minor = [round(v, 2) for v in np.arange(step, 6.0 + 1e-6, step)
             if abs(v - margin) > 1e-9 and abs(v - floor) > 1e-9 and lo < v < hi]
    drawn = {"minor": minor, "margin": [], "floor": []}
    if minor:
        ax.contour(X, Y, dmask, levels=minor, colors=[pc.SLATEDEEP], linewidths=0.35,
                   linestyles="solid", zorder=2)
    if lo < floor < hi:
        ax.contour(X, Y, dmask, levels=[floor], colors=[pc.INK], linewidths=0.9,
                   linestyles=[(0, tuple(pc.tk.TK_DASHES["ink"]))], zorder=2.1)
        drawn["floor"] = [floor]
    if lo < margin < hi:
        ax.contour(X, Y, dmask, levels=[margin], colors=[pc.INK], linewidths=pp.LW["data"],
                   linestyles="solid", zorder=2.2)
        drawn["margin"] = [margin]
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    return drawn, (lo, hi)


def star_points(size, fam, W):
    flex, other = FLEX[fam], OTHER[fam]
    out = []
    for key, name, printed in STARS[(size, fam)]:
        w = W[key]
        # joints a witness leaves out sit at HAND_HOME, which is 0 deg for every finger joint
        q = {k: float(w["q"].get(k, 0.0)) for k in ("%s_%s" % (f, j) for f in ("index", "middle", "ring")
                                                      for j in ("abd", "mcp", "pip"))}
        if w["family"] != fam or w["size"] != size:
            raise SystemExit("%s is not a %s %s witness" % (key, size, fam))
        recipe = (abs(q["%s_pip" % flex] - 100.0) < 1e-9 and abs(q["middle_mcp"] + 10.0) < 1e-9
                  and abs(q["middle_pip"]) < 1e-9 and abs(q["%s_abd" % other] - AWAY[fam]) < 1e-9)
        if not recipe:
            raise SystemExit("%s does not follow the panel recipe (PIP 100, middle -10/0, far finger 15 away)" % key)
        abd = q["%s_abd" % flex] * (1.0 if fam == "F4" else -1.0)
        if abd < 0:
            raise SystemExit("%s abduction is not inward" % key)
        r11 = w["by_revision"]["r11"]["d_links_fcl"]
        dec = len(printed.split(".")[1])
        if abs(r11 - float(printed)) > 0.5 * 10 ** -dec + 1e-4:
            raise SystemExit("%s: printed %s but witnesses.json has %.4f at R11" % (key, printed, r11))
        out.append(dict(key=key, name=name, printed=printed, mcp=q["%s_mcp" % flex], abd=abd,
                        values={rev: {k: w["by_revision"][rev][k] for k in ("d_links_fcl", "d_links_exact",
                                                                             "link_item", "link_seg")}
                                for rev in ("r10", "r11", "r12")}))
    return out


def main():
    pc.style()
    gate.require("witness")
    gate.require("slices")
    import matplotlib
    from matplotlib.lines import Line2D
    from matplotlib.patches import Polygon

    margin, floors = r12_constants()
    if margin != 2.0 or floors != {"M": 2.50, "L": 3.50}:
        raise SystemExit("R12 margin/floors differ from the caption: %r %r" % (margin, floors))
    cmap = matplotlib.colormaps["tk_diverging"]
    W = json.loads((pc.DATADIR / "witnesses.json").read_text())["witnesses"]

    fig = pc.figure(W_IN, H_IN)
    fig.set_layout_engine("none")
    labels_all, problems, numbers, data_paths, corner_tags = [], [], {"panels": {}}, [], []
    axes = {}
    for r, fam in enumerate(ROWS):
        for c, (size, rev) in enumerate(COLS):
            ax = pp.add_axes_in(fig, col_x(c), row_y(r), PW, PH)
            ax.grid(False)
            p = load_panel(rev, size, fam)
            data_paths += [p["npz"], p["json"]]
            drawn, (lo, hi) = draw_map(ax, p, cmap, floors[size], margin)
            ax.set_xticks([0, 20, 40, 60, 80])
            ax.set_yticks([0, 5, 10, 15])
            if r == 0:
                ax.tick_params(axis="x", labelbottom=False)
            if c > 0:
                ax.tick_params(axis="y", labelleft=False)
            axes[(fam, size, rev)] = ax

            ref = p["meta"]["refined"]
            stars = star_points(size, fam, W)
            placer = pl.Placer(ax, free=pl.free_cells(p["s"], p["mcp"], p["abd"]))
            tri = (ref["mcp"], ref["abd_inward"])
            at_star = [s for s in stars if abs(s["mcp"] - tri[0]) < 1.0 and abs(s["abd"] - tri[1]) < 0.3]
            star_kw = dict(pp.STAR_FILLED if fam == "F1" else pp.STAR_OPEN)
            star_kw["markersize"] = STAR_MS
            tri_kw = dict(pp.TRIANGLE)
            tri_kw["markersize"] = TRI_BIG if at_star else TRI_MS
            ax.plot([tri[0]], [tri[1]], zorder=5, clip_on=False, **tri_kw)
            if not at_star:
                placer.add_marker(tri, 0.5 * TRI_MS + 0.5)
            r_star = 0.5 * TRI_BIG + 0.5 if at_star else 0.5 * STAR_MS
            for s in stars:
                ax.plot([s["mcp"]], [s["abd"]], zorder=5.2, clip_on=False, **star_kw)
                placer.add_marker((s["mcp"], s["abd"]), r_star)
            # panel minimum: printed in the top-right corner (always on hatched cells)
            ctag, cbox = pp.corner_tag(ax, dict(pp.TRIANGLE, markersize=TRI_MS), "%.3f" % ref["d_links_fcl"])
            placer.add_box_pt(cbox)
            corner_tags.append(ctag)
            # star labels: name and printed value before; recomputed value after
            for s in stars:
                if rev == "r11":
                    placer.place("%s\n%s" % (s["name"], s["printed"]), (s["mcp"], s["abd"]),
                                 shrink=r_star + 0.6, alternatives=(s["printed"],),
                                 tag=p["tag"] + " " + s["name"])
                else:
                    placer.place("%.3f" % s["values"][rev]["d_links_fcl"], (s["mcp"], s["abd"]),
                                 shrink=r_star + 0.6, tag=p["tag"] + " " + s["name"])
            labels_all += placer.labels
            problems += placer.problems
            numbers["panels"][p["tag"]] = {
                "revision": rev, "commit": pc.COMMITS[rev], "size": size, "family": fam,
                "counts": p["meta"]["counts"], "ok_range_mm": [lo, hi], "contours_drawn": drawn,
                "refined_min": {k: ref[k] for k in ("mcp", "abd_inward", "nb_abd", "d_links_fcl",
                                                    "d_links_exact", "item", "seg", "q")},
                "refined_min_at_star": [s["name"] for s in at_star],
                "grid_min": p["meta"]["grid_min"],
                "stars": [{"name": s["name"], "key": s["key"], "mcp": s["mcp"], "abd_inward": s["abd"],
                           "value_fcl": s["values"][rev]["d_links_fcl"],
                           "value_exact": s["values"][rev]["d_links_exact"],
                           "printed": s["printed"] if rev == "r11" else "%.3f" % s["values"][rev]["d_links_fcl"]}
                          for s in stars],
                "labels": placer.log,
            }

    # ---------------- headers, row labels, axis labels ----------------
    H = H_IN
    top = row_y(0) + PH
    heads = []
    for g, size in enumerate(("M", "L")):
        xa, xb = col_x(2 * g), col_x(2 * g + 1) + PW
        heads.append(fig.text(0.5 * (xa + xb) / W_IN, (top + 0.215) / H, "Size %s" % size, ha="center",
                              va="bottom", fontsize=pp.FS["panel"], fontweight="bold", color=pc.INK))
        fig.add_artist(Line2D([xa / W_IN, xb / W_IN], [(top + 0.185) / H] * 2, transform=fig.transFigure,
                              color=pc.HAIR, lw=pp.LW["axis"], linestyle="-", solid_capstyle="butt"))
    for c, (size, rev) in enumerate(COLS):
        txt = ("before · R11 %s" if rev == "r11" else "after · R12 %s") % pc.SHORT[rev]
        heads.append(fig.text((col_x(c) + 0.5 * PW) / W_IN, (top + 0.05) / H, txt, ha="center", va="bottom",
                              fontsize=pp.FS["tick"], color=pc.INK))
    for r, fam in enumerate(ROWS):
        yc = row_y(r) + 0.5 * PH
        heads.append(fig.text(0.07 / W_IN, yc / H, ROW_LABEL[fam], rotation=90, ha="left", va="center",
                              fontsize=pp.FS["panel"], fontweight="bold", color=pc.INK))
    ymid = 0.5 * (row_y(1) + row_y(0) + PH)
    heads.append(fig.text(0.255 / W_IN, ymid / H, "inward abduction (°)", rotation=90, ha="left",
                          va="center", fontsize=pp.FS["label"], color=pc.INK))
    xmid = 0.5 * (col_x(0) + col_x(3) + PW)
    heads.append(fig.text(xmid / W_IN, (B_ROW - 0.265) / H, "MCP flexion of the flexing finger (°)",
                          ha="center", va="top", fontsize=pp.FS["label"], color=pc.INK))

    # ---------------- colour bar (drawn as an opaque image) ----------------
    cb_x, cb_y, cb_w, cb_h = X0, 0.40, 1.50, 0.085
    cax = pp.add_axes_in(fig, cb_x, cb_y, cb_w, cb_h)
    u = np.linspace(0.0, 1.0, 1024)
    grad = (cmap(u)[:, :3] * 255.0 + 0.5).astype(np.uint8)[None, :, :].repeat(4, axis=0)
    cax.imshow(grad, extent=(0, 1, 0, 1), origin="lower", interpolation="none", aspect="auto", zorder=0)
    ext = 0.055
    cax.add_patch(Polygon([(1.0, 0.0), (1.0 + ext, 0.5), (1.0, 1.0)], closed=True, clip_on=False,
                          zorder=1, **pp.solid(matplotlib.colors.to_hex(cmap(1.0)))))
    ticks = [0, 0.5, 1, 1.5, 2, 3, 4, 5, 6]
    cax.set_xlim(0.0, 1.0)
    cax.set_ylim(0.0, 1.0)
    cax.set_xticks([float(norm(t)) for t in ticks])
    cax.set_xticklabels(["%g" % t for t in ticks])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)
    cax.tick_params(axis="x", length=2.0, width=0.5, color=pc.SLATEDEEP, labelsize=pp.FS["tick"],
                    labelcolor=pc.SLATEDEEP, pad=1.5)
    cax.grid(False)
    cb_lab = fig.text((cb_x + 0.5 * cb_w) / W_IN, (cb_y + cb_h + 0.05) / H, "link clearance (mm)",
                      ha="center", va="bottom", fontsize=pp.FS["label"], color=pc.INK)

    # ---------------- key ----------------
    keys = []
    rows_y = (0.62, 0.47, 0.32, 0.17)
    xa, xb = 2.62, 4.80
    star_k = dict(pp.STAR_FILLED, markersize=STAR_MS)
    tri_k = dict(pp.TRIANGLE, markersize=TRI_MS)
    keys.append(pp.key_entry(fig, xa - 0.06, rows_y[0], star_k, "recorded witness (F1 filled, F4 open)",
                             gap_in=0.22))
    fig.add_artist(Line2D([(xa + 0.07) / W_IN], [rows_y[0] / H], transform=fig.transFigure,
                          **dict(pp.STAR_OPEN, markersize=STAR_MS)))
    keys.append(pp.key_entry(fig, xa, rows_y[1], tri_k, "panel minimum"))
    keys.append(pp.key_entry(fig, xa, rows_y[2], None, "0.5 mm contours",
                             line=dict(color=pc.SLATEDEEP, lw=0.35, linestyle="-")))
    keys.append(pp.key_entry(fig, xa, rows_y[3], None, "2.0 mm pinch margin",
                             line=dict(color=pc.INK, lw=pp.LW["data"], linestyle="-", solid_capstyle="butt")))
    keys.append(pp.key_entry(fig, xb, rows_y[0], None, "links floor 2.50 M / 3.50 L",
                             line=dict(color=pc.INK, lw=0.9, linestyle=(0, tuple(pc.tk.TK_DASHES["ink"])))))
    keys.append(pp.key_entry(fig, xb, rows_y[1], None, "beyond abduction taper",
                             swatch=dict(hatch="////", hatchcolor=pc.SLATE, facecolor="#FFFFFF",
                                         edgecolor=pc.SLATE, linewidth=0.4)))
    keys.append(pp.key_entry(fig, xb, rows_y[2], None, "no feasible middle placement", swatch=pp.solid(pc.HAIR)))
    keys.append(pp.key_entry(fig, xb, rows_y[3], None, "rider through a digit", swatch=pp.solid(pc.SLATE)))
    keys.append(fig.text(cb_x / W_IN, 0.12 / H, "R12 panels are provisional", ha="left", va="center",
                         fontsize=pp.FS["legend"], color=pc.SLATEDEEP))

    # ---------------- checks ----------------
    probs = pp.check_labels(fig, heads + keys + [cb_lab], name="layout")
    probs += pp.check_labels(fig, labels_all + corner_tags + heads + keys + [cb_lab], name="all")
    problems += probs

    outs = pp.save_checked(fig, STEM, dpi=DPI)
    numbers["pinch_margin_mm"] = margin
    numbers["links_floor_mm"] = floors
    numbers["colour_scale"] = {"map": "tk_diverging", "piecewise": "0-2 mm -> lower half, 2-6 mm -> upper half",
                               "clip_above_mm": 6.0}
    numbers["label_problems"] = problems
    sources = [{"repo": "glove1", "commit": pc.COMMITS["r12"], "path": "cad/parameters.py", "lines": "84, 194",
                "sha256": pc.sha256(pc.rev_root("r12") / "cad" / "parameters.py")}]
    notes = [
        "Cells: FCL check distance d_links (links and link2 barrel of the flexing arm vs the three middle-finger "
        "capsules) on the 1 deg x 0.25 deg grid; middle abduction bisected toward the flexing finger to "
        "hand_gap >= 0 (tolerance 1e-4 deg); flexing PIP 100, middle MCP -10 / PIP 0, far finger 15 deg away, "
        "thumb at HAND_HOME (p11sweep.py).",
        "Triangles: refined panel minimum (projected Nelder-Mead from the five lowest cells), re-certified with "
        "the exact solver; its FCL value is printed in the top-right corner of each panel. In the R11 panels the "
        "minimum lies within 0.3 deg of a recorded witness (enlarged triangle behind the star): M F4 0.5593 FCL / "
        "0.5821 exact vs M_F4_min 0.5618 / 0.5683; M F1 0.6440 / 0.6678 vs M_F1_min 0.6452 (recorded) / 0.6570; "
        "L F1 equals L_F1_min (1.9938). The FCL minima a few thousandths below the recorded witnesses are "
        "facet effects of the conservative circumscribed meshes; the exact solver puts the witnesses lower.",
        "Stars: recorded witnesses at their exact off-grid q; R11 panels print the value given in the paper, "
        "R12 panels the recomputed FCL value at the same q (3 decimals). M_F4_simple (50 deg, 6.0 deg; 1.24 mm) "
        "is not drawn: it holds the index finger at HAND_HOME (0 deg) and the middle abduction at -0.5 deg "
        "instead of the slice recipe, so it is not a cell of this slice (the R11 slice value at its (mcp, abd) "
        "is 0.917 mm). It is drawn in Fig. 3.",
        "Grey cells: no feasible middle placement (status 2). Dark grey cells: the posture is infeasible because a "
        "strapped rider passes through a digit (status 5, Scene.feasible false); the caption names only status 2.",
        "The colour scale follows the caption (piecewise linear, 2.0 mm at the centre); it is deliberately not "
        "symmetric about the centre value.",
    ]
    pc.write_sidecar(STEM, __file__, width_in=W_IN, height_in=H_IN, dpi=DPI,
                     data=data_paths + [pc.DATADIR / "witnesses.json", pc.DATADIR / "gate_log.json"],
                     sources=sources, numbers=numbers, notes=notes,
                     extra={"gate": {"witness": True, "slices": True}})
    print("wrote", outs, "label problems:", len(problems))


if __name__ == "__main__":
    main()
