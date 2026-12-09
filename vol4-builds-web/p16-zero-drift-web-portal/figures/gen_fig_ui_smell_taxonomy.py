"""fig_ui_smell_taxonomy: eight UI-smell rules as twelve detector branches over four scopes.

Every box is one detector branch of bin/lint-ui-smells.mjs, placed in the lexical scope it
reads and outlined by its severity: sections/06_deterministic_ui_smell_auditing.tex:17 and
:22, with the branch triggers of Table tab:ui_smells at :36-51 (full regular expressions in
evidence/dossier.md:336-343). Box text is a short signature of each trigger; the complete
trigger logic and the safeguards stay in the table. The footer carries the exit code behind
each severity (:64), the file policy (:12) and the suppression grammar (:61).
"""
import _common as C

STEM = "fig_ui_smell_taxonomy"
WIDTH = "wide"
S6 = "sections/06_deterministic_ui_smell_auditing.tex"
TEX = {"file": S6, "lines": "11-16", "environment": "figure*",
       "label": "fig:fig_ui_smell_taxonomy"}
PROVENANCE = [
    S6 + ":17 and :22: eight rules organised into twelve detector branches, nine at error and "
    "three at warn severity, across four lexical scopes (markup class lists, extracted interface "
    "copy, stylesheets, whole-file composite signals); error branches in solid vermilion "
    "outlines, warn branches dashed; the footer summarises the file-extension policy and the "
    "mandatory-reason suppression grammar.",
    S6 + ":36-37: rule 1 monospace-eyebrow, 2 branches; style (markup classes, warn): font-mono "
    "+ uppercase + tracking-* + text-(xs|[9|10|11]px) on span/p/div/label; copy (markup copy, "
    "error): '// 01 ---', '01 //', '// SYSTEM STATUS'. evidence/dossier.md:336: the copy "
    "branch matches these prefixes in visible text segments.",
    S6 + ":38-39: rule 2 context-leakage, 1 branch (markup copy, error): built with "
    "astro/react/wasm, written in vscode/vim, no backend required, real services, no mocks.",
    S6 + ":40-41: rule 3 fake-telemetry-pulse, 2 branches (markup classes and copy, error); "
    "dot: animate-(ping|pulse) + rounded-full + w/h/size-(1..3) within [-3,+4] lines of a "
    "static status word and no in-flight word; copy: 'system ready'. evidence/dossier.md:338: "
    "the copy list also holds 'all systems operational'.",
    S6 + ":42-43: rule 4 aurora-purple-slop, 2 branches (markup and CSS); orb (error): "
    "blur-3xl + rounded-full + purple/violet/cyan + positioned; gradient (warn): "
    "indigo/violet/purple utility or 135deg hex gradient. evidence/dossier.md:339: the "
    "gradient branch matches a from-/to- utility pair or a linear-gradient(135deg ...) "
    "declaration, so it reads markup and stylesheets.",
    S6 + ":44-45: rule 5 fat-accent-stripe, 2 branches (markup and CSS, error); markup: "
    "border-l-(4|8|[3-9]px) + rounded-(md..3xl) on the same line; CSS: border-left: [3-9]px+ "
    "solid within +-6 lines (13-line window) of a radius.",
    S6 + ":46-47: rule 6 emoji-ui-chrome, 1 branch (markup chrome, error): any of 31 "
    "enumerated decorative emoji inside h1--h6, button, a, label, th, nav or UI copy props "
    "(title, cta, buttonText).",
    S6 + ":48-49: rule 7 marketing-slop-copy, 1 branch (markup copy, error): revolutionize, "
    "synergize, elevate your ..., 'It's not just X --- it's Y'; experience the power of.",
    S6 + ":50-51: rule 8 tasteful-ai-trap, 1 branch (whole file, warn): at least 2 of 4 "
    "signals (oatmeal-bg, editorial-serif, jetbrains-mono, terracotta-sage), including "
    "oatmeal-bg or editorial-serif. evidence/dossier.md:343: signal names oatmeal-bg, "
    "editorial-serif, jetbrains-mono and terracotta-sage.",
    S6 + ":64: exit code 0 when clean, warning-only or run with --warn-only; exit code 1 when "
    "any error-severity smell remains unsuppressed.",
    S6 + ":12: policy.json defaults: 7 markup extensions (.tsx .jsx .html .htm .vue .svelte "
    ".astro), 2 stylesheet extensions (.css .scss), 15 skipped generated or vendor "
    "directories, and *.test.* and *.spec.* files skipped unless targeted on the command line.",
    S6 + ":61: inline 'ui-smell-ok: <reason>' on the finding line or the immediately preceding "
    "line, or file-level 'ui-smell-ok-file: <reason>' within the first 10 lines; accepted only "
    "with a non-empty reason; bare markers are rejected.",
]
DECISIONS = [
    "One box per detector branch, placed in the scope it reads; the branch list is asserted "
    "(12 branches: 9 error, 3 warn) and each branch spans adjacent scope columns only.",
    "Severity is carried by the outline pattern (solid for error, dashed for warn), so the "
    "figure survives grayscale and every colour-vision deficiency; vermilion and amber outlines "
    "are redundant with the dash, and all box text stays in slate ink.",
    "Columns run markup class lists, stylesheets, interface copy, whole file (the caption lists "
    "copy before stylesheets) so that the gradient branch of rule 4, which matches a utility "
    "pair in markup or a linear-gradient declaration, spans two adjacent columns.",
    "Rule 4 takes two sub-rows (orb above, gradient below) because both of its branches read "
    "markup.",
    "Rule 6 sits under interface copy: it matches emoji in the text of headings, buttons, "
    "links, labels, table heads, navigation and UI copy props.",
    "Box text is a short signature of each trigger: quoted strings are taken from the trigger "
    "lists and '...' marks alternatives left out; complete trigger logic and safeguards stay in "
    "Table tab:ui_smells. No colour hex values are printed.",
    "Row labels carry the rule numbers of Table tab:ui_smells with plain-language names taken "
    "from the rule IDs.",
    "The plate is taller than the plotting plan's 16:9 because twelve branches need two to "
    "five lines at 7 pt.",
    "The footer is a definition list aligned with the rule column: severity key with the exit "
    "code each severity produces, the scanned and skipped files, and the suppression grammar.",
]
INSPECTION = {
    "status": "confirmed",
    "rounds": 3,
    "notes": [
        "Round 1 (PNG): the regex pipe in 'animate-(ping|pulse)' read like a text cursor at "
        "print size, so the signature is written 'animate-ping/pulse'; the two key swatches "
        "were moved onto the markup and copy column edges so they line up with the boxes "
        "above; a gap was added between footer groups; row padding was tightened to 0.04 in.",
        "Round 2 (PNG and 600 dpi PDF raster, four quadrant crops): run joins such as "
        "'error' + ': 9 branches ...' are exact, the dashed amber outlines stay crisp on "
        "the rounded corners, no text touches a box edge or a rule, nothing is clipped; "
        "12 branches drawn (9 solid vermilion, 3 dashed amber); layout QA 0 problems.",
        "Round 3 (final pass): re-read the 300 dpi PNG after the full suite run; clean. The PDF, "
        "rasterised by macOS Quick Look at the PNG's pixel width and aligned tile by tile (96 px "
        "tiles), differs from the PNG by at most 13.0/255 in mean grey level per tile: "
        "anti-aliasing only, no mark missing or moved.",
    ],
}

