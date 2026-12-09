"""Figure 4 (Section 5): forensic anatomy of Episode 1 (hand1/firmware-app,
Rounds 24-33). Pure Inter >= 7 pt (zero mathtext fallbacks), panel letters
only, compact wide-tier height so the figure floats cleanly with prose.

Run:  python3 -B figures/make_fig_hand1_r25_r32_anatomy.py
"""

from __future__ import annotations

from matplotlib.patches import Rectangle

import _p02_common as c

tk = c.tk
STEM = "fig_hand1_r25_r32_anatomy"
SECTION = "05_episode1_hand1.tex"

H = 5.55                       # compact 6.50 x 5.55 in (taller panel b bars; shares page with prose under [tbp])
BASE_DY = 0.035
MIN_W = 0.02
RIGHT = 6.44

WINDOW_FILL = c.mix(c.SUBJECT[0], 0.65)
TRAP_FILL = c.mix(c.ALERT[0], 0.45)
ESCAPE_FILL = c.mix(c.SUBJECT[0], 0.6)

# Panel a: one line-number scale for both file versions
X0 = 0.84
L_SPAN = 5.00
LX = 3.82
BAR_H = 0.155
A_HEAD = H - 0.14
R31_TOP = H - 0.34
R31_B = R31_TOP - BAR_H
MP_Y = R31_TOP + 0.08
ROW_P = 0.116
TRACK_H = 0.056
ROW0 = R31_B - 0.092
N_ROWS = 8
R32_TOP = ROW0 - (N_ROWS - 1) * ROW_P - TRACK_H / 2 - 0.10
R32_B = R32_TOP - BAR_H
A_BOTTOM = R32_B - 0.145

# Panel b: two strips on one round axis
B_HEAD = A_BOTTOM - 0.15
SX0, SX1 = 0.62, RIGHT
S_XLIM = (-1.85, 9.55)
X_BASE = -1.25
B_TITLE_Y = B_HEAD - 0.155
T_TOP = B_TITLE_Y - 0.06
T_H = 0.58
T_YMAX = 18000.0
S_TOP = T_TOP - T_H - 0.06
S_H = 0.74
S_YLIM = (1.8, 12.0)
TICK1_Y = S_TOP - S_H - 0.14
TICK2_Y = TICK1_Y - 0.12
B_XLAB_Y = TICK2_Y - 0.16
B_BOTTOM = B_XLAB_Y - 0.03
DODGE = {"N": -0.18, "C": 0.0, "O": 0.18}
MS = {"o": 3.9, "s": 3.5, "^": 4.4}

# Panel c: seats x defect classes
C_HEAD = B_BOTTOM - 0.15
BR_LAB_Y = C_HEAD - 0.155
BR_Y = C_HEAD - 0.180
HC_TOP = C_HEAD - 0.215
HC_H = 0.290
SEAT_ORDER = ("O", "N", "C")
ROW_H = {"O": 0.22, "N": 0.36, "C": 0.22}
CX0 = 0.79
CGAP = 0.04
CHIP_H = 0.140
CHIP_PAD = 0.05
C_BOTTOM = HC_TOP - HC_H - sum(ROW_H.values())


def lx0(n):
    return X0 + (n - 1) * L_SPAN / 2506.0


def lx1(n):
    return X0 + n * L_SPAN / 2506.0


def span(a, b):
    x0, x1 = lx0(a), lx1(b)
    if x1 - x0 < MIN_W:
        m = 0.5 * (x0 + x1)
        x0, x1 = m - MIN_W / 2, m + MIN_W / 2
    return x0, x1 - x0


def rect(cv, x, y, w, h, fc, ec="none", lw=0.0, ls="solid", z=2.0, r=None):
    p = Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls,
                  joinstyle="miter", zorder=z, clip_on=False)
    cv.add_patch(p)
    return p


def text(cv, x, y, s, ha="left", colour=None, fs=None, bold=False, z=6, **kw):
    return cv.text(x, y, s, ha=ha, va="baseline", fontsize=fs or c.FS_SMALL,
                   fontweight="bold" if bold else "normal", color=colour or c.INK,
                   zorder=z, **kw)


