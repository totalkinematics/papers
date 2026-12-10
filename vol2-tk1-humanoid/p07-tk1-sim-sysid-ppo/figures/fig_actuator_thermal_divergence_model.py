"""Figure: the simulated drive, its thermal and overload supervision, and the divergence latch
(fig_actuator_thermal_divergence_model).

Three lanes, each a schematic of anchor code beside a small inset computed by running that code:
(a) SimActuator.output_torque: the guards, the PD law and the two nested clamps. The inset drives one RS03 SimActuator
    through CAN frames until they stop at 0.2 s; its watchdog drops it to reset 0.1 s after the last frame.
(b) the winding model in SimActuator.heat and the supervisor's overload allowance. The inset gives the time to each
    trip under a constant torque, from the code's closed forms, with markers from stepping heat() and _track_overload.
(c) the divergence latch in sim.world.SimRobot and what reads it. The inset holds tk1 standing under PD and raises one
    MuJoCo warning count: the drives go unpowered, physics freezes and the clock still advances.
Every claim the schematic makes is asserted against the anchor source in source_checks(). Simulation and analytic
model only: no hardware exists, and nothing here is a measurement.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import ast  # noqa: E402
import inspect  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import textwrap  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import _diagram as D  # noqa: E402

STEM = "fig_actuator_thermal_divergence_model"
HEIGHT = 4.40
RAW_OUT = C.RAW / "actuator_divergence_traces.json"
RATIOS = (1.2, 1.4)
"""Constant-torque ratios r = |tau| / tau_stall at which heat() and _track_overload are stepped for the markers (above
r = 1.5 the three trip times sit within one marker width of each other on the inset's log axis)."""
WARN_TICK = 75
"""Control tick (4 ms each) at which the latch inset raises one MuJoCo warning count (t = 0.30 s)."""
LATCH_SECONDS = 0.6


def _src(rel: str) -> str:
    return C.anchor_bytes(rel).decode("utf-8")


def _lines(obj) -> list[int]:
    body, start = inspect.getsourcelines(obj)
    return [start, start + len(body) - 1]


def _block(source: str, header: str, length: int = 900) -> str:
    """The text of the definition that starts with `header` (up to `length` characters, cut at the next def)."""
    start = source.index(header)
    rest = source[start + len(header):start + len(header) + length]
    cut = re.search(r"\n    def |\ndef |\nclass ", rest)
    return header + (rest[:cut.start()] if cut else rest)


# ---------------------------------------------------------------------------------------------------------------------
# What the schematic says, checked against the anchor source
# ---------------------------------------------------------------------------------------------------------------------
def source_checks() -> dict:
    import mujoco

    simact = C.anchor_import("sim.actuator")
    safety = C.anchor_import("lowlevel.safety")
    world = C.anchor_import("sim.world")
    rs = C.anchor_import("lowlevel.robstride")
    acts = C.anchor_import("spec.actuators")
    srobot = C.anchor_import("spec.robot")

    # (a) output_torque: watchdog, the 11-input finite gate, the PD law, the two clamps, RESET on a non-finite value
    out = textwrap.dedent(inspect.getsource(simact.SimActuator.output_torque))
    for needle in (
        "now - self.last_frame_time > self.can_timeout",
        "if not self.powered:",
        "wanted = c.kp * (c.position - pos) + c.kd * (c.velocity - self.velocity) + c.torque",
        "limit = min(peak, max(0.0, torque_limit))",
        "scaled = self.strength * min(max(wanted, -limit), limit)",
        "self.applied_torque = min(max(scaled, -peak), peak)",
    ):
        assert needle in out, needle
    finite_sets = [n for n in ast.walk(ast.parse(out)) if isinstance(n, ast.Tuple) and len(n.elts) == 11]
    assert len(finite_sets) == 1, "the finite gate is one 11-element tuple"
    assert out.count("self.mode = rs.Mode.RESET") >= 5
    assert "not math.isfinite(wanted)" in out and "not math.isfinite(scaled)" in out
    # register 0x700B: the drive model reads it, no host code anywhere writes it
    tree = C.anchor_tree()
    mentions = sorted(
        p.relative_to(tree).as_posix()
        for p in tree.rglob("*.py")
        if "tests" not in p.relative_to(tree).parts and "LIMIT_TORQUE" in p.read_text(encoding="utf-8")
    )
    assert mentions == ["lowlevel/robstride.py", "sim/actuator.py"], mentions
    assert int(rs.Param.LIMIT_TORQUE) == 0x700B and int(rs.Param.CAN_TIMEOUT) == 0x7028
    # strength: 1.0 by default; set only by walk_eval's one 0.85 stress
    setters = sorted(
        p.relative_to(tree).as_posix()
        for p in tree.rglob("*.py")
        if "tests" not in p.relative_to(tree).parts and re.search(r"\.strength\s*=", p.read_text(encoding="utf-8"))
    )
    assert setters == ["tools/walk_eval.py"], setters
    walk_eval = _src("tools/walk_eval.py")
    stresses = re.findall(r"strength=([0-9.]+)\)", walk_eval)
    assert stresses == ["0.85"], stresses
    assert simact.SimActuator(1, acts.ACTUATORS["RS03"]).strength == 1.0
    # the evaluation model's motors take the drive's torque, clipped only at the peak
    xml = C.anchor_bytes("assets/tk1.xml").decode("utf-8")
    assert '<motor name="left_knee" joint="left_knee" ctrlrange="-60 60" />' in xml

    # (b) heat(): 25 C ambient, 85 C rise at stall, 120 s lag, the class fault; the supervisor's limits and integrator
    heat = textwrap.dedent(inspect.getsource(simact.SimActuator.heat))
    for needle in (
        "ratio = (self.applied_torque / self.actuator.stall_torque) ** 2",
        "target = AMBIENT_C + 85.0 * ratio",
        "next_temp = self.temperature + (target - self.temperature) * dt / 120.0",
        "if self.temperature > self.actuator.over_temperature:",
        'self.faults.add("overtemperature")',
    ):
        assert needle in heat, needle
    assert simact.AMBIENT_C == 25.0
    limits = safety.Limits()
    assert (limits.actuator_watchdog, limits.temperature_trip, limits.overload_walk, limits.overload_trip,
            limits.cooling_time) == (0.100, 110.0, 0.5, 0.8, 600.0)
    check = inspect.getsource(safety.Supervisor)
    assert "if state.temperature > limits.temperature_trip:" in check
    assert "self.overload[joint.name] > limits.overload_trip:" in check
    assert "overload allowance used up" in check
    track = textwrap.dedent(inspect.getsource(safety.Supervisor._track_overload))
    assert "dt = max(0.0, min(delta, 0.1))" in track
    assert "self.overload[joint.name] += dt / allowed" in track
    assert "margin * dt / self.limits.cooling_time" in track
    rest = textwrap.dedent(inspect.getsource(safety.Supervisor.walk_rest))
    assert "over = used - limits.overload_walk" in rest
    assert "supervisor.walk_rest(" in _src("lowlevel/control.py")
    over = {m: acts.ACTUATORS[m].over_temperature for m in ("RS03", "RS06", "RS02", "RS00", "EL05")}
    assert sorted(set(over.values())) == [135.0, 145.0], over

    # (c) the latch: six warning counters, non-finite state, a clock that goes back; frozen physics, monotonic clock,
    # unpowered drives, drained replies; and the five readers of `diverged`
    names = [mujoco.mjtWarning(w).name.removeprefix("mjWARN_") for w in world._DIVERGENCE_WARNINGS]
    assert names == ["BADQPOS", "BADQVEL", "BADQACC", "BADCTRL", "CONTACTFULL", "CNSTRFULL"], names
    state = textwrap.dedent(inspect.getsource(world.SimRobot._state_diverged))
    assert "not math.isfinite(current) or current < self._last_finite_time" in state
    assert "np.isfinite(self.data.qpos).all() and np.isfinite(self.data.qvel).all()" in state
    latch = textwrap.dedent(inspect.getsource(world.SimRobot._latch_diverged))
    assert "node.powered = False" in latch and "bus.receive()" in latch
    step = textwrap.dedent(inspect.getsource(world.SimRobot.step))
    early = re.search(r"if self\._diverged:\s*\n\s*return\n", step)
    assert early is not None and early.start() < step.index("mujoco.mj_step(")
    sleep = textwrap.dedent(inspect.getsource(world.SimRobot.sleep_until))
    assert "self.data.time = until" in sleep and "node.powered = False" in sleep
    reset = textwrap.dedent(inspect.getsource(world.SimRobot.reset))
    assert "self._diverged = False" in reset
    saferobot = textwrap.dedent(inspect.getsource(safety.SafeRobot.check_diverged))
    assert "self.supervisor.trip(SIMULATION_DIVERGED, force_reason=True)" in saferobot
    assert "self.mode, self.reason = Mode.DAMPING, reason" in inspect.getsource(safety.Supervisor.trip)
    control = _block(_src("lowlevel/control.py"), "    def check_diverged(self)")
    assert "self.behaviour = Behaviour.IDLE" in control
    daemon = _src("lowlevel/daemon.py")
    assert daemon.count('return {"ok": False, "reason": diverged}') >= 3
    assert '"simulation_diverged":' in daemon
    assert walk_eval.count('return "simulation diverged"') >= 3
    episode = _block(_src("kinebench/episode.py"), "    def call(self, method: str, **params: Any)", 2400)
    assert 'getattr(self._daemon.hardware, "diverged", False)' in episode and "raise Cancelled" in episode
    env = _src("sim/train/env.py")
    assert "reward = np.where(diverged, 0.0, reward)" in env
    assert "timed_out = (self.steps >= EPISODE_STEPS) | diverged" in env
    assert "(states[:, -1, 0] < before_time + DT - 0.5 * TRAINING_TIMESTEP)" in env
    # WalkEnv steps MuJoCo's rollout itself and keeps its own mask: it takes only body data from sim.world
    assert re.findall(r"from sim\.world import (.+)", env) == ["default_bodies"] and "SimRobot" not in env

    assert srobot.CONTROL_RATE_HZ == 250
    return {
        "sim/actuator.py": {"output_torque": _lines(simact.SimActuator.output_torque),
                            "heat": _lines(simact.SimActuator.heat)},
        "lowlevel/safety.py": {"allowed_seconds": _lines(safety.allowed_seconds),
                               "Supervisor._track_overload": _lines(safety.Supervisor._track_overload),
                               "Supervisor.walk_rest": _lines(safety.Supervisor.walk_rest),
                               "SafeRobot.check_diverged": _lines(safety.SafeRobot.check_diverged)},
        "sim/world.py": {"SimRobot._latch_diverged": _lines(world.SimRobot._latch_diverged),
                         "SimRobot.step": _lines(world.SimRobot.step),
                         "SimRobot.sleep_until": _lines(world.SimRobot.sleep_until)},
        "warnings": names,
        "over_temperature_C": over,
        "limits": {"actuator_watchdog_s": limits.actuator_watchdog, "temperature_trip_C": limits.temperature_trip,
                   "overload_walk": limits.overload_walk, "overload_trip": limits.overload_trip,
                   "cooling_time_s": limits.cooling_time},
        "ambient_C": simact.AMBIENT_C,
        "finite_inputs": len(finite_sets[0].elts),
        "stress_strength": float(stresses[0]),
        "winding_rise_C": 85.0,
        "winding_lag_s": 120.0,
    }


def _eval_timestep() -> float:
    import xml.etree.ElementTree as ET

    option = ET.fromstring(C.anchor_bytes("assets/tk1.xml")).find("option")
    return float(option.get("timestep"))


# ---------------------------------------------------------------------------------------------------------------------
# (a) one RS03 drive, frames then silence
# ---------------------------------------------------------------------------------------------------------------------
def watchdog_trace() -> dict:
    simact = C.anchor_import("sim.actuator")
    rs = C.anchor_import("lowlevel.robstride")
    safety = C.anchor_import("lowlevel.safety")
    acts = C.anchor_import("spec.actuators")
    srobot = C.anchor_import("spec.robot")

    act = acts.ACTUATORS["RS03"]
    knee = next(j for j in srobot.LEGS.joints if j.name == "left_knee")
    assert knee.actuator.model == "RS03"
    host, motor = srobot.HOST_CAN_ID, knee.can_id
    dt = _eval_timestep()
    period = 1.0 / srobot.CONTROL_RATE_HZ
    per_tick = round(period / dt)
    assert abs(per_tick * dt - period) < 1e-12
    node = simact.SimActuator(motor, act, host_id=host)
    node.handle(rs.write_param(host, motor, rs.Param.CAN_TIMEOUT, rs.can_timeout_ticks(safety.LIMITS.actuator_watchdog)))
    node.handle(rs.enable(host, motor))
    assert node.mode == rs.Mode.RUN and abs(node.can_timeout - safety.LIMITS.actuator_watchdog) < 1e-12
    switch_tick, last_tick = round(0.1 / period), round(0.2 / period)
    targets = (0.5, 1.5)  # rad: kp 60 asks 30 N·m, then 90 N·m, which the drive clips at its 60 N·m peak
    t, frames = 0.0, 0
    rows = []
    for i in range(round(0.4 / dt) + 1):
        tick, phase = divmod(i, per_tick)
        if phase == 0 and tick <= last_tick:  # the host's frame lands between physics steps, as on the LocalBus
            target = targets[0] if tick < switch_tick else targets[1]
            node.handle(rs.control(motor, rs.Command(target, 0.0, knee.kp, knee.kd, 0.0), act.can))
            frames += 1
        applied = node.output_torque(t)
        node.heat(dt)
        c = node.command
        asked = c.kp * (c.position - (node.position - node.zero_offset)) + c.kd * (c.velocity - node.velocity) + c.torque
        rows.append((t, applied, asked, node.mode == rs.Mode.RUN, node.last_frame_time))
        t += dt  # the clock MuJoCo keeps: data.time += timestep
    stamp = rows[-1][4]
    reset_at = next(r[0] for r in rows if not r[3])
    assert abs(reset_at - stamp - safety.LIMITS.actuator_watchdog) <= dt + 1e-9
    assert max(r[1] for r in rows) == act.peak_torque
    return {
        "joint": knee.name, "model": act.model, "kp": knee.kp, "kd": knee.kd, "peak_Nm": act.peak_torque,
        "dt_s": dt, "period_s": period, "frames": frames, "last_frame_stamp_s": stamp, "reset_s": reset_at,
        "watchdog_s": safety.LIMITS.actuator_watchdog,
        "t_s": [r[0] for r in rows], "applied_Nm": [r[1] for r in rows], "asked_Nm": [r[2] for r in rows],
        "run": [bool(r[3]) for r in rows],
    }


# ---------------------------------------------------------------------------------------------------------------------
# (b) time to each trip under constant torque
# ---------------------------------------------------------------------------------------------------------------------
def trip_times() -> dict:
    import numpy as np

    simact = C.anchor_import("sim.actuator")
    rs = C.anchor_import("lowlevel.robstride")
    safety = C.anchor_import("lowlevel.safety")
    acts = C.anchor_import("spec.actuators")
    srobot = C.anchor_import("spec.robot")
    robot = C.anchor_import("lowlevel.robot")

    act = acts.ACTUATORS["RS03"]
    knee = next(j for j in srobot.LEGS.joints if j.name == "left_knee")
    stall, ambient = act.stall_torque, simact.AMBIENT_C
    trip, fault = safety.LIMITS.temperature_trip, act.over_temperature
    rise, lag = 85.0, 120.0  # asserted in source_checks
    dt = _eval_timestep()
    period = 1.0 / srobot.CONTROL_RATE_HZ

    def to_temperature(level: float, r: np.ndarray) -> np.ndarray:
        target = ambient + rise * r * r
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(target > level, lag * np.log((target - ambient) / (target - level)), np.inf)

    r = np.unique(np.concatenate([np.linspace(1.0, 3.0, 801)[1:], 1.0 + np.geomspace(1e-4, 0.05, 60),
                                  math.sqrt((fault - ambient) / rise) + np.geomspace(1e-5, 0.05, 60)]))
    r = r[(r > 1.0) & (r <= 3.0)]
    curves = {
        "r": r,
        "temperature_trip": to_temperature(trip, r),
        "drive_fault": to_temperature(fault, r),
        "overload_trip": np.array([safety.LIMITS.overload_trip * safety.allowed_seconds(act, x * stall) for x in r]),
    }

    markers = []
    for ratio in RATIOS:
        node = simact.SimActuator(knee.can_id, act, host_id=srobot.HOST_CAN_ID)
        node.handle(rs.enable(srobot.HOST_CAN_ID, knee.can_id))
        node.handle(rs.control(knee.can_id, rs.Command(0.0, 0.0, 0.0, 0.0, ratio * stall), act.can))
        assert node.mode == rs.Mode.RUN and node.can_timeout == 0.0  # watchdog off: the torque is held
        t_trip = t_fault = None
        i = 0
        while t_fault is None:
            node.output_torque(i * dt)
            node.heat(dt)
            i += 1
            if t_trip is None and node.temperature > trip:
                t_trip = i * dt
            if "overtemperature" in node.faults:
                t_fault = i * dt
                assert node.mode == rs.Mode.RESET and node.output_torque(i * dt) == 0.0
        held = node.command.torque
        sup = safety.Supervisor(joints=(knee,))
        k = 0
        while True:
            now = k * period
            sup._track_overload(now, {knee.name: robot.JointState(0.0, 0.0, held, ambient, True, (), now)})
            if sup.overload[knee.name] > safety.LIMITS.overload_trip:
                break
            k += 1
        t_over = k * period
        exact = {
            "temperature_trip": float(to_temperature(trip, np.array([held / stall]))[0]),
            "drive_fault": float(to_temperature(fault, np.array([held / stall]))[0]),
            "overload_trip": safety.LIMITS.overload_trip * safety.allowed_seconds(act, held),
        }
        for key, got in (("temperature_trip", t_trip), ("drive_fault", t_fault), ("overload_trip", t_over)):
            # within one step, plus the Euler step's own lag on the exponential: (1 - dt/120)^k against e^(-t/120)
            step = period if key == "overload_trip" else dt
            assert abs(got - exact[key]) <= step + 2e-5 * exact[key], (ratio, key, got, exact[key])
        markers.append({"r": ratio, "held_Nm": held, "temperature_trip_s": t_trip, "drive_fault_s": t_fault,
                        "overload_trip_s": t_over})
    return {"model": act.model, "stall_Nm": stall, "trip_C": trip, "fault_C": fault, "curves": curves,
            "markers": markers}


# ---------------------------------------------------------------------------------------------------------------------
# (c) tk1 standing under PD, then one MuJoCo warning count
# ---------------------------------------------------------------------------------------------------------------------
def latch_trace() -> dict:
    import mujoco
    import numpy as np

    world = C.anchor_import("sim.world")
    rs = C.anchor_import("lowlevel.robstride")
    safety = C.anchor_import("lowlevel.safety")
    srobot = C.anchor_import("spec.robot")

    sim = world.SimRobot()
    try:
        host = srobot.HOST_CAN_ID
        joints = srobot.LEGS.joints
        ticks = rs.can_timeout_ticks(safety.LIMITS.actuator_watchdog)
        for j in joints:
            sim.buses[j.can_bus].send(rs.write_param(host, j.can_id, rs.Param.CAN_TIMEOUT, ticks))
            sim.buses[j.can_bus].send(rs.enable(host, j.can_id))
        for bus in sim.buses.values():
            bus.receive()
        period = 1.0 / srobot.CONTROL_RATE_HZ
        knee = next(j for j in joints if j.name == "left_knee")
        warning = int(mujoco.mjtWarning.mjWARN_BADQACC)
        rows = [(sim.now(), False, knee.sign * sim.actuators[knee.name].applied_torque, sim.base_height(), 0,
                 float(np.abs(sim.data.qvel).max()), int(sim.data.warning[warning].number))]
        for k in range(round(LATCH_SECONDS / period)):
            for j in joints:
                command = rs.Command(j.sign * j.default, 0.0, j.kp, j.kd, 0.0)
                sim.buses[j.can_bus].send(rs.control(j.can_id, command, j.actuator.can))
            replies = sum(len(bus.receive()) for bus in sim.buses.values())
            if k == WARN_TICK:
                sim.data.warning[warning].number += 1  # what mj_step does when it meets a bad acceleration
            sim.sleep_until((k + 1) * period)
            rows.append((sim.now(), sim.diverged, knee.sign * sim.actuators[knee.name].applied_torque,
                         sim.base_height(), replies, float(np.abs(sim.data.qvel).max()),
                         int(sim.data.warning[warning].number)))
        unpowered = all(not node.powered for node in sim.actuators.values())
        steps_after = sim.data.time
    finally:
        sim.close()
    latched = next(i for i, row in enumerate(rows) if row[1])
    after = rows[latched:]
    assert all(row[1] for row in after) and not any(row[1] for row in rows[:latched])
    assert all(row[2] == 0.0 for row in after) and unpowered
    assert len({row[3] for row in after}) == 1 and len({row[5] for row in after}) == 1  # physics frozen
    assert all(b[0] > a[0] for a, b in zip(rows, rows[1:]))  # the clock still advances
    assert all(row[4] == 0 for row in rows[latched + 1:]) and rows[latched - 1][4] == len(joints)
    assert abs(steps_after - LATCH_SECONDS) < 1e-9
    return {
        "joints": len(joints), "knee": knee.name, "warning": "BADQACC", "warn_tick": WARN_TICK,
        "warn_time_s": WARN_TICK * period, "latched_s": rows[latched][0],
        "t_s": [row[0] for row in rows], "diverged": [bool(row[1]) for row in rows],
        "knee_torque_Nm": [row[2] for row in rows], "base_height_m": [row[3] for row in rows],
        "replies": [row[4] for row in rows], "max_abs_qvel": [row[5] for row in rows],
    }


# ---------------------------------------------------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------------------------------------------------
CAP = 7.0 / 72.0 * 0.727
"""Cap height of 7 pt Inter (in): single labels are centred on their capitals."""
TOP_A, SEP_AB, SEP_BC = HEIGHT, 3.04, 1.74
TOP_B, TOP_C = SEP_AB - 0.02, SEP_BC - 0.02
INSET_LEFT, INSET_WIDTH = 5.30, 1.10
SUB_LEAD = 0.13
"""Leading of the captions under panel a's boxes (in): the PD law's starred and dotted symbols need the room."""


def _label(ax, x: float, y: float, s: str, ha: str = "left", color: str = "slatedeep", **kw):
    """A one-line label whose capitals are centred on y."""
    return D.text(ax, x, y - CAP / 2.0, s, ha=ha, va="baseline", color=color, **kw)


def _tags(fig, ax, top: float, letter: str, left: str, right: str) -> None:
    D.panel_letter(fig, 0.02, top - 0.15, letter)
    D.text(ax, 0.15, top - 0.15, left, ha="left", va="bottom", color="slate")
    D.text(ax, C.WIDE - 0.05, top - 0.15, right, ha="right", va="bottom", color="slate")


def _inset_style(a) -> None:
    from matplotlib import ticker as mticker

    a.grid(False)
    a.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _p: f"{v:g}".replace("-", "\u2212")))


