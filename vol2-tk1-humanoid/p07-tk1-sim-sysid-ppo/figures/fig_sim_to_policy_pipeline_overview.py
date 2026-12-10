"""Figure: the simulation-to-policy pipeline at the anchor commit (fig_sim_to_policy_pipeline_overview).

Four lanes, read top to bottom:
Model       the joint and drive tables and the CAD inertia table feed sim/model.py build_mjcf(), which builds the
            in-memory training model (4 ms step, MuJoCo's default pyramidal cone, 26 position actuators) and the
            evaluation model committed as assets/tk1.xml (2 ms step, elliptic cones, impratio 10, noslip 10, 22 motors).
Training    sim/train/: WalkEnv steps 2048 environments over 64 randomized variants with mujoco.rollout and PPO updates
            the policy; every 100 iterations train.py writes learner.pt and model.pt (fsync, atomic replace), exports
            walk.onnx and records the two sidecars.
Evaluation  tools/walk_eval.py runs walk.onnx through OnnxPolicy, ControlLoop, SafeRobot and the simulated CAN bus and
            drives; its verdict is the exit code. trained_model_drift() compares the sidecar with the model the code
            builds now and prints a note (12 lines in the T1 rerun) that no gate reads.
Bench       sysid/bench.py and sysid/fit.py, exercised only by an automated test on a synthetic rig: no bench log is
            committed. A fit is written to a dated file; adopting it is a manual commit followed by a retrain.
Solid edges are paths checked in code or simulation, dashed edges physical paths not yet exercised (no tk1 hardware
exists) and the dotted edge the manual promotion. Every label is formatted from, or asserted against, the anchor tree.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import ast  # noqa: E402
import inspect  # noqa: E402
import re  # noqa: E402
import textwrap  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import NamedTuple  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import _diagram as D  # noqa: E402

STEM = "fig_sim_to_policy_pipeline_overview"
RAW_OUT = C.RAW / "pipeline_sources.json"
T1_JSON = C.RAW / "walk_eval_T1.json"
LANES = (0.80, 0.86, 1.42, 0.74)
"""Lane heights (in), top to bottom: model, training, evaluation, bench."""
KEY_H = 0.22
HEIGHT = round(sum(LANES) + KEY_H, 2)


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


def _arg_defaults(source: str) -> dict:
    """{flag: default} for every parser.add_argument call with a literal default."""
    out = {}
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument"
                and node.args and isinstance(node.args[0], ast.Constant)):
            for kw in node.keywords:
                if kw.arg == "default":
                    try:
                        out[node.args[0].value] = ast.literal_eval(kw.value)
                    except ValueError:
                        out[node.args[0].value] = None
    return out


# ---------------------------------------------------------------------------------------------------------------------
# What the diagram says, checked against the anchor source
# ---------------------------------------------------------------------------------------------------------------------
def source_checks() -> dict:
    import xml.etree.ElementTree as ET

    import mujoco

    tree = C.anchor_tree()
    model = C.anchor_import("sim.model")
    world = C.anchor_import("sim.world")
    srobot = C.anchor_import("spec.robot")
    control = C.anchor_import("lowlevel.control")
    bus = C.anchor_import("lowlevel.bus")
    ppo = C.anchor_import("sim.train.ppo")
    env = C.anchor_import("sim.train.env")
    we = C.anchor_import("tools.walk_eval")
    bench = C.anchor_import("sysid.bench")
    fit = C.anchor_import("sysid.fit")

    # Model lane: the tables, the placeholders, the inertia table's hash and the two MJCF variants
    joints = srobot.LEGS.joints
    classes = sorted({j.actuator.model for j in joints})
    assert len(joints) == 22 and classes == ["EL05", "RS00", "RS02", "RS03", "RS06"], (len(joints), classes)
    assert len(srobot.LEG_JOINTS) == 12 and control.OBSERVATION_SIZE == 47
    assert srobot.CONTROL_RATE_HZ == 250.0 and srobot.POLICY_RATE_HZ == 50.0
    assert model.REPO == tree and not model.ACTUATOR_MODELS_JSON.exists()  # no identified actuator model committed
    for m in classes:
        assert model.joint_dynamics(m) == (model.ARMATURE[m], model.FRICTION_LOSS[m], model.JOINT_DAMPING[m]), m
    record = model.trained_model()
    assert record["inertials_sha256"] == C.PINNED["assets/inertials.json"]
    evaluation = model.build_mjcf(world.default_bodies(), training=False)
    training = model.build_mjcf(world.default_bodies(), training=True)
    tk1_xml = _src("assets/tk1.xml")
    assert evaluation == tk1_xml, "assets/tk1.xml is not build_mjcf(training=False) at the anchor"

    def option(xml: str) -> dict:
        return dict(ET.fromstring(xml).find("option").attrib)

    def actuators(xml: str) -> dict:
        kinds = [child.tag for child in ET.fromstring(xml).find("actuator")]
        return {k: kinds.count(k) for k in sorted(set(kinds))}

    t_opt, e_opt = option(training), option(evaluation)
    assert t_opt == {"timestep": "0.004", "integrator": "implicitfast"}, t_opt
    assert e_opt == {"timestep": "0.002", "integrator": "implicitfast", "cone": "elliptic", "impratio": "10",
                     "noslip_iterations": "10"}, e_opt
    assert float(t_opt["timestep"]) == model.TRAINING_TIMESTEP
    t_model, e_model = mujoco.MjModel.from_xml_string(training), mujoco.MjModel.from_xml_string(evaluation)
    assert t_model.opt.cone == mujoco.mjtCone.mjCONE_PYRAMIDAL and e_model.opt.cone == mujoco.mjtCone.mjCONE_ELLIPTIC
    t_act, e_act = actuators(training), actuators(evaluation)
    assert t_act == {"position": 26}, t_act
    assert e_act == {"motor": len(joints), "position": 4}, e_act

    # Training lane: train.py's defaults and checkpoint loop, PPO's update, WalkEnv's batch and randomization
    train = _src("sim/train/train.py")
    defaults = _arg_defaults(train)
    assert (defaults["--run"], defaults["--envs"], defaults["--iterations"], defaults["--symmetry"]) == (
        "walk", 2048, 2000, 1.0), defaults
    assert "config = Config(symmetry=args.symmetry)" in train
    every = re.search(r"if iteration % (\d+) == (\d+) or last:\n\s+_save_checkpoint\(model, learner, out, policy_path\)"
                      r"\n\s+record_trained_on\(policy_path\)\n", train)
    assert every is not None and int(every.group(2)) == int(every.group(1)) - 1
    assert 'out = REPO / "logs" / "train" / args.run' in train
    assert 'policy_path = REPO / "assets" / "policies" / f"{args.run}.onnx"' in train
    assert "os.fsync(handle.fileno())" in _block(train, "def _stage_torch_save(")
    save = _block(train, "def _save_checkpoint(", 1600)
    for needle in ("assert_finite_model(model)", 'learner_path = out / "learner.pt"', 'model_path = out / "model.pt"',
                   "os.replace(learner_tmp, learner_path)", "os.replace(model_tmp, model_path)",
                   "export_onnx(model, policy_path, OBSERVATION_SIZE)"):
        assert needle in save, needle
    export = textwrap.dedent(inspect.getsource(ppo.export_onnx))
    assert "opset_version=17" in export and "os.fsync(" in export and "os.replace(tmp, path)" in export
    sidecars = textwrap.dedent(inspect.getsource(model.record_trained_on))
    assert 'policy.with_suffix(".trained_on.json")' in sidecars and 'policy.with_suffix(".trained_model.json")' in sidecars
    assert "os.fsync(handle.fileno())" in sidecars and sidecars.count("os.replace(") == 2
    policies = tree / "assets" / "policies"
    assert model.TRAINED_ON_JSON == policies / "walk.trained_on.json" and model.TRAINED_ON_JSON.is_file()
    assert model.TRAINED_MODEL_JSON == policies / "walk.trained_model.json" and model.TRAINED_MODEL_JSON.is_file()
    assert (policies / "walk.onnx").is_file()  # its SHA-256 is pinned by _common.anchor_tree
    cfg = ppo.Config()
    assert (cfg.steps_per_env, cfg.epochs, cfg.minibatches) == (24, 5, 4)
    variants = inspect.signature(env.WalkEnv.__init__).parameters["variants"].default
    assert variants == 64 and env.DT == 1.0 / srobot.POLICY_RATE_HZ and env.SUBSTEPS == 5
    env_src = _src("sim/train/env.py")
    assert "xml = build_mjcf(default_bodies(), training=True)" in env_src
    assert "self._pool = rollout.Rollout(nthread=threads)" in env_src
    rand = textwrap.dedent(inspect.getsource(env.WalkEnv._randomized))
    for needle in ("m.geom_friction[:, 0] = rng.uniform(*r.friction)",
                   'm.body_mass[m.body("base").id] += rng.uniform(*r.base_mass)',
                   "m.actuator_gainprm[index, 0] = joint.kp * scale", "rng.uniform(*r.gain)",
                   "m.dof_armature[dof] *= rng.uniform(*r.armature)",
                   "m.dof_frictionloss[dof] *= rng.uniform(*r.friction_loss)", "set_hand_payload(carrying,"):
        assert needle in rand, needle

    # Evaluation lane: the production stack walk_eval drives, its verdict, and the drift note outside it
    policy = _src("lowlevel/policy.py")
    for needle in ("options.intra_op_num_threads = 1", 'providers=["CPUExecutionProvider"]',
                   "if shape[-1] != OBSERVATION_SIZE:", "if action.shape != (len(LEG_JOINTS),):"):
        assert needle in policy, needle
    run = textwrap.dedent(inspect.getsource(we.run))
    assert "sim = SimRobot()" in run and "loop = ControlLoop(sim, OnnxPolicy(policy_path))" in run
    assert "self.robot = SafeRobot(hardware)" in _src("lowlevel/control.py")
    world_src = _src("sim/world.py")
    assert "node = SimActuator(joint.can_id, joint.actuator, HOST_CAN_ID)" in world_src
    assert "LocalBus(list(members))" in world_src
    assert inspect.isclass(bus.SocketCanBus) and inspect.isclass(bus.LocalBus)
    assert (we.RATED_MARGIN, we.PEAK_MARGIN, we.TRACKING_TOLERANCE, we.CARRY_KG, we.HANDS) == (
        1.3, 1.2, 0.35, 0.5, ("left", "right"))
    main = textwrap.dedent(inspect.getsource(we.main))
    verdict = re.search(r"verdict = \((.*?)\n    \)", main, re.S)
    assert verdict is not None
    terms = re.split(r"\s+and\s+", verdict.group(1).strip())
    assert terms == ["result.walks", "not result.torque_failures", "all(start.ok for start in started)",
                     "not clashes", "not carried"], terms
    assert 'drift = trained_model_drift(args.policy.with_suffix(".trained_model.json"))' in main
    assert 'print("  note: policy model drift:")' in main and "drift" not in verdict.group(1)
    assert "verdict = verdict and gate_run.ok" in main and "return 0 if verdict else 1" in main
    gates = textwrap.dedent(inspect.getsource(we.gate_runs))
    assert "the legs gate:" in gates and "paced_laps(policy_path)[1]" in gates
    walks = textwrap.dedent(inspect.getsource(we.Result.walks.fget))
    assert "self.survived and all(segment.ok for segment in self.segments)" in walks
    t1 = C.read_json(T1_JSON)
    assert t1["commit"] == C.ANCHOR
    drift_now = model.trained_model_drift()
    assert drift_now == t1["trained_model_drift"], "the T1 record's drift lines differ from the anchor's"

    # Bench lane: hardware bring-up, the bench tool and the fit; nothing physical has been logged
    build_md = _src("docs/build.md")
    checks = re.findall(r"^\| (C\d+[a-z]?) \|", build_md, re.M)
    numbered = sorted({int(re.match(r"C(\d+)", c).group(1)) for c in checks})
    assert numbered == list(range(1, 10)), checks
    assert bench.RATE_HZ == 500.0 and "One actuator is bolted to the bench plate X01" in _src("sysid/bench.py")
    assert not (tree / "logs").exists(), "a bench or training log is committed at the anchor"
    assert (tree / "tests" / "test_bench.py").is_file()
    assert "prints PASS, PASS WITH NOTE or FAIL" in fit.__doc__
    assert fit.dated().parent == model.ACTUATOR_MODELS_JSON.parent
    assert re.fullmatch(r"actuator_models_\d{4}-\d{2}-\d{2}\.json", fit.dated().name)
    assert "record: Path = TRAINED_ON_JSON" in inspect.getsource(fit.verdict)

    return {
        "joints": len(joints), "classes": classes, "observation": control.OBSERVATION_SIZE,
        "actions": len(srobot.LEG_JOINTS), "control_hz": srobot.CONTROL_RATE_HZ, "policy_hz": srobot.POLICY_RATE_HZ,
        "training_option": t_opt, "evaluation_option": e_opt, "training_actuators": t_act,
        "evaluation_actuators": e_act, "tk1_xml_lines": tk1_xml.count("\n"),
        "train_defaults": {k: defaults[k] for k in ("--run", "--envs", "--iterations", "--symmetry")},
        "checkpoint_every": int(every.group(1)), "ppo": {"steps_per_env": cfg.steps_per_env, "epochs": cfg.epochs,
                                                          "minibatches": cfg.minibatches},
        "variants": variants, "substeps": env.SUBSTEPS,
        "walk_eval": {"rated_margin": we.RATED_MARGIN, "peak_margin": we.PEAK_MARGIN,
                      "tracking_tolerance": we.TRACKING_TOLERANCE, "carry_kg": we.CARRY_KG},
        "drift_lines_T1": len(t1["trained_model_drift"]), "bring_up_checks": checks, "bring_up_last": numbered[-1],
        "bench_rate_hz": bench.RATE_HZ, "walk_onnx_sha256": C.PINNED["assets/policies/walk.onnx"],
        "functions": {
            "sim/model.py": {"build_mjcf": _lines(model.build_mjcf), "record_trained_on": _lines(model.record_trained_on),
                             "trained_model_drift": _lines(model.trained_model_drift),
                             "joint_dynamics": _lines(model.joint_dynamics)},
            "sim/train/ppo.py": {"export_onnx": _lines(ppo.export_onnx)},
            "sim/train/env.py": {"WalkEnv._randomized": _lines(env.WalkEnv._randomized)},
            "tools/walk_eval.py": {"run": _lines(we.run), "main": _lines(we.main), "gate_runs": _lines(we.gate_runs)},
            "sysid/fit.py": {"dated": _lines(fit.dated), "verdict": _lines(fit.verdict)},
        },
    }


# ---------------------------------------------------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------------------------------------------------
CAP = 7.0 / 72.0 * 0.727
"""Cap height of 7 pt Inter (in): single labels are centred on their capitals."""
PAD = 0.057
"""Space between a box's edge and the capitals of its first and last lines (in)."""
NAME_X, TAG_X = 0.20, 1.55
PROMOTE_X = 0.08
"""x of the dotted promotion path, left of every lane name (in)."""


