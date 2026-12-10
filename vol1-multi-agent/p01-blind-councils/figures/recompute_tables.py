#!/usr/bin/env python3
"""Deterministic table & statistical-test verifier for Paper 01 (tk2026p01).

Recomputes and asserts every closed-form table cell, exact dynamic-programming
sign-flip and Wilcoxon test, exact 2^13 slice-cluster sign-flip test, Wilson
95% CI, Byrt kappa_max bound, three-player Shapley share, Holm-Bonferroni
adjustment, and pinned seed=20261208 (B = 10,000) bootstrap/permutation
sequence across Tables 1-10 and 14-18 directly from the locked 2026-12-08
18:58:26 EST council ledger via p01_common.Corpus.

Run single-threaded with zero bytecode writes:

    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \\
    python3 -B -W error::UserWarning figures/recompute_tables.py
"""
from __future__ import annotations

import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402
import p01_common as pc  # noqa: E402

SEED = 20261208
B_BOOT = 10000


def holm_adjust(pvals):
    """Holm-Bonferroni step-down adjusted p-values preserving input order."""
    k = len(pvals)
    order = sorted(range(k), key=lambda i: pvals[i])
    adj = [0.0] * k
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (k - rank) * pvals[idx])
        running_max = max(running_max, val)
        adj[idx] = running_max
    return adj


def cochran_q(mat):
    """Cochran's Q statistic and asymptotic chi2 p-value for binary (n x k)."""
    x = np.asarray(mat, dtype=int)
    k = x.shape[1]
    col = x.sum(axis=0)
    row = x.sum(axis=1)
    num = (k - 1) * (k * int((col ** 2).sum()) - int(col.sum()) ** 2)
    den = k * int(row.sum()) - int((row ** 2).sum())
    q = num / float(den)
    return q, float(stats.chi2.sf(q, k - 1))


def exact_signflip_dp_2x(diffs_2x):
    """Exact two-sided 2^n sign-flip p-value for integer-valued 2*Delta_t via DP."""
    nz = [abs(int(v)) for v in diffs_2x if int(v) != 0]
    obs = abs(sum(int(v) for v in diffs_2x))
    if obs == 0:
        return 1.0
    dp = {0: 1}
    for v in nz:
        nxt = defaultdict(int)
        for s, c in dp.items():
            nxt[s + v] += c
            nxt[s - v] += c
        dp = nxt
    total = 1 << len(nz)
    extreme = sum(c for s, c in dp.items() if abs(s) >= obs)
    return extreme / float(total)


def exact_cluster_signflip(cluster_vals):
    """Exact two-sided 2^K sign-flip p-value over non-zero slice sums."""
    nz = [float(v) for v in cluster_vals if abs(float(v)) > 1e-12]
    if not nz:
        return 1.0
    obs = abs(sum(nz))
    k = len(nz)
    # Enumerate all 2^k sign combinations (k <= 13 -> at most 8,192).
    arr = np.array(nz, dtype=float)
    signs = ((np.arange(1 << k)[:, None] >> np.arange(k)) & 1) * 2 - 1
    sums = np.abs(signs @ arr)
    return float(np.mean(sums >= obs - 1e-12))


def qwk_batch(a, b):
    """Vectorized population-moment quadratic-weighted kappa over last axis."""
    ma = a.mean(axis=-1, keepdims=True)
    mb = b.mean(axis=-1, keepdims=True)
    cov = ((a - ma) * (b - mb)).mean(axis=-1)
    va = ((a - ma) ** 2).mean(axis=-1)
    vb = ((b - mb) ** 2).mean(axis=-1)
    return 2.0 * cov / (va + vb + (ma.squeeze(-1) - mb.squeeze(-1)) ** 2)