def _lane_a(fig, ax, d: dict, fills: dict) -> None:
    import numpy as np

    tk = C.tk()
    P = C.palette()
    s, w = d["sources"], d["watchdog"]
    _tags(fig, ax, TOP_A, "a", "code: sim/actuator.py output_torque(), every physics step",
          f"simulation: one {w['model']} SimActuator, no physics")
    y0, h = TOP_A - 0.78, 0.28
    mid = y0 + h / 2.0
    centres = [0.48 + 0.80 * k for k in range(6)]
    widths = [0.62, 0.50, 0.50, 0.56, 0.70, 0.56]
    labels = ["CAN frame", "guards", "PD law", r"clip $\pm\tau_{\mathrm{lim}}$",
              r"$\times s$, clip $\pm\tau_{\mathrm{peak}}$", "MuJoCo"]
    kinds = ["host", "drive", "drive", "drive", "drive", "host"]
    subs = [
        ["setpoint, gains", f"every {w['period_s'] * 1000:.0f} ms"],
        [f"watchdog {s['limits']['actuator_watchdog_s']:g} s", f"{s['finite_inputs']} inputs finite", "powered"],
        # q* and the stored zero q_0 as in Eq. (sim-actuator); output_torque() uses position - zero_offset. The star is
        # set as text, since Inter has no \ast and a raised * meets the line above; "{}" keeps the next minus binary
        [r"$k_p(q$*${}-(q-q_0))$", r"$+\,k_d(\dot q$*${}-\dot q)+\tau_{\mathrm{ff}}$"],
        ["0x700B never", r"written: $\tau_{\mathrm{peak}}$"],
        ["s = 1, except", f"{s['stress_strength']:g} in one", "walk_eval stress"],
        ["torque in each", f"{w['dt_s'] * 1000:.0f} ms step"],
    ]
    for k in range(6):
        left = centres[k] - widths[k] / 2.0
        D.box_lines(ax, left, y0, widths[k], h, [labels[k]], fill=fills[kinds[k]])
        for i, sub in enumerate(subs[k]):
            D.text(ax, centres[k], y0 - 0.12 - SUB_LEAD * i, sub, va="baseline", color="slatedeep")
        if k < 5:
            D.arrow(ax, [(left + widths[k], mid), (centres[k + 1] - widths[k + 1] / 2.0, mid)])
    # the fault rail: any guard, a non-finite PD output or a non-finite scaled torque puts the drive in RESET
    rail = TOP_A - 0.38
    for k in (1, 2, 4):
        D.line(ax, [(centres[k], y0 + h), (centres[k], rail)], ls=D.DASHED, color="vermilion")
    D.line(ax, [(centres[1], rail), (centres[5], rail)], ls=D.DASHED, color="vermilion")
    D.arrow(ax, [(centres[5], rail), (centres[5], y0 + h)], ls=D.DASHED, color="vermilion")
    D.text(ax, centres[3], rail + 0.06, "RESET, 0 N\u00b7m: non-finite value, unpowered or watchdog lapse",
           va="baseline", color="slatedeep")

    # inset: frames every 4 ms until 0.2 s, then silence; the drive drops to RESET one watchdog period later
    a = D.data_axes(fig, INSET_LEFT, TOP_A - 0.94, INSET_WIDTH, 0.68)
    t = np.asarray(w["t_s"], float)
    applied = np.asarray(w["applied_Nm"], float)
    asked = np.asarray(w["asked_Nm"], float)
    stamp, reset = w["last_frame_stamp_s"], w["reset_s"]
    clip = (t >= 0.1 - 1e-9) & (t < reset)
    level = float(asked[clip][0])
    assert np.all(asked[clip] == level) and level > w["peak_Nm"]
    a.plot(t, applied, color=P["cobalt"], ls="-", lw=1.2, drawstyle="steps-post", zorder=3)
    a.plot([float(t[clip][0]), reset], [level, level], color=P["slate"], ls=tk.linestyle_for("slate"), lw=1.2,
           zorder=2)
    a.annotate("", xy=(reset, 45.0), xytext=(stamp, 45.0),
               arrowprops=dict(arrowstyle="<->", lw=0.6, color=P["slatedeep"], shrinkA=0, shrinkB=0,
                               mutation_scale=5))
    a.text((stamp + reset) / 2.0, 40.0, f"{w['watchdog_s']:g} s", ha="center", va="top", fontsize=7,
           color=P["slatedeep"])
    a.text(0.008, 26.0, "applied", ha="left", va="top", fontsize=7, color=P["cobalt"])
    a.text(float(t[clip][0]) + 0.005, 94.0, "asked", ha="left", va="bottom", fontsize=7, color=P["slate"])
    a.text(reset + 0.004, 6.0, "reset", ha="left", va="bottom", fontsize=7, color=P["slatedeep"])
    a.set_xlim(0.0, 0.40)
    a.set_xticks([0.0, 0.2, 0.4])
    a.set_ylim(-6.0, 116.0)
    a.set_yticks([0, 30, 60, 90])
    a.set_xlabel("time (s)")
    a.set_ylabel("torque (N\u00b7m)")
    _inset_style(a)


