# Plate specification: CAD and mesh renders

Total Kinematics Technical Series: 16 papers in 4 volumes.

This file sits alongside `tk_series.sty`, which covers page, type, colour and macros, and `tk_plot_style.py`, which covers data graphics, colour science and the `PLATE_SPEC` and `TK_PLATE_TONES` constants. Every hex value and dimension below also appears in one of those two files. `python3 tk_plot_style.py --audit` fails if this file stops quoting any tone-ramp or colormap hex.

A **plate** is a figure whose pixels come from robot geometry: a render of STEP, STL or MJCF data, with or without vector labels. Plots of numbers follow `tk_plot_style.py` alone.

**House principle: plates are drawn, not photographed.** Every plate in the series uses the same visual vocabulary:

- flat tone ramps
- ink silhouettes
- a white ground
- one quiet light

That makes 16 papers read as one body of work. It also means no plate can be mistaken for a photograph of hardware that does not exist.

Read section 1 before rendering anything.

---

## 1. Honesty rules

No physical robot hardware in the series has been ordered, printed or assembled, and plates must never suggest otherwise. These rules outrank every aesthetic rule in this file. Breaking one is a blocking defect (D-HONESTY in `visual_rubric.md`).

1. **Repository geometry only.**
   - Render the STEP, STL and MJCF files in the robot repositories at a pinned commit.
   - Upstream files may also be used if they are pinned by URL, tag or commit, and sha256, under a licence that permits it.
   - If a part is not modelled (wiring, tendons, fasteners left out of an assembly), it is not drawn. Say so in the caption when the omission matters.
2. **Pixels come from code.**
   - Every pixel is produced by a command recorded in the sidecar (section 11).
   - No hand retouching, painting, cloning or masking.
   - No generative imaging of any kind: no image generation, inpainting, outpainting, learned denoising or learned upscaling. Supersample instead (section 4).
3. **No staging.**
   - The ground is white.
   - No floors, horizons, studio sweeps, HDRI environments, reflections, props, people, hands, desks, workshop scenes or depth of field.
   - The only shadow allowed is the hero plate's computed contact shadow (section 6).
4. **No implied finish.**
   - Surfaces use the flat tone ramps of section 5.
   - No material textures, layer lines, brushed metal, carbon weave, decals or wear.
   - A plate shows design intent, not a manufactured object.
5. **Recorded poses.**
   - Joint angles come from repository data: `robot/assets/arm_poses.json`, the forward kinematics in `tkhand/cad/kinematics.py`, or a logged simulation state with its seed.
   - The sidecar names the source.
   - Never pose a robot by hand for drama.
6. **Simulation is labelled as simulation.** Filmstrip frames are rendered from the logged states of one recorded run, and their timestamps are simulation time.
7. **Captions say what the image is.**
   - Every plate caption contains the words "digital render" (in any case) and names the source geometry.
   - Hero plates add: "Not a photograph; no hardware has been ordered, printed or assembled."
   - Every paper also carries the `tkhonesty` box with `\tkhardwarestatement`.
8. **Credit what is not ours.**
   - This covers vendor geometry: RobStride parts in `robot/cad/vendor/robstride`, and SO-101 parts in `robot/cad/vendor/so101` (used under the terms of the `LICENSE` file there).
   - It also covers every upstream mesh.
   - Credit them in the caption and the sidecar, and never present them as Total Kinematics work.

---

## 2. Source inventory

Paths in the table are relative to each robot's repository. Elsewhere in this file, `<repo>/<path>` names a file in a given repository. The counts are from the inventory taken for this revision. Recount them at render time: the sidecar, not this table, is the record.

| Robot | Repository | Geometry | Also available |
|---|---|---|---|
| tk1 | `robot/` | `cad/out/step`: 85 STEP | `cad/out/dxf`: 48 DXF; `cad/out/drawings`: 56 PNG with `parts.csv`, `components.csv`, `fasteners.csv`; `assets/tk1.xml` (MJCF); `sim/model.py`; `assets/arm_poses.json`; `assets/inertials.json` |
| tk1, vendor | `robot/` | `cad/vendor/robstride`: 3 `.step`, 10 `.stp`; `cad/vendor/so101`: 4 `.step` | 12 vendor PDF manuals; the SO-101 `LICENSE` |
| hand1 | `tkhand/` | `stl/`: 54 STL in part folders, with `stl/manifest.csv` | `tools/guide/render.py` (the reference line-art renderer); `cad/kinematics.py` |
| glove1 | `glove1/` | `stl/`: 25 STL with `stl/manifest.csv` | design notes in `docs/` |
| dog1 | `dog1/` | `stl/`: 28 STL with `stl/manifest.csv`; `stl/step`: 28 STEP | `sim/model.py` |
| builds | `robotics-builds/` | none in the repository | amazinghand, hexapods, rocky-desk, so-101, stringman, xlerobot |

