"""Data for figure 4: per-face certified containment bounds and per-link outward excess.

Everything is read from the tkhand repository, read-only. Geometry is read at the render
commit f8315ea; the hull module, the 35 hand-side STL meshes and the forward kinematics
used here are byte-identical at the paper pin 764b939 (checked below):

  * cad/_collision_hulls.py load_hulls(): the stored polytopes of the 27 hand-side links;
  * cad/kinematics.py INSTANCES: the 35 hand-side mesh instances and their link-frame
    transforms (links base, forearm and ring are skipped, as in the test);
  * every mesh loaded as the tests/test_clash.py fixture loads it
    (trimesh.load(path, force="mesh"), processed), so face indices match the test;
  * the two exact-subtraction helpers of tests/test_clash.py at the paper pin
    (_clip_poly_halfspace, _exact_triangle_uncovered_max), extracted with `ast` so no
    pytest fixture runs.

Per face f (equation eq:cf_bounds of sections/06_verification.tex), with
s_k(x) = max_i (a_ki . x + b_ki) over the rows of ConvexHull(polytope k).equations:

  * single-slab faces are those for which one polytope holds all three vertices at
    eps = 0 (pass 2 at the eps = 0 of sections/06 L34; 22,741 straddling faces remain;
    at the test's 0.002 mm the count is recorded too). A single-slab face whose bound is
    at or below FALLBACK_MM is one piece. Every other face is split by every inferred
    slab plane that crosses it (Sutherland-Hodgman, both sides kept, with the test's
    _clip_poly_halfspace). A slab plane is inferred between two polytopes of a link that
    are neighbours on the other two axes and whose extents along a coordinate axis
    overlap by twice the 0.030 mm pad (to PLANE_TOL);
  * fallback: a piece whose bound is above FALLBACK_MM (the top of the int32 quantisation
    band of eq:quant_bound, -0.030 + 0.866 um) is fan-triangulated and split four ways at
    edge midpoints until each leaf is at or below it, to depth DEPTH_MAX (the depth of
    the paper's subdivision audit) or a budget of BUDGET evaluations per face;
  * c+ = max over pieces (leaves) of min_k max_v s_k(v); c- = max over every piece and
    leaf vertex of min_k s_k(v). c- <= max_x min_k s_k(x) <= c+ because s_k is convex;
  * for every face whose c+ is above the largest c- of all faces, the exact maximum of
    min_k s_k over the face, by bisection on the tolerance of the test's exact
    subtraction (covered at eps  <=>  max_x min_k s_k(x) <= eps); this pins the exact
    worst face. The subtraction at the bisected tolerance eps* partitions the face into
    convex pieces each inside one polytope offset by eps*, so eps* is c+ of that finer
    partition; the stored certified bound `cert` takes eps* on these faces and c+
    elsewhere (eq:cf_bounds holds for any partition).

Per link, the one-sided outward excess: distances from points on the boundary of the
union of the link's polytopes to the link's meshes. Points lie on a barycentric lattice
(spacing <= H_MM) over every triangle of each polytope's hull; points strictly inside
another polytope of the link are dropped. Distances are exact point-to-triangle distances
(VTK implicit poly-data distance, checked against brute force on a subset). Distance is
1-Lipschitz, so the sampled maximum is within H_MM / sqrt(3) of the supremum.

Writes figures/data/fig04_signed_distance.json and figures/data/fig04_signed_distance.npz.
"""

import ast
import gc
import math
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402

