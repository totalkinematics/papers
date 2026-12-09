# Round 3 blind pass, Opus seat: Paper 03 (`tk2026p03`)

**Two-Lane Workstation Scaling and Multi-Family PaperOrchestra** (47 pages)

The Opus seat owns A1 Typography, A2 Layout and A3 Figures. Its scores for A4–A8 are advisory.

Unless stated otherwise, paths are relative to the paper directory `vol1-multi-agent/p03-two-lane-scaling-paperorchestra/`. `NN:LLL` means `sections/NN_*.tex`, line LLL.

---

## 0. Verdict

| Item | Result |
|---|---|
| **Verdict** | **NOT_CONVERGED** |
| Overall | **9.0** (weighted 9.025; cap = 8.5 + 0.5 = 9.0) |
| Pre-gates | 9 of 10 pass. **G1 fails on a cold build** (5 `warning:` lines). |
| Open blocking defects | 1: **D001** (D-GATE, filed by opus) |
| Axes below 9.0 | A1 8.5, A2 8.8, A3 8.9 (owned); A5 8.8 (advisory) |

Rubric §4 conditions:

| # | Condition | Result |
|---|---|---|
| 1 | Every pre-gate passes | **FAIL** (G1) |
| 2 | No open blocking defect | **FAIL** (D001) |
| 3 | Every axis ≥ 9.0 | **FAIL** (A1, A2, A3; A5 advisory) |
| 4 | Overall ≥ 9.5 | **FAIL** (9.0) |

Shortest path to convergence on the owned axes:
1. **D001 / G1.** Reword the three paragraphs that underfill in TeX pass 1, while references still print "??": 01:229, 08:8–10 and 08:191–194. Re-verify with a cold build.
2. **A1.**
   - Add hyphenation exceptions.
   - Reword the 39 lines stretched to 1.8× or more.
   - Tie the relation and flag breaks.
   - Fix the Table 6 decimals and the Tables 7–9 unit rows.
3. **A3.**
   - Add `sharp corners` to the Fig 5 seat markers.
   - Set TikZ maths in Inter.
   - Write `HTTP~429`.
   - Reference Eq. 8 by label.
   - Drop the meta sentence from the Fig 5 caption.
4. **A2.**
   - Keep the event key with Table 14.
   - Remove the p47 minipage and `\medskip`.
   - Restructure Tables 10 and 16.

---

## 1. Pass record

| Field | Value |
|---|---|
| Seat | opus: owner of A1, A2, A3; advisory on A4–A8 and the overall score |
| Round | 3 (the coordinator confirms `pass`) |
| Date | 2026-12-09 |
| Paper | `tk2026p03`, 47 pages, `main.pdf` |
| Reviewed state (content-pinned) | See the hash table below |
| Commit | Repository HEAD `181f51da3daaa14862d1387014be26ce0ac126b4`. At that HEAD, `vol1-multi-agent/` and `_design_system/` are **untracked**, so no commit pins the reviewed state; the hashes below do. `.gitignore` excludes `*.aux *.bbl *.blg *.log *.out` (confirmed with `git check-ignore`), so any build from a commit is a cold build. |
| Blindness | Nothing under `reviews/` was read, listed or opened. Every `find`, `grep` and `ls` pruned `reviews/`. The scratch build copies were checked and hold no `reviews/` directory. My only contact with `reviews/` is creating this file. |
| Edits | None to any `.tex`, `.bib`, `figures/*`, `pages/*` or repository file. I took a SHA-256 snapshot of the 83 files outside `reviews/` at the start and again mid-pass, and the two were identical. The end-of-pass result is in §11. |
| Read | All of `_design_system/visual_rubric.md`; `_design_system/tk_series.sty`; `main.tex`; `sections/00`–`08`; figure scripts (targeted); `main.log`; `main.blg`; **all 47 pages, `pages/page_01.png` to `pages/page_47.png`**; and 300 dpi and 600 dpi re-renders of Figs 1–5 from `main.pdf` |
| Tools | Tectonic 0.17.0. System Python 3.13.13 for `tk_plot_style.py --audit` and `validate_bib.py`. PyMuPDF 2.2 and Pillow 13.0.0 (via uv) for text geometry, renders and object scans. exiftool 13.55. |
| Delegation | None. This seat ran every check itself. |

**SHA-256 of the reviewed state:**

| File | SHA-256 |
|---|---|
| `main.pdf` | `b2ded6d3b01e3334ec52557ec77f7b2b4937589c4d49b4dc2c200bbc3502d648` |
| `main.tex` | `5d7b81d10a66825a4fc89bdbb33cbab0d3bf3d8d919db10a7d5c8fe7af702983` |
| `main.log` | `a4522bf16afb5a6c39207de8c970da7d49dce031d984c3d283cc068d3c99d75e` |
| `main.blg` | `3dbedf57dc35c3346d250377d03269a9f798954d5fd72322d88e9222415a42d4` |
| `sections/00_meta_and_abstract.tex` | `09c6554679d3c5fd38a6aff322b37115e1ed0f8bdb06f198b4170a027eeecc59` |
| `sections/01_introduction.tex` | `2f2f7bb74eb9c8fd6d945d4ef6b6ae1abd5346f1e4df4ffeb6ea3159220f481d` |
| `sections/02_related_work.tex` | `787e8bbe4363f36feae09b23f6cd2545fb12ce72ac8e01b2365ba9141c7f96dd` |
| `sections/03_two_lane_capacity_model.tex` | `058687f93dbffe8b13abb3b0f9551f9e5939188b04090b7f8f18476353840886` |
| `sections/04_workstation_invariants.tex` | `a78501a1c6380f21d3b4e971c974a29810b351f7554ed0c9f567887659f12d94` |
| `sections/05_empirical_scaling_evaluation.tex` | `908c86d3d62491f36f775e472aaba70c7846be50e135a7b28c2261c656b0c862` |
| `sections/06_multi_family_paperorchestra.tex` | `851212bf4156e357089b09792502a44b92f28d075ed56f775f53858bd4cdf55d` |
| `sections/07_limitations_and_conclusion.tex` | `1bb161c9ceebbf4fbac027afa4e855b354f86ce978f463b8ec3b5dc56ae12719` |
| `sections/08_appendices.tex` | `38c83071b4659d6849eef25b2c3cd482f1c53b9080208b07d381c00cc549fb2a` |
| `_design_system/tk_series.sty` | `0c677a3c05885b8aed73c6731f41892cd7435198d95a15dea10bc975c741e048` |
| `_design_system/visual_rubric.md` | `7cb2832a95284b6207067a0323a649fd4958018f83c510698efb79f54a21479a` |
| `_design_system/tk_plot_style.py` | `4c72a6ba674114642667e663bc465a6c9e20aa9d0be706f7516d1955ee37d209` |
| `_design_system/validate_bib.py` | `07d02f12ff59d3e9d21af2014ac6229df567cde472884e61971fa8bdfbd629b8` |
| `_design_system/master_references.bib` | `88827b31116533e5a56e668ca1fadd032e4d7f877364002b8ec246c7a60f7dc4` |

---

## 2. Pre-gates (G1–G10)

