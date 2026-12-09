# Paper 03 — Wave 3B blind visual and typographic critique, round 1 (Opus seat)

| Field | Value |
|---|---|
| Paper | `tk2026p03`, *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra* (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`) |
| Seat | Opus (Claude Opus 5.5, max effort). The rubric gives this seat A1–A3. A4–A8 are scored **provisionally** because the brief asked for all eight axes. Their owners (Neon, Carbon, Reviewer-2) supersede these numbers. |
| Build reviewed | `main.pdf` and `main.log` dated Dec 9 01:14 (`main.tex` 01:13, figure PDFs 01:11–01:12), rendered to `pages/page_01.png` … `page_51.png`. All 51 pages were inspected. |
| Commit | The paper directory is untracked in git. The enclosing repository HEAD is `181f51da3daaa14862d1387014be26ce0ac126b4`. The build is pinned by the mtimes above. |
| Rubric | `_design_system/visual_rubric.md`, all sections |
| Blindness | No prior scorecard, review, author response or other seat's notes were read. |
| Scope | `main.tex`, `sections/*.tex` and `figures/` were read only. This file is the only write. |

Notation: `NN:LL` means `sections/NN_*.tex`, line LL. For example, `05:15` is `sections/05_empirical_scaling_evaluation.tex:15`. Other paths are relative to the paper directory unless they start with `_design_system/`. Page numbers are PDF pages, which equal the PNG index and the printed folio.

---

## 0. Verdict

**Overall 2.5 / 10.** The weighted sum is 5.405 and the cap is 2.5 (A1 2.0 + 0.5), so the reported score is the cap. **Not converged:** G1 and G4 fail, and 28 D-class (blocking) defects are open.

| Axis | Owner | Score | Status |
|---|---|---|---|
| A1 Typography and typesetting | Opus | **2.0** | owned |
| A2 Layout, hierarchy and whitespace | Opus | **2.8** | owned |
| A3 Figures and data graphics | Opus | **7.0** | owned |
| A4 Narrative architecture | Neon | 6.0 | provisional |
| A5 Sentence-level clarity and voice | Neon | 5.0 | provisional |
| A6 Evidence, reproducibility, honesty | Carbon | 5.0 | provisional |
| A7 Citation accuracy and coverage | Carbon | 8.0 | provisional placeholder; Citation-F1 was not computed by this seat |
| A8 Technical rigour | Reviewer-2 | 6.5 | provisional |

Arithmetic (rubric §5 weights):
`0.10·2.0 + 0.10·2.8 + 0.15·7.0 + 0.10·6.0 + 0.10·5.0 + 0.20·5.0 + 0.10·8.0 + 0.15·6.5`
`= 0.20 + 0.28 + 1.05 + 0.60 + 0.50 + 1.00 + 0.80 + 0.975 =` **5.405**.
Cap = min(sᵢ) + 0.5 = 2.0 + 0.5 = **2.5**. Reported = min(5.405, 2.5) = **2.5**.
No axis scores 9.5 or higher, so no "what would make it 10" justification is owed. Each axis still lists `to_reach_10` in §4.

**Defects: 18 critical, 28 major, 24 minor (70 in total).** 28 of them carry a D-class and block convergence under rubric §5 whatever their severity: 17 D-OVERLAP, 1 D-GATE, 6 D-BOX and 4 D-LOG. The JSON fragment in §11 expands them into 35 ledger entries because the underfull cluster is split per file.

**The three things that matter most:**
1. **17 elements overflow the 4.6 in measure past the 6.5 in tier, and 9 of them are clipped at the paper edge** (columns physically lost). The root cause is in `main.tex:13–15`, which silently turns `table*` into an ordinary 4.6 in `table`. Every one of the 15 tables was sized as if it had 6.5–12 in available.
2. **G4 fails.** "Lane A" and "Lane B" are leakage terms in rubric §10, and they are the paper's core vocabulary: 65 source lines plus the artwork of Figs 1 and 5.
3. **G1 fails.** The log has 24 Overfull, 94 Underfull, 8 Warnings, 0 errors and 0 missing characters.

---

## 1. Method and severity scheme

- **Rubric first.** Rubric §§1–12 were read before any page. `main.log` was parsed line by line with the G1 patterns from §6, and each event was attributed to the most recent `(sections/…` file opener in the log. Line ranges are TeX's own, so a few ranges that cross a file boundary are approximate (flagged where it matters).
- **Pages.** All 51 PNGs were viewed at 150 dpi in batches. Positions were measured in pixels:
  - text block x = 292–982 px (4.6 in);
  - wide tier x = 150–1125 px (6.5 in, centred);
  - paper edge 1275 px (8.5 in).
- **Overflow thresholds.** An overflow larger than **68.9 pt** passes the right edge of the 6.5 in tier (D-OVERLAP). One larger than **141.1 pt** is cut off by the paper edge.
- **Figures.** Each figure was checked for palette by sampling pixels on p4, p16, p23, p28 and p33. G5 was checked from PDF `Creator` strings.
- **Severity scheme** (my definition; the rubric defines only D-classes):
  - **critical**: content lost, any element beyond the 6.5 in tier, or a pre-gate failure;
  - **major**: a blocking defect that loses no content (D-BOX or D-LOG inside the tier), or a rubric violation a careful reader notices on the page;
  - **minor**: polish.
- **D-tags.** Every item carries its D-class where one applies. Any D-tagged item blocks convergence regardless of its severity label.

---

## 2. Pre-gate (G1–G10)

| Gate | Result | Detail |
|---|---|---|
| G1 Build log | **FAIL** | 24 `Overfull \hbox`, 94 `Underfull \hbox`, 8 `Warning` lines (`main.log:22, 1386, 1393, 1842, 1846, 1954, 1958, 1962`), 0 `^!` errors, 0 `Missing character`. See §3. |
| G2 Figures | pass | All five figures are vector PDFs placed with `\tkwidegraphic` at the native 6.5 in width. The hero (Fig. 1) is 6.5 × 3.25 in. There is no `scale=`/`height=`. Raster dpi does not apply. |
| G3 Paths | pass | The §6 G3 regex finds nothing in `main.tex`, `sections/*.tex`, `figures/figure_manifest.json`, the sty, the bib, or the `main.pdf` byte strings. No `/Users` or `/home` path appears on any of the 51 rendered pages. PDF Info could not be dumped because no `pdfinfo` is available; the strings scan of `main.pdf` was clean. |
| G4 Lexicon and leakage | **FAIL** | "Lane A" and "Lane B" are §10 leakage terms. They occur in 65 source lines across all nine section files, plus the Fig. 1 and Fig. 5 artwork. The banned word "seamlessly" appears once, but only in a source comment (`main.tex:13`). It is not rendered, but it is a risk if the gate scans sources. No other banned or leakage term was found. |
| G5 Plot provenance | pass | All five figure PDFs report `Creator = tk_plot_style 1.0 (Total Kinematics Technical Series)` and `Producer = Matplotlib 3.11.2`. Sampled colours are the house tokens only. No banned hex values appear (`6366F1`, `8B5CF6`, `FBF9F5`). |
| G6 Honesty | pass | `tkhonesty` with `\tkhardwarestatement[monograph]` appears at `main.tex:38–40`, before §1 (p2). The paper has no plates. |
| G7 Cross-references | pass (typed reading; two cautions) | Checked by script: there are no undefined-reference warnings, no `\tkplaceholder`, and every labelled figure, table, equation and proposition is cited (5 `fig:`, 15 `tab:`, 8 `eq:`, 1 `prop:`). The paper has no plates and no `tkinvariant` boxes. Caution 1: a literal `\texttt{??}` is printed at `06:102` (see M15). Caution 2: §4 calls its four rules invariants but sets them as subsections (`04:11`, `04:24`, `04:36`, `04:47`), and their `sec:inv_*` labels are never cited. If the coordinator reads G7's "invariant" to cover them, G7 fails on four labels. Setting them as `tkinvariant` boxes (rubric lines 185–187) and citing each one with `\cref` would settle it. |
| G8 / G9 | not run by this seat | `validate_bib.py` and the remaining coordinator-run gates were not executed. |
| G10 Fonts | pass on log evidence (`\tkfontreport` not called) | `main.tex` never calls `\tkfontreport`, so the report itself is absent. But fontspec creates all five intended families from OTF files: Libertinus Serif (`main.log:172`), Libertinus Serif Display (207), Inter Regular, SemiBold and italics (240–261), Inconsolata zi4 (278) and Libertinus Math (336). There is no `tk_series Info: … not found` line. On the pages there is no substituted glyph and no faux bold, but there is one faux italic: the run-in head at `03:17` (p10) sets `\texttt{ps}` in italic, and fontspec fakes the slant because Inconsolata has no italic (`AutoFakeSlant=0.15`, sty:298; `main.log:281`). That breaks rubric line 161, not G10 (m24). |

---

## 3. Build-log audit (`main.log`)

### 3.1 Overfull boxes: all 24

"Ends at" is measured on the page (the text block starts at 1.95 in). "Tier" means past the 7.5 in right edge of the 6.5 in tier. "Clipped" means ink reaches the paper edge at 8.5 in.

| # | `main.log` line | Source lines | Overflow | Page | What overflows | Status | Defect |
|---|---|---|---|---|---|---|---|
| 1 | 1680 | 03:26–45 | 216.0 pt | 10 | Table 1 `tab:host_asymmetry` (`lll`) | **clipped** | C01 |
| 2 | 1691 | 03:75 | 23.6 pt | 12 | Eq. (4) `eq:resident_mem` | margin | M01 |
| 3 | 1696 | 03:103–106 | 0.11 pt | 13 | paragraph after Eq. (3) | margin (invisible) | m01 |
| 4 | 1702 | 03:140–165 | 83.5 pt | 15 | Table 2 `tab:rpm_batching_grid` | beyond tier, ends 7.70 in | C02 |
| 5 | 1785 | 04:41–42 | 7.1 pt | 18 | inline `\texttt` run | margin | C03 |
| 6 | 1799 | 04:41–42 | 78.0 pt | 18 | inline `\texttt` run | beyond tier, ends 7.63 in | C03 |
| 7 | 1837 | 04:63–80 | 216.9 pt | 19 | Table 3 `tab:invariants_adoption` | **clipped** | C04 |
| 8 | 1850 | 04:84–89 | 5.0 pt | 19 | paragraph with the `[DERIVED_FROM_ARTIFACTS]` badge | margin | m02 |
| 9 | 1884 | 04:102–118 | 113.5 pt | 20 | Table 4 `tab:provider_reliability` | beyond tier, ends 8.11 in | C05 |
| 10 | 1889 | 05:20–43 | 319.0 pt | 21 | Table 5 `tab:host_sweep_and_snapshots` | **clipped**; ≥ 2 columns lost | C06 |
| 11 | 1921 | 05:75–102 | 184.9 pt | 24 | Table 6 `tab:slice_latency_profile` | **clipped** | C07 |
| 12 | 1926 | 05:116–131 | 204.7 pt | 25 | Table 7 `tab:four_phase_natural_experiment` | **clipped** | C08 |
| 13 | 1945 | 05:157–171 | 107.5 pt | 27 | Table 8 `tab:seat_straggler_barrier` | beyond tier, ends 8.03 in | C09 |
| 14 | 1972 | 05:191–192 | 29.0 pt | 27 | itemize bullet with tied `\texttt` repo names | margin | M03 |
| 15 | 2023 | 06:22–32 | 544.6 pt | 29 | Table 9 `tab:paperorchestra_roles` | **clipped**; last column wholly off-page | C10 |
| 16 | 2110 | 06:66–80 | 257.4 pt | 32 | Table 10 `tab:series_portfolio_mapping` | **clipped** | C11 |
| 17 | 2129 | 06:115 | 30.0 pt | 34 | Eq. (8) `eq:hill_climb_gate` | margin, reaches about 6.97 in | M02 |
| 18 | 2203 | 07:41–42 | 145.4 pt | 37 | playbook item 2, `OMP/OPENBLAS/…=1` | **clipped** | C12 |
| 19 | 2213 | 07:41–42 | 75.9 pt | 37 | playbook item 2, `NSApplication…=2` | beyond tier | C12 |
| 20 | 2264 | 08:17–41 | 153.2 pt | 47 | Table 11 `tab:notation_provenance` | **clipped** | C13 |
| 21 | 2283 | 08:61–79 | 118.3 pt | 48 | Table 12 `tab:unit_reconciliation` | beyond tier, ends 8.18 in | C14 |
| 22 | 2304 | 08:90–132 | 106.6 pt | 49 | Table 13 `tab:32h_timeline` (already `\scriptsize`) | beyond tier, ends 8.02 in | C15 |
| 23 | 2309 | 08:139–152 | 101.8 pt | 50 | Table 14 `tab:tail_outliers` | beyond tier, ends 7.95 in | C16 |
| 24 | 2316 | 08:166–183 | 109.3 pt | 51 | Table 15 `tab:xfail_inventory` | beyond tier, ends 8.07 in | C17 |

### 3.2 Underfull boxes: 94, by file

| File | n | Source lines (TeX ranges) | Dominant cause |
|---|---|---|---|
| `00_meta_and_abstract.tex` | 2 | 33–37 (keywords line; the range runs into `main.tex:35–36`) | keyword list with long unbreakable compounds at body size |
| `02_related_work.tex` | 10 | 12–15, 32–36, 42–46, plus one cross-file range "45–5" | long hyphenated compounds and citation clusters in a justified 4.6 in measure |
| `03_two_lane_capacity_model.tex` | 12 | 13–16, 18–20 (×4), 23, 59–60, 167–171 (×2), plus one cross-file range "47–5" | mono provenance badges and `ps` RSS strings |
| `04_workstation_invariants.tex` | 20 | 8–10 (×3), 29–31, 32–34, 38–42, 44–46, 55–57, 60, 91–92, 99 (×3) | mono identifiers (`tkinter.Tk.__init__`, commit hashes, paths) |
| `05_empirical_scaling_evaluation.tex` | 9 | 48–49, 62–65, 67–69, 147–149, 191–192 (×3) | mono timestamps (p22 "Between ⎵⎵ 2026-12-07 11:36:18 EST ⎵⎵ and …"), repo/slice names |
| `06_multi_family_paperorchestra.tex` | 21 | 26–30 (Table 9 `p{4.3cm}` cells), 35–36, 39–41 (p30 bib keys), 43–45, 55–59, 96–99, 103–104 | justified narrow `p{}` cells; mono keys and job names |
| `07_limitations_and_conclusion.tex` | 18 | 13–16, 18–20, 22–25 (×5), 32–35, 42–45, 62–64, 66 | mono repo lists (p36 "yet across tk1, hand1, glove1, …"), timestamps |
| `08_appendices.tex` | 2 | 50–51 | inline maths and keys in App. B list |

### 3.3 Warnings: all 8

| `main.log` | Warning | Source | Fix |
|---|---|---|---|
| 22 | ``You have requested package `../../_design_system/tk_series', but the package provides `tk_series'`` | `main.tex:6` | `\usepackage{tk_series}`. The build line at `main.tex:3` already sets `TEXINPUTS=../../_design_system:`. (M05) |
| 1386 | unicode-math: using `\overbracket`/`\underbracket` from mathtools | sty-level | base-level: `\unimathsetup{warnings-off={mathtools-colon,mathtools-overbracket}}` in `_design_system/tk_series.sty`. (M08) |
| 1393 | unicode-math: overwriting the mathtools colon commands | sty-level | same as above. (M08) |
| 1842, 1846 | hyperref: Token not allowed in a PDF string (Unicode) | heading `04:82` (`$N = 1{,}453$`) | `\texorpdfstring{$N = 1{,}453$}{N = 1,453}`. (M06) |
| 1954, 1958, 1962 | hyperref: Token not allowed in a PDF string (Unicode), ×3 | heading `05:185` (`\texttt{18:58 EST} $\to$ \texttt{19:35 EST}`) | `\subsection{Post-snapshot operational delta (18:58--19:35 EST)}`: no mono, no maths. (M07) |

### 3.4 Errors and missing glyphs

There are 0 `^!` errors and 0 `Missing character` lines. Per rubric §5, `\hfuzz`, `\hbadness` and `\vbadness` must not be raised to hide any of the boxes above. None of the fixes below does.

---

## 4. Axis scores

How this section works:
- Every deduction cites a location. IDs (C, M, m) refer to §5.
- On each axis the deductions add up to 10 minus the score.
- The 17 overflows are deducted on both A1 and A2. This is deliberate. Rubric §5 classes them both as typesetting (D-BOX, "any overfull … `\hbox`") and as layout (D-OVERLAP, "any element beyond the 6.5 in wide tier"). The general 0-anchor, "a blocking defect in this axis's territory", applies to each axis on its own.

### A1 Typography and typesetting — 2.0 (owned)

**Anchor.** A1 falls below the 5-anchor ("default-LaTeX look, fallback faces, manual spacing hacks") because blocking D-BOX and D-OVERLAP defects sit in A1's own territory. It stays above 0 because the faces, upright units, maths fonts, en-dash ranges and booktabs rules are right on every page, apart from one faux-italic mono word (m24).

| Deduction | Points | Where |
|---|---|---|
| 17 overfull elements end past the 6.5 in tier, and 9 are clipped at the paper edge (C01–C17) | −4.5 | p10, 15, 18, 19, 20, 21, 24, 25, 27, 29, 32, 37, 47, 48, 49, 50, 51 |
| Overfull lines into the margin: Eq. 4, Eq. 8, an item, two paragraphs (M01, M02, M03, m01, m02). Plus 94 underfull lines, most caused by mono runs (M04) | −1.0 | p12, 13, 19, 27, 34; §3.2 |
| Title Case in 33 section heads and the proposition title. 15 run-in heads print a doubled full stop ".." (M11, M12). One run-in head sets mono `ps` in faux italic (m24) | −0.5 | §6; p10 |
| 46 mono provenance badges and mono timestamps (M13). A literal `??` (M15). Markdown `**…**` printed as text (M14) | −0.5 | passim; p34; p14 |
| 93 `\textbf` (on 80 source lines) used for emphasis, list labels, caption run-ins and cells (M26). Maths not bold inside bold heads (m08) | −0.4 | passim; p15, 19, 27 |
| Numerics: no siunitx `S` columns (m05); `\tkqty` never used and empty-unit `\SIrange{…}{…}{}` (m07); `$<0.1$` relation spacing (m04); "60m", "@", "&" shorthand (m15) | −0.4 | all 15 tables; 00:25, 03:36 |
| Table 13 set in `\scriptsize`, below its role size (rubric line 162) (M21) | −0.3 | 08:89, p49 |
| Hyphenation in narrow justified `p{}` cells; heads wrapping to leave one word on the last line (m09, m11) | −0.2 | p13, 15, 17, 18, 21, 29, 49, 50, 51 |
| Inline maths: tall inline construct and a line break inside inline maths (m13). Keyword line at body size with a bold label (m10) | −0.2 | p34, 47; p2 |
| **Total** | **−8.0** | **2.0** |

- **to_reach_10:**
  - Rebuild the 15 tables at the 4.6 in measure: `tabularx` with raggedright `X` columns, `S` columns, two-line `makecell` headers, and `threeparttable` notes.
  - Break Eqs. 4 and 8 with `split`.
  - Get G1 to 0 overfull, 0 underfull and 0 warnings without touching `\hbadness` or `\hfuzz`.
  - Sentence case for every head, with no trailing full stop on run-ins.
  - Delete the badges, the `**` and the `??`.
  - Use italic for emphasis.
  - Restore `\small` on Table 13.
  - Use `\tkqty` for every quantity.
- **weakest_section:** §5 (`05_empirical_scaling_evaluation.tex`): Tables 5–8 are clipped or past the tier, plus M03, mono timestamps and a one-word head wrap.

### A2 Layout, hierarchy and whitespace — 2.8 (owned)

**Anchor.** Rubric §5 (line 99) defines D-OVERLAP to include "any element beyond the 6.5 in wide tier". That is a blocking defect in A2's territory. A2 is held at 2.8 because the running heads, title block, honesty box and the five wide-tier figures sit correctly, and the hierarchy reads at a glance.

| Deduction | Points | Where |
|---|---|---|
| 17 elements past the 6.5 in tier (C01–C17) | −4.0 | as A1 |
| Near-empty pages and holes: p39 is 75 % blank and p46 is 97 % blank, both from forced `\clearpage`s. p50 has a 3.4 in hole before the float-only p51 (M16, M17, M18) | −1.0 | `main.tex:50`, `main.tex:54`; 08:154–183 |
| Displaced floats: four of the five figures land two or three pages after their first mention (M19). Tables 11 and 13 float above their own appendix heads (M25) | −1.0 | Fig. 2 p14→16, Fig. 3 p21→23, Fig. 4 p25→28, Fig. 5 p31→33; p47, p49 |
| The abstract spills from p1 to p2, and its final honesty sentence sits directly above the honesty box saying the same thing (M09, M10) | −0.4 | p1–2 |
| Headings stacked with no text between them (M20, m20) | −0.3 | p35 (07:6→07:8), p38 (07:54→07:56) |
| All 20 floats use `[t]` instead of `[tbp]` (m18). `\vspace{2pt}` plus minipage notes (m06). Short pages (m03) | −0.3 | p14, 24, 34 |
| Tables were designed for the wide tier at all, though rubric line 182 reserves it for figures. The root cause is the remap at `main.tex:13–15` (m19) | −0.2 | `main.tex:13–15` |
| **Total** | **−7.2** | **2.8** |

- **to_reach_10:**
  - Set every table on the 4.6 in measure and delete the `main.tex:13–15` remap.
  - Use `[tbp]`.
  - Remove both `\clearpage`s (use `\FloatBarrier` from the already-loaded `placeins` where floats must not cross a boundary).
  - Move the Fig. 2–5 environments next to the paragraph of their first citation (M19).
  - Add `\suppressfloats[t]` after the App. A and App. C heads.
  - Cut the abstract so it ends on p1.
  - Give 07:6 a lead paragraph.
- **weakest_section:** §8 appendices: five tables past the tier (Tables 11–15), two tables above their own heads, the p50 hole and the float-only p51.

### A3 Figures and data graphics — 7.0 (owned)

**Anchor.** A3 sits between 5 and 8. The figures are consistent, so the 8-anchor's "styled inconsistently" does not apply. But no caption opens with its takeaway, and the one diagram is matplotlib rather than TikZ (rubric line 213).

| Deduction | Points | Where |
|---|---|---|
| None of the five captions opens with its takeaway (rubric line 208). Bold `\textbf{a,}` run-ins. The Fig. 2 caption ends on a one-word widow ("ary."). The Fig. 5 caption has a loose "40 → 48" line (M22) | −1.5 | 01:27–31, 03:172–176, 05:53–57, 05:178–183, 06:84–88 |
| Fig. 5 is a diagram drawn in matplotlib, not TikZ. Its cards have unequal widths, the Lane A band stops at about two-thirds of the width, and the "publication lock" node sits outside both bands (M23) | −0.8 | 06:84–88, p33 |
| "Lane A" and "Lane B" are baked into the artwork of Figs. 1 and 5 (part of C18) | −0.4 | p4, p33 |
| Fig. 2 keeps a legend although its series are labelled directly (m17) | −0.3 | p16 |
| **Total** | **−3.0** | **7.0** |

- **Credits, verified on the renders:**
  - house palette tokens only, sampled (cobalt `#2C5896`, vermilion `#C4572A`, green `#1F8A6C`, mauve `#B46A94`);
  - Inter labels at one consistent size;
  - no overlapping labels and no clipping;
  - vector PDFs at the native 6.5 in width;
  - G5 Creator strings present.
- **to_reach_10:**
  - Rewrite the five captions to open with the takeaway, without bold run-ins.
  - Redraw Fig. 5 in TikZ in the house styles.
  - Rename the lanes in the Fig. 1 and Fig. 5 artwork and re-render both.
  - Drop the Fig. 2 legend.
- **weakest_section:** §6 (Fig. 5).

### A4 Narrative architecture — 6.0 (provisional; Neon owns)

| Deduction | Points | Where |
|---|---|---|
| The abstract runs about 490 words (crude count; each maths group counts as one word) in eight sentences, six of them over 45 words. It has no main limitation (rubric line 221) and spills to p2 (M09) | −1.0 | 00:22–31 |
| The conclusion restates the abstract's numbers (rubric line 224) (M27) | −1.0 | 07:49–51 |
| The hardware-honesty statement is restated six times outside the box (M10) | −0.7 | 00:30, 01:44–46, 07:31–34, 07:59, 08:154–156, 08:163 |
| Leakage about this manuscript's own drafts (M24) | −0.5 | 08:45–46, 08:53, 08:63 |
| Log-style and catalogue-style subsections that do not advance the argument | −0.5 | 05:185–193, 06:47–80 |
| Table 9 repeats the list at 06:34–46 (C10) | −0.3 | 06:17–32 |
| **Total** | **−4.0** | **6.0** |

- **to_reach_10:**
  - Rebuild the abstract in the rubric's order: question, approach, main result with its evidence class, main limitation. Keep it to one page.
  - The conclusion gives implications and next steps only.
  - State the honesty statement in the box and once in the limitations section.
  - Reduce 05:185–193 to one sentence, and 06:47–80 to its table.
- **weakest_section:** the abstract (`00_meta_and_abstract.tex`), with §7's conclusion close behind.

### A5 Sentence-level clarity and voice — 5.0 (provisional; Neon owns)

| Deduction | Points | Where |
|---|---|---|
| 64 running-text sentences run over 45 words by a crude count, 22 of them over 60 (rubric line 233; lists and quotations are exempt). Six of the eight abstract sentences are among them (M28) | −2.0 | every section; longest at 00:28, 03:169, 04:55, 05:139, 07:18, 07:51; full list in M28 |
| "Lane A" and "Lane B" as the paper's core vocabulary, opaque to an outside reader (C18) | −1.0 | 65 lines |
| Intensifiers with no evidence: "sharply" (00:23, 03:76), "completely" and "strictly" (04:39), "strictly" (04:45), "critically" (04:84), "strict" (05:187) | −1.0 | as listed |
| BibTeX keys, badges and `??` set as prose (m22, M13, M15) | −0.7 | 06:39–40, 08:53; passim; 06:102 |
| Inconsistencies: `VECLIB` name (m23); "1,024" vs "1024" (m15); double negatives such as "by $-48.9\%$" (m22) | −0.3 | 07:41 vs 04:18; Table 12; 03:37 etc. |
| **Total** | **−5.0** | **5.0** |

- **to_reach_10:** split every sentence over 45 words; rename the lanes; delete the intensifiers; turn keys and badges into words; make names and number formats consistent.
- **weakest_section:** the abstract.

### A6 Evidence, reproducibility and honesty — 5.0 (provisional; Carbon owns)

| Deduction | Points | Where |
|---|---|---|
| Evidence the reader cannot read: columns are physically lost in Tables 1, 3, 5, 6, 7, 9, 10 and 11 and in the 07:41 playbook line (C01, C04, C06, C07, C08, C10, C11, C12, C13) | −2.0 | p10, 19, 21, 24, 25, 29, 32, 37, 47 |
| No figure-regeneration commands (rubric line 245). The reproducibility paragraph at 07:65–67 names the snapshot but gives no command | −1.5 | 07:65–67 |
| Self-contradictions. 06:116 forbids font-shrinking hacks, yet 08:89 sets Table 13 in `\scriptsize` (7.5 pt, sty:193). 06:99–103 make zero overfull and underfull boxes part of the acceptance bar, and 06:117 says the same process governs the publication of these monographs, yet this build logs 24 and 94 (M21, m21) | −0.5 | 06:99–103, 06:116–117, 08:89 |
| Table 12 prints superseded "Unharmonized Draft" values as a data column (M24, m16) | −0.5 | 08:63 |
| Evidence class signalled by mono badges instead of words (M13). This seat ran no trace spot-check | −0.5 | passim |
| **Total** | **−5.0** | **5.0** |

- **to_reach_10:** make every table readable; add the regeneration command for each figure (`figures/figure_manifest.json` already records the generators); resolve both contradictions; delete the draft column; state the evidence class in words.
- **weakest_section:** §5 (four evidence tables are clipped or past the tier).

### A7 Citation accuracy and coverage — 8.0 (provisional placeholder; Carbon owns)

- The rubric scores A7 on Citation-F1 alone (§7: 8 means F1 ≥ 0.80).
- This seat did not compute F1. 8.0 is a neutral placeholder, and Carbon's computed number replaces it.
- Formatting observations are passed on without deduction: m14 (bibliography format), m22 (keys printed in prose), and 16 self-citation boilerplate notes.

### A8 Technical rigour — 6.5 (provisional; Reviewer-2 owns)

Two major objections are open. Rubric line 328 caps A8 at 8.0. The 8-anchor is "one major objection open", so two majors place the score between the 8-anchor and the 5-anchor.

| # | Severity | Where | Objection | Evidence that would resolve it | Points |
|---|---|---|---|---|---|
| 1 | major | 05:107–141, Table 7 | The overnight-versus-afternoon "natural experiment" changes host load, slice mix, seat mix and time of day all at once (n = 47 vs 131). The latency gap cannot be attributed to compute-lane contention. | Stratify by slice and seat, or rerun with a fixed mix. Report the effect with an interval. | −1.5 |
| 2 | major | 00:26, 03:88–106 | The HTTP 429 cliff at about 130 agents is read as a shared per-user RPM bucket. A gateway burst limit or concurrency limit would produce the same cliff. | Quota documentation, or a probe at fixed concurrency that varies only the request rate. | −1.0 |
| 3 | minor | 00:26, 03:168 | The 50× TPS figure is analytical, but it sits among measured numbers in the abstract without its evidence class. | Label it analytical in the abstract, or measure tokens per request. | −0.4 |
| 4 | minor | Table 5 | One snapshot per sweep point, with no spread and no repeats. | Repeat each point at least three times and report the range. | −0.3 |
| 5 | minor | 03:121 | Proposition 1 states no assumptions (arrival process, service-time distribution, stationarity). | State them in the proposition. | −0.3 |
| | | | | **Total** | **−3.5 → 6.5** |

- **to_reach_10:** resolve objections 1 and 2 with the evidence listed, then the three minors. Rubric line 328 caps A8 at 8.0 while any major objection is open.
- **weakest_section:** §5 (`05_empirical_scaling_evaluation.tex`): objection 1, Table 7.

Arithmetic, repeated from §0: weighted = 5.405; cap = min(sᵢ) + 0.5 = 2.0 + 0.5 = 2.5; reported **2.5 / 10**.

---

## 5. Defects

Severity follows §1. D-classes follow rubric §5.

**How the D-class counts work:**
- C01–C17 are D-OVERLAP and also D-BOX, because every one is an `Overfull \hbox`. §0 counts each item once, under its primary class.
- G1's failure is carried by the D-BOX and D-LOG items. It is not filed a second time as a D-GATE.

Width estimates for fixes come from the log: natural width = 4.6 in + overflow. Rebuild once and re-read the log to confirm each fix.

### 5.0 Root cause and shared fix patterns

**Root cause (`main.tex:13–15`, filed as m19):**

```latex
% Make figure*/table* in single-column article center on the 6.5in wide tier seamlessly
\renewenvironment{figure*}[1][tbp]{\begin{figure}[#1]}{\end{figure}}
\renewenvironment{table*}[1][tbp]{\begin{table}[#1]}{\end{table}}
```

- The comment is false. The remap adds no width: `table*` becomes an ordinary 4.6 in `table`.
- The seven `table*` environments (05:15, 05:70, 05:111, 06:17, 06:61, 08:85, 08:161) and the eight plain `table`s were all built as if 6.5–12 in were available.
- The figures are unaffected only because `\tkwidegraphic` (sty:681) centres them on the tier by itself.
- "seamlessly" is on the banned list. It sits only in a source comment, but it goes with the lines.
- **Fix:** delete lines 13–15. Rename every `figure*`/`table*` to `figure`/`table`, and use `[tbp]` (rubric line 181).

**Shared preamble.** Add after `main.tex:11`. `array`, `tabularx`, `booktabs` and `siunitx` are already loaded (sty:415–422). `threeparttable`, `makecell` and `longtable` are loaded at `main.tex:9–11` but never used.

```latex
\newcolumntype{L}{>{\raggedright\arraybackslash}X}
\newcolumntype{P}[1]{>{\raggedright\arraybackslash}p{#1}}
```

**Pattern T1 (text table on the measure; preferred, rubric lines 162, 167, 182):**

```latex
\begin{table}[tbp]
  \centering\small
  \caption{<Takeaway sentence first.> <Detail.>}\label{tab:...}
  \begin{threeparttable}
  \begin{tabularx}{\linewidth}{@{}P{0.24\linewidth} L L@{}}
    \toprule
    Head one & Head two & Head three \\
    \midrule
    ... \\
    \bottomrule
  \end{tabularx}
  \begin{tablenotes}\footnotesize
    \item[a] Note text (replaces the \vspace{2pt} + minipage notes, m06).
  \end{tablenotes}
  \end{threeparttable}
\end{table}
```

**Pattern T2 (numeric table on the measure):** use `tabular*` with `\extracolsep{\fill}`, siunitx `S` columns, and braced text headers.

```latex
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}} l S[table-format=3.0] S[table-format=2.2] @{}}
  \toprule
  & {Agents} & {Load} \\
  & & {(1 min)} \\
```

**Pattern T3 (wide fallback; use only where T1/T2 cannot hold the content):**
- It costs A2 under rubric line 182, which reserves the wide tier for figures.
- `tkwidebox` (sty:697–699) is `\hbox to\linewidth{\hss…\hss}`. It centres an unconstrained box, so a table naturally wider than 6.5 in would still overflow inside it. The width must be constrained with `tabularx{\tkwidewidth}`:

```latex
\begin{table}[tbp]
  \centering\small
  \caption{...}\label{tab:...}            % the caption stays on the 4.6 in measure
  \tkwide{\begin{tabularx}{\tkwidewidth}{@{}P{1.3in} L L L@{}} ... \end{tabularx}}
\end{table}
```

### 5.1 Critical (18)

#### C01: Table 1 `tab:host_asymmetry` is clipped (D-OVERLAP, D-BOX)
- **Where:** p10. `03:21–45`, tabular at 03:26 `{@{}lll@{}}`. `main.log:1680`, overfull 216.0 pt.
- **Symptom:** three `l` columns never wrap. The natural width is 7.59 in, and ink runs to the paper edge, so the right-hand column is cut off.
- **Fix (Pattern T1):**

```latex
\begin{tabularx}{\linewidth}{@{}P{0.26\linewidth} L L@{}}
  \toprule
  Subsystem or workload & Measured specification & Operational implication \\
```

Also replace `\texttt{[MEASURED]}` in the caption (03:23) with words (M13), and open the caption with its takeaway (M22 pattern).

#### C02: Table 2 `tab:rpm_batching_grid` runs past the tier (D-OVERLAP, D-BOX)
- **Where:** p15. `03:135–165`, tabular at 03:140 `{@{}lrrrrr@{}}`. `main.log:1702`, 83.5 pt. Natural width 5.76 in; the table ends at 7.70 in.
- **Symptom:** the widest rows are the bold panel titles. Line 03:142 reads `\multicolumn{6}{@{}l}{\textbf{Panel A: Interaction-Pattern Batching \& Reasoning-Depth Multiplier (Illustrative \SI{100}{RPM} Ref.\textsuperscript{*})}}`, and 03:151 is similar.
- **Fix:**

```latex
\multicolumn{6}{@{}l}{\emph{Panel A: batching and reasoning depth}} \\
% ... rows ...
\multicolumn{6}{@{}l}{\emph{Panel B: <short title>}} \\
```

Move "illustrative 100 RPM reference" into the caption, and switch the five numeric columns to `S`. If the body is still wider than 4.6 in, use two-line headers such as `\makecell[r]{Turn\\(\si{\second})}`.

#### C03: inline Objective-C call overflows (D-OVERLAP, D-BOX)
- **Where:** p18. `04:41–42`. `main.log:1785` (7.1 pt) and `main.log:1799` (78.0 pt). The line ends at 7.63 in.
- **Symptom:** two inline mono runs cannot break: `\texttt{objc\_msgSend([NSApplication sharedApplication], @selector(setActivationPolicy:), 2)}` and `\texttt{NSApplicationActivationPolicyProhibited = 2}`.
- **Fix:** display the call in the `verbatim` style already used at 04:16–19.

```latex
... loads \texttt{libobjc.dylib} through \texttt{ctypes} and sends
\begin{verbatim}
objc_msgSend([NSApplication sharedApplication],
             @selector(setActivationPolicy:), 2)
\end{verbatim}
\noindent which sets the activation policy to
\texttt{NSApplicationActivationPolicyProhibited} (value~2): no Dock icon,
no menu bar and no focus theft.
```

Set the dotted identifiers on 04:41 with the sty's breakable `\tkpath` (sty:468), e.g. `\tkpath{tkinter.Tk.__init__}`. `\tkpath` takes underscores unescaped.

#### C04: Table 3 `tab:invariants_adoption` is clipped (D-OVERLAP, D-BOX)
- **Where:** p19. `04:58–80`, tabular at 04:63 `{@{}llrl@{}}`. `main.log:1837`, 216.9 pt. Natural width 7.60 in.
- **Fix (Pattern T1):**

```latex
\begin{tabularx}{\linewidth}{@{}P{0.2\linewidth} L r L@{}}
  \toprule
  Invariant & Mechanical control & Adoption & Failure prevented \\
```

#### C05: Table 4 `tab:provider_reliability` runs past the tier (D-OVERLAP, D-BOX)
- **Where:** p20. `04:97–118`, tabular at 04:102 `{@{}lrrrrrrr@{}}`. `main.log:1884`, 113.5 pt. Natural width 6.17 in; ends at 8.11 in.
- **Fix (Pattern T2):** short route labels (at most about 1.1 in), abbreviated headers, and un-bold the legacy row (M26). The estimate is about 4.5 in. If the route names cannot be shortened, use Pattern T3.

```latex
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}} l
    S[table-format=4.0] S[table-format=4.0] S[table-format=2.1]
    *{4}{S[table-format=3.0]} @{}}
  \toprule
  Route & {Runs} & {Accepted} & {\%} & {Fixed} & {Esc.} & {Disc.} & {Other} \\
```

#### C06: Table 5 `tab:host_sweep_and_snapshots` is clipped, with columns lost (D-OVERLAP, D-BOX)
- **Where:** p21. `05:15–43`, tabular at 05:20 `{@{}clrrrrrrl@{}}`. `main.log:1889`, 319.0 pt. Natural width about 9.0 in. At least two columns are off the page.
- **Symptom:** one table carries nine columns, two kinds of row (sweep points and snapshots), prose cells and five footnote marks.
- **Fix:** split it into two tables on the measure. Every number below is copied from 05:26–33 and the notes at 05:37–41. Then change each `\ref{tab:host_sweep_and_snapshots}` (find them with `grep -n host_sweep_and_snapshots sections/*.tex`) to point at the right new label.

```latex
\begin{table}[tbp]
  \centering\small
  \caption{Load stays below the 15-core knee until the 130-agent burst,
    which is also the only point where the upstream returns HTTP~429
    (five-point sweep, 2026-12-08).}
  \label{tab:host_sweep}
  \begin{threeparttable}
  \begin{tabular*}{\linewidth}{@{\extracolsep{\fill}} l
      S[table-format=3.0] S[table-format=1.2] S[table-format=3.1]
      S[table-format=2.2] S[table-format=2.2] @{}}
    \toprule
          & {Agents} & {RSS}        & {Per agent}  & {Load}    & {Swap} \\
          &          & {(\si{GiB})} & {(\si{MiB})} & {(1 min)} & {(\si{GiB})} \\
    \midrule
    $P_1$\tnote{a} & 18  & 2.02 & 115.0 & 7.89  & 11.06 \\
    $P_2$\tnote{b} & 48  & 6.12 & 130.6 & 10.85 & 10.70 \\
    $P_3$\tnote{c} & 90  & 8.74 & 99.4  & 5.74  & 13.72 \\
    $P_4$\tnote{d} & 130 & 9.57 & 75.4  & 20.43 & 18.85 \\
    $P_5$\tnote{e} & 95  & 5.67 & 61.1  & 10.44 & 18.19 \\
    \bottomrule
  \end{tabular*}
  \begin{tablenotes}\footnotesize
    \item[a] Baseline mixed workload; no upstream errors; heavy compute
      \tkqty{5.40}{GiB} (process count not recorded). RSS reconciles as
      $18 \times \tkqty{115.0}{MiB} / 1024 = \tkqty{2.021}{GiB}$
      (App.~\ref{app:unit_reconciliation}).
    \item[b] After pruning about \tkqty{4}{GiB} of temporary scratch; five
      heavy-compute processes at \tkqty{1.45}{GiB}; no upstream errors (41\,\% free).
    \item[c] After pruning 86 Git worktrees (104 to 18); one heavy-compute
      process at \tkqty{0.39}{GiB}; no upstream errors (more than 60\,\% idle).
    \item[d] Peak burst; the upstream returned HTTP~429 at the RPM limit (34\,\% free).
    \item[e] After cancelling 32 priority-1 threads while three background
      tasks drained; load fell 48.9\,\% and per-agent RSS 53.2\,\% relative to
      $P_2$; no critical-path failures.
  \end{tablenotes}
  \end{threeparttable}
\end{table}

\begin{table}[tbp]
  \centering\small
  \caption{The afternoon CAD and \texttt{pytest} mix drove 15-minute load to
    74.60, about five times the core count, with only about 20 agents running.}
  \label{tab:host_snapshots}
  \begin{threeparttable}
  \begin{tabular}{@{}l S[table-format=3.2] S[table-format=3.2]@{}}
    \toprule
                                  & {$S_1$ (11:50:59)} & {$S_2$ (18:44:10)} \\
    \midrule
    Agents                        & 21    & 18    \\
    Total RSS (\si{GiB})          & 1.75  & 1.76  \\
    Per agent (\si{MiB})          & 85.2  & 100.1 \\
    Load, 1 min                   & 15.01 & 35.27 \\
    Load, 5 min                   & 17.91 & 50.82 \\
    Load, 15 min                  & 29.41 & 74.60 \\
    Swap used / total (\si{GiB})  & {7.99 / 9.22} & {9.95 / 11.26} \\
    HTTP~429 responses            & 0     & 0     \\
    \bottomrule
  \end{tabular}
  \begin{tablenotes}\footnotesize
    \item $S_1$: ten Python workers at 97--111\,\% CPU each (\texttt{glove1} and
      \texttt{tk1} \texttt{pytest}, \texttt{dog1} at \tkqty{1.33}{GiB}, \texttt{hand1}
      CAD, three fuzzers). $S_2$: concurrent \texttt{dog1} CAD builds,
      \texttt{probe\_h} at \tkqty{1.76}{GiB}, and \texttt{tk1} \texttt{pytest} fixtures.
      Times are EST on 2026-12-08.
  \end{tablenotes}
  \end{threeparttable}
\end{table}
```

Estimated widths: about 3.7 in for the sweep table and about 2.6 in for the snapshot table. The captions are examples of the takeaway-first form; the author owns the wording.

#### C07: Table 6 `tab:slice_latency_profile` is clipped (D-OVERLAP, D-BOX)
- **Where:** p24. `05:70–102`, tabular at 05:75 `{@{}llrrrrrrr@{}}`. `main.log:1921`, 184.9 pt. Natural width 7.16 in.
- **Fix:**
  - Replace the "Workload Class" column with italic group rows.
  - Keep reports, median, mean and p90 in the body (about 3.8 in).
  - Move dispatches, retries and rounds to Appendix C or to the text.
  - Set slice keys with `\tkpath`.

```latex
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}} l
    S[table-format=2.0] *{3}{S[table-format=3.1]} @{}}
  \toprule
  Slice & {Reports} & {Median} & {Mean} & {p90} \\
        &           & \multicolumn{3}{c}{(\si{\minute})} \\  % keep the table's current unit
  \midrule
  \multicolumn{5}{@{}l}{\emph{Compute-heavy slices}} \\
  \tkpath{tk1/cad-spec} & ... \\
```

#### C08: Table 7 `tab:four_phase_natural_experiment` is clipped (D-OVERLAP, D-BOX)
- **Where:** p25. `05:111–131`, tabular at 05:116 `{@{}llrrrrrr@{}}`. `main.log:1926`, 204.7 pt. Natural width 7.43 in.
- **Fix:** replace the two text columns ("Campaign Phase (EST Window)" and "Host & Concurrency Regime") with a short phase label. Move each window and regime into a `tablenotes` item. The estimate is about 4.4 in; if it is still tight, drop the mean, since A8 objection 1 asks for intervals instead.

```latex
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}} l
    S[table-format=3.0] *{4}{S[table-format=3.1]} S[table-format=1.0] @{}}
  \toprule
  Phase & {$n$} & {Median} & {Mean} & {p90} & {Max} & {$\ge \tkqty{2}{\hour}$} \\
  \midrule
  1\tnote{a} & ... \\
```

#### C09: Table 8 `tab:seat_straggler_barrier` runs past the tier (D-OVERLAP, D-BOX)
- **Where:** p27. `05:152–171`, tabular at 05:157 `{@{}lrrrrrrr@{}}`. `main.log:1945`, 107.5 pt. Natural width 6.09 in; ends at 8.03 in.
- **Fix:** shorten the stub to under about 1 in ("Opus", "Carbon", "Neon", "Barrier, 3 seats"). Move "Fastest / Slowest" into the caption or a note. Use `S` columns.

```latex
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}} l S[table-format=3.0] *{5}{S[table-format=3.1]} @{}}
  \toprule
  Seat or barrier & {$n$} & {p25} & {Median} & {Mean} & {p90} & {Max} \\
```

#### C10: Table 9 `tab:paperorchestra_roles` is clipped, last column wholly off the page (D-OVERLAP, D-BOX)
- **Where:** p29. `06:17–32`, tabular at 06:22 `{@{}llllp{4.3cm}@{}}`. `main.log:2023`, 544.6 pt. Natural width 12.1 in.
- **Symptom:** the fourth column, "Owned Artifacts", is `l`, so 70–90-character cells sit on one line. The table also repeats the list at 06:34–46.
- **Preferred fix:** delete 06:17–32 and its label, and point the text at the list.
- **Otherwise (Pattern T1, without the Lane column; cell text abridged from 06:26–29):**

```latex
\begin{tabularx}{\linewidth}{@{}P{0.17\linewidth} P{0.2\linewidth} L L@{}}
  \toprule
  Role & Model (effort) & Owns & Prevents \\
  \midrule
  Design    & Claude Opus~5.5 (max)   & outline, style file, figure specs, claims ledger, blind page review & structural sprawl, inconsistent palettes, inaccessible plots \\
  Forensics & Gemini~4 Carbon (high)  & Git audits, discrepancy tables, bibliography & invented authors, stale preprints, MB/MiB mixing \\
  Prose     & Gemini~4 Neon (xhigh)   & evidence dossiers, sections, equations, tables & unverifiable filler, missing denominators, broken references \\
  Rendering & deterministic tools     & plates, vector PDFs, builds, page images & swap thrash, rescaled figure fonts, figure--text drift \\
  \bottomrule
\end{tabularx}
```

#### C11: Table 10 `tab:series_portfolio_mapping` is clipped (D-OVERLAP, D-BOX)
- **Where:** p32. `06:61–80`, tabular at 06:66 `{@{}llllrl@{}}`. `main.log:2110`, 257.4 pt. Natural width 8.16 in.
- **Fix:**
  - Replace the `\citep` lists in cells with paper numbers, and cite once in the text.
  - Merge "Source Repos" into the scope column.
  - Rename the "Dominant Lane~A Workload" header (C18).

```latex
\begin{tabularx}{\linewidth}{@{}l P{0.12\linewidth} L S[table-format=2.0] L@{}}
  \toprule
  Vol. & Papers & Dominant compute workload & {\texttt{xfail}} & Repositories and verification scope \\
```

#### C12: playbook item 2 overflows twice, once clipped (D-OVERLAP, D-BOX)
- **Where:** p37. `07:41–42`. `main.log:2203` (145.4 pt, clipped) and `main.log:2213` (75.9 pt).
- **Symptom:** `\texttt{OMP}/\texttt{OPENBLAS}/\texttt{VECLIB}/\texttt{NUMEXPR\_NUM\_THREADS=1}` and `\texttt{NSApplicationActivationPolicyProhibited=2}` cannot break. The slash shorthand also implies a variable `VECLIB_NUM_THREADS` that does not exist; 04:18 correctly says `VECLIB_MAXIMUM_THREADS` (m23).
- **Fix** (this also replaces the bold label, M26):

```latex
\item \emph{Enforce host isolation mechanically.} Set \texttt{OMP\_NUM\_THREADS},
  \texttt{OPENBLAS\_NUM\_THREADS}, \texttt{VECLIB\_MAXIMUM\_THREADS} and
  \texttt{NUMEXPR\_NUM\_THREADS} to~1. Run read-only probes in temporary clones
  with \texttt{PYTHONDONTWRITEBYTECODE=1}. On macOS, set the activation policy to
  \texttt{NSApplicationActivationPolicyProhibited} only after \texttt{\_tkloaded}
  is true. Prune scratch files and finished worktrees between waves.
```

#### C13: Table 11 `tab:notation_provenance` is clipped (D-OVERLAP, D-BOX)
- **Where:** p47. `08:12–41`, tabular at 08:17 `{@{}lll@{}}`. `main.log:2264`, 153.2 pt. Natural width 6.72 in.
- **Fix (Pattern T1),** plus `\suppressfloats[t]` after 08:8 (M25):

```latex
\begin{tabularx}{\linewidth}{@{}P{0.24\linewidth} L P{0.16\linewidth}@{}}
  \toprule
  Symbol or tag & Definition & First use \\
```

Once the badges are gone (M13), the five provenance-tag rows become evidence-class rows written in words.

#### C14: Table 12 `tab:unit_reconciliation` runs past the tier (D-OVERLAP, D-BOX)
- **Where:** p48. `08:56–79`, tabular at 08:61 `{@{}lrrrrrr@{}}`. `main.log:2283`, 118.3 pt. Natural width 6.24 in; ends at 8.18 in.
- **Fix:**
  - Drop "Recomputed Total", which repeats the reconciliation (m16).
  - Drop "Unharmonized Draft" (M24).
  - Replace the `2.02*` asterisk with `\tnote{a}` so the column aligns on the decimal point (m05).

```latex
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}} l S[table-format=3.0]
    S[table-format=1.3] S[table-format=3.1] S[table-format=1.2] @{}}
  \toprule
  Snapshot & {$N_{\mathrm{procs}}$} & {Total (\si{GiB})} & {$m_B$ (\si{MiB})} & {Error (\%)} \\
```

#### C15: Table 13 `tab:32h_timeline` runs past the tier even in `\scriptsize` (D-OVERLAP, D-BOX)
- **Where:** p49. `08:85–132`, tabular at 08:90 `{@{}lrrrrrl@{}}`, with `\scriptsize` at 08:89. `main.log:2304`, 106.6 pt. Natural width about 8.7 in at `\small`; ends at 8.02 in.
- **Fix (preferred):**
  - Restore `\small` (M21).
  - Set the hours in roman, not `\texttt`.
  - Keep all six numeric columns.
  - Turn the event column into a letter key, with the events listed after the table.
  - Use `longtable` (already loaded), which also ends M25 for App. C.
  - Estimated width about 3.9 in.

```latex
\small
\begin{longtable}{@{}l *{3}{S[table-format=2.0]} S[table-format=2.2] S[table-format=3.2] c@{}}
  \caption{<Takeaway first.> Hourly dispatches and turnaround over the 32-hour campaign.}
  \label{tab:32h_timeline}\\
  \toprule
  Hour (EST) & {Seats} & {Batches} & {Done} & {Median} & {Max} & Event \\
             &         &           &        & {(\si{\minute})} & {(\si{\minute})} & \\
  \midrule
  \endhead
  12-07 11:00 & 11 & 4  & 6  & 41.90 & 49.83 & a \\
  12-07 12:00 & 15 & 5  & 13 & 23.08 & 38.49 & b \\
  % ... remaining rows as in 08:96-130 ...
  \bottomrule
\end{longtable}
\noindent{\footnotesize a: campaign start (11:36:18), phase 1 begins.
  b: first-round councils across four robot repositories. \ldots}
```

- **Alternative:** keep the events inline in a `P{1.6in}` column and drop "Seats" and "Batches" (about 4.5 in).

#### C16: Table 14 `tab:tail_outliers` runs past the tier (D-OVERLAP, D-BOX)
- **Where:** p50. `08:134–152`, tabular at 08:139 `{@{}llrlrrrl@{}}`. `main.log:2309`, 101.8 pt. Natural width 6.01 in; ends at 7.95 in.
- **Fix:**
  - Drop "Hours", which repeats "Duration".
  - Move "Bytes" to the text.
  - Left-align "Seat" (m16).
  - Use short roman timestamps and set slice keys with `\tkpath`.
  - Estimated width about 4.5 in.

```latex
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}} l l l l S[table-format=3.1] l @{}}
  \toprule
  Slice & Round & Seat & Phase & {Duration (\si{\minute})} & Launched (EST) \\
```

#### C17: Table 15 `tab:xfail_inventory` runs past the tier and sits alone on p51 (D-OVERLAP, D-BOX)
- **Where:** p51. `08:161–183`, tabular at 08:166 `{@{}lrlp{8.3cm}@{}}`. `main.log:2316`, 109.3 pt. Natural width 6.11 in.
- **Symptom:** `p{8.3cm}` alone is 3.27 in. Justified narrow text hyphenates brand names ("Re-alSense", m11). "(Dec.)" is never defined.
- **Fix:** stacked rows, with each repository's holds on a full-width line under its count row.

```latex
\begin{table}[tbp]
  \centering\small
  \caption{Strict \texttt{xfail} markers record 29 open physical or
    owner-decision items, all in three of the six repositories.}
  \label{tab:xfail_inventory}
  \begin{threeparttable}
  \begin{tabularx}{\linewidth}{@{}L S[table-format=2.0] S[table-format=2.0] l@{}}
    \toprule
    Repository & {Items} & {Dec.\tnote{a}} & Papers \\
    \midrule
    \texttt{tk1} (humanoid) & 5\tnote{b} & 4 & \citep{tk2026p05,tk2026p06,tk2026p07,tk2026p08} \\
    \multicolumn{4}{@{}>{\raggedright\arraybackslash}p{\linewidth}@{}}{\quad
      RS02/RS06 vendor STEP vs.\ drawing thread depth; L08/L09 M3 countersink breakout; \ldots} \\[2pt]
    \texttt{glove1} (glove) & 10 & 8 & \citep{tk2026p11,tk2026p12} \\
    % ... dog1, hand1, robotics-builds, site ...
    \bottomrule
  \end{tabularx}
  \begin{tablenotes}\footnotesize
    \item[a] <Define "Dec."; it is not explained anywhere in the paper.>
    \item[b] <The existing note from 08:180.>
  \end{tablenotes}
  \end{threeparttable}
\end{table}
```

- 29 = 5 + 10 + 14 from 08:171–173.
- Write `RealSense` as `\mbox{RealSense}`, or add `\hyphenation{Real-Sense}`.
- With `[tbp]` and this width the table fits below the App. D text on p50, which also fixes M18.
- Remove the honesty sentence from the caption (M10).

#### C18: G4 lexicon gate fails on "Lane A" / "Lane B" (D-GATE)
- **Where:** 65 source lines:

  | File | Lines |
  |---|---|
  | `00` | 5 |
  | `01` | 3 |
  | `02` | 1 |
  | `03` | 14 |
  | `04` | 3 |
  | `05` | 11 |
  | `06` | 12 |
  | `07` | 9 |
  | `08` | 7 |

  The terms are also baked into the artwork of Fig. 1 (p4) and Fig. 5 (p33). The first occurrence is in the abstract, at 00:24.
- **Symptom:** rubric line 358 lists "Lane A" and "Lane B" as G4 leakage terms, and G4 (line 114) has no subject-matter exception.
- **Fix:**
  - In prose, use "the compute lane" and "the inference lane", or the adjectival "compute-lane workers" and "inference-lane agents". Edit by hand from `grep -n 'Lane~\?[AB]' sections/*.tex`; a blanket `sed` breaks the grammar.
  - Maths symbols such as $m_A$, $m_B$, $W_{\mathrm{compute}}$ and $W_{\mathrm{LLM}}$, and labels such as `eq:lane_a_cap`, do not match the term and can stay.
  - Re-render Figs. 1 and 5 with the new labels, using the generators recorded in `figures/figure_manifest.json`.
- **Alternative:** the coordinator records a lexicon change under rubric §11 item 4 (line 374). For example, it could exempt papers whose subject is the lane architecture, mirroring the "unless the paper's subject is that process" carve-out in the §10 process-leakage row (line 344). Such a change applies only from the next pass, so G4 fails on this pass either way. The rename also helps A5: the words "compute" and "inference" say what each lane does.


### 5.2 Major (28)

#### M01: Eq. (4) `eq:resident_mem` runs into the margin (D-BOX)
- **Where:** p12. `03:72–75`. `main.log:1691`, overfull 23.6 pt.
- **Symptom:** the one-line display is 0.33 in wider than the measure, so the last term and the equation number sit in the right margin. Rubric line 171: long equations break with `split` or `multline`, never into the margin.
- **Fix:** break after the sum. `amsmath` is loaded (through `mathtools`, see `main.log:1386`). `\bigl…\bigr` replaces `\!\left…\right`, which adds nothing here.

```latex
\begin{equation}\label{eq:resident_mem}
\begin{split}
  M_{\mathrm{resident}}\bigl(W_{\mathrm{compute}}, W_{\mathrm{LLM}}\bigr)
    &= M_{\mathrm{OS+cache}}
       + \sum_{i=1}^{W_{\mathrm{compute}}} m_A\bigl(i, t_{\mathrm{BLAS}}\bigr)\\
    &\quad + W_{\mathrm{LLM}}\, m_B\bigl(W_{\mathrm{LLM}}\bigr).
\end{split}
\end{equation}
```

#### M02: Eq. (8) `eq:hill_climb_gate` runs into the margin (D-BOX)
- **Where:** p34. `06:108–115`. `main.log:2129`, overfull 30.0 pt. The equation number reaches about 6.97 in from the left paper edge.
- **Symptom:** three conjuncts on one line, each wrapped in `\Bigl(…\Bigr)`.
- **Fix:** split after the first conjunct. The outer `\Bigl(…\Bigr)` groups can go, because `\wedge` binds more loosely than `<_{\mathrm{lex}}`, `\le` and `<`.

```latex
\begin{equation}\label{eq:hill_climb_gate}
\begin{split}
  \mathrm{Accept}\bigl(\Delta^{(k)}\bigr)
    &\iff E\bigl(\mathcal{P}^{(k+1)}\bigr) <_{\mathrm{lex}} E\bigl(\mathcal{P}^{(k)}\bigr)\\
    &\qquad {}\wedge \bigl\lvert D_{\mathrm{log}}^{(k+1)}\bigr\rvert
       \le \bigl\lvert D_{\mathrm{log}}^{(k)}\bigr\rvert
       \wedge k < K_{\max}.
\end{split}
\end{equation}
```

#### M03: post-snapshot bullet runs into the margin (D-BOX)
- **Where:** p27. `05:191`, inside the 05:185–193 subsection. `main.log:1972`, overfull 29.0 pt, plus three underfull lines from the same item (§3.2, row `05`).
- **Symptom:** one bullet carries five citation keys, three repository paths and three commit hashes. Tied runs such as `\texttt{hand1/cad-guide}~R14` cannot break.
- **Preferred fix (also answers A4):** reduce 05:185–193 to one sentence at the end of the preceding subsection. This also removes the 05:185 head and its three D-LOG warnings (M07). The `Section~\ref{sec:post_snapshot}` clause at 01:47 goes with the M13 rewrite of that sentence.

```latex
In the 37 minutes after the snapshot (18:58--19:35 EST), council dispatches
rose from 625 to 643 with no dispatch errors;
Tables~\ref{tab:slice_latency_profile}--\ref{tab:seat_straggler_barrier}
stay locked at the snapshot.
```

- **Otherwise:** one fact per bullet, with breakable paths and no ties.

```latex
\item Unique logged seat reviews rose from 590 to 601 (11 new blind seats).
\item \tkpath{hand1/cad-guide} round~14 (\texttt{764b939}) was accepted
  unanimously, 9/9/9, with no critical or major findings~\citep{tk2026p09}.
\item The \tkpath{hand1/firmware-app} round~32 architectural reset
  (\texttt{336cc74}) removed 1,753 net lines across app and
  tests~\citep{tk2026p02,tk2026p10}.
\item \tkpath{glove1/firmware-app} round~33 (\texttt{be72db4}) scored 10/10/8:
  the 11th consecutive blind round in which Opus alone blocked two Gemini votes
  of~10~\citep{tk2026p01,tk2026p12}.
```

#### M04: 94 underfull lines (D-BOX cluster)
- **Where:** every section; per-file counts in §3.2. Visible examples:
  - p22, `05:62–65`: "Between ⎵⎵ 2026-12-07 11:36:18 EST ⎵⎵ and …";
  - p30, `06:39–41`: BibTeX keys set as prose;
  - p36, `07:22–25`: mono repository lists.
  
  JSON entries D024–D031 split the cluster per file.
- **Symptom:** justified 4.6 in lines stretched around unbreakable mono runs (badges, timestamps, keys, paths) and narrow justified `p{}` cells. The gaps are visible at 100 %.
- **Fix, in this order:**
  1. Remove the badges and set timestamps in the text face (M13). This removes most of the mono runs.
  2. Set paths, repository names and slice keys with `\tkpath` (sty:468), which can break at `/`, `.` and `_`.
  3. Use the raggedright `P`/`L` column types (§5.0) for every text cell.
  4. Rebuild, then reword the few lines that remain.
  
  Never raise `\hbadness` (rubric §5).

#### M05: style file requested by relative path (D-LOG)
- **Where:** `main.tex:6`. `main.log:22`.
- **Symptom:** "You have requested package `../../_design_system/tk_series', but the package provides `tk_series'".
- **Fix:** the build line at `main.tex:3` already puts `../../_design_system` on `TEXINPUTS`.

```latex
\usepackage{tk_series}
```

#### M06: maths in a heading breaks the PDF bookmark (D-LOG)
- **Where:** p19. `04:82`. `main.log:1842`, `1846`.
- **Symptom:** hyperref "Token not allowed in a PDF string" twice, so the bookmark loses the formula. The maths is also regular weight inside the bold head (m08), and the head is in Title Case (M12).
- **Fix:** the head needs no maths.

```latex
\subsection{Provider transport reliability over 1,453 runs}\label{sec:provider_reliability}
```

If the symbol must stay, use `\texorpdfstring{$N = 1{,}453$}{N = 1,453}` (rubric line 173).

#### M07: mono and maths in a heading break the PDF bookmark (D-LOG)
- **Where:** p27. `05:185`. `main.log:1954`, `1958`, `1962`.
- **Symptom:** three hyperref "Token not allowed" warnings from `\texttt{18:58 EST} $\to$ \texttt{19:35 EST}`. The times are also mono in a serif head.
- **Fix** (unless M03's preferred fix deletes the head):

```latex
\subsection{Post-snapshot operational delta (18:58--19:35 EST)}\label{sec:post_snapshot}
```

#### M08: unicode-math warnings from the shared style (D-LOG, base level)
- **Where:** `main.log:1386`, `1393`. They come from `\RequirePackage{unicode-math}` at sty:316, which loads after `mathtools`.
- **Symptom:** two package warnings that every paper in the series inherits. G1 counts them.
- **Fix (base level):** add this to `_design_system/tk_series.sty` after line 316. It is unicode-math's own switch for these two messages and changes no output.

```latex
\unimathsetup{warnings-off={mathtools-colon,mathtools-overbracket}}
```

Paper-level stopgap until the sty changes: the same line in the `main.tex` preamble.

#### M09: abstract runs about 490 words, has no limitation, and spills to p2 (A2, A4)
- **Where:** p1–2. `00:22–31`.
- **Symptom:**
  - eight sentences and about 490 words (crude count); six sentences run over 45 words;
  - the rubric order (lines 217–221: question, approach, main result with its evidence class, main limitation) is not followed, and no limitation is stated;
  - the last sentence (`00:30`) is the honesty statement that the box directly below repeats (M10);
  - the abstract and keywords end on p2.
- **Fix:** about 200–250 words, ending on p1. Here is a skeleton built only from numbers already in the paper. It runs 216 words in ten sentences, the longest 32 words, and already uses the lane names from C18 and the evidence-class words from M13. The author owns the wording.

```latex
\begin{abstract}
Can one developer workstation run dozens of LLM agents next to heavy local
verification without either starving the other? We split live work into two
lanes with separate admission caps: a compute lane for CAD kernels, simulators,
sanitizers and test suites, and an inference lane for network-bound LLM agents.
On a 15-core, \tkqty{24.0}{GiB} Apple Silicon host, workstation telemetry shows
one unpinned compute-lane Python worker using \SIrange{598.6}{2426.5}{MiB} and
\numrange{1.0}{2.87}~cores, against \SIrange{61.1}{130.6}{MiB} and under
0.1~core for one inference-lane agent. In a five-point concurrency sweep,
90~inference-lane agents ran at a 1-minute load of 5.74 with no HTTP errors.
At 130~agents every routed model returned HTTP~429 while 34\,\% of RAM was
free, which is consistent with one shared per-user request quota. Cancelling
32 low-priority threads then cut the load by 48.9\,\%. Little's law turns that
quota into an analytical equilibrium agent count. In an observational comparison
of 584 completed council reports, overnight inference-only operation gave a
median turnaround of \tkqty{26.66}{\minute} ($n = 47$), against
\tkqty{35.51}{\minute} ($n = 131$) under afternoon compute-lane contention. We
apply the same split to automated monograph writing, with three model families
in separate roles. The evidence comes from one host and one quota regime, and
the comparisons are observational, so the lane caps are operating heuristics,
not fitted optima.
\end{abstract}
```

#### M10: the hardware-honesty statement is repeated six times outside the box (A4)
- **Where:**
  - the box: `main.tex:38–40` (p2);
  - the restatements: `00:30` (p2, directly above the box), `01:44–46` (p5), `07:31–34` (p36), `07:59` (p38), `08:154–156` (p50), and the second sentence of the `08:163` caption (p51).
- **Symptom:** rubric line 246 asks for the box plus the limitations section. Six restatements read as defensive, and on p2 the abstract's last sentence repeats the box directly below it.
- **Fix:**
  - **Keep** the box and `07:31–34`. Make 07:31–34 say what the boundary means for this paper's results. For example: the compute lane measured CAD, simulation and test workloads only; hardware-in-the-loop jobs (firmware flashing, bench rigs) would add device-bound work that the lane model does not cover.
  - **Delete** `00:30` and `07:59`.
  - **Replace `01:45–46`** with a pointer, e.g. "Every workload in this paper is pre-fabrication, as the statement above this section says." The run-in becomes "Provenance scope" (§6).
  - **Replace `08:156`** with "Section~\ref{sec:limitations} states the pre-fabrication boundary; this appendix lists the owner-decision holds that encode it." Retitle 08:154 (§6).
  - **Cut** the second sentence of the `08:163` caption.
  - **Rewrite `06:103`.** "explicit pre-fabrication disclosures in all four required placements" has no basis in the design system, which requires the box and the limitations restatement.

#### M11: 15 run-in heads print a doubled full stop
- **Where:**

  | Page | Lines |
  |---|---|
  | p5 | `01:44` |
  | p10 | `03:17` |
  | p12 | `03:78` |
  | p13 | `03:107` |
  | p18 | `04:43` |
  | p23 | `05:66` |
  | p25 | `05:136` |
  | p35 | `07:12`, `07:17`, `07:21` |
  | p36 | `07:26`, `07:31` |
  | p38 | `07:56`, `07:61` |
  | p39 | `07:65` |
- **Symptom:** every title ends in "." and the run-in format adds another (sty:737–738, `\titleformat{\paragraph}[runin]{…}{\theparagraph}{0.5em}{}[.]`), so the page shows "Reproducibility..". The titles are also in Title Case (M12).
- **Fix:** delete the final "." inside each `\paragraph{…}`, e.g. `\paragraph{Reproducibility}`. The new sentence-case titles are in §6.

#### M12: Title Case in 33 headings and the proposition title (rubric line 173)
- **Where:** every `\section`/`\subsection` head except `01:6` and `07:47`, plus the optional title of the proposition at `03:121` (p13). The full list, with pages, is in §6.
- **Symptom:** rubric line 173 asks for sentence case. The long Title Case heads also wrap to leave one word on the last line (m09), and the proposition title hyphenates "Over-Provi-sioning".
- **Fix:** §6 gives a drop-in head for each line. Proposition:

```latex
\begin{proposition}[Queue-depth dominance]\label{prop:queue_dominance}
```

#### M13: provenance badges and mono timestamps (rubric lines 242, 343, 345)
- **Where:**
  - 46 badges on 21 pages: p6 (5), p9, p10, p11, p12, p14 (2), p15 (7), p16 (2), p19 (4), p20, p21 (3), p23, p24, p25 (2), p27, p28, p35 (3), p47 (6), p49, p50, p51. They are defined at `01:47` and listed in Table 11.
  - Source counts by badge: `[MEASURED]` 13, `[DERIVED_FROM_ARTIFACTS]` 14, `[ANALYTICAL_MODEL]` 5, `[PUBLIC_DOCS]` 7, `[UNOBSERVABLE]` 7.
  - Mono timestamps at `01:47`, `04:85`, `05:62–65` (p22), `05:181`, `05:187–192`, `07:66` and `08:87`.
- **Symptom:**
  - Bracketed upper-case mono tags read as UI badges (rubric line 345, fake-telemetry badges) and mono eyebrows (line 343).
  - Rubric line 242 asks for the evidence class to be named in words.
  - They cause most of the underfull lines (M04) and two overfull boxes (m02, C01's caption).
- **Fix:** name the evidence class in words, once per claim or paragraph.

  | Badge | Write instead |
  |---|---|
  | `[MEASURED]` | "workstation telemetry" |
  | `[DERIVED_FROM_ARTIFACTS]` | "recomputed from the campaign logs" |
  | `[ANALYTICAL_MODEL]` | "analytical (Eq.~\ref{…})" |
  | `[PUBLIC_DOCS]` | "from public provider documentation~\citep{…}" |
  | `[UNOBSERVABLE]` | "not observable from the client" |

  Set times and dates in the text face, e.g. "11:36~EST on 7~December 2026". Rewrite 01:47 as one sentence that defines the five evidence classes in words, and turn the five tag rows of Table 11 into evidence-class rows (C13).

#### M14: Markdown bold printed as text
- **Where:** p14. `03:168`.
- **Symptom:** the page shows "**50× effective TPS multiplier**" with literal asterisks. The number is analytical, but the sentence does not say so (A8 objection 3).
- **Fix:**

```latex
... produces an analytical $50\times$ effective TPS multiplier
($500 \to 25{,}000$~TPS) at identical \si{RPM} ...
```

#### M15: a literal `??` is printed on purpose
- **Where:** p34. `06:102`.
- **Symptom:** the $v_4$ item prints "zero ?? unresolved references", with `??` set in mono. On the page it looks like a broken `\ref`, and any pre-press search for "??" will flag it.
- **Fix:** say it in words.

```latex
... ($v_4$): zero unresolved cross-references, exact cross-table reconciliation ...
```

#### M16: `\clearpage` before the references leaves p39 three-quarters empty
- **Where:** p39. `main.tex:50`.
- **Symptom:** p39 holds only the 12-line Reproducibility paragraph (`07:65–66`), so about 75 % of the page is empty. Rubric line 180 rules out manual page breaks, and `\clearpage` is one.
- **Fix:** delete `main.tex:50`. If a float has to be flushed before the references, use `\FloatBarrier` (placeins, sty:444), which does not break the page.

#### M17: `\clearpage` before the appendices strands one reference on p46
- **Where:** p46. `main.tex:54`. A second `\appendix` at `08:6` repeats `main.tex:55`.
- **Symptom:** p46 holds only the last three lines of reference [66], so about 97 % of the page is empty.
- **Fix:** delete `main.tex:54`, or replace it with `\FloatBarrier`. If the series wants the appendices to start on a new page, keep the break and win back the three lines through the bibliography clean-up (m14), which removes far more than three lines from p40–46. Delete `08:6`.

#### M18: a 3.4 in hole on p50, then a float-only last page
- **Where:** p50–51. `08:154–183`.
- **Symptom:** the App. D text ends about 3.4 in above the foot of p50. Table 15 is `[t]` and too wide (C17), so it cannot use that space and is flushed alone onto p51 at `\end{document}`.
- **Fix:** C17's stacked-row table with `[tbp]`. At that width it fits in the space on p50. Rebuild and check.

#### M19: four figures print two or three pages after their first citation (rubric line 181)
- **Where:**

  | Figure | Environment | First cited | Cited on | Printed on |
  |---|---|---|---|---|
  | Fig. 2 | `03:172` | `03:170` | p14 | p16, inside §4 |
  | Fig. 3 | `05:53` | `05:13` | p21 | p23 |
  | Fig. 4 | `05:178` | `05:109` | p25 | p28 |
  | Fig. 5 | `06:84` | `06:50` | p31 | p33 |

- **Symptom:** rubric line 181 puts each float on the page of its first reference or the next. All 20 floats are `[t]` only (m18), and the oversized tables (C02, C06, C08, C11) take the top areas first, so the figures queue behind them.
- **Fix:** with every float on `[tbp]`:
  - Fig. 3: move `05:53–58` to just after `05:13`. That line ends in a colon and introduces Table 5 (`05:15`).
  - Fig. 4: move `05:178–183` to the blank line at `05:110`, straight after the citing paragraph.
  - Fig. 5: move `06:84–89` to `06:48`, before the citing paragraph at `06:49–50`.
  - Fig. 2 already follows its citing paragraph. Table 2 (C02) pushes it off. Shrink Table 2, and add `\FloatBarrier` before `04:6` so the figure cannot drift into §4.
  - Rebuild and check each figure against the table above.

#### M20: stacked heads and a throat-clearing opener in §7
- **Where:** p35. `07:6` is followed directly by `07:8`; `07:10`.
- **Symptom:** rubric line 188 rules out stacked heads. The only sentence under the subsection head (`07:10`) says the findings have scope boundaries without naming any (rubric line 232).
- **Fix:** put a two-sentence lead between the heads, and delete `07:10`.

```latex
\section{Limitations, playbook, and conclusion}\label{sec:limitations_conclusion}

The results above rest on one host, one quota regime and observational
comparisons. This section states those limits, turns the measurements into an
operating playbook, and concludes.

\subsection{Limitations and threats to validity}\label{sec:limitations}
```

Alternatively, delete the `07:8` head and move `\label{sec:limitations}` onto the section.

#### M21: Table 13 is set in `\scriptsize`
- **Where:** p49. `08:89`.
- **Symptom:** `\scriptsize` is 7.5/9.5 pt (sty:193). Rubric line 162 sets tables in `\small`, and the paper itself rules out "sub-8 pt tables" at `06:116`.
- **Fix:** `\small` in C15's longtable. Make the table fit by restructuring it, not by shrinking the type.

#### M22: figure captions do not lead with the takeaway, and use bold run-ins
- **Where:** Fig. 1 `01:30` (p4), Fig. 2 `03:175` (p16), Fig. 3 `05:56` (p23), Fig. 4 `05:181` (p28), Fig. 5 `06:87` (p33).
- **Symptom:**
  - Each caption runs 105–132 words and opens with a label-like noun phrase, not the takeaway (rubric line 208).
  - Bold run-ins: `\textbf{a,}`, `\textbf{b,}` and `\textbf{c,}` in Figs. 2–4; `\textbf{Left (Lane~A, …):}` in Fig. 1; `\textbf{Wave~1 (Lane~B, …):}` in Fig. 5. Panel letters belong in the artwork (the `tk panel` style, sty:808).
  - Fig. 2's caption ends on the one-word line "ary." (p16). Fig. 5's has a loose line, "Wave 1 (Lane B, 40 → 48 pure-LLM" (p33).
  - Figs. 2 and 3 carry badges (M13). Figs. 1 and 5 use the Lane terms (C18).
- **Fix:** make the first sentence the takeaway, follow it with one short clause per panel marked "(a)", "(b)", and end with the evidence class in words. For example, Fig. 3:

```latex
\caption{Compute-lane work, not agent count, saturates the host.
  (a)~Per-process footprint: compute-lane Python workers use
  \SIrange{598.6}{2426.5}{MiB} and \numrange{1.0}{2.87}~cores, while
  inference-lane agents use \SIrange{61.1}{130.6}{MiB} and under 0.1~core.
  (b)~One-minute load: with heavy compute-lane workers running, 18~agents
  already push it to 35.27 (snapshot~$S_2$), while 90~inference-lane agents
  run at 5.74 ($P_3$); the only HTTP~429 event is at 130~agents ($P_4$).
  (c)~Per-agent resident memory falls from \tkqty{130.6}{MiB} ($P_2$) to
  \tkqty{61.1}{MiB} ($P_5$) under macOS page compression.
  Workstation telemetry, IEC binary units.}
```

Fig. 2 could open: "Beyond $L^{\star}$, more live agents add no throughput and stretch completion time by a factor of $N/L^{\star}$." The same rule applies to table captions; C06 and C17 show examples.

#### M23: Fig. 5 is a matplotlib diagram, not TikZ (rubric line 213)
- **Where:** p33. `06:84–88`, `figures/fig_paperorchestra_pipeline.pdf`, from `figures/fig5_pipeline.py` (manifest line 456).
- **Symptom:** as it prints on p33:
  - the Lane B band (top) holds cards of unequal width: Wave 1 about 265 px, Wave 2 about 200 px, Wave 4 about 425 px;
  - the Lane A band (bottom) holds only Wave 3 and stops about two-thirds of the way across;
  - the "publication lock" node sits outside both bands at the right, reached from Wave 4 by a "defects closed" arrow;
  - the artwork uses "Lane A" and "Lane B" (C18).

  The figure stays inside the tier and nothing is clipped. This is a style violation, not lost content.
- **Fix:** redraw it in TikZ with the house styles (sty:802–808), using only the libraries the sty loads (arrows.meta, calc, positioning). The width is about 6.2 in.

```latex
\begin{figure}[tbp]
  \centering
  \tkwide{%
  \begin{tikzpicture}[
      card/.style={tk hairline, rounded corners=1pt, align=left,
        font=\tkfiglabel, text width=1.3in, minimum height=0.8in, inner sep=4pt},
      flow/.style={tk leader, -Latex}]
    \node[card] (w1) {Wave 1\\evidence, outlines and audit};
    \node[card, right=5mm of w1] (w2) {Wave 2\\parallel drafting};
    \node[card, right=5mm of w2] (w4) {Wave 4\\blind page review};
    \node[card, right=5mm of w4] (lock) {Publication lock\\all defects closed};
    \node[card, below=12mm of w4] (w3) {Wave 3\\rendering and compilation};
    \draw[flow] (w1) -- (w2);
    \draw[flow] (w2.south) |- node[tk label, pos=0.75, below] {locked sources} (w3.west);
    \draw[flow] ([xshift=-3mm]w3.north) -- node[tk label, left] {page images, log}
      ([xshift=-3mm]w4.south);
    \draw[flow] ([xshift=3mm]w4.south) -- node[tk label, right] {candidate patches}
      ([xshift=3mm]w3.north);
    \draw[flow] (w4) -- (lock);
    \draw[tk construction] ([yshift=-6mm]w1.south west) -- ([yshift=-6mm]lock.south east)
      node[tk label, pos=0.02, above right] {inference lane}
      node[tk label, pos=0.02, below right] {compute lane};
  \end{tikzpicture}}
  \caption{<Takeaway first.>}\label{fig:paperorchestra_pipeline}
\end{figure}
```

Then mark Fig. 5 in `figures/figure_manifest.json` as TikZ source, so the regeneration record stays true.

#### M24: drafting errata printed as findings in App. B
- **Where:**
  - p47: `08:45` ("A major finding of Carbon's Volume~I forensic audit (Discrepancy D-05) …"); `08:46` ("draft reconstructions … inadvertently …"); `08:48` ("four companion forensic corrections enforced from Carbon's audit");
  - p48: the items at `08:50–53`, where item 4 (`08:53`) prints the raw key `panickssery2024self`; and the Table 12 head at `08:63` ("Unharmonized Draft").
- **Symptom:** the appendix tells how another seat's audit corrected earlier drafts of this paper. Rubric line 344 bans process leakage. Its carve-out covers papers whose subject is the process (here, the authoring method of §6), not errata in this paper's own drafts. The reader learns that a draft was wrong, not what was measured.
- **Fix:** state the convention and the check, and nothing else. Replace `08:45–46` with:

```latex
macOS \texttt{ps -eo rss} reports resident memory in kibibytes. All memory
figures in this paper use $\mathrm{GiB} = \mathrm{KiB}/1{,}048{,}576$ and
$\mathrm{MiB}$ per agent $= \mathrm{KiB}/(1{,}024\,n)$ for $n$ agent processes;
Table~\ref{tab:unit_reconciliation} shows that every snapshot reconciles to
within 0.16\,\%.
```

Keep item 1 (`08:50`) as a plain paragraph. Fold item 2 (`08:51`) into one sentence: "Only logged telemetry is reported." Delete items 3–4 and the `08:48` lead-in. Drop the "Unharmonized Draft" column (C14). The 0.16 % bound is the largest value in Table 12's error column (S1, `08:71`).

#### M25: two appendix tables print above their own section heads
- **Where:** p47, Table 11 (`08:12`) above the App. A head (`08:8`); p49, Table 13 (`08:85`) above the App. C head (`08:81`).
- **Symptom:** the table at the top of the page belongs to a section whose head comes below it, so it reads as part of the previous section.
- **Fix:** add `\suppressfloats[t]` right after the `08:8` head, so Table 11 cannot take the top of the page its section starts on. Re-check after M17, which moves the App. A head. App. C is fixed by C15's longtable, which sets in the text flow under its head.

#### M26: 93 `\textbf` calls for labels, run-ins and cells (rubric line 173)
- **Where:** 93 calls on 80 source lines:

  | File | Calls (lines) |
  |---|---|
  | `00` | 1 (1) |
  | `01` | 8 (6) |
  | `02` | 0 (0) |
  | `03` | 13 (12) |
  | `04` | 16 (14) |
  | `05` | 19 (14) |
  | `06` | 24 (21) |
  | `07` | 5 (5) |
  | `08` | 7 (7) |

  Typical uses:
  - list labels at `01:37–41`, `04:89` onward, `06:52–55`, `06:99–103` and `07:40–44`;
  - caption run-ins (M22);
  - the Table 2 panel titles at `03:142` and `03:151`;
  - the legacy row in Table 4;
  - the keywords label (m10).
- **Symptom:** rubric line 173 allows italic emphasis only. Bold labels on every list item and in every caption make the pages read like slides. The bold Table 2 panel titles also drop to regular weight around their maths (m08).
- **Fix:**
  - list labels → `\emph{…}`;
  - caption run-ins → plain "(a)", "(b)" (M22);
  - table cells → plain text; panel titles → `\emph{…}`;
  - keywords → m10.

  Target: zero, checked with `grep -c '\\textbf' sections/*.tex`.

#### M27: the conclusion restates the abstract (provisional; A4)
- **Where:** p37–38. `07:49–51`, the first three source lines of the conclusion paragraph.
- **Symptom:** they repeat the abstract's numbers: 18.6×–39.7×, >28.7×, 598.6–2426.5 MiB, the ~130-agent cliff, 625 dispatches and 26.66 min. Rubric line 224 says the conclusion should not restate the abstract.
- **Fix:** keep `07:52` (the follow-up studies). Replace `07:49–51` with what an operator should take away:

```latex
For an operator, the binding resource depends on the workload: compute-lane
work exhausts cores and memory long before agent count matters, while
inference-lane agents are limited by the shared request quota rather than by
the host. Sizing the two lanes separately (Section~\ref{sec:capacity_model}),
pinning numerical libraries to one thread (Section~\ref{sec:invariants}) and
shedding low-priority work at the first HTTP~429
(Section~\ref{sec:empirical_eval}) is what kept one desktop productive through
the campaign; Section~\ref{sec:paperorchestra} shows that the same split
carries over to automated authoring.
```

#### M28: 64 running-text sentences run over 45 words (provisional; A5)
- **Where:**

  | File | `00` | `01` | `02` | `03` | `04` | `05` | `06` | `07` | `08` |
  |---|---|---|---|---|---|---|---|---|---|
  | Over 45 words | 6 | 5 | 7 | 9 | 9 | 11 | 5 | 10 | 2 |

  The 22 over 60 words, as file:line and word count: `00:26` 63, `00:27` 66, `00:28` 102, `00:29` 69, `01:47` 87, `03:55` 63, `03:122` 64, `03:169` 74, `04:26` 73, `04:41` 71, `04:55` 97, `04:56` 65, `05:8` 84, `05:62` 79, `05:133` 65, `05:139` 112, `06:82` 70, `06:116` 74, `07:18` 99, `07:51` 91, `07:66` 67, `08:83` 66.
- **Symptom:** rubric line 233 asks for an average under 25 words and no sentence over 45 outside lists. The counts are crude: a script split the text at full stops after stripping commands. List items (`05:191`, `06:35`, `06:36`, `06:39–40`, `07:40–44`) and captions are excluded.
- **Fix:** split at semicolons and at "while" or "whereas" clauses. Turn inline series into real lists, which are exempt (`04:55` Green/Yellow/Red; `07:18` (i)–(iv)). For example, `05:139` (112 words) becomes four sentences:

```latex
In Phase~4 the seat mix shifted toward slow CAD and control rounds. Of 135
launched seats, 42 were \texttt{tk1} (31.1\,\%), 27 \texttt{hand1} (20.0\,\%),
24 \texttt{glove1} (17.8\,\%), 24 \texttt{dog1} (17.8\,\%) and 18
\texttt{robotics-builds} (13.3\,\%). Five of the six Phase-4 tail outliers of
two hours or more ran on compute-heavy CAD and control slices
(Table~\ref{tab:tail_outliers}). The sixth, \tkpath{tk1/power-bom-docs}
round~21 (\tkqty{148.2}{\minute}), ran 3,100 chaos-simulation seeds and 20
mutation-testing runs.
```

### 5.3 Minor (24)

#### m01: 0.11 pt overfull line at `HTTP~429` (D-BOX)
- **Where:** p13. Paragraph `03:103–106`, line `03:105`. `main.log:1696`.
- **Symptom:** the line runs 0.11 pt into the margin. Nobody can see it, but G1 counts it.
- **Fix:** write `HTTP~429` in the text face instead of `\texttt{HTTP~429}`, or reword the line.

#### m02: 5 pt overfull line from a badge and mono dates (D-BOX)
- **Where:** p19. Paragraph `04:84–89`, line `04:85`. `main.log:1850`.
- **Symptom:** `\texttt{2026-10-06}`, `\texttt{2026-12-08}` and `\texttt{[DERIVED\_FROM\_ARTIFACTS]}` cannot break, so the line runs 5 pt into the margin.
- **Fix:**

```latex
Table~\ref{tab:provider_reliability} covers 1{,}453 worker runs across
providers, recorded between 6~October and 8~December 2026 and recomputed from
the campaign logs.
```

#### m03: three short pages
- **Where:** p14 (the text stops 1.27 in above the foot), p24 (1.19 in), p34 (about 1.5 in).
- **Symptom:** the next float does not fit, so the page ends early.
- **Fix:** none by hand. These follow from the table fixes and `[tbp]`. Do not use `\enlargethispage` (rubric line 180). Re-check after the rebuild.

#### m04: `$<0.1$` and similar get relation spacing
- **Where:** `00:25`, `00:27`, `01:19`, `01:30`, `03:19`, `03:38`, `03:42`, `03:52`, `03:55`, `05:27`, `05:46`, `05:56`, `06:102`, `07:50`.
- **Symptom:** a `<` or `>` with nothing on its left is still spaced as a relation, so "< 0.1" prints with a gap after the sign.
- **Fix:** `${<}0.1$`; likewise `${>}28.7\times$` and `${>}60\,\%$`.

#### m05: no siunitx `S` columns, and flagged cells break decimal alignment
- **Where:** all 15 tables. Examples: "2.02*" (`05:25`, `08:66`) and "5 (4)*" (`08:171`).
- **Symptom:** rubric line 167 asks for booktabs plus `S` columns. The `r` columns align on the right edge, so mixed decimals and attached markers do not line up on the decimal point.
- **Fix:** `S[table-format=…]` columns (Pattern T2), with markers as `\tnote{a}` (threeparttable).

#### m06: table notes hung with `\vspace{2pt}` and a minipage
- **Where:** `03:160–161`, `04:76–77`, `05:35–36`, `05:98–99`, `08:75–76`, `08:179–180`.
- **Symptom:** manual spacing (rubric line 180), and notes that are not tied to the table's width.
- **Fix:** `threeparttable` with `tablenotes` (Pattern T1). The package is already loaded at `main.tex:9–11`.

#### m07: `\tkqty` is never used, and `\SIrange` has an empty unit
- **Where:** `\SIrange{1.0}{2.87}{}` at `00:25`, `03:36` and `03:50`; direct `\SI` calls throughout.
- **Symptom:** rubric line 165 names `\tkqty` (sty:425–426) as the quantity macro. `\SIrange{…}{…}{}` uses a unit macro for a bare count.
- **Fix:** `\numrange{1.0}{2.87}~cores`. Switching `\SI` to `\tkqty` gives the same output, so it can ride along with the other edits.

#### m08: maths and units drop to regular weight inside bold
- **Where:** p15, the Table 2 panel titles (`03:142`, `03:151`), where "100 RPM", "24.0 GiB" and "= 96" print in regular weight inside a bold title. The same happens in the heads on p19 (`04:82`) and p27 (`05:185`).
- **Fix:** nothing separate. C02 and M26 remove the bold panel titles; M06 and M07 take the maths out of the heads.

#### m09: heads that end on one word, and a head word split by a hyphen
- **Where:** p15 `04:6` ("Reliability"), p17 `04:24` ("Hygiene"), p18 `04:36` ("Invariant"), p21 `05:6` ("Experiment"), p49 `08:81` ("Audit"), p50 `08:154` ("Inventory"); the proposition title on p13 hyphenates "Over-Provi-sioning".
- **Fix:** the shorter sentence-case heads in §6 remove all of them. Re-check after the rebuild. Do not break heads by hand with `\\`.

#### m10: keywords at body size, outside the abstract, with a bold label
- **Where:** p2. `00:33`.
- **Fix:** move the line inside the abstract as `\par\smallskip\noindent\emph{Keywords:} …`. The sty has no `\tkkeywords` macro; §9 proposes one.

#### m11: hyphenation in narrow justified cells
- **Where:** Table 15 prints "Re-alSense" (cell at `08:172`, column `p{8.3cm}` at `08:166`, p51). Table 9 has a justified `p{4.3cm}` column (`06:22`, p29).
- **Fix:** ragged `P{}` columns (§5.0), plus `\mbox{RealSense}` or `\hyphenation{Real-Sense}`.

#### m12: uneven row heights in Table 13
- **Where:** p49. Rows `08:96–130`.
- **Symptom:** some event cells wrap to two or three lines while their neighbours take one, so the row rhythm jumps.
- **Fix:** C15's letter key for the event column.

#### m13: a tall inline tuple, and a break inside inline maths
- **Where:** `06:106` (p34); `08:46` (p47).
- **Symptom:** the `\bigl(…\bigr)` triple with stacked scripts opens up the line spacing at `06:106`. At `08:46` the line breaks inside an inline formula.
- **Fix:** display the tuple. `08:46` goes away with the M24 rewrite.

```latex
Let
\[
  E(\mathcal{P}^{(k)}) = \bigl(e_{\mathrm{crit}}^{(k)},\, e_{\mathrm{maj}}^{(k)},\, e_{\mathrm{min}}^{(k)}\bigr)
\]
denote the lexicographic defect count ...
```

#### m14: bibliography format (base level)
- **Where:** p40–46; `_design_system/master_references.bib`.
- **Symptom:**
  - 16 entries print a self-citation note;
  - [2], [6], [24], [44], [47], [48] and [66] print both the DOI and a doi.org URL;
  - arXiv appears in three styles: [23]; [30], [49], [52]; and [22], [25], [34], [37];
  - ACL is named two ways ([32] vs [44]);
  - a lower-case word follows "?" in [46], [55] and [59];
  - the URL in [7] breaks after "https:";
  - [28] has no URL;
  - [36] has a DOI but an arXiv URL;
  - [64] carries an unrelated note.
- **Fix:**
  - remove the notes;
  - drop `url` where a `doi` exists;
  - use one arXiv form (`eprint` with `archivePrefix`);
  - brace the capital after "?" in titles;
  - add `\RequirePackage{xurl}` to the sty so URLs can break anywhere.

  This also shortens p40–46 (M17).

#### m15: shorthand and mixed number formats in the appendix tables
- **Where:** Table 13: "60m" (`08:97`), "@" and "\&" (`08:111`), "15m load" (`08:129`), all on p49. Table 12: "1,024" (`08:58`) vs "1024" (`08:64`).
- **Fix:** words and units ("60 min", "at", "and", "15-minute load"), and `1{,}024` throughout.

#### m16: redundant and misaligned columns in Tables 12 and 14
- **Where:** Table 14 (`08:139`); Table 12 (`08:61–64`).
- **Symptom:** Table 14's "Seat" column is text set flush right, and its "Hours" column repeats "Duration". Table 12's "Recomputed Total" repeats what the error column already reports.
- **Fix:** C14 and C16.

#### m17: Fig. 2 has a legend as well as direct labels
- **Where:** p16. Fig. 2, from `figures/fig2_rpm.py`.
- **Symptom:** rubric line 199 asks for direct labels when there are four series or fewer. The lines are labelled directly, as the manifest note says, but a small legend key is drawn as well.
- **Fix:** drop the legend call in `figures/fig2_rpm.py` and re-render with the manifest's `reproduce` command.

#### m18: every float is `[t]` only
- **Where:** all 20 floats, `01:27` to `08:161`.
- **Symptom:** top-only placement rules out the bottom area and float pages. This drives M18, M19 and the short pages in m03.
- **Fix:** `[tbp]` everywhere (rubric line 181).

#### m19: the `figure*`/`table*` remap is the root cause
- **Where:** `main.tex:13–15`.
- **Symptom:** see §5.0. The comment also says "seamlessly", which is on the banned list (rubric line 356). It is filed as minor because its visible effects are already counted as C01–C17.
- **Fix:** delete the three lines and rename every `figure*`/`table*`.

#### m20: a run-in head stacked under the ethics head
- **Where:** p38. `07:54` (`\section*`) is followed directly by the run-in at `07:56`.
- **Fix:** drop the `07:56` run-in title. The first paragraph needs no label.

#### m21: §6 claims a level of control this build does not meet
- **Where:** `06:117` vs `06:99–103`.
- **Symptom:** `06:117` says the process "also govern[s] the synthesis, verification, and visual publication" of the series. By its own criteria this build fails $v_1$ (§3), $v_2$ (M16–M19), $v_4$ (raw citation keys, m22) and $v_5$ (badges, M13).
- **Fix:** write "is designed to govern", or converge first.

#### m22: citation keys printed as prose, and signed percentages
- **Where:** `06:39` (p30) and `08:53` (p48) print keys in mono. `06:40` says "eliminating −25 exact key collisions and −10 …". "By −48.9 %" and "−53.2 %" appear at `03:37`, `03:52`, `05:39`, `05:49` and `05:56`.
- **Symptom:** readers see `panickssery2024self` and similar keys as text. A minus sign on a count or on a fall reads as a double negative ("reduced by −53.2 %").
- **Fix:** describe the duplicates in words and cite the works with `\citep{…}`. Write "removed 25 exact key collisions and 10 …", "fell by 48.9 %" and "a 53.2 % reduction".

#### m23: one variable, two names
- **Where:** `07:41` (`VECLIB`) vs `04:18` (`VECLIB_MAXIMUM_THREADS`).
- **Symptom:** rubric line 229 asks for one term per concept.
- **Fix:** use the full name everywhere. C12's rewrite already does.

#### m24: faux-italic mono in the p10 run-in head
- **Where:** p10. `03:17`, `\paragraph{Binary-Unit Harmonization (\texttt{ps} RSS Conversion).}`.
- **Symptom:** run-in heads are italic (sty:737–738), and Inconsolata has no italic, so fontspec slants the upright glyphs instead (`AutoFakeSlant=0.15`, sty:298; `main.log:281`). At 3× zoom the "ps" in the head leans, while the "ps -eo" on the same line is upright. Rubric line 161 bans faux italic. This is the only mono-in-italic case in the sources.
- **Fix:** keep mono out of italic contexts. The new run-in for this line in §6, "Binary units for resident memory", has none. Base level, optional: §9 item 2.

---

## 6. Heading rewrites

Drop-in sentence-case heads for M11, M12 and m09. Keep every `\label` as it is. These also apply the lane names from C18.

**Section and subsection heads (33):**

| Line | New head | Page |
|---|---|---|
| `02:6` | Related work | p6 |
| `02:10` | Multi-agent orchestration and agent operating systems | p6 |
| `02:20` | LLM serving, prefix reuse, fairness, and program scheduling | p7 |
| `02:30` | Multi-core thread oversubscription and runtime co-scheduling | p7 |
| `02:40` | Automated scientific writing and cross-family oversight | p8 |
| `03:6` | Two-lane concurrency and shared-RPM capacity model | p9 |
| `03:11` | Benchmark host and workload-class asymmetry | p9 |
| `03:57` | Host-parameterized two-lane partitioning and memory model | p11 |
| `03:88` | Shared per-user RPM quota, Little's law, and convoy collapse | p12 |
| `04:6` | Workstation invariants and transport reliability | p15 |
| `04:11` | Single-thread numerical and BLAS pinning | p15 |
| `04:24` | Ephemeral clones, bytecode suppression, and worktree hygiene | p17 |
| `04:36` | Background-only Tk harness on macOS | p18 |
| `04:47` | Deterministic load shedding and mechanical protocol controls | p18 |
| `04:82` | Provider transport reliability over 1,453 runs (M06) | p19 |
| `05:6` | Empirical scaling evaluation and natural experiment | p21 |
| `05:10` | Five-point concurrency sweep and compute-lane saturation snapshots | p21 |
| `05:60` | Campaign dispatch cadence and per-slice workload | p22 |
| `05:107` | Natural experiment: overnight inference-only load vs.\ afternoon compute-lane contention | p25 |
| `05:142` | Cross-family latency stratification and asynchronous fold pipelining | p26 |
| `05:185` | Post-snapshot operational delta (18:58--19:35 EST) (M07) | p27 |
| `06:6` | Role-specialized multi-family PaperOrchestra architecture | p28 |
| `06:11` | Cross-family role specialization: design, forensics, and synthesis | p29 |
| `06:47` | Decoupled four-wave execution across the 16-monograph series | p31 |
| `06:91` | Blind multi-family visual and structural hill-climbing | p32 |
| `07:6` | Limitations, playbook, and conclusion | p35 |
| `07:8` | Limitations and threats to validity (or delete the head; M20) | p35 |
| `07:36` | Workstation scaling playbook | p36 |
| `07:54` | Ethics, LLM-use disclosure, and reproducibility | p38 |
| `08:8` | Notation and evidence classes | p47 |
| `08:43` | IEC binary-unit harmonization and reconciliation | p47 |
| `08:81` | Campaign timeline and tail-outlier audit | p49 |
| `08:154` | Pre-fabrication strict-\texttt{xfail} inventory | p50 |

`01:6` (Introduction) and `07:47` (Conclusion) are already fine. Proposition title at `03:121` (p13): `[Queue-depth dominance]`.

**Run-in heads (15).** Write them without a final full stop, since the run-in format adds one:

| Line | New run-in | Page |
|---|---|---|
| `01:44` | Provenance scope | p5 |
| `03:17` | Binary units for resident memory (no mono; m24) | p10 |
| `03:78` | Evaluation on the benchmark host | p12 |
| `03:107` | Convoy latency under over-provisioned swarms | p13 |
| `04:43` | Tcl/Tk~9 ordering invariant | p18 |
| `05:66` | Turnaround-duration proxy | p23 |
| `05:136` | Slice-mix and calendar confounding | p25 |
| `07:12` | Single-host snapshots and heuristic capacity rules | p35 |
| `07:17` | Unobservable quota parameters | p35 |
| `07:21` | Latency proxy and slice-mix confounding | p35 |
| `07:26` | PaperOrchestra scope and self-evaluation risk | p36 |
| `07:31` | Pre-fabrication boundary | p36 |
| `07:56` | delete the title (m20); if it stays, "Ethics and human-subjects scope" | p38 |
| `07:61` | LLM-use disclosure | p38 |
| `07:65` | Reproducibility | p39 |

---

## 7. Confirmations requested by the brief

| Check | Result | Evidence |
|---|---|---|
| `/Users` or `/home` path leaks | **Zero. Confirmed.** | All 51 rendered pages, the PDFKit text layer, `main.tex`, `sections/*.tex`, the figure manifest, the sty, the bib and the `main.pdf` byte strings. |
| Clipped graphics | **Zero clipped figures. Confirmed.** All five sit inside the 6.5 in tier. | Clipped *content* is not zero: 8 tables and 1 text line reach the paper edge (Tables 1, 3, 5, 6, 7, 9, 10, 11 and the `07:41` playbook line; C01, C04, C06, C07, C08, C10, C11, C13, C12). |
| Overlapping labels | **Zero. Confirmed.** | All five figures. The overflowing tables and lines run into empty margin and cover no other text. |
| Palette | **House tokens only. Confirmed.** | Sampled on p4, p16, p23, p28 and p33: cobalt `#2C5896`, vermilion `#C4572A`, green `#1F8A6C`, mauve `#B46A94`. None of the banned hex values `6366F1`, `8B5CF6` or `FBF9F5`. |
| Fonts | **Families confirmed on log evidence. One faux italic.** | Libertinus Serif (`main.log:172`), Libertinus Serif Display (207), Inter (240–261), Inconsolata zi4 (278) and Libertinus Math (336); no `not found` line. One faux-italic mono word on p10 (m24). The FakeBold maths version (sty:319) never prints, because maths in bold contexts stays at regular weight (m08). `\tkfontreport` is not called, so G10 rests on the log. |

---

## 8. Wave-3A figure notes

- **Not found.** The brief asks me to confirm or deny "Opus Wave-3A figure notes 1–6". A search of the papers tree (`*.md`, `*.json`, `*.txt`, `*.yaml`; "wave-3a", "wave 3a", "wave3a") found no such notes. The only match was a sibling seat's review, `reviews/hillclimb_r1_carbon.md`. I left it unopened to keep this review blind.
- **What I checked instead.** The five per-figure `note` fields in `figures/figure_manifest.json`, against the renders:

  | Figure | Page | Manifest note | Verdict on the render |
  |---|---|---|---|
  | Fig. 1 hero | p4 | line 156 | Confirmed. The artwork uses the Lane terms (C18). |
  | Fig. 2 | p16 | line 250 | Partly denied. The lines are labelled directly, as the note says, but a legend key is drawn as well (m17). |
  | Fig. 3 | p23 | line 339 | Confirmed. |
  | Fig. 4 | p28 | line 438 | Confirmed. |
  | Fig. 5 | p33 | line 549 | Confirmed as drawn. It is matplotlib, not TikZ (rubric line 213), with unequal cards (M23). |

- If the coordinator forwards the six notes, this seat can confirm or deny each one in a follow-up.

---

## 9. Base-level one-liners

These are for the coordinator. They sit outside this paper's write scope.

1. **unicode-math warnings (M08).** After sty:316: `\unimathsetup{warnings-off={mathtools-colon,mathtools-overbracket}}`.
2. **Silent faux italic (m24).** Drop `AutoFakeSlant=0.15` from the Inconsolata setup at sty:298. A mono word in italic would then log a font-shape warning that G1 catches, instead of a silent fake slant.
3. **Keywords macro (m10).** `\newcommand\tkkeywords[1]{\par\smallskip\noindent{\small\emph{Keywords:} #1\par}}`, to be used inside the abstract.
4. **Bibliography (m14).** Clean up `master_references.bib`, and add `\RequirePackage{xurl}` to the sty.

---

## 10. Page ledger (p1–p51)

Every page was viewed. Pages without an entry of their own carry only the cross-cutting items: badges (M13), `\textbf` (M26), long sentences (M28) and Lane terms (C18).

| Page(s) | Items |
|---|---|
| p1–2 | M09, M10, m10 |
| p3 | cross-cutting only |
| p4 | Fig. 1 (M22, C18) |
| p5 | M10 (`01:44–46`), M11 |
| p6–9 | cross-cutting only |
| p10 | C01, M11, m24 |
| p11 | cross-cutting only |
| p12 | M01, M11 |
| p13 | M11, M12 (proposition title), m01, m09 |
| p14 | M14, m03; Fig. 2 first cited (M19) |
| p15 | C02, m08, m09 (`04:6`) |
| p16 | Fig. 2 (M19, M22, m17) |
| p17 | m09 (`04:24`) |
| p18 | C03, M11, m09 (`04:36`) |
| p19 | C04, M06, m02 |
| p20 | C05 |
| p21 | C06, m09 (`05:6`); Fig. 3 first cited (M19) |
| p22 | M04, M13 (mono timestamps) |
| p23 | Fig. 3 (M19, M22), M11 |
| p24 | C07, m03 |
| p25 | C08, M11; Fig. 4 first cited (M19) |
| p26 | M26 (bold labels), M04 |
| p27 | C09, M03, M07 |
| p28 | Fig. 4 (M19, M22) |
| p29 | C10, m11 |
| p30 | m22 |
| p31 | Fig. 5 first cited (M19) |
| p32 | C11 |
| p33 | Fig. 5 (M19, M22, M23) |
| p34 | M02, M15, m03, m13 |
| p35 | M11, M20 |
| p36 | M10 (`07:31–34`), M11 |
| p37 | C12, M27 |
| p38 | M10 (`07:59`), M11, M27, m20 |
| p39 | M11, M16 |
| p40–45 | m14 |
| p46 | M17, m14 |
| p47 | C13, M24, M25, m13 |
| p48 | C14, M24 |
| p49 | C15, M21, M25, m09 (`08:81`), m12, m15 |
| p50 | C16, M10 (`08:154–156`), M18, m09 (`08:154`) |
| p51 | C17 (float-only page), M10 (`08:163` caption), m11 |

---

## 11. Seat JSON fragment

This is the Opus seat's part of the `tk-scorecard/1` scorecard (rubric §12).

- **Left out:** the four keys this seat does not own. The coordinator fills in `pass` (after the seats file) and `panel`; Carbon owns `citation_f1`; Reviewer-2 owns `objections`. The A8 findings below are this seat's provisional objections, for Reviewer-2 to adopt or drop.
- **Validated** by script against the rubric §12 schema, with only those four keys exempt from `required`. The script also checks the rules the schema cannot express that apply here: `overall` equals the weighted sum, the cap and their minimum; `converged` is false; and on every axis except A7 the deductions add up to 10 minus the score. No string matches the G3 path pattern.
- **Paths** are relative to the repository root, the directory that holds `_design_system/`.
- **Ledger:** 35 entries. The 28 D-tagged items become 35 because M04's 94 underfull lines are split per file (D024–D031). The schema has no severity field for defects, so each `description` starts with its severity and report ID.

```json
{
  "schema": "tk-scorecard/1",
  "paper": "tk2026p03",
  "commit": "181f51da3daaa14862d1387014be26ce0ac126b4",
  "pregate": {
    "G1": {
      "pass": false,
      "detail": "24 Overfull \\hbox, 94 Underfull \\hbox and 8 Warning lines (main.log:22, 1386, 1393, 1842, 1846, 1954, 1958, 1962); 0 errors; 0 missing characters. Report §3."
    },
    "G2": {
      "pass": true,
      "detail": "Five vector PDF figures placed with \\tkwidegraphic at the native 6.5 in width; hero 6.5 x 3.25 in; no scale= or height=."
    },
    "G3": {
      "pass": true,
      "detail": "The rubric §6 G3 pattern matches nothing in main.tex, sections/*.tex, figures/figure_manifest.json, the sty, the bib or the main.pdf byte strings, and no home-directory path appears on the 51 pages. PDF Info was not dumped (no pdfinfo); the byte-string scan was clean."
    },
    "G4": {
      "pass": false,
      "detail": "'Lane A' and 'Lane B' are rubric §10 leakage terms. They appear in 65 source lines across all nine section files and in the Fig. 1 and Fig. 5 artwork (C18). 'seamlessly' appears only in a source comment at main.tex:13 and is not rendered."
    },
    "G5": {
      "pass": true,
      "detail": "All five figure PDFs report Creator 'tk_plot_style 1.0 (Total Kinematics Technical Series)' and Producer Matplotlib 3.11.2. Sampled colours are house tokens only; none of 6366F1, 8B5CF6 or FBF9F5."
    },
    "G6": {
      "pass": true,
      "detail": "tkhonesty with \\tkhardwarestatement[monograph] at main.tex:38-40, before section 1 (p2). No plates."
    },
    "G7": {
      "pass": true,
      "detail": "No undefined references and no \\tkplaceholder; all 5 fig, 15 tab, 8 eq and 1 prop labels are cited; no plates and no tkinvariant boxes. Cautions: a literal ?? is printed at 06:102 (M15); the four section-4 invariants are subsections (04:11, 04:24, 04:36, 04:47) whose sec:inv_* labels are never cited, so G7 fails on four labels if 'invariant' is read to cover them."
    },
    "G8": {
      "pass": false,
      "detail": "Not run by the Opus seat; coordinator to run tk_plot_style.py --audit."
    },
    "G9": {
      "pass": false,
      "detail": "Not run by the Opus seat; coordinator to run validate_bib.py."
    },
    "G10": {
      "pass": true,
      "detail": "\\tkfontreport is not called. The log shows all five families loaded from OTF files (main.log:172, 207, 240-261, 278, 336) and no 'not found' line. One faux-italic mono word at 03:17 (p10; AutoFakeSlant=0.15 at sty:298; main.log:281) breaks rubric line 161, not G10 (m24)."
    }
  },
  "axes": {
    "A1": {
      "owner": "opus",
      "score": 2.0,
      "findings": [
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.tex",
            "line": 13,
            "page": 10,
            "label": "C01-C17; root cause main.tex:13-15; pages 10, 15, 18, 19, 20, 21, 24, 25, 27, 29, 32, 37, 47, 48, 49, 50, 51"
          },
          "note": "17 overfull elements end past the 6.5 in tier and 9 are clipped at the paper edge.",
          "deduction": 4.5
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
            "line": 72,
            "page": 12,
            "label": "M01 03:72 p12; M02 06:108 p34; M03 05:191 p27; m01 03:105 p13; m02 04:85 p19; M04 report §3.2"
          },
          "note": "Overfull lines into the margin (Eq. 4, Eq. 8, one item, two paragraphs), plus 94 underfull lines, mostly from mono runs.",
          "deduction": 1.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
            "line": 17,
            "page": 10,
            "label": "M11 33 heads and the 03:121 proposition title; M12 15 run-ins; m24 03:17"
          },
          "note": "Title Case heads; run-in heads print a doubled full stop; one run-in sets mono 'ps' in faux italic.",
          "deduction": 0.5
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/06_multi_family_paperorchestra.tex",
            "line": 102,
            "page": 34,
            "label": "M13 passim; M15 06:102 p34; M14 03:168 p14"
          },
          "note": "46 mono provenance badges and mono timestamps; a literal ?? printed on purpose; Markdown ** printed as text.",
          "deduction": 0.5
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
            "line": 142,
            "page": 15,
            "label": "M26 93 calls on 80 lines; m08 03:142, 03:151, 04:82, 05:185"
          },
          "note": "\\textbf used for emphasis, list labels, caption run-ins and cells; maths not bold inside bold heads.",
          "deduction": 0.4
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/00_meta_and_abstract.tex",
            "line": 25,
            "page": 1,
            "label": "m05 all 15 tables; m07 00:25, 03:36, 03:50; m04; m15 08:97, 08:111, 08:129"
          },
          "note": "No siunitx S columns; \\tkqty never used and \\SIrange with an empty unit; relation spacing on $<0.1$; '60m', '@' and '&' shorthand.",
          "deduction": 0.4
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex",
            "line": 89,
            "page": 49,
            "label": "M21 Table 13"
          },
          "note": "Table 13 set in \\scriptsize, below its role size (rubric line 162).",
          "deduction": 0.3
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex",
            "line": 172,
            "page": 51,
            "label": "m09 heads p13, 15, 17, 18, 21, 49, 50; m11 cells 08:172 p51 and 06:22 p29"
          },
          "note": "Hyphenation in narrow justified p{} cells; heads that leave one word on the last line.",
          "deduction": 0.2
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/06_multi_family_paperorchestra.tex",
            "line": 106,
            "page": 34,
            "label": "m13 06:106 p34 and 08:46 p47; m10 00:33 p2"
          },
          "note": "A tall inline tuple and a break inside inline maths; keywords at body size with a bold label.",
          "deduction": 0.2
        }
      ],
      "to_reach_10": "Rebuild the 15 tables at the 4.6 in measure (tabularx with raggedright X columns, S columns, two-line makecell headers, threeparttable notes); break Eqs. 4 and 8 with split; reach 0 overfull, 0 underfull and 0 warnings without touching \\hbadness or \\hfuzz; sentence case for every head with no trailing full stop on run-ins; delete the badges, the ** and the ??; italic for emphasis; \\small on Table 13; \\tkqty for every quantity.",
      "weakest_section": "sections/05_empirical_scaling_evaluation.tex"
    },
    "A2": {
      "owner": "opus",
      "score": 2.8,
      "findings": [
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.tex",
            "line": 13,
            "page": 10,
            "label": "C01-C17, as A1"
          },
          "note": "17 elements past the 6.5 in tier (rubric §5 D-OVERLAP).",
          "deduction": 4.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.tex",
            "line": 50,
            "page": 39,
            "label": "M16 main.tex:50 p39; M17 main.tex:54 p46; M18 08:154-183 p50-51"
          },
          "note": "p39 is 75% blank and p46 97% blank from forced \\clearpage; a 3.4 in hole on p50 before the float-only p51.",
          "deduction": 1.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
            "line": 172,
            "page": 16,
            "label": "M19 Fig. 2 p14->16, Fig. 3 p21->23, Fig. 4 p25->28, Fig. 5 p31->33; M25 Tables 11 and 13, p47 and p49"
          },
          "note": "Four of five figures land two or three pages after their first mention; Tables 11 and 13 float above their own appendix heads.",
          "deduction": 1.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/00_meta_and_abstract.tex",
            "line": 30,
            "page": 2,
            "label": "M09 abstract 00:22-31 spills p1->p2; M10 honesty sentence above the box at main.tex:38-40"
          },
          "note": "The abstract spills to p2 and its final honesty sentence sits directly above the honesty box that says the same thing.",
          "deduction": 0.4
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/07_limitations_and_conclusion.tex",
            "line": 6,
            "page": 35,
            "label": "M20 07:6->07:8 p35; m20 07:54->07:56 p38"
          },
          "note": "Headings stacked with no text between them.",
          "deduction": 0.3
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/01_introduction.tex",
            "line": 27,
            "page": 4,
            "label": "m18 all 20 floats 01:27-08:161; m06 vspace/minipage notes; m03 short pages p14, p24, p34"
          },
          "note": "Every float is [t] instead of [tbp]; \\vspace{2pt} plus minipage table notes; three short pages.",
          "deduction": 0.3
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.tex",
            "line": 13,
            "label": "m19 main.tex:13-15 table* remap"
          },
          "note": "Tables were designed for the wide tier, which rubric line 182 reserves for figures.",
          "deduction": 0.2
        }
      ],
      "to_reach_10": "Set every table on the 4.6 in measure and delete the main.tex:13-15 remap; use [tbp]; remove both \\clearpage (\\FloatBarrier where floats must not cross); move the Fig. 2-5 environments next to their first citation; \\suppressfloats[t] after the App. A and App. C heads; cut the abstract to end on p1; give 07:6 a lead paragraph.",
      "weakest_section": "sections/08_appendices.tex"
    },
    "A3": {
      "owner": "opus",
      "score": 7.0,
      "findings": [
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/01_introduction.tex",
            "line": 30,
            "page": 4,
            "label": "M22 captions 01:30 p4, 03:175 p16, 05:56 p23, 05:181 p28, 06:87 p33"
          },
          "note": "No caption opens with its takeaway (rubric line 208); bold run-ins; one-word widow in the Fig. 2 caption; loose line in the Fig. 5 caption.",
          "deduction": 1.5
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/figures/fig5_pipeline.py",
            "page": 33,
            "label": "M23 Fig. 5, placed at 06:84-88"
          },
          "note": "Fig. 5 is a diagram drawn in matplotlib, not TikZ (rubric line 213); unequal cards; the Lane A band stops at about two-thirds width; the publication-lock node sits outside both bands.",
          "deduction": 0.8
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/figures/fig1_hero.py",
            "page": 4,
            "label": "C18 artwork: Fig. 1 p4 (fig1_hero.py) and Fig. 5 p33 (fig5_pipeline.py)"
          },
          "note": "'Lane A' and 'Lane B' are baked into the artwork of Figs. 1 and 5.",
          "deduction": 0.4
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/figures/fig2_rpm.py",
            "page": 16,
            "label": "m17 Fig. 2"
          },
          "note": "Fig. 2 keeps a legend although its series are labelled directly.",
          "deduction": 0.3
        }
      ],
      "to_reach_10": "Rewrite the five captions to open with the takeaway, without bold run-ins; redraw Fig. 5 in TikZ in the house styles; rename the lanes in the Fig. 1 and Fig. 5 artwork and re-render; drop the Fig. 2 legend.",
      "weakest_section": "sections/06_multi_family_paperorchestra.tex"
    },
    "A4": {
      "owner": "neon",
      "score": 6.0,
      "findings": [
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/00_meta_and_abstract.tex",
            "line": 22,
            "page": 1,
            "label": "M09 abstract 00:22-31"
          },
          "note": "Provisional (Opus seat). About 490 words in eight sentences, six over 45 words; no main limitation (rubric line 221); spills to p2.",
          "deduction": 1.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/07_limitations_and_conclusion.tex",
            "line": 49,
            "page": 37,
            "label": "M27 07:49-51"
          },
          "note": "Provisional. The conclusion restates the abstract's numbers (rubric line 224).",
          "deduction": 1.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/00_meta_and_abstract.tex",
            "line": 30,
            "page": 2,
            "label": "M10 00:30, 01:44-46, 07:31-34, 07:59, 08:154-156, 08:163"
          },
          "note": "Provisional. The hardware-honesty statement is restated six times outside the box.",
          "deduction": 0.7
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex",
            "line": 45,
            "page": 47,
            "label": "M24 08:45-46, 08:53, 08:63"
          },
          "note": "Provisional. Leakage about this manuscript's own drafts.",
          "deduction": 0.5
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
            "line": 185,
            "page": 27,
            "label": "05:185-193 and 06:47-80"
          },
          "note": "Provisional. Log-style and catalogue-style subsections that do not advance the argument.",
          "deduction": 0.5
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/06_multi_family_paperorchestra.tex",
            "line": 17,
            "page": 29,
            "label": "C10 Table 9; list at 06:34-46"
          },
          "note": "Provisional. Table 9 repeats the list at 06:34-46.",
          "deduction": 0.3
        }
      ],
      "to_reach_10": "Rebuild the abstract as question, approach, main result with its evidence class, main limitation, on one page; the conclusion gives implications and next steps only; state the honesty statement in the box and once in the limitations; reduce 05:185-193 to one sentence and 06:47-80 to its table.",
      "weakest_section": "sections/00_meta_and_abstract.tex"
    },
    "A5": {
      "owner": "neon",
      "score": 5.0,
      "findings": [
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/00_meta_and_abstract.tex",
            "line": 28,
            "page": 1,
            "label": "M28; longest at 00:28, 03:169, 04:55, 05:139, 07:18, 07:51"
          },
          "note": "Provisional. 64 running-text sentences over 45 words by a crude count, 22 over 60 (rubric line 233); six of the eight abstract sentences.",
          "deduction": 2.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/00_meta_and_abstract.tex",
            "line": 24,
            "page": 1,
            "label": "C18, 65 source lines"
          },
          "note": "Provisional. 'Lane A' and 'Lane B' as core vocabulary, opaque to an outside reader.",
          "deduction": 1.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/00_meta_and_abstract.tex",
            "line": 23,
            "page": 1,
            "label": "sharply 00:23, 03:76; completely and strictly 04:39; strictly 04:45; critically 04:84; strict 05:187"
          },
          "note": "Provisional. Intensifiers with no evidence.",
          "deduction": 1.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/06_multi_family_paperorchestra.tex",
            "line": 39,
            "page": 30,
            "label": "m22 06:39-40 and 08:53; M13 passim; M15 06:102"
          },
          "note": "Provisional. BibTeX keys, badges and ?? set as prose.",
          "deduction": 0.7
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/07_limitations_and_conclusion.tex",
            "line": 41,
            "page": 37,
            "label": "m23 VECLIB 07:41 vs 04:18; m15 '1,024' vs '1024' in Table 12; m22 signed percentages at 03:37 etc."
          },
          "note": "Provisional. Inconsistent names and number formats; double negatives such as 'by -48.9%'.",
          "deduction": 0.3
        }
      ],
      "to_reach_10": "Split every sentence over 45 words; rename the lanes; delete the intensifiers; turn keys and badges into words; make names and number formats consistent.",
      "weakest_section": "sections/00_meta_and_abstract.tex"
    },
    "A6": {
      "owner": "carbon",
      "score": 5.0,
      "findings": [
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
            "line": 15,
            "page": 21,
            "label": "C01, C04, C06, C07, C08, C10, C11, C12, C13; pages 10, 19, 21, 24, 25, 29, 32, 37, 47"
          },
          "note": "Provisional. Columns are physically lost in Tables 1, 3, 5, 6, 7, 9, 10 and 11 and in the 07:41 playbook line.",
          "deduction": 2.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/07_limitations_and_conclusion.tex",
            "line": 65,
            "page": 39,
            "label": "07:65-67 reproducibility paragraph"
          },
          "note": "Provisional. No figure-regeneration commands (rubric line 245); the paragraph names the snapshot but gives no command.",
          "deduction": 1.5
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/06_multi_family_paperorchestra.tex",
            "line": 116,
            "page": 34,
            "label": "06:116 vs 08:89 (M21); 06:99-103 and 06:117 vs the G1 counts (m21)"
          },
          "note": "Provisional. Self-contradictions: font-shrinking forbidden yet Table 13 is \\scriptsize; zero bad boxes claimed as the bar yet this build logs 24 overfull and 94 underfull.",
          "deduction": 0.5
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex",
            "line": 63,
            "page": 48,
            "label": "M24, m16 Table 12"
          },
          "note": "Provisional. Table 12 prints superseded 'Unharmonized Draft' values as a data column.",
          "deduction": 0.5
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
            "line": 13,
            "page": 9,
            "label": "M13 passim"
          },
          "note": "Provisional. Evidence class signalled by mono badges instead of words; this seat ran no trace spot-check.",
          "deduction": 0.5
        }
      ],
      "to_reach_10": "Make every table readable; add the regeneration command for each figure (figures/figure_manifest.json already records the generators); resolve both contradictions; delete the draft column; state the evidence class in words.",
      "weakest_section": "sections/05_empirical_scaling_evaluation.tex"
    },
    "A7": {
      "owner": "carbon",
      "score": 8.0,
      "findings": [
        {
          "where": {
            "file": "_design_system/master_references.bib",
            "page": 40,
            "label": "m14 bibliography format p40-46; m22 keys printed in prose"
          },
          "note": "Placeholder: this seat did not compute Citation-F1, which alone sets A7 (rubric §7). Carbon's computed number replaces 8.0. Formatting observations are passed on without deduction."
        }
      ]
    },
    "A8": {
      "owner": "reviewer2",
      "score": 6.5,
      "findings": [
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
            "line": 107,
            "page": 25,
            "label": "objection 1 (major), Table 7, 05:107-141"
          },
          "note": "Provisional. The overnight-versus-afternoon natural experiment changes host load, slice mix, seat mix and time of day at once (n = 47 vs 131); the gap cannot be attributed to compute-lane contention. Would resolve: stratify by slice and seat or rerun with a fixed mix, with an interval.",
          "deduction": 1.5
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
            "line": 88,
            "page": 12,
            "label": "objection 2 (major), 00:26 and 03:88-106"
          },
          "note": "Provisional. The HTTP 429 cliff at about 130 agents is read as a shared per-user RPM bucket, but a gateway burst or concurrency limit would give the same cliff. Would resolve: quota documentation, or a fixed-concurrency probe that varies only the request rate.",
          "deduction": 1.0
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
            "line": 168,
            "page": 14,
            "label": "objection 3 (minor), 00:26 and 03:168"
          },
          "note": "Provisional. The 50x TPS figure is analytical but sits among measured numbers in the abstract without its evidence class.",
          "deduction": 0.4
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
            "line": 15,
            "page": 21,
            "label": "objection 4 (minor), Table 5"
          },
          "note": "Provisional. One snapshot per sweep point, with no spread and no repeats.",
          "deduction": 0.3
        },
        {
          "where": {
            "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
            "line": 121,
            "page": 13,
            "label": "objection 5 (minor), Proposition 1"
          },
          "note": "Provisional. Proposition 1 states no assumptions (arrival process, service-time distribution, stationarity).",
          "deduction": 0.3
        }
      ],
      "to_reach_10": "Resolve objections 1 and 2 with the evidence listed, then the three minors; rubric line 328 caps A8 at 8.0 while any major objection is open.",
      "weakest_section": "sections/05_empirical_scaling_evaluation.tex"
    }
  },
  "defects": [
    {
      "id": "D001",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
        "line": 21,
        "page": 10,
        "label": "Table 1 (tab:host_asymmetry)"
      },
      "description": "[critical C01; also D-BOX] Table 1 is clipped at the paper edge: overfull 216.0 pt (main.log:1680); tabular at 03:26. Fix: report §5.1 C01; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D002",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
        "line": 135,
        "page": 15,
        "label": "Table 2 (tab:rpm_batching_grid)"
      },
      "description": "[critical C02; also D-BOX] Table 2 runs past the 6.5 in tier and ends at 7.70 in: overfull 83.5 pt (main.log:1702); tabular at 03:140. Fix: report §5.1 C02; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D003",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex",
        "line": 41,
        "page": 18,
        "label": "inline Objective-C call, 04:41-42"
      },
      "description": "[critical C03; also D-BOX] An inline Objective-C call runs past the tier and the line ends at 7.63 in: overfull 7.1 pt and 78.0 pt (main.log:1785, 1799). Fix: report §5.1 C03; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D004",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex",
        "line": 58,
        "page": 19,
        "label": "Table 3 (tab:invariants_adoption)"
      },
      "description": "[critical C04; also D-BOX] Table 3 is clipped: overfull 216.9 pt (main.log:1837); tabular at 04:63; natural width 7.60 in. Fix: report §5.1 C04; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D005",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex",
        "line": 97,
        "page": 20,
        "label": "Table 4 (tab:provider_reliability)"
      },
      "description": "[critical C05; also D-BOX] Table 4 runs past the tier and ends at 8.11 in: overfull 113.5 pt (main.log:1884); tabular at 04:102. Fix: report §5.1 C05; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D006",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
        "line": 15,
        "page": 21,
        "label": "Table 5 (tab:host_sweep_and_snapshots)"
      },
      "description": "[critical C06; also D-BOX] Table 5 is clipped with at least two columns off the page: overfull 319.0 pt (main.log:1889); tabular at 05:20. Fix: report §5.1 C06; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D007",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
        "line": 70,
        "page": 24,
        "label": "Table 6 (tab:slice_latency_profile)"
      },
      "description": "[critical C07; also D-BOX] Table 6 is clipped: overfull 184.9 pt (main.log:1921); tabular at 05:75. Fix: report §5.1 C07; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D008",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
        "line": 111,
        "page": 25,
        "label": "Table 7 (tab:four_phase_natural_experiment)"
      },
      "description": "[critical C08; also D-BOX] Table 7 is clipped: overfull 204.7 pt (main.log:1926); tabular at 05:116. Fix: report §5.1 C08; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D009",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
        "line": 152,
        "page": 27,
        "label": "Table 8 (tab:seat_straggler_barrier)"
      },
      "description": "[critical C09; also D-BOX] Table 8 runs past the tier and ends at 8.03 in: overfull 107.5 pt (main.log:1945); tabular at 05:157. Fix: report §5.1 C09; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D010",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/06_multi_family_paperorchestra.tex",
        "line": 17,
        "page": 29,
        "label": "Table 9 (tab:paperorchestra_roles)"
      },
      "description": "[critical C10; also D-BOX] Table 9 is clipped and its last column is wholly off the page: overfull 544.6 pt (main.log:2023); tabular at 06:22. Fix: report §5.1 C10; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D011",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/06_multi_family_paperorchestra.tex",
        "line": 61,
        "page": 32,
        "label": "Table 10 (tab:series_portfolio_mapping)"
      },
      "description": "[critical C11; also D-BOX] Table 10 is clipped: overfull 257.4 pt (main.log:2110); tabular at 06:66. Fix: report §5.1 C11; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D012",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/07_limitations_and_conclusion.tex",
        "line": 41,
        "page": 37,
        "label": "playbook item 2, 07:41-42"
      },
      "description": "[critical C12; also D-BOX] Playbook item 2 overflows twice, once clipped: overfull 145.4 pt and 75.9 pt (main.log:2203, 2213). Fix: report §5.1 C12; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D013",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex",
        "line": 12,
        "page": 47,
        "label": "Table 11 (tab:notation_provenance)"
      },
      "description": "[critical C13; also D-BOX] Table 11 is clipped: overfull 153.2 pt (main.log:2264); tabular at 08:17. Fix: report §5.1 C13; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D014",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex",
        "line": 56,
        "page": 48,
        "label": "Table 12 (tab:unit_reconciliation)"
      },
      "description": "[critical C14; also D-BOX] Table 12 runs past the tier and ends at 8.18 in: overfull 118.3 pt (main.log:2283); tabular at 08:61. Fix: report §5.1 C14; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D015",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex",
        "line": 85,
        "page": 49,
        "label": "Table 13 (tab:32h_timeline)"
      },
      "description": "[critical C15; also D-BOX] Table 13 runs past the tier even in \\scriptsize (08:89): overfull 106.6 pt (main.log:2304); tabular at 08:90. Fix: report §5.1 C15; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D016",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex",
        "line": 134,
        "page": 50,
        "label": "Table 14 (tab:tail_outliers)"
      },
      "description": "[critical C16; also D-BOX] Table 14 runs past the tier and ends at 7.95 in: overfull 101.8 pt (main.log:2309); tabular at 08:139. Fix: report §5.1 C16; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D017",
      "class": "D-OVERLAP",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex",
        "line": 161,
        "page": 51,
        "label": "Table 15 (tab:xfail_inventory)"
      },
      "description": "[critical C17; also D-BOX] Table 15 runs past the tier and sits alone on a float-only last page: overfull 109.3 pt (main.log:2316); tabular at 08:166. Fix: report §5.1 C17; root cause main.tex:13-15 (§5.0).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D018",
      "class": "D-GATE",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/00_meta_and_abstract.tex",
        "line": 24,
        "page": 1,
        "label": "G4 lexicon: 'Lane A' / 'Lane B'"
      },
      "description": "[critical C18] G4 fails: 'Lane A' and 'Lane B' are rubric §10 leakage terms, used in 65 source lines across all nine section files and in the Fig. 1 and Fig. 5 artwork. Fix: report §5.1 C18 and the renames in §6.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D019",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
        "line": 72,
        "page": 12,
        "label": "Eq. (4) eq:resident_mem"
      },
      "description": "[major M01] Eq. (4) runs 23.6 pt into the margin (main.log:1691); 03:72-75. Fix: report §5.2 M01.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D020",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/06_multi_family_paperorchestra.tex",
        "line": 108,
        "page": 34,
        "label": "Eq. (8) eq:hill_climb_gate"
      },
      "description": "[major M02] Eq. (8) runs 30.0 pt into the margin (main.log:2129); 06:108-115. Fix: report §5.2 M02.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D021",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
        "line": 191,
        "page": 27,
        "label": "post-snapshot bullet"
      },
      "description": "[major M03] A post-snapshot bullet is 29.0 pt overfull (main.log:1972), with three underfull lines from the same item. Fix: report §5.2 M03.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D022",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
        "line": 105,
        "page": 13,
        "label": "paragraph 03:103-106, at HTTP~429"
      },
      "description": "[minor m01] A 0.11 pt overfull line at HTTP~429 (main.log:1696). Fix: report §5.3 m01.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D023",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex",
        "line": 85,
        "page": 19,
        "label": "paragraph 04:84-89"
      },
      "description": "[minor m02] A 5 pt overfull line from a badge and mono dates (main.log:1850). Fix: report §5.3 m02.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D024",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/00_meta_and_abstract.tex",
        "line": 33,
        "page": 2,
        "label": "underfull cluster, 2 lines"
      },
      "description": "[major M04, part 1 of 8] 2 Underfull \\hbox lines at 00:33-37, the keywords line (the range runs into main.tex:35-36). Fix: report §5.2 M04 (no \\hbadness change).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D025",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/02_related_work.tex",
        "line": 12,
        "page": 6,
        "label": "underfull cluster, 10 lines"
      },
      "description": "[major M04, part 2 of 8] 10 Underfull \\hbox lines at 02:12-15, 32-36, 42-46, plus one cross-file range. Fix: report §5.2 M04 (no \\hbadness change).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D026",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex",
        "line": 13,
        "page": 9,
        "label": "underfull cluster, 12 lines"
      },
      "description": "[major M04, part 3 of 8] 12 Underfull \\hbox lines at 03:13-16, 18-20 (x4), 23, 59-60, 167-171 (x2), plus one cross-file range. Fix: report §5.2 M04 (no \\hbadness change).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D027",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex",
        "line": 8,
        "page": 15,
        "label": "underfull cluster, 20 lines"
      },
      "description": "[major M04, part 4 of 8] 20 Underfull \\hbox lines at 04:8-10 (x3), 29-31, 32-34, 38-42, 44-46, 55-57, 60, 91-92, 99 (x3). Fix: report §5.2 M04 (no \\hbadness change).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D028",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
        "line": 48,
        "page": 22,
        "label": "underfull cluster, 9 lines"
      },
      "description": "[major M04, part 5 of 8] 9 Underfull \\hbox lines at 05:48-49, 62-65, 67-69, 147-149, 191-192 (x3). Fix: report §5.2 M04 (no \\hbadness change).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D029",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/06_multi_family_paperorchestra.tex",
        "line": 26,
        "page": 29,
        "label": "underfull cluster, 21 lines"
      },
      "description": "[major M04, part 6 of 8] 21 Underfull \\hbox lines at 06:26-30 (Table 9 p{4.3cm} cells), 35-36, 39-41, 43-45, 55-59, 96-99, 103-104. Fix: report §5.2 M04 (no \\hbadness change).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D030",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/07_limitations_and_conclusion.tex",
        "line": 13,
        "page": 35,
        "label": "underfull cluster, 18 lines"
      },
      "description": "[major M04, part 7 of 8] 18 Underfull \\hbox lines at 07:13-16, 18-20, 22-25 (x5), 32-35, 42-45, 62-64, 66. Fix: report §5.2 M04 (no \\hbadness change).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D031",
      "class": "D-BOX",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex",
        "line": 50,
        "page": 48,
        "label": "underfull cluster, 2 lines"
      },
      "description": "[major M04, part 8 of 8] 2 Underfull \\hbox lines at 08:50-51. Fix: report §5.2 M04 (no \\hbadness change).",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D032",
      "class": "D-LOG",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.tex",
        "line": 6,
        "label": "\\usepackage by relative path"
      },
      "description": "[major M05] \\usepackage{../../_design_system/tk_series} triggers the package-name warning (main.log:22). Fix: \\usepackage{tk_series}; TEXINPUTS is already set at main.tex:3.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D033",
      "class": "D-LOG",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex",
        "line": 82,
        "page": 19,
        "label": "heading with maths"
      },
      "description": "[major M06] Maths in the heading ($N = 1{,}453$) gives two hyperref 'Token not allowed in a PDF string' warnings (main.log:1842, 1846). Fix: \\texorpdfstring.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D034",
      "class": "D-LOG",
      "where": {
        "file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex",
        "line": 185,
        "page": 27,
        "label": "heading with mono and maths"
      },
      "description": "[major M07] Mono and maths in the heading give three hyperref 'Token not allowed in a PDF string' warnings (main.log:1954, 1958, 1962). Fix: a plain-text heading.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D035",
      "class": "D-LOG",
      "where": {
        "file": "_design_system/tk_series.sty",
        "line": 316,
        "label": "unicode-math after mathtools (base level)"
      },
      "description": "[major M08] unicode-math warns about the mathtools overbracket and colon commands (main.log:1386, 1393). Fix at base level: \\unimathsetup{warnings-off={mathtools-colon,mathtools-overbracket}} after sty:316.",
      "filed_by": "opus",
      "status": "open"
    }
  ],
  "overall": {
    "weighted": 5.405,
    "cap": 2.5,
    "reported": 2.5
  },
  "converged": false,
  "notes": "Opus seat fragment, round 1. It omits four keys this seat does not own: pass (the coordinator fills it in after the seats file, rubric §12), panel, citation_f1 (Carbon) and objections (Reviewer-2). File paths are relative to the repository root, the directory that holds _design_system/. commit is the enclosing repository HEAD; the paper directory is untracked at that commit, so the hash does not pin the reviewed sources. The reviewed build is main.pdf and main.log dated Dec 9 01:14. A1-A3 are owned. A4-A6 and A8 are provisional and their owners supersede them. A7 8.0 is a placeholder until Carbon computes Citation-F1. The A8 findings are provisional objections for Reviewer-2 and are not filed under objections. Severity per report §1: 18 critical, 28 major, 24 minor (70 in total). 28 items are D-tagged (17 D-OVERLAP, 1 D-GATE, 6 D-BOX, 4 D-LOG); they become 35 ledger entries because M04's 94 underfull lines are split per file (D024-D031). C01-C17 are D-BOX as well as D-OVERLAP. G8 and G9 were not run by this seat and are recorded as not passed."
}
```
