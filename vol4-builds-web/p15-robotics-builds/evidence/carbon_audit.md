# Carbon Backend Forensic Audit — Paper 15 (`p15-robotics-builds`)

**Target Paper:** Paper 15 (`vol4-builds-web/p15-robotics-builds`) — *Pre-Purchase Verification, Failure-Taxonomy Audits, and Cross-Platform Kinematic Tooling for Six Open-Source 3D-Printable Robotics Platforms*
**Auditor Role:** Gemini 4 Carbon (High) — Lead Backend Forensic Researcher & Citation/Evidence Verifier
**Audited Inputs:**
- `paper3-robotics-builds/evidence/builds_dossier.md` (325 lines, anchored at `569a0af`)
- `paper3-robotics-builds/evidence/errata_dossier.md` (290 lines, anchored at `569a0af`)
- `paper3-robotics-builds/literature/lit_printable.bib` (16 entries) & `lit_printable.json` (630 lines)
- `paper3-robotics-builds/literature/lit_cps.bib` (14 entries) & `lit_cps.json` (445 lines)
**Primary Ground-Truth Repositories & Audit Reports Cross-Checked:**
- `robotics-builds` live `HEAD`: **`177f5321466af2eb2b7b1b5f2974819cef8ecad9`** (`177f532`, parent `569a0af15d2a2637755ed87dfbe3b8c19dddfec8`)
- Blind R12 Full-Codebase Council Audits at `177f532`: `council-r12-robotics-builds-full-neon.md` (`7/10`, `NEEDS_WORK`) and `council-r12-robotics-builds-full-carbon.md` (`7/10`, `NEEDS_WORK`; note `council-r12-robotics-builds-full-opus.md` is an unfinished `_(in progress)_` stub and must not be cited as a completed pass)

---

## 1. Claim-by-Claim Grounding & Discrepancy Table

Every quantitative claim, commit hash, line number, check count, and architectural assertion in `builds_dossier.md` and `errata_dossier.md` was cross-verified directly against `robotics-builds` at `569a0af` and live `HEAD` `177f532`.

