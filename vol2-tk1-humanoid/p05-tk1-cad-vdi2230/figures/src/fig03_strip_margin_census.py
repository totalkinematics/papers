"""fig03: thread-strip utilisation of every modelled torque class at the strip-bound (wet) nut factor.

Stacked (a) on-robot joints (cap 0.70) and (b) bench fixtures and EL05 outputs (cap 0.50) at 4.6 in
text measure, with bold lowercase panel letters, direct inline marker annotations (no legend box),
and zero vector alpha (F015, F026).
"""

from __future__ import annotations

import gc
import math
import warnings

import matplotlib.pyplot as plt
from matplotlib.transforms import ScaledTranslation, blended_transform_factory

import _common as C
from _common import tk

STEM = "fig03_strip_margin_census"
W, H = 4.6, 5.05
K_STRIP = {"socket": 0.14, "csk": 0.175}
K_FLAT = 0.14
TAU = 186.0
CAP = {"robot": 0.70, "bench": 0.50}
DOSSIER = "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/evidence/dossier.md"

ROWS = [
    ("robot", "A01 + A10 → RS02", "csk", 4, 1.8, "1.8", 3.025, 4243, "0.606", 258, "cad/lib/build.py:159", None),
    ("robot", "L01 → RS02", "socket", 4, 1.3, "1.3", 3.025, 4243, "0.547", 259, "cad/lib/build.py:155", None),
    ("robot", "A02 → RS02", "socket", 4, 1.3, "1.3", 2.550, 3576, "0.649", 260, "cad/lib/build.py:155", None),
    ("robot", "L02 → RS03", "socket", 4, 1.3, "1.3", 2.546, 3571, "0.650", 261, "cad/lib/build.py:155",
     ("probe", None, "0.706")),
    ("robot", "L02 + L05 → RS03", "socket", 4, 1.3, "1.3", 2.522, 3537, "0.656", 262, "cad/lib/build.py:155", None),
    ("robot", "L06 + L05 → RS03", "socket", 4, 1.3, "1.3", 2.522, 3537, "0.656", 263, "cad/lib/build.py:155", None),
    ("robot", "L06 + L12 → RS06", "socket", 4, 1.3, "1.3", 2.422, 3397, "0.683", 264, "cad/lib/build.py:155", None),
    ("robot", "A05 + A11 → RS00", "socket", 3, 0.4, "0.4", 2.298, 2417, "0.394", 265, "cad/lib/build.py:164", None),
    ("robot", "L14 + L13 → RS00", "socket", 3, 0.4, "0.4", 1.498, 1576, "0.604", 266, "cad/lib/build.py:164", None),
    ("robot", "W03/W04/W07 + W06 → RS00", "socket", 3, 0.4, "0.4", 1.321, 1390, "0.685", 267,
     "cad/lib/build.py:164", ("probe", 1.221, "0.741")),
    ("bench", "A03/A07 → EL05 outputs", "socket", 4, 0.35, "0.35", 0.950, 1332, "0.469", 268,
     "cad/lib/build.py:1280", None),
    ("bench", "C3 gauge bar → EL05", "socket", 4, 0.2, "≤ 0.2", 0.600, 841, "0.424", 269, "cad/bench.py:72", None),
    ("bench", "X12 → RS00", "socket", 3, 0.4, "0.4", 2.160, 2272, "0.419", 270, "cad/lib/build.py:164", None),
    ("bench", "X02 → X12", "socket", 4, 1.2, "1.2", 3.850, 5399, "0.397", 271, "cad/bench.py:245", None),
    ("bench", "X02 → RS03", "socket", 4, 0.8, "0.8", 2.950, 4137, "0.345", 272, "cad/bench.py:87", None),
    ("bench", "X02 + X11 → RS02", "socket", 4, 0.8, "0.8", 2.800, 3927, "0.364", 273, "cad/bench.py:87", None),
    ("bench", "X02 + X10 → RS06", "socket", 4, 0.65, "0.65", 1.750, 2454, "0.473", 274, "cad/bench.py:92", None),
    ("bench", "X14 + X15 → RS03", "socket", 4, 0.75, "0.75", 2.039, 2860, "0.468", 275, "cad/bench.py:97", None),
    ("bench", "X14 + X15 + X11 → RS02", "socket", 4, 0.75, "0.75", 1.989, 2790, "0.480", 276, "cad/bench.py:97", None),
    ("robot", "T01 + T03 → RS02 housing", "csk", 3, 1.0, "1.0", 4.060, 4271, "0.446", 285, "cad/lib/build.py:169", None),
    ("robot", "P02 → RS02 housing", "csk", 3, 1.0, "1.0", 4.494, 4726, "0.403", 286, "cad/lib/build.py:169", None),
    ("robot", "A01 → RS02 housing", "csk", 3, 1.0, "1.0", 3.610, 3797, "0.502", 287, "cad/lib/build.py:169", None),
    ("bench", "X09 → RS02 housing", "csk", 3, 1.0, "1.0", 4.635, 4875, "0.391", 288, "cad/lib/build.py:169", None),
    ("robot", "L08 → RS06 housing", "csk", 3, 1.0, "1.0", 4.494, 4726, "0.403", 289, "cad/lib/build.py:169", None),
    ("bench", "X07 → RS06 housing", "csk", 3, 1.0, "1.0", 4.635, 4875, "0.391", 290, "cad/lib/build.py:169", None),
    ("robot", "A02 → EL05 housing", "csk", 3, 1.0, "1.0", 3.610, 3797, "0.502", 291, "cad/lib/build.py:169", None),
    ("robot", "A05 → EL05 housing", "csk", 3, 1.0, "1.0", 5.048, 5310, "0.359", 292, "cad/lib/build.py:169", None),
    ("robot", "L10/A03/W05 → RS00 housing", "csk", 3, 0.6, "0.6", 2.260, 2377, "0.481", 293,
     "cad/lib/build.py:178", ("hollow", None, None)),
    ("bench", "X08 → RS00 housing", "csk", 3, 0.35, "0.35", 1.695, 1783, "0.374", 294, "cad/bench.py:108",
     ("hollow", None, None)),
    ("robot", "L01 → RS03 housing", "csk", 4, 2.2, "2.2", 4.146, 5814, "0.541", 295, "cad/lib/build.py:174", None),
    ("robot", "L03 → RS03 housing", "csk", 4, 2.2, "2.2", 4.094, 5741, "0.547", 296, "cad/lib/build.py:174", None),
    ("bench", "X01 → RS03 housing", "csk", 4, 1.2, "1.2", 3.115, 4369, "0.392", 297, "cad/bench.py:102",
     ("hollow", None, None)),
    ("bench", "X01 → rings X07, X08, X09", "csk", 4, 1.2, "1.2", 3.115, 4369, "0.392", 298, "cad/bench.py:102",
     ("hollow", None, None)),
    ("robot", "W05 → W01 motor mount", "socket", 5, 2.0, "2.0", 2.75, 4821, "0.593", 306, "cad/wheels.py:66", None),
]
DOCSTRING_FLAT = {"cad/lib/build.py:178": 0.60, "cad/bench.py:108": 0.47, "cad/bench.py:102": 0.49}

