"""Fig 1 (tk2026p11): glove1 hero plate, sizes M and L. A digital render of the R12 CAD (9564dd1, provisional).

Panels, following sections/03_system_and_parametric_cad.tex l.11-16:
(a) size M at HAND_HOME: orthographic three-quarter dorsal-radial view, callouts on the actuation parts;
(b) size L at the L_F1_min witness pose (index abd -8.1, MCP 43, PIP 100 deg), with the rack-cover height
    callout. A circular inset gives a distal view at 3.5x of the index link2, the middle phalanx and their
    closest-approach segment;
(c) orthographic dorsal view of size M with the rack cover removed and drawn as a phantom. Also shown:
    the size L capsule outline (dashed), palm widths, a right-handed triad with the origin marker and a
    scale bar;
(d) the middle-finger arm exploded in its own plane: carriage, idler, link1, coupler, link2, the middle-
    phalanx cap (called out only here) and the two pushrods with their M2 ball links, plus the true
    lengths of link1 and link2.

Everything comes from the R12 revision tree (p11common.use_revision):
- printed parts are its STL files, posed with cad.assembly;
- servos are the checker's XL330 envelopes;
- the hand is the checker's capsule reference model, never a scan.
The renderer is p11render (posterised key light, z-buffered ink). Labels are placed by p11callout and
checked pixel by pixel; label boxes stay out of the render's enclosed pockets. An optional callout that
cannot be placed is dropped and recorded. The script fails closed on any geometry mismatch and on any
other label problem.

Usage:
    python3 -B figures/scripts/fig01_hero_plate.py
        final: PDF, 600 dpi PNG, sidecar and plate.json in figures/
    python3 -B figures/scripts/fig01_hero_plate.py --draft OUT.png [--grid] [--dpi 150]
        draft PNG only; nothing is written to figures/
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time

import numpy as np
from scipy import ndimage

import p11common as pc
import p11callout as pk
import p11geom as pg
import p11plot as pp
import p11render as pr
import p11scene as ps

STEM = "fig_hero_glove1_size_m_l_exoskeleton_cad_plate"
REV = "r12"
FW, FH = pc.WIDTH["wide"], 5.40
DPI_FINAL, DPI_DRAFT, SS = 600, 150, 2
CELLS = {"a": (0.0, 2.64, 3.18, 2.76), "b": (3.32, 2.64, 3.18, 2.76),
         "c": (0.0, 0.0, 3.18, 2.5), "d": (3.32, 0.0, 3.18, 2.5)}
MAIN_VIEW, MAIN_UP, MAIN_MM = (1.0, 0.6, 1.0), (0.0, 1.0, 0.0), 104.0
SHIFT = {"a": (0.0, 0.0), "b": (0.0, 0.0)}  # inches; + moves the subject right / up
TOP_VIEW, TOP_UP, TOP_MM = (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 111.0
TOP_SHIFT = (-0.15, 0.0)
EXPL_VIEW, EXPL_UP, EXPL_FILL = (1.0, 0.3, 0.25), (0.0, 1.0, 0.0), 0.80
INSET_VIEW, INSET_UP, INSET_MM, INSET_R = (0.0, 0.4, 1.0), (0.0, 1.0, 0.0), 30.0, 0.47
ARM = "middle"
EXPLODE = {"carriage": (-26, 0), "link1": (0, 0), "idler": (30, -14), "coupler": (30, 0),
           "link2": (-16, 14), "saddle": (-38, 14), "rod_B": (0, -24), "rod_C": (30, -38)}
SCALE_MM = 50.0
TRIAD_IN = 0.25
AXIS_HEX = {"x": pc.PAL["vermilion"], "y": pc.PAL["green"], "z": pc.PAL["cobalt"]}
INK, SLATEDEEP, SLATE = pc.INK, pc.SLATEDEEP, pc.SLATE
FS, LW = pp.FS, pp.LW
DIM_PT, TICK_PT, TICK_LEN_PT = 0.4, 0.6, 3.0
DIM_TEXT_GAP_PT, DIM_END_MIN_PT = 1.5, 4.0  # text to dimension line; visible line at each end
MIN_TRACE_PT = 4.0  # every joint trace keeps a visible run at least this long
DIM_STYLES = ("inline", "beside")  # tried in order; all link dimensions share one style
TRACE_PT, TRACE_DASH = 0.4, tuple(pc.tk.TK_DASHES["slate"])
OUTLINE_PT, OUTLINE_DASH = 0.5, tuple(pc.tk.TK_DASHES["slate"])
PHANTOM_PT, PHANTOM_DASH = 0.5, tuple(pc.tk.TK_DASHES["amber"])
RING_PT = 0.6
LETTER_INSET_PT = 3.0  # panel letters sit this far right of their cell edge; the (a) and (c) cells start at the trim

# label column ranges: (side, first column x, last column x, top y, bottom y) in cell inches from the
# top-left. A column is tried every COLUMN_STEP_IN; side 'R' labels start at the column, side 'L' labels
# end there. The y range bounds the leader end, where the label is centred. Every callout may use the
# whole cell; p11callout picks the cheapest valid (anchor, angle, column) over all of them.
COLUMN_STEP_IN = 0.05
COLUMN_NEW_COST_IN = 0.12
POCKET_CLOSE_IN = 0.05  # label keep-out: the render footprint closed by a disk this size, holes filled
SLOTS = {
    "a": {"L": ("L", 0.30, 3.10, 0.06, 2.70), "R": ("R", 0.05, 2.85, 0.06, 2.70)},
    "b": {"L": ("L", 0.30, 3.10, 0.06, 2.70), "R": ("R", 0.05, 2.85, 0.06, 2.70)},
    "c": {"L": ("L", 0.30, 3.10, 0.05, 2.45), "R": ("R", 0.05, 2.85, 0.05, 2.45)},
    "d": {"L": ("L", 0.30, 3.10, 0.04, 2.46), "R": ("R", 0.05, 2.85, 0.04, 2.46)},
}

CHECKS = []
PROBLEMS = []


# --- checks ---------------------------------------------------------------------------------------
def expect(name, got, want, tol):
    ok = abs(float(got) - float(want)) <= tol
    CHECKS.append({"check": name, "got": round(float(got), 6), "want": float(want), "tol": float(tol),
                   "ok": bool(ok)})
    print("[check] %-58s got %.6f want %.6f tol %g %s" % (name, float(got), float(want), tol,
                                                            "ok" if ok else "FAIL"))
    if not ok:
        raise SystemExit("geometry check failed: %s" % name)


def require(name, cond):
    CHECKS.append({"check": name, "ok": bool(cond)})
    print("[check] %-58s %s" % (name, "ok" if cond else "FAIL"))
    if not cond:
        raise SystemExit("check failed: %s" % name)


def problem(msg):
    PROBLEMS.append(msg)
    print("[problem] " + msg)


def witness():
    W = json.loads((pc.DATADIR / "witnesses.json").read_text())["witnesses"]
    hits = [(k, w) for k, w in W.items() if w.get("label") == "L_F1_min" and w.get("size") == "L"]
    if len(hits) != 1:
        raise SystemExit("witnesses.json: expected one L_F1_min witness, found %d" % len(hits))
    key, w = hits[0]
    return key, w, w["by_revision"][REV]


def geometry_checks(R, rec, qL, items_a, items_b):
    """Fail-closed checks of every number the plate states or draws."""
    A, K, P = R.A, R.K, R.P
    out = {}
    servos = [i for i in A.instances("M") if i.shape == "servo"]
    expect("XL330 servo envelopes, size M (count)", len(servos), 13, 0)
    require("SERVO_MODEL is XL330-M077-T", P.SERVO_MODEL == "XL330-M077-T")
    expect("ROD_D (mm)", P.ROD_D, 2.0, 1e-9)
    expect("BALL_LINK_D (mm)", P.BALL_LINK_D, 7.0, 1e-9)
    expect("LINK1 (mm)", P.LINK1, 72.0, 1e-9)
    expect("LINK2 (mm)", P.LINK2, 66.0, 1e-9)
    expect("rods per hand (count)", len(A.rods("M", {})), 6, 0)
    palms = {}
    for s, want in (("M", 78.0), ("L", 86.0)):
        (x0, x1), (y0, y1), (z0, z1) = A.palm_box(s)
        expect("palm box width, size %s (mm)" % s, x1 - x0, want, 1e-6)
        expect("dorsum (palm box top y), size %s (mm)" % s, y1, 12.0, 1e-6)
        palms[s] = {"x": [float(x0), float(x1)], "y": [float(y0), float(y1)], "z": [float(z0), float(z1)]}
    out["palm_box_mm"] = palms
    out["breadth_parameter_mm"] = {s: float(P.HANDS[s].breadth) for s in ("M", "L")}
    expect("HANDS[M].breadth (mm)", P.HANDS["M"].breadth, 84.0, 1e-9)
    expect("HANDS[L].breadth (mm)", P.HANDS["L"].breadth, 93.0, 1e-9)
    deck_top = P.PLATE_Y + P.PLATE_T
    cover_top = P.COVER_Y + P.COVER_T
    expect("deck top above dorsum (mm)", deck_top - 12.0, 6.0, 1e-6)
    expect("rack cover top above dorsum (mm)", cover_top - 12.0, 60.5, 1e-6)
    named = {it.name: it for it in items_a}
    dv = named["deck"].verts
    expect("posed deck mesh, min y = PLATE_Y (mm)", dv[:, 1].min(), P.PLATE_Y, 0.05)
    expect("posed deck mesh, max y = SERVO_Y + RIM_H (mm)", dv[:, 1].max(), P.SERVO_Y + P.RIM_H, 0.05)
    expect("SERVO_Y = deck plate top (mm)", P.SERVO_Y, deck_top, 1e-9)
    out["deck_pocket_rim_top_above_dorsum_mm"] = float(P.SERVO_Y + P.RIM_H - 12.0)
    cv = named["rack_cover"].verts
    # parts.rack_cover(): roof top at COVER_Y + COVER_T; camera tab rises 16 mm above the roof (y1 + 16)
    require("posed rack_cover mesh has its roof plane at COVER_Y + COVER_T",
            bool(np.any(np.abs(cv[:, 1] - cover_top) < 1e-3)))
    expect("posed rack_cover mesh, max y = roof top + 16 mm camera tab (mm)", cv[:, 1].max(), cover_top + 16.0,
           0.05)
    expect("posed rack_cover mesh, min x (mm)", cv[:, 0].min(), P.COVER_X[0], 0.6)
    expect("posed rack_cover mesh, max x (mm)", cv[:, 0].max(), P.COVER_X[1], 0.6)
    expect("posed rack_cover mesh, min z (mm)", cv[:, 2].min(), P.COVER_Z[0], 0.6)
    expect("posed rack_cover mesh, max z (mm)", cv[:, 2].max(), P.COVER_Z[1], 0.6)
    out["heights_above_dorsum_mm"] = {"deck_top": deck_top - 12.0, "rack_cover_top": cover_top - 12.0}
    out["rack_cover_mesh_bounds_mm"] = {"x": [float(cv[:, 0].min()), float(cv[:, 0].max())],
                                        "y_max": float(cv[:, 1].max()),
                                        "z": [float(cv[:, 2].min()), float(cv[:, 2].max())]}
    fr = A.link_frames("M", {})
    sh, el = fr["%s_link1" % ARM][:3, 3], fr["%s_link2" % ARM][:3, 3]
    expect("middle arm: elbow - shoulder (mm)", np.linalg.norm(el - sh), P.LINK1, 1e-6)
    z2 = fr["%s_link2" % ARM][:3, 2]
    ball = np.asarray(K.hand_balls(P.HANDS["M"], K.full({}))[ARM], float)
    print("[info] middle arm |ball - elbow| = %.4f mm; |ball - (elbow + z2 LINK2)| = %.4f mm"
          % (np.linalg.norm(ball - el), np.linalg.norm(ball - (el + z2 * P.LINK2))))
    expect("middle arm: link2 tip to cap ball (mm)", np.linalg.norm(ball - (el + z2 * P.LINK2)), 0.0, 0.05)
    out["arm_lengths_mm"] = {"link1_pin_to_pin": float(np.linalg.norm(el - sh)),
                             "link2_pin_to_ball": float(np.linalg.norm(ball - el))}
    # witness segment
    a_pt, h_pt = (np.asarray(p, float) for p in rec["link_points_fcl"])
    require("witness bodies: index_link2 and middle_middle",
            rec["link_item"] == "index_link2" and rec["link_seg"] == "middle_middle")
    expect("witness d_links_fcl (mm)", rec["d_links_fcl"], 6.5928, 1e-4)
    expect("witness |arm point - hand point| (mm)", np.linalg.norm(a_pt - h_pt), rec["d_links_fcl"], 1e-3)
    link = {it.name: it for it in items_b}["index_link2"]
    d, _ = pg.points_triangles_distance(a_pt[None, :], link.verts[link.faces])
    expect("arm point to posed L index_link2 mesh (mm)", d[0], 0.0, 0.05)
    p0, p1, r = A.hand_capsules("L", qL)["middle_middle"]
    dax, _ = pg.point_segment_distance(h_pt, np.asarray(p0, float), np.asarray(p1, float))
    expect("hand point to middle_middle capsule surface (mm)", float(dax) - float(r), 0.0, 0.05)
    readme = (R.root / "README.md").read_text(encoding="utf-8")
    require("README states the 1.1 g cap", "1.1 g cap" in readme)
    asm = (R.root / "docs" / "assembly.md").read_text(encoding="utf-8")
    require("docs/assembly.md: six pushrods with a ball link on each end",
            "six pushrods" in asm and "ball link on each end" in asm)
    out["witness"] = {"d_links_fcl_mm": rec["d_links_fcl"], "d_links_exact_mm": rec["d_links_exact"],
                      "arm_point_mm": a_pt.tolist(), "hand_point_mm": h_pt.tolist(),
                      "bodies": [rec["link_item"], rec["link_seg"]], "label_mm": "6.6",
                      "r11_d_links_fcl_mm": None}
    return out, a_pt, h_pt


# --- scenes ---------------------------------------------------------------------------------------
def exploded_arm(R, size="M", f=ARM):
    """The middle arm at HAND_HOME, each part shifted in its own (Y, Z) plane by EXPLODE."""
    A, K, P, C = R.A, R.K, R.P, R.C
    frames = A.link_frames(size, {})
    inst = {i.name: i for i in A.instances(size)}
    rods = A.rods(size, {})
    balls = K.hand_balls(P.HANDS[size], K.full({}))
    off = {k: np.array([0.0, float(dy), float(dz)]) for k, (dy, dz) in EXPLODE.items()}
    items, shapes = [], set()
    for part in ("carriage", "link1", "idler", "coupler", "link2", "saddle"):
        i = inst["%s_%s" % (f, part)]
        xf = (frames[i.link] @ i.local).copy()
        xf[:3, 3] += off[part]
        items.append(pr.mesh_item(part, ps.part_mesh(R, i.shape), xf, ramp="neutral"))
        shapes.add(i.shape)
    for row in "BC":
        nm = "rod_" + row
        p0, p1 = (np.asarray(p, float) + off[nm] for p in rods["%s_rod_%s" % (f, row)])
        u = (p1 - p0) / float(np.linalg.norm(p1 - p0))
        items.append(pr.mesh_item(nm, ps.cylinder_between(p0 + u * P.BALL_LINK_STEM_LEN,
                                                          p1 - u * P.BALL_LINK_STEM_LEN, P.ROD_D / 2.0, 24)))
        for end, (c, t) in (("crank", (p0, p1)), ("arm", (p1, p0))):
            eye, barrel = ps.ball_link_meshes(P, c, t)
            items.append(pr.mesh_item("%s_%s_eye" % (nm, end), eye))
            items.append(pr.mesh_item("%s_%s_barrel" % (nm, end), barrel))
    local = C.finger_link2_barrel_local(f) if hasattr(C, "finger_link2_barrel_local") else np.eye(4)
    xf2 = frames["%s_link2" % f] @ local
    z0, z1 = P.LINK2 - P.BALL_LINK_STEM_LEN, P.LINK2 - P.BALL_LINK_D / 2.0
    a = xf2[:3, :3] @ np.array([0.0, 0.0, z0]) + xf2[:3, 3] + off["link2"]
    b = xf2[:3, :3] @ np.array([0.0, 0.0, z1]) + xf2[:3, 3] + off["link2"]
    items.append(pr.mesh_item("saddle_barrel", ps.cylinder_between(a, b, P.BALL_LINK_BARREL_D / 2.0)))
    items.append(pr.mesh_item("saddle_eye", ps.sphere_at(np.asarray(balls[f], float) + off["link2"],
                                                         P.BALL_LINK_D / 2.0)))
    sh = frames["%s_link1" % f][:3, 3]
    el = frames["%s_link2" % f][:3, 3]
    tip = frames["%s_coupler" % f][:3, 3]
    z2 = frames["%s_link2" % f][:3, 2]
    tail = el + tip - sh
    ball = np.asarray(balls[f], float)
    rb = np.asarray(rods["%s_rod_B" % f][1], float)
    rc = np.asarray(rods["%s_rod_C" % f][1], float)
    joints = [("shoulder", sh, "carriage", "link1"), ("shoulder", sh, "link1", "idler"),
              ("elbow", el, "link1", "link2"), ("idler tip", tip, "idler", "coupler"),
              ("coupler tail", tail, "coupler", "link2"), ("cap ball", ball, "link2", "saddle"),
              ("MCP pushrod arm end", rb, "rod_B", "link1"), ("PIP pushrod arm end", rc, "rod_C", "idler")]
    traces = [("%s, %s to %s" % (nm, u, v), p + off[u], p + off[v]) for nm, p, u, v in joints]
    dims = [("link1, %g mm" % P.LINK1, sh + off["link1"], el + off["link1"], ("link1",), float(P.LINK1)),
            ("link2, %g mm" % P.LINK2, el + off["link2"], el + z2 * P.LINK2 + off["link2"],
             ("link2", "saddle_eye", "saddle_barrel"), float(P.LINK2))]
    return items, shapes, traces, dims


def framing(cam, items, points=None):
    lo, hi = pr.bounds_cam(items, cam.view, points)
    k = cam.scale / cam.dpi
    x0, x1 = (lo[0] - cam.origin[0]) * k, (hi[0] - cam.origin[0]) * k
    y0, y1 = (cam.origin[1] - hi[1]) * k, (cam.origin[1] - lo[1]) * k
    w, h = cam.w / cam.dpi, cam.h / cam.dpi
    return {"subject_box_in": [round(v, 3) for v in (x0, y0, x1, y1)],
            "fill_w": round((x1 - x0) / w, 3), "fill_h": round((y1 - y0) / h, 3),
            "fill_limiting": round(max((x1 - x0) / w, (y1 - y0) / h), 3),
            "margins_in_l_t_r_b": [round(v, 3) for v in (x0, y0, w - x1, h - y1)]}


def camera_record(cam, direction, up, centre):
    return {"projection": "orthographic", "direction": list(map(float, direction)), "up": list(map(float, up)),
            "elevation_deg": round(pr.elevation_deg(direction, up), 2), "mm_per_in": round(cam.mm_per_in, 4),
            "centre_cam_mm": [round(float(v), 3) for v in centre], "view_rows": np.round(cam.view, 6).tolist()}


# --- raster helpers ---------------------------------------------------------------------------------
def to_fig(panel, uv):
    uv = np.atleast_2d(np.asarray(uv, float))
    x0, y0, w, h = panel.cell
    return np.stack([x0 + uv[:, 0] / panel.dpi, y0 + h - uv[:, 1] / panel.dpi], axis=1)


def ov_lines(ov, panel, lines, lw, color, zorder, dashes=None):
    return pr.polyline(ov, [to_fig(panel, ln) for ln in lines if len(ln) >= 2], lw, color, zorder, dashes)


def resample(line, step):
    line = np.asarray(line, float)
    pts = [line[:1]]
    for a, b in zip(line[:-1], line[1:]):
        n = max(1, int(math.ceil(math.hypot(*(b - a)) / step)))
        t = np.linspace(0.0, 1.0, n + 1)[1:, None]
        pts.append(a + (b - a) * t)
    return np.vstack(pts)


def visible_runs(panel, lines, hide, step=0.5, min_pt=2.0):
    """Parts of polylines (cell px) outside `hide`, resampled, short runs dropped, thinned."""
    out = []
    H, W = hide.shape
    for ln in lines:
        P = resample(ln, step)
        inside = (P[:, 0] >= 0) & (P[:, 0] < W) & (P[:, 1] >= 0) & (P[:, 1] < H)
        iu = np.clip(P[:, 0].astype(np.int64), 0, W - 1)
        iv = np.clip(P[:, 1].astype(np.int64), 0, H - 1)
        vis = inside & ~hide[iv, iu]
        pad = np.r_[False, vis, False]
        starts = np.flatnonzero(pad[1:-1] & ~pad[:-2])
        stops = np.flatnonzero(pad[1:-1] & ~pad[2:])
        for s0, s1 in zip(starts, stops):
            run = P[s0:s1 + 1]
            if len(run) >= 2 and np.hypot(*np.diff(run, axis=0).T).sum() >= panel.px(min_pt):
                out.append(pr._thin(run, 0.25))
    return out


def disk_mask(shape, cu, cv, r):
    H, W = shape
    v, u = np.ogrid[:H, :W]
    return (u + 0.5 - cu) ** 2 + (v + 0.5 - cv) ** 2 <= r * r


def text_box_px(fig, panel, text, ha="center", va="center", fontsize=FS["tick"], weight="normal", style="normal"):
    b = pk.text_box_in(fig, text, ha, va, fontsize, weight, style)
    return tuple(v * panel.dpi for v in b)  # (x0, y0, x1, y1) relative to the anchor, y up


def box_at(tb, u, v):
    """Cell-px box (u0, v0, u1, v1) of a text box tb (y up, px) anchored at cell px (u, v)."""
    return (u + tb[0], v - tb[3], u + tb[2], v - tb[1])


def find_spot(panel, w_px, h_px, pref_uv, step_in=0.02, clear_pt=pk.LABEL_CLEAR_PT, u_min=None):
    """Top-left (u, v) of a free w x h box nearest to pref_uv (its top-left), or None. u_min (px), if given,
    keeps the box at least that far from the cell's left edge (never closer than the label margin)."""
    g = max(1.0, step_in * panel.dpi)
    u_lo = panel.margin if u_min is None else max(panel.margin, u_min)
    best = None
    for v in np.arange(panel.margin, panel.H - panel.margin - h_px, g):
        for u in np.arange(u_lo, panel.W - panel.margin - w_px, g):
            if panel.box_free((u, v, u + w_px, v + h_px), obj_clear_pt=clear_pt):
                d = math.hypot(u - pref_uv[0], v - pref_uv[1])
                if best is None or d < best[0]:
                    best = (d, u, v)
    return None if best is None else (best[1], best[2])


