# P05 design plan: tk1 Mechanical Architecture and VDI 2230 Fastener Preload Verification

This plan pairs with `outline_opus.json` in the same directory. It covers figures and tables only: how each one looks, what data it uses, who builds it, and what its caption may claim. The visual system in Section 1 is shared with P06 (`../../p06-tk1-power-safety/outlines/design_plan.md`), so the two papers read as a pair.

**Evidence pin.** All numbers come from the robot repository at `744e8cc02dbf9c0f8e2f43c10afbf1364e660847`, on branch `audit20261207/tk1-cad-spec-r12`. The R11 gate counts are at `b3ff6c84b4b655f1c027839cb307af530ca3d90c`. Before any figure is built, re-pin to the latest audited SHA and refresh every value tagged *docstring*, *reviewer-gate*, or *reviewer-probe*.

**Council status at plan time.**
- R12 at 744e8cc: Opus 8, Carbon 8, Neon 8 (Neon provisional). All three are NEEDS_WORK.
- Open majors:
  - OPUS-R12-1: the friction-only L14 foot tab.
  - NEON-R12-1 / CARBON-R12-1: the ISO 2768-m length band. Two seats found this independently.
- No cad-spec round has passed unanimously.

> [!IMPORTANT]
> **Hardware honesty applies to every figure.** No tk1 part has been ordered, printed, machined, assembled, or torqued. Every image is a CAD render or a chart of model output, and every caption must say which.

---

## 1. Visual system (shared by P05 and P06)

### 1.1 Semantic palette (Okabe–Ito, colour-blind safe)

Each hue has one meaning across both papers. Never use hue to show build order, module, or reviewer seat.

| Role | Hex | P05 meaning | P06 meaning |
|---|---|---|---|
| Ink | `#1A1A1A` | CAD line art, axes, text | Diagrams, text |
| Grey 1 / Grey 2 | `#6B6B6B` / `#BFBFBF` | Secondary lines, ghosted modules, "not covered" boxes | Inactive states, ghost lanes |
| Blue | `#0072B2` | ISO 4762 socket head (flat collar) | CAN host → board traffic (READ/WRITE) |
| Orange | `#E69F00` | ISO 10642 90° countersunk head | Board → host replies and read-backs |
| Vermillion | `#D55E00` | Caps and limits (dashed); critical findings | Trip thresholds, latched-off states, critical findings |
| Bluish green | `#009E73` | Feasible band, passing gate | Fail-closed or verified invariant, passing gate |
| Reddish purple | `#CC79A7` | Open review finding, reviewer probe (hollow markers only) | Same |
| Sky blue | `#56B4E9` | Estimate or secondary model (e.g. the hash gate) | Advisory or soft states |

Never use yellow `#F0E442` on white. Tints come from alpha on the base hue (12% for bands, 45% for secondary bars), never from new hues. Every encoding is redundant (marker shape, dash pattern, or label), so figures still read in greyscale.

### 1.2 Typography

- **Faces.** TeX Gyre Heros everywhere; Nimbus Sans is the fallback. Never ship the matplotlib default face.
- **Math.** `mathtext.fontset = custom`, with roman and italic both set to TeX Gyre Heros.
- **Sizes.**
  - Tick and annotation labels: 7.5 pt.
  - Axis labels: 8 pt.
  - Panel titles: 8.5 pt, regular weight.
  - Panel letters: (a), (b) in 8.5 pt bold.
- **Labels.** Sentence case. No small-caps, all-caps, or monospace eyebrow labels. A literal code identifier (`nut_factor`, `READ_PARAM`) may appear in `\texttt` in a caption, never as a decorative label inside a figure.
- **Units and number formatting.**
  - Thin space between value and unit: `1.8 N·m`, `4.24 kN`, `±0.20 mm`.
  - Use the true minus sign (`axes.unicode_minus = True`) and an en dash for ranges (`1.76–2.08 N·m`).

### 1.3 Line weights and markers (at final print size)

| Element | Weight |
|---|---|
| CAD hidden-line edges (visible edges only, hidden removed) | 0.35 pt ink |
| Axes and ticks | 0.5 pt |
| Data lines | 1.0 pt |
| Caps and limits | 0.75 pt vermillion, dash (3, 2) |
| Leader lines and callouts | 0.4 pt ink, no arrowheads except on force vectors |
| Force vectors in mechanics diagrams | 0.9 pt ink, filled triangular heads |

**Markers.**

| Meaning | Marker |
|---|---|
| Socket head | ● circle |
| Countersunk head | ■ square |
| Alternate-K sensitivity | Hollow version of the same marker, in the same hue |
| Open finding or reviewer probe | ▲ hollow triangle, reddish purple |

### 1.4 Page geometry

| Template | Full width | Single column | Use |
|---|---|---|---|
| CVPR (two-column) | 6.875 in (`figure*`) | 3.25 in (`\columnwidth`) | Hero and pipelines full width; small plots single column |
| ICLR (one column) | 5.5 in | none | Everything at 5.5 in, or 0.6 × 5.5 in = 3.3 in for small plots |

Heights follow the outline's aspect ratios:

| Aspect ratio | CVPR | ICLR |
|---|---|---|
| 21:9 | 2.95 in at 6.875 in | 2.36 in at 5.5 in |
| 16:9 | 3.87 in at 6.875 in | 3.09 in at 5.5 in |
| 4:3 | 2.44 in at 3.25 in | 2.48 in at 3.3 in |

Each script builds both sizes from one function, `make(fig, width_in)`, and lays out again at each width instead of scaling one bitmap.

