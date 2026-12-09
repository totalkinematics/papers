# Wave 3B Revision Round 5 Response — Paper 03 (`tk2026p03`)

- **Monograph:** *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra: Queueing-Theoretic Capacity Bounds, macOS Compute Isolation, and Role-Specialized Automated Monograph Synthesis* (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`)
- **Revision Seat:** Gemini 4 Neon (`xhigh`) — Wave 3B Revision Round 5
- **Target Reviews Addressed:**
  - Blind Round 5 Opus (`reviews/hillclimb_r5_opus.md`: `9.09/10`, `0` blockers, `M1`–`M4`, `m1`–`m35`, `O1`)
  - Blind Round 5 Carbon (`reviews/hillclimb_r5_carbon.md`: `CONVERGED`, `A6=9.8 / A7=10.0 / A8=9.8`, `0` blockers, `MIN-C1`, `MIN-C2`, `MIN-C3`)
- **Final Compiled Output (`main.pdf`):**
  - **Pages:** `47` pages (`150 dpi` RGB rasters regenerated in `pages/page_01.png`..`pages/page_47.png`, `1275×1650 px`, zero stale extra PNGs)
  - **Size:** `406,993` bytes (`397.5 KiB`)
  - **SHA-256:** `157f6a44fe12cfba5703638d1630b885e677b13345774caf5699add3c3d36992`
- **Build & Audit Summary:**
  - **Pre-Gates `G1`–`G10`:** **`10/10 PASS`**
  - **Cold + Two Warm Builds (isolated scratch mirror):** `0` errors, `0` warnings across every TeX/BibTeX pass, `0` log/blg pattern hits, **`0` pixel diffs** across all `47` pages (`cold vs warm1 = []`, `warm1 vs warm2 = []`)
  - **Figures (`figures/gen_figures.py` × 2):** `100%` byte-identical regeneration across all 5 PDFs and 5 600-dpi RGB PNGs; `67` table rows and `87` prose values verified against `sections/*.tex`; `dossier: passed`; `tk_plot_style.py --audit`: `73/73 PASS`; `0` `/SMask`; `0` Type 3 fonts; minimum rendered span `5.53 pt >= 5.5 pt` (pure Inter Type0 in standalone figures, pure Libertinus/Inter/Inconsolatazi4 in `main.pdf`)
  - **Shared Design System Hygiene:** `git diff --stat _design_system` is empty; `0` `__pycache__` directories or `.pyc` files; `0` filesystem/username path leaks

---

## 1. Major Items Closure (`M1`–`M4`, Blind Round 5 Opus)

| ID | Axis | Root Defect | Exact Paper-Local Fix | Verification |
|---|---|---|---|---|
| **M1** | A1 | Five numeric ranges broke across lines at the en dash (`03:14`, `03:56`, `04:15`, `05:249`, `07:19`). | Added `\newcommand\tkrange[1]{\mbox{#1}}` in `main.tex:27` and protected numeric en-dash ranges across `sections/00`–`08` (including all five cited sites and captions/tables). | `pymupdf` full-PDF line-end scan across all 47 pages reports **`0` en-dash line-end breaks** and `0` overfull/underfull warnings. |
| **M2** | A2 | Table 4 bottom campaign row (`sections/04_workstation_invariants.tex:139`, p. 18) spanned 6 columns with inline prose, distorting column widths. | Replaced the spanning text cell with aligned `{---}` entries across the six historical ledger outcome columns (`Acc.` through `Oth.`) and moved the campaign dispatch explanation into `threeparttable` note `b` (`625` dispatches = `609` unique + `16` retries, `2.56%`, `0` raw errors). | Visual check of `pages/page_18.png` confirms uniform column spacing and crisp alignment across all 9 rows. |
| **M3** | A3 | Figure notation differed from prose (`L*` / `L_V` / `L_R` in figures vs. $L^\star$ / $\mathcal{L}_V$ / $\mathcal{L}_R$ in prose) and was patched with disclaimers in three captions (`01:223`, `03:200`, `06:153`). | Updated `main.tex:38–39` (`\tkfigLV` -> `$\mathcal{L}_V$`, `\tkfigLR` -> `$\mathcal{L}_R$`) so inline TikZ Fig. 1 and Fig. 5 render matching script $\mathcal{L}_V / \mathcal{L}_R$; updated `figures/p03_common.py` (`L_STAR_TEX` using Inter's native five-pointed star `U+2605`) and `figures/fig2_rpm.py` so Fig. 2 renders $L^\star$ in pure Inter Type0 with zero STIX fallback; removed all three notation-disclaimer patch clauses from captions in `01_introduction.tex`, `03_two_lane_capacity_model.tex`, and `06_multi_family_paperorchestra.tex`. | Visual check of `pages/page_03.png`, `pages/page_14.png`, and `pages/page_30.png` confirms 1:1 math-symbol parity and pure Inter Type0 embedding (`0` fallback fonts). |
| **M4** | A6, A8 | Report counts (`606`, `608`/`609`, `811`) appeared without an inline partition reconciling their distinct definitions. | Reconciled all counts directly from primary campaign logs while preserving Carbon's verified ground-truth values (`04:80`, Table 3 note `a`, `05:137–151`): `811` markdown files on disk at `2026-12-08 18:58:26 EST` lock = `606` `council-*.md` + `13` `audit-*.md` + `101` `fix-*.md` + `89` overnight Priority-1 & `rb-*.md` (which includes the `3` `rb-full-review-r4-*.md` files for `robotics-builds/full` R4) + `2` standalone briefs (`integ-tk1.md`, `scaling-guide-draft.md`), summing identically `606 + 13 + 101 + 89 + 2 = 811`; `609` unique dispatched `(repo, slice, round, seat)` paths = `606` `council-*.md` + `3` `rb-full-review-r4-*.md` = `584` single-attempt completed (`>= 2500 B`: `577 < 2.0 h` + `7 >= 2.0 h`) + `9` skeletons (`< 2500 B`: `5` earlier + `4` boundary-hour) + `16` retried paths (`0` missing). | Verified against `scaling_telemetry.json`, `council_tasks.json`, and `p03_common.verify_against_manuscript()` (`67` rows, `87` prose locks PASS); visually checked on `pages/page_17.png`, `pages/page_18.png`, `pages/page_22.png`, and `pages/page_23.png`. |

---

## 2. Minor Items Closure (`m1`–`m35`, Blind Round 5 Opus)

| ID | Axis | Status | Exact Action & Verification |
|---|---|---|---|
| **m1** | A1 | **Closed** | Wrapped `15-minute` in `\mbox{15-minute}` at `04:24`, Table 6 caption (`05:68`), and remaining unprotected sites (`0` numeric-hyphen breaks across all 47 pages). |
| **m2** | A1 | **Closed** | Wrapped `\mbox{$n = 131$}` (`00:29`) and `\mbox{\tkqty{1}{GiB} $= 1024\,\tkunit{MiB}$}` (`03:21`) so `=` never splits at line-end (`0` prose `=` breaks across 47 pages). |
| **m3** | A1 | **Closed** | Reduced `\thickmuskip` stretch via `\AtBeginDocument{\thickmuskip=5mu plus 2mu minus 1mu}` (`main.tex:26`) and tightened loose lines locally across `03`, `04`, `05`, `07`, and `08` (`0` box warnings across cold and warm passes). |
| **m4** | A1, A6 | **Closed** | Standardized two-decimal precision everywhere: `table-format=3.2` in Table 8 (`120.92`, `48.50`, `86.91`, `148.20`), `148.20 min` in `05`, and `1.00--2.87 cores` across `00`, `01`, `02`, `03`, `figures/p03_common.py`, `figures/fig1_hero.py`, `figures/fig3_host.py`, and `figures/figure_manifest.json`. |
| **m5** | A7 | **Deferred (§5)** | Shared `_design_system/master_references.bib` casing/locator/venue/series-note polish; excluded per strict read-only constraint on `_design_system` (`git diff --stat _design_system` empty) and tracked in §5. |
| **m6** | A1 | **Closed** | Replaced `429 / cnt` header in Table 6 (`05_empirical_scaling_evaluation.tex`) with `HTTP 429` over `(count)` (visually verified on `pages/page_21.png`). |
| **m7** | A1 | **Closed** | Verified via `git rev-parse --verify` that 7-character `744e8cc` and `14990fa` resolve uniquely in `tk1`, and standardized all commit SHAs to 7 characters across `05`, `06`, and `08`. |
| **m8** | A5 | **Closed** | Harmonized Table 15 caption (`08_appendices.tex`) to `Six of the seven ... all seven tail runs`. |
| **m9** | A1 | **Closed** | Raised `\tksub` and `\tksup` scaling from `72/100` to `80/100` in `main.tex:21–22` and added `\DeclareMathSizes{7}{7}{5.6}{5.6}` / `\DeclareMathSizes{8}{8}{6.4}{5.6}` (`main.tex:24–25`). |
| **m10** | A2 | **Closed** | Shortened §5.3 heading (`05_empirical_scaling_evaluation.tex`) to `Natural experiment: overnight versus afternoon load`, fitting cleanly on one line (`pages/page_23.png`). |
| **m11** | A2 | **Closed** | Tightened Table 8 caption (`05_empirical_scaling_evaluation.tex`) so it terminates without a single-word widow (`pages/page_25.png`). |
| **m12** | A2 | **Closed** | Widened Table 11 first two columns (`06_multi_family_paperorchestra.tex`) and clarified `—` vs `0` in caption (`pages/page_31.png`). |
| **m13** | A2, A5 | **Closed** | Updated Table 14 header (`08_appendices.tex`) to `Key event (---: steady blind convergence)` and replaced `\&` with `and` (`429 cliff (130) and shed`, `pages/page_45.png`). |
| **m14** | A2 | **Closed** | Added `\renewcommand{\arraystretch}{1.12}` to Table 12 (`08_appendices.tex:16`) for uniform row height across stacked sub/superscripts (`pages/page_43.png`). |
| **m15** | A2 | **Closed** | Added an explicit `Size (B)` column to Table 15 (`08_appendices.tex`) and removed redundant table note `a` (`pages/page_46.png`); updated `p03_common.py` row verification accordingly. |
| **m16** | A4 | **Closed** | Removed duplicate lower-bound repetition from Table 3 note `a` (`04_workstation_invariants.tex`), replacing it with the concise `606 council-*.md` scope clarification (`pages/page_18.png`). |
| **m17** | A4 | **Closed** | Rewrote Appendix B prose (`08_appendices.tex:55`) so it explains the binary-unit consistency identity and `P_1` `3.9%` gap rather than repeating Table 13's caption (`pages/page_43.png`). |
| **m18** | A3 | **Closed** | Switched `p03_common.sub()` to Inter's native Unicode subscript digits (`U+2080–U+2089`) at `7.00 pt`, raised script-bearing figure labels to `FS_SCRIPT_BASE = 7.9 pt` (`>= 5.53 pt` effective script size), raised `\tksub`/`\tksup` to `80%`, set inline TikZ `.tex` code tokens at `7.48 pt`, and extended `p03_common.audit()` + `check_outputs()` to enforce `min_span_pt >= 5.5 pt`. Measured global minimum span across all 47 pages of `main.pdf` = **`5.53 pt`**. |
| **m19** | A3 | **Closed** | Increased vertical separation between `A_LAT` (`y=3.60, h=1.06`) and `A_BAR` (`y=2.78, h=0.56`) in `figures/fig4_campaign.py` and aligned y-labels via `fig.align_ylabels([lat, bar])` (`pages/page_24.png`). |
| **m20** | A3 | **Closed** | Moved the `"Carbon 32.00"` callout target in `figures/fig4_campaign.py` from `4.0%` to `14.0%`, giving crisp clearance from the Opus dashed curve (`pages/page_24.png`). |
| **m21** | A3 | **Closed** | Top-aligned all three Wave cards (`Wave 1`, `Wave 2`, `Wave 4`) in Fig. 5 (`06_multi_family_paperorchestra.tex`) so card titles share one exact horizontal baseline (`pages/page_30.png`). |
| **m22** | A3 | **Closed** | Named the shaded vertical `"envelope 55--75"` band explicitly in Fig. 2's caption (`03_two_lane_capacity_model.tex`, `pages/page_14.png`). |
| **m23** | A5 | **Closed** | Aligned Appendix A prose (`08_appendices.tex:9`) verbatim with Table 12's five evidence-class names (`workstation telemetry`, `campaign log audit`, `analytical model`, `public documentation`, `unobservable quota`). |
| **m24** | A5, A6 | **Closed** | Standardized `S_1` (`11:50:59 EST`) and `S_2` (`18:44:10 EST`) to `"daytime contention snapshots"` across `01`, `05`, Table 6, Table 8, and `08`, explicitly stating that `S_2` was captured 105 s after the final Phase 4 launch (`18:42:25 EST`) during active Phase 4 execution. |
| **m25** | A5 | **Closed** | Removed `"exact"` before the `10.0x--13.3x` convoy penalty range in `03_two_lane_capacity_model.tex`. |
| **m26** | A5 | **Closed** | Reworded `05_empirical_scaling_evaluation.tex` to `"in all ten blind snapshot rounds in which both Gemini seats scored 10/10, Opus was the sole blocker"` (avoiding `10/10` as both count and score). |
| **m27** | A5 | **Closed** | Replaced prose arrow `"90--130 -> 95"` with `"rising from 90 to 130 and settling at 95"` in `05_empirical_scaling_evaluation.tex` and Table 8 note `b`. |
| **m28** | A6, A8 | **Closed** | Clarified explicitly in Invariant 4 (`04_workstation_invariants.tex`), `03_two_lane_capacity_model.tex`, and `07_limitations_and_conclusion.tex` that `45` in the `45--80` policy band is an advisory under-utilization floor (not a health-regime boundary), while `80` is the admission ceiling. |
| **m29** | A5 | **Closed** | Split Invariant 2 (`04_workstation_invariants.tex`) into two sentences under the 45-word prose ceiling, and split long prose sentences in `05` and `08` (`pages/page_23.png`, `pages/page_43.png`, `pages/page_44.png`). |
| **m30** | A6 | **Closed** | Named both triplet populations explicitly at `04` and `05_empirical_scaling_evaluation.tex` (`pages/page_26.png`): `203` pre-lock dispatched 3-seat rounds (`609` paths) -> `193` complete scored triplets in `council_scores.tsv` (Paper 01, including rounds with retried seats) vs. `188` complete single-attempt triplets in Paper 03 duration analysis (excluding `8` rounds with retried seats and `7` rounds with an incomplete or boundary-hour skeleton). |
| **m31** | A6, A8 | **Closed** | Retitled Table 13 and caption (`08_appendices.tex`) as a binary-unit and rounding consistency check, reported the raw `2.10 GiB` operator summary and `3.9%` gap vs. `2.021 GiB`, and corrected the decimal/binary division units in note `a` (`2.10 GiB/18 = 119.5 MiB/agent` binary or `125.3 MB/agent` decimal, vs. `2.10 GB/18 = 116.7 MB/agent` decimal; `pages/page_44.png`). |
| **m32** | A8 | **Closed** | Made Invariant 4's three health regimes mutually exclusive by stating strict precedence `Red > Yellow > Green` (`04_workstation_invariants.tex`, `pages/page_17.png`). |
| **m33** | A5 | **Closed** | Named all three 13:00 EST Phase-4 tail runs in Table 14 (`08_appendices.tex:127`): `tk1/cad-spec R10 Opus; dog1/cad-docs R9 Opus, Carbon` (`pages/page_45.png`). |
| **m34** | A8 | **Closed** | Added exact non-parametric statistical tests and matched-slice controls in §5.3 (`05_empirical_scaling_evaluation.tex`, `pages/page_25.png`) and §7.1 (`pages/page_33.png`): unmodified pre-18:00 Phase 4 (`n=126`, median `36.30 min`) vs. Phase 2 (`n=47`, median `26.66 min`) median shift `+9.64 min` (10,000-resample bootstrap 95% CI `4.78--14.77 min`, seed `20261208`, two-sided Mann-Whitney `U = 4350`, `p = 2.15e-6`); across all **8 shared slices** active in both phases, **8/8 ran slower in Phase 4** (exact two-sided sign test `p = 0.0078`, pooled matched-slice median `26.66` -> `36.48 min`, `+9.82 min`, 95% CI `4.82--15.41 min`, `U = 3471`, `p = 1.65e-6`). Also added exact lock-time right-censoring sensitivity bounds (`0/16` retries in Phases 2/4; Phase 2 median `26.66 -> 26.76 min` if its 1 skeleton is `+inf`; resolving all 9 boundary-hour Phase 4 runs post-lock lifts Phase 4 median to `39.31 min`, `n=135`, p90 `72.16 min`; worst-case campaign median across all 609 paths `<= 30.97 min` vs. `30.36 min`). |
| **m35** | A6 | **Closed** | Added `cited_in.manuscript_source: "inline TikZ in sections/01_introduction.tex"` and standalone-mirror caveat to `figures[0]` (`figures/fig1_hero.py` -> `figures/figure_manifest.json`), and replaced all `"R4"`/`"R5"` process text in manifest notes with pure provenance statements. |

---

## 3. Blind Round 5 Carbon Notes Closure (`MIN-C1`–`MIN-C3`)

| ID | Axis | Status | Exact Action & Verification |
|---|---|---|---|
| **MIN-C1** | A6 | **Closed** | Updated `figures/fig3_host.py:179` callout from `"one HTTP 429"` to `"sole 429 point"` (and matching Fig. 3 caption in `05_empirical_scaling_evaluation.tex`) to reflect that sweep point $P_4$ was the sole snapshot recording upstream HTTP 429 exhaustion across all three routed models (`pages/page_20.png`). |
| **MIN-C2** | A7 | **Deferred (§5)** | Three shared entries (`yu2022orca`, `pan2010lithe`, `harris2014callisto`) in `_design_system/master_references.bib` lack `doi`/`url`. Strictly untouched here per shared-directory freeze (`git diff --stat _design_system` empty) and logged in §5. |
| **MIN-C3** | A6 | **Closed** | Added the explicit 105-second timestamp clarification on Snapshot $S_2$ (`18:44:10 EST`, `105 s` after the final Phase 4 launch at `18:42:25 EST`, while Phase 4 workers remained active) in Table 6 note `b`, Table 8 note `d`, and Appendix C (`08_appendices.tex:144`), matching `figures/figure_manifest.json` (`pages/page_21.png`, `pages/page_25.png`, `pages/page_44.png`). |

**Carbon Converged Preservation Check (`A6=9.8 / A7=10.0 / A8=9.8`):**
- Zero locked empirical numbers, table rows (`67/67`), prose locks (`87/87`), dossier cross-checks (`passed`), or equations `(1)`–`(8)` / Proposition 1 regressed.
- All `67` unique cited keys remain `100%` resolved in `main.bbl` (`validate_bib.py`: `255/255 PASS`, `16/16` series self-citations). Adding one verified series self-citation (`Paper~01~\citep{tk2026p01}` at `05_empirical_scaling_evaluation.tex` for `m30`) preserves `100%` of Carbon's `177` prior citations (`177/177` + `1` verified series cite; `182` total regex-extracted instances across `sections/*.tex`), yielding paper-local `P = 1.0000`, `F1 = 1.0000` and strict rubric identifier `F1 = 346/351 = 0.9858 >= 0.98` (`A7 = 10.0`).

---

## 4. Additional Technical & Aesthetic Polish Completed

- **Tectonic Cross-Pass Font-ID Protrusion Stabilizer (`main.tex:28`):** Diagnosed and eliminated a subtle XeTeX/Tectonic cross-pass `microtype` protrusion drift (`0.22–0.26 pt` shift on Inconsolata `u` and Libertinus Serif Italic `2`/`B` between 3-pass cold and 2-pass warm builds, previously present on p. 39 in R4) by pre-instantiating core font faces inside an invisible `\sbox0{...}` at `\AtBeginDocument`. Result: **`0` cold-vs-warm pixel diffs across all 47 pages** at 150 dpi RGB while preserving full `microtype` protrusion.
- **Final Page Balance & Zero Orphan/Stub Pages:** Tightened Appendices B–E (`sections/08_appendices.tex`) to eliminate a 5-line trailing stub on page 48, yielding a balanced 47-page monograph ending cleanly with Tables 16 and 17 filling ~88% of `pages/page_47.png` (`0` page-turn hyphens, `0` hyphen ladders `>= 3`).
- **Coordinator Note on `O1` (Repository State):** Per worker constraints, `git commit` was not run during this revision pass. The coordinator should stage and commit `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/` (and optionally include a frozen telemetry evidence extract alongside `figures/figure_manifest.json`) during wave consolidation to close `O1`.

---

## 5. Deferred Shared `_design_system` Batch

Per the strict freeze on `_design_system` during paper-local revision rounds (`git diff --stat _design_system` verified **empty**), the following shared items are recorded for the cross-series `_design_system` consolidation pass:

1. **`MIN-C2` (`_design_system/master_references.bib`):** Populate canonical `doi` / `url` fields on `yu2022orca` (OSDI 2022), `pan2010lithe` (PLDI 2010), and `harris2014callisto` (EuroSys 2014) to lift strict rubric Citation-F1 from `0.9858` (`10.0`) to exact `1.0000`.
2. **`m5` (`_design_system/master_references.bib`):** Brace title capitals after colons/question marks (`{Q}uantifying`, `{A} Look`, `{A} Critical`, `{Web Content Accessibility Guidelines}`), deduplicate URL vs. `arXiv preprint` dual locators on 2 entries, harmonize venue parentheticals (`ICLR`/`NeurIPS`/`ICML`), and consider tightening the repeated 15-entry series `note` string across Volumes I–IV.
3. **`O1` (Series Repository Commit):** Commit `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/` at series wave lock (no paper-local `git commit` performed here).

---

## 6. Mechanical Pre-Gates `G1`–`G10` & Final Verification Ledger

| Gate | Status | Verified Measurement |
|---|---|---|
| **G1 Build** | **PASS** | Clean scratch cold build + two warm rebuilds (`tectonic --keep-logs --keep-intermediates main.tex`): exit `0`, **`0` warnings/errors** across every pass, `0` `main.log`/`main.blg` pattern hits, **`0` cold-vs-warm1 and `0` warm1-vs-warm2 pixel diffs** across all `47` pages (`150 dpi` RGB). |
| **G2 Figures** | **PASS** | All 5 figures sit on the `6.5 in` wide tier at native unscaled size (`0` raster images, `0` `/SMask`, `0` Type 3 fonts). Two consecutive runs of `python -B figures/gen_figures.py` produced byte-identical SHA-256 hashes across all 10 files (5 PDFs + 5 600-dpi RGB PNGs), `0` layout problems, `67` table rows + `87` prose locks verified, `dossier: passed`, `figures/figure_manifest.json` 5/5 SHA-256 matched. |
| **G3 Paths** | **PASS** | `0` hits of absolute home-directory, tilde, or username path patterns across `.tex`, `.py`, `.json`, `.bbl`, `main.pdf` text, `main.pdf` metadata, and `reviews/revision_r5_response.md`. |
| **G4 Lexicon** | **PASS** | `0` banned lexicon words or process-leakage strings across `main.tex`, `sections/*.tex`, and `figures/figure_manifest.json`. |
| **G5 Palette** | **PASS** | `tk_plot_style.py --audit`: **`73/73 PASS`**; `0` forbidden hex values (`6366F1`, `8B5CF6`, `FBF9F5`); `tk_plot_style 1.0` PDF Creator intact on all 5 standalone figure PDFs. |
| **G6 Honesty** | **PASS** | Unedited `\begin{tkhonesty}\tkhardwarestatement[monograph]\end{tkhonesty}` at `main.tex:62–64` (top of `p. 2`, prior to §1), reinforced in §1, §7.1, and Appendix D (`29` strict-`xfail` items). |
| **G7 Typography** | **PASS** | `0` `U+2236` URL colons; `0` broken en-dash numeric ranges; `0` broken prose `=` relations; `0` broken numeric-hyphen compounds; `0` hyphen ladders `>= 3`; `0` page-turn hyphens; `0` consecutive float-only body pages; global minimum rendered glyph span = **`5.53 pt`** (`>= 5.5 pt`). |
| **G8 Citations** | **PASS** | `validate_bib.py`: `255` unique entries, `16/16` series self-citations, `STATUS: PASS`; `67/67` unique cited keys resolved in `main.bbl` (`0` undefined, `0` BibTeX warnings). |
| **G9 Hygiene** | **PASS** | `git diff --stat _design_system` empty; `0` `__pycache__` or `.pyc` files; `47` fresh `150 dpi` RGB PNGs in `pages/page_01.png`..`pages/page_47.png`; no `git commit` performed. |
| **G10 Fonts** | **PASS** | Pure embedded OpenType/TrueType Type0 fonts (`LibertinusSerif`, `LibertinusSerifDisplay`, `LibertinusMath`, `Inter`, `Inconsolatazi4`); `0` Type 3 fonts; `0` STIX or Latin Modern fallbacks. |
