# P14 design plan: dog1 Causal Embedded/Pi Control, WebSocket Safety Latches and MuJoCo Locomotion

This plan pairs with `outline_opus.json` in this directory. It covers figures and tables only: how each one looks, what data it reads, who builds it, and what its caption may claim. The visual system is the series system defined in §1 of the P05 plan (`../../../vol2-tk1-humanoid/p05-tk1-cad-vdi2230/outlines/design_plan.md`). Section 1 below restates only what P14 maps onto it. P13 (`../../p13-dog1-cad-fea/outlines/design_plan.md`) supplies the dog1 line-art recipe and view used in fig01(a), so the two dog1 papers read as a pair.

**Evidence pin.**
- Control stack: dog1 repository at `3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a` (branch `audit20261207/dog1-firmware-pi-sim-app-r32`, "fix(pi,app): close R31 tx_buf scrub, saturation FIFO, resuming/disarm/reconnect causal guards, and dead code").
- Every `file:line` below was re-read at that SHA. `../evidence/dossier.md` is the narrative source, but it is stale in places (see the warning). Where the dossier and this plan disagree, this plan wins. Re-verify before building.
- The firmware branch and the cad-docs branch (`27fecef`, P13's pin) share the merge-base `55c53c09`. Their `cad/build_ebox.py` differs, and the ebox volume is 122.26 cm³ at 3b88c5e vs 122.12 cm³ at 27fecef (`stl/manifest.csv` row 6). fig01(a) is therefore rendered at 3b88c5e, so the whole plate has one pin.

**Council status at plan time.** Order A/B/C = Opus/Carbon/Neon everywhere. Read the per-model rows of `council_scores.tsv`; its notes column lists scores in other orders.
- R32 at 3b88c5e: **9/10/8**.
  - A: 0 critical, 0 major, 2 minor, 1 improvement (OPUS-R32-1 test-only raw TX path; OPUS-R32-2 `{ack:null}` test; OPUS-R32-3 branch not descended from `1dbf578`, merge-base `22812dd`, 5 doc conflicts).
  - B: PASS_10.
  - C: 2 majors (NEON-R32-1, NEON-R32-2: the two reconnect/viewer edges drawn open in fig05).
- R33 at `6604c6e54915e9ed1b06d3396c72f1cf0b4ddabf` is in progress: **9/–/8**.
  - A: 9, NEEDS_WORK; 0/0/1 (OPUS-R33-1 minor: viewer reconnect clears the power-risk warning on a pre-Arm acknowledgement from the previous driver socket).
  - B: pending.
  - C: 8, NEEDS_WORK; 0/1/1 (NEON-R33-1 major: a single-tab Connect reconnect after an unconfirmed Arm from Idle accepts the old socket's pre-Arm ack/sync_ack, clears the power warnings and enables an uncommanded `enable:false` limp drop; NEON-R33-2 minor: a viewer Disarm on a lagging Fault exempts the viewer takeover).
- The reconnect-boundary family is still open at r33. No figure or caption may imply a unanimous pass or a closed reconnect story.

**Re-pin rule.** Pin the latest commit whose round has all three seats scored. At plan time that is r32.
- If R33 completes before figures are built, re-pin to 6604c6e:
  - refresh every G, T and R value;
  - re-derive fig05's open edges and §7.1 from the R33 findings (never delete them);
  - rename fig12 to `fig_review_round_trajectory_r1_r33`.
- r33 changes 7 files and no firmware or sim files, so the firmware and sim anchors survive. Re-check the `app/` and `server.py` anchors.

> [!IMPORTANT]
> **Hardware honesty applies to every figure.** The firmware has been compiled and tested only on a host and in simulation and has **never been flashed**. No dog1 part has been ordered, printed, machined, wired or assembled. Every image is a CAD render, a diagram of committed code, a computation from committed parameters, or a chart of host/simulation/reviewer output, and every caption says which.

> [!WARNING]
> **Requested items that do not exist as named, re-scoped here rather than invented.**
> 1. **"idle-safe"** is not a code identifier. Use the viewer predicate `viewerIdleSafe` (`app/src/main.js:356–357`, causal at r32: a lagging Idle clears the risk only if the previous mode was not Idle or the frame carries an ack/sync_ack) and the design rule D38 "Idle means idle" (`docs/decisions.md:1934`). The dossier's "100 ms debounce" describes r31.
> 2. **No byte-level SLIP/CRC fuzz harness is committed.** fig06 is a *causal-ack fuzz trace* of the committed property-based fuzzer (`tests/test_pi.py:2620`). Byte-level results (SLIP resynchronisation, bit flips) are reviewer probes (R) and appear only in fig07/T4.
> 3. **"MuJoCo gait diagram"** is split. fig09 is the analytic commanded gait (always buildable). fig10 is a fresh locomotion run (conditional, never drawn from historical values).
> 4. **CAN load.** The design log says about 600 kbit/s, 60% (D37, `docs/decisions.md:1911–1916`), amending D22's 538 kbit/s, 54% (`:989–995`). The dossier's "517 kbit/s nominal (51.7%) / 600–626 worst case" has no repository anchor and must not appear.
> 5. **The co-simulated supervisor** in fig08 is a JavaScript model (`class SimSupervisor`, `app/test/main_guards.test.mjs:2586`), not the compiled firmware.
> 6. **Dossier corrections.** The time-of-flight Long/Short gap is wrong (the firmware uses Short mode), so it is dropped. Dossier line numbers are r31-era; use the anchors here.
> 7. **Carbon audit errors, never use:** 500 Hz tick; 0.20 rad / 50 ticks; 95 > 80 mm; 26/26 mutants; 3.15M frames; any sanitizer claim.
> 8. **Generator ordering.** `firmware/include/dog1_params.h` is gitignored and generated by `platformio.ini:13` (`pre:gen_params.py`). In a fresh clone `gen_params --check` returns rc=1 until a build or generation step has run (R33 seat A note). Lane A builds first, then checks. Cite `cad/parameters.py` lines, never header lines.
> 9. **The strict xfail** at `tests/test_firmware.py:1429` carries a reason string with a reviewer finding ID ("M24"). That ID never appears in paper text. The stride-reach hold it encodes (about 10.6 mm half-stride, 28 of 48 trot cases outside the workspace) is a workspace concept, distinct from the gait half-step clamp in fig09.

---

## 1. Visual system (P14 mappings)

### 1.1 Palette roles

Okabe–Ito, no yellow; greyscale redundancy by dash and marker as in P05 §1.1.

| Role | Hex | P14 meaning |
|---|---|---|
| Ink | `#1A1A1A` | Block and lifeline outlines, statechart modes and edges, CAD highlight (ebox), text |
| Grey 1 / Grey 2 | `#6B6B6B` / `#BFBFBF` | Hardware boundary, de-emphasised CAD, heartbeat traffic, historical or superseded items |
| Blue | `#0072B2` | **Client sequence space** (app ↔ bridge): client seq, ack published to the client |
| Orange | `#E69F00` | **Wire sequence space** (8-bit, bridge ↔ Teensy): allocated wire seq, seq byte in fig11 |
| Sky blue | `#56B4E9` | **Applied/ack space** (Teensy): applied seq, telemetry ack bytes |
| Vermillion | `#D55E00` | Fault mode outline; gates and limits (half-step 100 mm, 5 m, ±10°, 150 mm, 9.4176 N m) |
| Bluish green | `#009E73` | Pass: campaigns with nothing found, co-sim cells passing, property checks |
| Reddish purple | `#CC79A7` | Open findings and defect-finding probes (hollow ▲ only); in-progress review round |

Hue is reserved for the three sequence spaces and for pass/gate/open. fig02's message classes therefore use greyscale and hatching, not hue.

### 1.2 Markers, lines and statechart conventions

| Meaning | Encoding |
|---|---|
| Client sequence | 1.0 pt blue, solid |
| Wire sequence | 1.0 pt orange, dash (3, 1.5) |
| Applied sequence / ack echo | 1.0 pt sky blue, dash-dot (4, 1.5, 1, 1.5) |
| Hardware boundary | 0.5 pt Grey 1, dash (2, 2), label "not built" |
| Gate or limit | 0.75 pt vermillion, dash (3, 2), direct label at right end |
| Open finding | Hollow ▲ 6 pt reddish purple + circled number keyed to §7.1 |
| Reviewer-probe value | Hollow marker + letter "R" |
| Fresh run / mass-override run | Solid ink / 0.5 pt Grey 1 dash, labelled "mass override" |

- **Statecharts (fig03, fig05).**
  - Modes are rounded rectangles (corner radius 4 pt, 0.5 pt ink), with the mode number in parentheses: Idle (0), Active (1), Holding (2), Fault (3). Fault is the only coloured node, with a 1.0 pt vermillion outline.
  - Edges are 0.5 pt ink. Each carries a label of at most six plain words, guards in square brackets (`[ack ≥ seq]`), and a circled number that maps to the sidecar's anchor table.
  - Latches are drawn as a side table, never as states.
- **TurnLost** means the drive restarted and lost its multi-turn count. It is drawn as a 1.0 pt ink edge from a filled-dot "any mode" pseudo-state, labelled "drive restart: permanent until reboot".

### 1.3 Typography, line weights, export

- As P05 §1.2, §1.3 and §1.5: TeX Gyre Heros 7.5 / 8 / 8.5 pt, sentence case, thin space before units, true minus, en-dash ranges.
- Lines: 0.35 / 0.5 / 1.0 pt.
- Export: vector PDF with `pdf.fonttype = 42`, plus one `figures/figNN_<slug>.provenance.json` sidecar per figure.
- **No code identifiers inside figures.** `viewerIdleSafe`, `unconfirmedPowerRisk`, `_reset_acks` and similar appear only in captions in `\texttt`, and their anchors only in sidecars and Appendix A.2 (T2).
- Byte values use `0xC0` notation inside fig11 only. They are wire constants, not code identifiers.

### 1.4 Page geometry and page budget (CVPR, 8 pages; text height ≈ 8.875 in)

| Figure | Ratio | Width | Height | Where |
|---|---|---|---|---|
| fig01 hero control stack | 21:9 | 6.875 in | 2.95 in | Page 1 `figure*` / §3.1 |
| fig02 CAN frame budget | 3:2 | 3.25 in | 2.17 in | §3.2 |
| fig03 supervisor statechart | 16:9 | 6.875 in (0.85 allowed) | 3.87 in (3.29 in) | §4.1 |
| fig04 causal-ack sequence | 21:9 | 6.875 in | 2.95 in | §4.2 |
| fig05 app power-risk latches | 16:9 | 6.875 in (0.85 allowed) | 3.87 in (3.29 in) | §4.3 |
| fig06 causal-ack fuzz trace (conditional) | 16:9 | 6.875 in | 3.87 in | §6.1 |
| fig07 campaign ledger | 16:9 | 6.875 in | 3.87 in | §6.2 |
| fig08 co-sim guard matrix | 4:3 | 3.25 in | 2.44 in | §6.3 |
| fig09 trot gait (analytic) | 4:3 | 3.25 in | 2.44 in | §5.2 |
| fig10 locomotion check (conditional) | 4:3 | 3.25 in | 2.44 in | §5.3 |
| fig11 wire-frame layouts | 21:9 | 6.875 in | 2.95 in | Appendix A.1 (cited from §4.4) |
| fig12 review rounds | 16:9 | 6.875 in | 3.87 in | Appendix A.3 |

**Main-text figure area.**
- Without the conditional figures: full-width 17.5 in + column 7.1 in ≈ 2.4 pages.
- With both conditional figures: 21.4 in + 9.5 in ≈ 2.9 pages, or about 3.2 with captions.

**Cut order if the draft runs over 8 pages:**
1. fig07 → table T4 (one column).
2. fig06 → appendix.
3. fig02 → a three-row inline table in §3.2.
4. fig03 and fig05 → 0.85 width.
5. fig09 → appendix.

fig01, fig03, fig04 and fig05 never leave the main text. Slug numbers are build IDs; LaTeX assigns print numbers by first reference.

### 1.5 Who builds what

- **Lane A** (heavy compute) works on clean clones at the pinned SHA, outside every robot worktree, and writes only into `figures/data/` and `figures/`:
  - fig01(a) line art;
  - fig06 instrumented replay;
  - fig08 Node re-run log and optional per-cell instrumentation;
  - fig10 fresh locomotion run (plus optional mass override);
  - T1 gate re-runs at the final pin.
- **Plotting job** (figure-build step): fig02, fig07, fig08, fig09, fig10 and fig12 in matplotlib over frozen CSV. Each CSV row carries one number with its anchor and provenance letter. fig09 is computed from `cad/parameters.py` and the gait equations.
- **Diagram job** (figure-build step): fig01(b), fig03, fig04, fig05 and fig11 as TikZ or matplotlib patches.
- **Writing agents** (Lane B) never run figure scripts, builds or tests. They consume PDFs and sidecars.

---

## 2. Figure build specs

### fig01: Hero control-stack plate (`fig_hero_dog1_four_tier_control_architecture` → `fig01_hero_control_stack`, 21:9, full width, page 1)

**Purpose.** Show the four tiers, their rates and transports, and the simulation lane that runs the same firmware sources. The plate also teaches the three sequence-space colours used in fig04 and fig06.

**Layout.**
- **(a), left third (≈ 2.2 in), Lane A.** CAD line art at 3b88c5e using P13 fig01's recipe (placement through dog1's own kinematics, CadQuery HLR projection, `LineCollection` at 0.35 pt). Reuse P13's 3/4 view vector, recorded in P13's fig01 sidecar.
  - **Highlight.** `ebox` and `ebox_lid` (`stl/manifest.csv` rows 6–7, 200.0 × 100.0 × 45.0 mm and 200.0 × 100.0 × 3.0 mm) are drawn at 1.0 pt ink. The rest of the assembly is drawn at 0.35 pt Grey 2, and `battery_cradle` (row 8) is outlined at 0.5 pt Grey 1.
  - **Labels.** "electronics box (Pi 4 mount)" and "battery cradle". `cad/build_ebox.py:87–90` models M2.5 heat-set standoffs, vents and port cutouts, but **no board solids and no Teensy**. Do not draw boards.
  - **Occlusion.** If the box is occluded in P13's view, rotate about z and record the new view vector.
- **(b), right two thirds, diagram job.** Four tier blocks left to right, each with at most three plain-word facts.

  | Tier | Facts | Anchors |
  |---|---|---|
  | App | commands every 50 ms; keyboard and gamepad (deadzone 0.12); Escape disarms from any focus | `app/src/limits.json:25`, `app/src/protocol.js:350,356` |
  | Pi 4 bridge | WebSocket port 8765 (control JSON, video JPEG); one driver plus viewers; never synthesizes commands | `cad/parameters.py:85`, `firmware/pi/dog1_pi/server.py` |
  | Teensy 4.1 | 1 kHz loop; four-mode supervisor; 50 Hz telemetry; IMU 400 Hz; time-of-flight every 40 ms | `cad/parameters.py:50,84,102,107` |
  | 12 drives | 200 Hz position setpoints; 0.1 s on-drive watchdog | `cad/parameters.py:52,58` |

  - **Links.** "WebSocket JSON" carries a blue client-seq glyph. "UART 460,800 Bd, SLIP + CRC-16" (`:83`) carries an orange wire-seq glyph and a sky-blue dash-dot ack return arrow. "CAN 1 Mbit/s" (`:51`) has no glyph.
  - **Lower lane, Grey 1 text.** "same firmware sources → host library (57 C entry points) → MuJoCo model generated from the same parameters; real bridge over a socketpair; unchanged app". Anchors: `sim/firmware_lib.py:37,141`, `sim/model.py:170–289`, `sim/sim_server.py:343`.
  - **Boundary.** A dashed hardware boundary (§1.2) encloses tiers 3–4 and is labelled "never flashed or wired".

**Caption draft.**
> **Figure 1.** (a) The dog1 CAD model with its electronics box highlighted; the box carries a Raspberry Pi 4 mount and no circuit boards are modelled. (b) The four control tiers, their rates and links, and the simulation lane that compiles the same firmware sources into a host library driven by MuJoCo, with the unchanged bridge and app attached. *The firmware has been compiled and tested only on a host and in simulation and has never been flashed; no dog1 hardware has been ordered, printed or assembled.*

**Allowed claims.** Architecture, rates and transports at the pinned commit. **Forbidden claims.** Measured latency or bus utilisation, "real-time guaranteed", "deployed", "field-tested", photo-like boards.

**Fallback.** If placement at 3b88c5e fails, render `ebox` + `ebox_lid` as standalone parts and caption them "part render". Do not borrow the r10 placement silently; the sidecar records the path taken.

**Acceptance checks.**
- The sidecar lists the SHA, view vector, part list and every anchor in (b).
- The plate is legible at 7.5 pt.
- The three sequence glyphs match fig04 exactly.

---

### fig02: CAN frame budget (`fig_can_bus_frame_budget` → `fig02_can_frame_budget`, 3:2, column, §3.2)

**Data (A, computed from C anchors, 12 drives).**

| Direction | Frames/s | Classes |
|---|---|---|
| TX | **3,902** | 2,400 position setpoints (`:52`) + 1,200 encoder requests (`:53`) + 300 current requests (`:54`) + 2 bus-voltage requests to node 1 (`:74`) |
| RX | **1,622** | 1,200 encoder replies + 300 current replies + 120 heartbeats (`:59`, 100 ms) + 2 bus-voltage replies |

Total 5,524 frames/s.

**Layout.**
- Two horizontal stacked bars, TX above RX, x in frames/s.
- Classes in greyscale with direct labels:

  | Class | Fill |
  |---|---|
  | Setpoints | Ink |
  | Encoder | Grey 1 |
  | Current | Grey 2 |
  | Heartbeat | White with ink hatch |

  Bus voltage (2/s) is a leader label only, because it is invisible at scale.
- **Annotation** (Grey 1 italic): "design estimate ≈ 600 kbit/s (60 %) with worst-case bit stuffing; no bus capture" (`docs/decisions.md:1916`, P).
- **Footnote, not stacked:** emergency stop repeated every 100 ms in Fault; Idle and clear-errors alternating every 50 ms in Idle (`firmware/src/main.cpp:640–662`).

**Caption draft.** CAN frames per second at the committed rates for twelve drives: 3,902 transmitted and 1,622 received. The bit-load figure is the design log's estimate with worst-case bit stuffing; no bus capture exists.

**Forbidden.** "Measured", "utilisation", jitter, latency, any 517 kbit/s or 51.7% value.

**Acceptance.** The CSV recomputes both totals from the anchors and asserts 3,902 and 1,622.

---

### fig03: Supervisor statechart (`fig_teensy_supervisor_state_machine` → `fig03_supervisor_statechart`, 16:9, full width, §4.1)

**Layout.**
- **Left 62%: statechart.**
  - Idle → Active on a fresh rising enable; all four arm conditions are listed as one guard block (`safety.cpp:242–249`).
  - Idle → Fault on a failed arm check.
  - Active → Holding on a 300 ms command timeout (`cad/parameters.py:55`; `safety.cpp:272–280`).
  - Active/Holding → Idle on a latched disarm, checked before the timeout (`:262–271`).
  - Holding → Active only on a rising resume edge (`:307–311`).
  - Active/Holding → Fault on the six fault causes, in one stacked label:
    - driver silence 200 ms;
    - driver error;
    - drive left closed loop;
    - tilt > 45° for 200 ms;
    - IMU stale;
    - following error > 0.15 rad for 100 ms in a 1 s window.

    Anchors: `cad/parameters.py:56,67–71,104`.
  - Fault → Idle on a requested clear when drives are clearable (`:322–340`).
  - The TurnLost global edge (`safety.cpp:187–208`; heartbeat gap ≥ 1000 ms, `cad/parameters.py:57`).
- **Right 38%, top: latch table**, 8 rows with "set when" and "cleared when" columns (`firmware/include/safety.h:78,93–105`; clear-drain grace 15 ms at `:137`).
- **Right 38%, bottom: inset timeline**, about 1 in tall. Command frames, a 300 ms outage, and the first frame after it. Enable and resume re-latch on the outage, so that frame cannot arm or resume.
- **Applied-sequence marker.** A small sky-blue tick on the loop marks where the applied sequence advances: after the supervisor update and mode sync, only while no arm is pending (`firmware/src/main.cpp:606–617`).

**Caption draft.** The Teensy supervisor's four modes and its transitions; every arming, resuming and disarming input is edge-triggered and re-latches across command outages. A drive restart that loses the turn count faults permanently until reboot. *State machine compiled and tested on a host and in simulation; never run on a Teensy.*

**Forbidden.** "Formally verified", "proven safe", "certified", any standard-compliance claim.

**Acceptance.** Every edge number resolves to a `firmware/src/safety.cpp` line range in the sidecar. The nine fault codes, including None (`firmware/include/safety.h:25–27`), are listed in the sidecar.

---

### fig04: Causal acknowledgement across three links (`fig_causal_ack_sequence_across_tiers` → `fig04_causal_ack_sequence`, 21:9, full width, §4.2)

**Layout.** Four lifelines (app, bridge, Teensy, drives) and three horizontal bands.

1. **Command band.**
   - The app sends client seq *n* (blue).
   - The bridge queues an unsequenced intent and allocates wire seq *w* ∈ [1, 255] only when the frame leaves (orange; `server.py:399`).
   - The Teensy stamps *w* on read (`main.cpp:278–288`) and later promotes the applied seq (sky blue; `:606–617`).
   - 50 Hz telemetry echoes ack flags, command ack and sync ack in bytes 37–39.
   - The bridge maps *w* back to *n* (`server.py:519,590`). The window is capped at 254 (`:48`). Quarantined stale bytes expire after 2.0 s of observed telemetry (`:49,245,264`).
   - The app accepts Idle/Holding/Active as confirming Arm/Resume/Disarm only when ack ≥ *n*.
2. **Sync band.** After an unconfirmed Arm, the app pauses for causal sync (`main.js:137`), locks Arm, and sends the side-effect-free Sync (0x02) every 250 ms (`main.js:13`) until a sync ack resolves it.
3. **Reset band.**
   - Link reset: unstarted energizing, clear-fault and sync frames are dropped from the transmit buffer (`server.py:206,212`).
   - A partially written frame is annulled with ESC 0x00 END (`server.py:334,346–348`).
   - Both decoders discard it (`link.cpp:153–182`, `link.py:223–257`).

**Caption draft.** Three sequence spaces: the client's, the 8-bit wire sequence allocated only at transmission, and the Teensy's applied sequence echoed in telemetry. An Arm, Resume or Disarm counts as confirmed only when the echoed acknowledgement reaches the command's sequence. Lower bands show the causal sync barrier and the partial-write annulment on a link reset.

**Forbidden.** "Exactly-once", "guaranteed delivery", measured round-trip times.

**Acceptance.** The colours and dashes match fig01's glyphs. The diagram is legible in greyscale.

---

### fig05: Browser latches for a possibly powered robot (`fig_app_power_risk_latch_state_machine` → `fig05_app_power_risk_latches`, 16:9, full width, §4.3)

**Layout.**
- **Statechart** of the arm states off → arming → resuming → on.
  - Arm sequence: two low ticks, then enable. From Holding: two enable and two resume ticks without dropping enable (`app/src/protocol.js:364–365`).
  - 500 ms confirmation deadline (`app/src/limits.json:29`; `main.js:154`).
- **Overlaid latch bands**, plain words:

  | Band | Anchors |
  |---|---|
  | "power risk unconfirmed" | `main.js:56`, carried through reconnect at `:241–266` with `:58–59` |
  | "local disarm pending" | `:48` |
  | "paused for causal sync" | `:137` |
  | "background disarm blocked" | `:113` |

- **Side notes:** telemetry stale at 500 ms (`:12`); clear-fault held 5 cycles (`:11`).
- **Viewer guard** on the demotion edge: [lagging Idle clears risk only if previous mode ≠ Idle or frame carries ack/sync ack] (`:356–357`).
- **Open edges at r32**, each a hollow ▲ with a circled number keyed to §7.1:
  - ① reconnect immediately after an unconfirmed Arm from Idle accepts an unacknowledged lagging Idle (NEON-R32-1);
  - ② a viewer Disarm during a lagging Idle does not set local-disarm-pending (NEON-R32-2).
- **At a re-pin to r33**, replace them with the R33 edges: NEON-R33-1 / OPUS-R33-1 (foreign-socket pre-Arm ack on reconnect) and NEON-R33-2 (viewer Disarm on a lagging Fault).

**Caption draft.** Browser-side latches that treat the robot as possibly powered until a causal Idle or a Fault is observed. Triangles mark two reconnect and viewer edges that independent reviewers found open at the pinned commit (Section 7.1).

**Forbidden.** "Race-free", "closes all reconnect races", "idle-safe" as a named mechanism.

**Acceptance.** The ▲ set equals the open-finding set of the final pin.

---

### fig06: Causal-ack fuzz trace, CONDITIONAL (`fig_causal_ack_fuzz_trace` → `fig06_causal_ack_fuzz_trace`, 16:9, full width, §6.1)

**Lane A recipe.**
1. Clean clone at the pin.
2. Copy the committed fuzzer (`tests/test_pi.py:2620`; profiles `:2781`; loop `:2838`) into `figures/src/fig06_replay.py` and add **logging only**: allocated wire seq, applied seq, published ack, quarantine count and event flags per step. Do not reorder or add any RNG call.
3. **Equality gate.** For each seed, run the unmodified test path and the replay. They must have identical property verdicts and an identical hash of the final RNG state. Otherwise discard.
4. Seeds are fixed before the run: 0 (default profile) and 10000 (saturate profile), 220 steps each. Output `figures/data/fig06_seed{0,10000}.csv` plus a sidecar with CSV SHA-256 and RNG hashes.

**Layout.**
- Two stacked strips (seed 0, seed 10000).
- Lanes:
  - wire seq as orange dots on 1–255;
  - applied seq as a sky-blue step;
  - published ack as a blue step;
  - quarantine count as a Grey 1 area.
- Shaded intervals:
  - stalls > 2 s in Grey 2 at 35%;
  - downlink outages hatched;
  - ink ticks for takeovers, reopens and reboots.
- A bluish-green rug of S0/S1/L1 check points.

**Caption draft.** One instrumented replay of the committed property-based fuzzer for two seeds fixed in advance, under stalls, resets, takeovers and reboots. It traces causal acknowledgements through the bridge and supervisor models; it is not a byte-level wire fuzz.

**Fallback.** If the replay is absent or fails the equality gate, omit the figure. The fuzzer design and verdict (160 runs, 35,200 steps, pass; T) go in §6.1 and T4. Never synthesize a trace.

---

### fig07: Adversarial campaign ledger (`fig_adversarial_campaign_ledger` → `fig07_campaign_ledger`, 16:9, full width, §6.2)

**Layout.**
- Horizontal bars on a log x axis, rows grouped by unit (steps, frames, seeds, grid points), with the unit printed per row.
- Left columns: provenance letter (T/R) and round. Seats appear in the sidecar only.
- Bluish green where nothing was found. Reddish purple + hollow ▲ where a defect was found.
- The R30 2/400 → 0/800 probe is a split row: 400 seeds reddish purple "2 failing", 800 seeds green "after fix".

**Rows (from the outline).**

| Group | Campaign | Scale | Prov | Outcome |
|---|---|---|---|---|
| Committed | Causal-ack fuzzer | 35,200 steps | T | Pass |
| Committed | 120-cell co-sim matrix | 120 cells | T | 0 limp drops |
| Committed | C++/Python codec differential | 4 packets + 1 bit flip | T | Pass |
| R32 | Seeded causal fuzz | 1,600 seeds | R | 0 violations |
| R32 | Partial-write probe | 152 splits | R | 0 leaks |
| R32 | All-split abort probe | 17 frames | R | 0 leaks |
| R32 | UART byte-stream fuzzer | 360,000 steps | R | 0 violations |
| R32 | Closed-loop app+supervisor fuzzer | 15,000 steps | R | ▲ 2 open boundaries |
| R31 | Bridge fuzz | 3,763,795 frames, 3,000 seeds | R | 0 violations |
| R31 | SLIP resync | 20,000 frames | R | 20,000/20,000 |
| R31 | Single-bit flips | 288 | R | 0 accepted |
| R30 | Long campaign | 300,000 steps | R | 0 defects |
| R30 | Seed probe | 400 → 800 seeds | R | 2/400 → 0/800 |
| R15 | App-vs-firmware guard grid | 4.41M points | R | 0 float32 mismatches |

**Confirm before plotting.** The R31 SLIP seat and the R15 grid seat are unconfirmed; the round must be confirmed from the report before the row is drawn.

**Caption draft.** Committed tests (T) and independent reviewer probes (R): scale and outcome. Reviewer probes are not part of the committed suite and were run once each in isolated clones; counts are as reported.

**Fallback.** T4 (one-column table) carries the same rows.

---

### fig08: Co-simulation guard matrix (`fig_app_cosim_guard_matrix` → `fig08_cosim_guard_matrix`, 4:3, column, §6.3)

**Data.** `app/test/main_guards.test.mjs:3071–3099`.
- Rows: U ∈ {10, 300} ms × D ∈ {300, 500, 700, 1000, 3000} ms (10 rows).
- Columns: Disarm at {350, 400, 600} ms × re-Arm +{50, 100, 200, 400} ms (12 columns).
- Four assertions per cell: no uncommanded limp drop; no uncommanded `enable:false` into an armed robot; re-Arm unlocked after a causal Idle; robot left standing.
- `cellsRun == 120` (`:3099`). The control run (U 10, D 700, Disarm 400) has exactly one, operator-commanded, drop.

**Layout.**
- **Preferred.** A Lane A scratch copy logs per cell the time from causal Idle to Arm unlock. Fill is a sequential blue ramp, and a bluish-green dot marks all four assertions passing.
- **Fallback.** A coverage grid in uniform bluish green at 0.85 column width, backed by the Node re-run log at the pin (T).
- **Side strip:** "earlier commit: 104 / 120 cells dropped the robot limp (reviewer probe); closed in the next commit" (R27 → r28 `efdc975`, aggregate only).

**Caption draft.** All 120 warm-start Arm → Disarm → re-Arm cells pass the committed assertions against a JavaScript model of the supervisor running the app's real main module. *The supervisor here is a model, not the compiled firmware.*

---

### fig09: Analytic trot gait (`fig_mujoco_trot_gait_diagram` → `fig09_trot_gait_analytic`, 4:3, column, §5.2)

**Data.** A, computed from committed C.
- Period 0.5 s, duty 0.5 (`cad/parameters.py:77–78`).
- Phase offsets FL/BR 0, FR/BL 0.5 (`firmware/src/gait.cpp:12`).
- Neutral foot (±230, ±182.5, −280) mm (`gait.cpp:20–26`).
- Lift 40 mm (`cad/parameters.py:79`).
- Half-step = 0.125 s × v: **62.5 mm** at 500 mm/s and **75 mm** at the 600 mm/s cap (`:80`).
- Clamp 100 mm − |shift| (`:47`; `gait.cpp:95–109`): 70 mm at the 30 mm balance limit (`:105`).

**Layout.**
- (a) Footfall bars, 2 cycles × 4 legs.
- (b) Side-view foot path: linear stance sweep and cycloid swing at both speeds.
- Vermillion dash at 100 mm; Grey 1 dash at 70 mm, labelled "with 30 mm balance shift".

**Caption draft.** The commanded trot trajectory computed from the gait equations and committed parameters; not a measured or simulated foot path.

**Forbidden.** Mixing in the stride-reach hold (§5.3), any MuJoCo value.

---

### fig10: Locomotion check trace, CONDITIONAL (`fig_mujoco_locomotion_check_trace` → `fig10_locomotion_check_trace`, 4:3, column, §5.3)

**Lane A.**
- Fresh run of the committed check at the pin: criteria at `sim/dog1_sim.py:37–41` (≥ 5 m, ≥ 0.4 m/s, tilt ±10°, clearance > 150 mm, no fall); 15,000 steps of 1 ms at 500 mm/s.
- Per-step logging of distance, tilt, swing clearance, peak |τ| and contacts.
- Optional second run with the model mass overridden in scratch from 7.53 kg (`sim/model.py:90–101`) to the 8.94 kg CAD estimate, labelled "mass override, not committed".
- Torque limit 9.4176 N m (`cad/parameters.py:543`).

**Layout.**
- Four stacked panels plus a contact raster.
- Gates as vermillion dashes.
- The override run in Grey 1 dash.

**Caption draft.** Fresh run of the committed locomotion check with the compiled firmware at the pinned commit (simulated mass 7.53 kg; CAD estimate 8.94 kg).

**Forbidden.** Historical values (432.18 mm/s, 2.5°, 190 mm, 7.1 N m; 6.52 m, 0.435 m/s). They live only in T7, marked P. If the run is absent, omit the figure.

---

### fig11: Wire-frame byte layouts (`fig_wire_frame_byte_layouts` → `fig11_wire_frame_layouts`, 21:9, full width, Appendix A.1)

**Layout.** Byte rulers, one row per message (`link.h:7–26,39–64`; `link.py:42–45`):

| Message | Payload + CRC | Max framed |
|---|---|---|
| Command (0x01) | 34 B + 2 B | ≤ 74 B |
| Sync (0x02) | 2 B + 2 B | ≤ 10 B |
| Telemetry (0x81) | 40 B + 2 B | ≤ 86 B |

- **Field fills:**
  - seq byte orange;
  - telemetry ack bytes 37–39 sky blue;
  - motion fields blue outline;
  - other fields white with ink outline;
  - CRC hatched.
- **Footer strip:**
  - SLIP END 0xC0 / ESC 0xDB;
  - CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, little-endian; check 0x29B1, `tests/test_firmware.py:1113`);
  - max packet 64 B;
  - the annulment trailer ESC 0x00 END.

