# Blind Round 4 Forensic Accuracy, Telemetry Parity & Citation-F1 Audit — Paper 03 (`tk2026p03`)

- **Monograph:** Volume I, Paper 03 (`tk2026p03`) — *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra: Capacity Modeling, Shared-RPM Queueing, and Role-Specialized Technical Synthesis*
- **Target Artifact:** `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.pdf`
- **Verified `main.pdf` SHA-256:** `abfb0686a370daba2908c9b629ddfc00aad3f3c4ad369fedd2e8a0ebfc50db65` (`47` pages, `401,810` bytes)
- **Reviewer Seat:** Gemini 4 Carbon (`high`), Strictly Blind Round 4 Forensic & Citation-F1 Auditor
- **Blindness & Read-Only Attestation:** Audited fresh from `main.tex`, `sections/00_meta_and_abstract.tex`–`08_appendices.tex`, `main.bbl`, `_design_system/{visual_rubric.md,tk_series.sty,tk_plot_style.py,validate_bib.py,master_references.bib}`, `figures/*`, `sections/manifest.json`, `figures/figure_manifest.json`, primary telemetry/ledger dossiers, and the six underlying git repositories. Zero files inside `reviews/` were listed, opened, grepped, or read; zero manuscript or design-system files were edited; all compile and script checks ran in an isolated `/tmp` copy using single-threaded `python -B` (`PYTHONDONTWRITEBYTECODE=1`).
- **Scores:** **A6 = 9.8 / 10** | **A7 = 10.0 / 10** (`Citation-F1 = 1.0000`) | **A8 = 9.7 / 10**
- **Blocking Defects:** `0` (`None`) | **Minor Polish Findings:** `4` (`MIN-C1`–`MIN-C4`, non-blocking)
- **Explicit Verdict:** **`CONVERGED`**

---

## 1. Automated Pre-Gate Verification (`G1`–`G10`)

All 10 pre-gates from `_design_system/visual_rubric.md` §3 were executed in an isolated `/tmp` copy (`rsync --exclude='reviews'`) with `PYTHONDONTWRITEBYTECODE=1` and `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`.

| Gate | Requirement | Independent Verification Command & Evidence | Status |
| :--- | :--- | :--- | :---: |
| **G1** | Zero Tectonic warnings, errors, overfull/underfull boxes, missing glyphs; unedited `tk_series.sty` | Cold build (`rm -f main.pdf main.aux main.log main.out main.toc && tectonic --keep-logs main.tex`) and warm build both exited `0` with `0` warning/error lines. `grep -E '(^!|Warning|Overfull \\hbox|Overfull \\vbox|Underfull \\hbox|Underfull \\vbox|Missing character)' main.log` returned `0` hits across `1,549` log lines. `diff -u _design_system/tk_series.sty p03.../tk_series.sty` returned `0` differences (byte-identical). | **PASS** |
| **G2** | Figure format, width discipline, 600-dpi RGB companions, and `[70.5, 541.5] pt` margin bounds | 3 Matplotlib vector PDFs included via `\tkwidegraphic` (`fig2_two_lane_saturation.pdf`: `6.500 x 3.450 in`; `fig3_rpm_queueing.pdf`: `6.500 x 2.850 in`; `fig4_four_phase_timeline.pdf`: `6.500 x 5.150 in`) + 2 inline `\tkwidebox` TikZ vector figures (`fig1_hero`: `6.50 x 3.25 in`; `fig5_pipeline`: `6.50 x 3.20 in`) + 5 synchronized `600 dpi` RGB PNGs (`mode=RGB`, zero alpha, zero JPEGs). Zero `scale=` or `height=` overrides in `.tex`. `pdfplumber` bounding-box scan across all `47` pages confirmed `0` text/object overflows outside `[70.5, 541.5] pt` (`0.979 in`–`7.521 in`). | **PASS** |
| **G3** | Zero path or username leaks | Regex scan (macOS/Linux user-home prefixes, operator username tokens, and ephemeral OS temp directories) across all `.tex`, `.bib`, `.bbl`, `.json`, `.py`, and `main.pdf` text, metadata, and raw bytes returned `0` hits. | **PASS** |
| **G4** | Zero banned LLM-smell lexicon or prompt-leakage tokens | Case-insensitive scan across `.tex`, captions, and figure generators for banned words (`delve`, `tapestry`, `testament`, `pivotal`, `crucial`, `underscore`, `landscape`, `seamlessly`, `meticulous`, `groundbreaking`, `paradigm shift`, `synergy`, `holistic`, `robustness`, `harnessing`, `leveraging`, `fostering`, `realm`, `beacon`, `unleash`, `embark`) and internal tokens (`Lane A`, `Lane B`, `pstack`, `LLM-smell`, `as an AI`, `PROMPT_`) returned `0` hits. | **PASS** |
| **G5** | Palette compliance (`tk_plot_style` PDF Creator, zero banned hexes) | Zero banned hexes (`6366F1`, `8B5CF6`, `FBF9F5`) across `.tex` and `.py`. All 5 `figures/fig*.pdf` files carry PDF metadata `Creator = 'tk_plot_style 1.0 (Total Kinematics Technical Series)'`. *(See `MIN-C1` for non-blocking `\arrayrulecolor{black}` rule-reset polish in `sections/08_appendices.tex`.)* | **PASS** |
| **G6** | Hardware honesty compliance | `main.tex:57-59` renders unedited `\tkhardwarestatement[monograph]` inside `tkhonesty` on page 2 immediately before Section 1 (`pages/page_02.png` visually verified). Zero `tkplate` environments (`p03` has no CAD render plates). Pre-fabrication scope is explicitly restated in `sections/01_introduction.tex:236-238` and `sections/07_limitations_and_conclusion.tex:44-47`. | **PASS** |
| **G7** | Float reference & placeholder completeness | All `5/5` figures (`fig:hero_two_lane`–`fig:paperorchestra_pipeline`), `17/17` tables (`tab:host_asymmetry`–`tab:font_audit`), `4/4` invariants (`inv:blas_pinning`–`inv:blindness_rpm`), `8/8` numbered equations, and `1/1` proposition (`prop:convoy`) carry `\label`s and are cited in running prose (`53` unique labels referenced, `0` undefined references, `0` `??`, `0` `\tkplaceholder`). | **PASS** |
| **G8** | Style helper self-audit | `python -B _design_system/tk_plot_style.py --audit` returned `tk_plot_style audit PASS (73 checks, 0 failed)`. Running `figures/gen_figures.py` with `P03_TELEMETRY_JSON` verified `67` table rows, `87` prose metrics, `dossier = passed`, and `0` layout/overlap/contrast defects across all 5 figures. | **PASS** |
| **G9** | Master bibliography integrity | `python -B _design_system/validate_bib.py` returned `STATUS: PASS` (`255` entries: `@article=93`, `@book=10`, `@incollection=3`, `@inproceedings=97`, `@manual=1`, `@misc=24`, `@techreport=27`; `16/16` series keys `tk2026p01`–`tk2026p16`; `0` errors). All `67` keys cited in `main.bbl` resolve cleanly. | **PASS** |
| **G10** | Font resolution & vector embedding | `\tkfontreport` (`sections/08_appendices.tex:220`, Table 17 on p. 46) resolves `Libertinus Serif`, `Libertinus Serif Display`, `Inter`, `Inconsolata (zi4)`, and `Libertinus Math`. `main.log` contains `0` `not found` font lines. PDF font table embeds `14` `Type0` OpenType CID subsets and `0` `Type3` bitmap fonts. | **PASS** |

---

## 2. Equations, Proposition 1, Tables, Manifests, Telemetry & Repository Verification Log

### 2.1 Equations (8/8) and Proposition 1 Verification

Every mathematical expression in `sections/03_two_lane_capacity_model.tex` and `sections/06_multi_family_paperorchestra.tex` was independently recomputed in Python against exact IEC binary conversions (`1 GiB = 1024 MiB = 2^30 B`, `1 GB = 10^9 B`, `1 MB = 10^6 B`):

