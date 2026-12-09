# tk2026p03: Round 5 blind visual and holistic audit (Opus seat)

| Field | Value |
|---|---|
| Paper | `tk2026p03`, *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra* |
| Directory | `vol1-multi-agent/p03-two-lane-scaling-paperorchestra` |
| Reviewed artifact | `main.pdf`, 47 pages, SHA-256 `c151bd13d16ca3d68ed033f4cebbd0c9b749051d62443ea3215049a56c460d1c` (checked at the start and the end of this pass) |
| Repository HEAD | `181f51da3daaa14862d1387014be26ce0ac126b4`. The paper directory is untracked at this commit (see O1). |
| Seat | Opus (Claude Opus 5.5 max). Owns A1–A3. A4–A8 are provisional holistic reads for the seats that own them. |
| Round | 5 (hill-climb) |
| Date | 2026-12-09 |
| Rubric | `../../_design_system/visual_rubric.md`: §2 weights, §3 scoring, §4 convergence, §5 blocking classes, §6 pre-gate, §7 axis guides |

## Blindness and read-only statement

- I did not read, open, list, grep or otherwise inspect any file under `reviews/`. This report is the only file I wrote there.
- I edited no file in the paper directory or in `_design_system/`. Every build and gate script ran in a scratch mirror outside the repository, with `_design_system` symlinked rather than copied.
- Python ran as the robot project's venv interpreter with `-B` and `PYTHONDONTWRITEBYTECODE=1`. PDF measurements used `import pymupdf`. I delegated nothing.

## Verdict summary

**Verdict: NEEDS_REVISION.**

| Item | Value |
|---|---|
| Pre-gates | 10/10 pass |
| Blocking defects (D-series) | 0 |
| Non-blocking findings | 4 major (M1–M4) and 35 minor (m1–m35) |
| Observations | 1 (O1, repository state) |
| Weighted score | 9.09 |
| Cap | 9.5 |
| Reported overall | **9.09** |
| §4 condition that fails | Condition 4 only (overall ≥ 9.5) |

The manuscript is clean at the mechanical level: the build, fonts, palette and paths all pass, every float lands inside its window, and the PDF has no overlaps. What keeps it below 9.5 is breadth, not one blocker:

- five numeric ranges break across lines at the en dash;
- figure notation differs from the body text and is patched in three captions;
- one count reconciliation (606, 609 and 811 reports) does not close;
- a long tail of table, precision and wording nits.

## Method

1. **Mirror.** I copied the paper directory, without `reviews/` and `pages/`, to a scratch directory outside the repository and symlinked `../../_design_system` into it.
2. **Builds.**
   - Cold build: `rm -f main.aux main.bbl main.blg main.out main.toc main.log main.xdv && tectonic --print --keep-logs --keep-intermediates main.tex`.
   - Two warm builds followed with the same command, keeping intermediates.
   - All three exited 0. Each output has 47 pages, extracted text identical to the reviewed `main.pdf`, and pixel-identical rasters. The SHA-256 differs only through embedded build IDs and timestamps: cold `5a8f9f05…`, warm `9333339d…`, second warm `900bd124…`.
3. **Pages.** I inspected every one of the 47 page PNGs in `pages/` (150 dpi, 1275 × 1650 px), plus 288–300 dpi crops of figure and table detail on p14, p20, p24 and p29.
4. **Measurements (pymupdf).** These covered:
   - the font list and image XObjects;
   - content-stream operators (`Tm`, `Tr`);
   - a glyph scan for U+2236, en dash and true minus;
   - per-line word-gap statistics and a scan for breaks at line ends;
   - float first-reference deltas, from the PDF outline and text search;
   - figure text sizes, from the span dictionary.
5. **Source cross-check.** I re-read every `file:line` cited here in the source at that line.
6. **Sentence statistics.** Sections 00–07 with floats, tables and the honesty box removed, split at sentence ends. List items are counted separately because §7 A5 exempts lists.

## Pre-gate G1–G10 (run independently in the mirror)

| Gate | Result | Detail |
|---|---|---|
| G1 Build | PASS | Cold build, warm build and second warm build all exit 0. The final logs have 0 `warning:` or `error:` lines and 0 matches for the §6 patterns (`^!`, `Warning`, `Overfull \[hv]box`, `Underfull \[hv]box`, `Missing character`). The cold build's `--print` stream echoes natbib/hyperref "undefined" and "rerun" notices from the first TeX pass. Tectonic resolves them in its later passes, and the final log has none. |
| G2 Figures | PASS | Figs 2–4 are vector PDFs, 468 pt wide, placed at a = d = 1: 6.50 × 3.45 in, 6.50 × 2.85 in and 6.50 × 5.15 in. Fig 1 (hero) is inline TikZ with a 6.50 × 3.25 in box (`sections/01_introduction.tex:42`). Fig 5 is inline TikZ at 6.50 × 3.20 in (`sections/06_multi_family_paperorchestra.tex:74`). No raster, no JPEG, no `/SMask`, no `scale=` and no `height=`. |
| G3 Paths | PASS | The §6 regex finds 0 hits across `.tex`, `.bib`, `.json`, figure scripts and PDF metadata. |
| G4 Lexicon | PASS | 0 banned or leakage terms. Of the evidence-required words, all 11 uses of "first" are ordinal, and "lightweight" (`sections/03_two_lane_capacity_model.tex:51`) comes with a number. |
| G5 Palette | PASS | Only `tk` colour tokens, plus tints and mixes of them. Every figure PDF's Creator is `tk_plot_style 1.0`. None of `6366F1`, `8B5CF6` or `FBF9F5` appears. |
| G6 Honesty | PASS | The `tkhonesty` box with `\tkhardwarestatement` is at `main.tex:58–60` and renders at the top of p2, before the §1 text. The paper has no plates, so no "digital render" captions or sidecars apply. |
| G7 Cross-references | PASS | All 26 labels are cited at least once (5 figures, 17 tables, 4 invariants). No `\tkplaceholder` remains. |
| G8 Style audit | PASS | `tk_plot_style.py --audit` exits 0: 73 checks, 0 failed. |
| G9 Bibliography | PASS | `validate_bib.py` exits 0: 255 entries, 0 duplicates, 16/16 series self-cites. The 67 cited keys match 67 `\bibitem`s, and all are in the master bibliography. |
| G10 Fonts | PASS | Libertinus Serif, Libertinus Serif Display, Libertinus Math, Inter and Inconsolata (`Inconsolatazi4`) are all embedded as subset Type0 (CID) fonts. There are 0 Type 3 fonts and no `tk_series Info: … not found` line. |

## Additional mechanical checks

| Check | Result |
|---|---|
| Alpha / soft masks | 0 `/SMask` objects |
| Faux italic or bold | 0 `Tm` skew operators and 0 non-zero `Tr` render modes in all content streams |
| Ratio colon U+2236 | 0 |
| Dashes and minus | 194 en dashes and 7 true minus signs (U+2212), all in the correct role; no hyphen stands in for a minus |
| Measure | Body text sits in the centred 4.6 in measure (x = 140.4–471.6 pt). Wide-tier elements stay within x = 72–540 pt (6.5 in). Nothing enters the margins or the running head. |
| Float specifiers | 5 `figure` and 17 `table` environments, all `[tbp]` |
| Page-rescue hacks | 0 `\vspace`, `\vskip`, `\enlargethispage`, `\newpage`, `\clearpage`, `\baselinestretch`, `\linespread`, `\hfuzz`, `\hbadness`, `\vbadness`, `\looseness`, `\resizebox` or `\scalebox` in `main.tex` and `sections/` |
| Hyphenation | At most 2 consecutive hyphenated line ends (p42) |
| Widows and clubs | `\clubpenalty`, `\widowpenalty` and `\displaywidowpenalty` are 10000 (`../../_design_system/tk_series.sty:765–768`). None observed. |
| Callouts | 4 `tkinvariant` boxes (one each on p14, p15, p16 and p17), 1 `tkhonesty` (p2), 0 `tkkeyfinding`, no nested boxes |
| Headings | At most three levels, sentence case, no mathematics, no two headings stacked without text between them |
| Captions | All 22 captions open with a takeaway sentence; none restates axis labels |
| Wide tier | Used by the hero, the three-panel Figs 2–4, the four-card Fig 5 diagram and one sanctioned `\tkwide` table (T14) |
| Breaks at line ends | 5 numeric ranges split at the en dash (M1), 1 compound split at its hyphen (m1), 2 relations split after `=` (m2) |
| Word spacing | Median inter-word gap 3.06 pt. 16 lines have a gap of at least 4.44 pt (table below; m3). |
| Figure text size | Base labels are 7–8 pt and pass the audit. Scripts render smaller (table below; m18). |
| Sentence length (A5) | 355 sentences, mean 23.9 words, median 22. One non-list sentence is over 45 words (`sections/04_workstation_invariants.tex:35`, 47 words; m29). Exempt list items over 45 words: `06:50` (76), `06:51` (57), `05:60` (≈52), `01:232` (≈51), `01:231` (≈49), `07:55` (≈49), `06:47` (46). |
| Repository state | HEAD `181f51da…`. `git status` reports the paper directory as untracked; `evidence/` and `raw_materials/` are empty (O1). |

