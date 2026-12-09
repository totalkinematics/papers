"""Replay of the committed causal-acknowledgement fuzzer, with a per-step log (Figure 6).

Usage (from the paper folder)::

    python figures/src/fig06_replay.py <export>

``<export>`` is a checkout or ``git archive`` of the pinned dog1 commit
(3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a). Nothing in it is modified.

What the figure claims (Section 6): the trace is a replay of part (4) of
``tests/test_pi.py::test_r31_pi_bridge_unobserved_sticky_ack_tx_scrub_and_causal_fuzz``
(the test starts at ``tests/test_pi.py:2620``) for seeds 0 (default profile) and
10000 (saturate profile), 220 steps each, and the replay is identical to the
test run, confirmed by the final random-number-generator state.

How that claim is enforced here:

1. Verbatim check. The fuzzer block and the two allocation helpers below are
   copies of the committed test. Lines ending in ``# LOG`` were added; they only
   record values and never draw random numbers or change state. Before anything
   runs, the script re-reads ``<export>/tests/test_pi.py``, strips the ``# LOG``
   lines from its own copies and stops unless both match the test byte for byte.
2. Equality gate. The committed test is run once through pytest in this process
   with ``random.Random`` wrapped so every generator the test creates is kept.
   The test must pass. The replay then runs all 160 seeds (0-79 default,
   10000-10079 saturate); the SHA-256 of each replay generator's final state must
   equal the SHA-256 of the test's generator for the same seed, and every
   assertion of the fuzzer (S0, S1, L1) must hold in the replay as well.
3. Only after both checks pass are the per-step logs for seeds 0 and 10000
   written to ``figures/data/fig06_seed0.csv`` and ``figures/data/fig06_seed10000.csv``
   with a summary in ``figures/data/fig06_replay.json``.

Time in the CSVs is seconds since the start of a run (the fuzzer's clock starts
at 100.0 s; that offset is removed).
"""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIG_DIR = HERE.parent
DATA_DIR = FIG_DIR / "data"
PIN_FULL = "3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a"
TEST_NAME = "test_r31_pi_bridge_unobserved_sticky_ack_tx_scrub_and_causal_fuzz"
KEEP_SEEDS = (0, 10000)
ALL_SEEDS = tuple(range(0, 80)) + tuple(range(10000, 10080))
T0 = 100.0

COLUMNS = (
    "step", "t_s", "kind", "ch", "u", "cseq", "wid", "sent", "until_s", "dt_s",
    "cmd_applied_valid", "cmd_applied_u", "cmd_applied_wid",
    "sync_applied_valid", "sync_applied_u", "sync_applied_wid",
    "cmd_ack", "sync_ack", "quarantine_cmd", "quarantine_sync", "epoch",
)


def _state_hash(rng) -> str:
    return hashlib.sha256(repr(rng.getstate()).encode()).hexdigest()


class _Run:
    def __init__(self, profile: str, seed: int, keep: bool):
        self.profile, self.seed, self.keep = profile, seed, keep
        self.rows: list[dict] = []
        self.step = 0
        self.counts = {"alloc": 0, "S1": 0, "L1": 0, "telemetry": 0, "outage": 0,
                       "takeover": 0, "reopen": 0, "reboot": 0, "uplink_drop": 0}
        self._last_alloc: dict | None = None
        self.final_hash: str | None = None

    def _row(self, t, kind, **kw):
        if not self.keep:
            return None
        row = {k: "" for k in COLUMNS}
        row.update(step=self.step, t_s="%.6f" % (t - T0), kind=kind)
        row.update({k: v for k, v in kw.items() if v is not None})
        self.rows.append(row)
        return row

    # --- hooks called from the '# LOG' lines -------------------------------
    def alloc(self, t, ch, u, cseq, wid):
        self.counts["alloc"] += 1
        self._last_alloc = self._row(t, "alloc", ch=ch, u=u, cseq=cseq, wid=wid, sent="0")
        # Allocations whose uplink frame is dropped never reach sent_up().
        self.counts["uplink_drop"] += 1

    def alloc_direct(self, t, ch, u, cseq, wid):
        # Liveness phase: the test applies these sequence numbers directly.
        self.counts["alloc"] += 1
        self._row(t, "alloc", ch=ch, u=u, cseq=cseq, wid=wid, sent="direct")

    def sent_up(self, deliver_at):
        self.counts["uplink_drop"] -= 1
        if self._last_alloc is not None:
            self._last_alloc["sent"] = "1"
            self._last_alloc["until_s"] = "%.6f" % (deliver_at - T0)

    def telemetry(self, t, deliver_at):
        self.counts["telemetry"] += 1
        self._row(t, "telemetry", until_s="%.6f" % (deliver_at - T0))

    def outage(self, t, until):
        self.counts["outage"] += 1
        self._row(t, "outage", until_s="%.6f" % (until - T0))

    def event(self, t, kind):
        self.counts[kind] += 1
        self._row(t, kind)

    def check(self, t, kind, ch, pub):
        self.counts[kind] += 1
        self._row(t, kind, ch=ch, cseq=pub)

    def state(self, t, dt, br, applied, epoch):
        if self.keep:
            ca, sa = applied["cmd"], applied["sync"]
            self._row(
                t, "state" if dt is not None else "state_final",
                dt_s="" if dt is None else "%.6f" % dt,
                cmd_applied_valid=int(bool(ca[0])), cmd_applied_u=ca[1], cmd_applied_wid=ca[2],
                sync_applied_valid=int(bool(sa[0])), sync_applied_u=sa[1], sync_applied_wid=sa[2],
                cmd_ack="" if br._cmd_acked is None else br._cmd_acked,
                sync_ack="" if br._sync_acked is None else br._sync_acked,
                quarantine_cmd=len(br._stale_cmd_acks), quarantine_sync=len(br._stale_sync_acks),
                epoch=epoch,
            )
        if dt is not None:
            self.step += 1


