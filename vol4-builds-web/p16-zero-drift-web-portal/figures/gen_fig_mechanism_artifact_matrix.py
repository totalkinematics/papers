"""fig_mechanism_artifact_matrix: eight zero-drift mechanisms against ten artifact classes.

Every cell is derived in code from two declared tables, never placed by hand:

- MECHANISMS: what each mechanism reads, and whether it reads the committed bytes on every
  test or build run ("run") or only when an offline exporter or ingest runs ("export");
  sections/04_zero_drift_mechanisms.tex:133-141, :162-167, :208-226, :232, :249.
- DRIFT: the four drift-catalog gaps whose root cause is "data predates code"
  (sections/05_measured_drift_gaps.tex:126, :140-142, :145). A gap turns an export-time
  square into a hollow triangle; a triangle without an existing mechanism is an error.

The footer is derived from the same cells: the "Inside CI" row lists the CI steps of the
circle cells in each column; the archive columns have no circle, so CI reaches only the
writer code there (sections/05_measured_drift_gaps.tex:126).
"""
import _common as C

STEM = "fig_mechanism_artifact_matrix"
WIDTH = "wide"
TEX = {"file": "sections/04_zero_drift_mechanisms.tex", "lines": "182-187",
       "environment": "figure*", "label": "fig:fig_mechanism_artifact_matrix"}
