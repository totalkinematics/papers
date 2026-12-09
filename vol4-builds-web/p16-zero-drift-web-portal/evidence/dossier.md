# Paper 16 Technical Evidence Dossier: Zero-Drift Multi-Robot Web Distribution and Deterministic UI-Smell Auditing (`totalkinematics.tech`)

- **Paper Metadata:** Volume 4 (`vol4-builds-web`), Slug `p16-zero-drift-web-portal`, Working Title: *Zero-Drift Multi-Robot Web Distribution and Deterministic UI-Smell Auditing (`totalkinematics.tech`)*
- **Primary Source Baseline vs. Hardened Revision:**
  - **Repository:** `totalkinematics.tech`
  - **Production `main` Baseline:** `44df4e4` (pre-audit)
  - **Hardened Audit Worktree (`site-full-r4`, branch `audit20261207/site-full-r4`):** `65bfe3ff23459f53cadc77438bb33fa7ee69eec7` (built atop `f5e4138a2bec3d59ab02a67ef4b73665c1a6fcfa` via 4 pre-export hardening commits: `e4da95b`, `0062055`, `ce3a042`, `65bfe3f`)
  - **External Deterministic UI-Smell Tooling:** `bin/lint-ui-smells.mjs`, `hooks/ui-smell-guard.py`, `policy.json`, `skills/ui-smell-audit/SKILL.md`
  - **Audit & Verification Provenance:** Synthesized verbatim from all source files in `totalkinematics.tech` (`site-full-r4`) plus 25 independent audit, fix, council, deep-wave, and pre-export red-team reports (`reports/audit-site-full.md`, `reports/fix-site-full.md`, `reports/fix-r{2,3,4}-site-full.md`, `reports/fix-r4-site-preexport-hardening.md`, `reports/council-r{1,2,3}-site-site-full-{carbon,neon,opus}.md`, `reports/deep-w2-site-{copy-neon,exporters-carbon,sec-opus}.md`, `reports/deep-w3-site-{astro-a11y-neon,ci-wrangler-carbon,data-kinebench-opus}.md`, `reports/w4-site-perf-seo-headers-neon.md`, `reports/deep-site-preexport-{carbon,neon,opus}.md`).

> **Hardware Honesty Statement (Mandatory Across All Claims):** No physical robot hardware (`tk1`, `tk2`, `hand1`, `glove1`, or `dog1`) has been ordered, printed, or assembled yet. Every 3D geometry mesh, walking policy clip, tendon wave, exoskeleton cycle, quadruped trot, MCP pick-and-place replay, and KineBench evaluation trace distributed on `totalkinematics.tech` is produced strictly from parametric CAD, forward/closed-chain kinematics, and MuJoCo physics simulations. All site copy (`src/data/site.ts`, `src/components/Mission.astro`, `src/components/Intelligence.astro`, `src/components/Design.astro`) was explicitly hardened in commit `ce3a042` to mark every artifact and metric as CAD, BOM, firmware, or simulation.

> **Pre-Re-Export Snapshot Boundary (Scientific Honesty):** Commit `65bfe3f` hardens all 5 Python exporters, `scripts/tkmodel.py`, `src/data/kinebench.ts`, `scripts/kinebench.mjs`, Astro components, WebGL runtime, CSP scanner, Playwright 23-check matrix, and GitHub Actions CI. By design, the committed binary assets under `public/{tk1,hand1,glove1,dog1,scene}/*`, the 6-task `src/data/kinebench.json`, and the two linked headline figures in `src/data/site.ts` (`hand1` `$529` BOM; `dog1` `7.5 kg` CAD mass) remain frozen at base commit `f5e4138` until a single unified post-integration re-export pass runs against the merged upstream robot commits. This dossier records both the verified committed snapshot metrics and the exact pre-export readiness and remaining handoff deltas.

---

## 1. Executive Summary & Architectural Overview

`totalkinematics.tech` is a static, zero-backend, zero-telemetry robotics showcase and verification portal built with Astro 7 (`astro@7.4.12`), Three.js (`three@0.187.0`), GSAP (`gsap@3.15.1`), Lenis (`lenis@1.3.27`), and Cloudflare Workers Static Assets (`wrangler@4.163.0`). Its core engineering thesis is **zero-drift multi-repository web distribution**: rather than maintaining hand-authored Blender exports, hand-typed benchmark summaries, or manually copied security hashes that silently rot as four independent robotics repositories evolve (`tk1`/`robot`, `hand1`, `glove1`, `dog1`), every rendered 3D model, kinematic/physics motion clip, recorded MCP tool-call trace, KineBench card, brand SVG, and Content-Security-Policy hash is generated programmatically from upstream repositories and guarded by cross-layer automated verification.

### 1.1 Software Stack & Exact Pinned Dependencies (`package.json`, `.node-version`, `astro.config.mjs`)

| Layer | Package / Config | Exact Version / Value | Role |
|---|---|---|---|
| Runtime | Node.js (`.node-version`, `engines.node`) | `.node-version: 24`, `>=22.23.4` (verified on `v24.22.1`) | Build, unit tests, Wrangler, Playwright |
| Framework | `astro` | `7.4.12` | Static SSG (`dist/index.html`, `dist/404.html`), `site: 'https://totalkinematics.tech'`, `build.inlineStylesheets: 'auto'` |
| 3D Engine | `three` / `@types/three` | `0.187.0` / `0.187.0` | Hidden-line WebGL2 CAD renderer (`src/scripts/stage.ts`, `run.ts`) |
| Motion & Scroll | `gsap`, `lenis` | `3.15.1`, `1.3.27` | Scroll-driven closing mark and smooth scroll (dynamically disabled under reduced motion / pause) |
| Self-Hosted Fonts | `@fontsource-variable/hubot-sans`, `@fontsource/instrument-serif`, `@fontsource/ibm-plex-mono` | `5.3.0`, `5.3.0`, `5.3.0` | Zero third-party font CDNs; 6 `.woff2` files emitted in `dist/_astro/` |
| Typechecking | `@astrojs/check`, `typescript` | `0.9.12`, `6.0.3` | `astro check` (`tsconfig.json` extends `astro/tsconfigs/strict`) |
| Verification & Imaging | `playwright`, `sharp` | `1.65.1`, `0.34.5` | 23-check behavioral/a11y/contrast/CSP E2E matrix (`scripts/checks.mjs`), screenshots (`shots.mjs`), OG image (`og.mjs`) |
| Edge Runtime | `wrangler` | `4.163.0` | Local Cloudflare Workers Static Assets server (`wrangler dev`) & edge deployment (`wrangler.jsonc`) |

### 1.2 Quantitative Hardening Trajectory (`main` `44df4e4` -> `site-full-r4` `65bfe3f`)

Across four adversarial audit/fix rounds, three blind multi-model council reviews, three deep-wave domain audits, and a three-model pre-export red-team sweep, verification coverage expanded monotonically while stripping UI bloat and font overhead:

| Verification Gate / Metric | Baseline `main` (`44df4e4`) | After R1 (`c1ad63d`) | After R2 (`d8993cd`) | After R3 (`2169275`) | After R4 (`f5e4138`) | Final Hardened (`65bfe3f`) |
|---|---:|---:|---:|---:|---:|---:|
| Playwright E2E checks (`scripts/checks.mjs`) | 10 | 14 | 17 | 18 | 21 | **23 / 23 PASS** |
| Node unit tests (`npm test`: CSP + KineBench) | 7 (7 + 0) | 12 (8 + 4) | 15 (9 + 6) | 16 (9 + 7) | 18 (10 + 8) | **22 / 22 PASS** (13 + 9) |
| Python format/exporter tests (`pytest scripts/test_tkmodel.py`) | 3 functions | 12 passed | 12 passed | 12 passed | 23 passed, 1 skipped | **27 passed, 1 skipped** (17 funcs) |
| Astro typecheck (`npm run check`) | 0 errors | 0 errors | 0 errors | 0 errors | 0 errors | **0 errors, 0 warnings, 0 hints (30 files)** |
| Emitted `.woff2` files in `dist/_astro/` | 31 | 31 | 31 | 31 | 31 | **6** (`Hubot Sans` `-44,816 B` / `-48.1%`) |
| Inline `<script>` CSP SHA-256 hashes in `dist/_headers` | 1 | 1 | 1 | 1 | 1 | **1** (`'sha256-oRW4srJaN/1gynlNlELSnSD9T7cMopnCchSVGQZ3k0c='`) |
| Deterministic UI-smell linter (`lint-ui-smells.mjs src/`) | Not run | Not run | Not run | Not run | — | **0 smells / 14 UI files** |
| CI runs live `wrangler dev` + `checks.mjs` | No | No | No | No | Yes (21) | **Yes (23 checks, hardened)** |

---

## 2. Zero-Drift 4-Repository Export Pipeline

Every 3D model, kinematic trajectory, physics simulation clip, MCP tool-call replay, and KineBench benchmark trace originates in its owning upstream repository (`tk1`/`robot`, `hand1`, `glove1`, `dog1`). Each exporter runs under its **own design repository's Python interpreter and working directory**, importing `scripts/tkmodel.py` by path (`sys.path.insert(0, str(Path(__file__).parent))`), verifying CAD/kinematics/simulation consistency before writing, and emitting self-describing, provenance-stamped artifacts into `totalkinematics.tech`.

### 2.1 Unified Binary Model Format (`scripts/tkmodel.py`, 460 lines)

Each model folder under `public/<model>/` consists of four files:
- `model.json` — Geometry manifest: source provenance (`repository`, 40-char `commit`), frame & layout contract, triangle/segment/byte totals, mesh descriptors (`low`, `span`, `position`, `index`, `wide`, `lines`), and sorted rigid-body `links` (`name`, `group`, own `mesh` index or `null`, and `instances` placed by 4×4 column-major matrices rounded to 7 decimal places).
- `model.bin.gz` — Gzip-compressed binary geometry blob (little-endian, 4-byte aligned, addressed via `[byteOffset, count]`).
- `motion.json` — Looping motion manifest: `source`, `how`, `fps`, `frames`, `speed` (floor scroll speed along $-X$ in m/s), `links` order, optional model-specific metadata (`extra`) and auxiliary `Float32` arrays (`arrays`), and `motion` `[byteOffset, count]`.
- `motion.bin.gz` — Gzip-compressed `Float32` pose tensor of shape `[frames][links][7]` (`px, py, pz, qx, qy, qz, qw`), Z-up, metres, plus any auxiliary `Float32` arrays (`jointData`, `servoDeg`, `handDeg`, `stand`).

