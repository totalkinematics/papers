"""Figure 3 (Section 4): campaign-wide convergence and regression landscape
across the frozen 2026-12-08 18:58 EST corpus lock (12 multi-round slices,
192 triplets, 177 strict adjacent transitions).

Panels (panel letters only; full descriptions live in the manuscript caption)
  a  slice-equal vs. triplet-weighted mean and minimum council score over
     five normalized progress quintiles, plus >= 9/9/9 share per quintile.
  b  unconditional and conditional adjacent regression rates with Wilson
     95% intervals (strict adjacent n = 177 and both-blind n = 160).
  c  all 12 multi-round slices ranked by adjacent Major/Minor escalation
     rate with Wilson 95% intervals.

Run:  python3 -B figures/make_fig_corpus_nonmonotonic_landscape.py
"""

from __future__ import annotations

import matplotlib.ticker as mticker
from matplotlib.patches import Rectangle

import _p02_common as c

tk = c.tk
STEM = "fig_corpus_nonmonotonic_landscape"
SECTION = "04_corpus_dynamics.tex"

H = 5.05                       # compact wide-tier height (6.50 x 5.05 in)

# Panel a (line axes) and Panel b (bar axes, >= 9/9/9 share)
A_L, A_B, A_W, A_H = 0.56, 3.55, 2.34, 1.18
A_XLIM = (0.3, 5.3)
A_YLIM = (6.9, 8.6)
A_XLABEL_Y = 3.23
S_L, S_W = 4.52, 1.90
S_XLIM = (0.4, 5.6)
S_YLIM = (0.0, 33.0)

# Panels c and d share one row grid (row 0 at top)
P = 0.160
B_BOTTOM = 0.44
B_ROWS = 15
TOP = B_BOTTOM + B_ROWS * P
HEAD_Y = TOP + 0.08
B_LAB_R = 1.94
B_L, B_W = 2.02, 1.14
C_HEAD_X = 3.46
C_LAB_R = 4.76
C_L, C_W = 4.84, 0.88
C_PCT_R, C_KN_R = 6.08, 6.42
BASE_DY = 0.035
KEY_Y = 0.08


def row_y(i):
    return TOP - (i + 0.5) * P


def x_in(left, width, pct):
    return left + width * pct / 100.0


def pct_str(v):
    return "%s\u2009%%" % c.fmt_num(v, 1)


def row_text(cv, x, i, s, ha="right", bold=False, colour=None, **kw):
    return cv.text(x, row_y(i) - BASE_DY, s, ha=ha, va="baseline", fontsize=c.FS_SMALL,
                   fontweight="bold" if bold else "normal", color=colour or c.INK, **kw)


def rate_axes(fig, left, width, n_rows, labelled):
    ax = c.axes_in(fig, left, TOP - (n_rows + 1) * P, width, n_rows * P)
    c.style_axes(ax, "x")
    ax.set_xlim(0.0, 100.0)
    ax.set_ylim(n_rows + 0.5, 0.5)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(
        lambda v, _p: ("%d" % round(v)) if round(v) in labelled else ""))
    ax.tick_params(axis="x", pad=2.0)
    return ax


def whisker(ax, y, lo, hi, colour, lw, z=3.0):
    ax.plot([lo, hi], [y, y], color=colour, lw=lw, ls="-", solid_capstyle="butt", zorder=z,
            clip_on=False)


def dot(ax, x, y, marker, colour, ms, z=3.2, edge=None):
    ax.plot([x], [y], ls="none", marker=marker, markersize=ms, markerfacecolor=colour,
            markeredgecolor=edge or colour, markeredgewidth=0.5, zorder=z, clip_on=False)


