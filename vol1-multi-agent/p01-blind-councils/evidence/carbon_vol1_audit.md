# Carbon Backend Forensic Research & Citation Audit — Volume I (Papers 01–03)

- **Auditor Role:** Gemini 4 Carbon (High) — Lead Backend Forensic Researcher & Citation/Evidence Verifier
- **Audit Timestamp:** `2026-12-08` (post-Wave-1 extraction cross-check)
- **Target Scope (Volume I of the 16-Paper Series):**
  - **Paper 01 (`vol1-multi-agent/p01-blind-councils`):** *Strictly Blind Cross-Family Adversarial Councils*
  - **Paper 02 (`vol1-multi-agent/p02-patch-divergence-trap`):** *The Local Patch Divergence Trap: Longitudinal Forensics of Iterative Self-Patching vs Architectural Reset*
  - **Paper 03 (`vol1-multi-agent/p03-two-lane-scaling-paperorchestra`):** *Two-Lane Workstation Scaling and Multi-Family PaperOrchestra*
- **Audited Dossiers & Bibliographies:**
  - `paper1-blind-council-scaling/evidence/case_studies.md`
  - `paper1-blind-council-scaling/evidence/orthogonality_stats.md` (+ `orthogonality_stats.json`)
  - `paper1-blind-council-scaling/evidence/scaling_telemetry.md` (+ `scaling_telemetry.json`)
  - `paper1-blind-council-scaling/literature/{lit_multiagent,lit_verification,lit_systems}.{bib,json}` (`48` raw entries)
  - Cross-checked against `extract_evidence.py`, `raw_materials/{experimental_log.md,idea_dense.md,metrics.json}`, `outlines/outline_opus_a.json`, live campaign ledgers (`council_scores.tsv`, `council_tasks.json`, `paper_orchestra_tasks.json`, `COUNCIL.md`, `FIX.md`, `launch_council.py`), archived council reports (`reports/council-*.md`), and read-only git object histories across all six audited repositories.

> **Mandatory Hardware-Honesty Invariant:** **Zero physical robot hardware has been ordered, 3D-printed, machined, wired, or assembled yet** across any repository in the series (`tk1`, `hand1`, `glove1`, `dog1`, `robotics-builds`, and `site`). Every metric, crash reproduction, clearance check, FEA/stiffness bound, C++17 ASan/UBSan run, and MuJoCo/PyTorch rollout in Volume I derives strictly from pre-fabrication software, CAD, firmware-host, simulation, and documentation verification artifacts. All paths in this audit are strictly repo- or workspace-relative (zero local workstation path or username leaks).

---

## 1. Claim-by-Claim Grounding & Discrepancy Table

Every quantitative claim, commit hash, file/line citation, statistical test, and unit label in the three Neon dossiers was cross-verified directly against primary git objects, raw TSV/JSON ledgers, and individual council reports. Core arithmetic in `orthogonality_stats.md` (Tables 1A–5C) and `case_studies.md` (line numbers at `dc9dab3`, `a48b3d0`, `f5c417b`, `1b875b0`, `eaddb6e`, `3239eae`, `a008eb6`, `6a45460`, `3008cc4`, `569a0af`) is remarkably clean; however, **16 concrete discrepancies, statistical traps, data-hygiene hazards, and stale snapshot claims** require correction or qualification before drafting Papers 01–03.

