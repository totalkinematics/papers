"""Figure 8: analytic diagonal-trot schedule and commanded foot path.

(a) Footfall phase schedule over two 0.5 s cycles: FL and BR at phase 0,
    FR and BL at phase 0.5, duty factor 0.5.
(b) Side view of the commanded foot path about the neutral point
    (+/-230, +/-182.5, -280) mm at 500 mm/s and at the 600 mm/s speed cap:
    linear stance sweep, cycloid swing with 40 mm peak lift, the 100 mm
    half-step limit and the 70 mm clamp under a 30 mm balance shift.

Every number comes from figures/data/fig09_gait_params.csv, frozen from the
pinned commit by figures/src/fig09_params.py; the equations are those of
firmware/src/gait.cpp (lines recorded in fig09_gait_params.json), evaluated
here at steady speed. Analytic: not a simulated or hardware foot path.
"""

from __future__ import annotations

import csv
import json
import math

import numpy as np
from matplotlib.patches import Rectangle

import _p14common as pc

tk = pc.setup()
C, INK, SLATEDEEP, SLATE, PAPER = pc.C, pc.INK, pc.SLATEDEEP, pc.SLATE, pc.PAPER
STEM = "fig08_trot_gait_analytic"
LEGS = ("FL", "FR", "BL", "BR")
KNOCKOUT = dict(boxstyle="square,pad=0.12", facecolor=PAPER, edgecolor="none")


def load_params():
    with (pc.DATA_DIR / "fig09_gait_params.csv").open(encoding="utf-8") as f:
        P = {r["name"]: float(r["value"]) for r in csv.DictReader(f)}
    meta = json.loads((pc.DATA_DIR / "fig09_gait_params.json").read_text(encoding="utf-8"))
    if meta["pin"] != pc.PIN_FULL:
        raise SystemExit("gait parameters were frozen at another commit")
    if pc.sha256(pc.DATA_DIR / "fig09_gait_params.csv") != meta["csv_sha256"]:
        raise SystemExit("fig09_gait_params.csv differs from its sidecar")
    return P, meta


def phase_offset(leg):
    return 0.0 if leg in ("FL", "BR") else 0.5


def foot_offset(p, s, P):
    duty = P["GAIT_DUTY"]
    if p < duty:
        return s * (1.0 - 2.0 * (p / duty)), 0.0
    u = (p - duty) / (1.0 - duty)
    d = 2.0 * (u - math.sin(2.0 * math.pi * u) / (2.0 * math.pi)) - 1.0
    return s * d, P["GAIT_STEP_HEIGHT"] * 0.5 * (1.0 - math.cos(2.0 * math.pi * u))


def half_step(v, P, shift=0.0):
    v = min(v, P["GAIT_SPEED_MAX_MM_S"])
    s = v * 0.5 * P["GAIT_PERIOD_S"] * P["GAIT_DUTY"]
    lim = max(0.0, P["GAIT_STEP_HALF_MAX"] - abs(shift))
    return min(s, lim), lim


def stance_intervals(leg, P, t_end):
    T, duty, off = P["GAIT_PERIOD_S"], P["GAIT_DUTY"], phase_offset(leg)
    out, k = [], -1
    while True:
        t0 = (k - off) * T
        if t0 >= t_end:
            return out
        a, b = max(t0, 0.0), min(t0 + duty * T, t_end)
        if b > a:
            out.append((a, b))
        k += 1


