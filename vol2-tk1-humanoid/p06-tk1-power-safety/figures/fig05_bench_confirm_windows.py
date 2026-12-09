"""fig05: bench-supply confirmation on four committed test inputs at commit 14990fa5.

Every plotted voltage is regenerated in pure Python exactly as the committed test
builds it (tests/test_powerboard_clamp.py at 14990fa5). Nothing from the robot
repository is imported or executed and no Monitor replay is run: the printed
outcomes are the tests' own assertions, and the rules and windows are committed
constants. Plotted frames are the tests' explicit emit() calls.

  Row 1  braking bumps  def :6965, patterns :7015-7016, loop :7024-7029,
                        assertion :7030 (clamp_writes == [] and setup_error is None).
                        Drawn pattern: (d, p) = (0.7, 0.75), the largest d/p of the 46.
  Row 2  hover, V5      Random(42) :6113, hover_cases :6114-6118 (L6 runs first and
                        never draws from the generator), loop :6130-6133,
                        assertions :6134-6141.
  Row 3  case 3c        :7150-7165 (loop :7159-7161, assertions :7163-7165).
  Row 4  scenario N     :7904-7925 (loop :7915-7917, assertions :7919-7925).

Constants (lowlevel/powerboard.py at 14990fa5): FULL_CHARGE :76 (pack 50.4 V,
bench 48.0 V), SUPPLY_LOWEST_TRIP :82 (55.2 V), BENCH_MAX_INPUT :84 (49.0 V),
BENCH_REGEN_WINDOW :1517 (0.8 s), BENCH_CONFIRM_TIMEOUT :1523 (2.4 s),
BENCH_SETTLED_INPUT :1537 (48.5 V; docstring :1538-1540). Valid status range
15.0-70.0 V: lowlevel/safety.py:67-68 (battery_min, battery_max).

Author-check (code reading, not replayed): in rows 2-4 the first frame after the
silence restart arms the confirm timer at x = 0. poll() flags the restart inside its
frame loop (:1876-1904) before that frame's voltage is processed; a reading above
49.0 V arms at :1940-1945 and an out-of-range reading at :1982-1983 (per frame)
and :2009-2010 (batch). _confirm_elapsed advances on gaps of 0 < gap <= 0.4 s
(:1927-1934), so the shaded 0-2.4 s span is BENCH_CONFIRM_TIMEOUT from arming.
Exact latch instants are not drawn; only the asserted bound (x <= 2.55 s) is.
"""

import random

import _p06_common as c

SHA = "14990fa5"
VMIN, VMAX = 15.0, 70.0              # lowlevel/safety.py:67-68
BENCH_FULL, PACK_FULL = 48.0, 50.4   # powerboard.py:76
SETTLED, MAX_INPUT = 48.5, 49.0      # powerboard.py:1537, :84
SUPPLY_TRIP = 55.2                   # powerboard.py:82
REGEN, CONFIRM = 0.8, 2.4            # powerboard.py:1517, :1523
BOUND = round(CONFIRM + 0.15, 2)     # 5.0 + BENCH_CONFIRM_TIMEOUT + 0.15 (:6139, :7164)

W, H = 6.5, 4.22
X0, PW, T_MAX = 0.50, 2.80, 4.0      # 0.70 in per second
BX0, BW = 3.42, 0.35                 # row 2 break segment, 29.5-30.0 s at the same scale
NX = 3.95                            # notes column
PITCH = 0.95
LH = 0.118                           # 7 pt line pitch (in)

