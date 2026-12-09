# Carbon Backend Forensic Research & Citation Audit — Paper 06 (`p06-tk1-power-safety`)

- **Auditor:** Gemini 4 Carbon (High) — Lead Backend Forensic Researcher & Citation/Evidence Verifier (Lane B, read-only)
- **Target Paper:** Paper 06 (*Fail-Closed Humanoid Power, Actuation, and Safety Supervision: Dual-Path E-Stops, CAN Watchdogs, Thermal Overload Integrators, and Regenerative Clamp Verification*)
- **Audited Dossier:** `vol2-tk1-humanoid/p06-tk1-power-safety/evidence/dossier.md` (462 lines) + `paper_meta.json`
- **Primary Verified Sources (Read-Only):**
  - `tk1-power-bom-docs-r22` worktree on branch `audit20261207/tk1-power-bom-docs-r22` at committed HEAD `14990fa59d98bf824002a00e6d40039211186d16` (`2026-12-08 19:26:31 -0500`, `66` commits above baseline `167fc7ea797dfa9ff0da4bd24c9c9eb73943a87b`)
  - Cross-branch interface check against `tk1-sim-kinebench-ios-r20` (`a48b3d02649b2ea608e3700e3c405b91ffa68a55`) and `tk1-sim-kinebench-ios-r21` (`96587d73015638c4521bfad0fd30270375505a1e`)
  - Blind council review logs `council-r21-tk1-power-bom-docs-{carbon,neon,opus}.md`

---

## 1. Claim-by-Claim Grounding & Discrepancy Table

Every numeric claim, register address, CAN ID, timing threshold, fault latch, BOM figure, and line citation in `p06-tk1-power-safety/evidence/dossier.md` was cross-checked directly against the primary source files at committed R22 HEAD `14990fa5`.

