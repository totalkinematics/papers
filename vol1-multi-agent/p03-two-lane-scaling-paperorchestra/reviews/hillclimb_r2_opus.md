# Paper 03: Round 2 blind visual and typographic critique (Opus seat)

- **Paper:** `tk2026p03`, *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra*, 49 pages.
- **Assignment:** Wave 3B R2 Blind Visual Critique [opus]: Paper 03 (49 pages, strictly blind R2 visual/typographic/pre-gate evaluation).
- **Seat:** Opus. This seat owns A1–A3. A4, A5, A6 and A8 are provisional reads for Neon, Carbon and Reviewer-2. A7 is a placeholder until Carbon computes Citation-F1.
- **Build reviewed:** 2026-12-09 03:37:34. `main.pdf`, `main.log`, `main.aux` and `main.bbl` share that stamp, and `pages/page_01.png` to `pages/page_49.png` were written 03:37:35–03:37:37.
- **Commit:** `181f51da3daaa14862d1387014be26ce0ac126b4`, the enclosing repository's HEAD. `vol1-multi-agent/` and `_design_system/master_references.bib` are untracked there, so the sha256 pins in §11 are what identify the build.
- **Scope:** Blind: nothing under `reviews/` was opened except this file. Read-only: no source, figure or design-system file was edited. No rebuild was run, so G1 is judged from the log alone.

**Method.**
- Read `../../_design_system/visual_rubric.md` in full, then `main.tex`, `sections/00`–`08`, `../../_design_system/tk_series.sty`, `main.log`, `main.aux`, `main.bbl`, `figures/figure_manifest.json` and the figure scripts in `figures/`.
- Read all 49 page renders with `read_file`, in page order and in batches, with no sampling. Re-rendered the five figure pages (pp. 4, 14, 20, 25, 30) at 300–600 dpi for close checks.
- Audited `main.pdf` with PyMuPDF:
  - page text for G3, G4, double periods and hyphenated line ends (line-final words grouped by baseline, 3 bp tolerance);
  - word and drawing boxes for overhangs and collisions;
  - embedded fonts per page;
  - text matrices and render modes for faux italic.
- Rendered the five figure pages in greyscale (Rec. 709 luminance) and simulated deuteranopia (Machado 2009, severity 1.0).

**Notation.**
- "NN:LL" is line LL of section file NN:

  | NN | File |
  |---|---|
  | 00 | `sections/00_meta_and_abstract.tex` |
  | 01 | `sections/01_introduction.tex` |
  | 02 | `sections/02_related_work.tex` |
  | 03 | `sections/03_two_lane_capacity_model.tex` |
  | 04 | `sections/04_workstation_invariants.tex` |
  | 05 | `sections/05_empirical_scaling_evaluation.tex` |
  | 06 | `sections/06_multi_family_paperorchestra.tex` |
  | 07 | `sections/07_limitations_and_conclusion.tex` |
  | 08 | `sections/08_appendices.tex` |

- "sty" is `../../_design_system/tk_series.sty` and "log" is `main.log`.
- Page numbers (p, pp.) are PDF pages and match `pages/page_NN.png`.
- In text quoted from a page, "/" marks a line end and "-/" a hyphenated line end. Slashes inside repository paths such as `tk1/…` are literal.
- x positions are in bp from the left page edge. The 6.5 in tier runs from 72 to 540 bp.

---

## 1. Verdict

| Item | Result |
|---|---|
| Pre-gates | G1, G3–G7 and G10 pass; **G2 fails**. G8 and G9 were not run by this seat. |
| Blocking defects | **5 open**: D001, D003 and D004 (D-OVERLAP), D002 (D-GATE), D005 (D-CITE) |
| A1 Typography and typesetting (owned) | **7.0** |
| A2 Layout, hierarchy and whitespace (owned) | **7.4** |
| A3 Figures and data graphics (owned) | **0.0** under the §7 "0" anchor while D001–D004 are open; **8.5** once they close |
| A4 / A5 / A6 / A8 (provisional) | 9.0 / 9.0 / 8.6 / 8.8 |
| A7 (placeholder) | **0.0** under the §8 hard rule while D005 is open; 9.0 otherwise |
| Overall | weighted **6.28**, cap **0.5**, reported **0.5** |
| Tracking, with D001–D005 closed | weighted 8.455, cap 7.5, reported 7.5 |
| Converged (§4) | **No.** All four conditions fail (§8). |
| A1–A3 convergence (≥ 9.5, 0 blockers) | **Not met.** A1 and A2 have no blocker in their territory but score 7.0 and 7.4. A3 has four open blockers. |

No axis reaches 9.5, so no "what would make it 10" justification is owed. Each owned axis still lists what would take it to 10 (§4–§6, and `to_reach_10` in §12).

---

## 2. Pre-gates (independently re-run)

| Gate | Result | Evidence |
|---|---|---|
| G1 Build | **PASS** (log only) | `main.log` has 1,682 lines. The §6 patterns, matched line by line, give: `^!` 0, `Warning` 0, `Overfull \\[hv]box` 0, `Underfull \\[hv]box` 0, `Missing character` 0. "undefined" and "multiply" also have 0 hits. Case-insensitive "warning" has 1 hit, the infwarerr package banner (log:769). "Rerun" has 1 hit, the rerunfilecheck banner (log:1264), and log:1679 reads "File \`main.out' has not changed". "not found" has 1 hit, pdftexcmds' `\pdfdraftmode not found` (log:775), which is not a `tk_series` font line. Neither the sty nor the paper sets `\hfuzz`, `\hbadness` or `\vbadness` (sty:74 is a comment). Not observed, because nothing was rebuilt: the exit code and any console `warning:` line. |
| G2 Figures | **FAIL** | Fig. 5 (inline TikZ, p30) draws from x = 71.09 to 540.77 bp (469.68 bp). On path geometry that is 0.91 bp past the tier on the left and 0.77 bp on the right. Counting stroke half-widths, the ink is ≈1.11 bp over on each side (D001, D002). The four `\tkwidegraphic` PDFs are 468 bp wide at native size (hero 6.5 × 3.25 in). The PNG mirrors are 600 dpi RGB with no alpha. There is no JPEG and no `scale=` or `height=`. |
| G3 Paths | **PASS** | The exact §6 regex finds 0 hits in 23 source, sidecar, bib and bbl files, 0 in the metadata of the 6 PDFs (`main.pdf` and the 5 figure PDFs), and 0 in `main.pdf` text. |
| G4 Lexicon | **PASS** | All 40 §10 terms (35 banned, 5 leakage), case-insensitive and whole word: 0 hits in 20 source files, comments included. 0 hits in `main.pdf` text, both as extracted and with line-end hyphens rejoined. |
| G5 Palette | **PASS** | The tex uses 8 of the 14 `tk` tokens plus the tint `tkcobalt!8!tkpaper`. There is no `\definecolor`, `\colorlet`, RGB or HTML colour. `6366F1`, `8B5CF6` and `FBF9F5` are absent. All five figure PDFs have Creator `tk_plot_style 1.0 (Total Kinematics Technical Series)`. |
| G6 Honesty | **PASS** | `tkhonesty` with `\tkhardwarestatement[monograph]` is at main.tex:44–46, on p2 before §1. The paper has no plates, so the plate-caption and sidecar clauses do not apply. |
| G7 Cross-references | **PASS** | 5 figure, 17 table and 4 invariant labels, each cited at least once; 0 `\tkplaceholder`. Hygiene only: `\label{sec:ethics_repro}` after a `\section*` (07:68) resolves to "7.3" and is never referenced. |
| G8 Style audit | not run | No verdict from this seat. In §12, `pass: false` here means "not run", not "failed". |
| G9 Bibliography | not run | No verdict. Observed: the 67 cited keys match the 67 bibitems. All 67 resolve in the master bibliography (255 entries), both before and after its 04:56:27 change (§11). |
| G10 Fonts | **PASS** | `\tkfontreport` (T17, p49) lists Libertinus Serif, Libertinus Serif Display, Inter, Inconsolata and Libertinus Math, and the log has no `tk_series Info: … not found` line. The embedded fonts agree: Libertinus Serif Regular, Italic and Semibold; Libertinus Serif Display (pp. 1, 49); Libertinus Math; Inconsolata Regular (33 pages) and Bold (p47); Inter subsets in the figures (pp. 4, 14, 20, 25); Inter Regular and SemiBold in Fig. 5 and T17 (pp. 30, 49). One extra face, STIXGeneral-Regular on p14 from Fig. 2's mathtext fallback, is scored under A1, not here. |

**Other checks from the brief.**
- **Double periods:** 0 in `main.pdf` text.
- **Faux-italic mono:** none.
  - The sty sets `AutoFakeSlant=0.15` for the mono face (sty:298).
  - The PDF has 0 skewed text matrices and 0 non-zero text render modes.
  - Where mono sits in italic text (05:134), it is wrapped in `\textup`.
- **Callouts:** 1 `tkhonesty` box (p2) and 4 `tkinvariant` boxes (pp. 15–18), one per page and none nested. Their spacing is even. Because the boxes do not break, they leave pp. 15 and 17 short (A2).
- **Float order:** figures and tables appear in monotonic order. The float pages (pp. 21, 25, 44) are never adjacent, so no two-page stretch lacks running text.
- **Equations:** Eqs 1–8 fall on pp. 9, 10, 10, 10, 11, 12, 12 and 33. All sit inside the measure; none needed breaking.
- **Tables:** all 17 fit the measure, with booktabs rules and no vertical rules. Head-style drift is scored under A1.
- **Colour:** in greyscale and deuteranopia renders of pp. 4, 14, 20, 25 and 30, no series relies on hue alone.

---

## 3. Blocking defects (all open, all filed by opus)