def _lane_b(fig, ax, d: dict, fills: dict) -> None:
    import numpy as np
    from matplotlib import ticker as mticker

    tk = C.tk()
    P = C.palette()
    s, tr = d["sources"], d["trips"]
    lim = s["limits"]
    faults = sorted(set(s["over_temperature_C"].values()))
    _tags(fig, ax, TOP_B, "b", "code: sim/actuator.py heat(); lowlevel/safety.py Supervisor",
          f"analytic ({tr['model']}, from {s['ambient_C']:g} \u00b0C, u = 0); markers: simulation")
    rows = (TOP_B - 0.66, TOP_B - 1.16)
    h = 0.42
    D.box_lines(ax, 0.08, rows[0], 0.64, h, ["drive torque", r"$|\tau_{\mathrm{applied}}|$"], fill=fills["drive"],
                leading=0.14)
    D.box_lines(ax, 0.86, rows[0], 1.36, h, [
        "winding model (drive)",
        rf"$T_{{\mathrm{{ss}}}} = {s['ambient_C']:g} + {s['winding_rise_C']:g}\,(\tau/\tau_{{\mathrm{{stall}}}})^2$"
        " \u00b0C",
        f"first-order lag, {s['winding_lag_s']:g} s",
    ], fill=fills["drive"])
    D.box_lines(ax, 0.08, rows[1], 0.64, h, ["reported", r"$|\tau_j|$"], fill=fills["host"], leading=0.14)
    D.box_lines(ax, 0.86, rows[1], 1.36, h, [
        "overload use u (supervisor)",
        r"$\dot u = 1/t_{\mathrm{allow}}(\tau)$ above stall",
        f"drains over {lim['cooling_time_s']:g} s below",
    ], fill=fills["host"])
    bars = (
        (TOP_B - 0.34, f"reported > {lim['temperature_trip_C']:g} \u00b0C: supervisor trips \u2192 DAMPING", True),
        (TOP_B - 0.56, f"> {faults[0]:g}/{faults[1]:g} \u00b0C (by class): drive fault, RESET", True),
        (TOP_B - 0.84, f"u > {lim['overload_walk']:g}: walk refuses to start", False),
        (TOP_B - 1.06, f"u > {lim['overload_trip']:g}: supervisor trips \u2192 DAMPING", True),
    )
    for row, (top_bar, low_bar) in zip(rows, ((bars[0], bars[1]), (bars[2], bars[3]))):
        yc = row + h / 2.0
        D.arrow(ax, [(0.72, yc), (0.86, yc)])
        D.line(ax, [(2.22, yc), (2.31, yc)])
        D.line(ax, [(2.31, top_bar[0]), (2.31, low_bar[0])])
        for yb, label, trip in (top_bar, low_bar):
            D.arrow(ax, [(2.31, yb), (2.40, yb)])
            D.box_lines(ax, 2.40, yb - 0.09, 2.32, 0.18, [label], fill=fills["trip" if trip else "host"],
                        edge="vermilion" if trip else "slatedeep")

    # inset: time to each trip under a constant torque, from 25 C and an empty allowance
    a = D.data_axes(fig, INSET_LEFT, TOP_B - 0.86, INSET_WIDTH, 0.62)
    r = np.asarray(tr["curves"]["r"], float)
    series = (("temperature_trip", "cobalt", "o"), ("drive_fault", "slate", "^"), ("overload_trip", "amber", "s"))
    curves = {}
    for key, name, _marker in series:
        y = np.asarray([C.untag(v) for v in tr["curves"][key]], float)
        y[~np.isfinite(y)] = np.nan
        curves[key] = y
        a.plot(r, y, color=P[name], ls=tk.linestyle_for(name), lw=1.2, zorder=2)
    for m in tr["markers"]:
        x = m["held_Nm"] / tr["stall_Nm"]
        for key, name, marker in series:
            a.plot([x], [m[key + "_s"]], marker=marker, ms=2.4, mfc=P["paper"], mec=P[name], mew=0.7, ls="none",
                   zorder=4)
    a.text(1.18, 20.0, f"{tr['trip_C']:g} \u00b0C", ha="left", va="center", fontsize=7, color=P["cobalt"])
    a.text(2.42, 110.0, f"{tr['fault_C']:g} \u00b0C", ha="left", va="center", fontsize=7, color=P["slate"])
    at = 1.62
    a.annotate(f"u = {lim['overload_trip']:g}", xy=(at, float(np.interp(at, r, curves["overload_trip"]))),
               xytext=(1.76, 700.0), ha="left", va="center", fontsize=7, color=P["amberdeep"],
               arrowprops=dict(arrowstyle="-", lw=0.4, color=P["slatedeep"], shrinkA=1.0, shrinkB=0.0))
    a.set_xlim(1.0, 3.0)
    a.set_xticks([1, 2, 3])
    a.set_yscale("log")
    a.set_ylim(5.0, 5000.0)
    a.yaxis.set_major_locator(mticker.FixedLocator([10, 100, 1000]))
    a.yaxis.set_major_formatter(mticker.FixedFormatter(["10", "100", "1000"]))
    a.yaxis.set_minor_locator(mticker.NullLocator())
    a.set_xlabel(r"$|\tau|\,/\,\tau_{\mathrm{stall}}$")
    a.set_ylabel("trip time (s)")
    _inset_style(a)


