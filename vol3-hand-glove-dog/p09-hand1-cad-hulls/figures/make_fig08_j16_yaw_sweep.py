"""Figure 8: clearance of the J16 lug crimp stack to wrist_hand_mount over the J17 yaw range.

Data: figures/data/fig08_j16_sweep.npz and .json and figures/data/fig08_section.json,
written by compute_fig08_j16_sweep.py. That script rebuilds the lug stack of
tests/test_audit_20261207_cad.py (washer stack as a solid disc of the stack thickness,
crimp envelope, 0.8 mm wire stub) on each wrist_ring lug of cad/wrist.py, turns
wrist_hand_mount about +Y by the J17 yaw and measures exact OCCT
BRepExtrema_DistShapeShape distances on a 0.5 degree grid from -25 to +25 degrees.
Every number that is drawn or printed is re-derived from the arrays and checked
against the json and against Table tab07 of the paper before anything is drawn.

(a) Polar wedge at true yaw angle: the 3.0 x 2.2 mm box sampled at 150 degrees (the
    only tabulated envelope whose two lugs differ) for both washer stacks, the untrimmed
    3.0 mm and 3.5 mm stubs, and the 0.30 mm CLEARANCE rule, hatched.
(b) The six tabulated envelopes (1.00 mm washers, minimum over the two lugs) against
    the repository test brackets (grey bands).
(c) Section detail through the lug, washer stack, nominal crimp, 1.0 mm stub and hand
    mount at the nominal minimum, with the minimum-distance segment.
"""

import json
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402

STEM = "plates/hand1-j16-section-y"
W, H = 6.5, 2.50
LM, RM = 0.04, 0.04
YH = H - 0.13                      # baseline of the panel headers
GUT = 0.125                        # gutter between panels (9 pt)
TL, PAD = 3.0 / 72.0, 2.5 / 72.0   # house tick length and tick-label pad
LABEL_GAP = 9.0 / 72.0             # centre spacing of stacked one-line 7 pt labels
CAP_H = 0.7275                     # Inter cap height (em)

# (a) polar wedge: d = 0 sits R0 mm from the apex and d runs to DMAX
R0, DMAX, ROUT = 2.5, 8.0, 1.65
K = ROUT / (R0 + DMAX)             # inches per mm
AY = 0.17
YAW = 25.0
LEAD_A = 0.10
DC = 5.4                           # d at which the radial axis label is centred
DASH_LUG = (0, (4.0, 2.0))
LIGHT = "#" + C.tk.TK_SEQUENTIAL_STOPS[4]   # lighter cobalt (house ramp) for the 1.15 mm stack
LIGHT_LW = 0.6
KEY_BL = (0.30, 0.18, 0.06)        # key baselines: header, s = +1, s = -1
KEY_SW, KEY_GAP = 0.26, 0.08

# (b) envelopes
BY0, BH = 0.45, 1.72
BXLIM, BYLIM = (15.0, 25.0), (0.82, 1.55)
MIN_BW = 0.95

# (c) section detail: window in the section plane (mm) and scale
U0, U1, V0, V1 = -2.4, 3.6, -2.0, 7.5
SC = 0.18                          # inches per mm
CY0 = 0.45
SCALE_BAR = (2.4, 3.4, 0.55)       # u0, u1, v of the 1 mm scale bar

# Table tab07 (sections/06_verification.tex): 1.00 mm stack, 1.15 mm stack, R14 CI bracket
PAPER = {
    "nominal": (1.3675, 1.2699, (1.36, 1.38)),
    "stadium_full": (1.1783, 1.0816, (1.17, 1.19)),
    "rect298_r0": (1.0292, None, (1.02, 1.04)),
    "rect_r0": (1.0186, 0.9234, (1.01, 1.03)),
    "rect_r90": (0.9121, 0.8158, (0.90, 0.93)),
    "rect_r150": (0.9089, 0.8119, (0.90, 0.93)),
}
ROW_TEXT = {
    "nominal": "Nominal flattened 2.3 x 1.5 mm stadium",
    "stadium_full": "Flattened 3.0 x 0.8 mm stadium (full [0, 180) deg)",
    "rect298_r0": "Aligned 2.98 x 2.18 mm box (rot = 0 deg)",
    "rect_r0": "Aligned 3.0 x 2.2 mm box (rot = 0 deg)",
    "rect_r90": "3.0 x 2.2 mm box sampled at rot = 90 deg",
    "rect_r150": "3.0 x 2.2 mm box sampled at rot = 150 deg",
}
# per-lug minima of the box at 150 deg (the two lugs differ for this envelope only)
R150_LUG = {("w100", "sp1"): 1.3675, ("w100", "sm1"): 0.9089,
            ("w115", "sp1"): 1.2699, ("w115", "sm1"): 0.8119}
# (b) series: envelope, house cycle colour (vermilion is kept for the rule), label
SERIES = (
    ("nominal", "amber", "nominal 2.3 \u00d7 1.5"),
    ("stadium_full", "sky", "stadium 3.0 \u00d7 0.8"),
    ("rect298_r0", "slate", "box 2.98 \u00d7 2.18, 0\u00b0"),
    ("rect_r0", "mauve", "box 3.0 \u00d7 2.2, 0\u00b0"),
    ("rect_r90", "green", "box 3.0 \u00d7 2.2, 90\u00b0"),
    ("rect_r150", "cobalt", "box 3.0 \u00d7 2.2, 150\u00b0"),
)
SYMMETRIC = ("nominal", "round", "stadium_full", "rect_r0", "rect_r90", "rect298_r0")
SYMMETRIC_W100 = ("stub3.0_env", "stub3.5_env")
TEST_YAWS = (-25.0, 0.0, 25.0)