**Acceptance.** The plotting job asserts all six lengths with `struct.calcsize` on the `link.py` formats before drawing.

---

### fig12: Review rounds (`fig_review_round_trajectory_r1_r32` → `fig12_review_rounds`, 16:9, full width, Appendix A.3)

**Data.** Per-model rows of `council_scores.tsv`, A/B/C = Opus/Carbon/Neon, R1–R32.
- R1 has only seat C (5).
- R33 is drawn as three hollow reddish-purple markers labelled "in progress", with no score.
- R27 is annotated "first end-to-end causal acks reviewed".

**Encoding.** Seats by marker ● ■ ▲ and dash (solid, (3, 1.5), (1, 1.5)) in ink/Grey 1; never hue by seat.

**Caption draft.** Blind three-reviewer scores per round; scores are judgements, not measurements.

---

## 3. Tables

All tables use booktabs, with right-aligned numbers and units in headers. Each has a provenance column (C code, T test, D docstring, P plan-doc, G reviewer gate, R reviewer probe, A author check). † marks open findings.

**T1: build and test gates at the pin (§6.4, G).**

| Gate | Result |
|---|---|
| Teensy build | 0 warnings; FLASH 85,624 B code + 10,760 B data; RAM1 25,632 B; RAM2 12,416 B |
| Generators | `gen_params` and `gen_limits` `--check` pass, after a build |
| pytest | 136 passed and 1 strict expected failure of 137 collected (50 firmware, 25 Pi, 15 app, 14 sim, 32 audit, 1 naming) |
| Node | 62 passed, 2 skipped (environment-gated) |
| UI-smell lint | 0 |