### Float placement (all inside the §7 A2 window: page of first reference or the next)

| Float | First reference | Placed | Δ |
|---|---|---|---|
| Fig 1 (hero) | p3 | p3 | 0 |
| T1 | p8 | p8 | 0 |
| T2 | p12 | p13 | +1 |
| Fig 2 | p13 | p14 | +1 |
| T3, T4 | p17 | p18 (float page) | +1 |
| Fig 3, T5 | p19 | p20 (float page) | +1 |
| T6 | p21 | p21 | 0 |
| T7 | p21 | p22 | +1 |
| Fig 4 | p23 | p24 | +1 |
| T8 | p24 | p25 | +1 |
| T9 | p25 | p26 | +1 |
| T10 | p27 | p27 | 0 |
| Fig 5 | p28 | p29 | +1 |
| T11 | p29 | p30 | +1 |
| T12 | p41 | p42 | +1 |
| T13 | p42 | p43 | +1 |
| T14 | p43 | p44 (float page) | +1 |
| T15 | p45 | p45 | 0 |
| T16, T17 | p45 | p46 (float page) | +1 |

No float is displaced past its window. No stretch of two or more pages lacks running text: p18, p20, p44 and p46 are single float pages, each between text pages.

### Loosest lines (inter-word gap; body median 3.06 pt)

| Gap (pt) | Page | Source |
|---|---|---|
| 5.25 | p16 | `sections/04_workstation_invariants.tex:62` |
| 5.12 | p12 | `sections/03_two_lane_capacity_model.tex:191–192` |
| 5.07 | p12 | `sections/03_two_lane_capacity_model.tex:191–192` |
| 4.85 | p23 | `sections/05_empirical_scaling_evaluation.tex:200` |
| 4.81 | p33 | `sections/07_limitations_and_conclusion.tex:45` |
| 4.81 | p32 | `sections/07_limitations_and_conclusion.tex:34` |
| 4.65 | p43 | `sections/08_appendices.tex:86` |
| 4.58 | p25 | `sections/05_empirical_scaling_evaluation.tex:241–242` |
| 4.52 | p33 | §7.2 list |
| 4.50 | p33 | §7.2 list |
| 4.50 | p22 | `sections/05_empirical_scaling_evaluation.tex:144` |
| 4.48 | p26 | §6 opening |
| 4.45 | p6 | `sections/02_related_work.tex:45` |
| 4.45 | p47 | `sections/08_appendices.tex:238` |
| 4.44 | p42 | `sections/08_appendices.tex:9` |
| 4.44 | p21 | `sections/05_empirical_scaling_evaluation.tex:91` |

None of these is a river at 100 %. They are the "few loose lines" of the A1 anchor for 9.

### Rendered figure text below the 7 pt floor

| Element | Rendered size | Where | Source |
|---|---|---|---|
| matplotlib mathtext sub- and superscripts (`c.sub`, `$L^{\mathrm{*}}$`) | 4.9 pt | Figs 2–4 (p14, p20, p24) | `figures/p03_common.py:678–680`, `figures/fig2_rpm.py:98–152` |
| mathtext scripts on an 8 pt base | 5.6 pt | Fig 2 (p14) | `figures/fig2_rpm.py` |
| TikZ `\tksub` (72 % of the base size) | 5.02 pt; 5.74 pt bold | Fig 1 (p3), Fig 5 (p29) | `main.tex:21–22` |
| Inconsolata ".tex" tokens | 6.55 pt | Fig 1 (p3), Fig 5 (p29) | `sections/01_introduction.tex`, `sections/06_multi_family_paperorchestra.tex` |

The audit at `figures/p03_common.py:756` checks only each text object's base size (6.99–8.01 pt). It cannot see the effective size of scripts.

## Per-page log (all 47 pages inspected)

Line references are `section-file:line`. `00`–`08` abbreviate `sections/00_meta_and_abstract.tex` through `sections/08_appendices.tex`. "Clean" means I found nothing to change on that page.

