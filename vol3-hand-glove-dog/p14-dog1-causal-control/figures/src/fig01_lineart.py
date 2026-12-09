"""Render the CAD line art of Figure 1(a) from the committed dog1 STEP twins.

The plate is a P2 line-art plate in the sense of the house cad_plate_spec.md:
posterised tone fills from one key light, silhouettes and creases kept as
vector polylines, seen in an orthographic three-quarter view along the house
iso direction (1, -1, 0.6), Z up. The script

1. checks that the export holds the pinned blob of every file it reads (CAD
   sources, simulation model, the firmware sources the host library is
   compiled from, the 28 STEP twins in stl/step/ and stl/manifest.csv) and refuses
   otherwise;
2. reads each STEP twin with OpenCASCADE, checks its bounding box against the
   extents of the matching STL in stl/manifest.csv (0.15 mm), meshes it
   (0.15 mm linear, 0.2 rad angular deflection) and welds the face meshes;
3. places the 53 part instances of the robot in the body frame: the
   chassis, hip blocks, carriers, mounts, electronics box, lid and battery
   cradle where the CAD models them, and the cranks, distal links, foot cups and capstan drums
   at the firmware's neutral stance, which the firmware IK in the host library
   solves (sim.model.stand_joints) and sim.model.planar_pose turns into link
   points; hard checks compare the placed parts with the firmware FK, the drum
   bolt circles, the drum sectors and the rope planes;
4. z-buffers the triangles at 600 dpi with 2 x 2 supersampling, posterises the
   key-light tone into the four steps of the house plate ramps, finds the
   silhouettes and the creases (dihedral above 28 degrees), tests every
   sampled edge point against the depth buffer, and chains and thins the
   visible runs;
5. writes figures/data/fig01_lineart.npz (tone image, part-group map and
   polylines, in final pixels) and figures/data/fig01_lineart.json
   (provenance, placement, checks and settings).

Parts that are not committed as geometry (motors, bearings, rope, shafts,
fasteners, battery pack, circuit boards, foot balls) are not drawn. Nothing in
the export is modified except what sim.firmware_lib writes when it compiles the
host library (sim/.build/ and the generated, git-ignored parameter header).

Usage:
    git -C <dog1 checkout> archive 3b88c5e | tar -x -C <export>
    python figures/src/fig01_lineart.py <export> [--subject-width-in 2.0]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import platform
import re
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

FIG_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = FIG_DIR / "data"
DESIGN_DIR = FIG_DIR.parents[2] / "_design_system"
if str(DESIGN_DIR) not in sys.path:
    sys.path.insert(0, str(DESIGN_DIR))
import tk_plot_style as tk  # noqa: E402

PIN = "3b88c5e07cf5c11d6a1c69b6bb6e98f58f2cbc8a"

# git rev-parse PIN:<path> for every file the script reads or imports.
BLOBS = {
    "README.md": "0a62bdd55088b7e29e8d753d6f15805033eccfc4",
    "app/src/limits.json": "2c62cd5259ff11ca56ccff378dadd6e0d6248524",
    "cad/__init__.py": "51f99857b50260e612f8ba9fd894d0e7a6c4d503",
    "cad/build_battery.py": "1ef33eeb04879b55462a5a93c2173abefbce56c5",
    "cad/build_capstan.py": "3537c57fd72de9aea289c429d7314d0f94bdb294",
    "cad/build_carrier.py": "14d1c8c35b0a30605bf077a93f5f346f658051d0",
    "cad/build_chassis.py": "dee572baaec52084046bebf7ee253dd29b0f68c1",
    "cad/build_ebox.py": "1ec1c3b3f1ca77b406b0c50842495a655e744007",
    "cad/build_hip.py": "660e1eee378ebb2bab0e918466156b2288c824d5",
    "cad/build_leg.py": "2ff6db5401c17a15a1de8d880a5ccc9fe2c13dd8",
    "cad/parameters.py": "f5d40ee3b1acefa1a71195df47dabba7a22283bb",
    "firmware/gen_params.py": "7f4c5f55e2e6853100d8405f0261762c42f783af",
    "firmware/host/dog1_host.cpp": "272727ffe9cd4d5835f728922bc85a524d0f1dde",
    "firmware/include/board_pins.h": "062b4ec3f15b804162d46a32cc43ad6b19eff318",
    "firmware/include/gait.h": "d35d09dcd0380ea3eff8c9b70d005d1735389a5b",
    "firmware/include/joints.h": "8e6b6db06ee88edb852a276aaccca5a04a9466c9",
    "firmware/include/kinematics.h": "517c537929d058a72f1b9087e99741455910c552",
    "firmware/include/link.h": "7d125efb103aba3f28e133d558f23c4c8cf07900",
    "firmware/include/odrive_can.h": "0aec4accfe25bc17c83a8a76b082288cc1d8883e",
    "firmware/include/safety.h": "3b956ee32ee59ed6dfd95e526c85935b5a1c0751",
    "firmware/include/sensing.h": "356937293a205f0ba5287e3b295a087cbd57ca85",
    "firmware/include/tx_pace.h": "9a7b8afbc00dbafa7b428d6c5e36e9cbb413d5b9",
    "firmware/include/usb_report.h": "a01951c151722f271c432412122f2f4f7c875767",
    "firmware/pi/dog1_pi/link.py": "73b2c1649dd00b55e5a31a09395b1a76f3fabbc9",
    "firmware/pi/dog1_pi/server.py": "95a1838a0f971732f267fe894d224b8435e24efa",
    "firmware/src/gait.cpp": "a1573f6def2b8c1e778e38167b6d67c4480ffba5",
    "firmware/src/joints.cpp": "8beac9c50408b1ffe7cf7bc968886c489d1cc806",
    "firmware/src/kinematics.cpp": "9263660d6d09134613852b841efcda9767c5c07b",
    "firmware/src/link.cpp": "251cd3bc6861a58edfcc1dfc40f05551d1793a66",
    "firmware/src/safety.cpp": "3838809c814241d5dc4c0a0e21ce2a39832f5222",
    "firmware/src/sensing.cpp": "41dc6df1586f25c9d02fbfb089b97909cce719b5",
    "firmware/src/tx_pace.cpp": "c88a6d60086883c2a532905cc1490a4e24e71a4d",
    "sim/__init__.py": "644b8ac8d97464baca89ee309020153f5b8c9337",
    "sim/firmware_lib.py": "ba398ae8f08cb0269fe3f9ed9ae1ce84ed502ca9",
    "sim/model.py": "ec38d0e45a2e03cf1288875d01ab321451d26b2b",
    "sim/sim_server.py": "b1dc9e546f63f4f4883d4f410b2327c6d95b0e8c",
    "stl/manifest.csv": "92ca9cb6aa753dbeaf2d4a6f2330b11a19c3ea66",
}
STEP_BLOBS = {
    "battery_cradle": "131e00705c5a130b8dd9e244d318d057cd36ce6f",
    "cam_mount": "721fa03478fa955b86aff2c72b9a12ae4e009813",
    "capstan_drum_bl_a": "94bcd766ff0d703f64297e856ec1769d50efec08",
    "capstan_drum_bl_b": "8181ff9ea2ca935dbb74665f97c3ebe212f307e3",
    "capstan_drum_br_a": "ba09088e74c8d43f90e773140c6e97bab2d10660",
    "capstan_drum_br_b": "59ca3db3f23db10cdc2fa0886722b64f4d1f8bde",
    "capstan_drum_fl_a": "618de12a00cb250d413716c32fbda4bb14107c2a",
    "capstan_drum_fl_b": "77fa297a7913f2f19544982685b88cb578ddaa0f",
    "capstan_drum_fr_a": "5ece2a1ece654f34dea85e8aa51c4cba3d6ba095",
    "capstan_drum_fr_b": "60c572cafe0bfffe1770313764120fda6aa241c8",
    "capstan_small_drum_a": "4a9af4ff22207c309d9088d92a59534a8046b764",
    "capstan_small_drum_b": "0b2c23d0127a30067ec058c6fbedae3e418ae391",
    "carrier_bl": "0d0cdee95b0be74646e965e8376e790b8a7b44db",
    "carrier_br": "ae22b150053cc06e913699819c1a13ca26446297",
    "carrier_fl": "1c91cb8ab7cd1c06de9c9806353b9d51c5bb3a55",
    "carrier_fr": "432899a40bdaef7f25ce64a492635508af1012ef",
    "chassis_core_front": "a35e1d7a07ec4fd07753bf9fb47c3db2b8a08ece",
    "chassis_core_rear": "514541f22fc08405d5d9d8cc2c4e92047cad0a9c",
    "ebox": "2ee0a54e3aaff23ca44776b68931e4b339db9fff",
    "ebox_lid": "d6145532cec231c09ef450abdcc568111fc073fb",
    "hip_block_front": "7da01dd7a9022169ae4b25063e2dbaa2dc1d7984",
    "hip_block_rear": "563640daf62b7104494ff724983c68d458421ffe",
    "leg_crank": "fc57428b7772e7062bcc9c32c300f71bbddb0ede",
    "leg_distal_front": "2b877aba5fe5fb46238c24276646b5d65c89e4fe",
    "leg_distal_rear_left": "2b1861e111af846e28aa981da73cd00b167f7756",
    "leg_distal_rear_right": "894f835940e0f060ea773c3aa4d0dbb964d04ddb",
    "leg_foot_cup": "cdda1cfaf5369442013a5356ae8afe43e8eb99c2",
    "tof_mount": "b54937d7c5f9d1a4403206c2586fd12aca188105",
}

# Part groups: what the plate highlights and how. Everything else is ghost.
GROUPS = {0: "ghost", 1: "battery_cradle", 2: "ebox", 3: "ebox_lid"}
PART_GROUP = {"battery_cradle": 1, "ebox": 2, "ebox_lid": 3}
GROUP_RAMP = {0: "ghost", 1: "neutral", 2: "subject", 3: "subject"}
HIGHLIGHT = (1, 2, 3)

MESH_LINEAR_MM = 0.15
MESH_ANGULAR_RAD = 0.2
WELD_MM = 1e-3
BBOX_TOL_MM = 0.15
DEPTH_EPS_MM = 0.05
MIN_RUN_SS_PX = 0.6
DP_TOL_FINAL_PX = 0.35
NOT_DRAWN = ("motors", "bearings", "rope", "shafts", "fasteners", "battery pack",
             "circuit boards", "foot balls")


def git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_blobs(export: Path) -> None:
    want = dict(BLOBS)
    want.update({"stl/step/%s.step" % k: v for k, v in STEP_BLOBS.items()})
    bad = []
    for rel_path, blob in sorted(want.items()):
        p = export / rel_path
        if not p.is_file():
            bad.append("missing %s" % rel_path)
        elif git_blob(p.read_bytes()) != blob:
            bad.append("%s is not the pinned blob %s" % (rel_path, blob))
    extra = sorted(p.stem for p in (export / "stl" / "step").glob("*.step") if p.stem not in STEP_BLOBS)
    if extra:
        bad.append("unexpected STEP files: " + ", ".join(extra))
    if bad:
        raise SystemExit("export does not match the pin %s:\n  %s" % (PIN[:7], "\n  ".join(bad)))


# ---------------------------------------------------------------------------
# STEP -> welded triangle mesh
# ---------------------------------------------------------------------------
def read_step(path: Path):
    from OCP.STEPControl import STEPControl_Reader

    r = STEPControl_Reader()
    if r.ReadFile(str(path)) != 1:  # IFSelect_RetDone
        raise SystemExit("cannot read %s" % path.name)
    r.TransferRoots()
    return r.OneShape()


def step_bbox(shape) -> np.ndarray:
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, b, False, False)
    return np.array(b.Get(), dtype=float)


def mesh_shape(shape):
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    BRepMesh_IncrementalMesh(shape, MESH_LINEAR_MM, False, MESH_ANGULAR_RAD, True)
    verts, tris, base, faces = [], [], 0, 0
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        exp.Next()
        faces += 1
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is None:
            raise SystemExit("a face has no triangulation")
        trsf = None if loc.IsIdentity() else loc.Transformation()
        nn = tri.NbNodes()
        pts = np.empty((nn, 3))
        for i in range(1, nn + 1):
            p = tri.Node(i)
            if trsf is not None:
                p = p.Transformed(trsf)
            pts[i - 1] = (p.X(), p.Y(), p.Z())
        nt = tri.NbTriangles()
        t = np.empty((nt, 3), dtype=np.int64)
        for i in range(1, nt + 1):
            tr = tri.Triangle(i)
            t[i - 1] = (tr.Value(1), tr.Value(2), tr.Value(3))
        t -= 1
        if face.Orientation() == TopAbs_REVERSED:
            t = t[:, [0, 2, 1]]
        verts.append(pts)
        tris.append(t + base)
        base += nn
    return np.concatenate(verts), np.concatenate(tris), faces


def weld(V, F):
    n = len(V)
    pairs = cKDTree(V).query_pairs(WELD_MM, output_type="ndarray")
    if len(pairs):
        g = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n))
        _, lab = connected_components(g, directed=False)
    else:
        lab = np.arange(n)
    _, first = np.unique(lab, return_index=True)
    Vw = V[first]
    Fw = lab[F]
    keep = (Fw[:, 0] != Fw[:, 1]) & (Fw[:, 1] != Fw[:, 2]) & (Fw[:, 0] != Fw[:, 2])
    Fw = Fw[keep]
    area2 = np.linalg.norm(np.cross(Vw[Fw[:, 1]] - Vw[Fw[:, 0]], Vw[Fw[:, 2]] - Vw[Fw[:, 0]]), axis=1)
    keep2 = area2 > 1e-12
    return Vw, Fw[keep2], int((~keep).sum() + (~keep2).sum())


def edge_table(V, F, crease_deg):
    """Unique edges with their two faces; crease flag; mesh health counts."""
    n = len(V)
    d = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    tri = np.tile(np.arange(len(F)), 3)
    lo, hi = d.min(1), d.max(1)
    key = lo * n + hi
    order = np.argsort(key, kind="stable")
    ks = key[order]
    _, start, count = np.unique(ks, return_index=True, return_counts=True)
    E = np.stack([lo[order[start]], hi[order[start]]], 1)
    t0 = tri[order[start]]
    has2 = count >= 2
    t1 = np.full(len(start), -1, dtype=np.int64)
    t1[has2] = tri[order[start[has2] + 1]]
    nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    cosang = np.ones(len(start))
    cosang[has2] = np.einsum("ij,ij->i", nrm[t0[has2]], nrm[t1[has2]])
    crease = (cosang < math.cos(math.radians(crease_deg))) | (count != 2)
    d0 = d[order[start[count == 2]]]
    d1 = d[order[start[count == 2] + 1]]
    inconsistent = int(((d0[:, 0] == d1[:, 0]) & (d0[:, 1] == d1[:, 1])).sum())
    health = {"boundary_edges": int((count == 1).sum()), "nonmanifold_edges": int((count > 2).sum()),
              "orientation_inconsistent_edges": inconsistent}
    return {"E": E, "t0": t0, "t1": t1, "crease": crease, "count": count, "normals": nrm}, health


# ---------------------------------------------------------------------------
# Placement (body frame, mm): rotations in the pitch plane (u = x, w = z)
# ---------------------------------------------------------------------------
def rot_left(th):
    """Local x along body angle th (x toward z), local z along +Y."""
    c, s = math.cos(th), math.sin(th)
    return np.array([[c, s, 0.0], [0.0, 0.0, 1.0], [s, -c, 0.0]])


def rot_flip(th):
    """Local x along body angle th, local z along -Y (unmirrored part on a right leg)."""
    c, s = math.cos(th), math.sin(th)
    return np.array([[c, -s, 0.0], [0.0, 0.0, -1.0], [s, c, 0.0]])


def ang(v) -> float:
    return math.atan2(float(v[1]), float(v[0]))


def wrap(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi


def place(P, BL, BC, BK, M, fw, stand):
    """Instances (part, leg, R, t) of the robot at the neutral stance, plus checks."""
    inst = []
    checks = {}
    eye = np.eye(3)
    for name in ("chassis_core_front", "chassis_core_rear", "cam_mount", "tof_mount", "battery_cradle",
                 "hip_block_front", "hip_block_rear", "carrier_fl", "carrier_fr", "carrier_bl", "carrier_br"):
        inst.append((name, None, eye, np.zeros(3)))
    inst.append(("ebox", None, eye, np.array([0.0, 0.0, P.BODY_HEIGHT / 2])))
    inst.append(("ebox_lid", None, eye, np.array([0.0, 0.0, P.BODY_HEIGHT / 2 + P.EBOX_HEIGHT])))

    hips = P.hip_positions()
    c_len, d_len = P.LEG_UPPER_LINK_C, P.LEG_LOWER_LINK_D
    fxl, fyl = BL.foot_centre_in_link()
    rcd = P.CAPSTAN_CENTRE_DIST
    worst = {"link_lengths": 0.0, "crank_tip": 0.0, "distal_tip": 0.0, "foot_boss": 0.0,
             "firmware_fk": 0.0, "bolt_circle": 0.0, "sector_minus_q": 0.0, "rope_plane": 0.0}
    sector = {}
    xz = [0, 2]
    for i, leg in enumerate(M.LEGS):
        xh, _yh, zh = hips[leg]
        side, end = M.leg_side(leg), M.leg_end(leg)
        q = np.asarray(stand[leg], dtype=float)
        if abs(q[0]) > 1e-6:
            raise SystemExit("%s: ab/ad is not zero at the neutral stance" % leg)
        ea, eb, k, f = M.planar_pose(q[1], q[2])
        worst["link_lengths"] = max(worst["link_lengths"], abs(np.linalg.norm(ea) - c_len),
                                    abs(np.linalg.norm(eb) - c_len), abs(np.linalg.norm(k - ea) - d_len),
                                    abs(np.linalg.norm(k - eb) - d_len))

        def T(uw, y):
            return np.array([xh + uw[0], y, zh + uw[1]])

        def body_xz(uw):
            return np.array([xh + uw[0], zh + uw[1]])

        rlink = rot_left if side > 0 else rot_flip
        cranks = {}
        for j, e, y0 in (("A", ea, P.CRANK_A_Y0), ("B", eb, P.CRANK_B_Y0)):
            R, t = rlink(ang(e)), T((0.0, 0.0), side * y0)
            inst.append(("leg_crank", leg, R, t))
            cranks[j] = (R, t, e)
            tip = R @ np.array([c_len, 0.0, 0.0]) + t
            worst["crank_tip"] = max(worst["crank_tip"], float(np.abs(tip[xz] - body_xz(e)).max()))
        R, t = rlink(ang(k - ea)), T(ea, side * P.DISTAL_FRONT_Y0)
        inst.append(("leg_distal_front", leg, R, t))
        tip = R @ np.array([d_len, 0.0, 0.0]) + t
        worst["distal_tip"] = max(worst["distal_tip"], float(np.abs(tip[xz] - body_xz(k)).max()))
        rr = rot_left(ang(k - eb))
        t = T(eb, side * P.DISTAL_REAR_Y0)
        inst.append(("leg_distal_rear_left" if side > 0 else "leg_distal_rear_right", leg, rr, t))
        tip = rr @ np.array([d_len, 0.0, 0.0]) + t
        boss = rr @ np.array([fxl, fyl, 0.0]) + t
        worst["distal_tip"] = max(worst["distal_tip"], float(np.abs(tip[xz] - body_xz(k)).max()))
        worst["foot_boss"] = max(worst["foot_boss"], float(np.abs(boss[xz] - body_xz(f)).max()))
        y_cup = P.DISTAL_REAR_Y0 + P.LINK_THICK + P.FOOT_SPIGOT_LEN
        R = rr if side > 0 else rr @ np.diag([-1.0, 1.0, -1.0])
        inst.append(("leg_foot_cup", leg, R, T(f, side * y_cup)))
        ref = np.asarray(fw.fk(i, q), dtype=float)
        ball = np.array([xh + f[0], side * P.FOOT_CENTRE_Y, zh + f[1]])
        worst["firmware_fk"] = max(worst["firmware_fk"], float(np.abs(ref - ball).max()))
        if abs(y_cup + P.FOOT_CUP_THICK + P.FOOT_BALL_DIAMETER / 2 - P.FOOT_CENTRE_Y) > 1e-9:
            raise SystemExit("foot cup face plus ball radius is not the foot centre")
        checks.setdefault("ball_bottom_z_mm", {})[leg] = round(float(zh + f[1] - P.FOOT_BALL_DIAMETER / 2), 4)

        for j, y0, qj in (("A", P.PITCH_DRUM_INNER_Y, q[1]), ("B", P.DRUM_B_Y0, q[2])):
            Rc, tc, e = cranks[j]
            Rd = rot_left(ang(e) - math.pi / 2)
            td = T((0.0, 0.0), side * y0)
            inst.append((BC.pitch_drum_name(leg, j), leg, Rd, td))
            r_b = P.CRANK_BOLT_CIRCLE_D / 2
            crank_b = [(Rc @ np.array([r_b * math.cos(a), r_b * math.sin(a), 0.0]) + tc)[xz]
                       for a in (2 * math.pi * n / P.CRANK_BOLT_COUNT + math.pi / P.CRANK_BOLT_COUNT
                                 for n in range(P.CRANK_BOLT_COUNT))]
            drum_b = [(Rd @ np.array([r_b * math.cos(math.radians(a)), r_b * math.sin(math.radians(a)), 0.0])
                       + td)[xz] for a in BC.crank_bolt_angles_deg()]
            for p in crank_b:
                worst["bolt_circle"] = max(worst["bolt_circle"], min(float(np.linalg.norm(p - d)) for d in drum_b))
            cdeg = math.radians(BC.pitch_drum_centre_deg(leg, j))
            sdir = Rd @ np.array([math.cos(cdeg), math.sin(cdeg), 0.0])
            kappa = math.radians(P.pitch_motor_clock_deg(end, j))
            off = wrap(math.atan2(sdir[2], sdir[0]) - (kappa - math.pi / 2))
            worst["sector_minus_q"] = max(worst["sector_minus_q"], abs(off - qj))
            if abs(off) > math.radians(P.PITCH_DRUM_SECTOR_DEG) / 2:
                raise SystemExit("%s %s: drum sector does not face its motor" % (leg, j))
            sector["%s_%s" % (leg, j)] = round(math.degrees(off), 4)

            st = BK.pitch_stations(j)
            rope = P.ROPE_PLANE_A_Y if j == "A" else P.ROPE_PLANE_B_Y
            worst["rope_plane"] = max(worst["rope_plane"], abs(st["y_sd0"] + BC.small_drum_core_mid(st["ext"]) - rope))
            axis = (rcd * math.sin(kappa), -rcd * math.cos(kappa))
            Rs = (np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]]) if side > 0
                  else np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]))
            inst.append(("capstan_small_drum_a" if j == "A" else "capstan_small_drum_b", leg, Rs,
                         T(axis, side * st["y_sd0"])))

        ad = P.abad_drive(side)
        es = 1.0 if end == "front" else -1.0
        xm = ad["plate_inner_x"] - ad["facing"] * P.ABAD_DRUM_GAP
        dirx = -ad["facing"] * es
        Ra = (np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]]) if dirx > 0
              else np.array([[0, 0, -1.0], [1.0, 0, 0], [0, -1.0, 0]]))
        inst.append(("capstan_small_drum_a", leg, Ra, np.array([es * xm, ad["motor_y"], ad["motor_z"]])))
        worst["rope_plane"] = max(worst["rope_plane"],
                                  abs(es * xm + dirx * BC.small_drum_core_mid(0.0) - es * ad["rope_x"]))

    for name, _leg, R, _t in inst:
        if np.abs(R @ R.T - eye).max() > 1e-12 or abs(np.linalg.det(R) - 1.0) > 1e-12:
            raise SystemExit("%s: placement is not a proper rotation" % name)
    limits = {"link_lengths": 1e-6, "crank_tip": 1e-6, "distal_tip": 1e-6, "foot_boss": 1e-6,
              "firmware_fk": 0.01, "bolt_circle": 1e-6, "sector_minus_q": 1e-9, "rope_plane": 1e-9}
    for key, lim in limits.items():
        if worst[key] > lim:
            raise SystemExit("placement check %s failed: %.3g > %g" % (key, worst[key], lim))
    checks["worst_error"] = {k: float("%.3g" % v) for k, v in worst.items()}
    checks["limits"] = limits
    checks["drum_sector_offset_from_motor_deg"] = sector
    return inst, checks


# ---------------------------------------------------------------------------
# Raster, tone and edges
# ---------------------------------------------------------------------------
def rasterize(xy, z, W, H, budget=3_000_000):
    """Z-buffer of triangles xy (n,3,2) in supersampled pixels (y down), depth z
    (n,3) in mm, larger is nearer. Triangles must have positive signed area.
    Returns zbuf, ibuf (triangle index or -1), both flat W*H."""
    zbuf = np.full(W * H, -np.inf)
    ibuf = np.full(W * H, -1, dtype=np.int64)
    x, y = xy[..., 0], xy[..., 1]
    x0 = np.clip(np.ceil(x.min(1) - 0.5), 0, W - 1).astype(np.int64)
    x1 = np.clip(np.floor(x.max(1) - 0.5), 0, W - 1).astype(np.int64)
    y0 = np.clip(np.ceil(y.min(1) - 0.5), 0, H - 1).astype(np.int64)
    y1 = np.clip(np.floor(y.max(1) - 0.5), 0, H - 1).astype(np.int64)
    ok = (x1 >= x0) & (y1 >= y0) & (x.max(1) > 0) & (y.max(1) > 0)
    bw = np.ceil(np.log2(np.maximum(x1 - x0 + 1, 1))).astype(np.int64)
    bh = np.ceil(np.log2(np.maximum(y1 - y0 + 1, 1))).astype(np.int64)
    area = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (y[:, 1] - y[:, 0]) * (x[:, 2] - x[:, 0])
    for a, b in sorted(set(zip(bw[ok].tolist(), bh[ok].tolist()))):
        sel = np.nonzero(ok & (bw == a) & (bh == b))[0]
        gw, gh = 1 << a, 1 << b
        oy, ox = np.divmod(np.arange(gw * gh), gw)
        per = max(1, budget // (gw * gh))
        for c0 in range(0, len(sel), per):
            idx = sel[c0:c0 + per]
            px = x0[idx, None] + ox[None, :]
            py = y0[idx, None] + oy[None, :]
            inb = (px <= x1[idx, None]) & (py <= y1[idx, None])
            cx, cy = px + 0.5, py + 0.5
            ax_, ay_ = x[idx, 0, None], y[idx, 0, None]
            bx_, by_ = x[idx, 1, None], y[idx, 1, None]
            cx_, cy_ = x[idx, 2, None], y[idx, 2, None]
            w0 = (cx_ - bx_) * (cy - by_) - (cy_ - by_) * (cx - bx_)
            w1 = (ax_ - cx_) * (cy - cy_) - (ay_ - cy_) * (cx - cx_)
            w2 = (bx_ - ax_) * (cy - ay_) - (by_ - ay_) * (cx - ax_)
            inside = inb & (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not inside.any():
                continue
            zz = (w0 * z[idx, 0, None] + w1 * z[idx, 1, None] + w2 * z[idx, 2, None]) / area[idx, None]
            tid = np.broadcast_to(idx[:, None], inside.shape)[inside]
            pix = (py * W + px)[inside]
            zz = zz[inside]
            o = np.lexsort((-zz, pix))
            pix, zz, tid = pix[o], zz[o], tid[o]
            first = np.r_[True, pix[1:] != pix[:-1]]
            pix, zz, tid = pix[first], zz[first], tid[first]
            better = zz > zbuf[pix]
            zbuf[pix[better]] = zz[better]
            ibuf[pix[better]] = tid[better]
    return zbuf, ibuf


def chain(segs):
    """Join segments (k, 2, 2) that share end points into polylines; stop at branches."""
    if len(segs) == 0:
        return []
    keys = np.round(segs.reshape(-1, 2) * 8).astype(np.int64)
    _, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.reshape(-1, 2)
    nn = int(inv.max()) + 1
    deg = np.bincount(inv.ravel(), minlength=nn)
    adj = [[] for _ in range(nn)]
    for s, (a, b) in enumerate(inv.tolist()):
        adj[a].append(s)
        adj[b].append(s)
    used = np.zeros(len(segs), dtype=bool)
    out = []

    def walk(node, s):
        pts = [segs[s][0] if inv[s][0] == node else segs[s][1]]
        while True:
            used[s] = True
            a, b = inv[s]
            if a == node:
                node, p = b, segs[s][1]
            else:
                node, p = a, segs[s][0]
            pts.append(p)
            if deg[node] != 2:
                break
            nxt = [t for t in adj[node] if not used[t]]
            if not nxt:
                break
            s = nxt[0]
        return np.array(pts)

    for node in range(nn):
        if deg[node] != 2:
            for s in adj[node]:
                if not used[s]:
                    out.append(walk(node, s))
    for s in range(len(segs)):
        if not used[s]:
            out.append(walk(inv[s][0], s))
    return out


def thin(pts, tol):
    """Douglas-Peucker."""
    if len(pts) < 3:
        return pts
    keep = np.zeros(len(pts), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = pts[i], pts[j]
        d = b - a
        L = math.hypot(d[0], d[1])
        seg = pts[i + 1:j] - a
        dist = np.hypot(seg[:, 0], seg[:, 1]) if L < 1e-12 else np.abs(d[0] * seg[:, 1] - d[1] * seg[:, 0]) / L
        m = int(np.argmax(dist))
        if dist[m] > tol:
            m += i + 1
            keep[m] = True
            stack += [(i, m), (m, j)]
    return pts[keep]


def tool_versions():
    out = {"python": platform.python_version(), "numpy": np.__version__}
    for mod, dist in (("scipy", "scipy"), ("OCP", "cadquery-ocp"), ("cadquery", "cadquery"),
                      ("mujoco", "mujoco")):
        try:
            out[mod] = importlib.metadata.version(dist)
        except importlib.metadata.PackageNotFoundError:
            out[mod] = "unknown"
    out["tk_plot_style"] = tk.__version__
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("export", type=Path, help="clean git archive of the pinned commit")
    ap.add_argument("--subject-width-in", type=float, default=2.0,
                    help="width of the robot on the page (in); the figure places the image 1:1")
    ap.add_argument("--pad-px", type=int, default=12, help="white margin around the robot (final px)")
    args = ap.parse_args(argv)
    export = args.export.resolve()
    t_start = time.time()
    check_blobs(export)

    sys.path.insert(0, str(export))
    from cad import build_capstan as BC  # noqa: E402
    from cad import build_carrier as BK  # noqa: E402
    from cad import build_leg as BL  # noqa: E402
    from cad import parameters as P  # noqa: E402
    from sim import firmware_lib as fw  # noqa: E402
    from sim import model as M  # noqa: E402

    spec = tk.PLATE_SPEC
    dpi, ss = int(spec["hero_dpi"]), int(spec["supersample"])
    crease_deg = float(spec["crease_deg"])

    # 1. parts
    with open(export / "stl" / "manifest.csv", newline="", encoding="utf-8") as fh:
        manifest = {r["part"]: r for r in csv.DictReader(fh)}
    if set(manifest) != set(STEP_BLOBS):
        raise SystemExit("manifest parts differ from the STEP twins")
    parts = {}
    for name in sorted(STEP_BLOBS):
        path = export / "stl" / "step" / ("%s.step" % name)
        shape = read_step(path)
        bb = step_bbox(shape)
        ext = bb[3:] - bb[:3]
        want = np.array([float(v) for v in manifest[name]["extents_mm"].split(" x ")])
        dev = float(np.abs(ext - want).max())
        if dev > BBOX_TOL_MM:
            raise SystemExit("%s: STEP extents %s differ from the manifest %s" % (name, ext.round(2), want))
        V, F, nfaces = mesh_shape(shape)
        Vw, Fw, dropped = weld(V, F)
        et, health = edge_table(Vw, Fw, crease_deg)
        stl = export / "stl" / ("%s.stl" % name)
        parts[name] = {"V": Vw, "F": Fw, "edges": et, "meta": {
            "qty": int(manifest[name]["qty"]), "step_blob": STEP_BLOBS[name],
            "step_sha256": sha256_bytes(path.read_bytes()), "stl_sha256": sha256_bytes(stl.read_bytes()),
            "step_bbox_mm": [round(float(v), 3) for v in bb], "manifest_extents_mm": want.tolist(),
            "extent_deviation_mm": round(dev, 4), "faces": nfaces, "vertices": int(len(Vw)),
            "triangles": int(len(Fw)), "degenerate_triangles_dropped": dropped, **health}}
        print("%-24s tri %7d  dext %.3f  %s" % (name, len(Fw), dev, health), flush=True)

    # 2. placement at the firmware's neutral stance
    stand = M.stand_joints()
    inst, checks = place(P, BL, BC, BK, M, fw, stand)
    counts = {}
    for name, *_ in inst:
        counts[name] = counts.get(name, 0) + 1
    for name, meta in ((n, p["meta"]) for n, p in parts.items()):
        if counts.get(name, 0) != meta["qty"]:
            raise SystemExit("%s: %d instances placed, manifest qty %d" % (name, counts.get(name, 0), meta["qty"]))
        meta["instances"] = counts[name]
    if len(inst) != 53:
        raise SystemExit("expected 53 instances, placed %d" % len(inst))

    # world vertices per instance; z ranges of the box, lid and cradle
    world = []
    for name, leg, R, t in inst:
        world.append(parts[name]["V"] @ R.T + t)
    zr = {}
    for (name, *_), Vw in zip(inst, world):
        if name in ("ebox", "ebox_lid", "battery_cradle"):
            zr[name] = (float(Vw[:, 2].min()), float(Vw[:, 2].max()))
    want_z = {"ebox": (55.0, 100.0), "ebox_lid": (100.0, 103.0)}
    for name, (lo, hi) in want_z.items():
        if abs(zr[name][0] - lo) > 1e-6 or abs(zr[name][1] - hi) > 1e-6:
            raise SystemExit("%s spans z %s, expected %s" % (name, zr[name], (lo, hi)))
    if abs(zr["battery_cradle"][0] - 103.0) > 1e-6:
        raise SystemExit("battery cradle does not sit on the lid: z min %.4f" % zr["battery_cradle"][0])
    checks["z_range_mm"] = {k: [round(a, 4), round(b, 4)] for k, (a, b) in zr.items()}

    # 3. camera
    back = np.asarray(spec["iso_direction"], dtype=float)
    back /= np.linalg.norm(back)
    right = np.cross([0.0, 0.0, 1.0], back)
    right /= np.linalg.norm(right)
    up = np.cross(back, right)
    cam = np.stack([right, up, back])
    light = np.asarray(spec["key_light_camera"], dtype=float)
    light /= np.linalg.norm(light)

    allc = np.concatenate([Vw @ cam.T for Vw in world])
    xmin, xmax = float(allc[:, 0].min()), float(allc[:, 0].max())
    ymin, ymax = float(allc[:, 1].min()), float(allc[:, 1].max())
    pad = args.pad_px * ss
    s = args.subject_width_in * dpi * ss / (xmax - xmin)  # supersampled px per mm
    W = int(math.ceil((xmax - xmin) * s)) + 2 * pad
    H = int(math.ceil((ymax - ymin) * s)) + 2 * pad
    W += (-W) % ss
    H += (-H) % ss

    def to_px(c):
        return np.stack([(c[:, 0] - xmin) * s + pad, (ymax - c[:, 1]) * s + pad, c[:, 2]], 1)

    # 4. triangles of every instance in pixels
    XY, Z, NC, GRP, base = [], [], [], [], []
    nb = 0
    for (name, leg, R, t), Vw in zip(inst, world):
        p = parts[name]
        q = to_px(Vw @ cam.T)
        F = p["F"]
        XY.append(q[F][:, :, :2])
        Z.append(q[F][:, :, 2])
        NC.append((p["edges"]["normals"] @ R.T) @ cam.T)
        GRP.append(np.full(len(F), PART_GROUP.get(name, 0), dtype=np.int8))
        base.append(nb)
        nb += len(F)
    XY, Z, NC, GRP = np.concatenate(XY), np.concatenate(Z), np.concatenate(NC), np.concatenate(GRP)
    front = NC[:, 2] > 1e-12
    x, y = XY[..., 0], XY[..., 1]
    area = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (y[:, 1] - y[:, 0]) * (x[:, 2] - x[:, 0])
    flip = area < 0
    XYr, Zr = XY.copy(), Z.copy()
    XYr[flip] = XYr[flip][:, [0, 2, 1]]
    Zr[flip] = Zr[flip][:, [0, 2, 1]]
    ras = np.nonzero(front & (np.abs(area) > 1e-9))[0]
    t0 = time.time()
    zbuf, ibuf_r = rasterize(XYr[ras], Zr[ras], W, H)
    ibuf = np.where(ibuf_r >= 0, ras[np.maximum(ibuf_r, 0)], -1)
    print("raster %d x %d px, %d triangles, %.1f s" % (W, H, len(ras), time.time() - t0), flush=True)

    # tone: posterised key light, four steps of the group ramp
    lit = np.clip(NC @ light, 0.0, 1.0)
    tone = np.minimum(np.floor((1.0 - lit) * 4.0), 3).astype(np.int64)
    ramps = np.zeros((4, 4, 3))
    for g, ramp in GROUP_RAMP.items():
        for k, hx in enumerate(tk.TK_PLATE_TONES[ramp]):
            ramps[g, k] = [int(hx[i:i + 2], 16) for i in (0, 2, 4)]
    rgb = np.full((W * H, 3), 255.0)
    cov = ibuf >= 0
    rgb[cov] = ramps[GRP[ibuf[cov]], tone[ibuf[cov]]]
    rgb = rgb.reshape(H // ss, ss, W // ss, ss, 3).mean(axis=(1, 3))
    tone_rgb = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    grp_ss = np.where(cov, GRP[np.maximum(ibuf, 0)].astype(np.int8), np.int8(-1)).reshape(H, W)
    group = grp_ss.reshape(H // ss, ss, W // ss, ss).max(axis=(1, 3)).astype(np.int8)

    # per-triangle depth plane z = a x + b y + c (pixels), for the visibility test
    xa, ya, za = XYr[:, 0, 0], XYr[:, 0, 1], Zr[:, 0]
    xb, yb, zb = XYr[:, 1, 0], XYr[:, 1, 1], Zr[:, 1]
    xc, yc, zc = XYr[:, 2, 0], XYr[:, 2, 1], Zr[:, 2]
    den = (xb - xa) * (yc - ya) - (yb - ya) * (xc - xa)
    den = np.where(np.abs(den) < 1e-12, np.nan, den)
    pa = ((zb - za) * (yc - ya) - (yb - ya) * (zc - za)) / den
    pb = ((xb - xa) * (zc - za) - (zb - za) * (xc - xa)) / den
    pc = za - pa * xa - pb * ya

    # 5. silhouettes and creases
    A, B, KIND, EG = [], [], [], []
    for (name, leg, R, t), Vw, b0 in zip(inst, world, base):
        p = parts[name]
        et = p["edges"]
        g = PART_GROUP.get(name, 0)
        f0 = front[b0 + et["t0"]]
        f1 = np.where(et["t1"] >= 0, front[b0 + np.maximum(et["t1"], 0)], False)
        manifold = et["count"] == 2
        sil = np.where(manifold, f0 != f1, f0 | f1)
        sel_sil = sil
        sel_cr = (et["crease"] & (f0 | f1) & ~sil) if g in HIGHLIGHT else np.zeros_like(sil)
        q = to_px(Vw @ cam.T)
        for kind, sel in ((0, sel_sil), (1, sel_cr)):
            e = et["E"][sel]
            if len(e):
                A.append(q[e[:, 0]])
                B.append(q[e[:, 1]])
                KIND.append(np.full(len(e), kind, dtype=np.int8))
                EG.append(np.full(len(e), g, dtype=np.int8))
    A, B, KIND, EG = np.concatenate(A), np.concatenate(B), np.concatenate(KIND), np.concatenate(EG)
    L = np.hypot(B[:, 0] - A[:, 0], B[:, 1] - A[:, 1])
    n = np.maximum(2, np.ceil(L).astype(np.int64) + 1)
    offs = np.cumsum(n) - n
    eid = np.repeat(np.arange(len(A)), n)
    kk = np.arange(int(n.sum())) - offs[eid]
    tt = kk / (n[eid] - 1)
    S = A[eid] + tt[:, None] * (B[eid] - A[eid])
    ix = np.clip(np.floor(S[:, 0]).astype(np.int64), 0, W - 1)
    iy = np.clip(np.floor(S[:, 1]).astype(np.int64), 0, H - 1)
    zmin3 = ndimage.minimum_filter(zbuf.reshape(H, W), size=3, mode="nearest")
    vis_a = S[:, 2] >= zmin3[iy, ix] - DEPTH_EPS_MM
    cover = ibuf.reshape(H, W)[iy, ix]
    cv = np.maximum(cover, 0)
    plane = pa[cv] * S[:, 0] + pb[cv] * S[:, 1] + pc[cv]
    vis_b = (cover < 0) | (S[:, 2] >= np.nan_to_num(plane, nan=np.inf) - DEPTH_EPS_MM)
    vis = vis_a | vis_b
    prev = np.r_[False, vis[:-1]] & (kk > 0)
    nxt = np.r_[vis[1:], False] & (kk < n[eid] - 1)
    starts = np.nonzero(vis & ~prev)[0]
    ends = np.nonzero(vis & ~nxt)[0]
    if len(starts) != len(ends):
        raise SystemExit("run bookkeeping failed")
    seg = np.stack([S[starts, :2], S[ends, :2]], 1)
    run_len = np.hypot(seg[:, 1, 0] - seg[:, 0, 0], seg[:, 1, 1] - seg[:, 0, 1])
    keep = run_len > MIN_RUN_SS_PX
    seg, seg_eid = seg[keep], eid[starts][keep]
    lines, kinds, groups = [], [], []
    for kind in (0, 1):
        for g in GROUPS:
            m = (KIND[seg_eid] == kind) & (EG[seg_eid] == g)
            for pl in chain(seg[m]):
                pl = thin(pl / ss, DP_TOL_FINAL_PX)
                if len(pl) >= 2:
                    lines.append(pl.astype(np.float32))
                    kinds.append(kind)
                    groups.append(g)
    pts = np.concatenate(lines) if lines else np.zeros((0, 2), np.float32)
    starts_out = np.cumsum([0] + [len(pl) for pl in lines])[:-1]
    print("edges: %d candidates, %d samples, %d visible runs, %d polylines, %d points"
          % (len(A), len(S), len(seg), len(lines), len(pts)), flush=True)

    # anchors for callouts: the point of each highlighted group farthest from
    # any other group or the ground (distance transform), in final pixels
    anchors = {}
    for g in HIGHLIGHT:
        mask = group == g
        if not mask.any():
            raise SystemExit("%s is not visible" % GROUPS[g])
        dist = ndimage.distance_transform_edt(mask)
        yy, xx = np.unravel_index(int(np.argmax(dist)), dist.shape)
        anchors[GROUPS[g]] = {"x_px": float(xx + 0.5), "y_px": float(yy + 0.5),
                              "clearance_px": float(dist[yy, xx]), "visible_px": int(mask.sum())}

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    npz = DATA_DIR / "fig01_lineart.npz"
    np.savez_compressed(npz, tone_rgb=tone_rgb, group=group, pts=pts,
                        starts=np.asarray(starts_out, np.int64), kind=np.asarray(kinds, np.int8),
                        group_of_line=np.asarray(groups, np.int8))
    face_tones = {}
    for g in HIGHLIGHT:
        face_tones[GROUPS[g]] = {lbl: int(min(math.floor((1 - max(0.0, min(1.0, float((cam @ nv) @ light)))) * 4), 3))
                                 for lbl, nv in (("+X fore wall", np.array([1.0, 0, 0])),
                                                 ("-Y side wall", np.array([0, -1.0, 0])),
                                                 ("+Z top", np.array([0, 0, 1.0])))}
    meta = {
        "what": "Figure 1(a) line-art plate of dog1 from the committed STEP twins (P2 plate)",
        "repo": "dog1", "pin": PIN,
        "command": "python figures/src/fig01_lineart.py build/dog1-3b88c5e --subject-width-in %g --pad-px %d"
                   % (args.subject_width_in, args.pad_px),
        "inputs_checked_against_pin": sorted(BLOBS) + ["stl/step/%s.step" % k for k in sorted(STEP_BLOBS)],
        "view": {"projection": "orthographic three-quarter view", "direction": list(spec["iso_direction"]),
                 "elevation_deg": round(math.degrees(math.asin(back[2])), 2),
                 "camera_rows_right_up_back": cam.round(6).tolist(),
                 "note": "house iso; front of the robot to the lower right, its right side (-Y) toward the viewer"},
        "light": {"key_light_camera": list(spec["key_light_camera"]), "tone": "lit = clip(n.L, 0, 1); "
                  "tone = min(floor((1 - lit) * 4), 3), key light only", "face_tones": face_tones},
        "tones": {GROUPS[g]: {"ramp": GROUP_RAMP[g], "hex": list(tk.TK_PLATE_TONES[GROUP_RAMP[g]])} for g in GROUPS},
        "edges": {"crease_deg": crease_deg, "silhouette": "faces on either side differ in facing",
                  "crease": "dihedral above crease_deg, highlighted parts only (ghost parts: silhouettes only)",
                  "visibility": "visible if depth >= 3x3 minimum of the depth buffer - %g mm (as the tkhand "
                                "renderer) OR depth >= the plane of the triangle covering the sample - %g mm"
                                % (DEPTH_EPS_MM, DEPTH_EPS_MM),
                  "min_run_ss_px": MIN_RUN_SS_PX, "douglas_peucker_final_px": DP_TOL_FINAL_PX},
        "deviation": "The plane-depth test is added to the tkhand 3x3 minimum-filter test, which hides "
                     "valley creases where the depth gradient is steep at this elevation.",
        "raster": {"dpi": dpi, "supersample": ss, "downsample": "box filter", "final_px": [W // ss, H // ss],
                   "px_per_mm_final": round(s / ss, 6), "subject_width_in": args.subject_width_in,
                   "pad_px": args.pad_px, "origin": {"x_mm_at_px0": xmin - pad / s, "y_mm_at_px0": ymax + pad / s}},
        "mesh": {"linear_mm": MESH_LINEAR_MM, "angular_rad": MESH_ANGULAR_RAD, "weld_mm": WELD_MM,
                 "bbox_tolerance_mm": BBOX_TOL_MM},
        "parts": {n: p["meta"] for n, p in parts.items()},
        "groups": {str(g): {"name": GROUPS[g], "ramp": GROUP_RAMP[g]} for g in GROUPS},
        "anchors_final_px": anchors,
        "stand_joints_rad": {leg: [round(float(v), 9) for v in q] for leg, q in stand.items()},
        "instances": [{"part": n, "leg": leg, "group": GROUPS[PART_GROUP.get(n, 0)],
                       "R": np.round(R, 9).tolist(), "t_mm": np.round(t, 6).tolist()} for n, leg, R, t in inst],
        "checks": checks,
        "not_drawn_not_committed_as_geometry": list(NOT_DRAWN),
        "licence": "README.md: no licence has been chosen yet; all rights reserved by the owner",
        "counts": {"instances": len(inst), "triangles_rastered": int(len(ras)), "edge_candidates": int(len(A)),
                   "polylines": len(lines), "points": int(len(pts))},
        "npz_sha256": sha256_bytes(npz.read_bytes()),
        "tools": tool_versions(),
        "seconds": round(time.time() - t_start, 1),
    }
    text = json.dumps(meta, indent=1, ensure_ascii=False) + "\n"
    if re.search(r"/(?:Users|home)/", text):
        raise SystemExit("absolute home path in the JSON")
    (DATA_DIR / "fig01_lineart.json").write_text(text, encoding="utf-8")
    print("wrote %s and %s (%.1f s)" % (npz.name, "fig01_lineart.json", time.time() - t_start))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
