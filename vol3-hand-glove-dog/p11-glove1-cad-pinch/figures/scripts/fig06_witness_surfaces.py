"""Fig 6 (tk2026p11): the three recorded witness poses as clearance surfaces on the middle finger, R11
(3239eae) against the provisional R12 (9564dd1). A digital render of repository CAD geometry; not a
photograph.

Following sections/06_results.tex l.26-31:
- columns M_F4_min, M_F1_min and L_F1_min (figures/data/witnesses.json); rows R11 (top) and R12 (bottom);
- each column fixes one camera and one exact joint vector q: the witness q, posed by each revision's own
  cad.assembly. The hand capsules are the same at R11 and R12 (checked to 1e-9 mm);
- the camera is the dorsal principal view (orthographic, looking along -Y: +X radial up, +Z distal right,
  +Y out of the page). Every render is a detail crop at the same 24 model mm per inch, so one 10 mm scale
  bar serves all six. The fingertip sits 0.12 in from the right edge; the proximal phalanx and the
  proximal arm parts run off the left edge;
- the middle finger is drawn as smooth display capsules (64 meridians x 32 latitude bands each, vertices
  on the smooth capsule). Each vertex is coloured, unlit, by its unsigned distance to the flexing arm's
  posed check meshes. That body set is test_clash._min_arm_pinch's d_links set: carriage, idler, link1,
  coupler, link2, the link2 barrel, the two pushrod ball links and their barrels. The colour scale is
  Fig 5's piecewise tk_diverging scale (0-2 mm on the lower half, 2-6 mm on the upper half);
- one dashed 0.5 pt isoline marks 2.0 mm (PINCH_CLEARANCE, cad/parameters.py l.84 at R12). It is
  contoured on the rendered field, so it stops at silhouettes and where the arm hides the finger;
- the black segment is the python-fcl closest approach between the check meshes (witnesses.json
  link_points_fcl, recomputed here). It is solid where visible and dashed where a surface hides it (a ray
  test in camera space against every rendered triangle);
- the flexing arm uses the neutral plate ramp with full ink. Every other hand capsule and the palm are
  ghosts. The rest of the glove is left out so that it cannot hide the colour field.

Geometry runs in two subprocesses, one per revision (glove1's package is called `cad` in every revision).
Every number is checked fail-closed against witnesses.json before anything is drawn.

Usage:
    python3 -B figures/scripts/fig06_witness_surfaces.py
        final: PDF, 600 dpi PNG, sidecar, plate.json and data/fig06_surface.json
    python3 -B figures/scripts/fig06_witness_surfaces.py --draft OUT.png [--dpi 150] [--cache DIR] [--grid]
        draft PNG only; nothing is written to figures/
    python3 -B figures/scripts/fig06_witness_surfaces.py --geom r11|r12 OUT.npz
        geometry stage (run by the main process)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

import p11common as pc

INK, SLATEDEEP, SLATE = pc.INK, pc.SLATEDEEP, pc.SLATE
STEM = "fig_witness_pose_3d_clearance_surface_before_after"
KEYS = ("r11_M_F4_min", "r11_M_F1_min", "r11_L_F1_min")
REVS = ("r11", "r12")
SEGS = ("proximal", "middle", "distal")
NB = "middle"
UV = (64, 32)  # meridians, latitude bands (sections/06 l.28: "64 x 32")
CLIP = 8.0  # mm: vertex distances above this are stored as CLIP (the colour scale saturates at 6; every
#            witness minimum, R12 included, is below 8, so the minima stored here are exact)
VERTEX_TOL = 0.15  # mm: vertex minimum may exceed the exact capsule distance by at most this
CHUNK = 200_000

CHECKS = []
PROBLEMS = []

# --- layout (inches unless stated) ----------------------------------------------------------------
VIEW, UP = (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)  # dorsal principal view: +X up, +Z right, +Y out of the page
MM_PER_IN = 24.0  # one scale for all six renders
TIP_MARGIN_IN = 0.12  # fingertip to the right edge of each render (6 % of its width)
MARGIN_FRAC = float(pc.tk.PLATE_SPEC["min_margin_frac"])
SHIFT_MM = {k: (0.0, 0.0) for k in KEYS}  # per-column window shift, camera mm (+ right / up)
FW = 6.5
LS, CW, GUT = 0.22, 2.0, 0.14  # row-label strip, render width, column gutter (10 pt)
RH, TAG, RGAP, HS, BOT = 1.62, 0.17, 0.14, 0.24, 0.66  # render, tag strip, row gap, head strip, key strip
Y_REND = {"r12": BOT, "r11": BOT + RH + TAG + RGAP}
FH = round(Y_REND["r11"] + RH + TAG + HS, 6)
X_COL = tuple(round(LS + i * (CW + GUT), 6) for i in range(len(KEYS)))
DPI_FINAL, SS = 600, 2
LETTERS = {"r11": "abc", "r12": "def"}
ROW_TEXT = {"r11": "R11 (%s)" % pc.SHORT["r11"], "r12": "R12 (%s), provisional" % pc.SHORT["r12"]}
SEG_SAMPLES, OCC_EPS, OCC_CHUNK = 201, 0.01, 4000  # closest-approach ray test: samples, depth tol (mm)
MIN_RUN_PT, MIN_ISO_PT, ISO_THIN_PX = 1.0, 1.0, 0.25
MIN_INK_PT = 1.0  # outline pieces shorter than this (isolated specks where a tiny bit of an edge is visible) dropped
ISO_PT, ISO_DASH = 0.5, tuple(pc.tk.TK_DASHES["slate"])
SEG_PT, SEG_DASH, DOT_MS = 0.9, (1.6, 1.2), 1.6
SCALE_MM, TRIAD_IN, TRIAD_RING_PT = 10.0, 0.25, 2.6
AXIS_HEX = {"x": pc.PAL["vermilion"], "y": pc.PAL["green"], "z": pc.PAL["cobalt"]}
GHOST_KEY_FRAC = 0.002  # key entry for the ghost capsules only if they cover this much of some render
CB_X, CB_Y, CB_W, CB_H = X_COL[0], 0.22, 2.30, 0.085
CB_TICKS = (0, 0.5, 1, 1.5, 2, 3, 4, 5, 6)
CB_LABEL = "middle-finger clearance to the flexing arm (mm)"
KEY_X = 3.05  # key glyph centre
TRIAD_XY = (5.50, 0.09)  # ring centre
SCALE_XY = (5.98, 0.12)  # left end of the scale bar


# --- checks ---------------------------------------------------------------------------------------
def expect(name, got, want, tol):
    ok = abs(float(got) - float(want)) <= tol
    CHECKS.append({"check": name, "got": round(float(got), 6), "want": float(want), "tol": float(tol),
                   "ok": bool(ok)})
    print("[check] %-66s got %.6f want %.6f tol %g %s" % (name, float(got), float(want), tol,
                                                            "ok" if ok else "FAIL"))
    if not ok:
        raise SystemExit("check failed: %s" % name)


def require(name, cond):
    CHECKS.append({"check": name, "ok": bool(cond)})
    print("[check] %-66s %s" % (name, "ok" if cond else "FAIL"))
    if not cond:
        raise SystemExit("check failed: %s" % name)


def problem(msg):
    PROBLEMS.append(msg)
    print("[problem] " + msg)


def witnesses():
    return json.loads((pc.DATADIR / "witnesses.json").read_text())["witnesses"]


# --- display capsule and vertex clearance ----------------------------------------------------------
def uv_capsule(p0, p1, r, n_mer=UV[0], n_lat=UV[1]):
    """Capsule surface p0-p1, radius r: n_mer meridians, n_lat latitude bands spaced evenly in arc length
    along the cap-cylinder-cap profile (length |p1 - p0| + pi r). Single pole vertices; meridian 0 lies in
    the plane of the axis and world +Y. Every vertex is on the smooth capsule. Outward-facing triangles."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    u = (p1 - p0) / L
    e1 = np.array([0.0, 1.0, 0.0]) - u[1] * u
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(u, e1)
    S, q = L + math.pi * r, 0.5 * math.pi * r
    s = np.arange(1, n_lat) * S / n_lat
    a = np.where(s <= q, -r * np.cos(s / r), np.where(s >= q + L, L + r * np.cos((S - s) / r), s - q))
    rad = np.where(s <= q, r * np.sin(s / r), np.where(s >= q + L, r * np.sin((S - s) / r), r))
    th = 2.0 * math.pi * np.arange(n_mer) / n_mer
    dirs = np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2
    ring = p0 + a[:, None, None] * u + rad[:, None, None] * dirs[None, :, :]
    verts = np.vstack([p0 - r * u, ring.reshape(-1, 3), p1 + r * u])
    j = np.arange(n_mer)
    jn = (j + 1) % n_mer
    top = 1 + (n_lat - 1) * n_mer
    faces = [np.stack([np.zeros(n_mer, np.int64), 1 + jn, 1 + j], axis=1)]
    for k in range(1, n_lat - 1):
        lo, hi = 1 + (k - 1) * n_mer, 1 + k * n_mer
        faces.append(np.stack([lo + j, lo + jn, hi + jn], axis=1))
        faces.append(np.stack([lo + j, hi + jn, hi + j], axis=1))
    last = 1 + (n_lat - 2) * n_mer
    faces.append(np.stack([np.full(n_mer, top, np.int64), last + j, last + jn], axis=1))
    return verts, np.vstack(faces).astype(np.int64)