def fits(t, x_max):
    fig = t.figure
    x = t.get_position()[0]
    w = c.text_size_in(fig, t)[0]
    if x + w > x_max + 1e-3:
        raise AssertionError("%r ends at %.3f in, beyond %.3f in" % (t.get_text(), x + w, x_max))
    return w


def leader(cv, xs, ys):
    cv.plot(xs, ys, color=c.SLATEDEEP, lw=c.LW_LEADER, ls="-", solid_capstyle="butt",
            clip_on=False, zorder=5)


def rng(a, b):
    return ":%d%s%d" % (a, c.EN, b)


SEGMENTS = (
    ("private descriptor captures", 171, 281,
     r"\emph{Private descriptor captures} (\tkcode{:171}--\tkcode{281})"),
    ("raw ctypes pointer readers", 284, 292,
     r"\emph{Raw \tkcode{ctypes} pointer readers} (\tkcode{:284}--\tkcode{292})"),
    ("six import-time C-struct calibrations", 295, 442,
     r"\emph{Six C-struct calibrations} (\tkcode{:295}--\tkcode{442})"),
    (None, 443, 755, None),
    ("allowlisted BFS walker _scan_tk_ref", 756, 1121,
     r"\emph{Allowlisted BFS walker} (\tkcode{_scan_tk_ref}, \tkcode{:756}--\tkcode{1121})"),
    ("heap walk _has_unaccounted_opaque_tk_pin", 1123, 1317,
     r"\emph{Whole-heap refcount liveness walk} (\tkcode{_has_unaccounted_opaque_tk_pin}, \tkcode{:1123}--\tkcode{1317})"),
    (None, 1318, 1365, None),
    ("scrubber _scrub_sys_last_tk", 1366, 1458,
     r"scrubber \tkcode{_scrub_sys_last_tk} (\tkcode{:1366}--\tkcode{1458})"),
)


def check_sources(d):
    tex = d["tex"]
    rows = tex["table3"]
    t3 = {r[0]: r for r in rows}
    r31, r32, r33 = t3["R31"], t3["R32"], tex["r33"]
    s32 = tex["r32"]
    blk = tex["r31_forensic_block"]
    part = tex["r31_partition"]

    n = c.assert_in_tex(SECTION, *[t for _l, _a, _b, t in SEGMENTS if t])
    n += c.assert_in_tex(
        SECTION,
        r"\num{%d} lines of \tkcode{app/main.py} (\tkcode{:%d}--\tkcode{%d}, \tkqty{%.1f}{\percent} of the entire GUI module)"
        % (blk[2], blk[0], blk[1], blk[3]),
        r"monkeypatch of \tkcode{_tkinter.create} (\tkcode{:2205}--\tkcode{2224}, \tkcode{:2390}--\tkcode{2392})",
        r"\tkcode{app/main.py} shrank from \num{%d} to \num{%d} lines (\num{%d} net lines, \tkqty{%.1f}{\percent}; \num{+%d}/\num{-%d})"
        % (r31[3], r32[3], s32["app_diff"][2], s32["app_pct"], s32["app_diff"][0], s32["app_diff"][1]),
        r"shrank from \num{%d} to \num{%d} lines" % (r31[5], r32[5]),
        r"from Tier~3 to Tier~1 in \num{43} lines of pure Python",
        r"at \tkcode{app/main.py:1116}",
        r"paired with a \num{42}-line $O(1)$ teardown helper \tkcode{_clear_session_sys_last(pre_last)} (\tkcode{app/main.py:355}--\tkcode{396})",
        r"R33 & \tkcode{%s} & %d & +%d & {---} & {---} & \tkid{%s}"
        % (r33["sha"], r33["app"], r33["delta"], c.triplet(r33["scores"])),
    )
    return n


