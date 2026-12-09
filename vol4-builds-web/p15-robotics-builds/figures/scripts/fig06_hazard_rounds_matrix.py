"""Figure 6: lifecycle of the eight hazard families (H1-H8) across review rounds R1-R12.

Every mark is an event the paper records (evidence class RR); nothing is inferred
from code diffs. Two sources in the paper tie a hazard family to a round:

- the council table (sections/06, tab:council_trajectory, lines 100-109) and the
  surrounding text (sections/04 lines 85, 90, 96; sections/06 lines 117, 159-160)
  report what each round's blind audit found;
- the evolution table (sections/06, tab:verify_servos_evolution, lines 62-69) and
  the taxonomy (sections/04, tab:hazard_taxonomy, lines 107-114) report what the
  commit that closed the round fixed.

Round n audits the commit that closed round n-1, and every closing commit in the
repository is titled "close all Round <n> findings" (R4: the residual fold
26e1045). So a family fixed by the commit that closed round n had a finding in
round n, and a family a round-n audit exposed was fixed by that round's closing
commit; where the paper's two tables mention only one side, the other side is
drawn from this convention, and for R10 the closing commit's message names each
fix (checked below). R12 audited the pinned head 177f532, so it has no closing
commit and no fix mark.

Glyph rules:
- left mark, exposure: hollow circle = opened (a new defect in the family);
  vermilion triangle = reopened by a regression, used only where the paper calls
  the finding a regression or says an earlier fix caused it (R5 H4 from the
  26e1045 exemption, sections/06 line 62; R11 H1-H6, "exposed H1-H8 regressions",
  line 108, and line 117; R12 H2, H3 and H6, "R11-patch regressions", line 109
  and sections/04 line 96). H7 and H8 were first exposed in R11, so they are
  opened, not reopened.
- right mark, fix: amber diamond = closed via local patch, green square = closed
  structurally. Fixes to free-text listing parsers (H1-H6) are local patches
  (sections/06 line 117: "local regex patching over free-text vendor strings");
  the 512-character field cap (H7, _MAX_BOM_FIELD_CHARS) and the ROCKY-10 dual
  5.1 kOhm Rd BOM assertion (H8, tests/test_repo_integrity.py) are structural.

Families are assigned by the taxonomy's own vocabulary: decimal commas -> H1;
peak/OCP/fuse/AC-mains amps and the max()->min() current floor -> H2; barrel jack
and leading-dot dimensions (.55cm) -> H3; USB-C cable classification -> H4;
negated voltages (incl. OR/NOR) -> H5; WS-25514 listings -> H6; super-linear
stalls -> H7; USB-C Rd pull-downs -> H8. Items outside the taxonomy (for example
the R5 ">4300-digit int" crash guard, the R4 "12 V kits" catch, "accessory
exclusion" and "passive splitter exclusion") are not drawn.

Every citation below is checked against the paper text (line numbers as printed
by grep -n) and the cited commit subjects and messages at the pin; the build
aborts if any snippet is missing.
"""
from __future__ import annotations

from collections import Counter

import _common as C
from _pinned import PAPER_DIR, PIN, git

STEM = "fig06_hazard_rounds_matrix"
SEC04 = "sections/04_joint_invariants_and_listing_predicates.tex"
SEC06 = "sections/06_evaluation_and_adversarial_forensics.tex"
ROUNDS = tuple(range(1, 13))

FAMILIES = (
    ("H1", "decimal commas, middots"),
    ("H2", "peak / OCP / AC-mains amps"),
    ("H3", "barrel-jack collisions"),
    ("H4", "active USB-C PD SKUs"),
    ("H5", "negated voltage lists"),
    ("H6", "WS-25514 bundle kits"),
    ("H7", "regex and parser DoS"),
    ("H8", "USB-C 5.1 k\u03a9 pull-down"),
)