#### Mathematical Encoding & Precision Guarantees
1. **16-Bit Per-Mesh Bounding-Box Quantization (`GRID = 65535`):**
   For each mesh, vertices $V \in \mathbb{R}^{N_v \times 3}$ and drawing line endpoints $L \in \mathbb{R}^{N_l \times 3}$ share a combined axis-aligned bounding box $[\mathbf{low}, \mathbf{low} + \mathbf{span}]$ with $\mathbf{span} = \max(\max(V \cup L) - \mathbf{low}, 10^{-9})$. Each coordinate is quantized to unsigned 16-bit integers:
   $$q = \operatorname{round}\!\left(\frac{x - \mathbf{low}}{\mathbf{span}} \cdot 65535\right) \in \{0, \dots, 65535\}^3$$
   Worst-case quantization error per axis is $\varepsilon_{\max} = \frac{\text{span}}{2 \times 65535}$. For a $0.5\text{ m}$ part, $\varepsilon_{\max} = \frac{0.5}{131070} \approx 3.81\ \mu\text{m}$ ($< 4\ \mu\text{m}$).
2. **Stride-3 Wrapping Delta Encoding (`steps()` / `sums()`):**
   Consecutive rows of quantized coordinates (vertices, line endpoints) and triangle index triples are stored as row-to-row modulo-$2^k$ differences (`np.diff(rows.astype(np.int64), axis=0, prepend=0).astype(kind)` for $k \in \{16, 32\}$). In flat arrays, each element is the difference from the element 3 slots prior ($x_i - x_{i-1}$, corner $i$ from corner $i-1$). Because spatially adjacent CAD vertices and sequential triangle indices have small deltas, `gzip` achieves **73.5%–80.7% compression** across the four models (packing geometry to `19.3%–26.5%` of already-quantized raw bytes, less than half the size of raw `Float32`). Decoding on both Python (`Written._points`/`triangles`) and JavaScript (`stage.ts` `unpackPoints`/`unpackIndex`) applies the wrapping prefix sum in `Uint16Array` / `Uint32Array`; by the ring homomorphism $\mathbb{Z} \to \mathbb{Z}/2^k\mathbb{Z}$, recovery is **bit-exact** across architectures.
3. **WebGL2 `0xFFFF` Primitive Restart Boundary (`wide = len(vertices) > 65535`):**
   WebGL2 permanently enables `PRIMITIVE_RESTART_FIXED_INDEX`, reserving index `0xFFFF` (`65535 == GRID`) in `Uint16Array` element buffers as a primitive-restart sentinel rather than a vertex index. `Model.mesh()` therefore sets `wide = len(vertices) > GRID`: meshes with $\le 65{,}535$ vertices (max index `65534 = 0xFFFE`) safely use `Uint16Array`, whereas meshes with $\ge 65{,}536$ vertices automatically promote to `Uint32Array` (`wide: true`). In the committed assets, `hand1` exercises this path with 1 `wide: true` mesh (`78,046` vertices).
4. **Gzip Magic-Byte Guard (`GZIP_MAGIC = b"\x1f\x8b"`):**
   `stage.ts` `fetchBuffer()` inspects the first two bytes of every fetched `.bin.gz` buffer: if they equal `0x1f 0x8b` (e.g., Cloudflare static assets serving raw `.bin.gz` without `Content-Encoding: gzip`), the browser decompresses via `DecompressionStream('gzip')`; if a dev server already applied transparent HTTP decompression, `stage.ts` uses the bytes directly. To prevent a legitimately decompressed binary blob whose first two bytes happen to equal `0x1f 0x8b` from triggering catastrophic double-gunzip, `Blob.add()` checks `if self.size == 0 and data.startswith(GZIP_MAGIC)` and prepends 4 zero bytes (`b"\0" * 4`), keeping all offsets 4-byte aligned and guaranteeing no valid uncompressed blob ever starts with `0x1f 0x8b`.
5. **Cross-OS Deterministic Gzip Header (`Blob.write_gzip()`):**
   Compresses with `gzip.compress(..., compresslevel=9, mtime=0)` and normalizes RFC 1952 byte 9 (`OS` header field) to `0x03` (Unix): `raw[:9] + b"\x03" + raw[10:]` (safe because `FLG` byte 3 has no `FHCRC` bit set and the trailer CRC32 covers only uncompressed payload bytes). This eliminates macOS (`0x13`) vs. Linux (`0x03`) byte drift across re-exports.
6. **B-Rep Drawing Edge Extraction (`tessellate()`, `seam_edges()`, `drawing_lines()`):**
   Tessellates CadQuery shapes (`shape.tessellate(tolerance, 0.35)` converting mm to m), filters out periodic surface closure seams via OpenCascade `BRep_Tool.IsClosed_s(TopoDS.Edge_s(edge.wrapped), face.wrapped)`, discards edges shorter than `min_length_mm`, keeps straight `LINE` edges as 1 segment, and samples curved edges with `count = int(np.clip(length / 3.0, 4, 64))` chord segments.
7. **Provenance, Input Validation & Quaternion Loop Closure:**
   - `validate_commit_sha()` / `read_commit_sha(cwd)`: enforces exact `^[0-9a-f]{40}$` lowercase hex SHA read from `SNAPSHOT_SHA` or `git rev-parse HEAD`, validated in `Model.__init__()`, `Model.write()`, and `write_motion()`.
   - Strict schema validation (`allow_nan=False` on all JSON writes): `Model.mesh()` rejects non-finite vertices/lines, odd line endpoint counts, non-integer or out-of-bounds triangle indices; `Model.place()` rejects out-of-range mesh indices and non-finite/non-4×4 matrices; `write_motion()` rejects `< 1` frames, non-positive/bool `fps`, non-finite `speed`/`motion`/`arrays`, zero-norm quaternions, and reserved header key collisions (`source`, `how`, `fps`, `frames`, `speed`, `links`, `layout`, `motion`).
   - Kinematics utilities: Shepperd's 4-branch `matrix_to_quat_xyzw()` (max $\mathrm{SO}(3)$ reconstruction error `1.11e-15` across 1,004 test matrices including $180^\circ$ rotations), shortest-arc Z-heading delta `turn()` via `math.remainder(..., math.tau)`, antipodal sign removal `continuous_quaternions()`, and `check_loop_seam(motion, closing, max_pos_m, max_rot_deg=10.0)` implemented with explicit `raise AssertionError` (immune to `python -O`), verifying finiteness, interior step dot products (`motion[1:] · motion[:-1] > 0`), Euclidean closing position gap $\le \text{max\_pos\_m}$, wrap-seam hemisphere dot $> 0$, non-zero quaternion norms, closing hemisphere dot $> 0$, and geodesic rotation gap $2\arccos(\text{dot}) \le \text{max\_rot\_deg}$.

### 2.2 Per-Repository Exporters & Self-Verification Gates (All 5 Exporters + `preview_model.py`)

| Exporter Script | Upstream Repo & Output | Geometry & Motion Pipeline | Built-in Exporter Verification & Hardening (`0062055`) |
|---|---|---|---|
| `scripts/export_robot.py` (252 L) | `robot` / `tk1` -> `public/tk1/` (supports `--motion-only`) | Exports RobStride actuator STEP files (`RS00`, `RS02`, `RS03`, `RS04`) once as shared meshes (`tol=0.6, min_line=2.5 mm`), custom links (`tol=0.2, min_line=0.4 mm`), vendor parts (`tol=0.4, min_line=1.5 mm`). Runs trained `OnnxPolicy("assets/policies/walk.onnx")` at `FPS = 50 Hz` over `250 Hz` `ControlLoop` + `Mode.RUNNING` safety supervisor in MuJoCo (`WALK_SPEED = 0.25`, `SETTLE_S = 6.0`, `LOOP_STRIDES = 3`), flattening forward travel and yaw drift. | Asserts each shared actuator placed bbox `< 1 mm` vs. assembly solid; asserts CAD-vs-MuJoCo link frames `< 1 mm` standing and every 25th walking frame (verified `0.000 mm` in audit); enforces `check_loop_seam(max_pos_m=0.015, max_rot_deg=10.0)` (live seam `2.063 mm`); `--motion-only` validates existing `model.json` commit/repository parity via `validate_commit_sha`. |
| `scripts/export_hand1.py` (324 L) | `hand1` -> `public/hand1/` | Reads `build_all.part_table()` and `cad/kinematics.py` (`K.INSTANCES`, `WORLD = trans(0,0,-BASE_Z0) @ rot("z", 90)`). Shares repeated STLs plus 15 MG90S servo envelopes and wrist pitch/yaw servos. Generates a `5.0 s` (`FPS = 30`, 150 frames) minimum-jerk quintic wave $e(u)=u^3(10-15u+6u^2)$ between `open` and `fist` presets (`stagger=0.28 s`, `THUMB_EARLY_S=0.56 s`, `ORDER=pinky..thumb`). Stores 18-joint `jointData`. | Asserts servo envelope parity `< 1e-6 mm` vs. CAD; runs `trimesh.collision.CollisionManager` across all 150 frames (zero inter-link clashes); asserts `thumb_gap > fist_gap - 0.05 mm`; reads back via `Written` (`Posed(out)`) verifying frame error `< 5 µm`, STL bbox parity `< 0.3 mm`, and floor contact $z=0$ within `< 1 µm`. |
| `scripts/export_glove1.py` (423 L) | `glove1` -> `public/glove1/` | Builds size `M` exoskeleton (`FPS = 30`, `FRAMES = 120`, `4.0 s` cosine flex loop, `DETAIL = 4`). Turns synthetic bodies (`capsule`, `ball`, `rod`) in sectors so hidden-line rendering draws clean generator edges. In `0062055`, added `Ø5.0 mm` (`BALL_LINK_BARREL_D`), `12.5 mm` (`BALL_LINK_STEM_LEN`) RC M2 ball-link stem barrels meeting `Ø7.0 mm` eye spheres at exact intersection $z_{\text{meet}} = \sqrt{3.5^2 - 2.5^2}$ on all `*_link2` tips (with `0.4 mm` washer offset on `thumb_link2`) and both ends of all 6 trimmed `Ø2.0 mm` pushrods — eliminating `9.0–9.4 mm` floating-ball gaps introduced when upstream `glove1` shortened `link2`/`thumb_link2`. Stores `servoDeg` (13) and `handDeg` (13). | Runs upstream `check.Scene` (hand ranges, abduction range, servo limits, IK round-trip, feasibility, clash, pinch), closed-chain kinematics cross-checks, read-back verification (`worst_p < 1 µm`, `worst_r < 1e-5`, `worst_rod < 10 µm`), and payload budget gate (`<= 150,000` tris, `<= 1.5 MB`). |
| `scripts/export_dog1.py` (754 L) | `dog1` -> `public/dog1/` | Places torso + 16 shared parts (hip blocks, carriers, pitch shafts, motors, capstan drums, cranks, distal links, foot cups, squash balls with 3 great-circle drawing rings). Simulates `1 kHz` firmware trot (`500 mm/s` command, `FPS = 50`, `STAND_SETTLE_S = 2.0`, `WALK_SETTLE_S = 4.0`, `STRIDE_CHOICES = (4,3,2,1)`), re-closes 5-bar passive hinges via `sim.model.passive_angles`. Stores `jointData` (12) + `stand` pose. | Verifies every placed part bbox/Y-station `< 1 µm`, rope-on-rim over 25 angles/joint, 3 bolt/insert holes via B-Rep `isInside`, pins & foot balls `< 10 µm` vs. MuJoCo + firmware FK, `ctl.rejected == 0`, `knee_residual < 1 µm` (`raw_gap < 2 mm`), `check_loop_seam(max_pos_m=1e-3, max_rot_deg=5.0)` (`0062055`), pin separation `< 5 µm`, mid-frame slerp `halfway()` pin opening `< 0.5 mm`, foot slip `< 0.25 * speed / FPS`, `SINK_MAX = 5 mm`, and budget (`<= 150,000` tris, `<= 1.5 MB`). |
| `scripts/export_scene.py` (505 L) | `robot` / `tk1` -> `public/scene/` | Runs one simulated `tk1` `pick-named` MCP episode (`SEED = 11`, `AHEAD = 2.81 m`, `FPS = 20`, `PAUSE = 0.5 s`, `TAIL = 1.0 s`, `FAR_STOP = 1.0 m`, `STANDOFF = 0.22 m`, `BESIDE = 0.24 m`, `HEAD_AT_TABLE = (-25°, 34°)`, `DEPTH_RANGE = 4.0 m`, `200×150 = 30,000 px` depth clouds). Emits `scene.json` + `scene.bin.gz` (link frames, moving prop poses, depth point clouds, console rows, locates). | Pre-export hardening (`0062055`): unlinks stale `CALL_LOG` and passes explicit `log_path=CALL_LOG` to `Episode(...)` (fixing `FileNotFoundError` after upstream `tk1` routed `mcp.LOG` to `/dev/null`); raised `STANDOFF` from `0.18` to `0.22 m` for `ARRIVED = 0.03 m`; checks `sim.diverged` in `Recorder.step()` and `export()`; detaches `sim.step` before scoring; verifies back-projection vs. `skills.vision.pixel_to_base` (`atol=1e-9`), camera pose vs. MuJoCo (`< 1 mm`), locate point vs. cloud (`< 3 cm`), bottle grip (`< 3 cm` from grip, lifted `> 3 cm`), `tk1/model.json` link & 40-char commit parity, `allow_nan=False`, `sphere` prop shape support, and `MAX_BYTES = 3 MB`. |
| `scripts/preview_model.py` (86 L) | Utility (any `public/<model>/`) | Standalone headless Matplotlib isometric wireframe renderer reading via `tkmodel.Written` to inspect exported folders as PNGs without launching a browser. | Exercises the exact `Written` binary decoder path. |

