"""Figure 9: independent audit score trajectory for the two P08 code branches (T3).

Reads figures/data/council_scores_p08.json (written by extract_council_scores.py)
and plots, per code branch, the 0-10 score of each anonymized reviewer seat (A, B, C)
per round alongside a finding-count strip (critical and major counts summed over seats,
not deduplicated) through the paper's pinned commits 96587d73 (Round 21) and
7197f8e3 (Round 10). Post-freeze rounds present in council_scores_p08.json (Rounds
22-24 on KineBench/iOS and Round 11 at ae0c131 on skills/MCP) are documented
explicitly in Appendix G.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import math

import _p08_common as C

C.setup_style()
import numpy as np  # noqa: E402
from matplotlib.ticker import FixedLocator, MultipleLocator, NullFormatter  # noqa: E402
from matplotlib.transforms import offset_copy  # noqa: E402

tk = C.tk
STEM = "fig_review_council_score_trajectory"

SEATS = ("A", "B", "C")
SEAT_STYLE = {   # caption: A circles solid, B squares dashed, C triangles dotted
    "A": dict(colour=C.COBALT, ls=tk.linestyle_for("cobalt"), marker="o", ms=4.2),
    "B": dict(colour=C.VERMILION, ls=tk.linestyle_for("vermilion"), marker="s", ms=3.7),
    "C": dict(colour=C.GREEN, ls=tk.linestyle_for("green"), marker="^", ms=4.4),
}
BRANCHES = {
    "kinebench": dict(last_sha="96587d73"),
    "skills": dict(last_sha="7197f8e3"),
}


def load(kb_through, skills_through):
    d = C.load_json("council_scores_p08.json")
    through = {"kinebench": kb_through, "skills": skills_through}
    table = defaultdict(dict)
    for r in d["rows"]:
        if r["round"] <= through[r["lane"]]:
            table[(r["lane"], r["round"])][r["seat"]] = r
    for branch, n in through.items():
        for rd in range(1, n + 1):
            missing = set(SEATS) - set(table[(branch, rd)])
            if missing:
                raise SystemExit("%s round %d lacks seats %s" % (branch, rd, sorted(missing)))
    return d, table


def check_against_paper(table):
    """Every number Appendix G prints, re-derived from council_scores_p08.json."""
    kb = [table[("kinebench", r)][s] for r in range(1, 22) for s in SEATS]
    sk = [table[("skills", r)][s] for r in range(1, 11) for s in SEATS]
    assert (min(x["score"] for x in kb), max(x["score"] for x in kb)) == (7, 10)
    assert sum(x["critical"] for x in kb) == 0
    passes = sorted((x["round"], x["seat"]) for x in kb if x["verdict"] == "PASS_10")
    assert passes == [(7, "C"), (8, "B")], passes
    assert [table[("kinebench", r)][s]["score"] for r in (18, 19) for s in SEATS] == [9] * 6
    assert [table[("kinebench", 20)][s]["score"] for s in SEATS] == [8, 9, 9]
    assert [table[("kinebench", 21)][s]["score"] for s in SEATS] == [9, 8, 8]
    assert sum(table[("kinebench", 21)][s]["major"] for s in SEATS) == 3
    assert table[("kinebench", 21)]["A"]["sha"] == "96587d7"
    assert (min(x["score"] for x in sk), max(x["score"] for x in sk)) == (3, 8)
    assert sorted({x["round"] for x in sk if x["critical"] > 0}) == [1, 2, 7, 8, 9]
    assert [table[("skills", 9)][s]["score"] for s in SEATS] == [4, 8, 7]
    assert table[("skills", 9)]["A"]["critical"] == 2
    assert [table[("skills", 10)][s]["score"] for s in SEATS] == [7, 7, 7]
    assert sum(table[("skills", 10)][s]["major"] for s in SEATS) == 8
    assert table[("skills", 10)]["A"]["sha"] == "7197f8e"
    assert all(x["verdict"] == "NEEDS_WORK" for x in sk)


def style_axes(ax):
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(C.LW["axis"])
        ax.spines[side].set_color(C.SLATEDEEP)
    ax.set_axisbelow(True)


def _point_to_segment_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def branch_panel(cv, table, branch, n, letter, top_pt, cfg, geom, show_xlabel):
    W, H = cv.W, cv.H
    left, right = geom["left"], geom["right"]
    score_h, strip_h, gap = geom["score_h"], geom["strip_h"], geom["gap"]
    xmax = n + cfg["label_room"]
    axw = W - left - right

    # Bold lowercase panel letter only (rubric:201 — no chart titles).
    cv.panel(4.0, top_pt - 10.0, letter)

    s_top = top_pt - geom["top_pad"]
    ax = cv.fig.add_axes([left / W, (s_top - score_h) / H, axw / W, score_h / H])
    st = cv.fig.add_axes([left / W, (s_top - score_h - gap - strip_h) / H, axw / W, strip_h / H],
                         sharex=ax)
    for a in (ax, st):
        style_axes(a)
        a.set_facecolor("none")
    ax.set_xlim(0.4, xmax)
    ax.set_ylim(-0.5, 11.9)
    pt_per_round = axw / (xmax - 0.4)
    dodge = 5.2 / pt_per_round
    offs = {"A": -dodge, "B": 0.0, "C": +dodge}

    ax.yaxis.set_major_locator(FixedLocator([0, 2, 4, 6, 8, 10]))
    ax.yaxis.set_minor_locator(FixedLocator([1, 3, 5, 7, 9]))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.grid(True, which="both", axis="y")
    ax.tick_params(axis="y", which="minor", length=0)
    ax.tick_params(axis="x", which="both", length=0, labelbottom=False)
    ax.spines["bottom"].set_visible(False)
    ax.set_ylabel("audit score (0\u201310)", fontsize=C.LABEL, labelpad=4.0)
    ax.yaxis.set_label_coords(-32.0 / axw, 0.50)

    rounds = np.arange(1, n + 1)
    ends = {}
    for seat in SEATS:
        sty = SEAT_STYLE[seat]
        y = np.array([table[(branch, r)][seat]["score"] for r in rounds], float)
        x = rounds + offs[seat]
        ax.plot(x, y, color=sty["colour"], ls=sty["ls"], lw=1.1, marker=sty["marker"],
                ms=sty["ms"], mfc=sty["colour"], mec=C.PAPER, mew=0.5, zorder=5 + SEATS.index(seat),
                clip_on=False, solid_capstyle="butt")
        ends[seat] = (float(x[-1]), float(y[-1]))
        for r, xv, yv in zip(rounds, x, y):
            if table[(branch, r)][seat]["verdict"] == "PASS_10":
                tr = offset_copy(ax.transData, fig=cv.fig, x=0.0, y=8.5, units="points")
                ax.plot([xv], [yv], marker="*", ms=7.6, color=C.INK, mec=C.INK, mew=0.3,
                        transform=tr, clip_on=False, zorder=9, ls="none")
    passes = [(r, s) for r in rounds for s in SEATS if table[(branch, r)][s]["verdict"] == "PASS_10"]
    if passes:
        r_last, s_last = max(passes)
        tr = offset_copy(ax.transData, fig=cv.fig, x=7.0, y=8.5 - 2.5, units="points")
        ax.text(r_last + offs[s_last], 10, "PASS_10", transform=tr, fontsize=C.TICK, color=C.INK,
                family=C.MONO, ha="left", va="baseline", zorder=9)

    # Direct seat labels on the right with collision-free routed leaders (closes Opus D004).
    # Vertical order: A (top), C (middle, rightmost marker so its short horizontal leader crosses nothing),
    # B (bottom, exits downward-right clear below C's marker).
    cv.fig.canvas.draw()
    px2pt = 72.0 / cv.fig.dpi
    end_pt = {s: tuple(float(v) * px2pt for v in ax.transData.transform(ends[s])) for s in SEATS}
    x_rightmost = max(end_pt[s][0] for s in SEATS)
    x_lab_pt = x_rightmost + 14.0

    # Place Seat C on its own y, Seat A >= 11 pt above C (or at its own y if already higher),
    # Seat B >= 11 pt below C so B's angled leader passes strictly underneath C's marker.
    yc_pt = end_pt["C"][1]
    ya_pt = max(end_pt["A"][1] + 5.5, yc_pt + 11.5)
    yb_pt = min(end_pt["B"][1] - 11.5, yc_pt - 11.5)
    label_y = {"A": ya_pt, "C": yc_pt, "B": yb_pt}

    # Draw leaders on the figure canvas in points (zorder=2 beneath markers; gap 4.0 pt from own marker center).
    shrink = 4.2
    for seat in ("A", "C", "B"):
        mx, my = end_pt[seat]
        ly = label_y[seat]
        lx = x_lab_pt - 2.0
        if seat == "C":
            # Horizontal from C's right edge straight to label
            p0 = (mx + shrink, my)
            pts = [p0, (lx, ly)]
        elif seat == "A":
            # Exit upward-right at ~55 deg above B and C, then horizontal to label
            dy = ly - my
            dx_diag = max(3.5, abs(dy) * 0.72)
            ex = min(mx + dx_diag, lx - 3.0)
            ux, uy = ex - mx, ly - my
            norm = math.hypot(ux, uy)
            p0 = (mx + shrink * ux / norm, my + shrink * uy / norm)
            pts = [p0, (ex, ly), (lx, ly)]
        else:  # seat == "B"
            # Exit downward-right below C's marker, then horizontal to label
            dy = ly - my
            dx_diag = max(4.0, abs(dy) * 0.65)
            ex = min(mx + dx_diag, lx - 3.0)
            ux, uy = ex - mx, ly - my
            norm = math.hypot(ux, uy)
            p0 = (mx + shrink * ux / norm, my + shrink * uy / norm)
            pts = [p0, (ex, ly), (lx, ly)]
        # Strict programmatic clearance check: leader must stay >= 4.2 pt away from EVERY other seat's marker!
        for other in SEATS:
            if other == seat:
                continue
            ox, oy = end_pt[other]
            for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
                d = _point_to_segment_dist(ox, oy, x1, y1, x2, y2)
                assert d >= 4.2, (
                    f"{branch} leader for Seat {seat} comes within {d:.2f} pt of Seat {other} marker"
                )
        cv.line(pts, color=C.SLATEDEEP, lw=C.LW["leader"], z=2)
        cv.text(x_lab_pt, ly - 2.4, "Seat %s" % seat, size=C.LABEL, color=C.INK, ha="left", va="baseline", z=12)

    # Finding strip with direct labels (no top 2-series legend box; closes m015).
    crit = np.array([sum(table[(branch, r)][s]["critical"] for s in SEATS) for r in rounds])
    major = np.array([sum(table[(branch, r)][s]["major"] for s in SEATS) for r in rounds])
    st.set_ylim(0, 14.0)
    st.yaxis.set_major_locator(FixedLocator([0, 6, 12]))
    st.grid(True, which="major", axis="y")
    bw = 4.6 / pt_per_round
    hit = crit > 0
    st.bar(rounds[hit] - 0.5 * bw - 0.4 / pt_per_round, crit[hit], width=bw, color=C.mix(C.VERMILION, 0.10),
           edgecolor=C.VERMILION, linewidth=0.6, hatch="//////", hatchcolor=C.VERMILION, zorder=3)
    st.bar(rounds + 0.5 * bw + 0.4 / pt_per_round, major, width=bw, color=C.mix(C.SLATE, 0.55),
           edgecolor="none", linewidth=0.0, zorder=3)
    for r, c in zip(rounds, crit):
        if c > 0:
            # >= 3.0 pt clearance above bar top + pure white knockout so count never crosses gridline (m015)
            tr = offset_copy(st.transData, fig=cv.fig, x=0.0, y=3.0, units="points")
            st.text(r - 0.5 * bw - 0.4 / pt_per_round, c, "%d" % c, transform=tr, fontsize=C.TICK,
                    color=C.INK, ha="center", va="bottom", zorder=7,
                    bbox=dict(boxstyle="square,pad=0.08", fc=C.PAPER, ec="none"))

    # Direct series labels inside finding strips (rubric:199)
    if crit.sum() == 0:
        st.text(n + dodge, 12.6, "0 critical; grey bars = major findings", fontsize=C.TICK,
                color=C.SLATEDEEP, ha="right", va="top", zorder=7,
                bbox=dict(boxstyle="square,pad=0.10", fc=C.PAPER, ec="none"))
    else:
        st.text(n + dodge, 12.8, "hatched = critical; grey = major findings", fontsize=C.TICK,
                color=C.SLATEDEEP, ha="right", va="top", zorder=7,
                bbox=dict(boxstyle="square,pad=0.10", fc=C.PAPER, ec="none"))

    st.set_ylabel("findings\n(count)", fontsize=C.LABEL, labelpad=2.0, multialignment="center")
    st.yaxis.set_label_coords(-32.0 / axw, 0.5)
    st.xaxis.set_major_locator(MultipleLocator(1))
    st.set_xticks(rounds)
    st.set_xticklabels([str(r) for r in rounds])
    st.tick_params(axis="x", length=2.0)
    # Pinned commit SHA directly beneath final tick; proper quantity (unit) x-axis label on lower panel (m015).
    st.annotate(cfg["last_sha"], xy=(n, 0), xycoords=("data", "axes fraction"), xytext=(0, -12.5),
                textcoords="offset points", ha="center", va="top", fontsize=C.TICK, family=C.MONO,
                color=C.INK, annotation_clip=False)
    if show_xlabel:
        st.set_xlabel("audit round (index)", fontsize=C.LABEL, labelpad=6.0)
    return ax, st


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--kb-through", type=int, default=21)
    ap.add_argument("--skills-through", type=int, default=10)
    args = ap.parse_args()
    data, table = load(args.kb_through, args.skills_through)
    if (args.kb_through, args.skills_through) == (21, 10):
        check_against_paper(table)

    geom = dict(left=54.0, right=4.0, top_pad=10.0, score_h=76.0, strip_h=42.0, gap=8.0,
                panel_h=156.0)
    header_h = 4.0
    footer_h = 22.0
    H_pt = header_h + 2 * geom["panel_h"] + footer_h
    cv = C.Canvas("wide", H_pt / 72.0)

    panels = [("kinebench", args.kb_through, "a", False), ("skills", args.skills_through, "b", True)]
    top = cv.H - header_h
    for branch, n, letter, show_xl in panels:
        cfg = dict(BRANCHES[branch])
        cfg["label_room"] = 2.6 if n > 12 else 1.4
        branch_panel(cv, table, branch, n, letter, top, cfg, geom, show_xlabel=show_xl)
        top -= geom["panel_h"]

    C.save(cv.fig, STEM)
    write_provenance(cv, data, table, args)
    print("wrote %s.pdf/.png  (%.2f x %.2f in)" % (STEM, cv.W / 72.0, cv.H / 72.0))


def write_provenance(cv, data, table, args):
    kb_n, sk_n = args.kb_through, args.skills_through
    later = sorted({(r["lane"], r["round"], r["sha"]) for r in data["rows"]
                    if r["round"] > {"kinebench": kb_n, "skills": sk_n}[r["lane"]]})
    later_txt = "; ".join(
        "%s Round %d at %s: seats %s" % (branch, rd, sha, ", ".join(
            "%s %d" % (r["seat"], r["score"]) for r in data["rows"]
            if (r["lane"], r["round"]) == (branch, rd)))
        for branch, rd, sha in later)

    def scores(branch, rd):
        return ", ".join(str(table[(branch, rd)][s]["score"]) for s in SEATS)

    kb = [table[("kinebench", r)][s] for r in range(1, kb_n + 1) for s in SEATS]
    sk = [table[("skills", r)][s] for r in range(1, sk_n + 1) for s in SEATS]
    C.write_provenance(STEM, {
        "figure": STEM,
        "tex": "sections/06_appendix.tex (figure*, \\tkwidegraphic)",
        "size_in": [round(cv.W / 72.0, 2), round(cv.H / 72.0, 2)],
        "tier": "T3 (independent audit provenance; not system capability measurements)",
        "badges": [],
        "command": "python3 -B make_fig_review_council_score_trajectory.py --kb-through %d --skills-through %d"
                   % (kb_n, sk_n),
        "sources": [
            {"path": "figures/data/council_scores_p08.json",
             "made_by": "extract_council_scores.py --tsv <council_scores.tsv>",
             "source": data["source"], "source_sha256": data["source_sha256"],
             "source_bytes": data["source_bytes"], "rows_kept": data["rows_kept"],
             "rows_skipped_malformed": data["rows_skipped_malformed"], "seat_rule": data["seat_rule"]},
        ],
        "printed_values": [
            {"text": "panel a: KineBench/iOS branch, Rounds 1-%d through 96587d73" % kb_n,
             "source": "council_scores_p08.json lane kinebench, rounds <= %d; Round %d reviewed sha %s"
                       % (kb_n, kb_n, table[("kinebench", kb_n)]["A"]["sha"])},
            {"text": "panel a scores span %d-%d; %d critical findings; PASS_10 at Round 7 seat C and Round 8 seat B"
                     % (min(x["score"] for x in kb), max(x["score"] for x in kb),
                        sum(x["critical"] for x in kb)),
             "source": "council_scores_p08.json"},
            {"text": "Round 20 (a48b3d02): %s; Round 21 (96587d73): %s (3 majors)"
                     % (scores("kinebench", 20), scores("kinebench", 21)),
             "source": "council_scores_p08.json"},
            {"text": "panel b: Skills/MCP branch, Rounds 1-%d through 7197f8e3" % sk_n,
             "source": "council_scores_p08.json lane skills, rounds <= %d; Round %d reviewed sha %s"
                       % (sk_n, sk_n, table[("skills", sk_n)]["A"]["sha"])},
            {"text": "panel b scores span %d-%d; critical findings in Rounds %s; Round 9 (edfd7ab4): %s; Round 10 (7197f8e3): %s (8 majors)"
                     % (min(x["score"] for x in sk), max(x["score"] for x in sk),
                        ", ".join(str(r) for r in sorted({x["round"] for x in sk if x["critical"] > 0})),
                        scores("skills", 9), scores("skills", 10)),
             "source": "council_scores_p08.json"},
        ],
        "post_freeze_rounds_in_ledger": later_txt,
        "simplifications": [
            "Critical and major counts are summed over seats A-C per round and not deduplicated.",
            "Markers are offset horizontally within a round so equal scores remain distinct.",
            "Post-freeze ledger rounds (KineBench R22-R24 and Skills R11 at ae0c131) are documented in Appendix G.",
        ],
        "discrepancies_with_tex": [],
    })


if __name__ == "__main__":
    main()
