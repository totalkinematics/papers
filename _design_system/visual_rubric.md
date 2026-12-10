# Visual and editorial rubric

Total Kinematics Technical Series: 16 papers in 4 volumes. Rubric version 2 (ScienceDirect / Elsevier 5p two-column journal design).

This rubric is the gate every paper passes before release. It assumes the house system:

- `tk_series.sty`: page, type, colour and callouts
- `tk_plot_style.py`: data graphics
- `cad_plate_spec.md`: rendered plates

A paper converges when one blind panel pass, at a single commit, clears the automated pre-gate, finds no blocking defect and scores high on every axis (section 4).

---

## 1. The panel

| Seat | Owns | Reads |
|---|---|---|
| Opus | A1 to A3: design and visuals | the compiled PDF at 100% and 200%, figure sources, plate sidecars |
| Neon | A4 and A5: prose and clarity | the PDF and the `.tex` sources |
| Carbon | A6 and A7: evidence and citations | the PDF, `.tex`, `.bib`, and the robot repositories at the reviewed commit |
| Reviewer-2 | A8: technical rigour, adversarial | everything |

**Blind.**
- Seats review one build and its sources at one commit SHA.
- They do not see the author, the pass number, earlier scorecards, or each other's scores until all four have filed.
- If any source changes during a pass, the pass is void.

**Independent family.** Reviewer-2 comes from a different model family than the paper's author. The scorecard records both.

**Ownership.**
- Only the owning seat scores an axis.
- Any seat may file a blocking defect of any class (section 5).

**Evidence.**
- Every deduction cites a location: page, figure, table, or `file:line`.
- A score of 9.5 or more names what would make it 10, or says "nothing".

---

## 2. Axes and weights

| ID | Axis | Owner | Weight |
|---|---|---|---|
| A1 | Typography and typesetting | Opus | 0.10 |
| A2 | Layout, hierarchy and whitespace | Opus | 0.10 |
| A3 | Figures, plates and data graphics | Opus | 0.15 |
| A4 | Narrative architecture | Neon | 0.10 |
| A5 | Sentence-level clarity and voice | Neon | 0.10 |
| A6 | Evidence fidelity, reproducibility and hardware honesty | Carbon | 0.20 |
| A7 | Citation accuracy and coverage (Citation-F1) | Carbon | 0.10 |
| A8 | Technical rigour and adversarial robustness | Reviewer-2 | 0.15 |

The weights sum to 1.00. Evidence (A6) carries the most weight because nothing else matters if it fails.

---

## 3. Scoring

Scores run from 0 to 10, to one decimal place.

    weighted = Σ weightᵢ × scoreᵢ
    cap      = min(scoreᵢ) + 0.5
    overall  = min(weighted, cap)

The cap stops strong axes from buying back a weak one.

*Arithmetic illustration (not a measured score):*
- A6 = 8.8 and every other axis = 10.
- weighted = 10 − 0.20 × 1.2 = 9.76
- cap = 9.3
- overall = 9.3, so the paper fails.

---

## 4. Convergence

A paper converges when **all four** of the following hold on one blind pass at a single commit:

1. Every pre-gate check passes (section 6).
2. No blocking defect is open (section 5).
3. Every axis scores at least 9.0.
4. The overall score is at least 9.5.

Because of the cap, condition 4 implies condition 3. Both are listed so the scorecard shows which one failed.

---

## 5. Blocking defects

One open blocking defect stops convergence, whatever the scores. A defect stays open until the seat that filed it marks it fixed or withdrawn.

| Class | Definition |
|---|---|
| D-FACT | A number, claim or result that cannot be traced to repository code or data at the reviewed commit, to a derivation in the paper, or to a cited source. Also any number that disagrees with its source. |
| D-CITE | A fabricated citation: the work does not exist, or its DOI, ISBN or URL leads to a different work. Also a real work cited for a claim it does not make. Metadata slips (year, pages, venue) lower precision (section 8) but do not block. |
| D-HONESTY | Text, a figure or a caption that implies series hardware has been ordered, printed, assembled, tested or measured. A plate that breaks section 1 of `cad_plate_spec.md`. A missing or edited `\tkhardwarestatement`. |
| D-BOX | Any overfull or underfull `\hbox` or `\vbox` in the build log. Neither the sty nor a paper may raise `\hfuzz`, `\hbadness` or `\vbadness` to hide one. |
| D-OVERLAP | Text or graphics colliding: labels on labels, labels on data or geometry, leaders crossing. Any element beyond the 7.40 in text measure (`[39.6, 572.4] pt`), into the 16 pt column gutter, or into the running head/footer. |
| D-LOG | Any warning in the final log, an undefined or multiply defined reference or citation, a missing character, or a rerun request. |
| D-GATE | Any pre-gate check failing (section 6). |

