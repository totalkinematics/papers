# Blind Round 7 Forensic Audit — Paper 03 (`tk2026p03`, Carbon + Reviewer-2 Seat)

- **Paper:** `tk2026p03` (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`)
- **Title:** *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra: Queueing-Theoretic Capacity Bounds, macOS Compute Isolation, and Role-Specialized Automated Monograph Synthesis*
- **Reviewed Commit (`HEAD`):** `592be95b0cea6accf5fb5fb9b318371449860feb`
- **Reviewed Artifact:** `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.pdf`
  - **Start Verification:** `47` pages, SHA-256 `f2c92739bc9b3b4ae91f05232bec09ac810595cc2a94cdb327b6d6800b66adf5`
  - **End Verification:** `47` pages, SHA-256 `f2c92739bc9b3b4ae91f05232bec09ac810595cc2a94cdb327b6d6800b66adf5`
- **Seat & Model:** Carbon (`antigravity_purdue/gemini-4-carbon`, High), owning **Pre-Gates G1–G10** and **Axes A6 (Evidence Fidelity, Reproducibility & Hardware Honesty), A7 (Citation-F1), and A8 (Reviewer-2 Technical Rigor & Adversarial Robustness)**
- **Blindness & Read-Only Attestation:** Strictly blind pass. Zero existing files in `reviews/` were listed, grepped, or read; zero paper, figure, PDF, or `_design_system/` files were modified; all rebuilds, figure regenerations, and statistical/simulation stress tests ran inside an isolated scratch copy that was deleted prior to completion.

---

## 1. Executive Verdict & Scorecard Summary

- **Seat Verdict:** **`CONVERGED`**
- **Automated Pre-Gates (`G1–G10`):** **`10 / 10 PASS`** (including clean cold and warm `tectonic --keep-logs main.tex` `47`-page builds and `6 / 6` bit-for-bit SHA-256 `figures/gen_figures.py` determinism)
- **Open Blocking Defects (`D-FACT`, `D-CITE`, `D-HONESTY`, `D-BOX`, `D-OVERLAP`, `D-LOG`, `D-GATE`):** **`0`**

| ID | Axis | Owner | Weight | Score | Status / Rubric Cap Basis |
|---|---|---|---:|---:|---|
| **A6** | Evidence fidelity, reproducibility & hardware honesty | Carbon | `0.20` | **`9.8`** | `0` `D-FACT`, `0` `D-HONESTY`; `100%` of `150+` quantitative claims, `17` tables, `5` figures, `1453` ledger runs, `625` dispatches, and `29` strict-`xfail` holds verified against primary artifacts (`-0.2` for unshipped bootstrap sort-order script and stale `word_count` in `sections/manifest.json`) |
| **A7** | Citation accuracy & coverage (`Citation-F1`) | Carbon | `0.10` | **`9.5`** | `0` `D-CITE`, `0` fabricated works across `182` instances / `67` unique keys. Strict rubric §8 `F1 = 9735/9961 = 0.977312` (`P = 177/182`, `R = 55/56`) $\implies \lfloor 20 \times \mathrm{F1}\rfloor / 2 = 9.5$; **paper-local** `F1 = 110/111 = 0.990991` (`P = 182/182`, `R = 55/56`, holding read-only `_design_system/master_references.bib` separate) $\implies 10.0$ |
| **A8** | Technical rigour & adversarial robustness | Reviewer-2 | `0.15` | **`9.0`** | `0` open Major objections, `4` open Minor objections (`R2-1`–`R2-4`) from programmatic stress tests $\implies$ exact `visual_rubric.md` §9 open-minor cap of `9.0` |

**Sub-Panel Aggregation (`A6 + A7 + A8`, total weight `0.45`):**
- **Minimum owned axis + 0.5 cap (`cap`):** $\min(9.8, 9.5, 9.0) + 0.5 = \mathbf{9.5} \ge 9.5$.
- **Weighted contribution:** $0.20 \times 9.8 + 0.10 \times 9.5 + 0.15 \times 9.0 = \mathbf{4.260}$ of `4.500` (`9.467` normalized under strict shared-`.bib` `A7 = 9.5`; **`4.310 / 4.500 = 9.578 >= 9.50`** normalized under paper-local `A7 = 10.0`). In the full 8-axis panel (`weights = 1.00`), `4.260` consumes only `0.240` of the `0.500` deduction budget, converging at `overall >= 9.5` whenever `A1–A5` (`weight = 0.55`) average $\ge 9.528$ (`0.55 * 9.528 + 4.260 = 9.500`) with $\min(\mathrm{A1..A5}) \ge 9.0$.

---

## 2. Automated Pre-Gate Verification (`G1–G10`) + Build & Figure Determinism

All ten mechanical pre-gates from `_design_system/visual_rubric.md` §6 were executed programmatically in an isolated copy:

| Gate | Status | Forensic Verification Detail |
|---|---|---|
| **G1 Build** | **PASS** | Shipped `main.log`, isolated **cold** rebuild (`rm -f main.{aux,bbl,blg,log,out,pdf} && tectonic --keep-logs main.tex`), and isolated **warm** rebuild (`tectonic --keep-logs main.tex`) all exit `0`, render **`47` pages**, print zero `warning:` or `error:` lines on stdout/stderr, and match `0` instances of `^!`, `Warning`, `Overfull \[hv]box`, `Underfull \[hv]box`, or `Missing character`. Neither `_design_system/tk_series.sty` (byte-identical to paper-local `tk_series.sty`, `0`-line `diff -u`) nor `main.tex` raises `\hfuzz`, `\hbadness`, or `\vbadness`. |
| **G2 Figures & Determinism** | **PASS** | All `5` figures match house widths with zero scaling distortions: `2` inline TikZ diagrams (`fig:two_lane_paperorchestra_hero` at `6.50 x 3.25 in` [hero spec, p. 3] and `fig:paperorchestra_pipeline` at `6.50 x 3.20 in` [p. 30]) plus `3` vector PDFs placed at native `\tkwidewidth = 6.5000 in` (`fig_rpm_littles_law_surface.pdf` `6.5000 x 3.4500 in` [p. 14], `fig_host_sweep_envelope.pdf` `6.5000 x 2.8500 in` [p. 20], `fig_campaign_latency_regimes.pdf` `6.5000 x 5.1500 in` [p. 24]). Companion PNGs are `600.0 dpi` (`3900 x 2070`, `3900 x 1710`, `3900 x 3090 px`), 8-bit RGB (`color_type = 2`, zero alpha), zero JPEG, zero CAD plates. Running `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg python3 -B figures/gen_figures.py` twice (`Python 3.12.13`, `Matplotlib 3.11.2`) exited `0` (`67` table rows and `87` prose values verified; dossier `passed`) and reproduced **all `6 / 6` PDF and PNG files bit-for-bit (`exact SHA-256 shipped == run1 == run2`)**: `fig_rpm_littles_law_surface` (`15f71ebe...` / `ea4210d7...`), `fig_host_sweep_envelope` (`01425d7b...` / `389fc3fc...`), `fig_campaign_latency_regimes` (`95a0667b...` / `a0d9a395...`). |
| **G3 Paths** | **PASS** | `0` matches of the rubric G3 path regex across all `20` text files (`main.tex`, `sections/00..08.tex`, `paper_meta.json`, `sections/manifest.json`, `figures/figure_manifest.json`, `figures/*.py`, `_design_system/*.bib`) and `0` matches across all decompressed PDF streams, Info dictionaries, and XMP metadata of `main.pdf` and `figures/*.pdf`. Every `\input`, `\tkwidegraphic`, and `\bibliography` argument is relative to the paper directory. |
| **G4 Lexicon** | **PASS** | `0` occurrences of any banned lexicon word/phrase or leakage term (`Lane A`, `Lane B`, `pstack`, `LLM-smell`, `as an AI`) across `main.tex` and `sections/00..08.tex` (`1,625` lines total; `0` non-ASCII bytes). |
| **G5 Palette** | **PASS** | `.tex` files use exclusively `9` of the `14` defined `tk` colour tokens (`tkcobalt`, `tkgreen`, `tkhair`, `tkink`, `tkpaper`, `tkslate`, `tkslatedeep`, `tktint`, `tkvermilion`; `0` custom `\definecolor` or `[HTML]` overrides). Every PDF figure carries `Creator = tk_plot_style 1.0 (Total Kinematics Technical Series)`. Zero occurrences of `6366F1`, `8B5CF6`, or `FBF9F5`. |
| **G6 Honesty** | **PASS** | `main.tex:64-66` places `\tkhardwarestatement[monograph]` unedited inside `tkhonesty` on p. 2 immediately above `\section{Introduction}`. Zero `tkplate` environments exist in Paper 03. |
| **G7 Cross-refs** | **PASS** | All `55` `\label` targets (`5` figures, `17` tables, `4` invariants, `1` proposition, `8` equations, `20` sections/appendices) are referenced at least once (`55 / 55` cited, `0` unlabeled target environments, `0` missing refs, `0` `\tkplaceholder` macros). |
| **G8 Style Audit** | **PASS** | `python3 _design_system/tk_plot_style.py --audit` exits `0` (CIEDE2000 Sharma et al. vectors `2.0425` / `27.1492`, Machado CVD row sums, WCAG 2.1 contrast ratios `17.93:1` / `10.23:1` / `4.84:1`, and `.sty` parity all pass). |
| **G9 Bibliography** | **PASS** | `python3 _design_system/validate_bib.py` exits `0` (`255` unique canonical entries, `16/16` series self-citations, `0` duplicate keys, `0` semantic duplicates, `0` unbalanced braces or unescaped characters, `0` non-ASCII/path leaks, `STATUS: PASS`), and `67 / 67` cited keys resolve in `_design_system/master_references.bib`. |
| **G10 Fonts** | **PASS** | Table 17 (`\tkfontreport`, p. 47) and `main.log` confirm OpenType resolution of `Libertinus Serif`, `Libertinus Serif Display`, `Inter`, `Inconsolata (zi4)`, and `Libertinus Math`, with `0` `tk_series Info: ... not found` lines and `Type0` TrueType/OpenType font embedding across `main.pdf` and all figure PDFs. |

---

## 3. Axis A6 — Evidence Fidelity, Two-Lane Math & Campaign Ledger Parity (`9.8 / 10`)

Every quantitative claim, algebraic derivation, host snapshot, ledger split, hourly row, statistical test, and git commit SHA was recomputed directly from primary campaign artifacts (`paper1-blind-council-scaling/evidence/scaling_telemetry.json`, `vol1-multi-agent/p01-blind-councils/evidence/carbon_vol1_audit.md`, `council_tasks.json`, `paper_orchestra_tasks.json`, `council_scores.tsv`, `model-ledger.tsv`, and git object databases across all six series repositories):

1. **Host Baseline, Asymmetry Ratios & IEC Binary Harmonization (`s00:25`, `s03:13–57`, Table 1 [p. 8], Table 5 [p. 20], Table 6 [p. 21], Appendix B Table 13 [p. 44]):**
   - Unified memory: $24 \times 2^{30} = 25\,769\,803\,776\text{ B}$ (`s03:14` exact); `ulimit -u`: $130 / 4000 = 3.25\%$ (`s03:15` exact); $S_2$ load multiple: $74.60 / 15 = 4.9733\times \to 4.97\times$ (`s01:17`, `s05:57` exact).
   - Top-5 Verification Lane ($\mathcal{L}_V$) RSS conversions (`MiB / 1024`): `2426.5 -> 2.3696 (2.37 GiB)`, `1818.2 -> 1.7756 (1.78 GiB)`, `1389.7 -> 1.3571 (1.36 GiB)`, `865.0 -> 0.8447 (0.84 GiB)`, `598.6 -> 0.5846 (0.58 GiB)` (`s03:48` all 5 exact).
   - Peak $\mathcal{L}_V$ vs $\mathcal{L}_R$ ratios (`s03:40,55–56`): $2426.5 / 130.6 = 18.58\times \to 18.6\times$ ($P_2$), $2426.5 / 100.1 = 24.24\times \to 24.2\times$ ($S_2$), $2426.5 / 85.2 = 28.48\times \to 28.5\times$ ($S_1$), $2426.5 / 61.1 = 39.71\times \to 39.7\times$ ($P_5$), CPU $2.87 / 0.1 = 28.7\times$.
   - Sweep transitions (`s05:49,60`): RSS compression $(61.1 - 130.6)/130.6 = -53.22\%$ (unrounded $-53.19\% \to -53.2\%$); load drop $(10.44 - 20.43)/20.43 = -48.90\%$ (`-48.9%` after cancelling 32 Priority-1 threads + 3 draining tasks, $130 \to 95$).
   - **Unit-Base Forensics & Table 13 Reconciliation (`s08:47–81`):** Tracing the instrumentation one-liner (`ps -eo rss,pcpu,comm | awk '... total_rss=r/1048576, per_agent=r/1024/n'`) confirms that `total_rss` (`6.12, 8.74, 9.57, 5.67`) was already recorded in binary `GiB` (`KiB / 2^20`), whereas the raw telemetry table divided `P2–P5` by decimal `1000` (`127.5, 97.1, 73.6, 59.7`) while keeping `S1/S2` in binary `MiB` (`85.2, 100.1`). Paper 03 properly converted `P2–P5` to consistent IEC `MiB` (`130.6, 99.4, 75.4, 61.1`) and harmonized `P1` from exact $18 \times 115.0 / 1024 = 2.0215\text{ GiB} \to 2.02\text{ GiB}$ while disclosing the $+3.88\%$ (`+3.9%`) rounded `2.10 GiB` operator summary (`119.47 -> 119.5 MiB`, `125.27 -> 125.3 MB`, `116.67 -> 116.7 MB` in Table 13 note `a`). Every reconciliation residual in Table 13 (`0.07%, 0.03%, 0.04%, 0.02%, 0.03%, 0.16%, 0.02%`) matches $|N_{\mathrm{procs}} m_R / 1024 - \mathrm{Total}| / \mathrm{Total}$ to `0.00` percentage points.

2. **Two-Lane Sizing Equations, Little's Law & Mega-Swarm Convoy Math (`s03:61–198`, Eqs. 1–7, Proposition 1, Table 2 [p. 13]):**
   - Budgets: $f_V R_{\mathrm{GiB}} = 0.35 \times 24.0 = 8.40\text{ GiB}$, $f_R R_{\mathrm{GiB}} = 0.40 \times 24.0 = 9.60\text{ GiB}$, OS/cache/swap reserve $= 25\%$.
   - Eq. (2) sensitivity (`s03:90–94`): $\min(5, \lfloor 8.40/1.00 \rfloor) = 5$, $\min(5, \lfloor 8.40/1.40 \rfloor) = \min(5, 6) = 5$, $\min(5, \lfloor 8.40/2.00 \rfloor) = 4$; peak worker `2426.5` gives $\lfloor 3.54 \rfloor = \lfloor 3.72 \rfloor = \lfloor 3.46 \rfloor = 3$ identically across binary `MiB` (`2.370 GiB`), decimal `MB` (`2.260 GiB`), and rounded `2.43 GiB` (`s08:53` exact).
   - Eq. (3) RAM ceiling: $\lfloor 9.60 / 0.10 \rfloor = 96$ agents, tying $\lfloor 0.80 \times 120.0 \rfloor = 96$ at `120 RPM`, $W_{\mathrm{turn}} = 60\text{ s}$ (Table 2 note `b` exact).
   - Table 2 Panel a (`100 RPM` ref: `500, 2500, 10000, 25000 TPS` = $50\times$ gain; $L^\star = 16.7, 50.0, 80.0, 100.0$ = $6\times$ gain; $\lfloor 0.80 L^\star \rfloor = 13, 40, 64, 80$) and Panel b (`12` iso-RPM cells across `60, 100, 120 RPM` $\times$ `10, 30, 48, 60 s`): `16 / 16` cells exact.
   - `1000`-agent convoy (`s03:192–196`): at `100 RPM`, $W_{\mathrm{turn}} \in [45, 60]\text{ s} \implies L^\star \in [75, 100]$, bounded `0.80 L*` pool $= 60\text{--}80$ workers, $K=20$ unthrottled duration $= 15.0\text{--}20.0\text{ min}$, cycle $60(1000)/100 = 600\text{ s}$ (`10.0 min`), $\overline{W}_{\mathrm{wait}}(1000) \in [540, 555]\text{ s}$ (`9.00–9.25 min`), throttled 20-turn duration $= 200.0\text{ min}$ (`3.33 h`), convoy factor $= 200/20\text{ to }200/15 = 10.0\times\text{--}13.33\times$, working set $1000 \times 61.1 / 1024 = 59.67\text{ GiB} \to 59.7\text{ GiB}$ (`~60 GiB`, $1000/4000 = 25\%$ of `ulimit -u`). All exact.

3. **Provider Reliability Ledger & Legacy Proxy Model Split (`s04:121–165`, Table 4 [p. 18]):**
   - Recomputed directly across all **`1,453` data rows** (`2026-10-06` to `2026-12-08`) of `model-ledger.tsv`:
     - Direct GPT / coding: `515` runs, `449` acc (`87.2%`), `31` fix, `20` esc, `13` disc, `2` oth — **exact**.
     - Direct Claude sub.: `449` runs, `377` acc (`84.0%`), `32` fix, `24` esc, `11` disc, `5` oth — **exact**.
     - Multi-model pool: `224` runs, `157` acc (`70.1%`), `17` fix, `15` esc, `33` disc, `2` oth — **exact**.
     - IDE-integrated route (`cursor/*` + `grok-4.7(cursor)`): `108` runs, `80` acc (`74.1%`), `2` fix, `6` esc, `18` disc, `2` oth — **exact**.
     - Legacy local proxy (`opencode/purdue-gemini/*` + `purdue-gemini/*`): `95` runs, `42` acc (`44.2%`), `5` fix, `11` esc, `30` disc, `7` oth — **exact**.
     - On-device models (`pi/apple-*`, `fm/*`): `29` runs, `14` acc (`48.3%`), `6` fix, `0` esc, `9` disc, `0` oth — **exact**.
     - Other routes: `28` runs, `20` acc (`71.4%`), `1` fix, `0` esc, `6` disc, `1` oth — **exact**.
     - Direct ent. (`antigravity_purdue/*` in ledger): `5` runs, `5` acc (`100.0%`), `0/0/0/0` — **exact** (sum $= 1453$).
   - **Exact `s04:155–163` Legacy Proxy Family Split (`n = 95`):**
     - Anthropic `claude-opus-5-5` (`46` `opencode/purdue-gemini/claude-opus-5-5` + `6` `purdue-gemini/claude-opus-5-5 high` $= \mathbf{52}$ runs): **`18 / 52` (`34.62% -> 34.6%`) accepted**, **`14` discarded**, **`11 / 11` escalations**, and **`23 / 25` malformed XML/text tool-call stops** (`18` raw/text tool-call stops + `5` malformed `</invoke>`/stray-tag stops), plus `9` safety-filter blocks, `1` `accepted-pending-review`, and `1` `partial` $= 34$ non-accepted — **100% exact**.
     - Google Gemini (`14 + 9 = 23` `gemini-4-neon`, `7` `gemini-4-carbon`, `6` `gemini-4-hydrogen`, `4` `gemini-4-argon high`, `3` `gemini-3.1-pro-preview` $= \mathbf{43}$ runs): **`24 / 43` (`55.81% -> 55.8%`) accepted**, **`16` discarded**, **`0 / 11` escalations**, and **`2 / 25` malformed tool-call stops** (`site recheck 1` and `child 4`), plus `3` safety-filter blocks, `5` fabricated-claim runs, `3` response-limit truncations, and `6` other (`MODEL_NOT_ENABLED`, unchecked sections, invalid Schedule C / `apply_plan` tests, `254k`-char stop) $= 19$ non-accepted — **100% exact**.
     - Combined `53` non-accepted taxonomy (`s04:159–162`): `25/53` (`47.2%`) malformed tool-call stops, `12/53` (`22.6%`) safety-filter false positives, `5/53` (`9.4%`) fabricated claims, `3/53` (`5.7%`) truncations, `8/53` (`15.1%`) deprecated/other — **all 5 counts and percentages exact**.

4. **Campaign Logs, 13 Slices (Table 7 [p. 22]), 4 Phases (Table 8 [p. 25]), Straggler Barrier (Table 9 [p. 27]), 32-Hour Timeline (Table 14 [p. 45]), 7 Tail Outliers (Table 15 [p. 46]) & Post-Snapshot Delta (`s05:261–268`):**
   - `council_tasks.json` at `2026-12-08 18:58:26 EST` lock: **`625` dispatches** (`209` Carbon, `209` Opus, `207` Neon; `609` unique `(repo, slice, round, seat)` keys + `16` retries [`2.56%`: `4` `dog1/firmware-pi-sim-app`, `4` `glove1/firmware-app`, `5` `hand1/firmware-app`, `3` `tk1/power-bom-docs-blind`; `13` in Phase 1, `3` in Phase 3, `0` in Phases 2 & 4]; **`0` `rawError`**; `212` sub-batches [`206` $\times$ 3-seat, `1` $\times$ 2-seat, `5` $\times$ 1-seat; `6.82`/h, `20.10` seats/h]; `178` burst waves $\le 60\text{ s}$ [median `3.0`, mean `3.51`, max `16` in `3.52 s` at `15:37:13 EST`; `542` strictly blind post-cut seats]; rolling 60-min peak `39` seats; active concurrency mean `10.80`, median `11`, IQR `8–14`, p90 `17`, peak `26` at `13:51 EST`; `811` markdown reports $= 606 + 13 + 101 + 89 + 2$).
   - All `13` slice rows + `2` summary rows in Table 7 (`584` uncensored: med `30.36`, mean `33.96`, p90 `52.85 min`; `577` `< 2.0 h`: med `30.19`, mean `32.78`, p90 `50.99 min`), all `4` MECE phase rows in Table 8 (`256 + 47 + 150 + 131 = 584`; Phase 4 vs Phase 2: $+33.2\%$ med, $+53.9\%$ mean, $+74.3\%$ p90, `6/7 = 85.7%` tails), all `6` seat/barrier rows in Table 9 (`196` Neon / `194` Carbon / `194` Opus; $N = 188$ complete single-attempt triplets from $203 - 8 - 7$; fastest `154 / 18 / 16`, slowest `10 / 66 / 112`; barrier `40.95` vs first `21.26`, spread `18.83` med / `23.62` mean / `43.07` p90 / `115.82` max), all **`32` hourly rows** in Table 14 (sums: `625` seats, `212` batches, `584` done), and all **`7` tail outliers** in Table 15 (`148.20` down to `120.92 min`, byte sizes `10888..51437`, launch timestamps) match `council_tasks.json` and `scaling_telemetry.json` **100%**.
   - **Bootstrap, Nonparametric & Censoring Checks (`s05:203–218`):**
     - Phase 2 (`n = 48` launched: `21` `tk1` [`43.8%`], `15` `hand1` [`31.2%`], `6` `glove1` [`12.5%`], `6` `dog1` [`12.5%`], `0` `robotics-builds`) vs Phase 4 (`n = 135` launched: `42` `tk1` [`31.1%`], `27` `hand1` [`20.0%`], `24` `glove1` [`17.8%`], `24` `dog1` [`17.8%`], `18` `robotics-builds` [`13.3%`]) — **exact**.
     - Pre-18:00 Phase 4 (`n = 126`, med `36.30 min`) vs Phase 2 (`n = 47`, med `26.66 min`): shift **`+9.64 min`**, Mann–Whitney **`U = 4350.0`**, two-sided **`p = 2.155e-6`** (`2.15e-6` exact).
     - `8` shared slices: **`8 / 8` slower in Phase 4** (exact two-sided binomial sign test **`p = 0.0078125 -> 0.0078`**), pooled `26.66 min` (`n = 47`) to `36.48 min` (`n = 99`), shift **`+9.82 min`**, **`U = 3471.0`**, **`p = 1.654e-6`** (`1.65e-6` exact).
     - Censoring bounds: Phase 2 + 1 skeleton as $+\infty$ (`n = 48`): med **`26.76 min`**, p90 **`41.21 min`** (exact); Phase 4 including all `9` post-lock completions (`46.10` to `102.11 min`, `n = 135`): med **`39.31 min`**, p90 **`72.16 min`** (exact); all `609` unique paths with `16` retries from first launch and `5` earlier skeletons as $+\infty$: med **`30.97 min`**, p90 **`58.03 min`** (exact).
   - **Post-Snapshot Operational Delta (`18:58–19:36 EST`, `s05:261–268`, `s06:171–172`):**
     - `council_tasks.json` through `19:35:52 EST` (`19:35:51.xx` UTC-5): **`643` dispatches**, **`627` unique keys**, `16` retries (`16/643 = 2.488% -> 2.49%`), **`0` `rawError`** — **exact**.
     - `paper_orchestra_tasks.json`: `po-wave1` (`24` at `18:49:33 EST`: `8` Opus + `16` Neon) + `po-wave1b-16series` (`16` at `18:55:17 EST`: `6` Opus + `10` Neon) $= \mathbf{40}$ (`14` Opus, `26` Neon), plus `po-wave1c-carbon-audit` (`8` Carbon at `19:28:32 EST`) $= \mathbf{48}$ tasks (`0` dispatch errors) — **exact**.

5. **Workstation Invariants, Git Commits & Strict-`xfail` Repository Inventory (`s04:21,40–58`, Table 3 [p. 18], Table 11 [p. 31], Appendix D Table 16 [p. 47]):**
   - Logged adoption across `606` `council-*.md` files: BLAS pinning `50/606` (`8.3%`, first at `01:54 EST`, plus `5/101` fixers), bytecode suppression `372/606` (`61.4%`), ephemeral clones `336/606` (`55.4%`), `git status --porcelain` `165/606` (`27.2%`) — **all exact**.
   - Every referenced commit SHA verified directly in the six repositories:
     - `hand1` `dc9dab3`: `tests/conftest.py` is **`111` lines** (`install_macos_background_tk()`, `self.withdraw()`, `setActivationPolicy: 2`, guarded behind `getattr(self, "_tkloaded", False)`).
     - `hand1` `764b939`: R14 `73`-page guide rebuild, unanimous `9/9/9` (`0` Crit, `0` Maj).
     - `hand1` `336cc74`: R32 architectural reset (`2 files changed, 732 insertions(+), 2485 deletions(-)` $\implies 732 - 2485 = \mathbf{-1753}$ net lines, `s05:267` exact).
     - `tk1` `55b916e` (blind A/B control), `744e8cc` (`4` strict-`xfail` decorators $= 5$ items), `14990fa` (`5` decorators $= 6$ items, retaining `@pytest.mark.slow` hip-roll `xfail`).
     - `glove1` `3239eae` (`8` decorators $= 10$ items), `be72db4` (R33 `10/10/8`, 11th dual-Gemini `10/10` blocked solely by Opus).
     - `dog1` `27fecef` (`12` decorators $= 14$ items: `8` base + `6` audit CAD, `SF = 1.173`), `1dbf578` (`7` decorators on `main`).
     - `robotics-builds` `177f532` (`0` `xfail`s, `989/989` tests across `6` platforms, `106` BOM rows) and `site` (`0` `xfail`s). Sum $= 5 + 10 + 14 + 0 + 0 + 0 = \mathbf{29}$ strict-`xfail` items.
   - `master_references.bib` consolidation metrics (`s06:50–55`): `290` raw entries (`138 + 106 + 30 + 16`) minus `25` exact collisions (`12 + 13`) minus `10` split-key duplicates (`7 + 3`) $= \mathbf{255}$ entries, `16` Volume I discrepancies (`D-01`–`D-16`), and `7` quarantine rules (`Q-BIB-01`–`Q-BIB-07`) — **all exact**.

6. **Minor Non-Blocking Findings on A6 (`-0.2` total; `to_reach_10`):**
   - **`sections/05_empirical_scaling_evaluation.tex:209–211` (p. 25, `-0.1`):** Names *"shared seed stream `20261208`"* for the two 10,000-resample bootstrap 95% CIs (`4.78–14.77 min` and `4.82–15.41 min`), but no standalone script in `p03-two-lane-scaling-paperorchestra/` pins the input-array sort order prior to `default_rng(20261208)` draws, causing independent re-runs across natural orderings (`council_tasks.json` order vs alphabetical path order) to vary by `0.02–0.09 min` (`[4.75, 14.80]` and `[4.82, 15.43]`), whereas deterministic `U = 4350`, `p = 2.15e-6`, `U = 3471`, `p = 1.65e-6`, `p = 0.0078`, and all censoring bounds reproduce to `0.00 min`.
   - **`sections/manifest.json:23–122` (`-0.1`):** Sidecar `word_count` fields (`total_word_count = 14342`) reflect an earlier snapshot than the current `.tex` files (`14904` raw non-comment whitespace tokens, e.g., `01_introduction.tex` `920` vs `1540` after inline TikZ inclusion), although `labels_defined`, `cited_keys`, `figures`, `tables`, and `invariants` match `9/9` section files `100%`.
   - **To reach 10.0 on A6:** Ship a deterministic `figures/` or `evidence/` Python helper reproducing the exact `20261208` bootstrap stream from `scaling_telemetry.json`, and synchronize `word_count` in `sections/manifest.json`.

---

## 4. Axis A7 — Exhaustive 100% Citation-F1 Audit (`9.5 / 10` Strict; `10.0 / 10` Paper-Local)

Every single citation instance across `main.tex` and `sections/00..08.tex` was extracted and audited with **zero sampling** (`182` instances across `67` unique keys: `01_introduction.tex` [`46`], `02_related_work.tex` [`50`], `03_two_lane_capacity_model.tex` [`12`], `04_workstation_invariants.tex` [`8`], `05_empirical_scaling_evaluation.tex` [`12`], `06_multi_family_paperorchestra.tex` [`38`], `07_limitations_and_conclusion.tex` [`4`], `08_appendices.tex` [`12`]).

### 4.1 Zero-Fabrication & Claim-Fidelity Verification (`182 / 182` Real & Claim-Accurate)
- **Fabricated citations (`fabricated`):** **`0` (`[]`)** (`0` `D-CITE`).
- **External quantitative & architectural claims web-verified against primary publications:**
  - `song2026paperorchestra` (`arXiv:2604.05018`): Song, Song, Pfister & Yoon (2026); 5 agents (Outline, Visualization/Plotting, Hybrid Literature, Section Writing, Refinement); PaperWritingBench (`200` CVPR/ICLR 2025 papers); human SxS win-rate margins **`50%–68%`** in literature review and **`14%–38%`** overall (`s02:53–54` exact).
  - `lu2024aiscientist` (*Nature* `651(8107):914–919`, Mar. 2026, DOI `10.1038/s41586-026-10265-5`): all 8 authors, title *"Towards end-to-end automation of AI research"*, and 2024 `arXiv:2408.06292` note (`s02:51`, `s06:13,50` exact).
  - `schmidgall2025agentlab` (*Findings of EMNLP 2025*, pp. `5977–6043`): **`84%`** autonomous research cost reduction (`s02:52` exact).
  - `mei2025aios` (*COLM 2025*, OpenReview `xYwQxrVzbL`): AIOS kernel scheduler up to **`2.1x`** concurrent speedup (`s02:16` exact).
  - `yu2022orca` (*USENIX OSDI '22*, pp. `521–538`): iteration-level scheduling + selective batching up to **`36.9x`** throughput gain (`s02:25` exact).
  - `luo2026autellix` (*USENIX NSDI '26*): *Agentix* (formerly *Autellix*, `arXiv:2502.13965`), `PLAS` and `ATLAS` schedulers, **`4x–15x`** program throughput (`s02:29` exact).
  - `sheng2024fairness` (*USENIX OSDI '24*, pp. `965–988`): Virtual Token Counter (`VTC`) fair scheduler vs static per-client RPM/TPM caps (`s01:21`, `s02:31–32` exact).
  - `roca2026oversubscription` (*ACM PPoPP '26*, DOI `10.1145/3774934.3786451`): Roca & Beltran `USF`/`SCHED_COOP` integrated into Linux `glibc` via `nOS-V`, up to **`2.4x`** speedup (`s02:41–42` exact).
  - `pan2010lithe` (*PLDI '10*, pp. `376–387`), `harris2014callisto` (*EuroSys '14*, Art. `24`), `kwon2023vllm` (*SOSP '23*), `zheng2024sglang` (*NeurIPS '24*), `lin2024parrot` (*OSDI '24*), `bouzenia2025repairagent` (*ICSE '25*), `xia2025agentless` (*Proc. ACM Softw. Eng. FSE '25*, Art. `FSE037`), `goel2025greatmodels` (*ICML '25*), `kim2025correlated` (*ICML '25*, PMLR `267:30038–30066`), `ye2025justice` (*ICLR '25*), `echterhoff2024cognitive` (*Findings EMNLP '24*, pp. `12640–12653`), `w3c2018wcag21` (`4.5:1` SC 1.4.3, `3:1` SC 1.4.11), and all remaining `36` external + `15` sibling `tk2026pXX` keys verified (`Q-BIB-01`–`Q-BIB-07` claim-scoping guards honored, including `RP2040/SAMD21 ASan` scoped strictly away from `dog1` in Table 11).

### 4.2 Frozen Must-Cite List (`56` Canonical Works)
1. **Foundational methods used (`11`):** `little1961proof`, `song2026paperorchestra`, `mann1947test`, `todorov2012mujoco`, `serebryany2012asan`, `dietz2015integer`, `mckeeman1998differential`, `schulman2017ppo`, `w3c2018wcag21`, `byrt1993bias`, `feinstein1990paradox` (`10 / 11` cited; **`mann1947test` uncited**).
2. **Benchmarks & datasets touched (`2`):** `jimenez2024swebench`, `zheng2023mtbench` (`2 / 2` cited).
3. **Direct comparators (`28`):** `yang2024sweagent`, `xia2025agentless`, `bouzenia2025repairagent`, `hong2024metagpt`, `qian2024chatdev`, `wu2024autogen`, `tufano2024autodev`, `mei2025aios`, `yu2022orca`, `kwon2023vllm`, `zheng2024sglang`, `lin2024parrot`, `luo2026autellix`, `sheng2024fairness`, `pan2010lithe`, `harris2014callisto`, `roca2026oversubscription`, `lu2024aiscientist`, `schmidgall2025agentlab`, `panickssery2024self`, `kim2025correlated`, `goel2025greatmodels`, `verga2024poll`, `smit2024mad`, `huang2024cannotselfcorrect`, `kamoi2024selfcorrection`, `avizienis1985nversion`, `knight1986experimental` (`28 / 28` cited).
4. **Sibling series papers depended upon (`15`):** `tk2026p01`, `tk2026p02`, `tk2026p04`, `tk2026p05`, `tk2026p06`, `tk2026p07`, `tk2026p08`, `tk2026p09`, `tk2026p10`, `tk2026p11`, `tk2026p12`, `tk2026p13`, `tk2026p14`, `tk2026p15`, `tk2026p16` (`15 / 15` cited).

### 4.3 Exact `fractions.Fraction` Citation-F1 Separation (Paper-Local vs Shared `_design_system/`)

| Audit Scope | Verified / All Instances (`P`) | Cited / Must-Cite (`R`) | Exact `Fraction` `F1` | Decimal `F1` | Rubric §8 Score |
|---|---|---|---|---:|---:|
| **A. Paper-Local (`sections/*.tex` only, holding shared `_design_system/master_references.bib` fixed)** | `182 / 182 = 1/1` (`1.000000`) | `55 / 56` (`0.982143`) | **`110 / 111`** | `0.990991` | **`10.0`** |
| **B. Strict End-to-End Rubric §8 (compiled `main.pdf` + shared `_design_system/master_references.bib` locator check)** | `177 / 182` (`0.972527`) | `55 / 56` (`0.982143`) | **`9735 / 9961`** | `0.977312` | **`9.5`** |

- **Paper-local item (`1` recall miss):** `sections/05_empirical_scaling_evaluation.tex:209,211` (p. 25) and `sections/07_limitations_and_conclusion.tex:38` (p. 33) report Mann–Whitney $U$ tests without `\citep{mann1947test}`, even though `@article{mann1947test}` (DOI `10.1214/aoms/1177730491`) is already present in `_design_system/master_references.bib`. Adding `\citep{mann1947test}` alone lifts `R` to `56/56 = 1` and lifts even strict end-to-end `F1` to `354/359 = 0.986072 >= 0.98` (**`10.0`**)!
- **Shared `_design_system/master_references.bib` items (`3` entries / `5` instances missing `doi`/`isbn`/`url` under strict §8):**
  1. `harris2014callisto` (`2` instances: `02_related_work.tex:40`, `04_workstation_invariants.tex:14`) — omits `doi = {10.1145/2592798.2592810}` and `articleno = {24}`.
  2. `pan2010lithe` (`2` instances: `02_related_work.tex:39`, `04_workstation_invariants.tex:14`) — omits `doi = {10.1145/1806596.1806642}`.
  3. `yu2022orca` (`1` instance: `02_related_work.tex:25`) — omits `isbn = {978-1-939133-28-1}` and `url = {https://www.usenix.org/conference/osdi22/presentation/yu}`.
  *(Optional shared-`.bib` polish: `19` peer-reviewed ML/SE `@inproceedings`/`@article` entries use stable `arXiv` URLs without proceedings DOIs, which satisfies §8's stable-URL clause.)*

---

## 5. Axis A8 — Reviewer-2 Technical Rigor & Programmatic Stress Tests (`9.0 / 10`)

Seven programmatic stress tests were executed against Paper 03's analytical proofs, floating-point capacity bounds, natural-experiment statistics, proxy cutoffs, and hill-climbing gate. Four genuine **Minor** objections remain open (capping A8 at **`9.0`** per `visual_rubric.md` §9; `0` Major objections), and four additional adversarial attacks were tested and **survived**:

### 5.1 Ranked Open Objections (4 Minor, 0 Major)

1. **`[Rank 1 — MINOR, OPEN]` Synchronized Cold-Start Wave Bursts Trip Turn-2 Sliding-Window HTTP 429 Inside the Nominally Safe $f_L \in [0.65, 0.85]$ Band**
   - **Where:** `sections/03_two_lane_capacity_model.tex:118,135–150` (Proposition 1, p. 11) and `sections/04_workstation_invariants.tex:83–89` (Invariant 4 `inv:shedding`, p. 17).
   - **Objection:** Proposition 1 proves $\overline{W}_{\mathrm{wait}}(N_0) = 0$ under deterministic fluid pacing and claims (`s03:118,149`) that $N_0 \in [0.65 L^\star, 0.85 L^\star]$ absorbs stochastic arrival bursts without HTTP 429 cascades, while Invariant 4 marks $W_{\mathrm{LLM}} \le 80$ as *Green* and triggers *Red* load-shedding on *"any HTTP 429"*. In a 200-trial, 20-turn discrete-event Monte Carlo simulation against a rolling 60-second sliding-window gate ($\mathrm{RPM}_{\mathrm{cap}} = 100$, log-normal $W_{\mathrm{turn}}$ with $\mathbb{E}[W] = 60\text{ s}$, $\mathrm{CV} \in \{0.25, 0.45\}$), **simultaneous burst launches (`[0, 0.5 s]`) hit Turn-2 HTTP 429s in `100.0%` of trials at $N_0 \in \{75, 80, 85\}$** and **`48.0%–73.5%` at $N_0 = 65$**, because right-skewed Turn-1 completions ($\Pr(W_1 < 60\text{ s}) > 0.5$) issue Turn-2 requests before the initial $N_0$ requests age out of `[0, 60]`. Conversely, **uniformly staggering initial launches across `[0, 60 s]` reduces HTTP 429s to `0.0%` throughout the `[55, 75]` operating envelope** (`0.0%` at $N_0 \in \{55, 65, 75\}$ for $\mathrm{CV} \in \{0.25, 0.45\}$; `0.0%` at $N_0 = 80$, $\mathrm{CV} = 0.25$; `10.0%` at $N_0 = 80$, $\mathrm{CV} = 0.45$; `81.5%` at $N_0 = 85$, $\mathrm{CV} = 0.45$). Thus the `[55, 75]` steady-state envelope holds, but Invariant 4 omits the required initial ramp-pacing guard.
   - **Would resolve:** Add an initial admission-pacing invariant ($\le \lambda_{\mathrm{cap}}$ launches/s across one $W_{\mathrm{turn}}$ window, matching Wave 1's staggered `24 + 16` launch at `s06:171`) to Invariant 4 and narrow $f_L \le 0.75\text{--}0.80$ when turn-time $\mathrm{CV} \ge 0.45$.

2. **`[Rank 2 — MINOR, OPEN]` Unclustered Seat-Level $p$-Values ($m = 3$ Seats/Round) and Longitudinal Round-Number Collinearity in Phase 2 vs Phase 4**
   - **Where:** `sections/05_empirical_scaling_evaluation.tex:208–212` (Section 5.3, p. 25) and `sections/07_limitations_and_conclusion.tex:37–40` (Section 7.1, p. 33).
   - **Objection:** Section 5.3 reports seat-level Mann–Whitney $p = 2.15 \times 10^{-6}$ ($n = 47$ vs $126$) and $p = 1.65 \times 10^{-6}$ ($n = 47$ vs $99$ across 8 shared slices), treating the 3 seats dispatched together on each `(slice, round)` commit and host load state as independent samples. Aggregating to independent `(slice, round)` medians preserves statistical significance (**$U = 548.0, p = 2.34 \times 10^{-4}$** across $16$ vs $42$ rounds, $+11.34\text{ min}$; **$U = 441.0, p = 1.68 \times 10^{-4}$** across $16$ vs $33$ shared-slice rounds, $+11.52\text{ min}$), so the qualitative conclusion holds, but seat-level $p$-values overstate precision by two orders of magnitude. In addition, within the 8 shared slices, adding a linear `round`-number control to Slice FE + Seat FE + report-size OLS inflates the Phase-4 SE by $2.67\times$ ($\mathrm{VIF} \approx 7.1\times$), moving the Phase-4 estimate from $+16.97\text{ min}$ ($\mathrm{SE}=3.10, p = 2.16 \times 10^{-7}$) to $+9.70\text{ min}$ ($\mathrm{SE}=8.28, p = 0.244$) because afternoon rounds are monotonically higher-numbered rounds with larger accumulated regression/chaos suites.
   - **Would resolve:** Report round-clustered Mann–Whitney $p$-values alongside seat-level statistics in Section 5.3, and explicitly name longitudinal round/test-suite growth alongside calendar confounding in Section 7.1.

3. **`[Rank 3 — MINOR, OPEN]` IEEE-754 `binary64` Floor Discontinuity at Rational Capacity Boundaries in Eqs. (2)–(3)**
   - **Where:** `sections/03_two_lane_capacity_model.tex:67–68,91,96,183` (Eqs. 2–3 and Table 2 note `b`, pp. 9, 13).
   - **Objection:** Because `0.35`, `0.40`, `0.10`, and `1.40` are non-dyadic rationals, naive IEEE-754 `binary64` evaluation of Eq. (2) at `s03:91`'s $M_{\mathrm{peak}} = 1.40\text{ GiB}$ yields `(0.35 * 24.0) / 1.40 = 5.99999999999999911`, whose `floor` is `5` rather than `s03:91`'s printed $\lfloor 6.00 \rfloor = 6$ (masked on the 5-P-core host only by $\min(5, \cdot)$, but dropping 1 worker on any $P_{\mathrm{cores}} \ge 6$ host); similarly `math.floor(9.60 / 0.10) = 95` (`95.99999999999998579`) rather than `s03:96`'s `96`.
   - **Would resolve:** Specify exact rational (`fractions.Fraction`) or integer-KiB/MiB arithmetic for $\lfloor \cdot \rfloor$ in Section 3.2 so scheduler implementations match the printed real-valued bounds.

4. **`[Rank 4 — MINOR, OPEN]` Lexicographic Acceptance Gate (`eq:hill_climb_gate`) Permits Lower-Severity Defect Multiplication and Ignores Judge Variance**
   - **Where:** `sections/06_multi_family_paperorchestra.tex:217–235` (Eq. 8, p. 32).
   - **Objection:** Under pure lexicographic ordering $E(\mathcal{P}^{(k+1)}) <_{\mathrm{lex}} E(\mathcal{P}^{(k)})$ on $(e_{\mathrm{crit}}, e_{\mathrm{maj}}, e_{\mathrm{min}}) \in \mathbb{N}^3$, trading `1` Critical defect for `20` Major defects or `1` Major defect for `30` Minor defects is strictly accepted, and stochastic blind LLM classification noise between Major and Minor across passes can accept regressive micro-edits before hitting $K_{\max}$ or the 2-step stall reset.
   - **Would resolve:** Conjoin a non-explosion L1 total-defect bound ($\|E(\mathcal{P}^{(k+1)})\|_1 \le \|E(\mathcal{P}^{(k)})\|_1 + \tau$) or explicitly couple Eq. (8) to the series scorecard's min-axis cap (`min + 0.5 >= 9.5`).

### 5.2 Adversarial Attacks Tested That Survived Without Deduction
- **Bimodal invariance of the `2,500 B` skeleton threshold (`s05:145–148`):** Across all locked single-attempt reports, byte sizes exhibit an exact **`2,199 B` empty gap** (`1,700 B` largest skeleton vs `3,899 B` smallest completed report), proving `100%` invariance of all duration tables to any threshold in `[1701, 3898] B`.
- **Within-shared-slice Simpson's paradox test (`s05:210–211`):** Reweighting Phase 4's 8 shared slices to Phase 2's exact slice proportions yields **`+14.57 min`** (exceeding the pooled `+9.82 min` shift), with `8 / 8` slices individually slower (`+4.35` to `+41.14 min`), and OLS controlling for Slice FE + Seat FE + report size gives **`+16.97 min` ($p = 2.16 \times 10^{-7}$)** / **`+50.8%` log-duration ($p = 9.81 \times 10^{-11}$)**.
- **Steady-RPM vs burst/stream-concurrency identifiability at $P_4 = 130$ (`s03:106`, `s07:30`):** Explicitly preempted in both sections; all `100 RPM` evaluations are clearly scoped as illustrative public baselines.
- **Unit-base invariance of $W_{\mathrm{compute}}^{\mathrm{cap}} = 3$ (`s03:94`, `s08:53`):** Verified exact across binary `MiB` (`3.54`), decimal `MB` (`3.72`), and rounded `2.43 GiB` (`3.46`).

---

## 6. Blocking Defects & Optional Polish Summary

- **Open Blocking Defects:** **`NONE` (`0`)**.
- **Optional Non-Blocking Polish to Reach `10.0 / 10.0 / 10.0`:**
  1. *Paper-local (`A7` $\to 10.0$):* Add `\citep{mann1947test}` at `sections/05_empirical_scaling_evaluation.tex:209` (`R: 55/56 -> 56/56`, lifting strict `F1` from `9735/9961 = 0.9773` to `354/359 = 0.9861 >= 0.98`).
  2. *Shared `_design_system/` (`A7` strict `P: 177/182 -> 182/182`):* Populate `doi` on `harris2014callisto` (`10.1145/2592798.2592810`) and `pan2010lithe` (`10.1145/1806596.1806642`), and `isbn`/`url` on `yu2022orca` (`978-1-939133-28-1`, `https://www.usenix.org/conference/osdi22/presentation/yu`) in `_design_system/master_references.bib`.
  3. *Paper-local (`A6` $\to 10.0$):* Add a small reproducible script pinning the array sort order for bootstrap stream `20261208` and update `word_count` in `sections/manifest.json`.
  4. *Paper-local (`A8` $\to 10.0$):* Address Minor objections `R2-1`–`R2-4` (staggered wave-ramp clause in `inv:shedding`, round-clustered Mann–Whitney $p$-values + round-growth note, exact rational/integer floor note on Eqs. 2–3, and L1 defect guard on Eq. 8).
