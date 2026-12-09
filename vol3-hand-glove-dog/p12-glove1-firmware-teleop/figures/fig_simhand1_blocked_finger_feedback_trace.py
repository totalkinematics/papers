"""Fig. simulated blocked-finger feedback trace (SimHand1 only; nothing measured).

Data and rules: sections/05_mapping_and_teleop.tex and
sections/09_appendices.tex (app:simtrace).
  * Index MCP is a direct 1:1 entry in both M and F; hand1 index MCP range
    0-90 deg (sec. 5, joint-space mapping; tab:appendix_hand1_joints).
  * hand1 slews its internal target toward the goal at 360 deg/s
    (tab:cross_repo_contract; sec. 4, position mode).
  * Hand1.loads() reports 0.01 N m per degree of lag between the internal
    target and the motion estimate, gated per joint by the _settled latch
    (|t - e| < 0.005 deg after E). Physical hand1 reports 0.0 N m.
  * feedback_torques(): tau_op = -g F^T L with g = 1.0.
  * servo_currents(): torque-space pre-squaring cap at the worn 155 mA,
    tau(I) = 0.215 sqrt(|I| / 1470 mA) (eq. sqrt_torque_law, eq.
    presquare_cap, eq. direction_preservation).
  * Bridge.step() queues the capped currents for the next cycle.

Simulated here, all illustrative and labelled as such in the figure:
  * 10 ms steps. Scripted operator index MCP: rest 0.25 s, close 0 -> 60 deg
    over 2 s, hold 1 s, open over 1 s, rest; Bridge.stop() at 4.5 s.
  * SimHand1(blocked=...) arrests hand1 index MCP at 30 deg: the motion
    estimate is min(target, 30 deg).
  * The paper does not give the linkage Jacobian J, so the index-arm servo
    shares |s_i| / s_peak are the same illustrative 1 : 0.6 : 0.3 used in
    fig_mapping_current_cap_transfer_curves, with s_peak = 1. With s_peak = 1
    the torque delivered at the operator joint is tau(I_peak), which the cap
    holds at tau(155 mA) = 0.0698 N m.
"""

import math

import numpy as np

import _p12_common as c

STEM = "fig_simhand1_blocked_finger_feedback_trace"

# ---------------------------------------------------------------------------
# Constants from the paper
# ---------------------------------------------------------------------------
TAU_STALL, I_STALL = 0.215, 1470.0      # N m, mA
I_CAP = 155.0                           # mA, worn cap
TAU_CAP = TAU_STALL * math.sqrt(I_CAP / I_STALL)
K_LOAD = 0.01                           # N m per degree of lag
SETTLE_DEG = 0.005
SLEW_DPS = 360.0
GAIN = 1.0                              # feedback gain g
F_INDEX_MCP = 1.0                       # F entry, index MCP (direct 1:1)
M_INDEX_MCP = 1.0                       # M entry, index MCP (direct 1:1)
MCP_RANGE = (0.0, 90.0)
assert round(TAU_CAP, 4) == 0.0698

# ---------------------------------------------------------------------------
# Illustrative scenario
# ---------------------------------------------------------------------------
DT = 0.010
T_STOP = 4.50
BLOCK_DEG = 30.0
SHARES = np.array([1.0, 0.6, 0.3])      # |s_i| / s_peak, illustrative
S_PEAK = 1.0                            # illustrative


def q_operator(t):
    if t < 0.25:
        return 0.0
    if t <= 2.25:
        return 60.0 * (t - 0.25) / 2.0
    if t <= 3.25:
        return 60.0
    if t <= 4.25:
        return 60.0 * (4.25 - t)
    return 0.0


def servo_currents(tau):
    """Signed index-arm currents (mA) for operator torque tau at index MCP."""
    scale = abs(tau)
    if scale == 0.0:
        return np.zeros(3)
    s_hat = math.copysign(1.0, tau) * SHARES * S_PEAK
    s_peak = np.max(np.abs(s_hat))
    if scale * s_peak > TAU_CAP:                       # pre-squaring cap
        cur = np.sign(s_hat) * I_CAP * (s_hat / s_peak) ** 2
    else:
        cur = np.sign(s_hat) * I_STALL * (scale * np.abs(s_hat) / TAU_STALL) ** 2
        peak = np.max(np.abs(cur))
        if peak > I_CAP:                               # ULP backstop
            cur = cur * (I_CAP / peak)
    return cur