class RunLog:
    def __init__(self, keep=KEEP_SEEDS):
        self.keep = set(keep)
        self.runs: dict[int, _Run] = {}

    def start(self, profile, seed):
        run = _Run(profile, seed, seed in self.keep)
        self.runs[seed] = run
        return run

    def finish(self, run, rng):
        run.final_hash = _state_hash(rng)


def make_allocs(Bridge):
    def alloc_cmd(br: Bridge, client_seq: int | None) -> int:
        (
            u_seq,
            br.seq,
            br._cmd_overflow_seq,
            br._cmd_overflow_at,
            br._presync_cmd_seq,
        ) = br._alloc_seq(
            br.seq,
            br._cmd_inflight,
            br._cmd_sent_at,
            br._stale_cmd_acks,
            br._last_uart_cmd_ack,
            br._cmd_overflow_seq,
            br._cmd_overflow_at,
            br._presync_cmd_seq,
            client_seq,
        )
        return u_seq

    def alloc_sync(br: Bridge, client_seq: int | None) -> int:
        (
            u_seq,
            br.sync_seq,
            br._sync_overflow_seq,
            br._sync_overflow_at,
            br._presync_sync_seq,
        ) = br._alloc_seq(
            br.sync_seq,
            br._sync_inflight,
            br._sync_sent_at,
            br._stale_sync_acks,
            br._last_uart_sync_ack,
            br._sync_overflow_seq,
            br._sync_overflow_at,
            br._presync_sync_seq,
            client_seq,
        )
        return u_seq

    return alloc_cmd, alloc_sync


