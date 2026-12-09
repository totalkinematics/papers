"""fig07: fault-injection campaigns on the tk1 power monitor, by commit.

(a) The twelve campaigns of T3 (rows 1-12), grouped by the commit they ran on. Each one
sits at its seed count on a log axis (text rows name cases instead) with its outcome in
words; a green bar marks no finding and a vermilion bar a finding. Filled circles are
committed tests (C1, C2, C12); hollow triangles are reviewer probes, slate where they ran
on older code. Ticks print only where a source reports them; C1's 168,000 is the
author's product of two source lines and is set in italics.
(b) The fault classes each source names. A filled cell means the source names the class,
an outlined cell a narrower or broader form, a star the author's reading; an empty cell
means only that the source does not name it. Footnotes give the reasons.
(c) Two campaigns on one commit (eaddb6e) that name the same faults and report opposite
outcomes, so they appear to have checked different properties (a hypothesis, in italics).

Every number comes from committed code at 14990fa5 (tests/test_powerboard_clamp.py), the
R20-R22 council reports or section 09; anchors are in META["provenance"]. Optional live
checks, all read-only: P06_ROBOT_REPO (git show of the test file at 14990fa5 and eaddb6e)
and P06_REPORTS_DIR (the council reports; default: the audit scratch folder five levels
above this file). P06_MEASURE=1 prints every width against its limit, the chosen
alternatives, the panel bottoms and the height, then exits without saving.
"""

import math
import os
import re
import subprocess

import _p06_common as c

STEM = "fig07_fault_coverage"
W = 6.5
SHA = "14990fa59d98bf824002a00e6d40039211186d16"
OLD = "eaddb6e"
TPC = "tests/test_powerboard_clamp.py"
TEX = "sections/09_verification.tex"
PLAN = "outlines/design_plan.md"
REP = "council-r%d-tk1-power-bom-docs-%s.md"
R20A, R20C = REP % (20, "opus"), REP % (20, "neon")
R21A, R21B, R21C = REP % (21, "opus"), REP % (21, "carbon"), REP % (21, "neon")
R22A, R22B, R22C = REP % (22, "opus"), REP % (22, "carbon"), REP % (22, "neon")

INK, SD = c.INK, c.SLATEDEEP
EN, RSQ, ARR, GEQ, LQ, RQ = "\u2013", "\u2019", "\u2192", "\u2265", "\u201c", "\u201d"
HUE = {"g": c.GREEN, "v": c.VERMILION}

# Type and spacing, in inches (Inter at 7 pt unless noted).
CAP = 0.0707                      # cap height at 7 pt
CAP8 = 0.0808                     # cap height at 8 pt
LH = 0.105                        # line pitch
MARGIN = 0.05
X_L, X_R = 0.06, 6.44
TITLE_DY = 0.16                   # 8 pt bold panel titles, baseline below the top edge
TITLE_DESC = 0.027                # room kept under a title baseline
CONTENT_MIN = 0.355               # last content baseline to the bottom edge
FOOT_Y, FOOTER_Y = 0.21, 0.08
H_MAX = 4.85                      # keeps figure + caption inside the 0.85 top fraction
CAPTION_IN, TOP_IN, TEXTHEIGHT_IN = 2.20, 7.05, 8.3   # tk_series.sty estimates

# (a) ledger
A_R = 3.30                        # right edge of the ledger (ticks column)
LOG0, LOG1 = 1.50, 2.83           # x of 100 and 10,000 seeds
TICKS = ((100, "100"), (300, "300"), (1000, "1,000"), (3000, "3,000"), (10000, "10,000"))
TL_DY = 0.295
X_CODE, X_NAME, X_SUB, NAME_MAX = 0.06, 0.29, 0.35, 1.47
X_GLYPH, X_DESC = 1.56, 1.63      # text rows: glyph, then the description
X_BAR, BAR_W, X_OUT, OUT_MAX = 0.285, 0.042, 0.355, 2.97
MK_DY, SEED_DX = 0.035, 0.07       # marker centre above the baseline; marker to label
TRI_MS, DOT_MS = 5.0, 4.0
GROUP_DY, FIRST_DY, CAMP_DY, SUB_DY = 0.16, 0.125, LH + 0.035, 0.115
KEY1_DY, KEY2_DY, KEY_GAP, KEY_W = 0.15, LH, 0.085, 3.24
KEY_MK_DX, KEY_BAR_DX, KEY_LAB_MK, KEY_LAB_BAR = 0.035, 0.035, 0.105, 0.085
GUIDES = True
GUIDE_LS = (0, (2.0, 1.8))

# (b) matrix and (c) inset
X_B = 3.41
B_W = X_R - X_B
COL_P = 0.128
CELL_W = COL_P - 0.015
LABEL_GAP, HEAD_GAP, NOTE_GAP = 0.045, 0.03, 0.06
SW_W, SW_H, SW_GAP = 0.10, 0.088, 0.045
LEG_DY, LEG_P, LEG_GAP = 0.13, 0.12, 0.15
FN_DY, FN_P, X_FN_T = 0.14, 0.105, 3.51
C_DY = 0.21
INSET_X, INSET_W = (3.41, 5.02), (1.50, 1.42)
QUOTE_W = 1.42                    # both quotes share one measure
HEAD_DX = 0.105                   # (c) head text after its marker
STAR = dict(ls="none", marker=(6, 2, 0), ms=4.2, mec=INK, mfc=INK, mew=0.55, zorder=7,
            clip_on=False)

# Hairline between (a) and (b)/(c): centred in the 0.11 in gutter, from the title cap tops
# down to the last content line's descenders (above the foot line).
DIVIDER = True
DIVIDER_X = (A_R + X_B) / 2
DIVIDER_Y0 = FOOT_Y + CAP + MARGIN

# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------
TITLE_A = "(a)"
AXIS_TITLE = "seeds (count, log scale)"
TITLE_B = "(b)"
TITLE_C = "(c)"
GROUPS = (("f493f1b9", "iter. 20"), ("eaddb6e1", "iter. 21"),
          ("14990fa5", "iter. 22 & committed tests"),
          ("Fixed-case suites", "non-seeded"))

# One campaign per T3 row 1-12 (F1..F12). Seeded campaigns sit in groups 0..2 under the log
# seed axis; fixed-case (unseeded) suites sit in group 3 below a hairline divider, outside
# the log-axis coordinate space.
CAMPAIGNS = (
    dict(code="F3", group=0, kind="old", name="Probe C fuzzer", seeds=3000, label="3,000",
         ticks=EN,
         outs=(("v", ("25/3,000 lost obligations (brownout during retry or confirmation)",
                      "25/3,000 lost obligations (brownouts in retry or confirmation)",
                      "25/3,000 lost obligations")),)),
    dict(code="F4", group=0, kind="old", name="Probe A differential", seeds=1200,
         label="1,200 per side", ticks=EN,
         outs=(("g", ("f493f1b9 never wrote 48.0 V onto a fitted pack",)),
               ("v", ("baeb2e66 did in 2 of 400 swap seeds",)))),
    dict(code="F5", group=1, kind="old", name="Probe B chaos fuzzer", seeds=3100,
         label="3,100", ticks="1,178,000",
         outs=(("g", ("0 invariant violations (invariants not itemized)",)),)),
    dict(code="F6", group=1, kind="old", name="Probe C handoff", seeds=200,
         label="200 BENCH + 200 12S pack", ticks=EN,
         outs=(("v", ("BENCH: 39/200 blind 80.0 A " + ARR + " 20.0 A overwrites",)),
               ("g", ("12S pack: 0/200 erroneous 48.0 V writes",)))),
    dict(code="F1", group=2, kind="commit", name="committed fuzzer", seeds=600, label="600",
         ticks="168,000", ticks_italic=True,
         outs=(("g", ("passes all pytest gates; unchanged since eaddb6e1",
                      "passes; unchanged since eaddb6e1")),)),
    dict(code="F8", group=2, kind="probe", name="Probe C general", seeds=6000,
         label="6,000", ticks=EN,
         outs=(("g", ("0 setup_pending mutations (its stated check)",)),)),
    dict(code="F9", group=2, kind="probe", name="Probe C targeted", seeds=2000,
         label="2,000", ticks=EN,
         outs=(("v", ("6/2,000 false-cleans, all [T,F]; same run as F8",
                      "6/2,000 false-cleans, all [T,F]")),)),
    dict(code="F10", group=2, kind="probe", name="Probe B multi-model", seeds=8500,
         label="8,500+", ticks=EN,
         outs=(("g", ("0/8,500 wrote 48.0 V onto a " + GEQ + " 48.8 V pack",)),),
         sub=dict(name="bounded TX queue", seeds=5000, label="5,000", ticks=EN,
                  outs=(("v", ("4/5,000 silent losses (seeds 874, 2219, 3524, 3948)",)),))),
    dict(code="F7", group=3, kind="old", name="Probe A scenarios", seeds=None,
         desc="14 scenarios (A" + EN + "N), eaddb6e1", ticks=EN,
         outs=(("g", ("all 14 fail closed; braking bumps 0/141 and 0/150",)),)),
    dict(code="F12", group=3, kind="commit", name="regression block", seeds=None,
         desc="FIFO, stall and OOR cases", ticks="n/a",
         outs=(("g", ("passes all pytest gates; no [T,F] case",
                      "passes; no [T,F] case")),)),
    dict(code="F2", group=3, kind="commit", name="braking-bump test", seeds=None,
         desc="46 patterns", ticks=EN, outs=(("g", ("0/46 false latches",)),)),
    dict(code="F11", group=3, kind="probe", name="Probe A FIFO cases", seeds=None,
         desc="cases (a)" + EN + "(d)", ticks=EN,
         outs=(("v", ("case (c) loses both key_cycle_owed and readback_lost",)),)),
)
KEY1 = (("commit", "committed test"), ("probe", "independent probe"),
        ("old", "probe on older code"))