| ID | Class | Where | Page | Defect | Fix |
|---|---|---|---|---|---|
| D001 | D-OVERLAP | `sections/06_multi_family_paperorchestra.tex:119`; lock-card style 06:58–60; comment 06:118 | 30 | **What:** Fig. 5 draws from x = 71.09 to 540.77 bp, past the 72–540 bp tier by 0.91 bp left and 0.77 bp right. Counting stroke half-widths (0.2 pt band outline, 0.35 pt lock-card rule), the ink is ≈1.11 bp over on each side. **Cause:** the lock card is anchored west at 5.26 in with text width 1.12 in, inner sep 5 pt and a 0.7 pt rule, so it ends at ≈6.53 in, not the 6.50 in the comment at 06:118 claims. | Lock-card text width ≤ 1.08 in (1.09 in still leaves the strokes ≈0.04 bp over each edge). Correct the comment and re-measure. |
| D002 | D-GATE | `sections/06_multi_family_paperorchestra.tex:119` | 30 | G2 fails because Fig. 5 is not placed at 6.5 in (D001). | Closes with D001. |
| D003 | D-OVERLAP | `sections/06_multi_family_paperorchestra.tex:133–134`; band rule 06:63–64 | 30 | **What:** the right-edge rule of the Reasoning-lane band (x = 4.96 in, 0.4 pt `tkhair`, page x ≈ 428.2 bp) runs through the "defects closed" label. **Geometry:** the label sits on the `w4.east` → `lock.west` arrow (`midway, above=2pt`). It is ≈24.6 bp wide in a 28.2 bp gap (`w4.east` ≈ 422.0 bp, `lock.west` ≈ 450.2 bp) and starts 1.8 bp from the Wave 4 card, so it cannot clear the rule on either side. Confirmed at 600 dpi. | Delete the label, since the lock card's "all gates pass" and the caption already say it. Or move it out of the gap, for example above the lock card. |
| D004 | D-OVERLAP | `figures/fig2_rpm.py:110–115` | 14 | **What:** in panel (a), the leader of the "f_L = 0.65–0.85 (100 RPM)" annotation, from xytext (5.0, 55.5) to xy (39.0, 53.5), crosses the 120 RPM and 100 RPM curves. **Basis:** filed under the "leaders crossing" clause of §5. If the panel reads that clause as leader-on-leader only, withdraw it to an A3 minor (−0.2). | Set the label in the wedge between the "100 RPM" and "60 RPM" labels with no leader, or reroute the leader clear of every curve. |
| D005 | D-CITE | `main.bbl:75` (`dietz2015integer`) | 37 | **What:** reference [8], cited once (01:15, for UndefinedBehaviorSanitizer), prints DOI 10.1145/2810103 and the matching doi.org URL (main.bbl:75–76). That DOI resolves to the ACM CCS '15 proceedings volume, a different work. Dietz et al., "Understanding Integer Overflow in C/C++", TOSEM 25(1), Article 2, is 10.1145/2743019. §5 classes a DOI that leads to a different work as D-CITE. **How found:** this seat's end-of-review pin check. The shared `../../_design_system/master_references.bib` changed at 04:56:27, after the build, and its entry (line 945) now carries the correct DOI. Both DOIs were checked independently. | Rebuild. This seat marks D005 fixed when p37 prints 10.1145/2743019. |

---

## 4. A1 Typography and typesetting: 7.0 (owned)

| # | Deduction | Pages | Where | Finding |
|---|---|---|---|---|
| 1 | 0.7 | 2, 5, 11, 12, 23, 28, 29, 34, 35, 36 | Run of 5 at 01:20 (p2); run of 4 at 06:39 (p29); runs of 3 at 02:18, 03:114–115, 03:181, 05:102–105, 06:9, 07:37, 07:51, 07:74–75 | More than two consecutive hyphenated line ends, on 10 pages. |
| 2 | 0.4 | 36–37 | 07:80; macro at sty:468 | `\tkpath` is a `\DeclareUrlCommand` and drops spaces. The commands print as "ps (-eorss,pcpu,comm)" and "sysctl (-nvm.loadavgvm.swapusage)", and the first breaks across the page turn. The same command is set correctly with `\texttt` on pp. 8 and 45 ("ps -eo rss"). |
| 3 | 0.3 | 46–47 | 08:137–159 | The event key is set at 9 pt on the 15 pt body leading, because the `\footnotesize` group closes at 08:159 before the paragraph ends. About 17 lines. |
| 4 | 0.3 | 10, 12, 13, 45, 47; Figs 1, 3 | 03:91, 08:51; 03:20–22, 07:79; 08:81–82, 08:163; 03:182; 03:162; `figures/fig1_hero.py:152`; `figures/fig3_host.py:201–211` | Number formatting drifts. "2,426.5" (03:91, 08:51) against "2426.5 MiB" (00:25, 03:37, 03:90, 05:22). "1,024" and "1,453" against "≥2500 B" and "≥7200 s". "15,000" (03:182) against "6000" and "10 000" in one T2 row (03:162). Figure percentages have no thin space. |
| 5 | 0.2 | 16, 18, 22, 29, 35, 47, 48 | 07:51; 04:97, 04:100; 04:50, 04:52; 05:95; 06:26, 06:40; 07:44, 08:189; 08:155; 08:224 | **Hyphens inside mono identifiers**, from `\-` in `\texttt`: "PYTHON-/DONTWRITEBYTECODE=1" and "NSApplicationActivation-/PolicyProhibited" (p35); "PYTHONDONTWRITE-/BYTECODE" and "ActivationPolicy-/Prohibited" in T3 (p18). **Ambiguous path breaks** at existing hyphens or underscores: "hand1/firmware-/app" and "pytest_/configure()" (04:50); "install_macos_/background_tk()" (04:52); "tk1/power-bom-docs-/blind" (05:95); "master_/references.bib" (06:26 in T10, and 06:40); "xfail(strict=/True)" (07:44, 08:189); "tk1/control-/skills" (08:155); "tk1/power-/bom-docs" (08:224). |
| 6 | 0.2 | 28, 29, 30, 31, 35, 36, 37 | 06:9; 06:136; 07:79; 06:39; 07:51; 07:82; 06:146 | Proper names and reference words hyphenated: "Pa-/perOrchestra" (06:9); "Paper-/Orchestra" (06:136, the Fig. 5 caption, and 07:79); "Na-/ture" and "(Sec-/tion 5.3)" (06:39); "ma-/cOS" (07:51); "Ap-/pendix E" (07:82); "Car-/bon" on two consecutive lines (06:146). |
| 7 | 0.2 | 26, 34, 35, 36, 37, 40, 44, 47 | 05:207, 05:212; 07:25; 07:50; 07:62; 07:82; 08:13; 08:163 | Runts: "confound-/ing." (05:207) and "bud-/get:" (05:212) on p26; a lone "and" closing list item 3 (07:25, p34); "pol-/icy)." (07:50); "au-/thoring." (07:62); "pendix E." (07:82); the captions "Pa-/per 03." (08:13, T12) and "cor-/pus." (08:163, T15); reference [40] ending in a lone "URL" at the foot of p40. |
| 8 | 0.2 | 4, 6, 7, 10, 12, 13, 14, 17, 18, 19, 26, 27, 29–35, 45 | (page level) | Visibly loose lines on 20 pages; tight lines on pp. 26 and 31. |
| 9 | 0.2 | 14 | `figures/fig2_rpm.py:98, 100, 105, 148, 149, 151` | Substituted glyphs: mathtext falls back to STIXGeneral-Regular for the star in L* and for the floor brackets. This contradicts "zero silent fallback" (08:232, 08:236). |
| 10 | 0.1 | 2, 6, 11, 13, 20, 22, 28, 31, 46 | 01:17; 03:115; 03:188; 05:11; 06:9; 08:140; 02:45; 05:84; 06:148 | **Compounds broken after the number:** "15-/minute", "~130-/process", "20-/turn", "38-/minute", "16-/monograph", "60-/minute". **Ranges broken at the en dash:** "1.0–/2.87", "1.75–/1.76", "45–/80", "≤4–/6". |
| 11 | 0.1 | 32, 33 | 06:176; 06:192 | Inline stacked scripts open the leading to 16.4 bp against the 15 bp grid (p32, paragraph 2; p33, top). |
| 12 | 0.1 | 27, 45, 47, 49 | 08:63; 08:168; 05:227, 05:233–235; T17 (sty-owned) | **Table heads:** the T13 note marker sits on a subscripted symbol and reads as "P₁ᵃ". T15 heads are vertically centred against a two-line makecell, while T9 and T14 put units on a second head row. T17 heads are grey letterspaced small caps, unlike every other table. **Units:** T9 uses "min" for both minute and minimum. |
| | **3.0** | | | **A1 = 10 − 3.0 = 7.0** |

**Anchor check.** The §7 A1 anchors put "recurring dash or unit errors" at 8 and "default-LaTeX look, fallback faces, manual spacing hacks" at 5.
- **What holds it above 5:** the body faces are the intended ones, apart from one figure's mathtext glyphs. Ranges take en dashes. Units in running text are upright with thin spaces. Tables use booktabs only, and no role is shrunk with `\fontsize`.
- **What holds it below 8:** line-breaking faults recur on more than ten pages, one macro corrupts printed commands, and number grouping is inconsistent.

**To reach 10.**
- Rewrite the 10 hyphen runs and the runts.
- Add `\hyphenation` exceptions (or `\mbox`) for PaperOrchestra, macOS, Carbon and Nature, and use ties or `\nobreakdash` for number–hyphen compounds and ranges.
- Use `\allowbreak` after "/" instead of `\-` inside identifiers, and `\texttt` for the 07:80 commands.
- Apply one number-grouping rule across text, tables and figures.
- End the event-key paragraph inside its group.
- Use Inter-safe glyphs in Fig. 2.
- Flatten the stacked scripts at 06:176 and 06:192.
- Set the T9, T13, T15 and T17 heads in the house style.

**Weakest section:** `sections/07_limitations_and_conclusion.tex`. It has the `\tkpath` corruption, three hyphen runs (07:37, 07:51, 07:74–75), the mono hyphens and four runts (07:25, 07:50, 07:62, 07:82).

---

## 5. A2 Layout, hierarchy and whitespace: 7.4 (owned)