### 1.5 Export and provenance rules

- **Output format.**
  - Vector PDF with fonts embedded as TrueType: `pdf.fonttype = 42`. No Type 3 fonts.
  - No rasters except where a raster is the data.
  - P05 has no raster panels.
- **Sidecar.** Every figure `figures/figNN_<slug>.pdf` ships with `figures/figNN_<slug>.provenance.json`, which records:
  - the robot-repo SHA
  - the input files with their SHA-256
  - every number printed on the figure, each with its provenance label (`committed-code`, `committed-test`, `docstring`, `plan-doc`, `reviewer-gate`, `reviewer-probe`, or `author-check`) and its `file:line` anchor
  - the computed values the script printed
- **Paths.** All paths in sidecars are relative to the repository root. No absolute or home-directory paths.
- **Script layout.** Scripts live in `figures/src/`. Frozen inputs live in `figures/data/` (CSV/JSON). A script never reads the robot repository directly, except the Lane-A scripts in §1.6.
- **Evidence ledger.** T3 is built by concatenating the sidecars.

### 1.6 Who builds what

- **Lane A** is a heavy compute job on a clean clone at the pinned SHA, outside the robot worktrees:
  - anything that imports `cadquery`, `cad.*`, `spec.*`, `sim.*`, or MuJoCo
  - fig01 line art
  - the fig03 census capture
  - the fig08 mass rollup
  - refreshing the fig06 byte counts
  
  Lane A writes only into `figures/data/` and `figures/`.
- **Plotting job.** Every other figure is matplotlib over frozen CSV/JSON. It runs in the figure-build step, not inside the writing agents.
- **Writing agents** (Lane B) never run figure scripts. They consume PDFs and sidecars.

### 1.7 Figure smell rules (from the ui-smell-audit skill, applied to print)

- **Not allowed:**
  - gradients, glows, drop shadows, 3-D bars, or perspective charts
  - decorative icons or emoji
  - "pulsing" or status-dot ornaments that do not encode state
  - aurora or purple washes
  - rounded "card" frames around panels
  - legends that duplicate direct labels
- **Labels.** Direct labelling is the default; use a legend only when direct labels would collide.
- **Traceability.** Every number drawn on a figure has a row in its sidecar. No number may appear on a figure only for decoration.

---

## 2. Figure build specs

### fig01: Hero exploded plate (`fig01_hero_exploded_plate`, 21:9, full width, page 1)

**Purpose.** Introduce tk1 as three swappable units that meet at one waist plane, and teach the fastener colour code that Figures 3–5 reuse.

**Layout.**
- **Left (≈25% width):** the assembled robot in the `iso` view, with envelope dimension lines: height 1120 mm (1040 mm without the phone), 432 mm across the shoulders, 244 mm front to back (`docs/plan.md:22`).
- **Right (≈75% width):** the same robot exploded along +z, in this order from top:
  - head
  - top module (torso and arms)
  - the waist plane, a thin dash-dot ink line labelled "waist plane, 86.5 mm above base frame" (`spec/robot.py:62`, `waist = 0.0865`)
  - legs module
- **Ghosted strip (far right, Grey 2 lines):** the wheeled lower module and the build fixtures (bench X-family, stand S-family).

**Line-art recipe (Lane A, `figures/src/fig01_exploded.py`).**

1. **Clone.** Make a clean clone at the pinned SHA. Import `cad.assembly`, `cad.check`, and `cad.lib.render` read-only through `PYTHONPATH`.
2. **Place and partition.** Get the placed items from `cad.assembly.world_shapes(check.default_pose())` (`cad/assembly.py:215-229`). This is the same pose as the `robot` contact sheet (`tools/renders.py:104-122`). Partition the items by `Placed.link` and `Placed.part_id`:

   | Group | Members |
   |---|---|
   | Head | links `neck`, `head` (`tools/renders.py:34`) |
   | Top module | link `base` plus the left and right arm links (`tools/renders.py:26`), minus part `P02` and the hip-yaw components. This mirrors `top()` at `cad/assembly.py:56-65`. |
   | Legs module | `left_*` and `right_*` leg links (`tools/renders.py:25` lists the left set), plus `P02` (pelvis plate) and the hip-yaw actuators |
   | Ghost strip | `lower_modules()["wheels"]` and `fixtures()` |

   `place()` places only single-count parts and raises on `count > 1` (`cad/assembly.py:114-118`). If it rejects a ghost-strip module, take that module's parts from `cad/out/step/` (85 STEP files at the pinned SHA). Record each STEP file's SHA-256 in the sidecar either way.
3. **Explode in model space, before projection.** Translate the head by +Δh and the top module by +Δt; the legs stay at 0. Pick Δ so that every inter-group gap is at least 8% of the plate height, and record Δh and Δt in the sidecar. Add thin Grey 1 dash-dot assembly axes joining the mating interfaces: neck to torso, and the waist tabs to P02.
4. **Project.** Use the `iso` view, toward (1, −1, 0.6) with +z up (`cad/lib/render.py:21`). Rotate with `_to_screen` and export SVG through `cq.exporters.export`, using the options at `cad/lib/render.py:66-75`: `showHidden False`, `projectionDir (0, 0, 1)`, `showAxes False`, and a large canvas.
5. **Keep the vector path.** Do not rasterise. `render_pixmap` rasterises at 96 dpi (`cad/lib/render.py:80`), which is why `docs/img/robot.png` is too coarse for print.
6. **Register.** Export each group separately so each can be styled on its own. Then do one of the following:
   - **Raw path data.** If the CadQuery version pinned by the repo writes path coordinates in model millimetres under one group transform, read the raw path data. Line art and projected 3-D points then share one frame, so no fit is needed.
   - **Registration marks.** Otherwise, add two tiny registration marks at fixed 3-D corners to every group export, so all exports share scale and offset, and delete those paths afterwards.

   Check against a single full-compound export: the bounding boxes must agree within 0.5 pt.
