"""Figure 8: the blind three-seat council ledger of the two hand1 tracks.

(a) Firmware-app track, rounds R1-R33; (b) CAD-guide track, rounds R1-R15. In each
block the upper plot is the score every seat gave in every round (10 is the only
PASS_10 score; every lower score is NEEDS_WORK; small +/-0.16 vertical offsets
separate tied integer scores so coincident curves stay visually distinct) and the
strip below it is that round's findings summed over the seats, stacked by severity
with critical at the bottom. Both panels share the same right-margin direct-label
convention for Seats A-C and explicit "audit round (index)" x-axis labels; bar
severities (major, critical, minor) are direct-labelled on panel (a)'s stacked bars
with no separate legend key. The firmware/ freeze span (R20-R33) is shaded directly
in opaque tint behind panel (a).
"""

import os
import subprocess

import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.transforms import blended_transform_factory

import _common as C
import tk_plot_style as tk

STEM = "fig08_council_ledger"
FW, CAD = "firmware-app", "cad-guide"
SEATS = ("A", "B", "C")
STYLE = {"A": ("cobalt", "o", 3.1), "B": ("vermilion", "s", 2.75), "C": ("green", "^", 3.6)}
# Small vertical offsets separate tied integer scores cleanly without distorting integer trends.
Y_DODGE = {"A": +0.16, "B": 0.00, "C": -0.16}
FROZEN_TREE = "b18f7154b0d518e7176fe208d2b3c6328402d3ad"
EN = u"\u2013"
RSQUO = u"\u2019"

# Findings per round, summed over the seats (critical + major + minor).
TOTALS = {
    FW: (12, 4, 2, 6, 7, 2, 9, 1, 5, 3, 8, 9, 5, 3, 9, 6, 5, 10, 7, 0, 1, 1, 7, 5, 7, 8, 8,
         5, 9, 7, 9, 4, 6),
    CAD: (13, 13, 11, 11, 8, 5, 9, 6, 5, 5, 5, 10, 5, 7, 2),
}


def git(*args):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    return subprocess.run(["git", "-C", str(C.TKHAND)] + list(args), check=True,
                          capture_output=True, text=True, env=env).stdout.strip()


def verify_sources(sha):
    """Re-derive the freeze from the repository (read-only)."""
    trees = {r: git("rev-parse", "%s:firmware" % s) for r, s in sha.items()}
    frozen = [r for r in sorted(trees) if trees[r] == FROZEN_TREE]
    assert frozen == list(range(20, 34)), frozen
    assert sha[20] == "067574b" and sha[33] == "ab2f52f"
    inv = C.load_json("fw_inventory.json")
    names = sorted(git("ls-tree", "-r", "--name-only", sha[33], "firmware/").split("\n"))
    assert names == sorted(inv["lines"])
    counts = {n: C.git_show(sha[33], n).count(b"\n") for n in names}
    assert counts == inv["lines"], counts
    assert sum(counts.values()) == inv["total_lines"] == 1702