---

## 6. Automated pre-gate

The build lane runs these checks before any seat reads. Each one is mechanical and produces a pass or fail with a one-line detail for the scorecard.

| ID | Check | Passes when |
|---|---|---|
| G1 | Build | `tectonic --keep-logs <paper>.tex` exits 0, prints no `warning:` or `error:` line, and leaves a log that matches none of the patterns below. |
| G2 | Figures | Every figure is placed at its native width (`3.59 in` single-column, `4.6 in` centered spanning, or `6.5 in`–`7.40 in` full-width `figure*`; hero 6.5 × 3.25 in, filmstrip 6.5 × 1.3 in). Rasters are at least 300 dpi (hero 600). No JPEG, no alpha, and no `scale=` or `height=` distortion on a plate. |
| G3 | Paths | No absolute or home-relative path in `.tex`, `.bib`, `.json`, sidecars or PDF metadata (pattern below). `\includegraphics` and `\input` paths are relative to the paper's directory; sidecar paths are repository-relative. |
| G4 | Lexicon | No banned word or leakage term (section 10) outside quotations, code and the bibliography. |
| G5 | Palette | The `.tex` uses only the 14 `tk` colour tokens plus the journal chrome tokens in `tk_series.sty` v2.0 (`journalLink`, `journalBand`, `journalCover`, `journalRule`, `journalAmberTint`). Every PDF figure's Creator begins `tk_plot_style`, or the figure is a plate with a sidecar. None of `6366F1`, `8B5CF6` or `FBF9F5` appears anywhere. |
| G6 | Honesty | Verbatim `\tkhardwarestatement` appears before section 1 (either in the Page-1 frontmatter strip via `\tkhonestytext{\tkhardwarestatement}` or in a `tkhonesty` box). Every plate caption contains "digital render" (case-insensitive), and every plate has a complete sidecar (`cad_plate_spec.md`, section 11). |
| G7 | Cross-references | Every figure, table, plate and invariant has a `\label` that the text cites at least once, and no `\tkplaceholder` remains. |
| G8 | Style audit | `python3 tk_plot_style.py --audit` exits 0. |
| G9 | Bibliography | `python3 validate_bib.py` exits 0, and every `\cite` key is in the master bibliography. |
| G10 | Fonts | `\tkfontreport` shows Libertinus Serif, Libertinus Serif Display, Inter, Inconsolata and Libertinus Math. The log has no `tk_series Info: ... not found` line. |

G1 log patterns (Python `re`, matched line by line):

    ^!                    TeX error
    Warning               any LaTeX, package, class or font warning, which
                          covers undefined or multiply defined labels and
                          citations and every rerun request
    Overfull \\[hv]box    D-BOX
    Underfull \\[hv]box   D-BOX
    Missing character     missing glyph (the sty sets \tracinglostchars=2)

There is deliberately no bare `undefined` pattern. The NFSS logs some silent font-shape substitutions as `Info` lines that contain the word, while real undefined references and citations always arrive as warnings.