# ---------------------------------------------------------------------------
# Data: rules and detector branches (Table tab:ui_smells, sec06:36-51)
# ---------------------------------------------------------------------------
ERROR, WARN = "error", "warn"
SCOPES = [("markup", "Markup class lists"), ("css", "Stylesheets"),
          ("copy", "Interface copy"), ("whole", "Whole file")]
LQ, RQ = "\u2018", "\u2019"


def q(s):
    """Quoted prose string with typographic single quotes."""
    return LQ + s + RQ


def cq(s, st="code"):
    """Quoted code/literal pattern in Inconsolatazi4 with straight ASCII single quotes."""
    return ("'" + s + "'", st)


RULES = [  # number, rule ID, row name, branches: (scopes, severity, signature lines)
    (1, "monospace-eyebrow", "Monospace eyebrow", [
        (("markup",), WARN, [[("font-mono", "code"), (" + ", "body"), ("uppercase", "code"), (" +", "body")],
                             [("tracking-*", "code"), (" + ", "body"), ("text-xs", "code"), (" / 9\u201311 px", "body")]]),
        (("copy",), ERROR, [[("eyebrow: ", "body"), cq("// 01 -"), (",", "body")],
                            [cq("01 //"), (", ", "body"), cq("// SYSTEM STATUS")]]),
    ]),
    (2, "context-leakage", "Context leakage", [
        (("copy",), ERROR, [[cq("built with astro/react/wasm"), (",", "body")],
                            [cq("no backend required"), (", \u2026", "body")]]),
    ]),
    (3, "fake-telemetry-pulse", "Fake telemetry pulse", [
        (("markup",), ERROR, [[("animate-ping/pulse", "code"), (" dot within", "body")],
                              "\u22123 to +4 lines of a static status",
                              "word and no in-flight word"]),
        (("copy",), ERROR, [[cq("system ready"), (",", "body")],
                            [cq("all systems operational"), (", \u2026", "body")]]),
    ]),
    (4, "aurora-purple-slop", "Aurora purple", [
        (("markup",), ERROR, [[("orb: ", "body"), ("blur-3xl", "code"), (" + ", "body"), ("rounded-full", "code"), (" +", "body")],
                              [("purple/violet/cyan", "code"), (" + positioned", "body")]]),
        (("markup", "css"), WARN, [[("indigo/violet/purple", "code"), (" utility or a ", "body"), ("135deg", "code"), (" hex gradient", "body")]]),
    ]),
    (5, "fat-accent-stripe", "Fat accent stripe", [
        (("markup",), ERROR, [[("border-l-4", "code"), (", ", "body"), ("-8", "code"), (" or ", "body"), ("-[3-9px]", "code")],
                              [("+ ", "body"), ("rounded-md", "code"), (" to ", "body"), ("3xl", "code"), (", same line", "body")]]),
        (("css",), ERROR, [[("border-left: 3-9px", "code")],
                           [("solid", "code"), (" within \u00b16 lines", "body")],
                           [("of a ", "body"), ("border-radius", "code")]]),
    ]),
    (6, "emoji-ui-chrome", "Emoji UI chrome", [
        (("copy",), ERROR, [[("31 emoji in ", "body"), ("h1-h6", "code"), (", ", "body"), ("button", "code"), (", ", "body"), ("a", "code"), (",", "body")],
                            [("label", "code"), (", ", "body"), ("th", "code"), (", ", "body"), ("nav", "code"), (" or copy props", "body")]]),
    ]),
    (7, "marketing-slop-copy", "Marketing copy", [
        (("copy",), ERROR, [[cq("revolutionize"), (", ", "body"), cq("synergize"), (",", "body")],
                            [cq("It's not just X - it's Y"), (", \u2026", "body")]]),
    ]),
    (8, "tasteful-ai-trap", q("Tasteful AI") + " trap", [
        (("whole",), WARN, ["\u2265 2 of 4 signals:",
                            [("oatmeal-bg", "code"), (",", "body")],
                            [("editorial-serif", "code"), (",", "body")],
                            [("jetbrains-mono", "code"), (",", "body")],
                            [("terracotta-sage", "code")],
                            "(\u2265 1 of first two)"]),
    ]),
]

