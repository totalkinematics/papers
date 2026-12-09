# Canonical Master Bibliography Audit & Citekey Mapping (`master_references.bib`)

- **Canonical Bibliography:** `_design_system/master_references.bib`
- **Automated Validator:** `_design_system/validate_bib.py`
- **Scope:** Unified, 100%-deduplicated, Carbon-verified master bibliography for all **16 papers (Volumes I–IV)** of the *Total Kinematics Technical Series*.
- **Hardware-Honesty Invariant:** Zero physical robot hardware has been ordered, 3D-printed, machined, wired, flashed, or assembled across `tk1`, `hand1`, `glove1`, `dog1`, `robotics-builds`, and `totalkinematics.tech`. Every series monograph and cited artifact boundary reflects pre-fabrication CAD, analytical/FEM mechanics, exact collision hulls, sanitizer/replay harnesses, MuJoCo simulation, BOM linting, and static web verification.

---

## 1. Corpus Accounting & Reconciliation Summary

| Input Tier | Source Files Audited | Raw `@bib` Entries | Exact Key Duplicates Removed | Semantic Split-Key Duplicates Collapsed | Net Unique Canonical Entries Contributed |
|---|---|---:|---:|---:|---:|
| **Tier 1: Existing Series `.bib` Pools** | 8 `.bib` files (`_design_system/lit_deep_subsystems.bib`, `paper1-blind-council-scaling/literature/lit_{multiagent,systems,verification}.bib`, `paper2-total-kinematics/literature/lit_{openrobots,simverify}.bib`, `paper3-robotics-builds/literature/lit_{cps,printable}.bib`) | `138` | `-12` (`10` keys × 2–3 copies -> `126` unique keys) | `-7` (`panickssery2024self*`, `vdi*`, `gilbert*`, `sutherland*`, `christoph*`, `ma2017*`, `grimminger*`) | **`119`** |
| **Tier 2: 13 Completed Carbon Forensic Audits** | `vol1/p01/evidence/carbon_vol1_audit.md` + `vol2/p05..p08/evidence/carbon_audit.md` + `vol3/p09..p14/evidence/carbon_audit.md` + `vol4/p15..p16/evidence/carbon_audit.md` | `106` | `-13` (`8` intra-Carbon pairs + `5` exact/aliased overlaps with Tier 1) | `-3` (`lu2026aiscientist`, `rudin2022walk`, `vanek1996algebraic` merged into Tier 1 canonical keys) | **`90`** |
| **Tier 3: Web-Verified Foundational, Standards & Outline Citations** | Prompt-mandated & Carbon-prose/outline canonical additions (`cohen1960kappa`, `shapley1953value`, `iso2768_1_1989`, `iec60947_2_2024`, `ul1077_2015`, `welford1962note`, `goldberg1991floating`, `higham2002accuracy`, `lynch2017modernrobotics`, `koopman2010better`, `pirrone2025duck`, `storn1997differential`, `huangfu2018highs`, plus 17 statistical/ML-oversight/geometry/SE anchors from series outlines) | `30` | `0` | `0` | **`30`** |
| **Tier 4: Total Kinematics Series Self-Citations** | `tk2026p01` .. `tk2026p16` (`Volumes I–IV, Papers 01–16`) | `16` | `0` | `0` | **`16`** |
| **TOTAL (`master_references.bib`)** | **21 primary inputs + web-verified canonical standards/foundations + 16 series monographs** | **`290`** | **`-25`** | **`-10`** | **`255`** |

**Breakdown by BibTeX Entry Type (`255` total):**
- `@inproceedings`: `97`
- `@article`: `92`
- `@techreport`: `27` (including `tk2026p01`..`tk2026p16` and ISO/IEC/UL/VDI/SAE standards)
- `@misc`: `25`
- `@book`: `10`
- `@incollection`: `3`
- `@manual`: `1` (`ecss2010fasteners`)

---

## 2. Mandatory Citekey Alias & Semantic Deduplication Table (For All Drafting Agents)