| ID | Severity | Affected Dossier / Location | Current Claim / Phrasing | Primary-Source Ground Truth & Verified Correction | Target Paper(s) |
|---|---|---|---|---|---|
| **D-01** | **Critical (Compiler-Breaking BibTeX)** | `lit_multiagent.bib:51` & `lit_verification.bib:144` | Both files define `@article{xia2025agentless, ...}` (`48` raw entries claimed across 3 `.bib` files). | Loading all three `.bib` files together triggers a fatal BibTeX `Repeated entry---line 144 : @article{xia2025agentless` error. Furthermore, `lit_multiagent.bib:52` uses the arXiv title (`Agentless: Demystifying ...`) and omits DOI/article number, whereas `lit_verification.bib:146-155` uses the official FSE 2025 camera-ready metadata (`Demystifying {LLM}-Based Software Engineering Agents`, `Proc. ACM Softw. Eng.`, Vol. 2, No. FSE, Art. `FSE037`, DOI `10.1145/3715754`). **Fix:** Delete `xia2025agentless` from `lit_multiagent.bib` and retain the canonical FSE 2025 entry in `lit_verification.bib`. | P01, P02, P03 |
| **D-02** | **Major (Silent Duplicate Reference)** | `lit_multiagent.bib:106` & `lit_verification.bib:187` | Same NeurIPS 2024 paper (`arXiv:2404.13076`, Panickssery, Bowman & Feng) entered under **two distinct keys**: `panickssery2024selfrecognition` and `panickssery2024self`. | BibTeX will **not** warn on distinct keys; parallel section writers citing both keys will print the identical paper twice in the compiled References list. Together with `D-01`, the 48 raw BibTeX entries represent **46 unique papers** (`47` unique keys). **Fix:** Standardize on `panickssery2024self` (`lit_verification.bib:187-197`, which includes `volume = {37}` and `pages = {68772--68802}`) and alias/remove `panickssery2024selfrecognition`. | P01, P02 |
| **D-03** | **Major (Stale Preprint vs *Nature* 2026)** | `lit_systems.bib:120-126` & `lit_systems.json:446-475` | Cites `lu2024aiscientist` solely as `arXiv preprint arXiv:2408.06292` (2024) with 6 authors. | Superseded in archival print by **Chris Lu, Cong Lu, Robert Tjarko Lange, Yutaro Yamada, Shengran Hu, Jakob Foerster, David Ha, and Jeff Clune**, *"Towards end-to-end automation of AI research"*, ***Nature***, Vol. 651, Issue 8107, pp. 914–919 (March 2026), DOI `10.1038/s41586-026-10265-5`. **Fix:** Update to the *Nature* (2026) archival citation (noting `Originally circulated as "The AI Scientist", arXiv:2408.06292` in `note` if desired). | P03 |
| **D-04** | **Major (Statistical Overclaim / $\kappa_{\max}$ Paradox)** | `orthogonality_stats.md:23, 122-123, 142` | Claims cross-family binary Pass-10 agreement is *"worse than chance"* (`Cohen's \kappa = -0.0110` for both `Neon–Opus` and `Carbon–Opus`) and *"literally below chance"* (`pairwise Fleiss' \kappa = -0.0732` and `-0.0667`). | **Mathematical trap:** In `Blind 176`, Opus passed **only 1/176 rounds** (`0.57%`, `glove1/firmware-app` R15), while Neon passed `23/176` (`13.07%`) and Carbon `21/176` (`11.93%`). Under pure statistical independence, expected joint passes are $E[n_{11}] = 23/176 = \mathbf{0.1307}$ (`Neon–Opus`) and $21/176 = \mathbf{0.1193}$ (`Carbon–Opus`), so observing $n_{11} = 0$ has exact null probability $P(n_{11}=0 \mid H_0) = 153/176 = \mathbf{86.9\%}$ and $155/176 = \mathbf{88.1\%}$ (**Fisher's exact $p = 1.000$**!). Moreover, given fixed marginals, maximum attainable $\kappa_{\max}$ is only **$+0.0732$** (`Neon–Opus`) and **$+0.0809$** (`Carbon–Opus`) vs. **$+0.9481$** (`Neon–Carbon`), and $\kappa_{\min} = -0.0110$ (`-0.011010` vs `-0.010966`, which both round to `-0.0110`). Pairwise 2-rater Fleiss' $\kappa$ equals Scott's $\pi = -\bar{p}/(1-\bar{p})$ when $n_{11}=0$, penalizing *marginal rate mismatch* rather than conditional anti-agreement. **Fix:** Never call `-0.0110` or `-0.0732` "worse than chance." Attribute Pass-10 divergence to **marginal threshold divergence** (McNemar $p = 2.98 \times 10^{-6}$ and $1.10 \times 10^{-5}$), report $\kappa_{\max}$ alongside $\kappa$, and pair it with **binary Crit/Maj Cohen's $\kappa$** where marginals are non-degenerate (see Section 3.1). | P01 |
| **D-05** | **Major (Unit-Base Mixing: Decimal MB vs Binary MiB)** | `scaling_telemetry.md:32, 54, 91, 144-167` & `scaling_telemetry.json:337-439` | Lists `Total agy RSS (GB)` and `RSS / agy Agent (MB)` under identical column headers across the 5-point sweep (P1–P5) and post-sweep snapshots (S1–S2). | P2–P5 compute per-agent RSS using **decimal $10^3$** (`6.12 * 1000 / 48 = 127.50`, `8.74 * 1000 / 90 = 97.11`, `9.57 * 1000 / 130 = 73.62`, `5.67 * 1000 / 95 = 59.68`), whereas S1 and S2 use **binary $2^{10} = 1024$ (`GiB`/`MiB`)** (`1.747 GiB * 1024 / 21 = 85.2 MiB` vs decimal `83.3 MB`; `1.760 GiB * 1024 / 18 = 100.1 MiB` vs decimal `97.8 MB`), and P1 (`~2.10 GB / 18 = 116.7 MB` vs reported `115.0 MB`) uses rounded total `~2.10` (`18 * 115 MB = 2.07 GB`). **Fix:** Harmonize all host memory columns to explicit `GiB` and `MiB` (or `GB` and `MB` with a footnote specifying `ps` RSS KiB conversions) so `N_procs * per_agent` reconciles to `< 0.5%` in every row. | P01, P03 |
| **D-06** | **Major (Stale Working-Tree Claim on R32 Refactor)** | `case_studies.md:10, 59, 121-123` & `outline_opus_a.json:93, 185, 273` | States R32 refactor is *uncommitted on `dc9dab3`* with `app/main.py = 1,386 LOC`, `tests/test_audit_20261207_fw_app.py = 13,759 LOC`, and diffstat `157 insertions(+), 1304 deletions(-)`. | R32 is **now committed** on branch `audit20261207/hand1-firmware-app-r32` as SHA **`336cc74`** (`336cc7415d90bf4454b6909c5ca8171a7477fef7`, `2026-12-08 19:32:12 -0500`), **and** pruned obsolete heap-scanner unit tests in `test_audit_20261207_fw_app.py` down to **`13,153 LOC`** (`−633 net LOC` from `13,786`, not `13,759`), with exact diffstat **`2 files changed, 732 insertions(+), 2485 deletions(-)`** (`app/main.py` stays **`1,386 LOC`**, `_clear_session_sys_last` at `:355-395`, `pre_last` at `:1116`, plus a new `dict.items(exc_dict)` `str`-subclass key guard closing `OPUS-R31-4`). Note: R32 3-seat blind council (`council-r32-hand1-firmware-app-{neon,carbon,opus}.md`) is currently in-flight (`TBD`), so R32 is **committed (`fixer-closed`), pending council confirmation**. | P01, P02 |
| **D-07** | **Major (TSV Binary `NUL` Corruption & Lost Complete Triplet)** | `orthogonality_stats.md:11-14`, `extract_evidence.py:13-29`, `<scratch>/council_scores.tsv` | Reports `593` raw TSV lines, `3` malformed lines excluded, `7` incomplete rounds (including `tk1/power-bom-docs` R10 as 2-seat incomplete). | Direct byte-level inspection of `council_scores.tsv` uncovered two root causes: (1) **Two raw `NUL` bytes (`0x00`)** at byte offsets `118,012` (`L295`, `glove1/firmware-app` R17 Neon) and `118,746` (`L298`, `glove1/firmware-app` R17 Opus) caused by unescaped `\x00\n` protocol resync strings splitting `note` across `L295->L296` and `L298->L299` (which kept the numeric columns of `L295` and `L298` intact only because CPython 3.11+ `csv` allows `NUL`, whereas strict text tools/parsers reject the file as binary); and (2) **`L278` (`tk1/power-bom-docs` R10 Opus on `4a86aa6`) is NOT a missing review** — its completed `21,204`-byte blind report (`9/10 NEEDS_WORK`, `0C/0M/1m/0i`) exists on disk, and only failed parsing because an ISO timestamp + `"R10"` + `"opus"` column shift was prepended! Restoring `L278` converts `tk1/power-bom-docs` R10 into a complete 3-seat blind triplet (`9/8/9`), lifting locked `590 -> 591` reviews, `193 -> 194` triplets, and `176 -> 177` blind triplets (`6` true incomplete rounds). **Fix:** Either clean `L278` + strip the two `0x00\n` splits in `extract_evidence.py` before final lock, OR explicitly disclose in Data Hygiene that `tk1/power-bom-docs` R10 Opus was excluded strictly due to TSV schema shift rather than non-completion. | P01 |
| **D-08** | **Minor (Hardcoded `0` Base Test LOC & Unmeasured BLAS Claims)** | `extract_evidence.py:142-146, 299, 320` & `raw_materials/experimental_log.md:73, 76, 101` | `experimental_log.md` states `b6f982c` had `test_audit = 0 LOC` (`extract_evidence.py` `stderr=DEVNULL` / `metrics.json`) and claims *"host load averages spiked >100 and single suites suffered 3-5x wall-time inflation"* without BLAS pinning. | (1) Verified `git show b6f982c:tests/test_audit_20261207_fw_app.py | wc -l` = **`2,221 LOC`** (`case_studies.md:45` already fixed this, and re-running current `extract_evidence.py` will overwrite `metrics.json` cleanly, except line `299` of `extract_evidence.py` still hardcodes the literal string `"= 0 LOC."`!). (2) Recorded host snapshots (`scaling_telemetry.md`) peak at `15m load = 74.60` (Snapshot S2) and `p90` latency `+74.3%` (`1.33x` median, `1.54x` mean); `>100` load and `3-5x` suite inflation are unlogged anecdotal estimates and **must not** appear in any manuscript. | P01, P02, P03 |
| **D-09** | **Minor (Slice Count Mismatch Across Raw Docs)** | `raw_materials/idea_dense.md:7` & `scaling_telemetry.md:166` vs `orthogonality_stats.md:12` | `idea_dense.md:7` says `"11-slice campaign"`; `scaling_telemetry.md:166` says `"Core 11-slice convergence loop"`. | Exact slice count in `council_scores.tsv` and `council_tasks.json` is **`13` logged slice keys**: **`11`** original Phase-1/2 robot+web slices (`4` `tk1`, `2` `hand1`, `2` `glove1`, `2` `dog1`, `1` `site`), **`+1`** `robotics-builds/full` (joined blind council rotation at R3/R4 on `2026-12-08`), **`+1`** single-round A/B control key `tk1/power-bom-docs-blind` (`12` multi-round engineering slices + `1` A/B control = `13`). **Fix:** State `12 multi-round engineering slices (+ 1 single-round blind re-audit control key = 13 logged slice keys)` consistently across all 3 papers. | P01, P02, P03 |
| **D-10** | **Minor (Case Study 3 R14 Verdict Now Locked `9/9/9`)** | `case_studies.md:13, 256` & `outline_opus_a.json:31, 96` | Notes R14 `hand1/cad-guide` council reports were still in progress (`TBD`) and labels `-0.0294 mm` post-fix triangle containment as *"fixer-reported pending R14 council lock."* | All three blind R14 seats (`council-r14-hand1-cad-guide-{neon,carbon,opus}.md`) have **completed on `764b939` with unanimous `9 / 9 / 9` (`0` Critical, `0` Major across all 3 seats)**! All three seats independently ran exact/dense triangle-containment & FCL checks and **council-confirmed** `-0.029433 mm` worst signed distance across all `297,018` faces (`0` FCL false negatives over `2,000–4,773` poses). See Section 2.2 for exact R14 details. | P01 |
| **D-11** | **Minor (Case Study 6A Upstream Attribution Nuance)** | `raw_materials/experimental_log.md:96, 315` vs `case_studies.md:387` | `experimental_log.md` calls the SO-101 J1/J2 leader gearing bug *"a real-world upstream documentation error in LeRobot SO-101 (`so101.mdx`)"*. | `case_studies.md:387` correctly documents that **upstream `huggingface/lerobot` `docs/source/so101.mdx:35-44` was right** (`J1 = 1/191 C044`, `J2 = 1/345 C001`), whereas internal project notes had inverted them and `builds/so-101/` encoded that internal error across code, BOM, docs, and tests. Also note Part A (`a008eb6`) was a **pre-blind 2-seat review** (`Opus 5.5`, `Carbon 7.6` on a decimal scale), not a 3-seat blind council triplet. **Fix:** Frame CS6 Part A strictly as *external primary-source grounding catching shared internal specification error*, never as an upstream LeRobot erratum. | P01 |
| **D-12** | **Minor (R31 Opus Minor Count Mismatch Between Report & TSV)** | `case_studies.md:18, 38, 68` & `council_scores.tsv:L588` | TSV logs R31 Opus (`dc9dab3`) as `7/10` with `0C / 3M / 0m / 0i`, whereas `council-r31-hand1-firmware-app-opus.md` documents `3 Major` (`OPUS-R31-1..3`) + **`1 Minor` (`OPUS-R31-4`)**. | Verified in both artifacts (`case_studies.md:18` already footnotes this). Because `orthogonality_stats.md` computes Opus's total Minor count (`377` across 590; `347` across Blind 176) from `council_scores.tsv`, keep TSV-derived corpus aggregates unchanged for reproducibility and retain the footnote whenever tabulating R31's 9 individual findings (`5 Major + 4 Minor` in reports vs `5 Major + 3 Minor` in TSV). | P01, P02 |
| **D-13** | **Minor ("Super-Linear" Growth Wording in CS1)** | `case_studies.md:126` | Claims `app/main.py` complexity *"balloons super-linearly (`583 -> 2,506` LOC)"* across R25–R31. | Verified round-over-round `app/main.py` increments from R24 (`917`) through R31 (`2,506`) are **`+90, +226, +96, +91, +301, +311, +474` LOC** (`1,007 -> 1,233 -> 1,329 -> 1,420 -> 1,721 -> 2,032 -> 2,506`). R26->R28 decelerated (`+226 -> +96 -> +91`) before accelerating in R29–R31 (`+301 -> +311 -> +474`). Calling the full trajectory "super-linear" invites pedantic critique (`outline_opus_a.json:277`). **Fix:** Write *"monotonically compounding (+1,499 LOC across 7 rounds, 2.49x from R25's 1,007 LOC; accelerating to +301/+311/+474 LOC in R29–R31)"*. | P01, P02 |
| **D-14** | **Minor (Review-Level Independence Assumption in Blind vs Pre-Blind Tests)** | `orthogonality_stats.md:29, 284-288, 400-401` | Headline leads with review-level Fisher's exact $p = 2.03 \times 10^{-5}$ (`43/530` vs `17/60`) and matched $r \le 4$ Mann-Whitney $p = 2.13 \times 10^{-6}$ (`n = 68` vs `60`). | Three seats auditing the same `(slice, round)` commit share commit difficulty and are **clustered (`m = 3` per round)** (`intra-round correlation > 0`), so review-level Fisher/Mann-Whitney tests understate standard errors. Fortunately, `orthogonality_stats.md:289-291` **already** computed the valid round-level (`triplet`) tests (`Matched r <= 4`: $n = 24$ vs $17$ triplets, score MW **$p = 0.0012$**, any-10 Fisher **$p = 0.0083$**, defects MW **$p = 1.06 \times 10^{-4}$**). **Fix:** Lead with the **round-level (`triplet`) $p$-values** in main text and report review-level $p$-values only in appendix with an explicit within-round clustering caveat. | P01 |
| **D-15** | **Minor (Observational Causality & Ground-Truth Labels)** | `orthogonality_stats.md:175-198`, `scaling_telemetry.md:34, 257-268` | Uses `"False-Pass Rate"`, `"Real-Defect Recall"`, `"Anti-False-Pass Gatekeeper"`, and `"Empirical Proof"` for the 4-phase campaign latency comparison. | (1) Without an external human/formal oracle on all 590 commits, subset "recall" is **relative to the 3-seat council union** ($\gamma(\{N,C,O\}) \equiv 100\%$ by construction; `outline_opus_a.json:174-177`). (2) In `scaling_telemetry.md` Section 2.4, Phase 2 (`01:00–04:00 EST`, `26.66 min` median, `n=47`) vs Phase 4 (`11:00–18:42 EST`, `35.51 min` median, `n=131`) is a strong observational contrast, **but** slice composition shifted toward slower CAD/control rounds in the afternoon (`tk1/cad-spec`, `dog1/cad-docs`, `tk1/control-skills`, `glove1/cad-docs`). **Fix:** Use *"contested pass"* / *"coverage of council-flagged rounds"* (reserving *"confirmed defect"* for executable probe reproductions in CS1–CS6), and stratify Phase 2 vs Phase 4 latency **within slice class** (firmware vs CAD/control) or state slice-mix confounding explicitly. | P01, P03 |
| **D-16** | **Minor (`luo2026autellix` BibKey vs Published `Agentix` Title)** | `lit_systems.bib:75-82` | Uses citation key `luo2026autellix` while `title` is `{Agentix}: An Efficient Serving Engine for {LLM} Agents as General Programs` (NSDI 26). | Web verification confirms USENIX NSDI 2026 published the paper under the renamed title ***Agentix: An Efficient Serving Engine for LLM Agents as General Programs*** (initially circulated as *Autellix*, `arXiv:2502.13965`). The `.bib` metadata is 100% accurate! **Fix:** Ensure prose writers write *"Agentix (formerly Autellix) `\cite{luo2026autellix}`"* rather than inferring the system name *"Autellix"* from the BibTeX key alone. | P03 |

---

## 2. Fresh-Commit & Post-Snapshot Delta Sync

Neon's Wave-1 dossiers (`orthogonality_stats.md`, `case_studies.md`, `scaling_telemetry.md`) locked their extraction at **`2026-12-08 18:58:26 EST`** (`593` raw TSV data lines / `590` unique reviews / `193` complete triplets / `176` blind triplets; `625` council dispatches; `40` PaperOrchestra dispatches). Between **`18:58 EST` and `19:35 EST` on `2026-12-08`**, substantial new empirical convergence data landed across the live campaign.

> **Cross-Paper Synchronization Rule for Neon Writers:** Do **not** mix pre-snapshot corpus totals (`590` reviews / `193` triplets) with post-snapshot totals (`601+` reviews / `196+` triplets) inside the same statistical table. Either **(Option A — Recommended for Statistical Tables)** keep the `18:58 EST` corpus lock (`N = 590` reviews, `193` triplets, `176` blind triplets) for all omnibus statistical tables while citing the verified post-snapshot commits/verdicts below in a dedicated *"Post-Snapshot Convergence & Epilogue Verification"* subsection, **or (Option B)** re-run the statistics pipeline once all in-flight R22/R32 councils close and update every table atomically.

### 2.1 Post-Snapshot Ledger & Dispatch Deltas (`18:58 EST` $\to$ `19:35 EST`)
1. **`council_scores.tsv` (`593` $\to$ `604` raw data lines; `590` $\to$ `601` unique valid reviews; `0` duplicate keys):**
   - **11 new strictly blind seat reviews (`L595–L605`)** appended after `L594`:
     - **`glove1/firmware-app` R33 (`be72db4`):** **Complete 3-seat blind triplet = `10 / 10 / 8`**!
       - `Neon`: `10/10 PASS_10` (`0C / 0M / 0m / 0i`, `L595`)
       - `Carbon`: `10/10 PASS_10` (`0C / 0M / 0m / 0i`, `L598`)
       - `Opus`: **`8/10 NEEDS_WORK` (`0C / 1M / 1m / 2i`, `L604`)** — **11th consecutive time (`11/11 = 100%`)** in the strictly blind corpus that Opus acted as sole blocker when both Gemini seats voted `10/10`!
     - **`hand1/cad-guide` R14 (`764b939`):** **Complete 3-seat blind triplet on disk = `9 / 9 / 9`** (`0` Critical, `0` Major across all 3 seats; `Neon` `9/10` `0C/0M/3m/0i` [`L599`], `Opus` `9/10` `0C/0M/2m/0i` [`L602`], `Carbon` `9/10` `0C/0M/2m/0i` completed in `council-r14-hand1-cad-guide-carbon.md`, `18,472 B`).
     - **`tk1/cad-spec` R12 (`744e8cc0`):** **Complete 3-seat blind triplet on disk = `8 / 8 / 8`** (`Carbon` `8/10` `0C/1M/2m/0i` [`L596`], `Opus` `8/10` `0C/1M/2m/0i` [`L603`], `Neon` `8/10` completed in `council-r12-tk1-cad-spec-neon.md`, `21,792 B`).
     - **`robotics-builds/full` R12 (`177f532`):** `2/3` seats complete (`7 / 7 / ?`): `Neon` `7/10` (`0C/4M/4m/1i`, `L597`), `Carbon` `7/10` (`0C/3M/1m/0i`, `L600`), `Opus` in-flight.
     - **`dog1/cad-docs` R10 (`27fecef`):** `Carbon` `9/10` (`0C/0M/2m/0i`, `L601`); `Opus` `8/10` provisional (`25,119 B`); `Neon` awaiting Gate 6c (`12,836 B`).
     - **`dog1/firmware-pi-sim-app` R32 (`3b88c5e`):** `2/3` seats complete (`8 / ? / 9`): `Neon` `8/10` (`0C/2M/0m/0i`, `L605`), `Opus` `9/10` (`20,891 B` on disk), `Carbon` in-flight.
2. **`council_tasks.json` (`625` $\to$ `643+` dispatches):**
   - Dispatches moved from `625` (`609` unique, `16` retries, `31.10 h`) to **`643`+ dispatches** (`627` unique `(repo, slice, round, seat)` keys, still **`0` raw dispatch errors** and only the same **`16` retries = `2.49%`**), adding 3-seat blind councils for `glove1/firmware-app` R33 (`be72db4`), `robotics-builds/full` R12 (`177f532`), `dog1/firmware-pi-sim-app` R32 (`3b88c5e`), `tk1/power-bom-docs` R22 (`14990fa5`), and `hand1/firmware-app` R32 (`336cc74`).
3. **`paper_orchestra_tasks.json` (`40` $\to$ `48` pure-LLM Lane-B dispatches):**
   - Added Wave `po-wave1c-carbon-audit` (**`8` `gemini-4-carbon` backend forensic research & citation-audit agents**, launched at `19:28:32 EST`, `0` dispatch errors), bringing PaperOrchestra Lane-B orchestration to **`48` tasks** (`26` `gemini-4-neon`, `14` `claude-opus-5-5`, `8` `gemini-4-carbon`) — directly enriching **Paper 03**'s multi-family PaperOrchestra architecture!

### 2.2 Exact Fresh-Commit Forensics for Flagship Case Studies

1. **Case Study 1 & Paper 02 Update — `hand1/firmware-app` R32 Architectural Reset Committed (`336cc74`):**
   - **Exact Commit SHA:** `336cc7415d90bf4454b6909c5ca8171a7477fef7` (`app: replace sys.last_* heap scanner with O(1) identity-snapshot teardown`, `2026-12-08 19:32:12 -0500`, parent `dc9dab3`).
   - **Exact Diffstat (`dc9dab3..336cc74`):** `2 files changed, 732 insertions(+), 2485 deletions(-)` (**`−1,753` net LOC** across both files!):
     - `app/main.py`: **`2,506` $\to$ `1,386` LOC** (**`−1,120` net LOC**; `1,322` churn lines). Deletes the 1,288-line `ctypes`/C-ABI heap scanner, all 6 import-time struct-offset calibrations, and the process-global `_tkinter.create` monkeypatch; replaces them with `pre_last = {attr: getattr(sys, attr, _MISSING) for attr in _SYS_LAST_ATTRS}` (`app/main.py:1116`) and O(1) `_clear_session_sys_last(pre_last)` (`app/main.py:355-395`).
     - **New Guard Closing `OPUS-R31-4`:** `_record_detached_tb_note` now iterates `dict.items(exc_dict)` and guards `dict.__setitem__` when non-exact-`str` keys exist so hash-colliding `str` subclasses can never invoke user `__eq__`/`__hash__` hooks during `_clear_exc_frames`.
     - `tests/test_audit_20261207_fw_app.py`: **`13,786` $\to$ `13,153` LOC** (**`−633` net LOC**; `1,895` churn lines), replacing brittle private-scanner unit tests with behavioral E2E regression tests covering `zlib.decompressobj` `zdict`/`.copy()`, buffered `np.nditer`, `PyCapsule`, concurrent `EvilStr` structured `ndarray` mutation under `PYTHONMALLOC=debug`, pre-existing `sys.last_*` preservation across 5 live Tk/Tcl/caller scenarios, `K2` colliding `__notes__` keys, and unmodified `_tkinter.create`.
   - **Blind Council R32 Status:** Dispatched on `336cc74` (`council-r32-hand1-firmware-app-{neon,carbon,opus}.md` skeletons created, verdicts pending).

2. **Case Study 3 Update — `hand1/cad-guide` R14 Council-Confirmed (`764b939`, Unanimous `9 / 9 / 9`):**
   - **Exact SHAs:** Code fix `1b875b0` (`12 files, +465 / −252`) + guide rebuild `764b939` (`7,349,385 B` PDF, `73` pages, `194` SVGs).
   - **Council Confirmation of R13 Fixes:** All three blind seats scored **`9/10 NEEDS_WORK`** with **`0` Critical and `0` Major** findings, independently confirming:
     - Exact half-space polygon subtraction (`_exact_triangle_uncovered_max` at `tol=0.0`) proves **100% of vertices, edges, and triangle interiors across all `297,018` faces** of the 35 hand/finger/thumb STL instances lie strictly inside their outer polytope unions, with worst signed distance **`-0.029433 mm`** (matching the `+0.030 mm` slab pad within `0.6 µm` integer quantization) and **`0` FCL false negatives** across `4,773` (Opus), `3,619` (Carbon), and `2,000` (Neon) 18-DOF poses (`93.4%–95.8%` clear-pose acceptance) plus **`0` GJK vs HiGHS LP discrepancies** across `22,083` checks (Opus).
     - Remarkably, even at `9/9/9`, R14 continued to exhibit cross-family complementarity on Minor findings: **Opus** caught substring-matching false-positives in `pair_in_documented_zones` (`"palm"` matching `"palmar"`, `"ring"` matching `"wrist_ring"`, `cad/kinematics.py:445-465`, `OPUS-R14-1`) and an unpinned `0.347 mm` `wrist_ring` $\leftrightarrow$ `forearm_spine` throat gap (`OPUS-R14-2`); **Neon** caught blank `9x` quantity formatting on `"9, cut in half"` female-to-female jumpers (`tools/guide/book.py:1462`, `NEON-R14-2`); and **Carbon + Neon** converged on Step 64 omitting `"computer"` + `"driver"` when repeating the 10 meter checks (`tools/guide/book.py:1395`) and residual `10.80 mm^2 / 27.3 MPa` strings in `docs/decisions.md:79` (with Carbon additionally quantifying the `1.15 mm` Stage-0 upper-tolerance washer stack dropping J16 worst-rotation box clearance to `0.8119 mm >= 2.71x CLEARANCE`).

3. **Case Study 4 Update — `tk1/power-bom-docs` R22 Committed (`14990fa5`):**
   - **Exact Commit SHA:** `14990fa59d98bf824002a00e6d40039211186d16` (`2 files changed, 517 insertions(+), 66 deletions(-)` across `lowlevel/powerboard.py` and `tests/test_powerboard_clamp.py`).
   - **Exact New Guards:** (a) Replaces single-slot `Monitor._reads: dict[Param, _PendingRead]` with **per-parameter FIFO queues (`dict[Param, deque[_PendingRead]]`)** so `< 1.0 s` `baseline -> setup` handoffs always emit a fresh pre-write `READ_PARAM(0x8001)` without clobbering earlier `written=True` entries (`NEON-R21-1`); (b) deletes `self._expire_reads(self._now())` from `setup_pending()` so read-backs expire **only** inside `poll()` after draining the CAN bus (`OPUS-R21-1`); (c) distinguishes intermittent OOR CAN frames among valid frames from sustained byte-order `VOLTS_ORDER` refusals (`OPUS-R21-2`); and (d) kills surviving OOR mutants `M08`, `M22`, `M13` (`NEON-R21-2`). Blind Council R22 is currently running on `14990fa5`.

4. **Case Study 5 Update — `glove1/cad-docs` R12 Working-Tree Fix for `CARBON-R11-1`:**
   - Worktree `glove1-cad-docs-r12` (`13 files changed, +670 / −230` on `3239eae`) implements asymmetric outboard elbow steps (`INDEX_ELBOW_X_STEP = +3.0 mm`, `INDEX_LINK2_STEP_Z = 18.0 mm`, `RING_ELBOW_X_STEP = -4.5 mm`, `RING_LINK2_TIP_TILT_DEG = 8.0 deg` in `cad/parameters.py:189-192`) to resolve `CARBON-R11-1`'s `0.56 mm` / `0.65 mm` flexed-abduction pinch violations and `OPUS-R11-2`'s shared-X radial documentation.

5. **Case Study 6B & Paper 02 Update — `robotics-builds/full` R12 (`177f532`, `7 / 7 / ?`) Confirms Secondary Regex Patch Divergence:**
   - After commit `177f532` closed all R11 findings (`989` pytest tests), blind R12 `Neon` (`7/10`, `4 Major`) and `Carbon` (`7/10`, `3 Major`) immediately proved **new regressions introduced by R11's regex/normalization patches**:
     - `.lstrip(_lead_strip)` in `rocky_brain.py:930,987` stripped `.` and `-` *before* R11's new leading-dot normalizer (`:589`), turning `".75° left"` and `"look left — no, .75° right"` into **`75.0°` (`100x` error, slamming pan to its `±60°` stop)** (`NEON-R12-1`, `CARBON-R12-2`).
     - `_NON_OUTPUT_AMP_SUFFIX_RE` in `verify_servos.py:218-239` missed amp ranges (`5V (6A-8A peak)` -> `ok=True`, `NEON-R12-2`) and parenthesized connector ratings (`5V DC Power Supply, 5A (DC barrel jack)` -> `ok=True` while rejecting `5V @ 5A DC Barrel Jack`, `CARBON-R12-1`).
     - `Gait.__post_init__` in `hexapod_sim.py:931-961` validated `Fraction` coercions on float-constructed gaits *without storing them back on `self`*, flipping `default_hexapod(com_offset=(10,0))` ripple stability from `+79.54 mm PASS` to `-1.52 mm FAIL` / `-inf` (`NEON-R12-4`, `CARBON-R12-3`).
   - **High-Value Implication for Paper 02:** `robotics-builds/full` R9$\to$R12 (`verify_servos.py` + `rocky_brain.py`) provides a **second independent longitudinal divergence episode ($n = 2$)** alongside `hand1/firmware-app` R25–R31, generalizing the theorem from *undecidable C-extension heap reachability* to *ad-hoc regex patching over compositional natural-language specifications*!

6. **New Flagship Dual-Gemini Contested Pass — `glove1/firmware-app` R33 (`be72db4`, `10 / 10 / 8`):**
   - Both `Neon` (`10/10`) and `Carbon` (`10/10`) ran `arduino-cli` SAMD21 builds, `-O0..-Os` ASan/UBSan suites, `591–2,721` C++/Python differential fuzz replies, `9.33M` quantization checks, and `10–20` mutant kills — and even tested a single 30-step live `Bridge` session against compiled `hand1` C++ firmware — concluding `be72db4` was flawless.
   - Blind `Opus` (`8/10`, `OPUS-R33-2` Major) cross-read **the downstream repository's safety specification** (`hand1/docs/safety.md:40,44`: `hand1` has no joint encoders on limp hobby servos and jumps at full `458–1,285 deg/s` speed to the target pose on `E`) and simulated a **two-session** `Bridge` sequence (`Session 1` closes hand + `bridge.stop()` sends `X` without parking; `Session 2` starts with operator open at `K.HAND_HOME` inside the `15°` guard), proving all four fingers snap **`-70.01° to -80.05°` unslewed** (and pinky abduction jumps `19.94° > 15°` even on fresh boot due to the `20/15` gain), directly falsifying `glove1/docs/safety.md:71`'s claim (`"bounds finger snaps to <= 15 deg ... keep clear of hand1's thumb"`), which `tests/test_docs.py:371-381` had locked into CI!

---

## 3. Adversarial Counterexamples & Edge Cases Worth Highlighting (Reviewer-1 / Reviewer-2 Defense Playbook)

To make Volume I (Papers 01–03) genuinely unforgettable and preemptively immune to sharp ML-Systems (ICLR/NeurIPS/MLSys) and Software-Engineering (ICSE/FSE/OSDI) critiques, Neon writers should weave the following **six deep mathematical and engineering subtleties** directly into the manuscripts:

### 3.1 Resolving the Prevalence Paradox on Binary $\kappa$: Exact $\kappa_{\max}$ Normalization + Non-Degenerate C/M $\kappa$
- **Reviewer-2 Attack:** *"Your claim that cross-family Pass-10 Cohen's $\kappa = -0.011$ vs intra-family $+0.377$ proves cross-family orthogonality is an artifact of Cohen's $\kappa$ prevalence sensitivity (Byrt et al., 1993): Opus's marginal pass rate is $1/176 = 0.57\%$, so $\kappa$ is mathematically near zero regardless of correlation!"*
- **Exact Mathematical Rebuttal (Verified on `Blind 176`):**
  1. Acknowledge the marginal ceiling openly and report exact $[\kappa_{\min}, \kappa_{\max}]$ bounds:
     - `Neon–Carbon` (`2x2 = [[10, 13], [11, 142]]`, $E[n_{11}] = 2.74$): $\kappa = \mathbf{+0.3768}$, $\kappa_{\max} = \mathbf{+0.9481}$, normalized $\kappa/\kappa_{\max} = \mathbf{0.3974}$ (Fisher's exact $p = 3.1 \times 10^{-5}$ for positive intra-family clustering of contested passes!).
     - `Neon–Opus` (`[[0, 23], [1, 152]]`, $E[n_{11}] = 0.13$): $\kappa = -0.0110$, $\kappa_{\max} = +0.0732$.
     - `Carbon–Opus` (`[[0, 21], [1, 154]]`, $E[n_{11}] = 0.12$): $\kappa = -0.0110$, $\kappa_{\max} = +0.0809$.
  2. Then pivot immediately to **Binary Critical/Major (`C/M`) Flag Agreement** (`Blind 176`), where base rates are well-balanced (`Neon` $52.3\%$, `Carbon` $67.0\%$, `Opus` $32.4\%$) and $\kappa_{\max}$ is high (`0.381–0.700`):
     - `Neon–Carbon` (`[[77, 15], [41, 43]]`, $E[n_{11}] = 61.68$): $\kappa = \mathbf{+0.3536}$ ($\kappa_{\max} = 0.6999$, $\kappa/\kappa_{\max} = 0.5052$).
     - `Neon–Opus` (`[[45, 47], [12, 72]]`, $E[n_{11}] = 29.80$): $\kappa = \mathbf{+0.3401}$ ($\kappa_{\max} = 0.6085$, $\kappa/\kappa_{\max} = 0.5589$).
     - **`Carbon–Opus` (`[[44, 74], [13, 45]]`, $E[n_{11}] = 38.22$): $\kappa = \mathbf{+0.1174}$ ($\kappa_{\max} = 0.3811$, $\kappa/\kappa_{\max} = \mathbf{0.3079}$)** — even after normalizing by $\kappa_{\max}$, Carbon and Opus exhibit weak C/M overlap (`30.8%` of attainable agreement), explaining why `{Carbon, Opus}` covers `131/139` (`94.2%`) C/M rounds while achieving `0/176` (`0.0%`) contested passes!

### 3.2 The "Beneficial Surviving Mutant" (`M14` in `tk1/power-bom-docs` R21): Breaking the Competent-Programmer Monotonicity Assumption
- Classical mutation testing (`jia2011mutation`; `petrovic2022practical`) assumes the **Program-Under-Test is nominal** and syntactic mutants represent injected faults: a surviving mutant indicates a weak test, never a *superior* program.
- In Case Study 4 (`OPUS-R21-1` at `eaddb6e`), Opus applied statement-deletion mutation `M14_setup_pending_no_expire` (`lowlevel/powerboard.py:1725`: `self._expire_reads(self._now()) -> pass`). Not only did `M14` survive all 19 `Monitor` test suites (`183 s`, while `20/21` sibling mutants died), **the mutant was strictly safer than `HEAD`**: deleting premature expiry prevented `SafeRobot.board_block()` RPCs during a `>= 1.0 s` control-loop stall from downgrading an already-queued `60.0 V / 80 A` factory-brownout reply into advisory `readback_lost`! And in R22 (`14990fa5`), the production fix was *literally* to enact mutant `M14`!
- **Paper 01 / 02 Insight:** When an LLM fixer adds defensive-looking state cleanup (`_expire_reads` inside a query method `setup_pending()`), mutation testing *paired with adversarial semantic trace synthesis* acts as a **program simplification & bug-localization operator**, identifying harmful lines that tests fail to forbid.

### 3.3 Why Two Independent Divergence Traps Occurred (`n = 2`): Undecidable Reachability vs. Non-Regular Natural-Language Grammars
- Paper 02 becomes vastly stronger analytically if it formalizes **when** iterative LLM test-and-patch loops diverge instead of converging:
  - **Trap Instance 1 (`hand1/firmware-app` R25–R31, `app/main.py` `1,007` $\to$ `2,506` LOC):** Attempted to decide **negative object reachability** ($\neg \text{Reachable}(r_{\text{last}}, \text{Tkapp})$) from pure Python across opaque C extensions lacking `Py_TPFLAGS_HAVE_GC` / complete `tp_traverse` (`zlib.Decompress->zdict`, buffered `np.nditer`, `PyCapsule`). Because C extensions hide `PyObject*` slots at private ABI offsets without GC reflection, any finite type-allowlist is incomplete (`false negative` $\implies$ worker-thread `Tcl_AsyncDelete` `SIGTRAP`), any raw `ctypes` struct peek without holding the object across `Py_INCREF` opens a TOCTOU UAF window (`exit 138/139`), and any conservative refcount heuristic triggers false positives on GC-untracked tuples (`NEON-R31-2`). Replacing negative reachability with **session pointer-identity invariance** (`cur is pre_last[attr]`) makes the contract $O(1)$ and total.
  - **Trap Instance 2 (`robotics-builds/full` R9–R12, `verify_servos.py` & `rocky_brain.py`):** Attempted to enforce electrical safety (`>= 5 A` continuous 5 V rail, `!= 20 V` USB-PD) and voice-command intent using **stacked regular-expression strip/rescue passes** over unconstrained natural-language strings. Because modifier scope in product titles (`"5V 2A DC Jack (6A OCP)"` vs `"5V @ 5A DC Barrel Jack"`) and self-correcting speech (`"look left — no, .75° right"`) is context-sensitive/hierarchical rather than regular, every regex patch creates dual false-accept/false-reject flanks in the next blind round (`R10: 8/7/6` $\to$ `R11: 7/8/7` $\to$ `R12: 7/7/?`), whereas structured schema fields (`continuous_amps: float` in `bom_schema.py`) or single-pass lexer/tokenizers converge immediately.

### 3.4 Confounding & Identifiability Boundaries (Preempting Reviewer Critiques)
1. **Family vs. Reasoning-Effort Confounding (`outline_opus_a.json:244`):** Each council seat pairs a model with its deployment reasoning setting (`gemini-4-neon: xhigh`, `gemini-4-carbon: high`, `claude-opus-5-5: max`), and the panel has a `2 : 1` family ratio (`2` Gemini 4 models vs `1` Anthropic Claude model). State explicitly that observational seat comparisons measure **deployed seat configurations** `(model, effort)` rather than isolated pretraining lineage alone — while noting that *within* Gemini 4 (`Neon xhigh` vs `Carbon high`), Pass-10 rates are indistinguishable (`13.1%` vs `11.9%`, McNemar $p = 0.84$) whereas Carbon catches significantly more C/M rounds (`84.9%` vs `66.2%`, McNemar $p = 6.9 \times 10^{-4}$), proving that even intra-family variants specialize sharply!
2. **Fixer-Model Asymmetric Self-Preference Check:** In the core loop, fixers were predominantly `Gemini 4 Neon` (`antigravity_purdue/gemini-4-neon`). Under Panickssery et al. (`panickssery2024self`), **author–reviewer family overlap** explains *part* of why both Gemini seats awarded `10/10` (`11.9%–13.1%`) ~20× more often than cross-family `Claude Opus 5.5` (`0.57%`) on Neon-authored commits (`AGENTS.md:54`: *"Reviews come from a different model family than the author"*). Highlighting this mechanism strengthens Paper 01's core architectural rule: **never gate an autonomous fixer solely with same-family reviewers, even under strict prompt blindness**!
3. **Why Verification Proxies Fail Across Continuous Manifolds (CS3 + CS5 Unification):** Case Study 3 (`hand1` STL vertex containment failing on 524 slab-straddling triangles because a *union* of convex polytopes is non-convex) and Case Study 5 (`glove1` `(1+1)-ES` trapped on the `mcp >= 70°` zero-abduction constraint boundary while `0.56 mm` pinch violations exist at `mcp = 43–50°`) are dual instances of the same geometric theorem: **discretized boundary checks cannot certify non-convex feasible sets**. Replacing discrete sampling with exact half-space polygon subtraction (`CS3` R14) or multi-basin constraint-regime seeding (`CS5` R12) closes the oracle gap.

---

## 4. BibTeX / Citation-F1 Cross-Check (`48` Entries + `8` Web-Verified Canonical Additions)

### 4.1 Audit of Existing `48` Entries Across `lit_multiagent.bib` (18), `lit_verification.bib` (16), and `lit_systems.bib` (14)

- **Key Parity Between `.bib` and `.json` Companions:**
  - `lit_multiagent.bib` $\leftrightarrow$ `lit_multiagent.json`: **18 / 18 exact key match** (`100%`).
  - `lit_verification.bib` $\leftrightarrow$ `lit_verification.json`: **16 / 16 exact key match** (`100%`).
  - `lit_systems.bib` $\leftrightarrow$ `lit_systems.json`: **14 / 14 exact key match** (`100%`).
- **Cross-File Deduplication Required Before Merging (`48` raw $\to$ `46` unique papers):**
  1. **Exact duplicate key (`FATAL` BibTeX error):** `xia2025agentless` in `lit_multiagent.bib:51` and `lit_verification.bib:144` $\implies$ **keep `lit_verification.bib:144` only** (has official FSE 2025 title, `volume = {2}`, `number = {FSE}`, `articleno = {FSE037}`, `doi = {10.1145/3715754}`).
  2. **Split-key duplicate paper (`SILENT` double-listing hazard):** `panickssery2024selfrecognition` (`lit_multiagent.bib:106`) and `panickssery2024self` (`lit_verification.bib:187`) $\implies$ **keep `panickssery2024self` only** (has NeurIPS 2024 `volume = {37}`, `pages = {68772--68802}`).
- **Venue / Year / Metadata Updates & Minor Hygiene Fixes Verified via Web Search:**
  1. **`lu2024aiscientist` (`lit_systems.bib:120`):** Update from 2024 arXiv preprint to ***Nature* Vol. 651, Issue 8107, pp. 914–919 (March 2026), DOI `10.1038/s41586-026-10265-5`**, title *"Towards end-to-end automation of AI research"*, adding co-authors `Yamada, Yutaro` and `Hu, Shengran` (see ready-to-paste replacement below).
  2. **`luo2026autellix` (`lit_systems.bib:75`):** Verified accurate for **USENIX NSDI 2026** (*Agentix: An Efficient Serving Engine for LLM Agents as General Programs*, formerly *Autellix*, `arXiv:2502.13965`). Keep metadata; optionally rename key to `luo2026agentix` (or keep `luo2026autellix` and enforce `"Agentix"` in prose).
  3. **`roca2026oversubscription` (`lit_systems.bib:101`), `song2026paperorchestra` (`lit_systems.bib:112`), `mei2025aios` (`lit_systems.bib:7`), `wang2025moa` (`lit_multiagent.bib:156`), `schmidgall2025agentlab` (`lit_systems.bib:128`), `verga2024poll` (`lit_multiagent.bib:116`):** All **6 verified 100% real and accurate** via web search (`PPoPP '26` Best Paper Nominee DOI `10.1145/3774934.3786451`; `arXiv:2604.05018`; `COLM 2025` OpenReview `xYwQxrVzbL`; `ICLR 2025` Spotlight; `Findings of EMNLP 2025` pp. `5977--6043`; `arXiv:2404.18796` preprint).
  4. **Minor `.bib` field polish:**
     - `lit_systems.bib:21` (`wu2024autogen`): `@inproceedings` for `COLM 2024` carries `doi = {10.48550/arXiv.2308.08155}` (the arXiv preprint DOI rather than a proceedings DOI); move `eprint = {2308.08155}, archivePrefix = {arXiv}` to match `lit_multiagent.bib` house style and drop the arXiv DOI on `@inproceedings`.
     - `lit_multiagent.bib` uses lowercase `archiveprefix` whereas `lit_verification.bib` uses camelCase `archivePrefix` (BibTeX is case-insensitive on field names, but unify to `archivePrefix` for clean `.bib` linting).
     - **Anonymization check (`outline_opus_a.json:59-61`):** All three `.bib` files have **zero** forbidden strings (`0` hits), whereas the `.json` prose summaries (`lit_systems.json:31,293` etc.) mention internal repo names (`tk1`, `hand1`) — writers must never copy raw `.json` `relevance_to_paper1` strings verbatim into anonymized submission builds without applying the `Humanoid`/`Hand` slice aliases.

### 4.2 Eight Missing Canonical Citations Volume I MUST Include (100% Verified via `search_web`)

1. **`avizienis1985nversion` & `knight1986experimental` (Paper 01 — N-Version Fault Tolerance & Correlated Failures):** Foundational software-engineering precursors to multi-model verification; Knight & Leveson (1986) proved empirically that independent versions still suffer statistically significant coincident failures, framing why intra-family `Neon+Carbon` share `10` contested passes (`\kappa = +0.377`) while cross-family diversity reduces (though cannot eliminate under shared spec error, CS6A) correlated misses.
2. **`jimenez2024swebench` (Papers 01 & 02 — Repository-Level Coding Benchmark):** Currently `SWE-agent` and `Agentless` are cited without citing `SWE-bench` itself!
3. **`smit2024mad` (Paper 01 — Critique of Multi-Agent Debate vs Independent Ensembling):** ICML 2024 study showing interactive multi-agent debate (`du2024debate`; `liang2024mad`) incurs high token/latency overhead and hyperparameter fragility without reliably beating independent sampling — directly motivating Paper 01's **isolated single-round blind council** over conversational referee debate!
4. **`byrt1993bias` (Paper 01 — Bias, Prevalence, and Cohen's $\kappa$):** Essential methodological citation justifying $\kappa_{\max}$ reporting and explaining why Opus's $1/176$ pass prevalence forces Pass-10 $\kappa \approx 0$ despite $86.4\%–87.5\%$ raw agreement.
5. **`shinn2023reflexion` & `chen2024selfdebug` (Paper 02 — Execution-Grounded Iterative Code Repair):** Essential baselines for Paper 02 (`p02-patch-divergence-trap`): both show 1–3 rounds of unit-test/execution feedback boost single-function coding (`HumanEval`/`MBPP`/`TransCoder`), setting up Paper 02's longitudinal finding that **31 rounds of execution-grounded repair on an unprovable invariant diverges into 1,288 LOC of memory-unsound scaffolding**.
6. **`little1961proof` (Paper 03 — Little's Law $L = \lambda W$):** Directly invoked by name in `scaling_telemetry.md` Sections 1.2 & 1.4 (`L* = (RPM_cap / 60) * W_turn`), yet absent from `lit_systems.bib`!

```bibtex
% --- Updated Nature (2026) replacement for lu2024aiscientist in lit_systems.bib ---
@article{lu2026aiscientist,
  author  = {Lu, Chris and Lu, Cong and Lange, Robert Tjarko and Yamada, Yutaro and Hu, Shengran and Foerster, Jakob and Ha, David and Clune, Jeff},
  title   = {Towards end-to-end automation of {AI} research},
  journal = {Nature},
  year    = {2026},
  volume  = {651},
  number  = {8107},
  pages   = {914--919},
  doi     = {10.1038/s41586-026-10265-5},
  note    = {Originally circulated as {The AI Scientist}, arXiv:2408.06292 (2024)}
}

% --- 8 Verified Canonical Additions for Volume I (Papers 01-03) ---
@article{avizienis1985nversion,
  author  = {Avizienis, Algirdas},
  title   = {The {N}-Version Approach to Fault-Tolerant Software},
  journal = {IEEE Transactions on Software Engineering},
  year    = {1985},
  volume  = {SE-11},
  number  = {12},
  pages   = {1491--1501},
  doi     = {10.1109/TSE.1985.231893}
}

@article{knight1986experimental,
  author  = {Knight, John C. and Leveson, Nancy G.},
  title   = {An Experimental Evaluation of the Assumption of Independence in Multi-Version Programming},
  journal = {IEEE Transactions on Software Engineering},
  year    = {1986},
  volume  = {SE-12},
  number  = {1},
  pages   = {96--109},
  doi     = {10.1109/TSE.1986.6312924}
}

@inproceedings{jimenez2024swebench,
  author        = {Jimenez, Carlos E. and Yang, John and Wettig, Alexander and Yao, Shunyu and Pei, Kexin and Press, Ofir and Narasimhan, Karthik},
  title         = {{SWE}-bench: Can Language Models Resolve Real-World {GitHub} Issues?},
  booktitle     = {Twelfth International Conference on Learning Representations (ICLR)},
  year          = {2024},
  eprint        = {2310.06770},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2310.06770}
}

@inproceedings{smit2024mad,
  author        = {Smit, Andries Petrus and Grinsztajn, Nathan and Duckworth, Paul and Barrett, Thomas D. and Pretorius, Arnu},
  title         = {Should we be going {MAD}? A Look at Multi-Agent Debate Strategies for {LLMs}},
  booktitle     = {Proceedings of the 41st International Conference on Machine Learning (ICML)},
  year          = {2024},
  eprint        = {2311.17371},
  archivePrefix = {arXiv}
}

@article{byrt1993bias,
  author  = {Byrt, Ted and Bishop, Janet and Carlin, John B.},
  title   = {Bias, prevalence and kappa},
  journal = {Journal of Clinical Epidemiology},
  year    = {1993},
  volume  = {46},
  number  = {5},
  pages   = {423--429},
  doi     = {10.1016/0895-4356(93)90018-V}
}

@inproceedings{shinn2023reflexion,
  author        = {Shinn, Noah and Cassano, Federico and Berman, Edward and Gopinath, Ashwin and Narasimhan, Karthik and Yao, Shunyu},
  title         = {Reflexion: Language Agents with Verbal Reinforcement Learning},
  booktitle     = {Advances in Neural Information Processing Systems (NeurIPS)},
  year          = {2023},
  volume        = {36},
  eprint        = {2303.11366},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2303.11366}
}

@inproceedings{chen2024selfdebug,
  author        = {Chen, Xinyun and Lin, Maxwell and Sch{\"a}rli, Nathanael and Zhou, Denny},
  title         = {Teaching Large Language Models to Self-Debug},
  booktitle     = {Twelfth International Conference on Learning Representations (ICLR)},
  year          = {2024},
  eprint        = {2304.05128},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2304.05128}
}

@article{little1961proof,
  author  = {Little, John D. C.},
  title   = {A Proof for the Queuing Formula: {$L = \lambda W$}},
  journal = {Operations Research},
  year    = {1961},
  volume  = {9},
  number  = {3},
  pages   = {383--387},
  doi     = {10.1287/opre.9.3.383}
}
```

---

## 5. Hardware-Honesty & Strict `xfail` Surgical Audit

All three existing dossiers properly include top-level Hardware Honesty notices confirming that **zero physical robot parts have been ordered, 3D-printed, machined, wired, or assembled**. To ensure surgical precision whenever Papers 01–03 cite gate pass counts or owner-decision `xfail` markers, every `pytest.mark.xfail(strict=True)` across all six repositories was audited directly from HEAD git trees:

### 5.1 Complete Cross-Repository Strict `xfail` Inventory

| Repository | Strict `xfail` Decorators (Expanded Pytest Items) | Exact Repo-Relative Locations & Physical / Owner-Decision Boundaries | Why Slice Gate Counts Differ Perfectly |
|---|---:|---|---|
| **`tk1`** (`Humanoid`) | **`4`–`5` decorators (`5`–`6` items)** | 1. `tests/test_actuator_interfaces.py:110` (**`2` items**: `RS02` `6.0 vs 7 mm` and `RS06` `4.7 vs 6 mm` vendor STEP vs drawing thread-depth discrepancy `TKM-1`; gated on depth-gauge check `C3` when physical actuators arrive before cutting `A01/A02/L06/X10`).<br>2. `tests/test_neon_2026_12_hardware_cad.py:197` (**`1` item**, `D8`): `L08/L09` eight `M3` countersinks break out of plate ends by `0.275 mm` (`L08/L09` order held).<br>3. `tests/test_neon_2026_12_hardware_cad.py:223` (**`1` item**, `D7`): `P04` nine battery strap slots sit under `45–48 mm` packs.<br>4. `tests/test_neon_2026_12_hardware_power.py:71` (**`1` item**, `C5`): `0997005.WXN` MINI fuse `1 kA` interrupt rating vs `1.1–1.9 kA` prospective pack short-circuit current.<br>*(Note: `tests/test_arm_poses.py:68` `@pytest.mark.slow` single-leg + `0.5 kg` hip-roll `13.28 vs 13.0 N*m` xfail was resolved and removed on `tk1/cad-spec` by R12 `744e8cc0`, while still present on unmerged `tk1/power-bom-docs` `14990fa5`.)* | `tk1/power-bom-docs` R21 runs the power/CAD-doc subset $\implies$ **`3` strict xfails** (`D8`, `D7`, `C5`). `tk1/cad-spec` R12 runs all 44 CAD/fastener/power suites $\implies$ **`5` strict xfails** (`RS02`, `RS06`, `D8`, `D7`, `C5`). `tk1/sim-kinebench-ios` R20 runs pure software/RL/iOS suites $\implies$ **`0` xfails** (`1–2` vision-extra skips). |
| **`glove1`** (`Glove`) | **`8` decorators (`10` items)** | 1. `tests/test_cad.py:409` (**`1` item**, `M23`): cover post `M3` heat-set insert wall `< 2 * MIN_WALL`.<br>2. `tests/test_cad.py:416` (**`1` item**, `C24`): `2.5 mm` `link2` axial `M2` stud tap leaves `0.4 mm` wall per side.<br>3. `tests/test_clash.py:337` (**`2` items** across `scene in {M, L}`, `M23`): RealSense `D405` assumed mid-height mount hangs `8.5 mm` into index/middle pushrods.<br>4. `tests/test_clash.py:348` (**`1` item**, `M23`): Vive Tracker bounding box overhangs camera tab (`10–14 mm`, gated on physical Step 7.5 fit check).<br>5. `tests/test_audit_20261207_cad.py:891` (**`1` item**, `GLOVE1-CAD-1`): carriage `2.5 x 3.5 mm` neck reaches `188–479 MPa` von Mises at worn stall cap.<br>6. `tests/test_audit_20261207_cad.py:937` (**`2` items** across `{M, L}`, `GLOVE1-CAD-4`): rack `X` spacing puts `Ø7 mm` ball links at `7.000 mm` (`0.00 mm` curl clearance).<br>7. `tests/test_audit_20261207_cad.py:1073` (**`1` item**, `GLOVE1-CAD-5`): `11/13` `XL330` pockets lack rear cable-exit reliefs (gated on Step 0 connector check).<br>8. `tests/test_audit_20261207_cad.py:1097` (**`1` item**, `GLOVE1-CAD-10`): `standin_hand_M` flat dorsal thumb puts `thumb_yaw` at `+36.1°` vs `+17°` firmware limit. | `glove1/cad-docs` R11 runs all 5 CAD/clash/BOM/docs suites $\implies$ **`249 passed, 10 strict xfailed`** (`1+1+2+1+1+2+1+1 = 10` exact!). `glove1/firmware-app` R33 runs the 5 firmware/app/mapping/docs suites $\implies$ **`216 passed, 0 xfailed`**. |
| **`dog1`** (`Quadruped`) | **`12` decorators (`14` items)** | Base suites (`6` decorators = **`8` items**): `tests/test_bom.py:22, 59` (`2` items: `OVER_BUDGET` `$2,200` cap, `D34/D46`); `tests/test_cad.py:57` (`1` item: `D53` `174 mm > 150 mm` unfused positive battery lead); `tests/test_cad.py:194` (`1` item: `D55/D59` `0.195 mm` rope-to-drum inner-rim crossing); `tests/test_rope_travel.py:26` (`3` items across `JOINTS`: `D47` `6.5 mm` small-drum core lacks travel wraps); `tests/test_firmware.py:1335` (`:1429` on R32, `1` item: `M24` trot stride atop full `±30 mm` diagonal balance shift exceeds leg IK, safely held by firmware pose guard).<br>Audit CAD suite (`tests/test_audit_20261207_cad.py:714, 1148, 1172, 1188, 1616, 1650`, **`6` items** on `dog1/cad-docs`): `693` housing motor/drum assembly deadlock (`D36/D47`); `6801` bearing `C0` landing load (`D54/D59`); coupled elastic hip-block FEA `0.858 mm > 0.800 mm` capstan gap (`D59`); unkeyed `4.5 mm` `M4` hip-to-core slip (`D59`); cantilevered small-drum `685ZZ/695ZZ` front bearing overload (`D36/D59`); `M3` sleeve set-screw DE-Goodman fatigue `SF = 1.173` (`D36/D59`). | Every unapproved structural redesign or budget trade-off in `dog1` was converted into a machine-checked `strict=True` `xfail` (`FIX.md:4`), so if a future commit alters the geometry, `pytest` forces explicit re-verification rather than silently passing. |
| **`hand1`** (`Hand`) | **`0` (`0` items)** | `512/512` CAD/guide tests and `321/321` firmware/app tests pass with **`0` `xfail`s**. Physical unknowns (clone MG90S/MG996R spline & case tolerances, `82 N` / `27.4 N` 60 s jewellery crimp slip & PETG creep pull tests, `21 mm` PTFE bend test, junction-board option) are explicitly gated in Stage 0 (`docs/assembly.md` §11, build guide `p72–p73`) and `COUNCIL.md:34`. | Unbuilt physical measurements cannot be tested in host `pytest` without physical parts, so they are documented as mandatory Stage 0 bench gates rather than failing software assertions. |
| **`robotics-builds`** (`Builds`) | **`0` (`0` items)** | `989/989` tests across 6 community platforms (`so-101`, `xlerobot`, `amazinghand`, `hexapods`, `rocky-desk`, `stringman`) pass with **`0` `xfail`s**. `README.md` and `ROADMAP.md` state explicitly that all 6 builds (`106` BOM rows, `$2,313.30` consolidated) are pre-purchase planning/verification stacks with zero physical parts ordered or assembled. | Pure planning, BOM-guardrail, kinematics, and C++17 host-sanitizer verification monorepo. |
| **`site`** (`Web`) | **`0` (`0` items)** | Web portal (`site/site-full`, R4 `65bfe3f`) passes HTML5, CSP, Playwright layout, accessibility, and hardware-honesty copy checks with **`0` `xfail`s**, explicitly labeling all four robot platforms as pre-fabrication designs. | Pure web/documentation artifact; parked at R3/R4 pending final cross-repo export lock. |

### 5.2 Mandatory Pre-Submission Checklist for Neon Manuscript Writers (Papers 01–03)
1. **State the pre-fabrication boundary in four places** (Abstract, Experimental Setup, Threats to Validity / Limitations, and Ethics / Reproducibility Statement): no physical robot has been ordered, printed, wired, or assembled; all safety, clearance, thermal, power-board, and crash results are **software, CAD, simulation, or stress-harness verifications of pre-fabrication designs**.
2. **Never write `"production crash"` or `"hardware failure prevented"`:** Use *"reproduced under a stress harness"* (`OPUS-R31-2`), *"violated the `2.0 mm` CAD pinch-clearance specification on `Scene.admissible(q)` poses"* (`CARBON-R11-1`), and *"skipped pre-write `READ_PARAM(0x8001)` in the CAN power-board state-machine simulator"* (`NEON-R21-1`).
3. **Explain `strict=True` `xfail` semantics accurately:** In `pytest`, `@pytest.mark.xfail(strict=True)` **fails the build (`XPASS`) if the underlying assertion begins passing unexpectedly**, ensuring locked owner hardware/budget trade-offs (`tk1`: `5` CAD-gate items; `glove1`: `10` CAD-gate items; `dog1`: `14` total items) remain visible, machine-audited engineering holds rather than suppressed warnings.
4. **Deduplicate `.bib` before running `tectonic`:** Drop duplicate `xia2025agentless` from `lit_multiagent.bib`, unify `panickssery2024selfrecognition` $\to$ `panickssery2024self`, upgrade `lu2024aiscientist` $\to$ `lu2026aiscientist` (*Nature* 2026), and add the 8 web-verified canonical citations in Section 4.2.