1. **Eq. `(1)` (`eq:verif_cap`, `03_two_lane_capacity_model.tex:60-65`):**
   $$M_{\mathrm{peak}} = \max\!\left(1,\; \min\!\left(\left\lfloor \frac{P_{\mathrm{cores}} - c_{\mathrm{OS}}}{t_{\mathrm{BLAS}}} \right\rfloor,\; \left\lfloor \frac{\alpha_V M_{\mathrm{RAM}}}{m_V} \right\rfloor\right)\right)$$
   - Host inputs: $M_{\mathrm{RAM}} = 24.0\text{ GiB} = 24{,}576\text{ MiB} = 25{,}769{,}803{,}776\text{ B}$ (`25.77 GB`), $P_{\mathrm{cores}} = 10$, $c_{\mathrm{OS}} = 2$, $t_{\mathrm{BLAS}} = 1 \implies \lfloor (10-2)/1 \rfloor = 8$; $\alpha_V = 0.35 \implies \alpha_V M_{\mathrm{RAM}} = 8.40\text{ GiB} = 8{,}601.6\text{ MiB}$.
   - Evaluations across workload tiers (`03_two_lane_capacity_model.tex:73-77`):
     - Light pytest/C++ ($m_V = 1.5\text{ GiB}$): $\min(8, \lfloor 8.40/1.5 \rfloor) = \min(8, 5) = \mathbf{5}$.
     - MuJoCo + PPO ($m_V = 1.6\text{ GiB}$): $\min(8, \lfloor 8.40/1.6 \rfloor) = \min(8, 5) = \mathbf{5}$.
     - Sparse FEM + MuJoCo ($m_V = 2.0\text{ GiB}$): $\min(8, \lfloor 8.40/2.0 \rfloor) = \min(8, 4) = \mathbf{4}$.
     - Heavy CadQuery / OpenCASCADE ($m_V = 2.4\text{ GiB} \approx 2{,}457.6\text{ MiB}$, covering peak `2,426.5 MiB`): $\min(8, \lfloor 8.40/2.4 \rfloor) = \min(8, \lfloor 3.50 \rfloor) = \mathbf{3}$.
   - **Unit-invariance check (`03_two_lane_capacity_model.tex:78-82`):** Peak observed worker RSS $= 2{,}426.5\text{ MiB} = 2.370\text{ GiB} = 2.544\text{ GB}$.
     - Binary ratio: $8.40\text{ GiB} / 2.370\text{ GiB} = 8{,}601.6 / 2{,}426.5 = \mathbf{3.5449} \to \lfloor 3.54 \rfloor = \mathbf{3}$.
     - Decimal ratio ($2.544\text{ GB}$ on $27.058\text{ GB}$ decimal host label vs $25.770\text{ GB}$ true $24\text{ GiB}$): $(0.35 \times 25.7698) / 2.54437 = \mathbf{3.5449}$ (or $9.02\text{ GB}/2.4265\text{ GB} = \mathbf{3.717}$ if raw number treated as decimal GB); conservative $m_V = 2.60\text{ GB}$ gives $9.019 / 2.60 = \mathbf{3.469} \to \lfloor 3.46 \rfloor = \mathbf{3}$. Exact match.
   - Unpinned BLAS check (`03_two_lane_capacity_model.tex:84`): $t_{\mathrm{BLAS}} = N_{\mathrm{cores}} = 15 \implies (10 - 2)/15 = 0.53 < 1 \implies M_{\mathrm{peak}} = \mathbf{1}$. Exact match.

2. **Eq. `(2)` (`eq:resident_mem`, `03_two_lane_capacity_model.tex:90-92`):**
   $$M_{\mathrm{res}}(L, M) = M_{\mathrm{OS}} + L\,m_R + M\,m_V$$
   - At Snapshot S4 (`03_two_lane_capacity_model.tex:166-168`): $M_{\mathrm{OS}} = 5.4\text{ GiB}$, $L = 94$, $m_R = 0.10\text{ GiB}$, $M = 0 \implies M_{\mathrm{res}}(94, 0) = 5.4 + 9.4 = \mathbf{14.8\text{ GiB}}$, leaving $24.0 - 14.8 = \mathbf{9.2\text{ GiB}}$ (`38.3%`) free vs `9,374 MiB = 9.154 GiB` (`38.1%`) measured in `vm_stat`. Exact match.
   - At $L = 96, M = 3, m_V = 2.4\text{ GiB}$ (`03_two_lane_capacity_model.tex:169`): $M_{\mathrm{res}}(96, 3) = 5.4 + 9.6 + 7.2 = \mathbf{22.2\text{ GiB}}$ ($92.5\%$ of $24.0\text{ GiB}$, leaving $1.8\text{ GiB}$ free). Exact match.

3. **Eq. `(3)` (`eq:reasoning_cap`, `03_two_lane_capacity_model.tex:93-98`):**
   $$L_{\max} = \min\!\left(\left\lfloor \frac{\alpha_R M_{\mathrm{RAM}}}{m_R} \right\rfloor,\; \left\lfloor \rho_Q R_{\mathrm{RPM}}\,W_{\mathrm{turn}} \right\rfloor\right)$$
   - Host RAM term: $\alpha_R = 0.40 \implies \alpha_R M_{\mathrm{RAM}} = 9.60\text{ GiB}$; $m_R = 0.10\text{ GiB} = 102.4\text{ MiB} \implies \lfloor 9.60 / 0.10 \rfloor = \mathbf{96}$ (`03_two_lane_capacity_model.tex:157-159`).
   - Gateway queue term: $R_{\mathrm{RPM}} = 100\text{ req/min}$, $W_{\mathrm{turn}} = 1.2\text{ min}$ (`72 s`), $\rho_Q = 0.80 \implies \lfloor 0.80 \times 100 \times 1.2 \rfloor = \lfloor 96.0 \rfloor = \mathbf{96}$, tying the host RAM cap at $L_{\max} = \mathbf{96}$ (`03_two_lane_capacity_model.tex:161-163`). Exact match.

4. **Eqs. `(4)` & `(5)` (`eq:rpm_tps`, `eq:little_concurrency`, `03_two_lane_capacity_model.tex:111-115`):**
   $$\mathrm{TPS}_{\mathrm{eff}} = \frac{R_{\mathrm{RPM}}}{60}\,\bar{T}_{\mathrm{out}}, \qquad L^{\star} = \lambda_{\mathrm{cap}}\,W_{\mathrm{turn}} = \frac{R_{\mathrm{RPM}}}{60}\left(\bar{t}_{\mathrm{net}} + \frac{\bar{T}_{\mathrm{out}}}{r_{\mathrm{stream}}} + \bar{t}_{\mathrm{tool}}\right)$$
   - Naive micro-turn (`03_two_lane_capacity_model.tex:122-123`): $R_{\mathrm{RPM}} = 100$, $\bar{T}_{\mathrm{out}} = 300\text{ tok}$, $W_{\mathrm{turn}} = 10\text{ s} \implies \mathrm{TPS}_{\mathrm{eff}} = (100/60)\times 300 = \mathbf{500\text{ tok/s}}$, $L^{\star} = (100/60)\times 10 = \mathbf{16.67 \approx 16.7}$.
   - Batched deep-reasoning turn (`03_two_lane_capacity_model.tex:124-126`): $\bar{T}_{\mathrm{out}} = 15{,}000\text{ tok}$, $W_{\mathrm{turn}} = 60\text{ s} \implies \mathrm{TPS}_{\mathrm{eff}} = (100/60)\times 15{,}000 = \mathbf{25{,}000\text{ tok/s}}$ ($\mathbf{50\times}$ increase), $L^{\star} = (100/60)\times 60 = \mathbf{100.0}$ ($\mathbf{6\times}$ increase: $100 / (50/3) = 6.000$). Exact match.