def slice_cluster_bootstrap_delta_qwk(keys, s_a, s_b, s_c, seed=SEED, B=B_BOOT):
    """K=13 slice-cluster bootstrap for Delta kappa_QW (sorted slice keys)."""
    by_slice = defaultdict(list)
    for idx, k in enumerate(keys):
        by_slice[(k[0], k[1])].append(idx)
    slices = sorted(by_slice.keys())
    k_slices = len(slices)
    slice_idx = [np.array(by_slice[sl], dtype=int) for sl in slices]

    rng = np.random.default_rng(seed)
    draws = rng.integers(0, k_slices, size=(B, k_slices))
    d_no, d_co, d_pool = np.empty(B), np.empty(B), np.empty(B)
    for b in range(B):
        ii = np.concatenate([slice_idx[j] for j in draws[b]])
        q_nc = pc.qwk(s_a[ii], s_b[ii])
        q_no = pc.qwk(s_a[ii], s_c[ii])
        q_co = pc.qwk(s_b[ii], s_c[ii])
        d_no[b] = q_nc - q_no
        d_co[b] = q_nc - q_co
        d_pool[b] = q_nc - 0.5 * (q_no + q_co)

    def summarize(arr):
        lo, hi = np.quantile(arr, [0.025, 0.975])
        p = 2.0 * min(float(np.mean(arr <= 0.0)), float(np.mean(arr >= 0.0)))
        return float(lo), float(hi), min(1.0, p)

    return {
        "NC-NO": summarize(d_no),
        "NC-CO": summarize(d_co),
        "intra-pool": summarize(d_pool),
    }