def text_artist(ov, panel, u, v, text, registry, *, ha="center", va="center", fontsize=FS["tick"],
                color=INK, weight="normal", style="normal", rotation=0.0, bbox=None, zorder=21, verify=True,
                poly=None):
    x, y = to_fig(panel, [(u, v)])[0]
    kw = dict(ha=ha, va=va, fontsize=fontsize, color=color, fontweight=weight, fontstyle=style,
              linespacing=pk.LINESPACING, zorder=zorder)
    if rotation:
        kw.update(rotation=rotation, rotation_mode="anchor")
    if bbox is not None:
        kw["bbox"] = bbox
    art = ov.text(x, y, text, **kw)
    registry.append({"panel": panel.key, "text": text, "artist": art, "verify": verify, "poly": poly})
    return art


def sat_overlap(P, Q):
    P, Q = np.asarray(P, float), np.asarray(Q, float)
    for poly in (P, Q):
        n = len(poly)
        for i in range(n):
            e = poly[(i + 1) % n] - poly[i]
            ax = np.array([-e[1], e[0]])
            a, b = P @ ax, Q @ ax
            if a.max() <= b.min() + 1e-9 or b.max() <= a.min() + 1e-9:
                return False
    return True


# --- panel (b) inset ------------------------------------------------------------------------------
def inset_caption_spot(panel, tb, cu, cv, Rpx, c_uv, r_reg_px, p_a, p_b, gap_pt=2.5):
    """Centre and box of the inset caption around a disk at (cu, cv): the free spot nearest to
    straight below, in 10 degree steps. The box keeps gap_pt from the disk, the region circle and the
    connector, and passes Panel.box_free (objects, drawn marks, cell margin)."""
    gap = panel.px(gap_pt)
    w, h = tb[2] - tb[0], tb[3] - tb[1]
    seg = resample([p_a, p_b], 1.0)
    for a in sorted(range(0, 360, 10), key=lambda a: (min(abs(a - 270), 360 - abs(a - 270)), a)):
        du, dv = math.cos(math.radians(a)), -math.sin(math.radians(a))
        d = Rpx + gap + abs(du) * 0.5 * w + abs(dv) * 0.5 * h
        u, v = cu + du * d, cv + dv * d
        box = box_at(tb, u, v)
        if not panel.box_free(box):
            continue
        if ((seg[:, 0] > box[0] - gap) & (seg[:, 0] < box[2] + gap) & (seg[:, 1] > box[1] - gap)
                & (seg[:, 1] < box[3] + gap)).any():
            continue
        nx, ny = min(max(c_uv[0], box[0]), box[2]), min(max(c_uv[1], box[1]), box[3])
        if math.hypot(nx - c_uv[0], ny - c_uv[1]) < r_reg_px + gap:
            continue
        return a, u, v, box
    return None


