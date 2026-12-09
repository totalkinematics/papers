# Paper 03 (`tk2026p03`) — Wave 3B Revision Round 1 Response

- **Monograph:** *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra* (Vol. I, Paper 03 of 16)
- **Directory:** `vol1-multi-agent/p03-two-lane-scaling-paperorchestra`
- **Inputs closed:**
  - Opus R1 blind critique (`reviews/hillclimb_r1_opus.md`): **18/18 Critical** (`C01–C18`), **28/28 Major** (`M01–M28`), **23/24 Minor** (`m01–m13, m15–m24`; `m14` base-level bibliography format is out-of-scope per shared `_design_system` freeze), **35/35 D-class blocking entries** (`D001–D035`)
  - Carbon R1 blind forensic/Citation-F1 audit (`reviews/hillclimb_r1_carbon.md`): **1/1 Major** (`M1`), **6/6 Minor** (`m1–m6`, including all 6 Wave-3A caption disclosures; shared-`.bib` P04/P08 title notes documented as out-of-scope while in-paper P08 phrasing is aligned)
- **Final build:** `49` pages (`main.pdf`, `443,233 B`), `main.bbl` retained (`31,145 B`), `49` clean `150 dpi` page rasters (`pages/page_01.png`..`pages/page_49.png`), `5` regenerated `6.50 in` figures (`figures/figure_manifest.json` confirmed clean), **`Citation-F1 = 1.000`** (`67/67` unique keys resolved with `0` `main.blg` warnings).

---

## 1. Automated Pre-Gate Verification (`G1–G10`)

Every automated gate from `_design_system/visual_rubric.md` §6 was executed against the final locked build (`tectonic --print --keep-logs --keep-intermediates main.tex`):

| Gate | Criterion | Result | Verified Measurement |
|---|---|---|---|
| **G1** | Build & TeX log cleanliness | **PASS** | Exit `0`; stdout `warning:`/`error:` = `0`; `main.log`: `^!` = `0`, `Warning` = `0`, `Overfull \[hv\]box` = `0`, `Underfull \[hv\]box` = `0`, `Missing character` = `0`; `main.blg` warnings/errors = `0`; `main.bbl` preserved (`31,145 B`). |
| **G2** | Figure geometry, DPI, fonts | **PASS** | All 5 figure PDFs exact `6.50 in` wide (`6.50×3.25`, `6.50×3.45`, `6.50×2.85`, `6.50×5.15`, `6.50×3.30 in`), `Creator = tk_plot_style 1.0`, `600 dpi` PNGs inspected and confirmed clean in `figures/figure_manifest.json`; Fig. 5 compiled natively in inline TikZ on the `6.50 in` wide tier. |
| **G3** | Path & username hygiene | **PASS** | `0` matches for rubric G3 regex across `main.tex`, `sections/*.tex`, `figures/*.py`, `figures/figure_manifest.json`, `sections/manifest.json`, `main.pdf` text, and PDF metadata. |
| **G4** | Banned lexicon & leakage | **PASS** | `0` hits across all `.tex` files, `figures/*.pdf`, and `main.pdf` body for every §10 banned word and leakage term (`Lane A`/`Lane B` replaced everywhere with **Verification Lane** $\mathcal{L}_V$ and **Reasoning Lane** $\mathcal{L}_R$; `seamlessly` removed). |
| **G5** | House palette & typography macros | **PASS** | `0` banned hexes (`6366F1`, `8B5CF6`, `FBF9F5`); `0` `\scriptsize`, `\tiny`, `\resizebox`, `\textbf`, or `\tkplaceholder`. |
| **G6** | Hardware honesty | **PASS** | `\begin{tkhonesty}\tkhardwarestatement[monograph]\end{tkhonesty}` intact verbatim in `main.tex:44–46` before §1; zero fabricated hardware claims; redundant prose restatements pruned (`M10`). |
| **G7** | Cross-references & placeholders | **PASS** | `40/40` non-section + appendix labels (5 figures, 17 tables, 8 equations, 1 proposition, 4 invariants, 5 appendices) cited (`0` uncited); `0` `\tkplaceholder`. |
| **G8** | Style audit (`tk_plot_style.py --audit`) | **PASS** | Exit `0` (`73 checks, 0 failed`). |
| **G9** | Bibliography (`validate_bib.py`) | **PASS** | Exit `0` (`255` entries, `STATUS: PASS`); `67/67` cited keys resolve in `_design_system/master_references.bib` (`Citation-F1 = 1.000`, `0` missing keys, `0` `main.blg` warnings). |
| **G10** | OpenType font verification | **PASS** | `0` `tk_series Info: ... not found` lines in `main.log`; Table 17 (`\tkfontreport`, p. 49) renders all 5 OpenType faces (`Libertinus Serif`, `Libertinus Serif Display`, `Inter`, `Inconsolata (zi4)`, `Libertinus Math`); `0` faux-italic `Inconsolatazi4` glyphs in `main.pdf`. |
| **Parity** | `p03_common.verify_against_manuscript()` | **PASS** | `67` table rows and `87` manuscript values verified against `sections/*.tex` and primary evidence JSON. |

