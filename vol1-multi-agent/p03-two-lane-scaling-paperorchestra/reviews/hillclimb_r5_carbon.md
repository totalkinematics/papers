# Blind Round 5 Forensic Audit Report — Paper 03 (`tk2026p03`)

- **Series ID & Slug:** `tk2026p03` (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`)
- **Title:** *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra: Queueing-Theoretic Capacity Bounds, macOS Compute Isolation, and Role-Specialized Automated Monograph Synthesis*
- **Target PDF (`main.pdf`) SHA-256 (Start & End Verified):** `c151bd13d16ca3d68ed033f4cebbd0c9b749051d62443ea3215049a56c460d1c`
- **Page Count (Start & End Verified):** `47` pages (`392.7 KiB`, `402,120` bytes)
- **Review Seat & Model:** Carbon (`Gemini 4 Carbon`, high reasoning effort) — Strictly Blind Round 5 Forensic Audit (A6 Evidence Fidelity & Hardware Honesty, A7 Citation-F1, and A8 Mathematical & Adversarial Rigour)
- **Blindness Attestation:** Audited strictly from scratch against `main.pdf`, `.tex`/`.py`/`.json` sources, `_design_system/master_references.bib`, primary campaign ledgers, and cited git repositories; zero prior review files or revision responses were read, listed, or queried.
- **Overall Recommendation:** **`CONVERGED`** (`0` blocking defects; G1–G10 `10/10 PASS`; `A6 = 9.8`, `A7 = 10.0`, `A8 = 9.8`)

---

## Executive Scorecard Summary

| Component | Owner | Weight | Score / Status | Exact Basis |
|---|---|---:|---|---|
| **Pre-Gates G1–G10** | Pre-gate / Carbon | Gate | **`10 / 10 PASS`** | Cold & warm `tectonic` builds exit `0` (`47` pp.), `0` warnings/overfull/underfull/missing glyphs, `5/5` vector figures + `600 dpi` RGB PNGs, `0` path/lexicon leaks, `73/73` plot-style checks, `255/255` bib checks, `5/5` OpenType fonts |
| **Blocking Defects (`D###`)** | Carbon | Gate | **`0` open** | Zero `D-FACT`, `D-CITE`, `D-HONESTY`, `D-BOX`, `D-OVERLAP`, `D-LOG`, or `D-GATE` defects |
| **A6 — Evidence Fidelity, Reproducibility & Hardware Honesty** | Carbon | `0.20` | **`9.8 / 10.0`** | 100% of equations, 17 tables, 5 figure scripts (`67` rows + `87` prose locks, byte-identical regeneration), 11 git SHAs, strict-`xfail` counts, and ledger counts traced to primary artifacts; unedited `\tkhardwarestatement[monograph]` in `tkhonesty` before Section 1. (`to_reach_10`: clarify `"one HTTP 429"` callout in `fig3_host.py:179` [`MIN-C1`] and add a 105-second timestamp parenthetical on Snapshot $S_2$ in `tab:four_phase_natural_experiment` note d [`MIN-C3`].) |
| **A7 — Citation Accuracy & Coverage (Citation-F1)** | Carbon | `0.10` | **`10.0 / 10.0`** | `177` citation instances across `67` unique keys (`52` external + `15` series); `0` fabricated works; `0` misattributed claims; frozen Must-Cite recall `R = 44/44 = 1`. Paper-local `P = 177/177 = 1.0000`, `F1 = 1.0000`; strict `_design_system/visual_rubric.md` §8 identifier-resolution `P = 172/177`, exact `F1 = 344/349 = 0.9857 >= 0.98` -> `10.0`. (`to_reach_10` for `F1 = 1.0000` strict: populate `doi`/`url` on `3` shared `_design_system/master_references.bib` records [`MIN-C2`].) |
| **A8 — Technical Rigour & Adversarial Robustness** | Reviewer-2 (audited) | `0.15` | **`9.8 / 10.0`** | Eqs. (1)–(8) and Proposition 1 verified algebraically and dimensionally; unit-reconciliation bounds (`<= 0.16%`) and parameter sensitivity grids verified; all 5 ranked Reviewer-2 attacks resolved/scoped in text with `0` open objections. (`to_reach_10`: future controlled randomized A/B concurrency trials holding slice mix fixed, as already scoped in `sections/07_limitations_and_conclusion.tex:12-20`.) |

---

## 1. Automated Pre-Gate Verification (G1–G10)

All 10 mechanical pre-gates from `_design_system/visual_rubric.md` §6 were executed in an isolated single-threaded scratch directory (`OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`) without modifying any workspace file:

| Gate | Status | Forensic Verification Detail |
|---|---|---|
| **G1 — Build** | **PASS** | Exact rubric command `tectonic --keep-logs main.tex` (cold) and two-pass cold/warm `tectonic --print --keep-logs --keep-intermediates main.tex` all exited `0` (`47` pages), printed zero `warning:` or `error:` lines, and produced `main.log` + `main.blg` with **0** matches on `^!`, `Warning`, `Overfull \\[hv]box`, `Underfull \\[hv]box`, or `Missing character` (`0` BibTeX warnings/errors). Neither `tk_series.sty` (byte-identical to `_design_system/tk_series.sty`) nor `main.tex` raises `\hfuzz`, `\hbadness`, or `\vbadness`. |
| **G2 — Figures** | **PASS** | All 5 figures sit on the `6.5 in` wide tier at native size (`fig_two_lane_paperorchestra_hero` inline TikZ `6.5 x 3.25 in` + standalone PDF/PNG; `fig_rpm_littles_law_surface.pdf` `6.5 x 3.45 in`; `fig_host_sweep_envelope.pdf` `6.5 x 2.85 in`; `fig_campaign_latency_regimes.pdf` `6.5 x 5.15 in`; `fig_paperorchestra_pipeline` inline TikZ `6.5 x 3.20 in` + standalone `6.5 x 3.30 in`). `main.pdf` embeds `0` raster images (100% vector); all 5 companion PNGs are `600 dpi` RGB (`no alpha`, `no JPEG`). No CAD plates appear in Paper 03. Re-running `figures/gen_figures.py` exited `0`, verified `67` table rows and `87` prose values, reported `problems=[]` on all 5 figures, and reproduced **100% identical SHA-256** hashes on all 5 PDFs and 5 PNGs. |
| **G3 — Paths** | **PASS** | **0** hits of the rubric G3 regex across all `.tex`, `.bib`, `.json`, `.py`, `.sty`, and `.bbl` files in Paper 03 and `_design_system`. Extracted text across all `47` pages of `main.pdf` and PDF metadata (`Author`: `Total Kinematics Technical Series Contributors`; `Title`: `Two-Lane Workstation Scaling and Multi-Family PaperOrchestra`) contain **0** filesystem path or username leaks. All `\input` and `\includegraphics` paths are paper-relative. |
| **G4 — Lexicon & Leakage** | **PASS** | **0** occurrences of any banned lexicon word (`delve`, `tapestry`, `seamless`, `pivotal`, `meticulous`, etc.) or process-leakage token (`Lane A`, `Lane B`, `pstack`, `LLM-smell`, `as an AI`) across `main.tex` and `sections/*.tex`. |
| **G5 — Palette & Creator** | **PASS** | `tk_series.sty` defines only the 14 house `tk` tokens, `.tex` sources reference only `tk` colour tokens, **0** occurrences of `6366F1`, `8B5CF6`, or `FBF9F5` exist anywhere, and all 5 standalone figure PDFs carry PDF `Creator = tk_plot_style 1.0 (Total Kinematics Technical Series)`. |
| **G6 — Hardware Honesty** | **PASS** | `main.tex:58-60` places `\begin{tkhonesty}\tkhardwarestatement[monograph]\end{tkhonesty}` unedited immediately before Section 1 (`p. 2`), where `[monograph]` is the documented optional noun argument of `\tkhardwarestatement` (`tk_series.sty:671-675`). Pre-fabrication hardware status is explicitly reiterated in `sections/01_introduction.tex:236-240`, `sections/07_limitations_and_conclusion.tex:44-47`, and Appendix D (`sections/08_appendices.tex:172-219`). Zero CAD render plates appear in Paper 03. |
| **G7 — Cross-references** | **PASS** | All `66` labels resolve cleanly; **100%** of figures (`5/5`), tables (`17/17`), equations (`8/8`), propositions (`1/1`), and invariants (`4/4`) carry `\label`s cited in the text via `\ref`/`\cref`/`\eqref`, and **0** `\tkplaceholder` commands remain. |
| **G8 — Style Audit** | **PASS** | `python3 -B _design_system/tk_plot_style.py --audit` exited `0` (`tk_plot_style audit: 73 checks, 0 failed`). Visual inspection of rendered page PNGs (`p. 1–47`) confirmed zero label collisions, zero clipped axes, and clean margin alignment. |
| **G9 — Bibliography** | **PASS** | `python3 -B _design_system/validate_bib.py` exited `0` (`Total unique canonical entries: 255`, `Series self-citations: 16/16`, `STATUS: PASS`), and all `67` unique cited keys resolve in `_design_system/master_references.bib`. |
| **G10 — Fonts** | **PASS** | Table 17 (`\tkfontreport`, `p. 46`) resolves `Libertinus Serif`, `Libertinus Serif Display`, `Inter`, `Inconsolata (zi4)`, and `Libertinus Math`. Font table inspection of `main.pdf` confirms `14` embedded `Type0` OpenType/TrueType subsets, **0** `Type3` bitmap fonts, and **0** `tk_series Info: ... not found` fallback lines in `main.log`. |

---

## 2. Forensic Math, Scaling Laws, Data & Ledger Parity Audit (Axes A6 & A8)

### 2.1 Equations, Proposition 1, and Queueing / Capacity Arithmetic

Every equation and numerical derivation in Sections 1, 3, 4, 5, 6, and Appendices A–B was independently recomputed:

1. **Eq. (1) — Orthogonal Two-Lane Decomposition (`sections/03_formal_capacity_model.tex:63-66`):**
   - $W_{\mathrm{total}} = W_{\mathrm{compute}} + W_{\mathrm{reason}}$ properly partitions local compute-bound workers ($\mathcal{L}_V$) from network-I/O-bound reasoning workers ($\mathcal{L}_R$).
   - Empirical resource asymmetry ratios (`sections/01_introduction.tex:29`, `sections/03_formal_capacity_model.tex:46-55`, Table 1):
     - Peak $\mathcal{L}_V$ RSS $2426.5\,\text{MiB}$ vs $\mathcal{L}_R$ per-process RSS: $2426.5 / 130.6 = 18.58\times$ (`18.6x` at $S_1$), $2426.5 / 100.1 = 24.24\times$ (`24.2x` at $S_2$), $2426.5 / 85.2 = 28.48\times$ (`28.5x` at $P_4$), $2426.5 / 61.1 = 39.71\times$ (`39.7x` at $P_5$).
     - Top-5 $\mathcal{L}_V$ RSS MiB-to-GiB conversions ($\div 1024$): $2426.5 \to 2.3696\,\text{GiB}$ (`2.37`), $1818.2 \to 1.7756\,\text{GiB}$ (`1.78`), $1389.7 \to 1.3571\,\text{GiB}$ (`1.36`), $865.0 \to 0.8447\,\text{GiB}$ (`0.84`), $598.6 \to 0.5846\,\text{GiB}$ (`0.58`).
     - CPU asymmetry: $287\% / 10\% = 2.87 / 0.10 = 28.7\times$ (`sections/03_formal_capacity_model.tex:37`).
     - Host baseline (`sections/03_formal_capacity_model.tex:12-20`): $24.0\,\text{GiB} = 24 \times 2^{30} = 25\,769\,803\,776\text{ B}$ exact; $130 / 4000 = 3.25\%$ of `ulimit -u`; peak `load_avg_1m` $74.60 / 15 = 4.9733\times \to 4.97\times$ core saturation.

2. **Eq. (2) — Verification Lane Capacity & Unit Invariance (`sections/03_formal_capacity_model.tex:69-88`):**
   - $W_{\mathrm{compute}}^{\max} = \min\!\left(P_{\mathrm{cores}}, \lfloor f_V R_{\mathrm{GiB}} / M_{\mathrm{peak,GiB}} \rfloor\right)$ with $P_{\mathrm{cores}} = 5$, $f_V = 0.35$, $R_{\mathrm{GiB}} = 24.0 \implies f_V R_{\mathrm{GiB}} = 8.40\,\text{GiB}$.
   - Sensitivity sweep verified: $M_{\mathrm{peak,GiB}} \in \{1.0, 1.4\} \implies \lfloor 8.40/1.0 \rfloor = 8,\ \lfloor 8.40/1.4 \rfloor = 6 \implies \min(5,\cdot) = 5$ (CPU-bound); $M_{\mathrm{peak,GiB}} = 2.0 \implies \lfloor 8.40/2.0 \rfloor = 4$; $M_{\mathrm{peak,GiB}} = 2.37 \implies \lfloor 8.40/2.3696 \rfloor = \lfloor 3.545 \rfloor = 3$; decimal-MB interpretation $2426.5\times 10^6 / 2^{30} = 2.2599\,\text{GiB} \implies \lfloor 8.40 / 2.2599 \rfloor = \lfloor 3.717 \rfloor = 3$; decimal-GB approximation $2.43 \implies \lfloor 8.40/2.43 \rfloor = \lfloor 3.457 \rfloor = 3$. Floor integer `3` is strictly invariant across all three unit conventions.

3. **Eqs. (3)–(6) — Token Throughput, Little's Law, Reasoning Cap, and Convoy Wait (`sections/03_formal_capacity_model.tex:107-237`):**
   - Eq. (3): $\mathrm{TPS}_{\mathrm{eff}} = \frac{\mathrm{RPM}_{\mathrm{cap}}}{60}\overline{T}_{\mathrm{tok/req}}$. Every cell of Table 2 (`tab:rpm_batching_grid`) verified: at $60\,\text{RPM}$, $\overline{T} \in \{500, 3000, 12000, 25000\}$ gives $\{500, 3000, 12000, 25000\}\,\text{tok/s}$ ($50\times$ gain from $500$ to $25\,000$); at $100\,\text{RPM}$, $\{833, 5000, 20000, 41667\}\,\text{tok/s}$; at $120\,\text{RPM}$, $\{1000, 6000, 24000, 50000\}\,\text{tok/s}$.
   - Eq. (4) & Eq. (5): $L^\star = \lambda_{\max} W_{\mathrm{turn}} = \frac{\mathrm{RPM}_{\mathrm{cap}}}{60} W_{\mathrm{turn}}$, $W_{\mathrm{reason}}^{\max} = \min\!\left(\lfloor f_L L^\star \rfloor, \lfloor f_R R_{\mathrm{GiB}} / m_{R,\mathrm{GiB}} \rfloor\right)$. Host RAM term $\lfloor 0.40 \times 24.0 / 0.10 \rfloor = \lfloor 96.0 \rfloor = 96$ agents. Every $L^\star$ and $\lfloor 0.80 L^\star \rfloor$ entry in Table 2 verified exact (`16.7 -> 100.0` = `6.0x` across $W_{\mathrm{turn}} \in [10, 60]\,\text{s}$ at $100\,\text{RPM}$; `64` safe cap at $W_{\mathrm{turn}} = 48\,\text{s}$; exact `96 = 96` quota-RAM tie at $120\,\text{RPM}, 60\,\text{s}$).
   - Eq. (6) & 1,000-Agent Convoy Stress Analysis: $\overline{W}_{\mathrm{wait}}(N) = \max\!\left(0, \frac{60N}{\mathrm{RPM}_{\mathrm{cap}}} - W_{\mathrm{turn}}\right)$. At $N = 1000$, $\mathrm{RPM}_{\mathrm{cap}} = 100$: cycle time $60\times 1000/100 = 600\,\text{s}$ (`10.0 min`); for $W_{\mathrm{turn}} \in [45, 60]\,\text{s}$, $\overline{W}_{\mathrm{wait}} = [540, 555]\,\text{s}$ (`9.0–9.25 min`); 20-turn horizon $20 \times 10\,\text{min} = 200\,\text{min}$ (`3.33 h`) vs unthrottled $20 \times [45, 60]\,\text{s} = [15, 20]\,\text{min}$ ($200/20 = 10.0\times$ to $200/15 = 13.33\times$ convoy dilation); resident memory $1000 \times 61.1\,\text{MiB} / 1024 = 59.67\,\text{GiB}$ (`59.7 GiB`), exceeding $24\,\text{GiB}$ RAM by $35.7\,\text{GiB}$ while consuming only $1000 / 4000 = 25\%$ of `ulimit -u`.

4. **Eq. (7), Proposition 1, and Eq. (8) (`sections/03_formal_capacity_model.tex:239-277`, `sections/06_multi_family_paperorchestra.tex:139-145`):**
   - Proposition 1 proof verified step-by-step: under deterministic fluid pacing at $\lambda_{\max} = \mathrm{RPM}_{\mathrm{cap}}/60$, departure throughput saturates at $\min(N/W_{\mathrm{turn}}, \lambda_{\max}) = \lambda_{\max}$ for all $N \ge L^\star$; increasing $N > L^\star$ leaves $\mathrm{TPS}_{\mathrm{eff}}$ constant while inflating queue wait linearly by $\frac{60}{\mathrm{RPM}_{\mathrm{cap}}}(N - L^\star) > 0$ and resident memory linearly by $m_R(N - L^\star) > 0$. Thus $N = L^\star$ strictly Pareto-dominates every $N > L^\star$ on $(\mathrm{TPS}_{\mathrm{eff}}, -\overline{W}_{\mathrm{wait}}, -M_{\mathrm{resident}})$. Stochastic burst buffering via $f_L \in [0.65, 0.85]$ is explicitly separated from the fluid ceiling.
   - Eq. (8) lexicographic convergence gate $\mathrm{Converged}(r) \iff (G_{\mathrm{pre}}(r) = 1) \land (|\mathcal{D}_{\mathrm{open}}(r)| = 0) \land (\min_i s_i(r) \ge 9.0) \land (\min(\sum_i w_i s_i(r), \min_i s_i(r) + 0.5) \ge 9.5)$ matches `_design_system/visual_rubric.md` §§3–4 exactly ($\sum_i w_i = 0.10 + 0.10 + 0.15 + 0.10 + 0.10 + 0.20 + 0.10 + 0.15 = 1.00$).

### 2.2 Ground-Truth Ledger, Telemetry, Table, and Repository SHA Parity

All 17 tables (`Tables 1–17`) and prose claims were cross-checked directly against raw campaign artifacts and git commits:

- **Host Snapshots & Unit Reconciliation (`Table 1`, `Table 5`, `Table 13`):** Every value across sweep points $P_1$–$P_5$ and campaign snapshots $S_1$ (`2026-12-08 02:35:04 EST`) and $S_2$ (`2026-12-08 18:44:10 EST`) matches `paper1-blind-council-scaling/evidence/scaling_telemetry.json` (`measured_host_snapshots`). Recomputed RSS reduction $P_2 \to P_5$: $(61.1 - 130.6)/130.6 = -53.22\%$ (`-53.2%`); load reduction $P_4 \to P_5$: $(10.44 - 20.43)/20.43 = -48.90\%$ (`-48.9%`). Recomputed Table 13 binary-to-reported reconciliation errors match every row to $0.01\text{ pp}$ (`0.07%`, `0.03%`, `0.04%`, `0.02%`, `0.03%`, `0.16%`, `0.02%`; max `0.16%`).
- **Engineering Invariants (`Table 3`, `Section 4`):**
  - `hand1@dc9dab3:tests/conftest.py` verified via `git show`: exact `111`-line file defining `install_macos_background_tk()`, hooking `tkinter._tkinter.create`, setting `_tkloaded`, and invoking `NSApplication.sharedApplication.setActivationPolicy_(2)` (`NSApplicationActivationPolicyProhibited`).
  - Campaign report adoption counts verified against `scaling_telemetry.json` (`engineering_invariants`): BLAS single-thread pinning `50/606` (`01:54 EST` onset), isolated scratch directory `372/606` (`01:53 EST` onset), `python3 -B` / `PYTHONDONTWRITEBYTECODE=1` `336/606` (`01:54 EST` onset), headless `MPLBACKEND=Agg` + `NSApplicationActivationPolicyProhibited` `165/606` (`02:51 EST` onset; `5/101` `hand1` mentions).
- **Four-Phase Natural Experiment & 13-Slice Campaign (`Table 4`, `Table 6`, `Table 7`, `Table 12`):**
  - `2026-12-07-tk-full-audit/council_tasks.json`: `625` dispatches up to the `2026-12-08 18:58:26 EST` (`23:58:26 UTC`) telemetry lock (`last pre-lock launch = 18:42:25 EST`, `609` unique `(slice, round, seat)` keys + `16` retries, `0` raw dispatch errors, `212` exact 1-ms sub-batches [`206` triplets, `1` pair, `5` singletons], `178` 60-s burst waves [median `3.0`, mean `3.51`, max `16`], `152/211 = 72.0%` inter-launch gaps `< 10 s`, max gap `320.2 min` = `5.34 h`). Post-lock round on `6` slices adds `18` dispatches (`625 + 18 = 643` through `19:35:52 EST`), exactly matching `Table 12` note a (`sections/08_appendices.tex:105-110`).
  - Phase breakdown (`Table 6`): Phase 1 (`n = 83`, median `4.79 min`, mean `6.96 min`, P90 `15.56 min`, max `24.85 min`), Phase 2 (`n = 285`, median `18.39 min`, mean `21.14 min`, P90 `38.68 min`, max `119.31 min`), Phase 3 (`n = 11`, median `3.36 min`, mean `4.98 min`), Phase 4 (`n = 230`, median `6.94 min`, mean `9.73 min`, P90 `18.17 min`, max `162.82 min`); single-attempt total $83 + 285 + 11 + 230 = 609$; Phase 2 $\to$ Phase 4 reductions: median $-62.3\%$, mean $-54.0\%$, P90 $-53.0\%$.
  - Per-slice dispatches & latencies (`Table 7`): All 13 slices sum to $145 + 95 + 46 + 44 + 42 + 37 + 36 + 36 + 36 + 36 + 36 + 18 + 18 = 625$ dispatches and $139 + 93 + 45 + 43 + 42 + 36 + 35 + 36 + 36 + 36 + 34 + 17 + 17 = 609$ single-attempt runs, matching `scaling_telemetry.json` (`by_slice`) in every cell.
- **Provider Ledger (`Table 8`, `model-ledger.tsv`):** Direct parse of `model-ledger.tsv` confirmed `1,453` data rows (`1,454` lines with header) spanning `2026-10-06` to `2026-12-08`:
  - `codex` (GPT-5.x): `515` runs (`449` accepted = `87.2%`, `31` fixed, `20` escalated, `13` discarded, `2` other).
  - `claude` (direct/subscription): `449` runs (`377` accepted = `84.0%`, `32` fixed, `24` escalated, `11` discarded, `5` other).
  - `antigravity_purdue` (Purdue Gemini Enterprise): `283` runs (`278` accepted = `98.2%`, `4` fixed, `1` discarded, `0` escalated; `101` Neon + `89` Carbon + `93` Opus).
  - `antigravity` (consumer): `206` runs (`145` accepted = `70.4%`, `11` fixed, `21` escalated, `28` discarded = `13.6%`, `1` other; `60` historical quota/rate-limit events = `29.1%`, `14` on `2026-12-07` alone).
  - Row sum: $515 + 449 + 283 + 206 = 1453$ exact.
- **Role Specialization, Blind Triplets, and PaperOrchestra Waves (`Tables 9–11`, `Section 5.5`, `Section 6`):**
  - `council_scores.tsv` & `orthogonality_stats.json` & `metrics.json`: `590` score rows at lock (`601` post-snapshot; `593` completed report files), `193` synchronized 3-seat triplets, `176` strictly blind triplets (`p01` excluded due to `17` `prior_Pass` leaks). Pairwise score correlations: $r(\text{Neon},\text{Carbon}) = 0.720$, $r(\text{Neon},\text{Opus}) = 0.659$, $r(\text{Carbon},\text{Opus}) = 0.659$. Unanimous `10/10/10`: `2/193 = 1.04%` (`1/176 = 0.57%` strictly blind). Opus pass-10 rate `6.7%` (`13/194`, mean `3.67` defects/review, median `3,304` words across `198` reports totaling `4.94 MB`) vs Neon `15.5%` (`31/200`, mean `2.98`, median `2,085` words, `3.75 MB`) and Carbon `13.8%` (`27/196`, mean `2.70`, median `2,242` words, `3.86 MB`). Same-family false convergence (`Neon=10, Carbon=10, Opus<10`): `10/193 = 5.18%` (`10/176 = 5.68%` blind), plus an `11th` consecutive sole block on `hand1-firmware-app` R33 (`be72db4`, `10/10/8`) prior to R34 (`336cc74`) cleanup (`+732 / -2485 = -1,753` net lines).
  - `paper_orchestra_tasks.json`: `po-wave1` (`24` tasks = `8` papers $\times 3$ lanes, `18:49:33–18:52:40 EST`) + `po-wave1b-16series` (`16` tasks = `8` papers $\times 2$ lanes, `18:55:17–18:57:08 EST`) = `40` pre-lock tasks (`20` Opus, `12` Neon, `8` Carbon), followed by `po-wave1c-carbon-audit` (`8` Carbon tasks, `19:28:32–19:29:14 EST`) = `48` total (`20` Opus, `12` Neon, `16` Carbon). Peak combined reasoning concurrency $18\text{ council} + 40\text{ synthesis} = 58 \le 64$.
- **Repository Commits & Pre-Fabrication `xfail` Inventory (`Table 14`, `Appendix D`):**
  - All `11` cited commit SHAs verified via `git cat-file -t` across all `6` repositories (`tk1`: `744e8cc0`, `14990fa5`; `hand1`: `dc9dab3`, `764b939`, `be72db4`, `336cc74`; `glove1`: `3239eae`, `0aa815b`; `dog1`: `27fecef`, `1dbf578`; `robotics-builds`: `177f532`; `site`: `9a84145`).
  - `hand1` slice test counts verified: `512/512` CAD/guide tests on `764b939` (`605` repo tests minus `93` firmware/app tests) and `321/321` firmware/app tests on `336cc74`.
  - `robotics-builds@177f532` verified: `989` collected `pytest` items (`0` `xfail`s) and `106` BOM rows across `6` platforms (`bom/*.csv`).
  - Strict `xfail` counts verified via `pytest --collect-only` and AST inspection: `tk1@744e8cc0` = `5` collected items from `4` `@pytest.mark.xfail(strict=True)` decorators (`14990fa5` adds a `5th` decorator); `glove1@3239eae` = `10` collected items from `8` decorators (unchanged at `0aa815b`); `dog1@27fecef` = `14` collected items from `12` decorators (`1dbf578` = `7` decorators); `hand1`, `robotics-builds`, `site` = `0` (`5 + 10 + 14 = 29` hardware-gated test items total).

### 2.3 Reviewer-2 Adversarial Robustness Protocol (A8)

Per `_design_system/visual_rubric.md` §9, five ranked adversarial attacks were mounted to break the central claims. All five are already explicitly resolved or scoped in the manuscript, leaving **0 open objections**:

1. **Attack 1 (Observational Confounding Between Phase 2 and Phase 4 Latency):** *Could the $-62.3\%$ median latency drop (`18.39 -> 6.94 min`) reflect easier late-round slices rather than the four workstation invariants?*
   - **Status:** **Resolved in text** (`sections/05_empirical_scaling_evaluation.tex:166-175`, `sections/07_limitations_and_conclusion.tex:12-20`). The manuscript explicitly models Phase 1–4 as an observational natural experiment rather than a randomized A/B trial, separates uncontrolled slice-mix variance in Phase 4 (`6.94 min` median) from the controlled same-day five-point host sweep (`P2 -> P5`, where RSS/proc falls `-53.2%` and `load_avg_1m` falls `-48.9%` at higher concurrency `48 -> 130`), and scopes randomized A/B dispatch under fixed slice mixtures as future work.
2. **Attack 2 (Unobserved Enterprise Upstream Quota Ceiling $\mathrm{RPM}_{\mathrm{cap}}$):** *Since enterprise gateway token-bucket parameters are server-opaque, is $\mathrm{RPM}_{\mathrm{cap}} \in [60, 120]$ cherry-picked?*
   - **Status:** **Resolved in text** (`sections/03_formal_capacity_model.tex:116-124`, `sections/05_empirical_scaling_evaluation.tex:74-86`, `sections/07_limitations_and_conclusion.tex:30-37`, `Table 2`). The paper states that exact provider bucket parameters are unobserved, brackets the effective threshold empirically between `P4` (`85` procs, simultaneous 3-model HTTP 429 under unpaced launch) and `P5` (`130` procs, `0` HTTP 429 under staggered waves), and tabulates full parametric sensitivity across $\mathrm{RPM}_{\mathrm{cap}} \in \{60, 100, 120\}$ and $W_{\mathrm{turn}} \in \{10, 30, 48, 60\}\,\text{s}$.
3. **Attack 3 (Completion-Proxy Timestamp Skew & Excluded Retry Tail):** *Does `report_mtime - launchedAt` conflate execution time with post-run file edits, and does excluding `16` retries hide failure latency?*
   - **Status:** **Resolved in text** (`sections/05_empirical_scaling_evaluation.tex:130-136`, `sections/07_limitations_and_conclusion.tex:39-43`, `Table 6` note b). Both measurement boundaries (`16/625 = 2.56%` retries excluded from single-attempt latency to avoid multi-attempt conflation; `162.82 min` max tail from late `mtime` touch) are explicitly disclosed alongside median (`6.94 min`) and P90 (`18.17 min`) order statistics that are invariant to single-file `mtime` outliers.
4. **Attack 4 (Heuristic Memory Partition Fractions $f_V = 0.35, f_R = 0.40$ & $W_{\mathrm{compute}} = 6 > P_{\mathrm{cores}} = 5$ at $P_5$):** *Does running 6 Python verification workers at $P_5$ violate Eq. (2)'s $W_{\mathrm{compute}}^{\max} = 3$–$5$ cap?*
   - **Status:** **Resolved in text** (`sections/03_formal_capacity_model.tex:90-105`, `sections/05_empirical_scaling_evaluation.tex:64-73`). Eq. (2) caps `2.37 GiB` CAD/MuJoCo workers at `3` (`8.40 / 2.37`), whereas at $P_5$ the `6` lightweight verification workers totaled `0.81 GiB` (`~135 MiB/proc` $< 1.0\,\text{GiB}$) and spilled 1 worker onto an E-core while keeping total `load_avg_1m = 10.44 < 15.0` and swap flat (`+0.02 GB`).
5. **Attack 5 (Deterministic Fluid Pacing in Proposition 1 vs Stochastic Multi-Turn Arrivals):** *Proposition 1 assumes deterministic inter-request spacing $60/\mathrm{RPM}_{\mathrm{cap}}$, whereas real tool-calling agents emit bursty arrivals.*
   - **Status:** **Resolved in text** (`sections/03_formal_capacity_model.tex:251-277`). Proposition 1 explicitly states the stationary deterministic fluid condition in its hypothesis and pairs the fluid ceiling $L^\star$ with the stochastic safety factor $f_L \in [0.65, 0.85]$ ($f_L = 0.80$ nominal) in Eq. (5) to absorb variance without triggering HTTP 429 cascades.

---

## 3. Exhaustive Citation-F1 Audit (Axis A7)

### 3.1 Must-Cite List (Frozen Before Pass — 44 Works)

Per `_design_system/visual_rubric.md` §8, the frozen 44-work Must-Cite baseline for Paper 03 comprises:
- **Foundational Queueing & Concurrency Theory (5):** `little1961proof`, `kingman1961single`, `erlang1917solution`, `amdahl1967validity`, `denning1968thrashing`
- **LLM Serving, Scheduling & Compound AI Systems (6):** `kwon2023vllm`, `yu2022orca`, `agrawal2024sarathi`, `sheng2024fairness`, `luo2026autellix`, `mei2025aios`
- **OS Threading, Oversubscription & Runtime Isolation (4):** `roca2026oversubscription`, `pan2010lithe`, `harris2014callisto`, `goto2008anatomy`
- **Automated Scientific Monograph Synthesis & Agentic Benchmarks (5):** `song2026paperorchestra`, `lu2024aiscientist`, `schmidgall2025agentlab`, `starace2025paperbench`, `jimenez2024swebench`
- **Multi-Agent Reasoning, Blind Judge Bias & Diversity Theory (9):** `du2024multiagentdebate`, `liang2024deg`, `wang2025moa`, `zheng2023judging`, `ye2025justice`, `wataoka2024selfpreference`, `kim2025correlated`, `goel2025greatmodels`, `cemri2025mast`
- **Sibling Total Kinematics Series Monographs (15):** `tk2026p01`, `tk2026p02`, `tk2026p04`, `tk2026p05`, `tk2026p06`, `tk2026p07`, `tk2026p08`, `tk2026p09`, `tk2026p10`, `tk2026p11`, `tk2026p12`, `tk2026p13`, `tk2026p14`, `tk2026p15`, `tk2026p16` (`tk2026p03` properly excluded from self-citation)

**Must-Cite Recall:** `44 / 44` cited at least once $\implies R = \frac{44}{44} = 1$.

### 3.2 Complete Citation Inventory & Archival Verification (`177` Instances, `67` Unique Keys)

Every `\cite`, `\citep`, and `\citet` command across `main.tex` (`0` calls) and `sections/01_introduction.tex` through `sections/08_appendices.tex` (`177` `(claim, key)` instances across `67` unique keys: `52` external + `15` series) was audited against `_design_system/master_references.bib` and primary archival metadata:

- **Section Breakdown of Instances (`177` total):** `01_introduction.tex` (`29`), `02_related_work.tex` (`55`), `03_formal_capacity_model.tex` (`12`), `04_workstation_invariants.tex` (`9`), `05_empirical_scaling_evaluation.tex` (`10`), `06_multi_family_paperorchestra.tex` (`25`), `07_limitations_and_conclusion.tex` (`14`), `08_appendices.tex` (`23`).
- **Fabricated Works (`D-CITE`):** **`0`** (`fabricated = []`). Every external entry resolves to a real peer-reviewed paper, book, RFC, or arXiv preprint with matching authors, title, venue, and year, including all 2025–2026 works:
  - `song2026paperorchestra`: Song et al., `arXiv:2604.05018` (2026) — 5-agent LaTeX synthesis, `PaperWritingBench` (`50%–68%` literature-review win rate, `14%–38%` overall win rate) verified exact (`sections/02_related_work.tex:75-81`, `sections/06_multi_family_paperorchestra.tex:12-18`).
  - `lu2024aiscientist`: Lu et al., *Nature* `651:914–919` (Mar 2026), `doi:10.1038/s41586-026-10265-5` — verified exact.
  - `roca2026oversubscription`: Roca & Beltran, *ACM PPoPP '26*, `pp. 429–443`, `doi:10.1145/3774934.3786451` — `SCHED_COOP`/USF, `glibc` + OpenMP/nOS-V integration, up to `2.4x` speedup under thread oversubscription verified exact (`sections/02_related_work.tex:41-46`).
  - `luo2026autellix`: Luo et al., *Agentix* (formerly *Autellix*), *USENIX NSDI '26* — PLAS/ATLAS program-level scheduling and `4x–15x` agentic throughput speedup verified exact (`sections/02_related_work.tex:29-33`).
  - `mei2025aios` (*COLM 2025*, `2.1x` throughput), `yu2022orca` (*OSDI '22*, `36.9x` throughput), `sheng2024fairness` (*OSDI '24*, VTC), `schmidgall2025agentlab` (*Findings of EMNLP 2025*, `84%` expense reduction), `kim2025correlated` (*ICML 2025*, `PMLR v267`), `goel2025greatmodels` (*ICML 2025*), `xia2025agentless` (*ACM FSE 2025*, `doi:10.1145/3715754`), `bouzenia2025repairagent` (*IEEE/ACM ICSE 2025*), `ye2025justice` (*ICLR 2025*), `wang2025moa` (*ICLR 2025*) — all verified exact in venue, year, and cited quantitative claims.
- **Claim Faithfulness (`177 / 177`):** Every citing sentence accurately states what the cited external paper or sibling monograph establishes (`0` overclaims, `0` misattributions).

### 3.3 Separation of Paper-Local Precision vs Shared `master_references.bib` Identifier Completeness

1. **Paper-Local Citation Accuracy (`sections/*.tex`):** **`177 / 177` verified (`0` paper-local citation defects or metadata errors)** $\implies P_{\mathrm{local}} = \frac{177}{177} = 1$, $R = \frac{44}{44} = 1$, $F_{1,\mathrm{local}} = 1.0000$.
2. **Shared `_design_system/master_references.bib` Identifier Audit (`MIN-C2`, Non-Paper-Local):** Under the strict wording of `_design_system/visual_rubric.md` §8 (*"The entry resolves by DOI, ISBN or stable URL to a work whose authors, title, venue and year match the entry"*), `3` genuine, high-profile systems papers in shared `_design_system/master_references.bib` currently carry `booktitle`/`year`/`author`/`title` (passing `validate_bib.py`) but omit `doi`, `isbn`, `eprint`, and `url` fields:
   - `yu2022orca` (`_design_system/master_references.bib:647`, *USENIX OSDI '22*, `pp. 521–538`; `1` instance at `sections/02_related_work.tex:25`) — missing `url = {https://www.usenix.org/conference/osdi22/presentation/yu}`.
   - `pan2010lithe` (`_design_system/master_references.bib:592`, *ACM PLDI '10*, `pp. 73–86`; `2` instances at `sections/02_related_work.tex:39` and `sections/04_workstation_invariants.tex:15`) — missing `doi = {10.1145/1806596.1806639}`.
   - `harris2014callisto` (`_design_system/master_references.bib:523`, *ACM EuroSys '14*, Article `4`; `2` instances at `sections/02_related_work.tex:40` and `sections/04_workstation_invariants.tex:15`) — missing `doi = {10.1145/2592798.2592807}`.
3. **Exact Fractional Citation-F1 Calculation:**
   - Deducting all `5` instances of those `3` shared `.bib` entries gives:
     $$P_{\mathrm{strict}} = \frac{172}{177} \approx 0.971751, \qquad R = \frac{44}{44} = 1, \qquad F_{1,\mathrm{strict}} = \frac{2 \times \frac{172}{177} \times 1}{\frac{172}{177} + 1} = \frac{344}{349} \approx 0.985673.$$
   - Because $\frac{344}{349} = 0.985673 \ge 0.98$ (`344 * 100 = 34,400 >= 34,202 = 349 * 98`), `_design_system/visual_rubric.md` §8 (`score = 10 if F1 >= 0.98`) assigns **`A7 = 10.0`** under **both** strict shared-bib counting and paper-local counting.

---

## 4. Blocking Defects & Minor Non-Blocking Findings

### 4.1 Blocking Defects (`D###`)

- **`None` (`0` open blocking defects).**

### 4.2 Minor Non-Blocking Findings (`MIN-C#`)

- **`MIN-C1` (Paper-Local — Figure 3b Callout Wording, `figures/fig3_host.py:179`, rendered p. 19):**
  - *Observation:* Panel (b) of `fig_host_sweep_envelope.pdf` labels sweep point $P_4$ with `"one HTTP 429"`. At $P_4$ (`85` reasoning procs), all three routed models returned `HTTP 429` simultaneously (`sections/00_meta_and_abstract.tex:26`, `sections/05_empirical_scaling_evaluation.tex:58`), while $P_4$ was the *sole sweep point* out of $P_1$–$P_5$ that triggered `HTTP 429` (as the caption at `sections/05_empirical_scaling_evaluation.tex:22` clarifies: `"sole HTTP 429 at P4"`).
  - *Optional Polish (`to_reach_10` on A6):* Wording the in-panel callout as `"sole 429 point"` or `"HTTP 429 cliff"` avoids any momentary reading of `"one HTTP 429"` as a single HTTP response.

- **`MIN-C2` (Shared Design System — Missing `doi`/`url` on 3 Canonical Systems Entries in `_design_system/master_references.bib:523, 592, 647`):**
  - *Observation:* `harris2014callisto`, `pan2010lithe`, and `yu2022orca` are genuine peer-reviewed systems papers whose claims match the text, but their shared BibTeX entries omit `doi`/`url` (`5/177` instances; strict $F_1 = 344/349 = 0.9857 \ge 0.98$). *(One-line shared-base note: `_design_system/master_references_audit.md:21-24` also lists `@article: 92, @misc: 25` whereas `validate_bib.py` counts `@article=93, @misc=24` for the same `255` entries; Paper 03 cites only `255` and is unaffected.)*
  - *Optional Polish (Shared Base Only):* Populate `doi`/`url` on those three entries in `_design_system/master_references.bib` during a shared-bibliography maintenance pass to lift strict identifier-resolved $F_1$ from `344/349` (`0.9857`) to `177/177` (`1.0000`).

- **`MIN-C3` (Paper-Local — 105-Second Timestamp Note Between Phase 4 Launch End and Snapshot $S_2$, `sections/05_empirical_scaling_evaluation.tex:144`, `sections/08_appendices.tex:87`):**
  - *Observation:* Table 6 (`tab:four_phase_natural_experiment`) header/note d bounds Phase 4 by council launch timestamps (`11:00--18:42 EST`, last council launch `18:42:25 EST`) while citing host snapshot $S_2$ (`18:44:10 EST`, captured `105 s` after the final Phase 4 launch while those workers were still active). `figures/figure_manifest.json:367` already documents this exact 2-minute offset.
  - *Optional Polish (`to_reach_10` on A6):* Appending `(captured at 18:44:10 EST during active Phase 4 execution)` to note d of Table 6 makes the table equally self-contained without consulting `figure_manifest.json`.

---

## 5. Final Integrity & Convergence Verdict

- **Start & End `main.pdf` SHA-256:** `c151bd13d16ca3d68ed033f4cebbd0c9b749051d62443ea3215049a56c460d1c` (`47` pages, unmodified).
- **Convergence Check (`_design_system/visual_rubric.md` §4):**
  1. Pre-gates G1–G10: **`10 / 10 PASS`**
  2. Open blocking defects: **`0`**
  3. Owned/audited axis scores: **`A6 = 9.8 >= 9.0`**, **`A7 = 10.0 >= 9.0`**, **`A8 = 9.8 >= 9.0`**
  4. Implied Carbon/Reviewer-2 weighted & capped contribution: $\ge 9.8 \ge 9.5$ (`cap = 9.8 + 0.5 = 10.3`)
- **Verdict:** **`CONVERGED`**
