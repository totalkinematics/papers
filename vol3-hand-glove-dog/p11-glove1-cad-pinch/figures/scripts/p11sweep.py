"""Neighbour-finger clearance sweeps for the tk2026p11 figures (Figs 5, 6, 8).

d_links and d_all follow `_min_arm_pinch` in glove1 tests/test_clash.py (R12, l.424-450): python-fcl
distances from the flexing arm's carriage, idler, link1, coupler, link2, saddle-end link2 barrel and the
two pushrod arm balls and barrels (d_links), plus its saddle ball (d_all), to the three circumscribed
capsules of the neighbour finger. The same definition is applied at every revision; R10 and R11 have no
finger_link2_barrel_local(), so their barrel sits untilted in the link2 frame, as in their pinch().

Usage (from the paper folder, env as in p11common.ENV_NOTE):
    python3 -B figures/scripts/p11sweep.py panel --rev r11 --size M --fam F4 --pip 100 --nb-mcp -10 --nb-pip 0
    python3 -B figures/scripts/p11sweep.py pinky --rev r12 --size M
    python3 -B figures/scripts/p11sweep.py all --jobs 12
"""
import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p11common as pc  # noqa: E402
import p11geom as G  # noqa: E402

SWEEPDIR = pc.DATADIR / "sweeps"
SEGS = ("proximal", "middle", "distal")
ARM_PARTS = ("carriage", "idler", "link1", "coupler", "link2")

# family: flexing finger, neighbour, neighbour sign (test_clash l.454-459), inward sign of the flexing
# finger's abduction (toward the middle finger), the far outer finger and its splay (test_clash l.469-470)
FAMILIES = {
    "F1": dict(flex="index", nb="middle", nb_sign=+1.0, inward=-1.0, other="ring", other_abd=-15.0),
    "F2": dict(flex="middle", nb="index", nb_sign=-1.0, inward=+1.0, other="ring", other_abd=-15.0),
    "F3": dict(flex="middle", nb="ring", nb_sign=+1.0, inward=-1.0, other="index", other_abd=15.0),
    "F4": dict(flex="ring", nb="middle", nb_sign=-1.0, inward=+1.0, other="index", other_abd=15.0),
}
MCP_GRID = np.round(np.arange(-10.0, 90.0 + 1e-9, 1.0), 6)  # 101 columns, 1 deg
ABD_GRID = np.round(np.arange(0.0, 15.0 + 1e-9, 0.25), 6)  # 61 rows, 0.25 deg
BISECT_TOL = 1e-4  # deg, as in the Fig 5 caption

STATUS = {0: "ok", 1: "beyond abduction taper", 2: "no feasible neighbour placement",
          3: "outside HAND_RANGE", 4: "outside firmware joint box", 5: "infeasible (rider through a digit)"}