| ID | Dossier Location | Dossier Claim / Line Citation | Verified Ground Truth at `14990fa5` | Severity & Required Manuscript Action |
|---|---|---|---|---|
| **P06-D01** | `dossier.md:5-6, 248-250, 253` | Describes R22 as an **"uncommitted working-tree diff (`+517/-66` lines)"** atop R21 HEAD `eaddb6e16d3379903a8d4f2dd786ea3bc3a87b` (`65` commits above `167fc7ea`), with `lowlevel/powerboard.py` at ~2,330 lines and `tests/test_powerboard_clamp.py` at ~7,500 lines. | R22 is now **committed** at HEAD **`14990fa59d98bf824002a00e6d40039211186d16`** (`fix(powerboard): queue FIFO pre-write reads, keep setup_pending read-only, and clarify intermittent OOR refusal`, `2026-12-08 19:26:31 -0500`), **`66` commits** (`git rev-list --count 167fc7ea..14990fa5` = `66`, zero merges) above `167fc7ea797dfa9ff0da4bd24c9c9eb73943a87b`. File lengths at `14990fa5`: `lowlevel/powerboard.py` = **`2,351` lines**, `tests/test_powerboard_clamp.py` = **`7,930` lines**. | **Major (Provenance Sync).** Cite committed SHA `14990fa5` (`66` commits above `167fc7ea`), never "uncommitted working-tree diff" or `eaddb6e1` as final HEAD. |
| **P06-D02** | `dossier.md:179-240, 260, 287` | All `lowlevel/powerboard.py` line numbers in Sections 3–4 were indexed against `eaddb6e1` (`2,330` lines). | Commit `14990fa5` inserted `from collections import deque` at `lowlevel/powerboard.py:21`, shifting **every line from `:21` to `:1700` by `+1`** and **every line inside `Monitor` (`:1701` to EOF) by `+1` to `+21` lines** (exact remapping table provided in Section 2.2 below). Similarly, `test_monitor_r21_survivor_mutant_killers` in `tests/test_powerboard_clamp.py` moved from `:7217-7496` (10 sub-cases) to **`:7224-7590` (13 sub-cases)**, and `test_monitor_r22_fifo_readback_stall_and_intermittent_oor_fixes` sits at **`:7592-7926`**. | **Major (Line-Number Accuracy).** Use the `14990fa5` line table in Section 2.2 whenever citing line numbers in prose, tables, or code listings. |
| **P06-D03** | `dossier.md:382` | States `tests/test_safety_boundary.py:1-58` fails if anything outside **`{lowlevel/robot.py, lowlevel/safety.py, sysid/bench.py}`** touches `RobotIO`, `._io`, or `rs.control(`. | `tests/test_safety_boundary.py:14, 22` defines `ALLOWED = {"lowlevel/robot.py", "lowlevel/safety.py", "sysid/bench.py"}` **and** explicitly exempts **`sim/actuator.py`** at line `22` (`if relative in ALLOWED or relative == "sim/actuator.py": continue`), because the virtual RobStride plant parses/handles `rs.control` frames in simulation (`tests/` itself is scanned separately via `ROOT.rglob("*.py")` excluding `tests/`). | **Moderate (Accuracy).** State the four-file non-test boundary `{lowlevel/robot.py, lowlevel/safety.py, sysid/bench.py, sim/actuator.py}` (noting `sim/actuator.py` is the simulated actuator responder, not a hardware command issuer). |
| **P06-D04** | `dossier.md:128` vs `dossier.md:377` | `:128` states `NORM_SLACK = 0.05` on $\|q\|^2 \in [0.95, 1.05]$, while `:377` summarizes `imu_valid()` (`lowlevel/safety.py:234-245`) as checking **"unit norm `< 0.1`"**, without noting the squared-vs-unsquared norm difference. | The two layers enforce **different algebraic norms**: `lowlevel/imu.py:30, 93` (`Parser.feed`) rejects **squared norm** $\|q\|_2^2 - 1 = |w^2+x^2+y^2+z^2 - 1.0| > 0.05$ ($\|q\|_2 \in [\sqrt{0.95}, \sqrt{1.05}] \approx [0.9747, 1.0247]$), whereas `lowlevel/safety.py:242-243` (`imu_valid`) checks **unsquared Euclidean norm** $|\sqrt{w^2+x^2+y^2+z^2} - 1.0| < 0.1$ ($\|q\|_2 \in (0.9, 1.1)$, i.e., $\|q\|_2^2 \in (0.81, 1.21)$). | **Moderate (Mathematical Precision).** Write the two predicates with exact norm notation: parser gate $\lvert \|q\|_2^2 - 1 \rvert \le 0.05$ (`lowlevel/imu.py:93`) and supervisor gate $\lvert \|q\|_2 - 1 \rvert < 0.1$ (`lowlevel/safety.py:243`, which protects `SimRobot` / mock paths that bypass `Parser.feed`). |
| **P06-D05** | `dossier.md:354` | Cites `config/tk1-daemon.service:1-34` with `TimeoutStopSec=45` (`6 s` stand-down + `2 s` control thread join + `5 s`/`30 s` log flush = `43 s` worst case). | Verified in `config/tk1-daemon.service:21-26` (`TimeoutStopSec=45`), **but** note a minor residual docstring drift in `lowlevel/daemon.py:54-56` (`STAND_DOWN_CAP = 6.0` comment still says `"the unit file allows 15 s for the stop"` from before `TimeoutStopSec` was raised to `45 s`). | **Minor (Footnote / Caveat).** Trust `config/tk1-daemon.service:26` (`45 s`); do not copy the stale `15 s` comment from `lowlevel/daemon.py:55`. |
| **P06-D06** | `dossier.md:247-249` vs R21 Council Reports | States R21 (`eaddb6e1`) is `65` commits above `167fc7ea`, while R21 council reports quoted `57` (Carbon), `64` (Opus), and `65` (Neon). | Verified directly via `git rev-list --count`: `167fc7ea..eaddb6e1` has **`65` commits** (zero merges), and `167fc7ea..14990fa5` has **`66` commits** (`54 files changed, 19,438 insertions(+), 3,898 deletions(-)`). Carbon R21's `57` and Opus R21's `64` were off-by-window counts in earlier council prose. | **Minor (Audit Hygiene).** Use the exact `git rev-list --count` value: **`66` commits** (`54` files, `+19,438/-3,898`) for `167fc7ea..14990fa5`. |
| **P06-D07** | `dossier.md:281-349` (`lowlevel/safety.py`) | Cites `lowlevel/safety.py` (`930` lines) on `tk1-power-bom-docs-r22`, without noting parallel-branch additions on `tk1-sim-kinebench-ios-r20/r21` (`1,006` lines). | Because `tk1-power-bom-docs-r22` (`14990fa5`) and `tk1-sim-kinebench-ios-r20/r21` (`a48b3d02` / `96587d73`) branched independently from `167fc7ea`, each carries distinct supervisor extensions awaiting final branch integration: `r22` adds `SafeRobot.board_block()` / `_battery_out_of_range()` (`safety.py` `930` lines; `sysid/bench.py` `1,725` lines, **23** CLI actions including `power-key-cycled`), whereas `r20/r21` adds `SafeRobot.check_diverged()`, `sensor_age_valid()`, `max_sensor_age = 0.02`, `divergence_rad = 0.5`, and `divergence_grace = 0.08` (`safety.py` `1,006` lines; `sysid/bench.py` `1,467` lines, **22** CLI actions). | **Moderate (Cross-Paper Consistency with Paper 07).** Explicitly note the branch anchor (`14990fa5` for Paper 06; `96587d73` for Paper 07) if cross-referencing `check_diverged` or `sensor_age_valid` between Papers 06 and 07, and never mix pre-merge line numbers from the two branches. |
| **P06-D08** | `dossier.md:441` (`R3-1` `xfail`) | Correctly states **"right-leg single-support carrying 0.5 kg in left hand puts `13.28 N·m` cyclic (`18.78 N·m` static × √0.5) on `right_hip_roll` vs RS03 `13.00 N·m` standstill rating"**. | **100% physically and algebraically verified** in `tools/torque_check.py:98-105, 256-259, 274-275` and `tests/test_arm_poses.py:56-65`! Note for cross-paper alignment: `tools/torque_check.py:238-240, 275` folds bilateral pairs `(left_*, right_*)` into a single summary row keyed `left_hip_roll` (`worst["left_hip_roll"]`), which caused Paper 07's dossier (`p07/evidence/dossier.md:548`) and outline (`outline_opus.json:48, 155, 325`) to misstate `left_hip_roll` as the physically loaded joint. Paper 06's dossier got the physics right (`right_hip_roll` = `RL2`, the stance hip); preserve Paper 06's exact wording and mention that `torque_check.py` prints the bilateral pair under `left_hip_roll`. | **Important (Cross-Paper Alignment).** Keep `right_hip_roll` (`RL2`) as the physically loaded stance joint and note the bilateral table-keying convention so Papers 06 and 07 never contradict each other. |
| **P06-D09** | `dossier.md:72, 165-166` | States `sysid.bench set_zero()` (`sysid/bench.py:104-143`) writes `ZERO_STA=1`, `CAN_TIMEOUT=0`, `SET_ZERO`, `SAVE`, waits `100 ms` (`SAVE_SETTLE`), and verifies `abs(after) <= 0.01 rad` (`ZERO_TOLERANCE`) and `zero_sta == 1`. | Verified in `sysid/bench.py:63-70, 104-143` (identical line numbers on both `r22` and `r20/r21`). Add one subtle nuance: `set_zero()` spaces the four write/command frames by `ZERO_GAP = 0.005 s` (`5 ms`, `:63, 131`) **and** refuses to send any write unless the actuator first answers both `rs.stop()` (`answered()`, `:117-119`) and a pre-write `read_parameter(..., MECH_POS)` (`:120-122`), preventing blind writes to an unpowered or mistyped node (`TKC-2`). | **Minor (Enrichment).** Include the two-step pre-write liveness handshake (`STOP` reply + `0x7019` pre-read) alongside the post-`SAVE` readback verification. |