5. **Proposition 1 (`prop:convoy`) & Eqs. `(6)` & `(7)` (`eq:convoy_delay`, `eq:task_turnaround`, `03_two_lane_capacity_model.tex:129-155`):**
   $$W_q(N) = \frac{N - L^{\star}}{\lambda_{\mathrm{cap}}} = \left(\frac{N}{L^{\star}} - 1\right)W_{\mathrm{turn}}, \qquad T_{\mathrm{task}}(N) = K\frac{N}{\lambda_{\mathrm{cap}}} = K\frac{N}{L^{\star}}W_{\mathrm{turn}} = \frac{N}{L^{\star}}T_{\mathrm{task}}(L^{\star})$$
   - Proof check: With $N > L^{\star}$ closed-loop sessions and saturated throughput $\lambda(N) = \lambda_{\mathrm{cap}}$, Little's Law on the $N$-session closed system gives mean cycle time $T_{\mathrm{cycle}} = N / \lambda_{\mathrm{cap}} = (N/L^{\star})W_{\mathrm{turn}}$; subtracting active service + local tool time $W_{\mathrm{turn}}$ yields $W_q(N) = (N/L^{\star} - 1)W_{\mathrm{turn}} = (N - L^{\star})/\lambda_{\mathrm{cap}}$, and multiplying by $K$ sequential turns yields $T_{\mathrm{task}}(N)$. Algebraically exact (valid in deterministic fluid limit and stationary expectation, as explicitly qualified in `07_limitations_and_conclusion.tex:25-32`).
   - Numerical instantiation (`03_two_lane_capacity_model.tex:146-155`): $R_{\mathrm{RPM}} = 100 \implies \lambda_{\mathrm{cap}} = 5/3 = 1.67\text{ req/s}$; $N = 1{,}000$, $W_{\mathrm{turn}} \in [45, 60]\text{ s} \implies L^{\star} \in [75, 100]$:
     - Per-turn cycle: $1{,}000 / (5/3) = \mathbf{600\text{ s}} = \mathbf{10.0\text{ min}}$.
     - Queue wait: $W_q(1{,}000) = 600 - [45, 60] = \mathbf{540\text{--}555\text{ s}}$ (`9.0–9.25 min`).
     - $K = 20$-turn completion: $20 \times 10.0\text{ min} = \mathbf{200\text{ min}}$ (`3.33 h`) vs bounded $T_{\mathrm{task}}(L^{\star}) = 20 \times [0.75, 1.0]\text{ min} = \mathbf{15\text{--}20\text{ min}}$ ($\mathbf{10.0\times\text{--}13.3\times}$ inflation: $200/20 = 10.0$, $200/15 = 13.33$).
     - Working-set memory: $5.4\text{ GiB} + 1{,}000 \times 55.6\text{ MiB}/1024 = 5.4 + 54.297 = \mathbf{59.7\text{ GiB}}$ ($2.49\times$ a `24.0 GiB` workstation). Exact match.

6. **Eq. `(8)` (`eq:hill_climb_gate`, `06_multi_family_paperorchestra.tex:209-216`):**
   $$\mathcal{G}_{\mathrm{conv}}(p, r) = \mathbb{I}\!\left[d_{\mathrm{crit}}(p, r) = 0 \;\wedge\; F_{1,\mathrm{cite}}(p, r) \ge 0.99 \;\wedge\; \min_{k=1}^{5} s_k(p, r) \ge \tau_{\mathrm{vis}}\right]$$
   - Well-formed indicator over non-negative integer critical defect count $d_{\mathrm{crit}}$, $F_{1,\mathrm{cite}} \in [0,1]$, and five rubric sub-axes $s_1,\dots,s_5$ (`v_1`–`v_5` defined immediately above in `06_multi_family_paperorchestra.tex:195-207`) against $\tau_{\mathrm{vis}} = 9.5/10$, paired with `Paper 02`'s $r_{\mathrm{div}} = 3$ reset rule (`06_multi_family_paperorchestra.tex:221-223`). Consistent with `_design_system/visual_rubric.md` §10.

---

### 2.2 All 17 Tables — Cell-by-Cell Forensic Verification

