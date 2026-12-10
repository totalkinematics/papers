#!/usr/bin/env python3
"""Figure timing_ladders: what each robot does once its command link goes quiet.

One ladder per robot on a shared logarithmic time axis (milliseconds since the
last valid command, frame or report). A filled diamond with a bar marks a safe
state that stays latched until it is cleared; an open circle marks a timer or
an independent backup layer. Sources, each a commit of the robot's own
repository unless a council report is named:

tk1 (robot 744e8cc0, ``lowlevel/safety.py``): ``Limits.command_timeout``
    (line 28), ``actuator_watchdog`` (line 30: each actuator's own CAN
    watchdog, longer than the command timeout so the supervisor damps first),
    ``battery_timeout`` (line 67) and ``battery_query_after`` (line 72).
    ``Supervisor`` damps on any fault and stays tripped until ``reset()``.
    The chaos-fuzz counts are the council R21 tk1 power-bom-docs reports
    (lines 22 and 23) for the power-board ``Monitor``.
hand1 (tkhand 764b939): ``firmware/config.h`` lines 26 and 27,
    ``firmware/src/controller.h`` (every output off until the next E),
    ``firmware/src/serial_tx.hpp:25`` (stall timeout),
    ``firmware/src/pca9685_regs.h`` lines 23 and 24 and ``bom/bom.csv:37``
    (the OE pull-up); the reply ring is ``docs/wiring.md:173`` at tkhand
    336cc74 and "all 18" channels is the council R10 hand1 firmware-app
    report, line 196.
glove1 (glove1 3239eae): ``firmware/config.h`` lines 12, 14 and 15 and the
    release bound from ``cad/parameters.py`` lines 81 to 83; current caps
    ``cad/parameters.py:76`` and ``app/main.py:10`` with the forces of
    ``README.md:9`` and ``docs/safety.md:16`` against the reference of
    ``docs/decisions.md:53``. The host app's Enable wait is ``app/link.py:28``
    at glove1 be72db4.
dog1 (dog1 27fecef): ``cad/parameters.py`` lines 55 to 58 with the states of
    ``firmware/include/safety.h`` and ``firmware/src/safety.cpp``; the acks,
    the app latch and the resync and fuzz counts are dog1 3471847
    (``firmware/pi/dog1_pi/server.py:48``, ``app/src/main.js:56``) and the
    council R31 dog1 firmware-pi-sim-app reports (lines 34, 191 and 221).

Every printed number comes from ``data/timing_ladders.json``. Data figure,
not a render: no hardware has been ordered, printed or assembled.

Run from the paper folder:
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python3 -B figures/gen_timing_ladders.py
"""
from __future__ import annotations

import math

from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from p04_common import (FAMILY, LW, P, PT, Canvas, Numbers, _text_box_in, finish, line_box,
                        plt, text_size_in)

STEM = "timing_ladders"
W = 6.5
EDGE = 0.02
F7, F8 = 7.0, 8.0
STEP = F7 * 1.25 * PT        # baseline pitch of stacked 7 pt lines
XLIM = (40.0, 5000.0)        # ms
XTICKS = (100, 300, 1000, 3000)
XLABEL = "time since the link went quiet (ms, log scale)"
TICK_PAD = 5.0               # pt, top tick labels above the first ladder
NAME_GAP = 0.08              # robot names to lane names
AX_GAP = 0.10                # lane names to the ladders
NOTE_GAP = 0.06              # ladder bottom to the top of its first note
GROUP_GAP = 0.10             # a robot's last note to the next ladder
LANE_GAP = 4.0 * PT          # between the label rows of neighbouring lanes
LABEL_GAP = 0.035            # bold time to its description
D_MS, D_MEW = 4.6, 0.5       # filled diamond: marker size and edge (pt); tips are ms * sqrt 2 apart
O_MS, O_MEW = 5.0, 0.9       # open circle
BAR_H = 3.0 * PT             # latched-state bar height (in)
KEY_BAR = 0.16               # bar length in the key (in)
KEY_GAP = 0.05               # key glyphs to their text
KEY_TEXTS = ("latched until cleared", "timer or backup layer")


