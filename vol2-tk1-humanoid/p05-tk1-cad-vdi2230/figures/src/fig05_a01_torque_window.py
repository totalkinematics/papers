"""fig05: the A01 tightening-torque window, end to end, on a shared tightening-torque axis.

Every plotted bound is computed here from the printed inputs and asserted against the values the paper prints
(sections/09_results.tex:67-81; evidence/dossier.md:258). Nothing on the plot is hard-coded.

  friction hold   T_fric(T, K) = n mu_f r T / (K d) = (2.7 / K) T            n = 6, mu_f = 0.15, r = 12 mm, d = 4 mm
  strip ratio     rho(T) = T / (K_strip d F_strip) = 0.3367 T                K_strip = 0.175, F_strip = 4243 N
  window          T_min = 17.0 K d / (n mu_f r) = 1.763 N m <= T <= T_max = 0.70 K_strip d F_strip = 2.079 N m

The reviewer probe window (Round 11: 1.598-2.080 N m at K_clamp = 0.2539, K_strip = 0.1751) is the probe's own
arithmetic, quoted in the paper (sections/09_results.tex:81) from the review record; it is recomputed here to
within 0.001 N m and drawn at the printed values.
"""

from __future__ import annotations

import gc
import warnings

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.transforms import ScaledTranslation

import _common as C
from _common import tk

STEM = "fig05_a01_torque_window"
W, H = 4.6, 3.6
T_ = C.THIN
NM = f"{T_}N·m"

# inputs (sections/09_results.tex:72; dossier.md:258; cad/lib/build.py:159)
N_B, D_M, R_M, MU_F = 6, 0.004, 0.012, 0.15
F_STRIP, F_STRIP_DOC = 4243.0, 4240.0          # census value; the docstring rounds it to 4.24 kN
K_SOCK, K_CLAMP, K_STRIP = 0.20, 0.28, 0.175
CAP, PEAK = 0.70, 17.0
T_R10, T_ADOPT = 1.3, 1.8
PROBE_K_CLAMP, PROBE_K_STRIP = 0.2539, 0.1751
PROBE_LO, PROBE_HI = "1.598", "2.080"
X0, X1 = 1.0, 2.4

RESULTS = "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/sections/09_results.tex"
DOSSIER = "vol2-tk1-humanoid/p05-tk1-cad-vdi2230/evidence/dossier.md"
PROBE_REPORT = {"repo": "audit scratch (not in either repository)",
                "path": "2026-12-07-tk-full-audit/reports/council-r11-tk1-cad-spec-opus.md",
                "sha256": "8680f2cb5f111eae488b37d5e54e7a90c55d0be362b976dc092e651aae509f0c", "bytes": 25084,
                "role": "Round 11 Seat A probe 2 output, lines 59-64: K_csk_strip 0.1751, K_csk_clamp 0.2539, "
                        "A01 strip 4243 N, window 1.598-2.080 N·m"}
ROBOT_FILES = [
    {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": "cad/lib/build.py",
     "sha256": "73e3397d08f6e792b8635b3207470e867f5e0a044510fc7167ee7dfa655fab16",
     "git_blob": "0cdd7a45f110c172fcf39a1084e740d5afa0ad52", "bytes": 77756,
     "role": "A01_OUTPUT_TORQUE docstring, line 159 (1.8 N·m, 17.4 N·m hold, 4.24 kN strip)"},
]


def fric(t, k):
    return N_B * MU_F * R_M * np.asarray(t, dtype=float) / (k * D_M)


def rho(t, k_strip=K_STRIP, f_strip=F_STRIP):
    return np.asarray(t, dtype=float) / (k_strip * D_M * f_strip)