T = "tests/test_powerboard_clamp.py"
PB = "lowlevel/powerboard.py"
META = {
    "stem": "fig05_bench_confirm_windows",
    "width": "wide",
    "height_in": H,
    "design_height_in": 3.66,
    "height_note": "four stacked rows plus a notes column and the V5 inset need 4.22 in; "
                   "taller than the 16:9 design height",
    "tex": "sections/06_bench_confirmation.tex:11-17 (figure*, \\tkwidegraphic; caption :14-15)",
    "sources": [T, PB, "lowlevel/safety.py", "council-r22-tk1-power-bom-docs-{opus,carbon,neon}.md"],
    "provenance": [
        ("braking (d, p) patterns", "46", "committed-test", T + ":7015-7016"),
        ("braking false latches", "0/46 (clamp_writes == [], setup_error is None)",
         "committed-test", T + ":7030"),
        ("drawn braking pattern", "(d, p) = (0.7 s, 0.75 s), largest d/p of 46", "author-check",
         T + ":7015, :7024-7029"),
        ("drawn braking peak length", "0.70 s (longest over all 46 patterns: 0.70 s)",
         "author-check", T + ":7024-7029"),
        ("V5 inputs", "49.02 V, then round(49.00 + U(-0.02, 0.02), 4); Random(42); "
         "600 frames at 0.05 s", "committed-test", T + ":6113-6118, :6130-6133"),
        ("V5 frames above 49.0 V up to x = 2.4 s", "25 of 49", "author-check", T + ":6113-6133"),
        ("V5 longest run of readings <= 49.0 V up to x = 2.4 s", "7 frames", "author-check",
         T + ":6113-6133"),
        ("V5 50.4 V writes", "exactly one, at x <= 2.55 s", "committed-test", T + ":6138-6139"),
        ("V5 refusal blocks the robot", "setup_error set; assert_blocked", "committed-test",
         T + ":6140-6141"),
        ("3c inputs", "0.0 V and 48.0 V alternating, 70 frames at 0.05 s (35 + 35)",
         "committed-test", T + ":7159-7161"),
        ("3c 50.4 V write", "exactly one, at x <= 2.55 s", "committed-test", T + ":7163-7164"),
        ("3c refusal wording", "contains 'intermittently', not 'VOLTS_ORDER'", "committed-test",
         T + ":7165"),
        ("N inputs", "800 frames at 5 ms; 0.0 V when step % 60 == 0, else 48.0 V",
         "committed-test", T + ":7915-7917"),
        ("N out-of-range / in-range frames", "14 / 786", "author-check", T + ":7915-7917"),
        ("N outcome", "one 50.4 V write; setup_error names 'intermittently', 'outside 15 to 70 V', "
         "'CAN', not 'VOLTS_ORDER'; board_block == setup_error; no time bound",
         "committed-test", T + ":7919-7925"),
        ("FULL_CHARGE", "pack 50.4 V, bench 48.0 V", "committed-code", PB + ":76"),
        ("SUPPLY_LOWEST_TRIP", "55.2 V", "committed-code", PB + ":82"),
        ("BENCH_MAX_INPUT", "49.0 V", "committed-code", PB + ":84"),
        ("BENCH_REGEN_WINDOW", "0.8 s", "committed-code", PB + ":1517"),
        ("BENCH_CONFIRM_TIMEOUT", "2.4 s", "committed-code", PB + ":1523"),
        ("BENCH_SETTLED_INPUT", "48.5 V", "committed-code", PB + ":1537"),
        ("cumulative high record clears at <= 48.5 V", "between braking bumps", "docstring",
         PB + ":1538-1540, :1612"),
        ("valid status range", "15.0-70.0 V", "committed-code", "lowlevel/safety.py:67-68"),
        ("confirm timer arms at the first post-restart frame (x = 0, rows 2-4)", "code reading",
         "author-check", PB + ":1876-1904, :1927-1934, :1940-1945, :1982-1983, :2009-2010"),
        ("R22-B-2 / R22-C-2", "open minor: hover-timeout OOR wording", "reviewer-probe",
         "council-r22-tk1-power-bom-docs-carbon.md:76; -neon.md:67"),
        ("R22-A-2", "open minor: per-frame OOR arming untested (HOVER_OOR_NOT_ARMED survives)",
         "reviewer-gate", "council-r22-tk1-power-bom-docs-opus.md:121-129"),
    ],
    "flags": [
        "Inputs are regenerated in pure Python from the committed tests and outcomes are the "
        "tests' own assertions; row (a) is live monitoring with no silence restart.",
        "OOR strip sits on top of each panel as the caption states.",
    ],
}


def in_range(v):
    return VMIN <= v <= VMAX


# ---------------------------------------------------------------------------
# Inputs, regenerated exactly as the tests build them
# ---------------------------------------------------------------------------
def braking_patterns():
    pats = [(d, p) for p in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0)
            for d in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7) if d < p]           # :7015
    assert len(pats) == 46                                                    # :7016
    return pats


def braking_trace(d, p):
    frames = []
    for step in range(1, 501):                                                # :7024
        t = round(step * 0.02, 4)
        phase = (t - 1.0) % p if t >= 1.0 else p
        frames.append((t, 50.0 if phase < d - 1e-9 else 48.0))               # :7028
    return frames


