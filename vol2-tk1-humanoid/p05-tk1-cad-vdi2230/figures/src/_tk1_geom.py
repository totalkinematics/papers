"""Read-only tk1 geometry for the P05 hero plate.

Imports the robot repository's own CAD generator (`cad.assembly`) from a checkout pinned at commit 744e8cc and
tessellates every placed solid with OpenCASCADE. Nothing is written inside any robot checkout:

* `cad.lib.vendor.load` is replaced by an uncached loader that runs the same steps as the original on a cache miss
  (import STEP, find the rotation axis with the repository's own `_axis_center`, translate, optionally rotate), so
  the BREP cache in `cad/.cache` is never written;
* the SO-101 loader is pointed at the vendor folder of the checkout given in TK_ROBOT_VENDOR;
* bytecode writing is off.

Environment
  TK_ROBOT_GEOM    robot checkout at the pinned commit (read-only)
  TK_ROBOT_VENDOR  robot checkout whose cad/vendor holds the fetched vendor STEP files (tools/fetch_vendor.py pins
                   their SHA-256); defaults to TK_ROBOT_GEOM
Usage
  python _tk1_geom.py <cache folder> [zero|default]
      writes tk1_mesh_<pose>.npz and tk1_mesh_<pose>.json into the cache folder. Poses:
      zero     every joint at 0 rad: straight legs, the configuration docs/plan.md:22 measures the envelope in
      default  cad.check.default_pose(), the spec JOINTS defaults (knees bent 0.4 rad)
"""

from __future__ import annotations

import functools
import gc
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

import numpy as np  # noqa: E402

PINNED = "744e8cc02dbf9c0f8e2f43c10afbf1364e660847"
LIN_DEFLECTION = 0.1   # mm, cad_plate_spec tessellation
ANG_DEFLECTION = 0.2   # rad
LEG_LINKS = ("hip_yaw_link", "hip_roll_link", "thigh", "shin", "ankle", "foot")
ARM_LINKS = ("shoulder_pitch_link", "shoulder_roll_link", "upper_arm", "forearm", "hand", "finger")
HEAD_LINKS = ("neck", "head")


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _roots() -> tuple[Path, Path]:
    geom = Path(os.environ["TK_ROBOT_GEOM"]).resolve()
    vendor = Path(os.environ.get("TK_ROBOT_VENDOR", str(geom))).resolve()
    return geom, vendor


def import_robot():
    """Import the generator from the pinned checkout with read-only vendor loaders. Returns (modules, used files)."""
    geom, vendor_root = _roots()
    if str(geom) not in sys.path:
        sys.path.insert(0, str(geom))
    import cadquery as cq

    from cad.lib import hardware as H
    from cad.lib import vendor as V

    used: dict[str, Path] = {}
    V.VENDOR_DIR = vendor_root / "cad" / "vendor" / "robstride"
    H.SO101_DIR = vendor_root / "cad" / "vendor" / "so101"

    @functools.cache
    def load(pose):  # same steps as cad.lib.vendor.load on a cache miss, without writing the cache
        source = V.VENDOR_DIR / pose.file
        used[f"cad/vendor/robstride/{pose.file}"] = source
        raw = cq.importers.importStep(str(source)).val()
        x, y = V._axis_center(raw)
        shape = raw.translate(cq.Vector(-x, -y, -pose.mount_face_z))
        if pose.body_toward_plus_z:
            shape = shape.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
        return shape

    @functools.cache
    def so101(file: str):
        path = H.SO101_DIR / file
        used[f"cad/vendor/so101/{file}"] = path
        return cq.importers.importStep(str(path)).val()

    V.load = load
    H._so101 = so101
    from cad import assembly as A
    from cad import check as C
    from cad import waist as WA
    from cad import wheels as WH

    return {"cq": cq, "A": A, "C": C, "waist": WA, "wheels": WH}, used