def env(z, w, s, name):
    return np.asarray(z["env_%s_%s_%s" % (w, s, name)], dtype=float)


def check(d, sec, z):
    """Everything drawn or printed is re-derived here first."""
    yaw = np.asarray(z["yaw_deg"], dtype=float)
    g = d["yaw_deg"]
    if ((g["lo"], g["hi"], g["step"], g["n"]) != (-25.0, 25.0, 0.5, 101) or len(yaw) != 101
            or abs(yaw[0] + 25.0) > 1e-12 or abs(yaw[-1] - 25.0) > 1e-12
            or not np.allclose(np.diff(yaw), 0.5, rtol=0.0, atol=1e-12)):
        raise SystemExit("yaw grid is not -25..25 deg in 0.5 deg steps")
    if d["geometry_identical_to_paper_commit"] is not True:
        raise SystemExit("sweep geometry is not identical to the paper commit")
    if abs(d["clearance_rule_mm"] - 0.30) > 1e-12:
        raise SystemExit("CLEARANCE is not 0.30 mm")
    if len(d["paper_checks"]) != 11 or not all(p["matches_4dp"] for p in d["paper_checks"]):
        raise SystemExit("the json's paper checks do not all match")
    mins = {}
    for name, (p100, p115, br) in PAPER.items():
        for w, want in (("w100", p100), ("w115", p115)):
            m = float(np.minimum(env(z, w, "sp1", name), env(z, w, "sm1", name)).min())
            row = d["minima"]["%s|%s" % (name, w)]
            if abs(m - row["min_mm"]) > 1e-9:
                raise SystemExit("%s %s: array minimum %.6f differs from the json %.6f"
                                 % (name, w, m, row["min_mm"]))
            if want is not None and abs(round(m, 4) - want) > 1e-9:
                raise SystemExit("%s %s: %.4f differs from the paper's %.4f" % (name, w, m, want))
            if w == "w100" and not br[0] <= m <= br[1]:
                raise SystemExit("%s: %.4f outside the test bracket %r" % (name, m, br))
            mins["%s|%s" % (name, w)] = {"min_mm": m, "side": row["side"], "yaw_deg": row["yaw_deg"],
                                         "rot_deg": row["rot_deg"]}
    lug = {}
    for (w, s), want in R150_LUG.items():
        m = float(env(z, w, s, "rect_r150").min())
        if abs(round(m, 4) - want) > 1e-9:
            raise SystemExit("box 150 deg %s %s: %.4f, expected %.4f" % (w, s, m, want))
        lug["%s|%s" % (w, s)] = m
    for w in ("w100", "w115"):
        for name in SYMMETRIC + (SYMMETRIC_W100 if w == "w100" else ()):
            dev = float(np.max(np.abs(env(z, w, "sp1", name) - env(z, w, "sm1", name))))
            if dev > 1e-6:
                raise SystemExit("%s %s: the two lugs differ by %.2e mm" % (name, w, dev))
    r150_dev = float(np.max(np.abs(env(z, "w100", "sp1", "rect_r150") - env(z, "w100", "sm1", "rect_r150"))))
    if r150_dev < 0.1:
        raise SystemExit("box at 150 deg: the lugs no longer differ")
    # untrimmed stubs (1.00 mm stack, round 2.2 mm crimp, as in the repository test)
    s30, s35 = env(z, "w100", "sp1", "stub3.0_env"), env(z, "w100", "sp1", "stub3.5_env")
    sc = d["stub_checks"]["sp1"]
    idx = [int(np.argmin(np.abs(yaw - t))) for t in TEST_YAWS]
    m_test = float(s30[idx].min())
    if abs(m_test - sc["stub3.0_min_over_test_yaws_mm"]) > 1e-9 or not m_test < 0.30:
        raise SystemExit("3.0 mm stub at the test yaws: %.5f" % m_test)
    if abs(float(s30.min()) - sc["stub3.0_min_all_yaws_mm"]) > 1e-9 or not s30.min() < 0.30:
        raise SystemExit("3.0 mm stub minimum differs from the json")
    contact = s35 <= 1e-9
    first35 = float(yaw[int(np.argmax(contact))])
    if not contact.any() or first35 != 10.0 or not contact[yaw >= first35].all():
        raise SystemExit("3.5 mm stub: contact does not start at 10.0 deg and persist")
    if not sc["stub3.5_overlap_mm3_at_yaw"]["25.0"] > 0.0:
        raise SystemExit("3.5 mm stub does not interpenetrate at +25 deg")
    below = s30 < 0.30
    first30 = float(yaw[int(np.argmax(below))])
    persists30 = bool(below[yaw >= first30].all())
    # section: the nominal minimum, its segment and its plane
    case, row = sec["case"], d["minima"]["nominal|w100"]
    if (case["yaw_deg"] != row["yaw_deg"] or case["side"] != row["side"]
            or abs(case["min_mm"] - row["min_mm"]) > 1e-12 or case["washer_mm"] != 1.0):
        raise SystemExit("section case differs from the nominal minimum")
    (u0, v0), (u1, v1) = sec["segment_uv_mm"]
    seg_len = math.hypot(u1 - u0, v1 - v0)
    if abs(seg_len - row["min_mm"]) > 2e-5 or abs(round(seg_len, 4) - 1.3675) > 1e-9:
        raise SystemExit("section segment length %.6f differs from the minimum" % seg_len)
    if max(abs(x) for x in sec["segment_out_of_plane_mm"]) > 1e-6:
        raise SystemExit("minimum-distance segment leaves the section plane")
    return {
        "minima": mins, "box150_per_lug_mm": lug, "box150_lug_difference_max_mm": r150_dev,
        "stub3.0_min_over_test_yaws_mm": m_test, "stub3.0_min_all_yaws_mm": float(s30.min()),
        "stub3.0_below_rule_from_deg": first30, "stub3.0_below_rule_to_25_deg": persists30,
        "stub3.5_contact_from_deg": first35,
        "stub3.5_overlap_mm3_at_25_deg": sc["stub3.5_overlap_mm3_at_yaw"]["25.0"],
        "section_segment_mm": seg_len,
    }


