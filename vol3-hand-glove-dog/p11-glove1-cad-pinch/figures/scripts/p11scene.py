"""glove1 scene for the Paper 11 plates (Figs 1 and 6), as p11render Items.

Everything comes from one glove1 revision tree (p11common.use_revision):
- the printed parts are the revision's own STL files, posed with cad.assembly.instances()
  and cad.assembly.link_frames(), exactly as cad.check.Scene.pose() does;
- the 13 XL330 servos are cad.check._servo(), the checker's envelope box plus horn disc;
- the pushrods and M2 ball links are display solids sized from cad/parameters.py (rod
  ROD_D, ball-link eye BALL_LINK_D at each ball centre, stem barrel BALL_LINK_BARREL_D from
  BALL_LINK_D/2 to BALL_LINK_STEM_LEN along the rod), placed with cad.assembly.rods() and
  cad.kinematics.hand_balls();
- the operator's hand is cad.assembly.hand_capsules() and palm_box(): the reference model
  the checker uses, never a scan. It is drawn as a ghost.
The execution-only stand-in hand and arm adapter STLs are never instanced.
"""

from __future__ import annotations

import math

import numpy as np
import trimesh

import p11common as pc
import p11render as pr

OUTBOARD_SHAPES = ("link1_index", "link1_ring", "link2_index", "link2_ring")  # new at R12 (outboard elbow step)
SIZE_SHAPES = ("saddle", "thumb_saddle", "thumb_ip_link", "thumb_ip_coupler")  # one STL per hand size
DISPLAY_SECTIONS = 48
_MESH_CACHE: dict = {}


def tone_of(inst):
    if inst.shape == "servo":
        return "metal"
    if inst.shape in OUTBOARD_SHAPES:
        return "subject"
    return "neutral"


def part_mesh(R, shape):
    key = (R.rev, shape)
    if key not in _MESH_CACHE:
        if shape == "servo":
            _MESH_CACHE[key] = R.C._servo()
        else:
            _MESH_CACHE[key] = trimesh.load(R.root / "stl" / ("%s.stl" % shape), force="mesh")
    return _MESH_CACHE[key]


def cylinder_between(p0, p1, radius, sections=DISPLAY_SECTIONS):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    length = float(np.linalg.norm(p1 - p0))
    m = trimesh.creation.cylinder(radius=radius, height=length, sections=sections)
    m.apply_translation((0.0, 0.0, length / 2.0))
    m.apply_transform(trimesh.geometry.align_vectors((0, 0, 1), (p1 - p0) / length))
    m.apply_translation(p0)
    return m


def sphere_at(c, radius, subdivisions=3):
    m = trimesh.creation.icosphere(subdivisions=subdivisions, radius=radius)
    m.apply_translation(np.asarray(c, float))
    return m


def capsule_between(p0, p1, radius, count=(16, 32)):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    length = float(np.linalg.norm(p1 - p0))
    m = trimesh.creation.capsule(height=length, radius=radius, count=list(count))
    m.apply_translation((0.0, 0.0, length / 2.0))
    m.apply_transform(trimesh.geometry.align_vectors((0, 0, 1), (p1 - p0) / length))
    m.apply_translation(p0)
    return m


def box_mesh(extents):
    (x0, x1), (y0, y1), (z0, z1) = extents
    m = trimesh.creation.box((x1 - x0, y1 - y0, z1 - z0))
    m.apply_translation(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0))
    return m


def ball_link_meshes(P, ball, toward):
    """One M2 ball link: eye at the ball centre plus its stem barrel pointing at `toward`."""
    ball, toward = np.asarray(ball, float), np.asarray(toward, float)
    u = (toward - ball) / float(np.linalg.norm(toward - ball))
    eye = sphere_at(ball, P.BALL_LINK_D / 2.0)
    barrel = cylinder_between(ball + u * P.BALL_LINK_D / 2.0, ball + u * P.BALL_LINK_STEM_LEN,
                              P.BALL_LINK_BARREL_D / 2.0)
    return eye, barrel


