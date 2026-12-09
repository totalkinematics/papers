"""fig10: blind-review trajectory of the tk1 CAD slice over review rounds R1 to R12.

Reads only the frozen council table in figures/data/ (36 rows: repo tk1, slice cad-spec, rounds 1-12, three
seats per round). Set at 4.6 in text measure with (a)/(b) panel labels, line-tied seat labels, direct bar
labels (no legend box), and pre-blended opaque tints (zero vector alpha).
"""

from __future__ import annotations

import csv
import gc

import matplotlib.pyplot as plt
from matplotlib.transforms import ScaledTranslation

import _common as C
from _common import tk

STEM = "fig10_review_trajectory"
W, H = 4.6, 3.35
ROUNDS = list(range(1, 13))
SEATS = [  # (seat, seat_model suffix in the table, marker, marker size pt, line style, x dodge, zorder)
    ("A", "claude-opus-5-5", "o", 3.6, "-", 0.0, 6),
    ("B", "gemini-4-neon", "^", 4.1, (0, tk.TK_DASHES["green"]), -0.15, 4),
    ("C", "gemini-4-carbon", "s", 3.2, (0, tk.TK_DASHES["vermilion"]), 0.15, 5),
]
SEAT_OF = {model: seat for seat, model, *_ in SEATS}
PASS_SCORE = 10
MAJOR_TINT = C.blend_white(C.VERMILION, 0.45)  # opaque pre-blended tint (zero vector alpha)


def load():
    path = C.DATA / "council_tk1_cad-spec_r01-r12.tsv"
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert len(rows) == 36, len(rows)
    rec, sha = {}, {}
    for r in rows:
        assert r["repo"] == "tk1" and r["slice"] == "cad-spec", r
        assert r["verdict"] == "NEEDS_WORK", r
        n = int(r["round"])
        seat = SEAT_OF[r["seat_model"].split("/")[-1]]
        assert (n, seat) not in rec
        rec[(n, seat)] = {k: int(r[k]) for k in ("score", "critical", "major", "minor", "improvement")}
        assert sha.setdefault(n, r["sha"]) == r["sha"]
    assert sorted(rec) == [(n, s) for n in ROUNDS for s in "ABC"]
    return path, rec, sha


