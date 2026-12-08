# Paper 3 Core Idea & Methodology Specification

## Working Title
Hardware-Honest Automated Verification for Multi-Platform 3D-Printable Robotics Builds

## Core Problem & Thesis
Low-cost, 3D-printable robotics kits (such as LeRobot SO-101 arms, desktop hexapods, omnidirectional rovers, and expressive desktop robots) empower students and researchers worldwide, yet community build guides routinely contain subtle electrical, mechanical, BOM, and kinematic errors: under-rated power supplies hidden behind peak/barrel-jack specs, passive vs active USB-C PD cable traps, mismatched servo gear ratios, silent floating-point edge-case overflows, and diverging C++ vs Python firmware behavior.

We present **`robotics-builds`** (`github.com/tarushvkodes/robotics-builds`), a unified multi-platform build verification framework covering six distinct 3D-printable robot stacks (`so-101`, `rocky`, `hexapod`, `omni`, `so101-hand-bridge`, and `mini-arm`), incorporating:
1. **Adversarial BOM, PSU, and Servo Verification (`verify_servos.py` & companion validators):** Strict parsing of real-world vendor listings handling international decimal commas (`12,5V`, `2,5A`), continuous vs peak/fuse/OCP amp ratings, barrel-jack dimension tokens vs current ratings, active USB-C PD E-marker SKUs vs passive cables, delimiter-independent servo+driver bundle kits, and ReDoS-safe bounded regexes.
2. **Cross-Language Firmware/Host Parity (`ROCKY_REQUIRE_CPP=1`):** Bit-exact differential testing between native C++ voice/eye/controller implementations and Python reference models across Python 3.11/3.12/3.14.
3. **Exact Rational & Numerically Hardened Kinematics (`hexapod_sim.py`, `so101_hand_bridge.py`, `omni`):** Using exact `Fraction` arithmetic and 1-ULP clamping to eliminate `ldexp`/polygon overflow NaNs and workspace-boundary singularities, plus custom gait validation and shared AST-identical safe diagnostic formatting across all 6 tools.
4. **Real-World Upstream Errata Discovery:** Applying our verification harness directly to the official upstream LeRobot SO-101 build guide (`so101.mdx`) exposed a concrete documentation discrepancy in the J1/J2 leader-arm servo gearing specification — demonstrating that automated verification catches real community hardware errors before builders purchase or assemble incorrect gearboxes.
5. **Hardware-Honest Engineering:** Explicit distinction between software/kinematic/electrical-spec verification (949+ automated tests across 3 Python runtimes) and unbuilt physical hardware bring-up.
