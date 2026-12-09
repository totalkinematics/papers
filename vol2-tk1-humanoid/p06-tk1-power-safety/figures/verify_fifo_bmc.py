#!/usr/bin/env python3
"""Deterministic Bounded Model Checker (timed DBM zone automaton + untimed queue abstraction)
for the tk1 power-board pre-write read-back FIFO (Monitor._reads at commit 14990fa5).

Reproduces Table 2 (sections/05_prewrite_readback_fifo.tex) and Figure 4 callout numbers
with zero external dependencies.

Exact Monitor.poll() semantics (lowlevel/powerboard.py at 14990fa5):
  1. RX drain (:1878-1882): all arrived replies are dispatched to _read_reply().
  2. Expiry (:2036): _expire_reads(now) pops head entries with now - sent_at >= 1.0 s.
  3. TX burst (:2084-2099): an if/elif dispatches at most one of _set_up_again(now) or
     _send_bench_baseline(now) per poll() tick.
  Consequently:
  - Replies arriving after an expiry or burst at tick t_0 cannot be drained until a strictly
    later poll tick t_1 > t_0.
  - Distinct bursts transmit on strictly increasing ticks (t_1 < t_2 < ...), so entry ages
    satisfy c_1 > c_2 > ... >= 0.
  - Regime A (monotonic physical time, bounded RTT): every non-dropped reply arrives within
    READ_REPLY_TIMEOUT (c_m <= 1.0 s); expiry requires c(e_0) >= 1.0 s.
  - Regime B (unbounded RTT): non-dropped replies may arrive at any age c_m >= 0, including
    post-timeout stray replies (c_m > 1.0 s) after _expire_reads() has popped an earlier entry.

Difference Bound Matrix (DBM) zones track exact pairwise clock constraints c_i - c_j <=/< b
normalized via Floyd-Warshall with extrapolation ceiling M = 1 (READ_REPLY_TIMEOUT = 1 unit).
"""

from __future__ import annotations

import argparse
from collections import deque
import json
import sys

sys.dont_write_bytecode = True

INF = (10**9, False)  # (bound, strict): False means <=, True means <
ZERO = (0, False)
MAX_CONST = 1  # READ_REPLY_TIMEOUT = 1.0 s (normalized to 1 time unit)

PROTOCOLS = (
    ("baseline", "Baseline (14990fa5 FIFO)"),
    ("cand1", "Cand. 1 (loss_sensitive flag)"),
    ("cand2", "Cand. 2 (ambiguous flag)"),
    ("cand3", "Cand. 3 (target inheritance)"),
    ("serial", "Serialized (|Q_p| <= 1)"),
    ("strict_serial", "Strict serialized (|Q_p| <= 1, F-warn)"),
)

HW_VALUES = (80, 20, 40)
TARGETS = (20, 40)


# ---------------------------------------------------------------------------
# Difference Bound Matrix (DBM) helpers
# ---------------------------------------------------------------------------
def _lt(a: tuple[int, bool], b: tuple[int, bool]) -> bool:
    if a is INF:
        return False
    if b is INF:
        return True
    if a[0] != b[0]:
        return a[0] < b[0]
    return a[1] and not b[1]


def _min(a: tuple[int, bool], b: tuple[int, bool]) -> tuple[int, bool]:
    return a if _lt(a, b) else b


def dbm_close(m: list[list[tuple[int, bool]]]):
    """Floyd-Warshall canonicalization; returns None if the zone is empty."""
    n = len(m)
    for k in range(n):
        mk = m[k]
        for i in range(n):
            mik = m[i][k]
            if mik is INF:
                continue
            mi = m[i]
            for j in range(n):
                mkj = mk[j]
                if mkj is INF:
                    continue
                cand = (mik[0] + mkj[0], mik[1] or mkj[1])
                if _lt(cand, mi[j]):
                    mi[j] = cand
        if _lt(m[k][k], ZERO):
            return None
    for i in range(n):
        if _lt(m[i][i], ZERO):
            return None
    return m