def panel_a(fig, cv, d):
    tex = d["tex"]
    t3 = {r[0]: r for r in tex["table3"]}
    r31, r32 = t3["R31"], t3["R32"]
    blk = tex["r31_forensic_block"]
    s32 = tex["r32"]
    n31, n32 = r31[3], r32[3]
    b0, b1 = blk[0], blk[1]
    yc31 = R31_B + BAR_H / 2

    rect(cv, lx0(1), R31_B, lx1(n31) - lx0(1), BAR_H, fc=c.NEUTRAL[1])
    rect(cv, lx0(b0), R31_B, lx1(b1) - lx0(b0), BAR_H, fc=c.ALERT[1], z=2.1)
    patch_x = []
    for a, b in tex["r31_marks"]["tkinter_create_patch"]:
        x, w = span(a, b)
        rect(cv, x, R31_B, w, BAR_H, fc=c.VERMILION, z=2.2)
        patch_x.append(x + w / 2)
    rect(cv, lx0(1), R31_B, lx1(n31) - lx0(1), BAR_H, fc="none", ec=c.SLATE, lw=0.5, z=2.3)

    text(cv, X0 - 0.06, yc31 - BASE_DY, "R31 %s" % r31[2], ha="right")
    text(cv, lx1(n31) + 0.06, yc31 - BASE_DY, "%s lines" % c.fmt_int(n31))
    text(cv, 0.5 * (lx0(b0) + lx1(b1)), yc31 - BASE_DY,
         "Tier-3 heap forensics %s \u00b7 %s lines (%s\u2009%%)"
         % (rng(b0, b1), c.fmt_int(blk[2]), c.fmt_num(blk[3], 1)), ha="center")
    text(cv, 0.5 * (lx1(b1) + patch_x[0] - 0.03), yc31 - BASE_DY, "core GUI logic", ha="center")
    (pa, pb), (qa, qb) = tex["r31_marks"]["tkinter_create_patch"]
    text(cv, RIGHT, MP_Y, "_tkinter.create monkeypatch %s, %s" % (rng(pa, pb), rng(qa, qb)),
         ha="right")
    for x in patch_x:
        leader(cv, [x, x], [R31_TOP + 0.005, MP_Y - 0.03])

    guide = dict(color=c.HAIR, lw=c.LW_LEADER, ls="-", clip_on=False, zorder=1.0)
    y_last = ROW0 - (N_ROWS - 1) * ROW_P - TRACK_H / 2
    for x in (lx0(b0), lx1(b1)):
        cv.plot([x, x], [R31_B, y_last], **guide)
    for i, (label, a, b, _t) in enumerate(SEGMENTS):
        yc = ROW0 - i * ROW_P
        rect(cv, lx0(b0), yc - TRACK_H / 2, lx1(b1) - lx0(b0), TRACK_H, fc=c.TINT, z=1.5)
        x, w = span(a, b)
        named = label is not None
        rect(cv, x, yc - TRACK_H / 2, w, TRACK_H, fc=c.ALERT[1] if named else c.ALERT[0],
             ec=c.VERMILION if named else c.ALERT[2], lw=0.5, z=2.0)
        t = text(cv, LX, yc - BASE_DY, "%s %s" % (label or "other forensic code", rng(a, b)),
                 colour=c.INK if named else c.SLATEDEEP)
        fits(t, RIGHT)

    yc32 = R32_B + BAR_H / 2
    rect(cv, lx0(1), R32_B, lx1(n32) - lx0(1), BAR_H, fc=c.NEUTRAL[0], ec=c.SLATE, lw=0.6,
         ls=c.POST_LS, z=2.0)
    cs0, cs1 = s32["clear_session"]
    pl = s32["pre_last_line"]
    marks = []
    for a, b in ((cs0, cs1), (pl, pl)):
        x, w = span(a, b)
        rect(cv, x, R32_B + 0.012, w, BAR_H - 0.024, fc=c.COBALT, z=2.2)
        marks.append(x + w / 2)
    text(cv, X0 - 0.06, yc32 - BASE_DY + 0.05, "R32 %s" % r32[2], ha="right")
    text(cv, X0 - 0.06, yc32 - BASE_DY - 0.065, "post-snapshot", ha="right", colour=c.SLATE)

    y_lab = R32_B - 0.145
    t_pl = text(cv, marks[1] + 0.06, y_lab, "pre_last :%d" % pl, ha="right")
    w_pl = c.text_size_in(fig, t_pl)[0]
    text(cv, marks[1] + 0.06 - w_pl - 0.12, y_lab,
         "_clear_session_sys_last %s" % rng(cs0, cs1), ha="right")
    for x in marks:
        leader(cv, [x, x], [R32_B - 0.008, y_lab + 0.095])

    text(cv, LX, yc32 - BASE_DY + 0.05,
         "%s lines (%s; %s\u2009%%)" % (c.fmt_int(n32), c.fmt_int(s32["app_diff"][2]),
                                        c.fmt_num(s32["app_pct"], 1)))
    y_sn = yc32 - BASE_DY - 0.065
    cv.plot([LX + 0.03], [y_sn + 0.027], ls="none", marker="s", markersize=3.6,
            markerfacecolor=c.COBALT, markeredgecolor=c.COBALT, clip_on=False, zorder=6)
    t = text(cv, LX + 0.10, y_sn,
             "%d-line O(1) identity snapshot (1 + %d lines)" % (s32["snapshot_lines"], cs1 - cs0 + 1))
    fits(t, RIGHT)

    c.panel_header(cv, 0.06, A_HEAD, "a", "")


