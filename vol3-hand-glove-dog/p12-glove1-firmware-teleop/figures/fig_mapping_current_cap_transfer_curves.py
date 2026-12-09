"""Fig. mapping current-cap transfer curves (software model, no bench data).

Data: sections/05_mapping_and_teleop.tex, eq. sqrt_torque_law, eq.
presquare_cap and eq. direction_preservation, and Table tab:torque_law_caps
(tau_stall = 0.215 N m, I_stall = 1.47 A, linear stall slope 0.1463 N m/A,
caps 155 / 318 mA, obsolete linear caps 478 / 683 mA, worn cap 155 mA).

Everything is computed from those equations; nothing is measured.
  (a) tau(I) = 0.215 sqrt(I / 1470 mA) against tau_lin = 0.215 I / 1470 mA.
  (b), (c) use the servo-space form of the algorithm. With servo shares
      u_i = s_i / s_peak (peak servo u = 1) and demand ratio
      x = tau_peak / tau_cap, the torque-space cap gives
      I_i = 155 u_i^2 min(x, 1)^2 mA, and clipping each servo on its own gives
      I_i = min(155 u_i^2 x^2, 155) mA. The shares are illustrative
      (index arm 1 : 0.6 : 0.3, thumb arm 1 : 0.75 : 0.5 : 0.25); the
      paper's Jacobians are not reproduced. Because J^T is linear, a zero
      angle in servo space is a zero angle in operator space; panel (c)
      reports the angle in servo-torque space.
      Below x = 1 no servo saturates and every method gives zero angle, so
      the per-servo curves are drawn from x = 1, where they leave the zero
      line.
  (d) 601 log-spaced requests from 1e-6 to 1e300 N m (s_peak = 1); the
      uncapped current 1470 (tau / 0.215)^2 mA is evaluated in binary64
      under np.errstate(over="ignore") and becomes inf. The overflow
      threshold 0.215 sqrt(DBL_MAX / 1470) = 7.5e151 N m is checked by
      bisection; the cross marks the first inf grid point.
"""

import math

import numpy as np

import _p12_common as c

STEM = "fig_mapping_current_cap_transfer_curves"

TAU_STALL = 0.215      # N m
I_STALL = 1470.0       # mA
I_CAP = 155.0          # mA, worn cap
K_LIN = TAU_STALL / I_STALL   # N m per mA
TAU_CAP = TAU_STALL * math.sqrt(I_CAP / I_STALL)


def tau_of(i_ma):
    return TAU_STALL * np.sqrt(np.asarray(i_ma, dtype=float) / I_STALL)


# Table tab:torque_law_caps and the prose of sec:map_torque.
assert round(K_LIN * 1000.0, 4) == 0.1463
assert round(float(tau_of(155)), 4) == 0.0698 and round(TAU_CAP, 4) == 0.0698
assert round(float(tau_of(318)), 4) == 0.1000
assert round(float(tau_of(478)), 4) == 0.1226 and round(float(tau_of(478)), 3) == 0.123
assert round(float(tau_of(683)), 3) == 0.147
assert round(K_LIN * 478, 4) == 0.0699 and round(K_LIN * 683, 4) == 0.0999
assert round(100 * (float(tau_of(478)) / 0.07 - 1)) == 75
assert round(100 * (float(tau_of(683)) / 0.10 - 1)) == 47

INDEX_SHARES = (1.0, 0.6, 0.3)
THUMB_SHARES = (1.0, 0.75, 0.5, 0.25)
RANK = (c.COBALT, c.VERMILION, c.GREEN, c.MAUVE)
DASH = (0, (3.2, 1.8))


def direction_error_deg(shares, x):
    """Angle between requested servo torques (u x) and those realized when
    each servo is clipped on its own, tau_cap min(u x, 1). Uses the
    half-angle form 2 atan2(|a - b|, |a + b|) on unit vectors, which stays
    exact near zero; x = 0 (no request) is defined as zero error."""
    u = np.asarray(shares, dtype=float)[:, None]
    x = np.asarray(x, dtype=float)
    real = np.minimum(u * x[None, :], 1.0)
    a = u / np.linalg.norm(u, axis=0)
    norm_r = np.linalg.norm(real, axis=0)
    b = np.divide(real, norm_r, out=np.repeat(a, real.shape[1], axis=1), where=norm_r > 0)
    ang = 2.0 * np.arctan2(np.linalg.norm(a - b, axis=0), np.linalg.norm(a + b, axis=0))
    return np.degrees(ang)


ASYM_3 = float(direction_error_deg(INDEX_SHARES, np.array([1e6]))[0])
ASYM_4 = float(direction_error_deg(THUMB_SHARES, np.array([1e6]))[0])
assert round(ASYM_3, 1) == 24.4 and round(ASYM_4, 1) == 24.1, (ASYM_3, ASYM_4)

