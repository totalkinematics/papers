"""fig_browser_check_matrix: the 23 checks of scripts/checks.mjs against their execution conditions.

Every glyph is derived in code from one declared table, CHECKS, which transcribes the
"Viewport / Mode / Fault" column of Table tab:checks_23 (sections/10_appendix.tex:90-112), the
per-check text of sections/07_browser_verification.tex:31-35 and evidence/dossier.md:229-251.
Rows follow the five functional groups of sections/07_browser_verification.tex:31-35 and keep
their harness numbers.

The side strip draws the failure predicate that every browser check (2-23) shares
(sections/07_browser_verification.tex:16-18, sections/10_appendix.tex:77) and tags the narrow
exemptions on their rows. Cells show coverage only: no CI run log for the pinned commit is
committed (sections/07_browser_verification.tex:110, sections/10_appendix.tex:78), so the
plotting plan's pass/fail colouring does not apply.
"""
import math

import _common as C

STEM = "fig_browser_check_matrix"
WIDTH = "wide"
TEX = {"file": "sections/07_browser_verification.tex", "lines": "39-44",
       "environment": "figure*", "label": "fig:fig_browser_check_matrix"}
PROVENANCE = [
    "sections/07_browser_verification.tex:41: rows are the 23 named checks of scripts/checks.mjs, "
    "grouped by function; columns are execution conditions (HTTP-only, viewports from 320x568 to "
    "1440x900, DPR 2, breakpoint widths 899/900/901 px, reduced motion, no-JS, blocked module "
    "scripts, injected WebGL/network faults); a side strip shows the three failure conditions "
    "shared by all 22 browser checks (page error, console error, CSP violation).",
    "sections/07_browser_verification.tex:7 and :11-12: a 1,645-line harness with 23 checks runs "
    "against wrangler dev; Check 1 (headers) uses direct HTTP requests; Checks 2-23 drive headless "
    "Chromium 1.65.1 with SwiftShader at a default 1440x900 viewport unless a check overrides it.",
    "sections/07_browser_verification.tex:16-18: open() attaches pageerror, console.error and "
    "securitypolicyviolation listeners to page.problems, which check() asserts empty after every "
    "check; allow404 is scoped solely to /no-such-page, ignoreProblems solely to load-retried, "
    "dispose-aborts and reveal-fallback; Check 3 is the harness self-test that asserts a 404 is "
    "recorded.",
    "sections/10_appendix.tex:77: every browser check (Checks 2-23) shares the failure predicate of "
    "zero pageerror, zero console.error and zero securitypolicyviolation events outside the "
    "scoped fault-injection hooks.",
    "sections/07_browser_verification.tex:31-35: the five functional groups: security and edge "
    "delivery (1-4), WebGL and network fault injection (5-10, 15-16), responsive layout geometry "
    "(11, 17-18), motion control and progressive enhancement (12, 14, 19-20, 22-23), rendered "
    "contrast and APG carousel accessibility (13, 21).",
    "sections/10_appendix.tex:90-112 (Table tab:checks_23, column 'Viewport / Mode / Fault') and "
    "evidence/dossier.md:229-251: per-check conditions, among them deviceScaleFactor 2 (check 8), "
    "920x480 (10), widths 899, 900 and 901 px (11), reducedMotion reduce (12-14), 1440x600 (17), "
    "390x844 and 320x568 (18), 1440x900 and 390x844 x animated, reduce, no-JS (19), "
    "javaScriptEnabled false + reduce (20), Desktop + 390x844 touch (21), and abort of "
    "**/_astro/*.js, 320x568 and print (23).",
    "sections/10_appendix.tex:92-98 and :104 with evidence/dossier.md:231-237 and :243: the six "
    "fault conditions: missing-asset fetch (3), WEBGL_lose_context lose and restore (5), first "
    "/hand1/model.bin.gz request aborted (6), blur, pointercancel, right-click and buttons 0 "
    "(7, listed as pointer/focus faults), 404 on tk1 model.json and 503 on model.bin.gz (9), "
    "800 ms delay on the hand1 and scene .json files (15).",
    "sections/07_browser_verification.tex:110 and sections/10_appendix.tex:78: the development "
    "report records checks.mjs 23/23 passing at 65bfe3f, but no CI run log for 65bfe3f is "
    "committed; the matrix therefore shows coverage only.",
    "evidence/dossier.md:223: page.problems is asserted empty in check(), with allow404 scoped to "
    "/no-such-page and ignoreProblems only on load-retried, dispose-aborts and reveal-fallback.",
]
DECISIONS = [
    "Every glyph is computed from the CHECKS table with asserts: 42 glyphs (17 default-viewport "
    "rings, 18 set conditions, 7 injected faults), at least one per check, and check 1 is the only "
    "HTTP check with no other cell.",
    "Glyph shape carries the encoding: a hollow slate ring means the check runs at the default "
    "1440 x 900 viewport, a filled blue circle a viewport or mode the check sets itself, a filled "
    "vermilion diamond an injected fault. Shapes differ, so the matrix survives grayscale and every "
    "colour-vision deficiency. The default column is hollow so the conditions each check sets "
    "stand out.",
    "Rows follow the five functional groups of sections/07_browser_verification.tex:31-35 and keep "
    "their harness numbers. Columns are spaced by the measured header widths so that no two header "
    "texts on one line are closer than 0.07 in, with extra space between column groups.",
    "Check 23 names only 320 x 568; the sources do not give the viewport of its script-abort and "
    "print passes, so it has no default-viewport ring. Check 19 runs at 1440 x 900 and 390 x 844 "
    "(animated, reduced, no JavaScript) and check 21's Desktop pass is drawn as the default ring.",
    "Two conditions go beyond the caption's column list because Table tab:checks_23 lists them: "
    "the print-media pass of check 23 and the pointer/focus faults of check 7 (fault column).",
    "The plotting plan colours rows by pass or fail only if a run log for the pinned commit "
    "exists. None is committed, so the figure shows coverage only and says 'pass state not "
    "logged'.",
    "Side strip: one continuous bar over checks 2-23 under the shared failure predicate, with the "
    "exemptions tagged on their rows: allow404 on check 2 (the only browser check that loads "
    "/no-such-page), ignoreProblems on checks 6, 9 and 23, and check 3 as the harness self-test. "
    "The bar is not broken at tagged rows, so the drawing claims no wider exemption than the "
    "source.",
    "Fault descriptions are keyed by check number in a tab grid under the table, which keeps one "
    "glyph per cell; the key for check 3 says its 404 must be recorded, which is why the strip "
    "tags it as the harness self-test. Check 9's and 15's wording is shortened to fit one line "
    "(404 on tk1 model.json and 503 on model.bin.gz; 800 ms delay on hand1/model.json and "
    "scene/scene.json).",
    "The plate is taller than the plan's 21:9 because 23 rows of 7 pt type with group headings and "
    "the key need about 3.8 in.",
]
INSPECTION = {
    "status": "confirmed",
    "rounds": 3,
    "notes": [
        "Round 1 (PNG, 300 dpi, 1950 px): column headers, group labels and their rules, the strip "
        "heading, the bar from the top of check 2 to the bottom rule, the tags on checks 2, 3, 6, 9 "
        "and 23, glyph centring and row hairlines were clean. The closest header pair (899-901 and "
        "390, 0.073 in apart, about three word spaces at 7 pt) reads as two columns. The fault key "
        "was flowed text, so the numbers 5/9 and 6/15 did not line up; it became a tab grid with "
        "right-aligned numbers.",
        "Round 2: fault grid aligned. The PDF was rasterised by Quick Look at 3900 px and checked "
        "quadrant by quadrant: no clipping, collisions or substituted glyphs, same layout as the "
        "PNG. QA reports 0 problems and 0 warnings.",
        "Round 3 (final pass): re-read the 300 dpi PNG after the full suite run; clean. The PDF, "
        "rasterised by macOS Quick Look at the PNG's pixel width and aligned tile by tile (96 px "
        "tiles), differs from the PNG by at most 11.7/255 in mean grey level per tile: "
        "anti-aliasing only, no mark missing or moved.",
    ],
}