KEY = [
    (ERROR, [("error", "codebold"), (": 9 branches; exit code 1 unless suppressed", "body")]),
    (WARN, [("warn", "codebold"), (": 3 branches; reported only, exit code 0", "body")]),
]
FOOTER = [  # head, lines (each a run list)
    ("Files", [
        [("Scans 7 markup extensions (", "note"), (".tsx .jsx .html .htm .vue .svelte .astro", "codenote"),
         (") and 2 stylesheet extensions (", "note"), (".css .scss", "codenote"), (").", "note")],
        [("Skips 15 generated or vendor directories, and ", "note"), ("*.test.*", "codenote"),
         (" and ", "note"), ("*.spec.*", "codenote"), (" files unless named on the command line.", "note")],
    ]),
    ("Suppression", [
        [("Needs a written reason: ", "note"), cq("ui-smell-ok: <reason>", "codenote"),
         (" on the finding line or the line before, or", "note")],
        [cq("ui-smell-ok-file: <reason>", "codenote"),
         (" in the first 10 lines. Bare markers without a reason are rejected.", "note")],
    ]),
]

# ---------------------------------------------------------------------------
# Geometry (inches)
# ---------------------------------------------------------------------------
X0, X1 = 0.06, 6.44
GAP = 0.05                       # between columns
LABEL_W = 0.90                   # rule column
COL_W = {"markup": 1.62, "css": 1.06, "copy": 1.60, "whole": 1.00}
COL_X = {}
_x = X0 + LABEL_W + GAP
for _k, _ in SCOPES:
    COL_X[_k] = _x
    _x += COL_W[_k] + GAP