Values are from the R32 seats. Lane A re-runs every gate at the final pin.

**T2: parameters and anchors (A.2, C).** One row per constant cited in §3–5, with its repository-relative anchor:
- `cad/parameters.py`: :47, :50–59, :64–71, :74, :77–85, :102, :104–107, :118, :123–126, :543, :545–549.
- `firmware/pi/dog1_pi/server.py`: :46–62.
- `app/src/main.js`: :11–13.
- `app/src/limits.json`: :25, :29.
- `app/src/protocol.js`: :350, :356, :365.

**T3: mutation analysis (§6.2, R).**

| Round | Target | Mutants | Killed | Survivors |
|---|---|---|---|---|
| R32 | Revert mutants (seat B) | 11 | 11 | none |
| R32 | Revert mutants (seat A) | 7 | 6 | mutant G, survives via the `{ack:null}` test (OPUS-R32-2) |
| R31 | `server.py` | 16 | 10 | ttl_tiny, no_unmatched_latch, overflow_no_requarantine, r31_requarantine_wallclock, r31_first_tel_no_seq_advance, r31_tel_at_before_resolve |
| R31 | `main.js` revert mutants | 10 | 7 | names as in the report |

The mutants were generated by reviewers; there is no committed mutation tool. Whether the survivors are killed at the pin is unknown unless Lane A re-runs them.

