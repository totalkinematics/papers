#!/usr/bin/env python3
"""fig10 data: a fresh run of dog1's committed locomotion check, logged per step.

Usage (always on a clean export of the pinned commit, never on a working tree):

    git -C <dog1 checkout> archive 3b88c5e | tar -x -C <export>
    python figures/src/fig10_run.py <export>                       # committed 7.53 kg model
    python figures/src/fig10_run.py <export> --mass-total-kg 8.94  # scratch CAD-mass override

What it does

1. Runs the committed check unmodified: ``sim/dog1_sim.py`` ``run(15000, 500.0,
   headless=True)``, the same call ``--headless`` makes.
2. Runs a copy of that loop that differs only by reading simulator state into a
   log after each step (no extra physics call, no reordering).
3. Equality gate: the two summaries must agree exactly, key by key. If they do
   not, nothing is written and the script exits non-zero.

``--mass-total-kg`` raises ``cad.parameters.MASS_TOTAL_TARGET`` in this process
only, so ``sim/model.py masses()`` returns the requested total. ``masses()``
assigns the remainder to the torso core, so the extra mass lands there. The
firmware library is compiled from the files on disk and is unaffected (the target
is read only by ``sim/model.py``). This is a scratch override, not committed.

Outputs in figures/data/: ``fig10_run_<tag>.csv`` (one row per 10 ms of walking)
and ``fig10_run_<tag>.json`` (summary, checks, gate result, tool versions).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import subprocess
import sys
from pathlib import Path

import numpy as np

FIG_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = FIG_DIR / "data"
SUMMARY_KEYS = ("steps", "timestep_s", "walk_time_s", "command_vx_mm_s", "distance_mm", "lateral_mm",
                "speed_mm_s", "max_tilt_deg", "max_tilt3d_deg", "min_clearance_mm",
                "min_core_floor_clearance_mm", "final_yaw_deg", "rejected_targets", "fell")


def instrumented_run(S, M, fw, mujoco, steps, vx):
    """sim/dog1_sim.py run() statement for statement, plus logging (marked LOG)."""
    model = M.load()
    data = mujoco.MjData(model)
    M.reset_stand(model, data)
    ctl = S.Controller(model, data)
    hull = {model.geom(n).id for n in S.HULL}
    floor = model.geom("floor").id
    for _ in range(int(round(S.SETTLE_S / ctl.dt))):
        ctl.step()
    x0 = data.qpos[0:2].copy()
    yaw0 = S.yaw_of(data.qpos[3:7])
    heading = np.array([math.cos(yaw0), math.sin(yaw0)])
    max_tilt, max_tilt3d, min_clear, min_core, fell, done = 0.0, 0.0, math.inf, math.inf, None, 0
    # LOG: handles and the per-window accumulators (read-only access to model/data).
    foot = [model.geom(f"{leg}_foot").id for leg in M.LEGS]
    r_foot = float(model.geom_size[foot[0]][0])
    act = {j: [M.ctrl_index(model, leg, j) for leg in M.LEGS] for j in M.JOINTS}
    rows, win = [], None
    for k in range(steps):
        wz = -S.HEADING_GAIN * S.wrap(S.yaw_of(data.qpos[3:7]) - yaw0)
        ctl.step(vx, 0.0, wz, True)
        done = k + 1
        roll, pitch = M.roll_pitch(data.qpos[3:7])
        tilt_axis_deg = math.degrees(max(abs(roll), abs(pitch)))
        tilt3d_deg = math.degrees(fw.body_tilt_rad(True, roll, -pitch))
        max_tilt = max(max_tilt, tilt_axis_deg)
        if math.isfinite(tilt3d_deg):
            max_tilt3d = max(max_tilt3d, tilt3d_deg)
        clear = core = float("nan")  # LOG
        if k % 10 == 0:
            clear = S.hull_clearance_mm(model, data, hull)  # LOG: same call run() makes
            core = S.hull_clearance_mm(model, data, [model.geom("core").id])
            min_clear = min(min_clear, clear)
            min_core = min(min_core, core)
            if S.hull_on_floor(data, hull, floor):
                fell = f"torso hull touched the floor at t = {done * ctl.dt:.2f} s"
        if S.torso_fell(roll, pitch, float(data.qpos[2])):
            fell = f"torso tipped or dropped at t = {done * ctl.dt:.2f} s"
        # ---- LOG only: read state, never write it ----
        if k % 10 == 0:
            win = {"t_s": done * ctl.dt, "hull": clear, "core": core,
                   "tau": {j: 0.0 for j in M.JOINTS}, "touch": [0] * 4, "swing": [0] * 4,
                   "foot_max": [-math.inf] * 4, "tilt_max": 0.0}
        forces = np.abs(np.asarray(data.actuator_force, dtype=float))
        for j in M.JOINTS:
            win["tau"][j] = max(win["tau"][j], float(forces[act[j]].max()))
        for i, leg in enumerate(M.LEGS):
            win["touch"][i] |= int(float(data.sensor(f"{leg}_touch").data[0]) > 0.0)
            win["swing"][i] |= int(ctl.gait.in_swing(i))
            win["foot_max"][i] = max(win["foot_max"][i], (float(data.geom_xpos[foot[i]][2]) - r_foot) / 0.001)
        win["tilt_max"] = max(win["tilt_max"], tilt_axis_deg)
        if k % 10 == 9 or fell or k == steps - 1:
            disp = data.qpos[0:2] - x0
            rows.append({
                "t_s": round(win["t_s"], 6),
                "t_end_s": round(done * ctl.dt, 6),
                "distance_mm": float(heading @ disp) / 0.001,
                "lateral_mm": float(np.array([-heading[1], heading[0]]) @ disp) / 0.001,
                "roll_deg": math.degrees(roll),
                "pitch_deg": math.degrees(pitch),
                "tilt_axis_max_deg": win["tilt_max"],
                "hull_clearance_mm": win["hull"],
                "core_clearance_mm": win["core"],
                **{f"tau_{j}_peak_nm": win["tau"][j] for j in M.JOINTS},
                **{f"foot_{leg}_max_mm": win["foot_max"][i] for i, leg in enumerate(M.LEGS)},
                **{f"swing_{leg}": win["swing"][i] for i, leg in enumerate(M.LEGS)},
                **{f"touch_{leg}": win["touch"][i] for i, leg in enumerate(M.LEGS)},
            })
        # ---- end LOG ----
        if fell:
            break
    walk_s = done * ctl.dt
    disp = data.qpos[0:2] - x0
    dist = float(heading @ disp) / S.MM
    summary = {
        "steps": done,
        "timestep_s": ctl.dt,
        "walk_time_s": walk_s,
        "command_vx_mm_s": vx,
        "distance_mm": dist,
        "lateral_mm": float(np.array([-heading[1], heading[0]]) @ disp) / S.MM,
        "speed_mm_s": dist / walk_s if walk_s > 0 else 0.0,
        "max_tilt_deg": max_tilt,
        "max_tilt3d_deg": max_tilt3d,
        "min_clearance_mm": min_clear,
        "min_core_floor_clearance_mm": min_core,
        "final_yaw_deg": math.degrees(S.wrap(S.yaw_of(data.qpos[3:7]) - yaw0)),
        "rejected_targets": ctl.rejected,
        "fell": fell,
    }
    extra = {"r_foot_mm": r_foot / 0.001, "model_mass_kg": float(model.body_mass.sum()),
             "torque_limit_nm": float(model.actuator_forcerange[0][1])}
    return summary, rows, extra


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("export", type=Path, help="clean git archive of the pinned commit")
    ap.add_argument("--mass-total-kg", type=float, default=None,
                    help="scratch override of the simulated total mass (kg)")
    ap.add_argument("--steps", type=int, default=None)
    args = ap.parse_args(argv)
    root = args.export.resolve()
    sys.path.insert(0, str(root))
    import mujoco  # noqa: E402

    from cad import parameters as P  # noqa: E402
    from sim import dog1_sim as S  # noqa: E402
    from sim import firmware_lib as fw  # noqa: E402
    from sim import model as M  # noqa: E402

    committed_total = M.masses()["total"]
    tag = "committed"
    if args.mass_total_kg is not None:
        P.MASS_TOTAL_TARGET += args.mass_total_kg - committed_total
        tag = "mass%.2fkg" % args.mass_total_kg
        if abs(M.masses()["total"] - args.mass_total_kg) > 1e-9:
            raise SystemExit("mass override failed")
    steps = args.steps or S.DEFAULT_STEPS
    vx = S.DEFAULT_VX

    ref = S.run(steps, vx, True)  # unmodified committed loop
    ref_checks = S.evaluate(ref)
    summary, rows, extra = instrumented_run(S, M, fw, mujoco, steps, vx)
    gate = {k: (ref[k] == summary[k]) for k in SUMMARY_KEYS}
    if not all(gate.values()):
        bad = {k: (ref[k], summary[k]) for k, ok in gate.items() if not ok}
        print("EQUALITY GATE FAILED:", bad)
        return 2

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = DATA_DIR / f"fig10_run_{tag}.csv"
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    lib = fw.build()
    meta = {
        "what": "fresh run of the committed headless locomotion check (sim/dog1_sim.py run(), "
                "15000 x 1 ms steps at vx = 500 mm/s) with per-step logging",
        "pin": "3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a",
        "variant": tag,
        "mass_override": None if args.mass_total_kg is None else {
            "parameter": "cad/parameters.py MASS_TOTAL_TARGET (in-process only)",
            "committed_total_kg": committed_total,
            "override_total_kg": args.mass_total_kg,
            "mass_lands_on": "torso core (sim/model.py masses() assigns the remainder to the core)",
            "committed": False,
        },
        "equality_gate": {"passed": True, "keys": list(SUMMARY_KEYS),
                          "rule": "unmodified run() summary == instrumented summary, exact"},
        "summary": summary,
        "checks": {k: bool(v) for k, v in ref_checks.items()},
        "criteria": S.CRITERIA,
        "extra": extra,
        "csv": csv_path.name,
        "csv_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
        "csv_rows": len(rows),
        "csv_row_period_ms": 10,
        "firmware_library_sha256": hashlib.sha256(Path(lib).read_bytes()).hexdigest(),
        "firmware_library_build": "sim/firmware_lib.py build() inside the export (sim/.build/)",
        "tools": {"python": platform.python_version(), "mujoco": mujoco.__version__,
                  "numpy": np.__version__, "platform": platform.platform(terse=True),
                  "cxx": subprocess.run(["c++", "--version"], capture_output=True, text=True)
                  .stdout.splitlines()[0]},
        "wall_time_s_unmodified_run": ref["wall_time_s"],
    }
    (DATA_DIR / f"fig10_run_{tag}.json").write_text(json.dumps(meta, indent=2) + "\n")
    for k in SUMMARY_KEYS:
        print(f"{k}: {summary[k]}")
    for k, v in ref_checks.items():
        print(f"check {k}: {'pass' if v else 'FAIL'}")
    print("gate: passed; wrote", csv_path.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
