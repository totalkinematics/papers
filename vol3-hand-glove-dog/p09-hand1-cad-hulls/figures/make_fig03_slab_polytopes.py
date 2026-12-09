"""Figure 3: the 26-direction slab polytopes of the exact outer hulls.

Computed from the committed STL meshes and the stored hull blob (cad/_collision_hulls.py)
at the render commit (geometry identical to the paper pin 764b939), with the clipping and
subtraction helpers of tests/test_clash.py. Writes figures/data/fig03_slab_polytopes.json.

(a) index_proximal P0 rendered from its stored vertices; one marker per front facet by
    normal class (6 axial, 12 edge-bevel, 8 corner-bevel), left out where it would touch the
    outline. V, F, E and the classes are checked on all 77 polytopes; facet polygon sizes are
    counted and recorded (they are not uniform; see the provenance).
(b) index_proximal STL (hidden-line plate) with the visible edges of its two Z-slab
    polytopes and the slab plane z* reconstructed from the stored support extents.
(c) the largest test-straddling triangle of index_proximal in its own plane, split at z* by
    the repository's Sutherland-Hodgman half-space clip into two pieces, each inside its own
    polytope; strip: the test-side exact subtraction (tol 0.002 mm) leaves no residual.
(d) constant-y section through the hand link: convex cell sections over the 6 x 5 X-Z grid,
    mesh section caps, and a detail of the 0.030 mm pad at the extreme palm vertex.
"""

import itertools
import json
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402
import _p09_layout as L  # noqa: E402

STEM = "plates/hand1-slabs-iso"
DATA_JSON = os.path.join(C.DATA_DIR, "fig03_slab_polytopes.json")
W, H = 6.5, 4.50
DPI = 600
LM = 0.04
GUT = 0.125
XR = 3.45             # left edge of the right column (left column is wider: (c) needs it)
YH1, YH2 = H - 0.13, 2.19
TOP0, TOP1 = 2.40, 4.28
BOT0, BOT1 = 0.06, 2.06
VIEW_DIR = (1.0, 1.0, 0.6)
PAD = 0.030
TOL = 0.002
Y0 = 8.501            # section plane of (d): 1 um above the palm's y = 8.5 face
RECT = (11.5, 10.5)   # half sizes (x, y) of the drawn slab-plane rectangle, mm

U26 = np.array([s for s in itertools.product((-1, 0, 1), repeat=3) if any(s)], dtype=float)
U26N = U26 / np.linalg.norm(U26, axis=1, keepdims=True)
L1 = np.abs(U26).sum(axis=1).astype(int)      # 1 axial, 2 edge bevel, 3 corner bevel
CLASS_NAME = {1: "axial", 2: "edge bevel", 3: "corner bevel"}


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def polytope_facets(v):
    """Facets of a stored polytope grouped by normal class, each an outward (CCW
    seen from outside) list of vertex indices; plus the largest angle between a
    hull simplex normal and its class direction and the hull itself."""
    from scipy.spatial import ConvexHull
    hull = ConvexHull(v)
    dots = hull.equations[:, :3] @ U26N.T
    cls = np.argmax(dots, axis=1)
    dev = float(np.degrees(np.arccos(np.clip(dots[np.arange(len(cls)), cls], -1.0, 1.0))).max())
    facets = []
    for c in np.unique(cls):
        idx = np.unique(hull.simplices[cls == c])
        n = U26N[c]
        P = v[idx]
        ctr = P.mean(axis=0)
        a = np.cross(n, [1.0, 0.0, 0.0] if abs(n[0]) < 0.9 else [0.0, 1.0, 0.0])
        a /= np.linalg.norm(a)
        b = np.cross(n, a)
        ang = np.arctan2((P - ctr) @ b, (P - ctr) @ a)
        facets.append((int(c), idx[np.argsort(ang)]))
    return facets, dev, hull


def facet_shape_census(hulls):
    """Combinatorics of the polytope cut by the 26 support planes of each stored vertex
    set (half-space intersection, so int32 rounding cannot split a facet): vertex degree,
    the facet types meeting at each vertex, facet polygon sizes, and every edge shared by
    two edge-bevel facets (an edge the truncated cuboctahedron does not have)."""
    from scipy.spatial import HalfspaceIntersection
    deg, vtypes, ee_len, nv = set(), {}, [], set()
    sizes = {1: {}, 2: {}, 3: {}}
    standard, other = 0, []
    for link, (parts, _, _) in hulls.items():
        for k, (v, _, _) in enumerate(parts):
            s = (v @ U26N.T).max(axis=0)
            hi = HalfspaceIntersection(np.hstack([U26N, -s[:, None]]), v.mean(axis=0))
            X = []
            for x in hi.intersections:
                if not any(np.linalg.norm(x - y) < 1e-7 for y in X):
                    X.append(x)
            X = np.array(X)
            nv.add(len(X))
            tight = np.abs(X @ U26N.T - s[None, :]) < 1e-7
            deg.update(int(d) for d in tight.sum(axis=1))
            for row in tight:
                key = "-".join(CLASS_NAME[int(t)] for t in sorted(L1[np.where(row)[0]]))
                vtypes[key] = vtypes.get(key, 0) + 1
            fs = tight.sum(axis=0)
            for c in range(26):
                d = sizes[int(L1[c])]
                d[int(fs[c])] = d.get(int(fs[c]), 0) + 1
            n_ee = 0
            for a, b in itertools.combinations(range(len(X)), 2):
                sh = np.where(tight[a] & tight[b])[0]
                if len(sh) == 2 and (L1[sh] == 2).all():
                    ee_len.append(float(np.linalg.norm(X[a] - X[b])))
                    n_ee += 1
            std = (len(X) == 48 and (fs[L1 == 1] == 8).all() and (fs[L1 == 2] == 4).all()
                   and (fs[L1 == 3] == 6).all())
            if std:
                standard += 1
            else:
                other.append({"link": link, "part": k, "edge_edge_edges": n_ee})
    return {
        "method": "scipy HalfspaceIntersection of the 26 support planes of each stored vertex set",
        "vertices_per_polytope": sorted(nv), "vertex_degrees": sorted(deg),
        "vertex_facet_types": dict(sorted(vtypes.items(), key=lambda kv: -kv[1])),
        "facet_vertex_counts": {CLASS_NAME[t]: {str(n): c for n, c in sorted(d.items())}
                                for t, d in sizes.items()},
        "truncated_cuboctahedron_type": standard, "other_type": len(other),
        "other_type_polytopes": other,
        "edge_bevel_edge_bevel_edges": len(ee_len),
        "edge_bevel_edge_bevel_length_mm": ([round(min(ee_len), 5), round(max(ee_len), 5)]
                                            if ee_len else []),
    }


def facet_centroid(v, order):
    P = v[order]
    tot, acc = 0.0, np.zeros(3)
    for i in range(1, len(P) - 1):
        a = 0.5 * np.linalg.norm(np.cross(P[i] - P[0], P[i + 1] - P[0]))
        tot += a
        acc += a * (P[0] + P[i] + P[i + 1]) / 3.0
    return acc / tot


def fan_mesh(v, facets):
    import trimesh
    faces, fcls = [], []
    for c, order in facets:
        for i in range(1, len(order) - 1):
            faces.append([order[0], order[i], order[i + 1]])
            fcls.append(c)
    return trimesh.Trimesh(v, np.array(faces), process=False), np.array(fcls)


def polytope_edges(facets, back):
    """Edges seen from `back`: (i, j, silhouette) for every edge with a front facet."""
    owner = {}
    for c, order in facets:
        for a, b in zip(order, np.roll(order, -1)):
            owner.setdefault((min(a, b), max(a, b)), []).append(c)
    out = []
    for (a, b), cs in owner.items():
        if len(cs) != 2:
            raise SystemExit("open polytope edge %r" % ((a, b),))
        front = [U26N[c] @ back > 1e-9 for c in cs]
        if any(front):
            out.append((int(a), int(b), front[0] != front[1]))
    return out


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


def plane_section(eq, o, eu, ev, big=400.0):
    """Section of the polytope {x: eq[:, :3] x + eq[:, 3] <= 0} by the plane
    o + u eu + v ev, as a convex polygon in (u, v)."""
    P = np.array([[-big, -big], [big, -big], [big, big], [-big, big]], dtype=float)
    for row in eq:
        n, d = row[:3], row[3]
        a, b, c = float(n @ eu), float(n @ ev), float(n @ o + d)
        if abs(a) < 1e-12 and abs(b) < 1e-12:
            if c > 0:
                return None
            continue
        P = clip2d(P, a, b, c)
        if P is None:
            return None
    return P