def fuzz(Bridge, alloc_cmd, alloc_sync, LOG):
    import random

    # >>> FUZZER
    # --- (4) Randomized causal-ack fuzzer (default + saturate + >2 s telemetry stalls + reopens + reboots) ---
    L_MAX = 0.12
    HOLD_MAX = 0.25
    for profile, seed0, runs in (("default", 0, 80), ("saturate", 10000, 80)):
        for run_idx in range(runs):
            rng = random.Random(seed0 + run_idx)
            lg = LOG.start(profile, seed0 + run_idx)  # LOG
            now_box = [100.0]
            br = Bridge(None, None, {}, clock=lambda: now_box[0])
            epoch = 0
            next_cseq = {"cmd": 1, "sync": 1}
            wire_id = {"cmd": 0, "sync": 0}
            up_q: list[tuple[float, str, int, int, int, int | None]] = []
            teensy_rx = {"cmd": None, "sync": None}
            teensy_applied = {"cmd": (False, 0, 0), "sync": (False, 0, 0)}
            hold_until = 0.0
            cseq_wid: dict[str, dict[int, int]] = {"cmd": {}, "sync": {}}
            down_q: list[tuple[float, tuple[bool, int, int], tuple[bool, int, int]]] = []
            down_outage_until = 0.0
            last_up_deliv = 0.0
            last_down_deliv = 0.0

            def _apply_up(t_now: float) -> None:
                nonlocal hold_until
                keep = []
                for item in up_q:
                    if item[0] <= t_now:
                        _, ch, u, wid, _ep, _cs = item
                        teensy_rx[ch] = (u, wid)
                        if ch == "cmd" and rng.random() < 0.08:
                            hold_until = max(hold_until, t_now + rng.uniform(0.01, HOLD_MAX))
                    else:
                        keep.append(item)
                up_q[:] = keep
                if t_now >= hold_until:
                    for ch in ("cmd", "sync"):
                        if teensy_rx[ch] is not None:
                            u, wid = teensy_rx[ch]
                            teensy_applied[ch] = (True, u, wid)
                            teensy_rx[ch] = None

            def _deliver_down(t_now: float) -> None:
                keep = []
                for item in down_q:
                    if item[0] <= t_now:
                        _, cs_st, ss_st = item
                        br._process_telemetry_acks(cs_st[0], cs_st[1], ss_st[0], ss_st[1])
                        for ch, pub, st in (("cmd", br._cmd_acked, cs_st), ("sync", br._sync_acked, ss_st)):
                            if pub is not None:
                                assert pub in cseq_wid[ch], (
                                    f"{profile} seed={seed0+run_idx}: S1 cross-epoch {ch} ack {pub}"
                                )
                                req_wid = cseq_wid[ch][pub]
                                assert st[0] and st[2] >= req_wid, (
                                    f"{profile} seed={seed0+run_idx}: S1 fabricated {ch} ack {pub} "
                                    f"(wid {req_wid} > applied {st})"
                                )
                                lg.check(t_now, "S1", ch, pub)  # LOG
                    else:
                        keep.append(item)
                down_q[:] = keep

            for _ in range(220):
                dt = rng.choice([0.005, 0.02, 0.05, 0.25, 2.3, 6.5]) if rng.random() < 0.12 else rng.uniform(0.005, 0.04)
                now_box[0] += dt
                t_now = now_box[0]
                _apply_up(t_now)
                _deliver_down(t_now)

                action = rng.random()
                if action < (0.65 if profile == "saturate" else 0.45):
                    burst = rng.randint(1, 30) if profile == "saturate" else rng.randint(1, 3)
                    for _ in range(burst):
                        ch = "cmd" if rng.random() < 0.6 else "sync"
                        cseq = next_cseq[ch]
                        next_cseq[ch] += 1
                        wire_id[ch] += 1
                        wid = wire_id[ch]
                        u = alloc_cmd(br, cseq) if ch == "cmd" else alloc_sync(br, cseq)
                        assert 1 <= u <= 255, f"S0: invalid wire seq {u}"
                        lg.alloc(t_now, ch, u, cseq, wid)  # LOG
                        cseq_wid[ch][cseq] = wid
                        if rng.random() > 0.08:
                            last_up_deliv = max(last_up_deliv, t_now + rng.uniform(0.001, L_MAX))
                            up_q.append((last_up_deliv, ch, u, wid, epoch, cseq))
                            lg.sent_up(last_up_deliv)  # LOG
                elif action < 0.78:
                    if t_now >= down_outage_until:
                        last_down_deliv = max(last_down_deliv, t_now + rng.uniform(0.001, L_MAX))
                        down_q.append((
                            last_down_deliv,
                            teensy_applied["cmd"],
                            teensy_applied["sync"],
                        ))
                        lg.telemetry(t_now, last_down_deliv)  # LOG
                elif action < 0.85:
                    down_outage_until = t_now + rng.uniform(0.5, 7.0)
                    lg.outage(t_now, down_outage_until)  # LOG
                    down_q.clear()
                elif action < 0.91:
                    epoch += 1
                    cseq_wid = {"cmd": {}, "sync": {}}
                    next_cseq = {"cmd": 1, "sync": 1}
                    br._reset_acks(link_reset=False)
                    lg.event(t_now, "takeover")  # LOG
                elif action < 0.96:
                    epoch += 1
                    cseq_wid = {"cmd": {}, "sync": {}}
                    next_cseq = {"cmd": 1, "sync": 1}
                    down_q.clear()
                    br._reset_acks(link_reset=True)
                    lg.event(t_now, "reopen")  # LOG
                else:
                    teensy_rx = {"cmd": None, "sync": None}
                    teensy_applied = {"cmd": (False, 0, 0), "sync": (False, 0, 0)}
                    hold_until = 0.0
                    down_q.clear()
                    down_q.append((t_now + 0.01, (False, 0, 0), (False, 0, 0)))
                    lg.event(t_now, "reboot")  # LOG
                lg.state(t_now, dt, br, teensy_applied, epoch)  # LOG

            now_box[0] += L_MAX + HOLD_MAX + 0.05
            _apply_up(now_box[0])
            _deliver_down(now_box[0])
            br._process_telemetry_acks(
                teensy_applied["cmd"][0], teensy_applied["cmd"][1],
                teensy_applied["sync"][0], teensy_applied["sync"][1],
            )
            lg.state(now_box[0], None, br, teensy_applied, epoch)  # LOG
            resolved = {"cmd": False, "sync": False}
            for _ in range(3):
                now_box[0] += 0.02
                for ch in ("cmd", "sync"):
                    if resolved[ch]:
                        continue
                    cseq = next_cseq[ch]
                    next_cseq[ch] += 1
                    wire_id[ch] += 1
                    u = alloc_cmd(br, cseq) if ch == "cmd" else alloc_sync(br, cseq)
                    assert 1 <= u <= 255
                    lg.alloc_direct(now_box[0], ch, u, cseq, wire_id[ch])  # LOG
                    cseq_wid[ch][cseq] = wire_id[ch]
                    teensy_applied[ch] = (True, u, wire_id[ch])
                br._process_telemetry_acks(
                    teensy_applied["cmd"][0], teensy_applied["cmd"][1],
                    teensy_applied["sync"][0], teensy_applied["sync"][1],
                )
                lg.state(now_box[0], None, br, teensy_applied, epoch)  # LOG
                if br._cmd_acked == next_cseq["cmd"] - 1:
                    resolved["cmd"] = True
                if br._sync_acked == next_cseq["sync"] - 1:
                    resolved["sync"] = True
                if resolved["cmd"] and resolved["sync"]:
                    break
            assert resolved["cmd"] and resolved["sync"], (
                f"{profile} seed={seed0+run_idx}: L1 liveness failure: {resolved}"
            )
            lg.check(now_box[0], "L1", "both", None)  # LOG
            LOG.finish(lg, rng)  # LOG
    # <<< FUZZER


