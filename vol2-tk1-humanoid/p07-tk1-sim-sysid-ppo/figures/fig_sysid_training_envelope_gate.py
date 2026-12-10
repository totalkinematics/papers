"""Figure 6 of Paper 07: the bench system-identification workflow and its training-envelope gate.

Nothing here is hardware. No bench log of a real actuator exists, so every fitted number comes from the repository's
own synthetic rig: `tests/test_bench.py` steps a free output of known inertia, damping and friction at 2 kHz behind a
LocalBus, `sysid.bench.run_profile` drives it with the tool's own step test at 500 Hz, and `sysid.fit.fit` fits it.
The plants the rig is given (the simulator's values, then the ripple and off-envelope plants the tests use) are read
from the test file's source, and each fit made here is checked equal to the test's own `stepped()`. The windows and
the verdict ladder are the constants of `sysid/fit.py`, checked equal to the ranges `sim.train.env.Ranges` trains on.

Panels: (a) the workflow left to right; (b) the step excitation and the OLS fit on the RS03 rig; (c) the residual-
share ladder with every rig fit; (d) the four acceptance windows per actuator class, with the verdict an actuator
outside them gets. Writes raw_materials/sysid_synthetic_rig.json with every fit.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import ast  # noqa: E402
import inspect  # noqa: E402
import re  # noqa: E402
from datetime import date  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import _diagram as D  # noqa: E402

STEM = "fig_sysid_training_envelope_gate"
HEIGHT = 4.95
RAW_JSON = C.RAW / "sysid_synthetic_rig.json"
SHOW_S = 8.0
"""Panel (b) plots, and the raw JSON keeps, the first SHOW_S seconds of the RS03 trace."""
TEST_FILE = "tests/test_bench.py"
OFF_ENVELOPE_TEST = "test_an_actuator_the_policy_never_saw_fails_a_leg_model_and_is_a_note_on_the_others"
RIPPLE_PASS_TEST = "test_a_healthy_actuator_with_ordinary_torque_ripple_passes_and_the_note_gives_it_in_newton_metres"
RIPPLE_FAIL_TEST = "test_the_fit_verdict_fails_a_log_with_torque_the_model_has_no_term_for"
DELAY_TEST = "test_fit_reads_the_loop_delay_from_the_step_log_and_notes_one_training_never_saw"


# ---------------------------------------------------------------------------------------------------------------------
# What the tests give the rig, read from their source
# ---------------------------------------------------------------------------------------------------------------------
def test_plants(source: str) -> dict:
    """The plants tests/test_bench.py steps: off-envelope scalings, the healthy and the rough ripple, the late drive."""
    tree = ast.parse(source)
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}

    def stepped_kwargs(name: str) -> list[dict]:
        calls = [n for n in ast.walk(funcs[name]) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "stepped"]
        return [{k.arg: ast.literal_eval(k.value) for k in call.keywords} for call in calls]

    off = None
    for dec in funcs[OFF_ENVELOPE_TEST].decorator_list:
        if isinstance(dec, ast.Call) and ast.unparse(dec.func) == "pytest.mark.parametrize":
            if ast.literal_eval(dec.args[0]) == ("plant", "named"):
                off = [(plant, named) for plant, named in ast.literal_eval(dec.args[1])]
    if not off:
        raise SystemExit(f"{OFF_ENVELOPE_TEST} lost its plant parametrisation")
    (healthy,) = stepped_kwargs(RIPPLE_PASS_TEST)
    (rough,) = stepped_kwargs(RIPPLE_FAIL_TEST)
    late = re.search(r"np\.full\((\d+), torque\[0\]\), torque\[:-(\d+)\]", ast.get_source_segment(source,
                                                                                              funcs[DELAY_TEST]))
    if late is None or late.group(1) != late.group(2):
        raise SystemExit(f"{DELAY_TEST} no longer delays the reported torque by a whole number of samples")
    return {"off_envelope": off, "ripple_pass": healthy["ripple"], "ripple_fail": rough["ripple"],
            "late_samples": int(late.group(1))}


# ---------------------------------------------------------------------------------------------------------------------
# The fits
# ---------------------------------------------------------------------------------------------------------------------
def compute() -> dict:
    tb = C.anchor_import("tests.test_bench")
    fit = C.anchor_import("sysid.fit")
    bench = C.anchor_import("sysid.bench")
    sim_model = C.anchor_import("sim.model")
    env = C.anchor_import("sim.train.env")
    robot = C.anchor_import("spec.robot")
    actuators = C.anchor_import("spec.actuators").ACTUATORS
    tree = C.anchor_tree()

    # The rig and the protocol, as the code states them.
    assert "bench plate X01" in bench.__doc__, "the bench plate is no longer X01"
    assert "2 kHz" in tb.Rig.__doc__ and "dt = 0.0005" in inspect.getsource(tb.Rig.sleep_until)
    rig_hz = round(1.0 / 0.0005)
    stepped_src = inspect.getsource(tb.stepped)
    assert "bench.step_profile(actuator), 16.0" in stepped_src and "Rig(\n        14," in stepped_src
    ranges = env.Ranges()
    assert fit.ARMATURE_BAND == ranges.armature and fit.FRICTION_BAND == ranges.friction_loss
    assert fit.DELAY_SUBSTEPS == ranges.delay_substeps
    assert np.allclose(ranges.gain, (1.0 - fit.DAMPING_SHARE, 1.0 + fit.DAMPING_SHARE))
    trained_ms = fit.DELAY_SUBSTEPS[1] * sim_model.TRAINING_TIMESTEP * 1000.0
    period_ms = 1000.0 / robot.CONTROL_RATE_HZ
    plants = test_plants((tree / TEST_FILE).read_text())
    classes = tuple(actuators)
    assert fit.TRAINED_GATES == frozenset({"RS03", "RS06"}), fit.TRAINED_GATES
    record_rel = sim_model.TRAINED_ON_JSON.relative_to(tree).as_posix()
    assert sim_model.TRAINED_ON_JSON.is_file(), "the shipped policy has no trained-on record"

    def run(model: str, **plant: float):
        """tests/test_bench.py stepped(), keeping the log rows."""
        actuator = actuators[model]
        rig = tb.Rig(
            14,
            actuator,
            inertia=sim_model.ARMATURE[model] * plant.get("inertia", 1.0),
            damping=sim_model.JOINT_DAMPING[model] * plant.get("damping", 1.0),
            friction=sim_model.FRICTION_LOSS[model] * plant.get("friction", 1.0),
            ripple=actuator.rated_torque * plant.get("ripple", 0.0),
        )
        rows = np.array(bench.run_profile(rig.bus, 14, actuator, bench.step_profile(actuator), 16.0, rig.now,
                                          rig.sleep_until))
        result = fit.fit(rows[:, 0], rows[:, 4], rows[:, 3])
        if result != tb.stepped(model, **plant):
            raise SystemExit(f"the replayed rig run of {model} {plant} differs from tests/test_bench.py stepped()")
        return rows, result

    def judged(model: str, result, rows=None) -> dict:
        inertia, friction, damping = fit.trained_on(model)
        failed, noted = fit.failures(result, model), fit.notes(result, model)
        out = {
            "armature": result.armature, "damping": result.damping, "friction_loss": result.friction_loss,
            "residual": result.residual, "signal": result.signal, "samples": result.samples,
            "share": result.residual / result.signal,
            "armature_ratio": result.armature / inertia, "friction_ratio": result.friction_loss / friction,
            "damping_offset": result.damping - damping,
            "unexplained": fit.unexplained(result) is not None, "untrained": fit.untrained(result, model),
            "verdict": "FAIL" if failed else ("PASS WITH NOTE" if noted else "PASS"),
        }
        if rows is not None:
            delay = fit.step_delay(rows[:, 0], rows[:, 1], rows[:, 4])
            out["delay_ms"] = None if delay is None else delay * 1000.0
            out["loop_ms"] = None if delay is None else delay * 1000.0 + period_ms
            out["delay_note"] = fit.loop_delay(delay)[1] is not None
        return out

    per_class, trace = {}, None
    for model in classes:
        inertia, friction, damping = fit.trained_on(model)
        assert (inertia, friction, damping) == (sim_model.ARMATURE[model], sim_model.FRICTION_LOSS[model],
                                                sim_model.JOINT_DAMPING[model])
        rows, result = run(model)
        entry = {
            "trained_on": {"armature": inertia, "friction_loss": friction, "damping": damping},
            "kd": robot.GAINS[model].kd,
            "damping_window": fit.DAMPING_SHARE * robot.GAINS[model].kd,
            "outside": "FAIL" if model in fit.TRAINED_GATES else "NOTE",
            "true_plant": judged(model, result, rows),
        }
        true = entry["true_plant"]
        assert true["verdict"] == "PASS" and true["share"] < 0.1, (model, true)
        assert abs(true["delay_ms"] - 1000.0 / bench.RATE_HZ) < 1e-9 and not true["delay_note"], (model, true)
        shift = plants["late_samples"]
        late = np.concatenate([np.full(shift, rows[0, 4]), rows[:-shift, 4]])
        late_delay = fit.step_delay(rows[:, 0], rows[:, 1], late)
        entry["late_drive"] = {"extra_ms": shift * 1000.0 / bench.RATE_HZ, "delay_ms": late_delay * 1000.0,
                               "loop_ms": late_delay * 1000.0 + period_ms,
                               "delay_note": fit.loop_delay(late_delay)[1] is not None}
        assert entry["late_drive"]["delay_note"], (model, entry["late_drive"])
        _, result = run(model, ripple=plants["ripple_pass"])
        entry["ripple_pass"] = judged(model, result)
        assert entry["ripple_pass"]["verdict"] != "FAIL" and entry["ripple_pass"]["share"] < fit.RESIDUAL_NOTE
        assert (entry["ripple_pass"]["share"] > fit.RESIDUAL_SHARE) == (model == "RS03"), (model, entry)
        _, result = run(model, ripple=plants["ripple_fail"])
        entry["ripple_fail"] = judged(model, result)
        assert entry["ripple_fail"]["verdict"] == "FAIL" and entry["ripple_fail"]["unexplained"]
        entry["off_envelope"] = []
        for plant, named in plants["off_envelope"]:
            _, result = run(model, **plant)
            got = judged(model, result)
            assert not got["unexplained"] and any(p.startswith(named) for p in got["untrained"]), (model, plant)
            assert got["verdict"] == ("FAIL" if model in fit.TRAINED_GATES else "PASS WITH NOTE"), (model, plant)
            entry["off_envelope"].append({"plant": plant, "named": named, **got})
        per_class[model] = entry
        if model == "RS03":
            trace = trace_of(fit, rows, result_true := run(model)[1])
            assert abs(trace["residual"] - result_true.residual) < 1e-12

    C.assert_all_from_anchor()
    data = {
        "provenance": {
            "evidence_class": "simulation (the repository's synthetic actuator rig); no bench log of a real "
                              "actuator exists",
            "anchor": C.ANCHOR,
            "rig": f"{TEST_FILE}::Rig, free output stepped at {rig_hz} Hz behind a LocalBus",
            "protocol": "sysid/bench.py run_profile(step_profile) for 16 s at 500 Hz, then sysid/fit.py fit()",
            "plants": f"the simulator's ARMATURE, JOINT_DAMPING and FRICTION_LOSS, scaled as {TEST_FILE} does",
            "trained_on": record_rel,
        },
        "rig_hz": rig_hz,
        "bench_hz": bench.RATE_HZ,
        "step_levels": list(bench.STEP_LEVELS),
        "smooth": fit.SMOOTH,
        "residual_share": fit.RESIDUAL_SHARE,
        "residual_note": fit.RESIDUAL_NOTE,
        "armature_band": list(fit.ARMATURE_BAND),
        "friction_band": list(fit.FRICTION_BAND),
        "damping_share": fit.DAMPING_SHARE,
        "delay_trained_ms": trained_ms,
        "control_period_ms": period_ms,
        "trained_gates": sorted(fit.TRAINED_GATES),
        "dated_name": fit.dated(date(2000, 1, 1)).name.replace("2000-01-01", "<date>"),
        "models_name": sim_model.ACTUATOR_MODELS_JSON.name,
        "plants": plants,
        "classes": list(classes),
        "per_class": per_class,
        "trace_RS03": trace,
    }
    return data


def trace_of(fit, rows: np.ndarray, result) -> dict:
    """The RS03 rig log as fit() sees it: smoothed torque and speed, and the fitted model on the samples it used."""
    time, torque, velocity = rows[:, 0], rows[:, 4], rows[:, 3]
    keep = np.append(np.diff(time) > 1.0e-4, True)
    time, torque, velocity = time[keep], torque[keep], velocity[keep]
    dt = np.maximum(np.gradient(time), 1.0e-6)
    window = np.ones(fit.SMOOTH) / fit.SMOOTH
    smooth = np.convolve(velocity, window, mode="same")
    observed = np.convolve(torque, window, mode="same")
    acceleration = np.gradient(smooth) / dt
    moving = np.abs(smooth) > 0.05
    moving[:8] = moving[-8:] = False
    model = result.armature * acceleration + result.damping * smooth + result.friction_loss * np.sign(smooth)
    residual = float(np.sqrt(np.mean((model[moving] - observed[moving]) ** 2)))
    command = rows[keep, 1]
    return {"time": time.tolist(), "command": command.tolist(), "torque": observed.tolist(),
            "speed": smooth.tolist(), "model": np.where(moving, model, np.nan).tolist(), "residual": residual,
            "share": result.residual / result.signal}


# ---------------------------------------------------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------------------------------------------------
def data_axes(fig, left: float, bottom: float, width: float, height: float):
    fw, fh = fig.get_size_inches()
    ax = fig.add_axes((left / fw, bottom / fh, width / fw, height / fh))
    ax.set_in_layout(False)
    return ax


def draw(d: dict):
    import matplotlib.ticker as mticker
    from matplotlib.patches import Rectangle

    tk = C.tk()
    P = C.palette()
    subject, neutral, alert = C.tones("subject"), C.tones("neutral"), C.tones("alert")
    fig = D.figure(C.TEXT, HEIGHT)
    classes = d["classes"]
    pc = d["per_class"]

    # (a) the workflow, left to right ---------------------------------------------------------------------------
    ax = D.inch_axes(fig, 0.0, 3.97, C.TEXT, 0.80)
    w, gap = 0.64, 0.11
    x0 = (C.TEXT - (6 * w + 5 * gap)) / 2.0
    y0, h = 0.40, 0.26
    stages = [
        ("excite", ("X01, " + f"{d['bench_hz']:.0f} Hz", "capped torque"), neutral[0], "slatedeep", D.SOLID),
        ("OLS fit", (f"boxcar {d['smooth']}", r"$J,\ b,\ \tau_c$"), neutral[0], "slatedeep", D.SOLID),
        ("r/s ladder", (f"\u2264 {d['residual_share']:.2f} pass", f"\u2264 {d['residual_note']:.2f} note"),
         neutral[0], "slatedeep", D.SOLID),
        ("envelope", (r"$J,\ \tau_c,\ b$" + " and", "loop delay"), subject[0], "cobalt", D.SOLID),
        ("dated JSON", ("never read", "by the sim"), neutral[0], "slatedeep", D.SOLID),
        ("simulator", ("after copy", "and retrain"), C.tones("ghost")[0], "slatedeep", D.DASHED),
    ]
    for i, (label, sub, fill, edge, ls) in enumerate(stages):
        left = x0 + i * (w + gap)
        D.box(ax, left, y0, w, h, label, fill=fill, edge=edge, ls=ls)
        for k, line in enumerate(sub):  # each line on its own baseline, so mathtext lines sit level with plain ones
            D.text(ax, left + w / 2.0, y0 - 0.14 - 0.13 * k, line, va="baseline", color="slatedeep")
        if i:
            D.arrow(ax, [(left - gap, y0 + h / 2.0), (left, y0 + h / 2.0)], ls=D.DOTTED if i == 5 else D.SOLID)
    D.text(ax, 0.15, 0.90, "code: sysid/bench.py, sysid/fit.py; dotted arrow: a manual step", ha="left",
           color="slate")

    # (b) the step excitation and the fit on the RS03 rig -------------------------------------------------------
    tr = d["trace_RS03"]
    t = np.asarray(tr["time"])
    show = t <= SHOW_S
    axt = data_axes(fig, 0.56, 3.11, 1.94, 0.64)  # 0.56 in on the left holds the two-line y labels
    axv = data_axes(fig, 0.56, 2.43, 1.94, 0.60)
    axt.plot(t[show], np.asarray(tr["torque"])[show], color=P["cobalt"], lw=1.2, ls="-")
    axt.plot(t[show], np.asarray(tr["model"], dtype=float)[show], color=P["green"], lw=1.2,
             ls=tk.linestyle_for("green"))
    axt.set_ylabel("torque\n(N\u00b7m)", linespacing=1.0)  # two lines: the two stacked labels would otherwise touch
    axt.set_ylim(-10.0, 12.0)  # the band above +6 N·m holds the line that names the two traces
    axt.set_yticks([-6, 0, 6])
    axt.tick_params(labelbottom=False)
    # the two traces coincide wherever the fit is good, so a leader could not tell them apart: one line of words
    # names them by line style in place of a legend
    C.note(axt, "solid: reported; dotted: OLS model", 0.01, 0.99, color=P["ink"])
    axv.plot(t[show], np.asarray(tr["speed"])[show], color=P["cobalt"], lw=1.2, ls="-")
    axv.set_ylabel("speed\n(rad/s)", linespacing=1.0)
    axv.set_xlabel("time (s)")
    vmax = float(np.nanmax(np.abs(np.asarray(tr["speed"])[show])))
    axv.set_ylim(-1.15 * vmax, 1.15 * vmax)
    for a in (axt, axv):
        a.set_xlim(0.0, 8.0)
        a.set_xticks([0, 2, 4, 6, 8])
        a.axhline(0.0, color=P["hair"], lw=0.5, zorder=0)
    levels = ", ".join(f"{s:g}" for s in d["step_levels"])
    C.note(axv, f"r/s = {tr['share']:.3f}", 0.01, 0.97, color=P["slatedeep"])
    C.note(axt, f"steps {levels} \u00d7 rated", 0.99, 0.03, ha="right", va="bottom")

    # (c) the residual-share ladder ------------------------------------------------------------------------------
    axl = data_axes(fig, 3.08, 2.43, 1.44, 1.32)
    top = max(0.9, 1.1 * max(pc[m]["ripple_fail"]["share"] for m in classes))
    for lo, hi, fill in ((0.0, d["residual_share"], subject[0]), (d["residual_share"], d["residual_note"], neutral[0]),
                         (d["residual_note"], top, alert[0])):
        axl.axhspan(lo, hi, facecolor=fill, edgecolor="none", zorder=0)
    axl.axhline(d["residual_share"], color=P["slatedeep"], lw=0.6, ls=(0, (4.0, 2.0)), zorder=1)
    axl.axhline(d["residual_note"], color=P["vermilion"], lw=0.8, ls=(0, (4.0, 2.0)), zorder=1)
    offsets = np.linspace(-0.24, 0.24, len(classes))
    for x, key in enumerate(("true_plant", "ripple_pass", "ripple_fail")):
        ys = [pc[m][key]["share"] for m in classes]
        axl.plot(x + offsets, ys, ls="none", marker="o", ms=3.6, mfc=P["paper"], mec=P["cobalt"], mew=0.8,
                 zorder=3, clip_on=False)
    k = classes.index("RS03")
    axl.annotate("RS03", xy=(1 + offsets[k], pc["RS03"]["ripple_pass"]["share"]), xytext=(0, 5),
                 textcoords="offset points", ha="center", va="bottom", fontsize=7, color=P["ink"])
    axl.set_xlim(-0.55, 2.55)
    axl.set_ylim(0.0, top)
    axl.set_xticks([0, 1, 2])
    pct = lambda r: f"{100 * r:g} %"  # noqa: E731
    axl.set_xticklabels(["true\nplant", "ripple\n" + pct(d["plants"]["ripple_pass"]),
                         "ripple\n" + pct(d["plants"]["ripple_fail"])], linespacing=1.1)
    axl.yaxis.set_major_locator(mticker.MultipleLocator(0.2))
    axl.set_ylabel("residual / signal (RMS)")
    axl.grid(False)
    for y, label, color in ((d["residual_share"] / 2.0 + 0.04, "PASS", "cobalt"),
                            ((d["residual_share"] + d["residual_note"]) / 2.0, "NOTE", "slatedeep"),
                            (d["residual_note"] + 0.06, "FAIL", "ink")):
        axl.text(-0.48, y, label, ha="left", va="center", fontsize=7, color=P[color])

    # (d) the four acceptance windows -----------------------------------------------------------------------------
    rows_y = {m: len(classes) - 1 - i for i, m in enumerate(classes)}
    bottom, height = 0.42, 1.03
    cols = {"J": (0.46, 0.78), "tau": (1.36, 0.78), "b": (2.26, 1.00), "delay": (3.38, 0.68)}
    axes = {key: data_axes(fig, left, bottom, width, height) for key, (left, width) in cols.items()}
    band_h = 0.56

    def band(a, lo, hi, y, fill=subject[0], edge=P["cobalt"]):
        a.add_patch(Rectangle((lo, y - band_h / 2.0), hi - lo, band_h, facecolor=fill, edgecolor="none", zorder=1))
        for x in (lo, hi):
            a.plot([x, x], [y - band_h / 2.0, y + band_h / 2.0], color=edge, lw=0.6, ls="-", zorder=2,
                   solid_capstyle="butt")

    def mark(a, x, y, kind):
        style = dict(mfc=P["paper"], mew=0.8, ls="none", zorder=4, clip_on=False)
        if kind == "true":
            a.plot([x], [y], marker="o", ms=3.6, mec=P["cobalt"], **style)
        else:
            a.plot([x], [y], marker="D", ms=3.2, mec=P["slatedeep"], **style)

    for m in classes:
        y = rows_y[m]
        e = pc[m]
        for a in axes.values():
            a.axhline(y, color=P["grid"], lw=0.5, zorder=0)
        band(axes["J"], *d["armature_band"], y)
        band(axes["tau"], *d["friction_band"], y)
        half = e["damping_window"]
        band(axes["b"], -half, half, y)
        floor = -e["trained_on"]["damping"]
        axes["b"].add_patch(Rectangle((-0.5, y - band_h / 2.0), floor + 0.5, band_h, facecolor=P["paper"],
                                      edgecolor=P["slate"], lw=0.0, hatch="//////", zorder=1.5))
        band(axes["delay"], 0.0, d["delay_trained_ms"], y)
        tp = e["true_plant"]
        mark(axes["J"], tp["armature_ratio"], y, "true")
        mark(axes["tau"], tp["friction_ratio"], y, "true")
        mark(axes["b"], tp["damping_offset"], y, "true")
        mark(axes["delay"], tp["loop_ms"], y, "true")
        for off in e["off_envelope"]:
            if off["named"] == "inertia":
                mark(axes["J"], off["armature_ratio"], y, "off")
            elif off["named"] == "friction":
                mark(axes["tau"], off["friction_ratio"], y, "off")
        mark(axes["delay"], e["late_drive"]["loop_ms"], y, "off")
    for key, a in axes.items():
        a.set_ylim(-0.5, len(classes) - 0.5)
        a.set_yticks([])
        a.spines["left"].set_visible(False)
        a.grid(False)
    axes["J"].set_xscale("log")
    axes["J"].set_xlim(0.35, 4.0)
    axes["tau"].set_xscale("log")
    axes["tau"].set_xlim(0.3, 5.0)
    for key, ticks in (("J", [d["armature_band"][0], 1.0, d["armature_band"][1]]),
                       ("tau", [d["friction_band"][0], 1.0, d["friction_band"][1], 4.0])):
        axes[key].xaxis.set_major_locator(mticker.FixedLocator(ticks))
        axes[key].xaxis.set_major_formatter(mticker.FixedFormatter([f"{v:g}" for v in ticks]))
        axes[key].xaxis.set_minor_locator(mticker.NullLocator())
    axes["b"].set_xlim(-0.5, 0.5)
    axes["b"].set_xticks([-0.4, 0.0, 0.4])
    axes["b"].xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _p: f"{v:g}".replace("-", "\u2212")))
    axes["delay"].set_xlim(0.0, 16.0)
    axes["delay"].set_xticks([0, d["control_period_ms"], d["delay_trained_ms"], 16])
    axes["delay"].xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _p: f"{v:g}"))
    axes["J"].set_xlabel(r"$J\,/\,J_{\mathrm{tr}}$")
    axes["tau"].set_xlabel(r"$\tau_c\,/\,\tau_{c,\mathrm{tr}}$")
    axes["b"].set_xlabel(r"$b - b_{\mathrm{tr}}$ (N" + "\u00b7m\u00b7s/rad)")
    axes["delay"].set_xlabel("loop delay (ms)")
    lab = D.inch_axes(fig, 0.0, bottom, C.TEXT, height)
    to_in = lambda y: (y + 0.5) / len(classes) * height  # noqa: E731
    for m in classes:
        yi = to_in(rows_y[m])
        D.text(lab, 0.40, yi, m, ha="right")
        bad = pc[m]["outside"] == "FAIL"
        D.chip(lab, 4.33, yi, pc[m]["outside"], fill=alert[0] if bad else neutral[1],
               edge="vermilion" if bad else "slatedeep", w=0.36, h=0.15)
    D.text(lab, 4.33, height + 0.06, "if outside", va="bottom", color="slatedeep")
    D.text(lab, 3.67, height + 0.06, f"> {d['delay_trained_ms']:.0f} ms: NOTE", va="bottom", color="slatedeep")
    # tags: provenance and the marker key
    key_ax = D.inch_axes(fig, 0.0, 1.62, C.TEXT, 0.32)
    D.text(key_ax, 0.15, 0.24, "simulation rig fits (no bench fit yet); windows: sysid/fit.py = sim/train/env.py Ranges",
           ha="left", color="slate")
    key_ax.plot([0.20], [0.08], marker="o", ms=3.6, mfc=P["paper"], mec=P["cobalt"], mew=0.8, ls="none",
                clip_on=False)
    D.text(key_ax, 0.27, 0.08, "simulator's plant", ha="left", color="slatedeep")
    key_ax.plot([1.20], [0.08], marker="D", ms=3.2, mfc=P["paper"], mec=P["slatedeep"], mew=0.8, ls="none",
                clip_on=False)
    D.text(key_ax, 1.27, 0.08, "test's off-envelope plant", ha="left", color="slatedeep")
    key_ax.add_patch(Rectangle((2.50, 0.035), 0.16, 0.09, facecolor=P["paper"], edgecolor=P["slate"], lw=0.0,
                               hatch="//////", clip_on=False))
    D.text(key_ax, 2.71, 0.08, "b < 0 (FAIL)   tr: walk.trained_on.json", ha="left", color="slatedeep")

    # tags for (b) and (c), panel letters
    tag = D.inch_axes(fig, 0.0, 3.81, C.TEXT, 0.16)
    D.text(tag, 0.15, 0.08, f"simulation: {TEST_FILE} rig, RS03", ha="left", color="slate")
    D.text(tag, 2.92, 0.08, "simulation: rig, 5 classes", ha="left", color="slate")
    for left_in, top_in, letter in ((0.012, 4.798, "a"), (0.012, 3.83, "b"), (2.78, 3.83, "c"), (0.012, 1.80, "d")):
        D.panel_letter(fig, left_in, top_in, letter)
    D.report_layout(fig, STEM)
    return fig


def main() -> list[Path]:
    C.tk()
    data = compute()
    C.write_json(RAW_JSON, _stored(data))
    return C.save(draw(data), STEM)


def _stored(data: dict) -> dict:
    """What the raw JSON keeps: everything, with the RS03 trace cut to the window panel (b) plots."""
    trace = data["trace_RS03"]
    n = sum(1 for t in trace["time"] if t <= SHOW_S)
    assert all(t > SHOW_S for t in trace["time"][n:])  # time is increasing, so the window is a prefix
    cut = {k: (v[:n] if isinstance(v, list) and len(v) == len(trace["time"]) else v) for k, v in trace.items()}
    cut["window_s"] = [0.0, SHOW_S]
    cut["note"] = ("the first SHOW_S seconds of the 16 s run, as plotted; residual and share are over the whole "
                   "run")
    return {**data, "trace_RS03": cut}


if __name__ == "__main__":
    for path in main():
        print(C.paper_rel(path))