def v5_trace():
    rng_v5 = random.Random(42)                                                # :6113
    frames = []
    for step in range(600):                                                   # :6130
        t = round(5.0 + step * 0.05, 3)
        v = 49.02 if step == 0 else round(49.00 + rng_v5.uniform(-0.02, 0.02), 4)  # :6116
        frames.append((round(t - 5.0, 3), v))
    return frames


def c3_trace():
    frames = []
    for step in range(70):                                                    # :7159
        t = round(5.0 + step * 0.05, 3)
        frames.append((round(t - 5.0, 3), 0.0 if step % 2 == 0 else 48.0))  # :7161
    return frames


def n_trace():
    frames = []
    for step in range(800):                                                   # :7915
        t = round(10.0 + step * 0.005, 4)
        frames.append((round(t - 10.0, 4), 0.0 if step % 60 == 0 else 48.0))  # :7917
    return frames


def high_runs(frames, level):
    """Durations (steps-post) of runs of readings above `level`."""
    out, start = [], None
    for i, (t, v) in enumerate(frames):
        if v > level and start is None:
            start = t
        if v <= level and start is not None:
            out.append(round(t - start, 4))
            start = None
    return out


def longest_settled_run(frames, until):
    """Longest run of consecutive readings <= BENCH_MAX_INPUT among frames at x <= until."""
    best = cur = 0
    for t, v in frames:
        if t > until + 1e-9:
            break
        cur = cur + 1 if v <= MAX_INPUT else 0
        best = max(best, cur)
    return best


def valid_runs(frames, t_end):
    """In-range readings as steps-post polylines; each reading holds until the next frame."""
    out, xs, ys = [], [], []
    for i, (t, v) in enumerate(frames):
        if not in_range(v):
            continue
        xs.append(t)
        ys.append(v)
        last = i + 1 == len(frames)
        if last or not in_range(frames[i + 1][1]):
            xs.append(t_end if last else frames[i + 1][0])
            ys.append(v)
            out.append((xs, ys))
            xs, ys = [], []
    return out


def stats():
    pats = braking_patterns()
    brk = braking_trace(0.7, 0.75)
    v5, c3, nn = v5_trace(), c3_trace(), n_trace()
    max_d_over_p = max(pats, key=lambda dp: dp[0] / dp[1])
    peak = max(high_runs(brk, MAX_INPUT))
    all_peaks = max(max(high_runs(braking_trace(d, p), MAX_INPUT)) for d, p in pats)
    lows = [v for t, v in brk if v <= MAX_INPUT]
    n_oor = sum(1 for _, v in nn if not in_range(v))
    c3_oor = sum(1 for _, v in c3 if not in_range(v))
    v5_win = [v for t, v in v5 if t <= CONFIRM + 1e-9]
    out = {
        "braking_patterns": len(pats),
        "braking_drawn_pattern_d_p": list(max_d_over_p),
        "braking_drawn_peak_s": peak,
        "braking_longest_peak_all_46_s": all_peaks,
        "braking_low_readings_max_v": max(lows),
        "v5_frames": len(v5),
        "v5_min_v_after_tick0": min(v for _, v in v5[1:]),
        "v5_max_v_after_tick0": max(v for _, v in v5[1:]),
        "v5_frames_above_49_in_first_2_4_s": sum(1 for v in v5_win if v > MAX_INPUT),
        "v5_frames_in_first_2_4_s": len(v5_win),
        "v5_longest_run_le_49_frames_first_2_4_s": longest_settled_run(v5, CONFIRM),
        "c3_frames": len(c3), "c3_oor": c3_oor, "c3_valid": len(c3) - c3_oor,
        "n_frames": len(nn), "n_oor": n_oor, "n_valid": len(nn) - n_oor,
    }
    assert max_d_over_p == (0.7, 0.75)
    assert abs(peak - 0.70) < 1e-9 and all_peaks < REGEN
    assert out["braking_low_readings_max_v"] <= SETTLED
    assert (out["n_oor"], out["n_valid"]) == (14, 786)
    assert (out["c3_oor"], out["c3_valid"]) == (35, 35)
    assert out["v5_longest_run_le_49_frames_first_2_4_s"] * 0.05 < REGEN
    return out, {"brk": brk, "v5": v5, "c3": c3, "n": nn}


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
RULES = (  # value, colour, linestyle name
    (BENCH_FULL, c.SLATE, "-"),
    (SETTLED, c.SLATE, (0, (1.2, 1.6))),
    (MAX_INPUT, c.SLATE, (0, (4.0, 2.0))),
    (PACK_FULL, c.INK, (0, (7.0, 2.4))),
)
WINDOW_FILL = c.blend(c.SLATE, 0.14)