def place_inset(fig, ov, panel, items, cam_b, a_pt, h_pt, ghost_names, texts, numbers):
    dpi = panel.dpi
    mid = 0.5 * (a_pt + h_pt)
    c_uv = cam_b.project(mid)[0]
    Rpx = INSET_R * dpi
    r_reg = INSET_R * INSET_MM / MAIN_MM
    r_reg_px = r_reg * dpi
    need = Rpx + panel.px(2.0)
    m = 0.03 * dpi
    cands = []
    for D in np.arange(0.55, 1.4001, 0.05):
        for ang in pc.tk.LEADER_ANGLES_DEG:
            du, dv = math.cos(math.radians(ang)), -math.sin(math.radians(ang))
            cu, cv = c_uv[0] + D * dpi * du, c_uv[1] + D * dpi * dv
            if cu - Rpx < m or cv - Rpx < m or cu + Rpx > panel.W - m or cv + Rpx > panel.H - m:
                continue
            iu, iv = int(cu), int(cv)
            if panel.dist_obj[iv, iu] >= need:
                tier = 0
            elif panel.dist_solid[iv, iu] >= need:
                tier = 1
            else:
                continue
            u0, u1 = int(max(0, cu - Rpx - 2)), int(min(panel.W, cu + Rpx + 3))
            v0, v1 = int(max(0, cv - Rpx - 2)), int(min(panel.H, cv + Rpx + 3))
            sub = disk_mask((v1 - v0, u1 - u0), cu - u0, cv - v0, Rpx + panel.px(1.5))
            if (panel.blocked[v0:v1, u0:u1] & sub).any():
                continue
            p_a = c_uv + np.array([du, dv]) * r_reg_px
            p_b = np.array([cu, cv]) - np.array([du, dv]) * Rpx
            P = resample([p_a, p_b], 1.0)
            crossed = panel.solid[np.clip(P[:, 1].astype(int), 0, panel.H - 1),
                                  np.clip(P[:, 0].astype(int), 0, panel.W - 1)].sum() / dpi
            cands.append((D + 0.5 * tier + 2.0 * crossed, cu, cv, tier, float(D), float(ang), p_a, p_b,
                          float(crossed)))
    if not cands:
        problem("panel b: no room for the inset disk")
        return None
    cands.sort(key=lambda z: z[0])
    mag = MAIN_MM / INSET_MM
    cap = "distal view, %.1f\u00d7" % mag
    tb2 = text_box_px(fig, panel, cap)
    best, spot = None, None
    for cand in cands:  # the cheapest disk position that also leaves room for its caption
        spot = inset_caption_spot(panel, tb2, cand[1], cand[2], Rpx, c_uv, r_reg_px, cand[6], cand[7])
        if spot is not None:
            best = cand
            break
    if best is None:
        problem("panel b: no inset disk position leaves room for the caption %r" % cap)
        best = cands[0]
    cost, cu, cv, tier, D, ang, p_a, p_b, crossed = best
    view_i = pr.view_matrix(INSET_VIEW, INSET_UP)
    ctr_i = mid @ view_i[:2].T
    cam_i = pr.camera(view_i, 2 * INSET_R, 2 * INSET_R, dpi, INSET_MM, ctr_i)
    r_i = pr.render(items, cam_i, ss=SS)
    if not pr.ground_ok(r_i.rgb):
        print("[info] inset render corners are not ground (expected: the disk is clipped)")
    fx, fy = to_fig(panel, [(cu, cv)])[0]
    ax_i = pr.draw(fig, r_i, fx - INSET_R, fy - INSET_R, zorder=1.0)
    ax_i.set_zorder(5)
    from matplotlib.patches import Circle
    clip = Circle((cam_i.w / 2.0, cam_i.h / 2.0), cam_i.w / 2.0, transform=ax_i.transData)
    for art in list(ax_i.images) + list(ax_i.lines):
        art.set_clip_path(clip)
        art.set_clip_on(True)
    P0, P1 = cam_i.project(a_pt)[0], cam_i.project(h_pt)[0]
    seg = ax_i.plot([P0[0], P1[0]], [P0[1], P1[1]], color=INK, lw=LW["silhouette"], linestyle="-",
                    solid_capstyle="butt", zorder=3)[0]
    dots = ax_i.plot([P0[0], P1[0]], [P0[1], P1[1]], linestyle="none", marker="o", markersize=LW["dot"],
                     markeredgewidth=0.0, color=INK, zorder=3.1)[0]
    for art in (seg, dots):
        art.set_clip_path(clip)
        art.set_clip_on(True)
    # outline, region circle and connector (overlay, figure inches)
    t = np.linspace(0.0, 2.0 * math.pi, 361)
    ov.plot(fx + INSET_R * np.cos(t), fy + INSET_R * np.sin(t), color=SLATEDEEP, lw=RING_PT, linestyle="-",
            zorder=12)
    rx, ry = to_fig(panel, [c_uv])[0]
    ov.plot(rx + r_reg * np.cos(t), ry + r_reg * np.sin(t), color=SLATEDEEP, lw=RING_PT, linestyle="-",
            zorder=12)
    con = to_fig(panel, [p_a, p_b])
    ov.plot(con[:, 0], con[:, 1], color=SLATEDEEP, lw=RING_PT, linestyle="-", solid_capstyle="butt", zorder=12)
    # the "6.6 mm" label inside the disk
    ix0, iy0 = fx - INSET_R, fy - INSET_R
    ip = pk.Panel("b inset", (ix0, iy0, 2 * INSET_R, 2 * INSET_R), dpi, r_i, ghost_names)
    ip.block_line([P0, P1], LW["silhouette"])
    for Q in (P0, P1):
        ip.block_disk(Q[0], Q[1], ip.px(LW["dot"] / 2.0))
    label = "%s mm" % numbers["witness"]["label_mm"]
    tb = text_box_px(fig, ip, label)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    sm = 0.5 * (P0 + P1)
    dvec = (P1 - P0) / max(1e-9, float(np.linalg.norm(P1 - P0)))
    nvec = np.array([-dvec[1], dvec[0]])
    cand = []
    for side in (1.0, -1.0):
        for along in (0.0, -0.25, 0.25, -0.5, 0.5):
            for gap_pt in (1.5, 2.5, 3.5, 5.0, 6.5):
                half = 0.5 * (abs(nvec[0]) * tw + abs(nvec[1]) * th)
                c = sm + dvec * along * float(np.linalg.norm(P1 - P0)) + nvec * side * (ip.px(gap_pt) + half)
                cand.append((gap_pt + 4 * abs(along), c))
    cand.sort(key=lambda z: z[0])
    chosen = None
    rad_ok = Rpx - ip.px(2.0)
    for tier_l in (0, 1):
        for _, c in cand:
            box = box_at(tb, c[0], c[1])
            corners = [(box[0], box[1]), (box[2], box[1]), (box[0], box[3]), (box[2], box[3])]
            if any(math.hypot(x - Rpx, y - Rpx) > rad_ok for x, y in corners):
                continue
            if tier_l == 0:
                ok = ip.box_free(box)
            else:
                ok = (ip.box_free(box, objects=False) and
                      not pk._box_sum(pk._sat(ip.solid), box[0] - ip.px(1.0), box[1] - ip.px(1.0),
                                      box[2] + ip.px(1.0), box[3] + ip.px(1.0)))
            if ok:
                chosen = (tier_l, c, box)
                break
        if chosen:
            break
    if chosen is None:
        problem("panel b inset: no room for the %r label" % label)
    else:
        tier_l, c, box = chosen
        x, y = ip.fig_xy(c[0], c[1])
        art = ov.text(x, y, label, ha="center", va="center", fontsize=FS["tick"], color=INK, zorder=22,
                      bbox=dict(pp.BOX) if tier_l else None)
        texts.append({"panel": "b", "text": label, "artist": art, "verify": False, "poly": None})
    # "distal view, 3.5x" outside the disk, at the spot found together with the disk
    disk_full = disk_mask((panel.H, panel.W), cu, cv, Rpx)
    panel.add_objects(disk_full)
    panel.block_disk(cu, cv, Rpx + panel.px(RING_PT / 2.0))
    panel.block_disk(c_uv[0], c_uv[1], r_reg_px + panel.px(RING_PT / 2.0))
    panel.block_line([p_a, p_b], RING_PT)
    placed = None
    if spot is not None:
        a_deg, u, v, box = spot
        if panel.box_free(box):
            placed = ("%d deg" % a_deg, u, v, box)
        else:
            problem("panel b: the inset caption spot is no longer free")
    if placed is not None:
        name, u, v, box = placed
        text_artist(ov, panel, u, v, cap, texts, color=SLATEDEEP)
        panel.block_box(box)
    numbers["inset"] = {"view_direction": list(INSET_VIEW), "mm_per_in": INSET_MM, "magnification": round(mag, 3),
                        "label": cap, "radius_in": INSET_R, "region_radius_in": round(r_reg, 4),
                        "centre_offset_in": round(D, 3), "centre_angle_deg": ang, "disk_tier": tier,
                        "connector_over_solid_in": round(crossed, 3),
                        "segment_label_tier": None if chosen is None else chosen[0],
                        "segment_projected_in": round(float(np.linalg.norm(P1 - P0)) / dpi, 4),
                        "caption_spot": None if placed is None else placed[0]}
    return r_i