def mix(hex_color: str, frac: float, base: str = "#FFFFFF") -> str:
    """``frac`` of ``hex_color`` over ``base`` as one opaque colour (no alpha in the PDF)."""
    a = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(base[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(frac * x + (1 - frac) * y):02X}" for x, y in zip(a, b))


def style_time_axis(ax, scale: bool) -> None:
    """Shared log time axis; only the first ladder carries tick labels and the axis label."""
    ax.set_xscale("log")
    ax.set_xlim(*XLIM)
    ax.xaxis.set_major_locator(FixedLocator(list(XTICKS)))
    ax.xaxis.set_minor_locator(NullLocator())
    # plain numerals: the default log formatter writes mathtext, which embeds non-Inter glyphs
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:g}"))
    ax.tick_params(axis="x", which="both", length=0, pad=TICK_PAD, bottom=False,
                   labelbottom=False, top=scale, labeltop=scale)
    if scale:
        ax.xaxis.set_label_position("top")
        ax.set_xlabel(XLABEL)
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")


def header_offsets(mf):
    """Above an axes' top edge: baseline of its top tick labels, and the top of labels plus x label."""
    probe = mf.add_axes([0.25, 0.2, 0.6, 0.3])
    style_time_axis(probe, scale=True)
    mf.canvas.draw()
    r = mf.canvas.get_renderer()
    inv = mf.dpi_scale_trans.inverted()
    top = probe.get_position().transformed(mf.transFigure).transformed(inv).y1
    tick = next(t.label2 for t in probe.xaxis.get_major_ticks() if t.label2.get_visible())
    fp = tick.get_fontproperties()
    _w, _h, d = r.get_text_width_height_descent(tick.get_text(), fp, ismath=False)
    _w, _h, dl = r.get_text_width_height_descent("lp", fp, ismath=False)
    tick_base = _text_box_in(tick, r, mf)[1] + max(d, dl) / mf.dpi
    label_top = _text_box_in(probe.xaxis.label, r, mf)[3]
    tight_top = probe.get_tightbbox(r).transformed(inv).y1
    probe.remove()
    return tick_base - top, max(label_top, tight_top) - top