TOL = 0.002                          # mm, the test's containment tolerance
STRAD_TOL = 0.0                      # mm, pass-2 tolerance of the eps = 0 run (L34)
PAD = 0.030                          # mm, outward pad of every polytope (sections/05)
Q_ROUND = 0.0005 * math.sqrt(3.0)    # mm, int32 um rounding bound of eq:quant_bound
FALLBACK_MM = -(PAD - Q_ROUND)       # -0.029134 mm: top of the quantisation band
DEPTH_MAX = 11
BUDGET = 60000                       # node evaluations per face in the fallback
PLANE_TOL = 0.003                    # mm, tolerance of the 2 x pad overlap test
H_MM = 0.30                          # mm, lattice spacing of the excess samples
CHECK_PER_LINK = 24                  # brute-force distance checks per link
SKIP_LINKS = ("base", "forearm", "ring")
HULLS = "cad/_collision_hulls.py"
TEST = "tests/test_clash.py"
KIN = "cad/kinematics.py"
OUT_JSON = os.path.join(C.DATA_DIR, "fig04_signed_distance.json")
OUT_NPZ = os.path.join(C.DATA_DIR, "fig04_signed_distance.npz")

# Numbers stated by the paper (sections/06_verification.tex), for comparison.
PAPER = {
    "instances": (35, "L12, L23, L42"),
    "faces": (297018, "L23, L42"),
    "straddling_faces": (22741, "L23"),
    "exact_worst_mm": (-0.029433, "L34 (exact subtraction at eps = 0), L42 caption"),
    "worst_vertex_mm": (-0.029433, "L34 (ring_intermediate)"),
    "worst_interior_sample_mm": (-0.029527, "L34 (palm)"),
    "quantisation_band_mm": ([-0.030000, -0.029134], "L34, eq:quant_bound"),
    "flag_threshold_mm": (-0.002, "L42 caption (0 faces)"),
    "colour_range_mm": ([0.02, 5.0], "L42 caption (a)"),
    "pad_floor_mm": ([0.0294, 0.0300], "L53"),
}


def test_helpers():
    """The two exact-subtraction helpers of tests/test_clash.py at the paper pin."""
    src = C.git_show(C.PAPER_COMMIT, TEST).decode()
    want = {"_clip_poly_halfspace", "_exact_triangle_uncovered_max"}
    body = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in want]
    if {n.name for n in body} != want:
        raise SystemExit("test helpers not found in %s@%s" % (TEST, C.PAPER_COMMIT[:7]))
    ns = {"np": np}
    exec(compile("from __future__ import annotations\n", "future", "exec"), ns)
    exec(compile(ast.Module(body=body, type_ignores=[]), "%s@%s" % (TEST, C.PAPER_COMMIT[:7]), "exec"), ns)
    lines = {n.name: [n.lineno, n.end_lineno] for n in body}
    return ns["_clip_poly_halfspace"], ns["_exact_triangle_uncovered_max"], lines


def chain_of(link):
    head = link.split("_", 1)[0]
    return head if head in C.CHAINS else "hand"


# ---------------------------------------------------------------------------
# Polytope evaluation
# ---------------------------------------------------------------------------
class Union:
    """The polytopes of one link: s_k for all k at once."""

    def __init__(self, eqs):
        R = max(len(e) for e in eqs)
        E = np.empty((len(eqs), R, 4))
        for k, e in enumerate(eqs):
            E[k, :len(e)] = e
            E[k, len(e):] = e[0]          # repeated rows leave the max unchanged
        self.A = E[:, :, :3]
        self.b = E[:, :, 3]
        self.K = len(eqs)

    def s(self, P):
        """(m, K) values s_k at the points P (m, 3)."""
        return (np.einsum("mj,krj->mkr", P, self.A) + self.b[None]).max(axis=2)


def link_planes(PV):
    """Slab planes (axis, value) between neighbouring polytopes whose extents along that
    axis overlap by 2 x PAD (to PLANE_TOL); merged within 1 um."""
    lo = np.array([p.min(axis=0) for p in PV])
    hi = np.array([p.max(axis=0) for p in PV])
    raw = []
    for d in range(3):
        others = [e for e in range(3) if e != d]
        for a in range(len(PV)):
            for b in range(len(PV)):
                if a == b or abs((hi[a, d] - lo[b, d]) - 2.0 * PAD) > PLANE_TOL:
                    continue
                if any(min(hi[a, e], hi[b, e]) - max(lo[a, e], lo[b, e]) <= 0.0 for e in others):
                    continue
                raw.append((d, 0.5 * (hi[a, d] + lo[b, d]), a, b))
    merged = []
    for d, v, a, b in sorted(raw):
        if merged and merged[-1][0] == d and abs(merged[-1][1] - v) < 1e-3:
            merged[-1][2].append((a, b))
        else:
            merged.append([d, v, [(a, b)]])
    return [(d, v, pairs) for d, v, pairs in merged]