PROVENANCE = [
    "sections/04_zero_drift_mechanisms.tex:151 and :156: eight mechanisms (rows) against ten "
    "artifact classes (columns); circle = checked against committed bytes on every test or build "
    "run; square = checked only when an offline exporter runs; hollow triangle = committed "
    "artifact predates or violates an existing mechanism; blank = no automated guard; the footer "
    "separates cells exercised inside CI from offline or external steps.",
    "sections/04_zero_drift_mechanisms.tex:133-137: every exported geometry, motion, scene and "
    "benchmark artifact must record a commit; validate_commit_sha() (^[0-9a-f]{40}$) runs in "
    "Model.__init__(), Model.write() and write_motion(); an AST test covers all five exporters; "
    "the test rejects the 7-character '167fc7e'. :219: kinebench.mjs requires --repo or a "
    "40-character lowercase --commit at ingest.",
    "sections/04_zero_drift_mechanisms.tex:141: export_robot.py --motion-only and "
    "export_scene.py refuse to write unless the source commit and link list match the committed "
    "public/tk1/model.json (lock cells on tk1 motion and scene; the tk1 model is the reference).",
    "sections/04_zero_drift_mechanisms.tex:162-167 (table :165-198): fidelity checks and "
    "triangle/byte budgets of all five exporters run in the owning robot repository when an "
    "exporter runs; they are export-time guarantees, not CI checks over committed archives.",
    "sections/04_zero_drift_mechanisms.tex:208-210: Blob.write_gzip() writes RFC 1952 header "
    "byte 9 as 0x03, with a unit test; :96-112: nine archives (tk1 model and motion, hand1, "
    "glove1 and dog1 model and motion, scene), all carrying OS=0x13.",
    "sections/04_zero_drift_mechanisms.tex:217-221: kinebench.ts re-runs buildKineBenchTasks() "
    "during astro build and aborts on any mismatch with src/data/kinebench.json.",
    "sections/04_zero_drift_mechanisms.tex:232 and :249: astro:build:done hashes the inline "
    "scripts of the built pages into dist/_headers; sections/04_zero_drift_mechanisms.tex:237: "
    "Check 1 verifies the headers over HTTP.",
    "sections/04_zero_drift_mechanisms.tex:224-225: six brand SVGs pinned by SHA-256 in "
    "scripts/test_tkmodel.py; the sibling byte-for-byte test skips in isolated CI checkouts.",
    "sections/04_zero_drift_mechanisms.tex:226: the legacy-name test scans README.md, src/ and "
    "scripts/ for retired names (names only; public/ lies outside it).",
    "sections/05_measured_drift_gaps.tex:126 and :140-145: G1 (tk1 manifests record the 7-char "
    "'167fc7e'), G2 (scene.json 154 commits older than tk1), G3 (kinebench.json lacks a source "
    "block), G5 (all 9 .bin.gz carry OS=0x13) are the four 'data predates code' gaps; CI runs "
    "only code-level tests on the writer, not data-level validators on public/.",
    "sections/05_measured_drift_gaps.tex:146 and :151: G6 (12 hand-typed site.ts values, no "
    "check reaches) and G10 (brand sibling byte-equality test skips in isolated CI).",
    "sections/03_system_and_build_dag.tex:73-80: exporters run in each robot repository's Python "
    "environment; kinebench.mjs ingests the JSONL logs; brand SVGs are copied by hand; the 12 "
    "spec facts are authored in src/data/site.ts; CI runs npm run check, npm test, npm run build, "
    "pytest scripts -q and the Playwright checks.",
]
DECISIONS = [
    "Cells are computed from the MECHANISMS and DRIFT tables with asserts (5 circles, 11 "
    "squares, 10 triangles, 54 blanks); a triangle is only allowed where the mechanism already "
    "reaches the artifact at export time, which is exactly the 'data predates code' root cause.",
    "Glyph shape carries the encoding (filled circle, filled square, hollow triangle), so the "
    "matrix survives grayscale and every colour-vision deficiency; colour (bluish green, blue, "
    "reddish purple, Okabe-Ito) is redundant.",
    "Rule-lined table without cell boxes: booktabs-weight top, middle and bottom rules and "
    "hairline row separators; glyphs sit on the mechanism-name line and any annotation sits "
    "centred under its glyph on the subtitle line.",
    "Gap tags sit with what they qualify: G1, G2, G3 and G5 under their cells, G10 on the brand "
    "row (it qualifies the mechanism), G6 in the note line (it qualifies the whole spec column).",
    "G4, G7, G8, G9 and G11 are outside the eight mechanisms and are drawn in the hero plate "
    "and the pin-staleness figure instead.",
    "The hand1, glove1 and dog1 columns each cover model and motion (identical cells); tk1 is "
    "split because the commit lock reaches its motion but not its model.",
    "The footer is derived from the cells: the Inside CI row lists the CI steps behind each "
    "column's circles; the archive columns have none.",
    "The four portal columns are spaced by content: each neighbouring pair sits as close as "
    "its widest same-line entries allow and the remaining width is shared equally, so no two "
    "entries on one line are closer than 0.10 in (more than 1 em at 7 pt).",
]
INSPECTION = {"status": "confirmed", "rounds": 3, "notes": [
    "Round 1 (PNG and a PDF raster): styled runs opened a visible extra gap before '(G10)' "
    "and '(G6)' because widths were measured with hinting at 150 dpi; fixed suite-wide by "
    "unhinted metrics in _common.py. 'CLI ingest' and 'manual copy' sat 0.06 in apart on "
    "the uniform portal grid; fixed by content-based portal column centres.",
    "Round 2: PNG and PDF raster checked at full size: rules, glyph centring on the name "
    "line, tags under glyphs, footer brackets, key and note line are clean; 5 circles, "
    "11 squares, 10 triangles; layout QA reports no problems.",
    "Round 3 (final pass): re-read the 300 dpi PNG after the full suite run; clean. The PDF, "
    "rasterised by macOS Quick Look at the PNG's pixel width and aligned tile by tile (96 px "
    "tiles), differs from the PNG by at most 11.3/255 in mean grey level per tile: "
    "anti-aliasing only, no mark missing or moved.",
]}

# ---------------------------------------------------------------------------
# Data tables (the only hand-entered facts; every glyph is derived from them)
# ---------------------------------------------------------------------------
ARCHIVES = ("tk1_model", "tk1_motion", "hand1", "glove1", "dog1", "scene")
ARCHIVE_FILES = {"tk1_model": 1, "tk1_motion": 1, "hand1": 2, "glove1": 2, "dog1": 2,
                 "scene": 1}                       # .bin.gz archives per column (sec04:96-110)