def sx(x):
    return SX0 + (x - S_XLIM[0]) / (S_XLIM[1] - S_XLIM[0]) * (SX1 - SX0)


def zones(ax):
    ax.axvspan(0.5, 7.5, facecolor=WINDOW_FILL, edgecolor="none", zorder=0.3)
    ax.axvspan(7.5, S_XLIM[1], facecolor=c.TINT, edgecolor="none", zorder=0.2)
    c.lock_divider(ax, 7.5)


def seat_key(cv, fig, x_right, y):
    items = [("N", c.SEAT_NAME["N"]), ("C", c.SEAT_NAME["C"]), ("O", c.SEAT_NAME["O"]),
             (None, "post-snapshot record")]
    widths = [0.09 + c.text_size_in(fig, s, c.FS_SMALL)[0] for _k, s in items]
    gap = 0.15
    x = x_right - sum(widths) - gap * (len(items) - 1)
    yc = y + 0.028
    for (seat, s), w in zip(items, widths):
        if seat:
            m = c.SEAT_MARKER[seat]
            cv.plot([x + 0.03], [yc], ls="none", marker=m, markersize=MS[m],
                    markerfacecolor=c.SEAT_COLOUR[seat], markeredgecolor=c.SEAT_COLOUR[seat],
                    markeredgewidth=0.5, clip_on=False, zorder=6)
        else:
            cv.plot([x + 0.03], [yc], ls="none", marker="o", markersize=MS["o"],
                    markerfacecolor=c.PAPER, markeredgecolor=c.SLATEDEEP, markeredgewidth=0.9,
                    clip_on=False, zorder=6)
        text(cv, x + 0.09, y, s, colour=c.SLATEDEEP)
        x += w + gap