> **CRITICAL RULE FOR ALL VOL I–IV LA-TEX WRITERS:** Never define a local `.bib` copy of a deprecated split key below. Always `\cite{...}` / `\citep{...}` / `\citet{...}` using the **Canonical Key in `master_references.bib`** so zero duplicate works ever print in any compiled `References` section.

| Deprecated / Variant Key | Where Seen Previously | Canonical Key in `master_references.bib` | Resolution & Canonical Metadata Retained |
|---|---|---|---|
| `panickssery2024selfrecognition` | `paper1-blind-council-scaling/literature/lit_multiagent.bib:106`, `paper1/outlines/outline_opus_a.json` | **`panickssery2024self`** | Unified on NeurIPS 2024 archival record (`volume = {37}`, `pages = {68772--68802}`, `eprint = {2404.13076}`). |
| `vdi2230_2015` | `paper2-total-kinematics/literature/lit_simverify.bib:91`, `paper2/outlines/outline_opus_{a,b}.json` | **`vdi2015vdi2230`** | Upgraded `vdi2015vdi2230` from `@misc` to `@techreport` combining full VDI 2230 Blatt 1:2015-11 guideline metadata, institution, Berlin address, `month = nov`, URL, and Beuth Verlag / DIN Media note. |
| `gilbert1988fast` | `paper2-total-kinematics/literature/lit_simverify.bib:36`, `paper2/outlines/outline_opus_{a,b}.json` | **`gilbert1988gjk`** | Unified on `gilbert1988gjk` (*IEEE J. Robot. Autom.* `4(2):193--203`, Apr. 1988, DOI `10.1109/56.2083`). |
| `sutherland1974reentrant` | `paper2-total-kinematics/literature/lit_simverify.bib:49`, `paper2/outlines/outline_opus_a.json` | **`sutherland1974clipping`** | Unified on `sutherland1974clipping` (*Commun. ACM* `17(1):32--42`, Jan. 1974, DOI `10.1145/360767.360802`). |
| `christoph2025orca` | `_design_system/lit_deep_subsystems.bib:114`, `p09/outlines/outline_opus.json`, `paper3/outlines/outline_opus_a.json` | **`christoph2025orcahand`** | **Critical venue upgrade:** replaced stale `@misc` arXiv preprint with `@inproceedings` **2025 IEEE/RSJ IROS (Hangzhou, China)** while preserving `eprint = {2504.04259}`. |
| `ma2017yale` | `paper3-robotics-builds/literature/lit_printable.bib:102`, `p09/evidence/carbon_audit.md:202` | **`ma2017yaleopenhand`** | Unified on `ma2017yaleopenhand` (*IEEE Robotics & Automation Magazine* `24(1):32--40`, Mar. 2017, DOI `10.1109/MRA.2016.2639034`) **after deleting fabricated 3rd author `Odhner, Lael U.`** (true authors: `Ma, Raymond R. and Dollar, Aaron M.`). |
| `grimminger2020open` | `paper3-robotics-builds/literature/lit_printable.bib:90`, `paper3/outlines/outline_opus_a.json` | **`grimminger2020solo`** | Unified on `grimminger2020solo` (Solo 8 / ODRI, *IEEE RA-L* `5(2):3650--3657`, Apr. 2020, DOI `10.1109/LRA.2020.2976639`, `eprint = {1910.00093}`). |
| `lu2026aiscientist` | `vol1-multi-agent/p01-blind-councils/evidence/carbon_vol1_audit.md:168` | **`lu2024aiscientist`** | Retained canonical series key `lu2024aiscientist` and **upgraded metadata in-place to *Nature* Vol. 651, No. 8107, pp. 914–919 (March 2026)**, DOI `10.1038/s41586-026-10265-5`, all 8 authors (`+Yamada, Yutaro`, `+Hu, Shengran`), title *"Towards end-to-end automation of {AI} research"*, with explicit cross-note to `arXiv:2408.06292` (2024). |
| `rudin2022walk` | `vol2-tk1-humanoid/p07-tk1-sim-sysid-ppo/evidence/carbon_audit.md:159` | **`rudin2022learning`** | Unified on `rudin2022learning` (RSL-RL / Legged Gym, CoRL / PMLR Vol. 164, `pp. 91--100`, 2022, PMLR URL). |
| `vanek1996algebraic` | `vol3-hand-glove-dog/p13-dog1-cad-fea/evidence/carbon_audit.md:140` | **`vanek1996saamg`** | Unified on `vanek1996saamg` (Smoothed Aggregation AMG, *Computing* `56(3):179--196`, 1996, DOI `10.1007/BF02238511`). |
| `knight1986independence` *(outline hint)* | `paper1-blind-council-scaling/outlines/outline_opus_a.json:643,704` | **`knight1986experimental`** | Mapped outline hint to Carbon-verified `knight1986experimental` (Knight & Leveson, *IEEE TSE* `SE-12(1):96--109`, 1986, DOI `10.1109/TSE.1986.6312924`). |
| `koopman2004watchdog` *(outline/prose hint)* | `vol3-hand-glove-dog/p10-hand1-firmware-guide/outlines/outline_opus.json:69`, `p10/evidence/carbon_audit.md:148` | **`koopman2010better`** | Mapped unverified `koopman2004watchdog` shorthand to Koopman's verified textbook *Better Embedded System Software* (Drumnadrochit Press, 2010, ISBN `978-0-9844490-0-2`, Ch. 22: Watchdog Timers). |
| `leveson2011engineering` *(prose hint)* | `p12/evidence/carbon_audit.md:118`, `p14/evidence/carbon_audit.md:143` | **`leveson2012safer`** | Mapped prose reference to Carbon P06's verified `@book{leveson2012safer}` (*Engineering a Safer World: Systems Thinking Applied to Safety*, MIT Press, ISBN `978-0-262-01662-9`). |
| `jia2016mutation` *(prose typo)* | `vol2-tk1-humanoid/p06-tk1-power-safety/evidence/carbon_audit.md:187` | **`jia2011mutation`** | Mapped year typo to verified `jia2011mutation` (Jia & Harman, *IEEE TSE* `37(5):649--678`, 2011). |
| `luo2026agentix` *(optional prose alias)* | `vol1-multi-agent/p01-blind-councils/evidence/carbon_vol1_audit.md:150` | **`luo2026autellix`** | Retained `luo2026autellix` (`lit_systems.bib:75`, `paper1/outline_opus_a.json:704`) with verified USENIX NSDI 2026 title *{Agentix}: An Efficient Serving Engine for {LLM} Agents as General Programs* (noting *Originally circulated as Autellix*; prose must write *"Agentix (formerly Autellix)"*). |