| Gate | Result | One-line detail |
|---|---|---|
| G1 Build | **FAIL** | From a clean copy (no `.aux`, `.bbl` or `.out`, as at any commit), `tectonic --keep-logs main.tex` exits 0 but prints **5 `warning:` lines**. All are Underfull `\hbox` in TeX pass 1: `sections/01_introduction:230` ×2, `sections/08_appendices:11` ×1, `sections/08_appendices:195` ×2. The final `main.log` matches 0 G1 patterns. |
| G2 Figures | PASS | Figs 2–4 are vector PDFs placed at 6.5 in by `\tkwidegraphic` with no `scale=` or `height=` (03:195, 05:20, 05:160): 6.5 × 3.45, 6.5 × 2.85 and 6.5 × 5.15 in. Figs 1 and 5 are inline TikZ at the 6.5 in tier; their mirrors are 6.5 × 3.25 in (hero) and 6.5 × 3.30 in. `main.pdf` embeds 0 rasters. The PNG mirrors are 3900 px wide (600 dpi), RGB, no alpha. No JPEG. |
| G3 Paths | PASS | 0 matches for the G3 pattern in `.tex`, `.bib`, `.json` or `.sty` under the paper (excluding `reviews/`), or in the metadata of `main.pdf` and `figures/*.pdf`. Metadata: Creator "LaTeX with hyperref", Producer xdvipdfmx, Author "Total Kinematics Technical Series Contributors". |
| G4 Lexicon | PASS | 0 banned words or leakage terms outside quotations, code and the bibliography. |
| G5 Palette | PASS | The `.tex` uses only the `tk` colour tokens. Every figure PDF's Creator begins `tk_plot_style 1.0`. `6366F1`, `8B5CF6` and `FBF9F5` are absent from sources, scripts and PDFs. |
| G6 Honesty | PASS | A `tkhonesty` box with `\tkhardwarestatement[monograph]` sits on p2, before §1. The paper has no plates. |
| G7 Cross-refs | PASS | 66 labels. Every figure, table, invariant, equation, proposition and appendix label is cited at least once. 0 undefined or duplicate labels; no `\tkplaceholder`. 13 `sec:` labels are uncited, which G7 does not require. |
| G8 Style audit | PASS | `python3 tk_plot_style.py --audit` exits 0: "73 checks, 0 failed". |
| G9 Bibliography | PASS | `python3 validate_bib.py` exits 0 (PASS, 255 entries). All 67 cited keys are in the master bibliography (103 cite commands, 181 key instances). |
| G10 Fonts | PASS | Table 17 (p47) lists Libertinus Serif, Libertinus Serif Display, Inter, Inconsolata and Libertinus Math. All are subset-embedded, with 0 Type 3 fonts. No `tk_series Info: ... not found` line. |

### G1 evidence

These lines are from the cold-build stdout (Tectonic 0.17.0, clean copy that includes `_design_system/`):

```
warning: sections/01_introduction:230: Underfull \hbox (badness 1484) in paragraph at lines 229--230
warning: sections/01_introduction:230: Underfull \hbox (badness 1210) in paragraph at lines 229--230
warning: sections/08_appendices:11: Underfull \hbox (badness 1540) in paragraph at lines 8--11
warning: sections/08_appendices:195: Underfull \hbox (badness 1147) in paragraph at lines 191--195
warning: sections/08_appendices:195: Underfull \hbox (badness 1210) in paragraph at lines 191--195
```

**Build results:**
- The cold build exits 0 and yields 47 pages, with text identical to the author's `main.pdf`.
- Its final `main.log` has 0 matches for `^!`, `Warning`, `Overfull \\[hv]box`, `Underfull \\[hv]box` and `Missing character`.
- Rebuilding on the author's intermediates (a warm copy) prints no warning. The author's `main.log` has 0 hits; it contains only 3 siunitx `Info` lines about the deprecated `table-space-text-post` (08:61, 08:202). `main.blg` is clean.

**Why this is a gate failure:**
- G1 separately requires that the command print no `warning:` line.
- §4 judges convergence at a single commit. Because intermediates are git-ignored, the build lane always builds cold.
- The paper's own build command (08:258, `--keep-intermediates`) hides this, because after the first run every later build is warm.

**Cause:** in pass 1, `\cref` and `\ref` print "??", which changes the line breaks.
- **01:229:** contribution item 1, with `\cref{sec:capacity_model}`.
- **08:9:** `\mbox{Sections~\ref{sec:intro}--\ref{sec:limitations_conclusion}}`, an unbreakable box whose width changes between passes.
- **08:191–192:** `Section~\ref{sec:limitations}` plus the long monospace token `\texttt{@pytest.mark.\allowbreak xfail(strict=True)}`.

**Fix:**
- Drop the `\mbox` at 08:9, or use `\crefrange`.
- Rephrase 01:229 and 08:191–192 so every line has stretchable spaces.
- Confirm by running `rm -f main.aux main.bbl main.out && tectonic --keep-logs main.tex`, which must print no `warning:`.
- Do not raise `\hbadness`; §5 D-BOX forbids it.

### Supplementary scans (all PASS)

- `main.pdf` and `figures/*.pdf`: 0 `/SMask` and 0 transparency groups. The only ExtGStates are matplotlib stroke and fill alpha states.
- Leak scan of `main.pdf` text and metadata: clean.
- Text-overlap scan with PyMuPDF character boxes: no glyph-on-glyph collisions. The only hits are bounding-box overlaps of 1.4 pt or less, caused by leading.
- Figure zooms at 300 dpi and 600 dpi found no collision of a label with a label, data or geometry. Near-misses are logged in §5.2.

---

## 3. Scorecard

| Axis | Weight | Owner | Score | w × s | Main deductions | Weakest section |
|---|---|---|---|---|---|---|
| A1 Typography | 0.10 | **opus** | **8.5** | 0.850 | Recurring loose lines; hyphenated names; relation and flag breaks; Table 6 decimals; bibliography casing | §2–§3 (pp. 5–12) |
| A2 Layout | 0.10 | **opus** | **8.8** | 0.880 | Event key detached from Table 14; p47 spacing hack; cramped text tables; short pages | Appendices C–E (pp. 44–47) |
| A3 Figures | 0.15 | **opus** | **8.9** | 1.335 | Fig 5 marker shapes; serif maths in TikZ; Fig 5 text details; Fig 4b label spacing | §6 (Fig 5) |
| A4 Narrative | 0.10 | neon (advisory) | 9.2 | 0.920 | Two threads in one monograph; headline numbers repeated | §6 |
| A5 Clarity | 0.10 | neon (advisory) | 8.8 | 0.880 | Mean sentence ≈26 words; sentences over 45 words; jargon; term drift | §3 and §5 |
| A6 Evidence | 0.20 | carbon (advisory) | 9.3 | 1.860 | No trace run by this seat; external "dossier" sources; single host | §5 |
| A7 Citations | 0.10 | carbon (advisory) | 9.5 | 0.950 | Provisional: F1 not computed by this seat; every key resolves | References |
| A8 Rigour | 0.15 | reviewer2 (advisory) | 9.0 | 1.350 | Observational confound; illustrative RPM quota; no spread on medians and p90 | §5 |

### A1 Typography and typesetting: 8.5 (owner)

**No deduction for:**
- Intended faces only (G10); no faux bold or italic, no substituted glyphs.
- Body 11/15, `\small` tables, 9/12 captions.
- Correct en dashes, em dashes and true minus.
- `\tkqty`/`\tkunit` with thin spaces.
- Booktabs only, no vertical rules; `S` columns in numeric tables.
- Eqs 1–8 break correctly.
- Sentence-case headings; italic-only emphasis.