def simulate():
    t = np.round(np.arange(0.0, T_STOP + DT / 2, DT), 6)
    n = len(t)
    goal, tgt, est, load, tau = (np.zeros(n) for _ in range(5))
    cur = np.zeros((3, n))
    target, settled, queued = 0.0, False, np.zeros(3)  # P staged at the mapped pose
    for k, tk in enumerate(t):
        g = min(max(M_INDEX_MCP * q_operator(tk), MCP_RANGE[0]), MCP_RANGE[1])
        target += float(np.clip(g - target, -SLEW_DPS * DT, SLEW_DPS * DT))
        e = min(target, BLOCK_DEG)
        settled = settled or abs(target - e) < SETTLE_DEG
        L = K_LOAD * (target - e) if settled else 0.0
        goal[k], tgt[k], est[k], load[k] = g, target, e, L
        tau[k] = -GAIN * F_INDEX_MCP * L
        cur[:, k] = queued                 # currents computed last step
        queued = servo_currents(tau[k])
    i_peak = np.max(np.abs(cur), axis=0)
    delivered = np.sign(np.concatenate(([0.0], tau[:-1]))) * TAU_STALL \
        * np.sqrt(i_peak / I_STALL) / S_PEAK
    return t, goal, tgt, est, load, tau, cur, delivered


T, GOAL, TGT, EST, LOAD, TAU, CUR, DELIV = simulate()
T_BLOCK = 0.25 + BLOCK_DEG / 30.0
LAG_CAP = TAU_CAP / (K_LOAD * S_PEAK)                 # lag at which the cap engages

# The trace obeys the paper's rules and the stated schedule.
assert np.allclose(GOAL, TGT)                          # the 360 deg/s slew never binds
assert np.allclose(EST, np.minimum(TGT, BLOCK_DEG))
assert abs(T_BLOCK - 1.25) < 1e-12 and np.all(LOAD[T <= T_BLOCK + 1e-9] == 0.0)
assert abs(LOAD.max() - 0.30) < 1e-9 and abs(TAU.min() + 0.30) < 1e-9
assert round(LAG_CAP, 2) == 6.98
assert np.all(np.abs(CUR) <= I_CAP + 1e-9)
_plateau = np.abs(CUR[:, (T > 2.0) & (T < 3.4)])
assert np.allclose(_plateau, (I_CAP * SHARES ** 2)[:, None])
assert np.allclose(I_CAP * SHARES ** 2, (155.0, 55.8, 13.95))
T_CAP = T[np.argmax(np.abs(CUR[0]) >= I_CAP - 1e-9)]   # first step applied at the cap
assert abs(T_CAP - 1.50) < 1e-9
assert np.all(CUR[:, T >= 3.77] == 0.0) and np.all(LOAD[T >= 3.75] < 1e-12)
assert np.allclose(DELIV[(T > 2.0) & (T < 3.4)], -TAU_CAP)
assert np.all(np.abs(DELIV) <= TAU_CAP + 1e-12)

# ---------------------------------------------------------------------------
# Layout (inches). Each label sits a fixed number of points from the line it
# names, so every clearance below is stated in points and checked.
# ---------------------------------------------------------------------------
W = c.WIDE
ROW_H = (0.76, 0.62, 0.80, 1.04)
YLIM = ((-6.0, 82.0), (-0.04, 0.43), (-0.44, 0.06), (-14.0, 195.0))
ROW_GAP = 0.25
TOP_M, BOT_M = 0.24, 0.42
H = round(TOP_M + sum(ROW_H) + 3 * ROW_GAP + BOT_M, 3)
TOP = H - TOP_M
AX_X, AX_W = 0.74, 6.42 - 0.74
XMIN, XMAX = -0.30, 5.00
EVENTS = (0.0, T_BLOCK, T_STOP)
SX = AX_W / (XMAX - XMIN)                  # inches per second
LAB_PT = 1.211 * c.FS_SMALL                # 7 pt Inter glyph box (ascent + descent)
GAP_PT = 2.9                               # line edge to glyph box, knockout included
HEAD_DY = 0.075                            # head baseline above the axes top (in)

C_GOAL, C_EST = c.COBALT, c.MAUVE
LW_GOAL, LW_EST, LW_DEL, LW_CAPLINE = c.LW_DATA, c.LW_DATA, c.LW_DATA, 0.8
EV_STYLE = dict(color=c.SLATE, lw=0.6, ls=(0, (1.0, 1.6)), zorder=1.5)
CUR_STYLES = [(c.COBALT, "-", c.LW_DATA), (c.VERMILION, (0, (4.0, 2.0)), c.LW_DATA),
              (c.GREEN, (0, (1.2, 1.6)), c.LW_DATA)]


def row_top(i):
    return TOP - sum(ROW_H[:i]) - i * ROW_GAP


def per_pt(i):
    """Data units per point on row i's y axis."""
    lo, hi = YLIM[i]
    return (hi - lo) / ROW_H[i] / 72.0


