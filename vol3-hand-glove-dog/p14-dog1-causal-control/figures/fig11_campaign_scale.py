"""Figure 11: log-scale coverage comparison of committed suites vs one-shot probes.

Every row is parsed verbatim from Table T4 of sections/06_adversarial_verification.tex
and written to figures/data/fig07_ledger.csv. Unlike Table T4 (which lists all 14
campaigns with Round, Provenance, Scale, and Outcome), this compact text-width
figure focuses strictly on the quantitative log-scale coverage gap across the three
homogeneous unit classes: (a) execution steps, (b) randomized seeds (splitting R30
pre-fix vs post-fix), and (c) wire frames. No table columns, no Panel d, no legend
box, and no italic footer.
"""

from __future__ import annotations

import csv
import math
import re

from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedFormatter, FixedLocator, NullFormatter

import _p14common as pc

tk = pc.setup()
C, INK, SLATEDEEP, SLATE = pc.C, pc.INK, pc.SLATEDEEP, pc.SLATE
PAPER, TINT, HAIR, GRID = pc.PAPER, pc.TINT, pc.HAIR, pc.GRID
GREEN, MAUVE = C["green"], C["mauve"]
STEM = "fig11_campaign_scale"

EXPECTED = [
    ("Pinned", "Causal-ack property fuzzer", "T"),
    ("Pinned", "Co-simulation guard matrix", "T"),
    ("Pinned", "C++/Python codec differential", "T"),
    ("R32", "Seeded causal fuzz (1,000+600)", "R"),
    ("R32", "Partial-write annulment probe", "R"),
    ("R32", "All-split abort probe", "R"),
    ("R32", "UART byte-stream fuzzer", "R"),
    ("R32", "Closed-loop app+supervisor fuzz", "R"),
    ("R31", "Bridge wire-frame fuzz", "R"),
    ("R31", "SLIP resynchronization", "R"),
    ("R31", "CRC-16 single-bit flips", "R"),
    ("R30", "Long causal bridge campaign", "R"),
    ("R30", "Pre-sync TTL seed probe", "R"),
    ("R15", "App-vs-firmware float32 grid", "R"),
]

STEPS_ORDER = [
    "UART byte-stream fuzzer",
    "Long causal bridge campaign",
    "Causal-ack property fuzzer",
    "Closed-loop app+supervisor fuzz",
]
SEEDS_ORDER = [
    "Seeded causal fuzz (1,000+600)",
    "Pre-sync TTL seed probe",
]
FRAMES_ORDER = [
    "Bridge wire-frame fuzz",
    "SLIP resynchronization",
]
SHORT_NAME = {
    "UART byte-stream fuzzer": "UART byte-stream fuzzer",
    "Long causal bridge campaign": "Long causal bridge (R30)",
    "Causal-ack property fuzzer": "Causal-ack fuzzer (pinned)",
    "Closed-loop app+supervisor fuzz": "App+supervisor fuzz (R32)",
    "Seeded causal fuzz (1,000+600)": "Seeded causal fuzz (R32)",
    "Pre-sync TTL seed probe": "Pre-sync TTL probe (R30)",
    "Bridge wire-frame fuzz": "Bridge wire-frame fuzz (R31)",
    "SLIP resynchronization": "SLIP resynchronization (R31)",
}


def _num(s: str) -> str:
    return s if "." in s else pc.fmt_int(int(s))


def clean(raw: str) -> str:
    s = raw.replace("$^\\dagger$", "")
    s = re.sub(r"\\texttt\{([TR])\}", r"\1", s)
    s = re.sub(r"\\num\{([0-9.]+)\}", lambda m: _num(m.group(1)), s)
    s = s.replace("\\,", "\u2009").replace("$+$", "+").replace("$\\times$", "\u00d7")
    s = s.replace("$\\to$", "\u2192").replace("~", "\u00a0")
    if any(ch in s for ch in "\\${}"):
        raise SystemExit("unhandled LaTeX in T4 cell: %r" % raw)
    return s.strip()


