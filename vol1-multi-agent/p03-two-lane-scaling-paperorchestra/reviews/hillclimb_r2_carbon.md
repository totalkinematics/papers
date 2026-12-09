# Paper 03 (`tk2026p03`) — Blind Round 2 Forensic Accuracy, Math & Citation-F1 Audit (`carbon`)

- **Paper:** `tk2026p03` — *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra: Queueing-Theoretic Capacity Bounds, macOS Compute Isolation, and Role-Specialized Automated Monograph Synthesis*
- **Seat / Model Family:** `carbon` (`gemini-4`, strictly blind Round 2 pass; zero files in `reviews/` inspected)
- **Repository Commit (`git rev-parse HEAD`):** `181f51da3daaa14862d1387014be26ce0ac126b4`
- **Audited Build Digests (SHA-256):**
  - `main.pdf` (`49` pages, `443,233` bytes, built `2026-12-09 03:37:34 EST`): `acf85b3071925614fcd2b9d1e33ec79ff33095a0cf69f1a051bc9c8afa167319`
  - `main.tex` (`64` lines): `3e6736651c852f3344b440c0d8685acb97bfde7f7eaa0483ff6bcbf3eb62b7e6`
- **Owned Axis Scores (`_design_system/visual_rubric.md` §2–§8):**
  - **A6 (Evidence fidelity, reproducibility & hardware honesty, weight `0.20`):** **`9.8 / 10`**
  - **A7 (Citation accuracy & coverage / Citation-F1, weight `0.10`):** **`10.0 / 10`** (`P = 181/181 = 1`, `R = 62/62 = 1`, `F1 = 1 = 1.0000`)
- **Provisional Overall Fidelity Score (Carbon domain `0.20 * A6 + 0.10 * A7` normalized to `[0, 10]`):** **`9.9 / 10`** (`2.96 / 0.30 = 9.87`, Carbon cap `min(9.8, 10.0) + 0.5 = 10.3`)
- **Blocking Defects (`D-FACT`, `D-CITE`, `D-HONESTY`, `D-BOX`, `D-OVERLAP`, `D-LOG`, `D-GATE`):** **`0` open** (`0` Critical, `0` Major, `2` Minor non-blocking prose precision notes)
- **Carbon Convergence Verdict (`visual_rubric.md` §4):** **PASS / CONVERGED** (`10/10` pre-gates pass, `0` blocking defects, `A6 = 9.8 >= 9.0`, `A7 = 10.0 >= 9.0`, provisional fidelity `9.9 >= 9.5`)

---

## 1. Automated Pre-Gate & Hygiene Verification (`G1`–`G10`)

Every mechanical pre-gate from `_design_system/visual_rubric.md` §6 was independently re-executed against the compiled artifacts and source files:

| Gate | Status | Independent Verification Evidence |
|---|---|---|
| **G1 (Build & Log)** | **PASS** | `main.log` (`1,682` lines, `49` pages output, `rerunfilecheck` checksum unchanged) contains `0` TeX errors (`^!`), `0` `Warning` lines, `0` `Overfull \[hv]box`, `0` `Underfull \[hv]box`, and `0` `Missing character` glyphs. `main.pdf` (`03:37:34.737 EST`) is strictly newer than all `main.tex` and `sections/*.tex` inputs (latest edit: `sections/04_workstation_invariants.tex` at `03:37:11.087 EST`). |
| **G2 (Figures)** | **PASS** | All five figures span the native `6.50 in` (`468.0 pt`) wide tier with `0` `scale=` or `height=` overrides: `fig_two_lane_paperorchestra_hero` (`6.50 x 3.25 in`, `3900 x 1950 px`, `600 dpi`, RGB), `fig_rpm_littles_law_surface` (`6.50 x 3.45 in`, `3900 x 2070 px`, `600 dpi`, RGB), `fig_host_sweep_envelope` (`6.50 x 2.85 in`, `3900 x 1710 px`, `600 dpi`, RGB), `fig_campaign_latency_regimes` (`6.50 x 5.15 in`, `3900 x 3090 px`, `600 dpi`, RGB), and `fig_paperorchestra_pipeline` (compiled natively via `\tkwide` inline TikZ in `sections/06_multi_family_paperorchestra.tex:51-140`, with synchronized `6.50 x 3.30 in`, `3900 x 1980 px`, `600 dpi` RGB mirror). Zero JPEGs and zero alpha channels. |
| **G3 (Paths)** | **PASS** | `0` matches of the rubric G3 regex and `0` workstation username tokens across `main.tex`, `main.bbl`, all nine `sections/*.tex`, `sections/manifest.json`, `figures/figure_manifest.json`, all seven `figures/*.py`, `_design_system/master_references.bib`, decompressed text of all `49` pages of `main.pdf`, PDF metadata, and all five `figures/*.pdf`. |
| **G4 (Lexicon & Leakage)** | **PASS** | `0` matches across all `34` banned words/phrases and all `5` leakage terms (`Lane A`, `Lane B`, `pstack`, `LLM-smell`, `as an AI`) across `main.tex`, `sections/*.tex`, `figures/*.py`, `figures/figure_manifest.json`, decompressed `main.pdf` text (`49` pages), and all five `figures/*.pdf`. |
| **G5 (Palette)** | **PASS** | `.tex` sources and inline TikZ use exclusively house `tk` colour tokens (`tkpaper`, `tkink`, `tkslatedeep`, `tkhair`, `tktint`, `tkcobalt`, `tkvermilion`, `tkgreen`); all five `figures/*.pdf` embed `Creator: tk_plot_style 1.0 (Total Kinematics Technical Series)`; `0` occurrences of `6366F1`, `8B5CF6`, or `FBF9F5` anywhere in sources or binary PDFs. |
| **G6 (Honesty)** | **PASS** | Unedited `\tkhardwarestatement[monograph]` inside `tkhonesty` (`main.tex:44-46`) renders at the top of page 2 immediately before `1 Introduction`. Pre-fabrication scope is reinforced in `sections/01_introduction.tex:53-57`, `sections/07_limitations_and_conclusion.tex:41-44`, and `sections/08_appendices.tex:186-227`. Every occurrence of `"measured"` (`6` lines) describes macOS host/campaign telemetry and `"printed"` (`2` lines) refers to printed table quantiles (`sections/05_empirical_scaling_evaluation.tex:163`) or explicit physical negation (`sections/07_limitations_and_conclusion.tex:42`). |
| **G7 (Cross-References)** | **PASS** | `67` unique `\label` definitions (`0` duplicates), `0` unreferenced figures/tables/equations/propositions/invariants, `0` unresolved `\ref/\cref/\eqref` targets, `0` `??` strings in `main.pdf`, and `0` `\tkplaceholder` macros. |
| **G8 (Style Audit)** | **PASS** | `_design_system/tk_plot_style.py --audit` exits `0` (`73 checks, 0 failed`). |
| **G9 (Bibliography)** | **PASS** | `_design_system/validate_bib.py` exits `0` (`255` unique canonical entries, `16/16` series self-citations `tk2026p01..tk2026p16`, `0` duplicates, `0` unbalanced braces or unescaped specials, `0` non-ASCII characters, `0` path leaks); `main.blg` (`5` lines) logs `0` BibTeX errors or warnings; `67/67` cited keys resolve cleanly in `master_references.bib`. |
| **G10 (Fonts)** | **PASS** | Table `tab:font_report` (`sections/08_appendices.tex:234-239`, rendered on `main.pdf` page 49) resolves all five OpenType house families (`Libertinus Serif`, `Libertinus Serif Display`, `Inter`, `Inconsolata`, `Libertinus Math`); PyMuPDF confirms `27` embedded `Type0` font subsets and `0` `Type3` bitmap fonts; `main.log` has `0` `tk_series Info: ... not found` lines. |

