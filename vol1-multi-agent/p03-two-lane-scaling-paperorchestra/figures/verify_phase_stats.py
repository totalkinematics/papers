#!/usr/bin/env python3
"""Deterministic reproduction of Section 5.3 Phase 2 vs. Phase 4 statistics.

Pins the exact dispatch order of the 173 locked single-attempt reports
(47 Phase 2 overnight runs and 126 unmodified pre-18:00 Phase 4 afternoon runs)
at the 2026-12-08 18:58:26 EST lock so NumPy default_rng(20261208) reproduces
both 10,000-resample bootstrap 95% CIs, seat-level and round-clustered
Mann-Whitney U tests, and the exact 8/8 matched-slice sign test to 0.00 min.

Run from the paper root:
    python3 -B figures/verify_phase_stats.py
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import numpy as np
from scipy.stats import binomtest, mannwhitneyu

# Locked single-attempt durations (phase, repo, slice, round, seat, duration_s)
# in canonical dispatch order (launchedAt ascending at the 18:58:26 EST lock).
LOCKED_RECORDS = (
    (2, 'hand1', 'firmware-app', 16, 'neon', 1199.654835),
    (2, 'hand1', 'firmware-app', 16, 'carbon', 1635.629799),
    (2, 'tk1', 'control-skills', 5, 'neon', 1937.22668),
    (2, 'tk1', 'control-skills', 5, 'carbon', 2910.237256),
    (2, 'tk1', 'control-skills', 5, 'opus', 2589.267763),
    (2, 'glove1', 'firmware-app', 16, 'neon', 1577.976823),
    (2, 'glove1', 'firmware-app', 16, 'carbon', 1360.85223),
    (2, 'glove1', 'firmware-app', 16, 'opus', 1817.554482),
    (2, 'hand1', 'cad-guide', 5, 'neon', 1878.094965),
    (2, 'hand1', 'cad-guide', 5, 'carbon', 2250.911391),
    (2, 'hand1', 'cad-guide', 5, 'opus', 1611.826053),
    (2, 'hand1', 'firmware-app', 17, 'neon', 1425.530738),
    (2, 'hand1', 'firmware-app', 17, 'carbon', 1563.830485),
    (2, 'hand1', 'firmware-app', 17, 'opus', 1231.093003),
    (2, 'tk1', 'cad-spec', 5, 'neon', 2060.504869),
    (2, 'tk1', 'cad-spec', 5, 'carbon', 2065.962611),
    (2, 'tk1', 'cad-spec', 5, 'opus', 2200.112498),
    (2, 'tk1', 'sim-kinebench-ios', 10, 'neon', 2355.663788),
    (2, 'tk1', 'sim-kinebench-ios', 10, 'carbon', 2402.838665),
    (2, 'tk1', 'sim-kinebench-ios', 10, 'opus', 2704.77185),
    (2, 'tk1', 'power-bom-docs', 10, 'neon', 1069.250253),
    (2, 'tk1', 'power-bom-docs', 10, 'carbon', 1776.045553),
    (2, 'tk1', 'power-bom-docs', 10, 'opus', 1472.742286),
    (2, 'hand1', 'firmware-app', 18, 'neon', 934.061267),
    (2, 'hand1', 'firmware-app', 18, 'carbon', 1262.302025),
    (2, 'hand1', 'firmware-app', 18, 'opus', 1597.96086),
    (2, 'dog1', 'firmware-pi-sim-app', 16, 'neon', 1039.951211),
    (2, 'dog1', 'firmware-pi-sim-app', 16, 'carbon', 1936.52548),
    (2, 'dog1', 'firmware-pi-sim-app', 16, 'opus', 1599.416035),
    (2, 'tk1', 'power-bom-docs', 11, 'neon', 971.575492),
    (2, 'tk1', 'power-bom-docs', 11, 'carbon', 1281.225342),
    (2, 'tk1', 'power-bom-docs', 11, 'opus', 2549.795174),
    (2, 'glove1', 'firmware-app', 17, 'neon', 931.16832),
    (2, 'glove1', 'firmware-app', 17, 'carbon', 1522.205253),
    (2, 'glove1', 'firmware-app', 17, 'opus', 1573.706956),
    (2, 'tk1', 'sim-kinebench-ios', 11, 'neon', 1801.860239),
    (2, 'tk1', 'sim-kinebench-ios', 11, 'carbon', 1904.206951),
    (2, 'tk1', 'sim-kinebench-ios', 11, 'opus', 2439.154168),
    (2, 'hand1', 'firmware-app', 19, 'neon', 797.109297),
    (2, 'hand1', 'firmware-app', 19, 'carbon', 1944.76579),
    (2, 'hand1', 'firmware-app', 19, 'opus', 1420.457846),
    (2, 'tk1', 'power-bom-docs', 12, 'neon', 1073.660609),
    (2, 'tk1', 'power-bom-docs', 12, 'carbon', 1274.879552),
    (2, 'tk1', 'power-bom-docs', 12, 'opus', 1676.700994),
    (2, 'dog1', 'firmware-pi-sim-app', 17, 'neon', 1360.415905),
    (2, 'dog1', 'firmware-pi-sim-app', 17, 'carbon', 1121.140998),
    (2, 'dog1', 'firmware-pi-sim-app', 17, 'opus', 2218.026953),
    (4, 'tk1', 'power-bom-docs', 18, 'neon', 1645.512905),
    (4, 'tk1', 'power-bom-docs', 18, 'carbon', 2548.863248),
    (4, 'tk1', 'power-bom-docs', 18, 'opus', 3689.955101),
    (4, 'hand1', 'cad-guide', 10, 'neon', 1577.689783),
    (4, 'hand1', 'cad-guide', 10, 'carbon', 3108.284782),
    (4, 'hand1', 'cad-guide', 10, 'opus', 2167.05664),
    (4, 'tk1', 'sim-kinebench-ios', 16, 'neon', 1655.99972),
    (4, 'tk1', 'sim-kinebench-ios', 16, 'carbon', 1828.589073),
    (4, 'tk1', 'sim-kinebench-ios', 16, 'opus', 5847.635866),
    (4, 'dog1', 'firmware-pi-sim-app', 26, 'neon', 1364.60614),
    (4, 'dog1', 'firmware-pi-sim-app', 26, 'carbon', 1930.328797),
    (4, 'dog1', 'firmware-pi-sim-app', 26, 'opus', 1994.123535),
    (4, 'robotics-builds', 'full', 6, 'neon', 1410.960997),
    (4, 'robotics-builds', 'full', 6, 'carbon', 1496.732369),
    (4, 'robotics-builds', 'full', 6, 'opus', 2276.194589),
    (4, 'hand1', 'firmware-app', 28, 'neon', 1339.085732),
    (4, 'hand1', 'firmware-app', 28, 'carbon', 2104.169579),
    (4, 'hand1', 'firmware-app', 28, 'opus', 2438.05559),
    (4, 'glove1', 'cad-docs', 10, 'neon', 3231.601447),
    (4, 'glove1', 'cad-docs', 10, 'carbon', 5117.441404),
    (4, 'glove1', 'cad-docs', 10, 'opus', 2533.550092),
    (4, 'tk1', 'cad-spec', 9, 'neon', 2556.681787),
    (4, 'tk1', 'cad-spec', 9, 'carbon', 2203.456707),
    (4, 'tk1', 'cad-spec', 9, 'opus', 2130.882988),
    (4, 'glove1', 'firmware-app', 27, 'neon', 1192.849396),
    (4, 'glove1', 'firmware-app', 27, 'carbon', 1707.074777),
    (4, 'glove1', 'firmware-app', 27, 'opus', 2035.322574),
    (4, 'dog1', 'firmware-pi-sim-app', 27, 'neon', 1091.764789),
    (4, 'dog1', 'firmware-pi-sim-app', 27, 'carbon', 1974.706512),
    (4, 'dog1', 'firmware-pi-sim-app', 27, 'opus', 1579.614984),
    (4, 'robotics-builds', 'full', 7, 'neon', 1718.644737),
    (4, 'robotics-builds', 'full', 7, 'carbon', 2096.910681),
    (4, 'robotics-builds', 'full', 7, 'opus', 1777.854854),
    (4, 'tk1', 'power-bom-docs', 19, 'neon', 1536.57074),
    (4, 'tk1', 'power-bom-docs', 19, 'carbon', 1506.050417),
    (4, 'tk1', 'power-bom-docs', 19, 'opus', 2757.681872),
    (4, 'hand1', 'firmware-app', 29, 'neon', 1984.927376),
    (4, 'hand1', 'firmware-app', 29, 'carbon', 2638.127888),
    (4, 'hand1', 'firmware-app', 29, 'opus', 2691.461431),
    (4, 'tk1', 'sim-kinebench-ios', 17, 'neon', 1471.918545),
    (4, 'tk1', 'sim-kinebench-ios', 17, 'carbon', 2115.275412),
    (4, 'tk1', 'sim-kinebench-ios', 17, 'opus', 2777.469006),
    (4, 'hand1', 'cad-guide', 11, 'neon', 1999.425279),
    (4, 'hand1', 'cad-guide', 11, 'carbon', 2525.357074),
    (4, 'hand1', 'cad-guide', 11, 'opus', 1885.545174),
    (4, 'glove1', 'firmware-app', 28, 'neon', 1015.256025),
    (4, 'glove1', 'firmware-app', 28, 'carbon', 1268.913439),
    (4, 'glove1', 'firmware-app', 28, 'opus', 1973.475544),
    (4, 'dog1', 'firmware-pi-sim-app', 28, 'neon', 1016.954148),
    (4, 'dog1', 'firmware-pi-sim-app', 28, 'carbon', 2081.677519),
    (4, 'dog1', 'firmware-pi-sim-app', 28, 'opus', 2466.248936),
    (4, 'tk1', 'cad-spec', 10, 'neon', 2032.909298),
    (4, 'tk1', 'cad-spec', 10, 'carbon', 3729.225296),
    (4, 'tk1', 'cad-spec', 10, 'opus', 7448.406597),
    (4, 'robotics-builds', 'full', 8, 'neon', 1070.728289),
    (4, 'robotics-builds', 'full', 8, 'carbon', 1772.598801),
    (4, 'robotics-builds', 'full', 8, 'opus', 1303.793166),
    (4, 'dog1', 'cad-docs', 9, 'neon', 2388.670433),
    (4, 'dog1', 'cad-docs', 9, 'carbon', 7806.003691),
    (4, 'dog1', 'cad-docs', 9, 'opus', 7915.884315),
    (4, 'glove1', 'firmware-app', 29, 'neon', 1323.412579),
    (4, 'glove1', 'firmware-app', 29, 'carbon', 1503.531759),
    (4, 'glove1', 'firmware-app', 29, 'opus', 2358.801057),
    (4, 'tk1', 'control-skills', 9, 'neon', 5057.474739),
    (4, 'tk1', 'control-skills', 9, 'carbon', 7287.458049),
    (4, 'tk1', 'control-skills', 9, 'opus', 2923.182679),
    (4, 'tk1', 'sim-kinebench-ios', 18, 'neon', 2686.087895),
    (4, 'tk1', 'sim-kinebench-ios', 18, 'carbon', 2053.594905),
    (4, 'tk1', 'sim-kinebench-ios', 18, 'opus', 2131.723239),
    (4, 'tk1', 'power-bom-docs', 20, 'neon', 3376.10973),
    (4, 'tk1', 'power-bom-docs', 20, 'carbon', 2691.594166),
    (4, 'tk1', 'power-bom-docs', 20, 'opus', 2044.462951),
    (4, 'dog1', 'firmware-pi-sim-app', 29, 'neon', 830.816974),
    (4, 'dog1', 'firmware-pi-sim-app', 29, 'carbon', 1759.415198),
    (4, 'dog1', 'firmware-pi-sim-app', 29, 'opus', 1913.28634),
    (4, 'glove1', 'firmware-app', 30, 'neon', 1075.219828),
    (4, 'glove1', 'firmware-app', 30, 'carbon', 2778.00982),
    (4, 'glove1', 'firmware-app', 30, 'opus', 2459.946405),
    (4, 'robotics-builds', 'full', 9, 'neon', 2488.919781),
    (4, 'robotics-builds', 'full', 9, 'carbon', 1543.859278),
    (4, 'robotics-builds', 'full', 9, 'opus', 2899.115705),
    (4, 'hand1', 'cad-guide', 12, 'neon', 3556.963986),
    (4, 'hand1', 'cad-guide', 12, 'carbon', 3761.166992),
    (4, 'hand1', 'cad-guide', 12, 'opus', 2339.983837),
    (4, 'glove1', 'cad-docs', 11, 'neon', 4007.284404),
    (4, 'glove1', 'cad-docs', 11, 'carbon', 8337.270056),
    (4, 'glove1', 'cad-docs', 11, 'opus', 3495.358206),
    (4, 'hand1', 'firmware-app', 30, 'neon', 2398.500524),
    (4, 'hand1', 'firmware-app', 30, 'carbon', 3832.672509),
    (4, 'hand1', 'firmware-app', 30, 'opus', 3465.845748),
    (4, 'dog1', 'firmware-pi-sim-app', 30, 'neon', 1213.831767),
    (4, 'dog1', 'firmware-pi-sim-app', 30, 'carbon', 3166.572461),
    (4, 'dog1', 'firmware-pi-sim-app', 30, 'opus', 2188.640955),
    (4, 'tk1', 'cad-spec', 11, 'neon', 3984.475121),
    (4, 'tk1', 'cad-spec', 11, 'carbon', 4213.559313),
    (4, 'tk1', 'cad-spec', 11, 'opus', 2949.109011),
    (4, 'glove1', 'firmware-app', 31, 'neon', 1568.215631),
    (4, 'glove1', 'firmware-app', 31, 'carbon', 1881.463955),
    (4, 'glove1', 'firmware-app', 31, 'opus', 4256.430396),
    (4, 'tk1', 'sim-kinebench-ios', 19, 'neon', 3327.783743),
    (4, 'tk1', 'sim-kinebench-ios', 19, 'carbon', 2843.399856),
    (4, 'tk1', 'sim-kinebench-ios', 19, 'opus', 2848.95599),
    (4, 'tk1', 'power-bom-docs', 21, 'neon', 1943.154864),
    (4, 'tk1', 'power-bom-docs', 21, 'carbon', 8892.174748),
    (4, 'tk1', 'power-bom-docs', 21, 'opus', 2617.826491),
    (4, 'robotics-builds', 'full', 10, 'neon', 1218.329764),
    (4, 'robotics-builds', 'full', 10, 'carbon', 1676.551045),
    (4, 'robotics-builds', 'full', 10, 'opus', 1829.730423),
    (4, 'hand1', 'cad-guide', 13, 'neon', 1743.159896),
    (4, 'hand1', 'cad-guide', 13, 'carbon', 2397.494537),
    (4, 'hand1', 'cad-guide', 13, 'opus', 2440.17061),
    (4, 'dog1', 'firmware-pi-sim-app', 31, 'neon', 1198.94766),
    (4, 'dog1', 'firmware-pi-sim-app', 31, 'carbon', 1535.020062),
    (4, 'dog1', 'firmware-pi-sim-app', 31, 'opus', 5671.715537),
    (4, 'robotics-builds', 'full', 11, 'neon', 1056.653365),
    (4, 'robotics-builds', 'full', 11, 'carbon', 1837.161303),
    (4, 'robotics-builds', 'full', 11, 'opus', 3692.277403),
    (4, 'hand1', 'firmware-app', 31, 'neon', 2100.491721),
    (4, 'hand1', 'firmware-app', 31, 'carbon', 4396.276257),
    (4, 'hand1', 'firmware-app', 31, 'opus', 2942.946846),
    (4, 'glove1', 'firmware-app', 32, 'neon', 2505.792378),
    (4, 'glove1', 'firmware-app', 32, 'carbon', 4321.274994),
    (4, 'glove1', 'firmware-app', 32, 'opus', 1736.920325),
    (4, 'tk1', 'sim-kinebench-ios', 20, 'neon', 1969.770637),
    (4, 'tk1', 'sim-kinebench-ios', 20, 'carbon', 3719.437732),
    (4, 'tk1', 'sim-kinebench-ios', 20, 'opus', 2740.292513),
)


def round_medians(records):
    grouped = defaultdict(list)
    for _ph, repo, slc, rnd, _seat, dur_s in records:
        grouped[(repo, slc, rnd)].append(dur_s / 60.0)
    return [float(np.median(grouped[k])) for k in sorted(grouped)]


def verify():
    p2_recs = [r for r in LOCKED_RECORDS if r[0] == 2]
    p4_recs = [r for r in LOCKED_RECORDS if r[0] == 4]
    shared_slices = {(r[1], r[2]) for r in p2_recs}
    p4_shared_recs = [r for r in p4_recs if (r[1], r[2]) in shared_slices]

    a2 = np.array([r[5] / 60.0 for r in p2_recs], dtype=float)
    a4 = np.array([r[5] / 60.0 for r in p4_recs], dtype=float)
    a4s = np.array([r[5] / 60.0 for r in p4_shared_recs], dtype=float)

    assert len(a2) == 47 and len(a4) == 126 and len(a4s) == 99
    assert len(shared_slices) == 8

    # Shared RNG stream 20261208: first 10,000 draws for all pre-18:00 Phase 4 vs Phase 2,
    # followed by the next 10,000 draws on the same stream for the 8 shared slices.
    rng = np.random.default_rng(20261208)
    b_all = np.array([
        np.median(rng.choice(a4, len(a4), replace=True))
        - np.median(rng.choice(a2, len(a2), replace=True))
        for _ in range(10000)
    ])
    b_shared = np.array([
        np.median(rng.choice(a4s, len(a4s), replace=True))
        - np.median(rng.choice(a2, len(a2), replace=True))
        for _ in range(10000)
    ])
    ci_all = tuple(round(float(v), 2) for v in np.percentile(b_all, [2.5, 97.5]))
    ci_shared = tuple(round(float(v), 2) for v in np.percentile(b_shared, [2.5, 97.5]))

    u_all, p_all = mannwhitneyu(a4, a2, alternative="two-sided")
    u_shared, p_shared = mannwhitneyu(a4s, a2, alternative="two-sided")

    # Exact matched-slice sign test (8 shared slices).
    slower = 0
    for sl in sorted(shared_slices):
        m2 = float(np.median([r[5] / 60.0 for r in p2_recs if (r[1], r[2]) == sl]))
        m4 = float(np.median([r[5] / 60.0 for r in p4_shared_recs if (r[1], r[2]) == sl]))
        if m4 > m2:
            slower += 1
    p_sign = float(binomtest(slower, len(shared_slices), 0.5, alternative="two-sided").pvalue)

    # Round-clustered Mann-Whitney tests on independent (repo, slice, round) medians.
    rm2 = round_medians(p2_recs)
    rm4 = round_medians(p4_recs)
    rm4s = round_medians(p4_shared_recs)
    ur_all, pr_all = mannwhitneyu(rm4, rm2, alternative="two-sided")
    ur_shared, pr_shared = mannwhitneyu(rm4s, rm2, alternative="two-sided")

    shift_all = round(float(np.median(a4) - np.median(a2)), 2)
    shift_shared = round(float(np.median(a4s) - np.median(a2)), 2)
    rshift_all = round(float(np.median(rm4) - np.median(rm2)), 2)
    rshift_shared = round(float(np.median(rm4s) - np.median(rm2)), 2)

    assert round(float(np.median(a2)), 2) == 26.66
    assert round(float(np.median(a4)), 2) == 36.30
    assert round(float(np.median(a4s)), 2) == 36.48
    assert shift_all == 9.64 and ci_all == (4.78, 14.77)
    assert shift_shared == 9.82 and ci_shared == (4.82, 15.41)
    assert int(round(u_all)) == 4350 and abs(p_all - 2.1546e-6) < 1e-8
    assert int(round(u_shared)) == 3471 and abs(p_shared - 1.6536e-6) < 1e-8
    assert slower == 8 and abs(p_sign - 0.0078125) < 1e-9
    assert len(rm2) == 16 and len(rm4) == 42 and len(rm4s) == 33
    assert rshift_all == 11.34 and int(round(ur_all)) == 548 and abs(pr_all - 2.3368e-4) < 1e-6
    assert rshift_shared == 11.52 and int(round(ur_shared)) == 441 and abs(pr_shared - 1.6789e-4) < 1e-6

    summary = {
        "seed_stream": 20261208,
        "n_phase2": len(a2),
        "n_phase4_pre18": len(a4),
        "n_phase4_shared": len(a4s),
        "seat_all": {"shift_min": shift_all, "ci95_min": list(ci_all), "U": int(round(u_all)), "p": round(float(p_all), 9)},
        "seat_shared": {"shift_min": shift_shared, "ci95_min": list(ci_shared), "U": int(round(u_shared)), "p": round(float(p_shared), 9), "sign_slower": f"{slower}/{len(shared_slices)}", "sign_p": round(p_sign, 6)},
        "round_all": {"rounds": [len(rm2), len(rm4)], "shift_min": rshift_all, "U": int(round(ur_all)), "p": round(float(pr_all), 7)},
        "round_shared": {"rounds": [len(rm2), len(rm4s)], "shift_min": rshift_shared, "U": int(round(ur_shared)), "p": round(float(pr_shared), 7)},
        "status": "PASS",
    }
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = ap.parse_args(argv)
    summary = verify()
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print("verify_phase_stats: PASS (seed=20261208, n=47/126/99, "
              f"CI_all={summary['seat_all']['ci95_min']}, "
              f"CI_shared={summary['seat_shared']['ci95_min']}, "
              f"round_U={summary['round_all']['U']}/{summary['round_shared']['U']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