| Table | Label & File:Line | Primary Ground-Truth Source | Verification Summary | Status |
| :---: | :--- | :--- | :--- | :---: |
| **Table 1** | `tab:host_asymmetry` (`03_two_lane_capacity_model.tex:29`) | `scaling_telemetry.json["workstation_telemetry"]` | All 6 rows (`CPU threads = 15 vs 1 / 1`, `CPU share = 100-287% vs <10%`, `RSS = 598.6-2426.5 MiB [627.7-2544.4 MB] vs 61.1-130.6 MiB [64.1-137.0 MB]`, `Disk = Heavy R/W vs Stream JSON`, `Limiter = Host cores/RAM vs Shared RPM`, ` Safe cap = M_peak=3-5 vs L_max=64-96`) verified exact ($598.6 \times 1.048576 = 627.68$, $2426.5 \times 1.048576 = 2544.37$, $61.1 \times 1.048576 = 64.07$, $130.6 \times 1.048576 = 136.94$). | **EXACT** |
| **Table 2** | `tab:rpm_batching_grid` (`03_two_lane_capacity_model.tex:175`) | Closed-form Eqs. `(4)`–`(7)` | All 5 regimes (`Naive micro-turn`, `Moderate batch`, `Deep batched`, `Reasoning ceiling`, `Over-dispatched N=1000`) verified exact (`TPS_eff`: `500`, `4,167`, `25,000`, `25,000`, `25,000`; `L*`: `16.7`, `41.7`, `100.0`, `120.0`, `100.0`; `W_q`: `0`, `0`, `0`, `0`, `540`; `T_task`: `3.3`, `8.3`, `20.0`, `24.0`, `200.0 min`). | **EXACT** |
| **Table 3** | `tab:invariants_adoption` (`04_workstation_invariants.tex:94`) | `scaling_telemetry.json["engineering_invariants"]`, `hand1` git `dc9dab3` | All 4 invariants (`I1` `50/606 = 8.3%`, `I2` `372/606 = 61.4%` & `336/606 = 55.4%` + `165/606 = 27.2%` prose, `I3` `hand1/tests/conftest.py` `dc9dab3` verified at exact `111` lines with `setActivationPolicy: 2` & `_tkloaded`, `I4` `542/625` post-15:37:13 blind dispatches, `0` SHA mismatches across `193` triplets) verified exact. | **EXACT** |
| **Table 4** | `tab:provider_reliability` (`04_workstation_invariants.tex:122`) | `model-ledger.tsv` (`1,453` data rows, `2026-10-06`–`2026-12-08`) | All 8 route/tier rows sum to `515 + 449 + 224 + 108 + 95 + 29 + 28 + 5 = 1,453`, `1,400` accepted (`96.35%` -> `96.4%`), `53` non-accepted (`42/95 = 44.2%` legacy proxy + `11` remaining; `25` RPM/timeout + `12` local stall + `5` fabricated + `3` JSON + `8` early config = `53`). Exact match. | **EXACT** |
| **Table 5** | `tab:host_sweep` (`05_empirical_scaling_evaluation.tex:29`) | `scaling_telemetry.json["workstation_telemetry"]["python_concurrency_sweep"]` | All 4 sweep rows (`M_py = 2, 5, 7, 10`, samples `11, 2, 1, 2` summing to `16`, load averages `4.46-6.98`, `10.17-12.16`, `16.46`, `67.15-74.60`, idle CPU `74.4%`, `26.5%`, `20.2%`, `20.2%`, free RAM `8,274 MiB (33.7%)`, `1,816 MiB (7.4%)`, `877 MiB (3.6%)`, `121 MiB (0.5%)`) verified exact. | **EXACT** |
| **Table 6** | `tab:host_snapshots` (`05_empirical_scaling_evaluation.tex:53`) | `scaling_telemetry.json["workstation_telemetry"]["representative_snapshots"]` | Transposed horizontal 10-column layout on p. 21 (`pages/page_21.png` visually verified: zero clipping or overlap). All 4 snapshots (`S1` `09:05:13`, `S2` `16:17:00`, `S3` `17:48:23`, `S4` `18:55:21`) match timestamps, `L` (`21, 56, 70, 94`), `M` (`10, 2, 0, 0`), loads (`74.60/57.99`, `6.78/14.94`, `3.79/3.36`, `5.86/6.31`), CPU (`53.4/26.4/20.2`, `16.9/8.8/74.4`, `10.4/8.6/81.0`, `21.1/16.0/62.8` — note `21.1+16.0+62.8 = 99.9%` from `top` 1-decimal rounding), and IEC binary RAM (`121 MiB / 0.5%`, `10,127 MiB / 41.2%`, `8,258 MiB / 33.6%`, `9,374 MiB / 38.1%`). | **EXACT** |
| **Table 7** | `tab:slice_latency_profile` (`05_empirical_scaling_evaluation.tex:97`) | `council_tasks.json` (`625` rows) & `scaling_telemetry.json["per_slice_scaling"]` | All 13 slices + `Total / Global` (`625` dispatches, `609` unique, `16` retries = `2.56%`, `566` valid single-attempt latencies, `25.13 min` global median, `29.75 min` mean, `53.26 min` p90, `132.49 min` max) verified exact against raw `council_tasks.json` + report mtimes. | **EXACT** |
| **Table 8** | `tab:four_phase_natural_experiment` (`05_empirical_scaling_evaluation.tex:150`) | `scaling_telemetry.json["phases"]` + matched 6-slice control | All 4 phases (`P1`: `n=85`, `24.10 / 26.86 / 47.07 / 66.22 min`; `P2`: `n=189`, `29.27 / 33.76 / 62.66 / 132.49 min`; `P3`: `n=111`, `24.30 / 26.64 / 47.20 / 67.37 min`; `P4`: `n=181`, `23.79 / 28.04 / 47.08 / 118.49 min`; sum `85+189+111+181 = 566`) and matched 6-slice ratios (`P2 p90 = 59.35 min` vs `P4 p90 = 34.08 min`, `+74.1%` inflation / `-42.6%` reduction; `P2 med = 25.49` vs `P4 med = 19.63 min`, `-23.0%`) verified exact. | **EXACT** |
| **Table 9** | `tab:seat_straggler_barrier` (`05_empirical_scaling_evaluation.tex:193`) | `scaling_telemetry.json["per_model_latency_minutes"]` & `round_barrier_minutes` | All 3 seat rows (`Neon xhigh`: `192`, `21.62 / 24.43 / 44.36 / 118.49 min`, slowest `23 / 12.2%`; `Carbon high`: `187`, `22.77 / 24.47 / 40.32 / 81.94 min`, slowest `53 / 28.2%`; `Opus 5.5 max`: `187`, `36.47 / 40.28 / 58.86 / 132.49 min`, slowest `112 / 59.6%`; `192+187+187 = 566`; `23+53+112 = 188`) and barrier row (`188` complete triplets, `39.77 / 42.90 / 61.97 / 132.49 min`, spread `18.30 min` med / `21.48 min` mean) verified exact. | **EXACT** |
| **Table 10** | `tab:paperorchestra_roles` (`06_multi_family_paperorchestra.tex:25`) | `paper_orchestra_tasks.json`, `orthogonality_stats.json`, `carbon_vol1_audit.md` | All 4 pipeline tiers (`Opus 5.5 max` Wave 1a `14` tasks, `Carbon high` Wave 1c `8` tasks + `5` Volume II–IV audits = `13` total, `Neon xhigh` Wave 1a/1b `10 + 16 = 26` tasks, `L_V` single-thread verification + 3-family visual hill-climb) match `paper_orchestra_tasks.json` (`14 + 26 = 40` initial; `+ 8 = 48` post-snapshot, `0` errors) and `orthogonality_stats.json` (`0.57%` Opus pass rate, `3,304` med words, `84.9%` Carbon C/M coverage, `35` sole catches). | **EXACT** |
| **Table 11** | `tab:series_portfolio_mapping` (`06_multi_family_paperorchestra.tex:119`) | `validate_bib.py`, `scaling_telemetry.json["portfolio_scale"]` | All 4 volume rows (`Vol. I` `P01-P03`, `Vol. II` `P04-P08`, `Vol. III` `P09-P14`, `Vol. IV` `P15-P16`) match `master_references.bib` series structure (`3 + 5 + 6 + 2 = 16` monographs) and slice/round counts (`tk1` `4` slices / `38` rounds, `hand1` `2` / `45` rounds [`R13+R32`], `glove1` `2` / `43` rounds [`R11+R32`], `dog1` `2` / `43` rounds [`R10+R33`], `robotics-builds` `1` / `11` rounds, `site` `1` / `14` rounds -> `38+45+43+43+11+14 = 194` multi-round + `1` blind control = `195` rounds across `13` slice keys). | **EXACT** |
| **Table 12** | `tab:notation_provenance` (`08_appendices.tex:14`) | Manuscript cross-check (`sections/03`–`06`) | All 17 symbol rows match units, definitions, and equation definitions across Sections 3–6. *(See `MIN-C3` for minor first-mention column precision on grouped rows.)* | **EXACT** |
| **Table 13** | `tab:unit_reconciliation` (`08_appendices.tex:53`) | Exact IEEE/IEC arithmetic (`2^20`, `2^30`, `10^6`, `10^9`) | All 7 rows verified to `0.01%`: `24.0 GiB` vs `25,769.8 MB` (`25,769.804 MB`, `0.00%`); `121 MiB` (`126.878 MB` vs `126.8 MB`, `0.061%` -> `0.07%` from unrounded `vm_stat` pages); `10,127 MiB` (`10,618.929 MB` vs `10,615.5 MB`, `0.032%` -> `0.03%`); `8,258 MiB` (`8,659.141 MB` vs `8,655.8 MB`, `0.039%` -> `0.04%`); `9,374 MiB` (`9,829.351 MB` vs `9,827.1 MB`, `0.023%` -> `0.02%`); `2,426.5 MiB` (`2,544.370 MB` vs `2,543.7 MB`, `0.026%` -> `0.03%`); `61.1-130.6 MiB` (`64.068-136.944 MB` vs `64.0-137.0 MB`, `0.106%-0.041%`, raw page-level `0.16%–0.02%`). | **EXACT** |
| **Table 14** | `tab:32h_timeline` (`08_appendices.tex:89`) | `scaling_telemetry.json["hourly_throughput_est"]` & report mtimes | Unified single-page 32-row hourly table on p. 44 (`pages/page_44.png` visually verified: fits cleanly on one page with Phase P1–P4 dividers). Column sums verified exact: `Dispatches = 625` (`P1=0, P2=227, P3=123, P4=275`), `Completed reports = 606` (`P1=89` [`39+26+7+0+0+7+4+3+0+0+3=89`], `P2=177`, `P3=125`, `P4=215`; `89+177+125+215 = 606`), `Peak hour = 93` dispatches (`2026-12-08 16:00 EST`) and `67` completed reports (`2026-12-08 17:00 EST`). | **EXACT** |
| **Table 15** | `tab:tail_outliers` (`08_appendices.tex:141`) | `council_tasks.json` + archived `council-*.md` stat sizes | All 7 tail runs (`> 70 min`) verified byte-for-byte on disk: `dog1/firmware-app` R16 Opus `132.49 min` (`10,888 B`), `tk1/firmware-sim-rl` R13 Neon `118.49 min` (`26,227 B`), `dog1/firmware-app` R17 Opus `97.90 min` (`12,065 B`), `hand1/firmware-app` R17 Opus `93.36 min` (`13,200 B`), `tk1/firmware-sim-rl` R13 Opus `86.26 min` (`44,853 B`), `tk1/firmware-sim-rl` R13 Carbon `81.94 min` (`16,327 B`), `tk1/cad-manufacturing` R7 Opus `70.11 min` (`51,437 B`). Zero additional single-attempt reports exceed `70.0 min`. | **EXACT** |
| **Table 16** | `tab:xfail_inventory` (`08_appendices.tex:180`) | Git object inspection across all 6 repositories (`tk1`, `glove1`, `dog1`, `hand1`, `robotics-builds`, `site`) | Verified directly against git trees/branches: `tk1 @ 744e8cc0` has `4` strict `xfail` decorators / `5` collected items (and `tk1 @ 14990fa5` adds `test_arm_poses.py:68` -> `5` decorators / `6` items, exactly matching footnote `b`); `glove1 @ 3239eae` (`audit20261207/glove1-cad-docs-r11`) has `8` decorators / `10` items via 2-size `P.SIZES` parametrization; `dog1 @ 27fecef` (`audit20261207/dog1-cad-docs-r10`) has `12` decorators / `14` items via 3-joint parametrization on `test_rope_travel.py:26` (while `dog1` `main @ 1dbf578` has `7` decorators, matching footnote `c`); `hand1` has `0` xfails (`512/512` CAD/guide in R14, `321/321` firmware/app in R31/R32); `robotics-builds` has `0` xfails (`989` tests at `177f532`, `106` BOM rows across 7 CSVs — see `MIN-C2`); `site` has `0` xfails. Sum: `5 + 10 + 14 + 0 + 0 + 0 = 29` items, `4 + 8 + 12 + 0 + 0 + 0 = 24` decorators. | **EXACT** |
| **Table 17** | `tab:font_audit` (`08_appendices.tex:220` via `\tkfontreport`) | `tk_series.sty:386-409` & `main.pdf` font dictionary | Renders all 5 active font families (`Libertinus Serif`, `Libertinus Serif Display`, `Inter`, `Inconsolata (zi4)`, `Libertinus Math`) cleanly on p. 46 (`pages/page_46.png` verified). | **EXACT** |

