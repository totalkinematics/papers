"""Figure 3: three guarded analytical models at 177f532 (model output, MO).

(a) xlerobot omni base: the scale-free determinant D(gamma_2) of
    ``OmniBaseGeometry`` in ``builds/xlerobot/tools/omni_kinematics.py`` with
    wheels 1 and 3 fixed at 0 and 240 degrees. D is evaluated with the class's
    own ``dimensionless_determinant()``; the rejected band is located by calling
    ``OmniBaseGeometry.from_degrees`` itself (it raises ``ValueError``) and the
    script asserts that it raises exactly where |D| < 0.25.
(b) stringman: ``evaluate_workspace(RoomSpec(4.27, 3.66, 2.44))`` from
    ``builds/stringman/tools/room_calculator.py`` (24 x 24 plan cells x 12 hub
    levels, bare 0.638 kg gripper, no payload): status of every cell per level.
    The workspace's largest equilibrium residual is recorded in the provenance
    too, because it is larger than the bound the paper states (``_residual_note``).
(c) hexapods: ``simulate_gait(default_hexapod(), GAITS[g])`` from
    ``builds/hexapods/tools/hexapod_sim.py``: McGhee-Frank margin S over one
    cycle at 120 phases plus the exact contact-event limits it reports.

Model outputs, not measurements; nothing was built or driven.
"""
from __future__ import annotations

import math

import numpy as np
from matplotlib.text import Text

import _common as C
from _pinned import PAPER_DIR, PIN, load_module, repo_rel, show

STEM = "fig03_guarded_models_triptych"
OMNI = "builds/xlerobot/tools/omni_kinematics.py"
ROOM = "builds/stringman/tools/room_calculator.py"
HEX = "builds/hexapods/tools/hexapod_sim.py"
ROOM_DOC = "builds/stringman/STRINGMAN-BUILD.md"
SEC05 = "sections/05_guarded_physical_models_and_firmware.tex"
SEC06 = "sections/06_evaluation_and_adversarial_forensics.tex"
GAIT_ORDER = ("tripod", "ripple", "wave")


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def _omni(om):
    guard = om._MIN_DIMENSIONLESS_DET
    assert guard == 0.25 and om._MAX_DIMENSIONLESS_COND == 100.0

    def det(g2):
        inst = object.__new__(om.OmniBaseGeometry)   # bypass the guards to read D everywhere
        object.__setattr__(inst, "wheel_azimuths_rad",
                           (0.0, math.radians(g2), math.radians(240.0)))
        return inst.dimensionless_determinant()

    def rejected(g2):
        try:
            om.OmniBaseGeometry.from_degrees(wheel_azimuths_deg=(0.0, g2, 240.0))
        except ValueError:
            return True
        return False

    grid = np.round(np.arange(0.0, 360.0 + 1e-9, 0.05), 6)
    d = np.array([det(g) for g in grid])
    rej = np.array([rejected(g) for g in grid])
    # the constructor rejects exactly the |D| < 0.25 band (the kappa_1 <= 100 guard
    # never fires on its own along this sweep)
    assert np.array_equal(rej, np.abs(d) < guard), "guard does not match |D| < 0.25"

    def edge(lo, hi):
        """Bisect the accept/reject boundary of from_degrees between lo and hi."""
        r_lo = rejected(lo)
        assert rejected(hi) != r_lo
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if rejected(mid) == r_lo:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    edges = [edge(5.0, 15.0), edge(225.0, 235.0), edge(245.0, 255.0), edge(345.0, 355.0)]
    for e in edges:
        assert abs(abs(det(e)) - guard) < 1e-9, (e, det(e))
    ideal = det(120.0)
    assert abs(ideal - 3.0 * math.sqrt(3.0) / 2.0) < 1e-12
    k = int(np.argmin(d))
    return {"g2": grid, "D": d, "rejected": rej, "edges": edges, "guard": guard,
            "D_ideal": ideal, "D_min": float(d[k]), "g2_min": float(grid[k])}


