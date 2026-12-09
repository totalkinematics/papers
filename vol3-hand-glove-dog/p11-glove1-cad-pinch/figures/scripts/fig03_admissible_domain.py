"""Fig. 3 (sections/04 l.77): admissible (MCP flexion, inward abduction) slice of an
outer finger, with the abduction taper, the R11 and R12 search seeds and every
recorded witness.

Everything drawn is read from the pinned glove1 trees or from data/witnesses.json:
  taper constants   cad/parameters.py l.143-146 (identical at R10, R11, R12)
  taper function    cad/kinematics.py l.144 at R12
  R11 seeds, sigma  tests/test_clash.py l.437 and l.471 at R11
  R12 seeds         tests/test_clash.py l.471-473 at R12
  witness values    data/witnesses.json (gate.py witness stage)

Run from the paper folder:  python3 -B figures/scripts/fig03_admissible_domain.py
"""
import sys

sys.dont_write_bytecode = True

import ast  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402

import matplotlib  # noqa: E402

# Headless backend: the macosx default truncates figure sizes to whole pixels at figure.dpi.
matplotlib.use("Agg")
import p11common as pc  # noqa: E402
import p11plot as pp  # noqa: E402
import gate  # noqa: E402

STEM = "fig_admissible_domain_abduction_taper_and_boundary_witnesses"
W_IN, H_IN = pc.WIDTH["text"], 4.0
DPI = 300
FILL_ADM = "#BCC4DC"   # tk_sequential stop 3: admissible
BAND = pc.GRID          # zero-abduction plateau band

# Values printed in the paper (caption of Fig. 3); each must match the recomputed witness.
RECORDED = {
    "r10_M_F4_es": ("r10", "1.567", None),
    "r10_M_F1_es": ("r10", "1.801", None),
    "r11_M_F4_simple": ("r11", "1.24", None),
    "r11_M_F4_min": ("r11", "0.5618", None),
    "r11_M_F1_min": ("r11", "0.6452", None),
    "r11_L_F1_min": ("r11", "1.9938", None),
    "r12_M_F4_barrel": ("r12", "1.81", "untilted_barrel_fcl"),
}


def line_of(rev, relpath, lineno):
    lines = (pc.rev_root(rev) / relpath).read_text().splitlines()
    return lines[lineno - 1]


def taper_constants():
    """Parse parameters.py l.143-146 at each pinned commit; they must agree."""
    got = {}
    for rev in ("r10", "r11", "r12"):
        txt = "\n".join(line_of(rev, "cad/parameters.py", n) for n in range(143, 147))
        abd = ast.literal_eval(re.search(r"FINGER_ABD = (\{.*\})", txt).group(1))
        mcp = ast.literal_eval(re.search(r"FINGER_MCP = (\(.*\))", txt).group(1))
        free, zero = (float(v) for v in re.search(
            r"ABD_FREE_MCP, ABD_ZERO_MCP = ([-\d.]+), ([-\d.]+)", txt).groups())
        got[rev] = {"FINGER_ABD": abd, "FINGER_MCP": mcp, "ABD_FREE_MCP": free, "ABD_ZERO_MCP": zero}
    if not (got["r10"] == got["r11"] == got["r12"]):
        raise SystemExit("taper constants differ between revisions: %r" % got)
    kline = line_of("r12", "cad/kinematics.py", 144)
    want = "k = min(max((P.ABD_ZERO_MCP - mcp) / (P.ABD_ZERO_MCP - P.ABD_FREE_MCP), 0.0), 1.0)"
    if kline.strip() != want:
        raise SystemExit("kinematics.py l.144 at R12 is not the taper: %r" % kline)
    c = got["r12"]
    if c["FINGER_ABD"]["index"] != c["FINGER_ABD"]["ring"]:
        raise SystemExit("index and ring abduction limits differ")
    return c


