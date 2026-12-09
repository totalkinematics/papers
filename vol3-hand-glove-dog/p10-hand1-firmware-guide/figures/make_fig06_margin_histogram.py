"""Figure 6: vertical page-margin verification of the 73-page hand1 build guide.

(a) Per-page slack dy_p = y(content bottom) - y(footer top), the quantity Gate 1 of
    tools/guide/__main__.py tests (:100 refuses the build if any page is above 0 mm),
    for all 73 pages of the committed 764b939 guide, with a marginal histogram in
    10 mm bins and the five tightest pages enlarged. Two independent verification
    checks are overlaid as hollow markers.
(b) The static packing estimate pages.step_height() (pages.py:302-328) against the
    height Chrome lays out for each step block, all 73 steps.
(c) Slack read from the ink of the printed 764b939 PDF against the DOM slack of (a),
    drawn as a difference plot; 72 pages (the cover has no footer).

Data (figures/data/, written read-only against tkhand by extract_data.py):
  guide_measure.json  MEASURE script (tools/guide/__main__.py:50-61) run in headless
                      Google Chrome 158.0.8127.108 on committed HTML of 764b939 and
                      031f657 (gate-rounded 0.1 mm and unrounded twin).
  guide_steps.json    step_height() estimates recorded while pages.build() rebuilt
                      the committed 764b939 HTML byte for byte.
  guide_pdf_ink.json  committed 764b939 PDF rasterised at 300 dpi with PyMuPDF.
  guide_build.json    page map (the steps on each page).
"""

import numpy as np

import _common as C

STEM = "fig06_margin_histogram"
R14, R15 = "764b939", "031f657"
CHROME = "Google Chrome 158.0.8127.108"
MAIN = "tools/guide/__main__.py"
PAGES = "tools/guide/pages.py"
ANCHORS = {
    MAIN: ((50, 'MEASURE = """<script>'), (57, "const limit = foot ?"), (58, ".toFixed(1)"),
           (64, "def measure(html: Path)"), (100, "if mm > 0]")),
    PAGES: ((302, "def step_height(step: B.Step) -> float:"),
            (328, "return max(head + call + words")),
}

# Slack (mm) recorded by independent verification checks on 764b939.
CHECK_B = {33: -1.7, 58: -3.0, 71: -3.6, 72: -3.8, 2: -3.9}
CHECK_C = {33: -1.68, 58: -2.99, 71: -3.65, 72: -3.80, 2: -3.86,
           3: -24.3, 15: -93.6}
TIGHT = (33, 58, 71, 72, 2)
MINUS = u"\u2212"


def mm(v, nd=2):
    """Signed millimetre value with a typographic minus."""
    return ("%.*f" % (nd, v)).replace("-", MINUS)


def verify_sources():
    for path, exp in ANCHORS.items():
        C.check_source(R14, path, exp)