def computed() -> dict:
    t_min = PEAK * K_CLAMP * D_M / (N_B * MU_F * R_M)
    t_max = CAP * K_STRIP * D_M * F_STRIP
    v = {
        "slope_K028": float(fric(1.0, K_CLAMP)), "slope_K020": float(fric(1.0, K_SOCK)),
        "slope_probe": float(fric(1.0, PROBE_K_CLAMP)), "rho_slope": float(rho(1.0)),
        "t_min": t_min, "t_max": t_max, "width": t_max - t_min,
        "t_max_at_4p24kN": CAP * K_STRIP * D_M * F_STRIP_DOC,
        "r10_K020": float(fric(T_R10, K_SOCK)), "r10_K028": float(fric(T_R10, K_CLAMP)),
        "adopt_K028": float(fric(T_ADOPT, K_CLAMP)), "adopt_rho": float(rho(T_ADOPT)),
        "probe_lo": PEAK * PROBE_K_CLAMP * D_M / (N_B * MU_F * R_M),
        "probe_hi": CAP * PROBE_K_STRIP * D_M * F_STRIP,
    }
    expect = {"slope_K028": ("{:.3f}", "9.643"), "slope_K020": ("{:.1f}", "13.5"), "slope_probe": ("{:.3f}", "10.634"),
              "rho_slope": ("{:.4f}", "0.3367"), "t_min": ("{:.3f}", "1.763"), "t_max": ("{:.3f}", "2.079"),
              "width": ("{:.3f}", "0.316"), "r10_K020": ("{:.2f}", "17.55"), "r10_K028": ("{:.2f}", "12.54"),
              "adopt_K028": ("{:.2f}", "17.36"), "adopt_rho": ("{:.3f}", "0.606")}
    for k, (fmt, want) in expect.items():
        assert fmt.format(v[k]) == want, (k, v[k], want)
    assert abs(v["probe_lo"] - float(PROBE_LO)) <= 0.001 and abs(v["probe_hi"] - float(PROBE_HI)) <= 0.001, v
    assert v["t_min"] <= T_ADOPT <= v["t_max"] and not (v["t_min"] <= T_R10)
    assert v["r10_K020"] > PEAK > v["r10_K028"] and v["adopt_K028"] > PEAK and v["adopt_rho"] <= CAP
    return v


