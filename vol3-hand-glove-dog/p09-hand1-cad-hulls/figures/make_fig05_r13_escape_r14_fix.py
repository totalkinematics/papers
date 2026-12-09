"""Figure 5: the Revision 13 straddling-triangle escape and the Revision 14 fix.

(a) stl/wrist/wrist_hand_mount.stl (the same blob at f5c417b, 764b939 and the render
    commit) as a hidden-line plate in the house view. Faces that the exact test-side
    subtraction (tests/test_clash.py at 764b939, tol 0.002 mm) finds outside every
    Revision 13 polytope are drawn in the alert ramp. The detail on the left shows
    triangle 1629 in its own plane: the true-shape sections of R13 hand polytopes 22 and 27 by
    that plane and the exterior region (hatched) that lies in neither.
(b) Schematic 2D analogue, computed here. Two 8-direction slab polytopes are built from
    binned vertices (top), which leaves the crossing triangle's interior exposed in the
    groove, and from clipped pieces (bottom), where the clip point closes the groove.
(c) Summary table of R13 and R14.

Data: figures/data/fig05_r13_escape.json and .npz, from compute_fig05_r13_escape.py.
"""

import json
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402
import _p09_layout as L  # noqa: E402

STEM = "plates/hand1-r13-escape-iso"
DATA_JSON = os.path.join(C.DATA_DIR, "fig05_r13_escape.json")
DATA_NPZ = os.path.join(C.DATA_DIR, "fig05_r13_escape.npz")
MESH = "stl/wrist/wrist_hand_mount.stl"
W, H = 6.5, 3.25
DPI = 600
LM = 0.04
YH1, YH2 = H - 0.13, 1.10
VIEW_DIR = (1.0, 1.0, 0.6)
AX0, AY0, AW, AH = 2.85, 1.28, 2.40, 1.77      # (a) render axes, inches
WIN = (-4.6, -2.6, 8.4, 4.6)                  # detail window in the plane of triangle 1629 (u0, v0, u1, v1), mm
SI = 0.13                                     # detail scale, in/mm
IX0, IY0 = 0.05, 2.05                         # detail frame, lower-left corner
SCB = 0.21                                    # (b) schematic scale, in/unit
XD1, XD2, YD = 1.05, 4.25, 0.14               # (b) side-by-side diagram origins (left=R13, right=R14)
XL1 = 0.90                                    # (b) right edge of left labels (R13)
XRB1 = 2.15                                   # (b) left edge of right labels (R13)
XRB2 = 5.35                                   # (b) left edge of right labels (R14)
PADB = 0.12                                   # (b) polytope pad, units
HATCH_PT = 2.4                                # exterior hatch spacing, pt
DASH_PLANE = (0, (3.0, 2.0))
FACE = 1629


# ---------------------------------------------------------------------------
# 2D helpers (same as make_fig03_slab_polytopes.py)
# ---------------------------------------------------------------------------
def clip2d(P, a, b, c):
    """Keep a*u + b*v + c <= 0 of a convex polygon (Sutherland-Hodgman, one plane)."""
    vals = P[:, 0] * a + P[:, 1] * b + c
    out = []
    for i in range(len(P)):
        j = (i + 1) % len(P)
        if vals[i] <= 0:
            out.append(P[i])
        if (vals[i] <= 0) != (vals[j] <= 0):
            t = vals[i] / (vals[i] - vals[j])
            out.append(P[i] + t * (P[j] - P[i]))
    return np.array(out) if len(out) >= 3 else None


def poly_area2(P):
    return 0.5 * abs(float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])))


def seg_in_convex(p, q, poly):
    """Parameter interval (t0, t1) of p + t (q - p), 0 <= t <= 1, inside the CCW convex
    polygon `poly` (Cyrus-Beck), or None."""
    d = q - p
    t0, t1 = 0.0, 1.0
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        e = b - a
        nrm = np.array([e[1], -e[0]])              # outward normal of a CCW edge
        num, den = float(nrm @ (a - p)), float(nrm @ d)
        if abs(den) < 1e-15:
            if num < 0:
                return None
            continue
        if den > 0:
            t1 = min(t1, num / den)
        else:
            t0 = max(t0, num / den)
        if t0 >= t1:
            return None
    return t0, t1


def inside_convex(p, poly, eps=1e-12):
    p = np.asarray(p, dtype=float)
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        if (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) < -eps:
            return False
    return True


def intersect_convex(P, S):
    """P intersected with the CCW convex polygon S."""
    for a, b in zip(S, np.roll(S, -1, axis=0)):
        if P is None:
            return None
        e = b - a
        nrm = np.array([e[1], -e[0]])
        P = clip2d(P, nrm[0], nrm[1], -float(nrm @ a))
    return P


def subtract_convex(T, S):
    """Convex pieces of T minus the CCW convex polygon S: peel off the part of T outside
    each edge of S in turn (the pieces tile T minus S)."""
    pieces, rest = [], T
    for a, b in zip(S, np.roll(S, -1, axis=0)):
        if rest is None:
            break
        e = b - a
        nrm = np.array([e[1], -e[0]])
        off = float(nrm @ a)
        out = clip2d(rest, -nrm[0], -nrm[1], off)     # nrm . p >= off
        if out is not None and poly_area2(out) > 1e-12:
            pieces.append(out)
        rest = clip2d(rest, nrm[0], nrm[1], -off)     # nrm . p <= off
    return pieces


def dedup(P, eps=1e-9):
    P = np.asarray(P, dtype=float)
    out = [P[0]]
    for p in P[1:]:
        if np.hypot(*(p - out[-1])) > eps:
            out.append(p)
    if np.hypot(*(out[0] - out[-1])) <= eps:
        out.pop()
    return np.array(out)


