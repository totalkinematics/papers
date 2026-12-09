"""Data for figure 5: the Revision 13 hull escape on wrist_hand_mount and the Revision 14 fix.

Everything is read from the tkhand repository, read-only, through `git show`:

  * cad/_collision_hulls.py as it was at the R13 guide build f5c417b (the module was
    last changed at commit 0c0608c) and at the paper pin 764b939 (changed at 1b875b0);
  * the exact-subtraction helpers of tests/test_clash.py at 764b939
    (_clip_poly_halfspace, _exact_triangle_uncovered_max), extracted with `ast` so no
    pytest fixture runs;
  * the mesh stl/wrist/wrist_hand_mount.stl (one blob at R13, R14 and the render
    commit) and its instance transform from cad/kinematics.py.

Computed:

  * the stored-blob statistics of both hull modules;
  * the three passes of the R14 test (vertex, common polytope, exact subtraction in
    the test's candidate order) on wrist_hand_mount, against the R13 and the R14
    hand polytopes;
  * a dense sampling of the R13 straddling faces (40 points per edge and the 30-step
    barycentric grid) for comparison with the audit probe quoted in the paper;
  * the exterior left by the exact subtraction on every escaping face (area, z range)
    and the triangle drawn in its own plane: the largest exterior area among the
    escaping faces that face the plate camera, its residual pieces and the sections of
    the R13 and R14 polytopes by its plane.

Writes figures/data/fig05_r13_escape.json and figures/data/fig05_r13_escape.npz. The
sampling and subtraction passes are cached in $P09_CACHE (default:
<system temp>/p09_cache), keyed by the blobs they read.
"""

import ast
import base64
import os
import sys
import tempfile
import time
import zlib

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402

TOL = 0.002                       # mm, the test's containment tolerance
MESH = "stl/wrist/wrist_hand_mount.stl"
HULLS = "cad/_collision_hulls.py"
TEST = "tests/test_clash.py"
KIN = "cad/kinematics.py"
CODE_R13 = "cdde4fa668ccbb888ddea5e9f73cb04b7776c6cc"
CODE_R14 = "1b875b005540a3a73e1b321e9ef0f73273e3bcf1"
VIEW_DIR = (1.0, 1.0, 0.6)        # plate camera of every P09 plate (iso_left)
FACING_MIN = 0.25                 # n . camera for the triangle drawn in its plane
WINDOW_PAD = 1.0                  # mm around that triangle in its plane
OUT_JSON = os.path.join(C.DATA_DIR, "fig05_r13_escape.json")
OUT_NPZ = os.path.join(C.DATA_DIR, "fig05_r13_escape.npz")

# Numbers stated by the paper (sections/07_case_study_r13_r14.tex), for comparison.
PAPER = {
    "protruding_triangles": (524, "L12 caption (a); L27"),
    "straddling_faces": (1402, "L27"),
    "faces": (9308, "L27"),
    "band_z_mm": ([20.77, 21.95], "L12 caption (a); L27"),
    "dense_max_mm": (0.6033, "L12 caption (a); L27 (audit probe, 40-edge / 30-grid)"),
    "dense_points": (197100, "L27"),
    "coarse_max_mm": (0.5900, "L27"),
    "worst_vertex_mm": (-0.0297, "L27"),
    "triangle_8541_z_mm": ([20.50, 22.10], "L27"),
    "triangle_8541_polytopes": ("two vertices in 26, one in 0", "L27"),
    "r13_polytopes": (79, "L19"),
    "r13_hand_cells": (28, "L19"),
    "r13_raw_bytes": (45147, "L19"),
    "r13_vertices_per_polytope": ([8, 48], "L19"),
    "r14_polytopes": (77, "L32"),
    "r14_hand_cells": (26, "L32"),
    "r14_raw_bytes": (44951, "L32"),
    "pytest": ("512/512 at R13 and R14", "L27; sections/06 L96"),
    "reach_min_gap_mm": (32.00, "L12 caption (c); L27 (audit, 20,000 poses)"),
}