**T4: campaign ledger** (fig07 fallback, one column).

**T5: CAN identifiers and rates (A.1).**
- Identifiers are `node << 5 | command`. Heartbeat 0x001 and encoder estimate 0x009 are confirmed by D37; transcribe the rest from `firmware/include/odrive_can.h:13–27,43–57`.
- The fig02 frame arithmetic is included as a row group.

**T6: evidence ledger** (appendix `longtable`, concatenated from sidecars). Every number in the prose appears once, with SHA and anchor.

**T7: historical locomotion values (§5.3, P only, italic header "historical design-log values, not re-run").**
- D39 (`docs/decisions.md:1977`): 432.18 mm/s, tilt 2.5°, clearance 190 mm, 7.1 N m peak, rms 2.6 N m, at 7.53 kg.
- D29 (`:1430–1432`): 6.52 m, 0.435 m/s, 2.0°, 188.8 mm, at 8.37 kg / 12 N m.
- Following-error margin 0.098 vs 0.15 rad (`:2174,2208–2210`).

**T8: review record (A.3).** Round, seat scores A/B/C, and critical/major/minor counts where reported. R33 is marked in progress.

**T9: unverified hardware (§7.2).**
- Uncalibrated joints and FSR (±15° power-up rule).
- No wireless e-stop (XT90-S loop key only).
- Mass 7.53 vs 8.94 kg.
- No 10-minute 12-node CAN soak.
- LPI2C scope check.
- Time-of-flight dark-floor margin.
- BNO086 reset spacing.
- Torque-constant curve 9.4 vs 8.7 N m.
- Pi thermal.
- Camera tested only with synthetic and virtual sources.
- Silicon errata workarounds not checked on silicon.
- No sanitizer builds.

