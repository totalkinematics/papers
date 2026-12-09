"""Figure 9: fresh run of dog1's committed MuJoCo locomotion check.

Data: figures/data/fig10_run_committed.csv / .json (committed 7.53 kg model) and
figures/data/fig10_run_mass8.94kg.csv / .json (scratch 8.94 kg mass override, not
committed), written by figures/src/fig10_run.py from a clean export of the pinned
commit.

Per-cycle panels aggregate the 10 ms log rows over each 0.5 s gait cycle
(maximum for tilt and torque, minimum for clearance). All five y-axis labels
share one horizontal anchor (-0.145), both mass series use 1.2 pt stroke
weight, and panel (e) labels its top/bottom bar encoding directly.
"""

from __future__ import annotations

import csv
import json

import numpy as np

import _p14common as pc

tk = pc.setup()
from matplotlib.patches import Rectangle  # noqa: E402

STEM = "fig09_locomotion_check_trace"
RUNS = (("committed", "7.53 kg committed model"),
        ("mass8.94kg", "8.94 kg mass override, not committed"))
LEGS = ("FL", "FR", "BL", "BR")
CYCLE_S = 0.5
ROW_S = 0.010

C = pc.C
INK, SLATEDEEP, SLATE, HAIR = pc.INK, pc.SLATEDEEP, pc.SLATE, pc.HAIR
STYLE = {
    "committed": dict(color=C["cobalt"], lw=1.2, linestyle="-"),
    "mass8.94kg": dict(color=SLATE, lw=1.2, linestyle=(0, (3.0, 1.6))),
}
GATE = dict(color=C["vermilion"], lw=0.8, linestyle=(0, (5.0, 2.5)), zorder=1)


