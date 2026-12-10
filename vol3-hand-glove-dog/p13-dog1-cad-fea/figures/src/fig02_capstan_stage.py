"""Fig. 2: the 9.6:1 capstan stage.

(a) To-scale planar drawing of a pitch large drum and its small drum: the rim and hub of the
229.25 deg pitch sector with the 159.25 deg ab/ad sector ends dashed, the rope on both rope
circles and the two free strands, the 80.95 mm centre distance with its 1.0 mm running gap, the
39.626 deg tangent-point angle and the 51.6 mm free strand; the small drum is seen in the rope
plane (far flange behind the rope). Beside it, full-size upper half-sections of small drums A and
B cut through the drum axis from the committed STLs, with the 304 stainless sleeve and the five
rope wraps. (b) Paired strand tensions of the four structural load states and their joint torques.
Data: figures/data/fig02_capstan.json (cad/parameters.py, cad/build_carrier.py and
stl/capstan_small_drum_{a,b}.stl at dog1@27fecef). The large drum's web holes, bearing seat,
crank-bolt inserts and jackscrew rope terminations, and the shafts, are not drawn.
"""
import sys

sys.dont_write_bytecode = True
import _common as C  # noqa: E402

import math  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")

import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle, Wedge  # noqa: E402
from matplotlib.text import Annotation, Text  # noqa: E402

W, H = 6.5, 3.3
MARGIN = 0.06            # canvas margin (in)
SCALE_BAR_LW = 1.2       # pt, cad_plate_spec section 9

# (a) planar view: equal scale, mm data.
S = 0.0158               # in per mm
PX0, PX1 = -72.5, 97.0
PY0, PY1 = -90.0, 98.0
# (a) inset: full size (1:1), mm data (z along the drum axis, r radial).
SI = 1.0 / 25.4
IZ0, IZ1 = -2.5, 43.0
IY0, IY1 = -14.0, 63.0
Y_A, Y_B = 38.0, 4.0     # drum axes in inset data
# (b) bars: x in N, y in inches.
X_B = 4.83               # left edge of the bar axes (in)

ABAD_RANGE_DEG = 30.0    # +/- hip ab/ad (cad/parameters.py:30)
ABAD_FIXED_LAND_DEG = 5.0  # fixed-end land past the -30 deg tangent (cad/parameters.py:176)
PITCH_RANGE_DEG = 60.0   # +/- crank range (cad/parameters.py:31-32)
STATE_NAMES = {"pre": "Preload", "work+": "Working", "32+": "Hard landing",
               "0+": "Slack-out landing"}


def arc_xy(r, a0, a1, cx=0.0, cy=0.0, step=0.5):
    n = max(2, int(math.ceil(abs(a1 - a0) / step)) + 1)
    t = np.radians(np.linspace(a0, a1, n))
    return cx + r * np.cos(t), cy + r * np.sin(t)