# Recorded witnesses: q exactly as in glove1 tests/test_clash.py l.385-406 at R12 (9564dd1), plus the
# middle-PIP-30 posture of sections/05 l.55 and sections/09 l.31.
WITNESSES = {
    # R10 corners: the ES-refined R10 witness postures (middle adducted to contact, hand_gap 0+), which carry
    # the recorded 1.5669 / 1.8009 mm; the fixed-number `_simple` postures of l.386 / l.393 sit higher.
    "r10_M_F4_es": dict(size="M", fam="F4", label="R10 corner", q={
        "index_abd": 1.4056, "index_mcp": 3.1631, "index_pip": 1.2289,
        "middle_abd": -4.339, "middle_mcp": 10.1778, "middle_pip": 10.8334,
        "ring_abd": 0.0, "ring_mcp": 90.0, "ring_pip": 100.0},
        src="tests/test_clash.py l.387-391 (R12 9564dd1); sections/04 l.44, sections/09 l.11 and l.24"),
    "r10_M_F1_es": dict(size="M", fam="F1", label="R10 index corner", q={
        "index_abd": 0.0, "index_mcp": 90.0, "index_pip": 100.0,
        "middle_abd": 3.6608, "middle_mcp": 1.4350, "middle_pip": 6.8847,
        "ring_abd": 3.2323, "ring_mcp": 0.1600, "ring_pip": 1.4754},
        src="tests/test_clash.py l.394-398 (R12 9564dd1); sections/09 l.11 and l.25"),
    "r11_M_F4_simple": dict(size="M", fam="F4", label="M_F4_simple", q={
        "middle_abd": -0.5, "middle_mcp": -10.0, "middle_pip": 0.0, "ring_abd": 6.0, "ring_mcp": 50.0, "ring_pip": 100.0},
        src="tests/test_clash.py l.401 (R12 9564dd1); sections/04 l.77 caption"),
    "r11_M_F4_min": dict(size="M", fam="F4", label="M_F4_min", q={
        "ring_abd": 7.35, "ring_mcp": 45.5, "ring_pip": 100.0, "middle_abd": 0.44033, "middle_mcp": -10.0,
        "middle_pip": 0.0, "index_abd": 15.0},
        src="tests/test_clash.py l.402 (R12 9564dd1); sections/06 l.24"),
    "r11_M_F1_min": dict(size="M", fam="F1", label="M_F1_min", q={
        "index_abd": -7.05, "index_mcp": 46.5, "index_pip": 100.0, "middle_abd": -0.7835, "middle_mcp": -10.0,
        "middle_pip": 0.0, "ring_abd": -15.0},
        src="tests/test_clash.py l.403 (R12 9564dd1); sections/06 l.24"),
    "r11_L_F1_min": dict(size="L", fam="F1", label="L_F1_min", q={
        "index_abd": -8.1, "index_mcp": 43.0, "index_pip": 100.0, "middle_abd": -2.0628, "middle_mcp": -10.0,
        "middle_pip": 0.0, "ring_abd": -15.0},
        src="tests/test_clash.py l.404 (R12 9564dd1); sections/06 l.24"),
    "r12_M_F4_barrel": dict(size="M", fam="F4", label="R12_F4_barrel", q={
        "ring_abd": 15.0, "ring_mcp": 20.0, "ring_pip": 100.0, "middle_mcp": 0.0, "middle_pip": 20.0,
        "index_abd": 15.0, "middle_abd": 8.515625},
        src="tests/test_clash.py l.406 (R12 9564dd1); sections/05 l.55, sections/09 l.30"),
    "r12_M_F4_pip30": dict(size="M", fam="F4", label="R12_F4_pip30", q={
        "index_abd": 15.0, "middle_abd": 8.517, "middle_mcp": 0.165, "middle_pip": 30.012,
        "ring_abd": 15.0, "ring_mcp": 19.995, "ring_pip": 99.976},
        src="R12 Reviewer A report, finding R12-2, l.77 (audit folder 2026-12-07-tk-full-audit); "
            "sections/05 l.55, sections/09 l.31 ('same as R12_F4_barrel with middle PIP 30')"),
}


def taper(mcp):
    return float(np.clip((70.0 - mcp) / 50.0, 0.0, 1.0))