def poly_area2(P):
    return 0.5 * abs(float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])))


def poly_area3(P, n):
    s = np.zeros(3)
    for i in range(len(P)):
        s += np.cross(P[i], P[(i + 1) % len(P)])
    return 0.5 * abs(float(s @ n))


def chain_rings(segs, nd=5):
    """Closed rings from unordered segments (n, 2, k); returns (rings, open count)."""
    scale = 10.0 ** nd
    keys = [tuple(r) for r in np.round(segs.reshape(-1, segs.shape[2]) * scale).astype(np.int64).tolist()]
    adj = {}
    for i in range(len(segs)):
        p, q = keys[2 * i], keys[2 * i + 1]
        if p == q:
            continue
        adj.setdefault(p, []).append((i, q))
        adj.setdefault(q, []).append((i, p))
    used = set()
    rings, n_open = [], 0
    for i in range(len(segs)):
        p, q = keys[2 * i], keys[2 * i + 1]
        if i in used or p == q:
            continue
        used.add(i)
        ring, cur = [p, q], q
        while cur != p:
            nxt = [(j, r) for j, r in adj[cur] if j not in used]
            if not nxt:
                break
            j, r = nxt[0]
            used.add(j)
            ring.append(r)
            cur = r
        if cur == p:
            rings.append(np.array(ring[:-1], dtype=float) / scale)
        else:
            n_open += 1
    return rings, n_open


def orient_rings(rings):
    """Outer rings CCW and holes CW by nesting depth (even-odd)."""
    from matplotlib.path import Path
    paths = [Path(r) for r in rings]
    out = []
    for i, r in enumerate(rings):
        depth = sum(1 for j, p in enumerate(paths) if j != i and p.contains_point(r[0]))
        out.append(L.closed_ring(r, ccw=(depth % 2 == 0)))
    return out


def subtract_stages(tri, eqs, tc, tol=TOL):
    """The loop of tests/test_clash.py::_exact_triangle_uncovered_max with the
    residual recorded after each polytope (uses the repository's clip helper)."""
    rem = [tri]
    stages = [list(rem)]
    for eq in eqs:
        A, b = eq[:, :3], eq[:, 3] - tol
        nxt = []
        for poly in rem:
            vals = poly @ A.T + b
            if vals.max() <= 1e-11:
                continue
            if (vals.min(axis=0) > 1e-11).any():
                nxt.append(poly)
                continue
            cur = poly
            for hi in range(len(b)):
                cv = cur @ A[hi] + b[hi]
                if cv.max() <= 1e-11:
                    continue
                if cv.min() >= -1e-11:
                    nxt.append(cur)
                    cur = None
                    break
                out_p = tc._clip_poly_halfspace(cur, A[hi], b[hi], keep_le=False)
                if out_p is not None:
                    nxt.append(out_p)
                cur = tc._clip_poly_halfspace(cur, A[hi], b[hi], keep_le=True)
                if cur is None:
                    break
        rem = nxt
        stages.append(list(rem))
        if not rem:
            break
    return stages