# ---------------------------------------------------------------------------
# Data tables (the only hand-entered facts; every glyph is derived from them)
# ---------------------------------------------------------------------------
TS = "\u2009"                     # thin space
TIMES = "\u00d7"
DEFAULT = "1440x900"              # sec07:12: default viewport of every browser check
INJECTED = ("blocked", "fault")
COLUMNS = [  # key, header line 1, header line 2, column group
    ("http", "HTTP", "only", None),
    ("1440x900", "1440", TIMES + TS + "900", "viewport"),
    ("1440x600", "1440", TIMES + TS + "600", "viewport"),
    ("920x480", "920", TIMES + TS + "480", "viewport"),
    ("899-901", "899\u2013901", "wide", "viewport"),
    ("390x844", "390", TIMES + TS + "844", "viewport"),
    ("320x568", "320", TIMES + TS + "568", "viewport"),
    ("dpr2", "DPR", "2", "emulation"),
    ("reduce", "reduced", "motion", "emulation"),
    ("nojs", "no", "JS", "emulation"),
    ("print", "print", "media", "emulation"),
    ("blocked", "scripts", "blocked", "injected"),
    ("fault", None, "fault", "injected"),
]
COLUMN_GROUPS = {"viewport": "Viewport (CSS px)", "emulation": "Emulation", "injected": "Injected"}