class Evaluator:
    """One glove1 revision and hand size; python-fcl clearances between an arm and a neighbour finger."""

    def __init__(self, rev, size):
        import trimesh
        self.R = pc.use_revision(rev)
        self.A, self.C, self.K, self.P = self.R.A, self.R.C, self.R.K, self.R.P
        self.rev, self.size = rev, size
        t0 = time.time()
        self.scene = self.C.Scene(size)
        self.build_s = time.time() - t0
        self.nb_mgrs = {}
        for ff in ("index", "middle", "ring", "pinky"):
            mgr = trimesh.collision.CollisionManager()
            for seg in SEGS:
                mgr.add_object(f"{ff}_{seg}", self.scene._hand_caps[f"{ff}_{seg}"])
            self.nb_mgrs[ff] = mgr
        self.has_tilt = hasattr(self.C, "finger_link2_barrel_local")
        self._tri_cache = {}
        self._arm_mgrs = {}

    # --- geometry of the flexing arm -------------------------------------------------------------
    def barrel_local(self, f):
        return self.C.finger_link2_barrel_local(f) if self.has_tilt else np.eye(4)

    def link_items(self, q, f_flex, barrel_local=None):
        s, K, C = self.scene, self.K, self.C
        poses = s.pose(q)
        frames = s._last_frames
        rods = self.A.rods(self.size, q)
        bl = self.barrel_local(f_flex) if barrel_local is None else barrel_local
        items = [(f"{f_flex}_{p}", "mesh", s.meshes[f"{f_flex}_{p}"], poses[f"{f_flex}_{p}"]) for p in ARM_PARTS]
        items.append((f"{f_flex}_link2_barrel", "link2_barrel", s._finger_link2_barrel, frames[f"{f_flex}_link2"] @ bl))
        for row in "BC":
            p0, p1 = rods[f"{f_flex}_rod_{row}"]
            items.append((f"{f_flex}_rod_{row}_arm", "ball", s.ball, K.trans(*p1)))
            items.append((f"{f_flex}_rod_{row}_arm_barrel", "rod_barrel", s._rod_barrel_unit, C._rod_barrel_xform(p1, p0)))
        ball = (f"{f_flex}_saddle_ball", "ball", s.ball, K.trans(*s.saddle_balls(q)[f_flex]))
        return items, ball, poses

    def _set_nb(self, q, f_nb):
        caps = self.A.hand_capsules(self.size, q)
        hmgr = self.nb_mgrs[f_nb]
        for seg in SEGS:
            h = f"{f_nb}_{seg}"
            hmgr.set_transform(h, self.C._capsule_xform(*caps[h][:2]))
        return hmgr, caps

    def dist(self, q, f_flex, f_nb, data=False, barrel_local=None):
        """python-fcl d_links and d_all (mm) with the argmin body and neighbour segment.

        Same pairs as test_clash._min_arm_pinch (min over min_distance_single per body), evaluated as one
        manager-to-manager query so the BVHs are built once per arm rather than once per call.
        """
        hmgr, caps = self._set_nb(q, f_nb)
        items, ball, _ = self.link_items(q, f_flex, barrel_local)
        mgr, bmgr = self._arm_mgr(f_flex)
        for name, kind, mesh, xf in items:
            mgr.set_transform(name, xf)
        bmgr.set_transform(ball[0], ball[3])
        rec = {}
        if data:
            d, names, dd = mgr.min_distance_other(hmgr, return_names=True, return_data=True)
            rec["link_points"] = [np.round(np.asarray(dd.point(names[0]), float), 4).tolist(),
                                  np.round(np.asarray(dd.point(names[1]), float), 4).tolist()]
            db, bnames, bdd = bmgr.min_distance_other(hmgr, return_names=True, return_data=True)
            rec["ball_points"] = [np.round(np.asarray(bdd.point(bnames[0]), float), 4).tolist(),
                                  np.round(np.asarray(bdd.point(bnames[1]), float), 4).tolist()]
        else:
            d, names = mgr.min_distance_other(hmgr, return_names=True)
            db, bnames = bmgr.min_distance_other(hmgr, return_names=True)
        rec.update(d_links=float(d), link_item=names[0], link_seg=names[1], d_ball=float(db), ball_seg=bnames[1])
        rec["d_all"] = min(rec["d_links"], rec["d_ball"])
        return rec

    def dist_single(self, q, f_flex, f_nb, barrel_local=None):
        """Reference implementation, line for line test_clash._min_arm_pinch (slow: BVH per call)."""
        hmgr, caps = self._set_nb(q, f_nb)
        items, ball, _ = self.link_items(q, f_flex, barrel_local)
        d_links = min(float(hmgr.min_distance_single(m, xf)) for _, _, m, xf in items)
        d_ball = float(hmgr.min_distance_single(ball[2], ball[3]))
        return min(d_links, d_ball), d_links

    def _arm_mgr(self, f):
        if f not in self._arm_mgrs:
            import trimesh
            s = self.scene
            m = trimesh.collision.CollisionManager()
            for p in ARM_PARTS:
                m.add_object(f"{f}_{p}", s.meshes[f"{f}_{p}"])
            m.add_object(f"{f}_link2_barrel", s._finger_link2_barrel)
            for row in "BC":
                m.add_object(f"{f}_rod_{row}_arm", s.ball)
                m.add_object(f"{f}_rod_{row}_arm_barrel", s._rod_barrel_unit)
            b = trimesh.collision.CollisionManager()
            b.add_object(f"{f}_saddle_ball", s.ball)
            self._arm_mgrs[f] = (m, b)
        return self._arm_mgrs[f]

    def exact(self, q, f_flex, f_nb, barrel_local=None):
        """Exact clearances to the smooth neighbour capsules: every link body against every segment."""
        P, C = self.P, self.C
        caps = self.A.hand_capsules(self.size, q)
        items, ball, _ = self.link_items(q, f_flex, barrel_local)
        rows = []
        for name, kind, mesh, xf in items + [ball]:
            best = (math.inf, None, None, None)
            for seg in SEGS:
                h = f"{f_nb}_{seg}"
                p0, p1, r = caps[h]
                p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
                if kind == "mesh":
                    tris = self._posed_tris(name, mesh, xf)
                    d, ps, pm = G.segment_triangles_distance(p0, p1, tris)
                    u = (pm - ps) / max(np.linalg.norm(pm - ps), 1e-12)
                    d, a_pt, b_pt = d - r, ps + r * u, pm
                elif kind == "ball":
                    c = xf[:3, 3]
                    dc, ps = G.point_segment_distance(c, p0, p1)
                    u = (c - ps) / max(float(dc), 1e-12)
                    d, a_pt, b_pt = float(dc) - r - P.BALL_LINK_D / 2.0, ps + r * u, c - P.BALL_LINK_D / 2.0 * u
                else:
                    z0, z1 = (self.scene._finger_barrel_z if kind == "link2_barrel"
                              else (P.BALL_LINK_D / 2.0, P.BALL_LINK_STEM_LEN))
                    inv = np.linalg.inv(xf)
                    lp0, lp1 = G.transform_points(inv, p0), G.transform_points(inv, p1)
                    d = float(C._segment_z_cyl_gap(lp0, lp1, r, z0, z1, P.BALL_LINK_BARREL_D / 2.0))
                    a_pt = b_pt = None
                if d < best[0]:
                    best = (float(d), h, a_pt, b_pt)
            rows.append({"item": name, "kind": kind, "d": best[0], "seg": best[1],
                         "pt_capsule": None if best[2] is None else np.round(best[2], 4).tolist(),
                         "pt_body": None if best[3] is None else np.round(best[3], 4).tolist()})
        links = [r for r in rows if r["item"] != ball[0]]
        lmin = min(links, key=lambda r: r["d"])
        bmin = [r for r in rows if r["item"] == ball[0]][0]
        return {"d_links": lmin["d"], "link_item": lmin["item"], "link_seg": lmin["seg"],
                "d_all": min(lmin["d"], bmin["d"]), "d_ball": bmin["d"], "rows": rows}

    def _posed_tris(self, name, mesh, xf):
        key = (name, xf.tobytes())
        if key not in self._tri_cache:
            if len(self._tri_cache) > 64:
                self._tri_cache.clear()
            self._tri_cache[key] = np.asarray(mesh.triangles, float) @ xf[:3, :3].T + xf[:3, 3]
        return self._tri_cache[key]

    # --- admissibility -----------------------------------------------------------------------------
    def bisect_nb(self, base, f_nb, nb_sign, tol=BISECT_TOL):
        """Neighbour abduction from its away limit toward the flexing finger until hand_gap -> 0+."""
        lo, hi = self.K.abd_range(f_nb, float(base.get(f"{f_nb}_mcp", 0.0)))
        away, toward = (lo, hi) if nb_sign > 0 else (hi, lo)

        def gap(a):
            return self.C.hand_gap(self.size, {**base, f"{f_nb}_abd": a})

        if gap(away) < 0:
            return None, 0
        if gap(toward) >= 0:
            return float(toward), 0
        a_ok, a_bad, n = away, toward, 0
        while abs(a_bad - a_ok) > tol and n < 60:
            mid = 0.5 * (a_ok + a_bad)
            if gap(mid) >= 0:
                a_ok = mid
            else:
                a_bad = mid
            n += 1
        return float(a_ok), n

    def classify(self, q):
        C = self.C
        if not C.in_hand_range(q):
            return 3
        if not C.in_firmware_limits(self.size, q):
            return 4
        if not self.scene.feasible(q):
            return 5
        return 0

    def base_q(self, fam, mcp, a, pip, nb_mcp, nb_pip):
        F = FAMILIES[fam]
        return {f"{F['flex']}_abd": F["inward"] * a, f"{F['flex']}_mcp": mcp, f"{F['flex']}_pip": pip,
                f"{F['nb']}_mcp": nb_mcp, f"{F['nb']}_pip": nb_pip, f"{F['other']}_abd": F["other_abd"]}

    def cell(self, fam, mcp, a, pip, nb_mcp, nb_pip, data=False):
        F = FAMILIES[fam]
        lo, hi = self.K.abd_range(F["flex"], mcp)
        if not (lo - 1e-9 <= F["inward"] * a <= hi + 1e-9):
            return {"status": 1}
        base = self.base_q(fam, mcp, a, pip, nb_mcp, nb_pip)
        a_nb, n = self.bisect_nb(base, F["nb"], F["nb_sign"])
        if a_nb is None:
            return {"status": 2}
        q = {**base, f"{F['nb']}_abd": a_nb}
        st = self.classify(q)
        out = {"status": st, "nb_abd": a_nb, "q": q, "halvings": n}
        if st == 0:
            out.update(self.dist(q, F["flex"], F["nb"], data=data))
        return out


