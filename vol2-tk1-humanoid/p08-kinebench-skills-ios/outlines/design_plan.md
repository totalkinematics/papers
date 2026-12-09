# p08 Design Plan: Visual System, Figures and Tables

**Paper (working title):** KineBench, Embodied Skills, MCP Control, and the Swift 6 TK1Face iOS Companion. Section 5.1 recommends qualifying "Swift 6".
**Companion to:** `outlines/outline_opus.json`. Every `fig_*` id below matches its `plotting_plan` entry. Table numbers are the outline's reference numbers; LaTeX renumbers by placement, so keep the `\label` keys given here.
**Who builds what:** Lane-A has MuJoCo, Python, the Swift toolchain and TeX, so it runs the scripts, harnesses and compiles. Lane-B writes the TikZ sources and captions. This plan only specifies; nothing here has been rendered or run.

---

## 0. Rules for every figure and table

1. **Hardware honesty.** No physical robot hardware has been ordered, printed or assembled. Three grey badges, used wherever they apply:
   - **"Simulation only - no physical hardware exists"** on every figure that shows the robot or a scene;
   - **"Never built for or run on an iPhone"** on every TK1Face figure;
   - **"No live model results"** on any figure that mentions the model adapters.
   Captions never say "measured" except for simulation or software tests. Hardware endpoints are drawn dashed grey and labelled "planned, not built".
2. **Evidence tiers.** Every number shown carries a tier badge:
   - **T1**: re-executed for this paper; a log and a sidecar exist.
   - **T2**: documented in the repository (`docs/kinebench.md`, `docs/software.md`, and tests that pin the value).
   - **T3**: reported by blind code reviewers and not re-executed.
   Items that exist only in the uncommitted deltas also carry **"R21: uncommitted, unreviewed"** (KineBench branch) or **"R10: uncommitted, unreviewed"** (skills branch). A figure that mixes tiers labels each mark.
3. **Render, don't draw.** The storyboard tiles are MuJoCo renders of the real scene specifications. Data plots come from deterministic scripts that import the repository. Diagrams are TikZ, so they are vector and use the paper's font. **No AI image generation for any p08 figure.** **No mock-up screenshots of TK1Face:** the app has never run, so any picture of its interface would be invented. Where a phone icon is needed, use a plain TikZ outline labelled "TK1Face".
4. **No hand-typed numbers.** Scripts and TikZ macros read constants from source.
   - Python, imported by name:
     - `kinebench/tasks.py` (`TASKS`, `TABLE_TOP`, `REGION`, `SPACING`, `KINDS`, `Pad`, `COLOURS`, `SETTLE`, `STILL`, `STAND_MIN_HEIGHT`, `BALL_RADIUS`, `BALL_MOVED`);
     - `kinebench/episode.py` (`HIDDEN`, `FINISH`, `MAX_ARG_DEPTH`, and the `ticks_per_poll` default of `_BudgetSteppingLink`, read with `inspect.signature`);
     - `mcp_server/server.py` (the `list_tools()` schemas);
     - `skills/phone.py` (`PORT`, `REASONS`, `REPLY_MAX`, `FRAME_MAX_AGE`, `FRAME_SKEW`, `PHOTO_MAX_PIXELS`);
     - `skills/robot.py` on the skills branch (width and height bounds).
   - Inline literals, for example the 40-degree fall tilt in `_walk_score`: an AST pattern match on the pinned source extracts them and fails if the pattern changes.
   - Swift: a regex reader pulls named declarations from the pinned tree and fails if any pattern is missing:
     - `LineServer.maxConnections`;
     - `Lines.requestMax`, and `Lines.jsonMaxDepth` (R21 only);
     - `SensorsState.frameMaxAge`, `frameSkew`, `resetWindow`, `maxBackoff` and `relocalizeLimit`;
     - `Blink.period` and `Blink.shut`;
     - the `LineServer` initializer defaults (`retry`, `idleTimeout`, and the `sendTimeout` rule) and the `tcp.keepalive*` assignments.
5. **Paths and anonymity.**
   - Figures and captions use repository-relative paths only, with no machine paths, names, affiliations or vendor-store details.
   - Reviewer seats are A, B and C. Finding IDs use the form `R<round>-<seat><n>`, for example `R9-A1`.
   - Test names lose reviewer or round prefixes and keep their descriptive tail, for example `ios_json_depth_and_sensors_restart_and_interrupted_harness`. Test files whose names carry reviewer tags get neutral aliases: "KineBench regression file", "phone/iOS regression file", "MCP regression file", "sim/KineBench/iOS audit file", "skills audit file". The alias-to-file map stays in the artifact, not the paper.
   - Model adapters appear by class name or role only. No figure prints agent spec strings or default model identifiers from `docs/kinebench.md` or `kinebench/agents.py`.
6. **Sidecars.** Every generated figure and table gets a `*.meta.json` next to it with:
   - tier and badges;
   - the exact command;
   - repository commit plus working-tree state (`git status --porcelain` digest, and whether the R21 or R10 delta was applied);
   - Python, MuJoCo, NumPy, Pydantic and MCP SDK versions, plus `swiftc --version` and the SDK version for Swift items;
   - the KineBench reach-cache digest (`_reach_digest()`) for anything built from scenes;
   - date;
   - every number quoted in the caption.
   Captions are checked against the sidecar before inclusion.

## 1. Visual system

### 1.1 Palette (Okabe-Ito based, colour-blind safe)

Same base as p07, with roles remapped to software layers.