| Ded. | Where | Finding |
|---|---|---|
| −0.6 | pp. 3, 5–7, 9–10, 12, 16, 19, 23, 27, 30. Worst: 03:55 (p9, 2.08×), 06:9 (p27, 2.07×), 02:26 (p5, 2.06×), 04:145 (p17, 2.04×), 01:28 (p3, 2.04×), 01:227 (p3, 2.03×) | **Recurring loose lines.** 39 full-measure body lines have word spaces at least 1.8× the natural space, and 97 at least 1.6× (§6). That is more than "a few loose lines" (A1 anchor 9). |
| −0.2 | 01:15 (p2) "Undefined-BehaviorSanitizer"; 02:45 (p6) "Mu-JoCo"; 03:13 (p7) "Ap-ple"; 05:60 (p21) "In-variant 4"; 07:54 (p34) "In-variant 1", "Invari-ant 2"; `main.tex:20` | Proper names and cross-reference names are hyphenated. The `\hyphenation{…}` list at `main.tex:20` lacks `MuJoCo Apple Invariant Invariants UndefinedBehaviorSanitizer`. |
| −0.2 | 05:147 (p23) "τ =" ends a line; 07:35 (p33) "n =" ends a line; 03:20 (p8) `sysctl` / `-n`; 07:54 (p34) `python` / `-B`; 03:186 (p12) `$K = 20$-turn` | Inline relations and command flags split across lines; a hyphen is glued to maths. |
| −0.15 | 05:76–82 (p21, Table 6) | The `S` columns mix two and one decimals (1.75 / 85.2 / 100.1) with braced, centred cells (`{0}`). This breaks the rule "consistent decimals within each table column". |
| −0.1 | 05:106 (p22), 05:183 (p25), 05:225 (p26): Tables 7–9 | The spanning "(min)" unit row has no `\cmidrule`, so it reads as belonging to the middle column. |
| −0.05 | 07:65 (p35), 08:9 (p42), 08:191 (p45) | Manual `Section~\ref` next to `\cref` elsewhere links only the number, so link spans are inconsistent. |
| −0.2 | References, pp. 36–42; `../../_design_system/master_references.bib:611`, `:500`, `:406`, `:306` | unsrtnat sentence-casing: [26] "Agent laboratory", [47] "…prejudice? quantifying…", [58] "…MAD? a look…", [63] "…mistakes? a critical survey…". Also: [7] URL breaks after "https:" (p36); [8] and [9] split the volume from "(1):pages" (p36); [40] leaves "URL" alone at the foot of p39; 15 series entries ([4], [5], [10]–[22]) repeat one boilerplate note. |
| 0 | 08:61, 08:202 | Deprecated siunitx key `table-space-text-post`, logged as `Info` only; rename to `table-space-text-after`. Trivial. |

**To reach 10:**
- Add the five hyphenation exceptions.
- Reword the paragraphs listed in §6 (content edits, not `\hbadness`).
- Tie relations and flags: `\mbox{$\tau = …$}`, `\texttt{sysctl~-n}`, `\texttt{python~-B}`, and "a 20-turn task ($K = 20$)".
- Give each Table 6 column one `table-format`.
- Add `\cmidrule(lr){…}` under the unit spans.
- Use `\cref` throughout.
- Brace `{Agent Laboratory}`, `{Q}uantifying`, `{A} Look` and `{A} Critical` in the master bibliography (a series-level fix).
- Allow URL breaks at "/" rather than after "https:".

### A2 Layout, hierarchy and whitespace: 8.8 (owner)

**No deduction for:**
- All floats are `[tbp]`, and each lands on its first-reference page or the next (§7).
- At most three heading levels and no stacked headings.
- One honesty box; at most one invariant per page (pp. 14–17); no `\tkkeyfinding`.
- The float pages p20, p24 and p43 are isolated, so no stretch of two or more pages lacks running text.
- Empty outer margins.
- The wide tier is used only by the hero, the three-axes Figs 2–4 and the four-stage schematic.

| Ded. | Where | Finding |
|---|---|---|
| −0.4 | pp. 44–45; 08:138–160 (key), 08:164 (Table 15 float) | The Table 14 event key is set as body text after the longtable, so Table 15 floats between them and the key lands on p45, a page after its table. It also runs into the next paragraph without space. |
| −0.2 | p47; 08:244–251 `\noindent\begin{minipage}`, 08:253 `\medskip` | Manual spacing around the regeneration code: 13.0 pt above and 4.6 pt below the first verbatim block, against 13.0 / 12.1 pt for the second. A2 forbids manual vertical spacing used to fix a page. |
| −0.3 | Table 10, p28 (06:21, `P{.18}P{.20}LL`); Table 16, p46 (08:202, row 08:218); Table 1 (03:28), Table 3 (04:91), Table 11 (06:163) | **Text tables.** Narrow paragraph columns break Table 10's cells into one-word lines. Table 16 runs ≈110-character lines with flush-left continuations, and its `robotics-builds` row lacks the descriptor every other row has. Multi-line rows have no separation (`\addlinespace`). |
| −0.2 | p8, p10, p31 (2–4 lines short); p46 (≈1 in short) | Uneven page bottoms. |
| −0.1 | p24 (Fig 4 float page); p44 (Table 14) | The float page is centred vertically, with white space above. Table 14 is narrower than the measure, and its phase groups are separated by whitespace only. |

**To reach 10:**
- Move the event key into the longtable (last foot or a notes block) so it travels with Table 14.
- Remove the minipage and `\medskip`.
- Recast Table 10 as two columns or a description list.
- Shorten Table 16's cells, give continuations a hanging indent, and give every row a descriptor.
- Add `\addlinespace` between multi-line rows.
- Shorten Fig 4's 7-line caption so it can sit as a top float.
- Balance short pages with content edits.

### A3 Figures and data graphics: 8.9 (owner)

**No deduction for:**
- Figs 2–4 are made with `tk_plot_style` at final width (G5; G8 audit 73/73).
- Inter at 7–8 pt; the house cycle with dash patterns; direct labels; "quantity (unit)" axes; no chart titles; muted grids; no top or right spines.
- Every caption opens with its takeaway (01:221, 03:196, 05:21, 05:161, 06:141) and closes with its evidence class.
- Figs 2–4 read in greyscale.

| Ded. | Where | Finding |
|---|---|---|
| −0.4 | Fig 5, p29. 06:55 (`card` style sets `rounded corners=2pt`); markers at 06:87, 06:89, 06:106, 06:107 | The inline `\tikz` seat markers inherit `rounded corners`. Opus's triangle renders with rounded tips, and Carbon's 4 × 4 pt square renders as a **circle**, the same shape as Neon's. The shape redundancy Figs 1, 3 and 4 use (Opus ▲, Carbon ■, Neon ●) is lost in greyscale and under colour-vision deficiency, and the series key differs between figures. Fig 1's markers (01:182–184) are sharp. |
| −0.25 | Fig 1, p3: 01:96 `$t_{\mathrm{BLAS}} = 1$`, 01:142 `$\approx 130$`, 01:146 `${<}0.1$`, 01:168 `$f_V = 0.35$, $f_R = 0.40$`. Fig 5, p29: 06:80 `$W_{\mathrm{compute}} \le 4$--$6$`, 06:69/77 `$\mathcal{L}_R$`/`$\mathcal{L}_V$`, 06:135 `$\Delta^{(k)}$` | The TikZ diagrams set maths in serif Libertinus Math beside Inter labels, at a visibly smaller x-height. The data figures set maths in Inter mathtext, so figure typography is mixed across the paper. |
| −0.2 | Fig 5, p29: 06:91, 06:108, 06:142 | "0 HTTP 429" breaks before "429" (write `HTTP~429`). "(Eq.~8)" is hard-coded (use a label reference). The caption's second sentence is production meta: "spans the 6.5 in tier to display all parallel wave cards without shrinking type". |
| −0.15 | Fig 4b, p24: `figures/fig4_campaign.py:255–260` (annotation); `:71`, `:266` (`EMPH`) | The left edge of the "Carbon" label sits 1.5 pt from the ≥2 h dashed guide: a near-collision, not an overlap. The in-panel table bolds the Phase 2 and Phase 4 rows without saying why. |
| −0.1 | Fig 2, p14: 03:196–199, `figures/fig2_rpm.py:112`. Fig 4: 05:162. Table 2: 03:152 | The Fig 2 caption restates the in-plot curve labels max(1, N/L\*) and min(1, N/L\*), and panel a's right-hand label "f_L = 0.65–0.85 (100 RPM)" ends ≈6 pt from panel b's y-label. The Fig 4 caption uses jargon ("join dossier values with printed table quantiles"). Table 2's caption says "Panel A/B" where the figures use lowercase panel letters. |

