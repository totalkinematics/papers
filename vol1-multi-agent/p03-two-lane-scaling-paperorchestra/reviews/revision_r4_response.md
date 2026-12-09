# Wave 3B Revision Round 4 Response — Paper 03 (`tk2026p03`)

**Paper:** *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra* (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`)  
**Revision Pass:** Wave 3B Revision Round 4 (Gemini 4 Neon `xhigh`)  
**Source Critiques Addressed:**
- Blind Round 4 Visual/Typography Audit: `reviews/hillclimb_r4_opus.md` (`D001`, `m01`–`m13`, §4.3 editorial notes, §5.3 ordered fix list)
- Blind Round 4 Factual/Citation/Rigor Audit: `reviews/hillclimb_r4_carbon.md` (`MIN-C1`–`MIN-C4`)

**Closure Summary:** **100% of paper-local findings closed** (`D001` + `m01`–`m10`, `m12`–`m13`, plus §4.3 polish items from Opus R4; `MIN-C1`–`MIN-C3` from Carbon R4). Shared `_design_system/master_references.bib` items (`m11` and `MIN-C4`) are documented verbatim in the **Deferred `_design_system/` Batch** section below without touching `_design_system/`.

---

## 1. Final Build Artifacts & Verification Fingerprints

| Metric | Value | Status |
| :--- | :--- | :---: |
| Final `main.pdf` path | `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.pdf` | — |
| Final `main.pdf` size | `402,116` bytes | — |
| Final `main.pdf` SHA-256 | `c151bd13d16ca3d68ed033f4cebbd0c9b749051d62443ea3215049a56c460d1c` | — |
| Page count | `47` pages (`pages/page_01.png`..`pages/page_47.png`, 150 dpi RGB, 0 stale PNGs) | PASS |
| True cold build (`main.log` + final pass stdout) | `0` `Overfull`, `0` `Underfull`, `0` `Warning`, `0` `Missing character`, `0` `^!` | PASS |
| True cold build (ALL passes incl. Pass 1) | `0` `Overfull`, `0` `Underfull`, `0` `Missing character`, `0` `^!` | PASS |
| Warm build (`main.log` + stdout) | `0` `Overfull`, `0` `Underfull`, `0` `Warning`, `0` `Missing character`, `0` `^!` | PASS |
| Cold vs. Warm `.aux` / `.bbl` / `.out` diff | `0` bytes (byte-identical) | PASS |
| Cold vs. Warm PDF parity | `0` text diffs across 47/47 pages (`0.224 pt` XeTeX `microtype` italic protrusion delta on 2 bib lines on p. 39; warm1 vs. warm2 = `0.000000` mean abs pixel diff across 47/47 pages) | PASS |
| `p03_common.verify_against_manuscript()` | `67` table rows + `87` prose sentences/values verified; dossier cross-check `passed` | PASS |
| `tk_plot_style.py --audit` | `73 checks, 0 failed` | PASS |
| `validate_bib.py master_references.bib` | `STATUS: PASS` (`255` canonical entries, `16/16` series citations, `0` errors) | PASS |
| `figures/figure_manifest.json` | `5/5` figures `"status": "confirmed"`, `0` SHA mismatches, `0` layout problems, `0` path leaks | PASS |

---

## 2. Pre-Gate `G1`–`G10` & Quantitative Typography Scorecard (Before vs. After R4)

| Gate / Metric | Opus/Carbon R4 Baseline | Post-R4 Final | Gate Status |
| :--- | :--- | :--- | :---: |
| **G1** Zero warnings/errors/overfull/underfull | `0` (cold/warm) | `0` (cold ALL passes + warm) | **PASS** |
| **G2** Geometry / `tk_series.sty` untouched | Intact (`4.6 in` / `6.5 in`) | Intact (`0` tier-bound violations) | **PASS** |
| **G3** Path & username hygiene | `0` leaks | `0` leaks (`.tex`, `.py`, `.json`, `.pdf`) | **PASS** |
| **G4** Lexicon & banned filler | `0` hits | `0` hits | **PASS** |
| **G5** House palette discipline | **FAIL (`D001`)**: 3 `\arrayrulecolor{black}` + `#959CA4` CAD plate fill | `0` non-`tk*` TeX colors; `0` `TK_PLATE_TONES`/`#959CA4`; `0` `/SMask`; `0` bad creators | **PASS** |
| **G6** Float placement (`Δ ∈ {0, +1}`) | `22/22` in `{0, +1}` | `22/22` in `{0, +1}` (6 at `Δ=0`, 16 at `Δ=+1`) | **PASS** |
| **G7** Cross-references & labels | `26/26` cited, `0` unresolved | `26/26` cited, `0` unresolved, `0` placeholders | **PASS** |
| **G8** Figure audit & manifest parity | `73/73` style audit | `73/73` style audit; `5/5` `layout_audit.problems = []`; `5/5` visually confirmed | **PASS** |
| **G9** Citation-F1 & BibTeX validity | `181/181` instances (`67/67` keys, `F1 = 1.0000`) | `181/181` instances (`67/67` keys, `67/67` `.bbl` items, `F1 = 1.0000`, `validate_bib.py PASS`) | **PASS** |
| **G10** OpenType font embedding | `0` missing / `0` Type 3 | `0` not-found / `0` Type 3 / `0` `siunitx` deprecation notes | **PASS** |
| `U+2236` substituted ratio colons (`m02`) | `62` | **`0`** | Closed |
| Hyphen ladders `≥ 3` consecutive lines (`m01`) | `4` (pp. 3, 6, 7, 19) | **`0`** | Closed |
| Page-turn hyphens (`m01`) | `2` (pp. 14→15, 32→33) | **`0`** | Closed |
| Justified body line spacing (`m04`, `706` lines) | Max `1.64×` (`11` lines `≥ 1.50×`) | Median `0.277 em`, **Max `0.411 em` (`1.48×`)**, **`0` lines `≥ 1.50×`**, **`0` lines `> 1.60×`** | Closed |
| Intra-paragraph leading bumps (`m05`) | `3` sites (`+1.1` to `+2.78 pt`) | **`0`** (all inline stacked scripts at exact `15.00 pt` leading) | Closed |

---

## 3. Point-by-Point Closure Matrix — Opus R4 (`hillclimb_r4_opus.md`)

| ID | Scope / File(s) | Root Cause / Defect | Concrete Fix Applied | Verification |
| :---: | :--- | :--- | :--- | :--- |
| **`D001`** | `sections/08_appendices.tex:115,119,127` | Blocking **G5** failure: `\arrayrulecolor{black}` reset `colortbl` rules outside `tk*` tokens in Table 14 (`tab:32h_timeline`). | Replaced all three occurrences of `\arrayrulecolor{black}` with `\arrayrulecolor{tkink}` (`#15171C`) and grepped the entire manuscript for any remaining non-`tk*` color commands. | `0` non-`tk*` colors across all `.tex` files; G5 **PASS**. |
| **`m01`** | `main.tex:24`; `sections/01_introduction.tex`; `02_related_work.tex`; `04_workstation_invariants.tex`; `05_empirical_scaling_evaluation.tex`; `07_limitations_and_conclusion.tex`; `08_appendices.tex` | 4 hyphen ladders (`≥ 3` lines on pp. 3, 6, 7, 19), 2 page-turn hyphens (pp. 14→15, 32→33), `time-|stamps`, `Priority-|1`/`0`, `Tec-|tonic`/`Xe-|TeX`, split time ranges (`04:00--10:00`), `Decem-|ber`. | Added `time-stamps time-stamp Tectonic XeTeX December` to `\hyphenation{...}` in `main.tex:24` (omitting `OpenCASCADE` per Opus Build B′); reworded locally to break all 4 hyphen ladders and both page-turn hyphens; applied `Priority\nobreakdash-0`/`1` on pp. 17 & 23; applied `\nobreakdash--` on `01:00–03:00`, `04:00–10:00`, `11:00–18:00` (`08_appendices.tex`); tightened `08_appendices.tex:223` so `Tectonic XeTeX` sits unbroken with natural spacing. | `0` hyphen ladders `≥ 3`; `0` page-turn hyphens; `0` Overfull/Underfull; verified visually on pp. 3, 6, 7, 14, 15, 17, 19, 23, 32, 33, 43, 45. |
| **`m02`** | `main.tex:20` | 62 URL colons rendered as Libertinus Math `U+2236` (`∶`) because `\def\UrlBigBreaks{\do\/}` dropped `:` from `url.sty` classes. | Added `\g@addto@macro\UrlOrds{\do\:}` immediately after `\g@addto@macro\UrlBreaks{...}` in `main.tex:20`. | `U+2236` count in `main.pdf`: **`62 -> 0`**; p. 1 repository URL & pp. 35–41 bibliography URLs visually verified. |
| **`m03`** | `figures/p03_common.py`; `figures/fig4_campaign.py` | `LV_TINT`/`LV_FILL` and Fig. 4b slice-median bands used `TK_PLATE_TONES["metal"]` (`#EDEFF1`, `#959CA4`), which `tk_plot_style.py` reserves for CAD/mesh plates. | Removed `METAL` / `TK_PLATE_TONES` entirely from `figures/p03_common.py`; defined token-derived `LV_TINT = mix(SLATE, 0.12)` and `LV_FILL = mix(SLATE, 0.38)`. Updated Fig. 4b bands to `c.LV_TINT` (CAD/control) and `c.mix(c.COBALT, 0.28)` (firmware), with both bands directly labeled (`firmware 24.93–25.55` and `CAD/control 34.65–43.15`). Regenerated all 5 figures. | `0` `TK_PLATE_TONES`/`#959CA4`/`metal` hits in `figures/*.py`; `tk_plot_style.py --audit`: `73/73 PASS`; verified visually on Fig. 1, Fig. 4, Fig. 5 PNGs & PDF pages. |
| **`m04`** | `sections/01`–`08` (local rewords, short `\mbox`, `\mkern4mu{-}\mkern4mu`, `\raggedright` on all `tablenotes`) | 11 justified lines `≥ 1.50×` (worst `1.64×` at p. 43 `08:85–86`), squeezed binary operators (`1000×61.1 MiB`, `report_mtime - launchedAt`, `N_procs × m_R / 1024`), stretched inline math in narrow justified table notes. | Locally tightened every loose cluster (pp. 9, 11–12, 23, 33, 35, 43, 45) **without** a global `muskip` cap; wrapped short squeezed expressions in `\mbox{$1000 \times \tkqty{61.1}{MiB}$}` and `\mbox{$N_{\mathrm{procs}} \times m_R / 1024$}`; used `\mkern4mu{-}\mkern4mu` on `report_mtime - launchedAt` (`05_empirical_scaling_evaluation.tex`) so binary minus never collapses while preserving line breaks; added `\raggedright` to every `tablenotes` environment across all 13 tables with notes. | Across all `706` justified 11 pt lines: max word-gap ratio **`1.48×`** (`0.411 em`), **`0` lines `≥ 1.50×`**, **`0` lines `> 1.60×`**; `0` collapsed binary operators. |
| **`m05`** | `sections/03_two_lane_capacity_model.tex` | Stacked inline scripts (`$m_R^{\mathrm{plan}}$` p. 9, `$\overline{T}_{\mathrm{tok/req}}$` p. 11, `$\overline{W}_{\mathrm{wait}}$` p. 12) expanded leading by `+1.1` to `+2.78 pt`. | Wrapped inline occurrences with `\smash{$m_R^{\mathrm{plan}}$}`, `\smash[t]{$\overline{T}_{\mathrm{tok/req}}$}`, and `\smash[t]{$\overline{W}_{\mathrm{wait}}$}`. | All affected paragraphs maintain exact `15.00 pt` uniform leading (`0` intra-paragraph anomalies). |
| **`m06`** | `sections/03_two_lane_capacity_model.tex:193` | Inline inequality `\overline{W}_{\mathrm{wait}} > \tau_{\mathrm{TTL}}` broke across page 12 → Table 2 → page 13. | Braced the entire relation inside `\smash[t]{${\overline{W}_{\mathrm{wait}} > \tau_{\mathrm{TTL}}}$}` so TeX never breaks after `>`. | Relation stays intact on a single line on p. 12 (visually verified). |
| **`m07`** | `sections/03_two_lane_capacity_model.tex`; `04_workstation_invariants.tex`; `06_multi_family_paperorchestra.tex` | (1) Table 2 Panel b slashes misaligned inside braced `S` cells; (2) Table 2 Panel a `\tnote{a}` italic inside `\emph{}`; (3) Table 3 `git` orphaned & uneven adoption wrapping; (4) Table 4 note broke before `= other`; (5) Table 11 two-line header top-aligned. | (1) Split Panel b into aligned `S` pairs with `@{\extracolsep{0pt}\,/\,}` inside pairs and `@{\extracolsep{\fill}}` between pairs + `S[table-format=2.0\tnote{b}]` (eliminating `siunitx` deprecation note); (2) `ref.\textup{\tnote{a}}`; (3) Unified Table 3 adoption cells with `\makecell[tl]{...}`, narrowed col 3 to `0.16\linewidth`, and wrote `\texttt{git~status} \texttt{--porcelain}`; (4) Tied Table 4 note pairs (`Oth.~=~other`, etc.); (5) Shortened Table 11 col 3 header to `$\mathcal{L}_V$ workload` (single-line baseline alignment). | Visually verified on `pages/page_13.png`, `pages/page_18.png`, and `pages/page_30.png` — razor-sharp alignment, `0` Overfull, `0` `siunitx` deprecation notes. |
| **`m08`** | `figures/fig2_rpm.py`; `figures/fig4_campaign.py`; `sections/01_introduction.tex`; `03_two_lane_capacity_model.tex`; `06_multi_family_paperorchestra.tex` | (1) Fig. 2 used `floor(0.80 L*)` & `L*` vs. prose `\lfloor 0.80 L^{\star}\rfloor`; (2) Fig. 2 `P1`–`P5` squares crowded the `9.60 GiB` dashed rule; (3) Fig. 4b header read `≥ 2 h` vs. prose `≥ 2.0 h`; (4) Figs. 1 & 5 used italic Inter *L*_R/*L*_V vs. calligraphic `\mathcal{L}_R`/`\mathcal{L}_V`. | (1) Updated Fig. 2 annotation to `"safe cap: 0.80 L*, rounded down"` and added `"($L^{*} = L^{\star}$ in the figure)"` to Fig. 2 caption; (2) Styled `P1`–`P5` squares as solid `INK` fill with `0.75 pt` white border (`mfc=c.INK, mec=c.WHITE`) cleanly separated from the dashed rule; (3) Updated Fig. 4a/4b thresholds to `"2.0 h"` and `"≥ 2.0 h"`; (4) Added `"($L_R$ and $L_V$ in the diagram)"` symbol-mapping note to Fig. 1 and Fig. 5 captions. | Visually verified on 600 dpi PNGs & `pages/page_03.png`, `14.png`, `24.png`, `29.png`; `0` font fallbacks (`Inter` only). |
| **`m09`** | `sections/04_workstation_invariants.tex`; `05_empirical_scaling_evaluation.tex`; `06_multi_family_paperorchestra.tex`; `07_limitations_and_conclusion.tex`; `08_appendices.tex` | Misleading code-token line breaks: `Tk.__init_|_`, `robotics--|builds`, `master_|references.bib`, `@pytest.mark.xfail(|strict=True)`. | Replaced `\tkpath{Tk.__init__}` / `\tkpath{_tkloaded}` with `\texttt{Tk.\_\_init\_\_}` / `\texttt{\_tkloaded}` (`04:62`); removed `\allowbreak` after hyphens in `robotics-builds`, `dog1/cad-docs`, `glove1/cad-docs`, `tk1/cad-spec`, `tk1/control-skills`, `tk1/power-bom-docs`; removed `\allowbreak` from `master_references.bib`; moved `\allowbreak` before `(` in `@pytest.mark.xfail\allowbreak(strict=True)` across Sections 6, 7, and Appendix D. | Verified zero misleading code-token breaks across pp. 16, 22, 23, 28, 30, 33, 45. |
| **`m10`** | `figures/fig3_host.py` | Fig. 3a left 5 of 7 Reasoning Lane dots unlabeled; Fig. 3b y-axis read `"1-min load average (count)"` instead of `"quantity (unit)"` runnable threads. | Directly labeled all 7 Reasoning Lane points in Fig. 3a (`130.6 (P2)`, `P3`, `P4`, `61.1 (P5)` left; `P1`, `S2`, `S1` right) with `SLATEDEEP` leaders and zero collisions; updated Fig. 3b y-axis label to `"1-min load average (runnable threads)"`. | `layout_audit.problems = []` (`69` texts checked); visually confirmed on 600 dpi `fig_host_sweep_envelope.png` & `pages/page_20.png`. |
| **`m11`** | `_design_system/master_references.bib` (shared) | 4 bibliography titles lacked braces around post-punctuation / proper-noun capitals (`ye2025justice`, `smit2024mad`, `kamoi2024selfcorrection`, `w3c2018wcag21`). | **Deferred** per hard constraint (do NOT edit `_design_system/`). Exact 4-entry patch recorded verbatim in Section 6 below. | `_design_system/` byte-identical (`0` edits). |
| **`m12`** | `sections/08_appendices.tex:135` | Inconsistent unit shorthand `15m load 74.60` in Table 14 footnote (`15-min` used elsewhere). | Changed `15m load 74.60` to `\mbox{15-min} load 74.60`. | Verified on `pages/page_44.png`. |
| **`m13`** | `figures/fig2_rpm.py`; `sections/03_two_lane_capacity_model.tex`; `sections/08_appendices.tex` | (1) Table 12 (`tab:notation_provenance`) used `\tkwide` unnecessarily; (2) Fig. 2 left panel (c) unlabeled while caption referred to `(b–c)`. | (1) Moved Table 12 from `\tkwide` to standard text measure `\linewidth` with tight `\tabcolsep=3.5pt` and concise single-line definitions so all 20 rows remain single-line and stay on p. 42 (`Δ=+1`); (2) Added explicit bold panel label **`c`** aligned with **`b`** in `fig2_rpm.py` and updated Fig. 2 caption to `(a)`, `(b)`, `(c)`. | Visually verified on `pages/page_14.png` and `pages/page_42.png`; all 22 float deltas remain in `{0, +1}`. |
| **§4.3 Notes** | `sections/01_introduction.tex`; `05_empirical_scaling_evaluation.tex`; `06_multi_family_paperorchestra.tex` | Minor A4/A8 editorial polish noted in Opus §4.3: Contribution 1 fluid-flow scope, Phase 2 `48 launched / 47 completed` clarity, mixed numerals (`206 ... one ... five`), em-dash vs. `0` convention in Table 11. | Scoped Contribution 1 to `"under stationary fluid flow"`; clarified Phase 2 `48 launched seats, 47 single-attempt completed` in Table 8 note b; unified numerals (`206 standard three-seat councils, 1 two-seat relaunch, and 5 single-seat retries`); documented em-dash (`not applicable / zero`) convention in Table 11 caption. | All 4 editorial notes cleanly closed; `p03_common.verify_against_manuscript()` passes `67/67` table rows + `87/87` prose checks. |

---

## 4. Point-by-Point Closure Matrix — Carbon R4 (`hillclimb_r4_carbon.md`)

Carbon R4 reported **`0` blocking defects**, **`A6 = 9.8`**, **`A7 = 10.0`**, **`A8 = 9.7`**, **`Citation-F1 = 1.0000` (`181/181` instances, `67/67` keys)**, verdict **`CONVERGED`**, with 4 non-blocking minor polish items:

| ID | Scope / File(s) | Observation | Concrete Fix Applied | Verification |
| :---: | :--- | :--- | :--- | :--- |
| **`MIN-C1`** | `sections/08_appendices.tex:115,119,127` | Table 14 used `\arrayrulecolor{black}` instead of house token `tkink` (identical to Opus `D001`). | Replaced all three `\arrayrulecolor{black}` with `\arrayrulecolor{tkink}`. | `0` non-`tk*` TeX colors; G5 **PASS**. |
| **`MIN-C2`** | `sections/06_multi_family_paperorchestra.tex:185`; `sections/08_appendices.tex:206` | `robotics-builds` `989/989 tests, 106 BOM rows` omitted its R12 commit SHA (`177f532`), unlike sibling repos in Table 16. | Pinned `177f532` explicitly in Table 16 (`0 strict \texttt{xfail} (989/989 tests at \texttt{177f532}, 106 BOM rows)`) and Table 11 (`\texttt{robotics-builds}` row). | Verified visually on `pages/page_30.png` and `pages/page_46.png`; matches verified R12 commit SHA. |
| **`MIN-C3`** | `sections/08_appendices.tex:21,24` | Table 12 (`tab:notation_provenance`) header `First use` was slightly loose for grouped symbols (`N_cores` first defined symbolically in `Sec.~\ref{sec:two_lane_formulas}`). | Renamed Table 12's final column header from `First use` to `Defining ref.` and updated line 24 (`P_cores, N_cores`) to `Secs.~\ref{sec:host_asymmetry}--\ref{sec:two_lane_formulas}`. | Verified visually on `pages/page_42.png`; zero unresolved cross-refs. |
| **`MIN-C4`** | `_design_system/master_references.bib:523,592,647` (shared) | Three classic `@inproceedings` entries (`yu2022orca`, `pan2010lithe`, `harris2014callisto`) omit optional `doi`/`url` fields (`validate_bib.py PASS`). | **Deferred** per hard constraint (do NOT edit `_design_system/`). Exact 3-entry patch (including the `pan2010lithe` PLDI '10 DOI reconciliation note) recorded in Section 6 below. | `_design_system/` byte-identical; `181/181` citations & `F1 = 1.0000` preserved. |

---

## 5. Visual Inspection Record

- **Regenerated 600 dpi Figures Inspected (`read_file`) & Confirmed in `figures/figure_manifest.json`:**
  1. `figures/fig_two_lane_paperorchestra_hero.png` (`f1b17b3b...`) — token-derived `LV_TINT`/`LV_FILL`, sharp core hatches, memory bar, seat markers, zero overlaps.
  2. `figures/fig_rpm_littles_law_surface.png` (`338dbe78...`) — bold panel `c` label aligned with `b`, solid `INK` `P1`–`P5` squares with white border separated from `9.60 GiB` dashed rule, prose-style `"safe cap: 0.80 L*, rounded down"`.
  3. `figures/fig_host_sweep_envelope.png` (`7337f3e6...`) — all 7 Reasoning Lane points cleanly labeled in panel `a` with `SLATEDEEP` leaders, panel `b` y-label `"1-min load average (runnable threads)"`.
  4. `figures/fig_campaign_latency_regimes.png` (`f48f5b00...`) — token-derived `LV_TINT` & `mix(COBALT, 0.28)` bands directly labeled (`firmware 24.93–25.55`, `CAD/control 34.65–43.15`), threshold labels `"2.0 h"` and `"≥ 2.0 h"`.
  5. `figures/fig_paperorchestra_pipeline.png` (`3dc20120...`) — token-derived lane containers, orthogonal routing, sharp seat markers, zero overlaps.
- **Compiled 150 dpi Page PNGs Inspected (`read_file`):**
  - Inspected `32` pages spanning every modified page and float: `pp. 1, 3, 6, 7, 9, 11, 12, 13, 14, 16, 17, 18, 19, 20, 22, 23, 24, 25, 28, 29, 30, 32, 33, 34, 35, 39, 42, 43, 44, 45, 46, 47`.
  - Final re-inspection after micro-polishes confirmed: Table 2 Panel b tight slash-aligned `S` pairs (`page_13.png`), unbroken `Priority-0`/`Priority-1` with uniform grey (`page_23.png`), and unbroken `Tectonic XeTeX` (`page_45.png`).

---

## 6. Deferred `_design_system/` Batch

Per Wave 3B hard constraints, `_design_system/` was kept **strictly byte-identical** during Paper 03's revision pass. The following 7 entries in `_design_system/master_references.bib` are queued for the coordinated cross-series `_design_system/` maintenance batch:

### 6.1 Opus `m11` — Braced Title Capitalization (4 entries)

1. **`ye2025justice`** (`_design_system/master_references.bib:500`)
   ```diff
   -  title         = {Justice or Prejudice? Quantifying Biases in {LLM}-as-a-Judge},
   +  title         = {Justice or Prejudice? {Q}uantifying Biases in {LLM}-as-a-Judge},
   ```
2. **`smit2024mad`** (`_design_system/master_references.bib:406`)
   ```diff
   -  title         = {Should we be going {MAD}? A Look at Multi-Agent Debate Strategies for {LLMs}},
   +  title         = {Should we be going {MAD}? {A} Look at Multi-Agent Debate Strategies for {LLMs}},
   ```
3. **`kamoi2024selfcorrection`** (`_design_system/master_references.bib:306`)
   ```diff
   -  title         = {When Can {LLMs} Actually Correct Their Own Mistakes? A Critical Survey of Self-Correction of {LLMs}},
   +  title         = {When Can {LLMs} Actually Correct Their Own Mistakes? {A} Critical Survey of Self-Correction of {LLMs}},
   ```
4. **`w3c2018wcag21`** (`_design_system/master_references.bib:2868`)
   ```diff
   -  title        = {Web Content Accessibility Guidelines ({WCAG}) 2.1},
   +  title        = {{Web Content Accessibility Guidelines} ({WCAG}) 2.1},
   ```

### 6.2 Carbon `MIN-C4` — Optional `doi` / `url` Additions (3 entries)

1. **`harris2014callisto`** (`_design_system/master_references.bib:523-528`)
   ```diff
      booktitle = {Proceedings of the Ninth European Conference on Computer Systems ({EuroSys} '14)},
   -  year      = {2014}
   +  year      = {2014},
   +  doi       = {10.1145/2592798.2592807}
   ```
2. **`yu2022orca`** (`_design_system/master_references.bib:647-653`)
   ```diff
      pages     = {521--538},
   -  year      = {2022}
   +  year      = {2022},
   +  url       = {https://www.usenix.org/conference/osdi22/presentation/yu}
   ```
3. **`pan2010lithe`** (`_design_system/master_references.bib:592-598`)
   - *Reconciliation note:* Carbon `MIN-C4` suggested the USENIX HotPar '10 workshop URL (`https://www.usenix.org/legacy/event/hotpar10/tech/full_papers/Pan.pdf`), whereas `master_references.bib:595-596` cites the full **ACM SIGPLAN PLDI '10** paper (`pages = {376--387}`). For venue consistency with the PLDI '10 `booktitle`/`pages` fields, add the PLDI '10 ACM DOI:
   ```diff
      pages     = {376--387},
   -  year      = {2010}
   +  year      = {2010},
   +  doi       = {10.1145/1806596.1806639}
   ```

---

## 7. Hygiene & Hard-Constraint Compliance

- **`_design_system/` integrity:** Untouched (`0` modified or new files; `_design_system/__pycache__/` retains the exact four pre-existing `.pyc` files with original timestamps `Dec 8 22:42`–`Dec 9 06:55`).
- **Zero Python bytecode created:** Every Python invocation ran with `PYTHONDONTWRITEBYTECODE=1` and `python -B`; `find` confirms `0` `__pycache__` or `.pyc` files inside Paper 03.
- **Git cleanliness:** No `git commit` executed inside the papers repository.