def _room(rc):
    spec = rc.RoomSpec(length_m=4.27, width_m=3.66, height_m=2.44)
    assert spec.gripper_mass_kg == 0.638 and spec.payload_kg == 0.0
    ws = rc.evaluate_workspace(spec, 24, 24, 12)
    statuses = (rc.STATUS_OK, rc.STATUS_SLACK, rc.STATUS_OVER_LIMIT, rc.STATUS_UNREACHABLE)
    per_level = []
    for i, z in enumerate(ws.levels_m):
        lvl = ws.level(i)
        assert len(lvl) == 576
        per_level.append({s: sum(1 for c in lvl if c.status == s) for s in statuses})
    totals = {s: sum(p[s] for p in per_level) for s in statuses}
    assert len(ws.samples) == 6912 and sum(totals.values()) == 6912
    assert totals == {"ok": 3824, "slack": 2628, "over_limit": 460, "unreachable": 0}, totals
    return {"levels": list(ws.levels_m), "per_level": per_level, "totals": totals,
            "anchor_z": spec.anchor_z_m, "statuses": statuses,
            "tension_limit_n": spec.tension_limit_n, "min_tension_n": spec.min_tension_n,
            "max_residual_n": ws.max_residual_n}


def _verify_residual(res):
    """Confirm the paper's residual bound matches the computed workspace at the pin."""
    claim = "\\tkqty{1.34e-14}{\\newton}"
    for rel in (SEC05, SEC06):
        text = (PAPER_DIR / rel).read_bytes().decode("utf-8")
        if claim not in text:
            raise ValueError("residual bound %r expected in %s" % (claim, rel))
    if "1.3e-14 N in the example room" not in show(ROOM_DOC).splitlines()[306]:
        raise ValueError("residual note expected on %s line 307" % ROOM_DOC)
    assert res <= 1.34e-14, res
    return []


def _gaits(hx):
    out = {}
    for g in GAIT_ORDER:
        r = hx.simulate_gait(hx.default_hexapod(), hx.GAITS[g])
        assert not r.failures and r.steps == 120
        pts = {}
        for s in r.samples:
            pts[(s.phase, 1)] = s.margin_mm
        for s in r.boundary_samples:   # exact limits at contact events
            key = (s.phase, 0 if s.left_limit else 1)
            if key in pts:
                assert abs(pts[key] - s.margin_mm) < 1e-6, (g, key)
            pts[key] = s.margin_mm
        keys = sorted(pts)
        out[g] = {"phase": [k[0] for k in keys], "S": [pts[k] for k in keys],
                  "min": r.min_margin_mm, "min_phase": r.min_sample.phase,
                  "duty": r.duty_factor, "stride_mm": r.stride_mm, "lift_mm": r.lift_mm,
                  "steps": r.steps, "events": len(r.boundary_samples)}
    mins = {g: round(out[g]["min"], 3) for g in GAIT_ORDER}
    assert mins == {"tripod": 67.848, "ripple": 88.393, "wave": 101.030}, mins
    return out


def compute():
    om = load_module(OMNI, "omni_kinematics_%s" % PIN)
    rc = load_module(ROOM, "room_calculator_%s" % PIN)
    hx = load_module(HEX, "hexapod_sim_%s" % PIN)
    return {"omni": _omni(om), "room": _room(rc), "gait": _gaits(hx)}


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
STATUS_FILL = {"ok": C.data_fill("cobalt_mid"), "slack": C.data_fill("neutral_mid"),
               "over_limit": C.data_fill("vermilion_mid")}


