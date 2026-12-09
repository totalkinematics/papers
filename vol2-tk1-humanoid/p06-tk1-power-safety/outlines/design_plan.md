# P06 design plan: Fail-Closed Humanoid Power, Actuation, and Safety Supervision

This plan pairs with `outline_opus.json` in the same directory. It covers figures and tables only: how each one looks, what data it uses, who builds it, and what its caption may claim. The base visual system is Section 1 of the P05 plan (`../../p05-tk1-cad-vdi2230/outlines/design_plan.md`). Section 1 here lists only what P06 adds or uses differently, so the two papers read as a pair.

**What the figures argue.** The thesis is obligation conservation: no event, including an ambiguous reply attribution, may discharge a key-cycle obligation or a read-back warning without evidence.
- fig01 and fig02 set up the designed hardware and the board protocol.
- fig03 shows where obligations live in the monitor.
- fig04 is the key figure: the committed tests that keep an obligation and the reviewer traces that lose one.
- fig05 and fig08 cover the other two blocking mechanisms: source refusal and the persisted key-cycle record.
- fig06 places the monitor among every other protection on the robot.
- fig07, fig09 and fig10 show why large seed counts and passing gates did not see the loss.

**Evidence pin.**
- Primary: `14990fa59d98bf824002a00e6d40039211186d16`, branch `audit20261207/tk1-power-bom-docs-r22` (R22).
- Older code: `eaddb6e16d3379903a8d4f2dd786ea3bc3a9c50d` (R21) and `f493f1b9287daa868661fd1c1d3e9565af401065` (R20). Base: `167fc7ea797dfa9ff0da4bd24c9c9eb73943a87b`.
- Range 167fc7e..14990fa: 66 commits, 0 merges, 54 files, +19,438 / −3,898 lines (git count, author-check). Carbon's R22 header says 59 commits; use the git count.
- Between eaddb6e and 14990fa only `lowlevel/powerboard.py` (+68 / −47) and `tests/test_powerboard_clamp.py` (+449 / −19) change.
- Anchors default to 14990fa. The suffix `@eaddb6e` or `@f493f1b` marks older code. Council reports are cited by bare file name and line.
- Before any figure is built, re-pin to the latest audited SHA whose council has completed (R23 only after its council completes), and refresh every value tagged *committed-test*, *reviewer-gate* or *reviewer-probe*.

**Council status at plan time.**
- R22 at 14990fa: Opus 9, Carbon 8, Neon 8. All three are NEEDS_WORK.
- Open in all three seats: the [T,F] queue loss (CARBON-R22-1 major, NEON-R22-1 major, OPUS-R22-1 minor).
- Also open:
  - NEON-R22-2 / CARBON-R22-2 (minor): the hover-timeout message mislabels its cause.
  - OPUS-R22-2 (minor): per-frame out-of-range arming is untested.
  - OPUS-R22-3, OPUS-R22-4 and OPUS-R22-5 (improvements).