def panel_a(fig, cv, d):
    qs = d["corpus"]["quintiles"]
    ns = [q["n"] for q in qs]
    se_mean = [q["se_mean"] for q in qs]
    se_min = [q["se_min"] for q in qs]
    tw_mean = [q["tw_mean"] for q in qs]
    tw_min = [q["tw_min"] for q in qs]
    share = [q["share999"] for q in qs]

    c.assert_in_tex(
        SECTION,
        r"mean score rises steadily from \num{%.2f} to \num{%.2f}" % (se_mean[0], se_mean[4]),
        r"peak at mid-campaign (\num{%.2f} in Quintile~3) and dip in Quintile~5 (\num{%.2f})"
        % (tw_mean[2], tw_mean[4]),
        r"declines monotonically from \tkqty{%.1f}{\percent} to \tkqty{%.1f}{\percent}"
        % (share[0], share[4]),
        r"$n = %s$ triplets" % ", ".join(str(n) for n in ns),
        r"slice-equal minimum score rises from \num{%.3f} to \num{%.3f}" % (se_min[0], se_min[4]),
    )

    x = [1, 2, 3, 4, 5]
    ax = c.axes_in(fig, A_L, A_B, A_W, A_H)
    c.style_axes(ax, "y")
    ax.set_xlim(*A_XLIM)
    ax.set_ylim(*A_YLIM)
    ax.set_xticks(x)
    ax.set_xticklabels(["Q%d" % q for q in x])
    ax.set_yticks([7.0, 7.5, 8.0, 8.5])
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.1f"))
    ax.set_ylabel("council score (0%s10)" % c.EN, fontsize=c.FS, color=c.INK)

    def series(ys, cname, dash_name, marker, lw, ms):
        col = c.P[cname]
        line, = ax.plot(x, ys, color=col, lw=lw, ls=tk.linestyle_for(dash_name), marker=marker,
                        markersize=ms, markerfacecolor=col, markeredgecolor=c.PAPER,
                        markeredgewidth=0.5, zorder=3, clip_on=False, solid_capstyle="round")
        return line

    # Four distinct house dash patterns and markers (greyscale & CVD legible)
    l_tw_mean = series(tw_mean, "vermilion", "vermilion", "s", c.LW_DATA, 3.8)
    l_se_mean = series(se_mean, "cobalt", "cobalt", "o", c.LW_DATA, 4.0)
    l_tw_min = series(tw_min, "vermilion", "mauve", "v", c.LW_DATA, 3.4)
    l_se_min = series(se_min, "cobalt", "green", "D", c.LW_DATA, 3.1)
    labels = tk.direct_label_lines(
        ax, [l_tw_mean, l_se_mean, l_tw_min, l_se_min],
        ["triplet-weighted mean %s" % c.fmt_num(tw_mean[4], 2),
         "slice-equal mean %s" % c.fmt_num(se_mean[4], 2),
         "triplet-weighted min %s" % c.fmt_num(tw_min[4], 2),
         "slice-equal min %s" % c.fmt_num(se_min[4], 2)],
        fontsize=c.FS_SMALL, pad_pt=6.0)
    for ann in labels[2:]:
        ann.set_color(c.SLATEDEEP)
    for ys, colour in ((se_mean, c.INK), (se_min, c.SLATEDEEP)):
        ax.annotate(c.fmt_num(ys[0], 2), (1, ys[0]), xytext=(-5.5, 0.0),
                    textcoords="offset points", ha="right", va="center",
                    fontsize=c.FS_SMALL, color=colour, annotation_clip=False)
    ax.annotate("%s peak (Q3)" % c.fmt_num(tw_mean[2], 2), (3, tw_mean[2]), xytext=(0.0, 4.5),
                textcoords="offset points", ha="center", va="bottom", fontsize=c.FS_SMALL,
                color=c.INK, bbox=c.KNOCKOUT, zorder=6, annotation_clip=False)
    cv.text(A_L + A_W / 2.0, A_XLABEL_Y, "progress quintile", ha="center", va="baseline",
            fontsize=c.FS, color=c.INK)

    sx = c.axes_in(fig, S_L, A_B, S_W, A_H)
    c.style_axes(sx, None)
    sx.set_xlim(*S_XLIM)
    sx.set_ylim(*S_YLIM)
    sx.bar(x, share, width=0.56, color=c.ALERT[0], edgecolor=c.VERMILION, linewidth=c.LW_AXIS,
           zorder=2)
    sx.set_xticks(x)
    sx.set_xticklabels(["Q%d" % q for q in x])
    sx.set_yticks([])
    sx.spines["left"].set_visible(False)
    for xi, v in zip(x, share):
        sx.annotate(pct_str(v), (xi, v), xytext=(0.0, 2.5), textcoords="offset points",
                    ha="center", va="bottom", fontsize=c.FS_SMALL, color=c.INK)
    cv.text(S_L, A_B + A_H + 0.06, "share \u22659/9/9 (%, triplet-weighted)",
            ha="left", va="baseline", fontsize=c.FS_SMALL, color=c.INK)
    cv.text(S_L + S_W / 2.0, A_XLABEL_Y, "progress quintile", ha="center", va="baseline",
            fontsize=c.FS, color=c.INK)

    c.panel_header(cv, 0.06, H - 0.16, "a", "")
    c.panel_header(cv, S_L - 0.18, H - 0.16, "b", "")
    return ax, sx