**To reach 10:**
- Add `sharp corners` to the six inline markers, or define shared seat-marker macros for Figs 1 and 5.
- Set TikZ maths in Inter to match mathtext.
- Write `HTTP~429` and reference Eq. 8 by label.
- Delete the meta sentence.
- Move "Carbon" at least 3 pt off the guide.
- Explain the bold rows or drop the bold.
- Trim the repetition and jargon from the captions.
- Use lowercase panel letters in Table 2.

### A4 Narrative architecture: 9.2 (advisory; owner neon)

**Positives:**
- The abstract runs in rubric order, 00:22–33: question, approach, results with evidence class, main limitation.
- All five contributions carry a `\cref` (01:229–233).
- Limitations (§7.1) come before the conclusion.
- Sibling papers are cited by series key.

**Deductions:**
- −0.5: two threads. The capacity model and invariants run through §3–§5; multi-family PaperOrchestra is §6. §6 reads as a second paper joined only by the two-lane analogy (07:65).
- −0.3: headline numbers repeat. The 26.66 min median appears at 00:29, 05:161, 05:168, 05:186 and 07:35; the 50× gain at 00:28 and 03:152.

**To reach 10:** frame §6's first paragraph as an application of the §3 bound, and state each headline number once in running text.

### A5 Sentence-level clarity: 8.8 (advisory; owner neon)

**Deductions:**
- −0.6: sentence length. About 316 sentences on pp. 2–35 average ≈26.0 words against a target below 25, and about 16 exceed 45 words. Examples: 03:87 ("Substituting P_cores = 5, R_GiB = 24.0 GiB…", ≈60 words) and 05:56 ("Local load tracks Verification Lane compute… Moving from P2…").
- −0.3: term drift and jargon.
  - 06:150 "inside the 45–80 Green regime" merges two defined terms: the Green regime (04:83: W_LLM ≤ 80 policy, 55–75 target) and the 45–80 policy band (03:115, 05:61, 07:18). The numbers trace; the term does not.
  - "dossier" (05:162).
  - "MECE" in captions (05:162, 05:177; spelled out in words at 05:156).
  - "variables … as~1" (07:54).
- −0.2: "prove" in the abstract (00:28) is not scoped to the queueing model behind Proposition 1.
- −0.1: double parenthetical "Eq. (2) (4–6 …)" on p34 (07:53).

**To reach 10:**
- Split sentences over 35 words, mainly in §3 and §5.
- Use one name per concept.
- Replace "dossier" and "MECE" with plain words.
- Scope "prove".

### A6 Evidence, reproducibility and honesty: 9.3 (advisory; owner carbon; not a trace)

**Observed:**
- The honesty box is exact (p2).
- Each figure caption closes with its evidence class (e.g. 03:199), and 08:9 summarises the classes.
- Telemetry host and date are stated (03:13).
- Regeneration commands use repository-relative paths (08:244–260).
- The 100 RPM reference is labelled illustrative (07:31).

**Deductions:**
- −0.3: some caption numbers point to artefacts outside the paper directory ("dossier values", 05:162). `evidence/`, `literature/` and `outlines/` are empty, so traces depend on the figure scripts' constants and on external repositories.
- −0.2: one host on one date (03:13).
- −0.2: the Phase 2 vs Phase 4 contrast is observational. The paper says so at 05:201.

**To reach 10:** Carbon's spot-check of at least 10 claims holds, and `evidence/` carries the raw telemetry extracts behind each caption number.

### A7 Citation accuracy: 9.5 (advisory, provisional; owner carbon)

- G9 passes. 67 unique keys, 181 key instances and 103 cite commands, all resolving in the master bibliography.
- **This seat did not compute Citation-F1** (no must-cite list, no claim-level verification). The 9.5 is a placeholder; Carbon's exact F1 governs A7 (§8).
- Metadata nits are counted under A1. One more: [31] prints both a URL and "arXiv preprint" (p39).

**To reach 10:** Carbon verifies F1 ≥ 0.98.

### A8 Technical rigour: 9.0 (advisory; owner reviewer2; this seat files no objections)

**Deductions:**
- −0.4: the Phase 2 vs Phase 4 comparison (n = 47 vs n = 131) is observational and confounded by workload mix. The paper acknowledges this at 05:201 and 07:35, yet the contrast still headlines the abstract (00:29).
- −0.2: one host on one date.
- −0.2: the 100 RPM quota is an illustrative public baseline (07:31), so L\* and the 50× gain are model outputs at an assumed quota.
- −0.2: medians and p90 are reported without intervals (Tables 7–9; Fig 4b inset).

**To reach 10:**
- Bootstrap intervals on the medians and p90.
- A per-repository stratified Phase 2 vs Phase 4 comparison.
- One view of how L\* and throughput depend on the quota.

---

## 4. Arithmetic

```
weighted = 0.10×8.5 + 0.10×8.8 + 0.15×8.9 + 0.10×9.2 + 0.10×8.8 + 0.20×9.3 + 0.10×9.5 + 0.15×9.0
         = 0.850 + 0.880 + 1.335 + 0.920 + 0.880 + 1.860 + 0.950 + 1.350
         = 9.025
cap      = min(scores) + 0.5 = 8.5 (A1) + 0.5 = 9.0
overall  = min(9.025, 9.0) = 9.0
```

Verdict: **NOT_CONVERGED**. Every §4 condition fails (see §0).

---

## 5. Defects

### 5.1 Blocking defects

| ID | Class | Where | Description | Filed by | Status |
|---|---|---|---|---|---|
| **D001** | **D-GATE** | `sections/01_introduction.tex:229–230` (p4); `sections/08_appendices.tex:8–11` (p42); `sections/08_appendices.tex:191–195` (p45) | G1 fails on a cold build. Tectonic prints 5 `warning:` Underfull `\hbox` lines from TeX pass 1, while references are unresolved; see §2 for the lines. The final log is clean. Fix: remove the `\mbox` at 08:9 and reword the 01:229 and 08:191–192 paragraphs, then confirm with a cold build. | opus | **open** |

**Checked and not found:**
- **D-BOX:** the final `main.log` has no overfull or underfull box.
- **D-LOG:** the final log has no warning, no undefined or multiply defined reference or citation, no missing character and no rerun request.
- **D-OVERLAP:**
  - No collisions at 300 dpi or 600 dpi.
  - Nothing extends beyond the 6.5 in tier or into the running head. Table 16 is set at `\tkwidewidth − 1pt`.
  - Near-misses are logged as F23 and F25.
- **D-HONESTY:** the statement is exact, and the paper has no plates. 07:45 states that no hardware was ordered or built, and no existence verbs describe series hardware.
- **D-FACT and D-CITE:** outside this seat's trace scope, and none seen in passing.
  - The "45–80 Green regime" wording at 06:150 traces to the paper's own 45–80 policy band (03:115).
  - It is therefore logged as a term issue (F29), not a D-FACT.

### 5.2 Non-blocking findings