# ---------------------------------------------------------------------------
# Repository helpers
# ---------------------------------------------------------------------------
def cache_dir():
    d = os.environ.get("P09_CACHE") or os.path.join(tempfile.gettempdir(), "p09_cache")
    os.makedirs(d, exist_ok=True)
    return d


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


def commit_line(rev):
    full, date, subject = C.git("log", "-1", "--format=%H%x09%aI%x09%s", rev).strip().split("\t", 2)
    return {"commit": full, "date": date, "subject": subject}


def history(path, rev):
    out = []
    for row in C.git("log", "--format=%H%x09%aI%x09%s", rev, "--", path).strip().splitlines():
        full, date, subject = row.split("\t", 2)
        out.append({"commit": full, "date": date, "subject": subject[:160]})
    return out


def hull_stats(mod):
    raw = zlib.decompress(base64.b64decode(mod._BLOB_B64))
    hulls = mod.load_hulls()
    nv = sorted({len(p[0]) for parts, _, _ in hulls.values() for p in parts})
    hand = [p[0] for p in hulls["hand"][0]]
    return {
        "raw_bytes": len(raw), "links": len(hulls),
        "polytopes": sum(len(parts) for parts, _, _ in hulls.values()),
        "hand_cells": len(hand), "vertices_per_polytope": nv,
        "hand_cells_with_8_vertices": [k for k, v in enumerate(hand) if len(v) == 8],
    }, hand


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------
def signed(P, eqs):
    """Signed distance bound of the test: min over polytopes of max over half-spaces."""
    out = np.full(len(P), np.inf)
    for e in eqs:
        out = np.minimum(out, (P @ e[:, :3].T + e[:, 3]).max(axis=1))
    return out


def three_passes(V, F, eqs, exact):
    """The R14 test on one mesh: per-vertex depth, common-polytope pass, exact pass
    (candidate polytopes first, as tests/test_clash.py orders them)."""
    v_sd = np.stack([(V @ e[:, :3].T + e[:, 3]).max(axis=1) for e in eqs])
    t_sd = np.maximum(np.maximum(v_sd[:, F[:, 0]], v_sd[:, F[:, 1]]), v_sd[:, F[:, 2]])
    strad = np.where(t_sd.min(axis=0) > TOL)[0]
    ex = np.empty(len(strad))
    orders = []
    for i, fi in enumerate(strad):
        cand = [k for k in range(len(eqs)) if v_sd[k, F[fi]].min() <= TOL]
        rest = [k for k in range(len(eqs)) if k not in cand]
        ex[i] = exact(V[F[fi]], [eqs[k] for k in cand + rest], tol=TOL)
        orders.append(cand + rest)
    return v_sd, strad, ex, orders


def edge_bary(ne):
    t = np.linspace(0.0, 1.0, ne)
    out = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        w = np.zeros((len(t), 3))
        w[:, a], w[:, b] = 1.0 - t, t
        out.append(w)
    return np.vstack(out)


def tri_grid(n):
    return np.array([(i / n, j / n, (n - i - j) / n) for i in range(n + 1) for j in range(n + 1 - i)])


def residual(tri, ordered, clip, tol=TOL):
    """Residual pieces of tests/test_clash.py::_exact_triangle_uncovered_max (its loop,
    with the repository's clip helper), returned instead of reduced to a distance."""
    rem = [tri]
    for eq in ordered:
        if not rem:
            break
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
                out_p = clip(cur, A[hi], b[hi], keep_le=False)
                if out_p is not None:
                    nxt.append(out_p)
                cur = clip(cur, A[hi], b[hi], keep_le=True)
                if cur is None:
                    break
        rem = nxt
    return rem


def poly_area3(P, n):
    s = np.zeros(3)
    for i in range(len(P)):
        s += np.cross(P[i], P[(i + 1) % len(P)])
    return 0.5 * abs(float(s @ n))


def clip2d(P, a, b, c):
    """Keep a*u + b*v + c <= 0 of a convex polygon (one Sutherland-Hodgman plane)."""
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
    """Section of {x: eq[:, :3] x + eq[:, 3] <= 0} by the plane o + u eu + v ev, in (u, v)."""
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