CHECKS = {  # harness number: (name, conditions)   sec10:90-112, dossier:229-251
    1: ("headers", ("http",)),
    2: ("csp", (DEFAULT,)),
    3: ("no-silent-404", (DEFAULT, "fault")),
    4: ("cloudflare-beacon", (DEFAULT,)),
    5: ("context-restored", (DEFAULT, "fault")),
    6: ("load-retried", (DEFAULT, "fault")),
    7: ("drag-released", (DEFAULT, "fault")),
    8: ("pixel-ratio", (DEFAULT, "dpr2")),
    9: ("dispose-aborts", (DEFAULT, "fault")),
    10: ("reverse-scroll-plot", ("920x480",)),
    11: ("breakpoint", ("899-901",)),
    12: ("reduced-motion-idle", (DEFAULT, "reduce")),
    13: ("hero-scroll-cue", (DEFAULT, "reduce")),
    14: ("reduced-motion-live", (DEFAULT, "reduce")),
    15: ("fetch-parallel", (DEFAULT, "fault")),
    16: ("shared-materials", (DEFAULT,)),
    17: ("short-viewport", ("1440x600",)),
    18: ("mobile-mission", ("390x844", "320x568")),
    19: ("console-reachable", (DEFAULT, "390x844", "reduce", "nojs")),
    20: ("no-js-reduced", (DEFAULT, "nojs", "reduce")),
    21: ("kinebench-a11y", (DEFAULT, "390x844")),
    22: ("motion-pause", (DEFAULT,)),
    23: ("reveal-fallback", ("320x568", "print", "blocked")),
}
ROW_GROUPS = [  # sec07:31-35
    ("Security and edge delivery", (1, 2, 3, 4)),
    ("WebGL and network fault injection", (5, 6, 7, 8, 9, 10, 15, 16)),
    ("Responsive layout geometry", (11, 17, 18)),
    ("Motion control and progressive enhancement", (12, 14, 19, 20, 22, 23)),
    ("Rendered contrast and APG carousel accessibility", (13, 21)),
]
TAGS = {  # sec07:16-18
    2: ("allow404", "codehonest"),
    3: ("self-test", "note"),
    6: ("ignoreProblems", "codehonest"),
    9: ("ignoreProblems", "codehonest"),
    23: ("ignoreProblems", "codehonest"),
}
STRIP_HEADING = [("Fails on any", "head"), ("page error,", "body"), ("console error or", "body"),
                 ("CSP violation", "body")]