def capsule_checks(tag, verts, faces, p0, p1, r):
    import p11geom as G
    d, _ = G.point_segment_distance(verts, p0, p1)
    expect("%s: vertices on the smooth capsule (max |dist - r|, mm)" % tag, float(np.abs(d - r).max()), 0.0, 1e-9)
    require("%s: %d vertices, %d faces" % (tag, len(verts), len(faces)),
            len(verts) == 2 + (UV[1] - 1) * UV[0] and len(faces) == 2 * UV[0] * (UV[1] - 1))
    t = verts[faces]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    c = t.mean(axis=1)
    _, foot = G.point_segment_distance(c, p0, p1)
    require("%s: every triangle faces outward" % tag, bool((np.einsum("ij,ij->i", n, c - foot) > 0).all()))


def vertex_clearance(verts, tris, clip=CLIP):
    """Unsigned distance from each vertex to a triangle soup, exact up to `clip` (clipped above).
    A triangle can be within clip of a vertex only if the vertex is within clip + (its centroid-to-corner
    radius) of its centroid, so the KD-tree query below never misses a candidate."""
    import p11geom as G
    from scipy.spatial import cKDTree
    cen = tris.mean(axis=1)
    rad = np.linalg.norm(tris - cen[:, None, :], axis=2).max(axis=1)
    lists = cKDTree(verts).query_ball_point(cen, clip + rad + 1e-6, return_sorted=False)
    counts = np.fromiter((len(x) for x in lists), np.int64, len(lists))
    out = np.full(len(verts), np.inf)
    if counts.sum():
        vi = np.concatenate([np.asarray(x, np.int64) for x in lists if len(x)])
        ti = np.repeat(np.arange(len(tris)), counts)
        for s in range(0, len(vi), CHUNK):
            v, t = vi[s:s + CHUNK], ti[s:s + CHUNK]
            cp = G.closest_point_on_triangles(verts[v], tris[t, 0], tris[t, 1], tris[t, 2])
            np.minimum.at(out, v, np.linalg.norm(cp - verts[v], axis=1))
    return np.minimum(out, clip), int(counts.sum())


# --- geometry stage (one revision per process) -----------------------------------------------------
def geom_stage(rev, out_path):
    import p11geom as G
    import p11sweep as SW
    t0 = time.time()
    W = witnesses()
    arrays, panels, evs = {}, {}, {}
    for key in KEYS:
        w = W[key]
        size, fam = w["size"], w["family"]
        F = SW.FAMILIES[fam]
        flex, nb = F["flex"], F["nb"]
        require("%s %s: neighbour finger is the middle finger" % (rev, key), nb == NB)
        if size not in evs:
            evs[size] = SW.Evaluator(rev, size)
        ev = evs[size]
        q = dict(w["q"])
        b = w["by_revision"][rev]
        rec = ev.dist(q, flex, nb, data=True)
        expect("%s %s: python-fcl d_links (mm)" % (rev, key), rec["d_links"], b["d_links_fcl"], 1e-4)
        require("%s %s: closest bodies %s / %s" % (rev, key, b["link_item"], b["link_seg"]),
                rec["link_item"] == b["link_item"] and rec["link_seg"] == b["link_seg"])
        dp = float(np.abs(np.asarray(rec["link_points"]) - np.asarray(b["link_points_fcl"])).max())
        expect("%s %s: closest points (max coordinate difference, mm)" % (rev, key), dp, 0.0, 1e-3)
        items, _ball, _poses = ev.link_items(q, flex)
        shape_of = {i.name: i.shape for i in ev.A.instances(size)}
        names, kinds, shapes, tris_all = [], [], [], []
        for i, (name, kind, mesh, xf) in enumerate(items):
            xf = np.asarray(xf, float)
            arrays["%s_arm%d_v" % (key, i)] = np.asarray(mesh.vertices, float) @ xf[:3, :3].T + xf[:3, 3]
            arrays["%s_arm%d_f" % (key, i)] = np.asarray(mesh.faces, np.int64)
            tris_all.append(ev._posed_tris(name, mesh, xf))
            names.append(name)
            kinds.append(kind)
            shapes.append(shape_of.get(name) if kind == "mesh" else None)
        T = np.vstack(tris_all)
        caps = ev.A.hand_capsules(size, q)
        seg_rec = {}
        for seg in SEGS:
            p0, p1, r = caps["%s_%s" % (nb, seg)]
            p0, p1, r = np.asarray(p0, float), np.asarray(p1, float), float(r)
            V, Fc = uv_capsule(p0, p1, r)
            capsule_checks("%s %s %s_%s display mesh" % (rev, key, nb, seg), V, Fc, p0, p1, r)
            d, pairs = vertex_clearance(V, T)
            ex, ps_, pm_ = G.segment_triangles_distance(p0, p1, T)
            ex = float(ex) - r
            arrays["%s_%s_v" % (key, seg)] = V
            arrays["%s_%s_f" % (key, seg)] = Fc
            arrays["%s_%s_d" % (key, seg)] = d
            k = int(np.argmin(d))
            seg_rec[seg] = {"capsule": {"p0": p0.round(6).tolist(), "p1": p1.round(6).tolist(), "r": r},
                            "exact_to_arm_mm": round(ex, 6), "vertex_min_mm": round(float(d[k]), 6),
                            "vertex_min_at": V[k].round(4).tolist(), "pairs_evaluated": pairs,
                            "vertices_below_2mm": int((d < 2.0).sum())}
            # every display vertex lies on the smooth capsule, so it is at least (axis distance - r) from
            # the arm; the stored distances are clipped at CLIP, so compare against min(exact, CLIP)
            require("%s %s %s_%s: vertex minimum %.4f >= min(exact %.4f, clip %.1f) - 1e-6"
                    % (rev, key, nb, seg, float(d[k]), ex, CLIP), float(d[k]) >= min(ex, CLIP) - 1e-6)
        # the exact numbers in witnesses.json
        seg = b["exact_seg"].split("_", 1)[1]
        p0, p1, r = caps[b["exact_seg"]]
        it = names.index(b["exact_item"])
        dd, _, _ = G.segment_triangles_distance(np.asarray(p0, float), np.asarray(p1, float), tris_all[it])
        expect("%s %s: exact distance %s to smooth %s (mm)" % (rev, key, b["exact_item"], b["exact_seg"]),
               float(dd) - float(r), b["d_links_exact"], 1e-4)
        ex_min = min(v["exact_to_arm_mm"] for v in seg_rec.values())
        expect("%s %s: exact distance, whole arm to smooth middle finger (mm)" % (rev, key), ex_min,
               b["d_links_exact"], 1e-4)
        gap = seg_rec[seg]["vertex_min_mm"] - seg_rec[seg]["exact_to_arm_mm"]
        require("%s %s: exact minimum %.4f mm is below the clip %.1f mm" % (rev, key, ex_min, CLIP), ex_min < CLIP)
        require("%s %s: display-vertex minimum exceeds the exact distance by %.4f mm (<= %.2f)"
                % (rev, key, gap, VERTEX_TOL), -1e-6 <= gap <= VERTEX_TOL)
        panels[key] = {
            "size": size, "family": fam, "flex": flex, "q": q, "q_full": {k_: float(v_) for k_, v_ in
                                                                          ev.K.full(q).items()},
            "arm_items": names, "arm_kinds": kinds, "arm_shapes": shapes,
            "arm_triangles": int(len(T)),
            "fcl": {"d_links": round(rec["d_links"], 6), "link_item": rec["link_item"], "link_seg": rec["link_seg"],
                    "points": rec["link_points"]},
            "exact": {"d_links": b["d_links_exact"], "item": b["exact_item"], "seg": b["exact_seg"]},
            "segments": seg_rec,
            "ghost_capsules": [[n_, np.asarray(c_[0], float).round(6).tolist(), np.asarray(c_[1], float).round(6).tolist(),
                                float(c_[2])] for n_, c_ in sorted(caps.items()) if not n_.startswith(NB + "_")],
            "palm_box": [list(map(float, ab)) for ab in ev.A.palm_box(size)],
        }
    R = next(iter(evs.values())).R
    meta = {"rev": rev, "commit": pc.COMMITS[rev], "panels": panels, "checks": CHECKS,
            "files": {p: pc.sha256(R.root / p) for p in ("cad/assembly.py", "cad/check.py", "cad/kinematics.py",
                                                         "cad/parameters.py", "tests/test_clash.py")},
            "seconds": round(time.time() - t0, 1)}
    np.savez_compressed(out_path, meta=np.array(json.dumps(meta)), **arrays)
    print("[geom] %s written in %.1fs" % (rev, time.time() - t0))