---

## 3. Exact Duplicate Citekey Collisions Resolved

### 3.1 Ten Exact Collisions Across the 8 Series `.bib` Files (`22` occurrences $\to$ `10` canonical entries)

| Citekey | Colliding `.bib` Files | Resolution & Canonical Field Selection |
|---|---|---|
| `afzal2020challenges` | `lit_simverify.bib`, `lit_cps.bib` | Identical IEEE ICST 2020 record (`pp. 96--107`, DOI `10.1109/ICST46399.2020.00020`); retained once. |
| `cadene2026lerobot` | `lit_openrobots.bib`, `lit_printable.bib` *(+ `p16` Carbon)* | Retained `lit_openrobots.bib` record with exact 17-author `arXiv:2602.22818` ICLR 2026 ordering and `primaryClass = {cs.RO}` (discarded `p16`'s swapped `Caroline, Pascal` / `Russotti` author typo). |
| `katz2019minicheetah` | `lit_deep_subsystems.bib`, `lit_openrobots.bib` | Retained `lit_openrobots.bib` ICRA 2019 record (`pp. 6295--6301`, DOI `10.1109/ICRA.2019.8793865`). |
| `lapeyre2014poppy` | `lit_openrobots.bib`, `lit_printable.bib` | **Carbon corruption fix:** `lit_openrobots.bib` spliced Genoa *ICDL-EpiRob 2014* (`pp. 173--174`, `hal-01061345`) onto `hal-01096338`. Retained `lit_printable.bib`'s internally consistent Nantes *Proceedings of Digital Intelligence 2014* (`pp. 1--6`, `hal-01096338`) record. |
| `mckeeman1998differential` | `lit_verification.bib`, `lit_simverify.bib`, `lit_cps.bib` | Retained `lit_cps.bib` record (`Digital Technical Journal` `10(1):100--107`, 1998, `Digital Equipment Corporation`, SemanticScholar `CorpusID:14018070`, dropping ephemeral course-homework PDF link). |
| `serebryany2012asan` | `lit_deep_subsystems.bib`, `lit_simverify.bib` | Retained `lit_simverify.bib` USENIX ATC 2012 record (`pp. 309--318`, `publisher = {USENIX Association}`). |
| `shaw2023leaphand` | `lit_deep_subsystems.bib`, `lit_openrobots.bib`, `lit_printable.bib` | Retained `lit_openrobots.bib` RSS 2023 record (`month = jul`, `address = {Daegu, Republic of Korea}`, DOI `10.15607/RSS.2023.XIX.089`, `eprint = {2309.06440}`, `primaryClass = {cs.RO}`). |
| `wu2024gello` | `lit_openrobots.bib`, `lit_printable.bib` | Retained `lit_openrobots.bib` IEEE/RSJ IROS 2024 record (`pp. 12156--12163`, DOI `10.1109/IROS58592.2024.10801581`, URL + `primaryClass = {cs.RO}`). |
| `xia2025agentless` | `lit_multiagent.bib`, `lit_verification.bib` | **Carbon D-01 fix:** discarded `lit_multiagent.bib` preprint stub; retained `lit_verification.bib` official **FSE 2025** record (`Proc. ACM Softw. Eng.`, `2(FSE)`, Art. `FSE037`, `24` pp., DOI `10.1145/3715754`). |
| `zhao2023aloha` | `lit_openrobots.bib`, `lit_printable.bib` | **Carbon URL fix:** merged `lit_openrobots.bib` (`month = jul`, `address = {Daegu, Republic of Korea}`, DOI `10.15607/RSS.2023.XIX.016`) with verified RSS XIX URL `https://www.roboticsproceedings.org/rss19/p016.html` (never RSS XX `rss20`). |

### 3.2 Eight Intra-Carbon Duplicate Citekeys Collapsed Across the 13 Carbon Audits

| Citekey | Carbon Audit Sources | Resolution |
|---|---|---|
| `anthropic2024mcp` | `p08`, `p16` | Merged with canonical specification URL `https://modelcontextprotocol.io/specification`. |
| `chi2024umi` | `p11`, `p12` | Identical RSS 2024 entry (`10.15607/RSS.2024.XX.045`); retained once. |
| `isots15066_2016` | `p11`, `p12` | Identical ISO/TS 15066:2016 technical specification; retained once. |
| `monniaux2008pitfalls` | `p10`, `p12` | Merged ACM TOPLAS `30(3)` Art. `12`, `pages = {12:1--12:41}`, `month = may`, DOI `10.1145/1353445.1353446`. |
| `pan2012fcl` | `p09`, `p11` | Merged IEEE ICRA 2012 (`pp. 3859--3866`, DOI `10.1109/ICRA.2012.6225337` + URL). |
| `saito1990comprehensible` | `p10`, `p16` | Resolved DOI discrepancy (`97879` container vs `97880` issue): verified official ACM SIGGRAPH Computer Graphics `24(4):197--206` DOI `10.1145/97880.97901`. |
| `shepperd1978quaternion` | `p12`, `p16` | Resolved DOI discrepancy (`3.55767` vs `3.55767b`): verified official AIAA *J. Guidance and Control* `1(3):223--224` DOI `10.2514/3.55767b`. |
| `zhu2025trimi` | `p11`, `p12` | Identical 8-author CoRL UMI Arena Finalist Project Report (`https://trimi-hand.github.io`); retained once (never claimed as archival proceedings). |

*(Plus `cadene2026lerobot`, `jia2011mutation`, `ma2017yale`, `ma2017yaleopenhand`, and `todorov2012mujoco` in Carbon blocks merged cleanly into Tier 1.)*

---

## 4. Summary of All Carbon Factual, Venue, and BibTeX Hygiene Fixes Applied

1. **`lu2024aiscientist` (*Nature* 2026 Archival Upgrade — Vol. I `D-03`):** Updated from 6-author 2024 arXiv preprint to **Chris Lu, Cong Lu, Robert Tjarko Lange, Yutaro Yamada, Shengran Hu, Jakob Foerster, David Ha, and Jeff Clune**, *"Towards end-to-end automation of AI research"*, ***Nature***, Vol. 651, No. 8107, pp. 914–919 (March 2026), DOI `10.1038/s41586-026-10265-5`, cross-referencing `arXiv:2408.06292` (2024) in `note`.
2. **`ma2017yaleopenhand` (Fabricated Author Removal — P06, P09, P10, P11, P12):** Removed hallucinated 3rd author `Odhner, Lael U.` from `lit_openrobots.bib:146`; web-verified against IEEE Xplore (`10.1109/MRA.2016.2639034`) that *IEEE RAM* `24(1):32–40` (2017) has **only two authors: `Ma, Raymond R. and Dollar, Aaron M.`**
3. **`lapeyre2014poppy` (Spliced Venue/HAL Fix — P05, P06, P08, P09, P10, P11, P12):** Fixed `lit_openrobots.bib:43-51` conflating Genoa *ICDL-EpiRob 2014* (`hal-01061345`) with `hal-01096338`; standardized on the 6-page Nantes *Proceedings of Digital Intelligence 2014* record matching `https://inria.hal.science/hal-01096338`.
4. **`zhao2023aloha` (Wrong Conference Year in URL — P06):** Fixed RSS XX (`rss20`) URL slip; verified RSS XIX (2023) URL `https://www.roboticsproceedings.org/rss19/p016.html` + DOI `10.15607/RSS.2023.XIX.016`.
5. **`christoph2025orcahand` (Stale Preprint Upgrade — P05, P09, P10, P11, P12):** Upgraded `@misc{christoph2025orca}` to `@inproceedings{christoph2025orcahand}` at **2025 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)**, Hangzhou, China (`eprint = {2504.04259}`).
6. **`wu2024autogen` (Preprint DOI on `@inproceedings` — Vol. I §4.1.4):** Replaced `doi = {10.48550/arXiv.2308.08155}` on COLM 2024 `@inproceedings` with `eprint = {2308.08155}`, `archivePrefix = {arXiv}`.
7. **`tao2025maniskill3` & `yu2020metaworld` (Venue Normalization — P05 §4.3):** Replaced ephemeral RSS schedule URL (`program/papers/21/`) on `tao2025maniskill3` with `https://arxiv.org/abs/2410.00425` + `month = jun`, `address = {Los Angeles, CA, USA}`; normalized `yu2020metaworld` `booktitle` to `{Proceedings of the 3rd Conference on Robot Learning (CoRL 2019)}` matching PMLR Vol. 100 sibling `ahn2020robel`.
8. **`therobotstudio2024soarm100` (Revision Chronology — P15 §4.1):** Documented explicitly in `note` that `SO-ARM100` released Oct. 2024 while the `SO-101` hardware revision released Apr. 2025.
9. **`w3c2018wcag21` (`.bst` Sorting Compatibility):** Populated `author` on `@misc{w3c2018wcag21}` (and fixed `O~Connor` $\to$ `O'Connor`) so standard BibTeX `.bst` styles (`iclr2025_conference`, `plainnat`, `ieeetr`) never emit `Warning--to sort, need author or key`.
10. **Universal 7-Bit ASCII & Special-Character Hygiene:** Converted all Unicode punctuation/diacritics (`—` $\to$ `---`, `–` $\to$ `--`, accented characters $\to$ braced LaTeX macros `{\"u}`, `{\'e}`, `{\v{c}}`, `{\'\i}`, `{\c{c}}`), standardized camelCase `archivePrefix` / `primaryClass`, moved bare `\url{...}` values out of `howpublished` into dedicated `url = {...}` fields, and verified zero unescaped `%`, `&`, or `_` outside `url`/`doi`/`eprint`/`\url{...}`/`$...$`.