FAULT_TEXT = {  # sec10:92-104, dossier:231-243
    3: [("missing asset; its 404 must be recorded", "body")],
    5: [("WebGL context lost and restored", "body")],
    6: [("first ", "body"), ("hand1", "code"), (" model fetch aborted", "body")],
    7: [("blur", "code"), (", ", "body"), ("pointercancel", "code"), (", right-click, ", "body"), ("buttons: 0", "code")],
    9: [("tk1", "code"), (" model files return 404, 503", "body")],
    15: [("hand1", "code"), (", ", "body"), ("scene", "code"), (" ", "body"), (".json", "code"), (" delayed 800 ms", "body")],
}
FAULT_LINES = [(3, 5, 6), (7, 9, 15)]
KEY = [("default", "runs at the default 1440" + TS + TIMES + TS + "900 viewport"),
       ("set", "viewport or mode set by the check"),
       ("fault", "injected fault")]
EXEMPTIONS = [("allow404", "codehonest"), (" accepts a 404 only on ", "body"), ("/no-such-page", "code"),
              ("; ", "body"), ("ignoreProblems", "codehonest"),
              (" is set only where a fault raises a browser error on purpose.", "body")]
STATUS = [("Coverage only, pass state not logged: the development report records 23/23 passing at ", "honest"),
          ("65bfe3f", "codehonest"), ("; no CI run log is committed.", "honest")]

# ---------------------------------------------------------------------------
# Geometry (inches)
# ---------------------------------------------------------------------------
X0, X1 = 0.06, 6.44
TOP, BOTTOM = 0.06, 0.05
RH = 0.13                 # check row
RG = 0.155                # group heading row
RG_TOP = 0.05             # rule to cap top in a group heading row
NAME_GAP = 0.05           # number column to name column
MATRIX_GAP = 0.06         # longest name to the first column
MIN_GAP = 0.07            # least space between neighbouring header texts on one line
GROUP_EXTRA = 0.04        # added space between column groups
STRIP_GAP = 0.065         # table rules end this far left of the strip bar
TAG_DX = 0.05             # strip bar to tag text
BAR_LW = 1.0
FOOT_GAP = 0.10           # bottom rule to the first key cap top
BOTTOM_RULE_PAD = 0.035   # extra clearance under the last check row (2.5 pt for descenders)
ENTRY_GAP = 0.03          # extra space between key entries
FOOT_TEXT_GAP = 0.10      # widest key label to key text
NUM_GAP = 0.045           # fault number to its description
FAULT_GAP = 0.11          # widest description in a fault column to the next column
GLYPHS = {
    "default": {"kind": "circle", "size": 5.0, "face": C.PAPER, "edge": C.SLATE, "mew": 0.8},
    "set": {"kind": "circle", "size": 5.0, "face": C.COBALT, "edge": C.COBALT, "mew": 0.8},
    "fault": {"kind": "diamond", "size": 4.0, "face": C.VERMILION, "edge": C.VERMILION,
              "mew": 0.6},
}


def cap(size=7.0):
    return C.CAP * size * C.PT


def desc(size=7.0):
    return C.DESC * size * C.PT


def lead(size=7.0):
    return C.LEAD * size * C.PT


def glyph_half(kind):
    """Half the drawn extent of a glyph, stroke included (a diamond's miter tips reach
    (size + mew) / sqrt 2)."""
    g = GLYPHS[kind]
    full = g["size"] + g["mew"]
    if g["kind"] == "diamond":
        return full * math.sqrt(2.0) / 2.0 * C.PT
    return full / 2.0 * C.PT


def glyph(ax, x, y, kind):
    g = GLYPHS[kind]
    C.marker(ax, x, y, g["kind"], size=g["size"], face=g["face"], edge=g["edge"], mew=g["mew"],
             qa=False)
    h = glyph_half(kind)
    C.obstacle(ax, x - h, y - h, 2 * h, 2 * h)


