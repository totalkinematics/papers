"""Instrumented re-run of the committed Joint B carrier solver chain (data for fig04 and fig05).

Runs cad/build_carrier.py at the pinned dog1 commit from a temporary `git archive` copy. Two committed
functions are instrumented by inserting recorder calls into copies of their source:

* _SAPCGSolver.solve: true residual ||K_fr x - b|| / ||b|| and the recursive CG residual, per column and
  iteration (iteration 0 is the zero initial guess).
* _solve_monolithic_4beam_unilateral: maximum primal+dual KKT violation after every PDAS iteration, the
  L-BFGS-B projected-gradient residual (callback) and the polish iterations, plus the final state.

Every instrumented SA-PCG call, every 16th contact solve and every forced or zero-gap contact solve is
repeated with the committed function and compared bit for bit. The production call is the one the test
suite makes (carrier_front(1), h = 2.0 mm, side +1). After it, three labelled extra solves are made for the
governing back-wall, static-pinned state: the c = 0.05 mm state with the L-BFGS-B fallback forced, the
c = 0.025 mm state with the fallback forced, and the c = 0.05 mm state with the gap closed (bonded, direct).

Nothing in dog1 is modified; histories exist only in memory and are written to figures/data.
Usage: run_instrumented_fea.py [--check-hooks]
"""
import sys

sys.dont_write_bytecode = True

import _common as C  # noqa: E402  (sets single-thread BLAS variables before numpy loads)

import inspect  # noqa: E402
import math  # noqa: E402
import platform  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import textwrap  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

CHECK_ONLY = "--check-hooks" in sys.argv
T_START = time.perf_counter()


def log(msg):
    print("[%7.1f s] %s" % (time.perf_counter() - T_START, msg), flush=True)


def patch_source(src, edits, name):
    """Apply (anchor, replacement) edits; each anchor must occur exactly once."""
    for anchor, repl in edits:
        n = src.count(anchor)
        if n != 1:
            raise AssertionError("%s: anchor occurs %d times: %r" % (name, n, anchor[:70]))
        src = src.replace(anchor, repl)
    return src


# ----------------------------------------------------------------------------------------- recorders
SAPCG_LOG = []


def _sapcg_begin(solver, k_fr, x_sol, b_rhs, r_vec, bnorm):
    rec = {"call": len(SAPCG_LOG), "nfr": int(k_fr.shape[0]), "nnz": int(k_fr.nnz), "nrhs": int(b_rhs.shape[1]),
           "rtol": float(solver.rtol), "max_iter": int(solver.max_iter), "iters": []}
    true0 = np.linalg.norm(k_fr @ x_sol - b_rhs, axis=0) / bnorm
    rec0 = np.linalg.norm(r_vec, axis=0) / bnorm
    rec["iters"].append((0, true0.tolist(), rec0.tolist(), [True] * int(b_rhs.shape[1])))
    SAPCG_LOG.append(rec)
    return rec


def _sapcg_iter(rec, it, k_fr, x_sol, b_rhs, r_vec, bnorm, active):
    true_rel = np.linalg.norm(k_fr @ x_sol - b_rhs, axis=0) / bnorm
    rec_rel = np.linalg.norm(r_vec, axis=0) / bnorm
    rec["iters"].append((int(it), true_rel.tolist(), rec_rel.tolist(), [bool(a) for a in active]))


def _sapcg_end(rec, rel_final):
    rec["rel_final"] = [float(v) for v in rel_final]


CT = {"cur": None, "last": None}


def _ct_iter(phase, it, viol, actives, changed):
    cur = CT["cur"]
    if cur is None:
        return
    if it is None:
        it = sum(1 for t in cur["trace"] if t[0] == phase)
    n_act = None if actives is None else int(sum(len(a) for a in actives))
    cur["trace"].append((phase, int(it), float(viol), n_act, None if changed is None else bool(changed)))
    if actives is not None:
        cur["last_actives"] = [dict(a) for a in actives]


def _ct_mark(name):
    if CT["cur"] is not None:
        CT["cur"]["marks"].append((name, len(CT["cur"]["trace"])))


def _ct_end(kind, q, c_data, actives, converged, max_viol):
    cur = CT["cur"]
    if cur is None:
        return
    cur["end"] = kind
    cur["q"] = np.array(q, copy=True)
    cur["c_data"] = c_data
    cur["end_actives"] = [dict(a) for a in actives] if actives is not None else cur.get("last_actives")
    cur["converged"] = bool(converged)
    cur["max_viol"] = float(max_viol)


