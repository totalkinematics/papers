# Experimental Log: Multi-Repository Strictly Blind Cross-Family Adversarial Council & Two-Lane Scaling Study

All metrics below are extracted verbatim from `council_scores.tsv`, `reports/council-*.md`, repository git histories, and observed macOS host telemetry during the December 2026 autonomous engineering campaign.

## 1. Corpus & Campaign Overview
- **Repositories audited:** 6 (`tk1`/robot, `hand1`/tkhand, `glove1`, `dog1`, `robotics-builds`, `totalkinematics.tech`)
- **Independent engineering slices:** 13
- **Unique logged seat reviews:** 590
- **Complete 3-seat council rounds (Neon + Carbon + Opus on identical commit SHA):** 193 total (176 strictly blind-protocol rounds)
- **Completed audit reports (>= 2.5 KB):** 593 reports
  - `carbon`: 197 reports, 3.86 MB total, median 2242 words (mean 2197 words)
  - `neon`: 198 reports, 3.75 MB total, median 2085 words (mean 2216 words)
  - `opus`: 198 reports, 4.94 MB total, median 3304 words (mean 3460 words)

## 2. Per-Model Audit Rigor & Severity Distribution
| Model | Reviews (n) | Mean Score | Median | 10/10 Rate | Critical | Major | Minor | Improvement | Mean Defects/Rev |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `gemini-4-neon` | 200 | 8.27 | 8.0 | 15.5% (31/200) | 31 | 208 | 356 | 38 | 2.98 |
| `gemini-4-carbon` | 196 | 8.25 | 8.0 | 13.8% (27/196) | 10 | 218 | 302 | 41 | 2.70 |
| `claude-opus-5-5` | 194 | 8.24 | 9.0 | 1.0% (2/194) | 13 | 76 | 377 | 209 | 2.40 |

## 3. Cross-Family Complementarity Across Complete 3-Seat Triplets

### All Complete 3-Seat Rounds (N = 193)
- Unanimous 10/10/10 rounds: 1 / 193
- Exact 3-way score agreement: 30 / 193
- Inter-seat score spread (max - min): mean = 1.29, median = 1.0, max = 6.0
- Single-seat false-pass count (seat gave 10/10 while >=1 other seat caught real defect(s) < 10): `{'gemini-4-carbon': 26, 'gemini-4-neon': 30, 'claude-opus-5-5': 1}`
- Single-seat false-pass where another seat caught Critical/Major: `{'gemini-4-carbon': 6, 'gemini-4-neon': 8, 'claude-opus-5-5': 1}`
- Sole blocker (seat was the ONLY model below 10/10 when the other two gave 10/10): `{'claude-opus-5-5': 15}`
- Sole Critical/Major catcher (only seat finding >=1 Crit/Maj in round): `{'gemini-4-neon': 9, 'claude-opus-5-5': 6, 'gemini-4-carbon': 35}`
- Pairwise score MAE: `{'gemini-4-neon__vs__gemini-4-carbon': 0.756, 'gemini-4-neon__vs__claude-opus-5-5': 0.886, 'gemini-4-carbon__vs__claude-opus-5-5': 0.948}`
- Pairwise Pass-10 binary agreement rate: `{'gemini-4-neon__vs__gemini-4-carbon': 0.8653, 'gemini-4-neon__vs__claude-opus-5-5': 0.8394, 'gemini-4-carbon__vs__claude-opus-5-5': 0.8601}`

### Strictly Blind 3-Seat Rounds (N = 176)
- Unanimous 10/10/10 rounds: 0 / 176
- Exact 3-way score agreement: 28 / 176
- Inter-seat score spread (max - min): mean = 1.31, median = 1.0, max = 6.0
- Single-seat false-pass count (seat gave 10/10 while >=1 other seat caught real defect(s) < 10): `{'gemini-4-carbon': 21, 'gemini-4-neon': 23, 'claude-opus-5-5': 1}`
- Single-seat false-pass where another seat caught Critical/Major: `{'gemini-4-carbon': 6, 'gemini-4-neon': 8, 'claude-opus-5-5': 1}`
- Sole blocker (seat was the ONLY model below 10/10 when the other two gave 10/10): `{'claude-opus-5-5': 10}`
- Sole Critical/Major catcher (only seat finding >=1 Crit/Maj in round): `{'gemini-4-neon': 8, 'claude-opus-5-5': 6, 'gemini-4-carbon': 35}`
- Pairwise score MAE: `{'gemini-4-neon__vs__gemini-4-carbon': 0.761, 'gemini-4-neon__vs__claude-opus-5-5': 0.898, 'gemini-4-carbon__vs__claude-opus-5-5': 0.966}`
- Pairwise Pass-10 binary agreement rate: `{'gemini-4-neon__vs__gemini-4-carbon': 0.8636, 'gemini-4-neon__vs__claude-opus-5-5': 0.8636, 'gemini-4-carbon__vs__claude-opus-5-5': 0.875}`

