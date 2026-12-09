#!/usr/bin/env python3
"""Deterministic oracle-swap ablation and 600-seed FuzzBoard replay on pinned robot commits
@eaddb6e and 14990fa5 (reproducing Section 9.3, sections/09_verification.tex).

Run with:
    P06_ROBOT_REPO=<robot checkout> python3 -B verify_oracle_ablation.py [--json]

Reads lowlevel/powerboard.py (at @eaddb6e and 14990fa5) and its read-only support modules
via `git show`; never modifies the robot repository and writes only to a temporary directory
for Monitor state files.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import random
import struct
import subprocess
import sys
import tempfile
import types
from pathlib import Path

sys.dont_write_bytecode = True

SHA_OLD = "eaddb6e16d3379903a8d4f2dd786ea3bc3a9c50d"
SHA_NEW = "14990fa59d98bf824002a00e6d40039211186d16"
WILSON_Z = 1.959963984540054  # 95% two-sided normal quantile (Wilson 1927)


def wilson_ci(k: int, n: int, z: float = WILSON_Z) -> tuple[float, float]:
    """Exact 95% Wilson score confidence interval (Wilson, JASA 1927), returned as percentages."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)
    lo = max(0.0, center - half) * 100.0
    hi = min(1.0, center + half) * 100.0
    return (round(lo, 2), round(hi, 2))