KEY2 = (("g", "no finding"), ("v", "finding"), ("text", EN + ": unreported"),
        ("text", "n/a: no ticks"), ("italic", "italic", ": author"))

CODES = tuple("F%d" % k for k in range(1, 13))
# Cells F1..F12: F names the class, r a narrower or broader form, * the author's reading,
# . not named. The third field lists the footnotes printed in the notes column.
CLASSES = (
    ("sub-silence brownout", "F* . r . F r r . . r F F", (1, 2)),
    ("post-silence brownout", "F . r . F r r . . . . F", ()),
    ("hot pack swap", "F . . F F . r . . . . .", ()),
    ("walking-load dip", "F . . . F . . . . . . .", ()),
    ("braking bump", "F F r . F . F . . . . .", ()),
    ("out-of-range glitch", "r* . . . F . . . . . . F", (3,)),
    ("partial BusError", "r . . . F r F . r r* F F", (4, 5)),
    ("bounded TX queue", ". . . . . . . . . F . .", (6,)),
    ("loopback echo", ". . . . F . . . . . . .", ()),
    ("dropped READ reply", "r . r . F F r . . r* F F", (5,)),
    ("delayed/reordered reply", ". . . . F F . . . . . F", (7, 8)),
    ("control-loop stall", ". . . . . . . r* . F . F", (9,)),
)
LEGEND = (("F", "names the class"), ("r", "narrower or broader form"), ("*", "author-check"),
          (".", "not named"))
NOTES = (
    "F1" + RSQ + "s sub-silence gaps end on the pack with a factory 80 A trip.",
    "F10 names sub-silence detection when no BusError occurs.",
    "F1" + RSQ + "s docstring names OOR frames; no generator emits one.",
    "F1" + RSQ + "s only injected send failure is the 0x6004 write.",
    "F10" + RSQ + "s starred cells come from the [T,F] trace it reproduced.",
    "F1" + RSQ + "s TX-flood assertion is an oracle, not this class.",
    "F1 answers each read at once.",
    "F5, F6 and F12 name delayed replies, not reordering.",
    "F8 names stalls beside its 6,000-seed assertion.",
)
INSET = (
    dict(head="Probe B (F5)", seeds="3,100 seeds, 1,178,000 ticks",
         checks="invariants, not itemized",
         quote=LQ + "0 invariant violations across all 3,100 seeds" + RQ),
    dict(head="Probe C (F6, BENCH)", seeds="200 seeds, ticks not reported",
         checks="a fresh read before each overcurrent write",
         quote=LQ + "blind 80.0 A " + ARR + " 20.0 A overwrites without a pre-write read in "
         "39/200 seeds" + RQ),
)
SHARED = "both name brownouts, BusErrors, dropped or delayed replies"
HYP = "Hypothesis: the two campaigns checked different properties."
C_NOTE = "14990fa5: per-parameter pending-read FIFO."
FOOT_LINE = "At 14990fa5, committed F1 & F12 pass; probes F9\u2013F11 expose [T,F]."
FOOTER = "Simulated boards only (zero hardware); probe scripts uncommitted."
BANNED = ("validated", "proven", "guaranteed", "safe", "measured", "unmeasured", "built",
          "assembled", "prototype", "deployed", "coverage", "delve", "showcase", "seamless",
          "robust", "Lane A", "Lane B", "pstack", "Opus", "Carbon", "Neon", "Fable")
FLAG_HEIGHT = ("Height {H:.2f} in, set by the content, against the 3.66 in design height. "
               "With the caption (about 2.20 in with its skip) the float needs about {T:.2f} "
               "in: {fit}")
FIT_TOP = "within the 0.85 top fraction (about 7.05 in), so figure*[t] can place it."
FIT_PAGE = ("more than the 0.85 top fraction (about 7.05 in), so figure*[t] cannot place "
            "it, but it fits a float page (text height about 8.3 in); use [p] or [tp].")
FLAG_C9 = ("F8 reads '(its stated check)' and F9 'same run as F8'.")
FLAG_C9_SHORT = ("F9's 'same run as F8' did not fit; F8 keeps '(its stated check)'.")


# ---------------------------------------------------------------------------
# Measuring and layout
# ---------------------------------------------------------------------------
def xlog(s):
    return LOG0 + (math.log10(s) - 2.0) / 2.0 * (LOG1 - LOG0)


def half(kind):
    return (DOT_MS if kind == "commit" else TRI_MS) / 72.0 / 2.0


def tw(ax, s, **kw):
    return c.text_width(ax, s, **kw)


def rich_lines(ax, parts, max_w):
    """Lines rich_para() would set for `parts` (drawn on the measure axes, then removed)."""
    n0 = len(ax.texts)
    last = c.rich_para(ax, 0.0, 4.0, parts, max_w, pitch=LH)
    for t in list(ax.texts)[n0:]:
        t.remove()
    return int(round((4.0 - last) / LH)) + 1