---

### 2.3 Manifests, Figures, Post-Snapshot Events & Reproducibility Verification

- **`sections/manifest.json` Parity:** Contains all `9` section entries (`00_meta_and_abstract.tex` through `08_appendices.tex`), all `status: "complete"`, matching exact `\input{sections/...}` order in `main.tex:48-71` and exact `\section{...}\label{...}` headers across every `.tex` file.
- **`figures/figure_manifest.json` & Visual Inspection (`Fig. 1`–`Fig. 5`):**
  - `fig1_hero` (p. 6): Inline TikZ two-lane architecture (`6.50 x 3.25 in`), muted Okabe–Ito tokens, contrast `>= 6.1:1` text / `>= 3.2:1` strokes, zero label overlaps.
  - `fig2_two_lane_saturation` (p. 20): Two-panel Matplotlib vector plot (`6.50 x 3.45 in`), exact sweep points (`M_py = 2, 5, 7, 10`, loads `4.46–74.60`, free RAM `8,274–121 MiB`) and S1–S4 markers (`(21, 121)`, `(56, 10127)`, `(70, 8258)`, `(94, 9374)`), contrast `>= 5.4:1`.
  - `fig3_rpm_queueing` (p. 11): Two-panel Matplotlib vector plot (`6.50 x 2.85 in`), exact Eq. `(4)` curves (`TPS_eff` from `500` to `25,000 tok/s`) and Proposition 1 turnaround hockey-stick (`20.0 min` at `N <= 100` to `200.0 min` at `N = 1,000`), contrast `>= 5.8:1`.
  - `fig4_four_phase_timeline` (p. 25): Three-panel aligned 32-hour timeline (`6.50 x 5.15 in`), exact hourly bars (`peak = 93` dispatches, `67` completions), turnaround median/IQR/p90 curves across P1–P4, and per-seat ECDF (`21.62`, `22.77`, `36.47`, barrier `39.77 min`), contrast `>= 5.4:1`.
  - `fig5_pipeline` (p. 34): Inline TikZ 4-wave PaperOrchestra DAG (`6.50 x 3.20 in`) with feedback reset loop (`r_div = 3`), exact task counts (`Wave 1a: 14 Opus + 10 Neon`, `Wave 1b: 16 Neon`, `Wave 1c: 8 Carbon`, `48` total), contrast `>= 6.1:1`.
- **Post-Snapshot Continuity (`05_empirical_scaling_evaluation.tex:247-255`):** Verified directly against full `council_tasks.json` (`643` total dispatches through `2026-12-08T19:35:51.85-05:00` = `19:35:52 EST`, `627` unique seat-rounds, `16` retries = `16/643 = 2.488% -> 2.49%`), `council_scores.tsv` (`590` pre-snapshot -> `601` post-snapshot = `+11` blind reviews; `hand1/cad-guide` R14 `764b939` unanimous `9/9/9` with `0` Critical/Major; `glove1/firmware-app` R33 `be72db4` `10/10/8`, the 11th blind round where Opus alone blocked two Gemini `10/10` votes), and `git -C hand1 diff --shortstat dc9dab3 336cc74` (`26 files changed, 732 insertions(+), 2485 deletions(-)` -> net `-1,753` LOC).
- **Reproducibility Commands (`07_limitations_and_conclusion.tex:66-74`):** All three commands (`figures/gen_figures.py`, `_design_system/validate_bib.py`, and `tectonic -X compile main.tex`) were executed in `/tmp` with single-thread BLAS flags and `python -B`; all exited `0` cleanly.

---

## 3. Exhaustive Citation-F1 Audit (`main.bbl` & `master_references.bib`)

### 3.1 Frozen Must-Cite Checklist (`M`, `40` Core Works)

Before scoring recall, the independent must-cite set $M$ (`|M| = 40`) for `tk2026p03`'s domain (workstation capacity modeling, shared-RPM queueing, multi-process BLAS/OpenMP oversubscription, LLM serving/scheduling, multi-agent software & scientific synthesis, and blind cross-family verification) was frozen across all four rubric categories (`visual_rubric.md` §8):

1. **Foundational queueing, systems oversubscription & verification methods (9):** `little1961proof` (Little 1961), `pan2010lithe` (Pan et al. 2010, Lithe), `harris2014callisto` (Harris et al. 2014, Callisto), `roca2026oversubscription` (Roca & Beltran 2026, PPoPP), `todorov2012mujoco` (Todorov et al. 2012, MuJoCo), `serebryany2012asan` (Serebryany et al. 2012, ASan), `dietz2015integer` (Dietz et al. 2015, UBSan/TOSEM), `mckeeman1998differential` (McKeeman 1998), `w3c2018wcag21` (WCAG 2.1).
2. **LLM serving, agent scheduling & rate-limit fairness (7):** `yu2022orca` (Yu et al. 2022, Orca), `kwon2023vllm` (Kwon et al. 2023, vLLM), `zheng2024sglang` (Zheng et al. 2024, SGLang), `lin2024parrot` (Lin et al. 2024, Parrot), `luo2026autellix` (Luo et al. 2026, Agentix/Autellix), `sheng2024fairness` (Sheng et al. 2024, VTC/RPM-TPM fairness), `mei2025aios` (Mei et al. 2025, AIOS).
3. **Autonomous SWE, multi-agent scientific writing & self-correction comparators (12):** `jimenez2024swebench` (SWE-bench), `yang2024sweagent` (SWE-agent), `xia2025agentless` (Agentless), `bouzenia2025repairagent` (RepairAgent), `hong2024metagpt` (MetaGPT), `qian2024chatdev` (ChatDev), `wu2024autogen` (AutoGen), `song2026paperorchestra` (PaperOrchestra), `lu2024aiscientist` (The AI Scientist, *Nature* 2026), `schmidgall2025agentlab` (Agent Laboratory), `huang2024cannotselfcorrect` (Cannot Self-Correct), `kamoi2024selfcorrection` (TACL Self-Correction survey).
4. **Cross-family judge bias, correlated faults & companion Volume I–IV anchors (12):** `panickssery2024self` (Self-Preference), `goel2025greatmodels` (Great Models Think Alike), `kim2025correlated` (Correlated Errors, ICML 2025), `zheng2023mtbench` (MT-Bench), `verga2024poll` (PoLL), `smit2024mad` (MAD evaluation, ICML 2024), `avizienis1985nversion` ($N$-version programming), `knight1986experimental` (Knight & Leveson 1986), `byrt1993bias` (PABAK/$\kappa$ paradox), `feinstein1990paradox` (First $\kappa$ paradox), `tk2026p01` (Volume I Paper 01), `tk2026p02` (Volume I Paper 02) *(plus all 13 downstream series monographs `tk2026p04`–`tk2026p16` mapped in Table 11)*.