# ---------------------------------------------------------------------------
# Verbatim check against the committed test
# ---------------------------------------------------------------------------
def _committed_blocks(test_src: str):
    lines = test_src.splitlines()
    t0 = next(i for i, s in enumerate(lines) if s.startswith("def %s(" % TEST_NAME))
    t1 = next(i for i in range(t0 + 1, len(lines)) if lines[i].startswith("def "))
    a0 = next(i for i in range(t0, t1) if lines[i].startswith("    def alloc_cmd("))
    returns = [i for i in range(a0, t1) if lines[i] == "        return u_seq"]
    a1 = returns[1]
    f0 = next(i for i in range(t0, t1) if lines[i].startswith("    # --- (4) Randomized causal-ack fuzzer"))
    f1 = t1 - 1
    while not lines[f1].strip():
        f1 -= 1
    return {
        "alloc": "\n".join(lines[a0:a1 + 1]),
        "fuzzer": "\n".join(lines[f0:f1 + 1]),
        "lines": {"test_def": t0 + 1, "alloc_first": a0 + 1, "alloc_last": a1 + 1,
                  "fuzzer_first": f0 + 1, "fuzzer_last": f1 + 1},
    }


def _own_blocks():
    src = Path(__file__).read_text(encoding="utf-8").splitlines()
    a0 = next(i for i, s in enumerate(src) if s.startswith("    def alloc_cmd("))
    a1 = [i for i in range(a0, len(src)) if src[i] == "        return u_seq"][1]
    f0 = src.index("    # >>> FUZZER") + 1
    f1 = src.index("    # <<< FUZZER")
    strip = lambda block: "\n".join(s for s in block if not s.endswith("# LOG"))
    n_log = sum(1 for s in src[f0:f1] if s.endswith("# LOG"))
    return {"alloc": strip(src[a0:a1 + 1]), "fuzzer": strip(src[f0:f1]), "log_lines": n_log}