def panel_b(fig, cv, d):
    tex = d["tex"]
    rows = tex["table3"]
    r33 = tex["r33"]
    xs = [X_BASE] + list(range(len(rows) - 1))
    x33 = xs[-1] + 1
    names = [r[0] for r in rows] + ["R33"]
    shas = [r[2] for r in rows] + [r33["sha"]]
    pos = xs + [x33]
    post = {"R32", "R33"}

    at = c.axes_in(fig, SX0, T_TOP - T_H, SX1 - SX0, T_H)
    c.style_axes(at, None)
    at.set_xlim(*S_XLIM)
    at.set_ylim(0.0, T_YMAX)
    at.set_xticks([])
    at.set_yticks([])
    at.spines["left"].set_visible(False)
    zones(at)
    for x, r in zip(xs, rows):
        name, test = r[0], r[5]
        hollow = name in post
        at.bar([x], [test], width=0.56, color=c.PAPER if hollow else c.NEUTRAL[2],
               edgecolor=c.SLATE, linewidth=0.6 if hollow else 0.5,
               linestyle=c.POST_LS if hollow else "solid", zorder=2)
        at.annotate(c.fmt_int(test), (x, test), xytext=(0.0, 1.5), textcoords="offset points",
                    ha="center", va="bottom", fontsize=c.FS_SMALL, color=c.INK,
                    annotation_clip=False)
    at.text(x33, 0.5 * T_YMAX, "n/a", ha="center", va="center", fontsize=c.FS_SMALL,
            color=c.SLATEDEEP)

    ax = c.axes_in(fig, SX0, S_TOP - S_H, SX1 - SX0, S_H)
    c.style_axes(ax, "y")
    ax.set_xlim(*S_XLIM)
    ax.set_ylim(*S_YLIM)
    ax.set_yticks([4, 6, 8, 10])
    ax.set_xticks(pos)
    ax.set_xticklabels([])
    ax.tick_params(axis="x", length=2.5)
    ax.set_ylabel("score (0%s10)" % c.EN, fontsize=c.FS, color=c.INK, labelpad=3.0)
    zones(ax)
    ax.text(X_BASE, 7.0, "n/a", ha="center", va="center", fontsize=c.FS_SMALL,
            color=c.SLATEDEEP)
    records = [(x, r[0], r[7]) for x, r in zip(xs, rows) if r[7]] + [(x33, "R33", r33["scores"])]
    for x, name, scores in records:
        hollow = name in post
        for seat, s in zip(c.SEATS, scores):
            m, col = c.SEAT_MARKER[seat], c.SEAT_COLOUR[seat]
            ax.plot([x + DODGE[seat]], [s], ls="none", marker=m, markersize=MS[m],
                    markerfacecolor=c.PAPER if hollow else col, markeredgecolor=col,
                    markeredgewidth=0.9 if hollow else 0.5, zorder=3, clip_on=False)

    by = {name: (x, sc) for x, name, sc in records}

    def note(s, xy, dx, dy, ha, va, arrow=False):
        ap = dict(arrowstyle="-", color=c.SLATEDEEP, lw=c.LW_LEADER, shrinkA=1.0, shrinkB=2.5) if arrow else None
        return ax.annotate(s, xy, xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                           fontsize=c.FS_SMALL, color=c.INK, arrowprops=ap,
                           annotation_clip=False)

    # Direct seat labels on R24 markers (replaces seat key; well inside score axes)
    x24, s24 = by["R24"]
    note("Neon", (x24 + DODGE["N"], s24[0]), -11.0, 4.5, "right", "bottom", arrow=True)
    note("Carbon", (x24 + DODGE["C"], s24[1]), -13.0, -9.0, "right", "top", arrow=True)
    note("Opus", (x24 + DODGE["O"], s24[2]), 10.0, 4.5, "left", "bottom", arrow=True)

    x26, s26 = by["R26"]
    note("Opus 3: stale-rebase artifact", (x26 + DODGE["O"], s26[2]), 5.0, 1.5, "left", "center")
    x28, s28 = by["R28"]
    note("Neon 10: contested pass", (x28 + DODGE["N"], s28[0]), 5.0, 2.5, "left", "bottom")
    x31, s31 = by["R31"]
    note("%s trough" % c.triplet(s31), (x31 + DODGE["O"], s31[2]), -4.0, -4.0, "right", "top")
    x32, s32 = by["R32"]
    note("%s lift" % c.triplet(s32), (x32, 9), 0.0, 5.5, "center", "bottom")

    for x, name, sha in zip(pos, names, shas):
        text(cv, sx(x), TICK1_Y, name, ha="center", bold=name in ("R31", "R32"))
        text(cv, sx(x), TICK2_Y, sha, ha="center", colour=c.SLATE)
    text(cv, 0.5 * (SX0 + SX1), B_XLAB_Y, "review round and commit (index, SHA)",
         ha="center", fs=c.FS)

    x_div = sx(7.5)
    cv.plot([x_div, x_div], [T_TOP, B_TITLE_Y + 0.08], color=c.SLATEDEEP, lw=c.LW_AXIS,
            ls=c.LOCK_LS, clip_on=False, zorder=4)
    t = text(cv, SX0, B_TITLE_Y, "audit test size (lines)")
    fits(t, sx(0.5) - 0.04)
    text(cv, sx(0.5) + 0.05, B_TITLE_Y, "R25%sR31 window" % c.EN, colour=c.SLATEDEEP)
    text(cv, x_div - 0.05, B_TITLE_Y, "corpus lock %s" % c.LOCK_LABEL.replace(" lock", ""),
         ha="right", colour=c.SLATEDEEP)
    text(cv, x_div + 0.05, B_TITLE_Y, "post-snapshot", colour=c.SLATEDEEP)

    c.panel_header(cv, 0.06, B_HEAD, "b", "")
    text(cv, RIGHT, B_HEAD, "hollow markers: post-snapshot record", ha="right", colour=c.SLATE)