| ID | Sev | Axis | Page | Location | Finding | Fix |
|---|---|---|---|---|---|---|
| F01 | minor | A1 | 3, 5–7, 9–10, 12, 16, 19, 23, 27, 30 | 03:55, 06:9, 02:26, 04:145, 01:28, 01:227, 06:150, 03:47, 04:148, 03:89 | 39 lines at ≥1.8× the natural word space (97 at ≥1.6×); worst 2.08× | Reword or re-tie; re-measure (§6) |
| F02 | minor | A1 | 2, 6, 7, 21, 34 | 01:15, 02:45, 03:13, 05:60, 07:54; `main.tex:20` | Undefined-BehaviorSanitizer, Mu-JoCo, Ap-ple, In-variant, Invari-ant | Add the names to `\hyphenation` |
| F03 | minor | A1 | 23, 33, 8, 34, 12 | 05:147, 07:35, 03:20, 07:54, 03:186 | Breaks after "=" and before a flag; `$K = 20$-turn` | `\mbox`, `~`, rephrase |
| F04 | minor | A1 | 21 | 05:76–82 | Table 6 mixes decimals within `S` columns | One `table-format` per column |
| F05 | trivial | A1 | 22, 25, 26 | 05:106, 05:183, 05:225 | Spanning "(min)" row has no `\cmidrule` | `\cmidrule(lr){…}` or a unit in each header |
| F06 | trivial | A1 | 35, 42, 45 | 07:65, 08:9, 08:191 | `Section~\ref` next to `\cref`: inconsistent link spans | `\cref` / `\crefrange` |
| F07 | minor | A1 | 38, 40, 41, 42 | `../../_design_system/master_references.bib:611`, `:500`, `:406`, `:306` | Sentence-casing damages names and post-"?" capitals | Brace the affected words |
| F08 | trivial | A1 | 36, 39 | refs [7], [8], [9], [31], [40] | URL break after "https:"; volume split; URL and "arXiv preprint" both printed; lone "URL" at page foot | Series-level bst/bib cleanup |
| F09 | trivial | A1 | 36–37 | refs [4], [5], [10]–[22] | Same boilerplate note printed 15 times | Shorten, or state once |
| F10 | trivial | A1 | (log) | 08:61, 08:202 | Deprecated `table-space-text-post` | `table-space-text-after` |
| F13 | minor | A2 | 44–45 | 08:138–160, 08:164 | Event key separated from Table 14 by Table 15; no space after it | Put the key inside the longtable |
| F14 | minor | A2 | 47 | 08:244–251, 08:253 | Minipage and `\medskip` give asymmetric code spacing | Remove both; let display spacing apply |
| F15 | minor | A2 | 8, 18, 28, 31, 46 | 06:21, 08:202 (row 08:218), 03:28, 04:91, 06:163 | Cramped text tables: one-word cell lines, ≈110-character lines, rows unseparated, a row missing its descriptor | Restructure; `\addlinespace` |
| F16 | trivial | A2 | 8, 10, 31, 46 | — | Short pages (2–4 lines; ≈1 in on p46) | Content edits only |
| F17 | trivial | A2 | 24, 44 | 05:159–166 (Fig 4 float), Table 14 (Appendix C) | Centred float page; narrow longtable grouped by whitespace only | Shorter caption; light group rules |
| F18 | minor | A3 | 29 | 06:55; 06:87, 06:89, 06:106, 06:107 | Markers inherit rounded corners: the Carbon square renders as a circle and the Opus triangle is rounded | Add `sharp corners` to each marker |
| F19 | minor | A3 | 3, 29 | 01:96, 01:142, 01:146, 01:168; 06:69, 06:77, 06:80, 06:135 | Serif maths inside Inter diagrams | Inter maths or text in TikZ |
| F20 | trivial | A3 | 29 | 06:91 | "HTTP" / "429" line break | `HTTP~429` |
| F21 | trivial | A3 | 29 | 06:108 | "(Eq.~8)" hard-coded | Label reference |
| F22 | trivial | A3 | 29 | 06:142 | Caption sentence is design-system meta | Delete |
| F23 | trivial | A3 | 24 | `figures/fig4_campaign.py:255–260` | "Carbon" label 1.5 pt from the ≥2 h guide | Move `xytext` at least 3 pt |
| F24 | trivial | A3 | 24 | `figures/fig4_campaign.py:71`, `:266` | Unexplained bold rows (Phase 2, Phase 4) | Explain in the caption or drop the bold |
| F25 | trivial | A3 | 14 | 03:196–199; `figures/fig2_rpm.py:112` | Caption repeats in-plot labels; ≈6 pt gutter between panels | Trim; nudge the label |
| F26 | trivial | A3 | 24 | 05:162 | Caption jargon ("dossier", "printed table quantiles", "MECE") | Plain words |
| F27 | trivial | A3 | 13 | 03:152 | "Panel A/B" vs lowercase panel letters | Lowercase |
| F28 | minor | A5 | 10, 21 | 03:87, 05:56 | Sentences of ≈60 words; mean ≈26 words | Split |
| F29 | trivial | A5 | 30 | 06:150 vs 04:83 and 03:115 | "45–80 Green regime" merges the Green regime and the policy band | "within the 45–80 policy band" |
| F30 | trivial | A5 | 34 | 07:54 | "variables … as~1" | "set each variable to 1" |
| F31 | trivial | A5 | 1 | 00:28 | "prove" not scoped to the model | "prove, within the §3 model," |
| F32 | trivial | A5 | 34 | 07:53 | Two parentheticals side by side | Rephrase |
| F33 | minor | A4 | 27–31 | §6 opening (06:9) | Second thread is weakly tied to the capacity model | Frame §6 as an application of the §3 bound |
| F34 | trivial | A4 | — | 00:29, 05:161, 05:168, 05:186, 07:35 | 26.66 min median repeated five times | State once; refer back |
| F35 | minor | A8 | 25–26, 33 | 05:201, 07:35; Tables 8–9 | Confounded observational contrast; no intervals | Stratify; bootstrap intervals |
| F36 | trivial | A6 | — | `evidence/`, `literature/`, `outlines/` | Directories empty; traces rely on scripts and external repositories | Add telemetry extracts |

F11 and F12 were withdrawn before filing: on source inspection, 08:54 spaces `\times` correctly, and the 07:36 path break follows a deliberate `\allowbreak`.

---

## 6. Loose-line measurement

**Method:**
- PyMuPDF character boxes from `main.pdf` (read-only).
- **Natural word space:** the median gap in the ragged-right bibliography, pp. 36–42, set in Libertinus Serif: **0.250 em** (n = 2589).
- **Lines measured:** every full-measure line of 11 pt Libertinus Serif Regular or Italic body text. Both edges sit on the 4.6 in measure (140.4–471.6 pt), and each line has at least 3 gaps.
- **Ratio:** median gap ÷ natural space.
- **Sample:** 719 lines; median ratio **1.20×**.

| Ratio ≥ | 1.5× | 1.6× | 1.7× | 1.8× | 1.9× |
|---|---|---|---|---|---|
| Lines | 146 | 97 | 61 | 39 | 27 |

Lines at ≥1.6× / ≥1.8× / lines analysed, per page:
- p2 1/0/29, p3 5/4/14, p4 2/0/33, p5 6/4/30, p6 6/3/32, p7 7/3/31
- p9 3/2/25, p10 7/3/25, p11 2/0/26, p12 5/1/33, p13 1/0/11, p14 4/1/7
- p15 2/1/23, p16 6/3/17, p17 2/1/17, p19 3/3/28, p21 1/0/17, p22 1/0/9
- p23 4/2/29, p25 1/1/19, p26 3/0/19, p27 5/2/28, p29 1/0/12, p30 4/3/28
- p31 2/0/12, p32 3/0/26, p33 1/0/29, p34 3/1/26, p35 2/0/32, p45 3/1/9, p47 1/0/7

The maximum, 2.08×, stays just under the Underfull threshold, which matches the clean final log.

Worst lines:

| # | Page | Ratio | Line (as set) | Source |
|---|---|---|---|---|
| 1 | 9 | 2.08× | "Comparing a peak unpinned Verification Lane worker (2426.5 MiB," | 03:55 |
| 2 | 27 | 2.07× | "section defines our Role-Specialized Multi-Family PaperOrchestra for a" | 06:9 |
| 3 | 5 | 2.06× | "fragmentation via virtual-memory PagedAttention with copy-on-write" | 02:26 |
| 4 | 17 | 2.04× | "1. Malformed tool-call terminations: 25/53 failures (47.2 %), caused by" | 04:145 |
| 5 | 3 | 2.04× | "alongside automated research systems [25, 26], show that specialized" | 01:28 |
| 6 | 30 | 2.03× | "added 8 Carbon auditors, reaching 48 pure-LLM agents (26 Neon," | 06:150 |
| 7 | 3 | 2.03× | "Figure 1 summarizes this unified architecture, and the monograph" | 01:227 |
| 8 | 15 | 2.01× | "copies (git clone --local or git archive) are logged in 336/606" | §4, Invariant 2 |
| 9 | 9 | 2.00× | "cesses run OpenCASCADE/CadQuery tessellation, MuJoCo physics" | 03:47 |
| 10 | 19 | 1.99× | "4. Truncations and deprecated-model errors: 3/53 response truncations" | 04:148 |