W, H = c.WIDE, 4.62
L_X, L_W = 0.62, 2.40          # left column axes
R_X, R_W = 3.62, 2.74          # right column axes
TOP1, TOP2, AX_H = H - 0.50, H - 2.75, 1.40


def head(cv, x, y, letter, s=None):
    c.text(cv, x, y, letter, size=c.FS, weight="bold", ha="left")
    return x + 0.16


def panel_a(fig):
    ax = c.axes_in(fig, L_X, TOP1 - AX_H, L_W, AX_H)
    ax.grid(False)
    ax.set_xlim(0, 760)
    ax.set_ylim(0, 0.165)
    i = np.linspace(0.0, 760.0, 800)
    ax.plot(i, tau_of(i), color=c.COBALT, lw=c.LW_DATA, ls="-", zorder=3)
    ax.plot(i, K_LIN * i, color=c.SLATE, lw=1.0, ls=(0, (4.0, 2.0)), zorder=2)
    caps = [(155, "o", c.COBALT), (318, "o", c.COBALT), (478, "s", c.VERMILION),
            (683, "s", c.VERMILION)]
    for cur, mk, col in caps:
        t = float(tau_of(cur))
        ax.plot([0, cur], [t, t], color=c.SLATE, lw=c.LW_LEADER, ls=(0, (1.0, 1.6)), zorder=1)
        ax.plot([cur], [t], ls="none", marker=mk, ms=4.2, mfc=col, mec=c.PAPER, mew=0.5,
                zorder=6, clip_on=False)
    for cur, pct in ((478, "+75%"), (683, "+47%")):
        lo, hi = K_LIN * cur, float(tau_of(cur))
        ax.plot([cur], [lo], ls="none", marker="s", ms=4.0, mfc=c.PAPER, mec=c.VERMILION,
                mew=0.8, zorder=6)
        ax.annotate("", xy=(cur, hi), xytext=(cur, lo),
                    arrowprops=dict(arrowstyle="-|>", color=c.VERMILION, lw=0.8, shrinkA=3.2,
                                    shrinkB=3.4, mutation_scale=6), zorder=5)
        ax.text(cur - 14, 0.5 * (lo + hi), pct, fontsize=c.FS_SMALL, color=c.INK, ha="right",
                va="center", zorder=7)
    ax.set_xticks([0, 155, 318, 478, 683])
    ax.set_xticklabels(["0", "155\nworn", "318\nexecution", "478\nobsolete", "683\nobsolete"],
                       linespacing=1.15)
    ax.set_yticks([0.0, 0.05, 0.10, 0.15])
    ax.set_yticklabels(["0", "0.05", "0.10", "0.15"])
    ax.grid(True, axis="y")
    ax.set_xlabel("supply current (mA)", fontsize=c.FS, labelpad=2)
    ax.set_ylabel("servo torque (N\u00b7m)", fontsize=c.FS, labelpad=3)
    ax.text(440, 0.1346, "square-root law", fontsize=c.FS_SMALL, color=c.INK, ha="right",
            va="center", zorder=7)
    ax.text(750, 0.031, "linear stall line, 0.1463 N\u00b7m/A", fontsize=c.FS_SMALL,
            color=c.INK, ha="right", va="center", zorder=7)
    ax.text(750, 0.017, "meets the law at stall, 1.47 A", fontsize=c.FS_SMALL,
            color=c.SLATEDEEP, ha="right", va="center", zorder=7)
    return ax