# ----------------------------------------------------------------------------------------------- tessellation
def tessellate(shape) -> tuple[np.ndarray, np.ndarray]:
    """Welded float32 vertices (mm) and int32 triangles, outward winding, for one placed solid."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    w = shape.wrapped
    BRepMesh_IncrementalMesh(w, LIN_DEFLECTION, False, ANG_DEFLECTION, False)
    verts, tris = [], []
    base = 0
    exp = TopExp_Explorer(w, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        exp.Next()
        if tri is None:
            continue
        n = tri.NbNodes()
        m = tri.NbTriangles()
        if n == 0 or m == 0:
            continue
        pts = np.empty((n, 3), dtype=np.float64)
        for i in range(1, n + 1):
            p = tri.Node(i)
            pts[i - 1] = (p.X(), p.Y(), p.Z())
        trsf = loc.Transformation()
        M = np.array([[trsf.Value(r, c) for c in range(1, 5)] for r in range(1, 4)])
        pts = pts @ M[:, :3].T + M[:, 3]
        idx = np.empty((m, 3), dtype=np.int64)
        for i in range(1, m + 1):
            idx[i - 1] = tri.Triangle(i).Get()
        idx -= 1
        flip = (face.Orientation() == TopAbs_REVERSED) != (np.linalg.det(M[:, :3]) < 0)
        if flip:
            idx = idx[:, ::-1]
        verts.append(pts)
        tris.append(idx + base)
        base += n
    if not verts:
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32)
    V = np.vstack(verts)
    F = np.vstack(tris)
    key = np.round(V * 1e4).astype(np.int64)  # weld at 0.1 micrometre
    _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
    V = V[first]
    F = inverse.reshape(-1)[F]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    F = F[ok]
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area2 = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    F = F[area2 > 1e-12]
    vol = np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6.0
    if vol < 0:
        F = F[:, ::-1]
    return V.astype(np.float32), F.astype(np.int32)


# ----------------------------------------------------------------------------------------------- extraction
def _group(item, leg_names: list[str]) -> str:
    link = item.link
    if link == "base":
        if item.part_id == "P02":
            return "legs"
        if item.component is not None and any(n in item.component.key for n in leg_names):
            return "legs"
        return "top"
    if link in HEAD_LINKS:
        return "head"
    for side in ("left_", "right_"):
        if link.startswith(side):
            rest = link[len(side):]
            if rest in LEG_LINKS:
                return "legs"
            if rest in ARM_LINKS:
                return "top"
    raise ValueError(f"unclassified link {link!r} for {item.label}")


def _ramp(item) -> str:
    return "neutral" if item.part_id is not None else "metal"


POSE_SOURCES = {
    "zero": "joint zero: every spec JOINTS angle at 0 rad (straight legs, the configuration of docs/plan.md:22)",
    "default": "cad.check.default_pose(): the spec JOINTS defaults",
}


def extract(cache: Path, pose_name: str = "zero") -> dict:
    t0 = time.time()
    cache.mkdir(parents=True, exist_ok=True)
    geom, vendor_root = _roots()
    mods, used = import_robot()
    A, C, WA, WH = mods["A"], mods["C"], mods["waist"], mods["wheels"]
    from spec.robot import LEG_JOINTS

    leg_names = [j.name.replace("_", " ") for j in LEG_JOINTS]
    pose = C.default_pose()
    if pose_name == "zero":
        pose = {k: 0.0 for k in pose}
    elif pose_name != "default":
        raise ValueError(f"unknown pose {pose_name!r}")
    placed = A.world_shapes(pose)
    print(f"[geom] {len(placed)} robot items placed in {time.time() - t0:.0f} s", flush=True)

    # Robot envelope from the exact B-rep boxes, taken before anything is tessellated: placed solids share their
    # TShapes, and once a triangulation is attached Shape.BoundingBox() returns the looser box built from it.
    boxes = []
    for item, shape in placed:
        bb = shape.BoundingBox()
        boxes.append((item, (bb.xmin, bb.ymin, bb.zmin), (bb.xmax, bb.ymax, bb.zmax)))

    items, V_all, F_all = [], [], []
    vo = fo = 0

    def add(label, group, ramp, shape, extra):
        nonlocal vo, fo
        V, F = tessellate(shape)
        items.append({"label": label, "group": group, "ramp": ramp, "v0": vo, "nv": len(V), "f0": fo, "nf": len(F),
                      **extra})
        V_all.append(V)
        F_all.append(F)
        vo += len(V)
        fo += len(F)

    for item, shape in placed:
        add(item.label, _group(item, leg_names), _ramp(item), shape,
            {"link": item.link, "part_id": item.part_id, "mass_kg": item.mass, "kind": "part" if item.part_id else "component",
             "component": item.component.name if item.component is not None else None})
    print(f"[geom] robot tessellated: {fo} triangles, {time.time() - t0:.0f} s", flush=True)
    gc.collect()

    # Fastener sites from the generator's own actuator frames (the geometry cad.check.bolt_problems probes).
    poses = A.link_transforms(pose)
    actuators = []
    for item, _ in placed:
        comp = item.component
        if comp is None or comp.actuator is None or comp.frame is None:
            continue
        g = comp.actuator.geometry
        link_mm = A.link_matrix_mm(poses[item.link])

        def world(points, z, _frame=comp.frame, _flip=item.flipped, _link=link_mm):
            out = []
            for x, y in points:
                p = _frame[:3, :3] @ np.array([x, y, z]) + _frame[:3, 3]
                if _flip:
                    p[1] = -p[1]
                out.append((_link[:3, :3] @ p + _link[:3, 3]).tolist())
            return out

        axis = comp.frame[:3, 2].copy()
        if item.flipped:
            axis[1] = -axis[1]
        axis_w = (link_mm[:3, :3] @ axis).tolist()
        centre_w = world([(0.0, 0.0)], g.output_height)[0]
        if comp.rear_mounted:
            housing = world(list(g.rear_bolts.points()), -g.body_length)
            housing_kind = "rear"
        else:
            housing = world(list(g.body_bolts.points()), 0.0)
            housing_kind = "body"
        actuators.append({
            "label": item.label, "key": comp.key, "model": comp.actuator.model, "link": item.link,
            "flipped": item.flipped, "group": _group(item, leg_names),
            "output_thread": g.output_bolts.thread, "output_count": g.output_bolts.count,
            "output_pcd_mm": g.output_bolts.pcd if hasattr(g.output_bolts, "pcd") else None,
            "output": world(list(g.output_bolts.points()), g.output_height), "output_centre": centre_w,
            "output_axis": axis_w, "housing_kind": housing_kind, "housing": housing,
            "housing_thread": (g.rear_bolts if comp.rear_mounted else g.body_bolts).thread,
        })

    # Envelopes with and without the phone (whose frame is printed with H02), from the boxes taken above.
    def envelope(keep):
        sel = [(lo_, hi_) for it_, lo_, hi_ in boxes if keep(it_)]
        return {"lo": [min(s[0][k] for s in sel) for k in range(3)], "hi": [max(s[1][k] for s in sel) for k in range(3)]}

    def is_phone(it_):
        return it_.component is not None and "phone" in (it_.label + it_.component.name).lower() and "speaker" not in it_.label

    env_all = envelope(lambda it_: True)
    env_no_phone = envelope(lambda it_: not is_phone(it_))
    env_no_phone_frame = envelope(lambda it_: not is_phone(it_) and it_.part_id not in ("H02", "H04"))
    phone_top = max(hi_[2] for it_, lo_, hi_ in boxes if is_phone(it_))
    top_item = max(boxes, key=lambda r: r[2][2])[0].label
    lo, hi = np.array(env_all["lo"]), np.array(env_all["hi"])

    # Ghost strip: the wheeled lower module and the stand (built in the base frame), and the bench fixtures.
    ghost_counts = {}
    for name in ("wheels", "stand"):
        module = A.lower_modules()[name]
        n = 0
        for g_item in A.place(module):
            shape = g_item.solid
            if g_item.link == "base":
                moved = shape
            elif g_item.link in ("left_wheel", "right_wheel"):
                sign = 1.0 if g_item.link == "left_wheel" else -1.0
                moved = shape.translate(mods["cq"].Vector(0.0, sign * WH.WHEEL_Y, WH.AXLE_Z))
            else:
                raise ValueError(f"no placement for lower-module link {g_item.link}")
            add(g_item.label, f"ghost_{name}", "ghost", moved,
                {"link": g_item.link, "part_id": g_item.part_id, "mass_kg": g_item.mass,
                 "kind": "part" if g_item.part_id else "component",
                 "component": g_item.component.name if g_item.component is not None else None})
            n += 1
        ghost_counts[name] = n
        gc.collect()
    fx = A.fixtures()
    nfx = 0
    skipped = []
    for part in fx.parts:
        if part.link != "base":  # bench fixtures have no placement: kept in their own generator frame
            skipped.append(f"{part.id} (link {part.link})")
            add(f"{part.id} {part.name}", "bench_native", "ghost", part.solid,
                {"link": part.link, "part_id": part.id, "count": part.count, "kind": "part", "component": None,
                 "frame": "own generator frame (unplaced)"})
            continue
        add(f"{part.id} {part.name}", "ghost_bench", "ghost", part.solid,
            {"link": part.link, "part_id": part.id, "count": part.count, "kind": "part", "component": None})
        nfx += 1
    for comp in fx.components:
        if comp.link != "base":
            skipped.append(f"{comp.key} (link {comp.link})")
            continue
        add(comp.key, "ghost_bench", "ghost", comp.solid,
            {"link": comp.link, "part_id": None, "kind": "component", "component": comp.name})
        nfx += 1
    ghost_counts["bench"] = nfx
    print(f"[geom] ghosts tessellated: {fo} triangles total, {time.time() - t0:.0f} s", flush=True)

    # Mass roll-up exactly as cad/export.py mass_rollup() (not imported: it pulls in the simulator).
    groups: dict[str, float] = {}
    for it in A.placed_items():
        groups[it.group] = groups.get(it.group, 0.0) + it.mass
    groups["fasteners"] = sum(f.mass for f in A.robot_fasteners())

    V = np.vstack(V_all)
    F = np.vstack(F_all)
    np.savez(cache / f"tk1_mesh_{pose_name}.npz", V=V, F=F)
    meta = {
        "pinned_commit": PINNED,
        "pose": {"name": pose_name, "source": POSE_SOURCES[pose_name],
                 "angles_rad": {k: float(v) for k, v in pose.items()}},
        "tessellation": {"linear_mm": LIN_DEFLECTION, "angular_rad": ANG_DEFLECTION, "relative": False,
                         "weld_mm": 1e-4},
        "items": items,
        "actuators": actuators,
        "waist": {"z_mm": float(WA.WAIST_Z), "tab_mm": float(WA.TAB), "screws_xy_mm": [list(s) for s in WA.SCREWS],
                  "nut": WA.NUT_SKU, "tab_torque_nm": float(WA.TAB_TORQUE), "threadlocker": WA.TAB_THREADLOCKER},
        "bbox_mm": env_all,
        "bbox_no_phone_mm": env_no_phone,
        "bbox_no_phone_no_H02_H04_mm": env_no_phone_frame,
        "bbox_source": ("B-rep bounding boxes (cadquery Shape.BoundingBox, optimal) of the placed robot solids, "
                        "taken before tessellation"),
        "phone_top_z_mm": phone_top,
        "top_item": top_item,
        "ghost_counts": ghost_counts,
        "ghost_skipped": skipped,
        "mass_rollup_kg": groups,
        "vendor_files": {k: {"sha256": _sha(p), "bytes": p.stat().st_size} for k, p in sorted(used.items())},
        "triangles": int(len(F)),
        "vertices": int(len(V)),
        "seconds": round(time.time() - t0, 1),
    }
    (cache / f"tk1_mesh_{pose_name}.json").write_text(json.dumps(meta, indent=1))
    print(f"[geom] wrote {len(F)} triangles, {len(V)} vertices in {time.time() - t0:.0f} s", flush=True)
    return meta


if __name__ == "__main__":
    extract(Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) > 2 else "zero")