7. **Draw.** Draw the edges as matplotlib `LineCollection`s at 0.35 pt (ink for the robot, Grey 2 for the ghost strip). Labels, dots, and badges then share the same axes and fonts.

**Overlays (vector).**
- **Fastener dots.** One dot per site, taken from the census capture (§fig03) and projected with the same `_to_screen` rotation. Dot size is 2.2 pt.
  - Blue: ISO 4762 socket heads into actuator outputs.
  - Orange: ISO 10642 flat heads.
  - Dowels, nylocs, and clinch nuts are not dotted.
- **A01 ring.** A heavier orange ring (1.0 pt) around the A01 shoulder-pitch flange, with the callout "A01: six M4 flat heads, no dowels: friction only, 1.8 N·m" (`cad/arm.py:121-142`, `cad/lib/build.py:159`).
- **Waist inset.** About 2.5× zoom, in the same view, filtered to P02 and the waist tabs. Callout: "4 × M4 tabs into PEM S-M4-0 clinch nuts, 1.5 N·m, Loctite 222" (`cad/waist.py:70-80`).
- **Build-order badges.** 9 pt circles with a white fill, a 0.5 pt ink stroke, and a bold 7 pt numeral, placed next to each group:
  - 1: bench and stand
  - 2: torso, arms, head
  - 3: wheels
  - 4: legs

  These come from `ORDER` at `cad/assembly.py:25`. Each group also gets a neutral backdrop: the convex hull of its projected edges, padded 4 pt, alternating `#F4F4F4` and `#EAEAEA`. These are the only fills on the plate.

**Caption draft.**
> **Figure 1.** The tk1 CAD model, assembled (left) and exploded along its planned build order (right). The 9.7 kg top module (head, torso, arms) meets interchangeable lower modules at a single waist plane; legs are shown attached, wheels and build fixtures ghosted. Blue dots mark ISO 4762 socket heads into actuator outputs, orange dots ISO 10642 countersunk heads; the ring marks the undowelled A01 shoulder joint that holds by friction alone. Numbered badges are planned procurement orders. *This is a render of the CAD generator at commit 744e8cc; no tk1 part has been ordered, printed, machined, or assembled.*

**Acceptance checks.**
- The sidecar lists Δh, Δt, the view vector, the per-group item counts, and the dot counts per head type.
- The dot counts per head type match the census capture.
- There is no hue on the line art itself.
- The plate is legible at 3.25 in. This is the CVPR worst case if the plate is ever reused at single-column width.

---

### fig02: Conical wedge factor (`fig02_kcsk_wedge_mechanics`, 16:9, full width, Method)

**Purpose.** Explain from first principles why a 90° countersunk head needs its own nut factor, and which bound feeds which check.

**Layout.** Two matched free-body panels on top, and a K ladder underneath that spans the full width.

- **(a) Socket head on a flat collar.** Cross-section of the head, collar, and plate.
  - Preload F as an axial ink vector.
  - Under-head friction μ<sub>K</sub>F acting tangentially at radius D<sub>Km</sub>/2.
  - D<sub>Km</sub> = (d<sub>k</sub> + d<sub>h</sub>)/2, shown as a dimension.
- **(b) ISO 10642 head in a 90° cone**, at the same scale.
  - Normal force on the cone, N = F / sin(λ/2), with λ/2 = 45°.
  - So the under-head term grows by 1/sin 45° = √2 ≈ 1.414.
  - Draw the cone half-angle arc and label it 45°.
- **Margin equation (one line, right edge), the VDI 2230 torque split:**
  M<sub>A</sub> = F<sub>M</sub>[0.16P + 0.58 d<sub>2</sub> μ<sub>G</sub> + (D<sub>Km</sub>/2) μ<sub>K</sub>/sin(λ/2)], with K = M<sub>A</sub>/(F<sub>M</sub> d). For a flat collar, sin(λ/2) = 1. Cite `vdi2015vdi2230`.
- **K ladder (bottom strip).** A number line from 0.10 to 0.30 with four ticks:

  | K | Head | Bound | Marker | Range bracket |
  |---|---|---|---|---|
  | 0.14 | Socket | Strip, wet | Blue ● | |
  | 0.175 | Countersunk | Strip, wet | Orange ■ | [0.175, 0.183]: nominal to max d<sub>k</sub> |
  | 0.20 | Socket | Clamp, dry | Blue ● | |
  | 0.28 | Countersunk | Clamp, dry | Orange ■ | [0.254, 0.283]: μ 0.14–0.15 across the head band |

  Two labelled arrows under the ladder:
  - "K<sub>min</sub> → thread-strip check (F = T/(K d) is largest)"
  - "K<sub>max</sub> → clamp and friction checks (F is smallest)"

  The ladder ordering is asserted at `tests/test_audit_20261207_cad.py:2886`. The constants are at `cad/lib/build.py:1237-1255`, with `nut_factor(head, bound)` at `:1260`.

