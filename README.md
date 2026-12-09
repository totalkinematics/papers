# Total Kinematics Technical Series (16 Papers, 4 Volumes)

A unified open-source research monograph series documenting the **Total Kinematics** robotics ecosystem (`tk1`, `hand1`, `glove1`, `dog1`, `KineBench`, `totalkinematics.tech`), community printable robotics verification (`robotics-builds`), and the multi-agent engineering & blind cross-family verification methodology that hardened them.

Built with a customized multi-family **PaperOrchestra** pipeline (`Claude Opus 5.5` visual/architectural design + `Gemini 4 Neon` technical prose & verified literature + `Gemini 4 Carbon` / `Opus` / `Neon` blind multi-axis page-by-page hill-climbing), compiled natively via `Tectonic 0.17.0` with a shared house typographic system (`_design_system/tk_series.sty`) and real high-DPI STL/CAD/MuJoCo plates.

## vol1-multi-agent
 1. **`vol1-multi-agent/p01-blind-councils/`** — *Strictly Blind Cross-Family Adversarial Councils*
 2. **`vol1-multi-agent/p02-patch-divergence-trap/`** — *The Local Patch Divergence Trap: Longitudinal Forensics of Iterative Self-Patching vs Architectural Reset*
 3. **`vol1-multi-agent/p03-two-lane-scaling-paperorchestra/`** — *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra*
## vol2-tk1-humanoid
 4. **`vol2-tk1-humanoid/p04-total-kinematics-overview/`** — *Total Kinematics: Verification-First Co-Design Across Four Open-Source Robots*
 5. **`vol2-tk1-humanoid/p05-tk1-cad-vdi2230/`** — *tk1 Mechanical Architecture and VDI 2230 Fastener Preload Verification*
 6. **`vol2-tk1-humanoid/p06-tk1-power-safety/`** — *Fail-Closed Humanoid Power, Actuation, and Safety Supervision*
 7. **`vol2-tk1-humanoid/p07-tk1-sim-sysid-ppo/`** — *tk1 Simulation, System Identification, and Hardened PPO Locomotion*
 8. **`vol2-tk1-humanoid/p08-kinebench-skills-ios/`** — *KineBench, Embodied Skills, MCP Control, and the Swift 6 TK1Face iOS Companion*
## vol3-hand-glove-dog
 9. **`vol3-hand-glove-dog/p09-hand1-cad-hulls/`** — *hand1 18-DOF Mechanical Design and Exact Half-Space Collision Hulls*
10. **`vol3-hand-glove-dog/p10-hand1-firmware-guide/`** — *hand1 RP2040 C++17 Firmware, Bit-Exact Replay, and Automated 73-Page Build-Guide Pipeline*
11. **`vol3-hand-glove-dog/p11-glove1-cad-pinch/`** — *glove1 Ergonomic Exoskeleton CAD and 3D Pinch-Clearance Verification*
12. **`vol3-hand-glove-dog/p12-glove1-firmware-teleop/`** — *glove1 OpenRB-150 (SAMD21) Firmware and Cross-Repo Teleoperation (glove1 -> hand1)*
13. **`vol3-hand-glove-dog/p13-dog1-cad-fea/`** — *dog1 Capstan-Drive Quadruped Mechanics and Custom Analytical/FEM Solvers*
14. **`vol3-hand-glove-dog/p14-dog1-causal-control/`** — *dog1 Causal Embedded/Pi Control, WebSocket Safety Latches, and MuJoCo Locomotion*
## vol4-builds-web
15. **`vol4-builds-web/p15-robotics-builds/`** — *Hardware-Honest Automated Verification for 3D-Printable Robotics Builds (amazinghand, hexapods, rocky-desk, so-101, stringman, xlerobot)*
16. **`vol4-builds-web/p16-zero-drift-web-portal/`** — *Zero-Drift Multi-Robot Web Distribution and Deterministic UI-Smell Auditing (totalkinematics.tech)*

## Hardware Honesty
Every paper strictly distinguishes properties verified in parametric CAD, analytical/FEM mechanics, exact triangle-containment collision hulls, ASan/UBSan C++/Python replay, MuJoCo simulation, and automated test suites from unbuilt physical hardware bring-up (no physical robot has been ordered, printed, or assembled yet).