def seeds_from_tests():
    l11 = line_of("r11", "tests/test_clash.py", 437)
    pairs = ast.literal_eval(re.search(r"in (\(\(.*\)\)):", l11).group(1))
    seeds11 = sorted({float(m) for m, _ in pairs})
    sig_line = line_of("r11", "tests/test_clash.py", 471)
    sigma0 = float(re.fullmatch(r"\s*sig = ([\d.]+)", sig_line).group(1))
    l12 = line_of("r12", "tests/test_clash.py", 471)
    seeds12 = [float(v) for v in ast.literal_eval(re.search(r"in (\(.*\)):", l12).group(1))]
    l12b = line_of("r12", "tests/test_clash.py", 473)
    if "sorted({0.0, fl_lo if fl_sign < 0 else fl_hi})" not in l12b:
        raise SystemExit("R12 test_clash l.473 no longer seeds abd 0 and the inward limit: %r" % l12b)
    return seeds11, sigma0, seeds12


def k_taper(c, mcp):
    lo, hi = c["ABD_FREE_MCP"], c["ABD_ZERO_MCP"]
    return min(max((hi - mcp) / (hi - lo), 0.0), 1.0)


def stars(c):
    W = json.loads((pc.DATADIR / "witnesses.json").read_text())["witnesses"]
    amax = c["FINGER_ABD"]["ring"][1]
    out = {}
    for name, (rev, printed, key) in RECORDED.items():
        w = W[name]
        f = "ring" if w["family"] == "F4" else "index"
        mcp, abd = w["q"]["%s_mcp" % f], w["q"]["%s_abd" % f]
        if (f == "ring" and abd < 0) or (f == "index" and abd > 0):
            raise SystemExit("%s abduction is not inward" % name)
        got = w["by_revision"][rev][key or "d_links_fcl"]
        decimals = len(printed.split(".")[1])
        tol = 0.5 * 10 ** -decimals + 1.0e-4
        if abs(got - float(printed)) > tol:
            raise SystemExit("%s: printed %s mm but witnesses.json has %.4f" % (name, printed, got))
        on_face = abs(abs(abd) - amax * k_taper(c, mcp)) < 1e-6
        if not on_face:
            raise SystemExit("%s is not on the taper face" % name)
        out[name] = {"family": w["family"], "size": w["size"], "mcp": mcp, "abd_inward": abs(abd),
                     "revision": rev, "commit": pc.COMMITS[rev], "value_key": key or "d_links_fcl",
                     "value_mm": got, "printed_mm": printed, "on_taper_face": on_face,
                     "source": w["source"]}
    return out


def draw_domain(ax, c, ylo, yhi):
    from matplotlib.patches import Polygon, Rectangle
    m0, m1 = c["FINGER_MCP"]
    free, zero = c["ABD_FREE_MCP"], c["ABD_ZERO_MCP"]
    amax = c["FINGER_ABD"]["ring"][1]
    # plateau band: plain below abd 0 and above the joint limit, hatched in between
    ax.add_patch(Rectangle((zero, ylo), m1 - zero, yhi - ylo, zorder=0.5, **pp.solid(BAND)))
    ax.add_patch(Polygon([(m0, 0), (m0, amax), (free, amax), (zero, 0)], closed=True, zorder=1,
                         **pp.solid(FILL_ADM)))
    ax.add_patch(Polygon([(free, amax), (zero, 0), (zero, amax)], closed=True, zorder=1.5,
                         hatch="////", hatchcolor=pc.SLATE, **pp.solid("#FFFFFF")))
    ax.add_patch(Rectangle((zero, 0), m1 - zero, amax, zorder=1.5, hatch="////",
                           hatchcolor=pc.SLATE, **pp.solid(BAND)))
    ax.plot([m0, m0, zero], [amax, 0, 0], color=pc.SLATEDEEP, lw=pp.LW["axis"], zorder=3,
            linestyle="-", solid_capstyle="butt")
    ax.plot([m0, free, zero, m1], [amax, amax, 0, 0], color=pc.INK, lw=pp.LW["data"], zorder=3,
            linestyle="-", solid_joinstyle="miter", solid_capstyle="butt")