---

## 2. Opus R1 Defect Closure Ledger

### 2.1 Critical Defects (`C01–C18` / `D001–D018`)

| ID | D-ID | Defect Summary | Resolution & Location |
|---|---|---|---|
| **C01** | `D001` | Table 1 `tab:host_asymmetry` clipped (`+216.0 pt`) | Rebuilt on `4.6 in` `\linewidth` at `\small` using `tabularx` with raggedright `L`/`P` columns and concise prose (`sections/03_two_lane_capacity_model.tex`, p. 9). `0 pt` overfull. |
| **C02** | `D002` | Table 2 `tab:rpm_batching_grid` past tier (`+83.5 pt`) | Rebuilt on `\linewidth` at `\small` with `siunitx` `S` columns and stacked Panel A / Panel B (`sections/03_two_lane_capacity_model.tex`, p. 13). `0 pt` overfull. |
| **C03** | `D003` | Inline Objective-C call overflows (`+78.0 pt`) | Set Objective-C `objc_msgSend(...)` call as a dedicated 2-line `verbatim` display block and added clean hyphenation on `NSApplication\-ActivationPolicy\-Prohibited` (`sections/04_workstation_invariants.tex:52–56`, p. 16). |
| **C04** | `D004` | Table 3 `tab:invariants_adoption` clipped (`+216.9 pt`) | Rebuilt on `\linewidth` at `\small` with `tabularx`, `threeparttable` note, and raggedright `L`/`P` columns (`sections/04_workstation_invariants.tex`, p. 18). |
| **C05** | `D005` | Table 4 `tab:provider_reliability` past tier (`+113.5 pt`) | Rebuilt on `\linewidth` at `\small` with `S` columns and `threeparttable` notes (`sections/04_workstation_invariants.tex`, p. 19). |
| **C06** | `D006` | Table 5 `tab:host_sweep_and_snapshots` clipped (`+319.0 pt`, columns lost) | Split into **Table 5** (`tab:host_sweep`, five-point sweep with dedicated `Free (%)` column showing `---, 41, 39, 34, 33`) and **Table 6** (`tab:host_snapshots`, afternoon snapshots $S_1, S_2$), both on `\linewidth` at `\small` with `S` alignment and `threeparttable` notes (`sections/05_empirical_scaling_evaluation.tex`, p. 21). |
| **C07** | `D007` | Old Table 6 (now **Table 7**) `tab:slice_latency_profile` clipped (`+184.9 pt`) | Rebuilt on `\linewidth` at `\small` with italic workload-group subheaders (`CAD and geometry`, `Firmware and embedded`, `Simulation and iOS`, `Planning and web`) and `S` numeric columns (`sections/05_empirical_scaling_evaluation.tex`, p. 23). |
| **C08** | `D008` | Old Table 7 (now **Table 8**) `tab:four_phase_natural_experiment` clipped (`+204.7 pt`) | Rebuilt on `\linewidth` at `\small` with compact headers, `S` columns, and `threeparttable` notes preserving `Max (min)` and `>= 2.0 h Tails` (`1/0/0/6`) fully on-page (`sections/05_empirical_scaling_evaluation.tex`, p. 24). |
| **C09** | `D009` | Old Table 8 (now **Table 9**) `tab:seat_straggler_barrier` past tier (`+107.5 pt`) | Rebuilt on `\linewidth` at `\small` with `S` columns and `threeparttable` notes (`sections/05_empirical_scaling_evaluation.tex`, p. 27). |
| **C10** | `D010` | Old Table 9 (now **Table 10**) `tab:paperorchestra_roles` clipped (`+544.6 pt`) | Rebuilt on `\linewidth` at `\small` as a 3-column raggedright `tabularx` (`Role and family`, `Owned artifacts`, `Failure modes prevented`) with zero truncation (`sections/06_multi_family_paperorchestra.tex`, p. 29). |
| **C11** | `D011` | Old Table 10 (now **Table 11**) `tab:series_portfolio_mapping` clipped (`+257.4 pt`) | Rebuilt on `\linewidth` at `\small` using `tabularx` with `S` column for `xfail` counts (`sections/06_multi_family_paperorchestra.tex`, p. 31). |
| **C12** | `D012` | Playbook item 2 overflows twice (`+145.4 pt`, `+75.9 pt`) | Replaced unbreakable concatenated env-var token with separate `tkpath`/hyphenated tokens and explicit `\allowbreak` (`sections/07_limitations_and_conclusion.tex`, p. 34). `0 pt` overfull. |
| **C13** | `D013` | Old Table 11 (now **Table 12**) `tab:notation_provenance` clipped (`+153.2 pt`) | Rebuilt on `\linewidth` at `\small` (`tabularx`), expanded to include all Carbon `m4` missing symbols, fits cleanly on one balanced page (`sections/08_appendices.tex`, p. 44). |
| **C14** | `D014` | Old Table 12 (now **Table 13**) `tab:unit_reconciliation` past tier (`+118.3 pt`) | Dropped redundant/draft columns (`m16`, `M24`), rebuilt on `\linewidth` at `\small` with `S` columns and `threeparttable` footnote for $P_1$ (`sections/08_appendices.tex`, p. 45). |
| **C15** | `D015` | Old Table 13 (now **Table 14**) `tab:32h_timeline` past tier even in `\scriptsize` (`+106.6 pt`) | Removed `\scriptsize`, rebuilt at `\small` in `longtable` with `S` numeric columns, `\addlinespace[4pt]` phase breaks, and single-letter event keys `a..v` defined cleanly below; all 32 hours fit cleanly on one page (`sections/08_appendices.tex`, p. 46). |
| **C16** | `D016` | Old Table 14 (now **Table 15**) `tab:tail_outliers` past tier (`+101.8 pt`) | Dropped redundant `Hours` column, moved report byte sizes to `threeparttable` note, rebuilt on `\linewidth` at `\small` with `S` duration column (`sections/08_appendices.tex`, p. 47). |
| **C17** | `D017` | Old Table 15 (now **Table 16**) `tab:xfail_inventory` past tier & stranded on last page (`+87.1 pt`) | Rebuilt on `\linewidth` at `\small` with stacked full-width description sub-rows, `S` columns, `Dec.` decorator footnote, `\mbox{RealSense}`, followed by Appendix E (`sections/08_appendices.tex`, p. 48). |
| **C18** | `D018` | G4 lexicon failure on `"Lane A"` / `"Lane B"` | 100% replaced across `main.tex`, all 9 `sections/*.tex`, all 5 figure scripts (`figures/*.py`), all 5 regenerated `figures/*.pdf`, and `main.pdf` with **Verification Lane ($\mathcal{L}_V$)** and **Reasoning Lane ($\mathcal{L}_R$)** (and subscripts $f_V, f_R, m_V, m_R, m_R^{\mathrm{plan}}$; labels `eq:verif_cap`, `eq:reason_cap`). G4 hits = `0`. |