| Role | Hex | Used for |
|---|---|---|
| Clients and agents | `#0072B2` (blue) | MCP client driven by a model, KineBench `Episode`, agents |
| MCP server and tool schemas | `#56B4E9` (sky) | `mcp_server/server.py`, tool groups, schema chips |
| Skills and safety gates | `#009E73` (green) | `skills/*.py`, gate boxes in F6 |
| Transports | `#E69F00` (orange) | daemon RPC, camera reads, phone TCP, audio subprocesses |
| TK1Face components | `#4D4D4D` outline, light fill | Swift types in F4 and F9 |
| Simulation substitutes | `#CC79A7` (reddish purple), solid | `SimRobot`, `SteppingLink`, `LinkCameras`, `SimPhone` |
| Hardware endpoints | `#BDBDBD`, dashed | everything "planned, not built" |
| **Limits, FAIL and critical findings only** | `#D55E00` (vermillion) | refusal thresholds, FAIL outlines, R9 critical markers |
| References | `#7F7F7F`, dashed | reference lines, chance rate |
| Text and axes | `#222222` | everything |

- **Scene colours are task content.** `COLOURS` (red, green, blue, yellow, purple) and the orange ball are rendered as the scene defines them, never remapped. Every object in a render carries a text label with its colour name, so no figure depends on colour vision.
- **Status is never colour alone.**
  - PASS: filled marker and the word "PASS".
  - FAIL: `////` hatch, vermillion outline and the word "FAIL".
  - NOTE: dotted outline and the word "NOTE".
  - Robustness outcomes in Table 3: "refused" (solid square), "contained" (half-filled square) and "accepted as valid" (hollow circle), always with the word.
- **Isolation chips (F4, Table 4)** use shape plus text:
  - Sendable value type: rounded rectangle;
  - stateless enum: double-bordered rectangle;
  - `@unchecked Sendable` with a guard: rectangle with a padlock glyph and its guard written out ("serial queue" or "lock");
  - `@MainActor @Observable`: rectangle with a thick left bar labelled "MainActor".

### 1.2 Type, sizes, export

- Match the template's body font. Figure text is 7-8 pt at final size. Code identifiers use the template's monospace at 7 pt.
- Widths: full text width for 21:9 and 16:9 figures; column width for 3:2 and 4:3 unless the template is single-column.
- Lines: data 0.8 pt, thresholds 1.0 pt, grid 0.4 pt at 15% grey. No chart junk, no 3-D effects, no gradients.
- Export:
  - plots and diagrams: vector PDF with embedded fonts;
  - storyboard tiles: PNG at 300 dpi at final size, rendered at 2x and downsampled, embedded in a PDF wrapper that holds the vector overlays.
- **Badges** are small rounded rectangles in the top-right corner:
  - `T1 rerun`: filled dark;
  - `T2 repo-documented`: solid outline;
  - `T3 reviewer-reported`: dashed outline;
  - `R21` / `R10: uncommitted, unreviewed`: dash-dot outline;
  - the three grey honesty badges (Section 0.1).

## 2. Figures

| ID | `figure_id` | Section | Width | Priority | Badges |
|---|---|---|---|---|---|
| F1 | `fig_kinebench_task_storyboard_grid` | 3.4 (teaser, page 1) | full | required | Simulation only |
| F2 | `fig_mcp_skill_architecture` | 3.1-3.2 | full | required | Simulation only; provenance chips |
| F3 | `fig_kinebench_episode_lifecycle` | 3.5 | full (21:9) | required | T2 |
| F4 | `fig_tk1face_concurrency_protocol_depth_guard` | 3.7-3.8 | full | required | T2/T3; R21; never on an iPhone |
| F5 | `fig_kinebench_scoring_decision_flow` | 3.5 | column | recommended | T2 |
| F6 | `fig_skill_safety_pipeline` | 3.3 | full | recommended | R10; T3 markers |
| F7 | `fig_review_council_score_trajectory` | 4.7 | full | recommended | T3 |
| F8 | `fig_kinebench_validation_matrix` | 4.2 | full | conditional on T1 | T1 |
| F9 | `fig_arkit_sensor_lifecycle_state_machine` | A.5 or 3.8 | column | optional | T2; R21 |

Labels: `\label{fig:<figure_id without the fig_ prefix>}`, for example `fig:kinebench_task_storyboard_grid`.

### F1. `fig_kinebench_task_storyboard_grid` (Section 3.4, 16:9, required, teaser)

```text
+------------------+------------------+------------------+------------------+
| pick-named       | place-on-pad     | count            | nearest-hand     |
| STAND  240 s/40  | STAND  240 s/40  | STAND  120 s/40  | STAND  240 s/40  |
|   [render]       |   [render]       |   [render]       |   [render]       |
|   +-depth cam-+  |                  |   chance 1/3     |                  |
|   | inset     |  |                  |                  |                  |
| "<instruction>"  | "<instruction>"  | "<instruction>"  | "<instruction>"  |
+------------------+------------------+------------------+------------------+
| sort-two         | walk-to-ball     | walk-and-pick    | LEGEND           |
| STAND  360 s/60  | LEGS   240 s/40  | LEGS   240 s/40  | kinds, pad,      |
|   [render]       |   [wide render]  |   [wide render]  | table, region,   |
| "<instruction>"  | "<instruction>"  | "<instruction>"  | colours by name  |
+------------------+------------------+------------------+------------------+
                                  [Simulation render - no physical hardware exists]
```