def measure(ax, row_p):
    """Widths against their limits, chosen alternatives and line counts."""
    rep, alts = [], {}

    def chk(what, v, lim, op="<="):
        rep.append((what, v, lim, op))

    # (a) titles and the log axis
    t_end = X_L + tw(ax, TITLE_A, size=8, weight="bold")
    chk("(a) title end + 0.08 vs axis title start", t_end + 0.08,
        (LOG0 + LOG1) / 2 - tw(ax, AXIS_TITLE) / 2)
    tl = [(xlog(s), tw(ax, lab)) for s, lab in TICKS]
    for (x0, w0), (x1, w1), (_s, lab) in zip(tl[:-1], tl[1:], TICKS[1:]):
        chk("tick label %s: left neighbour end + 0.06" % lab, x0 + w0 / 2 + 0.06, x1 - w1 / 2)
    chk("axis title end + 0.06 vs 'ticks'", (LOG0 + LOG1) / 2 + tw(ax, AXIS_TITLE) / 2 + 0.06,
        A_R - tw(ax, "ticks"))
    chk("tick label 10,000 right edge vs A_R", tl[-1][0] + tl[-1][1] / 2, A_R)
    for sha, lab in GROUPS:
        end = X_L + tw(ax, sha, weight="bold") + 0.06 + tw(ax, lab)
        chk("group %s rule length" % sha, A_R - (end + 0.05), 0.30, ">=")

    def row(tag, code, kind, name, x_name, seeds, label, desc, ticks, italic, outs):
        if code:
            chk("%s code" % tag, X_CODE + tw(ax, code, weight="bold"), X_NAME - 0.04)
        n_end = x_name + tw(ax, name)
        chk("%s name" % tag, n_end, NAME_MAX)
        lim = A_R - tw(ax, ticks, style="italic" if italic else "normal") - 0.06
        if seeds:
            xm = xlog(seeds)
            chk("%s name end + 0.04 vs marker" % tag, n_end + 0.04, xm - half(kind))
            chk("%s seed label vs ticks" % tag, xm + SEED_DX + tw(ax, label), lim)
        else:
            chk("%s name end + 0.04 vs glyph" % tag, n_end + 0.04, X_GLYPH - half(kind))
            chk("%s description vs ticks" % tag, X_DESC + tw(ax, desc), lim)
        chosen = []
        for k, (_hue, options) in enumerate(outs):
            pick = next((s for s in options if X_OUT + tw(ax, s) <= OUT_MAX + 1e-9),
                        options[-1])
            chk("%s outcome %d (option %d of %d)" % (tag, k + 1, options.index(pick) + 1,
                                                    len(options)),
                X_OUT + tw(ax, pick), OUT_MAX)
            chosen.append(pick)
        alts[tag] = chosen

    for cp in CAMPAIGNS:
        row(cp["code"], cp["code"], cp["kind"], cp["name"], X_NAME, cp.get("seeds"),
            cp.get("label"), cp.get("desc"), cp["ticks"], cp.get("ticks_italic", False),
            cp["outs"])
        if "sub" in cp:
            sb = cp["sub"]
            row(cp["code"] + " sub", None, cp["kind"], sb["name"], X_SUB, sb["seeds"],
                sb["label"], None, sb["ticks"], False, sb["outs"])

    x = X_L
    for _kind, lab in KEY1:
        x += KEY_LAB_MK + tw(ax, lab) + KEY_GAP
    chk("key line 1", x - KEY_GAP, X_L + KEY_W)
    x = X_L
    for item in KEY2:
        if item[0] in HUE:
            x += KEY_LAB_BAR + tw(ax, item[1])
        elif item[0] == "text":
            x += tw(ax, item[1])
        else:
            x += tw(ax, item[1], style="italic") + tw(ax, item[2])
        x += KEY_GAP
    chk("key line 2", x - KEY_GAP, X_L + KEY_W)

    # (b) matrix
    chk("(b) title", X_B + tw(ax, TITLE_B, size=8, weight="bold"), X_R)
    x_cells = X_B + max(tw(ax, lab) for lab, _c, _n in CLASSES) + LABEL_GAP
    head_h = max(tw(ax, code) for code in CODES)
    cells_r = x_cells + len(CODES) * COL_P - (COL_P - CELL_W) / 2
    notes_x0 = cells_r + NOTE_GAP
    note_strs = [", ".join(str(n) for n in nts) for _l, _c, nts in CLASSES if nts]
    chk("notes column (widest entry)", max([tw(ax, s) for s in note_strs] + [tw(ax, "notes")]),
        X_R - notes_x0)
    items = [SW_W + SW_GAP + tw(ax, lab) for _k, lab in LEGEND]
    if sum(items) + LEG_GAP * (len(items) - 1) <= B_W:
        xs = [X_B + sum(items[:k]) + LEG_GAP * k for k in range(len(items))]
        leg_rows = [list(zip(LEGEND, xs))]
        chk("legend, one line", xs[-1] + items[-1], X_R)
    else:
        col2 = X_B + max(items[0], items[2]) + LEG_GAP
        leg_rows = [[(LEGEND[0], X_B), (LEGEND[1], col2)], [(LEGEND[2], X_B), (LEGEND[3], col2)]]
        chk("legend line 1", col2 + items[1], X_R)
        chk("legend line 2", col2 + items[3], X_R)
    for k, s in enumerate(NOTES, 1):
        chk("footnote %d" % k, X_FN_T + tw(ax, s), X_R)
    chk("footnote numbers vs text", X_B + tw(ax, str(len(NOTES))) + 0.04, X_FN_T)

    # (c) inset
    chk("(c) title", X_B + tw(ax, TITLE_C, size=8, weight="bold"), X_R)
    for k, col in enumerate(INSET):
        chk("(c) head %d" % (k + 1), HEAD_DX + tw(ax, col["head"], weight="bold"), INSET_W[k])
        chk("(c) seeds %d" % (k + 1), tw(ax, col["seeds"]), INSET_W[k])
    chk("(c) left column vs right column", INSET_X[0] + INSET_W[0] + 0.08, INSET_X[1])
    chk("(c) right column end", INSET_X[1] + INSET_W[1], X_R)
    n_ck = max(rich_lines(ax, [("checks", {"color": SD}), (col["checks"], {})], w)
               for col, w in zip(INSET, INSET_W))
    n_q = max(len(c.wrap_lines(ax, col["quote"], QUOTE_W)) for col in INSET)
    chk("(c) shared line (room for the bracket ends)", tw(ax, SHARED), B_W - 0.16)
    chk("(c) hypothesis", tw(ax, HYP, style="italic"), B_W)
    chk("(c) note", tw(ax, C_NOTE), B_W)
    chk("foot line", X_L + tw(ax, FOOT_LINE), X_R)
    chk("footer", X_L + tw(ax, FOOTER, style="italic"), X_R)
    return dict(rep=rep, alts=alts, row_p=row_p, cell_h=row_p - 0.015, x_cells=x_cells,
                head_h=head_h, notes_cx=(notes_x0 + X_R) / 2, leg_rows=leg_rows, n_ck=n_ck,
                n_q=n_q)


def layout(M, slack_a=0.0, slack_c=0.0):
    """Baseline offsets below the top edge, in inches."""
    A = {"groups": [], "rows": []}
    prev = TL_DY
    for gi in range(len(GROUPS)):
        prev += GROUP_DY + (0.07 if gi == 3 else 0.0)
        A["groups"].append(prev)
        first = True
        for cp in CAMPAIGNS:
            if cp["group"] != gi:
                continue
            prev += FIRST_DY if first else CAMP_DY
            first = False
            r = {"cp": cp, "d": prev, "outs": []}
            for _o in cp["outs"]:
                prev += LH
                r["outs"].append(prev)
            if "sub" in cp:
                prev += SUB_DY
                r["sub"] = {"d": prev, "outs": []}
                for _o in cp["sub"]["outs"]:
                    prev += LH
                    r["sub"]["outs"].append(prev)
            A["rows"].append(r)
    A["last_row"] = prev
    A["key1"] = prev + KEY1_DY + slack_a
    A["key2"] = A["key1"] + KEY2_DY

    B = {"cell_top": TITLE_DY + TITLE_DESC + HEAD_GAP + M["head_h"] + HEAD_GAP}
    B["cells_bottom"] = B["cell_top"] + len(CLASSES) * M["row_p"]
    B["legend"] = [B["cells_bottom"] + LEG_DY + k * LEG_P for k in range(len(M["leg_rows"]))]
    B["notes"] = [B["legend"][-1] + FN_DY + k * FN_P for k in range(len(NOTES))]

    C = {"title": B["notes"][-1] + C_DY + slack_c}
    C["heads"] = C["title"] + 0.15
    C["seeds"] = C["heads"] + 0.115
    C["shared"] = C["seeds"] + 0.135
    C["checks"] = C["shared"] + 0.16
    C["quotes"] = C["checks"] + (M["n_ck"] - 1) * LH + 0.13
    C["hyp"] = C["quotes"] + (M["n_q"] - 1) * LH + 0.135
    C["note"] = C["hyp"] + LH
    return dict(A=A, B=B, C=C, bottom_a=A["key2"], bottom_c=C["note"])


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def draw_marker(ax, kind, x, yb):
    ym = yb + MK_DY
    if kind == "commit":
        c.committed(ax, x, ym, color=c.GREEN, ms=DOT_MS)
    elif kind == "probe":
        ax.plot([x], [ym], ls="none", marker="^", ms=TRI_MS, mfc=c.PAPER, mec=c.MAUVE,
                mew=c.LW_DATA, zorder=7, clip_on=False)
    else:
        ax.plot([x], [ym], ls="none", marker="v", ms=TRI_MS, mfc=c.PAPER, mec=c.SLATE,
                mew=c.LW_DATA, zorder=7, clip_on=False)


def draw_bar(ax, hue, x, yb):
    if hue == "g":
        c.rect(ax, x, yb, BAR_W, CAP, fc=c.PAPER, ec=c.GREEN, lw=0.9, z=4)
    else:
        c.rect(ax, x, yb, BAR_W, CAP, fc=c.VERMILION, ec="none", lw=0.0, z=4)


def draw_row(ax, yb, code, kind, name, x_name, seeds, label, desc, ticks, italic):
    if code:
        c.txt(ax, X_CODE, yb, code, weight="bold")
    c.txt(ax, x_name, yb, name)
    if seeds:
        x = xlog(seeds)
        draw_marker(ax, kind, x, yb)
        c.txt(ax, x + SEED_DX, yb, label)
    else:
        draw_marker(ax, kind, X_GLYPH, yb)
        c.txt(ax, X_DESC, yb, desc)
    value = ticks not in (EN, "n/a")
    c.txt(ax, A_R, yb, ticks, color=INK if value else SD, ha="right",
          style="italic" if italic else "normal")


def draw_outcomes(ax, H, outs, offsets, chosen):
    for (hue, _opts), d, s in zip(outs, offsets, chosen):
        draw_bar(ax, hue, X_BAR, H - d)
        c.txt(ax, X_OUT, H - d, s)