### 2.2 Major Defects (`M01–M28` / `D019–D035`)

| ID | D-ID | Defect Summary | Resolution & Location |
|---|---|---|---|
| **M01** | `D019` | Eq. (4) `eq:resident_mem` overfull (`+23.6 pt`) | Split across two aligned lines inside `equation` + `split` (`sections/03_two_lane_capacity_model.tex`). |
| **M02** | `D020` | Eq. (8) `eq:hill_climb_gate` overfull (`+30.0 pt`) | Split across two clean lines inside `equation` + `split` (`sections/06_multi_family_paperorchestra.tex`). |
| **M03** | `D021` | Post-snapshot bullet overfull (`+29.0 pt`) + underfull lines | Rewrote `po-wave1c-carbon-audit` paragraph with `\tkpath` punctuation breaks (`sections/05_empirical_scaling_evaluation.tex`). |
| **M04** | `D024–D031` | 94 `Underfull \hbox` lines across 8 sections | Eliminated all 94 underfull lines through raggedright table columns, `\UrlBreaks`/`\UrlBigBreaks` (removing `xurl` mid-word breaks), and targeted micro-rewording across `sections/00–08` without altering `\hfuzz` or `\hbadness`. Final `Underfull \hbox` count = **`0`**. |
| **M05** | `D032` | `\usepackage{../../_design_system/tk_series}` relative-path warning | Added relative symlink `tk_series.sty -> ../../_design_system/tk_series.sty` inside Paper 03 and switched `main.tex:8` to `\usepackage{tk_series}`. `0` warnings with bare `tectonic`. |
| **M06** | `D033` | Math in §4.5 heading broke PDF bookmark | Changed heading to plain prose `Provider transport reliability over 1,453 runs` (`sections/04_workstation_invariants.tex`). `0` `hyperref` warnings. |
| **M07** | `D034` | Mono/math in §5.5 heading broke PDF bookmark | Changed heading to plain prose `Post-snapshot stability from 18:58 to 19:36 EST` (`sections/05_empirical_scaling_evaluation.tex`). `0` `hyperref` warnings. |
| **M08** | `D035` | `unicode-math` warnings on `mathtools` commands | Added `\PassOptionsToPackage{warnings-off={mathtools-colon,mathtools-overbracket}}{unicode-math}` in `main.tex:7` before `\usepackage{tk_series}` (without editing shared `tk_series.sty`). `0` warnings. |
| **M09** | — | Abstract ~490 words, no limitation, spilled onto p. 2 | Tightened to ~247 words with an explicit final-sentence methodological limitation; abstract + keywords fit cleanly on **Page 1** (`sections/00_meta_and_abstract.tex`, p. 1). |
| **M10** | — | Hardware-honesty statement repeated 6× outside box | Pruned redundant prose restatements while keeping `\begin{tkhonesty}\tkhardwarestatement[monograph]\end{tkhonesty}` intact before §1 plus concise scoped references in §7.1 and Appendix D. |
| **M11** | — | 15 `\paragraph{...}` heads printed doubled full stops (`..`) | Stripped trailing `.` inside all 15 `\paragraph{...}` headings across `sections/01, 03, 04, 05, 07` so `tk_series.sty`'s automatic `[.]` renders a single period. |
| **M12** | — | Title Case in 33 headings & Proposition 1 title | Converted all 33 section/subsection/paragraph headings and Proposition 1 (`[Queue-depth dominance]`) to strict sentence case (`sections/01–08`). |
| **M13** | — | 46 mono provenance badges & mono timestamps | Replaced all `[MEASURED]`/`[ANALYTICAL_MODEL]`/`[RECOMPUTED_FROM_LOGS]`/`[PUBLIC_DOCS]`/`[UNOBSERVABLE]` mono badges and mono timestamps with natural prose evidence classes and roman dates/times; retained evidence-class definitions in Table 12. |
| **M14** | — | Literal Markdown `**50x**` in text | Replaced with `$50\times$` (`sections/03_two_lane_capacity_model.tex`). |
| **M15** | — | Literal `??` printed on purpose | Replaced with explicit prose (`sections/03_two_lane_capacity_model.tex`). |
| **M16** | — | `\clearpage` before References left p. 39 3/4 empty | Replaced `\clearpage` with `\FloatBarrier` (`main.tex:56`). |
| **M17** | — | `\clearpage` before Appendices stranded one reference | Replaced `\clearpage` with `\FloatBarrier` (`main.tex:60`); Appendix A begins smoothly below Reference `[67]` on p. 43. |
| **M18** | — | 3.4 in hole on p. 50 + float-only last page | Added Appendix E (`Typography, build provenance, and figure regeneration`, Table 17 `\tkfontreport` + regeneration commands) and `\FloatBarrier` guards between Appendices A–E (`sections/08_appendices.tex`, pp. 43–49). |
| **M19** | — | Figures printed 2–3 pages after first citation | Changed float specifiers from `[t]` to `[tbp]` (`m18`), removed `figure*` remap (`m19`), and placed figures near first citations (Fig. 1 p. 4, Fig. 2 p. 14, Fig. 3 p. 20, Fig. 4 p. 25, Fig. 5 p. 30 — every figure within 0–1 pages of first mention). |
| **M20** | — | Stacked heads & throat-clearing opener in §7 | Added crisp lead-in paragraph under §7 before §7.1 and removed stacked run-in head under §7.3 (`m20`) (`sections/07_limitations_and_conclusion.tex`). |
| **M21** | — | Old Table 13 (now Table 14) set in `\scriptsize` | Upgraded to `\small` `longtable` with single-letter event keys (`sections/08_appendices.tex`, p. 46). `0` `\scriptsize` calls anywhere in the paper. |
| **M22** | — | Figure captions did not lead with takeaway / used bold run-ins | Rewrote all 5 figure captions (and all 17 table captions) to lead with a direct declarative takeaway sentence, removed bold run-ins, and folded all 6 Carbon `m6` / Wave-3A disclosures. |
| **M23** | — | Fig. 5 was a Matplotlib diagram, not TikZ | Rebuilt Figure 5 (`fig:paperorchestra_pipeline`) natively in inline TikZ on the `6.50 in` `\tkwide` tier (`sections/06_multi_family_paperorchestra.tex:51–140`, p. 30) with equal-width Wave 1/2/3/4 cards, equal-width $\mathcal{L}_R$/$\mathcal{L}_V$ bands, external `Publication lock` node, vector markers, and zero text overlaps; updated `figures/fig5_pipeline.py` as a G4-clean standalone mirror. |
| **M24** | — | Drafting errata printed as findings in App. B | Removed draft-comparison columns and errata prose from Appendix B / Table 13 (`sections/08_appendices.tex`, p. 45). |
| **M25** | — | Two appendix tables printed above their own section heads | Added `\suppressfloats[t]` after Appendix A heading and `\FloatBarrier` before Appendices B, C, D, and E (`sections/08_appendices.tex`). Every appendix table (Tables 12–17) now appears strictly inside its own appendix in monotonic order (pp. 44–49). |
| **M26** | — | 93 `\textbf` calls for labels, run-ins, and cells | Replaced all 93 `\textbf` calls in prose and tables with `\emph{...}` or plain roman type (`0` `\textbf` left in `main.tex` and `sections/*.tex`). |
| **M27** | — | Conclusion restated the abstract | Rewrote §7.4 (`sections/07_limitations_and_conclusion.tex`) to synthesize transferable architectural principles, cross-series implications, and open research boundaries rather than repeating abstract statistics. |
| **M28** | — | 64 running-text sentences >45 words | Split long compound sentences across `sections/01–07` (mean length now `23.4` words across `314` prose sentences; >45-word sentences cut from `64` to `12`, primarily itemized metric summaries). |