def main():
    P, pmeta = load_params()
    pc.require_in_tex(
        "two \\tkqty{0.5}{\\second} cycles",
        "duty factor \\num{0.5}",
        "FL+BR at phase \\num{0}, FR+BL at phase \\num{0.5}",
        "$(\\pm 230, \\pm 182.5, -280)\\,\\tkunit{\\milli\\meter}$",
        "\\tkqty{40}{\\milli\\meter} peak lift at \\tkqty{500}{\\milli\\meter\\per\\second} and \\tkqty{600}{\\milli\\meter\\per\\second}",
        "\\tkqty{62.5}{\\milli\\meter} and \\tkqty{75.0}{\\milli\\meter} half-steps",
        "\\tkqty{100}{\\milli\\meter} limit (vermilion)",
        "\\tkqty{70}{\\milli\\meter} balance clamp (grey)",
    )

    neutral = (0.5 * P["BODY_LENGTH"] + P["GAIT_FOOT_NEUTRAL_OFFSET_X"],
               P["ABAD_AXIS_Y"] + P["FOOT_ABAD_OFFSET"],
               -P["STANDING_HEIGHT_NOM"] + P["FOOT_BALL_RADIUS"])
    s500, lim0 = half_step(500.0, P)
    s600, _ = half_step(P["GAIT_SPEED_MAX_MM_S"], P)
    s600_shift, lim30 = half_step(P["GAIT_SPEED_MAX_MM_S"], P, shift=P["BALANCE_SHIFT_MAX"])
    T, duty, lift = P["GAIT_PERIOD_S"], P["GAIT_DUTY"], P["GAIT_STEP_HEIGHT"]
    expect = {"neutral": (230.0, 182.5, -280.0), "s500": 62.5, "s600": 75.0, "lim0": 100.0,
              "lim30": 70.0, "T": 0.5, "duty": 0.5, "lift": 40.0, "vmax": 600.0, "shift": 30.0}
    got = {"neutral": neutral, "s500": s500, "s600": s600, "lim0": lim0, "lim30": lim30,
           "T": T, "duty": duty, "lift": lift, "vmax": P["GAIT_SPEED_MAX_MM_S"],
           "shift": P["BALANCE_SHIFT_MAX"]}
    for k, v in expect.items():
        if np.max(np.abs(np.subtract(got[k], v))) > 1e-9:
            raise SystemExit("%s = %s, the caption says %s" % (k, got[k], v))

    W = tk.TEXT_WIDTH_IN
    left, right = 0.50, 0.10
    aw = W - left - right
    xb, zb = (-120.0, 120.0), (-30.0, 52.0)
    bh = aw * (zb[1] - zb[0]) / (xb[1] - xb[0])
    top, head_a, ah, gap_ab, head_b, below_b, note_h = 0.06, 0.14, 0.80, 0.44, 0.14, 0.38, 0.04
    H = round(top + head_a + ah + gap_ab + head_b + bh + below_b + note_h, 3)
    fig, ax0 = tk.tk_figure("text", height=H)
    fig.set_layout_engine("none")
    ax0.remove()
    ya = H - top - head_a - ah
    yb = ya - gap_ab - head_b - bh
    ax_a = fig.add_axes((left / W, ya / H, aw / W, ah / H))
    ax_b = fig.add_axes((left / W, yb / H, aw / W, bh / H))

    # (a) footfall schedule
    ax = ax_a
    t_end = 2.0 * T
    pair_col = {0.0: C["cobalt"], 0.5: C["amber"]}
    bar_h = 0.56
    for i, leg in enumerate(LEGS):
        ax.plot([0.0, t_end], [i, i], color=SLATE, lw=0.5, linestyle="-", zorder=1,
                solid_capstyle="butt")
        for a, b in stance_intervals(leg, P, t_end):
            ax.add_patch(Rectangle((a, i - bar_h / 2), b - a, bar_h, facecolor=pair_col[phase_offset(leg)],
                                   edgecolor="none", zorder=2))
        pc.label(ax, t_end + 0.025, i, "phase %g" % phase_offset(leg), size=7, color=SLATEDEEP,
                 ha="left", va="center")
    ax.axvline(T, color=SLATE, lw=0.5, linestyle=(0, (1.2, 1.2)), zorder=0.5)
    ax.set_xlim(0.0, 1.2)
    ax.set_xticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"])
    ax.spines["bottom"].set_bounds(0.0, t_end)
    ax.set_ylim(len(LEGS) - 0.5, -0.5)
    ax.set_yticks(range(len(LEGS)))
    ax.set_yticklabels(LEGS)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.grid(False)
    ax.set_xlabel("Time (s)")
    tk.tk_panel_label(ax, "a", dx_pt=-24.0, dy_pt=3.0)
    pc.label(ax, 0.125, -0.58, "stance", size=7, color=SLATEDEEP, ha="center", va="bottom", clip_on=False)
    pc.label(ax, 0.375, -0.58, "swing", size=7, color=SLATEDEEP, ha="center", va="bottom", clip_on=False)

    # (b) commanded foot path, side view
    ax = ax_b
    ax.set_xlim(*xb)
    ax.set_ylim(*zb)
    ax.set_aspect("equal", adjustable="box")
    mm_per_pt = (xb[1] - xb[0]) / (aw * 72.0)
    p = np.linspace(0.0, 1.0, 1201)
    paths = {key: np.array([foot_offset(q, s, P) for q in p]) for key, s in (("500", s500), ("600", s600))}
    st600 = dict(color=C["green"], lw=1.2, linestyle=(0, (1.2, 1.6)), zorder=3,
                 solid_capstyle="butt", dash_capstyle="butt")
    st500 = dict(color=C["cobalt"], lw=1.2, linestyle="-", zorder=4, solid_capstyle="butt",
                 solid_joinstyle="round")
    ax.plot(paths["600"][:, 0], paths["600"][:, 1], **st600)
    ax.plot(paths["500"][:, 0], paths["500"][:, 1], **st500)
    for s, col, z in ((s600, C["green"], 5), (s500, C["cobalt"], 6)):
        ax.plot([-s, s], [0.0, 0.0], linestyle="none", marker="o", ms=3.0, mfc=col, mec=PAPER,
                mew=0.5, zorder=z)

    pc.arrowhead(ax, (-30.0, 0.0), (-1.0, 0.0), color=C["cobalt"], length=4.4 * mm_per_pt,
                 half_width=1.9 * mm_per_pt, z=7)
    u = 0.30
    x_u = s500 * (2.0 * (u - math.sin(2 * math.pi * u) / (2 * math.pi)) - 1.0)
    z_u = lift * 0.5 * (1.0 - math.cos(2 * math.pi * u))
    tx = s500 * 2.0 * (1.0 - math.cos(2 * math.pi * u))
    tz = lift * math.pi * math.sin(2 * math.pi * u)
    pc.arrowhead(ax, (x_u, z_u), (tx, tz), color=C["cobalt"], length=4.4 * mm_per_pt,
                 half_width=1.9 * mm_per_pt, z=7)

    pc.label(ax, 0.0, lift + 1.8, "swing: cycloid, %g mm peak lift" % lift, size=7,
             color=SLATEDEEP, ha="center", va="bottom", bbox=KNOCKOUT)
    pc.label(ax, 6.0, 2.3, "stance: linear sweep", size=7, color=SLATEDEEP, ha="center",
             va="bottom", bbox=KNOCKOUT)
    pc.label(ax, 0.0, 19.0, "%g mm/s\n%.1f mm half-step" % (500, s500), size=7,
             color=INK, ha="center", va="center", linespacing=1.15, bbox=KNOCKOUT)

    zt = 27.0
    ut = math.acos(1.0 - zt / (0.5 * lift)) / (2 * math.pi)
    xt = -s600 * (2.0 * (ut - math.sin(2 * math.pi * ut) / (2 * math.pi)) - 1.0)
    L = 13.0
    ex, ez = xt + L * math.cos(math.radians(30)), zt + L * math.sin(math.radians(30))
    ax.plot([xt + 1.0 * math.cos(math.radians(30)), ex], [zt + 1.0 * math.sin(math.radians(30)), ez],
            color=SLATEDEEP, lw=tk.LINE_WIDTHS_PT["leader"], linestyle="-", zorder=6,
            solid_capstyle="butt")
    pc.label(ax, ex + 1.2, ez, "%g mm/s speed cap\n%.1f mm half-step" % (P["GAIT_SPEED_MAX_MM_S"], s600),
             size=7, ha="left", va="center", linespacing=1.15, bbox=KNOCKOUT)

    dims = (
        (lim30, -11.2, C["slate"], (0, (1.2, 1.2)),
         "\u00b1%g mm clamp at a %g mm balance shift" % (lim30, P["BALANCE_SHIFT_MAX"])),
        (lim0, -23.2, C["vermilion"], (0, (4.0, 2.0)), "\u00b1%g mm half-step limit" % lim0),
    )
    for half, zd, col, ls, text in dims:
        hl, hw = 3.6 * mm_per_pt, 1.5 * mm_per_pt
        ax.plot([-half + hl * 0.85, half - hl * 0.85], [zd, zd], color=col, lw=0.8, linestyle=ls,
                zorder=3, dash_capstyle="butt", solid_capstyle="butt")
        for sgn in (-1.0, 1.0):
            pc.arrowhead(ax, (sgn * half, zd), (sgn, 0.0), color=col, length=hl, half_width=hw, z=3.5)
            ax.plot([sgn * half, sgn * half], [zd - 1.4, -1.6], color=col, lw=0.5, linestyle="-",
                    zorder=3, solid_capstyle="butt")
        pc.label(ax, 0.0, zd + 1.2, text, size=7, color=SLATEDEEP, ha="center", va="bottom")

    ax.set_xticks([-100, -50, 0, 50, 100])
    ax.set_yticks([0, 20, 40])
    ax.spines["left"].set_bounds(0.0, 40.0)
    ax.set_xlabel("Fore\u2013aft foot offset (mm)")
    ax.set_ylabel("Foot height (mm)")
    ax.yaxis.set_label_coords(-0.075, (20.0 - zb[0]) / (zb[1] - zb[0]))
    tk.tk_panel_label(ax, "b", dx_pt=-24.0, dy_pt=3.0)

    pc.save(fig, STEM, sidecar={
        "kind": "analytic graphic",
        "data": ["figures/data/fig09_gait_params.csv", "figures/data/fig09_gait_params.json"],
        "generator": "figures/src/fig09_params.py",
        "equations": {k: "firmware/src/gait.cpp:%d" % v["line"]
                      for k, v in pmeta["gait_cpp_formulas"].items()},
        "evaluation": "steady speed (filtered speed equal to the command), yaw rate 0, "
                      "phase from 0; panel b without a balance shift",
        "values": {
            "neutral_point_mm": list(neutral),
            "half_stance_time_s": 0.5 * T * duty,
            "half_step_mm": {"500_mm_s": s500, "600_mm_s": s600,
                             "600_mm_s_at_30_mm_shift": s600_shift},
            "half_step_limit_mm": lim0,
            "half_step_clamp_at_30_mm_shift_mm": lim30,
            "peak_lift_mm": lift,
            "stance_windows_s": {leg: stance_intervals(leg, P, 2.0 * T) for leg in LEGS},
        },
    })
    print("wrote %s" % STEM)


if __name__ == "__main__":
    main()
