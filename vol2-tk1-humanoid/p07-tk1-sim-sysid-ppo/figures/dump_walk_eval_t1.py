"""T1 simulation rerun of tools/walk_eval.py and tools/torque_check.py at the manuscript anchor (Figures 7 and 8).

The shipped policy (assets/policies/walk.onnx, pinned by SHA-256 in _common.PINNED) is run through the anchor's own
functions, unchanged: run(policy, 40 s) as `walk_eval` gates it, carry(policy, side) for both hands, clock_runs(policy)
and gate_runs(policy) (the five --long schedules), and torque_check's static solve. Per-joint carry torques are the
dicts carry() itself computes (Torques.rms and Torques.peak), captured as they return; nothing is re-derived. Jobs run
as parallel subprocesses with single-threaded BLAS and one ONNX inference thread, all in simulation (MuJoCo); there is
no hardware in any number written here.

Writes raw_materials/walk_eval_T1.json and raw_materials/torque_check_T1.json, with no dates and no absolute paths.

  python -B figures/dump_walk_eval_t1.py              # every job, about ten minutes of wall time
  python -B figures/dump_walk_eval_t1.py --job short  # one job, written to stdout
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import contextlib  # noqa: E402
import dataclasses  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

JOBS = ("short", "clock", "gate", "torque")
CARRY_RIGHT_STANCE = "walk, single support on the right leg, knee 0.4, 0.5 kg carried in the left hand"


def _scrub(text: str) -> str:
    """Strip the temporary export's location from any message the repository prints."""
    tree = str(C.anchor_tree())
    return text.replace(tree + os.sep, "").replace(tree, ".")


def _endurance(record, we) -> dict:
    legs = [j.name for j in we.LEG_JOINTS]
    return {
        "name": record.name,
        "seconds": record.seconds,
        "tripped": _scrub(record.tripped),
        "refused": record.refused,
        "walks": record.walks,
        "longest_wait": record.longest_wait,
        "peak": record.peak,
        "hottest": {"joint": record.hottest[0], "celsius": record.hottest[1]},
        "ok": record.ok,
        "allowance": {j: record.allowance[j] for j in legs},
        "rms": None if record.rms is None else {j: record.rms[j] for j in legs},
        "slope_per_s": {j: record.slope(j) for j in legs},
        "seconds_to_trip": {j: record.seconds_to_trip(j) for j in legs},
    }


def job_short() -> dict:
    we = C.anchor_import("tools.walk_eval")
    model = C.anchor_import("sim.model")
    policy = we.DEFAULT_POLICY
    drift = [_scrub(line) for line in model.trained_model_drift(policy.with_suffix(".trained_model.json"))]
    result = we.run(policy, 40.0)
    run = {
        "seconds": 40.0,
        "survived": result.survived,
        "fault": _scrub(result.fault),
        "walks": result.walks,
        "segments": [
            {"name": s.name, "command": list(s.command), "achieved": list(s.achieved), "ok": s.ok} for s in result.segments
        ],
        "rms": dict(result.rms),
        "peak": dict(result.peak),
        "torque_failures": [_scrub(f) for f in result.torque_failures],
        "poses_sampled": len(result.poses),
    }
    original = we.Torques
    captured: dict[str, dict[str, float]] = {}

    class Captured(original):  # the same object carry() builds; its own rms() and peak() results are kept
        def rms(self):
            value = super().rms()
            captured["rms"] = dict(value)
            return value

        def peak(self):
            value = super().peak()
            captured["peak"] = dict(value)
            return value

    we.Torques = Captured
    carries = {}
    try:
        for side in we.HANDS:
            captured.clear()
            failures, summary = we.carry(policy, side=side)
            carries[side] = {
                "kg": we.CARRY_KG,
                "seconds": 20.0,
                "speed": we.LONG_SPEED,
                "failures": [_scrub(f) for f in failures],
                "summary": _scrub(summary),
                "rms": captured.get("rms"),
                "peak": captured.get("peak"),
            }
    finally:
        we.Torques = original
    C.assert_all_from_anchor()
    return {"trained_model_drift": drift, "run": run, "carry": carries}


def job_clock() -> dict:
    we = C.anchor_import("tools.walk_eval")
    runs = we.clock_runs(we.DEFAULT_POLICY)
    C.assert_all_from_anchor()
    return {"clock_runs": [_endurance(r, we) for r in runs], "clock_rest_s": we.CLOCK_REST}


def job_gate() -> dict:
    we = C.anchor_import("tools.walk_eval")
    original = we.paced_laps
    rests: list[float] = []

    def paced(policy_path, *args, **kwargs):  # gate_runs drops the rest it was given; keep it as it returns
        rest, record = original(policy_path, *args, **kwargs)
        rests.append(rest)
        return rest, record

    we.paced_laps = paced
    try:
        runs = we.gate_runs(we.DEFAULT_POLICY)
    finally:
        we.paced_laps = original
    C.assert_all_from_anchor()
    return {"gate_runs": [_endurance(r, we) for r in runs], "paced_rest_s": rests[0] if rests else None}