def hatch_lines(poly_ccw, spacing):
    """45-degree hatch segments inside a CCW convex polygon (canvas inches), phase
    anchored at the canvas origin so neighbouring regions line up."""
    n = np.array([1.0, -1.0]) / math.sqrt(2.0)
    dvec = np.array([1.0, 1.0]) / math.sqrt(2.0)
    proj = poly_ccw @ n
    segs = []
    for k in range(int(math.floor(proj.min() / spacing)), int(math.ceil(proj.max() / spacing)) + 1):
        c = k * spacing
        p0, p1 = c * n - 50.0 * dvec, c * n + 50.0 * dvec
        iv = seg_in_convex(p0, p1, poly_ccw)
        if iv is not None and iv[1] - iv[0] > 1e-9:
            segs.append([p0 + iv[0] * (p1 - p0), p0 + iv[1] * (p1 - p0)])
    return segs


def dop8(points, pad):
    """8-direction slab polytope (2D analogue of the 26-direction hulls) + pad."""
    D = np.array([[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]], dtype=float)
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    s = (np.asarray(points, dtype=float) @ D.T).max(axis=0) + pad
    P = np.array([[-50.0, -50.0], [50.0, -50.0], [50.0, 50.0], [-50.0, 50.0]])
    for n, si in zip(D, s):
        P = clip2d(P, n[0], n[1], -si)
    return P


def convex_hull2(P):
    from scipy.spatial import ConvexHull
    P = np.asarray(P, dtype=float)
    return P[ConvexHull(P).vertices]                 # CCW


# ---------------------------------------------------------------------------
# Data checks
# ---------------------------------------------------------------------------
def verify(d, z):
    p, r13, r14, hb = d["paper"], d["r13"], d["r14"], d["hull_blob"]
    tol = d["tolerance_mm"]
    esc13, strad13, ex13 = z["esc13"], z["strad13"], z["ex13"]
    strad14, ex14 = z["strad14"], z["ex14"]
    same = [
        ("protruding triangles", [len(esc13), r13["exact"]["faces_over_tol"], p["protruding_triangles"]["value"]]),
        ("straddling faces", [len(strad13), r13["straddling_faces"], p["straddling_faces"]["value"]]),
        ("faces", [d["mesh"]["faces"], p["faces"]["value"]]),
        ("R13 hand cells", [hb["r13"]["hand_cells"], p["r13_hand_cells"]["value"]]),
        ("R13 polytopes", [hb["r13"]["polytopes"], p["r13_polytopes"]["value"]]),
        ("R13 raw bytes", [hb["r13"]["raw_bytes"], p["r13_raw_bytes"]["value"]]),
        ("R13 vertices", [hb["r13"]["vertices_per_polytope"], p["r13_vertices_per_polytope"]["value"]]),
        ("R14 hand cells", [hb["r14"]["hand_cells"], p["r14_hand_cells"]["value"]]),
        ("R14 polytopes", [hb["r14"]["polytopes"], p["r14_polytopes"]["value"]]),
        ("R14 raw bytes", [hb["r14"]["raw_bytes"], p["r14_raw_bytes"]["value"]]),
        ("worst vertex", [r13["worst_vertex_mm"], p["worst_vertex_mm"]["value"]]),
        ("R14 straddling", [len(strad14), r14["straddling_faces"]]),
    ]
    for name, vals in same:
        if any(v != vals[0] for v in vals[1:]):
            raise SystemExit("fig05 %s disagree: %r" % (name, vals))
    if not np.array_equal(np.sort(esc13), np.sort(strad13[ex13 > tol])):
        raise SystemExit("fig05 escaping faces are not the straddling faces over tol")
    if FACE not in set(esc13.tolist()) or d["inset"]["face"] != FACE:
        raise SystemExit("fig05 detail face %d is not an R13 escape" % FACE)
    if r14["exact"]["faces_over_tol"] != 0 or float(ex14.max()) > tol:
        raise SystemExit("fig05 R14 is not clean")
    if hb["r14"]["vertices_per_polytope"] != [48]:
        raise SystemExit("fig05 R14 polytopes are not all 48-vertex")
    # commits and blobs (0c0608c is a commit, not a blob)
    if C.git("cat-file", "-t", "0c0608c").strip() != "commit":
        raise SystemExit("0c0608c is not a commit")
    for key, commit in ((C.R13_COMMIT, "r13_guide"), (C.PAPER_COMMIT, "paper_pin"), (C.RENDER_COMMIT, "render")):
        if d["commits"][commit]["commit"] != key:
            raise SystemExit("fig05 commit %s differs from the data json" % commit)
    for path, per in d["blobs"].items():
        for k, blob in per.items():
            got = C.git_blob(d["commits"][k]["commit"], path)
            if got != blob:
                raise SystemExit("fig05 blob of %s at %s is %s, json has %s" % (path, k, got, blob))
    # the R13 test checks vertices only; R14 adds the exact subtraction and its self-test
    t13 = C.git_show(C.R13_COMMIT, "tests/test_clash.py").decode()
    t14 = C.git_show(C.PAPER_COMMIT, "tests/test_clash.py").decode()
    test_facts = {
        "r13_has_exact_subtraction": "_exact_triangle_uncovered_max" in t13,
        "r13_has_self_test": "synth_tri" in t13,
        "r14_has_exact_subtraction": "def _exact_triangle_uncovered_max" in t14,
        "r14_self_test_line": "assert _exact_triangle_uncovered_max(synth_tri, synth_eqs, tol=0.002) > 0.5" in t14,
    }
    if test_facts != {"r13_has_exact_subtraction": False, "r13_has_self_test": False,
                      "r14_has_exact_subtraction": True, "r14_self_test_line": True}:
        raise SystemExit("fig05 test facts differ: %r" % test_facts)
    return test_facts