# --- panel (c) overlays ---------------------------------------------------------------------------
def tick(p, t, n, length_px):
    d = (t + n) / math.sqrt(2.0)
    return [p - d * 0.5 * length_px, p + d * 0.5 * length_px]


def palm_dims(fig, ov, panel, cam, R, texts, numbers):
    """Stacked palm-width dimensions under the palms: M nearer, L further out."""
    A = R.A
    tb_m = text_box_px(fig, panel, "78 mm (M)")
    th_pt = (tb_m[3] - tb_m[1]) / panel.dpi * 72.0
    mm_per_pt = TOP_MM / 72.0
    (xm0, xm1), _, (zm0, _) = A.palm_box("M")
    (xl0, xl1), _, (zl0, _) = A.palm_box("L")
    z_m = zl0 - (2.5 + 0.5 * th_pt) * mm_per_pt
    z_l = z_m - (th_pt + 2.5) * mm_per_pt
    over = panel.px(2.0)
    gap1 = panel.px(1.0)
    out = {}
    for tag, x0, x1, z_edge, z_dim, text in (("M", xm0, xm1, zm0, z_m, "%g mm (M)" % (xm1 - xm0)),
                                             ("L", xl0, xl1, zl0, z_l, "%g mm (L)" % (xl1 - xl0))):
        y = 12.0
        e0 = cam.project([(x0, y, z_edge), (x0, y, z_dim)])
        e1 = cam.project([(x1, y, z_edge), (x1, y, z_dim)])
        a, b = e0[1], e1[1]
        t = (b - a) / float(np.linalg.norm(b - a))
        n = np.array([-t[1], t[0]])
        if n[1] < 0:
            n = -n  # points down the page (away from the palm)
        ext = []
        for e in (e0, e1):
            ext.append([e[0] + n * gap1, e[1] + n * over])
        ext = visible_runs(panel, ext, panel.solid, min_pt=1.0)
        tbox = text_box_px(fig, panel, text)
        tw = tbox[2] - tbox[0]
        mid = 0.5 * (a + b)
        g = 0.5 * tw + panel.px(1.5)
        pieces = [[a, mid - t * g], [mid + t * g, b]]
        ticks = [tick(a, t, n, panel.px(TICK_LEN_PT)), tick(b, t, n, panel.px(TICK_LEN_PT))]
        box = box_at(tbox, mid[0], mid[1])
        ok = panel.box_free(box) and all(panel.line_free(pc_, clear_pt=0.5) for pc_ in pieces)
        if not ok:
            problem("panel c: palm dimension %s collides" % tag)
        ov_lines(ov, panel, pieces, DIM_PT, SLATEDEEP, 13)
        ov_lines(ov, panel, ext, DIM_PT, SLATEDEEP, 13)
        ov_lines(ov, panel, ticks, TICK_PT, SLATEDEEP, 13)
        text_artist(ov, panel, mid[0], mid[1], text, texts)
        for ln in pieces + ext + ticks:
            panel.block_line(ln, DIM_PT)
        panel.block_box(box)
        out[tag] = {"x_mm": [float(x0), float(x1)], "width_mm": float(x1 - x0), "dim_line_z_mm": round(z_dim, 2),
                    "extension_from_z_mm": float(z_edge), "text": text}
    # "palm width" to the left of the stacked dimensions
    tb = text_box_px(fig, panel, "palm width", ha="right")
    am = cam.project([(xm0, 12.0, z_m), (xm1, 12.0, z_m), (xl0, 12.0, z_l), (xl1, 12.0, z_l)])
    left = float(am[:, 0].min()) - panel.px(4.0)
    vmid = 0.5 * (am[0, 1] + am[2, 1])
    box = box_at(tb, left, vmid)
    if panel.box_free(box):
        text_artist(ov, panel, left, vmid, "palm width", texts, ha="right")
        panel.block_box(box)
        out["label_side"] = "left"
    else:
        right = float(am[:, 0].max()) + panel.px(4.0)
        tb = text_box_px(fig, panel, "palm width", ha="left")
        box = box_at(tb, right, vmid)
        if panel.box_free(box):
            text_artist(ov, panel, right, vmid, "palm width", texts, ha="left")
            panel.block_box(box)
            out["label_side"] = "right"
        else:
            problem("panel c: no room for the 'palm width' label")
    numbers["palm_dimensions"] = out
    return out


def l_outline(R, cam, panel, numbers):
    items_l = ps.hand_items(R, "L", {})
    r_l = pr.render(items_l, cam, ss=SS)
    runs = visible_runs(panel, r_l.ink["ghost"], panel.solid, step=0.5, min_pt=2.0)
    numbers["size_l_outline"] = {"source_polylines": len(r_l.ink["ghost"]), "visible_runs": len(runs),
                                 "hidden_under": "solid size-M parts (the outline passes under the glove)"}
    return items_l, runs


