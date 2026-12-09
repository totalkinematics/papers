# Technical Evidence Dossier — Paper 06: Fail-Closed Humanoid Power, Actuation, and Safety Supervision

**Target Paper:** Volume 2 (`vol2-tk1-humanoid`), Paper 06 (`p06-tk1-power-safety`) — *Fail-Closed Humanoid Power, Actuation, and Safety Supervision*  
**Platform:** Total Kinematics `tk1` (1.12 m modular humanoid; 21.88 kg mass budget on legs; 22 RobStride brushless CAN actuators + 4 Feetech STS3215 TTL bus servos + Intel N100 mini PC running Ubuntu 24.04)  
**Primary Verified Snapshot:** Branch `audit20261207/tk1-power-bom-docs-r21`, commit `eaddb6e16d3379903a8d4f2dd786ea3bc3a9c50d` (65 commits above base `167fc7ea797dfa9ff0da4bd24c9c9eb73943a87b`)  
**Follow-Up Remediation Snapshot (Explicitly Scoped):** Uncommitted working-tree diff on branch `audit20261207/tk1-power-bom-docs-r22` atop `eaddb6e16d3379903a8d4f2dd786ea3bc3a9c50d` (`+517/-66` lines across `lowlevel/powerboard.py` and `tests/test_powerboard_clamp.py`, implementing the FIFO pre-write readback fix for `0x8001` / `0x8003` and closing all Round 21 council findings; **not yet committed or council-audited at dossier extraction time**).  
**Evidence Sources Verified Verbatim:** `lowlevel/{powerboard,safety,control,real,daemon,robstride,bus,robot,imu,feetech,realtime,hardware}.py`, `lowlevel/firmware/imu_bridge/{imu_bridge.ino,debounce.h,rc_input.h,reports.h}`, `spec/{robot,actuators}.py`, `sysid/bench.py`, `tools/{bom,harness,wiring,fixtures}.py`, `cad/bench.py`, `bom/{items.yaml,bom.csv}`, `config/{80-can.network,99-tk1.rules,robot.yaml,tk1-daemon.service,tk1-daemon-harness.service,tk1-timing.service}`, `docs/{build,bom,harness,fixtures,plan,software}.md`, `tests/{test_powerboard,test_powerboard_clamp,test_safety,test_safety_boundary,test_watchdog,test_brownout,test_resistor_hot,test_audit_20261207_docs,test_neon_2026_12_hardware_power,test_neon_2026_12_hardware_cad,test_actuator_interfaces,test_arm_poses}.py`, and blind council reports `reports/council-r21-tk1-power-bom-docs-{carbon,neon,opus}.md` (with Round 20 historical baseline `reports/council-r20-tk1-power-bom-docs-*.md`).

> **HARDWARE HONESTY STATEMENT (MANDATORY FOR PAPER 06):**  
> **No physical `tk1` robot hardware has been ordered, printed, machined, wired, or assembled yet.** Every numerical metric, state-machine invariant, CAD parity result, chaos-fuzz trace, and mutation kill rate documented in this dossier was obtained exclusively from static source verification, deterministic unit/integration tests, CadQuery B-rep geometry checks, MuJoCo physics simulation, and simulated CAN/fault-injection harnesses. All physical-hardware unknowns (power-board V1.3 firmware register retention and act-timing, status-frame voltage byte order and current bit-slice, branch-cut inductive transient peak, LRS-600-48 physical trimmer/LED coordinates, dump-fuse pre-charge $I^2t$ under 10 and 22 real actuators, actuator winding thermal behavior on `L03`/`L08`, and BNO085 I2C reliability) remain explicitly unmeasured and gated on commissioning steps `C1`–`C9a` (`docs/build.md` §8).

---

## 1. Exact CAN Frame IDs and Wire Protocols

### 1.1 Bus Topology and Host Configuration

The `tk1` uses a 5-channel RobStride USB-CAN hub presenting native Linux SocketCAN interfaces at `BUS_BITRATE = 1_000_000` (1 Mbit/s, `spec/robot.py:478`, `config/80-can.network`):

| SocketCAN Channel | `spec.robot` Bus # | Endpoint / Limb | Nodes & Addressing | Termination & Queue |
|---|---:|---|---|---|
| `can0` | 1 | Left leg (`LL`) or Left wheel (`LW`) | `LL1`–`LL6`: IDs `11`–`16` (or `LW1`: ID `19`) | Hub `120 Ω` DIP ON + last-tap `120 Ω`; `txqueuelen=10` (kernel default), `RestartSec=100ms` |
| `can1` | 2 | Right leg (`RL`) or Right wheel (`RW`) | `RL1`–`RL6`: IDs `21`–`26` (or `RW1`: ID `29`) | Hub `120 Ω` DIP ON + last-tap `120 Ω`; `txqueuelen=10` |
| `can2` | 3 | Left arm (`LA`) | `LA1`–`LA5`: IDs `31`–`35` | Hub `120 Ω` DIP ON + last-tap `120 Ω`; `txqueuelen=10` |
| `can3` | 4 | Right arm (`RA`) | `RA1`–`RA5`: IDs `41`–`45` | Hub `120 Ω` DIP ON + last-tap `120 Ω`; `txqueuelen=10` |
| `can4` | — | RobStride Power Board V1.3 | `POWER_ID = 0xAA`, `HOST_ID = 0xFD` | Hub `120 Ω` DIP ON + Board `120R` DIP ON (`BOOT` OFF, `SEQ0`/`SEQ1` = `00`) |