ROBOT_FILES = [
    {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "cad/lib/build.py",
     "sha256": "73e3397d08f6e792b8635b3207470e867f5e0a044510fc7167ee7dfa655fab16",
     "role": "torque constants and docstrings (lines 155-182, 1280), nut factors (1237, 1245), tau (1278)"},
    {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "cad/bench.py",
     "sha256": "7c6ffd40681042ed9a6a77cc33ff6f568b5f6ed3f6e7183bf4d7965d1ec1dc33",
     "role": "bench torque constants and docstrings (lines 72, 87, 92, 97, 102, 108, 245)"},
    {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "cad/wheels.py",
     "sha256": "7ef20436a59f4502499e7d7be6efc821ceaa1fc41c3f320c09c05d339889ca3c",
     "role": "W05_MOUNT_TORQUE and docstring (line 66)"},
]

MARK = {
    "socket": ("o", 4.1, C.COBALT, C.PAPER_WHITE, 0.5),
    "csk": ("s", 3.7, C.AMBER, C.PAPER_WHITE, 0.5),
    "hollow": ("s", 3.5, C.PAPER_WHITE, C.AMBER, 1.0),
    "probe": ("^", 4.5, C.PAPER_WHITE, C.MAUVE, 1.0),
}


def ratio(T: float, K: float, d: float, F: float) -> float:
    return T / (K * d * 1e-3) / F