## 4. Defect Domain Taxonomy by Reviewer Model (Reviews Flagging >=1 Defect)
| Defect Theme | Gemini 4 Neon | Gemini 4 Carbon | Claude Opus 5.5 |
|---|---:|---:|---:|
| CAD/Mechanics/Geometry | 46 | 49 | 43 |
| Control/Firmware/RL-Safety | 78 | 94 | 84 |
| Docs/BOM/Build-Guide | 60 | 71 | 74 |
| Memory/Crash/Concurrency | 30 | 18 | 24 |
| Other | 17 | 15 | 8 |
| Test/Mutation-Adequacy | 53 | 57 | 122 |
| Validation/Parsing/Numerics | 46 | 45 | 30 |

## 5. Longitudinal Slice Convergence Matrix
- **dog1/cad-docs** (8 logged rounds): R2(7/9/7) -> R3(7/7/7) -> R4(6/6/7) -> R5(7/7/7) -> R6(7/8/7) -> R7(8/9/8) -> R8(8/8/8) -> R9(8/10/9)
- **dog1/firmware-pi-sim-app** (31 logged rounds): R1(5/?/?) -> R2(8/9/9) -> R3(10/10/9) -> R4(10/10/7) -> R5(8/8/9) -> R6(8/8/9) -> R7(10/10/9) -> R8(10/10/9) -> R9(9/9/9) -> R10(8/8/9) -> R11(9/9/9) -> R12(9/9/9) -> R13(10/9/9) -> R14(9/8/9) -> R15(9/8/8) -> R16(9/6/9) -> R17(8/10/9) -> R18(8/8/9) -> R19(9/10/9) -> R20(10/10/9) -> R21(10/10/8) -> R22(8/8/8) -> R23(7/7/8) -> R24(6/7/9) -> R25(8/8/9) -> R26(9/8/8) -> R27(7/6/7) -> R28(8/7/9) -> R29(7/8/8) -> R30(8/8/9) -> R31(8/7/8)
- **glove1/cad-docs** (11 logged rounds): R1(6/?/?) -> R2(8/8/7) -> R3(7/7/8) -> R4(6/8/8) -> R5(6/6/7) -> R6(6/9/9) -> R7(6/7/7) -> R8(7/8/8) -> R9(8/9/9) -> R10(9/9/8) -> R11(9/7/8)
- **glove1/firmware-app** (32 logged rounds): R1(8/8/?) -> R2(10/9/9) -> R3(10/10/9) -> R4(10/10/9) -> R5(9/8/8) -> R6(7/9/9) -> R7(9/10/9) -> R8(9/8/9) -> R9(9/8/9) -> R10(9/?/9) -> R11(10/8/9) -> R12(10/8/9) -> R13(9/9/9) -> R14(9/9/9) -> R15(8/8/10) -> R16(9/8/8) -> R17(8/8/9) -> R18(9/9/9) -> R19(9/8/9) -> R20(9/10/9) -> R21(10/9/9) -> R22(9/8/9) -> R23(9/9/9) -> R24(9/8/9) -> R25(9/7/9) -> R26(9/9/9) -> R27(9/8/9) -> R28(9/10/9) -> R29(10/10/9) -> R30(10/9/9) -> R31(9/9/9) -> R32(9/9/9)
- **hand1/cad-guide** (13 logged rounds): R1(7/8/7) -> R2(5/6/8) -> R3(6/6/8) -> R4(6/7/7) -> R5(6/9/7) -> R6(8/9/7) -> R7(7/8/8) -> R8(8/8/9) -> R9(9/8/9) -> R10(9/9/9) -> R11(8/9/9) -> R12(8/10/8) -> R13(9/10/8)
- **hand1/firmware-app** (31 logged rounds): R1(7/8/8) -> R2(9/9/9) -> R3(10/9/9) -> R4(10/8/9) -> R5(8/8/9) -> R6(10/9/9) -> R7(9/7/3) -> R8(10/10/9) -> R9(10/8/9) -> R10(10/8/9) -> R11(9/8/9) -> R12(8/8/9) -> R13(9/9/9) -> R14(10/9/9) -> R15(9/9/9) -> R16(9/9/?) -> R17(9/9/9) -> R18(9/8/9) -> R19(8/8/9) -> R20(10/10/9) -> R21(10/10/9) -> R22(10/10/9) -> R23(8/6/9) -> R24(9/8/9) -> R25(8/8/9) -> R26(8/9/3) -> R27(9/8/9) -> R28(10/8/9) -> R29(8/7/9) -> R30(8/8/8) -> R31(8/8/7)
- **robotics-builds/full** (9 logged rounds): R3(7/7/7) -> R4(8/8/7) -> R5(8/7/7) -> R6(8/10/8) -> R7(8/8/8) -> R8(7/7/8) -> R9(7/8/7) -> R10(8/7/6) -> R11(7/8/7)
- **site/site-full** (3 logged rounds): R1(9/8/8) -> R2(10/10/9) -> R3(9/8/9)
- **tk1/cad-spec** (11 logged rounds): R1(7/6/8) -> R2(5/5/3) -> R3(6/8/7) -> R4(5/8/8) -> R5(7/8/9) -> R6(9/9/3) -> R7(9/7/3) -> R8(9/9/8) -> R9(8/9/9) -> R10(9/8/8) -> R11(8/8/8)
- **tk1/control-skills** (9 logged rounds): R1(5/7/5) -> R2(7/7/3) -> R3(7/8/8) -> R4(8/8/7) -> R5(7/7/7) -> R6(8/7/7) -> R7(7/7/4) -> R8(5/7/6) -> R9(7/8/4)
- **tk1/power-bom-docs** (21 logged rounds): R1(8/?/?) -> R2(10/10/9) -> R3(10/10/10) -> R4(8/9/8) -> R5(8/8/9) -> R6(8/8/9) -> R7(7/8/8) -> R8(7/8/9) -> R9(7/9/8) -> R10(9/8/?) -> R11(6/8/8) -> R12(10/9/9) -> R13(9/8/7) -> R14(8/8/8) -> R15(8/8/9) -> R16(7/8/9) -> R17(9/6/9) -> R18(9/8/9) -> R19(9/8/9) -> R20(7/7/8) -> R21(8/10/9)
- **tk1/power-bom-docs-blind** (1 logged rounds): R1(7/7/9)
- **tk1/sim-kinebench-ios** (20 logged rounds): R1(7/9/8) -> R2(8/8/8) -> R3(9/8/9) -> R4(9/8/9) -> R5(9/7/9) -> R6(7/7/9) -> R7(10/8/9) -> R8(9/10/9) -> R9(9/8/9) -> R10(8/8/9) -> R11(8/8/9) -> R12(8/8/9) -> R13(8/8/8) -> R14(9/8/9) -> R15(9/7/9) -> R16(9/8/9) -> R17(9/9/8) -> R18(9/9/9) -> R19(9/9/9) -> R20(9/9/8)

