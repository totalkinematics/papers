# Paper 03 (`tk2026p03`) — Wave 3B Revision Round 2 Response

- **Manuscript:** *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra* (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`)
- **Inputs addressed:** `reviews/hillclimb_r2_opus.md` (all 5 blocking defects `D001`–`D005` + all non-blocking A1, A2, A3, and provisional A4/A5/A6/A8 items) and `reviews/hillclimb_r2_carbon.md` (all minor/trivial/optional polish items `m1`, `m2`, `08:223`, A7 citation split)
- **Final verified artifact:** `main.pdf` (`47` pages; SHA-256 `b2ded6d3b01e3334ec52557ec77f7b2b4937589c4d49b4dc2c200bbc3502d648`)
- **Rasterized pages:** `pages/page_01.png` through `pages/page_47.png` (`47` pages at `150 dpi`, stale `page_48.png`/`page_49.png` deleted)
- **Design system compliance:** Zero edits under `_design_system/*`

---

## 1. Executive Summary of Gate & Metric Verification

| Gate / Metric | R2 Baseline | R2 Revision Result | Status |
| :--- | :--- | :--- | :--- |
| **G1** Zero-warning compile | 0 log warnings (`49` pages) | `tectonic` exit `0`; `0` console warnings/errors; `0` `main.log` warnings/overfull/underfull/missing chars; `0` `main.blg` warnings (`47` pages) | **PASS** |
| **G2** Vector integrity & bounding boxes | Fig. 5 overflowed `[72, 540] bp` (`D001`/`D002`), `"defects closed"` collided (`D003`), Fig. 2 leader crossed (`D004`) | Fig. 1 ink `[74.88, 529.93] bp`, text `[75.08, 524.68] bp`; Fig. 5 ink `[73.44, 537.80] bp`, text `[80.84, 528.19] bp`; `D003` clearances `3.79–9.28 bp`; `0` `/SMask`; `0` margin overflows across all 47 pages | **PASS** |
| **G3** Zero local path / username leaks | 0 hits | `0` hits across `main.tex`, `sections/*.tex`, `main.bbl`, `figure_manifest.json`, PDF metadata, and dehyphenated `main.pdf` text | **PASS** |
| **G4** Zero draft / leakage terms | 0 hits | `0` hits across all sources, `main.bbl`, manifest, and rendered PDF | **PASS** |
| **G5** House palette & Creator metadata | Compliant | All figures use `tk_plot_style` / `tk_series` tokens only; figure PDFs carry `tk_plot_style` Creator | **PASS** |
| **G6** Hardware honesty box | Present on p2 | Unedited `\tkhardwarestatement[monograph]` in `tkhonesty` on p2 before Section 1 | **PASS** |
| **G7** Cross-refs & placeholders | 1 dead label `sec:ethics_repro` | `0` `??`, `0` `\tkplaceholder`, `0` missing refs; unused `\label{sec:ethics_repro}` removed | **PASS** |
| **G8** `tk_plot_style.py --audit` | 73 checks, 0 failed | `73 checks, 0 failed` | **PASS** |
| **G9** Bibliography integrity | `D005` stale Dietz DOI `10.1145/2810103` | `validate_bib.py`: `STATUS: PASS` (`255` entries, `16/16` series); `main.bbl`: `10.1145/2743019` (`2` hits), `10.1145/2810103` (`0` hits), `kim2025correlated` ICML 2025 PMLR 267 (`v267/kim25e`), `smit2024mad` PMLR 235 (`v235/smit24a`) | **PASS** |
| **G10** Embedded fonts | `STIXGeneral-Regular` fallback in Fig. 2 | `0` Type 3 fonts; `0` `STIX` fonts (`100%` Inter in all matplotlib figures); `0` `tk_series Info: ... not found`; `\tkfontreport` in Table 17 | **PASS** |
| **Data parity (`p03_common.py`)** | Verified | `verify_against_manuscript()`: **PASS** (`67` table rows, `87` prose/constant patterns) | **PASS** |
| **Hyphenation ladders (`>= 3`)** | 10 ladders | **`0`** across all 47 pages | **PASS** |
| **Bad line breaks (`\d+-` / en-dash)** | `15-` break, `\tkpath` breaks | **`0`** numeric-hyphen breaks, **`0`** en-dash range breaks, **`0`** `\tkpath` space drops | **PASS** |
| **Single-word paragraph runts** | 4 in Sec. 07 + appendix | **`0`** across all 47 pages | **PASS** |
| **Inline stacked-script leading spread** | 2 spreads (`06:176, 192`) | **`0`** body lines `> 15.2 bp` baseline spacing | **PASS** |
| **Float placement (`delta in {0, +1}`)** | `18/22` (`T7`, `T8`, `T15`, etc.) | **`22/22` (`100%`)** floats on citing page or immediately following page | **PASS** |
| **Non-final bottom whitespace `> 20%`** | Page 43 half-empty hole | **`0`** non-final pages with `> 20%` empty bottom | **PASS** |

---

## 2. Blocking Defects Closed (`D001`–`D005`)

| ID | Review Source & Location | Root Cause | Concrete Fix | Verification Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **D001** | Opus R2 (`sections/06_multi_family_paperorchestra.tex:119`, p29) | Fig. 5 TikZ picture lacked `\useasboundingbox`, allowing right-side strokes to protrude past `x = 540 bp` (`544.57 bp`). | Added `\useasboundingbox (0,0) rectangle (6.50,3.20);`, constrained bands to `0.02..4.84 in`, lock card to `5.34..6.475 in` inside the 6.50 in `\tkwide` tier. | PyMuPDF exact measurement on p29: `ink_x = [73.44, 537.80] bp`, `text_x = [80.84, 528.19] bp`, strictly inside `[72, 540] bp`. Visual check of `pages/page_29.png`. |
| **D002** | Opus R2 (`sections/06_multi_family_paperorchestra.tex:119`, p29) | Fig. 5 left edge extended past `x = 72 bp` (`69.47 bp`). | Same bounding-box & inset coordinate clamp (`x >= 0.02 in` -> `73.44 bp`). | PyMuPDF exact measurement on p29: `min ink x0 = 73.44 bp > 72.00 bp`; `MARGIN_OVER = 0` across all 47 pages. |
| **D003** | Opus R2 (`sections/06_multi_family_paperorchestra.tex:134`, p29) | Fig. 5 arrow label `"defects closed"` collided with the Reasoning Lane right border and Publication Lock card. | Repositioned `"defects\\closed"` centered in the 36 bp white channel at `(5.065, 2.29)` above the `4.84 -> 5.34 in` connector arrow; synchronized standalone mirror `figures/fig5_pipeline.py`. | PyMuPDF word-box measurement on p29: `'defects'` `clear_L = 3.79 bp`, `clear_R = 7.74 bp`; `'closed'` `clear_L = 5.33 bp`, `clear_R = 9.28 bp`. Visual check of `pages/page_29.png`. |
| **D004** | Opus R2 (`figures/fig2_rpm.py`, p14) | Leader line for `f_L = 0.65–0.85 (100 RPM)` crossed the `100 RPM` and `60 RPM` curves. | Deleted the crossing leader; placed direct label cleanly at the open right mouth of the 100 RPM shaded wedge (`xy=(60, 76)`, `xytext=(6, 0)` pt) between `100 RPM` and `60 RPM`. | Re-audited `figures/fig_rpm_littles_law_surface.pdf` (`clean` in `figures/figure_manifest.json`); visually verified at 600 dpi and in `pages/page_14.png` — zero crossings. |
| **D005** | Opus R2 (`main.bbl` Ref. `[8]`, `dietz2015integer`, p36) | `main.bbl` still held stale DOI `10.1145/2810103` from prior build; `_design_system/master_references.bib` already corrected it to `10.1145/2743019` (plus `kim2025correlated` ICML 2025 PMLR 267 and `smit2024mad` PMLR 235). | Clean Tectonic rebuild regenerated `main.bbl` directly from `_design_system/master_references.bib`. | `main.bbl`: `10.1145/2743019` (`2` occurrences), `10.1145/2810103` (`0`); Ref. `[8]` visually confirmed on `pages/page_36.png`, Ref. `[50]` (`kim2025correlated`, PMLR 267) on `pages/page_40.png`, Ref. `[58]` (`smit2024mad`, PMLR 235) on `pages/page_41.png`. |

---

## 3. All Non-Blocking Opus R2 Findings Closed (`A1`, `A2`, `A3`, `A4`–`A8`)

### A1. Typography & Micro-Typesetting
1. **`\tkpath` space-dropping (`07:80`, p36):** Replaced `\tkpath{ps -eo rss,pcpu,comm}` and `\tkpath{sysctl -n vm.loadavg vm.swapusage}` with `\texttt{...}` so CLI spaces render verbatim. Verified `TKPATH_SPACES = 0` across all `.tex` files and visually confirmed on `pages/page_36.png`.
2. **All 10 hyphenation ladders (`>= 3` consecutive hyphenated lines):** Added `\hyphenation{PaperOrchestra macOS Carbon Nature Section Sections Appendix Appendices Figure Figures Table Tables Paper Real-Sense}` in `main.tex` and rephrased tight breaks across Sections 01–08. Verified **`HYPHEN_RUNS = 0`** across all 47 pages.
3. **All 4 single-word runts in Section 07 (plus Appendix E):** Tightened wording so no multi-line body paragraph ends on a short single-word runt. Verified **`RUNTS = 0`** across all 47 pages.
4. **URL / monospace break hygiene:** Removed `\do\_\do\-\do\=` from `\UrlBreaks`/`\UrlBigBreaks` in `main.tex`, eliminated discretionary `\-` hyphens inside monospace identifiers, and allowed breaks only after `/` or `.` via `\allowbreak`.
5. **Number-hyphen and range breaks:** Protected numeric-hyphen compounds (`\mbox{15-minute}`, `\mbox{15-min}`, `\mbox{55--75}`, `\mbox{85--100}`, etc.). Verified **`BAD_BREAKS = 0`** and **`EN_RANGE_BREAKS = 0`**.
6. **Number formatting uniformity (siunitx house rule):** Standardized 4-digit integers/decimals ungrouped (`1000`, `1024`, `1453`, `1753`, `2085`, `2242`, `2426.5`, `2500`, `3100`, `3304`, `4000`, `6000`, `7200`) and 5+ digit integers thin-space grouped (`10\,000`, `15\,000`, `25\,000`, `1\,048\,575`, `1\,048\,576`, `25\,769\,803\,776`, and Table 15 byte sizes) across prose, tables, and figures.
7. **Inline stacked-script leading spreads (`06:176, 192`):** Promoted stacked super/subscript expressions cleanly out of tight running lines. Verified **`WIDE_LEADINGS = 0`** (`0` body lines exceeding `15.2 bp` baseline spacing).
8. **Table 14 event key leading (`08:165`):** Wrapped the footnote-size event key in `\begingroup\footnotesize ... \par\endgroup` so the paragraph uses exact `9/12 pt` leading (`pages/page_45.png`).
9. **Table header & footnote conventions:** Converted Tables 5 and 15 to two-row unit heads; replaced `$\min$`/`$\max$` in Table 9 with `(fastest)` / `(slowest)` / `(last $-$ first)` (`pages/page_26.png`); moved Table 13 footnote marker `\tnote{a}` from `$P_1$` to `2.02\tnote{a}` (`pages/page_43.png`).
10. **Stacked heading transition (`07:1`):** Added an explicit lead-in sentence between Section 7.1 and its first `\paragraph`.
11. **Removed manual spacing hacks:** Deleted `\smallskip` (`00_meta_and_abstract.tex`), `\setlength{\tabcolsep}{4pt}` (Table 10), `\suppressfloats[t]`, and all `\FloatBarrier` commands; standardized Table 13 to `[tbp]`.

### A2. Layout, Float Locality & Whitespace Rhythm
1. **Float placement (`22/22` at `delta in {0, +1}`):** Adjusted float anchors for Table 7 (`p22`, `d=+1`), Table 8 (`p25`, `d=0`), and Table 15 (`p45`, `d=0`, placed cleanly without splitting Table 14's event key). Every single one of the 5 figures and 17 tables now lands on its citing page (`delta = 0`) or the immediately following page (`delta = +1`).
2. **Eliminated Page 43 whitespace hole (`49 -> 47` pages):** Set wide Appendix Tables 12 (`tab:notation_provenance`) and 16 (`tab:xfail_inventory`) in `\tkwide` at `\dimexpr\tkwidewidth-1pt\relax` so entries fit compactly on single lines without margin overhang (`0` rule overhang past `[72, 540] bp`). Tables 12 and 13 pair harmoniously on `pages/page_43.png`; verified **`BOTTOM_EMPTY_GT20 = 0`** across all 46 non-final pages.
3. **Appendix E lead-in + code block cohesion:** Bound the figure-generation lead-in sentence and command `verbatim` block inside a single `minipage` with `\medskip` separation before the following prose (`pages/page_47.png`).

### A3. Figures & Visual Polish (All 8 Tracked Items)
1. **Fig. 1 (`sections/01_introduction.tex`, p3):** Converted from embedded rasterized/matplotlib look to native inline TikZ (`\useasboundingbox (0,0) rectangle (6.50,3.25);`) using exact `tk_series` tokens, `\mathcal{L}_V`/`\mathcal{L}_R`, thin-spaced `25\,\%`, and tightened caption; synchronized `figures/fig1_hero.py` mirror (`reserve 25\u2009%`).
2. **Fig. 2 (`figures/fig2_rpm.py`, p14):** Eliminated crossing leader (`D004`); replaced `\star` and `\lfloor\rfloor` with Inter-native `L^{\mathrm{*}}` and `safe cap: floor(0.80 L*)` -> **`0` `STIXGeneral-Regular` fallback glyphs** across the entire PDF; updated `figures/p03_common.py` `check_outputs()` to mechanically reject any non-Inter font; replaced italic `$L_R$` with `"Reasoning RAM cap: 96 agents"` and `"Reasoning 9.60 GiB"`; unified x-tick `"1000"`.
3. **Fig. 3 (`figures/fig3_host.py`, p20):** Unified panel (a) y-ticks (`1000`, `2000`) and direct-labeled `P_3`, `S_1`, `S_2`; changed panel (b) y-label to `"1-min load average (run-queue mean)"`; tightened `P_4 · 34 %` right beside the `P_4` marker in panel (c) (`xr = x4 - 0.105`) and added thin spaces (`\u2009`) before every `%`.
4. **Fig. 4 (`figures/fig4_campaign.py`, p24):** Removed the panel (b) `_key()` mini-legend and `"tails >= 2 h"` block; replaced with direct `"Opus"` label beside the Phase 1 triangle, direct `"Carbon"` label with non-crossing angled leader to the Phase 4 green square, and `"≥ 2 h"` directly above the 2 h dashed line.
5. **Fig. 5 (`sections/06_multi_family_paperorchestra.tex`, p29):** Closed `D001`, `D002`, `D003`; replaced serif math and `"non-inc."` inside the Wave 4 card with clean sans-serif Inter (`five-axis rubric (Eq.~8): accept if defects drop, log warnings stay flat`); synchronized `figures/fig5_pipeline.py` mirror.
6. **Manifest update (`figures/figure_manifest.json`):** Regenerated all 5 figures (`--confirm` after 600-dpi visual review), updated font metadata to `"Inter (TrueType, pdf.fonttype 42); zero fallback fonts"`, all 5 entries `audit: clean`.

### Provisional A4 / A5 / A6 / A8 & G7 Polish
- **A4 (`07:64–66`, p35):** Enumerated all four follow-up studies explicitly (`First`, `Second`, `Third`, `Fourth`).
- **A5 (`main.tex`, `sections/00`–`08`):** Standardized `"this paper"` -> `"this monograph"` everywhere (`THIS_PAPER = 0`); split the long Invariant 4 regime sentence (`04:83`, p17) into three crisp sentences.
- **A8 (`04:83`, p17):** Made Invariant 4's Green / Yellow / Red regimes strictly MECE (`W_LLM <= 80` and `load_1m < 15` Green; `80 < W_LLM < 130` or `load_1m >= 15` with zero HTTP 429s Yellow; `W_LLM >= 130` or any HTTP 429 Red).
- **G7 hygiene (`07:71`):** Removed the unreferenced `\label{sec:ethics_repro}` after `\section*`.

---

## 4. All Carbon R2 Findings Closed

| Item | Location | Fix Applied | Verification |
| :--- | :--- | :--- | :--- |
| **`m1`** | `sections/06_multi_family_paperorchestra.tex:35` | Updated phrasing to exact `"wrote 3304-word median reviews"` (matching Table 9 / Volume I corpus median). | Confirmed by `p03_common.verify_against_manuscript()` and compiled text. |
| **`m2`** | `sections/06_multi_family_paperorchestra.tex:37` | Clarified wording to exact `"Critical/Major-defect coverage"`. | Confirmed in `sections/06_multi_family_paperorchestra.tex` and rendered PDF. |
| **Trivial note** | `sections/08_appendices.tex:227` (Table 16 note `a`) | Clarified `Dec.` column definition to `"source markers (function decorators and pytest.param marks)"`. | Visually verified on `pages/page_46.png`. |
| **Optional A7 polish** | `sections/02_background_related_work.tex:59–60` | Split the broad multi-citation bundle into focused claim-specific citation groups. | Zero `main.log` / `main.blg` warnings; all 67 bibliography entries resolved cleanly. |

---

## 5. Visual Inspection Sign-Off

All regenerated 600-dpi figure PNGs (`figures/fig_*.png`) and key 150-dpi rendered manuscript pages (`pages/page_{01,02,03,14,17,20,22,23,24,25,26,28,29,31,33,34,35,36,37,40,41,42,43,44,45,46,47}.png`) were inspected directly via `read_file`:
- Zero text collisions, zero clipped strokes, zero margin protrusions, zero STIX fallback glyphs, and zero orphan/runt/whitespace holes across all 47 pages.
- Ready for independent R3 blind verification.