**Author check.** The script must recompute this and print it to the sidecar labelled `author-check`. It is not a repo value.
- Inputs: the VDI split above, M4 with P = 0.7 mm, d<sub>2</sub> = 3.545 mm, and d<sub>h</sub> = 4.5 mm (ISO 273 medium clearance, assumed).
- Socket head, d<sub>k</sub> = 7.0: K = 0.140 at μ = 0.091 and 0.201 at μ = 0.14.
- Countersunk, d<sub>k</sub> = 8.0: K = 0.175 at μ = 0.091 and 0.255 at μ = 0.14.
- Countersunk, d<sub>k</sub> = 8.96: K = 0.183 at μ = 0.091 and 0.284 at μ = 0.15.

These reproduce the docstring values to rounding. The repo's μ values are what the adopted K bounds imply, not measurements.

**Caption draft.**
> **Figure 2.** Under-head friction on a 90° countersunk head acts on a cone, so its torque term is 1/sin 45° ≈ 1.41× that of a flat collar (VDI 2230 torque split, right). tk1 therefore carries four nut factors: thread-strip checks use the wet lower bound and clamp and friction checks the dry upper bound, separately for socket and countersunk heads. Friction coefficients are those implied by the adopted bounds; none has been measured.

---

### fig03: Thread-strip margin (`fig03_strip_margin_census`, 16:9, full width, Results)

**Purpose.** Show every torque class, or every site once the census is regenerated, against its strip cap at the strip-bound K.

**Layout.** Two facets side by side with independent row sets and a shared x-axis from 0 to 0.8 (ratio = preload / strip capacity):
- **Left facet:** "On the robot (cap 0.70)".
- **Right facet:** "Bench fixtures and EL05 outputs (cap 0.50)".

**Encoding.**
- **Caps.** One dashed vermillion cap line per facet.
- **Rows.** Sorted by ratio, descending.
- **Markers.**
  - Filled ●/■ at the adopted K, in blue or orange.
  - Hollow ●/■ for the alternate-K sensitivity the docstring reports.
  - A hollow reddish-purple ▲ for the open probe NEON-R12-1 / CARBON-R12-1 on W06 (0.741×, above the cap, under the ISO 2768-m ±0.20 mm band).
- **Bounds.** "≤" values sit at the worst-site value, with the label "≤ 0.68 (worst site)".
- **Row labels.** "Site · head · torque", e.g. "A01 → RS02 · M4 flat ×6 · 1.8 N·m".

**Frozen rows** (docstring provenance; usable until the census is regenerated):

| Facet | Row | Head | T (N·m) | Ratio | Alt-K ratio | Anchor |
|---|---|---|---|---|---|---|
| robot | RS M4 outputs (L01, L02, L06, A02) | socket M4 | 1.3 | ≤ 0.68 | | `cad/lib/build.py:155` |
| robot | A01+A10 → RS02 | csk M4×16 ×6 | 1.8 | 0.61 | | `cad/lib/build.py:159` |
| robot | RS00 outputs, W06 | socket M3 | 0.4 | ≤ 0.69 | probe 0.741 (▲) | `cad/lib/build.py:164`; R12 Neon/Carbon |
| robot | M3 into 8+ mm housings | csk M3 | 1.0 | ≤ 0.50 | | `cad/lib/build.py:169` |
| robot | M4 into RS03 housings (L01, L03) | csk M4 | 2.2 | ≤ 0.55 | | `cad/lib/build.py:174` |
| robot | M3 into RS00 housings (L10, A03, W05) | csk M3 | 0.6 | 0.48 | 0.60 at K = 0.14 | `cad/lib/build.py:178` |
| robot | W05 mounts into W01 | socket M5×14 ×4 | 2.0 | 0.59 | | `cad/wheels.py:66` |
| bench | EL05 outputs (A03, A07) | socket M4 | 0.35 | 0.47 | | `cad/lib/build.py:1280` |
| bench | X02 → RS03/RS02 outputs | socket M4 | 0.8 | ≤ 0.36 | | `cad/bench.py:87` |
| bench | X02+X10 → RS06 output | socket M4×18 | 0.65 | 0.47 | | `cad/bench.py:92` |
| bench | C4a lever X14+X15 | socket M4 | 0.75 | ≤ 0.48 | | `cad/bench.py:97` |
| bench | RS03 housing, rings X07/X08/X09 → X01 | csk M4×12 ×8 | 1.2 | 0.39 | 0.49 at K = 0.14 | `cad/bench.py:102` |
| bench | RS00 housing → X08 | csk M3×10 ×6 | 0.35 | 0.37 | 0.47 at K = 0.14 | `cad/bench.py:108` |
| bench | X02 M4 into X12 | M4×12 | 1.2 | 0.40 | | `cad/bench.py:245` |
| bench | RS00 output on X12 | socket M3 | 0.4 | ≤ 0.42 | | `cad/lib/build.py:164` |
| bench | M3 housings on rings X07/X09 | csk M3 | 1.0 | ≤ 0.39 | | `cad/lib/build.py:169` |
| bench | C3 EL05 gauge bar (finger-tight) | M4×12 | ≤ 0.2 | 0.42 | | `cad/bench.py:72` |

> [!NOTE]
> EL05 outputs are robot joints that the docstring holds to the 0.50 cap. Keep them in the 0.50 facet, and retitle that facet "0.50 cap: bench fixtures and EL05 outputs", so the cap stays the grouping rule.

