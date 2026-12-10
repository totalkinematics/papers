"""Figure: the endurance runs of tools/walk_eval.py --long, run by run (fig_walk_eval_endurance_allowance).

One row per Endurance record the anchor's clock_runs() and gate_runs() return for the shipped walk.onnx, as a T1
simulation rerun at the anchor (raw_materials/walk_eval_T1.json, written by dump_walk_eval_t1.py): three runs by the
clock that gate nothing, and the two runs of the legs gate that must not trip. Four panels read the same records:
(a) the highest overload allowance any supervised joint reached during the run, against the supervisor's walk and
trip thresholds (lowlevel/safety.py LIMITS); (b) each leg joint's RMS torque over the walking steps divided by its
actuator's standstill rating (spec/actuators.py); (c) the run's length beside the time the same duty would take to use
the allowance up, as the anchor's own Endurance.seconds_to_trip computes it (inf when a joint ends the run with nothing
used); (d) the hottest simulated winding at the end of the run, from the first-order model in sim/actuator.py, against
the supervisor's temperature trip. Every record name, schedule, walk count and limit is rebuilt from the anchor and
checked against the record. Simulation only; no hardware exists.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import inspect  # noqa: E402
import math  # noqa: E402
import statistics  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import _diagram as D  # noqa: E402

STEM = "fig_walk_eval_endurance_allowance"
HEIGHT = 3.125
RAW_OUT = C.RAW / "walk_eval_endurance_allowance.json"
T1_WALK = C.RAW / "walk_eval_T1.json"

# Layout (inches). Every panel's y data unit is one inch of the page, so rows, header bands and notes share one grid.
AXES_BOTTOM, AXES_H = 0.825, 2.12
ROW_Y = (1.79, 1.48, 1.17, 0.75, 0.44)
"""Row lines: the three clock runs, then the two gate runs."""
HEADER_Y = (2.00, 0.96)
"""Centre lines of the two group header bands (clock runs, gate runs)."""
NOTE_Y = (0.19, 0.075)
"""Baselines of the notes in the band under the last row."""
LINE = 0.0625
"""Half the leading of a two-line label set on a row."""
LABEL_RIGHT = 1.40
PANELS = (("a", 1.52, 0.98), ("b", 2.70, 1.05), ("c", 3.95, 1.17), ("d", 5.32, 1.13))
NOTE_X = 0.02
"""Inset of a panel's notes from its left edge."""
PEAK_X = (0.0, 0.0065)
RATIO_X = (0.0, 1.1)
TEMP_X = (20.0, 120.0)
LOG_X = (2.0, 9.2)
"""Panel (c) in log10 seconds: the axis runs to BREAK[0], the 'never' column sits beyond BREAK[1]."""
BREAK = (7.6, 8.0)
NEVER_X = 8.6