## 6. Case Study A: The Local Patch Divergence Trap (`hand1/firmware-app` R25-R31 -> R32)
- Base commit `b6f982c`: `app/main.py` = 583 LOC, `tests/test_audit_20261207_fw_app.py` = 0 LOC.
- Peak R31 commit `dc9dab3` (68 commits from base): `app/main.py` = 2506 LOC (+1923 LOC; ~1,288 LOC of CPython/NumPy ctypes heap forensics + 6 import-time struct-offset calibrations + `_tkinter.create` monkeypatch), `tests/test_audit_20261207_fw_app.py` = 13786 LOC.
- Key R25-R31 commit milestones:
  - `b6f982c`: `app/main.py`=583 LOC, `test_audit`=0 LOC — BASE
  - `9e98845`: `app/main.py`=585 LOC, `test_audit`=2772 LOC — Seed TeleopFilter resets with live _hand_base to reject first-frame glitches (OPUS-4)
  - `4252583`: `app/main.py`=598 LOC, `test_audit`=3962 LOC — fix(app,lint): read P.JOINTS dynamically in sim.py and use force-exclude basename globs in pyproject.toml (Audit 2026-12-07, OPUS-R8-1, OPUS-R8-2)
  - `3db41d4`: `app/main.py`=619 LOC, `test_audit`=5444 LOC — fix(app): arm resync on BaseException in SerialLink/hold_until_enter and guard --frames >= 1 (NEON-R12-1, CARBON-R12-4)
  - `0898ff5`: `app/main.py`=1233 LOC, `test_audit`=10880 LOC — fix(hand1-fw-app): avoid sys.last_* Tk pinning, detach tracebacks, release modal grabs on save_pose errors, and import ttk/simpledialog upfront (NEON-R25-1..3, CARBON-R25-1..3, OPUS-R25-1)
  - `82c8cb6`: `app/main.py`=1326 LOC, `test_audit`=11494 LOC — fix(app): non-modal inline save_pose, preserve detached tracebacks, cover all App methods, and deep-scrub sys.last_* (R27)
  - `b30d88a`: `app/main.py`=1420 LOC, `test_audit`=12238 LOC — fix(app): zero-descriptor fail-closed sys.last_* BFS scrub, guarded SIGINT restore, and resilient detached-tb note handling (R28)
  - `2fa62c7`: `app/main.py`=1721 LOC, `test_audit`=12722 LOC — fix(app): identity-only Tk scan, non-GC NumPy/datetime/opaque liveness scrub, ephemeral globals, and interrupt-safe exc drain (R29)
  - `f6936a3`: `app/main.py`=2032 LOC, `test_audit`=13311 LOC — fix(app,tests): close all R29 Tk scan/scrub, metaclass, opaque-liveness, and SIG_IGN findings (R30)
  - `dc9dab3`: `app/main.py`=2506 LOC, `test_audit`=13786 LOC — fix(app,tests): close all R30 non-GC Tkapp/tp_traverse/tracker/live-Tk/SIG_IGN/timing findings and add macOS background Tk test hook (R31)