def main(argv):
    if len(argv) != 2:
        raise SystemExit(__doc__)
    export = Path(argv[1]).resolve()
    test_file = export / "tests" / "test_pi.py"
    if not test_file.is_file():
        raise SystemExit("not an export of the pinned commit: %s" % export.name)
    for p in (export, export / "firmware" / "pi", export / "tests"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))

    committed = _committed_blocks(test_file.read_text(encoding="utf-8"))
    own = _own_blocks()
    for key in ("alloc", "fuzzer"):
        if own[key] != committed[key]:
            raise SystemExit("verbatim check failed: the %s block differs from tests/test_pi.py" % key)
    print("verbatim check: alloc helpers and fuzzer block match tests/test_pi.py "
          "(lines %(alloc_first)d-%(alloc_last)d, %(fuzzer_first)d-%(fuzzer_last)d)" % committed["lines"])

    # --- equality gate, part 1: run the committed test with recorded generators ---
    import pytest

    registry: list[tuple[object, random.Random]] = []
    original = random.Random

    class _Recorded(original):  # records construction only; overrides nothing else
        def __init__(self, x=None):
            super().__init__(x)
            registry.append((x, self))

    random.Random = _Recorded
    try:
        code = pytest.main(["%s::%s" % (test_file, TEST_NAME), "-q", "-p", "no:cacheprovider",
                            "--rootdir", str(export)])
    finally:
        random.Random = original
    if int(code) != 0:
        raise SystemExit("the committed test did not pass (pytest exit %s)" % int(code))
    test_hash = {}
    for seed in ALL_SEEDS:
        inst = [r for x, r in registry if x == seed]
        if len(inst) != 1:
            raise SystemExit("expected one generator for seed %d in the test run, found %d" % (seed, len(inst)))
        test_hash[seed] = _state_hash(inst[0])

    # --- equality gate, part 2: replay all 160 seeds with logging ---
    from dog1_pi.server import Bridge

    alloc_cmd, alloc_sync = make_allocs(Bridge)
    log = RunLog()
    fuzz(Bridge, alloc_cmd, alloc_sync, log)
    mismatched = [s for s in ALL_SEEDS if log.runs[s].final_hash != test_hash[s]]
    if mismatched or len(log.runs) != len(ALL_SEEDS):
        raise SystemExit("replay differs from the test for seeds %s" % mismatched[:10])
    for seed in ALL_SEEDS:
        run = log.runs[seed]
        if run.step != 220 or run.counts["L1"] != 1:
            raise SystemExit("seed %d: %d steps, %d liveness checks" % (seed, run.step, run.counts["L1"]))
    print("equality gate: 160/160 final generator states match the committed test run")

    # --- outputs ---
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    files = {}
    for seed in KEEP_SEEDS:
        run = log.runs[seed]
        out = DATA_DIR / ("fig06_seed%d.csv" % seed)
        with out.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
            w.writeheader()
            w.writerows(run.rows)
        files[seed] = out

    def sha(p):
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()

    totals = {k: sum(r.counts[k] for r in log.runs.values()) for k in log.runs[0].counts}
    summary = {
        "figure": "fig06_causal_ack_fuzz_trace",
        "pin": PIN_FULL,
        "test": "tests/test_pi.py::%s" % TEST_NAME,
        "committed_lines": committed["lines"],
        "log_lines_added": own["log_lines"],
        "verbatim_check": "pass",
        "pytest_exit_code": int(code),
        "equality_gate": {
            "seeds": len(ALL_SEEDS),
            "final_rng_state_sha256_match": len(ALL_SEEDS) - len(mismatched),
            "method": "sha256(repr(random.Random.getstate())) at the end of each run, "
                      "test run versus replay",
        },
        "assertions": {
            "S0_allocations_checked": totals["alloc"],
            "S1_published_ack_checks": totals["S1"],
            "L1_liveness_checks": totals["L1"],
            "violations": 0,
        },
        "steps_total": sum(r.step for r in log.runs.values()),
        "event_totals_all_seeds": {k: totals[k] for k in
                                   ("telemetry", "outage", "takeover", "reopen", "reboot", "uplink_drop")},
        "traces": {
            str(seed): {
                "profile": log.runs[seed].profile,
                "steps": log.runs[seed].step,
                "final_rng_state_sha256": log.runs[seed].final_hash,
                "counts": log.runs[seed].counts,
                "csv": "figures/data/%s" % files[seed].name,
                "csv_sha256": sha(files[seed]),
            }
            for seed in KEEP_SEEDS
        },
        "time_axis": "seconds since the start of the run (fuzzer clock minus 100.0 s)",
        "tools": {"python": platform.python_version(), "pytest": pytest.__version__},
    }
    text = json.dumps(summary, indent=2) + "\n"
    if re.search(r"/(?:Users|home)/", text):
        raise SystemExit("absolute path in the summary")
    (DATA_DIR / "fig06_replay.json").write_text(text, encoding="utf-8")
    print("wrote", ", ".join("figures/data/%s" % p.name for p in files.values()), "and figures/data/fig06_replay.json")


if __name__ == "__main__":
    main(sys.argv)