# Pure Inter class headers (zero Cmsy10, zero sub-7pt subscripts)
CLASS_COLS = (
    ("FN", "False-neg. (FN)", "opaque C-ABI bypass", TRAP_FILL, "none"),
    ("FP", "False-pos. (FP)", "caller state wiped", TRAP_FILL, "none"),
    ("INT", "Guard fault (int)", "memory corruption", TRAP_FILL, "none"),
    ("T4", "Tier 4", "prose falsification", c.TINT, c.HAIR),
    ("T1", "Tier 1", "architectural root cause", ESCAPE_FILL, "none"),
)
SEAT_FAMILY = {"O": "cross-family", "N": "Gemini seat", "C": "Gemini seat"}


def chip(cv, fig, xc, yc, fid, major, dagger=False):
    t = text(cv, xc, yc - BASE_DY, fid + ("\u2020" if dagger else ""), ha="center", bold=major,
             z=7)
    w = c.text_size_in(fig, t)[0] + 2 * CHIP_PAD
    rect(cv, xc - w / 2, yc - CHIP_H / 2, w, CHIP_H, fc=c.NEUTRAL[1] if major else c.PAPER,
         ec=c.INK if major else c.SLATE, lw=0.8 if major else 0.6, z=6, r=0.035)
    return yc - CHIP_H / 2, yc + CHIP_H / 2, w


def chip_key(cv, fig, x_right, y):
    labels = ("Major", "Minor", "partial cross-seat overlap")
    lw = [c.text_size_in(fig, s, c.FS_SMALL)[0] for s in labels]
    glyph = (0.20, 0.20, 0.06)
    gap = 0.16
    total = sum(g + 0.06 + w for g, w in zip(glyph, lw)) + gap * 2
    x = x_right - total
    yc = y + 0.028
    for i, (s, w) in enumerate(zip(labels, lw)):
        if i < 2:
            major = i == 0
            rect(cv, x, yc - 0.05, glyph[i], 0.10, fc=c.NEUTRAL[1] if major else c.PAPER,
                 ec=c.INK if major else c.SLATE, lw=0.8 if major else 0.6, z=6, r=0.025)
        else:
            cv.plot([x + 0.03, x + 0.03], [yc - 0.06, yc + 0.06], color=c.SLATEDEEP, lw=0.8,
                    ls="-", solid_capstyle="butt", clip_on=False, zorder=6)
        x += glyph[i] + 0.06
        text(cv, x, y, s, colour=c.SLATEDEEP)
        x += w + gap