def derive_cells():
    """(check, column) -> glyph kind, with the counts every source agrees on."""
    keys = [c[0] for c in COLUMNS]
    assert sorted(CHECKS) == list(range(1, 24))
    grouped = [n for _, ns in ROW_GROUPS for n in ns]
    assert sorted(grouped) == list(range(1, 24)), "row groups must partition checks 1-23"
    cells = {}
    for n, (name, conds) in CHECKS.items():
        assert conds and len(set(conds)) == len(conds), n
        for k in conds:
            assert k in keys, (n, k)
            if k == DEFAULT:
                kind = "default"
            elif k in INJECTED:
                kind = "fault"
            else:
                kind = "set"
            cells[(n, k)] = kind
    per_col = {k: sum(1 for (_, kk) in cells if kk == k) for k in keys}
    assert per_col == {"http": 1, "1440x900": 17, "1440x600": 1, "920x480": 1, "899-901": 1,
                       "390x844": 3, "320x568": 2, "dpr2": 1, "reduce": 5, "nojs": 2,
                       "print": 1, "blocked": 1, "fault": 6}, per_col
    kinds = list(cells.values())
    assert (kinds.count("default"), kinds.count("set"), kinds.count("fault")) == (17, 18, 7)
    assert len(cells) == 42
    http = [n for n, (_, conds) in CHECKS.items() if "http" in conds]
    assert http == [1] and CHECKS[1][1] == ("http",)          # sec07:12
    browser = [n for n in CHECKS if n not in http]
    assert len(browser) == 22                                 # sec07:41, sec10:77
    # every fault in the fault column is described in the key, and nothing else is
    assert set(FAULT_TEXT) == {n for (n, k) in cells if k == "fault"}
    assert sorted(n for line in FAULT_LINES for n in line) == sorted(FAULT_TEXT)
    # ignoreProblems sits only on the three deliberate failure tests (sec07:17), each of
    # which injects a fault
    ignore = sorted(n for n, (t, _) in TAGS.items() if t == "ignoreProblems")
    assert [CHECKS[n][0] for n in ignore] == ["load-retried", "dispose-aborts", "reveal-fallback"]
    assert all(any(cells.get((n, k)) == "fault" for k in INJECTED) for n in ignore)
    assert CHECKS[3][0] == "no-silent-404" and TAGS[3][0] == "self-test"     # sec07:18
    assert all(n in browser for n in TAGS)
    return cells, browser


def column_centres(fig, mx0, mx1):
    """Column centres spaced by the measured header texts.

    Each neighbouring pair sits as close as its widest same-line header texts allow, plus an
    equal share of the remaining width; column groups get GROUP_EXTRA more."""
    w1 = [C.measure(fig, c[1], "ink") if c[1] else 0.0 for c in COLUMNS]
    w2 = [C.measure(fig, c[2], "ink") if c[2] else 0.0 for c in COLUMNS]
    half = [max(a, b) / 2.0 for a, b in zip(w1, w2)]
    need, extra = [], []
    for i in range(len(COLUMNS) - 1):
        d = max([(w[i] + w[i + 1]) / 2.0 for w in (w1, w2) if w[i] and w[i + 1]] or [0.0])
        need.append(max(d, glyph_half("set") * 2 + 0.05))
        extra.append(GROUP_EXTRA if COLUMNS[i][3] != COLUMNS[i + 1][3] else 0.0)
    lo, hi = mx0 + half[0], mx1 - half[-1]
    gap = (hi - lo - sum(need) - sum(extra)) / (len(COLUMNS) - 1)
    assert gap >= MIN_GAP, gap
    xs = [lo]
    for d, e in zip(need, extra):
        xs.append(xs[-1] + d + gap + e)
    assert abs(xs[-1] - hi) < 1e-9
    for w in (w1, w2):   # no two header texts on one line closer than MIN_GAP
        ext = [(x - wi / 2.0, x + wi / 2.0) for x, wi in zip(xs, w) if wi]
        assert ext[0][0] >= mx0 - 1e-9 and ext[-1][1] <= mx1 + 1e-9
        assert all(b[0] - a[1] >= MIN_GAP - 1e-9 for a, b in zip(ext, ext[1:]))
    return xs, half, gap