- **Order and content:** tiles follow `TASKS` order. Every badge and budget is read from the `Task` record (`robot_seconds`, `max_calls`, `chance`) and from `setup.body.name` ("stand" becomes STAND, "legs" becomes LEGS). The values sketched above are layout placeholders that the script must reproduce from source.
- **Scene construction** (Lane-A script, proposed `figures/scripts/render_kinebench_storyboard.py`):
  1. For each task id, `setup = TASKS[tid].setup(np.random.default_rng(SEED))` and then `sim = SimRobot(body=setup.body, props=setup.props)`. These are the same two calls that `Episode.__post_init__` makes. The daemon is not started, so the robot is in its initial pose, before the first tool call. `SEED = 0` for every tile, set by a `--seed` argument; it is fixed in advance and never chosen by looking at renders.
  2. The model's offscreen buffer is 640 x 480 (a `sim/world.py` comment notes that larger sizes are refused). The `SimRobot` instance belongs to the script, so raise `sim.model.vis.global_.offwidth` and `offheight` to the tile size before creating the script's own `mujoco.Renderer(sim.model, height, width)`. Nothing shared is mutated. Call `mujoco.mj_forward` before `update_scene`.
  3. **Cameras:** free cameras (`mujoco.MjvCamera`), with every parameter stored in the sidecar.
     - STAND tiles share one over-the-shoulder three-quarter view of the table, centred on the middle of `REGION` at `TABLE_TOP`, so the five tabletop tiles are directly comparable.
     - LEGS tiles share one azimuth and elevation, with distance and look-at point auto-framed from the bounding box of the robot plus all props, so that the ball (1.2-1.7 m away, bearing within +-0.35 rad) or the table always fits.
  4. **Depth-camera inset**, on the pick-named tile only: `sim.render("depth", depth=False)`, the 640 x 480 colour image of the `depth` camera. `depth` is `look`'s default camera, and seer segments this view. Frame the inset with a thin border and the label "agent's view (look)".
  5. **Target outlines from segmentation:** render a segmentation pass (`renderer.enable_segmentation_rendering()`) and outline the target from the contour of its geom mask, never with a hand-placed box. Geom ids are resolved from the `Prop` names, and the script fails if a name does not resolve. Targets and pads come from `setup.truth`. The script maps each task's truth keys explicitly and fails on an unknown key set, so no target is ever guessed.
  6. **Overlays** (Matplotlib, vector):
     - task id in monospace;
     - the badges;
     - `setup.instruction` verbatim, in quotes, wrapped;
     - leader-line labels for every item (`Item.label`, for example "red bottle") and pad ("blue pad");
     - "chance 1/3", printed only when `chance > 0`, formatted with `fractions.Fraction`.
- **Legend tile**, vector, generated from imports:
  - the three kinds with shape, size and jaw width (`Kind.width`) and the 0.15 kg item mass from `Item.prop`;
  - the pad side (`2 * Pad.half`) and thickness;
  - `TABLE_TOP`;
  - a top-down schematic of the table with the robot's position, the two sampling strips from `REGION` (x ahead; |y| to either side) and `SPACING`;
  - `BALL_RADIUS`;
  - the five colour swatches, each with its name.
- **Fallback (scene-spec mode):** if renders are unavailable, the same grid is drawn top-down in vector from `setup.props` (centres, sizes, `rgba`), labelled "scene specification, top-down". It keeps the identical layout and overlays and still never draws anything by hand.
- **Look:** plain floor, neutral background, default MuJoCo lighting, no added shadows or photoreal textures.
- **Acceptance:**
  - a rerun on the same machine and MuJoCo version reproduces the PNGs byte for byte;
  - every instruction string equals `setup.instruction`;
  - every target mask is non-empty;
  - every coloured object has a name label;
  - the badge is present;
  - the sidecar records `SEED`, camera parameters, PNG SHA-256s and `_reach_digest()`.
- **Caption draft:** "The seven KineBench tasks, rendered from their scene specifications at seed 0 in the robot's initial pose (simulation; no physical hardware exists). Each tile shows the instruction the agent receives, the body (STAND: fixed base at the work table; LEGS: walking), the budget in robot-seconds and tool calls, and the chance rate where it is not zero. Targets are outlined and every object is labelled by colour name. Inset: the agent's colour view from the depth camera. Scenes, not results."

### F2. `fig_mcp_skill_architecture` (Sections 3.1-3.2, 16:9, required)

TikZ, layered top to bottom:

```text
CLIENTS     [model -> MCP client]--stdio over SSH--+    +--in-process, SERVING lock--[KineBench Episode]
                                                   v    v
MCP SERVER  mcp_server/server.py   14 tools
              perception: get_status look locate | motion: stand point_head walk_to turn pick place release
              interaction: say listen show_face  | safety: stop
            chips: strict schemas (Finite, Stride[, Heading]) | guarded "Failed: <reason>" | _motion lock (stop never takes it)
                   | non-fatal strict-JSON call log | schema-refusal logging
            KineBench view: say, listen struck through; finish(answer) added -> 13 tools
SKILLS      robot.py   kinematics.py   vision.py   phone.py   speech.py
TRANSPORTS  daemon RPC localhost:8765 | camera reads | phone JSON lines TCP 8766 (_tk1face._tcp) | audio subprocesses
LOW LEVEL   daemon: 250 Hz control, 50 Hz policy; SafeRobot is the only actuator writer
SIM TWIN    [SteppingLink] [LinkCameras: depth, head, eye_left, eye_right, phone_rear] [SimPhone] [SimRobot / MuJoCo]   solid
HARDWARE    [actuators] [depth camera] [eye and wrist cameras] [phone running TK1Face] [mic, speaker]   dashed grey, "planned, not built"
PROVENANCE  [benchmark evidence: KineBench branch (R20)] ==unmerged== [skill-safety evidence: skills branch (R9 + R10 delta)]
```

- **Generated, not typed:**
  - tool names and groups come from `list_tools()` on both branches; the exporter asserts 14 tools with identical names on both;
  - the KineBench view comes from `Episode.tools()` names (13);
  - simulated camera names come from `LinkCameras.NAMES`; a footnote notes that the simulated robot has no wrist cameras, although `look` on the robot offers them;
  - rates and ports come from macros.