- Blind Council R31 findings at `dc9dab3` (Neon 8, Carbon 8, Opus 7):
  - Neon caught `NEON-R31-1` (Major): `_ZLIB_DECOMPRESS_TYPE` allowlisted without traversing `zdict` -> deterministic worker-thread `Tcl_AsyncDelete` abort (`rc=-5`).
  - Carbon caught `CARBON-R31-1` (Major): `_is_live_unrelated_tk` skips undestroyed/abandoned Tk objects in opaque `PyCapsule` -> `SIGTRAP` (`rc=-5`) / `Variable.__del__` worker deadlock.
  - Opus caught `OPUS-R31-1` (Major: `zlib.Decompress->zdict` + buffered `np.nditer`), `OPUS-R31-2` (Major: raw `ctypes` pointer read `_read_ptr_at`/`_read_pyobj_at` causes UAF segfault `exit 139` under `sys.setprofile` and `exit 138` bus error / heap corruption under concurrent thread mutation!), AND `OPUS-R31-3` (Major: architectural root cause — replace ~1,288 lines of heap forensics + `_tkinter.create` monkeypatch with a ~30-line O(1) `sys.last_*` identity-snapshot contract!).

## 7. Case Study B: Cross-Family Orthogonality Highlights (Concrete Verified Catches)
- **`tk1/sim-kinebench-ios` R20 (`a48b3d0`, 9/9/8):** All 3 models caught 100% disjoint real bugs on the same commit! Opus caught a pre-existing LAN DoS crash (`OPUS-R20-1`: ~2.9 KB 470-deep nested JSON object overflows iOS/macOS 512 KB GCD worker stack, `SIGBUS exit 138`, in `ios/TK1Face/RobotLink.swift:49`), Neon caught a binary-DAG memoization bypass (`NEON-R20-1`: 41-list ~3 KB DAG bypasses `_MAX_ARRAY_DIMS=64` and hangs `np.asarray`), and Carbon caught `np.ma.MaskedArray` mask stripping + 2-pass `dtype=object` TOCTOU + `model.pt` complex-NaN coercion + self-aliased/stride-0 `RunningNorm` buffer corruption (`CARBON-R20-1`, `CARBON-R20-2`).
- **`tk1/power-bom-docs` R21 (`eaddb6e`, 8/10/9):** Carbon passed 10/10 after 3,100 chaos seeds (1.178M ticks) and 20/20 mutant kills; Neon caught a `< 1.0 s` rapid-handoff blind write erasing `80 A` brownout evidence (`NEON-R21-1`) plus 3 surviving OOR mutants (`NEON-R21-2`); Opus caught premature read-back expiry before bus drain on 1 s loop stalls (`OPUS-R21-1`) and misattributed intermittent OOR hover diagnostics (`OPUS-R21-2`).
- **`hand1/cad-guide` R13 (`f5c417b`, 9/10/8):** Carbon passed 10/10; Opus caught 524 STL triangles protruding up to `+0.610 mm` outside `cad/_collision_hulls.py` polytopes because the test only checked vertices instead of triangle interiors (`OPUS-R13-1`), resolved in R14 via Sutherland-Hodgman slab clipping + exact half-space polygon subtraction across 297,018 faces (`worst signed distance -0.0294 mm`); Neon caught Stage 7 Parts Sorting (`p15`) missing fork-terminal integer sums and missing `'driver'` tool parity (`NEON-R13-1..2`).
- **`glove1/cad-docs` R11 (`3239eae`, 9/7/8):** Carbon caught a major 3D pinch-clearance regression (`0.56-1.99 mm`) on flexed + inward-abducted outer fingers masked by a search blind spot in `test_clash.py` (`CARBON-R11-1`).
- **`robotics-builds/full` R10-R11 (`3008cc4`, `569a0af`, 8/7/6 -> 7/8/7):** Cross-family review uncovered both internal verification gaps (decimal-comma PSU ratings, barrel-jack filter dropping real 5V 5A supplies, ReDoS risk, `Fraction` boundary precision) AND a real-world upstream documentation error in LeRobot SO-101 (`so101.mdx` J1/J2 leader gearing table mismatch).

