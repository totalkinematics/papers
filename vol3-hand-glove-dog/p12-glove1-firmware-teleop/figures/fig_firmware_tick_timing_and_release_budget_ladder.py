"""Fig. control-tick wire timing and enable-duration envelope (analytical model).

Data: sections/04_firmware_safety.tex
  * paragraph "1 Mbit/s bus wire model and enable-timeout envelope" and
    eq. bus_wire_time: 10 us per byte; one tick sends a 27 B Sync Read
    instruction, receives 13 status packets of 21 B (each after the servo's
    return delay), and sends a 53 B Sync Write. Configured return delay
    10 us, factory default 500 us; bench gate read_us <= 5,000 us.
  * Table tab:timing_budget_ladder (glove1 E duration: 2.14-2.79 s source
    estimate vs. ~3.7 s derived extreme against ENABLE_TIMEOUT_S = 3.5 s).
Panel (a) recomputes every duration from the byte counts and asserts the
printed values. Nothing in this figure was measured on hardware.
"""

import matplotlib
from matplotlib.patches import Rectangle

import _p12_common as c

STEM = "fig_firmware_tick_timing_and_release_budget_ladder"

# ---------------------------------------------------------------------------
# Panel (a): wire model
# ---------------------------------------------------------------------------
BYTE_MS = 0.010                     # 1 Mbps, 8N1: 10 bits per byte
INSTR_B, REPLY_B, N_SERVO, WRITE_B = 27, 21, 13, 53
PERIOD_MS = 10.0                    # CONTROL_PERIOD_MS
GATE_MS = 5.0                       # bench gate read_us <= 5,000 us
RET_CONFIG_MS = 0.010               # RETURN_DELAY_2US = 5
RET_FACTORY_MS = 0.500              # RETURN_DELAY_TIME(9) = 250


def tick(ret_ms):
    read = (INSTR_B + N_SERVO * REPLY_B) * BYTE_MS + N_SERVO * ret_ms
    write = WRITE_B * BYTE_MS
    return read, write, read + write


def segments(ret_ms):
    """(kind, start, width) in ms for one tick, in wire order."""
    t, out = 0.0, []
    out.append(("instr", t, INSTR_B * BYTE_MS))
    t += INSTR_B * BYTE_MS
    for _ in range(N_SERVO):
        out.append(("idle", t, ret_ms))
        t += ret_ms
        out.append(("reply", t, REPLY_B * BYTE_MS))
        t += REPLY_B * BYTE_MS
    out.append(("write", t, WRITE_B * BYTE_MS))
    return out


_close = lambda a, b: abs(a - b) < 1e-9  # noqa: E731
assert INSTR_B + N_SERVO * REPLY_B + WRITE_B == 353 and N_SERVO * REPLY_B == 273
assert _close((INSTR_B + N_SERVO * REPLY_B + WRITE_B) * BYTE_MS, 3.53)
R_C, W_C, T_C = tick(RET_CONFIG_MS)
R_F, W_F, T_F = tick(RET_FACTORY_MS)
for _got, _want in ((R_C, 3.13), (W_C, 0.53), (T_C, 3.66), (R_F, 9.50), (W_F, 0.53),
                    (T_F, 10.03)):
    assert _close(_got, _want), (_got, _want)
assert _close(N_SERVO * RET_CONFIG_MS, 0.13) and _close(N_SERVO * RET_FACTORY_MS, 6.50)
HEADROOM_MS = PERIOD_MS - T_C
assert _close(HEADROOM_MS, 6.34) and round(100 * HEADROOM_MS / PERIOD_MS, 1) == 63.4
assert _close(T_F - PERIOD_MS, 0.03) and R_C * 1000 <= 5000 < R_F * 1000
for _ret in (RET_CONFIG_MS, RET_FACTORY_MS):
    _s = segments(_ret)[-1]
    assert _close(_s[1] + _s[2], tick(_ret)[2])