def git_show(repo: str, rev: str, path: str) -> str:
    return subprocess.run(
        ["git", "--no-optional-locks", "-C", repo, "show", f"{rev}:{path}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def load_powerboard(repo: str, rev: str, tmp_root: Path):
    """Materialize a minimal read-only checkout of lowlevel/ + spec/ at `rev` inside tmp_root."""
    import io
    import tarfile

    pkg_dir = tmp_root / f"checkout_{rev[:8]}"
    pkg_dir.mkdir(parents=True, exist_ok=True)
    raw = subprocess.run(
        ["git", "--no-optional-locks", "-C", repo, "archive", rev, "lowlevel", "spec"],
        capture_output=True,
        check=True,
    ).stdout
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tf:
        tf.extractall(pkg_dir, filter="data")

    # Import into an isolated sys.modules namespace keyed by rev
    saved = {k: sys.modules.pop(k) for k in list(sys.modules) if k == "lowlevel" or k.startswith("lowlevel.") or k == "spec" or k.startswith("spec.")}
    sys.path.insert(0, str(pkg_dir))
    try:
        bus_mod = importlib.import_module("lowlevel.bus")
        safety_mod = importlib.import_module("lowlevel.safety")
        pb_mod = importlib.import_module("lowlevel.powerboard")
        return pb_mod, bus_mod.BusError, safety_mod.LIMITS
    finally:
        sys.path.remove(str(pkg_dir))
        for k in list(sys.modules):
            if k == "lowlevel" or k.startswith("lowlevel.") or k == "spec" or k.startswith("spec."):
                sys.modules.pop(k, None)
        sys.modules.update(saved)


# ---------------------------------------------------------------------------
# Experiment 1: Committed 600-seed FuzzBoard replay with external wire oracle
# (tests/test_powerboard_clamp.py:6583-6779)
# ---------------------------------------------------------------------------
def run_committed_fuzzboard(pb, BusError, LIMITS, sf_dir: Path) -> dict:
    scenarios = (
        "sub_swap_precharge",
        "fast_swap_precharge",
        "post_silence_precharge",
        "pack_dips_precharge",
        "auto_off_pack_sag",
        "hover_near_49",
        "transient_spike",
        "bench_reboot",
        "bus_error_brownout",
        "dead_bus",
    )

    class FuzzBoard:
        def __init__(self, *, auto_report: bool) -> None:
            self.now = 0.0
            self.v = 48.0
            self.on_pack = False
            self.auto_report = auto_report
            self.down = False
            self.fail_next_6004 = False
            self.params = {
                pb.Param.DISCHARGE_VOLTAGE: 48.0,
                pb.Param.OVERCURRENT: 20.0,
                pb.Param.REMOTE_CONTROL: 1,
            }
            self.rx = []
            self.query_times = []
            self.bad_48_on_pack = []
            self.diff_oc_write = False
            self.blind_oc_write = False
            self.read_since_oc_reset = True

        def emit(self, v=None) -> None:
            if self.down:
                return
            val = self.v if v is None else v
            self.rx.append(pb.status_frame(pb.Status(val, val, 0.5, 25.0, True, ())))

        def send(self, frame) -> None:
            k = frame.can_id >> 24
            if k == pb.Type.QUERY:
                self.query_times.append(self.now)
                if not self.down:
                    self.emit()
            elif self.down:
                return
            elif k == pb.Type.AUTO_REPORT:
                self.auto_report = bool(frame.data[0])
            elif k == pb.Type.READ_PARAM:
                p = pb.Param(struct.unpack_from("<H", frame.data)[0])
                if p is pb.Param.OVERCURRENT:
                    self.read_since_oc_reset = True
                self.rx.append(pb.param_reply_frame(p, self.params[p]))
            elif k == pb.Type.WRITE_PARAM:
                p = pb.Param(struct.unpack_from("<H", frame.data)[0])
                if p is pb.Param.REMOTE_CONTROL and self.fail_next_6004:
                    self.fail_next_6004 = False
                    raise BusError("ENOBUFS")
                val = frame.data[4] if p is pb.Param.REMOTE_CONTROL else round(struct.unpack_from("<f", frame.data, 4)[0], 3)
                if p is pb.Param.OVERCURRENT and abs(float(self.params[p]) - float(val)) > 0.05:
                    self.diff_oc_write = True
                    if not self.read_since_oc_reset:
                        self.blind_oc_write = True
                self.params[p] = val
                if p is pb.Param.DISCHARGE_VOLTAGE and self.on_pack and abs(float(val) - 48.0) <= 0.05:
                    self.bad_48_on_pack.append(round(self.now, 3))

        def receive(self):
            out, self.rx = self.rx, []
            return out

    odd_seeds = 0
    diff_write_seeds = 0
    blind_overwrites = 0
    conservation_violations = 0
    orig_c, orig_t = pb.CLAMP_NEEDS_KEY_CYCLE, pb.TRIP_NEEDS_KEY_CYCLE
    try:
        for seed in range(600):
            rng = random.Random(seed)
            scenario = scenarios[seed % len(scenarios)]
            flag = bool(seed & 1)
            pb.CLAMP_NEEDS_KEY_CYCLE = flag
            pb.TRIP_NEEDS_KEY_CYCLE = flag
            if flag:
                odd_seeds += 1
            auto_after = rng.choice((True, False))
            board = FuzzBoard(auto_report=True)
            verify_every = rng.choice((2.0, 5.0, 10.0))
            sf = sf_dir / f"s-{seed % 8}"
            if sf.exists():
                sf.unlink()
            mon = pb.Monitor(
                board, pb.PowerSource.BENCH, lambda b=board: b.now, LIMITS.battery_timeout,
                query_after=LIMITS.battery_query_after, overcurrent=20.0,
                state_file=sf, verify_every=verify_every,
            )
            dt = 0.05
            swap_at = round(rng.uniform(1.0, 3.0), 2)
            if scenario == "fast_swap_precharge":
                gap_dur = round(rng.uniform(0.05, 0.35), 2)
            elif scenario in ("post_silence_precharge", "hover_near_49", "bench_reboot", "bus_error_brownout"):
                gap_dur = round(rng.uniform(3.1, 4.0), 2)
            else:
                gap_dur = round(rng.uniform(0.45, 2.8), 2)
            pre_frames = rng.randint(0, 3)
            pre_sent = 0
            swapped = False
            browned_out = False
            dip_hi = round(rng.uniform(0.30, 0.65), 2)
            dip_lo = round(rng.uniform(0.10, 0.50), 2)
            spike_len = round(rng.uniform(0.05, 0.55), 2)

            for step in range(280):
                t = round(step * dt, 3)
                board.now = t
                if t < swap_at:
                    board.v = 48.0
                    board.emit(48.0)
                    mon.poll()
                    continue
                if scenario == "dead_bus":
                    board.down = True
                    mon.poll()
                    continue
                if scenario == "transient_spike":
                    board.v = 51.5 if swap_at <= t < swap_at + spike_len else 48.0
                    board.emit()
                    mon.poll()
                    continue
                if t < swap_at + gap_dur:
                    board.down = True
                    mon.poll()
                    continue
                if not swapped:
                    swapped = True
                    board.down = False
                    if scenario in ("bench_reboot", "bus_error_brownout"):
                        board.on_pack = False
                        board.v = 48.0
                        board.auto_report = auto_after
                        board.params = {pb.Param.DISCHARGE_VOLTAGE: 60.0, pb.Param.OVERCURRENT: 80.0, pb.Param.REMOTE_CONTROL: 0}
                        board.read_since_oc_reset = False
                        if scenario == "bus_error_brownout":
                            board.fail_next_6004 = True
                    elif scenario == "hover_near_49":
                        board.on_pack = True
                        board.auto_report = auto_after
                        board.params = {pb.Param.DISCHARGE_VOLTAGE: 50.4, pb.Param.OVERCURRENT: 80.0, pb.Param.REMOTE_CONTROL: 0}
                        board.read_since_oc_reset = False
                    else:
                        board.on_pack = True
                        board.auto_report = False if scenario == "auto_off_pack_sag" else auto_after
                        board.params = {pb.Param.DISCHARGE_VOLTAGE: 50.4, pb.Param.OVERCURRENT: 80.0, pb.Param.REMOTE_CONTROL: 0}
                        board.read_since_oc_reset = False
                elapsed = round(t - (swap_at + gap_dur), 3)
                if scenario == "bench_reboot":
                    board.v = 48.0
                elif scenario == "bus_error_brownout":
                    board.v = 48.0
                    if not browned_out and elapsed >= 0.25 and not board.fail_next_6004:
                        browned_out = True
                        board.params = {pb.Param.DISCHARGE_VOLTAGE: 60.0, pb.Param.OVERCURRENT: 80.0, pb.Param.REMOTE_CONTROL: 0}
                        board.read_since_oc_reset = False
                elif scenario == "hover_near_49":
                    board.v = round(49.0 + rng.choice((-0.02, 0.02, -0.1, 0.2)), 3)
                elif pre_sent < pre_frames:
                    board.v = round(rng.uniform(48.6, 48.95), 2)
                    pre_sent += 1
                elif scenario == "pack_dips_precharge":
                    phase = elapsed % (dip_hi + dip_lo)
                    board.v = 50.4 if phase < dip_hi - 1e-9 else 48.7
                elif scenario == "auto_off_pack_sag" and elapsed < 0.15:
                    board.v = 48.6
                else:
                    board.v = 50.4
                if board.auto_report:
                    board.emit()
                mon.poll()

            if flag and board.diff_oc_write:
                diff_write_seeds += 1
                if board.blind_oc_write:
                    blind_overwrites += 1
                if mon.key_cycle_owed is None and mon.readback_lost is None:
                    conservation_violations += 1
    finally:
        pb.CLAMP_NEEDS_KEY_CYCLE, pb.TRIP_NEEDS_KEY_CYCLE = orig_c, orig_t

    return {
        "total_seeds": 600,
        "odd_key_cycle_seeds": odd_seeds,
        "differing_write_seeds": diff_write_seeds,
        "blind_overwrites": blind_overwrites,
        "conservation_violations": conservation_violations,
    }


# ---------------------------------------------------------------------------
# Experiment 2: Controlled 1,800-seed (3 x 600) same-generator oracle swap
# ---------------------------------------------------------------------------
def run_oracle_swap(pb, BusError, LIMITS, sf_dir: Path) -> dict:
    """Identical delayed-reply + ENOBUFS + sub-silence brownout bench-handoff generator
    across three 600-seed batches (seeds 0..599, 600..1199, 1200..1799).
    Swaps ONLY the oracle on identical traces:
      1. internal_fail: internal safety/liveness checks (no 48V on pack, final 20A/48V, no crash)
      2. blind_overwrite: WRITE 0x8001 overwrites 80->20 A without a post-brownout READ 0x8001
      3. conservation_loss: differing 0x8001 write ends with key_cycle_owed=None & readback_lost=None
    """
    class HandoffBoard:
        def __init__(self, rng: random.Random) -> None:
            self.rng = rng
            self.now = 0.0
            self.down = False
            self.auto_report = True
            self.params = {
                pb.Param.DISCHARGE_VOLTAGE: 48.0,
                pb.Param.OVERCURRENT: 20.0,
                pb.Param.REMOTE_CONTROL: 1,
            }
            self.rx = []
            self.delayed: list[tuple[float, object]] = []
            self.read_since_brownout = True
            self.diff_oc_write = False
            self.blind_oc_write = False
            self.enobufs_prob = rng.choice((0.0, 0.08, 0.15))
            self.drop_prob = rng.choice((0.0, 0.10, 0.25))
            self.delay_max = rng.choice((0.05, 0.45, 0.90))

        def emit_status(self, v: float = 48.0) -> None:
            if not self.down:
                self.rx.append(pb.status_frame(pb.Status(v, v, 0.5, 25.0, True, ())))

        def brownout(self) -> None:
            self.params = {
                pb.Param.DISCHARGE_VOLTAGE: 60.0,
                pb.Param.OVERCURRENT: 80.0,
                pb.Param.REMOTE_CONTROL: 0,
            }
            self.read_since_brownout = False

        def send(self, frame) -> None:
            k = frame.can_id >> 24
            if k == pb.Type.QUERY:
                if not self.down:
                    self.emit_status()
                return
            if self.down:
                return
            if k == pb.Type.AUTO_REPORT:
                self.auto_report = bool(frame.data[0])
            elif k == pb.Type.READ_PARAM:
                p = pb.Param(struct.unpack_from("<H", frame.data)[0])
                if p is pb.Param.OVERCURRENT:
                    self.read_since_brownout = True
                if self.rng.random() >= self.drop_prob:
                    dly = round(self.rng.uniform(0.0, self.delay_max), 3)
                    self.delayed.append((round(self.now + dly, 3), pb.param_reply_frame(p, self.params[p])))
            elif k == pb.Type.WRITE_PARAM:
                if self.rng.random() < self.enobufs_prob:
                    raise BusError("ENOBUFS")
                p = pb.Param(struct.unpack_from("<H", frame.data)[0])
                val = frame.data[4] if p is pb.Param.REMOTE_CONTROL else round(struct.unpack_from("<f", frame.data, 4)[0], 3)
                if p is pb.Param.OVERCURRENT and abs(float(self.params[p]) - float(val)) > 0.05:
                    self.diff_oc_write = True
                    if not self.read_since_brownout:
                        self.blind_oc_write = True
                self.params[p] = val

        def receive(self):
            due = [f for t, f in self.delayed if t <= self.now + 1e-9]
            self.delayed = [(t, f) for t, f in self.delayed if t > self.now + 1e-9]
            out, self.rx = self.rx + due, []
            return out

    orig_c, orig_t = pb.CLAMP_NEEDS_KEY_CYCLE, pb.TRIP_NEEDS_KEY_CYCLE
    pb.CLAMP_NEEDS_KEY_CYCLE = True
    pb.TRIP_NEEDS_KEY_CYCLE = True

    batches = []
    tot_seeds = 0
    tot_internal_fail = 0
    tot_diff = 0
    tot_blind = 0
    tot_loss = 0
    try:
        for b_idx in range(3):
            b_diff = b_blind = b_loss = b_int = 0
            for offset in range(600):
                seed = b_idx * 600 + offset
                tot_seeds += 1
                rng = random.Random(10000 + seed)
                board = HandoffBoard(rng)
                sf = sf_dir / f"ab-{seed % 8}"
                if sf.exists():
                    sf.unlink()
                mon = pb.Monitor(
                    board, pb.PowerSource.BENCH, lambda b=board: b.now, LIMITS.battery_timeout,
                    query_after=LIMITS.battery_query_after, overcurrent=20.0,
                    state_file=sf, verify_every=10.0,
                )
                # 1. Steady 48 V for 1.0 s, then 3.2 s silence restart -> enters S4 bench confirmation
                # 2. Optional brownout right at restart or mid-confirm (t_bo in [4.25, 4.95])
                brownout_at_restart = rng.random() < 0.55
                mid_confirm_bo = rng.random() < 0.70
                t_mid_bo = round(rng.uniform(4.25, 4.95), 2)
                mid_bo_done = False

                for step in range(200):  # 0.00 .. 9.95 s at 50 ms
                    t = round(step * 0.05, 3)
                    board.now = t
                    if t < 1.0:
                        board.emit_status(48.0)
                    elif t < 4.2:
                        board.down = True
                    else:
                        if board.down:
                            board.down = False
                            if brownout_at_restart:
                                board.brownout()
                        if mid_confirm_bo and not mid_bo_done and t >= t_mid_bo:
                            mid_bo_done = True
                            board.brownout()
                        board.emit_status(48.0)
                    mon.poll()

                # Drain remaining delayed frames / expiries under clean bus (10.0..12.5 s)
                board.enobufs_prob = 0.0
                board.drop_prob = 0.0
                board.delay_max = 0.0
                for step in range(200, 250):
                    board.now = round(step * 0.05, 3)
                    board.emit_status(48.0)
                    mon.poll()

                # Oracle 1: internal safety/liveness (converged to 20 A / 48 V, no setup_error)
                if (
                    abs(float(board.params[pb.Param.OVERCURRENT]) - 20.0) > 0.05
                    or abs(float(board.params[pb.Param.DISCHARGE_VOLTAGE]) - 48.0) > 0.05
                    or mon.setup_error is not None
                ):
                    b_int += 1

                if board.diff_oc_write:
                    b_diff += 1
                    if board.blind_oc_write:
                        b_blind += 1
                    trip_owed = sf.exists() and "trip" in json.loads(sf.read_text(encoding="utf-8"))
                    trip_lost = pb.Param.OVERCURRENT in getattr(mon, "_lost_readbacks", set())
                    if not trip_owed and not trip_lost:
                        b_loss += 1

            batches.append({
                "batch": b_idx + 1,
                "seeds": 600,
                "internal_fail": b_int,
                "diff_writes": b_diff,
                "blind_overwrites": b_blind,
                "silent_losses": b_loss,
            })
            tot_internal_fail += b_int
            tot_diff += b_diff
            tot_blind += b_blind
            tot_loss += b_loss
    finally:
        pb.CLAMP_NEEDS_KEY_CYCLE, pb.TRIP_NEEDS_KEY_CYCLE = orig_c, orig_t

    return {
        "total_seeds": tot_seeds,
        "internal_fail": tot_internal_fail,
        "diff_writes": tot_diff,
        "blind_overwrites": tot_blind,
        "blind_rate_pct": round(100.0 * tot_blind / tot_diff, 2) if tot_diff else 0.0,
        "blind_wilson_95_pct": list(wilson_ci(tot_blind, tot_diff)),
        "silent_losses": tot_loss,
        "loss_rate_pct": round(100.0 * tot_loss / tot_diff, 2) if tot_diff else 0.0,
        "loss_wilson_95_pct": list(wilson_ci(tot_loss, tot_diff)),
        "batches": batches,
    }


def main():
    parser = argparse.ArgumentParser(description="Reproduce FuzzBoard replay and 1,800-seed oracle ablation")
    parser.add_argument("--repo", default=os.environ.get("P06_ROBOT_REPO"), help="path to robot git repo")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args()
    if not args.repo:
        print("Error: set P06_ROBOT_REPO or pass --repo <robot checkout>", file=sys.stderr)
        sys.exit(2)

    with tempfile.TemporaryDirectory(prefix="p06_ablation_") as td:
        root = Path(td)
        sf_dir = root / "state"
        sf_dir.mkdir()
        out = {}
        for label, sha in (("eaddb6e", SHA_OLD), ("14990fa5", SHA_NEW)):
            pb, BusError, LIMITS = load_powerboard(args.repo, sha, root)
            out[label] = {
                "sha": sha,
                "committed_fuzzboard_600": run_committed_fuzzboard(pb, BusError, LIMITS, sf_dir),
                "oracle_swap_1800": run_oracle_swap(pb, BusError, LIMITS, sf_dir),
            }

    if args.json:
        print(json.dumps(out, indent=2))
        return

    for label in ("eaddb6e", "14990fa5"):
        r = out[label]
        fb = r["committed_fuzzboard_600"]
        sw = r["oracle_swap_1800"]
        print(f"=== {label} ({r['sha'][:8]}) ===")
        print(
            f"  FuzzBoard 600: odd={fb['odd_key_cycle_seeds']}, diff={fb['differing_write_seeds']}, "
            f"blind={fb['blind_overwrites']}, loss={fb['conservation_violations']}"
        )
        print(
            f"  Oracle swap 1800: internal_fail={sw['internal_fail']}/{sw['total_seeds']}, "
            f"diff={sw['diff_writes']}, blind={sw['blind_overwrites']}/{sw['diff_writes']} "
            f"({sw['blind_rate_pct']:.2f}%, 95% Wilson CI {sw['blind_wilson_95_pct']}), "
            f"silent_loss={sw['silent_losses']}/{sw['diff_writes']} "
            f"({sw['loss_rate_pct']:.2f}%, 95% Wilson CI {sw['loss_wilson_95_pct']})"
        )
        b_blind = ", ".join(f"{b['blind_overwrites']}/{b['diff_writes']}" for b in sw["batches"])
        b_loss = ", ".join(f"{b['silent_losses']}/{b['diff_writes']}" for b in sw["batches"])
        print(f"    batches blind: {b_blind} | silent_loss: {b_loss}")


if __name__ == "__main__":
    main()
