# Wave 3B Revision Round 6 Response — Paper 03 (`tk2026p03`)

- **Monograph:** *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra: Queueing-Theoretic Capacity Bounds, macOS Compute Isolation, and Role-Specialized Automated Monograph Synthesis* (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`)
- **Revision Seat:** Gemini 4 Neon (`xhigh`) — Wave 3B Revision Round 6
- **Target Reviews Addressed:**
  - Blind Round 6 Carbon (`reviews/hillclimb_r6_carbon.md`: `G1–G10 = 10/10 PASS`, `A6 = 8.5` [`9.5` once `D001` fixed], `A7 = 10.0`, `A8 = 9.0`; `1` paper-local blocker `D001` + Reviewer-2 Rank 1, `3` minor notes `MIN-C1`–`MIN-C3`; `SYS-C1`–`SYS-C2` isolated in §5)
  - Blind Round 6 Opus (`reviews/hillclimb_r6_opus.md`: `G1–G10 = 10/10 PASS`, `A1 = 8.9`, `A2 = 9.0`, `A3 = 8.9`; `1` paper-local blocker `D001`, `1` major `M001`, `11` minors `m001`–`m011`, nits `N1`–`N6`, A5 `"P1"` note; `S1`–`S8` isolated in §5)
- **Final Compiled Output (`main.pdf`):**
  - **Pages:** `47` pages (`150 dpi` RGB rasters regenerated in `pages/page_01.png`..`pages/page_47.png`, `1275×1650 px`, zero stale extra PNGs)
  - **Size:** `408,547` bytes (`398.97 KiB`)
  - **SHA-256:** `f2c92739bc9b3b4ae91f05232bec09ac810595cc2a94cdb327b6d6800b66adf5`
- **Build & Audit Summary:**
  - **Pre-Gates `G1`–`G10`:** **`10/10 PASS`**
  - **Clean-Checkout Isolated Builds:** Literal `tectonic --keep-logs main.tex` (cold + warm) and `tectonic --print --keep-logs --keep-intermediates main.tex` (cold + warm) all exit `0` with **`0` stdout `warning:`/`error:` lines**, **`0` G1 log pattern hits**, byte-identical cold vs. warm logs, and **`0` pixel diffs across all 47 pages** (cold vs. warm and canonical vs. cold at `150 dpi` RGB)
  - **Mechanical Typography, Layout & Figure Targets:** **`0 / 724` loose lines `>= 5.0 pt`** (median `3.16 pt`, p95 `4.41 pt`), **`0` runts**, **`22/22` floats at `Δ ∈ {0, +1}`** (`9` at `Δ = 0`, `13` at `Δ = +1`), **`0` lines starting with `=`**, **`0` broken identifiers**, **`0` figure glyphs `< 6.95 pt`** across Figs 1–5, **`0` data paths at `0.8 pt`**, **`0` Fig 5 heading box overlaps**, **`0` Type 3 / DejaVu / `/SMask`**
  - **Carbon Preservation Check:** **`182/182` citations (`67` unique keys, `48/48` must-cite recall)**, `67/67` verified table rows, `87/87` prose locks, `dossier_cross_check: passed`, `validate_bib.py: STATUS PASS` (`255` entries), `tk_plot_style.py --audit: 73/73 PASS`
  - **Shared Design System Hygiene:** `git diff --stat _design_system` is empty; `0` `__pycache__` or `.pyc` files; `0` local path or username leaks; no `git commit` run

---

## 1. Blocking Defects Closed (`Carbon D001` & `Opus D001`)

| ID | Seat / Axis | Root Defect | Exact Paper-Local Fix | Verification |
|---|---|---|---|---|
| **Carbon `D001`** *(also Reviewer-2 Rank 1)* | Carbon / A6, A8 (`sections/04_workstation_invariants.tex:155`, p. 17/19) | Prose attributed the `95`-run legacy local translation proxy cohort (`44.2%` acceptance, `42/95`, `30` discarded, `11` escalated) solely to `"routing Gemini models"`, whereas primary ledger `model-ledger.tsv` contains `52` Anthropic `claude-opus-5-5` runs and `43` Google Gemini runs. | Replaced `"routing Gemini models"` with `"routing Claude and Gemini models"` and added the exact primary-ledger cohort disaggregation: `52` Anthropic `claude-opus-5-5` runs (`18/52 = 34.6%` accepted, `14` discarded, `11/11` escalations, `23/25` malformed XML/text tool-call stops) and `43` Google Gemini runs (`24/43 = 55.8%` accepted, `16` discarded, `0/11` escalations, `2/25` malformed tool-call stops). Preserved Table 4 verbatim (`95 | 42 | 44.2 | 5 | 11 | 30 | 7`). | Re-verified every count directly against `model-ledger.tsv` (`1,453` rows); visually checked on `pages/page_17.png`, `pages/page_18.png`, and `pages/page_19.png`; `p03_common.verify_against_manuscript()` PASS. |
| **Opus `D001` & `N2`** | Opus / D-FACT (`sections/08_appendices.tex:240`, `figures/figure_manifest.json`, `figures/gen_figures.py`, p. 46) | Appendix E claimed Figures 1 and 5 compile from inline TikZ `"with synchronized standalone vector mirrors"` (repeated in `figures/figure_manifest.json`), while the orphan Figure 5 mirror differed in height (`3.30 in` vs. `3.20 in`) and wording and both mirrors drew italic *L* instead of script $\mathcal{L}$. | Applied Opus's recommended **Fix (b)**: removed `"with synchronized standalone vector mirrors"` in `sections/08_appendices.tex`, stating explicitly that Figures 1 and 5 compile natively from inline TikZ in `sections/01_introduction.tex` and `sections/06_multi_family_paperorchestra.tex` while Figures 2–4 regenerate deterministically via `MPLBACKEND=Agg python3 -B figures/gen_figures.py` (`--only` stems `fig2_rpm`, `fig3_host`, `fig4_campaign`). Deleted all 6 orphan mirror files (`figures/fig1_hero.py`, `figures/fig5_pipeline.py`, `figures/fig_two_lane_paperorchestra_hero.{pdf,png}`, `figures/fig_paperorchestra_pipeline.{pdf,png}`), restricted `figures/gen_figures.py` `MODULES` to `("fig2_rpm", "fig3_host", "fig4_campaign")`, and updated `figures/figure_manifest.json` (`inline_tikz_figures` accurately describes Figs 1 & 5 as native inline TikZ with no standalone mirror; `figures` records exact SHA-256s and confirmed visual inspections for Figs 2–4). | Double regeneration of `figures/gen_figures.py` produced 100% byte-identical PDFs, 600-dpi PNGs, and `figure_manifest.json`; `0` orphan mirror files remain; visually verified Appendix E on `pages/page_46.png`. |

---

## 2. Carbon R6 Minor Notes (`MIN-C1`–`MIN-C3`) & Preservation Audit

| ID | Axis | Status | Exact Action & Verification |
|---|---|---|---|
| **`MIN-C1`** | A6 (`sections/04_workstation_invariants.tex`, Table 3 note `a`, p. 18) | **Closed** | Clarified *"at the 18:58:26 EST lock"* for the `606` `council-*.md` file-scan counts (`372/606` bytecode suppression, `336/606` ephemeral clones, `165/606` clean-tree checks), distinguishing pre-flush locked scans from post-campaign disk state (`pages/page_18.png`). |
| **`MIN-C2`** | A6, A8 (`sections/05_empirical_scaling_evaluation.tex`, pp. 25–26) | **Closed** | Clarified *"shared seed stream `20261208`"* for the full pre-18:00 bootstrap 95% CI (`4.78–14.77 min`) and *"from the next 10,000 draws on stream `20261208`"* for the matched-slice bootstrap 95% CI (`4.82–15.41 min`), removing any sequential-vs-reseeded replication ambiguity (`pages/page_25.png`, `pages/page_26.png`). |
| **`MIN-C3`** | G7 (`sections/02`, `04`, `05`, `06`, `07`, `sections/manifest.json`) | **Closed** | Removed all `11` unreferenced section/subsection `\label`s (`sec:related`, `sec:blas_pinning`, `sec:ephemeral_clones`, `sec:headless_gui`, `sec:priority_shedding`, `sec:provider_reliability`, `sec:straggler_barrier`, `sec:po_roles`, `sec:po_waves`, `sec:playbook`, `sec:conclusion`) and synchronized `sections/manifest.json` `labels_defined`. Result: **`55/55` active labels referenced (`0` unused labels, including `\crefrange`)**. |

**Quantitative & Citation Preservation Audit (Carbon `A6`/`A7`/`A8`):**
- **`182/182` citations preserved across `67/67` unique keys** (`48/48` must-cite recall; `validate_bib.py`: `255` unique entries, `16/16` series self-citations, `STATUS: PASS`).
- **`67/67` table rows and `87/87` prose locks** verified against `sections/*.tex` via `p03_common.verify_against_manuscript()`, with `dossier_cross_check: passed` and all `32` hourly rows of Table 14 plus all `7` tail runs of Table 15 preserved verbatim.
- All `8` numbered equations, Proposition 1, Mann–Whitney / sign / bootstrap statistics, censoring bounds, and `29` strict-`xfail` inventory rows remain unchanged and verified.

---

## 3. Opus R6 Major (`M001`), Minors (`m001`–`m011`) & Nits (`N1`, `N4`, `N5`, `N6`, A5 `"P1"`)

### 3.1 Layout & Float Placement (`M001`, `m005`, `N5`) — Content Changes Only

| ID | Axis | Status | Exact Action & Verification |
|---|---|---|---|
| **`M001`** | A2 (`sections/08_appendices.tex`, Table 15 `tab:tail_outliers`, pp. 44–46) | **Closed** | Repositioned `\paragraph{Tail-outlier audit}` (which holds the reference to Table 15) naturally after Table 14 inside Appendix C using **content changes only** (zero `[h]`, zero `\clearpage`, zero float-parameter overrides), while preserving all 32 hourly rows of Table 14 verbatim and keeping the monograph at exact **47 pages**. Table 15 now lands at **`Δ = 0`** (reference on p. 46, float on p. 46). Verified from `main.aux` and PDF internal link annotations: **`22/22` floats across the entire monograph satisfy `Δ ∈ {0, +1}`** (`9` at `Δ = 0`, `13` at `Δ = +1`; Tables 12–17 are `Δ = 1, 1, 1, 0, 1, 1`). |
| **`m005`** | A2 (`sections/04_workstation_invariants.tex`, Tables 3–4, p. 18) | **Closed** | Tightened Table 3's (`tab:invariants_adoption`) long enforcement-column cells by keeping detail in the surrounding prose and shortened Table 3's caption (also removing the `"try."` runt), expanding vertical separation between Tables 3 and 4 on p. 18 from **`21.3 pt` to `36.0 pt`** while keeping both at `Δ = +1` (`pages/page_18.png`). |
| **`N5`** | A2 (`sections/01_introduction.tex`, p. 4) | **Closed** | Added two factual lines documenting the monograph's IEC binary-unit convention at the close of `Provenance scope`, advancing p. 4's last baseline from `641.9 pt` to `674.5 pt` (within `~1.6` lines of the `698.7 pt` bottom measure; `pages/page_04.png`). |

### 3.2 Typography & Typesetting (`m001`–`m004`, `N1`, `N4`, `N6`, A5 `"P1"`)

Applied in Opus's exact recommended pass order (`m004 -> m003 -> m001 -> m002`), re-running PyMuPDF loose-line, runt, and break probes after each pass:

| ID | Axis | Status | Exact Action & Verification |
|---|---|---|---|
| **`m004`** | A1 (`sections/03_two_lane_capacity_model.tex:21-22`, p. 8) | **Closed** | Wrapped the entire identity `\mbox{\tkqty{1}{GiB} $= 1024\,\tkunit{MiB} = 2^{30}$~bytes}` so TeX never splits before `"="`, restoring clean nominal `\medmuskip` around `×` in `N_procs × m_R/1024`. Verified **`0` lines starting with `"="`** across all 47 pages (`pages/page_08.png`). |
| **`m003`** | A1 (`main.tex:30`, `s04:13`, `s04:63`, `s08:241`) | **Closed** | Added `OpenCASCADE` to `\hyphenation{...}` in `main.tex`; wrapped `\mbox{\tkpath{tk.Tcl()}}` in `04_workstation_invariants.tex`; removed `\allowbreak` and wrapped `\mbox{\texttt{--keep-intermediates}}` in `08_appendices.tex`. Verified **`0` broken identifiers** across all 47 pages (`pages/page_13.png`, `pages/page_14.png`, `pages/page_16.png`, `pages/page_46.png`). |
| **`m001`** | A1 (`s00:31`, `s04:42`, `s04:63`, `s04:94`, `s08:156`, `s08:191`) | **Closed** | Reworded all 6 flagged paragraphs/captions (`"optima."`, `"reports."`, `"first."`, Table 3 `"try."`, Table 15 `"log."`, `"fault."`) plus transient reflow candidates (`"checks."` on p. 36, `"backs."` on p. 17). Verified **`0` runts** across all 47 pages under Opus §7.2's exact detector. |
| **`m002`** | A1 (`s03`, `s04`, `s05`, `s07`, `s08` — 15 flagged lines) | **Closed** | Moved `s03:90`'s unbreakable `\mbox` Verification Lane sensitivity chain to a crisp centered display equation (`pages/page_10.png`) and reworded every flagged full-measure line across Sections 3, 4, 5, 7, and 8 iteratively until zero loose lines remained (also keeping `\cref` away from mid-paragraph line breaks so cold Pass-1 `??` produces zero `Underfull \hbox` stdout warnings). Verified **`0 / 724` full-measure lines `>= 5.0 pt`** (median `3.16 pt`, p95 `4.41 pt`, max `< 5.0 pt`). |
| **`N1`** | A1 (`sections/08_appendices.tex`, Table 14, p. 45) | **Closed** | Placed `\arrayrulecolor{tkink}` immediately before `\toprule` in Table 14; verified every rule stroke in Table 14 renders in `tkink` (`#15171C`) or `tkhair` (`#E5E7EB`) with **`0` `#000000` rule strokes** (`pages/page_45.png`). |
| **`N4`** | A1 (`sections/03_two_lane_capacity_model.tex`, Table 1, p. 8) | **Closed** | Tightened Column 1 descriptions and column measure in Table 1 so every Column 1 entry wraps cleanly in `<= 3` lines instead of 4 (`pages/page_08.png`). |
| **`N6`** | A1 (`main.tex:21-26`) | **Closed** | Removed paper-local `\fontsize` inside `\tksub`/`\tksup` by switching to `\tkfigticks` (`7 pt` = `6.97 pt` PDF) and setting `\DeclareMathSizes{7}{7}{7}{7}` / `{8}{8}{7}{7}`, eliminating all `5.5 pt` scripts without custom font-sizing hacks (`S8` tracked in §5). |
| **A5 `"P1"`** | A5 (`sections/08_appendices.tex`, Table 14, p. 45) | **Closed** | Replaced all 5 Priority-1 `"P1"` tokens in Table 14 (and updated Table 14 note `a`) with `"Pri-1"`, ensuring `P_1` refers exclusively to host-sweep snapshot `P_1` across the entire monograph (`0` bare `"P1"` strings in Table 14; `pages/page_45.png`). |

### 3.3 Figures & Data Graphics (`m006`–`m011`)

| ID | Axis | Status | Exact Action & Verification |
|---|---|---|---|
| **`m006`** | A3 (`figures/p03_common.py`, `fig2_rpm.py`, `fig3_host.py`, `fig4_campaign.py`) | **Closed** | Upgraded all data series to house **`1.2 pt` (`LW_DATA`)** (`0` data paths drawn at `0.8 pt`): Fig 2c measured $m_R$ envelope (`fig2_rpm.py`), Fig 3a range bars, Fig 3b $S_1$/$S_2$ load whiskers/caps, and Fig 3c sweep trajectory (`fig3_host.py`), and Fig 4a dashed maximum series (`SLATEDEEP`, distinct dash pattern) plus Fig 4b whiskers, caps, and boxes (`fig4_campaign.py`). Visually verified at `250 dpi` zoom and full-page renders (`pages/page_14.png`, `pages/page_20.png`, `pages/page_24.png`). |
| **`m007`** | A3 (`figures/p03_common.py`, `figures/fig2_rpm.py`, p. 14) | **Closed** | Eliminated `U+2605` BLACK STAR (`STAR`) and implemented `p03_common.rich_text()` to draw the exact `LibertinusMath-Regular` `U+22C6` (`\star`) 5-pointed star vector outline across all 6 $L^\star$ labels in Fig 2. Visual zoom of `pages/page_14.png` confirms identical star geometry between Fig 2 and its caption/prose, with **`0` DejaVu fallback and `0` Type 3 fonts**. |
| **`m008`** | A3 (`figures/p03_common.py`, `fig2_rpm.py`, `main.tex`, `s01`, `s06`) | **Closed** | Removed `FS_SCRIPT_BASE = 7.9` (`5.5 pt` floor); converted all 12 script/star labels in Fig 2 to `rich_text()` using pure `Inter` `Text` artists at `>= 7.0 pt` (with crisp `0.55 pt` vector overbars for $\overline{W}_{\mathrm{wait}}$); raised TikZ script bases in Figs 1 & 5 to `\tkfigfont` (`8 pt`) with `\tksub`/`\tksup` at `\tkfigticks` (`7 pt`); updated `p03_common.audit()` and `check_outputs()` to enforce `min_span_pt >= 6.95 pt`. Verified **`0` figure glyphs `< 6.95 pt`** across all 5 figures (`min_span_pt = 7.00 pt` in Figs 2–4 PDFs; `6.97 pt` TeX `7 pt` in Figs 1 & 5). |
| **`m009`** | A3 (`figures/fig3_host.py`, Fig 3c, p. 20) | **Closed** | Added 4 crisp filled `COBALT` directional arrowheads along the `P1 -> P2 -> P3 -> P4 -> P5` trajectory segments in Fig 3c so the `P4 -> P5` reversal reads unmistakably at both page and zoom scale (`pages/page_20.png`). |
| **`m010`** | A3 (`sections/06_multi_family_paperorchestra.tex`, Fig 5, p. 30) | **Closed** | Replaced all four `\\[-1pt]` negative vertical skips after the Wave 1–4 headings with `\\[1pt]`, raising heading-to-subtitle baseline separation from `7.47 pt` to `9.46 pt` and eliminating bounding-box overlap (`box_overlap = -0.79 pt`, `0` overlaps; `pages/page_30.png`). |
| **`m011`** | A3 (`sections/01_introduction.tex`, `sections/06_multi_family_paperorchestra.tex`) | **Closed** | Replaced `\textless\,0.1 core` with `${<}\,0.1$~core` in Fig 1 to match prose, and set `.tex` in upright `Inter` figure face (removing `\ttfamily`) in Figs 1 and 5 so it never renders `". tex"` (`pages/page_03.png`, `pages/page_30.png`). |

---

## 4. Build, Clean-Checkout Reproducibility, Figure Regeneration & Visual Verification

### 4.1 Canonical Artifact Digests (100% Byte-Identical Across Double Regeneration)

| Artifact | Size / Geometry | Verified SHA-256 |
|---|---|---|
| `main.pdf` | `47` pages, `408,547` B (`398.97 KiB`) | `f2c92739bc9b3b4ae91f05232bec09ac810595cc2a94cdb327b6d6800b66adf5` |
| `figures/fig_rpm_littles_law_surface.pdf` | `6.50 × 3.45 in`, `56,755` B, `min_span 7.0 pt` | `15f71ebe0519cee912c6731f3ced7b5a18ed4bee2c64420e962ad30be824b437` |
| `figures/fig_rpm_littles_law_surface.png` | `3900 × 2070 px` (`600 dpi` RGB), `587,086` B | `ea4210d7fe4681b18f50301f91260d99a2fe244ed527ae42458a8b6431e2acef` |
| `figures/fig_host_sweep_envelope.pdf` | `6.50 × 2.85 in`, `39,306` B, `min_span 7.0 pt` | `8bd8def080fd23379aed866dcd59bc75bac4c0f27b7a73e726e45eceef028cc6` |
| `figures/fig_host_sweep_envelope.png` | `3900 × 1710 px` (`600 dpi` RGB), `453,102` B | `f867bce62dafd0eec0d6f349905fe1244c33527a23718efccf305773e26f7e6d` |
| `figures/fig_campaign_latency_regimes.pdf` | `6.50 × 5.15 in`, `43,008` B, `min_span 7.0 pt` | `8b5c072aa1ff196df0506719474b88e7e2368ce37703797ac769226a420d1b73` |
| `figures/fig_campaign_latency_regimes.png` | `3900 × 3090 px` (`600 dpi` RGB), `677,824` B | `3d7e6e825830b7584de802394945804c4b192b7363fc5d6630933ce574280428` |
| `figures/figure_manifest.json` | `3/3` figures `visual_inspection: confirmed`, `0` leaks | `0a672ec1a8e2cc2071515794721c6376e998b8a8379d79ffb27007933366c6c3` |

### 4.2 Pre-Gates `G1`–`G10` & Mechanical Verification Ledger

| Gate / Probe | Status | Verified Measurement |
|---|---|---|
| **G1 Build** | **PASS** | Isolated clean-checkout mirror (deleted on exit): literal `tectonic --keep-logs main.tex` (cold + warm) and `tectonic --print --keep-logs --keep-intermediates main.tex` (cold + warm) all exit `0`, **`0` stdout `warning:`/`error:`**, **`0` G1 log hits**, byte-identical cold vs. warm logs, and **`0` pixel diffs across all 47 pages** (cold vs. warm and canonical vs. cold at `150 dpi` RGB). |
| **G2 Figures** | **PASS** | All `5` figures sit on the `6.5 in` wide tier at native unscaled size (Figs 1 & 5 native inline TikZ; Figs 2–4 exact-width Matplotlib PDFs); `0` raster images, `0` `/SMask`, `0` Type 3, `0` DejaVu; **`0` figure glyphs `< 6.95 pt`**; **`0` data paths at `0.8 pt`**; `0` layout audit problems; `0` orphan mirror files; double-regen 100% byte-identical; `3/3` figures marked `visual_inspection: confirmed` in `figures/figure_manifest.json`. |
| **G3 Paths** | **PASS** | `0` hits of absolute home-directory, tilde, or username patterns across `.tex`, `.py`, `.json`, `.bbl`, `main.pdf` text, `main.pdf` metadata, and `reviews/revision_r6_response.md`. |
| **G4 Lexicon** | **PASS** | `0` banned lexicon words or process-leakage strings across `main.tex`, `sections/*.tex`, and `figures/figure_manifest.json`. |
| **G5 Palette** | **PASS** | Only house `tk` palette tokens; `0` forbidden hex values (`6366F1`, `8B5CF6`, `FBF9F5`); `tk_plot_style 1.0` PDF Creator intact on all 3 generated figure PDFs; Table 14 rules strictly `tkink`/`tkhair` (`0` `#000000`). |
| **G6 Honesty** | **PASS** | Unedited `\begin{tkhonesty}\tkhardwarestatement[monograph]\end{tkhonesty}` at `main.tex:64–66` (top of p. 2, prior to §1), reinforced in §1, §7.1, and Appendix D (`29` strict-`xfail` items). |
| **G7 Refs & Typography** | **PASS** | `5/5` figures, `17/17` tables, `4/4` invariants, and `55/55` active labels referenced (`0` unused labels, `0` undefined references); **`22/22` floats at `Δ ∈ {0, +1}`** (`tab:tail_outliers` at `Δ = 0`); **`0` runts**; **`0 / 724` loose lines `>= 5.0 pt`** (`med 3.16 pt`, `p95 4.41 pt`); **`0` lines starting with `=`**; **`0` broken identifiers**; max consecutive hyphenated line ends `2` (`0` ladders `>= 3`). |
| **G8 Style Audit** | **PASS** | `python3 -B ../../_design_system/tk_plot_style.py --audit`: **`73 checks, 0 failed`**, exit `0`. |
| **G9 Bibliography** | **PASS** | `python3 -B ../../_design_system/validate_bib.py`: **`STATUS: PASS`**, `255` entries, `16/16` series self-citations; `67/67` unique cited keys and `182/182` citations resolved cleanly in `main.bbl`. |
| **G10 Fonts & Visuals** | **PASS** | Embedded Type0 OpenType/TrueType faces only (`LibertinusSerif`, `LibertinusSerifDisplay`, `LibertinusMath`, `Inter`, `Inconsolatazi4`); `0` Type 3, `0` DejaVu, `0` missing-font warnings. Visually inspected `250 dpi` zoom crops of all 5 figures plus full `150 dpi` renders of every modified page (`p1, p3, p4, p7–p10, p12–p21, p23–p27, p30, p33, p34, p36, p44–p47`). |

---

## 5. Deferred Shared `_design_system/` & Repository Items (Strictly Isolated)

Per the strict freeze on `_design_system/` during paper-local revision rounds (`git diff --stat _design_system` verified **empty**), the following cross-series items from Blind Round 6 are recorded unchanged for the shared design-system consolidation pass:

### 5.1 Opus R6 Shared Design-System Items (`S1`–`S8`, `N3`)

1. **`S1` (`_design_system/tk_series.sty`, all pages):** Body text and default `booktabs` rules render `#000000` rather than the `tkink` token (`#15171C`); set default body and rule colour to `tkink` globally in `tk_series.sty`.
2. **`S2` (`_design_system/tk_series.sty`, `\@fptop`):** Float pages centre vertically instead of top-aligning to the text-page margin (`y ≈ 90.3–91.2 pt`); configure `\@fptop` in `tk_series.sty`.
3. **`S3` (`_design_system/tk_series.sty:710-721`, `\tkfontreport`):** Table 17 (`\tkfontreport`) renders headers in `\tklabel` small caps in slate rather than the standard booktabs header style used in Tables 1–16.
4. **`S4` (`_design_system/master_references.bib`):** Deduplicate or tighten the repeated 15-entry series `note` string across refs `[10]`–`[22]` and populate missing `doi`/`url` fields on `[36]` `yu2022orca`, `[41]` `pan2010lithe`, and `[42]` `harris2014callisto` (joint with `SYS-C1`).
5. **`S5` (`_design_system/tk_series.sty:680`, `\tkwide`):** `\makebox[\linewidth][c]{#1}` widens wide tables (`Table 14`, p. 45) while leaving the caption on the `4.6 in` measure so caption and table do not share a left edge.
6. **`S6` (`_design_system/tk_series.sty:140, 385`):** Document that XeTeX `microtype` provides protrusion without font expansion so series authors resolve loose lines by rewording rather than `\sloppy` or `\emergencystretch`.
7. **`S7` (`_design_system/tk_series.sty:205, 316`):** `mathtools` loads before `unicode-math`, requiring each paper's `main.tex` to pass `warnings-off={mathtools-colon,mathtools-overbracket}` to keep G1 log-clean; move the option or reorder packages in `tk_series.sty`.
8. **`S8` (`_design_system/tk_plot_style.py:135`; `_design_system/tk_series.sty`):** Define a house macro and size floor (`>= 7 pt`) for sub- and superscripts in TikZ and Matplotlib figure labels so individual papers need not maintain local script helpers.
9. **`N3` (Candidate for `_design_system/tk_series.sty`):** Move the `\AtBeginDocument` font pre-instantiation `\sbox0` stabilizer (`main.tex`) into `tk_series.sty` so every monograph gets zero cold-vs-warm XeTeX `microtype` font-ID protrusion drift automatically.

### 5.2 Carbon R6 Shared Bibliography Items (`SYS-C1`–`SYS-C2`)

1. **`SYS-C1` (`_design_system/master_references.bib:340, 523, 592, 647`):** Add canonical identifiers to `harris2014callisto` (`doi = {10.1145/2592798.2592807}`), `pan2010lithe` (`doi = {10.1145/1806596.1806642}`), `yu2022orca` (`url = {https://www.usenix.org/conference/osdi22/presentation/yu}`), and `liang2024mad` (`pages = {17889--17904}`, `doi = {10.18653/v1/2024.emnlp-main.992}`) to lift strict identifier-resolved Citation-F1 from `0.9861` (`A7 = 10.0`) to `1.0000`.
2. **`SYS-C2` (`_design_system/master_references.bib:629, 2281` & `_design_system/master_references_audit.md`):** Harmonize `@article` vs. `@misc` (`archiveprefix = {arXiv}`) typing on `song2026paperorchestra` and `schulman2017ppo` so `validate_bib.py`'s `@article`/`@misc` breakdown matches `master_references_audit.md` (`255` entries invariant).

### 5.3 Coordinator Note (Repository Commit)

- Per worker scope rules, **`git commit` was not run** during this revision pass. The coordinator should commit `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/` (and `_design_system/` after applying the shared batch above) to pin the Round 7 blind-review state cleanly to a repository commit.