def load():
    led = C.load_json("council_ledger.json")
    rows = led["rows"]
    assert len(rows) == 143 and led["scores_checked_against_reports"] == 143
    assert led["score_conflicts"] == []
    assert {t: sum(r["track"] == t for r in rows) for t in (FW, CAD)} == {FW: 98, CAD: 45}
    assert [(m["track"], m["round"], m["seat"]) for m in led["missing_seats"]] == [(FW, 16, "A")]
    cor = led["finding_counts_corrected_from_reports"]
    assert [(c["round"], c["track"], c["seat"], c["report_critical_major_minor"])
            for c in cor] == [(31, FW, "A", [0, 3, 1])]
    assert led["firmware_frozen_from_round"] == {"round": 20, "sha": "067574b",
                                                 "identical_through": 33}
    out = {}
    for t, last in ((FW, 33), (CAD, 15)):
        rr = [r for r in rows if r["track"] == t]
        assert sorted({r["round"] for r in rr}) == list(range(1, last + 1))
        keys = [(r["round"], r["seat"]) for r in rr]
        assert len(set(keys)) == len(keys) and {r["seat"] for r in rr} == set(SEATS)
        sha, score, sev, row = {}, {s: np.full(last, np.nan) for s in SEATS}, \
            np.zeros((last, 3), dtype=int), {}
        for r in rr:
            assert sha.setdefault(r["round"], r["sha"]) == r["sha"]     # one commit per round
            assert r["verdict"] in ("PASS_10", "NEEDS_WORK")
            assert (r["verdict"] == "PASS_10") == (r["score"] == 10)
            score[r["seat"]][r["round"] - 1] = r["score"]
            sev[r["round"] - 1] += (r["critical"], r["major"], r["minor"])
            row[(r["round"], r["seat"])] = r
        assert tuple(int(v) for v in sev.sum(axis=1)) == TOTALS[t]
        out[t] = dict(last=last, sha=sha, score=score, sev=sev, row=row)

    fw, cad = out[FW], out[CAD]

    def at(dd, rnd):
        return tuple(dd["score"][s][rnd - 1] for s in SEATS)

    assert np.flatnonzero(np.isnan(fw["score"]["A"])).tolist() == [15]   # R16 only
    assert not any(np.isnan(v).any() for k, v in fw["score"].items() if k != "A")
    assert not any(np.isnan(v).any() for v in cad["score"].values())
    assert at(fw, 31) == (7, 8, 8) and at(fw, 32) == (9, 8, 9) and at(fw, 33) == (9, 9, 8)
    assert at(cad, 14) == (9, 9, 9) and at(cad, 15) == (9, 10, 10)
    assert [cad["row"][(15, s)]["verdict"] for s in SEATS] == ["NEEDS_WORK", "PASS_10", "PASS_10"]
    a15 = cad["row"][(15, "A")]
    assert (a15["critical"], a15["major"], a15["minor"]) == (0, 0, 2)
    assert int(fw["sev"][31].sum()) == 4 and int(fw["sev"][32].sum()) == 6   # R32, R33: 10
    assert (np.flatnonzero(fw["score"]["A"] == 3) + 1).tolist() == [7, 26]
    others = np.concatenate([np.delete(fw["score"]["A"], [6, 25]), fw["score"]["B"],
                             fw["score"]["C"]])
    assert np.nanmin(others) >= 6                                         # room for the label
    assert int(fw["sev"].sum(axis=1).max()) == 12 and int(cad["sev"].sum(axis=1).max()) == 13
    for dd in (fw, cad):                                                  # no unanimous PASS
        assert not any(all(dd["score"][s][k] == 10 for s in SEATS) for k in range(dd["last"]))
    return out


# ---------------------------------------------------------------------------- layout (pt)
H_IN = 5.45
AX0, AX1 = 28.0, 286.0          # plot x-span, both blocks (leaves 45 pt right-margin label col)
KT = 299.0                      # direct-label text column (Seats A-C + shared severity key)
HS, GAP, HB = 90.0, 10.0, 42.0  # score plot height, gap, findings strip height
YS, YB = (2.3, 10.7), (0.0, 17.5)
BLOCK = {
    FW: dict(head=5.5, top=24.0, xlim=(0.35, 33.65), dodge=0.26, bar=0.62,
             major=[1, 5, 10, 15, 20, 25, 30, 33]),
    CAD: dict(head=206.0, top=216.0, xlim=(0.35, 15.65), dodge=0.20, bar=0.55,
              major=list(range(1, 16))),
}
BAND_TEXT_YT, BAND_LINE_YT = 11.0, 18.0
SEV_FILL = (C.INK, C.SLATE, C.tint("slate", 0.40))       # critical, major, minor


