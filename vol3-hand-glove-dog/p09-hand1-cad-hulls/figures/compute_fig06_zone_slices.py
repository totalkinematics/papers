"""fig06 data: four 2D joint-space slices, exact FCL mesh contact against the GJK guard.

For every pose on a 0.5 deg grid the script records
  * fcl   - 1 when two instances on different links touch (trimesh / python-fcl
            CollisionManager on the committed STLs, the same rule as
            tests/test_clash.py::contacts), else 0;
  * guard - 1 when cad.kinematics.self_collision_free(q) refuses the pose, else 0.
Only the instances that move inside a slice are re-posed; the rest stay at the
slice's fixed pose (checked for every pose), so the contact set equals the full
70-instance check. The three repository onsets are re-found by bisection on FCL.

Run from the paper directory (environment as in _p09_common.py):
    python figures/compute_fig06_zone_slices.py                 # all slices
    python figures/compute_fig06_zone_slices.py --slices ii,i   # a subset
Slices are cached in $P09_CACHE (default: <system temp>/p09_cache); once all four
are present the script writes figures/data/fig06_zone_slices.npz and .json.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402

STEP = 0.5
ORDER = ("ii", "i", "iii", "iv")
SLICES = {
    "i": {"label": "pinky MCP x PIP", "zone": "pinky_palm",
          "x": ("pinky_mcp_flex", 0.0, 90.0), "y": ("pinky_pip_flex", 0.0, 100.0), "fixed": {}},
    "ii": {"label": "index abduction x middle abduction", "zone": "finger_adjacent",
           "x": ("index_mcp_abd", -15.0, 15.0), "y": ("middle_mcp_abd", -10.0, 10.0), "fixed": {}},
    "iii": {"label": "thumb rotation x abduction at MCP 80 deg", "zone": "thumb_palm",
            "x": ("thumb_cmc_rot", 0.0, 90.0), "y": ("thumb_cmc_abd", 0.0, 60.0),
            "fixed": {"thumb_mcp_flex": 80.0}},
    "iv": {"label": "thumb abduction x index MCP at rotation 90 deg, MCP 80 deg", "zone": "thumb_finger",
           "x": ("thumb_cmc_abd", 0.0, 60.0), "y": ("index_mcp_flex", 0.0, 90.0),
           "fixed": {"thumb_cmc_rot": 90.0, "thumb_mcp_flex": 80.0}},
}
# Repository test poses (tests/test_clash.py) lying in each slice: (x, y, expect_contact, pair or None, line)
TEST_POSES = {
    "i": [(90.0, 98.0, False, None, 172), (90.0, 98.5, True, ("palm", "pinky_distal"), 173),
          (88.0, 100.0, False, None, 174), (88.5, 100.0, True, ("palm", "pinky_distal"), 175)],
    "ii": [(-15.0, 10.0, True, ("knuckle_index", "knuckle_middle"), 178), (-7.0, 7.0, False, None, 158)],
    "iii": [(r, 18.0, False, None, 187) for r in (0.0, 15.0, 30.0, 45.0, 60.0, 75.0, 90.0)]
    + [(r, 0.0, True, ("palm", "thumb_distal"), 189) for r in (9.85, 9.95, 30.0)]
    + [(60.0, 16.0, True, ("palm", "thumb_distal"), 194), (45.0, 0.0, True, ("knuckle_index", "thumb_distal"), 195),
       (90.0, 16.0, False, None, 152)],
    "iv": [(16.0, 90.0, True, ("index_proximal", "thumb_distal"), 200), (16.0, 0.0, False, None, 152)],
}
# Onsets asserted in the repository and quoted in the paper: (slice, varying axis, fixed axis value, lo, hi, paper value)
ONSETS = [
    {"slice": "i", "name": "PIP onset at MCP 90 deg", "vary": "y", "fixed": 90.0, "bracket": (98.0, 98.5), "paper": 98.38},
    {"slice": "i", "name": "MCP onset at PIP 100 deg", "vary": "x", "fixed": 100.0, "bracket": (88.0, 88.5), "paper": 88.35},
    {"slice": "iii", "name": "rotation onset at abduction 0 deg, MCP 80 deg", "vary": "x", "fixed": 0.0,
     "bracket": (9.5, 10.0), "paper": 9.8185},
]


def axis(lo, hi):
    n = int(round((hi - lo) / STEP)) + 1
    return lo + STEP * np.arange(n)


def cache_dir():
    d = os.environ.get("P09_CACHE") or os.path.join(tempfile.gettempdir(), "p09_cache")
    os.makedirs(d, exist_ok=True)
    return d


class SliceChecker:
    """FCL contact for one slice: moving instances re-posed against a static manager."""

    def __init__(self, K, meshes, stl, link, spec):
        import trimesh
        self.K, self.link, self.spec = K, link, spec
        xs, ys = axis(*spec["x"][1:]), axis(*spec["y"][1:])
        samples = [(x, y) for x in (xs[0], xs[len(xs) // 2], xs[-1]) for y in (ys[0], ys[len(ys) // 2], ys[-1])]
        rng = np.random.default_rng(6)
        samples += [(float(rng.choice(xs)), float(rng.choice(ys))) for _ in range(24)]
        self.q0 = self.pose(xs[0], ys[0])
        T0 = K.instance_transforms(self.q0)
        moving = set()
        for x, y in samples:
            T = K.instance_transforms(self.pose(x, y))
            moving |= {n for n in T if not np.allclose(T[n], T0[n], rtol=0.0, atol=1e-12)}
        self.moving_names = sorted(moving)
        self.static_names = sorted(set(T0) - moving)
        self.static_T0 = np.stack([T0[n] for n in self.static_names])
        self.static = trimesh.collision.CollisionManager()
        self.moving = trimesh.collision.CollisionManager()
        for n in sorted(T0):
            (self.moving if n in moving else self.static).add_object(n, meshes[stl[n]], T0[n])
        _, names = self.static.in_collision_internal(return_names=True)
        bad = sorted({tuple(sorted(p)) for p in names if link[p[0]] != link[p[1]]})
        if bad:
            raise SystemExit("static set already in cross-link contact: %r" % bad)

    def pose(self, x, y):
        q = dict(self.spec["fixed"])
        q[self.spec["x"][0]] = float(x)
        q[self.spec["y"][0]] = float(y)
        return q

    def contacts(self, q):
        T = self.K.instance_transforms(q)
        drift = np.abs(np.stack([T[n] for n in self.static_names]) - self.static_T0).max()
        if drift > 1e-12:
            raise SystemExit("a static instance moved at %r (%.3g)" % (q, drift))
        for n in self.moving_names:
            self.moving.set_transform(n, T[n])
        _, n1 = self.moving.in_collision_other(self.static, return_names=True)
        _, n2 = self.moving.in_collision_internal(return_names=True)
        return sorted({tuple(sorted(p)) for p in (set(n1) | set(n2)) if self.link[p[0]] != self.link[p[1]]})


def bisect(f, a, b, tol=1e-6):
    fa, fb = f(a), f(b)
    if fa == fb:
        raise SystemExit("bracket [%g, %g] does not straddle the boundary" % (a, b))
    while b - a > tol:
        m = 0.5 * (a + b)
        if f(m) == fa:
            a = m
        else:
            b = m
    return a, b


def compute_slice(key, K, meshes, stl, link, log):
    spec = SLICES[key]
    xs, ys = axis(*spec["x"][1:]), axis(*spec["y"][1:])
    nx, ny = len(xs), len(ys)
    part = os.path.join(cache_dir(), "fig06_%s.partial.npz" % key)
    fcl = np.full((ny, nx), 255, np.uint8)
    guard = np.full((ny, nx), 255, np.uint8)
    pair_counts, out_of_zone = {}, {}
    row0 = 0
    if os.path.exists(part):
        z = np.load(part, allow_pickle=False)
        fcl, guard, row0 = z["fcl"].copy(), z["guard"].copy(), int(z["rows_done"])
        pair_counts = json.loads(str(z["pairs"]))
        out_of_zone = json.loads(str(z["ooz"]))
        log("slice %s: resuming at row %d/%d" % (key, row0, ny))
    t_build = time.time()
    chk = SliceChecker(K, meshes, stl, link, spec)
    t_build = time.time() - t_build
    log("slice %s: %d x %d poses, moving %s" % (key, nx, ny, chk.moving_names))
    t0 = time.time()
    t_fcl = t_guard = 0.0
    for iy in range(row0, ny):
        for ix in range(nx):
            q = chk.pose(xs[ix], ys[iy])
            ta = time.time()
            cs = chk.contacts(q)
            tb = time.time()
            refused = not K.self_collision_free(q)
            t_fcl += tb - ta
            t_guard += time.time() - tb
            fcl[iy, ix] = 1 if cs else 0
            guard[iy, ix] = 1 if refused else 0
            for a, b in cs:
                k = "%s|%s" % (a, b)
                pair_counts[k] = pair_counts.get(k, 0) + 1
                lp = frozenset((link[a], link[b]))
                if lp not in K._ZONE_LINK_PAIRS:
                    kk = "|".join(sorted(lp))
                    out_of_zone[kk] = out_of_zone.get(kk, 0) + 1
            if cs and not refused:
                raise SystemExit("FALSE NEGATIVE at %r: %r" % (q, cs))
        if (iy + 1) % 10 == 0 or iy + 1 == ny:
            np.savez(part, fcl=fcl, guard=guard, rows_done=iy + 1,
                     pairs=json.dumps(pair_counts), ooz=json.dumps(out_of_zone))
            done = (iy + 1 - row0) * nx
            log("slice %s: row %d/%d, %.1f ms/pose" % (key, iy + 1, ny, 1e3 * (time.time() - t0) / max(done, 1)))
    assert (fcl != 255).all() and (guard != 255).all()

    # repository test poses (exact, also off-grid)
    tests = []
    for x, y, expect, pair, line in TEST_POSES[key]:
        q = chk.pose(x, y)
        cs = chk.contacts(q)
        refused = not K.self_collision_free(q)
        ok = (bool(cs) == expect) and (pair is None or tuple(pair) in cs)
        if not ok:
            raise SystemExit("test pose %r disagrees with tests/test_clash.py:%d: %r" % (q, line, cs))
        tests.append({"x": x, "y": y, "contact": bool(cs), "pairs": [list(p) for p in cs],
                      "guard_refuses": refused, "test_line": line})

    # onsets: FCL by bisection (repository values), guard onset on the same line (recorded only)
    onsets = []
    for o in ONSETS:
        if o["slice"] != key:
            continue
        if o["vary"] == "y":
            fq = lambda v, o=o: chk.pose(o["fixed"], v)
            line_guard = guard[:, int(round((o["fixed"] - xs[0]) / STEP))]
            grid = ys
        else:
            fq = lambda v, o=o: chk.pose(v, o["fixed"])
            line_guard = guard[int(round((o["fixed"] - ys[0]) / STEP)), :]
            grid = xs
        a, b = bisect(lambda v: bool(chk.contacts(fq(v))), *o["bracket"])
        rec = {"name": o["name"], "slice": key, "fcl_onset_deg": 0.5 * (a + b), "bracket_width_deg": b - a,
               "paper_value_deg": o["paper"]}
        k = int(np.argmax(line_guard > 0))
        if line_guard[k] and k > 0:
            ga, gb = bisect(lambda v: not K.self_collision_free(fq(v)), float(grid[k - 1]), float(grid[k]))
            rec["guard_onset_deg"] = 0.5 * (ga + gb)
        onsets.append(rec)
        log("slice %s: %s FCL %.5f (paper %s)" % (key, o["name"], rec["fcl_onset_deg"], o["paper"]))

    cls = class_grid(fcl, guard)
    out = {
        "key": key, "label": spec["label"], "zone": spec["zone"],
        "x_joint": spec["x"][0], "y_joint": spec["y"][0], "fixed": spec["fixed"],
        "nx": nx, "ny": ny, "poses": nx * ny,
        "counts": {name: int((cls == i).sum()) for i, name in enumerate(("TN", "TP", "FP", "FN"))},
        "moving_instances": chk.moving_names,
        "contact_pairs": dict(sorted(pair_counts.items())),
        "out_of_zone_link_pairs": dict(sorted(out_of_zone.items())),
        "test_poses": tests, "onsets": onsets,
        "seconds": {"build": round(t_build, 2), "fcl": round(t_fcl, 1), "guard": round(t_guard, 1),
                    "wall": round(time.time() - t0, 1)},
    }
    np.savez(os.path.join(cache_dir(), "fig06_%s.npz" % key), fcl=fcl, guard=guard, xs=xs, ys=ys,
             meta=json.dumps(out))
    os.remove(part)
    del chk
    gc.collect()
    return out


def class_grid(fcl, guard):
    """0 TN (both clear), 1 TP (both contact), 2 FP (guard refuses a clear pose), 3 FN."""
    cls = np.zeros(fcl.shape, np.uint8)
    cls[(fcl == 1) & (guard == 1)] = 1
    cls[(fcl == 0) & (guard == 1)] = 2
    cls[(fcl == 1) & (guard == 0)] = 3
    return cls


def assemble(log):
    arrays, metas = {}, []
    for key in ORDER:
        z = np.load(os.path.join(cache_dir(), "fig06_%s.npz" % key), allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        arrays["%s_fcl" % key] = z["fcl"]
        arrays["%s_guard" % key] = z["guard"]
        arrays["%s_x" % key] = z["xs"]
        arrays["%s_y" % key] = z["ys"]
        metas.append(meta)
    total = sum(m["poses"] for m in metas)
    fn = sum(m["counts"]["FN"] for m in metas)
    ooz = sum(sum(m["out_of_zone_link_pairs"].values()) for m in metas)
    if total != 82684:
        raise SystemExit("expected 82684 poses, got %d" % total)
    root = C.repo()
    same = C.git("diff", "--stat", C.PAPER_COMMIT, C.RENDER_COMMIT, "--", "stl", "cad/_collision_hulls.py",
                 root=root).strip() == ""
    stl_blobs = {}
    for line in C.git("ls-tree", C.RENDER_COMMIT, "stl/", root=root).splitlines():
        meta_, path = line.split("\t")
        stl_blobs[path] = meta_.split()[2]
    os.makedirs(C.DATA_DIR, exist_ok=True)
    npz = os.path.join(C.DATA_DIR, "fig06_zone_slices.npz")
    np.savez_compressed(npz, **arrays)
    summary = {
        "schema": "p09-fig06-zone-slices/1",
        "grid_step_deg": STEP,
        "total_poses": total,
        "false_negatives": fn,
        "fcl_contacts_outside_documented_pairs": ooz,
        "classes": {"0": "TN both clear", "1": "TP both contact", "2": "FP guard refuses an FCL-clear pose",
                    "3": "FN guard accepts an FCL contact"},
        "arrays": "fig06_zone_slices.npz: <slice>_fcl and <slice>_guard are uint8 [ny, nx] "
                  "(1 = contact / refused); <slice>_x and <slice>_y are the joint axes in degrees",
        "contact_rule": "instances on different links touching (trimesh CollisionManager over python-fcl), "
                        "as tests/test_clash.py::contacts; guard = not cad.kinematics.self_collision_free(q)",
        "slices": metas,
        "geometry_identical_to_paper_commit": same,
        "sources": [
            C.repo_source("cad/kinematics.py", note="instance_transforms, self_collision_free, _ZONE_LINK_PAIRS"),
            C.repo_source("cad/_collision_hulls.py", note="outer polytopes used by the guard"),
            C.repo_source("cad/parameters.py", note="joint limits"),
            C.repo_source("stl/manifest.csv", note="55 STL files, 70 instances"),
            C.repo_source("tests/test_clash.py", note="contacts() rule L44-L48; slice test poses L152-L200"),
        ],
        "stl_blobs": stl_blobs,
        "command": C.command_for("compute_fig06_zone_slices.py"),
        "tools": C.tool_versions(extra=("fcl",)),
    }
    C.assert_no_abs_paths(summary)
    C.write_json(os.path.join(C.DATA_DIR, "fig06_zone_slices.json"), summary)
    log("wrote %s (%d poses, %d FN, %d out-of-zone contacts)" % (os.path.basename(npz), total, fn, ooz))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slices", default=",".join(ORDER))
    args = ap.parse_args()
    keys = [k for k in args.slices.split(",") if k]
    t_start = time.time()

    def log(msg):
        print("[%7.1fs] %s" % (time.time() - t_start, msg), flush=True)

    todo = [k for k in keys if not os.path.exists(os.path.join(cache_dir(), "fig06_%s.npz" % k))]
    if todo:
        import trimesh
        root = C.import_repo()
        from cad import kinematics as K
        stl = {i.name: i.stl for i in K.INSTANCES}
        link = {i.name: i.link for i in K.INSTANCES}
        meshes = {s: trimesh.load(os.path.join(root, "stl", s), force="mesh") for s in sorted(set(stl.values()))}
        log("loaded %d meshes for %d instances" % (len(meshes), len(stl)))
        for key in todo:
            meta = compute_slice(key, K, meshes, stl, link, log)
            log("slice %s done: %s, %s" % (key, meta["counts"], meta["seconds"]))
    if all(os.path.exists(os.path.join(cache_dir(), "fig06_%s.npz" % k)) for k in ORDER):
        assemble(log)


if __name__ == "__main__":
    main()