def run_geometry(cache=None):
    tmp = None
    if cache:
        d = Path(cache)
        d.mkdir(parents=True, exist_ok=True)
    else:
        tmp = tempfile.TemporaryDirectory()
        d = Path(tmp.name)
    paths, procs = {}, {}
    for rev in REVS:
        paths[rev] = d / ("geom_%s.npz" % rev)
        if cache and paths[rev].exists():
            continue
        procs[rev] = subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "--geom", rev,
                                       str(paths[rev])], env=dict(os.environ))
    for rev, p in procs.items():
        if p.wait() != 0:
            raise SystemExit("geometry stage %s failed" % rev)
    out = {}
    for rev in REVS:
        with np.load(paths[rev], allow_pickle=False) as z:
            g = {k: z[k] for k in z.files if k != "meta"}
            g["meta"] = json.loads(str(z["meta"]))
        out[rev] = g
    if tmp is not None:
        tmp.cleanup()
    return out


# --- scene items ------------------------------------------------------------------------------------
def panel_items(g, key):
    import p11render as pr
    import p11scene as ps
    m = g["meta"]["panels"][key]
    items = [pr.Item("%s_%s" % (NB, seg), g["%s_%s_v" % (key, seg)], g["%s_%s_f" % (key, seg)],
                     scalar=g["%s_%s_d" % (key, seg)]) for seg in SEGS]
    for i, name in enumerate(m["arm_items"]):
        items.append(pr.Item(name, g["%s_arm%d_v" % (key, i)], g["%s_arm%d_f" % (key, i)], ramp="neutral"))
    for name, p0, p1, r in m["ghost_capsules"]:
        items.append(pr.mesh_item("hand_" + name, ps.capsule_between(p0, p1, r, (16, 32)), ramp="ghost", ghost=True))
    items.append(pr.mesh_item("hand_palm", ps.box_mesh(m["palm_box"]), ramp="ghost", ghost=True))
    return items


def norm(v):
    """Fig 5's piecewise-linear scale: 0-2 mm -> 0-0.5, 2-6 mm -> 0.5-1 (clipped)."""
    v = np.asarray(v, dtype=float)
    u = np.where(v < 2.0, 0.25 * v, 0.5 + 0.125 * (v - 2.0))
    return np.clip(u, 0.0, 1.0)


def pinch_clearance():
    """PINCH_CLEARANCE at R12 (cad/parameters.py l.84), as Fig 5 reads it."""
    lines = (pc.rev_root("r12") / "cad" / "parameters.py").read_text().splitlines()
    m = re.match(r"PINCH_CLEARANCE = ([\d.]+)\s", lines[83])
    if not m:
        raise SystemExit("R12 parameters.py l.84 changed: %r" % lines[83][:60])
    return float(m.group(1))


# --- framing, overlays ------------------------------------------------------------------------------
def camera_record(cam, centre):
    import p11render as pr
    return {"projection": "orthographic", "direction": list(map(float, VIEW)), "up": list(map(float, UP)),
            "elevation_deg": round(pr.elevation_deg(VIEW, UP), 2), "mm_per_in": round(cam.mm_per_in, 4),
            "centre_cam_mm": [round(float(v), 3) for v in centre], "view_rows": np.round(cam.view, 6).tolist(),
            "screen": "+X radial (index side) up, +Z distal right, +Y dorsal out of the page"}


def column_framing(gs, key, view):
    """One window per column, shared by both rows. Horizontally the fingertip sits TIP_MARGIN_IN from the
    right edge. Vertically the finger, the arm (both revisions) and both closest-approach segments are
    kept inside the 6 % margins if they fit; otherwise the finger and the segments are, and the arm crops."""
    w_mm, h_mm = CW * MM_PER_IN, RH * MM_PER_IN
    fv = np.vstack([gs["r11"]["%s_%s_v" % (key, s)] for s in SEGS]) @ view.T
    tip = float(fv[:, 0].max())
    cx = tip + TIP_MARGIN_IN * MM_PER_IN - 0.5 * w_mm
    xl, xr = cx - 0.5 * w_mm, cx + 0.5 * w_mm

    def win(c):
        return c[(c[:, 0] >= xl) & (c[:, 0] <= xr)]

    fin = win(fv)
    arm, pts = [], []
    for rev in REVS:
        g = gs[rev]
        m = g["meta"]["panels"][key]
        for i in range(len(m["arm_items"])):
            c = win(g["%s_arm%d_v" % (key, i)] @ view.T)
            if len(c):
                arm.append(c)
        pts.append(np.asarray(m["fcl"]["points"], float) @ view.T)
    arm, pts = np.vstack(arm), np.vstack(pts)
    usable = h_mm * (1.0 - 2.0 * MARGIN_FRAC)
    lo_all = float(min(fin[:, 1].min(), arm[:, 1].min(), pts[:, 1].min()))
    hi_all = float(max(fin[:, 1].max(), arm[:, 1].max(), pts[:, 1].max()))
    lo_need = float(min(fin[:, 1].min(), pts[:, 1].min()))
    hi_need = float(max(fin[:, 1].max(), pts[:, 1].max()))
    mid = 0.5 * (lo_all + hi_all)
    if hi_all - lo_all <= usable:
        cy, policy = mid, "finger, arm and both segments inside the margins"
    elif hi_need - lo_need <= usable:
        cy = min(max(mid, hi_need - 0.5 * usable), lo_need + 0.5 * usable)
        policy = "finger and both segments inside the margins; the arm crops"
    else:
        cy, policy = 0.5 * (lo_need + hi_need), "finger cropped"
        problem("%s: finger and segments span %.1f mm, more than the usable %.1f mm" % (key, hi_need - lo_need,
                                                                                       usable))
    dx, dy = SHIFT_MM[key]
    centre = (cx + dx, cy + dy)
    rec = {"policy": policy, "window_mm": [round(w_mm, 3), round(h_mm, 3)], "fingertip_cam_x_mm": round(tip, 3),
           "tip_margin_in": TIP_MARGIN_IN, "y_span_all_mm": [round(lo_all, 3), round(hi_all, 3)],
           "y_span_needed_mm": [round(lo_need, 3), round(hi_need, 3)], "usable_height_mm": round(usable, 3),
           "shift_mm": [dx, dy],
           "crop": "detail: the proximal phalanx and the proximal arm parts run off the left edge"}
    return centre, rec