- **Branch-difference callout** on `pick` and `walk_to`, values from the two schema exports:
  - KineBench branch: width 0.01-0.07 m, no height, any finite heading;
  - skills branch: width 0.01-0.05 m, height 0.01-0.50 m or omitted (fails closed to 0.50 m), heading +-90 degrees.
  Mark the changed fields with "delta" and bold type, not colour alone.
- **Edge styles** (legend required):
  - solid: exists and is exercised in simulation;
  - dashed grey: planned hardware path;
  - double line: in-process call;
  - every arrow is labelled with its transport.
- **Acceptance:** the schema assertions pass on both branches; every hardware box is dashed and labelled; the provenance chips and "unmerged" marker are present; the Simulation-only badge is present.
- **Caption draft:** "One tool surface for the robot and the benchmark. A model reaches the MCP server's 14 strictly typed tools over stdio; KineBench serves the same server in-process, hiding the two audio tools and adding finish (13 tools). Solid boxes are the simulation substitutes used for every result in this paper; dashed boxes are hardware that is planned and not built. Benchmark and skill-safety evidence come from two unmerged branches."

### F3. `fig_kinebench_episode_lifecycle` (Section 3.5, 21:9, required)

TikZ sequence diagram:

```text
Agent      Episode         MCP server     Skills        Budget link+daemon   MuJoCo      Scorer
  |  (1) setup(rng(seed)) -> props, truth; SimRobot ------------------------------> |
  |<-(2) tools(): list_tools() - {say, listen} + finish = 13 schemas
  |==(3) loop ===========================================================================|
  | model call (timed) -> think(s): daemon.step(1) per control tick, behaviour held (billed)
  | tool call -> _serve: SERVING lock, call log swapped, attach(robot) ... attach(CLOSED)
  |              -> skill -> status poll = ticks_per_poll ticks, clamped to budget -> step
  |              exhaustion cancels only an active motion skill
  |==(4) stop: first of error | finish | time | calls | end_turn ========================|
  |  (5) settle(SETTLE) once; episode time frozen at the stop ---------------------> |
  |  (6) score: contacts, poses, velocities (ground truth); diverged -> error, score 0 -> |
  |  (7) strict-JSON record; errored episodes leave the success denominator
ROBOT TIME (schematic, not to scale):  [motion][think ////][motion][think ////] | stop | [settle, greyed]
```

- **Constants as macros** from `kinebench/episode.py` and `kinebench/tasks.py`:
  - `HIDDEN`;
  - the tool count computed as `len(list_tools()) - len(HIDDEN) + 1`;
  - the `ticks_per_poll` default (25) and the control rate, which give 0.1 s per poll;
  - `SETTLE`.
- The stop-reason order is transcribed from `Episode.stop()` with a T2 badge; the sidecar records the source line range.
- The robot-time strip is explicitly labelled "schematic, not to scale; no episode data".
- **Caption draft:** "A KineBench episode. The agent sees the robot's own tool schemas minus audio, plus finish. Deliberation is billed as robot time while the robot holds its behaviour. Skills advance the simulation per status poll within the budget. After the stop, one settle window runs with episode time frozen, and scoring reads MuJoCo ground truth, not the robot's belief."

### F4. `fig_tk1face_concurrency_protocol_depth_guard` (Sections 3.7-3.8, 16:9, required)

Three panels, (a) | (b) | (c), TikZ. The base is R20 (`a48b3d02`). R21 additions are drawn with dash-dot outlines and carry the R21 badge.

```text
(a) WHO OWNS WHAT                         (b) WHAT CROSSES THE WIRE                 (c) DEPTH GUARD
NWListener (_tk1face._tcp)                robot: skills/phone.py   TK1Face :8766      R20 baseline      R21 delta
   |                                       {"op":"<op>","id":<int>,...}\n  --->      64 KiB framing    64 KiB framing
[LineServer] serial queue "line-server"     <= requestMax                             |                 byte screen:
  owns clients; <= maxConnections            <---  {"id":<same>,"ok":true,...}\n       |                 NUL 0xFE 0xFF
  keepalive idle/interval/count               or  {"id":..,"ok":false,              |                 depth counter
  idle eviction (stalest non-sending)              "reason":"<one of 7>"}           |                 string-aware
  send deadline; half-close drain          ops: face photo depth pose status          |                 > jsonMaxDepth
   |                                       + "unknown op <op>"                        |                 -> refuse
[per-connection serial queue,             robot-side checks:                         JSONSerialization JSONSerialization
 .userInitiated] one line at a time,       id is the same plain int                   as? [String:Any]  as? [String:Any]
 waits for .contentProcessed               reply <= REPLY_MAX, total deadline         |                 |
   |                                       reason in REASONS, else fixed text         "not a JSON       RobotResponder:
[RobotLink.answer]  / [RobotResponder]R21  strict base64; JPEG header size check     object"           "not a JSON object"
   |--hop--> @MainActor Face (face, battery)  frame age in [-FRAME_SKEW, FRAME_MAX_AGE]  deep nesting ->
ARKit delegate -> [Sensors] photo lock      pose pinned to the session world          recursion on the
[SensorsState] Sendable  [SensorsController]R21 (lock)                                512 KiB stack (T2/T3)
chips: Sendable: Lines, SensorsState | stateless: Wire, Pinhole | @unchecked+guard: LineServer, Sensors, RobotLink | MainActor: Face
```