| # | Dossier Source & Location | Neon Dossier Claim | Verified Primary-Source Ground Truth | Severity & Required Manuscript Correction |
|---|---|---|---|---|
| **D1** | `builds_dossier.md:3, 14, 18, 77` & `errata_dossier.md:3, 219, 270` | Anchored to commit `569a0af15d2a2637755ed87dfbe3b8c19dddfec8` (`949` pytest cases across 7 suites; "Paper 3"). | Live `robotics-builds` `main` / `origin/main` is **`177f5321466af2eb2b7b1b5f2974819cef8ecad9`** (`177f532`), with **`989` pytest cases** (`+40` cases across `+7` new `def test_*` functions; `351` `def test_*` total). Series numbering has migrated from legacy `paper3-robotics-builds` to **Paper 15 (`vol4-builds-web/p15-robotics-builds`)**. | **CRITICAL (Stale Snapshot):** Anchor all Paper 15 tables, LOC totals, test counts, and commit provenance to **`177f532`** (`989` tests) and series ID **Paper 15**. |
| **D2** | `builds_dossier.md:79, 138` | Claims `builds/so-101/tools/verify_servos.py` implements **`36` `ValidationIssue` codes**. | **Undercounted by 2 at `569a0af` and by 3 at `177f532`!** AST inspection of `verify_servos.py` shows Neon counted only `_add_issue(...)` calls (`36` at `569a0af`, `37` at `177f532` after adding `FIELD_TOO_LONG` at `L2247`) and missed **2 direct `ValidationIssue(...)` constructor calls**: `INVALID_MANIFEST` (`L1749`) and `INVALID_BOM_HEADER` (`L2215`). True unique code count: **`38` at `569a0af` -> `39` at `177f532`**. | **MAJOR (Arithmetic / AST Undercount):** State **`39` unique `ValidationIssue` diagnostic codes** at `177f532` (`37` via `_add_issue` + `2` direct top-level structural `ValidationIssue` constructors). Full enumeration in §2.3 below. |
| **D3** | `builds_dossier.md:16` | *"6 build Python tools + `__init__.py`: `12,862` LOC (`12,827` across the 6 main build tool modules)"* | Even at `569a0af`, `12,862 - 12,827 = 35` silently included **only** `builds/rocky-desk/host/__init__.py` (`35` LOC) while omitting `builds/so-101/tools/__init__.py` (`30` LOC) and the remaining package `__init__.py` files under `builds/` (`14` LOC). At live `177f532`, the 6 main build tool modules sum to **`13,337` LOC** (`2,839 + 2,124 + 1,580 + 1,369 + 1,494 + 3,931`), or **`13,416` LOC** including all `__init__.py` files under `builds/` (`79` LOC total). | **MINOR (LOC Accounting Boundary):** Quote **`13,337` LOC across the 6 primary Python build tools** at `177f532` (plus `723` LOC C++17 `rocky_eyes.h` and `320` LOC `setup_lerobot_mac.sh`, or `13,416` Python LOC under `builds/` when `__init__.py` modules are included). |
| **D4** | `builds_dossier.md:20` vs Table 3 (`:79-85`) | Line 20 states *"7 pytest test suites (`tests/test_repo_integrity.py` + `builds/*/tests/test_*.py`): `12,148` LOC"*, whereas Table 3's 7 test file rows sum to **`12,144` LOC**. | `12,148` silently added 4× 1-line `builds/*/tests/__init__.py` files to the 7 `test_*.py` files (`12,144` LOC at `569a0af`). At live `177f532`, the **7 `test_*.py` files sum to `12,728` LOC** (`3,390 + 1,150 + 1,257 + 1,099 + 1,476 + 2,152 + 2,204`), or `12,732` LOC if the 4 1-line `tests/__init__.py` files are counted. | **MINOR (Table vs Prose Sum Mismatch):** Quote **`12,728` LOC across the 7 `test_*.py` suites** so prose and per-platform table rows sum identically. |
| **D5** | `builds_dossier.md:34` | *"Embedded data payloads: `#bom-data` (`33,149` bytes JSON) + `#portfolio-data` (`3,669` bytes JSON) + inline vanilla JS (`28,575` bytes); zero external CDN/script/font requests."* | In `177f532`, `builds/rocky-desk/bom.csv:11` (`ROCKY-10`) was expanded with the `5.1 kOhm Rd` `CC1`/`CC2` pull-down specification and synced into `docs/dashboard.html:474`. At `177f532`, `#bom-data` inner text is **`33,362` bytes** (`33,361` bytes stripped of trailing newline), `#portfolio-data` is `3,669` bytes (`3,668` stripped), and inline `<script>` is `28,575` bytes (`28,574` stripped); `docs/dashboard.html` remains `1,083` lines with zero external network requests. | **MINOR (Stale Byte Size):** Update `#bom-data` payload size in `docs/dashboard.html` from `33,149 B` to **`33,362 B`** at `177f532`. |
| **D6** | `builds_dossier.md:202-204` | States `hexapod_sim.py` `preflight` implements **`21` electrical/mechanical check types**, then immediately reports **`10 FAIL, 5 WARN, 5 PASS` (`= 20` findings)** on `naive_design` and **`0 FAIL, 2 WARN, 31 PASS` (`= 33` findings)** on `recommended_design`. | Both counts are verified exact (`builds/hexapods/tools/hexapod_sim.py:3098-3365`), **but** without explanation a diligent reviewer will flag `20 != 21 != 33` as a counting contradiction. Why they differ: **11 of the 21 check families instantiate once per power rail** (`1` shared rail in `naive_design` vs `2` servo rails + `1` logic rail in `recommended_design`), `gpio.pin` instantiates **per GPIO load**, and `logic.rail`, `rail.input_voltage`, and `logic.isolation` emit **conditionally** based on topology. | **MODERATE (Missing Multiplicity Explanation):** Keep all three numbers (`21` check families, `20` findings on `naive_design`, `33` findings on `recommended_design`), and add one explicit clause explaining per-rail (`11` checks × $N_{\text{rails}}$), per-pin (`gpio.pin`), and topology-conditional instantiation. |
| **D7** | `builds_dossier.md:116-127, 290-302, 307-318` & `errata_dossier.md:221-265` | Lists R11 findings (`OPUS-R11-1..17`, `CARBON-1..4`, `NEON-R11-1..8`) as **open / unpatched** defects in `verify_servos.py`, `rocky_eyes.h`, `rocky_brain.py`, `hexapod_sim.py`, `so101_hand_bridge.py`, `omni_kinematics.py`, and `ROCKY-10`. | **Every listed R11 item was patched and regression-tested in commit `177f532`!** However, the subsequent blind R12 council at `177f532` (`council-r12-robotics-builds-full-{neon,carbon}.md`, both `7/10 NEEDS_WORK`) uncovered **new subtle residual defects** introduced or exposed by the R11 patch (e.g., `rocky_brain.py` `.75°` -> `75.0°` 100× angle inflation, `hexapod_sim.py` `Gait` float-retention `-inf` phantom flight, `verify_servos.py` range/parenthetical PSU suffix bypasses, and `test_so101.py:3383` disk-I/O 50 ms timing flake on Python 3.14). | **CRITICAL (Status Inversion):** Reclassify R11 items (`H1`–`H8`) from "open defects" to **verified R11 -> R12 (`177f532`) closed remediations**, and document the **R12 residual edge cases** (§3 below) honestly without claiming `10/10` perfection at `177f532`. |
| **D8** | `builds_dossier.md:18, 226` | States `pytest` passes across Python `3.11`, `3.12`, `3.13`, `3.14` in CI matrix (`.github/workflows/ci.yml:22`). | `.github/workflows/ci.yml:22` indeed defines `python-version: ["3.11", "3.12", "3.13", "3.14"]`. On local macOS verification at `177f532`, Python `3.11` and `3.12` passed `989/989` cleanly, Python `3.13` is not installed locally, and Python `3.14.7` passed `989/989` in Carbon's run and isolated reruns but hit a 1-test wall-clock flake (`72.34 ms > 50.0 ms` in `test_so101.py:3383` due to disk I/O inside `perf_counter()`) in Neon's loaded full-suite run (`988/989`). | **MINOR (Precision):** Distinguish the 4-version CI matrix (`3.11–3.14`) from local verification (`989/989` on Py `3.11`/`3.12`, plus the disk-I/O timing-assertion caveat in `test_so101.py:3383` under Py `3.14` load). |
| **D9** | `builds_dossier.md:320-325` | Quotes `study/TOTAL_KINEMATICS_PORTFOLIO.md` snapshot figures (`TK1` `$9,535` / `$13,076`, `13.28 Nm` hip_roll, `6` KineBench tasks; `hand1` `$529.48`, `54` STLs; `glove1` `$668.78`, `188–476 MPa`; `dog1` `7.53 kg`, `$2,370.53`). | Those exact strings ARE committed in `robotics-builds` (`README.md:62-69`, `study/TOTAL_KINEMATICS_PORTFOLIO.md:64-67`, `docs/dashboard.html:383-386`) at `177f532`. However, the live upstream custom-robot repositories audited in Volumes 1–3 have since advanced (`TK1`: `$9,816` / `$13,497`, `12.48 Nm` hip_roll, `7` KineBench tasks; `hand1`: `$541.48`, `55` STLs; `glove1`: `$676.77`, `188–479 MPa`; `dog1`: `8.94 kg`, `$2,506.45`). | **MODERATE (Cross-Series Consistency):** Explicitly label all custom-portfolio figures in Paper 15 as the **frozen unvalidated external study-ledger snapshot at `robotics-builds` `177f532`**, and cross-reference Volumes 1–3 / Paper 16 for the post-audit upstream robot figures so series readers never mistake snapshot drift for an internal contradiction. |
| **D10** | `lit_printable.json:8, 91, 125, ...` & `lit_cps.json:8, 41, 43, 157, 294` | Sidecar JSON metadata files mention **`mini-arm`** (omitting **`stringman`**), claim upstream **`so101.mdx` contained the J1/J2 error**, and claim **"bit-exact C++/Python parity (`ROCKY_REQUIRE_CPP=1`) across Python 3.11, 3.12, and 3.14"**. | **Poisoned pre-errata prose in `.json` sidecars!** (1) There is **no `mini-arm`** in `robotics-builds` — the 6 platforms are `so-101`, `stringman`, `amazinghand`, `xlerobot`, `rocky-desk`, `hexapods`. (2) Upstream `huggingface/lerobot` `docs/source/so101.mdx:35-44` was **correct** (`errata_dossier.md:21-29`); secondary community summaries and initial repo commit `2c78dc5` inverted J1/J2. (3) `ROCKY_REQUIRE_CPP=1` (`builds/rocky-desk/tests/test_rocky.py:850-989`) runs a standalone 279-line C++17 harness (`CPP_HARNESS` at `L569-848`) against `rocky_eyes.h` (ESP32 servo ODE + procedural OLED geometry) and verifies **semantic contract parity** (`Expression` enum names, clamp limits, finite outputs) with `rocky_brain.py` (host NLP router + JSON frames + token cost), **not** bit-exact FFI differential execution per input. | **CRITICAL (Do-Not-Copy Guardrail for Neon):** **IGNORE the prose fields inside `lit_printable.json` and `lit_cps.json` when drafting LaTeX!** Rely exclusively on `.bib` bibliographic fields + `builds_dossier.md` + `errata_dossier.md` + this `carbon_audit.md`. |