def parse_t4():
    tex = (pc.SECTIONS_DIR / "06_adversarial_verification.tex").read_text(encoding="utf-8")
    i = tex.find("\\label{tab:T4_campaign_ledger}")
    j = tex.find("\\end{tabularx}", i)
    if j < 0:
        j = tex.find("\\end{tabular}", i)
    if i < 0 or j < 0:
        raise SystemExit("Table T4 not found in 06_adversarial_verification.tex")
    rows = []
    for line in tex[i:j].splitlines():
        line = line.strip()
        if not line.endswith("\\\\") or line.count("&") != 4:
            continue
        rnd, camp, prov, scale, outcome = (c.strip() for c in line[:-2].split("&"))
        if rnd == "Round":
            continue
        counts = [float(v) * (1e6 if m else 1.0)
                  for v, m in re.findall(r"\\num\{([0-9.]+)\}(\\,M)?", scale)]
        split = "$\\to$" in scale
        row = {
            "round": rnd, "campaign": clean(camp), "provenance": clean(prov),
            "scale_text": clean(scale), "outcome_text": clean(outcome),
            "bar_count": counts[0], "bar_count_after": counts[1] if split else None,
            "open_at_pin": "$^\\dagger$" in outcome, "split": split,
        }
        if split:
            (fb, nb), (fa, na) = [(int(a), int(b)) for a, b in
                                  re.findall(r"\\num\{(\d+)\}/\\num\{(\d+)\}", outcome)]
            if (nb, na) != (int(counts[0]), int(counts[1])):
                raise SystemExit("R30 split row: seed counts disagree")
            row.update(failing_before=fb, seeds_before=nb, failing_after=fa, seeds_after=na)
        row["defect"] = row["open_at_pin"] or (split and row["failing_before"] > 0)
        rows.append(row)
    got = [(r["round"], r["campaign"], r["provenance"]) for r in rows]
    if got != EXPECTED:
        raise SystemExit("Table T4 rows changed:\n  %s" % "\n  ".join(map(str, got)))
    return rows