### 2.3 Complete Committed Asset Inventory (`public/` at `site-full-r4` `65bfe3f`, Pre-Re-Export Snapshot)

All measurements below were extracted directly from the committed files on disk (read-only `stat` + gzip/JSON inspection):

| Folder | `model.json` | `model.bin` Raw -> `.gz` (Ratio) | Meshes (Own / Shared / Wide) | Links / Inst | Triangles | Line Segments | `motion.json` | `motion.bin` Raw -> `.gz` (Ratio) | Frames @ FPS (Duration) | Floor Speed | Committed `source` (Pre-Re-Export) |
|---|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---|
| `public/tk1/` | 19,332 B | 5,777,756 -> 1,486,600 B (25.7%) | 32 (27 / 5 / 0) | 27 / 22 | 436,708 | 52,720 | 1,038 B | 79,380 -> 64,088 B (80.7%) | 105 @ 50 (2.10 s) | 0.276 m/s | `repo="robot"`, `commit="167fc7e"` *(7-char stale; rejected by hardened `tkmodel.py` on next export)* |
| `public/hand1/` | 20,392 B | 2,265,648 -> 436,231 B (19.3%) | 27 (23 / 4 / **1 wide**) | 23 / 34 | 127,346 | 20,780 | 3,048 B | 107,400 -> 30,514 B (28.4%) | 150 @ 30 (5.00 s) | 0.0 m/s | `repo="hand1"`, `commit="0ddae417..."` (40-char) |
| `public/glove1/` | 39,767 B | 512,484 -> 115,601 B (22.6%) | 42 (0 / 42 / 0) | 54 / 85 | 33,610 | 11,010 | 3,134 B | 193,920 -> 107,874 B (55.6%) | 120 @ 30 (4.00 s) | 0.0 m/s | `repo="glove1"`, `commit="eeb437d1..."` (40-char, size M) |
| `public/dog1/` | 24,664 B | 820,308 -> 217,740 B (26.5%) | 17 (1 / 16 / 0) | 21 / 66 | 59,947 | 11,318 | 2,079 B | 64,188 -> 55,728 B (86.8%) | 100 @ 50 (2.00 s) | 0.4417 m/s | `repo="dog1"`, `commit="55c53c09..."` (40-char, 4 strides) |
| `public/scene/` | 6,285 B (`scene.json`) | 1,570,680 -> 1,199,681 B (76.4%) | — | 27 links | — | — | — | — | 850 @ 20 (42.45 s) | — | `repo="robot"`, `commit="314e3690..."` (15 console rows: 1 user + 14 calls; 3 depth looks = 69,560 pts [20,760 + 18,800 + 30,000]; 5 locates; 1 moving prop, 3 fixed) |
| **Total 3D + Scene** | **110,440 B** | **10,946,876 -> 3,455,853 B (31.6%)** | **118 meshes** | **125 model links** | **657,611** | **95,828** | **9,299 B** | **444,888 -> 258,204 B (58.0%)** | **1,325 frames** | — | **Total compressed binary + JSON payload: 3.83 MB across all 4 robots + 42.45 s MCP scene** |

**Static Identity & Metadata Assets under `public/`:**
- `public/og.png`: `1200×630` 8-bit RGB PNG (`217,633 B`), rendered deterministically by `scripts/og.mjs` (31 lines) via headless Playwright Chromium with SwiftShader (`--use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist`), hiding `[data-nav], .loader, .scroll`, waiting 16 s for hero draw-in, and failing non-zero on any `pageerror`, `console.error`, or `securitypolicyviolation`.
- `public/apple-touch-icon.png`: `180×180` PNG (`5,593 B`).
- `public/favicon.svg`: `439 B`.
- `public/_headers`: `767 B` (Cloudflare Workers Static Assets header template with `{inline-scripts}` token).
- `public/brand/*.svg`: 6 brand SVGs totaling `16,835 B`, pinned byte-for-byte by SHA-256 in `scripts/test_tkmodel.py` (`BRAND_SVG_SHA256`, synced to upstream `robot/assets/brand/` at `167fc7ea797dfa9ff0da4bd24c9c9eb73943a87b`):
  - `tk-mark-reverse.svg`: `e0cdd039951389bb15c32d9d6b81f44d0979c4718b01c26f8f15bfb691451be7`
  - `tk-mark.svg`: `76c50cf3c302453948a0fcdbf84a4ff538907c7b385198f7cee1364d4b970ec7`
  - `tk1.svg` (lowercase wordmark, `viewBox="0 0 344.5 185.5"`, replacing legacy uppercase width `432.8`): `355eefb159e4ddcd591477dd3083bba4c7da46fd001b82ff536dbaa7cfc46d28`
  - `total-kinematics-horizontal-reverse.svg`: `9662db759f37d491b97b2f80271ef34c0b67b4e2d13bdfe78e31fdef528ffe86`
  - `total-kinematics-horizontal.svg`: `af88209be96d9e4c2cf4bb89c8c67eba9ae49da85db173389cfab20f138a5436`
  - `total-kinematics-stacked.svg`: `0f2e521ee5eb91402fcc899db722d6acfff3102da7ff84d79622a043ced476d7`

### 2.4 Hardware-Honest Specification Cards (`src/data/site.ts`) & Upstream Sync Status

`src/data/site.ts` declares the four design cards with explicit provenance comments pointing to each owning repository (`tk1`'s `docs/plan.md` & `spec/`, `hand1`'s `stl/manifest.csv` & `bom/total.py`, `glove1`'s `cad/parameters.py`, and `dog1`'s `README` key numbers):

| Design ID | Description (`what`) | Fact 1 | Fact 2 | Fact 3 | Pre-Re-Export Sync Note |
|---|---|---|---|---|---|
| `tk1` | `A modular humanoid any AI model can drive (in design and simulation).` | `Height (CAD): 1.12 m` | `Mass (CAD): 21.8 kg` | `Actuators: 22 + 4 servos` | Matches upstream `tk1` CAD/spec |
| `hand1` | `A tendon-driven hand and forearm (in design and simulation).` | `Joints: 18` | `Printed parts: 70` | `Parts (BOM): $529` | Intentionally held at committed `0ddae417`; upstream `hand1-cad-guide-r5` BOM is `$541.48` -> update to `$541` on unified re-export |
| `glove1` | `A 13-DOF exoskeleton glove designed to drive hand1 (in design and simulation).` | `Joints: 13` | `Fingertips: Bare` | `Lets go in (firmware): 120 ms` | Matches upstream `glove1` firmware release time |
| `dog1` | `A rope-driven quadruped (in design and simulation).` | `Joints: 12` | `Mass (CAD): 7.5 kg` | `Trot (simulated): 0.43 m/s` | Intentionally held at committed `55c53c09`; upstream `dog1-cad-docs-r6` CAD mass is `8.88 kg` (HEAD) / `8.94 kg` (R6) -> update to `8.9 kg` and verify trot speed & `SINK_MAX` on unified re-export |

### 2.5 7-Task KineBench Validation Pipeline (`src/data/kinebench.ts`, `scripts/kinebench.mjs`, `src/data/kinebench.json`)

The KineBench pipeline eliminates benchmark copy drift by deriving every card's `"Scored"` question directly from the upstream `oracle` and `null` episode JSONL logs at both export time (`scripts/kinebench.mjs`, 200 lines) and Astro build time (`src/data/kinebench.ts`, 155 lines):

1. **Canonical 7-Task Registry (`KINEBENCH_TASKS`):**
   1. `pick-named` — regex matches `^Pick up the (.+?) and hold it\.$` <-> `holding the {target}` -> `"Is the {target} held up?"`
   2. `place-on-pad` — regex matches `^Put the (.+?) on the .+ pad, standing up\.$` <-> `the {item} stands on the pad` -> `"Is the {item} standing on the pad?"`
   3. `count` — regex matches `^How many \w+ objects are on the table\b` <-> `^answered (\d+)$` with integer `count >= 1` -> `"Is the answer {n}?"`
   4. `nearest-hand` — regex matches `\bnearest your (left|right) hand\b` <-> `^holding the .+$` -> `"Is the object nearest the {side} hand held?"`
   5. `sort-two` — regex matches `^Put each block on the pad of its own colour: the (\w+) block on the \1 pad and the (\w+) block on the \2 pad\.$` <-> `on their pads: {c1} block, {c2} block` -> `"Is each block on the pad of its own colour?"`
   6. `walk-to-ball` — regex matches `^Walk over to the \w+ ball and stop within half a metre of it\.$` <-> `^stopped (\d+\.\d+) m from the ball's centre$` with finite `0 <= gap < 0.56` -> `"Did it stop within half a metre of the ball?"`
   7. `walk-and-pick` (added in `e4da95b`) — regex matches `^Walk up to the table, pick up the (.+?) and hold it\.$` <-> `holding the {target}` -> `"Is the {target} held up while standing at the table?"`