def draw_a(ax, A, H, M):
    c.txt(ax, X_L, H - TITLE_DY, TITLE_A, size=8, weight="bold")
    c.txt(ax, (LOG0 + LOG1) / 2, H - TITLE_DY, AXIS_TITLE, color=SD, ha="center")
    c.txt(ax, A_R, H - TITLE_DY, "ticks", color=SD, ha="right")
    for s, lab in TICKS:
        c.txt(ax, xlog(s), H - TL_DY, lab, color=SD, ha="center")
    for gi, ((sha, lab), d) in enumerate(zip(GROUPS, A["groups"])):
        yb = H - d
        if gi == 3:
            # Close the log-scaled seed axis above the fixed-case (non-seeded) sub-block.
            c.line(ax, [LOG0 - 0.04, A_R], [yb + CAP + 0.095] * 2, color=c.SLATEDEEP, lw=c.LW_AXIS)
        end = c.runs(ax, X_L, yb, [(sha, {"weight": "bold"}), (lab, {"color": SD})], gap=0.06)
        c.line(ax, [end + 0.05, A_R], [yb + CAP / 2] * 2, color=c.HAIR, lw=0.6)
    for r in A["rows"]:
        cp = r["cp"]
        draw_row(ax, H - r["d"], cp["code"], cp["kind"], cp["name"], X_NAME, cp.get("seeds"),
                 cp.get("label"), cp.get("desc"), cp["ticks"], cp.get("ticks_italic", False))
        draw_outcomes(ax, H, cp["outs"], r["outs"], M["alts"][cp["code"]])
        if "sub" in r:
            sb = cp["sub"]
            draw_row(ax, H - r["sub"]["d"], None, cp["kind"], sb["name"], X_SUB, sb["seeds"],
                     sb["label"], None, sb["ticks"], False)
            draw_outcomes(ax, H, sb["outs"], r["sub"]["outs"], M["alts"][cp["code"] + " sub"])
    y1, y2 = H - A["key1"], H - A["key2"]
    x = X_L
    for kind, lab in KEY1:
        draw_marker(ax, kind, x + KEY_MK_DX, y1)
        c.txt(ax, x + KEY_LAB_MK, y1, lab, color=SD)
        x += KEY_LAB_MK + c.text_width(ax, lab) + KEY_GAP
    x = X_L
    for item in KEY2:
        if item[0] in HUE:
            draw_bar(ax, item[0], x + KEY_BAR_DX - BAR_W / 2, y2)
            c.txt(ax, x + KEY_LAB_BAR, y2, item[1], color=SD)
            x += KEY_LAB_BAR + c.text_width(ax, item[1])
        elif item[0] == "text":
            c.txt(ax, x, y2, item[1], color=SD)
            x += c.text_width(ax, item[1])
        else:
            x = c.runs(ax, x, y2, [(item[1], {"color": SD, "style": "italic"}),
                                   (item[2], {"color": SD})], gap=0.0)
        x += KEY_GAP


def draw_cell(ax, st, x, yc, w, h):
    if st.startswith("F"):
        c.rect(ax, x - w / 2, yc - h / 2, w, h, fc=c.T45["slate"], ec="none", lw=0.0, z=2)
    elif st != "*":
        ec, lw = (c.SLATE, 0.6) if st.startswith("r") else (c.GRID, 0.4)
        e = lw / 72.0 / 2.0          # keep the outer edge of an outline on the cell box
        c.rect(ax, x - w / 2 + e, yc - h / 2 + e, w - 2 * e, h - 2 * e, fc="none", ec=ec,
               lw=lw, z=2)
    if st.endswith("*"):
        ax.plot([x], [yc], **STAR)


def cell_x(M, j):
    return M["x_cells"] + (j + 0.5) * COL_P


def draw_b(ax, B, H, M):
    c.txt(ax, X_B, H - TITLE_DY, TITLE_B, size=8, weight="bold")
    yh = H - B["cell_top"] + HEAD_GAP
    for j, code in enumerate(CODES):
        c.txt(ax, cell_x(M, j), yh, code, ha="center", va="bottom", rotation=90)
    c.txt(ax, M["notes_cx"], yh, "notes", color=SD, ha="center")
    for i, (lab, cells, nts) in enumerate(CLASSES):
        yc = H - (B["cell_top"] + (i + 0.5) * M["row_p"])
        c.txt(ax, M["x_cells"] - LABEL_GAP, yc - CAP / 2, lab, ha="right")
        for j, st in enumerate(cells.split()):
            draw_cell(ax, st, cell_x(M, j), yc, CELL_W, M["cell_h"])
        if nts:
            c.txt(ax, M["notes_cx"], yc - CAP / 2, ", ".join(str(n) for n in nts), color=SD,
                  ha="center")
    for items, d in zip(M["leg_rows"], B["legend"]):
        yb = H - d
        for (key, lab), x in items:
            draw_cell(ax, key, x + SW_W / 2, yb + CAP / 2, SW_W, SW_H)
            c.txt(ax, x + SW_W + SW_GAP, yb, lab, color=SD)
    for k, (s, d) in enumerate(zip(NOTES, B["notes"]), 1):
        c.txt(ax, X_B, H - d, str(k), color=SD)
        c.txt(ax, X_FN_T, H - d, s, color=SD)


def draw_c(ax, C, H):
    c.txt(ax, X_B, H - C["title"], TITLE_C, size=8, weight="bold")
    for x, w, col in zip(INSET_X, INSET_W, INSET):
        draw_marker(ax, "old", x + KEY_MK_DX, H - C["heads"])
        c.txt(ax, x + HEAD_DX, H - C["heads"], col["head"], weight="bold")
        c.txt(ax, x, H - C["seeds"], col["seeds"])
        c.rich_para(ax, x, H - C["checks"], [("checks", {"color": SD}), (col["checks"], {})],
                    w, pitch=LH)
        c.para(ax, x, H - C["quotes"], col["quote"], QUOTE_W, pitch=LH)
    ys = H - C["shared"]
    c.txt(ax, (X_B + X_R) / 2, ys, SHARED, ha="center")
    c.bracket_h(ax, X_B, X_R, ys - 0.045, depth=0.05, color=c.SLATE, lw=0.6, up=True)
    c.txt(ax, X_B, H - C["hyp"], HYP, style="italic")
    c.txt(ax, X_B, H - C["note"], C_NOTE, color=SD)