def main():
    pc.require_in_tex(
        "UART byte-stream fuzzer",
        "\\num{2}/\\num{400} pre-fix and \\num{0}/\\num{800} post-fix",
        "isolating two R32 browser boundaries",
    )
    rows = parse_t4()
    by_name = {r["campaign"]: r for r in rows}
    defects = [r["campaign"] for r in rows if r["defect"]]
    if defects != ["Closed-loop app+supervisor fuzz", "Pre-sync TTL seed probe"]:
        raise SystemExit("defect rows differ from caption: %s" % defects)
    if (by_name["Bridge wire-frame fuzz"]["bar_count"] != 3763795
            or by_name["App-vs-firmware float32 grid"]["bar_count"] != 4.41e6
            or by_name["C++/Python codec differential"]["bar_count"] != 4):
        raise SystemExit("spot check against Table T4 failed")

    def count_str(v):
        return "%d" % v if float(v).is_integer() else repr(v)

    out = pc.DATA_DIR / "fig07_ledger.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["round", "campaign", "provenance", "scale_text", "bar_count", "bar_count_after",
                    "outcome_text", "defect", "open_at_pin"])
        for r in rows:
            w.writerow([r["round"], r["campaign"], r["provenance"], r["scale_text"],
                        count_str(r["bar_count"]),
                        "" if r["bar_count_after"] is None else count_str(r["bar_count_after"]),
                        r["outcome_text"], "yes" if r["defect"] else "no",
                        "yes" if r["open_at_pin"] else "no"])

    p_steps = [by_name[k] for k in STEPS_ORDER]
    p_seeds = [by_name[k] for k in SEEDS_ORDER]
    p_frames = [by_name[k] for k in FRAMES_ORDER]

    W = tk.TEXT_WIDTH_IN * 72.0        # 331.2 pt
    pitch, split_h = 13.0, 22.0
    sec_head, axis_h, sec_gap = 10.5, 21.0, 7.0
    top, bottom = 3.0, 3.0

    def rows_height(rlist):
        return sum(split_h if r["split"] else pitch for r in rlist)

    h_a = sec_head + rows_height(p_steps) + axis_h
    h_b = sec_head + rows_height(p_seeds) + axis_h
    h_c = sec_head + rows_height(p_frames) + axis_h
    H_pt = top + h_a + sec_gap + h_b + sec_gap + h_c + bottom
    H = round(H_pt / 72.0, 3)
    H_pt = H * 72.0

    fig, ax0 = tk.tk_figure("text", height=H)
    fig.set_layout_engine("none")
    ax0.remove()
    T, _, _ = pc.points_axes(fig)

    x_left = 4.0
    x_axis = 114.0
    bar_w_max = 122.0
    x_right = W - 4.0
    tri_gap, lab_gap = 12.0, 4.0
    bar_h, sub_h, sub_off = 6.4, 5.2, 5.0
    with_hatch = {"hatch": "//////", "hatchcolor": MAUVE, "hatch_linewidth": 0.5}
    sup = str.maketrans("0123456789", "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")

    def draw_panel(letter, axis_label, rlist, dmin, dmax, y_top):
        pc.label(T, x_left, y_top - sec_head / 2.0, letter, size=8.0, weight="bold", ha="left")
        yr = y_top - sec_head
        y_rows_top = yr
        placed = []
        for r in rlist:
            h = split_h if r["split"] else pitch
            if r["provenance"] == "T":
                fig.add_artist(Rectangle((2.0 / 72.0, (yr - h) / 72.0), (W - 4.0) / 72.0, h / 72.0,
                                         transform=fig.dpi_scale_trans, facecolor=TINT, edgecolor="none",
                                         zorder=-1))
            placed.append((r, yr - h / 2.0))
            yr -= h
        y_rows_bot = yr
        y_ax = y_rows_bot - 1.5
        span = dmax - dmin
        kdec = bar_w_max / span

        def X(v):
            return x_axis + kdec * (math.log10(v) - dmin)

        B = fig.add_axes((x_axis / W, y_ax / H_pt, bar_w_max / W, (y_rows_top - y_ax) / H_pt))
        B.patch.set_visible(False)
        B.set_xscale("log")
        B.set_xlim(10.0 ** dmin, 10.0 ** dmax)
        B.set_ylim(0.0, 1.0)
        B.grid(False)
        B.set_yticks([])
        B.xaxis.set_major_locator(FixedLocator([10.0 ** d for d in range(dmin, dmax + 1)]))
        B.xaxis.set_major_formatter(FixedFormatter(["10" + str(d).translate(sup) for d in range(dmin, dmax + 1)]))
        B.xaxis.set_minor_locator(FixedLocator([m * 10.0 ** d for d in range(dmin, dmax) for m in range(2, 10)]))
        B.xaxis.set_minor_formatter(NullFormatter())
        B.tick_params(axis="x", which="major", labelsize=7, length=2.5, pad=1.5)
        B.tick_params(axis="x", which="minor", length=1.5, width=0.45)
        pc.label(T, x_right, y_ax - 6.5, axis_label, size=7.0, color=SLATEDEEP, ha="right")

        for d in range(dmin + 1, dmax + 1):
            T.plot([x_axis + kdec * (d - dmin)] * 2, [y_ax, y_rows_top], color=GRID,
                   lw=tk.LINE_WIDTHS_PT["grid"], linestyle=(0, tk.GRID_DASH), zorder=1)

        for r, yc in placed:
            bg = TINT if r["provenance"] == "T" else PAPER
            knock = dict(boxstyle="square,pad=0.08", facecolor=bg, edgecolor="none")
            nm = SHORT_NAME[r["campaign"]]
            if pc.text_size_pt(fig, nm, 7.0)[0] > x_axis - x_left - 5.0:
                raise SystemExit("fig11: row label %r too wide for left slot" % nm)
            pc.label(T, x_axis - 5.0, yc, nm, ha="right",
                     weight="bold" if r["provenance"] == "T" else "normal")
            if not r["split"]:
                xe = X(r["bar_count"])
                val = pc.fmt_int(int(r["bar_count"]))
                if r["defect"]:
                    T.add_patch(Rectangle((x_axis, yc - bar_h / 2.0), xe - x_axis, bar_h, facecolor=PAPER,
                                          edgecolor=MAUVE, linewidth=0.7, zorder=3, **with_hatch))
                    pc.hollow_triangle(T, xe + 6.0, yc - 0.3, size=6.0, color=MAUVE, lw=0.9)
                    xl = xe + tri_gap
                    end_txt = "%s (%s, 2 open)" % (val, r["provenance"])
                else:
                    T.add_patch(Rectangle((x_axis, yc - bar_h / 2.0), xe - x_axis, bar_h, facecolor=GREEN,
                                          edgecolor="none", zorder=3))
                    xl = xe + lab_gap
                    end_txt = "%s (%s)" % (val, r["provenance"])
                if xl + pc.text_size_pt(fig, end_txt, 7.0)[0] > x_right:
                    raise SystemExit("fig11: end label %r overflows right margin" % end_txt)
                pc.label(T, xl, yc, end_txt, color=INK if r["defect"] else SLATEDEEP,
                         ha="left", weight="bold" if r["defect"] else "normal", bbox=knock)
            else:
                yb, ya = yc + sub_off, yc - sub_off
                xb, xa = X(r["seeds_before"]), X(r["seeds_after"])
                T.add_patch(Rectangle((x_axis, yb - sub_h / 2.0), xb - x_axis, sub_h, facecolor=PAPER,
                                      edgecolor=MAUVE, linewidth=0.7, zorder=3, **with_hatch))
                pc.hollow_triangle(T, xb + 6.0, yb - 0.3, size=6.0, color=MAUVE, lw=0.9)
                T.add_patch(Rectangle((x_axis, ya - sub_h / 2.0), xa - x_axis, sub_h, facecolor=GREEN,
                                      edgecolor="none", zorder=3))
                t_pre = "%d pre-fix (%d/%d fail)" % (r["seeds_before"], r["failing_before"], r["seeds_before"])
                t_post = "%d post-fix (0 fail)" % r["seeds_after"]
                pc.label(T, xb + tri_gap, yb, t_pre, color=INK, weight="bold", ha="left", bbox=knock)
                pc.label(T, xa + lab_gap, ya, t_post, color=SLATEDEEP, ha="left", bbox=knock)
        return y_top - (sec_head + rows_height(rlist) + axis_h)

    y = H_pt - top
    y = draw_panel("a", "Execution steps (log)", p_steps, 3, 6, y)
    y -= sec_gap
    fig.add_artist(Rectangle((2.0 / 72.0, (y + sec_gap / 2.0) / 72.0), (W - 4.0) / 72.0, 0.0,
                             transform=fig.dpi_scale_trans, facecolor="none", edgecolor=HAIR,
                             linewidth=0.5, zorder=1))
    y = draw_panel("b", "Randomized seeds (log)", p_seeds, 2, 4, y)
    y -= sec_gap
    fig.add_artist(Rectangle((2.0 / 72.0, (y + sec_gap / 2.0) / 72.0), (W - 4.0) / 72.0, 0.0,
                             transform=fig.dpi_scale_trans, facecolor="none", edgecolor=HAIR,
                             linewidth=0.5, zorder=1))
    draw_panel("c", "Wire frames (log)", p_frames, 3, 7, y)

    pc.save(fig, STEM, sidecar={
        "kind": "data graphic (log-scale coverage comparison)",
        "data": ["sections/06_adversarial_verification.tex (Table T4)", "figures/data/fig07_ledger.csv"],
        "encoding": {
            "panels": "a: execution steps (10^3-10^6), b: randomized seeds (10^2-10^4), c: wire frames (10^3-10^7)",
            "green_solid": "zero defects found",
            "mauve_hatched_with_hollow_triangle": "probe exposed a defect",
            "tinted_row": "committed repository suite (T); untinted = one-shot reviewer probe (R)",
            "r30_split": "upper bar 400 seeds pre-fix (2/400 failing), lower bar 800 seeds post-fix (0/800)",
        },
        "decade_pt": round(bar_w_max / 3.0, 2),
        "rows": len(rows),
        "csv_sha256": pc.sha256(out),
    })
    print("wrote %s (%.2f x %.2f in)" % (STEM, W / 72.0, H))


if __name__ == "__main__":
    main()