def panel_tag(rev, size, fam, pip, nb_mcp, nb_pip):
    return "%s_%s_%s_pip%d_nbmcp%+d_nbpip%d" % (rev, size, fam, round(pip), round(nb_mcp), round(nb_pip))


def run_panel(rev, size, fam, pip, nb_mcp, nb_pip, refine=True, log=print):
    ev = Evaluator(rev, size)
    F = FAMILIES[fam]
    nm, na = len(MCP_GRID), len(ABD_GRID)
    d_links = np.full((na, nm), np.nan)
    d_all = np.full((na, nm), np.nan)
    status = np.zeros((na, nm), np.int8)
    nb_abd = np.full((na, nm), np.nan)
    item_names, seg_names = [], []
    item_idx = np.full((na, nm), -1, np.int16)
    seg_idx = np.full((na, nm), -1, np.int16)
    t0 = time.time()
    for j, mcp in enumerate(MCP_GRID):
        for i, a in enumerate(ABD_GRID):
            c = ev.cell(fam, float(mcp), float(a), pip, nb_mcp, nb_pip)
            status[i, j] = c["status"]
            if "nb_abd" in c:
                nb_abd[i, j] = c["nb_abd"]
            if c["status"] == 0:
                d_links[i, j] = c["d_links"]
                d_all[i, j] = c["d_all"]
                for lst, arr, key in ((item_names, item_idx, "link_item"), (seg_names, seg_idx, "link_seg")):
                    if c[key] not in lst:
                        lst.append(c[key])
                    arr[i, j] = lst.index(c[key])
        if j % 10 == 0:
            log("  %s mcp %+5.1f  %.0fs" % (panel_tag(rev, size, fam, pip, nb_mcp, nb_pip), mcp, time.time() - t0))
    sweep_s = time.time() - t0
    meta = {"rev": rev, "commit": pc.COMMITS[rev], "size": size, "family": fam, "flex": F["flex"], "nb": F["nb"],
            "flex_pip": pip, "nb_mcp": nb_mcp, "nb_pip": nb_pip, "other": F["other"], "other_abd": F["other_abd"],
            "thumb": "HAND_HOME", "bisect_tol_deg": BISECT_TOL, "grid": {"mcp": [-10, 90, 1.0], "abd": [0, 15, 0.25]},
            "status_codes": STATUS, "items": item_names, "segs": seg_names,
            "counts": {STATUS[k]: int((status == k).sum()) for k in STATUS},
            "sweep_seconds": round(sweep_s, 1), "scene_build_seconds": round(ev.build_s, 1)}
    ok = status == 0
    if ok.any():
        k = np.nanargmin(np.where(ok, d_links, np.inf))
        i, j = np.unravel_index(k, d_links.shape)
        meta["grid_min"] = {"d_links": float(d_links[i, j]), "mcp": float(MCP_GRID[j]), "abd_inward": float(ABD_GRID[i]),
                            "nb_abd": float(nb_abd[i, j]), "item": item_names[item_idx[i, j]], "seg": seg_names[seg_idx[i, j]]}
        k2 = np.nanargmin(np.where(ok, d_all, np.inf))
        i2, j2 = np.unravel_index(k2, d_all.shape)
        meta["grid_min_all"] = {"d_all": float(d_all[i2, j2]), "mcp": float(MCP_GRID[j2]), "abd_inward": float(ABD_GRID[i2])}
        if refine:
            meta["refined"] = refine_min(ev, fam, pip, nb_mcp, nb_pip, d_links, ok, log=log)
    return ev, dict(d_links=d_links, d_all=d_all, status=status, nb_abd=nb_abd, item_idx=item_idx, seg_idx=seg_idx), meta


