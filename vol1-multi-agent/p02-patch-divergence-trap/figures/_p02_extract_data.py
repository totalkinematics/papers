"""Validated data for the P02 figure suite (Vol. I, P02, "The Local
Patch-Divergence Trap").

Run directly to (re)write ``figures/data/p02_figure_data.json``:

    MPLBACKEND=Agg python figures/_p02_extract_data.py

Ground truth (read-only)
------------------------
* Council ledger ``2026-12-07-tk-full-audit/council_scores.tsv``
  under the paper's corpus lock (Section 4 and Appendix): physical lines 1-594
  (header plus the 593 raw data lines present at 2026-12-08 18:58:26 EST).
  Physical lines 278 (column-shifted tk1/power-bom-docs R10 Opus row,
  4a86aa6) and 296 / 299 (free-text continuations produced by embedded 0x0A
  newlines in the glove1/firmware-app R17 Neon and Opus notes; zero 0x00 NUL
  bytes exist in the file) are malformed and excluded; the manuscript's
  "295/298" names the parent rows of those continuations. The ledger keeps growing after the lock; a handful of
  post-snapshot rows that the manuscript cites are read by explicit physical
  line number and asserted field by field (hand1 R32/R33, robotics R12,
  tk1/sim-kinebench-ios R21). Nothing else after line 594 is used.
* hand1/firmware-app commit trajectory, key ``hand1_firmware_app_trajectory`` of
  ``2026-12-07-tk-full-audit/papers/paper1-blind-council-scaling/
  raw_materials/metrics.json`` (69 commits b6f982c..dc9dab3 with
  ``app/main.py`` and audit-test line counts). Its base entry carries
  ``test_audit_lines = 0`` and no timestamp; the manuscript's Table 3 base
  value (2221 test lines) is used for k = 0.
* The manuscript itself (``sections/*.tex``) for every number that is not a
  count over these files (file maps, diffstats, gate counts, the R31 defect
  partition, Trust-Hierarchy tiers). Those constants live in ``TEX`` below
  with their section and table.

Every recomputed quantity is asserted equal to the manuscript; the figure
scripts plot the manuscript values (identical by assertion), so a change in
either the ledger or the text breaks the build instead of the figure.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import statistics
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAPER_DIR = HERE.parent
DATA_JSON = HERE / "data" / "p02_figure_data.json"

AUDIT_SUBDIR = ("scratch", "2026-12-07-tk-full-audit")
TSV_DISPLAY = "audit-ledger/council_scores.tsv"
METRICS_REL = ("papers", "paper1-blind-council-scaling", "raw_materials", "metrics.json")
METRICS_DISPLAY = "audit-ledger/hand1_trajectory_metrics.json"
METRICS_KEY = "hand1_firmware_app_trajectory"

LOCK_TIMESTAMP = "2026-12-08 18:58:26 EST"
LOCK_PHYS_LINES = 594                       # header + 593 raw data lines
EXCLUDED_LINES = OrderedDict([
    (278, "column-shifted tk1/power-bom-docs R10 Opus row (commit 4a86aa6)"),
    (296, "embedded-newline continuation of line 295 (glove1/firmware-app R17 Neon note)"),
    (299, "embedded-newline continuation of line 298 (glove1/firmware-app R17 Opus note)"),
])
HEADER = ["round", "repo", "slice", "sha", "seat_model", "score", "verdict",
          "critical", "major", "minor", "improvement", "note"]
SEAT_MODEL = {
    "antigravity_purdue/gemini-4-neon": "N",
    "antigravity_purdue/gemini-4-carbon": "C",
    "antigravity_purdue/claude-opus-5-5": "O",
}
SEATS = ("N", "C", "O")
CONTROL_SLICE = "tk1/power-bom-docs-blind"

# ---------------------------------------------------------------------------
# Manuscript constants (sections/*.tex). Units: lines unless stated.
# ---------------------------------------------------------------------------
TEX = {
    # Section 4, Table 2 (strict adjacent n = 177; both-blind n = 160;
    # including round gaps n = 180). (key, label, bold, strict, both-blind, gaps)
    # with (pct, k, lo, hi); gaps rows carry (pct, k) only.
    "table2_unconditional": [
        ("mean_drop", "Triplet mean score drop", True,
         (41.2, 73, 34.3, 48.6), (40.6, 65, 33.3, 48.4), (41.1, 74)),
        ("floor_drop", "Triplet floor drop", True,
         (28.2, 50, 22.1, 35.3), (26.9, 43, 20.6, 34.2), (28.3, 51)),
        ("drop_from_999", "Drop from \u22659/9/9 to <9/9/9", False,
         (12.4, 22, 8.4, 18.1), (10.6, 17, 6.7, 16.4), (12.2, 22)),
        ("maj_inc", "Major finding count increase", True,
         (39.0, 69, 32.1, 46.3), (38.8, 62, 31.5, 46.5), (39.4, 71)),
        ("min_inc", "Minor finding count increase", False,
         (40.7, 72, 33.7, 48.0), (39.4, 63, 32.1, 47.1), (40.0, 72)),
        ("majmin_inc", "Any Major or Minor increase", True,
         (59.9, 106, 52.5, 66.8), (60.6, 97, 52.9, 67.9), (60.0, 108)),
        ("any_inc", "Any Critical, Major, or Minor increase", True,
         (62.7, 111, 55.4, 69.5), (63.8, 102, 56.1, 70.8), (62.8, 113)),
        ("netD_inc", "Net total defect count increase", False,
         (39.0, 69, 32.1, 46.3), (38.1, 61, 31.0, 45.8), (38.3, 69)),
        ("tier_esc", "Worst severity tier escalation", False,
         (19.2, 34, 14.1, 25.6), (18.1, 29, 12.9, 24.8), (19.4, 35)),
    ],
    # Section 4, Table 2 conditional rows (strict adjacent): (key, bold, pct, k, n, lo, hi)
    "table2_conditional": [
        ("floor_lt9_given_ge9", True, 52.4, 22, 42, 37.7, 66.6),
        ("maj_gt0_given_0", True, 53.3, 24, 45, 39.1, 67.1),
        ("cm_gt0_given_0", True, 51.2, 22, 43, 36.8, 65.4),
        ("crit_gt0_given_0", False, 7.9, 12, 151, 4.6, 13.4),
    ],
    "n_strict": 177, "n_bothblind": 160, "n_gaps": 180,
    "n_slices": 12, "n_triplets": 192,
    # Section 4, quintile paragraph (rounded as printed in the text).
    "quintile_text": {"se_mean_q1": 7.74, "se_mean_q5": 8.18, "tw_mean_peak_q3": 8.33,
                      "tw_mean_q5": 8.27, "share999_q1": 27.5, "share999_q5": 17.1},
    # Section 4: dog1/firmware-pi-sim-app candidate (whole slice 58.6% [17/29],
    # 30 triplets; R22-R31 stagnation window 77.8% [7/9]).
    "dog1_rate_pct": 58.6, "dog1_window_esc": (7, 9), "dog1_window_pct": 77.8,
    "robotics_rate_pct": 62.5,
    # Section 5, Table 3: round -> (k, sha, app lines, delta, test lines,
    # theta, N/C/O); R32 is post-snapshot (2026-12-08 19:32:12 EST).
    "table3": [
        ("Base", 0, "b6f982c", 583, None, 2221, 3.81, None),
        ("R24", 60, "5d9e83b", 917, 334, 9821, 10.71, (9, 8, 9)),
        ("R25", 61, "164408d", 1007, 90, 10192, 10.12, (8, 8, 9)),
        ("R26", 62, "0898ff5", 1233, 226, 10880, 8.82, (8, 9, 3)),
        ("R27", 64, "5a4f290", 1329, 96, 11571, 8.71, (9, 8, 9)),
        ("R28", 65, "b30d88a", 1420, 91, 12238, 8.62, (10, 8, 9)),
        ("R29", 66, "2fa62c7", 1721, 301, 12722, 7.39, (8, 7, 9)),
        ("R30", 67, "f6936a3", 2032, 311, 13311, 6.55, (8, 8, 8)),
        ("R31", 68, "dc9dab3", 2506, 474, 13786, 5.50, (8, 8, 7)),
        ("R32", 69, "336cc74", 1386, -1120, 13153, 9.49, (8, 9, 9)),
    ],
    "r33": {"sha": "ab2f52f", "app": 1678, "delta": 292, "scores": (9, 8, 9)},
    "hand1_growth": {"k_from": 56, "app_k56": 806, "net_final": 1700, "net_total": 1923,
                     "share_pct": 88.4, "hours_final": 10.9, "hours_total": 27.6,
                     "g_final": 3.11, "g_window": 2.49, "test_net_total": 11565},
    # Section 5: R31 dc9dab3 file map of app/main.py (2506 lines).
    "r31_forensic_block": (171, 1458, 1288, 51.4),
    "r31_segments": [
        ("descriptor captures", 171, 281),
        ("ctypes readers", 284, 292),
        ("six calibrations", 295, 442),
        ("helpers incl. allowlist", 443, 755),
        ("_scan_tk_ref BFS walker", 756, 1121),
        ("_has_unaccounted_opaque_tk_pin", 1123, 1317),
        ("other forensics", 1318, 1365),
        ("_scrub_sys_last_tk", 1366, 1458),
    ],
    "r31_marks": {"allowlist": (539, 569), "opus_r31_4": (610, 613),
                  "tkinter_create_patch": [(2205, 2224), (2390, 2392)],
                  "clear_app_exc_decorators": 33},
    "r31_gates": 8,
    # Section 5: R32 336cc74 (1386 lines).
    "r32": {"lines": 1386, "pre_last_line": 1116, "clear_session": (355, 396),
            "snapshot_lines": 43, "record_note": (173, 226),
            "diff_two_files": (732, 2485, -1753), "app_diff": (101, 1221, -1120),
            "app_pct": -44.7, "test_diff": (631, 1264, -633), "test_functions": 117,
            "scores_from": (8, 8, 7), "scores_to": (8, 9, 9),
            "mean_from": 7.67, "mean_to": 8.67, "floor_from": 7, "floor_to": 8},
    # Section 5, Table 4: R31 three-seat partition.
    # (id, seat, severity, class, note)
    "r31_partition": [
        ("OPUS-R31-1", "O", "Major", "FN", "partial overlap with NEON-R31-1"),
        ("NEON-R31-1", "N", "Major", "FN", ""),
        ("CARBON-R31-1", "C", "Major", "FN", "single seat"),
        ("OPUS-R31-2", "O", "Major", "INT", "use-after-free, exit 139/138"),
        ("NEON-R31-2", "N", "Minor", "FP", ""),
        ("NEON-R31-3", "N", "Minor", "FP", "partial overlap with CARBON-R31-2"),
        ("CARBON-R31-2", "C", "Minor", "FP", ""),
        ("OPUS-R31-4", "O", "Minor", "T4", "\u201czero user hooks\u201d"),
        ("OPUS-R31-3", "O", "Major", "T1", "architectural rejection; prescribes pre_last"),
    ],
    "r31_seat_totals": {"O": 4, "N": 3, "C": 2},
    # Section 6, Episode 2 (robotics-builds/full).
    "robotics": {
        "lock_floors": {3: 7, 4: 7, 5: 7, 6: 8, 7: 8, 8: 7, 9: 7, 10: 6, 11: 7},
        "lock_triplets": 9, "zero_999": True, "zero_cm0": True, "crit": 1, "major": 61,
        "escalation": (5, 8),
        "rounds": {9: ("41026ea", (7, 8, 7)), 10: ("3008cc4", (8, 7, 6)),
                   11: ("569a0af", (7, 8, 7)), 12: ("177f532", (7, 7, None))},
        "r10_defects": (1, 7, 9), "r11_defects": (0, 10, 15),
        "pytest": {10: 899, 11: 949, 12: 989}, "ci_gates": 10,
        "r12_time": "2026-12-08 19:01:41 EST", "r12_diff": (16, 1662, 565, 1097),
        "verify_servos": (2665, 2839), "codes": 39, "rocky_brain": (1382, 1494),
        "rocky_eyes_cpp": 723, "hexapod_sim": (3798, 3931), "six_tools": (12827, 13337),
        "tests": (12144, 12728),
    },
    # Section 6, Episode 3 (tk1/sim-kinebench-ios).
    "tk1": {
        "r20": ("a48b3d0", (9, 9, 8)), "r20_defects": 8, "r20_gates": 5,
        "r21": ("96587d7", "2026-12-08 19:34:28 EST", 13, 1441, 235, 1206),
        "r22": ("930a3d4", "2026-12-08 21:36:08 EST", 7, 684, 1876, -1192, (9, 10, 9)),
        "phone_base": 742, "phone_py": 847, "phone_delta": 105,
        "phone_ins": 174, "phone_del": 69, "r22_net": -1192,
    },
    # Section 6 / 7: dog1 candidate window R22-R31.
    "dog1_window": (22, 31),
    # Section 3: triggers fired per episode (synthesis table).
    "triggers": {"Ep. 1": "T1\u2013T4", "Ep. 2": "T1, T3, T4", "Ep. 3": "T3, T4"},
}

# Recomputed quintile table (Section 4), asserted to three decimals.
QUINTILES = [
    # n, SE mean, SE min, TW mean, TW min, >=9/9/9 %, C+M=0 %
    (40, 7.738, 7.083, 8.158, 7.525, 27.5, 27.5),
    (37, 7.806, 7.045, 8.225, 7.486, 24.3, 24.3),
    (37, 8.127, 7.458, 8.333, 7.703, 24.3, 24.3),
    (37, 8.131, 7.379, 8.324, 7.595, 21.6, 24.3),
    (41, 8.178, 7.465, 8.268, 7.585, 17.1, 19.5),
]
PER_SLICE = OrderedDict([
    ("dog1/cad-docs", (3, 7)), ("dog1/firmware-pi-sim-app", (17, 29)),
    ("glove1/cad-docs", (6, 9)), ("glove1/firmware-app", (15, 28)),
    ("hand1/cad-guide", (9, 12)), ("hand1/firmware-app", (16, 28)),
    ("robotics-builds/full", (5, 8)), ("site/site-full", (1, 2)),
    ("tk1/cad-spec", (8, 10)), ("tk1/control-skills", (5, 8)),
    ("tk1/power-bom-docs", (9, 17)), ("tk1/sim-kinebench-ios", (12, 19)),
])
DOG1_WINDOW = OrderedDict([
    (22, (8, 8, 8)), (23, (7, 7, 8)), (24, (6, 7, 9)), (25, (8, 8, 9)), (26, (9, 8, 8)),
    (27, (7, 6, 7)), (28, (8, 7, 9)), (29, (7, 8, 8)), (30, (8, 8, 9)), (31, (8, 7, 8)),
])
# Post-snapshot ledger rows cited by the manuscript: physical line ->
# (round, repo, slice, sha prefix, seat, score, (crit, major, minor, imp)).
POST_LOCK_ROWS = OrderedDict([
    (613, (32, "hand1", "firmware-app", "336cc74", "N", 8, (0, 1, 1, 0))),
    (615, (32, "hand1", "firmware-app", "336cc74", "O", 9, (0, 0, 1, 0))),
    (617, (32, "hand1", "firmware-app", "336cc74", "C", 9, (0, 0, 1, 0))),
    (642, (33, "hand1", "firmware-app", "ab2f52f", "N", 9, None)),
    (643, (33, "hand1", "firmware-app", "ab2f52f", "O", 9, None)),
    (646, (33, "hand1", "firmware-app", "ab2f52f", "C", 8, None)),
    (597, (12, "robotics-builds", "full", "177f532", "N", 7, (0, 4, 4, 1))),
    (600, (12, "robotics-builds", "full", "177f532", "C", 7, (0, 3, 1, 0))),
    (624, (21, "tk1", "sim-kinebench-ios", "96587d7", "C", 8, None)),
    (625, (21, "tk1", "sim-kinebench-ios", "96587d7", "N", 8, None)),
    (626, (21, "tk1", "sim-kinebench-ios", "96587d7", "O", 9, None)),
    (666, (22, "tk1", "sim-kinebench-ios", "930a3d4", "N", 9, (0, 0, 1, 0))),
    (672, (22, "tk1", "sim-kinebench-ios", "930a3d4", "O", 9, (0, 0, 1, 0))),
    (675, (22, "tk1", "sim-kinebench-ios", "930a3d4", "C", 10, (0, 0, 0, 0))),
])
POST_LOCK_EXCLUDED = OrderedDict([
    (610, "robotics-builds/full R12 Opus row: the manuscript treats the Opus R12 report as an "
          "incomplete stub at audit freeze and excludes it from verdict totals"),
])


# ---------------------------------------------------------------------------
# Paths (no absolute paths; env overrides first)
# ---------------------------------------------------------------------------
def _audit_dirs():
    env = os.environ.get("TK_AUDIT_SCRATCH")
    if env:
        yield Path(env)
    yield PAPER_DIR.parents[3].joinpath(*AUDIT_SUBDIR)      # workspace audit scratch dir
    yield Path.home().joinpath(".t3", *AUDIT_SUBDIR)


def _find(env_name, rel, display):
    env = os.environ.get(env_name)
    if env:
        p = Path(env)
        if p.is_file():
            return p
        raise FileNotFoundError("%s=%s does not exist" % (env_name, env))
    for d in _audit_dirs():
        p = d.joinpath(*rel)
        if p.is_file():
            return p
    raise FileNotFoundError("not found: %s (set %s)" % (display, env_name))


def tsv_path():
    return _find("P02_COUNCIL_TSV", ("council_scores.tsv",), TSV_DISPLAY)


def metrics_path():
    return _find("P02_METRICS_JSON", METRICS_REL, METRICS_DISPLAY)


# ---------------------------------------------------------------------------
# Ledger
# ---------------------------------------------------------------------------
def _decode(raw_line):
    return raw_line.decode("utf-8", errors="replace").replace("\x00", "").rstrip("\r")


class Review(object):
    __slots__ = ("line", "round", "repo", "slice", "sha", "seat", "score", "verdict",
                 "crit", "major", "minor", "imp", "note")

    def __init__(self, line, f):
        self.line = line
        self.round = int(f[0])
        self.repo, self.slice, self.sha = f[1], f[2], f[3]
        self.seat = SEAT_MODEL[f[4]]
        self.score = int(f[5])
        self.verdict = f[6]
        self.crit, self.major, self.minor, self.imp = (int(v) for v in f[7:11])
        self.note = f[11]

    @property
    def key(self):
        return "%s/%s" % (self.repo, self.slice)


def read_ledger():
    path = tsv_path()
    raw = path.read_bytes()
    lines = raw.split(b"\n")
    assert _decode(lines[0]).split("\t") == HEADER, "unexpected ledger header"
    assert len(lines) > LOCK_PHYS_LINES, "ledger shorter than the corpus lock"
    locked = []
    for phys in range(2, LOCK_PHYS_LINES + 1):
        f = _decode(lines[phys - 1]).split("\t")
        if phys in EXCLUDED_LINES:
            assert len(f) != 12, (phys, "expected a malformed line")
            continue
        assert len(f) == 12, (phys, len(f))
        locked.append(Review(phys, f))
    lock_bytes = b"\n".join(lines[:LOCK_PHYS_LINES]) + b"\n"
    post = {}
    for phys in list(POST_LOCK_ROWS) + list(POST_LOCK_EXCLUDED):
        f = _decode(lines[phys - 1]).split("\t")
        assert len(f) == 12, (phys, "post-snapshot row malformed")
        post[phys] = Review(phys, f)
    meta = {"physical_lines_now": len(lines) - (1 if lines[-1] == b"" else 0),
            "lock_sha256": hashlib.sha256(lock_bytes).hexdigest()}
    return locked, post, meta


def wilson(k, n, z=1.959963984540054):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return 100 * (c - h), 100 * (c + h)


def _close(value, expected, tol, what):
    if abs(float(value) - float(expected)) > tol:
        raise AssertionError("%s: recomputed %r, manuscript %r" % (what, value, expected))


def _agg(seats):
    sc = [seats[s].score for s in SEATS]
    return {"mean": sum(sc) / 3.0, "floor": min(sc), "scores": sc,
            "C": sum(seats[s].crit for s in SEATS), "M": sum(seats[s].major for s in SEATS),
            "m": sum(seats[s].minor for s in SEATS)}


def _tier(a):
    return 3 if a["C"] > 0 else 2 if a["M"] > 0 else 1 if a["m"] > 0 else 0


EVENTS = OrderedDict([
    ("mean_drop", lambda p, n: n["mean"] < p["mean"]),
    ("floor_drop", lambda p, n: n["floor"] < p["floor"]),
    ("drop_from_999", lambda p, n: p["floor"] >= 9 and n["floor"] < 9),
    ("maj_inc", lambda p, n: n["M"] > p["M"]),
    ("min_inc", lambda p, n: n["m"] > p["m"]),
    ("majmin_inc", lambda p, n: n["M"] > p["M"] or n["m"] > p["m"]),
    ("any_inc", lambda p, n: n["C"] > p["C"] or n["M"] > p["M"] or n["m"] > p["m"]),
    ("netD_inc", lambda p, n: (n["C"] + n["M"] + n["m"]) > (p["C"] + p["M"] + p["m"])),
    ("tier_esc", lambda p, n: _tier(n) > _tier(p)),
])
CONDITIONALS = OrderedDict([
    ("floor_lt9_given_ge9", (lambda p: p["floor"] >= 9, lambda n: n["floor"] < 9)),
    ("maj_gt0_given_0", (lambda p: p["M"] == 0, lambda n: n["M"] > 0)),
    ("cm_gt0_given_0", (lambda p: p["C"] + p["M"] == 0, lambda n: n["C"] + n["M"] > 0)),
    ("crit_gt0_given_0", (lambda p: p["C"] == 0, lambda n: n["C"] > 0)),
])


def corpus_checks(locked):
    """Recompute Section 4 from the locked ledger; returns the plotted data."""
    assert len(locked) == 590, len(locked)
    assert dict(Counter(r.seat for r in locked)) == {"N": 200, "C": 196, "O": 194}
    assert len({r.repo for r in locked}) == 6
    assert len({r.key for r in locked}) == 13
    assert sum(r.verdict == "PASS_10" for r in locked) == 60
    assert all((r.score == 10) == (r.verdict == "PASS_10") for r in locked)
    keys = Counter((r.key, r.round, r.seat) for r in locked)
    assert max(keys.values()) == 1, "duplicate (slice, round, seat)"
    rounds = defaultdict(dict)
    for r in locked:
        rounds[(r.key, r.round)][r.seat] = r
    assert len(rounds) == 200, len(rounds)
    trip = {k: v for k, v in rounds.items() if len(v) == 3}
    assert len(trip) == 193, len(trip)
    assert all(len({v[s].sha[:7] for s in SEATS}) == 1 for v in trip.values())
    anyb = {k for k, v in trip.items() if any("blind" in v[s].note.lower() for s in SEATS)}
    allb = {k for k, v in trip.items() if all("blind" in v[s].note.lower() for s in SEATS)}
    assert (len(anyb), len(allb)) == (176, 174), (len(anyb), len(allb))

    # Seat means over the 176 blind triplets (Section 4 seat paragraph).
    for s, mean, passes in (("N", 8.26, 23), ("C", 8.19, 21), ("O", 8.22, 1)):
        sc = [trip[k][s].score for k in anyb]
        _close(statistics.mean(sc), mean, 0.005, "seat mean %s" % s)
        assert sum(x == 10 for x in sc) == passes, s

    slices = sorted({k[0] for k in trip if k[0] != CONTROL_SLICE})
    order = {sl: sorted(r for (s, r) in trip if s == sl) for sl in slices}
    assert len(slices) == TEX["n_slices"]
    assert sum(len(v) for v in order.values()) == TEX["n_triplets"]

    strict, gaps, bothb = [], [], []
    for sl in slices:
        rr = order[sl]
        for a, b in zip(rr, rr[1:]):
            p, n = _agg(trip[(sl, a)]), _agg(trip[(sl, b)])
            gaps.append((sl, a, b, p, n))
            if b == a + 1:
                strict.append((sl, a, b, p, n))
                if (sl, a) in anyb and (sl, b) in anyb:
                    bothb.append((sl, a, b, p, n))
    assert (len(strict), len(bothb), len(gaps)) == (TEX["n_strict"], TEX["n_bothblind"],
                                                    TEX["n_gaps"])

    unconditional = []
    for key, label, bold, s_row, b_row, g_row in TEX["table2_unconditional"]:
        fn = EVENTS[key]
        for lst, row, what in ((strict, s_row, "strict"), (bothb, b_row, "both-blind"),
                               (gaps, g_row, "gaps")):
            k = sum(bool(fn(p, n)) for (_, _, _, p, n) in lst)
            assert k == row[1], (key, what, k, row[1])
            _close(100.0 * k / len(lst), row[0], 0.05, "%s %s pct" % (key, what))
            if len(row) == 4:
                lo, hi = wilson(k, len(lst))
                _close(lo, row[2], 0.051, "%s %s CI lo" % (key, what))
                _close(hi, row[3], 0.051, "%s %s CI hi" % (key, what))
        unconditional.append({"key": key, "label": label, "bold": bold,
                              "strict": list(s_row), "bothblind": list(b_row),
                              "gaps": list(g_row)})
    conditional = []
    for key, bold, pct, k_tex, n_tex, lo_tex, hi_tex in TEX["table2_conditional"]:
        cp, cn = CONDITIONALS[key]
        sub = [(p, n) for (_, _, _, p, n) in strict if cp(p)]
        k = sum(bool(cn(n)) for p, n in sub)
        assert (k, len(sub)) == (k_tex, n_tex), (key, k, len(sub))
        lo, hi = wilson(k, len(sub))
        _close(lo, lo_tex, 0.051, key + " CI lo")
        _close(hi, hi_tex, 0.051, key + " CI hi")
        _close(100.0 * k / len(sub), pct, 0.05, key + " pct")
        conditional.append({"key": key, "bold": bold, "pct": pct, "k": k, "n": len(sub),
                            "lo": lo_tex, "hi": hi_tex})

    per_slice = []
    for sl in slices:
        lst = [(p, n) for (s, _, _, p, n) in strict if s == sl]
        k = sum(bool(EVENTS["majmin_inc"](p, n)) for p, n in lst)
        assert (k, len(lst)) == PER_SLICE[sl], (sl, k, len(lst))
        lo, hi = wilson(k, len(lst))
        per_slice.append({"slice": sl, "k": k, "n": len(lst), "pct": 100.0 * k / len(lst),
                          "wilson": [lo, hi], "triplets": len(order[sl]),
                          "rounds": [order[sl][0], order[sl][-1]]})
    assert sum(d["k"] for d in per_slice) == 106
    dog1 = next(d for d in per_slice if d["slice"] == "dog1/firmware-pi-sim-app")
    _close(dog1["pct"], TEX["dog1_rate_pct"], 0.05, "dog1 rate")
    assert dog1["triplets"] == 30
    dog1_w = [(p, n) for (s, a, b, p, n) in strict
              if s == "dog1/firmware-pi-sim-app" and 22 <= a and b <= 31]
    dog1_wk = sum(bool(EVENTS["majmin_inc"](p, n)) for p, n in dog1_w)
    assert (dog1_wk, len(dog1_w)) == TEX["dog1_window_esc"], (dog1_wk, len(dog1_w))
    _close(100.0 * dog1_wk / len(dog1_w), TEX["dog1_window_pct"], 0.05, "dog1 window rate")
    rob = next(d for d in per_slice if d["slice"] == "robotics-builds/full")
    _close(rob["pct"], TEX["robotics_rate_pct"], 0.05, "robotics rate")

    qrows = defaultdict(list)
    for sl in slices:
        rr = order[sl]
        R = len(rr)
        for k, r in enumerate(rr):
            q = min(int(5.0 * k / (R - 1) + 1e-12), 4)
            qrows[q].append((sl, _agg(trip[(sl, r)])))
    quintiles = []
    for q in range(5):
        lst = qrows[q]
        by_slice = defaultdict(list)
        for sl, a in lst:
            by_slice[sl].append(a)
        row = (len(lst),
               statistics.mean(statistics.mean(a["mean"] for a in v) for v in by_slice.values()),
               statistics.mean(statistics.mean(a["floor"] for a in v) for v in by_slice.values()),
               statistics.mean(a["mean"] for _, a in lst),
               statistics.mean(a["floor"] for _, a in lst),
               100.0 * sum(a["floor"] >= 9 for _, a in lst) / len(lst),
               100.0 * sum(a["C"] + a["M"] == 0 for _, a in lst) / len(lst))
        exp = QUINTILES[q]
        assert row[0] == exp[0], (q, row[0])
        for i, nd in ((1, 3), (2, 3), (3, 3), (4, 3), (5, 1), (6, 1)):
            assert round(row[i], nd) == exp[i], (q, i, row[i], exp[i])
        quintiles.append({"q": q + 1, "n": row[0], "se_mean": row[1], "se_min": row[2],
                          "tw_mean": row[3], "tw_min": row[4], "share999": row[5],
                          "share_cm0": row[6]})
    qt = TEX["quintile_text"]
    _close(quintiles[0]["se_mean"], qt["se_mean_q1"], 0.005, "SE mean Q1")
    _close(quintiles[4]["se_mean"], qt["se_mean_q5"], 0.005, "SE mean Q5")
    _close(quintiles[2]["tw_mean"], qt["tw_mean_peak_q3"], 0.005, "TW mean Q3")
    _close(quintiles[4]["tw_mean"], qt["tw_mean_q5"], 0.005, "TW mean Q5")
    assert max(range(5), key=lambda i: quintiles[i]["tw_mean"]) == 2
    s999 = [round(d["share999"], 1) for d in quintiles]
    assert s999[0] == qt["share999_q1"] and s999[-1] == qt["share999_q5"]
    assert all(a >= b for a, b in zip(s999, s999[1:])), "share must be non-increasing"
    return trip, anyb, {"unconditional": unconditional, "conditional": conditional,
                        "per_slice": per_slice, "quintiles": quintiles}


def episode_checks(trip, anyb, post):
    """In-lock triplets and post-snapshot rows for the three episodes and
    the dog1 candidate window."""
    def scores(sl, r):
        v = trip[(sl, r)]
        return [v[s].score for s in SEATS], v["N"].sha[:7]

    out = {}
    # Episode 1: hand1/firmware-app R24-R31 (Table 3).
    h = []
    for name, k, sha, app, delta, test, theta, nco in TEX["table3"]:
        if nco is None or name == "R32":
            continue
        r = int(name[1:])
        sc, s7 = scores("hand1/firmware-app", r)
        assert s7 == sha and tuple(sc) == tuple(nco), (name, s7, sc)
        assert ("hand1/firmware-app", r) in anyb
        h.append({"round": r, "sha": sha, "scores": sc})
    out["hand1_lock_rounds"] = h

    # Episode 2: robotics-builds/full R3-R11 under the lock.
    rob = TEX["robotics"]
    rr = sorted(r for (s, r) in trip if s == "robotics-builds/full")
    assert rr == list(range(3, 12)) and all(("robotics-builds/full", r) in anyb for r in rr)
    floors = {r: min(scores("robotics-builds/full", r)[0]) for r in rr}
    assert floors == rob["lock_floors"], floors
    aggs = [_agg(trip[("robotics-builds/full", r)]) for r in rr]
    assert not any(a["floor"] >= 9 for a in aggs)
    assert not any(a["C"] + a["M"] == 0 for a in aggs)
    assert sum(a["C"] for a in aggs) == rob["crit"] and sum(a["M"] for a in aggs) == rob["major"]
    for r in (9, 10, 11):
        sha, nco = rob["rounds"][r]
        sc, s7 = scores("robotics-builds/full", r)
        assert s7 == sha and tuple(sc) == nco, (r, s7, sc)
    a10, a11 = _agg(trip[("robotics-builds/full", 10)]), _agg(trip[("robotics-builds/full", 11)])
    assert (a10["C"], a10["M"], a10["m"]) == rob["r10_defects"]
    assert (a11["C"], a11["M"], a11["m"]) == rob["r11_defects"]
    out["robotics_lock_floors"] = {str(r): f for r, f in floors.items()}

    # Episode 3: tk1/sim-kinebench-ios R20 under the lock.
    sha, nco = TEX["tk1"]["r20"]
    sc, s7 = scores("tk1/sim-kinebench-ios", 20)
    assert s7 == sha and tuple(sc) == nco
    assert ("tk1/sim-kinebench-ios", 21) not in trip and ("tk1/sim-kinebench-ios", 22) not in trip

    # dog1/firmware-pi-sim-app candidate window R22-R31 (in lock).
    d = OrderedDict()
    for r, nco in DOG1_WINDOW.items():
        sc, _ = scores("dog1/firmware-pi-sim-app", r)
        assert tuple(sc) == nco, (r, sc)
        d[str(r)] = sc
    later = [r for (s, r) in trip if s == "dog1/firmware-pi-sim-app" and r > 21]
    assert not any(min(scores("dog1/firmware-pi-sim-app", r)[0]) >= 10 for r in later)
    assert max(later) == 31 and tuple(scores("dog1/firmware-pi-sim-app", 31)[0]) == (8, 7, 8)
    out["dog1_window"] = d

    # Post-snapshot rows, asserted field by field.
    for phys, (rnd, repo, sl, sha7, seat, score, cmmi) in POST_LOCK_ROWS.items():
        r = post[phys]
        assert (r.round, r.repo, r.slice, r.sha[:7], r.seat, r.score) == \
            (rnd, repo, sl, sha7, seat, score), (phys, r.round, r.repo, r.slice, r.sha, r.seat)
        if cmmi is not None:
            assert (r.crit, r.major, r.minor, r.imp) == cmmi, phys
    r610 = post[610]
    assert (r610.round, r610.key, r610.sha[:7], r610.seat) == (12, "robotics-builds/full",
                                                               "177f532", "O")

    def post_triplet(lines):
        got = {post[p].seat: post[p].score for p in lines}
        return [got.get(s) for s in SEATS]

    out["post"] = {
        "hand1_r32": post_triplet((613, 615, 617)),
        "hand1_r33": post_triplet((642, 643, 646)),
        "robotics_r12": post_triplet((597, 600)),
        "tk1_r21_floor": min(post[p].score for p in (624, 625, 626)),
        "tk1_r22": post_triplet((666, 672, 675)),
        "tk1_r22_floor": min(post[p].score for p in (666, 672, 675)),
    }
    assert out["post"]["hand1_r32"] == list(TEX["table3"][-1][7])
    assert out["post"]["hand1_r33"] == list(TEX["r33"]["scores"])
    assert out["post"]["robotics_r12"] == [7, 7, None]
    assert out["post"]["tk1_r21_floor"] == 8
    assert out["post"]["tk1_r22"] == list(TEX["tk1"]["r22"][6])
    assert out["post"]["tk1_r22_floor"] == 9
    return out


def hand1_trajectory():
    m = json.loads(metrics_path().read_text(encoding="utf-8"))
    t = m[METRICS_KEY]
    assert len(t) == 69
    tex = {row[1]: row for row in TEX["table3"] if row[1] <= 68}
    anchors = {55: ("1d8c3f6", 802, 8887), 56: ("9d5c557", 806, 9040),
               57: ("d2ed50d", 828, 9278), 58: ("4d10daf", 834, 9322),
               59: ("b85851f", 837, 9374), 63: ("82c8cb6", 1326, 11494)}
    for k, row in tex.items():
        anchors[k] = (row[2], row[3], row[5] if k else 0)
    for k, (sha, app, test) in anchors.items():
        e = t[k]
        assert (e["sha"][:7], e["app_main_lines"], e["test_audit_lines"]) == (sha, app, test), k
    assert t[0]["test_audit_lines"] == 0 and t[0]["ts"] == 0      # base entry: no test count
    app = [e["app_main_lines"] for e in t]
    test = [e["test_audit_lines"] for e in t]
    test[0] = TEX["table3"][0][5]                                 # 2221 (Table 3 base)
    g = TEX["hand1_growth"]
    assert app[68] - app[56] == g["net_final"] and app[68] - app[0] == g["net_total"]
    _close(100.0 * g["net_final"] / g["net_total"], g["share_pct"], 0.05, "share 88.4")
    _close(app[68] / app[56], g["g_final"], 0.005, "g 3.11")
    _close(app[68] / app[61], g["g_window"], 0.005, "g 2.49")
    _close((t[68]["ts"] - t[56]["ts"]) / 3600.0, g["hours_final"], 0.05, "10.9 h")
    _close((t[68]["ts"] - t[1]["ts"]) / 3600.0, g["hours_total"], 0.05, "27.6 h")
    assert test[68] - test[0] == g["test_net_total"]
    for name, k, sha, a, delta, te, theta, nco in TEX["table3"]:
        _close(te / a, theta, 0.005, "theta " + name)
        if delta is not None and k <= 68:
            prev = TEX["table3"][[r[0] for r in TEX["table3"]].index(name) - 1]
            assert a - prev[3] == delta, name
    r31, r32 = TEX["table3"][-2], TEX["table3"][-1]
    assert r32[3] - r31[3] == r32[4] == TEX["r32"]["app_diff"][2]
    two31, two32 = r31[3] + r31[5], r32[3] + r32[5]
    assert two32 - two31 == TEX["r32"]["diff_two_files"][2] == -1753
    assert r32[5] - r31[5] == TEX["r32"]["test_diff"][2]
    blk = TEX["r31_forensic_block"]
    assert blk[1] - blk[0] + 1 == blk[2]
    _close(100.0 * blk[2] / r31[3], blk[3], 0.05, "forensic share")
    seg = TEX["r31_segments"]
    assert sum(b - a + 1 for _, a, b in seg) == blk[2] - 5     # 2 + 2 + 1 gap lines
    assert TEX["r32"]["clear_session"][1] - TEX["r32"]["clear_session"][0] + 1 + 1 == \
        TEX["r32"]["snapshot_lines"]
    return {"k": list(range(69)), "sha": [e["sha"][:7] for e in t], "app": app, "test": test,
            "ts": [e["ts"] for e in t]}


def build():
    locked, post, meta = read_ledger()
    trip, anyb, corpus = corpus_checks(locked)
    episodes = episode_checks(trip, anyb, post)
    traj = hand1_trajectory()
    rob = TEX["robotics"]
    assert rob["r12_diff"][1] - rob["r12_diff"][2] == rob["r12_diff"][3]
    t21 = TEX["tk1"]["r21"]
    assert t21[3] - t21[4] == t21[5]
    t22 = TEX["tk1"]["r22"]
    assert t22[3] - t22[4] == t22[5] == TEX["tk1"]["r22_net"]
    data = {
        "provenance": {
            "ledger": TSV_DISPLAY,
            "lock": {"timestamp": LOCK_TIMESTAMP, "physical_lines": LOCK_PHYS_LINES,
                     "data_lines": LOCK_PHYS_LINES - 1,
                     "excluded_lines": {str(k): v for k, v in EXCLUDED_LINES.items()},
                     "sha256_of_lines_1_594": meta["lock_sha256"]},
            "post_snapshot_rows_used": {str(k): "%s R%d %s %s=%d" % (
                v[1] + "/" + v[2], v[0], v[3], v[4], v[5]) for k, v in POST_LOCK_ROWS.items()},
            "post_snapshot_rows_not_plotted": {str(k): v for k, v in POST_LOCK_EXCLUDED.items()},
            "trajectory": "%s :: %s" % (METRICS_DISPLAY, METRICS_KEY),
            "trajectory_override": "k = 0 test lines set to 2221 (Table 3 base; the JSON "
                                   "base entry carries 0 and no timestamp)",
            "manuscript": "sections/*.tex (constants in _p02_extract_data.TEX)",
        },
        "tex": TEX,
        "corpus": corpus,
        "episodes": episodes,
        "hand1_trajectory": traj,
    }
    data = json.loads(json.dumps(data))      # tuples -> lists, as in the snapshot
    # The ledger keeps growing after the lock; its current length is reported
    # but kept out of the snapshot so the committed JSON is deterministic.
    data["_ledger_physical_lines_at_build"] = meta["physical_lines_now"]
    return data


def main():
    data = build()
    n_now = data.pop("_ledger_physical_lines_at_build")
    DATA_JSON.parent.mkdir(parents=True, exist_ok=True)
    DATA_JSON.write_text(json.dumps(data, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    c = data["corpus"]
    print("ledger lock sha256:", data["provenance"]["lock"]["sha256_of_lines_1_594"])
    print("ledger physical lines at build (not stored):", n_now)
    print("quintiles:", [(q["q"], round(q["se_mean"], 3), round(q["tw_mean"], 3),
                          round(q["share999"], 1)) for q in c["quintiles"]])
    print("per-slice:", [(d["slice"], d["k"], d["n"]) for d in c["per_slice"]])
    print("post:", data["episodes"]["post"])
    print("wrote", DATA_JSON.relative_to(PAPER_DIR))


if __name__ == "__main__":
    main()