**Lane-A census capture** (`figures/src/fig03_census_capture.py`).
- **What to run.** Re-run the capture that the census tests wrap: `b.output_screw` over `assembly.everything()` (`tests/test_audit_20261207_cad.py:2870-2961`), plus the countersunk housing census at `:3225-3250`.
- **What to emit.** One CSV row per site with:
  - site, head, d, T, K<sub>strip</sub>, K<sub>clamp</sub>, F<sub>strip</sub>, L<sub>full,min</sub>, strip capacity = 0.6π d L<sub>full,min</sub> τ (τ = 186 MPa), ratio, cap, and the site centroid in the base frame (for fig01 dots).
- **Repo hygiene.** Run it out of tree, and write nothing into the robot repository.
- **Replacing the frozen rows.** The regenerated CSV replaces the frozen rows. Any frozen value that differs by more than 0.01 must be reported, not silently overwritten.

**Caption draft.**
> **Figure 3.** Thread-strip utilisation at the wet (strip-bound) nut factor for every torque class, against the 0.70 robot cap and the 0.50 cap for bench fixtures and EL05 outputs. Hollow markers show the docstring's sensitivity to the flat-collar factor. The triangle on W06 is an open review finding: under the true ISO 2768-m ±0.20 mm band the joint reaches 0.741×. Ratios are model outputs at worst-case tolerance stacks; no thread has been torqued.

---

### fig04: Friction-hold margin (`fig04_friction_hold_margin`, 16:9, full width, Results)

**Purpose.** Show whether each joint holds its requirement at the clamp-bound K, and show that the choice of criterion decides pass or fail.

**Encoding.**
- **x-axis.** Capacity / requirement on a log₂ scale from 0.5 to 8, with a solid ink reference line at 1.0.
- **Rows.** Four labelled groups, separated by 6 pt gaps and Grey 2 hairlines.
- **Markers and labels.** The fastener hue and shape for the joint. Each dot gets the direct label "capacity / requirement", e.g. "17.4 / 17.0 N·m".

| Group | Row | Ratio | Anchor |
|---|---|---|---|
| (i) Robot friction vs actuator peak | A01 → RS02 | 17.4/17.0 = 1.02 (labelled "tightest") | `cad/lib/build.py:159` |
| | A01 vs software arm limit | 17.4/9.0 = 1.93, with a local requirement tick at 1.5 | `spec/robot.py:158` |
| | RS00 housings | 16.1/14.0 = 1.15 | `cad/lib/build.py:178` |
| | M3 housings, RS06 worst case | 58.6/36 = 1.63 | `cad/lib/build.py:169` |
| | M3 housings, EL05 | 13.7/6 = 2.28 | `cad/lib/build.py:169` |
| | M4 RS03 housings | 115.5/60 = 1.93 | `cad/lib/build.py:174` |
| (ii) Friction vs stall or rated torque | RS00 outputs vs stall | 8.1/3.6 = 2.25 | `cad/lib/build.py:164` |
| | Bench X02 → RS03 | 13.7/13 = 1.05 | `cad/bench.py:87` |
| | Bench X02 → RS02 | 10.8/6 = 1.80 | `cad/bench.py:87` |
| | Bench → RS06 | 8.8/8 = 1.10 | `cad/bench.py:92` |
| | Bench RS03 housing | 63.0/60 = 1.05 | `cad/bench.py:102` |
| | RS00 housing → X08 | 9.4/3.6 = 2.61 (stall) and 9.4/5 = 1.88 (rated) | `cad/bench.py:108` |
| | X12 | 16.2/14 = 1.16 | `cad/bench.py:245` |
| (iii) Force criteria (N) | C4a lever | 938/877 = 1.07; 938/556 = 1.69 | `cad/bench.py:97` |
| | EL05 outputs | 438/330 = 1.33 | `cad/lib/build.py:1280` |
| | Bench rings, separation | 1.07 kN / 204 N = 5.2 | `cad/bench.py:102` |
| | W05 mounts | 600 N vs 14 N·m / 0.075 m wheel reaction = 3.2 | `cad/wheels.py:66` |
| | Waist tabs | about 1.9 kN / 272 N, about 7 | `cad/waist.py:74` |
| (iv) Open finding OPUS-R12-1 (reviewer probe, hollow reddish-purple ▲) | L14 foot tab vs 14.0 N·m `torque_limit` | 8.10/14.0 = 0.58 | `cad/leg.py:854`; `spec/robot.py:214` |
| | L14 vs static CoP-edge roll moment | 8.10/8.54 = 0.95 | R12 Opus probe P2 |
| | L14 vs roll moment at 1.3× GRF | 8.10/11.11 = 0.73 | R12 Opus probe P2 |
| | W03/W04/W07 on W06 vs 14.0 N·m | 8.10/14.0 = 0.58 | `cad/wheels.py:177` |

**Annotations.**
- Draw a light connector between the "RS00 outputs vs stall" dot at 2.25× and the four group-(iv) dots. It shows one capacity (8.10 N·m) judged by different criteria.
- Margin note: "Same 8.10 N·m. The stall criterion passes; the joint's own torque limit fails."
- Ratios in this table are arithmetic on the cited values, labelled `docstring` or `reviewer-probe` in the sidecar. The 1.93 for the M4 RS03 housings matches the docstring's "1.9×".

**Caption draft.**
> **Figure 4.** Friction capacity at the dry (clamp-bound) nut factor divided by each joint's requirement (log scale; 1.0 = just holds). Groups differ in criterion: actuator peak torque (i), stall or rated torque for bench fixtures and dowelled outputs (ii), and force criteria (iii). Group (iv) is an open review finding: the same 8.10 N·m that passes the stall criterion on the RS00 output falls to 0.58× of the ankle-roll joint's own 14 N·m torque limit on the undowelled L14 foot tab. All capacities assume μ = 0.15 at the faying surface; no friction coefficient has been measured.