def refine_min(ev, fam, pip, nb_mcp, nb_pip, d_links, ok, n_starts=5, log=print):
    """Projected bounded Nelder-Mead over (mcp, inward abd) from the lowest grid cells, then exact re-certification."""
    from scipy.optimize import minimize
    F = FAMILIES[fam]
    order = np.argsort(np.where(ok, d_links, np.inf), axis=None)[:n_starts]
    cache = {}

    def project(x):
        mcp = float(np.clip(x[0], -10.0, 90.0))
        a = float(np.clip(x[1], 0.0, 15.0 * taper(mcp)))
        return mcp, a

    def obj(x):
        mcp, a = project(x)
        key = (round(mcp, 6), round(a, 6))
        if key not in cache:
            c = ev.cell(fam, mcp, a, pip, nb_mcp, nb_pip)
            cache[key] = (c["d_links"] if c["status"] == 0 else 1e3, c)
        return cache[key][0]

    best = None
    starts = []
    for k in order:
        i, j = np.unravel_index(k, d_links.shape)
        x0 = np.array([MCP_GRID[j], ABD_GRID[i]], float)
        simplex = np.array([x0, x0 + [1.0, 0.0], x0 + [0.0, 0.25]])
        res = minimize(obj, x0, method="Nelder-Mead",
                       options={"initial_simplex": simplex, "xatol": 1e-3, "fatol": 1e-5, "maxfev": 90})
        mcp, a = project(res.x)
        val = obj([mcp, a])
        starts.append({"start": x0.tolist(), "mcp": mcp, "abd_inward": a, "d_links": val, "nfev": int(res.nfev)})
        if best is None or val < best[0]:
            best = (val, mcp, a)
    val, mcp, a = best
    c = ev.cell(fam, mcp, a, pip, nb_mcp, nb_pip, data=True)
    ex = ev.exact(c["q"], F["flex"], F["nb"])
    log("  refined %s: fcl %.4f exact %.4f at mcp %.3f abd %.4f" % (fam, c["d_links"], ex["d_links"], mcp, a))
    return {"mcp": mcp, "abd_inward": a, "nb_abd": c["nb_abd"], "q": c["q"],
            "d_links_fcl": c["d_links"], "d_all_fcl": c["d_all"], "item": c["link_item"], "seg": c["link_seg"],
            "link_points": c.get("link_points"), "d_links_exact": ex["d_links"], "d_all_exact": ex["d_all"],
            "exact_item": ex["link_item"], "exact_seg": ex["link_seg"], "starts": starts,
            "method": "projected bounded Nelder-Mead from the 5 lowest grid cells; exact re-certification"}