def main() -> None:
    C.setup()
    warnings.simplefilter("error", UserWarning)
    v = computed()
    fs, fs_lab = C.FS["tick"], C.FS["label"]
    fig = plt.figure(figsize=(W, H), layout="none")
    renderer = fig.canvas.get_renderer()

    def tw(s: str, size: float = fs, ls: float = 1.15) -> float:
        t = fig.text(0, 0, s, fontsize=size, linespacing=ls)
        w = t.get_window_extent(renderer).width / fig.dpi
        t.remove()
        return w

    end_a = [(f"$K$ = 0.20\nflat collar", float(fric(X1, K_SOCK)), C.SLATE),
             (f"$K$ = 0.28\nconical (csk)", float(fric(X1, K_CLAMP)), C.INK),
             (f"RS02 peak\n{PEAK:.1f}{NM}", PEAK, C.INK)]
    end_b = [(f"$K$ = {K_STRIP:.3f}", float(rho(X1)), C.INK), (f"Cap {CAP:.2f}", CAP, C.INK)]
    END_PAD = 4.0 / 72
    L, TOP, BOT, GAP = 0.53, 0.14, 0.43, 0.13
    R = max(tw(s) for s, _y, _c in end_a + end_b) + END_PAD + 0.04
    pw = W - L - R
    avail = H - TOP - BOT - GAP
    h_a, h_b = avail * 0.6, avail * 0.4                # panel heights 3:2
    ax_a = fig.add_axes([L / W, (BOT + h_b + GAP) / H, pw / W, h_a / H])
    ax_b = fig.add_axes([L / W, BOT / H, pw / W, h_b / H])
    YA, YB = (4.8, 34.0), (0.20, 0.85)
    for ax, ylim in ((ax_a, YA), (ax_b, YB)):
        ax.set_xlim(X0, X1)
        ax.set_ylim(*ylim)
        ax.set_xticks(np.round(np.arange(X0, X1 + 1e-9, 0.2), 1))
        ax.patch.set_visible(False)
    ax_a.tick_params(axis="x", labelbottom=False)
    ax_b.set_xticklabels([f"{t:.1f}" for t in ax_b.get_xticks()])
    ax_a.set_yticks([10, 20, 30])
    ax_b.set_yticks([0.2, 0.4, 0.6, 0.8])
    ax_b.set_yticklabels(["0.2", "0.4", "0.6", "0.8"])
    ax_a.set_ylabel("Dry friction hold (N·m)")
    ax_b.set_ylabel("Wet strip utilization")
    ax_b.set_xlabel("Tightening torque (N·m)", labelpad=2.0)
    fig.align_ylabels([ax_a, ax_b])

    # feasible band (computed, pre-blended opaque tint, zero vector alpha), lines, limits
    band_tint = C.blend_white(C.GREEN, 0.12)
    for ax in (ax_a, ax_b):
        ax.axvspan(v["t_min"], v["t_max"], facecolor=band_tint, edgecolor="none", lw=0, zorder=0.7)   # above label knockouts
    tt = np.array([X0, X1])
    l_k20, = ax_a.plot(tt, fric(tt, K_SOCK), color=C.SLATE, lw=C.LW["data"], ls=(0, (3.5, 2.0)), zorder=3,
                       gid="K 0.20 line")
    l_k28, = ax_a.plot(tt, fric(tt, K_CLAMP), color=C.AMBER, lw=C.LW["data"], ls="-", zorder=4, gid="K 0.28 line")
    l_pk, = ax_a.plot(tt, [PEAK, PEAK], color=C.VERMILION, lw=1.0, ls=(0, tk.TK_DASHES["vermilion"]), zorder=2,
                      gid="RS02 peak line")
    l_rho, = ax_b.plot(tt, rho(tt), color=C.AMBER, lw=C.LW["data"], ls="-", zorder=4, gid="strip line")
    l_cap, = ax_b.plot(tt, [CAP, CAP], color=C.VERMILION, lw=1.0, ls=(0, tk.TK_DASHES["vermilion"]), zorder=2,
                       gid="cap line")

    # markers: Round 10 torque hollow grey (superseded), adopted torque filled orange square (countersunk head)
    hollow = dict(ls="none", marker="s", ms=3.9, mfc=C.PAPER_WHITE, mec=C.SLATE, mew=1.0, zorder=6, clip_on=False)
    filled = dict(ls="none", marker="s", ms=3.9, mfc=C.AMBER, mec=C.PAPER_WHITE, mew=0.5, zorder=6, clip_on=False)
    m_r20, = ax_a.plot([T_R10], [v["r10_K020"]], gid="R10 at K 0.20", **hollow)
    m_r28, = ax_a.plot([T_R10], [v["r10_K028"]], gid="R10 at K 0.28", **hollow)
    m_ad, = ax_a.plot([T_ADOPT], [v["adopt_K028"]], gid="adopted, friction", **filled)
    m_adb, = ax_b.plot([T_ADOPT], [v["adopt_rho"]], gid="adopted, strip", **filled)

    # reviewer probe bracket (printed values), hollow-style reddish purple, opening up towards the line
    y_br, h_br = 0.45, 0.035                            # off the 0.4 grid line
    lo, hi = float(PROBE_LO), float(PROBE_HI)
    l_br, = ax_b.plot([lo, hi], [y_br, y_br], color=C.MAUVE, lw=1.0, ls=(0, tk.TK_DASHES["mauve"]), zorder=5,
                      solid_capstyle="butt", gid="probe bracket")
    l_brl, = ax_b.plot([lo, lo], [y_br, y_br + h_br], color=C.MAUVE, lw=1.0, ls="-", zorder=5,
                       solid_capstyle="butt", gid="probe bracket, lower end")
    l_brh, = ax_b.plot([hi, hi], [y_br, y_br + h_br], color=C.MAUVE, lw=1.0, ls="-", zorder=5,
                       solid_capstyle="butt", gid="probe bracket, upper end")

    gap_sq = (3.9 + 1.0) / 2 + 1.0                       # leader clearance from a square marker (pt)
    labels = []
    t1 = C.leader_label(ax_a, f"{v['r10_K020']:.2f}{NM} at $K$ = 0.20:\nflat-collar overestimate",
                        (T_R10, v["r10_K020"]), 120, 24, side="bottom", frac=0.40, gap_pt=gap_sq)
    t2 = C.leader_label(ax_a, f"{v['r10_K028']:.2f}{NM} ($K$ = 0.28):\nbelow RS02 peak",
                        (T_R10, v["r10_K028"]), 300, 12, side="top", frac=0.45, gap_pt=gap_sq)
    # the adopted-torque labels sit wholly inside the feasible band (no text straddles a band edge)
    t3 = C.leader_label(ax_a, f"Adopted\n{T_ADOPT:.1f}{NM}:\n{v['adopt_K028']:.2f}{NM}",
                        (T_ADOPT, v["adopt_K028"]), 300, 21, side="left", frac=0.5, gap_pt=gap_sq)
    t4 = C.leader_label(ax_b, f"{v['adopt_rho']:.3f}", (T_ADOPT, v["adopt_rho"]), 330, 14, side="left",
                        frac=0.5, gap_pt=gap_sq)
    labels += [t1, t2, t3, t4]
    t5 = ax_b.annotate(f"Nominal-head probe,\n$K$ = {PROBE_K_CLAMP}:\n{PROBE_LO}–{PROBE_HI}{NM}",
                       xy=(hi, y_br + h_br), xytext=(4.0, 0), textcoords="offset points", ha="left",
                       va="top", fontsize=fs, color=C.SLATEDEEP, linespacing=1.15, annotation_clip=False)
    band = ax_a.text((v["t_min"] + v["t_max"]) / 2, 31.4,
                     f"{v['t_min']:.3f}–{v['t_max']:.3f}{NM}",
                     ha="center", va="center", fontsize=fs, color=C.INK)
    ends = []
    for ax, items in ((ax_a, end_a), (ax_b, end_b)):
        for s, y, col in items:
            ends.append(ax.annotate(s, xy=(X1, y), xytext=(END_PAD * 72, 0), textcoords="offset points",
                                    ha="left", va="center", fontsize=fs, color=col, linespacing=1.15,
                                    annotation_clip=False))
    letters = []
    for ax, s in ((ax_a, "a"), (ax_b, "b")):
        tr = ax.transAxes + ScaledTranslation(4 / 72, -3 / 72, fig.dpi_scale_trans)
        letters.append(ax.text(0.0, 1.0, s, transform=tr, ha="left", va="top", fontsize=C.FS["panel"],
                               fontweight="bold", color=C.INK))

    # geometric self-checks: no label is crossed by a data line, a limit, a marker or another leader
    data_lines = [l_k20, l_k28, l_pk, l_rho, l_cap, l_br, l_brl, l_brh, m_r20, m_r28, m_ad, m_adb]
    probs = C.crossing_problems(fig, labels + [t5, band] + letters, data_lines, leaders=labels)
    if probs:
        C.debug_dump(fig, STEM)
        raise C.FigureAuditError("; ".join(probs))
    C.knockout(labels + [t5] + letters, pad_pt=1.2)     # muted grid lines break around labels and panel letters (M006)
    fig.canvas.draw()
    band_px = [ax.transData.transform([(v["t_min"], 0.0), (v["t_max"], 0.0)])[:, 0] for ax in (ax_a, ax_b)]
    for t, (bx0, bx1), inside in ((t2, band_px[0], False), (t3, band_px[0], True), (t4, band_px[1], True), (t5, band_px[1], False)):
        tb = C.text_box(t, fig.canvas.get_renderer())
        ok = (bx0 + 1.0 < tb.x0 and tb.x1 < bx1 - 1.0) if inside else (tb.x0 > bx1 + 1.0 or tb.x1 < bx0 - 1.0)
        fig_w_px = fig.get_figwidth() * fig.dpi
        if not ok or tb.x1 > fig_w_px - 2.0:
            C.debug_dump(fig, STEM)
            raise C.FigureAuditError(f"label {t.get_text()!r} straddles the feasible band "
                                     f"({tb.x0:.0f}-{tb.x1:.0f} px vs {bx0:.0f}-{bx1:.0f} px)")

    paths = C.save(fig, STEM, dpi=300)
    a_r = f"{RESULTS}:67-81"
    printed = [
        {"text": band.get_text(), "values": {"t_min": round(v["t_min"], 5), "t_max": round(v["t_max"], 5)},
         "provenance": "computed", "anchor": f"{RESULTS}:74-78 (eq. a01_window); fig05 caption {RESULTS}:67",
         "formula": "T_min = 17.0 K_clamp d / (n mu_f r); T_max = 0.70 K_strip d F_strip"},
        {"text": t1.get_text(), "values": {"T_Nm": T_R10, "K": K_SOCK, "friction_Nm": round(v["r10_K020"], 4)},
         "provenance": "computed", "anchor": f"{a_r}; {DOSSIER}:259 (17.55 N·m, socket factor)"},
        {"text": t2.get_text(), "values": {"T_Nm": T_R10, "K": K_CLAMP, "friction_Nm": round(v["r10_K028"], 4)},
         "provenance": "computed", "anchor": f"{RESULTS}:79 (12.54 N·m under K = 0.28)"},
        {"text": t3.get_text(), "values": {"T_Nm": T_ADOPT, "K": K_CLAMP, "friction_Nm": round(v["adopt_K028"], 4)},
         "provenance": "computed", "anchor": f"{RESULTS}:79; {DOSSIER}:258; cad/lib/build.py:159"},
        {"text": t4.get_text(), "values": {"T_Nm": T_ADOPT, "K_strip": K_STRIP, "F_strip_N": F_STRIP,
                                           "ratio": round(v["adopt_rho"], 5)},
         "provenance": "computed", "anchor": f"{RESULTS}:79; {DOSSIER}:258 (2571 N, 0.606x)"},
        {"text": t5.get_text(), "values": {"K_clamp": PROBE_K_CLAMP, "K_strip": PROBE_K_STRIP, "lo": float(PROBE_LO),
                                           "hi": float(PROBE_HI), "recomputed_lo": round(v["probe_lo"], 5),
                                           "recomputed_hi": round(v["probe_hi"], 5)},
         "provenance": "reviewer-probe",
         "anchor": f"{RESULTS}:81; {PROBE_REPORT['path']}:59-64"},
    ]
    for a in ends:
        printed.append({"text": a.get_text(), "provenance": "computed" if "K" in a.get_text() else "spec",
                        "anchor": f"{a_r}; {DOSSIER}:258"})
    printed.append({"text": "panel letters a, b; axis labels; tick labels " +
                    ", ".join(t.get_text() for t in ax_b.get_xticklabels()), "provenance": "axis",
                    "anchor": "axis ticks"})
    src = ROBOT_FILES + [
        PROBE_REPORT,
        C.paper_source(C.PAPER / "sections" / "09_results.tex", "fig05 caption and the A01 window equation, "
                       "lines 67-81"),
        C.paper_source(C.PAPER / "evidence" / "dossier.md", "A01 and L01 rows of the torque census, lines 258-259"),
        C.paper_source(C.PAPER / "outlines" / "design_plan.md", "fig05 specification, lines 338-366"),
    ]
    side = C.base_sidecar(
        STEM, "data figure: two stacked line panels on a shared tightening-torque axis (computed, not measured)",
        W, H, 300, "fig05_a01_torque_window.py", src, printed,
        notes=[
            "All curves are analytic: T_fric = (2.7/K) T and rho = T / (0.175 x 0.004 m x 4243 N) = 0.3367 T. "
            "The window bounds are computed and asserted against the printed 1.763 and 2.079 N·m.",
            f"With the docstring's rounded 4.24 kN strip load the upper bound would be "
            f"{v['t_max_at_4p24kN']:.4f} N·m; the census value 4243 N is used, as in the paper.",
            "The reviewer probe window is drawn at the printed 1.598-2.080 N·m. Recomputed from the probe's "
            f"K values it is {v['probe_lo']:.4f}-{v['probe_hi']:.4f} N·m; the probe used unrounded K, which "
            "explains the last digit of the lower bound.",
            "Square markers follow the head type (ISO 10642 countersunk). The Round 10 torque is hollow grey, as "
            "the caption says; the adopted torque is filled orange.",
            "Limit lines (17.0 N·m RS02 peak and the 0.70 strip cap) are vermilion dashed; the K = 0.20 line "
            "uses a plain dash so the caption's 'dashed grey' holds.",
            "Panel letters are lower-case bold inside the top-left of each panel; the caption refers to them "
            "as (a) and (b).",
        ])
    side["computed"] = {k: round(x, 6) for k, x in v.items()}
    side["inputs"] = {"n": N_B, "d_m": D_M, "r_m": R_M, "mu_f": MU_F, "F_strip_N": F_STRIP, "K_socket": K_SOCK,
                      "K_csk_clamp": K_CLAMP, "K_csk_strip": K_STRIP, "cap": CAP, "RS02_peak_Nm": PEAK,
                      "T_R10_Nm": T_R10, "T_adopted_Nm": T_ADOPT}
    C.write_sidecar(STEM, side)
    print("wrote", [C.rel(q) for q in paths])
    print({k: round(x, 4) for k, x in v.items()})
    plt.close(fig)
    gc.collect()


if __name__ == "__main__":
    main()
