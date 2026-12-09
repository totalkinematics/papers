"""fig_pin_staleness_snapshot: how far each committed pin lags its reference.

Data: sections/05_measured_drift_gaps.tex:21-30 (Gaps G1-G4) and the caption
at :35 (figure environment :32-37); tab:upstream_sync (:42-67). Read-only `git rev-list --count`
against local upstream clones at the Dec 8, 2026 audit snapshot:

  tk1 model + motion   0 commits  (vs pre-audit build-branch base 167fc7e)
  hand1               22 commits  (vs upstream default-branch head)
  glove1              26 commits  (vs upstream default-branch head)
  dog1                30 commits  (vs upstream default-branch head)
  scene.json         154 commits  (older than the tk1 model pin 167fc7e)
  kinebench.json      no commit recorded (no `source` object)
"""
import _common as C

STEM = "fig_pin_staleness_snapshot"
WIDTH = "text"
FIG_H = 2.96
TEX = {"file": "sections/05_measured_drift_gaps.tex", "lines": "23-28", "environment": "figure",
       "label": "fig:fig_pin_staleness_snapshot"}
PROVENANCE = [
    "sections/05_measured_drift_gaps.tex:22: tk1 model.json and motion.json record the 7-character "
    "commit '167fc7e' under the legacy label 'robot' (G1).",
    "sections/05_measured_drift_gaps.tex:25: scene.json records robot commit 314e3690..., 154 "
    "commits older than the tk1 model pin 167fc7e (G2).",
    "sections/05_measured_drift_gaps.tex:27: src/data/kinebench.json (5,408 B) carries no source "
    "provenance object (G3).",
    "sections/05_measured_drift_gaps.tex:28-29: hand1 0ddae417..., glove1 eeb437d1..., dog1 "
    "55c53c09... lag their upstream default-branch heads by 22, 26 and 30 commits; tk1 sat 0 "
    "commits behind its pre-audit build-branch base 167fc7e (G4).",
    "sections/05_measured_drift_gaps.tex:14: read-only git rev-list --count queries against local "
    "clones at the Dec 8, 2026 snapshot.",
    "sections/05_measured_drift_gaps.tex:35 (caption): axis break between 35 and 150 commits; "
    "filled = 40-character SHA, half-filled = 7-character tk1 pin, hollow = kinebench.json; "
    "nothing in CI computes or reports this staleness.",
]
DECISIONS = [
    "Lollipop rows with the row label set above each stem, so long pin and reference strings get "
    "the full width instead of a wide left gutter; no grid, every value is labelled directly.",
    "One scale on both sides of the break (0.075 in per commit); the scene stem is cut at the "
    "break with marks matching the axis break.",
    "Each row names its own reference, because the references differ (build-branch base, "
    "upstream head, tk1 model pin).",
    "kinebench.json has no commit, so it sits in a separate 'no commit' slot instead of at zero.",
    "Marker fill is the only encoding of commit format (cobalt throughout), so it survives "
    "greyscale and every colour-vision deficiency; a one-line key sits above the rows.",
]
INSPECTION = {
    "status": "confirmed",
    "rounds": 5,
    "notes": [
        "Layout check first caught the key line inside the top margin and a footer wider than the "
        "canvas (moved down; split into two lines).",
        "Round 1: row names set fully bold; key wording changed to '7-character short SHA'; the "
        "150 tick crowded the break mark (right panel now starts at 148).",
        "Round 2: wider separators between name, pin and reference.",
        "Round 3: clean. Half-filled tk1 marker at 0, stems to 22/26/30, scene stem cut at the "
        "break to 154, hollow kinebench marker in its own 'no commit' slot, G-tags aligned.",
        "Round 4: re-rendered with the suite's unhinted text metrics and the corrected sec05 "
        "citations; re-read at 300 dpi; clean; layout QA 0 problems.",
        "Round 5 (final pass): re-read the 300 dpi PNG after the full suite run; clean. The PDF, "
        "rasterised by macOS Quick Look at the PNG's pixel width and aligned tile by tile (96 px "
        "tiles), differs from the PNG by at most 9.2/255 in mean grey level per tile: "
        "anti-aliasing only, no mark missing or moved.",
    ],
}

# (platform/file, artifact words, pin text, reference text, lag or None, fill, gap tag)
ROWS = [
    ("tk1", "model + motion", "pin 167fc7e (7-char)", "vs pre-audit build-branch base 167fc7e",
     0, "half", "G1"),
    ("hand1", "model + motion", "pin 0ddae41", "vs upstream default-branch head",
     22, "full", "G4"),
    ("glove1", "model + motion", "pin eeb437d", "vs upstream default-branch head",
     26, "full", "G4"),
    ("dog1", "model + motion", "pin 55c53c0", "vs upstream default-branch head",
     30, "full", "G4"),
    ("scene.json", "", "pin 314e369", "vs the tk1 model pin 167fc7e",
     154, "full", "G2"),
    ("kinebench.json", "", "no source object", "", None, "none", "G3"),
]
assert [r[4] for r in ROWS] == [0, 22, 26, 30, 154, None]

