"""fig08 data: OCCT B-Rep clearance of the J16 pitch-lug crimp stack to wrist_hand_mount over J17 yaw.

The lug stack (washer pair, #2 crimp envelope, trimmed wire stub) is built exactly as in
tests/test_audit_20261207_cad.py::test_r12_neon_r11_1_ferrule_tail_trim_pip_and_j16_lug_clearance
(paper pin 764b939, L3809-L3970; the R16 test at f8315ea builds the same solids with the
washer thickness as a parameter). Distances are BRepExtrema_DistShapeShape values against
wrist_hand_mount rotated about +Y by each of the 101 yaw angles (-25..25 deg, 0.5 deg).
The distance to a union of solids is the minimum over its members, so the washer, crimp
and stub are measured separately and the fused stack is re-measured at every reported
minimum as a cross-check (the R16 test does the same).

Envelopes: nominal 2.3 x 1.5 stadium (rot 0), round 2.2, 3.0 x 0.8 stadium over rot
0..175 deg in 5 deg steps (the full [0, 180) period), circumscribed 3.0 cylinder,
3.0 x 2.2 box at the test's sampled rotations 0 / 90 / 150 deg, 2.98 x 2.18 box at 0 / 90 deg,
and untrimmed 3.0 / 3.5 mm stubs on the round crimp. Washer stacks: 1.00 mm (nominal) and
1.15 mm (largest Stage-0 accepted pair).

Run from the paper directory (environment as in _p09_common.py):
    python figures/compute_fig08_j16_sweep.py
Writes figures/data/fig08_j16_sweep.npz, fig08_j16_sweep.json and fig08_section.json.
"""

from __future__ import annotations

import gc
import math
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402

WASHERS = (1.00, 1.15)
SIDES = (1, -1)
STADIUM_ROTS = tuple(range(0, 180, 5))
RECT_ROTS = (0, 90, 150)
RECT298_ROTS = (0, 90)
# Paper values (sections/06_verification.tex, Table tab07_j16_sweep): (1.00 stack, 1.15 stack, bracket)
PAPER = {
    "nominal": (1.3675, 1.2699, (1.36, 1.38)),
    "stadium_full": (1.1783, 1.0816, (1.17, 1.19)),
    "rect298_r0": (1.0292, None, (1.02, 1.04)),
    "rect_r0": (1.0186, 0.9234, (1.01, 1.03)),
    "rect_r90": (0.9121, 0.8158, (0.90, 0.93)),
    "rect_r150": (0.9089, 0.8119, (0.90, 0.93)),
}


def wkey(w):
    return "w%03d" % int(round(100 * w))


def skey(s):
    return "sp1" if s > 0 else "sm1"