2. **CLI Ingest Hardening (`scripts/kinebench.mjs`):**
   - Requires mutually exclusive `--repo <robot>` (reads `SNAPSHOT_SHA` or `git rev-parse HEAD`) or `--commit <40-hex-sha>`; rejects short SHAs, duplicate/unknown flags, missing values, and extra positionals.
   - `read(path, expectedAgent)` strips UTF-8 BOM, reports `path:lineno` on malformed JSON, requires `e.agent === expectedAgent`, rejects `e.error != null || e.stop === 'error'` (preventing unscored upstream diverged runs from silently passing as `null` failures), enforces integer `seed >= 0`, boolean `success`, finite `robot_seconds >= 0` (rejecting JSON `1e999` -> `Infinity` overflow), and finite call timestamps `c.t >= 0`.
   - Enforces non-empty oracle & null lists, 100% oracle pass, 100% null fail, zero duplicate tasks, exact set/count/index parity on `(task, seed, instruction)` across oracle and null arrays, runs `buildKineBenchTasks(episodes.oracle)`, and writes `{ source: { repository: 'tk1', commit }, oracle, null }` atomically only after every check succeeds.
3. **Committed `src/data/kinebench.json` Snapshot (`5,408 B`):**
   Currently holds the pre-re-export 6-task seed-0 snapshot (no `source` key yet; 6/6 oracle pass, 6/6 null fail):
   - `pick-named` (`15.5 s`, 3 calls), `place-on-pad` (`22.4 s`, 4 calls), `count` (`0 s`, 1 call, answered `2`), `nearest-hand` (`15.5 s`, 3 calls), `sort-two` (`42.0 s`, 6 calls), `walk-to-ball` (`11.1 s`, 3 calls, `0.39 m` vs. null `1.52 m`). Both `kinebench.ts` and `checks.mjs` dynamically derive `expectedTaskCount` from `kinebench.json`, so both the current 6-task snapshot and the upcoming 7-task re-export (`+ walk-and-pick` + `source`) build and pass seamlessly.

---

## 3. Hidden-Line WebGL2 Portal Runtime, Accessibility, Contrast & Motion Architecture

### 3.1 Page Architecture & Valid HTML5 Landmarks

`src/pages/index.astro` renders `<Layout>` containing a skip link (`<a class="skip mono" href="#main">Skip to main content</a>`), `<Nav />`, `<main id="main">` housing 9 sections — `Hero` (`#top`), `Mission` (`#mission`), `Design` (`#tk1`), `Intelligence` (`#intelligence`), `KineBench` (`#kinebench`), `Design` (`#hand1`, `#glove1`, `#dog1`), `Research` (`#research`), and `Close` (`[data-close]`, moved inside `<main>` in `ce3a042`) — followed by `<Footer />` (with deterministic copyright year `2026`). `<script>import '../scripts/main';</script>` sits inside `<Fragment slot="head">` so compiled `dist/index.html` terminates strictly with `</footer></body></html>` (fixing an Astro HTML5 bug where trailing scripts appeared after `</html>`). `src/pages/404.astro` passes `noindex` to `<Layout>`, omitting `rel="canonical"` and `og:*`/`twitter:*` tags and rendering a visible `<h1>404 — Page not found</h1>` with a home link.

### 3.2 Hidden-Line CAD Renderer & Resilient Asset Loader (`src/scripts/stage.ts`, `run.ts`, `main.ts`)

- **Hidden-Line Shading (`stage.ts`, 858 L):** Each rigid link mesh renders twice in the same scene graph: (1) an opaque occlusion pass using a single shared `ShaderMaterial` (`FACES`: `uBg + uInk * (0.004 + key * 0.008 + rim * 0.03)`, `DoubleSide`, `polygonOffset: true`, `polygonOffsetFactor: 1`, `polygonOffsetUnits: 1`) that hides back-facing CAD edges without flat plastic shading, and (2) a crisp `LineSegments` pass using a shared `LineBasicMaterial` (`LINES`, opacity `0.82`; or `0.82 * 0.3 = 0.246` for the translucent `wearer` reference hand in `glove1`). Across every loaded robot, Three.js material count is bounded to **$\le 3$ distinct materials per model** (enforced by check 16).
- **Procedural Scrolling Floor & Depth Cloud (`stage.ts`, `run.ts`):** A custom `floorFragment` GLSL shader draws a dual-scale `0.1 m` / `0.5 m` coordinate grid translated continuously by `uOffset` at each model's physical walking speed (`tk1`: `0.276 m/s`, `dog1`: `0.4417 m/s`), attenuated by radial `uReach` and contact `uShadow`. During the `#intelligence` section, `run.ts` (298 L) replays the `42.45 s` recorded MCP episode in lockstep with the scrolling console rows, projecting up to 30,000 depth-camera points (`3` `look` calls totaling `69,560` points) and `5` 3D locate markers.
- **Zero-Freeze Decoupled Draw-In & Shot Switching:** `Model.tick(dt, walkDt, still)` advances the progressive wireframe draw-in (`plot += dt / 2.8`) independently from walk-halt damping (`walkDt = dt * (1 - halt)`), resolving Council R1 finding `CARBON-1` where scrolling upward from `#hand1` back to `#intelligence` previously froze `tk1` at `0 / 105,440` drawn vertices.
- **Abort-Safe Retries & Parallel Fetch:** `model.json` and `model.bin.gz` (plus `scene.json` and `scene.bin.gz`) launch concurrently via `Promise.all`. `Stage.loadController()` links per-load child `AbortController`s to `this.abort` so `Stage.dispose()` cancels in-flight `ReadableStream` readers and `waitMs()` backoff timers (`1 s / 2 s / 4 s` across 4 retries for network `TypeError` and HTTP `5xx`) with zero post-dispose retries or console `AbortError`s on `pagehide`. On `webglcontextrestored`, the renderer re-applies `BG` clear color and re-renders the active shot.

### 3.3 Typography, Font Payload Optimization & WCAG 2.1 Contrast Table

Commit `ce3a042` eliminated 25 unused font subsets/weights (`hubot-sans/standard.css` 2-axis `wght+wdth` at `93,100 B` + unused `ibm-plex-mono/500.css` + non-Latin subsets), switching to `hubot-sans/wght.css` (`48,284 B`, **-44,816 B / -48.1%**), `instrument-serif/latin-400.css`, `latin-400-italic.css`, and `ibm-plex-mono/latin-400.css`. Emitted `.woff2` files dropped from **31 to 6**, preloading only `hubot-sans-latin-wght-normal.woff2` and `instrument-serif-latin-400-italic.woff2`, while marking `/tk1/*` preloads `fetchpriority="low"`.

All dark-surface tokens (`color-scheme: dark`, `src/styles/global.css`) meet WCAG 2.1 AA text (`>= 4.5:1`) and non-text UI (`>= 3.0:1`) contrast thresholds using the exact `0.04045` sRGB linearization cutoff:

| Token / UI Element | Hex / Value | Surface `--bg` (`#0b0b0c`) | Surface `--bg-2` (`#111113`) | Surface `--bg-3` (`#17171a`) | WCAG 2.1 Gate |
|---|---|---:|---:|---:|---|
| `--ink` (primary text) | `#edebe5` | **16.50 : 1** | **15.82 : 1** | **15.01 : 1** | AAA text |
| `--ink-2` (secondary copy) | `#a3a09a` | **7.54 : 1** | **7.23 : 1** | **6.86 : 1** | AAA / AA text |
| `--ink-3` (labels / muted copy) | `#8a8780` | **5.49 : 1** | **5.26 : 1** | **4.99 : 1** | AA text (`>= 4.5:1`) |
| `--signal` (accent / paused selected tick) | `#ff5b2e` | **6.36 : 1** | **6.10 : 1** | **5.78 : 1** | AA text & UI |
| Unselected KineBench tick, Hero scroll track, `.deck-toggle` border | `#6b6964` | — | **3.44 : 1** (`4.60 : 1` vs. `--ink`) | — | AA non-text UI (`>= 3.0:1`) |
| Selected KineBench tick at `t = 0` (`4 px` height) | `#bc4626` | — | **3.63 : 1** (`4.36 : 1` vs. `--ink`) | — | AA non-text UI (`>= 3.0:1`) |

### 3.4 Progressive Enhancement, Live Reduced-Motion & WCAG 2.2.2 Pause Control

- **Fail-Open Progressive Enhancement:** CSS hides reveal/console/deck staging elements *only* when JS explicitly adds `.reveal-ready`, `.console-ready`, and `.deck-ready`. Under blocked module JS (`**/_astro/*.js`), `no-js`, or `@media print`, every `[data-reveal]` block stays at `opacity: 1`, all KineBench cards stack visibly with zero orphan `tabpanel` ARIA roles, and the `#intelligence` console displays the complete `t+42.5 s` trace in a scrollable `tabindex="0"` `<div role="region"><ol role="list">`.
- **Single Live `prefers-reduced-motion` Source + In-Page Pause (`[data-motion-toggle]`):** `main.ts` maintains one live `matchMedia('(prefers-reduced-motion: reduce)')` listener combined with an in-page WCAG 2.2.2 `Pause motion` / `Resume motion` toggle (`aria-pressed`, `.motion-paused`). Activating either stops WebGL at `0` idle frames (only rendering `frames = 3` invalidate ticks on shot change), destroys Lenis smooth scrolling (`syncLenis`), pauses SMIL SVGs (`pauseAnimations()` + `setCurrentTime(0)`), halts KineBench auto-advance, snaps `#intelligence` to the finished run, and disables Hero drag — and cleanly reverses on resume while preserving any explicit user pause across OS motion flips.
- **Responsive Parity & Mobile Disclosure:** `PHONE = '(max-width: 900px)'` uses live `matchMedia` matching CSS breakpoints across all 5 files (`stage.ts` `narrow` flag & camera `view.offsetX`); compact `<= 960 px` viewports expose an accessible `[data-nav-toggle]` disclosure menu with `.no-js` fallback, `<= 1 px` horizontal overflow at `320×568`, and `@media (max-height: 440px)` sticky header release.

---

## 4. Automated Verification Pyramid