def isolines(r, level, dpi):
    """The `level` isoline of the rendered field (final pixels). The field is NaN wherever no scalar item is
    seen, and the masked contour stops there: at the finger silhouette and where the arm hides the finger."""
    import contourpy
    import p11render as pr
    if r.field is None or not np.isfinite(r.field).any():
        return [], [], 0.0
    z = np.ma.masked_invalid(r.field.astype(np.float64))
    H2, W2 = z.shape
    gen = contourpy.contour_generator((np.arange(W2) + 0.5) / SS, (np.arange(H2) + 0.5) / SS, z,
                                      line_type="Separate")
    pt = 72.0 / dpi
    keep, dropped, total = [], [], 0.0
    for ln in gen.lines(float(level)):
        ln = np.asarray(ln, float)
        L = float(np.hypot(*np.diff(ln, axis=0).T).sum()) * pt
        if L < MIN_ISO_PT:
            dropped.append(round(L, 3))
            continue
        keep.append(pr._thin(ln, ISO_THIN_PX))
        total += L
    return keep, dropped, total


def drop_specks(r, dpi):
    """Remove outline polylines shorter than MIN_INK_PT from a render (they print as stray dots that could be
    read as the closest-approach end dots). Returns the number dropped per ink class."""
    pt = 72.0 / dpi
    dropped = {}
    for cls, lines in r.ink.items():
        keep = [ln for ln in lines if len(ln) > 1 and float(np.hypot(*np.diff(ln, axis=0).T).sum()) * pt >= MIN_INK_PT]
        dropped[cls] = len(lines) - len(keep)
        r.ink[cls] = keep
    return dropped


def occlusion(items, view, a, b):
    """Samples along a-b (world points) and whether each is hidden: a sample is hidden when a triangle of any
    rendered item covers it in the image and lies more than OCC_EPS nearer the viewer."""
    ca, cb = np.asarray(a, float) @ view.T, np.asarray(b, float) @ view.T
    t = np.linspace(0.0, 1.0, SEG_SAMPLES)
    P = ca[None, :] + (cb - ca)[None, :] * t[:, None]
    lo, hi = np.minimum(ca[:2], cb[:2]) - 1e-6, np.maximum(ca[:2], cb[:2]) + 1e-6
    px, py, pz = P[None, :, 0], P[None, :, 1], P[None, :, 2]
    hidden = np.zeros(len(t), bool)
    by = {}
    for it in items:
        T = (it.verts @ view.T)[it.faces]
        tmin, tmax = T[:, :, :2].min(axis=1), T[:, :, :2].max(axis=1)
        sel = np.flatnonzero((tmax[:, 0] >= lo[0]) & (tmin[:, 0] <= hi[0]) & (tmax[:, 1] >= lo[1])
                             & (tmin[:, 1] <= hi[1]))
        cover = np.zeros(len(t), bool)
        for s in range(0, len(sel), OCC_CHUNK):
            Tc = T[sel[s:s + OCC_CHUNK]]
            A, B, C = Tc[:, 0, :, None], Tc[:, 1, :, None], Tc[:, 2, :, None]
            area = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
            ok = np.abs(area) > 1e-12
            area = np.where(ok, area, 1.0)
            w0 = ((B[:, 0] - px) * (C[:, 1] - py) - (B[:, 1] - py) * (C[:, 0] - px)) / area
            w1 = ((C[:, 0] - px) * (A[:, 1] - py) - (C[:, 1] - py) * (A[:, 0] - px)) / area
            w2 = 1.0 - w0 - w1
            inside = ok & (w0 >= 0.0) & (w1 >= 0.0) & (w2 >= 0.0)
            zz = w0 * A[:, 2] + w1 * B[:, 2] + w2 * C[:, 2]
            cover |= (inside & (zz > pz + OCC_EPS)).any(axis=0)
        if cover.any():
            by[it.name] = int(cover.sum())
        hidden |= cover
    return t, hidden, by


def display_runs(hidden, length_pt):
    """[t0, t1, visible] runs along the segment. Runs shorter than MIN_RUN_PT are merged into their
    neighbours for display; the raw run count is returned too."""
    n = len(hidden)
    edges = np.concatenate([[0.0], (np.arange(1, n) - 0.5) / (n - 1), [1.0]])
    runs, i0 = [], 0
    for i in range(1, n + 1):
        if i == n or hidden[i] != hidden[i0]:
            runs.append([float(edges[i0]), float(edges[i]), not bool(hidden[i0])])
            i0 = i
    raw = len(runs)
    while len(runs) > 1:
        lens = [(r_[1] - r_[0]) * length_pt for r_ in runs]
        k = int(np.argmin(lens))
        if lens[k] >= MIN_RUN_PT:
            break
        runs[k][2] = not runs[k][2]
        merged = [runs[0]]
        for r_ in runs[1:]:
            if r_[2] == merged[-1][2]:
                merged[-1][1] = r_[1]
            else:
                merged.append(r_)
        runs = merged
    return runs, raw


def draw_segment(ax, ph, pa, runs):
    for t0, t1, vis in runs:
        p0, p1 = ph + (pa - ph) * t0, ph + (pa - ph) * t1
        kw = dict(color=INK, lw=SEG_PT, zorder=1.6, clip_on=False)
        if vis:
            kw.update(linestyle="-", solid_capstyle="butt")
        else:
            kw.update(linestyle=(0, SEG_DASH), dash_capstyle="butt")
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], **kw)
    for p in (ph, pa):
        ax.plot([p[0]], [p[1]], linestyle="none", marker="o", markersize=DOT_MS, markeredgewidth=0.0, color=INK,
                zorder=1.7, clip_on=False)


def text_box(fig, art):
    bb = art.get_window_extent(renderer=fig.canvas.get_renderer())
    return (bb.x0 / fig.dpi, bb.y0 / fig.dpi, bb.x1 / fig.dpi, bb.y1 / fig.dpi)