def load():
    meas = C.load_json("guide_measure.json")
    assert meas["chrome"] == CHROME
    r14, r15 = meas["R14"], meas["R15"]
    assert r14["sha"] == R14 and r15["sha"] == R15
    assert r14["n_pages"] == r15["n_pages"] == 73
    raw = {p["page"]: p["slack_raw_mm"] for p in r14["pages"]}
    gate = {p["page"]: p["slack_gate_mm"] for p in r14["pages"]}
    raw15 = {p["page"]: p["slack_raw_mm"] for p in r15["pages"]}
    assert sorted(raw) == list(range(1, 74)) == sorted(raw15)
    assert all(abs(raw[k] - gate[k]) <= 0.05 + 1e-9 for k in raw)
    assert not r14["rounding_mismatch_pages"] and not r15["rounding_mismatch_pages"]
    assert max(gate.values()) == r14["max_slack_gate_mm"] == r15["max_slack_gate_mm"] == -1.7
    assert max(raw.values()) < 0 and max(raw15.values()) < 0
    moved = [k for k in raw if abs(raw[k] - raw15[k]) > 1e-9]
    assert moved == [34] and round(raw[34], 2) == -22.96 and round(raw15[34], 2) == -15.59
    tight = sorted(raw, key=lambda k: -raw[k])[:5]
    assert tuple(tight) == TIGHT, tight
    assert [round(raw[k], 2) for k in TIGHT] == [-1.68, -2.99, -3.65, -3.80, -3.86]
    assert round(raw[3], 1) == CHECK_C[3] and round(raw[15], 1) == CHECK_C[15]
    dev = max(abs(v - raw[k]) for chk in (CHECK_B, CHECK_C) for k, v in chk.items())
    assert dev < 0.05, dev

    build = C.load_json("guide_build.json")["R14"]
    assert build["sha"] == R14
    pmap = build["page_map"]
    assert [e["page"] for e in pmap] == list(range(1, 74))
    assert [n for e in pmap for n in e["steps"]] == list(range(1, 74))
    measured = []
    for p, e in zip(r14["pages"], pmap):
        assert p["page"] == e["page"] and len(p["steps_raw_mm"]) == len(e["steps"])
        measured += p["steps_raw_mm"]
    steps = C.load_json("guide_steps.json")
    assert steps["sha"] == R14 and steps["html_identical"] is True and steps["n_figs"] == 194
    assert [s["n"] for s in steps["steps"]] == list(range(1, 74))
    est = np.array([s["estimate_mm"] for s in steps["steps"]])
    got = np.array(measured)
    delta = got - est
    r_b = float(np.corrcoef(est, got)[0, 1])
    taller = int((delta > 0).sum())
    assert taller == 41 and int((delta < 0).sum()) == 32 and round(r_b, 3) == 0.968
    i_max, i_min = int(np.argmax(delta)), int(np.argmin(delta))
    assert (i_max + 1, round(delta[i_max], 1)) == (51, 87.6), (i_max, delta[i_max])
    assert (i_min + 1, round(delta[i_min], 1)) == (2, -33.3), (i_min, delta[i_min])
    assert steps["steps"][50]["title"] == "Liners into the hand"
    assert steps["steps"][1]["title"] == "Print one joint first"

    ink = C.load_json("guide_pdf_ink.json")
    assert ink["sha"] == R14 and ink["dpi"] == 300
    rows = [p for p in ink["pages"] if p["ink_slack_mm"] is not None]
    assert [p["page"] for p in rows] == list(range(2, 74))
    dom = np.array([raw[p["page"]] for p in rows])
    inks = np.array([p["ink_slack_mm"] for p in rows])
    diff = inks - dom
    r_c = float(np.corrcoef(dom, inks)[0, 1])
    k16 = [p["page"] for p in rows].index(16)
    assert (diff < 0).all() and int(np.argmin(diff)) == k16
    assert round(float(np.median(diff)), 2) == -4.04 and round(r_c, 4) == 0.9995
    assert (round(float(diff.min()), 2), round(float(diff.max()), 2)) == (-8.11, -0.70)
    return dict(raw=raw, raw15=raw15, est=est, got=got, delta=delta, r_b=r_b, taller=taller,
                i_max=i_max, i_min=i_min, dom=dom, diff=diff, r_c=r_c, k16=k16)


# ---------------------------------------------------------------------------- layout (pt)
H_IN = 4.75
TOP_A, HGT_A = 16.0, 138.0                  # row 1 axes: top edge, height
OX0, OX1 = 38.0, 260.0                      # overview
HX0, HX1 = 266.0, 300.0                     # marginal histogram
ZX0, ZX1 = 346.0, 464.0                     # five tightest pages
Y_LO, Y_HI = -180.0, 6.0
Z_LO, Z_HI = -6.25, 0.85
YT_B = 193.0                                # row 2 panel letters
TOP_B, HGT_B = 201.0, 106.0
BX0 = 38.0                                  # (b) is square: equal mm per pt on both axes
CX_PANEL, CX0, CX1 = 236.0, 270.0, 464.0    # (c) panel letter x, axes x-span