When a part exists as both STEP and STL, render from the STEP, tessellated at house tolerance (section 7). The creases come out cleaner.

---

## 3. Plate types

| ID | Plate | Final size (in) | Delivered as | Projection | Surface | Ink |
|---|---|---|---|---|---|---|
| P1 | Hero | 6.5 × 3.25 (2:1) | PNG, 600 dpi | perspective | continuous, albedo t1 | silhouette, optional creases |
| P2 | Line art | 4.6 or 6.5 wide | PDF: vector ink over a raster fill of at least 300 dpi | orthographic | four posterised tones | silhouette and creases |
| P3 | Exploded view | 6.5 wide | PDF | orthographic, house iso | four posterised tones | silhouette, creases, trace lines |
| P4 | Section or cutaway | 4.6 or 6.5 wide | PDF | orthographic | cap on cut faces, ghost for removed context | section outline |
| P5 | Signed distance | 4.6 or 6.5 wide | PDF (vector labels) over PNG, 300 dpi | orthographic | `tk_signed_distance`, unlit | silhouette, zero and threshold isolines |
| P6 | Field (FEA) | 4.6 or 6.5 wide | PDF over PNG, 300 dpi | orthographic | `tk_sequential` or `tk_diverging`, unlit | silhouette, isolines |
| P7 | Filmstrip | 6.5 × 1.3 (5:1) | PDF (vector time stamps) over PNG, 300 dpi | fixed simulation camera, perspective | house tones in MuJoCo | none added |
| P8 | Contact sheet | 6.5 wide | PDF | orthographic: iso, front, left, top | four posterised tones | silhouette and creases |

- **Default heights.** Height is free, but defaults to the golden ratio (0.618 of the width) for P2 to P6 and P8. That matches `tk_figure`.
- **Technical plates** are P2 to P6 and P8. They are always orthographic. Only P1 and the P7 simulation camera use perspective.
- **Opening figure.** The paper's first figure is either a P1 hero or a P8 contact sheet.

---

## 4. Canvas, resolution and line weights

**Widths.**
- Plates are exactly 4.6 in wide (the text measure, `\linewidth`) or exactly 6.5 in wide (the wide tier, `\tkwidewidth`). There are no other widths.
- Plates are produced at final size and included at that size. Never use `scale=` or `height=` in LaTeX: doing so would change every line weight and type size.

**Pixel sizes.**

| Plate | Final pixels | Render buffer (2× supersampling) |
|---|---|---|
| 4.6 in at 300 dpi, golden height | 1380 × 853 | 2760 × 1706 |
| 6.5 in at 300 dpi, golden height | 1950 × 1205 | 3900 × 2410 |
| P1 hero, 6.5 × 3.25 in at 600 dpi | 3900 × 1950 | 7800 × 3900 |
| P7 filmstrip, 6.5 × 1.3 in at 300 dpi | 1950 × 390 | 3900 × 780 |

**Rendering and colour.**
- **Resolution floor.** 300 dpi minimum (`MIN_DPI`); 600 dpi for the hero (`HERO_DPI`).
- **Supersampling.**
  - Render at 2× (`PLATE_SPEC["supersample"]`), composite onto white at that size, then downsample by area averaging (a box filter).
  - Do not use Lanczos: it rings beside ink lines.
- **Colour format.** 8-bit sRGB PNG with no alpha channel: flatten onto `FFFFFF` before saving.
  - Write no gAMA chunk.
  - Embed no ICC profile other than sRGB.
  - Never write JPEG.
- **Ground check.** Every pixel outside the subject is exactly `FFFFFF`. Only labels, overlays and the hero's contact shadow may mark the ground.

**Line weights.** Pixels = points × dpi / 72. Double these values in the supersampled buffer.

