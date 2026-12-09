"""Figure 5: growth of the static test suite over the first-parent history.

For every first-parent commit from the root (ad13e26) to the pinned 177f532 the
script lists the tree with ``git ls-tree -r``, reads every ``test_*.py`` blob at
that commit with ``git cat-file -p`` and counts ``def test_*`` definitions
(module-level functions and methods, sync or async) with the regular expression
``^\\s*(?:async\\s+)?def test_``. Paths map to suites:
``builds/<build>/tests/test_*.py`` -> <build> and ``tests/test_repo_integrity.py``
-> governance; any other test file aborts the build. Times are committer dates
(all on 8 Dec 2026, UTC-5; the author dates are identical).

Review-round markers are derived from the commit subjects: the first-parent
commit whose subject reads "close all R<n>", "close all Round <n>" or "lock all
R<n>" closed blind review round n (R2 to R11). Residual folds (b711f89,
26e1045) are not round markers. The R1 fix 6a45460 sits on a side branch that
562df17 merged; that merge is marked separately.

Collected pytest cases (989 at 177f532, 949 at 569a0af) are cited from the
paper, not recomputed: collecting them needs a checkout and a pytest run.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

import numpy as np
from matplotlib.text import Text

import _common as C
from _pinned import PIN, PIN_SHA, git, repo_rel

STEM = "fig05_test_growth_timeline"
TEST_RE = re.compile(r"^\s*(?:async\s+)?def test_", re.M)
ROUND_RE = re.compile(r"\b(?:close|lock) all (?:R|Round )(\d+)\b", re.I)
BUILDS = ("amazinghand", "hexapods", "rocky-desk", "so-101", "stringman", "xlerobot")
GOV = "governance"
GOV_FILE = "tests/test_repo_integrity.py"

# Checks on the computed series (the figure fails to build if the history differs).
EXPECT_TOTALS = [0, 15, 30, 53, 91, 164, 179, 238, 244, 250, 270, 275, 289, 291, 297,
                 305, 317, 328, 338, 344, 351]
EXPECT_PIN = {"so-101": 59, "stringman": 49, "amazinghand": 25, "xlerobot": 27,
              "rocky-desk": 29, "hexapods": 93, GOV: 69}
EXPECT_569 = {"so-101": 58, "stringman": 49, "amazinghand": 24, "xlerobot": 26,
              "rocky-desk": 27, "hexapods": 92, GOV: 68}
EXPECT_ROUNDS = {2: "95bed88", 3: "f228338", 4: "36ae2d6", 5: "e5fe95f", 6: "3406034",
                 7: "69031b1", 8: "41026ea", 9: "3008cc4", 10: "569a0af", 11: "177f532"}
EXPECT_ORDER = ("xlerobot", "so-101", "amazinghand", "rocky-desk", "stringman", "hexapods",
                GOV)
J1J2_MERGE, J1J2_FIX = "562df17", "6a45460"

# Cited, not computed.
CASES = {"177f532": 989, "569a0af": 949}
CASES_SOURCES = [
    "sections/03_repository_architecture_and_bom_governance.tex:29",
    "sections/06_evaluation_and_adversarial_forensics.tex:21",
]


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def _suite(path):
    """Suite of a test file, None for non-test files; raises on unmapped tests."""
    parts = path.split("/")
    name = parts[-1]
    if not (name.startswith("test_") and name.endswith(".py")):
        return None
    if path == GOV_FILE:
        return GOV
    if len(parts) == 4 and parts[0] == "builds" and parts[2] == "tests" and parts[1] in BUILDS:
        return parts[1]
    raise ValueError("unmapped test file: %s" % path)


def _hours(iso):
    dt = datetime.fromisoformat(iso)
    if dt.utcoffset() != timedelta(hours=-5) or dt.date() != date(2026, 12, 8):
        raise ValueError("commit outside 8 Dec 2026 UTC-5: %s" % iso)
    return dt.hour + dt.minute / 60.0 + dt.second / 3600.0


def compute():
    log = git("log", "--first-parent", "--reverse", "--format=%H%x09%cI%x09%aI%x09%s", PIN_SHA)
    blob_counts = {}
    commits = []
    for row in log.strip().splitlines():
        sha, ci, ai, subject = row.split("\t", 3)
        if ci != ai:
            raise ValueError("author and committer dates differ at %s" % sha[:7])
        per = dict.fromkeys(EXPECT_ORDER, 0)
        for entry in git("ls-tree", "-r", sha).splitlines():
            meta, path = entry.split("\t", 1)
            suite = _suite(path)
            if suite is None:
                continue
            oid = meta.split()[2]
            if oid not in blob_counts:
                blob_counts[oid] = len(TEST_RE.findall(git("cat-file", "-p", oid)))
            per[suite] += blob_counts[oid]
        m = ROUND_RE.search(subject)
        commits.append({"sha": sha[:7], "time": ci[11:19], "t": _hours(ci), "per": per,
                        "total": sum(per.values()), "round": int(m.group(1)) if m else None})
    shas = [c["sha"] for c in commits]
    totals = [c["total"] for c in commits]
    assert shas[-1] == PIN and totals == EXPECT_TOTALS, totals
    assert commits[-1]["per"] == EXPECT_PIN, commits[-1]["per"]
    assert commits[shas.index("569a0af")]["per"] == EXPECT_569
    rounds = {c["round"]: c["sha"] for c in commits if c["round"] is not None}
    assert rounds == EXPECT_ROUNDS, rounds
    # 562df17 is the first-parent merge that brought the R1 fix 6a45460 in
    side = git("rev-list", "%s^1..%s^2" % (J1J2_MERGE, J1J2_MERGE)).split()
    assert any(s.startswith(J1J2_FIX) for s in side)
    arrival = {s: next(i for i, c in enumerate(commits) if c["per"][s] > 0) for s in EXPECT_ORDER}
    order = tuple(sorted(EXPECT_ORDER, key=lambda s: (arrival[s], s)))
    assert order == EXPECT_ORDER, order
    return {"commits": commits, "order": order, "arrival": {s: shas[i] for s, i in arrival.items()},
            "rounds": rounds, "j1j2": commits[shas.index(J1J2_MERGE)]}


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
XMIN, XMAX = 1.5, 19.5          # h on 8 Dec 2026 (UTC-5)
YMAX = 400
LEFT = 0.50                     # in; y label + tick labels
AXES_H = 1.80                   # in
TOP_MARGIN = 0.07               # in; canvas top to the caps of the round row
TICK_LEN = 0.035                # in; round tick above the axes
ROW_GAP = 0.03                  # in; tick end to the round labels' baseline
LABEL_PAD = 4.0 * C.PT          # in; stack end to the direct labels
FILLS = (C.data_fill("neutral_mid"), C.data_fill("neutral_light"))


def _step_max(t, v, x0, x1):
    """Max of the right-continuous step function (t, v) over [x0, x1]."""
    t, v = np.asarray(t), np.asarray(v)
    k0 = max(int(np.searchsorted(t, x0, side="right")) - 1, 0)
    k1 = max(int(np.searchsorted(t, x1, side="right")) - 1, 0)
    return float(v[k0:k1 + 1].max())


def _check_clear(ax, texts, t, total, clear_in=0.05):
    """Free labels inside the axes keep `clear_in` inches above the total curve."""
    fig = ax.figure
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    kx, ky = C.data_per_in(ax)
    for tx in texts:
        bb = Text.get_window_extent(tx, r)
        (x0, y0), (x1, _) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])
        top = _step_max(t, total, x0 - clear_in * kx, x1 + clear_in * kx)
        if (y0 - top) / ky < clear_in:
            raise ValueError("%r only %.3f in above the curve" % (tx.get_text(), (y0 - top) / ky))
        if x1 > XMAX:
            raise ValueError("%r leaves the axes" % tx.get_text())


def draw(d, H):
    fig = C.chart("text", H)
    W = fig.get_size_inches()[0]
    commits, order = d["commits"], d["order"]
    final = commits[-1]["per"]

    # right-hand direct labels: band name + count at 177f532, then the total
    labels = [("%s %d" % (s, final[s]), "ink") for s in order]
    labels.append(("total %d" % commits[-1]["total"], "accent"))
    lab_w = max(C.measure(fig, s, st) for s, st in labels)
    ax_top = H - TOP_MARGIN - C.CAP * 7 * C.PT - ROW_GAP - TICK_LEN
    aw = W - 0.05 - lab_w - LABEL_PAD - LEFT
    ax = C.axes_in(fig, LEFT, ax_top - AXES_H, aw, AXES_H)

    t = np.array([c["t"] for c in commits] + [XMAX])
    base = np.zeros(len(t))
    tops = []
    for k, s in enumerate(order):
        v = np.array([c["per"][s] for c in commits] + [final[s]], float)
        top = base + v
        ax.fill_between(t, base, top, step="post", facecolor=FILLS[k % 2], edgecolor="none",
                        linewidth=0.0, zorder=1)
        tops.append(top)
        base = top
    for top in tops[:-1]:
        ax.step(t, top, where="post", color=C.PAPER, lw=0.6, linestyle="solid", zorder=1.5)
    total = tops[-1]
    ax.step(t, total, where="post", color=C.COBALT, lw=1.2, linestyle="solid", zorder=3)

    ax.set_xlim(XMIN, XMAX)
    ax.set_ylim(0, YMAX)
    ax.set_xticks(range(2, 19, 2))
    ax.set_yticks(range(0, YMAX + 1, 100))
    ax.xaxis.grid(False)
    ax.set_xlabel("commit time on 8 Dec 2026 (h, UTC\u22125)")
    ax.set_ylabel("test functions (count)")

    kx, ky = C.data_per_in(ax)
    ov = C.overlay(fig)              # inch units, for text set on the typographic grid

    def x_in(hours):
        return LEFT + (hours - XMIN) / (XMAX - XMIN) * aw

    def y_in(count):
        return ax_top - AXES_H + count / ky

    # commits that closed review rounds: dots on the total line
    for rnd, sha in sorted(d["rounds"].items()):
        c = next(c for c in commits if c["sha"] == sha)
        C.chart_dot(ax, c["t"], c["total"])

    # 562df17: merge of the R1 so-101 leader J1/J2 fix
    j = d["j1j2"]
    y_flag = 372.0
    ax.plot([j["t"], j["t"]], [0.0, y_flag], color=C.VERMILION, lw=0.8,
            dashes=C.DASH["dashed"], zorder=2.5)
    flag = C.text_block(ov, x_in(j["t"]) + 0.045, y_in(y_flag) + 0.5 * C.CAP * 7 * C.PT,
                        [[("%s (%s): so-101 leader" % (j["sha"], j["time"][:5]), "ink")],
                         [("J1/J2 fix merged (R1, %s)" % J1J2_FIX, "ink")]])
    C.free_text(fig, flag)
    _check_clear(ax, flag, t, total)

    # direct labels at the right end of the stack, spread to a 1.4 em pitch
    mids, cum = [], 0.0
    for s in order:
        mids.append(cum + final[s] / 2.0)
        cum += final[s]
    mids.append(cum)
    pos = C.tk.spread_labels([m / ky for m in mids], 1.4 * 7 * C.PT)
    moved = max(abs(p * ky - m) / ky for p, m in zip(pos, mids))
    if moved > 0.02:
        raise ValueError("direct labels displaced by %.3f in; add leaders" % moved)
    x_lab = XMAX + LABEL_PAD * kx
    for (s, st), p in zip(labels, pos):
        C.put(ax, x_lab, C.caps_baseline(ax, p * ky), s, st, ha="left", clip_on=False)

    # round row above the axes: short ticks at the closing commits, labels R2..R11
    base_r = ax_top + TICK_LEN + ROW_GAP
    spans = []
    for rnd, sha in sorted(d["rounds"].items()):
        c = next(c for c in commits if c["sha"] == sha)
        x = x_in(c["t"])
        C.line(ov, [(x, ax_top), (x, ax_top + TICK_LEN)], color=C.SLATE, lw=0.6)
        s = "R%d" % rnd
        w = C.measure(fig, s, "body")
        C.put(ov, x, base_r, s, "body", ha="center")
        spans.append((x - w / 2.0, x + w / 2.0))
    for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
        if b0 - a1 < 0.04:
            raise ValueError("round labels %.3f in apart" % (b0 - a1))
    if spans[-1][1] > W - 0.05:
        raise ValueError("round row leaves the canvas")
    prefix = "review round closed"
    px1 = spans[0][0] - 0.08
    if px1 - C.measure(fig, prefix, "note") < LEFT:
        raise ValueError("round-row prefix runs past the axes' left edge")
    C.put(ov, px1, base_r, prefix, "note", ha="right")

    # notes under the x label, aligned with the left edge of the y label
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    x_notes = ax.yaxis.label.get_window_extent(r).x0 / fig.dpi
    if x_notes < 0.04:
        raise ValueError("y label leaves the canvas (x0 = %.3f in)" % x_notes)
    low = ax.xaxis.label.get_window_extent(r).y0 / fig.dpi
    notes = [
        [("def test_* definitions at each of the %d first-parent commits (%s to %s);"
          % (len(commits), commits[0]["sha"], commits[-1]["sha"]), "body")],
        [("governance = %s. Pytest cases: %d at %s, %d at 569a0af."
          % (GOV_FILE, CASES[PIN], PIN, CASES["569a0af"]), "body")],
        None,
        [("Software tests only (SV + RR); no hardware built.", "honest")],
    ]
    for ln in notes:
        if ln is not None and x_notes + C.line_width(fig, ln) > W - 0.05:
            raise ValueError("note too wide: %r" % (ln,))
    cap_top = low - 0.08
    C.text_block(ov, x_notes, cap_top, notes)
    bottom = cap_top - C.block_height(notes) - C.DESC * 7 * C.PT
    return fig, bottom


def build():
    d = compute()
    fig, bottom = C.fit_height(lambda h: draw(d, h), 3.0)
    C.save(fig, STEM)
    commits = d["commits"]
    return {
        "stem": STEM,
        "width": "text",
        "bottom_clearance_in": round(bottom, 3),
        "sources": [repo_rel("builds/<build>/tests/test_*.py"), repo_rel(GOV_FILE),
                    "robotics-builds first-parent history ad13e26..%s" % PIN],
        "values": {
            "commits": [{"sha": c["sha"], "committer_time_utc_minus_5": c["time"],
                         "def_test_total": c["total"], "per_suite": c["per"],
                         "closes_round": c["round"]} for c in commits],
            "suite_arrival_commit": d["arrival"],
            "round_closing_commits": {"R%d" % k: v for k, v in sorted(d["rounds"].items())},
            "j1j2_fix": {"merge": J1J2_MERGE, "fix_commit": J1J2_FIX,
                         "merge_time": d["j1j2"]["time"]},
            "collected_cases_cited": CASES,
            "collected_cases_sources": CASES_SOURCES,
        },
        "method": ("git log --first-parent --reverse from %s; per commit, git ls-tree -r and "
                   "git cat-file -p of every test_*.py blob; regex ^\\s*(?:async\\s+)?def test_ "
                   "(re.M); suites by path; round markers from commit subjects matching "
                   "'(close|lock) all (R|Round )<n>' (case-insensitive). Collected-case counts "
                   "cited, not rerun."
                   % PIN),
    }


if __name__ == "__main__":
    build()