def main():
    cells, browser = derive_cells()

    # vertical budget (top down): header zone, table body, key
    zone_above_ch2 = max(
        lead() + cap() + 0.05 + 0.035 + desc(8) + cap(8),        # group label cap top
        (len(STRIP_HEADING) - 1) * lead() + cap())                # strip heading cap top
    head_below_ch2 = desc() + 0.045                               # ch2 to the top rule
    rows = []
    for gi, (label, ns) in enumerate(ROW_GROUPS):
        rows.append(("group", gi, label))
        rows.extend(("check", gi, n) for n in ns)
    body_h = sum(RG if r[0] == "group" else RH for r in rows) + BOTTOM_RULE_PAD
    foot_lines = 1 + len(FAULT_LINES) + 1 + 1
    foot_entries = 4
    foot_h = (FOOT_GAP + cap() + (foot_lines - 1) * lead() + (foot_entries - 1) * ENTRY_GAP
              + desc() + BOTTOM)
    fig_h = math.ceil((TOP + zone_above_ch2 + head_below_ch2 + body_h + foot_h) * 1000.0 - 1e-6) / 1000.0
    fig, ax = C.diagram(WIDTH, fig_h)

    # horizontal budget: numbers, names, matrix, strip
    num_r = X0 + max(C.measure(fig, str(n), "note") for n in CHECKS)
    name_x = num_r + NAME_GAP
    names_end = name_x + max(C.measure(fig, nm, "codeink") for nm, _ in CHECKS.values())
    mx0 = names_end + MATRIX_GAP
    strip_w = max(max(C.measure(fig, s, st) for s, st in STRIP_HEADING),
                  TAG_DX + max(C.measure(fig, t, st) for t, st in TAGS.values()))
    sx = X1 - strip_w
    mx1 = sx - STRIP_GAP
    xs, half, gap = column_centres(fig, mx0, mx1)

    ch2 = fig_h - TOP - zone_above_ch2
    ch1 = ch2 + lead()
    g_rule = ch1 + cap() + 0.05
    gl_base = g_rule + 0.035 + desc(8)
    top_rule = ch2 - head_below_ch2

    # column group labels with their spanning rules, then the column headers
    for g, label in COLUMN_GROUPS.items():
        idx = [i for i, c in enumerate(COLUMNS) if c[3] == g]
        left, right = xs[idx[0]] - half[idx[0]], xs[idx[-1]] + half[idx[-1]]
        assert C.measure(fig, label, "label") < right - left - 0.04, label
        C.free_text(fig, [C.put(ax, (left + right) / 2.0, gl_base, label, "label", ha="center")])
        C.line(ax, [(left, g_rule), (right, g_rule)], color=C.SLATEDEEP, lw=0.5)
    for (key, l1, l2, _), x in zip(COLUMNS, xs):
        if l1:
            C.free_text(fig, [C.put(ax, x, ch1, l1, "ink", ha="center")])
        C.free_text(fig, [C.put(ax, x, ch2, l2, "ink", ha="center")])
    C.free_text(fig, [C.put(ax, X0, ch2, "Check", "label")])

    # strip heading: bottom line on the header baseline
    for k, (s, st) in enumerate(STRIP_HEADING):
        base = ch2 + (len(STRIP_HEADING) - 1 - k) * lead()
        C.free_text(fig, [C.put(ax, sx, base, s, st)])

    # table body
    y = top_rule
    tops = {}
    prev = None
    for kind, gi, val in rows:
        if kind == "group":
            if gi > 0:
                C.line(ax, [(X0, y), (mx1, y)], color=C.SLATE, lw=0.5)
            base = y - RG_TOP - cap()
            assert X0 + C.measure(fig, val, "head") < mx1, val
            C.free_text(fig, [C.put(ax, X0, base, val, "head")])
            y -= RG
        else:
            if prev == "check":
                C.line(ax, [(X0, y), (mx1, y)], color=C.HAIR, lw=0.4)
            tops[val] = y
            base = y - (RH - cap()) / 2.0 - cap()
            gy = base + cap() / 2.0
            name, conds = CHECKS[val]
            C.free_text(fig, [C.put(ax, num_r, base, str(val), "note", ha="right")])
            C.free_text(fig, [C.put(ax, name_x, base, name, "codeink")])
            for i, (key, _, _, _) in enumerate(COLUMNS):
                if (val, key) in cells:
                    glyph(ax, xs[i], gy, cells[(val, key)])
            if val in TAGS:
                t, st = TAGS[val]
                C.free_text(fig, [C.put(ax, sx + TAG_DX, base, t, st)])
            y -= RH
        prev = kind
    bottom_rule = y - BOTTOM_RULE_PAD
    C.line(ax, [(X0, top_rule), (mx1, top_rule)], color=C.INK, lw=0.8)
    C.line(ax, [(X0, bottom_rule), (mx1, bottom_rule)], color=C.INK, lw=0.8)

    # the shared-failure bar spans the browser checks, which are contiguous rows
    order = [val for kind, _, val in rows if kind == "check"]
    first = order.index(browser[0])
    assert order[first:] == [n for n in order if n in browser], "browser rows must be contiguous"
    C.line(ax, [(sx, tops[order[first]]), (sx, bottom_rule)], color=C.SLATEDEEP, lw=BAR_LW)

    # key: a definition list under the table
    labels = ["Cells", "Faults", "Exemptions", "Status"]
    fx = X0 + max(C.measure(fig, s, "head") for s in labels) + FOOT_TEXT_GAP
    base = bottom_rule - FOOT_GAP - cap()

    C.free_text(fig, [C.put(ax, X0, base, "Cells", "head")])
    x = fx
    for kind, text in KEY:
        h = glyph_half(kind)
        glyph(ax, x + h, base + cap() / 2.0, kind)
        x += 2 * h + 0.05
        C.free_text(fig, [C.put(ax, x, base, text, "body")])
        x += C.measure(fig, text, "body") + 0.22
    assert x - 0.22 <= X1, x
    base -= lead() + ENTRY_GAP

    C.free_text(fig, [C.put(ax, X0, base, "Faults", "head")])
    # a tab grid: numbers right-aligned in their column, descriptions left-aligned after them
    ncol = max(len(line) for line in FAULT_LINES)
    numw = [max(C.measure(fig, str(line[j]), "head") for line in FAULT_LINES if j < len(line))
            for j in range(ncol)]
    txtw = [max(C.line_width(fig, FAULT_TEXT[line[j]]) for line in FAULT_LINES if j < len(line))
            for j in range(ncol)]
    cols = [fx]
    for j in range(ncol - 1):
        cols.append(cols[-1] + numw[j] + NUM_GAP + txtw[j] + FAULT_GAP)
    assert cols[-1] + numw[-1] + NUM_GAP + txtw[-1] <= X1, cols
    for line in FAULT_LINES:
        for j, n in enumerate(line):
            C.free_text(fig, [C.put(ax, cols[j] + numw[j], base, str(n), "head", ha="right")])
            C.free_text(fig, C.put_runs(ax, cols[j] + numw[j] + NUM_GAP, base, FAULT_TEXT[n]))
        base -= lead()
    base -= ENTRY_GAP

    for label, runs in (("Exemptions", EXEMPTIONS), ("Status", STATUS)):
        C.free_text(fig, [C.put(ax, X0, base, label, "head")])
        C.free_text(fig, C.put_runs(ax, fx, base, runs))
        assert fx + C.line_width(fig, runs) <= X1, (label, fx + C.line_width(fig, runs))
        base -= lead() + ENTRY_GAP
    assert base + lead() + ENTRY_GAP - desc() >= BOTTOM - 1e-6
    return C.save(fig, STEM)


if __name__ == "__main__":
    main()
    print(C.REPORTS)