# ---------------------------------------------------------------------------
# Computation
# ---------------------------------------------------------------------------
def compute():
    root = C.import_repo()
    import trimesh
    from scipy.spatial import ConvexHull
    from cad import _collision_hulls as CH
    from cad import kinematics as K
    import tests.test_clash as tc

    hulls = CH.load_hulls()

    # --- facet census over every stored polytope
    census = {"links": len(hulls), "polytopes": 0, "V": set(), "F": set(), "E": set(),
              "facet_sizes": {1: set(), 2: set(), 3: set()}, "class_counts": set(), "max_dev_deg": 0.0}
    for link, (parts, _, _) in hulls.items():
        for v, _, _ in parts:
            facets, dev, hull = polytope_facets(v)
            census["polytopes"] += 1
            census["V"].add(len(np.unique(hull.simplices)))
            census["F"].add(len(facets))
            census["E"].add(sum(len(o) for _, o in facets) // 2)
            for c, o in facets:
                census["facet_sizes"][int(L1[c])].add(len(o))
            census["class_counts"].add(tuple(sum(1 for c, _ in facets if L1[c] == k) for k in (1, 2, 3)))
            census["max_dev_deg"] = max(census["max_dev_deg"], dev)
    census_out = {
        "links": census["links"], "polytopes": census["polytopes"],
        "V": sorted(census["V"]), "F": sorted(census["F"]), "E": sorted(census["E"]),
        "facets_per_class": [list(t) for t in sorted(census["class_counts"])],
        "max_simplex_normal_deviation_deg": round(census["max_dev_deg"], 4),
        "facet_vertex_counts_stored_hull": {CLASS_NAME[k]: sorted(s) for k, s in census["facet_sizes"].items()},
    }
    ok = (census_out["polytopes"] == 77 and census_out["V"] == [48] and census_out["F"] == [26]
          and census_out["E"] == [72] and census_out["facets_per_class"] == [[6, 12, 8]])
    if not ok:
        raise SystemExit("V/F/E census differs from Theorem 1: %r" % census_out)
    census_out["facet_shapes"] = facet_shape_census(hulls)

    # --- index_proximal: mesh as the test fixture loads it (processed), polytopes, slab plane
    ip = [i for i in K.INSTANCES if i.link == "index_proximal"]
    assert len(ip) == 1
    ip = ip[0]
    stl_ip = "stl/" + ip.stl
    m = trimesh.load(os.path.join(root, stl_ip), force="mesh")
    V = trimesh.transform_points(m.vertices, ip.local)
    F = np.asarray(m.faces)
    parts = [p[0] for p in hulls["index_proximal"][0]]
    assert len(parts) == 2
    eqs = [ConvexHull(p).equations for p in parts]
    z_top0, z_bot1 = float(parts[0][:, 2].max()), float(parts[1][:, 2].min())
    zs = round((z_top0 + z_bot1) / 2.0, 6)
    ez = np.array([0.0, 0.0, 1.0])

    v_sd = np.stack([(V @ e[:, :3].T + e[:, 3]).max(axis=1) for e in eqs])
    t_sd = np.maximum(np.maximum(v_sd[:, F[:, 0]], v_sd[:, F[:, 1]]), v_sd[:, F[:, 2]])
    strad = np.where(t_sd.min(axis=0) > TOL)[0]
    zt = V[F][:, :, 2]
    zstrad = np.where((zt.min(axis=1) < zs) & (zt.max(axis=1) > zs))[0]

    # slab supports reproduced from the SH-clipped mesh pieces (+ pad), per direction
    tris = V[F]
    below, above = zt.max(axis=1) <= zs, zt.min(axis=1) >= zs
    lo_pts, hi_pts = [tris[below].reshape(-1, 3)], [tris[above].reshape(-1, 3)]
    for t in tris[~below & ~above]:
        a = tc._clip_poly_halfspace(t, ez, -zs, True)
        b = tc._clip_poly_halfspace(t, ez, -zs, False)
        if a is not None:
            lo_pts.append(a)
        if b is not None:
            hi_pts.append(b)
    sup_check = []
    for pts, poly in ((np.vstack(lo_pts), parts[0]), (np.vstack(hi_pts), parts[1])):
        d = (poly @ U26N.T).max(axis=0) - ((pts @ U26N.T).max(axis=0) + PAD)
        sup_check.append(float(np.abs(d).max()))

    areas = m.area_faces
    fi = int(strad[np.argmax(areas[strad])])
    T = V[F[fi]].astype(float)
    mu = trimesh.load(os.path.join(root, stl_ip), process=False)
    Tu = np.sort(np.round(mu.vertices[mu.faces], 6).reshape(-1, 9), axis=1)
    key = np.sort(np.round(T, 6).reshape(9))
    fu = np.where(np.all(np.abs(Tu - key) < 1e-6, axis=1))[0]
    n = m.face_normals[fi].astype(float)

    cand = [k for k in range(len(eqs)) if v_sd[k, F[fi]].min() <= TOL]
    rest = [k for k in range(len(eqs)) if k not in cand]
    ordered = [eqs[k] for k in cand + rest]
    repo_result = float(tc._exact_triangle_uncovered_max(T, ordered, tol=TOL))
    stages = subtract_stages(T, ordered, tc)
    if repo_result != -1.0 or stages[-1]:
        raise SystemExit("triangle %d is not covered: %r" % (fi, repo_result))
    stage_areas = [sum(poly_area3(p, n) for p in s) for s in stages]

    lower = tc._clip_poly_halfspace(T, ez, -zs, True)
    upper = tc._clip_poly_halfspace(T, ez, -zs, False)
    depth = [float((lower @ eqs[0][:, :3].T + eqs[0][:, 3]).max()),
             float((upper @ eqs[1][:, :3].T + eqs[1][:, 3]).max())]
    if max(depth) > TOL:
        raise SystemExit("a piece leaves its polytope: %r" % depth)

    ev = ez - (ez @ n) * n
    ev /= np.linalg.norm(ev)
    eu = np.cross(ev, n)
    o = T.mean(axis=0)

    def uv(P):
        P = np.atleast_2d(P)
        return np.column_stack([(P - o) @ eu, (P - o) @ ev])

    secs = [plane_section(e, o, eu, ev) for e in eqs]
    vscale = math.sqrt(1.0 - n[2] ** 2)   # dz per unit v inside the plane

    # --- hand link section at y = Y0
    hand = [i for i in K.INSTANCES if i.link == "hand"]
    cells = [p[0] for p in hulls["hand"][0]]
    ceqs = [ConvexHull(c).equations for c in cells]
    allv, caps, cap_meta = [], {}, []
    meshes_hand = {}
    for inst in hand:
        mh = trimesh.load(os.path.join(root, "stl", inst.stl), force="mesh")
        Vh = trimesh.transform_points(mh.vertices, inst.local)
        allv.append(Vh)
        meshes_hand[inst.name] = (inst, Vh)
        th = trimesh.Trimesh(Vh, mh.faces, process=False)
        segs = trimesh.intersections.mesh_plane(th, [0.0, 1.0, 0.0], [0.0, Y0, 0.0])
        rings, n_open = (chain_rings(np.asarray(segs)[:, :, [0, 2]]) if len(segs) else ([], 0))
        if n_open:
            raise SystemExit("%s: %d open section chains" % (inst.name, n_open))
        if rings:
            caps[inst.name] = orient_rings(rings)
        cap_meta.append({"instance": inst.name, "stl": "stl/" + inst.stl, "faces": int(len(mh.faces)),
                         "identity_transform": bool(np.allclose(inst.local, np.eye(4))),
                         "section_rings": len(rings), "section_segments": int(len(segs))})
    allv = np.vstack(allv)
    xmin, xmax = float(allv[:, 0].min()), float(allv[:, 0].max())
    zmin, zmax = float(allv[:, 2].min()), float(allv[:, 2].max())
    xl = np.linspace(xmin, xmax, 7)
    zl = np.linspace(zmin, zmax, 6)
    cell_secs, cell_box = [], []
    for c, e in zip(cells, ceqs):
        sec = plane_section(e, np.array([0.0, Y0, 0.0]), np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]))
        cell_secs.append(sec)
        lo, hi = c.min(axis=0), c.max(axis=0)
        col = int(np.clip(np.floor(((lo[0] + hi[0]) / 2 - xmin) / (xl[1] - xl[0])), 0, 5))
        row = int(np.clip(np.floor(((lo[2] + hi[2]) / 2 - zmin) / (zl[1] - zl[0])), 0, 4))
        inside = (lo[0] >= xl[col] - PAD - 1e-3 and hi[0] <= xl[col + 1] + PAD + 1e-3
                  and lo[2] >= zl[row] - PAD - 1e-3 and hi[2] <= zl[row + 1] + PAD + 1e-3)
        if not inside:
            raise SystemExit("cell outside its grid box: %r %r" % (lo, hi))
        cell_box.append((col, row))
    if len(set(cell_box)) != len(cells):
        raise SystemExit("two cells share a grid box")

    palm_name = [k for k, (inst, _) in meshes_hand.items() if inst.stl.endswith("palm/palm.stl")][0]
    Vp = meshes_hand[palm_name][1]
    sel = (np.abs(Vp[:, 0] - xmax) < 1e-6) & (np.abs(Vp[:, 1] - 8.5) < 1e-6)
    vstar = Vp[sel][np.argmax(Vp[sel][:, 2])]
    sds = np.array([(e[:, :3] @ vstar + e[:, 3]).max() for e in ceqs])
    kstar = int(np.argmin(sds))
    pad_facet_x = float(cells[kstar][:, 0].max())

    data = {
        "schema": "p09-fig03/1",
        "commit": C.RENDER_COMMIT,
        "census": census_out,
        "index_proximal": {
            "stl": stl_ip, "faces": int(len(F)), "vertices": int(len(V)),
            "load": "trimesh.load(path, force='mesh') as the tests/test_clash.py fixture (processed)",
            "polytope_z": [[round(float(p[:, 2].min()), 3), round(float(p[:, 2].max()), 3)] for p in parts],
            "slab_plane_z_mm": zs, "pads_mm": [round(z_top0 - zs, 6), round(zs - z_bot1, 6)],
            "support_check_max_abs_mm": [round(s, 6) for s in sup_check],
            "test_straddling_faces": int(len(strad)), "z_straddling_faces": int(len(zstrad)),
            "test_straddling_equals_z_straddling": bool(set(strad.tolist()) == set(zstrad.tolist())),
        },
        "triangle": {
            "face_index_processed": fi, "face_index_unprocessed": [int(x) for x in fu],
            "vertices_mm": np.round(T, 6).tolist(), "normal": np.round(n, 6).tolist(),
            "area_mm2": round(float(areas[fi]), 4), "chosen_as": "largest-area test-straddling face",
            "candidate_order": cand + rest, "repo_exact_triangle_uncovered_max": repo_result,
            "pieces": {"lower_in_P0": np.round(lower, 6).tolist(), "upper_in_P1": np.round(upper, 6).tolist()},
            "piece_depth_mm": [round(d, 6) for d in depth],
            "piece_areas_mm2": [round(poly_area3(lower, n), 4), round(poly_area3(upper, n), 4)],
            "residual_pieces_after_each_polytope": [len(s) for s in stages],
            "residual_area_after_each_polytope_mm2": [round(a, 4) for a in stage_areas],
            "plane_frame": {"origin": np.round(o, 6).tolist(), "e_u": np.round(eu, 6).tolist(),
                            "e_v": np.round(ev, 6).tolist()},
        },
        "hand_section": {
            "y_mm": Y0, "instances": cap_meta, "cells": len(cells),
            "grid_x_mm": [round(float(x), 6) for x in xl], "grid_z_mm": [round(float(z), 6) for z in zl],
            "grid_pitch_mm": [round(float(xl[1] - xl[0]), 6), round(float(zl[1] - zl[0]), 6)],
            "empty_boxes": sorted(set(itertools.product(range(6), range(5))) - set(cell_box)),
            "cells_cut": int(sum(s is not None for s in cell_secs)),
            "pad": {"vertex_mm": np.round(vstar, 6).tolist(), "instance": palm_name, "cell": kstar,
                    "facet_x_mm": round(pad_facet_x, 6), "vertex_depth_mm": round(float(sds[kstar]), 6),
                    "gap_mm": round(pad_facet_x - float(vstar[0]), 6)},
        },
    }
    geo = {"V": V, "F": F, "parts": parts, "eqs": eqs, "T": T, "lower": lower, "upper": upper,
           "stages": stages, "uv": uv, "secs": secs, "vscale": vscale, "o": o, "zs": zs, "eu": eu, "ev": ev,
           "cells": cells, "cell_secs": cell_secs, "caps": caps, "xl": xl, "zl": zl, "vstar": vstar,
           "kstar": kstar, "cell_box": cell_box, "palm": palm_name, "hand": hand, "ip": ip}
    return data, geo


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def visible_runs(r, p0, p1, eps=0.05, step_px=0.4):
    """Stretches of the 3D segment p0-p1 not hidden by the render's z-buffer (output px)."""
    q0, q1 = r.frame.project(p0), r.frame.project(p1)
    n = int(np.ceil(np.hypot(*(q1 - q0)) / step_px)) + 2
    t = np.linspace(0.0, 1.0, n)
    P = p0[None, :] + t[:, None] * (p1 - p0)[None, :]
    q = r.frame.project(P)
    d = r.frame.depth(P).ravel()
    ix = np.floor(q[:, 0] * r.ss).astype(int)
    iy = np.floor(q[:, 1] * r.ss).astype(int)
    hz, wz = r.zbuf.shape
    inb = (ix >= 0) & (ix < wz) & (iy >= 0) & (iy < hz)
    zb = np.full(n, -np.inf, dtype=float)
    zb[inb] = r.zbuf[iy[inb], ix[inb]]
    vis = (~np.isfinite(zb)) | (d >= zb - eps)
    runs, start = [], None
    for k in range(n + 1):
        if k < n and vis[k]:
            start = k if start is None else start
        elif start is not None:
            if k - 1 > start:
                runs.append(q[start:k])
            start = None
    return runs