| # | Deduction | Pages | Where | Finding |
|---|---|---|---|---|
| 1 | 0.6 | 43 | 08:7, 08:11, 08:44 | **The hole:** p43 ends at y = 383.6 bp in a text block that runs to 701.4 bp, leaving ≈318 bp (52%) empty. **Cause:** `\suppressfloats[t]` (08:7) keeps T12 (float at 08:11) off the top of p43, and the `\FloatBarrier` at 08:44 then flushes it to a float page (p44). This breaks the paper's own v₂ criterion, "no blank-page holes" (06:181). |
| 2 | 0.4 | 45 → 47 | 08:161 (T15); first reference 08:82 | T15 lands two pages after its first reference. Its source follows the 34-row longtable and the event key. |
| 3 | 0.3 | 23 | 05:106 (float), 05:109 (label); first reference 05:149 (p24) | T7 lands a page before its first reference. |
| 4 | 0.3 | 13, 15, 17 | 04:34; 04:83, 04:87; 03:200 | Short pages. p15 ends ≈7.5 lines early because Invariant 2 (04:34) moves to p16. p17 ends ≈7 lines early because Invariant 4 (04:83) and T3 (04:87) move to p18. p13 ends ≈4 lines early at the `\FloatBarrier` (03:200). |
| 5 | 0.2 | 45 | 08:54 | T13 uses `[htbp]`; A2 allows `tbp` only. |
| 6 | 0.2 | 46–47 | 08:137–159; T14 at 08:84–136 | The event key is detached from T14, and T15 at the top of p47 splits it across two pages. |
| 7 | 0.2 | 48–49 | 08:241; T17 at 08:234–239; code at 08:243–249 | The lead-in ending "(Invariant 1):" closes p48. T17 then takes the top of p49, above the code block that the lead-in introduces. |
| 8 | 0.2 | — | 08:7; main.tex:56, 60; 03:200; 08:44, 78, 185, 229; 00:32; 08:250; 08:194 | Float and spacing overrides: `\suppressfloats[t]`; seven `\FloatBarrier` commands, two of which cause the p13 and p43 gaps; `\smallskip` at 00:32 and 08:250; `\setlength{\tabcolsep}{4pt}` for T16. |
| 9 | 0.1 | 33 | 07:11 → 07:13 | Stacked headings: subsection 7.1 is followed directly by a run-in `\paragraph` heading, with no text between. |
| 10 | 0.1 | 30 | 06:139 (`fig:paperorchestra_pipeline`) | Fig. 5 uses the 6.5 in tier without a listed need. It is not the hero, a filmstrip, a figure of three or more panels, or a plate. |
| | **2.6** | | | **A2 = 10 − 2.6 = 7.4** |

**Noted without deduction.**
- The float pages p21 (T5, T6) and p25 (Fig. 4) are vertically centred (content tops at 111 and 148 bp). This is LaTeX's float-page default.
- T16's long first-column entries have no hanging indent.

**Anchor check.** The 9 anchor allows "one float a page late; one crowded page". The 8 anchor is "several displaced floats". This build has two displaced floats (T7 a page early, T15 two pages late), a float (T17) that separates a lead-in from its code, a half-empty page and three short pages, so it sits below 8.
- **Not near 5:** there are no text walls and no float pile-ups. Hierarchy stays within three levels. Callouts are rationed. The margins are empty.

**To reach 10.**
- Put every float on its first-mention page or the next, with no barriers:
  - move the T15 source to just after 08:82, and the T7 source after the paragraph holding 05:149;
  - use `[tbp]` for T13;
  - remove `\suppressfloats[t]` and the barriers at 08:44 and 03:200.
- Edit around Invariants 2 and 4 so that pp. 15 and 17 fill.
- Make the event key a T14 table note.
- Keep the 08:241 lead-in together with its code.
- Put a sentence between 7.1 and its first `\paragraph`.
- Redraw Fig. 5 for 4.6 in, or justify the wide tier.

**Weakest section:** `sections/08_appendices.tex`. It holds the p43 hole, T13, T15, the event key and the p48/p49 split.

---

## 6. A3 Figures and data graphics: 0.0, tracking 8.5 (owned)

**Score basis.** §7's general "0" anchor ("a blocking defect in this axis's territory") applies while D001–D004 are open (§3), so A3's findings carry no numeric deduction in §12. The tracking score, 8.5 = 10 − 1.5, is what A3 becomes once the blockers close, if nothing else changes.

| Tracking minor | Deduction | Page | Where | Finding |
|---|---|---|---|---|
| Fig. 1 medium | 0.3 | 4 | `figures/fig1_hero.py` | Fig. 1 is a schematic drawn in matplotlib. A3 says diagrams are TikZ in the house styles. |
| Captions | 0.3 | 4, 20, 25, 44 | 01:35; 05:21; 05:160; 08:13 | Figs 1, 3 and 4 have captions of 118–124 words. Fig. 4's (a)–(c) clauses restate the axis labels. T12's caption describes the table instead of stating a takeaway. |
| Fig. 4b legend | 0.2 | 25 | `figures/fig4_campaign.py:253` | A mini-legend ("Opus", "Carbon tails ≥ 2 h") where two direct labels would do. |
| Fig. 3 labels | 0.2 | 20 | `figures/fig3_host.py` | Fig. 3a: the orange squares and an offset dot carry no label, and the ticks read "1,000" while the data label reads "2426.5". Fig. 3c: the "P4 · 34%" label ends ≈16 bp short of its marker (≈18 bp to the marker centre). |
| Wave 4 card | 0.2 | 30 | 06:105–107 | The Fig. 5 Wave 4 card mixes serif maths into sans text, abbreviates "non-inc." and sets subscripts at ≈5 pt. |
| Fig. 3b unit | 0.1 | 20 | `figures/fig3_host.py:141` | A load average is labelled "(count)", but it is a time-decayed mean, not a count. |
| % spacing | 0.1 | 4, 20 | `figures/fig1_hero.py:152`; `figures/fig3_host.py:201–211` | Figure percentages have no thin space ("reserve 25%"). |
| Lane notation | 0.1 | 4, 14 | `figures/fig2_rpm.py:99` | Lanes are italic L_R in Figs 1–2 but script 𝓛 in the text and in Fig. 5. |
| | **1.5** | | | **Tracking A3 = 8.5** |

**Checked and passed.**
- **Greyscale and deuteranopia:** renders of all five figure pages show no hue-only encoding. Every series also differs by marker, dash pattern or a direct label.
- **Provenance:** all data graphics come from `tk_plot_style` (G5 Creator).
- **Fig. 4c:** the printed medians (21.60, 32.00, 36.47 and 18.83 min) match T9 (05:229–235) and the text (05:214–216). Its labels clear the curves by at least 1.6 pt.
- **Close checks:** the 300–600 dpi re-renders of pp. 4, 14, 20, 25 and 30 confirm D003 and D004 and show no other collision. D001 is a measurement (§3), not a visible collision.

**Anchor check (tracking).** The score sits between the 9 anchor ("minor label spacing; one legend that could be direct labels"), which matches Fig. 3c and Fig. 4b, and the 8 anchor ("figures styled inconsistently"). The matplotlib schematic next to a TikZ schematic, and the two lane notations, are the inconsistency.

**To reach 10.**
- Close D001–D004 first:
  - lock-card text width ≤ 1.08 in;
  - delete the "defects closed" label or move it above the lock card;
  - direct-label the f_L wedge with no leader.
- Then:
  - redraw Fig. 1 in TikZ and direct-label Fig. 4b;
  - cut captions to a takeaway plus one method sentence, with no axis restatement;
  - label or drop the Fig. 3a markers, move "P4 · 34%" to its point and use one number format;
  - drop "(count)" from Fig. 3b and put a thin space before % in figure labels;
  - use script 𝓛 for lanes in Figs 1–2;
  - use words instead of serif maths in the Wave 4 card.

**Weakest section:** `sections/06_multi_family_paperorchestra.tex`. Fig. 5 carries three of the four A3 blockers.

---

## 7. Provisional reads: A4, A5, A6, A8, and the A7 placeholder

| Axis (owner) | Score | Deduction | Where | Finding |
|---|---|---|---|---|
| A4 (Neon) | 9.0 | 0.5 | 07:64–66, p36 | "Four controlled follow-up studies" is enumerated only as First and Second, each bundling two studies. |
| | | 0.5 | — | Held back until Neon runs its A4 checklist. Limitations do come before the conclusion, as required. |
| A5 (Neon) | 9.0 | 0.4 | 07:33, p34 | One running-text sentence exceeds 45 words. **Context:** a regex count over sections 00–07 found 357 sentences (mean 22.6 words) and 9 over 45 words. Eight of the nine are list items, which the A5 guide exempts: 01:48, 01:49, 05:83, 05:87, 06:36, 06:39 (the longest, 72 words), 06:40 and 07:52. |
| | | 0.4 | 08:48, p45; 03:21, 08:232 | The work calls itself both "this paper" and "this monograph". |
| | | 0.2 | 06:106, p30 | The clipped abbreviation "non-inc." appears in the Fig. 5 Wave 4 card. |
| A6 (Carbon) | 8.6 | 0.5 | 07:80, p36 | `\tkpath` corrupts the reproducibility commands, which do not run as printed. |
| | | 0.4 | 06:181, p32 | The build breaks the paper's own v₂ criterion ("`[tbp]` placement on or immediately after the citing page, no blank-page holes"): T7 is early, T15 is late, T13 is `[htbp]` and p43 is 52% empty. |
| | | 0.3 | 08:232, 08:236, p48 | **Claim:** "zero silent fallback substitutions". **Conflict:** `main.pdf` embeds STIXGeneral-Regular on p14 through Fig. 2's mathtext. Opus reads the claim as scoped to XeTeX's font resolution and files no D-FACT; Carbon should decide. |
| | | 0.2 | `figures/figure_manifest.json:442–468` | A standalone Fig. 5 mirror (`figures/fig5_pipeline.py`, `figures/fig_paperorchestra_pipeline.pdf` and `.png`) is disclosed but can drift from the inline TikZ that `main.pdf` actually uses. |
| A7 (Carbon) | 0.0 placeholder | — | `main.bbl:75`, p37 | **Score:** set by the §8 hard rule while D005 is open. Without D005 this seat's placeholder would be 9.0, and Carbon's Citation-F1 replaces both. **Typesetting slips** (no further deduction, since A7 is formula-scored): [8] "25/(1)" and [9] "10/(1)" break between volume and number (p37); [40] ends in a lone "URL" (p40); [47] (p41), [56] and [60] (p42) are lowercase after "?"; [65] has a lowercased title (p43); 19 self-citations repeat one boilerplate note. **Metadata slips:** [50] is set as an arXiv preprint although the work appeared at ICML 2025 (PMLR 267), and [56] lacks its PMLR volume, pages and URL. The shared bib now fixes both, so a rebuild picks them up. |
| A8 (Reviewer-2) | 8.8 | 0.7 | 04:84, p18 (`inv:shedding`) | Invariant 4 assigns Green at W_LLM ≤ 80, Yellow at [85, 100] and Red at ≈130 or any HTTP 429. That leaves (80, 85) and (100, ≈130) with no rule. |
| | | 0.5 | 07:13–14, p33 | The Red threshold rests on a single observed HTTP 429 cliff at 130 agents. The paper discloses this and the single-host scope, but the claim still has one observation behind it. |