| Page | Content | Findings |
|---|---|---|
| p1 | Volume line, title, authors, abstract (`00`) | m2: `(n =` / `131)` breaks after the relation (`00:29`). m4: "1.0–2.87 cores" (`00:25`). |
| p2 | `tkhonesty` box (`main.tex:58–60`), then §1 Introduction | Clean. G6 placement is correct. |
| p3 | Fig 1 hero (inline TikZ, 6.50 × 3.25 in) and its caption (`01:221–223`) | M3: diagram labels are italic Inter `L_V`/`L_R` while the body uses script 𝓛 (`\mathcal{L}_V`, `\mathcal{L}_R`), and the caption carries a patch sentence (`01:223`). m18: `\tksub` scripts are 5.02 pt (5.74 pt bold); Inconsolata ".tex" is 6.55 pt. |
| p4 | §1 continued: contributions list (`01:231–232`), roadmap | m24: "two afternoon snapshots" (`01:231`) includes S1, which was captured at 11:50:59 EST. The long list items are exempt from the A5 limit. |
| p5 | §2 Related work, §2.1, §2.2 | Clean. |
| p6 | §2.3, §2.4 | m3: loose line, 4.45 pt (`02:45`). The relation in `t_BLAS = 1` is visibly stretched. |
| p7 | §3, §3.1 Benchmark host | m3: the relation in `R_GiB = 24.0` is stretched. Otherwise clean. |
| p8 | T1 (`03:26`), §3.1 continued | M1: "86–" / "88 GiB" (`03:14`). m2: "1 GiB =" / "1024 MiB" (`03:21`). T1 is well typeset. |
| p9 | §3.2 Two-lane partitioning and memory model | M1: "24.2×–" / "28.5×" (`03:56`). |
| p10 | §3.3 Shared per-user RPM quota and Little's Law | Clean. |
| p11 | §3.3 continued: numbered assumptions; operating envelope 55–75 and policy band 45–80 defined (`03:116`) | m28: the policy band ends at 80, the same number Invariant 4 uses as a hard ceiling (see p17). |
| p12 | §3.3 continued: convoy arithmetic (first reference to T2) | m3: two loose lines, 5.12 pt and 5.07 pt (`03:191–192`). m25: "an exact 10.0×–13.3×" pairs "exact" with a range (`03:192`). |
| p13 | T2 (`03:153`), §4, §4.1 BLAS pinning (first reference to Fig 2) | Clean. |
| p14 | Fig 2, three panels (`03:199–203`); Invariant 1; §4.1 continued | M3: the figure prints `L*` but the body uses `L^⋆` (`L^{\star}`); the caption patch is at `03:200`. M1: "598.6–" / "2426.5" (`04:15`). m18: mathtext scripts are 4.9 pt and 5.6 pt. m22: the grey band labelled "envelope 55–75" is not named in the caption. |
| p15 | §4.2 Ephemeral clones and bytecode suppression; Invariant 2 | m1: "15-" / "minute" (`04:24`). m29: the Invariant 2 statement is a single 47-word sentence (`04:35`). |
| p16 | §4.3 Tk harness, §4.4 load shedding; Invariant 3 | m3: the loosest line in the paper, 5.25 pt (`04:62`). |
| p17 | §4.5 Transport reliability over 1453 runs; Invariant 4 (first reference to T3 and T4) | M4: "606 council report files" (`04:80`). m32: the Invariant 4 regimes are called exhaustive but overlap (`04:83`). m28: the 45–80 policy band against `W_LLM ≤ 80`. m30: "193 complete triplets" (`04:79`) against 188 on p25. |
| p18 | Float page: T3 (`04:88`) and T4 (`04:123`) | M2: T4's summary row `\multicolumn{6}{l}{…}` spreads the last columns unevenly (`04:139`). M4: T3's population is 606 (`04:88`, cells `04:95–101`). m16: T3 note a repeats the body text (`04:111`). |
| p19 | §5, §5.1 Five-point sweep (first reference to Fig 3 and T5) | Clean. |
| p20 | Float page: Fig 3, three panels (`05:29`), and T5 (`05:21`) | m18: mathtext scripts are 4.9 pt. m4: the panel label "1.0–2.87 cores" (`figures/fig3_host.py:90`). Panel spacing and direct labels are good. |
| p21 | T6 (`05:68`), §5.2 Campaign dispatch cadence | m6: the T6 header stacks "429" over "cnt" (`05:73`, `05:75`). m24: S1 was captured at 11:50:59 (`05:82`) but the caption says "afternoon" (`05:68`). m1: the caption's "15-minute" is unprotected (`05:68`). m3: loose line, 4.44 pt (`05:91`). |
| p22 | T7 (`05:96`), §5.2 continued | M4: "811 total markdown reports on disk" (`05:141`) does not decompose. m7: 7-character SHA `55b916e` (`05:123`). m3: loose line, 4.50 pt (`05:144`). |
| p23 | §5.2 end; §5.3 Natural experiment; 609-path accounting (`05:145`); Phase 2 description (`05:164`) | m10: the §5.3 heading wraps and leaves the single word "contention" on its second line. M4: 609 = 584 + 9 + 16 (`05:145`) against 606 on p17. m27: "90–130 → 95" uses an arrow in prose (`05:164`). m3: loose line, 4.85 pt (`05:200`). The white space at the foot of the page is benign: Fig 4 is held for p24. |
| p24 | Fig 4, panels a–c (`05:158`) | m19: the two rotated y-labels in panel a are about 0.1 in apart (`figures/fig4_campaign.py:149`, `:161`). m20: the "Carbon 32.00" label sits about 0.04 in from the Opus dashed line (`figures/fig4_campaign.py:321–326`). m18: 4.9 pt scripts. m4: "148.2 min" (`05:203`). |
| p25 | T8 (`05:174`), §5.4 Cross-family latency stratification | m11: the T8 caption ends with the one-word line "reports.". m4: the T8 Max column prints 120.9 and 148.2 (`05:183`, `05:186`), while T9, T14, T15 and the text print 120.92 and 148.20. m26: "all 10/10 blind snapshot rounds where both Gemini seats awarded 10/10" is ambiguous (`05:242`). m30: *N* = 188 triplets (`05:208`). m3: loose line, 4.58 pt (`05:241–242`). |
| p26 | T9 (`05:217`); §5.5 Post-snapshot delta; §6 opening | M1: "18:58–" / "19:36" (`05:249`). m3: loose line in the §6 opening, 4.48 pt. |
| p27 | T10 (`06:19`), §6.1 Role specialization | Clean. |
| p28 | §6.1 role list continued; §6.2 Four-wave execution (first reference to Fig 5) | The long list items (`06:47`, `06:50`, `06:51`) are exempt; splitting is optional (m29). |
| p29 | Fig 5 pipeline (inline TikZ, 6.50 × 3.20 in; `06:152–153`) | M3: diagram labels `L_R`/`L_V`, with a caption patch (`06:153`). m21: card titles do not share a baseline, because the cards are centre-anchored with a minimum height (`06:95`, `06:104`, `06:114`, `06:125`). m18: `\tksub` and Inconsolata below 7 pt. |
| p30 | T11 (`06:173`), §6.3 Blind multi-family hill-climbing | m12: T11's first two `P` columns (0.10 and 0.11 `\linewidth`, `06:175`) are narrow, so cells run ragged and tall. m7: `177f532` (`06:185`). |
| p31 | §6.3 continued; §7 Limitations, playbook and conclusion | Clean. |
| p32 | §7.1 Limitations and threats to validity | M1: "0.58–" / "2.37" (`07:19`). m28: 45–80 band (`07:18`). m34: no interval or test for 26.66 against 35.51 min (`07:35`). m3: loose line, 4.81 pt (`07:34`). |
| p33 | §7.1 end, §7.2 Workstation scaling playbook | m3: three loose lines, 4.81 pt (`07:45`), 4.52 pt and 4.50 pt. |
| p34 | §7.3 Conclusion | The page ends about 1.2 in short because `\tk@needspace{9\baselineskip}` (`../../_design_system/tk_series.sty:621–630`) moves the unnumbered Ethics heading (`07:73`) to p35. This is house mechanics, not a page-rescue hack, so I accept it. |
| p35 | Ethics, LLM-use disclosure and reproducibility; references [1]–[4] | Clean. |
| p36 | References [5]–[15] | m5: the series note "Total Kinematics Technical Series (16 Papers, 4 Volumes) …" repeats on every self-cite. |
| p37 | References [16]–[24] | m5: series note, as on p36. |
| p38 | References [25]–[35] | m5: [31] AutoDev prints both a URL and "arXiv preprint arXiv:…" (bib `:419`). |
| p39 | References [36]–[45] | Clean apart from the venue-label inconsistency (m5). |
| p40 | References [46]–[57] | m5: [47] "Justice or prejudice? quantifying…" (bib `:500`); [53] URL and arXiv both printed (bib `:441`). |
| p41 | References [58]–[67]; Appendix A Notation and evidence classes (first reference to T12) | m5: [58] "MAD? a look" (bib `:406`); [63] "…? a critical" (bib `:306`); [65] "Web content accessibility guidelines" (bib `:2868`). |
| p42 | T12 (`08:14`); Appendix A text; Appendix B IEC units | m14: stacked scripts give T12 uneven row heights. m23: evidence-class names in the text (`08:9`) differ from T12's rows (`08:37`, `08:41`). m3: loose line, 4.44 pt (`08:9`). Two consecutive hyphenated line ends, the A1 limit. m17: the body at `08:54` restates the T13 caption. |
| p43 | T13 (`08:58`); Appendix C Campaign timeline (first reference to T14) | m31: the T13 "reconciliation" is a rounding check by construction, and note a mixes units (`08:49`, `08:58`, `08:76`). m4: "148.20 min" (`08:86`) against "148.2 min" on p24. m3: loose line, 4.65 pt (`08:86`). White space at the foot of the page is benign: T14 is held for p44. |
| p44 | Float page: T14 (`\tkwide`, `08:91`) | m13: the header says "(unmarked: steady blind convergence)" (`08:98`) but those rows print "—"; one cell reads "429 cliff (130) \& shed" (`08:117`). m33: "dog1/cad-docs R9" does not name its two seats (`08:130`). m7: `55b916e` (`08:104`). T14 is consistent with 120.92 and 148.20 (`08:108`, `08:133`). |
| p45 | Appendix C end; T15 (`08:149`); Appendix D; Appendix E (first reference to T16 and T17) | m8: the caption says "Six of the seven…" and then "all 7 tail runs" (`08:149`). m15: the same note a is attached to all seven rows (`08:157–163`, note `08:167`). |
| p46 | Float page: T16 (`08:181`) and T17 (`08:227`) | m7: 8-character SHAs `744e8cc0` and `14990fa5` sit beside 7-character ones (`08:181`, `08:206`, `08:215–216`). T17's small caps come from the house `\tkfontreport` and are not a defect. |
| p47 | Appendix E end: figure regeneration | m3: loose line, 4.45 pt (`08:238`). |