---

## 7. Float placement

Each entry is float page / first-reference page. Every float lands on its first-reference page or the next.

| Float | Pages | Float | Pages | Float | Pages |
|---|---|---|---|---|---|
| Fig 1 | 3/3 | T3 | 18/17 | T11 | 31/30 |
| Fig 2 | 14/13 | T4 | 18/17 | T12 | 43/42 |
| Fig 3 | 20/19 | T5 | 20/19 | T13 | 43/42 |
| Fig 4 | 24/23 | T6 | 21/21 | T14 | 44/44 |
| Fig 5 | 29/29 | T7 | 22/21 | T15 | 45/45 |
| T1 | 8/8 | T8 | 25/25 | T16 | 46/46 |
| T2 | 13/12 | T9 | 26/25 | T17 | 47/46 |
| | | T10 | 28/27 | | |

---

## 8. Page-by-page log (pages 1–47, all inspected)

| p | Content | Observations |
|---|---|---|
| 1 | Title block, running head, subtitle, meta row, abstract, keywords | Clean. "prove" (00:28, F31). |
| 2 | Honesty box (`\tkhardwarestatement[monograph]`); §1 opens | "Undefined-BehaviorSanitizer" broken inside the name (01:15, F02); 1 loose line |
| 3 | Fig 1 hero (TikZ), first cited here | Serif maths in an Inter diagram (F19); 5 lines ≥1.6×, including 01:28 at 2.04× and 01:227 at 2.03× (F01) |
| 4 | Contributions 1–5 | Items 1 and 4 loose. Item 1 (01:229) is a D001 site. |
| 5 | §2.1–2.2 | 6 loose lines; 02:26 at 2.06× |
| 6 | §2 continued | "Mu-JoCo" (02:45, F02); 6 loose lines |
| 7 | §2 ends; §3 opens | "Ap-ple" (03:13, F02); 7 loose lines |
| 8 | Table 1 (text table) | `sysctl` / `-n` break (03:20, F03); rows unseparated (F15); ≈2 lines short (F16) |
| 9 | Eqs 1–3 | Equations clean. Worst loose line in the paper (03:55, 2.08×); 03:47 at 2.00×. |
| 10 | Eq 4; sensitivity bullets | 03:89 bullet loose (7 lines ≥1.6× on the page); 3–4 lines short (F16) |
| 11 | Eqs 5–7 | 2 loose lines |
| 12 | Proposition 1 and proof | "$K = 20$-turn" (03:186, F03); 5 loose lines |
| 13 | Table 2; §4 opens | "Panel A/B" in the caption (03:152, F27) |
| 14 | Fig 2; Invariant 1 | ≈6 pt gutter label; caption repeats in-plot labels (F25) |
| 15 | Invariant 2 | One line at 2.01× |
| 16 | Code display; Invariant 3 | 6 loose lines |
| 17 | Invariant 4 | 04:145 at 2.04× |
| 18 | Tables 3 (text) and 4 | Table 3 rows unseparated (F15) |
| 19 | §4 ends; §5 and §5.1 open | 04:148 at 1.99×; 3 lines ≥1.8× |
| 20 | Float page: Fig 3 and Table 5 | Fig 3 is dense but has no collisions; Table 5 notes a–e |
| 21 | Table 6 | Mixed decimals (F04); "In-variant 4" (05:60, F02) |
| 22 | Table 7 | Unit row without a rule (F05) |
| 23 | §5 text | "τ =" ends a line (05:147, F03); ≈2 lines short |
| 24 | Float page: Fig 4 | Centred vertically (F17); "Carbon" 1.5 pt from the guide (F23); bold rows (F24); 7-line caption with jargon (F26) |
| 25 | Table 8 | Unit row (F05) |
| 26 | Table 9 | Unit row (F05) |
| 27 | §6 and §6.1 | 06:9 at 2.07× |
| 28 | Table 10 | Cells broken into one-word lines (F15) |
| 29 | Fig 5 | Marker shapes (F18); "HTTP" / "429" (F20); serif maths (F19); literal "Eq. 8" (F21); meta caption (F22) |
| 30 | Wave bullets; §6.3 | 06:150 at 2.03×, plus the term merge (F29) |
| 31 | Table 11; display after "Let" (06:191) | 2–3 lines short (F16) |
| 32 | Eq 8; §7 and §7.1 | Clean |
| 33 | §7.1 | "n =" ends a line (07:35, F03) |
| 34 | Playbook list | "In-variant 1" and "Invari-ant 2" (07:54, F02); `python` / `-B` (07:54, F03); "Eq. (2) (4–6…" (07:53, F32) |
| 35 | §7.3; unnumbered ethics, LLM-use and reproducibility statements | "Section 6" links only the number (07:65, F06) |
| 36 | References begin | [7] URL broken after "https:"; [8] and [9] volume split (F08); boilerplate notes (F09) |
| 37 | References | Boilerplate notes (F09) |
| 38 | References | [26] "Agent laboratory" (F07) |
| 39 | References | [31] URL plus "arXiv preprint"; [40] "URL" alone at the page foot (F08) |
| 40 | References | [47] "? quantifying" (F07) |
| 41 | References | [58] "? a look" (F07) |
| 42 | [63] "? a critical survey" (F07); Appendices A and B | 08:8–11 is a D001 site; the `\mbox` "Sections 1–7" link span (08:9, F06) |
| 43 | Float page: Tables 12 and 13 | Table 13 notes have loose lines |
| 44 | Appendix C; Table 14 (longtable) | Narrow and centred; groups separated by whitespace only (F17) |
| 45 | Table 15; Table 14 event key; Appendix D | Key detached from Table 14 (F13). 08:191–195 is a D001 site. `@pytest.mark.` / `xfail` breaks at the `\allowbreak`. |
| 46 | Table 16 | ≈110-character lines; flush continuations; `robotics-builds` row lacks a descriptor (F15); ≈1 in short (F16) |
| 47 | Table 17 font report; regeneration commands | Asymmetric spacing from the minipage and `\medskip` (F14). Table 17's grey small-caps header comes from the sty. |

---

## 9. Scorecard (`tk-scorecard/1`, Opus seat contribution)