- **SocketCAN framing discipline (`lowlevel/bus.py`):** Extended 29-bit CAN 2.0B identifiers only (`0 <= can_id < 1 << 29`, `len(data) <= 8`), `receive_own_messages=False`, `RECEIVE_MAX = 256` frames per `receive()` call (bounding babbling-node latency; sets `bus.more = True` if capped), error frames counted in `SocketCanBus.error_frames` and never parsed, remote frames dropped. Keeping kernel `txqueuelen = 10` (rather than the hub manual's 100) is deliberate so an unacknowledged / unplugged limb trunk rapidly raises `BusError` (`ENOBUFS`); `RobotIO` paces arming rounds by `ARM_PACE = 0.002 s` (`lowlevel/robot.py:45`) so 6 frames per joint never overflow the 10-frame queue.
- **Exclusive hardware ownership (`lowlevel/bus.py:38-83`):** `ACTUATOR_LOCK = /run/lock/tk1-actuators.lock` is claimed via non-blocking `fcntl.flock(LOCK_EX | LOCK_NB)` before opening any CAN socket, preventing concurrent daemon and `sysid.bench` access (`ActuatorsBusy`).

---

### 1.2 RobStride Power Board V1.3 CAN Protocol (`lowlevel/powerboard.py`, `can4`)

All power-board frames use 29-bit extended CAN identifiers structured as:
$$\text{can\_id} = (\text{kind} \ll 24) \mid (\text{data2} \ll 8) \mid \text{target}$$
with `POWER_ID = 0xAA`, `HOST_ID = 0xFD`, `ON = 0xA1`, `OFF = 0xA0`, and `VOLTS_ORDER = "<H"` (`lowlevel/powerboard.py:30-34, 130-252, 2306-2330`).

#### Communication Types (`powerboard.Type`) and Exact 29-Bit Frame IDs

| `Type` Enum | Value | Direction | Exact 29-Bit CAN ID (Hex) | 8-Byte Payload Layout | Purpose / Notes |
|---|---:|---|---|---|---|
| `CONTROL` | `1` | Host $\to$ Board | `0x010000AA` | `[rail_12v, motor_power, rail_24v, restart, clear_faults, 0, 0, 0]` (`0xA1`=ON, `0xA0`=OFF) | Switch rails/branches, clear faults, restart board (`lowlevel/powerboard.py:184-196`) |
| `QUERY` (status) | `2` | Host $\to$ Board | `0x020000AA` | `00 00 00 00 00 00 00 00` | Request immediate `Type.STATUS` frame (`:199-200`) |
| `QUERY` (branches) | `2` | Host $\to$ Board | `0x020000AA` | `CA 00 00 00 00 00 00 00` | Request branch current telemetry (`:203-204`) |
| `STATUS` | `3` | Board $\to$ Host | `0x03<curr_u16>FD` (`(3<<24)\|(curr<<8)\|0xFD`) | `B0..1`: `battery_voltage*100` (`VOLTS_ORDER`), `B2..3`: `motor_voltage*100`, `B4`: `temp` (°C u8), `B5..7`: 24-bit LE fault/state word | Auto-reported at 200 Hz (default `5 ms`, `0x8004`); bits `0..14` = `FAULTS`, bit `22` = `motor_power_on` (`:2306-2330`) |
| `BRANCH_CURRENTS` | `4` | Board $\to$ Host | `0x04______` | Defined in enum (`:134`) | Branch current reply type |
| `VERSION` | `5` | Board $\to$ Host | `0x05______` | Defined in enum (`:135`) | Firmware version reply type |
| `AUTO_REPORT` | `6` | Host $\to$ Board | `0x060000AA` | `[0x01 or 0x00, 0, 0, 0, 0, 0, 0, 0]` | Enable (`1`) or disable (`0`) periodic status streaming (`:207-208`) |
| `READ_PARAM` (req) | `7` | Host $\to$ Board | `0x070000AA` | `<H` param index in `B0..1`, zero-padded (`B2..7 = 0`) | Pre-write & periodic verification parameter read (`:223-224`) |
| `READ_PARAM` (reply) | `7` | Board $\to$ Host | `0x0700AAFD` (`(7<<24)\|(0xAA<<8)\|0xFD`) | `<H` param index (`B0..1`), `00 00` (`B2..3`), `<f` or `<I` value (`B4..7`) | Loopback echoes with `(can_id & 0xFF) == 0xAA` rejected (`:254-267, 330-341`) |
| `WRITE_PARAM` | `8` | Host $\to$ Board | `0x080000AA` | `<H` param index (`B0..1`), `00 00` (`B2..3`), `<f` or `<I` value (`B4..7`) | Parameter write (`:215-220`) |

#### Power Board Parameters (`powerboard.Param`, `lowlevel/powerboard.py:141-149, 211, 241, 270-295`)

| `Param` Enum | Register Hex | Wire Format | Valid Range | Factory Default | `tk1` Runtime Target |
|---|---:|---|---|---|---|
| `REMOTE_CONTROL` | `0x6004` | `<I` (u32) | `{0, 1}` | `0` (RF enabled) | `1` (RF remote disabled) |
| `POWER_ID` | `0x6006` | `<I` (u32) | `[1, 0xFF]` | `0xAA` | `0xAA` |
| `OVERCURRENT` | `0x8001` | `<f` (f32) | `[10.0, 80.0]` A | `80.0` A | `20.0` A (`stand`), `40.0` A (`legs`/`wheels`); C1 test: `10.0` A |
| `DISCHARGE_VOLTAGE` | `0x8003` | `<f` (f32) | `[15.0, 70.0]` V | `60.0` V / `58.0` V* | `50.4` V (`PACK`), `48.0` V (`BENCH`); C1 test: `45.0` V |
| `REPORT_INTERVAL` | `0x8004` | `<f` (f32) | `> 0.0` s | `5 ms` (range `5 ms..2 s`) | Left at factory `5 ms` (~200 Hz) |

*\*Note: V1.3 documentation/tests cite `60.0 V` in factory-reset brownout models and `58 V` as board default in `docs/build.md` C1 outcome (b); exact physical factory default is verified at C1.*

#### Power Board 15-Bit Fault Mask (`powerboard.FAULTS`, `lowlevel/powerboard.py:151-167`)

Decoded from little-endian `data[5:8]` of `Type.STATUS`:
- Bit 0: `"power chip overcurrent"` | Bit 1: `"power chip overtemperature"` | Bit 2: `"board overtemperature"`
- Bit 3: `"sampled overcurrent"` | Bit 4: `"input overvoltage"` | Bit 5: `"input undervoltage"`
- Bit 6: `"motor bus overvoltage"` | Bit 7: `"motor bus undervoltage"` | Bit 8: `"24 V overvoltage"`
- Bit 9: `"24 V undervoltage"` | Bit 10: `"12 V overvoltage"` | Bit 11: `"12 V undervoltage"`
- Bit 12: `"branch overcurrent"` | Bit 13: `"current sensor fault"` | Bit 14: `"soft start fault"`
- Bit 22: `motor_power_on` (`bool(fault_bits & (1 << 22))`)

#### Explicit V1.3 Manual Ambiguities Gated on Commissioning Step C2 (`docs/build.md:793`, `lowlevel/powerboard.py:34-44`)

1. **Status Voltage Byte Order (`VOLTS_ORDER`):** V1.3 specifies little-endian for parameters (p. 15) but omits status voltage endianness (p. 10). Auto-guessing both orders was removed after audit finding `R4-PW-3` showed every bench voltage parsed plausibly in both orders while a high-byte-first board misread 16 narrow pack bands (`38.56–38.67 V` decoded as `41–69 V`, silently clearing the low-battery latch). With fixed `VOLTS_ORDER = "<H"`, a swapped `48.0 V` (`0x12C0` vs `0xC012`) reads `491.7 V` (outside `VOLTS_RANGE = (15.0, 70.0)`) and immediately trips fail-closed refusal pointing to C2's `power-raw` log (`c0 12` = `<H`, `12 c0` = `>H`).
2. **Status Current Bit-Slice (`can_id`):** V1.3's Size header (p. 10) vs prose conflict on whether `POWER_ID` (`0xAA`) sits in bits 16–23 (`0x03AA____`, current = `can_id & 0xFFFF`), bits 0–7 (`0x03____AA`, current = `(can_id >> 8) & 0xFFFF`, current code), or an 8-bit field (`0x03__FEAA`, `(can_id >> 16) & 0xFF`). C2 inspects the raw `Type 03` `can_id` hex in `logs/power/c1_raw.csv` before C4.

---

### 1.3 RobStride Actuator CAN Protocol (`lowlevel/robstride.py`, `can0`–`can3`)

Identifier layout: `(kind << 24) | ((data2 & 0xFFFF) << 8) | (destination & 0xFF)` with `HOST_CAN_ID = 0xFD` (`spec/robot.py:479`).

#### Communication Types (`robstride.Type`)

| `Type` Enum | Value | Identifier / Payload Format | Notes |
|---|---:|---|---|
| `GET_ID` | `0` | Req: `(0<<24)\|(0xFD<<8)\|motor_id`; Reply: `dest=0xFE`, `motor_id=data2 & 0xFF` | Used by `scan()` / `detect_body()` (`lowlevel/robot.py:308-348`) |
| `CONTROL` | `1` | `(1<<24)\|(torque_u16<<8)\|motor_id`; data `>HHHH` (`pos, vel, kp, kd`) | Operation-control MIT setpoint $\tau = k_p(q^* - q) + k_d(\dot{q}^* - \dot{q}) + \tau_{\text{ff}}$ (`:147-156`) |
| `FEEDBACK` | `2` | `data2 = motor_id \| (fault_bits<<8) \| (mode<<14)`; data `>HHHH` (`pos, vel, torque, temp*10`) | `Mode`: `RESET=0`, `CALIBRATION=1`, `RUN=2`; 6 fault bits in `data2[13:8]` (`:178-210`) |
| `ENABLE` | `3` | `(3<<24)\|(0xFD<<8)\|motor_id`, 8 zero bytes | Sandwiched between two `relaxed()` (zero-torque) `CONTROL` frames (`lowlevel/robot.py:111-132`, `TKC-3`) |
| `STOP` | `4` | `(4<<24)\|(0xFD<<8)\|motor_id`, `B0=1` to clear faults; `B0..1=0x00 0xC4` for `version_request` | `version_request` reply is Type 2 with `B0..2 = 0x00 0xC4 0x56`, version in `B3..6` (`:261-273, 284-285`) |
| `SET_ZERO` | `6` | `(6<<24)\|(0xFD<<8)\|motor_id`, `B0=1` | Mechanical zeroing (`:288-289`) |
| `SET_CAN_ID` | `7` | `(7<<24)\|(((new_id<<8)\|0xFD)<<8)\|motor_id` | Reassigns actuator CAN ID (`:296-297`) |
| `READ_PARAM` | `17` | `(17<<24)\|(0xFD<<8)\|motor_id`, `<H6x` index; Reply: `data2 >> 8 != 0` raises `ReadFailed` (`TKC-9`) | Used to verify `CAN_TIMEOUT` (`0x7028`) readback before every `stand` (`:304-337`) |
| `WRITE_PARAM` | `18` | `(18<<24)\|(0xFD<<8)\|motor_id`, `<H2x` index + value (`<B`, `<I`, or `<f`) | Sets `CAN_TIMEOUT` (`0x7028`), `ZERO_STA` (`0x7029`), etc. (`:308-311`) |
| `FAULT` | `21` | `(21<<24)\|(motor_id<<8)\|0xFD`, `<II` (`fault_mask`, `warning_mask`) | Exposes overvoltage (>60 V, bit 3) and driver chip fault (bit 1) absent from Type 2 feedback (`PWR-10`, `:83-102, 226-244`) |
| `SAVE` | `22` | `(22<<24)\|(0xFD<<8)\|motor_id`, `bytes(range(1, 9))` | Persists `ZERO_STA=1` (`-π..π`) and zero (`:300-301`) |
| `ACTIVE_REPORT` | `24` | Enum value `24` (`:37`) | Active report control |

#### Key Actuator Parameters (`robstride.Param`, `lowlevel/robstride.py:40-64`)

`RUN_MODE=0x7005` (`<B`), `IQ_REF=0x7006`, `SPD_REF=0x700A`, `LIMIT_TORQUE=0x700B`, `LOC_REF=0x7016`, `LIMIT_SPD=0x7017`, `LIMIT_CUR=0x7018`, `MECH_POS=0x7019`, `IQF=0x701A`, `MECH_VEL=0x701B`, `VBUS=0x701C`, `LOC_KP=0x701E`, `CAN_TIMEOUT=0x7028` (`<I`, `20,000 ticks/s`), `ZERO_STA=0x7029` (`<B`; `0`: `0..2π` factory, `1`: `-π..π` required).

#### Joint-to-Bus / CAN ID / Actuator Allocation (`spec/robot.py:132-392`, `spec/actuators.py:135-280`)

| Bus / Channel | Joint Codes | CAN IDs | Actuator Models (Peak / Rated / Standstill N·m; Overtemp °C; CAN Scaling `τ/ω/kp/kd`) |
|---|---|---|---|
| `can0` (Bus 1) | `LL1`–`LL6` (`LW1`) | `11`–`16` (`19`) | `LL1`: RS02 (17/6/6; 135°C; 17/44/500/5); `LL2`–`LL4`: RS03 (60/20/13; 145°C; 60/20/5000/100); `LL5`: RS06 (36/11/8; 135°C; 36/50/5000/100); `LL6` & `LW1`: RS00 (14/5/3.6; 145°C; 14/33/500/5) |
| `can1` (Bus 2) | `RL1`–`RL6` (`RW1`) | `21`–`26` (`29`) | Mirror of `LL1`–`LL6` (`RL1`: RS02; `RL2`–`RL4`: RS03; `RL5`: RS06; `RL6` & `RW1`: RS00) |
| `can2` (Bus 3) | `LA1`–`LA5` | `31`–`35` | `LA1`–`LA2`: RS02 (arm limit 9 N·m); `LA3` & `LA5`: EL05 (6/1.8/1.1; 135°C; 6/50/500/5; arm limit 3 N·m); `LA4`: RS00 (arm limit 5 N·m) |
| `can3` (Bus 4) | `RA1`–`RA5` | `41`–`45` | Mirror of `LA1`–`LA5` (`RA1`–`RA2`: RS02; `RA3` & `RA5`: EL05; `RA4`: RS00) |

---

### 1.4 Companion Safety-Critical Serial Links

1. **ESP32-C3 SuperMini + Adafruit BNO085 IMU & Stop Bridge (`lowlevel/imu.py`, `lowlevel/firmware/imu_bridge/*`, `/dev/tk1-imu`, 921,600 baud, 200 Hz):**
   - **34-byte little-endian binary packet:** `AA 55 | seq u8 | flags u8 | quat (w,x,y,z) 4×f32 | gyro (x,y,z) 3×f32 | CRC-16/CCITT-FALSE u16` (`binascii.crc_hqx(body, 0xFFFF)`).
   - **Flag bits:** `0x01` = `ESTOP_FLAG` (GPIO 4, e-stop NC 1 to GND, `3.3 kΩ` pull-up + `100 nF` to GND, open/high = pressed), `0x02` = `RC_RUN_FLAG` (GPIO 5, `INPUT_PULLDOWN`, FS-iA6B Ch 5 PWM `1700..2200 µs`, `RC_STALE_US = 100_000`), `0x04` = `RESISTOR_HOT_FLAG` (GPIO 6, ST-22 cutoff 1 NC to GND, `3.3 kΩ` pull-up + `100 nF`, open/high = hot).
   - **Firmware safety invariants (`debounce.h`, `rc_input.h`, `reports.h`, `imu_bridge.ino`):**
     - `DEBOUNCE_SAMPLES = 3` (15 ms at 5 ms packet period), boot-initialized to `state = true` (pressed & hot until 3 closed samples).
     - `rcEdge` requires a preceding rising edge before completing a pulse; `rcExpire` clears `valid` past `100 ms` and forgets stuck-high `rising` past `2200 µs` to prevent 32-bit `micros()` 71.6-minute wraparound from resurrecting a dead RC input (`SN2-9`, `M8`, `R4-6`).
     - `sh2_setSensorCallback` captures both `SH2_GAME_ROTATION_VECTOR` and `SH2_GYROSCOPE_CALIBRATED` per SHTP packet; `GYRO_STALE_PERIODS = 3` (15 ms) stops packet emission if gyro is stale or after `bno.wasReset()` so the host damps rather than walking on stale angular velocity (`R4-SN-5`, `M8`).
     - Host `Parser.feed()` rejects bad CRCs, non-finite floats, and quaternions with $|w^2+x^2+y^2+z^2 - 1| > 0.05$ (`NORM_SLACK`). `SerialReader` uses `SERIAL_TIMEOUT = 0.002 s`, `QUIET = 0.1 s`, `REOPEN_SECONDS = 1.0 s`, and `config/99-tk1.rules` sets both `ID_MM_DEVICE_IGNORE=1` and `ID_MM_PORT_IGNORE=1` to block Ubuntu `ModemManager` AT-command interference.
2. **Feetech STS3215 Servo Bus (`lowlevel/feetech.py`, `/dev/tk1-servos`, 1 Mbps half-duplex TTL):**
   - Servos: `neck_pan` (ID 1), `neck_tilt` (ID 2), `left_gripper` (ID 3), `right_gripper` (ID 4).
   - Half-duplex `transact()` awaits each servo's status reply before sending the next packet (`M6`) and decodes byte-4 `ERROR_BITS` (`{0: "input voltage", 1: "angle sensor", 2: "overheat", 3: "overcurrent", 5: "overload"}`).
   - Gripper torque-limiting invariant (`ensure_gripper_limits()`): verifies/writes EEPROM `ADDR_MAX_TORQUE(16)=500` (50%), `ADDR_PROTECTION_CURRENT(28)=250` (~1.6 A), `ADDR_OVERLOAD_TORQUE(36)=25` (25%), relocks `ADDR_LOCK(55)=1`, and writes RAM `ADDR_TORQUE_LIMIT(48)=500` every open (`C10`). Any unverified gripper is forced torque-off (`ADDR_TORQUE_ENABLE(40)=0`), recorded in `servo_faults`, and never sent goals (`_pass()`).

---

## 2. Clamp, Out-of-Range (OOR), Brownout, and Key-Cycle State Machines (`lowlevel/powerboard.py`)

### 2.1 Verified Constants and Physical Thresholds

| Constant | Value | Meaning & Safety Rationale (`lowlevel/powerboard.py`) |
|---|---|---|
| `FULL_CHARGE[PACK]` / `[BENCH]` | `50.4 V` / `48.0 V` | 12S LiPo (4.2 V/cell) vs Mean Well LRS-600-48 nominal output (`:75`) |
| `DUMP_START` / `DUMP_STOP` | `+6.0 V` / `+2.0 V` | Regen dumps above `0x8003 + 6 V` (`56.4 V` pack, `54.0 V` bench); stops below `0x8003 + 2 V` (`52.4 V` / `50.0 V`) (`:77-80`) |
| `SUPPLY_LOWEST_TRIP` | `55.2 V` | LRS-600-48 latching OVP band is `55.2–64.8 V`; bench clamp `54.0 V < 55.2 V` protects PSU (`:81-82`) |
| `BENCH_MAX_INPUT` | `49.0 V` | `48.0 + 2.0 - 1.0`: above this, bench clamp is refused because a full 12S pack (`50.4 V`) would exceed the `50.0 V` dump-stop and dump continuously (`:83-85`) |
| `BENCH_SETTLED_INPUT` | `48.5 V` | Midpoint `(48.0 + 49.0)/2`: genuine 48 V PSU settles `<= 48.5 V` between braking bumps, whereas a 12S pack walking dips only into `48.5..49.0 V` (`:1536-1539`) |
| `VOLTS_RANGE` | `(15.0, 70.0)` V | Coupled by construction to `(LIMITS.battery_min, LIMITS.battery_max)` (`:43`) |
| `OVERCURRENT_RANGE` | `(10.0, 80.0)` A | Valid `0x8001` range; `OVERCURRENT_TEST = 10.0 A`, `CLAMP_TEST_FULL_CHARGE = 45.0 V`, `CLAMP_TOLERANCE = 0.05` (`:241, 470, 528, 655`) |
| `QUERY_EVERY` / `READ_REPLY_TIMEOUT` | `1.0 s` / `1.0 s` | `assert READ_REPLY_TIMEOUT <= QUERY_EVERY` (`:63, 1509-1512`) |
| `VERIFY_EVERY` | `10.0 s` | Periodic read-only probes of `0x8003`, `0x8001`, `0x6004` to catch sub-silence restarts/reversions (`:1513-1515`) |
| `BENCH_REGEN_WINDOW` | `0.8 s` | Unbroken `<= 49.0 V` needed to confirm `48.0 V` clamp; continuous `> 49.0 V` or continuous OOR needed to latch refusal (`:1516-1521`) |
| `BENCH_CONFIRM_TIMEOUT` | `2.4 s` | `3.0 * BENCH_REGEN_WINDOW`: bounded observed-status timeout for hovering/intermittent OOR (`:1522-1527`) |
| `BENCH_HIGH_WINDOW` / `BENCH_HIGH_DUTY_MIN` | `3.2 s` / `1.6 s` | `4.0×` / `2.0× BENCH_REGEN_WINDOW`: rolling 50%-duty cumulative high-voltage latch for walking-dip packs (`:1528-1535`) |
| `CLAMP_NEEDS_KEY_CYCLE` / `TRIP_NEEDS_KEY_CYCLE` | `True` / `True` | Independent conservative defaults until physical C1 clamp & `>10 A` branch-load tests prove immediate act-timing (`:657-663`) |
| `KEY_CYCLE_MIN_SILENCE` | `5.0 s` | Minimum continuous CAN silence witnessed by `witness_power_cycle()` (`--wait-cycle`, `:61-62`) |
| `DEFAULT_KEY_CYCLE_STATE` / `_MAX_STATE_BYTES` | `/var/lib/tk1/key-cycle-owed` / `16384 B` | Atomic persisted key-cycle record; backed by `StateDirectory=tk1` in all 3 systemd units (`:45, 750`) |

### 2.2 Fail-Closed `discharge_setting(source, input_volts)` Decision Table (`lowlevel/powerboard.py:364-390`)

Whenever the bench setting cannot be trusted, `discharge_setting()` **always writes the safe `50.4 V` pack setting anyway** and returns an explicit refusal string:

| `source` | Measured `input_volts` | Written `0x8003` | Refusal / Diagnostic |
|---|---|---:|---|
| `PACK` or `BENCH` | `< 15.0 V` or `> 70.0 V` (OOR) | `50.4 V` | Refused: names `lowlevel.powerboard.VOLTS_ORDER` (`'<H'`) and `sysid.bench power-raw` (C2) |
| `PACK` | `None` or `[15.0, 70.0]` V | `50.4 V` | `None` (accepted) |
| `BENCH` | `None` (no status) | `50.4 V` | Refused: cannot verify against a fitted pack; check CAN channel and `120 Ω` DIP |
| `BENCH` | `(49.0, 70.0]` V | `50.4 V` | Refused: pack fitted or PSU trimmed above 48 V |
| `BENCH` | `[15.0, 49.0]` V | `48.0 V` | `None` (accepted) |

### 2.3 Synchronous Setup (`configure`, `clamp_test`, `overcurrent_test`) Atomic Persistence & Rollback

Before sending any `WRITE_PARAM` frame, `configure()` (`:1441-1506`), `clamp_test()` (`:486-525`), and `overcurrent_test()` (`:532-568`) read current registers (`validate=False` so erased-flash `0xFFFFFFFF` / `NaN` or out-of-range values still register as provably mismatched without writing non-RFC-8259 JSON via `_record_stored()`), snapshot `key-cycle-owed`, and atomically persist any owed obligation (`mkstemp` + `flush` + `os.fsync` + `chmod 0o644` + `os.replace`) **before** touching the CAN bus:
- If `/var/lib/tk1/key-cycle-owed` is corrupt, non-regular, symlinked, or unwritable, `OSError` aborts before any hardware write (`CARBON-R8-2`).
- If `frames[0]` (`0x8003`) raises `BusError`, full snapshot rollback restores prior disk state.
- If `frames[1]` (`0x8001`) raises `BusError`, only `trip` is rolled back while `clamp` (already sent) stays persisted, and `PowerSetupFailed(write_sent=True, readback_lost=...)` propagates any lost startup readback warning.
- `RealHardware._open()` propagates `setup.lost_readbacks` into `Monitor` and wraps post-`configure` startup failures in `PowerStartupFailed(readback_lost=...)` so lost startup readbacks are never silently dropped (`lowlevel/real.py:233-253`).

### 2.4 Online `Monitor` State Machine (`lowlevel/powerboard.py:1559-2304`, R21 HEAD `eaddb6e1`)

`Monitor.poll()` runs inside every 250 Hz (4 ms) control tick via `RealHardware.battery()` and `RealHardware.motor_power()` (`lowlevel/real.py:291-297`, serialized under `Daemon.lock`).

#### A. Restart and Brownout Detection (Three Independent Triggers)
1. **Cold Silence Restart (`gap > silence`, production `3.0 s`):** Sets `_setup_owed = True`, `_restart_detected = True`, `_recheck_source = True`, clears prior `_source_refused` / overvoltage / OOR / confirm / `_baseline_sent` state so a genuine power cycle into a new source is re-evaluated cleanly (`:1878-1896`).
2. **Short Restart with `auto_report=False` (`_queried_replies >= 2`):** After `query_after = 2.2 s` of quiet, `poll()` sends `query_status()` every `QUERY_EVERY = 1.0 s` (`_awaiting_query_reply = True`). Two consecutive query-answered reports without an unsolicited auto-report prove `auto_report` turned off (e.g., 0.1–2.0 s brownout), setting `_setup_owed = True`, `_restart_detected = True`, `_baseline_sent = False`, and clearing bench confirm state (`:1897-1909`). Replies to fast confirm queries (`_awaiting_confirm_query = True`) do **not** clear `_queried_replies` (`:1906-1907`).
3. **Sub-Silence Brownout / Spontaneous Reversion (`VERIFY_EVERY = 10.0 s`):** While healthy (`not _setup_owed`, `not _reads`, `not _verify_reads`), `_send_verify_reads()` probes `(0x8003, 0x8001, 0x6004)`. Any invalid or mismatched reply (`> 0.05` tolerance for floats, `!=` for ints) sets `_setup_owed = True`, `_restart_detected = True`, and on `BENCH` arms `_need_fresh_status = True` if `now > _contact` (`:2187-2205`). `verify_blocks_setup` (`:2073`) holds setup writes while `0x8003`/`0x8001` verify probes are unexpired so stale pre-restart verify replies cannot mis-pair with pre-write reads.

#### B. Two-Stage Bench Re-Setup: Immediate Safety Baseline + Voltage Confirmation
On `PowerSource.BENCH`, a pending re-setup cannot immediately write `0x8003 = 48.0 V` because a hot-swapped 12S pack could be dipping under load; equally, it must not leave the board at factory `80.0 A` trip / RF-enabled while waiting `0.8 s`:
1. **Stage 1 — Immediate Clamp-Independent Baseline (`_send_bench_baseline()`, `:2219-2244`):** While `awaiting_confirm` is True, immediately clears `_verify_reads`, reads and writes `0x8001` (`20 A` / `40 A`), `0x6004 = 1` (RF off), and `auto_report(True)`. Sets `_baseline_sent = True` on success; on `BusError`, sets `_last_setup = now` and retries every `QUERY_EVERY = 1.0 s`.
2. **Stage 2 — Voltage Confirmation (`_awaiting_bench_confirm()`, `:1811-1822`):** Requires unbroken observed fresh in-range `<= 49.0 V` status frames across `BENCH_REGEN_WINDOW = 0.8 s` (gaps `> 0.40 s`, stale contact, OOR frames, `> 49.0 V` frames, or new restarts reset `_confirm_low_since`). Once satisfied (or once `_source_refused` latches `50.4 V`), `_set_up_again()` sends the full 4-frame setup (`0x8003`, `0x8001`, `0x6004=1`, `auto_report(True)`), increments `resetups` (and `restarts` iff `_restart_detected`), and clears `_setup_owed`.
3. **Fast Confirm Querying (`:2110-2145`):** When `auto_report=False` on `BENCH` during high-voltage tracking or confirm wait, sends `query_status()` every `BENCH_REGEN_WINDOW / 5 = 0.16 s` while `0.20 s <= age <= 0.40 s` (or `_need_fresh_status` within `0.40 s`), backing off to `QUERY_EVERY = 1.0 s` on dead buses.

#### C. Braking-Bump Rejection vs. Fitted-Pack Overvoltage State Machine (`:1778-1797, 1836-1851, 1926-1963`)
- **Continuous Latch:** In-range `battery_voltage > 49.0 V` continuously for `>= 0.80 s` (`now - _high_volts_since >= 0.80 - 1e-9`) latches `_expected_clamp = 50.4 V` and `_source_refused` ("a pack is fitted, or the supply is set above 48 V") via `discharge_setting(source, _high_volts_min)`.
- **Rolling Cumulative Latch (Walking-Dip Pack Protection):** Consecutive high frames (`prev_was_high` with `0 < gap <= 0.40 s`) append `(prev_contact, now, volts)` to `_high_intervals` pruned to `BENCH_HIGH_WINDOW = 3.2 s`. If cumulative high duration reaches `BENCH_HIGH_DUTY_MIN = 1.6 s` (50% duty), latches `50.4 V` with an explicit cumulative refusal message.
- **Braking-Bump Clear Invariants (0 False Latches on 48 V Bench):** `_high_intervals` is cleared whenever:
  1. Bus settles to `<= BENCH_SETTLED_INPUT (48.5 V)` (`:1951-1952`), OR
  2. Bus stays `<= BENCH_MAX_INPUT (49.0 V)` continuously for `>= BENCH_REGEN_WINDOW / 2 = 0.40 s` (`_live_low_since`, `:1953-1956`), OR
  3. An OOR reading occurs (`:1967`), OR
  4. A blind gap `> 0.40 s` occurs (`:1910-1916, 2013-2026`).
- **Settled-Low Confirm Reset:** Completing `>= 0.80 s` unbroken `<= 49.0 V` during pending confirm clears `_confirm_elapsed`, `_confirm_peak_high`, and `_confirm_oor_volts` (`:1960-1963`) so stale hover state cannot carry across `BusError` retries.

#### D. Out-of-Range (OOR) Confirmation and Hover-Timeout State Machine (`:1798-1810, 1853-1865, 1918-1925, 1965-2012`)
- **Transient OOR Tolerance (`< 0.80 s`):** Single or brief OOR frames (`0.0 V`, `491.7 V`) reset `_confirm_low_since`, clear `_high_intervals`, start `_oor_since = now`, and capture `_confirm_oor_volts`, surfacing an in-progress diagnostic ("confirming whether this is a transient out-of-range glitch (`< 0.8 s`) or wrong `VOLTS_ORDER`") without immediately latching.
- **Sustained OOR Latch (`>= 0.80 s`):** Continuous OOR for `>= 0.80 s` during `_setup_owed` (checked inside the frame loop so a same-batch `[OOR, 48.0 V]` cannot erase it, `:1978-1984`) latches `50.4 V` + `VOLTS_ORDER` refusal. Gaps `> 0.40 s` reset `_oor_since` so disjoint glitches do not stitch.
- **Bounded Hover Timeout (`BENCH_CONFIRM_TIMEOUT = 2.4 s`):** Once either `_confirm_peak_high` (`> 49.0 V`) or `_confirm_oor_volts` (OOR) is armed during pending `BENCH` confirm, every subsequent observed status interval with `0 < gap <= 0.40 s` adds `gap` to `_confirm_elapsed` (single stalls `> 0.40 s` do not falsely advance it). At `_confirm_elapsed >= 2.4 s`, `_latch_bench_hover_timeout()` latches safe `50.4 V` + refusal so hovering (`48.95/49.05 V`) or periodic OOR can never stall confirmation indefinitely.

#### E. Hardened Persistent Key-Cycle State File & Acknowledgement (`lowlevel/powerboard.py:708-1372`)
- `_inspect_state()` opens with `os.O_RDONLY | O_NOFOLLOW | O_NONBLOCK`; rejects symlinks (`ELOOP`), FIFOs/sockets (`EOPNOTSUPP`/`ENXIO`), non-regular files (`stat.S_ISREG`), files `> 16,384` bytes, invalid UTF-8, `NaN`/`Infinity` JSON constants (`parse_constant=_reject_json_constant`), non-dict/empty/unknown keys (only `{"clamp", "trip"}`), booleans, whitespace-only reasons, out-of-range `wanted`, and invalid `boot_id`.
- `acknowledge_key_cycle()` (`sysid.bench power-key-cycled`) validates state schema **before** calling `witness_power_cycle()`, reads back live finite in-range `0x8003` and `0x8001` (rejecting mismatches against recorded `wanted` — including volatile `0x8001` boards that revert to `80 A`, with explicit recovery guidance), and requires physical cycle evidence:
  - **24 V-powered onboard robot PC:** Linux `/proc/sys/kernel/random/boot_id` must differ from every active entry's recorded `boot_id`.
  - **Wall-powered bench PC (`--wait-cycle`):** `witness_power_cycle()` observes `>= 5.0 s` continuous board CAN silence (`probe_interval = 0.25 s`, `poll_interval = 0.05 s`, `min_silent_probes = max(2, int(min_silence // 0.5))`, process-stall gap reset past `max_poll_gap`) followed by a live `Type.STATUS` return.
  - **Corrupt regular-file recovery (`--reset-corrupt`):** `stage_corrupt_key_cycle_recovery()` replaces a corrupt regular file (refusing symlinks/non-regular/valid files) with a clean `boot_id`-stamped pending record on the 24 V-powered robot, or clears it after `--wait-cycle` silence on a wall-powered PC.

---

## 3. The FIFO Pre-Write Readback Fix (`0x8001`) and Round 21 $\to$ Round 22 Resolution

### 3.1 Exact Root Cause Discovered in Blind Council Round 21 (`NEON-R21-1`, Severity: Major)

At verified R21 HEAD `eaddb6e1` (`lowlevel/powerboard.py:1652, 2207-2233, 2267-2276`), Round 20 eliminated the redundant `_written_params` cache by introducing a single-slot guard `_prepare_pre_write_read()`:

```python
# R21 HEAD eaddb6e1 (lowlevel/powerboard.py:2207-2217)
def _prepare_pre_write_read(self, param: Param, wanted: float, now: float) -> None:
    if param in self._reads:
        return
    self.bus.send(read_param(param))
    self._reads[param] = _PendingRead(wanted=wanted, sent_at=now, written=False)
```

Both `_send_bench_baseline()` (`:2226-2232`) and `_set_up_again()` (`:2267-2275`) called `_prepare_pre_write_read()` and then **unconditionally sent `WRITE_PARAM(0x8001, 20.0)`** immediately afterward. Because `BENCH_REGEN_WINDOW = 0.8 s < READ_REPLY_TIMEOUT = 1.0 s` and neither method throttles the other on success, `< 1.0 s` handoffs occur naturally in both directions — including at production `silence = 3.0 s` with **zero `BusError`s**. If the first `READ_PARAM(0x8001)` is dropped or delayed and the board browns out to factory `0x8001 = 80.0 A` before the second write, the second write skips `READ_PARAM(0x8001)` and **overwrites `80.0 A -> 20.0 A` blind**, destroying the only software evidence that `0x8001` changed while `TRIP_NEEDS_KEY_CYCLE = True`:

| Verified Repro Variant (`reports/council-r21-tk1-power-bom-docs-neon.md:46-65`) | Parameters & Fault Injection | Observed R21 (`eaddb6e1`) Failure |
|---|---|---|
| **Variant 1** (forward handoff `baseline(10.0) -> setup(10.8)`) | `silence=3.0`, 0 `BusError`s; `10.0` read dropped; board browns out to `80.0 A` during `0.8 s` confirm | `r8001=[10.0]`, `w8001=[(10.0, 20.0), (10.8, 20.0)]`, `board_trip=20.0`, `key_cycle_owed=None`, `state_file=False`, `SafeRobot.board_block()=None` (only advisory `readback_lost` set) |
| **Variant 1B** (forward handoff + delayed pre-brownout reply) | Same as V1, but `10.0`'s pre-brownout `20.0 A` reply arrives late at `10.85` | **Total silence:** `key_cycle_owed=None`, `state_file=False`, `board_block=None`, AND **`readback_lost=None`** |
| **Variant 2** (production `silence=3.0` + `BusError` backoff) | `baseline(8.8)` drops read $\to$ board reboots to `80.0 A` at `8.9` $\to$ `setup(9.7)` at age `0.9 s < 1.0 s` | `r8001=[8.8]`, `w8001=[(8.8, 20.0), (9.7, 20.0)]`, `board_trip=20.0`, `key_cycle_owed=None`, `state_file=False`, `board_block=None` |
| **Variant 2B** (reverse handoff `setup(1.8) -> baseline(2.4)`) | `silence=0.5`, 0 `BusError`s; board reboots to `80.0 A` across `0.6 s` silence | `baseline(2.4)` skips read and writes `20.0 A` blind; `setup(3.2)` reads back `20.0 A == wanted`; `key_cycle_owed=None`, `state_file=False`, `board_block=None` |
| **Randomized BENCH Fuzzer** (Neon R21, 200 seeds) | Varying silence, dropped/delayed reads, brownouts, `BusError`s | Blind `80.0 A -> 20.0 A` overwrite without pre-write read reproduced in **39 / 200 seeds (19.5%)** |

### 3.2 Companion Round 21 Findings (`OPUS-R21-1`, `OPUS-R21-2`, `NEON-R21-2`)

1. **`OPUS-R21-1` (Minor, `lowlevel/powerboard.py:1725`):** `Monitor.setup_pending()` called `self._expire_reads(self._now())` before `poll()` drained the CAN socket. Because `SafeRobot.board_block()` calls `board_report()` without polling first (reached on `stand`, `walk`, `set_velocity`, `set_arms`), a control-loop stall $\ge 1.0\text{ s}$ after re-setup combined with an RPC call expired an already-queued factory `60 V / 80 A` reply into advisory `readback_lost`, unblocking the robot (`blocked=False, key_cycle_owed=None`). Deleting line 1725 (mutant `M14_setup_pending_no_expire`) survived all 19 monitor test suites and proved strictly safer than HEAD.
2. **`OPUS-R21-2` (Minor diagnostics, `lowlevel/powerboard.py:1863-1865`):** `_latch_bench_hover_timeout()` passed `_confirm_oor_volts` to `discharge_setting()`, blaming `VOLTS_ORDER` even when 791/800 frames read valid `48.0 V` and only 9 frames read intermittent `0.0 V`. The action (`50.4 V` + block) failed closed, but the message misdirected operators to edit a correct endianness constant.
3. **`NEON-R21-2` (Minor test gap):** Three non-equivalent OOR state-machine mutants (`M08` at `:1963`, `M22` at `:1776`, `M13` at `:1970`) survived `tests/test_powerboard_clamp.py`.

### 3.3 Exact FIFO Pre-Write Readback Fix Implemented in R22 Remediation Patch (`audit20261207/tk1-power-bom-docs-r22`, Uncommitted Diff Atop `eaddb6e1`)

*(Status: present in `tk1-power-bom-docs-r22` working tree as `+517/-66` lines across `lowlevel/powerboard.py` and `tests/test_powerboard_clamp.py`; awaiting commit and Round 22 blind council audit.)*

1. **Per-Parameter FIFO Queue (`self._reads: dict[Param, deque[_PendingRead]]`):** Replaces the single-slot dict with a `collections.deque[_PendingRead]` per parameter.
2. **Unconditional Pre-Write `READ_PARAM` (`_prepare_pre_write_read()`):** Removes `if param in self._reads: return`; **always** transmits `read_param(param)`, appends `pending = _PendingRead(wanted=wanted, sent_at=now, written=False)` to `self._reads.setdefault(param, deque())`, and returns `pending`. `_send_bench_baseline()` and `_set_up_again()` mark `pending.written = True` on the exact returned entry immediately after `WRITE_PARAM` succeeds.
3. **Fail-Safe Sequence-ID-Free FIFO Matching (`_read_reply()`):** Pops the oldest pending entry via `read = queue.popleft()` (deleting empty queues) and collects `written_reads = [entry for entry in (read, *queue) if entry.written]`. Evaluates distinct written targets oldest-to-newest (ending on the newest write) against `stored`: even if an earlier CAN `READ_PARAM` was lost (since `Type.READ_PARAM` replies carry no sequence ID), any overlapping write within `< READ_REPLY_TIMEOUT` whose target differed from `stored` still records `key_cycle_owed` and keeps `state_file` aligned with the newest written target.
4. **Left-Edge Expiry & Side-Effect-Free `setup_pending()`:** `_expire_reads()` pops all expired entries (`now - queue[0].sent_at >= READ_REPLY_TIMEOUT`) from the left via `queue.popleft()` (setting `readback_lost` for any expired `written=True` entry without clobbering newer unexpired reads). Line `self._expire_reads(self._now())` is removed from `setup_pending()` (closing `OPUS-R21-1`), which checks `any(read.written for read in queue)`.
5. **Distinct Intermittent-OOR Hover Refusal (`_latch_bench_hover_timeout()`):** Emits an explicit intermittent-telemetry refusal naming the CAN link, `120 Ω` termination, and `sysid.bench power-raw` rather than blaming `VOLTS_ORDER` (closing `OPUS-R21-2`).
6. **Regression Coverage:** Adds `test_monitor_r22_fifo_readback_stall_and_intermittent_oor_fixes` and updates R21 handoff assertions in `tests/test_powerboard_clamp.py`.

---

## 4. Verification Metrics: Council Audits, 3,100 Chaos Seeds / 1.178M Ticks, and Mutant Kill Counts

### 4.1 21-Round Blind Adversarial Council Trajectory (`167fc7ea..eaddb6e1`, 65 Commits)

Across 21 blind multi-family council rounds (Gemini 4 Carbon, Gemini 4 Neon, Claude Opus 5.5), the power/safety/BOM/docs slice evolved through 65 commits (54 files, `+18,985/-3,896` lines through `eaddb6e1`), expanding `lowlevel/powerboard.py` to 2,330 lines and `tests/test_powerboard_clamp.py` to 7,500 lines (`lowlevel/safety.py`: 930 lines; `tests/test_safety.py`: 1,933 lines).

| Round 21 Reviewer | Model Family | Score & Verdict at `eaddb6e1` | Gate 3 Isolated Pytest (`TK1_REQUIRE_CAD=1`) | Key Probes & Findings |
|---|---|---|---|---|
| **Carbon** | Gemini 4 Carbon (High) | **`10/10` — `PASS`** | 36 suites: `734 passed, 3 xfailed, 0 failed` | **3,100 chaos seeds (`1,178,000` ticks)**: 0 violations; **20/20** `Monitor` mutants killed; 100% `Monitor` branch reachability |
| **Opus** | Claude Opus 5.5 (max) | **`9/10` — `NEEDS_WORK`** | 36 suites: `683 passed, 3 xfailed, 0 failed` | 14 black-box scenarios (`A`–`N`) all fail-closed; **20/21** applied mutants killed (1 skipped, 1 survived `M14` $\to$ `OPUS-R21-1` minor; plus `OPUS-R21-2` minor) |
| **Neon** | Gemini 4 Neon | **`8/10` — `NEEDS_WORK`** | 41 suites: `749 passed, 3 strict xfailed, 0 failed, 0 skipped` | **27/32** R20 `Monitor` mutants killed (3 non-equivalent OOR survivors $\to$ `NEON-R21-2` minor); 400-seed fuzzer caught **39/200** blind `0x8001` overwrites (`NEON-R21-1` major) and **0/200** erroneous `48.0 V` pack writes; `trace` coverage `1,004/1,061` executable lines |

*(Note on Gate 3 pass counts: each blind reviewer independently selected in-scope test suites for the power/bench/safety/BOM/wiring/harness/fixtures/docs/hardware slice — 36 files for Carbon and Opus, 41 files for Neon — producing 734, 683, and 749 passed tests respectively, all with 0 failures, 0 skips, and the exact same 3 strict owner-decision `xfail`s.)*

### 4.2 All Four Isolated Verification Gates at `eaddb6e1`

1. **Gate 1 (Lint):** `ruff check --no-cache .` $\to$ `All checks passed!` (`0` errors, exit `0`, independently verified by all 3 reviewers).
2. **Gate 2 (Deterministic Generators & `X13.step` B-Rep Boolean Parity):** Running `tools.bom`, `tools.harness`, `tools.wiring`, and `tools.fixtures` in isolated `/tmp` clones produced a **`0`-byte diff** against all 7 committed artifacts (`bom/bom.csv`, `bom/items.yaml`, `docs/bom.md`, `docs/harness.md`, `docs/fixtures.md`, `docs/img/wiring.svg`, `docs/img/fixtures.png`). CadQuery boolean comparison of regenerated `cad.bench.mains_cover().solid` vs committed `cad/out/step/X13.step`:
   - Volume: `84850.616130 mm³` vs `84850.616130 mm³` (`diff = 0.000000000 mm³`)
   - Surface area: `58914.357010 mm²` (`diff = 0.000000000 mm²`)
   - Bounding box: `(-52.500, -65.500, 0.000)` to `(35.000, 65.500, 44.500)` mm; topology: `42/42` faces, `120/120` edges
   - Boolean symmetric difference volume: **`0.000000000 mm³`**.
3. **Gate 3 (`TK1_REQUIRE_CAD=1` Isolated Pytest):** `0` failed, `0` skipped, `0` xpassed, only the `3` strict owner-decision `xfail`s across all 36–41 slice suites (`683`–`749` passed).
4. **Gate 4 (Path-Leak & Cleanliness):** `0` added workstation home-directory path leaks across `git diff 167fc7ea..eaddb6e1`; `git status --porcelain` empty.

### 4.3 Stateful Chaos Fuzzing & Black-Box Stress Suite Breakdown

| Campaign | Scale | Fault & Workload Envelope | Outcome |
|---|---|---|---|
| **Carbon R21 Stateful Chaos Fuzzer** | **3,100 seeds × 380 ticks = 1,178,000 ticks** (`100` on real APFS atomic `mkstemp`/`replace` + `3,000` in-memory JSON-bytes traces) | Sub-silence & post-silence brownouts to factory `60.0 V / 80.0 A / RF=0 / auto_report={True,False}`, hot pack swaps, walking-load voltage dips, bench braking bumps, `0.0 V / 491.7 V` OOR glitches, partial `BusError`s across arbitrary send indices, SocketCAN local loopback echoes, dropped/delayed `READ_PARAM` replies | **0 invariant violations** across all 3,100 seeds *(did not assert pre-write read presence specifically under correlated dropped-read + `<1.0 s` brownout handoff)* |
| **Neon R21 Randomized BENCH Fuzzer** | **200 seeds** | Correlated silence, dropped/delayed `READ_PARAM`, brownouts to `80.0 A`, `BusError`s across `< 1.0 s` baseline/setup handoffs | **39 / 200 seeds** reproduced blind `80.0 A -> 20.0 A` overwrite (`NEON-R21-1`), directly motivating R22 FIFO queue fix |
| **Neon R21 Randomized 12S Pack Fuzzer** | **200 seeds** | 12S packs under walking voltage dips (`48.6..49.0 V`) and brownouts | **0 / 200** erroneous `48.0 V` bench-clamp writes |
| **Opus R21 Black-Box `Monitor` Suite (`A`–`N`)** | 14 scenarios + **351 braking-bump trials** (`141` deterministic + `150` randomized + `60` single-poll) at 250 Hz vs 200 Hz `SimBoard` | Steady bench, 5–10 s silence, 1.5/2.9 s sub-silence brownouts, `BusError` at every frame index 0–3, braking bumps (0.05–0.75 s peaks), live/cycled bench$\leftrightarrow$pack swaps, `48.95/49.05 V` hover, mute board, `AUTO_REPORT`-ignoring board (`29.8/30 s` blocked) | All 14 scenarios fail-closed; **0 / 351** braking-bump false latches (plus **0 / 46** in `test_powerboard_clamp.py:7008-7023`) |

### 4.4 Mutation Testing Kill Counts (Verbatim Summary)

| Audit Round & Reviewer | Mutants Defined / Applied | Killed | Survived | Kill Rate (Applied) | Notable Survivors & Actions |
|---|---:|---:|---:|---:|---|
| **R21 Carbon** (`eaddb6e1`) | 20 / 20 | **20** | 0 | **100.0%** | 100% branch reachability across `Monitor` (`:1559-2304`) |
| **R21 Opus** (`eaddb6e1`) | 22 / 21 *(1 skipped: `M2` non-unique target)* | **20** | 1 | **95.2%** | `M14_setup_pending_no_expire` (`:1725`) survived all 19 monitor suites — revealed `OPUS-R21-1` (mutant safer than HEAD; fixed in R22) |
| **R21 Neon** (`eaddb6e1`) | 32 / 32 | **27** | 5 | **84.4%** | 3 non-equivalent OOR functional survivors (`M08` `:1963`, `M22` `:1776`, `M13` `:1970` $\to$ `NEON-R21-2`); 2 non-actionable (`M01` `:1879`, `M14` `:1973`) |
| **R20 Historical Baseline** (`f493f1b9`) | Opus: 41; Neon: 23; Carbon: 3 targeted | Opus: 23/41; Neon: 15/23; Carbon: 0/3 | Opus: 18 (10 non-equiv); Neon: 8; Carbon: 3 | 56.1% / 65.2% | All R20 non-equivalent survivors killed by `test_monitor_r21_survivor_mutant_killers` in `eaddb6e1` (`tests/test_powerboard_clamp.py:7217-7496`) |

**Opus R21 20/21 Mutant Killer Map (`reports/council-r21-tk1-power-bom-docs-opus.md:185-205`):**
`M1` (prepare early return), `M3` (duty min $\times 1.5$), `M4` (settled clear), `M5` (low-dwell clear), `M6` (confirm reset), `M7` (verify blocks setup), `M8` (baseline written flag), `M9` (baseline reconcile), `M10` (setup written flag), `M11` (setup reconcile), `M12`/`M13` (`configure` rollback), `M15` (post-loop block), `M16` (in-loop OOR latch), `M17` (quiet query), `M18` (quiet state reset), `M19` (in-loop gap reset), `M20` (confirm elapsed), `M21` (queried replies = 3), `M22` (silence $\times 2$) — all KILLED; `M14` (`setup_pending` no-expire) — SURVIVED (`OPUS-R21-1`).

---

## 5. Thermal, Battery-Cut, Watchdog, and Divergence Safety Invariants

All runtime safety limits reside exclusively in the frozen dataclass `lowlevel.safety.LIMITS` (`lowlevel/safety.py:26-160`), enforced immutable at runtime (`test_limits_are_frozen` verifies `FrozenInstanceError`) and unreachable by any RPC or MCP method (`lowlevel/daemon.py:3-5`, `docs/software.md:244`).

### 5.1 Thermal and Standstill-Overload Invariants

1. **Actuator Winding Temperature Trip (`lowlevel/safety.py:47-48, 398-399`):**
   - `temperature_trip = 110.0 °C` (below actuator hardware fault thresholds of `135 °C` on `RS06`/`RS02`/`EL05` and `145 °C` on `RS03`/`RS00`, `spec/actuators.py`). Trips immediately to `Mode.DAMPING`.
2. **Standstill Thermal Overload Integrator (`lowlevel/safety.py:53-62, 254-276, 335-359, 449-461`):**
   - `allowed_seconds(actuator, torque)` performs log-log interpolation over each actuator's vendor `stall_curve` above `stall_torque` (`RS03`: 13 N·m, `RS06`: 8 N·m, `RS02`: 6 N·m, `RS00`: 3.6 N·m, `EL05`: 1.1 N·m), returning $\infty$ for $|\tau| \le \tau_{\text{stall}}$ and the shortest curve point for non-finite torques (`M2`).
   - Heating accumulates $\Delta u = \Delta t / t_{\text{allowed}}(\tau)$ (with $\Delta t$ clamped to $[0, 0.1]\text{ s}$).
   - Cooling drains proportional to remaining thermal margin: $\Delta u = -\max(0, 1 - (\tau / \tau_{\text{stall}})^2) \cdot \Delta t / T_{\text{cool}}$, with `cooling_time = 600.0 s`.
   - **Two-tier gate:** `overload_walk = 0.5` refuses starting any new walk via `walk_rest()` (reporting exact standing cooldown seconds needed at present torque so a walk cannot trip mid-stride); `overload_trip = 0.8` trips running joints to `Mode.DAMPING`.
   - Simulated carry-retrain walking policy (`21.75 kg`): knee RMS `6.7 N·m` (up to `7.5 N·m` carrying 0.5 kg), ankle pitch RMS `3.5 N·m` right / `4.1 N·m` left (`3.2–4.4 N·m` carrying 0.5 kg), yielding `0.00` overload allowance over a 600 s continuous walk (`docs/build.md:798, 888-891`); C4b qualifies physical thermal equilibrium on `L03`/`L08` (`74 cm²` vs vendor `202 cm²`).
3. **Dump-Resistor Dual Thermal Cutoffs & Dump Fuse (`lowlevel/safety.py:111-123, 200-207, 651-678`, `lowlevel/imu.py:364-380`, `docs/build.md:667-685, 750-753`):**
   - Two SEKI `ST-22` (`ST2210005070XX`, `100 °C ± 5 °C`, auto-reset NC, `48 V DC 3 A`) thermostats strapped with **stainless-steel cable ties** over thermal paste to the Arcol `HS100 10R J` (`10 Ω 100 W`) dump resistor (bolted to right torso side pan `T01` as heatsink).
   - **Cutoff 1 (Software Path, GPIO 6 $\to$ flag `0x04`):** Firmware requires `3` consecutive open samples (`15 ms`, starting hot at boot until closed); host `SerialReader.resistor_hot()` requires `resistor_hot_packets = 10` consecutive open packets (`50 ms` at 200 Hz, after first closed packet seen — before that, an open packet reads hot immediately so `power-clear` cannot close into a hot resistor, `C6`). On trip: damps immediately (`RESISTOR_HOT`), keeps motor power ON for `resistor_cut_after = 2.0 s` so level arms lower under damping at `0.55 m/s` instead of dropping limp at `2.96 m/s` (costing $56.4^2 / 10 \times 2 = 0.64\text{ kJ}$, ~2 K on resistor + plate, `R4-PW-2`), then calls `cut_motor_power()` and retries every `resistor_cut_retry = 2.0 s` while open and power reads on. Kept out of `check_stop_path()` so it never latches a false `wiring_fault` (`R3-PW-6`).
   - **Cutoff 2 (Hardware Path):** Wired in series in the FRM01 5 V trigger loop $\to$ cuts motor power 0.3 s after opening with no software dependency. Because both cutoffs share `100 °C ± 5 °C` tolerance, either may open first (`test_section_7_does_not_say_a_hot_resistor_always_damps_first`, `C7`).
   - **Dump Fuse (`0997003.WXN` 3 A 58 V MINI, `9.4 A²s`; step-down `0997002.WXN` 2 A, `2.8 A²s`):** Because the power board's e-stop cuts only the four branches and **not** `PRE/DIS_R`, the series dump fuse is the sole automatic terminator of a stuck dump (`4.8 A` at `48 V`). Qualified across C1 (20 cold key-ins bare board, `52 V` opens $\le 60\text{ s}$, `47.5 V` opens $\le 120\text{ s}$ with plate `< 100 °C`), C7 (10 cold key-ins tethered on 10 arm actuators, noting $(50.4/48.0)^2 = 1.10\times$ pack margin), and C9 (10 cold key-ins on all 22 actuators, $2.43\times$ equal-capacitance lower-bound proxy).

### 5.2 Battery-Cut and Voltage Safety Invariants (`lowlevel/safety.py:63-99, 552-649`, `docs/build.md` §11)

| Threshold / Parameter | Value | Enforcement & Invariant |
|---|---:|---|
| `battery_low` (`PACK_LOW`) | `43.2 V` (3.6 V/cell) | Minimum voltage to leave damping (`Supervisor.blocked()`) or accept `power_on()` / `clear_faults()`; **only** a fresh in-range reading $\ge 43.2\text{ V}$ clears `_low_since` and `battery_cut` |
| `battery_trip` | `40.8 V` (3.4 V/cell) | Below this: immediate trip to `Mode.DAMPING` and starts `battery_cut_after` countdown |
| `battery_cut_after` | `60.0 s` | Unloaded pack rebound (`+0.5–1.5 V` above `40.8 V`) does **not** cancel the countdown (`R3-PW-2`). At 60 s, latches `battery_cut` and sends `control(motor_power=False)` (`PWR-07`) |
| `battery_cut_retry` | `2.0 s` | While `battery_cut` is latched, re-sends `cut_motor_power()` every `2.0 s` whenever a newer status still reports `motor_power_on=True` (`R3-SW-8`) |
| `battery_min` / `battery_max` | `15.0 V` / `70.0 V` | Corrupt (`NaN`/`Inf`) or OOR voltages trip `Supervisor._fault()` / `blocked()` and **neither start nor clear** `battery_cut_due()` |
| `battery_query_after` / `battery_timeout` | `2.2 s` / `3.0 s` | Active `query_status()` at `2.2 s` (past slowest `2.0 s` `0x8004` interval) recovers a dropped frame before `3.0 s` silence damps a walking robot (`R4-SW-10`) |
| Hardware backstops | `20 V` board cutoff; `3.3 V/cell` alarms; `JLLN050` `50 A` Class T (`20 kA / 160 V DC`) | Per-pack balance alarms (`3.3 V/cell < 3.4 V/cell` trip) catch single-pack imbalance; `JLLN050` clears `1.2–2.2 kA` prospective 12S LiPo short-circuit current (`50.4 V / 23 mΩ`) under `LFT30060FBC` cover |

### 5.3 Multi-Layer Watchdog and Real-Time Scheduling Invariants

1. **Software Control Timeouts (`lowlevel/safety.py:28-41`):** `command_timeout = 0.050 s` (checked against the tick's `scheduled` timestamp so a `> 50 ms` stalled tick trips `"no command"`, `R2-8`), `feedback_timeout = 0.050 s` per joint, `imu_timeout = 0.050 s` when `balancing=True`.
2. **Actuator Hardware CAN Watchdog (`0x7028`, `lowlevel/safety.py:30-39, 880-926`, `lowlevel/robstride.py:340-349`, `lowlevel/robot.py:153-169`):**
   - `actuator_watchdog = 0.100 s` (`2,000` ticks at `20,000 ticks/s`), verified $\ge 2 \times \text{command\_timeout}$ (`tests/test_watchdog.py:27`) so software damps first and firmware drops to `RESET` only if the daemon dies/freezes.
   - `can_timeout_ticks()` rejects non-finite or `<= 0.0 s` values (minimum 1 tick) so software can **never** write `0` (watchdog disabled, `R4-1`).
   - `SafeRobot.reset()` **reads back** `0x7028` from every joint before allowing `stand`, rejecting any mismatch `> 1e-4 s` or missing readback past `WAKE_SECONDS = 1.0 s` (`WAKE_RETRY = 10.0 s`).
   - C7/C9 `kill -STOP` frozen-daemon test requires every joint visibly limp within `frozen_daemon_limp = 0.15 s` (`0.100 s` watchdog + `~35 ms` visible fall, `R3-PW-5`).
3. **Brownout-Specific Re-Arming (`lowlevel/robot.py:170-220`, `tests/test_brownout.py`):** After a power cut, `RobotIO.reenable(clear_brownout=(power is not None and power.on))` clears **only** a sole `{"undervoltage"}` fault once motor power reads back on, leaving any other fault (or `{"undervoltage", "overtemperature"}`) latched for the supervisor (`R2-4`). Every `ENABLE` is bracketed by two `relaxed()` zero-torque `CONTROL` frames (`TKC-3`).
4. **Loop-Overload, Stillness, Velocity-Deadman, and Walk-Arming Watchdogs:**
   - `overload_missed = 5` missed 4 ms control periods within `overload_window = 1.0 s` refuses new walks and zeroes velocity on active walks (`SN2-3`, `lowlevel/safety.py:130-135, 317-333`, `lowlevel/control.py:564-571`).
   - Walk-to-stand stillness gate (`lowlevel/control.py:64-81, 605-621`, `lowlevel/safety.py:124-129`): `SETTLE_SECONDS = 1.0 s` of zero command **plus** every lower-module joint `< STILL_SPEED (1.0 rad/s)` for `STILL_SECONDS = 0.04 s`; if not settled within `still_timeout = 3.0 s`, `stand` fails naming `NOT_STILL` while leaving the walking policy stepping in place rather than dropping mid-swing (`R2-5`).
   - `VELOCITY_HOLD = 0.5 s` (`lowlevel/daemon.py:50, 253-254`): unrefreshed velocity commands auto-zero.
   - `STAND_DOWN_SECONDS = 2.0 s` (`lowlevel/daemon.py:52-55, 286-324, 733-748`): `SIGTERM`, `SIGINT`, and `SIGHUP` ignore duplicate signals (`R4-SW-1`), damp every joint for `2.0 s` before sending `STOP`, and flush logs (`TimeoutStopSec=45`, `KillMode=mixed`).
   - Root-gated walk arming (`WALK_ARMING = /run/tk1-walk-armed`, `lowlevel/daemon.py:63-66, 354-373, 513-547`): opened `O_NOFOLLOW | O_NONBLOCK`, must be regular file owned by `uid 0` with no group/other write bits (`mode & 0o022 == 0`), duration capped at `walk_arm_max_minutes = 60.0` (default `30.0`), and voided by `(st_dev, st_ino, st_mtime_ns)` + wall clock on every daemon start, trip, stop, or disarm (immune to NTP backward clock jumps, `CRC-1`, `CRC-6`, `R5-1`).
5. **Per-Thread Linux Real-Time Scheduling (`lowlevel/realtime.py`, `config/tk1-*.service`):**
   - `Scheduling(control_core=3, priority=40, required=True)`: pins all other threads (iterating `/proc/self/task` to catch OpenBLAS threads, `M4`) to cores `0–2`, locks memory via two-step `mlockall(MCL_CURRENT)` then `mlockall(MCL_CURRENT | MCL_FUTURE | MCL_ONFAULT)` (`R4-4`), sets `SCHED_FIFO` priority 40 on core 3 for the control thread alone, sets `sys.setswitchinterval(0.0005)` (`0.5 ms` vs CPython's `5 ms` default, `R4-SW-2`), runs `gc.collect(); gc.freeze()`, and refuses start (`SchedulingRefused`) with nothing sent to actuators if any step fails.
   - All three systemd units (`tk1-daemon.service`, `tk1-daemon-harness.service`, `tk1-timing.service`) omit `[Install]` (manual start only, `C12`), run `ExecStartPre=... --refuse-if-running` (avoiding `Conflicts=` dropping a standing robot, `C9`), and set `StateDirectory=tk1`, `Nice=-10`, `LimitRTPRIO=50`, `LimitMEMLOCK=infinity`, `TimeoutStopSec=45`, `KillMode=mixed`.

### 5.4 Divergence, Clamping, and Architectural Boundary Invariants

1. **Dual-Path Stop Cross-Check (`Supervisor.check_stop_path()`, `lowlevel/safety.py:100-102, 688-708`):**
   - Software path (fail-safe NC 1 $\to$ GPIO 4) and hardware path (5 V $\to$ e-stop NC 2 $\to$ cutoff 2 $\to$ RC relay `COM-NO` $\to$ FRM01 function 10 `T1 = 0.3 s` off-delay with `3.3 kΩ` CH1 pull-down $\to$ `COM-NC` to board `EM_NO` cutting all 4 branches in `5 µs`) are continuously cross-checked.
   - If `estop` AND `bridge_alive` AND `power.on` with `power.time - _stop_since > stop_cut_timeout (0.6 s)`, permanently latches `wiring_fault` until daemon restart.
   - Excluded when `not bridge_alive` (silent bridge reads fail-safe pressed without testing the relay) or on `resistor_hot` (cutoff 1 is software-cut at 2.0 s).
   - **RC Relay Polarity Invariant (`test_rc_stop_relay_is_wired_com_no_matching_rc_input_polarity`):** `COM-NO` matches `rc_input.h`'s `1700–2200 µs` RUN band; STOP (`~1000 µs`), signal loss, unplugged lead, or dead receiver/coil opens `COM-NO` and cuts hardware power fail-safely.
2. **Arm Tracking Divergence & Obstacle Stall (`Supervisor._arm_blocked()`, `lowlevel/safety.py:136-148, 246-248, 416-447`, `lowlevel/control.py:580-595`):**
   - `arm_lag_limit = arm_lag_share (0.5) * torque_limit / kp` (`0.15 rad` at RS02 shoulder `9/30 * 0.5`; `0.125 rad` at RS00 elbow `5/20 * 0.5`; `0.15 rad` at EL05 `3/10 * 0.5`).
   - `_arm_commands()` halts target advancement when `|behind| > arm_lag_limit` in the direction of motion (`TKC-1`); `_arm_blocked()` trips if `|lag| > arm_lag_limit` with `|dq| < arm_stall_speed (0.2 rad/s)` for `> arm_stall_seconds (0.5 s)`, OR if `|dq| > arm_speed_trip (4.5 rad/s)` (`3× ARM_SPEED`).
3. **Command Clamping & Joint/Attitude Divergence (`lowlevel/safety.py:42-52, 463-529`, `lowlevel/control.py:192-260`):**
   - Position commands clamped `position_margin = 0.02 rad` inside `[lower, upper]`; measured position trips past `overtravel = 0.10 rad`.
   - Gains clamped to `[0, gain_headroom (3.0) * default, actuator.can.kp/kd]`.
   - **Coupled PD + Feedforward + Velocity Torque Clamp (`_clamp()`, `:470-484`, `TKC-6`):**
     $$|\tau_{\text{ff}}| \le \tau_{\max}, \quad |k_p(q^* - q) + \tau_{\text{ff}}| \le \tau_{\max}, \quad |k_p(q^* - q) + \tau_{\text{ff}} + k_d \dot{q}^*| \le \tau_{\max}$$
     with $|\dot{q}^*| \le 0.9 \cdot \omega_{\text{no-load}}$ and velocity trip above `speed_fraction = 0.9` of no-load speed.
   - **Damping Gains (`lowlevel/safety.py:179-182`):** `DAMPING_KD = {"RS03": 5.0, "RS06": 3.0, "RS02": 2.0, "RS00": 1.5, "EL05": 0.8}`; continuous wheels use `COAST_KD = 0.05` so trips coast rather than tip.
   - **Attitude & Policy Guards:** `max_tilt = 45.0°`, `imu_trim_max = 2.0°` (`CRC-5`), `imu_valid()` finite + unit norm `< 0.1`; `Legs.BAD_ACTION_LIMIT = 2` tolerates at most 2 consecutive non-finite ONNX policy outputs (holding last finite target) before tripping (`:192, 251-259`).
   - **Non-Finite Rejection Everywhere:** `non_finite()` on all RPC params (`lowlevel/daemon.py:75-97`), `non_finite_command()` before clamping (`lowlevel/safety.py:227-234`), finite state check in `_fault()`, `_finite_or_zero()` in `damping()` (`tk1-control-2 F1`), and `is_finite_number()` in `powerboard.py`.
   - **Independent Telemetry Fault Isolation (`SafeRobot.command()`, `lowlevel/safety.py:755-809`):** Each telemetry channel (`bridge_alive`, `estop_pressed`, `resistor_hot`, `motor_power`, `battery`, `board_report`) is read inside its own try/except (`_telemetry()`) so one failing channel trips the robot without silencing other safety timers (`M2`). On `RobotIO.write()` `BusError` while running, paces `ARM_PACE` and immediately sends damping to healthy buses.
   - **Servo Stop-Freeze with Held-Object Retention (`lowlevel/control.py:394-426`, `TKC-8`):** Because e-stop cuts only the 48 V actuator branches and not the 12 V servo rail, `ControlLoop` freezes non-holding servos at their measured angles during any stop/trip while preserving the squeeze goal on grippers listed in `targets.held` (dropped automatically after `DROP_SECONDS = 0.2 s` if the jaw reaches within `GRIP_REACHED = 0.01 rad` of a closing target).
4. **Static Architectural Safety Boundary (`tests/test_safety_boundary.py`):**
   - Regex source scan across `lowlevel/`, `skills/`, `mcp_server/`, `sysid/`, `tools/`, `sim/`, `kinebench/` fails the build if anything outside `{lowlevel/robot.py, lowlevel/safety.py, sysid/bench.py}` touches `RobotIO`, `_io`, or `rs.control()`; anything outside `{lowlevel/robot.py, lowlevel/real.py, sim/world.py}` accesses `.buses`; anything outside `{lowlevel/robot.py, sysid/bench.py, sim/actuator.py}` imports `robstride`; or anything outside `lowlevel/powerboard.py` references `DISCHARGE_VOLTAGE` or `_setup_frames`.

---

## 6. Power Architecture, Harness, Wiring SVG, CAD (`X13`), Hoist Fixtures, and BOM Cross-Verification

### 6.1 Electrical Power Tree & Grounding Architecture (`tools/wiring.py`, `docs/build.md` §7, §11–12)

- **Primary Supply:** Two 6S 5,000 mAh 40C LiPo packs in series (`44.4 V` nom, `50.4 V` full, `222 Wh`) OR tethered Mean Well `LRS-600-48` (`48.0 V`, `12.5 A`, `600 W`, OVP `55.2–64.8 V`, OCP `18.75 A`, stand/top-half only — never legs).
- **Main Protection & Disconnect:** `50 A` pack fuse (`Littelfuse JLLN050` Class T, `160 V DC / 20 kA DC` in `LFT300601C` block under `LFT30060FBC` cover; Order 1 bench uses `50 A 58 V` MAXI `0999050.ZXN` in `MAHC0001ZXJ` with `6->8->12 AWG` step-down splices) $\to$ **positive-only** `XT90-S` anti-spark female panel socket on back panel `T06` (recessed live pin, removable bridged `XT90` male loop key; black `-` bypasses the key directly to board `XT60-F`) $\to$ `XT60-F` mating with V1.3 STEP `XT60PW-M` BAT input.
- **Segregated Secondary Rails (Single-Fault Isolation):**
  - **Board `5 V` (2 A) $\to$ Stop Chain Only (`~0.25 A`):** FS-iA6B RC receiver, Flyingtech PWM RC relay, and FRM01 off-delay timer relay (`R4-PW-5`). A wrist-camera USB short cannot brown out the stop relay.
  - **Board `12 V` (2 A) $\to$ Intentionally Empty:** Regen dump circuitry depends on the 12 V rail staying up (`PWR-06`).
  - **Board `24 V` (4 A) $\to$ Non-Isolated `24 V -> 12 V` 10 A Buck (`3.0–3.4 A` input draw):** Feeds Intel N100 mini PC (18 AWG barrel), `3 A`-fused 20 W USB-C PD module (iPhone 16 Pro), and `3 A`-fused `12 V -> 5 V` 3 A buck (7-port USB 3 hub). Non-isolated buck ties PC/USB ground to `BAT-` (`< 1 Ω` arrival check) so hub CAN GND pins remain open unless C1 measures hub CAN isolation.
  - **Bus Tee (Board Side of Key, 14 AWG) $\to$ `5 A` Fuse $\to$ Isolated Mean Well `RSDW60G-12` (`18–75 V` in, `12 V 5 A / 60 W` out, `16 V` UVLO, `110 °C` OTP):** Feeds Waveshare Bus Servo Adapter (A) only.
  - **Floating Chassis (`> 1 MΩ`):** Aluminum structure is unbonded from `BAT-` (power board on nylon standoffs, insulated dump resistor); `> 1 MΩ` isolation checks run at C5, C7, C8, and C9 (updated to `+`-only if C3 discovers internal actuator housing-to-negative bonding).

### 6.2 Verified Quantitative Outputs of `tools/{harness,wiring,fixtures,bom}.py` and `cad/bench.py`

| Generator / Module | Key Quantitative & Geometric Outputs (Verified Verbatim at `eaddb6e1`) |
|---|---|
| **`tools/harness.py`** $\to$ `docs/harness.md` | **24 limb trunk segments** totaling exactly **`5,325 mm` (`5.3 m`)** of 14 AWG power pair + 22 AWG CAN twisted pair (`LL`: 1,675 mm; `RL`: 1,650 mm; `LA`: 1,000 mm; `RA`: 1,000 mm) plus `22 × 100 mm` stubs (`1.4×` slack, rounded up to `25 mm`, `1.5×` buy factor); waist `XT30(2+2)` disconnects (upstream recessed `-F`, downstream `-M`); `RS03` split `XT30U-F` + `GH1.25 2-pin`; `15` servo/USB/signal runs; `22` torso power/stop leads; `18` Order-1 bench hookup leads including `>= 200 mm` bare red 12 AWG splice tail outside `X13`'s PG7 gland onto `0FHM0002ZXJ`'s pre-cut `94 mm` lead. |
| **`tools/wiring.py`** $\to$ `docs/img/wiring.svg` | Programmatic `1600 × 1190` SVG derived directly from `spec.robot` and `LIMITS` (7 color-coded voltage/signal nets); `_junction_dots()` raises `ValueError` on any cross-net T-junction collision (`tools/wiring.py:114-138`). |
| **`cad/bench.py` (`X13`)** $\to$ `cad/out/step/X13.step` | PETG touch guard over LRS-600-48 (`225×124×41 mm`, `COVER_OVERLAP=35 mm < PSU_VENTS_X=38 mm`); Schurter `DD11.0111.1111` + mandatory separate `4301.1405`/`4301.1407` Fusedrawer 2; twin `12.8 mm` PG7 holes at `GLAND_YS = (26.0, 49.0)` (`23 mm` pitch vs `21.5 mm` locknut across-corners, `1.5 mm` nut gap, `3.0–6.5 mm` clamping range per ~`4.5 mm` OD 12 AWG lead); `7.0 mm` trimmer hole at `(5.1, 43.2)` & `4.0 mm` LED hole at `(3.5, 50.2)`; volume `84,850.616130 mm³`, `0.000000000 mm³` STEP symdiff. |
| **`tools/fixtures.py`** $\to$ `docs/fixtures.md`, `docs/img/fixtures.png` | Rolling 2×4/2×6 workshop hoist (`1,000 mm` clear width, `1,219 × 1,127 mm` footprint, `2,065 mm` height on 3 in. casters, `400 mm` travel); `1.6 kN` estimated catch load (`7–8×` 21.88 kg budget), `800 lb` (`3.6 kN`) single-sheave pulley (2× rope tension), `50 lb` (`22.7 kg`) sand drop test ×10 at `100 mm` slack; **27 / 27** CAD clearance checks passing across 4 poses (`standing`, `arms out`, `mid-stride`, `hips out`); **`$258.97`** estimated Home Depot shopping list. |
| **`tools/bom.py`** $\to$ `bom/bom.csv`, `docs/bom.md` | **137 total lines** (125 planned across Orders 1, 2, 4; 12 optional in Order 3). Prices checked `2026-12-02` (`7%` Indiana sales tax, `15%` contingency, China duty `41.5%`/`77.5%`, UK duty `10%` — all duty/shipping/tax are stated estimates in `bom/items.yaml`). |

#### Exact Verified BOM Cost Breakdown (`bom/bom.csv` & `docs/bom.md`)

| Order | Lines | Sellers' Prices | Duty (est.) | Shipping (est.) | Landed | Sales Tax (7%) | With Tax | With 15% Contingency |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Order 1** (Bench kit & stand) | 47 | `$3,169.06` | `$116.33` | `$133.00` | `$3,418.39` | `$239.29` | `$3,657.68` | `$4,206.33` |
| **Order 2** (Top half, packs, hoist) | 51 | `$3,381.16` | `$294.93` | `$160.00` | `$3,836.09` | `$268.53` | `$4,104.62` | `$4,720.31` |
| **Order 3** (Wheeled base, *optional*) | 12 | `$693.90` | `$113.15` | `$85.00` | `$892.05` | `$62.44` | `$954.49` | `$1,097.67` |
| **Order 4** (Legs) | 27 | `$3,098.20` | `$294.50` | `$72.00` | `$3,464.70` | `$242.53` | `$3,707.23` | `$4,263.31` |
| **Planned Build (Orders 1, 2, 4)** | **125** | **`$9,648.42`** | **`$705.76`** | **`$365.00`** | **`$10,719.18`** | **`$750.34`** | **`$11,469.53`** | **`$13,189.95`** (`~$13,190`) |
| **All Orders (incl. optional 3)** | 137 | `$10,342.32` | — | — | — | — | — | — |

- Price-basis split (all orders): `$5,608.04` listed + `$4,734.28` estimated (`$5,348.04` listed + `$4,300.38` estimated for the planned build).

---

## 7. Strict Owner-Decision `xfail`s and Open Engineering Decisions

All open hardware/design trade-offs that require owner spending or mechanical commitment are encoded as `@pytest.mark.xfail(strict=True)` gates so they cannot silently vanish and immediately fail (XPASS) once resolved.

### 7.1 The 3 In-Scope Strict Owner-Decision `xfail`s (Power / Hardware Slice)

| ID | Test File & Line | Exact Technical Defect & Quantitative Gap | Required Owner Decision / Gate |
|---|---|---|---|
| **C5** | `tests/test_neon_2026_12_hardware_power.py:71` (`test_the_servo_feed_fuse_breaks_the_packs_fault_current`) | Servo-feed `Littelfuse 0997005.WXN` `5 A 58 V` MINI fuse breaks only **`1 kA` DC**, whereas a short past the `2×250 mm` 14 AWG tee (`4.14 mΩ`) draws **`1.1–1.9 kA`** prospective fault current from the 12S packs (`50.4 V / (18..36 + 5 + 4.14 mΩ)`). Arc voltage could hold current below the `50 A` Class T trip while burning the 32 V holder on `T04` above the packs. | Replace with `Littelfuse KLKD005` (`10×38 mm`, `600 V DC / 50 kA DC` interrupt) in `HEB-AA` / `LPSC0001ZXID` holder (~`$65` + `T04` placement check) **before packs are fitted at C7** (`docs/build.md` §11, C7). |
| **D8** | `tests/test_neon_2026_12_hardware_cad.py:197` (`test_the_ankle_blocks_countersinks_stay_inside_their_plates`) | `L08` and `L09` ankle-block plates' eight M3 `6.9 mm` countersink cones break out of the plates' ends by **`0.275 mm`**; lengthening the plates encroaches on the `2.4 mm` gap to the foot's rear tab. | Owner mechanical redesign choice before Order 4 cuts `L08`/`L09`. |
| **D7** | `tests/test_neon_2026_12_hardware_cad.py:223` (`test_the_packs_sit_on_p04_and_its_strap_slots_lie_outside_them`) | Battery tray `P04`'s nine strap slots lie directly under `45 mm` thick packs (preventing straps from wrapping around them), and a `48 mm` pack overhangs `P04`'s floor (`> 47 mm`). Also, the BOM's `CNHL 6S 5000 mAh 40C` pack was sold out (`2026-11-18`). | Choose available 6S 5,000 mAh pack, update `BATTERY` in `cad/torso.py`, and relocate `P04` strap slots before Order 2 cuts `P04` (`docs/build.md` §2). |

### 7.2 Out-of-Slice Strict `xfail`s (Repository Completeness)

| ID | Test File & Line | Defect & Commissioning Gate |
|---|---|---|
| **TKM-1** | `tests/test_actuator_interfaces.py:110` (`test_output_thread_is_no_deeper_in_the_spec_than_in_the_step`, parameterized for `RS02` and `RS06`) | Drawing vs vendor STEP output thread depth mismatch: `RS02` (`7.0 mm` drawing vs `6.0 mm` STEP; at `6.0 mm` `A01` has no stock flat-head length) and `RS06` (`6.0 mm` drawing vs `4.7 mm` STEP; at `4.7 mm` `L06` has no stock screw length). Settled by depth-gauge measurement at `C3` before Orders 2 and 4. |
| **R3-1** | `tests/test_arm_poses.py:68` (`test_the_torque_gate_passes`) | Static torque gate (`tools/torque_check.py`): carrying `0.5 kg` in the left hand while balancing on the right leg gives `right_hip_roll` cyclic torque **`13.28 N·m`** against the RS03's **`13.00 N·m`** standstill rating. |

### 7.3 Documented Non-`xfail` Owner Decisions & Explicit Trade-Offs

- **Owner's Decision 6 (`bom/items.yaml:69, 76-77, 83`, `docs/build.md:958-960`):** Three inline MINI fuse holders (`tether`, `dump-fuse`, `servo-feed`) currently list `0FHM0002ZXJ` (`32 V DC` rating, running outside listing once fuse opens across `48–56.4 V` bus); datasheet-verified **`0FHM0002ZXJM`** (`58 V DC`, `30 A`, IP67, 12 AWG GXL) is queued for owner approval. (`MAHC0001ZXJ` 32 V MAXI holder is bench-only, replaced by Class T before packs.)
- **Cutoff 1 vs. Cutoff 2 Temperature Ordering (`docs/build.md:680-683`):** Both `ST-22` cutoffs are `100 °C ± 5 °C`; choosing a lower-temperature cutoff 1 so software damping always precedes hardware cut is an open owner decision (`C7`).
- **Blocked-Arm Trip Scope on Legs (`docs/build.md:916-919`):** Currently damps all joints including legs (`> 100°` tilt within 1 s into hoist in sim); owner chooses before `C9` whether to damp only the arm or hold legs (`CRC-2`).
- **Additional Explicit Trade-Offs & Hardware Advisories:** `ST-22` dry-circuit operation (`1.0–5 mA` vs `100 mA` datasheet min, checked `< 1 Ω` at C6); `RSDW60G-12` `10.5 A` foldback limit vs flexing `22 AWG` gripper leads (optional 5 A 12 V output fuse); `readback_lost` is intentionally advisory (unblocking mute boards after `1 s` per `docs/build.md:1037-1043`); plain `sudo reboot` satisfies `boot_id` evidence; single-source `power-board` / `can-hub` 10–25 day Shenzhen spares decision at Bench Gate.

---

## 8. Physical Commissioning Gate Matrix (What Only Hardware Can Prove)

| Step | Scope | Exact Unproven Physical Quantities Settled (`docs/build.md` §8) |
|---|---|---|
| **Arrival** | N100, CAN hub, Power board | N100 10-min `tools.timing_check` (`< 3.0 ms` tick budget, `SCHED_FIFO` core 3, `VmLck > 0`, `< 85 °C`); CAN hub `12,000 frames/s` 10-min loopback (0 drops/`ENOBUFS`, `< 2 ms` gap); board/hub hole patterns (`80×100` / `43×57 mm`) and Micro-Fit 3.0 pitch. |
| **C1** | Power board + stops + dump fuse + `0x8001` | `BAT-`/`24 V-`/`5 V-` common ground (`< 1 Ω`); hub CAN-to-USB isolation; MODE `00` vs `11` boot latch & `power-clear` vs `power-restart` 24 V behavior; status bit 22 mapping; `0x8003` (`45 V` / `52 V`) & `0x8001` (`10 A`, `4.1 Ω / 11.7 A` parallel HS100 + `IEL1-1-51-20.0-01-V` breaker) retention and immediate vs cycle-only act-timing (outcomes `a`–`d`); 3 A / 2 A dump fuse 20 key-ins, `52 V` ($\le 60\text{ s}$) & `47.5 V` ($\le 120\text{ s}$, `< 100 °C`); FRM01 function 10 `0.25–0.45 s` (240 fps LED video) & RC relay boot-protection order. |
| **C2** | Power board telemetry | `VOLTS_ORDER` (`<H` vs `>H`) and Type 03 current bit-slice from `logs/power/c1_raw.csv`; branch current agreement (`±10%` or `0.1 A`). |
| **C3 / C3b** | Actuators & IMU bridge | CAN IDs, firmware versions, `ZERO_STA=1` (`-π..π`), setpoint retention across `STOP`, housing-to-negative bonding, `RS02`/`RS06` output thread depth; 30-min BNO085 `imu-log` (`195–205 Hz`, 0 CRC/seq drops, `< 20 ms` max gap, `99.9% < 8 ms`, 0 bursts), cutoff 1 `< 20 ms` response. |
| **C4 / C4a / C4b** | Bench sysid, proof-load, leg thermal | `sysid.fit` residuals (`< 20%` / `40%`), stall thermal equilibrium `< 110 °C`, regen clamp `< 55 V` on drop/catch, UF4007 peak-hold branch cut `< 55 V`; bearing proof-load soak (`40 N·m` RS03 / `20 N·m` RS02, `< 0.1 mm` play growth); `L03`/`L08` leg-plate holds (`9.5`/`7.7 N·m`, fallback `7.6`/`4.5 N·m`). |
| **C5–C7b** | Top half, safety, packs | `> 1 MΩ` isolation, `< 1 Ω` ground path, 20 servo key-ins, `GRIP_REACHED` calibration, IMU trim `< 0.5°`, `wiring_fault` test, cutoff 1 (2 s delay) vs cutoff 2 heat-gun tests, 30-min tethered session, `kill -STOP` `< 0.15 s` limp test, **10-actuator dump-fuse pre-charge gate**, EL05 `6.0` vs `5.5 N·m` torque scale, Class T cover + C5 servo-feed fuse gate before packs. |
| **C8–C9a** | Wheels (opt.) & Legs in hoist | `> 1 MΩ` leg trunk isolation, **22-actuator dump-fuse pre-charge gate** (10 cold key-ins), `0x8001` `20 A -> 40 A` key cycle, `sudo -n true` refusal, `arm-walk`, `kill -STOP` `< 0.15 s`, `settle_last < 3 s`, `GAIT_FORWARD` / `COAST` calibration, XT30/XT60 `< 30 °C` rise across ten 5 m walks. |