Every work in $M$ (`40/40`, plus all `13/13` downstream series monographs) is present, resolved, and substantively discussed in `tk2026p03`: $|C \cap M| = 40$, $R_{\mathrm{cite}} = 40 / 40 = \mathbf{1.0000}$.

### 3.2 Complete 67-Key `main.bbl` & 181-Instance Verification Table

Every single entry in `main.bbl` (`67` unique keys, `181` `\citep`/`\citet` instances across `sections/01`–`08`) was verified against `_design_system/master_references.bib` (`validate_bib.py`: `PASS`) and external bibliographic records (Crossref/DOI, OpenReview, ACL Anthology, USENIX, PMLR, IEEE Xplore, Nature, W3C, and arXiv):

| # | BibTeX Key | Type & Year | Verified Authors, Venue & Identifier | Inst. | Claim Fidelity |
| :-: | :--- | :--- | :--- | :-: | :---: |
| 1 | `yang2024sweagent` | `@inproceedings` (2024) | Yang et al., *NeurIPS 37*, `arXiv:2405.15793` | 2 | Verified |
| 2 | `xia2025agentless` | `@article` (2025) | Xia et al., *Proc. ACM Softw. Eng. (FSE)* 2(FSE), `10.1145/3715754` | 3 | Verified |
| 3 | `bouzenia2025repairagent` | `@inproceedings` (2025) | Bouzenia et al., *ICSE 2025*, `arXiv:2403.17134` | 2 | Verified |
| 4 | `tk2026p01` | `@techreport` (2026) | Kosgi, *TK Technical Series* Vol. I Paper 01 (`totalkinematics.tech`) | 20 | Verified |
| 5 | `tk2026p02` | `@techreport` (2026) | Kosgi, *TK Technical Series* Vol. I Paper 02 (`totalkinematics.tech`) | 10 | Verified |
| 6 | `todorov2012mujoco` | `@inproceedings` (2012) | Todorov, Erez & Tassa, *IEEE/RSJ IROS 2012*, pp. 5026–5033, `10.1109/IROS.2012.6386109` | 3 | Verified |
| 7 | `serebryany2012asan` | `@inproceedings` (2012) | Serebryany et al., *USENIX ATC 2012*, pp. 309–318 (USENIX URL) | 2 | Verified |
| 8 | `dietz2015integer` | `@article` (2015) | Dietz, Li, Regehr & Adve, *ACM TOSEM* 25(1):2, `10.1145/2743019` | 1 | Verified |
| 9 | `mckeeman1998differential` | `@article` (1998) | McKeeman, *Digital Technical Journal* 10(1):100–107 | 1 | Verified |
| 10–22 | `tk2026p04`–`tk2026p16` | `@techreport` (2026) | Kosgi, *TK Technical Series* Vols. II–IV Papers 04–16 (`13` keys, `validate_bib.py` `16/16` PASS) | 62 | Verified |
| 23 | `sheng2024fairness` | `@inproceedings` (2024) | Sheng et al., *USENIX OSDI 2024*, pp. 965–982 (VTC / static RPM-TPM baseline) | 2 | Verified |
| 24 | `song2026paperorchestra` | `@article` (2026) | Song, Song, Pfister & Yoon, *arXiv:2604.05018* (5-agent PaperOrchestra architecture) | 7 | Verified |
| 25 | `lu2024aiscientist` | `@article` (2026) | Lu, Lu, Lange, Foerster, Clune & Ha, *Nature* 651:934–939, `10.1038/s41586-026-10265-5` | 4 | Verified |
| 26 | `schmidgall2025agentlab` | `@inproceedings` (2025) | Schmidgall et al., *Findings of EMNLP 2025*, pp. 8087–8126 (ACL Anthology; `84%` cost cut) | 3 | Verified |
| 27 | `panickssery2024self` | `@inproceedings` (2024) | Panickssery, Bowman & Shi, *NeurIPS 37*, `arXiv:2404.13076` | 6 | Verified |
| 28 | `goel2025greatmodels` | `@inproceedings` (2025) | Goel et al., *ICLR 2025*, `arXiv:2502.04313` | 3 | Verified |
| 29 | `little1961proof` | `@article` (1961) | Little, *Operations Research* 9(3):383–387, `10.1287/opre.9.3.383` | 4 | Verified |
| 30 | `jimenez2024swebench` | `@inproceedings` (2024) | Jimenez et al., *ICLR 2024*, `arXiv:2310.06770` | 1 | Verified |
| 31 | `tufano2024autodev` | `@misc` (2024) | Tufano et al., *arXiv:2403.08299* | 1 | Verified |
| 32 | `hong2024metagpt` | `@inproceedings` (2024) | Hong et al., *ICLR 2024*, `arXiv:2308.00352` | 1 | Verified |
| 33 | `qian2024chatdev` | `@inproceedings` (2024) | Qian et al., *ACL 2024*, pp. 15174–15186, `arXiv:2307.07924` | 2 | Verified |
| 34 | `wu2024autogen` | `@inproceedings` (2024) | Wu et al., *COLM 2024*, `arXiv:2308.08155` | 2 | Verified |
| 35 | `mei2025aios` | `@inproceedings` (2025) | Mei et al., *COLM 2025*, OpenReview `xYwQxrVzbL` (`2.1x` speedup verified) | 2 | Verified |
| 36 | `yu2022orca` | `@inproceedings` (2022) | Yu et al., *USENIX OSDI 2022*, pp. 521–538 (`36.9x` throughput verified; see `MIN-C4`) | 1 | Verified |
| 37 | `kwon2023vllm` | `@inproceedings` (2023) | Kwon et al., *ACM SOSP 2023*, pp. 611–626, `10.1145/3600006.3613165` | 1 | Verified |
| 38 | `zheng2024sglang` | `@inproceedings` (2024) | Zheng et al., *NeurIPS 37*, OpenReview `zi7x8Xy547` | 1 | Verified |
| 39 | `lin2024parrot` | `@inproceedings` (2024) | Lin et al., *USENIX OSDI 2024*, pp. 929–945, `arXiv:2405.19888` | 1 | Verified |
| 40 | `luo2026autellix` | `@inproceedings` (2026) | Luo et al., *USENIX NSDI 2026* (Agentix, formerly Autellix; PLAS/ATLAS `4x–15x` verified) | 1 | Verified |
| 41 | `pan2010lithe` | `@inproceedings` (2010) | Pan, Hindman & Asanovic, *USENIX HotPar 2010* (hart sharing verified; see `MIN-C4`) | 2 | Verified |
| 42 | `harris2014callisto` | `@inproceedings` (2014) | Harris, Maas & Marathe, *ACM EuroSys 2014*, Art. 24, pp. 1–14 (LHP verified; see `MIN-C4`) | 2 | Verified |
| 43 | `roca2026oversubscription` | `@inproceedings` (2026) | Roca & Beltran, *ACM SIGPLAN PPoPP 2026*, `10.1145/3774934.3786451` (`arXiv:2601.20435`) | 2 | Verified |
| 44 | `zheng2023mtbench` | `@inproceedings` (2023) | Zheng et al., *NeurIPS 36*, `arXiv:2306.05685` | 1 | Verified |
| 45 | `wang2024fair` | `@inproceedings` (2024) | Wang et al., *ACL 2024*, pp. 9466–9479, `10.18653/v1/2024.acl-long.511` | 1 | Verified |
| 46 | `sharma2024sycophancy` | `@inproceedings` (2024) | Sharma et al., *ICLR 2024*, OpenReview `tvhaxkMKAn` | 1 | Verified |
| 47 | `ye2025justice` | `@inproceedings` (2025) | Ye et al., *ICLR 2025*, OpenReview `3GTtZFiajM` | 1 | Verified |
| 48 | `echterhoff2024cognitive` | `@inproceedings` (2024) | Echterhoff et al., *Findings of EMNLP 2024*, pp. 12640–12653, `10.18653/v1/2024.findings-emnlp.739` | 1 | Verified |
| 49 | `tversky1974anchoring` | `@article` (1974) | Tversky & Kahneman, *Science* 185(4157):1124–1131, `10.1126/science.185.4157.1124` | 1 | Verified |
| 50 | `kim2025correlated` | `@inproceedings` (2025) | Kim, Suk, Kim et al., *ICML 2025*, PMLR 267:30764–30792 | 2 | Verified |
| 51 | `avizienis1985nversion` | `@article` (1985) | Avizienis, *IEEE TSE* SE-11(12):1491–1501, `10.1109/TSE.1985.231893` | 1 | Verified |
| 52 | `knight1986experimental` | `@article` (1986) | Knight & Leveson, *IEEE TSE* SE-12(1):96–109, `10.1109/TSE.1986.6312924` | 1 | Verified |
| 53 | `verga2024poll` | `@misc` (2024) | Verga et al., *arXiv:2404.18796* (PoLL multi-model jury) | 1 | Verified |
| 54 | `wang2025moa` | `@inproceedings` (2025) | Wang et al., *ICLR 2025*, `arXiv:2406.04692` (Mixture-of-Agents) | 1 | Verified |
| 55 | `li2024moreagents` | `@article` (2024) | Li et al., *TMLR* (2024), `arXiv:2402.05120` | 1 | Verified |
| 56 | `du2024debate` | `@inproceedings` (2024) | Du et al., *ICML 2024*, PMLR 235:11733–11763, `arXiv:2305.14325` | 1 | Verified |
| 57 | `liang2024mad` | `@inproceedings` (2024) | Liang et al., *EMNLP 2024*, pp. 17889–17904, `arXiv:2305.19118` | 1 | Verified |
| 58 | `smit2024mad` | `@inproceedings` (2024) | Smit et al., *ICML 2024*, PMLR 235:45878–45899 | 1 | Verified |
| 59 | `shinn2023reflexion` | `@inproceedings` (2023) | Shinn et al., *NeurIPS 36*, `arXiv:2303.11366` | 1 | Verified |
| 60 | `chen2024selfdebug` | `@inproceedings` (2024) | Chen et al., *ICLR 2024*, `arXiv:2304.05128` | 1 | Verified |
| 61 | `madaan2023selfrefine` | `@inproceedings` (2023) | Madaan et al., *NeurIPS 36*, `arXiv:2303.17651` | 1 | Verified |
| 62 | `huang2024cannotselfcorrect` | `@inproceedings` (2024) | Huang et al., *ICLR 2024*, `arXiv:2310.01798` | 1 | Verified |
| 63 | `kamoi2024selfcorrection` | `@article` (2024) | Kamoi et al., *TACL* 12:1417–1440, `arXiv:2406.01297` | 1 | Verified |
| 64 | `schulman2017ppo` | `@article` (2017) | Schulman et al., *arXiv:1707.06347* (PPO) | 1 | Verified |
| 65 | `w3c2018wcag21` | `@misc` (2018) | Kirkpatrick et al., *W3C Recommendation* (`https://www.w3.org/TR/WCAG21/`) | 2 | Verified |
| 66 | `byrt1993bias` | `@article` (1993) | Byrt, Bishop & Carlin, *J. Clin. Epidemiol.* 46(5):423–429, `10.1016/0895-4356(93)90018-V` | 1 | Verified |
| 67 | `feinstein1990paradox` | `@article` (1990) | Feinstein & Cicchetti, *J. Clin. Epidemiol.* 43(6):543–549, `10.1016/0895-4356(90)90158-L` | 1 | Verified |