# key: (file, snippets that must all occur on one line of that file)
CITES = {
    "evo_r4": (SEC06, ("AC-mains stripping", "USB-C cable exemption (exposed R5 active-PD bypass)")),
    "evo_r5": (SEC06, ("Closed active USB-C trigger/GaN/buck bypasses",)),
    "evo_r6": (SEC06, ("Negated-data USB-C regex", "real listing phrasing")),
    "evo_r7": (SEC06, ("Paired-amp stripping in negated voltages", "PSU bundle guard")),
    "evo_r8": (SEC06, ("Replaced USB-C denylist with closed positive vocabulary allowlist",)),
    "evo_r9": (SEC06, ("fail-closed \\texttt{min()}", "non-ASCII fail-closed gate")),
    "evo_r10": (SEC06, ("EU decimal commas", "dual-pass \\texttt{4A Peak 6A}",
                        "removed \\texttt{\"chip\"}", "leading-dot cable lengths")),
    "evo_r11": (SEC06, ("FIELD_TOO_LONG", "PD sink IC SKU filter", "_VOLT_END_RE",
                        "_pn_has_servo_token")),
    "cou_r5": (SEC06, ("Active USB-C bypasses",)),
    "cou_r7": (SEC06, ("negated-voltage and AC-mains hardening",)),
    "cou_r8": (SEC06, ("closed USB-C allowlist",)),
    "cou_r9": (SEC06, ("max(amps_found)", "PSU bypass")),
    "cou_r10": (SEC06, ("Seat~A exposed EU comma misread", "\\texttt{OR/NOR}",
                        "\\texttt{\"chip\"}", "\\texttt{.55cm}", "\\texttt{WS-25514} delimiters")),
    "cou_r11": (SEC06, ("exposed \\texttt{H1}--\\texttt{H8} regressions", "ReDoS",
                        "\\texttt{ROCKY-10}", "all closed in \\texttt{177f532}")),
    "cou_r12": (SEC06, ("4 subtle R11-patch regressions",)),
    "osc": (SEC06, ("immediately caused R11's false rejection", "(6A OCP)",
                    "immediately admitted \\texttt{CH224K-20V}")),
    "r12_fn": (SEC06, ("6A-8A", "barrel", "SCS0009-C013")),
    "r12_fp": (SEC06, ("5V @ 5A DC Barrel Jack", "1A-2A AC input")),
    "txt_min": (SEC04, ("switched in Round~9 commit \\texttt{3008cc4}",)),
    "txt_usbc": (SEC04, ("After four consecutive audit rounds (R5--R8) defeated denylist approaches",)),
    "txt_r11": (SEC04, ("Every Round~11 defect across \\texttt{H1}--\\texttt{H8} was patched",)),
    "tax_h1": (SEC04, ("leading-zero crash fixed",)),
    "tax_h2": (SEC04, ("R11 closed; R12 exposed scalar-vs-range gap",)),
    "tax_h3": (SEC04, ("_VOLT_END_RE", "R12 exposed")),
    "tax_h4": (SEC04, ("PD sink IC filter",)),
    "tax_h5": (SEC04, ("Lookahead expanded for",)),
    "tax_h6": (SEC04, ("_pn_has_servo_token", "R12 found comma-swallowing bypass")),
    "tax_h7": (SEC04, ("_MAX_BOM_FIELD_CHARS=512",)),
    "tax_h8": (SEC04, ("enforce dual \\tkqty{5.1}{\\kilo\\ohm} $R_d$",)),
}

# Closing commit of each round with an H-family event, and its subject at the pin.
CLOSERS = {
    4: ("26e1045", "fold Blind Carbon R4-2, R4-5, R4-6 residuals"),
    5: ("e5fe95f", "close all Round 5 Blind Council findings"),
    6: ("3406034", "close all Round 6 Blind Council findings"),
    7: ("69031b1", "close all Round 7 Blind Council findings"),
    8: ("41026ea", "close all Round 8 Blind Council findings"),
    9: ("3008cc4", "close all Round 9 Blind Council findings"),
    10: ("569a0af", "close all R10 council findings"),
    11: ("177f532", "lock all R11 council root causes"),
}
# The R10 closing commit's message names each fix the evolution row leaves out.
MSG_569 = {
    "H2": "suffix-first non-output amp",
    "H3": "leading-dot/comma sub-threshold lengths",
    "H4": "remove standalone 'chip' from USB-C allowlist",
    "H5": "guard OR|NOR negated-voltage continuations",
    "H6": "route WS-25514 servo kits",
}

