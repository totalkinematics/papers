"""Figure: analytic thermal and overload-allowance laws per actuator class (fig_thermal_overload_law_curves).

Every curve is produced by the anchor's own code, not re-typed formulas: the winding temperature by
sim.actuator.SimActuator.heat (stepped at the evaluation model's 2 ms physics step), the hold time by
lowlevel.safety.allowed_seconds on spec.actuators stall_curve data, and the cooling multiplier by
lowlevel.safety.Supervisor._track_overload. Each is then checked against the closed-form law the manuscript states
(Eqs. winding-thermal to overload-integrator). Analytic model laws only: no hardware measurement exists.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import math  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import _diagram as D  # noqa: E402

STEM = "fig_thermal_overload_law_curves"
RAW_OUT = C.RAW / "thermal_overload_law_curves.json"
CLASSES = ("RS03", "RS06", "RS02", "RS00", "EL05")
STEP_RATIOS = (0.5, 0.8, 1.0)


def compute() -> dict:
    import numpy as np

    acts = C.anchor_import("spec.actuators")
    simact = C.anchor_import("sim.actuator")
    safety = C.anchor_import("lowlevel.safety")
    robot = C.anchor_import("lowlevel.robot")
    table = acts.ACTUATORS
    ambient = simact.AMBIENT_C
    import xml.etree.ElementTree as ET

    option = ET.fromstring(C.anchor_bytes("assets/tk1.xml")).find("option")
    dt_eval = float(option.get("timestep"))  # sim.world steps heat() once per physics step of this model
    assert abs(dt_eval - 0.002) < 1e-12

    def steady(model: str, r: float) -> float:
        node = simact.SimActuator(1, table[model])
        node.applied_torque = r * node.actuator.stall_torque
        node.heat(120.0)  # one step of the full time constant lands exactly on the target
        return node.temperature

    r_a = np.linspace(0.0, 1.4, 281)
    t_ss = np.array([steady("RS03", r) for r in r_a])
    for model in CLASSES[1:]:
        other = np.array([steady(model, r) for r in r_a])
        assert np.max(np.abs(other - t_ss)) < 1e-9, model  # the law is the same in r for every class
    assert np.max(np.abs(t_ss - (25.0 + 85.0 * r_a**2))) < 1e-9
    trip = safety.LIMITS.temperature_trip
    assert abs(steady("RS03", 1.0) - trip) < 1e-9  # crosses 110 C at r = 1

    seconds = 600.0
    every = 250  # keep one sample in 250 steps (0.5 s)
    steps = round(seconds / dt_eval)
    step_curves = {}
    for r in STEP_RATIOS:
        node = simact.SimActuator(1, table["RS03"])
        node.applied_torque = r * node.actuator.stall_torque
        times, temps = [0.0], [node.temperature]
        for i in range(1, steps + 1):
            node.heat(dt_eval)
            if i % every == 0:
                times.append(i * dt_eval)
                temps.append(node.temperature)
        times, temps = np.array(times), np.array(temps)
        target = ambient + 85.0 * r * r
        exact = target - (target - ambient) * np.exp(-times / 120.0)
        assert np.max(np.abs(temps - exact)) < 0.01, r
        step_curves[r] = (times, temps)

    allow = {}
    for model in CLASSES:
        act = table[model]
        stall = act.stall_torque
        r_peak = act.peak_torque / stall
        assert abs(act.stall_curve[-1].torque - act.peak_torque) < 1e-12  # each curve ends at the class's peak
        grid = np.unique(np.concatenate([
            np.geomspace(1.0 + 1e-9, r_peak, 600),
            [1.02, *[p.torque / stall for p in act.stall_curve]],
        ]))
        hold = np.array([safety.allowed_seconds(act, r * stall) for r in grid])
        assert math.isinf(safety.allowed_seconds(act, stall)) and math.isinf(safety.allowed_seconds(act, 0.5 * stall))
        assert abs(safety.allowed_seconds(act, 1.02 * stall) - 3600.0) < 1e-9
        points = [(p.torque / stall, p.seconds) for p in act.stall_curve]
        for x, s in points:
            assert abs(safety.allowed_seconds(act, x * stall) - s) < 1e-9 * max(1.0, s)
        allow[model] = {"r": grid, "seconds": hold, "points": points, "stall": stall, "r_peak": r_peak}

    cooling = safety.LIMITS.cooling_time
    r_d = np.linspace(0.0, 1.6, 321)
    multiplier = []
    joint = next(j for j in C.anchor_import("spec.robot").LEG_JOINTS if j.actuator.model == "RS03")
    for r in r_d:
        sup = safety.Supervisor(joints=(joint,))
        sup.overload[joint.name] = 0.5
        sup._last_update = 0.0
        state = robot.JointState(0.0, 0.0, r * joint.actuator.stall_torque, ambient, True, (), 0.1)
        sup._track_overload(0.1, {joint.name: state})
        multiplier.append(max(0.0, 0.5 - sup.overload[joint.name]) * cooling / 0.1)
    multiplier = np.array(multiplier)
    assert np.max(np.abs(multiplier - np.maximum(0.0, 1.0 - r_d**2))) < 1e-9
    return {
        "r_a": r_a, "t_ss": t_ss, "trip": trip, "steps": step_curves, "allow": allow, "r_d": r_d,
        "m": multiplier, "cooling": cooling, "over_temperature": {m: table[m].over_temperature for m in CLASSES},
        "walk": safety.LIMITS.overload_walk, "overload_trip": safety.LIMITS.overload_trip,
    }


def draw(d: dict):
    import matplotlib.ticker as mticker

    tk = C.tk()
    P = C.palette()
    ghost = C.tones("ghost")
    fig, axes = tk.tk_figure("text", height=3.95, nrows=2, ncols=2)
    (ax_a, ax_b), (ax_c, ax_d) = axes
    series = {0.5: "cobalt", 0.8: "green", 1.0: "mauve"}
    tag = "analytic law, not hardware"

    # (a) steady-state winding temperature
    lo, hi = min(d["over_temperature"].values()), max(d["over_temperature"].values())
    ax_a.axhspan(lo, hi, xmin=0.0, xmax=1.0, color=ghost[3], lw=0.0, zorder=0)
    ax_a.text(0.03, (lo + hi) / 2, f"drive fault {lo:.0f}\u2013{hi:.0f} \u00b0C", fontsize=7, color=P["slatedeep"],
              ha="left", va="center", transform=ax_a.get_yaxis_transform())
    ax_a.axhline(d["trip"], color=P["vermilion"], lw=0.8, ls=tk.linestyle_for("vermilion"), zorder=1)
    ax_a.text(0.03, d["trip"] + 4, f"supervisor trip {d['trip']:.0f} \u00b0C", fontsize=7, color=P["slatedeep"],
              ha="left", va="bottom", transform=ax_a.get_yaxis_transform())
    ax_a.plot(d["r_a"], d["t_ss"], color=P["cobalt"], lw=1.2, ls="-", zorder=3)
    for r, name in series.items():
        ax_a.plot([r], [25.0 + 85.0 * r * r], ls="none", marker="o", ms=3.6, mfc=P["paper"], mec=P[name], mew=1.0,
                  zorder=4)
    ax_a.annotate("r = 1", xy=(1.0, d["trip"]), xytext=(1.12, 72.0), fontsize=7, color=P["ink"], ha="left",
                  va="center", arrowprops=dict(arrowstyle="-", color=P["slatedeep"], lw=0.4, shrinkA=1.0, shrinkB=2.0))
    ax_a.set_xlim(0.0, 1.4)
    ax_a.set_ylim(20.0, 200.0)
    ax_a.set_xticks([0.0, 0.5, 1.0])
    ax_a.set_xlabel(r"torque ratio $r = |\tau|/\tau_{\mathrm{stall}}$")
    ax_a.set_ylabel("steady-state $T_{\\mathrm{ss}}$ (\u00b0C)")
    C.note(ax_a, tag, 0.03, 0.97)

    # (b) first-order step responses
    ax_b.axhline(d["trip"], color=P["vermilion"], lw=0.8, ls=tk.linestyle_for("vermilion"), zorder=1)
    for r, name in series.items():
        times, temps = d["steps"][r]
        ax_b.plot(times, temps, color=P[name], lw=1.2, ls=tk.linestyle_for(name), zorder=3)
    times, temps = d["steps"][1.0]
    t_tau = float(temps[times.searchsorted(120.0)])
    ax_b.plot([120.0], [t_tau], ls="none", marker="o", ms=1.6, color=P["ink"], zorder=5)
    # the label sits in the gap between the r = 1.0 and r = 0.8 curves, so its leader crosses neither
    ax_b.annotate(r"$\tau_{\mathrm{th}}$ = 120 s", xy=(120.0, t_tau), xytext=(212.0, 85.0), fontsize=7,
                  color=P["ink"], ha="left", va="center",
                  arrowprops=dict(arrowstyle="-", color=P["slatedeep"], lw=0.4, shrinkA=1.0, shrinkB=1.5))
    for r, name in series.items():
        end = float(d["steps"][r][1][-1])
        ax_b.text(592.0, end - 3.0, f"r = {r:.1f}", fontsize=7, color=P["ink"], ha="right", va="top")
    ax_b.set_xlim(0.0, 600.0)
    ax_b.set_ylim(20.0, 120.0)
    ax_b.set_xticks([0, 120, 240, 360, 480, 600])
    ax_b.set_xlabel("time from 25 \u00b0C (s)")
    ax_b.set_ylabel("winding temperature (\u00b0C)")
    C.note(ax_b, tag, 0.97, 0.04, ha="right", va="bottom")

    # (c) allowed hold time, log-log, per class
    ax_c.axvspan(0.8, 1.0, color=ghost[2], lw=0.0, zorder=0)
    ax_c.text(0.895, 1.6, "\u221e for r \u2264 1", fontsize=7, color=P["slatedeep"], ha="center", va="bottom",
              rotation=90)
    order = ("cobalt", "vermilion", "green", "mauve", "sky")
    marks = tk.TK_MARKERS
    for i, model in enumerate(("RS03", "RS06", "RS02", "RS00", "EL05")):
        a = d["allow"][model]
        name = order[i]
        ax_c.plot(a["r"], a["seconds"], color=P[name], lw=1.2, ls=tk.linestyle_for(name), zorder=3, label=model)
        xs, ys = zip(*a["points"])
        ax_c.plot(xs, ys, ls="none", marker=marks[i], ms=3.0, mfc=P["paper"], mec=P[name], mew=0.8, zorder=4)
    ax_c.plot([1.02], [3600.0], ls="none", marker="o", ms=2.4, color=P["ink"], zorder=5)
    ax_c.annotate("1.02 " + r"$\tau_{\mathrm{stall}}$" + ", 3600 s", xy=(1.02, 3600.0), xytext=(1.12, 5200.0),
                  fontsize=7, color=P["ink"], ha="left", va="center",
                  arrowprops=dict(arrowstyle="-", color=P["slatedeep"], lw=0.4, shrinkA=1.0, shrinkB=1.0))
    ax_c.set_xscale("log")
    ax_c.set_yscale("log")
    ax_c.set_xlim(0.8, 6.0)
    ax_c.set_ylim(0.5, 10000.0)
    ax_c.xaxis.set_major_locator(mticker.FixedLocator([1, 2, 3, 4, 5]))
    ax_c.xaxis.set_major_formatter(mticker.FormatStrFormatter("%g"))
    ax_c.xaxis.set_minor_locator(mticker.NullLocator())
    ax_c.yaxis.set_major_locator(mticker.FixedLocator([1, 10, 100, 1000, 10000]))
    ax_c.yaxis.set_major_formatter(mticker.FixedFormatter(["1", "10", "100", "1000", "10\u2074"]))
    ax_c.yaxis.set_minor_locator(mticker.NullLocator())
    ax_c.set_xlabel(r"torque ratio $r = |\tau|/\tau_{\mathrm{stall}}$")
    ax_c.set_ylabel(r"allowed hold $t_{\mathrm{allow}}$ (s)")
    legend = ax_c.legend(loc="upper right", ncol=1, handlelength=2.2, borderaxespad=0.2, labelspacing=0.2,
                         fontsize=7)
    for text in legend.get_texts():
        text.set_color(P["ink"])
    # free corner under the curves: the widest line sits lowest, where every curve is far above it
    C.note(ax_c, "analytic law,\nnot hardware;\nmarkers: stall_curve", 1.06, 0.62, ha="left", va="bottom",
           transform=ax_c.transData)

    # (d) cooling multiplier
    ax_d.axvspan(1.0, 1.6, color=ghost[2], lw=0.0, zorder=0)
    ax_d.text(1.3, 0.62, "no cooling;\n$u$ accrues\n" + r"$dt/t_{\mathrm{allow}}$", fontsize=7,
              color=P["slatedeep"], ha="center", va="center")
    ax_d.plot(d["r_d"], d["m"], color=P["cobalt"], lw=1.2, ls="-", zorder=3)
    ax_d.set_xlim(0.0, 1.6)
    ax_d.set_ylim(0.0, 1.08)
    ax_d.set_xticks([0.0, 0.5, 1.0])
    ax_d.set_xlabel(r"torque ratio $r = |\tau|/\tau_{\mathrm{stall}}$")
    ax_d.set_ylabel(r"cooling multiplier $m$")
    C.note(ax_d, "analytic law,\nnot hardware;\n" + f"$du/dt = -m\\,/\\,{d['cooling']:.0f}$ s", 0.03, 0.03, va="bottom")

    for ax, letter in zip((ax_a, ax_b, ax_c, ax_d), "abcd"):
        tk.tk_panel_label(ax, letter)
    D.report_layout(fig, STEM)
    return fig


def main() -> list[Path]:
    C.tk()
    data = compute()
    C.write_json(RAW_OUT, _plain(data))
    C.assert_all_from_anchor()
    return C.save(draw(data), STEM)


def _plain(value):
    """numpy arrays and scalars as lists and floats, for the JSON record (inf is tagged by write_json)."""
    import numpy as np

    if isinstance(value, dict):
        return {(f"r={k:g}" if isinstance(k, float) else k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, np.ndarray):
        return [_plain(v) for v in value.tolist()]
    if isinstance(value, np.generic):
        return value.item()
    return value


if __name__ == "__main__":
    for path in main():
        print(C.paper_rel(path))
