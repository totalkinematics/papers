"""fig09: Round 22 verification gates by review seat at commit 14990fa5.

A dot table, one column per seat. Every number is copied from the three R22
council reports for the tk1 power, BOM and docs track (audit scratch area):

  Seat A  council-r22-tk1-power-bom-docs-opus.md   :34-39 (gates, mutation),
          :42-43 (score, verdict), :55-56 (R22-A-1, minor), :22-28 (probes, no
          fuzzer), :121-129, :146-149 (R22-A-2, R22-A-3: the two surviving mutants)
  Seat B  council-r22-tk1-power-bom-docs-carbon.md :13-17 (gates, 8,500+
          seeds, 9/9 mutants), :20-21, :26-27 (R22-B-1, major)
  Seat C  council-r22-tk1-power-bom-docs-neon.md   :10-18 (gates, 6,000 +
          2,000 seeds, 22/22 mutants), :21-22, :27-28 (R22-C-1, major)

Manuscript cross-check: sections/09_verification.tex:61-79 (caption, prose).
Pytest totals come from different test slices (43 files, 46 and 48 suites),
so the figure brackets them as not comparable and never sums them.
"""

import _p06_common as c

W, H = 4.6, 3.62
REP = "council-r22-tk1-power-bom-docs-%s.md"
RA, RB, RC = REP % "opus", REP % "carbon", REP % "neon"

SEATS = (("Run A", "indep. clone"), ("Run B", "indep. clone"), ("Run C", "indep. clone"))

# label, criterion, cells (list of (status, line-tuple)), where status in {"pass", "partial", "none"}
GATES = (
    ("lint", "ruff check --no-cache .",
     (("pass", ("0 errors",)), ("pass", ("0 errors",)), ("pass", ("0 errors",)))),
    ("generator + X13.step parity", "byte diff and boolean difference",
     (("pass", ("identical",)), ("pass", ("identical",)), ("pass", ("identical",)))),
    ("pytest, TK1_REQUIRE_CAD=1", "0 failed in each run's slice",
     (("pass", ("799 passed", "3 strict xfail", "43 test files")),
      ("pass", ("796 passed", "3 strict xfail", "46 test files")),
      ("pass", ("769 passed", "3 strict xfail", "48 test files")))),
    ("robot repo paths", "no added workstation paths",
     (("pass", ("0 host paths",)), ("pass", ("0 host paths",)), ("pass", ("0 host paths",)))),
    ("targeted mutants killed", "each run wrote its own mutants",
     (("partial", ("19/21", "2 survive")), ("pass", ("9/9",)), ("pass", ("22/22",)))),
    ("stateful fuzzing", "uncommitted probe scripts",
     (("none", ("deterministic", "probes only")),
      ("none", ("8,500+ seeds",)),
      ("none", ("6,000 + 2,000", "seeds")))),
)
FINDINGS = (("O1 [T,F]", "minor"), ("O1 [T,F]", "major"), ("O1 [T,F]", "major"))