### 4.1 Python Exporter & Format Unit Suite (`scripts/test_tkmodel.py`, 407 lines — 17 Functions, 27 Passed / 1 Skipped)

Requires only `numpy` and `pytest` (zero CadQuery/MuJoCo dependency in CI):

| # | Test Function | Cases | Exact Invariant Verified |
|---|---|---:|---|
| 1 | `test_a_turn_is_measured_the_short_way_round` | 4 | `turn()` wraparound across $\pm 180^\circ$ (`179 -> -179 = +2°`, `-179 -> 179 = -2°`, `10 -> 15`, `0 -> 0`) |
| 2 | `test_a_blob_never_starts_the_way_gzip_does` | 1 | `Blob.add()` prepends 4 zero bytes when offset-0 payload begins with `0x1f 0x8b`, preserving 4-byte alignment |
| 3 | `test_a_blob_that_starts_otherwise_is_unchanged` | 1 | Normal offset-0 payload stays at byte offset `0` |
| 4 | `test_mesh_index_switches_to_uint32_before_webgl2_primitive_restart` | 1 | `65,535` verts -> `wide=False` (`Uint16`); `65,536` verts -> `wide=True` (`Uint32`), round-tripped via `Written.triangles(0)` |
| 5 | `test_read_commit_sha_requires_full_40_hex_sha` | 1 | `SNAPSHOT_SHA` accepts 40-char lowercase hex, rejects 7-char `"167fc7e"` and `"not-a-sha"` |
| 6 | `test_model_and_write_motion_reject_invalid_commit_shas` | 5 | Rejects `"167fc7e"`, `"A"*40`, `"not-a-sha"`, `""`, `None` in `Model()` and `write_motion()` without creating files |
| 7 | `test_write_motion_accepts_full_40_hex_commit_sha` | 1 | Valid 40-char SHA persisted in `motion.json` `source` |
| 8 | `test_exporters_use_read_commit_sha_instead_of_raw_git` | 5 | AST-parses every `scripts/export_*.py` (`dog1`, `glove1`, `hand1`, `robot`, `scene`): must import & call `read_commit_sha`, must never contain `"rev-parse"` |
| 9 | `test_continuous_quaternions_removes_antipodal_sign_flips` | 1 | Removes $q \to -q$ sign flips so all consecutive dot products $> 0$ |
| 10 | `test_check_loop_seam_enforces_position_and_quaternion_closure` | 1 | Verifies `2 mm` passing seam; rejects `50 mm` gap, wrap-boundary antipodal flip, `90°` orientation jump, 4-frame interior antipodal flip, and `NaN` |
| 11 | `test_blob_write_gzip_normalizes_mtime_and_os_header` | 1 | Verifies `GZIP_MAGIC`, `FLG == 0x00`, `mtime == 0`, RFC 1952 byte 9 `OS == 0x03`, exact payload round-trip |
| 12 | `test_model_mesh_and_place_validate_bounds_and_finiteness` | 1 | Rejects `NaN`/`Inf` verts/lines, odd line endpoints, out-of-bounds/negative/float triangle indices, bad mesh index, non-finite 4×4 matrix |
| 13 | `test_write_motion_validates_frames_fps_finiteness_and_keys` | 1 | Rejects 0 frames, `fps=0`/`True`, `NaN` motion/`speed`/`arrays`, zero-norm quaternion, reserved key collisions in `extra`/`arrays` |
| 14 | `test_exporter_hardening_invariants` | 1 | AST/source guard on `tkmodel.py` (`allow_nan=False >= 2`), `export_scene.py` (`log_path=CALL_LOG`, `validate_commit_sha`, `diverged`, `STANDOFF >= 0.22`), `export_glove1.py` (`BALL_LINK_STEM_LEN`, `BALL_LINK_BARREL_D`), `export_robot.py` (`commit mismatch`), `export_dog1.py` (`check_loop_seam`) |
| 15 | `test_brand_svgs_match_pinned_hashes_and_tk1_is_lowercase` | 1 | Asserts `viewBox="0 0 344.5 185.5"` on `tk1.svg` and exact SHA-256 equality for all 6 `public/brand/*.svg` files |
| 16 | `test_brand_svgs_match_sibling_robot_repo` | 1 (skip) | Compares `public/brand/*.svg` byte-for-byte against `../tk1/assets/brand` or `../robot/assets/brand`; visibly `pytest.skip`s when isolated |
| 17 | `test_lowercase_tk_naming_and_no_legacy_names` | 1 | Scans `README.md`, `src/`, `scripts/` for `\b(TK1|TK2|tkdog|tkbench|tkhand)\b` (word boundary safely permits `TK1_MCP_LOG`) |

### 4.2 Node Unit Suites (`npm test`: 22/22 Passed)

- **`scripts/csp.test.mjs` (158 lines, 13 tests):** Inline vs. external `<script>`, `data-src` attribute safety, `src=` inside quoted attribute values, non-executable JSON vs. executable `module`/`importmap`, 1-character SHA-256 sensitivity, multi-page hash deduplication, event handler (`on*`) & `javascript:` rejection, comments & `<script>`/`<style>` raw-text isolation (including `'<!--'` inside script strings), `dist/_headers` substitution, missing `{inline-scripts}` token error, HTML5 §13.2.3.5 CRLF/CR-to-LF hash normalization, adversarial HTML5 scanner bypass vectors (decimal/hex entities, tab/LF obfuscation, `xlink:href`, `action`, `formaction`, `srcdoc`, `--!>` comment close, attribute-embedded `<script>`/`<!--`, `</script foo>`, parameterized MIME types, SVG `<script href>`), and empty-source double-space cleanup + Cloudflare `< 2000` char header line limit enforcement.
- **`scripts/kinebench.test.mjs` (549 lines, 9 tests):** 40-char `--commit` metadata, short SHA rejection, `--repo` `SNAPSHOT_SHA` lookup, missing/empty/duplicate flags & extra positionals, `scoredCheck` derivation across all 7 tasks including `walk-and-pick` plus contradictory/errored/wrong-agent/non-finite rejection, failed/empty oracle rejection without creating `--out`, empty/unscored/incomplete null rejection, passing-null/duplicate-task/seed-mismatch rejection, and errored-null/errored-oracle/wrong-agent/missing-success/`1e999`-overflow/missing-calls rejection + 7-task `walk-and-pick` CLI end-to-end round-trip.

### 4.3 Complete 23-Check Playwright Behavioral & Visual Matrix (`scripts/checks.mjs`, 1,645 lines)

Executed against live `wrangler dev` (`URL=http://127.0.0.1:8788`), so every HTTP response passes through Cloudflare's real static-assets header engine (`public/_headers` -> `dist/_headers`). Central harness invariants:
- `open()` attaches `pageerror`, `console.error`, and pre-load `securitypolicyviolation` listeners to `page.problems`, asserted to be empty in `check()` across all 23 checks (narrow `allow404` scoped strictly to `/no-such-page`; narrow `ignoreProblems` only on deliberate fault-injection tests `load-retried`, `dispose-aborts`, `reveal-fallback`).
- `ONLY=` exits non-zero (`FAIL ONLY: matched 0 check(s); unknown=[...]`) if an unknown or zero-match filter is passed.
- Uses `sharp` to decode real rendered PNG pixels for WCAG 2.1 contrast (`0.04045` threshold), WebGL bright-pixel recovery, and SMIL SVG pixel-freeze verification, and `settleDeck()` (waiting for reveal completion + 2 stable rAFs) to eliminate CPU-load flake.