def above(i, y, lw):
    """Bottom of a label set GAP_PT above a line of width lw at height y."""
    return y + (lw / 2.0 + GAP_PT) * per_pt(i)


def below(i, y, lw):
    """Top of a label set GAP_PT below a line of width lw at height y."""
    return y - (lw / 2.0 + GAP_PT) * per_pt(i)


def lab_h(i):
    return LAB_PT * per_pt(i)


def head(cv, y, num, s=None):
    c.text(cv, 0.10, y, num, size=c.FS, weight="bold", ha="left", va="baseline")
    return 0.26


def label(ax, x, y, s, ha="center", va="center", knock=True):
    return ax.text(x, y, s, fontsize=c.FS_SMALL, color=c.INK, ha=ha, va=va, zorder=7,
                   bbox=c.KNOCKOUT if knock else None)


def span_s(x, s, ha, ismath=False):
    """Horizontal extent (s) of a 7 pt label anchored at x."""
    w = c.text_width_in(s, ismath=ismath) / SX
    return {"left": (x, x + w), "right": (x - w, x), "center": (x - w / 2, x + w / 2)}[ha]


def clear_of_events(x0, x1, pad=0.04):
    return all(not (x0 - pad < ev < x1 + pad) for ev in EVENTS)


def new_row(fig, i, yticks, ylabel, fmt=None):
    ax = c.axes_in(fig, AX_X, row_top(i) - ROW_H[i], AX_W, ROW_H[i])
    ax.set_xlim(XMIN, XMAX)
    ax.set_ylim(*YLIM[i])
    ax.set_yticks(yticks)
    if fmt:
        ax.set_yticklabels([fmt(v) for v in yticks])
    ax.set_xticks([0, 1, 2, 3, 4])
    ax.grid(True, axis="y")
    ax.grid(False, axis="x")
    ax.set_ylabel(ylabel, fontsize=c.FS, labelpad=3)
    ax.yaxis.set_label_coords(-0.075, 0.5)
    for ev in EVENTS:
        ax.axvline(ev, **EV_STYLE)
    if i < 3:
        ax.tick_params(axis="x", labelbottom=False)
    return ax


def minus(v):
    return ("%g" % v).replace("-", "\u2212")