def cover_phantom(R, cam):
    P = R.P
    y = P.COVER_Y + P.COVER_T
    (x0, x1), (z0, z1) = P.COVER_X, P.COVER_Z
    pts = cam.project([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), (x0, y, z0)])
    return pts, {"x_mm": [float(x0), float(x1)], "z_mm": [float(z0), float(z1)], "y_top_mm": float(y)}


def triad_group(fig, ov, panel, cam, texts, numbers, origin_uv):
    """Right-handed triad (+X radial, +Y dorsal, +Z distal) and the origin key, in white space."""
    dpi = panel.dpi
    L = TRIAD_IN * dpi
    o = cam.project([(0.0, 0.0, 0.0)])[0]
    arms = {}
    for ax_name, e in (("x", (1.0, 0.0, 0.0)), ("y", (0.0, 1.0, 0.0)), ("z", (0.0, 0.0, 1.0))):
        s = cam.project([e])[0] - o
        if np.linalg.norm(s) < 1e-6 * cam.scale:
            arms[ax_name] = "out" if float(cam.view[2] @ np.asarray(e)) > 0 else "in"
        else:
            arms[ax_name] = s / float(np.linalg.norm(s))
    require("panel c: +Y points out of the page (dorsal view)", isinstance(arms["y"], str) and arms["y"] == "out")
    ring_r = panel.px(2.6)
    tb_x = text_box_px(fig, panel, "X", ha="center", style="italic")
    lw_ = tb_x[2] - tb_x[0]
    lh_ = tb_x[3] - tb_x[1]
    key_text = "origin: size M\nmiddle MCP"
    tb_k = text_box_px(fig, panel, key_text, ha="left")
    kw, kh = tb_k[2] - tb_k[0], tb_k[3] - tb_k[1]
    ms_key = 4.5
    # group geometry relative to the triad origin T
    ax_ = arms["x"]
    az_ = arms["z"]
    tip_x = ax_ * (ring_r + L)
    tip_z = az_ * (ring_r + L)
    pts = np.array([tip_x + ax_ * (panel.px(2.0) + lw_), tip_z + az_ * (panel.px(2.0) + lh_),
                    np.array([ring_r + panel.px(1.0) + lw_, ring_r + lh_]), np.array([-ring_r, -ring_r])])
    gx0, gy0 = pts.min(axis=0) - panel.px(1.0)
    gx1, gy1 = pts.max(axis=0) + panel.px(1.0)
    key_dx = panel.px(ms_key) + panel.px(2.0)
    key_top = gy1 + panel.px(3.0)
    gx1 = max(gx1, gx0 + key_dx + kw)
    gy1 = key_top + kh
    w_px, h_px = gx1 - gx0, gy1 - gy0
    # left-aligned with the panel letter (LETTER_INSET_PT), so nothing in the group crowds the trim of cell (c)
    u_min = panel.px(LETTER_INSET_PT)
    pref = (u_min, panel.H - panel.margin - h_px) if origin_uv is None else origin_uv
    spot = find_spot(panel, w_px, h_px, pref, u_min=u_min)
    if spot is None:
        problem("panel c: no room for the triad")
        return None
    T = np.array([spot[0] - gx0, spot[1] - gy0])
    rec = {}
    tt = np.linspace(0.0, 2.0 * math.pi, 121)
    ring = np.stack([T[0] + ring_r * np.cos(tt), T[1] + ring_r * np.sin(tt)], axis=1)
    ov_lines(ov, panel, [ring], LW["silhouette"], AXIS_HEX["y"], 14)
    fx, fy = to_fig(panel, [T])[0]
    ov.plot([fx], [fy], linestyle="none", marker="o", markersize=1.8, markeredgewidth=0.0,
            color=AXIS_HEX["y"], zorder=14)
    for nm, d in (("x", ax_), ("z", az_)):
        p0, p1 = T + d * ring_r, T + d * (ring_r + L)
        ov_lines(ov, panel, [[p0, p1]], LW["silhouette"], AXIS_HEX[nm], 14)
        lab = p1 + d * (panel.px(2.0) + 0.5 * (lw_ if abs(d[0]) > abs(d[1]) else lh_))
        text_artist(ov, panel, lab[0], lab[1], nm.upper(), texts, style="italic")
        rec[nm] = {"screen_dir": np.round(d, 4).tolist()}
    ylab = T + np.array([ring_r + panel.px(1.0) + 0.5 * lw_, ring_r + 0.2 * lh_])
    text_artist(ov, panel, ylab[0], ylab[1], "Y", texts, style="italic")
    rec["y"] = "out of the page (dorsal)"
    # key: ring marker and text
    ky = T[1] + key_top - (-gy0) + 0.0
    kx = spot[0]
    kc = np.array([kx + 0.5 * panel.px(ms_key), spot[1] + (key_top - gy0) + 0.5 * kh])
    kxy = to_fig(panel, [kc])[0]
    origin_marker(ov, kxy)
    text_artist(ov, panel, kx + key_dx, kc[1], key_text, texts, ha="left")
    panel.block_box((spot[0], spot[1], spot[0] + w_px, spot[1] + h_px))
    numbers["triad"] = {"arms": rec, "arm_in": TRIAD_IN, "group_box_in": [round(spot[0] / dpi, 3),
                                                                          round(spot[1] / dpi, 3),
                                                                          round(w_px / dpi, 3), round(h_px / dpi, 3)]}
    return T


def origin_marker(ov, xy, zorder=15):
    ov.plot([xy[0]], [xy[1]], zorder=zorder, **pp.ring(ms=6.4, edge_pt=1.4, color="#FFFFFF"))
    ov.plot([xy[0]], [xy[1]], zorder=zorder + 0.1, **pp.ring(ms=4.5, edge_pt=0.8, color=INK))


def scale_bar(fig, ov, panel, cam, texts, numbers):
    L = SCALE_MM * cam.scale  # px
    tb = text_box_px(fig, panel, "%g mm" % SCALE_MM)
    th = tb[3] - tb[1]
    tick_h = panel.px(3.0)
    h_px = th + panel.px(1.5) + tick_h
    w_px = max(L, tb[2] - tb[0]) + panel.px(1.0)
    pref = (panel.W - 0.15 * panel.dpi - w_px, panel.H - 0.15 * panel.dpi - h_px)
    spot = find_spot(panel, w_px, h_px, pref)
    if spot is None:
        problem("panel c: no room for the scale bar")
        return
    u0 = spot[0] + 0.5 * (w_px - L)
    vb = spot[1] + h_px - 0.5 * tick_h
    ov_lines(ov, panel, [[(u0, vb), (u0 + L, vb)]], 1.2, INK, 14)
    for u in (u0, u0 + L):
        ov_lines(ov, panel, [[(u, vb - 0.5 * tick_h), (u, vb + 0.5 * tick_h)]], 0.6, INK, 14)
    text_artist(ov, panel, u0 + 0.5 * L, vb - 0.5 * tick_h - panel.px(1.5), "%g mm" % SCALE_MM, texts,
                va="bottom")
    panel.block_box((spot[0], spot[1], spot[0] + w_px, spot[1] + h_px))
    numbers["scale_bar"] = {"mm": SCALE_MM, "length_in": round(L / panel.dpi, 4),
                            "fraction_of_width": round(L / panel.W, 4),
                            "box_in": [round(spot[0] / panel.dpi, 3), round(spot[1] / panel.dpi, 3)]}


# --- panel (d) overlays ---------------------------------------------------------------------------
def exit_point(mask, p, d, max_px):
    H, W = mask.shape
    for k in np.arange(0.0, max_px, 0.5):
        q = p + d * k
        iu, iv = int(q[0]), int(q[1])
        if not (0 <= iu < W and 0 <= iv < H) or not mask[iv, iu]:
            return q, float(k)
    return p + d * max_px, float(max_px)


def plan_dim(fig, panel, cam, text, P0, P1, link_mask, true_len, traces, style):
    """Plan an aligned dimension of a link between two joint centres; nothing is drawn or reserved.
    style 'inline': the dimension line is broken around the text; 'beside': the line is whole and the
    text sits beside it, on the side away from the part. The extension lines start where a walk from
    each centre leaves the link's silhouette (pin bores, holes in the mask, are filled first).
    `traces` are (name, cell-px polyline) joint traces drawn later: a placement that would leave one
    of them without a visible run of MIN_TRACE_PT is rejected (a trace the parts already hide is not
    held against the dimension). Returns (plan, None) or (None, reason)."""
    walk = ndimage.binary_fill_holes(link_mask)
    p0, p1 = cam.project(np.array([P0, P1]))
    d = p1 - p0
    L = float(np.linalg.norm(d))
    t = d / L
    n0 = np.array([-t[1], t[0]])
    tb = text_box_px(fig, panel, text)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    ang = math.degrees(math.atan2(-t[1], t[0]))
    if ang > 90.0:
        ang -= 180.0
    elif ang <= -90.0:
        ang += 180.0
    a = math.radians(ang)
    tu = np.array([math.cos(a), -math.sin(a)])  # text baseline direction in px (y down)
    tv = np.array([math.sin(a), math.cos(a)])   # text "down" direction in px
    gap, end = panel.px(DIM_TEXT_GAP_PT), panel.px(DIM_END_MIN_PT)
    # inline: text, its gaps and a visible piece of line at each end; beside: the text keeps
    # DIM_TEXT_GAP_PT + 0.5 pt from the extension lines (which overshoot the dimension line by 2 pt)
    need = tw + 2 * gap + 2 * end if style == "inline" else tw + 2 * gap + panel.px(1.0)
    if need > L:
        return None, "%s: the projected run is %.1f pt, the text needs %.1f pt" % (
            style, L * 72.0 / panel.dpi, need * 72.0 / panel.dpi)
    base_hide = panel.solid | panel.blocked
    live = [(nm, ln) for nm, ln in traces
            if visible_runs(panel, [ln], base_hide, step=0.5, min_pt=MIN_TRACE_PT)]
    why = {}

    def miss(reason):
        why[reason] = why.get(reason, 0) + 1

    for off_pt in np.arange(6.0, 40.01, 1.0):
        for side in (1.0, -1.0):
            n = n0 * side
            o = panel.px(off_pt)
            q0, q1 = p0 + n * o, p1 + n * o
            mid = 0.5 * (q0 + q1)
            if style == "inline":
                g = 0.5 * tw + gap
                pieces = [[q0, mid - t * g], [mid + t * g, q1]]
                c = mid
            else:
                pieces = [[q0, q1]]
                c = mid + n * (gap + 0.5 * th)
            poly = [c - tu * 0.5 * tw - tv * 0.5 * th, c + tu * 0.5 * tw - tv * 0.5 * th,
                    c + tu * 0.5 * tw + tv * 0.5 * th, c - tu * 0.5 * tw + tv * 0.5 * th]
            if not panel.poly_free(poly):
                miss("text side %+d" % side)
                continue
            if not all(panel.line_free(pc_, clear_pt=1.0) for pc_ in pieces):
                miss("dimension line side %+d" % side)
                continue
            exts = []
            ok = True
            for k_end, (p, q) in enumerate(((p0, q0), (p1, q1))):
                e, k = exit_point(walk, p, n, o)
                e = e + n * panel.px(1.0)
                if k + panel.px(1.0) >= o - panel.px(1.0):
                    miss("end %d leaves the part beyond the offset, side %+d" % (k_end, side))
                    ok = False
                    break
                seg = [e, q + n * panel.px(2.0)]
                if not panel.line_free(seg, clear_pt=0.5):
                    miss("end %d extension line, side %+d" % (k_end, side))
                    ok = False
                    break
                exts.append(seg)
            if not ok:
                continue
            ticks = [tick(q0, t, n, panel.px(TICK_LEN_PT)), tick(q1, t, n, panel.px(TICK_LEN_PT))]
            plan = {"text": text, "style": style, "off_pt": float(off_pt), "side": side,
                    "lines": pieces + exts, "ticks": ticks, "poly": poly, "c": c, "ang": ang, "L": L,
                    "true_len": true_len}
            if live:
                snap = panel.snapshot()
                block_dim(panel, plan)
                hide = panel.solid | panel.blocked
                lost = [nm for nm, ln in live
                        if not visible_runs(panel, [ln], hide, step=0.5, min_pt=MIN_TRACE_PT)]
                panel.restore(snap)
                if lost:
                    miss("hides the %s trace, side %+d" % (lost[0], side))
                    continue
            return plan, None
    return None, "%s: %s" % (style, "; ".join("%s %d" % kv for kv in sorted(why.items(), key=lambda kv: -kv[1])))