def vy(py0, ph, v):
    return py0 + (v - 47.0) / 4.0 * ph


def style_panel(ax, xlim, xticks, show_xlabels):
    ax.patch.set_facecolor("none")
    ax.set_xlim(*xlim)
    ax.set_ylim(47.0, 51.0)
    ax.set_xticks(xticks)
    ax.tick_params(axis="x", labelbottom=show_xlabels)
    ax.grid(False, axis="y")
    for v, col, ls in RULES:
        ax.axhline(v, color=col, lw=0.5, ls=ls, zorder=1.5)


def draw_trace(ax, frames, t_end, lw=c.LW_DATA):
    for xs, ys in valid_runs(frames, t_end):
        # Explicit ls: the house prop cycle would otherwise dash every further run.
        ax.plot(xs, ys, drawstyle="steps-post", color=c.INK, lw=lw, ls="-", zorder=5,
                solid_joinstyle="miter", solid_capstyle="butt")


def strip(fig, base, x0, y0, w, h, xlim, oor_times, window, label_none):
    sa = c.axes_in(fig, x0, y0, w, h)
    sa.set_xlim(*xlim)
    sa.set_ylim(0.0, 1.0)
    sa.set_axis_off()
    c.rect(base, x0, y0, w, h, ec=c.HAIR, lw=c.LW_LEADER, z=1)
    if window:
        sa.axvspan(0.0, CONFIRM, color=WINDOW_FILL, lw=0, zorder=0)
    if oor_times:
        sa.vlines(oor_times, 0.0, 1.0, color=c.VERMILION, lw=0.9, zorder=3)
    if label_none:
        c.txt(sa, xlim[0] + 0.06, 0.5, "none", color=c.SLATEDEEP, va="center")
    return sa


def note_lines(ax, x, y0, lines):
    """Lines of 7 pt notes; each item is a str or (parts list for c.runs)."""
    for k, item in enumerate(lines):
        y = y0 - k * LH
        if item is None:
            continue
        if isinstance(item, str):
            c.txt(ax, x, y, item, color=c.INK)
        else:
            c.runs(ax, x, y, item, gap=0.03)