- **Panel (a), ownership.** Isolation annotations exactly as in the source:
  - `LineServer: @unchecked Sendable`, with serial queues `line-server` and `line-server.connection` (`.userInitiated`);
  - `Lines: Sendable`;
  - `enum Wire`, `enum Pinhole`;
  - `RobotLink: @unchecked Sendable` with `@MainActor` members;
  - `Sensors: NSObject, ARSessionDelegate, @unchecked Sendable` behind `photoLock`;
  - `SensorsState: Sendable`;
  - `@MainActor @Observable final class Face`;
  - R21 only: `RobotResponder: Sendable` and `SensorsController<Frame>: @unchecked Sendable` (an `NSLock`).
  Timing labels come from Swift macros: keepalive 10/5/3 s, retry 2 s, idle 60 s, send deadline `min(idleTimeout, 10)` s, 4 connections.
- **Panel (b), protocol.** Generated:
  - the op list, from the `case` labels in `RobotLink.swift` (R20) or `RobotProtocol.swift` (R21, where the dispatch moved);
  - the seven reasons, from `skills/phone.py` `REASONS`, listed verbatim in a box with "+ unknown op <op>";
  - `PORT`, `REPLY_MAX`, `FRAME_SKEW`, `FRAME_MAX_AGE`, `PHOTO_MAX_PIXELS`.
  The JSON shapes show only the verified keys `op`, `id`, `ok` and `reason`; other reply fields are written as "...", with a pointer to Appendix A.4.
- **Panel (c), depth guard.** Two ladders side by side.
  - R20 runs: framing, `JSONSerialization`, the dictionary cast, then the refusal.
  - R21 inserts the byte screen and the string-aware depth counter (`Lines.withinJSONDepth`, `maxDepth` = `jsonMaxDepth` = 8) before `JSONSerialization`; `RobotResponder` sends the refusal.
  - A small inset: "about 3.6 KiB of input at depth 600 versus the 64 KiB line limit; overflow near depth 470 on the 512 KiB secondary-thread stack". It carries T2 (code comment and test) and T3 (reviewers) badges.
  - Under the R21 ladder, the harness cases as icons with words. Refused: 600-deep object, 600-deep array, depth-9 object, 600-deep UTF-16LE object. Accepted: depth-8 object, caption with 600 braces and escaped quotes. Each is badged T2 (or T1 after a rerun) plus R21.
- **Acceptance:** every annotation string matches `grep` output on the pinned trees; every R21 element is dash-dot and badged; the "Never built for or run on an iPhone" badge is present.
- **Caption draft:** "TK1Face, the phone companion (never built for or run on an iPhone). (a) Ownership under complete strict-concurrency checking (Swift 5 language mode): one serial queue owns all connection state, each connection answers one line at a time, and the main actor is reached only by short hops. (b) Newline-delimited JSON on TCP 8766. Seven refusal reasons are allowlisted on the robot side, and replies are never trusted for freshness or world identity. (c) The R21 depth guard (uncommitted, unreviewed) refuses deep or wide-encoded nesting before the recursive parser runs."

### F5. `fig_kinebench_scoring_decision_flow` (Section 3.5, 3:2, recommended)

TikZ flowchart. The entry is "settle `SETTLE` s" followed by the finite-state guard, which sends non-finite or diverged scenes to 0. Three columns follow:

- grasp (pick-named, nearest-hand, the pick stage of walk-and-pick);
- placement (place-on-pad, sort-two);
- answer and walking (count, walk-to-ball).

Every diamond that reads MuJoCo ground truth carries a "[GT]" tag (contacts, poses, velocities). count's diamond carries "[answer text]". Leaves are score chips: "1.0", "0.5", "0", "fraction placed", "closeness".

- **Thresholds** come from source, by named constant or AST-extracted literal: lift height, upright tolerance, on-pad tolerances, `STILL`, `BALL_MOVED`, `STAND_MIN_HEIGHT`, the fall tilt and the walk gap. The sidecar lists each with its source line.
- R21 variant of count (uncommitted, unreviewed): a dash-dot side note that integer-valued decimals such as "2.0" are accepted, while "2.5", negatives and hedged answers are refused.
- **Caption draft:** "Scoring after a single settle window. Every check marked GT reads the simulator's contacts and poses, not the robot's belief; 0.5 marks near misses such as an object lifted but still touched, or placed but still held."

### F6. `fig_skill_safety_pipeline` (Section 3.3, 16:9, recommended)

Two swimlanes, both badged **"skills branch: R9 commit plus uncommitted, unreviewed R10 delta"**:

```text
(a) MANIPULATION
pick:  [argument gates] -> [grasp_plan: torque | uprightness cone | link-envelope grids | torso sag | route]
       -> [execution: arrival | gripper cascade | lift, live drop, weigh] -> success
          ^R9-A1 (parked arm ignored)     ^R9-A2 (height omitted)
          R10: refuse a parked side       R10: fail closed to MAX_HEIGHT
place: [place_plan: retraction pre-check] -> [arrival before jaws open] -> [abort-safe let-go] -> [retract | park + rpc_set_parked]
every gate --refuse--> [honest failure report, never a silent success]
(b) WALKING
[carry fold] -> [levelled overhead look + ray carving] -> [per-tick floor watch] -> [odometry jump/drift/stall stops] -> [stand]
```

- Gate labels and numbers come from the skills branch's `skills/robot.py` and `skills/kinematics.py`, with constant names in the sidecar.
- **Markers:**
  - R9 critical markers: vermillion hatch, labelled "R9 critical (T3)";
  - R10 change chips: dash-dot, labelled "R10: uncommitted, unreviewed";
  - refusal exits: grey, merging into one bottom bar.
- **Caption draft:** "Fail-closed skills on the skills branch. Each gate refuses with a reason instead of guessing. Markers show where blind review at R9 found two critical silent failures, and the uncommitted, unreviewed R10 change proposed for each. The KineBench results in this paper run on the other branch, which lacks these mechanisms."