def transfer(ax, shares, cap_label):
    x = np.linspace(0.0, 4.2, 700)
    xr = x[x >= 1.0]
    for k, u in enumerate(shares):
        col = RANK[k]
        if u < 1.0:
            ax.plot(xr, np.minimum(I_CAP * u * u * xr * xr, I_CAP), color=col, lw=1.0, ls=DASH,
                    dash_capstyle="butt", zorder=2.5 - 0.1 * k)
        ax.plot(x, I_CAP * u * u * np.minimum(x, 1.0) ** 2, color=col, lw=c.LW_DATA, ls="-",
                zorder=4 - 0.1 * k)
        label = "1" if u == 1.0 else ("%g" % u)
        ax.text(4.15, I_CAP * u * u + 11.0, label, fontsize=c.FS_SMALL, color=c.INK, ha="right",
                va="center", zorder=7, bbox=c.KNOCKOUT)
    if cap_label:
        ax.text(3.55, I_CAP + 11.0, "155 mA cap", fontsize=c.FS_SMALL, color=c.INK, ha="right",
                va="center", zorder=7, bbox=c.KNOCKOUT)
        # Direct curve-style labels replace a separate legend (rubric L199).
        ax.plot([2.55, 2.75], [120.0, 105.5], color=c.SLATEDEEP, lw=c.LW_LEADER, ls="-", zorder=5)
        t_clip = ax.text(2.42, 123.0, "clip (dashed)", fontsize=c.FS_SMALL, color=c.INK,
                         ha="center", va="bottom", zorder=7, bbox=c.KNOCKOUT)
        t_clip._qa_line_ok = True
        ax.plot([2.62, 2.62], [41.0, 55.8], color=c.SLATEDEEP, lw=c.LW_LEADER, ls="-", zorder=5)
        t_cap = ax.text(2.62, 38.0, "cap (solid)", fontsize=c.FS_SMALL, color=c.INK,
                        ha="center", va="top", zorder=7, bbox=c.KNOCKOUT)
        t_cap._qa_line_ok = True
    ax.set_xlim(0, 4.2)
    ax.set_ylim(0, 178)
    ax.set_xticks([0, 1, 2, 3, 4])
    ax.set_yticks([0, 50, 100, 150])
    ax.grid(True, axis="y")
    ax.grid(False, axis="x")


def panel_b(fig, cv):
    gap = 0.24
    w = (R_W - gap) / 2.0
    ax1 = c.axes_in(fig, R_X, TOP1 - AX_H, w, AX_H)
    ax2 = c.axes_in(fig, R_X + w + gap, TOP1 - AX_H, w, AX_H)
    transfer(ax1, INDEX_SHARES, True)
    transfer(ax2, THUMB_SHARES, False)
    ax2.set_yticklabels([])
    ax1.set_ylabel("servo current (mA)", fontsize=c.FS, labelpad=3)
    c.text(cv, R_X, TOP1 + 0.065, "index arm, G01\u2013G03", color=c.SLATEDEEP, ha="left")
    c.text(cv, R_X + w + gap, TOP1 + 0.065, "thumb arm, G10\u2013G13", color=c.SLATEDEEP,
           ha="left")
    c.text(cv, R_X + R_W / 2.0, TOP1 - AX_H - 0.27,
           "torque demand ratio x (\u2013)", size=c.FS, va="center")
    return ax1, ax2


def panel_c(fig):
    ax = c.axes_in(fig, L_X, TOP2 - AX_H, L_W, AX_H)
    x = np.linspace(0.0, 5.0, 1001)
    th3 = direction_error_deg(INDEX_SHARES, x)
    th4 = direction_error_deg(THUMB_SHARES, x)
    assert np.all(th3[x <= 1.0] < 1e-6) and np.all(th4[x <= 1.0] < 1e-6)
    ax.plot(x, np.zeros_like(x), color=c.COBALT, lw=c.LW_DATA, ls="-", zorder=4, clip_on=False)
    on = x >= 1.0
    ax.plot(x[on], th3[on], color=c.VERMILION, lw=c.LW_DATA, ls=(0, (4.0, 2.0)), zorder=3)
    ax.plot(x[on], th4[on], color=c.MAUVE, lw=c.LW_DATA, ls=(0, (4.0, 1.6, 1.2, 1.6)), zorder=3)
    # the lower label sits under both curves; keep it clear of the 4-servo one
    lab_x0 = 4.95 - c.text_width_in("4 servos: %.1f\u00b0" % ASYM_4) * 5.0 / L_W
    assert th4[x >= lab_x0].min() > 18.3 + 2.0, th4[x >= lab_x0].min()
    ax.set_xlim(0, 5.0)
    ax.set_ylim(-4.6, 28)
    ax.set_yticks([0, 5, 10, 15, 20, 25])
    ax.set_xticks([0, 1, 2, 3, 4, 5])
    ax.grid(True, axis="y")
    ax.grid(False, axis="x")
    ax.text(0.08, -2.35, "torque-space cap and uniform backstop: \u03b8 = 0", fontsize=c.FS_SMALL,
            color=c.INK, ha="left", va="center", zorder=7)
    ax.text(4.95, 26.8, "per-servo clip, 3 servos: %.1f\u00b0" % ASYM_3, fontsize=c.FS_SMALL,
            color=c.INK, ha="right", va="center", zorder=7, bbox=c.KNOCKOUT)
    ax.text(4.95, 18.3, "4 servos: %.1f\u00b0" % ASYM_4, fontsize=c.FS_SMALL,
            color=c.INK, ha="right", va="center", zorder=7)
    ax.set_xlabel("torque demand ratio x (\u2013)", fontsize=c.FS,
                  labelpad=2)
    ax.set_ylabel("direction error \u03b8 (\u00b0)", fontsize=c.FS, labelpad=3)
    return ax