# (family, round, exposure, fix, citation keys); exposure: open | reopen,
# fix: local | structural | None (R12 has no closing commit).
EVENTS = (
    ("H1", 10, "open", "local", ("cou_r10", "evo_r10")),
    ("H1", 11, "reopen", "local", ("cou_r11", "txt_r11", "tax_h1")),
    ("H2", 4, "open", "local", ("evo_r4",)),
    ("H2", 7, "open", "local", ("cou_r7",)),
    ("H2", 9, "open", "local", ("cou_r9", "evo_r9", "txt_min")),
    ("H2", 10, "open", "local", ("evo_r10", "msg569:H2")),
    ("H2", 11, "reopen", "local", ("cou_r11", "osc", "tax_h2")),
    ("H2", 12, "reopen", None, ("cou_r12", "txt_r11", "tax_h2", "r12_fn", "r12_fp")),
    ("H3", 10, "open", "local", ("cou_r10", "evo_r10", "osc", "msg569:H3")),
    ("H3", 11, "reopen", "local", ("cou_r11", "osc", "evo_r11", "tax_h3")),
    ("H3", 12, "reopen", None, ("cou_r12", "txt_r11", "tax_h3", "r12_fn", "r12_fp")),
    ("H4", 4, "open", "local", ("evo_r4",)),
    ("H4", 5, "reopen", "local", ("evo_r4", "cou_r5", "evo_r5", "txt_usbc")),
    ("H4", 6, "open", "local", ("txt_usbc", "evo_r6")),
    ("H4", 7, "open", "local", ("txt_usbc",)),
    ("H4", 8, "open", "local", ("txt_usbc", "cou_r8", "evo_r8")),
    ("H4", 9, "open", "local", ("evo_r9", "txt_usbc")),
    ("H4", 10, "open", "local", ("cou_r10", "evo_r10", "msg569:H4")),
    ("H4", 11, "reopen", "local", ("cou_r11", "osc", "evo_r11", "tax_h4")),
    ("H5", 7, "open", "local", ("cou_r7", "evo_r7")),
    ("H5", 10, "open", "local", ("cou_r10", "msg569:H5")),
    ("H5", 11, "reopen", "local", ("cou_r11", "txt_r11", "tax_h5")),
    ("H6", 6, "open", "local", ("evo_r6",)),
    ("H6", 7, "open", "local", ("evo_r7",)),
    ("H6", 10, "open", "local", ("cou_r10", "msg569:H6")),
    ("H6", 11, "reopen", "local", ("cou_r11", "evo_r11", "tax_h6")),
    ("H6", 12, "reopen", None, ("cou_r12", "txt_r11", "tax_h6", "r12_fn")),
    ("H7", 11, "open", "structural", ("cou_r11", "evo_r11", "tax_h7")),
    ("H8", 11, "open", "structural", ("cou_r11", "tax_h8")),
)


# ---------------------------------------------------------------------------
# Data checks
# ---------------------------------------------------------------------------
def _lines(rel):
    raw = (PAPER_DIR / rel).read_bytes().decode("utf-8")
    return raw.split("\n")   # grep -n numbering (the files mix CRLF and CR CR LF)


def compute():
    texts = {SEC04: _lines(SEC04), SEC06: _lines(SEC06)}
    cite_lines = {}
    for key, (rel, snippets) in CITES.items():
        found_ln = None
        for idx, line in enumerate(texts[rel], 1):
            if all(s in line for s in snippets):
                found_ln = idx
                break
        if found_ln is None:
            raise ValueError("citation %s: %r not found on any line of %s" % (key, snippets, rel))
        cite_lines[key] = (rel, found_ln)
    subjects = {}
    for rnd, (sha, subj) in CLOSERS.items():
        got = git("log", "-1", "--format=%s", sha).strip()
        if subj not in got:
            raise ValueError("closing commit %s (R%d) subject %r lacks %r" % (sha, rnd, got, subj))
        subjects[sha] = got
    msg = git("log", "-1", "--format=%B", "569a0af")
    for fam, s in MSG_569.items():
        if s not in " ".join(msg.split()):
            raise ValueError("569a0af message lacks %r (%s)" % (s, fam))

    ev = {}
    for fam, rnd, exp, fix, cites in EVENTS:
        assert (fam, rnd) not in ev, (fam, rnd)
        assert exp in ("open", "reopen") and fix in ("local", "structural", None)
        for k in cites:
            assert k in CITES or (k.startswith("msg569:") and k[7:] in MSG_569), k
        ev[(fam, rnd)] = (exp, fix)
    fams = [f for f, _ in FAMILIES]
    # structural rules of the encoding
    assert {f for f, _ in ev} == set(fams)
    assert not any(r <= 3 for _, r in ev)                       # R1-R3: no H-family event
    assert all(fix is None for (f, r), (e, fix) in ev.items() if r == 12)
    assert all(fix is not None for (f, r), (e, fix) in ev.items() if r < 12)
    assert all(r in CLOSERS for (f, r), (e, fix) in ev.items() if fix is not None)
    assert {f for (f, r) in ev if r == 12} == {"H2", "H3", "H6"}   # sections/04 line 96
    assert all(ev[(f, 11)][0] == ("open" if f in ("H7", "H8") else "reopen") for f in fams)
    for (f, r), (e, fix) in ev.items():
        if e == "reopen":   # a regression needs an earlier fix in the family
            assert any(rr < r and ev[(f, rr)][1] for (ff, rr) in ev if ff == f), (f, r)
        assert (fix == "structural") == (f in ("H7", "H8") and fix is not None), (f, r)

    per_round = {r: Counter() for r in ROUNDS}
    for (f, r), (e, fix) in ev.items():
        per_round[r][e] += 1
        if fix:
            per_round[r][fix] += 1
    tally = Counter()
    for (e, fix) in ev.values():
        tally[e] += 1
        if fix:
            tally[fix] += 1
    # guard against accidental edits of EVENTS: 29 marks in total, 19 + 10 exposures,
    # 26 fixes (R12 has none)
    assert dict(tally) == {"open": 19, "reopen": 10, "local": 24, "structural": 2}, tally
    return {"events": ev, "tally": dict(tally), "subjects": subjects,
            "per_round": {r: dict(c) for r, c in per_round.items() if c},
            "cite_lines": cite_lines}


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
GLYPH = {
    "open": dict(kind="circle", size=5.0, face=C.PAPER, edge=C.INK, mew=0.8),
    "reopen": dict(kind="triangle", size=5.6, face=C.VERMILION, edge=C.VERMILION, mew=0.4),
    "local": dict(kind="diamond", size=4.0, face=C.AMBER, edge=C.AMBER, mew=0.4),
    "structural": dict(kind="square", size=4.3, face=C.GREEN, edge=C.GREEN, mew=0.4),
}
LEGEND = (
    ("Left mark: the round\u2019s blind audit", (("open", "opened (new defect exposed)"),
                                            ("reopen", "reopened by a regression"))),
    ("Right mark: the commit that closed it", (("local", "closed via local patch"),
                                               ("structural", "closed structurally"))),
)