def block_dim(panel, plan):
    for ln in plan["lines"] + plan["ticks"]:
        panel.block_line(ln, DIM_PT)
    panel.block_poly(plan["poly"])


def draw_dim(ov, panel, cam, plan, texts):
    ov_lines(ov, panel, plan["lines"], DIM_PT, SLATEDEEP, 13)
    ov_lines(ov, panel, plan["ticks"], TICK_PT, SLATEDEEP, 13)
    text_artist(ov, panel, plan["c"][0], plan["c"][1], plan["text"], texts, rotation=plan["ang"], verify=False,
                poly=to_fig(panel, plan["poly"]))
    proj_mm = plan["L"] / cam.scale
    return {"text": plan["text"], "style": plan["style"], "offset_pt": plan["off_pt"], "side": plan["side"],
            "text_angle_deg": round(plan["ang"], 2), "true_mm": plan["true_len"],
            "projected_mm": round(proj_mm, 3), "foreshortening": round(proj_mm / plan["true_len"], 4)}


def arm_dims(fig, ov, panel, cam, dims, owner_of, traces, texts):
    """All link dimensions in one style: the first of DIM_STYLES in which every one fits."""
    base = panel.snapshot()
    reasons = {}
    for style in DIM_STYLES:
        panel.restore(base)
        plans, failed = [], []
        for text, P0, P1, parts, true_len in dims:
            pl, why = plan_dim(fig, panel, cam, text, P0, P1, owner_of(*parts), true_len, traces, style)
            if pl is None:
                failed.append(text)
                reasons.setdefault(text, []).append(why)
                continue
            block_dim(panel, pl)
            plans.append(pl)
        if not failed:
            break
    for text in failed:
        problem("panel d: no room for the dimension %r (%s)" % (text, " | ".join(reasons[text])))
    return [draw_dim(ov, panel, cam, pl, texts) for pl in plans]


# --- panels ---------------------------------------------------------------------------------------
def pockets(obj, dpi):
    """The render footprint with its enclosed pockets and narrow inlets filled: a binary closing by a
    disk of POCKET_CLOSE_IN (two distance transforms), then hole filling. Callout labels stay out."""
    r = POCKET_CLOSE_IN * dpi
    pad = int(math.ceil(r)) + 2
    m = np.pad(obj, pad, constant_values=False)
    dil = ndimage.distance_transform_edt(~m) <= r
    closed = ndimage.distance_transform_edt(dil) > r
    return ndimage.binary_fill_holes(closed | m)[pad:-pad, pad:-pad]


def make_panel(key, r, items, dpi):
    ghosts = [it.name for it in items if it.ghost]
    p = pk.Panel(key, CELLS[key], dpi, r, ghosts)
    p.set_keepout(pockets(p.obj, dpi))
    return p


def panel_letter(fig, ov, panel, texts):
    x0, y0, w, h = panel.cell
    art = ov.text(x0 + LETTER_INSET_PT / 72.0, y0 + h, panel.key, ha="left", va="top", fontsize=FS["panel"],
                  fontweight="bold", color=INK, zorder=21)
    bb = art.get_window_extent(renderer=fig.canvas.get_renderer())
    u0, v1 = panel.cell_uv(bb.x0 / fig.dpi, bb.y0 / fig.dpi)
    u1, v0 = panel.cell_uv(bb.x1 / fig.dpi, bb.y1 / fig.dpi)
    box = (max(0.0, u0), max(0.0, v0), u1, v1)
    if not panel.box_free(box, inside=False):
        problem("panel %s: the panel letter touches the render" % panel.key)
    panel.block_box(box)
    texts.append({"panel": panel.key, "text": panel.key, "artist": art, "verify": True, "poly": None})


def expand_slots(key, names):
    """Range slots -> one (side, column x, top y, bottom y) slot every COLUMN_STEP_IN."""
    out = []
    for nm in names:
        side, xa, xb, yt, yb = SLOTS[key][nm]
        n = max(1, int(round(abs(xb - xa) / COLUMN_STEP_IN)))
        out += [(side, round(xa + (xb - xa) * k / n, 4), yt, yb) for k in range(n + 1)]
    return out


def callouts(panel, fig, specs, numbers=None):
    """Place one panel's callouts. A label that joins a column already used on its side costs
    nothing extra; opening a new column costs COLUMN_NEW_COST_IN, so labels line up when they can.
    If any callout fails, the panel is reset and the failed ones go first, at most len(specs) + 1
    orders in all. The order with the fewest failures of required callouts, then of optional ones,
    then the lowest total cost, is kept. A spec may say optional=True: if it cannot be placed it is
    dropped and recorded in numbers['dropped_callouts'] instead of being a problem. A spec without
    slots may use either side of the whole cell."""
    base = panel.snapshot()
    order = list(range(len(specs)))
    tried, best = set(), None
    while tuple(order) not in tried and len(tried) <= len(specs):
        tried.add(tuple(order))
        panel.restore(base)
        cols = {"L": [], "R": []}
        failed, cost = [], 0.0
        n_req = n_opt = 0
        for i in order:
            text, kw = specs[i]
            kw = dict(kw)
            optional = kw.pop("optional", False)
            slots = tuple(s + (0.0 if any(abs(s[1] - c) < 1e-6 for c in cols[s[0]]) else COLUMN_NEW_COST_IN,)
                          for s in expand_slots(panel.key, kw.pop("slots", ("L", "R"))))
            rec = panel.place(pk.Callout(text, slots=slots, **kw), fig)
            if rec is None:
                failed.append(i)
                if optional:
                    n_opt += 1
                    panel.problems.pop()  # recorded as dropped below, not as a problem
                else:
                    n_req += 1
                continue
            cols["L" if rec["ha"] == "right" else "R"].append(round(rec["text_xy"][0] / panel.dpi, 4))
            cost += rec["cost"]
        score = (n_req, n_opt, cost)
        if best is None or score < best[0]:
            best = (score, panel.snapshot(), list(order), list(failed))
        if not failed:
            break
        order = failed + [i for i in order if i not in failed]
    panel.restore(best[1])
    if len(tried) > 1:
        print("[callouts] panel %s: %d orders tried; kept %s with %d required and %d optional failures"
              % (panel.key, len(tried), best[2], best[0][0], best[0][1]))
    for i in best[3]:
        text, kw = specs[i]
        if kw.get("optional"):
            print("[callouts] panel %s: optional callout %r dropped (no valid placement)"
                  % (panel.key, text.replace("\n", " ")))
            if numbers is not None:
                numbers.setdefault("dropped_callouts", []).append({"panel": panel.key,
                                                                   "text": text.replace("\n", " ")})
    return panel.placed


def ascii_map(panel, step_in=0.1):
    s = max(1, int(round(step_in * panel.dpi)))
    rows = []
    for v in range(0, panel.H, s):
        row = []
        for u in range(0, panel.W, s):
            sol = panel.solid[v:v + s, u:u + s].any()
            gh = panel.ghost[v:v + s, u:u + s].any()
            bl = panel.blocked[v:v + s, u:u + s].any()
            row.append("#" if sol else ("g" if gh else ("+" if bl else ".")))
        rows.append("%4.1f %s" % (v / panel.dpi, "".join(row)))
    head = "     " + "".join(str(int(k * step_in) % 10) if abs((k * step_in) % 1) < 1e-6 else " "
                             for k in range(len(rows[0]) - 5))
    print("[map %s] ('#' solid, 'g' ghost, '+' drawn, '.' free; columns every %.1f in)" % (panel.key, step_in))
    print(head)
    for r_ in rows:
        print(r_)