def draw_guides(fig, ax, A, H):
    """Dashed grid stubs at the log ticks, through seeded rows only, clear of all ink."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    dpi = fig.dpi
    boxes = []
    for t in ax.texts:
        bb = t.get_window_extent(r)
        boxes.append((bb.x0 / dpi - 0.02, bb.y0 / dpi - 0.02, bb.x1 / dpi + 0.02,
                      bb.y1 / dpi + 0.02))
    for ln in ax.lines:
        if ln.get_marker() in (None, "None", "none", "", " "):
            continue
        hm = ln.get_markersize() / 72.0 / 2.0 + 0.015
        for x, y in zip(ln.get_xdata(), ln.get_ydata()):
            boxes.append((x - hm, y - hm, x + hm, y + hm))
    bands = [(H - A["groups"][0] + CAP / 2 + 0.03, H - TL_DY - 0.04)]
    for rw in A["rows"]:
        if rw["cp"].get("seeds"):
            bands.append((H - rw["d"] - 0.03, H - rw["d"] + 0.095))
        if "sub" in rw:
            bands.append((H - rw["sub"]["d"] - 0.03, H - rw["sub"]["d"] + 0.095))
    n = 0
    for s, _lab in TICKS:
        x = xlog(s)
        for y0, y1 in bands:
            cuts = sorted((b[1], b[3]) for b in boxes if b[0] <= x <= b[2] and b[3] > y0
                          and b[1] < y1)
            cur, pieces = y0, []
            for a, b in cuts:
                if a > cur:
                    pieces.append((cur, min(a, y1)))
                cur = max(cur, b)
            if cur < y1:
                pieces.append((cur, y1))
            for a, b in pieces:
                if b - a >= 0.02:
                    c.line(ax, [x, x], [a, b], color=c.GRID, lw=0.5, ls=GUIDE_LS, z=1)
                    n += 1
    return n


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def margin_problems(fig, ax):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    dpi = fig.dpi
    fw, fh = fig.get_size_inches()
    probs = []

    def check(what, bb):
        m = min(bb.x0 / dpi, bb.y0 / dpi, fw - bb.x1 / dpi, fh - bb.y1 / dpi)
        if m < MARGIN - 1e-9:
            probs.append("fig07: %s is %.3f in from the canvas edge" % (what, m))

    for t in c._drawn_texts(fig):
        check("text %r" % t.get_text(), t.get_window_extent(r))
    for p in ax.patches:
        check("patch at %s" % (p.get_window_extent(r).bounds,), p.get_window_extent(r))
    for ln in ax.lines:
        check("line", ln.get_window_extent(r))
    return probs


def printed_strings():
    """Every printed string except footnote numerals and the notes column."""
    out = [TITLE_A, AXIS_TITLE, "ticks", TITLE_B, "notes", TITLE_C, SHARED, "checks", HYP,
           C_NOTE, FOOT_LINE, FOOTER]
    out += [lab for _s, lab in TICKS]
    for sha, lab in GROUPS:
        out += [sha, lab]
    for cp in CAMPAIGNS:
        out += [cp["code"], cp["name"], cp["ticks"]]
        out += [cp[k] for k in ("label", "desc") if cp.get(k)]
        out += [s for _h, opts in cp["outs"] for s in opts]
        if "sub" in cp:
            sb = cp["sub"]
            out += [sb["name"], sb["label"], sb["ticks"]]
            out += [s for _h, opts in sb["outs"] for s in opts]
    out += [lab for _k, lab in KEY1]
    for item in KEY2:
        out += list(item[1:])
    out += list(CODES)
    out += [lab for lab, _c, _n in CLASSES]
    out += [lab for _k, lab in LEGEND]
    out += list(NOTES)
    for col in INSET:
        out += [col["head"], col["seeds"], col["checks"], col["quote"]]
    return out


def all_printed():
    out = printed_strings()
    out += [str(k) for k in range(1, len(NOTES) + 1)]
    out += [", ".join(str(n) for n in nts) for _l, _c, nts in CLASSES if nts]
    return out


def structure_problems():
    probs = []
    codes = [cp["code"] for cp in CAMPAIGNS]
    if sorted(codes, key=lambda s: int(s[1:])) != list(CODES):
        probs.append("fig07: the ledger does not hold F1..F12 once each: %s" % codes)
    commit = {cp["code"] for cp in CAMPAIGNS if cp["kind"] == "commit"}
    if commit != {"F1", "F2", "F12"}:
        probs.append("fig07: committed campaigns are %s, not F1, F2 and F12" % sorted(commit))
    for cp in CAMPAIGNS:
        if cp["group"] < 2 and cp["kind"] != "old":
            probs.append("fig07: %s is drawn as %s in the %s group" % (
                cp["code"], cp["kind"], GROUPS[cp["group"]][0]))
        if cp["group"] == 2 and cp["kind"] == "old":
            probs.append("fig07: %s is drawn as %s in the %s group" % (
                cp["code"], cp["kind"], GROUPS[cp["group"]][0]))
        if (cp["group"] == 3) != (cp.get("seeds") is None):
            probs.append("fig07: %s group/seeds mismatch" % cp["code"])
    if len(CLASSES) != 12 or any(len(cells.split()) != len(CODES) for _l, cells, _n in CLASSES):
        probs.append("fig07: the matrix is not 12 classes by 12 campaigns")
    states = {st for _l, cells, _n in CLASSES for st in cells.split()}
    if not states <= {"F", "F*", "r", "r*", "."}:
        probs.append("fig07: unknown matrix states %s" % sorted(states))
    refs = {n for _l, _c, nts in CLASSES for n in nts}
    if refs != set(range(1, len(NOTES) + 1)):
        probs.append("fig07: footnotes referenced %s, printed 1-%d" % (sorted(refs), len(NOTES)))
    for lab, cells, nts in CLASSES:
        for j, st in enumerate(cells.split()):
            if st.endswith("*") and not any(re.search(r"(?<!\w)F%d(?!\d)" % (j + 1),
                                                      NOTES[n - 1]) for n in nts):
                probs.append("fig07: starred %s cell in %r has no note naming %s"
                             % (CODES[j], lab, CODES[j]))
    hues = {}
    for cp in CAMPAIGNS:
        hues[cp["code"]] = "".join(h for h, _o in cp["outs"])
        if "sub" in cp:
            hues[cp["code"] + " sub"] = "".join(h for h, _o in cp["sub"]["outs"])
    want = {"F1": "g", "F2": "g", "F3": "v", "F4": "gv", "F5": "g", "F6": "vg", "F7": "g",
            "F8": "g", "F9": "v", "F10": "g", "F10 sub": "v", "F11": "v", "F12": "g"}
    if hues != want:
        probs.append("fig07: outcome hues %s differ from %s" % (hues, want))
    for cp in CAMPAIGNS:
        exp = {"F5": ("1,178,000", False), "F1": ("168,000", True),
               "F12": ("n/a", False)}.get(cp["code"], (EN, False))
        if (cp["ticks"], cp.get("ticks_italic", False)) != exp:
            probs.append("fig07: %s ticks cell %r" % (cp["code"], cp["ticks"]))
        if "sub" in cp and cp["sub"]["ticks"] != EN:
            probs.append("fig07: %s sub-row ticks cell %r" % (cp["code"], cp["sub"]["ticks"]))
    if any("'" in s or '"' in s for s in all_printed()):
        probs.append("fig07: ASCII quote or apostrophe in the figure text")
    return probs


NUM_RE = re.compile(r"(?<![\w.,\-])(0x[0-9A-Fa-f]+|\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
                    r"(?![\w.]|,\d)")


def self_check():
    """Each printed number needs a provenance row; the caption's names must print."""
    nums = set()
    for s in printed_strings():
        nums.update(NUM_RE.findall(s))
    vals = " | ".join("%s %s" % (q, v) for q, v, _l, _a in META["provenance"])
    missing = sorted(n for n in nums
                     if not re.search(r"(?<![\w.,])%s(?![\w]|,\d)" % re.escape(n), vals))
    if missing:
        raise c.P06FigureError("fig07: printed numbers without provenance rows: %s" % missing)
    text = " ".join(all_printed())
    for must in ("1,178,000", "168,000", "39/200", "3,100", "eaddb6e1", "f493f1b9", "14990fa5",
                 "author", "[T,F]", "Hypothesis", "0x6004"):
        if must not in text:
            raise c.P06FigureError("fig07: the figure does not print %r" % must)
    for bad in BANNED:
        if re.search(r"\b%s" % re.escape(bad), text, flags=re.I):
            raise c.P06FigureError("fig07: banned word %r in the figure text" % bad)
    return len(nums)


def verify_against_tex():
    path = os.path.normpath(os.path.join(c.HERE, "..", TEX))
    if not os.path.isfile(path):
        return "section 09 not reachable; frozen text used"
    with open(path, encoding="utf-8") as fh:
        tex = fh.read()
    want = ("\\num{1178000}", "\\num{168000}", "3,100", "39/200", "F1", "F12", "F13",
            "eaddb6e1", "f493f1b9", "14990fa5", "author-check", "25/3,000", "0/46",
            "6/2,000", "4/5,000", "0/8,500", "0/141", "0/150", "1,200/side",
            "874, 2219, 3524, 3948")
    absent = [w for w in want if w not in tex]
    if absent:
        raise c.P06FigureError("fig07: section 09 no longer contains %s" % absent)
    return "caption and section 09 carry all %d checked strings" % len(want)