| Role | pt | px at 300 dpi | px at 600 dpi | Colour |
|---|---|---|---|---|
| Silhouette; section outline | 0.9 | 3.75 | 7.50 | tkink `15171C` |
| Crease | 0.5 | 2.08 | 4.17 | tkslatedeep `3A4150` |
| Ghost silhouette | 0.5 | 2.08 | 4.17 | tkslate `6A7282` |
| Alert outline | 0.5 | 2.08 | 4.17 | tkink `15171C` |
| Zero isoline | 0.6 | 2.50 | 5.00 | tkink `15171C` |
| Threshold isoline (dashed) | 0.5 | 2.08 | 4.17 | tkslatedeep `3A4150` |
| Leader | 0.4 | 1.67 | 3.33 | tkslatedeep `3A4150` |
| Hidden edge; exploded trace line (dashed) | 0.4 | 1.67 | 3.33 | tkslate `6A7282` |
| Scale bar | 1.2 | 5.00 | 10.00 | tkink `15171C` |
| Leader dot (diameter) | 1.6 | 6.67 | 13.33 | tkink `15171C` |

These match `LINE_WIDTHS_PT` in `tk_plot_style.py`.

---

## 5. Tone ramps

Tones run light to dark, t0 to t3. Python indexes them `TK_PLATE_TONES[name][0..3]`. The L* values are CIELAB lightness under D65, as reproduced by `--audit`.

| Ramp | Role | t0 | t1 (albedo) | t2 | t3 |
|---|---|---|---|---|---|
| neutral | custom parts, printed or machined; the default | `F3F5FB` 96.5 | `E3E5EB` 90.9 | `CCCFD4` 83.0 | `AEB1B6` 72.1 |
| subject | the part under discussion; one set per plate | `D9E2FF` 90.0 | `B6C6F1` 80.0 | `93A3CC` 67.1 | `6B7CA3` 52.0 |
| ghost | context: neighbouring assemblies, removed halves, envelopes | `F9FBFE` 98.5 | `F3F5F9` 96.5 | `ECEEF1` 94.0 | `E4E5E9` 91.0 |
| alert | interference or a violated limit, nothing else | `FFDBCD` 90.0 | `FFB597` 79.9 | `E6906D` 67.9 | `BF6F4E` 55.1 |
| metal | bought-in parts: actuators, servos, bearings, fasteners, boards | `EDEFF1` 94.4 | `D3D7DB` 85.8 | `B4BAC0` 75.2 | `959CA4` 64.0 |
| cap | section faces, flat, one tone | `E4EBFF` 93.1 | | | |

**Role notes.**
- **Subject vs alert.** Alert is lightness-matched to subject: L* 79.9 against 80.0 at t1, ΔE00 32.0. A violation therefore changes hue, not visual weight.
  - Because the two have the same lightness, any alert region that touches subject geometry gets a 0.5 pt ink outline, so it survives greyscale printing.
- **Metal vs neutral.** Metal colours what was bought, whatever its real finish. It is deliberately quiet: ΔE00 3.7 from neutral at t1.
  - Never ask the made/bought distinction to carry an argument; use subject for that.
- **Cap.** Cap faces are flat `E4EBFF` with no hatching, because hatching aliases at print size. Ink on cap measures 15.05:1.
- **Ghost.** Ghost geometry gets a 0.5 pt tkslate silhouette and no creases, so it recedes.

**Posterised plates (P2, P3, P4, P8).** These use the rule in `tkhand/tools/guide/render.py` (`TONES = 4`):

    lit  = clip(n · L_key, 0, 1)
    tone = min(floor((1 − lit) × 4), 3)

- t0 when lit > 0.75
- t1 when lit > 0.5
- t2 when lit > 0.25
- t3 otherwise

**Continuous plates (P1).**
- Albedo is t1 of the part's ramp.
- Set exposure so shaded surfaces stay within the ramp's L* span from t0 to t3, give or take 3.
- Only ink goes darker. No pixel inside the silhouette reaches `FFFFFF`.

---

## 6. Light

Camera space: x points right, y up, z towards the viewer. Values are shared with `PLATE_SPEC` and the tkhand renderer.

| Light | Direction (camera space) | Intensity |
|---|---|---|
| Key | (−0.45, 0.55, 0.70); normalised (−0.4511, 0.5514, 0.7018): upper left, towards the viewer | 1.0 |
| Fill | (0.55, −0.15, 0.82): opposite the key in azimuth, just below the axis | 0.35 of key (`fill_ratio`) |
| Ambient | none | 0.25 (`ambient`) |
| Specular | broad highlight, matte | 0.08 (`specular`) |