def boxes_overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def triad(fig, ov, view, texts):
    """Right-handed triad in the key strip: +X up, +Z right, +Y out of the page (ring with a centre dot)."""
    import p11callout as pk
    import p11plot as pp
    import p11render as pr
    fs, lw = pp.FS["tick"], pp.LW["silhouette"]
    cx, cy = TRIAD_XY
    rr = TRIAD_RING_PT / 72.0
    scr = {nm: view[:2] @ np.asarray(e, float) for nm, e in (("x", (1, 0, 0)), ("y", (0, 1, 0)), ("z", (0, 0, 1)))}
    require("triad: +Y points out of the page (dorsal view)",
            float(np.linalg.norm(scr["y"])) < 1e-9 and float(view[2] @ np.array([0.0, 1.0, 0.0])) > 0.999)
    require("triad: +X points up and +Z right on the page",
            np.allclose(scr["x"], (0.0, 1.0)) and np.allclose(scr["z"], (1.0, 0.0)))
    tt = np.linspace(0.0, 2.0 * math.pi, 121)
    pr.polyline(ov, [np.stack([cx + rr * np.cos(tt), cy + rr * np.sin(tt)], axis=1)], lw, AXIS_HEX["y"], 12)
    ov.plot([cx], [cy], linestyle="none", marker="o", markersize=1.8, markeredgewidth=0.0, color=AXIS_HEX["y"],
            zorder=12, clip_on=False)
    region = (0.0, 0.0, FW, BOT)
    for nm in ("x", "z"):
        d = scr[nm] / float(np.linalg.norm(scr[nm]))
        p0, p1 = np.array([cx, cy]) + d * rr, np.array([cx, cy]) + d * (rr + TRIAD_IN)
        pr.polyline(ov, [np.array([p0, p1])], lw, AXIS_HEX[nm], 12)
        tb = pk.text_box_in(fig, nm.upper(), ha="center", va="center", fontsize=fs, style="italic")
        off = 2.0 / 72.0 + 0.5 * ((tb[2] - tb[0]) if abs(d[0]) > abs(d[1]) else (tb[3] - tb[1]))
        lab = p1 + d * off
        texts.append(("triad " + nm.upper(), ov.text(lab[0], lab[1], nm.upper(), ha="center", va="center",
                                                     fontsize=fs, style="italic", color=INK, zorder=12), region))
    tb = pk.text_box_in(fig, "Y", ha="center", va="center", fontsize=fs, style="italic")
    yx = cx - rr - 1.5 / 72.0 - 0.5 * (tb[2] - tb[0])
    texts.append(("triad Y", ov.text(yx, cy, "Y", ha="center", va="center", fontsize=fs, style="italic", color=INK,
                                     zorder=12), region))
    return {"centre_in": [cx, cy], "arm_in": TRIAD_IN, "ring_pt": TRIAD_RING_PT,
            "arms": {"x": "up (vermilion)", "z": "right (cobalt)", "y": "out of the page, dorsal (green ring)"}}