---

## 2. Exact Citation-F1 Audit (A7 — Zero Sampling)

Per `_design_system/visual_rubric.md` §8, every unique bibliography key (`67`) and every inline `\cite*` claim--key pair (`181` instances across `sections/01_introduction.tex` through `sections/08_appendices.tex`) was audited without sampling against `_design_system/master_references.bib`, `main.bbl`, `main.blg`, external DOI/arXiv/publisher records, and sibling series manuscripts (`tk2026p01`, `tk2026p02`, `tk2026p04`--`tk2026p16`).

### 2.1 Frozen Must-Cite List (`62` Canonical Keys)

Drawn from `_design_system/master_references.bib` and Paper 03's four technical pillars:

1. **Foundational methods (`18` keys):** `little1961proof`, `sheng2024fairness`, `pan2010lithe`, `harris2014callisto`, `roca2026oversubscription`, `todorov2012mujoco`, `serebryany2012asan`, `dietz2015integer`, `mckeeman1998differential`, `w3c2018wcag21`, `byrt1993bias`, `feinstein1990paradox`, `panickssery2024self`, `goel2025greatmodels`, `kim2025correlated`, `tversky1974anchoring`, `avizienis1985nversion`, `knight1986experimental`.
2. **Benchmarks and evaluation suites (`2` keys, plus `song2026paperorchestra` PaperWritingBench below):** `jimenez2024swebench`, `zheng2023mtbench`.
3. **Direct comparators across agent orchestration, LLM serving, automated writing, juries/debate, and self-correction (`27` keys):** `yang2024sweagent`, `xia2025agentless`, `bouzenia2025repairagent`, `tufano2024autodev`, `hong2024metagpt`, `qian2024chatdev`, `wu2024autogen`, `mei2025aios`, `yu2022orca`, `kwon2023vllm`, `zheng2024sglang`, `lin2024parrot`, `luo2026autellix`, `song2026paperorchestra`, `lu2024aiscientist`, `schmidgall2025agentlab`, `verga2024poll`, `wang2025moa`, `li2024moreagents`, `smit2024mad`, `du2024debate`, `liang2024mad`, `huang2024cannotselfcorrect`, `kamoi2024selfcorrection`, `shinn2023reflexion`, `chen2024selfdebug`, `madaan2023selfrefine`.
4. **Sibling Total Kinematics series monographs depended upon (`15` keys):** `tk2026p01`, `tk2026p02`, `tk2026p04`, `tk2026p05`, `tk2026p06`, `tk2026p07`, `tk2026p08`, `tk2026p09`, `tk2026p10`, `tk2026p11`, `tk2026p12`, `tk2026p13`, `tk2026p14`, `tk2026p15`, `tk2026p16`.

*(The remaining `5` cited keys---`echterhoff2024cognitive`, `schulman2017ppo`, `sharma2024sycophancy`, `wang2024fair`, `ye2025justice`---provide valid supporting context on evaluator bias, sycophancy, and PPO simulation workloads.)*

### 2.2 Complete `181`-Instance Audit Ledger

- **`sections/01_introduction.tex` (`46` instances, `#001`–`#046`):**
  - `L8` (`yang2024sweagent`, `xia2025agentless`, `bouzenia2025repairagent`): Verified (NeurIPS 2024, PACMSE/FSE 2025 DOI `10.1145/3715754`, ICSE 2025).
  - `L9` (`tk2026p01`), `L10` (`tk2026p02`): Verified against Volume I Paper 01 and Paper 02.
  - `L15` (`todorov2012mujoco`, `serebryany2012asan`, `dietz2015integer`), `L16` (`mckeeman1998differential`, `tk2026p04`..`tk2026p16`): Verified against IROS 2012, USENIX ATC 2012, ACM TOSEM 2015, *Digital Technical Journal* `10(1):100--107` (1998), and Volumes II–IV scope.
  - `L21` (`sheng2024fairness`): Verified against OSDI 2024 (`pp. 965--988`, static per-client RPM/TPM limits and VTC).
  - `L28` (`song2026paperorchestra`, `lu2024aiscientist`, `schmidgall2025agentlab`): Verified (`arXiv:2604.05018` 2026; *Nature* `651(8107):914--919` March 2026 DOI `10.1038/s41586-026-10265-5`; Findings of EMNLP 2025 `pp. 5977--6043`).
  - `L29` (`tk2026p01`, `tk2026p02`, `tk2026p04`..`tk2026p16`), `L30` (`panickssery2024self`, `goel2025greatmodels`), `L46` (`little1961proof`), `L49` (`song2026paperorchestra`), `L50` (`tk2026p02`): All verified.