## Defect Register

### Blocking defects (D-series, §5): none

I file no D-FACT, D-CITE, D-HONESTY, D-BOX, D-OVERLAP, D-LOG or D-GATE defect.

- **D-BOX and D-LOG.** The final logs from all three builds are clean.
- **D-OVERLAP.** Nothing collides. The closest call is m20, about 0.04 in of clearance with no contact.
- **D-HONESTY.** The honesty statement is intact. The paper describes no hardware as built or measured.
- **D-CITE.** I spot-read the reference list and found no fabricated or mismatched work. Carbon owns full resolution.
- **D-FACT.** The arithmetic I attacked survives (see "Attacked and survived" below). The one open count question is M4. I keep it non-blocking because the three totals may count different populations at different times, and Carbon owns tracing. **Escalation rule:** if Carbon cannot trace 606, 609 and 811 to the logged inventory at the reviewed commit, M4 becomes a D-FACT.

### Major findings (non-blocking)

**M1 (A1). Numeric ranges break across lines at the en dash.**

The line-end scan finds five ranges split after the dash:

| Page | Location | Rendered break |
|---|---|---|
| p8 | `sections/03_two_lane_capacity_model.tex:14` | "86–" / "88 GiB" |
| p9 | `sections/03_two_lane_capacity_model.tex:56` | "24.2×–" / "28.5×" |
| p14 | `sections/04_workstation_invariants.tex:15` | "598.6–" / "2426.5 MiB" |
| p26 | `sections/05_empirical_scaling_evaluation.tex:249` | "18:58–" / "19:36 EST" |
| p32 | `sections/07_limitations_and_conclusion.tex:19` | "0.58–" / "2.37 GiB" |

- **Why it matters.** A range is one quantity, and a dangling "86–" at a line end reads as a typo. The paper already protects ranges elsewhere (`02:45` `\mbox{1.0--2.87}`, `03:116` `\mbox{55--75}`, `05:164` `\mbox{90--130 $\to$ 95}`), so these five are misses, not a policy choice.
- **Fix.** Wrap each range in `\mbox`: `\mbox{86--88}\,\tkunit{GiB}`, `\mbox{$24.2\times$--$28.5\times$}`, `\mbox{598.6--2426.5}\,\tkunit{MiB}`, `\mbox{18:58--19:36}~EST`, `\mbox{0.58--2.37}\,\tkunit{GiB}`.
- **Durable fix.** Define a `\tkrange{a}{b}` macro (`\mbox{#1--#2}`) in the paper preamble, use it for every numeric range, and re-run the line-end scan, which should report zero splits.
- **Check after.** Re-run G1. If a re-broken line goes overfull, rephrase the sentence. Do not loosen `\hbadness`.

**M2 (A2). T4's summary row distorts the table's columns.** p18, `sections/04_workstation_invariants.tex:139`.

- The row is `Direct ent.\ (campaign) & 625 & \multicolumn{6}{l}{0 raw errors; 609 unique + 16 retries (2.56\,\%)}`. The spanned text is wider than the six ledger columns it covers (Acc., %, Fix., Esc., Disc., Oth.), so `tabular*` gives the excess to the last spanned column.
- The result is uneven gaps across every row of T4, which no other table in the paper shows.
- **Fix.** The campaign has no ledger outcomes, so put `{---}` placeholders in the six ledger cells. Move "0 raw errors; 609 unique + 16 retries (2.56 %)" into a table note on the row label (`Direct ent.\ (campaign)\tnote{b}`). Alternatively, take the row out of the table and state it in the caption, which already gives the 625-dispatch result.

**M3 (A3). Figure notation differs from the body text and is patched in three captions.**

| Figure | Figure renders | Body uses | Source of the figure label | Caption patch |
|---|---|---|---|---|
| Fig 2, p14 | `L*` (mathtext `$L^{\mathrm{*}}$`) | `L^{\star}`, ⋆ | `figures/fig2_rpm.py:98, 100, 105, 149, 150, 152` | `03:200`: "(labeled L* = L⋆ in the figure)" |
| Fig 1, p3 | italic Inter `L_V`, `L_R` | `\mathcal{L}_V`, `\mathcal{L}_R` | `\tkfigLV`, `\tkfigLR` (`main.tex:34–35`) | `01:223`: "diagram labels L_V and L_R denote …" |
| Fig 5, p29 | italic Inter `L_R`, `L_V` | `\mathcal{L}_R`, `\mathcal{L}_V` | same macros | `06:153`: same sentence |

- **Why it matters.** One concept should have one symbol (A3 consistency; A5 "one term per concept"). Three captions spend a sentence each on translating the notation instead of stating results.
- **Constraint.** Inter has no ⋆ (U+22C6) or ∗ (U+2217), and the matplotlib mathtext fallback is `stixsans` (`../../_design_system/tk_plot_style.py:496`). A `\star` in a figure would therefore pull a STIX face into the PDF and put G10 at risk.
- **Fix for L⋆.** Change the body to `L^{*}` (39 occurrences of `L^{\star}`: §3 ×32, §4 ×1, §7 ×3, appendices ×3), ideally through one `\Lstar` macro. Figures and text then match without a fallback face.
- **Fix for the lanes.** Draw the TikZ diagram labels as `$\mathcal{L}_V$` and `$\mathcal{L}_R$`. Libertinus Math is already embedded and allowed by G10. If house style requires Inter in diagrams, use plain `L_V`/`L_R` in the body instead and record the mapping once in T12.
- **Then** delete the three caption parentheticals (`01:223`, `03:200`, `06:153`).

**M4 (A6, A8). Report counts do not reconcile.**

| Page | Location | Count |
|---|---|---|
| p17 | `sections/04_workstation_invariants.tex:80` | "the 606 council report files" |
| p18 | T3 caption `04:88`, cells `04:95–101` | T3 percentages computed over 606 |
| p23 | `sections/05_empirical_scaling_evaluation.tex:145` | 609 unique paths at the 18:58:26 lock = 584 single-attempt + 9 active + 16 retried; "zero were missing" |
| p22 | `sections/05_empirical_scaling_evaluation.tex:141` | "811 total markdown reports on disk" |

- **The 811 does not close.** It is given beside the councils, 13 Phase-1 audits, 101 fixer reports and 89 overnight Priority-1 reports. Those three non-council counts sum to 203, so 811 implies 608 council reports. With 606 the total would be 809; with 609 it would be 812.
- **Why it matters.** Three council totals (606, an implied 608, and 609) appear without a stated population or timestamp, and T3's adoption rates depend on which one is right.
- **Fix.**
  1. State the population and capture time of each count. For example: "606 council report files on disk at hh:mm" against "609 unique paths at the 18:58:26 lock".
  2. Either recompute T3 over 609 or say why 606 is the right denominator.
  3. Give the 811 decomposition explicitly in one sentence.
- **Owner.** Carbon traces the counts (see the escalation rule above).

### Minor findings (non-blocking)