# Derived E-duration checks (sec:fw_bus, tab:timing_budget_ladder).
assert abs(13 * 0.265 - 3.445) < 1e-9 and 13 * 3 == 39 and 13 * 3 * 5 == 195
assert 3.445 + 0.039 + 0.195 < 3.7 and 2.79 < 3.5 < 3.7

# ---------------------------------------------------------------------------
# Layout (inches): text-tier (4.60 in) two-panel stacked bus-timing graphic
# ---------------------------------------------------------------------------
W = c.TEXT                          # 4.60 in (text tier; 2 panels)
H = 3.12
A_X, A_W = 0.86, 3.02               # shared axes x-span across panels (a) and (b)
A_XMAX = 10.5
A_TOP = H - 0.50
A_H = 1.04
Y1, Y2, BH = 0.72, 0.34, 0.17       # row centres and bar height inside axes (a)
TOT_X = A_X + A_W + 0.09            # tick-total column

C_TX = c.COBALT                     # controller instruction packets
C_REPLY = c.FILL_SEQ_MID            # servo status packets (house TK_SEQUENTIAL_STOPS[2])


def head(cv, y, letter):
    c.text(cv, 0.06, y, letter, size=c.FS, weight="bold", ha="left", va="baseline")


# ---------------------------------------------------------------------------
# Panel (a): 1 Mbit/s control-tick wire occupancy
# ---------------------------------------------------------------------------
def panel_a(fig, cv):
    head(cv, H - 0.15, "a")
    c.honesty_tag(cv, W - 0.06, H - 0.13,
                  "analytical model; no hardware measurement", ha="right")
    ax = c.axes_in(fig, A_X, A_TOP - A_H, A_W, A_H)
    ax.set_xlim(0, A_XMAX)
    ax.set_ylim(0, A_H)
    ax.spines["left"].set_visible(False)
    ax.set_yticks([])
    ax.tick_params(axis="y", length=0)
    ax.set_xticks(range(0, 11, 2))
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")
    ax.set_xlabel("time within one control tick (ms)", fontsize=c.FS, labelpad=2)
    sx = A_W / A_XMAX               # inches per ms

    # Reference lines carried cleanly above the frame to their labels
    for x, col, ls, label, ha in (
        (GATE_MS, c.SLATEDEEP, (0, (3.0, 2.0)), "read_us \u2264 5,000 \u00b5s gate", "center"),
        (PERIOD_MS, c.INK, "-", "10 ms period", "center"),
    ):
        ax.axvline(x, color=col, lw=0.8, ls=ls, zorder=2)
        fx = A_X + x * sx
        cv.plot([fx, fx], [A_TOP, A_TOP + 0.055], color=col, lw=0.8, ls=ls, zorder=2)
        t = c.text(cv, fx, A_TOP + 0.072, label, ha=ha, va="bottom")
        t._qa_line_ok = True

    for y, ret in ((Y1, RET_CONFIG_MS), (Y2, RET_FACTORY_MS)):
        for kind, x0, w in segments(ret):
            if kind == "idle":
                if ret * sx < 0.01:  # 10 us is 0.003 in: shown by segment borders
                    continue
                ax.add_patch(Rectangle((x0, y - BH / 2), w, BH, fc=c.PAPER, ec=c.SLATE,
                                       lw=0.4, hatch="//////", zorder=3))
            else:
                fc = C_TX if kind in ("instr", "write") else C_REPLY
                ax.add_patch(Rectangle((x0, y - BH / 2), w, BH, fc=fc, ec=c.PAPER, lw=0.32,
                                       zorder=3))
    # Overrun past the 10 ms period on the factory row
    ax.add_patch(Rectangle((PERIOD_MS, Y2 - BH / 2), T_F - PERIOD_MS, BH, fc=c.VERMILION,
                           ec="none", zorder=4))

    # Sync Read / Sync Write brackets over the configured row
    yb = Y1 + BH / 2 + 0.05
    ax.plot([0.0, 0.0, R_C, R_C], [yb - 0.03, yb, yb, yb - 0.03], color=c.SLATEDEEP,
            lw=c.LW_LEADER, ls="-", solid_joinstyle="miter", zorder=4)
    ax.text(R_C / 2, yb + 0.022, "Sync Read", fontsize=c.FS_SMALL, color=c.INK,
            ha="center", va="bottom", zorder=6, bbox=c.KNOCKOUT)
    ax.plot([R_C, R_C, T_C, T_C], [yb - 0.03, yb, yb, yb - 0.03], color=c.SLATEDEEP,
            lw=c.LW_LEADER, ls="-", solid_joinstyle="miter", zorder=4)
    ax.text(R_C + 0.06, yb + 0.022, "Write", fontsize=c.FS_SMALL, color=c.INK,
            ha="left", va="bottom", zorder=6, bbox=c.KNOCKOUT)

    # Headroom of the configured tick
    ax.annotate("", xy=(PERIOD_MS, Y1), xytext=(T_C, Y1), zorder=4,
                arrowprops=dict(arrowstyle="<|-|>", color=c.GREEN, lw=0.8, mutation_scale=5.5,
                                shrinkA=0, shrinkB=0))
    ax.text((GATE_MS + PERIOD_MS) / 2, Y1 + 0.032, "6.34 ms (63.4%) headroom",
            fontsize=c.FS_SMALL, color=c.INK, ha="center", va="bottom", zorder=6,
            bbox=c.KNOCKOUT)

    # Direct segment labels under the factory row
    k_idle, k_reply = 2, 7
    idle_mid = INSTR_B * BYTE_MS + k_idle * (RET_FACTORY_MS + REPLY_B * BYTE_MS) \
        + RET_FACTORY_MS / 2
    reply_mid = INSTR_B * BYTE_MS + k_reply * (RET_FACTORY_MS + REPLY_B * BYTE_MS) \
        + RET_FACTORY_MS + REPLY_B * BYTE_MS / 2
    write_mid = R_F + 0.26
    y_txt = Y2 - BH / 2 - 0.085
    tags = [
        (INSTR_B * BYTE_MS / 2, 0.0, "left", "27 B"),
        (idle_mid, idle_mid - 0.10, "left", "500 \u00b5s idle"),
        (reply_mid, reply_mid - 0.20, "left", "21 B reply"),
        (write_mid, write_mid + 0.04, "right", "53 B"),
    ]
    spans = []
    for lx, tx, ha, s in tags:
        ax.plot([lx, lx], [Y2 - BH / 2, y_txt + 0.012], color=c.SLATEDEEP, lw=c.LW_LEADER,
                ls="-", zorder=4)
        t = ax.text(tx, y_txt, s, fontsize=c.FS_SMALL, color=c.INK, ha=ha, va="top",
                    zorder=6, bbox=c.KNOCKOUT)
        t._qa_line_ok = True
        wdt = c.text_width_in(s) / sx
        spans.append((tx, tx + wdt) if ha == "left" else (tx - wdt, tx))
    for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
        assert a1 + 0.10 < b0, (a1, b0)
    for a0, a1 in spans:
        assert not (a0 - 0.08 < GATE_MS < a1 + 0.08), (a0, a1)
        assert a1 + 0.04 < PERIOD_MS

    # Left row labels and right tick-total column
    y_abs = lambda y: A_TOP - A_H + y  # noqa: E731
    for y, l1, l2 in ((Y1, "configured", "10 \u00b5s delay"),
                      (Y2, "factory default", "500 \u00b5s delay")):
        c.text(cv, A_X - 0.07, y_abs(y) + 0.065, l1, ha="right")
        c.text(cv, A_X - 0.07, y_abs(y) - 0.065, l2, color=c.SLATEDEEP, ha="right")
    c.text(cv, TOT_X, y_abs(yb) + 0.022, "tick total", color=c.SLATEDEEP, ha="left",
           va="bottom")
    for y, total, parts in ((Y1, T_C, (R_C, W_C)), (Y2, T_F, (R_F, W_F))):
        c.text(cv, TOT_X, y_abs(y) + 0.058, "%.2f ms" % total, size=c.FS, weight="bold",
               ha="left")
        c.text(cv, TOT_X, y_abs(y) - 0.072, "%.2f + %.2f" % parts, color=c.SLATEDEEP,
               ha="left")
    cv.add_patch(Rectangle((TOT_X, y_abs(Y2) - 0.242), 0.035, 0.070, fc=c.VERMILION,
                           ec="none", zorder=6))
    c.text(cv, TOT_X + 0.065, y_abs(Y2) - 0.207, "overrun", ha="left")