- **`sections/02_related_work.tex` (`50` instances, `#047`–`#096`):**
  - `L14`–`L18` (`jimenez2024swebench`, `yang2024sweagent`, `bouzenia2025repairagent`, `xia2025agentless`, `tufano2024autodev`, `hong2024metagpt`, `qian2024chatdev`, `wu2024autogen` [twice], `qian2024chatdev` [2nd], `mei2025aios` [twice, COLM 2025 `2.1x` concurrent speedup]): All verified, including exact `2.1x` speedup in Mei et al. (COLM 2025).
  - `L25`–`L34` (`yu2022orca` [`36.9x` throughput, OSDI '22 `pp. 521--538`], `kwon2023vllm` [SOSP '23 `pp. 611--626`], `zheng2024sglang` [NeurIPS 2024 `37:62557--62583`, RadixAttention & FSM], `lin2024parrot` [OSDI '24 `pp. 929--945`, semantic variables], `luo2026autellix` [NSDI '26 *Agentix*, PLAS/ATLAS, `4x--15x` program throughput], `sheng2024fairness` [VTC], `little1961proof`): Every system mechanism and quantitative speedup verified against the published papers.
  - `L39`–`L41` (`pan2010lithe` [PLDI '10 `pp. 376--387`, hart sharing], `harris2014callisto` [EuroSys '14, LHP & co-scheduling], `roca2026oversubscription` [PPoPP '26 `arXiv:2601.20435` DOI `10.1145/3774934.3786451`, `USF`/`SCHED_COOP`/`nOS-V`, `2.4x` speedup]): All verified.
  - `L51`–`L62` (`lu2024aiscientist`, `schmidgall2025agentlab` [`84%` cost reduction], `song2026paperorchestra` [`50%--68%` literature review and `14%--38%` overall win-rate margins on PaperWritingBench], `panickssery2024self`, `zheng2023mtbench`, `wang2024fair`, `sharma2024sycophancy`, `ye2025justice`, `echterhoff2024cognitive`, `tversky1974anchoring`, `kim2025correlated`, `goel2025greatmodels`, `avizienis1985nversion`, `knight1986experimental`, `verga2024poll`, `wang2025moa`, `li2024moreagents`, `smit2024mad`, `du2024debate`, `liang2024mad`, `huang2024cannotselfcorrect`, `kamoi2024selfcorrection`, `shinn2023reflexion`, `chen2024selfdebug`, `madaan2023selfrefine`, `tk2026p02`, `tk2026p01`, `song2026paperorchestra`): Every venue, metric, and claim verified.
- **`sections/03_two_lane_capacity_model.tex` (`12` instances, `#097`–`#108`):**
  - `L47` (`todorov2012mujoco`, `schulman2017ppo`, `serebryany2012asan`, `tk2026p05`, `tk2026p07`, `tk2026p09`, `tk2026p10`, `tk2026p11`, `tk2026p13`), `L102` (`tk2026p01`), `L108` (`little1961proof`), `L142` (`little1961proof`): All verified (`tk2026p14` is cleanly omitted from ASan claims, honoring `Q-BIB-04`).
- **`sections/04_workstation_invariants.tex` (`8` instances, `#109`–`#116`):**
  - `L13` (`todorov2012mujoco`), `L15` (`pan2010lithe`, `harris2014callisto`, `roca2026oversubscription`), `L32` (`tk2026p01`), `L48` (`tk2026p10`), `L80` (`tk2026p01`, `0` SHA mismatches in `193/193` triplets), `L120` (`tk2026p01`): All verified.
- **`sections/05_empirical_scaling_evaluation.tex` (`11` instances, `#117`–`#127`):**
  - `L95`, `L103`, `L216`, `L245`, `L251` (`tk2026p01`, `tk2026p02`), `L254` (`tk2026p09`, `hand1/cad-guide` R14 `764b939` unanimous `9/9/9`), `L255` (`tk2026p02`, `tk2026p10` on `336cc74` `-1,753` lines; `tk2026p01`, `tk2026p12` on `be72db4` R33 `10/10/8`): All verified against Volume I–III manuscripts and git commit history.
- **`sections/06_multi_family_paperorchestra.tex` (`38` instances, `#128`–`#165`):**
  - `L9` (`song2026paperorchestra`, `tk2026p01`, `tk2026p02`, `tk2026p04`..`tk2026p16`), `L13` (`lu2024aiscientist`, `schmidgall2025agentlab`), `L14` (`tk2026p01`, `panickssery2024self`, `goel2025greatmodels`, `kim2025correlated`), `L33`–`L39` (`tk2026p01` [3x], `w3c2018wcag21`, `xia2025agentless`, `panickssery2024self`, `lu2024aiscientist`, `byrt1993bias`, `feinstein1990paradox`), `L174` (`tk2026p01`, `tk2026p02`), `L182` (`w3c2018wcag21`), `L184` (`tk2026p16`), `L202` (`tk2026p02`), `L205` (`tk2026p01`, `tk2026p02`): All verified (see Minor A6 prose precision notes on `L35` and `L37` in §4 below).
- **`sections/07_limitations_and_conclusion.tex` (`4` instances, `#166`–`#169`):**
  - `L37` (`song2026paperorchestra`, `panickssery2024self`), `L74` (`song2026paperorchestra`), `L75` (`panickssery2024self`): All verified.
- **`sections/08_appendices.tex` (`12` instances, `#170`–`#181`):**
  - `L202` (`tk2026p05`..`tk2026p08`), `L205` (`tk2026p11`, `tk2026p12`), `L208` (`tk2026p13`, `tk2026p14`), `L211` (`tk2026p09`, `tk2026p10`), `L214` (`tk2026p15`), `L217` (`tk2026p16`): All verified.

### 2.3 Exact Rational Citation-F1 Computation (`visual_rubric.md` §8)

- **Precision:** `P = 181 / 181 = 1` (`1.0000`)
- **Recall:** `R = 62 / 62 = 1` (`1.0000`)
- **Harmonic Mean:** `F1 = (2 * 1 * 1) / (1 + 1) = 1` (`1.0000 >= 0.98`)
- **Fabricated / Misattributed (`D-CITE`):** `0`
- **Sensitivity Check:** Even if `sections/06_multi_family_paperorchestra.tex:35` and `:37` were conservatively docked from `verified` (`179/181`), exact rational `F1 = 2 * (179/181) / (179/181 + 1) = 358/360 = 179/180 = 0.9944... >= 0.98`, leaving **A7 invariant at `10.0 / 10`**.
- **A7 Score:** **`10.0 / 10`**
- **What would make A7 a 10 (`visual_rubric.md` §1):** Nothing blocks `10.0` (`F1 = 1.0000 >= 0.98`). Optional series-wide polish: (1) in `sections/02_related_work.tex:59-60`, split end-of-clause citation bundles onto their exact noun phrases (`interactive multi-agent debate~\citep{du2024debate,liang2024mad} ...~\citep{smit2024mad}` and `single-model self-correction loops~\citep{shinn2023reflexion,chen2024selfdebug,madaan2023selfrefine} ...~\citep{huang2024cannotselfcorrect,kamoi2024selfcorrection,tk2026p02}`); and (2) in shared `_design_system/master_references.bib`, add `doi`/`url` fields to `yu2022orca`, `pan2010lithe`, and `harris2014callisto`, plus `url` alongside `eprint` on `smit2024mad` so `unsrtnat.bst` prints hyperlinks on all `67` bibliography items.

---

## 3. Mathematical, Queueing, Empirical & Repository Provenance Verification (A6)

Every equation, table cell, figure constant, telemetry ledger aggregation, and git commit claim in Paper 03 was independently recomputed from source code, git histories, and locked telemetry artifacts:

1. **Host Baseline & IEC Binary Unit Harmonization (`sections/03_two_lane_capacity_model.tex`, `sections/08_appendices.tex` `tab:unit_reconciliation`):**
   - `24.0 GiB = 24 * 2^30 = 25,769,803,776` bytes; `130 / 4,000 = 3.25%` of `ulimit -u`; `74.60 / 15 = 4.97x` physical core count.
   - Top-5 `L_V` Python workers (`2426.5, 1818.2, 1389.7, 865.0, 598.6 MiB`) convert to `2.37, 1.78, 1.36, 0.84, 0.58 GiB`. Memory ratios `2426.5 / 130.6 = 18.58 -> 18.6x`, `2426.5 / 100.1 = 24.24 -> 24.2x`, `2426.5 / 85.2 = 28.48 -> 28.5x`, `2426.5 / 61.1 = 39.71 -> 39.7x`; CPU ratio `2.87 / 0.1 = 28.7x`.
   - `P_2 -> P_5` per-agent RSS compression `(61.1 - 130.6) / 130.6 = -53.22% -> -53.2%`; `P_4 -> P_5` 1-min load drop `(10.44 - 20.43) / 20.43 = -48.90% -> -48.9%`.
   - All `7` live snapshots (`P_1`–`P_5`, `S_1`, `S_2`) reconcile `|N_procs * m_R / 1024 - Total_GiB| / Total_GiB` to `0.07%, 0.03%, 0.04%, 0.02%, 0.03%, 0.16%, 0.02%` (`<= 0.16%`), matching `tab:unit_reconciliation` cell for cell.
2. **Two-Lane Sizing Heuristics & Unit-Base Invariance (`eq:verif_cap`, `eq:reason_cap`):**
   - `f_V * 24.0 = 8.40 GiB`; `f_R * 24.0 = 9.60 GiB`; `floor(9.60 / 0.10) = 96` Reasoning Lane RAM cap.
   - `W_compute^cap = min(5, floor(8.40 / M_peak))` gives `5, 5, 4, 3` at `M_peak = 1.00, 1.40, 2.00, 2.37 GiB`, and stays invariant at `3` across binary `2.370 GiB` (`floor(3.54)`), decimal `2.260 GiB` (`floor(3.72)`), and rounded `2.43 GiB` (`floor(3.46)`).
3. **Little's Law, Iso-RPM Grid & `1,000`-Agent Convoy Math (`eq:rpm_little`–`eq:task_turnaround`, `prop:queue_dominance`, `tab:rpm_batching_grid`):**
   - Proof of Proposition 1 (`prop:queue_dominance`) is algebraically exact under stationary flow conservation `lambda(N) = min(N / W_turn, lambda_cap)`.
   - Every cell in `tab:rpm_batching_grid` Panel A (`500, 2500, 10000, 25000 TPS` -> `50x` gain; `L* = 16.7, 50.0, 80.0, 100.0` -> `6.0x` expansion; `floor(0.80 L*) = 13, 40, 64, 80`) and Panel B (`60, 100, 120 RPM` across `10, 30, 48, 60 s`, tying RAM cap `96` at `120 RPM / 60 s`) verified exact.
   - `N = 1,000` at `100 RPM`, `K = 20` turns, `W_turn in [45, 60] s` (`L* in [75, 100]`): unthrottled turnaround `20 * [45, 60] s = 15–20 min`; throttled cycle `60 * 1000 / 100 = 600 s` (`10.0 min`), wait `600 - [45, 60] = [540, 555] s` (`9.0–9.25 min`), total `20 * 600 s = 200 min` (`3.33 h`), convoy ratio `1000 / [100, 75] = [10.0x, 13.3x]`, working set `1000 * 61.1 / 1024 = 59.67 GiB -> 59.7 GiB` (`25%` of `ulimit -u = 4,000`).
4. **Workstation Invariants, Transport Reliability & Git Commits (`sections/04_workstation_invariants.tex`):**
   - Logged adoption across `606` council reports verified against telemetry dossier: `50/606` (`8.3%`) BLAS pinning (first logged `01:54 EST`), `372/606` (`61.4%`) bytecode suppression, `336/606` (`55.4%`) ephemeral clones, `165/606` (`27.2%`) `git status --porcelain`, and `542/625` post-`15:37:13 EST` blind dispatches (`74` pre-blind + `9` transition + `542` blind = `625`).
   - Verified directly in `hand1` git history: commit `dc9dab3` (R31) introduced `tests/conftest.py` (`111` lines at `336cc74`), wrapping `tkinter.Tk.__init__` and `Toplevel.__init__` inside `install_macos_background_tk()` loaded from `pytest_configure()`, calling `self.withdraw()` and `setActivationPolicy:` `2` (`NSApplicationActivationPolicyProhibited`) strictly inside `if getattr(self, "_tkloaded", False):`.
   - `tab:provider_reliability`: `515 + 449 + 224 + 108 + 95 + 29 + 28 + 5 = 1,453` runs; all `8` row sums and acceptance rates (`87.2%, 84.0%, 70.1%, 74.1%, 44.2%, 48.3%, 71.4%, 100.0%`) and the `53` non-accepted legacy proxy breakdown (`25 + 12 + 5 + 3 + 8 = 53`; `47.2%, 22.6%, 9.4%, 5.7%, 15.1%`) verified exact.
5. **Campaign Telemetry, 4-Phase Natural Experiment & Post-Snapshot Delta (`sections/05_empirical_scaling_evaluation.tex`, `sections/08_appendices.tex`):**
   - Recomputed directly from `council_tasks.json` and `scaling_telemetry.json` at lock `2026-12-08 18:58:26 EST`: `625` dispatches (`209` Carbon, `209` Opus, `207` Neon), `609` unique keys, `16` retries (`2.56%`: `4 + 4 + 5 + 3`), `212` sub-batches (`206`x3, `1`x2, `5`x1), `178` burst waves, `584` single-attempt completed reports (`577` `<2h` at `30.19 / 32.78 / 50.99 min`, `7` `>=2h` tails with exact byte sizes `10,888; 18,978; 30,477; 16,137; 27,271; 18,750; 51,437`).
   - All `13` slice rows in `tab:slice_latency_profile`, all `32` hourly rows in `tab:32h_timeline` (`sum = 625 / 212 / 584`), all `4` MECE phases in `tab:four_phase_natural_experiment` (`256 + 47 + 150 + 131 = 584`; Phase 4 vs Phase 2 `+33.2%` median, `+53.9%` mean, `+74.3%` p90, `6/7 = 85.7%` tails), Phase 2 vs Phase 4 repo launch shares (`48`: `21/15/6/6/0`; `135`: `42/27/24/24/18`), and all `6` rows of `tab:seat_straggler_barrier` (`196 + 194 + 194 = 584`; `N = 188` triplets, fastest `154/18/16`, slowest `10/66/112`, median spread `18.83 min`) verified exact.
   - Post-snapshot window (`18:58:26`–`19:36:00 EST`): `council_tasks.json` advances from `625` (`609` unique) to `643` (`627` unique, `16/643 = 2.49%` retries, final timestamp `19:35:51.x EST`); `hand1` `336cc74` diff verified at `+732 / -2,485 = -1,753` net lines; `paper_orchestra_tasks.json` advances from `40` (`24` at `18:49:33 EST` + `16` at `18:55:17 EST`) to `48` (`+8` Carbon at `19:28:32 EST`).
6. **Figure-to-Manuscript Parity (`figures/p03_common.py`) & `strict=True` `xfail` Inventory (`tab:xfail_inventory`):**
   - Executed `p03_common.internal_checks()`, `p03_common.verify_against_manuscript()` (`67` table rows, `87` sentences/values), and `p03_common.cross_check_dossier()` (`status: passed`), plus visual inspection of all five `600 dpi` PNGs.
   - Verified `xfail` source markers directly on repository commits: `tk1` `744e8cc0` (`4` markers: `3` `@pytest.mark.xfail` + `1` `marks=pytest.mark.xfail` expanding to `5` items, vs `5` markers / `6` items on `14990fa5`), `glove1` `3239eae` (`8` decorators -> `10` items), `dog1` `27fecef`/`f208d81` (`12` decorators -> `14` items), and `0` on `hand1` (`764b939`, `336cc74`; `512/512` CAD/guide in P09, `321/321` firmware/app in P10), `robotics-builds` (`989/989` tests, `106` BOM rows in P15), and `site` (`2169275`).

---

## 4. Remaining Non-Blocking Findings (`0` Critical, `0` Major, `2` Minor) & Path to `10.0`

| ID | Severity | Location | Finding & Verification Trace | Deduction |
|---|---|---|---|---:|
| **m1** | `minor` | `sections/06_multi_family_paperorchestra.tex:35` | Writes *"Opus averaged 3,304-word reviews with a 0.57\,\% blind pass rate~\citep{tk2026p01}"*. In `tk2026p01` (`sections/04_calibration_and_orthogonality.tex:71`), `paper1-blind-council-scaling/raw_materials/experimental_log.md:13`, and Paper 03's own `sections/05_empirical_scaling_evaluation.tex:216`, `3,304` words is Opus's **median** report length, whereas its arithmetic mean is `3,460` words. Because Paper 03 explicitly distinguishes `Med.` and `Mean` across Tables 5–7, replace *"averaged 3,304-word reviews"* with *"wrote 3,304-word median reviews"*. *(Note: `1/176 = 0.568%` rounds accurately to both `0.57%` here and `0.6%` in `tk2026p01`.)* | `-0.1` (A6) |
| **m2** | `minor` | `sections/06_multi_family_paperorchestra.tex:37` | Writes *"Carbon reached 84.9\,\% single-seat Major-defect coverage with 35~sole catches~\citep{tk2026p01}"*. In `tk2026p01` (`sections/05_coverage_and_shapley.tex:39,70,85,105,158`), `118/139 = 84.9%` and `SH_C = 35` are defined on Target (C): **Critical-or-Major (`C/M`)** round-level coverage (`139` council-flagged `C/M` blind rounds), not Major-only defects. Replace *"Major-defect coverage"* with *"Critical/Major-defect coverage"*. | `-0.1` (A6) |

*(Trivial `0.0`-deduction observation at `sections/08_appendices.tex:223`: `tab:xfail_inventory` note `a` defines `Dec.` as `@pytest.mark.xfail(strict=True)` source decorators; on `tk1` `744e8cc0`, `3` are `@pytest.mark.xfail` function decorators and the `4`th at `tests/test_actuator_interfaces.py:110` is a `pytest.param(..., marks=pytest.mark.xfail(strict=True, ...))` marker. The `4` markers / `5` items count is exact.)*

- **What would make A6 a 10 (`visual_rubric.md` §1):** Apply the two two-word precision edits in `m1` (`sections/06_multi_family_paperorchestra.tex:35`, *"median"* instead of *"averaged"*) and `m2` (`sections/06_multi_family_paperorchestra.tex:37`, *"Critical/Major-defect"* instead of *"Major-defect"*).