---

### fig05: A01 torque window (`fig05_a01_torque_window`, 4:3, single column on CVPR / 0.6 width on ICLR, Results)

**Purpose.** Show the paper's clearest review-driven correction, end to end.

**Computation** (script `figures/src/fig05_a01_window.py`; it prints every bound and never hard-codes one).

Inputs: d = 4 mm, n = 6, r = pcd/2 = 12 mm, and μ<sub>T</sub> = 0.15. Take F<sub>strip,cap</sub> from the census CSV; the docstring gives 4.24 kN and the probe used 4243 N.

- **Friction:** friction(T, K) = n μ<sub>T</sub> r · T/(K d) = (2.7/K) · T.
  - Slopes are 9.643 at K = 0.28, 13.5 at K = 0.20, and 10.634 at the μ-derived K = 0.2539.
- **Strip ratio:** ratio(T) = T / (0.175 · d · F<sub>strip,cap</sub>) = 0.3367 T at 4243 N.
- **Feasible window at the adopted bounds:** 17.0/9.643 = 1.763 ≤ T ≤ 0.70/0.3367 = 2.079 N·m.

The script prints both of these, plus the window at 4.24 kN.

**Layout.** Shared x-axis from 1.0 to 2.4 N·m, with two stacked panels and a height ratio of 3:2.
- **Panel (a), friction capacity (N·m).**
  - Dashed Grey 1 line at K = 0.20: the socket-head factor the R10 check used.
  - Solid orange line at K<sub>csk,clamp</sub> = 0.28: adopted.
  - Horizontal line at the 17.0 N·m RS02 peak.
- **Panel (b), strip ratio at K<sub>csk,strip</sub> = 0.175.** One solid orange line, with the dashed vermillion cap at 0.70.
- **Feasible band.** Bluish green at 12% alpha across both panels.
- **Markers.**
  - Hollow Grey 1 marker at 1.3 N·m (R10). Labels: "17.55 N·m at K 0.20: passed the old check" in panel (a), and "12.5 N·m at K 0.28: infeasible".
  - Filled orange ■ at 1.8 N·m: "17.4 N·m, 0.61×" (adopted).
  - Reddish-purple dashed bracket for the R11 Opus probe window, 1.598–2.080 N·m (μ-derived K 0.2539), labelled "reviewer probe".

**Caption draft.**
> **Figure 5.** Tightening-torque window for the undowelled A01 shoulder joint (six M4 flat heads). (a) Friction capacity under the socket-head nut factor used before review (dashed) and the countersunk factor adopted after it (solid), against the 17 N·m RS02 peak. (b) Thread-strip utilisation against the 0.70 cap. The earlier 1.3 N·m passed the repo's own check only because that check used the socket-head factor (findings OPUS-R11-1, NEON-R11-1); the adopted 1.8 N·m lies inside the band (computed 1.76–2.08 N·m). The bracket is a reviewer's independent window, not a committed test.

---

### fig06: CAD-to-MJCF parity (`fig06_mjcf_parity_pipeline`, 21:9, full width, CAD-to-simulation section)

**Purpose.** Show that one generator owns the simulation model, and show the two gates that keep the model and the CAD from drifting apart.

**Nodes** (left to right; rounded corners of at most 2 pt; ink strokes; no fills except the gate tints):
1. `spec/` + `cad/*.py`
2. `assembly.place()`
3. `merged_bodies()`, which carries the equation I<sub>link</sub> = Σ<sub>k</sub>[I<sub>k</sub> + m<sub>k</sub>(‖r<sub>k</sub>‖² E − r<sub>k</sub> r<sub>k</sub>ᵀ)] and the tag "source = cad | estimate" (`cad/export.py:58-96`)
4. `assets/inertials.json` (18,725 B)
5. `build_mjcf()`
6. `assets/tk1.xml` (17,107 B), written at `cad/export.py:345`
7. The MuJoCo model and trained policies

Byte counts are at the pinned SHA, and Lane A refreshes them.

**Gates.**
- **Gate A: exact text.** Bluish-green solid outline, drawn as a loop arrow from node 6 back to node 5. Label: "regenerate and compare: `MODEL_XML.read_text() == build_mjcf(load_inertials())`", plus a shoulder-range check of "−2.5 1" (`tests/test_audit_20261207_cad.py:1383-1394`).
- **Gate B: physics hash.** Sky-blue dashed outline, drawn from node 6 to node 7. Label: "`_physics()` strips camera, light, asset, inertial, option, rgba, material, mass → SHA-256; `trained_model_drift()` reports policies trained on stale physics" (`sim/model.py:64-78`, `:81-135`; `tests/test_neon_2026_12_skills_sim.py:225-286`).

**Side box (Grey 2, "Not covered by parity").** Armature, friction loss, and joint damping are placeholders until system identification (`sim/model.py:28-32`). Parity also says nothing about agreement with physical hardware, and none exists.

**Footnote** (in the caption, not the figure): "Exact text equality after Python's newline decoding; we call this exact-text parity rather than byte parity."

**Caption draft.**
> **Figure 6.** One generator writes both the inertial table and the MJCF model. Gate A regenerates the model in CI and requires exact text equality with the committed file, so a CAD change to any mass, centre of mass, or inertia fails until the model is regenerated. Gate B hashes the physics-relevant MJCF and flags policies trained on stale physics. Joint armature, friction loss, and damping remain placeholders until hardware system identification.

---