ARTIFACTS = [  # key, name, qualifier
    ("tk1_model", "tk1", "model"),
    ("tk1_motion", "tk1", "motion"),
    ("hand1", "hand1", None),
    ("glove1", "glove1", None),
    ("dog1", "dog1", None),
    ("scene", "scene", None),
    ("benchmark", "benchmark", "data"),
    ("brand", "brand", "files"),
    ("headers", "headers", "file"),
    ("spec", "spec", "copy"),
]
EXPORT, RUN = "export", "run"
MECHANISMS = [
    {"key": "provenance", "name": "Full-commit provenance",
     "sub": [("40-hex SHA in writers and ingest", "note")],
     "reach": dict({a: EXPORT for a in ARCHIVES}, benchmark=EXPORT), "ci": []},
    {"key": "lock", "name": "Cross-artifact commit lock",
     "sub": [("motion and scene match tk1 model", "note")],
     "reach": {"tk1_motion": EXPORT, "scene": EXPORT}, "ci": []},
    {"key": "fidelity", "name": "CAD-to-simulation fidelity",
     "sub": [("CAD vs. sim checks and budgets", "note")],
     "reach": {a: EXPORT for a in ARCHIVES}, "ci": []},
    {"key": "gzip", "name": "Deterministic gzip",
     "sub": [("header byte 9 written as 0x03", "note")],
     "reach": {a: EXPORT for a in ARCHIVES}, "ci": []},
    {"key": "derivation", "name": "Benchmark copy derivation",
     "sub": [("astro build aborts on any mismatch", "note")],
     "reach": {"benchmark": RUN}, "ci": ["astro build"]},
    {"key": "csp", "name": "Build-coupled CSP hashing",
     "sub": [("inline-script hashes into _headers", "note")],
     "reach": {"headers": RUN}, "ci": ["astro build", "Check 1"]},
    {"key": "brand", "name": "Brand-file hash pinning",
     "sub": [("byte-equality half skipped in CI", "note"), (" (G10)", "ink")],
     "reach": {"brand": RUN}, "ci": ["pytest"]},
    {"key": "legacy", "name": "Legacy-name guard",
     "sub": [("scans README.md, src/ and scripts/", "note")],
     "reach": {"benchmark": RUN, "spec": RUN}, "ci": ["pytest"]},
]
DRIFT = [  # gap, mechanism, artifact columns (root cause: data predates code)
    ("G1", "provenance", ("tk1_model", "tk1_motion")),
    ("G2", "lock", ("scene",)),
    ("G3", "provenance", ("benchmark",)),
    ("G5", "gzip", ARCHIVES),
]
CELL_NOTES = {("legacy", "benchmark"): "names only", ("legacy", "spec"): "names only"}
OFFLINE = {"benchmark": "CLI ingest", "brand": "manual copy", "headers": "none",
           "spec": "hand-typed"}
ARCHIVE_CI = ("none: CI tests writer code only", "honest")
ARCHIVE_OFFLINE = ("manual exports in robot repositories", "body")
GROUPS = [("Exported robot and scene archives", 0, 6), ("Portal data, assets and copy", 6, 10)]

KEY = [
    [("circle", [("checked against committed bytes on every test or build run", "body")]),
     ("square", [("checked only when an offline exporter runs", "body")])],
    [("triangle", [("committed data predates or violates the mechanism", "body")]),
     (None, [("blank: no automated guard", "body")]),
     (None, [("Gn", "ink"), (": measured drift gap (Section 5)", "body")])],
]
NOTE_LINE = [("hand1, glove1 and dog1 each cover model and motion. No mechanism checks the "
              "12 hand-typed spec values ", "note"), ("(G6)", "ink"), (".", "note")]

# ---------------------------------------------------------------------------
# Geometry (inches)
# ---------------------------------------------------------------------------
X0, X1 = 0.06, 6.44
STUB_W = 1.75
MX0 = X0 + STUB_W + 0.05          # first matrix column
GROUP_GAP = 0.08
B = 0.58                          # mean portal column width
A = (X1 - MX0 - GROUP_GAP - 4 * B) / 6.0   # archive column width
P0 = MX0 + 6 * A + GROUP_GAP      # left edge of the portal group
PORTAL_EDGE = 0.02                # portal text inset from the group edges
MIN_GAP = 0.10                    # least space between neighbouring column entries (1 em+)
PC = []                           # portal column centres, set by portal_centres()
RH = 0.30                         # matrix row height
FOOT_H2 = 0.30                    # footer row with two lines
FOOT_H1 = 0.18                    # footer row with one line
GLYPH = {"circle": 6.0, "square": 5.3, "triangle": 6.6}
MEW = 0.9