def build():
    verify_sources()
    d = load()
    fig = C.manual_figure("wide", H_IN)
    W, H = (float(v) * 72.0 for v in fig.get_size_inches())
    assert abs(W - 468.0) < 1e-6

    def rect(x0, yt, w, h):
        return (x0 / W, (H - yt - h) / H, w / W, h / H)

    ov = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    ov.set_xlim(0, W)
    ov.set_ylim(0, H)
    ov.set_axis_off()
    ov.patch.set_visible(False)
    ov.set_zorder(5)

    def T(x, yt, s, **kw):
        return C.label(ov, x, H - yt, s, **kw)

    def callout(ax, s, xy, off, ha="left", va="center", leader=True, color=C.INK):
        arrow = None
        if leader:
            arrow = dict(arrowstyle="-", color=C.SLATEDEEP, lw=C.LW_LEADER, shrinkA=1.0,
                         shrinkB=2.6, relpos=({"left": 0.0, "right": 1.0, "center": 0.5}[ha], 0.5))
        return ax.annotate(s, xy=xy, xycoords="data", xytext=off, textcoords="offset points",
                           ha=ha, va=va, fontsize=7.0, color=color, arrowprops=arrow,
                           annotation_clip=False, zorder=7)

    fail = C.tint("vermilion", 0.12)
    dots = dict(ls="none", marker="o", ms=3.1, mfc=C.COBALT, mec=C.WHITE, mew=0.3, zorder=4)
    ring_b = dict(ls="none", marker="o", ms=7.8, mfc="none", mec=C.GREEN, mew=0.8, zorder=5)
    tri_c = dict(ls="none", marker="^", ms=8.4, mfc="none", mec=C.MAUVE, mew=0.8, zorder=5)

    # ======================================================== (a) per-page slack
    T(0.5, 5.5, "a", ha="left", weight="bold", size=8.0)
    raw = d["raw"]
    pages = np.arange(1, 74)
    slack = np.array([raw[k] for k in pages])

    ax = fig.add_axes(rect(OX0, TOP_A, OX1 - OX0, HGT_A))
    ax.set_xlim(0.2, 73.8)
    ax.set_ylim(Y_LO, Y_HI)
    ax.set_xticks([1, 10, 20, 30, 40, 50, 60, 70])
    ax.set_yticks([0, -50, -100, -150])
    ax.set_xlabel("guide page (index)")
    ax.set_ylabel(u"DOM slack \u0394y (mm)")
    ax.axhspan(0.0, Y_HI, facecolor=fail, edgecolor="none", zorder=0.6)
    ax.axhline(0.0, color=C.VERMILION, lw=C.LW_FLOW, ls="-", zorder=2)
    ax.plot(pages, slack, **dots)
    ax.plot([3, 15], [CHECK_C[3], CHECK_C[15]], **tri_c)
    ax.plot([34], [d["raw15"][34]], ls="none", marker="s", ms=3.6, mfc=C.WHITE, mec=C.COBALT,
            mew=0.8, zorder=5)
    callout(ax, "p3 %s" % mm(CHECK_C[3], 1), (3, CHECK_C[3]), (5.0, 8.66))
    callout(ax, "p15 %s" % mm(CHECK_C[15], 1), (15, CHECK_C[15]), (-6.0, -10.4), ha="right")
    callout(ax, "031f657", (34, d["raw15"][34]), (-16.0, -44.0), ha="right", leader=True)
    # Panel (a) title text moved to LaTeX caption (no in-axes chart title)

    # marginal histogram, 10 mm bins
    hx = fig.add_axes(rect(HX0, TOP_A, HX1 - HX0, HGT_A))
    edges = np.arange(-180.0, 0.1, 10.0)
    counts, _ = np.histogram(slack, bins=edges)
    assert counts.sum() == 73 and counts[-1] == 14 and int(counts.argmax()) == len(counts) - 1
    hx.set_ylim(Y_LO, Y_HI)
    hx.set_xlim(0, 15)
    hx.set_yticks([0, -50, -100, -150])
    hx.tick_params(axis="y", length=0, labelleft=False)
    hx.set_xticks([0, 5, 10, 15])
    hx.set_xlabel("pages (count)")
    hx.axhspan(0.0, Y_HI, facecolor=fail, edgecolor="none", zorder=0.6)
    hx.axhline(0.0, color=C.VERMILION, lw=C.LW_FLOW, ls="-", zorder=2)
    hx.barh(edges[:-1] + 5.0, counts, height=8.0, color=C.tint("cobalt", 0.42),
            edgecolor=C.COBALT, linewidth=0.5, zorder=3)
    callout(hx, "14", (14, -5.0), (2.0, 0.0), leader=False)

    # five tightest pages, enlarged, with direct marker callouts (no legend box)
    zx = fig.add_axes(rect(ZX0, TOP_A, ZX1 - ZX0, HGT_A))
    zx.set_xlim(-0.55, 4.55)
    zx.set_ylim(Z_LO, Z_HI)
    zx.set_xticks(range(5))
    zx.set_xticklabels(["p%d" % k for k in TIGHT])
    zx.set_yticks([0, -1, -2, -3, -4, -5])
    zx.set_xlabel("tightest guide pages")
    zx.set_ylabel(u"DOM slack \u0394y (mm)")
    zx.axhspan(0.0, Z_HI, facecolor=fail, edgecolor="none", zorder=0.6)
    zx.axhline(0.0, color=C.VERMILION, lw=C.LW_FLOW, ls="-", zorder=2)
    xs = np.arange(5)
    zx.plot(xs, [CHECK_B[k] for k in TIGHT], **ring_b)
    zx.plot(xs, [CHECK_C[k] for k in TIGHT], **tri_c)
    zx.plot(xs, [raw[k] for k in TIGHT], **dict(dots, ms=3.4, mew=0.0))
    for i, k in enumerate(TIGHT):
        callout(zx, mm(raw[k]), (i, raw[k]), (0.0, 6.2), ha="center", va="bottom", leader=False)
    # Direct marker callouts with explicit solid non-crossing leaders (no legend box)
    # p33 dot: horizontal leader to the right in the open upper-right quadrant
    zx.plot([0.24, 0.72], [raw[33], raw[33]], color=C.SLATEDEEP, lw=C.LW_LEADER, ls="-", zorder=3)
    zx.text(0.80, raw[33], "dot: re-measured", ha="left", va="center", fontsize=7.0,
            color=C.INK, zorder=6)
    # p58 ring: short vertical leader down to Row 1 (ends well left of x = 4)
    zx.plot([1.0, 1.0], [CHECK_B[58] - 0.30, -4.55], color=C.SLATEDEEP, lw=C.LW_LEADER, ls="-",
            zorder=3)
    zx.text(-0.42, -4.82, "ring: check B (0.1 mm)", ha="left", va="center", fontsize=7.0,
            color=C.INK, zorder=6)
    # p2 triangle: clean vertical leader down at x = 4 (well clear of Row 1) to Row 2
    zx.plot([4.0, 4.0], [CHECK_C[2] - 0.32, -5.42], color=C.SLATEDEEP, lw=C.LW_LEADER, ls="-",
            zorder=3)
    zx.text(4.42, -5.68, "triangle: check C (0.01 mm)", ha="right", va="center", fontsize=7.0,
            color=C.INK, zorder=6)

    # ===================================================== (b) estimate vs Chrome
    T(0.5, YT_B, "b", ha="left", weight="bold", size=8.0)
    bw = HGT_B
    bx = fig.add_axes(rect(BX0, TOP_B, bw, HGT_B))
    lim = (0.0, 290.0)
    bx.set_xlim(lim)
    bx.set_ylim(lim)
    bx.set_xticks([0, 100, 200])
    bx.set_yticks([0, 100, 200])
    bx.set_xlabel("static height estimate (mm)")
    bx.set_ylabel("step-block height (mm)")
    bx.plot(lim, lim, color=C.SLATEDEEP, lw=0.6, ls="-", zorder=2)
    bx.plot(d["est"], d["got"], **dots)
    i, j = d["i_max"], d["i_min"]
    callout(bx, "Step 51 +%.1f" % d["delta"][i], (d["est"][i], d["got"][i]), (-8.0, 4.6),
            ha="right")
    callout(bx, "Step 2 %s" % mm(d["delta"][j], 1), (d["est"][j], d["got"][j]), (10.0, 0.0))
    callout(bx, "y = x", (276.0, 276.0), (-8.0, 0.0), ha="right", leader=False)
    xt = BX0 + bw + 6.0
    for k, (s, col) in enumerate((("r = %.3f" % d["r_b"], C.INK),
                                  ("%d of 73 steps lay out" % d["taller"], C.INK),
                                  ("taller than estimated", C.INK))):
        T(xt, TOP_B + 32.0 + k * 9.0, s, ha="left", color=col)

    # ======================================================== (c) ink vs DOM slack
    T(CX_PANEL, YT_B, "c", ha="left", weight="bold", size=8.0)
    cx = fig.add_axes(rect(CX0, TOP_B, CX1 - CX0, HGT_B))
    cx.set_xlim(-180.0, 0.0)
    cx.set_ylim(-10.5, 1.6)
    cx.set_xticks([-150, -100, -50, 0])
    cx.set_yticks([0, -5, -10])
    cx.set_xlabel(u"DOM slack \u0394y (mm)")
    cx.set_ylabel(u"ink \u2212 DOM slack \u0394y (mm)")
    med = float(np.median(d["diff"]))
    cx.axhline(0.0, color=C.SLATEDEEP, lw=0.6, ls="-", zorder=2)
    cx.axhline(med, color=C.SLATEDEEP, lw=0.6, ls=(0, (4.0, 2.0)), zorder=2)
    cx.plot(d["dom"], d["diff"], **dots)
    callout(cx, "ink = DOM", (-178.0, 0.0), (0.0, 2.5), va="bottom", leader=False)
    callout(cx, "median %s" % mm(med), (-178.0, med), (0.0, 5.6), va="bottom", leader=False)
    k = d["k16"]
    callout(cx, "p16 %s" % mm(d["diff"][k]), (d["dom"][k], d["diff"][k]), (-8.0, 0.0), ha="right")
    assert not ((d["diff"] < -6.0) & (d["dom"] < -25.0)).any()
    for k, s in enumerate(("All 72 below 0: printed ink", "stops short of DOM box bottom",
                           "r = %.4f between the two slacks" % d["r_c"])):
        callout(cx, s, (-178.0, -10.5), (0.0, 30.0 - 9.0 * k), leader=False)

    note = ("Layout of a generated", "document; no hand has", "been built from it.")
    C.honesty_note(ov, xt + 1.5, H - (TOP_B + HGT_B), "\n".join(note), ha="left", va="bottom")
    return fig


if __name__ == "__main__":
    C.finish(build, STEM)
