# Paper 03, round 6: blind visual, typographic, layout, figure and pre-gate audit (Opus seat, A1–A3)

## 0. Header

| Field | Value |
|---|---|
| Paper | `tk2026p03`: *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra: Queueing-Theoretic Capacity Bounds, macOS Compute Isolation, and Role-Specialized Automated Monograph Synthesis* (running head "Two-Lane Scaling and PaperOrchestra", `main.tex:44`) |
| Artifact | `main.pdf`, SHA-256 `157f6a44fe12cfba5703638d1630b885e677b13345774caf5699add3c3d36992`, 47 pages, 612 × 792 pt |
| Seat | Opus. Owns A1 (typography and typesetting), A2 (layout, hierarchy and whitespace) and A3 (figures, plates and data graphics). May file a blocking defect of any class. |
| Reviewer | Antigravity review sub-agent; model Claude Opus 5.5 (Max), as reported by the runtime |
| Round, date | Round 6 (from the brief), 2026-12-09 |
| Blindness | Nothing under `reviews/` was read, opened, listed or searched. The only contact was creating this file. No earlier scorecard, revision response or other seat's score was seen. |
| Isolation | No file in the paper directory or in `_design_system/` was edited (report §2). Builds and probes ran in a scratch mirror under the system temp directory, with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1` and `python3 -B`. The mirror was deleted after the end-state checks. Toolchain: Homebrew `tectonic` 0.17.0; PyMuPDF in a scratch virtualenv. |
| Paths | Relative to the paper directory `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/`. Paths that start `_design_system/` are relative to the `papers` repository root. |
| Keys | s00 = `sections/00_meta_and_abstract.tex`, s01 = `sections/01_introduction.tex`, s02 = `sections/02_related_work.tex`, s03 = `sections/03_two_lane_capacity_model.tex`, s04 = `sections/04_workstation_invariants.tex`, s05 = `sections/05_empirical_scaling_evaluation.tex`, s06 = `sections/06_multi_family_paperorchestra.tex`, s07 = `sections/07_limitations_and_conclusion.tex`, s08 = `sections/08_appendices.tex`; sty = `_design_system/tk_series.sty`. |
| Coordinates | PDF points from the top-left corner, y downward. Text positions are baselines unless stated. Loose-line y is the bottom of the word boxes. Runt (x, y) is the top-left of the word box. Text block: y 90.3 (top of the first line) to 698.7 (last baseline). Measure: x 140.4–471.6 (4.6 in). Wide tier: x 72–540 (6.5 in). |

---

## 1. Verdict: NEEDS_REVISION

| Axis | Owner | Score | Weight | Weighted | Status |
|---|---|---|---|---|---|
| A1 Typography and typesetting | Opus | **8.9** | 0.10 | 0.890 | scored here |
| A2 Layout, hierarchy and whitespace | Opus | **9.0** | 0.10 | 0.900 | scored here |
| A3 Figures, plates and data graphics | Opus | **8.9** | 0.15 | 1.335 | scored here |
| A4 Narrative architecture | Neon | 9.2 | 0.10 | 0.920 | placeholder, not a score |
| A5 Sentence-level clarity | Neon | 9.0 | 0.10 | 0.900 | placeholder, not a score |
| A6 Evidence fidelity | Carbon | 8.5 | 0.20 | 1.700 | placeholder, not a score |
| A7 Citation-F1 | Carbon | 9.0 | 0.10 | 0.900 | placeholder, not a score |
| A8 Technical rigour | Reviewer-2 | 9.0 | 0.15 | 1.350 | placeholder, not a score |

```
weighted = 0.890 + 0.900 + 1.335 + 0.920 + 0.900 + 1.700 + 0.900 + 1.350 = 8.895
cap      = min(score) + 0.5 = 8.5 + 0.5 = 9.0
overall  = min(8.895, 9.0) = 8.895        (provisional: A4-A8 are placeholders)
```

**Robust bound.** A1 = A3 = 8.9 caps the overall score at 9.40, whatever A4–A8 score. This pass cannot converge.

| Condition (rubric §4) | Holds? | Why |
|---|---|---|
| C1: every pre-gate check passes | Yes | G1–G10 pass (report §3) |
| C2: no blocking defect open | **No** | D001 (D-FACT, filed by Opus) is open |
| C3: every axis at least 9.0 | **No** | A1 8.9, A3 8.9 |
| C4: overall at least 9.5 | **No** | At most 9.40 for any A4–A8 |

**Summary.**

The build is clean. G1–G10 pass, and the 1563-line log is byte-identical across four builds with zero hits for the rubric patterns. A rebuild with the artifact's timestamp reproduces `main.pdf` byte for byte.

The book also sets well:
- intended faces only, with correct dashes, units and maths
- booktabs tables with decimal-aligned columns
- 21 of 22 floats on the page of their first reference or the next
- rationed callouts and an untouched page grid

Three things stop convergence:

1. **D001 (blocking).** `sections/08_appendices.tex:240` says Figures 1 and 5 have "synchronized standalone vector mirrors". The Figure 5 mirror differs from the printed figure in height and wording, and both mirrors draw the lane symbol as a Latin italic *L*, not ℒ. Deleting the clause closes it.
2. **M001.** Table 15 floats two pages past its only reference.
3. **A1 and A3 each sit 0.1 below 9.0.** The cause is about twenty small issues, all fixable in content without touching the frame:
   - 15 loose lines and 6 runts
   - 4 bad breaks
   - data drawn at 0.8 pt instead of the house 1.2 pt
   - a star glyph that differs from the text's
   - 5.5 pt scripts
   - squeezed headings in Figure 5

---

## 2. Pinning

| Item | Start of pass | End of pass (after this file was written) |
|---|---|---|
| `main.pdf` SHA-256 | `157f6a44fe12cfba5703638d1630b885e677b13345774caf5699add3c3d36992` (checked at the start and again before writing) | Identical: `157f6a44fe12cfba5703638d1630b885e677b13345774caf5699add3c3d36992` |
| Page count | 47, all 612 × 792 pt | 47, all 612 × 792 pt |
| Paper sources (29 files) | `332b603792661ff9197772d9ff8b4517f24d693e71a5c154fd434303a1e52b7f` | Identical: same 29 files, same digest |
| Design system (10 top-level files) | `e1db77c26c518fcd2e9eedb58d10de4c1835d176e3d7b274111967882b9ad1ba` | Identical: same 10 files, same digest |
| `tk_series.sty` | Relative symlink to `../../_design_system/tk_series.sty`; target SHA-256 `0c677a3c05885b8aed73c6731f41892cd7435198d95a15dea10bc975c741e048` | Unchanged: same symlink, same target SHA-256 |
| `paper_meta.json` | `8cda3e50ff7acf7703c16d6fe6abc9796bf8620c2a45d1dd5a8ae5954b2ead29` | Unchanged: same SHA-256 |

**What the two digests cover.**
- Each digest is the SHA-256 of a sorted `shasum -a 256` listing.
- **Paper sources (29 files):** `main.tex`; `sections/` (nine `.tex` files and `manifest.json`); `figures/` (five figure scripts, `p03_common.py`, `gen_figures.py`, `figure_manifest.json`, five PDFs and five PNGs). The listing writes paths as `main.tex`, `sections/…` and `figures/…`.
- **Design system (10 files):** `cad_plate_spec.md`, `lit_deep_subsystems.bib`, `lit_deep_subsystems.json`, `master_references.bib`, `master_references_audit.md`, `smoke_test.tex`, `tk_plot_style.py`, `tk_series.sty`, `validate_bib.py`, `visual_rubric.md`. The listing writes paths as `./…`.

**Process note: no commit pins this pass.**
- `papers` HEAD is `181f51da3daaa14862d1387014be26ce0ac126b4`.
- But `main.tex`, `sections/`, `figures/` and `_design_system/` are all untracked (`git status` shows `??`), so HEAD does not identify what was reviewed.
- The rubric expects one commit SHA per pass (§1 "Blind"; §12 `commit`).
- Before round 7, commit the paper and the design system, or record the digests above with the scorecard.

---

## 3. Automated pre-gate

### 3.1 G1: builds and log

**How the clean build was made.** The sources are untracked, so no git checkout can reproduce them. The clean build used a fresh mirror instead:
- exactly the 29 paper files, the 10 design-system files and the relative `tk_series.sty` symlink
- laid out as `vol1-multi-agent/<paper>/` beside `_design_system/`
- no intermediates

| Run | Where | Command | Exit | Wall time | stdout `warning:` / `error:` lines |
|---|---|---|---|---|---|
| Cold | fresh mirror | `tectonic --print --keep-logs --keep-intermediates main.tex` | 0 | 19.7 s | 0 / 0 |
| Warm | same directory, intermediates present | same | 0 | 13.7 s | 0 / 0 |
| Literal 1 | fresh mirror | `tectonic --keep-logs main.tex` | 0 | 19.8 s | 0 / 0 |
| Literal 2 | another fresh mirror | `tectonic --keep-logs main.tex` | 0 | 20.2 s | 0 / 0 |

**The log.** `main.log` has 1563 lines and is byte-identical across the four runs.

| Rubric G1 pattern | Hits |
|---|---|
| `^!` | 0 |
| `Warning` | 0 |
| `Overfull \\[hv]box` | 0 |
| `Underfull \\[hv]box` | 0 |
| `Missing character` | 0 |

- The only case-insensitive "warning" is log line 769, a package banner: `Package: infwarerr 2019/12/03 v1.5 Providing info/warning/error messages (HO)`.
- No rerun request: rerunfilecheck reports `main.out` unchanged.
- 0 `tk_series Info: … not found` lines.

**Reproducibility.** Built with `SOURCE_DATE_EPOCH=1796834857` (the artifact's CreationDate, 2026-12-09T16:47:37Z), the rebuild is byte-identical to the reviewed `main.pdf`.

**PDF metadata.**
- PDF 1.5; Producer `xdvipdfmx (0.1)`; Creator `LaTeX with hyperref`
- Title set; Author "Total Kinematics Technical Series Contributors"
- no XMP stream, and no paths

**G1 relies on one documented option (S7).**
- `main.tex:7` passes `warnings-off={mathtools-colon,mathtools-overbracket}` to unicode-math.
- In a scratch copy without that line, the build still exits 0 with a clean stdout. But the log gains two `Warning` lines, which would fail G1:
  - line 1382: unicode-math takes `\overbracket` and `\underbracket` from mathtools
  - line 1389: unicode-math will overwrite mathtools' `\dblcolon`, `\coloneqq`, `\Coloneqq` and `\eqqcolon`
- I pass G1 because the option is a documented package interface, not a box or badness hack. The cause sits in the design system (S7).

### 3.2 Gates G1–G10

| Gate | Result | Detail |
|---|---|---|
| G1 Build | PASS | See report §3.1. |
| G2 Figures | PASS | Five figures, each 6.5 in wide at native size: Fig 1 TikZ 6.50 × 3.25 in (the hero size); Fig 2 PDF 6.50 × 3.45 in via `\tkwidegraphic` (s03:200); Fig 3 PDF 6.50 × 2.85 in (s05:20); Fig 4 PDF 6.50 × 5.15 in (s05:161); Fig 5 TikZ 6.50 × 3.20 in. No raster is placed, no `scale=` or `height=`, no plates. |
| G3 Paths | PASS | The rubric pattern finds 0 hits in the 20 text files of the paper directory (`main.tex`, `paper_meta.json`, 9 section files, `sections/manifest.json`, 7 Python files, `figures/figure_manifest.json`; `reviews/` and `pages/` excluded) and in `_design_system/master_references.bib`. `\input` paths are relative, and `main.tex:77` reads `\bibliography{../../_design_system/master_references}`. The PDF metadata holds no path. |
| G4 Lexicon | PASS | 0 banned words and 0 leakage terms in `main.tex` and `sections/*.tex`, comments excluded. The process-leakage smell does not apply, because agent lanes are the paper's subject. |
| G5 Palette | PASS | The `.tex` uses only `tk` tokens and mixes of them. All five figure PDFs have Creator `tk_plot_style 1.0 (Total Kinematics Technical Series)` (Producer Matplotlib 3.11.2). `6366F1`, `8B5CF6` and `FBF9F5` appear nowhere. |
| G6 Honesty | PASS | `main.tex:64-66` puts a `tkhonesty` box with `\tkhardwarestatement[monograph]` on p2, above §1 (heading top y 212). The optional noun is part of the sty interface (sty :43, :671). There are no plates, so no "digital render" captions or sidecars are due. |
| G7 Cross-references | PASS | 5/5 figures, 17/17 tables and 4/4 invariants are labelled and cited at least once. 0 `\tkplaceholder`. 11 section labels are uncited, which is allowed. The log has no undefined references. |
| G8 Style audit | PASS | `python3 -B tk_plot_style.py --audit` (design-system mirror) prints "73 checks, 0 failed" and exits 0. The scratch virtualenv and the system Python agree. |
| G9 Bibliography | PASS | `python3 -B validate_bib.py` prints `STATUS PASS` (255 entries) and exits 0. 67 distinct cited keys produce 67 `\bibitem`s, all from the master bibliography. |
| G10 Fonts | PASS | Table 17 (p47, `\tkfontreport`, s08:230) shows Libertinus Serif, Libertinus Serif Display, Inter, Inconsolata and Libertinus Math. The log has 0 `tk_series Info: … not found` lines. |

### 3.3 Further probes

| Probe | Result |
|---|---|
| `/SMask` | 0 |
| Type 3 fonts | 0 |
| DejaVu and faux italic mono | 0 DejaVu faces; 0 slanted font matrices |
| Embedded faces | Libertinus Serif Regular, Italic and Semibold; Libertinus Serif Display (pp1, 47); Libertinus Math; Inter Regular, Italic and SemiBold (TikZ figures pp3, 30; Table 17 p47); Inter from the Matplotlib figures (pp14, 20, 24, with Bold panel letters); Inconsolatazi4 Regular (e.g. paths on p16) and true Bold (p46) |
| Links | 63 external URIs, all `https://` with ASCII colons; 271 internal links |
| Bounds | Spans from `get_text('dict', clip=INFINITE_RECT())` and rects from `get_drawings()`: 0 outside the page or the 72–540 pt tier. Only these lie outside the 140.4–471.6 pt measure: hanging section numbers (x 115.8–128.4); running heads (y 50.1–59.7) and folios (y 736.5–746.2); wide floats; and line-end protrusion. Protrusion: hyphens reach x 473.46 (187 lines) and punctuation at most 473.3, while lines ending in a letter end at x 471.59–472.02. |
| Box overlaps | 8 span pairs overlap by more than 12 % of the smaller box. All are ink-clear at zoom, so none is a D-OVERLAP. |
| Widows and orphans | 0. Widow and club penalties are 10000 (sty :765-768); `\raggedbottom` (sty :379). |
| Rescue commands in the paper | 0 hits for: `\vspace`, `\vskip`, `\enlargethispage`, `\newpage`, `\clearpage`, `\pagebreak`, `\baselinestretch`, `\linespread`, geometry, `\textfloatsep`, the float fractions, `\intextsep`, `\hfuzz`, `\hbadness`, `\vbadness`, `\looseness`, `\sloppy`, `\emergencystretch`. |
| Callouts | 1 `tkhonesty` (p2); 4 `tkinvariant`, one per page (pp14, 15, 16, 17); 0 `\tkkeyfinding`; none nested |
| Headings | Three levels at most: section, subsection and 15 run-in paragraphs. 0 subsubsections. One `\section*` (Ethics, s07:75). |
| Tables | Booktabs only, with no vertical rules. Numeric columns use siunitx `S[table-format=…]` (tabular specs at s03:157, 168; s04:132; s05:32, 71, 99, 181, 236; s06:186; s08:63, 94, 159, 185). Bodies are `\small`; notes are `\footnotesize`, 9/12 like captions (sty :184-185, :748). |

---

## 4. Float placement

All 22 floats use `[tbp]`. Δ is the float's page minus the page of its first reference, read from `main.aux` and the first internal link to each label.

Totals: 5 floats at Δ0, 16 at Δ1 and 1 at Δ2 (M001).

| # | Float | Label (file:line) | Float page | First reference page | Δ |
|---|---|---|---|---|---|
| 1 | Figure 1 | `fig:two_lane_paperorchestra_hero` (s01:224) | 3 | 3 | 0 |
| 2 | Table 1 | `tab:host_asymmetry` (s03:27) | 8 | 8 | 0 |
| 3 | Table 2 | `tab:rpm_batching_grid` (s03:155) | 13 | 12 | 1 |
| 4 | Figure 2 | `fig:rpm_littles_law_surface` (s03:206) | 14 | 13 | 1 |
| 5 | Table 3 | `tab:invariants_adoption` (s04:95) | 18 | 17 | 1 |
| 6 | Table 4 | `tab:provider_reliability` (s04:130) | 18 | 17 | 1 |
| 7 | Figure 3 | `fig:host_sweep_envelope` (s05:24) | 20 | 19 | 1 |
| 8 | Table 5 | `tab:host_sweep` (s05:30) | 20 | 19 | 1 |
| 9 | Table 6 | `tab:host_snapshots` (s05:69) | 21 | 21 | 0 |
| 10 | Table 7 | `tab:slice_latency_profile` (s05:97) | 22 | 21 | 1 |
| 11 | Figure 4 | `fig:campaign_latency_regimes` (s05:165) | 24 | 23 | 1 |
| 12 | Table 8 | `tab:four_phase_natural_experiment` (s05:179) | 25 | 24 | 1 |
| 13 | Table 9 | `tab:seat_straggler_barrier` (s05:234) | 26 | 26 | 0 |
| 14 | Table 10 | `tab:paperorchestra_roles` (s06:20) | 28 | 28 | 0 |
| 15 | Figure 5 | `fig:paperorchestra_pipeline` (s06:165) | 30 | 29 | 1 |
| 16 | Table 11 | `tab:series_portfolio_mapping` (s06:184) | 31 | 30 | 1 |
| 17 | Table 12 | `tab:notation_provenance` (s08:15) | 43 | 42 | 1 |
| 18 | Table 13 | `tab:unit_reconciliation` (s08:61) | 44 | 43 | 1 |
| 19 | Table 14 | `tab:32h_timeline` (s08:90) | 45 | 44 | 1 |
| 20 | **Table 15** | `tab:tail_outliers` (s08:157) | **46** | **44** (s08:152, its only reference) | **2** |
| 21 | Table 16 | `tab:xfail_inventory` (s08:183) | 47 | 46 | 1 |
| 22 | Table 17 | `tab:font_report` (s08:229) | 47 | 46 | 1 |

---

## 5. Page by page

I inspected all 47 pages from the 150 dpi renders in `pages/`, and re-rendered figure and table regions from `main.pdf` at higher zoom. Heading positions are heading tops, in pt.

| Page | Content | Findings |
|---|---|---|
| 1 | Title (Libertinus Serif Display); abstract | m001: runt "optima." (140.4, 632.8), s00:31 |
| 2 | `tkhonesty` box with `\tkhardwarestatement[monograph]`; §1 at 212 | none |
| 3 | Figure 1 (TikZ hero); §1 text | m008 (scripts at 5.58 pt); m011 (`\textless`; ". tex") |
| 4 | §1 text | N5: last baseline 641.9 against 698.7 on full pages (about 3.8 lines short; `\raggedbottom`) |
| 5 | §2 at the top; 2.1 at 210; 2.2 at 517 | none |
| 6 | 2.3 at 287; 2.4 at 638 | none |
| 7 | §3 at 490; 3.1 at 623 | m002: y 656.6 (5.42 pt) and y 671.5 (5.29 pt), s03:13-14 |
| 8 | Table 1 (Δ0); §3.1 text | m004: the line at baseline 605.8 starts with "="; N4: Table 1 column 1 wraps to four lines |
| 9 | 3.2 at 414; Eqs 1–3 | m002: y 350.2 (5.28 pt), s03:56 |
| 10 | 3.3 at 618; Eq 4 | m002: y 403.3 (5.23 pt), s03:90 |
| 11 | Eqs 5–7 | none |
| 12 | §3 text; first reference to Table 2 | m002: y 584.9 (5.03 pt), s03:191 |
| 13 | Table 2 (Δ1); §4 at 480; 4.1 at 615 | m003: "Open-/CASCADE", s04:13 |
| 14 | Figure 2 (Δ1); Invariant 1 | m006 (Fig 2c); m007; m008 |
| 15 | 4.2 at 154; Invariant 2 | m001: runt "reports." (157.9, 566.9), s04:42 |
| 16 | 4.3 at 91; 4.4 at 617; Invariant 3 | m001: runt "first." (140.4, 453.8), s04:63; m002: y 406.5 (5.23 pt), s04:62-63; m003: `tk.` / `Tcl()`, s04:63 |
| 17 | 4.5 at 464; Invariant 4 | none |
| 18 | Float page: Tables 3 and 4 (Δ1) | m005: crowded, ink 96.9–692.6; m001: runt "try." (140.4, 132.7) in the Table 3 caption, s04:94; S2 (float page centred) |
| 19 | §5 at 227; 5.1 at 391 | none |
| 20 | Float page: Figure 3 and Table 5 (Δ1); first ink at 101.7 | m006 (Fig 3c); m009; S2 |
| 21 | Table 6 (Δ0); 5.2 at 517 | m002: y 654.6 (5.03 pt), s05:92 |
| 22 | Table 7 (Δ1) | none |
| 23 | 5.3 at 399 | m002: y 156.5 (5.37 pt), s05:145 |
| 24 | Figure 4 (Δ1) | m006 (Figs 4a, 4b). The longest run of hyphenated line ends is 2, within the rule. |
| 25 | Table 8 (Δ1) | m002: y 688.5 (5.22 pt), s05:218 |
| 26 | 5.4 at 373; Table 9 (Δ0) | m002: y 406.8 (5.07 pt) and y 421.8 (5.02 pt), s05:223 |
| 27 | 5.5 at 244; §6 at 485; 6.1 at 619 | none |
| 28 | Table 10 (Δ0) | none |
| 29 | 6.2 at 433 | none |
| 30 | 6.3 at 616; Figure 5 (Δ1) | m008 (scripts at 5.58 pt); m010; m011; D001 (its mirror differs) |
| 31 | Table 11 (Δ1) | none |
| 32 | Eq 8 (`split`, s06:223-224, baseline 269.5); §7 at 477; 7.1 at 582 | none |
| 33 | §7 text | m002: y 515.1 (5.03 pt), s07:34 |
| 34 | 7.2 at 403 | m002: y 322.8 (5.29 pt), s07:48 |
| 35 | 7.3 at 289; Ethics (`\section*`, s07:75) at 602 | none |
| 36 | References at 396 | none |
| 37 | References | S4: the series note repeats across refs [10]–[22] (pp37–38) |
| 38 | References | S4 |
| 39 | References | none |
| 40 | References | none |
| 41 | References | none |
| 42 | End of references; Appendix A at 533 | none |
| 43 | Table 12 (Δ1); Appendix B at 475 | none |
| 44 | Table 13 (y 90–270, Δ1); Appendix C at 336.5; tail-outlier paragraph (y 657–687) holds the only reference to Table 15 | m002: y 684.5 (5.33 pt), s08:152; origin of M001 |
| 45 | Float page: Table 14 (`\tkwide`, ink 117.6–671.5, Δ1) | S2; S5; N1 |
| 46 | Table 15 at the top (caption top 90.4, **Δ2**); Appendix D at 287; Appendix E at 414; the D001 sentence at y 608–623; "--keep-" and "intermediates" at baselines 638 and 653 | M001; D001; m001: runt "log." (140.4, 114.3) in the Table 15 caption, s08:156; m002: y 340.7 (5.02 pt), s08:177; m003 (s08:241) |
| 47 | Tables 16 and 17 (Δ1) | m001: runt "fault." (152.4, 197.2), s08:191; S3 |

---

## 6. Figures

| Figure | Page | Source | Size and tier | Why the wide tier | Strengths | Findings |
|---|---|---|---|---|---|---|
| 1 (hero) | 3 | TikZ in s01 (environment s01:32, label s01:224) | 6.50 × 3.25 in, hero | The hero | Inter at 7–8 pt; ℒ matches the text; the caption states what is drawn to scale | m008, m011; its mirror is covered by D001 |
| 2 | 14 | `figures/fig_rpm_littles_law_surface.pdf` from `figures/fig2_rpm.py`, placed by `\tkwidegraphic` (s03:200) | 6.50 × 3.45 in | Three panels (a–c) | 2a's RPM curves are dash-dot, solid and dashed; direct labels; "quantity (unit)" axes; the caption leads with the takeaway and names the evidence class | m006 (2c), m007, m008 |
| 3 | 20 | `figures/fig_host_sweep_envelope.pdf` from `figures/fig3_host.py` (s05:20) | 6.50 × 2.85 in | Three panels | True minus ("−53.2 %" in 3c); direct labels; takeaway-first caption | m006 (3c), m009 |
| 4 | 24 | `figures/fig_campaign_latency_regimes.pdf` from `figures/fig4_campaign.py` (s05:161) | 6.50 × 5.15 in | Three panels | Each 4c series has its own dash, marker and direct label, so it reads in greyscale; takeaway-first caption | m006 (4a, 4b) |
| 5 | 30 | TikZ in s06 (environment s06:64, label s06:165) | 6.50 × 3.20 in | Four wave panels plus a lock; the 7 pt column text would not fit at 4.6 in | ℒ matches the text; takeaway-first caption | m008, m010, m011; D001 (its mirror is out of sync) |

General:
- No chart titles, no screenshots, no clip-art and no generated illustrations.
- The diagrams are TikZ in the house style.
- There are no plates; the paper discusses no robot geometry, so none is required.

---

## 7. Measurements

### 7.1 Loose lines (m002)

**Method.**
- A full-measure line has at least 6 words, starts at x ≤ 160 and ends at x 465–476.
- Its spacing is the median of its interword gaps larger than 2.3 pt, which ignores thin spaces.

**Paper statistics** over 723 full-measure lines:
- median 3.19 pt (0.29 em at 11 pt)
- p95 4.50 pt; p99 5.23 pt

**Flagged lines.** A line is flagged at 5.0 pt or more, which is 1.57 times the median.

| Page | y | Median gap (pt) | Source |
|---|---|---|---|
| 7 | 656.6 | 5.42 | s03:13 |
| 23 | 156.5 | 5.37 | s05:145 |
| 44 | 684.5 | 5.33 | s08:152 |
| 7 | 671.5 | 5.29 | s03:13-14 |
| 34 | 322.8 | 5.29 | s07:48 |
| 9 | 350.2 | 5.28 | s03:56 |
| 10 | 403.3 | 5.23 | s03:90 (a run of `\mbox{$M_{\mathrm{peak}} = …$}` and `\mbox{$\min(…)$}` boxes that cannot break) |
| 16 | 406.5 | 5.23 | s04:62-63 |
| 25 | 688.5 | 5.22 | s05:218 |
| 26 | 406.8 | 5.07 | s05:223 |
| 21 | 654.6 | 5.03 | s05:92 |
| 12 | 584.9 | 5.03 | s03:191 |
| 33 | 515.1 | 5.03 | s07:34 |
| 26 | 421.8 | 5.02 | s05:223 |
| 46 | 340.7 | 5.02 | s08:177 |

### 7.2 Runts (m001)

**Method.**
- A runt is a paragraph or caption whose last line is one word of at most 9 characters and at most 45 pt wide.
- The line before it must be full: at least 4 words, ending at x ≥ 420.
- The bibliography is excluded.

| Page | Word | (x, y) | Source |
|---|---|---|---|
| 1 | "optima." | (140.4, 632.8) | s00:31 (abstract) |
| 15 | "reports." | (157.9, 566.9) | s04:42 |
| 16 | "first." | (140.4, 453.8) | s04:63 |
| 18 | "try." (after "teleme-", Table 3 caption) | (140.4, 132.7) | s04:94 |
| 46 | "log." (Table 15 caption) | (140.4, 114.3) | s08:156 |
| 47 | "fault." | (152.4, 197.2) | s08:191 |

---

## 8. Defects and findings

Classes: **D** blocks convergence; **M** is a major deduction; **m** is a minor deduction; **N** is a nit with no score effect; **S** is a shared design-system issue, not deducted from this paper.

### 8.1 Blocking

#### D001: D-FACT, filed by Opus, open

**Where.** `sections/08_appendices.tex:240`, p46 (y 608–623).

**The claim.**

> Figures~\ref{fig:two_lane_paperorchestra_hero} and~\ref{fig:paperorchestra_pipeline} compile natively from inline TikZ (\cref{sec:intro,sec:paperorchestra}) with synchronized standalone vector mirrors.

`figures/figure_manifest.json:66` and `:473` repeat it: "this PDF/PNG is a synchronized standalone mirror".

**The evidence.** The Figure 5 mirror does not match the printed figure.

| Item | Mirror: `figures/fig_paperorchestra_pipeline.pdf` from `figures/fig5_pipeline.py` | Printed: TikZ in s06 |
|---|---|---|
| Height | 3.30 in (`SIZE = (6.5, 3.30)`, `fig5_pipeline.py:14`; PDF page 6.5 × 3.3 in) | 3.20 in |
| Reasoning-lane subtitle | "RPM-governed pure-LLM agents" (`:170`) | "RPM-governed pure-LLM agents (40 → 48 tasks, 0 errors)" (s06:84) |
| Verification-lane subtitle | "compute-capped deterministic tools" (`:173`) | "Compute-capped deterministic tools" (s06:92) |
| Wave 2 lints | "lints: 0 missing keys," / "7-bit ASCII, 0 leaks" (`:133-134`) | "pre-flight static lints:" / "0 missing bib keys" / "pure 7-bit ASCII" / "0 local path leaks" (s06:115-118) |
| Wave 3 outputs | "CAD/MuJoCo plates, PDFs"; "high-DPI page rasters" (`:137`, `:139`) | "CAD/MuJoCo & vector PDFs"; "high-DPI page-PNG rasters" (s06:138, 140) |
| Loop label | "PNGs + TeX log" (`:149`) | "page PNGs" / "+ TeX log" (s06:154) |

The hero mirror (`figures/fig_two_lane_paperorchestra_hero.pdf`) has the right size, 6.50 × 3.25 in, and its wording matches. But both mirrors draw the lane symbol as a Latin italic *L* (`figures/fig1_hero.py:74, 116, 155-156, 173, 185, 191`; `figures/fig5_pipeline.py:170`), while the paper defines it as ℒ, U+2112 (`main.tex:40-41`). `main.tex` includes neither mirror.

**Why it blocks.** Rubric §5, D-FACT: the claim disagrees with the repository files it describes, at the reviewed state. A reader who follows the reproducibility appendix and regenerates Figure 5 gets a different figure from the one printed.

**Fix (b), recommended: one clause.**
1. Delete "with synchronized standalone vector mirrors" at s08:240.
2. Remove or relabel the two mirror PDFs and PNGs, and their manifest notes (`figures/figure_manifest.json:66`, `:473`).

**Fix (a): make the claim true.**
1. Synchronise `figures/fig1_hero.py` and `figures/fig5_pipeline.py`: ℒ drawn from a house face with no DejaVu fallback, `SIZE = (6.5, 3.20)`, and the printed strings.
2. Regenerate with `MPLBACKEND=Agg python3 -B figures/gen_figures.py --only fig1_hero fig5_pipeline`. The `--only` option exists (`figures/gen_figures.py:168`, choices at `:36`), and s08:237 gives the paper's own command.
3. Refresh the manifest, then re-run G2, G5, G8 and the font probe.

### 8.2 Major

#### M001: Table 15 two pages after its only reference (A2, −0.7)

**Where.**
- The float is at s08:154-173 (label :157) and lands at the top of p46.
- Its only reference is s08:152, in the tail-outlier paragraph on p44 (y 657–687).

**Measurement.** Aux page 46 against reference page 44 gives Δ = 2. Every other float has Δ ≤ 1 (report §4).

**Cause.** Table 14 (`\tkwide`, s08:87-140; tabularx at s08:94) fills p45 alone (ink 117.6–671.5), so Table 15 cannot join it.

**Rubric.** A2, float placement: "Each lands on the page of its first reference or the next."

**Fixes.** All change content only: no `[h]`, no `\clearpage` and no float parameters.
1. Shorten Table 14 by about 125 pt (9–10 rows at 13.5 pt) by merging quiet steady-state hours, so Tables 14 and 15 share p45.
2. Split Table 14 by phase into two floats.
3. Move the tail-outlier paragraph (s08:151-152) to the end of Appendix C, so the reference falls on p46.
4. Move the paragraph and Table 15 ahead of Table 14. Risk: Table 14 may then land at Δ2.

After any of these, re-check Δ for Tables 12–17.

### 8.3 Minor

**m001: runts (A1, −0.3).**
- Six one-word last lines (report §7.2): p1 (s00:31), p15 (s04:42), p16 (s04:63), p18 (s04:94, Table 3 caption), p46 (s08:156, Table 15 caption), p47 (s08:191).
- Two of them fall on pages already flagged: p16 (a loose line) and p18 (the crowded float page).
- Fix: lengthen or shorten the last sentence by a few characters; in the two captions, tighten the wording.

**m002: loose lines (A1, −0.4).**
- 15 full lines have a median interword gap of at least 5.0 pt, against the paper median of 3.19 pt (report §7.1).
- The worst is p7, y 656.6, at 5.42 pt (s03:13). §3 holds five of them (pp7, 9, 10, 12).
- On p10 (s03:90), the line is a run of unbreakable `\mbox{$…$}` maths.
- XeTeX gives no font expansion (S6), so every fix is a rewording. For p10, move the maths to a display or reorder the sentence.

**m003: identifiers broken across lines (A1, −0.2).**
- **p13, s04:13: "Open-/CASCADE".** The `\hyphenation` list at `main.tex:30` gives other names as unbreakable entries, but not OpenCASCADE.
- **p16, s04:63: `\tkpath{tk.Tcl()}` breaks after "tk."** The line end reads as the end of a sentence.
- **p46, s08:241 (baselines 638/653): `\texttt{--keep-}\allowbreak\texttt{intermediates}`.** The flag breaks at its own hyphen, which looks like a hyphenation hyphen.
- Fix: add `OpenCASCADE` to the list. For the other two, remove the break point or reword so the identifier sits on one line.

**m004: a line that starts with "=" (A1, −0.2).**
- p8, the line at baseline 605.8. The `\mbox` at s03:21 covers only "1 GiB = 1024 MiB", so TeX breaks before "= 2^30 bytes".
- That line is tight: median gap 2.31 pt (0.72 times the paper median), minimum 1.80 pt.
- In `N_procs × m_R/1024` (s03:22), the × gets side gaps of 1.80 and 1.29 pt against the nominal 2.44 pt `\medmuskip`.
- The two lines above it are loose, with medians of 4.02 and 4.48 pt.
- Fix: box the whole identity, or set it as a display.

**m005: crowded float page (A2, −0.3).**
- p18 stacks Tables 3 and 4: ink runs from y 96.9 to 692.6 pt, 595.7 pt of the 608.4 pt text block.
- Only 21.3 pt separates the two tables, and both are dense 10 pt text tables.
- The page reads as a wall, and Table 3's caption ends in a runt (m001).
- Fix: trim Table 3's long cells (`tab:invariants_adoption`, s04:92-) and move the explanation into prose, or shorten either table so they no longer pair.

**m006: data drawn at structure weight (A3, −0.3).**
- `LW_STRUCT = 0.8` (`figures/p03_common.py:59`) draws data in four places:
  - the Fig 2c envelope (`figures/fig2_rpm.py:164`)
  - the Fig 3c path (`figures/fig3_host.py:201`)
  - the Fig 4a maximum series (`figures/fig4_campaign.py:153`, beside the 1.2 pt median at `:155`)
  - the Fig 4b whiskers and caps (`:233`, `:236`)
- Fig 4b's median ticks are 1.6 pt (`:241`).
- House widths (`_design_system/tk_plot_style.py:136-139`): data 1.2, axis and tick 0.6, grid 0.5, leader 0.4, dot 1.6, silhouette 0.9, crease 0.5. Rubric A3 asks for "1.2 pt data lines".
- Fix: draw these series at 1.2 pt and keep 0.8 pt for structure. If a lighter secondary series is intended, it needs a house token rather than a paper-local width.

**m007: two different stars for L★ (A3, −0.2).**
- Fig 2 uses U+2605 BLACK STAR (`STAR`, `figures/p03_common.py:679-680`) in six labels (`figures/fig2_rpm.py:98, 100, 105, 149, 151, 154`).
- The text and the Fig 2 caption use `\star`, U+22C6 (38 instances; e.g. s03:113).
- On p14 the figure's star is visibly larger and heavier than the caption's.
- Fix: use one glyph in both, from a house face with no DejaVu fallback, and re-run the font probe.

**m008: figure scripts at 5.5 pt (A3, −0.2).**
- Fig 2 (p14): Matplotlib scripts at 5.53–5.6 pt (★, *L*, *R*, "wait", "TTL", "turn"). The cause is `FS_SCRIPT_BASE = 7.9` (`figures/p03_common.py:681`). Its comment cites a "5.5 pt effective script floor" that the design system does not define.
- Figs 1 and 5 (pp3, 30): `\tksub`/`\tksup` scripts at 5.58 pt ("compute", "BLAS", *V*, *R*, "(k)": s01:52, 96, 168; s06:93, 156). These come from the 80 % macro at `main.tex:21-22`.
- House figure sizes: label 8.0, tick 7.0, legend 7.0, panel 8.0 pt (`_design_system/tk_plot_style.py:135`). Rubric A3 asks for "Inter at 7 to 8 pt".
- Fix: set scripts at 7 pt or more (compose them at a fixed 7 pt under an 8 pt base), or avoid scripted labels in figures. See S8.

**m009: Fig 3c path doubles back with no direction cue (A3, −0.1).**
- p20: the line joins snapshots P1–P5 in time order and reverses (P4 at x 130 to P5 at x 95).
- The vertex labels and the caption's "P1 → P5" keep it readable.
- Fix: add arrowheads along the path, or drop the connector.

**m010: squeezed wave headings in Fig 5 (A3, −0.2).**
- `\\[-1pt]` after each wave heading (s06:100, 111, 123, 136) sets the 7.97 pt bold heading only 7.47 pt above its 6.97 pt subtitle. Wave 1's baselines are 122.63 and 130.10; Wave 3's are 261.67 and 269.15.
- The text boxes overlap by about 1.3 pt. The ink is clear, so this is not a D-OVERLAP, but the pairs read cramped.
- Fix: delete the `[-1pt]`.

**m011: figure text forms (A3, −0.1).**
- Fig 1 writes `\textless\,0.1 core` (s01:146), while the prose writes `${<}0.1$~core` (s00:25, s01:23).
- `{\tkfigfont\ttfamily .tex}` reads ". tex" at 7 pt, because the monospace period sits mid-cell (Fig 1, s01:213; Fig 5, s06:152). Body text also uses `\texttt{.tex}` (s06:174), so this is a figure-only legibility note.
- Fix: use the prose's "<" form, and set the extension in the figure face.

### 8.4 Nits (no score effect)

| ID | Where | Note |
|---|---|---|
| N1 | s08:95, 98, 113, 117, 125, 134 (Table 14, p45) | `\arrayrulecolor{tkhair}\midrule\arrayrulecolor{tkink}` at s08:113/117/125 leaves the bottom rule (s08:134) in `tkink` (#15171C). The top rule (s08:95) and the first midrule (s08:98) render #000000. Fix: set `\arrayrulecolor{tkink}` before `\toprule` so every rule shares one token; never `black`. |
| N2 | `figures/fig_two_lane_paperorchestra_hero.*`, `figures/fig_paperorchestra_pipeline.*` | Orphan mirror PDFs and PNGs; covered by D001. |
| N3 | `main.tex:27-28` | Pre-instantiates fonts in `\sbox0` so that cold and warm builds assign the same XeTeX font IDs. Harmless and commented, but every paper would need it; a candidate for the sty. |
| N4 | Table 1, p8 (s03:24-) | Column 1 wraps to four lines. |
| N5 | p4 | The page runs short: last baseline 641.9 against 698.7 (about 3.8 lines; `\raggedbottom`). |
| N6 | `main.tex:21-26` | Paper-local maths and script machinery: `\tksub` and `\tksup` (`\raisebox` plus `\fontsize` at 80 %), `\DeclareMathSizes{7}{7}{5.6}{5.6}` and `{8}{8}{6.4}{5.6}`, and `\thickmuskip=5mu plus 2mu minus 1mu`. Not deducted: the rubric bans `\fontsize` used to make text fit, and these raise script sizes. The visible effect is counted in m008. See S8. |

### 8.5 Shared design-system issues (not deducted from this paper)

| ID | Where | Issue and suggested ruling |
|---|---|---|
| S1 | sty, all pages | Body text and booktabs rules render pure black, #000000, not the `tkink` token (#15171C). The colour census finds #000000 text on every page and #000000 rule strokes on the table pages. Set the body and rule colour to `tkink` in the sty. |
| S2 | sty (no `\@fptop`) | Float pages are centred vertically: content starts at y 96.9 (p18), 101.7 (p20) and 117.6 (p45), against 90.3–91.2 on text pages. Top-align float pages in the sty. |
| S3 | sty :710-721 (`\tkfontreport`) | Table 17's heads use `\tklabel` small caps in slate, unlike every other table (p47). |
| S4 | `_design_system/master_references.bib` | The series note repeats across refs [10]–[22] (pp37–38). [36] `yu2022orca`, [41] `pan2010lithe` and [42] `harris2014callisto` have no DOI or URL. Hand off to Carbon. |
| S5 | sty :680 (`\tkwide` = `\makebox[\linewidth][c]{#1}`) | Widens the table but leaves the caption on the 4.6 in measure (Table 14, p45), so caption and table do not share a left edge. |
| S6 | sty :140, :385 | Under XeTeX, microtype gives protrusion only, with no font expansion, so loose lines can only be fixed by rewording. Document this, so authors do not reach for `\sloppy` or `\emergencystretch`. |
| S7 | sty :205 (mathtools) before :316 (unicode-math) | Every paper must pass `warnings-off={mathtools-colon,mathtools-overbracket}` (p03 `main.tex:7`) to keep G1 clean (report §3.1). Move the option into the sty, or reorder the packages. |
| S8 | `_design_system/tk_plot_style.py:135`; sty | No house macro or size floor exists for sub- and superscripts in TikZ and Matplotlib labels, so papers improvise (p03 `main.tex:21-25`; `figures/p03_common.py:681`). Define one. |

### 8.6 Withdrawn during this pass

- **D-OVERLAP candidates at p9 "plan", p10 "cap" and p31 "(k)".** The text boxes overlap, but the ink is clear at zoom.
- **The Fig 5 heading and subtitle pairs as a D-OVERLAP.** Kept as m010 instead, because the ink is clear.
- **The other span-box overlaps above 12 %** (8 in all, including the three above). All are ink-clear.
- **Uneven leading on p11 and p19.** Measured from glyph origins, it is regular.
- **An 18.7 pt display skip on p11.** It is within the sty's settings.
- **Spacing around × on p19.** It is the correct `\medmuskip`.
- **Label proximity in Figs 2–5.** Every label clears data and geometry by at least 4 pt.

---

## 9. Axis scores (Opus)

### A1 Typography and typesetting: 8.9

| ID | Finding | Where | Deduction |
|---|---|---|---|
| m001 | Six runts | pp1, 15, 16, 18, 46, 47 (report §7.2) | −0.3 |
| m002 | 15 loose lines at 5.0 pt or more | report §7.1; worst p7, s03:13 | −0.4 |
| m003 | Identifiers broken across lines | s04:13 (p13); s04:63 (p16); s08:241 (p46) | −0.2 |
| m004 | Line starting with "=", and a squeezed × | s03:21-22 (p8) | −0.2 |
| | | **Total** | **−1.1** |

**Anchor.** The rubric's 9 anchor is "a few loose lines or unit-spacing slips". This paper has more than a few:
- 15 lines at 5.0 pt or more, about 2 % of 723 full lines
- six runts and four bad breaks

There is no dash, unit or face error and no vertical rule, so it sits well above the 8 anchor ("recurring dash or unit errors; a vertical rule") and just below 9.

**Strengths.**
- **Faces.** Only the intended faces, with true italics and a true bold monospace (Inconsolatazi4 Bold, p46). No faux styles, and no lost characters under `\tracinglostchars=2`.
- **Dashes.** En dashes for ranges, kept unbroken by `\tkrange` (`main.tex:29`); em dashes for breaks; a true minus in text and figures (Fig 3c "−53.2 %").
- **Units.** `\tkqty` and `\tkunit` give upright units after a thin space.
- **Tables.** Booktabs only; siunitx `S` columns align decimals.
- **Maths.** Eq 8 breaks with `split` (s06:223-224); operators are upright.
- **Line breaks.** At most 2 hyphenated line ends in a row (p24); 0 widows or orphans; headings in sentence case.
- **Overall evenness.** The paper median interword space is 0.29 em with p95 at 4.50 pt, so the bulk of the text is evenly set.

**To reach 10.**
1. Reword the 15 loose lines and the 6 runts.
2. Add `OpenCASCADE` to the `\hyphenation` list at `main.tex:30`.
3. Keep `tk.Tcl()` (s04:63) and `--keep-intermediates` (s08:241) on one line.
4. Box the whole identity at s03:21, or display it.
5. Re-run the loose-line and runt probes after each rebreak, because every change reflows the lines after it.

**Weakest section.** §3, the two-lane capacity model (s03): five of the 15 loose lines, plus the p8 break.

### A2 Layout, hierarchy and whitespace: 9.0

| ID | Finding | Where | Deduction |
|---|---|---|---|
| M001 | Table 15 two pages after its only reference | s08:154-173, p46; reference s08:152, p44 | −0.7 |
| m005 | Crowded float page | p18, Tables 3 and 4 (s04:92-, s04:127-) | −0.3 |
| | | **Total** | **−1.0** |

**Anchor.** This is the 9 anchor exactly: "one float a page late; one crowded page". Everything else in A2 meets the 10 anchor.

**Strengths.**
- **Floats.** 21 of 22 floats land at Δ ≤ 1, 5 of them at Δ0, all with `[tbp]`. No stretch of two pages lacks running text: the float pages p18, p20 and p45 each sit between text pages.
- **Callouts.** Rationed: one honesty box, four invariants (one per page), no key-finding boxes, no nesting. The invariants are cited downstream (e.g. `\cref{inv:blas}`, s06:174), as the rubric requires.
- **Hierarchy.** Three heading levels and no stacked headings. The outer margins hold only hanging numbers, running heads and folios.
- **Grid.** Zero rescue commands; the float pages arise naturally.
- **Wide tier.** Every use is justified:
  - the hero
  - Figs 2–4, with three panels each
  - Fig 5, whose four wave columns would not fit at 4.6 in
  - Table 14, a seven-column 32-hour timeline

**To reach 10.**
1. Land Table 15 on p44 or p45 by changing content (M001, options 1–4).
2. Relieve p18 (m005).
3. Optionally fill the short p4 (N5).

**Weakest section.** Appendix C (s08, Tables 14 and 15).

### A3 Figures, plates and data graphics: 8.9

| ID | Finding | Where | Deduction |
|---|---|---|---|
| m006 | Data drawn at 0.8 pt, not 1.2 pt | `figures/p03_common.py:59`; Figs 2c, 3c, 4a, 4b | −0.3 |
| m007 | Star glyph differs from the text's | `figures/p03_common.py:679-680`; Fig 2, p14 | −0.2 |
| m008 | Figure scripts at 5.5 pt | `figures/p03_common.py:681`; `main.tex:21-22`; Figs 1, 2, 5 | −0.2 |
| m009 | Path doubles back with no direction cue | `figures/fig3_host.py:201`; Fig 3c, p20 | −0.1 |
| m010 | Squeezed wave headings | s06:100, 111, 123, 136; Fig 5, p30 | −0.2 |
| m011 | Figure "<" form; ". tex" | s01:146, 213; s06:152 | −0.1 |
| | | **Total** | **−1.1** |

**Anchor.** No figure breaks a structural rule:
- house style at final width, with Inter at 7–8 pt
- direct labels, units on the axes, no titles
- greyscale-safe dashes

But the line weights drift in three figures, one glyph differs from the text, scripts drop to 5.5 pt, and Figure 5's headings are squeezed. That is more than the 9 anchor's "minor label spacing", and well short of the 8 anchor's "figures styled inconsistently".

**Strengths.**
- **Construction.** Every data graphic comes from `tk_plot_style` at final width (G5, G8).
- **Labels.** Inter at 7–8 pt for labels and ticks; direct labels instead of legends; "quantity (unit)" axes; no chart titles.
- **Greyscale.** Each Fig 4c series has its own dash, marker and direct label, and Fig 2a's RPM curves are dash-dot, solid and dashed.
- **Captions.** Captions lead with the takeaway and name the evidence class (Figs 2–5). Figure 1's caption states what is drawn to scale.
- **Text consistency.** The ℒ glyphs in Figures 1 and 5 match the text.

**To reach 10.**
1. Draw all data at 1.2 pt (Figs 2c, 3c, 4a, 4b).
2. Use one star glyph in the text and Fig 2.
3. Set figure scripts at 7 pt or more, or avoid scripted labels.
4. Give Fig 3c's path a direction cue, or drop it.
5. Delete the `[-1pt]` skips in Fig 5.
6. Match the "<" form to the prose, and set ".tex" in the figure face.
7. Regenerate the figures and re-run G2, G5 and G8.

**Weakest section.** §3, Figure 2 (`figures/fig2_rpm.py` with `figures/p03_common.py`): m006, m007 and m008 meet in one figure.

---

## 10. Other axes: placeholders and hand-offs

The values below exist only to make the arithmetic concrete. They are not scores: only the owning seat scores an axis.

| Axis | Owner | Placeholder | What I noticed, for the owner to confirm or discard |
|---|---|---|---|
| A4 | Neon | 9.2 | The abstract states the question (s00:23) and the main limitation (s00:31) in rubric order. |
| A5 | Neon | 9.0 | "P1" means two things. In Table 14 it is Priority-1 (s08:112, 114, 115, 116, 124; defined in the note at s08:137). Elsewhere P₁–P₅ name the sweep snapshots (s05:9, 22, 37). |
| A6 | Carbon | 8.5 | D001 falls in A6 territory. Under the general 0 anchor ("a blocking defect in this axis's territory"), A6 would be 0 and the overall score 0.50. The directories `evidence/`, `latex/`, `literature/`, `outlines/` and `raw_materials/` are empty. |
| A7 | Carbon | 9.0 | S4: refs [36], [41] and [42] have no DOI or URL; the series note repeats across [10]–[22]. |
| A8 | Reviewer-2 | 9.0 | The limitations name the main threats: s07:15 "Single-host snapshots and heuristic capacity rules", s07:21 "Unobservable quota parameters", s07:33 "Latency proxy and slice-mix confounding". |

**Hand-offs.**
- **Coordinator:** commit the paper directory and `_design_system/`, then pin the pass to that commit (report §2).
- **Neon:** the "P1" double meaning.
- **Carbon:** the A6 ruling on D001; the empty directories; the missing DOIs and URLs (S4).
- **Design-system owner:** S1–S8.

---

## 11. Sensitivity

| Scenario | Weighted | Cap | Overall | Converges? |
|---|---|---|---|---|
| Placeholders as in report §1 | 8.895 | 9.0 | 8.895 | No (C2, C3, C4) |
| A4–A8 all 10, A1–A3 as scored | 9.625 | 9.4 | 9.40 | No (C2, C3, C4) |
| A6 = 0 under the literal anchor, other placeholders | 7.195 | 0.5 | 0.50 | No |
| A1–A3 = 9.0, others 10, D001 closed | 9.650 | 9.5 | 9.50 | Yes, exactly at the threshold |
| A1–A3 = 9.5, others 10, D001 closed | 9.825 | 10.0 | 9.825 | Yes |

---

## 12. Fix order for round 7

1. **D001.** Delete the clause at s08:240 and fix the manifest notes, or regenerate both mirrors in sync and re-run G2, G5 and G8.
2. **M001 and m005.** Change content in Appendix C and §4 only, then re-check Δ for Tables 3–4 and 12–17.
3. **A1 rebreaks, in order m004, m003, m001, m002.** Make one change at a time and re-run the loose-line and runt probes after each, since every rebreak reflows the lines that follow.
4. **Figures: m006–m010.** Edit the scripts and the TikZ, then:
   - regenerate with `MPLBACKEND=Agg python3 -B figures/gen_figures.py --only <stem>`
   - refresh `figures/figure_manifest.json`
   - re-run G2, G5, G8 and the DejaVu and Type 3 probes
5. **m011 and the nits** N1 and N3–N6.
6. **Cold rebuild.** Re-check G1, float Δ, loose lines and runts, and confirm that the log still has 0 pattern hits.
7. **Hand-offs** (report §10): the commit; Neon on "P1"; Carbon on D001, the empty directories and the DOIs; the design-system owner on S1–S8.

---

## 13. Scorecard fragment (`tk-scorecard/1`)

This is a seat fragment, to be merged by the coordinator. It holds only the keys this seat owns or observed. `commit`, `pass`, `panel`, `citation_f1`, `objections`, `overall`, `converged` and axes A4–A8 are left to the coordinator and the other seats, so the fragment does not validate on its own until it is merged. Each multi-site finding gives its first or worst site in `where`; this report lists every site.

```json
{
  "schema": "tk-scorecard/1",
  "paper": "tk2026p03",
  "pregate": {
    "G1": {"pass": true, "detail": "Literal 'tectonic --keep-logs main.tex' exits 0 in two fresh mirrors; cold (19.7 s) and warm (13.7 s) builds with --print --keep-intermediates also exit 0; 0 'warning:' or 'error:' lines on stdout; the 1563-line main.log is identical across all 4 runs with 0 hits for the 5 rubric patterns; no rerun request. Depends on the documented unicode-math warnings-off option at main.tex:7 (design-system issue S7)."},
    "G2": {"pass": true, "detail": "5 figures, all 6.5 in wide at native size: Fig 1 TikZ 6.50 x 3.25 in (hero), Fig 2 PDF 6.50 x 3.45, Fig 3 PDF 6.50 x 2.85, Fig 4 PDF 6.50 x 5.15, Fig 5 TikZ 6.50 x 3.20; no raster placed; no scale= or height=; no plates."},
    "G3": {"pass": true, "detail": "Rubric pattern: 0 hits in 20 text files of the paper directory (reviews/ and pages/ excluded) and in _design_system/master_references.bib; input and bibliography paths relative (main.tex:77); PDF metadata holds no path."},
    "G4": {"pass": true, "detail": "0 banned words and 0 leakage terms in main.tex and sections/*.tex outside comments; process-leakage smell not applicable because agent lanes are the subject."},
    "G5": {"pass": true, "detail": "Only tk tokens and mixes of them; all 5 figure PDFs have Creator 'tk_plot_style 1.0 (Total Kinematics Technical Series)'; 6366F1, 8B5CF6 and FBF9F5 absent."},
    "G6": {"pass": true, "detail": "tkhonesty box with tkhardwarestatement[monograph] at main.tex:64-66, page 2, above section 1; no plates, so no render captions or sidecars are due."},
    "G7": {"pass": true, "detail": "5/5 figures, 17/17 tables and 4/4 invariants labelled and cited; 0 tkplaceholder; 0 undefined references in the log."},
    "G8": {"pass": true, "detail": "python3 -B tk_plot_style.py --audit: 73 checks, 0 failed, exit 0."},
    "G9": {"pass": true, "detail": "python3 -B validate_bib.py: STATUS PASS, 255 entries, exit 0; all 67 cited keys are in the master bibliography."},
    "G10": {"pass": true, "detail": "Table 17 (page 47) shows Libertinus Serif, Libertinus Serif Display, Inter, Inconsolata and Libertinus Math; 0 'tk_series Info: ... not found' log lines."}
  },
  "axes": {
    "A1": {
      "owner": "opus",
      "score": 8.9,
      "findings": [
        {"where": {"file": "sections/00_meta_and_abstract.tex", "line": 31, "page": 1}, "note": "m001: six one-word runt last lines: p1 'optima.' (s00:31), p15 'reports.' (s04:42), p16 'first.' (s04:63), p18 'try.' in the Table 3 caption (s04:94), p46 'log.' in the Table 15 caption (s08:156), p47 'fault.' (s08:191).", "deduction": 0.3},
        {"where": {"file": "sections/03_two_lane_capacity_model.tex", "line": 13, "page": 7}, "note": "m002: 15 loose lines with a median interword gap of 5.0 pt or more against a paper median of 3.19 pt over 723 full lines (p99 5.23 pt); worst p7 y 656.6 at 5.42 pt; report section 7.1 lists all 15 with file:line.", "deduction": 0.4},
        {"where": {"file": "sections/04_workstation_invariants.tex", "line": 13, "page": 13}, "note": "m003: identifiers broken across lines: 'Open-/CASCADE' (p13, s04:13; absent from the main.tex:30 hyphenation list), tk.Tcl() broken after 'tk.' (p16, s04:63), the flag --keep-intermediates broken at its own hyphen (p46, s08:241).", "deduction": 0.2},
        {"where": {"file": "sections/03_two_lane_capacity_model.tex", "line": 21, "page": 8}, "note": "m004: the p8 line at baseline 605.8 starts with '=' because the mbox at s03:21 stops before '= 2^30 bytes'; that line is tight (median gap 2.31 pt, minimum 1.80 pt) and the multiplication sign at s03:22 gets 1.80 and 1.29 pt side gaps against a nominal 2.44 pt, while the two lines above are loose (medians 4.02 and 4.48 pt).", "deduction": 0.2}
      ],
      "to_reach_10": "Reword the 15 loose lines and 6 runts (XeTeX gives protrusion only); add OpenCASCADE to the hyphenation list at main.tex:30; keep tk.Tcl() (s04:63) and --keep-intermediates (s08:241) on one line; box the whole identity at s03:21 or display it; re-run the loose-line and runt probes after each rebreak.",
      "weakest_section": "Section 3, two-lane capacity model (sections/03_two_lane_capacity_model.tex): 5 of the 15 loose lines and the p8 break."
    },
    "A2": {
      "owner": "opus",
      "score": 9.0,
      "findings": [
        {"where": {"file": "sections/08_appendices.tex", "line": 157, "page": 46, "label": "tab:tail_outliers"}, "note": "M001: Table 15 lands on p46, two pages after its only reference (s08:152, p44), because the full-page Table 14 (s08:87-140) holds p45; every other float has delta 0 or 1.", "deduction": 0.7},
        {"where": {"file": "sections/04_workstation_invariants.tex", "line": 95, "page": 18, "label": "tab:invariants_adoption"}, "note": "m005: float page p18 stacks Tables 3 and 4: ink from y 96.9 to 692.6 pt (595.7 of the 608.4 pt text block) with 21.3 pt between them, both dense 10 pt text tables.", "deduction": 0.3}
      ],
      "to_reach_10": "Land Table 15 on p44 or p45 by a content change (shorten or split Table 14, or move the tail-outlier paragraph); relieve p18 by trimming Table 3's long cells; optionally fill the short p4.",
      "weakest_section": "Appendix C (sections/08_appendices.tex, Tables 14 and 15)."
    },
    "A3": {
      "owner": "opus",
      "score": 8.9,
      "findings": [
        {"where": {"file": "figures/p03_common.py", "line": 59, "page": 14, "label": "fig:rpm_littles_law_surface"}, "note": "m006: LW_STRUCT = 0.8 draws data: Fig 2c envelope (figures/fig2_rpm.py:164), Fig 3c path (figures/fig3_host.py:201), Fig 4a maximum series (figures/fig4_campaign.py:153), Fig 4b whiskers and caps (figures/fig4_campaign.py:233, 236); the house data width is 1.2 pt (_design_system/tk_plot_style.py:136-139).", "deduction": 0.3},
        {"where": {"file": "figures/p03_common.py", "line": 679, "page": 14, "label": "fig:rpm_littles_law_surface"}, "note": "m007: Fig 2 sets L-star with U+2605 BLACK STAR (six labels, figures/fig2_rpm.py:98, 100, 105, 149, 151, 154) while the text and the Fig 2 caption use U+22C6 (38 instances, e.g. s03:113); visibly different on p14.", "deduction": 0.2},
        {"where": {"file": "figures/p03_common.py", "line": 681, "page": 14, "label": "fig:rpm_littles_law_surface"}, "note": "m008: figure scripts at about 5.5 pt, below the 7-8 pt house range: Fig 2 Matplotlib scripts 5.53-5.6 pt (FS_SCRIPT_BASE = 7.9, whose comment cites a 5.5 pt floor the design system does not define); tksub and tksup scripts at 5.58 pt in Fig 1 (s01:52, 96, 168) and Fig 5 (s06:93, 156) via main.tex:21-22.", "deduction": 0.2},
        {"where": {"file": "figures/fig3_host.py", "line": 201, "page": 20, "label": "fig:host_sweep_envelope"}, "note": "m009: Fig 3c joins P1-P5 in time order and doubles back (P4 at x 130 to P5 at x 95) with no direction cue; the vertex labels and the caption keep it readable.", "deduction": 0.1},
        {"where": {"file": "sections/06_multi_family_paperorchestra.tex", "line": 100, "page": 30, "label": "fig:paperorchestra_pipeline"}, "note": "m010: negative line skips after the wave headings (s06:100, 111, 123, 136) set each 7.97 pt bold heading 7.47 pt above its 6.97 pt subtitle (Wave 1 baselines 122.63 and 130.10); the boxes overlap by about 1.3 pt, ink clear.", "deduction": 0.2},
        {"where": {"file": "sections/01_introduction.tex", "line": 146, "page": 3, "label": "fig:two_lane_paperorchestra_hero"}, "note": "m011: Fig 1 writes a text less-than (s01:146) where the prose uses a math less-than (s00:25, s01:23); monospace '.tex' reads '. tex' at 7 pt in Fig 1 (s01:213) and Fig 5 (s06:152).", "deduction": 0.1}
      ],
      "to_reach_10": "Draw all data at 1.2 pt (Figs 2c, 3c, 4a, 4b); use one star glyph in the text and Fig 2, from a house face with no DejaVu fallback; set figure scripts at 7 pt or more or avoid scripted labels; give the Fig 3c path a direction cue or drop it; remove the negative skips in Fig 5; match the less-than form to the prose and set '.tex' in the figure face; regenerate and re-run G2, G5 and G8.",
      "weakest_section": "Section 3, Figure 2 (figures/fig2_rpm.py with figures/p03_common.py): m006, m007 and m008 meet in one figure."
    }
  },
  "defects": [
    {"id": "D001", "class": "D-FACT", "where": {"file": "sections/08_appendices.tex", "line": 240, "page": 46}, "description": "The reproducibility appendix says Figures 1 and 5 compile from inline TikZ 'with synchronized standalone vector mirrors', and figures/figure_manifest.json:66 and :473 repeat it. The Figure 5 mirror (figures/fig_paperorchestra_pipeline.pdf from figures/fig5_pipeline.py) is 6.5 x 3.30 in against the printed 6.50 x 3.20 in, and its wording differs in the reasoning-lane subtitle, the Wave 2 lint lines, the Wave 3 outputs and the loop label; both mirrors draw the lane symbol as a Latin italic L, not the script L (U+2112) defined at main.tex:40-41. Fix: delete the clause and remove or relabel the mirrors and their manifest notes, or regenerate both mirrors in sync and re-run G2, G5 and G8.", "filed_by": "opus", "status": "open"}
  ],
  "notes": "Opus seat fragment, round 6, for main.pdf SHA-256 157f6a44fe12cfba5703638d1630b885e677b13345774caf5699add3c3d36992 (47 pages). papers HEAD is 181f51da3daaa14862d1387014be26ce0ac126b4, but main.tex, sections/, figures/ and _design_system/ are untracked, so the reviewed state is pinned by source digests instead: 29 paper files 332b603792661ff9197772d9ff8b4517f24d693e71a5c154fd434303a1e52b7f and 10 design-system files e1db77c26c518fcd2e9eedb58d10de4c1835d176e3d7b274111967882b9ad1ba. Opus scores: A1 8.9, A2 9.0, A3 8.9. With placeholder values for A4-A8 (not scores) the overall is 8.895 (cap 9.0); with A4-A8 at 10 it is 9.40, so this pass cannot converge. Design-system issues S1-S8 are reported but not deducted."
}
```

---

## 14. Methods

| Probe | Method |
|---|---|
| Builds | Cold: a fresh mirror that reproduces `vol1-multi-agent/<paper>/` beside `_design_system/`, with the relative sty symlink and no intermediates. Warm: a second run in place. Literal: exactly `tectonic --keep-logs main.tex`, twice. |
| G1 log | The rubric's §6 regexes, matched line by line over `main.log`; stdout searched for `warning:` and `error:`; logs compared byte for byte. |
| Reproducibility | Rebuilt with `SOURCE_DATE_EPOCH` set to the artifact's CreationDate, then compared by SHA-256. |
| G3 | The rubric's §6 pattern over every text file in the paper directory outside `reviews/` and `pages/`, plus the master bibliography and the PDF metadata. |
| G4 | Whole-word, case-insensitive search for the §10 lexicon and leakage terms in `main.tex` and `sections/*.tex`, comments stripped. |
| G5 | `\definecolor` and colour-use scan of the sources; figure-PDF Creator strings; hex search for the three banned colours; a per-page colour census of text, strokes and fills. |
| G8, G9 | The design-system scripts, run in the scratch mirror with `python3 -B`. |
| Fonts and images | PyMuPDF font lists per page, xref scans for `/SMask` and Type 3 fonts, and font-matrix checks for slant. |
| Bounds | PyMuPDF `get_text('dict', clip=INFINITE_RECT())` spans and `get_drawings()` rects, checked against the page, the 72–540 pt tier and the 140.4–471.6 pt measure; protrusion separated by the final character of each line. |
| Float Δ | The page of each float label in `main.aux`, against the page of the first internal link to that label. |
| Loose lines | Full-measure lines (at least 6 words, x0 ≤ 160, x1 465–476); the median of interword gaps above 2.3 pt; flagged at 5.0 pt or more. |
| Runts | A one-word last line of at most 9 characters and 45 pt, after a full line of at least 4 words ending at x ≥ 420; bibliography excluded. |
| Visual | All 47 pages at 150 dpi (`pages/page_01.png` to `pages/page_47.png`), with zoomed re-renders of the figure and table regions from `main.pdf`. Each PNG (1275 × 1650 px, RGB) is identical pixel for pixel to a fresh 150 dpi PyMuPDF render of the reviewed `main.pdf` (all 47 pages), so the renders show the reviewed artifact. |
| Source pinning | `shasum -a 256` over sorted file lists, before and after the pass; the digest is the SHA-256 of the listing. |