- **Posterised plates use the key only**, exactly as the tkhand renderer does. A second light breaks posterised tones into islands.
- **No rim light.** On a white ground a rim erases the edge the silhouette ink defines.
- **Hero contact shadow (P1 only).** The hero may carry one soft shadow beneath the subject.
  - Compute it from the geometry: ambient occlusion on an invisible ground plane, or a blurred silhouette projected from above.
  - Its darkest pixel is no darker than ghost t3 `E4E5E9` (L* 91.0), and it fades to `FFFFFF` well inside the frame.
  - The ground plane itself is never visible.

---

## 7. Edges and tessellation

- **Visibility.**
  - An edge is drawn only along the stretch the z-buffer says is visible, with a tolerance of 0.05 mm (`DEPTH_EPS`).
  - Creases are drawn only where the dihedral angle exceeds 28° (`CREASE_DEG`, `PLATE_SPEC["crease_deg"]`).
  - Both rules are the algorithm in `tkhand/tools/guide/render.py`. Keep the algorithm and change one colour: that renderer inks in `141414`, while series plates use tkink `15171C` (ΔE00 3.69 apart).
- **Weights and colours** are as in section 4: silhouettes 0.9 pt in tkink, creases 0.5 pt in tkslatedeep.
- **Hidden edges**
  - Hidden edges appear only on principal-view drawings in technical appendices, and only where they carry information.
  - They are 0.4 pt tkslate, dashed 1.6 / 1.2 pt.
- **Tessellation.** Tessellate STEP with an angular deflection of at most 0.2 rad (11.46°).
  - Facets on curved faces then stay well under the 28° crease threshold. The renderer's own comments note that facets on curved faces of the hand STLs differ by less than 12°.
  - Silhouettes must show no visible facets at final size.

---

## 8. Camera and composition

- **Projection.** Every technical plate is orthographic. Only the hero and the filmstrip camera use perspective.
- **House iso.** The camera sits along (1, −1, 0.6) from the subject's centre, with Z up. This is `VIEWS["iso"]` in `robot/cad/lib/render.py`.
  - Its elevation is 22.99°, lower than true isometric (35.26°), so it shows more of the front and side faces and less of the top.
  - Because it is not isometric, captions call it an "orthographic three-quarter view", never "isometric".
  - Companion views: `iso_back` (−1, 1, 0.6), `iso_left` (1, 1, 0.6), front, left, top.
  - Every plate of one robot in one paper uses the same view direction.
- **Hero (P1).**
  - Perspective with a vertical field of view of 20° or less: a long lens, little distortion.
  - Camera elevation between 10° and 25°.
  - Subject centred or on a vertical third, with calm white space around it, and never cropped.
- **Filmstrip (P7).** One fixed camera with a vertical field of view of 30° or less. It does not move during the strip.
- **Framing.** The subject's bounding box fills 78 to 86% of the limiting frame dimension (`PLATE_SPEC["frame_fill"]`).
  - Every margin is at least 6% of the frame's shorter side (`min_margin_frac`).
  - Place the subject a little above the geometric centre, at the optical centre.
- **Cropping.** Detail plates may crop, and the caption then says "detail". No other plate crops its subject.
- **Contact sheets (P8).**
  - One scale (mm per inch) for every view on the sheet, stated once.
  - Third-angle arrangement: top above front, left to the left of front, iso in the free quadrant.
  - Views share baselines. Whitespace separates them; there are no boxes or rules.
- **Multi-panel plates.**
  - Gutters are at least 9 pt.
  - Panel letters are bold lowercase 8 pt Inter at the top left (`tk_panel_label`).
  - Plates have no frame, border, rounded corners or drop shadow.

---

## 9. Annotation

Labels are vector text added after rendering, never baked into the raster. The pipeline:

1. Place the plate at exact size with `tk_figure` and `imshow(..., interpolation="none")`.
2. Annotate it with the `tk_plot_style.py` helpers.
3. Save with `save_tk_fig`.

**Type.**
- Inter: the same face as `\tkfigfont`.
- 8 pt for labels; 7 pt for ticks, scale bars and dense callouts (`FONT_SIZES_PT`).
- Labels are tkink; secondary text is tkslatedeep. The data colours for series 2 to 6 never carry text.
- Sentence case with no closing full stop. Units take a space: "20 mm".
- No titles inside plates; the caption does that work.