def main():
    tk = C.setup_style()
    pal = tk.TK_PALETTE
    data, g = compute()
    C.write_json(DATA_JSON, data)
    import trimesh
    import _p09_render as R
    from matplotlib.patches import PathPatch, Polygon, Rectangle

    fig = C.manual_figure(W, H)
    A = L.Annot(fig, W, H)
    view = R.view_from(VIEW_DIR)
    back = view[2]
    tri = data["triangle"]
    hs = data["hand_section"]
    neutral = C.ramp("neutral")
    checks = []

    # ------------------------------------------------------------------ (a) P0 with facet classes
    AW = 1.45
    AX0 = LM + 0.10
    axA = C.axes_at_px(fig, AX0, TOP0, AW, TOP1 - TOP0, DPI)
    facets0, _, _ = polytope_facets(g["parts"][0])
    pm, pcls = fan_mesh(g["parts"][0], facets0)
    table = np.array([R.hex_rgb(h) for h in neutral])
    lit = np.clip((U26N[pcls] @ view.T) @ R.LIGHT, 0.0, 1.0)
    tone = np.minimum(((1.0 - lit) * R.TONES).astype(int), R.TONES - 1)
    itA = R.Item(pm, np.eye(4), face_rgb=table[tone], name="index_proximal P0")
    frA = R.fit_frame([itA], view, *axA._p09_px, fill=0.80)
    rA = R.render([itA], frA)
    R.draw(axA, rA)
    MARK = {1: ("o", 3.6), 2: ("s", 3.1), 3: ("^", 3.9)}
    shown = {1: 0, 2: 0, 3: 0}
    hidden_near_outline = 0
    from scipy.spatial import ConvexHull
    qA = frA.project(g["parts"][0])
    hvA = qA[ConvexHull(qA).vertices]
    for c, order in facets0:
        if U26N[c] @ back < 0.15:
            continue
        q = frA.project(facet_centroid(g["parts"][0], order))
        mk, ms = MARK[int(L1[c])]
        # a marker must clear the outline by its half size + 0.6 pt, or it is left out
        if outline_clearance(q, hvA) < (ms / 2.0 + 0.6) * DPI / 72.0:
            hidden_near_outline += 1
            continue
        axA.plot([q[0]], [q[1]], linestyle="none", marker=mk, ms=ms, mfc="white", mec=tk.INK, mew=0.6, zorder=8)
        shown[int(L1[c])] += 1
    if min(shown.values()) < 1:
        raise SystemExit("(a) a normal class has no marker: %r" % shown)
    # axis triad (directions of this view; same view in (b))
    tri_o = np.array([LM + 0.27, TOP0 + 0.13])
    arms = {k: np.array([view[0] @ e, view[1] @ e]) for k, e in
            (("x", np.array([1.0, 0, 0])), ("y", np.array([0, 1.0, 0])), ("z", np.array([0, 0, 1.0])))}
    s_arm = 0.25 / max(np.hypot(*a) for a in arms.values())
    for k, colname in (("x", "vermilion"), ("y", "green"), ("z", "cobalt")):
        e = tri_o + s_arm * arms[k]
        A.ax.plot([tri_o[0], e[0]], [tri_o[1], e[1]], color=pal[colname], lw=0.9, linestyle="-",
                  solid_capstyle="butt", zorder=6)
        u = arms[k] / np.hypot(*arms[k])
        A.text(e[0] + 0.045 * u[0], e[1] + 0.045 * u[1], k, fontstyle="italic", ha="center", va="center")
    # key
    kx = AX0 + AW + 0.08
    rows = [("o", "6 axial normals"), ("s", "12 edge-bevel normals"), ("^", "8 corner-bevel normals")]
    ky = TOP1 - 0.30
    for mk, s in rows:
        ms = {"o": 3.6, "s": 3.1, "^": 3.9}[mk]
        A.ax.plot([kx + 0.03], [ky], linestyle="none", marker=mk, ms=ms, mfc="white", mec=tk.INK, mew=0.6,
                  zorder=8)
        A.text(kx + 0.10, ky, s, ha="left", va="center")
        ky -= 0.15
    ky -= 0.06
    for s in ("F = 26 facets, E = 72 edges", "V = 48 = 2F \u2212 4 (simple)",
              "pad 0.030 mm on every facet", "all 77 simple (51 canonical,", "26 edge-flipped)"):
        A.text(kx, ky, s, color=tk.SLATEDEEP if (s.startswith("all 77") or s.startswith("26 edge")) else tk.INK,
               ha="left", va="center")
        ky -= 0.145

    # ------------------------------------------------------------------ (b) mesh and slab polytopes
    BW = 1.12
    axB = C.axes_at_px(fig, XR, TOP0, BW, TOP1 - TOP0, DPI)
    mesh_ip = trimesh.Trimesh(g["V"], g["F"], process=False)
    itB = R.Item(mesh_ip, np.eye(4), ramps=(neutral,), name="index_proximal", pixel_normals=True)
    zs = g["zs"]
    rect = np.array([[sx * RECT[0], sy * RECT[1], zs] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    frB = R.fit_frame([itB], view, *axB._p09_px, fill=0.90, points=np.vstack(g["parts"] + [rect]))
    rB = R.render([itB], frB)
    R.draw(axB, rB)
    poly_style = [(pal["cobalt"], "-"), (pal["green"], (0, tuple(tk.TK_DASHES["green"])))]
    sil_pts = []
    for (col, ls), v in zip(poly_style, g["parts"]):
        fac, _, _ = polytope_facets(v)
        pts_sil = []
        for i, j, sil in polytope_edges(fac, back):
            q = frB.project(v[[i, j]])
            axB.plot(q[:, 0], q[:, 1], color=col, lw=1.0 if sil else 0.55, linestyle=ls,
                     solid_capstyle="round", dash_capstyle="butt", zorder=7)
            if sil:
                pts_sil.append(q)
        sil_pts.append(pts_sil)
    dash_plane = (0, (3.0, 2.0))
    for k in range(4):
        for run in visible_runs(rB, rect[k], rect[(k + 1) % 4]):
            axB.plot(run[:, 0], run[:, 1], color=tk.SLATEDEEP, lw=0.5, linestyle=dash_plane, zorder=6)
    segs = trimesh.intersections.mesh_plane(mesh_ip, [0.0, 0.0, 1.0], [0.0, 0.0, zs])
    rings3, _ = chain_rings(np.asarray(segs))
    for ring in rings3:
        ring = np.vstack([ring, ring[:1]])
        q = frB.project(ring)
        d = frB.depth(ring).ravel()
        ix = np.clip(np.floor(q[:, 0] * rB.ss).astype(int), 0, rB.zbuf.shape[1] - 1)
        iy = np.clip(np.floor(q[:, 1] * rB.ss).astype(int), 0, rB.zbuf.shape[0] - 1)
        vis = d >= rB.zbuf[iy, ix] - 0.08
        start = None
        for k in range(len(q) + 1):
            if k < len(q) and vis[k]:
                start = k if start is None else start
            elif start is not None:
                if k - 1 > start:
                    axB.plot(q[start:k, 0], q[start:k, 1], color=tk.SLATEDEEP, lw=0.5, linestyle=dash_plane,
                             zorder=6)
                start = None

    def b_in(q):
        x0p, y0p = round(XR * DPI), round(TOP0 * DPI)
        return np.array([(x0p + q[0]) / DPI, (y0p + axB._p09_px[1] - q[1]) / DPI])

    # anchors: right-most silhouette point of each polytope in its own z band, and the plane corner
    def right_point(polys, ylo, yhi):
        best = None
        for q in polys:
            for t in np.linspace(0.0, 1.0, 25):
                p = q[0] + t * (q[1] - q[0])
                if ylo <= p[1] <= yhi and (best is None or p[0] > best[0]):
                    best = p
        return best

    pz1 = frB.project(np.array([0.0, 0.0, 40.0]))[1]
    pz0 = frB.project(np.array([0.0, 0.0, 6.0]))[1]
    anc_p1 = b_in(right_point(sil_pts[1], pz1 - 30, pz1 + 30))
    anc_p0 = b_in(right_point(sil_pts[0], pz0 - 30, pz0 + 30))
    qr = frB.project(rect)
    anc_pl = b_in(qr[np.argmax(qr[:, 0])])
    xlab = XR + BW + 0.10
    A.dogleg("$P_1$ upper slab polytope", anc_p1, (xlab, anc_p1[1]))
    A.dogleg("inferred slab plane z = %.3f mm" % zs, anc_pl, (xlab, anc_pl[1]))
    A.dogleg("$P_0$ lower slab polytope", anc_p0, (xlab, anc_p0[1]))
    checks += L.leader_over_render(rB, (round(XR * DPI), round(TOP0 * DPI) + axB._p09_px[1]), A.leaders, DPI)

    # ------------------------------------------------------------------ (c) triangle in its plane
    uv = g["uv"]
    secs = g["secs"]
    Tuv = uv(g["T"])
    allp = np.vstack([secs[0], secs[1], Tuv])
    v_lo = float(secs[0][:, 1].min()) - 0.6
    v_hi = float(secs[1][:, 1].max()) + 0.6
    depth_floor = math.floor(-max(tri["piece_depth_mm"]) * 1e4) / 1e4
    lab_c = ["slab plane", "z = %.3f mm" % zs, "$P_1$ section", "$P_0$ section",
             "depth \u2265 %.4f mm" % depth_floor]
    key_c = ["upper piece, in $P_1$", "lower piece, in $P_0$"]
    sw = 0.09
    labw = max([A.size(s)[0] for s in lab_c] + [sw + 0.05 + A.size(s)[0] for s in key_c])
    SM = 0.0145                                   # in/mm of the subtraction minis
    tlo, thi = Tuv.min(axis=0), Tuv.max(axis=0)
    st = tri["residual_area_after_each_polytope_mm2"]
    labels = [("T", "%.2f mm\u00b2" % st[0]), ("$T - P_0$", "%.2f mm\u00b2" % st[1]),
              ("$T - P_0 - P_1$", "0 mm\u00b2, empty")]
    strip_w = max(A.size("half-space subtraction")[0], A.size("test guard, tol 0.002 mm")[0],
                  (thi[0] - tlo[0]) * SM + 0.10 + max(A.size(s)[0] for pair in labels for s in pair))
    U_SPAN = 20.5          # mm of in-plane window; the slab-plane trace spans all of it
    cw_max = (XR - GUT) - strip_w - 0.15 - labw - 0.10 - LM
    SCc = min((BOT1 - BOT0) / (v_hi - v_lo), cw_max / U_SPAN)
    CW, CHc = U_SPAN * SCc, (v_hi - v_lo) * SCc
    uc = 0.5 * (float(allp[:, 0].min()) + float(allp[:, 0].max()))
    u0, u1 = uc - U_SPAN / 2.0, uc + U_SPAN / 2.0
    if u0 > float(allp[:, 0].min()) - 0.5 or u1 < float(allp[:, 0].max()) + 0.5:
        raise SystemExit("(c) window too narrow")
    yc0 = BOT1 - CHc
    axC = fig.add_axes([LM / W, yc0 / H, CW / W, CHc / H])
    axC.set_xlim(u0, u1)
    axC.set_ylim(v_lo, v_hi)
    axC.set_axis_off()
    tint0, tint1 = C.chain_ramp("index")[0], C.chain_ramp("middle")[0]
    axC.add_patch(Polygon(uv(g["lower"]), closed=True, facecolor=tint0, edgecolor="none", zorder=2))
    axC.add_patch(Polygon(uv(g["upper"]), closed=True, facecolor=tint1, edgecolor="none", zorder=2))
    axC.add_patch(Polygon(secs[0], closed=True, fill=False, edgecolor=pal["cobalt"], lw=1.2, linestyle="-",
                          joinstyle="miter", zorder=4))
    axC.add_patch(Polygon(secs[1], closed=True, fill=False, edgecolor=pal["green"], lw=1.2,
                          linestyle=(0, tuple(tk.TK_DASHES["green"])), zorder=4))
    axC.add_patch(Polygon(Tuv, closed=True, fill=False, edgecolor=tk.INK, lw=0.9, joinstyle="miter",
                          zorder=5))
    vstar = (zs - g["o"][2]) / g["vscale"]
    axC.plot([u0, u1], [vstar, vstar], color=tk.SLATEDEEP, lw=0.5, linestyle=dash_plane, zorder=3)
    xc_lab = LM + CW + 0.10
    pl_r = A.to_in(axC, (u1, vstar))
    A.polyline([pl_r, (xc_lab - L.GAP_LABEL, pl_r[1])], lw=0.5, linestyle=dash_plane)
    A.text(xc_lab, pl_r[1] + 0.065, "slab plane", ha="left", va="center")
    A.text(xc_lab, pl_r[1] - 0.065, "z = %.3f mm" % zs, ha="left", va="center")

    def right_crossing(poly, vv):
        r_ = np.asarray(poly, dtype=float)
        us = []
        for (ua, va), (ub, vb) in zip(r_, np.roll(r_, -1, axis=0)):
            if (va - vv) * (vb - vv) <= 0 and va != vb:
                us.append(ua + (vv - va) / (vb - va) * (ub - ua))
        return max(us)

    v_p1 = (40.0 - g["o"][2]) / g["vscale"]
    v_p0 = (8.0 - g["o"][2]) / g["vscale"]
    a1 = A.to_in(axC, (right_crossing(secs[1], v_p1), v_p1))
    a0 = A.to_in(axC, (right_crossing(secs[0], v_p0), v_p0))
    A.dogleg("$P_1$ section", a1, (xc_lab, a1[1]))
    A.dogleg("$P_0$ section", a0, (xc_lab, a0[1]))
    yk = a1[1] - 0.26
    for tint, s in ((tint1, key_c[0]), (tint0, key_c[1])):
        A.ax.add_patch(Rectangle((xc_lab, yk - sw / 2), sw, sw, facecolor=tint, edgecolor=tk.INK, lw=0.5,
                                 zorder=6))
        A.text(xc_lab + sw + 0.05, yk, s, ha="left", va="center")
        yk -= 0.16
    A.text(xc_lab, yk, lab_c[4], color=tk.SLATEDEEP, ha="left", va="center")
    sb_c = 5.0
    if not 0.15 <= sb_c * SCc / CW <= 0.25:
        raise SystemExit("(c) scale bar is %.0f%% of the plate width" % (100 * sb_c * SCc / CW))
    A.scalebar(xc_lab, xc_lab + sb_c * SCc, BOT0 + 0.05, "%.0f mm" % sb_c)

    # strip: test-side exact subtraction
    XS = xc_lab + labw + 0.15
    if XS + strip_w > XR - GUT + 1e-9:
        raise SystemExit("(c) strip overruns the gutter")
    A.text(XS, BOT1 - 0.02, "half-space subtraction", ha="left", va="top")
    A.text(XS, BOT1 - 0.17, "test guard, tol 0.002 mm", color=tk.SLATEDEEP, ha="left", va="top")
    mini_h = (thi[1] - tlo[1]) * SM
    ytop = BOT1 - 0.42
    gap_y = (ytop - BOT0 - 3 * mini_h) / 2.0
    resid_fill = "#" + tk.TK_PLATE_TONES["neutral"][2]
    if tri["candidate_order"][:2] != [0, 1]:
        raise SystemExit("the test subtracts P1 before P0: %r" % tri["candidate_order"])
    eq0g = np.array(g["eqs"][0], dtype=float)
    eq0g[:, 3] -= TOL                              # P0 grown by tol, as the test helper does
    S0g = L.closed_ring(plane_section(eq0g, g["o"], g["eu"], g["ev"]), ccw=True)
    Tccw = L.closed_ring(Tuv, ccw=True)
    resid_edges = difference_boundary(Tccw, S0g)
    for k in range(3):
        y_top = ytop - k * (mini_h + gap_y)

        def m_in(P, y_top=y_top):
            P = np.atleast_2d(P)
            return np.column_stack([XS + (P[:, 0] - tlo[0]) * SM, y_top - (thi[1] - P[:, 1]) * SM])

        if k == 0:
            A.ax.add_patch(Polygon(m_in(Tuv), closed=True, facecolor=resid_fill, edgecolor=tk.INK, lw=0.6,
                                   joinstyle="miter", zorder=5))
        else:
            A.ax.add_patch(Polygon(m_in(Tuv), closed=True, fill=False, edgecolor=tk.SLATE, lw=0.4,
                                   linestyle=(0, (1.6, 1.2)), zorder=5))
            # residual pieces filled without seams; ink only on the boundary of T minus grown P0
            for p in g["stages"][k]:
                A.ax.add_patch(Polygon(m_in(uv(p)), closed=True, facecolor=resid_fill, edgecolor=resid_fill,
                                       lw=0.3, joinstyle="miter", zorder=6))
            if k == 1:
                for a_, b_ in resid_edges:
                    seg = m_in(np.array([a_, b_]))
                    A.ax.plot(seg[:, 0], seg[:, 1], color=tk.INK, lw=0.6, linestyle="-", solid_capstyle="round",
                              zorder=7)
        xm = XS + (thi[0] - tlo[0]) * SM + 0.10
        ym = y_top - mini_h / 2.0
        A.text(xm, ym + 0.065, labels[k][0], ha="left", va="center")
        A.text(xm, ym - 0.065, labels[k][1], color=tk.SLATEDEEP, ha="left", va="center")

    # ------------------------------------------------------------------ (d) hand section
    xl, zl = g["xl"], g["zl"]
    xw0, xw1 = float(xl[0]) - 3.0, float(xl[-1]) + 3.0
    zw0, zw1 = float(zl[0]) - 2.5, float(zl[-1]) + 2.5
    SCd = (BOT1 - BOT0) / (zw1 - zw0)
    DW = (xw1 - xw0) * SCd
    axD = fig.add_axes([XR / W, BOT0 / H, DW / W, (BOT1 - BOT0) / H])
    axD.set_xlim(xw0, xw1)
    axD.set_ylim(zw0, zw1)
    axD.set_axis_off()
    ghost = "#" + tk.TK_PLATE_TONES["ghost"][2]
    cap = "#" + tk.TK_PLATE_TONES["cap"][0]
    kstar = hs["pad"]["cell"]

    def draw_section(ax, lw_cap, lw_cell, hi=None):
        for sec in g["cell_secs"]:
            if sec is not None:
                ax.add_patch(Polygon(sec, closed=True, facecolor=ghost, edgecolor="none", zorder=1))
        for rings in g["caps"].values():
            ax.add_patch(PathPatch(L.rings_path(rings), facecolor=cap, edgecolor="none", zorder=2))
        for sec in g["cell_secs"]:
            if sec is not None:
                ax.add_patch(Polygon(sec, closed=True, fill=False, edgecolor=tk.SLATE, lw=lw_cell,
                                     joinstyle="miter", zorder=3))
        for rings in g["caps"].values():
            ax.add_patch(PathPatch(L.rings_path(rings), fill=False, edgecolor=tk.INK, lw=lw_cap,
                                   joinstyle="miter", zorder=4))
        if hi is not None:
            ax.add_patch(Polygon(g["cell_secs"][hi], closed=True, fill=False, edgecolor=pal["cobalt"], lw=0.9,
                                 joinstyle="miter", zorder=5))

    draw_section(axD, 0.6, 0.45)
    gkw = dict(color=tk.SLATE, lw=0.4, linestyle=(0, (2.0, 2.0)), zorder=0.5)
    for x in xl:
        axD.plot([x, x], [zl[0] - 1.5, zl[-1] + 1.5], **gkw)
    for z in zl:
        axD.plot([xl[0] - 1.5, xl[-1] + 1.5], [z, z], **gkw)
    vs = g["vstar"]
    loc = A.to_in(axD, (vs[0], vs[2]))
    R_LOC = 0.045
    A.ax.add_patch(plt_circle(loc, R_LOC, tk))

    # detail: the pad at the extreme palm vertex
    IW, IH = 1.30, 0.90
    SCi = 6.0                                     # in/mm; the 50 um bar is 23% of the detail width
    xi0 = XR + DW + 0.15
    yi0 = min(loc[1] - IH / 2.0, BOT1 - IH)
    axI = fig.add_axes([xi0 / W, yi0 / H, IW / W, IH / H])
    xa0 = float(vs[0]) - 0.090
    axI.set_xlim(xa0, xa0 + IW / SCi)
    zc = float(vs[2]) - (loc[1] - yi0 - IH / 2.0) / SCi   # vertex level with the locator
    axI.set_ylim(zc - IH / SCi / 2.0, zc + IH / SCi / 2.0)
    axI.set_axis_off()
    draw_section(axI, 0.9, 0.45, hi=kstar)
    axI.plot([vs[0]], [vs[2]], linestyle="none", marker="o", ms=tk.LINE_WIDTHS_PT["dot"] * 1.6, mew=0.0,
             color=tk.INK, zorder=6)
    fx = hs["pad"]["facet_x_mm"]
    zd = float(vs[2]) - 0.25 * IH / SCi
    tick = 1.5 / 72.0 / SCi
    axI.plot([vs[0], fx], [zd, zd], color=tk.INK, lw=0.6, linestyle="-", solid_capstyle="butt", zorder=6)
    for xe in (vs[0], fx):
        axI.plot([xe, xe], [zd - tick, zd + tick], color=tk.INK, lw=0.6, linestyle="-",
                 solid_capstyle="butt", zorder=6)
    A.ax.add_patch(Rectangle((xi0, yi0), IW, IH, fill=False, edgecolor=tk.SLATE, lw=0.4, zorder=7))
    A.polyline([(loc[0] + R_LOC, loc[1]), (xi0, loc[1])], lw=0.4)
    dim_r = A.to_in(axI, (fx, zd))
    A.text(dim_r[0] + 0.04, dim_r[1], "%.3f mm" % hs["pad"]["gap_mm"], ha="left", va="center")
    sb_i = 0.050
    if not 0.15 <= sb_i * SCi / IW <= 0.25:
        raise SystemExit("(d) detail scale bar is %.0f%% of its width" % (100 * sb_i * SCi / IW))
    sb_x1 = xi0 + IW - 0.06
    A.scalebar(sb_x1 - sb_i * SCi, sb_x1, yi0 + 0.07, "50 \u00b5m")
    A.text(xi0, yi0 - 0.08, "palm vertex x = %.3f mm" % vs[0], ha="left", va="center")
    A.text(xi0, yi0 - 0.22, "cell facet x = %.3f mm" % fx, ha="left", va="center")
    # key
    yk = 0.70
    A.ax.add_patch(Rectangle((xi0, yk - sw / 2), sw, sw, facecolor=cap, edgecolor=tk.INK, lw=0.6, zorder=6))
    A.text(xi0 + sw + 0.05, yk, "mesh section", ha="left", va="center")
    yk -= 0.15
    A.ax.add_patch(Rectangle((xi0, yk - sw / 2), sw, sw, facecolor=ghost, edgecolor=tk.SLATE, lw=0.45, zorder=6))
    A.text(xi0 + sw + 0.05, yk, "%d convex cell sections" % hs["cells_cut"], ha="left", va="center")
    yk -= 0.15
    A.ax.plot([xi0, xi0 + sw], [yk, yk], color=tk.SLATE, lw=0.4, linestyle=(0, (2.0, 2.0)), zorder=6)
    pitch = hs["grid_pitch_mm"]
    A.text(xi0 + sw + 0.05, yk, "6 \u00d7 5 grid, %.2f \u00d7 %.2f mm" % (pitch[0], pitch[1]), ha="left",
           va="center")
    sb_d = 20.0
    if not 0.15 <= sb_d * SCd / DW <= 0.25:
        raise SystemExit("(d) scale bar is %.0f%% of the plate width" % (100 * sb_d * SCd / DW))
    A.scalebar(xi0, xi0 + sb_d * SCd, BOT0 + 0.05, "%.0f mm" % sb_d)
    if xi0 + IW > W - LM:
        checks.append("(d) detail overruns the right margin")

    # ------------------------------------------------------------------ headers (panel tags only; caption describes)
    A.header(LM, YH1, "(a)")
    A.header(XR, YH1, "(b)")
    A.header(LM, YH2, "(c)")
    A.header(XR, YH2, "(d)")

    paths = A.finish(STEM, DPI, checks)
    write_sidecars(data, g, paths, tk, dict(
        rA=rA, rB=rB, frA=frA, frB=frB, shown=shown, hidden_near_outline=hidden_near_outline,
        SCc=SCc, SCd=SCd, SCi=SCi, CW=CW, CHc=CHc, DW=DW, window_c=[u0, u1, v_lo, v_hi],
        window_d=[xw0, xw1, zw0, zw1], resid_edges=len(resid_edges), depth_floor=depth_floor,
        cap=cap, ghost=ghost, resid_fill=resid_fill, tints=[tint0, tint1]))
    print("ok", paths, "facets shown", shown, "hidden near outline", hidden_near_outline, "frames", rA.w, rA.h,
          rB.w, rB.h, "(c) %.4f in/mm, (d) %.5f in/mm" % (SCc, SCd))
    return data, g, paths


def write_sidecars(data, g, paths, tk, v):
    import _p09_render as R
    tri, hs, ipd, cen = data["triangle"], data["hand_section"], data["index_proximal"], data["census"]
    fs = cen["facet_shapes"]
    pal = tk.TK_PALETTE
    stl_paths = [ipd["stl"]] + [m["stl"] for m in hs["instances"]]
    sources = [C.repo_source(p, note="mesh, as loaded by the tests/test_clash.py fixture") for p in stl_paths] + [
        C.repo_source("cad/_collision_hulls.py", note="stored hull blob (int32 um vertices) and load_hulls(); "
                      "docstring L3-6 describes the slab/grid construction"),
        C.repo_source("tests/test_clash.py", note="_clip_poly_halfspace (L282) and "
                      "_exact_triangle_uncovered_max (L308), used unchanged"),
        C.repo_source("cad/kinematics.py", note="INSTANCES: STL path and local transform of each link mesh"),
        C.paper_source("sections/05_exact_outer_hulls.tex", "fig03 caption (L44-45); Theorem 1 (L84-105)"),
    ]
    zs = data["index_proximal"]["slab_plane_z_mm"]
    numbers = [
        {"printed": "26-direction; 6 axial, 12 edge-bevel, 8 corner-bevel normals", "class": "construction",
         "anchor": "fig03 caption (a); every stored polytope has 26 facets in these classes (census, checked)"},
        {"printed": "F = 26 facets, E = 72 edges; V = 48 = 2F \u2212 4 (simple)", "class": "computed; matches tex",
         "value": {"V": cen["V"], "F": cen["F"], "E": cen["E"], "vertex_degrees": fs["vertex_degrees"]},
         "anchor": "fig03 caption (a): V = 48 = 2F - 4, every polytope simple"},
        {"printed": "V, F, E equal on all 77 polytopes", "class": "computed; matches tex",
         "value": cen["polytopes"], "anchor": "fig03 caption: 77 outer half-space collision polytopes"},
        {"printed": "pad 0.030 mm on every facet", "class": "repository construction; checked on index_proximal",
         "value": {"support_check_max_abs_mm": ipd["support_check_max_abs_mm"]},
         "anchor": "cad/_collision_hulls.py docstring (+0.03 mm); sections/05 L33 (+0.03 mm outward hull pad)"},
        {"printed": "inferred slab plane z = %.3f mm; slab plane z = %.3f mm" % (zs, zs),
         "class": "computed (midpoint of P0 top and P1 bottom support, each 0.030 mm from it)",
         "value": zs, "anchor": "fig03 caption (b): inferred slab plane; data json index_proximal"},
        {"printed": "triangle %d" % tri["face_index_processed"], "class": "computed",
         "value": {"processed": tri["face_index_processed"], "unprocessed": tri["face_index_unprocessed"],
                   "area_mm2": tri["area_mm2"]},
         "anchor": "largest-area face of index_proximal that no single polytope holds within tol"},
        {"printed": "depth \u2265 %.4f mm" % v["depth_floor"], "class": "computed (floor of the shallower piece)",
         "value": tri["piece_depth_mm"], "anchor": "max facet signed distance of each piece in its own polytope"},
        {"printed": "T 156.38 mm\u00b2; T \u2212 P\u2080 26.62 mm\u00b2; T \u2212 P\u2080 \u2212 P\u2081 0 mm\u00b2, empty",
         "class": "computed with the test helper", "value": tri["residual_area_after_each_polytope_mm2"],
         "anchor": "fig03 caption (c): exact test-side subtraction leaves zero residual; repo returns %r"
                   % tri["repo_exact_triangle_uncovered_max"]},
        {"printed": "tol 0.002 mm", "class": "repository constant", "value": TOL,
         "anchor": "tests/test_clash.py exact-subtraction tolerance"},
        {"printed": "section y = %.3f mm" % Y0, "class": "drawing choice",
         "anchor": "1 um above the palm's y = 8.5 mm face, through the extreme palm vertex's cell"},
        {"printed": "26 convex cell sections", "class": "computed", "value": hs["cells_cut"],
         "anchor": "every stored hand cell is cut by the plane; R14 has 26 hand cells (sections/07)"},
        {"printed": "6 \u00d7 5 grid, %.2f \u00d7 %.2f mm" % tuple(hs["grid_pitch_mm"]), "class": "computed",
         "value": {"grid_x_mm": hs["grid_x_mm"], "grid_z_mm": hs["grid_z_mm"], "empty_boxes": hs["empty_boxes"]},
         "anchor": "fig03 caption (d): 6 x 5 X-Z grid; pitch = hand-assembly extent / 6 and / 5"},
        {"printed": "palm vertex x = %.3f mm; cell facet x = %.3f mm; 0.030 mm" % (hs["pad"]["vertex_mm"][0],
                                                                                 hs["pad"]["facet_x_mm"]),
         "class": "computed; matches tex", "value": hs["pad"],
         "anchor": "fig03 caption (d): 0.030 mm outward normal pad between extreme vertex and facet"},
        {"printed": "5 mm, 20 mm, 50 \u00b5m (scale bars)", "class": "drawing scale",
         "value": {"c_in_per_mm": round(v["SCc"], 5), "d_in_per_mm": round(v["SCd"], 5),
                   "detail_in_per_mm": v["SCi"]}},
    ]
    method = (
        "Census: every stored polytope of cad/_collision_hulls.py load_hulls() (27 links, 77 polytopes) is "
        "hulled with scipy ConvexHull; simplices are grouped by the nearest of the 26 directions "
        "(max deviation %.2f deg, coplanar triangles of one facet); V, F, E and the class counts are asserted. "
        "Facet polygon sizes and vertex types are counted from the half-space intersection of the 26 support "
        "planes (facet_shapes in the data json). (a) index_proximal P0 drawn from its stored vertices, one flat "
        "tone per facet from the key light (posterise rule); one white marker per front facet (normal . view > "
        "0.15) whose centroid clears the outline by its half size + 0.6 pt (%d near-outline facets left "
        "unmarked). (b) the index_proximal STL as loaded by the test fixture, hidden-line plate (the posterise "
        "rule applied per sample to the normal interpolated from crease-aware corner normals, smoothing "
        "groups broken at edges >= 28 deg, so fillets posterise in clean bands; silhouettes, creases and "
        "visibility from the true faces); polytope edges drawn on top (heavier on "
        "the polytope silhouette); the slab-plane rectangle and the mesh's section at z* are dashed where the "
        "z-buffer shows them. The builder is not committed: z* is reconstructed as the midpoint of P0's top "
        "and P1's bottom support, and the stored supports are reproduced from the Sutherland-Hodgman-clipped "
        "mesh pieces + 0.030 mm to %.6f mm. (c) the plane of triangle %d (u along the triangle, v up the "
        "steepest z ascent), with the true-shape sections of P0 and P1 by that plane; the two pieces are the "
        "repository's _clip_poly_halfspace of the triangle at z*; the strip repeats the loop of "
        "_exact_triangle_uncovered_max (candidate order %r, each polytope grown by tol) and shows the residual "
        "after each polytope; the residual's outline is the boundary of T minus grown-P0 (Cyrus-Beck), the "
        "repository returned %r. (d) the plane y = %.3f mm through the hand link: every stored cell's section "
        "(ghost fill, slate outline), the section caps of the four hand-link meshes (only palm and "
        "wrist_hand_mount are cut), the 6 x 5 grid from the meshes' joint X-Z extent; the detail shows cell %d "
        "at the extreme palm vertex (x = %.3f mm, the corner of the vertical side and the chamfer)."
        % (cen["max_simplex_normal_deviation_deg"], v["hidden_near_outline"],
           max(ipd["support_check_max_abs_mm"]), tri["face_index_processed"], tri["candidate_order"],
           tri["repo_exact_triangle_uncovered_max"], Y0, hs["pad"]["cell"], hs["pad"]["vertex_mm"][0]))
    deviations = [
        "Theorem 1 finding: V = 48, E = 72, F = 26 and simplicity hold on all 77 polytopes, but the facet "
        "polygons are not uniform: %d polytopes are of the truncated-cuboctahedron type (8-gon axial, 4-gon "
        "edge, 6-gon corner facets) and %d are not (%d edge-bevel/edge-bevel edges, %.5f-%.5f mm long). The "
        "figure claims only V, F, E, simplicity and the normal classes; the key names normals, not facet "
        "shapes." % (fs["truncated_cuboctahedron_type"], fs["other_type"], fs["edge_bevel_edge_bevel_edges"],
                     fs["edge_bevel_edge_bevel_length_mm"][0], fs["edge_bevel_edge_bevel_length_mm"][1]),
        "The hull builder is not in the repository; the split is reconstructed with the test's clip helper at "
        "z* from the stored extents (and checked against the stored supports).",
        "(b) interpolated (crease-aware) normals for the tone lookup only, per sample (flat per-face tones "
        "posterise the fillets as a sawtooth of tessellation triangles); outlines still come from the "
        "true faces.",
        "(c) window widened to a 20.5 mm in-plane span (the slab-plane trace spans it) so a round 5 mm bar is "
        "15-25% of the panel width.",
        "(c) the two pieces are tinted with the index and middle chain ramps' lightest tones to tell them "
        "apart; the strip uses the neutral tone.",
        "(d) cell sections use a ghost fill so the cap (E4EBFF) reads as the cut material; the detail has a "
        "0.4 pt slate hairline frame and a 50 um bar (20 um would be 10% of its width).",
        "The caption's 'magnified inset' in (d) should read 'detail' (house rule for detail crops).",
    ]
    layout = {"width_in": W, "height_in": H, "dpi_png": DPI, "columns_in": [LM, XR], "gutter_in": GUT,
              "rows_in": {"top": [TOP0, TOP1], "bottom": [BOT0, BOT1]},
              "a_frame_px": [v["rA"].w, v["rA"].h], "b_frame_px": [v["rB"].w, v["rB"].h],
              "a_framing": R.framing_report(v["rA"]), "b_framing": R.framing_report(v["rB"]),
              "c_window_mm": [round(x, 4) for x in v["window_c"]], "c_in_per_mm": round(v["SCc"], 5),
              "c_size_in": [round(v["CW"], 4), round(v["CHc"], 4)],
              "d_window_mm": [round(x, 4) for x in v["window_d"]], "d_in_per_mm": round(v["SCd"], 5),
              "d_width_in": round(v["DW"], 4), "detail_in_per_mm": v["SCi"]}
    prov = {
        "figure_type": "plates of repository geometry (a, b: P2 hidden-line; c: true-shape section diagram; "
                       "d: P4 section with detail) with computed annotations",
        "sources": sources,
        "data": ["figures/data/fig03_slab_polytopes.json"],
        "method": method,
        "checks": {"census": {k: cen[k] for k in ("links", "polytopes", "V", "F", "E", "facets_per_class",
                                                  "max_simplex_normal_deviation_deg")},
                   "facet_shapes": {k: fs[k] for k in ("vertex_degrees", "vertex_facet_types",
                                                       "facet_vertex_counts", "truncated_cuboctahedron_type",
                                                       "other_type", "edge_bevel_edge_bevel_edges",
                                                       "edge_bevel_edge_bevel_length_mm")},
                   "support_check_max_abs_mm": ipd["support_check_max_abs_mm"],
                   "test_straddling_equals_z_straddling": ipd["test_straddling_equals_z_straddling"],
                   "test_straddling_faces": ipd["test_straddling_faces"],
                   "repo_exact_triangle_uncovered_max": tri["repo_exact_triangle_uncovered_max"],
                   "piece_depth_mm": tri["piece_depth_mm"], "markers_shown": v["shown"],
                   "markers_left_out_near_outline": v["hidden_near_outline"],
                   "residual_outline_segments": v["resid_edges"]},
        "numbers": numbers,
        "deviations": deviations,
        "colours": {"text": [tk.INK, tk.SLATEDEEP], "P0": pal["cobalt"], "P1": pal["green"],
                    "P1_dash_pt": list(tk.TK_DASHES["green"]), "pieces": v["tints"], "residual": v["resid_fill"],
                    "cap": v["cap"], "cell_ghost": v["ghost"], "detail_cell": pal["cobalt"],
                    "triad": {"x": pal["vermilion"], "y": pal["green"], "z": pal["cobalt"]}},
        "layout": layout,
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(p, C.PAPER_DIR) for p in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)

    view = R.view_from(VIEW_DIR)
    plate = {
        "type": "P2 (a, b); section diagram (c); P4 (d)",
        "panels": {
            "a": {"type": "P2", "subject": "index_proximal polytope P0 (stored vertices, local link frame)",
                  "projection": "orthographic", "tones": "neutral, flat per facet from the key light"},
            "b": {"type": "P2", "subject": ipd["stl"] + " in its local link frame (cad/kinematics.py local)",
                  "projection": "orthographic", "tones": "neutral",
                  "shading": "posterised per sample from crease-aware interpolated normals (smoothing groups "
                             "break at %.0f deg)" % R.CREASE_DEG,
                  "overlay": "polytope edges P0 cobalt solid, P1 green dashed; slab plane slatedeep dashed"},
            "c": {"type": "section diagram", "plane": "plane of triangle %d" % tri["face_index_processed"],
                  "frame": tri["plane_frame"], "projection": "true shape in the plane",
                  "scale_bar_mm": 5.0, "in_per_mm": round(v["SCc"], 5)},
            "d": {"type": "P4", "plane": "y = %.3f mm (hand link frame)" % Y0, "projection": "true shape",
                  "cap": v["cap"], "context": "cell sections in ghost fill", "scale_bar_mm": 20.0,
                  "in_per_mm": round(v["SCd"], 5),
                  "detail": {"in_per_mm": v["SCi"], "scale_bar_um": 50,
                             "note": "detail crop (the caption should say 'detail')"}},
        },
        "sources": sources[:len(stl_paths) + 1],
        "pose": {"source": "cad/kinematics.py", "note": "single links in their own frames; no joint pose involved"},
        "camera": {"projection": "orthographic", "direction": list(VIEW_DIR), "up": [0.0, 0.0, 1.0],
                   "roll_deg": 0.0, "fovy_deg": None, "view_rows": np.round(view, 6).tolist()},
        "tones": {"default": "neutral", "cap": v["cap"], "context": "ghost"},
        "edges": {"crease_deg": R.CREASE_DEG, "depth_eps_mm": R.DEPTH_EPS, "silhouette_pt": 0.9,
                  "crease_pt": 0.5, "polytope_silhouette_pt": 1.0, "polytope_edge_pt": 0.55},
        "output": {"width_in": W, "height_in": H, "dpi": DPI, "supersample": 2,
                   "supersample_method": "2x grid averaged down by area", "formats": ["pdf", "png"]},
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
    }
    C.assert_no_abs_paths(plate)
    C.write_plate_sidecar(STEM, plate)


def outline_clearance(q, hull_ccw):
    """Distance (px) from q to the boundary of a convex outline."""
    best = np.inf
    for a, b in zip(hull_ccw, np.roll(hull_ccw, -1, axis=0)):
        ab = b - a
        t = float(np.clip((q - a) @ ab / max(ab @ ab, 1e-12), 0.0, 1.0))
        best = min(best, float(np.hypot(*(a + t * ab - q))))
    return best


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


def difference_boundary(T, S, eps=1e-9):
    """Boundary segments of the region T minus S for convex CCW polygons: the parts of
    T's edges outside S and the parts of S's edges inside T."""
    out = []
    for a, b in zip(T, np.roll(T, -1, axis=0)):
        iv = seg_in_convex(a, b, S)
        if iv is None:
            out.append((a, b))
            continue
        if iv[0] > eps:
            out.append((a, a + iv[0] * (b - a)))
        if iv[1] < 1.0 - eps:
            out.append((a + iv[1] * (b - a), b))
    for a, b in zip(S, np.roll(S, -1, axis=0)):
        iv = seg_in_convex(a, b, T)
        if iv is not None:
            out.append((a + iv[0] * (b - a), a + iv[1] * (b - a)))
    return [(p, q) for p, q in out if np.hypot(*(q - p)) > eps]


def plt_circle(xy, r, tk):
    from matplotlib.patches import Circle
    return Circle(xy, r, fill=False, edgecolor=tk.SLATEDEEP, lw=0.5, zorder=7)


if __name__ == "__main__":
    main()