def _glyph(ax, x, y, kind):
    g = GLYPH[kind]
    C.marker(ax, x, y, g["kind"], size=g["size"], face=g["face"], edge=g["edge"], mew=g["mew"],
             zorder=4)


def draw(d, H):
    W = 4.6
    fig, ax = C.diagram("text", H)
    cap7 = C.CAP * 7 * C.PT
    left, right = 0.05, W - 0.05

    id_w = max(C.measure(fig, f, "head") for f, _ in FAMILIES)
    name_w = max(C.measure(fig, n, "body", parse_math=("$" in n)) for _, n in FAMILIES)
    x_id = left + 0.05
    x_name = x_id + id_w + 0.07
    x0 = x_name + name_w + 0.10                      # first round column
    cw = (right - x0) / len(ROUNDS)
    xc = {r: x0 + (k + 0.5) * cw for k, r in enumerate(ROUNDS)}
    off = min(0.058, 0.23 * cw)                      # slot offset from the column centre

    # header
    y = H - 0.075 - cap7
    C.put(ax, (x0 + right) / 2.0, y, "blind review round", "note", ha="center")
    y -= 0.14
    C.put(ax, x_id, y, "hazard family", "head")
    for r in ROUNDS:
        C.put(ax, xc[r], y, "R%d" % r, "ink", ha="center")
    y -= C.DESC * 7 * C.PT + 0.04
    C.line(ax, [(left, y), (right, y)], color=C.HAIR, lw=0.6)
    y -= 0.02

    # rows
    pitch = 0.20
    rows_top = y
    for i, (fam, name) in enumerate(FAMILIES):
        y0 = y - pitch
        if i % 2 == 0:
            C.region(ax, left, y0, right - left, pitch, fill=C.TINT, r=0.015, zorder=0.5)
        yc = y0 + pitch / 2.0
        base = yc - cap7 / 2.0
        C.put(ax, x_id, base, fam, "head")
        if "$" in name:
            C.put(ax, x_name, base, name, "body", parse_math=True, gid="math-ok")
        else:
            C.put(ax, x_name, base, name, "body")
        for r in ROUNDS:
            e = d["events"].get((fam, r))
            if e is None:
                continue
            exp, fix = e
            _glyph(ax, xc[r] - off, yc, exp)
            if fix:
                _glyph(ax, xc[r] + off, yc, fix)
        y = y0
    rows_bottom = y
    for k in range(1, len(ROUNDS)):
        x = x0 + k * cw
        C.line(ax, [(x, rows_top), (x, rows_bottom)], color=C.GRID, lw=0.5, zorder=0.8)
    C.line(ax, [(left, rows_bottom), (right, rows_bottom)], color=C.HAIR, lw=0.6)

    # legend: exposure kinds on the left, fix kinds on the right
    col_x = (x_id, (x_id + right) / 2.0)
    y_head = rows_bottom - 0.10 - cap7
    for (head, items), cx in zip(LEGEND, col_x):
        C.put(ax, cx, y_head, head, "head")
        for k, (kind, text) in enumerate(items):
            gy = y_head - 0.155 * (k + 1) + cap7 / 2.0
            _glyph(ax, cx + 0.045, gy, kind)
            C.put(ax, cx + 0.115, gy - cap7 / 2.0, text, "body")
    for (head, items), cx in zip(LEGEND, col_x):
        need = max([C.measure(fig, head, "head")]
                   + [0.115 + C.measure(fig, t, "body") for _, t in items])
        limit = (col_x[1] - 0.10) if cx == col_x[0] else right
        if cx + need > limit:
            raise ValueError("legend column too wide: %r" % head)
    y = y_head - 0.155 * 2 - 0.21                    # notes sit apart from the legend

    notes = [
        [("R1\u2013R3 recorded no H-family event. R12 audited the pinned head %s, so it has"
          " no fix mark." % PIN, "body")],
        [("Structural fixes: 512-char field cap (H7) and ROCKY-10 dual 5.1 k\u03a9"
          " pull-down check (H8).", "body")],
        [("Review records (RR); a blank cell means no event was recorded, not that none"
          " occurred.", "honest")],
        [("Blind-review findings only; no hardware built.", "honest")],
    ]
    for ln in notes:
        pm = any("$" in s for s, _ in C._runs(ln))
        if C.line_width(fig, ln, parse_math=pm) > right - x_id:
            raise ValueError("note too wide (%.3f in): %r" % (C.line_width(fig, ln, parse_math=pm), ln))
    cap_n, offs_n = C.block_metrics(notes)
    for ln, off in zip(notes, offs_n):
        pm = any("$" in s for s, _ in C._runs(ln))
        kw = {"parse_math": True, "gid": "math-ok"} if pm else {}
        C.put_runs(ax, x_id, y + cap7 - cap_n - off, ln, **kw)
    bottom = y - C.block_height(notes) + cap7 - C.DESC * 7 * C.PT
    return fig, bottom