def dbm_extrapolate(m: list[list[tuple[int, bool]]]):
    """Standard k-normalization with ceiling MAX_CONST = 1."""
    n = len(m)
    out = [row[:] for row in m]
    for i in range(n):
        for j in range(n):
            if i == j or out[i][j] is INF:
                continue
            v, _strict = out[i][j]
            if v > MAX_CONST:
                out[i][j] = INF
            elif v < -MAX_CONST:
                out[i][j] = (-MAX_CONST, True)
    return dbm_close(out)


def dbm_freeze(m):
    return tuple(tuple(row) for row in m)


def dbm_init():
    return ((ZERO,),)


def dbm_delay(m_frozen, strict_pos: bool = False):
    """Advance all clocks by delta >= 0 (or delta > 0 if strict_pos)."""
    m = [list(row) for row in m_frozen]
    n = len(m)
    for i in range(1, n):
        m[i][0] = INF
        if strict_pos:
            # Every existing clock strictly increases past its previous minimum (at least > 0,
            # and if c_i >= 1 previously, now c_i > 1 strictly!).
            prev_neg_lb = m[0][i]  # c_0 - c_i <= prev_neg_lb  <=>  c_i >= -prev_neg_lb
            m[0][i] = (prev_neg_lb[0], True)  # tighten to strict: c_i > -prev_neg_lb
    m = dbm_close(m)
    if m is None:
        return None
    m = dbm_extrapolate(m)
    return None if m is None else dbm_freeze(m)


def dbm_add_clock(m_frozen):
    """Add a fresh clock c_new == 0."""
    m = [list(row) for row in m_frozen]
    n = len(m)
    for i in range(n):
        m[i].append(m[i][0])
    new_row = [m[0][j] for j in range(n)] + [ZERO]
    m.append(new_row)
    m = dbm_close(m)
    if m is None:
        return None
    m = dbm_extrapolate(m)
    return None if m is None else dbm_freeze(m)


def dbm_constrain(m_frozen, i: int, j: int, bound: tuple[int, bool]):
    """Intersect zone with c_i - c_j <=/< bound."""
    m = [list(row) for row in m_frozen]
    m[i][j] = _min(m[i][j], bound)
    m = dbm_close(m)
    if m is None:
        return None
    m = dbm_extrapolate(m)
    return None if m is None else dbm_freeze(m)


def dbm_project(m_frozen, keep: list[int]):
    return dbm_freeze([[m_frozen[i][j] for j in keep] for i in keep])


# ---------------------------------------------------------------------------
# Protocol step functions
# Queue entry tuple: (wanted, written, flag_or_inh, cid)
# ---------------------------------------------------------------------------
def push_entry(proto: str, queue: tuple, w: int, written: bool, cid: int) -> tuple:
    if proto == "cand1":
        ls = (not written) and any(e[1] for e in queue)
        return queue + ((w, written, ls, cid),)
    if proto == "cand2":
        # Taint any entry pushed behind an in-flight T or ambiguous entry.
        amb = any(e[1] or e[2] for e in queue)
        return queue + ((w, written, amb, cid),)
    if proto == "cand3":
        return queue + ((w, written, frozenset(), cid),)
    return queue + ((w, written, None, cid),)


def handle_reply(proto: str, queue: tuple, val: int, owed: bool, lost: bool):
    if not queue:
        return queue, owed, lost
    e0, rest = queue[0], queue[1:]
    w0, b0, meta0, _cid0 = e0

    targets = []
    if b0:
        targets.append(w0)
    if proto == "cand3" and meta0:
        for t in sorted(meta0):
            if t not in targets:
                targets.append(t)
    for w, b, meta, _c in rest:
        if b and w not in targets:
            targets.append(w)
        if proto == "cand3" and meta:
            for t in sorted(meta):
                if t not in targets:
                    targets.append(t)

    if targets:
        for t in targets:
            if val != t:
                owed = True
        if proto == "cand2":
            if not owed and (meta0 or any(e[2] for e in rest) or (b0 and any(not e[1] for e in rest))):
                lost = True
    elif proto == "cand2" and meta0:
        lost = True

    if proto == "cand3" and rest:
        carry = set(meta0)
        if b0:
            carry.add(w0)
        if carry:
            nw, nb, nmeta, ncid = rest[0]
            rest = ((nw, nb, nmeta | frozenset(carry), ncid),) + rest[1:]

    return rest, owed, lost