```json
{
  "schema": "tk-scorecard/1",
  "paper": "tk2026p03",
  "commit": "181f51da3daaa14862d1387014be26ce0ac126b4",
  "pass": 3,
  "panel": {
    "author_family": "undisclosed-to-seat",
    "seats": [
      {"seat": "opus", "model_family": "gemini"},
      {"seat": "neon", "model_family": "undisclosed-to-seat"},
      {"seat": "carbon", "model_family": "undisclosed-to-seat"},
      {"seat": "reviewer2", "model_family": "undisclosed-to-seat"}
    ]
  },
  "pregate": {
    "G1": {"pass": false, "detail": "Cold build (no aux/bbl/out, as at any commit): tectonic --keep-logs main.tex exits 0 but prints 5 'warning:' Underfull hbox lines from TeX pass 1 (sections/01_introduction:230 x2, sections/08_appendices:11, sections/08_appendices:195 x2); final main.log matches 0 G1 patterns; a warm rebuild prints none."},
    "G2": {"pass": true, "detail": "Figs 2-4 vector PDF at 6.5 in via \\tkwidegraphic, no scale/height (03:195, 05:20, 05:160); Figs 1 and 5 inline TikZ at the 6.5 in tier (mirrors 6.5x3.25 and 6.5x3.30 in); 0 rasters in main.pdf; PNG mirrors 3900 px (600 dpi) RGB without alpha; no JPEG."},
    "G3": {"pass": true, "detail": "0 G3-pattern matches in .tex/.bib/.json/.sty (reviews/ excluded) and in main.pdf and figures/*.pdf metadata."},
    "G4": {"pass": true, "detail": "0 banned or leakage terms outside quotations, code and bibliography."},
    "G5": {"pass": true, "detail": "Only tk colour tokens; every figure PDF Creator begins tk_plot_style 1.0; 6366F1, 8B5CF6, FBF9F5 absent."},
    "G6": {"pass": true, "detail": "tkhonesty box with \\tkhardwarestatement[monograph] on p2, before section 1; no plates."},
    "G7": {"pass": true, "detail": "66 labels; every fig/tab/inv/eq/prop/app label cited; 0 undefined or duplicate; no \\tkplaceholder."},
    "G8": {"pass": true, "detail": "python3 tk_plot_style.py --audit exit 0: 73 checks, 0 failed."},
    "G9": {"pass": true, "detail": "validate_bib.py exit 0 (255 entries); 67/67 cited keys in the master bibliography."},
    "G10": {"pass": true, "detail": "Table 17 lists Libertinus Serif, Libertinus Serif Display, Inter, Inconsolata, Libertinus Math; all embedded, 0 Type 3; no 'not found' Info line."}
  },
  "axes": {
    "A1": {
      "owner": "opus",
      "score": 8.5,
      "findings": [
        {"where": {"file": "sections/03_two_lane_capacity_model.tex", "line": 55, "page": 9}, "note": "Recurring loose lines: 39 full-measure lines at >=1.8x natural word space (97 at >=1.6x); worst 2.08x here; also 06:9, 02:26, 04:145, 01:28, 01:227.", "deduction": 0.6},
        {"where": {"file": "main.tex", "line": 20}, "note": "Hyphenated names: Undefined-BehaviorSanitizer p2 (01:15), Mu-JoCo p6 (02:45), Ap-ple p7 (03:13), In-variant p21 (05:60), In-variant/Invari-ant p34 (07:54); hyphenation list lacks them.", "deduction": 0.2},
        {"where": {"file": "sections/05_empirical_scaling_evaluation.tex", "line": 147, "page": 23}, "note": "Inline relation and flag breaks: tau = (05:147), n = (07:35 p33), sysctl/-n (03:20 p8), python/-B (07:54 p34), $K = 20$-turn (03:186 p12).", "deduction": 0.2},
        {"where": {"file": "sections/05_empirical_scaling_evaluation.tex", "line": 76, "page": 21}, "note": "Table 6 S columns mix decimals (1.75/85.2/100.1) and braced cells (05:76-82).", "deduction": 0.15},
        {"where": {"file": "sections/05_empirical_scaling_evaluation.tex", "line": 106, "page": 22}, "note": "Tables 7-9 spanning (min) unit row without cmidrule (05:106, 05:183, 05:225).", "deduction": 0.1},
        {"where": {"file": "sections/07_limitations_and_conclusion.tex", "line": 65, "page": 35}, "note": "Manual Section~\\ref beside \\cref gives inconsistent link spans (also 08:9, 08:191).", "deduction": 0.05},
        {"where": {"file": "../../_design_system/master_references.bib", "line": 611, "page": 38}, "note": "Bibliography sentence-casing: [26] Agent laboratory, [47] ? quantifying (:500), [58] ? a look (:406), [63] ? a critical survey (:306); [7] URL break after https:; [40] orphan URL p39; 15 repeated boilerplate notes.", "deduction": 0.2}
      ],
      "to_reach_10": "Hyphenation exceptions; reword the loose paragraphs in section 6 of the report; tie relations and flags; one table-format per Table 6 column; cmidrules under unit spans; \\cref throughout; brace bibliography titles.",
      "weakest_section": "Sections 2-3 (pp. 5-12)"
    },
    "A2": {
      "owner": "opus",
      "score": 8.8,
      "findings": [
        {"where": {"file": "sections/08_appendices.tex", "line": 138, "page": 45}, "note": "Table 14 event key (08:138-160) set as body text; Table 15 (08:164) floats between, so the key lands a page after its table.", "deduction": 0.4},
        {"where": {"file": "sections/08_appendices.tex", "line": 244, "page": 47}, "note": "Minipage (08:244-251) and \\medskip (08:253) give asymmetric code-block spacing (13.0/4.6 pt vs 13.0/12.1 pt).", "deduction": 0.2},
        {"where": {"file": "sections/06_multi_family_paperorchestra.tex", "line": 21, "page": 28}, "note": "Cramped text tables: Table 10 one-word cell lines; Table 16 (08:202) ~110-character lines, robotics-builds row (08:218) lacks descriptor; Tables 1, 3, 11 rows unseparated.", "deduction": 0.3},
        {"where": {"page": 46}, "note": "Uneven page bottoms: p8, p10, p31 end 2-4 lines short; p46 about 1 in short.", "deduction": 0.2},
        {"where": {"page": 24}, "note": "Fig 4 float page centred with white space above; Table 14 (p44) narrow, groups by whitespace only.", "deduction": 0.1}
      ],
      "to_reach_10": "Keep the event key inside the longtable; drop the minipage and \\medskip; recast Tables 10 and 16; \\addlinespace between multi-line rows; shorter Fig 4 caption; content edits for short pages.",
      "weakest_section": "Appendices C-E (pp. 44-47)"
    },
    "A3": {
      "owner": "opus",
      "score": 8.9,
      "findings": [
        {"where": {"file": "sections/06_multi_family_paperorchestra.tex", "line": 55, "page": 29}, "note": "Fig 5 inline markers inherit rounded corners=2pt from card: Carbon square (06:89, 06:107) renders as a circle like Neon's; Opus triangle (06:87, 06:106) rounded; breaks shape redundancy and consistency with Figs 1, 3, 4.", "deduction": 0.4},
        {"where": {"file": "sections/01_introduction.tex", "line": 96, "page": 3}, "note": "Serif Libertinus Math inside Inter TikZ labels (01:96, 01:142, 01:146, 01:168; Fig 5 06:69, 06:77, 06:80, 06:135), unlike Inter mathtext in the data figures.", "deduction": 0.25},
        {"where": {"file": "sections/06_multi_family_paperorchestra.tex", "line": 91, "page": 29}, "note": "Fig 5: HTTP/429 line break (06:91); hard-coded Eq. 8 (06:108); design-system meta sentence in the caption (06:142).", "deduction": 0.2},
        {"where": {"file": "figures/fig4_campaign.py", "line": 255, "page": 24}, "note": "Fig 4b Carbon label 1.5 pt from the >=2 h guide (near-collision); unexplained bold Phase 2/4 rows (EMPH, lines 71 and 266).", "deduction": 0.15},
        {"where": {"file": "sections/03_two_lane_capacity_model.tex", "line": 196, "page": 14}, "note": "Fig 2 caption repeats in-plot labels; ~6 pt gutter label (figures/fig2_rpm.py:112); Fig 4 caption jargon (05:162); Table 2 caption Panel A/B (03:152).", "deduction": 0.1}
      ],
      "to_reach_10": "sharp corners (or shared marker macros) for Fig 5 markers; Inter maths in TikZ; HTTP~429; label reference for Eq. 8; delete the meta sentence; move the Carbon label >=3 pt off the guide and explain or drop the bold; trim caption repetition and jargon; lowercase panel letters.",
      "weakest_section": "Section 6 (Fig 5)"
    },
    "A4": {
      "owner": "neon",
      "score": 9.2,
      "findings": [
        {"where": {"file": "sections/06_multi_family_paperorchestra.tex", "line": 9, "page": 27}, "note": "Advisory (opus): two threads; section 6 reads as a second paper tied by analogy (07:65).", "deduction": 0.5},
        {"where": {"file": "sections/00_meta_and_abstract.tex", "line": 29, "page": 1}, "note": "Advisory (opus): headline numbers repeated (26.66 min at 00:29, 05:161, 05:168, 05:186, 07:35).", "deduction": 0.3}
      ],
      "to_reach_10": "Frame section 6 as an application of the section 3 bound; state headline numbers once in running text.",
      "weakest_section": "Section 6"
    },
    "A5": {
      "owner": "neon",
      "score": 8.8,
      "findings": [
        {"where": {"file": "sections/03_two_lane_capacity_model.tex", "line": 87, "page": 10}, "note": "Advisory (opus): mean ~26.0 words per sentence (pp. 2-35); ~16 sentences over 45 words, e.g. 03:87 and 05:56 (~60 words).", "deduction": 0.6},
        {"where": {"file": "sections/06_multi_family_paperorchestra.tex", "line": 150, "page": 30}, "note": "Advisory (opus): '45-80 Green regime' merges Green (04:83) with the policy band (03:115); dossier and MECE jargon (05:162, 05:177); 'as~1' (07:54).", "deduction": 0.3},
        {"where": {"file": "sections/00_meta_and_abstract.tex", "line": 28, "page": 1}, "note": "Advisory (opus): 'prove' not scoped to the queueing model.", "deduction": 0.2},
        {"where": {"file": "sections/07_limitations_and_conclusion.tex", "line": 53, "page": 34}, "note": "Advisory (opus): double parenthetical Eq. (2) (4-6 ...).", "deduction": 0.1}
      ],
      "to_reach_10": "Split sentences over 35 words; one name per concept; plain words for dossier and MECE; scope 'prove'.",
      "weakest_section": "Sections 3 and 5"
    },
    "A6": {
      "owner": "carbon",
      "score": 9.3,
      "findings": [
        {"where": {"file": "sections/05_empirical_scaling_evaluation.tex", "line": 162, "page": 24}, "note": "Advisory (opus, no trace run): caption numbers refer to 'dossier values' outside the paper; evidence/, literature/, outlines/ are empty.", "deduction": 0.3},
        {"where": {"file": "sections/03_two_lane_capacity_model.tex", "line": 13, "page": 7}, "note": "Advisory (opus): one host on one date.", "deduction": 0.2},
        {"where": {"file": "sections/05_empirical_scaling_evaluation.tex", "line": 201, "page": 25}, "note": "Advisory (opus): observational Phase 2 vs Phase 4 contrast (disclosed).", "deduction": 0.2}
      ],
      "to_reach_10": "Carbon's spot-check of >=10 claims holds; add raw telemetry extracts to evidence/.",
      "weakest_section": "Section 5"
    },
    "A7": {
      "owner": "carbon",
      "score": 9.5,
      "findings": [
        {"where": {"label": "References"}, "note": "Advisory (opus), provisional: G9 PASS; 67 keys / 181 instances all resolve in the master bibliography; Citation-F1 not computed by this seat; [31] prints URL and 'arXiv preprint' (p39).", "deduction": 0.5}
      ],
      "to_reach_10": "Carbon-verified Citation-F1 >= 0.98 (section 8).",
      "weakest_section": "References"
    },
    "A8": {
      "owner": "reviewer2",
      "score": 9.0,
      "findings": [
        {"where": {"file": "sections/07_limitations_and_conclusion.tex", "line": 35, "page": 33}, "note": "Advisory (opus): Phase 2 (n=47) vs Phase 4 (n=131) observational and confounded (05:201), yet it headlines the abstract (00:29).", "deduction": 0.4},
        {"where": {"file": "sections/07_limitations_and_conclusion.tex", "line": 31, "page": 33}, "note": "Advisory (opus): 100 RPM is an illustrative quota, so L* and the 50x gain are model outputs; single host.", "deduction": 0.4},
        {"where": {"file": "sections/05_empirical_scaling_evaluation.tex", "line": 183, "page": 25}, "note": "Advisory (opus): medians and p90 without intervals (Tables 7-9; Fig 4b inset).", "deduction": 0.2}
      ],
      "to_reach_10": "Bootstrap intervals; per-repository stratified comparison; quota sensitivity of L* and throughput.",
      "weakest_section": "Section 5"
    }
  },
  "citation_f1": {
    "instances": 181,
    "verified": 0,
    "must_cite": [],
    "must_cite_cited": [],
    "precision": 0,
    "recall": 0,
    "f1": 0,
    "fabricated": []
  },
  "defects": [
    {
      "id": "D001",
      "class": "D-GATE",
      "where": {"file": "sections/01_introduction.tex", "line": 229, "page": 4},
      "description": "G1 fails on a cold build: tectonic prints 5 'warning:' Underfull hbox lines from TeX pass 1 (unresolved refs) at sections/01_introduction.tex:229-230, sections/08_appendices.tex:8-11 (\\mbox at 08:9) and sections/08_appendices.tex:191-195 (08:192 long \\texttt). Reword or un-\\mbox these paragraphs; verify with a cold build.",
      "filed_by": "opus",
      "status": "open"
    }
  ],
  "objections": [],
  "overall": {"weighted": 9.025, "cap": 9.0, "reported": 9.0},
  "converged": false,
  "notes": "Opus seat contribution, Round 3. (1) Paths are relative to vol1-multi-agent/p03-two-lane-scaling-paperorchestra/. The paper and _design_system/ are untracked at repository HEAD 181f51da3daaa14862d1387014be26ce0ac126b4, so 'commit' records that HEAD and the reviewed state is pinned by the SHA-256 hashes in section 1 of the report. (2) The coordinator owns 'pass' and the panel families; this seat reports only its own. (3) A4-A8 are advisory and the owning seats' scores supersede them. (4) The citation_f1 block is a PLACEHOLDER: this seat ran no section 8 verification, so zeros mean 'not computed', not 'failed'. Replace it with Carbon's block; A7 then follows from Carbon's exact F1. (5) The Opus seat files no Reviewer-2 objections."
}
```