def build():
    d = compute()
    fig, bottom = C.fit_height(lambda h: draw(d, h), 3.2)
    C.save(fig, STEM)
    events = [{"family": f, "round": "R%d" % r, "exposure": e, "fix": fix,
               "closing_commit": CLOSERS[r][0] if fix else None,
               "evidence": [("%s:%d" % d["cite_lines"][k]) if k in CITES else
                            "robotics-builds@%s 569a0af message: %r" % (PIN, MSG_569[k[7:]])
                            for k in cites]}
              for f, r, e, fix, cites in EVENTS]
    s04_lines = sorted({ln for rel, ln in d["cite_lines"].values() if rel == SEC04})
    s06_lines = sorted({ln for rel, ln in d["cite_lines"].values() if rel == SEC06})
    return {
        "stem": STEM,
        "width": "text",
        "bottom_clearance_in": round(bottom, 3),
        "sources": [
            "%s (tab:hazard_taxonomy; lines %s)" % (SEC04, ", ".join(str(x) for x in s04_lines)),
            "%s (tab:verify_servos_evolution, tab:council_trajectory, sec:r12_residuals; lines %s)"
            % (SEC06, ", ".join(str(x) for x in s06_lines)),
            "robotics-builds@%s commit subjects of the closing commits; 569a0af message" % PIN,
        ],
        "values": {
            "events": events,
            "tally": d["tally"],
            "families_with_R12_regressions": ["H2", "H3", "H6"],
            "closing_commits": {"R%d" % r: {"sha": sha, "subject": d["subjects"][sha]}
                                for r, (sha, _) in CLOSERS.items()},
        },
        "method": ("Events hard-coded from the paper's council table, evolution table, hazard "
                   "taxonomy and text, each checked against the cited line at build time; a "
                   "round's closing commit fixes that round's findings (commit subjects checked "
                   "at the pin). Free-text parser fixes (H1-H6) are local patches; the field "
                   "cap (H7) and the ROCKY-10 Rd BOM assertion (H8) are structural. Reopened = "
                   "the paper calls the finding a regression or attributes it to an earlier "
                   "fix."),
    }


if __name__ == "__main__":
    build()