### 3.3 Exact Citation-F1 Computation

- **Citation Precision ($P_{\mathrm{cite}}$):** $N_{\mathrm{verified}} / N_{\mathrm{cited}} = 181 / 181 = \mathbf{1.0000}$ (`67 / 67 = 1.0000` unique bibliography keys; zero hallucinated papers, zero wrong authors/years/venues/DOIs, zero claim misrepresentations).
- **Citation Recall ($R_{\mathrm{cite}}$):** $|C \cap M| / |M| = 40 / 40 = \mathbf{1.0000}$.
- **Citation-F1:**
  $$\mathrm{F1}_{\mathrm{cite}} = \frac{2\,P_{\mathrm{cite}}\,R_{\mathrm{cite}}}{P_{\mathrm{cite}} + R_{\mathrm{cite}}} = \frac{2 \times 1.0000 \times 1.0000}{1.0000 + 1.0000} = \mathbf{1.0000} \ge 0.99$$
- **`validate_bib.py` Status:** **`PASS`** (`255` canonical entries, `16/16` series citations, `0` errors).

---

## 4. Defect Register

### 4.1 Blocking Defects (`D001+`)

**None (`0` blocking defects).** Zero `D-FACT`, `D-CITE`, `D-HONESTY`, `D-BOX`, `D-OVERLAP`, `D-LOG`, or `D-GATE` triggers exist anywhere in `tk2026p03`.

### 4.2 Non-Blocking Minor Polish Register (`MIN-C*`)

| ID | File:Line | Category | Observation | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| **`MIN-C1`** | `sections/08_appendices.tex:115,119,127` | Design-system color token hygiene | Table 14 (`tab:32h_timeline`) resets `colortbl`'s rule color via `\arrayrulecolor{tkhair}\midrule\arrayrulecolor{black}` (mirroring `tk_series.sty:107,393`). Although `black` is standard `xcolor` and triggers zero `G5` violations, house rules elsewhere use `tkink` (`#15171C`). | Replace `\arrayrulecolor{black}` on lines `115`, `119`, and `127` of `sections/08_appendices.tex` with `\arrayrulecolor{tkink}` so every rule uses the exact `tk*` palette token. |
| **`MIN-C2`** | `sections/08_appendices.tex:206` & `sections/06_multi_family_paperorchestra.tex:185` | Commit-provenance precision | Table 16 (`tab:xfail_inventory`) explicitly pins `tk1` (`744e8cc0` / `14990fa5`), `glove1` (`3239eae`), and `dog1` (`27fecef` / `1dbf578`) to exact SHAs, while the `robotics-builds` row cites `989/989 tests, 106 BOM rows` without its R12 commit SHA (`177f532`; pre-18:58 R11 `569a0af` had `949` tests and later commits added more). | Append `(\texttt{177f532})` to the `robotics-builds` entry in `sections/08_appendices.tex:206` (`0 strict \texttt{xfail} (989/989 tests at \texttt{177f532}, 106 BOM rows)`). |
| **`MIN-C3`** | `sections/08_appendices.tex:24,27,28` | Notation-table cross-reference precision | In Table 12 (`tab:notation_provenance`), grouped symbol rows list `Sec.~\ref{sec:host_asymmetry}` for `$P_{\mathrm{cores}}, N_{\mathrm{cores}}$` (whereas symbolic `$N_{\mathrm{cores}}$` first appears in `Sec.~\ref{sec:two_lane_formulas}`, `03_two_lane_capacity_model.tex:84`) and `Eqs.~\eqref{eq:verif_cap}, \eqref{eq:resident_mem}` for `$t_{\mathrm{BLAS}}$` and `$m_V, m_R$` (previewed inline in Fig. 1 caption and `Sec.~\ref{sec:host_asymmetry}`). | Rename the final column header of Table 12 (`sections/08_appendices.tex:21`) from `First use` to `Defining ref.` (or add `Sec.~\ref{sec:two_lane_formulas}` on line `24`). |
| **`MIN-C4`** | `_design_system/master_references.bib:523,592,647` | Optional bibliography identifiers | Three classic `@inproceedings` entries (`yu2022orca`, `pan2010lithe`, `harris2014callisto`) have verified authors, titles, venues, and pages/years (`validate_bib.py`: `PASS`), but omit optional `doi`/`url` fields that the other 64 cited entries include. | Optionally add `url = {https://www.usenix.org/conference/osdi22/presentation/yu}` to `yu2022orca`, `url = {https://www.usenix.org/legacy/event/hotpar10/tech/full_papers/Pan.pdf}` to `pan2010lithe`, and `doi = {10.1145/2592798.2592807}` to `harris2014callisto`. |