def build():
    fig = c.new_figure("wide", H)
    cv = c.canvas(fig)
    cv.set_zorder(5)

    # ---- row 1: angles ---------------------------------------------------
    i = 0
    ax = new_row(fig, i, [0, 30, 60], "angle (\u00b0)")
    ax.fill_between(T, EST, TGT, where=TGT > EST + 1e-9, color=c.FILL_GREY, lw=0,
                    zorder=1.8)
    ax.plot(T, GOAL, color=C_GOAL, lw=LW_GOAL, ls="-", solid_capstyle="butt", zorder=3)
    ax.plot(T, EST, color=C_EST, lw=LW_EST, ls=(0, (4.0, 1.6, 1.2, 1.6)), zorder=4)
    y_lab = above(i, GOAL.max(), LW_GOAL)          # clears the goal line everywhere
    assert y_lab + lab_h(i) < YLIM[i][1]
    s_block = "block onset at 30\u00b0"
    for x, s in ((0.035, "Phase IV complete"), (T_BLOCK + 0.035, s_block),
                 (T_STOP + 0.035, "stop()")):
        label(ax, x, y_lab, s, ha="left", va="bottom")
        assert span_s(x, s, "left")[1] < XMAX, s
    s_goal = "goal = slewed target"
    label(ax, 2.80, y_lab, s_goal, va="bottom")
    g0, g1 = span_s(2.80, s_goal, "center")
    assert span_s(T_BLOCK + 0.035, s_block, "left")[1] + 0.2 < g0
    assert 2.25 <= g0 and g1 <= 3.25                 # over the 60 deg hold
    label(ax, 2.75, 45.0, "lag", knock=False)         # inside the lag fill
    s_est = "estimate, held at 30\u00b0 by the block"
    y_est = below(i, BLOCK_DEG, LW_EST)
    label(ax, 2.75, y_est, s_est, va="top")
    e0, e1 = span_s(2.75, s_est, "center")
    flanks = T[(GOAL >= y_est - lab_h(i)) & (GOAL <= y_est)]
    assert e0 > T_BLOCK + 0.5 and e1 < 3.75 and clear_of_events(e0, e1)
    assert np.all((flanks < e0 - 0.1) | (flanks > e1 + 0.1))

    # ---- row 2: reflected load -------------------------------------------
    i = 1
    ax = new_row(fig, i, [0, 0.1, 0.2, 0.3], "load (N\u00b7m)", fmt=lambda v: "%g" % v)
    ax.plot(T, LOAD, color=C_EST, lw=c.LW_DATA, ls="-", zorder=4)
    s_load = "0.01 N\u00b7m per degree of lag; peak 0.30 N\u00b7m"
    y = above(i, LOAD.max(), c.LW_DATA)
    label(ax, 2.75, y, s_load, va="bottom")
    l0, l1 = span_s(2.75, s_load, "center")
    assert y + lab_h(i) < YLIM[i][1] and clear_of_events(l0, l1)

    # ---- row 3: operator torque ------------------------------------------
    i = 2
    ax = new_row(fig, i, [-0.3, -0.2, -0.1, 0.0], "torque (N\u00b7m)", fmt=minus)
    ax.plot(T, TAU, color=c.COBALT, lw=c.LW_DATA, ls="-", zorder=4)
    ax.plot(T, DELIV, color=c.GREEN, lw=LW_DEL, ls=(0, (1.2, 1.6)), dash_capstyle="butt",
            zorder=5)
    # "after the cap" sits under the capped plateau, between the falling and
    # rising flanks of the requested torque.
    s_del = "capped torque: \u22120.0698 N\u00b7m"
    y_top = below(i, -TAU_CAP, LW_DEL)
    inband = (TAU <= y_top + 0.5 * per_pt(i)) & (TAU >= y_top - lab_h(i) - 0.5 * per_pt(i))
    left_flank, right_flank = T[inband & (T < 2.5)].max(), T[inband & (T > 2.5)].min()
    x_del = 0.5 * (left_flank + right_flank)
    d0, d1 = span_s(x_del, s_del, "center")
    margin = 0.06 / SX
    assert d0 > left_flank + margin and d1 < right_flank - margin, (left_flank, d0, d1)
    label(ax, x_del, y_top, s_del, va="top")
    s_req = "requested operator torque, peak \u22120.30 N\u00b7m"
    y = below(i, TAU.min(), c.LW_DATA)
    label(ax, 2.75, y, s_req, va="top")
    r0, r1 = span_s(2.75, s_req, "center", ismath=False)
    assert y - lab_h(i) > YLIM[i][0] + 2.0 * per_pt(i) and clear_of_events(r0, r1)

    # ---- row 4: servo currents -------------------------------------------
    i = 3
    ax = new_row(fig, i, [0, 50, 100, 150], "current (mA)")
    ax.axhline(I_CAP, color=c.SLATEDEEP, lw=LW_CAPLINE, ls=(0, (4.0, 2.0)), zorder=2)
    for k, (col, ls, lw) in enumerate(CUR_STYLES):
        ax.plot(T, np.abs(CUR[k]), color=col, lw=lw, ls=ls, dash_capstyle="butt",
                zorder=5 - 0.2 * k)
    y_cap = above(i, I_CAP, CUR_STYLES[0][2])
    s_cap = "155 mA worn cap"
    label(ax, 0.06, y_cap, s_cap, ha="left", va="bottom")
    k0, k1 = span_s(0.06, s_cap, "left")
    assert clear_of_events(k0, k1) and y_cap + lab_h(i) < YLIM[i][1]
    tags = ["share 1: 155 mA, at the cap from 6.98\u00b0 of lag",
            "share 0.6: 55.8 mA", "share 0.3: 13.95 mA"]
    levels = I_CAP * SHARES ** 2
    for k, s in enumerate(tags):
        yb = above(i, levels[k], CUR_STYLES[k][2])
        label(ax, 2.55, yb, s, va="bottom")
        a0, a1 = span_s(2.55, s, "center")
        assert a0 > T_CAP + 0.05 and a1 < 3.52 and clear_of_events(a0, a1), s
        if k:   # at least 2.2 pt of air under the next line up
            assert yb + lab_h(i) + (CUR_STYLES[k - 1][2] / 2 + 2.2) * per_pt(i) \
                < levels[k - 1], s
    assert span_s(2.55, tags[0], "center")[0] > k1 + 0.3
    ax.set_xlabel("time since Bridge.start() Phase IV completed (s)", fontsize=c.FS,
                  labelpad=2)

    # ---- heads, honesty tag ------------------------------------------------
    tag = "simulated; illustrative schedule and shares; not measured"
    tag_pad = 0.22 * c.FS_SMALL / 72.0
    tag_x0 = W - 0.10 - 2 * tag_pad - c.text_width_in(tag)
    for i, letter in enumerate(("a", "b", "c", "d")):
        end = head(cv, row_top(i) + HEAD_DY, letter)
        assert end < (tag_x0 - 0.15 if i == 0 else W - 0.10), letter
    c.honesty_tag(cv, W - 0.10 - tag_pad, row_top(0) + HEAD_DY, tag, ha="right",
                  va="baseline")
    return fig


if __name__ == "__main__":
    c.render(build, STEM)