def main() -> None:
    N = Numbers(STEM)
    ink, sd, sl = P["ink"], P["slatedeep"], P["slate"]
    cobalt, paper = P["cobalt"], P["paper"]
    bar_fc = mix(cobalt, 0.25)

    # ---- content --------------------------------------------------------
    # rung: (registry id, glyph, description, side of the lane line, alignment, latched bar)
    robots = [
        ("tk1", [
            ("control commands", [
                ("tk1_cmd_timeout", "D", "no fresh command, Supervisor damps", "above", "left", True),
                ("tk1_act_watchdog", "o", "each actuator's CAN watchdog, if the daemon stops sending",
                 "below", "left", False),
            ]),
            ("power-board reports", [
                ("tk1_query_after", "o", "power board asked for its status", "below", "right", False),
                ("tk1_battery_timeout", "D", "battery rules blind, Supervisor damps", "above", "right",
                 True),
            ]),
        ], [
            "damping is latched until an explicit reset · overtravel, overheating and overload trip"
            " the same Supervisor check",
            f"power-board Monitor chaos fuzz (R21): {N('tk1_seeds')} · {N('tk1_ticks')} ·"
            f" {N('tk1_violations_tl')} · {N('tk1_mut_b')} targeted Monitor mutants killed",
        ]),
        ("hand1", [
            ("host USB link", [
                ("hand1_poison", "o", "USB stall, queued replies dropped", "above", "left", False),
                ("hand1_cmd_timeout", "D", "no command, every output off", "below", "left", True),
            ]),
        ], [
            f"outputs stay off until the next Enable · a hung loop trips the {N('hand1_watchdog')}"
            " RP2040 watchdog, and the chip restarts with its outputs off",
            f"from boot a {N('hand1_pullup')} pull-up holds PCA9685 OE high; Enable writes"
            f" {N('hand1_channels')} channels before OE goes low",
            f"{N('hand1_stagger')} phase stagger: channel 15 off by {N('hand1_offtick')} ·"
            f" {N('hand1_replytx')} reply ring: a stalled host never blocks the control loop",
        ]),
        ("glove1", [
            ("host USB link", [
                ("glove1_timeout", "o", "link timeout, torque off", "above", "left", False),
                ("glove1_release_le", "D", "every joint released", "below", "left", True),
            ]),
            ("servo bus", [
                ("glove1_servo_wd", "o", "controller quiet, each servo stops itself", "above", "left",
                 False),
            ]),
        ], [
            f"released until the next Enable · bound {N('glove1_release_calc')}: the link timeout"
            " plus two control periods",
            f"worn current cap {N('glove1_worn_ma')} → {N('glove1_worn_n')}, {N('glove1_pct')} of the"
            f" {N('glove1_ref_n')} ISO/TS 15066 hand and finger reference (no compliance claimed)",
            f"bench cap {N('glove1_bench_ma')} → {N('glove1_bench_n')} · the host app waits"
            f" {N('glove1_enable')} for the Enable reply: a host timeout, not a safety window",
        ]),
        ("dog1", [
            ("Pi commands", [
                ("dog1_cmd_timeout", "D", "Holding, last targets held", "above", "left", True),
            ]),
            ("driver CAN bus", [
                ("dog1_driver_wd", "o", "no frame, each driver idles itself", "above", "left", False),
                ("dog1_feedback", "D", "driver silent, Fault: e-stop all", "below", "left", True),
                ("dog1_restart_gap", "D", "heartbeat gap, TurnLost", "above", "left", False),
            ]),
        ], [
            "Holding until a fresh enable edge · Fault (e-stop all) latched until a clear with every"
            " driver answering · TurnLost needs a restart",
            f"SLIP + CRC-16/CCITT-FALSE drops corrupt frames: {N('dog1_resyncs')} resyncs ·"
            f" {N('dog1_fuzz_seeds')} bridge fuzz (R31), {N('dog1_fuzz_viol')}",
            f"at 3471847 (R31): causal {N('dog1_ack_bits')} acks; the app latches unconfirmedPowerRisk"
            " until a causal Idle or Fault report",
        ]),
    ]
    rungs = [rg for _n, lanes, _no in robots for _l, rgs in lanes for rg in rgs]
    ms = {}
    for key, *_rest in rungs:
        unit = N.entries[key]["unit"]
        ms[key] = N.value(key) * {"ms": 1.0, "s": 1000.0}[unit]

    # ---- measure --------------------------------------------------------
    scratch = Canvas(W, 2.0)
    mf = scratch.fig
    lh7, ld7 = line_box(mf, F7)
    lh8, ld8 = line_box(mf, F8)
    name_w = max(text_size_in(mf, name, F8, "bold")[0] for name, _l, _n in robots)
    lane_w = max(text_size_in(mf, lane, F7)[0] for _n, lanes, _no in robots for lane, _r in lanes)
    widths = {key: (text_size_in(mf, N(key), F7, "bold")[0], text_size_in(mf, desc, F7)[0])
              for key, _g, desc, *_r in rungs}
    note_w = {s: text_size_in(mf, s, F7)[0] for _n, _l, notes in robots for s in notes}
    key_w = max(text_size_in(mf, s, F7)[0] for s in KEY_TEXTS)
    tick_base_off, head_top_off = header_offsets(mf)
    plt.close(mf)

    # ---- horizontal layout ----------------------------------------------
    lane_x = EDGE + name_w + NAME_GAP
    ax_x0 = lane_x + lane_w + AX_GAP
    ax_w = W - EDGE - ax_x0
    too_wide = {s: round(w, 3) for s, w in note_w.items() if w > W - EDGE - lane_x}
    if too_wide:
        raise AssertionError(f"notes wider than {W - EDGE - lane_x:.3f} in: {too_wide}")
    half = {"D": (D_MS * math.sqrt(2.0) + D_MEW) / 2.0 * PT, "o": (O_MS + O_MEW) / 2.0 * PT}
    l0, l1 = math.log10(XLIM[0]), math.log10(XLIM[1])

    def xin(v: float) -> float:          # ms to inches from the ladder's left edge
        return (math.log10(v) - l0) / (l1 - l0) * ax_w

    def xms(x: float) -> float:          # inches from the ladder's left edge to ms
        return 10.0 ** (l0 + x / ax_w * (l1 - l0))

    spans = {}
    for name, lanes, _notes in robots:
        for lane, rgs in lanes:
            for key, glyph, _d, side, ha, _bar in rgs:
                wt, wd = widths[key]
                x, r = xin(ms[key]), half[glyph]
                x0 = x - r if ha == "left" else x + r - (wt + LABEL_GAP + wd)
                x1 = x0 + wt + LABEL_GAP + wd
                if x0 < 0.0 or x1 > ax_w:
                    raise AssertionError(f"label of {key} runs off its ladder ({x0:.3f}, {x1:.3f})")
                for other, (o0, o1) in spans.get((name, lane, side), {}).items():
                    if x0 < o1 + 0.08 and o0 < x1 + 0.08:
                        raise AssertionError(f"labels of {key} and {other} collide")
                spans.setdefault((name, lane, side), {})[key] = (x0, x1)
    key_x_text = EDGE + half["D"] + KEY_BAR + KEY_GAP
    if key_x_text + key_w > ax_x0 - AX_GAP:
        raise AssertionError("glyph key runs into the ladders")

    # ---- vertical layout (top down) -------------------------------------
    gap = max(half.values()) + 1.25 * PT     # lane line to the nearest edge of a label
    pitch = 2.0 * (gap + lh7) + LANE_GAP     # every lane line in a ladder is one pitch apart

    def trims(lanes) -> tuple[float, float]:
        """Unused label row above the first lane and below the last one, dropped from the ladder."""
        row = lh7 + LANE_GAP / 2.0
        top_free = all(rg[3] != "above" for rg in lanes[0][1])
        bottom_free = all(rg[3] != "below" for rg in lanes[-1][1])
        return (row if top_free else 0.0), (row if bottom_free else 0.0)

    key_top = tick_base_off + STEP + (lh7 - ld7)
    header = max(head_top_off, key_top)
    total = EDGE + header + EDGE + GROUP_GAP * (len(robots) - 1)
    for _name, lanes, notes in robots:
        t_top, t_bottom = trims(lanes)
        total += len(lanes) * pitch - t_top - t_bottom + NOTE_GAP + lh7 + (len(notes) - 1) * STEP
    H = math.ceil(total * 100 - 1e-9) / 100.0

    cv = Canvas(W, H)
    fig = cv.fig
    top = H - EDGE - header
    first_top = top
    label_kw = dict(fontsize=F7, color=ink, va="baseline", linespacing=1.0, fontfamily=FAMILY,
                    zorder=4, bbox=dict(boxstyle="square,pad=0.15", fc=paper, ec="none", lw=0.0))

    for name, lanes, notes in robots:
        n = len(lanes)
        t_top, t_bottom = trims(lanes)
        ax_h = n * pitch - t_top - t_bottom
        ax_y0 = top - ax_h
        ax = cv.data_ax(name, ax_x0, ax_y0, ax_w, ax_h)
        style_time_axis(ax, scale=(name == robots[0][0]))
        ax.set_ylim(0.0, ax_h)
        for i, (lane, rgs) in enumerate(lanes):
            yc = (n - i - 0.5) * pitch - t_bottom    # lane line, inches above the ladder's bottom
            ax.axhline(yc, color=sl, lw=LW["axis"], zorder=2, solid_capstyle="butt")
            cv.keepout(f"{name} {lane}", ax, None, yc, None, yc, pad_pt=LW["axis"] / 2 + 0.5)
            if i == 0:
                cv.text(EDGE, ax_y0 + yc - lh8 / 2 + ld8, name, size=F8, weight="bold")
            cv.text(lane_x, ax_y0 + yc - lh7 / 2 + ld7, lane, size=F7, color=sd)
            for key, glyph, desc, side, ha, bar in rgs:
                v = ms[key]
                if bar:
                    ax.add_patch(Rectangle((v, yc - BAR_H / 2), XLIM[1] - v, BAR_H, fc=bar_fc,
                                           ec="none", lw=0.0, zorder=3))
                    cv.keepout(f"bar {key}", ax, v, yc - BAR_H / 2, None, yc + BAR_H / 2, pad_pt=0.4)
                if glyph == "D":
                    ax.plot([v], [yc], ls="none", marker="D", ms=D_MS, mew=D_MEW, mfc=cobalt,
                            mec=cobalt, zorder=5)
                else:
                    ax.plot([v], [yc], ls="none", marker="o", ms=O_MS, mew=O_MEW, mfc=paper, mec=sd,
                            zorder=5)
                cv.keepout_marker(f"marker {key}", ax, v, yc, 2.0 * half[glyph] / PT)
                base = yc + gap + ld7 if side == "above" else yc - gap - (lh7 - ld7)
                wt, _wd = widths[key]
                x, r = xin(v), half[glyph]
                if ha == "left":
                    ax.text(xms(x - r), base, N(key), ha="left", weight="bold", **label_kw)
                    ax.text(xms(x - r + wt + LABEL_GAP), base, desc, ha="left", **label_kw)
                else:  # the time stays next to its glyph, the description runs to its left
                    ax.text(xms(x + r), base, N(key), ha="right", weight="bold", **label_kw)
                    ax.text(xms(x + r - wt - LABEL_GAP), base, desc, ha="right", **label_kw)
        first = ax_y0 - NOTE_GAP - (lh7 - ld7)
        cv.lines(lane_x, first, [(s, sd) for s in notes], size=F7)
        top = first - (len(notes) - 1) * STEP - ld7 - GROUP_GAP
    if top + GROUP_GAP < EDGE - 1e-9:
        raise AssertionError("notes run off the canvas")

    # ---- glyph key, left of the time scale ------------------------------
    gx = EDGE + half["D"]
    rows = ((first_top + tick_base_off + STEP, "D", KEY_TEXTS[0]),
            (first_top + tick_base_off, "o", KEY_TEXTS[1]))
    for base, glyph, label in rows:
        gy = base + lh7 / 2 - ld7               # middle of the line box, about mid x-height
        r = half[glyph]
        if glyph == "D":
            cv.ax.add_patch(Rectangle((gx, gy - BAR_H / 2), KEY_BAR, BAR_H, fc=bar_fc, ec="none",
                                      lw=0.0, zorder=3))
            cv.keepout_in("key bar", (gx, gy - BAR_H / 2, gx + KEY_BAR, gy + BAR_H / 2))
            cv.ax.plot([gx], [gy], ls="none", marker="D", ms=D_MS, mew=D_MEW, mfc=cobalt, mec=cobalt,
                       zorder=5)
        else:
            cv.ax.plot([gx], [gy], ls="none", marker="o", ms=O_MS, mew=O_MEW, mfc=paper, mec=sd,
                       zorder=5)
        cv.keepout_in(f"key {glyph}", (gx - r, gy - r, gx + r, gy + r))
        cv.text(key_x_text, base, label, size=F7, color=sd)

    finish(fig, STEM, N, canvas=cv)


if __name__ == "__main__":
    main()