SUPERSCRIPT = str.maketrans("0123456789", "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _side_name(joint: str) -> str:
    side, _, rest = joint.partition("_")
    return f"{side[0].upper()} {rest.replace('_', ' ')}"


def compute() -> dict:
    W = C.anchor_import("tools.walk_eval")
    robot = C.anchor_import("spec.robot")
    safety = C.anchor_import("lowlevel.safety")
    simact = C.anchor_import("sim.actuator")
    t1 = C.read_json(T1_WALK)
    onnx = C.PINNED["assets/policies/walk.onnx"]
    assert t1["commit"] == C.ANCHOR and t1["policy"]["sha256"] == onnx, "T1 record of another commit/policy"
    limits = safety.LIMITS
    assert W.LIMITS is limits, "walk_eval judges by the supervisor's own limits"
    legs = [j.name for j in robot.LEG_JOINTS]
    assert len(legs) == 12 and len(robot.ARM_JOINTS) == 10

    # Which joints the record's peak and hottest range over: the supervisor of the simulated robot walk_eval stands
    # up tallies every joint of SimRobot's default body, the legs and the arms (the Endurance docstring says leg joint).
    supervised = [j.name for j in robot.LEGS.joints]
    assert inspect.signature(W.SimRobot.__init__).parameters["body"].default is robot.LEGS
    assert "sim = SimRobot()" in inspect.getsource(W.standing)
    assert "self.supervisor = Supervisor(limits, hardware.body.joints)" in C.anchor_bytes(
        "lowlevel/safety.py").decode("utf-8")
    endurance_src = inspect.getsource(W.endurance)
    assert "overload = loop.robot.supervisor.overload" in endurance_src
    assert "peak = _peak(peak, overload.values())" in endurance_src
    assert "for joint in loop.body.joints" in inspect.getsource(W._hottest)
    assert len(supervised) == len(legs) + len(robot.ARM_JOINTS)

    # The record names and schedules, rebuilt from the anchor's constants and checked against its source.
    clock_src, gate_src, paced_src = (inspect.getsource(f) for f in (W.clock_runs, W.gate_runs, W.paced_laps))
    for needle in ("[((LONG_SPEED, 0.0, 0.0), LONG_SECONDS)]",
                   "[((LONG_SPEED, 0.0, 0.0), RULE_WALK), ((0.0, 0.0, 0.0), RULE_STAND)] * 4",
                   "laps_schedule = lap_schedule(rest)"):
        assert needle in clock_src, needle
    for needle in ("gate_schedule(),", "wait=True", "paced_laps(policy_path)[1]"):
        assert needle in gate_src, needle
    assert "lap_schedule(rest, laps, metres)" in paced_src
    assert 'title = f"{laps} laps of {metres:g} m, {rest:.0f} s rests from the thermal model"' in paced_src
    clock_doc, gate_doc = inspect.getdoc(W.clock_runs), inspect.getdoc(W.gate_runs)
    assert "they gate nothing" in clock_doc and gate_doc.startswith("The runs that must not trip")
    assert "by the clock (reported, not gated;" in inspect.getsource(W.main)
    clock_rest, paced_rest = float(t1["clock_rest_s"]), float(t1["paced_rest_s"])
    assert clock_rest == W.CLOCK_REST and math.isfinite(paced_rest) and 0.0 <= paced_rest <= W.MAX_REST
    walk = (W.LONG_SPEED, 0.0, 0.0)
    stand = (0.0, 0.0, 0.0)
    runs = (  # group, record, its name, its schedule, the row label and what the label's second line adds
        ("clock", t1["clock_runs"][0], f"{W.LONG_SECONDS:.0f} s at {W.LONG_SPEED} m/s",
         [(walk, W.LONG_SECONDS)], f"{W.LONG_SECONDS:.0f} s at {W.LONG_SPEED} m/s", ""),
        ("clock", t1["clock_runs"][1], f"{W.RULE_WALK:.0f} s walks, {W.RULE_STAND:.0f} s stands",
         [(walk, W.RULE_WALK), (stand, W.RULE_STAND)] * 4, f"{W.RULE_WALK:.0f} s walks, {W.RULE_STAND:.0f} s stands",
         ""),
        ("clock", t1["clock_runs"][2], f"{W.LAPS} laps of {W.LAP_METRES:.0f} m, {clock_rest:.0f} s rests",
         W.lap_schedule(clock_rest), f"{W.LAPS} laps of {W.LAP_METRES:.0f} m, {clock_rest:.0f} s rests", ""),
        ("gate", t1["gate_runs"][0],
         f"the legs gate: {W.LAPS} laps of {W.LAP_METRES:.0f} m, then {W.BOTTLE_TRIES} bottle tries carrying "
         f"{W.CARRY_KG:g} kg back, standing until walk is allowed",
         W.gate_schedule(), f"legs gate and {W.BOTTLE_TRIES} bottle tries", ""),
        ("gate", t1["gate_runs"][1],
         f"{W.LAPS} laps of {W.LAP_METRES:g} m, {paced_rest:.0f} s rests from the thermal model",
         W.lap_schedule(paced_rest), f"{W.LAPS} laps, thermal-model rests", f", {paced_rest:.0f} s rests"),
    )
    assert len(t1["clock_runs"]) == 3 and len(t1["gate_runs"]) == 2

    stall = {j: robot.JOINT_BY_NAME[j].actuator.stall_torque for j in legs}
    records = []
    for group, rec, name, schedule, label, detail in runs:
        assert rec["name"] == name, (rec["name"], name)
        assert rec["ok"] is True and rec["tripped"] == "" and rec["refused"] is False, name
        assert set(rec["allowance"]) == set(legs) and set(rec["rms"]) == set(legs)
        allowance = {j: float(rec["allowance"][j]) for j in legs}
        rms = {j: float(rec["rms"][j]) for j in legs}
        hot_joint, hot_c = rec["hottest"]["joint"], float(rec["hottest"]["celsius"])
        # the anchor's own Endurance, rebuilt from the record, restates every derived number exactly
        e = W.Endurance(rec["name"], rec["seconds"], rec["tripped"], allowance, (hot_joint, hot_c), rec["walks"],
                        rec["refused"], rec["longest_wait"], rec["peak"], rms)
        assert e.ok
        to_trip = {}
        for j in legs:
            assert e.slope(j) == rec["slope_per_s"][j], (name, j)
            assert math.isclose(e.slope(j), allowance[j] / rec["seconds"], rel_tol=1e-12, abs_tol=0.0)
            to_trip[j] = e.seconds_to_trip(j)
            assert to_trip[j] == C.untag(rec["seconds_to_trip"][j]), (name, j)
            assert math.isinf(to_trip[j]) == (allowance[j] == 0.0)
            if math.isfinite(to_trip[j]):
                assert math.isclose(to_trip[j], limits.overload_trip / e.slope(j), rel_tol=1e-15)
        # walks begun: one per walking phase of the schedule (nothing tripped or was refused)
        walks = sum(1 for command, *_ in schedule if any(command))
        assert rec["walks"] == walks, (name, rec["walks"], walks)
        # the run cannot be shorter than its schedule's control ticks; starting each walk adds time
        nominal = sum(round(s * W.CONTROL_RATE_HZ) for _, s, *_ in schedule) / W.CONTROL_RATE_HZ
        assert rec["seconds"] >= nominal - 1e-6, (name, rec["seconds"], nominal)
        ratio = {j: rms[j] / stall[j] for j in legs}
        top = max(ratio, key=ratio.get)
        max_end = max(allowance.values())
        assert rec["peak"] >= max_end and rec["peak"] < limits.overload_walk
        assert hot_joint in supervised and simact.AMBIENT_C < hot_c < limits.temperature_trip
        assert all(math.isfinite(r) and r < 1.0 for r in ratio.values())
        records.append({
            "group": group,
            "name": name,
            "label": label,
            "label_detail": detail,
            "seconds": rec["seconds"],
            "nominal_schedule_seconds": nominal,
            "walks": walks,
            "longest_wait_s": rec["longest_wait"],
            "peak": rec["peak"],
            "end_allowance": allowance,
            "end_allowance_max": max_end,
            "rms_Nm": rms,
            "rms_ratio": ratio,
            "rms_ratio_top": {"joint": top, "ratio": ratio[top]},
            "seconds_to_trip": to_trip,
            "never": sum(1 for v in to_trip.values() if math.isinf(v)),
            "hottest": {"joint": hot_joint, "celsius": hot_c},
        })
    tops = {r["rms_ratio_top"]["joint"] for r in records}
    assert tops == {"left_ankle_pitch"}, tops
    end_max = max(r["end_allowance_max"] for r in records)
    end_bound = math.ceil(end_max * 1e5) / 1e5
    assert end_max <= end_bound
    assert max(r["peak"] for r in records) < PEAK_X[1]
    finite = [math.log10(v) for r in records for v in r["seconds_to_trip"].values() if math.isfinite(v)]
    assert finite and LOG_X[0] < min(math.log10(r["seconds"]) for r in records) and max(finite) < BREAK[0]
    stale = "each ends in a trip or in a walk the supervisor refuses"
    return {
        "provenance": ("T1 simulation rerun of tools/walk_eval.py clock_runs() and gate_runs() (the --long runs) at "
                       "the anchor; winding temperatures from sim/actuator.py's first-order model; no hardware"),
        "commit": C.ANCHOR,
        "policy": {"path": "assets/policies/walk.onnx", "sha256": onnx},
        "inputs": {C.paper_rel(T1_WALK): C.sha256(T1_WALK)},
        "limits": {"overload_walk": limits.overload_walk, "overload_trip": limits.overload_trip,
                   "temperature_trip_C": limits.temperature_trip, "cooling_time_s": limits.cooling_time,
                   "source": "lowlevel/safety.py Limits"},
        "ambient_C": simact.AMBIENT_C,
        "stall_Nm": stall,
        "control_rate_hz": W.CONTROL_RATE_HZ,
        "clock_rest_s": clock_rest,
        "paced_rest_s": paced_rest,
        "supervised_joints": {"count": len(supervised), "legs": len(legs), "arms": len(robot.ARM_JOINTS),
                              "note": ("peak and hottest range over every supervised joint (SimRobot's default body, "
                                       "legs and arms); end-of-run allowance, RMS and time to trip over the 12 leg "
                                       "joints")},
        "end_allowance_bound": end_bound,
        "repository_text_vs_rerun": {
            "module_docstring_says_clock_runs": stale,
            "module_docstring_has_it": stale in W.__doc__,
            "clock_runs_docstring": "Each is expected to end early, in a trip or in a walk the supervisor refuses",
            "clock_runs_docstring_has_it": "Each is expected to end early" in clock_doc,
            "t1_rerun": "every clock run ran its whole schedule: no trip and no refusal",
        },
        "records": records,
    }


def draw(d: dict):
    import matplotlib

    tk = C.tk()
    P = C.palette()
    rc = matplotlib.rcParams
    fig = D.figure(C.WIDE, HEIGHT)
    top = AXES_BOTTOM + AXES_H
    recs = d["records"]
    lim = d["limits"]
    limit_ls = tk.linestyle_for("vermilion")
    dot = dict(ls="none", marker="o", ms=3.4, mfc=P["cobalt"], mec=P["cobalt"], mew=0.0, zorder=4, clip_on=False)

    # the row labels, shared by every panel
    lab = D.inch_axes(fig, 0.0, AXES_BOTTOM, LABEL_RIGHT + 0.05, AXES_H)
    for y, header in zip(HEADER_Y, ("clock runs, not gated", "gate runs, must not trip")):
        D.text(lab, LABEL_RIGHT, y, header, ha="right", fontweight="bold")
    for y, r in zip(ROW_Y, recs):
        second = f"{r['seconds']:.0f} s, {_plural(r['walks'], 'walk')}{r['label_detail']}"
        D.text(lab, LABEL_RIGHT, y + LINE, r["label"], ha="right")
        D.text(lab, LABEL_RIGHT, y - LINE, second, ha="right", color="slate")

    def panel(left: float, width: float, xlim: tuple[float, float]):
        ax = D.data_axes(fig, left, AXES_BOTTOM, width, AXES_H)
        for y in ROW_Y:
            ax.axhline(y, color=P["grid"], lw=0.5, ls="-", zorder=0)
        ax.set_xlim(*xlim)
        ax.set_ylim(0.0, AXES_H)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.grid(False)
        return ax

    def notes(ax, width: float, lines, x_in: float = NOTE_X):
        for k, line in enumerate(lines):
            ax.text(x_in / width, NOTE_Y[k], line, transform=ax.get_yaxis_transform(), ha="left", va="baseline",
                    fontsize=7, color=P["slate"], clip_on=False)

    def header(ax, x, s: str, color: str = "slatedeep", ha: str = "right", dx_in: float = -0.04, frac: bool = False):
        transform = ax.get_yaxis_transform() if frac else ax.transData
        ax.annotate(s, xy=(x, HEADER_Y[0]), xycoords=transform, xytext=(dx_in * 72.0, 0.0),
                    textcoords="offset points", ha=ha, va="center", fontsize=7, color=P[color], annotation_clip=False)

    (_, a_left, a_w), (_, b_left, b_w), (_, c_left, c_w), (_, d_left, d_w) = PANELS

    # (a) the highest allowance used during the run, far under the supervisor's thresholds
    ax_a = panel(a_left, a_w, PEAK_X)
    for y, r in zip(ROW_Y, recs):
        ax_a.plot([r["peak"]], [y], **dot)
        ax_a.annotate(f"{r['peak']:.4f}", xy=(r["peak"], y), xytext=(4.0, 0.0), textcoords="offset points",
                      ha="left", va="center", fontsize=7, color=P["ink"])
    ax_a.set_xticks([0.0, 0.002, 0.004, 0.006])
    ax_a.set_xticklabels(["0", "0.002", "0.004", "0.006"])
    header(ax_a, 1.0, f"walk {lim['overload_walk']:g}, trip {lim['overload_trip']:g} \u2192", dx_in=0.0, frac=True)
    notes(ax_a, a_w, ("end of run: all 60", f"leg $u_j$ \u2264 {d['end_allowance_bound']:.5f}"))
    ax_a.set_xlabel("peak allowance used $u$")

    # (b) each leg joint's RMS torque against its actuator's standstill rating
    ax_b = panel(b_left, b_w, RATIO_X)
    ax_b.axvline(1.0, color=P["vermilion"], lw=0.8, ls=limit_ls, zorder=1)
    for y, r in zip(ROW_Y, recs):
        top_joint = r["rms_ratio_top"]["joint"]
        others = [v for j, v in r["rms_ratio"].items() if j != top_joint]
        ax_b.plot(others, [y] * len(others), ls="none", marker="o", ms=3.0, mfc=P["paper"], mec=P["slate"], mew=0.6,
                  zorder=3, clip_on=False)
        best = r["rms_ratio_top"]["ratio"]
        ax_b.plot([best], [y], **dot)
        ax_b.annotate(f"{best:.2f}", xy=(best, y), xytext=(4.0, 0.0), textcoords="offset points", ha="left",
                      va="center", fontsize=7, color=P["ink"])
    ax_b.set_xticks([0.0, 0.5, 1.0])
    ax_b.set_xticklabels(["0", "0.5", "1.0"])
    header(ax_b, 1.0, "standstill rating")
    notes(ax_b, b_w, (f"filled: {_side_name(recs[0]['rms_ratio_top']['joint'])}",))
    ax_b.set_xlabel(r"RMS ratio $\tau_{\mathrm{RMS}}/\tau_{\mathrm{stall}}$")

    # (c) the run's length beside the time the same duty would take to trip, on a broken log axis
    ax_c = panel(c_left, c_w, LOG_X)
    scale = c_w / (LOG_X[1] - LOG_X[0])  # inches per decade
    for y, r in zip(ROW_Y, recs):
        ax_c.plot([math.log10(r["seconds"])], [y], ls="none", marker="|", ms=5.0, mew=0.8, mec=P["slate"], zorder=3,
                  clip_on=False)
        finite = [math.log10(v) for v in r["seconds_to_trip"].values() if math.isfinite(v)]
        if finite:
            ax_c.plot(finite, [y] * len(finite), **dot)
        if r["never"]:
            ax_c.plot([NEVER_X], [y], ls="none", marker=">", ms=3.4, mfc=P["slatedeep"], mec=P["slatedeep"], mew=0.0,
                      zorder=4, clip_on=False)
            ax_c.annotate(f"\u00d7{r['never']}", xy=(NEVER_X, y), xytext=(-6.0, 0.0), textcoords="offset points",
                          ha="right", va="center", fontsize=7, color=P["slatedeep"])
    ax_c.annotate("run length", xy=(math.log10(recs[1]["seconds"]), ROW_Y[1]), xytext=(0.05 * 72.0, 0.0),
                  textcoords="offset points", ha="left", va="center", fontsize=7, color=P["slate"])
    every = [math.log10(v) for r in recs for v in r["seconds_to_trip"].values() if math.isfinite(v)]
    header(ax_c, statistics.median(every), "projected trip", color="cobalt", ha="center", dx_in=0.0)
    ax_c.spines["bottom"].set_visible(False)
    edge = dict(color=rc["axes.edgecolor"], lw=rc["axes.linewidth"], ls="-", solid_capstyle="butt", zorder=2.5,
                clip_on=False)
    ax_c.plot([LOG_X[0], BREAK[0]], [0.0, 0.0], **edge)
    ax_c.plot([BREAK[1], LOG_X[1]], [0.0, 0.0], **edge)
    slant = 0.012 / scale
    for x in BREAK:
        ax_c.plot([x - slant, x + slant], [-0.03, 0.03], **edge)
    ax_c.set_xticks([2.0, 4.0, 6.0, NEVER_X])
    ax_c.set_xticklabels([f"10{str(int(v)).translate(SUPERSCRIPT)}" for v in (2.0, 4.0, 6.0)] + ["never"])
    ax_c.set_xticks([3.0, 5.0, 7.0], minor=True)
    ax_c.set_xticklabels([], minor=True)
    notes(ax_c, c_w, ("never: zero allowance", "at the end of the run"))
    ax_c.set_xlabel("time (s)")

    # (d) the hottest simulated winding at the end of the run, against the supervisor's trip
    ax_d = panel(d_left, d_w, TEMP_X)
    ax_d.axvline(lim["temperature_trip_C"], color=P["vermilion"], lw=0.8, ls=limit_ls, zorder=1)
    ax_d.axvline(d["ambient_C"], color=P["hair"], lw=0.6, ls="-", zorder=0.5)
    for y, r in zip(ROW_Y, recs):
        c = r["hottest"]["celsius"]
        ax_d.plot([c], [y], **dot)
        ax_d.annotate(f"{c:.1f} \u00b0C", xy=(c, y + LINE), xytext=(4.0, 0.0), textcoords="offset points",
                      ha="left", va="center", fontsize=7, color=P["ink"])
        ax_d.annotate(_side_name(r["hottest"]["joint"]), xy=(c, y - LINE), xytext=(4.0, 0.0),
                      textcoords="offset points", ha="left", va="center", fontsize=7, color=P["slate"])
    ax_d.set_xticks([30.0, 70.0, 110.0])
    ax_d.set_xticklabels(["30", "70", "110"])
    header(ax_d, lim["temperature_trip_C"], "supervisor trip")
    amb_in = (d["ambient_C"] - TEMP_X[0]) / (TEMP_X[1] - TEMP_X[0]) * d_w
    notes(ax_d, d_w, (f"ambient {d['ambient_C']:g} \u00b0C", "first-order model"), x_in=amb_in + 0.04)
    ax_d.set_xlabel("hottest winding (\u00b0C)")

    # provenance tags, panel letters and the footnote
    head = D.inch_axes(fig, 0.0, top, C.WIDE, HEIGHT - top)
    for letter, left, _w in PANELS:
        D.text(head, left, 0.025, "T1 simulation rerun", ha="left", va="bottom", color="slate")
        D.panel_letter(fig, 0.012 if letter == "a" else left - 0.13, top + 0.012, letter)
    sup = d["supervised_joints"]
    foot = D.inch_axes(fig, 0.0, 0.0, C.WIDE, 0.45)
    lines = (
        f"Endurance records returned by tools/walk_eval.py --long at {C.ANCHOR[:7]} (walk.onnx "
        f"{d['policy']['sha256'][:7]}); no run tripped or was refused.",
        f"Peak: the highest allowance any of the {sup['count']} supervised joints reached (arms included); end of "
        f"run: the {sup['legs']} leg joints only.",
        f"Projected time to trip = {lim['overload_trip']:g} / (end-of-run allowance / run length); "
        r"$\tau_{\mathrm{stall}}$ is each actuator's standstill rating (spec/actuators.py).",
    )
    for k, line in enumerate(lines):
        D.text(foot, 0.012, 0.32 - 0.13 * k, line, ha="left", va="baseline", color="slate")
    D.report_layout(fig, STEM)
    return fig


def main() -> list[Path]:
    C.tk()
    data = compute()
    C.write_json(RAW_OUT, data)
    C.assert_all_from_anchor()
    return C.save(draw(data), STEM)


if __name__ == "__main__":
    for path in main():
        print(C.paper_rel(path))