def load(tag):
    meta = json.loads((pc.DATA_DIR / ("fig10_run_%s.json" % tag)).read_text(encoding="utf-8"))
    csv_path = pc.DATA_DIR / meta["csv"]
    if pc.sha256(csv_path) != meta["csv_sha256"]:
        raise SystemExit("%s changed after the run" % csv_path.name)
    if not meta["equality_gate"]["passed"] or meta["pin"] != pc.PIN_FULL:
        raise SystemExit("%s: equality gate or pin not as recorded" % tag)
    if not all(meta["checks"].values()) or meta["summary"]["fell"] is not None:
        raise SystemExit("%s: a check failed" % tag)
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    A = {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}
    s = meta["summary"]
    if (abs(A["distance_mm"][-1] - s["distance_mm"]) > 0.05
            or abs(np.nanmax(A["tilt_axis_max_deg"]) - s["max_tilt_deg"]) > 1e-4
            or abs(np.nanmin(A["hull_clearance_mm"]) - s["min_clearance_mm"]) > 1e-2
            or len(rows) != 1500 or abs(A["t_end_s"][-1] - 15.0) > 1e-9):
        raise SystemExit("%s: log does not reproduce the summary" % tag)
    d = {"meta": meta, "A": A, "t": A["t_end_s"]}
    n_cyc = int(round(15.0 / CYCLE_S))
    per = int(round(CYCLE_S / ROW_S))
    tau = np.maximum.reduce([A["tau_abad_peak_nm"], A["tau_a_peak_nm"], A["tau_b_peak_nm"]])
    d["tau_peak"] = float(tau.max())
    d["edges"] = np.arange(n_cyc + 1) * CYCLE_S
    d["tilt_cyc"] = A["tilt_axis_max_deg"].reshape(n_cyc, per).max(axis=1)
    d["tau_cyc"] = tau.reshape(n_cyc, per).max(axis=1)
    d["hull_cyc"] = np.nanmin(A["hull_clearance_mm"].reshape(n_cyc, per), axis=1)
    lowest = np.full(n_cyc, np.inf)
    n_swings = 0
    for leg in LEGS:
        sw = A["swing_" + leg].astype(int)
        h = A["foot_%s_max_mm" % leg]
        i = 0
        while i < len(sw):
            if sw[i]:
                j = i
                while j < len(sw) and sw[j]:
                    j += 1
                if i > 0 and j < len(sw):
                    mid = 0.5 * (A["t_s"][i] + A["t_end_s"][j - 1])
                    c = min(int(mid // CYCLE_S), n_cyc - 1)
                    lowest[c] = min(lowest[c], float(h[i:j].max()))
                    n_swings += 1
                i = j
            else:
                i += 1
    lowest[~np.isfinite(lowest)] = np.nan
    d["swing_cyc"] = lowest
    d["n_swings"] = n_swings
    d["touch"] = {leg: A["touch_" + leg].astype(bool) for leg in LEGS}
    return d


def steps(ax, edges, vals, **kw):
    y = np.append(vals, vals[-1])
    return ax.step(edges, y, where="post", solid_joinstyle="miter", **kw)


def _off(ax, dx_pt, dy_pt):
    from matplotlib.transforms import ScaledTranslation
    return ScaledTranslation(dx_pt / 72.0, dy_pt / 72.0, ax.figure.dpi_scale_trans)


def gate_label(ax, x, y, text, ha="left", va="bottom", dy_pt=1.5):
    pc.label(ax, x, y, text, size=7, color=SLATEDEEP, ha=ha, va=va,
             transform=ax.transData + _off(ax, 0.0, dy_pt if va == "bottom" else -dy_pt))


def main():
    pc.require_in_tex("\\num{15000} physics steps", "${\\ge}\\,\\tkqty{5.0}{\\meter}$",
                      "${\\ge}\\,\\tkqty{0.4}{\\meter\\per\\second}$", "$\\pm\\tkqty{10}{\\degree}$",
                      "${>}\\,\\tkqty{150}{\\milli\\meter}$", "\\tkqty{9.4176}{\\newton\\meter} limit",
                      "\\tkqty{7.53}{\\kilo\\gram}", "\\tkqty{8.94}{\\kilo\\gram}")
    runs = {tag: load(tag) for tag, _ in RUNS}
    crit = runs["committed"]["meta"]["criteria"]
    lim = runs["committed"]["meta"]["extra"]["torque_limit_nm"]
    if (crit != {"distance_mm": 5000.0, "speed_mm_s": 400.0, "tilt_deg": 10.0,
                 "clearance_mm": 150.0} or abs(lim - 9.4176) > 1e-9):
        raise SystemExit("criteria differ from the manuscript")
    for tag, d in runs.items():
        if d["tau_peak"] >= lim:
            raise SystemExit("%s reaches the torque limit; revise the panel" % tag)

    W = tk.TEXT_WIDTH_IN
    left, right = 0.68, 0.10
    head = 0.17
    panels = (("dist", 0.68), ("tilt", 0.50), ("clear", 0.68), ("tau", 1.28), ("touch", 0.54))
    top_pad, bottom = 0.14, 0.42
    H = round(top_pad + sum(h + head for _, h in panels) + 0.04 * (len(panels) - 1) + bottom, 2)
    fig, ax0 = tk.tk_figure("text", height=H)
    fig.set_layout_engine("none")
    ax0.remove()

    axes = {}
    y = H - top_pad
    for name, h in panels:
        y -= head + h
        axes[name] = fig.add_axes((left / W, y / H, (W - left - right) / W, h / H))
        y -= 0.04
    for ax in axes.values():
        ax.set_xlim(0.0, 15.0)
        ax.set_xticks([0, 3, 6, 9, 12, 15])
        ax.tick_params(axis="x", labelbottom=False)
    axes["touch"].tick_params(axis="x", labelbottom=True)
    axes["touch"].set_xlabel("Time (s)")

    YLAB_X = -0.130
    PLAB_DX, PLAB_DY = 0.0, 3.0

    # a: forward distance.
    ax = axes["dist"]
    for tag, _ in RUNS:
        d = runs[tag]
        ax.plot(np.r_[0.0, d["t"]], np.r_[0.0, d["A"]["distance_mm"] / 1000.0], zorder=3,
                **STYLE[tag])
    ax.axhline(5.0, **GATE)
    ax.plot([0.0, 15.0], [0.0, 0.4 * 15.0], **GATE)
    ax.set_ylim(0.0, 7.0)
    ax.set_yticks([0, 2, 4, 6])
    ax.set_ylabel("Distance (m)")
    ax.yaxis.set_label_coords(YLAB_X, 0.5)
    gate_label(ax, 0.15, 5.0, "5.0 m gate")
    tk.tk_annotate(ax, "mean 0.4 m/s gate", (10.5, 0.4 * 10.5), offset=(10.0, -10.0), fontsize=7)
    c = runs["committed"]["meta"]["summary"]
    o = runs["mass8.94kg"]["meta"]["summary"]
    pc.label(ax, 14.85, 0.35, "%.2f m (7.53 kg) and %.2f m (8.94 kg)"
             % (c["distance_mm"] / 1000.0, o["distance_mm"] / 1000.0),
             size=7, color=SLATEDEEP, ha="right", va="bottom")
    tk.tk_panel_label(ax, "a", dx_pt=PLAB_DX, dy_pt=PLAB_DY)

    # b: body tilt.
    ax = axes["tilt"]
    for tag, _ in RUNS:
        d = runs[tag]
        steps(ax, d["edges"], d["tilt_cyc"], zorder=3, **STYLE[tag])
    ax.axhline(10.0, **GATE)
    ax.set_ylim(0.0, 11.5)
    ax.set_yticks([0, 5, 10])
    ax.set_ylabel("Tilt (\u00b0)")
    ax.yaxis.set_label_coords(YLAB_X, 0.5)
    gate_label(ax, 0.15, 10.0, "10\u00b0 per-axis gate", va="top", dy_pt=1.5)
    tk.tk_panel_label(ax, "b", dx_pt=PLAB_DX, dy_pt=PLAB_DY)

    # c: clearance (torso hull and swing foot).
    ax = axes["clear"]
    for tag, _ in RUNS:
        d = runs[tag]
        steps(ax, d["edges"], d["hull_cyc"], zorder=3, **STYLE[tag])
        steps(ax, d["edges"], d["swing_cyc"], zorder=3, **STYLE[tag])
    ax.axhline(150.0, **GATE)
    ax.set_ylim(0.0, 245.0)
    ax.set_yticks([0, 100, 200])
    ax.set_ylabel("Clearance (mm)")
    ax.yaxis.set_label_coords(YLAB_X, 0.5)
    gate_label(ax, 0.15, 150.0, "150 mm torso gate", va="top", dy_pt=1.5)
    pc.label(ax, 0.15, 208.0, "torso hull (lowest/cycle)", size=7,
             color=SLATEDEEP, ha="left", va="bottom")
    pc.label(ax, 0.15, 38.0, "swing foot (lowest peak/cycle)", size=7,
             color=SLATEDEEP, ha="left", va="bottom")
    tk.tk_panel_label(ax, "c", dx_pt=PLAB_DX, dy_pt=PLAB_DY)

    # d: peak absolute joint torque.
    ax = axes["tau"]
    for tag, _ in RUNS:
        d = runs[tag]
        steps(ax, d["edges"], d["tau_cyc"], zorder=3, **STYLE[tag])
    ax.axhline(lim, **GATE)
    ax.set_ylim(0.0, 11.0)
    ax.set_yticks([0, 4, 8])
    ax.set_ylabel("Peak |\u03c4| (N\u00b7m)")
    ax.yaxis.set_label_coords(YLAB_X, 0.5)
    gate_label(ax, 0.15, lim, "9.4176 N\u00b7m limit", va="bottom", dy_pt=2.4)
    pc.label(ax, 14.85, 8.76, "8.94 kg override (peak %.2f N\u00b7m)" % runs["mass8.94kg"]["tau_peak"],
             size=7, color=SLATEDEEP, ha="right", va="center")
    pc.label(ax, 14.85, 5.45, "7.53 kg committed (peak %.2f N\u00b7m)" % runs["committed"]["tau_peak"],
             size=7, color=C["cobalt"], ha="right", va="center")
    tk.tk_panel_label(ax, "d", dx_pt=PLAB_DX, dy_pt=PLAB_DY)

    # e: foot-contact raster with explicit top/bottom bar label.
    ax = axes["touch"]
    t0 = runs["committed"]["A"]["t_s"] - 0.001
    for i, leg in enumerate(LEGS):
        for tag, y0, hh, col in (("committed", i - 0.34, 0.44, C["cobalt"]),
                                 ("mass8.94kg", i + 0.16, 0.18, SLATE)):
            on = runs[tag]["touch"][leg]
            k = 0
            while k < len(on):
                if on[k]:
                    j = k
                    while j < len(on) and on[j]:
                        j += 1
                    ax.add_patch(Rectangle((t0[k], y0), (j - k) * ROW_S, hh, facecolor=col,
                                           edgecolor="none", zorder=2))
                    k = j
                else:
                    k += 1
    ax.set_ylim(len(LEGS) - 0.5, -0.5)
    ax.set_yticks(range(len(LEGS)))
    ax.set_yticklabels(LEGS)
    ax.tick_params(axis="y", length=0)
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_ylabel("Contact")
    ax.yaxis.set_label_coords(YLAB_X, 0.5)
    pc.label(ax, 15.0, -0.65, "top bar: 7.53 kg \u00b7 bottom bar: 8.94 kg", size=7,
             color=SLATEDEEP, ha="right", va="bottom", clip_on=False)
    tk.tk_panel_label(ax, "e", dx_pt=PLAB_DX, dy_pt=PLAB_DY)

    meta = {}
    for tag, d in runs.items():
        s = d["meta"]["summary"]
        meta[tag] = {
            "distance_m": round(s["distance_mm"] / 1000.0, 4),
            "speed_m_s": round(s["speed_mm_s"] / 1000.0, 5),
            "max_tilt_deg": round(s["max_tilt_deg"], 4),
            "min_torso_clearance_mm": round(s["min_clearance_mm"], 3),
            "peak_joint_torque_nm": round(d["tau_peak"], 4),
            "complete_swings": d["n_swings"],
        }
    pc.save(fig, STEM, sidecar={
        "kind": "data graphic",
        "data": ["figures/data/fig10_run_committed.csv", "figures/data/fig10_run_committed.json",
                 "figures/data/fig10_run_mass8.94kg.csv", "figures/data/fig10_run_mass8.94kg.json"],
        "generator": "figures/src/fig10_run.py",
        "aggregation": "panels b-d: per 0.5 s gait cycle (max tilt, max torque, min clearance; "
                       "swing foot = lowest per-swing peak sole height in the cycle)",
        "values": meta,
    })
    print("wrote %s (%.2f x %.2f in)" % (STEM, W, H))


if __name__ == "__main__":
    main()