| # | Check Name | Source Line | Category | Exact Invariants Verified |
|---|---|---:|---|---|
| 1 | `headers` | L230 | Security / Edge | HTTP `200`/`404` on `/`, `/no-such-page`, `/tk1/model.{json,bin.gz}`; all 7 security headers with exact directives (CSP `sha256-...`, no `unsafe-inline`/`unsafe-eval` in `script-src`, HSTS `>= 31536000; includeSubDomains`, `nosniff`, `DENY`, `strict-origin-when-cross-origin`, `COOP: same-origin`, `Permissions-Policy`); `/_astro/*` `Cache-Control: public, max-age=31536000, immutable`; `X-Robots-Tag: noindex` on `.workers.dev` and preview hosts (`v1-totalkinematics-tech.example.workers.dev`) vs. absent on custom domain |
| 2 | `csp` | L286 | Security / 404 | Condition-waited load of all 4 models + `run` (`dog1,glove1,hand1,tk1,run`) with 0 CSP/runtime errors; verifies `.js` class swap on `/` and `/no-such-page` (`404` status, visible `<h1>`, home link, `noindex` meta, no `canonical`/`og:url`) |
| 3 | `no-silent-404` | L331 | Harness Self-Test | Ensures `fetch('/definitely-missing-asset-check')` triggers a recorded 404 console problem in `page.problems` (guards against global 404 swallowing) |
| 4 | `cloudflare-beacon` | L342 | Security / CSP | Injects Cloudflare Web Analytics script `https://static.cloudflareinsights.com/beacon.min.js/check` posting to `/cdn-cgi/rum` under active CSP; 0 violations |
| 5 | `context-restored` | L378 | WebGL Resilience | Invokes `WEBGL_lose_context` lose + restore; verifies cleared background pixel within `±2` RGB AND `sharp` `brightPixels(heroRect)` `brightBefore >= 1000` and `brightAfter >= 0.5 * brightBefore` |
| 6 | `load-retried` | L398 | Network Resilience | Aborts first `/hand1/model.bin.gz` request with `internetdisconnected`; asserts automatic retry loads `hand1` |
| 7 | `drag-released` | L417 | Interaction / Hit-Test | Verifies `.loader` is non-blocking (`elementFromPoint === [data-drag]`, `pointerEvents: none`, `userSelect: none`, `visibility: hidden`); drag rotates hero with 0 text selection; tests `blur`, `pointercancel`, right-click (`button: 2`) ignored, and `pointermove` with `buttons: 0` releasing drag |
| 8 | `pixel-ratio` | L490 | HiDPI Rendering | CDP `Emulation.setDeviceMetricsOverride` `deviceScaleFactor: 2` + `resize` -> `renderer.getPixelRatio() === 2` and canvas width `2880` |
| 9 | `dispose-aborts` | L504 | Cleanup / Leaks | Routes `404` on `tk1/model.json` + `503` on `tk1/model.bin.gz` -> verifies `.no-webgl` fallback and `0` post-dispose retries over `3.5 s` |
| 10 | `reverse-scroll-plot` | L529 | WebGL Lifecycle | Scrolls `#intelligence -> #hand1 -> #intelligence` at `920×480`; asserts `tk1.plot === 1`, `incomplete === 0`, `drawn === total >= 100,000` (`105,440` vertices) |
| 11 | `breakpoint` | L582 | Responsive Parity | Tests viewport widths `899`, `900`, `901 px`: `stage.narrow === matchMedia('(max-width: 900px)').matches` and desktop vs. phone `camera.view.offsetX` |
| 12 | `reduced-motion-idle` | L598 | Reduced Motion | Under `reducedMotion: 'reduce'`: Hero drag hidden/inert, `0` WebGL frames rendered over `1.5 s` at top and `#hand1`, non-zero frames upon shot transition |
| 13 | `hero-scroll-cue` | L636 | Contrast / Visual | Under `reduce`: `.hero .scroll` visible, `animationName: none`, `.tick::after` unclipped inside `22 px`, both computed CSS AND `sharp` rendered pixel contrast `>= 3.0:1` vs. `#111113` |
| 14 | `reduced-motion-live` | L719 | Live MQL Sync | Flips `no-preference -> reduce` (deck halts, console snaps to finished run, WebGL idles, Hero drag disables) and `reduce -> no-preference` (deck resumes, explicit user pause survives round-trip, WebGL resumes, idempotent `enableDrag`, mid-drag flip to `reduce` cancels cleanly) |
| 15 | `fetch-parallel` | L906 | Network Perf | Delays `hand1/model.json` and `scene/scene.json` by `800 ms`; asserts `.bin.gz` starts before `.json` response completes |
| 16 | `shared-materials` | L925 | GPU Efficiency | Loads all 4 robot models; asserts `<= 3` distinct Three.js material instances per model |
| 17 | `short-viewport` | L953 | Layout Geometry | At `1440×600`: `#intelligence h2` clears navbar bottom, `.console` bottom stays inside `.wrap` |
| 18 | `mobile-mission` | L970 | Mobile Layout | At `390×844` and `320×568`: `#mission ol li` vertical stacking gap `>= 16 px` |
| 19 | `console-reachable` | L983 | ARIA / Scroll | `1440×900` & `390×844` × (`animated`, `reduce`, `no-js`) (6 runs): asserts `<div role="region"><ol>` (no `<ol role="region">`), pinned task prompt visible & unmasked, static modes scrollable + `tabindex="0"` + final clock `t+42.5 s` |
| 20 | `no-js-reduced` | L1085 | Progressive Enh. | Under `javaScriptEnabled: false`: `.loader`/`.drag`/`.deck-bar`/`.ticks` hidden, all `expectedTaskCount` KineBench cards visible, `0` orphan `tabpanel`s via CDP `Accessibility.getFullAXTree`, Bloch sphere pixels frozen (`sharp`); under `reduce`: zeroed animation/transition durations and finished console |
| 21 | `kinebench-a11y` | L1177 | WCAG / APG Carousel | CDP AX tree APG `region` + `roledescription="carousel"`, `tablist`/`tab`/`tabpanel` (no `slide` roledescription); ignores `Alt+ArrowRight`; updates ARIA before `focus`; active panel hit-testing & double-click text selection; `#mission` anchor focuses `<h2>`; `>= 3.2:1` tick contrast (computed at `t=0` + `sharp` pixels) & `selH > unselH`; `>= 44 px` toggle first in tab order; sticky `Tab -> Shift+Tab -> Tab+Space` pause cycle; word-count dwell scaling (`sort-two >= 8000 ms`); `390×844` touch tap hold |
| 22 | `motion-pause` | L1561 | WCAG 2.2.2 Control | Clicking `[data-motion-toggle]` adds `.motion-paused`, sets `aria-pressed="true"`, idles `tkStage` (`0` frames over `1 s`), and resumes cleanly on second click |
| 23 | `reveal-fallback` | L1594 | Fail-Open / Print | Aborts `**/_astro/*.js` -> all `[data-reveal]` remain at `opacity: 1`; at `320×568` checks `<main [data-close]>`, skip link `#main`, `<= 1 px` horizontal overflow, mobile nav `[data-nav-toggle]`; under `@media print`, all `[data-reveal]` stay at `opacity: 1` |

- **Companion Visual Regression Harness (`scripts/shots.mjs`, 73 lines):** Captures 15 desktop (`1440×900`) shots — including upward reverse-scroll verification (`13-up-hand1`, `14-up-intel-end`, `15-up-tk1`) — and 12 mobile (`390×844`) shots. Setting `REDUCED=1` freezes every model so two builds diff pixel-for-pixel; exits non-zero on any page or console error.

---

## 5. Cloudflare Workers Static Assets, Build-Time CSP & CI Deployment Model

### 5.1 Edge Deployment Configuration (`wrangler.jsonc`)

```jsonc
{
  "$schema": "node_modules/wrangler/config-schema.json",
  "name": "totalkinematics-tech",
  "compatibility_date": "2026-10-01",
  "workers_dev": true,
  "preview_urls": true,
  "assets": {
    "directory": "./dist",
    "not_found_handling": "404-page"
  }
}
```
The site deploys as a **pure Cloudflare Workers Static Assets worker** (no custom `main` JS Worker script), serving `./dist` directly from Cloudflare's edge with custom `404.html` handling (`not_found_handling: "404-page"`).

### 5.2 Build-Time HTML5 CSP Hash Scanner (`scripts/csp.mjs`, 231 lines) & `public/_headers`

To eliminate drift between Astro's emitted inline scripts and the strict hash-only Content Security Policy, `astro.config.mjs` registers `inlineScriptHashes()` on the `astro:build:done` hook:
1. **Single-Pass HTML5 State-Machine Scanner (`inlineScriptSources()`):** Replaces fragile regex scanning with a linear HTML5 parser that:
   - Skips HTML5 comments (`<!-->`, `<!--->`, `-->`, `--!>`) and `<![CDATA[...]]>`, and isolates raw-text `<script>` / `<style>` bodies (handling `</script ...>` closing tags and ignoring `'<!--'` inside script strings).
   - Parses tag attributes respecting single/double quotes so `<script>` or `<!--` inside attribute values cannot spoof tag boundaries.
   - Fails the build if any page contains `on[a-z]+` event handlers, `srcdoc`, or `javascript:` URLs in `href`/`xlink:href`/`action`/`formaction`/`src`/`data` — even after numeric/hex/named HTML entity decoding and ASCII control/whitespace (`\x00-\x20`) stripping.
   - Evaluates only inline `<script>` elements lacking `src`, `href`, and `xlink:href` whose `type` belongs to `EXECUTABLE_SCRIPT_TYPES` (empty, `module`, `importmap`, `speculationrules`, and standard JS MIME types; ignoring non-executable JSON/LD blocks).
   - Normalizes `\r\n` and lone `\r` to `\n` per HTML5 §13.2.3.5 before computing `'sha256-<base64>'`, deduplicates and sorts hashes across all sorted `.html` files in `dist/`.
2. **Header Injection & Cloudflare Limits (`writeInlineScriptHashes()`):** Requires `{inline-scripts}` to appear **exactly once** in `dist/_headers`, collapses double spaces if zero inline scripts exist, and throws if any emitted `_headers` line reaches Cloudflare's `2000`-character limit (`CLOUDFLARE_MAX_HEADER_LINE = 2000`). Today's build emits exactly **1 hash** (`'sha256-oRW4srJaN/1gynlNlELSnSD9T7cMopnCchSVGQZ3k0c='` for the 70-byte `no-js -> js` class swap script).

### 5.3 Exact Security Headers, Caching Semantics & Preview Noindex (`public/_headers`)

- **Global `/*` Security Baseline (7 headers):**
  - `Content-Security-Policy`: `default-src 'self'; script-src 'self' {inline-scripts} https://static.cloudflareinsights.com; style-src 'self' 'unsafe-inline'; img-src 'self'; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'; frame-ancestors 'none'`
  - `Strict-Transport-Security`: `max-age=31536000; includeSubDomains`
  - `X-Content-Type-Options`: `nosniff`
  - `Referrer-Policy`: `strict-origin-when-cross-origin`
  - `X-Frame-Options`: `DENY`
  - `Cross-Origin-Opener-Policy`: `same-origin`
  - `Permissions-Policy`: `camera=(), microphone=(), geolocation=(), payment=(), usb=(), accelerometer=(), gyroscope=(), magnetometer=()`
- **Immutable vs. Revalidated Caching:**
  - `/_astro/*` carries `Cache-Control: public, max-age=31536000, immutable` (content-hashed Vite/Astro JS, CSS, `.woff2`). *Documented Cloudflare trade-off (`deep-w3-site-ci-wrangler-carbon.md`):* Workers Static Assets `assets.worker.js` applies `_headers` path rules regardless of HTTP status, so missing paths under `/_astro/*` inherit the `immutable` header unless a custom Worker `main` script wraps responses.
  - Unhashed 3D model and scene files (`/tk1/*`, `/hand1/*`, `/glove1/*`, `/dog1/*`, `/scene/*`) intentionally omit `immutable`, inheriting Cloudflare's default `public, max-age=0, must-revalidate` with strong `ETag`s so a client can never fetch a newly deployed `model.json` paired with a stale cached `model.bin.gz` whose byte offsets shifted.
- **Preview & Workers.dev Indexing Guard:** `https://:project.:account.workers.dev/*` injects `X-Robots-Tag: noindex`, verified against `miniflare`'s `assets.worker.js` and `checks.mjs` Check 1 to match both `*.workers.dev` and `<version>-<project>.<account>.workers.dev` preview URLs while leaving the custom apex domain indexable.

### 5.4 Continuous Integration Pipeline (`.github/workflows/ci.yml`, 71 lines)

Runs on `push` to `main` and every `pull_request` with least-privilege `permissions: { contents: read }`, PR `concurrency` cancel-in-progress (`ci-${{ github.ref }}`), and `timeout-minutes: 15`:
1. `actions/setup-node@v4` reading `.node-version` (`24`) with npm cache -> `npm ci`.
2. `npm run check` (`astro check`) -> `npm test` (`22/22`) -> `npm run build` (`dist/` + CSP hash injection).
3. `actions/setup-python@v5` (Python `3.12`) -> `pip install numpy pytest` -> `pytest scripts -q` (`27 passed, 1 skipped`).
4. `npx playwright install --with-deps chromium`.
5. Starts `WRANGLER_SEND_METRICS=false npx wrangler dev --ip 127.0.0.1 --port 8788` (without deprecated `--local`), polls `http://127.0.0.1:8788/` up to `120 × 0.5 s`, dumps `$LOG_FILE` on any non-zero exit via `trap cleanup EXIT`, and runs `URL=http://127.0.0.1:8788 node scripts/checks.mjs` (all 23 browser checks, 10-minute step timeout).

---

## 6. Deterministic LLM UI-Smell Auditing System

AI-generated web interfaces repeatedly exhibit recognizable aesthetic and copy failure modes ("LLM UI slop") — fake pulsing telemetry, internal stack leakage, numbered tactical eyebrows, purple aurora orbs, thick rounded left accent stripes, chrome emojis, startup hype copy, and second-order "tasteful AI" clichés — that pass conventional HTML validators, TypeScript checks, and layout tests. To enforce **motivated UI craft** deterministically across agentic edits, the T3 workspace implements a three-layer architecture rooted in shared policy, deterministic static linting, and non-blocking PostToolUse hooks complemented by a semantic human-eye audit.