def _lane_c(fig, ax, d: dict, fills: dict) -> None:
    import numpy as np
    from matplotlib import ticker as mticker

    P = C.palette()
    s, lt = d["sources"], d["latch"]
    _tags(fig, ax, TOP_C, "c", "code: sim/world.py SimRobot; consumers in lowlevel/, kinebench/, tools/",
          f"simulation: SimRobot(LEGS), PD hold, {lt['warning']} +1 at {lt['warn_time_s']:g} s")
    w = s["warnings"]
    D.box_lines(ax, 0.08, TOP_C - 1.00, 1.46, 0.76, [
        "MuJoCo warning count rises:", f"{w[0]}, {w[1]}", f"{w[2]}, {w[3]}", f"{w[4]}, {w[5]}",
        "or: non-finite time, qpos, qvel", "or: the clock runs backwards",
    ], fill=fills["host"], colors=["ink"] + ["slatedeep"] * 5)
    ym = TOP_C - 0.62
    D.arrow(ax, [(1.54, ym), (1.68, ym)])
    D.box_lines(ax, 1.68, ym - 0.32, 1.16, 0.64, [
        "latched until reset():", "no further mj_step", "clock still advances", "drives unpowered",
        "CAN replies drained",
    ], fill=fills["latch"], edge="cobalt", colors=["ink"] + ["slatedeep"] * 4)
    chips = (
        ("SafeRobot \u2192 DAMPING", True), ("ControlLoop \u2192 IDLE", False), ("daemon \u2192 ok: false", False),
        ("KineBench \u2192 cancel", False), ("walk_eval \u2192 FAIL", True),
    )
    ys = [ym + 0.32 - 0.16 * k for k in range(len(chips))]
    bus = 3.34
    D.line(ax, [(2.84, ym), (bus, ym)])
    D.line(ax, [(bus, ys[0]), (bus, ys[-1])])
    for y, (label, trip) in zip(ys, chips):
        D.arrow(ax, [(bus, y), (3.46, y)])
        D.chip(ax, 3.46 + 0.63, y, label, fill=fills["trip" if trip else "host"],
               edge="vermilion" if trip else "slatedeep", w=1.26, h=0.14)
    # training keeps its own check on MuJoCo's rollout and never reads the latch
    D.box_lines(ax, 0.08, 0.36, 1.18, 0.26, ["training: WalkEnv", "own mask, not the latch"], fill=fills["train"],
                edge="slate", ls=D.DASHED, colors=["slatedeep", "slatedeep"])
    D.arrow(ax, [(1.26, 0.49), (1.38, 0.49)], ls=D.DASHED, color="slate")
    D.box_lines(ax, 1.38, 0.40, 2.52, 0.18, ["non-finite or short step: reward 0, episode truncated"],
                fill=fills["train"], edge="slate", ls=D.DASHED, colors=["slatedeep"])

    # insets: the left knee's torque and the base height; a warning count rises at 0.3 s
    t = np.asarray(lt["t_s"], float)
    up = D.data_axes(fig, INSET_LEFT, 1.08, INSET_WIDTH, 0.32)
    low = D.data_axes(fig, INSET_LEFT, 0.54, INSET_WIDTH, 0.32)
    up.plot(t, lt["knee_torque_Nm"], color=P["cobalt"], ls="-", lw=1.2, zorder=3)
    low.plot(t, lt["base_height_m"], color=P["cobalt"], ls="-", lw=1.2, zorder=3)
    for a in (up, low):
        a.axvline(lt["warn_time_s"], color=P["slatedeep"], ls=D.DASHED, lw=0.6, zorder=1)
        a.set_xlim(0.0, LATCH_SECONDS)
        a.set_xticks([0.0, 0.3, 0.6])
        _inset_style(a)
    up.tick_params(axis="x", labelbottom=False)
    up.set_ylim(-5.5, 1.5)
    up.set_yticks([-4, 0])
    up.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _p: f"{v:g}".replace("-", "\u2212")))
    low.set_ylim(0.4922, 0.4988)
    low.set_yticks([0.493, 0.498])
    low.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.3f"))
    low.set_xlabel("time (s)")
    D.text(ax, INSET_LEFT, 1.43, "left knee torque (N\u00b7m)", ha="left", va="bottom")
    D.text(ax, INSET_LEFT, 0.91, "base height (m)", ha="left", va="bottom")
    up.text(0.33, -2.2, "unpowered", ha="left", va="center", fontsize=7, color=P["slatedeep"])
    low.text(0.36, 0.4935, "frozen", ha="left", va="bottom", fontsize=7, color=P["slatedeep"])