def pushrod_items(R, size, q, fingers=None, ramp="neutral"):
    """Six pushrods: Ø ROD_D rod between the two stem barrels, ball links at both ends."""
    P, A = R.P, R.A
    out = []
    for name, (p0, p1) in A.rods(size, q).items():
        f = name.split("_rod_")[0]
        if fingers is not None and f not in fingers:
            continue
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        u = (p1 - p0) / float(np.linalg.norm(p1 - p0))
        a, b = p0 + u * P.BALL_LINK_STEM_LEN, p1 - u * P.BALL_LINK_STEM_LEN
        out.append(pr.mesh_item(name, cylinder_between(a, b, P.ROD_D / 2.0, sections=24), ramp=ramp))
        for end, (c, t) in (("crank", (p0, p1)), ("arm", (p1, p0))):
            eye, barrel = ball_link_meshes(P, c, t)
            out.append(pr.mesh_item("%s_%s_eye" % (name, end), eye, ramp=ramp))
            out.append(pr.mesh_item("%s_%s_barrel" % (name, end), barrel, ramp=ramp))
    return out


def saddle_link_items(R, size, q, frames, fingers=None, ramp="neutral"):
    """The link2-to-saddle M2 ball link of each finger arm: eye at the saddle ball, barrel along link2
    (ring: tilted with the angled link2_ring tip, cad.check.finger_link2_barrel_local)."""
    P, K, C = R.P, R.K, R.C
    balls = K.hand_balls(P.HANDS[size], K.full(q))
    out = []
    for f in P.FINGERS:
        if fingers is not None and f not in fingers:
            continue
        local = C.finger_link2_barrel_local(f) if hasattr(C, "finger_link2_barrel_local") else np.eye(4)
        xf = frames["%s_link2" % f] @ local
        z0, z1 = P.LINK2 - P.BALL_LINK_STEM_LEN, P.LINK2 - P.BALL_LINK_D / 2.0
        a = xf[:3, :3] @ np.array([0.0, 0.0, z0]) + xf[:3, 3]
        b = xf[:3, :3] @ np.array([0.0, 0.0, z1]) + xf[:3, 3]
        out.append(pr.mesh_item("%s_saddle_barrel" % f, cylinder_between(a, b, P.BALL_LINK_BARREL_D / 2.0), ramp=ramp))
        out.append(pr.mesh_item("%s_saddle_eye" % f, sphere_at(balls[f], P.BALL_LINK_D / 2.0), ramp=ramp))
    return out


def hand_items(R, size, q, count=(16, 32), digits=None, palm=True, ghost=True, ramp="ghost"):
    out = []
    for name, (p0, p1, r) in R.A.hand_capsules(size, q).items():
        if digits is not None and name.split("_")[0] not in digits:
            continue
        out.append(pr.mesh_item("hand_" + name, capsule_between(p0, p1, r, count), ramp=ramp, ghost=ghost))
    if palm:
        out.append(pr.mesh_item("hand_palm", box_mesh(R.A.palm_box(size)), ramp=ramp, ghost=ghost))
    return out


def glove_items(R, size, q, *, skip=(), tones=None, rods=True, hand=True, hand_count=(16, 32)):
    """Every printed part and servo of glove1 posed at q, plus pushrods, ball links and the ghost hand.
    Returns (items, shapes used)."""
    A = R.A
    frames = A.link_frames(size, q)
    items, shapes = [], set()
    for inst in A.instances(size):
        if inst.name in skip or inst.shape in skip:
            continue
        xf = frames[inst.link] @ inst.local
        ramp = (tones or {}).get(inst.name) or tone_of(inst)
        items.append(pr.mesh_item(inst.name, part_mesh(R, inst.shape), xf, ramp=ramp))
        shapes.add(inst.shape)
    if rods:
        items += pushrod_items(R, size, q)
        items += saddle_link_items(R, size, q, frames)
    if hand:
        items += hand_items(R, size, q, count=hand_count)
    return items, shapes


def sources(R, shapes):
    return [pc.stl_source(R.rev, s) for s in sorted(shapes) if s != "servo"]


def instance_names(R, size):
    return [(i.name, i.shape, i.link) for i in R.A.instances(size)]


def unit(v):
    v = np.asarray(v, float)
    return v / math.sqrt(float(v @ v))