class Box(NamedTuple):
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def cx(self) -> float:
        return (self.x0 + self.x1) / 2.0

    @property
    def mid(self) -> float:
        return (self.y0 + self.y1) / 2.0


def _label(ax, x: float, y: float, s: str, ha: str = "left", color: str = "slatedeep", **kw):
    """A one-line label whose capitals are centred on y."""
    return D.text(ax, x, y - CAP / 2.0, s, ha=ha, va="baseline", color=color, **kw)


def _header(ax, top: float, name: str, tag: str, right: str | None = None) -> None:
    """Lane name in bold ink and its provenance in slate, in two columns so the inter-lane arrows pass between."""
    D.text(ax, NAME_X, top - 0.15, name, ha="left", va="bottom", color="ink", fontweight="bold")
    D.text(ax, TAG_X, top - 0.15, tag, ha="left", va="bottom", color="slate")
    if right:
        D.text(ax, C.WIDE - 0.05, top - 0.15, right, ha="right", va="bottom", color="slate")


def _box(ax, x0: float, x1: float, top: float, lines, leading: float = 0.118, h: float | None = None,
         ghost: bool = False) -> Box:
    """A box hanging from `top`: the first line in ink, the rest in slatedeep; ghost boxes are dashed and recessive."""
    n = len(lines)
    h = h if h is not None else (n - 1) * leading + CAP + 2.0 * PAD
    if ghost:
        D.box_lines(ax, x0, top - h, x1 - x0, h, lines, fill=C.tones("ghost")[0], edge="slate", ls=D.DASHED,
                    colors=["slatedeep"] * n, leading=leading)
    else:
        D.box_lines(ax, x0, top - h, x1 - x0, h, lines, fill=C.tones("neutral")[0], edge="slatedeep",
                    colors=["ink"] + ["slatedeep"] * (n - 1), leading=leading)
    return Box(x0, top - h, x1, top)