# Pure Unicode Inter strings (zero mathtext, zero STIXGeneral, >= 7 pt)
# matching Table 2 notation (\underline{x}_r via crisp vector underbars on x)
COND_LABELS = {
    "floor_lt9_given_ge9": ("P(x\u1d63\u208a\u2081 < 9 | x\u1d63 \u2265 9)",
                            r"$P(\underline{x}_{r+1} < 9 \mid \underline{x}_r \ge 9)$"),
    "maj_gt0_given_0": ("P(Maj\u1d63\u208a\u2081 > 0 | Maj\u1d63 = 0)",
                        r"$P(\text{Maj}_{r+1} > 0 \mid \text{Maj}_r = 0)$"),
    "cm_gt0_given_0": ("P(C+M\u1d63\u208a\u2081 > 0 | C+M\u1d63 = 0)",
                       r"$P(\text{C+M}_{r+1} > 0 \mid \text{C+M}_r = 0)$"),
    "crit_gt0_given_0": ("P(Crit\u1d63\u208a\u2081 > 0 | Crit\u1d63 = 0)",
                         r"$P(\text{Crit}_{r+1} > 0 \mid \text{Crit}_r = 0)$"),
}


def _draw_x_underbars(cv, fig, txt_artist, full_str, y_base):
    """Draw exact vector underbars beneath both 'x' glyphs in P(x_r+1 < 9 | x_r >= 9)
    so Inter renders true floor notation with zero fallback fonts."""
    fig.canvas.draw()
    bb = txt_artist.get_window_extent(fig.canvas.get_renderer())
    x_left_in = bb.x0 / fig.dpi
    y_bar = y_base - 0.014
    for idx in (i for i, ch in enumerate(full_str) if ch == "x"):
        w_pre = c.text_size_in(fig, full_str[:idx], c.FS_SMALL)[0] if idx > 0 else 0.0
        w_x = c.text_size_in(fig, full_str[:idx + 1], c.FS_SMALL)[0] - w_pre
        cv.plot([x_left_in + w_pre + 0.002, x_left_in + w_pre + w_x - 0.002],
                [y_bar, y_bar], color=c.INK, lw=0.55, solid_capstyle="butt",
                clip_on=False, zorder=6)