assert abs(_x - GAP - X1) < 1e-9, _x
NUM_W = 0.11                     # rule number inside the rule column
NAME_W = LABEL_W - NUM_W - 0.02  # widest one-line rule name
PADX = 0.05                      # box text inset
PADV = 0.05                      # box space above the caps and below the last line
ROW_PAD = 0.04                   # between a row rule and the boxes of the row
SUB_GAP = 0.05                   # between the two sub-rows of rule 4
BOX_LW = 0.9
SEV = {ERROR: {"edge": C.VERMILION, "dash": None},
       WARN: {"edge": C.AMBER, "dash": C.DASH["dashed"]}}
SW_W, SW_H = 0.26, 0.11          # key swatches
GROUP_GAP = 0.03                 # extra space between footer entries
TOP, BOTTOM = 0.07, 0.06


def cap(size=7.0):
    return C.CAP * size * C.PT


def desc(size=7.0):
    return C.DESC * size * C.PT


def lead(size=7.0):
    return C.LEAD * size * C.PT


def check_data():
    keys = [k for k, _ in SCOPES]
    branches = [b for _, _, _, bs in RULES for b in bs]
    assert [r[0] for r in RULES] == list(range(1, 9))
    assert len(branches) == 12, len(branches)
    sev = [s for _, s, _ in branches]
    assert (sev.count(ERROR), sev.count(WARN)) == (9, 3), sev
    for scopes, _, _ in branches:
        idx = [keys.index(s) for s in scopes]
        assert idx == list(range(idx[0], idx[0] + len(idx))), scopes   # adjacent columns
    # every scope column is used
    assert {s for scopes, _, _ in branches for s in scopes} == set(keys)


def sub_rows(branches):
    """Stack a rule's branches: each branch takes the first sub-row whose columns are free."""
    subs = []
    for br in branches:
        for s in subs:
            if not any(set(br[0]) & set(o[0]) for o in s):
                s.append(br)
                break
        else:
            subs.append([br])
    return subs


def wrap_name(fig, name):
    if C.measure(fig, name, "head") <= NAME_W:
        return [name]
    words = name.split(" ")
    for k in range(len(words) - 1, 0, -1):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        if C.measure(fig, a, "head") <= NAME_W:
            assert C.measure(fig, b, "head") <= NAME_W, name
            return [a, b]
    raise ValueError("rule name does not wrap: %r" % name)


def branch_box(ax, top, h, br, name):
    scopes, sev, lines = br
    x0 = COL_X[scopes[0]]
    x1 = COL_X[scopes[-1]] + COL_W[scopes[-1]]
    st = SEV[sev]
    return C.box(ax, x0, top - h, x1 - x0, h, lines, pad=PADX, edge=st["edge"], lw=BOX_LW,
                 dash=st["dash"], valign="top", pad_top=PADV, name=name)