def strip_load(d: float, L: float) -> float:
    return 0.6 * math.pi * d * L * TAU


def build_rows() -> list[dict]:
    rows = []
    for order, (facet, label, head, d, T, ttxt, L, F, printed, line, anchor, sec) in enumerate(ROWS):
        K = K_STRIP[head]
        v = ratio(T, K, d, F)
        tol = 0.0005 + v * 0.5 / F + 1e-9
        assert abs(v - float(printed)) <= tol, (label, v, printed)
        F_L = strip_load(d, L)
        assert abs(F_L - F) / F < 0.002, (label, F_L, F)
        row = {"facet": facet, "label": label, "head": head, "d_mm": d, "T": T, "T_text": ttxt, "L_full_min_mm": L,
               "F_strip_N": F, "K": K, "F_max_N": T / (K * d * 1e-3), "ratio": v, "printed": printed,
               "dossier_line": line, "anchor": anchor, "order": order, "sec": None}
        if sec is not None:
            kind, L_probe, sec_printed = sec
            if kind == "hollow":
                v2 = ratio(T, K_FLAT, d, F)
                assert round(v2, 2) == DOCSTRING_FLAT[anchor], (label, v2)
                row["sec"] = {"kind": "hollow", "ratio": v2, "printed": f"{v2:.3f}", "K": K_FLAT,
                              "docstring_value": DOCSTRING_FLAT[anchor]}
            else:
                if L_probe is not None:
                    F2 = strip_load(d, L_probe)
                    v2 = row["F_max_N"] / F2
                    tol2 = 0.0005 + v2 * 0.0005 / L_probe + 1e-9
                    assert abs(v2 - float(sec_printed)) <= tol2, (label, v2, sec_printed)
                    row["sec"] = {"kind": "probe", "ratio": v2, "printed": sec_printed, "L_probe_mm": L_probe,
                                  "F_strip_probe_N": F2}
                else:
                    row["sec"] = {"kind": "probe", "ratio": float(sec_printed), "printed": sec_printed}
        rows.append(row)
    return rows