---

## 8. Overall and convergence

**Reviewed build.**

    weighted = 0.10×7.0 + 0.10×7.4 + 0.15×0.0 + 0.10×9.0 + 0.10×9.0 + 0.20×8.6 + 0.10×0.0 + 0.15×8.8
             = 0.70 + 0.74 + 0.00 + 0.90 + 0.90 + 1.72 + 0.00 + 1.32 = 6.28
    cap      = min(score) + 0.5 = 0.0 + 0.5 = 0.5
    overall  = min(6.28, 0.5) = 0.5

**Tracking**, with D001–D005 closed and nothing else changed (A3 8.5, A7 9.0):

    weighted = 0.70 + 0.74 + 1.275 + 0.90 + 0.90 + 1.72 + 0.90 + 1.32 = 8.455
    cap      = 7.0 (A1) + 0.5 = 7.5
    overall  = 7.5

| §4 condition | Holds? | Why |
|---|---|---|
| 1. Every pre-gate passes | No | G2 fails; G8 and G9 not run by this seat. |
| 2. No blocking defect open | No | D001–D005 are open. |
| 3. Every axis ≥ 9.0 | No | A1 7.0, A2 7.4, A3 0.0, A6 8.6, A7 0.0, A8 8.8 |
| 4. Overall ≥ 9.5 | No | 0.5 |

**Converged: false.**

**A1–A3 against the seat bar (≥ 9.5 with 0 blockers): not met.**
- A1 (7.0) and A2 (7.4) have no open blocker in their territory but are 2.5 and 2.1 below the bar.
- A3 has four open blockers.

---

## 9. Fix plan, by payoff

1. **D003** (06:133–134): delete the "defects closed" label, or move it above the lock card.
2. **D001 and D002** (06:58–60, 06:118–119): set the lock-card text width ≤ 1.08 in, correct the comment, and re-measure the drawn extent, strokes included, against 72–540 bp.
3. **D004 and the STIX glyphs** (`figures/fig2_rpm.py:98–151`):
   - direct-label the f_L wedge with no leader;
   - replace the mathtext star and floor glyphs with Inter-safe text;
   - regenerate Fig. 2.
4. **Rebuild.** This closes D005 and refreshes [50] and [56] from the shared bib.

   Closing items 1–4 lifts the reported overall from 0.5 to 7.5. After that the cap is A1 + 0.5, so A1 and A2 work moves the score most.
5. **07:80:** set the commands with `\texttt`, as on pp. 8 and 45.
6. **Hyphenation:**
   - add `\hyphenation{PaperOrchestra macOS Carbon Nature}` or `\mbox`;
   - use ties or `\nobreakdash` for number–hyphen compounds and ranges;
   - use `\allowbreak` after "/" instead of `\-` inside identifiers;
   - reword the ten runs and the runts.
7. **Floats:**
   - move T15 to just after 08:82, and T7 after the paragraph holding 05:149;
   - use `[tbp]` for T13;
   - remove `\suppressfloats[t]` (08:7) and the barriers at 08:44 and 03:200;
   - make the event key a T14 table note;
   - keep the 08:241 lead-in with its code;
   - add a sentence between 7.1 and its first `\paragraph`;
   - edit around Invariants 2 and 4 so that pp. 15 and 17 fill.
8. **Typesetting residue:**
   - adopt one number-grouping rule, for example siunitx's default, which leaves four-digit numbers ungrouped and groups five or more with a thin space;
   - end the event-key paragraph inside its `\footnotesize` group;
   - flatten the stacked scripts at 06:176 and 06:192;
   - set the T9, T13, T15 and T17 heads in the house style.
9. **Captions** (01:35, 05:21, 05:160, 08:13): lead with the takeaway, add one method sentence, and drop the axis restatement.
10. **Figures:**
    - Fig. 1 in TikZ;
    - direct labels for Fig. 4b;
    - Fig. 3a markers labelled or dropped, "P4 · 34%" at its point, and one number format;
    - no "(count)" in Fig. 3b;
    - a thin space before % in figure labels;
    - script 𝓛 for lanes in Figs 1–2;
    - words instead of serif maths in the Wave 4 card.
11. **A8:** state the rule for (80, 85) and (100, ≈130) in Invariant 4 (04:84).
12. **A4 and A5:** enumerate four studies or say two (07:64–66); pick "monograph" or "paper"; split 07:33; expand "non-inc.".
13. **A6:** scope "zero silent fallback" (08:232, 08:236) to XeTeX's font resolution, or remove the STIX glyphs (item 3 does the latter).

---

## 10. Page log (all 49 pages read)

| p | Contents and findings |
|---|---|
| 1 | Title page and abstract. Clean. |
| 2 | Honesty box (G6) before §1; §1 begins. Hyphen run of 5 (01:20); "15-/minute" (01:17). |
| 3 | Clean. |
| 4 | Fig. 1 (6.5 in tier): schematic drawn in matplotlib; long caption (01:35); "reserve 25%" without a thin space; italic L for lanes. Loose lines. Greyscale and deuteranopia renders legible. |
| 5 | §2 begins. Run of 3 (02:18). |
| 6 | "1.0–/2.87" (02:45). Loose lines. |
| 7 | §3 begins. Loose lines. |
| 8 | §3.1. "ps -eo rss" set correctly in `\texttt`. "1,024" and "1,453" (03:20–22). |
| 9 | T1, Eq. 1, §3.2. Clean. |
| 10 | Eqs 2–4. "2,426.5" (03:91). Loose lines. |
| 11 | §3.3, Eq. 5. Run of 3 (03:114–115); "~130-/process" (03:115). |
| 12 | Eqs 6–7. Run of 3 (03:181); "15,000" (03:182). Loose lines. |
| 13 | T2, with "6000" and "10 000" in one row (03:162). "20-/turn" (03:188). The page ends ≈4 lines short at the `\FloatBarrier` (03:200). Loose lines. |
| 14 | §4, §4.1. Fig. 2: D004 leader, STIXGeneral glyphs, italic L. Loose lines. |
| 15 | Invariant 1; §4.2. The page ends ≈7.5 lines short because Invariant 2 (04:34) moves on. |
| 16 | Invariant 2; §4.3. Path breaks at 04:50 and 04:52. |
| 17 | Invariant 3; §4.4. The page ends ≈7 lines short because Invariant 4 (04:83) and T3 (04:87) move on. Loose lines. |
| 18 | Invariant 4, with the A8 band gaps (04:84). T3, with hyphens inside mono identifiers (04:97, 04:100). §4.5. Loose lines. |
| 19 | T4; §5 begins. Loose lines. |
| 20 | Fig. 3; §5.1. Caption (05:21); "38-/minute" (05:11); the Fig. 3 label minors (§6). |
| 21 | Float page with T5 and T6, vertically centred (no deduction). |
| 22 | §5.2. "1.75–/1.76" and "45–/80" (05:84); "tk1/power-bom-docs-/blind" (05:95). |
| 23 | T7, a page before its first reference. Run of 3 (05:102–105). |
| 24 | T8; §5.3; first reference to T7 (05:149). Otherwise clean. |
| 25 | Float page with Fig. 4, vertically centred. 4b mini-legend; the caption restates the axes (05:160); 4c medians match T9. |
| 26 | §5.4. Runts at 05:207 and 05:212. Loose and tight lines. |
| 27 | T9, with "min" for both minute and minimum; §5.5. Loose lines. |
| 28 | §6, §6.1. Run of 3 (06:9), with "Pa-/perOrchestra" and "16-/monograph". |
| 29 | T10. Run of 4 (06:39); "master_/references.bib" (06:26, 06:40). Loose lines. |
| 30 | Fig. 5: D001, D002, D003; the Wave 4 card; "Paper-/Orchestra" in the caption (06:136). §6.2. Loose lines. |
| 31 | T11. "Car-/bon" on two consecutive lines (06:146); "≤4–/6" (06:148). Loose and tight lines. |
| 32 | §6.3. Leading opens to 16.4 bp (06:176). The "Let" display sets cleanly. Loose lines. |
| 33 | Eq. 8; 16.4 bp leading at the top (06:192). §7, then §7.1 stacked on a run-in heading (07:11 → 07:13). Loose lines. |
| 34 | Run of 3 (07:37); a lone "and" closes list item 3 (07:25); long sentence (07:33). Loose lines. |
| 35 | §7.2. Run of 3 (07:51) with mono hyphens and "ma-/cOS"; "xfail(strict=/True)" (07:44); "pol-/icy)." (07:50). Loose lines. |
| 36 | Conclusion and Ethics. `\tkpath` breakage (07:80) running over the page turn. Run of 3 (07:74–75); "Paper-/Orchestra" (07:79); "au-/thoring." (07:62); "four studies" (07:64–66); unreferenced label (07:68). |
| 37 | Tail of the 07:80 commands ("sysctl (-nvm…"); "Ap-/pendix E" ending in the runt "pendix E." (07:82). References begin, [1]–[10]: [8] and [9] break between volume and number; D005 at [8]. |
| 38 | References [11]–[19]. Clean. |
| 39 | References [20]–[30]. Clean. |
| 40 | References [31]–[40]. [40] ends in a lone "URL". |
| 41 | References [41]–[50]. [47] lowercase after "?"; [50] venue slip. |
| 42 | References [51]–[63]. [56] and [60] lowercase after "?"; [56] lacks its PMLR data. |
| 43 | References [64]–[67], with [65]'s title lowercased; App. A begins. The page ends at y = 383.6 bp, 52% empty (08:7, 08:11, 08:44). |
| 44 | Float page with T12. Caption runt "Pa-/per 03." (08:13); the caption describes rather than states a takeaway. |
| 45 | T13 (`[htbp]`), whose marker reads "P₁ᵃ" (08:63). App. B and C. "2,426.5" (08:51); "≥2500 B" (08:81–82); "this paper" (08:48); first reference to T15 (08:82). Loose lines. |
| 46 | T14. The event key at 9/15 pt begins (08:137); "60-/minute" (08:140). |
| 47 | T15, two pages after its first reference, splitting the event key. App. D. Path break at 08:155; "xfail(strict=/True)" (08:189); "cor-/pus." and "≥7200 s" (08:163); makecell heads (08:168). |
| 48 | T16 (`\tabcolsep` 4 pt, 08:194); App. E. "tk1/power-/bom-docs" (08:224, intact at 08:223); "zero silent fallback" (08:232). The lead-in at 08:241 closes the page. |
| 49 | T17 sits above the code block it should follow (08:243–249); `\smallskip` (08:250). |