### 2.3 Minor Defects (`m01–m24` / `D022–D023`)

| ID | Defect Summary | Resolution |
|---|---|---|
| **m01** | `0.11 pt` overfull at `HTTP~429` (`D022`) | Reworded line in `sections/03_two_lane_capacity_model.tex`; `0` overfull. |
| **m02** | `5 pt` overfull from badge + mono dates (`D023`) | Resolved by removing mono badges/dates (`M13`) in `sections/04_workstation_invariants.tex`; `0` overfull. |
| **m03** | Three short pages + callout density | Wrapped all 4 §4 invariants in numbered `tkinvariant` boxes (`inv:blas`, `inv:isolation`, `inv:tk`, `inv:shedding`) landing strictly one per page on **pp. 15, 16, 17, 18**, and eliminated forced `\clearpage` gaps. |
| **m04** | Unary `$<0.1$` / `$>28.7\times$` relation spacing | Replaced unary operators with `${<}` / `${>}` / `${\ge}` / `${\le}` / `${\sim}` throughout prose and tables. |
| **m05** | Missing `siunitx` `S` alignment | Converted numeric columns across Tables 2, 4–9, 11, 13–16 to `siunitx` `S` columns with proper `table-space-text-post` for footnotes. |
| **m06** | Table notes hung with `\vspace{2pt}` + `minipage` | Standardized all table footnotes on `threeparttable` + `tablenotes` (`\footnotesize`). |
| **m07** | `\tkqty` unused; empty `\SIrange` unit | Adopted `\tkqty` and `\tkunit` across sections and tables; fixed empty `\SIrange` units. |
| **m08** | Math/units dropped weight inside bold | Resolved automatically by eliminating `\textbf` (`M26`) and bold caption run-ins (`M22`). |
| **m09** | Widow single-word headings / hyphenated head | Refined headings across `sections/01–08` to eliminate single-word wraps and hyphenated heading breaks. |
| **m10** | Keywords outside abstract at body size with bold label | Placed italicized *Keywords:* inside the abstract block at `\small` on Page 1 (`sections/00_meta_and_abstract.tex`). |
| **m11** | Hyphenation in narrow justified table cells | Defined raggedright `L` and `P` column types (`main.tex:15–16`) for all text columns in `tabularx` tables. |
| **m12** | Uneven row heights in Table 14 (`tab:32h_timeline`) | Replaced inline multiline notes with single-letter event keys `a..v` + uniform rows and `\addlinespace[4pt]` phase separators (`sections/08_appendices.tex`, p. 46). |
| **m13** | Tall inline tuple / inline math break | Replaced tall inline expressions with clean notation and non-breaking phrasing (`sections/06_multi_family_paperorchestra.tex`). |
| **m14** | Bibliography style (`unsrtnat`, base level) | Documented as shared base-level series convention (`_design_system/tk_series.sty` / `master_references.bib` untouched per scope rules). |
| **m15** | Shorthand & mixed number formats in appendix tables | Standardized units, decimals, and `---` em-dash placeholders across Tables 12–16 (`sections/08_appendices.tex`). |
| **m16** | Redundant/misaligned columns in Tables 13 & 15 | Removed redundant draft columns from Table 13 and redundant `Hours` column from Table 15 (`sections/08_appendices.tex`). |
| **m17** | Fig. 2 had legend + direct labels | Removed standalone legend boxes in both panels of `figures/fig2_rpm.py` and replaced them with direct hairline annotations; confirmed clean at `600 dpi`. |
| **m18** | Every float forced `[t]` only | Updated floats to `[tbp]` (and `[htbp]` on Table 13) across all sections. |
| **m19** | `figure*`/`table*` remap + `"seamlessly"` comment | Deleted the `figure*`/`table*` remap and its `"seamlessly"` comment from `main.tex`. |
| **m20** | Run-in head stacked under ethics head | Removed stacked run-in head under §7.3 (`sections/07_limitations_and_conclusion.tex`). |
| **m21** | §6 claimed build hygiene R1 did not meet | Build now satisfies Eq. (8) identically: `|D_log| = 0` (`0` errors, `0` warnings, `0` overfull/underfull boxes, `0` missing chars). |
| **m22** | Raw BibTeX keys in prose & signed percentages | Removed raw BibTeX key strings from prose and formatted percentages consistently with `\,\%`. |
| **m23** | `VECLIB_MAXIMUM_THREADS` spelling inconsistency | Standardized on exact macOS Accelerate variable `VECLIB_MAXIMUM_THREADS` across `sections/04`, `sections/07`, `sections/08`, and figure scripts. |
| **m24** | Faux-italic mono in run-in head & `\emph` spans | Moved all `\texttt{...}` tokens outside `\emph{...}` across `sections/01–08`; verified `0` italic/oblique `Inconsolatazi4` fonts embedded in `main.pdf`. |