Each row cites its doc anchor at the pin; drop a row that has no anchor.

---

## 4. Honesty checklist (run before any draft leaves Lane B)

1. The hardware sentence (never flashed; nothing ordered, printed or assembled) appears in the abstract, the introduction, the Figure 1 caption and §7.2.
2. Every firmware claim is scoped to host or simulation.
3. "idle-safe" is never presented as a code mechanism. Use the viewer rule and D38 "Idle means idle".
4. No byte-level fuzzing claim for the committed suite. SLIP and bit-flip results are labelled reviewer probes.
5. Historical locomotion values appear only in T7 (P), never in fig10, and never as "fresh" or "measured".
6. CAN load is "a design estimate of about 600 kbit/s (60%)", never measured, never 517 kbit/s.
7. The open boundaries of the final pin appear in §7.1 and fig05 and are re-derived at a re-pin, never dropped.
8. Every reviewer-probe number is labelled as a probe "run once in an isolated clone"; timings are machine-dependent.
9. Mutation results name the round, say the mutants were reviewer-generated, and list survivors.
10. The co-simulated supervisor is called a JavaScript model.
11. Test counts are "136 passed and 1 strict expected failure (137 collected)" and "62 passed, 2 skipped".
12. Paper text contains no finding IDs, SHAs, model or seat names, or "M24". Use "three blind reviewers", "independent reviewer probe" and "pinned commit (hash withheld for review)".
13. No Carbon-audit error (warning item 7) and no time-of-flight Long/Short claim appears.
14. Seat scores are always A/B/C in the fixed order and called judgements.
15. The gait half-step clamp and the stride-reach hold are never conflated.
16. No absolute or home-directory paths, and no portal or organisation name, anywhere in the paper, figures, sidecars or BibTeX.
17. Citations:
    - Use existing keys: `katz2019minicheetah`, `grimminger2020solo`, `kau2019stanforddoggo`, `todorov2012mujoco`, `claessen2000quickcheck`, `basiri2016chaos`, `mckeeman1998differential`, `jia2011mutation`, `afzal2020challenges`, `timperley2018crashing`, `luckcuck2019formal`.
    - The literature agent must add, without inventing DOIs: RFC 6455, RFC 1055, Davis et al. (CAN schedulability, 2007), Harel (statecharts), Lamport (clocks), Leveson, Bledt et al., Koopman and Chakravarty (CRC), Peterson and Brown (CRC), Miller et al. 1990 (fuzz), DeMillo et al. 1978 (mutation), Hughes 2016, Hwangbo et al., Tan et al., Raibert, and the ODrive, NXP and Bosch vendor documents.
    - Do not cite `serebryany2012asan`: no sanitizer is used here.

## 5. Build order

| Step | Job | Output |
|---|---|---|
| 1 | Plotting job: transcribe this plan's anchored values into frozen CSV (fig02, fig07, fig08, fig09, fig12, T1–T9) | `figures/data/*.csv` |
| 2 | Lane A: gate re-runs at the final pin (build before `--check`), Node re-run log for fig08 | `figures/data/gates_*.log` |
| 3 | Lane A: fig01(a) line art at the pin | `figures/data/fig01_*.svg` |
| 4 | Lane A (optional): fig06 replay with equality gate; fig08 per-cell log; fig10 fresh run (+ mass override) | `figures/data/fig06_*.csv`, `fig08_*.csv`, `fig10_*.csv`, sidecars |
| 5 | Diagram job: fig01(b), fig03, fig04, fig05, fig11 | PDFs and sidecars |
| 6 | Plotting job: fig02, fig07, fig08, fig09, fig12 (and fig06, fig10 if step 4 ran) | PDFs and sidecars |
| 7 | Evidence agent: T6 from sidecars, then a prose cross-check | `tables/T6_evidence_ledger.tex` |
| 8 | Writing agents (Lane B): prose, captions and tables from steps 1–7 | `sections/*.tex` |