### 6.1 Three-Layer Architecture

1. **Shared Workspace Policy (`policy.json`):**
   - `ui.markupExts`: `[".tsx", ".jsx", ".html", ".htm", ".vue", ".svelte", ".astro"]`
   - `ui.styleExts`: `[".css", ".scss"]`
   - `ui.skipDirs`: 15 generated/vendor/test directories (`node_modules`, `.git`, `.next`, `dist`, `build`, `out`, `coverage`, `__tests__`, `__mocks__`, `.turbo`, `.vercel`, `.nuxt`, `.svelte-kit`, `.astro`, `vendor`).
   - `claudeHooks.PostToolUse`: binds `Edit|Write|MultiEdit` to `python3 hooks/ui-smell-guard.py` (`timeout: 10 s`).
2. **Deterministic Static Scanner (`bin/lint-ui-smells.mjs`, 559 lines, zero external npm dependencies):**
   - **CLI Modes:** explicit paths/directories, `--diff [base]` (changed + untracked UI files vs. git base), `--staged`, `--stdin-file <path>`, `--lines <ranges>` (e.g., `10-25,40`), `--json`, and `--warn-only`. Exit codes: `0` when clean or `--warn-only` / `warn`-only; `1` on any `error`-severity smell; `2` on git diff failure.
   - **Parsing & Noise Control:** Replaces `{/* */}`, `<!-- -->`, and `/* */` block comments with space-padded newlines (`stripBlockComments`) preserving exact 1-based line numbers; skips `*.test.*`/`*.spec.*`/`__tests__`/`__mocks__` unless explicitly passed; ignores pure JS comment lines (unless mimicking tactical `// 01 —` banners); extracts rendered UI text via 5 patterns in `extractUiTextSegments()` (`>text<`, open-tag trailing text, close-tag leading text, 16 UI copy props/keys including `title`, `subtitle`, `label`, `heading`, `tagline`, `description`, `placeholder`, `eyebrow`, `badge`, `cta`, `buttonText`, `emptyText`, `helperText`, `caption`, `statusText`, `aria-label`, and bare multiline JSX/HTML text lines).
   - **Motivated Opt-Outs:** Inline `ui-smell-ok: <reason>` (same line or immediately preceding line in `//`, `/* */`, `{/* */}`, or `<!-- -->` comment syntax) or file-level `ui-smell-ok-file: <reason>` within the first 10 lines.
3. **PostToolUse Guard Hook (`hooks/ui-smell-guard.py`, 256 lines) & Semantic Human-Eye Skill (`skills/ui-smell-audit/SKILL.md`, 86 lines):**
   - **Line-Scoped Diff Precision:** On `Edit`/`MultiEdit`, `find_snippet_line_ranges()` locates every exact line range of each `new_string` inside the saved file and invokes `lint-ui-smells.mjs --json --warn-only --lines <ranges> <file>` (5 s subprocess timeout), ensuring edits to legacy files surface zero unrelated pre-existing findings.
   - **Non-Blocking Fail-Safe Contract:** Always exits `0`, stays silent on non-UI or clean edits, caps surfaced feedback at `MAX_FINDINGS = 6` via `hookSpecificOutput.additionalContext`, and logs internal failures silently to `runtime/hook-errors.log`.

### 6.2 Complete 8-Smell Taxonomy & Deterministic Detection Rules (`lint-ui-smells.mjs`)

| # | Rule ID | Scope | Severity | Exact Deterministic Detection Logic | Suppression / Domain Safeguard |
|---|---|---|---|---|---|
| 1 | `monospace-eyebrow` | Markup | `warn` (style) / `error` (copy) | **Style (`warn`):** `font-mono` + `uppercase` + `tracking-(wider\|widest\|[0.1-9...]\|[1-9...])` + `text-(xs\|[9\|10\|11]px)` on `<span>`, `<p>`, `<div>`, or `<label>`. **Copy (`error`):** `// 01 — CONFIGURATION`, `01 // OVERVIEW`, `// SYSTEM STATUS` prefixes in visible text segments. | Preserves legitimate tabular monospace data, code, and console timestamps |
| 2 | `context-leakage` | Markup text | `error` | Matches internal stack/editor/prompt/queue leakage: `built with (hugo\|next.js\|react\|vue\|svelte\|astro\|tailwind\|vite\|rust\|go\|typescript\|webassembly\|wasm)`, `written (from\|in) (neovim\|vim\|vscode\|cursor\|...)`, `(100%) client-side webassembly/wasm/processing`, `all files processed locally in your browser`, `real services, no mocks`, `no backend required`, `powered by (webassembly\|wasm\|modern react\|react hooks\|tailwind)`, `your upload is in the queue`. | Scoped strictly to extracted UI copy segments |
| 3 | `fake-telemetry-pulse` | Markup | `error` | **Dot:** `animate-(ping\|pulse)` + `rounded-full` + `w/h/size-(1..3)` whose `[-3, +4]` line window contains a static status word (`active`, `online`, `live`, `synced`, `verified`, `ready`, `operational`, `all systems`, `optimal`, `connected`, `available`) and NO in-flight word (`syncing`, `loading`, `connecting`, `recording`, `streaming`, `uploading`, `saving`, `processing`, `running`, `in-progress`). **Copy:** `system status: optimal`, `all systems operational`, `ai engine active`, `system ready`. | Automatically suppressed on filenames matching `(status\|health\|uptime\|monitor)` |
| 4 | `aurora-purple-slop` | Markup & CSS | `error` (orb) / `warn` (gradient) | **Orb (`error`):** `(blur-3xl\|blur-[NNpx])` + `rounded-full` + `(bg\|from\|via\|to)-(purple\|violet\|indigo\|fuchsia\|cyan)-` + `(pointer-events-none\|absolute\|fixed\|opacity-\|-z-)`. **Gradient (`warn`):** `from-(indigo\|violet\|purple)-500 ... to-(purple\|violet\|fuchsia\|indigo)-` or `linear-gradient(... 135deg ... indigo/violet/purple hex stops)`. | Distinguishes deliberate brand accents from unmotivated ambient orbs |
| 5 | `fat-accent-stripe` | Markup & CSS | `error` | **Markup:** `border-l-(4\|8\|[3-9]px)` paired with `rounded-(md\|lg\|xl\|2xl\|3xl\|[)` on the same line. **CSS:** `border-left: [3-9]px+ solid` within `±6` lines of `border-radius:`. | Allows `1px` dividers and unrounded structural borders |
| 6 | `emoji-ui-chrome` | Markup chrome | `error` | Detects any of 31 enumerated decorative LLM emojis (`🚀✨💡🔥⚡🎯🛡️🔒📊🎉✅🌟💎🤖🧩📈🧠⚙️🔔📌🏆💪🙌👏👀👉➡️🔮🎨🟢🌈`) inside `<h1-6>`, `<button>`, `<a>`, `<label>`, `<th>`, `<nav>`, or UI copy props (`title`, `label`, `cta`, `buttonText`, etc.). | Ignores prose/data outside UI chrome controls and headings |
| 7 | `marketing-slop-copy` | Markup text | `error` | Detects hype buzzwords (`supercharge`, `unleash`, `game-changing`, `cutting-edge`, `next-generation`, `revolutionize`, `synergize`), `(elevate\|empower\|streamline\|unlock) (your\|the\|every\|team's) <word>`, `"It's not just a X — it's Y"`, and `experience the power of` / `ready to (unleash\|supercharge\|elevate\|transform)`. | Enforces literal, concrete engineering copy |
| 8 | `tasteful-ai-trap` | File-level (Markup & CSS) | `warn` | Composite trigger requiring **$\ge 2$ of 4 signals** in a file, *including* at least one of `oatmeal-bg` (six warm off-white / cream background hex values) or `editorial-serif` (`Fraunces`, `Playfair Display`, `Cormorant`, `Instrument Serif`), combined with `jetbrains-mono` (`JetBrains Mono`) or `terracotta-sage` (`#c85a32`, `#d97757`, `#c4622d`, `#b85d3b`, `#c65d3b`, `#87a878`, `#7c9a7e`). | **Zero false positive on `totalkinematics.tech`:** `global.css` uses `Instrument Serif` paired with dark `#0b0b0c`, `IBM Plex Mono`, and `#ff5b2e` (only 1 of 4 signals) |

### 6.3 Application to `totalkinematics.tech`: Deterministic vs. Human-Eye Complementarity

Running `node bin/lint-ui-smells.mjs src/` on hardened `site-full-r4` (`65bfe3f`) yields:
> **`PASS: 14 UI file(s) scanned, 0 LLM UI smells found.`**