### fig07: Verification stack (`fig07_verification_stack`, 16:9, full width, Verification)

**Layout.** Five horizontal layers, cheapest at the bottom, with columns: trigger · artifact · count @ SHA · caught or encodes.

| Layer | Trigger | Artifact | Count @ SHA (seat) | Caught or encodes |
|---|---|---|---|---|
| 5 Adversarial council | each round | `reports/council-r*-tk1-cad-spec-*.md` | 12 rounds, 0 unanimous passes; R12 8/8/8 | Open: OPUS-R12-1; NEON-R12-1 = CARBON-R12-1 |
| 4 Generator parity | CI and gates | CSVs, inertials, MJCF, BOM, renders manifest, build.md torque strings | 195 files, 0 diffs after metadata filtering @ b3ff6c8; 195 files, manifest equal @ 744e8cc (Opus) | Stale prose (NEON-R12-4, CARBON-R12-2) |
| 3 Geometry | `python -m cad.check` | exact B-rep clash, 7 samples per joint, bolt, pin, waist, and eye checks | 138 poses, 0 problems @ b3ff6c8 (562 s) and @ 744e8cc (10 min 27 s, Opus) | |
| 2 Census tests | pytest | `tests/test_audit_20261207_cad.py:2870-2995`, `:3133-3256` | 753 tests: 748 passed, 5 strict xfail @ b3ff6c8 (Opus R11). R12 gate 5 pending at plan time. | Encodes OPUS-R11-1 / NEON-R11-1 as the K<sub>csk</sub> census |
| 1 Construction guards | every build | `flat_head`, `socket_head`, `output_screw` raise `ValueError`; M3×10 boundary witness | 7/7 mutants killed @ b3ff6c8 (Opus R11) | Guard gaps: OPUS-R12-3, NEON-R12-2 |

**Encoding.**
- Each layer's count chip uses Grey 1 text.
- Findings are chips on the right:
  - Bluish green for findings now encoded in tests.
  - Reddish purple, hollow, for findings that are open.
- A thin arrow from each open chip points down to the layer that would encode its fix. For example, OPUS-R12-1's proposed generic friction-vs-`torque_limit` test belongs in layer 2.

**Caption draft** (keep the seat and SHA on every count):
> **Figure 7.** Verification layers from cheapest (bottom) to most expensive (top), with representative counts and the findings each layer caught or now encodes. Counts are labelled with the commit and reviewer seat that produced them; the R12 test gate was still running when this figure was drafted.

---

### fig08: Mass budget (`fig08_mass_budget`, 4:3, single column, Architecture)

**Data.**
- **Caps** (`docs/plan.md`): leg_act 8.03, arm_act 3.12, structure 5.87, battery 1.50, electronics 1.66, head 0.23, phone 0.21, grippers 0.28, hardware 0.18, fasteners 0.80 kg. Sum: 21.88 kg.
- **CAD values.** Grouped by Lane A from the `cad.export` rollup and `tools/mass_table.csv`.
- **Totals row.**
  - 21.77 kg on CAD inertias (`tools.torque_check`, R11 and R12 gates).
  - 21.8 kg on legs, from `docs/plan.md:23`: 20.98 kg of parts plus 0.79 kg of fasteners.

**Encoding.**
- Horizontal Grey 1 bars for CAD mass, with a vermillion cap tick per row.
- Direct labels in the form "kg (percent of cap)".
- Rows sorted by cap.
- Any bar over its cap gets a vermillion outline and the word "over". Nothing is hidden.
- Annotate the 9.7 kg top module as the unit that swaps at the waist.

> [!WARNING]
> The R12 Carbon report mentions a "25.0 kg budget". It does not appear in `tools/torque_check.py` at the pinned SHA. Do not draw it unless a committed anchor is found.

**Caption draft.**
> **Figure 8.** CAD mass by group against the mass budget in the design plan. The mass table's `weighed_g` column is empty: nothing has been built or weighed.

---

### fig09: Fastener census (`fig09_fastener_census`, 16:9, full width or appendix)

**Data.** `cad/out/fasteners.csv` (60 data rows). Group by regex on the `fastener` column into:
- ISO 10642
- ISO 4762
- ISO 2338 dowels
- PEM clinch nuts
- nylocs
- DIN 125 / ISO 7089 washers
- DIN 988 shims
- other

**Encoding.**
- **Bars.** One stacked horizontal bar per family, with segments `order_1`…`order_4`. Segments use a neutral grey ramp (light to dark), which matches the hero's neutral build-order encoding.
- **Family colour.** Hue appears only as a 6 pt swatch before the family label: blue for ISO 4762, orange for ISO 10642, Grey 2 for the rest.
- **Mass.** A thin right-hand side bar shows Σ mass_g_each × qty.
- **Legged and wheeled counts.** Report `qty_legged` against `qty_on_robot` in the sidecar.

**Caption draft.**
> **Figure 9.** Planned fastener counts by standard and procurement order, with total mass. Counts are bill-of-materials quantities from the generator; nothing has been purchased.

---

### fig10: Review trajectory (`fig10_review_trajectory`, 16:9, appendix)

**Data.**
- `council_scores.tsv`, slice `tk1/cad-spec`, rounds 1–11: score and critical/major/minor counts for each seat.
- R12 from the three report files: 8/8/8, NEEDS_WORK, one major each. The TSV had no R12 rows at plan time.