### Verified BOM & Platform Rollup (Unchanged Financially at `177f532`, Verified Exact)
All 7 BOM CSVs (`122` total rows across 6 platform BOMs + `shared/bench-equipment/bom.csv`) remain **penny-exact** at `177f532` (only `ROCKY-10`'s `item` text and `trap_warning` changed in `builds/rocky-desk/bom.csv:11`, keeping `unit_cost_usd = $1.20`):
- **Standalone sum across 6 platforms:** **`$1,511.88`** (`so-101` `$280.10` [15 rows] + `stringman` `$130.90` [22 rows] + `amazinghand` `$220.40` [15 rows] + `xlerobot` `$644.68` [23 rows] + `rocky-desk` `$49.90` [13 rows] + `hexapods` `$185.90` [19 rows]).
- **Bench equipment (`shared/bench-equipment/bom.csv`):** **`$270.40`** (15 rows).
- **Naive sum (`standalone + bench`):** **`$1,782.28`**.
- **Shared-hardware deduplicated full-fleet total:** **`$1,458.48`** (**`$323.80` savings**, saving `$270.40` via `XLE-01` reusing the standalone `SO-101` follower/leader pair + `$53.40` via `HEX-19` reusing `XLEROBOT`'s Raspberry Pi 4B 4 GB `XLE-08` and SanDisk Extreme 64 GB A2 microSD `XLE-09`).

---

## 2. Fresh-Commit Delta Sync (`569a0af` -> `177f532`)

### 2.1 Commit Provenance & Diffstat
- **Previous Dossier Snapshot:** `569a0af15d2a2637755ed87dfbe3b8c19dddfec8` (*"fix(r10): lock 8 council findings across BOM, servo, Rocky, Stringman, Hexapod, and AmazingHand"*)
- **Live `HEAD` (`main` / `origin/main`):** **`177f5321466af2eb2b7b1b5f2974819cef8ecad9`** (`177f532`, Tue Dec 8 19:01:41 2026 -0500)
- **Commit Title:** `fix(builds): lock all R11 council root causes across all 6 build tools, Rocky firmware, and BOM`
- **Diffstat (`git diff --stat 569a0af..177f532`):** **`16 files changed, 1,662 insertions(+), 565 deletions(-)`**; tracked file count unchanged at **`65` files** (`0` STL/STEP/GLB/PNG binaries).

### 2.2 Exact Per-Platform LOC & Pytest Case Sync Table (`569a0af` vs `177f532`)

| Platform / Suite | Primary Tool / Source File(s) | Tool LOC (`569a0af` -> `177f532`) | Test Suite File | Test LOC (`569a0af` -> `177f532`) | `def test_*` (`569a0af` -> `177f532`) | Collected Pytest Cases (`569a0af` -> `177f532`) |
|---|---|---:|---|---:|---:|---:|
| **`so-101`** | `builds/so-101/tools/verify_servos.py` (+ `setup_lerobot_mac.sh` `320` LOC) | `2,665` -> **`2,839`** | `builds/so-101/tests/test_so101.py` | `3,195` -> **`3,390`** | `58` -> **`59`** | `233` -> **`234`** (`+1`) |
| **`stringman`** | `builds/stringman/tools/room_calculator.py` | `2,117` -> **`2,124`** | `builds/stringman/tests/test_stringman.py` | `1,150` -> **`1,150`** | `49` -> **`49`** | `58` -> **`58`** (`0`) |
| **`amazinghand`** | `builds/amazinghand/tools/so101_hand_bridge.py` | `1,521` -> **`1,580`** | `builds/amazinghand/tests/test_amazinghand.py` | `1,186` -> **`1,257`** | `24` -> **`25`** | `27` -> **`28`** (`+1`) |
| **`xlerobot`** | `builds/xlerobot/tools/omni_kinematics.py` | `1,344` -> **`1,369`** | `builds/xlerobot/tests/test_xlerobot.py` | `1,074` -> **`1,099`** | `26` -> **`27`** | `86` -> **`87`** (`+1`) |
| **`rocky-desk`** | `builds/rocky-desk/host/rocky_brain.py` (`1,494` LOC) + `firmware/rocky_eyes.h` (`720` -> **`723`** LOC) | `1,382` -> **`1,494`** Py (`+723` C++) | `builds/rocky-desk/tests/test_rocky.py` | `1,355` -> **`1,476`** | `27` -> **`29`** | `217` -> **`252`** (`+35`) |
| **`hexapods`** | `builds/hexapods/tools/hexapod_sim.py` | `3,798` -> **`3,931`** | `builds/hexapods/tests/test_hexapods.py` | `2,079` -> **`2,152`** | `92` -> **`93`** | `174` -> **`175`** (`+1`) |
| **Repo Governance** | `tools/{validate_repo,bom_schema,generate_dashboard,render_bom_tables}.py` (`3,161` LOC; `3,166` w/ `__init__.py`) + `docs/dashboard.html` (`1,083` LOC) | `3,166` -> **`3,166`** | `tests/test_repo_integrity.py` | `2,105` -> **`2,204`** | `68` -> **`69`** | `154` -> **`155`** (`+1`) |
| **TOTAL (All 7 Suites)** | **6 Python build tools = `13,337` LOC** (`13,416` w/ `builds/**/__init__.py`) + `3,166` `tools/` + `723` C++ + `320` sh | `12,827` -> **`13,337`** (6 main Py tools) | **7 `test_*.py` suites** (`78` `@pytest.mark.parametrize` decorators across `74` functions) | `12,144` -> **`12,728`** (`12,732` w/ `__init__.py`) | `344` -> **`351`** (`+7`) | **`949` -> `989` (`+40`)** |

### 2.3 Complete Verified List of All `39` `ValidationIssue` Codes in `verify_servos.py` (`177f532`)
1. **Top-level structural constructors (`2`, missed by Neon's `_add_issue` grep):** `INVALID_MANIFEST` (`L1749`), `INVALID_BOM_HEADER` (`L2215`).
2. **Newly added in `177f532` (`1`):** `FIELD_TOO_LONG` (`L2247`, triggered when any BOM cell exceeds `_MAX_BOM_FIELD_CHARS = 512` at `L669`).
3. **Manifest & BOM semantic/electrical validators (`36`):** `COUNTS_SERVOS_MISMATCH` (`L1803`), `DEPRECATED_SO100` (`L1413`), `DUPLICATE_JOINT_SLOT` (`L1558`), `DUPLICATE_SERVO_ID` (`L1580`), `FORBIDDEN_12V_C047` (`L1294, 1656, 2448`), `FORBIDDEN_VARIANT` (`L1330, 2457`), `GEAR_RATIO_MISMATCH` (`L1379, 2347`), `INSUFFICIENT_PSU_CURRENT` (`L2424`), `INVALID_ARM_OR_JOINT` (`L1525`), `INVALID_BOM_ROW` (`L2230`), `INVALID_COUNT` (`L1705, 2262, 2271, 2281`), `INVALID_COUNTS_MAP` (`L1791`), `INVALID_ENTRY` (`L1513`), `INVALID_REVISION` (`L1402`), `INVALID_SERVOS_LIST` (`L1779`), `INVALID_SERVO_ID` (`L1570`), `JOINT_NAME_MISMATCH` (`L1546`), `MISCATEGORIZED_ROW` (`L2293, 2305, 2362`), `MISSING_CAMERA` (`L1489`), `MISSING_DRIVER_BOARD` (`L1427`), `MISSING_JOINT_SLOT` (`L1676`), `MISSING_POWER_SUPPLY` (`L1444`), `MISSING_PSU_CURRENT` (`L2415`), `MISSING_PSU_VOLTAGE` (`L1457, 2394`), `MISSING_SERVOS` (`L1767`), `MISSING_SERVO_VOLTAGE` (`L1636, 2322`), `SERVO_ID_JOINT_MISMATCH` (`L1594`), `SKU_VARIANT_CONFLICT` (`L1304`), `UNKNOWN_VARIANT` (`L1353`), `UNSPECIFIED_VARIANT_TRAP` (`L1317, 1340`), `WRONG_GEAR_RATIO` (`L1623`), `WRONG_JOINT_VARIANT` (`L1608`), `WRONG_PSU_VOLTAGE` (`L1477, 2379, 2403, 2477`), `WRONG_SERVO_VOLTAGE` (`L2333`), `WRONG_VARIANT_COUNT` (`L1724`), `WRONG_VOLTAGE` (`L1365, 1666`).

### 2.4 Exact New Guards Landed in `177f532` (Closing R11 `H1`–`H8`)
1. **ESP32 Servo ODE Stall-Step Clamp (`builds/rocky-desk/firmware/rocky_eyes.h:28, 182`):** Added `static constexpr float kMaxUpdateDtSec = 0.05f;` and `dt_sec = clampf(dt_sec, 0.0f, kMaxUpdateDtSec);` inside `RockyController::update()`, bounding post-Wi-Fi/TLS-stall integration steps to `<= 50 ms` (`<= 9.0 deg` pan step at `180 deg/s`) instead of an unthrottled `0.8 s -> 90 deg` violent mechanical slam.
2. **USB-C `5.1 kOhm Rd` CC1/CC2 Pull-Down Enforcement (`builds/rocky-desk/bom.csv:11`, `builds/rocky-desk/ROCKY-BUILD.md:64, 91`, `docs/dashboard.html:474`, `tests/test_repo_integrity.py:2192-2197`):** Upgraded `ROCKY-10` from a bare VBUS/GND 2-pin breakout to a `USB-C Female Breakout Board (5V VBUS Power-Only with dual 5.1 kOhm Rd pull-down resistors on CC1/CC2)` so true USB-C PD / C-to-C adapters do not leave `VBUS` cold at `0 V`.
3. **Exact Rational Geometry & Zero-ULP Clamping Across Kinematic Engines:**
   - `builds/hexapods/tools/hexapod_sim.py:1073-1215`: `convex_hull` and `stability_margin` shift differences `(ex*dcy - ey*dcx)` before cross-multiplying and fall back to exact `fractions.Fraction` (`_exact_fraction_signed_dist`) whenever floating-point cancellation or `1e300` overflow occurs, returning exact `0.0` for CoMs on hull edges and finite margins at `1e300` coordinates; `Gait.__post_init__` (`:931-961`) validates duty factors and phase offsets on direct Python construction.
   - `builds/amazinghand/tools/so101_hand_bridge.py:280-452`: Replaced tolerant float Sutherland–Hodgman clipping (`1e-9` boundary drift) with exact zero-tolerance rational clipping (`_clip_polygon_axis_exact`, `_feasible_uv_polygon_exact`) and exact rational segment projection (`_project_pose_exact`) in `fractions.Fraction`, guaranteeing zero limit violations under `round(u, 15)` / IEEE-754 representation boundaries.
   - `builds/xlerobot/tools/omni_kinematics.py:546-551`: Added post-multiply `math.copysign(min(abs(raw[i] * scale), max_w), raw[i])` inside `body_twist_to_wheel_speeds`, eliminating the `1-ULP` (`10.000000000000002 > 10.0`) saturation overshoot caused by IEEE-754 `max_w / peak * peak`.
4. **AST-Identical `_safe_repr` & Mock-Numeric Rejection Across All 6 Build Tools (`tests/test_repo_integrity.py:2110-2191`):** Unified `_safe_repr` AST across all 6 build tools (`int.bit_length() > 1024 -> <int (~N digits)>`, bounded recursion/container slicing) and enforced `type(v) is int` / `type(v) is float` / finite guards rejecting `unittest.mock.MagicMock(spec=float)` and custom numeric subclasses without traceback leaks.
5. **Linear-Time Regex Hardening (`verify_servos.py:669-705, 2247`, `rocky_brain.py:570-620`):** Added `_MAX_BOM_FIELD_CHARS = 512` (`FIELD_TOO_LONG`), O($N$) whitespace normalization `_collapse_ws` before regex scanning, `_is_oversized_transcript` (`4,096` chars / `512` tokens) in `rocky_brain.py`, USB-C PD decoy IC filters (`CH224K`, `HUSB238`, `STUSB4500`, `IP2721`, `FUSB302`, `AP33772`, `CYPD3177`, `PD-20V`), voltage-paired barrel-jack preservation (`_VOLT_END_RE`), and `part_number` servo token scanning (`_pn_has_servo_token`), cutting 50 KB adversarial inputs from `4.9 s–9.2 s` quadratic stalls to `< 40 ms`.

---

## 3. Adversarial Counterexamples & Edge Cases Worth Highlighting

To make Paper 15 an unforgettable systems/verification paper for Reviewer-1 and Reviewer-2, Neon should present **both** the mathematical beauty of the exact-rational / physical invariants **and** the **four non-obvious residual failure modes** discovered by the blind R12 multi-agent council at `177f532` (explaining *why* ad-hoc string/float patches fail when invariants are not enforced end-to-end):

1. **Pre-Normalization Punctuation Stripping -> 100× Servo Angle Inflation (`rocky_brain.py:470, 589, 930, 958, 987` — R12 Major):**
   - *Mechanism:* Commit `177f532` unified leading-dot decimals (`".5 degrees"` -> `"0.5 deg"`) inside `_normalize_text()` (`L589`). However, `parse_intent()` splits raw clauses *before* normalization and calls `.strip(_lead_strip)` where `_lead_strip = " ,;:.-!?\t\r\n\"'()[]{}"` (`L930`) contains both `.` and `-`!
   - *Counterexample:* On `parse_intent(".75° left")` or `"look left — wait, .75° right"`, `.strip(_lead_strip)` strips the decimal point to `"75° left"` (`pan_deg = -75.0`, clamped to **`-60.0°` mechanical stop** — an **80× physical over-travel / 100× pre-clamp inflation**), **even while `intent.normalized_text` records `'0.75 deg left'`!** Worse, on `"-15° left"`, stripping `-` silently flips the sign, and on `"look-left .75°"`, `_NUM_DEG_TOKEN` (`L470`: `\d+(?:\.\d+)?`) lacks `(?:\d+\.\d+|\.\d+|\d+)`, misrouting the clause to `UNKNOWN` (neutral `0.0°`).
   - *Lesson for Paper 15:* Normalization must commute with clause segmentation; stripping ASCII punctuation on raw unnormalized text breaks lexical numeric tokens (`.\d+`, `-\d+`).

2. **Validated-Then-Discarded Exact `Fraction` Coercion -> `-inf` Phantom Hexapod Flight (`hexapod_sim.py:931-961, 1665-1695` — R12 Major):**
   - *Mechanism:* `Gait.__post_init__` (`L931-961`) explicitly accepts IEEE-754 `float` inputs via `beta = _require_gait_fraction(self.duty_factor, ...)` and validates `Fraction(0) < beta < Fraction(1)` — **but never writes the coerced `Fraction`s back to `self.duty_factor` or freezes `self.phase_offsets`!** Downstream `foot_in_stance(phase, beta)` (`L913`) computes `stance_end = (offset + beta) % 1`, whereas `gait_phase_events` (`L1623`) computes `lift_event = (offset + Fraction(beta)) % 1` in exact `Fraction`.
   - *Counterexample:* Constructing a symmetric tripod `Gait(name="tripod_07", duty_factor=0.3, phase_offsets={0: 0.7, 1: 0.0, 2: 0.7, 3: 0.0, 4: 0.7, 5: 0.0})` causes `0.7 + 0.3 = 1.0 -> % 1 = 0.0`, while `Fraction(0.7) + Fraction(0.3) = 5404319552844595/4503599627370496 % 1 > 0` (`~2.22e-16` split)! Inside that `2.22e-16` sub-interval, **all 6 legs simultaneously evaluate `foot_in_stance == False` (`0` stance feet)**, collapsing `min_margin_mm` from **`+67.848 mm` (`PASS`)** to **`-inf` (`FAIL`, phantom mid-air flight)**! Similarly, `duty_factor = 2.0 / 3.0` (`Fraction(6004799503160661, 9007199254740992) < 2/3`) drops 3-foot stance to 2-foot collinear edges at `phase = 1/3` and `2/3`, collapsing `min_margin_mm` from `+79.541 mm` (`PASS`) to **`-1.524 mm` (`FAIL`)**.
   - *Lesson for Paper 15:* Parse, don't just validate! Mixed IEEE-754 float / `Fraction` event-horizon schedulers suffer catastrophic topological state splits unless `object.__setattr__` canonicalizes inputs to `Fraction(str(val))` (and `MappingProxyType`) at construction time.

3. **Regex Context-Stripping Asymmetry in Electrical BOM Auditing (`verify_servos.py:213-257, 659-665, 1969` — R12 Major):**
   - *Mechanism:* `_NON_OUTPUT_AMP_SUFFIX_RE` (`L213`) strips non-deliverable current ratings (`peak`, `OCP`, `fuse`, `input`, connector limits) using scalar `_AMP_SPEC` rather than `_AMP_RANGE_SPEC`, while `_CONNECTOR_LIMIT_RE` (`L231`) requires bare `5A barrel jack` without parentheses.
   - *Counterexamples:*
     - *False Negative (Safety Bypass):* `"5V Power Supply (6A-8A peak)"` or `"5V Adapter, 5A (DC barrel jack)"` passes `validate_bom_csv` (`ok=True`, `errors=[]`) despite having **zero continuous PSU output current rating**! Likewise, `"WS-25514 Serial Bus Driver Board for STS3215, SCS0009-C013"` bypasses `_is_driver_board_row` (`L1969`, which checks only `"C047" in upper`) and `_SERVO_COMPAT_CLAUSE_RE` (`L662`, which swallows across commas).
     - *False Positive (Over-Rejection):* Legitimate `"5V @ 5A DC Barrel Jack"` (`WS-99999`), `"5V Barrel Jack 5A Power Supply"`, and `"5V 5A Power Supply (1A-2A AC input)"` are falsely rejected with `MISSING_PSU_CURRENT` because `_CONNECTOR_LIMIT_RE` / `_NON_OUTPUT_AMP_PREFIX_RE` strips the valid `5A` continuous rating!
   - *Lesson for Paper 15:* String-level BOM linting has fundamental context-free boundary limits compared to structured electrical schema columns (`v_out_v`, `i_cont_a`, `connector_type`, `cc_pulldown_kohm`), motivating why deterministic schema evolution beats ever-growing regex exclusions.

4. **Box-Pre-Clamping vs. Euclidean Metric Projection on Coupled Tendon/Linkage Polytopes (`so101_hand_bridge.py:454-468, 789-814` — R12 Minor):**
   - *Mechanism:* On AmazingHand's 8-DoF differential pair (`m1 = flex + abd`, `m2 = flex - abd`, $|m_1|, |m_2| \le 90^\circ$, `flex` $\in [-25^\circ, 95^\circ]$, `abd` $\in [-35^\circ, 35^\circ]$), `finger_to_servos(flex, abd, clamp=True)` (`L789`) **clamps `(flex, abd)` to the axis-aligned joint rectangle first** (`[-25, 95] x [-35, 35]`) and *then* projects onto the diamond $|u| \le 90, |v| \le 90$ via `_project_pose_exact`.
   - *Counterexample:* Input `(flex=120.0, abd=40.0)` box-clamps to `(95.0, 35.0)` and then projects onto `u + v = 90` at **`(82.5, 22.5)`** (Euclidean distance **`41.38°`** from `(120, 40)`), whereas direct projection onto the intersection polytope yields **`(92.5, 12.5)`** (distance **`38.89°`**, strictly feasible in both joint and motor space!). (Also note `_project_pose_to_polygon` at `L376-406` and `_is_point_closer` at `L454-468` are unreachable dead code left behind after `177f532` migrated to `_project_pose_exact`.)
   - *Lesson for Paper 15:*Sequential projection onto convex sets $P_A(P_B(x))$ does **not** equal Euclidean projection onto $A \cap B$ when half-spaces intersect obliquely (`45°` differential coupling).

5. **Non-Idempotent $O(N^2)$ Force-Closure Convex-Hull Degradation vs. Exact Rational Cross-Product Fallback (`room_calculator.py` & `hexapod_sim.py`):**
   - Highlight the contrast between `room_calculator.py`'s positive-tension LP / wrench-feasibility band (including sub-millimeter `< 1 mm` feasible Z-band detection when `T_min = 27.95 N` approaches `T_max = 28.0 N` per winch on Stringman) and `hexapod_sim.py`'s hybrid float-filter + exact `Fraction` fallback (`_exact_fraction_signed_dist`), connecting directly to Shewchuk's adaptive precision geometric predicates (`shewchuk1997adaptive`).

---

## 4. BibTeX / Citation-F1 Cross-Check

### 4.1 Audit of Existing Bibliographies (`lit_printable.bib` + `lit_cps.bib`)
- **Key Parity & Cross-File Deduplication:**
  - `paper3-robotics-builds/literature/lit_printable.bib`: **16 entries** == **16 entries** in `lit_printable.json` (`100%` key parity).
  - `paper3-robotics-builds/literature/lit_cps.bib`: **14 entries** == **14 entries** in `lit_cps.json` (`100%` key parity).
  - **Duplicate keys across `lit_printable.bib` and `lit_cps.bib`:** **`0` duplicates** (`30` unique BibTeX keys total).
- **Primary Metadata Verification (`search_web` verified):**
  - All 30 existing `.bib` entries correspond to real, verifiable publications/repositories with accurate authors, titles, venues, and DOIs/arXiv IDs (including `cadene2026lerobot` ICLR 2026 `arXiv:2602.22818`, `shaw2023leaphand` RSS 2023 `10.15607/RSS.2023.XIX.089`, `wu2024gello` IROS 2024 `10.1109/IROS58592.2024.10801581`, `zhao2023act` RSS 2023, `chi2024umi` RSS 2024, `lynch2017modernrobotics` Cambridge Univ. Press 2017).
- **Specific `.bib` & `.json` Corrections Required:**
  1. **`therobotstudio2024soarm100` (`lit_printable.bib:14-20`):** Currently lists `year = {2024}` with `title = {{SO-ARM100} and {SO-101}: Standard Open Arm 100 Low-Cost 3D-Printed Manipulator}`. While `SO-ARM100` launched in October 2024, the **`SO-101` hardware revision** (upgraded `7.4 V` `STS3215` Variant-C/B/A gear ratios) launched in **April 2025**. Keep key `therobotstudio2024soarm100` for parity or update `note` to explicitly state *"SO-ARM100 released Oct. 2024; SO-101 revision released Apr. 2025"*.
  2. **CRITICAL — Quarantine `lit_printable.json` & `lit_cps.json` Prose Fields:** As documented in **D10** (§1), both JSON sidecar files contain stale, factually false prose (`mini-arm` instead of `stringman`; blaming upstream `so101.mdx` for the J1/J2 swap; claiming bit-exact C++/Python FFI parity). **Never copy prose from `lit_*.json` into the Paper 15 manuscript.**

### 4.2 Missing Canonical Citations Required for Full 6-Platform Coverage (Web-Verified BibTeX)
Currently, `lit_printable.bib` and `lit_cps.bib` have **ZERO citations for Stringman / Cable-Driven Parallel Robots (CDPRs)**, **ZERO primary citations for upstream AmazingHand and XLeRobot**, and lack the foundational mathematical papers for **static stability margin (`McGhee & Frank 1968`)**, **holonomic 3-wheel omni kinematics (`Campion et al. 1996`)**, and **exact/adaptive geometric predicates (`Shewchuk 1997`)**. Every entry below has been web-verified (`ZERO` fabricated fields) and is ready to paste into Paper 15's `.bib`:

```bibtex
@book{pott2018cable,
  author    = {Pott, Andreas},
  title     = {Cable-Driven Parallel Robots: Theory and Application},
  series    = {Springer Tracts in Advanced Robotics},
  volume    = {120},
  publisher = {Springer International Publishing},
  address   = {Cham},
  year      = {2018},
  doi       = {10.1007/978-3-319-76138-1},
  isbn      = {978-3-319-76137-4}
}

@misc{neufangled2025stringman,
  author       = {{Neufangled Robotics}},
  title        = {Stringman (Arpeggio): Open-Source Room-Scale Cable-Driven Parallel Robot},
  year         = {2025},
  howpublished = {\url{https://neufangled.com/}},
  note         = {OSHWA Open Source Hardware Certification US002788 (Apache-2.0 / CERN-OHL-W)}
}

@misc{pollen2025amazinghand,
  author       = {{Pollen Robotics}},
  title        = {{AmazingHand}: An Open-Source 3D-Printable 8-{DoF} Anthropomorphic Hand},
  year         = {2025},
  howpublished = {\url{https://github.com/pollen-robotics/AmazingHand}},
  note         = {Open-source hardware and software release (Apache-2.0 / CC-BY-4.0)}
}

@misc{wang2025xlerobot,
  author       = {Wang, Gaotian},
  title        = {{XLeRobot}: A Practical Dual-Arm Mobile Home Robot for \$660},
  year         = {2025},
  howpublished = {\url{https://github.com/Vector-Wangel/XLeRobot}},
  note         = {Open-source bimanual holonomic mobile manipulator built on SO-101 and LeRobot (Apache-2.0)}
}

@article{mcghee1968stability,
  author  = {McGhee, Robert B. and Frank, Andrew A.},
  title   = {On the Stability Properties of Quadruped Creeping Gaits},
  journal = {Mathematical Biosciences},
  volume  = {3},
  pages   = {331--351},
  year    = {1968},
  doi     = {10.1016/0025-5564(68)90090-4}
}

@article{campion1996structural,
  author  = {Campion, Guy and Bastin, Georges and D'Andr{\'e}a-Novel, Brigitte},
  title   = {Structural Properties and Classification of Kinematic and Dynamic Models of Wheeled Mobile Robots},
  journal = {IEEE Transactions on Robotics and Automation},
  volume  = {12},
  number  = {1},
  pages   = {47--62},
  year    = {1996},
  doi     = {10.1109/70.481750}
}

@article{shewchuk1997adaptive,
  author  = {Shewchuk, Jonathan Richard},
  title   = {Adaptive Precision Floating-Point Arithmetic and Fast Robust Geometric Predicates},
  journal = {Discrete \& Computational Geometry},
  volume  = {18},
  number  = {3},
  pages   = {305--363},
  year    = {1997},
  doi     = {10.1007/PL00009321}
}
```

---

## 5. Hardware-Honesty & Scope Check

Paper 15's scientific credibility rests on **100% surgical Hardware Honesty**. Every statement in the manuscript must strictly obey the verified boundaries below:

1. **Zero Physical Hardware Ordered, Printed, Wired, Flashed, or Assembled:**
   - Across **all 6 open-source `robotics-builds` platforms** (`so-101`, `stringman`, `amazinghand`, `xlerobot`, `rocky-desk`, `hexapods`) **and** all **4 custom Total Kinematics platforms** referenced in `study/TOTAL_KINEMATICS_PORTFOLIO.md` (`tk1`, `hand1`, `glove1`, `dog1`), **zero physical parts have been purchased/ordered, zero filament/resin parts have been 3D-printed, zero PCBs/servos/PSUs have been wired, zero ESP32/Raspberry Pi boards have been flashed, and zero bench-top physical measurements exist.**
   - Every failure mode, voltage mismatch (`7.4 V` `STS3215-C044/C046/C047` vs `12 V` `C001/C018` vs `6 V` `SCS0009-C013` vs `5 V` `MG90S`), thermal stall window (`25 s` at `1.8 A` `SCS0009` stall), brownout margin (`18` × `MG996R` = `27–45 A` stall vs `5 A` UBEC), and kinematic workspace bound in Paper 15 is **analytical, datasheet-derived, BOM-audited, and simulation/unit-test verified pre-purchase**.
2. **Zero CAD Binaries Hosted in `robotics-builds`:**
   - Confirm explicitly (`tools/validate_repo.py` `cad` check + `tests/test_repo_integrity.py`) that `robotics-builds` contains **`0` `.stl`, `.step`, `.3mf`, `.glb`, or `.png` binary CAD assets** — all 3D printable geometry lives in the cited upstream community repositories (`TheRobotStudio/SO-ARM100`, `Neufangled`, `pollen-robotics/AmazingHand`, `Vector-Wangel/XLeRobot`, and upstream hexapod/desk-companion references) under their respective open-hardware licenses.
3. **Exact `skip` / `xfail` & Environment-Gate Inventory Across All `989` Tests (`177f532`):**
   - **`0` `@pytest.mark.xfail` markers** exist anywhere in `robotics-builds` (`tests/*.py` and `builds/*/tests/*.py`). Do **not** claim `xfail` hardware tests exist in `robotics-builds`.
   - **Exact `pytest.skip` gates (`2` conditional skips in the entire repo, both `0` skipped in CI):**
     1. `builds/rocky-desk/tests/test_rocky.py:853-854`: Skips the C++17 firmware harness test *only* if no local C++17 compiler (`clang++`/`g++`/`c++`) is installed **and** `ROCKY_REQUIRE_CPP != "1"`. In `.github/workflows/ci.yml:52`, `ROCKY_REQUIRE_CPP: "1"` is set globally, turning missing-compiler skips into hard failures (`0` skips in CI).
     2. `tests/test_repo_integrity.py:1124`: Skips full-fleet BOM pricing cross-check *only* when invoked inside a synthetic partial checkout missing `builds/<platform>` directories; on a full checkout (`177f532`), `absent` is empty (`0` skips).
   - **Serial Hardware Bus Boundary (`verify_servos.py`):** Live Feetech UART bus probing (`--port /dev/cu.usbmodem*`) is an optional CLI mode requiring `lerobot` / `scservo_sdk`; all `234` `test_so101.py` tests exercise offline manifest JSON, BOM CSV, and mock bus-register structures with **zero physical serial hardware attached**.
4. **Honest Framing of `177f532` Verification Status:**
   - State accurately that `177f532` passes **`989/989` deterministic unit and repository-integrity tests** (`0` skipped, `0` `xfail`), while openly discussing the residual R12 adversarial boundary cases (§3) as empirical proof of why multi-family formal/adversarial verification (`Neon` + `Carbon` + `Opus`) outperforms single-pass test-suite green-lighting.