### F7. `fig_review_council_score_trajectory` (Section 4.7, 16:9, recommended, T3)

Lane-A script, proposed `figures/scripts/plot_council_scores.py`.

- **Input:** the council score table, tab-separated, with columns `round, repo, slice, sha, seat_model, score, verdict, critical, major, minor, improvement, note`. Parse it with `csv` (tab delimiter). Skip rows with the wrong field count or a non-integer round; some free-text notes in other repositories span lines. Record the skipped-row count and the table's SHA-256 in the sidecar.
- **Filter:** `repo == "tk1"` and `slice` in {`sim-kinebench-ios`, `control-skills`}. Drop `note` immediately; it is never read into the figure.
- **Seat letters:** assign A, B and C in lexicographic order of the raw seat identifiers. Assert the anchors that tie letters to the paper's finding IDs:
  - `control-skills` round 9: seat A scores 4 with 2 critical findings;
  - `sim-kinebench-ios` round 7: seat C gives PASS_10;
  - `sim-kinebench-ios` round 8: seat B gives PASS_10.
  Assert exactly 3 rows per round: rounds 1-20 for the first lane, 1-9 for the second. Raw identifiers never reach any output, the sidecar included.
- **Layout:**
  - two stacked panels with the same 0-10 y-axis and independent x-axes (round number);
  - seat A: circles, solid line; seat B: squares, dashed; seat C: triangles, dotted;
  - a star plus the text "PASS_10" on each perfect verdict;
  - under each panel, a strip of per-round sums across seats: critical findings (vermillion hatch) and major findings (grey), labelled "findings reported, not deduplicated across seats";
  - a hollow end marker labelled "R21 pending" (first lane) or "R10 not reviewed" (second lane);
  - the last reviewed commit's short SHA under each panel's final tick.
- **Caption draft:** "Reviewer scores (0-10) per blind review round for the KineBench/phone/iOS lane (top) and the skills/MCP lane (bottom). These are reviewer judgments of code quality (T3), not measurements of robot capability. Stars mark PASS_10 verdicts; strips count reported critical and major findings. The latest fixes in both lanes are uncommitted and unreviewed."

### F8. `fig_kinebench_validation_matrix` (Section 4.2, 16:9, conditional on T1)

Lane-A script, proposed `figures/scripts/kinebench_validate_dump.py`, run at `a48b3d02` with no working-tree delta.

- For each task in `TASKS` and seed in 0-2, call `run_one(agents.OracleAgent(), task_id, seed, log_path=...)` and `run_one(agents.NullAgent(), ...)`. Store every record as JSONL.
- A cell is ok by the same rule as `validate`: neither record errored (use `_is_errored` from `kinebench/__main__.py`), the oracle succeeded and the null agent did not.
- In the same environment, also run `python -m kinebench validate --seeds 3` and store its log. The sidecar asserts that the dump's ok/BAD column equals that log line for line.
- **Optional extra row:** `run_one(agents.SeeingAgent(), "pick-named", seed)` for seeds 0-5, set beneath a rule and labelled "perception-only baseline (not a validity control)".
- **Layout:**
  - 7 task rows by 3 seed columns, each cell split into oracle and null halves;
  - each half shows the score, a PASS (filled) or FAIL (hatched) marker with the word, and, in small type, robot-seconds and tool calls taken from the record's own fields (names as defined in `Episode.record`);
  - a right margin column with "ok" or "BAD".
- **If no T1 dump exists**, drop the figure. The text then states the T3 result: all 21 validate cells ok, reported independently by three reviewers at the R20 commit.
- **Caption draft:** "Task validity at commit a48b3d02 (T1). For every task and seed, the privileged oracle succeeds and the do-nothing agent fails, both acting only through the benchmark's tools. Validity shows that tasks are solvable and not trivial, not that they are hard for models."

### F9. `fig_arkit_sensor_lifecycle_state_machine` (Appendix A.5 or Section 3.8, 4:3, optional)

TikZ state machine generated from `ios/TK1Face/SensorsState.swift`. Lines 1-187 of that file are identical in R20 and R21; R21 appends `SensorsController<Frame>`.

- **Tracking states**, verbatim from `enum Tracking`: `notAvailable`, `initializing`, `limitedOther`, `relocalizing`, `normal`. Depth gating follows `allowsDepth`.
- **Events**, verbatim from the mutating functions: `setForeground`, `sessionWasInterrupted`, `sessionInterruptionEnded`, `beginRun`, `finishRun`, `didFail`, `didUpdate`.
- **Outputs:**
  - `LifecycleAction`: `none`, `cancelRetry`, `restart`;
  - `FailureAction`: `deferUntilActive`, `retryAfter(t)`;
  - `didUpdate`: `(accepted, shouldRestart)`.
- **Numbers from macros:** `resetWindow`, `relocalizeLimit`, `frameMaxAge`, `frameSkew`. The retry schedule is computed from the transcribed rule `min(maxBackoff, 2^(n-1))`, giving 1, 2, 4, 8, 10 s, with a T2 badge.
- An R21 dash-dot frame shows `SensorsController` executing these decisions under a lock. Its doc comment says it is kept free of ARKit types so macOS tests run the production restart wiring.
- Badge: "Pure logic executed on macOS; app never run on an iPhone".

## 3. Tables

### Table 1: KineBench tasks (Section 3.4) - `tab:kinebench_tasks`

Columns: task | body | budget (robot-s / calls) | chance | scene sampling | success criterion | partial credit | oracle (short).

All seven rows are generated from `TASKS`, the setup functions and the scorers. Below the table, a chance row footnote reads "count: 1/3 (answers 1, 2, 3 equally likely)".

### Table 2: MCP tools and bounds by branch (Section 3.2; full in A.2) - `tab:mcp_tools_by_branch`