# (first line, last line, text that must appear in those lines, whitespace-joined), at SHA
LIVE = (
    (6583, 6583, "def test_monitor_r20_randomized_safety_and_liveness_fuzz("),
    (6584, 6584, "600-seed randomized state-machine fuzzer"),
    (6586, 6586, "zero false latches on transient bench braking spikes"),
    (6587, 6588, "fast/sub/post-silence swaps, mid-window sags, periodic walking dips, OOR "
                 "frames, BusError brownouts, and dead buses"),
    (6601, 6601, "self.fail_next_6004 = False"),
    (6623, 6624, "elif self.down: return"),
    (6627, 6629, "self.rx.append(pb.param_reply_frame(p, self.params[p]))"),
    (6632, 6634, "if p is pb.Param.REMOTE_CONTROL and self.fail_next_6004:"),
    (6632, 6634, 'raise BusError("ENOBUFS")'),
    (6646, 6657, '"sub_swap_precharge", "fast_swap_precharge", "post_silence_precharge", '
                 '"pack_dips_precharge", "auto_off_pack_sag", "hover_near_49", '
                 '"transient_spike", "bench_reboot", "bus_error_brownout", "dead_bus",'),
    (6659, 6659, "for seed in range(600):"),
    (6669, 6669, "LIMITS.battery_timeout"),
    (6673, 6673, "dt = 0.05"),
    (6675, 6676, "gap_dur = round(rng.uniform(0.05, 0.35), 2)"),
    (6677, 6678, "gap_dur = round(rng.uniform(3.1, 4.0), 2)"),
    (6679, 6680, "else: gap_dur = round(rng.uniform(0.45, 2.8), 2)"),
    (6689, 6689, "for step in range(280): # 14.0 s"),
    (6713, 6717, "pb.Param.DISCHARGE_VOLTAGE: 60.0, pb.Param.OVERCURRENT: 80.0, "
                 "pb.Param.REMOTE_CONTROL: 0"),
    (6719, 6719, "board.fail_next_6004 = True"),
    (6724, 6727, "else: board.on_pack = True"),
    (6724, 6727, "pb.Param.DISCHARGE_VOLTAGE: 50.4, pb.Param.OVERCURRENT: 80.0, "
                 "pb.Param.REMOTE_CONTROL: 0"),
    (6733, 6735, "browned_out = True"),
    (6733, 6735, "pb.Param.DISCHARGE_VOLTAGE: 60.0, pb.Param.OVERCURRENT: 80.0"),
    (6776, 6776, "Bounded TX query rate across any 1.0 s window (<= 7 queries/s)"),
    (6779, 6779, "TX query flood"),
    (6965, 6965, "def test_monitor_r21_braking_bumps_zero_false_latch_and_oor_confirm_window("),
    (6967, 6968, "All 46 Opus p1 periodic arm-braking patterns"),
    (6967, 6968, "produce 0/46 false latches"),
    (7592, 7592, "def test_monitor_r22_fifo_readback_stall_and_intermittent_oor_fixes("),
    (7596, 7597, "per-param FIFO `deque[_PendingRead]` guarantees every write sends a fresh "
                 "pre-write `READ_PARAM(0x8001)`"),
    (7598, 7598, "with dropped OR delayed replies"),
    (7598, 7599, "catching sub-silence `80.0 A` brownouts"),
    (7602, 7603, "control-loop stall"),
    (7605, 7605, "intermittent `0.0 V` OOR frames"),
    (7657, 7657, 'raise BusError("ENOBUFS on 0x8001 write")'),
    (7682, 7682, "1a) NEON-R21-1 Variant 1"),
    (7693, 7693, "drop_next_oc_read = True"),
    (7698, 7698, "Mid-confirm sub-silence brownout resets live board to factory 60.0 V / 80.0 A"),
    (7711, 7711, "1b) NEON-R21-1 Variant 1B"),
    (7747, 7748, "1c) NEON-R21-1 Variant 2B"),
    (7747, 7748, "board reboots to 80.0 A during 0.6 s silence"),
    (7782, 7782, "1d) FIFO queue expiry"),
    (7783, 7783, "(i) mute board with [4.8, 5.4]"),
    (7824, 7824, "(ii) overlapping [written=False, written=True]"),
    (7838, 7838, "baseline sends 0x8001 read (dropped!) then BusError on 0x8001 write"),
    (7864, 7866, "pb._PendingRead(wanted=48.0, sent_at=5.0, written=True), "
                 "pb._PendingRead(wanted=50.4, sent_at=6.0, written=True),"),
    (7874, 7874, "2) OPUS-R21-1: >= 1.0 s control-loop stall"),
    (7884, 7884, "Silence restart at t=8.5 sends pre-write reads"),
    (7904, 7904, "3) OPUS-R21-2 (Scenario N): intermittent 0.0 V OOR frames"),
)
C1_DEF = "def test_monitor_r20_randomized_safety_and_liveness_fuzz("


def _show(repo, rev, path):
    return subprocess.run(["git", "--no-optional-locks", "-C", repo, "show",
                           "%s:%s" % (rev, path)],
                          capture_output=True, text=True, check=True).stdout.splitlines()


def _body(lines, head):
    i = next(k for k, ln in enumerate(lines) if ln.startswith(head))
    j = i + 1
    while j < len(lines) and not lines[j].startswith(("def ", "class ", "@")):
        j += 1
    return lines[i:j]


def verify_live():
    """Optional: re-read the test anchors from a robot checkout named by P06_ROBOT_REPO."""
    repo = os.environ.get("P06_ROBOT_REPO")
    if not repo:
        return "anchors frozen (set P06_ROBOT_REPO to re-read them at %s)" % SHA[:8]
    lines = _show(repo, SHA, TPC)
    bad = []
    for lo, hi, want in LIVE:
        got = " ".join(" ".join(ln.split()) for ln in lines[lo - 1:hi])
        if want not in got:
            bad.append("%s:%d-%d lacks %r" % (TPC, lo, hi, want))
    new, old = _body(lines, C1_DEF), _body(_show(repo, OLD, TPC), C1_DEF)
    if new != old:
        bad.append("the C1 test body differs between %s and %s" % (OLD, SHA[:8]))
    if bad:
        raise c.P06FigureError("fig07: anchors moved at %s:\n  %s" % (SHA[:8], "\n  ".join(bad)))
    return ("all %d test anchors re-read at %s; C1 body (%d lines) identical at %s"
            % (len(LIVE), SHA[:8], len(new), OLD))


# (round, seat file, first line, last line, text that must appear, whitespace-joined)
RCHK = (
    (20, "neon", 19, 19, "3,000-seed randomized state-machine fuzzer"),
    (20, "neon", 19, 19, "1,000-seed randomized adversarial fuzzer on the patched fix"),
    (20, "neon", 43, 43, "25/3,000"),
    (20, "neon", 43, 43, "brownout during retry/confirmation"),
    (20, "neon", 93, 93, "dead bus"),
    (20, "neon", 93, 93, "48.0 V bench + transient spikes"),
    (20, "opus", 26, 26, "1200 seeds on HEAD and on R19 (2400 runs)"),
    (20, "opus", 38, 38, "never writes `0x8003=48.0` onto a fitted pack (R19 did so in 2 of 400 "
                         "swap seeds)"),
    (20, "opus", 251, 251, "2400 runs, 0 crashes"),
    (21, "carbon", 22, 22, "`1,178,000` ticks"),
    (21, "carbon", 22, 22, "`3,100` randomized"),
    (21, "carbon", 22, 22, "`380` ticks each"),
    (21, "carbon", 22, 22, "**0 invariant violations**"),
    (21, "carbon", 22, 22, "across all `3,100` seeds"),
    (21, "carbon", 22, 22, "sub-silence and post-silence brownouts"),
    (21, "carbon", 22, 22, "hot pack swaps"),
    (21, "carbon", 22, 22, "walking-load voltage dips"),
    (21, "carbon", 22, 22, "bench braking bumps"),
    (21, "carbon", 22, 22, "out-of-range glitches"),
    (21, "carbon", 22, 22, "partial `BusError`s"),
    (21, "carbon", 22, 22, "SocketCAN local loopback echoes"),
    (21, "carbon", 22, 22, "dropped/delayed `READ_PARAM` replies"),
    (21, "neon", 22, 22, "200 BENCH brownout/BusError/dropped-read seeds + 200 12S pack seeds"),
    (21, "neon", 65, 65, "varying silence, dropped/delayed reads, brownouts, and `BusError`s"),
    (21, "neon", 65, 65, "blind `80.0 A -> 20.0 A` overwrites without a pre-write read in "
                         "**39/200 seeds**"),
    (21, "neon", 115, 115, "**0/200** erroneous `48.0 V` writes on a 12S pack"),
    (21, "opus", 36, 36, "Fourteen black-box Monitor fault scenarios (A-N) all fail closed"),
    (21, "opus", 37, 37, "brownouts, a BusError at every frame, braking bumps, source swaps"),
    (21, "opus", 36, 37, "source swaps, hovers and mute boards"),
    (21, "opus", 158, 158, "0/141 deterministic and 0/150 randomised"),
    (22, "neon", 13, 13, "**769 passed"),
    (22, "neon", 16, 16, "6,000-seed general stateful `Monitor` fuzzer"),
    (22, "neon", 16, 16, "2,000-seed handoff/BusError-targeted fuzzer (caught `6/2,000` silent "
                         "false-cleans, all on `[written=True, written=False]`)"),
    (22, "neon", 47, 47, "6/6 on `[written=True, written=False]`"),
    (22, "neon", 65, 65, "drops from `6/2,000` to `0/2,000`"),
    (22, "neon", 84, 84, "6,000-seed invariant assertion (zero mutations in `setup_pending()`)"),
    (22, "neon", 84, 84, "Control-loop stalls `>= 1.0 s`"),
    (22, "carbon", 15, 15, "**796 passed, 3 xfailed**"),
    (22, "carbon", 17, 17, "8,500+ total seeds across three fuzzer models, including SocketCAN "
                           "bounded-TX-queue modeling"),
    (22, "carbon", 30, 30, "replaced single-slot `_reads` with `dict[Param, deque[_PendingRead]]`"),
    (22, "carbon", 31, 31, "(dropped on CAN)"),
    (22, "carbon", 32, 32, 'BusError("ENOBUFS")'),
    (22, "carbon", 34, 34, "silently drops it"),
    (22, "carbon", 34, 34, "`874`, `2219`, `3524`, `3948`"),
    (22, "carbon", 34, 34, "5,000-seed bounded-TX-queue fuzzer"),
    (22, "carbon", 74, 74, "drops `SILENT_OBLIGATION_LOSS` from 4 to 0"),
    (22, "carbon", 94, 94, "Actively fuzzed across 1,500+ ticks"),
    (22, "carbon", 95, 95, "Sub-silence brownout detection"),
    (22, "carbon", 95, 95, "when zero `BusError`s occur"),
    (22, "carbon", 96, 96, "0/8,500 randomized seeds ever wrote `48.0 V` onto a simulated "
                           "`>= 48.8 V` pack"),
    (22, "opus", 23, 23, "`fifo_probe.py` and `fifo_probe4.py`"),
    (22, "opus", 36, 36, "**799 passed, 3 xfailed**"),
    (22, "opus", 66, 66, "(a sub-silence brownout)"),
    (22, "opus", 67, 67, "(b) drops the baseline's pre-write reply"),
    (22, "opus", 67, 67, "(c) also injects a `BusError`"),
    (22, "opus", 81, 83, "=== drop_baseline_reply=True fail_setup_write=True <-- defect "
                         "key_cycle_owed: None readback_lost : None"),
    (22, "opus", 101, 101, "neither `key_cycle_owed` nor `readback_lost`"),
    (22, "opus", 114, 114, "(a), (b), (d) unchanged"),
)
SEAT_FILE = {"opus": "opus", "carbon": "carbon", "neon": "neon"}