def main():
    C.style()
    P, T, LW, FS, tk = C.P, C.T, C.LW, C.FS, C.tk
    tone = {k: "#" + T[k[:-1]][int(k[-1])] for k in ("neutral0", "neutral1", "metal1", "metal2")}
    cap = "#" + T["cap"][0]
    chain = (0, (6.0, 1.5, 1.2, 1.5))
    texts = []

    d = C.read_json(C.DATA_DIR / "fig02_capstan.json")
    prm = {k: v["value"] for k, v in d["params"].items()}
    der = d["derived"]
    r_l, r_s = der["r_large_eff_mm"], der["r_small_eff_mm"]
    r_rim, band = prm["LARGE_DRUM_RIM_R"], prm["LARGE_DRUM_RIM_BAND"]
    r_hub, land = prm["LARGE_DRUM_HUB_D"] / 2.0, prm["LARGE_DRUM_ANCHOR_LAND_DEG"]
    cd, phi = prm["CAPSTAN_CENTRE_DIST"], prm["CAPSTAN_TANGENT_DEG"]
    sec_p, sec_a = prm["PITCH_DRUM_SECTOR_DEG"], prm["ABAD_DRUM_SECTOR_DEG"]
    r_fl, r_core = prm["SMALL_DRUM_FLANGE_D"] / 2.0, prm["SMALL_DRUM_CORE_D"] / 2.0
    r_so, r_si = prm["SMALL_DRUM_B_SLEEVE_OD"] / 2.0, prm["SMALL_DRUM_B_SLEEVE_ID"] / 2.0
    rope_r, pitch, wraps = prm["ROPE_DIAMETER"] / 2.0, prm["ROPE_GROOVE_PITCH"], prm["SMALL_DRUM_WRAPS"]

    # Geometry and load checks against the extracted parameters.
    assert abs(2 * r_l - prm["CAPSTAN_LARGE_DRUM_D_EFF"]) < 1e-9
    assert abs(2 * r_s - prm["CAPSTAN_SMALL_DRUM_D_EFF"]) < 1e-9
    assert abs(prm["CAPSTAN_LARGE_DRUM_D_EFF"] / prm["CAPSTAN_SMALL_DRUM_D_EFF"] - prm["CAPSTAN_RATIO"]) < 1e-9
    assert abs(cd - (r_rim + r_fl + prm["CAPSTAN_RUNNING_GAP"])) < 1e-9
    assert abs(math.degrees(math.acos((r_l - r_s) / cd)) - phi) < 1e-5
    strand = math.sqrt(cd ** 2 - (r_l - r_s) ** 2)
    assert abs(strand - der["free_strand_mm"]) < 1e-3
    assert abs(sec_p - (2 * PITCH_RANGE_DEG + 2 * phi + 2 * land)) < 1e-5
    assert abs(sec_a - (2 * ABAD_RANGE_DEG + 2 * phi + land + ABAD_FIXED_LAND_DEG)) < 1e-5
    t_max = prm["MOTOR_TESTED_TORQUE_NM"] * prm["CAPSTAN_RATIO"] * prm["CAPSTAN_EFFICIENCY"]
    assert abs(t_max - der["t_max_nm"]) < 1e-9 and abs(t_max - 9.4176) < 1e-9
    states = d["tension_states"]
    for st in states:
        assert abs((st["t1_n"] - st["t2_n"]) * r_l / 1000.0 - st["torque_large_nm"]) < 1e-9
        assert STATE_NAMES[st["state"]].lower().startswith(st["label"].split(" (")[0])

    fig, ax0 = tk.tk_figure(width="wide", height=H)
    fig.set_layout_engine("none")
    ax0.remove()

    def text(ax, x, y, s, **kw):
        t = ax.text(x, y, s, **kw)
        texts.append(t)
        return t

    def line(ax, x, y, color, lw, ls="-", z=2, **kw):
        ax.plot(x, y, color=color, lw=lw, ls=ls, solid_capstyle="butt", dash_capstyle="butt",
                zorder=z, **kw)

    def fill(ax, patch, z):
        patch.set_zorder(z)
        ax.add_patch(patch)

    def arrowhead(ax, tip, u, mm_per_pt, z=6):
        u = np.asarray(u, float) / np.hypot(*u)
        n = np.array([-u[1], u[0]])
        tip = np.asarray(tip, float)
        base = tip - 3.0 * mm_per_pt * u
        w = 0.85 * mm_per_pt
        fill(ax, Polygon([tip, base + w * n, base - w * n], closed=True, facecolor=P["slatedeep"],
                         edgecolor=P["slatedeep"], lw=0.0), z)

    def dim(ax, p0, p1, mm_per_pt):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        line(ax, [p0[0], p1[0]], [p0[1], p1[1]], P["slatedeep"], LW["leader"], z=6)
        arrowhead(ax, p0, p0 - p1, mm_per_pt)
        arrowhead(ax, p1, p1 - p0, mm_per_pt)

    def callout(ax, s, xy, angle, length_pt):
        a = math.radians(angle)
        ann = tk.tk_annotate(ax, s, xy, offset=(length_pt * math.cos(a), length_pt * math.sin(a)),
                             fontsize=FS["tick"])
        ann.set_zorder(7)
        texts.append(ann)
        return ann

    def scale_bar(ax, x1, y, length, mm_per_pt, label):
        x0 = x1 - length
        line(ax, [x0, x1], [y, y], P["ink"], SCALE_BAR_LW, z=6)
        tick = 1.5 * mm_per_pt
        for x in (x0, x1):
            line(ax, [x, x], [y - tick, y + tick], P["ink"], 0.6, z=6)
        text(ax, 0.5 * (x0 + x1), y + tick + 0.8 * mm_per_pt, label, ha="center", va="bottom",
             fontsize=FS["tick"], color=P["ink"])

    # ------------------------------------------------------------------ (a) planar view
    wa, ha = (PX1 - PX0) * S, (PY1 - PY0) * S
    y_top = H - MARGIN
    axp = fig.add_axes([MARGIN / W, (y_top - ha) / H, wa / W, ha / H])
    axp.set_xlim(PX0, PX1)
    axp.set_ylim(PY0, PY1)
    axp.set_axis_off()
    axp.patch.set_visible(False)
    mpp = 1.0 / (72.0 * S)            # mm per point in the planar view
    half = sec_p / 2.0

    # Large drum: hub circle unioned with the rim and web sector, faces flat, outline on top.
    xr, yr = arc_xy(r_rim, half, -half)
    xh, yh = arc_xy(r_hub, -half, half - 360.0)
    sil = np.column_stack([np.concatenate([xr, xh, xr[:1]]), np.concatenate([yr, yh, yr[:1]])])
    fill(axp, Polygon(sil, closed=True, facecolor=tone["neutral0"], edgecolor=tone["neutral0"],
                      lw=0.0), 1)
    fill(axp, Wedge((0.0, 0.0), r_rim, -half, half, width=band, facecolor=tone["neutral1"],
                    edgecolor=tone["neutral1"], lw=0.0), 1.1)
    fill(axp, Circle((0.0, 0.0), r_hub, facecolor=tone["neutral1"], edgecolor=tone["neutral1"],
                     lw=0.0), 1.1)
    line(axp, *arc_xy(r_rim - band, -half, half), P["slatedeep"], LW["crease"], z=1.5)
    line(axp, *arc_xy(r_hub, -half, half), P["slatedeep"], LW["crease"], z=1.5)
    line(axp, sil[:, 0], sil[:, 1], P["ink"], LW["silhouette"], z=2,
         solid_joinstyle="miter")

    # Ab/ad sector ends (dashed): the 5 deg fixed land is on the -30 deg side.
    a_lo = -(phi + ABAD_RANGE_DEG + ABAD_FIXED_LAND_DEG)
    a_hi = a_lo + sec_a
    for a in (a_lo, a_hi):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        line(axp, [r_hub * c, r_rim * c], [r_hub * s_, r_rim * s_], P["slate"], LW["crease"],
             ls=tk.linestyle_for("slate"), z=2.5)

    # Small drum seen in the rope plane: far flange behind the rope, sleeve, bore (shaft not drawn).
    fill(axp, Circle((cd, 0.0), r_fl, facecolor=tone["neutral1"], edgecolor=P["ink"],
                     lw=LW["silhouette"]), 3)
    fill(axp, Wedge((cd, 0.0), r_so, 0.0, 360.0, width=r_so - r_si, facecolor=tone["metal1"],
                    edgecolor=P["slatedeep"], lw=LW["crease"]), 3.2)
    fill(axp, Circle((cd, 0.0), r_si, facecolor=P["paper"], edgecolor=P["slatedeep"],
                     lw=LW["crease"]), 3.3)

    # Rope: both rope circles' wrapped arcs and the two free strands (tangent points at +/- phi).
    cphi, sphi = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    for sgn in (1.0, -1.0):
        line(axp, *arc_xy(r_l, sgn * phi, sgn * half), P["cobalt"], LW["data"], z=4,
             solid_joinstyle="round")
        line(axp, [r_l * cphi, cd + r_s * cphi], [sgn * r_l * sphi, sgn * r_s * sphi],
             P["cobalt"], LW["data"], z=4)
    line(axp, *arc_xy(r_s, 0.0, 360.0, cx=cd), P["cobalt"], LW["data"], z=4)

    # Centre lines.
    line(axp, [-r_hub - 5.0, cd + r_fl + 4.0], [0.0, 0.0], P["slate"], LW["leader"], ls=chain, z=4.5)
    line(axp, [0.0, 0.0], [-r_hub - 5.0, r_hub + 5.0], P["slate"], LW["leader"], ls=chain, z=4.5)
    line(axp, [cd, cd], [-r_fl - 2.5, r_fl + 2.5], P["slate"], LW["leader"], ls=chain, z=4.5)

    # Centre distance, dimensioned above the drums.
    y_d = 77.0
    line(axp, [0.0, 0.0], [r_rim + 2.0, y_d + 2.5], P["slatedeep"], LW["leader"], z=6)
    line(axp, [cd, cd], [r_fl + 3.5, y_d + 2.5], P["slatedeep"], LW["leader"], z=6)
    dim(axp, (0.0, y_d), (cd, y_d), mpp)
    text(axp, cd / 2.0, y_d + 1.6, "%.2f mm centre distance" % cd, ha="center", va="bottom",
         fontsize=FS["tick"], color=P["ink"])
    text(axp, cd - 2.0, y_d - 1.6, "%.1f mm running gap" % prm["CAPSTAN_RUNNING_GAP"],
         ha="right", va="top", fontsize=FS["tick"], color=P["slatedeep"])

    # Tangent-point angle from the line of centres.
    line(axp, [0.0, r_l * cphi], [0.0, r_l * sphi], P["slate"], LW["leader"], z=4.5)
    r_arc = 33.0
    line(axp, *arc_xy(r_arc, 0.0, phi), P["slatedeep"], LW["leader"], z=6)
    arrowhead(axp, (r_arc, 0.0), (0.0, -1.0), mpp)
    arrowhead(axp, (r_arc * cphi, r_arc * sphi), (-sphi, cphi), mpp)
    a_lab = math.radians(0.5 * phi)
    text(axp, (r_arc + 3.0) * math.cos(a_lab), (r_arc + 3.0) * math.sin(a_lab),
         "%.3f\u00b0" % phi, ha="left", va="center", fontsize=FS["tick"], color=P["ink"])

    # Free strand, dimensioned along the lower strand.
    u = np.array([cd + r_s * cphi - r_l * cphi, -r_s * sphi + r_l * sphi])
    u /= np.hypot(*u)
    nrm = np.array([u[1], -u[0]])            # away from both drums
    p_l = np.array([r_l * cphi, -r_l * sphi])
    p_s = np.array([cd + r_s * cphi, -r_s * sphi])
    off = 8.0
    t_out = 0.0                               # extension line from the small drum starts past the flange
    while np.hypot(*(p_s + t_out * nrm - np.array([cd, 0.0]))) < r_fl + 1.2:
        t_out += 0.05
    for p, t0 in ((p_l, 1.5), (p_s, t_out)):
        q0, q1 = p + t0 * nrm, p + (off + 2.0) * nrm
        line(axp, [q0[0], q1[0]], [q0[1], q1[1]], P["slatedeep"], LW["leader"], z=6)
    dim(axp, p_l + off * nrm, p_s + off * nrm, mpp)
    mid = 0.5 * (p_l + p_s) + (off + 4.2) * nrm
    t = text(axp, mid[0], mid[1], "%.1f mm" % strand, ha="center", va="center",
             fontsize=FS["tick"], color=P["ink"], rotation=math.degrees(math.atan2(u[1], u[0])),
             rotation_mode="anchor")

    # Callouts: rim and effective diameter, pitch sector end, ab/ad sector end.
    a_rim = math.radians(104.0)
    callout(axp, "Rim R %.1f mm\n\u00d8%.1f mm\neffective" % (r_rim, 2 * r_l),
            (r_rim * math.cos(a_rim), r_rim * math.sin(a_rim)), 120.0, 13.2 / mpp)
    y_p = -45.0
    x_p = y_p / math.tan(math.radians(-half))
    callout(axp, "%.2f\u00b0\npitch sector" % sec_p, (x_p, y_p), 180.0, 14.0 / mpp)
    a = math.radians(a_lo)
    callout(axp, "%.2f\u00b0\nab/ad sector" % sec_a, (r_rim * math.cos(a), r_rim * math.sin(a)),
            210.0, 22.6 / mpp)

    scale_bar(axp, 90.0, -80.0, 20.0, mpp, "20 mm")

    # ------------------------------------------------------------------ (a) inset half-sections
    wi, hi = (IZ1 - IZ0) * SI, (IY1 - IY0) * SI
    x_i = MARGIN + wa + 0.10
    axi = fig.add_axes([x_i / W, (y_top - hi) / H, wi / W, hi / H])
    axi.set_xlim(IZ0, IZ1)
    axi.set_ylim(IY0, IY1)
    axi.set_axis_off()
    axi.patch.set_visible(False)
    mpi = 25.4 / 72.0                  # mm per point at full size
    rope_z, core_span = {}, {}
    for name, y0 in (("A", Y_A), ("B", Y_B)):
        loop = np.asarray(d["sections"][name]["loops_zx_mm"][0], float)
        assert (loop[:, 1] <= 1e-9).all()          # the -x half: no set-screw clearance hole
        z, r = loop[:, 0], -loop[:, 1]
        length = prm["SMALL_DRUM_%s_LENGTH" % name]
        assert abs(z.min()) < 1e-6 and abs(z.max() - length) < 1e-6
        assert abs(r.max() - r_fl) < 0.02 and abs(r.min() - r_so) < 0.01
        core = z[np.abs(r - r_core) < 0.05]
        z_c0, z_c1 = core.min(), core.max()
        assert abs((z_c1 - z_c0) - wraps * pitch) < 1e-3
        far = z[(np.abs(r - r_fl) < 0.05) & (z > z_c1 - 1e-6)]
        core_span[name] = (z_c0, far.min(), far.max())
        fill(axi, Polygon(np.column_stack([z, y0 + r]), closed=True, facecolor=cap,
                          edgecolor=P["ink"], lw=LW["silhouette"], joinstyle="miter"), 3)
        fill(axi, Rectangle((0.0, y0 + r_si), length, r_so - r_si, facecolor=tone["metal2"],
                            edgecolor=P["ink"], lw=LW["silhouette"], joinstyle="miter"), 3.1)
        rope_z[name] = [z_c0 + pitch * (k + 0.5) for k in range(int(wraps))]
        for zc in rope_z[name]:
            fill(axi, Circle((zc, y0 + r_s), rope_r, facecolor=P["cobalt"], edgecolor=P["cobalt"],
                             lw=0.0), 4)
        line(axi, [-1.5, length + 0.5], [y0, y0], P["slate"], LW["leader"], ls=chain, z=2)
        text(axi, 0.0, y0 + r_fl + 2.4, "Drum %s" % name, ha="left", va="bottom",
             fontsize=FS["label"], color=P["ink"])
        for zz in (0.0, length):
            line(axi, [zz, zz], [y0 + r_si - 1.0, y0 - 5.5], P["slatedeep"], LW["leader"], z=6)
        dim(axi, (0.0, y0 - 4.0), (length, y0 - 4.0), mpi)
        text(axi, 0.5 * length, y0 - 4.8, "%.1f mm" % length, ha="center", va="top",
             fontsize=FS["tick"], color=P["ink"])

    zf = 0.5 * (core_span["A"][1] + core_span["A"][2])
    lab_z = prm["SMALL_DRUM_A_LENGTH"] + 2.5
    callout(axi, "\u00d8%.1f mm flange" % (2 * r_fl), (zf, Y_A + r_fl), 0.0, (lab_z - zf) / mpi)
    callout(axi, "%d \u00d7 %d mm\n304 SS sleeve\nin \u00d8%.2f mm\nH7 bore" % (2 * r_so, 2 * r_si, 2 * r_so),
            (prm["SMALL_DRUM_A_LENGTH"], Y_A + r_so - 0.3), -60.0, 13.0 / mpi)
    zr = rope_z["A"][2]
    callout(axi, "%d wraps, %.1f mm pitch\n\u00d8%.1f mm effective\n\u00d8%.1f mm core"
            % (wraps, pitch, 2 * r_s, 2 * r_core), (zr, Y_A + r_s + rope_r), 60.0, 12.6 / mpi)
    scale_bar(axi, IZ1 - 1.5, Y_B - 11.0, 10.0, mpi, "10 mm")

    # ------------------------------------------------------------------ (b) strand tensions
    w_b = W - MARGIN - X_B
    y_b0 = 0.98                        # axes bottom (in)
    h_b = y_top - 0.20 - y_b0
    axb = fig.add_axes([X_B / W, y_b0 / H, w_b / W, h_b / H])
    x_max = 400.0 / 0.86
    axb.set_xlim(0.0, x_max)
    axb.set_ylim(0.0, h_b)
    axb.patch.set_visible(False)
    axb.grid(False)
    for side in ("top", "right", "left"):
        axb.spines[side].set_visible(False)
    axb.set_yticks([])
    axb.set_xticks([0, 100, 200, 300, 400])
    axb.spines["bottom"].set_bounds(0.0, 400.0)
    axb.set_xlabel("Strand tension (N)", fontsize=FS["label"], color=P["ink"], labelpad=3.0)
    n_per_in = x_max / w_b
    renderer = fig.canvas.get_renderer()

    def x_right_of(t, gap_in):
        bb = t.get_window_extent(renderer)
        return axb.transData.inverted().transform((bb.x1, bb.y0))[0] + gap_in * n_per_in

    bar_h, bar_gap, pitch_g = 0.105, 0.03, 0.505
    for k, st in enumerate(states):
        y_head = h_b - 0.10 - k * pitch_g
        y1 = y_head - 0.115
        y2 = y1 - bar_h - bar_gap
        t_name = text(axb, 0.0, y_head, STATE_NAMES[st["state"]], ha="left", va="baseline",
                      fontsize=FS["label"], color=P["ink"])
        torque = "%.2f N\u00b7m" % st["torque_large_nm"] if st["torque_large_nm"] else "0 N\u00b7m"
        if st["state"] == "work+":
            assert abs(st["torque_large_nm"] - t_max) < 0.01
            torque += " \u2248 T\u2098\u2090\u2093"
        text(axb, x_right_of(t_name, 0.07), y_head, torque, ha="left", va="baseline",
             fontsize=FS["tick"], color=P["slatedeep"])
        line(axb, [0.0, 0.0], [y2 - bar_h / 2.0 - 0.02, y1 + bar_h / 2.0 + 0.02], P["ink"],
             LW["axis"], z=4)
        for yy, val, col, lab, lab_col in ((y1, st["t1_n"], P["cobalt"], "T\u2081 tight side", P["cobalt"]),
                                           (y2, st["t2_n"], P["amber"], "T\u2082 slack side", P["amberdeep"])):
            if val > 0:
                axb.barh(yy, val, height=bar_h, color=col, edgecolor=col, lw=0.0, zorder=3)
            v = "%d" % val if float(val).is_integer() else "%.1f" % val
            t_v = text(axb, val + 0.03 * n_per_in, yy, v, ha="left", va="center",
                       fontsize=FS["tick"], color=P["ink"])
            if k == 0:
                text(axb, x_right_of(t_v, 0.08), yy, lab, ha="left", va="center",
                     fontsize=FS["tick"], color=lab_col)

    # Notes under the axis; the second '=' of the cap sits under the first.
    note_y = -0.43
    text(axb, 0.0, note_y, "Joint torque = (T\u2081 \u2212 T\u2082) \u00d7 %.1f mm" % r_l,
         ha="left", va="top", fontsize=FS["tick"], color=P["slatedeep"])
    cap_y = note_y - 0.145
    text(axb, 0.0, cap_y, "T\u2098\u2090\u2093 = %.2f \u00d7 %.1f \u00d7 %.1f"
         % (prm["MOTOR_TESTED_TORQUE_NM"], prm["CAPSTAN_RATIO"], prm["CAPSTAN_EFFICIENCY"]),
         ha="left", va="top", fontsize=FS["tick"], color=P["slatedeep"])

    def width_in(s):
        t = fig.text(0.0, 0.0, s, fontsize=FS["tick"])
        w = t.get_window_extent(renderer).width / fig.dpi
        t.remove()
        return w

    x_eq = (width_in("T\u2098\u2090\u2093 =") - width_in("=")) * n_per_in
    text(axb, x_eq, cap_y - 0.118, "= %.4f N\u00b7m" % t_max, ha="left", va="top",
         fontsize=FS["tick"], color=P["slatedeep"])

    # Panel letters, tops level with the canvas margin.
    for ax in (axp, axb):
        probe = tk.tk_panel_label(ax, "a", dx_pt=0.0, dy_pt=0.0)
        top = probe.get_window_extent(renderer).y1
        probe.remove()
        dy = ((y_top - 0.002) * fig.dpi - top) / fig.dpi * 72.0
        texts.append(tk.tk_panel_label(ax, "a" if ax is axp else "b", dx_pt=0.0, dy_pt=dy))

    # Layout checks: equal scale, all text inside the canvas, no two labels or leaders touching.
    assert abs(axp.get_position().width * W / (PX1 - PX0) - S) < 1e-12
    assert abs(axp.get_position().height * H / (PY1 - PY0) - S) < 1e-12
    assert abs(axi.get_position().width * W / (IZ1 - IZ0) - SI) < 1e-12
    assert abs(axi.get_position().height * H / (IY1 - IY0) - SI) < 1e-12
    problems = []
    if x_i + wi > X_B - 0.12:
        problems.append("inset runs into (b): %.3f > %.3f" % (x_i + wi, X_B - 0.12))
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    lim = (W * fig.dpi, H * fig.dpi)
    m_px = MARGIN * fig.dpi - 0.01           # float slack on the margin
    for t in texts:
        bb = t.get_window_extent(renderer)
        if not (bb.x0 >= m_px and bb.y0 >= m_px and bb.x1 <= lim[0] - m_px and bb.y1 <= lim[1] - m_px):
            problems.append("outside canvas: %r %s" % (t.get_text(), bb.bounds))
    boxes = [(t.get_text(), Text.get_window_extent(t, renderer)) for t in texts]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a_, b_ = boxes[i][1], boxes[j][1]
            if a_.x0 < b_.x1 - 0.5 and b_.x0 < a_.x1 - 0.5 and a_.y0 < b_.y1 - 0.5 and b_.y0 < a_.y1 - 0.5:
                problems.append("labels overlap: %r / %r" % (boxes[i][0], boxes[j][0]))
    leaders = []
    for t in texts:
        if isinstance(t, Annotation):
            bb = Text.get_window_extent(t, renderer)
            p0 = t.axes.transData.transform(t.xy)
            p1 = np.array([bb.x0 if t.get_ha() == "left" else bb.x1, 0.5 * (bb.y0 + bb.y1)])
            leaders.append((t.get_text(), p0, p1))
            for s_, ob in boxes:
                if s_ == t.get_text():
                    continue
                for f in np.linspace(0.0, 1.0, 400):
                    q = p0 + f * (p1 - p0)
                    if ob.x0 + 0.5 < q[0] < ob.x1 - 0.5 and ob.y0 + 0.5 < q[1] < ob.y1 - 0.5:
                        problems.append("leader of %r crosses %r" % (t.get_text(), s_))
                        break

    def ccw(a_, b_, c_):
        return (c_[1] - a_[1]) * (b_[0] - a_[0]) - (b_[1] - a_[1]) * (c_[0] - a_[0])

    for i in range(len(leaders)):
        for j in range(i + 1, len(leaders)):
            (_, a0, a1), (_, b0, b1) = leaders[i], leaders[j]
            if ccw(a0, a1, b0) * ccw(a0, a1, b1) < 0 and ccw(b0, b1, a0) * ccw(b0, b1, a1) < 0:
                problems.append("leaders cross: %r / %r" % (leaders[i][0], leaders[j][0]))

    assert not problems, "\n".join(problems)
    C.save(fig, "fig02_capstan_stage", dpi=300)


if __name__ == "__main__":
    main()