def panel_c(fig, cv, d):
    part = d["tex"]["r31_partition"]
    by_cell = {}
    for fid, seat, sev, cls, _note in part:
        by_cell.setdefault((seat, cls), []).append((fid, sev == "Major"))
    overlaps = (("OPUS-R31-1", "NEON-R31-1"), ("NEON-R31-3", "CARBON-R31-2"))

    content = []
    for key, head, sub, _fc, _ec in CLASS_COLS:
        w = max(c.text_size_in(fig, sub, c.FS_SMALL)[0], c.text_size_in(fig, head, c.FS_SMALL)[0])
        for (seat, cls), items in by_cell.items():
            if cls == key:
                for fid, major in items:
                    t = fig.text(0, 0, fid + ("\u2020" if fid == "OPUS-R31-4" else ""),
                                 fontsize=c.FS_SMALL, fontweight="bold" if major else "normal")
                    w = max(w, c.text_size_in(fig, t)[0] + 2 * CHIP_PAD)
                    t.remove()
        content.append(w)
    free = RIGHT - CX0 - CGAP * (len(CLASS_COLS) - 1) - sum(content)
    assert free > 0.15, free
    widths = [w + free / len(CLASS_COLS) for w in content]
    xl = [CX0 + sum(widths[:i]) + CGAP * i for i in range(len(widths))]
    xc = {key: x + w / 2 for (key, *_r), x, w in zip(CLASS_COLS, xl, widths)}

    bx0, bx1 = xl[0], xl[2] + widths[2]
    cv.plot([bx0, bx0, bx1, bx1], [BR_Y - 0.03, BR_Y, BR_Y, BR_Y - 0.03], color=c.SLATEDEEP,
            lw=c.LW_AXIS, ls="-", solid_joinstyle="miter", clip_on=False, zorder=4)
    t = text(cv, 0.5 * (bx0 + bx1), BR_LAB_Y, "error decomposition of the Tier-3 heap scanner",
             ha="center", colour=c.SLATEDEEP)
    cv.add_patch(Rectangle((0.5 * (bx0 + bx1) - c.text_size_in(fig, t)[0] / 2 - 0.05, BR_Y - 0.01),
                           c.text_size_in(fig, t)[0] + 0.10, 0.02, facecolor=c.PAPER,
                           edgecolor="none", zorder=4.5))

    for (key, head, sub, fc, ec), x, w in zip(CLASS_COLS, xl, widths):
        rect(cv, x, HC_TOP - HC_H, w, HC_H, fc=fc, ec=ec, lw=0.5 if ec != "none" else 0.0,
             z=1.5, r=0.035)
        text(cv, x + w / 2, HC_TOP - 0.115, head, ha="center", bold=True, fs=c.FS_SMALL)
        text(cv, x + w / 2, HC_TOP - 0.242, sub, ha="center", colour=c.SLATEDEEP)

    y = HC_TOP - HC_H
    rule = dict(color=c.HAIR, lw=c.LW_LEADER, ls="-", clip_on=False, zorder=1.2)
    cv.plot([0.06, RIGHT], [y, y], **rule)
    centres = {}
    for seat in SEAT_ORDER:
        h = ROW_H[seat]
        yc = y - h / 2
        centres[seat] = yc
        m = c.SEAT_MARKER[seat]
        cv.plot([0.11], [yc + 0.03 + 0.028], ls="none", marker=m, markersize=MS[m],
                markerfacecolor=c.SEAT_COLOUR[seat], markeredgecolor=c.SEAT_COLOUR[seat],
                markeredgewidth=0.5, clip_on=False, zorder=6)
        text(cv, 0.18, yc + 0.03, c.SEAT_NAME[seat], bold=True)
        t = text(cv, 0.18, yc - 0.088, SEAT_FAMILY[seat], colour=c.SLATE)
        fits(t, CX0 - 0.03)
        y -= h
        cv.plot([0.06, RIGHT], [y, y], **rule)

    boxes = {}
    for (seat, cls), items in by_cell.items():
        yc = centres[seat]
        offs = [0.0] if len(items) == 1 else [0.082, -0.082]
        for (fid, major), dy in zip(items, offs):
            boxes[fid] = chip(cv, fig, xc[cls], yc + dy, fid, major, dagger=fid == "OPUS-R31-4")
    for a, b in overlaps:
        cls = next(p[3] for p in part if p[0] == a)
        top, bot = (a, b) if boxes[a][0] > boxes[b][0] else (b, a)
        cv.plot([xc[cls], xc[cls]], [boxes[top][0], boxes[bot][1]], color=c.SLATEDEEP, lw=0.8,
                ls="-", solid_capstyle="butt", clip_on=False, zorder=5.5)

    c.panel_header(cv, 0.06, C_HEAD, "c", "")
    chip_key(cv, fig, RIGHT, C_HEAD)


def main():
    c.setup_style()
    d = c.load_data()
    n_checks = check_sources(d)
    assert C_BOTTOM >= 0.04, "panel c runs off bottom (%.3f in)" % C_BOTTOM
    fig = c.new_figure(H, tier="wide")
    cv = c.canvas(fig)
    panel_a(fig, cv, d)
    panel_b(fig, cv, d)
    panel_c(fig, cv, d)
    print("manuscript snippets verified: %d; panel c bottom at %.3f in" % (n_checks, C_BOTTOM))
    c.finalize(fig, STEM)


if __name__ == "__main__":
    main()