def main():
    t_start = time.time()

    def log(msg):
        print("[%7.1fs] %s" % (time.time() - t_start, msg), flush=True)

    C.import_repo()
    import cadquery as cq
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    from cad import parameters as P
    from cad import wrist as W

    def bdist(a, b):
        return BRepExtrema_DistShapeShape(a.val().wrapped, b.val().wrapped).Value()

    xc = P.WRIST_PITCH_ANCHOR_X
    _, a_anchor, a1 = P.WRIST_SECTOR_DEG
    t = math.radians(a_anchor)
    end = W.SECTOR_R * math.tan(math.radians(a1 - a_anchor))
    start_face = end - P.SPOOL_SEAT_DEPTH
    wide, thick = P.WRIST_FERRULE_SEAT
    crimp2_len = thick
    j17 = P.JOINT_BY_NAME["wrist_yaw"]
    yaws = [j17.lo + 0.5 * i for i in range(int(round((j17.hi - j17.lo) / 0.5)) + 1)]
    assert len(yaws) == 101 and yaws[0] == j17.lo and yaws[-1] == j17.hi
    hm = W.wrist_hand_mount()
    hm_rot = [hm.rotate((0, 0, 0), (0, 1, 0), yaw) for yaw in yaws]
    log("hand mount built and rotated to %d yaws" % len(yaws))

    def frame(s, washer_t):
        tangent = (0.0, -s * math.sin(t), math.cos(t))
        face_o = (xc, s * W.SECTOR_R * math.cos(t) + start_face * tangent[1],
                  W.SECTOR_R * math.sin(t) + start_face * tangent[2])
        p1_o = tuple(face_o[i] + washer_t * tangent[i] for i in range(3))
        p2_o = tuple(face_o[i] + (washer_t + crimp2_len) * tangent[i] for i in range(3))
        return tangent, face_o, p1_o, p2_o

    def washer_solid(s, washer_t):
        tangent, face_o, _, _ = frame(s, washer_t)
        return cq.Workplane(cq.Plane(origin=face_o, xDir=(1, 0, 0), normal=tangent)) \
            .circle(P.WRIST_WASHER_OD / 2).extrude(washer_t)

    def stub_solid(s, washer_t, stub_len):
        tangent, _, _, p2_o = frame(s, washer_t)
        return cq.Workplane(cq.Plane(origin=p2_o, xDir=(1, 0, 0), normal=tangent)) \
            .circle(P.WRIST_TENDON_WIRE_DIAMETER / 2).extrude(stub_len)

    def crimp_solid(s, washer_t, kind, rot_deg=0.0):
        tangent, _, p1_o, _ = frame(s, washer_t)
        p1 = cq.Plane(origin=p1_o, xDir=(1, 0, 0), normal=tangent)
        if kind == "round_2.2":
            return cq.Workplane(p1).circle(2.2 / 2).extrude(crimp2_len)
        if kind == "nom_flat":
            return cq.Workplane(p1).slot2D(2.3, 1.5, rot_deg).extrude(crimp2_len)
        if kind == "stadium_3.0x0.8":
            return cq.Workplane(p1).slot2D(3.0, 0.8, rot_deg).extrude(crimp2_len)
        if kind == "cyl_3.0":
            return cq.Workplane(p1).circle(3.0 / 2).extrude(crimp2_len)
        if kind == "rect_3.0x2.2":
            return cq.Workplane(p1).transformed(rotate=(0, 0, rot_deg)).rect(wide, thick).extrude(crimp2_len)
        if kind == "rect_2.98x2.18":
            return cq.Workplane(p1).transformed(rotate=(0, 0, rot_deg)).rect(wide - 0.02, thick - 0.02) \
                .extrude(crimp2_len)
        raise ValueError(kind)

    def sweep(solid):
        return np.array([bdist(solid, h) for h in hm_rot])

    arrays = {"yaw_deg": np.array(yaws)}
    crimp_jobs = [("nom_flat", 0)] + [("round_2.2", 0), ("cyl_3.0", 0)] \
        + [("stadium_3.0x0.8", r) for r in STADIUM_ROTS] \
        + [("rect_3.0x2.2", r) for r in RECT_ROTS] + [("rect_2.98x2.18", r) for r in RECT298_ROTS]
    t_calls = 0
    for w in WASHERS:
        for s in SIDES:
            pre = "%s_%s" % (wkey(w), skey(s))
            arrays[pre + "_washer"] = sweep(washer_solid(s, w))
            arrays[pre + "_stub1.0"] = sweep(stub_solid(s, w, P.WRIST_PITCH_STUB_MAX_MM))
            for kind, rot in crimp_jobs:
                arrays["%s_crimp_%s_r%03d" % (pre, kind, rot)] = sweep(crimp_solid(s, w, kind, float(rot)))
            t_calls += (2 + len(crimp_jobs)) * len(yaws)
            if w == WASHERS[0]:
                for L in (3.0, 3.5):
                    arrays["%s_stub%.1f" % (pre, L)] = sweep(stub_solid(s, w, L))
                    t_calls += len(yaws)
            gc.collect()
            log("washer %.2f s=%+d done (%d distance calls so far)" % (w, s, t_calls))

    # Envelope curves: distance to (washer U crimp U stub) = min over the three members
    env = {}
    for w in WASHERS:
        for s in SIDES:
            pre = "%s_%s" % (wkey(w), skey(s))
            base = np.minimum(arrays[pre + "_washer"], arrays[pre + "_stub1.0"])
            crimp = lambda kind, rot: arrays["%s_crimp_%s_r%03d" % (pre, kind, rot)]
            env[pre + "_nominal"] = np.minimum(base, crimp("nom_flat", 0))
            env[pre + "_round"] = np.minimum(base, crimp("round_2.2", 0))
            env[pre + "_cyl"] = np.minimum(base, crimp("cyl_3.0", 0))
            stad = np.stack([np.minimum(base, crimp("stadium_3.0x0.8", r)) for r in STADIUM_ROTS])
            env[pre + "_stadium_full"] = stad.min(axis=0)
            env[pre + "_stadium_argrot"] = np.array(STADIUM_ROTS)[stad.argmin(axis=0)].astype(float)
            for r in (60, 120):
                env["%s_stadium_r%03d" % (pre, r)] = np.minimum(base, crimp("stadium_3.0x0.8", r))
            for r in RECT_ROTS:
                env["%s_rect_r%d" % (pre, r)] = np.minimum(base, crimp("rect_3.0x2.2", r))
            for r in RECT298_ROTS:
                env["%s_rect298_r%d" % (pre, r)] = np.minimum(base, crimp("rect_2.98x2.18", r))
            if w == WASHERS[0]:
                for L in (3.0, 3.5):
                    stub_env = np.minimum(np.minimum(arrays[pre + "_washer"], crimp("round_2.2", 0)),
                                          arrays["%s_stub%.1f" % (pre, L)])
                    env["%s_stub%.1f_env" % (pre, L)] = stub_env
    arrays.update({"env_" + k: v for k, v in env.items()})

    # Minima over yaw and both lugs, with the pose that attains them; fused-stack cross-check
    def fused(s, w, kind, rot, stub_len):
        return washer_solid(s, w).union(crimp_solid(s, w, kind, float(rot))).union(stub_solid(s, w, stub_len))

    rows = {}
    spec = {
        "nominal": ("nom_flat", lambda pre: (env[pre + "_nominal"], None)),
        "round_2.2": ("round_2.2", lambda pre: (env[pre + "_round"], None)),
        "stadium_full": ("stadium_3.0x0.8", lambda pre: (env[pre + "_stadium_full"], env[pre + "_stadium_argrot"])),
        "stadium_r060_r120": ("stadium_3.0x0.8", None),
        "cyl_3.0": ("cyl_3.0", lambda pre: (env[pre + "_cyl"], None)),
        "rect_r0": ("rect_3.0x2.2", lambda pre: (env[pre + "_rect_r0"], None)),
        "rect_r90": ("rect_3.0x2.2", lambda pre: (env[pre + "_rect_r90"], None)),
        "rect_r150": ("rect_3.0x2.2", lambda pre: (env[pre + "_rect_r150"], None)),
        "rect298_r0": ("rect_2.98x2.18", lambda pre: (env[pre + "_rect298_r0"], None)),
        "rect298_r90": ("rect_2.98x2.18", lambda pre: (env[pre + "_rect298_r90"], None)),
    }
    fixed_rot = {"rect_r0": 0, "rect_r90": 90, "rect_r150": 150, "rect298_r0": 0, "rect298_r90": 90,
                 "nominal": 0, "round_2.2": 0, "cyl_3.0": 0}
    for w in WASHERS:
        for name, (kind, getter) in spec.items():
            best = (math.inf, None, None, None)
            for s in SIDES:
                pre = "%s_%s" % (wkey(w), skey(s))
                if name == "stadium_r060_r120":
                    cands = [(env["%s_stadium_r%03d" % (pre, r)], r) for r in (60, 120)]
                else:
                    curve, argrot = getter(pre)
                    cands = [(curve, None if argrot is None else argrot)]
                for curve, rr in cands:
                    i = int(np.argmin(curve))
                    if curve[i] < best[0]:
                        if name == "stadium_r060_r120":
                            rot = rr
                        elif rr is not None:
                            rot = int(rr[i])
                        else:
                            rot = fixed_rot[name]
                        best = (float(curve[i]), s, float(yaws[i]), rot)
            d, s, yaw, rot = best
            d_fused = bdist(fused(s, w, kind, rot, P.WRIST_PITCH_STUB_MAX_MM), hm_rot[yaws.index(yaw)])
            if abs(d_fused - d) > 1e-5:
                raise SystemExit("fused-stack cross-check failed for %s at %.2f: %.6f vs %.6f" % (name, w, d_fused, d))
            rows["%s|%s" % (name, wkey(w))] = {"envelope": name, "washer_mm": w, "min_mm": d, "side": s,
                                              "yaw_deg": yaw, "rot_deg": rot, "fused_check_mm": d_fused}
        log("minima for washer %.2f done" % w)

    # Stubs (1.00 stack): the test's checks
    w = WASHERS[0]
    stub_checks = {}
    for s in SIDES:
        pre = "%s_%s" % (wkey(w), skey(s))
        stack_hit = fused(s, w, "round_2.2", 0, 3.5)
        ov = {str(y): W._overlap(stack_hit, hm_rot[yaws.index(y)]) for y in (-25.0, 25.0)}
        stub_checks[skey(s)] = {
            "stub3.0_min_over_test_yaws_mm": float(min(env[pre + "_stub3.0_env"][yaws.index(y)] for y in (-25.0, 0.0, 25.0))),
            "stub3.0_min_all_yaws_mm": float(env[pre + "_stub3.0_env"].min()),
            "stub3.5_min_all_yaws_mm": float(env[pre + "_stub3.5_env"].min()),
            "stub3.5_overlap_mm3_at_yaw": ov,
        }
        if not stub_checks[skey(s)]["stub3.0_min_over_test_yaws_mm"] < P.CLEARANCE:
            raise SystemExit("3.0 mm stub does not erode clearance on s=%+d" % s)
        if not max(ov.values()) > 0.0:
            raise SystemExit("3.5 mm stub does not collide on s=%+d" % s)
    log("stub checks done")

    # Agreement with the paper table (4 decimals)
    checks = []
    for name, (v100, v115, bracket) in PAPER.items():
        for w, v in ((1.00, v100), (1.15, v115)):
            if v is None:
                continue
            got = rows["%s|%s" % (name, wkey(w))]["min_mm"]
            checks.append({"envelope": name, "washer_mm": w, "paper_mm": v, "computed_mm": round(got, 4),
                           "matches_4dp": round(got, 4) == v,
                           "in_bracket": None if w != 1.00 else bool(bracket[0] <= got <= bracket[1])})
    for c in checks:
        log("check %-13s %.2f paper %.4f computed %.4f %s" % (
            c["envelope"], c["washer_mm"], c["paper_mm"], c["computed_mm"], "ok" if c["matches_4dp"] else "MISMATCH"))

    # Section for panel (c): nominal stack, 1.00 mm washers, at its global minimum
    sec = section(rows["nominal|%s" % wkey(1.00)], frame, washer_solid, crimp_solid, stub_solid, hm_rot, yaws,
                  W, P, log)

    os.makedirs(C.DATA_DIR, exist_ok=True)
    np.savez_compressed(os.path.join(C.DATA_DIR, "fig08_j16_sweep.npz"), **arrays)
    root = C.repo()
    same = C.git("diff", "--stat", C.PAPER_COMMIT, C.RENDER_COMMIT, "--", "cad/wrist.py",
                 root=root).strip() == ""
    summary = {
        "schema": "p09-fig08-j16-sweep/1",
        "yaw_deg": {"lo": yaws[0], "hi": yaws[-1], "step": 0.5, "n": len(yaws)},
        "clearance_rule_mm": P.CLEARANCE,
        "washer_stacks_mm": list(WASHERS),
        "stadium_rotations_deg": list(STADIUM_ROTS),
        "rect_rotations_deg": list(RECT_ROTS),
        "parameters": {"WRIST_PITCH_ANCHOR_X": xc, "WRIST_SECTOR_DEG": list(P.WRIST_SECTOR_DEG),
                       "SECTOR_R": W.SECTOR_R, "SPOOL_SEAT_DEPTH": P.SPOOL_SEAT_DEPTH,
                       "WRIST_WASHER_OD": P.WRIST_WASHER_OD, "WRIST_WASHER_T": P.WRIST_WASHER_T,
                       "WRIST_FERRULE_SEAT": list(P.WRIST_FERRULE_SEAT),
                       "WRIST_TENDON_WIRE_DIAMETER": P.WRIST_TENDON_WIRE_DIAMETER,
                       "WRIST_PITCH_STUB_MAX_MM": P.WRIST_PITCH_STUB_MAX_MM},
        "minima": rows,
        "stub_checks": stub_checks,
        "paper_checks": checks,
        "arrays": "fig08_j16_sweep.npz: yaw_deg; raw member distances <w>_<side>_{washer,stub1.0,stub3.0,"
                  "stub3.5,crimp_<kind>_r<rot>}; envelopes env_<w>_<side>_<name> (min over washer, crimp, stub)",
        "geometry_identical_to_paper_commit": same,
        "sources": [
            C.repo_source("cad/wrist.py", note="wrist_hand_mount, wrist_ring, SECTOR_R, _overlap"),
            C.repo_source("cad/parameters.py", note="WRIST_* constants, CLEARANCE, wrist_yaw limits"),
            C.repo_source("tests/test_audit_20261207_cad.py", commit=C.PAPER_COMMIT,
                          note="J16 lug-stack builder, L3880-L3970 (paper pin)"),
            C.repo_source("tests/test_audit_20261207_cad.py",
                          note="same builder with the washer thickness as a parameter (R16)"),
        ],
        "command": C.command_for("compute_fig08_j16_sweep.py"),
        "tools": C.tool_versions(extra=("cadquery", "OCP")),
        "seconds": round(time.time() - t_start, 1),
    }
    C.assert_no_abs_paths(summary)
    C.write_json(os.path.join(C.DATA_DIR, "fig08_j16_sweep.json"), summary)
    C.assert_no_abs_paths(sec)
    C.write_json(os.path.join(C.DATA_DIR, "fig08_section.json"), sec)
    log("wrote fig08_j16_sweep.npz/.json and fig08_section.json")