---

## 11. Pins and the shared-bibliography change

**Start-of-review pins** (sha256, taken at 03:42 before any reading, paths relative to the paper directory):

```
3e6736651c852f3344b440c0d8685acb97bfde7f7eaa0483ff6bcbf3eb62b7e6  main.tex
a7ba97305810a8bb6f517cc337822b6fce3d802e4e00c2d67189d89b77acc96a  sections/00_meta_and_abstract.tex
0eeecc7e5ae5b54be66a138867b7fd5dfafd25f2ed4fb2e75211141c31ae0547  sections/01_introduction.tex
21e0fb07090b708d8048ef617de1cf38e423a8978c67223d1c985566698d24c3  sections/02_related_work.tex
d5f4fea5a7421b868ac71781ce7d1b439c95a9f8fd00df4c363aa7448d14e366  sections/03_two_lane_capacity_model.tex
448ba0e12e837a46d1c8f77b5d9a461b9706c34b45a1653178cdfc7161584494  sections/04_workstation_invariants.tex
9b9a8aca43f494530f42192c7e12eb809e2fc8c2e93508c4ccdf138013346590  sections/05_empirical_scaling_evaluation.tex
d05172ec76dd51ab86b92d37eafdffa8e9a485b2f270f64639f85567c4efa43a  sections/06_multi_family_paperorchestra.tex
e009a5ba6b0e82c0792a217bfbc7eed664611bb32ecb4624f20c244b34b27290  sections/07_limitations_and_conclusion.tex
53284751db14b0276aaa2b126b943a6f6771b401bb7ac28d68158339147af480  sections/08_appendices.tex
acf85b3071925614fcd2b9d1e33ec79ff33095a0cf69f1a051bc9c8afa167319  main.pdf
d0122ef2e0f8523d73d2ebc75c8680b875ad9d85be90fb0781a2dbb4ae55ed16  main.log
a5b1e2ac35a4ce5fd3aa310e4eeb54818e3c8d8d0b262accac15b3f51808d1ec  figures/fig_campaign_latency_regimes.pdf
11551a8cd4895586d0321415500f0309f13c08882cba155370e5265ae32f4432  figures/fig_host_sweep_envelope.pdf
9d52c51da848a5b7b4a29326db1ac7d2acafeffef04d4d74347876af702ba011  figures/fig_paperorchestra_pipeline.pdf
a0335e2949e07fce977418f262803253ba2f9d4613f440ba84d35852dfbf0cae  figures/fig_rpm_littles_law_surface.pdf
a63eaac79c8d720263b89b902c5632d5c7d08df18dd36bf8ae7e2abf65a4c96e  figures/fig_two_lane_paperorchestra_hero.pdf
10d2d0776de810e104634fd683b4e2fe678f9f3264801a35852001a9656bb0fa  figures/fig_campaign_latency_regimes.png
378d8a0280420b5e740c63ea1c529bfd09fb6412ed116fdbcb6cf75d144a1b69  figures/fig_host_sweep_envelope.png
151e2d7dcf0908ea59976ad9d7fa99b2bbfbb84febcd1ec1904d2320a825b09b  figures/fig_paperorchestra_pipeline.png
9f528203f3ffa24c3e63976ef9572da763651a8a42d7afb359ddcd815d758090  figures/fig_rpm_littles_law_surface.png
98466dd6bc345cb39b34979108c2ce84ca508f4d52a42d9d8294650a68080ed2  figures/fig_two_lane_paperorchestra_hero.png
316a0e35c56c7bb251383c51d04fd28dcb9dc4c0081fe211db929c3c3ad22df3  figures/fig1_hero.py
fa7c55ceaa6c7af78a717f038c15f0a5cb3f70c3340a909d6ce41099145d37bb  figures/fig2_rpm.py
85afe68aa2a0fd1b59a201dd763465515445e1dddac0c3402a16f4cef4527bff  figures/fig3_host.py
0f64958e47a85d20d1003b3b89bdc9b227506373dc38e00aa22452ba1d87c9e8  figures/fig4_campaign.py
922131dec92457fa8dd66bc8ef97d3aae0eee29dd2600f3d4a2577031010aa16  figures/fig5_pipeline.py
1296ab469c74871de7a1426f541b8a4ed2e641013955ec00cf100646a96ee6f3  figures/gen_figures.py
8b913edd81f6e46366ef71a40a9101d091f772a93a1a70f0f77d89b799156301  figures/p03_common.py
d56144a5a22c200e5dcf0a2f05265d73a527927d956609181b3dad07f9cb88e4  figures/figure_manifest.json
0c677a3c05885b8aed73c6731f41892cd7435198d95a15dea10bc975c741e048  ../../_design_system/tk_series.sty
432756042f6b9efa1aef2089ab55c81802aa0e6eee09a4e0d1090a75b25d6950  ../../_design_system/master_references.bib
```

**Build intermediates** (taken at the end; both stamped 03:37:34):

```
9c1e2e402e41f14b9741ffae449c84861acea59d9b5b4e048ede045cc3d4696d  main.bbl
cd3720d18f924e82cbaccce1ab35238f2bed7bd2258f6d28fca370affa9bce53  main.aux
```

**End-of-review check** (`shasum -a 256 -c`, re-run at 05:13): 31 OK, 1 FAILED. The failure is `../../_design_system/master_references.bib`, modified 04:56:27 and now `88827b31116533e5a56e668ca1fadd032e4d7f877364002b8ec246c7a60f7dc4`. It still has 255 entries.

**Why the pass stands.**
- The change came after the 03:37:34 build.
- The other 31 pinned files (`main.pdf`, `main.log`, every source, figure and script, the manifest and the sty) are unchanged.
- `main.bbl` and `main.aux` still carry the build stamp, and the 49 page renders still carry their 03:37:35–03:37:37 timestamps.
- No reviewed artefact moved.

**Drift, `main.bbl` against the current bib.** 0 of the 67 cited keys are missing. Three typeset entries differ:

| Ref | Key | Typeset in the reviewed build | Current shared bib |
|---|---|---|---|
| [8], p37 | `dietz2015integer` | DOI and URL 10.1145/2810103 (ACM CCS '15 proceedings) | 10.1145/2743019 (TOSEM 25(1), Article 2): **D005** |
| [50], p41 | `kim2025correlated` | arXiv preprint 2506.07962 (the right work) | ICML 2025, PMLR 267, pp. 30038–30066 |
| [56], p42 | `smit2024mad` | no proceedings data | adds PMLR 235, pp. 45883–45905, and a URL |

**For the next pass.** A rebuild changes [8], [50] and [56], so pp. 41–43 will shift by a few lines. Re-measure the p43 hole and the reference line ends.

---

## 12. Scorecard fragment (§12 schema `tk-scorecard/1`)

**Omitted keys.** The fragment leaves out `pass`, `panel`, `citation_f1` and `objections`, which belong to the coordinator, Carbon and Reviewer-2 (see `notes`). It validates once merged.

**G8 and G9.** In `pregate`, `pass: false` for these two means "not run by this seat", not a failure.

**Local validation.**
- Against the §12 schema with only those four keys dropped from `required`: 0 errors.
- The weighted sum, cap and reported value recompute to 6.28, 0.5 and 0.5.
- No G3-pattern path appears in the fragment.

```json
{
  "schema": "tk-scorecard/1",
  "paper": "tk2026p03",
  "commit": "181f51da3daaa14862d1387014be26ce0ac126b4",
  "pregate": {
    "G1": {
      "pass": true,
      "detail": "Judged from main.log only; no rebuild, so console output and exit code were not observed. 1,682 lines: ^! 0, Warning 0, Overfull \\[hv]box 0, Underfull \\[hv]box 0, Missing character 0. 'Rerun' appears only in the rerunfilecheck banner (log:1264) and its Info 'main.out has not changed' (log:1679)."
    },
    "G2": {
      "pass": false,
      "detail": "Fig. 5 (inline TikZ, p30) draws from 71.09 to 540.77 bp (469.68 bp), past the 72-540 bp 6.5 in tier by 0.91 bp left and 0.77 bp right on path geometry, about 1.11 bp on each side once stroke half-widths count (lock card, sections/06_multi_family_paperorchestra.tex:58-60, 119). The four \\tkwidegraphic PDFs are 468 bp wide at native size (hero 6.5 x 3.25 in); PNG mirrors are 600 dpi RGB with no alpha; no JPEG; no scale= or height=."
    },
    "G3": {
      "pass": true,
      "detail": "Exact section 6 regex: 0 hits over 23 source, sidecar, bib and bbl files; 0 in the metadata of 6 PDFs; 0 in main.pdf text."
    },
    "G4": {
      "pass": true,
      "detail": "40 terms (35 banned + 5 leakage), case-insensitive whole word: 0 hits in 20 source files including comments; 0 in main.pdf text, flat and de-hyphenated."
    },
    "G5": {
      "pass": true,
      "detail": "The tex uses 8 of the 14 tk tokens plus tkcobalt!8!tkpaper; no \\definecolor, \\colorlet, RGB or HTML colours; 6366F1, 8B5CF6 and FBF9F5 absent from the tree; all 5 figure PDFs have Creator 'tk_plot_style 1.0 (Total Kinematics Technical Series)'."
    },
    "G6": {
      "pass": true,
      "detail": "tkhonesty with \\tkhardwarestatement[monograph] at main.tex:44-46 on p2, before section 1. No plates."
    },
    "G7": {
      "pass": true,
      "detail": "5 figure, 17 table and 4 invariant labels, each cited at least once; 0 \\tkplaceholder. Hygiene only: \\label{sec:ethics_repro} after \\section* (sections/07_limitations_and_conclusion.tex:68) resolves to '7.3' and is never referenced."
    },
    "G8": {
      "pass": false,
      "detail": "Not run by the Opus seat; no verdict (see notes)."
    },
    "G9": {
      "pass": false,
      "detail": "Not run by the Opus seat; no verdict (see notes). Observed: 67 cited keys match 67 bibitems; the master bibliography has 255 entries, and all 67 keys still resolve after the shared bib changed at 04:56:27."
    },
    "G10": {
      "pass": true,
      "detail": "\\tkfontreport (tab:font_report, p49) lists Libertinus Serif, Libertinus Serif Display, Inter, Inconsolata and Libertinus Math; no 'tk_series Info: ... not found' line. Separate A1 finding: STIXGeneral-Regular is embedded on p14 through Fig. 2's mathtext fallback."
    }
  },
  "axes": {
    "A1": {
      "owner": "opus",
      "score": 7.0,
      "findings": [
        {
          "where": {
            "file": "sections/01_introduction.tex",
            "line": 20,
            "page": 2
          },
          "note": "More than two consecutive hyphenated line ends on 10 pages: a run of 5 on p2 (01:20) and of 4 on p29 (06:39); runs of 3 on p5 (02:18), p11 (03:114-115), p12 (03:181), p23 (05:102-105), p28 (06:9), p34 (07:37), p35 (07:51) and p36 (07:74-75).",
          "deduction": 0.7
        },
        {
          "where": {
            "file": "sections/07_limitations_and_conclusion.tex",
            "line": 80,
            "page": 36
          },
          "note": "\\tkpath is a \\DeclareUrlCommand (tk_series.sty:468) and drops spaces. It prints 'ps (-eorss,pcpu,comm)' and 'sysctl (-nvm.loadavgvm.swapusage)', and the first command breaks across the p36/p37 page turn. The same command reads 'ps -eo rss' on p8 and p45, where it is set with \\texttt.",
          "deduction": 0.4
        },
        {
          "where": {
            "file": "sections/08_appendices.tex",
            "line": 137,
            "page": 46,
            "label": "tab:32h_timeline"
          },
          "note": "The event key (08:137-159) is set at 9 pt on the 15 pt body leading: the \\footnotesize group closes at 08:159, before the paragraph ends. About 17 lines on pp. 46-47.",
          "deduction": 0.3
        },
        {
          "where": {
            "file": "sections/03_two_lane_capacity_model.tex",
            "line": 91,
            "page": 10
          },
          "note": "Number formatting drifts: '2,426.5' (03:91 p10, 08:51 p45) vs '2426.5 MiB' (00:25, 03:37, 03:90, 05:22); '1,024' and '1,453' (03:20-22, 07:79) vs '>=2500 B' and '>=7200 s' (08:81-82, 08:163); '15,000' (03:182 p12) vs '6000' and '10 000' in one T2 row (03:162 p13); figure percentages without a thin space (figures/fig1_hero.py:152, figures/fig3_host.py:201-211).",
          "deduction": 0.3
        },
        {
          "where": {
            "file": "sections/07_limitations_and_conclusion.tex",
            "line": 51,
            "page": 35
          },
          "note": "Hyphens inside mono identifiers. The \\- in \\texttt gives 'PYTHON-/DONTWRITEBYTECODE=1' and 'NSApplicationActivation-/PolicyProhibited' (p35), and 'PYTHONDONTWRITE-/BYTECODE' and 'ActivationPolicy-/Prohibited' in T3 (04:97, 04:100, p18). Path breaks at existing hyphens or underscores read ambiguously: 'hand1/firmware-/app', 'pytest_/configure()' (04:50 p16), 'install_macos_/background_tk()' (04:52 p16), 'tk1/power-bom-docs-/blind' (05:95 p22), 'master_/references.bib' (06:26 in T10 and 06:40, p29), 'xfail(strict=/True)' (07:44 p35, 08:189 p47), 'tk1/control-/skills' (08:155 p47), 'tk1/power-/bom-docs' (08:224 p48).",
          "deduction": 0.2
        },
        {
          "where": {
            "file": "sections/06_multi_family_paperorchestra.tex",
            "line": 39,
            "page": 29
          },
          "note": "Proper names and reference words hyphenated: 'Pa-/perOrchestra' (06:9 p28); 'Paper-/Orchestra' (06:136 Fig. 5 caption p30, 07:79 p36); 'Na-/ture' and '(Sec-/tion 5.3)' (06:39 p29); 'ma-/cOS' (07:51 p35); 'Ap-/pendix E' (07:82 p37); 'Car-/bon' on two consecutive lines (06:146 p31).",
          "deduction": 0.2
        },
        {
          "where": {
            "file": "sections/05_empirical_scaling_evaluation.tex",
            "line": 207,
            "page": 26
          },
          "note": "Runts: 'confound-/ing.' (05:207) and 'bud-/get:' (05:212) on p26; a lone 'and' closing list item 3 (07:25 p34); 'pol-/icy).' (07:50 p35); 'au-/thoring.' (07:62 p36); 'pendix E.' (07:82 p37); captions 'Pa-/per 03.' (08:13, T12, p44) and 'cor-/pus.' (08:163, T15, p47); reference [40] ends in a lone 'URL' at the foot of p40.",
          "deduction": 0.2
        },
        {
          "where": {
            "page": 31
          },
          "note": "Visibly loose lines on 20 pages (pp. 4, 6, 7, 10, 12, 13, 14, 17, 18, 19, 26, 27, 29-35, 45); tight lines on p26 and p31.",
          "deduction": 0.2
        },
        {
          "where": {
            "file": "figures/fig2_rpm.py",
            "line": 105,
            "page": 14,
            "label": "fig:rpm_littles_law_surface"
          },
          "note": "Substituted glyphs: mathtext falls back to STIXGeneral-Regular for the star in L* and for the floor brackets (fig2_rpm.py:98, 100, 105, 148, 149, 151). This contradicts 'zero silent fallback' at 08:232 and 08:236.",
          "deduction": 0.2
        },
        {
          "where": {
            "file": "sections/01_introduction.tex",
            "line": 17,
            "page": 2
          },
          "note": "Number-hyphen compounds broken after the number: '15-/minute' (01:17 p2), '~130-/process' (03:115 p11), '20-/turn' (03:188 p13), '38-/minute' (05:11 p20), '16-/monograph' (06:9 p28), '60-/minute' (08:140 p46). Ranges broken at the en dash: '1.0-/2.87' (02:45 p6), '1.75-/1.76' and '45-/80' (05:84 p22), '<=4-/6' (06:148 p31).",
          "deduction": 0.1
        },
        {
          "where": {
            "file": "sections/06_multi_family_paperorchestra.tex",
            "line": 176,
            "page": 32
          },
          "note": "Inline stacked scripts open the leading to 16.4 bp against the 15 bp grid at 06:176 (p32, paragraph 2) and 06:192 (p33, top).",
          "deduction": 0.1
        },
        {
          "where": {
            "file": "sections/08_appendices.tex",
            "line": 63,
            "page": 45,
            "label": "tab:unit_reconciliation"
          },
          "note": "Table heads. The T13 note marker sits on a subscripted symbol and reads as P_1^a (08:63). T15 heads are vertically centred against a two-line makecell (08:168), while T9 and T14 put units on a second head row. T9 uses 'min' for both minute and minimum (05:227, 05:233-235). T17 heads are grey letterspaced small caps unlike every other table (\\tkfontreport, sty-owned, p49).",
          "deduction": 0.1
        }
      ],
      "to_reach_10": "Rewrite the 10 hyphen runs and the runts. Add \\hyphenation exceptions for PaperOrchestra, macOS, Carbon and Nature, and use ties or \\mbox for number-hyphen compounds and ranges. Use \\allowbreak instead of \\- in identifiers and \\texttt for the 07:80 commands. Apply one number-grouping rule across text, tables and figures. End the event-key paragraph inside its group. Use Inter-safe glyphs in Fig. 2. Flatten the inline stacked scripts at 06:176 and 06:192. Set T9, T13, T15 and T17 heads in the house style.",
      "weakest_section": "sections/07_limitations_and_conclusion.tex"
    },
    "A2": {
      "owner": "opus",
      "score": 7.4,
      "findings": [
        {
          "where": {
            "file": "sections/08_appendices.tex",
            "line": 44,
            "page": 43
          },
          "note": "p43 ends at y = 383.6 bp in a text block that runs to 701.4 bp, leaving about 318 bp (52%) empty. \\suppressfloats[t] (08:7) keeps T12 (float at 08:11) off the top of p43, and the \\FloatBarrier at 08:44 then flushes it to a float page (p44). This breaks the paper's own v2 criterion, 'no blank-page holes' (06:181).",
          "deduction": 0.6
        },
        {
          "where": {
            "file": "sections/08_appendices.tex",
            "line": 161,
            "page": 47,
            "label": "tab:tail_outliers"
          },
          "note": "T15 lands on p47, two pages after its first reference (08:82, p45). Its source follows the 34-row longtable and the event key.",
          "deduction": 0.4
        },
        {
          "where": {
            "file": "sections/05_empirical_scaling_evaluation.tex",
            "line": 106,
            "page": 23,
            "label": "tab:slice_latency_profile"
          },
          "note": "T7 lands on p23, a page before its first reference (05:149, p24).",
          "deduction": 0.3
        },
        {
          "where": {
            "file": "sections/04_workstation_invariants.tex",
            "line": 34,
            "page": 15
          },
          "note": "Short pages. p15 ends about 7.5 lines early because Invariant 2 (04:34) moves to p16. p17 ends about 7 lines early because Invariant 4 (04:83) and T3 (04:87) move to p18. p13 ends about 4 lines early at the \\FloatBarrier (03:200).",
          "deduction": 0.3
        },
        {
          "where": {
            "file": "sections/08_appendices.tex",
            "line": 54,
            "page": 45,
            "label": "tab:unit_reconciliation"
          },
          "note": "T13 uses [htbp]; the rubric allows tbp only.",
          "deduction": 0.2
        },
        {
          "where": {
            "file": "sections/08_appendices.tex",
            "line": 137,
            "page": 46,
            "label": "tab:32h_timeline"
          },
          "note": "The event key (08:137-159) is detached from T14 (08:84-136), and T15 at the top of p47 splits it across p46 and p47.",
          "deduction": 0.2
        },
        {
          "where": {
            "file": "sections/08_appendices.tex",
            "line": 241,
            "page": 48,
            "label": "tab:font_report"
          },
          "note": "The lead-in ending '(Invariant 1):' (08:241) closes p48. T17 (08:234-239) then takes the top of p49, above the code block that lead-in introduces (08:243-249).",
          "deduction": 0.2
        },
        {
          "where": {
            "file": "sections/08_appendices.tex",
            "line": 7
          },
          "note": "Float and spacing overrides. \\suppressfloats[t] (08:7). Seven \\FloatBarrier commands (main.tex:56, 60; 03:200; 08:44, 78, 185, 229), two of which cause the p13 and p43 gaps. \\smallskip at 00:32 and 08:250. \\setlength{\\tabcolsep}{4pt} at 08:194.",
          "deduction": 0.2
        },
        {
          "where": {
            "file": "sections/07_limitations_and_conclusion.tex",
            "line": 11,
            "page": 33
          },
          "note": "Stacked headings: subsection 7.1 (07:11) is followed directly by a run-in \\paragraph heading (07:13), with no text between.",
          "deduction": 0.1
        },
        {
          "where": {
            "file": "sections/06_multi_family_paperorchestra.tex",
            "line": 139,
            "page": 30,
            "label": "fig:paperorchestra_pipeline"
          },
          "note": "Fig. 5 uses the 6.5 in tier without a listed need: it is not the hero, a filmstrip, a figure of three or more panels, or a plate.",
          "deduction": 0.1
        }
      ],
      "to_reach_10": "Put every float on its first-mention page or the next with no barriers. Move the T15 source to just after 08:82 and the T7 source after the paragraph holding 05:149. Use [tbp] for T13. Remove \\suppressfloats[t] and the barriers at 08:44 and 03:200. Edit around Invariants 2 and 4 so pp. 15 and 17 fill. Make the event key a T14 table note. Keep the 08:241 lead-in inside the minipage with its code. Put a sentence between 7.1 and its first \\paragraph. Redraw Fig. 5 for 4.6 in, or justify the wide tier.",
      "weakest_section": "sections/08_appendices.tex"
    },
    "A3": {
      "owner": "opus",
      "score": 0.0,
      "findings": [
        {
          "where": {
            "file": "sections/06_multi_family_paperorchestra.tex",
            "line": 119,
            "page": 30,
            "label": "fig:paperorchestra_pipeline"
          },
          "note": "Blocking D001 (D-OVERLAP): Fig. 5 extends from 71.09 to 540.77 bp, past the 6.5 in tier. With D002-D004 it zeroes A3 under the section 7 '0' anchor."
        },
        {
          "where": {
            "file": "sections/06_multi_family_paperorchestra.tex",
            "line": 119,
            "page": 30,
            "label": "fig:paperorchestra_pipeline"
          },
          "note": "Blocking D002 (D-GATE): G2 fails because of D001."
        },
        {
          "where": {
            "file": "sections/06_multi_family_paperorchestra.tex",
            "line": 134,
            "page": 30,
            "label": "fig:paperorchestra_pipeline"
          },
          "note": "Blocking D003 (D-OVERLAP): the right-edge rule of the Reasoning-lane band (06:63-64, x = 4.96 in) runs through the 'defects closed' label."
        },
        {
          "where": {
            "file": "figures/fig2_rpm.py",
            "line": 110,
            "page": 14,
            "label": "fig:rpm_littles_law_surface"
          },
          "note": "Blocking D004 (D-OVERLAP): the f_L leader in panel (a) crosses the 120 RPM and 100 RPM curves."
        },
        {
          "where": {
            "file": "figures/fig1_hero.py",
            "page": 4,
            "label": "fig:two_lane_paperorchestra_hero"
          },
          "note": "[tracking -0.3] Fig. 1 is a schematic drawn in matplotlib; A3 says diagrams are TikZ in the house styles."
        },
        {
          "where": {
            "file": "sections/01_introduction.tex",
            "line": 35,
            "page": 4,
            "label": "fig:two_lane_paperorchestra_hero"
          },
          "note": "[tracking -0.3] Captions. Figs 1, 3 and 4 run 118-124 words (01:35, 05:21, 05:160). Fig. 4's (a)-(c) clauses restate the axis labels. T12's caption (08:13) describes the table instead of stating a takeaway."
        },
        {
          "where": {
            "file": "figures/fig4_campaign.py",
            "line": 253,
            "page": 25,
            "label": "fig:campaign_latency_regimes"
          },
          "note": "[tracking -0.2] Fig. 4b keeps a mini-legend ('Opus', 'Carbon tails >= 2 h') where two direct labels would do."
        },
        {
          "where": {
            "file": "figures/fig3_host.py",
            "page": 20,
            "label": "fig:host_sweep_envelope"
          },
          "note": "[tracking -0.2] Fig. 3a: the orange squares and an offset dot carry no label, and the tick labels read '1,000' while the data label reads '2426.5'. Fig. 3c: the 'P4 · 34%' label ends about 16 bp short of its marker (about 18 bp to the marker centre)."
        },
        {
          "where": {
            "file": "sections/06_multi_family_paperorchestra.tex",
            "line": 106,
            "page": 30,
            "label": "fig:paperorchestra_pipeline"
          },
          "note": "[tracking -0.2] The Fig. 5 Wave 4 card (06:105-107) mixes serif maths into sans text, abbreviates 'non-inc.' and sets subscripts at about 5 pt."
        },
        {
          "where": {
            "file": "figures/fig3_host.py",
            "line": 141,
            "page": 20,
            "label": "fig:host_sweep_envelope"
          },
          "note": "[tracking -0.1] Fig. 3b labels a load average '(count)'. A load average is a time-decayed mean, not a count."
        },
        {
          "where": {
            "file": "figures/fig1_hero.py",
            "line": 152,
            "page": 4,
            "label": "fig:two_lane_paperorchestra_hero"
          },
          "note": "[tracking -0.1] Figure percentages without a thin space ('reserve 25%'; also figures/fig3_host.py:201-211)."
        },
        {
          "where": {
            "file": "figures/fig2_rpm.py",
            "line": 99,
            "page": 14,
            "label": "fig:rpm_littles_law_surface"
          },
          "note": "[tracking -0.1] Lanes are italic L_R in Figs 1-2 but script L in the text and in Fig. 5."
        },
        {
          "where": {
            "label": "figures 1-5"
          },
          "note": "No deduction: greyscale (Rec. 709 luminance) and deuteranopia (Machado 2009, severity 1.0) renders of pp. 4, 14, 20, 25 and 30 show no hue-only encoding, because every series also differs by marker, dash pattern or a direct label. Fig. 4c's printed medians (21.60, 32.00, 36.47, 18.83 min) match T9 (sections/05_empirical_scaling_evaluation.tex:229-235), and its labels clear the curves by at least 1.6 pt."
        }
      ],
      "to_reach_10": "Close D001-D004 first: lock-card text width at most 1.08 in; delete the 'defects closed' label or move it above the lock card; direct-label the f_L wedge with no leader. Then redraw Fig. 1 in TikZ and direct-label Fig. 4b. Cut captions to a takeaway plus one method sentence, with no axis restatement. Label or drop the Fig. 3a markers, move 'P4 · 34%' to its point and use one number format. Drop '(count)' from Fig. 3b. Put a thin space before % in figure labels. Use script L for lanes in Figs 1-2. Use words instead of serif maths in the Wave 4 card.",
      "weakest_section": "sections/06_multi_family_paperorchestra.tex"
    },
    "A4": {
      "owner": "neon",
      "score": 9.0,
      "findings": [
        {
          "where": {
            "file": "sections/07_limitations_and_conclusion.tex",
            "line": 64,
            "page": 36
          },
          "note": "Provisional. 'Four controlled follow-up studies' is enumerated only as First and Second (07:65-66), each bundling two studies. The other 0.5 is held back until the Neon seat runs its A4 checklist. Limitations do come before the conclusion, as required.",
          "deduction": 0.5
        }
      ]
    },
    "A5": {
      "owner": "neon",
      "score": 9.0,
      "findings": [
        {
          "where": {
            "file": "sections/07_limitations_and_conclusion.tex",
            "line": 33,
            "page": 34
          },
          "note": "Provisional. One running-text sentence exceeds 45 words. A regex count over sections 00-07 found 357 sentences (mean 22.6 words) and 9 sentences over 45 words, but 8 of the 9 sit in list items, which the A5 guide exempts (01:48, 01:49, 05:83, 05:87, 06:36, 06:39, 06:40, 07:52; the longest is 72 words at 06:39).",
          "deduction": 0.4
        },
        {
          "where": {
            "file": "sections/08_appendices.tex",
            "line": 48,
            "page": 45
          },
          "note": "Provisional. The work calls itself both 'this paper' (08:48) and 'this monograph' (03:21, 08:232).",
          "deduction": 0.4
        },
        {
          "where": {
            "file": "sections/06_multi_family_paperorchestra.tex",
            "line": 106,
            "page": 30
          },
          "note": "Provisional. The clipped abbreviation 'non-inc.' appears in the Fig. 5 Wave 4 card.",
          "deduction": 0.2
        }
      ]
    },
    "A6": {
      "owner": "carbon",
      "score": 8.6,
      "findings": [
        {
          "where": {
            "file": "sections/07_limitations_and_conclusion.tex",
            "line": 80,
            "page": 36
          },
          "note": "Provisional. \\tkpath corrupts the reproducibility commands: 'ps (-eorss,pcpu,comm)' and 'sysctl (-nvm.loadavgvm.swapusage)' do not run as printed.",
          "deduction": 0.5
        },
        {
          "where": {
            "file": "sections/06_multi_family_paperorchestra.tex",
            "line": 181,
            "page": 32
          },
          "note": "Provisional. The build breaks the paper's own v2 criterion ('[tbp] placement on or immediately after the citing page, no blank-page holes'): T7 is early, T15 is late, T13 is [htbp] and p43 is 52% empty.",
          "deduction": 0.4
        },
        {
          "where": {
            "file": "sections/08_appendices.tex",
            "line": 232,
            "page": 48,
            "label": "tab:font_report"
          },
          "note": "Provisional. The text claims 'zero silent fallback substitutions' (also the caption at 08:236), but main.pdf embeds STIXGeneral-Regular on p14 through Fig. 2's mathtext. Opus reads the claim as scoped to XeTeX's font resolution and files no D-FACT; Carbon should decide.",
          "deduction": 0.3
        },
        {
          "where": {
            "file": "figures/figure_manifest.json",
            "line": 442
          },
          "note": "Provisional. A standalone Fig. 5 mirror (figures/fig5_pipeline.py, fig_paperorchestra_pipeline.pdf/.png) is disclosed at figure_manifest.json:442-468 but can drift from the inline TikZ that main.pdf actually uses.",
          "deduction": 0.2
        }
      ]
    },
    "A7": {
      "owner": "carbon",
      "score": 0.0,
      "findings": [
        {
          "where": {
            "file": "main.bbl",
            "line": 75,
            "page": 37,
            "label": "dietz2015integer"
          },
          "note": "Placeholder set to 0.0 by the section 8 hard rule while D005 is open. Reference [8] prints DOI 10.1145/2810103 and the matching doi.org URL; that DOI is the ACM CCS '15 proceedings volume, not Dietz et al., TOSEM 25(1), Article 2 (10.1145/2743019). Without D005 this seat's placeholder is 9.0. Carbon's Citation-F1 replaces both."
        },
        {
          "where": {
            "page": 41,
            "label": "references [50], [56]"
          },
          "note": "No further deduction, since A7 is formula-scored. All 67 cited keys resolve to bibitems. Metadata slips, which lower precision but do not block: [50] (p41) is set as an arXiv preprint although the work appeared at ICML 2025 (PMLR 267), and [56] (p42) lacks the PMLR volume, pages and URL. The shared bib as changed at 04:56:27 fixes both."
        },
        {
          "where": {
            "page": 37,
            "label": "references [8], [9]"
          },
          "note": "Typesetting slips in the list: [8] '25/(1)' and [9] '10/(1)' break between volume and number (p37); [40] ends in a lone 'URL' (p40); [47] (p41), [56] and [60] (p42) are lowercase after '?'; [65] has a lowercased title (p43); 19 self-citations repeat the same boilerplate note."
        }
      ]
    },
    "A8": {
      "owner": "reviewer2",
      "score": 8.8,
      "findings": [
        {
          "where": {
            "file": "sections/04_workstation_invariants.tex",
            "line": 84,
            "page": 18,
            "label": "inv:shedding"
          },
          "note": "Provisional. Invariant 4 assigns Green at W_LLM <= 80, Yellow at [85, 100] and Red at about 130 or any HTTP 429, so (80, 85) and (100, about 130) have no rule.",
          "deduction": 0.7
        },
        {
          "where": {
            "file": "sections/07_limitations_and_conclusion.tex",
            "line": 13,
            "page": 33
          },
          "note": "Provisional. The Red threshold rests on a single observed HTTP 429 cliff at 130 agents. 07:13-14 discloses this and the single-host scope, but the claim still has one observation behind it.",
          "deduction": 0.5
        }
      ]
    }
  },
  "defects": [
    {
      "id": "D001",
      "class": "D-OVERLAP",
      "where": {
        "file": "sections/06_multi_family_paperorchestra.tex",
        "line": 119,
        "page": 30,
        "label": "fig:paperorchestra_pipeline"
      },
      "description": "Fig. 5 draws from x = 71.09 to 540.77 bp (469.68 bp), beyond the 6.5 in tier (72-540 bp) by 0.91 bp left and 0.77 bp right; counting the stroke half-widths (0.2 pt band outline, 0.35 pt lock-card rule) the ink overhangs by about 1.11 bp on each side. The lock card (style at 06:58-60) is anchored west at 5.26 in with text width 1.12 in, inner sep 5 pt and a 0.7 pt rule, so it ends at about 6.53 in, not the 6.50 in claimed at 06:118. Fix: text width at most 1.08 in (1.09 in still leaves the strokes about 0.04 bp over each edge), correct the comment, and re-measure.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D002",
      "class": "D-GATE",
      "where": {
        "file": "sections/06_multi_family_paperorchestra.tex",
        "line": 119,
        "page": 30,
        "label": "fig:paperorchestra_pipeline"
      },
      "description": "G2 fails because Fig. 5 is not placed at 6.5 in (D001). Closes when D001 closes.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D003",
      "class": "D-OVERLAP",
      "where": {
        "file": "sections/06_multi_family_paperorchestra.tex",
        "line": 134,
        "page": 30,
        "label": "fig:paperorchestra_pipeline"
      },
      "description": "The right-edge rule of the Reasoning-lane band (06:63-64; x = 4.96 in, tkhair 0.4 pt, page x about 428.2 bp) runs through the 'defects closed' label (node midway, above=2pt, on the w4.east to lock.west arrow, 06:133-134). The label is about 24.6 bp wide in a 28.2 bp gap (w4.east about 422.0 bp, lock.west about 450.2 bp) and starts 1.8 bp from the Wave 4 card, so it cannot fit on either side of the rule. Confirmed at 600 dpi. Fix: delete the label, which the lock card's 'all gates pass' and the caption already state, or move it outside the gap, e.g. above the lock card.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D004",
      "class": "D-OVERLAP",
      "where": {
        "file": "figures/fig2_rpm.py",
        "line": 110,
        "page": 14,
        "label": "fig:rpm_littles_law_surface"
      },
      "description": "In panel (a), the leader of the 'f_L = 0.65-0.85 (100 RPM)' annotation (xytext (5.0, 55.5) to xy (39.0, 53.5), fig2_rpm.py:110-115) crosses the 120 RPM and 100 RPM curves. Filed under the 'leaders crossing' clause of section 5; withdraw it to an A3 minor (-0.2) if the panel reads that clause as leader-on-leader only. Fix: set the label in the wedge between the '100 RPM' and '60 RPM' labels with no leader, or reroute the leader clear of every curve.",
      "filed_by": "opus",
      "status": "open"
    },
    {
      "id": "D005",
      "class": "D-CITE",
      "where": {
        "file": "main.bbl",
        "line": 75,
        "page": 37,
        "label": "dietz2015integer"
      },
      "description": "Reference [8], cited once (sections/01_introduction.tex:15, for UndefinedBehaviorSanitizer), prints 'doi: 10.1145/2810103' and the matching doi.org URL (main.bbl:75-76). That DOI is the ACM CCS '15 proceedings volume, a different work. Dietz et al., 'Understanding Integer Overflow in C/C++', TOSEM 25(1), Article 2, is 10.1145/2743019. Section 5 classes a DOI that leads to a different work as D-CITE. Found by this seat's end-of-review pin check: the shared ../../_design_system/master_references.bib changed at 04:56:27, after the 03:37 build, and now carries 10.1145/2743019 (entry at line 945). Both DOIs were checked independently. Fix: rebuild. This seat marks D005 fixed when p37 prints 10.1145/2743019.",
      "filed_by": "opus",
      "status": "open"
    }
  ],
  "overall": {
    "weighted": 6.28,
    "cap": 0.5,
    "reported": 0.5
  },
  "converged": false,
  "notes": "Opus-seat fragment for the 2026-12-09 03:37:34 build (main.pdf sha256 acf85b30...a167319). It leaves out four required keys: pass (the coordinator fills it after the seats file), panel (the coordinator assembles it; this seat ran as Claude Opus 5.5, Claude family, through the Antigravity harness), citation_f1 (Carbon computes it) and objections (Reviewer-2 owns them). It validates once merged. A1-A3 are this seat's scores. A4, A5, A6 and A8 are provisional Opus reads for Neon, Carbon and Reviewer-2. A7 is a placeholder until Carbon's Citation-F1: 0.0 under the section 8 hard rule while D005 is open, 9.0 otherwise. G8 and G9 were not run by this seat, so pass=false there means no verdict, not a failure. A3 = 0.0 applies the section 7 '0' anchor to the open A3-territory blockers D001-D004, so its findings carry no numeric deduction. The bracketed [tracking] deductions give A3 = 8.5 once they close. Weighted = 0.70 + 0.74 + 0.00 + 0.90 + 0.90 + 1.72 + 0.00 + 1.32 = 6.28; cap = 0.0 + 0.5. Once D001-D005 close (A3 8.5, A7 9.0): weighted 8.455, cap 7.5 (from A1), reported 7.5. Paths are relative to the paper directory. The commit is the enclosing repository's HEAD, where vol1-multi-agent/ is untracked, so the sha256 pins in reviews/hillclimb_r2_opus.md identify the reviewed build. End-of-review pin check: 31 of 32 files unchanged. Only the shared master_references.bib changed (04:56:27, after the build); a rebuild will pick it up for references [8], [50] and [56]."
}
```