G3 pattern (Python `re`):

    (^|[\s{(\["'=,/])(/(Users|Volumes|home|root|private|tmp|var|opt|mnt)/|~/|[A-Za-z]:[\\/])

It matches macOS, Linux and temporary-directory roots, `~/`, `file:///` URLs and Windows drive letters. It does not match web URLs, DOIs or relative paths.

Notes:
- **G9 checks form, not existence.** `validate_bib.py` covers syntax, duplicates, required fields, ASCII and path hygiene. Carbon still resolves every cited work (section 8).
- **G10 exists because font fallbacks are silent.** They are logged as `Info`, deliberately not as warnings, so G1 cannot catch them.

---

## 7. Axis guides

### General anchors (all axes)

| Score | Meaning |
|---|---|
| 10 | Exemplary. The seat finds nothing to change; this paper could serve as the series reference for the axis. |
| 9.5 | Release quality. At most two trivial issues that a careful reader would not notice. |
| 9.0 | Strong. A few minor issues; none affects comprehension, trust or the page. |
| 8.0 | A good draft. Recurring minor issues, or one moderate issue. |
| 5.0 | Works, but visibly unfinished: several moderate issues or one serious one. |
| 0 | Absent or disqualifying, for example a blocking defect in this axis's territory. |

### A1 Typography and typesetting (Opus)

- **Faces.** `\tkfontreport` shows the intended faces (G10). There is no faux bold, faux italic or substituted glyph.
- **Body size.** ScienceDirect two-column journal scale: body stays 9/11 pt, abstract and callouts in `\small` (8/10 pt), tables and captions in `\footnotesize` (7.5/9.2 pt), bibliography in 7.2/8.8 pt, as in `tk_series.sty` v2.0. Never use `\fontsize` ad hoc to squeeze text.
- **Dashes.** Ranges take an en dash (`--`), breaks take an em dash (`---`), and maths takes a true minus. A hyphen never stands in for any of them.
- **Units.**
  - Quantities use `\tkqty` and `\tkunit`, with consistent decimals within each table column.
  - Units are upright, with a thin space after the number.
- **Tables.** Booktabs rules only, with no vertical rules. Numeric columns align on the decimal point (siunitx `S`).
- **Maths.**
  - Vectors and matrices are set consistently (`\symbf`, `\symbfit`).
  - Operators and the differential d are upright.
  - Long equations break with `multline` or `split`, never into the margin.
- **Line breaks.** No more than two consecutive hyphenated line ends, no visible rivers at 100%, and no widow or orphan lines.
- **Headings and emphasis.** Headings are in sentence case; any maths in a heading goes in `\texorpdfstring`. Running text is emphasised with italic only.

### A2 Layout, hierarchy and whitespace (Opus)

- **The page grid is untouched.** Fix the content, not the frame. None of the following:
  - geometry, margin or float-parameter changes
  - `\baselinestretch`
  - `\vspace`, `\vskip`, `\enlargethispage` or `\newpage` used to rescue a page
- **Float placement.** Floats use `figure`/`table` (single-column, 3.59 in) or `figure*`/`table*`/`tkplate` (full two-column width, 7.40 in) with `tbp` (never `h` or `H`). Each lands on the page of its first reference or the next.
- **Spanning tier.** Full-width `figure*`/`table*` is used for hero plates, filmstrips, multi-panel figures, and tables with 4+ columns; compact narrow tables sit in a single column.
- **Callouts are rationed.**
  - At most one `\tkkeyfinding` per section.
  - At most one `tkinvariant` or `tkhonesty` box per page.
  - Never a box inside a box.
  - `tkinvariant` is reserved for formal statements that later sections depend on.
- **Hierarchy.** At most three heading levels, and never two headings stacked without text between them.
- **Text flow.** No stretch of two or more pages without running text.
- **Narrow journal margins (`0.55 in` L/R) stay completely clear.** Section numbers sit inline (`1. Introduction`, `1.1. Subsection`). No margin notes and no marginal figures.

### A3 Figures, plates and data graphics (Opus)

- **Data graphics are made with `tk_plot_style.py` at final width** (G5 confirms this).
  - Inter at 7 to 8 pt.
  - 1.2 pt data lines.
  - Series follow the house cycle with its dash patterns.
- **Labels.**
  - Direct labels replace the legend when there are four series or fewer.
  - Every axis is labelled "quantity (unit)".
  - There are no chart titles.
- **Grids** are absent or muted (`tkgrid`, 0.5 pt, dashed), with no top or right spines.
- **Colour-mapped panels** use house maps only, with limits and sign stated and a colorbar with units.
- **Greyscale and colour-blind legibility.** Every series after the first carries its own dash pattern, and plots with seven or more series add markers (`tk_cycler(markers=True)`). The reason: the cycle's worst-case ΔE00 under simulated colour-vision deficiency is 12.1 for five series, 8.5 for six and 5.2 for seven.
- **Plates.**
  - Plates pass every item of the QA checklist in `cad_plate_spec.md`.
  - A paper that discusses geometry shows it in at least one plate.
- **Captions.** The first sentence of every caption states the takeaway. Captions do not repeat the axis labels.
- **Banned figure types.**
  - No software screenshots.
  - No clip-art schematics.
  - No stock or generated illustrations.
  - Diagrams are TikZ in the house styles, or renders of repository geometry.

### A4 Narrative architecture (Neon)

- **Abstract.** It states, in order:
  - the question
  - the approach
  - the main result together with its evidence class (analysis, simulation, automated test, datasheet, literature)
  - the main limitation
- **Contributions.** Each contribution is cross-referenced (`\cref`) to the section that delivers it.
- **Sections.** Every section's first paragraph says what the section is for. Related work positions the paper rather than cataloguing the field.
- **Limitations.** Limitations and hardware status come before the conclusion, which does not restate the abstract.
- **Sibling papers.** They are cited by series key (`tk2026p01` to `tk2026p16`) and never contradicted. Shared material is cited, not repeated.

### A5 Sentence-level clarity and voice (Neon)

- **Terms.** Every term is defined at first use and never renamed: one term per concept. Every acronym is expanded once.
- **Numbers.** Every number carries its unit and its provenance or uncertainty.
- **Hedges** appear only where uncertainty is real, and then they are quantified.
- **No throat-clearing.** No "In this section we will", no rhetorical questions, no "It is worth noting".
- **Sentence length.** Sentences average under 25 words, and none runs over 45 words outside quotations and lists.
- **Lexicon.** No banned words (G4). Evidence-required words appear only with their evidence (section 10).

### A6 Evidence fidelity, reproducibility and hardware honesty (Carbon)

- **Traceability.** Each quantitative claim traces to one of:
  - repository code or data at the reviewed commit
  - a derivation in the paper
  - a citation
- **Evidence class.** Each result names its evidence class: analytical, simulation, automated test, vendor datasheet or literature.
- **Words that imply physical existence never describe series hardware.** These are "measured", "built", "assembled", "printed", "prototype", "field-tested" and "deployed".
- **Simulation settings are reported:** engine and version, timestep, integrator, seeds, and number of runs.
- **Reproducibility.** Commands that regenerate every figure are listed with repository-relative paths, and every plate sidecar is complete.
- **Honesty box.** `\tkhardwarestatement` appears unedited inside `tkhonesty`, and the limitations section names the simulation-to-reality gaps.
- **Spot check.** Carbon traces a uniform random sample of at least ten quantitative claims, or all of them if there are fewer. One failed trace is a D-FACT.

### A7 Citation accuracy and coverage (Carbon)

Scored by Citation-F1 (section 8).

### A8 Technical rigour and adversarial robustness (Reviewer-2)

- **Assumptions** are stated where they are used. Derivations can be checked step by step. Units and dimensions are consistent.
- **Comparisons.** Comparative claims have baselines, and ablations wherever a design choice matters.
- **Statistics.** Simulation results report seeds, run counts and spread adequate to the claim.
- **Sensitivity** to key parameters is shown or bounded.
- **Limits.** Failure modes and threats to validity are named, and claims are scoped to their evidence class.
- **Protocol.** Section 9.

### Axis-specific anchors

| Axis | 10 | 9 | 8 | 5 |
|---|---|---|---|---|
| A1 | Book-grade throughout: intended faces, correct dashes, units and maths, no loose lines | a few loose lines or unit-spacing slips | recurring dash or unit errors; a vertical rule | default-LaTeX look, fallback faces, manual spacing hacks |
| A2 | every float beside its first mention; calm, even pages; hierarchy clear at a glance | one float a page late; one crowded page | several displaced floats; callouts overused | text walls or float pile-ups; hierarchy unclear |
| A3 | each figure makes one point and reads in greyscale and under colour-vision deficiency; plates pass every QA item | minor label spacing; one legend that could be direct labels | figures styled inconsistently; a plate fails one QA item | default plotting look, rainbow maps, screenshots or clip-art |
| A4 | question, contribution, evidence and limits in a straight line; every section earns its place | one section's purpose arrives late | contributions not all traced to sections; some repetition | reads as notes; the argument is hard to reconstruct |
| A5 | plain, exact sentences; one term per concept; no filler | an occasional long sentence or unexpanded acronym | frequent hedging, filler or drifting terms | hype, vagueness, or ambiguity that changes meaning |
| A6 | every number traced; evidence class stated for each result; honesty statement exact | one trace needed a second look but held | several traces missing; evidence classes implicit | claims outrun evidence; no clear path to reproduce |
| A7 | F1 at least 0.98 | F1 at least 0.90 | F1 at least 0.80 | F1 at least 0.50 |
| A8 | assumptions explicit, derivations checkable, every objection resolved or rebutted | minor objections open; none undermines a claim | one major objection open | the central claim is unsupported, or a derivation is wrong |

---

## 8. Citation-F1 (A7)

**Definitions.**
- **Instance.** One pair of a claim and a citation key. A `\cite` with two keys is two instances.
- **Verified instance.** Both of the following hold:
  - The entry resolves by DOI, ISBN or stable URL to a work whose authors, title, venue and year match the entry.
  - The work supports the claim in the citing sentence. Carbon reads the passage; for a book, the cited chapter or section.
- **Must-cite list.** Fixed by Carbon before the pass, drawn from the master bibliography and the paper's subject. It covers:
  - the foundational methods the paper uses
  - the benchmarks and datasets it touches
  - its direct comparators
  - the sibling series papers it depends on
  
  The list is frozen in the scorecard, and any change carries a note.

**Formulas.**

    P  = verified instances / all instances
    R  = must-cite works cited at least once / must-cite works
    F1 = 2PR / (P + R)        (F1 = 0 when P + R = 0)

    score = 10                if F1 ≥ 0.98
          = floor(20 × F1) / 2  otherwise

Compute P, R and F1 exactly, as fractions, from the counts in the scorecard. Floating point can drop a score that sits on a step by half a point. The stored decimals are for reading only. An empty denominator makes its term 0.

So F1 of at least 0.95 scores 9.5, at least 0.90 scores 9.0, and at least 0.80 scores 8.0.

**Hard rules.**
- Any fabricated citation sets A7 to 0 and is a D-CITE.
- A real work cited for a claim it does not make is also a D-CITE.
- Carbon checks every instance; there is no sampling for A7.

---

## 9. Reviewer-2 protocol (A8)

**Objections.**
- Reviewer-2 reads to break the central claim. It files at most five objections, ranked.
- Each objection records:
  - a severity: **major** if it would change a conclusion if valid, **minor** if it weakens one
  - its location
  - the evidence that would resolve it

**Author responses.**
- The author answers each objection with either:
  - **resolved**: the paper changed, with a pointer to where; or
  - **rebutted**: an argument with evidence.
- On the next pass Reviewer-2 marks each answer accepted or keeps the objection open.

**Caps.**
- Any open major objection caps A8 at 8.0.
- Any open minor objection caps A8 at 9.0.

**Each pass.**
- Reviewer-2 files a fresh top five, new or carried over.
- "No objections" is allowed only together with a list of what was attacked and survived.

---

## 10. Smell checklist for papers

Every flourish must orient the reader, carry information or mark structure. If it exists only to show that it could be made, delete it.

| Smell | Looks like | Instead |
|---|---|---|
| Monospace eyebrows | tracked mono kickers above headings ("01 // METHOD") | the heading alone; mono only for code and identifiers |
| Process leakage | prose about how the paper was produced: agent lanes, briefs, tool guardrails, prompts (unless the paper's subject is that process) | the robot, the method, the result |
| Fake telemetry | "VERIFIED", "LIVE" or "PASSING" badges, dashboard mock-ups, check marks without a stated criterion | a table of results with its test criterion |
| Purple aurora | indigo-to-violet gradients (`6366F1`, `8B5CF6`), glows, glass, blurred orbs | white paper, ink, one cobalt accent |
| The "tasteful AI" trap | cream page (`FBF9F5`), Fraunces, Playfair or Cormorant, JetBrains Mono, terracotta accents | the house faces on pure white |
| Fingernail cards | rounded boxes with fat coloured left stripes, nested boxes, grids of identical boxed "features" | whitespace and type; the house callouts used sparingly |
| Emoji and icon décor | emoji or icons in headings, bullets or captions | nothing |
| Performative copy | hype verbs, "It's not just X, it's Y", captions that restate the axes | literal sentences that state the takeaway |

The one ruled callout in the system is `tkinvariant`: a 1.5 pt cobalt rule on a square-cornered tint panel. It is motivated because it marks a formal statement that later sections depend on. Nothing else in the system takes a stripe.

**Banned lexicon (G4).** Case-insensitive, whole word, outside quotations, code and the bibliography:

> delve, tapestry, testament, groundbreaking, revolutionary, cutting-edge, game-changer, game-changing, paradigm shift, seamless, seamlessly, unleash, supercharge, next-generation, world-class, best-in-class, stunning, breathtaking, magical, effortless, effortlessly, pivotal, myriad, holistic, synergy, showcase, boasts, meticulous, meticulously, embark, "it is worth noting", "in the realm of", "plays a crucial role", "navigate the complexities", "in today's"

**Leakage terms (G4).** Lane A, Lane B, pstack, LLM-smell, "as an AI".

**Evidence-required words (judged by Neon, not by the gate).** These may appear only with a number, a citation or a cross-reference in the same sentence:

> robust, efficient, accurate, precise, real-time, lightweight, low-cost, scalable, novel, first, optimal, state-of-the-art, significant (statistical, with the test named)

---

## 11. Iteration rules

1. **Cycle.** Each iteration runs revise → pre-gate → blind pass → scorecard.
2. **Plateau.**
   - Trigger: the overall score rises by less than 0.1 across two consecutive passes (pass n to pass n + 2).
   - Response: before the next pass, rebuild the weakest section from its outline. That means a new structure, not line edits.
   - The weakest section is the one the seats name most often in `weakest_section`. Ties go to the section behind the lowest axis.
3. **Regression.** An axis that falls by 0.5 or more between passes gets a one-line cause in the scorecard, and is fixed before any new work.
4. **No moving goalposts.** Changes to the must-cite list, the lexicon or this rubric are noted in the scorecard and apply from the next pass.

---

## 12. Scorecard

**Storage.** Each pass writes `reviews/<paper>/pass-<n>.json` in the paper's repository.
- Every path inside it is repository-relative; the `relpath` pattern rejects absolute paths.
- The coordinator fills in `pass` after the seats file, so the panel stays blind to it.
- **Checks the schema cannot express:**
  - `overall.weighted` equals the weighted sum.
  - `overall.cap` is the minimum axis score plus 0.5.
  - `overall.reported` is the smaller of the two.
  - The reviewer2 seat's model family differs from `author_family`.
  - `citation_f1` matches its own counts, and the A7 score follows from the exact F1 (section 8).
  - `converged` is true only when section 4 holds.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "tk-scorecard/1",
  "title": "Total Kinematics panel scorecard",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema", "paper", "commit", "pass", "panel", "pregate", "axes",
               "citation_f1", "defects", "objections", "overall", "converged"],
  "properties": {
    "schema": {"const": "tk-scorecard/1"},
    "paper": {"type": "string", "pattern": "^tk2026p(0[1-9]|1[0-6])$"},
    "commit": {"type": "string", "pattern": "^[0-9a-f]{40}$"},
    "pass": {"type": "integer", "minimum": 1},
    "panel": {
      "type": "object",
      "additionalProperties": false,
      "required": ["author_family", "seats"],
      "properties": {
        "author_family": {"type": "string", "minLength": 1},
        "seats": {
          "type": "array", "minItems": 4, "maxItems": 4,
          "items": {
            "type": "object",
            "additionalProperties": false,
            "required": ["seat", "model_family"],
            "properties": {
              "seat": {"enum": ["opus", "neon", "carbon", "reviewer2"]},
              "model_family": {"type": "string", "minLength": 1}
            }
          }
        }
      }
    },
    "pregate": {
      "type": "object",
      "additionalProperties": false,
      "required": ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10"],
      "patternProperties": {"^G([1-9]|10)$": {"$ref": "#/$defs/gate"}}
    },
    "axes": {
      "type": "object",
      "additionalProperties": false,
      "required": ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8"],
      "patternProperties": {"^A[1-8]$": {"$ref": "#/$defs/axis"}}
    },
    "citation_f1": {"$ref": "#/$defs/citation_f1"},
    "defects": {"type": "array", "items": {"$ref": "#/$defs/defect"}},
    "objections": {"type": "array", "maxItems": 5, "items": {"$ref": "#/$defs/objection"}},
    "overall": {
      "type": "object",
      "additionalProperties": false,
      "required": ["weighted", "cap", "reported"],
      "properties": {
        "weighted": {"$ref": "#/$defs/score"},
        "cap": {"type": "number", "minimum": 0.5, "maximum": 10.5},
        "reported": {"$ref": "#/$defs/score"}
      }
    },
    "converged": {"type": "boolean"},
    "notes": {"type": "string"}
  },
  "$defs": {
    "score": {"type": "number", "minimum": 0, "maximum": 10},
    "relpath": {"type": "string", "pattern": "^(?![/\\\\~])(?![A-Za-z]:)\\S+$"},
    "location": {
      "type": "object",
      "additionalProperties": false,
      "minProperties": 1,
      "properties": {
        "file": {"$ref": "#/$defs/relpath"},
        "line": {"type": "integer", "minimum": 1},
        "page": {"type": "integer", "minimum": 1},
        "label": {"type": "string", "minLength": 1}
      }
    },
    "gate": {
      "type": "object",
      "additionalProperties": false,
      "required": ["pass", "detail"],
      "properties": {
        "pass": {"type": "boolean"},
        "detail": {"type": "string"}
      }
    },
    "axis": {
      "type": "object",
      "additionalProperties": false,
      "required": ["owner", "score", "findings"],
      "properties": {
        "owner": {"enum": ["opus", "neon", "carbon", "reviewer2"]},
        "score": {"$ref": "#/$defs/score"},
        "findings": {
          "type": "array",
          "minItems": 1,
          "items": {
            "type": "object",
            "additionalProperties": false,
            "required": ["where", "note"],
            "properties": {
              "where": {"$ref": "#/$defs/location"},
              "note": {"type": "string", "minLength": 1},
              "deduction": {"type": "number", "minimum": 0, "maximum": 10}
            }
          }
        },
        "to_reach_10": {"type": "string"},
        "weakest_section": {"type": "string"}
      }
    },
    "citation_f1": {
      "type": "object",
      "additionalProperties": false,
      "required": ["instances", "verified", "must_cite", "must_cite_cited",
                   "precision", "recall", "f1", "fabricated"],
      "properties": {
        "instances": {"type": "integer", "minimum": 0},
        "verified": {"type": "integer", "minimum": 0},
        "must_cite": {"type": "array", "items": {"type": "string"}, "uniqueItems": true},
        "must_cite_cited": {"type": "array", "items": {"type": "string"}, "uniqueItems": true},
        "precision": {"type": "number", "minimum": 0, "maximum": 1},
        "recall": {"type": "number", "minimum": 0, "maximum": 1},
        "f1": {"type": "number", "minimum": 0, "maximum": 1},
        "fabricated": {"type": "array", "items": {"type": "string"}}
      }
    },
    "defect": {
      "type": "object",
      "additionalProperties": false,
      "required": ["id", "class", "where", "description", "filed_by", "status"],
      "properties": {
        "id": {"type": "string", "pattern": "^D[0-9]{3}$"},
        "class": {"enum": ["D-FACT", "D-CITE", "D-HONESTY", "D-BOX",
                           "D-OVERLAP", "D-LOG", "D-GATE"]},
        "where": {"$ref": "#/$defs/location"},
        "description": {"type": "string", "minLength": 1},
        "filed_by": {"enum": ["opus", "neon", "carbon", "reviewer2", "pregate"]},
        "status": {"enum": ["open", "fixed", "withdrawn"]}
      }
    },
    "objection": {
      "type": "object",
      "additionalProperties": false,
      "required": ["rank", "severity", "where", "objection", "would_resolve", "status"],
      "properties": {
        "rank": {"type": "integer", "minimum": 1, "maximum": 5},
        "severity": {"enum": ["major", "minor"]},
        "where": {"$ref": "#/$defs/location"},
        "objection": {"type": "string", "minLength": 1},
        "would_resolve": {"type": "string", "minLength": 1},
        "response": {"type": "string"},
        "status": {"enum": ["open", "resolved", "rebutted"]}
      }
    }
  }
}
```