def save_panel(tag, arrays, meta):
    SWEEPDIR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(SWEEPDIR / ("%s.npz" % tag), mcp=MCP_GRID, abd=ABD_GRID, **arrays)
    pc.dump_json(SWEEPDIR / ("%s.json" % tag), meta)


# --- ring arm vs little finger -----------------------------------------------------------------------
PINKY_GRID = {"abd": np.arange(-15.0, 15.0 + 1e-9, 1.0), "mcp": np.arange(-10.0, 90.0 + 1e-9, 5.0),
              "pip": np.arange(0.0, 100.0 + 1e-9, 10.0)}


def run_pinky(rev, size, log=print):
    """Ring arm vs pinky over ring (abd, mcp, pip); the pinky follows the ring in the hand model."""
    ev = Evaluator(rev, size)
    rows = []
    t0 = time.time()
    for pip in PINKY_GRID["pip"]:
        for mcp in PINKY_GRID["mcp"]:
            lo, hi = ev.K.abd_range("ring", float(mcp))
            for a in PINKY_GRID["abd"]:
                if not (lo - 1e-9 <= a <= hi + 1e-9):
                    continue
                base = {"ring_abd": float(a), "ring_mcp": float(mcp), "ring_pip": float(pip),
                        "index_abd": 15.0, "middle_abd": 0.0}
                # keep the middle finger clear of an inward-abducted ring: bisect it away from the ring
                a_nb, _ = ev.bisect_nb({**base}, "middle", -1.0)
                if a_nb is None:
                    continue
                q = {**base, "middle_abd": a_nb}
                st = ev.classify(q)
                if st != 0:
                    continue
                r = ev.dist(q, "ring", "pinky")
                rows.append([float(a), float(mcp), float(pip), a_nb, r["d_links"], r["d_all"], r["link_item"], r["link_seg"]])
        log("  pinky %s %s pip %3d  %d rows  %.0fs" % (rev, size, pip, len(rows), time.time() - t0))
    d = np.array([r[4] for r in rows])
    k = int(d.argmin())
    best = rows[k]
    c = {"ring_abd": best[0], "ring_mcp": best[1], "ring_pip": best[2], "index_abd": 15.0, "middle_abd": best[3]}
    ex = ev.exact(c, "ring", "pinky")
    meta = {"rev": rev, "commit": pc.COMMITS[rev], "size": size, "pair": "ring arm vs pinky capsules",
            "grid": {k2: [float(v[0]), float(v[-1]), float(v[1] - v[0])] for k2, v in PINKY_GRID.items()},
            "held": "index abd +15; middle MCP 0, PIP 0, abd bisected away from the ring to hand_gap -> 0+ when needed; "
                    "thumb HAND_HOME; pinky follows the ring (hand model)",
            "n_admissible": len(rows), "min_links_fcl": float(d.min()), "min_all_fcl": float(min(r[5] for r in rows)),
            "argmin": {"ring_abd": best[0], "ring_mcp": best[1], "ring_pip": best[2], "item": best[6], "seg": best[7]},
            "min_links_exact": ex["d_links"], "min_all_exact": ex["d_all"], "seconds": round(time.time() - t0, 1)}
    SWEEPDIR.mkdir(parents=True, exist_ok=True)
    cols = ["ring_abd", "ring_mcp", "ring_pip", "middle_abd", "d_links", "d_all", "item", "seg"]
    with open(SWEEPDIR / ("pinky_%s_%s.csv" % (rev, size)), "w", encoding="utf-8") as fh:
        fh.write(",".join(cols) + "\n")
        for r in rows:
            fh.write("%.2f,%.2f,%.2f,%.6f,%.5f,%.5f,%s,%s\n" % tuple(r))
    pc.dump_json(SWEEPDIR / ("pinky_%s_%s.json" % (rev, size)), meta)
    return meta