---

## 5. Calibrated Axis Scores (`A6`, `A7`, `A8`) & Adversarial Survival Log

### Axis A6 — Factual, Numerical & Code/CAD Parity: **9.8 / 10**
- **Justification:** Every one of the 8 equations, Proposition 1, all 17 tables (`67` audited data rows + Table 17 font audit), all 5 figures, both JSON manifests, `1,453` ledger rows, `625`/`643` council dispatch rows, `606` report files (`10,888`–`51,437 B`), `40`/`48` PaperOrchestra task rows, IEC binary vs decimal unit conversions (`0.00%`–`0.16%` page-rounding reconciliation), and git repository SHAs (`dc9dab3`, `336cc74`, `764b939`, `be72db4`, `55b916e`, `744e8cc0`, `14990fa5`, `3239eae`, `27fecef`, `1dbf578`, `177f532`) matched primary artifacts without a single numerical or factual discrepancy.
- **`to_reach_10`:** Pin the `robotics-builds` `989/989` test count in Table 16 explicitly to commit `177f532` (`MIN-C2`) and rename Table 12's final column header from `First use` to `Defining ref.` (`MIN-C3`).

### Axis A7 — Citation-F1 & Scholarly Grounding: **10.0 / 10**
- **Justification:** Following `_design_system/visual_rubric.md` §8 piecewise mapping, $\mathrm{F1}_{\mathrm{cite}} = 1.0000 \ge 0.98$ (`P = 181/181 = 1.0000`, `R = 40/40 = 1.0000`) and `validate_bib.py` passes with `0` errors across all `255` canonical entries (`16/16` series citations). Recent preprint upgrades (e.g., `lu2024aiscientist` updated to *Nature* 2026 `10.1038/s41586-026-10265-5`; `luo2026autellix` updated to Agentix *USENIX NSDI 2026*; `xia2025agentless` at *PACMSE/FSE 2025*) and domain-specific comparators (`sheng2024fairness`, `roca2026oversubscription`, `song2026paperorchestra`) are cited with exact quantitative fidelity.
- **`to_reach_10`:** Already at `10.0 / 10` per the deterministic `F1 >= 0.98` rubric formula; optional polish is adding `url`/`doi` links to the three venue-complete systems papers in `MIN-C4`.

### Axis A8 — Adversarial Rigor & Limitation Honesty: **9.7 / 10**
- **Adversarial Attack-and-Survival Audit (`visual_rubric.md` §9):** Five strongest technical/methodological attacks were tested against `tk2026p03`:
  1. *Attack 1 — Observational slice-mix confounding in the 32-hour P1–P4 campaign (`P2` vs `P4` latency drop could merely reflect easier late-campaign slices rather than two-lane separation):* **Survived.** Section 5.3 (`05_empirical_scaling_evaluation.tex:172-182`) anticipates this exact attack and runs a matched-slice control restricted to the 6 slices active in both `P2` (`n = 113`) and `P4` (`n = 136`), demonstrating an even sharper `-42.6%` p90 latency drop (`59.35 -> 34.08 min`) while explicitly labeling the campaign observational (`07_limitations_and_conclusion.tex:12-17`).
  2. *Attack 2 — Unobserved gateway rate-limit parameters ($R_{\mathrm{RPM}} = 100$ is an illustrative instantiation rather than a provider-disclosed contract, and `launchedAt -> mtime` includes file-I/O jitter):* **Survived.** Section 3.3 (`03_two_lane_capacity_model.tex:118-121`) and Section 7.1 (`07_limitations_and_conclusion.tex:19-24`) explicitly state that the enterprise gateway does not publish $R_{\mathrm{RPM}}$, prove that the $50\times$ TPS and $6\times$ $L^{\star}$ ratios are algebraically invariant to $R_{\mathrm{RPM}}$ ($R_{\mathrm{RPM}}$ cancels), and disclose the `${\ge}2500\text{ B}$` single-attempt `mtime - launchedAt` estimator (`05_empirical_scaling_evaluation.tex:142-146`).
  3. *Attack 3 — Deterministic fluid-queue assumption in Proposition 1 ignores bursty arrivals, heavy-tailed Opus stragglers, and stochastic token variance:* **Survived.** Proposition 1 states its deterministic/fluid assumptions explicitly (`03_two_lane_capacity_model.tex:131-145`), Section 5.4 (`Table 9`) quantifies empirical seat variance (`Opus 5.5` straggler in `59.6%` of triplets), and Section 7.1 (`07_limitations_and_conclusion.tex:25-32`) explicitly bounds Proposition 1 against $G/G/c$ Kingman variance terms and heavy-tailed arrivals.
  4. *Attack 4 — Single-host Apple Silicon scope (`M4 Pro`, `24.0 GiB` unified memory, macOS `NSApplicationActivationPolicyProhibited`) may not generalize to Linux NUMA servers or discrete-VRAM GPUs:* **Survived.** Section 7.1 (`07_limitations_and_conclusion.tex:12-17,33-38`) explicitly scopes empirical constants (`M_OS`, `m_V`, `alpha_V`) to the single `24.0 GiB` Apple Silicon host, notes discrete PCIe GPU VRAM needs a separate $\mathcal{L}_V$ term, and isolates `I3` as macOS Cocoa/Tcl-Tk 9 specific while Linux uses `Xvfb`/headless Wayland.
  5. *Attack 5 — Self-referential LLM authoring/auditing bias and pre-fabrication status of downstream Volumes II–IV:* **Survived.** Unedited `\tkhardwarestatement[monograph]` appears prominently on page 2, Section 6.5 (`06_multi_family_paperorchestra.tex:189-193`) explicitly distinguishes logged Wave 1a–1c orchestration (`48` tasks) from the Wave 4 release gate, and Section 7.1 (`07_limitations_and_conclusion.tex:39-47`) explicitly discloses cross-family self-preference limits (`panickssery2024self`) and zero physical robot hardware fabrication.
- **Substantive Open Objections Remaining:** `0`.
- **`to_reach_10`:** Add a one-paragraph Kingman $G/G/c$ waiting-time upper-bound corollary quantifying how empirical `Opus 5.5` service-time coefficient of variation ($c_s^2$) shifts $L_{\max}$ safety margin $\rho_Q = 0.80$ near $N \approx L^{\star}$, and execute a controlled randomized A/B replay of pinned vs unpinned $\mathcal{L}_V$ workers on identical commits.

---

## 6. Explicit Convergence Gate Decision

Checking all five convergence criteria from `_design_system/visual_rubric.md` §10 and task instructions:
1. `A6 = 9.8 >= 9.5` — **PASS**
2. `A7 = 10.0 >= 9.5` — **PASS**
3. `A8 = 9.7 >= 9.5` — **PASS**
4. `Citation-F1 = 1.0000 >= 0.99` (`validate_bib.py`: `PASS`) — **PASS**
5. `Blocking defects = 0` (`G1`–`G10`: `10/10 PASS`) — **PASS**

**Final Verdict:** **`CONVERGED`**