META = {
    "stem": "fig09_verification_gates",
    "width": "text",
    "height_in": H,
    "design_height_in": 3.45,
    "height_note": "six gate rows, the open-issue row, the key and the footer need %.2f in at "
                   "7 pt; the 4:3 design height is 3.45 in" % H,
    "tex": "sections/09_verification.tex:81-87 (figure, width=\\linewidth; caption :84-85)",
    "sources": [RA, RB, RC],
    "provenance": [
        ("lint, Seat A", "ruff check --no-cache .: All checks passed (0 errors)", "reviewer-gate",
         RA + ":34"),
        ("lint, Seat B", "0 errors", "reviewer-gate", RB + ":13"),
        ("lint, Seat C", "0 errors", "reviewer-gate", RC + ":10"),
        ("generator + X13.step parity, Seat A", "IDENTICAL; both boolean differences 0",
         "reviewer-gate", RA + ":35, :38"),
        ("generator + X13.step parity, Seat B", "byte-exact; sym_diff 0", "reviewer-gate",
         RB + ":14"),
        ("generator + X13.step parity, Seat C", "byte-exact; sym_diff 0", "reviewer-gate",
         RC + ":11-12"),
        ("pytest, Seat A", "799 passed, 3 strict xfail, 43 files", "reviewer-gate", RA + ":36"),
        ("pytest, Seat B", "796 passed, 3 strict xfail, 46 suites", "reviewer-gate", RB + ":15"),
        ("pytest, Seat C", "769 passed, 3 strict xfail, 48 suites", "reviewer-gate", RC + ":13"),
        ("path hygiene", "0 leaks in every seat", "reviewer-gate",
         RA + ":37; " + RB + ":16; " + RC + ":14"),
        ("mutants, Seat A", "19/21 killed; 2 survive", "reviewer-gate", RA + ":39"),
        ("mutants, Seat B", "9/9", "reviewer-gate", RB + ":17"),
        ("mutants, Seat C", "22/22", "reviewer-gate", RC + ":18"),
        ("stateful fuzzing, Seat A", "deterministic probes only; no fuzzer listed",
         "reviewer-probe", RA + ":22-28"),
        ("stateful fuzzing, Seat B", "8,500+ seeds", "reviewer-probe", RB + ":17"),
        ("stateful fuzzing, Seat C", "6,000 + 2,000 seeds", "reviewer-probe", RC + ":16"),
        ("R22-A-1", "minor", "reviewer-probe", RA + ":55-56"),
        ("R22-B-1", "major", "reviewer-probe", RB + ":26-27"),
        ("R22-C-1", "major", "reviewer-probe", RC + ":27-28"),
        ("Seat A survivors", "HOVER_OOR_NOT_ARMED (R22-A-2), TARGETS_LAST_ONLY (R22-A-3)",
         "reviewer-gate", RA + ":121-129, :146-149"),
    ],
    "flags": [
        "Height %.2f in against the 3.45 in (4:3) design height." % H,
    ],
}


def partial_gate(ax, x, y, ms=4.2, z=7):
    """Hollow ink diamond: gate with surviving mutants."""
    ax.plot([x], [y], ls="none", marker="D", ms=ms, mfc=c.PAPER, mec=c.INK, mew=1.0,
            zorder=z, clip_on=False)