---

## 5. Quarantined Sidecar Prose, Hallucinated Dossier Claims & Claim-Scoping Guards

The following contaminated sidecar JSON annotations and upstream dossier claims flagged across the 13 Carbon audits are **strictly quarantined and excluded** from `master_references.bib` (and must never be copied into any Vol I–IV LaTeX manuscript):

| Quarantine ID | Contaminated Source | Quarantined False Claim / Invalid Note | Verified Ground Truth Enforced |
|---|---|---|---|
| **Q-BIB-01** | `paper3-robotics-builds/literature/lit_printable.json` & `lit_cps.json` (`D10` in P15 Carbon audit) | Mentions non-existent **`mini-arm`** build (omitting **`stringman`**); blames upstream `huggingface/lerobot` `so101.mdx` for the J1/J2 leader gearing inversion; claims *"bit-exact C++/Python FFI parity (`ROCKY_REQUIRE_CPP=1`)"*. | **Quarantined:** The 6 `robotics-builds` platforms are `so-101`, `stringman`, `amazinghand`, `xlerobot`, `rocky-desk`, and `hexapods` (**zero `mini-arm`**); upstream `so101.mdx:35-44` was **correct** (`J1=1/191 C044`, `J2=1/345 C001`), whereas internal notes inverted them; `ROCKY_REQUIRE_CPP=1` checks semantic contract parity, not bit-exact FFI replay. |
| **Q-BIB-02** | `paper2-total-kinematics/literature/lit_openrobots.json:57` & `_design_system/lit_deep_subsystems.json:352` (`D-02` in P05, P12, P14) | Claims `glove1` runs C++ firmware on an **`ESP32-S3`**. | **Quarantined:** `glove1` uses a **ROBOTIS OpenRB-150 (`Microchip ATSAMD21G18A` ARM Cortex-M0+)** (`28,896 B` Flash / `7,604 B` SRAM). |
| **Q-BIB-03** | `paper2-total-kinematics/literature/lit_simverify.json:29,215,253,292` (`D-03` in P05, P09) | Calls `hand1` *"16-DOF"* and attributes `-0.0294 mm` to pre-R14 vertex-only hulls. | **Quarantined:** `hand1` has **`18` independently actuated DOFs (`J01–J18`) + `5` coupled 4-bar joints = `23` articulated joints**; post-R14 (`764b939`) Sutherland–Hodgman clipped 26-DOP hulls achieve exact continuous-triangle containment `-0.029433 mm` (`0` uncovered faces). |
| **Q-BIB-04** | `_design_system/lit_deep_subsystems.json:333,352` & `papers/README.md:29` (`D14-1` in P14) | Assigns `serebryany2012asan` (ASan) and `dietz2015integer` (UBSan) runtime sanitizer gates to **`dog1` (Paper 14)**. | **Quarantined for Paper 14:** `dog1` runs **zero** `-fsanitize=address,undefined` builds (`hand1` and `glove1` run ASan/UBSan; `dog1` compiles with `-Wall -Wextra -Wdouble-promotion -Werror`). Never cite `serebryany2012asan` as a `dog1` gate in Paper 14. |
| **Q-BIB-05** | `_design_system/lit_deep_subsystems.json:153-199, 304-316` (P09 §4.2, P10 §4.1, P11 §4.1, P13 §4.2) | Misattributes `vanek1996saamg` / `hintermuller2002pdas` / `byrd1995lbfgsb` across `hand1`, `glove1`, and `dog1` shape optimization. | **Claim-scoping guard:** `vanek1996saamg` + `hintermuller2002pdas` belong to `dog1` FEA/contact (Paper 13); `byrd1995lbfgsb` is used in `dog1` solely as a dual box-QP fallback and in `glove1` (`cad/check.py`) alongside FISTA (`beck2009fista`), **never** in `hand1` (`app/teleop.py` uses `scipy.optimize.least_squares` `'trf'`; `hand1` uses `storn1997differential` DE and `huangfu2018highs` HiGHS LP). |
| **Q-BIB-06** | `paper2-total-kinematics/evidence/hand1_dossier.md` (`Q-H1`..`Q-H7` in P09 & P10) | Hallucinates a `6908-2RS` roll bearing, palm-face `(0,0,0)` origin, `J10 [-15,+20]`, wrong `J16–J18` PCA9685 channels, 7 inverted joint signs, threadlocker/paint-pen consumables, and `test_firmware.py` replay path. | **Quarantined:** Never source `hand1` numbers from `paper2/evidence/hand1_dossier.md`; use `p09` and `p10` audited dossiers (`764b939` and `336cc74`). |
| **Q-BIB-07** | `paper1-blind-council-scaling/literature/*.json` (`carbon_vol1_audit.md` §4.1.4) | Internal repo names (`tk1`, `hand1`) inside `.json` `relevance_to_paper1` notes. | **Quarantined for double-blind builds:** `master_references.bib` entries for external works contain zero internal slice strings; anonymized venue submissions use `Humanoid`, `Hand`, `Glove`, `Quadruped`, `Builds`, `Web`. |