def job_torque() -> dict:
    tc = C.anchor_import("tools.torque_check")
    scenario = next(s for s in tc.SCENARIOS if s.name == CARRY_RIGHT_STANCE)
    out = {"scenario": scenario.name, "duty": scenario.duty, "stance": list(scenario.stance)}
    for label, kg in (("payload_0_5_kg", scenario.payload_kg), ("payload_0_3_kg", 0.3)):
        model, torque, _ = tc._solve(dataclasses.replace(scenario, payload_kg=kg), False)
        static = abs(float(torque[model.joint("right_hip_roll").dofadr[0]]))
        out[label] = {
            "payload_kg": kg,
            "robot_mass_kg": float(sum(model.body_mass)),
            "right_hip_roll_static_Nm": static,
            "right_hip_roll_cyclic_Nm": static * scenario.duty**0.5,
        }
    spec = C.anchor_import("spec.robot")
    hip = spec.JOINT_BY_NAME["right_hip_roll"]
    actuator = hip.actuator
    out["right_hip_roll"] = {
        "code": hip.code,
        "model": actuator.model,
        "rated_Nm": actuator.rated_torque,
        "stall_Nm": actuator.stall_torque,
        "limit_cyclic_Nm": min(actuator.rated_torque / tc.SUSTAINED_MARGIN, actuator.stall_torque),
        "sustained_margin": tc.SUSTAINED_MARGIN,
    }
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = tc.run(False)
    text = _scrub(buffer.getvalue())
    rows = {}
    pattern = re.compile(r"^(\S+)\s+(\S+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(ok|FAIL)$")
    for line in text.splitlines():
        match = pattern.match(line.strip())
        if match:
            name, model_name, *numbers, verdict = match.groups()
            held, held_limit, cyclic, cyclic_limit, transient, transient_limit = map(float, numbers)
            rows[name] = {
                "model": model_name,
                "held": held,
                "held_limit": held_limit,
                "cyclic": cyclic,
                "cyclic_limit": cyclic_limit,
                "transient": transient,
                "transient_limit": transient_limit,
                "verdict": verdict,
            }
    out["run_exit_code"] = code
    out["table"] = rows
    out["failing_rows"] = sorted(name for name, row in rows.items() if row["verdict"] == "FAIL")
    out["stdout"] = text
    C.assert_all_from_anchor()
    return out


def _versions() -> dict:
    import mujoco
    import numpy
    import onnxruntime

    return {
        "python": platform.python_version(),
        "mujoco": mujoco.__version__,
        "onnxruntime": onnxruntime.__version__,
        "numpy": numpy.__version__,
        "platform": f"{platform.system()} {platform.machine()}",
    }


def _run_job(name: str) -> dict:
    C.use_anchor()
    return {"short": job_short, "clock": job_clock, "gate": job_gate, "torque": job_torque}[name]()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--job", choices=JOBS)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.job:
        data = C.finite_or_tag(_run_job(args.job))
        text = json.dumps(data, indent=1, allow_nan=False, ensure_ascii=False)
        if args.out:
            args.out.write_text(text + "\n", encoding="utf-8")
        else:
            print(text)
        return 0
    tree = C.anchor_tree()  # exported once, shared with the children through P07_ANCHOR_TREE
    env = dict(os.environ, P07_ANCHOR_TREE=str(tree), PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="p07_t1_") as scratch:
        procs = {}
        started = time.monotonic()
        for name in ("clock", "gate", "short", "torque"):
            out = Path(scratch) / f"{name}.json"
            procs[name] = (
                subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "--job", name, "--out", str(out)],
                                 env=env, cwd=str(C.PAPER)),
                out,
            )
        parts = {}
        for name, (proc, out) in procs.items():
            if proc.wait() != 0:
                raise SystemExit(f"job {name} failed with exit code {proc.returncode}")
            parts[name] = json.loads(out.read_text(encoding="utf-8"))
            print(f"job {name} done after {time.monotonic() - started:.0f} s", file=sys.stderr)
    header = {
        "provenance": "T1: simulation rerun (MuJoCo) of the anchor's own functions; no hardware",
        "repository": "tk1",
        "commit": C.ANCHOR,
        "policy": {"path": "assets/policies/walk.onnx", "sha256": C.PINNED["assets/policies/walk.onnx"]},
        "command": "python -B figures/dump_walk_eval_t1.py",
        "versions": _versions(),
    }
    walk = dict(header)
    walk["functions"] = {
        "run": "tools.walk_eval.run(DEFAULT_POLICY, 40.0)",
        "carry": "tools.walk_eval.carry(DEFAULT_POLICY, side) for side in HANDS",
        "clock_runs": "tools.walk_eval.clock_runs(DEFAULT_POLICY)",
        "gate_runs": "tools.walk_eval.gate_runs(DEFAULT_POLICY)",
    }
    walk.update(parts["short"])
    walk.update(parts["clock"])
    walk.update(parts["gate"])
    torque = dict(header)
    torque["provenance"] = "T1: static solve of tools/torque_check.py at the anchor (CAD inertias); no hardware"
    torque["command"] = header["command"]
    torque.update(parts["torque"])
    C.write_json(C.RAW / "walk_eval_T1.json", walk)
    C.write_json(C.RAW / "torque_check_T1.json", torque)
    print(f"wrote {C.paper_rel(C.RAW / 'walk_eval_T1.json')} and {C.paper_rel(C.RAW / 'torque_check_T1.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