def main():
    fig, ax = c.canvas("text", H)

    x_lab = 0.06
    col_x0 = (1.88, 2.78, 3.68)         # left edge of each run column
    MK_DX = 0.045                       # marker centre offset from col_x0
    TXT_DX = 0.125                      # left-aligned value offset from col_x0 (constant gap)
    LH = 0.118                          # 7 pt line pitch in inches

    # Column heads, left-aligned with value baseline for a crisp typographic grid.
    y_head = H - 0.14
    for (name, fam), x0 in zip(SEATS, col_x0):
        c.txt(ax, x0 + TXT_DX, y_head, name, size=c.FS_LABEL, weight="bold", ha="left", va="top")
        c.txt(ax, x0 + TXT_DX, y_head - 0.15, fam, color=c.SLATEDEEP, ha="left", va="top")
    c.txt(ax, x_lab, y_head, "Gate at 14990fa5", size=c.FS_LABEL, weight="bold", va="top")
    c.txt(ax, x_lab, y_head - 0.15, "criterion", color=c.SLATEDEEP, va="top")
    y = H - 0.47
    c.line(ax, [x_lab, W - 0.04], [y, y], color=c.INK, lw=c.LW_AXIS)

    heights = {0: 0.29, 1: 0.29, 2: 0.66, 3: 0.29, 4: 0.33, 5: 0.33}
    for i, (label, crit, cells) in enumerate(GATES):
        h = heights[i]
        top = y
        mid = top - (0.29 / 2.0 if i != 2 else 0.23)
        c.txt(ax, x_lab, mid + 0.012, label, weight="bold", va="bottom")
        c.txt(ax, x_lab, mid - 0.012, crit, color=c.SLATEDEEP, va="top")
        for x0, (status, lines) in zip(col_x0, cells):
            n = len(lines)
            y0 = mid + (n - 1) * LH / 2.0
            if status == "pass":
                c.gate(ax, x0 + MK_DX, mid)
            elif status == "partial":
                partial_gate(ax, x0 + MK_DX, mid)
            for k, s in enumerate(lines):
                c.txt(ax, x0 + TXT_DX, y0 - k * LH, s, ha="left", va="center",
                      color=c.INK if k == 0 else c.SLATEDEEP)
        if i == 2:
            yb = top - h + 0.20
            c.bracket_h(ax, col_x0[0] + 0.02, W - 0.06, yb, depth=0.04, up=True)
            c.txt(ax, (col_x0[0] + 0.02 + W - 0.06) / 2.0, yb - 0.035,
                  "not comparable: each run selected its own slice", ha="center", va="top",
                  style="italic", color=c.SLATEDEEP)
        y = top - h
        if i < len(GATES) - 1:
            c.line(ax, [x_lab, W - 0.04], [y, y], color=c.HAIR, lw=c.LW_LEADER)

    # Open findings, set off by a rule.
    y -= 0.03
    c.line(ax, [x_lab, W - 0.04], [y, y], color=c.INK, lw=c.LW_AXIS)
    mid = y - 0.19
    c.txt(ax, x_lab, mid + 0.012, "open issue at 14990fa5", weight="bold", va="bottom")
    c.txt(ax, x_lab, mid - 0.012, "same [T,F] obligation loss", color=c.SLATEDEEP, va="top")
    for x0, (fid, sev) in zip(col_x0, FINDINGS):
        c.finding(ax, x0 + MK_DX, mid)
        c.txt(ax, x0 + TXT_DX, mid + LH / 2.0, fid, ha="left", va="center")
        c.txt(ax, x0 + TXT_DX, mid - LH / 2.0, sev, ha="left", va="center", color=c.SLATEDEEP)
    y = mid - 0.21
    c.line(ax, [x_lab, W - 0.04], [y, y], color=c.INK, lw=c.LW_AXIS)

    # Key and notes: uniform marker-to-label edge clearance across all three legend items.
    yk = y - 0.17
    gap_edge = 4.5 / 72.0               # exact 4.5 pt outer-stroke-to-text gap
    # Outer visual half-widths (in): D ms=4.2 mew=0 (diagonal sqrt(2)/2*4.2=2.97 pt);
    # hollow D ms=4.2 mew=1.0 (2.97 + 0.71 = 3.68 pt); triangle ms=5.0 mew=0.9 (2.5 + 0.45 = 2.95 pt).
    leg_items = (
        ("gate", 2.97 / 72.0, "gate passed"),
        ("partial", 3.68 / 72.0, "partial (survivors)"),
        ("finding", 2.95 / 72.0, "open issue (probe)"),
    )
    item_ws = [2.0 * hw + gap_edge + c.text_width(ax, lab) for _k, hw, lab in leg_items]
    avail = (W - 0.06) - x_lab
    inter_gap = (avail - sum(item_ws)) / (len(leg_items) - 1)
    xx = x_lab
    for (kind, hw, lab), iw in zip(leg_items, item_ws):
        xm = xx + hw
        if kind == "gate":
            c.gate(ax, xm, yk + 0.028)
        elif kind == "partial":
            partial_gate(ax, xm, yk + 0.028)
        else:
            c.finding(ax, xm, yk + 0.030)
        c.txt(ax, xm + hw + gap_edge, yk, lab)
        xx += iw + inter_gap
    c.txt(ax, x_lab, yk - 0.16,
          "Run A survivors: TARGETS_LAST_ONLY (O4), HOVER_OOR_NOT_ARMED (O3).",
          color=c.SLATEDEEP)
    c.footer(ax, x_lab, 0.06, "Isolated clone gates, not CI; pytest totals are never summed "
                              "or averaged.")
    c.save(fig, META["stem"], geometry=True)
    return "fig09 drawn"


if __name__ == "__main__":
    c.run_main(lambda: print(main()))