# ---------------------------------------------------------------------------
def main():
    tk = C.setup_style()
    pal = tk.TK_PALETTE
    with open(DATA_JSON) as fh:
        d = json.load(fh)
    z = np.load(DATA_NPZ)
    test_facts = verify(d, z)
    esc13 = z["esc13"]
    ins = d["inset"]
    import trimesh
    import _p09_render as R
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Circle, Polygon, Rectangle

    root = C.import_repo()
    from cad import kinematics as K
    inst = [i for i in K.INSTANCES if i.stl.endswith("wrist_hand_mount.stl")]
    if len(inst) != 1:
        raise SystemExit("wrist_hand_mount instances: %d" % len(inst))
    if not np.allclose(np.asarray(inst[0].local, dtype=float), np.eye(4)):
        raise SystemExit("wrist_hand_mount local transform is not the identity")
    mesh_path = os.path.join(root, MESH)
    if C.sha256_file(mesh_path) != C.sha256_bytes(C.git_show(C.RENDER_COMMIT, MESH)):
        raise SystemExit("working-tree mesh differs from its blob")
    m = trimesh.load(mesh_path, force="mesh")
    if len(m.faces) != d["mesh"]["faces"]:
        raise SystemExit("mesh face count changed")
    if not np.allclose(m.vertices[m.faces[FACE]], np.array(ins["vertices_mm"]), atol=1e-5):
        raise SystemExit("face %d is not the recorded triangle" % FACE)

    fig = C.manual_figure(W, H)
    A = L.Annot(fig, W, H)
    view = R.view_from(VIEW_DIR)
    neutral, alert = C.ramp("neutral"), C.ramp("alert")
    tint_lo, tint_hi = C.chain_ramp("index")[0], C.chain_ramp("middle")[0]
    dash_green = (0, tuple(tk.TK_DASHES["green"]))
    checks = []

    # ------------------------------------------------------------------ (a) render
    axA = C.axes_at_px(fig, AX0, AY0, AW, AH, DPI)
    fc = np.zeros(len(m.faces), dtype=np.int64)
    fc[esc13] = 1
    fc[FACE] = 2
    item = R.Item(m, np.eye(4), ramps=(neutral, alert, alert), face_class=fc, class_outline=True,
                  pixel_normals=True, name="wrist_hand_mount")
    frA = R.fit_frame([item], view, *axA._p09_px, fill=0.84)
    rA = R.render([item], frA)
    R.draw(axA, rA)
    fr = R.framing_report(rA)
    if not 0.78 <= fr["fill_limiting"] <= 0.86 or min(fr["margins"].values()) < 0.06:
        raise SystemExit("(a) framing %r" % fr)
    vis1629 = int(((rA.tri_buf == FACE) & (rA.item_buf == 0)).sum())
    if vis1629 <= 0:
        raise SystemExit("triangle %d is not visible" % FACE)
    x0p, ytp = round(AX0 * DPI), round(AY0 * DPI) + rA.h

    def px_to_in(q):
        q = np.atleast_2d(q)
        return np.column_stack([(x0p + q[:, 0]) / DPI, (ytp - q[:, 1]) / DPI])

    def in_to_ss(p):
        return (int((p[0] * DPI - x0p) * rA.ss), int((ytp - p[1] * DPI) * rA.ss))

    sx0, sy0, sx1, sy1 = R.subject_bbox_px(rA)
    subj_in = px_to_in(np.array([[sx0, sy1], [sx1, sy0]]))     # (left, bottom), (right, top)

    # triangle 1629 callout: anchor just inside its left (y = -6) edge at z = 21.36
    delta = 0.014 * DPI / (frA.scale * 0.7071)
    qa = frA.project(np.array([34.8, -6.0 + delta, 21.36]))
    ia, ja = int(qa[1] * rA.ss), int(qa[0] * rA.ss)
    if rA.tri_buf[ia, ja] != FACE or rA.item_buf[ia, ja] != 0:
        raise SystemExit("triangle anchor misses face %d (%d)" % (FACE, rA.tri_buf[ia, ja]))
    a_tri = px_to_in(qa)[0]
    y_tri = 1.61
    xl_tri = min(2.72, a_tri[0] - abs(a_tri[1] - y_tri) - L.GAP_LABEL - 0.035)
    A.dogleg("triangle %d in its own plane" % FACE, a_tri, (xl_tri, y_tri), side="left", angles=(45.0,))

    # "524 protruding triangles": the +y wall of the far ear, horizontal leader to the right
    fn, cen = m.face_normals, m.triangles_center
    sel = esc13[(fn[esc13, 1] > 0.9) & (cen[esc13, 0] < 0.0)]
    on_sel = (rA.item_buf == 0) & np.isin(rA.tri_buf, sel)
    ys, xs = np.nonzero(on_sel)
    if not len(ys):
        raise SystemExit("far-ear wall not visible")
    band = int(round(0.02 * DPI * rA.ss))
    med = float(np.median(ys))
    pick = None
    for row in sorted(np.unique(ys), key=lambda r_: abs(r_ - med)):
        xr = int(xs[ys == row].max())
        r0, r1 = max(0, row - band), min(rA.item_buf.shape[0], row + band + 1)
        if (rA.item_buf[r0:r1, xr + 1:] >= 0).any():
            continue
        pick = (int(row), xr)
        break
    if pick is None:
        raise SystemExit("no clear row to the right of the far-ear wall")
    q524 = np.array([(pick[1] + 0.5) / rA.ss - 0.015 * DPI, (pick[0] + 0.5) / rA.ss])
    if not on_sel[int(q524[1] * rA.ss), int(q524[0] * rA.ss)]:
        raise SystemExit("524 anchor is off the wall")
    a524 = px_to_in(q524)[0]
    n524 = len(esc13)
    A.dogleg("%d protruding triangles" % n524, a524, (subj_in[1][0] + 0.08, a524[1]), side="right")

    # triad, in the empty lower right of the render (same view as fig03)
    arms = {k: np.array([view[0] @ e, view[1] @ e]) for k, e in
            (("x", np.array([1.0, 0, 0])), ("y", np.array([0, 1.0, 0])), ("z", np.array([0, 0, 1.0])))}
    s_arm = 0.25 / max(np.hypot(*a) for a in arms.values())
    tri_o = None
    for ox in (5.06, 5.12, 5.20, 5.30, 5.45, 5.60):
        for oy in (1.55, 1.61, 1.67):
            lo_in = (ox - 0.25 - 0.03, oy - 0.16 - 0.03)
            hi_in = (ox + 0.25 + 0.03, oy + 0.36 + 0.03)
            c0, r0_ = in_to_ss((lo_in[0], hi_in[1]))
            c1, r1_ = in_to_ss((hi_in[0], lo_in[1]))
            c0, r0_ = max(c0, 0), max(r0_, 0)
            c1, r1_ = min(c1, rA.item_buf.shape[1]), min(r1_, rA.item_buf.shape[0])
            if c1 <= c0 or r1_ <= r0_ or not (rA.item_buf[r0_:r1_, c0:c1] >= 0).any():
                tri_o = np.array([ox, oy])
                break
        if tri_o is not None:
            break
    if tri_o is None:
        raise SystemExit("no clear place for the triad")
    for k, colname in (("x", "vermilion"), ("y", "green"), ("z", "cobalt")):
        e = tri_o + s_arm * arms[k]
        A.ax.plot([tri_o[0], e[0]], [tri_o[1], e[1]], color=pal[colname], lw=0.9, linestyle="-",
                  solid_capstyle="butt", zorder=6)
        u = arms[k] / np.hypot(*arms[k])
        A.text(e[0] + 0.045 * u[0], e[1] + 0.045 * u[1], k, fontstyle="italic", ha="center", va="center")

    # ------------------------------------------------------------------ (a) detail: triangle 1629 in its plane
    u0, v0, u1, v1 = WIN
    FW, FH = (u1 - u0) * SI, (v1 - v0) * SI

    def ip(P):
        P = np.atleast_2d(np.asarray(P, dtype=float))
        return np.column_stack([IX0 + (P[:, 0] - u0) * SI, IY0 + (P[:, 1] - v0) * SI])

    win_ccw = np.array([[u0, v0], [u1, v0], [u1, v1], [u0, v1]])

    def clip_win(P):
        for a, b, c in ((-1.0, 0.0, u0), (1.0, 0.0, -u1), (0.0, -1.0, v0), (0.0, 1.0, -v1)):
            P = clip2d(P, a, b, c)
            if P is None:
                return None
        return P

    Tuv = L.closed_ring(np.array(ins["triangle_uv"], dtype=float), True)
    secs = {s["polytope"]: L.closed_ring(dedup(s["uv"]), True) for s in ins["sections_r13"]}
    if sorted(secs) != [22, 27] or ins["vertex_polytopes_r13"] != [[22], [27], [27]]:
        raise SystemExit("detail polytopes changed: %r" % sorted(secs))
    boxes13 = d["hull_blob"]["r13"]["hand_cells_with_8_vertices"]
    if 27 not in boxes13 or 22 in boxes13:
        raise SystemExit("hand polytope 27 is not an 8-vertex box (or 22 is): %r" % boxes13)
    if len(ins["exterior_uv"]) != 1 or ins["exterior_pieces"] != 1:
        raise SystemExit("exterior is not one piece")
    ext = L.closed_ring(np.array(ins["exterior_uv"][0], dtype=float), True)
    if abs(poly_area2(ext) - ins["exterior_area_mm2"]) > 1e-3:
        raise SystemExit("exterior area %.5f vs %.5f" % (poly_area2(ext), ins["exterior_area_mm2"]))
    if not all(inside_convex(p, win_ccw) for p in np.vstack([Tuv, ext])):
        raise SystemExit("detail window does not hold the triangle")
    A.ax.add_patch(Polygon(ip(clip_win(secs[22])), closed=True, facecolor=tint_hi, edgecolor="none", zorder=2))
    A.ax.add_patch(Polygon(ip(clip_win(secs[27])), closed=True, facecolor=tint_lo, edgecolor="none", zorder=2))
    ext_in = ip(ext)
    A.ax.add_patch(Polygon(ext_in, closed=True, facecolor=alert[0], edgecolor="none", zorder=3))
    hl = hatch_lines(ext_in, HATCH_PT / 72.0)
    A.ax.add_collection(LineCollection(hl, colors=pal["vermilion"], linewidths=0.4, linestyles="solid",
                                       capstyle="butt", zorder=3.2))
    A.ax.add_patch(Polygon(ext_in, closed=True, fill=False, edgecolor=tk.INK, lw=0.5, joinstyle="miter",
                           zorder=3.4))
    for k, col, ls in ((22, pal["green"], dash_green), (27, pal["cobalt"], "-")):
        P = secs[k]
        ivs = [seg_in_convex(a, b, win_ccw) for a, b in zip(P, np.roll(P, -1, axis=0))]
        if all(iv is not None and iv[0] < 1e-12 and iv[1] > 1.0 - 1e-12 for iv in ivs):
            A.ax.add_patch(Polygon(ip(P), closed=True, fill=False, edgecolor=col, lw=1.2, linestyle=ls,
                                   joinstyle="miter", zorder=4))
            continue
        for (a, b), iv in zip(zip(P, np.roll(P, -1, axis=0)), ivs):
            if iv is None or iv[1] - iv[0] < 1e-9:
                continue
            S = ip([a + iv[0] * (b - a), a + iv[1] * (b - a)])
            A.ax.plot(S[:, 0], S[:, 1], color=col, lw=1.2, linestyle=ls, solid_capstyle="butt",
                      dash_capstyle="butt", zorder=4)
    A.ax.add_patch(Polygon(ip(Tuv), closed=True, fill=False, edgecolor=tk.INK, lw=0.9, joinstyle="miter",
                           zorder=5))
    tv = ip(Tuv)
    A.ax.plot(tv[:, 0], tv[:, 1], linestyle="none", marker="o", ms=2.2, mew=0.0, color=tk.INK, zorder=6)
    A.ax.add_patch(Rectangle((IX0, IY0), FW, FH, fill=False, edgecolor=tk.SLATE, lw=0.4, zorder=7))
    XI = IX0 + FW + 0.10
    det_labels = (("polytope 22", (6.8, 2.0), secs[22], False), ("exterior", (4.6, -0.45), ext, True),
                  ("polytope 27 (box)", (7.7, -1.65), secs[27], False))
    for s, uvp, poly, in_tri in det_labels:
        if not inside_convex(uvp, poly) or inside_convex(uvp, Tuv) != in_tri:
            raise SystemExit("detail anchor of %r is not where it should be" % s)
        a = ip(uvp)[0]
        A.dogleg(s, a, (XI, a[1]))
    sb_det = 2.0
    if not 0.15 <= sb_det * SI / FW <= 0.25:
        raise SystemExit("detail scale bar is %.0f%% of its width" % (100 * sb_det * SI / FW))
    A.scalebar(IX0 + FW - sb_det * SI, IX0 + FW, IY0 - 0.20, "%.0f mm" % sb_det)

    checks += L.leader_over_render(rA, (x0p, ytp), A.leaders, DPI)
    A.header(LM, YH1, "(a)")

    # ------------------------------------------------------------------ (b) schematic, 2D analogue (side by side)
    A.header(LM, YH2, "(b)")
    lo_pts = [(0.0, 0.0), (4.0, 0.0), (0.0, 1.5)]
    hi_pts = [(0.0, 1.5), (4.0, 3.0), (0.0, 3.0)]
    T2 = L.closed_ring(np.array([(0.0, 1.5), (4.0, 0.0), (4.0, 3.0)]), True)
    Mclip = np.array([4.0, 1.5])
    edges_thin = [((0, 0), (4, 0)), ((0, 0), (0, 1.5)), ((0, 1.5), (0, 3)), ((0, 3), (4, 3))]
    verts = np.array([(0, 0), (4, 0), (0, 1.5), (4, 3), (0, 3)], dtype=float)
    schem = {}
    for col_i, (xd, clipped) in enumerate(((XD1, False), (XD2, True))):
        def bp(P, xd=xd):
            P = np.atleast_2d(np.asarray(P, dtype=float))
            return np.column_stack([xd + P[:, 0] * SCB, YD + P[:, 1] * SCB])
        extra = [tuple(Mclip)] if clipped else []
        lo = dop8(lo_pts + extra, PADB)
        hi = dop8(hi_pts + extra, PADB)
        pieces = []
        for P in subtract_convex(T2, lo):
            pieces += subtract_convex(P, hi)
        area = sum(poly_area2(P) for P in pieces)
        a_lo, a_hi = intersect_convex(T2, lo), intersect_convex(T2, hi)
        a_both = intersect_convex(a_lo, hi) if a_lo is not None else None
        ie = (poly_area2(T2) - (poly_area2(a_lo) if a_lo is not None else 0.0)
              - (poly_area2(a_hi) if a_hi is not None else 0.0) + (poly_area2(a_both) if a_both is not None else 0.0))
        if abs(area - ie) > 1e-9:
            raise SystemExit("(b) subtraction %.6f vs inclusion-exclusion %.6f" % (area, ie))
        if clipped and area > 1e-9:
            raise SystemExit("(b) clipped pieces leave %.4f exposed" % area)
        if not clipped:
            if area < 0.1:
                raise SystemExit("(b) binned vertices leave nothing exposed")
            hull = convex_hull2(np.vstack(pieces))
            if abs(poly_area2(hull) - area) > 1e-9:
                raise SystemExit("(b) exposed region is not convex")
        A.ax.add_patch(Polygon(bp(lo), closed=True, facecolor=tint_lo, edgecolor="none", zorder=2))
        A.ax.add_patch(Polygon(bp(hi), closed=True, facecolor=tint_hi, edgecolor="none", zorder=2.1))
        if not clipped:
            hin = bp(hull)
            A.ax.add_patch(Polygon(hin, closed=True, facecolor=alert[0], edgecolor="none", zorder=3))
            A.ax.add_collection(LineCollection(hatch_lines(hin, HATCH_PT / 72.0), colors=pal["vermilion"],
                                               linewidths=0.4, linestyles="solid", capstyle="butt", zorder=3.2))
            A.ax.add_patch(Polygon(hin, closed=True, fill=False, edgecolor=tk.INK, lw=0.5, joinstyle="miter",
                                   zorder=3.4))
        A.ax.add_patch(Polygon(bp(lo), closed=True, fill=False, edgecolor=pal["cobalt"], lw=1.2, linestyle="-",
                               joinstyle="miter", zorder=4))
        A.ax.add_patch(Polygon(bp(hi), closed=True, fill=False, edgecolor=pal["green"], lw=1.2,
                               linestyle=dash_green, zorder=4))
        ys_ = YD + 1.5 * SCB
        xs0 = (XL1 + L.GAP_LABEL) if not clipped else xd - 0.3 * SCB
        A.ax.plot([xs0, xd + 4.3 * SCB], [ys_, ys_], color=tk.SLATEDEEP, lw=0.5, linestyle=DASH_PLANE, zorder=4.5)
        for a, b in edges_thin:
            S = bp([a, b])
            A.ax.plot(S[:, 0], S[:, 1], color=tk.INK, lw=0.5, linestyle="-", solid_capstyle="round", zorder=5)
        A.ax.add_patch(Polygon(bp(T2), closed=True, fill=False, edgecolor=tk.INK, lw=0.9, joinstyle="miter",
                               zorder=5.5))
        vb = bp(verts)
        A.ax.plot(vb[:, 0], vb[:, 1], linestyle="none", marker="o", ms=2.2, mew=0.0, color=tk.INK, zorder=6)
        if not clipped:
            for s, v in (("upper polytope", 2.4), ("lower polytope", 0.6)):
                A.dogleg(s, bp((-PADB, v))[0], (XL1, YD + v * SCB), side="left")
            A.text(XL1, ys_, "slab plane", ha="right", va="center")
            ae = bp((3.85, 1.0))[0]
            if not inside_convex((3.85, 1.0), hull):
                raise SystemExit("(b) exposed anchor is outside the region")
            A.dogleg("exposed", ae, (XRB1, ae[1]))
            A.text(xd + 2.0 * SCB, YD + 3.0 * SCB + 0.14, "vertex-only binning (R13)", ha="center", va="baseline")
        else:
            mc = bp(Mclip)[0]
            rc = 0.022
            A.ax.add_patch(Circle(mc, rc, facecolor="white", edgecolor=tk.INK, lw=0.6, zorder=6.5))
            ac = mc + rc * np.array([math.cos(math.pi / 4), math.sin(math.pi / 4)])
            A.dogleg("clip point", ac, (XRB2, mc[1] + 0.13), dot=False)
            A.text(xd + 2.0 * SCB, YD + 3.0 * SCB + 0.14, "Sutherland\u2013Hodgman clipping (R14)",
                   ha="center", va="baseline")
        schem["left" if not clipped else "right"] = {
            "lower_polytope": np.round(lo, 4).tolist(), "upper_polytope": np.round(hi, 4).tolist(),
            "exposed_area_units2": round(area, 6),
            "exposed_polygon": np.round(hull, 4).tolist() if not clipped else []}

    paths = A.finish(STEM, DPI, checks)
    write_sidecars(d, z, paths, tk, dict(
        rA=rA, frA=frA, fr=fr, vis1629=vis1629, a_tri=a_tri, a524=a524, tri_o=tri_o, sel=len(sel),
        delta=delta, schem=schem, test_facts=test_facts, tints=[tint_lo, tint_hi],
        hatch_segments=len(hl), FW=FW, FH=FH))
    print("ok", [os.path.basename(p) for p in paths], "framing", fr, "face %d visible px %d" % (FACE, vis1629),
          "anchors", np.round(a_tri, 3).tolist(), np.round(a524, 3).tolist(), "triad", tri_o.tolist(),
          "scale %.3f px/mm" % frA.scale)