def face_bounds(T, U, planes, clip):
    """(c+, c-, n_pieces, fallback, leaves, unresolved) for the triangle T (3, 3)."""
    pieces = [T]
    for d, v, _ in planes:
        x = T[:, d] - v
        if x.max() <= 1e-11 or x.min() >= -1e-11:
            continue
        nrm = np.zeros(3)
        nrm[d] = 1.0
        new = []
        for P in pieces:
            y = P[:, d] - v
            if y.max() <= 1e-11 or y.min() >= -1e-11:
                new.append(P)
                continue
            for keep in (True, False):
                Q = clip(P, nrm, -v, keep)
                if Q is not None:
                    new.append(Q)
        pieces = new
    cplus, cminus = -np.inf, -np.inf
    fallback, leaves, unresolved = False, 0, 0
    for P in pieces:
        S = U.s(P)
        c = float(S.max(axis=0).min())
        cminus = max(cminus, float(S.min(axis=1).max()))
        if c <= FALLBACK_MM:
            cplus = max(cplus, c)
            leaves += 1
            continue
        fallback = True
        stack = [(np.array([P[0], P[i], P[i + 1]]), 0) for i in range(1, len(P) - 1)]
        evals = 0
        while stack:
            tri, depth = stack.pop()
            S = U.s(tri)
            evals += 1
            c = float(S.max(axis=0).min())
            cminus = max(cminus, float(S.min(axis=1).max()))
            if c <= FALLBACK_MM or depth >= DEPTH_MAX or evals >= BUDGET:
                cplus = max(cplus, c)
                leaves += 1
                unresolved += int(c > FALLBACK_MM)
                continue
            a, b, cc = tri
            ab, bc, ca = (a + b) / 2.0, (b + cc) / 2.0, (cc + a) / 2.0
            stack += [(np.array(t), depth + 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, cc), (ab, bc, ca))]
    return cplus, cminus, len(pieces), fallback, leaves, unresolved


def exact_face(T, eqs, sub, lo, hi, iters=24):
    """max_x in T of min_k s_k(x), by bisection on the exact subtraction's tolerance."""
    vs = np.array([(T @ e[:, :3].T + e[:, 3]).max(axis=1) for e in eqs])   # (K, 3)
    order = sorted(range(len(eqs)), key=lambda k: vs[k].min())
    ordered = [eqs[k] for k in order]
    lo, hi = lo - 1e-9, hi + 1e-12
    if sub(T, ordered, tol=hi) > hi:
        raise SystemExit("face not covered at its own upper bound")
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if sub(T, ordered, tol=mid) <= mid:
            hi = mid
        else:
            lo = mid
    return hi


# ---------------------------------------------------------------------------
# Outward excess
# ---------------------------------------------------------------------------
_BARY = {}


def bary(n):
    if n not in _BARY:
        ij = [(i, j) for i in range(n + 1) for j in range(n + 1 - i)]
        u = np.array([i for i, _ in ij], dtype=float) / n
        v = np.array([j for _, j in ij], dtype=float) / n
        _BARY[n] = np.stack([1.0 - u - v, u, v], axis=1)
    return _BARY[n]


def hull_lattice(pv):
    """Lattice points (spacing <= H_MM) on every triangle of the convex hull of pv."""
    from scipy.spatial import ConvexHull
    hull = ConvexHull(pv)
    out, area = [], 0.0
    for simp in hull.simplices:
        tri = pv[simp]
        e = np.linalg.norm(tri - np.roll(tri, -1, axis=0), axis=1)
        n = max(1, int(math.ceil(e.max() / H_MM)))
        out.append(bary(n) @ tri)
        area += 0.5 * np.linalg.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
    return np.vstack(out), area