Columns: tool | group | parameters, KineBench branch (type, bounds, default) | parameters, skills branch | exposed by KineBench.

- Generated by `figures/scripts/export_tool_schemas.py`, which dumps the `list_tools()` JSON schemas from each branch into `raw_materials/tool_schemas_kinebench.json` and `raw_materials/tool_schemas_skills.json` and diffs them.
- Differing cells are bold with a "delta" mark.
- `say` and `listen` show "hidden" in the last column; a final row adds `finish(answer)` as "KineBench only".
- No bound is quoted unless it appears in the exported schema.

### Table 3: Adversarial-input defenses (Sections 3.7, 4.5) - `tab:adversarial_defenses`

Columns: attack class | example input | guard | file | finding ID | test (descriptive tail) | outcome | tier | delta.

Row groups, in this order:

| Group | Rows |
|---|---|
| JSONL | non-finite numbers (NaN, infinities, 1e309); duplicate keys; U+2028, U+2029 and U+0085 inside strings; non-ASCII blank lines; deep nesting (`MAX_ARG_DEPTH`, plus 8 at the record root); lone surrogates; corrupt records; Markdown injection in report cells |
| Reach cache | corrupt values or keys; signed zero; permissions and atomic replace |
| Array-likes (phone path) | real-number and buffer-format allowlists; 64-dimension cap; masked arrays (R21); check-then-use on object arrays (R21); shared-DAG blow-up (R21); lying `__len__` (R21); hostile exceptions and the total `ValueError` boundary (R21); element cap reusing `PHOTO_MAX_PIXELS` (R21) |
| Phone wire | boolean or float reply ids; injected refusal text; invalid base64; oversized JPEG headers; oversized replies |
| iOS | deep nesting (R21 depth guard); UTF-16/32 encodings that bypass the scan (R21 byte screen); braces inside strings (string-aware); non-finite numbers in the app's own reply |

- The outcome column (refused / contained / accepted as valid) is filled from each test's assertions, never inferred.
- Finding IDs are neutral, taken from the review reports.
- No aggregate pass rate.

### Table 4: TK1Face ownership and transport invariants (Section 3.8; full in A.5) - `tab:tk1face_ownership`

Columns: type (file) | isolation annotation | state owned | guard | invariants | verification | R20 to R21 change.

Rows:

| Type | Isolation and guard | Invariants and notes |
|---|---|---|
| `LineServer` | `@unchecked Sendable`; serial queues | connection cap; keepalive; idle eviction; send deadline; one reply in flight; half-close drain; liveness refreshed only by complete lines |
| `Lines` | `Sendable` | `requestMax`; R21: `jsonMaxDepth`, `withinJSONDepth`, `parseRequest(_:maxDepth:)` |
| `Wire` | stateless | `isValidJSONObject` pre-check; fixed fallback refusals |
| `Pinhole` | stateless | none listed |
| `RobotLink` | `@unchecked Sendable`; `@MainActor` hops | R21 extracts the responder |
| `RobotResponder` | R21 only; `Sendable`, `@Sendable` closures | refusal for non-objects |
| `Sensors` | `@unchecked Sendable`; photo lock | not `@Observable` |
| `SensorsState` | `Sendable`; nested `Sendable` enums | unchanged R20 to R21 |
| `SensorsController<Frame>` | R21 only; `@unchecked Sendable`; lock | none listed |
| `Face` | `@MainActor @Observable` | none listed |
| `Blink` | `TimelineSchedule` | period and shut time |

- The verification column is filled from the file lists the repository harnesses actually compile: executed on macOS (pure logic), typechecked for iPhoneOS, or neither. It is never assumed.

### Table 5: Verification boundary and hardware honesty (Section 4.1) - `tab:verification_boundary`

- Rows: MCP server, skills, KineBench, phone client, TK1Face pure logic, TK1Face full app, LLM adapters.
- Columns: executed in MuJoCo | unit-tested | typechecked for iPhoneOS | built into an .ipa | run on an iPhone | run on robot hardware | run against live model APIs.
- A cell is filled only with a citation (test tail or log) and a tier written as text, for example "yes, T2 (test_kinebench)". Otherwise it shows "no".
- The last four columns read "no" in every row and sit under a grey band labelled "not done for any component". The adapters row footnotes "with scripted stand-in clients only".

### Table 6: Static test inventory (Section 4.4) - `tab:test_inventory`

Columns: test file (neutral alias where needed) | branch | test functions at R20 | at R21 | purpose.

- Counts come from an AST scan (`figures/scripts/count_tests.py`, which counts `test_*` functions and methods) at each pinned state. They are labelled "test functions, not passes". Pass counts appear only with a T1 run.
- Planning-time counts, for cross-checking only:

  | File | Count |
  |---|---|
  | `tests/test_kinebench.py` | 9 |
  | KineBench regression file | 6 |
  | `tests/test_phone.py` | 12 |
  | phone/iOS regression file | 38 (R20) / 39 (R21) |
  | sim/KineBench/iOS audit file | 85 (R20) / 87 (R21) |
  | `tests/test_skills.py` | 7 |
  | `tests/test_mcp_cameras.py` | 1 |
  | `tests/test_mcp_errors.py` | 4 |
  | MCP regression file | 10 |
  | skills audit file (working tree with the R10 delta) | 129 |

### Table 7: Branch provenance and merge hazards (Sections 3.1, 5.2) - `tab:branch_provenance`

Columns: item | KineBench branch (`a48b3d02` + R21 delta) | skills branch (`edfd7ab4` + R10 delta) | merge hazard | required action.