def clip_window(P, win):
    u0, v0, u1, v1 = win
    for a, b, c in ((-1.0, 0.0, u0), (1.0, 0.0, -u1), (0.0, -1.0, v0), (0.0, 1.0, -v1)):
        if P is None:
            return None
        P = clip2d(P, a, b, c)
    return P


def r6(a):
    return np.round(np.asarray(a, dtype=float), 6).tolist()


# ---------------------------------------------------------------------------
def main():
    t0 = time.time()

    def log(msg):
        print("[%6.1f s] %s" % (time.time() - t0, msg), flush=True)

    root = C.import_repo()
    import trimesh
    from scipy.spatial import ConvexHull
    from cad import kinematics as K

    clip, exact, helper_lines = test_helpers()
    # the synthetic self-test of the R14 test must hold for the extracted helper
    box_lo = np.array([[x, y, z] for x in (-2.0, -1.0) for y in (-1.0, 1.0) for z in (-1.0, 1.0)])
    box_hi = np.array([[x, y, z] for x in (1.0, 2.0) for y in (-1.0, 1.0) for z in (-1.0, 1.0)])
    synth = float(exact(np.array([[-1.5, 0.0, 0.0], [-1.5, 0.5, 0.0], [1.5, 0.0, 0.0]]),
                        [ConvexHull(box_lo).equations, ConvexHull(box_hi).equations], tol=TOL))
    if not synth > 0.5:
        raise SystemExit("self-test of the extracted helper failed: %r" % synth)

    # --- git facts (read-only)
    obj_type = C.git("cat-file", "-t", "0c0608c").strip()
    commits = {k: commit_line(v) for k, v in (
        ("0c0608c", "0c0608c"), ("r13_guide", C.R13_COMMIT), ("r13_code", CODE_R13),
        ("r14_code", CODE_R14), ("paper_pin", C.PAPER_COMMIT), ("render", C.RENDER_COMMIT))}
    revs = {"0c0608c": commits["0c0608c"]["commit"], "r13_guide": C.R13_COMMIT, "r13_code": CODE_R13,
            "r14_code": CODE_R14, "paper_pin": C.PAPER_COMMIT, "render": C.RENDER_COMMIT}
    blobs = {}
    for path in (HULLS, MESH, TEST, KIN):
        blobs[path] = {}
        for k, rev in revs.items():
            try:
                blobs[path][k] = C.git_blob(rev, path)
            except Exception:  # noqa: BLE001  (path absent at that commit)
                blobs[path][k] = None
    hist_hulls = history(HULLS, C.PAPER_COMMIT)
    hist_mesh = history(MESH, C.PAPER_COMMIT)
    if obj_type != "commit":
        raise SystemExit("0c0608c is a %s" % obj_type)
    if len({blobs[MESH][k] for k in ("r13_guide", "paper_pin", "render")}) != 1:
        raise SystemExit("the mesh differs between R13, R14 and the render commit")
    mesh_path = os.path.join(root, MESH)
    if C.sha256_file(mesh_path) != C.sha256_bytes(C.git_show(C.RENDER_COMMIT, MESH)):
        raise SystemExit("working-tree mesh differs from its blob at the render commit")
    log("git facts read; 0c0608c is a %s" % obj_type)

    # --- hull modules
    H13 = C.load_module_from_commit(C.R13_COMMIT, HULLS, "p09_hulls_r13")
    H14 = C.load_module_from_commit(C.PAPER_COMMIT, HULLS, "p09_hulls_r14")
    st13, hand13 = hull_stats(H13)
    st14, hand14 = hull_stats(H14)
    eqs13 = [ConvexHull(p).equations for p in hand13]
    eqs14 = [ConvexHull(p).equations for p in hand14]
    log("hull blobs: R13 %r; R14 %r" % (st13, st14))

    # --- mesh, loaded as the test fixture loads it
    inst = [i for i in K.INSTANCES if i.stl.endswith("wrist_hand_mount.stl")]
    if len(inst) != 1:
        raise SystemExit("expected one wrist_hand_mount instance, found %d" % len(inst))
    inst = inst[0]
    m = trimesh.load(mesh_path, force="mesh")
    V = trimesh.transform_points(m.vertices, inst.local)
    F = np.asarray(m.faces)
    fn = np.asarray(m.face_normals, dtype=float)
    areas = np.asarray(m.area_faces, dtype=float)

    # --- the three test passes against both hull sets (cached by blob)
    key = "%s_%s_%s" % (blobs[MESH]["render"][:10], blobs[HULLS]["r13_guide"][:10], blobs[HULLS]["paper_pin"][:10])
    cpath = os.path.join(cache_dir(), "fig05_passes_%s.npz" % key)
    if os.path.exists(cpath):
        z = np.load(cpath, allow_pickle=False)
        strad13, ex13, strad14, ex14 = z["strad13"], z["ex13"], z["strad14"], z["ex14"]
        v_sd13 = np.stack([(V @ e[:, :3].T + e[:, 3]).max(axis=1) for e in eqs13])
        v_sd14 = np.stack([(V @ e[:, :3].T + e[:, 3]).max(axis=1) for e in eqs14])
        log("passes from cache")
    else:
        v_sd13, strad13, ex13, _ = three_passes(V, F, eqs13, exact)
        log("R13 exact pass done (%d straddling)" % len(strad13))
        v_sd14, strad14, ex14, _ = three_passes(V, F, eqs14, exact)
        log("R14 exact pass done (%d straddling)" % len(strad14))
        np.savez(cpath, strad13=strad13, ex13=ex13, strad14=strad14, ex14=ex14)
    esc13 = strad13[ex13 > TOL]
    esc14 = strad14[ex14 > TOL]

    # --- dense sampling of the R13 straddling faces (40 per edge + 30-step grid)
    spath = os.path.join(cache_dir(), "fig05_sampling_%s.npz" % key)
    if os.path.exists(spath):
        z = np.load(spath, allow_pickle=False)
        smax, n_out, P_out = z["smax"], z["n_out"], z["P_out"]
        log("sampling from cache")
    else:
        B = np.vstack([edge_bary(40), tri_grid(30)])
        smax = np.empty(len(strad13))
        n_out = np.empty(len(strad13), dtype=np.int64)
        P_out = []
        for lo in range(0, len(strad13), 200):
            idx = strad13[lo:lo + 200]
            P = np.einsum("sk,fkd->fsd", B, V[F[idx]]).reshape(-1, 3)
            d = signed(P, eqs13).reshape(len(idx), len(B))
            smax[lo:lo + 200] = d.max(axis=1)
            n_out[lo:lo + 200] = (d > 0.0).sum(axis=1)
            P_out.append(P[(d > 0.0).ravel()])
        P_out = np.vstack(P_out)
        np.savez(spath, smax=smax, n_out=n_out, P_out=P_out)
        log("sampling done")
    n_samples = len(edge_bary(40)) + len(tri_grid(30))
    uniq = np.unique(np.round(P_out, 9), axis=0)
    samp_faces = strad13[n_out > 0]

    # --- exterior of every escaping face (exact subtraction residual)
    back = np.asarray(VIEW_DIR, dtype=float)
    back /= np.linalg.norm(back)
    rows = []
    zlo, zhi = np.inf, -np.inf
    for fi in esc13:
        T = V[F[fi]]
        cand = [k for k in range(len(eqs13)) if v_sd13[k, F[fi]].min() <= TOL]
        rest = [k for k in range(len(eqs13)) if k not in cand]
        rem = residual(T, [eqs13[k] for k in cand + rest], clip)
        ext = sum(poly_area3(p, fn[fi]) for p in rem)
        if rem:
            zz = np.vstack(rem)[:, 2]
            zlo, zhi = min(zlo, float(zz.min())), max(zhi, float(zz.max()))
        rows.append((int(fi), ext, float(fn[fi] @ back), len(rem), cand))
    ext_area = np.array([r[1] for r in rows])
    log("exterior of %d escaping faces: total %.3f mm2, z %.4f..%.4f" % (len(rows), ext_area.sum(), zlo, zhi))

    # --- the triangle drawn in its own plane
    facing = [r for r in rows if r[2] > FACING_MIN]
    pick = max(facing, key=lambda r: r[1])
    fi = pick[0]
    T = V[F[fi]].astype(float)
    n = fn[fi]
    cand = pick[4]
    rest = [k for k in range(len(eqs13)) if k not in cand]
    ordered = [eqs13[k] for k in cand + rest]
    rem = residual(T, ordered, clip)
    repo_val = float(exact(T, ordered, tol=TOL))
    ez = np.array([0.0, 0.0, 1.0])
    ev = ez - (ez @ n) * n
    ev /= np.linalg.norm(ev)
    eu = np.cross(ev, n)
    o = T.mean(axis=0)

    def uv(P):
        P = np.atleast_2d(P)
        return np.column_stack([(P - o) @ eu, (P - o) @ ev])

    Tuv = uv(T)
    win = (float(Tuv[:, 0].min()) - WINDOW_PAD, float(Tuv[:, 1].min()) - WINDOW_PAD,
           float(Tuv[:, 0].max()) + WINDOW_PAD, float(Tuv[:, 1].max()) + WINDOW_PAD)

    def sections(eqs, grow=0.0):
        out = []
        for k, e in enumerate(eqs):
            eg = np.array(e, dtype=float)
            eg[:, 3] -= grow
            s = plane_section(eg, o, eu, ev)
            if s is not None and clip_window(s, win) is not None:
                out.append({"polytope": k, "uv": r6(s)})
        return out

    vert_polys = [np.where(v_sd13[:, F[fi][r]] <= TOL)[0].tolist() for r in range(3)]
    ext_pieces = [r6(uv(p)) for p in rem]
    ext_z = np.vstack(rem)[:, 2] if rem else np.zeros(1)
    T14 = residual(T, [eqs14[k] for k in range(len(eqs14))], clip)
    v_sd14_f = [np.where(v_sd14[:, F[fi][r]] <= TOL)[0].tolist() for r in range(3)]
    cand14 = sorted({k for r in v_sd14_f for k in r})
    rest14 = [k for k in range(len(eqs14)) if k not in cand14]
    repo_val14 = float(exact(T, [eqs14[k] for k in cand14 + rest14], tol=TOL))

    # --- triangle 8541 (the paper's example)
    t85 = None
    if 8541 in set(strad13.tolist()):
        T85 = V[F[8541]]
        r85 = [r for r in rows if r[0] == 8541]
        t85 = {
            "z_mm": [round(float(T85[:, 2].min()), 4), round(float(T85[:, 2].max()), 4)],
            "vertices_mm": r6(T85), "normal": r6(fn[8541]), "area_mm2": round(float(areas[8541]), 5),
            "vertex_polytopes": [np.where(v_sd13[:, F[8541][r]] <= TOL)[0].tolist() for r in range(3)],
            "exact_mm": round(float(ex13[np.where(strad13 == 8541)[0][0]]), 4),
            "sampled_max_mm": round(float(smax[np.where(strad13 == 8541)[0][0]]), 4),
            "exterior_area_mm2": round(r85[0][1], 5) if r85 else 0.0,
            "camera_facing": round(float(fn[8541] @ back), 3),
        }

    data = {
        "schema": "p09-fig05/1",
        "tolerance_mm": TOL,
        "object_0c0608c": {"type": obj_type, **commits["0c0608c"]},
        "commits": commits,
        "blobs": blobs,
        "history": {"hull_module_to_paper_pin": hist_hulls, "mesh_to_paper_pin": hist_mesh},
        "test_helpers": {"path": TEST, "commit": C.PAPER_COMMIT, "lines": helper_lines,
                         "self_test_value_mm": round(synth, 6)},
        "hull_blob": {"r13": st13, "r14": st14},
        "mesh": {"stl": MESH, "instance": inst.name, "link": inst.link, "faces": int(len(F)),
                 "vertices": int(len(V)), "identity_transform": bool(np.allclose(inst.local, np.eye(4))),
                 "bounds_mm": [r6(V.min(axis=0)), r6(V.max(axis=0))],
                 "load": "trimesh.load(path, force='mesh'), as the tests/test_clash.py fixture"},
        "r13": {
            "worst_vertex_mm": round(float(v_sd13.min(axis=0).max()), 4),
            "straddling_faces": int(len(strad13)),
            "exact": {"faces_over_tol": int(len(esc13)), "max_mm": round(float(ex13.max()), 4),
                      "max_face": int(strad13[np.argmax(ex13)])},
            "sampling": {
                "scheme": "40 points per edge (np.linspace(0, 1, 40)) and the 30-step barycentric grid "
                          "(496 points) per straddling face: %d samples per face" % n_samples,
                "faces_with_outside_samples": int(len(samp_faces)),
                "outside_samples": int(n_out.sum()), "outside_points_unique": int(len(uniq)),
                "max_mm": round(float(smax.max()), 4), "max_face": int(strad13[np.argmax(smax)]),
                "outside_bbox_mm": [r6(P_out.min(axis=0)), r6(P_out.max(axis=0))],
                "same_faces_as_exact": bool(set(samp_faces.tolist()) == set(esc13.tolist())),
            },
            "exterior": {"total_area_mm2": round(float(ext_area.sum()), 4),
                         "z_mm": [round(zlo, 4), round(zhi, 4)]},
        },
        "r14": {
            "worst_vertex_mm": round(float(v_sd14.min(axis=0).max()), 4),
            "straddling_faces": int(len(strad14)),
            "exact": {"faces_over_tol": int(len(esc14)), "max_mm": round(float(ex14.max()), 4) if len(ex14) else None},
        },
        "triangle_8541": t85,
        "inset": {
            "face": fi,
            "rule": "largest exterior area (exact subtraction residual) among the R13-escaping faces whose "
                    "normal faces the plate camera (n . %s > %.2f)" % (list(VIEW_DIR), FACING_MIN),
            "vertices_mm": r6(T), "normal": r6(n), "area_mm2": round(float(areas[fi]), 5),
            "vertex_polytopes_r13": vert_polys, "candidate_order_r13": cand + rest,
            "repo_exact_r13_mm": round(repo_val, 4),
            "exterior_area_mm2": round(pick[1], 5), "exterior_pieces": len(rem),
            "exterior_z_mm": [round(float(ext_z.min()), 4), round(float(ext_z.max()), 4)],
            "camera_facing": round(pick[2], 4),
            "plane_frame": {"origin": r6(o), "e_u": r6(eu), "e_v": r6(ev)},
            "triangle_uv": r6(Tuv), "exterior_uv": ext_pieces, "window_uv": [round(w, 6) for w in win],
            "sections_r13": sections(eqs13), "sections_r13_grown": sections(eqs13, TOL),
            "sections_r14": sections(eqs14),
            "vertex_polytopes_r14": v_sd14_f, "repo_exact_r14_mm": round(repo_val14, 4),
            "residual_pieces_r14": len(T14),
        },
        "paper": {k: {"value": v, "anchor": "sections/07_case_study_r13_r14.tex " + a} for k, (v, a) in PAPER.items()},
    }
    C.assert_no_abs_paths(data, "fig05 data")
    C.write_json(OUT_JSON, data)
    np.savez(OUT_NPZ, strad13=strad13, ex13=ex13, smax13=smax, nout13=n_out, esc13=esc13,
             ext_face13=np.array([r[0] for r in rows]), ext_area13=ext_area, strad14=strad14, ex14=ex14)
    log("inset face %d (exterior %.3f mm2, facing %.3f); R14 residual pieces %d, exact %.4f"
        % (fi, pick[1], pick[2], len(T14), repo_val14))
    log("R13 sampling: faces %d, samples %d, unique %d, max %.4f@%d; exact max %.4f@%d"
        % (len(samp_faces), int(n_out.sum()), len(uniq), smax.max(), strad13[np.argmax(smax)],
           ex13.max(), strad13[np.argmax(ex13)]))
    log("wrote %s and %s" % (os.path.relpath(OUT_JSON, C.PAPER_DIR), os.path.relpath(OUT_NPZ, C.PAPER_DIR)))


if __name__ == "__main__":
    main()