def draw_seeds(ax, c, seeds12, clip=False):
    amax = c["FINGER_ABD"]["ring"][1]
    pts = []
    for m in seeds12:
        face = amax * k_taper(c, m)
        for a in sorted({0.0, face}):
            pts.append((m, a))
    xs, ys = zip(*pts)
    ax.plot(xs, ys, zorder=5.5, clip_on=clip, **pp.RING)
    return pts


def draw_stars(ax, S, ms=None, clip=False):
    for name, s in S.items():
        if name == "r10_M_F1_es":
            continue
        if name == "r10_M_F4_es":
            kw = dict(pp.STAR_HALF)
        elif s["family"] == "F1":
            kw = dict(pp.STAR_FILLED)
        else:
            kw = dict(pp.STAR_OPEN)
        if ms:
            kw["markersize"] = ms
        ax.plot([s["mcp"]], [s["abd_inward"]], zorder=5 if s["family"] == "F1" else 5.2,
                clip_on=clip, **kw)


def main():
    pc.style()
    gate.require("witness")
    import matplotlib.pyplot as plt  # noqa: F401
    from matplotlib.lines import Line2D

    c = taper_constants()
    seeds11, sigma0, seeds12 = seeds_from_tests()
    S = stars(c)
    m0, m1 = c["FINGER_MCP"]
    amax = c["FINGER_ABD"]["ring"][1]
    r10f4, r10f1 = S["r10_M_F4_es"], S["r10_M_F1_es"]
    if (r10f4["mcp"], r10f4["abd_inward"]) != (r10f1["mcp"], r10f1["abd_inward"]):
        raise SystemExit("R10 ring and index corners no longer coincide; draw two stars")

    fig = pc.figure("text", H_IN)
    fig.set_layout_engine("none")
    ax = pp.add_axes_in(fig, 0.50, 2.02, 3.98, 1.78)
    axb = pp.add_axes_in(fig, 1.98, 0.40, 2.50, 1.02)
    for a in (ax, axb):
        a.grid(False)

    # ---------------- panel a: whole slice ----------------
    ylo, yhi = -1.6, 16.6
    draw_domain(ax, c, ylo, yhi)
    for m in seeds11:
        ax.plot([m, m], [-1.35, -0.35], color=pc.SLATE, lw=pp.LW["data"], linestyle="-", solid_capstyle="butt",
                zorder=4, clip_on=False)
    seed_pts = draw_seeds(ax, c, seeds12)
    draw_stars(ax, S)
    ax.set_xlim(m0 - 2.0, m1 + 3.0)
    ax.set_ylim(ylo, yhi)
    ax.set_xticks(range(int(m0), int(m1) + 1, 10))
    ax.set_yticks([0, 5, 10, 15])
    ax.set_xlabel("MCP flexion of the flexing finger (°)")
    ax.set_ylabel("inward abduction (°)")

    bx = (38.0, 55.0, 4.8, 8.8)
    pp.outline_rect(ax, bx[0], bx[1], bx[2], bx[3])
    tag_b = ax.text(bx[1] + 0.8, bx[3] + 0.25, "b", ha="left", va="bottom", fontsize=pp.FS["tick"],
                    fontweight="bold", color=pc.INK, zorder=6)

    labs = []
    labs.append(pp.callout(ax, "R10 corners\nring %s mm\nindex %s mm" % (r10f4["printed_mm"], r10f1["printed_mm"]),
                           (r10f4["mcp"], r10f4["abd_inward"]), 120, 34, box=True, shrink=4.5))
    bar = S["r12_M_F4_barrel"]
    labs.append(pp.callout(ax, "R12-dev. ring barrel %s mm\n(middle MCP 0°, PIP 20°)" % bar["printed_mm"],
                           (bar["mcp"], bar["abd_inward"]), 0, 9, box=True, shrink=4.5))
    box = dict(pp.BOX)
    labs.append(ax.text(80.0, 11.6, "zero-abduction\nplateau: ES start\n90°, σ₀ = %.1f°" % sigma0,
                        ha="center", va="center", fontsize=pp.FS["tick"], color=pc.INK,
                        linespacing=1.12, bbox=box, zorder=6))
    labs.append(ax.text(50.0, 11.9, "excluded: beyond taper", ha="center", va="center",
                        fontsize=pp.FS["tick"], color=pc.INK, bbox=box, zorder=6))
    labs.append(ax.text(2.0, 6.0, "admissible", ha="center", va="center", fontsize=pp.FS["tick"],
                        color=pc.INK, zorder=6))
    labs.append(pp.callout(ax, "abduction taper |θ| ≤ 15°·k", (62.0, 2.4), 210, 15, shrink=0.0))
    labs.append(tag_b)
    tk = pc.tk
    tk.tk_panel_label(ax, "a", dx_pt=-30.0)

    # ---------------- panel b: detail of the R11 cluster ----------------
    draw_domain(axb, c, bx[2], bx[3])
    draw_seeds(axb, c, seeds12, clip=True)
    draw_stars(axb, S, clip=True)
    axb.set_xlim(bx[0], bx[1])
    axb.set_ylim(bx[2], bx[3])
    axb.set_xticks(range(38, 55, 2))
    axb.set_yticks([5, 6, 7, 8])
    axb.set_xlabel("MCP flexion (°)")
    axb.set_ylabel("abduction (°)")
    tk.tk_panel_label(axb, "b", dx_pt=-24.0)
    note = fig.text(2.14 / W_IN, 1.505 / H_IN, "boxed region of a; clearances at R11 (%s)" % pc.SHORT["r11"],
                    ha="left", va="bottom", fontsize=pp.FS["tick"], color=pc.SLATEDEEP)
    labsb = []
    s = S["r11_L_F1_min"]
    labsb.append(pp.callout(axb, "L_F1_min\n%s mm" % s["printed_mm"], (s["mcp"], s["abd_inward"]),
                            240, 16, box=True, shrink=4.5))
    s = S["r11_M_F1_min"]
    labsb.append(pp.callout(axb, "M_F1_min\n%s mm" % s["printed_mm"], (s["mcp"], s["abd_inward"]),
                            240, 20, box=True, shrink=4.5))
    s = S["r11_M_F4_min"]
    labsb.append(pp.callout(axb, "M_F4_min\n%s mm" % s["printed_mm"], (s["mcp"], s["abd_inward"]),
                            60, 16, box=True, shrink=4.5))
    s = S["r11_M_F4_simple"]
    labsb.append(pp.callout(axb, "M_F4_simple\n%s mm" % s["printed_mm"], (s["mcp"], s["abd_inward"]),
                            60, 12, box=True, shrink=4.5))

    # ---------------- key ----------------
    keys = []
    y0, dy, xk = 1.30, 0.20, 0.20
    keys.append(pp.key_entry(fig, xk, y0, pp.STAR_FILLED, "index-family witness (F1)"))
    keys.append(pp.key_entry(fig, xk, y0 - dy, pp.STAR_OPEN, "ring-family witness (F4)"))
    keys.append(pp.key_entry(fig, xk, y0 - 2 * dy, pp.STAR_HALF, "both families (R10)"))
    keys.append(pp.key_entry(fig, xk, y0 - 3 * dy, pp.RING, "R12 family-sweep seed"))
    yk = y0 - 4 * dy
    fig.add_artist(Line2D([xk / W_IN, xk / W_IN], [(yk - 0.05) / H_IN, (yk + 0.05) / H_IN],
                          transform=fig.transFigure, color=pc.SLATE, lw=pp.LW["data"],
                          linestyle="-", solid_capstyle="butt"))
    keys.append(fig.text((xk + 0.10) / W_IN, yk / H_IN, "R11 axis-only seed", ha="left", va="center",
                         fontsize=pp.FS["legend"], color=pc.INK))

    # ---------------- checks ----------------
    pts_a = []
    for name, s in S.items():
        x, y = pp.data_to_pt(ax, (s["mcp"], s["abd_inward"]))[0]
        pts_a.append((x, y, 3.5))
    for (m, a) in seed_pts:
        x, y = pp.data_to_pt(ax, (m, a))[0]
        pts_a.append((x, y, 2.0))
    pts_b = []
    for name in ("r11_L_F1_min", "r11_M_F1_min", "r11_M_F4_min", "r11_M_F4_simple"):
        s = S[name]
        x, y = pp.data_to_pt(axb, (s["mcp"], s["abd_inward"]))[0]
        pts_b.append((x, y, 3.5))
    for (m, a) in seed_pts:
        if bx[0] <= m <= bx[1] and bx[2] <= a <= bx[3]:
            x, y = pp.data_to_pt(axb, (m, a))[0]
            pts_b.append((x, y, 2.0))
    box_a = pp.axes_box_pt(ax)
    box_b = pp.axes_box_pt(axb)
    probs = pp.check_labels(fig, labs, points=pts_a, boxes=[(i, box_a) for i in range(len(labs))], name="a")
    probs += pp.check_labels(fig, labsb, points=pts_b, boxes=[(i, box_b) for i in range(len(labsb))], name="b")
    probs += pp.check_labels(fig, keys + [note] + labsb + labs, name="all")

    outs = pp.save_checked(fig, STEM, dpi=DPI)
    numbers = {
        "taper": {"FINGER_ABD_index_ring_deg": list(c["FINGER_ABD"]["ring"]),
                  "FINGER_ABD_middle_deg": list(c["FINGER_ABD"]["middle"]),
                  "FINGER_MCP_deg": list(c["FINGER_MCP"]),
                  "ABD_FREE_MCP_deg": c["ABD_FREE_MCP"], "ABD_ZERO_MCP_deg": c["ABD_ZERO_MCP"],
                  "k": "clip((ABD_ZERO_MCP - mcp)/(ABD_ZERO_MCP - ABD_FREE_MCP), 0, 1)"},
        "r11_axis_seeds_mcp_deg": seeds11,
        "r11_es_sigma0_deg": sigma0,
        "r12_seed_points_mcp_abd_deg": seed_pts,
        "witnesses": S,
        "label_problems": probs,
    }
    sources = []
    for rev in ("r10", "r11", "r12"):
        p = pc.rev_root(rev) / "cad" / "parameters.py"
        sources.append({"repo": "glove1", "commit": pc.COMMITS[rev], "path": "cad/parameters.py",
                        "lines": "143-146", "sha256": pc.sha256(p)})
    for rev, path, lines in (("r12", "cad/kinematics.py", "142-146"),
                             ("r11", "tests/test_clash.py", "437, 471"),
                             ("r12", "tests/test_clash.py", "387-406, 471-473")):
        sources.append({"repo": "glove1", "commit": pc.COMMITS[rev], "path": path, "lines": lines,
                        "sha256": pc.sha256(pc.rev_root(rev) / path)})
    notes = [
        "Witness values are the FCL check distance d_links at the revision named in each label "
        "(R10 corners at f1538f1, R11 witnesses at 3239eae, the ring-barrel witness with the "
        "untilted R10/R11 barrel, i.e. before the R12 +8 deg tip tilt).",
        "M_F1_min prints the recorded 0.6452 mm; this pipeline recomputes 0.6453 mm at the recorded "
        "q (FCL; exact solver 0.6570 mm).",
        "The R10 ring corner (r10_M_F4_es) and the R10 index corner (r10_M_F1_es) sit at the "
        "same point (MCP 90, abduction 0); a half-filled star marks both.",
        "Coordinates are the flexing finger's (MCP, |inward abduction|); every witness was checked to "
        "lie on the taper face |abd| = 15 k(mcp) to 1e-6 deg.",
    ]
    pc.write_sidecar(STEM, __file__, width_in=W_IN, height_in=H_IN, dpi=DPI,
                     data=[pc.DATADIR / "witnesses.json", pc.DATADIR / "gate_log.json"],
                     sources=sources, numbers=numbers, notes=notes,
                     extra={"gate": {"witness": True}})
    print("wrote", outs, "label problems:", len(probs))


if __name__ == "__main__":
    main()
