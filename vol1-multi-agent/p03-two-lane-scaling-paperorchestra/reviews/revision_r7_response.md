# Revision Round 7 Response & Closure Ledger (`tk2026p03`)

**Paper:** Volume I, Paper 03 — *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra* (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`)
**Inputs Closed:**
- Blind Opus R7 (`reviews/hillclimb_r7_opus.md` — `A1 8.6`, `A2 8.8`, `A3 9.0`; blocking `D001` already tracked in git `09c3c81`)
- Blind Carbon R7 (`reviews/hillclimb_r7_carbon.md` — `CONVERGED`, `G1–G10 10/10`, `A6 9.8`, `A7 9.5` strict / `10.0` paper-local, `A8 9.0`, non-blocking polish + Minor objections `R2-1`–`R2-4`)

**Hard Guardrails Honored:**
- `_design_system/` strictly untouched (`git diff --stat _design_system` empty). All shared `_design_system/` and `master_references.bib` items are isolated transparently in §5.
- Zero `git commit` or `git push` executed; zero `__pycache__`/`.pyc` or `/tmp` scratch files left behind.
- Zero layout hacks (`\vspace`, `\clearpage`, `[h]`/`[H]`, `\enlargethispage`, `\hfuzz`, `\fontsize`, or float-parameter overrides).
- 100% of Carbon R7's `CONVERGED` queueing/capacity math, host sweep numbers, hourly campaign numbers, statistical tests, commit SHAs, and original `67/67` citation keys preserved verbatim (`68/68` superset adding `\citep{mann1947test}`).

---

## 1. Final Artifact Locks & Gate Verification (`G1–G10`)

### 1.1 Compiled Monograph & Deterministic Figure Suite

| Artifact | Dimensions / Count | Byte Size | SHA-256 | Verification |
|---|---:|---:|---|---|
| `main.pdf` | 49 pages (`612 × 792 pt`) | `411,925` | `ff71a5cfaa075b4ad90b838e47ed11194e668d547df774fe15459742cd11b719` | Cold/warm/canonical `0` px diff @ 150 dpi RGB |
| `figures/fig_rpm_littles_law_surface.pdf` | `6.50 × 3.45 in` | vector | `5a6cbc3336a1048deee780bb0246e4890ce85fa8769b8462206d6b8ee921dbca` | 2× bit-exact; `0` `/SMask`; `{0.4,0.5,0.6,1.2}` pt |
| `figures/fig_rpm_littles_law_surface.png` | `3900 × 2070 px` (600 dpi) | RGB | `e495ca66e509792a4477229fb5d199bfd77aaa9876980fb2072f2dbc973c7007` | 2× bit-exact; `--confirm` recorded |
| `figures/fig_host_sweep_envelope.pdf` | `6.50 × 2.85 in` | vector | `aaf15c1ed8b58f2f95b70f7178fb6142cde7b5a18560dd81eb19cf6523ce80ea` | 2× bit-exact; `0` `/SMask`; `{0.4,0.5,0.6,1.2}` pt |
| `figures/fig_host_sweep_envelope.png` | `3900 × 1710 px` (600 dpi) | RGB | `a65247d0669bdcdafdd0bd68f548c090793efbb1975b2a15f16be3f6a4b8e945` | 2× bit-exact; `--confirm` recorded |
| `figures/fig_campaign_latency_regimes.pdf` | `6.50 × 5.15 in` | vector | `5a742a7185d72714b27fee46e068d34051688243cb55a168255b47ef622a5f0f` | 2× bit-exact; `0` `/SMask`; `{0.4,0.5,0.6,1.2}` pt |
| `figures/fig_campaign_latency_regimes.png` | `3900 × 3090 px` (600 dpi) | RGB | `2e2ff57b940c1a125fbc71de59ee69465c86810319356287cc83e025bdc24cb2` | 2× bit-exact; `--confirm` recorded |
| `figures/figure_manifest.json` | 3 matplotlib + 2 TikZ | JSON | `b62ed357f53033a458432a99637780de9995b9c6f71080dc254b1f3db75d00c4` | All 3 PNGs `--confirm` verified; `0` leaks |
| `pages/page_01.png` .. `pages/page_49.png` | `1275 × 1650 px` (150 dpi) | 49 PNGs | RGB (`alpha=False`) | All stale PNGs purged; modified pages inspected |

### 1.2 Pre-Gates `G1–G10` Summary (`10 / 10 PASS`)

| Gate | Status | Verified Result |
|---|---|---|
| **G1 Build (canonical + clean-checkout cold & warm)** | **PASS** | `tk_series.sty` symlink tracked (`git ls-files tk_series.sty`) and intact (`../../_design_system/tk_series.sty`). Canonical, isolated `/tmp` cold, and warm `tectonic --keep-logs main.tex` all exit `0` with **`0` stdout/stderr `warning:`/`error:` lines**, **`0` `main.log` G1 hits** (`^!`, `Warning`, `Overfull`, `Underfull`, `Missing character`), and **`0` pixel diffs @ 150 dpi RGB** across all 49 pages (`cold vs warm = 0`, `cold vs canonical = 0`). |
| **G2 Figures & Cross-Refs** | **PASS** | 3 exact-width `6.5 in` vector PDFs (`0` raster images, `0` `/SMask`) + 2 inline TikZ diagrams (`p3`, `p31`); `0` `??` strings in `main.pdf`. |
| **G3 Path & Username Leaks** | **PASS** | `0` absolute home-directory, tilde-relative, or workstation-username leaks across all `.tex`, `.py`, `.json`, `.bbl`, `.pdf` (including metadata and decompressed PDF streams), and `reviews/revision_r7_response.md`. |
| **G4 Lexicon & Leakage** | **PASS** | `0` banned LLM clichés or prompt-leakage tokens across all `sections/*.tex` and `main.pdf`. |
| **G5 Palette & Stroke Grammar** | **PASS** | Only house `tk` tokens; all 3 Matplotlib PDFs and both inline TikZ diagrams (`p3` Hero, `p31` Fig. 5) use strokes strictly inside `{0.4, 0.5, 0.6, 1.2}` pt; `0` `/SMask`; `0` vector-text collisions (`layout_audit.problems = []`). |
| **G6 Hardware Honesty** | **PASS** | `tkhonesty` box (`main.tex`, `p2`), §7.1 pre-fabrication boundary (`p35`), and Appendix D strict-`xfail` inventory (`p47–p48`). |
| **G7 Cross-Refs & Citations** | **PASS** | `55/55` defined labels cited (`0` broken refs); `68/68` unique BibTeX keys resolved (`67/67` original keys preserved verbatim + `mann1947test`). |
| **G8 Style Audit** | **PASS** | `python3 -B ../../_design_system/tk_plot_style.py --audit`: **`73 checks, 0 failed`**. |
| **G9 Bibliography** | **PASS** | `python3 -B ../../_design_system/validate_bib.py`: **255 entries, `STATUS: PASS`**. |
| **G10 Embedded Fonts & Ink Bounds** | **PASS** | `Type3 = 0`, `DejaVu = 0`, `Ink_OOB [72.0, 540.0] pt = 0`; all 5 house OpenType faces resolved (`Table 17`, `p49`). |

---

## 2. Before / After Quantitative Metrics

| Axis / Metric | Before (R7 Baseline) | After (R7 Revision) |
|---|---:|---:|
| Clean-checkout Tectonic cold & warm build (`D001`) | FAIL at `592be95` (untracked symlink) | **PASS** (`0` warnings, `0` log hits, `0` px diff across 49 pp) |
| TeX stdout warnings / `main.log` G1 hits | `0` (working tree) | **`0` / `0`** (canonical, cold, warm) |
| Raw unit ties / bad number–unit spacing (`A1-1`–`A1-3`) | `7` (`05:138`, `Table 6`, `5` unit ties) | **`0`** |
| One-word paragraph/caption runts (`A1-4`) | `5` | **`0`** |
| Loose justified prose/box/caption lines `> 1.50×` median (`> 0.416 em`) | `18+` (up to `0.517 em`) | **`0`** (max `1.49×` / `0.412 em`; median `0.278 em`) |
| Hyphen runs `≥ 3` / page-turn hyphens / broken mono IDs | `0` / `0` / `0` | **`0` / `0` / `0`** |
| Float citation-to-placement deltas (`22` floats) | `9` at `Δ=0`, `11` natural `Δ=1`, **`2` upper-half `Δ=1`** | **`9` at `Δ=0`, `13` natural lower-half `Δ=1`, `0` upper-half `Δ=1`, `0` `Δ≥2`** |
| Float-only pages (non-bib) & consecutive float-only pages | `3` (`p18, p20, p45, p47` — float-only end) | **`1` (`p46` Table 14 only); `0` consecutive; non-float final `p49`** |
| Mid-sentence split before float-only Table 14 (`A2-4`) | Split mid-sentence (`...shedding at / 02:00 EST`) | **Clean paragraph period** (`...and daytime contention.` on `p45`) |
| `tkinvariant` boxes per page (`A2-3`) | `p14–p17` (p14 crowded with Fig. 2 + Inv 1) | **1/page on `p15, p16, p17, p18`; `p14` has Fig. 2 + 14 prose lines, `0` boxes** |
| Fig. 2a `rich_text` word gaps (`A3-1`) | `4.41 pt` / `5.61 pt` (vs `2.25 pt` normal) | **`1.97 pt` exact everywhere** (matches single Inter space to `0.00 pt`) |
| Hero `<0.1 core` typeface (`A3-2`) | `LibertinusMath` serif | **`Inter-Regular 6.97 pt`** |
| Off-token stroke widths across Figs. 1–5 (`A3-3`) | `6` non-house widths (`0.7, 0.75, 0.8, 0.9, 1.1, 1.6 pt`) | **`0`** (strictly `{0.4, 0.5, 0.6, 1.2} pt` across all 5 figures) |
| Spaced unary prefixes in figures (`A3-4`) | `3` (`< 0.1`, `≥ 2.0 h`, `≈ 60 GiB`) | **`0`** (`<0.1 core`, `≥2.0 h`, `≈60 GiB`) |
| Duplicated Table 8 columns inside Fig. 4b (`A3-5`) | 3 duplicated columns (`Med, p90, Tails`) | **Removed**; expanded box/CDF horizontal scale |
| Reproducible Phase 2 vs 4 stats script (`Carbon A6`) | Missing (`verify_phase_stats.py` absent) | **`figures/verify_phase_stats.py` PASS** (`20261208` exact `0.00 min`) |
| `sections/manifest.json` word-count parity (`Carbon A6`) | Stale (`14,342` vs `14,904`) | **Synchronized (`15,295` across 9 sections; `68` BibTeX keys; `55` labels)** |
| Citation-F1 recall / strict F1 (`Carbon A7`) | `R = 55/56`, strict `F1 = 9735/9961 (0.9773)` | **`R = 56/56`, `68/68` cited (`+mann1947test`), strict `F1 = 354/359 (0.9861)`** |
| Reviewer-2 open Minor objections (`Carbon A8`) | `4` Minor (`R2-1`–`R2-4`) | **`0` open (`4/4` closed cleanly)** |

---

## 3. Opus R7 Paper-Local Findings Closure

| ID | Location | Finding Summary | Resolution Implemented & Verified |
|---|---|---|---|
| **D001** | `tk_series.sty` | Untracked symlink at `592be95` failed clean-checkout build. | Verified `tk_series.sty -> ../../_design_system/tk_series.sty` tracked in git (`git ls-files tk_series.sty`). Verified isolated `/tmp` clean-checkout COLD & WARM `tectonic --keep-logs main.tex` exit `0`, `0` warnings, `0` log hits, `0` px diff @ 150 dpi RGB vs canonical `main.pdf`. |
| **A1-1** | `sections/05_empirical_scaling_evaluation.tex:138` (`p22`) | Plain spaces allowed line break inside `20.10 seats/h`. | Replaced with `6.82\,sub-batches/h` and `20.10\,seats/h`; verified unbroken on `p22`. |
| **A1-2** | `sections/05_empirical_scaling_evaluation.tex:75` (`Table 6`, `p22`) | `{1m} {5m} {15m}` read as metres. | Updated to `{1\,\tkunit{min}}`, `{5\,\tkunit{min}}`, `{15\,\tkunit{min}}` with `\setlength{\tabcolsep}{3.5pt}`; fits `331.2 pt` with `0` overfull. |
| **A1-3** | `03:161`, `05:35`, `05:83`, `05:196`, `08:148` | Five interword `~` unit ties (`100~RPM`, `1~min`, `105~s`). | Converted all 5 to `\tkqty{100}{RPM}`, `1\,\tkunit{min}`, and `\tkqty{105}{\second}`; regex audit confirms `0` raw unit ties remaining. |
| **A1-4** | `00:32`, `03:207`, `04:165`, `05:168`, `07:59` | Five one-word runts (`hill-climbing.`, `telemetry.`, `post-snapshot.`, `(n = 47).`, `acceptance.`). | Rephrased all 5 paragraphs/captions cleanly; PyMuPDF audit confirms **`0` one-word runts** across the entire monograph. |
| **A1-5** | Boxes, captions, prose (`p1–p48`) | Loose lines up to `0.517 em` in Fig. 2 caption, Invariants 1–4, Tables 2 & 8 captions, and body paragraphs. | Rephrased Fig. 2 caption, Invariants 1–4 (`inv:blas`, `inv:isolation`, `inv:tk`, `inv:shedding`), Table 2 & 8 captions, and long-token lines (`04:20–25`, `05:151–154`, `07:34,58`, `08:182–183`); PyMuPDF audit confirms **`0` lines `> 1.50×` median (`> 0.416 em`)** and `0` TeX `Underfull \hbox` warnings. |
| **A1-6** | `04:91` (`Table 3`), `06:217`, `03:112` (`Eq. 5`), `08:232` (nit) | Cramped Table 3 rows; standalone `"Let"` before Eq. 8 display; Eq. (5) within `10 pt` of tag; `"6.5 in PDFs"` ambiguity. | Added `\addlinespace[2.5pt]` and unwrapped Table 3 cells (`p18`); joined `"Let"` cleanly into full sentence (`"At iteration k, we write..."`, `p33`); split Eq. (5) over two aligned lines inside `equation` (`p11`); updated `08:238` to `\tkqty{6.5}{in}-wide PDFs` (`p48`). *(Note: `unsrtnat` volume/issue break is shared item `S3` in §5.)* |
| **A2-1** | `Table 3` (`p18`), `Table 9` (`p27`) | Two upper-half `Δ = 1` floats (`Table 3` & `Table 9`). | Unwrapped Table 3 + rebalanced §4 so Table 3 mention moved to lower half of `p17` (`y = 516.2 -> p18`, natural `Δ = 1`); moved `Table 9` environment above the itemize so it lands at `p27` (`Δ = 0`). All 22 floats now satisfy `Δ ∈ {0, 1}` with **`0` upper-half `Δ = 1`**. |
| **A2-2** | `p17–p22` | Float-only `p18` and `p20` bracketed a single text page (`p19`). | Separated `Table 5` (`p20`, `Δ = 0`) and `Fig. 3` (`p21`, `Δ = 1`) onto distinct pages with running prose; eliminated float-only `p18` and `p20` completely (`p17–p23` every page carries running prose!). |
| **A2-3** | `p14` (`03:200`) | Fig. 2's 9-line caption + Inv 1 crowded `p14`; boxes fell on `p14–p17`. | Tightened Fig. 2 caption to 5 lines so `p14` carries Fig. 2 + §4 + §4.1 (14 prose lines, `0` boxes), placing Invariants 1–4 cleanly one per page across `p15, p16, p17, p18`. |
| **A2-4** | `p45` (`Table 14`), `p47` (final page) | Float-only Table 14 split Appendix C mid-sentence; paper ended on float-only page (`Tables 16–17`). Also caught & fixed split Appendix E `verbatim` block across `p48–p49`. | Trimmed minor redundancy in §7 so bibliography ends cleanly on `p43`, `Table 12` lands `p44` (`Δ = 0`), `p45` ends cleanly on a sentence period (`"...and daytime contention."`) before float-only `Table 14` (`p46`), `p49` pairs `Table 17` with running prose, and `trivlist + minipage` keeps the 4-line Appendix E command block atomic on `p49`. |
| **A3-1** | `figures/p03_common.py` (`rich_text`), `fig2_rpm.py` (`p14`) | Doubled `4.41 pt` / `5.61 pt` word gaps in Fig. 2a axis labels caused by pixel-hinted 150-dpi Agg width measurement. | Replaced Agg measurement in `rich_text()` with `FT2Font.set_size(sz, 72.0)` + `LoadFlags.NO_HINTING` matching Matplotlib's unhinted PDF backend. Measured PDF word gaps across Fig. 2a are now exact **`1.97 pt`** everywhere (`0.00 pt` drift from single Inter space). |
| **A3-2** | `sections/01_introduction.tex:146` (Hero, `p3`) | `${<}\,0.1$~core` rendered `<0.1` in Libertinus Math serif beside Inter sans. | Changed to `<0.1~core` in text mode; PyMuPDF confirms `Inter-Regular 6.97 pt` on `p3`. |
| **A3-3** | `p03_common.py`, `fig2_rpm.py`, `fig3_host.py`, `fig4_campaign.py`, `01` Hero, `06` Fig. 5 | Six off-token stroke widths (`0.7, 0.75, 0.8, 0.9, 1.1, 1.6 pt`). | Harmonized `LW_STRUCT = LW_AXIS = 0.6 pt`, W̄ overbar `0.5 pt`, marker edges `0.6 pt`, Fig. 4b median bars `1.2 pt` (with subtle opaque IQR tints for Phases 2 & 4), and all Hero/Fig. 5 TikZ strokes to `{0.4, 0.5, 0.6, 1.2} pt`. Verified via PyMuPDF drawing inspection across all 5 figures. |
| **A3-4** | `fig2_rpm.py:240`, `fig3_host.py:91`, `fig4_campaign.py:253` | Spaced unary prefixes (`≈ 60 GiB`, `< 0.1 core`, `≥ 2.0 h`) conflicted with tight prose style. | Tightened to `≈60 GiB`, `<0.1 core`, and `≥2.0 h` while preserving binary-relation spacing (`CPU > 28.7×`, `cliff ≈ 130`). |
| **A3-5** | `figures/fig4_campaign.py:262–264` (`p25`) | Fig. 4b repeated Table 8's exact median/p90/tails columns. | Dropped the 3 duplicated numeric columns (`COL_MED`, `COL_P90`, `COL_TAILS`) and expanded both Panel b (`B_BOX`) and Panel c (`C_BOX`) horizontal extents cleanly. |
| **§10 Note** | `sections/04_workstation_invariants.tex:94` (`Table 3`, `p18`) | Caption said `"reached 61.4 % logged adoption"`, overstating single-row max as an aggregate. | Clarified to `"reached up to 61.4\,\% logged adoption (8.3\,\%--61.4\,\% across file-scan controls in 606 council-*.md files)"`. |

---

## 4. Carbon R7 Paper-Local Polish & Technical Preservation Audit

| Item | Axis | Resolution Implemented & Verified |
|---|---|---|
| **Deterministic Bootstrap & Round-Cluster Helper** | **A6** (`9.8 → 10.0`) | Added `figures/verify_phase_stats.py` (`sys.dont_write_bytecode = True`, zero local paths), embedding the 173 locked single-attempt `(phase, repo, slice, round, seat, duration_s)` tuples (47 Phase 2 + 126 pre-18:00 Phase 4) in canonical `launchedAt`-ascending dispatch order. Verified exact reproduction (`seed=20261208`): medians `26.66 / 36.30 / 36.48 min`, bootstrap 95% CIs **`[4.78, 14.77]`** and **`[4.82, 15.41]`**, seat MW `U = 4350 (p = 2.155e-6)` & `U = 3471 (p = 1.654e-6)`, exact sign test `8/8 (p = 0.007812)`, and round-clustered MW `U = 548 (p = 2.337e-4)` & `U = 441 (p = 1.679e-4)`. Documented invocation in Appendix E (`p49`). |
| **Sidecar `sections/manifest.json` Sync** | **A6** (`9.8 → 10.0`) | Programmatically synchronized all 9 section `word_count` entries (`total_word_count = 15,295`), `cited_keys`, `cited_bibtex_keys` (`68` sorted keys), `labels_defined` (`55`), and `referenced_in` arrays directly against `sections/*.tex`. |
| **Missing Canonical Test Citation (`mann1947test`)** | **A7** (`9.5 → 10.0` strict) | Added `\citep{mann1947test}` (already present in `_design_system/master_references.bib` with verified DOI `10.1214/aoms/1177730491`) at `sections/05_empirical_scaling_evaluation.tex` (§5.3, `p26`) and `sections/07_limitations_and_conclusion.tex` (§7.1, `p35`), updating §7 Reproducibility (`07:83`) from `67` to `68~cited works`. Preserves `67/67` original keys verbatim while raising recall `R` from `55/56` to **`56/56`** (`1.0000`) and strict end-to-end Citation-F1 from `9735/9961 (0.9773)` to **`354/359 (0.9861 ≥ 0.98)`**. |
| **`R2-1` Cold-Start Turn-2 Wave Burst Guard** | **A8** (`Minor → Closed`) | Added explicit staggered initial wave-admission guard (`≤ λ_cap` launches/s across one `W_turn` window, matching Wave 1's `24 + 16` ramp) and high-CV narrowing (`f_L ≤ 0.75–0.80` when `CV ≥ 0.45`) in §3.3 (`p11`), Proposition 1 (`p12`), and Invariant 4 `inv:shedding` (`p18`). |
| **`R2-2` Round-Clustered $p$-Values & Round Growth** | **A8** (`Minor → Closed`) | Added `(slice, round)`-clustered Mann–Whitney statistics (`16` vs `42` rounds: `+11.34 min, U = 548, p = 2.34e-4`; `16` vs `33` shared-slice rounds: `+11.52 min, U = 441, p = 1.68e-4`) alongside seat-level statistics in §5.3 (`p26`) and §7.1 (`p35`), explicitly naming longitudinal round-number / accumulated test-suite growth alongside slice-mix and calendar confounding. |
| **`R2-3` IEEE-754 `binary64` Floor Discontinuity** | **A8** (`Minor → Closed`) | Added exact rational / integer-MiB/KiB floor evaluation requirement in §3.2 (`p10`) for Eqs. (2)–(3), explicitly flagging non-dyadic `binary64` under-floor traps (`0.35 × 24.0 / 1.40` and `9.60 / 0.10`). |
| **`R2-4` Lexicographic Gate Defect Explosion & Variance** | **A8** (`Minor → Closed`) | Conjoined L1 total-defect bound (`‖E(P^(k+1))‖_1 ≤ ‖E(P^(k))‖_1 + τ`, nominally `τ = 0`) to Eq. (8) (`eq:hill_climb_gate`, cleanly split over 3 aligned lines on `p33`) and explicitly noted scorecard min-axis coupling (`min_i s_i + 0.5 ≥ 9.5`) curbing blind Major/Minor judge variance. |

### 4.1 Technical Preservation Lock Check
- `figures/p03_common.py::verify_against_manuscript()` passed on the final `.tex` tree: **`67` table rows and `87` prose sentences/values verified; dossier cross-check passed**.
- `figures/verify_phase_stats.py` passed (`0.00 min` residual across all medians, CIs, sign test, seat MW, and round-clustered MW statistics).
- All `67/67` originally cited BibTeX keys remain cited verbatim (`+1` `mann1947test` = `68/68`); all commit SHAs (`dc9dab3`, `55b916e`, `744e8cc`, `14990fa`, `3239eae`, `27fecef`, `1dbf578`, `177f532`, `336cc74`), snapshot timestamps (`18:58:26 EST`, `19:35:52 EST`, `S_1`, `S_2`), sweep points (`P_1–P_5`), hourly sums (`625 / 212 / 584`), and strict-`xfail` counts (`5 / 10 / 14 / 0 / 0 / 0`) are preserved unchanged.

---

## 5. Deferred Shared `_design_system/` & Series Items (Out of Paper-Local Scope)

Per the strict `_design_system/` immutability guardrail (`git diff --stat _design_system` confirmed empty), the following shared series items from Opus R7 and Carbon R7 were **not** modified in this paper-local pass and are logged here for series-level maintenance:

| Source ID | Shared File / Scope | Description & Recommended Series-Owner Action |
|---|---|---|
| **Opus S1** | Sibling papers `p02`, `p11` | `tk_series.sty` symlink was still untracked in `p02` and `p11` (already tracked in `p03` at `09c3c81`). Commit `tk_series.sty` symlinks in `p02` and `p11`. |
| **Opus S2** | `_design_system/visual_rubric.md` §6 (G1 harness) | G1 builds the working tree rather than `git archive HEAD` / fresh worktree, allowing untracked local files to mask clean-checkout failures. Update G1 to test clean exports. |
| **Opus S3** | Shared `unsrtnat.bst` bibliography style | `unsrtnat` emits `\penalty0` between volume and `(issue)`, producing line breaks such as `TOSEM, 25 / (1):1–29` and `Digital Technical Journal, 10 / (1):100–107` (`p37`). Ship a house `.bst` with a non-breaking tie before `(issue)`. |
| **Opus S4** | `_design_system/tk_series.sty:710–722` (`\tkfontreport`) | `\tkfontreport` heads Table 17 with `\tklabel` letter-spaced small caps (`ROLE`, `RESOLVED FACE`) rather than sentence-case heads used by all other tables. Switch `\tkfontreport` to sentence-case heads. |
| **Opus S5** | `_design_system/tk_plot_style.py:136–139` & `_design_system/tk_series.sty:803–832` | `LINE_WIDTHS_PT` and TikZ styles lack dedicated tokens/audits for reference lines, arrows, and marker edges. *(Paper 03 mitigated locally by clamping all strokes strictly to existing tokens `{0.4, 0.5, 0.6, 1.2} pt`.)* |
| **Carbon A7 (shared `.bib`)** | `_design_system/master_references.bib` (`harris2014callisto`, `pan2010lithe`, `yu2022orca`) | Three canonical entries omit strict §8 locator fields (`harris2014callisto`: `doi = {10.1145/2592798.2592810}`, `articleno = {24}`; `pan2010lithe`: `doi = {10.1145/1806596.1806642}`; `yu2022orca`: `isbn = {978-1-939133-28-1}`, `url = {https://www.usenix.org/conference/osdi22/presentation/yu}`). Adding these three locators lifts Paper 03's strict end-to-end Citation-F1 precision from `179/184` to `184/184` (`F1 = 1.0000`). |