# ---------------------------------------------------------------------------
# Panel (b): glove1 E duration envelope vs. ENABLE_TIMEOUT_S (3.5 s)
# ---------------------------------------------------------------------------
def panel_b(fig, cv):
    y_head = A_TOP - A_H - 0.56
    head(cv, y_head, "b")

    zt = y_head - 0.12
    zh = 0.42
    zx0, zx1 = 2.0, 4.1
    ax = c.axes_in(fig, A_X, zt - zh, A_W, zh)
    ax.set_xlim(zx0, zx1)
    ax.set_ylim(0, zh)
    ax.spines["left"].set_visible(False)
    ax.set_yticks([])
    ax.tick_params(axis="y", length=0)
    ax.set_xticks([2.0, 2.5, 3.0, 3.5, 4.0])
    ax.set_xticklabels(["2.0", "2.5", "3.0", "3.5", "4.0"])
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")
    ax.set_xlabel("factory-fresh glove1 E duration (s)", fontsize=c.FS, labelpad=2)

    yb = 0.14
    ax.plot([2.79, 3.7], [yb, yb], color=c.COBALT, lw=1.0, ls=(0, (1.2, 1.4)), zorder=4)
    ax.add_patch(Rectangle((2.14, yb - 0.045), 2.79 - 2.14, 0.09, fc=c.PAPER, ec=c.COBALT,
                           lw=1.0, zorder=5))
    ax.plot([3.7], [yb], marker="D", ms=4.2, mfc=c.PAPER, mec=c.COBALT, mew=1.0, ls="none",
            zorder=6)
    ax.axvline(3.5, color=c.VERMILION, lw=0.85, ls=(0, (4.0, 2.0)), zorder=3)

    # Direct labels with white knockouts so muted gridlines never cross glyphs
    ax.text(2.465, yb + 0.075, "source estimate\n(2.14\u20132.79 s)", fontsize=c.FS_SMALL,
            color=c.INK, ha="center", va="bottom", zorder=6, bbox=c.KNOCKOUT)
    ax.text(3.75, yb + 0.075, "derived\n(~3.7 s)", fontsize=c.FS_SMALL,
            color=c.INK, ha="center", va="bottom", zorder=6, bbox=c.KNOCKOUT)

    # Carry the 3.5 s timeout line cleanly above the frame
    fx = A_X + (3.5 - zx0) / (zx1 - zx0) * A_W
    cv.plot([fx, fx], [zt, zt + 0.045], color=c.VERMILION, lw=0.85, ls=(0, (4.0, 2.0)),
            zorder=3)
    t = c.text(cv, fx, zt + 0.06, "ENABLE_TIMEOUT_S (3.5 s)", va="bottom")
    t._qa_line_ok = True

    c.text(cv, A_X - 0.07, zt - zh + yb, "glove1 E", ha="right")
    assert fx + c.text_width_in("ENABLE_TIMEOUT_S (3.5 s)") / 2 < W - 0.06


def build():
    matplotlib.rcParams["hatch.linewidth"] = 0.45
    fig = c.new_figure("text", H)
    cv = c.canvas(fig)
    cv.set_zorder(5)
    panel_a(fig, cv)
    panel_b(fig, cv)
    return fig


if __name__ == "__main__":
    c.render(build, STEM)