def build():
    d = load()
    verify_sources(d[FW]["sha"])
    fig = C.manual_figure("text", H_IN)
    W, H = (float(v) * 72.0 for v in fig.get_size_inches())
    assert abs(W - 331.2) < 1e-6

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

    def header(x, yt, letter):
        T(x, yt, letter, ha="left", weight="bold", size=8.0)

    def pt(ax, x, y):
        """Data point of `ax` in overlay points (positions and limits are final)."""
        px, py = ax.transData.transform((x, y)) * 72.0 / fig.dpi
        return float(px), float(py)

    def leader(pts, color=C.SLATEDEEP):
        C.route(ov, pts, color=color, lw=C.LW_LEADER, r=1.2, head=None, z=6.0)

    axes = {}
    for t, letter in ((FW, "a"), (CAD, "b")):
        b, D = BLOCK[t], d[t]
        last = D["last"]
        xs = np.arange(1, last + 1)
        header(0.5, b["head"], letter)
        sa = fig.add_axes(rect(AX0, b["top"], AX1 - AX0, HS))
        st = fig.add_axes(rect(AX0, b["top"] + HS + GAP, AX1 - AX0, HB))
        axes[t] = (sa, st)
        for a in (sa, st):
            a.set_xlim(*b["xlim"])
            a.set_xticks(b["major"])
        if t == FW:
            st.set_xticks(xs, minor=True)        # every round, on the strip only
        sa.set_ylim(*YS)
        sa.set_yticks([4, 6, 8, 10])
        sa.set_ylabel("seat score (0\u201310)")
        sa.tick_params(axis="x", which="both", labelbottom=False)
        st.set_ylim(*YB)
        st.set_yticks([0, 5, 10])
        st.set_ylabel("findings (count)")
        st.set_xticklabels(["R%d" % k for k in b["major"]])
        # Both panels carry explicit "quantity (unit)" x-axis labels
        st.set_xlabel("audit round (index)")
        st.patch.set_visible(False)

        # Light opaque freeze span behind panel (a) R20-R33 (zero alpha)
        if t == FW:
            freeze_bg = C.tint("cobalt", 0.06)
            sa.add_patch(Rectangle((19.5, YS[0]), 14.15, YS[1] - YS[0],
                                   facecolor=freeze_bg, edgecolor="none", zorder=0.2))
            st.add_patch(Rectangle((19.5, YB[0]), 14.15, YB[1] - YB[0],
                                   facecolor=freeze_bg, edgecolor="none", zorder=0.2))

        # scores: one line per seat, dodged in x and slightly in y so ties never hide each other
        ends = {}
        for i, s in enumerate(SEATS):
            cname, mk, ms = STYLE[s]
            col = C.P[cname]
            x = xs + (i - 1) * b["dodge"]
            y = D["score"][s] + Y_DODGE[s]
            sa.plot(x, y, color=col, lw=C.LW_SERIES, ls=tk.linestyle_for(cname),
                    zorder=3 + 0.1 * i)
            sa.plot(x, y, ls="none", marker=mk, ms=ms, mfc=col, mec=C.WHITE, mew=0.35,
                    zorder=4 + 0.1 * i)
            k = int(np.flatnonzero(np.isfinite(y))[-1])
            ends[s] = pt(sa, x[k], y[k])

        # Unified right-margin direct end-labels on BOTH panels (a) and (b), ordered top-to-bottom
        # with separated anchor heights and zero converging or crossing leaders.
        if t == FW:
            # At R33: A=9.16, B=9.00, C=7.84 -> top-to-bottom A, B, C
            order = ("A", "B", "C")
            y_targets = [ends["A"][1] + 6.5, ends["B"][1] - 3.5, ends["C"][1] - 3.5]
        else:
            # At R15: B=10.00, C=9.84, A=9.16 -> top-to-bottom B, C, A
            order = ("B", "C", "A")
            y_targets = [ends["B"][1] + 4.5, ends["C"][1] - 5.0, ends["A"][1] - 9.0]
        for s, yk in zip(order, y_targets):
            ex, ey = ends[s]
            cname = STYLE[s][0]
            col = C.P[cname]
            if t == FW and s == "A":
                # Rise cleanly above Seat B's R33 marker (x=33.0, y=9.00)
                leader([(ex + 1.4, ey + 1.8), (ex + 7.5, yk), (KT - 2.0, yk)], color=col)
            else:
                leader([(ex + 2.6, ey), (KT - 5.0, yk), (KT - 2.0, yk)], color=col)
            C.label(ov, KT, yk, "Seat " + s, ha="left", color=C.INK)

        # findings, stacked by severity
        sev = D["sev"]
        base = np.zeros(last)
        for j in range(3):
            st.bar(xs, sev[:, j], width=b["bar"], bottom=base, color=SEV_FILL[j],
                   edgecolor=C.WHITE, linewidth=0.4, zorder=3)
            base = base + sev[:, j]

    # ================================================= (a) freeze, dips, R32-R33
    sa, st = axes[FW]
    dg = BLOCK[FW]["dodge"]
    xf = 19.5
    xf_pt = pt(sa, xf, YS[0])[0]
    x_end = pt(sa, 33.5, YS[0])[0]
    y_band = H - BAND_LINE_YT
    y_floor = H - (BLOCK[FW]["top"] + HS + GAP + HB)
    sa.plot([xf, xf], [y_floor, y_band], color=C.SLATEDEEP, lw=C.LW_CALL,
            ls=(0, (3.0, 2.0)), zorder=2.5, clip_on=False,
            transform=blended_transform_factory(sa.transData, ov.transData))
    C.route(ov, [(xf_pt, y_band), (x_end, y_band), (x_end, y_band - 2.5)],
            color=C.SLATEDEEP, lw=C.LW_BOX, r=1.0, head=None, z=3.0)
    band = "firmware/ byte-identical R20%sR33 (1,702 lines)" % EN
    cx = 0.5 * (xf_pt + x_end)
    assert cx + 0.5 * C.layout_width(band) <= W - 1.5
    T(cx, BAND_TEXT_YT, band)

    # Seat A's R16 gap (unscored)
    p16 = pt(sa, 16 - dg, 9.0 + Y_DODGE["A"])
    sa.plot([16 - dg], [9.0 + Y_DODGE["A"]], ls="none", marker="o", ms=4.2, mfc=C.WHITE,
            mec=C.COBALT, mew=0.9, zorder=5.0)
    p16_lab = pt(sa, 16 - dg, 6.2)
    C.label(ov, p16_lab[0], p16_lab[1], "R16: Seat A\nunscored", ha="center", va="top")
    leader([(p16[0], p16[1] - 2.8), (p16[0], p16_lab[1] + 2.5)])

    # Seat A's two scores of 3: labelled on each side of the R19.5 freeze line (zero crossings)
    r_a = 0.5 * (STYLE["A"][2] + 0.35)
    p7 = pt(sa, 7 - dg, 3.0 + Y_DODGE["A"])
    p26 = pt(sa, 26 - dg, 3.0 + Y_DODGE["A"])
    tx, ty = pt(sa, 7.8, 3.0 + Y_DODGE["A"])
    dip = "pytest gate failed at HEAD"
    wd = C.layout_width(dip)
    assert tx + wd + 1.5 < xf_pt - 1.5
    C.label(ov, tx, ty, dip, ha="left")
    leader([(tx - 1.2, ty), (p7[0] + r_a + 1.0, ty)])
    p26_tx, p26_ty = pt(sa, 24.7, 3.6)
    C.label(ov, p26_tx, p26_ty, "pytest gate\nfailed", ha="right", va="center")
    leader([(p26_tx + 1.5, p26[1]), (p26[0] - r_a - 1.0, p26[1])])

    # R32-R33 note strictly inside panel-(a) findings strip
    bl, br = pt(st, 32 - 0.5 * BLOCK[FW]["bar"], 6.9), pt(st, 33 + 0.5 * BLOCK[FW]["bar"], 8.0)
    C.route(ov, [(bl[0], bl[1]), (bl[0], br[1]), (br[0], br[1]), (br[0], bl[1])],
            color=C.SLATEDEEP, lw=C.LW_LEADER, r=0.8, head=None, z=6.0)
    xm = pt(st, 32.5, 0)[0]
    y_note_st = pt(st, 0, 14.3)[1]
    xr_st = pt(st, 33.4, 0)[0]
    note_st = "R32%sR33: all 10 in app/main.py" % EN
    assert xr_st - C.layout_width(note_st) > xf_pt + 2.0
    C.label(ov, xr_st, y_note_st, note_st, ha="right", va="center")
    leader([(xm, br[1]), (xm, y_note_st - 4.8)])

    # Direct severity labels on panel (a) stacked segments (zero separate legend key)
    bw_h = 0.5 * BLOCK[FW]["bar"]
    # 1. major -> R1 major segment (y=0..6, right edge at x=1+bw_h) via open gutter x=1.5
    p_maj_t = pt(st, 2.3, 14.3)
    p_maj_e = pt(st, 1.0 + bw_h, 3.2)
    p_maj_g = pt(st, 1.5, 3.2)
    C.label(ov, p_maj_t[0], p_maj_t[1], "major", ha="left", va="center", color=C.INK)
    leader([(p_maj_t[0] - 1.5, p_maj_t[1]), (p_maj_g[0], p_maj_t[1]), p_maj_g, p_maj_e])
    # 2. critical -> R7 critical segment (y=0..1, right edge at x=7+bw_h) via open gutter x=7.5
    p_crit_t = pt(st, 8.3, 14.3)
    p_crit_e = pt(st, 7.0 + bw_h, 0.5)
    p_crit_g = pt(st, 7.5, 0.5)
    C.label(ov, p_crit_t[0], p_crit_t[1], "critical", ha="left", va="center", color=C.INK)
    leader([(p_crit_t[0] - 1.5, p_crit_t[1]), (p_crit_g[0], p_crit_t[1]), p_crit_g, p_crit_e])
    # 3. minor -> R15 pure-minor bar top (y=9.0, x=15) via straight vertical leader
    p_min_t = pt(st, 15.0, 14.3)
    p_min_e = pt(st, 15.0, 9.1)
    C.label(ov, p_min_t[0], p_min_t[1], "minor", ha="center", va="center", color=C.INK)
    leader([(p_min_t[0], p_min_t[1] - 4.8), p_min_e])

    # ===================================================== (b) R15 note & honesty badge
    sb, stb = axes[CAD]
    xr = pt(sb, 15.6, YS[0])[0]
    y0 = pt(sb, 0, YS[0])[1] + 6.5
    for k, s in enumerate(reversed(("R15: Seats B and C", "PASS at 10; Seat A 9,",
                                    "NEEDS_WORK (2 minor)"))):
        C.label(ov, xr, y0 + 8.8 * k, s, ha="right")
    C.honesty_note(ov, 64.5, pt(sb, 0, YS[0])[1] + 4.2,
                   "Scores are reviewer judgments;\nno hand was built or measured.",
                   ha="left", va="bottom")
    return fig


if __name__ == "__main__":
    C.finish(build, STEM)
