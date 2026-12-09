# Paper 08 — Carbon Backend Forensic Research & Citation Audit

**Target Paper:** `vol2-tk1-humanoid/p08-kinebench-skills-ios` — *KineBench, Embodied Skills, MCP Control, and the Swift 6-Checked `TK1Face` iOS Companion*  
**Audited Dossier:** `vol2-tk1-humanoid/p08-kinebench-skills-ios/evidence/dossier.md` (437 lines)  
**Primary Source Snapshots Verified (Read-Only Static Forensics, Lane-B Compliant):**
- `audit20261207/tk1-sim-kinebench-ios-r20` @ commit `a48b3d02` (`a48b3d02649b2ea608e3700e3c405b91ffa68a55`, clean)
- `audit20261207/tk1-sim-kinebench-ios-r21` @ commit `96587d73` (`96587d73015638c4521bfad0fd30270375505a1e`, clean — newly committed after Neon's dossier snapshot)
- `audit20261207/tk1-control-skills-r10` @ base commit `edfd7ab4` + active R9→R10 working-tree delta (`10` modified files, `+1,866 / -521` lines)
- Series Bibliographies: `_design_system/lit_deep_subsystems.bib`, `paper1-blind-council-scaling/literature/*.bib`, `paper2-total-kinematics/literature/*.bib`, `paper3-robotics-builds/literature/*.bib`

---

## Executive Verdict

Neon's `dossier.md` captures the high-level architecture of KineBench, the 14-tool MCP control plane, `skills/{robot,kinematics,phone,vision,speech}.py`, and `ios/TK1Face` accurately, including explicit Hardware Honesty boundaries and the Swift 5 + `-strict-concurrency=complete` distinction. However, line-by-line static cross-verification against the live audit worktrees and series `.bib` corpora uncovered **22 concrete discrepancies / stale citations / missing nuances** that MUST be corrected before drafting the LaTeX manuscript:

1. **Stale Snapshot SHAs, File Counts, and Shifted Line Numbers:** `tk1-sim-kinebench-ios-r21` is now cleanly committed as **`96587d73`** (`13 files changed, 1,441 insertions(+), 235 deletions(-)`), whereas `dossier.md` cites it as uncommitted at `a48b3d02`. Meanwhile `tk1-control-skills-r10` modifies **`10` files** (not `9`), `skills/robot.py` is **`5,673` lines** (not `5,567` — shifting every `robot.py` line citation past line ~2,000 by `+98` to `+118` lines), `skills/kinematics.py` is **`376` lines** (not `378`), `lowlevel/feetech.py` defines `GRIPPER_MAX_TORQUE` at line **`47`** (not `34`), and `lowlevel/safety.py` defines `still_timeout` at line **`124`** (not `120`).
2. **Critical Missing `strict=True` `xfail` Scope Guard (`tests/test_arm_poses.py:68`):** `dossier.md:314` states Tier 2 tall-object carries keep `hip-roll cyclic torque < 13.0 N·m`, **omitting** that the baseline `0.5 kg` single-hand standard carry pose in `assets/arm_poses.json` / `tools.torque_check` holds an active `strict=True` `xfail` (`left_hip_roll` RS03 cyclic torque **`13.28 N·m` vs `13.00 N·m`**, owner decision `tk1-hardware-3 R3-1`). Overstating `13.0 N·m` compliance across all carries would violate Hardware Honesty and contradict Papers 05–07.
3. **Architecture & Protocol Misstatements:** `dossier.md:45` depicts the robot connecting to `TK1Face` via `_tk1face._tcp` Bonjour discovery; in fact, `docs/software.md:216-217` and `skills/phone.py:658-664` explicitly document that **`_tk1face._tcp` is NEVER looked up** — `Phone` resolves `tk1-face.local` (or `TK1_PHONE`) via `socket.getaddrinfo`, while `_tk1face._tcp` is advertised solely to trigger iOS Local Network permissions.
4. **Rounded Torque Thresholds Exceeding Strict `<=` Code Gates:** `dossier.md:66` rounds `0.92 * stall / 1.3` to `4.25 / 2.55 / 0.78 N·m`; all three rounded figures **fail** `_arm_torque_ok`'s strict `<=` gate (`4.2462 / 2.5477 / 0.7785 N·m`), and `assets/arm_poses.json` shows `left_arm_yaw` (`EL05`) reaching `0.766 N·m` (`12.5 mN·m` margin!).
5. **Empty Paper 08 Bibliography & Cross-Series Duplicate Keys:** `vol2-tk1-humanoid/p08-kinebench-skills-ios/literature/` currently contains **zero `.bib` files**, `_design_system/lit_deep_subsystems.bib` has **zero** entries for MCP, RFC 8259, LLM embodied tool use, prompt injection, damped-least-squares IK, or Swift concurrency, and the existing series `.bib` files contain **10 exact duplicate keys** plus **6 aliased duplicate works** that will break unified BibTeX builds if merged unchecked.

---

## 1. Claim-by-Claim Grounding & Discrepancy Table

Every numeric constant, commit SHA, line citation, and behavioral claim in `dossier.md` was audited directly against source files. Verified discrepancies are cataloged below with exact corrections for Neon's LaTeX pass.

| # | `dossier.md` Location | Dossier Claim | Primary Source Truth | Severity & Exact Correction for Paper 08 |
|---|---|---|---|---|
| **D1** | `§0.1` (L16) | `audit20261207/tk1-sim-kinebench-ios-r21` at base `a48b3d02` with uncommitted working-tree delta (`12 modified + ios/TK1Face/RobotProtocol.swift`) | Committed cleanly on `audit20261207/tk1-sim-kinebench-ios-r21` as SHA **`96587d73`** (`96587d73015638c4521bfad0fd30270375505a1e`), `13 files changed, 1441 insertions(+), 235 deletions(-)`, `0` dirty files | **Major (Provenance):** Cite immutable commit SHA `96587d73` (`13` files, `+1,441 / -235`) rather than an uncommitted working tree on `a48b3d02`. |
| **D2** | `§0.1` (L17) | `tk1-control-skills-r10` has `9 modified files` | `git status` / `git diff --stat` on `tk1-control-skills-r10` (`edfd7ab4`) shows **`10` modified files** (`+1,866 / -521`): `assets/arm_poses.json`, `lowlevel/{control,daemon}.py`, `mcp_server/server.py`, `skills/{check,kinematics,robot}.py`, `sysid/bench.py`, `tests/{test_audit_20261207_ctrl_skills,test_tick_timing}.py` | **Minor (Provenance):** Update modified-file count from `9` to `10` and include `assets/arm_poses.json` and `skills/check.py` in primary files. |
| **D3** | `§0.2` (L24) | `lowlevel/feetech.py:34 GRIPPER_MAX_TORQUE = 500` | `lowlevel/feetech.py:34` is `ADDR_ID = 5`. `GRIPPER_MAX_TORQUE, GRIPPER_PROTECTION_CURRENT, GRIPPER_OVERLOAD_TORQUE = 500, 250, 25` is at **`lowlevel/feetech.py:47`** | **Minor (Line Citation):** Correct line reference to `lowlevel/feetech.py:47` (and note `GRIPPER_TORQUE_LIMIT = 1.5 N·m` lives in `sim/model.py`, scaling `500 / 1000` of STS3215 `3.0 N·m` stall). |
| **D4** | `§1.1` (L45) | Diagram labels link as `TCP port 8766 JSON-lines (_tk1face._tcp Bonjour) ──► iPhone 16 Pro ios/TK1Face` | `docs/software.md:216-217` states verbatim: *"The app's Bonjour service, `_tk1face._tcp`, is not looked up."* `skills/phone.py:607, 658-664` resolves `tk1-face.local` (or `TK1_PHONE` IP) via `socket.getaddrinfo`; iOS 17+ may not answer `.local` mDNS | **Major (Architecture):** Clarify that `TK1Face` *advertises* `_tk1face._tcp` (`RobotLink.swift:47`, `project.yml:30`) to trigger iOS Local Network privacy authorization, while the Python `Phone` client resolves `tk1-face.local` / `TK1_PHONE` via `getaddrinfo` without DNS-SD browsing. |
| **D5** | `§1.2` (L66) | Continuous standstill gate `0.92 * stall / 1.3`: `4.25 / 2.55 / 0.78 N·m` | Exact IEEE-754 thresholds in `skills/robot.py:202-222`: `RS02`: `5.52/1.3 = 4.24615... N·m`; `RS00`: `3.312/1.3 = 2.54769... N·m`; `EL05`: `1.012/1.3 = 0.77846... N·m`. All three 2-decimal rounded numbers (`4.25`, `2.55`, `0.78`) **exceed** the strict `<=` gate! | **Major (Precision):** State exact fractions or 3-decimal floors (`4.246 / 2.548 / 0.778 N·m`) alongside `0.92 * stall / 1.3`, and cite `assets/arm_poses.json` worst torques (`4.065 / 2.077 / 0.766 N·m`; note `spec/robot.py:162` docstring still cites stale `3.39, 2.08, 0.37 N·m`). |
| **D6** | `§1.2` (L68) | `LIMITS.still_timeout (lowlevel/safety.py:120)` | `lowlevel/safety.py:120` is inside `resistor_cut_after`'s docstring; `still_timeout: float = 3.0` is at **`lowlevel/safety.py:124`** | **Minor (Line Citation):** Correct line reference to `lowlevel/safety.py:124`. |
| **D7** | `§2.1` (L77, L88) | Implies `finish` follows MCP tool execution/logging and is required to pass episodes | In `kinebench/episode.py:428-441` (`96587d73`), `finish` is intercepted *before* `mcp.server.call_tool`: it bypasses Pydantic schema validation, is **not** written to `mcp_calls.jsonl`, and **none of the 6 physical task scorers** (`tasks.py:473-808`) check `episode.finished` (only `count` requires `finish` to populate `episode.answer`) | **Major (Benchmark Semantics):** State explicitly in Paper 08 that physical tasks score world state at episode end regardless of whether termination was `finish`, `end_turn`, `time`, or `calls` (provided `error is None`), whereas `count` requires an in-budget `finish` call. |
| **D8** | `§2.3` (L118) | `count` R21 rejects `"−2"`, `"-2"`, `".2"` as syntax rules | In `kinebench/tasks.py:575-583` (`96587d73`), regex `r"[-\u2212]?(?:\d+(?:\.\d+)?\|\.\d+)"` *matches* `"-2"`, `"−2"`, and `".2"`: `".2"`/`".0"` fail `if whole` (empty integer part), whereas `"-2"`/`"−2"` parse to `sign = -1` and fail `sign * int(whole) == wanted` only because `wanted ∈ {1, 2, 3} > 0`. Also note trailing sentence periods (`"The answer is 2."`) succeed because `(?:\.\d+)?` leaves the period unmatched | **Minor (Parser Nuance):** State the exact two-stage mechanism: lexical extraction (`[-\u2212]?` + mandatory `whole` of `1..6` digits + optional all-zero `frac` of `1..6` digits) followed by signed integer equality against `wanted ∈ {1, 2, 3}`. |
| **D9** | `§2.3` (L119) | `nearest-hand`: reference `hand = [0.0, ±0.17]` (within `1.3 cm` of `[0.013, ±0.174]`); `dist > near + 0.04 m` leaves `>= 1.4 cm` margin from true grip point | Exact offset `δ = hypot(0.013, 0.004) = 0.01360 m` (`1.36 cm`), so unconstrained `0.04 - 2δ = 0.0128 m` (`1.28 cm`, not `1.4 cm`, which came from premature rounding `0.0136 → 0.013`). Conversely, over the forward-only table grid `REGION = ([0.17, 0.33], [0.02, 0.25])`, `||p - grip|| - ||p - hand|| ∈ [-0.01358, -0.00097] m` has the *same* sign on all points, yielding a true 2D XY margin **`> 3.3 cm`** (`> 0.0332 m`)! | **Minor (Arithmetic):** Report both the exact Euclidean offset `1.36 cm` (`1.28 cm` naive triangle-inequality floor) and the actual `> 3.3 cm` 2D grid margin on `REGION`, plus the 2D-vs-3D height caveat (see §3.6). |
| **D10** | `§2.4` (L127) | `SeeingAgent` (`seer`) clips `width = clip(|y_L - y_R|, 0.01, 0.07)` and calls `pick` | True in `kinebench/agents.py:126-128`, **but** `dossier.md` misses that `pick`'s Pydantic schema in `mcp_server/server.py:440` enforces `le = MAX_WIDTH = 0.05`! Any `seer` width estimate in `(0.05, 0.07]` immediately fails MCP schema validation, and `seer` omits `height` despite computing `top[2]` and `table[2]` | **Major (Baseline Analysis):** Highlight this exact schema mismatch (`0.07` vs `0.05` m) + omitted-`height` (`0.50 m` fail-closed) when explaining `seer`'s `3/6` `pick-named` baseline rate (`docs/kinebench.md:99`). |
| **D11** | `§2.4` (L128) | `ClaudeAgent` tracks token usage (`input_tokens`, `output_tokens`, `cache_read_tokens`) | In `kinebench/agents.py:220-227`, `cache_control={"type": "ephemeral"}` creates ephemeral prompt caches, for which Anthropic's API excludes `cache_creation_input_tokens` from `response.usage.input_tokens`, yet `ClaudeAgent` does **not** record `cache_creation_input_tokens` | **Minor (Accounting Nuance):** Note that `usage["input_tokens"]` reflects uncached post-breakpoint input tokens and omits Turn-1 `cache_creation_input_tokens`. |
| **D12** | `§4.2` (L197) | `REPLY_MAX = 16 MiB` buffer cap | In `skills/phone.py:701-713`, `if len(self._buffer) > REPLY_MAX:` is checked *before* `self._socket.recv(1 << 20)`, so `_buffer` can hold up to `16 MiB + 1 MiB = 17 MiB` on the chunk that crosses the threshold (or contains `\n`) | **Minor (Bound Precision):** State `REPLY_MAX = 16 MiB` (`1 MiB` read quantum → `<= 17 MiB` peak in-flight buffer). |
| **D13** | `§4.3` (L209–215) | Cites `pixel_to_base / base_to_pixel (vision.py:54-97)` and treats `r20` and `r10` `skills/vision.py` as additive | `vision.py` has **diverged across the two audit branches**: in `r20`/`r21` (`387` LOC), `camera_offset..base_to_pixel` is `L54-97`, `stereo_depth` (`cv2.StereoSGBM_create`) is `L99-120`, and `LinkCameras.frame` (`L179-236`) has `CARBON-R15-2`/`OPUS-R16-2` validation; in `r10` (`541` LOC), `camera_offset..base_to_pixel` is **`L71-114`**, `stereo_depth` was removed, `Intrinsics.__post_init__` + `_uvc_locks` + `STEREO_CONFIG` validation were added, and `LinkCameras` still has private `_frame` (`L233-258`) without `r20`'s strict `fovy`/`dtype`/`base64(validate=True)` guards | **Major (Cross-Branch Seam):** Cite branch-specific line numbers (`r21` `vision.py:63-97` vs `r10` `vision.py:80-114`) and document the `frame` vs `_frame` / `stereo_depth` branch split explicitly so Paper 08 never conflates the two snapshots. |
| **D14** | `§5` (L220) | `skills/robot.py (5,567 lines), skills/kinematics.py (378 lines)` | In `tk1-control-skills-r10`, `skills/robot.py` is **`5,673` lines** (`+106` lines) and `skills/kinematics.py` is **`376` lines** (`-2` lines); `skills/check.py` (`454` lines, commissioning tool) is also in `skills/` | **Minor (File Metrics):** Update LOC counts to `skills/robot.py` (`5,673`), `skills/kinematics.py` (`376`), `skills/vision.py` (`541` in `r10` / `387` in `r21`), `skills/phone.py` (`847` in `r21` / `523` in `r10`), `skills/check.py` (`454`), `skills/speech.py` (`158`). |
| **D15** | `§5.2` (L261) | `_abortable & _hold() (robot.py:3199-3243, 3324-3408)` | Actual lines in `tk1-control-skills-r10/skills/robot.py`: `_abortable` is **`3297-3341`**; `_hold()` is **`3462-3505`** | **Minor (Line Citation):** Update to `robot.py:3297-3341, 3462-3505`. |
| **D16** | `§5.2` (L267–270) | Keep-out boxes `TORSO`, `CHASSIS`, `HEAD`; `kinematics.py:192-266`; `solve` `kinematics.py:311-378` | Actual lines in `r10/skills/kinematics.py`: `_arms_in_torso`..`path_in_torso` is **`191-264`**; `solve` is **`309-376`**. Also clarify that `TORSO` (`±0.15 m` Y) checks **uninflated points** (`inside_torso`, `elbow`), whereas `LINK_RADIUS`-inflated link capsules check **`CHASSIS` (`±0.1262 m` Y) and `HEAD`**, preserving `18 mm` clearance for the hanging arm at `±0.174 m` | **Minor (Line Citation & Geometry):** Fix line ranges and distinguish point-vs-`TORSO` from capsule-vs-`CHASSIS` checks. |
| **D17** | `§5.3` (L283–288) | `_retract_empty` at `robot.py:4854-4934`; parked interlocks at `4268-4297, 5096-5102` | Actual lines in `r10/skills/robot.py`: `_retract_empty` is **`4956-5036`**; `_walk` parked/straight-back check is **`4363-4395`** (plus `_sync_parked_motion` at **`4430-4442`**); `pick` parked check is **`5198-5204`** | **Minor (Line Citation):** Update all shifted `robot.py` line citations and add `_sync_parked_motion` (cancellation-safe frame shift of parked spots). |
| **D18** | `§5.4` (L292, L304, L307) | `grasp_plan` `1695-1903`, `pick` `5066-5348`, `place_plan` `1925-2082`, `_open_and_let_go` `5349-5434`, `place/release` `5349-5567` | Actual lines in `r10/skills/robot.py`: `grasp_plan` **`1695-1944`** (note Strategy 2 also includes 3D `-hand_axis` back-in when `ax[2] < -0.10`, L1885–1905); `_sag_unstick_pose` **`1967-1991`** (omitted in dossier); `_place_entry_route` **`1994-2049`**; `place_plan` **`2052-2179`**; `pick` **`5169-5449`**; `_open_and_let_go` **`5451-5536`**; `place` **`5539-5650`**; `release` **`5653-5673`** | **Minor (Line Citation & Completeness):** Update all `robot.py` line numbers and document `_sag_unstick_pose` (`1967-1991`) and Strategy 2's 3D `-hand_axis` back-in (`1885-1905`). |
| **D19** | `§5.5` (L309, L314, L325, L330) | `walk_to` `2084-3124, 3552-4638`; `_has_ray_carved_overhang` `2637-2736`; odometry `4321-4632`; Tier 2 `hip-roll cyclic torque < 13.0 N·m` | Actual lines in `r10/skills/robot.py`: perception/carry helpers **`2182-3221`**; `_has_ray_carved_overhang` **`2735-2834`**; `_ensure_walking..turn` **`3635-4735`**; `walk_to`/`_walk` **`4329-4730`**. Crucially, Tier 2's `< 13.0 N·m` hip-roll comment (`L1283`) applies **only** to `0.41–0.50 m` known-height poses; standard `carry` (`assets/arm_poses.json`) has a `strict=True` `xfail` at **`13.28 N·m`** (`tests/test_arm_poses.py:68-71`) | **Critical (Hardware Honesty / `xfail`):** Fix line ranges and qualify the `13.0 N·m` hip-roll statement with `tests/test_arm_poses.py:68-71` (`13.28 N·m` on standard `0.5 kg` single-hand carry). |
| **D20** | `§6.4` (L380) | `withinJSONDepth` rejects `0x00, 0xFE, 0xFF` to prevent UTF-16/32 BOM/ASCII bypass | Accurate, and even stronger: because `{`, `[`, `}`, `]`, `"` are `< U+0080`, **every** UTF-16LE/BE or UTF-32LE/BE encoding of any JSON container delimiter contains at least one `0x00` byte even *without* a BOM (`0xFE`/`0xFF` catch BOMs at byte 0). Also note `CAPTION_MAX = 120` is enforced only in `skills/phone.py`, not in `RobotResponder.swift:33` (`<= 64 KiB` LAN line cap) | **Minor (Security Proof):** Add the exact ASCII high-byte zero completeness argument and state the port `8766` LAN trust boundary accurately. |
| **D21** | `§7.1` (L405–416) | Lists 9 test files (`291` `def test_*` in R20 / `294` in R21+R10) | Those 9 files' counts are exact (`9, 6, 12, 38→39, 85→87, 7, 1, 4, 10, 129`), **but** `tests/` contains **20 additional skills/vision/IK/check/safety test files totaling `174` more `def test_*` functions** (e.g., `test_neon_2026_12_skills_walk.py` [38], `test_check.py` [20], `test_neon_2026_12_skills_vision.py` [14], `test_neon_2026_12_skills_sim.py` [13], `test_grasp.py` [8], `test_uvc.py` [8], `test_review_r3_skills.py` [8], `test_review_2026_12_skills.py` [9], `test_neon_2026_12_skills_ik.py` [7], `test_check_2026_12_skills.py` [7], `test_abort.py` [6], `test_neon_2026_12_skills_grip.py` [6], `test_review_2026_12_skills_grip.py` [6], `test_arm_poses.py` [5], `test_carry.py` [4], `test_look.py` [4], `test_safety_boundary.py` [4], `test_neon_2026_12_skills_minor.py` [3], `test_walk.py` [2], `test_review_2026_12_skills_hoist.py` [2]) | **Minor (Inventory Completeness):** Distinguish the 10 cited core/audit test modules (`304` `def test_*` functions across R21+R10) from the full Paper 08 scope (`30` test modules, **`478` `def test_*` functions**). |
| **D22** | Bibliography Scope | No `.bib` check in `dossier.md`; `p08-kinebench-skills-ios/literature/` is empty | `0` `.bib` files in `p08-kinebench-skills-ios/literature/`; `10` duplicate keys + `6` aliased duplicate works across series `.bib` files; `14` canonical Paper 08 references missing | **Critical (Citations):** Populate `p08-kinebench-skills-ios/literature/` using the web-verified entries and key-deduplication map in §4 below. |

---

## 2. Fresh-Commit Delta Sync (Post-Dossier Updates)

### 2.1 `audit20261207/tk1-sim-kinebench-ios-r21` — Committed at `96587d73`
After Neon's dossier snapshot (which saw `r21` as an uncommitted working-tree diff atop `a48b3d02`), the full Round 20→21 hardening landed cleanly as commit **`96587d73`** (`96587d73015638c4521bfad0fd30270375505a1e`, *"Harden iOS JSON parsing, phone array conversion, count scoring, and PPO resume checks"*):
- **Exact Git Diffstat (`a48b3d02..96587d73`):** `13 files changed, 1,441 insertions(+), 235 deletions(-)` (working tree clean).
- **Paper-08-Scoped File Deltas in `96587d73`:**
  - `ios/TK1Face/Lines.swift` (`23 → 77` LOC, `+54`): `Lines.jsonMaxDepth = 8`, zero-allocation byte scanner `withinJSONDepth(_:maxDepth:)` rejecting `0x00`/`0xFE`/`0xFF` and container depth `> 8` outside JSON strings, and `Lines.parseRequest(_:maxDepth:)` (`OPUS-R20-1`).
  - `ios/TK1Face/RobotProtocol.swift` (`0 → 54` LOC, `+54`, new file): `struct RobotResponder: Sendable` decoupling JSON request parsing, interrupted-session refusal, and all 5 wire ops (`face`, `photo`, `depth`, `pose`, `status`) from `UIKit`/`ARKit` so macOS `swiftc` tests execute the production router directly over `LineServer` (`OPUS-R20-1`, `OPUS-R20-5`).
  - `ios/TK1Face/SensorsState.swift` (`187 → 328` LOC, `+141`): `final class SensorsController<Frame>: @unchecked Sendable` (`NSLock`-serialized `latest`, `world` UUID, `retryWork` cancellation, `beginRun`/`finishRun` outside lock, and `activeFrame` interrupted-session gate, `OPUS-R20-5`).
  - `ios/TK1Face/Sensors.swift` (`338 → 275` LOC, `+99 / -...`) & `ios/TK1Face/RobotLink.swift` (`92 → 67` LOC): slimmed to thin `ARKit`/`UIKit` adapters delegating to `SensorsController<ARFrame>` and `RobotResponder` (total `ios/TK1Face/*.swift` grew `1,079 → 1,240` LOC across 12 files).
  - `skills/phone.py` (`+243` diff lines, `847` LOC): `_MAX_ARRAY_ELEMENTS = PHOTO_MAX_PIXELS = 11,059,200` (`max_dims=2, max_elements=16` in `base_on_floor`; `max_dims=2, max_elements=PHOTO_MAX_PIXELS` in `rear_points`); `np.ma.MaskedArray` rejection + single-pass `dtype=object` conversion + eager leaf `copy=True` (`CARBON-R20-1`); DAG `(out, subtree_depth, subtree_units)` memoization charging `1` unit for empty sequences (`NEON-R20-1`); exact `type(len(seq)) is int` lying-`__len__` checks + total `except Exception -> ValueError` boundary (`OPUS-R20-2`).
  - `kinebench/episode.py` (`+8/-1`, `536` LOC) & `kinebench/tasks.py` (`+12/-3`, `884` LOC): finite whole-float (`2.0 → "2"`) and non-bool `int` normalization in `Episode.call("finish")`, plus signed integer-valued decimal matching `r"[-\u2212]?(?:\d+(?:\.\d+)?|\.\d+)"` in `_count_score` (`OPUS-R20-3`).
  - **Test Count Delta (`a48b3d02 → 96587d73`):** `tests/test_audit_20261207_sim_kb_ios.py` (`85 → 87` `def test_*`, `7,567 → 7,961` LOC) and `tests/test_neon_2026_12_skills_phone.py` (`38 → 39` `def test_*`, `1,781 → 2,060` LOC). *(The remaining 3 files in `96587d73` — `sim/train/{ppo,train}.py` and `tests/test_train_env.py` — belong to Paper 07's PPO scope.)*

### 2.2 `audit20261207/tk1-control-skills-r10` — Expanded R9→R10 Working-Tree Delta on `edfd7ab4`
Relative to Neon's earlier snapshot (`9` files, `skills/robot.py` at `5,567` LOC), the active R9→R10 delta on `edfd7ab4` now stands at **`10 files changed, 1,866 insertions(+), 521 deletions(-)`**:
- **New Guards & Updates Added Beyond Neon's Dossier Text:**
  1. **3D Jaw-Axis Back-In Approach (`skills/robot.py:1885-1905`):** When `grasp` is pitched downward (`hand_axis[2] < -0.10`), Strategy 2 tests `target + dist * (-hand_axis)` *before* horizontal `-hand_axis_xy` so pitched open jaws slide strictly coaxially onto square/light objects without clipping edges.
  2. **Half-Chord Payload-Sag Unsticking (`_sag_unstick_pose`, `skills/robot.py:1967-1991`):** When a live arm holding up to `0.5 kg` sags `0.02–0.05 rad` inside `arm_in_torso` padding after a close-in pick, computes a minimal outward/upward recovery step (`d_sr ∈ {0.06, 0.12, 0.20} * mirror`, `d_sp ∈ {0.0, -0.04, -0.08}`) verified clear along `[0.5, 1.0]` (`not path_in_torso(mid, cand)`) and free of tabletop dip (`_held_no_table_dip`), invoked in `_place_entry_route`, `_fold_held_arms`, and `place`.
  3. **Cancellation-Safe Parked-Spot Frame Shift (`_sync_parked_motion`, `skills/robot.py:4430-4442`, verified in `test_audit_20261207_ctrl_skills.py:10333-10376`):** Shifts `self._parked` and daemon `status["parked"]` into the robot's new base frame inside `_walk`'s `finally`/halt path whenever `|Δx|, |Δy|, |Δyaw| > 1e-3`, ensuring a `walk_to(-0.20)` cancelled during its trailing `stand()` never leaves `parked` coordinates stranded in the pre-walk frame.
  4. **Commissioning Check Parked-Arm Guard (`skills/check.py:70-76`):** `reach_check()` (`python -m skills.check reach`) refuses to swing an arm parked beside an obstacle unless `_stow_empty_side` clears it first.
  5. **Pre-Allocated `_EYE3` Rodrigues Batching (`skills/kinematics.py:137-205`):** Avoids per-call `np.eye(4)` / matrix allocations in `_arm_poses`, `arm_link_frames`, and `_arms_in_torso`.
  6. **Updated Workspace & Standstill Torque Sweep (`assets/arm_poses.json`):** Across `1,170` grid targets (`width = 0.04 m`, `payload_kg = 0.5 kg`), fail-closed `MAX_HEIGHT = 0.50 m` gating tightened reachable poses from `551` targets (`3,250` poses) in `edfd7ab4` to **`446` targets (`2,618` poses)**, with worst standstill torques `4.065 N·m` (`left_shoulder_pitch`), `1.552 N·m` (`left_shoulder_roll`), `0.766 N·m` (`left_arm_yaw`), `2.077 N·m` (`left_elbow`), and `0.061 N·m` (`left_wrist_roll`).

---

## 3. Adversarial Counterexamples & Edge Cases Worth Highlighting

Surfacing the following **12 non-obvious failure modes and mathematical/systems subtleties** will make Paper 08 remarkably resilient to adversarial Reviewer-1/Reviewer-2 scrutiny across robotics, security, benchmarking, and programming-languages venues:

### 3.1 `Episode.call("finish")` Schema & Log Bypass vs Boolean Guessing Prevention (`kinebench/episode.py:428-441`)
Every robot tool in `Episode.call` routes through `mcp.server.call_tool(safe_tool, plain_args)` (enforcing Pydantic strict types and logging to `mcp_calls.jsonl`). In contrast, `finish` is intercepted directly in `Episode.call`:
- Calling `finish({})` (missing `"required": ["answer"]`) or `finish({"answer": 2.0, "extra": 1})` **bypasses** `FINISH["input_schema"]` validation, appends to `Episode.calls` (`episodes.jsonl`) **without** writing to `mcp_calls.jsonl`, and terminates the episode immediately.
- In `96587d73` (`OPUS-R20-3`), `raw_answer` normalizes `isinstance(raw_answer, float) and math.isfinite(raw_answer) and raw_answer.is_integer()` via `str(int(raw_answer))` (bounded to `<= 309` digits because `math.isfinite` caps IEEE-754 binary64 below `1.7977e308`, avoiding Python's 4,300-digit `ValueError` DOS), while **explicitly excluding `bool`** (`not isinstance(raw_answer, bool)`) so `finish({"answer": true})` stringifies to `"True"` rather than `"1"` — preventing a schema-violating boolean from scoring `1.0` when `wanted == 1` on `count`!

### 3.2 Physical-World Outcome Scoring vs `finish`-Gated Question Answering (`kinebench/tasks.py:473-808`, `agents.py:223-233`)
None of the 6 physical manipulation/locomotion scorers check `episode.finished`. Consequently:
- If an agent picks up the target block on `pick-named` and then runs out of `robot_seconds` (`stop == "time"`), exhausts `max_calls = 40` (`stop == "calls"`), or stops emitting tool calls (`stop == "end_turn"`), `run_one` still runs `settle(1.0)` and awards **`success = True, score = 1.0`** (`finished = False`).
- Conversely, on `count`, `episode.think(time.monotonic() - started)` bills API latency *before* executing tool calls (`agents.py:223, 232`). If a slow reasoning model takes `2.5 s` with `2.0 s` left on `count`'s `120 s` clock and emits `finish({"answer": "2"})`, `episode.think` advances `robot_time` to `120.0 s`, `if episode.done: break` fires **before** `episode.call("finish", ...)`, `episode.answer` remains `None`, and the model scores `0.0` (`stop == "time"`). This creates a genuine real-time deliberation-vs-execution pressure unique to KineBench.

### 3.3 `SeeingAgent` (`seer`) Self-Inflicted Schema Rejection & Fail-Closed Height Penalty (`kinebench/agents.py:126-128`)
`SeeingAgent` (`seer`, documented at `3/6` on `pick-named` in `docs/kinebench.md:99`) exhibits two instructive failure modes created by interface strictness:
1. Line `126` computes `width = float(np.clip(abs(left[1] - right[1]), 0.01, 0.07))`, whereas `mcp_server/server.py:440` constrains `pick.width` to `[MIN_WIDTH, MAX_WIDTH] = [0.01, 0.05]`. Whenever perspective foreshortening or pixel quantization on a `5 cm` `CAN` yields `|y_L - y_R| ∈ (0.05, 0.07] m`, `mcp_server` **rejects `seer`'s `pick` call at Pydantic schema validation** before `Robot.pick` runs!
2. Line `128` omits `height` from `pick(...)` even though line `127` already estimated `top[2]` and `table[2]`, forcing R10's `grasp_plan` into the `MAX_HEIGHT = 0.50 m` fail-closed envelope.

### 3.4 `mcp.close_robot()` vs `Episode.CLOSED` Sentinel Interaction (`mcp_server/server.py:118-140`, `kinebench/episode.py:57-65`)
Between KineBench tool calls, `Episode._serve()` leaves `mcp._robot = CLOSED` (`_Closed()`), whose `__getattr__` raises `RuntimeError` (not `AttributeError`). Because Python's `hasattr(obj, attr)` swallows only `AttributeError` (and `_close_robot_resources` evaluates `current.cameras` directly), calling `mcp.close_robot()` in a process that previously ran a KineBench episode clears `_robot = None` (removing the `CLOSED` guard against accidental `TcpLink()` fallback) and raises `RuntimeError` across all three `finally` blocks (`cameras`, `phone`, `link`). Safe in standard CLI usage (where `kinebench` and `mcp_server.main()` run in separate processes), this is a classic sentinel-protocol subtlety worth noting.

### 3.5 Cross-Provider Multimodal Tool-Loop Asymmetries (`kinebench/agents.py:212-246, 360-391`)
KineBench's two frontier adapters expose subtle protocol differences that affect token economics and prompt semantics:
1. **`ClaudeAgent`:** Streams with `CLAUDE_MAX_TOKENS = 64000`, `thinking={"type": "adaptive"}`, `output_config={"effort": self.effort}`, and `cache_control={"type": "ephemeral"}`, returning JPEGs inline inside `tool_result` blocks bound to `tool_use_id`, while omitting Turn-1 `cache_creation_input_tokens` from `usage["input_tokens"]`.
2. **`ChatCompletionsAgent` (`openai`, `gemini`):** Because OpenAI-compatible `role: "tool"` messages accept text only, `look()` returns `"(the photo follows)"` in the `tool` message and batches all JPEGs from that turn into a trailing synthetic **`role: "user"`** message (`"Photos returned by the tools above, in order:"`). Models sensitive to `user`-vs-`tool` authority boundaries see a synthetic user turn after every camera capture.

### 3.6 `nearest-hand`: 2D Ground-Truth Geometry vs 3D `locate()` Surface Points (`kinebench/tasks.py:588-616`)
`_nearest_setup` defines "nearest your `{side}` hand" in **2D horizontal `(x, y)`** from `hand = [0.0, ±0.17] m` to object centers `item.xy`. While the `> 0.04 m` filter guarantees a **`> 3.3 cm` 2D XY margin** from the true hanging grip point `[0.013, ±0.174] m` across `REGION = ([0.17, 0.33], [0.02, 0.25])`, a VLM using `look("depth")` + `locate(u, v)` observes **3D surface points `(x, y, z)`** on objects whose heights vary by `4 cm` (`BLOCK` top `z_base = 0.115 m` vs `BOTTLE` top `z_base = 0.155 m`, while the hanging grip sits higher at `z_base = 0.285 m`) and whose visible front faces sit `width/2 ∈ [1.5, 2.5] cm` closer in `x` than object centers. Computing naive 3D Euclidean distance from the shoulder/hand to raw `locate` surface hits rather than horizontal table-plane distance to object centers can shrink or invert small margins.

### 3.7 Cross-Branch Divergence in `skills/vision.py` (`tk1-sim-kinebench-ios-r21` vs `tk1-control-skills-r10`)
A critical codebase finding across the two audited worktrees:
- In `r21` (`96587d73`), `LinkCameras` exposes public **`frame(name, depth=False)`** (`vision.py:179`) — called directly by `SimPhone.photo()` and `SimPhone.depth()` (`phone.py:829, 832`) — with `CARBON-R15-2`/`OPUS-R16-2` checks (`type(width) is int`, `0 < float(fovy) < 180` excluding `bool`/`np.timedelta64`, strict `dtype`, `base64(..., validate=True)`, finite positive `fx`/`fy`), plus `stereo_depth()` (`cv2.StereoSGBM_create`, `vision.py:99-120`).
- In `r10`, `skills/vision.py` (`541` LOC) adds `Intrinsics.__post_init__`, per-device `LazyCameras` locks (`_init_lock`, `_rs_lock`, `_uvc_locks`), `reset_depth()`, and `STEREO_CONFIG` (`os.path.realpath` deduplication), **but** retains private `_frame(name, depth)` (`vision.py:233`, no `SimPhone.frame` entrypoint, no `validate=True` or `dtype` check) and drops `stereo_depth()`. Paper 08 must attribute each feature to its exact branch and avoid claiming both coexist in one file prior to branch integration.

### 3.8 Mathematical Completeness of `Lines.withinJSONDepth` & the Port `8766` LAN Trust Asymmetry (`ios/TK1Face/Lines.swift:17-57`)
Foundation's `JSONSerialization.jsonObject(with:)` auto-detects UTF-8, UTF-16LE/BE, and UTF-32LE/BE (with or without BOM) and parses nested containers recursively, overflowing Apple's **512 KiB** non-main GCD worker stack around depth `~470` (`~3.6 KiB` payload, well inside `requestMax = 64 KiB`, crashing `TK1Face` with `SIGBUS`).
- **Completeness Proof of `withinJSONDepth`:** Every JSON structural delimiter (`"` `0x22`, `[` `0x5B`, `\` `0x5C`, `]` `0x5D`, `{` `0x7B`, `}` `0x7D`) lies in ASCII `U+0000..U+007F`. Under UTF-16LE or UTF-16BE (even **without** a BOM), every code unit `< U+0100` contains a `0x00` high byte; under UTF-32LE/BE, every code unit `< U+0100` contains three `0x00` bytes. Thus rejecting `byte == 0x00` in a single zero-allocation pass over `data.withUnsafeBytes` makes it **mathematically impossible** to encode *any* UTF-16 or UTF-32 JSON container or string without immediate rejection, while `0xFE`/`0xFF` reject BOMs at byte 0.
- **Asymmetric LAN Trust Model:** Port `8766` is unauthenticated TCP on the robot LAN. `skills/phone.py` treats incoming replies from port `8766` as **untrusted** against indirect prompt injection into the driving LLM (`REASONS` allowlist of 7 exact refusal strings + `_decoding()` non-echoing `RuntimeError` + `REPLY_MAX`), whereas `TK1Face` (`RobotResponder.swift:33`) enforces transport/stack safety (`maxConnections = 4`, `requestMax = 64 KiB`, `jsonMaxDepth = 8`, `sendTimeout = 10 s`) but accepts unauthenticated LAN `face` mutations with captions up to `64 KiB` (`CAPTION_MAX = 120` is enforced only client-side in `skills/phone.py:54`).

### 3.9 Intentional Schema-Incomplete Stale Replies Across Swift/Python (`Sensors.swift:140-141, 158-160` ↔ `phone.py:730-750`)
When an ARKit frame's age falls outside `[-0.02, 0.2] s`, `Sensors.photo()` and `Sensors.depth()` skip CoreImage JPEG compression and `CVPixelBuffer` LiDAR extraction and return **only** `["age": frameAge]`, which `RobotResponder` serializes as `{"id": id, "ok": true, "age": frameAge}` — omitting `"jpeg"`, `"depth"`, `"width"`, `"height"`, and `"intrinsics"`. On the Python side, `Phone.photo()` and `Phone.depth()` evaluate `_stale(reply, ...)` **before** `_decoding(...)`, turning that minimal `ok: true` packet into a precise `"the phone's photo is X.XX s old: its camera session has stopped"` diagnostic without wasting thermal/CPU budget encoding a stale 1920×1440 frame.

### 3.10 Two-Tier Torso Keep-Outs & Half-Chord Sag Recovery (`skills/kinematics.py:78-105, 191-264`, `skills/robot.py:1967-1991`)
`skills/kinematics.py` uses **two concentric torso boxes**: `TORSO` (`[-0.075, -0.15, 0.08]..[0.075, 0.15, 0.45]`, 2 cm padded) gates uninflated points (`inside_torso(target)` and `elbow`), whereas `CHASSIS` (`[-0.052, -0.1262, 0.0824]..[0.052, 0.1262, 0.432]`, exact CAD side pans) gates the 4 `LINK_RADIUS`-inflated link capsules (`0.022–0.030 m`) past `ROOT = 0.06 m`, leaving `0.174 - (0.1262 + 0.030) = 17.8 mm` (`~18 mm`) for the naturally hanging arm. When live payload gravity sags `shoulder_roll` `0.02–0.05 rad` inward into `CHASSIS + LINK_RADIUS`, full `path_in_torso(start, cand)` is guaranteed `True` at `α = 0.0025`; `_sag_unstick_pose` resolves this without disabling collision checking by requiring `not arm_in_torso(cand)` **and** `not path_in_torso(mid, cand)` over the outer half-chord `[0.5, 1.0]`.

### 3.11 Open-Frame / Thin-Tabletop Ray-Carving False-Positive Immunity (`skills/robot.py:2735-2834`)
`_has_ray_carved_overhang` detects floating bars/shelves hidden behind tabletop cups by partitioning gravity-levelled depth points into `0.005 rad` azimuth slices around `cam_xyz`, sorting background rays by elevation slope `dz_l / r_l`, and building a per-slice **`O(m log m)` sparse table** (`st[k]`) for exact `O(1)` range-max radial queries `max_{i ∈ [i_lo, i_hi)} r_l[i] > r_h + 0.015`. The subtle geometric linchpin is the lower slope bound **`slope_floor = (sz + 0.005 - cz) / r_h`** (`z_ray(r_h) >= sz + 0.005`): without it, downward camera rays passing *underneath* the front edge of an open-frame or 8–10 mm thin tabletop and striking the floor behind `(x_h, y_h)` satisfy both `r_l > r_h + 0.015` and `z_ray(r_h) < z_h - 0.015`, falsely carving solid standing bottles off the table (`CARBON-R5-2`).

### 3.12 `EL05` Arm-Yaw Standstill Margin Cliff (`assets/arm_poses.json` vs `skills/robot.py:202-222`)
Although shoulder pitch (`RS02`, `4.065 N·m` peak vs `4.246 N·m` gate, `95.7%` utilization) carries the largest absolute gravity moment at `0.5 kg` payload, **`left_arm_yaw` (`EL05`, `stall_torque = 1.1 N·m`) reaches `0.766 N·m` against its `0.7785 N·m` standstill gate — `98.4%` utilization (`12.5 mN·m` spare margin)** whenever the forearm is pitched out with non-zero shoulder roll (`grasp 3` at `(0.18, 0.28, 0.075)`). Highlighting `EL05` arm-yaw as the binding standstill-thermal constraint on compact humanoid bimanual reach is a high-value mechanical/control co-design insight linking Paper 08 back to Paper 05/06.

---

## 4. BibTeX / Citation-F1 Cross-Check & Verified Canonical Additions

### 4.1 Current Series `.bib` Audit & Duplicate-Key Hazards
1. **Empty Paper 08 Literature Folder:** `vol2-tk1-humanoid/p08-kinebench-skills-ios/literature/` currently has **no `.bib` file**.
2. **Exact Duplicate Keys Across Series `.bib` Files (`10` keys across `126` unique non-template keys):**
   If any build concatenates or co-loads `_design_system/lit_deep_subsystems.bib` with `paper1-*`, `paper2-*`, or `paper3-*` `.bib` files, BibTeX/Tectonic will emit `Repeated entry` errors on:
   - `katz2019minicheetah`: `_design_system/lit_deep_subsystems.bib` & `paper2-total-kinematics/literature/lit_openrobots.bib`
   - `serebryany2012asan`: `_design_system/lit_deep_subsystems.bib` & `paper2-total-kinematics/literature/lit_simverify.bib`
   - `shaw2023leaphand`: `_design_system/lit_deep_subsystems.bib`, `paper2-.../lit_openrobots.bib`, & `paper3-.../lit_printable.bib`
   - `afzal2020challenges`, `mckeeman1998differential`: `paper2-.../lit_simverify.bib` & `paper3-.../lit_cps.bib` (plus `paper1-.../lit_verification.bib` for `mckeeman1998differential`)
   - `cadene2026lerobot`, `lapeyre2014poppy`, `wu2024gello`, `zhao2023aloha`: `paper2-.../lit_openrobots.bib` & `paper3-.../lit_printable.bib`
   - `xia2025agentless`: `paper1-.../lit_multiagent.bib` & `paper1-.../lit_verification.bib`
3. **Aliased Keys for Identical Works & Metadata Discrepancies Across Existing `.bib` Files:**
   - **Same work, two different keys (`6` pairs):**
     - `christoph2025orca` (`@misc` arXiv, `lit_deep_subsystems.bib:114`) vs `christoph2025orcahand` (`@inproceedings` IROS 2025, `lit_openrobots.bib:121`)
     - `gilbert1988gjk` (`lit_deep_subsystems.bib:137`) vs `gilbert1988fast` (`lit_simverify.bib:36`)
     - `sutherland1974clipping` (`lit_deep_subsystems.bib:125`) vs `sutherland1974reentrant` (`lit_simverify.bib:49`)
     - `vdi2015vdi2230` (`@misc`, `lit_deep_subsystems.bib:11`) vs `vdi2230_2015` (`@techreport`, `lit_simverify.bib:91`)
     - `grimminger2020solo` (`lit_openrobots.bib:53`) vs `grimminger2020open` (`lit_printable.bib:90`)
     - `ma2017yaleopenhand` (`lit_openrobots.bib:145`) vs `ma2017yale` (`lit_printable.bib:102`) — **Author omission warning:** `lit_printable.bib:103` omits second author `Odhner, Lael U.` (`Ma, Raymond R. and Odhner, Lael U. and Dollar, Aaron M.` in IEEE RAM 2017); always prefer `lit_openrobots.bib`'s `ma2017yaleopenhand`!
     - `panickssery2024self` (`lit_verification.bib:187`) vs `panickssery2024selfrecognition` (`lit_multiagent.bib:106`)
   - **Conflicting venue on `lapeyre2014poppy`:** `lit_openrobots.bib:43` cites *ICDL-EpiRob 2014* (`pp. 173--174`, Genoa) while pointing `url` to `hal-01096338`, which is actually the *Digital Intelligence 2014* (Nantes) paper (`Poppy Project: Open-Source Fabrication...`, as correctly titled in `lit_printable.bib:68`; ICDL-EpiRob 2014 is `hal-01061345`!). Paper 08 does not need `lapeyre2014poppy`, and Paper 04 should fix that HAL/venue pairing.

### 4.2 Existing Verified Keys Paper 08 Should Import Directly (No Duplication)
When creating `vol2-tk1-humanoid/p08-kinebench-skills-ios/literature/refs.bib`, keep key parity with `paper2-total-kinematics/literature/` and `paper3-robotics-builds/literature/` for shared robotics benchmarks & hardware:
- **Physics & Embodied Benchmarks (`lit_simverify.bib`):** `todorov2012mujoco`, `yu2020metaworld`, `james2020rlbench`, `li2023behavior1k`, `tao2025maniskill3`, `afzal2020challenges`
- **SO-101 Gripper & Low-Cost Manipulation (`lit_openrobots.bib` / `lit_printable.bib`):** `cadene2026lerobot`, `therobotstudio2024soarm100`, `zhao2023aloha`, `fu2024mobilealoha`, `ahn2020robel`, `shi2025toddlerbot`

### 4.3 Mandatory New Canonical Citations for Paper 08 (100% Verified via `search_web`)
Paper 08 spans (1) foundation-model embodied tool use & VLA contrast (`docs/kinebench.md:10-14, 139-141`), (2) MCP + strict RFC-8259 JSONL, (3) indirect prompt-injection defenses (`HEARD`, `REASONS`), (4) damped least-squares IK + RealSense/SGBM depth perception, and (5) Swift strict concurrency (`SE-0302`, `SE-0306`, `SE-0337`). Every BibTeX entry below has been verified via primary publisher/PMLR/IEEE/ASME/ACM/IETF/arXiv/Swift-Evolution records with **zero fabricated fields**:

```bibtex
% --- 1. Embodied LLM/VLM Tool Use, Spatial Reasoning & VLA Contrast ---

@inproceedings{ichter2023saycan,
  author    = {Ahn, Michael and Brohan, Anthony and Brown, Noah and Chebotar, Yevgen and Cortes, Omar and David, Byron and Finn, Chelsea and Fu, Chuyuan and Gopalakrishnan, Keerthana and Hausman, Karol and Herzog, Alex and Ho, Daniel and Hsu, Jasmine and Ibarz, Julian and Ichter, Brian and Irpan, Alex and Jang, Eric and Ruano, Rosario Jauregui and Jeffrey, Kyle and Jesmonth, Sally and Joshi, Nikhil J. and Julian, Ryan and Kalashnikov, Dmitry and Kuang, Yuheng and Lee, Kuang-Huei and Levine, Sergey and Lu, Yao and Luu, Linda and Parada, Carolina and Pastor, Peter and Quiambao, Jornell and Rao, Kanishka and Rettinghouse, Jarek and Reyes, Diego and Sermanet, Pierre and Sievers, Nicolas and Tan, Clayton and Toshev, Alexander and Vanhoucke, Vincent and Xia, Fei and Xiao, Ted and Xu, Peng and Xu, Sichun and Yan, Mengyuan and Zeng, Andy},
  title     = {Do As {I} Can, Not As {I} Say: Grounding Language in Robotic Affordances},
  booktitle = {Proceedings of the 6th Conference on Robot Learning (CoRL)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {205},
  pages     = {287--318},
  year      = {2023},
  publisher = {PMLR},
  eprint    = {2204.01691},
  archivePrefix = {arXiv},
  url       = {https://proceedings.mlr.press/v205/ichter23a.html}
}

@inproceedings{liang2023codeaspolicies,
  author    = {Liang, Jacky and Huang, Wenlong and Xia, Fei and Xu, Peng and Hausman, Karol and Ichter, Brian and Florence, Pete and Zeng, Andy},
  title     = {Code as Policies: Language Model Programs for Embodied Control},
  booktitle = {2023 IEEE International Conference on Robotics and Automation (ICRA)},
  pages     = {9493--9500},
  year      = {2023},
  publisher = {IEEE},
  doi       = {10.1109/ICRA48891.2023.10160591},
  url       = {https://doi.org/10.1109/ICRA48891.2023.10160591}
}

@inproceedings{huang2023voxposer,
  author    = {Huang, Wenlong and Wang, Chen and Zhang, Ruohan and Li, Yunzhu and Wu, Jiajun and Fei-Fei, Li},
  title     = {{VoxPoser}: Composable {3D} Value Maps for Robotic Manipulation with Language Models},
  booktitle = {Proceedings of the 7th Conference on Robot Learning (CoRL)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {229},
  pages     = {540--562},
  year      = {2023},
  publisher = {PMLR},
  eprint    = {2307.05973},
  archivePrefix = {arXiv},
  url       = {https://proceedings.mlr.press/v229/huang23b.html}
}

@inproceedings{zitkovich2023rt2,
  author    = {Zitkovich, Brianna and Yu, Tianhe and Xu, Sichun and Xu, Peng and Xiao, Ted and Xia, Fei and Wu, Jialin and Wohlhart, Paul and Welker, Stefan and Wahid, Ayzaan and Vuong, Quan and Vanhoucke, Vincent and Tran, Huong and Soricut, Radu and Singh, Anikait and Singh, Jaspiar and Sermanet, Pierre and Sanketi, Pannag R. and Salazar, Grecia and Ryoo, Michael S. and Reymann, Krista and Rao, Kanishka and Pertsch, Karl and Mordatch, Igor and Michalewski, Henryk and Lu, Yao and Levine, Sergey and Lee, Lisa and Lee, Tsang-Wei Edward and Leal, Isabel and Kuang, Yuheng and Kalashnikov, Dmitry and Julian, Ryan and Joshi, Nikhil J. and Irpan, Alex and Ichter, Brian and Hsu, Jasmine and Herzog, Alex and Hausman, Karol and Gopalakrishnan, Keerthana and Fu, Chuyuan and Florence, Pete and Finn, Chelsea and Dubey, Kumar Avinava and Driess, Danny and Ding, Tianli and David, Krzysztof M. and Cortes, Omar and Considine, Harris and Chen, Kan and Chebotar, Yevgen and Brown, Noah and Brohan, Anthony and Bisk, Yonatan and Bhatia, Abhishek and Beer, Phineas and Baruch, Heni Ben and Bagnell, J. Andrew and Ahn, Michael},
  title     = {{RT-2}: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control},
  booktitle = {Proceedings of the 7th Conference on Robot Learning (CoRL)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {229},
  pages     = {2165--2183},
  year      = {2023},
  publisher = {PMLR},
  eprint    = {2307.15818},
  archivePrefix = {arXiv},
  url       = {https://proceedings.mlr.press/v229/zitkovich23a.html}
}

@misc{geminirobotics2025,
  author        = {{Gemini Robotics Team}},
  title         = {Gemini Robotics: Bringing {AI} into the Physical World},
  year          = {2025},
  eprint        = {2503.20020},
  archivePrefix = {arXiv},
  primaryClass  = {cs.RO},
  doi           = {10.48550/arXiv.2503.20020},
  url           = {https://arxiv.org/abs/2503.20020}
}

% --- 2. Model Context Protocol, Strict JSON (RFC 8259) & Indirect Prompt Injection ---

@misc{anthropic2024mcp,
  author       = {{Anthropic}},
  title        = {Model Context Protocol ({MCP}) Specification},
  howpublished = {\url{https://modelcontextprotocol.io/specification}},
  year         = {2024},
  note         = {Open JSON-RPC 2.0 protocol for connecting LLM hosts and tool/resource servers}
}

@misc{bray2017rfc8259,
  author       = {Bray, Tim},
  title        = {{RFC 8259}: The {JavaScript} Object Notation ({JSON}) Data Interchange Format},
  howpublished = {Internet Engineering Task Force (IETF) Internet Standard STD 90},
  month        = dec,
  year         = {2017},
  doi          = {10.17487/RFC8259},
  url          = {https://www.rfc-editor.org/rfc/rfc8259}
}

@inproceedings{greshake2023indirect,
  author    = {Greshake, Kai and Abdelnabi, Sahar and Mishra, Shailesh and Endres, Christoph and Holz, Thorsten and Fritz, Mario},
  title     = {Not What You've Signed Up For: Compromising Real-World {LLM}-Integrated Applications with Indirect Prompt Injection},
  booktitle = {Proceedings of the 16th ACM Workshop on Artificial Intelligence and Security (AISec '23)},
  pages     = {79--90},
  year      = {2023},
  publisher = {ACM},
  doi       = {10.1145/3605764.3623985},
  eprint    = {2302.12173},
  archivePrefix = {arXiv},
  url       = {https://doi.org/10.1145/3605764.3623985}
}

% --- 3. Damped Least-Squares IK & Active/Passive Stereo Depth Perception ---

@article{nakamura1986dls,
  author  = {Nakamura, Yoshihiko and Hanafusa, Hideo},
  title   = {Inverse Kinematic Solutions With Singularity Robustness for Robot Manipulator Control},
  journal = {ASME Journal of Dynamic Systems, Measurement, and Control},
  volume  = {108},
  number  = {3},
  pages   = {163--171},
  year    = {1986},
  doi     = {10.1115/1.3143764},
  url     = {https://doi.org/10.1115/1.3143764}
}

@inproceedings{keselman2017realsense,
  author    = {Keselman, Leonid and Woodfill, John Iselin and Grunnet-Jepsen, Anders and Bhowmik, Achintya},
  title     = {Intel {RealSense} Stereoscopic Depth Cameras},
  booktitle = {2017 IEEE Conference on Computer Vision and Pattern Recognition Workshops (CVPRW)},
  pages     = {1267--1276},
  year      = {2017},
  publisher = {IEEE},
  eprint    = {1705.05548},
  archivePrefix = {arXiv},
  url       = {https://arxiv.org/abs/1705.05548}
}

@article{hirschmuller2008sgm,
  author  = {Hirschm{\"u}ller, Heiko},
  title   = {Stereo Processing by Semiglobal Matching and Mutual Information},
  journal = {IEEE Transactions on Pattern Analysis and Machine Intelligence},
  volume  = {30},
  number  = {2},
  pages   = {328--341},
  year    = {2008},
  doi     = {10.1109/TPAMI.2007.1166},
  url     = {https://doi.org/10.1109/TPAMI.2007.1166}
}

% --- 4. Swift Strict Concurrency (`Sendable`, Actors, `-strict-concurrency=complete`) ---

@misc{lattner2021se0302,
  author       = {Lattner, Chris and Gregor, Doug},
  title        = {{SE-0302}: \texttt{Sendable} and \texttt{@Sendable} Closures},
  howpublished = {Swift Evolution Proposal SE-0302, Apple / Swift.org},
  year         = {2021},
  url          = {https://github.com/swiftlang/swift-evolution/blob/main/proposals/0302-concurrent-value-and-concurrent-closures.md}
}

@misc{mccall2021se0306,
  author       = {McCall, John and Gregor, Doug and Malawski, Konrad and Lattner, Chris},
  title        = {{SE-0306}: Actors},
  howpublished = {Swift Evolution Proposal SE-0306, Apple / Swift.org},
  year         = {2021},
  url          = {https://github.com/swiftlang/swift-evolution/blob/main/proposals/0306-actors.md}
}

@misc{gregor2022se0337,
  author       = {Gregor, Doug and Royal-Gordon, Becca},
  title        = {{SE-0337}: Incremental Migration to Concurrency Checking},
  howpublished = {Swift Evolution Proposal SE-0337, Apple / Swift.org},
  year         = {2022},
  url          = {https://github.com/swiftlang/swift-evolution/blob/main/proposals/0337-support-incremental-migration-to-concurrency-checking.md}
}
```

---

## 5. Hardware-Honesty & Strict `xfail` / Skip Scope Audit

Paper 08 MUST maintain 100% surgical precision on every boundary separating verified computation/simulation from unbuilt physical hardware:

### 5.1 Unbuilt Physical Hardware & Unrun Paid APIs (Zero Ambiguity Required)
1. **Zero physical robot parts ordered, printed, machined, wired, or assembled:** Every `tk1` kinematic, grasp, weigh, locomotion, depth-ray-carving, and phone-odometry claim is verified exclusively in parametric CAD, MuJoCo (`SimRobot`, `SteppingLink`, `LinkCameras`, `SimPhone`), and Python/Swift automated tests.
2. **Zero live frontier-LLM API benchmark runs:** `ClaudeAgent` (`claude:<model>[@effort]`) and `ChatCompletionsAgent` (`openai:<model>`, `gemini:<model>`) have been verified only against deterministic stand-in clients (`FakeClaude`, `FakeChat` in `tests/test_kinebench.py`). Live API evaluations remain unrun pending API spend approval (`docs/kinebench.md:134`). Only `OracleAgent` (`100%` on all 7 tasks), `NullAgent` (`0%` on all 7 tasks; mathematical random-guess floor `33.3%` on `count`), and scripted `SeeingAgent` (`seer`, `3/6` on `pick-named` in `docs/kinebench.md:99`) have executed episodes.
3. **Zero physical iOS `.ipa` or physical iPhone 16 Pro execution:** `ios/TK1Face` has not been built via `xcodegen`/Xcode into a signed `.ipa` or run on an iPhone. Verification consists of (a) native macOS compilation and execution of all platform-independent Swift modules (`LineServer`, `Lines`, `Wire`, `Pinhole`, `Blink`, `Face`, `SensorsState`, `SensorsController<Frame>`, `RobotResponder`) under `xcrun swiftc -O -swift-version 5 -strict-concurrency=complete -warnings-as-errors`, and (b) full-target typechecking of all 12 `ios/TK1Face/*.swift` files (including `ARKit`/`UIKit`/`SwiftUI`) under `xcrun --sdk iphoneos swiftc -typecheck -target arm64-apple-ios18.0 -swift-version 5 -warn-concurrency -warnings-as-errors`. State explicitly: **`SWIFT_VERSION = "5"` with SE-0337 `SWIFT_STRICT_CONCURRENCY = complete`**, not Swift 6 language mode (`-swift-version 6`) — and consider adjusting the paper's working title from *"the Swift 6 TK1Face iOS Companion"* to *"the Complete-Strict-Concurrency Swift TK1Face iOS Companion"* (or *"Swift 6-Checked"* as Neon wisely used in the dossier heading!).
4. **Deferred Hardware Commissioning Calibrations (C3, C3b, C4, C5, C7, C7a, C9):**
   - **C7 / C7a (Arms, Grippers, Cameras):** Real SO-101 jaw friction (sim `1.5`), Feetech `ADDR_OVERLOAD_TORQUE = 25%` thermal fallback under sustained squeeze, `ArmGravity.weigh()` friction bias vs `MIN_WEIGHED_KG = -0.05 kg` (sim bias `~-0.011 kg`), and unit-specific RealSense D435i colour-stream intrinsics & `depth_left` extrinsics (nominal `0.0325 m`).
   - **C9 (Hoist & Walking Bring-up):** Operator root-owned `/run/tk1-walk-armed` hoist gate, real `gait_forward` tape calibration (sim fallback `GAIT_FORWARD = 1.07`), real `COAST` distance via `skills.check coast` at `0.3 / 0.2 / 0.1 m/s` (sim peak `1.4–7.0 cm`, bound `0.08 m`), real `still_timeout` settle duration (`settle_last`, sim `1.00–1.78 s` vs `3.0 s` cap), real iPhone mount offset (`spec.robot.PHONE`), and the open design decision in `docs/software.md:236` on whether `_arm_blocked` on legs should damp legs into the hoist or freeze arms while keeping leg balance.

### 5.2 Complete Repository `pytest.mark.xfail(strict=True)` Inventory (All 3 Must Be Respected)
Across the entire `tk1` test suite, there are **exactly 3 `strict=True` `xfail` markers** (4 parametrized test items), none of which may be masked or contradicted by Paper 08:
1. **`tests/test_arm_poses.py:68-71` (`test_the_torque_gate_passes`) — DIRECTLY IN PAPER 08'S SCOPE:**
   - *Exact condition:* Under `tools.torque_check.run(use_estimate=False)`, carrying `0.5 kg` in one hand in the standard `carry` pose while standing on the opposite leg drives `left_hip_roll` (`RS03`) to **`13.28 N·m` cyclic torque against the `13.00 N·m` continuous gate** (explicit owner hold `tk1-hardware-3 R3-1`; companion test `test_the_torque_gate_fails_only_on_the_held_hip_roll` asserts `left_hip_roll` is the *sole* failing joint).
   - *Mandatory Paper 08 phrasing:* State that all arm joints pass the `0.92 * stall / 1.3` standstill gate across all `446` reachable grid targets (`2,618` poses) and Tier 2 (`0.41–0.50 m`) tall-carry poses constrain hip-roll cyclic torque below `13.0 N·m`, while the baseline single-leg stance with `0.5 kg` in the standard `carry` pose carries an explicit `strict=True` `xfail` at `13.28 N·m` vs `13.00 N·m` (`+2.2%`).
2. **`tests/test_actuator_interfaces.py:105-125` (`test_output_thread_is_no_deeper_in_the_spec_than_in_the_step[RS02]` & `[RS06]`):**
   - *Exact condition:* Vendor STEP vs 2D drawing output-flange thread depth discrepancy on **`RS02`** (`6.0 mm` STEP vs `7.0 mm` drawing, shoulder pitch/roll & hip yaw) and **`RS06`** (`4.7 mm` STEP vs `6.0 mm` drawing, ankle pitch), held as `strict=True` `xfail` until physical depth-gauge measurement at commissioning step **C3**.
3. **`tests/test_neon_2026_12_hardware_power.py:71-80` (`test_the_servo_feed_fuse_breaks_the_packs_fault_current`):**
   - *Exact condition:* The 12 V Feetech servo-rail feed's `0997005.WXN` MINI fuse is rated for `1 kA` interrupting capacity against `1.1–1.9 kA` prospective pack short-circuit current, held as a `strict=True` `xfail` blocking battery pack installation until resolved before **C7** (`KLKD005`).

### 5.3 Conditional `pytest.skip` Gates Relevant to Paper 08 Reproducibility Claims
- **CAD Import Hook (`tests/conftest.py:53-68`):** Skips tests importing `cadquery`/`ezdxf`/`matplotlib`/`pymupdf` on the N100 robot PC (`--extra vision` only) unless `TK1_REQUIRE_CAD=1` is set (which promotes missing CAD packages to hard `pytest.UsageError` on workstations).
- **macOS/Xcode Gate (`tests/test_neon_2026_12_skills_phone.py:27, 589`):** Swift harness and `iphoneos` SDK typecheck tests skip cleanly on Linux where `xcrun` / `iphoneos` SDK is absent.
- **Shipped Policy Gate (`DEFAULT_POLICY.exists()`):** MuJoCo legged locomotion tests skip only when `assets/policies/walk.onnx` is absent (present in all audited worktrees).