# ---------------------------------------------------------------------------
# Layout checker: text boxes (rotated where needed), leaders and their crossings
# ---------------------------------------------------------------------------
def _text_poly(t, renderer):
    bb = t.get_window_extent(renderer=renderer)
    rot = t.get_rotation() % 180.0
    if min(rot, abs(rot - 90.0)) < 1e-6 or t.get_ha() != "center" or t.get_va() != "center":
        return np.array([[bb.x0, bb.y0], [bb.x1, bb.y0], [bb.x1, bb.y1], [bb.x0, bb.y1]])
    t.set_rotation(0.0)
    b0 = t.get_window_extent(renderer=renderer)
    t.set_rotation(rot)
    c = np.array([(bb.x0 + bb.x1) / 2.0, (bb.y0 + bb.y1) / 2.0])
    a = math.radians(rot)
    R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    hw, hh = b0.width / 2.0, b0.height / 2.0
    return np.array([c + R @ np.array(p) for p in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))])


def _overlap(A, B, tol):
    for poly in (A, B):
        for i in range(len(poly)):
            e = poly[(i + 1) % len(poly)] - poly[i]
            n = np.array([-e[1], e[0]])
            if not n.any():
                continue
            n = n / np.hypot(*n)
            pa, pb = A @ n, B @ n
            if pa.max() <= pb.min() + tol or pb.max() <= pa.min() + tol:
                return False
    return True


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _inside(poly, p, tol):
    sgn = 1.0 if _cross(poly[0], poly[1], poly[2]) > 0 else -1.0
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if sgn * _cross(a, b, p) / np.hypot(*(b - a)) < tol:
            return False
    return True


def _segments_cross(p1, p2, q1, q2):
    return (_cross(q1, q2, p1) * _cross(q1, q2, p2) < 0) and (_cross(p1, p2, q1) * _cross(p1, p2, q2) < 0)


def layout_problems(fig, leaders, tol_px=0.5):
    from matplotlib.text import Text
    fig.draw_without_rendering()
    r = fig.canvas.get_renderer()
    dpi = fig.dpi
    polys = [(t, _text_poly(t, r)) for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    bad = []
    for i in range(len(polys)):
        for j in range(i + 1, len(polys)):
            if _overlap(polys[i][1], polys[j][1], tol_px):
                bad.append("text overlap: %r / %r" % (polys[i][0].get_text()[:28], polys[j][0].get_text()[:28]))
    for name, own, pts in leaders:
        P = np.asarray(pts, dtype=float) * dpi
        for t, poly in polys:
            if t is own:
                continue
            hit = False
            for a, b in zip(P[:-1], P[1:]):
                n = max(2, int(np.hypot(*(b - a)) / 1.5) + 1)
                if any(_inside(poly, a + s * (b - a), tol_px) for s in np.linspace(0.0, 1.0, n)):
                    hit = True
                    break
            if hit:
                bad.append("leader of %r crosses text %r" % (name[:24], t.get_text()[:24]))
    for i in range(len(leaders)):
        for j in range(i + 1, len(leaders)):
            Pi, Pj = np.asarray(leaders[i][2]), np.asarray(leaders[j][2])
            if any(_segments_cross(a, b, c, e) for a, b in zip(Pi[:-1], Pi[1:]) for c, e in zip(Pj[:-1], Pj[1:])):
                bad.append("leaders cross: %r / %r" % (leaders[i][0][:24], leaders[j][0][:24]))
    return bad


def _closed_ring(points, ccw):
    r = np.asarray(points, dtype=float)
    if np.allclose(r[0], r[-1]):
        r = r[:-1]
    area = 0.5 * float(np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]))
    return r if (area > 0) == ccw else r[::-1]


def _left_crossing(poly, v):
    """Smallest u where the horizontal line at height v meets the polygon boundary."""
    r = np.asarray(poly, dtype=float)
    us = []
    for (ua, va), (ub, vb) in zip(r, np.roll(r, -1, axis=0)):
        if (va - v) * (vb - v) <= 0 and va != vb:
            us.append(ua + (v - va) / (vb - va) * (ub - ua))
    if not us:
        raise SystemExit("no crossing at v = %.3f" % v)
    return min(us)