def cap(size=7.0):
    return C.CAP * size * C.PT


def desc(size=7.0):
    return C.DESC * size * C.PT


def lead(size=7.0):
    return C.LEAD * size * C.PT


def col_x(i):
    """Centre of artifact column i."""
    if i < 6:
        return MX0 + A * (i + 0.5)
    assert len(PC) == 4, "portal_centres() has not run"
    return PC[i - 6]


def col_span(i0, i1):
    """(left, right) of a column group: archives (0, 6) or portal (6, 10)."""
    assert (i0, i1) in ((0, 6), (6, 10)), (i0, i1)
    return (MX0, MX0 + 6 * A) if i0 == 0 else (P0, X1)


def portal_rows(cells, ci):
    """Every text line that falls in the portal columns: [{column: (text, style)}]."""
    cols = [(i, a, name, qual) for i, (a, name, qual) in enumerate(ARTIFACTS) if i >= 6]
    rows = [{i: (name, "head") for i, a, name, qual in cols},
            {i: (qual, "note") for i, a, name, qual in cols if qual}]
    for m in MECHANISMS:
        row = {}
        for i, a, name, qual in cols:
            cell = cells.get((m["key"], a))
            note = cell and (cell[1] or CELL_NOTES.get((m["key"], a)))
            if note:
                row[i] = (note, "ink" if cell[1] else "note")
        rows.append(row)
    for k in (0, 1):
        rows.append({i: (ci[a][k], "body") for i, a, name, qual in cols if len(ci[a]) > k})
    rows.append({i: (OFFLINE[a], "note" if OFFLINE[a] == "none" else "body")
                 for i, a, name, qual in cols})
    return rows


def portal_centres(fig, rows):
    """Centres of the four portal columns with equal space between neighbouring entries.

    Each pair of neighbouring columns is set as close as its widest same-line pair of
    entries allows, and the space left in the group is shared equally between the three
    pairs; the outer entries sit PORTAL_EDGE inside the group edges."""
    w = {}
    for r in rows:
        for i, (s, st) in r.items():
            w[(id(r), i)] = C.measure(fig, s, st)
    half = {i: max(w[(id(r), i)] for r in rows if i in r) / 2.0 for i in range(6, 10)}
    need = [max((w[(id(r), i)] + w[(id(r), i + 1)]) / 2.0
                for r in rows if i in r and i + 1 in r) for i in range(6, 9)]
    lo, hi = P0 + PORTAL_EDGE + half[6], X1 - PORTAL_EDGE - half[9]
    gap = (hi - lo - sum(need)) / 3.0
    assert gap >= MIN_GAP, gap
    centres = [lo]
    for d in need:
        centres.append(centres[-1] + d + gap)
    assert abs(centres[-1] - hi) < 1e-9
    for r in rows:   # no two entries of one line closer than MIN_GAP, none outside the group
        if not r:
            continue
        xs = sorted((centres[i - 6] - w[(id(r), i)] / 2.0, centres[i - 6] + w[(id(r), i)] / 2.0)
                    for i in r)
        assert xs[0][0] >= P0 + PORTAL_EDGE - 1e-9 and xs[-1][1] <= X1 - PORTAL_EDGE + 1e-9
        assert all(b[0] - a[1] >= MIN_GAP - 1e-9 for a, b in zip(xs, xs[1:])), r
    return centres


def derive_cells():
    keys = [a for a, _, _ in ARTIFACTS]
    mkeys = [m["key"] for m in MECHANISMS]
    cells = {}
    for m in MECHANISMS:
        for a, how in m["reach"].items():
            assert a in keys, a
            cells[(m["key"], a)] = ("circle" if how == RUN else "square", None)
    for gap, mk, arts in DRIFT:
        assert mk in mkeys, mk
        for a in arts:
            # a triangle needs an existing mechanism that reaches the artifact at export time
            assert cells.get((mk, a), (None,))[0] == "square", (gap, mk, a)
            cells[(mk, a)] = ("triangle", gap)
    kinds = [k for k, _ in cells.values()]
    assert (kinds.count("circle"), kinds.count("square"), kinds.count("triangle")) == (5, 11, 10)
    assert 8 * 10 - len(cells) == 54
    # G5 reaches all nine archives (sec04:112)
    g5 = [a for (mk, a), (k, g) in cells.items() if g == "G5"]
    assert sum(ARCHIVE_FILES[a] for a in g5) == 9
    # no mechanism reaches the 12 spec values: the only spec cell is the names-only guard
    assert [mk for (mk, a) in cells if a == "spec"] == ["legacy"]
    return cells