**Encoding** (seats are not semantic categories, so the chart is monochrome):
- **Top panel.** Score from 1 to 10 for each seat. Opus: solid line with ●. Carbon: dashed line with ■. Neon: dotted line with ▲. All in ink. A PASS line at 10 in dashed bluish green.
- **Bottom panel.** Stacked bars per round: critical in vermillion and major in vermillion at 45% alpha, summed over seats.
- **Annotations.** The Opus scores of 3 in R2, R6, and R7, and "no unanimous pass in R1–R12".

**Caption draft.**
> **Figure 10.** Scores and severe-finding counts from three independent LLM reviewers over twelve review rounds of the CAD slice. Convergence is not monotone, and no round passed unanimously. Scores judge code and documents, not hardware.

---

## 3. Tables

All tables use booktabs (`\toprule`, `\midrule`, `\bottomrule`) with no vertical rules and no colour.
- **Numbers.** Right-aligned, with units in the header, not the cells. Keep "≤" and "≈" exactly as the source states them.
- **Provenance column.** One letter per row, plus a `file:line` anchor in an appendix footnote:

  | Letter | Label |
  |---|---|
  | C | committed-code |
  | T | committed-test |
  | D | docstring |
  | P | plan-doc |
  | G | reviewer-gate |
  | R | reviewer-probe |
  | A | author-check |

- **Open findings.** A dagger (†) marks a row with an open finding, and a table note names it.

**T1: torque schedule (`T1_torque_schedule`).** The rows are in the outline.
- **Placement.** The main text carries the nine robot rows: RS M4 outputs, A01, RS00 outputs, M3 8+ mm housings, M4 RS03 housings, M3 RS00 housings, EL05 outputs, W05 mounts, waist tabs. The eight bench rows and the special classes move to Appendix T1b.
- **Daggers.**
  - RS00 outputs: OPUS-R12-1, and NEON-R12-1 / CARBON-R12-1 on W06.
  - RS00 housings: NEON-R12-1 / CARBON-R12-1.
- **CVPR.** `table*`, `\footnotesize`. Columns: site · head · T · K<sub>s</sub>/K<sub>c</sub> · F<sub>s</sub>/F<sub>c</sub> · strip ratio (cap) · hold vs requirement · threadlocker · prov.
- **ICLR** (5.5 in). Drop the threadlocker column into a table note ("Loctite 243 unless marked"), and stack K and F as two-line cells. That gives 8 columns at `\footnotesize`.

**T2: nut-factor model (`T2_nut_factor_model`).** Four rows. Add one optional column, "author check (VDI split)", with 0.140 / 0.201 / 0.175–0.183 / 0.255–0.284, labelled A, and state the d<sub>h</sub> = 4.5 mm assumption in the note.

**T3: evidence ledger (`T3_evidence_ledger`).** Generated by concatenating the figure sidecars, plus a prose pass by the evidence agent. It goes in the appendix as `longtable`. Every number in the paper's prose appears here exactly once.

**T4: findings and status (`T4_findings_and_status`).** Six rows: three R11 majors marked addressed, two R12 majors marked open, and one grouped R12-minors row marked open. "Open" is set in italics. The status column header cites "the three R12 reports at 744e8cc".

---

## 4. Honesty checklist (run before any draft leaves Lane B)

1. The hardware sentence appears in the abstract, the introduction, the Figure 1 caption, and Limitations: nothing has been ordered, printed, machined, assembled, or torqued.
2. No "validated", "tested", "measured", or "proven" applied to model outputs. Use "computed", "checked by the generator", or "asserted by the census test".
3. Every reviewer-probe number is labelled as a probe. This covers the W06 0.741×, the L14 friction against `torque_limit` and the roll moments, and the 1.598–2.080 N·m window.
4. Council claims are stated plainly: R11 8/8/8 and R12 8/8/8, all NEEDS_WORK, with no unanimous pass in any cad-spec round.
5. MJCF parity is called exact-text parity, with a footnote on newline decoding.
6. Friction coefficients, the flange alloy (6061-T6 at 186 MPa), and the RS02/RS06 output thread depths are stated as assumptions or bench unknowns.
7. Every number in the prose has a T3 row with its SHA and anchor. Anything that changes on re-pin is refreshed from the sidecars, not retyped.
8. No absolute or home-directory paths anywhere in the paper, figures, sidecars, or BibTeX.
9. Citations use only verified keys from `_design_system/lit_deep_subsystems.bib` (P05: `vdi2015vdi2230`, `bickford2008bolted`, `kastner2023inserts`, `xie2020preloadcreep`, `seok2015cheetah`, `gilbert1988gjk`, `li2008exploded`, `agrawala2003assembly`). The ECSS handbook, ISO standards, MuJoCo, CadQuery, Motosh, and Junker stay "verify before use" until a verified entry exists. Never invent a DOI.

## 5. Build order

| Step | Job | Output |
|---|---|---|
| 1 | Lane A: census capture and mass rollup at the pinned SHA | `figures/data/census_sites.csv`, `figures/data/mass_groups.csv`, sidecars |
| 2 | Lane A: fig01 line art and dot projection | `figures/data/fig01_groups/*.svg`, `figures/fig01_hero_exploded_plate.pdf` |
| 3 | Plotting job: fig02–fig05 and fig08–fig10 from frozen data | PDFs and sidecars |
| 4 | Diagram job: fig06 and fig07 (matplotlib patches or TikZ, compiled in the figure-build step only) | PDFs and sidecars |
| 5 | Evidence agent: T3 from the sidecars, then a cross-check of the prose | `tables/T3_evidence_ledger.tex` |
| 6 | Writing agents (Lane B): prose, captions, and tables from steps 1–5 | `sections/*.tex` |
