"""Shared data, manuscript checks, drawing helpers and layout audit for P03.

Every plotted number lives in this module as a constant traced to a table,
equation or sentence of ../sections/*.tex.  verify_against_manuscript()
re-reads those sections and fails on any plotted value the manuscript does
not print; cross_check_dossier() compares the same values with the series
telemetry dossier (paper1-blind-council-scaling/evidence/scaling_telemetry.json)
when it is available.  All paths are resolved relative to this file.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import re
import sys
import warnings
from pathlib import Path

for _key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
             "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_key, "1")
os.environ.setdefault("MPLBACKEND", "Agg")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.text as mtext  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.layout_engine import PlaceHolderLayoutEngine  # noqa: E402
from matplotlib.patches import FancyBboxPatch, PathPatch, Polygon  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from matplotlib.transforms import Bbox  # noqa: E402

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
PAPERS = PAPER.parents[1]
SECTIONS = PAPER / "sections"
DOSSIER = Path(os.environ.get(
    "P03_TELEMETRY_JSON",
    PAPERS / "paper1-blind-council-scaling" / "evidence" / "scaling_telemetry.json"))
sys.path.insert(0, str(PAPERS / "_design_system"))
import tk_plot_style as tk  # noqa: E402

# ---------------------------------------------------------------------------
# Palette (tk_plot_style tokens only) and house measures
# ---------------------------------------------------------------------------
P = tk.TK_PALETTE
INK, SLATEDEEP, SLATE, HAIR, GRID = P["ink"], P["slatedeep"], P["slate"], P["hair"], P["grid"]
COBALT, VERMILION, GREEN, AMBER = P["cobalt"], P["vermilion"], P["green"], P["amber"]
WHITE = "#FFFFFF"
DASH = tk.TK_DASHES
LW_DATA = tk.LINE_WIDTHS_PT["data"]
LW_AXIS = tk.LINE_WIDTHS_PT["axis"]
LW_LEADER = tk.LINE_WIDTHS_PT["leader"]
LW_STRUCT = LW_AXIS
FS_LABEL = tk.FONT_SIZES_PT["label"]
FS_TICK = tk.FONT_SIZES_PT["tick"]
FS_NOTE = 7.0
PNG_DPI = 600
HEAD_LEN, HEAD_HALF = 0.058, 0.025  # inches


def mix(color, frac):
    """Opaque tint: `frac` of `color` over white (the series never uses alpha)."""
    r, g, b = mcolors.to_rgb(color)
    return mcolors.to_hex((1 - frac + frac * r, 1 - frac + frac * g,
                           1 - frac + frac * b)).upper()


LV_TINT = mix(SLATE, 0.12)
LR_TINT = mix(COBALT, 0.12)
LV_FILL = mix(SLATE, 0.38)
LR_FILL = mix(COBALT, 0.38)
SEATS = {  # colour, marker, dashes; fixed across every figure
    "Opus": (VERMILION, "^", DASH["vermilion"]),
    "Carbon": (GREEN, "s", DASH["green"]),
    "Neon": (COBALT, "o", DASH["cobalt"]),
}
MINUS, EN, TIMES = "\u2212", "\u2013", "\u00d7"

# ---------------------------------------------------------------------------
# Data.  Values copy the manuscript (sections/*.tex) digit for digit; the
# label after each block names the table or sentence it comes from.
# ---------------------------------------------------------------------------
# 03 sec. "memory budget"; eq:reason_cap; 04/05 host description.
HOST_CORES, HOST_P, HOST_E, HOST_GIB, KNEE = 15, 5, 10, 24.0, 15
F_V, F_R, F_RESERVE = 0.35, 0.40, 0.25
LV_GIB, LR_GIB = 8.40, 9.60
M_R_PLAN_GIB, LR_RAM_AGENTS = 0.10, 96
POLICY, ENVELOPE, CLIFF = (45, 80), (55, 75), 130
# 03/05: Verification Lane top-5 RSS, cores; Reasoning Lane range.
LV_MIB = (2426.5, 1818.2, 1389.7, 865.0, 598.6)
LV_CORES = (1.00, 2.87)
LR_MIB = (61.1, 130.6)
MEM_RATIO, CPU_RATIO = (18.6, 39.7), 28.7
# tab:host_sweep: id, procs, GiB, MiB/agent, load 1 m, free RAM %.
SWEEP = (
    ("P1", 18, 2.02, 115.0, 7.89, None),
    ("P2", 48, 6.12, 130.6, 10.85, 41),
    ("P3", 90, 8.74, 99.4, 5.74, 39),
    ("P4", 130, 9.57, 75.4, 20.43, 34),
    ("P5", 95, 5.67, 61.1, 10.44, 33),
)
SNAPS = (  # id, clock (EST), procs, GiB, MiB/agent, load 1/5/15 m
    ("S1", "11:50:59", 21, 1.75, 85.2, (15.01, 17.91, 29.41)),
    ("S2", "18:44:10", 18, 1.76, 100.1, (35.27, 50.82, 74.60)),
)
RSS_DROP_PCT, LOAD_DROP_PCT = -53.2, -48.9
# tab:rpm_batching_grid: L* and safe cap floor(0.80 L*) per RPM and W_turn.
W_TURN = (10, 30, 48, 60)
REGIMES = ("chattering", "unbatched", "batched", "deep")
RPM_LEVELS = (60, 100, 120)
L_STAR = {60: (10.0, 30.0, 48.0, 60.0), 100: (16.7, 50.0, 80.0, 100.0),
          120: (20.0, 60.0, 96.0, 120.0)}
SAFE_CAP = {60: (8, 24, 38, 48), 100: (13, 40, 64, 80), 120: (16, 48, 76, 96)}
F_L_RANGE, F_L_NOMINAL = (0.65, 0.85), 0.80
# 03 eq:convoy_delay, eq:task_turnaround and the 1,000-agent paragraph.
# W_turn in [45, 60] s at 100 RPM => L* in [75, 100], 20-turn unthrottled 15-20 min,
# 1,000-agent cycle 600 s (wait 540-555 s), exact convoy 10.0x-13.3x.
POOL = (75, 100)
SWARM_N, SWARM_CYCLE_S, SWARM_RPM = 1000, 600, 100
CONVOY = (10.0, 13.3)
SWARM_WS_GIB = 60
# 08 tab:32h_timeline: hour, seats, sub-batches, n completed, median, max (min).
HOURLY = (
    ("12-07 11:00", 11, 4, 6, 41.90, 49.83), ("12-07 12:00", 15, 5, 13, 23.08, 38.49),
    ("12-07 13:00", 30, 10, 30, 37.68, 90.69), ("12-07 14:00", 21, 7, 17, 13.20, 54.97),
    ("12-07 15:00", 25, 9, 9, 28.09, 49.88), ("12-07 16:00", 21, 7, 21, 31.35, 67.49),
    ("12-07 17:00", 18, 6, 18, 29.70, 79.43), ("12-07 18:00", 27, 9, 27, 30.23, 120.92),
    ("12-07 19:00", 15, 5, 15, 27.33, 98.01), ("12-07 20:00", 15, 5, 14, 26.36, 59.12),
    ("12-07 21:00", 22, 8, 20, 29.46, 52.53), ("12-07 22:00", 24, 8, 24, 29.25, 67.62),
    ("12-07 23:00", 21, 7, 21, 24.89, 81.54), ("12-08 00:00", 21, 7, 21, 30.73, 59.44),
    ("12-08 01:00", 12, 4, 11, 30.29, 48.50), ("12-08 02:00", 12, 4, 12, 31.97, 45.08),
    ("12-08 03:00", 24, 8, 24, 24.52, 42.50), ("12-08 04:00", 30, 10, 30, 29.51, 49.80),
    ("12-08 05:00", 15, 5, 15, 23.26, 48.47), ("12-08 06:00", 22, 8, 20, 25.60, 86.91),
    ("12-08 07:00", 27, 9, 27, 28.47, 66.07), ("12-08 08:00", 17, 7, 13, 26.05, 66.48),
    ("12-08 09:00", 24, 8, 24, 30.40, 53.53), ("12-08 10:00", 21, 7, 21, 30.97, 53.37),
    ("12-08 11:00", 21, 7, 21, 35.07, 97.46), ("12-08 12:00", 21, 7, 21, 33.08, 46.29),
    ("12-08 13:00", 18, 6, 18, 33.60, 131.93), ("12-08 14:00", 24, 8, 24, 40.16, 121.46),
    ("12-08 15:00", 12, 4, 12, 58.01, 138.95), ("12-08 16:00", 18, 6, 18, 36.17, 148.20),
    ("12-08 17:00", 12, 4, 12, 43.72, 73.27), ("12-08 18:00", 9, 3, 5, 29.09, 31.08),
)
TOTAL_SEATS, TOTAL_SUBBATCHES, TOTAL_N, CAMPAIGN_H = 625, 212, 584, 31.10


def hours_after_start(day, hh, mm, ss=0):
    """Hours after 12-07 11:00 EST (the first row of tab:32h_timeline)."""
    return (day - 7) * 24 + (hh - 11) + mm / 60.0 + ss / 3600.0


BLIND_SWITCH_H = hours_after_start(7, 15, 37, 13)     # 15:37:13 EST
CAMPAIGN_START_H = hours_after_start(7, 11, 36, 18)   # 11:36:18 EST
S_HOURS = {"S1": hours_after_start(8, 11, 50, 59), "S2": hours_after_start(8, 18, 44, 10)}
# tab:four_phase_natural_experiment: n, median, mean, p90, max (min), tails.
PHASES = (
    ("Phase 1", "day-1 baseline", CAMPAIGN_START_H, hours_after_start(8, 1, 0),
     256, 29.57, 31.85, 51.75, 120.92, 1),
    ("Phase 2", "overnight", hours_after_start(8, 1, 0), hours_after_start(8, 4, 0),
     47, 26.66, 28.13, 40.29, 48.50, 0),
    ("Phase 3", "morning post-shed", hours_after_start(8, 4, 0), hours_after_start(8, 11, 0),
     150, 28.40, 31.24, 48.23, 86.91, 0),
    ("Phase 4", "afternoon contention", hours_after_start(8, 11, 0),
     hours_after_start(8, 18, 42), 131, 35.51, 43.28, 70.23, 148.20, 6),
)
# Dossier quantiles in seconds (min, p10, p25, median, mean, p75, p90, max):
# duration_distributions.by_campaign_load_regime_mece / by_seat_uncensored /
# straggler_analysis_complete_3seat_single_attempt_rounds.  p10, p25, p75 and
# min are not printed in the manuscript; medians, p90 and max are, and agree.
PHASE_Q_S = {
    "Phase 1": (357.5, 908.1, 1234.5, 1774.0, 1911.0, 2230.4, 3104.8, 7255.5),
    "Phase 2": (797.1, 1057.5, 1278.1, 1599.4, 1687.9, 2002.6, 2417.4, 2910.2),
    "Phase 3": (752.2, 984.5, 1282.7, 1704.3, 1874.6, 2407.8, 2894.0, 5214.9),
    "Phase 4": (393.5, 1268.9, 1712.9, 2130.9, 2596.8, 2911.1, 4213.6, 8892.2),
}
SEAT_Q_S = {
    "Neon": (357.5, 838.9, 996.3, 1296.1, 1484.9, 1780.6, 2372.2, 5057.5),
    "Carbon": (588.1, 1259.3, 1537.5, 1920.2, 2216.8, 2482.8, 3282.9, 8892.2),
    "Opus": (393.5, 1480.4, 1737.1, 2187.9, 2416.5, 2751.4, 3531.7, 7915.9),
    "spread": (65.0, 480.4, 659.2, 1129.8, 1417.1, 1706.0, 2584.0, 6949.0),
}
# tab:seat_straggler_barrier: n, p25, median, mean, p90, max (min).
SEAT_TABLE = {
    "Neon": (196, 16.61, 21.60, 24.75, 39.54, 84.29),
    "Carbon": (194, 25.63, 32.00, 36.95, 54.71, 148.20),
    "Opus": (194, 28.95, 36.47, 40.28, 58.86, 131.93),
    "first": (188, 16.50, 21.26, 23.11, 34.40, 58.26),
    "barrier": (188, 32.91, 40.95, 46.73, 70.70, 148.20),
    "spread": (188, 10.99, 18.83, 23.62, 43.07, 115.82),
}
# 08 tab:tail_outliers: duration (min), phase, launch (EST).
TAILS = (
    ("tk1/power-bom-docs", "R21", "Carbon", 4, 148.20, "12-08 16:14:02", 8892.2),
    ("glove1/cad-docs", "R11", "Carbon", 4, 138.95, "12-08 15:04:08", 8337.3),
    ("dog1/cad-docs", "R9", "Opus", 4, 131.93, "12-08 13:56:13", 7915.9),
    ("dog1/cad-docs", "R9", "Carbon", 4, 130.10, "12-08 13:56:13", 7806.0),
    ("tk1/cad-spec", "R10", "Opus", 4, 124.14, "12-08 13:48:20", 7448.4),
    ("tk1/control-skills", "R9", "Carbon", 4, 121.46, "12-08 14:18:59", 7287.5),
    ("tk1/control-skills", "R3", "Opus", 1, 120.92, "12-07 18:42:10", 7255.5),
)
# tab:slice_latency_profile medians (min): firmware and CAD/control classes.
FIRMWARE_MED = {"hand1/firmware-app": 24.93, "glove1/firmware-app": 25.44,
                "dog1/firmware-pi-sim-app": 25.55}
CADCTRL_MED = {"hand1/cad-guide": 34.65, "glove1/cad-docs": 37.04, "tk1/cad-spec": 38.26,
               "dog1/cad-docs": 41.16, "tk1/control-skills": 43.15}
OVERALL_MEDIAN_MIN = 30.36
# 06: PaperOrchestra waves.
PO_WAVES = (("po-wave1", "18:49:33", 24, {"Opus": 8, "Neon": 16}),
            ("po-wave1b", "18:55:17", 16, {"Opus": 6, "Neon": 10}),
            ("carbon", "19:28:32", 8, {"Carbon": 8}))
PO_TOTAL = {"Neon": 26, "Opus": 14, "Carbon": 8}
REFS = (290, 255)
QUARANTINE_GUARDS = 7


def floor_cap(x, f=F_L_NOMINAL):
    return int(math.floor(f * x + 1e-9))


# ---------------------------------------------------------------------------
# Internal consistency and manuscript verification
# ---------------------------------------------------------------------------
def internal_checks():
    out = []
    assert sum(h[1] for h in HOURLY) == TOTAL_SEATS
    assert sum(h[2] for h in HOURLY) == TOTAL_SUBBATCHES
    assert sum(h[3] for h in HOURLY) == TOTAL_N
    out.append("hourly sums 625 seats / 212 sub-batches / 584 reports")
    spans = [(0, 14), (14, 17), (17, 24), (24, 32)]
    for (name, *_rest), (a, b) in zip(PHASES, spans):
        n = sum(h[3] for h in HOURLY[a:b])
        assert n == _rest[3], (name, n)
    out.append("phase n from hourly rows 256 / 47 / 150 / 131")
    assert sum(SEAT_TABLE[s][0] for s in ("Neon", "Carbon", "Opus")) == TOTAL_N
    assert sum(PO_TOTAL[s] for s in ("Neon", "Opus")) == 40 == sum(w[2] for w in PO_WAVES[:2])
    assert sum(PO_TOTAL.values()) == 48
    out.append("seats 196 + 194 + 194 = 584; waves 24 + 16 = 40, + 8 Carbon = 48")
    assert abs(LV_MIB[0] / LR_MIB[1] - MEM_RATIO[0]) < 0.05
    assert abs(LV_MIB[0] / LR_MIB[0] - MEM_RATIO[1]) < 0.05
    assert abs(100 * (SWEEP[4][3] / SWEEP[1][3] - 1) - RSS_DROP_PCT) < 0.05
    assert abs(100 * (SWEEP[4][4] / SWEEP[3][4] - 1) - LOAD_DROP_PCT) < 0.05
    out.append("ratios 18.6x / 39.7x, -53.2 % RSS, -48.9 % load recomputed")
    for rpm in RPM_LEVELS:
        for w, ls, cap in zip(W_TURN, L_STAR[rpm], SAFE_CAP[rpm]):
            assert abs(rpm / 60.0 * w - ls) < 0.05 and floor_cap(rpm / 60.0 * w) == cap
    assert SAFE_CAP[120][-1] == LR_RAM_AGENTS == int(LR_GIB / M_R_PLAN_GIB + 1e-9)
    out.append("L* and floor(0.80 L*) grid recomputed; 120 RPM / 60 s cap = RAM ceiling 96")
    rows = [(s[0], s[1], s[2], s[3]) for s in SWEEP] + [(s[0], s[2], s[3], s[4]) for s in SNAPS]
    for sid, procs, gib, mib in rows:
        assert abs(gib * 1024 / procs - mib) < 0.2, sid
    out.append("per-agent MiB = GiB x 1024 / procs within 0.2 MiB")
    assert abs(LV_GIB - F_V * HOST_GIB) < 1e-9 and abs(LR_GIB - F_R * HOST_GIB) < 1e-9
    assert abs(SWARM_N * LR_MIB[0] / 1024 - SWARM_WS_GIB) < 0.5
    assert abs(SWARM_N / POOL[1] - CONVOY[0]) < 0.05 and abs(SWARM_N / POOL[0] - CONVOY[1]) < 0.05
    assert abs(60.0 * SWARM_N / SWARM_RPM - SWARM_CYCLE_S) < 1e-9
    out.append("budgets 8.40 / 9.60 GiB, 1,000-agent cycle 600 s, convoy 10.0x-13.3x, 60 GiB")
    tails4 = [t for t in TAILS if t[3] == 4]
    assert len(tails4) == 6 and len(TAILS) == 7
    for t in TAILS:
        assert abs(t[6] / 60.0 - t[4]) < 0.006
    out.append("tails: 6 of 7 in Phase 4; seconds / 60 equal table minutes")
    return out


_TEX = {}


def tex_text():
    if "all" not in _TEX:
        parts = [p.read_text(encoding="utf-8") for p in sorted(SECTIONS.glob("*.tex"))]
        if not parts:
            raise FileNotFoundError("no sections/*.tex next to figures/")
        _TEX["all"] = "\n".join(parts).replace("{,}", "")
    return _TEX["all"]


def _num_re(token):
    return r"(?<![\d.])" + re.escape(token) + r"(?![\d])"


def _row(prefix):
    for line in tex_text().splitlines():
        if line.strip().startswith(prefix):
            return line
    raise AssertionError("manuscript row not found: %r" % prefix)


def _row_in_order(prefix, tokens):
    row = _row(prefix)
    if not re.search(r".*?".join(_num_re(t) for t in tokens), row):
        raise AssertionError("row %r lacks %s in order" % (prefix, tokens))


_HAS_CALLS = [0]


def _has(pattern, regex=False):
    hay = tex_text()
    ok = re.search(pattern, hay) if regex else (pattern in hay)
    if not ok:
        raise AssertionError("manuscript lacks %r" % pattern)
    _HAS_CALLS[0] += 1


def f2(x):
    return "%.2f" % x


def verify_against_manuscript():
    """Fail unless every plotted value is printed in sections/*.tex.

    Returns {"table_rows": n, "sentences_and_values": m}."""
    checked = 0
    _HAS_CALLS[0] = 0
    for h in HOURLY:
        _row_in_order("%s &" % h[0], [str(h[1]), str(h[2]), str(h[3]), f2(h[4]), f2(h[5])])
        checked += 1
    for sid, procs, gib, mib, load, free in SWEEP:
        toks = [str(procs), f2(gib), "%.1f" % mib, f2(load)] + ([str(free)] if free is not None else [])
        _row_in_order("$%s_%s$" % (sid[0], sid[1]), toks)
        checked += 1
    for sid, clock, procs, gib, mib, loads in SNAPS:
        _has(clock)
        _has(str(procs))
        _has(f2(gib))
        _has("%.1f" % mib)
        for v in loads:
            _has(f2(v))
        checked += 1
    for rpm in RPM_LEVELS:
        toks = []
        for ls, cap in zip(L_STAR[rpm], SAFE_CAP[rpm]):
            toks += ["%.1f" % ls, str(cap)]
        _row_in_order(r"\tkqty{%d}{RPM}" % rpm, toks)
        checked += 1
    for idx, (name, _d, _a, _b, n, med, mean, p90, mx, tails) in enumerate(PHASES, start=1):
        _row_in_order(r"Phase~%d\tnote" % idx,
                      [str(n), f2(med), f2(mean), f2(p90), f2(mx), str(tails)])
        checked += 1
    for span in ("11:36", "01:00", "04:00", "11:00", "18:42", "11:36:18", "15:37:13"):
        _has(span)
    seat_rows = {"Neon": r"Neon (\texttt{xhigh})", "Carbon": r"Carbon (\texttt{high})",
                 "Opus": r"Opus (\texttt{max})", "first": "First seat",
                 "barrier": "3-seat barrier", "spread": "Spread"}
    for key, prefix in seat_rows.items():
        row = SEAT_TABLE[key]
        _row_in_order(prefix, [str(row[0])] + [f2(v) for v in row[1:]])
        checked += 1
    for slc, rnd, seat, phase, minutes, launch, _sec in TAILS:
        _row_in_order(r"\tkpath{%s} & %s & %s & Ph.~%d" % (slc, rnd, seat, phase),
                      [f2(minutes), launch])
        checked += 1
    for slc, med in list(FIRMWARE_MED.items()) + list(CADCTRL_MED.items()):
        _row_in_order(r"\tkpath{%s} &" % slc, [f2(med)])
        checked += 1
    for v in (OVERALL_MEDIAN_MIN, 26.66, 40.29, 35.51, 70.23, 21.60, 32.00, 36.47, 18.83):
        _has(_num_re(f2(v)), regex=True)
    _has("6/7")
    for v in LV_MIB + LR_MIB:
        _has(_num_re("%.1f" % v), regex=True)
    _has("598.6--2426.5")
    _has("61.1--130.6")
    _has(r"1\.00--2\.87", regex=True)
    _has(r"\{<\}0\.1", regex=True)
    _has(r"18\.6\\times\$--\$39\.7\\times", regex=True)
    _has(r"\{>\}28\.7\\times", regex=True)
    _has("53.2")
    _has("48.9")
    _has(r"39\\,\\%--41\\,\\%", regex=True)
    _has(r"33\\,\\%--41\\,\\%", regex=True)
    _has(r"\$f_V = 0\.35\$ \(\\tkqty\{8\.40\}\{GiB\}", regex=True)
    _has(r"\$f_R = 0\.40\$ \(\\tkqty\{9\.60\}\{GiB\}", regex=True)
    _has("remaining 25")
    _has(r"\\lfloor 9\.60 / 0\.10 \\rfloor = 96", regex=True)
    _has("55--75")
    _has("45--80")
    _has("130")
    _has(r"W_\{\\mathrm\{compute\}\} \\le 4\$--\$6", regex=True)
    _has(r"t_\{\\mathrm\{BLAS\}\} = 1", regex=True)
    _has(r"15-core, \\tkqty\{24\.0\}\{GiB\}", regex=True)
    _has(r"\\tkqty\{16\}\{KiB\}", regex=True)
    _has("15-core knee")
    _has("74.60")
    _has("5.74")
    _has("600")
    _has(r"10\.0\\times\$--\$13\.3\\times", regex=True)
    _has(r"\\tkqty\{60\}\{GiB\}", regex=True)
    _has(r"\\tau_\{\\mathrm\{TTL\}\}", regex=True)
    _has("16.7")
    _has("100.0")
    _has(r"290 \\to 255", regex=True)
    _has(r"40 (?:\\tkfigto\{\}|\$\\to\$) 48", regex=True)
    _has("7~quarantine rules")
    _has("48~pure-LLM agents")
    _has("18:49:33")
    _has("18:55:17")
    _has("19:28:32")
    _has("7-bit ASCII")
    _has("five rubric axes")
    _has(r"K_\{\\max\}", regex=True)
    _has(r"\\tkqty\{31\.10\}\{\\hour\}", regex=True)
    _has("188 complete")
    _has(r"P_\{\\mathrm\{cores\}\} = 5", regex=True)
    _has(r"f_L \\in \[0\.65, 0\.85\]", regex=True)
    _has("Priority-0/1")
    _has("ephemeral read-only clones")
    _has("Tectonic XeTeX")
    _has("page-PNG rasterization")
    _has("zero local compilation")
    return {"table_rows": checked, "sentences_and_values": _HAS_CALLS[0]}


def _load_dossier():
    if not DOSSIER.is_file():
        return None
    with open(DOSSIER, encoding="utf-8") as fh:
        return json.load(fh)


def cross_check_dossier():
    """Compare plotted values with the series telemetry dossier (if present)."""
    d = _load_dossier()
    if d is None:
        return {"status": "skipped (dossier not found)", "checks": []}
    out = []
    camp = d["campaign_dispatch_telemetry"]
    hourly = camp["hourly_timeline"]
    assert len(hourly) == len(HOURLY) == 32
    for row, h in zip(hourly, HOURLY):
        assert row["hour_est"].startswith("2026-" + h[0]), (row["hour_est"], h[0])
        assert (row["seats_launched"], row["launch_sub_batches"],
                row["single_attempt_completed_n"]) == h[1:4], h[0]
        assert abs(row["median_duration_min"] - h[4]) < 0.006, h[0]
        assert abs(row["max_duration_min"] - h[5]) < 0.006, h[0]
    out.append("hourly_timeline: 32 rows match seats, sub-batches, n, median, max")
    dd = camp["duration_distributions"]
    keys = ("min_s", "p10_s", "p25_s", "median_s", "mean_s", "p75_s", "p90_s", "max_s")
    seats = dd["by_seat_uncensored"]
    for name in ("Neon", "Carbon", "Opus"):
        rec = seats[name.lower()]
        assert tuple(rec[k] for k in keys) == SEAT_Q_S[name], name
        n, p25, med, mean, p90, mx = SEAT_TABLE[name]
        assert rec["n"] == n
        for v, k in ((p25, "p25_s"), (med, "median_s"), (mean, "mean_s"), (p90, "p90_s"), (mx, "max_s")):
            assert abs(rec[k] / 60.0 - v) < 0.006, (name, k)
    strag = dd["straggler_analysis_complete_3seat_single_attempt_rounds"]
    assert strag["n_rounds"] == 188
    for key, sk in (("spread", "intra_round_spread_max_minus_min"),
                    ("first", "fastest_seat_first_report"), ("barrier", "slowest_seat_round_barrier")):
        rec = strag[sk]
        if key == "spread":
            assert tuple(rec[k] for k in keys) == SEAT_Q_S["spread"]
        n, p25, med, mean, p90, mx = SEAT_TABLE[key]
        for v, k in ((p25, "p25_s"), (med, "median_s"), (mean, "mean_s"), (p90, "p90_s"), (mx, "max_s")):
            assert abs(rec[k] / 60.0 - v) < 0.006, (key, k)
    out.append("seat and straggler quantiles: seconds / 60 within 0.006 min of the table")
    regimes = dd["by_campaign_load_regime_mece"]
    rkeys = sorted(k for k in regimes if k.startswith("phase"))
    assert len(rkeys) == 4
    for k, ph in zip(rkeys, PHASES):
        rec = regimes[k]
        assert tuple(rec[q] for q in keys) == PHASE_Q_S[ph[0]], k
        assert rec["n"] == ph[4]
        for v, q, tol in ((ph[5], "median_s", 0.006), (ph[6], "mean_s", 0.006),
                          (ph[7], "p90_s", 0.006), (ph[8], "max_s", 0.006)):
            assert abs(rec[q] / 60.0 - v) < tol, (k, q)
    out.append("four MECE phases: n, quantiles and table minutes agree")
    overall = dd["overall_uncensored_single_attempt"]
    assert overall["n"] == TOTAL_N and abs(overall["median_s"] / 60 - OVERALL_MEDIAN_MIN) < 0.006
    tails = dd["tail_outliers_ge_7200s"]
    assert len(tails) == len(TAILS)
    got = sorted((round(t["duration_s"], 1), t["launched_est"][5:19]) for t in tails)
    want = sorted((t[6], t[5]) for t in TAILS)
    assert got == want, (got, want)
    out.append("7 tail outliers: duration and launch time match")
    snaps = d["measured_host_snapshots"]
    sweep = snaps["five_point_concurrency_sweep_2026_12_08"]
    assert len(sweep) == 5
    for rec, s in zip(sweep, SWEEP):
        assert rec["agy_procs"] == s[1] and abs(rec["load_avg_1m"] - s[4]) < 0.006, s[0]
        assert abs(rec["total_agy_rss_gb"] - s[2]) < 0.1, s[0]
        if s[5] is not None:
            assert rec["memory_free_pct"] == s[5], s[0]
    post = snaps["post_sweep_core_loop_snapshots_2026_12_08"]
    for rec, s in zip(post, SNAPS):
        assert tuple(round(v, 2) for v in rec["load_avg_1m_5m_15m"]) == s[5], s[0]
    out.append("sweep P1-P5 procs, load, free RAM and S1/S2 loads match")
    po = camp["companion_campaign_waves"]["paper_orchestra_pure_llm_tasks"]
    assert po["total"] == 40
    w1, w1b = po["waves"]["po-wave1"], po["waves"]["po-wave1b-16series"]
    assert w1["count"] == 24 and w1b["count"] == 16
    assert w1["launched_est"][11:19] == PO_WAVES[0][1] and w1b["launched_est"][11:19] == PO_WAVES[1][1]

    def _by_family(rec):
        out_ = {}
        for model, n in rec.items():
            fam = "Opus" if "opus" in model else ("Neon" if "neon" in model else
                                                  ("Carbon" if "carbon" in model else model))
            out_[fam] = out_.get(fam, 0) + n
        return out_

    assert _by_family(w1["by_model"]) == PO_WAVES[0][3]
    assert _by_family(w1b["by_model"]) == PO_WAVES[1][3]
    assert _by_family(po["by_model_total"]) == {"Opus": PO_TOTAL["Opus"], "Neon": PO_TOTAL["Neon"]}
    out.append("PaperOrchestra waves 24 + 16 = 40 (14 Opus, 26 Neon) match")
    return {"status": "passed", "checks": out}


# ---------------------------------------------------------------------------
# Style and figure scaffolding
# ---------------------------------------------------------------------------
def setup_style():
    warnings.simplefilter("error", tk.TkStyleWarning)
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    font_dir = os.environ.get("TK_FONT_DIR") or str(Path.home() / "Library" / "Fonts")
    family = tk.apply_tk_style(font_dir=font_dir, strict=True)
    if family != "Inter":
        raise RuntimeError("Inter is required; got %s" % family)
    from matplotlib import font_manager as fm
    for weight, style in (("normal", "normal"), ("bold", "normal"), ("normal", "italic")):
        path = fm.findfont(fm.FontProperties(family="Inter", weight=weight, style=style),
                           fallback_to_default=False)
        if "Inter" not in Path(path).name:
            raise RuntimeError("Inter %s/%s not resolved" % (weight, style))
    return family


class Registry:
    """Per-figure bookkeeping consumed by audit()."""

    def __init__(self):
        self.contain = []    # (text, box, pad_in)
        self.white_ok = set()
        self.arrows = []     # (points in inches, name)
        self.nodes = []      # (x0, y0, x1, y1, name) in inches
        self.contrast = []   # (text colour, fill, ratio)
        self._group_seq = 0

    def next_group(self):
        self._group_seq += 1
        return self._group_seq


def new_figure(height, width="wide"):
    fig, ax = tk.tk_figure(width, height=height, layout="none")
    ax.remove()
    fig.set_layout_engine(PlaceHolderLayoutEngine(adjust_compatible=True, colorbar_gridspec=False))
    fig._p03 = Registry()
    return fig


def axes_in(fig, left, bottom, width, height, **kw):
    W, H = fig.get_size_inches()
    ax = fig.add_axes((left / W, bottom / H, width / W, height / H), **kw)
    _plain_cycle(ax)
    return ax


def _plain_cycle(ax):
    """Un-styled lines are solid ink: every series in P03 sets colour and dashes
    explicitly, so the house colour/dash cycler must never leak into marks."""
    from cycler import cycler
    ax.set_prop_cycle(cycler(color=[INK], linestyle=["-"]))


def canvas(fig, zorder=10):
    """Invisible full-figure axes in inch coordinates for diagrams and callouts."""
    W, H = fig.get_size_inches()
    cv = fig.add_axes((0, 0, 1, 1), zorder=zorder)
    cv.set_xlim(0, W)
    cv.set_ylim(0, H)
    cv.set_axis_off()
    cv.set_gid("canvas")
    _plain_cycle(cv)
    return cv


def contrast_ok(fg, bg, reg=None, minimum=4.5):
    ratio = tk.wcag_contrast(mcolors.to_hex(fg).upper(), mcolors.to_hex(bg).upper())
    if ratio < minimum:
        raise AssertionError("contrast %.2f < %.1f for %s on %s" % (ratio, minimum, fg, bg))
    if reg is not None:
        reg.contrast.append((mcolors.to_hex(fg).upper(), mcolors.to_hex(bg).upper(), round(ratio, 2)))
    return ratio


def txt(ax, x, y, s, size=FS_NOTE, color=INK, ha="left", va="baseline", weight="normal",
        box=None, pad=0.02, on=WHITE, gid=None, **kw):
    """Text with registered containment and a checked contrast on its fill."""
    reg = ax.figure._p03
    contrast_ok(color, on, reg)
    t = ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, fontweight=weight, **kw)
    if box is not None:
        reg.contain.append((t, box, pad))
    if mcolors.to_hex(color).upper() == WHITE:
        reg.white_ok.add(id(t))
    if gid:
        t.set_gid(gid)
    return t


def node(cv, x0, y0, x1, y1, fc=WHITE, name="", ec=SLATEDEEP, lw=LW_AXIS, r=0.045, zorder=2):
    patch = FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=%g" % r,
                           fc=fc, ec=ec, lw=lw, zorder=zorder)
    cv.add_patch(patch)
    cv.figure._p03.nodes.append((x0, y0, x1, y1, name))
    return (x0, y0, x1, y1)


def band(cv, x0, y0, x1, y1, fc, r=0.06, zorder=1):
    patch = FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=%g" % r,
                           fc=fc, ec="none", lw=0, zorder=zorder)
    cv.add_patch(patch)
    return (x0, y0, x1, y1)


def _rounded_path(pts, radius):
    verts, codes = [pts[0]], [MPath.MOVETO]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        l1, l2 = np.linalg.norm(p1 - p0), np.linalg.norm(p2 - p1)
        rr = min(radius, 0.5 * l1, 0.5 * l2)
        if rr > 1e-6:
            u1, u2 = (p1 - p0) / l1, (p2 - p1) / l2
            verts += [p1 - u1 * rr, p1, p1 + u2 * rr]
            codes += [MPath.LINETO, MPath.CURVE3, MPath.CURVE3]
        else:
            verts.append(p1)
            codes.append(MPath.LINETO)
    verts.append(pts[-1])
    codes.append(MPath.LINETO)
    return MPath(np.array(verts), codes)


def arrow(cv, pts, color=SLATEDEEP, lw=LW_STRUCT, radius=0.05, name="", zorder=4):
    """Orthogonal connector in inches; the stroke stops inside a filled wedge head."""
    pts = np.asarray(pts, dtype=float)
    tip, prev = pts[-1], pts[-2]
    seg = tip - prev
    length = float(np.linalg.norm(seg))
    if length < 1.5 * HEAD_LEN:
        raise AssertionError("arrow %r: last segment %.3f in is too short" % (name, length))
    u = seg / length
    stroke = pts.copy()
    stroke[-1] = tip - u * 0.8 * HEAD_LEN
    cv.add_patch(PathPatch(_rounded_path(stroke, radius), fill=False, ec=color, lw=lw,
                           capstyle="butt", joinstyle="round", zorder=zorder))
    base = tip - u * HEAD_LEN
    nrm = np.array([-u[1], u[0]])
    cv.add_patch(Polygon([tip, base + nrm * HEAD_HALF, base - nrm * HEAD_HALF], closed=True,
                         fc=color, ec="none", lw=0, zorder=zorder))
    cv.figure._p03.arrows.append((pts, name))


def double_arrow(cv, p0, p1, color=SLATEDEEP, lw=LW_STRUCT, name="", zorder=4):
    """Straight dimension arrow with a head at both ends and one unbroken stroke."""
    p0, p1 = np.asarray(p0, dtype=float), np.asarray(p1, dtype=float)
    seg = p1 - p0
    length = float(np.linalg.norm(seg))
    if length < 3.0 * HEAD_LEN:
        raise AssertionError("double arrow %r: %.3f in is too short" % (name, length))
    u = seg / length
    nrm = np.array([-u[1], u[0]])
    cv.add_patch(PathPatch(MPath(np.array([p0 + u * 0.8 * HEAD_LEN, p1 - u * 0.8 * HEAD_LEN]),
                                 [MPath.MOVETO, MPath.LINETO]),
                           fill=False, ec=color, lw=lw, capstyle="butt", zorder=zorder))
    for tip, d in ((p1, u), (p0, -u)):
        base = tip - d * HEAD_LEN
        cv.add_patch(Polygon([tip, base + nrm * HEAD_HALF, base - nrm * HEAD_HALF],
                             closed=True, fc=color, ec="none", lw=0, zorder=zorder))
    cv.figure._p03.arrows.append((np.array([p0, p1]), name))


def seat_marker(ax, x, y, seat, size=4.2, **kw):
    colour, marker, _ = SEATS[seat]
    return ax.plot([x], [y], linestyle="none", marker=marker, ms=size, mfc=colour, mec=colour,
                   mew=0.6, clip_on=False, **kw)[0]


_UNI_SUB = str.maketrans("0123456789", "\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089")

# Exact 5-pointed star outline from LibertinusMath-Regular U+22C6 (\star),
# upm=1000, advance=523, matching the manuscript's \star glyph identically
# without introducing non-Inter fallback fonts into standalone data graphics.
_STAR_U22C6_VERTS = np.array([
    [301, 314], [268, 480], [265, 483], [259, 483], [256, 480],
    [223, 314], [54, 334], [51, 332], [49, 326], [51, 322],
    [198, 239], [128, 86], [128, 81], [133, 78], [137, 78],
    [262, 193], [386, 78], [391, 78], [395, 81], [396, 86],
    [325, 239], [473, 322], [475, 326], [473, 332], [469, 334],
    [301, 314],
], dtype=float) / 1000.0
_STAR_U22C6_CODES = [
    MPath.MOVETO, MPath.LINETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4,
    MPath.LINETO, MPath.LINETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4,
    MPath.LINETO, MPath.LINETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4,
    MPath.LINETO, MPath.LINETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4,
    MPath.LINETO, MPath.LINETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4,
    MPath.CLOSEPOLY,
]
_STAR_U22C6_ADV = 0.523


def rich_text(cv, x, y, parts, *, base_size=FS_LABEL, sub_size=FS_TICK, color=INK,
              ha="left", va="baseline", rotation=0.0, on=WHITE, box=None, pad=0.02,
              zorder=6, gid=None):
    """Compose Inter labels with 7.0 pt scripts, vector overbars and exact U+22C6 stars.

    Every text span renders at >= 7.0 pt in pure Inter (zero mathtext shrinking
    below the 7.0 pt house floor and zero fallback fonts).  Coordinates (x, y)
    are in inches on the full-figure canvas `cv`.
    """
    from matplotlib.font_manager import FontProperties, findfont
    from matplotlib.ft2font import FT2Font, LoadFlags

    reg = cv.figure._p03
    contrast_ok(color, on, reg)
    rend = cv.figure.canvas.get_renderer()
    dpi = cv.figure.dpi
    theta = math.radians(rotation)
    ux, uy = math.cos(theta), math.sin(theta)
    nx, ny = -uy, ux  # perpendicular "up" vector in inch coordinates

    ft_cache = {}
    measured = []
    max_asc = 0.0
    max_desc = 0.0
    for idx_p, part in enumerate(parts):
        kind = part[0]
        if kind == "star":
            scale_in = (base_size / 72.0) * 0.94
            # Tuck star gently into italic L's open upper-right counter
            kern_in = -0.05 * (base_size / 72.0) if (idx_p > 0 and parts[idx_p - 1][0] == "i") else 0.0
            adv_in = _STAR_U22C6_ADV * scale_in + kern_in
            y_off = 0.34 * (base_size / 72.0)
            measured.append((kind, (scale_in, kern_in), adv_in, y_off, None, None))
            max_asc = max(max_asc, y_off + 0.483 * scale_in)
            continue
        text = part[1]
        sz = sub_size if kind in ("sub", "sub_i") else (part[2] if len(part) > 2 else base_size)
        style = "italic" if kind in ("i", "sub_i", "bar_i") else "normal"
        prop = FontProperties(family="Inter", style=style, weight="normal", size=sz)
        # Measure exact unhinted TrueType advance at 72 dpi (matching Matplotlib's PDF backend)
        # so interword gaps across part boundaries equal exactly one Inter word space.
        if style not in ft_cache:
            ft_cache[style] = FT2Font(findfont(prop))
        ft = ft_cache[style]
        ft.set_size(sz, 72.0)
        ft.set_text(text, 0.0, flags=LoadFlags.NO_HINTING)
        w_pt = ft.get_width_height()[0] / 64.0
        _, h_px, d_px = rend.get_text_width_height_descent(text, prop, ismath=False)
        adv_in = w_pt / 72.0
        if kind in ("sub", "sub_i"):
            y_off = -0.20 * (base_size / 72.0)
        else:
            y_off = 0.0
        measured.append((kind, text, adv_in, y_off, sz, style))
        max_asc = max(max_asc, y_off + (h_px - d_px) / dpi)
        max_desc = max(max_desc, max(0.0, d_px / dpi - y_off))

    total_adv = sum(m[2] for m in measured)
    if ha == "center":
        s_start = -0.5 * total_adv
    elif ha == "right":
        s_start = -total_adv
    else:
        s_start = 0.0

    if va == "center":
        v_shift = -0.5 * (max_asc - max_desc)
    elif va == "center_baseline":
        v_shift = -0.35 * (base_size / 72.0)
    elif va == "top":
        v_shift = -max_asc
    elif va == "bottom":
        v_shift = max_desc
    else:
        v_shift = 0.0

    group = reg.next_group()
    artists = []
    cur = s_start
    for kind, val, adv_in, y_off, sz, style in measured:
        if kind == "star":
            scale_in, kern_in = val
            px = x + (cur + kern_in) * ux + (v_shift + y_off) * nx
            py = y + (cur + kern_in) * uy + (v_shift + y_off) * ny
            gx = _STAR_U22C6_VERTS[:, 0] * scale_in
            gy = _STAR_U22C6_VERTS[:, 1] * scale_in
            verts = np.column_stack([px + gx * ux + gy * nx, py + gx * uy + gy * ny])
            patch = PathPatch(MPath(verts, _STAR_U22C6_CODES), fc=color, ec="none", lw=0,
                              zorder=zorder)
            cv.add_patch(patch)
            artists.append(patch)
        else:
            px = x + cur * ux + (v_shift + y_off) * nx
            py = y + cur * uy + (v_shift + y_off) * ny
            t = cv.text(px, py, val, fontsize=sz, color=color, ha="left", va="baseline",
                        fontstyle=style, rotation=rotation, rotation_mode="anchor",
                        zorder=zorder)
            t._p03_group = group
            if box is not None:
                reg.contain.append((t, box, pad))
            if mcolors.to_hex(color).upper() == WHITE:
                reg.white_ok.add(id(t))
            if gid:
                t.set_gid(gid)
            artists.append(t)
            if kind == "bar_i":
                # Crisp horizontal overbar centered over the right-leaning italic capital W
                bar_y = v_shift + 0.83 * (sz / 72.0)
                x0_b = cur + 0.14 * adv_in
                x1_b = cur + 1.02 * adv_in
                cv.plot(
                    [x + x0_b * ux + bar_y * nx, x + x1_b * ux + bar_y * nx],
                    [y + x0_b * uy + bar_y * ny, y + x1_b * uy + bar_y * ny],
                    color=color, lw=tk.LINE_WIDTHS_PT["grid"], solid_capstyle="butt",
                    zorder=zorder, gid="nocheck",
                )
        cur += adv_in
    return artists


def sub(symbol, k):
    """Italic symbol with upright subscript; digits use Inter Unicode subscripts at full size."""
    s = str(k)
    if s.isdigit():
        return r"$%s$" % symbol + s.translate(_UNI_SUB)
    return r"$%s_{\mathrm{%s}}$" % (symbol, s)


def fmt_thousands(v, nd=1):
    s = "{:,.{}f}".format(v, nd)
    return s


# ---------------------------------------------------------------------------
# Layout audit
# ---------------------------------------------------------------------------
def _densify(xy, step):
    xy = np.asarray(xy, dtype=float)
    out = []
    for a, b in zip(xy[:-1], xy[1:]):
        if not (np.all(np.isfinite(a)) and np.all(np.isfinite(b))):
            continue
        n = max(1, int(math.ceil(float(np.hypot(*(b - a))) / step)))
        tt = np.linspace(0.0, 1.0, n + 1)[:, None]
        out.append(a + (b - a) * tt)
    return np.vstack(out) if out else np.empty((0, 2))


def _inside(pts, bb, tol=0.0):
    return ((pts[:, 0] >= bb.x0 - tol) & (pts[:, 0] <= bb.x1 + tol)
            & (pts[:, 1] >= bb.y0 - tol) & (pts[:, 1] <= bb.y1 + tol))


def _seg_cross(p1, p2, q1, q2):
    d = (p2[0] - p1[0]) * (q2[1] - q1[1]) - (p2[1] - p1[1]) * (q2[0] - q1[0])
    if abs(d) < 1e-12:
        return None
    t = ((q1[0] - p1[0]) * (q2[1] - q1[1]) - (q1[1] - p1[1]) * (q2[0] - q1[0])) / d
    s = ((q1[0] - p1[0]) * (p2[1] - p1[1]) - (q1[1] - p1[1]) * (p2[0] - p1[0])) / d
    if 0.0 <= t <= 1.0 and 0.0 <= s <= 1.0:
        return p1 + t * (p2 - p1)
    return None


def _label(t):
    s = t.get_text().replace("\n", " | ")
    return repr(s[:48])


def audit(fig, min_margin_in=0.03, overlap_pt=0.6, inset_pt=0.5):
    """Draw once and check every visible text for page margin, size, font, ink,
    pairwise overlap, contact with data lines, markers and connectors, and
    registered containment; check connectors for crossings and node overlap."""
    reg = fig._p03
    drawn = []
    original = mtext.Text.draw

    def _record(self, renderer):
        drawn.append(self)
        return original(self, renderer)

    mtext.Text.draw = _record
    try:
        fig.canvas.draw()
    finally:
        mtext.Text.draw = original
    rend = fig.canvas.get_renderer()
    dpi = fig.dpi
    pt = dpi / 72.0
    Wpx, Hpx = fig.get_size_inches() * dpi
    margin = min_margin_in * dpi
    problems = []
    texts, seen = [], set()
    for t in drawn:
        if id(t) in seen or not t.get_visible() or not t.get_text().strip():
            continue
        seen.add(id(t))
        texts.append((t, mtext.Text.get_window_extent(t, rend)))
    for t, bb in texts:
        if bb.x0 < margin or bb.y0 < margin or bb.x1 > Wpx - margin or bb.y1 > Hpx - margin:
            problems.append("page margin < %.2f in: %s" % (min_margin_in, _label(t)))
        if not 6.99 <= t.get_fontsize() <= 8.01:
            problems.append("font size %.2f pt: %s" % (t.get_fontsize(), _label(t)))
        raw_s = t.get_text()
        if "$" in raw_s and ("_" in raw_s or "^" in raw_s):
            eff_script = t.get_fontsize() * 0.70
            if eff_script < 6.95:
                problems.append("script size %.2f pt (< 6.95 pt): %s" % (eff_script, _label(t)))
        if t.get_fontname() != "Inter":
            problems.append("font %s: %s" % (t.get_fontname(), _label(t)))
        col = mcolors.to_hex(t.get_color()).upper()
        if col not in (INK, SLATEDEEP) and not (col == WHITE and id(t) in reg.white_ok):
            problems.append("text ink %s: %s" % (col, _label(t)))
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            gi = getattr(texts[i][0], "_p03_group", None)
            gj = getattr(texts[j][0], "_p03_group", None)
            if gi is not None and gi == gj:
                continue
            a, b = texts[i][1], texts[j][1]
            ox = min(a.x1, b.x1) - max(a.x0, b.x0)
            oy = min(a.y1, b.y1) - max(a.y0, b.y0)
            if ox > overlap_pt * pt and oy > overlap_pt * pt:
                problems.append("text overlap: %s / %s" % (_label(texts[i][0]), _label(texts[j][0])))
    strokes, markers = [], []
    for ax in fig.axes:
        for ln in ax.get_lines():
            if not ln.get_visible() or ln.get_gid() == "nocheck":
                continue
            xy = np.column_stack([np.asarray(ln.get_xdata(), dtype=float),
                                  np.asarray(ln.get_ydata(), dtype=float)])
            if xy.size == 0:
                continue
            disp = ln.get_transform().transform(xy)
            clip = ln.get_clip_box() if ln.get_clip_on() else None
            owner = ln.get_gid() or ln.get_label()
            if ln.get_linestyle() not in ("None", "none", "", " ") and ln.get_linewidth() > 0:
                pts = _densify(disp, 0.75)
                if clip is not None and len(pts):
                    pts = pts[_inside(pts, clip, 1.0)]
                if len(pts):
                    strokes.append((pts, owner, ln.get_linewidth() * pt / 2.0))
            if ln.get_marker() not in (None, "None", "none", "", " "):
                cen = disp[np.all(np.isfinite(disp), axis=1)]
                if clip is not None and len(cen):
                    cen = cen[_inside(cen, clip, 1.0)]
                if len(cen):
                    rad = (ln.get_markersize() / 2.0 + ln.get_markeredgewidth() / 2.0) * pt
                    markers.append((cen, rad, owner))
    connectors = []
    for pts_in, name in reg.arrows:
        connectors.append((_densify(pts_in * dpi, 0.75), name, None))
    for ax in fig.axes:
        for t in ax.texts:
            ap = getattr(t, "arrow_patch", None)
            if ap is None or not t.get_visible():
                continue
            paths, fillable = ap._get_path_in_displaycoord()
            if not np.iterable(fillable):
                paths = [paths]
            for p in paths:
                connectors.append((_densify(p.vertices, 0.75), "leader of %s" % _label(t), id(t)))
    for t, bb in texts:
        if t.get_gid() == "ondata":
            continue
        box = Bbox.from_extents(bb.x0 + inset_pt * pt, bb.y0 + inset_pt * pt,
                                bb.x1 - inset_pt * pt, bb.y1 - inset_pt * pt)
        for pts, owner, half in strokes:
            grown = Bbox.from_extents(box.x0 - half, box.y0 - half, box.x1 + half, box.y1 + half)
            if _inside(pts, grown).any():
                problems.append("text on line: %s x %s" % (_label(t), owner))
        for cen, rad, owner in markers:
            cx = np.clip(cen[:, 0], box.x0, box.x1)
            cy = np.clip(cen[:, 1], box.y0, box.y1)
            if (((cen[:, 0] - cx) ** 2 + (cen[:, 1] - cy) ** 2) < rad ** 2).any():
                problems.append("text on marker: %s x %s" % (_label(t), owner))
        for pts, name, own in connectors:
            if own == id(t) or not len(pts):
                continue
            if _inside(pts, box).any():
                problems.append("text on connector: %s x %s" % (_label(t), name))
    for t, box, pad in reg.contain:
        bb = mtext.Text.get_window_extent(t, rend)
        if isinstance(box, tuple):
            bx = Bbox.from_extents(*(np.asarray(box) * dpi))
        else:
            bx = box.get_window_extent(rend)
        p = pad * dpi
        if bb.x0 < bx.x0 + p or bb.x1 > bx.x1 - p or bb.y0 < bx.y0 + p or bb.y1 > bx.y1 - p:
            problems.append("not contained (pad %.2f in): %s" % (pad, _label(t)))
    for i in range(len(reg.arrows)):
        for j in range(i + 1, len(reg.arrows)):
            a, na = reg.arrows[i]
            b, nb = reg.arrows[j]
            ends = [a[0], a[-1], b[0], b[-1]]
            for k in range(len(a) - 1):
                for m in range(len(b) - 1):
                    x = _seg_cross(a[k], a[k + 1], b[m], b[m + 1])
                    if x is not None and min(np.linalg.norm(x - e) for e in ends) > 0.02:
                        problems.append("connectors cross: %s / %s" % (na, nb))
    for pts_in, name in reg.arrows:
        dense = _densify(pts_in, 0.005)
        keep = ((np.linalg.norm(dense - pts_in[0], axis=1) > 0.04)
                & (np.linalg.norm(dense - pts_in[-1], axis=1) > 0.04))
        dense = dense[keep]
        for x0, y0, x1, y1, nname in reg.nodes:
            inner = ((dense[:, 0] > x0 + 0.01) & (dense[:, 0] < x1 - 0.01)
                     & (dense[:, 1] > y0 + 0.01) & (dense[:, 1] < y1 - 0.01))
            if inner.any():
                problems.append("connector %s passes through node %s" % (name, nname))
    return {
        "texts_checked": len(texts),
        "line_paths_checked": len(strokes),
        "marker_sets_checked": len(markers),
        "connectors_checked": len(connectors),
        "contained_labels": len(reg.contain),
        "contrast_pairs": sorted(set(reg.contrast)),
        "problems": problems,
    }


# ---------------------------------------------------------------------------
# Output checks
# ---------------------------------------------------------------------------
LEAK_TOKENS = (("/" + "Users" + "/").encode(), ("/" + "home" + "/").encode())


def leak_hits(path):
    data = Path(path).read_bytes()
    return [tok.decode() for tok in LEAK_TOKENS if tok in data]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_outputs(stem, size_in):
    """Verify page size, fonts, metadata, raster geometry and leaks."""
    import pymupdf
    from PIL import Image
    pdf, png = Path(str(stem) + ".pdf"), Path(str(stem) + ".png")
    res = {}
    for f in (pdf, png):
        if not f.is_file() or f.stat().st_size == 0:
            raise AssertionError("missing or empty output %s" % f.name)
    doc = pymupdf.open(str(pdf))
    try:
        if doc.page_count != 1:
            raise AssertionError("%s has %d pages" % (pdf.name, doc.page_count))
        page = doc[0]
        w_pt, h_pt = page.rect.width, page.rect.height
        if abs(w_pt - size_in[0] * 72) > 0.05 or abs(h_pt - size_in[1] * 72) > 0.05:
            raise AssertionError("%s page %.2f x %.2f pt" % (pdf.name, w_pt, h_pt))
        fonts = page.get_fonts(full=True)
        kinds = sorted({f[2] for f in fonts})
        names = sorted({f[3].split("+")[-1] for f in fonts})
        if "Type3" in kinds:
            raise AssertionError("%s embeds Type 3 fonts" % pdf.name)
        bad = [n for n in names if not n.startswith("Inter")]
        if bad:
            raise AssertionError("%s embeds unexpected fonts %s" % (pdf.name, bad))
        if not any(n.startswith("Inter") for n in names):
            raise AssertionError("%s has no Inter font" % pdf.name)
        min_span = min(
            (sp["size"] for b in page.get_text("dict")["blocks"]
             for ln in b.get("lines", []) for sp in ln.get("spans", [])
             if sp.get("text", "").strip()),
            default=7.0,
        )
        if min_span < 6.95:
            raise AssertionError("%s renders glyph at %.2f pt (< 6.95 pt house floor)" % (pdf.name, min_span))
        creator = (doc.metadata or {}).get("creator", "")
        if not creator.startswith("tk_plot_style"):
            raise AssertionError("%s creator %r" % (pdf.name, creator))
        res["pdf"] = {"page_pt": [round(w_pt, 2), round(h_pt, 2)], "font_types": kinds,
                      "fonts": names, "min_span_pt": round(min_span, 2), "creator": creator}
    finally:
        doc.close()
    with Image.open(png) as im:
        mode, size = im.mode, im.size
        dpi = im.info.get("dpi", (0, 0))
    want = (int(round(size_in[0] * PNG_DPI)), int(round(size_in[1] * PNG_DPI)))
    if mode != "RGB" or size != want or abs(dpi[0] - PNG_DPI) > 0.5:
        raise AssertionError("%s is %s %s at %s dpi" % (png.name, mode, size, dpi))
    res["png"] = {"mode": mode, "px": list(size), "dpi": int(round(dpi[0]))}
    for f in (pdf, png):
        hits = leak_hits(f)
        if hits:
            raise AssertionError("%s contains %s" % (f.name, hits))
    res["path_leaks"] = 0
    res["bytes"] = {"pdf": pdf.stat().st_size, "png": png.stat().st_size}
    res["sha256"] = {"pdf": sha256(pdf), "png": sha256(png)}
    return res