def sup(n):
    table = str.maketrans("0123456789-", "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207b")
    return "10" + str(n).translate(table)


def panel_d(fig):
    ax = c.axes_in(fig, R_X, TOP2 - AX_H, R_W, AX_H)
    tau = np.logspace(-6, 300, 601)
    capped = I_CAP * np.minimum(tau / TAU_CAP, 1.0) ** 2
    with np.errstate(over="ignore"):
        uncapped = I_STALL * (tau / TAU_STALL) ** 2
    assert np.all(np.isfinite(capped)) and capped.max() <= I_CAP
    bad = ~np.isfinite(uncapped)
    assert bad.any() and np.all(bad[np.argmax(bad):])
    k_inf = int(np.argmax(bad))
    tau_inf = tau[k_inf]
    tau_last = tau[k_inf - 1]
    # overflow threshold: analytic value, confirmed by bisection in binary64
    tau_thr = TAU_STALL * math.sqrt(np.finfo(float).max / I_STALL)
    lo, hi = tau_thr * 0.5, tau_thr * 2.0
    with np.errstate(over="ignore"):
        def finite(t):
            return bool(np.isfinite(I_STALL * (np.float64(t) / TAU_STALL) ** 2))
        assert finite(lo) and not finite(hi)
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if finite(mid) else (lo, mid)
    assert abs(hi / tau_thr - 1.0) < 1e-12 and tau_last < hi <= tau_inf
    mant, expo = ("%.1e" % tau_thr).split("e")
    assert (mant, int(expo)) == ("7.5", 151)
    X = np.log10(tau)
    ax.plot(X, np.log10(capped), color=c.COBALT, lw=c.LW_DATA, ls="-", zorder=4)
    ax.plot(X[:k_inf], np.log10(uncapped[:k_inf]), color=c.VERMILION, lw=c.LW_DATA,
            ls=(0, (4.0, 2.0)), zorder=3)
    y_max = math.log10(np.finfo(float).max)
    ax.axhline(y_max, color=c.SLATE, lw=c.LW_LEADER, ls=(0, (1.0, 1.6)), zorder=1)
    ax.plot([math.log10(tau_inf)], [y_max], ls="none", marker="x", ms=5.0, mec=c.VERMILION,
            mew=1.1, zorder=6, clip_on=False)
    ax.set_xlim(-12, 312)
    ax.set_ylim(-14, 324)
    ticks = [0, 100, 200, 300]
    ax.set_xticks(ticks)
    ax.set_xticklabels([sup(t) for t in ticks])
    ax.set_yticks(ticks)
    ax.set_yticklabels([sup(t) for t in ticks])
    ax.grid(True, axis="y")
    ax.grid(False, axis="x")
    ax.set_xlabel("requested torque magnitude (N\u00b7m)", fontsize=c.FS, labelpad=2)
    ax.set_ylabel("peak servo current (mA)", fontsize=c.FS, labelpad=3)
    assert ("%.1e" % np.finfo(float).max).startswith("1.8e+308")
    ax.text(306, y_max - 18, "binary64 max, 1.8 \u00d7 %s" % sup(308), fontsize=c.FS_SMALL,
            color=c.SLATEDEEP, ha="right", va="center", zorder=7, bbox=c.KNOCKOUT)
    ax.text(108, 180, "uncapped: 1,470 (\u03c4 / 0.215)\u00b2 mA", fontsize=c.FS_SMALL,
            color=c.INK, ha="left", va="center", zorder=7)
    ax.text(108, 152, "\u221e above %s \u00d7 %s N\u00b7m" % (mant, sup(int(expo))),
            fontsize=c.FS_SMALL, color=c.INK, ha="left", va="center", zorder=7)
    ax.text(300, 28, "capped: peak 155 mA up to %s N\u00b7m" % sup(300), fontsize=c.FS_SMALL,
            color=c.INK, ha="right", va="center", zorder=7)
    return ax, tau_last, tau_inf


def build():
    fig = c.new_figure("wide", H)
    cv = c.canvas(fig)
    y1 = H - 0.15
    head(cv, 0.10, y1, "a")
    c.honesty_tag(cv, 3.04, H - 0.32, "software model; no bench data", ha="right")
    head(cv, R_X - 0.32, y1, "b")
    panel_a(fig)
    panel_b(fig, cv)
    y2 = H - 2.55
    head(cv, 0.10, y2, "c")
    head(cv, R_X - 0.32, y2, "d")
    panel_c(fig)
    panel_d(fig)
    return fig


if __name__ == "__main__":
    c.render(build, STEM)