---

## 3. Carbon R1 Defect Closure Ledger (`M1`, `m1–m6`)

| ID | Severity | Finding | Resolution & Location |
|---|---|---|---|
| **M1** | Major | Right-edge clipping across 8 tables, 2 equations, inline code, `5` `hyperref` warnings, `15` `..` heads | Fully closed together with Opus `C01–C17`, `M01–M02`, `M06–M07`, `M11`: every table rebuilt on `4.6 in` `\linewidth` at `\small`, Eqs. (4) & (8) split, Objective-C & playbook env vars wrapped cleanly, `0` Overfull/Underfull `\hbox`, `0` `hyperref` warnings, `0` doubled periods. |
| **m1** | Minor | `P3` (`39%`) and `P5` (`33%`) free-RAM % plotted in Fig. 3c omitted from Table 5 | Added dedicated `Free (%)` column to Table 5 (`tab:host_sweep`, `sections/05_empirical_scaling_evaluation.tex`, p. 21) reporting `---`, `41`, `39`, `34`, `33` for `P1–P5`, plus `P1` `N/R` note in Fig. 3 caption. |
| **m2** | Minor | Post-snapshot `643+` cutoff (`19:35:51.85 EST`) `52 s` past `19:35 EST` | Widened §5.5 heading and prose window to `18:58--19:36 EST` (`sections/05_empirical_scaling_evaluation.tex`). |
| **m3** | Minor | 1,000-agent convoy math (`15–20 min` vs `L* = 60–90` / `11x–16x` truncation) & Prop. 1 fluid assumption | Reconciled §3 prose (`sections/03_two_lane_capacity_model.tex`), `figures/p03_common.py`, and `figures/fig2_rpm.py` (Panel b) to exact $W_{\mathrm{turn}} \in [45, 60]\,\mathrm{s} \Rightarrow L^{\star} \in [75, 100]$, `600 s` cycle, `540–555 s` per-turn wait, and exact `10.0x–13.3x` convoy factor; stated *"under deterministic fluid pacing"* explicitly in the proof of Proposition 1 (`prop:queue_dominance`). |
| **m4** | Minor | Missing symbols in Appendix Table 12 & multiset/lexicographic wording in Eq. (8) | Added $M_{\mathrm{resident}}, M_{\mathrm{OS+cache}}, \tau_{\mathrm{TTL}}, \Delta^{(k)}, K_{\max}, v_1\text{--}v_5$ to Table 12 (`tab:notation_provenance`, `sections/08_appendices.tex`, p. 44); defined $D_{\mathrm{log}}^{(k)}$ explicitly as the finite multiset of parsed TeX-log/font diagnostics and tightened §6.3 prose to non-increasing aggregate counts (`sections/06_multi_family_paperorchestra.tex`). |
| **m5** | Minor | `main.bbl` missing on disk, ASan/UBSan citation scope, `sheng2024fairness` scope, P04/P08 title drift | Updated build command in `main.tex:3` and Appendix E to `tectonic --print --keep-logs --keep-intermediates main.tex` (`main.bbl` preserved on disk, `31,145 B`); cited `\citep{serebryany2012asan}` for ASan and `\citep{dietz2015integer}` for UBSan (`67/67` verified keys in `master_references.bib`); narrowed `\citep{sheng2024fairness}` to static per-client RPM/TPM limits while attributing cross-family shared-bucket throttling to Paper 03's workstation telemetry (`sections/01_introduction.tex`); aligned P08 description in Table 7 (`Swift strict-concurrency`) and Table 11 (`Swift concurrency`) while leaving shared `_design_system/master_references.bib` untouched per scope rules. |
| **m6** | Minor | UTF-8 em-dash in `main.tex:2` & 6 Wave-3A caption-disclosure notes | Replaced UTF-8 em-dash in `main.tex:2` with `--` (`0` non-ASCII bytes across all `.tex` files). Folded all 6 Wave-3A disclosures into takeaway-first captions: Fig. 1 (operational admission rule vs. measured occupancy + `publication lock`), Fig. 2 (discrete hollow circles at $\lfloor 0.80 L^{\star}\rfloor$, shaded $f_L \in [0.65, 0.85]$ wedge at 100 RPM, symbolic $\overline{W}_{\mathrm{wait}} > \tau_{\mathrm{TTL}}$ condition, empirical `P1–P5` RSS squares including `2.02 GiB` harmonized at `P1`), Fig. 3 (5 single $\mathcal{L}_V$ workers vs. 7 per-snapshot $\mathcal{L}_R$ means with jittered `P3`/`S2` and vermilion `S1`/`S2`, `1m -> 15m` load whiskers on `S1`/`S2`, `P1` `N/R` free RAM and sweep time order), Fig. 4 (`min, p10, p25, p75` from `scaling_telemetry.json`, launch-hour cohorting with `n = 5/9` at `18:00`, `S2` at `18:44:10 EST` two minutes post-window), and Fig. 5 (schematic geometry + `publication lock` outside both active lanes as zero-compute, zero-LLM terminal state). |