**Leaders.** Use `tk_annotate`.
- A 1.6 pt ink dot sits on a visible surface of the part.
- A 0.4 pt tkslatedeep leader runs at 0°, 30°, 45° or 60° from horizontal (`snap_leader`). Mirrored angles are allowed; vertical leaders are not.
- Labels sit in aligned columns in the white margin, spaced by `spread_labels`.
- Leaders never cross each other or a label, and cross a silhouette only at their anchor.
- Use at most six text callouts. Beyond six, use numerals with a key in the caption.

**Scale bars.**
- Only on principal orthographic views (front, left, top, back) and sections, where every image-plane length is true. Never on the house iso or on a perspective view.
- Length is a round value (1, 2 or 5 × 10ⁿ mm), 15 to 25% of the plate width.
- A 1.2 pt tkink bar with 0.6 pt end ticks 3 pt tall, label centred above in 7 pt.
- Sits at the lower right, inside the margin.

**Axis triads.**
- 0.25 in arms at 0.9 pt.
- X tkvermilion, Y tkgreen, Z tkcobalt: the robotics convention that X, Y, Z are red, green, blue, mapped onto the house palette.
- Axis letters are italic 7 pt tkink, since vermilion and green fall below 4.5:1 for text.

**Overlays.**
- Trajectories and envelopes drawn over a plate use the data cycle colours and dash patterns at 1.2 pt (`TK_CYCLE`, `TK_DASHES`).
- Envelopes are filled ghost with a 0.5 pt tkslate outline.

---

## 10. Colour-mapped plates (P5, P6)

**Maps.** `register_tk_colormaps()` registers `tk_sequential`, `tk_diverging`, `tk_signed_distance` and `tk_categorical`, each with an `_r` reversal. NaN values are transparent and so show as white.

**Stops.** Equally spaced, and interpolated in CIELAB to 256 entries.

`tk_sequential`: white to deep cobalt for non-negative magnitudes. L* falls monotonically.

| Stop | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| hex | `FFFFFF` | `DDE1ED` | `BCC4DC` | `9BA7CA` | `798CB9` | `5671A7` | `2C5896` | `1A467D` | `043565` |
| L* | 100.0 | 89.6 | 79.2 | 68.7 | 58.3 | 47.7 | 37.3 | 29.6 | 22.0 |

`tk_diverging` = `tk_signed_distance`: vermilion through white to cobalt, for signed fields. Mirrored stops agree in L* to within 0.23.

| Stop | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| hex | `9C3609` | `B65E3A` | `CD8567` | `E1AD98` | `F2D5CA` | `FFFFFF` | `D7DBEA` | `AFB8D5` | `8697C0` | `5D76AB` | `2C5896` |
| L* | 37.4 | 49.8 | 62.3 | 74.9 | 87.4 | 100.0 | 87.5 | 74.9 | 62.5 | 49.8 | 37.3 |

**Sign.**
- Negative values (vermilion) mean interference; positive values (cobalt) mean clearance.
- `trimesh.proximity.signed_distance` returns positive values inside a mesh, so negate it.

**Limits.**
- Diverging maps use symmetric limits ±L (`symmetric_limits`). L is a round number at or above the largest |value|, and the caption states it with units.
- Sequential maps start at zero (white) unless the caption says otherwise.

**Isolines.**
- The zero isoline is 0.6 pt tkink, solid.
- At most one threshold isoline (for example a design clearance), 0.5 pt tkslatedeep, dashed, with its value in the caption.
- These match the reach-margin panel of `tk_plot_style.py --demo`.

**Unlit colour.** Render colour plates unlit (pyvista `lighting=False`). Shading would change the colour and so misreport the value. Shape comes from the silhouette and crease ink.

**Colorbar.** Use `tk_colorbar`: thin and frameless.
- Ticks at −L, 0 and +L, plus the threshold, in 7 pt tkslatedeep.
- The label, with units, in tkink.

**Banned maps.** Never jet, rainbow, hsv, turbo or any map outside the house set, viridis included: one series, one vocabulary.

**FEA plates (P6).**
- Only when a paper reports a solver run whose input deck, mesh and output are in a repository at a pinned commit.
- The caption names the solver, element type, loads, constraints and units.
- No such run is referenced by this specification.