---

## 6. Inventory of Web-Verified Additions (`136` Net New Entries Beyond Tier 1)

### 6.1 Net New Canonical Entries from the 13 Carbon Forensic Audits (`90` entries)
- **Vol. I (`p01–p03`, `8` net new):** `avizienis1985nversion`, `byrt1993bias`, `chen2024selfdebug`, `jimenez2024swebench`, `knight1986experimental`, `little1961proof`, `shinn2023reflexion`, `smit2024mad`.
- **Vol. II (`p04–p05`, `5` net new):** `alexander1977threaded`, `ecss2010fasteners`, `junker1969loosening`, `motosh1976bolts`, `wensing2017proprioceptive`.
- **Vol. II (`p06`, `5` net new):** `avizienis2004dependable`, `iec60204_1_2016`, `iso11898_1_2015`, `iso13849_1_2023`, `leveson2012safer`.
- **Vol. II (`p07`, `15` net new):** `andrychowicz2021what`, `armstrong1994friction`, `chan1983variance`, `hwangbo2019legged`, `ljung1999sysid`, `mittal2024symmetry`, `pardo2018timelimits`, `peng2018sim2real`, `pinto2018asymmetric`, `radosavovic2024humanoid`, `schulman2016gae`, `siekmann2021periodic`, `swevers1997excitation`, `tobin2017domain`, `yu2018symmetric`.
- **Vol. II (`p08`, `14` net new):** `anthropic2024mcp`, `bray2017rfc8259`, `geminirobotics2025`, `gregor2022se0337`, `greshake2023indirect`, `hirschmuller2008sgm`, `huang2023voxposer`, `ichter2023saycan`, `keselman2017realsense`, `lattner2021se0302`, `liang2023codeaspolicies`, `mccall2021se0306`, `nakamura1986dls`, `zitkovich2023rt2`.
- **Vol. III (`p09`, `4` net new):** `freudenstein1955fourbar`, `klosowski1998kdop`, `pan2012fcl`, `xu2016biomimetic`.
- **Vol. III (`p10`, `5` net new):** `douglas1973algorithms`, `monniaux2008pitfalls`, `saito1990comprehensible`, `umeyama1991least`, `zhang2020mediapipe`.
- **Vol. III (`p11`, `7` net new):** `beck2009fista`, `buchholz1992anthropometric`, `cempini2013selfalignment`, `chi2024umi`, `isots15066_2016`, `odonoghue2015restart`, `zhu2025trimi`.
- **Vol. III (`p12`, `4` net new):** `colgate1997passivity`, `handa2020dexpilot`, `lawrence1993stability`, `shepperd1978quaternion`.
- **Vol. III (`p13`, `7` net new):** `budynas2019shigley`, `iso76_2006`, `kenneally2016minitaur`, `pilkey2020peterson`, `taylor1976qm6`, `werkmeister2007capstan`, `wilson1973incompatible`.
- **Vol. III (`p14`, `4` net new):** `bledt2018contact`, `fette2011rfc6455`, `lamport1978time`, `romkey1988rfc1055`.
- **Vol. IV (`p15`, `7` net new):** `campion1996structural`, `mcghee1968stability`, `neufangled2025stringman`, `pollen2025amazinghand`, `pott2018cable`, `shewchuk1997adaptive`, `wang2025xlerobot`.
- **Vol. IV (`p16`, `5` net new):** `deering1995geometry`, `deutsch1996gzip`, `khronos2020meshquant`, `w3c2018wcag21`, `weichselbaum2016csp`.