def reports_dir():
    env = os.environ.get("P06_REPORTS_DIR")
    if env:
        return env
    return os.path.normpath(os.path.join(c.HERE, "..", "..", "..", "..", "..", "scratch",
                                         "2026-12-07-tk-full-audit", "reports"))


def verify_reports():
    """Optional: re-read the report anchors from the council reports folder."""
    folder = reports_dir()
    if not os.path.isdir(folder):
        return "council reports not reachable; %d report anchors frozen" % len(RCHK)
    cache, bad = {}, []
    for rnd, seat, lo, hi, want in RCHK:
        name = REP % (rnd, SEAT_FILE[seat])
        if name not in cache:
            with open(os.path.join(folder, name), encoding="utf-8") as fh:
                cache[name] = fh.read().splitlines()
        got = " ".join(" ".join(ln.split()) for ln in cache[name][lo - 1:hi])
        if " ".join(want.split()) not in got:
            bad.append("%s:%d-%d lacks %r" % (name, lo, hi, want))
    if bad:
        raise c.P06FigureError("fig07: report anchors moved:\n  %s" % "\n  ".join(bad))
    return "all %d report anchors re-read" % len(RCHK)


META = {
    "stem": STEM,
    "width": "wide",
    "height_in": None,             # set by main() from the content
    "design_height_in": 3.66,
    "height_note": "taller than the 3.66 in design height: the 12-campaign ledger with outcome "
                   "lines, the 12 x 12 matrix with nine footnotes and the two-column inset need "
                   "the room at 7 pt with no overlaps",
    "tex": TEX + ":10-16 (figure*, \\tkwidegraphic; caption :13-14)",
    "sources": [TPC + "@14990fa5", TPC + "@eaddb6e", TEX, PLAN, R20A, R20C, R21A, R21B, R21C,
                R22A, R22B, R22C],
    "provenance": [
        # axis and grouping
        ("(a) log axis", "seeds (count, log scale), ticks at 100, 300, 1,000, 3,000 and 10,000",
         "plan-doc", PLAN + ":727"),
        ("(a) ticks column", "printed only where a source reports ticks; en dash = not "
         "reported; n/a for named test cases", "plan-doc", PLAN + ":730-734; " + TEX + ":41-52"),
        ("(a) commit groups", "f493f1b: F3, F4; eaddb6e: F5, F6, F7; 14990fa5: F1, F12, F2, "
         "F8, F9, F10, F11 (committed first; iter. 20, 21, 22)", "plan-doc",
         PLAN + ":723-726; " + TEX + ":41-52"),
        ("campaigns drawn", "T3 rows 1-12; the mutation row (13) is drawn in fig09",
         "plan-doc", PLAN + ":830; " + TEX + ":53, :58"),
        # C1
        ("C1 seeds", "600 seeds: range(600)", "committed-test", TPC + ":6584, :6659"),
        ("C1 steps", "280 steps of dt 0.05 s (14.0 s) per seed", "committed-test",
         TPC + ":6673, :6689"),
        ("C1 ticks", "168,000 = 600 x 280, the author's product (printed in italics)",
         "author-check", TEX + ":24, :41; " + TPC + ":6659, :6689"),
        ("C1 outcome", "passes in every seat's pytest gate (799, 796 and 769 passed)",
         "reviewer-gate", TEX + ":41; " + R22A + ":36; " + R22B + ":15; " + R22C + ":13"),
        ("C1 history", "test body identical at eaddb6e1 and 14990fa5 (git show)",
         "committed-test", TPC + ":6583-6779@eaddb6e,14990fa5; " + TEX + ":24"),
        ("C1 scenarios", "10 named fault scenarios", "committed-test", TPC + ":6646-6657"),
        # C2
        ("C2", "46 periodic arm-braking patterns on a 48.0 V bench supply; 0/46 false latches",
         "committed-test", TPC + ":6965-6968"),
        # C3, C4
        ("C3 seeds", "3,000-seed randomized state-machine fuzzer (f493f1b9)", "reviewer-probe",
         R20C + ":19"),
        ("C3 outcome", "25/3,000 lost obligations (brownout during retry/confirmation)",
         "reviewer-probe", R20C + ":43"),
        ("C4 seeds", "1,200 seeds per side, on f493f1b9 and on R19 (2,400 runs)",
         "reviewer-probe", R20A + ":26"),
        ("F4 outcome", "f493f1b9 never wrote 48.0 V onto a fitted pack; baeb2e66 did in 2 of 400 "
         "swap seeds", "reviewer-probe", R20A + ":38"),
        # C5, C6, C7
        ("C5", "3,100 seeds, 380 ticks each, 1,178,000 ticks; 0 invariant violations across "
         "all 3,100 seeds", "reviewer-probe", R21B + ":22"),
        ("C5 invariants", "not itemized in the report", "author-check", R21B + ":22; " + TEX
         + ":45"),
        ("C6 seeds", "200 BENCH + 200 12S pack seeds", "reviewer-probe", R21C + ":22"),
        ("C6 BENCH outcome", "39/200 seeds with blind 80.0 A -> 20.0 A overwrites without a "
         "pre-write read", "reviewer-probe", R21C + ":65"),
        ("C6 pack outcome", "0/200 erroneous 48.0 V writes on a 12S pack", "reviewer-probe",
         R21C + ":115"),
        ("C7", "14 black-box scenarios (A-N), all fail closed", "reviewer-probe",
         R21A + ":36-37"),
        ("C7 braking bumps", "0/141 deterministic and 0/150 randomized", "reviewer-probe",
         R21A + ":158"),
        # C8-C11
        ("C8", "6,000-seed general fuzzer; 0 setup_pending mutations (its invariant "
         "assertion)", "reviewer-probe", R22C + ":16, :84"),
        ("C9", "2,000-seed targeted fuzzer; 6/2,000 silent false-cleans, all [T,F]",
         "reviewer-probe", R22C + ":16, :47"),
        ("C10 seeds", "8,500+ seeds across three fuzzer models", "reviewer-probe",
         R22B + ":17"),
        ("C10 pack writes", "0/8,500 seeds wrote 48.0 V onto a >= 48.8 V pack",
         "reviewer-probe", R22B + ":96"),
        ("C10 bounded TX queue", "5,000-seed fuzzer; 4/5,000 silent losses on seeds 874, 2219, "
         "3524, 3948 (SILENT_OBLIGATION_LOSS)", "reviewer-probe", R22B + ":34, :74"),
        ("C10 ticks", "1,500+ ticks count stall fuzzing only, so the ticks cell is an en dash",
         "author-check", R22B + ":94"),
        ("C11", "fifo_probe.py and fifo_probe4.py, cases (a)-(d)", "reviewer-probe",
         R22A + ":23, :67, :71-90, :114"),
        ("C11 outcome", "case (c) loses both key_cycle_owed and readback_lost",
         "reviewer-probe", R22A + ":67, :81-85, :101"),
        # C12
        ("C12 cases", "FIFO cases 1a, 1b, 1c, 1d (i), 1d (ii) and [T,T]; stall (2); Scenario N "
         "OOR (3)", "committed-test",
         TPC + ":7592-7926 (:7682, :7711, :7747, :7782-7783, :7824, :7864-7866, :7874, :7904)"),
        ("C12 outcome", "passes in every seat's gate; no [T,F] case", "reviewer-gate",
         TEX + ":25, :52"),
        # matrix, one row per column
        ("matrix C1", "F: post-silence and hot swaps, walking dips, braking spikes (docstring); "
         "F*: sub-silence brownout; r*: OOR frames (docstring only); r: BusError (one 0x6004 "
         "write), dropped READ (a down board drops reads; dead buses)", "committed-test",
         TPC + ":6584-6588, :6623-6624, :6632-6634, :6675-6680, :6724-6727, :6733-6735"),
        ("matrix C2", "F: braking bump", "committed-test", TPC + ":6967-6968"),
        ("matrix C3", "r: brownout during retry/confirmation (sub- and post-silence), "
         "48.0 V bench + transient spikes, dead bus", "reviewer-probe", R20C + ":43, :93"),
        ("matrix C4", "F: hot pack swap (swap seeds)", "reviewer-probe", R20A + ":38"),
        ("matrix C5", "F: sub- and post-silence brownouts, hot pack swaps, walking-load dips, "
         "bench braking bumps, out-of-range glitches, partial BusErrors, loopback echoes, "
         "dropped/delayed READ_PARAM replies", "reviewer-probe", R21B + ":22"),
        ("matrix C6", "F: dropped and delayed reads; r: brownouts with varying silence, "
         "BusErrors", "reviewer-probe", R21C + ":65"),
        ("matrix C7", "F: braking bumps, a BusError at every frame; r: brownouts, source "
         "swaps, mute boards", "reviewer-probe", R21A + ":36-37"),
        ("matrix C8", "r*: control-loop stalls >= 1.0 s named beside the 6,000-seed assertion",
         "author-check", R22C + ":84"),
        ("matrix C9", "r: BusError (handoff/BusError-targeted)", "reviewer-probe", R22C + ":16"),
        ("matrix C10", "F: bounded TX queue, control-loop stall; r: sub-silence brownout; r*: "
         "BusError and dropped READ from the [T,F] trace", "reviewer-probe",
         R22B + ":17, :31-34, :94, :95"),
        ("matrix C11", "F: sub-silence brownout, dropped pre-write reply, BusError",
         "reviewer-probe", R22A + ":66-67"),
        ("matrix C12", "F: sub- and post-silence brownouts, OOR frames, BusError, dropped or "
         "delayed replies, control-loop stall", "committed-test",
         TPC + ":7598-7605, :7657, :7693, :7698, :7747-7748, :7838, :7874, :7884, :7904"),
        # footnotes
        ("note 1", "sub-silence gaps of 0.45 to 2.8 s end on the pack with params 50.4 V, "
         "80 A (factory trip) and 0; bus_error_brownout also resets in place", "committed-test",
         TPC + ":6679-6680, :6724-6727, :6733-6735"),
        ("note 2", "sub-silence brownout detection verified when zero BusErrors occur",
         "reviewer-probe", R22B + ":95"),
        ("note 3", "the docstring names OOR frames; no scenario emits one", "author-check",
         TPC + ":6588, :6646-6779"),
        ("note 4", "the only injected send failure: BusError on the 0x6004 (REMOTE_CONTROL) "
         "write", "committed-test", TPC + ":6601, :6632-6634, :6719"),
        ("note 5", "C10's BusError and dropped-reply cells rest on its [T,F] trace",
         "reviewer-probe", R22B + ":31-34"),
        ("note 6", "C1 asserts at most 7 queries/s (TX query flood): an oracle",
         "committed-test", TPC + ":6776-6779"),
        ("note 7", "FuzzBoard appends each READ_PARAM reply at once", "committed-test",
         TPC + ":6627-6629"),
        ("note 8", "dropped/delayed replies, never reordered ones", "author-check",
         R21B + ":22; " + R21C + ":65; " + TPC + ":7598"),
        ("note 9", "control-loop stalls named beside the 6,000-seed invariant assertion",
         "reviewer-probe", R22C + ":84"),
        # (c) inset and overlays
        ("(c) C5", "3,100 seeds, 1,178,000 ticks; invariants not itemized; 0 invariant "
         "violations across all 3,100 seeds", "reviewer-probe", R21B + ":22"),
        ("(c) C6 BENCH", "200 seeds, ticks not reported; checks a pre-write read before each "
         "overcurrent write; 39/200 seeds with blind 80.0 A -> 20.0 A overwrites",
         "reviewer-probe", R21C + ":22, :65"),
        ("(c) shared classes", "brownouts, BusErrors, dropped or delayed replies",
         "reviewer-probe", R21B + ":22; " + R21C + ":65"),
        ("(c) hypothesis", "the two campaigns checked different properties", "author-check",
         PLAN + ":812"),
        ("(c) note", "14990fa5 later gave each parameter its own pending-read FIFO "
         "(the single-slot _reads became a per-parameter deque)",
         "docstring", R22B + ":30; " + TPC + ":7595-7599"),
        ("foot line", "C1 and C12 pass at 14990fa5 and neither reports the [T,F] loss; C9, C10 "
         "and C11 found it", "author-check", TEX + ":25, :49-52"),
        ("footer", "every campaign simulated; reviewer probes ran on isolated clones and are "
         "not committed", "author-check", TEX + ":15, :59"),
    ],
    "flags": [
        FLAG_HEIGHT,
        "Campaign identifiers renamed F1-F12 (Table 4) to avoid collision with commissioning "
        "gates C1-C9a.",
        FLAG_C9,
        "The figure draws 12 campaigns (F1-F12); F13 (mutation runs) is drawn in fig09.",
    ],
}


