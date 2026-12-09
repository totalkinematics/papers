"""Fig. reply-class coverage for the vendored grammar and bus-fault differential
campaigns at glove1@be72db4 (data loaded directly from
figures/data/verification_results.json).
"""

import json
import os

import matplotlib.ticker as mticker

import _p12_common as c

STEM = "fig_fuzz_reply_class_coverage_seeds_0_299"

ACC, REF, REM = "accepted", "refusal", "remainder"

with open(os.path.join(c.HERE, "data", "verification_results.json"), "r", encoding="utf-8") as _f:
    _DATA = json.load(_f)


def _kind(name):
    return REF if name.startswith("ERR") else ACC


def _make_rows(rc_dict, top_n):
    items = sorted(rc_dict.items(), key=lambda kv: (-kv[1], kv[0]))
    rows = [(k, v, _kind(k)) for k, v in items[:top_n]]
    rest = sum(v for _, v in items[top_n:])
    if rest > 0:
        rows.append(("Other %d itemized classes" % (len(items) - top_n), rest, REM))
    return rows


PANEL_A = _make_rows(_DATA["grammar_five_tier"]["reply_classes"], 10)
PANEL_B = _make_rows(_DATA["fault_injection"]["reply_classes"], 14)

assert sum(n for _, n, _ in PANEL_A) == _DATA["grammar_five_tier"]["replies"]
assert sum(n for _, n, _ in PANEL_B) == _DATA["fault_injection"]["replies"]

STYLE = {
    ACC: dict(marker="o", mfc=c.GREEN, mec=c.GREEN, ms=4.2, mew=0.7),
    REF: dict(marker="s", mfc=c.VERMILION, mec=c.VERMILION, ms=3.9, mew=0.7),
    REM: dict(marker="D", mfc=c.PAPER, mec=c.SLATEDEEP, ms=4.0, mew=0.9),
}

DIRECT_TAG = {
    REF: "refusal",
    ACC: "accepted",
    REM: "remainder",
}

W, H = c.TEXT, 4.26
X0, XW = 1.60, 2.86
PITCH = 0.122
XMIN, XMAX = 100.0, 9.0e5


def panel(fig, rows, y_top, letter, direct_tags=False):
    n = len(rows)
    h = n * PITCH
    ax = c.axes_in(fig, X0, y_top - h, XW, h)
    ax.set_xscale("log")
    ax.set_xlim(XMIN, XMAX)
    ax.set_ylim(n - 0.25, -0.55)
    ax.grid(True, axis="x")
    ax.grid(False, axis="y")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=4)
    ax.set_yticks(range(n))
    ax.set_yticklabels([r[0] for r in rows], fontsize=c.FS_SMALL, color=c.INK)
    ticks = [100, 1000, 10000, 100000]
    ax.set_xticks(ticks)
    ax.set_xticklabels([c.fmt_int(t) for t in ticks])
    ax.xaxis.set_minor_locator(mticker.NullLocator())
    tagged = set()
    for i, (_, count, kind) in enumerate(rows):
        st = STYLE[kind]
        ax.plot([XMIN, count], [i, i], color=c.HAIR, lw=0.7, ls="-", zorder=2)
        ax.plot([count], [i], marker=st["marker"], ms=st["ms"], mfc=st["mfc"], mec=st["mec"],
                mew=st["mew"], ls="none", zorder=4)
        lbl = c.fmt_int(count)
        if direct_tags and kind not in tagged:
            tagged.add(kind)
            lbl = "%s (%s)" % (lbl, DIRECT_TAG[kind])
        ax.text(count * 1.32, i, lbl, fontsize=c.FS_SMALL, color=c.INK,
                va="center", ha="left", zorder=6, bbox=c.KNOCKOUT)
    c.tk.tk_panel_label(ax, letter, dx_pt=-(X0 - 0.10) * 72.0, dy_pt=5.0)
    return ax


def build():
    fig = c.new_figure("text", H)
    top_a = H - 0.24
    panel(fig, PANEL_A, top_a, "a", direct_tags=True)
    top_b = top_a - len(PANEL_A) * PITCH - 0.40
    ax_b = panel(fig, PANEL_B, top_b, "b", direct_tags=False)
    ax_b.set_xlabel("replies per class (count)", fontsize=c.FS)
    return fig


if __name__ == "__main__":
    c.render(build, STEM)