def handle_expire(proto: str, queue: tuple, lost: bool):
    e0, rest = queue[0], queue[1:]
    _w0, b0, meta0, _cid0 = e0
    if proto == "strict_serial":
        lost = True
    elif b0:
        lost = True
    elif proto in ("cand1", "cand2") and meta0:
        lost = True
    elif proto == "cand3" and meta0:
        lost = True
    return rest, lost


def compact_state(queue: tuple, replies: tuple, dbm):
    used = sorted({e[3] for e in queue} | {r[1] for r in replies})
    remap = {old: idx + 1 for idx, old in enumerate(used)}
    keep = [0] + used
    new_dbm = dbm_project(dbm, keep)
    new_q = tuple((w, b, meta, remap[cid]) for (w, b, meta, cid) in queue)
    new_r = tuple(sorted((val, remap[cid]) for (val, cid) in replies))
    return new_q, new_r, new_dbm


# ---------------------------------------------------------------------------
# Timed DBM Zone-Automaton BFS (exact Monitor.poll RX -> EXPIRE -> TX phase)
# ---------------------------------------------------------------------------
def run_timed_bmc(
    proto: str,
    max_q: int,
    max_bursts: int,
    regime: str,
    allow_drop: bool = True,
    allow_reorder: bool = True,
    allow_enobufs: bool = True,
    allow_brownout: bool = True,
    allow_expire: bool = True,
) -> dict:
    """State: (v_hw, queue, replies, oblig, owed, lost, bursts, must_adv_rx, dbm)
    where must_adv_rx=True indicates EXPIRE or TX ran in the current poll() tick so any
    subsequent RECV must occur on a strictly later poll() tick (delta > 0).
    """
    q_cap = 1 if proto in ("serial", "strict_serial") else max_q
    inits = [(v0, (), (), False, False, False, 0, False, dbm_init()) for v0 in HW_VALUES]
    visited = set(inits)
    parent = {s: None for s in inits}
    work = deque(inits)

    violations = 0
    witness = None
    benign_warns = 0
    terminal_states = 0

    while work:
        state = work.popleft()
        v_hw, queue, replies, oblig, owed, lost, bursts, must_adv_rx, dbm = state

        if not queue and not replies:
            terminal_states += 1
            if oblig and not owed and not lost:
                violations += 1
                if witness is None:
                    witness = _reconstruct(parent, state)
            if not allow_drop and not allow_reorder and not allow_enobufs and not allow_expire and lost:
                benign_warns += 1

        def enqueue(nxt, action: str):
            if nxt not in visited:
                visited.add(nxt)
                parent[nxt] = (state, action)
                work.append(nxt)

        # 1. Spontaneous brownout -> 80 A
        if allow_brownout and v_hw != 80:
            enqueue((80, queue, replies, oblig, owed, lost, bursts, must_adv_rx, dbm), "BROWNOUT(80)")

        # 2. Emit a new pre-write read (+ optional write) burst (at most one per poll tick)
        if bursts < max_bursts and len(queue) < q_cap:
            d_dbm = dbm_delay(dbm, strict_pos=(len(dbm) > 1))
            if d_dbm is not None:
                c_dbm = dbm_add_clock(d_dbm)
                if c_dbm is not None:
                    new_cid = len(c_dbm) - 1
                    write_modes = (True, False) if allow_enobufs else (True,)
                    for w in TARGETS:
                        for write_ok in write_modes:
                            new_q = push_entry(proto, queue, w, write_ok, new_cid)
                            new_r = tuple(sorted(replies + ((v_hw, new_cid),)))
                            new_v = w if write_ok else v_hw
                            new_oblig = oblig or (write_ok and v_hw != w)
                            cq, cr, cd = compact_state(new_q, new_r, c_dbm)
                            act = f"BURST(w={w},{'T' if write_ok else 'F'},pre={v_hw})"
                            enqueue((new_v, cq, cr, new_oblig, owed, lost, bursts + 1, True, cd), act)

        # 3. Drop an in-flight reply
        if allow_drop and replies:
            for idx in range(len(replies)):
                rem = replies[:idx] + replies[idx + 1 :]
                cq, cr, cd = compact_state(queue, rem, dbm)
                enqueue((v_hw, cq, cr, oblig, owed, lost, bursts, must_adv_rx, cd), f"DROP({replies[idx]})")

        # 4. Deliver an in-flight reply (RX drain :1878-1882)
        if replies:
            d_dbm = dbm_delay(dbm, strict_pos=must_adv_rx)
            if d_dbm is not None:
                min_cid = min(r[1] for r in replies)
                for idx, (val, rcid) in enumerate(replies):
                    if not allow_reorder and rcid != min_cid:
                        continue
                    if regime == "A":
                        r_dbm = dbm_constrain(d_dbm, rcid, 0, (1, False))
                    else:
                        r_dbm = d_dbm
                    if r_dbm is None:
                        continue
                    rem = replies[:idx] + replies[idx + 1 :]
                    new_q, new_owed, new_lost = handle_reply(proto, queue, val, owed, lost)
                    cq, cr, cd = compact_state(new_q, rem, r_dbm)
                    enqueue(
                        (v_hw, cq, cr, oblig, new_owed, new_lost, bursts, False, cd),
                        f"RECV(val={val},cid={rcid})",
                    )

        # 5. Expire oldest queue entry (_expire_reads :2036, requires c(e_0) >= 1)
        if allow_expire and queue:
            d_dbm = dbm_delay(dbm, strict_pos=False)
            if d_dbm is not None:
                head_cid = queue[0][3]
                e_dbm = dbm_constrain(d_dbm, 0, head_cid, (-1, False))
                if e_dbm is not None:
                    new_q, new_lost = handle_expire(proto, queue, lost)
                    cq, cr, cd = compact_state(new_q, replies, e_dbm)
                    enqueue((v_hw, cq, cr, oblig, owed, new_lost, bursts, True, cd), f"EXPIRE(cid={head_cid})")

    return {
        "protocol": proto,
        "regime": regime,
        "states": len(visited),
        "terminal_states": terminal_states,
        "violations": violations,
        "benign_warns": benign_warns,
        "witness": witness,
    }