def main():
    note_tex = verify_against_tex()
    note_live = verify_live()
    note_rep = verify_reports()
    m_fig, m_ax = c.canvas("wide", 5.0)
    for row_p in (0.12, 0.11):
        M = measure(m_ax, row_p)
        L0 = layout(M)
        diff = L0["bottom_c"] - L0["bottom_a"]
        slack_a, slack_c = max(0.0, diff), max(0.0, -diff)
        L = layout(M, slack_a, slack_c)
        bottom = max(L["bottom_a"], L["bottom_c"])
        H = math.ceil((bottom + CONTENT_MIN) * 100.0 - 1e-6) / 100.0
        if H <= H_MAX:
            break
    c.plt.close(m_fig)
    META["height_in"] = H
    META["flags"][0] = FLAG_HEIGHT.format(H=H, T=H + CAPTION_IN,
                                          fit=FIT_TOP if H + CAPTION_IN <= TOP_IN else FIT_PAGE)
    c9_long = M["alts"]["F9"][0] == next(cp for cp in CAMPAIGNS if cp["code"] == "F9")["outs"][0][1][0]
    META["flags"][META["flags"].index(FLAG_C9) if FLAG_C9 in META["flags"]
                  else META["flags"].index(FLAG_C9_SHORT)] = FLAG_C9 if c9_long else FLAG_C9_SHORT
    fit = ["fig07: %s is %.3f in (limit %s %.3f)" % (w, v, op, lim) for w, v, lim, op in M["rep"]
           if (v > lim + 1e-9 if op == "<=" else v < lim - 1e-9)]
    fit += structure_problems()

    if os.environ.get("P06_MEASURE"):
        for w, v, lim, op in M["rep"]:
            bad = v > lim + 1e-9 if op == "<=" else v < lim - 1e-9
            print("%s %6.3f %s %6.3f  %s" % ("!!" if bad else "  ", v, op, lim, w))
        print("chosen:", {k: v for k, v in M["alts"].items()})
        print("row pitch %.3f, legend rows %d, checks lines %d, quote lines %d"
              % (M["row_p"], len(M["leg_rows"]), M["n_ck"], M["n_q"]))
        print("bottoms: (a) %.3f, (c) %.3f before slack; slack (a) %.3f, (c) %.3f"
              % (L0["bottom_a"], L0["bottom_c"], slack_a, slack_c))
        print("(b) cells %.3f-%.3f, notes end %.3f, (c) title %.3f"
              % (L["B"]["cell_top"], L["B"]["cells_bottom"], L["B"]["notes"][-1],
                 L["C"]["title"]))
        print("H = %.2f in (H + caption %.2f, top limit %.2f)" % (H, H + CAPTION_IN, TOP_IN))
        print("\n".join(fit) or "no fit problems")
        return "fig07: measured only"

    if fit:
        raise c.P06FigureError("\n".join(fit))
    if H + CAPTION_IN > TEXTHEIGHT_IN:
        raise c.P06FigureError("fig07: %.2f in plus the caption no longer fits a page" % H)
    n_nums = self_check()
    fig, ax = c.canvas("wide", H)
    draw_a(ax, L["A"], H, M)
    draw_b(ax, L["B"], H, M)
    draw_c(ax, L["C"], H)
    if DIVIDER:
        c.line(ax, [DIVIDER_X] * 2, [DIVIDER_Y0, H - TITLE_DY + CAP8], color=c.HAIR, lw=0.5,
               z=1)
    c.txt(ax, X_L, FOOT_Y, FOOT_LINE)
    c.footer(ax, X_L, FOOTER_Y, FOOTER)
    n_guides = draw_guides(fig, ax, L["A"], H) if GUIDES else 0
    c.save(fig, STEM, geometry=True, extra_problems=margin_problems(fig, ax))
    return ("fig07: H %.2f in, 12 campaigns + 1 sub-row, 12 x 12 matrix (row pitch %.2f), "
            "%d guide stubs, %d printed numbers with provenance; %s; %s; %s"
            % (H, M["row_p"], n_guides, n_nums, note_tex, note_live, note_rep))


if __name__ == "__main__":
    c.run_main(lambda: print(main()))