---

## 11. Output files and the sidecar

**Path.** `figures/plates/<robot>-<subject>-<view>.<ext>` inside each paper's repository, in lowercase ASCII with hyphens.
- `robot`: `tk1`, `hand1`, `glove1`, `dog1`, or a build name from `robotics-builds/`.
- `view`: `iso`, `iso-back`, `iso-left`, `front`, `left`, `top`, `back`, `section-x`, `section-y`, `section-z`, `exploded`, `hero` or `film`.

**Formats.**
- **PDF** for line art, exploded views, sections and contact sheets (P2, P3, P4, P8).
- **PNG** for the hero (P1), which carries no labels.
- **Colour plates and filmstrips (P5, P6, P7)** ship as a PDF with vector text wrapped around a 300 dpi raster.
- `save_tk_fig` writes both PDF and PNG with deterministic metadata.
- **SVG is only an intermediate**, because Tectonic cannot include it.
  - Convert it with `rsvg-convert -f pdf` or `cairosvg`.
  - Scale the viewBox to the final width and set strokes so that `stroke_px = weight_pt × viewBox_width_px / (width_in × 72)`.

**Sidecar.** Every plate has a sidecar `<stem>.plate.json`.
- All paths are repository-relative; absolute paths are a defect.
- Angle brackets mark values filled in at render time.

```json
{
  "schema": "tk-plate/1",
  "stem": "hand1-<subject>-iso",
  "type": "P2",
  "honesty": "digital render of repository geometry; not a photograph",
  "sources": [
    {"repo": "tkhand", "commit": "<40-hex commit>", "path": "stl/<part>.stl",
     "sha256": "<64-hex digest>", "licence": "<licence or 'original'>"}
  ],
  "pose": {"source": "cad/kinematics.py", "joints_rad": {"<joint>": "<value>"}},
  "camera": {"projection": "orthographic", "direction": [1.0, -1.0, 0.6],
             "up": [0.0, 0.0, 1.0], "fovy_deg": null},
  "lights": {"key_camera": [-0.45, 0.55, 0.70], "fill_ratio": 0.35,
             "ambient": 0.25, "specular": 0.08},
  "tones": {"default": "neutral", "subject": "subject", "context": "ghost"},
  "edges": {"crease_deg": 28.0, "depth_eps_mm": 0.05,
            "silhouette_pt": 0.9, "crease_pt": 0.5},
  "colormap": null,
  "output": {"width_in": 4.6, "height_in": 2.843, "dpi": 300,
             "supersample": 2, "formats": ["pdf", "png"]},
  "command": "<exact command line, repository-relative paths>",
  "tools": {"python": "<x.y.z>", "trimesh": "<x.y.z>", "tk_plot_style": "<x.y.z>"}
}
```

For colour plates, `colormap` becomes:

```json
{"name": "tk_signed_distance", "limits": ["-<L>", "<L>"], "unit": "mm",
 "isolines": [0.0, "<threshold>"], "sign": "negative = interference"}
```

**Reproducibility.** Rerunning `command` from a clean checkout at `commit` reproduces the PNG with a maximum per-channel difference of 1.

---

## 12. Placing plates in LaTeX

```latex
% text measure, 4.6 in
\begin{tkplate}
  \includegraphics[width=\linewidth]{figures/plates/hand1-<subject>-iso.pdf}
  \caption{...}\label{fig:<stem>}
\end{tkplate}

% wide tier, 6.5 in, centred over the measure
\begin{tkplate}
  \tkwidegraphic{figures/plates/dog1-<subject>-left.pdf}
  \caption{...}\label{fig:<stem>}
\end{tkplate}

% hero, in flow after the title block
\tkteaser[fig:hero]{figures/plates/tk1-<subject>-hero.png}{\tkwidewidth}{...}
```

- **Drafts.** A draft may reserve a plate's space with `\tkplaceholder{<width>}{<height>}{<stem>}`.
  - It raises a package warning on purpose, so no release build can contain one.
- **No boxes.** Never put a plate inside `tkinvariant`, `tkhonesty` or any other box: plates float free on white.

---

## 13. Renderer notes for the build lane

These recipes are for whoever renders the plates. This specification was written without running any of them.

