# Blind Round 3 Forensic Evidence, Math, Code-Parity & Citation-F1 Audit — `Carbon` Seat (`tk2026p03`)

- **Paper ID:** `tk2026p03` (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`)
- **Title:** *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra: Queueing-Theoretic Capacity Bounds, macOS Compute Isolation, and Role-Specialized Automated Monograph Synthesis*
- **Reviewed Commit SHA:** `181f51da3daaa14862d1387014be26ce0ac126b4`
- **Panel Seat & Model Family:** `Carbon` (`Gemini 4 Carbon`, High — Google Gemini 4 family)
- **Owned Rubric Axes:**
  - **A6 (weight `0.20`):** Evidence fidelity, reproducibility, and hardware honesty
  - **A7 (weight `0.10`):** Citation accuracy and coverage (`Citation-F1`)
  - **Automated Pre-Gates:** `G1`–`G10`
- **Blindness Attestation:** Strictly blind pass. Zero files inside `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/reviews/` were listed, opened, or read prior to or during this audit. Zero `.tex`, `.bib`, `figures/*`, or robot repository files were modified.

---

## 1. Executive Scorecard & Convergence Verdict

| Metric / Gate | Result | Threshold / Requirement | Status |
|---|---|---|---|
| **Automated Pre-Gates (`G1`–`G10`)** | **10 / 10 PASS** | All 10 mechanical gates pass | **PASS** |
| **Axis A6 (Evidence, Reproducibility & Hardware Honesty)** | **9.8 / 10.0** | `>= 9.5` (and `>= 9.0` rubric floor) | **PASS** |
| **Axis A7 (Citation Accuracy & Coverage / Citation-F1)** | **10.0 / 10.0** | `>= 9.5` (`F1 = 1.0000 >= 0.98`) | **PASS** |
| **Citation-F1 (`P / R / F1`)** | **`1.0000 / 1.0000 / 1.0000`** (`181/181`, `52/52`) | Exact fraction evaluation; `0` fabricated | **PASS** |
| **Open Blocking Defects (`D-FACT`, `D-CITE`, `D-HONESTY`, `D-BOX`, `D-OVERLAP`, `D-LOG`, `D-GATE`)** | **`0`** | `0` open blocking defects | **PASS** |
| **Carbon Seat Convergence Verdict** | **`CONVERGED`** | `A6 >= 9.5`, `A7 >= 9.5`, `0` blocking defects, `G1`–`G10` PASS | **`CONVERGED`** |

---

## 2. Automated Pre-Gate Audit (`G1`–`G10`)

Every pre-gate from `_design_system/visual_rubric.md` (Section 6) was executed programmatically across `main.tex`, `sections/*.tex`, `main.log`, `main.blg`, `main.bbl`, `main.pdf` (including zlib/Flate-decompressed object and content streams), `figures/*`, `sections/manifest.json`, `figures/figure_manifest.json`, `_design_system/tk_series.sty`, `_design_system/tk_plot_style.py`, and `_design_system/master_references.bib`.

| Gate | Status | Forensic Verification Detail |
|---|---|---|
| **G1 Build** | **PASS** | `main.log` (`1,734` lines, `47` pages, `1,428,352` XDV bytes) has `0` TeX errors (`^!`), `0` `Warning` lines, `0` `Overfull \[hv]box`, `0` `Underfull \[hv]box`, and `0` `Missing character` lines; `main.blg` has `0` warnings/errors; clean ephemeral `tectonic --keep-logs main.tex` rebuild exits `0` with `0` `warning:`/`error:` lines; neither `main.tex` nor `sections/*.tex` modifies `\hfuzz`, `\hbadness`, or `\vbadness`; local `tk_series.sty` is byte-identical to `_design_system/tk_series.sty`. |
| **G2 Figures** | **PASS** | All 5 figures sit on the `6.50 in` wide tier at native unscaled dimensions: Fig. 1 (`6.50 x 3.25 in` hero, inline TikZ in `sections/01_introduction.tex:35-220` + standalone mirror), Fig. 2 (`6.50 x 3.45 in`), Fig. 3 (`6.50 x 2.85 in`), Fig. 4 (`6.50 x 5.15 in`), and Fig. 5 (`6.50 x 3.20 in` inline TikZ in `sections/06_multi_family_paperorchestra.tex:54-140` + `6.50 x 3.30 in` standalone mirror). All 5 PNGs are `600 dpi` (`3900 px` wide), pure `RGB` (`mode=RGB`, zero alpha), zero JPEGs, zero `/SMask` transparency across all 5 figure PDFs and `main.pdf` (`smask_all = 0`), and zero `scale=`, `height=`, or `\resizebox` directives. |
| **G3 Paths** | **PASS** | Zero matches of the rubric G3 regex `(^|[\s{(\["'=,/])(/(Users|Volumes|home|root|private|tmp|var|opt|mnt)/|~/|[A-Za-z]:[\\/])` and zero operator/workstation username tokens across `main.tex`, `sections/*.tex`, `paper_meta.json`, `sections/manifest.json`, `figures/figure_manifest.json`, `figures/*.py`, `main.bbl`, `_design_system/master_references.bib`, PNG chunks, and all Flate-decompressed streams and metadata of `main.pdf` and `figures/*.pdf`. All `\input` and `\tkwidegraphic` paths are strictly paper-relative. |
| **G4 Lexicon** | **PASS** | Zero hits across all 35 banned lexicon terms/phrases (`delve`, `tapestry`, `testament`, `groundbreaking`, `revolutionary`, `cutting-edge`, `game-changer`, `paradigm shift`, `seamless`, `pivotal`, `myriad`, `holistic`, `synergy`, `showcase`, `meticulous`, `"it is worth noting"`, `"in the realm of"`, `"plays a crucial role"`, etc.) and zero hits for G4 leakage/internal harness terms (`Lane A`, `Lane B`, `pstack`, `LLM-smell`, `"as an AI"`, internal provider IDs, or internal hostnames) across `.tex`, manifests, `.py`, and extracted `main.pdf` text. |
| **G5 Palette** | **PASS** | `.tex` uses exclusively house `tk` tokens (`tkink`, `tkslatedeep`, `tkslate`, `tkhair`, `tktint`, `tkpaper`, `tkcobalt`, `tkvermilion`, `tkgreen`). Every standalone PDF figure's `/Creator` metadata is `'tk_plot_style 1.0 (Total Kinematics Technical Series)'`. Zero occurrences of banned hex codes `6366F1`, `8B5CF6`, or `FBF9F5` appear anywhere in sources or decompressed PDF streams. |
| **G6 Honesty** | **PASS** | `main.tex:43-45` places `\begin{tkhonesty}\tkhardwarestatement[monograph]\end{tkhonesty}` directly before `\input{sections/01_introduction}` (verified visually on `pages/page_02.png`). Paper 03 contains zero CAD plates (`0` `tkplate` floats). Every occurrence of `measured` or `printed` in `.tex` refers strictly to macOS host telemetry, printed manuscript table quantiles, or the explicit negation `"no physical robot hardware ... has been ordered, fabricated, printed, machined, wired, or bench-tested"`. |
| **G7 Cross-refs** | **PASS** | `66` `\label` definitions across `sections/*.tex`; every figure (`5/5`), table (`17/17`), equation (`8/8`), proposition (`1/1`), and `tkinvariant` (`4/4`) is cited at least once via `\ref`, `\eqref`, or `\cref`. Zero missing labels (`missing = set()`), zero `??` tokens in `main.pdf`, and zero `\tkplaceholder` commands remain. |
| **G8 Style audit** | **PASS** | `python3 _design_system/tk_plot_style.py --audit` exits `0` (`73 checks, 0 failed`), verifying CIEDE2000, Machado CVD matrices, WCAG 2.1 contrast floors, palette parity with `tk_series.sty`, and plate tone ramps. |
| **G9 Bibliography** | **PASS** | `python3 _design_system/validate_bib.py` exits `0` (`STATUS: PASS`, `255` unique canonical entries, `16/16` series self-citations, `0` duplicate keys, `0` semantic DOI/eprint/title duplicates, pure 7-bit ASCII, `0` path leaks). All `67` unique `\cite*` keys in `sections/*.tex` resolve cleanly in `master_references.bib` and `main.bbl`. |
| **G10 Fonts** | **PASS** | `Table 17` (`\tkfontreport` in `sections/08_appendices.tex:241`, verified visually on `pages/page_47.png`) resolves `Libertinus Serif`, `Libertinus Serif Display`, `Inter`, `Inconsolata (zi4)`, and `Libertinus Math`. `main.log` contains `0` `tk_series Info: ... not found` fallback lines, and PDF font inspection confirms `0` Type 3 fonts across `main.pdf` and all 5 figure PDFs (`100%` embedded OpenType/TrueType `Inter` in figures). |

---

## 3. Axis A6 Audit: Evidence Fidelity, Math, Code-Parity & Hardware Honesty

**Score: `9.8 / 10.0`** (`weakest_section`: `Appendix D / auxiliary section manifest`)

### 3.1 Equation-by-Equation & Analytical Derivation Audit

All 8 numbered equations and Proposition 1 were checked algebraically, dimensionally, and numerically:

1. **Eq. (1) (`sections/03_two_lane_capacity_model.tex:61-63`, `eq:total_concurrency`):** $W_{\mathrm{total}} = W_{\mathrm{compute}} + W_{\mathrm{LLM}}$. Disjoint two-semaphore worker count identity; exact.
2. **Eqs. (2)–(3) (`03_two_lane_capacity_model.tex:66-69`, `eq:verif_cap`, `eq:reason_cap`):**
   - $W_{\mathrm{compute}}^{\mathrm{cap}} = \min(P_{\mathrm{cores}}, \lfloor f_V R_{\mathrm{GiB}} / M_{\mathrm{peak}} \rfloor)$ at $P_{\mathrm{cores}} = 5$, $R_{\mathrm{GiB}} = 24.0$, $f_V = 0.35 \implies 0.35 \times 24.0 = 8.40\text{ GiB}$:
     - $M_{\mathrm{peak}} = 1.00\text{ GiB} \implies \min(5, \lfloor 8.40 \rfloor) = 5$ (matches line 89).
     - $M_{\mathrm{peak}} = 1.40\text{ GiB} \implies \min(5, \lfloor 6.00 \rfloor) = 5$ (matches line 89).
     - $M_{\mathrm{peak}} = 2.00\text{ GiB} \implies \min(5, \lfloor 4.20 \rfloor) = 4$ (matches line 89).
     - $M_{\mathrm{peak}} = 2426.5\text{ MiB} = 2.3696\text{ GiB} \implies 8.40 / 2.3696 = 3.5449 \implies \min(5, \lfloor 3.54 \rfloor) = 3$ (matches lines 90–91 and `08_appendices.tex:52`).
     - Unit-base invariance (`08_appendices.tex:51-52`): binary `2426.5 / 1024 = 2.3696 GiB` ($\lfloor 3.54 \rfloor = 3$), decimal `2426.5e6 / 2^30 = 2.2599 GiB` ($\lfloor 3.72 \rfloor = 3$), rounded `2.43 GiB` ($\lfloor 3.46 \rfloor = 3$). Exact to two decimals in all three cases.
   - $W_{\mathrm{LLM}}^{\mathrm{cap}} = \min(\lfloor f_L L^{\star} \rfloor, \lfloor f_R R_{\mathrm{GiB}} / m_R^{\mathrm{plan}} \rfloor)$ at $f_R = 0.40 \implies 9.60\text{ GiB}$ and $m_R^{\mathrm{plan}} = 0.10\text{ GiB}$ (`102.4 MiB`) $\implies \lfloor 9.60 / 0.10 \rfloor = 96$ agents; ties $\lfloor 0.80 \times 120.0 \rfloor = 96$ at `120 RPM`, $W_{\mathrm{turn}} = 60\text{ s}$ (`tab:rpm_batching_grid` note `b`). Exact.
3. **Eq. (4) (`03_two_lane_capacity_model.tex:75-81`, `eq:resident_mem`):** Additive decomposition of $M_{\mathrm{resident}}(W_{\mathrm{compute}}, W_{\mathrm{LLM}})$ across OS/page-cache baseline, $t_{\mathrm{BLAS}}$-parameterized $\mathcal{L}_V$ arenas, and page-compressed $\mathcal{L}_R$ processes. Consistent with macOS `16 KiB` VM compression telemetry.
4. **Eq. (5) (`03_two_lane_capacity_model.tex:109-113`, `eq:rpm_little`):** $\mathrm{TPS}_{\mathrm{eff}} = \mathrm{RPM}_{\mathrm{cap}} \cdot \overline{T}_{\mathrm{tok/req}} / 60$ and $L^{\star} = (\mathrm{RPM}_{\mathrm{cap}} / 60) \cdot W_{\mathrm{turn}}$. Dimensional check: $(\text{req}/\text{min}) \cdot (\text{tok}/\text{req}) / (60\text{ s}/\text{min}) = \text{tok}/\text{s}$; $(\text{req}/\text{s}) \cdot \text{s} = \text{dimensionless concurrency}$. Every cell of `tab:rpm_batching_grid` (Panels A & B, lines 155–174) matches exact evaluation (`300 -> 500 TPS`, `16.7 / 13`; `1500 -> 2500 TPS`, `50.0 / 40`; `6000 -> 10000 TPS`, `80.0 / 64`; `15000 -> 25000 TPS`, `100.0 / 80`; `25000 / 500 = 50x` TPS gain; `100.0 / 16.667 = 6.0x` $L^{\star}$ gain; `60 RPM`: `10.0/8, 30.0/24, 48.0/38, 60.0/48`; `120 RPM`: `20.0/16, 60.0/48, 96.0/76, 120.0/96`).
5. **Eqs. (6)–(7) & Proposition 1 (`03_two_lane_capacity_model.tex:121-146`, `eq:convoy_delay`, `eq:task_turnaround`, `prop:queue_dominance`):**
   - $\overline{W}_{\mathrm{wait}}(N) = \max(0, 60N/\mathrm{RPM}_{\mathrm{cap}} - W_{\mathrm{turn}}) = W_{\mathrm{turn}} \max(0, N/L^{\star} - 1)$ since $60/\mathrm{RPM}_{\mathrm{cap}} = W_{\mathrm{turn}}/L^{\star}$. Exact algebraic identity.
   - $T_{\mathrm{task}}(N, K) = K (W_{\mathrm{turn}} + \overline{W}_{\mathrm{wait}}(N)) = K W_{\mathrm{turn}} \max(1, N/L^{\star})$. Exact.
   - Proof explicitly states stationary flow conservation and deterministic fluid pacing for $\overline{W}_{\mathrm{wait}}(N_0) = 0$ while qualifying stochastic burst absorption via $N_0 \in [0.65 L^{\star}, 0.85 L^{\star}]$.
   - `1000`-agent mega-swarm numerical evaluation (`03_two_lane_capacity_model.tex:186-190`): At `100 RPM`, $K = 20$, $W_{\mathrm{turn}} \in [45, 60]\text{ s} \implies L^{\star} \in [75, 100]$, $0.80 L^{\star} \in [60, 80]$, unthrottled $K W_{\mathrm{turn}} \in [900, 1200]\text{ s} = [15.0, 20.0]\text{ min}$. At $N = 1000$, cycle $60 \times 1000 / 100 = 600\text{ s}$ (`10.0 min`), $\overline{W}_{\mathrm{wait}}(1000) \in [540, 555]\text{ s}$ (`9.0–9.25 min`), $T_{\mathrm{task}}(1000, 20) = 20 \times 600\text{ s} = 12000\text{ s} = 200\text{ min}$ (`3.333 h`), exact convoy factor $200 / 20 = 10.0\times$ to $200 / 15 = 13.33\times$ (`10.0x–13.3x` printed, correcting the raw dossier's rough `11x–16x` note!), working set $1000 \times 61.1\text{ MiB} / 1024 = 59.668\text{ GiB}$ (`59.7 GiB` / `~60 GiB`), and $1000 / 4000 = 25\%$ of `ulimit -u`. Every single number is exact.
6. **Eq. (8) (`sections/06_multi_family_paperorchestra.tex:197-205`, `eq:hill_climb_gate`):** Well-typed conjunction over strict lexicographic defect-tuple decrease $E(\mathcal{P}^{(k+1)}) <_{\mathrm{lex}} E(\mathcal{P}^{(k)})$ (which on non-negative integer triples $E = (e_{\mathrm{crit}}, e_{\mathrm{maj}}, e_{\mathrm{min}}) \in \mathbb{N}_0^3$ guarantees $e_{\mathrm{crit}}^{(k+1)} \le e_{\mathrm{crit}}^{(k)}$ and termination in finite steps), log-warning monotonicity $|D_{\mathrm{log}}^{(k+1)}| \le |D_{\mathrm{log}}^{(k)}|$, and step bound $k < K_{\max}$.

### 3.2 Table, Telemetry, Dossier & Live-Repository Cross-Verification

Every table (`Tables 1`–`17`) and repository reference was verified directly against `paper1-blind-council-scaling/evidence/scaling_telemetry.json`, `paper1-blind-council-scaling/evidence/orthogonality_stats.md`, `vol1-multi-agent/p01-blind-councils/evidence/carbon_vol1_audit.md`, `_design_system/master_references_audit.md`, and read-only `git` queries across all 6 repositories (`tk1`/`robot`, `hand1`/`tkhand`, `glove1`, `dog1`, `robotics-builds`, `site`/`totalkinematics.tech`):

- **Host Baseline & IEC Binary Harmonization (`Tables 1, 5, 6, 13`):**
  - `24.0 GiB = 25,769,803,776 B` (`24 * 2^30` exact); `130 / 4000 = 3.25%`; `74.60 / 15 = 4.973x` (`4.97x`).
  - Top-5 $\mathcal{L}_V$ single processes (`2426.5, 1818.2, 1389.7, 865.0, 598.6 MiB` = `2.37, 1.78, 1.36, 0.84, 0.58 GiB`) and `1.0–2.87` cores match `scaling_telemetry.json:66-80`.
  - IEC binary unit harmonization (`tab:host_sweep`, `tab:host_snapshots`, `tab:unit_reconciliation`): Converting raw decimal `GB * 1000 / procs` readings (`127.5, 97.1, 73.6, 59.7`) in `scaling_telemetry.json:356-396` to exact IEC binary `GiB * 1024 / procs` yields `P2 = 130.56 -> 130.6 MiB` (`0.03%` error), `P3 = 99.44 -> 99.4 MiB` (`0.04%`), `P4 = 75.38 -> 75.4 MiB` (`0.02%`), `P5 = 61.12 -> 61.1 MiB` (`0.03%`), alongside `P1 = 115.0 MiB` (`18 * 115.0 / 1024 = 2.0215 GiB` vs `2.02 GiB`, `0.07%` error, with footnote `a` transparently disclosing the raw `~2.10 GiB` operator summary), `S1 = 85.2 MiB` (`0.16%`), and `S2 = 100.1 MiB` (`0.02%`). Asymmetry ratios `2426.5 / 130.6 = 18.58x` (`18.6x`), `2426.5 / 100.1 = 24.24x` (`24.2x`), `2426.5 / 85.2 = 28.48x` (`28.5x`), `2426.5 / 61.1 = 39.71x` (`39.7x`), RSS compression `(61.1 - 130.6) / 130.6 = -53.22%` (`53.2%`), and load drop `(10.44 - 20.43) / 20.43 = -48.90%` (`48.9%`) are 100% consistent across abstract, body, tables, and figures.
- **Workstation Invariants & Transport Reliability (`Tables 3 & 4`, `04_workstation_invariants.tex`):**
  - Campaign adoption counts `50/606 (8.3%)` (+ `5/101` fixer), `372/606 (61.4%)`, `336/606 (55.4%)`, `165/606 (27.2%)`, `542/625` post-cutoff blind dispatches (`15:37:13 EST`), and `0` SHA mismatches across `193` triplets match `scaling_telemetry.json:563, 2337-2355` and `orthogonality_stats.md:14`.
  - Direct git verification of `hand1` (`tkhand`) commit `dc9dab3` confirms `tests/conftest.py` is `111` lines (`1–111`), defines `pytest_configure()` and `install_macos_background_tk()`, calls `self.withdraw()`, loads `libobjc.dylib` via `ctypes`, dispatches `setActivationPolicy:` `2` (`NSApplicationActivationPolicyProhibited`), and guards on `getattr(self, "_tkloaded", False)`.
  - `Table 4` (`tab:provider_reliability`): All 8 ledger rows sum to `515 + 449 + 224 + 108 + 95 + 29 + 28 + 5 = 1453` runs (`Other routes: 28 = 16 other + 12 opencode_other`, `20/28 = 71.4%`); every row's `Acc + Fix + Esc + Disc + Oth == Runs`; legacy proxy failure breakdown `25 + 12 + 5 + 3 + 8 = 53 = 95 - 42` (`47.2%, 22.6%, 9.4%, 5.7%, 15.1%`); `16 / 625 = 2.56%` and `16 / 643 = 2.49%`. Exact.
- **Empirical Campaign Tables (`Tables 7, 8, 9, 14, 15`, `05_empirical_scaling_evaluation.tex` & `08_appendices.tex`):**
  - `Table 7` (`tab:slice_latency_profile`): All 13 slices match `scaling_telemetry.json:907-1235` digit-for-digit (`sum(Disp) = 625`, `sum(n) = 584`, `sum(retries) = 4+4+5+3 = 16`; uncensored `30.36 / 33.96 / 52.85 min`; `< 2.0 h` sensitivity `n = 577`, `30.19 / 32.78 / 50.99 min`; CAD/control vs firmware median ratio `34.65 / 25.55 = 1.36x` to `43.15 / 24.93 = 1.73x`, matching `1.4x–1.7x`).
  - `Table 8` (`tab:four_phase_natural_experiment`) & `Table 14` (`tab:32h_timeline`): All 32 hourly rows match `scaling_telemetry.json:1236-1721` (`sum(Seats) = 625`, `sum(Batches) = 212`, `sum(Done) = 584`; phase `n` sums `256 + 47 + 150 + 131 = 584`; Phase 4 vs Phase 2 deltas `+33.2%` median, `+53.9%` mean, `+74.3%` p90, `6/7 = 85.7%` tails). Phase 2 (`48` launched: `21 tk1 [43.8%], 15 hand1 [31.2%], 6 glove1 [12.5%], 6 dog1 [12.5%], 0 robotics-builds`) and Phase 4 (`135` launched: `42 tk1 [31.1%], 27 hand1 [20.0%], 24 glove1 [17.8%], 24 dog1 [17.8%], 18 robotics-builds [13.3%]`) repository-mix disaggregation in `05_empirical_scaling_evaluation.tex:202-203` recomputes identically from `hourly_timeline`.
  - `Table 15` (`tab:tail_outliers`): All 7 `>= 7200 s` tail outliers match `scaling_telemetry.json:2018-2089` in slice, round, seat, phase, duration (`8892.2/60 = 148.20`, `8337.3/60 = 138.95`, `7915.9/60 = 131.93`, `7806.0/60 = 130.10`, `7448.4/60 = 124.14`, `7287.5/60 = 121.46`, `7255.5/60 = 120.92 min`), launch timestamp, and exact report byte sizes (`10,888; 18,978; 30,477; 16,137; 27,271; 18,750; 51,437 B`).
  - `Table 9` (`tab:seat_straggler_barrier`): Matches `scaling_telemetry.json:1974-2017, 2090-2146` (`196 + 194 + 194 = 584`; `N = 188` complete triplets; `154/188 = 81.9%`, `10/188 = 5.3%`, `18/188 = 9.6%`, `66/188 = 35.1%`, `16/188 = 8.5%`, `112/188 = 59.6%`; `32.00 / 21.60 = 1.48x`, `36.47 / 21.60 = 1.69x`; Opus `3304` vs Neon `2085` vs Carbon `2242` words and `10/10` blind dual-Gemini rounds blocked by Opus match `orthogonality_stats.md:25` and `scaling_telemetry.md:253`).
  - **Post-Snapshot Operational Delta (`05_empirical_scaling_evaluation.tex:247-254`):** Verified against git commits and `carbon_vol1_audit.md:51-101`: `625 -> 643` dispatches (`627` unique, `16` retries = `2.49%`), `590 -> 601` unique logged reviews, `hand1/cad-guide` R14 (`764b939`, `9/9/9`), `hand1/firmware-app` R32 (`336cc74`, `732 insertions(+), 2485 deletions(-)` = `-1753` net lines vs `dc9dab3` verified directly via `git diff --shortstat dc9dab3 336cc74`), `glove1/firmware-app` R33 (`be72db4`, `10/10/8`, 11th consecutive Opus sole block), and `po-wave1c-carbon-audit` (`+8` Carbon agents at `19:28:32 EST`, `40 -> 48` tasks).
- **PaperOrchestra & Strict-`xfail` Portfolio Inventory (`Tables 10, 11, 16`, `06_multi_family_paperorchestra.tex` & `08_appendices.tex`):**
  - Master bibliography consolidation numbers (`290` raw entries `- 25` exact collisions `- 10` semantic split-key duplicates `= 255` canonical entries; `7` quarantine guards `Q-BIB-01`..`Q-BIB-07`; `16` Volume I discrepancy catches) match `_design_system/master_references_audit.md:10-18, 108-116` and `carbon_vol1_audit.md:24-41` exactly.
  - `Table 11` & `Table 16` (`tab:xfail_inventory`): `5 + 10 + 14 = 29` open strict-`xfail` items (`5` in Vol. II `tk1`, `24 = 10 + 14` in Vol. III `glove1 + dog1`, `0` in `hand1`, `robotics-builds`, and `site`), `512/512` CAD/guide and `321/321` firmware/app tests in `hand1` (`p09`/`p10` dossiers), `989/989` tests in `robotics-builds` (`p15` audit), and `106` BOM rows across `builds/*/*.csv` (`13 + 13 + 26 + 11 + 10 + 15 + 18 = 106` verified directly across `robotics-builds/builds/*/*.csv`).
- **Figure Data & SHA-256 Parity (`figures/*`):**
  - All 5 PDF and 5 PNG files match the SHA-256 digests recorded in `figures/figure_manifest.json` (`10/10` exact hash matches) with `0` layout audit problems (`problems = []` on all 5 figures), and every plotted series/constant in `figures/p03_common.py` matches `sections/*.tex` and `scaling_telemetry.json`.

### 3.3 Non-Blocking Minor/Trivial Findings on A6 (`-0.2` total $\implies$ `9.8`)

1. **`sections/manifest.json:24-296, 257, 301` (`-0.1`, trivial auxiliary manifest drift):** The uncompiled authoring sidecar `sections/manifest.json` lists `"sec:ethics_repro"` under `07_limitations_and_conclusion.tex` `labels_defined` (`line 257`), whereas `sections/07_limitations_and_conclusion.tex:73` uses `\section*{Ethics, LLM-use disclosure, and reproducibility}` without a `\label` (zero `\ref`/`\cref` calls reference it, so `main.log` has zero warnings). Likewise, `sections/manifest.json` `word_count` fields (`total_word_count: 19292`) reflect an earlier pre-tightening draft, and `figures[0].asset_path` (`line 301`) lists `figures/fig_two_lane_paperorchestra_hero.pdf` whereas `main.pdf` compiles Figure 1 natively via inline TikZ in `sections/01_introduction.tex:35-220` (accurately noted in `figures/figure_manifest.json:156` and `sections/08_appendices.tex:255`).
2. **`sections/08_appendices.tex:198, 209-214` (`tab:xfail_inventory`, p. 46, `-0.1`, trivial branch-provenance specificity):** While `tk1` (`tnote{b}`, `line 228`) explicitly pins branch commit SHA `744e8cc0` (`audit20261207/tk1-cad-spec-r12`: `5` items, `4` decorators) versus `14990fa5` (`6` items, `5` decorators), the `glove1` (`10` items, `8` decorators) and `dog1` (`14` items, `12` decorators) rows say `"Audited directly from repository HEAD trees"` without naming the audited slice-branch commits (`3239eae` on `audit20261207/glove1-cad-docs-r11` and `27fecef` on `audit20261207/dog1-cad-docs-r10`, whereas `dog1` `main` at `1dbf578` prior to merging the R6–R10 CAD audit branch carries `7` decorators). All counts and item descriptions match the audited slice branches `3239eae` and `27fecef` (`carbon_vol1_audit.md:277-278`) 100%.

- **To reach 10.0 on A6:** Synchronize `sections/manifest.json` (`labels_defined`, `word_count`, and `figures[0].asset_path`) with the final `.tex` files, and append the audited slice-branch SHAs (`3239eae` for `glove1/cad-docs` R11 and `27fecef` for `dog1/cad-docs` R10, mirroring `744e8cc0` in `tnote{b}`) to `tab:xfail_inventory`.

---

## 4. Axis A7 Audit: Exhaustive Citation-F1 Verification

**Score: `10.0 / 10.0`** (`weakest_section`: `none`)

### 4.1 Exact Citation-F1 Accounting (`visual_rubric.md` Section 8)

- **Total `\cite*` key instances across `main.tex` and `sections/00..08.tex`:** **`181` instances** across **`67` unique canonical BibTeX keys** (`103` instances across `52` external peer-reviewed/archival/preprint/standard works + `78` instances across `15` sibling series monographs `tk2026p01`, `tk2026p02`, `tk2026p04`–`tk2026p16`).
  - Per-section instance breakdown: `00_meta_and_abstract.tex` (`0`), `01_introduction.tex` (`46`), `02_related_work.tex` (`50`), `03_two_lane_capacity_model.tex` (`12`), `04_workstation_invariants.tex` (`8`), `05_empirical_scaling_evaluation.tex` (`11`), `06_multi_family_paperorchestra.tex` (`38`), `07_limitations_and_conclusion.tex` (`4`), `08_appendices.tex` (`12`). Sum = `46 + 50 + 12 + 8 + 11 + 38 + 4 + 12 = 181`.
- **Verified instances:** **`181 / 181`** (`0` fabricated works, `0` wrong DOIs/URLs, `0` author/title/venue/year mismatches, `0` unsupported or distorted citing claims).
  - *Sensitivity note on inline URL/DOI fields:* Three classic systems `@inproceedings` entries in `master_references.bib` (`yu2022orca` [1 instance], `pan2010lithe` [2 instances], `harris2014callisto` [2 instances]) intentionally omit `doi`/`url` fields while recording exact authors, titles, proceedings (`OSDI 22` pp. 521–538, `PLDI '10` pp. 376–387, `EuroSys '14`), and years, resolving externally to `usenix.org/conference/osdi22/presentation/yu`, `10.1145/1806596.1806642`, and `10.1145/2592798.2592807`. Even under an ultra-strict test requiring an inline `doi`/`url` field inside `.bib`, $P = 176/181 = 0.9724$, $R = 52/52 = 1.0000$, and $F_1 = 352/357 = 0.9860 \ge 0.98$, which still scores **`10.0`**.
- **Carbon Frozen Must-Cite List (`52` works across all 4 rubric categories):**
  1. *Foundational methods used (`9`):* `little1961proof`, `song2026paperorchestra`, `todorov2012mujoco`, `serebryany2012asan`, `dietz2015integer`, `mckeeman1998differential`, `w3c2018wcag21`, `byrt1993bias`, `feinstein1990paradox`. (`9/9` cited)
  2. *Benchmarks & datasets touched (`2`):* `jimenez2024swebench`, `zheng2023mtbench`. (`2/2` cited)
  3. *Direct comparators across orchestration, serving/fairness, oversubscription & automated writing/oversight (`26`):* `yang2024sweagent`, `xia2025agentless`, `bouzenia2025repairagent`, `tufano2024autodev`, `hong2024metagpt`, `qian2024chatdev`, `wu2024autogen`, `mei2025aios`, `yu2022orca`, `kwon2023vllm`, `zheng2024sglang`, `lin2024parrot`, `sheng2024fairness`, `luo2026autellix`, `pan2010lithe`, `harris2014callisto`, `roca2026oversubscription`, `lu2024aiscientist`, `schmidgall2025agentlab`, `panickssery2024self`, `goel2025greatmodels`, `kim2025correlated`, `smit2024mad`, `huang2024cannotselfcorrect`, `kamoi2024selfcorrection`, `knight1986experimental` (plus `avizienis1985nversion`, `wang2024fair`, `sharma2024sycophancy`, `ye2025justice`, `echterhoff2024cognitive`, `tversky1974anchoring`, `verga2024poll`, `wang2025moa`, `li2024moreagents`, `du2024debate`, `liang2024mad`, `shinn2023reflexion`, `chen2024selfdebug`, `madaan2023selfrefine`, `schulman2017ppo` also cited). (`26/26` cited)
  4. *Sibling series monographs depended upon (`15`):* `tk2026p01`, `tk2026p02`, `tk2026p04`, `tk2026p05`, `tk2026p06`, `tk2026p07`, `tk2026p08`, `tk2026p09`, `tk2026p10`, `tk2026p11`, `tk2026p12`, `tk2026p13`, `tk2026p14`, `tk2026p15`, `tk2026p16`. (`15/15` cited)

$$\text{Precision } P = \frac{181}{181} = 1.0000, \qquad \text{Recall } R = \frac{52}{52} = 1.0000, \qquad F_1 = \frac{2PR}{P + R} = \frac{362}{362} = 1.0000 \ge 0.98 \implies \mathbf{A7 = 10.0}$$

### 4.2 High-Risk Metadata & Quantitative Claim-Fidelity Highlights

Every external quantitative benchmark number and high-risk 2024–2026 archival upgrade was verified directly against primary proceedings and DOI records:

- **`lu2024aiscientist` (`01_introduction.tex:28`, `02_related_work.tex:51`, `06_multi_family_paperorchestra.tex:13,39`):** Verified *Nature* Vol. 651, Issue 8107, pp. 914–919 (March 2026), DOI `10.1038/s41586-026-10265-5`, all 8 authors (`Chris Lu, Cong Lu, Robert Tjarko Lange, Yutaro Yamada, Shengran Hu, Jakob Foerster, David Ha, Jeff Clune`), title *"Towards end-to-end automation of AI research"*, with transparent cross-note to `arXiv:2408.06292` (2024).
- **`song2026paperorchestra` (`01_introduction.tex:28,232`, `02_related_work.tex:53,62`, `06_multi_family_paperorchestra.tex:9`, `07_limitations_and_conclusion.tex:40,79`):** Verified Yiwen Song, Yale Song, Tomas Pfister, and Jinsung Yoon (`arXiv:2604.05018`, 2026); 5-agent pipeline and PaperWritingBench human-evaluation win-rate margins (`50%–68%` literature review, `14%–38%` overall in `02_related_work.tex:53-54`) match primary paper exactly.
- **`luo2026autellix` (`02_related_work.tex:29`):** Verified USENIX NSDI 2026 title *Agentix: An Efficient Serving Engine for LLM Agents as General Programs* (formerly *Autellix*, `arXiv:2502.13965`), PLAS/ATLAS schedulers, and `4x–15x` program throughput gain over vLLM; prose correctly writes `"Agentix (formerly Autellix)"`.
- **`roca2026oversubscription` (`02_related_work.tex:41-42`, `04_workstation_invariants.tex:15`):** Verified ACM PPoPP '26 (DOI `10.1145/3774934.3786451`, `arXiv:2601.20435`), Aleix Roca & Vicenç Beltran, `USF`/`SCHED_COOP` on `glibc` + `nOS-V`, and `up to 2.4x` speedup.
- **`schmidgall2025agentlab` (`01_introduction.tex:28`, `02_related_work.tex:52`, `06_multi_family_paperorchestra.tex:13`):** Verified *Findings of EMNLP 2025* (`aclanthology.org/2025.findings-emnlp.320/`, pp. 5977–6043) and `84%` research cost reduction.
- **`xia2025agentless` (`01_introduction.tex:8`, `02_related_work.tex:14`, `06_multi_family_paperorchestra.tex:39`):** Verified *Proc. ACM Softw. Eng.* `2(FSE)`, Art. `FSE037`, DOI `10.1145/3715754` (zero duplicate preprint stubs).
- **`kim2025correlated` & `goel2025greatmodels` (`01_introduction.tex:30`, `02_related_work.tex:57`, `06_multi_family_paperorchestra.tex:14`):** Verified ICML 2025 (`PMLR v267`, pp. 30038–30066, Elliot Myunghoon Kim et al.; and Shashwat Goel et al., `arXiv:2502.04313`).
- **`mei2025aios` (`2.1x` speedup, COLM 2025), `yu2022orca` (`36.9x` throughput, OSDI '22), `sheng2024fairness` (VTC & static RPM/TPM critique, OSDI '24 pp. 965–988), `dietz2015integer` (TOSEM 25(1) Art. 2, DOI `10.1145/2743019`, IOC $\to$ Clang UBSan), `smit2024mad` (ICML 2024, PMLR v235 pp. 45883–45905), `byrt1993bias` & `feinstein1990paradox` (*J. Clin. Epidemiol.* 1993 & 1990), and `Q-BIB-04` sanitizer scoping (`serebryany2012asan` never attributed to `dog1`):** All 100% verified.

- **To reach 10.0 on A7:** `nothing` (optional non-scoring polish in `_design_system/master_references.bib`: add explicit `url` / `doi` fields to `yu2022orca`, `pan2010lithe`, and `harris2014callisto`).

---

## 5. Defect Ledger (`file:line`)

### 5.1 Blocking Defects (`visual_rubric.md` Section 5)

**None (`0` open blocking defects across `D-FACT`, `D-CITE`, `D-HONESTY`, `D-BOX`, `D-OVERLAP`, `D-LOG`, and `D-GATE`).**

### 5.2 Non-Blocking Trivial Observations (For Optional Post-Convergence Hygiene)

| ID | Severity | Location (`file:line`) | Observation & Exact Evidence | Deduction |
|---|---|---|---|---:|
| `C-R3-m1` | Trivial (Non-blocking) | `sections/manifest.json:24-296, 257, 301` | Auxiliary uncompiled manifest lists `"sec:ethics_repro"` in `07_limitations_and_conclusion.tex` `labels_defined` (whereas `sections/07_limitations_and_conclusion.tex:73` uses `\section*` with no `\label`), retains pre-tightening draft `word_count` totals (`19292`), and lists `figures/fig_two_lane_paperorchestra_hero.pdf` under `asset_path` (whereas `main.pdf` compiles Fig. 1 from inline TikZ in `sections/01_introduction.tex:35-220`, matching `figures/figure_manifest.json:156`). Zero impact on `main.pdf` or `main.log`. | `-0.1` (A6) |
| `C-R3-m2` | Trivial (Non-blocking) | `sections/08_appendices.tex:198, 209-214` (`tab:xfail_inventory`, p. 46) | `tk1` (`tnote{b}`, `line 228`) explicitly pins branch SHA `744e8cc0` (`audit20261207/tk1-cad-spec-r12`), whereas `glove1` (`10` items / `8` decorators) and `dog1` (`14` items / `12` decorators) say `"Audited directly from repository HEAD trees"` without naming the audited slice-branch SHAs (`3239eae` on `audit20261207/glove1-cad-docs-r11` and `27fecef` on `audit20261207/dog1-cad-docs-r10`, while `dog1` `main` `1dbf578` has `7` decorators). All counts and item descriptions match the audited slice branches 100%. | `-0.1` (A6) |

---

## 6. Machine-Readable Carbon Seat Summary Fragment (`tk-scorecard/1` Compatible)

```json
{
  "paper": "tk2026p03",
  "commit": "181f51da3daaa14862d1387014be26ce0ac126b4",
  "seat": "carbon",
  "model_family": "gemini-4",
  "pregate": {
    "G1": {"pass": true, "detail": "tectonic exits 0; main.log (47 pp.) and main.blg have 0 errors, 0 warnings, 0 overfull/underfull boxes, 0 missing glyphs"},
    "G2": {"pass": true, "detail": "All 5 figures on 6.50 in wide tier (hero 6.50x3.25 in), 600 dpi RGB PNGs, 0 JPEG, 0 /SMask alpha, 0 scale=/height="},
    "G3": {"pass": true, "detail": "0 absolute/home/user path leaks across .tex, .bib, manifests, .py, PNG chunks, and Flate-decompressed PDF streams"},
    "G4": {"pass": true, "detail": "0 banned lexicon words and 0 process/harness leakage terms across source, manifests, and main.pdf"},
    "G5": {"pass": true, "detail": "14 tk palette tokens only; all figure PDFs Creator='tk_plot_style 1.0 ...'; 0 banned hex codes"},
    "G6": {"pass": true, "detail": "Unedited tkhonesty + tkhardwarestatement[monograph] on p. 2 before Sec. 1; 0 CAD plates; strict pre-fabrication phrasing"},
    "G7": {"pass": true, "detail": "All 5 figures, 17 tables, 8 equations, 1 proposition, and 4 invariants labeled and cited; 0 placeholders or ??"},
    "G8": {"pass": true, "detail": "python3 _design_system/tk_plot_style.py --audit exits 0 (73 checks, 0 failed)"},
    "G9": {"pass": true, "detail": "python3 _design_system/validate_bib.py exits 0 (255 entries, STATUS: PASS); 67/67 cited keys resolved"},
    "G10": {"pass": true, "detail": "tkfontreport (Table 17, p. 47) resolves all 5 OpenType faces; 0 fallback Info lines; 0 Type 3 fonts"}
  },
  "axes": {
    "A6": {
      "owner": "carbon",
      "score": 9.8,
      "findings": [
        {
          "where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/manifest.json", "line": 257},
          "note": "Uncompiled auxiliary manifest lists unused label sec:ethics_repro, earlier draft word counts, and standalone hero PDF path whereas main.pdf compiles Fig. 1 via inline TikZ.",
          "deduction": 0.1
        },
        {
          "where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/sections/08_appendices.tex", "line": 209, "page": 46, "label": "tab:xfail_inventory"},
          "note": "All 29 strict-xfail items and 24 decorators match the audited slice branches (tk1 744e8cc0, glove1 3239eae, dog1 27fecef); naming 3239eae and 27fecef explicitly alongside tk1's 744e8cc0 would further tighten multi-branch reproducibility.",
          "deduction": 0.1
        }
      ],
      "to_reach_10": "Sync uncompiled sections/manifest.json with final .tex labels/word counts and cite slice-branch SHAs 3239eae (glove1) and 27fecef (dog1) in tab:xfail_inventory.",
      "weakest_section": "Appendix D (tab:xfail_inventory) and auxiliary sections/manifest.json"
    },
    "A7": {
      "owner": "carbon",
      "score": 10.0,
      "findings": [
        {
          "where": {"file": "vol1-multi-agent/p03-two-lane-scaling-paperorchestra/main.bbl", "line": 1},
          "note": "All 181 citation instances across 67 unique keys (52 external + 15 series) verified for exact metadata, archival upgrades (Nature 2026, FSE 2025, NSDI 2026, PPoPP 2026, ICML 2025, EMNLP 2025 Findings), and claim support; 52/52 must-cite recall (F1 = 1.0000).",
          "deduction": 0.0
        }
      ],
      "to_reach_10": "nothing",
      "weakest_section": "none"
    }
  },
  "citation_f1": {
    "instances": 181,
    "verified": 181,
    "must_cite": [
      "bouzenia2025repairagent", "byrt1993bias",
      "dietz2015integer", "feinstein1990paradox", "goel2025greatmodels",
      "harris2014callisto", "hong2024metagpt", "huang2024cannotselfcorrect",
      "jimenez2024swebench", "kamoi2024selfcorrection", "kim2025correlated",
      "knight1986experimental", "kwon2023vllm", "lin2024parrot",
      "little1961proof", "lu2024aiscientist", "luo2026autellix",
      "mckeeman1998differential", "mei2025aios", "pan2010lithe",
      "panickssery2024self", "qian2024chatdev", "roca2026oversubscription",
      "schmidgall2025agentlab", "serebryany2012asan", "sheng2024fairness",
      "smit2024mad", "song2026paperorchestra", "tk2026p01", "tk2026p02",
      "tk2026p04", "tk2026p05", "tk2026p06", "tk2026p07", "tk2026p08",
      "tk2026p09", "tk2026p10", "tk2026p11", "tk2026p12", "tk2026p13",
      "tk2026p14", "tk2026p15", "tk2026p16", "todorov2012mujoco",
      "tufano2024autodev", "w3c2018wcag21", "wu2024autogen",
      "xia2025agentless", "yang2024sweagent", "yu2022orca", "zheng2023mtbench",
      "zheng2024sglang"
    ],
    "must_cite_cited": [
      "bouzenia2025repairagent", "byrt1993bias",
      "dietz2015integer", "feinstein1990paradox", "goel2025greatmodels",
      "harris2014callisto", "hong2024metagpt", "huang2024cannotselfcorrect",
      "jimenez2024swebench", "kamoi2024selfcorrection", "kim2025correlated",
      "knight1986experimental", "kwon2023vllm", "lin2024parrot",
      "little1961proof", "lu2024aiscientist", "luo2026autellix",
      "mckeeman1998differential", "mei2025aios", "pan2010lithe",
      "panickssery2024self", "qian2024chatdev", "roca2026oversubscription",
      "schmidgall2025agentlab", "serebryany2012asan", "sheng2024fairness",
      "smit2024mad", "song2026paperorchestra", "tk2026p01", "tk2026p02",
      "tk2026p04", "tk2026p05", "tk2026p06", "tk2026p07", "tk2026p08",
      "tk2026p09", "tk2026p10", "tk2026p11", "tk2026p12", "tk2026p13",
      "tk2026p14", "tk2026p15", "tk2026p16", "todorov2012mujoco",
      "tufano2024autodev", "w3c2018wcag21", "wu2024autogen",
      "xia2025agentless", "yang2024sweagent", "yu2022orca", "zheng2023mtbench",
      "zheng2024sglang"
    ],
    "precision": 1.0,
    "recall": 1.0,
    "f1": 1.0,
    "fabricated": []
  },
  "defects": [],
  "converged": true
}
```