def section(row, frame, washer_solid, crimp_solid, stub_solid, hm_rot, yaws, W, P, log):
    """Planar section through the stack axis and the mount's closest point."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepTools import BRepTools, BRepTools_WireExplorer
    from OCP.GeomAbs import GeomAbs_Line
    from OCP.gp import gp_Ax3, gp_Dir, gp_Pln, gp_Pnt
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_WIRE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    s, w, yaw = row["side"], row["washer_mm"], row["yaw_deg"]
    tangent, face_o, _, _ = frame(s, w)
    washer = washer_solid(s, w)
    crimp = crimp_solid(s, w, "nom_flat", 0.0)
    stub = stub_solid(s, w, P.WRIST_PITCH_STUB_MAX_MM)
    stack = washer.union(crimp).union(stub)
    mount = hm_rot[yaws.index(yaw)]
    ring = W.wrist_ring()
    ext = BRepExtrema_DistShapeShape(stack.val().wrapped, mount.val().wrapped)
    d = ext.Value()
    p1 = ext.PointOnShape1(1)
    p2 = ext.PointOnShape2(1)
    p1 = np.array([p1.X(), p1.Y(), p1.Z()])
    p2 = np.array([p2.X(), p2.Y(), p2.Z()])
    O = np.array(face_o)
    ev = np.array(tangent) / np.linalg.norm(tangent)
    r = p2 - O
    eu = r - r.dot(ev) * ev
    eu /= np.linalg.norm(eu)
    n = np.cross(eu, ev)
    off1, off2 = float((p1 - O).dot(n)), float((p2 - O).dot(n))
    half = 16.0
    pln = gp_Pln(gp_Ax3(gp_Pnt(*O), gp_Dir(*n), gp_Dir(*eu)))
    face = BRepBuilderAPI_MakeFace(pln, -half, half, -half, half).Face()

    def uv(p):
        q = np.asarray(p) - O
        return [round(float(q.dot(eu)), 5), round(float(q.dot(ev)), 5)]

    def loops(shape):
        out = []
        fx = TopExp_Explorer(shape, TopAbs_FACE)
        while fx.More():
            f = TopoDS.Face_s(fx.Current())
            outer = BRepTools.OuterWire_s(f)
            rec = {"outer": None, "holes": []}
            wx = TopExp_Explorer(f, TopAbs_WIRE)
            while wx.More():
                wire = TopoDS.Wire_s(wx.Current())
                pts = []
                we = BRepTools_WireExplorer(wire, f)
                while we.More():
                    e = we.Current()
                    c = BRepAdaptor_Curve(e)
                    u0, u1 = c.FirstParameter(), c.LastParameter()
                    k = 2 if c.GetType() == GeomAbs_Line else 48
                    seg = [c.Value(u) for u in np.linspace(u0, u1, k)]
                    seg = [uv((g.X(), g.Y(), g.Z())) for g in seg]
                    if e.Orientation() == TopAbs_REVERSED:
                        seg = seg[::-1]
                    pts.extend(seg if not pts else seg[1:])
                    we.Next()
                if wire.IsSame(outer):
                    rec["outer"] = pts
                else:
                    rec["holes"].append(pts)
                wx.Next()
            out.append(rec)
            fx.Next()
        return out

    parts = {}
    for name, solid in (("wrist_ring", ring), ("washer_pair", washer), ("crimp_nominal", crimp),
                        ("stub_1.0", stub), ("wrist_hand_mount", mount)):
        common = BRepAlgoAPI_Common(solid.val().wrapped, face)
        common.Build()
        parts[name] = loops(common.Shape())
        log("section %s: %d faces" % (name, len(parts[name])))
    return {
        "schema": "p09-fig08-section/1",
        "case": {"envelope": "nominal 2.3 x 1.5 stadium, rot 0, 1.0 mm stub", "washer_mm": w, "side": s,
                 "yaw_deg": yaw, "min_mm": d, "row_min_mm": row["min_mm"]},
        "plane": {"origin_mm": [round(float(v), 5) for v in O], "normal": [round(float(v), 6) for v in n],
                  "e_u": [round(float(v), 6) for v in eu], "e_v_stack_axis": [round(float(v), 6) for v in ev],
                  "window_mm": [-half, half, -half, half],
                  "note": "plane holds the stack axis and the mount's closest point; e_v runs along the stack "
                          "axis from the lug's seat face"},
        "segment_uv_mm": [uv(p1), uv(p2)],
        "segment_out_of_plane_mm": [round(off1, 6), round(off2, 6)],
        "parts": parts,
        "frame": "wrist_ring frame (origin at the Cardan centre, pitch axis X, yaw axis Y); mount rotated about +Y "
                 "by yaw; distances in mm",
    }


if __name__ == "__main__":
    main()