- **Line art (P2, P3, P8).** `tkhand/tools/guide/render.py` is the reference implementation.
  - It uses trimesh, orthographic projection, a numpy z-buffer, four posterised tones, and silhouettes plus creases above 28°, inked only where visible.
  - To generalise it to STEP, tessellate at house tolerance, set the ink to `15171C` and take the tones from `TK_PLATE_TONES`.
- **Hidden-line drawings.** `robot/cad/lib/render.py` exports CadQuery SVG for `iso`, `iso_back`, `iso_left`, `front`, `left` and `top`, and builds a `contact_sheet`.
  - For print, keep its vector SVG (converted to PDF) rather than the raster it makes for previews.
  - Restyle the strokes as in section 7.
- **Continuous and colour plates.** Use pyvista off screen.
  1. Create `pv.Plotter(off_screen=True, lighting="none", window_size=...)` and call `enable_parallel_projection()` for orthographic plates.
  2. Add the key and fill as `pv.Light(..., light_type="camera light")`.
  3. Add the mesh with `add_mesh(mesh, color=<t1>, ambient=0.25, specular=0.08, smooth_shading=True)`.
  4. Draw creases from `extract_feature_edges(feature_angle=28)`, and silhouettes through the `silhouette={...}` argument of `add_mesh`.
  5. For colour plates, add `lighting=False`, `cmap` from `tk_colormaps()` and `clim=(-L, L)`.
  6. For supersampling, use either `enable_anti_aliasing("ssaa")` or a 2× window downsampled by area. Record which one in the sidecar.
  - pyvista line widths are buffer pixels: `width_px = weight_pt × dpi × supersample / 72`.
- **Signed distance (P5).**
  - Evaluate `trimesh.proximity.signed_distance(A, B.vertices)` and negate it.
  - Map the result onto B's surface, then repeat the other way round.
  - Batch the query points for large meshes.
- **Sections (P4).**
  - `trimesh.intersections.slice_mesh_plane(mesh, plane_normal, plane_origin, cap=True)` gives capped solids; cap faces take `E4EBFF`.
  - `mesh.section(plane_origin=..., plane_normal=...)` gives 2-D outlines.
- **Filmstrip (P7).** Use `mujoco.Renderer(model, height, width)`.
  1. Turn off the skybox, reflection, shadow and fog flags, for example `renderer.scene.flags[mujoco.mjtRndFlag.mjRND_SKYBOX] = 0`.
  2. Hide the floor (by geom group, or rgba alpha 0).
  3. In the render script, never in the model file, recolour geoms to their ramp's t1 through `model.geom_rgba` and set `model.mat_reflectance` to zero.
  4. Render RGB, then call `enable_segmentation_rendering()` and render again. Pixels whose object id is −1 are background and become `FFFFFF`.
  5. Composite at 2× and downsample.
  - The strip is five frames at equal simulation-time intervals, 1.25 × 1.3 in each, with 1/16 in (4.5 pt) gutters.
  - Each frame carries a 7 pt tkslate time stamp ("t = <time> s") at its lower left, added as vector text (section 9).

---

## 14. Art direction by robot

Each description below paraphrases that robot's own README. Draw only what is modelled.

**tk1** (repository `robot/`). Total Kinematics' first humanoid, built in modules. The top half (torso, arms, head, power, computer) bolts at the waist onto a stand, a wheeled base or legs.
- **Organising idea: modularity at the waist.** The signature plate is a P3 exploded view that separates the top half from its mount along Z, with trace lines at the waist interface.
- **Hero.** A front-left three-quarter view of the modelled upper body.
- **Bought-in parts.** RobStride actuators, SO-101 gripper parts and every other modelled bought-in part take the metal ramp.
- **Existing drawings.** The 56 PNGs in `cad/out/drawings` are build documents, not plates. Re-render from STEP in house style.
- **Poses and motion.** Poses come from `assets/arm_poses.json`; filmstrips from `assets/tk1.xml` through `sim/model.py`.

**hand1** (repository `tkhand/`). A standalone, 3D-printed, tendon-driven hand and forearm with 18 independently actuated degrees of freedom, comprising 54 printable part files.
- **Default plate: P2 line art.** The house renderer was born here.
- **Signature.** Palmar and dorsal principal views side by side at one scale, with a scale bar. Finger details at 4.6 in.
- **Poses** use the forward kinematics in `cad/kinematics.py`, which the README says the app and the clash test share.
- **Clearance plates** name the pose and the part pair.