def vtk_distance(V, F, P):
    """Unsigned distances from points P to the triangle mesh (V, F), via VTK."""
    from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
    from vtkmodules.vtkCommonCore import vtkDoubleArray, vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
    from vtkmodules.vtkFiltersCore import vtkImplicitPolyDataDistance
    pts = vtkPoints()
    pts.SetData(numpy_to_vtk(np.ascontiguousarray(V, dtype=np.float64), deep=True))
    cells = vtkCellArray()
    offs = np.arange(0, 3 * len(F) + 1, 3, dtype=np.int64)
    cells.SetData(numpy_to_vtkIdTypeArray(offs, deep=True),
                  numpy_to_vtkIdTypeArray(np.ascontiguousarray(F.ravel(), dtype=np.int64), deep=True))
    pd = vtkPolyData()
    pd.SetPoints(pts)
    pd.SetPolys(cells)
    ipd = vtkImplicitPolyDataDistance()
    ipd.SetInput(pd)
    out = np.empty(len(P))
    step = 200000
    for s0 in range(0, len(P), step):
        inp = numpy_to_vtk(np.ascontiguousarray(P[s0:s0 + step], dtype=np.float64), deep=True)
        res = vtkDoubleArray()
        ipd.FunctionValue(inp, res)
        out[s0:s0 + step] = np.abs(vtk_to_numpy(res))
        del inp, res
    del ipd, pd, cells, pts
    return out


def brute_distance(V, F, p):
    import trimesh
    tris = V[F]
    q = trimesh.triangles.closest_point(tris, np.repeat(p[None], len(tris), axis=0))
    return float(np.linalg.norm(q - p, axis=1).min())


def link_excess(PV, U, V, F, rng):
    pts_all, src_all, area_all = [], [], 0.0
    for k, pv in enumerate(PV):
        P, area = hull_lattice(pv)
        area_all += area
        keep = np.ones(len(P), dtype=bool)
        for j in range(len(PV)):
            if j == k:
                continue
            for s0 in range(0, len(P), 100000):
                Q = P[s0:s0 + 100000]
                sj = (Q @ U.A[j].T + U.b[j]).max(axis=1)
                keep[s0:s0 + 100000] &= sj >= -1e-7
        pts_all.append(P[keep])
        src_all.append(np.full(int(keep.sum()), k, dtype=np.int32))
    P = np.vstack(pts_all)
    src = np.concatenate(src_all)
    d = vtk_distance(V, F, P)
    pick = rng.choice(len(P), size=min(CHECK_PER_LINK, len(P)), replace=False)
    pick = np.unique(np.concatenate([pick, [int(np.argmax(d))]]))
    err = max(abs(brute_distance(V, F, P[i]) - d[i]) for i in pick)
    if err > 1e-6:
        raise SystemExit("VTK distance differs from brute force by %.3g mm" % err)
    i = int(np.argmax(d))
    return {
        "samples": int(len(P)), "hull_area_mm2": round(area_all, 1),
        "max_mm": round(float(d[i]), 4), "p95_mm": round(float(np.percentile(d, 95)), 4),
        "p50_mm": round(float(np.percentile(d, 50)), 4), "mean_mm": round(float(d.mean()), 4),
        "argmax_point_mm": [round(float(x), 3) for x in P[i]], "argmax_polytope": int(src[i]),
        "brute_force_checks": int(len(pick)), "brute_force_max_abs_err_mm": float("%.3g" % err),
    }


# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    root = C.import_repo()
    import trimesh
    from scipy.spatial import ConvexHull
    from cad import _collision_hulls as CH
    from cad import kinematics as K

    clip, sub, test_lines = test_helpers()
    # geometry identity between the render commit and the paper pin
    same = {p: C.git_blob(C.RENDER_COMMIT, p) == C.git_blob(C.PAPER_COMMIT, p) for p in (HULLS,)}
    hulls = CH.load_hulls()
    by_link = {}
    for inst in K.INSTANCES:
        if inst.link in SKIP_LINKS:
            continue
        by_link.setdefault(inst.link, []).append(inst)
    for insts in by_link.values():
        for inst in insts:
            same["stl/" + inst.stl] = (C.git_blob(C.RENDER_COMMIT, "stl/" + inst.stl)
                                        == C.git_blob(C.PAPER_COMMIT, "stl/" + inst.stl))
    if not all(same.values()):
        raise SystemExit("geometry differs from the paper pin: %r" % [k for k, v in same.items() if not v])

    arrays, inst_rows, link_rows, worst = {}, [], [], []
    tot_faces = tot_strad = tot_strad_test = tot_fallback = tot_unres = 0
    rng = np.random.default_rng(20261209)
    for link, insts in by_link.items():
        if link not in hulls:
            raise SystemExit("no polytopes for link %s" % link)
        PV = [np.asarray(v, dtype=float) for v, _, _ in hulls[link][0]]
        eqs = [ConvexHull(v).equations for v in PV]
        U = Union(eqs)
        planes = link_planes(PV)
        LV, LF, off = [], [], 0
        for inst in insts:
            m = trimesh.load(os.path.join(root, "stl", inst.stl), force="mesh")
            V = trimesh.transform_points(m.vertices, inst.local)
            F = np.asarray(m.faces)
            LV.append(V)
            LF.append(F + off)
            off += len(V)
            v_sd = np.stack([(V @ e[:, :3].T + e[:, 3]).max(axis=1) for e in eqs], axis=0)
            if float(v_sd.min(axis=0).max()) > TOL:
                raise SystemExit("%s: vertex outside its link's polytopes" % inst.name)
            t_sd = np.maximum(np.maximum(v_sd[:, F[:, 0]], v_sd[:, F[:, 1]]), v_sd[:, F[:, 2]])
            single = t_sd.min(axis=0) <= STRAD_TOL
            strad_test = int((t_sd.min(axis=0) > TOL).sum())
            cplus = t_sd.min(axis=0).astype(float)
            cminus = v_sd.min(axis=0)[F].max(axis=1).astype(float)
            fb = np.zeros(len(F), dtype=bool)
            npieces = np.ones(len(F), dtype=np.int32)
            todo = np.flatnonzero(~single | (cplus > FALLBACK_MM))
            unres = 0
            for fi in todo:
                cp, cm, n_p, used_fb, _, u = face_bounds(V[F[fi]], U, planes, clip)
                cplus[fi], cminus[fi], npieces[fi], fb[fi] = cp, max(cm, cminus[fi]), n_p, used_fb
                unres += u
            if (cminus > cplus + 1e-12).any():
                raise SystemExit("%s: c- above c+" % inst.name)
            arrays[inst.name + "/cplus"] = cplus
            arrays[inst.name + "/cminus"] = cminus
            arrays[inst.name + "/single"] = single
            arrays[inst.name + "/fallback"] = fb
            arrays[inst.name + "/pieces"] = npieces
            depth = -cplus
            q = np.percentile(depth, [0, 5, 25, 50, 75, 95, 100])
            inst_rows.append({
                "instance": inst.name, "link": link, "chain": chain_of(link), "stl": "stl/" + inst.stl,
                "faces": int(len(F)), "straddling": int((~single).sum()),
                "straddling_at_test_tol": strad_test,
                "fallback_faces": int(fb.sum()), "unresolved_leaves": int(unres),
                "cplus_max_mm": round(float(cplus.max()), 6), "cminus_max_mm": round(float(cminus.max()), 6),
                "depth_quantiles_mm": {k: round(float(x), 5) for k, x in zip(
                    ("p0", "p5", "p25", "p50", "p75", "p95", "p100"), q)},
                "faces_depth_over_5mm": int((depth > 5.0).sum()),
                "faces_cplus_over_flag": int((cplus > -0.002).sum()),
            })
            tot_faces += len(F)
            tot_strad += int((~single).sum())
            tot_strad_test += strad_test
            tot_fallback += int(fb.sum())
            tot_unres += unres
            worst.append((inst.name, V, F, eqs, cplus, cminus))
            print("%-22s %6d faces %5d strad %4d fallback  c+max %.6f  c-max %.6f  (%.0f s)" % (
                inst.name, len(F), (~single).sum(), fb.sum(), cplus.max(), cminus.max(), time.time() - t0),
                flush=True)
        LVa, LFa = np.vstack(LV), np.vstack(LF)
        ex = link_excess(PV, U, LVa, LFa, rng)
        link_rows.append({"link": link, "chain": chain_of(link), "polytopes": len(PV),
                          "instances": [i.name for i in insts],
                          "slab_planes": [{"axis": "xyz"[d], "value_mm": round(v, 4), "pairs": len(p)}
                                          for d, v, p in planes],
                          "excess": ex})
        print("  link %-20s %2d polytopes %2d planes  excess max %.3f p95 %.3f  (%d samples, %.0f s)" % (
            link, len(PV), len(planes), ex["max_mm"], ex["p95_mm"], ex["samples"], time.time() - t0), flush=True)
        del LV, LF, LVa, LFa
        gc.collect()

    # exact maximum on every face whose upper bound is above the largest lower bound
    cminus_max = max(float(w[5].max()) for w in worst)
    print("exact bisection on %d faces" % sum(int((w[4] > cminus_max).sum()) for w in worst), flush=True)
    exact = []
    for name, V, F, eqs, cplus, cminus in worst:
        cert = cplus.copy()
        refined = np.zeros(len(cplus), dtype=bool)
        for fi in np.flatnonzero(cplus > cminus_max):
            x = exact_face(V[F[fi]], eqs, sub, float(cminus[fi]), float(cplus[fi]))
            exact.append((x, name, int(fi), float(cplus[fi]), float(cminus[fi])))
            cert[fi] = min(x, float(cplus[fi]))
            refined[fi] = True
        if (cminus > cert + 1e-9).any():
            raise SystemExit("%s: c- above the refined bound" % name)
        arrays[name + "/cert"] = cert
        arrays[name + "/refined"] = refined
        row = next(r for r in inst_rows if r["instance"] == name)
        dq = np.percentile(-cert, [0, 5, 25, 50, 75, 95, 100])
        row.update({
            "refined_faces": int(refined.sum()), "cert_max_mm": round(float(cert.max()), 7),
            "cert_depth_quantiles_mm": {k: round(float(x), 5) for k, x in zip(
                ("p0", "p5", "p25", "p50", "p75", "p95", "p100"), dq)},
            "faces_cert_over_flag": int((cert > -0.002).sum()),
        })
    exact.sort(reverse=True)
    # the face holding the largest c-
    cm_face = max(((float(w[5].max()), w[0], int(np.argmax(w[5]))) for w in worst))
    exact_worst = max([e[0] for e in exact] + [cminus_max])
    if exact and exact[0][0] >= cminus_max:
        ew = {"value_mm": round(exact[0][0], 7), "instance": exact[0][1], "face": exact[0][2],
              "cplus_mm": round(exact[0][3], 7), "cminus_mm": round(exact[0][4], 7)}
    else:
        ew = {"value_mm": round(cminus_max, 7), "instance": cm_face[1], "face": cm_face[2],
              "note": "attained at a face vertex (largest c-)"}
    cp_all = np.concatenate([w[4] for w in worst])
    ce_all = np.concatenate([arrays[w[0] + "/cert"] for w in worst])
    cm_all = np.concatenate([w[5] for w in worst])
    sg_all = np.concatenate([arrays[w[0] + "/single"] for w in worst])
    i_cp = int(np.argmax(cp_all))
    starts = np.cumsum([0] + [len(w[4]) for w in worst])
    k_cp = int(np.searchsorted(starts, i_cp, side="right") - 1)
    data = {
        "schema": "p09-fig04/1",
        "render_commit": C.RENDER_COMMIT, "paper_commit": C.PAPER_COMMIT,
        "geometry_identical_at_paper_pin": same,
        "test_helpers": {"path": TEST, "commit": C.PAPER_COMMIT, "lines": test_lines},
        "parameters": {"tol_mm": TOL, "pad_mm": PAD, "fallback_mm": round(FALLBACK_MM, 6),
                       "depth_max": DEPTH_MAX, "budget": BUDGET, "plane_tol_mm": PLANE_TOL,
                       "excess_lattice_mm": H_MM,
                       "excess_sampling_bound_mm": round(H_MM / math.sqrt(3.0), 4)},
        "totals": {
            "instances": len(inst_rows), "links": len(link_rows), "faces": int(tot_faces),
            "straddling": int(tot_strad), "single_slab": int(tot_faces - tot_strad),
            "straddling_tol_mm": STRAD_TOL, "straddling_at_test_tol": int(tot_strad_test),
            "test_tol_mm": TOL,
            "fallback_faces": int(tot_fallback), "unresolved_leaves": int(tot_unres),
            "cplus_max_mm": round(float(cp_all.max()), 7),
            "cplus_max_at": {"instance": worst[k_cp][0], "face": int(i_cp - starts[k_cp])},
            "cminus_max_mm": round(cminus_max, 7),
            "cminus_max_at": {"instance": cm_face[1], "face": cm_face[2]},
            "exact_worst": ew, "exact_checked_faces": len(exact),
            "exact_top": [[round(e[0], 7), e[1], e[2]] for e in exact[:12]],
            "faces_cplus_over_flag": int((cp_all > -0.002).sum()),
            "faces_depth_over_5mm": int((-cp_all > 5.0).sum()),
            "faces_depth_under_0p02mm": int((-cp_all < 0.02).sum()),
            "depth_min_mm": round(float(-cp_all.max()), 6), "depth_max_mm": round(float(-cp_all.min()), 4),
            "gap_max_mm": round(float((cp_all - cm_all).max()), 6),
            "gap_zero_faces": int(((cp_all - cm_all) <= 1e-12).sum()),
            "single_cplus_max_mm": round(float(cp_all[sg_all].max()), 7),
            "straddling_cplus_max_mm": round(float(cp_all[~sg_all].max()), 7),
            "cert": {
                "refined_faces": int(sum(int(arrays[w[0] + "/refined"].sum()) for w in worst)),
                "max_mm": round(float(ce_all.max()), 7),
                "faces_over_flag": int((ce_all > -0.002).sum()),
                "depth_min_mm": round(float(-ce_all.max()), 7),
                "depth_max_mm": round(float(-ce_all.min()), 4),
                "faces_depth_over_5mm": int((-ce_all > 5.0).sum()),
                "faces_depth_under_0p02mm": int((-ce_all < 0.02).sum()),
                "faces_in_pad_floor_0p0294_0p0300": int(((-ce_all >= 0.0294) & (-ce_all <= 0.0300)).sum()),
                "faces_in_quant_band": int(((ce_all >= -0.030000) & (ce_all <= FALLBACK_MM)).sum()),
                "gap_max_mm": round(float((ce_all - cm_all).max()), 7),
                "gap_zero_faces": int(((ce_all - cm_all) <= 1e-12).sum()),
                "single_max_mm": round(float(ce_all[sg_all].max()), 7),
                "straddling_max_mm": round(float(ce_all[~sg_all].max()), 7),
            },
        },
        "paper": {k: {"value": v, "where": w} for k, (v, w) in PAPER.items()},
        "instances": inst_rows,
        "links": link_rows,
        "elapsed_s": round(time.time() - t0, 1),
    }
    C.assert_no_abs_paths(data, "fig04 data")
    C.write_json(OUT_JSON, data)
    np.savez_compressed(OUT_NPZ, **arrays)
    print("totals", data["totals"])
    print("written in %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