# --- job list ------------------------------------------------------------------------------------------
def all_jobs():
    jobs = []
    for rev in ("r11", "r12"):
        for size in ("M", "L"):
            for fam in ("F1", "F4"):
                jobs.append(["panel", "--rev", rev, "--size", size, "--fam", fam, "--pip", "100", "--nb-mcp", "-10", "--nb-pip", "0"])
    for rev in ("r11", "r12"):
        for fam in ("F1", "F4"):
            for pip in ("60", "80"):
                jobs.append(["panel", "--rev", rev, "--size", "M", "--fam", fam, "--pip", pip, "--nb-mcp", "-10", "--nb-pip", "0"])
    for nbm, nbp in (("0", "20"), ("20", "20"), ("0", "30")):
        jobs.append(["panel", "--rev", "r12", "--size", "M", "--fam", "F4", "--pip", "100", "--nb-mcp", nbm, "--nb-pip", nbp])
    for rev in ("r11", "r12"):
        for size in ("M", "L"):
            jobs.append(["pinky", "--rev", rev, "--size", size])
    return jobs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("panel")
    p.add_argument("--rev", required=True)
    p.add_argument("--size", required=True)
    p.add_argument("--fam", required=True)
    p.add_argument("--pip", type=float, default=100.0)
    p.add_argument("--nb-mcp", type=float, default=-10.0)
    p.add_argument("--nb-pip", type=float, default=0.0)
    p.add_argument("--no-refine", action="store_true")
    p2 = sub.add_parser("pinky")
    p2.add_argument("--rev", required=True)
    p2.add_argument("--size", required=True)
    p3 = sub.add_parser("all")
    p3.add_argument("--jobs", type=int, default=12)
    p3.add_argument("--skip-existing", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "panel":
        tag = panel_tag(a.rev, a.size, a.fam, a.pip, a.nb_mcp, a.nb_pip)
        _, arrays, meta = run_panel(a.rev, a.size, a.fam, a.pip, a.nb_mcp, a.nb_pip, refine=not a.no_refine,
                                    log=lambda s: print(s, flush=True))
        save_panel(tag, arrays, meta)
        print("saved", tag, json.dumps(meta.get("refined", {}).get("d_links_fcl")), flush=True)
    elif a.cmd == "pinky":
        meta = run_pinky(a.rev, a.size, log=lambda s: print(s, flush=True))
        print("saved pinky", a.rev, a.size, meta["min_links_fcl"], flush=True)
    else:
        jobs = all_jobs()
        if a.skip_existing:
            def done(j):
                if j[0] == "pinky":
                    return (SWEEPDIR / ("pinky_%s_%s.json" % (j[2], j[4]))).exists()
                tag = panel_tag(j[2], j[4], j[6], float(j[8]), float(j[10]), float(j[12]))
                return (SWEEPDIR / ("%s.json" % tag)).exists()
            jobs = [j for j in jobs if not done(j)]
        running = []
        # logs stay outside figures/ (tracebacks can carry machine paths)
        import tempfile
        logdir = Path(os.environ.get("P11_LOG_DIR") or Path(tempfile.gettempdir()) / "p11_sweep_logs")
        logdir.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        while jobs or running:
            while jobs and len(running) < a.jobs:
                j = jobs.pop(0)
                name = "_".join(x.lstrip("-") for x in j)
                fh = open(logdir / ("%s.log" % name), "w")
                running.append((subprocess.Popen([sys.executable, "-B", __file__] + j, stdout=fh, stderr=subprocess.STDOUT,
                                                 env=os.environ.copy()), fh, name))
                print("start", name, flush=True)
            time.sleep(2.0)
            for r in list(running):
                if r[0].poll() is not None:
                    r[1].close()
                    running.remove(r)
                    print("done %-60s rc=%d  t=%.0fs" % (r[2], r[0].returncode, time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