def write_sidecars(d, z, paths, tk, v):
    import _p09_render as R
    pal = tk.TK_PALETTE
    ins, r13, r14, p = d["inset"], d["r13"], d["r14"], d["paper"]
    blobs = d["blobs"]
    mesh_blob = blobs[MESH]["render"]
    sources = [
        C.repo_source(MESH, note="mesh as loaded by the tests/test_clash.py fixture (trimesh.load, "
                      "force='mesh'); blob %s at f5c417b, 764b939 and the render commit" % mesh_blob[:7]),
        C.repo_source("cad/_collision_hulls.py", commit=C.R13_COMMIT,
                      note="R13 hull blob (module blob %s, unchanged since commit 0c0608c)"
                      % blobs["cad/_collision_hulls.py"]["r13_guide"][:7]),
        C.repo_source("cad/_collision_hulls.py", commit=C.PAPER_COMMIT,
                      note="R14 hull blob (module blob %s)" % blobs["cad/_collision_hulls.py"]["paper_pin"][:7]),
        C.repo_source("tests/test_clash.py", commit=C.R13_COMMIT,
                      note="R13 test: per-vertex containment only (no exact subtraction, no self-test)"),
        C.repo_source("tests/test_clash.py", commit=C.PAPER_COMMIT,
                      note="R14 helpers _clip_poly_halfspace L243-266 and _exact_triangle_uncovered_max L269-309, "
                           "used unchanged for the escape computation; self-test L322-328 (> 0.5 mm)"),
        C.repo_source("cad/kinematics.py", note="INSTANCES: wrist_hand_mount on link hand, identity local transform"),
        C.paper_source("figures/data/fig05_r13_escape.json", "computed by figures/compute_fig05_r13_escape.py"),
        C.paper_source("sections/07_case_study_r13_r14.tex", "L12 caption; L19; L27; L32"),
        {"name": "council-r13-hand1-cad-guide-opus.md", "lines": "21-34",
         "note": "R13 audit report that found the escape (named by the paper; not read for any number here)"},
    ]
    numbers = [
        {"printed": "triangle %d in its own plane" % FACE, "class": "computed (selection rule)",
         "value": {"face": FACE, "rule": ins["rule"], "area_mm2": ins["area_mm2"],
                   "exterior_area_mm2": ins["exterior_area_mm2"], "camera_facing": ins["camera_facing"],
                   "visible_px_ss2": v["vis1629"]},
         "anchor": "data json inset; the caption's inset triangle"},
        {"printed": "%d protruding triangles" % len(z["esc13"]), "class": "computed; matches tex",
         "value": len(z["esc13"]), "anchor": p["protruding_triangles"]["anchor"]},
        {"printed": "polytope 22; polytope 27 (box); exterior", "class": "computed",
         "value": {"vertex_polytopes_r13": ins["vertex_polytopes_r13"],
                   "r13_hand_polytopes_with_8_vertices": d["hull_blob"]["r13"]["hand_cells_with_8_vertices"],
                   "exterior_pieces": ins["exterior_pieces"]},
         "anchor": "true-shape sections of the R13 hand-link polytopes (indices within the hand link, as the "
                   "tex's 'polytope 26' and 'polytope 0' for triangle 8541) by the plane of triangle %d (data json "
                   "inset)" % FACE},
        {"printed": "2 mm (detail scale bar)", "class": "drawing scale", "value": {"in_per_mm": SI}},
        {"printed": "%d / %d; %d / %d" % (d["hull_blob"]["r13"]["hand_cells"], d["hull_blob"]["r13"]["polytopes"],
                                        d["hull_blob"]["r14"]["hand_cells"], d["hull_blob"]["r14"]["polytopes"]),
         "class": "computed from the hull blobs; matches tex", "anchor": "sections/07 L19, L32"},
        {"printed": "8 or 48; 48", "class": "computed; matches tex", "anchor": "sections/07 L19 ({8, 48}); L32"},
        {"printed": "45\u2009147 B; 44\u2009951 B", "class": "computed; matches tex", "anchor": "sections/07 L19, L32"},
        {"printed": "%s; %s" % (blobs["cad/_collision_hulls.py"]["r13_guide"][:7],
                                blobs["cad/_collision_hulls.py"]["paper_pin"][:7]),
         "class": "git blob ids", "value": blobs["cad/_collision_hulls.py"],
         "anchor": "git rev-parse <commit>:cad/_collision_hulls.py (the tex's 0c0608c is a commit)"},
        {"printed": "per vertex; exact subtraction; none; straddling box > 0.5 mm", "class": "read from the tests",
         "value": v["test_facts"], "anchor": "sections/07 L19, L32; tests/test_clash.py at f5c417b and 764b939"},
        {"printed": "1402; 996", "class": "computed (R13 matches tex L27; R14 computed here)",
         "value": [r13["straddling_faces"], r14["straddling_faces"]],
         "anchor": "faces whose vertices are not all inside one polytope (within tol)"},
        {"printed": "524; 0", "class": "computed (exact subtraction, tol %.3f mm)" % d["tolerance_mm"],
         "value": [r13["exact"]["faces_over_tol"], r14["exact"]["faces_over_tol"]], "anchor": "sections/07 L27, L32"},
        {"printed": "512/512; 512/512", "class": "copied from the tex", "anchor": p["pytest"]["anchor"]},
        {"printed": "f5c417b, cdde4fa; 764b939, 1b875b0", "class": "commit ids", "value": d["commits"],
         "anchor": "sections/07 L19, L32 and the fig05 caption"},
    ]
    sm = r13["sampling"]
    discrepancies = [
        "The tex's 'git blob 0c0608c' (caption and L19) is a commit (%s, %s, '%s...'), not a blob. It is the last "
        "commit that changed cad/_collision_hulls.py before R14; the R13 module blob is %s and the R14 blob is %s."
        % (d["object_0c0608c"]["commit"][:12], d["object_0c0608c"]["date"], d["object_0c0608c"]["subject"][:48],
           blobs["cad/_collision_hulls.py"]["r13_guide"], blobs["cad/_collision_hulls.py"]["paper_pin"]),
        "Maximum protrusion: the exact test-side subtraction gives %.4f mm (face %d); sampling with the paper's "
        "scheme (%s) gives %.4f mm (face %d, %d outside samples, %d unique points). The paper's +0.6033 mm is "
        "reproduced only by the 30-step barycentric grid alone (496 points per face, 189 852 outside samples, "
        "max 0.6033 mm at face 8300; scratch probe, not committed). The paper's 197 100 exterior points is not "
        "reproduced by any scheme tried (616/526/585 points per face, unique or not)."
        % (r13["exact"]["max_mm"], r13["exact"]["max_face"], sm["scheme"], sm["max_mm"], sm["max_face"],
           sm["outside_samples"], sm["outside_points_unique"]),
        "Band: the exterior regions span z %.3f-%.3f mm (exact); the outside samples span z %.4f-%.4f mm; the "
        "tex has 20.77-21.95 mm." % (r13["exterior"]["z_mm"][0], r13["exterior"]["z_mm"][1],
                                      sm["outside_bbox_mm"][0][2], sm["outside_bbox_mm"][1][2]),
        "None of 0.6100, 0.6085, 0.6033 or the z band is printed in the figure; they are listed here.",
    ]
    deviations = [
        "The detail shows triangle %d, not 8541: 8541 is a 0.030 mm2 needle facing away from the plate camera "
        "(n . view = %.2f); %d is the escaping face with the largest exterior area among those facing the camera."
        % (FACE, d["triangle_8541"]["camera_facing"], FACE),
        "Whole faces are drawn in the alert ramp (a face is alert when its exterior area is non-empty); the "
        "exterior slivers themselves are shown only in the detail.",
        "The exterior region is hatched (45 deg vermilion, 0.4 pt, 2.4 pt pitch) as the caption asks; the "
        "cad_plate_spec forbids hatching only on section caps.",
        "The detail has a 0.4 pt slate hairline frame.",
        "R14 straddling count (%d) is computed here; the tex does not give it." % r14["straddling_faces"],
        "'vermillion' in the caption should be 'vermilion' (tk palette name).",
        "Digit grouping follows siunitx defaults (thin space for 5 or more digits; 1402 ungrouped).",
        "(b) is a 2D analogue with 8-direction polytopes (pad %.2f units), not the 26-direction 3D hulls; it is "
        "labelled schematic. Its regions are computed (half-plane subtraction checked by inclusion-exclusion)."
        % PADB,
    ]
    layout = {"width_in": W, "height_in": H, "dpi_png": DPI,
              "a_axes_in": [AX0, AY0, AW, AH], "a_frame_px": [v["rA"].w, v["rA"].h], "a_framing": v["fr"],
              "a_scale_px_per_mm": round(v["frA"].scale, 4),
              "detail_window_mm": list(WIN), "detail_in_per_mm": SI, "detail_frame_in": [IX0, IY0, round(v["FW"], 4),
                                                                                       round(v["FH"], 4)],
              "anchors_in": {"triangle": np.round(v["a_tri"], 4).tolist(), "protruding": np.round(v["a524"], 4).tolist()},
              "triangle_anchor_inset_mm": round(v["delta"], 4), "triad_origin_in": v["tri_o"].tolist(),
              "b_scale_in_per_unit": SCB, "b_origins_in": [[XD1, YD], [XD2, YD]]}
    prov = {
        "figure_type": "plate of repository geometry (a: P2 hidden-line with a true-shape detail) and schematic (b); "
                       "comparison table typeset in LaTeX",
        "sources": sources,
        "data": ["figures/data/fig05_r13_escape.json", "figures/data/fig05_r13_escape.npz"],
        "method": (
            "(a) wrist_hand_mount.stl loaded as the test fixture does; the R13 hull blob (cad/_collision_hulls.py at "
            "f5c417b) is checked face by face with the R14 test helpers (tests/test_clash.py at 764b939, used "
            "unchanged, tol %.3f mm) by compute_fig05_r13_escape.py. Faces with a positive uncovered maximum are "
            "alert (%d); triangle %d gets the same tone and an outline. Hidden-line plate in the house view (1, 1, "
            "0.6), posterised per sample from crease-aware normals (no scale bar on the three-quarter view per "
            "cad_plate_spec section 9). The detail is the plane of triangle %d (u = +y, v = +z, origin (34.8, -2, 22) mm) "
            "with the true-shape sections of every R13 hand polytope that meets the window (polytopes 22 and 27; 27 is "
            "one of the two 8-vertex boxes), the exterior region from the exact subtraction (one piece, %.5f mm2), "
            "the triangle, and a 2 mm true-shape scale bar. (b) 2D analogue computed here side by side: T1, T3 in one "
            "slab each, T2 crossing; 8-direction polytopes of the binned vertices (left) and of the vertices plus the "
            "clip point (4, 1.5) (right); exposed region = T2 minus both polytopes by half-plane subtraction."
            % (d["tolerance_mm"], len(z["esc13"]), FACE, FACE, ins["exterior_area_mm2"])),
        "checks": {"test_facts": v["test_facts"], "detail_face_visible_px_ss2": v["vis1629"],
                   "far_ear_wall_faces": v["sel"], "schematic": v["schem"], "hatch_segments_detail": v["hatch_segments"],
                   "escaping_equals_straddling_over_tol": True, "r14_faces_over_tol": r14["exact"]["faces_over_tol"],
                   "mesh_blob_identical": {k: blobs[MESH][k] for k in ("r13_guide", "paper_pin", "render")}},
        "numbers": numbers,
        "discrepancies": discrepancies,
        "deviations": deviations,
        "colours": {"text": [tk.INK, tk.SLATEDEEP], "alert": list(C.ramp("alert")), "neutral": list(C.ramp("neutral")),
                    "polytope_22_upper": pal["green"], "polytope_27_lower": pal["cobalt"], "tints": v["tints"],
                    "hatch": pal["vermilion"], "detail_frame": tk.SLATE,
                    "triad": {"x": pal["vermilion"], "y": pal["green"], "z": pal["cobalt"]}},
        "layout": layout,
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(pth, C.PAPER_DIR) for pth in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)

    view = R.view_from(VIEW_DIR)
    plate = {
        "type": "P2 hidden-line with a true-shape detail (a); schematic (b) is not a plate",
        "panels": {
            "a": {"type": "P2", "subject": MESH + " in its own link frame (identity local transform)",
                  "projection": "orthographic", "tones": "neutral; alert for the R13-escaping faces",
                  "shading": "posterised per sample from crease-aware interpolated normals (smoothing groups break "
                             "at %.0f deg)" % R.CREASE_DEG,
                  "detail": {"plane": "plane of triangle %d" % FACE, "frame": ins["plane_frame"],
                             "projection": "true shape", "in_per_mm": SI, "scale_bar_mm": 2.0,
                             "hand_polytopes": [22, 27],
                             "exterior": "alert t0 fill, vermilion 45 deg hatch, 0.5 pt ink outline"}},
        },
        "sources": sources[:3],
        "pose": {"source": "cad/kinematics.py", "note": "single link in its own frame; no joint pose involved"},
        "camera": {"projection": "orthographic", "direction": list(VIEW_DIR), "up": [0.0, 0.0, 1.0],
                   "roll_deg": 0.0, "fovy_deg": None, "view_rows": np.round(view, 6).tolist()},
        "tones": {"default": "neutral", "alert": "R13-escaping faces"},
        "edges": {"crease_deg": R.CREASE_DEG, "depth_eps_mm": R.DEPTH_EPS, "silhouette_pt": 0.9, "crease_pt": 0.5,
                  "class_outline_pt": 0.5},
        "output": {"width_in": W, "height_in": H, "dpi": DPI, "supersample": 2,
                   "supersample_method": "2x grid averaged down by area", "formats": ["pdf", "png"]},
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
    }
    C.assert_no_abs_paths(plate)
    C.write_plate_sidecar(STEM, plate)


if __name__ == "__main__":
    main()