### Verified Sound Without Discrepancy (High-Value Confirmations)
- **Dual-Path E-Stop Timing & Hardware Envelope:** `FRM01` mode 4 (`0.3 s` off-delay) vs `RESISTOR_HOT` (`75 °C` NO KSD301 $\to$ `2.0 s` controlled-stop window via `lowlevel/safety.py:39, 559-577`), `168 ms` nominal worst-case software detection-to-damping latency (`50 ms` debounce + `100 ms` bridge silence + `2×4 ms` control ticks + `10 ms` board poll), leaving `132 ms` margin inside `300 ms` (`docs/plan.md:196`, `lowlevel/firmware/imu_bridge/debounce.h:20`, `lowlevel/imu.py:24`).
- **Regenerative Energy Budget:** Worst-case `21.88 kg` collapse (`Δh = 0.4 m` $\implies$ `86 J` gravitational + `10 J` kinetic = `96 J`, `< 100 J`), dynamic braking into `TE Connectivity HS100 10 Ω` (`100 W` continuous, **`4.6×` single-pulse overload rating = `460 J` over `5 s`**, `230 W` peak at `48 V`), `P01` chassis mount (`0.40 kg`, `~360 J/K` thermal capacity $\implies < 0.3 K$ rise per stop, `~17 K` in an unmounted `70 g` fault fault-case), and `NXP BUK9Y19-100E` (`100 V`, `19 mΩ`) low-side switch (`docs/plan.md:205`).
- **CAN Bus Utilization & Locking:** `can1`/`can2` (`6` leg joints each at `250 Hz` TX+RX = `3,000 frames/s` $\approx 39\%$ of `1 Mbit/s`), `can3`/`can4` (`5` arm joints each = `2,500 frames/s` $\approx 33\%`, plus `~30 frames/s` power-board traffic on `can4`), `txqueuelen = 10` (`4 ms` stale cap on `6`-joint leg bus), `restart-ms = 100` (`config/80-can.network:7-8`), non-blocking `fcntl.flock(LOCK_EX | LOCK_NB)` on `/run/lock/tk1-actuators.lock` (`0o600` inside `0o700 /run/tk1` when writable, fallback `/tmp/tk1-<uid>`, rejecting symlinks via `O_NOFOLLOW` + `fstat`, `lowlevel/bus.py:35-103`).
- **Pinned Vendor Protocols & Firmware:** RobStride CAN 2.0B (`29`-bit extended IDs `(comm_type << 24) | (extra_u16 << 8) | target_id`, big-endian operation-control 16-bit fields vs little-endian `Type.READ_PARAM`/`WRITE_PARAM`, `lowlevel/robstride.py:18-41, 149-290`), Unitree G1 Power Board V1.3 (`0x0700AAFD` TX / `0x07FDAA00` RX, CRC-16/MODBUS on `Type.CONTROL` bytes `0..5`, `lowlevel/powerboard.py:131-252`), Feetech STS3215 (`1 Mbaud` half-duplex UART `0xFF 0xFF`, `SIGN_BIT = 15`, `STEPS_PER_REV = 4096`, `lowlevel/feetech.py:21-198`), and Arduino Nano Every `imu_bridge` (`ATmega4809`, `921,600 baud`, `13-byte` `0xAA 0x55` frames with `XOR ^ 0x5A` checksum, `BNO085` GAME_ROTATION_VECTOR + GYROSCOPE_CALIBRATED at `4,000 µs` = `250 Hz`, `lowlevel/firmware/imu_bridge/imu_bridge.ino:1-226`).
- **BOM Pricing & Contingencies:** Planned build **`$9,496`** (`$9,500` rounded) across Orders 1–5 (`$961 + $4,693 + $885 + $2,572 + $385`) and **`$13,028`** (`$13,030` rounded) with `$3,532` (`$3,530` rounded) explicit contingency across C1, C4b, P02/L01 structural reserve, spare RS03/RS02/board, and 15% shipping/tax (`docs/bom.md:277-302`, `docs/plan.md:382-406`).

---

## 2. Fresh-Commit Delta Sync (`eaddb6e1` $\to$ `14990fa5`)

### 2.1 Exact Git & Verification Metadata
- **Base Commit:** `167fc7ea797dfa9ff0da4bd24c9c9eb73943a87b`
- **Previous Dossier Anchor (R21):** `eaddb6e16d3379903a8d4f2dd786ea3bc3a9c50d` (`65` commits above base)
- **New Committed R22 HEAD:** `14990fa59d98bf824002a00e6d40039211186d16` (`2026-12-08 19:26:31 -0500`, branch `audit20261207/tk1-power-bom-docs-r22`, **`66` commits** above base; clean working tree)
- **Cumulative Branch Diffstat (`167fc7ea..14990fa5`):** `54 files changed, 19,438 insertions(+), 3,898 deletions(-)`
- **R22 Commit Diffstat (`eaddb6e1..14990fa5`):** `2 files changed, 517 insertions(+), 66 deletions(-)`
  - `lowlevel/powerboard.py`: `+87 / -66` lines (`2,330` $\to$ **`2,351` lines**)
  - `tests/test_powerboard_clamp.py`: `+430 / -0` lines (`7,500` $\to$ **`7,930` lines**)
- **Author-Verified R22 Gate Results (per R22 commit & audit kickoff):**
  - **`738 passed, 3 xfailed`** (`strict=True` on all 3 `xfail`s)
  - **`12/12` surgical mutants killed** across `Monitor` state-machine guards (`test_monitor_r21_survivor_mutant_killers`, expanded from 10 to 13 sub-assertions in `14990fa5`)
  - **`500` adversarial chaos seeds / `125,000` simulated control ticks** (`250` ticks/seed across random brownouts, hovering `50.25–53.0 V` spikes, `BusError` bursts, stale/reordered CAN `READ_PARAM` replies, and dual-`poll()` ticks) with zero invariant violations

### 2.2 Exact Line-Number Remapping Table for `lowlevel/powerboard.py` at `14990fa5`
Use these exact line ranges in Paper 06 (replacing the pre-commit R21 numbers in `dossier.md`):

| Symbol / Construct in `lowlevel/powerboard.py` | Stale Dossier Line(s) (`eaddb6e1`) | Verified Line(s) (`14990fa5`) |
|---|---|---|
| Module constants `VOLTS_ORDER`, `DEFAULT_KEY_CYCLE_STATE`, `KEY_CYCLE_MIN_SILENCE`, `READ_REPLY_TIMEOUT` | `:34-44, 45, 61-62, 63` | **`:35-45, 46, 62-63, 64`** |
| `FULL_CHARGE`, `DUMP_START`, `DUMP_END`, `SUPPLY_LOWEST_TRIP`, `BENCH_MAX_INPUT` | `:75, 77-85` | **`:76, 78-86`** |
| `TX_ID`/`RX_ID`, `Type`, `Param`, `FAULTS` | `:130-167` | **`:131-168`** |
| `control()`, `query_status()`, `query_branch_currents()`, `auto_report()`, `write_param()`, `read_param()` | `:184-224` | **`:185-225`** |
| `_decode_param_reply()`, `Param` decoders, `parse_param()`, `parse()` | `:254-361` | **`:255-362`** |
| `discharge_setting()`, `clamp_test()`, `overcurrent_test()` | `:364-390, 486-525, 532-568` | **`:365-391, 487-526, 533-569`** |
| `CLAMP_TOLERANCE`, `CLAMP_NEEDS_KEY_CYCLE`, `REMOTE_NEEDS_KEY_CYCLE`, `TRIP_NEEDS_KEY_CYCLE` | `:655-663` | **`:656-664`** |
| Key-cycle persistence (`_MAX_STATE_BYTES` through `acknowledge_key_cycle`) | `:708-1372` (`:750`) | **`:709-1373` (`:751`)** |
| `configure()` | `:1441-1506` | **`:1442-1507`** |
| `QUERY_EVERY`, `VERIFY_EVERY`, `BENCH_CONFIRM_*`, `BENCH_OVERVOLT_*` | `:1509-1539` | **`:1510-1540`** |
| `class Monitor` (full definition) | `:1559-2304` | **`:1560-2325`** |
| `Monitor._PendingRead` (`param`, `sent_at`, `target`, `written`) | *(single-slot `_pending_reads: dict`)* | **`:1567-1573` (`_pending_reads: dict[int, deque[_PendingRead]]`, `:1628`)** |
| `Monitor._expire_reads()`, `Monitor.setup_pending` (`@property`, pure read-only) | `:1701-1725` | **`:1701-1719`, `:1720-1738`** |
| `Monitor._sustained_bench_overvoltage()`, `_confirm_hover_timed_out()`, `_awaiting_bench_confirm()` | `:1769-1804` | **`:1789-1824`** |
| `Monitor._latch_sustained_bench_overvoltage()`, `_latch_bench_hover_timeout()` | `:1818-1854` | **`:1838-1874`** |
| `Monitor.poll()` | `:1856-2135` | **`:1876-2155`** |
| `Monitor._send_read()`, `_has_unwritten_read()`, `_read_reply()`, `_prepare_pre_write_read()` | `:2145-2218` | **`:2165-2239`** |
| `Monitor._send_bench_baseline()`, `Monitor._set_up_again()` | `:2220-2304` | **`:2241-2324`** |
| `read_status()`, `read_discharge_voltage()`, `read_setting()` | `:2306-2330` | **`:2327-2351`** |

### 2.3 Technical Delta of the Four Fixes Landed in `14990fa5`
1. **FIFO Multi-Entry Pre-Write Read Queue (`NEON-R21-1`, `lowlevel/powerboard.py:1567-1573, 1628, 2165-2239`):**
   - *Prior flaw (`eaddb6e1`):* `_pending_reads` was a `dict[int, tuple[float, float, bool]]` (one slot per parameter). When an `auto_report` / `VERIFY_EVERY` periodic read (`written=False`) was already in flight at `t0` and a brownout (`gap > SILENCE_RESEND = 0.5 s`) occurred at `t0 + 0.6 s`, `_set_up_again()` saw `p in self._pending_reads` (`(t0, target, False)`), skipped sending a fresh post-brownout pre-write `READ_PARAM(p)`, and mutated the stale pre-brownout slot to `written=True` before immediately sending `WRITE_PARAM(p)`. A delayed pre-brownout reply reporting the old intact register then satisfied `stored == target` and suppressed `key_cycle_owed` even though the board had just power-cycled back to factory defaults (`80 A` / `54.6 V` / RF on).
   - *R22 fix (`14990fa5`):* `_pending_reads` is now `dict[int, deque[_PendingRead]]` where `_PendingRead(param, sent_at, target, written)` records causality per request. `_prepare_pre_write_read()` (`:2229-2239`) pops the oldest `written=False` entry **only if `entry.sent_at >= self._last_brownout_at`**; any pre-brownout `written=False` entry remains unpromoted, and a fresh post-brownout `READ_PARAM(p)` is transmitted before `WRITE_PARAM(p)`. In `_read_reply()` (`:2177-2227`), each reply pops the oldest FIFO entry (`popleft()`) and iterates over all distinct `target` values among already-`written` entries oldest-to-newest so out-of-order/dropped replies cannot mask a real pre-write mismatch.
2. **Side-Effect-Free `Monitor.setup_pending` Property (`NEON-R21-2`, `lowlevel/powerboard.py:1720-1738`):**
   - *Prior flaw (`eaddb6e1`):* Calling `monitor.setup_pending` invoked `self._expire_reads(self._clock())`, mutating `_pending_reads`, `_readback_lost`, and `_last_query` from an observer property and advancing `self._clock()` in deterministic step tests; additionally, reading `setup_pending` before `poll()` after a CAN stall failed to block `SafeRobot.stand()` because `_last_rx` had not yet been compared against `now`.
   - *R22 fix (`14990fa5`):* `setup_pending` is now strictly read-only (`O(1)` inspection, zero state mutation), checking live non-expired `_PendingRead` entries (`now - r.sent_at < READ_REPLY_TIMEOUT`), `_re_setup_owed`, `_awaiting_bench_confirm(now)`, and live post-setup silence (`_setup_verified and _last_rx > -inf and (now - _last_rx) > SILENCE_RESEND`). Three new mutant-killer assertions (`M08`, `M22`, `M13`) were added to `test_monitor_r21_survivor_mutant_killers` (`tests/test_powerboard_clamp.py:7500-7590`).
3. **Post-Write `BusError` Retry Ordering (`CARBON-R21-1`, `lowlevel/powerboard.py:2241-2324`):**
   - *Prior flaw (`eaddb6e1`):* In `_send_bench_baseline()` and `_set_up_again()`, `self._pending_reads[p] = (now, target, True)` was recorded *before* `self._bus.send(write_param(p, raw))`. If `SocketCanBus.send()` raised `BusError` (`ENOBUFS`) on the `WRITE_PARAM` frame itself after the pre-write `READ_PARAM` succeeded, `_pending_reads` was poisoned with `written=True` for `1.0 s`; on the next `4 ms` tick, the board's reply to the pre-write read reported the factory value (`!= target`), falsely latching `key_cycle_owed` (`POWER_BOARD_KEY_CYCLE_OWED`) even though **zero `WRITE_PARAM` frames ever reached the CAN bus**.
   - *R22 fix (`14990fa5`):* Both `_send_bench_baseline()` (`:2249-2258`) and `_set_up_again()` (`:2291-2300`) now append `_PendingRead(..., written=False)` when sending the pre-write `READ_PARAM`, execute `self._bus.send(frame)` for the `WRITE_PARAM` first, and mutate `pending.written = True` **only after `send(write_param)` returns without raising `BusError`**.
4. **Accurate Intermittent Out-of-Range `configure()` Refusal Diagnostics (`OPUS-R21-1`, `lowlevel/powerboard.py:1463-1495`):**
   - *Prior flaw (`eaddb6e1`):* When an initial status frame was out-of-range (`50.8 V`) and a subsequent sample dropped back to `48.0 V`, `configure()` interpolated `setup.input_volts` (`48.0 V is outside 44..50.25 V`), producing a self-contradictory operator diagnostic.
   - *R22 fix (`14990fa5`):* `configure()` records `oor_sample = status.input_volts` at the exact out-of-range sample (`:1466`) and formats a branch-specific message (`saw 50.80 V during setup (latest 48.00 V), outside 44..50.25 V` when `latest != oor_sample`, `:1482-1492`).

---

## 3. Adversarial Counterexamples & Edge Cases Worth Highlighting

Highlighting the following six verified mechanisms will make Paper 06 resilient to tough systems, embedded-CAN, and formal-methods reviewers:

1. **Sequence-ID-Free CAN `READ_PARAM` Ambiguity and Oldest-to-Newest Target Reconciliation (`lowlevel/powerboard.py:137, 224-225, 255-268, 2177-2227`):**
   - Unlike CANopen SDO segmented transfers or sequence-numbered RPCs, the Unitree G1 V1.3 `Type.READ_PARAM` (`0x0700AAFD` / `0x07FDAA00`) carries only `(param_u16, value_bytes)` with **zero transaction or sequence ID**. If a CAN glitch drops reply #1 while request #2 (with a different target, e.g., `BENCH` `45.0 V` vs fallback `PACK` `54.6 V`) is issued within `< 1.0 s` (`READ_REPLY_TIMEOUT`), the single surviving reply pops slot #1 (`popleft()`). Had `_read_reply()` checked only the popped slot's target, a real register transition on slot #2 would go uninspected while slot #2 later expired silently. Iterating over all distinct `written=True` targets in FIFO order (`:2188-2208`) guarantees any genuine transition triggers `_note_key_cycle_if_needed`, while the unmatched leftover slot still expires honestly at `+1.0 s` into `readback_lost`.
2. **Dual-`poll()` Execution per 250 Hz Tick & Zero-`gap` SocketCAN Batch Immunity (`lowlevel/real.py:291-297`, `lowlevel/safety.py:553, 560`, `lowlevel/powerboard.py:1886-1953`):**
   - Every `4 ms` tick of `SafeRobot.command()` invokes `self._io.motor_power()` (`:553`) and `self._io.battery()` (`:560`), both of which call `self._power.poll()` (`lowlevel/real.py:292, 296`). Thus `Monitor.poll()` executes **500 times/s (`2×` per `4 ms` tick)** in production. Moreover, because `SocketCanBus.receive()` (`RECEIVE_MAX = 256`, `lowlevel/powerboard.py:1541`) delivers frames without hardware timestamps, `Monitor.poll()` assigns a single host `now = self._clock()` across all frames drained in one call. For frames `1..255` in a post-stall kernel backlog burst, `gap = now - self._last_rx == 0.0`. Because `_bench_overvolt_seconds` only accumulates when `0.0 < gap <= SILENCE_RESEND` (`:1946`) and `_confirm_low_since` compares `now - _confirm_low_since >= 0.80` (`:1927`), a queued burst of 256 stale frames drained in one call can **never** compress `0.80 s` confirmation or `1.60 s` cumulative overvoltage into a single tick.
3. **Unpowered Key-Out SocketCAN TX Queue Retention (`8 <= txqueuelen = 10`, `config/80-can.network:7`, `lowlevel/powerboard.py:1442-1507`):**
   - Starting `tk1-daemon` on `PowerSource.PACK` while the XT90-S key is physically out transmits exactly **`8` CAN frames** onto `can4`: `1` initial `query_status()` (`RealRobot.open`) + `3` pre-write `read_param()` calls + `4` `_setup_frames` (`3` `write_param` + `1` `auto_report(True)`). Because `8 <= txqueuelen = 10`, the Linux CAN controller buffers all `8` unacknowledged frames in hardware/kernel TX FIFO **without raising `ENOBUFS`**, returning `PowerSetupResult(answered=False, lost_readbacks=())` while arming `Monitor(_setup_verified=False, _re_setup_owed=True)`. When the operator subsequently inserts the XT90-S key and the board's CAN transceiver begins ACKing, those `8` buffered frames flush onto the bus ahead of `Monitor.poll()`'s first `gap = +inf` re-setup read. On `PACK` this is benign because key-in is itself a physical cold boot (and `Monitor` immediately re-verifies on the first status frame), whereas on `BENCH` `configure()` refuses to transmit any `45.0 V` write unless live `Type.STATUS` frames confirm `44.0..50.25 V` first.
4. **The Volatile-`0x8001` Key-Cycle Boot-Loop Trap (`lowlevel/powerboard.py:660-664, 1264-1279`):**
   - A subtle duality links `TRIP_NEEDS_KEY_CYCLE` and register non-volatility across power-off: if physical `Param.OVERCURRENT` (`0x8001`) is **volatile** (resets to factory `80 A` on every key pull) *and* `TRIP_NEEDS_KEY_CYCLE` were kept `True`, every boot would see `before = 80 A != 20 A`, latch `key-cycle-owed`, demand a key pull, and wipe `20 A` back to `80 A` on the key pull — creating an **un-clearable infinite fault loop**! Conversely, if `0x8001` is volatile, it *must* take effect immediately in RAM on write (otherwise an `80 A`-resetting register that also required a power cycle to activate could never protect a branch at `20 A` on any boot). This explains why C1 Step 4 (`docs/build.md:278-295`) tests **both** persistence (`power-overcurrent-test` $\to$ key pull $\to$ `power-read-clamp`) **and** immediate trip timing via a switched `4.1 Ω` (`2 × 8.2 Ω` HS100 parallel, `~11.7 A` at `48 V`, `< 30 ms` board cut vs `333–500 ms` UT210E clamp-meter refresh).
5. **Why IEC 60204-1 Stop Category 1 Beats Stop Category 0 for Low-Gear-Ratio Quasi-Direct-Drive Humanoids (`docs/plan.md:191-208`, `lowlevel/safety.py:39, 559-577`):**
   - Industrial safety reviewers frequently ask why an E-stop does not cut `48 V` VMbus instantaneously (`Stop Category 0`). On `tk1`'s backdrivable `7.75:1–10:1` planetary actuators (`RS03`/`RS06`/`RS02`/`RS00`), an instantaneous `Stop Category 0` cut during stance removes phase damping and collapses `21.88 kg` freely from `Δh ≈ 0.4 m` (`96 J`), risking pinch/impact injury and mechanical shock, whereas holding `Stop Category 1` pure joint damping (`kp = 0, kd = joint.kd, tau_ff = 0`) for `300 ms` (`FRM01` hardware timer) dissipates kinetic energy through the windings + `HS100` brake clamp before the hardware relay severs the power board's Enable/E-Stop input unconditionally. Simultaneously, a runaway `BUK9Y19-100E` clamp MOSFET (`75 °C` KSD301 `RESISTOR_HOT`) cannot wait for a human: the bridge triggers a `2.0 s` controlled stop and commands `powerboard.control(motor_power=False)` over `can4`, opening the board's upstream solid-state branch switches even on battery power (`R4-PW-1`).
6. **Multi-Family Oracle Orthogonality Lesson (`NEON-R21-1` vs Carbon R21's 3,100-Seed Fuzzer):**
   - In Round 21, Carbon's 3,100-seed state-machine fuzzer (`0/3,100` failures) checked *internal consistency of transmitted reads upon reply/expiry*, whereas Neon's 200-seed fuzzer (`39/200` failures) asserted the *external causal-temporal invariant* that every `WRITE_PARAM(p)` frame on the CAN wire is preceded by a `READ_PARAM(p)` issued strictly after the latest bus brownout. Including a 1-paragraph discussion of this oracle-design contrast directly bridges Paper 06 to Paper 01's cross-family verification thesis.

---

## 4. BibTeX / Citation-F1 Cross-Check

### 4.1 Audit of Existing Repository `.bib` Files Relevant to Paper 06
`vol2-tk1-humanoid/p06-tk1-power-safety/literature/` currently has no local `.bib` file yet; Paper 06 will draw from shared cluster `.bib` files (`_design_system/lit_deep_subsystems.bib`, `paper2-total-kinematics/literature/lit_openrobots.bib`, `paper2-total-kinematics/literature/lit_simverify.bib`, `paper3-robotics-builds/literature/lit_cps.bib`, `paper1-blind-council-scaling/literature/lit_verification.bib`). Cross-checking all 8 repository `.bib` files revealed **four concrete BibTeX hazards** Neon must avoid when assembling `p06`'s bibliography:

1. **Duplicate Keys Across `.bib` Files (BibTeX `Repeated entry` Error if Both Loaded):**
   - `katz2019minicheetah` appears in **both** `_design_system/lit_deep_subsystems.bib:69` and `paper2-total-kinematics/literature/lit_openrobots.bib:69`.
   - `shaw2023leaphand` appears in **three** files (`lit_deep_subsystems.bib:103`, `lit_openrobots.bib:107`, `lit_printable.bib:114`).
   - `serebryany2012asan` appears in **both** `lit_deep_subsystems.bib:205` and `lit_simverify.bib:105`.
   - `mckeeman1998differential` appears in **three** files (`lit_simverify.bib:115`, `lit_cps.bib:97`, `lit_verification.bib:55`).
   - `afzal2020challenges` appears in **both** `lit_simverify.bib:126` and `lit_cps.bib:131`.
   - *Action:* Build a single deduplicated `references.bib` per paper (or load disjoint `.bib` files) so `tectonic`/`bibtex` emits zero duplicate-entry warnings.
2. **Split-Key Aliasing (Same Work Under Two Keys — Double-Bibliography Risk):**
   - Solo 8 / Open Dynamic Robot Initiative (Grimminger et al., 2020) is keyed `grimminger2020solo` in `lit_openrobots.bib:53` and `grimminger2020open` in `lit_printable.bib:90`. Standardize on one key (`grimminger2020solo`).
   - VDI 2230 (2015) is keyed `vdi2015vdi2230` in `lit_deep_subsystems.bib:11` and `vdi2230_2015` in `lit_simverify.bib:91`. Standardize on `vdi2015vdi2230`.
3. **Corrupted Metadata in Shared Open-Hardware Entries (Do NOT Copy Unfixed):**
   - `lapeyre2014poppy` (`lit_openrobots.bib:43-51` and `lit_printable.bib:68-76`): `hal-01096338` is actually *Poppy Project: Open-Source Fabrication of 3D Printed Humanoid Robot for Science, Education and Art* by **Matthieu Lapeyre, Pierre Rouanet, Jonathan Grizou, Steve Nguyen, Fabien Depraetre, Alexandre Le Falher, and Pierre-Yves Oudeyer**, presented at **Digital Intelligence 2014 (Nantes, France)** — NOT `Lapeyre, Oudeyer, and Ly` and NOT `ICDL-EpiRob 2014, Genoa, pp. 173--174` (`lit_openrobots.bib:44-48` spliced two different papers onto `hal-01096338`).
   - `ma2017yaleopenhand` (`lit_openrobots.bib:145-155`): Lists a hallucinated third author (`Odhner, Lael U.`) on DOI `10.1109/MRA.2016.2639034`; the actual authors of the 2017 *IEEE RAM* paper (`24(1):32--40`) are solely **`Ma, Raymond R. and Dollar, Aaron M.`** (as correctly recorded in `lit_printable.bib:102-112`).
   - `zhao2023aloha` (`lit_openrobots.bib:206`): Points to `rss20/p016.pdf` (RSS 2024); RSS 2023 is **`rss19/p016.pdf`** (as in `lit_printable.bib:38`).

### 4.2 Web-Verified Canonical Citations to Add for Paper 06
To ground Paper 06's safety architecture, Stop Category 1 delayed-cut design, fault-latch taxonomy, MIT-mode QDD CAN actuation, and open-humanoid baselines in archival literature, add these verified entries (all metadata verified via primary web/publisher records):

```bibtex
@book{leveson2012safer,
  author    = {Leveson, Nancy G.},
  title     = {Engineering a Safer World: Systems Thinking Applied to Safety},
  publisher = {MIT Press},
  address   = {Cambridge, MA},
  year      = {2012},
  isbn      = {978-0-262-01662-9}
}

@article{avizienis2004dependable,
  author  = {Avi{\v{z}}ienis, Algirdas and Laprie, Jean-Claude and Randell, Brian and Landwehr, Carl},
  title   = {Basic Concepts and Taxonomy of Dependable and Secure Computing},
  journal = {IEEE Transactions on Dependable and Secure Computing},
  year    = {2004},
  volume  = {1},
  number  = {1},
  pages   = {11--33},
  doi     = {10.1109/TDSC.2004.2}
}

@techreport{iec60204_1_2016,
  author      = {{International Electrotechnical Commission}},
  title       = {{IEC 60204-1:2016} Safety of Machinery --- Electrical Equipment of Machines --- {Part 1}: General Requirements},
  institution = {International Electrotechnical Commission},
  address     = {Geneva, Switzerland},
  type        = {Standard},
  edition     = {6.0},
  year        = {2016},
  note        = {Defines Stop Category 0 (uncontrolled immediate power removal) and Stop Category 1 (controlled stop with power maintained for braking, followed by power removal)}
}

@techreport{iso13849_1_2023,
  author      = {{International Organization for Standardization}},
  title       = {{ISO 13849-1:2023} Safety of Machinery --- Safety-Related Parts of Control Systems --- {Part 1}: General Principles for Design},
  institution = {International Organization for Standardization},
  address     = {Geneva, Switzerland},
  type        = {Standard},
  edition     = {4},
  year        = {2023}
}

@techreport{iso11898_1_2015,
  author      = {{International Organization for Standardization}},
  title       = {{ISO 11898-1:2015} Road Vehicles --- Controller Area Network ({CAN}) --- {Part 1}: Data Link Layer and Physical Signalling},
  institution = {International Organization for Standardization},
  address     = {Geneva, Switzerland},
  type        = {Standard},
  year        = {2015}
}
```
*(Pair these with existing verified entries `katz2019minicheetah` for MIT-mode QDD operation-control CAN framing `kp(q*-q)+kd(qd*-qd)+tau_ff`, `grimminger2020solo` for ODRI's open torque-controlled power/communication board baseline, `liao2025berkeleyhumanoid`, `chi2025berkeleyhumanoidlite`, `shi2025toddlerbot`, `jia2016mutation` for mutation-score adequacy, and `claessen2000quickcheck` / `mckeeman1998differential` for property-based/stateful chaos fuzzing.)*

---

## 5. Hardware-Honesty & Scope Check

Neon's manuscript MUST maintain 100% surgical precision on every pre-hardware boundary:

1. **Zero Physical Hardware Built Yet:** State explicitly in the Abstract, Section 1, and Threats to Validity that **zero physical `tk1` parts, actuators, power boards, batteries, shunt clamps, or PCBs have been ordered, printed, machined, wired, or energized yet** (`docs/plan.md:19-21`, `docs/bom.md:1-6`). Every empirical result in Paper 06 (`738 passed / 3 strict xfail`, `12/12` surgical mutants killed, `500` chaos seeds / `125,000` ticks, `0.00 ms` loop-cadence jitter test, CAD/STEP bolt-circle checks, and BOM price checks) comes from **host-side Python/C++ static analysis, synthetic `LocalBus`/mock-CAN/serial harnesses, CadQuery B-rep checks against vendor STEP files, and datasheet/manual engineering models**.
2. **Exact Enumeration of Unresolved Vendor Firmware Unknowns Held Fail-Closed for Gate `C1`:**
   - **Unitree G1 Power Board V1.3 (`can4`, `lowlevel/powerboard.py:658-664`):** Three firmware persistence/timing booleans (`CLAMP_NEEDS_KEY_CYCLE`, `REMOTE_NEEDS_KEY_CYCLE`, `TRIP_NEEDS_KEY_CYCLE`) all default to **`True`** (the conservative fail-closed polarity) until `C1` (`docs/build.md:201-320`) tests a live board on a current-limited `48 V` bench supply with `power-clamp-test`, `power-overcurrent-test` (`4.1 Ω` switched load), `power-read-clamp`, and `power-restart`.
   - **Bench Overvoltage Protection Scope (`lowlevel/powerboard.py:1535-1540`):** Explicitly note that software-polled `BENCH_OVERVOLT_V = 50.25 V` (`0.80 s` continuous / `1.60 s` cumulative leaky window $\to$ `motor_power=False`) protects **downstream actuator branches** against bench-supply mis-trimming or regen hover, while **upstream main-bus transient clamping** relies on the physical `48 V` TVS + `HS100 10 Ω / BUK9Y19-100E` hardware shunt verified in `C1`.
   - **RobStride `0x7028` (`CAN_TIMEOUT`) Watchdog Polarity/Units (`lowlevel/robot.py:55-61`, `docs/build.md:505-512`):** `CAN_TIMEOUT_UNITS = 2000` (`100 ms` at `0.05 ms/LSB` per RS02/RS03/RS06 manuals) is armed at every `SafeRobot.stand()` (`rearm_watchdogs`, `lowlevel/robot.py:216-226`) and cleared to `0` before `SAVE` in `set_zero()`, but whether all four shipped actuator firmwares (`RS03`, `RS06`, `RS02`, `EL05`) honor `0x7028` identically is gated on `C3` unplug testing on bench plate `X01`.
3. **Exact Accounting of the Three `strict=True` `xfail` Tests in `tk1-power-bom-docs-r22` (`738 passed, 3 xfailed`):**
   - **`R3-1` (`tests/test_arm_poses.py:56` — `test_every_pose_fits_standstill_and_peak_ratings`):** `right_hip_roll` (`RL2`, reported under bilateral pair key `left_hip_roll` by `tools/torque_check.py:275`) reaches **`13.28 N·m` cyclic** (`18.78 N·m` static $\times \sqrt{0.5}$) vs RS03's **`13.00 N·m`** uncooled standstill rating (`+2.2%`) when balancing on the right leg while carrying `0.5 kg` in the left hand (`0.3 kg` gives `12.91 N·m`, PASS). Guarded by companion test `test_carried_walk_exceeds_only_hip_roll_and_passes_at_300g` (`tests/test_arm_poses.py:62-75`) and gated on `C4b`'s 30-minute clamped thermal hold on the real aluminum hip bracket.
   - **`M14 #2` (`tests/test_neon_2026_12_hardware_cad.py:86` — `test_no_countersink_breaks_out_of_an_edge`):** `L08` and `L09` shin side plates have 8 `M3` flat-head countersink cones (`5.9 mm` Ø) breaking out of plate ends by **`0.275 mm`**. Companion test `test_l08_and_l09_are_the_only_countersinks_near_an_edge` (`:93-102`) prevents any new edge breakout across all other parts while holding the plate-lengthening / button-head decision for owner CAD sign-off.
   - **`M14 #5` (`tests/test_neon_2026_12_hardware_cad.py:130` — `test_the_battery_tray_takes_a_pack_up_to_47_mm_wide_with_room_for_its_straps`):** `P04` battery tray's `9` strap slots sit at `|x| = 12..18 mm` under `45 mm`-wide (`|x| <= 22.5 mm`) 6S LiPo packs, leaving `0.0 mm` strap pass-through clearance (`PACK_CLEARANCE` checks `<= 47 mm` width before floor overhang, `cad/bench.py:459-481`). Held `strict=True` until exact pack dimensions are in hand at Order 3 (`C8`).
4. **Sanitized Systemd Path Convention:** When describing `config/tk1-daemon.service` (`User=tk1`, `WorkingDirectory`), refer to `<service-user-home>/robot` rather than literal host filesystem prefixes so the manuscript passes repository path-hygiene gates cleanly.