def scale_bar(ov, texts):
    import p11plot as pp
    x0, y0 = SCALE_XY
    L = SCALE_MM / MM_PER_IN
    th = 3.0 / 72.0
    ov.plot([x0, x0 + L], [y0, y0], color=INK, lw=1.2, linestyle="-", solid_capstyle="butt", zorder=12,
            clip_on=False)
    for x in (x0, x0 + L):
        ov.plot([x, x], [y0 - 0.5 * th, y0 + 0.5 * th], color=INK, lw=0.6, linestyle="-", solid_capstyle="butt",
                zorder=12, clip_on=False)
    t = ov.text(x0 + 0.5 * L, y0 + 0.5 * th + 1.5 / 72.0, "%g mm" % SCALE_MM, ha="center", va="bottom",
                fontsize=pp.FS["tick"], color=INK, zorder=12)
    texts.append(("scale bar", t, (0.0, 0.0, FW, BOT)))
    return {"mm": SCALE_MM, "length_in": round(L, 4), "fraction_of_render_width": round(L / CW, 4),
            "left_end_in": [x0, y0], "applies_to": "all six renders (same orthographic scale)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--geom", nargs=2, metavar=("REV", "OUT"))
    ap.add_argument("--draft")
    ap.add_argument("--dpi", type=float, default=150.0)
    ap.add_argument("--cache")
    ap.add_argument("--grid", action="store_true")
    args = ap.parse_args()
    if args.geom:
        geom_stage(*args.geom)
        return 0
    final = args.draft is None
    if final and args.cache:
        raise SystemExit("the final run recomputes the geometry; --cache is for drafts only")
    dpi = float(DPI_FINAL if final else args.dpi)
    if abs(FW - pc.WIDTH["wide"]) > 1e-9 or abs(X_COL[-1] + CW - FW) > 1e-9:
        raise SystemExit("the plate must be 6.5 in wide and the columns must fill it")
    t_start = time.time()
    pc.style()
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.lines import Line2D
    from scipy import ndimage
    import p11callout as pk
    import p11geom as G
    import p11plot as pp
    import p11render as pr
    cmap = matplotlib.colormaps["tk_diverging"]
    FS = pp.FS

    t0 = time.time()
    gs = run_geometry(args.cache)
    geom_seconds = round(time.time() - t0, 1)
    W = witnesses()
    level = pinch_clearance()
    expect("PINCH_CLEARANCE, R12 cad/parameters.py l.84 (mm)", level, 2.0, 0.0)
    for rev in REVS:
        sub = gs[rev]["meta"]["checks"]
        require("%s geometry stage: %d checks recorded, all ok" % (rev, len(sub)),
                len(sub) > 0 and all(c["ok"] for c in sub))
        require("%s geometry stage ran on %s" % (rev, pc.SHORT[rev]), gs[rev]["meta"]["commit"] == pc.COMMITS[rev])
    view = pr.view_matrix(VIEW, UP)
    require("view rows: right +Z, up +X, towards the viewer +Y",
            np.allclose(view, [[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]))

    # --- data checks -------------------------------------------------------------------------------
    fcl = {rev: {} for rev in REVS}
    for key in KEYS:
        m11, m12 = gs["r11"]["meta"]["panels"][key], gs["r12"]["meta"]["panels"][key]
        for seg in SEGS:
            dv = float(np.abs(gs["r11"]["%s_%s_v" % (key, seg)] - gs["r12"]["%s_%s_v" % (key, seg)]).max())
            expect("%s %s_%s: display vertices identical at R11 and R12 (mm)" % (key, NB, seg), dv, 0.0, 1e-9)
        require("%s: same closest arm body at R11 and R12 (%s)" % (key, m11["fcl"]["link_item"]),
                m11["fcl"]["link_item"] == m12["fcl"]["link_item"])
        for rev, m in (("r11", m11), ("r12", m12)):
            require("%s %s: closest hand body is %s_middle" % (rev, key, NB), m["fcl"]["link_seg"] == NB + "_middle")
            a, h = (np.asarray(p, float) for p in m["fcl"]["points"])
            expect("%s %s: |arm point - hand point| = python-fcl distance (mm)" % (rev, key),
                   float(np.linalg.norm(a - h)), m["fcl"]["d_links"], 1e-4)
            cap = m["segments"]["middle"]["capsule"]
            c0, c1 = np.asarray(cap["p0"], float), np.asarray(cap["p1"], float)
            dh = float(G.point_segment_distance(h[None, :], c0, c1)[0][0]) - cap["r"]
            da = float(G.point_segment_distance(a[None, :], c0, c1)[0][0]) - cap["r"]
            require("%s %s: hand point on the middle check capsule (%.4f mm outside the smooth surface)"
                    % (rev, key, dh), -1e-3 <= dh <= 0.25)
            require("%s %s: arm point %.4f mm outside, beyond the hand point" % (rev, key, da), da > dh)
            expect("%s %s: python-fcl distance vs witnesses.json (mm)" % (rev, key), m["fcl"]["d_links"],
                   W[key]["by_revision"][rev]["d_links_fcl"], 1e-4)
            fcl[rev][key] = float(m["fcl"]["d_links"])
    cap_txt = (pc.PAPERDIR / "sections" / "06_results.tex").read_text()
    mcap = re.search(r"R11 values(.{0,300}?)\)", cap_txt, re.S)
    cap_vals = re.findall(r"\\SI\{([0-9.]+)\}", mcap.group(1)) if mcap else []
    caption = {"source": "sections/06_results.tex, Fig 6 caption ('R11 values ...')", "found_mm": cap_vals}
    if len(cap_vals) == 3:
        for key, v in zip(KEYS, cap_vals):
            expect("caption R11 value %s mm for %s vs python-fcl %.6f mm" % (v, key[4:], fcl["r11"][key]),
                   float(v), fcl["r11"][key], 1.5e-4)
        caption["tolerance_mm"] = 1.5e-4
        caption["note"] = ("M_F1_min: python-fcl gives %.6f mm, which rounds to %.4f; the caption, gate.py and Fig 5 "
                           "print 0.6452 (difference %.2e mm), hence the 1.5e-4 mm tolerance"
                           % (fcl["r11"][KEYS[1]], fcl["r11"][KEYS[1]], abs(fcl["r11"][KEYS[1]] - 0.6452)))
    else:
        caption["note"] = "the three R11 values were not found in the caption; nothing compared"
        print("[note] " + caption["note"])

    # --- figure ------------------------------------------------------------------------------------
    cams, frames = {}, {}
    for key in KEYS:
        centre, frames[key] = column_framing(gs, key, view)
        print("[frame] %s: %s; y span all %s, needed %s, usable %.1f mm" % (key, frames[key]["policy"],
                                                                         frames[key]["y_span_all_mm"],
                                                                         frames[key]["y_span_needed_mm"],
                                                                         frames[key]["usable_height_mm"]))
        cams[key] = (pr.camera(view, CW, RH, dpi, MM_PER_IN, centre), centre)
        require("%s: %g model mm per inch" % (key, MM_PER_IN), abs(cams[key][0].mm_per_in - MM_PER_IN) < 1e-9)
    fig = pc.figure(FW, FH)
    ov = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ov.set_xlim(0.0, FW)
    ov.set_ylim(0.0, FH)
    ov.set_axis_off()
    ov.set_zorder(10)
    texts = []  # (name, artist, region the text must stay inside)
    panels = {key: {} for key in KEYS}
    any_hidden, ghost_frac_max = False, 0.0
    edge_px = 2.0 * dpi / 72.0
    for ci, key in enumerate(KEYS):
        cam, centre = cams[key]
        x0 = X_COL[ci]
        for rev in REVS:
            g = gs[rev]
            m = g["meta"]["panels"][key]
            yr = Y_REND[rev]
            items = panel_items(g, key)
            r = pr.render(items, cam, cmap, norm, ss=SS)
            specks = drop_specks(r, dpi)
            ax = pr.draw(fig, r, x0, yr)
            iso, dropped, iso_len = isolines(r, level, dpi)
            pr.polyline(ax, iso, ISO_PT, SLATEDEEP, 1.25, dashes=ISO_DASH)
            a, h = (np.asarray(p, float) for p in m["fcl"]["points"])
            _, hidden, hidden_by = occlusion(items, view, h, a)
            ph, pa = cam.project([h])[0], cam.project([a])[0]
            seg_pt = float(np.hypot(*(pa - ph))) * 72.0 / dpi
            runs, raw_runs = display_runs(hidden, seg_pt)
            draw_segment(ax, ph, pa, runs)
            any_hidden |= any(not v for _, _, v in runs)
            tag = "%s %s" % (rev, key)
            for nm, p in (("hand", ph), ("arm", pa)):
                if not (edge_px <= p[0] <= cam.w - edge_px and edge_px <= p[1] <= cam.h - edge_px):
                    problem("%s: %s end of the segment within 2 pt of the render edge or outside (%.1f, %.1f px)"
                            % (tag, nm, p[0], p[1]))
            F = r.field
            seen = np.isfinite(F)
            require("%s: the middle finger is in view" % tag, bool(seen.any()))
            vmin, vmax = float(np.nanmin(F)), float(np.nanmax(F))
            exact = float(W[key]["by_revision"][rev]["d_links_exact"])
            require("%s: visible field minimum %.4f >= exact distance %.4f - 1e-6 mm" % (tag, vmin, exact),
                    vmin >= exact - 1e-6)
            below = int(np.sum(seen & (np.nan_to_num(F, nan=99.0) < level)))
            if below > 4 * SS * SS and not iso:
                problem("%s: %d buffer px below %.1f mm but no isoline drawn" % (tag, below, level))
            if vmin > level and iso:
                problem("%s: isoline drawn but nothing below %.1f mm" % (tag, level))
            npx = float(cam.w * cam.h)
            ghost_px = sum(v for k_, v in r.item_px.items() if k_.startswith("hand_"))
            arm_px = sum(r.item_px.get(n_, 0.0) for n_ in m["arm_items"])
            fin_px = sum(r.item_px.get("%s_%s" % (NB, s), 0.0) for s in SEGS)
            ghost_frac_max = max(ghost_frac_max, ghost_px / npx)
            ground = ndimage.binary_erosion(r.owner < 0, structure=np.ones((3, 3), bool), border_value=1)
            bad = int((r.rgb[ground] != 255).any(axis=1).sum())
            require("%s: interior ground pixels exactly white (%d px)" % (tag, int(ground.sum())), bad == 0)
            label = "closest approach %.3f mm" % fcl[rev][key]
            expect("%s: label value vs witnesses.json python-fcl (mm)" % tag, float("%.3f" % fcl[rev][key]),
                   W[key]["by_revision"][rev]["d_links_fcl"], 5e-4 + 1e-6)
            letter = LETTERS[rev][ci]
            yb = yr + RH + 0.045
            tl = fig.text(x0 / FW, yb / FH, letter, ha="left", va="baseline", fontsize=FS["panel"],
                          fontweight="bold", color=INK)
            lb = pk.text_box_in(fig, letter, ha="left", va="baseline", fontsize=FS["panel"], weight="bold")
            tv = fig.text((x0 + lb[2] + 0.06) / FW, yb / FH, label, ha="left", va="baseline", fontsize=FS["tick"],
                          color=INK)
            region = (x0, yr + RH, x0 + CW, yr + RH + TAG)
            texts += [("letter " + letter, tl, region), ("label " + letter, tv, region)]
            panels[key][rev] = {
                "letter": letter, "label": label,
                "fcl_mm": round(fcl[rev][key], 6), "exact_mm": exact,
                "closest_bodies": [m["fcl"]["link_item"], m["fcl"]["link_seg"]],
                "points_world_mm": {"arm": np.round(a, 4).tolist(), "hand": np.round(h, 4).tolist()},
                "points_px": {"hand": np.round(ph, 2).tolist(), "arm": np.round(pa, 2).tolist()},
                "segment_projected_pt": round(seg_pt, 3),
                "segment_hidden_fraction": round(float(hidden.mean()), 4), "hidden_by": hidden_by,
                "segment_runs_raw": raw_runs,
                "segment_runs_drawn": [[round(t0_, 4), round(t1_, 4), "visible" if v_ else "hidden"]
                                       for t0_, t1_, v_ in runs],
                "visible_field_mm": [round(vmin, 4), round(min(vmax, CLIP), 4)],
                "area_below_2mm_image_mm2": round(below / (cam.scale * SS) ** 2, 3),
                "isoline_pieces": len(iso), "isoline_length_pt": round(iso_len, 2), "isoline_dropped_pt": dropped,
                "pixels_fraction": {"middle_finger": round(fin_px / npx, 4), "arm": round(arm_px / npx, 4),
                                    "ghost": round(ghost_px / npx, 5)},
                "render": r.stats, "ink_specks_dropped": specks, "corners_white": bool(pr.ground_ok(r.rgb)),
            }
            print("[panel] %s %s: fcl %.4f, field %.3f-%.3f, iso %d (%.1f pt), seg %.2f pt hidden %.2f runs %s, "
                  "ghost %.4f, specks %s" % (letter, tag, fcl[rev][key], vmin, vmax, len(iso), iso_len, seg_pt,
                                             hidden.mean(), [(round(t0_, 2), round(t1_, 2), v_) for t0_, t1_, v_ in runs],
                                             ghost_px / npx, specks))
        m11 = gs["r11"]["meta"]["panels"][key]
        head = "%s \u00b7 size %s \u00b7 %s" % (key[4:], m11["size"], m11["fcl"]["link_item"].replace("_", " "))
        th = fig.text((x0 + 0.5 * CW) / FW, (FH - 0.11) / FH, head, ha="center", va="center", fontsize=FS["label"],
                      color=INK)
        texts.append(("head " + key, th, (x0, FH - HS, x0 + CW, FH)))
    for rev in REVS:
        tr = fig.text(0.5 * LS / FW, (Y_REND[rev] + 0.5 * RH) / FH, ROW_TEXT[rev], rotation=90, ha="center",
                      va="center", fontsize=FS["label"], color=INK)
        texts.append(("row " + rev, tr, (0.0, Y_REND[rev], LS, Y_REND[rev] + RH)))

    # --- key strip ---------------------------------------------------------------------------------
    strip = (0.0, 0.0, FW, BOT)
    cax, cb_lab = pp.image_colorbar(fig, CB_X, CB_Y, CB_W, CB_H, cmap, norm, list(CB_TICKS), label=CB_LABEL,
                                    extend_max=True)
    texts.append(("colour bar label", cb_lab, strip))
    seg_text = "closest approach (dashed where hidden)" if any_hidden else "closest approach"
    entries = [("isoline", dict(line=dict(color=SLATEDEEP, lw=ISO_PT, linestyle=(0, ISO_DASH), dash_capstyle="butt")),
                "%.1f mm isoline (pinch margin)" % level),
               ("segment", dict(line=dict(color=INK, lw=SEG_PT, linestyle="-", solid_capstyle="butt")), seg_text),
               ("arm", dict(swatch=pp.solid(pc.TONES["neutral"][1], edgecolor=INK, linewidth=0.5)), "flexing arm")]
    if ghost_frac_max > GHOST_KEY_FRAC:
        entries.append(("ghost", dict(swatch=pp.solid(pc.TONES["ghost"][1], edgecolor=SLATE, linewidth=0.5)),
                        "other hand capsules"))
    rows = (0.47, 0.33, 0.19) if len(entries) == 3 else (0.52, 0.39, 0.26, 0.13)
    for (nm, kw, text), y in zip(entries, rows):
        texts.append(("key " + nm, pp.key_entry(fig, KEY_X, y, None, text, **kw), strip))
        if nm == "segment":
            for dx in (-0.09, 0.09):
                fig.add_artist(Line2D([(KEY_X + dx) / FW], [y / FH], transform=fig.transFigure, linestyle="none",
                                      marker="o", markersize=DOT_MS, markeredgewidth=0.0, color=INK))
    triad_rec = triad(fig, ov, view, texts)
    sb_rec = scale_bar(ov, texts)

    # --- layout checks -----------------------------------------------------------------------------
    fig.canvas.draw()
    for tl in cax.get_xticklabels():
        if tl.get_text():
            texts.append(("tick " + tl.get_text(), tl, strip))
    rects = [(X_COL[ci], Y_REND[rev], X_COL[ci] + CW, Y_REND[rev] + RH) for ci in range(len(KEYS)) for rev in REVS]
    for name, art, region in texts:
        b = text_box(fig, art)
        if not (b[0] >= region[0] - 1e-6 and b[1] >= region[1] - 1e-6 and b[2] <= region[2] + 1e-6
                and b[3] <= region[3] + 1e-6):
            problem("text %r leaves its region %s: %s" % (name, region, tuple(round(v, 3) for v in b)))
        if any(boxes_overlap(b, rc) for rc in rects):
            problem("text %r lies over a render" % name)
    for msg in pk.overlap_problems(fig, [(n_, a_) for n_, a_, _ in texts]):
        problem(msg)
    boxes = {n_: text_box(fig, a_) for n_, a_, _ in texts}
    cb_end = CB_X + CB_W * 1.055
    glyph_l = KEY_X - 0.09
    if not cb_end + 0.10 <= glyph_l:
        problem("colour bar end %.3f in is within 0.10 in of the key glyphs at %.3f in" % (cb_end, glyph_l))
    if not boxes["colour bar label"][2] + 0.05 <= glyph_l:
        problem("colour bar label ends at %.3f in, too close to the key glyphs" % boxes["colour bar label"][2])
    key_right = max(boxes["key " + nm][2] for nm, _, _ in entries)
    if not key_right + 0.08 <= boxes["triad Y"][0]:
        problem("key text ends at %.3f in, too close to the triad (%.3f in)" % (key_right, boxes["triad Y"][0]))
    if not boxes["triad Z"][2] + 0.06 <= SCALE_XY[0]:
        problem("triad Z label ends at %.3f in, too close to the scale bar" % boxes["triad Z"][2])
    if not SCALE_XY[0] + SCALE_MM / MM_PER_IN <= FW - 0.06:
        problem("scale bar runs to the plate edge")
    layout = {"width_in": FW, "height_in": FH, "columns_x_in": list(X_COL), "render_in": [CW, RH],
              "rows_y_in": {rev: round(v, 4) for rev, v in Y_REND.items()}, "gutter_in": GUT, "row_gap_in": RGAP,
              "tag_strip_in": TAG, "head_strip_in": HS, "key_strip_in": BOT, "row_label_strip_in": LS,
              "key_right_in": round(key_right, 3),
              "colour_bar_in": [CB_X, CB_Y, CB_W, CB_H], "texts_checked": len(texts)}
    print("[qa] %d problems; %d texts; key text ends at %.3f in; %.1fs" % (len(PROBLEMS), len(texts), key_right,
                                                                          time.time() - t_start))

    if not final:
        if args.grid:
            for gx in np.arange(0.0, FW + 1e-6, 0.25):
                fig.add_artist(Line2D([gx / FW] * 2, [0, 1], color="#FF0000" if abs(gx % 1) < 1e-6 else "#FFB0B0",
                                      lw=0.3, linestyle="-", zorder=50))
            for gy in np.arange(0.0, FH + 1e-6, 0.25):
                fig.add_artist(Line2D([0, 1], [gy / FH] * 2, color="#FF0000" if abs(gy % 1) < 1e-6 else "#FFB0B0",
                                      lw=0.3, linestyle="-", zorder=50))
            for (x0_, y0_, x1_, y1_) in rects:
                fig.add_artist(Line2D([x0_ / FW, x1_ / FW, x1_ / FW, x0_ / FW, x0_ / FW],
                                      [y0_ / FH, y0_ / FH, y1_ / FH, y1_ / FH, y0_ / FH],
                                      color="#0000FF", lw=0.5, linestyle="-", zorder=50))
        pp.finalize(fig)
        fig.savefig(args.draft, dpi=dpi)
        print("[draft] saved %s at %g dpi" % (args.draft, dpi))
        for msg in PROBLEMS:
            print("[draft problem] " + msg)
        return 0

    if PROBLEMS:
        raise SystemExit("Fig 6: %d layout problems; nothing saved" % len(PROBLEMS))
    files = {rev: gs[rev]["meta"]["files"] for rev in REVS}
    sources = []
    for rev in REVS:
        shapes = sorted({s for key in KEYS for s in gs[rev]["meta"]["panels"][key]["arm_shapes"] if s})
        sources += [pc.stl_source(rev, s) for s in shapes]
        for relpath, sha in sorted(files[rev].items()):
            require("%s %s unchanged since the geometry stage" % (rev, relpath),
                    pc.sha256(pc.rev_root(rev) / relpath) == sha)
            sources.append({"repo": "glove1", "commit": pc.COMMITS[rev], "path": relpath, "sha256": sha,
                            "licence": "original"})
    columns = {key: {"witness": key[4:], "size": gs["r11"]["meta"]["panels"][key]["size"],
                     "family": gs["r11"]["meta"]["panels"][key]["family"],
                     "camera": camera_record(cams[key][0], cams[key][1]), "framing": frames[key],
                     "panels": panels[key]} for key in KEYS}
    surface = {
        "schema": "tk-p11-fig06-surface/1", "paper": pc.PAPER, "stem": STEM,
        "what": ("Per-panel record of Fig 6: camera and framing per column, and per panel the python-fcl closest "
                 "approach drawn, its visibility runs, the visible clearance field and the 2.0 mm isoline"),
        "revisions": {rev: {"commit": pc.COMMITS[rev], "provisional": rev == "r12", "files_sha256": files[rev]}
                      for rev in REVS},
        "display_mesh": {"meridians": UV[0], "latitude_bands": UV[1], "clip_mm": CLIP},
        "pinch_clearance_mm": level, "mm_per_in": MM_PER_IN, "dpi": dpi, "supersample": SS,
        "columns": columns, "caption_check": caption, "checks": CHECKS,
    }
    pc.dump_json(pc.DATADIR / "fig06_surface.json", surface)
    outs = pp.save_checked(fig, STEM, DPI_FINAL)
    info = pc.png_info(pc.FIGDIR / ("%s.png" % STEM))
    require("PNG is RGB at %d x %d px" % (round(FW * DPI_FINAL), round(FH * DPI_FINAL)),
            info["mode"] == "RGB" and tuple(info["size"]) == (round(FW * DPI_FINAL), round(FH * DPI_FINAL)))
    helpers = {n_: pc.sha256(pc.SCRIPTS / n_) for n_ in ("p11render.py", "p11scene.py", "p11plot.py", "p11callout.py",
                                                        "p11geom.py", "p11sweep.py")}
    numbers = {
        "revisions": {rev: {"commit": pc.COMMITS[rev], "provisional": rev == "r12"} for rev in REVS},
        "latest_verified": pc.LATEST_VERIFIED, "pinch_clearance_mm": level,
        "view": {"direction": list(VIEW), "up": list(UP), "mm_per_in": MM_PER_IN,
                 "screen": "+X radial up, +Z distal right, +Y dorsal out of the page"},
        "panels": {key[4:]: {rev: {k_: panels[key][rev][k_] for k_ in
                                   ("letter", "label", "fcl_mm", "exact_mm", "segment_projected_pt",
                                    "segment_hidden_fraction", "visible_field_mm", "isoline_pieces",
                                    "area_below_2mm_image_mm2")} for rev in REVS} for key in KEYS},
        "framing": {key[4:]: frames[key]["policy"] for key in KEYS},
        "caption_check": caption, "key_entries": [text for _, _, text in entries],
        "ghost_pixels_max_fraction": round(ghost_frac_max, 5), "triad": triad_rec, "scale_bar": sb_rec,
        "layout": layout, "png": info, "geometry_seconds": geom_seconds,
        "seconds": round(time.time() - t_start, 1), "checks": CHECKS,
        "qa": {"problems": len(PROBLEMS), "texts_checked": len(texts)},
    }
    notes = [
        "Digital render of repository CAD geometry (CAD simulation on the checker's capsule hand model); not a "
        "photograph. R12 (9564dd1) is provisional. No glove1 hardware has been ordered, printed or assembled.",
        "Dorsal principal view (orthographic, looking along -Y): +X radial up, +Z distal right. Each render is a "
        "detail crop at %g model mm per inch, the same in all six, so one %g mm scale bar applies to every panel. "
        "The proximal phalanx and the proximal arm parts run off the left edge." % (MM_PER_IN, SCALE_MM),
        "Colour: each vertex of the middle finger's smooth display capsules (%d x %d per segment) carries its unsigned "
        "distance to the flexing arm's posed check meshes (the d_links set of test_clash._min_arm_pinch: carriage, "
        "idler, link1, coupler, link2, link2 barrel, pushrod ball links and barrels), stored to %g mm and shown on "
        "Fig 5's piecewise scale (white = 2.0 mm, saturating above 6 mm). All values are positive, so there is no "
        "zero isoline." % (UV[0], UV[1], CLIP),
        "The dashed isoline is %.1f mm (PINCH_CLEARANCE, R12 cad/parameters.py l.84). R11 L_F1_min has no isoline: "
        "its visible field minimum is %.3f mm (exact capsule distance %.4f mm, python-fcl %.4f mm)."
        % (level, panels[KEYS[2]]["r11"]["visible_field_mm"][0], panels[KEYS[2]]["r11"]["exact_mm"],
           panels[KEYS[2]]["r11"]["fcl_mm"]),
        "The black segment joins the python-fcl closest points between the check meshes, recomputed here and checked "
        "against witnesses.json to 1e-3 mm. It is dashed where a rendered surface hides it (ray test in camera "
        "space); both end dots are drawn even where an end is hidden. At R11 the M_F4_min and M_F1_min segments are "
        "under 2 pt long at this scale. Labels round the python-fcl distance to 3 decimals; R11 M_F1_min is "
        "0.645304 mm, printed 0.6452 in the caption.",
        "Outline pieces shorter than %g pt (isolated specks where only a sliver of an edge is visible) are dropped; "
        "the counts per panel are in data/fig06_surface.json." % MIN_INK_PT,
        "The flexing arm is drawn in the neutral plate ramp, not vermilion: vermilion is the < 2 mm end of the colour "
        "scale. Other hand capsules and the palm are ghosts; the middle arm, saddles, servos, cuff and deck are "
        "left out so that they cannot hide the colour field.",
    ]
    pc.write_sidecar(STEM, __file__, width_in=FW, height_in=FH, dpi=DPI_FINAL, kind="plate",
                     data=[pc.DATADIR / "witnesses.json", pc.DATADIR / "fig06_surface.json"], sources=sources,
                     numbers=numbers, notes=notes,
                     extra={"helpers_sha256": helpers, "plate": "figures/%s.plate.json" % STEM})
    plate = {
        "schema": "tk-plate/1", "paper": pc.PAPER, "stem": STEM, "type": "P3 multi-panel colour plate (detail)",
        "honesty": pc.HONESTY + "; CAD simulation on the checker's capsule hand model; R12 provisional",
        "sources": sources,
        "pose": {"source": "figures/data/witnesses.json (exact witness q, posed by each revision's cad.assembly)",
                 "columns": {key[4:]: {"size": columns[key]["size"],
                                       "joints_deg": {j: float(v) for j, v in
                                                      gs["r11"]["meta"]["panels"][key]["q_full"].items()},
                                       "joints_rad": {j: round(math.radians(float(v)), 6) for j, v in
                                                      gs["r11"]["meta"]["panels"][key]["q_full"].items()}}
                             for key in KEYS}},
        "camera": {key[4:]: columns[key]["camera"] for key in KEYS},
        "lights": {"key_camera": [-0.45, 0.55, 0.70], "fill": None, "rim": None,
                   "note": "the colour-mapped middle finger is unlit; the arm and ghosts use the posterised "
                           "key-only renderer (four tones per ramp)"},
        "tones": {"ramps": {k: list(v) for k, v in pc.TONES.items() if k in ("neutral", "ghost")},
                  "assignment": {"neutral": "flexing arm (d_links set)",
                                 "ghost": "other hand capsules and the palm (0.5 pt slate silhouette)"}},
        "colormap": {"name": "tk_diverging", "quantity": "unsigned clearance, display surface to the arm check "
                                                        "meshes", "norm": "piecewise linear: 0, 2, 6 mm -> 0, 0.5, 1",
                     "extend": "max (saturates above 6 mm)", "unit": "mm", "isolines_mm": [level],
                     "isoline_style": "0.5 pt slatedeep, dashes (1.2, 1.2)", "mesh": "%d x %d per segment" % UV,
                     "sign": "unsigned; all values positive"},
        "edges": {"crease_deg": pr.CREASE_DEG, "depth_tol_mm": pr.DEPTH_EPS, "silhouette_pt": pr.INK_PT["sil"],
                  "crease_pt": pr.INK_PT["crease"], "ghost_pt": pr.INK_PT["ghost"]},
        "output": {"width_in": FW, "height_in": FH, "dpi": DPI_FINAL, "supersample": SS, "formats": ["pdf", "png"]},
        "command": "python3 -B figures/scripts/fig06_witness_surfaces.py",
        "tools": pc.tool_versions("contourpy"),
    }
    pc.dump_json(pc.FIGDIR / ("%s.plate.json" % STEM), plate)
    print("[saved] %s %s (%.1fs)" % (outs, info, time.time() - t_start))
    return 0


if __name__ == "__main__":
    sys.exit(main())