| ID | Axis | Page | Location | Finding | Fix |
|---|---|---|---|---|---|
| m1 | A1 | p15, p21 | `04:24`; caption `05:68` | "15-" / "minute" splits the compound at its hyphen (`04:24`). The same unprotected compound appears in the T6 caption. | `\mbox{15-minute}`, as already done at `01:17`, `05:64`, `05:168` and `06:60`. |
| m2 | A1 | p1, p8 | `00:29`; `03:21` | Relations split after "=": "(n =" / "131)" and "1 GiB =" / "1024 MiB". | `\mbox{$n = 131$}` (as at `08:85`). Wrap `\tkqty{1}{GiB} $= 1024\,\tkunit{MiB}$` in `\mbox`. |
| m3 | A1 | p6, p12, p16, p21–p23, p25, p26, p32, p33, p42, p43, p47 | see the loose-line table | 16 lines with inter-word gaps of 4.44–5.25 pt, up to 1.7× the 3.06 pt median. On p6 and p7 the relation spaces in `t_BLAS = 1` and `R_GiB = 24.0` stretch visibly. | Tectonic (XeTeX) has no font expansion, so rephrase locally, starting with `04:62`, `03:191–192`, `05:200`, `07:34` and `07:45`. A house-level option is to give `\thickmuskip` less stretch so relations do not balloon in loose lines. |
| m4 | A1, A6 | p1, p3, p6, p8, p20, p24, p25, p43 | T8 `05:183`, `05:186`; `05:203`; `00:25`, `01:99`, `02:45`, `03:37`; `figures/fig3_host.py:90`; `figures/p03_common.py:97` | Precision drifts. T8's Max column prints 120.9 and 148.2 (`table-format=3.1`), while T9 (`05:227`, `05:231`), T14 (`08:108`, `08:133`), T15 (`08:157`, `08:163`) and `08:86` print 120.92 and 148.20. The text says "148.2 min" at `05:203` and "148.20 min" at `08:86`. "1.0–2.87 cores" mixes one and two decimals. | Use two decimals throughout: `table-format=3.2` in T8, "148.20" at `05:203`, and "1.00–2.87" in all six places, including the figure label. |
| m5 | A7 | p36–p41 | `../../_design_system/master_references.bib` | Metadata slips. Lost capitals: [47] `:500` "Justice or prejudice? quantifying…", [58] `:406` "MAD? a look", [63] `:306` "…? a critical", [65] `:2868` "Web content accessibility guidelines". [31] `:419` and [53] `:441` print both a URL and "arXiv preprint arXiv:…". Venue labels vary: "(ICLR 2024)" / "(ICLR 2025)" / "(ICLR)", "(NeurIPS 2024)" / "(NeurIPS)", "(ICML 2025)" / "(ICML)". The long series note (`:28`, `:39`, `:50`, …) prints 15 times and costs about a page. | Brace `{Q}uantifying`, `{A} Look`, `{A} Critical` and `{Web Content Accessibility Guidelines}`. Keep one locator per entry. Choose one venue-label form. Shorten the series note. The bib is shared, so coordinate with the other papers. |
| m6 | A1 | p21 | `05:73`, `05:75` | The T6 header stacks "429" over "cnt", which is cryptic. | "HTTP 429" over "(count)". |
| m7 | A1 | p22, p30, p44, p46 | `05:123`, `06:185`, `08:104`, `08:181`, `08:206`, `08:215–216` | Commit abbreviations mix lengths: `744e8cc0` and `14990fa5` have 8 characters, every other SHA has 7. | Use 7 characters throughout (`744e8cc`, `14990fa`) if unambiguous in their repositories, or 8 everywhere. |
| m8 | A5 | p45 | `08:149` | The T15 caption says "Six of the seven…" and then "all 7 tail runs". | Use one form: "six of the seven … all seven". |
| m9 | A1 | p3, p29 | `main.tex:21–22` | `\tksub` and `\tksup` call `\fontsize` at 72 % of the base size. This is not a fit hack, but it causes the sub-7 pt text in m18. | Raise to at least 80 % (see m18). |
| m10 | A2 | p23 | `05:151` | The §5.3 heading wraps and leaves the single word "contention" on its second line. | Shorten it to fit one line, e.g. "Natural experiment: overnight versus afternoon load". Check the fit after the change. |
| m11 | A2 | p25 | `05:174` | The T8 caption's last line holds only "reports.". | Trim the caption by a few words. |
| m12 | A2 | p30 | `06:175` | T11's first two columns, `P{0.10\linewidth}` and `P{0.11\linewidth}`, are narrow, so their cells run ragged and tall. | Widen both to about 0.14–0.15 `\linewidth` and narrow the `L` columns. |
| m13 | A2, A5 | p44 | `08:98`, `08:117` | The T14 header says "Key event (unmarked: steady blind convergence)", but those rows print "—". One cell reads "429 cliff (130) \& shed". | Change the header to "(—: steady blind convergence)" and write "and" in the cell. |
| m14 | A2 | p42 | T12, `08:12–44` | Stacked sub- and superscripts give T12 uneven row heights. | Add a uniform strut to every row, or set `\arraystretch` for this table. |
| m15 | A2 | p45 | `08:157–163`, note `08:167` | The same note a is attached to all seven rows. | Add a "Size (B)" column and drop the note. |
| m16 | A4 | p18 | `04:111` | T3 note a repeats the body's statement that the counts are lower bounds. | Keep one of the two. |
| m17 | A4 | p42–p43 | `08:54`, `08:58` | The body sentence restates the T13 caption almost word for word. | Delete the body sentence, or use it to say what the caption does not (see m31). |
| m18 | A3 | p3, p14, p20, p24, p29 | `figures/p03_common.py:678–680`, `:756`; `main.tex:21–22` | Figure text below the 7 pt house floor: mathtext scripts at 4.9 pt and 5.6 pt, `\tksub` at 5.02 pt (5.74 pt bold), Inconsolata tokens at 6.55 pt. | For digit subscripts (P₁–P₅, S₁, S₂) use Inter's subscript digits (U+2081–2085, present in Inter) instead of mathtext `c.sub`. Raise `\tksub`/`\tksup` to at least 80 %. Set code tokens at 7 pt. Extend the audit at `:756` to check effective script size (at least 5.5 pt). |
| m19 | A3 | p24 | `figures/fig4_campaign.py:149`, `:161` | In Fig 4a the rotated y-labels "turnaround (min)" and "launches (count)" stack with about 0.1 in between and read as one label. | Increase the gap between the two sub-axes so the labels separate by at least 0.2 in, and align them with `fig.align_ylabels`. |
| m20 | A3 | p24 | `figures/fig4_campaign.py:321–326` (target centre 4.0 % at `:326`) | The "Carbon 32.00" label sits about 0.04 in from the Opus dashed line. | Move the label's target (e.g. 10–12 %) for at least 0.06 in of clearance. |
| m21 | A3 | p29 | `06:95`, `06:104`, `06:114` (1.32 in), `06:125` (0.84 in) | Fig 5 card titles do not share a baseline. The cards are centre-anchored with a minimum height, so contents of different lengths centre at different heights. | Top-align card contents (e.g. `\parbox[t]` or a fixed `text height`) and keep the minimum height, so titles share one baseline. |
| m22 | A3 | p14 | `figures/fig2_rpm.py:138`, `:157`, `:218`; caption `03:199–203` | The grey band labelled "envelope 55–75" is not named in the Fig 2 caption. It is defined only in the text, on p11 (`03:116`). | Add one clause to the caption. |
| m23 | A5 | p42 | `08:9`; T12 `08:37`, `08:41` | The text lists the evidence classes as "host telemetry … hidden quota", while T12 names them "Workstation telemetry" and "Unobservable quota". | Use T12's names in the text. |
| m24 | A5, A6 | p4, p19–p21 | `01:231`; `05:9`, `05:16`, `05:57`, `05:64`, `05:68`; tnotes `05:82–83`; `05:167` | S1 (captured 11:50:59) and S2 (18:44:10) are called "afternoon" snapshots. Neither time is afternoon in the ordinary sense, and S2 falls two minutes after Phase 4's stated end (18:42). | Call them "daytime contention snapshots S1 and S2" with their times, and say whether S2 belongs to Phase 4. |
| m25 | A5 | p12 | `03:192` | "an exact 10.0×–13.3× convoy penalty" pairs "exact" with a range. | Drop "exact". |
| m26 | A5 | p25 | `05:242` | "all 10/10 blind snapshot rounds where both Gemini seats awarded 10/10" uses 10/10 for both a count and a score. | "in all ten blind snapshot rounds in which both Gemini seats scored 10/10, Opus was the sole blocker". |
| m27 | A5 | p23, p25 | `05:164`; T8 note b `05:191` | "90–130 → 95" puts an arrow in prose. | "rising from 90 to 130 and settling at 95". |
| m28 | A6, A8 | p3, p11, p17, p32 | `01:222`, `03:116`, `05:61`, `06:162`, `07:18`; Invariant 4 `04:83` | The paper repeats a "45–80 policy band", but Invariant 4 states only `W_LLM ≤ 80` (target 55–75). The status of the lower bound of 45 is never stated. | Put the 45 floor in Invariant 4, or say once that it is advisory (under-use) and not a health regime. |
| m29 | A5 | p15, p28 | `04:35`; `06:50`, `06:51` | The Invariant 2 statement is one 47-word sentence, the only non-list sentence over the A5 limit of 45. Two list items run 76 and 57 words (exempt). | Split `04:35` into two sentences. Optionally split `06:50` and `06:51`. |
| m30 | A6 | p17, p25 | `04:79`; `05:208` | "193 complete triplets" (citing tk2026p01) sits beside *N* = 188 three-seat triplets in this campaign. | Name both populations explicitly. |
| m31 | A6, A8 | p43 | `08:49`, `08:58`, `08:76` | T13 checks *N* × *m_R* / 1024 against Total, but `08:49` defines *m_R* as total/*N*. The Error column therefore measures only rounding. P1's Total (2.02) is itself derived from *m_R* (note a), so its 0.07 % is circular. The operator's raw 2.10 GiB differs by about 3.9 %. Note a also mixes units: 116.7 MB/agent × 18 is 2.10 **GB**, while 2.10 GiB/18 is 125.3 MB (119.5 MiB). | Retitle T13 and its caption as a rounding and unit-consistency check. Report the raw P1 total and its 3.9 % gap. Correct the unit in note a. |
| m32 | A8 | p17 | `04:83` | The regimes are called "exhaustive" and read as exclusive, but they overlap. `W_LLM ≥ 130` with `load_1m ≥ 15` and zero HTTP 429s meets both Yellow ("load ≥ 15 with zero 429s") and Red ("W ≥ 130"). | State a precedence (Red over Yellow over Green), or make the conditions disjoint. |
| m33 | A5 | p44 | `08:130` | "Three ≥2.0 h tails (tk1/cad-spec R10, dog1/cad-docs R9)" lists two slices for three tails. | Name dog1 R9's two seats (Opus and Carbon). |
| m34 | A8 | p32, p23–p25 | `07:35`; `05:164–170`; T8 | Phase 2 against Phase 4 medians (26.66 against 35.51 min; *n* = 47 against 131) is reported with no interval or test, although the slice mix differs between phases. | Add a bootstrap 95 % CI on the median difference or a Mann–Whitney *U* test, plus a slice-stratified comparison. |
| m35 | A6 | — | `figures/figure_manifest.json` | The hero entry (`figures[0]`) lacks the `cited_in.manuscript_source` ("inline TikZ") field and the standalone-mirror caveat that the pipeline entry (`figures[4]`) has. Notes still carry process text ("R4 visually inspected…"). | Give the hero entry the same fields as the pipeline entry, and replace process notes with provenance. |

### Observation (for the coordinator and Carbon)

**O1 (A6, process). The paper is not in the repository at the reviewed commit.**

- At HEAD `181f51da3daaa14862d1387014be26ce0ac126b4`, `git status` lists `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/` as untracked.
- `evidence/` and `raw_materials/` are empty, so the telemetry numbers trace only to constants in `figures/p03_common.py`.
- §4 requires convergence "on one blind pass at a single commit", and §5 D-FACT traces against "repository code or data at the reviewed commit".
- **Recommendation.** Before the converging pass, commit the paper directory together with an evidence extract: the logged snapshots and the report inventory with timestamps.

## Axis scores

Scores for A4–A8 are this seat's provisional reads. The owning seats (Neon, Carbon, Reviewer-2) score those axes, and the coordinator should prefer their numbers.

| Axis | Owner | Weight | Score | Basis | Main findings |
|---|---|---|---|---|---|
| A1 Typography and typesetting | Opus | 0.10 | **9.0** | own | Faces, dashes, units, booktabs and siunitx are book-grade. Against that: M1, m1, m2 (breaks at line ends), m3 (16 loose lines), m4 (precision drift), m6, m7, m9. |
| A2 Layout, hierarchy and whitespace | Opus | 0.10 | **9.1** | own | All 22 floats are inside their window, callouts stay within the ration, hierarchy is clean and the grid is untouched. Against that: M2, m10–m15. p34's short page is accepted. |
| A3 Figures, plates and data graphics | Opus | 0.15 | **9.0** | own | House style, direct labels, quantity (unit) axes, takeaway-first captions. Against that: M3 (notation patched in captions), m18 (sub-7 pt scripts), m19–m22. |
| A4 Narrative architecture | Neon | 0.10 | 9.3 | provisional | The question → model → invariants → evidence → architecture → limits line is straight, and every section earns its place. Against that: m16 and m17 restate, and Appendix E runs long. |
| A5 Sentence-level clarity and voice | Neon | 0.10 | 9.0 | provisional | Mean sentence length is 23.9 words (passes). Against that: m8, m23–m27, m29, m33. |
| A6 Evidence fidelity, reproducibility and hardware honesty | Carbon | 0.20 | 9.0 | placeholder | The honesty statement is exact, evidence classes are tabulated (T12), and the arithmetic survives. Against that: M4, m24, m28, m30, m31, m35, O1. |
| A7 Citation accuracy and coverage | Carbon | 0.10 | 9.5 | placeholder | I did not compute F1. 9.5 is a valid §8 value (0.95 ≤ F1 < 0.98). m5 lowers precision slightly. |
| A8 Technical rigour and adversarial robustness | Reviewer-2 | 0.15 | 9.0 | provisional | Five minor objections are open (below), so §9 caps A8 at 9.0. |

### to_reach_10 by axis

- **A1.** Protect every numeric range and relation with `\mbox` or a `\tkrange` macro (M1, m1, m2). Use two decimals for every quantity reported in two places (m4). Use one SHA length (m7). Rewrite the T6 header (m6). Rephrase the five loosest paragraphs (m3).
- **A2.** Restructure the T4 campaign row (M2). Fit the §5.3 heading on one line (m10). Trim the T8 caption (m11). Widen T11's first two columns (m12). Fix the T14 header and cell (m13). Add struts to T12 (m14). Give T15 a size column (m15).
- **A3.** Use one symbol per concept in figures and text, then delete the three caption patches (M3). Bring all rendered figure text up to the house floor and make the audit measure the effective script size (m18). Separate the Fig 4 labels (m19, m20). Top-align the Fig 5 cards (m21). Name the envelope band in the Fig 2 caption (m22).
- **A4.** Remove the restatements (m16, m17). Cut Appendix E down to provenance.
- **A5.** Fix the terms and phrasing in m8, m23–m27 and m33. Split `04:35` (m29).
- **A6.** Reconcile the report counts (M4) and the triplet populations (m30). State the snapshot times precisely (m24). Settle the policy floor (m28). Reword T13 (m31). Give the manifest entries matching fields (m35). Commit the paper with an evidence extract (O1).
- **A7.** Carbon computes F1 (target ≥ 0.98). Fix the m5 metadata.
- **A8.** Resolve or rebut objections 1–5.

**weakest_section:** `sections/05_empirical_scaling_evaluation.tex`. It carries the most findings: M1 (`05:249`), M4 (`05:141`, `05:145`), m4, m6, m10, m11, m24, m26, m27 and m30.

## Reviewer-2 read (provisional, for A8)

### Top five objections (all minor, all open)

| Rank | Severity | Location | Objection | Would resolve |
|---|---|---|---|---|
| 1 | minor | `07:35`; `05:164–170`; T8 (`05:174`) | The natural-experiment contrast reports no interval and no test: Phase 2 median 26.66 min (*n* = 47) against Phase 4 median 35.51 min (*n* = 131), +33.2 %. The paper admits confounding by calendar time and slice mix (`07:35–36`) but never quantifies it, so the +33.2 % could be a composition effect. | A bootstrap 95 % CI on the median difference, or a Mann–Whitney *U* test, plus a slice-stratified or matched-slice comparison. |
| 2 | minor | `05:141`; `04:80`; `04:88`; `05:145` | Report counts do not reconcile: 606 (T3), 609 (lock inventory) and an implied 608 (from 811 − 203). T3's adoption rates depend on the denominator (M4). | One timestamped inventory, an explicit decomposition of 811, and a stated denominator for T3. |
| 3 | minor | `08:49`; `08:58`; `08:76` | T13 is presented as a reconciliation but is a rounding identity, because *m_R* is defined as total/*N*. The P1 agreement is circular, the raw 2.10 GiB differs by about 3.9 %, and note a mixes GB with GiB (m31). | Retitle T13 as a unit-consistency check, report the raw P1 figure and its gap, and fix the unit. |
| 4 | minor | `04:83` | The Invariant 4 regimes are called exhaustive but overlap. At `W_LLM ≥ 130`, `load_1m ≥ 15` and zero 429s, both Yellow (hold new waves) and Red (cancel threads) apply, so the policy is ambiguous where it matters most (m32). | A precedence rule, or disjoint conditions. |
| 5 | minor | `05:145`; `07:34`; tnote `05:133` | The turnaround statistics use only the 584 single-attempt reports and drop the 9 in-flight and 16 retried paths. Those are the slowest or most disturbed runs (the retries were relaunched during the 15:37 transition), so the medians and tails are right-censored and biased downward, most of all in Phase 4. The omission is acknowledged (`07:34`) but not bounded. | Censored estimates (Kaplan–Meier median, treating the 9 in-flight paths as censored at the 18:58:26 lock), or bounds that include the retries' total elapsed time. |

None of these would overturn the central claim: separating compute-capped verification from RPM-governed reasoning removes thrash on this host. They weaken specific supporting numbers, so all are minor under §9.

### Attacked and survived

Each of these was recomputed from the numbers in the paper, and each holds:

- 209 + 209 + 207 = 625 dispatches (`05:91`).
- 206 × 3 + 1 × 2 + 5 × 1 = 625, and 206 + 1 + 5 = 212 sub-batches.
- 212 / 31.10 h = 6.82 sub-batches per hour, and 625 / 31.10 h = 20.10 seats per hour (`05:138`).
- 16 / 625 = 2.56 % (T4, `04:139`) and 16 / 643 = 2.49 % (`05:250`). 643 = 627 + 16.
- 609 = 584 + 9 + 16 (`05:145`).
- Seat ranks over 188 triplets: 154 + 18 + 16 = 188 (first) and 10 + 66 + 112 = 188 (last). All the percentages (81.9 %, 5.3 %, 9.6 %, 35.1 %, …) check (`05:210`, `05:236`).
- 35.51 / 26.66 = +33.2 %; 43.28 / 28.13 = +53.9 %; 70.23 / 40.29 = +74.3 %; 6/7 = 85.7 % (`05:168–170`).
- 2426.5 / 130.6 = 18.6×; 2426.5 / 100.1 = 24.24× and 2426.5 / 85.2 = 28.48×, reported as "24.2×–28.5×" (`03:56`).
- Appendix B: 2426.5 MiB = 2.370 GiB; 2426.5 MB = 2.260 GiB; 8.40 / {2.370, 2.260, 2.43} = {3.54, 3.72, 3.46}. The floor is 3 under every reading (`08:52`).
- Every T13 row product *N* × *m_R* / 1024 matches its Total within the stated error. (By construction; see m31.)
- T14 column sums give 625 dispatches, 212 batches and 584 completions.
- T3 percentages recomputed over 606 match their cells.

## Overall score (§3)

    weighted = 0.10(9.0) + 0.10(9.1) + 0.15(9.0) + 0.10(9.3) + 0.10(9.0) + 0.20(9.0) + 0.10(9.5) + 0.15(9.0)
             = 0.900 + 0.910 + 1.350 + 0.930 + 0.900 + 1.800 + 0.950 + 1.350
             = 9.09
    cap      = min(score) + 0.5 = 9.0 + 0.5 = 9.5
    overall  = min(9.09, 9.5) = 9.09   (9.1 to one decimal)

**Sensitivity.**

| Scenario | Weighted |
|---|---|
| A7 = 9.0 instead of 9.5 | 9.04 |
| A7 = 10 | 9.14 |
| A4–A8 all at 9.5, A1–A3 unchanged | 9.34 |

Even if every other axis rose to 9.5, the paper would stay below the bar. Convergence needs A1–A3 at 9.5 or more, which means closing M1–M3 and most of m1–m22.

## Convergence checklist (§4)

| # | Condition | Status |
|---|---|---|
| 1 | Every pre-gate check passes | ✅ 10/10 |
| 2 | No open blocking defect | ✅ 0 filed (M4 escalates to D-FACT if Carbon's trace fails) |
| 3 | Every axis ≥ 9.0 | ✅ lowest is 9.0 (A1, A3, A5, A6, A8; A5, A6 and A8 provisional) |
| 4 | Overall ≥ 9.5 | ❌ 9.09 |

## Verdict

**NEEDS_REVISION.** Overall 9.09 (weighted 9.09, cap 9.5). 0 blocking defects. Gates 10/10.

### Fix order (highest value first)

1. **M4 and O1.** Reconcile 606, 609 and 811. Commit the paper with an evidence extract. (A6 carries weight 0.20, and this is the only finding that can become blocking.)
2. **M3.** One notation across figures and text; delete the three caption patches.
3. **M1, m1, m2.** A `\tkrange` macro and `\mbox` on relations, then re-run the line-end scan.
4. **M2.** Restructure the T4 campaign row.
5. **m31, m32, m34** (objections 1, 3 and 4), plus censoring bounds (objection 5).
6. **m4.** Two decimals everywhere, including T8 and the figure label.
7. **m18.** Bring figure scripts up to the house floor and teach the audit to check them.
8. **m19–m22.** Figure spacing, alignment and caption completeness.
9. **m10–m17.** Heading, caption and table polish.
10. **m5.** Bibliography metadata, coordinated because the bib is shared.
11. **The rest:** m3, m6–m9, m23–m30, m33, m35.

## Scorecard fragment (tk-scorecard/1 subset, Opus seat)

`pass`, `panel` and `citation_f1` are left for the coordinator and Carbon. A4–A8 carry this seat's provisional values under their owners' names. Paths are relative to the repository root.

```json
{
  "schema": "tk-scorecard/1",
  "paper": "tk2026p03",
  "commit": "181f51da3daaa14862d1387014be26ce0ac126b4",
  "pregate": {
    "G1": {"pass": true, "detail": "cold, warm and second warm tectonic builds exit 0; 0 warning/error lines; 0 log-pattern matches"},
    "G2": {"pass": true, "detail": "Figs 2-4 vector, 6.50 in wide at a=d=1; hero 6.50x3.25 in and Fig 5 6.50x3.20 in inline TikZ; no raster, JPEG, SMask, scale= or height="},
    "G3": {"pass": true, "detail": "0 path matches in tex, bib, json, figure scripts and PDF metadata"},
    "G4": {"pass": true, "detail": "0 banned or leakage terms; 'first' x11 ordinal; 'lightweight' quantified"},
    "G5": {"pass": true, "detail": "tk tokens only; figure Creator tk_plot_style 1.0; no forbidden hex"},
    "G6": {"pass": true, "detail": "tkhonesty with tkhardwarestatement at main.tex:58-60, p2, before section 1; no plates"},
    "G7": {"pass": true, "detail": "26/26 labels cited (5 figures, 17 tables, 4 invariants); no tkplaceholder"},
    "G8": {"pass": true, "detail": "tk_plot_style.py --audit exit 0: 73 checks, 0 failed"},
    "G9": {"pass": true, "detail": "validate_bib.py exit 0: 255 entries, 0 duplicates; 67 cited keys = 67 bibitems"},
    "G10": {"pass": true, "detail": "Libertinus Serif, Serif Display and Math, Inter, Inconsolata embedded as Type0; 0 Type 3; no 'not found' line"}
  },
  "axes": {
    "A1": {"owner": "opus", "score": 9.0,
      "findings": [
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex", "line": 14, "page": 8}, "note": "M1: numeric ranges break at the en dash (also 03:56, 04:15, 05:249, 07:19)", "deduction": 0.4},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 183, "page": 25}, "note": "m4: precision drift 120.9/148.2 against 120.92/148.20; m1, m2, m3, m6, m7 minor", "deduction": 0.6}
      ],
      "to_reach_10": "Protect ranges and relations (M1, m1, m2); two decimals throughout (m4); one SHA length (m7); T6 header (m6); rephrase loosest paragraphs (m3).",
      "weakest_section": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex"},
    "A2": {"owner": "opus", "score": 9.1,
      "findings": [
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex", "line": 139, "page": 18}, "note": "M2: T4 campaign row multicolumn distorts column spacing", "deduction": 0.4},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 151, "page": 23}, "note": "m10-m15: one-word heading line, one-word caption line, narrow T11 columns, T14 header, T12 row heights, T15 repeated note", "deduction": 0.5}
      ],
      "to_reach_10": "Restructure T4 campaign row (M2); fix m10-m15.",
      "weakest_section": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex"},
    "A3": {"owner": "opus", "score": 9.0,
      "findings": [
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/figures/fig2_rpm.py", "line": 98, "page": 14}, "note": "M3: figure notation L* and italic L_V/L_R differ from body L-star and script L; patched in captions 01:223, 03:200, 06:153", "deduction": 0.5},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/figures/p03_common.py", "line": 756, "page": 14}, "note": "m18: rendered scripts 4.9-6.55 pt below the 7 pt floor; audit checks base size only; m19-m22 spacing and caption nits", "deduction": 0.5}
      ],
      "to_reach_10": "One notation across figures and text, delete caption patches (M3); script sizes and audit (m18); m19-m22.",
      "weakest_section": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex"},
    "A4": {"owner": "neon", "score": 9.3,
      "findings": [
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex", "line": 54, "page": 42}, "note": "Provisional Opus read. m16, m17: body text restates T3 note and T13 caption", "deduction": 0.7}
      ],
      "to_reach_10": "Remove restatements (m16, m17); cut Appendix E to provenance.",
      "weakest_section": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex"},
    "A5": {"owner": "neon", "score": 9.0,
      "findings": [
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex", "line": 35, "page": 15}, "note": "Provisional Opus read. Mean 23.9 words passes; 04:35 is 47 words; term drift m23, m24; phrasing m8, m25-m27, m33", "deduction": 1.0}
      ],
      "to_reach_10": "Fix m8, m23-m27, m33; split 04:35 (m29).",
      "weakest_section": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex"},
    "A6": {"owner": "carbon", "score": 9.0,
      "findings": [
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 141, "page": 22}, "note": "Placeholder. M4: 811 implies 608 council reports against 606 (04:80) and 609 (05:145); escalate to D-FACT if the trace fails", "deduction": 0.6},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex", "line": 76, "page": 43}, "note": "m31: T13 reconciliation is a rounding identity; GB/GiB mix in note a; O1: paper untracked at commit, evidence directories empty", "deduction": 0.4}
      ],
      "to_reach_10": "Reconcile counts (M4) and populations (m30); m24, m28, m31, m35; commit paper with evidence extract (O1).",
      "weakest_section": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex"},
    "A7": {"owner": "carbon", "score": 9.5,
      "findings": [
        {"where": {"file": "_design_system/master_references.bib", "line": 500, "page": 40}, "note": "Placeholder; F1 not computed by this seat. m5: casing, duplicate locators, venue-label drift, repeated series note", "deduction": 0.5}
      ],
      "to_reach_10": "Carbon computes F1 >= 0.98; fix m5.",
      "weakest_section": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/02_related_work.tex"},
    "A8": {"owner": "reviewer2", "score": 9.0,
      "findings": [
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/07_limitations_and_conclusion.tex", "line": 35, "page": 32}, "note": "Provisional. Five minor objections open; section 9 caps A8 at 9.0", "deduction": 1.0}
      ],
      "to_reach_10": "Resolve or rebut objections 1-5 (m34, M4, m31, m32, censoring bounds).",
      "weakest_section": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex"}
  },
  "defects": [],
  "objections": [
    {"rank": 1, "severity": "minor", "where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/07_limitations_and_conclusion.tex", "line": 35, "page": 32}, "objection": "Phase 2 vs Phase 4 median contrast (26.66 vs 35.51 min, n=47 vs 131) has no interval or test; confounding acknowledged but unquantified.", "would_resolve": "Bootstrap 95% CI on the median difference or Mann-Whitney U, plus slice-stratified comparison.", "status": "open"},
    {"rank": 2, "severity": "minor", "where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 141, "page": 22}, "objection": "Council report counts 606, 609 and implied 608 (from 811) do not reconcile; T3 denominator unclear.", "would_resolve": "One timestamped inventory, explicit 811 decomposition, stated T3 denominator.", "status": "open"},
    {"rank": 3, "severity": "minor", "where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex", "line": 58, "page": 43}, "objection": "T13 reconciliation is a rounding identity since m_R = total/N; P1 agreement circular; GB/GiB mix in note a.", "would_resolve": "Retitle as unit-consistency check; report raw P1 total and 3.9% gap; fix unit.", "status": "open"},
    {"rank": 4, "severity": "minor", "where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex", "line": 83, "page": 17}, "objection": "Invariant 4 regimes called exhaustive but overlap at W>=130, load>=15, zero 429s (Yellow and Red both apply).", "would_resolve": "Precedence rule (Red > Yellow > Green) or disjoint conditions.", "status": "open"},
    {"rank": 5, "severity": "minor", "where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 145, "page": 23}, "objection": "Turnaround statistics drop 9 in-flight and 16 retried paths, right-censoring the slowest runs and biasing Phase 4 medians and tails downward.", "would_resolve": "Kaplan-Meier median with in-flight paths censored at the lock, or bounds including retries' elapsed time.", "status": "open"}
  ],
  "overall": {"weighted": 9.09, "cap": 9.5, "reported": 9.09},
  "converged": false,
  "notes": "Opus seat, round 5, blind. main.pdf sha256 c151bd13d16ca3d68ed033f4cebbd0c9b749051d62443ea3215049a56c460d1c. A4-A8 are provisional Opus reads. Paper directory untracked at commit (O1)."
}
```


## Side-effect attestation

Checked after the report body was finished, and again after the scratch mirror was deleted.

| Check | Result |
|---|---|
| `__pycache__` under the paper directory (excluding `reviews/`) | none |
| `__pycache__` under the scratch mirror (before deletion) | none |
| `_design_system/` (16 entries: the directory, `__pycache__/` and its 4 `.pyc` files, and 10 source files; sizes and mtimes) | identical to the pre-audit baseline, both before and after the mirror was deleted |
| Files in the paper directory (excluding `reviews/`) newer than the baseline | none |
| Files in `_design_system/` newer than the baseline | none |
| `main.pdf` SHA-256 | `c151bd13d16ca3d68ed033f4cebbd0c9b749051d62443ea3215049a56c460d1c`, unchanged |
| `tk_series.sty` in the paper directory | still a symlink to `../../_design_system/tk_series.sty` |
| Papers repository HEAD | `181f51da3daaa14862d1387014be26ce0ac126b4`, unchanged |
| Files written in the repository | this report only |
| Files read in `reviews/` | none other than this report |

All builds, gate scripts and scans ran in a scratch copy outside the repository. `_design_system` was symlinked into that copy and only read. Python ran as `python -B` with `PYTHONDONTWRITEBYTECODE=1`, and PDFs were read with `pymupdf`. Before deleting the scratch copy, its two symlinks were unlinked first, so `rm -rf` could not follow them.