def _chain(ax, top: float, h: float, x0: float, x1: float, items) -> list[Box]:
    """Two-line boxes side by side from x0 to x1, evenly spaced, each feeding the next."""
    gap = (x1 - x0 - sum(w for _l, _s, w in items)) / (len(items) - 1)
    assert gap >= 0.10, gap
    boxes, x = [], x0
    for label, sub, w in items:
        boxes.append(_box(ax, x, x + w, top, [label, sub], leading=0.125, h=h))
        x += w + gap
    for a, b in zip(boxes, boxes[1:]):
        D.arrow(ax, [(a.x1, a.mid), (b.x0, b.mid)])
    return boxes


def draw(d: dict):
    s = d["sources"]
    fig = D.figure(C.WIDE, HEIGHT)
    ax = D.inch_axes(fig, 0.0, 0.0, C.WIDE, HEIGHT)
    tops = [HEIGHT]
    for h in LANES:
        tops.append(round(tops[-1] - h, 4))
    for y in tops[1:4]:
        D.line(ax, [(0.02, y), (C.WIDE - 0.02, y)], color="hair", lw=0.4, zorder=1)
    t_opt, e_opt = s["training_option"], s["evaluation_option"]
    t_step, e_step = float(t_opt["timestep"]), float(e_opt["timestep"])
    we = s["walk_eval"]

    # Model
    top = tops[0]
    _header(ax, top, "Model", "code: spec/robot.py, assets/inertials.json, sim/model.py",
            "tk1.xml = build_mjcf() output, byte for byte")
    row, h3 = top - 0.31, 0.42
    inputs = _box(ax, 0.20, 1.86, row, [f"{s['joints']} CAN joints, {len(s['classes'])} drive classes",
                                        "CAD inertials, SHA-256 recorded", "joint_dynamics(): placeholders"], h=h3)
    build = _box(ax, 2.10, 2.88, row, ["build_mjcf()", "sim/model.py"], h=h3)
    tm = _box(ax, 3.12, 4.54, row, [
        "training model, in memory", f"{t_step * 1000:g} ms ({1 / t_step:g} Hz), default cone",
        f"{s['training_actuators']['position']} position actuators"], h=h3)
    em = _box(ax, 4.79, 6.45, row, [
        "evaluation model, assets/tk1.xml", f"{e_step * 1000:g} ms ({1 / e_step:g} Hz), {e_opt['cone']} cone",
        f"impratio {e_opt['impratio']}, noslip {e_opt['noslip_iterations']}, "
        f"{s['evaluation_actuators']['motor']} motors"], h=h3)
    D.arrow(ax, [(inputs.x1, inputs.mid), (build.x0, build.mid)])
    D.arrow(ax, [(build.x1, build.mid), (tm.x0, tm.mid)])
    skip = top - 0.235
    D.arrow(ax, [(build.cx, build.y1), (build.cx, skip), (em.cx, skip), (em.cx, em.y1)])

    # Training
    top = tops[1]
    sha = s["walk_onnx_sha256"][:8]
    _header(ax, top, "Training", f"code: sim/train/; walk.onnx committed, SHA-256 {sha}")
    row = top - 0.25
    art = _box(ax, 0.20, 1.48, row, ["learner.pt, model.pt", "walk.onnx", "walk.trained_on.json",
                                     "walk.trained_model.json"], leading=0.115)
    ppo = _box(ax, 1.70, 3.10, row, [
        "PPO (train.py)", f"{s['ppo']['epochs']} epochs \u00d7 {s['ppo']['minibatches']} minibatches",
        f"symmetry loss weight {s['train_defaults']['--symmetry']:g}",
        f"fsync\u2019d every {s['checkpoint_every']} iterations"], leading=0.115)
    walk = _box(ax, 3.34, 5.06, row, [
        "WalkEnv", f"{s['train_defaults']['--envs']} envs, {s['variants']} variants", "randomized friction, mass, gains",
        f"{s['policy_hz']:g} Hz, {s['substeps']} substeps, mujoco.rollout"], leading=0.115)
    D.arrow(ax, [(4.42, tm.y0), (4.42, walk.y1)])
    D.arrow(ax, [(walk.x0, walk.mid + 0.07), (ppo.x1, walk.mid + 0.07)])
    D.arrow(ax, [(ppo.x1, walk.mid - 0.07), (walk.x0, walk.mid - 0.07)])
    D.arrow(ax, [(ppo.x0, ppo.mid), (art.x1, ppo.mid)])

    # Evaluation
    top = tops[2]
    _header(ax, top, "Evaluation", "simulation: tools/walk_eval.py runs walk.onnx through the production stack")
    chain = _chain(ax, top - 0.25, 0.125 + CAP + 2.0 * PAD, 1.10, 6.45, (
        ("OnnxPolicy", f"{s['policy_hz']:g} Hz, {s['observation']} in, {s['actions']} out", 1.00),
        ("ControlLoop", f"{s['control_hz']:g} Hz", 0.70),
        ("SafeRobot", "Supervisor", 0.64),
        ("LocalBus", "CAN frames", 0.68),
        (f"SimActuator \u00d7{s['joints']}", "drive model", 0.90),
        ("SimRobot", f"MuJoCo {1 / e_step:g} Hz", 0.86),
    ))
    onnx, safe, sim = chain[0], chain[2], chain[-1]
    assert em.x0 < sim.cx < em.x1
    D.arrow(ax, [(sim.cx, em.y0), (sim.cx, sim.y1)])
    D.arrow(ax, [(1.38, art.y0), (1.38, onnx.y1)])
    low = onnx.y0 - 0.14
    drift = _box(ax, 0.20, 1.48, low, ["trained_model_drift()", "sidecar vs current model", "console note, not a gate",
                                       f"T1 rerun: {s['drift_lines_T1']} lines"], leading=0.115)
    D.arrow(ax, [(0.95, art.y0), (0.95, drift.y1)])
    hw = _box(ax, safe.cx - 0.82, safe.cx + 0.82, low, [
        "tk1 hardware: none yet", "SocketCanBus, RobStride drives",
        f"bring-up checks C1\u2013C{s['bring_up_last']} first"], ghost=True)
    D.arrow(ax, [(safe.cx, safe.y0), (safe.cx, hw.y1)], ls=D.DASHED, color="slate")
    gate = _box(ax, 4.52, 6.45, low, [
        "walk_eval verdict: exit 0 or 1", f"walks: no trip, segments within {we['tracking_tolerance'] * 100:g} %",
        f"{we['rated_margin']:g} \u00d7 RMS \u2264 rated, {we['peak_margin']:g} \u00d7 peak \u2264 peak",
        f"starts, clash replay, {we['carry_kg']:g} kg carries", "--long adds legs gate, paced laps"], leading=0.115)
    assert gate.x0 < sim.cx < gate.x1 and hw.x1 < gate.x0 - 0.2 and drift.x1 < hw.x0 - 0.2
    assert min(drift.y0, hw.y0, gate.y0) > tops[3] + 0.04, (drift.y0, hw.y0, gate.y0, tops[3])
    D.arrow(ax, [(sim.cx, sim.y0), (sim.cx, gate.y1)])

    # Bench
    top = tops[3]
    _header(ax, top, "Bench", "not yet exercised: no bench log; code and automated test: sysid/")
    row = top - 0.25
    dated = _box(ax, 0.20, 1.72, row, ["actuator_models_<date>.json", "assets/, dated fit"], h=h3)
    fitb = _box(ax, 1.98, 3.56, row, ["sysid/fit.py", "vs walk.trained_on.json", "PASS, PASS WITH NOTE or FAIL"])
    bench = _box(ax, 3.90, 5.10, row, ["sysid/bench.py", "one drive on plate X01", "no bench log yet"], ghost=True)
    D.arrow(ax, [(bench.x0, bench.mid), (fitb.x1, bench.mid)], ls=D.DASHED, color="slate")
    D.text(ax, (bench.x0 + fitb.x1) / 2.0, bench.mid + 0.05, "log", va="baseline", color="slatedeep")
    D.arrow(ax, [(fitb.x0, fitb.mid), (dated.x1, fitb.mid)])
    # the dated fit reaches the simulator only when someone commits it as assets/actuator_models.json and retrains
    target = inputs.y0 + h3 / 2.0 - 0.118  # capitals of the inputs box's third line, joint_dynamics()
    D.arrow(ax, [(dated.x0, dated.mid), (PROMOTE_X, dated.mid), (PROMOTE_X, target), (inputs.x0, target)],
            ls=D.DOTTED, color="amberdeep", lw=0.8)

    _key(fig, ax)
    D.report_layout(fig, STEM)
    return fig


def _key(fig, ax) -> None:
    renderer = fig.canvas.get_renderer()
    x, y = NAME_X, KEY_H / 2.0
    for ls, color, lw, label in (
        (D.SOLID, "slatedeep", D.EDGE_LW, "checked in code or simulation"),
        (D.DASHED, "slate", D.EDGE_LW, "physical path, not yet exercised"),
        (D.DOTTED, "amberdeep", 0.8, "manual promotion and retraining"),
    ):
        D.arrow(ax, [(x, y), (x + 0.30, y)], ls=ls, color=color, lw=lw)
        t = _label(ax, x + 0.36, y, label)
        x += 0.36 + t.get_window_extent(renderer).width / fig.dpi + 0.30
    assert x - 0.30 < C.WIDE - 0.05, x


def compute() -> dict:
    return {"anchor": C.ANCHOR, "sources": source_checks()}


def main() -> list[Path]:
    C.tk()
    data = compute()
    C.write_json(RAW_OUT, data)
    C.assert_all_from_anchor()
    return C.save(draw(data), STEM)


if __name__ == "__main__":
    for path in main():
        print(C.paper_rel(path))