---

## 4. Visual Inspection & Files Modified

- **Visual inspection:** Inspected all 5 regenerated `600 dpi` figure PNGs (confirmed clean in `figures/figure_manifest.json`) and **20+ rendered `150 dpi` page rasters** (`page_01, 02, 04, 09, 14, 15, 16, 17, 18, 20, 21, 23, 24, 25, 29, 30, 31, 42, 43, 44, 45, 46, 47, 48, 49`), verifying zero text overlaps, zero clipping, 1-per-page `tkinvariant` boxes (`pp. 15–18`), crisp inline TikZ Figure 5 (`p. 30`), strict monotonic Figure 1–5 and Table 1–17 ordering, and complete Appendix E `\tkfontreport` (`p. 49`).
- **Scope verification:** Edits were confined strictly to `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/` (`main.tex`, relative symlink `tk_series.sty`, `sections/00–08*.tex`, `sections/manifest.json`, `figures/p03_common.py`, `figures/fig1_hero.py`..`fig5_pipeline.py`, regenerated `figures/*.{pdf,png}`, `figures/figure_manifest.json`, compiled `main.{pdf,bbl,blg,log}`, re-rasterized `pages/page_01.png`..`pages/page_49.png`, and `reviews/revision_r1_response.md`). Zero modifications were made to `_design_system/tk_series.sty`, `_design_system/master_references.bib`, or any sibling paper directory.