- Three fixes are proposed (Carbon `loss_sensitive`, Opus `ambiguous`, Neon's promotion). None is committed.
- R21 at eaddb6e: Opus 9 NEEDS_WORK, Carbon 10 PASS with no findings, Neon 8 NEEDS_WORK (NEON-R21-1 major).
- Across R1–R22, only R3 has every seat at 10.

> [!IMPORTANT]
> **Hardware honesty applies to every figure.** No tk1 hardware has been ordered, printed, machined, wired, assembled or energised. The power board, fuses, timer relay, thermal cutoffs, dump resistor, packs and LRS-600-48 exist only as BOM lines, datasheet values, a vendor-manual protocol and code. None of the bench checks in `docs/build.md` (C1 onward) has been run. Every trace is a test input or a simulated clock value, and every caption must say which.

---

## 1. Visual system: P06 deltas

Everything in P05 §1 applies unchanged: palette, typography, line weights, page geometry, export and provenance rules, lanes, and smell rules. This section adds only what P06 needs.

### 1.1 Palette use in P06

| Hue | P06 use | Never used for |
|---|---|---|
| Ink `#1A1A1A` | Diagrams, text, reviewer-gate diamonds, every fig10 seat line | Outcomes |
| Grey 1 `#6B6B6B` | Inactive states, "reported only" cells (board FAULTS bits), group rules | Current findings |
| Grey 2 `#BFBFBF` | Ghosts of older code (`@eaddb6e`, `@f493f1b`), 12% timeout bars | Current code |
| Blue `#0072B2` | Host → board frames (READ_PARAM, WRITE_PARAM, CONTROL, QUERY, AUTO_REPORT); T chips at 45% | Replies |
| Orange `#E69F00` | Board → host replies, read-back values, STATUS frames | Requests |
| Vermillion `#D55E00` | Trip thresholds, latched-off states, ENOBUFS, brownouts, silent-loss outcomes, blocking-latch borders | Emphasis or decoration |
| Bluish green `#009E73` | Fail-closed outcomes, "0 violations", passing gates, the fig10 PASS line | A probe result drawn as committed |
| Reddish purple `#CC79A7` | Open findings, reviewer probes, owner decisions; hollow ▲ only | Fills, lines, runs of text |
| Sky blue `#56B4E9` | The advisory latch L3 (`readback_lost`) and its fig06 cell | Blocking states |

Tints follow P05: 12% alpha for bands and bars behind data, 45% for secondary fills. No yellow.

### 1.2 Markers and number styles

| Meaning | Mark |
|---|---|
| Committed test (replayed or cited) | ● filled circle in the outcome hue |
| Reviewer gate | ◆ filled diamond, ink |
| Reviewer probe, open finding, or owner decision | ▲ hollow triangle, reddish purple |
| Older or addressed | the same mark in Grey 2, with `@sha` |
| Author-check number | *italic* in figures; letter A in tables |
| Open review finding in a table row | † plus a table note naming it |
| fig10 seats only | Opus solid line with ●, Carbon dashed with ■, Neon dotted with ▲; all filled, all ink |

- **The square.** The filled square appears only for the Carbon seat in fig10, matching P05 fig10. P05 reserves the square for countersunk heads, so P06 uses it nowhere else.
- **The fig10 triangle** is always filled ink, so it never reads as a hollow purple probe marker.
- **Outcomes** are always hue plus words: "0 violations" or "fail-closed" in bluish green, "n failing" or "silent loss" in vermillion. Never a bare coloured dot.

### 1.3 Page geometry

Add one row to P05 §1.4: **3:2** is 4.58 in tall at 6.875 in (CVPR) and 3.67 in tall at 5.5 in (ICLR). Only fig04 uses it.

| Figure | Ratio | CVPR | ICLR |
|---|---|---|---|
| fig01, fig08 | 21:9 | 6.875 × 2.95 in | 5.5 × 2.36 in |
| fig02, fig03, fig05, fig06, fig07, fig10 | 16:9 | 6.875 × 3.87 in | 5.5 × 3.09 in |
| fig04 | 3:2 | 6.875 × 4.58 in | 5.5 × 3.67 in |
| fig09 | 4:3 | 3.25 × 2.44 in (single column) | 3.3 × 2.48 in (0.6 text width) |

As in P05, each script builds both sizes from one `make(fig, width_in)` and lays out again at each width.

### 1.4 State-diagram conventions (fig03, fig08)

- **Boxes.** Square corners, 0.5 pt ink. No rounded cards.
- **Pending fill.** 12% vermillion on states in which `board_block` refuses: S3, S4, S5 and S7, and S6 only while a written entry remains in a queue (`setup_pending`, `lowlevel/powerboard.py:1720-1738`, returns non-null only for queues holding a written entry).
- **Latch borders.** Blocking latches L1, L2 and L4: a vermillion double border (two 0.5 pt strokes, 1 pt apart). Advisory L3: a sky-blue dashed border.
- **Arrows.** Small filled heads (3 pt). An edge label is its id plus a guard of at most 18 characters, at 7 pt. The ICLR build prints ids only, and the guards move to Table A1.
- **Ghosts.** Behaviour the R22 commit replaced is drawn as Grey 2 dashed edges labelled `@eaddb6e`.
- **Layout file.** Coordinates are frozen in `figures/data/fig03_layout.json`, so the CVPR and ICLR builds share one topology.

### 1.5 Timing-lane glyphs (fig04)

| Element | Glyph |
|---|---|
| READ_PARAM | Short blue up-tick (40% of lane height), label "R 0x8001" |
| WRITE_PARAM | Tall blue up-tick (70%), label "W 0x8001 = 20 A" |
| Reply | Orange down-tick with its value, e.g. "20.0 A" |
| Pending read | Grey 2 bar at 12%, as long as READ_REPLY_TIMEOUT (1.0 s; 2.0 s where a test patches it) |
| Queue chip, written | "T", 45% blue fill |
| Queue chip, not written | "F", hollow with a blue outline |
| Pop | 0.4 pt orange leader from the reply to the chip it pops, always the oldest |
| Discarded reply | The popped chip struck through, label "discarded" |
| ENOBUFS | Vermillion × on the write tick, label "ENOBUFS" |
| Brownout | Vermillion dash-dot vertical rule, label "brownout: board at 60.0 V / 80.0 A" |
| End state | A chip at the lane's right edge, in words and the outcome hue |

Chips sit above the lane, oldest on the left, redrawn at each event that changes the queue. Each chip carries its entry index (E0, E1) as a 6.5 pt subscript.

### 1.6 Who builds what

- **Lane A** (a clean clone at the pinned SHA, outside every robot worktree): only the fig05 replay. It imports the monitor and the committed tests, so it is not a writing-agent job. It writes only `figures/data/fig05_traces.csv`, `figures/data/fig05_events.json` and the fig05 sidecar.
- **Evidence agent** (read-only on the repository): types the frozen inputs for every other figure, each value with its anchor and label. This covers `fig04_lanes.json`, `fig03_layout.json`, `fig06_cells.json`, the fig07 CSVs, `fig09_gates.csv` and `fig10_scores.csv`.
  - Committed-test events in fig04 may later be confirmed by a Lane A replay.
  - Probe events come from report text only, because the probe scripts are not in the repository.
- **Diagram job:** fig01, fig02, fig03, fig04, fig06 and fig08 (matplotlib patches or TikZ, compiled in the figure-build step only).
- **Plotting job:** fig05 (from the Lane A data), fig07, fig09 and fig10.
- **Writing agents** (Lane B) never run figure scripts, tests or replays. They consume PDFs and sidecars.

### 1.7 Extra smell rules for P06

- No traffic-light status dots. No shield, padlock, lightning-bolt, battery or thermometer icons. Use plain schematic symbols only: fuse rectangle, resistor, relay coil, normally closed contact.
- No pulse, heartbeat or "live" ornaments on watchdog cells.
- No hue per reviewer seat. Seats differ by marker and dash.
- Never draw a probe as committed. Probe lanes and probe rows are hollow and say "reviewer probe".
- Never plot an out-of-range frame at 0 V on a voltage axis. It goes on its own strip.
- Never label a seed or tick axis "coverage".
- No "validated", "proven", "guaranteed" or "safe" as a claim inside a figure. Quoted code text is the one exception, and it stays in quotation marks.

### 1.8 Terminology on figures

- **Two C-series.** Bench checks (C1, C2, C7, C8, C9 in `docs/build.md`) and the items of the 2026-12-02 Neon review (C5, C7) share letters. Always qualify them: "bench check C2", "owner decision (Neon review C7)".
- **S and L labels** are the author's, not code identifiers. fig03's caption says so.
- **FIFO** means `Monitor._reads` (`lowlevel/powerboard.py:1653`): one deque of `_PendingRead` per parameter. It never means SCHED_FIFO.
- **[T,F]** is one parameter's queue, oldest first. T: the write left the socket. F: it did not.
- **Factory discharge default.** 58 V (`tests/test_powerboard_clamp.py:259-299`, `docs/build.md:792`) against 60.0 V (code comments at `lowlevel/powerboard.py:2233` and `:2287`, test V1B, reviewer probes). This is unresolved. Any figure that prints the factory clamp shows its source beside the number.

---

## 2. Figure build specs

### fig01: Power and stop architecture (`fig01_power_architecture`, 21:9, full width, top of page 2)

**Purpose.** Show the designed topology before any behaviour. Two sources must never meet, one board has a single total trip over four branches, and two stop paths act through different routes. The figure also introduces the colour code: blue for host-to-board traffic, vermillion for trips.

**Layout.** Three zones, left to right, at about 30 / 40 / 30% of the width.
- **Left: sources.**
  - 12S pack → XT90-S loop key (breaks + only) → 50 A MAXI fuse.
  - LRS-600-48 bench supply → the tether's 20 A MINI fuse.
  - Between them, a vertical Grey 1 bar labelled "never connected together" (`docs/build.md:977`).
- **Centre: the power board** (V1.3, the revision held in `cad/vendor`).
  - Four actuator branch outputs under one bracket: "one total trip: 20 A stand, 40 A legs or wheels (factory 80 A)".
  - The HS100 10 Ω dump resistor on the discharge terminals, through a 3 A fuse.
  - The e-stop terminal, and the host on `can4` (blue link).
  - The RSDW60G-12 servo converter teed off on the board side of the key through a 5 A MINI. A ▲ on this fuse reads "owner decision (Neon review C5): breaks 1 kA against a prospective 1.1–1.9 kA; strict xfail".
- **Right: the stop layer, in two lanes.**
  - Hardware lane: e-stop NC 2, cutoff 2 and the RC relay in series → FRM01 timer relay (function 10, T1 = 0.3 s) → board e-stop.
  - Software lane: e-stop NC 1 on bridge GPIO 4, cutoff 1 on GPIO 6 and RC channel 5 on GPIO 5 → SafeRobot → damp, then motor power off.
  - A ▲ bracket joins the two cutoffs: "same 100 °C part: either may open first (owner decision, Neon review C7)" (`docs/build.md:680-683`).
- **Inset (bottom right, about 22% of the width): dump bands.** One axis, 49–58 V, with two bars:
  - pack band 52.4–56.4 V;
  - bench band 50.0–54.0 V.

  Draw a vermillion dashed rule at 55.2 V, "LRS-600-48 lowest overvoltage trip", and thin ink ticks at the full-charge levels 48.0 V and 50.4 V. Annotate the two failures the tether rule prevents (`docs/build.md:1000-1003`): a pack clamp on the tether starts dumping at *56.4 V*, above the 55.2 V trip; a bench clamp on a pack stops dumping at *50.0 V*, below the 50.4 V resting pack, so a dump that started would not end. Band ends are author-check values (FULL_CHARGE plus DUMP_START and DUMP_STOP, `lowlevel/powerboard.py:76-81`), recomputed by the script and set in italics.

**Data.** `figures/data/fig01_parts.json`, typed by the evidence agent: every part, rating and connection, each with its anchor.
- `docs/bom.md:55-72`
- `docs/build.md:485`, `:666-683`, `:759`, `:772-773`, `:977`, `:998-1007`
- `docs/harness.md:78-95`
- `lowlevel/powerboard.py:31-32`, `:76-89`
- `lowlevel/safety.py:81-90`

**Encoding.**
- Schematic symbols in ink at 0.75 pt. Stop wiring in ink. The CAN link in blue.
- Trip values in vermillion text.
- Dump bars in Grey 1 at 45%.
- No fills on the schematic itself.

**Overlays.**
- A callout beside the branch bracket quotes the rationale for lowering the trip: "a trunk shorting through 1 ohm at a joint draws 48 A: under that trip and under the 50 A pack fuse" (`lowlevel/safety.py:87-88`; `docs/build.md:728-730` adds "2.3 kW at the fault, and nothing opens").
- The 5 A MINI and cutoff-pair ▲ markers described above. These are the only ▲ on the plate.

**Caption draft.**
> **Figure 1.** The tk1 power and stop architecture as designed. The pack and the bench supply reach the power board through separate fused paths and are never connected together. One total overcurrent trip covers all four actuator branches; it is set to 20 A on the stand and 40 A on legs or wheels instead of the factory 80 A. A software path damps the robot and then cuts motor power; a hardware path opens the board's e-stop through a 0.3 s timer relay. Inset: each source's dump band against the bench supply's lowest overvoltage trip, which is why the clamp must follow the source. Hollow triangles mark open owner decisions. *This is a design diagram drawn from the BOM, wiring documents and code at commit 14990fa; no part has been ordered, wired or energised.*

**Acceptance checks.**
- Every part label matches a BOM line, and every number on the plate has a sidecar row.
- The two sources share no node anywhere in the drawing.
- The dump-band ends are recomputed and printed in italics; 55.2 V carries its docstring label.
- No battery, lightning or shield icons.

---

### fig02: CAN frame layout (`fig02_can_frame_layout`, 16:9, full width, Section 3)

**Purpose.** Show what the host can and cannot learn from the board's protocol. Above all, show that replies carry no sequence number, which is the root of the read-back attribution problem in fig04.

**Layout.** Three panels: (a) top left, about 40% of the width; (b) top right, about 60%; (c) full width along the bottom, about 45% of the height.

- **(a) Arbitration ID and frame types.** Draw a 29-bit extended-ID ruler with three rows:
  - host frames: `(type << 24) | target` (`lowlevel/powerboard.py:181-182`);
  - replies: `(7 << 24) | (0xAA << 8) | 0xFD` (`:252`);
  - STATUS: type 3, with total current in ID bits 8–23 in hundredths of an ampere (`:2327-2340`).

  Bits no parser reads stay blank in Grey 2. Beside the ruler, list the eight types (`:131-139`): 1 CONTROL, 2 QUERY, 3 STATUS, 4 BRANCH_CURRENTS, 5 VERSION, 6 AUTO_REPORT, 7 READ_PARAM, 8 WRITE_PARAM. Colour each by direction: host → board in blue, board → host in orange. Types 4 and 5 are Grey 2 with "enum only, no parser".
- **(b) Payloads.** Four 8-byte rows; every frame is padded to 8 bytes (`:181-182`).

  | Frame | Bytes | Anchor |
  |---|---|---|
  | READ_PARAM | 0–1 register (`<H`); 2–7 padding | `:224-225` |
  | WRITE_PARAM | 0–1 register; 2–3 padding (`<H2x`); 4–7 value, `<f` for 0x8001, 0x8003 and 0x8004, else `<I` | `:212`, `:216-221` |
  | Reply (type 7) | 0–1 register; value from byte 4. An ID whose low byte is 0xAA is the host's own frame echoed back, and is rejected | `:255-268`, `:262-263` |
  | CONTROL (type 1) | 0 12 V rail, 1 motor power, 2 24 V rail, 3 restart, 4 clear faults; 0xA1 on, 0xA0 off | `:34`, `:194-197` |

  - **Register legend:**
    - 0x6004: remote control; 1 disables the RF remote.
    - 0x6006: power ID.
    - 0x8001: overcurrent trip; accepted range 10.0–80.0 A (`:242`).
    - 0x8003: discharge voltage.
    - 0x8004: report interval.
  - **Callout box (ink, 0.5 pt):** "No sequence ID: a reply can only be matched to the oldest outstanding read of its register."
  - **Burst strips.** Under the callout, two strips of blue blocks:
    - the six-frame re-setup burst: R 0x8003, R 0x8001, W 0x8003, W 0x8001, W 0x6004 = 1, AUTO_REPORT on (`:2289-2296` with `:351-362`);
    - the four-frame baseline burst: R 0x8001, W 0x8001, W 0x6004 = 1, AUTO_REPORT on (`:2248-2254`).
  - **CONTROL note.** Quote the docstring at `:192` verbatim: "Byte 3 restarts the board, byte 4 clears its faults. Which of them ends a latched stop is learnt at C1." Mark C1 as a bench check.
- **(c) STATUS data bytes** (`:2327-2340`):
  - 0–1: battery voltage;
  - 2–3: motor-bus voltage, both in hundredths of a volt, in the order VOLTS_ORDER sets;
  - 4: temperature;
  - 5–7: fault bits, little-endian. Bits 0–14 are FAULTS (`:152-168`; bit 1 power-chip overtemperature, bit 2 board overtemperature); bit 22 is motor power on.

  Draw the battery field twice, low byte first and high byte first. The inset computes the decodes below (author-check, italics). Add a callout: "bench check C2 settles the byte order from C1's raw log" (`docs/build.md:793`).

  | True voltage | Raw | Bytes, low first | Read high first | Decoded | 15–70 V guard |
  |---|---|---|---|---|---|
  | 48.00 V | 4800 = 0x12C0 | `c0 12` | 0xC012 = 49,170 | 491.70 V | rejected |
  | 38.60 V | 3860 = 0x0F14 | `14 0f` | 0x140F = 5,135 | 51.35 V | accepted |

  The first row agrees with the code's own note at `:45`: "With the wrong VOLTS_ORDER, 48.0 V reads 491.7 V."

**Data.** `figures/data/fig02_protocol.json`, typed by the evidence agent from `lowlevel/powerboard.py` at the pin. It covers:
- IDs at `:31-32`;
- VOLTS_ORDER and VOLTS_RANGE at `:35-45`;
- types and registers at `:131-149`;
- FAULTS at `:152-168`;
- builders at `:181-225`;
- the reply decode at `:252-268`;
- the status parse at `:2327-2340`;
- `_setup_frames` at `:351-362`;
- the range guard at `lowlevel/safety.py:67-75`.

**Encoding.** Byte cells are 0.5 pt ink boxes. A field is outlined, never filled, in its direction hue: blue for request fields, orange for reply and STATUS fields. Hex appears in the sans face with a tabular-figure feature, never as a monospace eyebrow.

**Overlays.**
- The factory-default flag beside 0x8003: "factory default 58 V (tests, `docs/build.md:792`) or 60.0 V (code comments, V1B, probes): unresolved".
- No ▲ on this figure: no open finding concerns the frame format.

**Caption draft.**
> **Figure 2.** The power board's CAN protocol as implemented from the vendor manual. (a) Frame types by direction; types 4 and 5 are listed in the code but never parsed. (b) Parameter read and write payloads. A reply carries its register but no sequence number, so the host can match it only to the oldest outstanding read. (c) The status frame, with the battery-voltage field in both candidate byte orders. In the wrong order a true 48.0 V decodes to 491.70 V and is rejected, but a true 38.60 V decodes to 51.35 V and is accepted. The code records the history: "The parser used to try both orders and keep whichever gave 15 to 70 V. Every voltage the bench supply makes parses right in both, so nothing showed the guess was wrong, and on a pack a high-first board would have misread sixteen narrow bands: 38.6 V read as 41 to 69 V, which clears the battery cut latch (Fable R4 R4-PW-3)." *Byte order, reply ordering and timing are unmeasured until bench checks C1 and C2; no board has been powered.*

The build copies the quoted sentences from `lowlevel/powerboard.py:36-43` at the pin rather than retyping them, and records the SHA-256 of those lines in the sidecar. Prose never re-derives the band count.

**Acceptance checks.**
- Every byte offset matches its cited builder or parser line.
- The decode table is computed by the script (integer → bytes → swapped → ÷ 100) and printed in italics.
- Types 4 and 5 are grey and say "enum only, no parser".
- The 58 V / 60.0 V flag appears wherever a factory clamp is printed.

---

### fig03: Monitor state machine (`fig03_monitor_state_machine`, 16:9, full width, Section 4)

**Purpose.** Show what the host believes about the board at each moment, which events change that belief, and what clears each latch. Obligations live here.

**Layout.**
- **Main region (about 75% of the width).** States on three rows:
  - top row (normal running): S0 ↔ S1 and S0 ↔ S2;
  - middle row (setup): S3 → S4 → S5 → S6, where the S4 composite box holds S4a plus two thin flag strips, S4b and S4c, which are orthogonal to each other;
  - bottom row: S7 under S5.
- **Bus-style edges.** E4 ("any → S2") and E7 ("any → S3") run as a single labelled bus along the top edge instead of one arrow per state.
- **Right column (about 25%).** Latches L1–L4 stacked. Each has a short exit arrow labelled with its clearing action.
- **Starting layout** (frozen in `figures/data/fig03_layout.json`, as fractions of the panel):
  - state columns at x = 0.06, 0.22, 0.38, 0.54, 0.70;
  - latches at x = 0.88;
  - rows at y = 0.80, 0.50, 0.20.

**States** (author labels; anchors in `lowlevel/powerboard.py`):

| State | Meaning | Code |
|---|---|---|
| S0 | Steady: set up, nothing pending | `poll` `:1876-2155` |
| S1 | Verify read in flight; non-blocking, every VERIFY_EVERY = 10.0 s | `:2100-2109` |
| S2 | Querying a quiet board, at most every QUERY_EVERY = 1.0 s | `:2110-2118` |
| S3 | Setup owed after a restart or a silence | `:1887-1914` |
| S4 | Bench source not yet confirmed (composite) | `:2037-2099` |
| S4a | Confirmation window open | `:2037-2078`, `:1813-1824` |
| S4b | Flag: bench baseline sent | `:2091-2099`, `:2241-2266` |
| S4c | Flag: hover watch armed | `:1979-1983`, `:2011-2012` |
| S5 | Re-setup burst in flight | `:2082-2090`, `:2268-2306` |
| S6 | Awaiting pre-write read-back | `:2177-2227` |
| S7 | BusError retry, every QUERY_EVERY | `:2297-2306`, `:2255-2263` |

**Latches.**

| Latch | Meaning | Blocks? | Set by | Clears when | Code |
|---|---|---|---|---|---|
| L1 | Source refused: 50.4 V clamp written plus `setup_error` | Yes, through `setup_error` | E11b, E11c, E11d | A silence restart re-runs the source check | `:1887-1895` (clear at `:1891`) |
| L2 | `key_cycle_owed` | Yes | E17 | `acknowledge_key_cycle`: power-key-cycled with a changed boot ID, or a `--wait-cycle` witness | `:1192-1309`, `:948-1037` |
| L3 | `readback_lost` | No (advisory) | E18 | Daemon restart | `:1692-1718`; `docs/build.md:1037-1043` |
| L4 | Persist error | Yes, through `setup_error` | E19 | No reset in code; only a daemon restart initialises it again | `:2157-2169`, `:1682` |

`board_block` returns `setup_error`, which already includes `setup_pending`, or else `key_cycle_owed` (`lowlevel/safety.py:826-833`). The L4 box quotes the start of its operator message: "could not persist … shut the PC down and pull the XT90-S key for 5 s" (`:2165`).

**Edges.** This table becomes Appendix Table A1. Guards are at most 18 characters.

| Edge | From → to | Guard on figure | Condition and code | Marker |
|---|---|---|---|---|
| E0 | start → S3 (else S0) | no configure reply | configure's reads unanswered; the first report owes setup and read-back (`:1686-1689`, `:1887`) | |
| E1 | S0 → S1 | every 10.0 s | no setup owed, no reads queued, contact within silence (`:2100-2109`) | |
| E2 | S1 → S0 | read matches | verify read agrees (`:2209-2213`, `:2227`) | |
| E3 | S1 → S3 | read differs | mismatch sets setup owed and restart detected; the read value is discarded (`:2214-2226`) | ▲ OPUS-R22-5 |
| E4 | any → S2 | board quiet | no contact for `query_after`, at most every QUERY_EVERY (`:2110-2118`) | |
| E5 | S2 → S0 | reply, no restart | `:1906-1908` | |
| E6 | S2 → S3 | restart detected | `:1909-1914` | |
| E7 | any → S3 | gap > silence | silence restart; clears L1 (`:1887-1905`) | |
| E8 | S3 → S4 | source = bench | bench source selected; confirmation required before 48.0 V (`:2037-2078`, `:1813-1824`) | |
| E9 | S4a → S4b | baseline sent | `:2091-2099`, `:2241-2266` | |
| E10 | S4 → S5 | bench confirmed | `:1821-1824`, `:2083-2090` | |
| E11a | S4a → S4c | out-of-range frame | per-frame arming (`:1979-1983`, `:2011-2012`) | ▲ OPUS-R22-2 |
| E11b | S4 → L1 | out of range 0.8 s | `:1984-1993`, `:2007-2010` | |
| E11c | S4c → L1 | hover 2.4 s | BENCH_CONFIRM_TIMEOUT (`:1994-1995`, `:1800-1811`, `:1855-1874`) | ▲ NEON-R22-2 / CARBON-R22-2; ghost OPUS-R21-2 |
| E11d | any bench state → L1 | high 1.6 of 3.2 s | sustained overvoltage (`:1984-1986`, `:1790-1798`, `:1838-1853`) | |
| E12 | S3 → S5 | source = pack | `:2082-2090` | |
| E13 | S5 → S6 | burst sent | `:2289-2296` | |
| E14 | S5 → S7; S4b → S7 | BusError | `:2297-2306`; `:2255-2263`. A write that fails after its read leaves F behind an earlier T: [T,F] starts here | |
| E15 | S7 → S3 or S4 | retry due | `:2088`, `:2097` | |
| E16 | S6 → S0 | read-back matches | pop oldest, compare written targets (`:2177-2208`) | ▲ [T,F] (all three seats) |
| E17 | S6 → L2 | read-back differs | `:2193-2207` → `_persist_record` `:2157-2163` | ▲ OPUS-R22-3 |
| E18 | S6 → L3 | written read lost | a written entry expires unanswered (`:1701-1718` → `:1692-1699`); F entries expire silently | ▲ [T,F] (all three seats) |
| E19 | L2 → L4 | persist fails | OSError while recording (`:2164-2169`) | |
| L2 exit | L2 → S0 | boot ID changed / 5 s silence seen | `:1192-1309`; `:948-1037` | ▲ OPUS-R22-4 |
| Ghost | S6 → L3 @eaddb6e | expired by a query | `setup_pending` expired read-backs before the bus drained (OPUS-R21-1) | Grey 2 |
| Ghost | S5 @eaddb6e | read skipped | `if param in self._reads: return` (`:2214-2215@eaddb6e`; NEON-R21-1) | Grey 2 |

**Encoding.**
- Fills, borders and arrows follow §1.4.
- Guards are set at 7 pt, ids at 7 pt bold.
- Finding ids next to each ▲ are 7 pt reddish purple. This is the only purple text in the paper, and it is limited to finding ids.

**Overlays.** A two-line key in the lower right corner: "double border: blocks stand, walk and set_arms (`board_block`)" and "dashed: advisory, never blocks". Everything else is labelled directly.

**Caption draft.**
> **Figure 3.** The power monitor's state machine at commit 14990fa, as read from the code by the author. States S0–S7 describe what the host believes about the board; latches L1–L4 hold refusals and obligations. Double borders mark latches that block stand, walk and set_arms; the dashed latch is advisory and never blocks. Hollow triangles mark edges with open review findings, including the [T,F] queue loss on E16 and E18 that all three reviewers reported. Grey dashed edges show R21 behaviour that the R22 commit replaced. Guards are abbreviated; Appendix Table A1 lists every edge with its code lines. *State and latch labels are the author's, not code identifiers; nothing here has run against a power board.*

**Acceptance checks.**
- Every drawn edge has an A1 row with a line range at 14990fa (or a ghost suffix), and every A1 row is drawn.
- Every guard is 18 characters or fewer; the ICLR build prints ids only.
- Exactly three latches have double borders (L1, L2, L4); L3 is sky blue and dashed.
- No ▲ appears without a report line in the sidecar.
- Both widths read the same `fig03_layout.json`.

---

### fig04: Pre-write read-back timing (`fig04_prewrite_readback_timing`, 3:2, full width, Section 5, key figure)

**Purpose.** On one clock, show how the per-parameter queue attributes replies by arrival order. Show the committed tests that pin it and the reviewer traces in which an obligation is lost. A reader should be able to point at the exact reply that discharges an obligation without evidence.

**Layout.**
- **x axis.** Seconds after each lane's first pre-write read, from −0.1 to +2.2. Absolute simulated times appear as 6.5 pt labels at each event.
- **Lanes.** Seven, top to bottom; lane (d) carries a sub-lane (d′):
  - (a) the nominal burst;
  - (b) the R21 skip ghost;
  - (c) V1B;
  - (d) [F,T], with (d′) [T,T] below it;
  - (e) Carbon's [T,F] trace;
  - (e′) Neon's zero-drop reordering;
  - (f) the stall test.

  Lanes (b)–(f) show the 0x8001 queue, except (d′), which is a 0x8003 queue. Lane (a) shows both queues.
- **Rules across all lanes:**
  - +0.8 s, Grey 1, "0.8 s bench regen window";
  - +1.0 s, vermillion dashed, "1.0 s READ_REPLY_TIMEOUT". By design the window sits inside the timeout.
- **Right margin (about 18% of the width).** End-state chips, one per lane.
- **Below the lanes, two boxes:**
  - **Assumption box.** It quotes the in-order comment verbatim (`lowlevel/powerboard.py:2189-2192`): "Evaluate distinct written targets oldest-to-newest (ending on the latest write) so if an earlier `READ_PARAM` was dropped on CAN (where replies carry no sequence ID), any overlapping write whose target differed from `stored` still records `key_cycle_owed` and `state_file` stays aligned with the newest written target."
  - **Candidate-fix box**, titled "proposed, none committed":
    - Carbon's `loss_sensitive` (council-r22-tk1-power-bom-docs-carbon.md:74);
    - Opus's `ambiguous` (council-r22-tk1-power-bom-docs-opus.md:108);
    - Neon's promotion (council-r22-tk1-power-bom-docs-neon.md:65).
- **Chips after a pop.** Draw the remaining chips only where the test or report states them. Otherwise the chip row ends at the pop.

**Lane events.** The evidence agent types these into `figures/data/fig04_lanes.json`. Each event carries its time, frame, queue state, label and anchor. An event whose time the source does not state is marked `schematic` and drawn without a time label.

*(a) Nominal re-setup burst. Untimed; label "order only, no timing claimed".*

| Order | Event | Queues 0x8003 / 0x8001 | Anchor |
|---|---|---|---|
| 1 | R 0x8003 | [F] / – | `_prepare_pre_write_read` `:2229-2239` |
| 2 | R 0x8001 | [F] / [F] | same |
| 3 | W 0x8003 | [T] / [F] | `:2289-2296` |
| 4 | W 0x8001 | [T] / [T] | same |
| 5–6 | W 0x6004 = 1; AUTO_REPORT on | unchanged | same |
| 7 | Replies | each pops its queue's oldest entry and compares the written targets | `:2183-2207` |

*(b) R21 skip ghost, `@eaddb6e`. All Grey 2; label "reconstruction (author-check)". Same inputs as (c).*

| x (s) | Time | Event | Anchor |
|---|---|---|---|
| 0.00 | 10.00 | R 0x8001; W 0x8001 = 20 A | V1B inputs, `tests/test_powerboard_clamp.py:7711-7745` |
| schematic | | Brownout: board at 60.0 V / 80.0 A | `:7727-7728` |
| 0.80 | 10.80 | Re-setup: the pre-write read is skipped because 0x8001 is still pending; W 0x8001 = 20 A overwrites 80 A blind | `lowlevel/powerboard.py:2214-2215@eaddb6e` |
| 0.85 | 10.85 | Reply 20.0 A agrees with the target | |
| end | | No obligation recorded. Neon found blind overwrites in 39/200 BENCH seeds (reviewer probe) | council-r21-tk1-power-bom-docs-neon.md:65 |

The skipped read creates no new entry, so (b) shows a single chip. Optional confirmation: Lane A replays V1B's inputs at eaddb6e and records which assertion fails.

*(c) V1B, committed (`tests/test_powerboard_clamp.py:7711-7745`).*

| x (s) | Time | Event | 0x8001 queue | Anchor |
|---|---|---|---|---|
| 0.00 | 10.00 | R 0x8001 → E0 F; W 0x8001 = 20 A → E0 T. This read's reply is held until 10.85 | [T] | `:7711-7745` |
| schematic | | Brownout: board set to 60.0 V / 80.0 A | | `:7727-7728` |
| 0.80 | 10.80 | Re-setup: R 0x8003; R 0x8001 → E1 F; W 0x8003; W 0x8001 → E1 T. The 0x8001 reply is held until 11.20 | [T, T] | |
| 0.85 | 10.85 | Reply 20.0 A pops E0; the written targets agree | [T] | comment `:7711-7713` |
| 1.00 | 11.00 | E0's timeout would end here, but E0 is gone, so nothing expires | [T] | same |
| 1.20 | 11.20 | Reply 80.0 A pops E1; it differs from 20 A, so `key_cycle_owed` records 80 A | – | |
| end | | `key_cycle_owed` names 80 A and 60.0 V; `readback_lost` none; state file holds clamp and trip; stand blocked | | read times asserted [10.0, 10.8] at `:7737` |

The 0x8003 read-back (60.0 V) appears only in the end chip.

*(d) [F,T], committed (`:7824-7855`). READ_REPLY_TIMEOUT is patched to 2.0 s, so the bars are 2.0 s long and labelled "patched in this test".*

| x (s) | Time | Event | 0x8001 queue | Anchor |
|---|---|---|---|---|
| 0.00 | 5.00 | R 0x8001 (reply dropped) → E0 F; W 0x8001 raises BusError, so E0 stays F | [F] | `:7841` |
| 1.00 | 6.00 | Retry: R 0x8001 → E1 F; W 0x8001 sent → E1 T; `setup_pending` names 0x8001 | [F, T] | `:7846`, `:7848` |
| 1.05 | 6.05 | Reply 80 A pops E0 (F); the written E1 is examined and differs → `key_cycle_owed` 80 A; state file holds the trip | | `:7854` |

*(d′) [T,T], committed (`:7857-7872`). 0x8003 queue, constructed directly by the test. No request ticks; the two chips appear at their `sent_at` times, labelled "constructed".*

| x (s) | Time | Event | 0x8003 queue |
|---|---|---|---|
| 0.00 | 5.00 | E0: wanted 48.0 V, written | [T] |
| 1.00 | 6.00 | E1: wanted 50.4 V, written | [T, T] |
| 1.05 | 6.05 | Reply 48.0 V pops E0; both written targets are evaluated oldest to newest. `key_cycle_owed` names 48.0 V and 50.4 V; the state file's wanted value is 50.4 V | |

*(e) [T,F], Carbon reviewer probe (council-r22-tk1-power-bom-docs-carbon.md:26-34). Hollow chips; label "reviewer probe". Carbon's harness raises ENOBUFS only on the overcurrent write (carbon :57).*

| x (s) | Time | Event | 0x8001 queue |
|---|---|---|---|
| 0.00 | 5.00 | Baseline R 0x8001 (reply dropped) → E0 F; W 0x8001 = 20 A → E0 T. The board held the factory 80 A before this write | [T] |
| 0.80 | 5.80 | Bench confirmation ends. Re-setup: R 0x8003; R 0x8001 → E1 F; W 0x8003 sent; W 0x8001 → ENOBUFS | [T, F] |
| 0.85 | 5.85 | Reply 20.0 A, the answer to the 5.80 read, pops E0 and agrees with 20 A: clean | [F] |
| 1.80 | 6.80 | E1 expires silently, because F entries never raise `readback_lost` (`lowlevel/powerboard.py:1701-1718`). The retry burst reads 20.0 A: clean | – |
| end | | `key_cycle_owed` none, `readback_lost` none, no state file, `board_block` none | |

*(e′) Neon's zero-drop reordering, reviewer probe (council-r22-tk1-power-bom-docs-neon.md:27-65; times as reported at neon :33-45).*

| x (s) | Time | Event | 0x8001 queue |
|---|---|---|---|
| 0.00 | 5.00 | Baseline R 0x8001; W 0x8001 = 20 A → E0 T | [T] |
| 0.80 | 5.80 | Re-setup R 0x8001 → E1 F. ENOBUFS on a 10-frame SocketCAN TX queue, at W 0x8003 or W 0x8001; either leaves the same 0x8001 queue | [T, F] |
| 0.85 | 5.85 | E1's reply, 20.0 A, pops E0: clean | [F] |
| 0.90 | 5.90 | E0's reply, 80.0 A, pops E1 (F). No written entry remains, so the reply is discarded (chip struck through) | – |
| 1.00 | 6.00 | End of E0's timeout bar; nothing fires | |
| end | | Silent loss with no dropped frame. Neon's words: "EVEN WITH ZERO DROPPED FRAMES" | |

*(f) Stall, committed (`:7874-7902`).*

| x (s) | Time | Event | Anchor |
|---|---|---|---|
| 0.00 | 8.50 | Restart; re-setup burst; 0x8003 and 0x8001 entries written | `:7874-7902` |
| 0.10–1.30 | 8.60–9.80 | 13 `board_block` or `report` calls with no poll; replies already waiting on the bus. Drawn as 13 small ink dots | |
| 1.00 | 9.50 | Ghost `@eaddb6e`: a `board_block` call expires the read-backs (OPUS-R21-1) | council-r21-tk1-power-bom-docs-opus.md:49 |
| 1.30 | 9.80 | `poll` drains the replies before any expiry → `key_cycle_owed` 60.0 V and 80 A; `board_block` equals it | `lowlevel/powerboard.py:1721-1725` |

**Encoding.**
- Glyphs follow §1.5.
- Committed lanes (c, d, d′, f) carry a ● at the lane label. Probe and reconstruction lanes (b, e, e′) carry a ▲ or the Grey 2 ghost style, and their chips are hollow.
- End chips are bluish green ("fail-closed: obligation kept") for (c), (d), (d′) and (f), and vermillion ("silent loss") for (e) and (e′). The chip for (b) is Grey 2.

**Overlays.**
- Footnote: Opus's `fifo_probe4` case (c) also loses `key_cycle_owed` and `readback_lost`. Opus fails the first write (0x8003) instead (council-r22-tk1-power-bom-docs-opus.md:55-120).
- ▲ markers sit at the misattributing pop in (e) and (e′) only.

**ICLR fallback.** Move (d′) to the appendix and keep the other lanes at 5.5 × 3.67 in. If the labels still collide, drop the absolute-time labels and keep the relative axis.

**Caption draft.**
> **Figure 4.** The pre-write read-back queue on one simulated clock. Each lane shows one register's queue for one scenario, oldest entry first; T means the write left the socket, F that it did not. Replies carry no sequence number, so each reply pops the oldest entry. Committed tests (c, d, d′, f) show the queue keeping a key-cycle obligation through a delayed reply, a failed write, differing targets and a stalled control loop. Reviewer probes (e, e′) show the open [T,F] case: a write fails after its read is sent, a reply is attributed to the wrong entry, and the obligation disappears with no warning; in (e′) no frame is dropped. Lane (b) reconstructs the R21 behaviour that the queue replaced. *Times are simulated clock values from committed tests and reviewer reports, not bus measurements; no power board has been connected.*

**Acceptance checks.**
- Every event in `fig04_lanes.json` has an anchor (test line, code line or report line) and a provenance label.
- No probe or reconstruction lane uses a ● or a filled chip.
- Every pop leader goes to the oldest chip in its lane.
- The 1.0 s rule is vermillion dashed and the 0.8 s rule grey; lane (d) shows 2.0 s bars marked "patched".
- End chips use words as well as hue.

---

### fig05: Bench confirmation windows (`fig05_bench_confirm_windows`, 16:9, full width, Section 6; Lane A data)

**Purpose.** Show how the monitor tells a bench supply from a pack, using the exact traces committed tests feed it. Show each refusal as the 50.4 V fail-closed clamp, not as a crash or a guess.

**Layout.**
- **Four stacked rows** sharing x = seconds since the row's silence restart, from 0 to 4.0 s. Each row is a voltage panel (y from 47.5 to 51.0 V) above a thin out-of-range strip.
- **Row 2 axis break.** After 4.0 s the hover row breaks to 30 s, labelled "exactly one clamp write (`:6138`)".
- **Rules in every voltage panel:**
  - 48.0 V, bench full charge: thin ink;
  - 48.5 V, BENCH_SETTLED_INPUT: Grey 1 dotted;
  - 49.0 V, BENCH_MAX_INPUT: Grey 1 dashed;
  - 50.4 V, pack full charge: thin ink.

  The supply's 55.2 V lowest trip lies off scale. Mark it with a small vermillion arrow at the top edge: "55.2 V supply lowest trip (off scale)".

**Rows.**

| Row | Test | Input | Asserted outcome | Window drawn |
|---|---|---|---|---|
| 1 Braking bumps | `tests/test_powerboard_clamp.py:6965-6968`; the BumpBoard class is local to the test (`:6980`) | Genuine 48.0 V supply; 50.0 V peaks of length d every p, with d from 0.1 to 0.7 s, p from 0.5 to 3.0 s, d < p | Docstring: "0/46 false latches or 50.4 V writes". The chip prints the drawn pattern's `clamp_writes` list from the replay | Settle-clear at 48.5 V or below (docstring `lowlevel/powerboard.py:1538-1540`) |
| 2 Hover (case V5) | `:6111-6141` | 49.02 V at step 0, then 49.00 ± 0.02 V from Random(42) (`:6113`); 600 steps of 0.05 s from a silence restart at 5.0 | At tick 0: 0x8001 = 20, 0x6004 = 1, auto report (`:6134-6137`). Then `clamp_writes == [50.4]` by 5.0 + 2.4 + 0.15 s (`:6138-6139`), `setup_error` set, stand blocked (`:6140-6141`) | BENCH_CONFIRM_TIMEOUT, 2.4 s |
| 3 Case 3c | `:7150-7165` | 0.0 V and 48.0 V alternating every 0.05 s; 70 steps from 5.0 | `[50.4]` within 2.55 s; `setup_error` contains "intermittently" and not "VOLTS_ORDER" | The window the logged reason names |
| 4 Scenario N | `:7904-7925` | From 10.0, 800 steps of 5 ms; 0.0 V on every 60th tick (0.3 s), else 48.0 V | `[50.4]`; `setup_error` contains "intermittently", "outside 15 to 70 V" and "CAN", not "VOLTS_ORDER"; `board_block == setup_error`. No time bound is asserted | The window the logged reason names |

The other two hover cases go to the sidecar only: L6 (49.3 and 48.8 V alternating every 2 steps) and low-duty (49.1 V every 14th step, else 48.9 V).

**Lane A recipe** (`figures/src/fig05_replay.py`):
1. Make a clean clone at the pinned SHA, outside every robot worktree. Import `lowlevel.powerboard` and the test module read-only through `PYTHONPATH`.
2. BumpBoard is local to its test function, so copy the class verbatim into the replay. Record its line range and the SHA-256 of those lines in the sidecar.
3. Rebuild each row's input from the test's own parameters. Introduce no new randomness: use Random(42) exactly as at `:6113`.
4. Re-assert every source assertion listed in the table. On any mismatch, exit non-zero and write nothing.
5. Match the logged `setup_error` against the message templates at their anchors:
   - hover timeout: `:1800-1811`;
   - sustained overvoltage: `:1838-1853`;
   - out of range: `:1984-1993` and `:2007-2010`.

   Emit the matched template and its window. If no template matches, exit non-zero.
6. For the braking row, run all 46 patterns and confirm 0/46. Choose the drawn pattern by largest d/p, and record the rule and the chosen (d, p).
7. Write two files:
   - `figures/data/fig05_traces.csv`: row, t_s, volts, in_range;
   - `figures/data/fig05_events.json`: clamp writes with times, the `setup_error` text, `board_block`, the matched template and its window.

**Encoding.**
- Traces are 1.0 pt ink.
- Out-of-range frames are vermillion ticks on the strip, labelled once: "0.0 V frame (outside 15–70 V)".
- Windows are 12% Grey 2 spans, each with its name and length. Only the window the logged reason names is shaded.
- A clamp write is a vertical tick: vermillion "50.4 V written" for a refusal, ink for a bench write.
- Outcome chips sit at the right of each row, in bluish green, because each is the asserted fail-closed outcome:
  - "50.4 V written plus setup_error (refused, fail-closed)";
  - for row 1, "no false latch; clamp writes as replayed".

**Overlays.**
- A ▲ "NEON-R22-2 / CARBON-R22-2: message wording under review" beside the logged text, wherever the matched template is the hover-timeout one.
- A margin note "per-frame out-of-range arming (`:1982-1983`) has no committed test (OPUS-R22-2)", placed beside the out-of-range strips and not on a trace.
- A braking-row note quoting the settle rule: a genuine 48.0 V supply returns to 48.5 V or less between bumps, which clears the cumulative high-input record (`:1538-1540`).

**Caption draft.**
> **Figure 5.** Bench-supply confirmation on four committed test inputs. Each row is the bus-voltage sequence a test feeds the monitor after a silence restart, drawn against the bench and pack full-charge levels and the confirmation thresholds. Braking bumps on a genuine 48.0 V supply settle back below 48.5 V and never cause a refusal (0 false latches in 46 patterns). A trace hovering at 49.0 V, alternating out-of-range frames, and periodic out-of-range frames each end in the 50.4 V pack clamp and a logged refusal. Out-of-range frames appear on their own strip, not as 0 V. *Traces are test inputs replayed at commit 14990fa, not measurements of the supply or a pack; a refusal is the code's fail-closed choice, not observed hardware behaviour.*

**Acceptance checks.**
- The replay exits non-zero unless every listed assertion holds; the sidecar records the test file's SHA-256 and line ranges.
- No out-of-range frame appears on a voltage axis.
- Each row shades only the window its logged reason names.
- The hover row's axis break is explicit and carries the "exactly one clamp write" note.
- The braking row states its selection rule and the 0/46 count with the docstring anchor.

---

### fig06: Latch and protection hierarchy (`fig06_latch_hierarchy`, 16:9, full width, Section 8)

**Purpose.** Place the monitor's four latches among every other protection on the robot. For each path, show what trips at each tier, what acts, and what clears it. Three points should read at a glance:
- refusal, damping and the cut are separate tiers with separate clearing actions;
- the protections below the host (board firmware, the devices) are only partly documented;
- the open review findings all sit in the battery column's advisory and refusal tiers, while the owner decisions sit lower down, at the fuses and the cutoff pair.

**Layout.**
- **Grid** (top 78% of the height). A tier-label column at 14% of the width, then three path columns of about 28.6% each, named as in the outline: thermal; battery and power; watchdog and timing.
- **Rows**, as fractions of the grid height:

  | Row | Height | Holds |
  |---|---|---|
  | Advisory band | 8% | `readback_lost` only |
  | Software refusal | 24% | stand, walk or set_arms refused |
  | Software damp | 16% | the supervisor damps |
  | Software cut | 12% | motor power switched off at the board |
  | Board firmware | 14% | FAULTS bits, the total branch trip, the dump, the board's own cutoff |
  | Device | 14% | actuator, supply and fuse self-protection |
  | Hardware chain | 12% | one cell spanning all three columns |

- **Refusal strip** (bottom 22%). The 15 checks `SafeRobot.reset` makes, in code order, as small boxes read left to right: two rows (8 + 7) on CVPR, three rows of five on ICLR.
- **Cell text.** "trigger → action" in at most 40 characters, then a "clears:" tag of at most 28 characters. The full wording lives in T2 and `figures/data/fig06_cells.json`.
- **Battery refusal block.** Four refusals share the battery column's refusal row, so it is a 2 × 2 block: ba-r1 top left, ba-r4 (L1) top right, ba-r2 (L2) bottom left, ba-r3 (L4) bottom right. A thin arrow from L2 to L4 labelled "persist fails" repeats fig03's E19. A 6.5 pt note under the block: "L1, L2 and L4 also damp a running robot" (`lowlevel/safety.py:773-776`).
- **Empty cells.** The advisory band holds only ba-a; its thermal and watchdog cells stay empty, with no placeholder text. The watchdog board-firmware cell prints an en dash and "none documented".

**Cells.** Anchors are in `lowlevel/safety.py` unless another file is named. T2 has 20 rows for these 23 cells: T2 rows that span damp and cut feed two cells (th-d2 and th-c; ba-d and ba-c), and the 110 °C row also feeds th-v.

*Thermal.*

| Cell | Tier | Figure text | Clears tag | Anchor | Mark |
|---|---|---|---|---|---|
| th-r | refusal | see strip box 3 (RESISTOR_HOT) | – | `:847-848` | Grey 1 continuation |
| th-d1 | damp | winding > 110 °C → damping latched | stand with no temp fault | `:47-48`, `:398-399`, `:517-522`, `:531-550` | |
| th-d2 | damp | cutoff 1 open 10 packets (50 ms) → damp | cutoff 1 closes; stand | `:111-115`, `:200-205`, `:769-770`, `:847-848` | ▲ bracket to the chain (see Overlays) |
| th-c | cut | still open after 2.0 s → motor power off | cools; power-clear; stand | `:116-123`, `:651-678`; `docs/build.md:671-674` | cut resent every 2.0 s while the board reports power on |
| th-f | board firmware | FAULTS bits 1–2 → reported only | *not documented* | `lowlevel/powerboard.py:152-168`, `:1744`, `:2332-2339`; `sysid/bench.py:653`, `:1397` | Grey 1; bits 1–2 are power-chip and board overtemperature |
| th-v | device | actuator's own fault, 135–145 °C | *not documented* | `:47-48` (docstring) | |

*Battery and power.*

| Cell | Tier | Figure text | Clears tag | Anchor | Mark |
|---|---|---|---|---|---|
| ba-a | advisory | written read-back lost → readback_lost | daemon restart | `lowlevel/powerboard.py:1692-1718`; `docs/build.md:1037-1043` | L3: sky-blue dashed; ▲ [T,F] |
| ba-r1 | refusal | pack < 43.2 V → no new stand or walk | a reading ≥ 43.2 V | `:65-66`, `:588-592` | non-latching |
| ba-r2 | refusal | read-back differs → key_cycle_owed | acknowledge_key_cycle | `lowlevel/powerboard.py:1192-1309`, `:2193-2207`; `:593-594`, `:826-833`; `docs/build.md:1031-1034` | L2: double border; ▲ [T,F]; ▲ OPUS-R22-4 |
| ba-r3 | refusal | persist fails → sticky setup_error | daemon restart (A) | `lowlevel/powerboard.py:2157-2169`, `:1682`, `:1769-1772` | L4: double border |
| ba-r4 | refusal | source refused → 50.4 V + setup_error | silence restart | `lowlevel/powerboard.py:1838-1874`, `:1887-1895`, `:1984-1995` | L1: double border; ▲ NEON-R22-2 / CARBON-R22-2; ▲ OPUS-R22-2 |
| ba-d | damp | pack < 40.8 V → damp | stand at ≥ 43.2 V (A) | `:63-64`, `:380-384`; strip boxes 4 and 9 | |
| ba-c | cut | 60 s under 40.8 V → motor power off | fresh reading ≥ 43.2 V | `:91-99`, `:606-649`; `lowlevel/powerboard.py:89-90` | cut resent every 2.0 s; a rebound does not end the count; power-clear refused below 43.2 V (`:634-635`) |
| ba-f1 | board firmware | total > 20 or 40 A → four branches off | power reapplied | `:81-90` | factory 80 A in Grey 1 |
| ba-f2 | board firmware | bus > clamp + 6 V → dump into 10 Ω | below clamp + 2 V | `lowlevel/powerboard.py:78-81`; `docs/bom.md:57` | |
| ba-f3 | board firmware | pack at 20 V → board's own cutoff | *not documented* | `:91-96` | what it switches is not documented |
| ba-v1 | device | LRS-600-48 trip 55.2–64.8 V → latches | *not documented in code* | `lowlevel/powerboard.py:82-83` | datasheet value, unmeasured |
| ba-v2 | device | short → fuse opens (50, 20, 5, 3 A) | fuse replaced | `docs/bom.md:55`; `docs/harness.md:78-79`; `tests/test_neon_2026_12_hardware_power.py:71-80` | ▲ on the 5 A servo-feed fuse: owner decision (Neon review C5), strict xfail |

*Watchdog and timing.*

| Cell | Tier | Figure text | Clears tag | Anchor | Mark |
|---|---|---|---|---|---|
| wd-r | refusal | see strip boxes 2, 11 and 14 | – | – | Grey 1 continuation |
| wd-d1 | damp | no command for 50 ms → damp | next stand | `:28-29`, `:40-41`, `:385-386`, `:531-550` | feedback and IMU timeouts are also 50 ms |
| wd-d2 | damp | no board report 3.0 s → damp | fresh report; stand | `:71-80`, `:376`, `:552-560`, `:858-860` | query sent at 2.2 s; strip box 11 |
| wd-d3 | damp | gyro stale 3 × 5 ms → bridge silent, damp | bridge back; stand | `:103-110`, `:190-193`, `:597-604`, `:845-846` | strip box 2 |
| wd-c | cut row, labelled "check of the hardware cut" | power on 0.6 s after stop → wiring_fault | daemon restart | `:100-102`, `:299-300`, `:579-580`, `:688-707` | strip box 5; ink bracket to FRM01 |
| wd-f | board firmware | – | – | – | *none documented (author-check)* |
| wd-v | device | actuator watchdog 0x7028 = 100 ms | re-enable on stand | `:30-33`, `:879-925` | strip box 14 |

*Hardware chain (one cell across all three columns).*
- **Path.** 5 V from the board → e-stop NC 2 → cutoff 2 (100 °C) → RC relay COM–NO → FRM01 trigger (CH1, with a 3.3 kΩ pull-down) ; FRM01 (function 10, T1 = 0.3 s) COM–NC → board e-stop terminal. Anchors: `docs/build.md:675-678`, `:686-688`; `docs/harness.md:86`, `:93-95`; `docs/bom.md:58`, `:60-61`.
- **Two quotes** at 6.5 pt:
  - "A press or an RC stop drops the trigger and opens a bridge input together, so the joints damp first and motor power is cut 0.3 s later" (`docs/build.md:679-680`);
  - "Losing the relay's 5 V, or a broken trigger wire, closes the NC at once and cuts" (`:683-684`).
- **Clears.**
  - Cutoff 2 resets on its own ("auto reset", `docs/bom.md:60`).
  - The board latches the stop. A stand is refused with "Run sysid.bench power-clear --channel can4" (strip box 12; `lowlevel/safety.py:872-874`).
  - Which CONTROL byte ends a latched stop "is learnt at C1": bench check C1 (`lowlevel/powerboard.py:192`).

**Refusal strip.** Each box prints its number and a short name; the sidecar holds the anchor.

| Box | Check | Anchor |
|---|---|---|
| 1 | telemetry read failed | `:836-844` |
| 2 | IMU bridge silent | `:845-846` |
| 3 | dump resistor hot | `:847-848` |
| 4 | battery cut latched | `:849-850` |
| 5 | wiring_fault | `:579-580` |
| 6 | volts not a number | `:581-582` |
| 7 | setup_error (L1, L4, setup pending); vermillion outline | `:583-584` |
| 8 | outside 15–70 V | `:585-587` |
| 9 | below 43.2 V | `:588-592` |
| 10 | key_cycle_owed (L2); vermillion outline | `:593-594` |
| 11 | no battery reading, or older than 3.0 s | `:858-860` |
| 12 | motor power off (stop pressed, or the board latched the stop) | `:863-875` |
| 13 | CAN bus fault | `:876-878` |
| 14 | re-enable; 0x7028 must read back 100 ms | `:879-925` |
| 15 | supervisor reset: joint, IMU and battery faults | `:927`, `:531-550` |

- Boxes 5–10 are `Supervisor.blocked` (`:570-595`), which `reset` calls at `:852`. A thin bracket under them reads "blocked".
- The order is the order of the checks in `SafeRobot.reset` (`:835-927`), so the first failing box is the refusal the operator sees. The label "order read from code (author-check)" is set in italics.
- A closing note after box 15: "readback_lost: no box; it never blocks".

**Data.** `figures/data/fig06_cells.json`, typed by the evidence agent:
- one record per cell: id, path, tier, figure text, clears tag, full T2 wording, anchors, label, markers;
- one record per strip box: number, text, anchor.

Sources are the outline's fig06 list plus `lowlevel/safety.py:551-707` and `:835-927`.

**Encoding.**
- Cells have square corners, a 0.5 pt ink border and no fill. Tier labels 7.5 pt, path headers 8 pt bold, cell text 7 pt, clears tags 6.5 pt with the prefix "clears:".
- Trip values are vermillion text, as in fig01.
- Latch borders follow §1.4: vermillion double borders on L1, L2 and L4 (ba-r4, ba-r2, ba-r3), and a sky-blue dashed border on L3 (ba-a). No other cell has a coloured border.
- Continuation cells (th-r, wd-r), the reported-only cell (th-f) and the factory 80 A are Grey 1 text.
- "not documented" is set in italics, because an absence is the author's reading (letter A in T2).
- No icons, traffic lights or pulse ornaments.

**Overlays.**
- ▲ bracket from th-d2 down to the cutoff-2 element of the chain: "cutoffs 1 and 2 are the same 100 °C part (±5 °C): either may open first; if cutoff 2 does, motor power is cut 0.3 s later with no damping (owner decision, Neon review C7)" (`docs/build.md:680-683`).
- Plain ink bracket from wd-c to the FRM01 element: "software expects power off within 0.6 s; the relay cuts after about 0.3 s" (`lowlevel/safety.py:100-102`).
- A note under the chain quotes the code. The docstring says "the hardware path (the power board's normally open input) is not" fail-safe (`:691-693`), and the wiring-fault message names "the timer relay, its output wire to the power board, or its trigger loop" (`:704-705`). `docs/build.md:675` calls the same path "delayed and also fail-safe"; §6 lists the wording conflict.
- The ▲ markers on the plate are exactly these:
  - [T,F] on ba-a and ba-r2;
  - OPUS-R22-4 on ba-r2;
  - NEON-R22-2 / CARBON-R22-2 and OPUS-R22-2 on ba-r4;
  - owner decision (Neon review C5) on the 5 A fuse in ba-v2;
  - the cutoff-race bracket.

**ICLR fallback.** Keep clears tags only on L1–L4 and the hardware chain; the others move to T2. The strip runs as three rows of five.

**Caption draft.**
> **Figure 6.** The robot's protections by path and tier, as designed at commit 14990fa. Columns are the thermal, battery and power, and watchdog and timing paths. Rows run from software refusal (stand, walk and set_arms refused) through software damping and the software cut at the power board, down to the board's firmware, the devices' own protection and the hardware stop chain. Each cell names its trigger, its action and what clears it; "not documented" marks a clearing condition that neither the code nor the documents state. Double borders mark the monitor's three blocking latches; the dashed cell is its advisory latch, which never blocks. Brackets mark two designed races: either thermal cutoff may open first, and the software expects motor power off within 0.6 s against the relay's 0.3 s. The strip lists the checks a stand request makes, in code order. *Every cell is a designed behaviour read from code, documents and datasheets at commit 14990fa; none has been exercised on hardware, and no bench check has been run.*

**Acceptance checks.**
- Every T2 row appears in the grid, and every cell other than th-r, wd-r and wd-f traces to a T2 row.
- Exactly three double borders (L1, L2, L4) and one dashed cell (L3).
- Every clears tag without an anchor reads "not documented".
- No icons, traffic lights or pulse ornaments.
- Every ▲ has a sidecar anchor: a report line, an owner-decision line or a test line.
- The strip's anchors rise in line order within `SafeRobot.reset` (boxes 5–10 follow `blocked`); the script checks this at the pinned SHA.

---

### fig07: Fault-injection campaigns (`fig07_fault_coverage`, 16:9, full width, Section 9)

**Purpose.** Show why large seed counts and passing campaigns did not see the [T,F] loss: a campaign finds only what its generator injects and its oracle checks. The prose may say that a tick count is not coverage. The figure itself never prints the word "coverage"; the id keeps it only for continuity with the outline.

**Layout.**
- **(a) Ledger:** left 50% of the width, full height.
- **(b) Fault-class matrix:** top right, 50% wide, 62% of the height.
- **(c) Oracle inset:** bottom right, 50% wide, 38% of the height.

**(a) Ledger.** One row per campaign, C1–C12, matching T3 rows 1–12.
- **Groups**, separated by Grey 1 rules and labelled with their SHA:
  - f493f1b: C3, C4;
  - eaddb6e: C5, C6, C7;
  - 14990fa: C1, C12, C2, C8, C9, C10, C11, committed rows first. C1 is unchanged since eaddb6e (T3 row 1).
- **x axis:** "seeds per campaign (log)", 100 to 10,000, ticks at 100, 300, 1,000, 3,000 and 10,000.
- **Sub-rows.** C6 has two sub-rows (BENCH and 12S pack, 200 seeds each), because their outcomes differ. C10 has two (all models, 8,500+; bounded TX queue, 5,000). C4 is drawn at 1,200 with the label "per side (2,400 runs)".
- **Text rows.** C2, C7, C11 and C12 are not seed counts. They print a description in place of a marker: "46 patterns", "14 scenarios (A–N)", "cases (a)–(d)", "7 named tests".
- **Ticks column** at the right edge of the panel:
  - 1,178,000 for C5 (3,100 seeds × 380 ticks, council-r21-tk1-power-bom-docs-carbon.md:22);
  - *168,000* for C1, in italics: the author's product of 600 seeds (`tests/test_powerboard_clamp.py:6659`) and 280 steps of 50 ms (`:6689`);
  - "n/a" for C12 (named tests);
  - an en dash everywhere else, with the key "–: not reported".
- **Markers.**
  - ● in the outcome hue for committed campaigns: C1 at its seed count; C2 and C12 at the row label.
  - Hollow purple ▲ for reviewer probes at 14990fa (C8–C11).
  - Hollow Grey 2 ▲ with `@f493f1b` or `@eaddb6e` for probes on older code (C3–C7).
- **Outcome labels** sit right of each marker, in words and hue. Older-commit rows keep the outcome hue, because the outcome is what the source reported at that commit.

| Code | Campaign | Seeds | Outcome label | Anchor |
|---|---|---|---|---|
| C1 | committed fuzzer | 600 | passes | `tests/test_powerboard_clamp.py:6583-6779` |
| C2 | braking test | 46 patterns | 0/46 false latches | `:6965-6968` |
| C3 | Neon R20 fuzzer | 3,000 | 25/3,000 lost obligations | council-r20-tk1-power-bom-docs-neon.md:19, :43, :93 |
| C4 | Opus R20 differential | 1,200 per side (2,400 runs) | f493f1b never wrote 48.0 V onto a fitted pack; R19 did in 2 of 400 swap seeds | council-r20-tk1-power-bom-docs-opus.md:26, :38, :251 |
| C5 | Carbon R21 chaos fuzzer | 3,100 | 0 invariant violations | council-r21-tk1-power-bom-docs-carbon.md:22 |
| C6 | Neon R21 fuzzer | 200 BENCH + 200 pack | 39/200 blind overwrites; 0/200 pack writes | council-r21-tk1-power-bom-docs-neon.md:22, :65, :115 |
| C7 | Opus R21 scenarios A–N | 14 scenarios | all 14 fail closed; braking bumps 0/141 and 0/150 | council-r21-tk1-power-bom-docs-opus.md:36-37, :158 |
| C8 | Neon R22 general fuzzer | 6,000 | 0 setup_pending mutations (invariant assertion) | council-r22-tk1-power-bom-docs-neon.md:16, :84 |
| C9 | Neon R22 targeted fuzzer | 2,000 | 6/2,000 false-cleans, all [T,F] | council-r22-tk1-power-bom-docs-neon.md:16, :47 |
| C10 | Carbon R22 fuzzers | 8,500+ (5,000 bounded TX) | 4/5,000 silent losses (seeds 874, 2219, 3524, 3948); 0/8,500 pack writes | council-r22-tk1-power-bom-docs-carbon.md:17, :34, :74, :96 |
| C11 | Opus R22 FIFO probes | cases (a)–(d) | case (c) loses both | council-r22-tk1-power-bom-docs-opus.md:23, :55-120 |
| C12 | R22 regression block | V1, V1B, V2B, [F,T], [T,T], stall, Scenario N | passes; no [T,F] case | `tests/test_powerboard_clamp.py:7592-7926` |

Hues: bluish green for C1, C2, C5, C7, C8, C12 and the two pack-write zeros; vermillion for C3, C6 (BENCH), C9, C10 (bounded TX) and C11. C4's label is two-part: bluish green for f493f1b, vermillion for "R19 did in 2 of 400".

**(b) Fault-class matrix.** Rows are the outline's 12 classes; columns are C1–C12.
- **F:** 45% Grey 1 fill. The source names the class, and the sidecar quotes it.
- **r:** outline only. The source names a narrower or broader form, or a docstring names a class the generator does not exercise.
- **Blank:** the source does not name the class. Never read a blank as "not exercised".
- **\*:** author-check, set as a 6.5 pt italic asterisk.

In the table below, · stands for a blank cell; the figure leaves blanks empty.

| Fault class | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | C9 | C10 | C11 | C12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sub-silence brownout | F* | · | r | · | F | r | r | · | · | r | F | F |
| post-silence brownout | F | · | r | · | F | r | r | · | · | · | · | F |
| hot pack swap | F | · | · | F | F | · | r | · | · | · | · | · |
| walking-load dip | F | · | · | · | F | · | · | · | · | · | · | · |
| braking bump | F | F | r | · | F | · | F | · | · | · | · | · |
| out-of-range glitch | r* | · | · | · | F | · | · | · | · | · | · | F |
| partial BusError | r | · | · | · | F | r | F | · | r | r* | F | F |
| bounded TX queue | · | · | · | · | · | · | · | · | · | F | · | · |
| loopback echo | · | · | · | · | F | · | · | · | · | · | · | · |
| dropped READ reply | r | · | r | · | F | F | r | · | · | r* | F | F |
| delayed or reordered reply | · | · | · | · | F | F | · | · | · | · | · | F |
| control-loop stall | · | · | · | · | · | · | · | r* | · | F | · | F |

Supporting quotes, all held in `fig07_fault_classes.csv`:
- **C1** docstring (`tests/test_powerboard_clamp.py:6586-6588`): "fast/sub/post-silence swaps, mid-window sags, periodic walking dips, OOR frames, BusError brownouts, and dead buses".
- **C3:** "brownout during retry/confirmation" (neon R20 :43); "dead bus" and "48.0 V bench + transient spikes" (:93).
- **C4:** "swap seeds" (opus R20 :38).
- **C5** (carbon R21 :22): "sub-silence and post-silence brownouts", "hot pack swaps", "walking-load voltage dips", "bench braking bumps", "out-of-range glitches", "partial BusErrors across arbitrary send indices", "SocketCAN local loopback echoes", "dropped/delayed READ_PARAM replies".
- **C6:** "dropped/delayed reads, brownouts, and BusErrors" (neon R21 :65).
- **C7:** "restarts, brownouts, a BusError at every frame, braking bumps, source swaps, hovers and mute boards" (opus R21 :36-37).
- **C9:** "handoff/BusError-targeted fuzzer" (neon R22 :16).
- **C10:** "SocketCAN bounded-TX-queue modeling" (carbon R22 :17); "control-loop stalls … Actively fuzzed across 1,500+ ticks" (:94); "Sub-silence brownout detection" (:95).

Footnotes, numbered at 6.5 pt under (b):
1. C1's TX-rate assertion ("TX query flood", `:6779`) is an oracle, not the bounded-TX class.
2. C1 answers reads synchronously (`:6627-6629`), hence its blank delayed-reply cell.
3. C1's docstring names OOR frames (`:6588`), but no generator emits one (r\*). Its sub-silence entry is the author's reading of the scenario timing (F\*).
4. C1's only send failure is the 0x6004 write (`:6601`, `:6632-6633`, `:6719`). It follows both register writes in each burst, so it never leaves an F entry behind a T (author-check).
5. C5 names delayed replies only, not reordering.
6. C10's partial-BusError and dropped-reply cells come from the [T,F] trace that its bounded-TX fuzzer reproduced on 4 seeds (carbon R22 :31-34), so they are r\*. Its sub-silence brownout cell is r because :95 says "Verified" without naming the method. Its 1,500+ ticks (:94) count stall fuzzing only, so its ticks cell stays "–". Its pack-write invariant (:96) names no swap.
7. "Handoff" in C9 and C10 means the baseline-to-setup sequence, not a source swap.
8. C8's stall cell rests on neon R22 :84 (author-check).

**(c) Oracle inset.** A two-column text panel on one commit, eaddb6e:

| | Carbon R21 (C5) | Neon R21 (C6, BENCH) |
|---|---|---|
| Seeds | 3,100 | 200 |
| Ticks | 1,178,000 | – |
| Faults named | brownouts, BusErrors, dropped or delayed replies, and five more classes | brownouts, BusErrors, dropped or delayed replies |
| Property checked | invariants, not itemised | whether each overcurrent write had a fresh read first |
| Outcome | "0 invariant violations across all 3,100 seeds" | "blind 80.0 A -> 20.0 A overwrites without a pre-write read in 39/200 seeds" |

- A Grey 1 bracket joins the three shared fault classes.
- An italic line under the panel: "Hypothesis: the two campaigns checked different properties; Carbon's invariants are not itemised."
- A Grey 2 note: "the R22 commit replaced the skip" (fig03 ghost, fig04 lane b).

**Data.**
- `figures/data/fig07_campaigns.csv`: code, campaign, commit, kind, seeds, ticks, ticks_label, outcome, hue, anchors.
- `figures/data/fig07_fault_classes.csv`: code, class, state, quote, anchor.

**Encoding.**
- Ledger rows 7 pt; group labels 7.5 pt bold with the SHA; outcome labels 7 pt, in words and hue.
- Matrix: F cells 45% Grey 1 fill; r cells a 0.5 pt Grey 1 outline; column heads and row labels 7 pt.
- The inset is text only: no bars, no fills.

**Overlays.**
- A hedged line across the foot of (a) and (b): "C1 and C12 run at 14990fa, both name dropped replies and BusErrors, both pass, and neither reports the [T,F] loss."
- A Grey 1 bracket joining C8 and C9: "same seat, same commit: the general fuzzer's stated check is setup_pending (neon R22 :84); the targeted fuzzer reports 6/2,000 [T,F] (:47)."

**ICLR fallback.** Abbreviate the (b) row labels. If any text would fall below 6.5 pt, split the figure into Fig. 7(a) and Fig. 7(b, c), stacked.

**Exclusion.** No mutation row. Mutation counts belong to fig09 and T3 row 13 (letter G).

**Caption draft.**
> **Figure 7.** Fault-injection campaigns run against the power monitor, by commit. (a) Each campaign's seed count on a log axis, with its outcome in words; ticks are printed only where the source reports them. Filled circles are committed tests; hollow triangles are reviewer probes, grey where they ran on older code. (b) The fault classes each source names: a filled cell means the source names the class, an outlined cell a narrower or broader form; an empty cell means only that the source does not name it. (c) Two campaigns on the same commit: 3,100 seeds and 1,178,000 ticks with 0 invariant violations, beside 200 seeds in 39 of which the overcurrent setting was overwritten without a fresh read. Both name brownouts, bus errors and dropped or delayed replies, so they appear to have checked different properties. At 14990fa both committed campaigns pass and neither reports the [T,F] loss, while three reviewer campaigns found it. *Every campaign ran in simulation against a simulated board; reviewer probes ran on isolated copies and their scripts are not in the repository; no campaign touched hardware.*

**Acceptance checks.**
- No axis, title, label or caption uses the word "coverage".
- Every printed tick value has a source line; no tick count is estimated. C1's 168,000 is the product of two source lines and is italic.
- Every F cell has a quote in `fig07_fault_classes.csv`, and every r cell a stated reason.
- Probe rows never use ●, and committed rows never use ▲.
- The 12 campaigns match T3 rows 1–12; T3 row 13 (mutation) is absent.
- The (c) hypothesis is italic and says "Hypothesis".

---