def panel_b(fig, cv, d):
    tex = d["tex"]
    unc = d["corpus"]["unconditional"]
    cond = d["corpus"]["conditional"]
    n_s, n_b = tex["n_strict"], tex["n_bothblind"]

    needles = []
    for r in unc:
        sp, sk, slo, shi = r["strict"]
        bp, _bk, blo, bhi = r["bothblind"]
        needles.append(r"& %.1f & %d/%d & %.1f & %.1f & %.1f & %.1f & %.1f &"
                       % (sp, sk, n_s, slo, shi, bp, blo, bhi))
    for r in cond:
        needles.append(COND_LABELS[r["key"]][1])
        needles.append(r"& %.1f & %d/%d & %.1f & %.1f &"
                       % (r["pct"], r["k"], r["n"], r["lo"], r["hi"]))
    c.assert_in_tex(SECTION, *needles)

    ax = rate_axes(fig, B_L, B_W, B_ROWS - 1, labelled=(0, 50, 100))
    y_st, y_bb = -0.15, 0.29   # 0.44 * 11.52 pt = 5.07 pt intra-pair separation
    per_in = 100.0 / B_W

    def value(i, pct, at):
        t = row_text(cv, x_in(B_L, B_W, at + 2.5), i, pct_str(pct), ha="left", bold=False)
        w = c.text_size_in(fig, t)[0]
        ax.add_patch(Rectangle((at + 2.5 - 0.015 * per_in, i - 0.39), (w + 0.03) * per_in, 0.78,
                               facecolor=c.PAPER, edgecolor="none", zorder=1.0, clip_on=False))

    row_text(cv, 0.06, 0, "Unconditional", ha="left", colour=c.SLATEDEEP, fontstyle="italic")
    for i, r in enumerate(unc, start=1):
        sp, _sk, slo, shi = r["strict"]
        bp, _bk, blo, bhi = r["bothblind"]
        row_text(cv, B_LAB_R, i, r["label"])
        whisker(ax, i + y_bb, blo, bhi, c.SLATE, 0.65)
        dot(ax, bp, i + y_bb, "o", c.SLATE, 2.6)
        whisker(ax, i + y_st, slo, shi, c.INK, 1.0)
        dot(ax, sp, i + y_st, "o", c.INK, 3.4, edge=c.PAPER)
        value(i, sp, max(shi, bhi))

    # Direct series labels replacing bottom key (rubric: <= 4 series -> direct labels)
    # 1) strict adjacent directly above row 1's black interval
    sp1 = unc[0]["strict"][0]
    x_sp1 = x_in(B_L, B_W, sp1)
    y_sp1 = TOP - (1 + y_st + 0.5) * P
    row_text(cv, B_L, 0, "strict adjacent (n = %d)" % n_s, ha="left", colour=c.INK)
    cv.plot([x_sp1, x_sp1], [row_y(0) - BASE_DY - 0.025, y_sp1 + 0.035],
            color=c.SLATEDEEP, lw=c.LW_LEADER, ls="-", solid_capstyle="butt",
            clip_on=False, zorder=5)

    # 2) both-blind directly below row 9's grey interval (in open right half of row 10)
    i0 = len(unc) + 1
    bp9 = unc[-1]["bothblind"][0]
    x_bp9 = x_in(B_L, B_W, bp9)
    y_bp9 = TOP - (len(unc) + y_bb + 0.5) * P
    row_text(cv, B_L, i0, "both-blind (n = %d)" % n_b, ha="left", colour=c.SLATEDEEP)
    cv.plot([x_bp9, x_bp9], [y_bp9 - 0.030, row_y(i0) - BASE_DY + 0.085],
            color=c.SLATEDEEP, lw=c.LW_LEADER, ls="-", solid_capstyle="butt",
            clip_on=False, zorder=5)

    row_text(cv, 0.06, i0, "Conditional (strict adjacent)", ha="left", colour=c.SLATEDEEP,
             fontstyle="italic")
    for j, r in enumerate(cond, start=i0 + 1):
        lbl = "%s, n = %d" % (COND_LABELS[r["key"]][0], r["n"])
        t_lbl = row_text(cv, B_LAB_R, j, lbl)
        if r["key"] == "floor_lt9_given_ge9":
            _draw_x_underbars(cv, fig, t_lbl, lbl, row_y(j) - BASE_DY)
        whisker(ax, j, r["lo"], r["hi"], c.INK, 1.0)
        dot(ax, r["pct"], j, "o", c.INK, 3.4, edge=c.PAPER)
        value(j, r["pct"], r["hi"])

    ax.set_xlabel("transition rate (%)", fontsize=c.FS, color=c.INK, labelpad=3.0)
    c.panel_header(cv, 0.06, HEAD_Y, "c", "")
    return ax