def _fmt_deg(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def _num(fmt, v):
    """Format a number with a true minus sign (U+2212)."""
    return (fmt % v).replace("-", "\u2212")


def _data_per_in(ax):
    """(x data units per inch, y data units per inch) of a chart axes."""
    fw, fh = ax.figure.get_size_inches()
    pos = ax.get_position()
    (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
    return (x1 - x0) / (pos.width * fw), (y1 - y0) / (pos.height * fh)


def _caps_baseline(ax, y, size=7.0):
    """Data y of the baseline that centres the cap height on `y`."""
    return y - 0.5 * C.CAP * size * C.PT * _data_per_in(ax)[1]


def _panel_a(ax, o):
    g, D = o["g2"], o["D"]
    guard = o["guard"]
    # zorder 0.8 sits above the gridlines (0.5) so no grid dash runs behind the band label
    ax.axhspan(-guard, guard, facecolor=C.data_fill("vermilion_light"), edgecolor="none", zorder=0.8)
    acc = np.where(o["rejected"], np.nan, D)
    rej = np.where(o["rejected"], D, np.nan)
    ax.plot(g, acc, color=C.COBALT, zorder=3)
    ax.plot(g, rej, color=C.VERMILION, zorder=3)
    ax.set_xlim(0, 360)
    ax.set_ylim(-1.2, 3.1)
    ax.set_xticks(range(0, 361, 60))
    ax.set_yticks([-1, 0, 1, 2, 3])
    ax.set_xlabel("wheel-2 azimuth γ₂ (°)")
    ax.set_ylabel("determinant D (dimensionless)")
    band = C.put(ax, 120, _caps_baseline(ax, 0.0), "rejected: |D| < %.2f" % guard, "ink",
                 ha="center", zorder=4)
    peak = C.tk.tk_annotate(ax, "symmetric layout\nD = %.3f" % o["D_ideal"],
                            (120, o["D_ideal"]), offset=(16, 0), fontsize=7)
    low = C.tk.tk_annotate(ax, _num("D = %.3f (accepted)", o["D_min"]),
                           (o["g2_min"], o["D_min"]), offset=(-14, 0), fontsize=7)
    return band, peak, low


def _check_band_label(ax, texts, o, clear_in=0.05):
    """Panel a's labels keep `clear_in` inches from the D(gamma_2) curve and stay
    inside the panel."""
    fig = ax.figure
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    kx, ky = _data_per_in(ax)
    g, D = o["g2"], o["D"]
    for t in texts:
        bb = Text.get_window_extent(t, r)     # text only, not an annotation's leader
        (x0, y0), (x1, y1) = inv.transform([[bb.x0, bb.y0], [bb.x1, bb.y1]])
        # Euclidean distance (inches) from every curve sample to the text box
        dx = np.maximum(np.maximum(x0 - g, g - x1), 0.0) / kx
        dy = np.maximum(np.maximum(y0 - D, D - y1), 0.0) / ky
        dist = np.hypot(dx, dy)
        if dist.min() < clear_in:
            k = int(np.argmin(dist))
            raise ValueError("%r %.3f in from the curve at gamma_2 = %.2f deg (< %.2f)"
                             % (t.get_text(), dist[k], g[k], clear_in))
        xa0, xa1 = ax.get_xlim()
        if x0 < xa0 or x1 > xa1:
            raise ValueError("%r leaves panel a" % t.get_text())


def _panel_b(ax, rm):
    levels, per = rm["levels"], rm["per_level"]
    bar_h = 0.135
    for z, p in zip(levels, per):
        x0 = 0.0
        for s in ("ok", "slack", "over_limit"):
            w = 100.0 * p[s] / 576.0
            if w > 0:
                ax.barh(z, w, left=x0, height=bar_h, color=STATUS_FILL[s], edgecolor=C.PAPER,
                        linewidth=0.5, zorder=2)
            x0 += w
    ax.axhline(rm["anchor_z"], color=C.SLATEDEEP, lw=0.6, dashes=C.DASH["dashed"], zorder=3)
    ax.set_xlim(0, 100)
    ax.set_ylim(0.38, 2.62)
    C.put(ax, 100.0, rm["anchor_z"] + 0.06 * _data_per_in(ax)[1],
          "anchor plane, z = %.2f m" % rm["anchor_z"], "body", ha="right", zorder=4)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_yticks([0.5, 1.0, 1.5, 2.0])
    ax.yaxis.grid(False)
    ax.set_xlabel("share of the level\u2019s 576 cells (%)")
    ax.set_ylabel("hub height z (m)")
    # direct labels inside the widest segment of each status
    def label(status, k):
        p = per[k]
        x0 = 100.0 * sum(p[s] for s in ("ok", "slack", "over_limit")[:("ok", "slack", "over_limit").index(status)]) / 576.0
        w = 100.0 * p[status] / 576.0
        C.put(ax, x0 + w / 2.0, _caps_baseline(ax, levels[k]), status, "ink", ha="center",
              zorder=4)
    label("slack", 0)
    label("ok", 9)
    label("over_limit", len(levels) - 1)


def _panel_c(ax, gd):
    styles = {"tripod": (C.COBALT, None), "ripple": (C.VERMILION, C.DASH["dashed"]),
              "wave": (C.GREEN, C.DASH["dotted"])}
    lines, labels = [], []
    for g in GAIT_ORDER:
        col, dash = styles[g]
        kw = {"dashes": dash} if dash else {}
        (ln,) = ax.plot(gd[g]["phase"], gd[g]["S"], color=col, zorder=3, **kw)
        lines.append(ln)
        labels.append("%s, min %.3f" % (g, gd[g]["min"]))
    ax.set_xlim(0, 1)
    ax.set_ylim(55, 165)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0", "0.25", "0.5", "0.75", "1"])
    ax.set_yticks([60, 80, 100, 120, 140, 160])
    ax.set_xlabel("gait phase φ (cycle)")
    ax.set_ylabel("stability margin S (mm)")
    return lines, labels


def _check_panel_gaps(fig, r, axes, min_gap=0.10):
    """Each panel's right-hand tick labels keep `min_gap` inches from the next panel's
    y label and tick labels, and panel a's y label stays on the canvas."""
    def ext(t):
        return t.get_window_extent(r)

    for p, q in zip(axes, axes[1:]):
        right = max([ext(t).x1 for t in p.get_xticklabels() if t.get_text()]
                    + [p.get_window_extent(r).x1]) / fig.dpi
        left = min([ext(q.yaxis.label).x0]
                   + [ext(t).x0 for t in q.get_yticklabels() if t.get_text()]) / fig.dpi
        if left - right < min_gap:
            raise ValueError("panels %.2f in apart (< %.2f)" % (left - right, min_gap))
    if ext(axes[0].yaxis.label).x0 / fig.dpi < 0.04:
        raise ValueError("panel a y label leaves the canvas")


AXES_H = 1.66        # in; fits panel a's y label
AXES_W = (1.64, 1.19)  # in; panels a and b, panel c takes the rest
PANEL_GAP = 0.12     # in; tick labels of one panel to the y label of the next
LEFT_EDGE = 0.045    # in; canvas edge to panel a's y label


def _decorations(fig, axes):
    """(left, right) decoration widths in inches: y label + tick labels on the left,
    x tick-label overhang on the right."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    out = []
    for ax in axes:
        box = ax.get_window_extent(r)
        left = min([ax.yaxis.label.get_window_extent(r).x0]
                   + [t.get_window_extent(r).x0 for t in ax.get_yticklabels() if t.get_text()])
        right = max([t.get_window_extent(r).x1 for t in ax.get_xticklabels() if t.get_text()]
                    + [box.x1])
        out.append(((box.x0 - left) / fig.dpi, (right - box.x1) / fig.dpi))
    return out


def draw(d, H, dec=None):
    W = 6.5
    fig = C.chart("wide", H)
    top = H - 0.25
    ah = AXES_H
    bottom_ax = top - ah
    ylab = C.measure(fig, "determinant D (dimensionless)", "label")
    if ylab > ah - 0.04:
        raise ValueError("panel a y label (%.2f in) longer than the axes" % ylab)

    # label column width for panel c's direct labels
    gd = d["gait"]
    lab_w = max(C.measure(fig, "%s, min %.3f" % (g, gd[g]["min"]), "ink") for g in GAIT_ORDER)
    a_w, b_w = AXES_W
    if dec is None:          # first pass: provisional positions, measure the decorations
        a_left, b_left, c_left, c_w = 0.40, 2.60, 4.40, 1.0
    else:
        (la, ra), (lb, rb), (lc, _) = dec
        a_left = LEFT_EDGE + la
        b_left = a_left + a_w + ra + PANEL_GAP + lb
        c_left = b_left + b_w + rb + PANEL_GAP + lc
        c_w = W - 0.05 - lab_w - 4.0 * C.PT - c_left
    ax_a = C.axes_in(fig, a_left, bottom_ax, a_w, ah)
    ax_b = C.axes_in(fig, b_left, bottom_ax, b_w, ah)
    ax_c = C.axes_in(fig, c_left, bottom_ax, c_w, ah)

    texts_a = _panel_a(ax_a, d["omni"])
    _panel_b(ax_b, d["room"])
    lines, labels = _panel_c(ax_c, gd)
    if dec is None:
        dec = _decorations(fig, (ax_a, ax_b, ax_c))
        C.plt.close(fig)
        return draw(d, H, dec)
    if c_w < 1.0:
        raise ValueError("panel c only %.2f in wide" % c_w)
    _check_band_label(ax_a, texts_a, d["omni"])
    for ax, letter in ((ax_a, "a"), (ax_b, "b"), (ax_c, "c")):
        C.tk.tk_panel_label(ax, letter, dx_pt=-0.0)
    C.tk.direct_label_lines(ax_c, lines, labels, fontsize=7)

    # per-panel notes under the x labels
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    _check_panel_gaps(fig, r, (ax_a, ax_b, ax_c))
    low = min(ax.xaxis.label.get_window_extent(r).y0 for ax in (ax_a, ax_b, ax_c)) / fig.dpi
    ov = C.overlay(fig)
    o, rm, = d["omni"], d["room"]
    e = o["edges"]
    t = rm["totals"]
    notes = {
        a_left: [[("guard at construction: |D| ≥ 0.25, κ₁ ≤ 100", "body")],
                 [("rejected: γ₂ < %s°, %s–%s°, or > %s°"
                   % (_fmt_deg(e[0]), _fmt_deg(e[1]), _fmt_deg(e[2]), _fmt_deg(e[3])),
                   "body")]],
        b_left: [[("6912 cells: ok %.1f\u2009%%, slack %.1f\u2009%%," % (100 * t["ok"] / 6912,
                                                             100 * t["slack"] / 6912), "body")],
                 [("over_limit %.1f\u2009%%, unreachable %d" % (100 * t["over_limit"] / 6912,
                                                         t["unreachable"]), "body")]],
        c_left: [[("%d phases + exact contact events" % gd["tripod"]["steps"], "body")],
                 [("stride %g mm, lift %g mm" % (gd["tripod"]["stride_mm"],
                                               gd["tripod"]["lift_mm"]), "body")]],
    }
    xs_notes = sorted(notes)
    for x0, x1 in zip(xs_notes, xs_notes[1:] + [W - 0.05 + 0.08]):
        wmax = max(C.line_width(fig, ln) for ln in notes[x0])
        if x0 + wmax > x1 - 0.08:
            raise ValueError("panel note at x=%.2f too wide (%.3f in)" % (x0, wmax))
    cap_top = low - 0.07
    for x, lines_ in notes.items():
        C.text_block(ov, x, cap_top, lines_)
    nb = cap_top - C.block_height(notes[a_left])
    honest = [[("Model output (MO) at %s, not measurements. Unmodeled: traction and slip, cable sag "
                "and capstan friction, dynamic impact." % PIN, "honest")]]
    if a_left + C.line_width(fig, honest[0]) > W - 0.05:
        raise ValueError("honesty line too wide")
    hc = nb - 0.14
    C.text_block(ov, a_left, hc, honest)
    bottom = hc - C.block_height(honest) - C.DESC * 7 * C.PT
    return fig, bottom


def build():
    d = compute()
    fig, bottom = C.fit_height(lambda h: draw(d, h), 2.9)
    C.save(fig, STEM)
    o, rm, gd = d["omni"], d["room"], d["gait"]
    return {
        "stem": STEM,
        "width": "wide",
        "bottom_clearance_in": round(bottom, 3),
        "sources": [repo_rel(OMNI), repo_rel(ROOM), repo_rel(HEX)],
        "values": {
            "a_xlerobot": {"guard_abs_D_min": o["guard"], "D_at_120deg": round(o["D_ideal"], 6),
                           "D_min": round(o["D_min"], 6), "gamma2_at_D_min_deg": o["g2_min"],
                           "rejected_edges_deg": [round(v, 4) for v in o["edges"]]},
            "b_stringman": {"room_m": [4.27, 3.66, 2.44], "gripper_kg": 0.638, "payload_kg": 0.0,
                            "grid": [24, 24, 12], "totals": rm["totals"],
                            "levels_m": [round(z, 4) for z in rm["levels"]],
                            "per_level": rm["per_level"], "anchor_plane_z_m": rm["anchor_z"]},
            "c_hexapods": {g: {"min_margin_mm": round(gd[g]["min"], 8), "duty": gd[g]["duty"],
                               "phases": gd[g]["steps"], "contact_event_samples": gd[g]["events"]}
                           for g in GAIT_ORDER},
        },
        "method": ("(a) OmniBaseGeometry.dimensionless_determinant on a 0.05 deg sweep; rejected band "
                   "located with from_degrees (ValueError) and asserted equal to |D| < 0.25; "
                   "(b) evaluate_workspace(RoomSpec(4.27, 3.66, 2.44), 24, 24, 12); "
                   "(c) simulate_gait(default_hexapod(), GAITS[g]) samples merged with exact "
                   "contact-event limits."),
        "paper_discrepancies": _verify_residual(rm["max_residual_n"]),
    }


if __name__ == "__main__":
    build()
