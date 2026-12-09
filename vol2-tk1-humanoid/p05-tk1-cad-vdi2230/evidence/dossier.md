# Paper 05 Evidence Dossier — `tk1` Mechanical Architecture & VDI 2230 Fastener Preload Verification

- **Paper ID / Volume:** `p05-tk1-cad-vdi2230` (`vol2-tk1-humanoid`)
- **Working Title:** *tk1 Mechanical Architecture and VDI 2230 Fastener Preload Verification*
- **Source Repository Snapshot:** `tk1` (`cad-spec` slice), branch `audit20261207/tk1-cad-spec-r12`
  - **Verified HEAD SHA:** `744e8cc02dbf9c0f8e2f43c10afbf1364e660847` (Round 12 remediation snapshot)
  - **Round 11 Audited SHA:** `b3ff6c84b4b655f1c027839cb307af530ca3d90c`
  - **Audit Base SHA:** `167fc7ea797dfa9ff0da4bd24c9c9eb73943a87b`
- **Extraction Date:** 2026-12-08
- **Verification Basis:** Direct verbatim extraction from source code (`spec/`, `cad/`, `sim/`, `tools/`, `tests/`), generated manifests (`cad/out/*.csv`, `tools/mass_table.csv`, `assets/inertials.json`, `assets/tk1.xml`, `assets/policies/walk.trained_model.json`), engineering documentation (`docs/plan.md`, `docs/build.md`, `docs/bom.md`), and blind-council audit reports (`council-r11-tk1-cad-spec-{opus,neon,carbon}.md`, `council-r12-tk1-cad-spec-neon.md`).

> **HARDWARE HONESTY & EPISTEMIC BOUNDARY (MANDATORY FOR PAPER 05):**
> **Zero physical `tk1` hardware has been ordered, CNC-machined, laser-cut, 3D-printed, weighed, torqued, or assembled as of this snapshot.** Every mass, center-of-mass, inertia tensor, clearance, collision check, preload calculation, thread-strip ratio, and static torque check reported in this dossier is derived exclusively from parametric CadQuery solid geometry, vendor STEP models and datasheets, standard fastener/material specifications (ISO 4762, ISO 10642, ISO 4759-1, ISO 4753, ISO 2338, ISO 286-2, ISO 2768-1, DIN 125/ISO 7089, DIN 582, DIN 988, DIN 2197, ASTM B209, VDI 2230, ECSS-E-HB-32-23A, PEM CL-13), and MuJoCo rigid-body simulation. In `tools/mass_table.csv`, the `weighed_g` column is 100% blank across all 91 rows. Physical actuator properties that only hardware can settle (notably actual `RS02` / `RS06` / `EL05` blind output thread depths, output pin bore tolerances, housing-to-ground bonding, and output bearing moment ratings) are explicitly gated in commissioning steps C1–C9 (`docs/build.md`) and tracked as strict `pytest.mark.xfail(strict=True)` tests or open council findings (Section 9).

---

## 1. System Mechanical Architecture, Kinematics & Modularity

### 1.1 Overall Geometry & Coordinate Conventions (`spec/robot.py`, `docs/plan.md`)
- **Frame convention:** Right-handed Cartesian, `+X` forward, `+Y` left, `+Z` up (metres in `spec/` and `sim/`; millimetres in `cad/`). Base link origin sits midway between the two hip centers; every link frame aligns with the base frame at the all-zero pose (legs straight, arms hanging).
- **Overall envelope (`docs/plan.md`):** Height **1120 mm** (straight legs to iPhone 16 Pro top; **1040 mm** without phone), shoulder width **432 mm**, torso depth **244 mm**.
- **Single-source parametric dimensions (`spec/robot.py:24–76`, `DIMENSIONS`):**

| Parameter | Symbol / Field | Value | Notes / Source |
|---|---|---:|---|
| Hip spacing | `hip_spacing` | 0.160 m (160.0 mm) | Center-to-center left/right hip yaw |
| Thigh length | `thigh` | 0.220 m (220.0 mm) | Hip pitch to knee |
| Shin length | `shin` | 0.220 m (220.0 mm) | Knee to ankle pitch |
| Ankle height | `ankle_height` | 0.065 m (65.0 mm) | Ankle axis to sole bottom (`3.0 mm` neoprene + `3.175 mm` 5052) |
| Straight-leg hip height | `hip_height` | 0.505 m (505.0 mm) | `ankle_height + shin + thigh` |
| Working base height | `working_height` | 0.495 m (495.0 mm) | Standing bent-knee height; matched by `STAND` and `WHEELS` |
| Waist plane height | `waist` | 0.0865 m (86.5 mm) | Top face of `P02` / `S01` / `W02` above base frame |
| Hip-to-shoulder height | `hip_to_shoulder` | 0.380 m (380.0 mm) | Base origin to shoulder pitch axis |
| Shoulder width | `shoulder_width` | 0.348 m (348.0 mm) | Left/right shoulder centers |
| Shoulder to arm yaw | `shoulder_to_arm_yaw` | 0.092 m (92.0 mm) | Upper-arm yaw joint offset |
| Upper arm length | `upper_arm` | 0.180 m (180.0 mm) | Arm yaw to elbow = `0.088 m` |
| Elbow to wrist | `elbow_to_wrist` | 0.170 m (170.0 mm) | Forearm length (`A05`) |
| Elbow to grip center | `elbow_to_grip` | 0.265 m (265.0 mm) | `GRIP = (0.013, 0.0, -0.095) m` in hand frame |
| Shoulder to neck pan | `shoulder_to_neck` | 0.053 m (53.0 mm) | `NECK_Z = 433.0 mm` (`0.968 mm` above `T02` top `432.032 mm`) |
| Neck pan to tilt | `neck_to_tilt` | 0.037 m (37.0 mm) | Sized for `>= 6.7 mm` D435i USB-C keepout to DIN 582 hoist eyes |
| Stereo eye offset | `eye_height / forward / baseline` | `0.018 / 0.060 / 0.060 m` | ELP-USB960P2CAM-V90 |
| Depth camera offset | `depth_above_eyes / pitch / left` | `0.0265 m / 0.4363 rad (25°) / 0.0325 m` | Intel RealSense D435i, pitched 25° down |
| Foot envelope | `foot_heel / toe / width` | `0.058 / 0.109 / 0.080 m` | Total sole length `167 mm` (`169 mm` CAD outer span) |
| Wheel geometry | `wheel_radius / wheel_track` | `0.075 m / 0.360 m` | `150 mm` nominal OD (`AS568-431` O-ring on `136.8 mm` core) |
| BNO085 IMU site | `IMU_POS` | `(-0.012, -0.100, 0.143832) m` | Exact match to `cad.torso.IMU_SITE_MM / 1000` |

### 1.2 Modular Top/Lower Split & Degrees of Freedom (`spec/robot.py:358–408`)
The architecture decouples a single **Top Module** (`T01–T07`, `P04`, both 5-DOF arms `A01–A11` + SO-101 grippers, 2-DOF head `H01/H02/H04`, batteries, power electronics, compute) from three interchangeable **Lower Modules** sharing one planar four-bolt waist interface (`z = WAIST_Z = 86.5 mm`, four `PEM S-M4-0` clinch nuts at `(±44.5, ±113.0) mm`):

| Body Configuration | Lower Module | Floating? | Base Height | RobStride Actuators | STS3215 Servos | Total Actuated DOF | Live CAD Mass (`assets/inertials.json`) |
|---|---|---|---:|---:|---:|---:|---:|
| **`LEGS`** | Pelvis `P02` + bilateral legs `L01–L15` | Yes | `0.505 m` | 22 (12 leg + 10 arm) | 4 (2 neck + 2 grip) | **26 DOF** | **21.773 kg** (incl. `0.45 kg` reserve) |
| **`WHEELS`** | Chassis `W01–W07` + `539 mm` 4040 column | Yes | `0.495 m` | 12 (2 wheel + 10 arm) | 4 | **16 DOF** | **14.794 kg** (`9.690` top + `5.103` wheels) |
| **`STAND`** | Base `S01–S02` + `551 mm` 4040 + plywood | No | `0.495 m` | 10 (arm only) | 4 | **14 DOF** | **17.718 kg** (`9.690` top + `8.028` stand) |

### 1.3 RobStride Actuator Specification Matrix (`spec/actuators.py:135–280`)
Every bolt circle and pin circle below is checked programmatically against the pinned vendor STEP models (`tests/test_actuator_interfaces.py`), with `step_depth` recording the two known vendor STEP-vs-drawing disagreements (`TKM-1`):

| Model | Qty (Leg / Arm / Whl) | Mass (kg) | Peak / Rated / Stall (N·m) | Gear Ratio | $k_t$ (N·m/A) | No-load (rpm) | Over-temp (°C) | Body Bolts (PCD / Depth) | Output Bolts (PCD / Draw / STEP) | Output Pins (PCD / Ø / Depth) | Rear Bolts | Output Ht / Front OD / Length (mm) |
|---|---:|---:|---|---:|---:|---:|---:|---|---|---|---|---|
| **RS03** | 6 / 0 / 0 | 0.900 | 60 / 20 / 13 | 9.0 | 2.36 | 195 | 145 | `8×M4` (98.0 / 8.0) | `6×M4` (30.4 / 6.0 / —) | `3×Ø4.0` (30.4 / +7.0) | None | 2.5 / 70.0 / 54.1 |
| **RS06** | 2 / 0 / 0 | 0.621 | 36 / 11 / 8 | 9.0 | 1.09 | 480 | 135 | `8×M3` (82.0 / 8.5) | `6×M4` (24.0 / 6.0 / **4.7**) | `3×Ø4.0` (24.0 / +4.0) | None | 1.5 / 52.0 / 49.0 |
| **RS02** | 2 / 4 / 0 | 0.380 | 17 / 6 / 6 | 7.75 | 1.22 | 410 | 135 | `9×M3` (73.0 / 8.0, `6.1°`) | `6×M4` (24.0 / 7.0 / **6.0**) | `3×Ø4.0` (24.0 / +5.5) | None | 4.0 / 43.0 / 41.5 |
| **RS00** | 2 / 2 / 2 | 0.310 | 14 / 5 / 3.6 | 10.0 | 1.48 | 315 | 145 | `6×M3` (50.0 / 5.0) | `6×M3` (27.0 / 5.0 / —) | `3×Ø3.0` (24.46 / +3.6) | None | 1.0 / 35.0 / 51.1 |
| **EL05** | 0 / 4 / 0 | 0.242 | 6 / 1.8 / 1.1 | 9.0 | 0.94 | 430 | 135 | `8×M3` (41.5 / 5.0) | `6×M4` (24.0 / 3.0 / —) | `3×Ø4.0` fixed (17.7 / **-2.7**; tip `-3.0`) | `4×M3` (38.5 / 8.0) | 0.0 / 22.0 / 44.0 |