def derive_footer(cells):
    """Inside-CI steps per column, from the circle cells only."""
    ci = {}
    for a, _, _ in ARTIFACTS:
        steps = []
        for m in MECHANISMS:
            if cells.get((m["key"], a), (None,))[0] == "circle":
                for s in m["ci"]:
                    if s not in steps:
                        steps.append(s)
        ci[a] = steps
    assert all(not ci[a] for a in ARCHIVES)      # sec05:126: no data-level check in CI
    assert all(ci[a] for a in OFFLINE)
    return ci


def glyph(ax, x, y, kind):
    size = GLYPH[kind]
    if kind == "circle":
        C.marker(ax, x, y, "circle", size=size, face=C.GREEN, edge=C.GREEN, mew=MEW)
    elif kind == "square":
        C.marker(ax, x, y, "square", size=size, face=C.COBALT, edge=C.COBALT, mew=MEW)
    else:
        C.marker(ax, x, y - 0.006, "triangle", size=size, face=C.PAPER, edge=C.MAUVE, mew=MEW)


def span_bracket(ax, i0, i1, base, text, st):
    """Centred text across columns i0 .. i1 - 1 with a thin bracket rule either side."""
    fig = ax.figure
    left, right = col_span(i0, i1)
    left += 0.03
    right -= 0.03
    cx = (left + right) / 2.0
    w = C.measure(fig, text, st)
    t = C.put(ax, cx, base, text, st, ha="center")
    C.free_text(fig, [t])
    ym = base + C.XH * 7 * C.PT / 2.0
    assert left + 0.12 < cx - w / 2.0 - 0.06, text
    C.line(ax, [(left, ym + 0.025), (left, ym), (cx - w / 2.0 - 0.06, ym)], color=C.SLATE,
           lw=0.5)
    C.line(ax, [(cx + w / 2.0 + 0.06, ym), (right, ym), (right, ym + 0.025)], color=C.SLATE,
           lw=0.5)