def _reconstruct(parent: dict, state) -> list[str]:
    steps = []
    cur = state
    while parent[cur] is not None:
        prev, act = parent[cur]
        steps.append(act)
        cur = prev
    steps.reverse()
    return [f"INIT(v_hw={cur[0]})"] + steps


def run_untimed_discrete(proto: str, max_q: int = 3) -> int:
    """Count distinct reachable discrete queue/wire states (without clock DBM) for state-space scale."""
    q_cap = 1 if proto in ("serial", "strict_serial") else max_q
    init = (80, (), (), False, False, False)
    vis = {init}
    work = deque([init])
    while work:
        v_hw, q, r, ob, ow, lo = work.popleft()

        def enq(nxt):
            if nxt not in vis:
                vis.add(nxt)
                work.append(nxt)

        if v_hw != 80:
            enq((80, q, r, ob, ow, lo))
        if len(q) < q_cap and len(r) < q_cap:
            for w in TARGETS:
                for ok in (True, False):
                    nq = push_entry(proto, q, w, ok, 0)
                    nr = tuple(sorted(r + (v_hw,)))
                    nv = w if ok else v_hw
                    nob = ob or (ok and v_hw != w)
                    enq((nv, nq, nr, nob, ow, lo))
        if r:
            for i in range(len(r)):
                rem = r[:i] + r[i + 1 :]
                enq((v_hw, q, rem, ob, ow, lo))
                nq, now, nlo = handle_reply(proto, q, r[i], ow, lo)
                enq((v_hw, nq, rem, ob, now, nlo))
        if q:
            nq, nlo = handle_expire(proto, q, lo)
            enq((v_hw, nq, r, ob, ow, nlo))
    return len(vis)