def panel_c(fig, cv, d):
    rows = sorted(d["corpus"]["per_slice"], key=lambda r: (-r["k"] / r["n"], r["slice"]))
    k_all, n_all = sum(r["k"] for r in rows), sum(r["n"] for r in rows)
    pooled = 100.0 * k_all / n_all
    by_slice = {r["slice"]: r for r in rows}
    confirmed = {c.EPISODES[e]["slice"]: e for e in ("hand1", "robotics", "tk1")}
    candidate = c.EPISODES["dog1"]["slice"]
    dog1, rob = by_slice[candidate], by_slice[c.EPISODES["robotics"]["slice"]]

    c.assert_in_tex(
        SECTION,
        r"adjacent Major/Minor escalation reached \tkqty{%.1f}{\percent} (\num{%d}/\num{%d})"
        % (dog1["pct"], dog1["k"], dog1["n"]),
        r"escalation rose to \tkqty{%.1f}{\percent} (\num{%d}/\num{%d})"
        % (d["tex"]["dog1_window_pct"], d["tex"]["dog1_window_esc"][0],
           d["tex"]["dog1_window_esc"][1]),
    )
    c.assert_in_tex(
        "06_episode2_and_episode3.tex",
        r"\tkqty{%.1f}{\percent} (\num{%d}/\num{%d}) adjacent Major/Minor escalation rate"
        % (rob["pct"], rob["k"], rob["n"]),
    )

    ax = rate_axes(fig, C_L, C_W, len(rows), labelled=(0, 50, 100))
    ax.axvline(pooled, color=c.SLATEDEEP, lw=c.LW_DATA, ls=tk.linestyle_for("green"), zorder=1.6)
    row_text(cv, x_in(C_L, C_W, pooled), 0, "pooled %s" % pct_str(pooled), ha="center",
             colour=c.SLATEDEEP)

    for i, r in enumerate(rows, start=1):
        lo, hi = r["wilson"]
        if r["slice"] in confirmed:
            e = c.EPISODES[confirmed[r["slice"]]]
            whisker(ax, i, lo, hi, e["colour"], 1.0)
            dot(ax, r["pct"], i, e["marker"], e["colour"], 4.2 if e["marker"] == "^" else 3.8,
                edge=c.PAPER)
            strong = True
        elif r["slice"] == candidate:
            whisker(ax, i, lo, hi, c.SLATE, 1.0)
            dot(ax, r["pct"], i, "D", c.SLATE, 3.4, edge=c.PAPER)
            strong = True
        else:
            whisker(ax, i, lo, hi, c.SLATE, 0.6)
            dot(ax, r["pct"], i, "o", c.SLATE, 2.6)
            strong = False
        colour = c.INK if strong else c.SLATEDEEP
        name = row_text(cv, C_LAB_R, i, r["slice"], bold=strong, colour=colour)
        row_text(cv, C_PCT_R, i, pct_str(r["pct"]), bold=strong, colour=colour)
        row_text(cv, C_KN_R, i, "%d/%d" % (r["k"], r["n"]), bold=strong, colour=colour)
        if r["slice"] == candidate:
            x0 = C_LAB_R - c.text_size_in(fig, name)[0] - 0.08
            cv.add_patch(Rectangle((x0, row_y(i) - 0.074), C_KN_R + 0.045 - x0, 0.148,
                                   facecolor="none", edgecolor=c.AMBER,
                                   linewidth=c.LW_AXIS, joinstyle="miter", zorder=4))

    ax.set_xlabel("escalation rate (%)", fontsize=c.FS, color=c.INK, labelpad=3.0)

    y1, y2 = KEY_Y + 0.13, KEY_Y
    xm = C_HEAD_X + 0.05
    for k, ep in enumerate(("hand1", "robotics", "tk1")):
        e = c.EPISODES[ep]
        cv.plot([xm + 0.105 * k], [y1 + BASE_DY], ls="none", marker=e["marker"],
                markersize=4.2 if e["marker"] == "^" else 3.8, markerfacecolor=e["colour"],
                markeredgecolor=c.PAPER, markeredgewidth=0.5)
    xt = xm + 0.31
    cv.text(xt, y1, "confirmed divergence episodes (Ep. 1%s3)" % c.EN,
            ha="left", va="baseline", fontsize=c.FS_SMALL, color=c.SLATEDEEP)
    cv.add_patch(Rectangle((C_HEAD_X + 0.005, y2 + BASE_DY - 0.05), 0.25, 0.10,
                           facecolor="none", edgecolor=c.AMBER, linewidth=c.LW_AXIS,
                           joinstyle="miter"))
    cv.plot([xm + 0.105], [y2 + BASE_DY], ls="none", marker="D", markersize=3.4,
            markerfacecolor=c.SLATE, markeredgecolor=c.PAPER, markeredgewidth=0.5)
    dwk, dwn = d["tex"]["dog1_window_esc"]
    cv.text(xt, y2, "candidate (whole slice; R22%sR31: %d/%d)" % (c.EN, dwk, dwn),
            ha="left", va="baseline", fontsize=c.FS_SMALL, color=c.SLATEDEEP)

    c.panel_header(cv, C_HEAD_X, HEAD_Y, "d", "")
    return ax


def main():
    c.setup_style()
    d = c.load_data()
    fig = c.new_figure(H, tier="wide")
    cv = c.canvas(fig)
    panel_a(fig, cv, d)
    panel_b(fig, cv, d)
    panel_c(fig, cv, d)
    c.finalize(fig, STEM)


if __name__ == "__main__":
    main()