def main():
    st, tr = stats()
    fig, ax = c.canvas("wide", H)
    B = {"weight": "bold"}
    R = {}
    S = {"color": c.SLATEDEEP}

    rows = (
        ("(a)", tr["brk"], False),
        ("(b)", tr["v5"], True),
        ("(c)", tr["c3"], True),
        ("(d)", tr["n"], True),
    )
    panels = []
    for i, (num, frames, windowed) in enumerate(rows):
        yt = H - 0.04 - i * PITCH
        py0, ph = yt - 0.855, 0.57
        sy0, sh = yt - 0.265, 0.10
        panels.append((yt, py0, ph, sy0, sh))

        # Bare bold panel letter, left-aligned with the panel (titles live in LaTeX caption).
        c.txt(ax, X0, yt - 0.115, num, size=c.FS_LABEL, weight="bold")

        # Out-of-range strip on top of the voltage panel (caption: dedicated top strip).
        oor = [t for t, v in frames if not in_range(v) and t <= T_MAX]
        strip(fig, ax, X0, sy0, PW, sh, (0.0, T_MAX), oor, windowed, label_none=not oor)
        c.txt(ax, X0 - 0.05, sy0 + sh / 2.0, "OOR", color=c.SLATEDEEP, ha="right", va="center")

        pa = c.axes_in(fig, X0, py0, PW, ph)
        style_panel(pa, (0.0, T_MAX), [0, 1, 2, 3, 4], show_xlabels=(i == 3))
        pa.set_yticks([48, 49, 50])
        pa.grid(True, axis="x")
        if windowed:
            pa.axvspan(0.0, CONFIRM, color=WINDOW_FILL, lw=0, zorder=0)
        t_end = frames[-1][0] + (frames[-1][0] - frames[-2][0])
        pa_frames = [f for f in frames if f[0] <= T_MAX + 0.1]
        draw_trace(pa, pa_frames, min(t_end, T_MAX))

        if i == 1:
            # Axis break to 30 s at the same scale.
            ba = c.axes_in(fig, BX0, py0, BW, ph)
            style_panel(ba, (29.5, 30.0), [29.5, 30.0], show_xlabels=True)
            ba.set_xticklabels(["29.5", "30.0"])
            ba.set_yticks([])
            ba.spines["left"].set_visible(False)
            ba.grid(False)
            draw_trace(ba, [f for f in frames if f[0] >= 29.4], t_end)
            strip(fig, ax, BX0, sy0, BW, sh, (29.5, 30.0), [], False, label_none=False)
            for xb in (X0 + PW, BX0):
                c.line(ax, [xb - 0.022, xb + 0.022], [py0 - 0.035, py0 + 0.035],
                       color=c.SLATEDEEP, lw=c.LW_AXIS, z=8)

        # In-panel words go on the panel axes so its window fill cannot hide them.
        if i in (1, 2):
            pa.axvline(BOUND, color=c.VERMILION, lw=c.LW_DATA, zorder=4)
            c.txt(pa, BOUND - 0.10, 49.60, "asserted: 50.4 V write by %.2f s" % BOUND, ha="right")
        if i == 1:
            c.txt(pa, 0.08, 47.24, "BENCH_CONFIRM_TIMEOUT %.1f s" % CONFIRM)
        if i == 0:
            # Bracket under the first 0.70 s peak, on the panel so grid lines stay behind.
            c.bracket_h(pa, 1.0, 1.7, 47.76, depth=0.12, up=True)
            c.txt(pa, 1.0, 47.20, "%.2f s < BENCH_REGEN_WINDOW %.1f s"
                  % (st["braking_drawn_peak_s"], REGEN))

    # Shared y label and centred x label.
    y_mid = (panels[0][1] + panels[0][2] + panels[3][1]) / 2.0
    c.txt(ax, 0.10, y_mid, "bus voltage (V)", size=c.FS_LABEL, rotation=90, ha="center",
          va="center")
    py4 = panels[3][1]
    c.txt(ax, X0 + PW / 2.0, py4 - 0.285, "time since silence restart (s)",
          size=c.FS_LABEL, ha="center")

    # ---- Row 1: rule labels, peak bracket, settle note ---------------------
    yt, py0, ph, sy0, sh = panels[0]
    top = py0 + ph
    c.arrow(ax, [(3.37, top - 0.03), (3.37, top + 0.075)], color=c.VERMILION, lw=0.8, head_pt=3.2)
    labels = (("55.2 V OVP trip, off scale", top + 0.03, None),
              ("50.4 V pack full charge", vy(py0, ph, PACK_FULL), PACK_FULL),
              ("49.0 V BENCH_MAX_INPUT", vy(py0, ph, MAX_INPUT), MAX_INPUT),
              ("48.5 V BENCH_SETTLED_INPUT", vy(py0, ph, SETTLED), SETTLED),
              ("48.0 V bench full charge", vy(py0, ph, BENCH_FULL), BENCH_FULL))
    ys = c.tk.spread_labels([y for _, y, _ in labels], LH)
    for (s, y_rule, v), y_lab in zip(labels, ys):
        if v is not None:
            c.line(ax, [X0 + PW + 0.01, 3.36, 3.41, 3.43], [y_rule, y_rule, y_lab, y_lab],
                   color=c.SLATEDEEP, lw=c.LW_LEADER, z=4)
        c.txt(ax, 3.45, y_lab, s, va="center_baseline")
    c.swatch(ax, NX, yt - 0.115 + 0.034, c.GREEN)
    c.runs(ax, NX + 0.13, yt - 0.115, [("0/46 false latches", B),
                                       ("clamp_writes == [] (:7030)", R)], gap=0.05)
    note_lines(ax, 5.05, py0 + ph - 0.13, [
        "Between peaks the bus reads",
        "48.0 V ≤ 48.5 V, clearing",
        "the cumulative high record",
        "(:1538–1540).",
    ])

    # ---- Row 2: outcome, inset ---------------------------------------------
    yt, py0, ph, sy0, sh = panels[1]
    c.swatch(ax, NX, yt - 0.115 + 0.034, c.GREEN)
    c.runs(ax, NX + 0.13, yt - 0.115, [("exactly one 50.4 V write, by 2.55 s", B),
                                       ("(:6138–6139)", R)], gap=0.05)
    run_frames = st["v5_longest_run_le_49_frames_first_2_4_s"]
    note_lines(ax, NX + 0.13, yt - 0.24, [
        "setup_error set and stand blocked (:6140–6141)",
        "inset, first 4.0 s: %d of %d frames up to 2.4 s"
        % (st["v5_frames_above_49_in_first_2_4_s"], st["v5_frames_in_first_2_4_s"]),
        "read above 49.0 V; no run ≤ 49.0 V lasts 0.8 s",
    ])
    assert run_frames * 0.05 < REGEN
    ix0, iw, iy0, ih = NX + 0.42, W - 0.14 - (NX + 0.42), py0 + 0.08, 0.25
    ia = c.axes_in(fig, ix0, iy0, iw, ih)
    ia.patch.set_facecolor("none")
    ia.set_xlim(0.0, T_MAX)
    ia.set_ylim(48.97, 49.03)
    ia.set_yticks([48.98, 49.02])
    ia.set_yticklabels(["48.98", "49.02"])
    ia.set_xticks([0, 2, 4])
    ia.set_xticklabels(["0 s", "2 s", "4 s"])
    ia.tick_params(axis="x", labelbottom=True, pad=1.5)
    ia.grid(False)
    ia.axvspan(0.0, CONFIRM, color=WINDOW_FILL, lw=0, zorder=0)
    ia.axhline(MAX_INPUT, color=c.SLATE, lw=0.5, ls=(0, (4.0, 2.0)), zorder=1.5)
    ia.axvline(BOUND, color=c.VERMILION, lw=c.LW_DATA, zorder=4)
    draw_trace(ia, [f for f in tr["v5"] if f[0] <= T_MAX + 0.05], T_MAX, lw=1.0)

    # ---- Row 3 ---------------------------------------------------------------
    yt, py0, ph, sy0, sh = panels[2]
    c.swatch(ax, NX, yt - 0.115 + 0.034, c.GREEN)
    c.runs(ax, NX + 0.13, yt - 0.115, [("one 50.4 V write, by 2.55 s", B),
                                       ("(:7163–7164)", R)], gap=0.05)
    ys_ = sy0 + sh / 2.0
    c.line(ax, [X0 + PW + 0.02, NX + 0.10], [ys_, ys_], color=c.SLATEDEEP, lw=c.LW_LEADER,
           ls=(0, (1.0, 1.5)), z=4)
    note_lines(ax, NX + 0.13, ys_ - 0.025, [
        "OOR strip: %d frames at 0.0 V, outside 15–70 V" % st["c3_oor"],
        "setup_error says “intermittently” (:7165)",
        "and never names “VOLTS_ORDER”",
        "O2: hover-timeout OOR wording, open",
        "(template :1867–1874; also panel (d))",
    ])
    c.finding(ax, NX + 0.045, ys_ - 0.025 - 3 * LH + 0.03)

    # ---- Row 4 ---------------------------------------------------------------
    yt, py0, ph, sy0, sh = panels[3]
    c.swatch(ax, NX, yt - 0.115 + 0.034, c.GREEN)
    c.runs(ax, NX + 0.13, yt - 0.115, [("one 50.4 V write; no time bound asserted", B),
                                       ("(:7919)", R)], gap=0.05)
    ys_ = sy0 + sh / 2.0
    c.line(ax, [X0 + PW + 0.02, NX + 0.10], [ys_, ys_], color=c.SLATEDEEP, lw=c.LW_LEADER,
           ls=(0, (1.0, 1.5)), z=4)
    note_lines(ax, NX + 0.13, ys_ - 0.025, [
        "OOR strip: %d of %d frames at 0.0 V, %d at 48.0 V"
        % (st["n_oor"], st["n_frames"], st["n_valid"]),
        "setup_error names “intermittently”, “CAN” and",
        "“outside 15 to 70 V”, never “VOLTS_ORDER”;",
        "board_block == setup_error (:7920–7925)",
        "O3: per-frame OOR arming (:1982–1983)",
        "is not pinned by a committed test (also (c))",
    ])
    c.finding(ax, NX + 0.045, ys_ - 0.025 - 4 * LH + 0.03)

    c.footer(ax, 0.06, 0.06, "Synthetic inputs from committed tests at %s, not measurements of an "
                             "LRS-600-48 or a pack; a refusal is software policy." % SHA)
    c.save(fig, "fig05_bench_confirm_windows")
    return st


if __name__ == "__main__":
    c.run_main(lambda: print(main()))