def main():
    ap = argparse.ArgumentParser(description="Fig 1 hero plate (glove1 R12 CAD)")
    ap.add_argument("--draft", metavar="OUT.png", help="write a draft PNG here and nothing else")
    ap.add_argument("--grid", action="store_true", help="draft: 0.25 in grid and cell outlines")
    ap.add_argument("--dpi", type=float, default=None)
    ap.add_argument("--maps", action="store_true", help="print occupancy maps of the cells")
    args = ap.parse_args()
    final = args.draft is None
    dpi = float(args.dpi or (DPI_FINAL if final else DPI_DRAFT))
    if abs(FW - 6.5) > 1e-9:
        raise SystemExit("plate width must be 6.5 in")
    t_start = time.time()
    pc.style()
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    R = pc.use_revision(REV)
    K = R.K
    wkey, wit, rec = witness()
    qL = K.full(dict(wit["q"]))
    numbers = {"revision": {"rev": REV, "commit": R.commit, "provisional": True,
                            "latest_verified": pc.LATEST_VERIFIED}, "witness_key": wkey, "panels": {}}

    items_a, shapes_a = ps.glove_items(R, "M", {}, skip=("cuff",))
    items_b, shapes_b = ps.glove_items(R, "L", qL, skip=("cuff",))
    geo, a_pt, h_pt = geometry_checks(R, rec, qL, items_a, items_b)
    numbers.update(geo)
    numbers["witness"]["r11_d_links_fcl_mm"] = wit["by_revision"]["r11"]["d_links_fcl"]
    items_c, shapes_c = ps.glove_items(R, "M", {}, skip=("cuff", "rack_cover"))
    items_d, shapes_d, traces_d, dims_d = exploded_arm(R)
    shapes = set(shapes_a) | set(shapes_b) | set(shapes_c) | set(shapes_d)

    fig = pc.figure(FW, FH)
    ov = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ov.set_xlim(0.0, FW)
    ov.set_ylim(0.0, FH)
    ov.set_axis_off()
    ov.set_zorder(10)
    texts = []
    panels = {}
    cams = {}

    # (a) and (b): same view, same scale
    view_m = pr.view_matrix(MAIN_VIEW, MAIN_UP)
    for key, items in (("a", items_a), ("b", items_b)):
        x0, y0, w, h = CELLS[key]
        lo, hi = pr.bounds_cam(items, view_m)
        ctr = 0.5 * (lo + hi) - np.asarray(SHIFT[key]) * MAIN_MM
        cam = pr.camera(view_m, w, h, dpi, MAIN_MM, ctr)
        t0 = time.time()
        r = pr.render(items, cam, ss=SS)
        require("panel %s: ground is exactly white at the corners" % key, pr.ground_ok(r.rgb))
        pr.draw(fig, r, x0, y0)
        panels[key] = make_panel(key, r, items, dpi)
        cams[key] = (cam, MAIN_VIEW, MAIN_UP, ctr)
        numbers["panels"][key] = {"camera": camera_record(cam, MAIN_VIEW, MAIN_UP, ctr),
                                  "framing": framing(cam, items), "render": r.stats,
                                  "render_s": round(time.time() - t0, 2)}
        print("[render] %s %.1fs %s" % (key, time.time() - t0, numbers["panels"][key]["framing"]))

    # (c) dorsal view
    x0, y0, w, h = CELLS["c"]
    view_t = pr.view_matrix(TOP_VIEW, TOP_UP)
    hand_l = ps.hand_items(R, "L", {})
    (xl0, xl1), _, (zl0, _) = R.A.palm_box("L")
    extra = [(xl0, 12.0, zl0 - 40.0), (xl1, 12.0, zl0 - 40.0)]
    lo, hi = pr.bounds_cam(items_c + hand_l, view_t, extra)
    ctr = 0.5 * (lo + hi) - np.asarray(TOP_SHIFT) * TOP_MM
    cam_c = pr.camera(view_t, w, h, dpi, TOP_MM, ctr)
    t0 = time.time()
    r_c = pr.render(items_c, cam_c, ss=SS)
    require("panel c: ground is exactly white at the corners", pr.ground_ok(r_c.rgb))
    pr.draw(fig, r_c, x0, y0)
    panels["c"] = make_panel("c", r_c, items_c, dpi)
    cams["c"] = (cam_c, TOP_VIEW, TOP_UP, ctr)
    numbers["panels"]["c"] = {"camera": camera_record(cam_c, TOP_VIEW, TOP_UP, ctr),
                              "framing": framing(cam_c, items_c + hand_l), "render": r_c.stats}
    print("[render] c %.1fs %s" % (time.time() - t0, numbers["panels"]["c"]["framing"]))

    # (d) exploded arm
    x0, y0, w, h = CELLS["d"]
    view_d = pr.view_matrix(EXPL_VIEW, EXPL_UP)
    mm_d, ctr_d = pr.fit_scale(items_d, view_d, w, h, EXPL_FILL)
    cam_d = pr.camera(view_d, w, h, dpi, mm_d, ctr_d)
    t0 = time.time()
    r_d = pr.render(items_d, cam_d, ss=SS)
    require("panel d: ground is exactly white at the corners", pr.ground_ok(r_d.rgb))
    pr.draw(fig, r_d, x0, y0)
    panels["d"] = make_panel("d", r_d, items_d, dpi)
    cams["d"] = (cam_d, EXPL_VIEW, EXPL_UP, ctr_d)
    numbers["panels"]["d"] = {"camera": camera_record(cam_d, EXPL_VIEW, EXPL_UP, ctr_d),
                              "framing": framing(cam_d, items_d), "render": r_d.stats,
                              "explode_dy_dz_mm": {k: list(v) for k, v in EXPLODE.items()}}
    print("[render] d %.1fs %s" % (time.time() - t0, numbers["panels"]["d"]["framing"]))

    for key in "abcd":
        panel_letter(fig, ov, panels[key], texts)

    # (b): inset first, then callouts
    pb = panels["b"]
    ghosts_b = [it.name for it in items_b if it.ghost]
    place_inset(fig, ov, pb, items_b, cams["b"][0], a_pt, h_pt, ghosts_b, texts, numbers)
    cover_txt = "rack cover, top\n%g mm above\ndorsum" % numbers["heights_above_dorsum_mm"]["rack_cover_top"]
    callouts(pb, fig, [
        ("R12 outboard-\nstepped links",
         dict(own=("index_link1", "index_link2", "ring_link1", "ring_link2"), optional=True)),
        (cover_txt, dict(own=("rack_cover",), slots=("R",))),
        ("reference capsule\nhand, size L", dict(own=("hand_*",))),
    ], numbers)

    # (a) callouts (the cap is called out in (d))
    pa = panels["a"]
    arm_parts = ("carriage", "link1", "idler", "coupler", "link2", "saddle")
    callouts(pa, fig, [
        ("six pushrods with\nM2 ball links", dict(own=("index_rod_*", "middle_rod_*", "ring_rod_*"))),
        ("finger arms (3)", dict(own=tuple("%s_%s" % (f, p) for f in ("index", "middle", "ring")
                                           for p in arm_parts))),
        ("13 XL330-M077-T\nservo envelopes", dict(own=("servo_*",))),
        ("four-servo\nthumb arm", dict(own=("thumb_*",))),
        ("reference capsule\nhand, size M", dict(own=("hand_*",))),
    ], numbers)

    # (c): outline, phantom, dimensions, triad, scale bar, then callouts
    pcn = panels["c"]
    items_l, runs_l = l_outline(R, cam_c, pcn, numbers)
    ov_lines(ov, pcn, runs_l, OUTLINE_PT, SLATE, 11, dashes=OUTLINE_DASH)
    pcn.block_lines(runs_l, OUTLINE_PT)
    rect, cov = cover_phantom(R, cam_c)
    ov_lines(ov, pcn, [rect], PHANTOM_PT, SLATEDEEP, 11, dashes=PHANTOM_DASH)
    pcn.block_line(rect, PHANTOM_PT)
    numbers["rack_cover_phantom"] = cov
    palm_dims(fig, ov, pcn, cam_c, R, texts, numbers)
    o_uv = cam_c.project([(0.0, 0.0, 0.0)])[0]
    origin_marker(ov, to_fig(pcn, [o_uv])[0])
    pcn.block_disk(o_uv[0], o_uv[1], pcn.px(3.2))
    triad_group(fig, ov, pcn, cam_c, texts, numbers, None)
    scale_bar(fig, ov, pcn, cam_c, texts, numbers)
    shape_c = (pcn.H, pcn.W)
    outline_mask = pk.line_mask(shape_c, runs_l, pcn.px(2.0))
    rect_mask = pk.line_mask(shape_c, [rect], pcn.px(2.0))
    callouts(pcn, fig, [
        ("size L capsule\noutline", dict(own_mask=outline_mask, start_free_pt=2.5)),
        ("rack cover\n(removed)",
         dict(own_mask=rect_mask | panels["c"].render.owner_of("deck"), anchor_mask=rect_mask,
              start_free_pt=2.5)),
    ], numbers)

    # (d): dimensions first, then the joint traces (broken around the dimensions), then callouts
    pd_ = panels["d"]
    trace_px = [(nm, cam_d.project(np.array([P0, P1]))) for nm, P0, P1 in traces_d]
    dim_recs = arm_dims(fig, ov, pd_, cam_d, dims_d, r_d.owner_of, trace_px, texts)
    numbers["arm_dimensions"] = dim_recs
    hide_d = pd_.solid | pd_.blocked
    runs_d, trace_recs = [], []
    for nm, ln in trace_px:
        rr = visible_runs(pd_, [ln], hide_d, step=0.5, min_pt=2.0)
        if not visible_runs(pd_, [ln], hide_d, step=0.5, min_pt=MIN_TRACE_PT):
            problem("panel d: the %s trace is hidden" % nm)
        runs_d += rr
        trace_recs.append({"joint": nm, "visible_runs": len(rr), "visible_in": round(
            sum(float(np.hypot(*np.diff(r_, axis=0).T).sum()) for r_ in rr) / pd_.dpi, 3)})
    ov_lines(ov, pd_, runs_d, TRACE_PT, SLATE, 11, dashes=TRACE_DASH)
    pd_.block_lines(runs_d, TRACE_PT)
    numbers["traces"] = trace_recs
    callouts(pd_, fig, [
        ("carriage", dict(own=("carriage",))),
        ("idler", dict(own=("idler",))),
        ("coupler", dict(own=("coupler",))),
        ("middle-phalanx\ncap, 1.1 g", dict(own=("saddle",))),
        ("MCP pushrod", dict(own=("rod_B*",))),
        ("PIP pushrod", dict(own=("rod_C*",))),
    ], numbers)

    for key in "abcd":
        panels[key].draw(ov)
    fig.canvas.draw()
    # verification
    for key in "abcd":
        p = panels[key]
        extra_arts = [(t["text"], t["artist"]) for t in texts if t["panel"] == key and t["verify"]]
        p.verify(fig, extra_arts)
    rnd = fig.canvas.get_renderer()
    polys = []
    for p in panels.values():
        for rec_ in p.placed:
            bb = rec_["artist"].get_window_extent(renderer=rnd)
            polys.append((rec_["text"], bb))
    for t in texts:
        if t["poly"] is not None:
            polys.append((t["text"], np.asarray(t["poly"], float)))
        else:
            polys.append((t["text"], t["artist"].get_window_extent(renderer=rnd)))
    shapes_in = []
    for name, g in polys:
        if isinstance(g, np.ndarray):
            shapes_in.append((name, g))
        else:
            x0_, y0_, x1_, y1_ = (v / fig.dpi for v in (g.x0, g.y0, g.x1, g.y1))
            shapes_in.append((name, np.array([(x0_, y0_), (x1_, y0_), (x1_, y1_), (x0_, y1_)])))
    for i in range(len(shapes_in)):
        for j in range(i + 1, len(shapes_in)):
            if sat_overlap(shapes_in[i][1], shapes_in[j][1]):
                problem("texts overlap: %r and %r" % (shapes_in[i][0].replace("\n", " "),
                                                       shapes_in[j][0].replace("\n", " ")))
    all_problems = PROBLEMS + [m for p in panels.values() for m in p.problems]
    for key in "abcd":
        numbers["panels"][key]["callouts"] = panels[key].records()
    numbers["qa"] = {"problems": len(all_problems), "texts_checked": len(shapes_in)}
    print("[qa] %d problems; %d texts; %.1fs" % (len(all_problems), len(shapes_in), time.time() - t_start))
    if args.maps:
        for key in "abcd":
            ascii_map(panels[key])

    if not final:
        if args.grid:
            from matplotlib.lines import Line2D
            for gx in np.arange(0.0, FW + 1e-6, 0.25):
                fig.add_artist(Line2D([gx / FW] * 2, [0, 1], color="#FF0000" if abs(gx % 1) < 1e-6 else "#FFB0B0",
                                      lw=0.3, linestyle="-", zorder=50))
            for gy in np.arange(0.0, FH + 1e-6, 0.25):
                fig.add_artist(Line2D([0, 1], [gy / FH] * 2, color="#FF0000" if abs(gy % 1) < 1e-6 else "#FFB0B0",
                                      lw=0.3, linestyle="-", zorder=50))
            for (x0_, y0_, w_, h_) in CELLS.values():
                fig.add_artist(Line2D([x0_ / FW, (x0_ + w_) / FW, (x0_ + w_) / FW, x0_ / FW, x0_ / FW],
                                      [y0_ / FH, y0_ / FH, (y0_ + h_) / FH, (y0_ + h_) / FH, y0_ / FH],
                                      color="#0000FF", lw=0.5, linestyle="-", zorder=50))
        pp.finalize(fig)
        fig.savefig(args.draft, dpi=dpi)
        print("[draft] saved %s at %g dpi" % (args.draft, dpi))
        for m in all_problems:
            print("[draft problem] " + m)
        return 0

    if all_problems:
        raise SystemExit("Fig 1: %d layout problems; nothing saved" % len(all_problems))
    outs = pp.save_checked(fig, STEM, DPI_FINAL)
    png = pc.FIGDIR / ("%s.png" % STEM)
    info = pc.png_info(png)
    numbers["png"] = info
    sources = ps.sources(R, shapes)
    for relpath in ("README.md", "docs/assembly.md", "cad/assembly.py", "cad/kinematics.py",
                    "cad/parameters.py", "cad/check.py"):
        sources.append({"repo": "glove1", "commit": R.commit, "path": relpath,
                        "sha256": pc.sha256(R.root / relpath), "licence": "original"})
    helpers = {n: pc.sha256(pc.SCRIPTS / n) for n in ("p11render.py", "p11scene.py", "p11plot.py",
                                                      "p11callout.py", "p11geom.py")}
    notes = [
        "Digital render of the glove1 R12 CAD (9564dd1, provisional); not a photograph. No glove1 hardware has "
        "been ordered, printed or assembled. The hand is the checker's capsule reference model, not a scan.",
        "Orthographic three-quarter views in (a) and (b), not perspective: the plate spec allows only orthographic "
        "projection.",
        "The cuff is omitted in every panel. In (c) the rack cover is removed and drawn as a phantom outline.",
        "Servos are the checker's XL330-M077-T envelope boxes with a horn disc (cad.check._servo).",
        "Inset (b): distal view at %.1fx. The segment is the python-fcl closest approach at R12: %.4f mm (exact "
        "capsule distance %.4f mm), labelled 6.6 mm. At R11 (3239eae) the same pose gives %.4f mm."
        % (MAIN_MM / INSET_MM, rec["d_links_fcl"], rec["d_links_exact"], wit["by_revision"]["r11"]["d_links_fcl"]),
        "Palm widths are the capsule palm boxes (cad.assembly.palm_box): 78 mm (M) and 86 mm (L). The nominal "
        "breadth parameters are 84 mm and 93 mm (HANDS[size].breadth).",
        "Deck plate top is 6 mm above the dorsum. The rack cover top is 60.5 mm above it (the caption's "
        "'deck about 60 mm').",
        "link1 and link2 lengths are labelled as true lengths on the oblique exploded view; the foreshortening "
        "is recorded in numbers.arm_dimensions. Dimension style: %s (all link dimensions share one style; "
        "'beside' = unbroken dimension line with the text beside it, used when the broken-line style does not "
        "fit the shorter projected link2)." % ("/".join(sorted({d_["style"] for d_ in dim_recs if d_})) or "none"),
        "(d) is an exploded side view of the middle finger arm at HAND_HOME (view direction %s), not an overhead "
        "view. Each part is shifted in its own Y-Z plane (numbers.panels.d.explode_dy_dz_mm); dashed traces join "
        "the mating joint centres." % (list(EXPL_VIEW),),
        "Callout placement: the 1.1 g middle-phalanx cap is called out only in (d); the rack-cover top height is "
        "called out in (b); (c) carries no heights. The servo callout in (a) anchors on a visible servo "
        "envelope (the deck servos sit under the rack cover).",
        "Optional callouts dropped for lack of room: %s." % (
            ", ".join("(%s) %s" % (d_["panel"], d_["text"]) for d_ in numbers.get("dropped_callouts", []))
            or "none"),
    ]
    numbers["checks"] = CHECKS
    pc.write_sidecar(STEM, __file__, width_in=FW, height_in=FH, dpi=DPI_FINAL, kind="plate",
                     data=[pc.DATADIR / "witnesses.json"], sources=sources, numbers=numbers, notes=notes,
                     extra={"helpers_sha256": helpers, "plate": "figures/%s.plate.json" % STEM})
    tones = {k: list(v) for k, v in pc.TONES.items() if k in ("subject", "metal", "neutral", "ghost")}
    q_by_panel = {"a": ("M", "HAND_HOME", K.full({})), "b": ("L", "L_F1_min", qL), "c": ("M", "HAND_HOME", K.full({})),
                  "d": ("M", "HAND_HOME (exploded)", K.full({}))}
    plate = {
        "schema": "tk-plate/1", "paper": pc.PAPER, "stem": STEM, "type": "P2/P3 multi-panel",
        "honesty": pc.HONESTY + "; the hand is the checker's capsule reference model, not a scanned hand",
        "sources": sources,
        "pose": {"source": "glove1 cad.kinematics HAND_HOME and the L_F1_min witness (figures/data/witnesses.json)",
                 "panels": {k: {"size": s, "name": nm,
                                "joints_deg": {j: float(v) for j, v in q.items()},
                                "joints_rad": {j: round(math.radians(float(v)), 6) for j, v in q.items()}}
                            for k, (s, nm, q) in q_by_panel.items()}},
        "camera": {k: camera_record(c[0], c[1], c[2], c[3]) for k, c in cams.items()},
        "inset_camera": numbers.get("inset"),
        "lights": {"key_camera": [-0.45, 0.55, 0.70], "fill": None, "rim": None,
                   "note": "posterised key-only renderer (p11render): four tones per ramp, no fill or rim light"},
        "tones": {"ramps": tones, "assignment": {
            "subject": "R12 outboard-stepped index and ring link1/link2",
            "metal": "XL330 servo envelopes", "neutral": "every other printed part, pushrods and ball links",
            "ghost": "capsule reference hand (0.5 pt slate silhouette, no creases)"}},
        "edges": {"crease_deg": pr.CREASE_DEG, "depth_tol_mm": pr.DEPTH_EPS, "silhouette_pt": pr.INK_PT["sil"],
                  "crease_pt": pr.INK_PT["crease"], "ghost_pt": pr.INK_PT["ghost"]},
        "colormap": None,
        "output": {"width_in": FW, "height_in": FH, "dpi": DPI_FINAL, "supersample": SS, "formats": ["pdf", "png"]},
        "command": "python3 -B figures/scripts/fig01_hero_plate.py",
        "tools": pc.tool_versions(),
    }
    pc.dump_json(pc.FIGDIR / ("%s.plate.json" % STEM), plate)
    print("[saved] %s %s (%.1fs)" % (outs, info, time.time() - t_start))
    return 0


if __name__ == "__main__":
    sys.exit(main())