def main():
    parser = argparse.ArgumentParser(description="Timed DBM zone-automaton BMC for Monitor._reads")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--max-bursts", type=int, default=3, help="burst bound for Regime A (default: 3)")
    args = parser.parse_args()

    results = {}
    for key, name in PROTOCOLS:
        r_a = run_timed_bmc(key, max_q=4, max_bursts=args.max_bursts, regime="A")
        r_a_drop = run_timed_bmc(
            key, max_q=4, max_bursts=args.max_bursts, regime="A", allow_drop=True, allow_reorder=False
        )
        r_a_reord = run_timed_bmc(
            key, max_q=4, max_bursts=args.max_bursts, regime="A", allow_drop=False, allow_reorder=True
        )
        r_a_benign = run_timed_bmc(
            key, max_q=4, max_bursts=args.max_bursts, regime="A",
            allow_drop=False, allow_reorder=False, allow_enobufs=False, allow_expire=False,
        )
        r_b = run_timed_bmc(key, max_q=3, max_bursts=3, regime="B")
        disc = run_untimed_discrete(key, max_q=3)

        results[key] = {
            "name": name,
            "discrete_q3": disc,
            "zones_A": r_a["states"],
            "viol_A": r_a["violations"],
            "drop_A": r_a_drop["violations"],
            "reord_A": r_a_reord["violations"],
            "zones_B": r_b["states"],
            "viol_B": r_b["violations"],
            "benign_warn": r_a_benign["benign_warns"],
            "witness_A": r_a["witness"],
            "witness_B": r_b["witness"],
        }

    # Verify core theorems programmatically
    assert results["baseline"]["viol_A"] > 0
    assert results["cand1"]["viol_A"] > 0
    assert results["cand2"]["viol_A"] == 0 and results["cand2"]["viol_B"] > 0 and results["cand2"]["benign_warn"] > 0
    assert results["cand3"]["viol_A"] == 0 and results["cand3"]["viol_B"] > 0 and results["cand3"]["benign_warn"] == 0
    assert results["serial"]["viol_A"] == 0 and results["serial"]["viol_B"] > 0
    assert results["strict_serial"]["viol_A"] == 0 and results["strict_serial"]["viol_B"] == 0

    if args.json:
        print(json.dumps(results, indent=2))
        return

    print(
        f"{'Protocol':<40} {'Disc':>6} {'Z(A)':>7} {'V(A)':>5} {'Drp':>4} {'Reo':>4} "
        f"{'Z(B)':>7} {'V(B)':>5} {'Warn':>5}"
    )
    print("-" * 92)
    for key, _name in PROTOCOLS:
        r = results[key]
        print(
            f"{r['name']:<40} {r['discrete_q3']:>6d} {r['zones_A']:>7d} {r['viol_A']:>5d} {r['drop_A']:>4d} "
            f"{r['reord_A']:>4d} {r['zones_B']:>7d} {r['viol_B']:>5d} {r['benign_warn']:>5d}"
        )
    print("\nSample witnesses:")
    for key, _name in PROTOCOLS:
        r = results[key]
        if r["witness_A"]:
            print(f"  {key} [A]: {' -> '.join(r['witness_A'])}")
        if r["witness_B"]:
            print(f"  {key} [B]: {' -> '.join(r['witness_B'])}")


if __name__ == "__main__":
    main()