### 6.2 Additional Web-Verified Foundational, Standards & Outline Entries (`30` entries)
- **Prompt & Engineering Standards (`5`):** `cohen1960kappa` (Cohen 1960), `shapley1953value` (Shapley 1953), `iso2768_1_1989` (ISO 2768-1:1989), `iec60947_2_2024` (IEC 60947-2:2024 Ed. 6.0), `ul1077_2015` (UL 1077 Ed. 7, 2015).
- **Carbon-Prose Numerics, Optimization, Watchdogs & Robotics (`8`):** `welford1962note`, `goldberg1991floating`, `higham2002accuracy`, `lynch2017modernrobotics`, `koopman2010better`, `pirrone2025duck`, `storn1997differential`, `huangfu2018highs`.
- **Series-Outline Verified Statistical, ML-Oversight & Robotics-SE Anchors (`17`):** `cohen1968weighted`, `fleiss1971kappa`, `feinstein1990paradox`, `hayes2007krippendorff`, `mcnemar1947note`, `cochran1950comparison`, `friedman1937ranks`, `mann1947test`, `holm1979simple`, `efron1987bca`, `wilson1927probable`, `hyndman1996sample`, `tversky1974anchoring`, `kim2025correlated` (`arXiv:2506.07962`), `goel2025greatmodels` (ICML 2025, `arXiv:2502.04313`), `hoffman1952approximate`, `garcia2020robotics` (ESEC/FSE 2020).