- **Software Arm Torque Limits (`spec/robot.py:158`):** `ARM_TORQUE_LIMIT = {"RS02": 9.0, "RS00": 5.0, "EL05": 3.0}` N·m (approx. $2.5\times$ worst held skill torques `3.39 / 2.08 / 0.37 N·m` with `0.5 kg` payload, preventing unrated `13.5 N·m` bending moments across the arm-yaw EL05's 2.4 mm output thread on table collision). Legs retain full actuator peak torque.
- **Structural Design Pattern:** Leg pitch joints (`hip_pitch`, `knee`, `ankle_pitch`) and `ankle_roll` use double-shear yokes: actuator output carries torque on one arm while a coaxial `626-2RS` / `F626-2RS` bearing on an M6 axle carries radial/overturning loads on the idler arm (`cad/leg.py:3–6`). Every actuator housing bolts exclusively to aluminum (`docs/build.md:367`); thigh plate `L03` serves as a shared heat sink for both `RS03` housings (`cad/out/parts.csv:5`), and `T03` + `T01` spread shoulder `RS02` heat.

---

## 2. Custom Part, Component, Fastener & Mass-Budget Census

### 2.1 Custom Parts Breakdown (`cad/out/parts.csv` — Verbatim Totals)
- **Total unique custom part IDs:** **56** (**29** left/right mirror pairs, **27** unhanded) -> **88** total physical custom parts across all assemblies (**60** on the legged robot).
- **By assembly module:**
  - **Legs (`L01–L15`):** 15 unique IDs, **32** pieces (`L05` is shared between `hip_roll_link` and `shin`, qty 4 total; all 15 IDs handed).
  - **Torso / Pelvis (`P02, T01–T07, P04`):** 9 unique IDs, **11** pieces (`T01`, `T03` handed; 7 unhanded).
  - **Arms (`A01–A03, A05, A07, A10, A11`):** 7 unique IDs, **14** pieces (all 7 handed).
  - **Head (`H01, H02, H04`):** 3 unique IDs, **3** pieces (all unhanded).
  - **Bench fixtures (`X01–X03, X06–X15`):** 13 unique IDs, **14** pieces (`X03` qty 2).
  - **Pedestal stand (`S01, S02`):** 2 unique IDs, **2** pieces.
  - **Wheeled base (`W01–W07`):** 7 unique IDs, **12** pieces (`W03–W07` handed).
- **By fabrication process (unique IDs / physical pieces):**
  - **CNC (`6061-T6`, JLCCNC):** 18 unique / 37 pieces
  - **Laser flat plate (`6061-T6` / `5052-H32`, SendCutSend & Xometry 0.160 in.):** 21 unique / 29 pieces
  - **Laser + CNC press-brake sheet (`5052-H32`, SendCutSend):** 6 unique / 9 pieces (`L14`, `T01`, `P04`, `T04`, `T05`, `A05`)
  - **MJF 3D print (`PA12 MJF`, JLC3DP):** 3 unique / 3 pieces (`H01`, `H02`, `H04`)
  - **FDM 3D print (makerspace `PETG` / `PA6-CF`):** 7 unique / 8 pieces (`T07`, `X02`, `X03`, `X06`, `X10`, `X11`, `X13`)
  - **Stock hand-cut (`3 mm` 60A–70A neoprene rubber):** 1 unique / 2 pieces (`L15`)
- **By material (unique IDs):** `6061-T6`: 37; `5052-H32`: 8; `PETG`: 4; `PA12 MJF`: 3; `PA6-CF`: 3; `neoprene rubber`: 1.
- **Exported manufacturing artifacts (`cad.export --files`):** **195 files total** = **85** `.step` + **40** `.dxf` + **14** 2D CNC callout `.pdf` (`A02, A03, A07, A11, L01, L02, L05, L06, L10, L11, L12, L13, W06, X12`) + **56** `.png` contact sheets, plus `parts.csv`, `fasteners.csv`, `components.csv`, `tools/mass_table.csv`, `assets/inertials.json`, and `assets/tk1.xml`.
- **Material densities (`cad/lib/part.py`, `cad/lib/fastener_mass.py`, `cad/stand.py`):** 6061-T6 `2.70e-6`, 5052-H32 `2.68e-6`, PA12 MJF `1.01e-6`, PETG `1.27e-6`, PA6-CF `1.17e-6`, TPU 95A `1.21e-6`, neoprene `1.25e-6`, steel `7.85e-6`, PA66 nylon `1.14e-6`, softwood plywood `0.55e-6` kg/mm³.

### 2.2 Bought Components & Fastener Census (`cad/out/components.csv`, `cad/out/fasteners.csv`)
- **Bought components:** **45** unique `(component, group)` rows (**92** total items across all orders; **75** mounted on the legged robot). Keying by `(name, group)` ensures shared actuator models (`RS02`, `RS00`) bill accurately to `leg_actuators`, `arm_actuators`, and `lower module` (`tests/test_neon_2026_12_hardware_cad.py:264–281`).
- **Fasteners:** **60** unique fastener specification rows, totaling **730** pieces across Orders 1–4 (`Order 1: 97`, `Order 2: 294`, `Order 3: 58`, `Order 4: 281`) and **534** fitted pieces on the legged robot (excluding the 5 loose removable zero pins).
- **Legged fastener mass:** **`792.4 g` (`0.7924 kg`)** unrounded exact from `cad.assembly.robot_fasteners()` (`tools/mass_table.csv:90`; `792.16 g` summing rounded per-row `mass_g_each` in `fasteners.csv`).

### 2.3 Mass Budget (`spec/robot.py:446–480`) vs Live CAD Roll-Up
Budget total **`TARGET_MASS_KG = 21.88 kg`** (raised once on 2026-11-21 from `21.15 kg` by `+0.73 kg` for `STRUCTURE_RESERVE_KG` and electronics; rebalanced 2026-12-08 by shifting `0.01 kg` from `grippers` `0.29 -> 0.28` to `fasteners` `0.79 -> 0.80` when `L02`/`L06` RS03 output screws gained DIN 125 M4 washers). **`STRUCTURE_RESERVE_KG = {"P02": 0.13, "L01": 0.16}`** adds `0.13 + 2 × 0.16 = 0.450 kg` inside `cad.assembly.place()` so `assets/inertials.json`, `assets/tk1.xml`, `tools/mass_table.csv`, and `tools.torque_check` all carry the decided Order-4 leg-fix mass reserve (`P02` thickened to 0.25 in. `0.126 kg` + bilateral `L01` flange/ring/web `0.315 kg`).

| Mass Group | Budget Cap (kg) | Live CAD (`mass_table.csv`, kg) | Headroom (kg) | Notes |
|---|---:|---:|---:|---|
| `leg_actuators` | 8.03 | 8.0220 | +0.0080 | 6×RS03, 2×RS06, 2×RS02, 2×RS00 |
| `arm_actuators` | 3.12 | 3.1080 | +0.0120 | 4×RS02, 2×RS00, 4×EL05 |
| `structure` | 5.87 | 5.8698 | +0.0002 | `5.4198 kg` CAD custom parts + `0.4500 kg` `STRUCTURE_RESERVE_KG` |
| `battery` | 1.50 | 1.4900 | +0.0100 | 2× 6S 5000 mAh LiPo (`745 g` each) |
| `electronics` | 1.66 | 1.6435 | +0.0165 | Mini PC, power board, fuse/DIN rail, converters, harness (`400 g`) |
| `head` | 0.23 | 0.2120 | +0.0180 | 2×STS3215 (`110 g`), D435i (`72 g`), stereo cam (`30 g`) |
| `phone` | 0.21 | 0.1990 | +0.0110 | Apple iPhone 16 Pro (`199 g`) |
| `grippers` | 0.28 | 0.2700 | +0.0100 | 2× SO-101 body+STS3215 (`115 g`) + jaw (`20 g`) |
| `hardware` | 0.18 | 0.1678 | +0.0122 | 6×626-2RS, 2×F626-2RS, 8×60 mm + 6×70 mm standoffs |
| `fasteners` | 0.80 | 0.7924 | +0.0076 | 534 fitted fasteners (`cad.lib.fastener_mass`) |
| **TOTAL (Legged)** | **21.88** | **21.7745** *(table)* / **21.7734** *(JSON)* | **+0.1066** | `1.06 g` delta = 0.1 g per-row table rounding (passes `tests/test_neon_2026_12_hardware_cad.py:245`) |

### 2.4 Per-Link CAD Masses & Diagonal Inertias (`assets/inertials.json`, 32/32 `"source": "cad"`)
All 27 legged-robot links (`21.773442 kg`) plus 5 modular lower/wheel bodies:

| Link / Module | Mass (kg) | CoM $(x, y, z)$ (m) | $I_{xx}$ (kg·m²) | $I_{yy}$ (kg·m²) | $I_{zz}$ (kg·m²) |
|---|---:|---|---:|---:|---:|
| `base` (legged torso + `P02` + `0.13 kg` res.) | 6.832224 | `(-0.00280, +0.00056, +0.23359)` | 0.118903 | 0.079716 | 0.048730 |
| `left/right_hip_yaw_link` (each; incl. `0.16 kg` res.) | 1.254548 | `(-0.08505, ±0.00001, +0.01198)` | 0.002515 | 0.003026 | 0.002214 |
| `left/right_hip_roll_link` (each) | 0.193972 | `(-0.03543, ±0.00038, +0.00176)` | 0.000205 | 0.000229 | 0.000347 |
| `left/right_thigh` (each) | 2.202483 | `(0.00000, ±0.00496, -0.11000)` | 0.026490 | 0.027235 | 0.002385 |
| `left/right_shin` (each) | 0.378631 | `(-0.00040, ±0.00314, -0.10621)` | 0.002775 | 0.002375 | 0.000577 |
| `left/right_ankle` (each) | 1.224796 | `(+0.02206, ±0.00293, -0.00000)` | 0.000916 | 0.002945 | 0.002868 |
| `left/right_foot` (each) | 0.221200 | `(+0.02901, ∓0.00001, -0.04267)` | 0.000236 | 0.001101 | 0.001058 |
| `left/right_shoulder_pitch_link` (each) | 0.488766 | `(+0.00111, ∓0.00431, 0.00000)` | 0.000433 | 0.000271 | 0.000344 |
| `left/right_shoulder_roll_link` (each) | 0.328491 | `(+0.00453, ∓0.00000, -0.05850)` | 0.000238 | 0.000260 | 0.000113 |
| `left/right_upper_arm` (each) | 0.425416 | `(0.00000, ±0.00657, -0.07626)` | 0.000481 | 0.000438 | 0.000214 |
| `left/right_forearm` (each) | 0.329163 | `(-0.00000, ±0.00703, -0.12616)` | 0.000794 | 0.000746 | 0.000143 |
| `left/right_hand` (each) | 0.146636 | `(-0.00171, ±0.00094, -0.05052)` | 0.000220 | 0.000238 | 0.000079 |
| `left/right_finger` (each) | 0.020000 | `(+0.00115, 0.00000, -0.03600)` | 0.000018 | 0.000015 | 0.000005 |
| `neck` | 0.073199 | `(-0.01135, -0.00039, +0.03163)` | 0.000017 | 0.000022 | 0.000019 |
| `head` | 0.439814 | `(+0.04448, -0.00067, +0.07731)` | 0.001372 | 0.000865 | 0.000929 |
| *Subtotal: Legged Robot (27 links)* | **21.773442** | — | — | — | — |
| `module:top` (torso base without `P02`/hip yaw) | 5.700227 | `(-0.00331, +0.00068, +0.26025)` | 0.087051 | 0.054379 | 0.040930 |
| `module:stand` (incl. `3.728 kg` plywood) | 8.028053 | `(0.00000, 0.00000, -0.39232)` | 0.427844 | 0.424466 | 0.283008 |
| `module:wheels` (chassis + 2×RS00 + column) | 4.166912 | `(0.00000, 0.00000, -0.31461)` | 0.214519 | 0.189791 | 0.046571 |
| `left/right_wheel` (each: W03/04/06/07 + tyre) | 0.468284 | `(0.00000, ∓0.00065, 0.00000)` | 0.000649 | 0.001279 | 0.000649 |

*(Derived module totals: Top module = `5.700227 + 3.989958 (arms+head+fingers) = 9.690185 kg`; Legs lower = `12.083257 kg`; Wheeled lower = `5.103481 kg`, full wheeled robot = `14.793667 kg`; Top on stand = `17.718238 kg`.)*

---

## 3. Parametric CAD, DFM & Tolerance Architecture

### 3.1 Bench-Reamed IT7 Pilot Bores & Precision CNC Tiers (`cad/lib/build.py:1451–1620`, `docs/build.md:287–306`)
No commodity online CNC or laser vendor used by `tk1` holds IT7 (`10–21 μm` bands) at low cost. To avoid `~$700` in IT7 vendor surcharges while guaranteeing zero bearing-press damage:
1. **Bench-reaming pilots (`REAM_STOCK = 0.2 mm`):** `undersize_bores()` (`cad/lib/build.py:1477–1520`) shrinks every full-360° concave cylindrical H7 bearing/zero-pin bore and round F7 dowel hole directly in exported `.step` and `.dxf` files (`Ø19 H7 -> 18.8 mm`, `Ø4 H7 / 4 F7 -> 3.8 mm`, `Ø3 F7 -> 2.8 mm`) while leaving 180° locating slots, free holes, and blind depths untouched. Builders ream on assembly with `19 H7`, `4 H7`, `4 F7`, and `3 F7` chucking reamers.
2. **ISO 286-2 slip-fit dowel mating:** Over an ISO 2338 `m6` dowel (`Ø3: +0.002..+0.008 mm`; `Ø4: +0.004..+0.012 mm`), an `F7` hole (`Ø3: +0.006..+0.016 mm`; `Ø4: +0.010..+0.022 mm`) guarantees slip fit (`-0.002 mm` tight hand push worst-case to `+0.018 mm` loose).
3. **Two-pin locating pattern vs three-pin torque pattern:**
   - **Located joints (`A02`, `A11`, `W06`, `L13`):** 1 round F7 hole (modeled `-0.2 mm`), 1 non-reamable elongated slot (`LOCATING_SLOT = 0.3 mm` longer toward pin 1) ordered on JLCCNC's `±0.02 mm` (`CNC_LINEAR_TOL = 0.02 mm`) precision CNC tier with an attached 2D callout PDF (`LOCATING_SLOT_WIDTH`: `3.030 ±0.020 mm` = `3.010..3.050 mm` -> `>= +0.002 mm` clearance over `3.008 mm` max `m6` pin; `4.035 ±0.020 mm` = `4.015..4.055 mm` -> `>= +0.003 mm` over `4.012 mm` max `m6` pin), and the 3rd pin hole opened by `FREE_PIN_OPEN = 0.2 mm` (`3.2` / `4.2 mm`) taking no pin.
   - **Three-pin torque joints (`L01`, `L02`, `L05`, `L06`, `L12`):** All three round holes modeled at `3.8 mm`, true position called out to `±0.02 mm` on 2D PDFs, reamed to `4 F7`, dry-fitted into the actuator's oversized (`+0.05..+0.10 mm`) pin holes while Loctite 603 cures so wet clearance absorbs CNC pitch error.
   - **EL05 precision stack tier (`A03`, `A07`):** Stack `5.60 ±0.05 mm` (`STACK_TOLERANCE = 0.05 mm`) called out on `A03.pdf` and `A07.pdf` (`±0.05 mm` JLCCNC tier); fixed drive-pin holes `Ø4.10 mm` blind to `fixed_pin_hole_depth(EL05) = 2.7 + 0.8 = 3.50 mm` (`FIXED_PIN_CLEARANCE = 0.8 mm`, clearing the `3.0 mm` chamfered pin tip on `el05.stp` by `0.50 mm`).
4. **Stock ISO 2338 Dowel Sizing (`cad/lib/build.py:1571–1620`, `DOWEL_LENGTH_TOL = ±0.5 mm`):**
   - Single-part open (`spacer=0, capped=False`): $L - 0.5 \ge h_{\text{pin}} + 2.0$ and $L + 0.5 \le h_{\text{pin}} + t_{\text{part}}$.
   - Two-part torque stack (`spacer > 0`, e.g., `L05+L02`, `L05+L06`, `L12+L06`): $L - 0.5 \ge h_{\text{pin}} + t_{\text{spacer}} + \delta_{\text{spacer}} + 3.0$ (guaranteeing `>= 2.2 mm` cylindrical wall past ISO 2338 end chamfer) and $L + 0.5 \le h_{\text{pin}} + t_{\text{part}} + \text{max\_proud}$ (`1.0 mm`).
   - Capped locating adapter (`capped=True`, e.g., `A11`, `L13`, `W06`): $L + 0.5 \le h_{\text{pin}} + t_{\text{part}} - (\text{cap\_tol} + 0.20)$ (`cap_tol = 0.20 mm`) so a thin adapter can never jack the driven plate off its seat.

### 3.2 Sheet-Metal Bend Allowance, Relief & Die-Rule Equations (`cad/lib/sheet.py:38–111`)
Folded 3D parts (`T01`, `P04`, `T04`, `T05`, `A05`, `L14`) are modeled with sharp 90° corners for assembly clearances, then unfolded to 2D DXFs (`CUT` and `BEND` layers) using SendCutSend's published 5052-H32 bending parameters:
- **0.080 in. (`2.032 mm`) 5052-H32 (`P04`, `T04`, `T05`):** effective inside radius $r = 0.038\text{ in.} = 0.9652\text{ mm}$, $K = 0.48$, die width $W_{\text{die}} = 0.472\text{ in.} = 11.989\text{ mm}$ (published bend deduction `0.116 in.`).
- **0.125 in. (`3.175 mm`) 5052-H32 (`T01`, `A05`, `L14`):** effective inside radius $r = 0.125\text{ in.} = 3.175\text{ mm}$, $K = 0.44$, die width $W_{\text{die}} = 0.630\text{ in.} = 16.002\text{ mm}$ (published bend deduction `0.216 in.`).
- **Exact unfolding and relief equations (`cad/lib/sheet.py:85–111`):**
  $$\rho = r + \frac{t}{2}, \qquad BA = \frac{\pi}{2}(r + K\,t), \qquad \text{inset} = \rho - \frac{BA}{2}$$
  $$d_{\text{relief}} = t + r + 0.02\text{ in.}\;(0.508\text{ mm}), \qquad d_{\text{relief,cut}} = \text{inset} + d_{\text{relief}} + 0.1\text{ mm}$$
- **Die-clearance & inside-fillet rules (`tests/test_bend_rule.py`):** Every hole/cutout (including countersink major diameters via `countersink_majors()`) stays $\ge W_{\text{die}}/2$ from every bend line, and no placed component enters any `bend_keep_outs()` $r \times r$ inside-bend fillet prism (`FILLET_CLEARANCE = 0.5 mm` on torso tray rear notches).

### 3.3 Vendor Countersink Cones vs ISO 10642 (`cad/lib/build.py:112–137, 299–322, 1053–1059`)
SendCutSend's countersinking service cuts one fixed 90° cone per screw size (`VENDOR_CONES`) and resizes the hole beneath it (`VENDOR_CONE_MINOR`):

| Thread | ISO 10642 Cut $D_{\text{csk}}$ (mm) | ISO 10642 $d_{k,\text{theo}}$ / $d_{k,\min}$ (mm) | SendCutSend Cone $D_{\text{cone}}$ × Depth (mm) | SendCutSend Minor Ø (mm) | Nominal `head_seat` in Vendor Cone (mm) |
|---|---:|---|---:|---:|---:|
| M3 | 6.90 | 6.72 / 5.54 | 6.00 × 1.35 | 3.18 | `-0.36` (0.36 mm proud; `T01`, `A05`, `X08`) |
| M4 | 9.20 | 8.96 / 7.53 | 8.00 × 1.93 | 4.04 | `-0.48` (0.48 mm proud; `X01`); M3 in M4 cone = `+0.64` sunk (`X07`, `X09`) |
| M8 | 17.90 | 17.92 / 15.24 | 16.00 × 3.94 | 8.00 | `-0.96` (not used: `S01`/`S02` 70% > 60% limit & `S02` 14.17 in. > 14 in. max; cut on drill press) |

---

## 4. Mathematical Framework: VDI 2230 Dual-Bound Nut Factor & Conical $K_{\text{csk}}$ Derivation

### 4.1 Torque-Preload Law & Head-Geometry Nut Factors (`cad/lib/build.py:1237–1275`)
The fundamental torque-preload relation (with nominal screw diameter $d$ in metres and tightening torque $T$ in N·m) is:
$$F = \frac{T}{K \cdot d}$$
Because thread stripping worsens at *high* preload (low friction) whereas joint slip, bending separation, and catch-load retention worsen at *low* preload (high friction), `tk1` enforces **dual-bound auditing** via `nut_factor(head, bound)`:
- **Strip-bound (upper preload bound, wet Loctite 243 / black-oxide 12.9 steel into 6061-T6):** uses $K_{\min}$ to compute $F_{\max} = T / (K_{\min}\,d)$.
- **Clamp-bound (lower preload bound, dry/unlubricated steel on aluminum):** uses $K_{\max}$ to compute $F_{\min} = T / (K_{\max}\,d)$.

Under **VDI 2230 Part 1** (and **ECSS-E-HB-32-23A**), decomposing total tightening torque into thread helix, 60° ISO metric thread-flank friction ($\sec 30^\circ / 2 = 0.57735$), and under-head bearing friction gives:

1. **Flat-collar socket head (ISO 4762, bearing plane perpendicular to axis, $\alpha = 90^\circ$):**
   $$K_{\text{sock}} = \frac{1}{d}\left[\frac{P}{2\pi} + 0.57735\,d_2\,\mu_t + \frac{D_{w,\text{sock}}}{2}\,\mu_b\right], \qquad D_{w,\text{sock}} = \frac{d_{k,\text{sock}} + d_h}{2}$$
2. **90° conical countersunk flat head (ISO 10642, included cone angle $\lambda = 90^\circ$, half-angle $\alpha = 45^\circ$):**
   Normal force on the conical seat increases by $1/\sin(\alpha) = 1/\sin(45^\circ) = \sqrt{2} \approx 1.41421$, and the effective bearing diameter $D_{w,\text{csk}} = (d_{k,\text{csk}} + d_h)/2$ is simultaneously wider than a socket collar:
   $$K_{\text{csk}} = \frac{1}{d}\left[\frac{P}{2\pi} + 0.57735\,d_2\,\mu_t + \frac{D_{w,\text{csk}}}{2}\,\frac{\mu_b}{\sin 45^\circ}\right] = \frac{1}{d}\left[\frac{P}{2\pi} + 0.57735\,d_2\,\mu_t + \frac{\sqrt{2}}{2}\,D_{w,\text{csk}}\,\mu_b\right]$$

### 4.2 Analytical $\mu$-Inversion & ISO 10642 Head-Band Sensitivity (Verified Math)
Using ISO 724 pitch diameters ($d_2 = d - 0.64952\,P$: M3 $P=0.5, d_2=2.675\text{ mm}$; M4 $P=0.7, d_2=3.545\text{ mm}$), clearance holes ($d_h = 3.4 / 4.5\text{ mm}$), ISO 4762 heads ($d_k = 5.5 / 7.0\text{ mm} \Rightarrow D_{w,\text{sock}} = 4.45 / 5.75\text{ mm}$), and ISO 10642 theoretical heads ($d_k = 6.72 / 8.96\text{ mm} \Rightarrow D_{w,\text{csk}} = 5.06 / 6.73\text{ mm}$):

| Thread & Regime | Friction $\mu = \mu_t = \mu_b$ | Flat Collar $K_{\text{sock}}$ | 90° Cone $K_{\text{csk}}$ (max $d_k$) | Conical Penalty $K_{\text{csk}} / K_{\text{sock}}$ |
|---|---:|---:|---:|---:|
| M3 (wet Loctite strip eq.) | 0.0909 | 0.1407 | 0.1817 | 1.291× |
| M3 (dry clamp eq.) | 0.1395 | 0.2018 | 0.2647 | 1.312× |
| M3 (upper dry aluminum) | 0.1500 | 0.2150 | 0.2826 | 1.315× |
| M4 (wet Loctite strip eq.) | 0.0909 | 0.1397 | 0.1825 | 1.306× |
| M4 (dry clamp eq.) | 0.1395 | 0.1995 | 0.2652 | 1.329× |
| M4 (upper dry aluminum) | 0.1500 | 0.2124 | 0.2831 | 1.333× |

**ISO 10642 M4 head-diameter band sensitivity ($d_h = 4.5\text{ mm}$):**
- Minimum actual head $d_{k,\min} = 7.53\text{ mm}$ ($D_w = 6.015\text{ mm}$): $K_{\text{csk}} = 0.1710$ ($\mu=0.0909$), $0.2476$ ($\mu=0.1395$), $0.2641$ ($\mu=0.15$).
- Nominal head $d_{k,\text{nom}} = 8.00\text{ mm}$ ($D_w = 6.250\text{ mm}$): $K_{\text{csk}} = 0.1748$ ($\mu=0.0909$), $0.2534$ ($\mu=0.1395$), $0.2703$ ($\mu=0.15$).
- Theoretical maximum head $d_{k,\text{theo}} = 8.96\text{ mm}$ ($D_w = 6.730\text{ mm}$): $K_{\text{csk}} = 0.1825$ ($\mu=0.0909$), $0.2652$ ($\mu=0.1395$), $0.2831$ ($\mu=0.15$).

**Canonical Dual-Bound Constants Enforced in `cad/lib/build.py:1237–1275` (`nut_factor(head, bound)`):**
$$K_{\text{strip,sock}} = 0.14 \;<\; K_{\text{strip,csk}} = 0.175 \;<\; K_{\text{clamp,sock}} = 0.20 \;<\; K_{\text{clamp,csk}} = 0.28$$
*(Why this mattered in Round 11 (`NEON-R11-1` / `OPUS-R11-1`): prior to Round 11, all flat-head joints were audited with flat-collar $K = 0.14..0.20$. On undowelled `A01+A10 -> RS02` at `1.3 N·m`, real 90° cone friction cut dry preload from `1625 N` to `1161 N` and friction torque from `17.55 N·m` down to `12.5 N·m < 17.0 N·m` RS02 peak. Adopting $K_{\text{csk}} = 0.175..0.28$ raised `A01_OUTPUT_TORQUE` to `1.8 N·m` and `RS00_HOUSING_TORQUE` to `0.6 N·m`, restoring full peak-torque friction margin while keeping strip ratios $\le 0.61\times$ and $\le 0.48\times$ respectively.)*

### 4.3 Thread-Strip, Friction-Torque, Bottoming & Full-Thread Engagement Equations
1. **Conservative 6061-T6 internal thread strip strength (`cad/lib/build.py:1278, 1368`):**
   $$F_{\text{strip}} = 0.6\,\pi\,d\,L_{\text{full,min}}\,\tau_{\text{Al}}, \qquad \tau_{\text{Al}} = \text{AL\_THREAD\_SHEAR\_MPA} = 186.0\text{ MPa}$$
   Enforced strip-ratio ceiling:
   $$\frac{F_{\max}(K_{\text{strip}})}{F_{\text{strip}}} \le \rho_{\max}, \qquad \rho_{\max} = \begin{cases} 0.70 & \text{robot RS03/RS06/RS02/RS00 \& W05 joints} \\ 0.50 & \text{all bench fixtures \& EL05 joints} \end{cases}$$
   In `output_screw()` (`cad/lib/build.py:1289–1402`), **every** actuator model (`OUTPUT_TORQUE_DEFAULTS = {"RS03": (1.3, 0.70), "RS06": (1.3, 0.70), "RS02": (1.3, 0.70), "RS00": (0.4, 0.70), "EL05": (0.35, 0.50)}`) automatically computes the required full-thread length:
   $$L_{\text{full,req}} = \frac{T / (K_{\text{strip,sock}}\,d/1000)}{\rho_{\max}\cdot 0.6\,\pi\,d\,\tau_{\text{Al}}}$$
   and enforces $L_{\text{full,min}} \ge \max(L_{\text{full,req}},\,n_{P,\min}P)$ directly inside `screw_fit()`.
2. **Joint faying friction torque (bolted circle of $n$ screws on diameter $\text{PCD}$ in mm, aluminum-on-aluminum $\mu_f = 0.15$):**
   $$T_{\text{fric}} = n\,\mu_f\,F_{\min}(K_{\text{clamp}})\,\frac{\text{PCD}}{2000}$$
3. **Worst-case blind-hole bottoming & short full-thread engagement (`cad/lib/build.py:229–415, 1204–1310`):**
   - ISO 4759-1 grade A $\pm\delta_{js15}(L)$ half-band: `<=6: 0.24`, `<=10: 0.29`, `<=18: 0.35`, `<=30: 0.42`, `<=50: 0.50`, `<=80: 0.60 mm`.
   - ISO 4753 incomplete screw point: `POINT_PITCHES = 2` ($2P$). Bottoming tap chamfer (DIN 2197 form C): `TAP_POINT_PITCHES = 3` (`full_thread(thread, drilled) = drilled - 3P`).
   - Nominal engagement limits: $e_{\text{nom}} = L - g \ge \alpha_D\,d$ ($\alpha_D = 1.0$ default, `0.5` EL05) and $e_{\text{nom}} \le h_{\text{thread}} - 0.6\text{ mm}$ (`BOTTOM_CLEARANCE = 0.6`).
   - **Socket head (`screw_fit`):** With effective stack $g_{\text{eff}} = g + w\,h_w$ and tolerance $\delta_{\text{eff}} = \delta_{\text{stack}} + w\,\delta_w$ ($w \in \{0,1\}$, DIN 125 `WASHER_TOL`: M2/M3 `±0.05`, M4/M5 `±0.10`, M6/M8 `±0.20 mm`):
     $$e_{\text{deep}} = (L - g_{\text{eff}}) + \delta_{js15}(L) + \delta_{\text{eff}} \le h_{\text{thread}} - 0.2\text{ mm}\;(\text{MIN\_BOTTOM\_GAP})$$
     $$L_{\text{full,min}} = (L - \delta_{\text{short}}) - (g_{\text{eff}} + \delta_{\text{eff}}) - 2P \ge n_{P,\min}\,P \quad (n_{P,\min} = 2.5\text{ default};\; \delta_{\text{short}} = 0\text{ if sorted})$$
   - **Flat head (`flat_head` & `flat_head_reach`):** With `head_seat` $= (D_{\text{cone}} - d_{k,\text{theo}})/2$, `seated_grip` $g_s = t_{\text{plate}} - \text{head\_seat}$ (or $t_{\text{plate}}$ for ISO cones), and `head_sink` $= (D_{\text{csk}} - d_{k,\min})/2$ (ISO) or $(d_{k,\text{theo}} - d_{k,\min})/2$ (vendor cone):
     $$r_{\max} = L + \delta_{js15}(L) - (g_s - \delta_{\text{plate}}) + \text{head\_sink} \le h_{\text{thread}} - 0.2\text{ mm} \quad (\text{blind only})$$
     $$L_{\text{full,min}} = (L - \delta_{js15}(L)) - (g_s + \delta_{\text{plate}}) - 2P \ge n_{P,\min}\,P \quad (\text{enforced for both blind and } \texttt{through=True})$$
4. **Waist Clinch-Nut Engagement & Hoist Catch Load (`cad/waist.py:61–147`):**
   - `PEM S-M4-0` barrel projection $T = 2.00 \pm 0.25\text{ mm}$ (`NUT_BELOW_MIN = 1.75`, `NUT_BELOW_MAX = 2.25 mm`), clinched shank $A_{\min} = 0.69\text{ mm}$, $A_{\max} = 0.77\text{ mm}$, torque-out $T_{\text{out}} = 2.37\text{ N·m}$ in 5052-H34.
   - Worst-case tip & full thread (`worst_case_engagement`):
     $$\text{tip}_{\min} = (L - g_{\text{stack}} - t_{\text{plate}}) - \delta_{js15}(L) - (\delta_{\text{tab}} + \delta_{\text{plate}} + w\,\delta_w) \ge T_{\max} = 2.25\text{ mm}$$
     $$L_{\text{full,clinch}} = \min\!\big(A_{\min} + T_{\min},\; A_{\min} + \text{tip}_{\min} - 2P\big) \ge 2.5P = 1.75\text{ mm}$$
   - Hoist catch load per tab (`HOIST_CATCH = 1600.0 N`, $7.45\times$ budget weight):
     $$F_{\text{catch/tab}} = \frac{1600.0 \times \sum_{g \in \{\text{leg\_act, struct, hw, fast}\}} M_{\text{cap},g}}{4 \times 21.88} = \frac{1600.0 \times 14.88}{4 \times 21.88} = 272.03\text{ N}$$
   - At `TAB_TORQUE = 1.5 N·m` (`0.633x` torque-out `<= 0.70x`), dry clamp preload $F_{\min}(K=0.20) = 1875.0\text{ N} = 6.89\times F_{\text{catch/tab}}$.

---

## 5. Complete Joint-by-Joint Torque, Preload, Strip & Friction Verification Tables

### 5.1 Actuator Output-Flange Joints (Robot, Wheeled Base & Bench Fixtures)
All socket-head output joints use $K_{\text{strip}} = 0.14$, $K_{\text{clamp}} = 0.20$; undowelled flat-head `A01+A10 -> RS02` uses conical $K_{\text{csk}} = 0.175..0.28$. All aluminum strip loads use $\tau_{\text{Al}} = 186.0\text{ MPa}$ and faying $\mu_f = 0.15$.

| Joint / Parts | Actuator (Thread Depth) | Fastener (`n×`) & Dowels | Stack $\pm$ Tol (mm) | Deepest / Lim (mm) | $L_{\text{full,min}}$ (mm / P) | $F_{\text{strip}}$ (N) | Torque (N·m) | $F_{\max}$ (N) & Strip Ratio | $F_{\min}$ (N) | $T_{\text{fric}}$ (N·m) vs Joint Demand |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **A01+A10 → RS02** (shoulder pitch) | RS02 (`7.0*` draw / `6.0` STEP) | `6×` ISO 10642 `M4×16` flat (0 pins) | `10.925 ± 0.300` | `6.560 / 6.80` | `3.025` (`4.32P`) | 4243 | **1.8** (`A01_OUTPUT_TORQUE`) | 2571 (**0.606×** $\le 0.70$) | 1607 | **17.36** (> 17.0 peak; **1.93×** `9.0` arm lim) |
| **L01 → RS02** (hip yaw) | RS02 (`6.0` STEP) | `6×` ISO 4762 `M4×12` c'bore (3×Ø4×16) | `7.125 ± 0.100`† | `5.325 / 5.80` | `3.025` (`4.32P`) | 4243 | **1.3** (`RS_M4_OUTPUT_TORQUE`) | 2321 (**0.547×** $\le 0.70$) | 1625 | **17.55** (> 17.0 peak) + 3 pins |
| **A02 → RS02** (shoulder roll) | RS02 (`6.0` STEP) | `6×` ISO 4762 `M4×12` (2×Ø4×12 loc.) | `7.600 ± 0.100`† | `4.850 / 5.80` | `2.550` (`3.64P`) | 3576 | **1.3** (`RS_M4_OUTPUT_TORQUE`) | 2321 (**0.649×** $\le 0.70$) | 1625 | **17.55** (> 17.0 peak; 1.95× `9.0` arm lim) |
| **L02 → RS03** (hip roll) | RS03 (`6.0`) | `6×` ISO 4762 `M4×8` c'bore (3×Ø4×14) | `3.664 ± 0.100`‡ | `4.726 / 5.80` | `2.546` (`3.64P`) | 3571 | **1.3** (`RS_M4_OUTPUT_TORQUE`) | 2321 (**0.650×**; ‡`0.706×`) | 1625 | **22.23** + 3 pins carry 60 N·m peak |
| **L02+L05 → RS03** (hip pitch) | RS03 (`6.0`) | `6×` ISO 4762 `M4×12 + W` (3×Ø4×14) | `7.428 ± 0.300` | `5.222 / 5.80` | `2.522` (`3.60P`) | 3537 | **1.3** (`RS_M4_OUTPUT_TORQUE`) | 2321 (**0.656×** $\le 0.70$) | 1625 | **22.23** + 3 pins carry 60 N·m peak |
| **L06+L05 → RS03** (knee) | RS03 (`6.0`) | `6×` ISO 4762 `M4×12 + W` (3×Ø4×14) | `7.428 ± 0.300` | `5.222 / 5.80` | `2.522` (`3.60P`) | 3537 | **1.3** (`RS_M4_OUTPUT_TORQUE`) | 2321 (**0.656×** $\le 0.70$) | 1625 | **22.23** + 3 pins carry 60 N·m peak |
| **L06+L12 → RS06** (ankle pitch) | RS06 (`6.0*` draw / `4.7` STEP) | `6×` ISO 4762 `M4×12` (3×Ø4×12) | `7.628 ± 0.200` | `4.922 / 5.80` | `2.422` (`3.46P`) | 3397 | **1.3** (`RS_M4_OUTPUT_TORQUE`) | 2321 (**0.683×** $\le 0.70$) | 1625 | **17.55** + 3 pins carry 36 N·m peak |
| **A05+A11 → RS00** (elbow) | RS00 (`5.0`) | `6×` ISO 4762 `M3×14` (2×Ø3×8 loc.) | `10.125 ± 0.227`† | `4.452 / 4.80` | `2.298` (`4.60P`) | 2417 | **0.4** (`RS00_OUTPUT_TORQUE`) | 952 (**0.394×** $\le 0.70$) | 667 | **8.10** (> `5.0` arm lim; 2.25× `3.6` stall) |
| **L14+L13 → RS00** (ankle roll) | RS00 (`5.0`) | `6×` ISO 4762 `M3×14` (2×Ø3×10 loc.) | `10.925 ± 0.227`† | `3.652 / 4.80` | `1.498` (`3.00P`) | 1576 | **0.4** (`RS00_OUTPUT_TORQUE`) | 952 (**0.604×** $\le 0.70$) | 667 | **8.10** (> 2.25× `3.6` stall; 1.62× `5.0` rated) |
| **W03/4/7+W06 → RS00** (wheel) | RS00 (`5.0`) | `6×` ISO 4762 `M3×25 + W` (2×Ø3×10 loc.) | `21.550 ± 0.709`‡ | `4.579 / 4.80` | `1.321` (`2.64P`)‡ | 1390‡ | **0.4** (`RS00_OUTPUT_TORQUE`) | 952 (**0.685×**; ‡`0.741×`) | 667 | **8.10** (> 2.25× `3.6` stall) |
| **A03 / A07 → EL05** (arm yaw / wrist) | EL05 (`3.0`) | `6×` `M4×8` sorted (`A07`: `dk=5.5`) (3 fixed) | `5.600 ± 0.050` | `2.740 / 2.80` | `0.950` (`1.36P`) | 1332 | **0.35** (`EL05_OUTPUT_TORQUE`) | 625 (**0.469×** $\le 0.50$) | 438 | **4.72** + 3 pins; `438 N > 330 N` bending @ 6 N·m |
| **C3 EL05 gauge bar** | EL05 (`3.0`) | `2×` `M4×12` sorted + `0.5 mm` DIN 988 | `9.850 ± 0.150` | `2.650 / 2.80` | `0.600` (`0.86P`) | 841 | **≤ 0.20** (finger-tight, no Loctite) | 357 (**0.424×** $\le 0.50$) | 250 | Static zero-angle gauge only (never `0.35 N·m` = `0.74×`) |
| **X12 → RS00** (bench converter) | RS00 (`5.0`) | `6×` ISO 4762 `M3×8` c'bore | `4.450 ± 0.100` | `3.940 / 4.80` | `2.160` (`4.32P`) | 2272 | **0.4** (`RS00_OUTPUT_TORQUE`) | 952 (**0.419×** $\le 0.50$) | 667 | **8.10** (> 2.25× `3.6` C4 stall) |
| **X02 → X12** (bench lever) | X12 (`7.85` thru) | `6×` ISO 4762 `M4×12` | `6.200 ± 0.200` | `6.350 / 6.85` | `3.850` (`5.50P`) | 5399 | **1.2** (`X12_TORQUE`) | 2143 (**0.397×** $\le 0.50$) | 1500 | **16.20** (> 14.0 RS00 peak) |
| **X02 → RS03** (bench C4) | RS03 (`6.0`) | `6×` ISO 4762 `M4×12 + W` | `7.000 ± 0.300` | `5.650 / 5.80` | `2.950` (`4.21P`) | 4137 | **0.8** (`BENCH_OUTPUT_TORQUE`) | 1429 (**0.345×** $\le 0.50$) | 1000 | **13.68** (> 13.0 stall; `29 MPa` PA6-CF bearing) |
| **X02+X11 → RS02** (bench C4) | RS02 (`6.0` STEP) | `6×` ISO 4762 `M4×16` | `11.050 ± 0.400` | `5.700 / 5.80` | `2.800` (`4.00P`) | 3927 | **0.8** (`BENCH_OUTPUT_TORQUE`) | 1429 (**0.364×** $\le 0.50$) | 1000 | **10.80** (> 6.0 stall; `29 MPa` PA6-CF bearing) |
| **X02+X10 → RS06** (bench C4) | RS06 (`4.7` STEP) | `6×` ISO 4762 `M4×18 + W` sorted | `14.350 ± 0.500` | `4.500 / 4.50` | `1.750` (`2.50P`) | 2454 | **0.65** (`BENCH_RS06_OUTPUT_TORQUE`) | 1161 (**0.473×** $\le 0.50$) | 813 | **8.77** (> 8.0 stall; `24 MPa` PA6-CF bearing) |
| **X14+X15 → RS03** (C4a proof) | RS03 (`6.0`) | `6×` ISO 4762 `M4×20` sorted | `15.875 ± 0.686` | `5.231 / 5.80` | `2.039` (`2.91P`) | 2860 | **0.75** (`BENCH_LEVER_TORQUE`) | 1339 (**0.468×** $\le 0.50$) | 938 | Pure bending: `938 N > 877 N` bolt tension @ 40 N·m |
| **X14+X15+X11 → RS02** (C4a proof) | RS02 (`6.0` STEP) | `6×` ISO 4762 `M4×25` sorted | `20.725 ± 0.886` | `5.581 / 5.80` | `1.989` (`2.84P`) | 2790 | **0.75** (`BENCH_LEVER_TORQUE`) | 1339 (**0.480×** $\le 0.50$) | 938 | Pure bending: `938 N > 556 N` bolt tension @ 20 N·m |

*\*`A01+A10->RS02` and `L06+L12->RS06` rely on C3 confirming drawing depth (`7.0 / 6.0 mm`); held open by strict xfails (`tests/test_actuator_interfaces.py:96–125`).*
*‡Open Round 12 finding `NEON-R12-1`: under ISO 2768-1 Table 1 class `m` (`±0.20 mm` for `>6..30 mm`), `W06` (`8.35 mm`) drops to `1.221 mm` (`2.44P`) and `0.741×` strip, and `L02` roll (`8.564 mm` wall / `3.664 mm` web at `±0.30 mm`) reaches `0.706×` strip (see §9.2). †Secondary `>6 mm` CNC parts audited at `±0.10 mm` (`L01`, `A02`, `A11`, `L13`).*

### 5.2 Actuator Housing-Mount Flat-Head Joints (Conical $K_{\text{csk}} = 0.175..0.28$)

| Joint / Parts | Actuator (PCD / Depth) | Fastener (`n×`) & Cone | Seated Grip $\pm$ Tol (mm) | Max Reach / Lim (mm) | $L_{\text{full,min}}$ (mm / P) | $F_{\text{strip}}$ (N) | Torque (N·m) | $F_{\max}$ (N) & Strip Ratio | $F_{\min}$ (N) | $T_{\text{fric}}$ (N·m) vs Peak |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **T01+T03 → RS02** (shoulder pitch) | RS02 (`73.0 / 8.0`) | `9×` `M3×14` (SCS M3 cone) | `8.285 ± 0.305` | `6.960 / 7.80` | `4.060` (`8.12P`) | 4271 | **1.0** (`M3_HOUSING_TORQUE`) | 1905 (**0.446×**) | 1190 | **58.66** (3.45× 17.0 peak) |
| **P02 → RS02** (hip yaw) | RS02 (`73.0 / 8.0`) | `9×` `M3×10` (ISO) | `4.064 ± 0.152` | `7.058 / 7.80` | `4.494` (`8.99P`) | 4726 | **1.0** (`M3_HOUSING_TORQUE`) | 1905 (**0.403×**) | 1190 | **58.66** (3.45× 17.0 peak) |
| **A01 → RS02** (shoulder roll) | RS02 (`73.0 / 8.0`) | `9×` `M3×10` (ISO) | `5.000 ± 0.100` | `6.070 / 7.80` | `3.610` (`7.22P`) | 3797 | **1.0** (`M3_HOUSING_TORQUE`) | 1905 (**0.502×**) | 1190 | **58.66** (3.45× 17.0 peak) |
| **X09 → RS02** (bench ring) | RS02 (`73.0 / 8.0`) | `9×` `M3×12` (SCS M4 cone) | `5.710 ± 0.305` | `7.535 / 7.80` | `4.635` (`9.27P`) | 4875 | **1.0** (`M3_HOUSING_TORQUE`) | 1905 (**0.391×** $\le 0.50$) | 1190 | **58.66** (3.45× 17.0 peak) |
| **L08 → RS06** (ankle pitch) | RS06 (`82.0 / 8.5`) | `8×` `M3×10` (ISO) | `4.064 ± 0.152` | `7.058 / 8.30` | `4.494` (`8.99P`) | 4726 | **1.0** (`M3_HOUSING_TORQUE`) | 1905 (**0.403×**) | 1190 | **58.57** (1.63× 36.0 peak) |
| **X07 → RS06** (bench ring) | RS06 (`82.0 / 8.5`) | `8×` `M3×12` (SCS M4 cone) | `5.710 ± 0.305` | `7.535 / 8.30` | `4.635` (`9.27P`) | 4875 | **1.0** (`M3_HOUSING_TORQUE`) | 1905 (**0.391×** $\le 0.50$) | 1190 | **58.57** (1.63× 36.0 peak) |
| **A02 → EL05** (arm yaw rear) | EL05 (`38.5 / 8.0`) | `4×` `M3×10` (ISO) | `5.000 ± 0.100` | `6.070 / 7.80` | `3.610` (`7.22P`) | 3797 | **1.0** (`M3_HOUSING_TORQUE`) | 1905 (**0.502×**) | 1190 | **13.75** (2.29× 6.0 peak) |
| **A05 → EL05** (wrist roll rear) | EL05 (`38.5 / 8.0`) | `4×` `M3×10` (SCS M3 cone) | `3.535 ± 0.127` | `7.472 / 7.80` | `5.048` (`10.10P`) | 5310 | **1.0** (`M3_HOUSING_TORQUE`) | 1905 (**0.359×**) | 1190 | **13.75** (2.29× 6.0 peak) |
| **L10 / A03 / W05 → RS00** (robot) | RS00 (`50.0 / 5.0`) | `6×` `M3×10` (ISO) | `6.350 ± 0.100`‡ | `4.720 / 4.80`‡ | `2.260` (`4.52P`) | 2377 | **0.6** (`RS00_HOUSING_TORQUE`) | 1143 (**0.481×**; 0.60× @ 0.14) | 714 | **16.07** (> 14.0 peak) |
| **X08 → RS00** (bench ring) | RS00 (`50.0 / 5.0`) | `6×` `M3×10` (SCS M3 cone) | `6.710 ± 0.305` | `4.475 / 4.80` | `1.695` (`3.39P`) | 1783 | **0.35** (`BENCH_RS00_HOUSING_TORQUE`) | 667 (**0.374×** $\le 0.50$) | 417 | **9.37** (2.60× 3.6 stall; 1.87× 5.0 rated) |
| **L01 → RS03** (hip roll) | RS03 (`98.0 / 8.0`) | `8×` `M4×10` (ISO) | `4.064 ± 0.100` | `7.161 / 7.80` | `4.146` (`5.92P`) | 5814 | **2.2** (`M4_HOUSING_TORQUE`) | 3143 (**0.541×**) | 1964 | **115.50** (1.93× 60.0 peak) |
| **L03 → RS03** (hip pitch / knee) | RS03 (`98.0 / 8.0`) | `8×` `M4×10` (ISO) | `4.064 ± 0.152` | `7.213 / 7.80` | `4.094` (`5.85P`) | 5741 | **2.2** (`M4_HOUSING_TORQUE`) | 3143 (**0.547×**) | 1964 | **115.50** (1.93× 60.0 peak) |
| **X01 → RS03** (bench plate) | RS03 (`98.0 / 8.0`) | `8×` `M4×12` (SCS M4 cone) | `6.830 ± 0.305` | `6.540 / 7.80` | `3.115` (`4.45P`) | 4369 | **1.2** (`BENCH_M4_HOUSING_TORQUE`) | 1714 (**0.392×** $\le 0.50$) | 1071 | **63.00** (> 60.0 peak; > 5.2× C4a 204 N/bolt) |
| **X01 → X07/X08/X09** (rings) | Thru (`98.0 / 6.35`) | `8×` `M4×12` (`through=True`) | `6.830 ± 0.305` | thru open air | `3.115` (`4.45P`) | 4369 | **1.2** (`BENCH_M4_HOUSING_TORQUE`) | 1714 (**0.392×** $\le 0.50$) | 1071 | **63.00** (same 8×M4×12 as RS03 on X01) |

*‡Open Round 12 finding `NEON-R12-1`: on `L10`, `A03`, and `W05` (`6.35 mm > 6.0 mm`), true ISO 2768-m `±0.20 mm` increases worst-case `M3×10` reach from `4.720 mm` to **`4.820 mm > 4.800 mm`** (`MIN_BOTTOM_GAP = 0.20 mm` violated; see §9.2).*

### 5.3 Structural, Chassis, Clinch-Nut & Non-Actuator Fastener Joints (`docs/build.md:326–347`)

| Joint | Fastener (`n×`) & Thread Target | Torque (N·m) | Preload / Strength / Clearance Proof | Threadlocker |
|---|---|---:|---|---|
| **W05 → W01** (wheel motor mount) | `4×` `M5×14 + DIN 125 W` into `6.35 mm` 6061-T6 (`MOUNT_FOOT = 8.0 ± 0.20 mm`) | **2.0** (`W05_MOUNT_TORQUE`) | $L_{\text{full,min}} = 2.75\text{ mm}$ (`3.44P`), $F_{\text{strip}} = 4821\text{ N}$; $F_{\max}(0.14) = 2857\text{ N}$ (**0.593×** $\le 0.70$); $F_{\min}(0.20) = 2000\text{ N/bolt}$ (`4.0 kN/mount` -> `600 N` shear friction > `3.2×` `186.7 N` RS00 peak wheel reaction). Never standard 4–8 N·m M5 torque. | Loctite 243 |
| **Waist tabs** (`T01 → P02/S01/W02`) | `4×` `M4×12+W` (`P02`), `M4×14` (`S01`, `W02`) into `PEM S-M4-0` clinch nuts | **1.5** (`TAB_TORQUE`) | **0.633×** of `2.37 N·m` PEM torque-out in 5052-H34; $F_{\min}(0.20) = 1875\text{ N} = 6.89\times$ `CATCH_LOAD_PER_TAB = 272.0 N`. `P02` `M4×12+W` gives `2.44 mm` (`3.49P`) full thread (`+0.98 mm` past `T_max = 2.25 mm`). | **Loctite 222** (NEVER 243) |
| **P04 pack-fuse DIN rail** | `2×` `M4×8` on **`FUSE_RAIL_WASHERS = 2`** DIN 125 W into `PEM S-M4-0` | **1.5** (`TAB_TORQUE`) | Same `2.37 N·m` PEM cap directly above left hip-yaw `RS02`. `grip = 1.0 + 1.6 = 2.60 mm` -> `+0.871 mm` past nominal `T = 2.007 mm` at `-js15 - 2×0.10`, **`+0.501 mm`** past `T_max = 2.25 mm` including `TAB_TOL = 0.127 mm`, `>= 1.015 mm` full worst-case (`1.342 mm` `+js15`) clearance to `RS02`, `0.90 mm` under TS35/7.5 rail top. | **Loctite 222** (NEVER 243) |
| **T07 IMU carrier → P04** | `2×` `M3×14 + W` into `PEM S-M3-1` (`T = 1.50 ± 0.25 mm`) | Snug (short L-key) | Clamps printed PETG (`8.0 mm`) to `2.032 mm` `P04`; `_clinch_screw` enforces `>= T_max` at `-js15` and `±0.20 + 0.127 + 0.05`. | **Loctite 222** |
| **Ankle block sides** (`L08/L09 → L10/L11`) | `8×` `M3×10` flat into `L10/L11` `9.0 mm` blind holes (`7.5 mm` full thread) | **1.0** | `full_thread('M3', 9.0) = 7.5 mm`; `M3×12` jammed at `8.97 mm` worst reach. `L08/L09` currently held back by D8 (§9.1). | Loctite 243 |
| **Thigh / shin standoffs** | `28×` `M4×12` flat into 60 / 70 mm standoffs (`STANDOFF_THREAD = 10.0 mm`) | **2.2** | Arrival check requires `>= 11.4 mm` insertion with standard M4≥16 (`10.0 mm` with flat-filed tip). | Loctite 243 |
| **Leg idler axles** (`L04`, `L09`, `L11`) | `8×` `M6×16` socket + `16×` `DIN 988 6×12×1.0` shims | **4.0** | Threaded directly into `L04`, `L09`, `L11`; carries `626-2RS` / `F626-2RS` radial load. | Loctite 243 |
| **Hoist lift points** (`T01+T02`) | `2×` ISO 4017 `M8×16` hex (8.8) + `DIN 125 W` into `DIN 582 M8` eye nut | **12.0** | Tightened from below (13 mm socket) *before* shoulder `RS02` installs (`0.67 mm` clearance under head). Engages `>= 8.5 mm` collar (`>= 0.70D` full thread at worst case, `<= EYE_NUT_PROTRUSION`). | Loctite 243 |
| **Stand / Wheels M8** (`S01/S02/W01/W02`) | `M8×20` column ends, `CBM8-20` T-nuts, `M8×30` bracket bolts (`S` flat / `W` button) | **12.0** (`M8_TORQUE`) | `7.5 kN` preload at $K=0.20$ (`0.25×` 10.9 M8 proof load); protects 6063 T-slot thread. | Loctite 243 (column/T-nuts); none on nylocs |
| **Sheet-metal through-bolts** (`T01/T02/T04/T05/T06`) | `M3` / `M4` ISO 7380 button heads + nyloc nuts | **1.0** (M3) / **2.2** (M4) | Nylon insert is the locking element. | **None** |
| **RealSense D435i → H02** | `2×` bare `M3×6` socket (NO washers) through `4.1 mm` rib (`3.6 mm` under `0.5 mm` pocket) | **0.4** (`D435I_TORQUE`) | Intel 337029-017 rev. 023 Fig. 10-9 (`3.0 mm` max insertion, `0.4 N·m`). Nominal `2.4 mm`, worst-case `<= 2.79 mm`, `>= 2.0P` full thread. Installed via pitched `8 mm` roof ports with `75/89 mm` 2.5 mm hex power bit (`>= 42 mm` stickout). | None / per Intel |
| **BNO085 → T07** | `4×` `M2.5×6` socket into `2.05 mm` PETG pilots (`6.5 mm` deep) | Snug by hand | Self-cut thread in 100%-infill PETG; no inserts (boss OD `5.5 mm` constrained by header rows). | **None** |
| **S02 → plywood base board** | `4×` `M6×35` flat + washer + M6 nyloc | Seat washer only | Stops at washer contact so 23/32 in. plywood does not crush. | **None** |

### 5.4 Torque-Driver Range Partitioning (`docs/build.md:328–329`)
No screw is torqued at the bottom mark of an oversized driver:
- **Low-range torque screwdriver (`0.3–1.2 N·m`):** `0.35`, `0.4`, `0.6`, `0.65`, `0.75`, `0.8`, `1.0`, `1.2 N·m`.
- **Mid-range torque screwdriver (`1.0–6.0 N·m`):** `1.3`, `1.5`, `1.8`, `2.0`, `2.2`, `4.0 N·m`.
- **1/4-in. click torque wrench (`5–25 N·m`, 13 mm socket & hex adapter):** `12.0 N·m` (M8 hoist lift screws and all stand/wheeled-base M8 joints).
*(Note open minor finding `NEON-R12-4`: `bom/items.yaml:144` / `bom/bom.csv:47` still mentions obsolete `0.5 N·m` / `1.2 N·m` prose — see §9.2.)*

---

## 6. Brass Heat-Set Insert Exemptions & Threadlocker Policy Matrix

### 6.1 Brass Heat-Set Insert Exemptions (`CARBON-R11-1`, `docs/build.md:340–347`)
Applying cured medium-strength Loctite 243 to steel screws threaded into brass heat-set inserts embedded in printed thermoplastics creates breakaway torque exceeding the polymer boss's insert torque-out strength, spinning the insert out on disassembly (and anaerobic methacrylate ester monomers craze/weaken some thermoplastics). Both brass heat-set insert joints in `tk1` are explicitly **exempted from Loctite** and torque-capped in code and documentation:

| Part / Joint | Insert Spec (`fasteners.csv`) | Polymer Host | Screw & Clamp | Torque Cap | Threadlocker | Source Reference |
|---|---|---|---|---:|---|---|
| **`X02` bar clamp** | `2×` CNC Kitchen short `M5 × 5.8 mm` brass in `Ø6.4 mm` hole (`6.2 mm` slot floor) | Printed `PA6-CF` (`100%` infill) | `2×` `M5×12` + DIN 125 W clamping `1 × 1/4 in.` 6061 bar | **≤ 1.5 N·m** (`X02_CLAMP_TORQUE`) | **NONE** (snug, short L-key arm) | `cad/bench.py:42–48, 113–116`; `docs/build.md:340–343, 390` |
| **`H04 → H02` phone clip** | `2×` `M3 × 4 mm` brass in `Ø4.0 mm` hole (`8.0 mm` local Z boss, `2.0 mm` PA12 wall) | `PA12 MJF` | `2×` `M3×8` socket closing `H04` over iPhone 16 Pro | **≤ 0.4 N·m** (`H04_CLIP_TORQUE`) | **NONE** (snug, short L-key arm) | `cad/phone.py:30–33, 142–148`; `docs/build.md:340–343, 599` |

### 6.2 Complete Threadlocker & Retaining Compound Policy Matrix (`docs/build.md:330–366`)

| Locking Chemistry | Permitted Joints | Explicitly Forbidden Joints & Engineering Rationale |
|---|---|---|
| **Loctite 243** (medium strength, blue) + witness paint mark | Every steel-into-aluminum actuator housing/output screw, `W05 -> W01` M5, M6 idler axles, M8 hoist eyes, stand/wheel M8 column & T-nut screws, standoffs, ankle block sides | **Forbidden** on: PEM clinch nuts (`2.37 N·m` torque-out risk), nyloc nuts (redundant/chemical attack on nylon ring), printed plastic threads (`T07`), brass heat-set inserts (`X02`, `H02`), and temporary C3 gauge bars |
| **Loctite 222** (low strength, purple) | **All `PEM S-M4-0` & `PEM S-M3-1` clinch nuts:** waist tab screws (`P02`, `S01`, `W02`), `P04` pack-fuse DIN-rail screws (`1.5 N·m`), and `T07 -> P04` M3 screws | Breaks away safely below `PEM S-M4-0`'s `2.37 N·m` torque-out across repeated module swaps |
| **Loctite 603** (retaining compound, green; 1 h cure) | All ISO 2338 `m6` dowel pins in actuator output pin holes (`RS03`, `RS02`, `RS06`, `RS00`) | Required because vendor pin bores (`+0.05..+0.10 mm`) are slip fits, not press fits; prevents inverted hip-yaw pins on `L01` from walking out into the hip |
| **None (dry)** | All nyloc-nut joints (`T01/T02/T04/T05/T06`, `X03`, `S01/S02/W01/W02` brackets, `S02` board), `T07` M2.5 self-cut PETG, `X02`/`H02` brass heat-set inserts, C3 gauge-bar screws, D435i M3×6 | Preserves nylon rings, avoids spinning inserts or cracking plastic bosses, allows tool-free C3 removal |

---

## 7. Wheeled-Base `CASTER_HEIGHT = 30 mm` & `539 mm` Column Geometry

### 7.1 Vertical Z-Stack Comparison: Wheeled Base (`cad/wheels.py`) vs Pedestal Stand (`cad/stand.py`)
Both lower modules position the waist plane (`W02` / `S01` top face) at `WAIST_Z = +86.5 mm` above the base frame while placing the floor at `FLOOR_Z = -working_height = -495.0 mm` (total floor-to-waist span `581.50 mm`), so arm reach, camera views, and skills transfer identically across `LEGS`, `WHEELS`, and `STAND`:

| Geometric Plane / Quantity | Wheeled Base (`cad/wheels.py`) | Pedestal Stand (`cad/stand.py`) |
|---|---|---|
| Floor datum `FLOOR_Z` | `-495.000 mm` | `-495.000 mm` |
| Under-plate support height | `CASTER_HEIGHT = CASTER_BALL_HEIGHT (29.0) + CASTER_FLOOR_CLEARANCE (1.0) = 30.000 mm` | `BOARD = 23/32 in. = 18.25625 mm` (2×2 ft plywood, `3.728 kg`) |
| Lower plate bottom `Z0` | `CHASSIS_Z0 = -495.0 + 30.0 = -465.000 mm` (`W01`) | `S02_Z0 = -495.0 + 18.25625 = -476.74375 mm` (`S02`) |
| Lower plate thickness `PLATE` | `0.250 in. = 6.350 mm` (`W01` 6061-T6) | `0.250 in. = 6.350 mm` (`S02` 6061-T6) |
| Column bottom `COLUMN_Z0` | `-465.0 + 6.35 = -458.650 mm` | `-476.74375 + 6.35 = -470.39375 mm` |
| Upper plate thickness `PLATE` | `0.250 in. = 6.350 mm` (`W02` 6061-T6) | `0.250 in. = 6.350 mm` (`S01` 6061-T6) |
| Column top `column_z1` | `86.5 - 6.35 = +80.150 mm` | `86.5 - 6.35 = +80.150 mm` |
| **Exact column span** | `80.150 - (-458.650) = 538.800 mm` | `80.150 - (-470.39375) = 550.54375 mm` |
| **Rounded Misumi 4040 cut length** | **`539 mm`** (`Misumi HFS8-4040-539-HPW`, `808 g`) | **`551 mm`** (`Misumi HFS8-4040-551-HPW`, `826 g`) |
| Corner-bracket fasteners | Plain `9.0 mm` clearance holes + `M8×30` button heads + nylocs | `90°` hand-countersunk M8 cones + `M8×30` flat heads + nylocs |

### 7.2 Caster Shim-Direction Inversion Proof (`CARBON-R11-4`) & Open Order-3 Verification
- **Geometry & inversion fix (`cad/wheels.py:24–35`, `docs/build.md:633–637`):** The two Pololu 2692 1-in. ball casters (`CASTER_BALL_HEIGHT = 29.0 mm`, placed fore/aft at `x = ±CASTER_X = ±125.0 mm`) bolt directly **underneath** `W01` (`z = CHASSIS_Z0 = -465.0 mm`). With a shim of thickness $s \ge 0$ inserted between `W01` and the caster housing, the ball bottom rests at:
  $$z_{\text{ball}} = \text{CHASSIS\_Z0} - (H_{\text{caster}} + s) = \text{FLOOR\_Z} + (30.0 - 29.0 - s) = \text{FLOOR\_Z} + (1.0 - s)\text{ mm}$$
  Prior to Round 11, `CASTER_HEIGHT = 28.0 mm` placed a `29.0 mm` caster at `z_ball = FLOOR_Z - 1.0 mm` (lifting the `RS00` drive wheels 1 mm off the floor!), and the build guide mistakenly instructed adding shims to raise the ball — when shimming under `W01` actually **lowers** the ball and *reduces* clearance. Setting `CASTER_HEIGHT = 30.0 mm` yields `1.0 mm` floor clearance **unshimmed** (`matching sim/estimate.py CASTER_LIFT = 0.001 m`), so driving wheels (`AXLE_Z = -420.0 mm`, `R = 75.0 mm`, `CORE_D = 136.8 mm` + `AS568-431` `6.99 mm` O-ring -> `TYRE_D = 150.78 mm`) carry the robot while casters catch lean only.
- **Stand tip-resistance verification (`tests/test_stand_tip.py`):** On the 2×2 ft (`610 mm` square) 23/32 in. plywood base board (`±305 mm` tip edge vs `S02`'s old `±155 mm` rubber feet which tipped at `15–22 N`), horizontal push resistance at shoulder height (`height = 380 - (-495) = 875 mm`) is verified in both `arms down` and `reach` (`+0.5 kg` left-hand payload) poses as:
  $$F_{\text{tip},d} = \frac{M_{\text{total}}\,g\,m_d}{z_{\text{shoulder}} - z_{\text{floor}}} \ge 30.0\text{ N} \quad \forall d \in \{\text{forward, back, left, right}\}$$
  *(With front edge trimmed back to `205 mm` for table clearance, stand still resists `35 N` forward vs `55 N` uncut; `docs/build.md:475–476`.)*
- **Open Order-3 caster load-rating note (`docs/plan.md`, `docs/build.md:636–637`):** Pololu 2692's ~10 lb (`4.5 kg`) nominal rating sits well below the `14.79 kg` wheeled robot's mass if one caster catches a hard pitch lean; load rating must be verified (or a heavier caster substituted) before Order 3. *(Also note `NEON-R12-4`: `sim/estimate.py:57–59` docstring still carries stale shim wording.)*

---

## 8. CAD-to-Simulation MJCF Parity, Inertia Roll-Up & Automated Verification

### 8.1 Exact Solid-to-Link Inertia Equations (`cad/export.py:36–76`, `cad/lib/fastener_mass.py:78–152`)
1. **Per-solid inertia tensor (`cad/export.py:36–42`):** For each CAD solid $k$ of volume $V_k$ (mm³), centroid $\mathbf{c}_k$ (m), and assigned uniform mass $m_k$ (kg; from material density $\times V_k$ plus `STRUCTURE_RESERVE_KG` for custom parts, or vendor datasheet mass for bought components):
   $$\mathbf{I}_k = \mathbf{M}_{\text{OCCT},k}\,\frac{m_k}{V_k}\cdot 10^{-6}\quad [\text{kg}\cdot\text{m}^2]$$
   where $\mathbf{M}_{\text{OCCT},k} = \texttt{cq.Shape.matrixOfInertia(solid)}$ is OpenCASCADE's unit-density central inertia tensor in $\text{mm}^5$.
2. **Parallel-axis roll-up per link (`cad/export.py:55–74`, `sim/model.py:217–230`):** Fasteners are added as point masses ($m_j$ from `cad.lib.fastener_mass.unit_mass()` at parent-part center $\mathbf{c}_j$, $\mathbf{I}_j = \mathbf{0}$). Link mass, CoM, and full 6-component inertia tensor $(I_{xx}, I_{yy}, I_{zz}, I_{xy}, I_{xz}, I_{yz})$ are:
   $$M = \sum_k m_k, \qquad \mathbf{c} = \frac{1}{M}\sum_k m_k \mathbf{c}_k, \qquad \mathbf{I} = \sum_k \Big[\mathbf{I}_k + m_k\big(\|\mathbf{c}_k - \mathbf{c}\|^2 \mathbf{E}_3 - (\mathbf{c}_k - \mathbf{c})(\mathbf{c}_k - \mathbf{c})^\top\big)\Big]$$
3. **Closed-form geometric fastener mass formulas (`cad/lib/fastener_mass.py:78–152`):** Computed directly from typed `FastenerSpec` attributes (bypassing regex on generated specs) using steel $\rho = 7.85\times 10^{-6}$, 6061 $\rho = 2.70\times 10^{-6}$, PA66 nylon $\rho = 1.14\times 10^{-6}\text{ kg/mm}^3$, and 6 exact allowlisted bought-hardware strings in `FIXED` (all 6 live in `fasteners.csv`):
   - Threaded shank: $V_{\text{shank}} = \frac{\pi}{4}(d - 0.65P)^2 L$.
   - ISO 4762 socket head: $V_{\text{head}} = \frac{\pi}{4}d_k^2 d - \frac{\sqrt{3}}{2}s^2(0.5d)$ (enforcing $d_k > \max(d,\,2s/\sqrt{3})$).
   - ISO 10642 flat head ($k=(d_k-d)/2$): $V_{\text{head}} = \frac{\pi k}{12}(d_k^2 + d_k d + d^2) - \frac{\pi}{4}d^2 k$.
   - ISO 7380 button head: $0.6\frac{\pi}{4}d_k^2 k$; ISO 7045 pan head: $0.75\frac{\pi}{4}d_k^2 k$; ISO 4017 hex head: $\frac{\sqrt{3}}{2}s^2 k$.
   - DIN 125 washer: $\frac{\pi}{4}(d_2^2 - (d+0.3)^2)h\,\rho_{\text{steel}}$; DIN 582 M8 eye nut: `78.0 g`.

### 8.2 End-to-End MJCF & Generator Parity Proofs
The CAD-to-simulation pipeline is a deterministic single-source chain: `spec/` + `cad/` $\xrightarrow{\texttt{cad.export}}$ `assets/inertials.json` $\xrightarrow{\texttt{sim.model.build\_mjcf}}$ `assets/tk1.xml`:

1. **Zero-estimate inertia coverage (`assets/inertials.json`):** **32 / 32** links/modules carry `"source": "cad"` (`0` links on lumped estimates).
2. **Exact MJCF text equality (`tests/test_audit_20261207_cad.py:1392–1394`):** Committed `assets/tk1.xml` equals `build_mjcf(load_inertials())` byte-for-byte.
3. **IMU datum single-source parity (`tests/test_audit_20261207_cad.py:2316–2321`):** `<site name="imu" pos="-0.012 -0.1 0.143832">` in `assets/tk1.xml` == `spec.robot.IMU_POS` == `cad.torso.IMU_SITE_MM / 1000` (`BNO085` board center on `T07` atop `P04`).
4. **Mass-table & fastener-census parity (`tests/test_neon_2026_12_hardware_cad.py:245–262, 314–327`):** `tools/mass_table.csv` (`21774.5 g`) matches the sum of all 27 legged-robot links in `assets/inertials.json` (`21773.442 g`) within rounding tolerance (`0.05 g × sum(qty)`), and `cad/out/fasteners.csv` `qty_legged` mass (`792.16 g`) matches `assembly.robot_fasteners()` (`792.4 g`) within `1.0 g`.
5. **Policy-model drift detection (`sim/model.py:64–136`, `assets/policies/walk.trained_model.json`):** `trained_model()` records `total_mass_kg` (`21.754276 kg` at policy commit `ecdeea8` vs `21.773442 kg` now, `+19.2 g`), per-body masses, `inertials_sha256`, solver options (`timestep=0.004` training vs `0.002, cone="elliptic", impratio="10", noslip_iterations="10"` eval), and `_physics()` SHA-256 hashes (stripping visual/mass/option tags to isolate geometry/joint/actuator/contact drift).
6. **195-file deterministic export parity (`council-r12-tk1-cad-spec-neon.md:22`):** Isolated regeneration of `cad.export --files`, `tools.bom`, `tools.harness`, `tools.fixtures`, `tools.wiring`, and `tools.renders` yielded **0 diffs** across all CSVs, JSONs, PDFs, Markdown docs, SVGs, `assets/tk1.xml`, and `tools/mass_table.csv`, with 0 geometric diffs across all 85 `.step` and 40 `.dxf` files (timestamp/GUID header metadata only).

### 8.3 Executable Geometric Clash & Static Torque Gates
- **Geometric clash, bolt-path & sweep verification (`cad/check.py`):** Passes with **`138 poses checked, 0 problem(s)`** (`CLASH_VOLUME_MM3 = 2.0 mm³`):
  - Intra-link static clashes at zero pose + 138 inter-link swept poses (7 samples/joint across 11 left robot joints + 2 neck servos, 14 extreme combined bilateral poses, 5×5 head pan/tilt grid, and 6 arms-up head poses).
  - Actuator bolt/pin cylinder probing (`PROBE_UNDERSIZE = 0.3 mm`, `BODY_SCREW_PATH = 10 mm`, `SCREW_PATH = 9 mm`, `REAR_SCREW_PATH = -8 mm`) across legged robot and lower modules, plus 5 leg zero-pin probes.
  - Non-solid fastener clearance sweeps: `waist_problems()` (`WAIST_GAP = 0.5 mm` over `hip_yaw` + `hip_roll` + `hip_pitch` corners against `P02` clinch nuts & worst-case screw tips `WAIST_TIP + WAIST_TIP_SPREAD`), `hoist_eye_problems()` (`EYE_NUT_GAP = 1.0 mm` over full neck pan/tilt against YZ-aligned `DIN 582 M8` eyes on `T02`), and `module_problems()` (internal + top-module `default` and `reach` poses for `stand` and `wheels`).
- **Static torque & CoP gate (`tools/torque_check.py`):** Passes **11/11** representative left/right joint pairs at **`21.77 kg`** on CAD inertias across sustained (`<= stall / 1.3`), cyclic single-support RMS (`<= min(rated / 1.3, stall)`, including `0.5 kg` left-hand carry on both near and far stance legs), and transient (`<= torque_limit / 1.2`) regimes, checking both fore-aft (`[-foot_heel, +foot_toe]`) and lateral (`±foot_width/2`) CoP bounds and positive floor normal force (`wrench[2] > 0`).

---

## 9. Strict Owner-Decision & Hardware-Unknown Xfails + Blind-Council Audit Status

### 9.1 All 5 Strict Xfails (`@pytest.mark.xfail(strict=True)`) in the Repository
Every open hardware unknown or owner design decision is pinned as a **strict** xfail (meaning resolving the underlying condition causes an immediate `XPASS` test failure until the marker is deliberately retired):

| # | Test File & Function | ID / Owner Gate | Verbatim Engineering Condition | Holdback / Resolution Path |
|---|---|---|---|---|
| 1 | `tests/test_actuator_interfaces.py:96–125` (`RS02`) | `TKM-1` (hardware unknown) | `RS02` output thread depth is **`6.0 mm`** in vendor STEP vs **`7.0 mm` min** on drawing. `A02` already ships safe at `6.0 mm`, but `A01`'s `M4×16` flat heads have no stock length at `6.0 mm`. | Measure Order-1 `RS02` at C3 before Order 2 cuts `A01`/`A02`. |
| 2 | `tests/test_actuator_interfaces.py:96–125` (`RS06`) | `TKM-1` (hardware unknown) | `RS06` output thread depth is **`4.7 mm`** in vendor STEP vs **`6.0 mm`** on drawing. `L06`'s `M4×12` ankle screws (`allow_drawing_depth=True`) have no stock length at `4.7 mm`. | Measure Order-2 `RS06` at C3 before Order 4 cuts `L06`/`L12` (or adjust boss/washer). |
| 3 | `tests/test_neon_2026_12_hardware_cad.py:197–204` | **Owner Decision D8** | `L08` & `L09` eight end M3 countersinks (`6.9 mm` ISO 10642 rim centered `3.175 mm` from plate ends on `L10`/`L11` mid-planes) break out of plate ends by **`0.275 mm`**. Lengthening closes `FOOT_GAP = 2.4 mm` to `L14` tabs. | Held back in `parts.csv` (`D8_HOLDBACK_NOTE`) & Order 4; 3 options documented in `docs/build.md:230–231`. |
| 4 | `tests/test_neon_2026_12_hardware_cad.py:223–231` | **Owner Decision D7** | `P04` nine `4×24 mm` strap slots (`x ∈ {-44, 0, +44}, y ∈ {-50, 0, +50}`) lie directly under `45 mm` LiPo packs (`PACK_INNER_X = 1.0`, spanning `1..46 mm`), and a `48 mm` pack (`1..49 mm`) overhangs `TRAY_HALF_DEPTH = 48.0 mm`. | Held back in `parts.csv` & Order 2 until pack geometry and strap routing are settled. |
| 5 | `tests/test_neon_2026_12_hardware_power.py:71–80` | **Owner Decision C5** *(power slice)* | Servo-feed `0997005.WXN` 5 A MINI fuse breaks **`1.0 kA DC`** vs prospective pack short **`1.1–1.9 kA`** (`50.4 V / (18 + 5 + 4.14) mΩ = 1.857 kA` worst case). | Held before LiPo packs go in at C7 (`KLKD005` alternative noted in `docs/build.md` §11). |

### 9.2 Blind-Council Round 11 Closure (`b3ff6c84 -> 744e8cc0`) & Open Round 12 Findings
- **Round 11 Blind Council (`b3ff6c84`):** All three independent seats (Claude Opus 5.5, Gemini 4 Neon, Gemini 4 Carbon) scored **`8/10 NEEDS_WORK`** with **0 Criticals**, 100% gate passage (`ruff`, `cad.check`, `tools.torque_check`, 195-file export parity, `748 passed + 5 strict xfail` in Opus's 51-file slice, `32/32` combined Neon/Opus revert mutants killed, `0` path leaks). Every Round 11 finding was remediated in `744e8cc0`:
  - `NEON-R11-1` / `OPUS-R11-1` (Major): Conical VDI 2230 $K_{\text{csk}} = 0.175..0.28$; `A01_OUTPUT_TORQUE = 1.8 N·m`, `RS00_HOUSING_TORQUE = 0.6 N·m`.
  - `CARBON-R11-1` (Major): `W05_MOUNT_TORQUE = 2.0 N·m` (`MOUNT_FOOT_TOL = 0.20 mm`), brass heat-set insert exemptions (`X02 <= 1.5 N·m`, `H04 <= 0.4 N·m`, no Loctite), `X01 -> rings 1.2 N·m`, `P04` clinch-nut `1.5 N·m + Loctite 222` parity.
  - `NEON-R11-2` / `CARBON-R11-2` (Minor): `flat_head(..., through=True)` enforces `plate_tol`, `-js15`, `POINT_PITCHES`, `min_full_pitches`.
  - `OPUS-R11-2` (Imp): `OUTPUT_TORQUE_DEFAULTS` enforces strip ratio for all 5 actuators inside `output_screw()`.
  - `NEON-R11-3` / `CARBON-R11-3` / `NEON-R11-4` / `OPUS-R11-3` (Minor): `_check_finite`/`_check_thread`/`_check_socket_head_dia` guards, `_structured_mass()` validation, `_SHIM_RE` `inner <= 0` rejection, deletion of 5 dead bare `FIXED` keys (6 exact live keys remain).
  - `CARBON-R11-4` (Minor): `CASTER_HEIGHT = 30.0 mm`, `539 mm` wheel column, shim-direction inversion fix.
- **Open Round 12 Findings on `744e8cc0` (`council-r12-tk1-cad-spec-neon.md`, provisional `8/10 NEEDS_WORK`; Opus & Carbon R12 reviews in progress at extraction time) — MUST be reported transparently in Paper 05:**
  1. **`NEON-R12-1` (Major — ISO 2768-1 Table 1 class `m` band split `> 6..30 mm` = `±0.20 mm`):** `cad/lib/build.py:150` defines a blanket `ISO_2768_M_TOL = 0.10 mm` (`0.5..6 mm` band), yet four untoleranced CNC parts thicker than `6.0 mm` (`W06` `8.35 mm` hub; `A03`, `L10`, `W05` `6.35 mm` RS00 housing plates — confirmed untoleranced in `W06.pdf`, `A03.pdf`, `L10.pdf`, and STEP-only `W05`) fall into ISO 2768-m's **`±0.20 mm` band** (as `W05`'s `8.0 mm` foot already recognizes via `MOUNT_FOOT_TOL = 0.20 mm`):
     - `W06` (`8.35 mm`, unsorted `M3×25+W`): at `±0.20 mm`, $L_{\text{full,min}}$ drops from `1.321 mm` (`2.64P`) to **`1.221 mm` (`2.44P < 2.5P`)**, $F_{\text{strip}}$ drops to **`1284 N`**, and strip ratio rises from `0.685×` to **`0.741× > 0.70×`** (remediable by calling out `8.35 ±0.05 mm` on `W06.pdf` or setting `sort_length=True` on `M3×25`).
     - `A03`, `L10`, `W05` (`6.35 mm -> RS00 5.0 mm` blind): at `±0.20 mm`, worst-case `M3×10` flat-head reach increases from `4.720 mm` to **`4.820 mm > 4.800 mm`**, violating `MIN_BOTTOM_GAP = 0.20 mm` (remediable by thickening CNC RS00 webs to `6.50 mm` -> `reach = 4.670 mm`, or calling out `6.35 ±0.05 mm` on 2D PDFs).
     - Secondary `> 6 mm` CNC stacks audited at `±0.10 mm`: `L02` hip roll (`8.564 mm` wall / `3.664 mm` web; reaches `0.706× > 0.70×` strip at combined `±0.30 mm` unless `3.664 ±0.10 mm` is called out on `L02.pdf`), plus `L01` (`7.125 mm`), `A02` (`7.60 mm`), `A11` (`6.95 mm`), `L13` (`7.75 mm`). Blanket `"ISO 2768-m (±0.10 mm)"` banner text on PDFs (`cad/lib/render.py`) should state the actual band split.
  2. **`NEON-R12-2` (Minor — 4 unvalidated helper functions):** `counterbore_depth('M4', inf, 6.0)` loops infinitely (`inf - depth >= 2.0` stays true while `except ValueError` swallows `screw_fit`); `fixed_pin_hole_depth(RS03)` returns `-6.2 mm` instead of raising; `dowel_fit_note()` raises `KeyError` on unknown diameter and accepts `circles <= 0`/float/bool; `waist.plate_tol(nan)` returns `0.3048 mm`.
  3. **`NEON-R12-3` (Minor — string vs structured parity in `cad/lib/fastener_mass.py`):** `_parse_spec_mass()` accepts non-ISO-4017 screws with DIN 582 eye nuts rejected by `_structured_mass()`, and `_structured_mass()` ignores stray `thread` on `kind == "dowel"`.
  4. **`NEON-R12-4` (Minor — stale prose):** `bom/items.yaml:144` (`bom/bom.csv:47`, pinned by `tests/test_review_r4_order1.py:434`) still cites obsolete `0.5 N·m` / `1.2 N·m` screwdriver prose; `sim/estimate.py:57–59` `CASTER_LIFT` docstring still mentions shimming casters.

---

## 10. Paper 05 Figure/Table Blueprint & Traceability Index

Recommended tables and figures grounded 100% in this dossier (zero fabricated data):
1. **Figure 1 (Architecture & Modularity):** Top-module + 3-lower-module (`LEGS` / `WHEELS` / `STAND`) waist-interface diagram showing `WAIST_Z = 86.5 mm`, `FLOOR_Z = -495.0 mm`, `539 mm` vs `551 mm` 4040 column Z-stacks, and `CASTER_HEIGHT = 30.0 mm` (`29.0 mm` Pololu 2692 + `1.0 mm` unshimmed clearance).
2. **Figure 2 (VDI 2230 Conical $K_{\text{csk}}$ Sensitivity):** Analytical curves of $K_{\text{sock}}(\mu)$ vs $K_{\text{csk}}(\mu, d_k)$ across $\mu \in [0.08, 0.16]$ and ISO 10642 M3/M4 head-diameter bands, illustrating the `1.29–1.33×` wedge penalty and the canonical `[0.14, 0.175, 0.20, 0.28]` dual-bound design envelope.
3. **Figure 3 (Joint Strip-Ratio vs Friction-Margin Scatter):** Plot of every actuator joint from §5.1–§5.2 showing strip ratio $F_{\max}/F_{\text{strip}}$ against `0.50` (bench/EL05) and `0.70` (robot) ceilings, explicitly flagging the open `NEON-R12-1` ISO 2768-m `±0.20 mm` excursion on `W06` (`0.741×`) and `L02` (`0.706×`).
4. **Table 1:** Custom part, process, material, and 10-group `MASS_BUDGET` vs live CAD census (§2.1–§2.3).
5. **Table 2:** Complete VDI 2230 torque, preload, strip, bottoming, and friction verification matrix across robot, wheel, bench, and clinch-nut joints (§5.1–§5.3) + brass heat-set insert / threadlocker policy (§6).
6. **Table 3:** Automated CAD-to-MJCF parity & verification gate summary + all 5 strict `xfail(strict=True)` gates and open R12 findings (§8–§9).

### Primary Source Traceability Index (Repo-Relative Paths Only)
- Kinematics, dimensions, mass budget & reserves: `spec/robot.py:24–76, 158, 358–485`
- Actuator geometry & STEP-vs-drawing depths: `spec/actuators.py:135–280`
- Fastener sizing, VDI 2230 `nut_factor()`, `OUTPUT_TORQUE_DEFAULTS`, IT7 reaming & dowels: `cad/lib/build.py:94–420, 950–1620`
- Closed-form fastener mass & `FIXED` allowlist: `cad/lib/fastener_mass.py:26–447`
- Sheet-metal unfolding, SendCutSend 5052 K-factors/die widths/reliefs: `cad/lib/sheet.py:38–111, 235–461`
- Arm, leg, torso, waist, head/phone, stand, wheels, bench CAD: `cad/arm.py`, `cad/leg.py`, `cad/torso.py`, `cad/waist.py`, `cad/phone.py`, `cad/stand.py`, `cad/wheels.py`, `cad/bench.py`
- Inertia roll-up, CSV/STEP/DXF/PDF export & MJCF builder: `cad/export.py:36–360`, `sim/model.py:64–487`
- Generated manifests & simulation assets: `cad/out/parts.csv`, `cad/out/fasteners.csv`, `cad/out/components.csv`, `tools/mass_table.csv`, `assets/inertials.json`, `assets/tk1.xml`, `assets/policies/walk.trained_model.json`
- Executable gates & strict xfails: `cad/check.py`, `tools/torque_check.py`, `tests/test_actuator_interfaces.py:96–125`, `tests/test_neon_2026_12_hardware_cad.py:197–231, 245–327`, `tests/test_neon_2026_12_hardware_power.py:71–80`, `tests/test_stand_tip.py`, `tests/test_hoist_eyes.py`, `docs/build.md:230–682, 805–818`