# ----------------------------------------------------------------------------------------- main
def main():
    out = {"commit": C.COMMIT, "source": C.cite("cad/build_carrier.py"),
           "source_sha256": C.sha256_bytes(C.pinned_bytes("cad/build_carrier.py"))}
    anomalies = []
    with C.pinned_tree(("cad",)):
        log("importing cad.build_carrier at %s" % C.SHORT)
        import cad.build_carrier as bc

        # --- SA-PCG solve
        src_s = textwrap.dedent(inspect.getsource(bc._SAPCGSolver.solve)).replace("\r\n", "\n")
        src_s = patch_source(src_s, [
            ("def solve(self, rhs_fr", "def _hooked_solve(self, rhs_fr"),
            ("    rz = np.sum(r_vec * z_vec, axis=0)\n",
             "    rz = np.sum(r_vec * z_vec, axis=0)\n"
             "    _h_rec = _SAPCG_BEGIN(self, k_fr, x_sol, b_rhs, r_vec, bnorm)\n"),
            ("        r_vec -= ap * alpha[None, :]\n",
             "        r_vec -= ap * alpha[None, :]\n"
             "        _SAPCG_ITER(_h_rec, _, k_fr, x_sol, b_rhs, r_vec, bnorm, active)\n"),
            ("    rel_final = np.linalg.norm(k_fr @ x_sol - b_rhs, axis=0) / bnorm\n",
             "    rel_final = np.linalg.norm(k_fr @ x_sol - b_rhs, axis=0) / bnorm\n"
             "    _SAPCG_END(_h_rec, rel_final)\n"),
        ], "SAPCG.solve")
        ns_s = dict(bc.__dict__)
        ns_s.update(_SAPCG_BEGIN=_sapcg_begin, _SAPCG_ITER=_sapcg_iter, _SAPCG_END=_sapcg_end)
        exec(compile(src_s, "<instrumented SAPCG.solve>", "exec"), ns_s)
        hooked_solve = ns_s["_hooked_solve"]
        orig_solve = bc._SAPCGSolver.solve

        def solve_wrapper(self, rhs_fr):
            t0 = time.perf_counter()
            x_h = hooked_solve(self, rhs_fr)
            t1 = time.perf_counter()
            x_o = orig_solve(self, rhs_fr)
            t2 = time.perf_counter()
            rec = SAPCG_LOG[-1]
            rec["t_instrumented_s"] = t1 - t0
            rec["t_committed_s"] = t2 - t1
            rec["parity_bitwise"] = bool(np.array_equal(x_h, x_o))
            rec["parity_max_abs"] = float(np.max(np.abs(x_h - x_o))) if x_h.size else 0.0
            log("SA-PCG call %d: nfr=%d nrhs=%d iters=%d rel_final_max=%.2e parity=%s committed %.1f s"
                % (rec["call"], rec["nfr"], rec["nrhs"], len(rec["iters"]) - 1, max(rec["rel_final"]),
                   rec["parity_bitwise"], rec["t_committed_s"]))
            return x_o

        # --- 4-beam unilateral contact solve
        src_c = textwrap.dedent(inspect.getsource(bc._solve_monolithic_4beam_unilateral)).replace("\r\n", "\n")
        k_conts = sorted(set(re.findall(r"k_cont = ([0-9.e+-]+)", inspect.getsource(bc))))
        if k_conts != ["1e6"]:
            raise AssertionError("unexpected penalty constants %r" % k_conts)
        k_cont = 1e6
        src_c = patch_source(src_c, [
            ("def _solve_monolithic_4beam_unilateral(", "def _hooked_4beam("),
            ("        q, c_data = _solve_step(actives)\n        return q, c_data, True, 0.0\n",
             "        q, c_data = _solve_step(actives)\n"
             "        _CT_END(\"direct\", q, c_data, actives, True, 0.0)\n"
             "        return q, c_data, True, 0.0\n"),
            ("        for _it in range(50):\n"
             "            q, c_data = _solve_step(actives)\n"
             "            nxt_all, changed, max_viol = _check_kkt(q, c_data, actives)\n",
             "        for _it in range(50):\n"
             "            q, c_data = _solve_step(actives)\n"
             "            nxt_all, changed, max_viol = _check_kkt(q, c_data, actives)\n"
             "            _CT_ITER(\"pdas\", _it + 1, max_viol, actives, changed)\n"),
            ("        from scipy.optimize import minimize\n",
             "        from scipy.optimize import minimize\n"
             "        _CT_MARK(\"fallback\")\n"),
            ("            q, c_data = _solve_step([{} for _ in bms])\n            return q, c_data, True, 0.0\n",
             "            q, c_data = _solve_step([{} for _ in bms])\n"
             "            _CT_END(\"empty\", q, c_data, [{} for _ in bms], True, 0.0)\n"
             "            return q, c_data, True, 0.0\n"),
            ("        res_qp = minimize(\n",
             "        def _lb_cb(xk):\n"
             "            _CT_ITER(\"lbfgsb\", None, scale_a * float(np.max(np.abs(np.minimum(xk, _qp_obj(xk)[1])))), None, None)\n"
             "        _lb_cb(np.zeros(2 * m_c))\n"
             "        res_qp = minimize(\n"),
            ("method=\"L-BFGS-B\", jac=True,\n", "method=\"L-BFGS-B\", jac=True, callback=_lb_cb,\n"),
            ("        for _pol in range(15):\n"
             "            q, c_data = _solve_step(actives)\n"
             "            nxt_all, changed, max_viol = _check_kkt(q, c_data, actives)\n",
             "        for _pol in range(15):\n"
             "            q, c_data = _solve_step(actives)\n"
             "            nxt_all, changed, max_viol = _check_kkt(q, c_data, actives)\n"
             "            _CT_ITER(\"polish\", _pol + 1, max_viol, actives, changed)\n"),
            ("\n    return q, c_data, converged, max_viol\n",
             "\n    _CT_END(\"final\", q, c_data, None, converged, max_viol)\n"
             "    return q, c_data, converged, max_viol\n"),
        ], "4beam")
        ns_c = dict(bc.__dict__)
        ns_c.update(_CT_ITER=_ct_iter, _CT_MARK=_ct_mark, _CT_END=_ct_end)
        exec(compile(src_c, "<instrumented 4-beam solve>", "exec"), ns_c)
        hooked_4beam = ns_c["_hooked_4beam"]
        orig_4beam = bc._solve_monolithic_4beam_unilateral
        out["instrumented_functions"] = ["_SAPCGSolver.solve", "_solve_monolithic_4beam_unilateral"]
        out["penalty_k_cont_n_per_mm"] = k_cont
        if CHECK_ONLY:
            log("hooks compile; anchors unique")
            return 0

        n4 = {"calls": 0, "parity_checked": 0, "parity_fail": 0, "parity_max_abs_q": 0.0}
        state = {"force_parity": False}

        def beam4_wrapper(k_3d, rhs_ext, bms, k_theta_motor, loads_4, gap_mm, one_sided_sign=0.0,
                          cond_cache=None, force_pgs=False):
            cur = {"trace": [], "marks": [], "end": None}
            CT["cur"] = cur
            t0 = time.perf_counter()
            res = hooked_4beam(k_3d, rhs_ext, bms, k_theta_motor, loads_4, gap_mm,
                               one_sided_sign=one_sided_sign, cond_cache=cond_cache, force_pgs=force_pgs)
            cur["t_s"] = time.perf_counter() - t0
            CT["cur"] = None
            idx = n4["calls"]
            n4["calls"] += 1
            if force_pgs or gap_mm == 0.0 or idx % 16 == 0 or state["force_parity"]:
                ref = orig_4beam(k_3d, rhs_ext, bms, k_theta_motor, loads_4, gap_mm,
                                 one_sided_sign=one_sided_sign, cond_cache=None, force_pgs=force_pgs)
                same = (np.array_equal(res[0], ref[0]) and res[2] == ref[2] and res[3] == ref[3])
                n4["parity_checked"] += 1
                n4["parity_max_abs_q"] = max(n4["parity_max_abs_q"], float(np.max(np.abs(res[0] - ref[0]))))
                if not same:
                    n4["parity_fail"] += 1
                cur["parity"] = bool(same)
            CT["last"] = cur
            return res

        # --- slip-solve and og wrappers (bookkeeping only)
        orig_slip = bc._solve_monolithic_carrier_slip
        orig_og = bc._solve_carrier_monolithic_og
        og_state = {"idx": -1, "n": 0, "tag": None, "kth_seen": []}
        og_names = ("bearing_seat", "back_wall")
        bc_order = ("coupled_clamped", "coupled_elast20k", "coupled_series", "static_pinned")
        solves, kkt_rows, best = [], [], {}
        extras = {}

        def classify(kth):
            if kth is None:
                return "coupled_clamped"
            if kth == 0.0:
                return "static_pinned"
            seen = og_state["kth_seen"]
            if kth not in seen:
                seen.append(kth)
            return ("coupled_elast20k", "coupled_series")[seen.index(kth)]

        def reactions(cur):
            q, c_data, acts = cur["q"], cur["c_data"], cur["end_actives"]
            rows = []
            for k in range(4):
                bm, _kc, k_inv, b_d, i_d, u_i0, _kbi, _rb = c_data[k]
                q_b = q[3 * k:3 * k + 3]
                u_i = u_i0 - k_inv @ q_b
                u_full = np.zeros(bm["ndof"] + 1)
                for idx_b, dof in enumerate(b_d):
                    u_full[dof] = q_b[idx_b]
                for idx_i, dof in enumerate(i_d):
                    u_full[dof] = u_i[idx_i]
                act = acts[k] if acts is not None else {}
                for i1, i2 in bm["overlap"]:
                    dw = float(u_full[2 * bm["n1"] + 2 * i2] - u_full[2 * i1])
                    bound = act.get((i1, i2))
                    r = k_cont * (dw - bound) if bound is not None else 0.0
                    rows.append((k, int(i1), int(i2), float(bm["z1"][i1]), float(bm["z2"][i2]), dw,
                                 bound, bound is not None, r))
            return rows

        def slip_wrapper(k_car, f_t_b, f_t_a, bm_b, bm_a, k_theta_motor, loads_4, t_b, t_a, gap_mm,
                         one_sided_sign=0.0, cond_cache=None, force_pgs=False):
            res = orig_slip(k_car, f_t_b, f_t_a, bm_b, bm_a, k_theta_motor, loads_4, t_b, t_a, gap_mm,
                            one_sided_sign=one_sided_sign, cond_cache=cond_cache, force_pgs=force_pgs)
            cur = CT["last"]
            gb, ga, conv, viol = res
            sid = len(solves)
            if og_state["tag"] is None:
                n = og_state["n"]
                og_state["n"] += 1
                og = og_names[og_state["idx"]]
                bck = classify(k_theta_motor)
                if n // 528 >= len(bc_order) or bck != bc_order[n // 528]:
                    anomalies.append("solve %d: boundary condition %s out of committed order" % (sid, bck))
                m = n % 528
                if m < 16:
                    fam, st = "all4_top16", m
                elif m < 144:
                    fam, st = "apos_128", m - 16
                else:
                    fam, st = "apos_128", (m - 144) // 3
                exp_gap = 0.025 if 16 <= m < 144 else 0.05
                exp_sign = 0.0 if m < 144 else (0.0, 1.0, -1.0)[(m - 144) % 3]
                if abs(gap_mm - exp_gap) > 1e-15 or one_sided_sign != exp_sign:
                    anomalies.append("solve %d: gap/sign %g/%g out of committed order" % (sid, gap_mm,
                                                                                    one_sided_sign))
            else:
                og, bck, fam, st = "extra", og_state["tag"], "extra", -1
            n_pdas = sum(1 for t in cur["trace"] if t[0] == "pdas")
            n_lb = sum(1 for t in cur["trace"] if t[0] == "lbfgsb")
            n_pol = sum(1 for t in cur["trace"] if t[0] == "polish")
            path = cur["end"] if cur["end"] in ("direct", "empty") else (
                "fallback" if any(mk[0] == "fallback" for mk in cur["marks"]) else "pdas")
            n_act = sum(len(a) for a in (cur["end_actives"] or []))
            row = [sid, og, bck, fam, st, float(gap_mm), float(one_sided_sign), int(bool(force_pgs)), path,
                   n_pdas, n_lb, n_pol, int(bool(conv)), float(viol), float(gb), float(ga), int(n_act),
                   round(1e3 * cur["t_s"], 3), "" if "parity" not in cur else int(cur["parity"])]
            solves.append(row)
            for t in cur["trace"]:
                kkt_rows.append([sid, t[0], t[1], t[2], "" if t[3] is None else t[3]])
            if og != "extra":
                key = (og, bck, fam, float(gap_mm), float(one_sided_sign))
                if key not in best or gb > best[key]["gb"]:
                    best[key] = {"gb": gb, "ga": ga, "sid": sid, "reactions": reactions(cur),
                                 "args": (k_car, f_t_b, f_t_a, bm_b, bm_a, k_theta_motor, loads_4, t_b, t_a,
                                          cond_cache),
                                 "bm": {"b": bm_b, "a": bm_a}}
            else:
                extras[og_state["tag"]] = {"gb": gb, "ga": ga, "sid": sid, "reactions": reactions(cur),
                                           "converged": bool(conv), "max_viol": float(viol)}
            if sid % 264 == 0:
                log("contact solve %d (%s, %s, c=%.3f)" % (sid, og, bck, gap_mm))
            return res

        og_results, og_times = [], []

        def og_wrapper(*args, **kwargs):
            og_state["idx"] += 1
            og_state["n"] = 0
            og_state["kth_seen"] = []
            log("og call %d (%s) starts" % (og_state["idx"], og_names[og_state["idx"]]))
            t0 = time.perf_counter()
            res = orig_og(*args, **kwargs)
            og_times.append(time.perf_counter() - t0)
            if og_state["n"] != 2112:
                anomalies.append("og call %d made %d contact solves, expected 2112" % (og_state["idx"],
                                                                                     og_state["n"]))
            og_results.append({k: (float(v) if isinstance(v, (int, float, np.floating)) else repr(v))
                               for k, v in res.items()})
            return res

        bc._SAPCGSolver.solve = solve_wrapper
        bc._solve_monolithic_4beam_unilateral = beam4_wrapper
        bc._solve_monolithic_carrier_slip = slip_wrapper
        bc._solve_carrier_monolithic_og = og_wrapper

        log("carrier_front(1)")
        front = bc.carrier_front(1)
        t0 = time.perf_counter()
        ctx = bc._carrier_fea_setup(front, 2.0, 1)
        t_setup = time.perf_counter() - t0
        log("setup done in %.1f s" % t_setup)
        t0 = time.perf_counter()
        m_b = bc.joint_b_strut_metrics(front, voxel_mm=2.0, side=1, _ctx=ctx)
        t_metrics = time.perf_counter() - t0
        log("joint_b_strut_metrics done in %.1f s" % t_metrics)

        # --- labelled extra solves for the governing back-wall static-pinned state
        def gov(fam, gap, signs):
            cands = [(best[("back_wall", "static_pinned", fam, gap, s)], s) for s in signs]
            return max(cands, key=lambda c: c[0]["gb"])

        g05, s05 = gov("apos_128", 0.05, (0.0, 1.0, -1.0))
        g025, s025 = gov("apos_128", 0.025, (0.0,))
        state["force_parity"] = True
        for tag, g, gap, sign, force in (("forced_fallback_c0.05", g05, 0.05, s05, True),
                                         ("forced_fallback_c0.025", g025, 0.025, s025, True),
                                         ("bonded_c0_state_of_c0.05", g05, 0.0, 0.0, False)):
            og_state["tag"] = tag
            a = g["args"]
            bc._solve_monolithic_carrier_slip(a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], gap,
                                              sign, cond_cache=a[9], force_pgs=force)
            extras[tag]["source_solve_id"] = g["sid"]
            extras[tag]["gap_mm"] = gap
            extras[tag]["sign"] = sign
        og_state["tag"] = None
        log("extra solves done")

        bm_b, bm_a = g05["bm"]["b"], g05["bm"]["a"]
        beams = {}
        for nm, bm in (("drum_b", bm_b), ("drum_a", bm_a)):
            beams[nm] = {k: (np.asarray(bm.get(k)).tolist() if k in ("z1", "z2") else
                             (int(bm[k]) if isinstance(bm.get(k), (int, np.integer)) else None))
                         for k in ("z1", "z2", "n1", "n2", "ndof", "i_neg", "i_pos", "i_eval")}
            beams[nm]["n_overlap_pairs"] = len(bm["overlap"])

        # --- write data
        res_rows = []
        for rec in SAPCG_LOG:
            for it, tr, rr, act in rec["iters"]:
                for j in range(rec["nrhs"]):
                    res_rows.append([rec["call"], rec["nfr"], rec["nrhs"], j, it, tr[j], rr[j], int(act[j])])
        C.write_csv(C.DATA_DIR / "fig04_residuals.csv",
                    ["call", "nfr", "nrhs", "column", "iteration", "true_rel_residual", "recursive_rel_residual",
                     "active"], res_rows)
        C.write_csv(C.DATA_DIR / "fig05_solves.csv",
                    ["solve_id", "og", "bc", "family", "state", "gap_mm", "one_sided_sign", "force_fallback",
                     "path", "n_pdas", "n_lbfgsb", "n_polish", "converged", "max_viol_mm", "gap_loss_b_mm",
                     "gap_loss_a_mm", "n_active_final", "wall_ms", "parity_bitwise"], solves)
        C.write_csv(C.DATA_DIR / "fig05_kkt.csv", ["solve_id", "phase", "iteration", "kkt_mm", "n_active"],
                    kkt_rows)
        rx_rows = []
        beam_names = ("B1", "B2", "A1", "A2")
        for key in sorted(best, key=lambda k: (og_names.index(k[0]), bc_order.index(k[1]), k[2], k[3], k[4])):
            tag = "governing|%s|%s|%s|c=%g|s=%+g" % key
            for r in best[key]["reactions"]:
                rx_rows.append([tag, best[key]["sid"], beam_names[r[0]], r[1], r[2], r[3], r[4], r[5],
                                "" if r[6] is None else r[6], int(r[7]), r[8]])
        for tag in sorted(extras):
            for r in extras[tag]["reactions"]:
                rx_rows.append(["extra|" + tag, extras[tag]["sid"], beam_names[r[0]], r[1], r[2], r[3], r[4],
                                r[5], "" if r[6] is None else r[6], int(r[7]), r[8]])
        C.write_csv(C.DATA_DIR / "fig05_reactions.csv",
                    ["tag", "solve_id", "beam", "i1", "i2", "z1_mm", "z2_mm", "dw_mm", "bound_mm", "active",
                     "reaction_n"], rx_rows)

        paths = {}
        for r in solves:
            paths[r[8]] = paths.get(r[8], 0) + 1
        prod = [r for r in solves if r[1] != "extra"]
        out.update({
            "call": "joint_b_strut_metrics(carrier_front(1), voxel_mm=2.0, side=1, _ctx=_carrier_fea_setup(...))",
            "timings_s": {"setup": t_setup, "joint_b_strut_metrics": t_metrics, "og_calls": og_times,
                          "total": time.perf_counter() - T_START},
            "sapcg": [{k: v for k, v in rec.items() if k != "iters"} | {"iterations": len(rec["iters"]) - 1}
                      for rec in SAPCG_LOG],
            "contact": {"production_solves": len(prod), "all_solves": len(solves), "paths": paths,
                        "production_fallbacks": sum(1 for r in prod if r[8] == "fallback"),
                        "production_all_converged": all(r[12] == 1 for r in prod),
                        "production_max_viol_mm": max(r[13] for r in prod),
                        "production_max_pdas_iterations": max(r[9] for r in prod),
                        "production_pdas_iteration_histogram": {str(k): sum(1 for r in prod if r[9] == k)
                                                                for k in sorted({r[9] for r in prod})},
                        "parity": n4},
            "governing": {"c0.05": {"solve_id": g05["sid"], "sign": s05, "gap_loss_b_mm": g05["gb"],
                                    "gap_loss_a_mm": g05["ga"]},
                          "c0.025": {"solve_id": g025["sid"], "sign": s025, "gap_loss_b_mm": g025["gb"],
                                     "gap_loss_a_mm": g025["ga"]}},
            "extras": {k: {kk: vv for kk, vv in v.items() if kk != "reactions"} for k, v in extras.items()},
            "beams": beams,
            "anomalies": anomalies,
            "og_results": dict(zip(og_names, og_results)),
            "metrics": {k: (float(v) if isinstance(v, (int, float, np.floating)) else repr(v)) for k, v in m_b.items()},
            "environment": {
                "python": platform.python_version(), "numpy": np.__version__,
                "scipy": __import__("scipy").__version__, "machine": platform.machine(),
                "system": platform.system(),
                "cpu": subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True,
                                      text=True).stdout.strip(),
                "blas_threads": "1 (OMP/OPENBLAS/VECLIB/NUMEXPR)"},
        })
    C.write_json(C.DATA_DIR / "instrumented_run.json", out)
    log("wrote data files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