def main() -> None:
    C.setup()
    warnings.simplefilter("error", UserWarning)
    rows = build_rows()
    facets = {f: sorted([r for r in rows if r["facet"] == f], key=lambda r: (-r["ratio"], r["order"]))
              for f in ("robot", "bench")}
    assert len(facets["robot"]) == 20 and len(facets["bench"]) == 14

    fig = plt.figure(figsize=(W, H), layout="none")
    renderer = fig.canvas.get_renderer()
    fs = C.FS["tick"]

    def tw(s: str, size: float = fs) -> float:
        t = fig.text(0, 0, s, fontsize=size)
        w = t.get_window_extent(renderer).width / fig.dpi
        t.remove()
        return w

    def half(kind: str) -> float:
        _m, ms, _fc, _ec, mew = MARK[kind]
        return (ms + mew) / 2 / 72

    # Shared horizontal columns across (a) and (b)
    M_L, M_R = 0.06, 0.08
    G_LT, G_TP = 0.08, 0.10
    PAD = 0.024
    CAP_CLEAR = 0.030
    lab_w = max(tw(r["label"]) for r in rows)
    tq_w = max([tw("N·m")] + [tw(r["T_text"]) for r in rows])
    x_lab = M_L + lab_w
    x_tq = x_lab + G_LT + tq_w
    plot_l = x_tq + G_TP
    plot_r = W - M_R
    plot_w = plot_r - plot_l
    XLO, XHI = 0.25, 0.85
    s = plot_w / (XHI - XLO)

    # Stacked vertical geometry (inches from bottom)
    BOT = 0.40
    GAP = 0.26
    TOP = 0.24
    n_tot = len(facets["robot"]) + len(facets["bench"])
    p = (H - BOT - TOP - GAP) / (n_tot + 1.0)
    h_b = (len(facets["bench"]) + 0.5) * p
    h_a = (len(facets["robot"]) + 0.5) * p
    y_b0 = BOT
    y_a0 = BOT + h_b + GAP

    axes = {}
    for f, y0, hh, ticks in (("robot", y_a0, h_a, [0.3, 0.4, 0.5, 0.6, 0.7, 0.8]),
                             ("bench", y_b0, h_b, [0.3, 0.4, 0.5, 0.6, 0.7, 0.8])):
        n = len(facets[f])
        ax = fig.add_axes([plot_l / W, y0 / H, plot_w / W, hh / H])
        ax.set_xlim(XLO, XHI)
        ax.set_ylim(n - 0.35, -0.65)
        ax.grid(False)
        ax.patch.set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", which="both", left=False, labelleft=False)
        ax.set_xticks(ticks)
        if f == "robot":
            ax.spines["bottom"].set_visible(False)
            ax.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
        else:
            ax.set_xticklabels([f"{t:.1f}" for t in ticks])
            ax.spines["bottom"].set_bounds(0.3, 0.8)
            ax.set_xlabel("Thread-strip utilization (wet preload / strip capacity)", labelpad=2.0)
        axes[f] = ax

    # Panel letters a, b (bold lowercase, no panel titles — F026) and quantity-labelled torque header (m21)
    for f, letter, y_top in (("robot", "a", y_a0 + h_a), ("bench", "b", y_b0 + h_b)):
        fig.text(M_L / W, (y_top + 0.04) / H, letter, ha="left", va="bottom",
                 fontsize=C.FS["panel"], fontweight="bold", color=C.INK)
        fig.text(x_tq / W, (y_top + 0.04) / H, "Torque (N·m)", ha="right", va="bottom", fontsize=fs, color=C.SLATE)

    printed = []
    cap_lines = []
    pt = 72.0
    for f, rs in facets.items():
        ax = axes[f]
        n = len(rs)
        cap = CAP[f]
        lab_tr = blended_transform_factory(fig.dpi_scale_trans, ax.transData)
        cap_ln, = ax.plot([cap, cap], [-0.65, n - 0.45], color=C.VERMILION, lw=1.0, ls=(0, tk.TK_DASHES["vermilion"]),
                          zorder=3, clip_on=False, gid=f"{f} cap line")
        cap_lines.append(cap_ln)
        x_cap_fig = (plot_l + (cap - XLO) * s) / W
        y_cap_fig = (y_a0 + h_a + 0.04) / H if f == "robot" else (y_b0 + h_b + 0.04) / H
        fig.text(x_cap_fig, y_cap_fig, f"cap {cap:.2f}", ha="center", va="bottom", fontsize=fs, color=C.INK)
        printed.append({"text": f"cap {cap:.2f}", "values": {"cap": cap}, "provenance": "docstring",
                        "anchor": f"{DOSSIER} section 5.1-5.3"})
        for i, r in enumerate(rs):
            k = r["head"]
            mk, ms, fc, ec, mew = MARK[k]
            v = r["ratio"]
            ax.text(x_lab, i, r["label"], transform=lab_tr, ha="right", va="center", fontsize=fs, color=C.INK)
            ax.text(x_tq, i, r["T_text"], transform=lab_tr, ha="right", va="center", fontsize=fs, color=C.INK)
            val_w = tw(r["printed"])
            g0 = XLO
            g1 = v - (half(k) + PAD + val_w + 0.03) / s
            if (g1 - g0) * s > 0.08:
                ax.plot([g0, g1], [i, i], color=C.HAIR, lw=0.45, ls=(0, (1.0, 2.0)), zorder=1, clip_on=False)
            sec = r["sec"]
            if sec:
                ax.plot([v, sec["ratio"]], [i, i], color=C.HAIR, lw=1.0, ls="-", zorder=2, solid_capstyle="butt")
                mk2, ms2, fc2, ec2, mew2 = MARK[sec["kind"]]
                ax.plot([sec["ratio"]], [i], ls="none", marker=mk2, ms=ms2, mfc=fc2, mec=ec2, mew=mew2,
                        zorder=6, clip_on=False)
                sec_w = tw(sec["printed"])
                left_x = sec["ratio"] + (half(sec["kind"]) + PAD) / s
                right_x = left_x + sec_w / s
                if left_x < cap + CAP_CLEAR / s and right_x > cap - CAP_CLEAR / s and sec["ratio"] < cap:
                    ax.annotate(sec["printed"], xy=(cap, i), xytext=(CAP_CLEAR * pt, 0), textcoords="offset points",
                                ha="left", va="center", fontsize=fs,
                                color=C.INK if sec["kind"] == "probe" else C.SLATEDEEP)
                else:
                    ax.annotate(sec["printed"], xy=(sec["ratio"], i), xytext=((half(sec["kind"]) + PAD) * pt, 0),
                                textcoords="offset points", ha="left", va="center", fontsize=fs,
                                color=C.INK if sec["kind"] == "probe" else C.SLATEDEEP)
            ax.plot([v], [i], ls="none", marker=mk, ms=ms, mfc=fc, mec=ec, mew=mew, zorder=7, clip_on=False)
            ax.annotate(r["printed"], xy=(v, i), xytext=(-(half(k) + PAD) * pt, 0), textcoords="offset points",
                        ha="right", va="center", fontsize=fs, color=C.INK)
            printed.append({"text": r["printed"], "row": r["label"], "facet": f,
                            "values": {"T_Nm": r["T"], "K": r["K"], "ratio_printed": float(r["printed"])},
                            "provenance": "docstring", "anchor": f"{DOSSIER}:{r['dossier_line']}; {r['anchor']}"})

    # Direct inline callouts on the four marker types:
    # - every leader anchors on its marker with a 1.6 pt ink dot (m21, D002);
    # - zero leaders touch any value label (D002) and zero leaders cross the 0.70 cap line (m21);
    # - plain engineering wording without raw audit IDs (M5).
    axa, axb = axes["robot"], axes["bench"]
    idx_a = {r["label"]: i for i, r in enumerate(facets["robot"])}
    leaders = []

    def add_callout(ax, text: str, xy: tuple[float, float], xytext: tuple[float, float], ha: str = "left",
                    color: str = C.INK, relpos: tuple[float, float] = (0.5, 0.5)) -> None:
        ax.plot([xy[0]], [xy[1]], ls="none", marker="o", ms=C.LW["dot"], mfc=C.INK, mec="none", mew=0.0,
                zorder=8, clip_on=False)
        ann = ax.annotate(
            text, xy=xy, xytext=xytext, ha=ha, va="center", fontsize=fs, color=color, linespacing=1.15,
            arrowprops=dict(arrowstyle="-", color=C.SLATEDEEP, lw=C.LW["leader"], shrinkA=2.0, shrinkB=2.0,
                            relpos=relpos),
            annotation_clip=False,
        )
        leaders.append(ann)

    # 1. ISO 2768-1 (±0.20 mm) probe triangle on W06 (row 0, 0.741, right of 0.70 cap -> down-left away from '0.741' & > 0.70)
    r_probe = facets["robot"][idx_a["W03/W04/W07 + W06 → RS00"]]
    add_callout(axa, "ISO 2768-1\n(±0.20 mm)", (r_probe["sec"]["ratio"], idx_a["W03/W04/W07 + W06 → RS00"]),
                (0.715, idx_a["W03/W04/W07 + W06 → RS00"] + 2.2), ha="left", relpos=(0.1, 1.0))
    # 2. Flat-collar check (0.14) hollow square on L10/A03/W05 (row 14, 0.601 -> label down, strictly < 0.70, leader clears '0.601')
    r_hol = facets["robot"][idx_a["L10/A03/W05 → RS00 housing"]]
    add_callout(axa, "Flat-collar\ncheck (0.14)", (r_hol["sec"]["ratio"], idx_a["L10/A03/W05 → RS00 housing"]),
                (0.685, idx_a["L10/A03/W05 → RS00 housing"] + 1.9), ha="right", relpos=(0.15, 1.0))
    # 3. ISO 4762 socket (0.14) circle on A05 + A11 -> RS00 (row 18, 0.394 -> label right, strictly < 0.70)
    r_sock = facets["robot"][idx_a["A05 + A11 → RS00"]]
    add_callout(axa, "ISO 4762 socket (0.14)", (r_sock["ratio"], idx_a["A05 + A11 → RS00"]),
                (0.445, idx_a["A05 + A11 → RS00"] - 0.1), ha="left", relpos=(0.0, 0.5))
    # 4. ISO 10642 csk (0.175) filled square on A05 -> EL05 housing (row 19, 0.359 -> label right, strictly < 0.70)
    r_csk = facets["robot"][idx_a["A05 → EL05 housing"]]
    add_callout(axa, "ISO 10642 csk (0.175)", (r_csk["ratio"], idx_a["A05 → EL05 housing"]),
                (0.445, idx_a["A05 → EL05 housing"] + 0.15), ha="left", relpos=(0.0, 0.5))

    # Subtle right-side scope note and open-square key inside (b) open zone (m012)
    axb.text(0.57, 3.0, "Bench fixtures and\nEL05 outputs\n(0.50 cap)", ha="left", va="center",
             fontsize=fs, color=C.SLATE, linespacing=1.2)
    mk_h, ms_h, fc_h, ec_h, mew_h = MARK["hollow"]
    axb.plot([0.585], [9.6], ls="none", marker=mk_h, ms=ms_h, mfc=fc_h, mec=ec_h, mew=mew_h,
             zorder=6, clip_on=False)
    axb.text(0.608, 9.6, "Flat-collar\ncheck (0.14)", ha="left", va="center",
             fontsize=fs, color=C.INK, linespacing=1.15)

    # Geometric self-check: zero leader collisions with any text box or cap line (D002, m21)
    lprobs = C.leader_clearance_problems(fig, leaders, forbidden_lines=cap_lines, pad_text_pt=1.5)
    if lprobs:
        raise C.FigureAuditError("; ".join(lprobs))

    paths = C.save(fig, STEM, dpi=300)
    src = ROBOT_FILES + [
        C.paper_source(C.PAPER / "evidence" / "dossier.md", "strip-margin rows"),
        C.paper_source(C.PAPER / "sections" / "09_results.tex", "fig03 caption and ISO 2768-1 discussion"),
    ]
    side = C.base_sidecar(
        STEM, "data figure: stacked dot plot of thread-strip utilization (4.6 in, direct labels)", W, H, 300,
        "fig03_strip_margin_census.py", src, printed,
        notes=["Stacked (a) on-robot and (b) bench/EL05 panels at 4.6 in measure with direct inline marker callouts, "
               "1.6 pt ink dots, zero cap-line crossings, and automated leader-vs-text clearance verification."])
    C.write_sidecar(STEM, side)
    print("wrote", [C.rel(p) for p in paths])
    plt.close(fig)
    gc.collect()


if __name__ == "__main__":
    main()
