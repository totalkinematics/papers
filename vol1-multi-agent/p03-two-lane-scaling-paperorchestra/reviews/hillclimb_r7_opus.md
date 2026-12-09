# Round 7 blind review: Opus seat (A1–A3, G1–G10), tk2026p03

| Field | Value |
|---|---|
| Paper | `tk2026p03` (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra/`) |
| Commit | `592be95b0cea6accf5fb5fb9b318371449860feb` |
| Reviewed PDF | `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.pdf`, 47 pages, SHA-256 `f2c92739bc9b3b4ae91f05232bec09ac810595cc2a94cdb327b6d6800b66adf5` (checked at start and end; unchanged) |
| Seat | Opus: A1 Typography, A2 Layout, A3 Figures and plates; pre-gates G1–G10 |
| Blindness | No other review, score or seat output was opened, listed or searched. |
| Rubric | `_design_system/visual_rubric.md` (§3 scoring, §4 convergence, §5 defects, §6 pre-gate, §7 axis guides) |

**Method.**
- Tectonic 0.17.0 builds of the working tree (cold cache, literal ×2, warm) and of the commit tree (`git archive 592be95`).
- All 47 pages read at 150 dpi; Figures 1–5 read in tiles at 250–300 dpi.
- PyMuPDF forensics on the reviewed PDF:
  - interword gaps measured between non-space glyphs (prose median 0.277 em)
  - runt and hyphen-run detection
  - first mention against float page and y position
  - caption extents
  - a text-on-text overlap scan of every figure
  - a decompressed-stream path scan
- `tk_plot_style.py --audit`, `validate_bib.py`, and a label/citation cross-check.
- All scratch work ran outside the repository and was deleted at exit. No paper, figure, PDF or `_design_system/` file was changed.

**Path convention.** Paths in prose are relative to `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/` unless they begin with `_design_system/`. Section files are abbreviated by number: `05:138` means `sections/05_empirical_scaling_evaluation.tex`, line 138.

| Key | File |
|---|---|
| `00` | `sections/00_meta_and_abstract.tex` |
| `01` | `sections/01_introduction.tex` |
| `03` | `sections/03_two_lane_capacity_model.tex` |
| `04` | `sections/04_workstation_invariants.tex` |
| `05` | `sections/05_empirical_scaling_evaluation.tex` |
| `06` | `sections/06_multi_family_paperorchestra.tex` |
| `07` | `sections/07_limitations_and_conclusion.tex` |
| `08` | `sections/08_appendices.tex` |

---

## 1. Verdict: NEEDS_REVISION

| Axis | Weight | Score | Weighted |
|---|---|---|---|
| A1 Typography and typesetting | 0.10 | **8.6** | 0.86 |
| A2 Layout, hierarchy and whitespace | 0.10 | **8.8** | 0.88 |
| A3 Figures, plates and data graphics | 0.15 | **9.0** | 1.35 |
| Seat total | 0.35 | | 3.09 of 3.50 |

This seat alone sets the cap: min(8.6, 8.8, 9.0) + 0.5 = **9.1**. The reported overall cannot exceed 9.1, whatever A4–A8 score.

| §4 condition | Status |
|---|---|
| 1. Every pre-gate passes | **Fails.** G1 fails on a clean checkout of the commit (D001). |
| 2. No open blocking defect | **Fails.** D001 is open. |
| 3. Every axis ≥ 9.0 | **Fails.** A1 is 8.6 and A2 is 8.8. |
| 4. Overall ≥ 9.5 | **Fails.** The cap holds it at 9.1 or below. |

---

## 2. Blocking defects

| ID | Class | Where | Filed by | Status |
|---|---|---|---|---|
| D001 | D-GATE (G1) | `main.tex:8` `\usepackage{tk_series}`; the `tk_series.sty` symlink is untracked | opus | open |

**D001: a clean checkout of the reviewed commit does not build.**
- **Reproduction.** Extract `git archive 592be95` and run `tectonic --keep-logs main.tex` in the paper directory. It exits 1 with `! LaTeX Error: File 'tk_series.sty' not found.`
- **Cause.** The package resolves only through the symlink `tk_series.sty -> ../../_design_system/tk_series.sty`. The symlink exists on disk but is untracked (`git status` shows `?? tk_series.sty`).
- **Confirmation.** With the symlink added to the extracted tree, the build passes and its log is byte-identical to the working-tree log.
- **Impact.** Anyone, or any CI job, that clones `592be95` hits this failure.
- **Fix.** Run `git add vol1-multi-agent/p03-two-lane-scaling-paperorchestra/tk_series.sty` (the same symlink p01 committed in `f6bf944`), commit, and re-run G1 from `git archive HEAD`. The PDF does not change.
- **Update after the review.** Commit `09c3c81`, which landed after the reviewed commit, tracks this symlink. A clean checkout of `09c3c81` builds, so D001 is fixed there (§12). It stays open in this scorecard, which is pinned to `592be95`.

No D-BOX, D-OVERLAP or D-LOG defects:
- Every log has zero G1-pattern hits.
- The overlap scan found no text-on-text intersection.
- Nothing crosses the [72, 540] pt text block or the running head.

---

## 3. Pre-gates

| Gate | Result | Detail |
|---|---|---|
| G1 Build | **FAIL** at the commit (passes in the working tree) | Working tree: exit 0, no `warning:` or `error:` line, zero log-pattern hits. Commit tree: exit 1, `tk_series.sty` not found (D001). |
| G2 Figures | PASS | Three vector `tk_plot_style` PDFs, placed by `\tkwidegraphic` at their native 6.5 in width (6.5 × 3.45, 6.5 × 2.85 and 6.5 × 5.15 in). The hero (`01:32`) and Fig. 5 (`06:67`) are TikZ inside the 6.5 in tier; Fig. 5 spans 73.7–538.4 pt. The PDF contains zero raster images. |
| G3 Paths | PASS | No absolute or home-relative path in `.tex`, `.bib` or `.json` files (including `figures/figure_manifest.json`) or in PDF metadata. Decompressed PDF streams are clean too. |
| G4 Lexicon | PASS | No banned or leakage term from §10 outside quotations, code and the bibliography. |
| G5 Palette | PASS | Only `tk` colour tokens are used. All three figure PDFs have Creator `tk_plot_style 1.0`. None of `6366F1`, `8B5CF6` or `FBF9F5` appears. |
| G6 Honesty | PASS | A `tkhonesty` box with `\tkhardwarestatement[monograph]` sits at `main.tex:64–66`, before §1 (p2). There are no plates, so no plate captions or sidecars are due. |
| G7 Cross-refs | PASS | All 55 labels are cited at least once; no `\tkplaceholder` remains. |
| G8 Style audit | PASS | `tk_plot_style.py --audit` exits 0 (73 checks, 0 failed). |
| G9 Bibliography | PASS | `validate_bib.py` exits 0 (255 entries). All 67 cite keys are in the master bibliography. |
| G10 Fonts | PASS | Table 17 (`08:225`, p47) lists Libertinus Serif, Libertinus Serif Display, Inter, Inconsolata (zi4) and Libertinus Math, each set in its own face. The log has no `not found` Info line. |

---

## 4. Build determinism

- The cold, literal (run twice) and warm builds all exit 0 with zero G1-pattern hits.
- Their logs are byte-identical (log SHA-256 prefix `c42de824`).
- The literal and warm builds render all 47 pages pixel-identical to the reviewed `main.pdf` at 100 dpi.
- The commit-tree build fails only because of D001. With the symlink restored, its log matches the others byte for byte.

---

## 5. A1 Typography and typesetting: 8.6

**What holds.**
- The faces are correct (G10). There is no faux bold, faux italic or substituted glyph.
- Captions measure 8.97 pt on the text measure (140–473 pt), including on wide floats. That is the house 9/12 role.
- Tables use booktabs rules only, with no vertical rules.
- Decimal alignment checks out in Tables 2, 4–9, 13 and 15.
- Maths uses a true minus, and ranges take an en dash through `\tkrange`.
- No hyphen-minus precedes a digit outside code. The only digit–hyphen–digit token is the ISO date `2026-12-08` on p1.
- 212 of 217 quantities go through `\tkqty`.
- About 20 % of line ends are hyphenated, but never more than two in a row.
- Widows and orphans cannot occur: `_design_system/tk_series.sty:765–768` sets the club, widow and display-widow penalties to 10000. None appears.
- Headings are in sentence case, and no two headings are stacked.

**Findings.**

| # | Where | Finding | Deduction |
|---|---|---|---|
| A1-1 | `05:138`, p22 | "6.82 sub-batches/h, 20.10 seats/h" uses plain interword spaces. The line at y ≈ 669 pt ends on "20.10", and the next line begins "seats/h)". Use `6.82\,sub-batches/h` and `20.10\,seats/h`. | 0.20 |
| A1-2 | `05:75`, Table 6, p21 | The load-average heads `{1m} {5m} {15m}` read as metres. Table 5 (`05:35`) heads the same quantity "(1 min)". Use `1\,\tkunit{min}`, `5\,\tkunit{min}` and `15\,\tkunit{min}`. | 0.15 |
| A1-3 | `03:161` (p13), `05:35` (p20), `05:83` (p21), `05:196` (p25), `08:148` (p46) | Interword ties where the house uses a thin space: "100~RPM ref." in the Table 2 panel head, "(1~min)" in the Table 5 head, and "105~s" in Table 6 note b, Table 8 note d and the Appendix text. Use `\tkqty{100}{RPM}`, `\tkqty{105}{\second}` and `1\,\tkunit{min}`. | 0.25 |
| A1-4 | `00:32` (p1), `03:207` (p14), `04:165` (p19), `05:168` (p23), `07:59` (p35) | Five one-word runts: "hill-climbing." ending the Keywords, "telemetry." ending the Fig. 2 caption, "post-snapshot.", "(n = 47).", and "acceptance." ending a playbook item. | 0.40 |
| A1-5 | see list | Loose lines, against a prose median gap of 0.277 em. The narrow boxes and captions take the worst of it:<br>• Fig. 2 caption: 0.517 em (`03:203`, p14)<br>• Invariant 2 box: 0.515 em, "…vokes the shared virtual environment's…" (`04:34`, p15)<br>• Invariant 3 box: 0.509 and 0.494 em (`04:65`, p16)<br>• Table 8 caption: 0.501 em (`05:177`, p25)<br>• Invariant 1 box: 0.463 em (`04:17`, p14)<br>• Table 2 caption: 0.454 em (`03:156`, p13)<br>• Body lines at 0.453 em on p26 (y ≈ 607 pt) and p9 (y ≈ 225 pt)<br>• Ten more at 0.44–0.45 em on p16, p19, p24, p33, p34 (×2), p35 and p44 (×2: "across all 13 logged slice keys…" and "(3.52 s) and a 9-seat tk1 burst…") | 0.30 |
| A1-6 | `04:91` (p18), `main.tex:76` (p37), `06:217` (p32), `03:112` (p11) | Four small items:<br>• Table 3 wraps all four columns with about 2 pt between rows.<br>• The bibliography breaks between volume and issue twice ("TOSEM, 25 / (1):1–29" and "Digital Technical Journal, 10 / (1):100–107"). The `\penalty0` in `unsrtnat` causes it; this is series-wide (S3).<br>• "Let" stands alone on a line before an unnumbered display.<br>• Eq. (5) (`eq:rpm_little`) runs to within about 10 pt of its tag. | 0.10 |
| | | **Total** | **1.40** |

Nit, no deduction: `08:232` "render as \tkqty{6.5}{in} PDFs" can be misread. "6.5 in wide PDFs" is clearer.

**to_reach_10.**
- Fix all seven number–unit pairs (A1-1 to A1-3).
- Rewrite the five runt paragraphs.
- Rephrase the loose box and caption lines to about 0.40 em or less.
- Give Table 3 row space (`\addlinespace`) or wider columns.
- Join "Let" to its display.
- Set eq. (5) over two lines.

**weakest_section.** Section 5 (`sections/05_empirical_scaling_evaluation.tex`).

---

## 6. A2 Layout, hierarchy and whitespace: 8.8

**What holds.**
- All floats are `[tbp]`. There are no geometry, float-parameter, `\vspace` or `\enlargethispage` rescues.
- There is no `\tkkeyfinding`.
- There is one `tkhonesty` box and there are four `tkinvariant` boxes: at most one per page, none nested.
- There are at most three heading levels, and no two headings are stacked.
- No two consecutive pages lack running text.
- The outer margins hold only hanging numbers, running heads and folios.
- Each use of the wide tier is justified: the hero, the multi-panel figures, Fig. 5 and the 7-column Table 14.

**Float placement.** Every float lands on the page of its first reference or the next (Δ ≤ 1), so the rubric rule holds. A letter page is 792 pt tall, so "upper half" means y < 396 pt.

| Δ | Floats |
|---|---|
| 0 | Fig. 1; Tables 1, 6, 7, 8, 10, 11, 13 and 15 |
| 1, mention in the lower half of the previous page (natural) | Fig. 2 (p13 y499 → p14), Fig. 3 (p19 y574 → p20), Fig. 4 (p23 y588 → p24), Fig. 5 (p29 y639 → p30); Tables 2 (p12 y468), 4 (p17 y588), 5 (p19 y544), 12 (p42 y673), 14 (p44 y510), 16 (p46 y441) and 17 (p46 y553) |
| 1, mention in the upper half of the previous page (late) | **Table 3** (mention `04:80`, p17 y ≈ 290 → p18) and **Table 9** (mention `05:222`, p26 y ≈ 339 → p27) |

**Findings.**

| # | Where | Finding | Deduction |
|---|---|---|---|
| A2-1 | `04:91` (Table 3, p18), `05:230` (Table 9, p27) | Two floats arrive a page after a first mention in the upper half of the previous page, so the reader must turn the page mid-argument.<br>• Table 3's wrapped cells make it too tall for the space left on p17 beside Invariant 4 and §4.5.<br>• Table 9's environment follows the itemize at `05:224–228`. It can move up beside its mention at `05:222`. | 0.40 |
| A2-2 | p17–p22 | Six floats sit on six pages (Tables 3–7 and Fig. 3). Float-only p18 (Tables 3–4) and float-only p20 (Fig. 3 and Table 5) bracket p19, the only text page between them, so the move from §4 to §5 reads in fragments. | 0.50 |
| A2-3 | `03:200`, p14 | p14 carries the wide Fig. 2, its nine-line caption, the start of §4.1 and the Invariant 1 box. Invariant boxes then fall on p14, p15, p16 and p17 in a row, so p14–p18 has no plain text page. The one-box-per-page limit still holds. | 0.20 |
| A2-4 | `08:87` (Table 14, p45), p47 | Float page p45 splits the Appendix C paragraph mid-sentence ("…shedding at / 02:00 EST"), and the paper closes on float-only p47 (Tables 16–17). Moving Table 14 later would make Δ = 2, so the fix belongs in the text, not the float. | 0.10 |
| | | **Total** | **1.20** |

**to_reach_10.**
- Unwrap or shorten Table 3 so that it fits on p17.
- Move the Table 9 environment above the itemize.
- Rebalance p17–p22 so that text pages alternate with float pages.
- Give p14 more running text, or cut the Fig. 2 caption to four or five lines.
- Reflow Appendix C so that p45 does not split a sentence.

**weakest_section.** Section 4 (`sections/04_workstation_invariants.tex`).

---

## 7. A3 Figures, plates and data graphics: 9.0

**What holds.**
- Inter at 6.97–8.0 pt only, 1.2 pt data lines, and the house cycle with its dash patterns and markers.
- Direct labels throughout and no legends. Fig. 4b's "▲ Opus" labels the actual Phase-1 tail point.
- Every axis is labelled "quantity (unit)". There are no chart titles, no top or right spines, and the grids are muted and dashed.
- The figures stay legible in greyscale and under simulated colour-vision deficiency.
- Every caption leads with its takeaway.
- The hero's memory bar is drawn to scale: segments are 34.9 %, 40.2 % and 24.8 % of its width, for shares of 35 %, 40 % and 25 %.
- At 1:1, the Fig. 3a/b clusters, the Fig. 2 "RAM cap" label, Fig. 4 and Fig. 5 are clean.
- There are no colour-mapped panels and no screenshots. The diagrams are TikZ in house colours.
- There are no plates, which is correct: the paper discusses no geometry.

**Findings.**

| # | Where | Finding | Deduction |
|---|---|---|---|
| A3-1 | `figures/fig2_rpm.py:98–103`, composed by `rich_text` (`figures/p03_common.py:707`), p14 | The Fig. 2a axis labels have doubled word gaps: 4.41 pt in "duration␣W_turn" and 5.61 pt in "agents␣L⋆", against 2.25 pt in every other axis label. Both gaps follow a text part with a trailing space (`"turn duration "`, `"concurrent agents "`), whose advance comes from the trailing-space correction at `figures/p03_common.py:745–752`. Set that advance to one Inter word space, and confirm by measuring. | 0.30 |
| A3-2 | `01:146` (hero, p3) | `${<}\,0.1$~core` sets "<0.1" in Libertinus Math serif digits beside Inter "61.1–130.6 MiB". Type `<0.1` in text mode, in the hero's sans face. The script ℒ lane symbols in Libertinus Math are fine. | 0.20 |
| A3-3 | `figures/p03_common.py:59`, `figures/fig2_rpm.py:90` and `:189`, `figures/fig3_host.py:168`, `figures/fig4_campaign.py:241` | Strokes outside the house width table (`_design_system/tk_plot_style.py:136–139`):<br>• `LW_STRUCT = 0.8` pt for reference lines and arrows<br>• marker edges of 0.9, 0.75 and 0.7 pt, against the house 0.6 pt<br>• 1.6 pt median bars<br>G8 passes only because the audit does not check these (S5). The hero's 0.7 pt `heroarrow` and `herolock` and its 1.1 pt dashed line (`01:36–39`, `01:139`) share the root cause. The 0.55 pt W̄ overbar (`figures/p03_common.py:818`) is part of a glyph and is not counted. | 0.20 |
| A3-4 | `figures/fig3_host.py:91` (p20), `figures/fig4_campaign.py:253` (p24), `figures/fig2_rpm.py:240` (p14) | Unary prefixes are spaced in the figures ("< 0.1 core", "≥ 2.0 h", "≈ 60 GiB") but tight in the text ("<0.1", "≥2.0 h"). Prefixes with a left operand ("CPU > 28.7×", "cliff ≈ 130") are correctly spaced. | 0.10 |
| A3-5 | `figures/fig4_campaign.py:262–264`, p24 | Fig. 4b's in-figure median / p90 / tails table repeats Table 8 on the next page: 29.57/51.75, 26.66/40.29, 28.40/48.23 and 35.51/70.23, with tails 1/0/0/6. Keep the numbers in one place; the figure can drop the columns and keep the distributions. | 0.20 |
| | | **Total** | **1.00** |

Note, no deduction: Fig. 4c plots the intra-round barrier spread on the seat-turnaround axis, and its axis label says so.

**to_reach_10.**
- Fix the Fig. 2a word gaps.
- Set the hero's "<0.1" in text mode.
- Bring strokes onto house widths, or add house tokens first (S5).
- Match the figures' prefix spacing to the text convention.
- Drop the duplicated numbers from Fig. 4b.

**weakest_section.** Section 3: Fig. 2 (`sections/03_two_lane_capacity_model.tex`, `figures/fig2_rpm.py`).

---

## 8. Paper-local versus shared items

**Paper-local items** (fix in this paper): D001 (commit the symlink) and every A1–A3 finding above.

**Shared `_design_system/` and series items.** None of these is charged to p03 beyond the findings above.

| # | Item | Suggested owner action |
|---|---|---|
| S1 | At `592be95` the `tk_series.sty` symlink was untracked in p02, p03, p09, p10, p11 and p12, and tracked in p01, p05, p06, p08, p14 and p15. Each untracked paper fails a clean-checkout build exactly as D001 does. Commit `09c3c81` tracks p03, p09, p10 and p12; p02 and p11 are still untracked. | Commit the p02 and p11 symlinks. |
| S2 | G1 in `_design_system/visual_rubric.md` §6 builds whatever is on disk, so an untracked dependency passes the build lane. | Run G1 on `git archive <commit>` (or a fresh worktree) so that it tests the commit under review. |
| S3 | `unsrtnat` puts `\penalty0` between the volume and "(issue)", which allows line breaks such as "25 / (1):1–29" (p37 here). | Ship a house `.bst` with a tie there; every paper loads `unsrtnat`. |
| S4 | `\tkfontreport` (`_design_system/tk_series.sty:710–722`) heads its table with `\tklabel` letter-spaced small caps ("ROLE", "RESOLVED FACE"), unlike the sentence-case heads of every other table. | Use plain sentence-case heads. |
| S5 | `LINE_WIDTHS_PT` (`_design_system/tk_plot_style.py:136–139`) has no token for reference lines, arrows or marker edges, and `--audit` does not check them. The TikZ styles (`_design_system/tk_series.sty:803–832`) have no arrow or node-frame token either. Papers improvise: p03 uses 0.7, 0.75, 0.8, 0.9, 1.1 and 1.6 pt. | Add the tokens and audit them. |

---

## 9. Prioritized fix list

1. **D001 (blocking at `592be95`):** commit `tk_series.sty`, then rebuild from `git archive HEAD`. Done in `09c3c81` and verified (§12).
2. **Units:** `05:138`, `05:75`, `03:161`, `05:35`, `05:83`, `05:196` and `08:148`.
3. **Line breaks:** the five runts, and the loose lines in boxes and captions (A1-4, A1-5).
4. **Floats** (A2-1 to A2-4):
   - Fit Table 3 on p17 and move Table 9 up.
   - Rebalance p17–p22 and lighten p14.
   - Reflow Appendix C.
5. **Figures** (A3-1 to A3-5): the Fig. 2a label gaps, the hero's "<0.1", house stroke widths, prefix spacing, and the duplicated numbers in Fig. 4b.
6. **Polish:** row space in Table 3, "Let" at `06:217`, the eq. (5) tag gap, and the wording at `08:232`.

---

## 10. Notes for other seats (not scored here)

- Table 3's caption (`04:93`) says the invariants "reached 61.4 % logged adoption across 606 `council-*.md` files". But 61.4 % is the largest single row, not an aggregate, so the caption overstates adoption (A5 clarity, A6 fidelity).

---

## 11. Scorecard fragment (Opus seat)

This fragment holds only this seat's keys. The coordinator merges them and fills in `pass`, `panel`, the other axes, `citation_f1`, `objections`, `overall` and `converged`.

```json
{
  "schema": "tk-scorecard/1",
  "paper": "tk2026p03",
  "commit": "592be95b0cea6accf5fb5fb9b318371449860feb",
  "notes": "D001 was fixed after the reviewed commit: 09c3c81 tracks the p03 tk_series.sty symlink, and a clean checkout of 09c3c81 builds with exit 0, a log byte-identical to the working-tree build and pixel-identical pages. Record D001 as fixed for any pass at 09c3c81 or later.",
  "pregate": {
    "G1": {"pass": false, "detail": "A clean checkout of 592be95 (git archive) fails: tectonic exits 1 with 'File tk_series.sty not found' because the tk_series.sty symlink is untracked (D001). The working tree builds with exit 0 and zero G1-pattern hits."},
    "G2": {"pass": true, "detail": "Three vector tk_plot_style PDFs at native 6.5 in width (6.5 x 3.45, 6.5 x 2.85, 6.5 x 5.15 in); hero and Fig. 5 are TikZ inside the 6.5 in tier; zero raster images; nothing outside 72-540 pt."},
    "G3": {"pass": true, "detail": "No absolute or home-relative path in .tex, .bib, .json or PDF metadata; decompressed PDF streams clean."},
    "G4": {"pass": true, "detail": "No section-10 banned or leakage term outside quotations, code and the bibliography."},
    "G5": {"pass": true, "detail": "Only tk colour tokens; all three figure PDFs have Creator tk_plot_style 1.0; none of 6366F1, 8B5CF6, FBF9F5."},
    "G6": {"pass": true, "detail": "tkhonesty box with tkhardwarestatement[monograph] at main.tex:64-66, before section 1 (p2); no plates."},
    "G7": {"pass": true, "detail": "55 labels, each cited at least once; no tkplaceholder."},
    "G8": {"pass": true, "detail": "tk_plot_style.py --audit exits 0 (73 checks, 0 failed)."},
    "G9": {"pass": true, "detail": "validate_bib.py exits 0 (255 entries); all 67 cite keys are in the master bibliography."},
    "G10": {"pass": true, "detail": "Table 17 (p47) shows Libertinus Serif, Libertinus Serif Display, Inter, Inconsolata (zi4) and Libertinus Math, each in its own face; no 'not found' Info line in the log."}
  },
  "axes": {
    "A1": {
      "owner": "opus",
      "score": 8.6,
      "findings": [
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 138, "page": 22}, "note": "'6.82 sub-batches/h, 20.10 seats/h' uses plain interword spaces; the line breaks between 20.10 and seats/h. Use a thin space.", "deduction": 0.2},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 75, "page": 21, "label": "tab:host_snapshots"}, "note": "Table 6 load-average heads 1m, 5m, 15m read as metres; Table 5 heads the same quantity '(1 min)'. Use 1, 5 and 15 min with a thin space.", "deduction": 0.15},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex", "line": 161, "page": 13, "label": "tab:rpm_batching_grid"}, "note": "'100~RPM ref.' uses an interword tie instead of the house thin space (tkqty).", "deduction": 0.05},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 35, "page": 20, "label": "tab:host_sweep"}, "note": "Table 5 head '(1~min)' uses an interword tie instead of a thin space.", "deduction": 0.05},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 83, "page": 21, "label": "tab:host_snapshots"}, "note": "'105~s' in Table 6 note b uses an interword tie instead of tkqty.", "deduction": 0.05},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 196, "page": 25, "label": "tab:four_phase_natural_experiment"}, "note": "'105~s' in Table 8 note d uses an interword tie instead of tkqty.", "deduction": 0.05},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex", "line": 148, "page": 46}, "note": "'105~s' uses an interword tie instead of tkqty.", "deduction": 0.05},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/00_meta_and_abstract.tex", "line": 32, "page": 1}, "note": "Runt: the Keywords end with 'hill-climbing.' alone on the last line.", "deduction": 0.08},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex", "line": 207, "page": 14, "label": "fig:rpm_littles_law_surface"}, "note": "Runt: the Fig. 2 caption ends with 'telemetry.' alone.", "deduction": 0.08},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex", "line": 165, "page": 19}, "note": "Runt: 'post-snapshot.' alone.", "deduction": 0.08},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 168, "page": 23}, "note": "Runt: '(n = 47).' alone.", "deduction": 0.08},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/07_limitations_and_conclusion.tex", "line": 59, "page": 35}, "note": "Runt: the playbook item ends with 'acceptance.' alone.", "deduction": 0.08},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex", "line": 203, "page": 14, "label": "fig:rpm_littles_law_surface"}, "note": "Loose line in the Fig. 2 caption: 0.517 em interword gap against a 0.277 em prose median.", "deduction": 0.05},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex", "line": 34, "page": 15, "label": "inv:isolation"}, "note": "Loose line in the Invariant 2 box: 0.515 em.", "deduction": 0.05},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex", "line": 65, "page": 16, "label": "inv:tk"}, "note": "Two loose lines in the Invariant 3 box: 0.509 and 0.494 em.", "deduction": 0.05},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 177, "page": 25, "label": "tab:four_phase_natural_experiment"}, "note": "Loose line in the Table 8 caption: 0.501 em.", "deduction": 0.05},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex", "line": 17, "page": 14, "label": "inv:blas"}, "note": "Loose line in the Invariant 1 box: 0.463 em.", "deduction": 0.04},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex", "line": 156, "page": 13, "label": "tab:rpm_batching_grid"}, "note": "Loose line in the Table 2 caption: 0.454 em.", "deduction": 0.03},
        {"where": {"page": 26}, "note": "Body lines at 0.453 em on p26 (y 607 pt) and p9 (y 225 pt), plus ten at 0.44-0.45 em on p16, p19, p24, p33, p34 (2), p35 and p44 (2).", "deduction": 0.03},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex", "line": 91, "page": 18, "label": "tab:invariants_adoption"}, "note": "Table 3 wraps all four columns with about 2 pt between rows; add row space or widen the columns.", "deduction": 0.03},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.tex", "line": 76, "page": 37}, "note": "The unsrtnat penalty0 lets two entries break between volume and (issue): 'TOSEM, 25 / (1)' and 'Digital Technical Journal, 10 / (1)'. Series-wide (S3).", "deduction": 0.03},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/06_multi_family_paperorchestra.tex", "line": 217, "page": 32}, "note": "'Let' stands alone on a line before an unnumbered display.", "deduction": 0.02},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex", "line": 112, "page": 11, "label": "eq:rpm_little"}, "note": "Eq. (5) runs to within about 10 pt of its tag; set it over two lines.", "deduction": 0.02}
      ],
      "to_reach_10": "Fix the seven number-unit pairs (05:138, 05:75, 03:161, 05:35, 05:83, 05:196, 08:148); rewrite the five runt paragraphs; rephrase the loose box and caption lines to about 0.40 em or less; give Table 3 row space; join 'Let' to its display; set eq. (5) over two lines.",
      "weakest_section": "Section 5 (sections/05_empirical_scaling_evaluation.tex)"
    },
    "A2": {
      "owner": "opus",
      "score": 8.8,
      "findings": [
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/04_workstation_invariants.tex", "line": 91, "page": 18, "label": "tab:invariants_adoption"}, "note": "Table 3 is first mentioned at p17 y 290 (04:80) but lands on p18; its wrapped cells make it too tall for the space left on p17.", "deduction": 0.2},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/05_empirical_scaling_evaluation.tex", "line": 230, "page": 27, "label": "tab:seat_straggler_barrier"}, "note": "Table 9 is first mentioned at p26 y 339 (05:222) but lands on p27; its environment follows the itemize at 05:224-228 and can move up.", "deduction": 0.2},
        {"where": {"page": 18}, "note": "p17-p22 holds six floats on six pages: float-only p18 (Tables 3-4) and float-only p20 (Fig. 3, Table 5) bracket p19, the only text page between them.", "deduction": 0.5},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/03_two_lane_capacity_model.tex", "line": 200, "page": 14, "label": "fig:rpm_littles_law_surface"}, "note": "p14 carries the wide Fig. 2, its nine-line caption, the start of section 4.1 and the Invariant 1 box; invariant boxes then fall on p14-p17 in a row, so p14-p18 has no plain text page.", "deduction": 0.2},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex", "line": 87, "page": 45, "label": "tab:32h_timeline"}, "note": "Float page p45 splits the Appendix C paragraph mid-sentence, and p47 (Tables 16-17) is float-only; moving Table 14 later would make delta 2, so reflow the text instead.", "deduction": 0.1}
      ],
      "to_reach_10": "Unwrap or shorten Table 3 so that it fits on p17; move the Table 9 environment above the itemize; rebalance p17-p22 so that text pages alternate with float pages; give p14 more running text or cut the Fig. 2 caption to four or five lines; reflow Appendix C so that p45 does not split a sentence.",
      "weakest_section": "Section 4 (sections/04_workstation_invariants.tex)"
    },
    "A3": {
      "owner": "opus",
      "score": 9.0,
      "findings": [
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/figures/fig2_rpm.py", "line": 98, "page": 14, "label": "fig:rpm_littles_law_surface"}, "note": "The Fig. 2a axis labels have doubled word gaps (4.41 pt after 'duration', 5.61 pt after 'agents', against 2.25 pt elsewhere). Both follow a text part with a trailing space, whose advance comes from rich_text in p03_common.py:745-752.", "deduction": 0.3},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/01_introduction.tex", "line": 146, "page": 3, "label": "fig:two_lane_paperorchestra_hero"}, "note": "The hero sets '<0.1' in Libertinus Math serif digits beside Inter text; type it in text mode.", "deduction": 0.2},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/figures/p03_common.py", "line": 59, "page": 14}, "note": "Strokes outside the house width table: LW_STRUCT 0.8 pt; marker edges 0.9, 0.75 and 0.7 pt (fig2_rpm.py:90 and :189, fig3_host.py:168) against 0.6 pt; 1.6 pt median bars (fig4_campaign.py:241); hero arrows at 0.7 pt and a 1.1 pt dashed line (01:36-39, 01:139).", "deduction": 0.2},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/figures/fig3_host.py", "line": 91, "page": 20, "label": "fig:host_sweep_envelope"}, "note": "Unary prefixes are spaced in the figures ('< 0.1 core'; also fig4_campaign.py:253 and fig2_rpm.py:240) but tight in the text ('<0.1', '>=2.0 h').", "deduction": 0.1},
        {"where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/figures/fig4_campaign.py", "line": 262, "page": 24, "label": "fig:campaign_latency_regimes"}, "note": "Fig. 4b's in-figure median/p90/tails table repeats Table 8 on the next page (29.57/51.75, 26.66/40.29, 28.40/48.23, 35.51/70.23; tails 1/0/0/6).", "deduction": 0.2}
      ],
      "to_reach_10": "Fix the Fig. 2a word gaps; set the hero's '<0.1' in text mode; bring strokes onto house widths or add house tokens first; match the figures' prefix spacing to the text; drop the duplicated numbers from Fig. 4b.",
      "weakest_section": "Section 3: Fig. 2 (sections/03_two_lane_capacity_model.tex, figures/fig2_rpm.py)"
    }
  },
  "defects": [
    {"id": "D001", "class": "D-GATE", "where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.tex", "line": 8}, "description": "G1 fails at commit 592be95: main.tex loads tk_series through vol1-multi-agent/p03-two-lane-scaling-paperorchestra/tk_series.sty, a symlink to ../../_design_system/tk_series.sty that is untracked, so a clean checkout exits 1 with 'File tk_series.sty not found'. Fix: git add the symlink (as p01 did in f6bf944) and re-run G1 from git archive HEAD.", "filed_by": "opus", "status": "open"}
  ]
}
```

---

## 12. Post-review addendum: HEAD moved to 09c3c81

After this review started, the repository HEAD moved from `592be95` to `09c3c814a61211ae8a61e879d83ad039f9b248be`. That commit is "papers: track tk_series.sty symlinks (p03, p09, p10, p12) and p12 verification script for clean-checkout builds".

- **What changed for p03.** `git diff --stat 592be95 09c3c81`, limited to this paper, shows one change: `tk_series.sty` is added as a symlink (mode 120000). No source, figure or PDF changed. The reviewed `main.pdf` still has SHA-256 `f2c92739bc9b3b4ae91f05232bec09ac810595cc2a94cdb327b6d6800b66adf5`, so every score above applies unchanged.
- **D001 is fixed at `09c3c81`.** I extracted `git archive 09c3c81` and built it with `tectonic --keep-logs main.tex`.
  - It exits 0, prints no `warning:` or `error:` line, and has zero G1-pattern hits.
  - Its log is byte-identical to the working-tree log (`c42de824`).
  - Its 47 pages are pixel-identical to the reviewed PDF at 100 dpi.
- **Status.** As the filing seat, I mark D001 fixed for any pass at `09c3c81` or later. In this scorecard, which is pinned to `592be95`, it stays `open` and G1 stays failed.
- **The verdict is unchanged.** NEEDS_REVISION stands without D001: A1 (8.6) and A2 (8.8) are below 9.0, and the cap holds the overall at 9.1 or below.