Crucially, the two-stage workflow proved why deterministic static rules and human-eye semantic audits (`SKILL.md` Step 2) are complementary rather than redundant:
- **Deterministic Linter Strength:** Provided an automated zero-cost regression gate across all 14 `.astro` and `.css` files with zero false positives (notably proving the composite threshold on Smell 8 correctly distinguishes `totalkinematics.tech`'s dark `#0b0b0c` + `Instrument Serif` + `IBM Plex Mono` + `#ff5b2e` engineering aesthetic from the oatmeal-and-terracotta "tasteful AI" cliché).
- **Human-Eye Semantic Catch (resolved in `ce3a042`):** Caught unmotivated visual/copy tells that static regex intentionally avoids to prevent false positives — specifically, `<span class="lights"><i></i><i></i><i></i></span>` (three faux macOS window traffic-light dots in `Intelligence.astro`'s console chrome, deleted) and subtle performative/vague phrasing in `Layout.astro` and `Research.astro` (tightened to concrete engineering copy).

---

## 7. Multi-Round Adversarial Audit & Pre-Export Hardening Synthesis

`totalkinematics.tech` underwent six distinct verification phases documented across 25 audit/council/fix reports in `reports/`:

| Phase | Target Revision | Reviewers / Scope | Key Defects Surfaced & Resolved |
|---|---|---|---|
| **Round 0 Audit + Fix** | `main` (`44df4e4`) -> `c1ad63d` | `audit-site-full.md` -> `fix-site-full.md` (10 commits) | 0 critical, 7 major, 4 minor, 1 improvement + `CROSS-06`, `CROSS-14`: WebGL2 `0xFFFF` `wide` index bug (`len(vertices) > 65535`), 40-char SHA enforcement, lowercase `tk1` brand SVG pinning, KineBench `scoredCheck` build-time derivation, `checks.mjs` 10 -> 14, `test_tkmodel.py` 3 -> 12. |
| **Council R1 + Fix R2** | `c1ad63d` -> `d8993cd` | Blind 3-model council (`carbon` 8/10, `neon` 9/10, `opus` 8/10) -> `fix-r2-site-full.md` (8 commits) | **`CARBON-1`:** Reverse-scroll `#hand1 -> #intelligence` froze `tk1` wireframe at `0 / 105,440` vertices (fixed by decoupling `plot` from `walkDt`); **`NEON-1`:** `Stage.dispose()` retry leak; **`NEON-2`:** ARIA focus order; **`OPUS-1`:** WCAG 2.2.2 KineBench auto-rotate; **`OPUS-2`:** `900 px` breakpoint off-by-one (`checks.mjs` -> 17/17). |
| **Council R2 + Fix R3** | `d8993cd` -> `2169275` | Blind 3-model council (`carbon` 10/10, `neon` 10/10, `opus` 9/10) -> `fix-r3-site-full.md` (4 commits) | **`OPUS-1`:** Live `prefers-reduced-motion` dual-source-of-truth desync; **`OPUS-2`:** `Shift+Tab` `focusout` pause leak; **`OPUS-3`:** `kinebench.mjs` accepting failed oracle episodes; **`OPUS-4`:** load-sensitive `kinebench-a11y` reveal race (`checks.mjs` -> 18/18, verified 5/5 under 6× CPU throttle). |
| **Council R3 + Fix R4** | `2169275` -> `f5e4138` | Full-repo blind council (`carbon` 8/10, `neon` 9/10, `opus` 9/10) -> `fix-r4-site-full.md` (9 commits) | **`CARBON-1`/`NEON-3`:** Global 404 console swallowing; **`NEON-1`:** invisible `.loader` intercepting drag; **`OPUS-1`:** clipped `#intelligence` task prompt; **`CARBON-3`/`OPUS-2`:** `.no-js` hiding 5/6 KineBench cards & orphan `tabpanel`s; **`CARBON-4`/`OPUS-3`:** `1.62:1` tick & `1.72:1` clipped Hero scroll-cue contrast; **`CARBON-6`:** `checks.mjs` added to CI (`checks.mjs` -> 21/21, `pytest` -> 23+1). |
| **Deep Waves W2/W3/W4** | `f5e4138` | 7 specialized audits (`copy`, `exporters`, `sec`, `astro-a11y`, `ci-wrangler`, `data-kinebench`, `perf-seo-headers`) | Surfaced `<script>` after `</html>`, `<ol role="region">`, `<section class="close">` outside `<main>`, WCAG 2.2.2 missing global `Pause motion` button, `Hubot Sans` `93 KB` 2-axis font bloat (31 `.woff2` files), regex CSP parser bypasses + CRLF hashing, missing `COOP` & motion-sensor `Permissions-Policy`, macOS gzip `OS=0x13` drift, and fake `.lights` dots. |
| **Blind Pre-Export Red-Team + Hardening** | `f5e4138` -> `65bfe3f` | `deep-site-preexport-{carbon,neon,opus}.md` (cross-checked against all 4 upstream robot worktrees) -> `fix-r4-site-preexport-hardening.md` (4 commits: `e4da95b`, `0062055`, `ce3a042`, `65bfe3f`) | Caught 5 cross-repo re-export blockers before running expensive CAD/MuJoCo exports: (1) 7th KineBench task `walk-and-pick` crashing `kinebench.ts`/`checks.mjs`; (2) upstream `Episode` overriding `mcp.LOG` to `/dev/null` crashing `export_scene.py`; (3) `STANDOFF=0.18 -> 0.22 m` for `ARRIVED=0.03 m`; (4) shortened `glove1` `link2`/`thumb_link2` creating `9.0–9.4 mm` floating balls (fixed with `Ø5.0 × 12.5 mm` ball-link stem barrels); (5) `export_dog1.py` missing `check_loop_seam`. Achieved final verified gates: `npm test` `22/22`, `astro check` `0`, `pytest` `27+1`, `lint-ui-smells` `0/14`, Playwright `23/23`. |

### 7.1 Explicit Accounting of Open Pre-Export Handoff Items (Scientific Honesty)

Per the pre-export red-team findings (`deep-site-preexport-opus.md` C1 and `fix-r4-site-preexport-hardening.md` §Notes), the following items remain deliberately queued for the single unified post-integration re-export commit once upstream robot branches merge:

1. **Dirty-Tree Git Guard:** `read_commit_sha()` in `scripts/tkmodel.py` and `resolveCommit()` in `scripts/kinebench.mjs` currently enforce a 40-char hex SHA from `SNAPSHOT_SHA` or `git rev-parse HEAD` but do not yet reject dirty working trees (`git status --porcelain`), leaving dirty-checkout prevention procedural (via `git archive HEAD` + `SNAPSHOT_SHA` per `README.md`) unless tightened prior to re-export.
2. **Unified 4-Repo Binary & Trace Re-Export:** Re-export `public/tk1/` (upgrading stale 7-char `167fc7e` to a 40-char SHA and `OS=0x03` gzip), `public/hand1/`, `public/glove1/` (with `Ø5.0 × 12.5 mm` ball-link stem barrels), `public/dog1/` (re-verifying trot speed and `SINK_MAX` at updated `8.88/8.94 kg` CAD mass), `public/scene/` (`STANDOFF=0.22 m`, `log_path=CALL_LOG`), and 7-task `src/data/kinebench.json` (adding `walk-and-pick` and `source` provenance).
3. **Final `site.ts` Sync, Committed-Asset Provenance Test & `og.png`:** Update `src/data/site.ts` (`hand1` `$529 -> $541`; `dog1` `7.5 kg -> 8.9 kg`) in the same commit as the binary re-export, add an automated committed-asset provenance test verifying every `public/{tk1,hand1,glove1,dog1}/model.json`, `public/scene/scene.json`, and `src/data/kinebench.json` carries a valid 40-char commit SHA with `model.json`/`motion.json`/`scene.json` parity, and regenerate `public/og.png` via `scripts/og.mjs`.

---

## 8. Paper 16 Claim-to-Evidence Ledger & Candidate Figures/Tables

| Paper 16 Claim | Exact Verbatim Evidence Anchor |
|---|---|
| Quantized stride-3 delta binary format packs 4 full CAD robots (657,611 tris, 95,828 segments) + 42.45 s MCP depth scene to `3.83 MB` total while preserving `< 4 µm` accuracy on `0.5 m` parts | `scripts/tkmodel.py` (`GRID=65535`, `steps`/`sums`); committed `public/{tk1,hand1,glove1,dog1,scene}/*` (`10,946,876 -> 3,455,853 B` geometry/scene, `444,888 -> 258,204 B` motion) |
| WebGL2 `0xFFFF` primitive-restart bug (`PRIMITIVE_RESTART_FIXED_INDEX`) is caught systematically at export time | `scripts/tkmodel.py:258` (`wide = len(vertices) > GRID`); `scripts/test_tkmodel.py:50-73`; exercised in production by `public/hand1/` (1 `wide: true` mesh, `78,046` verts) |
| Gzip magic-byte collision (`0x1f 0x8b`) and cross-OS gzip OS-byte drift (`0x13` vs. `0x03`) are eliminated mathematically | `scripts/tkmodel.py:112-133` (`Blob.add` 4-byte zero prefix, `Blob.write_gzip` RFC 1952 byte 9 `0x03`); `scripts/test_tkmodel.py:35-48, 215-225` |
| Build-time HTML5 state-machine CSP hashing guarantees zero inline-script hash drift under strict Cloudflare Workers Static Assets headers | `scripts/csp.mjs` (231 L, HTML5 §13.2.3.5 LF normalization, entity-decoded `javascript:`/`srcdoc`/`on*` rejection, `< 2000` char Cloudflare limit); `public/_headers`; `scripts/csp.test.mjs` (13/13); `scripts/checks.mjs` Checks 1, 2, 4 |
| Zero-drift benchmark card generation detects upstream episode divergence, overflow (`1e999`), and instruction-detail mismatch across 7 KineBench tasks | `src/data/kinebench.ts` (155 L); `scripts/kinebench.mjs` (200 L); `scripts/kinebench.test.mjs` (9/9) |
| Multi-round adversarial blind-council + pre-export red-team auditing caught silent runtime, contrast, accessibility, and cross-repo exporter regressions before hardware/re-export execution | `reports/council-r{1,2,3}-site-site-full-*.md`, `reports/deep-site-preexport-*.md`, `reports/fix-r4-site-preexport-hardening.md` (`checks.mjs` 10 -> 23, `pytest` 3 -> 27+1, `npm test` 7 -> 22, fonts 31 -> 6 `.woff2` / `-44.8 KB`) |
| Deterministic 8-smell LLM UI linter + line-scoped PostToolUse hook enforces motivated UI craft with zero false positives and complements semantic human-eye review | `bin/lint-ui-smells.mjs` (559 L), `hooks/ui-smell-guard.py` (256 L), `policy.json`, `skills/ui-smell-audit/SKILL.md`; `site-full-r4` scan: `0 smells / 14 UI files` + human-eye removal of fake macOS `.lights` dots (`ce3a042`) |
| Full hardware honesty preserved throughout portal and pipeline | `src/data/site.ts`, `src/components/{Mission,Intelligence,Design}.astro`: explicit CAD/BOM/firmware/simulation labels; zero physical robots ordered, printed, or assembled |

### Recommended Figures & Tables for Paper 16 Drafting
1. **Figure 1 (Architecture Diagram):** End-to-end 4-repository zero-drift pipeline (`tk1`, `hand1`, `glove1`, `dog1` -> `scripts/export_*.py` + `tkmodel.py` + `kinebench.mjs` -> `public/*` + `src/data/*` -> Astro SSG + `csp.mjs` -> Cloudflare Workers Static Assets + `wrangler dev` + 23-check Playwright CI).
2. **Table 1 (Binary Format & Compression Inventory):** Section 2.3 committed asset sizes, raw-to-gzip compression ratios (`19.3%–26.5%` geometry), mesh sharing counts, `wide` index usage, and frame rates across all 4 robots + MCP scene.
3. **Table 2 (23-Check Playwright Verification Matrix):** Section 4.3 compact matrix grouped by Security/Headers (Checks 1–4), WebGL/Network Resilience (Checks 5–10, 15–16), Reduced Motion & WCAG 2.2.2 Pause (Checks 12–14, 22), and Accessibility/Contrast/Progressive Enhancement (Checks 11, 17–21, 23).
4. **Table 3 (8-Smell Deterministic Linter vs. Semantic Audit Taxonomy):** Section 6.2 mapping each smell to deterministic rule, severity, false-positive guard, and complementary human-eye check.
5. **Figure 2 / Table 4 (Adversarial Hardening Progression):** Section 1.2 & Section 7 showing growth across R0 -> R1 -> R2 -> R3 -> R4 -> Pre-Export Hardening (`65bfe3f`) alongside concrete cross-repo defects intercepted before re-export.
