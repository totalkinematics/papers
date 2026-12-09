# Hill-climb Round 4 — Opus seat (A1–A3) — Paper 03 `tk2026p03`

**Paper:** Two-Lane Workstation Scaling and Multi-Family PaperOrchestra (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`)
**Seat:** Opus (owner of A1 typography, A2 layout, A3 figures; observations only for A4–A8)
**Reviewed artifact:** `main.pdf`, 47 pages, SHA-256 `abfb0686a370daba2908c9b629ddfc00aad3f3c4ad369fedd2e8a0ebfc50db65` (checked before and after the audit)
**Page images:** `pages/page_01.png`–`page_47.png` (150 dpi). All 47 are pixel-identical (mean abs. diff 0.000) to a fresh 150 dpi render of the reviewed PDF, so they are current.
**Blindness:** I opened nothing under `reviews/` (the `/tmp` copy was made with `--exclude reviews/`). This file is the only one I wrote in the paper tree. Builds and gates ran in `/tmp/p03_r4_opus` with `_design_system` symlinked, and every Python call used `.venv/bin/python -B` with `PYTHONDONTWRITEBYTECODE=1`. `_design_system/__pycache__` still holds only its four pre-existing `.pyc` files.

---

## 1. Automated pre-gates (G1–G10), run independently

| ID | Result | One-line detail |
|---|---|---|
| G1 Build | **PASS** | **Cold build** (`rm -f main.aux main.bbl main.blg main.out main.toc main.log main.xdv && tectonic --print --keep-logs --keep-intermediates main.tex`) exits 0 after TeX, BibTeX, TeX, TeX, TeX, then xdvipdfmx. Tectonic printed no `warning:` or `error:` line. The Pass-1 engine output has only the usual cold-start messages: 179 natbib undefined-citation lines, 127 undefined-reference lines, and the "Rerun"/PageLabels notes. Pass 2 still has the 179 citation lines, which is normal because `\bibcite` is not written until the end of that pass. Pass 3 has one "Label(s) may have changed", and Pass 4 is clean. No pass has an `Overfull`, `Underfull`, `Missing character` or `^!` line. The final `main.log` has 0 matches for the five G1 patterns. **Warm build:** exit 0, no warnings in the console, 0 log matches. **Exact rubric command** (`tectonic --keep-logs main.tex`, cold, no `--print`): exit 0, no `warning:` or `error:` line, 0 log matches. The rebuilt PDF has the same text as the reviewed PDF on 47/47 pages; the SHA differs only because `/CreationDate` changes. |
| G2 Figures | **PASS** | All five figures are 6.5 in wide at native size. The three Matplotlib PDFs are placed with `\tkwidegraphic`, which draws them with `cm = [1 0 0 1]`: Fig. 2 is 6.50 × 3.45 in, Fig. 3 is 6.50 × 2.85 in, Fig. 4 is 6.50 × 5.15 in. The TikZ hero declares `\useasboundingbox (0,0) rectangle (6.50,3.25)` (`01_introduction.tex:42`), exactly 6.5 × 3.25 in. The TikZ pipeline is 6.50 × 3.20 in (`06_multi_family_paperorchestra.tex:74`). `main.pdf` contains 0 raster images, 0 `/DCTDecode` streams and 0 image `/SMask`s. There are no plates, so the `scale=`/`height=` test does not apply. |
| G3 Paths | **PASS** | The G3 regex finds 0 hits in `main.tex`, the nine `sections/*.tex`, three `.json` files (`paper_meta.json`, `sections/manifest.json`, `figures/figure_manifest.json`) and `master_references.bib`. It also finds 0 in the seven figure `.py` scripts, which the gate does not require. The PDF Info dictionary is clean, there is no XMP packet, and all five figure PDFs have clean metadata. Every `\input` and `\tkwidegraphic` path is relative, and the rendered page text has 0 hits. |
| G4 Lexicon | **PASS** | 0 banned-lexicon hits and 0 leakage-term hits (whole word, case-insensitive, comments stripped) across `main.tex` and `sections/*.tex`. |
| G5 Palette | **FAIL** | `\arrayrulecolor{black}` appears at `sections/08_appendices.tex:115`, `:119` and `:127`. `black` is not one of the 14 `tk` tokens. Every other colour name in the `.tex` is a token or a token tint (`tkcobalt!8!tkpaper`, `tkhair!65!tkpaper`, …). All five figure PDFs have Creator `tk_plot_style 1.0 (Total Kinematics Technical Series)`. None of `6366F1`, `8B5CF6` or `FBF9F5` occurs in the sources, sty, bib or figure scripts. → **D001** |
| G6 Honesty | **PASS** | `\begin{tkhonesty}\tkhardwarestatement[monograph]\end{tkhonesty}` sits at `main.tex:57–59`, before `\input{sections/01_introduction}`. The macro is unedited (`tk_series.sty:671–675`). There are no plates, so the "digital render" and sidecar tests do not apply. |
| G7 Cross-refs | **PASS** | All 26 `fig:`/`tab:`/`inv:` labels are cited at least once, no reference points to an undefined label, and `\tkplaceholder` occurs 0 times. Thirteen `sec:` labels are never cited; the gate does not require them to be. |
| G8 Style audit | **PASS** | `tk_plot_style.py --audit` prints "73 checks, 0 failed" and exits 0. |
| G9 Bibliography | **PASS** | `validate_bib.py` prints `STATUS: PASS` and exits 0: 255 entries, 0 duplicates, 0 missing fields, 0 non-ASCII characters or path leaks. All 67 unique `\cite` keys are in the master bib, and `main.bbl` holds 67 `\bibitem`s, which agrees with "All 67 cited works" (`07_limitations_and_conclusion.tex:85`). |
| G10 Fonts | **PASS** | Table 17 (p. 46) lists Libertinus Serif, Libertinus Serif Display, Inter, Inconsolata (zi4) and Libertinus Math. The only `tk_series Info` line in the log is the amssymb note at `main.log:625`; there is no "not found" line. The embedded fonts match (see 2.1). |

**Pre-gate verdict: FAIL** because of G5 (D001). The other nine gates pass.

## 2. Additional mechanical checks (pymupdf on the reviewed PDF)

### 2.1 Fonts, Type 3 fonts, faux styles, transparency
- **Fonts:** 23 font objects, all embedded `Type0` subsets (CID or TrueType). There are **0 Type 3 fonts** and 0 non-embedded fonts. The faces are LibertinusSerif-{Regular, Italic, Semibold}, LibertinusSerifDisplay-Regular (pp. 1 and 46), LibertinusMath-Regular, Inter-{Regular, Italic, SemiBold, SemiBoldItalic, Bold} (figures only), and Inconsolatazi4-{Regular, Bold}.
- **Faux italic:** no text matrix in any page or form stream is skewed (no `Tm` with c ≠ 0). The Inconsolata `AutoFakeSlant=0.15` (`tk_series.sty:298`) is therefore never used, and there is no slanted mono anywhere. **Faux bold:** no `Tr` render-mode operators. No rotated text either.
- **/SMask:** 0 in `main.pdf`, and 0 in each of the five figure PDFs. **Alpha:** three Matplotlib ExtGStates (xrefs 209, 276, 336) set `/CA 0`, and one also sets `/ca 0`. These are fully transparent no-op strokes from `ec="none"` patches. There is no partial transparency and no transparency group, so nothing is blended.

### 2.2 Path leaks
G3 already covers the gated files with 0 hits. The rendered text of all 47 pages also has 0 path hits, and so do the figure scripts and the PDF Info dictionary.

### 2.3 Float delta (aux anchors against hyperlink targets)
All 22 floats land on the page of their first reference (6) or the page after it (16). None is displaced.

| Float | Float p. | First ref p. | Δ | Float | Float p. | First ref p. | Δ |
|---|---|---|---|---|---|---|---|
| Fig. 1 hero | 3 | 3 | 0 | Tab. 8 four-phase | 25 | 24 | 1 |
| Tab. 1 host asymmetry | 8 | 8 | 0 | Tab. 9 straggler | 26 | 25 | 1 |
| Tab. 2 RPM grid | 13 | 12 | 1 | Tab. 10 roles | 27 | 27 | 0 |
| Fig. 2 Little's law | 14 | 13 | 1 | Fig. 5 pipeline | 29 | 28 | 1 |
| Tab. 3 adoption | 18 | 17 | 1 | Tab. 11 portfolio | 30 | 30 | 0 |
| Tab. 4 reliability | 18 | 17 | 1 | Tab. 12 notation | 42 | 41 | 1 |
| Fig. 3 host sweep | 20 | 19 | 1 | Tab. 13 units | 43 | 42 | 1 |
| Tab. 5 host sweep | 20 | 19 | 1 | Tab. 14 timeline | 44 | 43 | 1 |
| Tab. 6 snapshots | 21 | 21 | 0 | Tab. 15 tail outliers | 45 | 45 | 0 |
| Tab. 7 slice latency | 22 | 21 | 1 | Tab. 16 xfail | 46 | 45 | 1 |
| Fig. 4 campaign | 24 | 23 | 1 | Tab. 17 fonts | 46 | 45 | 1 |

### 2.4 Word spacing
I measured 537 justified, full-measure 11 pt body lines. The interword gap is the distance from the glyph advance edge to the next glyph, with gaps after sentence-final punctuation excluded.
- Median line-mean gap is **0.281 em**; p5 is 0.184 em, p95 is 0.402 em, and the maximum is 0.460 em.
- 35 lines are looser than 1.4× the median, **1 line is looser than 1.6×** (p. 43, y = 561, 1.64×: "(11:00–18:00, 𝑛 = 131). Notable operational events include the 16-seat"), and none exceeds 1.8×. The next loosest are p. 11 at 1.59× ("where 𝜆cap = RPMcap/60 is the peak request rate in requests per sec-"), p. 43 at 1.57×, and p. 12 at 1.56× and 1.55× (lines heavy with inline maths).
- The tightest lines are 0.60× the median (pp. 2, 23, 31, 33, 34). They are tight but not touching.

### 2.5 Hyphenated line ends
There are 187 hyphenated line ends among about 838 running-text lines, roughly 22 %, which is high for a 4.6 in measure. Twenty-six two-line runs are within the rule. **Four runs exceed the A1 limit of two consecutive hyphenated line ends**; each is checked on the page image in section 3:
- p. 3 run of 4: "litera-", "draft-", "se-", "render-"
- p. 6 run of 3: "multi-", "lock-", "coopera-"
- p. 7 run of 3: "ex-", "Lab-", "un-"
- p. 19 run of 3: "single-", "De-", "post-"

### 2.6 Text flow, callouts, tier bounds, colour census
- **Pages with fewer than four running-text lines:** 1 (title and abstract), 18 (Tables 3 and 4), 20 (Fig. 3 and Tab. 5), 36–41 (reference list), 44 (Tab. 14), 46 (Tabs. 16 and 17). The only run of two or more such pages is the reference list (pp. 36–41), which is a bibliography and not a float pile-up. No other stretch of two or more pages lacks running text.
- **Callouts:** there is one `tkinvariant` panel (tktint fill with a 1.5 pt cobalt rule) on each of pp. 14, 15, 16 and 17, and the `tkhonesty` box is on p. 2. No page has more than one callout.
- **Tier bounds:** on all 47 pages every glyph and path lies inside x ∈ [72.0, 540.0] pt, the 6.5 in tier. Nothing enters the running-head band apart from the head itself.
- **Colour census (rendered PDF):** every fill and stroke is a token or an opaque token tint, with two exceptions. (i) Body text, booktabs rules and math rules are the sty default `#000000`, not `tkink`. That is series-wide and not gated. (ii) Fig. 4 (p. 24) has an `axvspan` band in `METAL[3]` = `#959CA4` (`figures/fig4_campaign.py:223`), which is a CAD *plate* tone from `TK_PLATE_TONES`, not one of the 14 tokens (→ m03).
- **Glyph substitution in URLs:** 62 URL scheme colons (p. 1 repository field; pp. 35–41 references) are set as U+2236 RATIO from Libertinus Math, not as a text colon. `url.sty` typesets in math mode, and unicode-math maps `:` to `\mathratio` (→ m02, which traces the root cause to `main.tex:18`). The link URIs themselves are correct.

---

## 3. Per-page inspection log (all 47 page images viewed)

I viewed every page PNG (150 dpi, pixel-identical to a fresh render of the reviewed PDF) at full size. Defect IDs refer to section 4. "Clean" means I found nothing to change on that page for A1, A2 or A3.

- **p. 1.** Title block: Libertinus Serif Display 27.9 pt over two lines, then author and affiliation, the `\small` abstract with its hanging small-caps ABSTRACT label, the repository line and the keywords. The repository URL reads "https∶//", with the U+2236 ratio glyph making the colon visibly too wide (→ m02). Everything else is clean.
- **p. 2.** The `tkhonesty` box (amber frame, small-caps HARDWARE HONESTY title) sits above §1 Introduction. This is the only callout on the page. The body is clean.
- **p. 3.** Fig. 1 hero: inline TikZ at 6.50 × 3.25 in (`01_introduction.tex:42`), showing the two lane cards, the PaperOrchestra wave flow and the memory bar.
  - Inter labels are 7–8 pt and crisp. No collisions, no stripes. The caption opens with its takeaway.
  - The rounded corners on the tinted lane cards are a soft-card look. This is an observation, not a defect.
  - In running text there is a hyphen run of four: "litera-", "draft-", "se-", "render-" (→ m01).
- **p. 4.** Contributions 2–5 each carry a cross-reference (§4, §5, §6, §6.3), followed by the "Provenance scope." run-in paragraph.
  - About 1.1 in of the page foot is blank. The §2 heading needs `9\baselineskip` (`tk_series.sty:621–630`) under `\raggedbottom`, so this is by design and not filed.
  - The inline "290 → 255" arrow is stretched on a justified line (→ m04).
- **p. 5.** §2 Related work, §§2.1–2.2. Clean.
- **p. 6.** §§2.3–2.4. Hyphen run of three: "multi-", "lock-", "coopera-" (→ m01).
- **p. 7.** Hyphen run of three at the top of the page: "ex-", "Lab-", "un-" (→ m01). The §3 and §3.1 headings are in sentence case.
- **p. 8.** Table 1 is a top float with the caption above, booktabs rules and `\small` type. Two left-column labels wrap neatly onto two lines. Then the "Binary units for resident memory." run-in. Clean.
- **p. 9.** Lane bullets, the 18.6× and 39.7× comparison paragraph, §3.2, and Eqs. (1)–(3).
  - The displays are well set: sized floor delimiters, tags flush right.
  - Inline relations are stretched on justified lines: "(𝑛 = 21, 𝑆1)", "(𝑛 = 18, 𝑆2)", "𝑚_R^plan = 0.10 GiB" (→ m04).
  - The stacked inline 𝑚_R^plan adds 2.78 pt of extra leading at y = 591.9 pt (→ m05).
- **p. 10.** Eq. (4) is broken with `split` and a centred tag, as A1 requires for long equations. Then the "Evaluation on the benchmark host." run-in and two bullets.
  - Relations are stretched in the "(nominal 𝑓_L = 0.80)" and "𝑀_peak = 1.00 GiB" lines (→ m04).
  - In the italic emphasis at `03_two_lane_capacity_model.tex:95`, `\tkunit{RPM}` stays upright. That is correct for a unit and is not filed.
- **p. 11.** The two-item facts list, the two-part Eq. (5) (fills the measure; tag clear), Eqs. (6)–(7), and the Proposition 1 head (small caps, italic statement).
  - The line "where 𝜆cap = RPMcap/60 is the peak request rate in requests per sec-" is 1.59× the median gap, the second-loosest line in the paper (→ m04).
  - The overlined 𝑇̄ adds 1.2 pt of leading at y = 289.4 pt (→ m05).
- **p. 12.** Proposition statement, then the proof with a flush-right ∎, then two paragraphs.
  - Four proof lines have visibly stretched relations: "𝜆(𝑁) =", "= TPSeff", "𝑊̄wait(𝑁) > 𝜏TTL", "𝑊̄wait(1000) ∈" (→ m04).
  - The page ends mid-relation, "…whenever 𝑊̄wait >", and the sentence only resumes on p. 13 after the full-width Table 2 float (→ m06).
- **p. 13.** Table 2 is a top float: two panels with italic panel heads, booktabs rules, S columns and tablenotes a and b. The caption opens with its takeaway. §4 and §4.1 headings follow.
  - Panel b's "𝐿⋆ / cap" cells are braced text inside S columns, so the slashes in the last column do not align: "60.0 / 48" sits about one figure-width right of "100.0 / 80" (→ m07).
  - The tnote marker "a" is italic in the panel-a head but upright in panel b and in the notes (→ m07).
  - In the body, "(1000×61.1 MiB" has its binary × squeezed to zero on a tight line (→ m04).
- **p. 14.** Fig. 2, set at 6.5 × 3.45 in with `tk_plot_style`.
  - **Panel a:** 𝐿* lines for 60, 100 and 120 RPM in house dash patterns, the 𝑓_L wedge, hollow-circle safe caps and the RAM-cap rule, all directly labelled with no legend. **Panel b:** two stacked log axes.
  - No top or right spines, a muted dashed grid, and every axis labelled as "quantity (unit)". The caption opens with its takeaway and ends with the evidence class.
  - Minor issues (→ m08):
    - The four 𝑃1–𝑃5 squares crowd onto the 9.60 GiB dashed rule around 𝑁 ≈ 50–130.
    - The annotation "safe cap: floor(0.80 L*)" (`figures/fig2_rpm.py:105`) uses different notation from the ⌊0.80 𝐿⋆⌋ in the caption and text.
  - **Wide tier:** the figure has two labelled panels but three axes. Labelling the stacked axes b and c would make the "three or more panels" justification explicit (→ m13).
  - **Invariant 1 box:** tktint fill, 1.5 pt cobalt rule, square corners, small-caps label and italic title, all correct. The line of monospaced environment variables is set tight but clean.
- **p. 15.** §4.2, the Invariant 2 box (the only callout on the page), and list items 1–4. Clean.
- **p. 16.** §4.3 has heavy inline code and a two-line monospaced display of the `objc_msgSend` call, with its continuation aligned. Invariant 3 is the only callout on the page.
  - `\tkpath{Tk.__init__}` (`04_workstation_invariants.tex:62`) breaks between its two trailing underscores. One line ends "Tk.__init_" and the next starts with a lone "_ (useTk=False)", which reads as two tokens (→ m09).
  - The path break "hand1/app/ | main.py" falls after a slash, which is acceptable.
- **p. 17.** The Priority-1 bullet, the batching paragraph, the Invariant 4 box, §4.5 and the four-item failure list.
  - Inside Invariant 4 (`04_workstation_invariants.tex:83`), "Priority-" ends a line and "1 threads" starts the next, so the numeral is cut off from its label (→ m01).
  - In "(80 < 𝑊LLM < 130 or load1m ≥ 15", the relation spacing is visibly stretched (→ m04).
  - About 0.7 in at the foot is left blank before the float page under `\raggedbottom`. Acceptable.
- **p. 18.** A float page with Tables 3 and 4, both first cited on p. 17, so Δ = 1.
  - **Table 3:** four p-columns, `\small`, booktabs, and a rhythm of spaced rows.
    - "git status --porcelain" breaks after "git", leaving it alone on a line (`04_workstation_invariants.tex:101`).
    - The Logged-adoption column wraps unevenly: "50/606 (8.3 %)" fits on one line, but "372/606 / (61.4 %)" and the rest wrap (→ m07).
  - **Table 4:** S columns aligned on the decimal and a spanning summary row, both correct. The abbreviation note wraps so that one line begins "= other." (→ m07).
- **p. 19.** The end of §4.5, the §5 intro, §5.1, and findings 1–2. The §5 intro has a hyphen run of three: "single-", "De-", "post-". It includes the date split "8 De-|cember" (`05_empirical_scaling_evaluation.tex:10`) (→ m01).
- **p. 20.** A float page with Fig. 3 and Table 5.
  - **Fig. 3** is 6.5 × 2.85 in with three panels, so the wide tier is justified.
    - What works: direct labels, no legends, labelled log axes, and redundant shape encoding (cobalt circles for the sweep, vermilion squares for the snapshots), so it reads in greyscale. I checked 400 dpi crops of panels a and c: there are no collisions. The "𝑃4 · 34 %" label clears the 𝑃3→𝑃4 segment by about 4.5 pt.
    - **Issues (→ m10):**
      - (i) In panel a's Reasoning column, the 𝑃1 dot (115.0 MiB) and 𝑃4 dot (75.4 MiB) have no labels. `spread_labels` pushes the "𝑆1" label about 3 pt below its square, so it sits level with the unlabelled 𝑃4 dot (`figures/fig3_host.py:101–123`).
      - (ii) Panel b's y-label "1-min load average (run-queue mean)" has a description in the parentheses rather than a unit (`figures/fig3_host.py:149`).
  - **Table 5:** decimal-aligned, an em dash for "unrecorded", and five tnotes. All correct.
- **p. 21.** Table 6 at the top (grouped headers with cmidrules, decimal alignment), finding 3, a paragraph, and §5.2. Clean for A1–A3.
  - For Neon (A5): the numeral style is mixed within one sentence, "206 standard 3-seat councils, 1 two-seat relaunch" (`05_empirical_scaling_evaluation.tex:96`).
- **p. 22.** Table 7 at the top: italic group heads, monospaced slice keys, decimal-aligned S columns, and summary rows under a midrule. Then a paragraph and the "Turnaround-duration proxy." run-in.
  - "times-|tamps" is a wrong hyphenation point; it should be time-stamps (`05_empirical_scaling_evaluation.tex:144`) (→ m01).
  - "𝜏 = report_mtime−launchedAt" falls on a tight line. The binary minus is squeezed to zero between two monospaced identifiers, so it reads like a hyphenated compound (→ m04).
- **p. 23.** A paragraph continues, then the discussion of Table 7, then §5.3 "Natural experiment: overnight Reasoning Lane load vs. afternoon contention". The heading wraps to two lines and is correctly in sentence case. The Phase 2 and Phase 4 paragraphs follow.
  - "90–130 → 95" and "(+74.3 %, 𝑛 = 131)" sit on justified lines where the relation spacing has visibly stretched (→ m04).
  - In the "Slice-mix and calendar confounding." run-in (`05_empirical_scaling_evaluation.tex:198–202`), the last line of the page ends "dog1/cad-" and p. 24 resumes with "docs R9".
    - The break comes from the explicit `\allowbreak` after the hyphen in `\texttt{dog1/\allowbreak cad-\allowbreak docs}` (`05:202`). When a code token breaks at its own hyphen, the reader cannot tell whether the hyphen belongs to the identifier.
    - `\texttt{robotics-\allowbreak builds}` (`05:200–201`) has the same construction (→ m09).
  - The monospaced repository names are surrounded by stretched interword spaces. This is the same justification pressure as m04.
- **p. 24.** Fig. 4 is 6.5 × 5.15 in with three panels, so the wide tier is justified. The caption opens with the takeaway and ends "Campaign log audit."
  - **Panel a:**
    - A 32-hour timeline: median (solid ink with dots), maximum (dashed slate), and a dotted 2 h guide.
    - The Phase 2 span is shaded with the cobalt Reasoning-Lane tint and the Phase 4 span with the metal Verification-Lane tint.
    - Rules mark the 15:37:13 strict-blindness switch and 𝑆1/𝑆2, with phase brackets and descriptors above the axes.
    - The launches bar subplot uses `_bar_fill()`, a slate tint chosen programmatically for ≥ 3:1 contrast on white and on both lane tints (`figures/fig4_campaign.py:118–124`). That is careful work.
  - **Panel b** (checked in a 400 dpi crop): box plots per phase, with Phase 2 and Phase 4 in bold, and a ≥ 2 h guide carrying Opus ▲ and Carbon ■ tail markers, one of them with a leader. A small inline table of median, p90 and tails sits beside it, with the matching rows in bold. Nothing collides.
    - The two slice-median bands are drawn in CAD plate tones: `METAL[0]` (#EDEFF1) for CAD/control and `METAL[3]` (#959CA4) for firmware (`fig4_campaign.py:222–223`). The 0.62-min firmware band therefore renders as a dark-grey hairline that looks like a second reference rule.
    - `tk_plot_style.py:155–157` reserves `TK_PLATE_TONES` for "rendered CAD and mesh plates". The paper's Verification-Lane tint and fill are also plate tones (`figures/p03_common.py:55, 75, 77`) (→ m03).
    - The column head "≥ 2 h" (`fig4_campaign.py:252`) is written differently from the body's "≥2.0 h" (`${\ge}\tkqty{2.0}{\hour}$`) (→ m08).
  - **Panel c:** quantile curves for Neon (solid, circle), Opus (dashed, triangle) and Carbon (dotted, square), plus the 18.83 min barrier spread (dash-dot, diamond). Every series is labelled directly, and the log axis is labelled "turnaround or barrier spread (min)". It reads correctly in greyscale.
  - The sub-captions under b and c state the encodings in place of a legend, which is good.
  - In the text after the figure, the break "slice-|mix" falls at a real compound hyphen, which is acceptable.
- **p. 25.** Table 8 at the top: a grouped "Turnaround (min)" head with cmidrule, decimal-aligned columns, and notes a–d. The caption's first sentence states the takeaway with the hedge "subject to afternoon slice-mix shifts", which is the right register.
  - §5.4 follows with bullets for Neon, Carbon and Opus carrying monospaced effort tags, then the barrier paragraph.
  - "(max − min)" uses a true minus. Clean.
  - (Observation for Carbon: Table 8 gives Phase 2 as 𝑛 = 47, but the text says "the 48 launched seats" (`05:200`). Presumably that is launched versus completed; one clause in note b would settle it.)
- **p. 26.** Table 9 at the top: a grouped "Duration (min)" head, seat rows, and summary rows under a midrule. "Spread (last − first)" uses a true minus.
  - The note line containing "across 𝑁 = 188" is set loose (→ m04).
  - Then §5.5 "Post-snapshot operational delta (18:58–19:36 EST)", the §6 heading and the §6 introduction. The monospaced commit hashes are set cleanly apart from the stretched spacing.
- **p. 27.** Table 10 at the top is a text table using ℒ𝑅/ℒ𝑉 notation, with italic "Artifacts:" and "Prevents:" labels. Its caption is a statement of the takeaway. Then §6.1 and list item 1; "muted Okabe–Ito palettes" uses an en dash.
  - (Observation for Neon: the italic defining term "Role-Specialized PaperOrchestra" is in Title Case in running text, while the headings use sentence case.)
- **p. 28.** List items 2–3 with nested bullets (two levels, consistent indentation). Then the §6.2 heading and the start of the Wave 1 bullet.
  - In the Citation-F1 item, the filename breaks after its underscore: "master_" ends the line and "references.bib" starts the next. The break is invited by the explicit `\allowbreak` in `\texttt{master\_\allowbreak references.bib}` (`06_multi_family_paperorchestra.tex:51`). This is the same class as `Tk.__init__` on p. 16 (→ m09). The second instance on p. 29 (`06:163`, no `\allowbreak`) sets unbroken.
  - The monospaced batch names "po-wave1:" and "po-wave1b-16series:" sit among stretched interword spaces (→ m04 class).
- **p. 29.** Fig. 5 (top float) is the inline TikZ pipeline at 6.50 × 3.20 in (`06_multi_family_paperorchestra.tex:62–156`).
  - Two lane bands in the cobalt and metal tints hold Waves 1, 2 and 4 (ℒR) and Wave 3 (ℒV). "Publication lock" sits outside both lanes as the terminal node. The arrow labels ("locked .tex + manifests", "page PNGs + TeX log", "patch Δ(k)", "defects closed") ride orthogonal routes, with no collisions, no crossings and consistent arrowheads. The Inter labels are 7–8 pt.
  - The caption opens with the takeaway and ends "System architecture schematic."
  - Inside the figure the lanes are written *L*_R and *L*_V in italic Inter (`\tkfigLR`/`\tkfigLV`, `main.tex:33–34`), and Fig. 1 does the same. The caption and body use calligraphic ℒ_R and ℒ_V, so a reader sees two symbols for one quantity (→ m08).
  - The figure uses the wide tier as a single-panel schematic. The rubric's wide-tier list names the hero, filmstrips, figures with three or more panels, and plates. Four wave columns plus the terminal node justify the width in practice, so I record this as an observation (section 4.3), not a defect.
  - Running text after the figure:
    - The Wave 2 bullet sets `master_references.bib` unbroken (`06:163`).
    - The Wave 3 bullet has a stretched "𝑡BLAS = 1" (`06:164`) (→ m04).
    - The hyphen run "exact-", "com-" is two lines, within the rule.
- **p. 30.** Table 11 (top float, `06:171–188`): `\small`, booktabs, `\addlinespace[4pt]` row rhythm and ragged P/L columns. The caption opens with the takeaway.
  - The head "Dominant ℒ𝑉 workload" wraps to two lines, while the other four heads sit level with its first line, so the head row is top-aligned. Bottom-aligning the head row (a `\makecell[b]{…}` head; `makecell` is already loaded at `main.tex:12`) or shortening it to "ℒ𝑉 workload" would square it (→ m07).
  - The xfail column uses an em dash for Vol. I ("not applicable") and 0 for Vol. IV ("none"). The distinction is defensible but is stated nowhere (observation for Carbon).
  - The §6.3 heading is in sentence case. "𝑘 ∈ {0, 1, …, 𝐾max}" (`06:195`) sits on a slightly stretched line (→ m04).
- **p. 31.** The 𝑣1–𝑣5 list. "Let" stands alone on a line before an unnumbered display, which is acceptable. Eq. (8) is a two-line `split` (`06:212–220`) whose second line is indented a `\qquad` from ⟺, with the tag vertically centred. It is well set.
  - The line "sub-8 pt tables) … splitting an over-" (`06:222–223`) is among the tightest in the paper at 0.60× the median gap, but the words do not touch. The hyphen run "micro-", "per-" is two lines.
  - The §7 heading follows. The page-final line "quota regime, … This section" (`07:9`) is slightly loose. Otherwise clean.
- **p. 32.** §7.1, with italic run-in heads.
  - Two lines have visibly stretched relation spacing: "(𝑓𝑉 = 0.35, 𝑓𝑅 = 0.40, 𝑓𝐿 = 0.80)" (`07_limitations_and_conclusion.tex:17`) and "𝑃cores = 5" (`07:19`) (→ m04).
  - "report_mtime − launchedAt" is spaced correctly here, unlike p. 22.
  - The page ends on a hyphen: "re-", with "tried paths" opening p. 33 (`07:34`). A page-final hyphen makes the reader carry half a word across the turn (→ m01). The hyphen runs "operator-"/"re-" and "single-"/"re-" are each two lines.
- **p. 33.**
  - The `\tkpath` break "glove1/ | cad-docs" falls after the slash, which is acceptable.
  - **"@pytest.mark." ends a line and "xfail(strict=True)" opens the next** (y = 469.7 pt), so the break after the dot reads like a sentence end. The explicit `\allowbreak` after "mark." in `\texttt{@pytest.mark.\allowbreak xfail(\allowbreak strict=True)}` (`07_limitations_and_conclusion.tex:47`) invites it. The same construction sits at `06:169`, `08:175` and `08:214`, where it happens not to break (→ m09).
  - Loose lines at y = 136.0 pt (1.49×) and y = 380.1 pt (1.53×, "fabricated, printed, machined, wired, …", `07:45`). Tight line at y = 265.5 pt (0.60×).
  - The §7.2 playbook list begins.
- **p. 34.** Playbook items 3–5.
  - The italic run-in label line of item 5, "Decouple multi-family authoring from compilation and audit visually." (`07:57`), is stretched.
  - §7.3 Conclusion. Tight line at y = 539.5 pt (0.60×). The hyphen runs "bind-"/"ex-" and "round-"/"hu-" are each two lines.
  - The page sets about one line short at the foot, because the Ethics heading and its first lines move to p. 35 under `\raggedbottom`. Acceptable.
- **p. 35.** The unnumbered "Ethics, LLM-use disclosure, and reproducibility" section (`07:73–85`), with run-in paragraph heads and closed em dashes. `master_references.bib` is unbroken (`07:85`). The "Reproducibility." line at y = 328.2 pt is loose (1.50×).
  - The references begin ([1]–[3]): unsrtnat numeric labels, hanging indent, `\small`. **Every URL scheme colon renders as "https ∶ //"**, the U+2236 ratio glyph with visible side gaps (→ m02).
  - DOI entries print the DOI twice, once as "doi:" and again as the URL. That is bst behaviour, so it is an observation only.
- **pp. 36–40.** References [4]–[57].
  - The ratio colon recurs in every URL and in "CorpusID∶14018070" (→ m02).
  - unsrtnat's `25\penalty0 (1)` allows breaks such as "25 | (1):1–29" ([8], [9]). That is standard bst behaviour and not filed. "URL" is often stranded at a line end with the address on the next line. Minor, not filed.
  - The series note "Total Kinematics Technical Series (16 Papers, 4 Volumes); pre-fabrication CAD, simulation, firmware, and verification monograph." repeats in about 15 self-citations ([4], [5], [10]–[22]), costing roughly 30 lines (observation for Carbon, A6).
  - Diacritics are correct. The bottom gaps on pp. 37–38 are at most five lines under `\raggedbottom`, which is acceptable.
  - [47] "Justice or prejudice? quantifying biases …" loses the capital after the question mark (`_design_system/master_references.bib:500`) (→ m11).
- **p. 41.** References [57] (continued) through [67].
  - [58] "Should we be going MAD? a look …" (`master_references.bib:406`) and [63] "… mistakes? a critical survey …" (`:306`) lose their capitals. [65] "Web content accessibility guidelines (WCAG) 2.1" (`:2868`) lowercases the title of a published standard (→ m11).
  - The Appendix A heading and two lines sit at the page foot, so the heading is kept with its text. Acceptable.
- **p. 42.** Table 12 (top float, `08_appendices.tex:12–44`) is set at the wide tier with `tabularx{\tkwidewidth-1pt}{@{}l L l@{}}`. Its ragged X column wraps short, leaving an empty gutter of about 77 pt before "First use", so the extra width buys nothing (→ m13).
  - Rows with tall scripts add about 1 pt. The caption is at the text measure.
  - In the §B text, "min(5, ⌊8.40/𝑀peak⌋) = 3" (`08:52`) has stretched relations (→ m04). "KiB/1 048 576" (`08:49`) is correctly grouped with thin spaces.
- **p. 43.** Table 13 (top float, `08:56–79`): `tabular*` with decimal-aligned S columns and threeparttable note a.
  - The note is justified on the narrow measure. It has two very loose lines and a stretched "=" in "𝑚𝑅 = 115.0 MiB" (`08:76`) (→ m04; set table notes `\raggedright`).
  - The caption has a spaced "𝑁procs × 𝑚𝑅/1024", but the text at `08:54` squeezes the × to zero (→ m04).
  - In the §C paragraph (`08:83–87`), three loose lines fall close together: y = 545.6 pt (1.57×), y = 560.6 pt (1.64×, the loosest line in the paper) and y = 590.4 pt (1.51×), with "𝑛 = 150" stretched. "04:00–" ends the line at y = 530.7 pt and "10:00" opens the next, a break after the en dash inside a time range (`08:85`) (→ m04 for the loose lines; the time-range break is filed under m01).
  - About 1 in at the foot is blank before the float page. Acceptable.
- **p. 44.** A float-only page holding Table 14 (`08:89–142`) at the wide tier. It has seven columns, including a wrapping "Key event" column, so the wide tier is justified. The `tkhair` hairlines that partition the four phases render correctly, and the S columns align.
  - The colour is reset after each hairline with `\arrayrulecolor{black}` (`08:115`, `:119`, `:127`) (→ **D001**, G5).
  - "15m load 74.60" (`08:135`) reads as "15 metres". Elsewhere the paper writes "15-minute load" (`04:24`, `05:68`, `05:168`) or "15-min load" (Table 8 note d) (→ m12).
  - The table is vertically centred on the float page, which is the LaTeX default float-page placement. Minor, not filed.
- **p. 45.** Table 15 (top float, `08:147–170`): text width, S columns, and tnote a with grouped byte counts ("10 888"). Then the "Tail-outlier audit." run-in. Clean.
  - The §D heading "Pre-fabrication strict-`xfail` inventory" sets the code word in bold mono, which is consistent. `@pytest.mark.xfail(strict=True)` sets unbroken here (`08:175`).
  - §E: "Tec-" ends the line at y = 563.4 pt, splitting the product name Tectonic (`08:223`) (→ m01). "pin-|ning" is fine.
  - The three-line mono display of the environment variables, with `\` continuations, is clean.
- **p. 46.** Table 16 (`08:179–219`): repository rows with indented description lines (`\leftskip=1.2em`), tnotes a–c with mono branch names, and superscript markers "5ᵇ", "10ᶜ", "14ᶜ". Table 17 (`08:225–236`): letterspaced small-caps heads "ROLE / RESOLVED FACE", with each face sampled in its own font, narrow and centred under a two-line caption. Clean.
- **p. 47.** The end of App. E: "--only" in mono and a one-line mono display of the tectonic command (`08:242`). "re-|builds" and "com-|piles" form a run of two. About 70 % of the page is blank, which is the natural end of the document. Clean.

---

## 4. Defect register

Paths are relative to the paper directory unless they start with `_design_system/`. "Verified" means I applied the fix in a `/tmp` copy, rebuilt it cold, and measured the result (section 4.4). **I applied nothing to the paper itself.**

### 4.1 Blocking defects

**D001 — D-GATE (G5 palette). p. 44, Table 14.**
- **Location:** `sections/08_appendices.tex:115`, `:119` and `:127`, each `\arrayrulecolor{tkhair}\midrule\arrayrulecolor{black}`.
- **Defect:** `black` is not one of the 14 `tk` tokens, so G5 fails and the paper cannot converge. Nothing changes on the page, because the reset only reaches the bottom rule, and that rule is already the sty-default `#000000`.
- **Fix (verified in Build A):** change `\arrayrulecolor{black}` to `\arrayrulecolor{tkink}` on all three lines. Build A exits 0 with zero warnings and 47 pages, and p. 44 keeps identical text. The only rendered change is that Table 14's bottom rule goes from `#000000` to tkink `#15171C`. On p. 44 the mean absolute pixel difference is 0.0135 on the 0–255 scale at 150 dpi. The only other pages that change in that build are p. 1 and pp. 35–41, and those changes come from the m02 fix. After the fix, `arrayrulecolor{black}` occurs 0 times.
- **Optional follow-up for the series, not needed for this paper:** after the paper-level fix, Table 14's top and header rules stay at the default `#000000` while its bottom rule is `#15171C`. The difference is invisible. Setting `\arrayrulecolor{tkink}` once in `tk_series.sty` would put every booktabs rule in the series on the ink token.

There are no other blocking defects. I found no overfull or underfull boxes, no overlaps, no unresolved references, no path leaks and no honesty-box edits (G1, G3, G6 and G7). D-FACT, D-CITE and D-HONESTY belong to Carbon's seat. Nothing in my pass suggests one, but I did not trace any claims.

### 4.2 Non-blocking defects

Severity uses the rubric's general anchors. *Minor* means one instance or a cosmetic slip. *Minor, recurring* means the same class appears on many pages, which is what holds A1 below 9.0.

**m01 — Hyphenation and break points (A1, "Line breaks", rubric :172). Minor, recurring.**
- (a) **Runs of more than two hyphenated line ends**, which the rule forbids:
  - p. 3: run of 4 ("litera-", "draft-", "se-", "render-") at `sections/01_introduction.tex:28–29`
  - p. 6: run of 3 ("multi-", "lock-", "coopera-") at `sections/02_related_work.tex:41–42`
  - p. 7: run of 3 ("ex-", "Lab-", "un-") at `sections/02_related_work.tex:51–52`
  - p. 19: run of 3 ("single-", "De-", "post-") at `sections/05_empirical_scaling_evaluation.tex:10`, which includes the date split "8 De-|cember"
- (b) **Wrong or misleading break points:**
  - "times-|tamps" (p. 22, `05:144`) breaks the word in the wrong place; it should break as time-stamps.
  - "Priority-|1" (p. 17, `04:83`) separates the numeral from its label.
  - "Tec-|tonic" (p. 45, `08:223`) splits a product name.
  - "04:00–|10:00" (p. 43, `08:85`) breaks inside a time range. This one is a nit.
  - "Open-|CASCADE" (p. 13, `04:13`) breaks at the name's natural boundary and is tolerable.
- (c) **Page-final hyphens:** "be-|cause" (p. 14→15, `04:23`) and "re-|tried" (p. 32→33, `07:34`). The sty sets `\brokenpenalty=5000` (`tk_series.sty:769`), which discourages these but does not forbid them.
- **Fixes:**
  - (a) Reword one line in each run and recheck. For p. 19, add `December` to the `\hyphenation{…}` list at `main.tex:23`. That one is untested, so recheck for Underfull warnings.
  - "Time-stamps": add `time-stamps time-stamp` to `main.tex:23` (tested in Build B; it adds no warning).
  - "Priority": write `Priority\nobreakdash-1` at both occurrences on `04:83`.
  - "Tectonic": write `\mbox{Tectonic}` or add it to `\hyphenation`, **and** reword `08:223`, for example by dropping "directly". In Build B, `\hyphenation{Tectonic}` on its own left a 1.66× loose line at p. 45, y = 563.4.
  - Time ranges: write `04:00\nobreakdash--10:00`, and treat the other two ranges in that sentence the same way.
  - Page-final hyphens: reword locally and recheck the page turn.
  - **Do not** add `OpenCASCADE` to `\hyphenation`. In Build B′ it caused three Underfull `\hbox` warnings at `04:13–16`, which is a G1 failure.

**m02 — URL colons set as U+2236 RATIO (A1, "Faces … no substituted glyph", rubric :161). Minor, recurring (62 instances).**
- **Where:** the p. 1 repository line and every URL on pp. 35–41, plus "CorpusID∶14018070". Each colon is the wide math ratio glyph from Libertinus Math, with visible side gaps ("https ∶ //").
- **Root cause, in this paper:** `main.tex:18` sets `\def\UrlBigBreaks{\do\/}`, which replaces url.sty's default `\do\:\do@url@hyp`. After that, `:` belongs to no url.sty character class. url.sty's math set-up therefore leaves it with unicode-math's mathcode, and unicode-math maps ASCII `:` to `\mathratio`.
- **Fix (verified in Build A):** add `\g@addto@macro\UrlOrds{\do\:}` after `main.tex:19`.
  - The colon becomes an ordinary character from the URL font (Libertinus Serif Regular), and no break is allowed after "https:".
  - U+2236 count goes from 62 to 0, with zero warnings.
  - Reference [2] loses its stranded "URL" line, so p. 35 sets 41 lines instead of 42. Pages 36–41 keep their line counts, and pp. 42–47 have identical text.
  - A 300 dpi before/after crop is saved as `p03_r4_url_colon_compare.png` in my scratch directory, outside the paper tree (path in section 6).

**m03 — CAD plate tones used as data colours (A3, palette discipline). Minor.**
- **p. 24, Fig. 4b:** the two slice-median bands are filled with `METAL[0]` `#EDEFF1` (CAD/control) and `METAL[3]` `#959CA4` (firmware) (`figures/fig4_campaign.py:222–223`). The firmware band is 0.62 min wide, so it prints as a dark-grey hairline that reads as an unlabelled reference rule.
- **Wider pattern:** the Verification-Lane tint and fill are also plate tones, `LV_TINT = METAL[0]` and `LV_FILL = METAL[2]` (`figures/p03_common.py:55, 75, 77`). `_design_system/tk_plot_style.py:155–158` reserves `TK_PLATE_TONES` for "rendered CAD and mesh plates". `#959CA4` is the only fill in `main.pdf` that is neither a token nor a token tint (section 2.6).
- **Fix:**
  - Derive the ℒV tint and fill from a token with `mix()`, for example `mix(SLATE, 0.12)` and `mix(SLATE, 0.38)`, just as `LR_TINT` and `LR_FILL` are derived from COBALT (`p03_common.py:76, 78`).
  - Draw the firmware band as a light token tint and label it directly, as the CAD/control range is labelled at `fig4_campaign.py:250`.

**m04 — Inline-maths spacing and loose justified lines (A1; the anchors' "no loose lines"). Minor, recurring. This is the most frequent A1 issue.**
- **Mechanism:**
  - Running text keeps the plain-TeX defaults `\thickmuskip = 5mu plus 5mu` and `\medmuskip = 4mu plus 2mu minus 4mu`; `tk_series.sty` does not set either.
  - With `\tolerance=700` and `\emergencystretch=1.5em` (`tk_series.sty:771–772`), justified lines that carry maths stretch relation spaces to as much as twice their natural width, and squeeze binary-operator spaces to zero.
- **Stretched relations, visible at 100 %:**
  - p. 4: "290 → 255"
  - p. 9: "(𝑛 = 21, 𝑆1)", "(𝑛 = 18, 𝑆2)", and "𝑚_R^plan = 0.10 GiB" (`03:65`)
  - p. 10: "𝑓_L = 0.80" and "𝑀peak = 1.00 GiB"
  - p. 11: "𝜆cap = RPMcap/60", on a 1.59× line
  - p. 12: three lines in Proposition 1 and its proof (`03:135–143`) and one at `03:189`
  - p. 17: "80 < 𝑊LLM < 130" (`04:83`)
  - p. 23: "90–130 → 95" and "(+74.3 %, 𝑛 = 131)"
  - p. 26: Table 9 note, "across 𝑁 = 188"
  - p. 29: "𝑡BLAS = 1" (`06:164`)
  - p. 30: "𝑘 ∈ {0, 1, …, 𝐾max}" (`06:195`)
  - p. 32: `07:17` and `07:19`
  - p. 42: `08:52`
  - p. 43: Table 13 note (`08:76`) and the §C paragraph (`08:85`)
- **Binary operators squeezed to zero:**
  - p. 13: "(1000×61.1 MiB" (`03:191`)
  - p. 22: "report_mtime−launchedAt" (`05:144`), which reads like a hyphenated compound
  - p. 43: "𝑁procs×𝑚𝑅/1024" (`08:54`). The Table 13 caption spaces the same expression correctly.
- **Loosest lines (section 2.4):**
  - p. 43: y = 560.6 pt (1.64×), 545.6 pt (1.57×) and 590.4 pt (1.51×), all at `08:85–86`
  - p. 11: y = 410.8 pt (1.59×)
  - p. 12: y = 280.6 pt (1.56×) and 249.6 pt (1.55×)
  - p. 9: y = 549.4 pt (1.54×)
  - p. 23: y = 629.1 pt (1.53×)
  - p. 33: y = 380.1 pt (1.53×, `07:45`)
  - p. 35: y = 328.2 pt (1.50×)
- **Fix, in order of preference:**
  1. Reword the worst clusters locally: p. 43 `08:85–86`, the proof lines on pp. 11–12, p. 9 and p. 23. Wrap the three short squeezed expressions (`03:191`, `05:144`, `08:54`) in `\mbox{$…$}` so they set at natural width.
  2. Set table notes ragged-right by adding `\raggedright` after `\begin{tablenotes}\footnotesize`, starting with Table 13 at `08:75` and applying it to every `tablenotes` environment. The narrow note measure cannot absorb justification.
  3. A global muskip cap is **not a free win**. I tested `\thickmuskip=5mu plus 2mu` with `\medmuskip=4mu plus 2mu minus 2mu` in Builds B and C (section 4.4).
     - It cuts the widest single gap on maths lines by about a quarter: p. 12 from 0.678 to 0.503 em, p. 11 from 0.669 to 0.492 em, p. 8 from 0.653 to 0.468 em.
     - It keeps at least 2 mu around binary operators, so they no longer collapse.
     - But the stretch moves into word spaces. Lines looser than 1.4× go from 35 to 40, lines looser than 1.6× from 1 to 2, and a new 1.77× line appears at p. 22, y = 663.9 pt (the `05:144` paragraph). Build C shows this line comes from the cap and not from the hyphenation change.
     - Adopt the cap only together with a reword of that paragraph and a fresh spacing measurement.

**m05 — Stacked scripts in running text disturb the leading (A1). Minor.**
- p. 9, y ≈ 592 pt: `$m_R^{\mathrm{plan}}$` (`03:65`) adds 2.78 pt.
- p. 11, y ≈ 289 pt: `$\overline{T}_{\mathrm{tok/req}}$` (`03:108`) adds 1.2 pt.
- p. 12: `$\overline{W}_{\mathrm{wait}}$` (`03:142` ff.) adds 1.1–1.25 pt.
- **Fix:** wrap the inline occurrences in `\smash{…}`, using `\smash[t]{…}` for the overlines (mathtools is loaded). The displays need no change.

**m06 — Inline relation split across a page turn and a float (A1). Minor.**
- p. 12 → 13: the text breaks after "…whenever 𝑊̄wait >", the full-width Table 2 follows, and only then does "𝜏TTL and demands…" continue (`03:191`).
- **Fix:** brace the relation so it cannot break: `${\overline{W}_{\mathrm{wait}} > \tau_{\mathrm{TTL}}}$`.

**m07 — Table details (A1 and A2). Minor.**
- **Table 2, panel b (p. 13, `03:171–173`):** the "𝐿⋆ / cap" cells are braced text inside S columns (`{16.7 / 13}`), so the slashes do not align; "60.0 / 48" sits about one figure-width right of "100.0 / 80". Fix: split each into two S columns joined by `@{\,/\,}`, for example `S[table-format=3.1]@{\,/\,}S[table-format=2.0]`.
- **Table 2, panel a head (p. 13, `03:158`):** `\tnote{a}` inside `\emph{…}` sets in LibertinusSerif-Italic, which I confirmed in the PDF. The panel-b and note markers are LibertinusSerif-Regular. Fix: `ref.\textup{\tnote{a}}`.
- **Table 3 (p. 18, `04:101`):** `\texttt{git status~--porcelain}` breaks after "git" and leaves it alone on a line. Fix: `\texttt{git~status~--porcelain}`.
- **Table 3 (p. 18, `04:95–101`):** the adoption cells wrap unevenly. "50/606 (8.3 %)" fits on one line, while "372/606 / (61.4 %)" and the rest take two. Fix: use `\makecell[l]{372/606\\(61.4\,\%)}` in every row, or widen the column.
- **Table 4 (p. 18, `04:143`):** a note line starts with "= other." Fix: tie each abbreviation pair, for example `Oth.~=~other`.
- **Table 11 (p. 30, `06:177`):** the two-line head "Dominant ℒ𝑉 workload" is top-aligned against one-line heads. Fix: `\makecell[lb]{Dominant\\$\mathcal{L}_V$ workload}` (makecell is loaded at `main.tex:12`), or shorten the head to "ℒ𝑉 workload".

**m08 — Figure notation does not match the text (A3). Minor.**
- **Fig. 2 (p. 14), annotation:** it reads "safe cap: floor(0.80 L*)" (`figures/fig2_rpm.py:105`), while the caption and body write ⌊0.80 𝐿⋆⌋ (`03:95`, `:185`, `:198`). The figure's 𝐿 also carries an asterisk (`L^{\mathrm{*}}`) where the text uses `L^{\star}`.
  - I checked Inter-Regular.ttf: it has no ⌊, ⌋ or ⋆ (U+230A, U+230B, U+22C6). Copying the body notation would therefore fall back to STIX Sans (`mathtext.fallback = stixsans`, `tk_plot_style.py:496`).
  - Fix: reword the annotation to "safe cap: 0.80 L*, rounded down" and add "L* = 𝐿⋆" to the caption's encoding clause.
- **Fig. 2 (p. 14), markers:** four of the 𝑃1–𝑃5 squares crowd onto the 9.60 GiB dashed rule around 𝑁 ≈ 50–130. Fix: give the squares a white edge (`mec=WHITE`) or move the rule label clear of them.
- **Fig. 4b (p. 24):** the column head reads "≥ 2 h" (`figures/fig4_campaign.py:252`) where the body has "≥2.0 h". Fix: "≥ 2.0 h".
- **Figs. 1 and 5 (pp. 3, 29):** the lane symbols are italic Inter *L*_R and *L*_V (`\tkfigLR` and `\tkfigLV`, `main.tex:33–34`), while the captions and body use calligraphic ℒ_R and ℒ_V. Inter has no U+2112 (checked). Fix: add "(*L*_R and *L*_V in the diagram)" to both captions, or set the TikZ nodes with `$\mathcal{L}_R$` from Libertinus Math.

**m09 — Code tokens broken at misleading points (A1). Minor.**
- **p. 16 (`04:62`):** `\tkpath{Tk.__init__}` breaks after its third underscore, so one line ends "Tk.__init_" and the next starts "_ (useTk=False)". `\tkpath` is a url.sty command (`tk_series.sty:468`), and url.sty allows a break after every `_`. Fix: `\texttt{Tk.\_\_init\_\_}`, as at `04:52`. `\tkpath{_tkloaded}` on the same line has the same latent break.
- **p. 23 → 24 (`05:202`):** the text breaks "dog1/cad-" | "docs" because of the `\allowbreak` after the identifier's own hyphen. The same construction appears in `glove1/…cad-docs` and `tk1/…cad-spec` (`05:202`) and in `robotics-\allowbreak builds` (`05:200–201`). Fix: keep the `\allowbreak` after the slash and remove the one after the hyphen.
- **p. 28 (`06:51`):** "master_" | "references.bib", caused by `\texttt{master\_\allowbreak references.bib}`. Fix: remove the `\allowbreak`; the occurrence at `06:163` sets unbroken without one.
- **p. 33 (`07:47`):** "@pytest.mark." | "xfail(strict=True)". A break after the dot reads like the end of a sentence. The same construction is latent at `06:169`, `08:175` and `08:214`. Fix: `\texttt{@pytest.mark.xfail}\allowbreak\texttt{(strict=True)}`, which allows a break only before the parenthesis.

**m10 — Fig. 3 labelling (A3; "Every axis is labelled quantity (unit)"). Minor.**
- **p. 20, panel a:** in the Reasoning column, the 𝑃1 dot (115.0 MiB) and 𝑃4 dot (75.4 MiB) have no labels. `spread_labels` also pushes "𝑆1" level with the unlabelled 𝑃4 dot (`figures/fig3_host.py:101–123`), so a reader can attach "𝑆1" to the wrong mark. Fix: label 𝑃1 and 𝑃4, or move "𝑆1" off with a short leader.
- **Panel b:** the y-label "1-min load average (run-queue mean)" (`fig3_host.py:149`) puts a description where the unit belongs. Fix: "1-min load average (runnable threads)".

**m11 — Lost capitals in the bibliography (A1; this is the shared series bib). Minor.**
- [47] "Justice or prejudice? quantifying …" (`_design_system/master_references.bib:500`)
- [58] "Should we be going MAD? a look …" (`:406`)
- [63] "… mistakes? a critical survey …" (`:306`)
- [65] "Web content accessibility guidelines (WCAG) 2.1" (`:2868`), which is the title of a published standard
- **Fix:** brace the capitals: `{Q}uantifying`, `{A} Look`, `{A} Critical` and `{Web Content Accessibility Guidelines}`. The file is shared, so coordinate the edit across the series. It fixes the same entries in sibling papers.

**m12 — Unit abbreviation "15m" (A1, units). Minor.**
- **p. 44, Table 14 (`08:135`):** "15m load 74.60" reads as 15 metres. Elsewhere the paper writes "15-minute load" (`01:17`, `04:24`, `05:57`, `05:68`, `05:168`, `06:60`) or "15-min load" (Table 8 note d, `05:193`).
- **Fix:** `\mbox{15-min} load 74.60`.

**m13 — Wide tier not justified (A2, "Wide tier", rubric :182). Minor.**
- **p. 42, Table 12 (`08:17`):** `tabularx{\dimexpr\tkwidewidth-1pt\relax}` leaves about 77 pt of empty gutter between the wrapped description column and "First use", so the extra width buys nothing. Fix: set the table at the text measure.
- **p. 14, Fig. 2:** the figure has two labelled panels on three axes, and the wide-tier list requires three or more panels. Fix: label the stacked axes (b) and (c) so the three-panel justification is explicit.

### 4.3 Observations (no deduction)

**For my axes (A1–A3):**
- `\tksub` and `\tksup` (`main.tex:20–21`) call `\fontsize` to make 72 % script sizes for the Inter labels in the TikZ figures. The A1 rule against `\fontsize` is about forcing text to fit, which these macros do not do. Acceptable.
- All 22 floats use `[tbp]`. The paper's sources contain no geometry change, float-parameter change, `\baselinestretch`, `\vspace`, `\vskip`, `\enlargethispage` or `\newpage`. Every `\section` has text before its first subsection, and no page has more than one callout.
- Fig. 5 (p. 29) is a single-panel schematic set at the wide tier. Its four wave columns and terminal node need the width, so I keep it.
- Not filed, because they are by design or come from bst behaviour:
  - the p. 4 foot gap, caused by the `\needspace` before the §2 heading (`tk_series.sty:621–630`) under `\raggedbottom`
  - the upright RPM unit inside italic at `03:95`
  - the rounded lane cards in Fig. 1
  - body text and rules in the sty-default `#000000` rather than tkink, which is series-wide
  - unsrtnat's volume/issue breaks, stranded "URL" labels and doubled DOIs
  - Table 14 centred vertically on its float page

**For Carbon (A6/A7):**
- **Phase 2 count:** Table 8 gives 𝑛 = 47, but `05:200` says "the 48 launched seats". This is presumably launched versus completed seats; one clause in note b would settle it.
- **Unplaced figure files:** `figures/` holds two Matplotlib "standalone mirrors" that the paper does not place: `fig_two_lane_paperorchestra_hero.{pdf,png}` (from `fig1_hero.py`) and `fig_paperorchestra_pipeline.{pdf,png}` (from `fig5_pipeline.py`). The printed Figs. 1 and 5 are inline TikZ. App. E (`08:238`) calls the mirrors "synchronized", so it is worth checking that they still match the TikZ figures (A6, reproducibility).
- **[40] Agentix/Autellix:** I checked the wording. "Agentix (formerly Autellix)" at `02:29` matches the bib title and note (`master_references.bib:576, 580`). No issue.
- **Repeated series note:** about 15 self-citations ([4], [5], [10]–[22]) repeat "Total Kinematics Technical Series (16 Papers, 4 Volumes); pre-fabrication …", which costs about 30 lines on pp. 36–40.
- **Table 11:** the xfail column uses an em dash for Vol. I and 0 for Vol. IV, and the paper never says what the difference means.

**For Neon (A4/A5):**
- **Repetition (A4):** "15-minute load 74.60 (4.97× core count)" is restated at least eight times: `01:17`, `04:24`, `05:57`, `05:68`, `05:168`, `05:193`, `06:60` and `08:135`.
- **Mixed numeral style** within one sentence: "206 standard 3-seat councils, 1 two-seat relaunch" (`05:96`).
- **Title Case term:** the defining term "Role-Specialized PaperOrchestra" (`06:9`) is in Title Case in running text, while the headings use sentence case.
- **Severity labels:** "Critical" and "Major" are capitalised mid-sentence (`05:243`, `05:251`, `06:48`, `06:211`). They are used consistently as class names; check that they are defined at first use.
- **Sentence length:** spot checks of the longest candidate sentences found none over 45 words. The longest I checked, `02:34`, is about 39 words.

**For Reviewer-2 (A8):**
- The contribution at `01_introduction.tex:229` says the model "proves queue-depth dominance over client-paced swarms". Proposition 1 (`03:132–147`) is stated and proved under deterministic fluid pacing (`03:137`, `:141`, `:145`). Either scope the contribution sentence to that assumption or say how the result carries over to stochastic arrivals.

### 4.4 Fix-verification builds (in /tmp only; nothing applied to the paper)

Each build is a copy of the reviewed sources with `_design_system` symlinked, built cold with the G1 command. I confirmed with `diff -r` that each build differs from the reviewed sources only in the lines listed. Spacing figures come from the same measurement as section 2.4; the baseline is 35 lines above 1.4×, 1 above 1.6×, and a maximum line mean of 0.460 em.

| Build | Changes on top of the reviewed sources | Exit / warnings / G1 matches | Pages | Result |
|---|---|---|---|---|
| A | D001 fix (`08:115, 119, 127` → `tkink`) and m02 fix (`\g@addto@macro\UrlOrds{\do\:}` after `main.tex:19`) | 0 / 0 / 0 | 47 | G5 is clean (0 `black`). U+2236 goes from 62 to 0. Text changes only on p. 1 and pp. 35–41 (p. 35 sets 41 lines instead of 42; pp. 36–41 keep their line counts), and pp. 42–47 are text-identical. On p. 44 only the bottom rule changes (`#000000` → `#15171C`). |
| B′ | A + `\hyphenation{time-stamps time-stamp OpenCASCADE Tectonic}` + muskip cap | 0 / **3 Underfull \hbox** (`04:13–16`) / **G1 fails** | 47 | Rejected: `OpenCASCADE` in `\hyphenation` breaks G1. |
| B | A + `\hyphenation{time-stamps time-stamp Tectonic}` + muskip cap | 0 / 0 / 0 | 47 | All 22 float deltas unchanged. Lines above 1.4×: 35 → 40; above 1.6×: 1 → 3; max 0.460 → 0.495 em. New worst lines: p. 22 y = 663.9 (1.77×), p. 45 y = 563.4 (1.66×), p. 43 y = 545.6 (1.65×). Hyphen runs over two are unchanged. |
| C | A + muskip cap only | 0 / 0 / 0 | 47 | Lines above 1.4×: 35 → 40; above 1.6×: 1 → 2; max 0.495 em. The p. 22 1.77× line is present, so the cap causes it. The p. 45 1.66× line is absent, so `\hyphenation{Tectonic}` causes it. The widest single gaps on maths lines fall: p. 12 0.678 → 0.503 em, p. 11 0.669 → 0.492 em, p. 8 0.653 → 0.468 em. |

The muskip cap is `\AtBeginDocument{\thickmuskip=5mu plus 2mu\relax\medmuskip=4mu plus 2mu minus 2mu\relax}`.

---

## 5. Scores and verdict

| Axis | Weight | Score | Basis |
|---|---|---|---|
| A1 Typography and typesetting | 0.10 | **8.5** | Owned. Recurring minor issues (m04, m01, m02, m09), plus m05, m06, m07, m11 and m12. |
| A2 Layout, hierarchy and whitespace | 0.10 | **9.0** | Owned. m13, the A2 part of m07, and three foot gaps. |
| A3 Figures, plates and data graphics | 0.15 | **9.0** | Owned. m03, m08 and m10. |
| A4 Narrative architecture | 0.10 | 9.0 | Provisional; Neon owns this axis (notes in section 4.3). |
| A5 Sentence-level clarity and voice | 0.10 | 9.0 | Provisional; Neon owns this axis (notes in section 4.3). |
| A6 Evidence fidelity, reproducibility, honesty | 0.20 | 9.0 | Placeholder for Carbon; I traced no claims. |
| A7 Citation accuracy and coverage | 0.10 | 9.0 | Placeholder for Carbon; I did not compute Citation-F1. G9 passes. |
| A8 Technical rigour | 0.15 | 9.0 | Provisional; Reviewer-2 owns this axis (note in section 4.3). |

- weighted = 0.10×8.5 + 0.10×9.0 + 0.15×9.0 + 0.10×9.0 + 0.10×9.0 + 0.20×9.0 + 0.10×9.0 + 0.15×9.0 = **8.95**
- cap = minimum axis + 0.5 = 8.5 + 0.5 = **9.0**
- **overall = min(8.95, 9.0) = 8.95.** This is provisional until Carbon, Neon and Reviewer-2 replace the A4–A8 numbers. The verdict does not depend on those numbers.

### 5.1 Why these scores

**A1 = 8.5.**
- What is book-grade:
  - The intended faces are embedded, with no Type 3 fonts and no faux styles (G10, section 2.1).
  - En dashes, em dashes and true minus signs are used correctly throughout.
  - Quantities use `\tkqty` with thin spaces.
  - Tables use booktabs only, with decimal-aligned S columns.
  - Long equations break with `split`, and headings are in sentence case.
- What is not:
  - Loose lines and stretched or squeezed inline maths recur on about 15 pages (m04); the worst line is 1.64× the median.
  - Four runs break the two-line hyphenation rule, three words break at wrong points, and two pages end on a hyphen (m01).
  - 62 substituted ratio glyphs break the "no substituted glyph" rule (m02).
  - Code identifiers break at misleading points (m09).
  - Smaller items: m05, m06, m07, m11 and m12.
- That is "recurring minor issues", which sits between the 8.0 and 9.0 anchors and goes beyond the axis-specific 9 anchor ("a few loose lines or unit-spacing slips").
- **To reach 9.5:** fix m02, m01, m09, m06, m11 and m12, and reword locally until every line is below 1.5×.
- **To reach 10:** also fix m05 and m07, and leave no line above about 1.4×.

**A2 = 9.0.**
- What works:
  - The page grid is untouched.
  - All 22 floats are `[tbp]` and land on the page of their first reference (6) or the next page (16).
  - Callouts are rationed and there are no stacked headings.
  - No two-page stretch outside the bibliography lacks running text.
  - Every mark sits inside the 6.5 in tier.
- What is not:
  - The wide tier is not justified for Table 12 and not made explicit for Fig. 2 (m13).
  - Heads and cells are misaligned in Tables 3 and 11 (m07).
  - There are foot gaps of 0.7–1.1 in on pp. 4, 17 and 43. They follow from `\raggedbottom` and are by design, but they are visible.
- **To reach 9.5:** fix m13 and m07.
- **To reach 10:** also close the foot gaps with content edits, not frame changes.

**A3 = 9.0.**
- What works:
  - The three data figures pass `tk_plot_style --audit` (73 checks, 0 failed).
  - They use Inter at 7–8 pt, direct labels, no legends or titles, muted dashed grids and the house dash patterns.
  - Shape encoding keeps them legible in greyscale.
  - Every caption opens with its takeaway.
  - The TikZ diagrams follow the house style, with orthogonal routing and no collisions.
- What is not:
  - CAD plate tones are used as data colours, including the only non-token fill in the PDF (m03).
  - Figure notation differs from the text (m08).
  - Fig. 3 has unlabelled dots, and one y-label is not in "quantity (unit)" form (m10).
- **To reach 9.5:** fix m03, m10, and the ⌊⌋, 𝐿⋆ and ℒ items of m08.
- **To reach 10:** also fix the crowded 𝑃 squares and write "≥ 2.0 h".

**A4, A5 and A8 (provisional), A6 and A7 (placeholders) = 9.0.**
- These are not my axes. The provisional scores reflect what I saw while reading:
  - contributions cross-referenced to the sections that deliver them
  - section openings that say what each section is for
  - limitations placed before the conclusion
  - sibling papers cited by series key
  - no G4 hits
  - a stated proposition with a proof that can be checked step by step
- The notes in section 4.3 are for the seats that own these axes.

### 5.2 Verdict

**NEEDS_REVISION.** Each of the following blocks convergence on its own, and all three hold:
1. Pre-gate G5 fails, which is the blocking D-GATE defect D001.
2. A1 = 8.5, below the 9.0 minimum for every axis.
3. overall = 8.95, below 9.5.

### 5.3 Minimum fix list, in order

1. **D001:** `\arrayrulecolor{black}` → `\arrayrulecolor{tkink}` at `08:115`, `:119` and `:127` (verified).
2. **m02:** add `\g@addto@macro\UrlOrds{\do\:}` after `main.tex:19` (verified).
3. **m04:**
   - Reword the worst lines: p. 43 `08:85–86`, pp. 11–12, p. 9 and p. 23.
   - Wrap the three squeezed expressions in `\mbox`.
   - Make table notes ragged-right.
   - If the global muskip cap is adopted, also reword the `05:144` paragraph (Build C).
4. **m01:**
   - Break up the four hyphen runs.
   - Add `time-stamps` to `\hyphenation`.
   - Write `Priority\nobreakdash-1`.
   - Protect Tectonic and reword `08:223`.
   - Protect the time ranges.
   - Remove the two page-final hyphens.
5. **m09:** the four code-token breaks.
6. **m06:** brace the relation at `03:191`.
7. **m11:** the series bib, coordinated across papers.
8. **m12:** `\mbox{15-min} load` at `08:135`.
9. **m10:** Fig. 3 labels and y-label.
10. **m07:** the table details.
11. **m03:** a token-derived ℒV tint and fill, and a labelled firmware band.
12. **m13:** Table 12 at the text measure, and (b)/(c) labels on Fig. 2.
13. **m05:** `\smash` the stacked inline scripts.
14. **m08:** the figure notation.

**Recheck after the fixes:**
- Run G1–G10 again with a cold build.
- Measure word spacing (section 2.4) and hyphen runs (section 2.5) again.
- View pp. 1, 3, 6–7, 9–14, 16–20, 22–24, 28–30, 32–33 and 35–45 again.

---

## 6. Integrity check (end of audit)

- **Reviewed PDF unchanged:** `shasum -a 256 main.pdf` = `abfb0686a370daba2908c9b629ddfc00aad3f3c4ad369fedd2e8a0ebfc50db65`, the same value as at the start.
- **Paper tree untouched:**
  - `find` (with `reviews/` pruned, so nothing in it was listed) reports no file newer than the reviewed-PDF copy made at the start of the audit. That includes `pages/`, `figures/`, `sections/`, `main.tex` and the build products.
  - There is no `__pycache__` anywhere in the paper directory.
- **`_design_system/` untouched:**
  - No file is newer than the same reference.
  - `__pycache__/` still holds exactly its four pre-existing files with their original timestamps: `tk_plot_style.cpython-312.pyc` (Dec 8 22:42), `-313.pyc` (Dec 9 06:55), `validate_bib.cpython-312.pyc` (Dec 9 04:26) and `-313.pyc` (Dec 9 03:44).
- **Blindness:** I opened, listed or searched nothing under `reviews/` except this file, by its exact path.
- **Scratch:**
  - I removed every `/tmp` build copy (`/tmp/p03_r4_opus`, `/tmp/p03_r4_fixA`, `/tmp/p03_r4_fixB`, `/tmp/p03_r4_fixC`).
  - The m02 before/after crop and the three spacing-measurement outputs (reviewed, Build B, Build C) are kept outside the paper tree, in `/Users/tarushvkosgi/.t3/userdata/providers/antigravity/c8a8dcc53c0cab1a7b40324ddfd223c075c5f00370e91f4779f314fc24bd70b0/antigravity-acp/brain/1d8c1a56-d849-4cd9-a6a1-d2d07729d7d8/scratch/` as `p03_r4_url_colon_compare.png`, `p03_r4_layout_reviewed.txt`, `p03_r4_layoutB.txt` and `p03_r4_layoutC.txt`.

**Final verdict: NEEDS_REVISION.** Pre-gate G5 fails (D001), A1 = 8.5, overall = 8.95 (weighted 8.95, cap 9.0).