def _key(fig, ax, fills: dict) -> None:
    renderer = fig.canvas.get_renderer()
    x = 0.15
    for kind, edge, ls, label in (
        ("drive", "slatedeep", D.SOLID, "simulated drive"), ("host", "slatedeep", D.SOLID, "simulator, host code"),
        ("latch", "cobalt", D.SOLID, "divergence latch"), ("trip", "vermilion", D.SOLID, "trip or fail"),
        ("train", "slate", D.DASHED, "training only"),
    ):
        D.box(ax, x, 0.10, 0.16, 0.10, fill=fills[kind], edge=edge, ls=ls)
        t = _label(ax, x + 0.21, 0.15, label)
        x += 0.21 + t.get_window_extent(renderer).width / fig.dpi + 0.16


def draw(d: dict):
    fig = D.figure(C.WIDE, HEIGHT)
    ax = D.inch_axes(fig, 0.0, 0.0, C.WIDE, HEIGHT)
    fills = {"drive": C.tones("metal")[1], "host": C.tones("neutral")[0], "latch": C.tones("subject")[0],
             "trip": C.tones("alert")[0], "train": C.tones("ghost")[0]}
    for y in (SEP_AB, SEP_BC):
        D.line(ax, [(0.02, y), (C.WIDE - 0.02, y)], color="hair", lw=0.4, zorder=1)
    _lane_a(fig, ax, d, fills)
    _lane_b(fig, ax, d, fills)
    _lane_c(fig, ax, d, fills)
    _key(fig, ax, fills)
    D.report_layout(fig, STEM)
    return fig


def compute() -> dict:
    return {"anchor": C.ANCHOR, "sources": source_checks(), "watchdog": watchdog_trace(), "trips": trip_times(),
            "latch": latch_trace()}


def _plain(value):
    """numpy arrays and scalars as lists and floats, for the JSON record."""
    import numpy as np

    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, np.ndarray):
        return [_plain(v) for v in value.tolist()]
    if isinstance(value, np.generic):
        return value.item()
    return value


def main() -> list[Path]:
    C.tk()
    data = _plain(compute())
    C.write_json(RAW_OUT, data)
    C.assert_all_from_anchor()
    return C.save(draw(data), STEM)


if __name__ == "__main__":
    for path in main():
        print(C.paper_rel(path))