## 8. Two-Lane Concurrency & macOS Host Scaling Measurements
- **Host hardware:** Apple Silicon macOS (arm64), single-host multi-agent orchestrator running concurrent LLM-bound agents and compute-bound verification workers (MuJoCo, OpenCASCADE/CadQuery, PyTorch, C++17 clang ASan/UBSan, Chrome headless PDF layout checks).
- **Two-lane separation:** $W_{\text{total}} = W_{\text{compute}} + W_{\text{LLM}}$, capping heavy local-compute workers at $W_{\text{compute}} \le 4\text{--}6$ while scaling LLM-bound readers/reviewers cleanly inside the macOS process envelope (`agy_procs <= 80`, observed steady-state 14–48 processes during 15–22 active concurrent workers).
- **BLAS thread oversubscription prevention:** Exporting `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1` eliminated $N_{\text{workers}} \times N_{\text{cores}}$ thread explosion across concurrent NumPy/SciPy/MuJoCo/OpenCASCADE test suites (without pinning, host load averages spiked >100 and single suites suffered 3-5x wall-time inflation; with pinning and isolated `/tmp` clones, 18+ concurrent workers sustained continuous zero-crash progress).
- **Worktree isolation invariant:** Every council seat executes strictly inside an ephemeral `/tmp` read-only clone (`git archive` / `git clone --local` + `PYTHONDONTWRITEBYTECODE=1`) while the fixer worktree remains untouched and verified clean (`git status --porcelain == ''`) at start and end — completely eliminating cross-seat `.pyc`/cache/mutex races.
- **Blindness & neutrality hygiene:** Enforcing `prior_report_paths=[]` (stripping all `/council-*.md` paths), prohibiting reading sibling reports, and purging score-anchoring labels (`10/10 candidate`, `LOCK`) from fixer prompts, titles, and commit messages prevented reviewer sycophancy and score inflation.
