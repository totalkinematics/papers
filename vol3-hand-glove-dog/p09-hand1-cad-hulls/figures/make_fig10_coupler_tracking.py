"""Figure 10: coupler tracking of the five crossed four-bar distal couplers.

Every curve is evaluated from cad/coupler.py (Linkage.dip, the closed-form
four-bar law) over the full driving-joint range at 0.1 degree steps. Worst
errors are taken with the repository's own Linkage.worst_error(steps=200)
and checked against the values printed in sections/04 before they are drawn.
"""

import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402

STEM = "fig10_coupler_tracking"
TEX_WORST = {"index": 1.91, "middle": 1.73, "ring": 1.91, "pinky": 2.69, "thumb": 1.10}
TEX_LENGTH = {"index": 25.74, "middle": 29.40, "ring": 25.74, "pinky": 19.95, "thumb": 30.69}


def main():
    tk = C.setup_style()
    C.import_repo()
    from cad import coupler as CP
    from cad import parameters as P

    rows, summary = [], {}
    curves = {}
    for ch in CP.CHAINS:
        k = CP.linkage(ch)
        th = np.round(np.arange(0.0, k.hi + 1e-9, 0.1), 1)
        dip = np.array([k.dip(float(t)) for t in th])
        err = dip - k.ratio * th
        worst, at = k.worst_error(steps=200)
        i = int(np.argmax(np.abs(err)))
        if round(worst, 2) != TEX_WORST[ch] or round(k.length, 2) != TEX_LENGTH[ch]:
            raise SystemExit("%s: computed %.4f deg / %.4f mm differ from the paper" % (ch, worst, k.length))
        if worst > P.COUPLER_MAX_ERROR_DEG:
            raise SystemExit("%s exceeds the budget" % ch)
        curves[ch] = (th, dip, err, k, float(th[i]), float(err[i]))
        summary[ch] = {
            "driving_joint": k.joint, "range_deg": [0.0, k.hi], "ratio": k.ratio,
            "link_length_mm": round(k.length, 4),
            "worst_error_deg_repo_method": round(worst, 4), "worst_at_deg_repo_method": round(at, 2),
            "worst_error_deg_fine_grid": round(abs(float(err[i])), 4),
            "worst_at_deg_fine_grid": float(th[i]), "worst_sign": int(np.sign(err[i])),
            "printed": "%.2f deg" % worst,
        }
        for t, d, e in zip(th[::5], dip[::5], err[::5]):
            rows.append((ch, float(t), float(d), float(k.ratio * t), float(e)))
    same = np.allclose(curves["index"][1], curves["ring"][1], atol=1e-12)
    os.makedirs(C.DATA_DIR, exist_ok=True)
    with open(os.path.join(C.DATA_DIR, "fig10_coupler_curves.csv"), "w") as fh:
        fh.write("chain,driving_deg,distal_deg,target_deg,error_deg\n")
        for r in rows:
            fh.write("%s,%.1f,%.6f,%.6f,%.6f\n" % r)
    C.write_json(os.path.join(C.DATA_DIR, "fig10_coupler_summary.json"),
                 {"method": "cad/coupler.py Linkage.dip at 0.1 deg; worst via Linkage.worst_error(steps=200)",
                  "index_ring_identical": bool(same), "budget_deg": P.COUPLER_MAX_ERROR_DEG,
                  "chains": summary})

    W, H = tk.TEXT_WIDTH_IN, 3.65
    fig = C.manual_figure(W, H)
    L, Rm, B, PH, GAP = 0.56, 1.12, 0.44, 1.36, 0.30
    AW = W - L - Rm
    ax_b = fig.add_axes([L / W, B / H, AW / W, PH / H])
    ax_a = fig.add_axes([L / W, (B + PH + GAP) / H, AW / W, PH / H], sharex=ax_b)
    pal = tk.TK_PALETTE
    order = ("index", "ring", "middle", "pinky", "thumb")
    lab = {"index": "index, ring" if same else "index", "ring": None, "middle": "middle",
           "pinky": "pinky", "thumb": "thumb"}
    lines_b, labels_b = [], []
    thumb_end = None
    for ch in order:
        th, dip, err, k, tw, ew = curves[ch]
        hue = C.CHAIN_HUE[ch]
        style = dict(color=pal[hue], linestyle=tk.linestyle_for(hue), lw=1.2,
                     zorder=3 if ch != "ring" else 4)
        ax_a.plot(th, dip, **style)
        lb, = ax_b.plot(th, err, **style)
        ax_b.plot([tw], [ew], marker="o", ms=3.2, mec="white", mew=0.5, color=pal[hue],
                  linestyle="none", zorder=6, clip_on=False)
        if ch == "thumb":
            thumb_end = (float(th[-1]), float(err[-1]), abs(ew), float(dip[-1]))
        elif lab[ch]:
            lines_b.append(lb)
            labels_b.append("%s, max %.2f\u00b0" % (lab[ch], abs(ew)))
    # targets: dashed ink
    ink_dash = dict(color=tk.INK, lw=0.7, linestyle=(0, (2.0, 2.0)), zorder=2)
    t1 = np.array([0.0, 100.0])
    ax_a.plot(t1, P.PIP_DIP_RATIO * t1, **ink_dash)
    t2 = np.array([0.0, 80.0])
    ax_a.plot(t2, P.THUMB_IP_RATIO * t2, **ink_dash)
    ax_a.set_ylim(0, 80)
    ax_a.set_yticks([0, 20, 40, 60, 80])
    ax_a.set_ylabel("distal angle (\u00b0)")
    ax_a.tick_params(labelbottom=False)
    tk.tk_annotate(ax_a, "thumb target\n0.875 \u00d7 MCP", (36.0, P.THUMB_IP_RATIO * 36.0),
                   offset=(-16.0, 16.0), fontsize=7)
    tk.tk_annotate(ax_a, "finger target\n0.70 \u00d7 PIP", (62.0, P.PIP_DIP_RATIO * 62.0),
                   offset=(16.0, -16.0), fontsize=7)
    ax_a.annotate("thumb: IP vs MCP", xy=(thumb_end[0], thumb_end[3]), xytext=(0, 7),
                  textcoords="offset points", ha="center", va="bottom", fontsize=7, color=tk.INK)
    ax_a.annotate("fingers: DIP vs PIP", xy=(100.0, float(curves["middle"][1][-1])), xytext=(4, 0),
                  textcoords="offset points", ha="left", va="center", fontsize=7, color=tk.INK,
                  annotation_clip=False)

    budget = P.COUPLER_MAX_ERROR_DEG
    for s in (1, -1):
        ax_b.axhline(s * budget, color=pal["vermilion"], lw=0.8,
                     linestyle=tk.linestyle_for("vermilion"), zorder=2)
    ax_b.text(1.5, budget + 0.22, "+3.0\u00b0 budget", fontsize=7, color=tk.INK, va="bottom")
    ax_b.text(1.5, -budget - 0.22, "\u22123.0\u00b0 budget", fontsize=7, color=tk.INK, va="top")
    ax_b.axhline(0.0, color=tk.SLATE, lw=0.5, zorder=1)
    ax_b.set_ylim(-4.2, 4.2)
    ax_b.set_yticks([-3, -1.5, 0, 1.5, 3])
    ax_b.set_ylabel("tracking error (\u00b0)")
    ax_b.set_xlabel("driving flexion angle (\u00b0)")
    ax_b.set_xlim(0, 100)
    ax_b.set_xticks([0, 20, 40, 60, 80, 100])
    tk.tk_annotate(ax_b, "thumb, max %.2f\u00b0" % thumb_end[2], (thumb_end[0], thumb_end[1]),
                   offset=(-12.0, -14.0), fontsize=7)
    for ax, letter in ((ax_a, "(a)"), (ax_b, "(b)")):  # "(a)" as in the other P09 figures and captions
        tk.tk_panel_label(ax, letter, dx_pt=-L * 72 + 2, dy_pt=4)
    tk.direct_label_lines(ax_b, lines_b, labels_b, fontsize=7, min_gap_pt=8.5)
    paths = C.save(fig, STEM)

    prov = {
        "figure_type": "data (computed from repository code)",
        "sources": [C.repo_source("cad/coupler.py"), C.repo_source("cad/parameters.py"),
                    C.paper_source("sections/04_parametric_cad_mechanisms.tex",
                                   "caption and per-chain values checked before drawing")],
        "method": ("Linkage.dip(theta) for theta in [0, hi] at 0.1 deg; error = dip - ratio*theta; "
                   "worst |error| from Linkage.worst_error(steps=200). index and ring share one "
                   "linkage (identical COUPLER parameters and intermediate length), so their curves "
                   "coincide and are labelled together; ring is drawn dashed over index."),
        "numbers": [{"printed": summary[c]["printed"], "chain": c, "class": "computed; matches tex",
                     "anchor": "sections/04_parametric_cad_mechanisms.tex (coupler paragraph)"}
                    for c in ("index", "middle", "pinky", "thumb")] + [
            {"printed": "+/-3.0 deg budget", "class": "repository constant",
             "anchor": "cad/parameters.py COUPLER_MAX_ERROR_DEG"},
            {"printed": "0.70 and 0.875 targets", "class": "repository constants",
             "anchor": "cad/parameters.py PIP_DIP_RATIO, THUMB_IP_RATIO"}],
        "data": ["figures/data/fig10_coupler_curves.csv", "figures/data/fig10_coupler_summary.json"],
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(p, C.PAPER_DIR) for p in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)
    print("ok", paths, summary["pinky"])


if __name__ == "__main__":
    main()