---

## 10. Notes for the coordinator

- **Cold-build reproduction:**
  1. Copy the paper and `_design_system/` to a clean directory, without `main.aux`, `main.bbl` or `main.out`.
  2. Run `tectonic --keep-logs main.tex`.
  3. The 5 warnings appear in pass 1, and the final log is clean.
  4. The paper's documented command (08:258, `--keep-intermediates`) masks the problem on every run after the first.
- **Untracked paper:** §4 requires convergence at a single commit, so the paper directory must be committed before any pass can converge.
- **Status since Round 2:** none for this seat. Under the blindness rule, no earlier round's files were read.

---

## 11. End-of-pass integrity check

| Check | Result |
|---|---|
| Method | The same command at start, mid-pass and end, run in the paper directory: `find . -path ./reviews -prune -o -type f -print \| LC_ALL=C sort \| xargs shasum -a 256`. `reviews/` is pruned, so it is never entered. |
| Files hashed | 83 at start, 83 mid-pass, 83 at end |
| Start vs end | Byte-identical manifests. The manifest's SHA-256 is `7877c24bf68571598a4c6037f2a584217bb28a2fae1c21b18ac183480e0fe3ba` both times. |
| Mid-pass vs end | Byte-identical |
| §1 paper hashes (13) | 13 of 13 match the end snapshot |
| §1 `_design_system/` hashes (5) | 5 of 5 match the live files |
| Repository | HEAD is still `181f51da3daaa14862d1387014be26ce0ac126b4`, and the paper directory is still untracked |

**Result: UNCHANGED.** No file in the paper directory outside `reviews/` changed during this pass. This report is the only file the seat created in the paper tree; every build and render ran in a scratch copy outside it. **The pass is valid**, and the §0 verdict stands: **NOT_CONVERGED**, overall 9.0.