**glove1** (repository `glove1/`). A wearable hand interface with 13 degrees of freedom, built around thirteen DYNAMIXEL XL330-M077-T servos. Nine sit on a deck on the back of the hand and drive three finger arms through pushrods; four work the thumb. Its README states that nothing has been built.
- **Signature.** A top view of the servo deck, and a side elevation following one pushrod chain as subject.
- **Tones.** Servos take metal; arms and pushrods take neutral.
- **No human hand** unless a hand mesh exists in a repository. If one does, it is ghost and labelled as a reference mesh.

**dog1** (repository `dog1/`). A quadruped with 12 actuated joints, coaxial five-bar legs and rope capstans.
- **Signature.** An orthographic left elevation with a scale bar, so the five-bar linkage reads as a mechanism.
- **Gait filmstrips** come from a logged run of `sim/model.py`, filmed side-on by a fixed camera.
- **Source files.** Render from `stl/step` in preference to the STL.

**robotics-builds** (repository `robotics-builds/`). The amazinghand, hexapods, rocky-desk, so-101, stringman and xlerobot builds. The repository holds no meshes.
- **Upstream geometry.** A plate needs upstream geometry pinned by URL, tag or commit, and sha256, with its licence. The caption credits the upstream project.
- **Style.** Render in exactly the house style, so the series reads as one. Never imply that Total Kinematics designed it.

---

## 15. Captions

```latex
\caption{<One sentence: what the reader should see.> Digital render of
  <robot> <part or assembly> from repository geometry (<repo>/<path>,
  commit <7-hex>); orthographic three-quarter view. <Tone key when not
  the default: blue, part under discussion; grey, context.> <Colour scale:
  limits $\pm L$~mm, negative values are interference.> <Credit for vendor
  or upstream geometry.>}
```

- **Hero captions** add: "Not a photograph; no hardware has been ordered, printed or assembled."
- **Filmstrip captions** name the run (commit, seed) and the frame interval in simulation time.
- **Caption style.** Captions describe; they do not sell. No "stunning", "state-of-the-art" or "revolutionary".

---

## 16. QA checklist, per plate

1. The sidecar exists, every path in it is repository-relative, and the commit and every sha256 are filled in.
2. The width is exactly 4.6 in or 6.5 in. The hero is 6.5 × 3.25 in and the filmstrip 6.5 × 1.3 in.
3. Resolution is at least 300 dpi, or 600 dpi for the hero. The PNG is RGB with no alpha and no JPEG step anywhere.
4. The four corner pixels and every ground pixel are exactly `FFFFFF`. Only labels, overlays and the hero's contact shadow may mark the ground.
5. Every fill comes from section 5, a house colormap or the palette. Anti-aliased edge pixels are the only exception.
6. The silhouette width measures 0.9 pt (3.75 px at 300 dpi), give or take one pixel.
7. The bounding box fills 78 to 86% of the limiting dimension, and every margin is at least 6%.
8. Labels are Inter at 7 or 8 pt. There is no title in the plate. Leaders snap to house angles and nothing crosses.
9. Scale bars appear only on principal views and sections.
10. Colour plates: limits are symmetric and stated, the zero isoline is present, the plate is unlit and the sign convention is in the caption.
11. Subject and alert regions stay distinct in a greyscale proof (ink outline present).
12. The caption contains "digital render" (in any case), the source and the commit. The hero caption carries the not-a-photograph line.
13. Rerunning the sidecar command reproduces the PNG within one level per channel.
14. Plates of the same robot in one paper share view direction, light rig and scale conventions.

---

## 17. Never

- Generated, upscaled, inpainted, denoised-by-network or hand-retouched pixels.
- Photo-real materials, floors, environments, props, people, or depth of field.
- Gradients, vignettes, glows, bevels, drop shadows, reflections, or default viewer lighting.
- The MuJoCo checker floor or skybox. Screenshots of CAD or simulator windows.
- Purple, neon, or saturated fills on geometry. Rainbow-family colormaps.
- Text in a plate beyond labels, scale bars and colorbar ticks. Titles, logos, watermarks.
- Arrowheads on callouts: leaders are plain lines ending in a dot.
- Perspective on technical plates; scale bars on iso or perspective views.
- JPEG, alpha channels, or scaling a plate in LaTeX.
- A plate of hardware described as if it exists.