### 6.3 Total Kinematics Technical Series Monograph Self-Citations (`16` entries)
- `tk2026p01` .. `tk2026p03` (Volume I: Multi-Agent Adversarial Councils, Local Patch Divergence Trap, Two-Lane Workstation Scaling & PaperOrchestra)
- `tk2026p04` .. `tk2026p08` (Volume II: Total Kinematics Umbrella, `tk1` CAD/VDI 2230, Fail-Closed Power/Safety, Simulation/SysID/PPO, KineBench/Skills/`TK1Face` iOS)
- `tk2026p09` .. `tk2026p14` (Volume III: `hand1` CAD/Hulls, `hand1` RP2040 Firmware/73-Page Guide, `glove1` Exoskeleton CAD/Pinch, `glove1` SAMD21 Firmware/Teleop, `dog1` Capstan CAD/FEM, `dog1` Causal Control/MuJoCo)
- `tk2026p15` .. `tk2026p16` (Volume IV: `robotics-builds` 6-Platform Automated Verification, `totalkinematics.tech` Zero-Drift Web Portal & UI-Smell Auditing)

---

## 7. Automated BibTeX Validation Output (`python3 _design_system/validate_bib.py`)

```text
Validated file: master_references.bib
Total unique canonical entries: 255
Entry types: @article=92, @book=10, @incollection=3, @inproceedings=97, @manual=1, @misc=25, @techreport=27
Series self-citations (tk2026p01..tk2026p16): 16/16
Duplicate keys (case-insensitive): 0
Semantic DOI / eprint / title duplicates: 0
Unbalanced braces or unescaped '%', '&', '_' outside URLs/DOIs: 0
Missing required fields (author/editor, title, year, venue/url): 0
Non-ASCII characters or workstation/user path leaks: 0
STATUS: PASS
```