def main():
    cells = derive_cells()
    ci = derive_footer(cells)

    # vertical budget (top down)
    top = 0.07
    h_group = cap(8) + desc(8) + 0.035
    h_head = 0.05 + cap() + lead() + desc() + 0.045
    h_rows = 8 * RH
    h_foot = FOOT_H2 + FOOT_H1
    h_key = 0.10 + cap() + 2 * lead() + desc() + 0.055
    fig_h = round(top + h_group + h_head + h_rows + h_foot + h_key, 3)
    fig, ax = C.diagram(WIDTH, fig_h)
    PC[:] = portal_centres(fig, portal_rows(cells, ci))

    gl_base = fig_h - top - cap(8)
    g_rule = gl_base - desc(8) - 0.035
    ch1 = g_rule - 0.05 - cap()
    ch2 = ch1 - lead()
    top_rule = ch2 - desc() - 0.045
    row_tops = [top_rule - k * RH for k in range(8)]
    mid_rule = top_rule - h_rows
    foot_rule = mid_rule - h_foot

    # group labels with their spanning rules
    for label, i0, i1 in GROUPS:
        left, right = col_span(i0, i1)
        w = C.measure(fig, label, "label")
        assert w < right - left, label
        C.free_text(fig, [C.put(ax, (left + right) / 2.0, gl_base, label, "label",
                                ha="center")])
        C.line(ax, [(left + 0.02, g_rule), (right - 0.02, g_rule)], color=C.SLATEDEEP, lw=0.5)

    # stub head and column headers
    C.free_text(fig, [C.put(ax, X0, ch2, "Mechanism", "label")])
    for i, (key, name, qual) in enumerate(ARTIFACTS):
        x = col_x(i)
        if i < 6:   # portal entries are spaced by portal_centres()
            assert C.measure(fig, name, "head") < A - 0.03, name
            assert not qual or C.measure(fig, qual, "note") < A - 0.03, qual
        C.free_text(fig, [C.put(ax, x, ch1, name, "head", ha="center")])
        if qual:
            C.free_text(fig, [C.put(ax, x, ch2, qual, "note", ha="center")])

    # rules
    C.line(ax, [(X0, top_rule), (X1, top_rule)], color=C.INK, lw=0.8)
    C.line(ax, [(X0, mid_rule), (X1, mid_rule)], color=C.INK, lw=0.6)
    C.line(ax, [(X0, foot_rule), (X1, foot_rule)], color=C.INK, lw=0.8)
    for k in range(1, 8):
        y = row_tops[k]
        C.line(ax, [(X0, y), (X1, y)], color=C.HAIR, lw=0.4)

    # rows
    for k, m in enumerate(MECHANISMS):
        b1 = row_tops[k] - (RH - (cap() + lead() + desc())) / 2.0 - cap()
        b2 = b1 - lead()
        C.free_text(fig, [C.put(ax, X0, b1, m["name"], "head")])
        C.free_text(fig, C.put_runs(ax, X0, b2, m["sub"]))
        assert X0 + C.measure(fig, m["name"], "head") < MX0 - 0.05, m["name"]
        assert X0 + C.line_width(fig, m["sub"]) < MX0 - 0.05, m["sub"]
        gy = b1 + cap() / 2.0
        for i, (a, _, _) in enumerate(ARTIFACTS):
            cell = cells.get((m["key"], a))
            if not cell:
                continue
            kind, gap = cell
            x = col_x(i)
            glyph(ax, x, gy, kind)
            note = gap or CELL_NOTES.get((m["key"], a))
            if note:
                st = "ink" if gap else "note"
                assert i >= 6 or C.measure(fig, note, st) < A - 0.03, note
                C.free_text(fig, [C.put(ax, x, b2, note, st, ha="center")])
        for (mk, a) in CELL_NOTES:
            assert (mk, a) in cells

    # footer: inside CI (two lines) and offline or external (one line)
    f1_b1 = mid_rule - (FOOT_H2 - (cap() + lead() + desc())) / 2.0 - cap()
    f1_b2 = f1_b1 - lead()
    f2_b = mid_rule - FOOT_H2 - (FOOT_H1 - (cap() + desc())) / 2.0 - cap()
    C.line(ax, [(X0, mid_rule - FOOT_H2), (X1, mid_rule - FOOT_H2)], color=C.HAIR, lw=0.4)
    C.free_text(fig, [C.put(ax, X0, f1_b1, "Inside CI", "head")])
    C.free_text(fig, [C.put(ax, X0, f1_b2, "on every test or build run", "note")])
    C.free_text(fig, [C.put(ax, X0, f2_b, "Offline or external", "head")])
    span_bracket(ax, 0, 6, f1_b1, *ARCHIVE_CI)
    span_bracket(ax, 0, 6, f2_b, *ARCHIVE_OFFLINE)
    for i, (a, _, _) in enumerate(ARTIFACTS):
        if i < 6:
            continue
        x = col_x(i)
        for s, base in zip(ci[a], (f1_b1, f1_b2)):
            C.free_text(fig, [C.put(ax, x, base, s, "body", ha="center")])
        st = "note" if OFFLINE[a] == "none" else "body"
        C.free_text(fig, [C.put(ax, x, f2_b, OFFLINE[a], st, ha="center")])

    # key
    k1 = foot_rule - 0.10 - cap()
    for r, row in enumerate(KEY):
        base = k1 - r * lead()
        x = X0
        for kind, runs in row:
            if kind:
                half = GLYPH[kind] * C.PT / 2.0 + MEW * C.PT / 2.0
                glyph(ax, x + half, base + cap() / 2.0, kind)
                x += 2 * half + 0.05
            C.free_text(fig, C.put_runs(ax, x, base, runs))
            x += C.line_width(fig, runs) + 0.25
        assert x - 0.25 < X1, x
    nb = k1 - 2 * lead()
    C.free_text(fig, C.put_runs(ax, X0, nb, NOTE_LINE))
    assert X0 + C.line_width(fig, NOTE_LINE) < X1, C.line_width(fig, NOTE_LINE)
    return C.save(fig, STEM)


if __name__ == "__main__":
    main()
    print(C.REPORTS)