Rows:
1. review rounds and status;
2. uncommitted delta (file counts from `git status --porcelain` at capture; at planning time 12 modified plus 1 new on the KineBench branch, and 9 changed files on the skills branch);
3. `skills/robot.py` mechanisms (parked arm, torso sag, straight-back, uprightness cone, ray carving);
4. `pick` schema;
5. `walk_to` heading;
6. bundled KineBench (7 tasks vs an older 6-task version);
7. reach-cache digest (`skills/robot.py` is hashed);
8. seer width clip (0.07 m) against a 0.05 m bound;
9. comparability epoch.

The required-action column always ends in "new epoch plus full validate rerun after merge".

### Table 8 (conditional): R9 findings and R10 changes (Section 4.6) - `tab:r9_r10_findings`

Columns: finding | severity | R9 behaviour (T3) | R10 change (uncommitted, unreviewed) | regression test (descriptive tail) | tier after rerun.

- Rows: R9-A1 and R9-A2 (critical), R9-A3 (minor), R9-A4 (improvement).
- Include only after the R10 delta is committed and its tests are rerun (T1). Otherwise, describe the fixes in text as proposed.

### Appendix tables

| Table | Content | Source |
|---|---|---|
| A.1 | per-task specification and prompts | `TASKS` |
| A.2 | full tool schemas for both branches | the Table 2 exports |
| A.3 | strict-JSON and reach-cache guards, with key grammars | source |
| A.4 | wire ops, reply keys and the seven reasons verbatim | `REASONS`, plus `RobotLink.swift` (R20) or `RobotProtocol.swift` (R21) |
| A.5 | full ownership table | Table 4 plus the harness file lists |
| A.6 | reproduction commands | Section 4 below |

All are generated, never retyped.

## 4. Production checklist (Lane-A)

1. **Pin and record.** Pin `a48b3d02` and `edfd7ab4`. For every artifact, record whether the R21 or R10 working-tree delta was applied, using a `git status --porcelain` digest. If the deltas are committed before submission, re-pin to the new SHAs and drop the "uncommitted" half of each badge only after a review exists.
2. **Generators.** Run from the robot repository root, writing to the paper's `figures/` and `raw_materials/`:
   - `figures/scripts/render_kinebench_storyboard.py` (F1);
   - `figures/scripts/export_tool_schemas.py` (F2, Table 2, A.2; run on both branches);
   - `figures/scripts/export_kinebench_constants.py` (F3, F5, Table 1, A.1, A.3);
   - `figures/scripts/extract_swift_constants.py` (F4, F9, Table 4, A.4, A.5);
   - `figures/scripts/plot_council_scores.py` (F7);
   - `figures/scripts/kinebench_validate_dump.py` (F8, conditional);
   - `figures/scripts/count_tests.py` (Table 6).
3. **T1 reruns that upgrade tiers:**
   - `python -m kinebench validate --seeds 3` at `a48b3d02`;
   - `python -m kinebench run --agent seer --tasks pick-named --seeds 6 --out <dir>`, then `python -m kinebench report <records>`;
   - the in-scope test files on each branch, giving pass counts for Table 6;
   - the R21 tests `ios_json_depth_and_sensors_restart_and_interrupted_harness`, `masked_toctou_dag_and_total_valueerror` and `count_scorer_and_finish_numeric_answers`, and the R10 regression tests for R9-A1 and R9-A2;
   - Swift: the macOS harness compile (`-O -swift-version 5 -strict-concurrency=complete -warnings-as-errors`), the iPhoneOS typecheck (`-target arm64-apple-ios18.0 -swift-version 5 -warn-concurrency -warnings-as-errors`), and the same typecheck with `-swift-version 6 -strict-concurrency=complete -warnings-as-errors`. Log `swiftc --version` and the SDK version.
4. **Pre-inclusion lint:**
   - caption numbers match the sidecar;
   - badges are present;
   - no absolute paths, names, raw reviewer identifiers or model identifier strings in the PDF text layer, checked against a denylist kept outside the paper repository;
   - fonts embedded;
   - greyscale legibility;
   - a deuteranopia simulation is readable.
5. **TikZ macros.** F2-F6 and F9 import their numbers from generated `.tex` macro files, one per source tree (KineBench branch, its R21 working tree, skills branch, its R10 working tree), for example `\newcommand{\KBTableTop}{0.55}`. TeX names cannot contain digits, so a macro that exists only in a delta tree gets the suffix `Delta`, for example `\TKFJsonMaxDepthDelta`. The build fails if a `Delta` macro appears in a figure without the matching badge.

## 5. Open decisions for the parent

1. **"Swift 6" in the title.** The target ships under the Swift 5 language mode with complete strict-concurrency checking; Swift 6 language-mode cleanliness is reviewer-reported (T3) only. Options:
   - (a) "...and the Strict-Concurrency TK1Face iOS Companion" (recommended);
   - (b) keep "Swift 6" only if the T1 Swift 6 typecheck passes, with the abstract stating the language mode;
   - (c) keep the working title with a qualifying subtitle.
2. **Merge before submission?** Presenting two unmerged branches (Table 7) is honest but splits the evidence. Merging changes pick's schema, the reach-cache digest and possibly oracle solvability, so it needs a new comparability epoch and a full validate rerun, which changes F1, F8 and Table 2.
3. **R21 and R10 deltas.** Commit them and run one review round each before the paper relies on them. Otherwise every delta element keeps its badge, and Table 8 stays out.
4. **F7 placement.** It is T3 process evidence. Keep it in Section 4.7 with its caption caveat, or move it to the appendix if it reads as self-assessment.
5. **F8 and F9.** F8 appears only with a T1 dump. F9 is optional; it is the first figure to cut if space is short.
6. **Storyboard seed.** Seed 0 for every tile, fixed in advance, so no scene is cherry-picked. An alternative is a per-task seed strip in the appendix.