def main() -> None:
    C.setup()
    path, rec, sha = load()
    score = {s: [rec[(n, s)]["score"] for n in ROUNDS] for s in "ABC"}
    crit = [sum(rec[(n, s)]["critical"] for s in "ABC") for n in ROUNDS]
    major = [sum(rec[(n, s)]["major"] for s in "ABC") for n in ROUNDS]
    top = max(max(v) for v in score.values())
    lo_a = min(score["A"])
    dips = [n for n, v in zip(ROUNDS, score["A"]) if v == lo_a]
    same = [n for n in ROUNDS if score["A"][n - 1] == score["B"][n - 1] == score["C"][n - 1]]
    late_crit = [(n, s) for n in ROUNDS if n > 4 for s in "ABC" if rec[(n, s)]["critical"]]
    assert top < PASS_SCORE and lo_a == 3 and dips == [2, 6, 7], (top, lo_a, dips)
    assert same == [11, 12] and score["A"][10] == score["A"][11] == 8, same
    assert late_crit == [(6, "A")] and crit[5] == 1, late_crit

    # ------------------------------------------------------------------ layout (4.6 in measure)
    fig = plt.figure(figsize=(W, H), layout="none")
    l, r = 0.50, 4.50
    t_top, t_bot = 3.20, 1.54
    b_top, b_bot = 1.38, 0.44
    x0, x1 = 0.35, 12.65
    axs = fig.add_axes([l / W, t_bot / H, (r - l) / W, (t_top - t_bot) / H])
    axf = fig.add_axes([l / W, b_bot / H, (r - l) / W, (b_top - b_bot) / H])
    fs = C.FS["tick"]
    lw_lead = C.LW["leader"]
    printed = []

    # ---------------------------------------------------------------- (a) scores
    axs.set_xlim(x0, x1)
    axs.set_ylim(0.5, 11.4)
    axs.grid(False)
    axs.patch.set_visible(False)
    axs.spines["bottom"].set_visible(False)
    axs.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
    axs.set_yticks([2, 4, 6, 8, 10])
    axs.spines["left"].set_bounds(2, 10)
    axs.set_ylabel("Score (out of 10)")
    for y in (4, 6, 8):
        axs.plot([x0, x1], [y, y], color=C.GRID, lw=C.LW["grid"], ls=(0, tk.GRID_DASH), zorder=0)
    axs.plot([x0, x1], [PASS_SCORE, PASS_SCORE], color=C.GREEN, lw=0.9, ls=(0, tk.TK_DASHES["green"]), zorder=1)
    pass_txt = "Pass threshold (10/10 all seats; max achieved: 9)"
    axs.text(1.4, PASS_SCORE + 0.55, pass_txt, ha="left", va="center", fontsize=fs, color=C.INK)
    printed.append({"text": pass_txt, "values": {"pass_score": PASS_SCORE, "highest_score": top,
                                                 "reviews": 36, "verdicts_needs_work": 36},
                    "provenance": "reviewer-gate",
                    "anchor": "frozen council table: highest score 9, all 36 verdicts NEEDS_WORK"})

    seat_lines = []
    for seat, _model, mk, ms, ls, dx, z in SEATS:
        ln, = axs.plot([n + dx for n in ROUNDS], score[seat], color=C.INK, lw=C.LW["data"], ls=ls, marker=mk, ms=ms,
                       mfc=C.INK, mec=C.PAPER_WHITE, mew=0.6, zorder=z, clip_on=False, gid=f"Seat {seat} line")
        seat_lines.append(ln)

    # Direct line labels where the three seats separate (replaces 3-entry legend — M7)
    leaders_a = []
    for text, xy, xytext, ha in (
        ("Seat C", (3.15, 8.0), (2.7, 9.25), "center"),
        ("Seat B", (3.85, 5.0), (4.45, 3.75), "left"),
        ("Seat A", (7.38, 4.9), (8.45, 4.9), "left"),
    ):
        axs.plot([xy[0]], [xy[1]], ls="none", marker="o", ms=C.LW["dot"], mfc=C.INK, mec="none", mew=0.0,
                 zorder=8, clip_on=False)
        ann = axs.annotate(
            text, xy=xy, xytext=xytext, ha=ha, va="center", fontsize=fs, color=C.INK,
            arrowprops=dict(arrowstyle="-", color=C.SLATEDEEP, lw=C.LW["leader"], shrinkA=2.0, shrinkB=2.0),
            annotation_clip=False,
        )
        leaders_a.append(ann)

    def bracket(ax, xs, y_bar, y_tick):
        ax.plot([min(xs), max(xs)], [y_bar, y_bar], color=C.SLATEDEEP, lw=lw_lead, ls="-", zorder=2)
        for x in xs:
            ax.plot([x, x], [y_bar, y_tick], color=C.SLATEDEEP, lw=lw_lead, ls="-", zorder=2)

    bracket(axs, dips, 2.25, 2.66)
    dip_txt = "Seat A: 3 in R2, R6, R7"
    axs.text((dips[0] + dips[-1]) / 2, 1.50, dip_txt, ha="center", va="center", fontsize=fs, color=C.INK)
    printed.append({"text": dip_txt, "values": {f"R{n}": lo_a for n in dips}, "provenance": "reviewer-gate",
                    "anchor": "frozen council table, seat A rows of rounds 2, 6, 7"})

    bracket(axs, same, 7.25, 7.60)
    same_txt = "R11, R12: 8/8/8"
    axs.text((same[0] + same[1]) / 2, 6.55, same_txt, ha="center", va="center", fontsize=fs, color=C.INK)
    printed.append({"text": same_txt, "values": {f"R{n}": {s: score[s][n - 1] for s in "ABC"} for n in same},
                    "commits": {f"R{n}": sha[n] for n in same}, "provenance": "reviewer-gate",
                    "anchor": "frozen council table, rounds 11 and 12"})

    # ---------------------------------------------------------------- (b) findings
    axf.set_xlim(x0, x1)
    axf.set_ylim(0, 13.4)
    axf.grid(False)
    axf.patch.set_visible(False)
    axf.set_yticks([0, 4, 8, 12])
    axf.spines["left"].set_bounds(0, 12)
    for y in (4, 8, 12):
        axf.plot([x0, x1], [y, y], color=C.GRID, lw=C.LW["grid"], ls=(0, tk.GRID_DASH), zorder=0)
    axf.set_xticks(ROUNDS)
    axf.set_xticklabels([f"R{n}" for n in ROUNDS])
    axf.set_ylabel("Findings (count)")
    axf.set_xlabel("CAD verification round", labelpad=2.0)
    bw = 0.54
    bar_patches = []
    bar_by_round = {}
    for n, c, m in zip(ROUNDS, crit, major):
        if c:
            p_c = axf.bar(n, c, width=bw, color=C.VERMILION, edgecolor=C.PAPER_WHITE, lw=0.5, zorder=2)[0]
            p_c.set_gid(f"R{n} critical bar")
            bar_patches.append(p_c)
            bar_by_round[(n, "crit")] = p_c
        if m:
            p_m = axf.bar(n, m, width=bw, bottom=c, color=MAJOR_TINT, edgecolor=C.PAPER_WHITE, lw=0.5, zorder=2)[0]
            p_m.set_gid(f"R{n} major bar")
            bar_patches.append(p_m)
            bar_by_round[(n, "major")] = p_m

    # Direct bar labels in clear white space:
    # - 'Critical' anchors at R4 right edge (x = 4.27) and rises to x = 4.65 (strictly left of R5's x = 4.73 — D003!)
    ann_maj = axf.annotate("Major (sum of 3 seats)", xy=(2 + bw / 2, crit[1] + major[1] * 0.65), xytext=(3.8, 10.6),
                           ha="left", va="center", fontsize=fs, color=C.SLATEDEEP,
                           arrowprops=dict(arrowstyle="-", color=C.SLATEDEEP, lw=C.LW["leader"], shrinkA=2.0, shrinkB=1.5))
    ann_crit = axf.annotate("Critical", xy=(4 + bw / 2, crit[3] * 0.65), xytext=(4.62, 7.6),
                            ha="left", va="center", fontsize=fs, color=C.INK,
                            arrowprops=dict(arrowstyle="-", color=C.SLATEDEEP, lw=C.LW["leader"], shrinkA=2.0, shrinkB=1.5))

    r6 = late_crit[0][0]
    ann_txt = f"1 critical in R{r6} (Seat {late_crit[0][1]})"
    ann_r6 = C.leader_label(axf, ann_txt, (r6, crit[r6 - 1]), 60, 22, side="left", frac=0.5, color=C.INK, size=fs, gap_pt=1.5)
    printed.append({"text": ann_txt, "values": {"round": r6, "seat": late_crit[0][1], "critical": 1},
                    "provenance": "reviewer-gate",
                    "anchor": "frozen council table, round 6 seat A row (critical 1)"})
    printed.append({"text": "tick labels: score 2-10; findings 0-12; rounds R1-R12",
                    "provenance": "axis", "anchor": "axis ticks"})

    # Bold lowercase (a) / (b) panel letters (F027)
    letters = []
    for ax, s in ((axs, "a"), (axf, "b")):
        tr = ax.transAxes + ScaledTranslation(4 / 72, -2 / 72, fig.dpi_scale_trans)
        letters.append(ax.text(0.0, 1.0, s, transform=tr, ha="left", va="top", fontsize=C.FS["panel"],
                               fontweight="bold", color=C.INK))

    fig.align_ylabels([axs, axf])
    # Geometric self-check: zero leader collisions with any text box or bar patch (D003!)
    skip_map = {
        id(ann_maj): [id(bar_by_round[(2, "major")]), id(bar_by_round[(2, "crit")])],
        id(ann_crit): [id(bar_by_round[(4, "crit")]), id(bar_by_round[(4, "major")])],
        id(ann_r6): [id(bar_by_round[(6, "crit")])],
    }
    lprobs = C.leader_clearance_problems(fig, leaders_a + [ann_maj, ann_crit, ann_r6],
                                         patches=bar_patches, pad_text_pt=1.5, pad_patch_pt=1.2,
                                         skip_patch_map=skip_map)
    if lprobs:
        raise C.FigureAuditError("; ".join(lprobs))

    # Knock out muted grid lines behind all direct labels and panel letters (Opus M006)
    fig.canvas.draw()
    C.knockout(leaders_a + [ann_maj, ann_crit, ann_r6] + letters, pad_pt=1.2)

    paths = C.save(fig, STEM, dpi=300)
    plotted = [{"round": n, "commit": sha[n],
                "score": {s: score[s][n - 1] for s in "ABC"},
                "critical": {s: rec[(n, s)]["critical"] for s in "ABC"},
                "major": {s: rec[(n, s)]["major"] for s in "ABC"},
                "minor": {s: rec[(n, s)]["minor"] for s in "ABC"},
                "critical_sum": crit[n - 1], "major_sum": major[n - 1]} for n in ROUNDS]
    src = [
        C.paper_source(path, "frozen input: 36 rows, one per seat per round"),
        C.paper_source(C.DATA / "robot_facts_744e8cc.json", "freeze record (source hash, filter, row counts)"),
        C.paper_source(C.PAPER / "sections" / "12_appendix.tex", "fig10 caption and text"),
        C.paper_source(C.PAPER / "sections" / "10_limitations_and_hardware_honesty.tex", "R12 8/8/8, no unanimous pass"),
    ]
    side = C.base_sidecar(
        STEM, "data figure: per-seat score lines and stacked finding counts (4.6 in, zero vector alpha)", W, H, 300,
        "fig10_review_trajectory.py", src, printed,
        notes=[
            "Set at 4.6 in text measure with (a)/(b) panel letters, line-tied seat key, direct bar labels on R2, "
            "and pre-blended opaque tint for major bars (zero vector alpha, F015/F027/F028).",
            "Single critical finding after R4 occurred in R6 (Seat A, commit 749d0c8); R5 and R7-R12 have zero.",
        ])
    side["plotted_data"] = plotted
    C.write_sidecar(STEM, side)
    print("wrote", [C.rel(p) for p in paths])
    plt.close(fig)
    gc.collect()


if __name__ == "__main__":
    main()