def main():
    tk = C.setup_style()
    pal = tk.TK_PALETTE
    with open(os.path.join(C.DATA_DIR, "fig08_j16_sweep.json")) as fh:
        d = json.load(fh)
    with open(os.path.join(C.DATA_DIR, "fig08_section.json")) as fh:
        sec = json.load(fh)
    z = np.load(os.path.join(C.DATA_DIR, "fig08_j16_sweep.npz"))
    facts = check(d, sec, z)
    yaw = np.asarray(z["yaw_deg"], dtype=float)

    from matplotlib.patches import PathPatch, Polygon
    from matplotlib.path import Path

    fig = C.manual_figure(W, H)
    over = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    over.set_xlim(0.0, W)
    over.set_ylim(0.0, H)
    over.set_axis_off()
    over.set_zorder(10)          # annotation canvas above the (b) and (c) axes
    # fig.dpi changes after draw_without_rendering (the default save format is pdf, 72 dpi),
    # so every pixel-to-inch conversion below reads fig.dpi at the moment it is used.

    def size(s, fs=7.0, weight="normal"):
        t = over.text(0.0, 0.0, s, fontsize=fs, fontweight=weight)
        bb = t.get_window_extent(renderer=fig.canvas.get_renderer())
        t.remove()
        return bb.width / fig.dpi, bb.height / fig.dpi

    def text(x, y, s, fs=7.0, color=tk.INK, **kw):
        return over.text(x, y, s, fontsize=fs, color=color, **kw)

    leaders = []   # (label, own text artist, polyline in inches)

    def callout(s, xy, off_in):
        xy = (float(xy[0]), float(xy[1]))
        ann = tk.tk_annotate(over, s, xy, offset=(off_in[0] * 72.0, off_in[1] * 72.0), fontsize=7)
        dx, dy = tk.snap_leader(off_in[0] * 72.0, off_in[1] * 72.0)
        leaders.append((s, ann, [(xy[0] + dx / 72.0, xy[1] + dy / 72.0), xy]))
        return ann

    def header(x, letter, desc):
        text(x, YH, letter, fs=8.0, fontweight="bold", ha="left", va="baseline")
        text(x + size(letter, 8.0, "bold")[0] + 0.05, YH, desc, color=tk.SLATEDEEP, ha="left", va="baseline")

    # ------------------------------------------------------------------ (a) polar wedge
    s25, c25 = math.sin(math.radians(YAW)), math.cos(math.radians(YAW))
    ne = np.array([c25, -s25])                      # outward normal of the right edge
    AX = LM + size("0.30 mm")[0] + LEAD_A + (R0 + 0.15) * K * s25
    AX = max(AX, LM + size("clearance")[0] + LEAD_A + (R0 + 0.15) * K * s25)

    def Pa(yw, dd):
        th = np.radians(yw)
        rr = (np.asarray(dd, dtype=float) + R0) * K
        return AX + rr * np.sin(th), AY + rr * np.cos(th)

    th = np.linspace(-YAW, YAW, 251)
    gkw = dict(color=tk.GRID, lw=tk.LINE_WIDTHS_PT["grid"], linestyle=(0, tk.GRID_DASH), zorder=1)
    for dd in (2.0, 4.0, 6.0):
        over.plot(*Pa(th, dd), **gkw)
    for yw in (-20.0, -10.0, 0.0, 10.0, 20.0):
        over.plot(*Pa(np.array([yw, yw]), np.array([0.0, DMAX])), **gkw)
    alert = "#" + tk.TK_PLATE_TONES["alert"][2]
    xo, yo = Pa(th, 0.30)
    xi, yi = Pa(th[::-1], 0.0)
    over.add_patch(Polygon(np.column_stack([np.r_[xo, xi], np.r_[yo, yi]]), closed=True, facecolor="none",
                           edgecolor="none", linewidth=0.0, hatch="//////", hatchcolor=alert, zorder=1.5))
    over.plot(xo, yo, color=alert, lw=0.5, linestyle="-", zorder=1.6)
    xa, ya = Pa(th, DMAX)
    over.add_patch(Polygon(np.column_stack([np.r_[xa, xi], np.r_[ya, yi]]), closed=True, fill=False,
                           edgecolor=tk.SLATEDEEP, linewidth=tk.LINE_WIDTHS_PT["axis"], joinstyle="miter",
                           zorder=2))
    tkw = dict(color=tk.SLATEDEEP, lw=tk.LINE_WIDTHS_PT["tick"], linestyle="-", solid_capstyle="butt", zorder=2)
    a_texts, theta_lab, r_lab = [], {}, []
    for yw in (-20.0, -10.0, 0.0, 10.0, 20.0):
        sn, cs = math.sin(math.radians(yw)), math.cos(math.radians(yw))
        over.plot([AX + ROUT * sn, AX + (ROUT + TL) * sn], [AY + ROUT * cs, AY + (ROUT + TL) * cs], **tkw)
        lab = ("%d\u00b0" % yw) if yw >= 0 else ("\u2212%d\u00b0" % -yw)
        t = text(AX + (ROUT + TL + PAD) * sn, AY + (ROUT + TL + PAD) * cs, lab, color=tk.SLATEDEEP,
                 ha="center", va="bottom")
        theta_lab[yw] = t
        a_texts.append(t)
    for dd in (2.0, 4.0, 6.0, 8.0):
        x0, y0 = Pa(YAW, dd)
        over.plot([x0, x0 + TL * ne[0]], [y0, y0 + TL * ne[1]], **tkw)
        t = text(x0 + (TL + PAD) * ne[0], y0 + (TL + PAD) * ne[1], "%d" % dd, color=tk.SLATEDEEP,
                 ha="left", va="center")
        r_lab.append((dd, t))
        a_texts.append(t)
    renderer = fig.canvas.get_renderer()
    top0 = theta_lab[0.0].get_window_extent(renderer=renderer).y1 / fig.dpi
    a_texts.append(text(AX, top0 + 0.03, "J17 yaw (\u00b0)", fs=8.0, ha="center", va="bottom"))
    ext = 0.0
    for dd, t in r_lab:
        bb = t.get_window_extent(renderer=renderer)
        x0, y0 = Pa(YAW, dd)
        for px in (bb.x0, bb.x1):
            for py in (bb.y0, bb.y1):
                ext = max(ext, (px / fig.dpi - x0) * ne[0] + (py / fig.dpi - y0) * ne[1])
    off = ext + 0.03 + size("clearance d (mm)", 8.0)[1] / 2.0
    xc, yc = Pa(YAW, DC)
    a_texts.append(text(xc + off * ne[0], yc + off * ne[1], "clearance d (mm)", fs=8.0, ha="center",
                        va="center", rotation=90.0 - YAW, rotation_mode="anchor"))

    def trace(arr, **kw):
        over.plot(*Pa(yaw, arr), solid_capstyle="butt", dash_capstyle="butt", solid_joinstyle="round", **kw)

    # The 1.15 mm stack sits about 0.1 mm (about 1.1 pt) inside the 1.00 mm stack everywhere, so its
    # thinner, lighter traces are drawn above the 1.00 mm traces, where they stay visible along their edge.
    trace(env(z, "w100", "sp1", "rect_r150"), color=tk.COBALT, lw=1.2, linestyle="-", zorder=3)
    trace(env(z, "w100", "sm1", "rect_r150"), color=tk.COBALT, lw=1.2, linestyle=DASH_LUG, zorder=3)
    trace(env(z, "w115", "sp1", "rect_r150"), color=LIGHT, lw=LIGHT_LW, linestyle="-", zorder=4)
    trace(env(z, "w115", "sm1", "rect_r150"), color=LIGHT, lw=LIGHT_LW, linestyle=DASH_LUG, zorder=4)
    s30, s35 = env(z, "w100", "sp1", "stub3.0_env"), env(z, "w100", "sp1", "stub3.5_env")
    trace(s30, color=tk.VERMILION, lw=0.6, linestyle="-", zorder=5)
    trace(s35, color=tk.VERMILION, lw=0.6, linestyle="-", zorder=5)

    a_low = []   # callouts below the (b) tick labels: they do not set the (a)/(b) gutter
    a_texts.append(callout("clearance\n0.30 mm", Pa(-YAW, 0.15), (-LEAD_A, 0.0)))
    a_texts.append(callout("3.0 mm stub", Pa(YAW, s30[-1]),
                           (0.18 * math.cos(math.radians(30.0)), 0.18 * math.sin(math.radians(30.0)))))
    a_low.append(callout("3.5 mm stub, d = 0", Pa(14.0, 0.0),
                         (0.14 * math.cos(math.radians(-30.0)), 0.14 * math.sin(math.radians(-30.0)))))

    # key: rows are lugs (solid / dashed), columns are washer stacks (dark / light)
    capk = CAP_H * 7.0 / 72.0
    hdr = ("1.00 mm", "1.15 mm")
    rows = (("s = +1", "-"), ("s = \u22121", DASH_LUG))
    col0 = max(size("washers")[0], max(size(r[0])[0] for r in rows))
    colw = [max(KEY_SW, size(h)[0]) for h in hdr]
    kx0 = AX - (col0 + KEY_GAP + colw[0] + KEY_GAP + colw[1]) / 2.0
    kc = [kx0 + col0 + KEY_GAP + colw[0] / 2.0]
    kc.append(kc[0] + colw[0] / 2.0 + KEY_GAP + colw[1] / 2.0)
    a_low.append(text(kx0, KEY_BL[0], "washers", ha="left", va="baseline"))
    for x, h in zip(kc, hdr):
        a_low.append(text(x, KEY_BL[0], h, ha="center", va="baseline"))
    for (lab, ls), bl in zip(rows, KEY_BL[1:]):
        a_low.append(text(kx0, bl, lab, ha="left", va="baseline"))
        for x, (col, lw) in zip(kc, ((tk.COBALT, 1.2), (LIGHT, LIGHT_LW))):
            over.plot([x - KEY_SW / 2.0, x + KEY_SW / 2.0], [bl + capk / 2.0] * 2, color=col, lw=lw,
                      linestyle=ls, solid_capstyle="butt", dash_capstyle="butt", zorder=4)

    # ------------------------------------------------------------------ (c) placement
    CW, CH = (U1 - U0) * SC, (V1 - V0) * SC
    CX0 = W - RM - CW

    def c_in(u, v):
        return CX0 + (u - U0) * SC, CY0 + (v - V0) * SC

    parts = sec["parts"]
    seg = np.asarray(sec["segment_uv_mm"], dtype=float)
    ring1 = np.asarray(parts["wrist_ring"][0]["outer"], dtype=float)
    lug_uv = (U0 + 0.12, -1.2)
    if not Path(ring1).contains_point(lug_uv):
        raise SystemExit("lug anchor is not on the wrist_ring section")
    c_calls = [
        ("hand mount", (_left_crossing(parts["wrist_hand_mount"][0]["outer"], 6.0), 6.0)),
        ("d = %.4f mm" % facts["section_segment_mm"], tuple(seg.mean(axis=0))),
        ("1.0 mm stub", (_left_crossing(parts["stub_1.0"][0]["outer"], 3.7), 3.7)),
        ("crimp\n2.3 \u00d7 1.5 mm", (_left_crossing(parts["crimp_nominal"][0]["outer"], 2.1), 2.1)),
        ("washer stack\n1.00 mm", (_left_crossing(parts["washer_pair"][0]["outer"], 0.6), 0.6)),
        ("wrist_ring lug", lug_uv),
    ]
    x_col = CX0 - 0.06
    c_left = x_col - max(size(s)[0] for s, _ in c_calls)

    # ------------------------------------------------------------------ (b) placement
    def yb(v):
        return BY0 + (v - BYLIM[0]) / (BYLIM[1] - BYLIM[0]) * BH

    curves = {name: np.minimum(env(z, "w100", "sp1", name), env(z, "w100", "sm1", name)) for name, _, _ in SERIES}
    ends = [yb(curves[name][-1]) for name, _, _ in SERIES]
    lab_y = tk.spread_labels(ends, LABEL_GAP)
    dmax = max(abs(a - b) for a, b in zip(lab_y, ends))
    x_lab = c_left - GUT - max(size(lab)[0] for _, _, lab in SERIES)
    x_end = x_lab - 0.025
    x_right = x_end - 0.03 - dmax - 0.03 - 0.02

    bx = fig.add_axes([2.5 / W, BY0 / H, 1.0 / W, BH / H], facecolor="none")
    merged = []
    for lo, hi in sorted({v[2] for v in PAPER.values()}):
        if merged and lo <= merged[-1][1] + 1e-9:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    t1 = "#" + tk.TK_PLATE_TONES["neutral"][1]
    for lo, hi in merged:
        bx.axhspan(lo, hi, facecolor=t1, edgecolor="none", linewidth=0.0, zorder=0.5)
    for name, col, _ in SERIES:
        bx.plot(yaw, curves[name], color=pal[col], lw=tk.LINE_WIDTHS_PT["data"], linestyle=tk.linestyle_for(col),
                solid_capstyle="butt", dash_capstyle="butt", zorder=3)
    bx.set_xlim(*BXLIM)
    bx.set_ylim(*BYLIM)
    bx.set_xticks([15, 20, 25])
    bx.set_yticks([0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5])
    bx.set_yticklabels(["%.1f" % v for v in (0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5)])
    bx.minorticks_off()
    bx.grid(False)
    bx.set_xlabel("J17 yaw (\u00b0)")
    bx.set_ylabel("clearance d (mm)")
    bx.text(BXLIM[0] + 0.15, (BYLIM[0] + merged[0][0]) / 2.0, "test brackets", fontsize=7, color=tk.SLATEDEEP,
            ha="left", va="center")

    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    tick_bottom = min(t.get_window_extent(renderer=renderer).y0 for t in bx.get_yticklabels()) / fig.dpi
    a_right = Pa(YAW, DMAX)[0] + TL * ne[0]
    for t in a_texts:
        bb = t.get_window_extent(renderer=renderer)
        a_right = max(a_right, bb.x1 / fig.dpi)
    for t in a_low:
        bb = t.get_window_extent(renderer=renderer)
        if bb.y1 / fig.dpi > tick_bottom - 0.03:
            a_right = max(a_right, bb.x1 / fig.dpi)
    tb, ab = bx.get_tightbbox(renderer), bx.get_window_extent(renderer=renderer)
    BX0 = a_right + GUT + (ab.x0 - tb.x0) / fig.dpi
    BW = x_right - BX0
    if BW < MIN_BW:
        raise SystemExit("panel (b) is only %.3f in wide" % BW)
    bx.set_position([BX0 / W, BY0 / H, BW / W, BH / H])
    for (name, col, lab), ye, yl in zip(SERIES, ends, lab_y):
        dy = yl - ye
        xs = x_right + 0.02
        pts = [(xs, ye), (x_end, yl)] if abs(dy) < 1e-9 else \
            [(xs, ye), (xs + 0.03, ye), (xs + 0.03 + abs(dy), yl), (x_end, yl)]
        over.plot(*zip(*pts), color=tk.SLATEDEEP, lw=tk.LINE_WIDTHS_PT["leader"], linestyle="-",
                  solid_joinstyle="miter", solid_capstyle="butt", zorder=3)
        leaders.append((lab, text(x_lab, yl, lab, ha="left", va="center"), pts))

    # ------------------------------------------------------------------ (c) section detail
    cx = fig.add_axes([CX0 / W, CY0 / H, CW / W, CH / H])
    cx.set_xlim(U0, U1)
    cx.set_ylim(V0, V1)
    cx.set_axis_off()
    cap = "#" + tk.TK_PLATE_TONES["cap"][0]
    for name in ("wrist_ring", "wrist_hand_mount", "washer_pair", "crimp_nominal", "stub_1.0"):
        for face in parts[name]:
            verts, codes = [], []
            rings = [_closed_ring(face["outer"], True)] + [_closed_ring(h, False) for h in face.get("holes", [])]
            for r_ in rings:
                verts += [tuple(p) for p in r_] + [tuple(r_[0])]
                codes += [Path.MOVETO] + [Path.LINETO] * (len(r_) - 1) + [Path.CLOSEPOLY]
            cx.add_patch(PathPatch(Path(verts, codes), facecolor=cap, edgecolor=tk.INK,
                                   linewidth=tk.LINE_WIDTHS_PT["silhouette"], joinstyle="miter", zorder=2))
    cx.plot(seg[:, 0], seg[:, 1], color=pal["amber"], lw=1.2, linestyle="-", solid_capstyle="butt", zorder=4)
    cx.plot(seg[:, 0], seg[:, 1], linestyle="none", marker="o", ms=2.2, mew=0.0, color=pal["amber"], zorder=4)
    for s, (u, v) in c_calls:
        x, y = c_in(u, v)
        callout(s, (x, y), (x_col - x, 0.0))
    xb0, yb0 = c_in(SCALE_BAR[0], SCALE_BAR[2])
    xb1 = c_in(SCALE_BAR[1], SCALE_BAR[2])[0]
    if abs((xb1 - xb0) - 1.0 * SC) > 1e-9:
        raise SystemExit("scale bar is not 1 mm")
    over.plot([xb0, xb1], [yb0, yb0], color=tk.INK, lw=1.2, linestyle="-", solid_capstyle="butt", zorder=4)
    for xe in (xb0, xb1):
        over.plot([xe, xe], [yb0 - 1.5 / 72.0, yb0 + 1.5 / 72.0], color=tk.INK, lw=0.6, linestyle="-",
                  solid_capstyle="butt", zorder=4)
    text((xb0 + xb1) / 2.0, yb0 + 3.0 / 72.0, "1 mm", ha="center", va="bottom")

    # ------------------------------------------------------------------ headers
    header(LM, "(a)", "box 3.0 \u00d7 2.2 mm sampled at 150\u00b0")
    header(BX0, "(b)", "1.00 mm washers, minimum over s = \u00b11")
    header(c_left, "(c)", "section detail, s = +1, yaw %.1f\u00b0" % sec["case"]["yaw_deg"])

    # ------------------------------------------------------------------ checks and output
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    yl_bb, ax_bb = bx.yaxis.label.get_window_extent(renderer=renderer), bx.get_window_extent(renderer=renderer)
    if yl_bb.y0 < ax_bb.y0 - 2 or yl_bb.y1 > ax_bb.y1 + 2:
        raise SystemExit("(b) y label is longer than its axes")
    bad = layout_problems(fig, leaders)
    if bad:
        if os.environ.get("P09_DRAFT"):
            print("DRAFT layout problems:\n  " + "\n  ".join(bad))
        else:
            raise SystemExit("layout problems:\n  " + "\n  ".join(bad))
    C.assert_text_inside(fig)
    paths = C.save(fig, STEM, dpi=600)

    layout = {"width_in": W, "height_in": H, "dpi_png": 600,
              "a_apex_in": [round(AX, 4), AY], "a_outer_radius_in": ROUT, "a_in_per_mm": round(K, 5),
              "a_d_zero_offset_mm": R0,
              "b_axes_in": [round(BX0, 4), BY0, round(BW, 4), BH], "b_xlim_deg": list(BXLIM),
              "b_ylim_mm": list(BYLIM),
              "c_window_in": [round(CX0, 4), CY0, round(CW, 4), round(CH, 4)], "c_window_mm": [U0, U1, V0, V1],
              "c_in_per_mm": SC}
    prov = {
        "figure_type": "data (computed from repository geometry and code) with a section detail plate (c)",
        "sources": d["sources"] + [
            C.paper_source("sections/06_verification.tex",
                           "fig08 caption (panels a-c); Table tab07_j16_sweep values, 1.15 mm column, R14 CI "
                           "brackets and the untrimmed-stub failure checks"),
        ],
        "data": ["figures/data/fig08_j16_sweep.npz", "figures/data/fig08_j16_sweep.json",
                 "figures/data/fig08_section.json"],
        "data_command": d["command"],
        "method": (
            "Distances: exact OCCT BRepExtrema_DistShapeShape between the lug stack (washer stack as a solid "
            "4.0 mm disc of the stack thickness, crimp envelope, 0.8 mm wire stub of the trimmed 1.0 mm length "
            "unless noted) on each wrist_ring lug s = +1/-1 and wrist_hand_mount turned about +Y by the J17 "
            "yaw, on a 0.5 deg grid over -25..25 deg; an envelope value is the minimum over its washer, crimp "
            "and stub members (data json). (a) draws yaw at its true angle and d radially, d = 0 being 2.5 mm "
            "from the apex; it shows the 3.0 x 2.2 mm box sampled at 150 deg because it is the only tabulated "
            "envelope whose lugs differ (the nominal, round, full-rotation stadium, aligned boxes and box at "
            "90 deg are lug-symmetric to 1e-6 mm, checked), for the 1.00 mm stack (cobalt, 1.2 pt) and the "
            "1.15 mm stack (lighter cobalt from the house sequential ramp, 0.6 pt, drawn above the 1.00 mm "
            "traces because it runs about 0.1 mm inside them everywhere), solid s = +1 and dashed "
            "s = -1. The untrimmed 3.0 mm and 3.5 mm stubs follow the repository failure check (round 2.2 mm "
            "crimp, 1.00 mm stack); they are identical on both lugs and drawn once. The 3.5 mm stub is in "
            "contact (d = 0) from +10.0 deg to +25 deg and interpenetrates at +25 deg; the 3.0 mm stub is below "
            "0.30 mm from the first grid yaw recorded in checks. The CLEARANCE band d < 0.30 mm is hatched in "
            "the alert tint E6906D (vermilion family). (b) plots the 1.00 mm stack, minimum over the two "
            "lugs, for the six envelopes of Table tab07 against the R14 CI brackets as neutral grey bands "
            "(the overlapping 1.01-1.03 and 1.02-1.04 brackets merge into one band); every minimum falls "
            "inside its bracket (checked). The cycle skips vermilion, which is reserved for the rule and its "
            "violations. The full-rotation stadium minimum at 1.15 mm (1.0816 mm) is tied between rot 60 deg "
            "on s = +1 (stored in the json) and rot 120 deg on s = -1 (the paper's footnote): the two are the "
            "same configuration under the C2 symmetry that swaps the lugs. (c) is the plane through the stack "
            "axis and the mount's closest point at the nominal 1.00 mm minimum (s = +1, yaw 20.5 deg), cut "
            "from the B-Rep solids (BRepAlgoAPI_Common with a planar face); the minimum-distance segment runs "
            "from the stub's top corner to the mount and lies in the plane."),
        "checks": dict(facts, paper_checks=d["paper_checks"],
                       geometry_identical_to_paper_commit=d["geometry_identical_to_paper_commit"]),
        "numbers": [
            {"printed": "CLEARANCE 0.30 mm", "value": d["clearance_rule_mm"], "class": "repository constant",
             "anchor": "sections/06_verification.tex fig08 caption and tab07 caption"},
            {"printed": "box 3.0 \u00d7 2.2 mm sampled at 150\u00b0", "class": "envelope definition",
             "anchor": "tab07 row: 3.0 x 2.2 mm box sampled at rot = 150 deg"},
            {"printed": "washers 1.00 mm / 1.15 mm", "class": "stack thicknesses",
             "anchor": "tab07 columns; cad/parameters.py WRIST_WASHER_T = 1.0"},
            {"printed": "3.0 mm stub; 3.5 mm stub, d = 0", "class": "computed; matches tex",
             "value": {"stub3.0_min_over_test_yaws_mm": facts["stub3.0_min_over_test_yaws_mm"],
                       "stub3.5_contact_from_deg": facts["stub3.5_contact_from_deg"]},
             "anchor": "tab07 failure checks (< 0.30 mm; collision)"},
        ] + [
            {"printed": lab, "class": "envelope label", "value_1p00_mm": round(facts["minima"][name + "|w100"]
                                                                               ["min_mm"], 4),
             "anchor": "tab07 row: %s" % ROW_TEXT[name]} for name, _, lab in SERIES
        ] + [
            {"printed": "d = %.4f mm" % facts["section_segment_mm"], "value": facts["section_segment_mm"],
             "class": "computed; matches tex", "anchor": "tab07 nominal, 1.00 mm stack: 1.3675"},
            {"printed": "yaw %.1f\u00b0" % sec["case"]["yaw_deg"], "value": sec["case"]["yaw_deg"],
             "class": "computed (yaw of the nominal minimum, data json); not stated in the tex"},
            {"printed": "1.0 mm stub", "class": "repository constant",
             "anchor": "cad/parameters.py WRIST_PITCH_STUB_MAX_MM = 1.0"},
            {"printed": "crimp 2.3 \u00d7 1.5 mm", "class": "envelope definition", "anchor": "tab07 nominal row"},
            {"printed": "washer stack 1.00 mm", "class": "repository constant",
             "anchor": "cad/parameters.py WRIST_WASHER_T = 1.0"},
            {"printed": "1 mm (scale bar)", "class": "drawing scale", "value": SC, "unit": "in per mm"},
        ],
        "colours": {"box150_1.00mm": tk.COBALT, "box150_1.15mm": LIGHT, "stubs": tk.VERMILION,
                    "clearance_hatch": alert, "brackets": t1, "section_cap": cap, "segment": pal["amber"],
                    "b_series": {name: pal[col] for name, col, _ in SERIES}},
        "layout": layout,
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(p, C.PAPER_DIR) for p in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)

    pl = sec["plane"]
    plate = {
        "panel": "c",
        "type": "P4",
        "view": "section",
        "projection": "orthographic (true lengths in the section plane)",
        "camera": {
            "projection": "orthographic",
            "direction": pl["normal"],
            "up": pl["e_v_stack_axis"],
            "fovy_deg": None,
        },
        "honesty": "digital section of repository B-Rep geometry; not a photograph",
        "section_plane": {"origin_mm": pl["origin_mm"], "normal": pl["normal"], "e_u": pl["e_u"],
                          "e_v": pl["e_v_stack_axis"], "note": pl["note"], "frame": sec["frame"]},
        "pose": {"J17_yaw_deg": sec["case"]["yaw_deg"], "lug": sec["case"]["side"],
                 "J16_pitch": "not needed: wrist_ring and wrist_hand_mount differ by R_y(q17) only",
                 "recorded": "yaw of the nominal 1.00 mm minimum on the 0.5 deg sweep grid"},
        "parts": [
            {"name": "wrist_ring", "source": "cad/wrist.py wrist_ring()", "faces": len(parts["wrist_ring"])},
            {"name": "wrist_hand_mount", "source": "cad/wrist.py wrist_hand_mount(), turned about +Y by the yaw",
             "faces": len(parts["wrist_hand_mount"])},
            {"name": "washer stack", "source": "test builder: solid disc, WRIST_WASHER_OD x 1.00 mm",
             "faces": len(parts["washer_pair"])},
            {"name": "crimp", "source": "test builder: nominal 2.3 x 1.5 mm stadium, 2.2 mm long",
             "faces": len(parts["crimp_nominal"])},
            {"name": "stub", "source": "test builder: 0.8 mm wire, WRIST_PITCH_STUB_MAX_MM = 1.0",
             "faces": len(parts["stub_1.0"])},
        ],
        "sources": d["sources"],
        "tones": {"cap": cap, "outline": tk.INK},
        "lights": {"note": "not applicable: flat cap faces drawn as vector paths"},
        "edges": {"section_outline_pt": tk.LINE_WIDTHS_PT["silhouette"]},
        "window_mm": [U0, U1, V0, V1],
        "detail": "cropped section detail (the caption should say 'detail')",
        "scale_in_per_mm": SC,
        "scale_bar_mm": 1.0,
        "segment_uv_mm": sec["segment_uv_mm"],
        "segment_mm": facts["section_segment_mm"],
        "output": {
            "width_in": W,
            "height_in": H,
            "dpi": 600,
            "supersample": 1,
            "formats": ["pdf", "png"],
            "pdf_detail": "vector paths",
        },
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(extra=("cadquery", "OCP")),
    }
    C.assert_no_abs_paths(plate)
    C.write_plate_sidecar(STEM, plate)
    print("ok", paths, "BW %.3f in" % BW, "first 3.0 stub yaw below rule %.1f" % facts["stub3.0_below_rule_from_deg"])


if __name__ == "__main__":
    main()