# Geometry (inches)
K = 0.075                      # inches per commit, both panels
PL = 0.14                      # x of 0 commits
LO1, HI1 = 0, 35               # left panel (commits)
LO2, HI2 = 148, 158            # right panel (commits)
BG = 0.14                      # break gap
P1_R = PL + (HI1 - LO1) * K
P2_L = P1_R + BG
P2_R = P2_L + (HI2 - LO2) * K
SLOT_X = P2_R + 0.42           # 'no commit' slot centre
X_GAP = 4.54                   # right edge of the gap-tag column
X_TEXT = 0.06
KEY_BASE = FIG_H - 0.14
PITCH = 0.325
Y0 = KEY_BASE - 0.30
SPINE = Y0 - 5 * PITCH - 0.13
MS = 5.6
CAPI = C.CAP * 7 * C.PT


def xv(v):
    """Commit count to inches."""
    if v <= HI1:
        return PL + (v - LO1) * K
    assert LO2 <= v <= HI2
    return P2_L + (v - LO2) * K


def pin_marker(ax, x, y, fill, size=MS):
    kw = dict(linestyle="none", marker="o", markersize=size, markeredgewidth=0.9,
              markeredgecolor=C.COBALT, zorder=5, clip_on=False)
    if fill == "full":
        ax.plot([x], [y], markerfacecolor=C.COBALT, **kw)
    elif fill == "half":
        ax.plot([x], [y], fillstyle="left", markerfacecolor=C.COBALT,
                markerfacecoloralt=C.PAPER, **kw)
    else:
        ax.plot([x], [y], markerfacecolor=C.PAPER, **kw)
    h = size * C.PT / 2.0 + 0.45 * C.PT
    C.obstacle(ax, x - h, y - h, 2 * h, 2 * h)


def cut(ax, x, y, dx=0.022, dy=0.04):
    C.line(ax, [(x - dx, y - dy), (x + dx, y + dy)], color=C.SLATEDEEP, lw=0.6, zorder=6)


def main():
    fig = C.chart(WIDTH, FIG_H)
    ov = C.overlay(fig)

    # Axes for the two numeric panels (house ticks); no grid, no left spine.
    for lo, hi, x0, x1, ticks in ((LO1, HI1, PL, P1_R, [0, 10, 20, 30]),
                                  (LO2, HI2, P2_L, P2_R, [150, 155])):
        a = C.axes_in(fig, x0, SPINE, x1 - x0, Y0 + 0.2 - SPINE)
        a.set_xlim(lo, hi)
        a.set_ylim(0, 1)
        a.set_xticks(ticks)
        a.set_yticks([])
        a.grid(False)
        a.spines["left"].set_visible(False)
        a.patch.set_visible(False)
    # Vertical zero-commit reference line so the 0-lag tk1 marker reads clearly on the axis.
    C.line(ov, [(PL, SPINE), (PL, Y0 + 0.045)], color=C.GRID, lw=0.6, dash=(2.0, 2.0), zorder=2)
    # Axis break marks on the spine.
    cut(ov, P1_R, SPINE)
    cut(ov, P2_L, SPINE)
    # 'no commit' slot label sits on the tick-label baseline.
    tick_base = SPINE - (3.0 + 2.5 + C.CAP * 7) * C.PT - 0.005
    C.put(ov, SLOT_X, tick_base, "no commit", "body", ha="center")
    C.put(ov, (PL + P2_R) / 2.0, tick_base - 0.205, "Pin lag behind its reference (commits)",
          "label", ha="center")

    # Key and column header.
    kx = X_TEXT
    C.put(ov, kx, KEY_BASE, "Recorded pin", "note")
    kx += C.measure(fig, "Recorded pin", "note") + 0.14
    for fill, text in (("full", "40-character SHA"), ("half", "7-character short SHA"),
                       ("none", "none recorded")):
        pin_marker(ov, kx, KEY_BASE + CAPI / 2.0, fill, size=5.0)
        C.put(ov, kx + 0.075, KEY_BASE, text, "body")
        kx += 0.075 + C.measure(fig, text, "body") + 0.17
    C.put(ov, X_GAP, KEY_BASE, "Gap", "head", ha="right")

    for i, (name, words, pin, ref, lag, fill, tag) in enumerate(ROWS):
        y = Y0 - i * PITCH
        runs = [((name + " " + words).strip(), "head")]
        runs.append(("   " + pin, "ink"))
        if ref:
            runs.append(("   " + ref, "note"))
        C.put_runs(ov, X_TEXT, y + 0.095, runs)
        C.put(ov, X_GAP, y + 0.095, tag, "ink", ha="right")

        if lag is None:
            pin_marker(ov, SLOT_X, y, fill)
            continue
        x_end = xv(lag)
        if lag > 0:
            if lag <= HI1:
                segs = [(PL, x_end)]
            else:
                segs = [(PL, P1_R), (P2_L, x_end)]
            for a, b in segs:
                C.line(ov, [(a, y), (b, y)], color=C.COBALT, lw=1.1, zorder=4)
                C.obstacle(ov, a, y - 0.008, b - a, 0.016)
            if lag > HI1:
                cut(ov, P1_R, y, dy=0.035)
                cut(ov, P2_L, y, dy=0.035)
        pin_marker(ov, x_end, y, fill)
        C.put(ov, x_end + MS * C.PT / 2.0 + 0.045, y - CAPI / 2.0,
              "0 (at base)" if lag == 0 else str(lag), "ink")

    C.put_runs(ov, X_TEXT, 0.195, [
        ("Read-only ", "note"),
        ("git rev-list --count", "note"),
        (" on local clones (December 8, 2026).", "note"),
    ])
    C.put(ov, X_TEXT, 0.07, "Nothing in CI computes or reports this lag.", "note")
    return C.save(fig, STEM)


if __name__ == "__main__":
    main()
    print(C.REPORTS)