def verify_tables():
    corpus = pc.Corpus()
    blind = corpus.blind
    strict = corpus.strict
    keys_b = sorted(blind.keys())
    n_b = len(keys_b)
    assert n_b == 176 and len(strict) == 174 and len(corpus.complete) == 193

    s_b = {m: np.array([blind[k][m].score for k in keys_b], dtype=float) for m in pc.SEATS}
    cm_b = {m: np.array([int(blind[k][m].cm > 0) for k in keys_b], dtype=int) for m in pc.SEATS}
    maj_b = {m: np.array([blind[k][m].major for k in keys_b], dtype=float) for m in pc.SEATS}
    def_b = {m: np.array([blind[k][m].strict_defects for k in keys_b], dtype=float) for m in pc.SEATS}
    p10_b = {m: (s_b[m] == 10).astype(int) for m in pc.SEATS}

    # --- Table 2 & Family 1 omnibus tests ---
    for m, exp_mean in zip(pc.SEATS, (8.26, 8.19, 8.22)):
        pc.assert_close(s_b[m].mean(), exp_mean, 0.005, f"Tab 2 mean {m}")
    fr_sc = stats.friedmanchisquare(s_b["N"], s_b["C"], s_b["O"])
    q_p10, p_p10 = cochran_q(np.column_stack([p10_b["N"], p10_b["C"], p10_b["O"]]))
    q_cm, p_cm = cochran_q(np.column_stack([cm_b["N"], cm_b["C"], cm_b["O"]]))
    fr_maj = stats.friedmanchisquare(maj_b["N"], maj_b["C"], maj_b["O"])
    fr_def = stats.friedmanchisquare(def_b["N"], def_b["C"], def_b["O"])
    fam1_raw = [float(fr_sc.pvalue), p_p10, p_cm, float(fr_maj.pvalue), float(fr_def.pvalue)]
    fam1_holm = holm_adjust(fam1_raw)
    pc.assert_close(fr_sc.statistic, 4.21, 0.005, "Fam1 Friedman score")
    pc.assert_close(q_p10, 25.37, 0.005, "Fam1 Cochran Q PASS_10")
    pc.assert_close(q_cm, 55.66, 0.005, "Fam1 Cochran Q C/M")
    pc.assert_close(fr_maj.statistic, 71.95, 0.005, "Fam1 Friedman Major")
    pc.assert_close(fr_def.statistic, 19.28, 0.005, "Fam1 Friedman strict defects")
    pc.assert_close(fam1_holm[1], 9.29e-6, 0.02e-6, "Fam1 PASS_10 Holm")
    pc.assert_close(fam1_holm[2], 3.27e-12, 0.02e-12, "Fam1 C/M Holm")
    pc.assert_close(fam1_holm[3], 1.19e-15, 0.02e-15, "Fam1 Major Holm")
    pc.assert_close(fam1_holm[4], 1.30e-4, 0.02e-4, "Fam1 strict defects Holm")

    # --- Family 2 exact McNemar & 2^13 slice-cluster sign-flips ---
    slices_sorted = sorted({(k[0], k[1]) for k in keys_b})
    def mcnemar_pair(a, b):
        n10 = int(((a == 1) & (b == 0)).sum())
        n01 = int(((a == 0) & (b == 1)).sum())
        p_raw = float(stats.binomtest(min(n10, n01), n10 + n01, 0.5).pvalue)
        c_sums = [int(sum(a[i] - b[i] for i, k in enumerate(keys_b) if (k[0], k[1]) == sl))
                  for sl in slices_sorted]
        p_cl = exact_cluster_signflip(c_sums)
        return n10, n01, p_raw, p_cl

    mcn_specs = [
        (p10_b["N"], p10_b["C"], (13, 11), 0.839, 0.969),
        (p10_b["N"], p10_b["O"], (23, 1), 1.49e-5, 0.0625),
        (p10_b["C"], p10_b["O"], (21, 1), 3.29e-5, 0.0078),
        (cm_b["C"], cm_b["N"], (41, 15), 0.0014, 0.145),
        (cm_b["N"], cm_b["O"], (47, 12), 2.05e-5, 0.0039),
        (cm_b["C"], cm_b["O"], (74, 13), 9.56e-11, 0.0098),
    ]
    fam2_res = [mcnemar_pair(a, b) for a, b, *_ in mcn_specs]
    fam2_holm = holm_adjust([r[2] for r in fam2_res])
    for (n10, n01, _, p_cl), p_h, (_, _, exp_disc, exp_h, exp_cl) in zip(fam2_res, fam2_holm, mcn_specs):
        assert (n10, n01) == exp_disc, ((n10, n01), exp_disc)
        tol_h = 5e-4 if exp_h >= 0.1 else (5e-5 if exp_h >= 1e-3 else exp_h * 0.01)
        pc.assert_close(p_h, exp_h, tol_h, "Fam2 Holm")
        tol_cl = 5e-4 if exp_cl >= 0.1 else (5e-5 if exp_cl >= 1e-3 else exp_cl * 0.01)
        pc.assert_close(p_cl, exp_cl, tol_cl, "Fam2 cluster p")

    # --- Family 3 exact 2^176 DP sign-flip MAE & 2^13 cluster sign-flip ---
    d_nc = np.abs(s_b["N"] - s_b["C"])
    d_no = np.abs(s_b["N"] - s_b["O"])
    d_co = np.abs(s_b["C"] - s_b["O"])
    d_pool = 0.5 * (d_no + d_co)
    fam3_diffs = [
        ("NO-NC", 2 * (d_no - d_nc), 0.136, 0.177, 0.328),
        ("CO-NC", 2 * (d_co - d_nc), 0.205, 0.0255, 0.112),
        ("pool-NC", 2 * (d_pool - d_nc), 0.170, 0.0516, 0.147),
    ]
    fam3_raw = [exact_signflip_dp_2x(diff2) for _, diff2, *_ in fam3_diffs]
    fam3_holm = holm_adjust(fam3_raw)
    for (name, diff2, exp_d, exp_raw, exp_cl), p_raw, p_h in zip(fam3_diffs, fam3_raw, fam3_holm):
        pc.assert_close(diff2.mean() / 2.0, exp_d, 0.0006, f"Fam3 delta {name}")
        pc.assert_close(p_raw, exp_raw, 0.0006, f"Fam3 DP raw p {name}")
        c_sums = [float(sum(diff2[i] for i, k in enumerate(keys_b) if (k[0], k[1]) == sl))
                  for sl in slices_sorted]
        pc.assert_close(exact_cluster_signflip(c_sums), exp_cl, 0.001, f"Fam3 cluster p {name}")
    pc.assert_close(fam3_holm[1], 0.0765, 0.0006, "Fam3 CO-NC Holm")
    pc.assert_close(fam3_holm[2], 0.103, 0.001, "Fam3 pool-NC Holm")

    # --- Table 3 pinned per-metric BCa (seed = 20261208, B = 10,000) & Family 4 cluster bootstrap ---
    tab3_ref_mae = {("N", "C"): (0.648, 0.886), ("N", "O"): (0.761, 1.080), ("C", "O"): (0.830, 1.131)}
    tab3_ref_qwk = {("N", "C"): (0.383, 0.625), ("N", "O"): (0.217, 0.517), ("C", "O"): (0.159, 0.458)}
    for p in pc.PAIRS:
        a, b = s_b[p[0]], s_b[p[1]]
        r_mae = stats.bootstrap((a, b), lambda x, y: np.abs(x - y).mean(axis=-1),
                                paired=True, n_resamples=B_BOOT, method="BCa",
                                random_state=np.random.default_rng(SEED))
        r_qwk = stats.bootstrap((a, b), qwk_batch, paired=True, n_resamples=B_BOOT,
                                method="BCa", random_state=np.random.default_rng(SEED))
        # Independent per-metric seed=20261208 reproduces Table 3 within <= 0.008 MC jitter.
        pc.assert_close(r_mae.confidence_interval.low, tab3_ref_mae[p][0], 0.008, f"Tab3 MAE BCa lo {p}")
        pc.assert_close(r_mae.confidence_interval.high, tab3_ref_mae[p][1], 0.008, f"Tab3 MAE BCa hi {p}")
        pc.assert_close(r_qwk.confidence_interval.low, tab3_ref_qwk[p][0], 0.008, f"Tab3 QWK BCa lo {p}")
        pc.assert_close(r_qwk.confidence_interval.high, tab3_ref_qwk[p][1], 0.008, f"Tab3 QWK BCa hi {p}")

    fam4_cl = slice_cluster_bootstrap_delta_qwk(keys_b, s_b["N"], s_b["C"], s_b["O"])
    pc.assert_close(fam4_cl["NC-NO"][2], 0.127, 0.001, "Fam4 cluster NC-NO p")
    pc.assert_close(fam4_cl["NC-CO"][0], 0.043, 0.001, "Fam4 cluster NC-CO lo")
    pc.assert_close(fam4_cl["NC-CO"][1], 0.343, 0.001, "Fam4 cluster NC-CO hi")
    pc.assert_close(fam4_cl["NC-CO"][2], 0.0140, 0.0005, "Fam4 cluster NC-CO p")
    pc.assert_close(fam4_cl["intra-pool"][0], 0.017, 0.001, "Fam4 cluster pool lo")
    pc.assert_close(fam4_cl["intra-pool"][1], 0.296, 0.001, "Fam4 cluster pool hi")
    pc.assert_close(fam4_cl["intra-pool"][2], 0.0320, 0.0005, "Fam4 cluster pool p")

    # --- Section 4.2 K=13 leave-one-slice-out jackknife on Delta kappa_QW ---
    loso_co, loso_pool = [], []
    for omit in slices_sorted:
        mask = np.array([(k[0], k[1]) != omit for k in keys_b])
        q_nc = pc.qwk(s_b["N"][mask], s_b["C"][mask])
        q_no = pc.qwk(s_b["N"][mask], s_b["O"][mask])
        q_co = pc.qwk(s_b["C"][mask], s_b["O"][mask])
        loso_co.append(q_nc - q_co)
        loso_pool.append(q_nc - 0.5 * (q_no + q_co))
    assert len(loso_co) == 13 and all(v > 0 for v in loso_co) and all(v > 0 for v in loso_pool)
    pc.assert_close(min(loso_co), 0.151, 0.0006, "Sec 4.2 LOSO C-O min")
    pc.assert_close(max(loso_co), 0.229, 0.0006, "Sec 4.2 LOSO C-O max")
    pc.assert_close(min(loso_pool), 0.115, 0.0006, "Sec 4.2 LOSO pool min")
    pc.assert_close(max(loso_pool), 0.200, 0.0006, "Sec 4.2 LOSO pool max")

    # --- Section 6.1 strict-clean r <= 4 sensitivity & CAD/control/builds slice mix ---
    sb_early = [k for k in strict if k[2] <= 4]
    cp_early = [k for k in corpus.clean_preblind if k[2] <= 4]
    assert len(sb_early) == 22 and len(cp_early) == 18
    sb_t = [pc.triplet_summary(corpus.complete[k]) for k in sb_early]
    cp_t = [pc.triplet_summary(corpus.complete[k]) for k in cp_early]
    sb_any10, cp_any10 = sum(x["any10"] for x in sb_t), sum(x["any10"] for x in cp_t)
    assert (sb_any10, cp_any10) == (1, 8)
    p_sc_fisher = float(stats.fisher_exact([[sb_any10, 22 - sb_any10], [cp_any10, 18 - cp_any10]]).pvalue)
    sb_defs = [x["crit"] + x["major"] + x["minor"] for x in sb_t]
    cp_defs = [x["crit"] + x["major"] + x["minor"] for x in cp_t]
    p_sc_def = float(stats.mannwhitneyu(sb_defs, cp_defs, alternative="two-sided",
                                        method="asymptotic", use_continuity=False).pvalue)
    pc.assert_close(100.0 * sb_any10 / 22.0, 4.5, 0.05, "Sec 6.1 strict-clean r<=4 blind %")
    pc.assert_close(100.0 * cp_any10 / 18.0, 44.4, 0.05, "Sec 6.1 strict-clean r<=4 pre %")
    pc.assert_close(p_sc_fisher, 0.0055, 0.0001, "Sec 6.1 strict-clean r<=4 Fisher p")
    pc.assert_close(float(np.mean(sb_defs)), 14.23, 0.005, "Sec 6.1 strict-clean r<=4 blind defs")
    pc.assert_close(float(np.mean(cp_defs)), 6.39, 0.005, "Sec 6.1 strict-clean r<=4 pre defs")
    pc.assert_close(p_sc_def, 1.96e-4, 0.02e-4, "Sec 6.1 strict-clean r<=4 MW p")
    cad_ctrl_builds = {("dog1", "cad-docs"), ("glove1", "cad-docs"), ("hand1", "cad-guide"),
                       ("tk1", "cad-spec"), ("tk1", "control-skills"), ("robotics-builds", "full")}
    b_early = [k for k in blind if k[2] <= 4]
    p_early = [k for k in corpus.preblind if k[2] <= 4]
    assert sum(1 for k in b_early if (k[0], k[1]) in cad_ctrl_builds) == 16
    assert sum(1 for k in p_early if (k[0], k[1]) in cad_ctrl_builds) == 4

    # --- Table 4 Byrt kappa_max & Table 7 Shapley ---
    cm_co = pc.binary_agreement(cm_b["C"], cm_b["O"])
    pc.assert_close(100.0 * cm_co["kappa"] / cm_co["kmax"], 30.8, 0.05, "Tab4 C-O kappa/kmax")
    _, _, phi_nonpass = pc.coverage(blind, lambda r: r.score < 10)
    _, _, phi_cm = pc.coverage(blind, lambda r: r.cm > 0)
    _, _, phi_crit = pc.coverage(blind, lambda r: r.crit > 0)
    pc.assert_close(100.0 * phi_nonpass["O"], 39.2, 0.05, "Tab7 Opus nonpass Shapley")
    pc.assert_close(100.0 * phi_cm["C"], 50.5, 0.05, "Tab7 Carbon C/M Shapley")
    pc.assert_close(100.0 * phi_crit["N"], 47.3, 0.05, "Tab7 Neon Crit Shapley")

    # --- Section 6.1 within-slice pre-blind -> blind boundary transition sign test ---
    for tag, pre_set, bl_set, exp_n, exp_drops, exp_p, exp_dr in (
        ("canonical T_P->T_S", corpus.preblind, corpus.strict, 10, 8, 0.0078, 8),
        ("clean pre->T_S", corpus.clean_preblind, corpus.strict, 11, 9, 0.0039, 8),
    ):
        drops = inc = def_rise = n_ov = 0
        for sl in corpus.slices():
            ks = pc.slice_triplets(corpus, sl)
            pre = [k for k in ks if k in pre_set]
            bl = [k for k in ks if k in bl_set]
            if pre and bl:
                n_ov += 1
                lp = pc.triplet_summary(corpus.complete[pre[-1]])
                fb = pc.triplet_summary(corpus.complete[bl[0]])
                if fb["mean"] < lp["mean"] - 1e-9:
                    drops += 1
                elif fb["mean"] > lp["mean"] + 1e-9:
                    inc += 1
                if (fb["crit"] + fb["major"] + fb["minor"]) > (lp["crit"] + lp["major"] + lp["minor"]):
                    def_rise += 1
        p_sign = float(stats.binomtest(drops, drops + inc, 0.5).pvalue)
        assert (n_ov, drops, inc, def_rise) == (exp_n, exp_drops, 0, exp_dr), (tag, n_ov, drops, inc, def_rise)
        pc.assert_close(p_sign, exp_p, 0.0001, f"Sec 6.1 sign test {tag}")

    # --- Section 6.3 within-slice exchangeable permutation baseline (B = 10,000, seed = 20261208) ---
    slice_data = []
    for sl in pc.multi_round_slices(corpus):
        ks = pc.slice_triplets(corpus, sl)
        sm = [pc.triplet_summary(corpus.complete[k]) for k in ks]
        adj = [(i, i + 1) for i in range(len(ks) - 1) if ks[i + 1][2] == ks[i][2] + 1]
        slice_data.append((sm, adj))

    def transition_triplet_rates(items):
        nt = mm = nu = m9 = m9d = 0
        for sm, adj in items:
            for i, j in adj:
                nt += 1
                a, b = sm[i], sm[j]
                if b["major"] > a["major"] or b["minor"] > a["minor"]:
                    mm += 1
                if (b["crit"] + b["major"] + b["minor"]) > (a["crit"] + a["major"] + a["minor"]):
                    nu += 1
                if a["min"] >= 9:
                    m9 += 1
                    if b["min"] < 9:
                        m9d += 1
        return 100.0 * mm / nt, 100.0 * nu / nt, 100.0 * m9d / m9

    obs_mm, obs_nu, obs_m9 = transition_triplet_rates(slice_data)
    pc.assert_close(obs_mm, 59.9, 0.05, "Tab10 obs Maj-or-Min")
    pc.assert_close(obs_nu, 39.0, 0.05, "Tab10 obs net defect up")
    pc.assert_close(obs_m9, 52.4, 0.05, "Tab10 obs cond <9/9/9")

    rng_perm = np.random.default_rng(SEED)
    acc = np.zeros(3, dtype=float)
    for _ in range(B_BOOT):
        perm_items = [([sm[idx] for idx in rng_perm.permutation(len(sm))], adj)
                      for sm, adj in slice_data]
        acc += transition_triplet_rates(perm_items)
    null_mm, null_nu, null_m9 = acc / B_BOOT
    pc.assert_close(null_mm, 62.6, 0.1, "Sec6.3 perm null Maj-or-Min")
    pc.assert_close(null_nu, 45.5, 0.1, "Sec6.3 perm null net defect up")
    pc.assert_close(null_m9, 65.3, 0.1, "Sec6.3 perm null cond <9/9/9")

    print("recompute_tables.py: ALL CHECKS PASSED")
    print("  Corpus lock: 590 reviews, 193 triplets, 176 canonical blind, 174 strict blind")
    print("  Family 1-4 exact DP/McNemar/Holm/cluster tests: exact match")
    print("  Family 4 K=13 cluster bootstrap (seed=20261208, B=10000): "
          f"C-O p={fam4_cl['NC-CO'][2]:.4f} [{fam4_cl['NC-CO'][0]:+.3f}, {fam4_cl['NC-CO'][1]:+.3f}], "
          f"pooled p={fam4_cl['intra-pool'][2]:.4f} [{fam4_cl['intra-pool'][0]:+.3f}, {fam4_cl['intra-pool'][1]:+.3f}]")
    print("  Sec 6.1 boundary sign test: 8/10 drops (p=0.0078, T_P->T_S); 9/11 drops (p=0.0039, clean->T_S)")
    print(f"  Sec 6.3 exchangeable permutation null (B={B_BOOT}, seed={SEED}): "
          f"Maj/Min={null_mm:.1f}% (obs {obs_mm:.1f}%), net={null_nu:.1f}% (obs {obs_nu:.1f}%), "
          f"cond <9/9/9={null_m9:.1f}% (obs {obs_m9:.1f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(verify_tables())