def main():
    check_data()
    plan = []          # (rule, [(sub-row branches, sub-row height)], row height)
    for rule in RULES:
        subs = sub_rows(rule[3])
        hs = [max(C.need_h(lines, pad=PADV) for _, _, lines in s) for s in subs]
        row_h = 2 * ROW_PAD + sum(hs) + SUB_GAP * (len(hs) - 1)
        plan.append((rule, list(zip(subs, hs)), row_h))
    assert [len(p[1]) for p in plan] == [1, 1, 1, 2, 1, 1, 1, 1]

    head_h = TOP + cap(8) + desc(8) + 0.045
    n_foot = 1 + sum(len(lines) for _, lines in FOOTER)
    foot_h = (0.10 + cap() + (n_foot - 1) * lead() + len(FOOTER) * GROUP_GAP + desc()
              + BOTTOM)
    fig_h = round(head_h + sum(p[2] for p in plan) + foot_h, 3)
    fig, ax = C.diagram(WIDTH, fig_h)

    # header row
    hb = fig_h - TOP - cap(8)
    C.free_text(fig, [C.put(ax, X0, hb, "Rule", "title")])
    for k, label in SCOPES:
        assert C.measure(fig, label, "title") < COL_W[k] - 2 * PADX, label
        C.free_text(fig, [C.put(ax, COL_X[k] + PADX, hb, label, "title")])
    head_rule = hb - desc(8) - 0.045
    C.line(ax, [(X0, head_rule), (X1, head_rule)], color=C.INK, lw=0.8)

    # rule rows
    y = head_rule
    for i, ((n, rid, name, _), subs, row_h) in enumerate(plan):
        top = y - ROW_PAD
        names = wrap_name(fig, name)
        lb = top - PADV - cap()
        C.free_text(fig, [C.put(ax, X0, lb, str(n), "accentb")])
        assert C.measure(fig, str(n), "accentb") < NUM_W - 0.03
        C.free_text(fig, C.text_block(ax, X0 + NUM_W, top - PADV,
                                      [(s, "head") for s in names]))
        line_count = max(len(lines) for s, _ in subs for _, _, lines in s)
        assert len(names) <= line_count, rid          # the name never sets the row height
        for s, h in subs:
            for br in s:
                branch_box(ax, top, h, br, "%d %s" % (n, "+".join(br[0])))
            top -= h + SUB_GAP
        y -= row_h
        last = i == len(plan) - 1
        C.line(ax, [(X0, y), (X1, y)], color=C.INK if last else C.HAIR,
               lw=0.8 if last else 0.4)

    # footer: severity key, then the definition list
    tx = COL_X["markup"] + PADX
    k1 = y - 0.10 - cap()
    C.free_text(fig, [C.put(ax, X0, k1, "Severity", "head")])
    xs = [COL_X["markup"], COL_X["copy"]]          # swatches line up with the box edges
    for (sev, runs), x in zip(KEY, xs):
        st = SEV[sev]
        yc = k1 + C.XH * 7 * C.PT / 2.0
        C.box(ax, x, yc - SW_H / 2.0, SW_W, SW_H, (), edge=st["edge"], lw=BOX_LW,
              dash=st["dash"], name="key " + sev)
        C.free_text(fig, C.put_runs(ax, x + SW_W + 0.06, k1, runs))
    assert xs[0] + SW_W + 0.06 + C.line_width(fig, KEY[0][1]) < xs[1] - 0.10
    assert xs[1] + SW_W + 0.06 + C.line_width(fig, KEY[1][1]) < X1
    base = k1 - lead()
    for head, lines in FOOTER:
        base -= GROUP_GAP
        assert X0 + C.measure(fig, head, "head") < tx - 0.08, head
        C.free_text(fig, [C.put(ax, X0, base, head, "head")])
        for ln in lines:
            assert tx + C.line_width(fig, ln) < X1, (C.line_width(fig, ln), ln)
            C.free_text(fig, C.put_runs(ax, tx, base, ln))
            base -= lead()
    assert abs((base + lead()) - desc() - BOTTOM) < 0.002, base + lead() - desc()
    return C.save(fig, STEM)


if __name__ == "__main__":
    main()
    print(C.REPORTS)
