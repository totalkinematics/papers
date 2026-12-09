"""Figure 1: hero exploded plate of hand1 at HOME (P3 exploded view).

All 70 instances of the 55 printed STL files of the tkhand checkout are posed with
cad/kinematics.py at HOME (all 18 joint angles 0) and exploded along the assembly
directions of the repository's build guide (tools/guide/book.py), with larger
magnitudes so that every part and every actuated joint gap reads at this scale. Two
sub-assemblies stand side by side at one common scale: the hand (palm fixed: digits,
thumb, palm cover and Cardan wrist gimbal) and the split forearm (spine fixed: shells,
servo spools, wrist bay and roll stage). The upper-left inset is the assembled HOME
pose at a smaller scale (flat t1 tones, no creases).

Rendering: house posterised hidden-line renderer (_p09_render.py, after tkhand
tools/guide/render.py), orthographic house view (1, 1, 0.6), four tones per ramp, key
light only, silhouettes 0.9 pt, creases 0.5 pt. Each exploded trace line joins a part's
attachment point to the same point on its exploded parent; it is drawn as 0.4 pt slate
dashes on the white ground only. Badges J01-J18 sit on the trace line of the joint they
mark (the line between the joint's parent and child parts): filled circles for the 15
MG90S joints, filled squares for the 3 MG996R joints, each with its 7 pt code. Every
placement decision (badges, labels, trace clipping, inset, triad) is made on a 200 dpi
occupancy grid of the same geometry, so drafts and the final agree; the final is then
checked again at its own resolution.

Environment: P09_DRAFT=<dir> writes drafts there; P09_DPI overrides 600 dpi;
P09_PREVIEW=1 writes a fast low-resolution composition check (not a deliverable).
"""

import dataclasses
import gc
import hashlib
import json
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402
import _p09_layout as L  # noqa: E402
import _p09_render as R  # noqa: E402

STEM = "plates/hand1-assembly-exploded"
TEX = "sections/03_system_overview.tex"
DRAFT = bool(os.environ.get("P09_DRAFT"))
PREVIEW = bool(os.environ.get("P09_PREVIEW"))
DPI = int(os.environ.get("P09_DPI") or (120 if PREVIEW else 600))
SS = 1 if PREVIEW else 2
# Edge pieces: the renderer drops every visible edge piece shorter than 0.3 output px (as the reference
# tools/guide/render.py L323 does). Where a finely tessellated rim is seen end-on, a run of such pieces
# is the outline itself (forearm_shell_dorsal_hub: rim edges of 0.22-0.29 px left an 11.6 px break at
# 600 dpi). The final renders keep every piece and drop chained polylines shorter than 0.3 px instead.
EDGE_PIECE_MIN_PX = 0.0
LINE_MIN_PX = 0.3
LDPI = 200                          # layout grid resolution (all placement decisions)
W, H = 6.5, 4.85
INSET_RATIO = 0.4                   # inset scale / main scale
if PREVIEW:
    H = float(os.environ.get("P09_H") or H)
    INSET_RATIO = float(os.environ.get("P09_IR") or INSET_RATIO)
VIEW_DIR = (1.0, 1.0, 0.6)
FILL = 0.85                         # both column frames (one common scale)
LIFT = 0.010                        # subject centre above the frame centre, fraction of frame height
GUTTER = 0.14                       # between the two column frames, inches
INSET_FILL = 0.82
ORDER = ("hand", "forearm")
FS = 7.0
MARKER = {"MG90S": ("o", 4.2), "MG996R": ("s", 3.8)}          # matplotlib marker, size in pt
R_MARK = {"MG90S": 4.2 / 2.0 / 72.0, "MG996R": 3.8 / math.sqrt(2.0) / 72.0}   # clearance radius, in
TRACE_DASH = (3.0, 2.0)             # pt (lines.scale_dashes is off in the house style)
CLR_TRACE = 0.012                   # trace dashes keep this far from any part, in
CLR_MARK = 0.022                    # badge marker edge to parts and to other trace lines
CLR_LABEL = 0.028                   # label ink to parts
CLR_LABEL_TRACE = 0.012             # label ink to trace lines (its own line too, except inline U/D labels)
CLR_LABEL_LABEL = 0.03              # label ink to label ink (window extents never overlap either)
MARK_GAP = 0.03                     # between the edges of two badge markers
OTHER_MARK = 0.12                   # label ink to any other badge's marker centre
KEEP = 64                           # candidates kept per badge for the joint search
NODE_LIMIT = 400000                 # branch-and-bound nodes per group of interacting badges
CLIP_LABEL = 0.015                  # trace lines stop this far from a label box
MIN_RUN = 0.04                      # shorter trace stretches are not drawn
LINE_BESIDE = 0.04                  # visible own line next to a badge marker, at least
STEP_M = 0.006                      # marker candidate step along the line
EDGE = 0.04                         # labels keep this far from the figure edge
TYPES = ("R", "L", "NE", "SE", "NW", "SW", "U", "D")
TYPE_PEN = {"R": 0.0, "L": 0.01, "NE": 0.05, "SE": 0.05, "NW": 0.06, "SW": 0.06, "U": 0.09, "D": 0.09}

# Explode magnitudes (mm). Directions follow tools/guide/book.py; magnitudes are larger
# than the guide's (which explodes one step per page) so that the parts and the joint
# gaps separate at this scale. Every value is recorded per instance in the plate sidecar.
E = {
    "knuckle": 75.0,        # knuckle out of its palm slot along knuckle +Z (guide 34, L554)
    "proximal": 45.0,       # proximal off the knuckle along knuckle +Z (guide 16, s6)
    "intermediate": 40.0,   # intermediate off the proximal (guide 16, s3)
    "distal": 20.0,         # distal off the intermediate (guide 14, s4)
    "coupler": 32.0,        # coupler link off the proximal's ear along local +-X (guide +X 12, s2 L485); this far so the trace from the ear shows
    "pad": 26.0,            # pad off the distal along its local -Y (guide 14, L511)
    "thumb_base": 30.0,     # thumb base along -Y (guide 30, L596)
    "thumb_rotor": 60.0,    # pinion and rotor along +Z off the thumb base (guide 30, L599)
    "thumb_meta": 45.0,     # metacarpal along its +Z off the rotor (guide 22, L631)
    "thumb_prox": 45.0,     # thumb proximal along metacarpal +Z (guide 16, L620-626)
    "thumb_dist": 26.0,     # thumb distal along metacarpal +Z off the proximal (guide 32-16)
    "thumb_coupler": 40.0,  # thumb coupler link along metacarpal +X, its journal axis (guide: metacarpal -Y 18, L620)
    "thumb_pad": 22.0,      # thumb pad along metacarpal -Y off the distal (guide 14)
    "cover": 80.0,          # palm cover along +Y (guide 22, L1524)
    "mount": 40.0,          # wrist hand mount along -Z off the palm (guide 22, L694)
    "ring": 40.0,           # wrist ring along -Z off the mount (guide 34, L674)
    "base": 40.0,           # wrist base along -Z off the ring (guide 40, L697)
    "shell_dorsal": 170.0,  # dorsal shells along +Y (guide 30 / 62, L884-890)
    "shell_palmar": 170.0,  # palmar shells along -Y (guide 30 / 62), clear of the -Y spools and bay
    "spool": 80.0,          # MG90S spools along +-Y (guide 24, L774)
    "wspool": 80.0,         # wrist spools J16 +Y, J17 -Y (guide 30, L795)
    "bay": 50.0,            # wrist forks, brackets, sheaves along +-Y (guide 34, L833-834)
    "hub": 30.0,            # roll hub along -Z off the spine (guide 34, L1369)
    "floor": 60.0,          # coil floor along -Z off the hub (guide 40, L1366)
    "rbase": 65.0,          # roll base along -Z off the coil floor (guide 70, L1374)
}
if PREVIEW and os.environ.get("P09_E"):
    E.update(json.loads(os.environ["P09_E"]))

FINGERS = ("index", "middle", "ring", "pinky")
JOINT_SIDE = {"index": 1.0, "middle": 1.0, "ring": -1.0, "pinky": -1.0}   # coupler exit side (+X radial)


def hand_group(stl):
    return stl.split("/")[0]


def stack_of(stl):
    return "forearm" if hand_group(stl) == "forearm" else "hand"


def ramp_of(stl):
    g = hand_group(stl)
    return C.chain_ramp(g) if g in C.CHAINS else C.ramp("neutral")


def tmat(off):
    T = np.eye(4)
    T[:3, 3] = off
    return T


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------
def load_geometry():
    import trimesh
    root = C.import_repo()
    from cad import kinematics as K
    from cad import parameters as P
    if any(float(v) != 0.0 for v in K.HOME.values()) or len(K.HOME) != 18:
        raise SystemExit("HOME is not 18 zero joint angles")
    # manifest: 55 files, 70 prints, 65 PETG + 5 TPU 95A
    rows = C.git_show(C.RENDER_COMMIT, "stl/manifest.csv").decode().replace("\r", "").strip().splitlines()
    head = rows[0].split(",")
    man = [dict(zip(head, r.split(","))) for r in rows[1:]]
    if len(man) != 55:
        raise SystemExit("manifest rows %d" % len(man))
    qty = {m["file"]: int(m["qty"]) for m in man}
    mat = {m["file"]: m["material"] for m in man}
    n_inst = {}
    for inst in K.INSTANCES:
        n_inst[inst.stl] = n_inst.get(inst.stl, 0) + 1
    if n_inst != qty:
        raise SystemExit("instance counts differ from manifest quantities")
    petg = sum(q for f, q in qty.items() if mat[f] == "PETG")
    tpu = sum(q for f, q in qty.items() if mat[f].startswith("TPU"))
    if (len(qty), sum(qty.values()), petg, tpu) != (55, 70, 65, 5):
        raise SystemExit("counts %r" % ((len(qty), sum(qty.values()), petg, tpu),))
    tree = {}
    for line in C.git("ls-tree", "-r", C.RENDER_COMMIT, "stl").splitlines():
        meta, path = line.split("\t", 1)
        tree[path] = meta.split()[2]
    meshes, mesh_src = {}, []
    for stl in sorted(qty):
        rel = "stl/" + stl
        with open(os.path.join(root, rel), "rb") as fh:
            data = fh.read()
        blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        if blob != tree[rel]:
            raise SystemExit("%s differs from its blob at the render commit" % rel)
        if C.git_blob(C.PAPER_COMMIT, rel) != blob:
            raise SystemExit("%s differs at the paper pin" % rel)
        m = trimesh.load(os.path.join(root, rel), force="mesh")
        meshes[stl] = m
        mesh_src.append({"repo": C.REPO_NAME, "commit": C.RENDER_COMMIT, "path": rel, "blob": blob,
                         "sha256": C.sha256_bytes(data), "licence": C.LICENCE,
                         "note": "%d print(s), %s, %d faces; same blob at the paper pin 764b939"
                                 % (qty[stl], mat[stl], len(m.faces))})
        del data
    return K, P, man, meshes, mesh_src, {"files": len(qty), "prints": sum(qty.values()), "petg": petg, "tpu": tpu}


def explode_plan(K, P, meshes, Ti, Tl):
    """Offsets (world mm) of every instance and the hierarchy used for trace lines.
    Returns off[name], parent[name], attach[name] (assembled world point) and rule[name]."""
    inst = {i.name: i for i in K.INSTANCES}
    sk = {k: np.asarray(v, dtype=float) for k, v in K.skeleton().items()}

    def centre(name):
        import trimesh
        v = trimesh.transform_points(meshes[inst[name].stl].vertices, Ti[name])
        return (v.min(axis=0) + v.max(axis=0)) / 2.0

    def pivot_a(chain, first):
        """Pivot A of a chain's coupler link: the journal on the ear of the phalanx before the
        intermediate, where the link's first eye hooks on (cad/coupler.py linkage(): a0 from
        P.COUPLER as (y, z) from the first joint's axis; the guide's 'ear' mark, book.py)."""
        radius, alpha = P.COUPLER[chain][:2]
        a0 = (radius * math.sin(math.radians(alpha)), radius * math.cos(math.radians(alpha)))
        return np.asarray(K.point(np.asarray(Tl[first], dtype=float), 0.0, a0[0],
                                  P.FINGER_LENGTHS[chain][0] + a0[1]), dtype=float)

    def ax(link, k):
        return np.asarray(Tl[link], dtype=float)[:3, k]

    off, parent, attach, rule = {}, {}, {}, {}

    def put(name, par, vec, at, why):
        off[name] = (off[par] if par else np.zeros(3)) + np.asarray(vec, dtype=float)
        parent[name] = par
        attach[name] = np.asarray(at, dtype=float)
        rule[name] = why

    ex, ey, ez = np.eye(3)
    # ----- hand stack: palm fixed
    put("palm", None, np.zeros(3), centre("palm"), "fixed (hand stack datum)")
    put("palm_cover", "palm", ey * E["cover"], centre("palm_cover"), "+Y %.0f off the palm (guide 22, book.py L1524)" % E["cover"])
    put("wrist_hand_mount", "palm", -ez * E["mount"], (0.0, 0.0, 26.0),
        "-Z %.0f off the palm (guide 22, book.py L694)" % E["mount"])
    put("wrist_ring", "wrist_hand_mount", -ez * E["ring"], (0.0, 0.0, 0.0),
        "-Z %.0f off the mount (guide 34, book.py L674)" % E["ring"])
    put("wrist_base", "wrist_ring", -ez * E["base"], (0.0, 0.0, 0.0),
        "-Z %.0f off the ring (guide 40, book.py L697)" % E["base"])
    put("thumb_base", "palm", -ey * E["thumb_base"], centre("thumb_base"),
        "-Y %.0f off the palm (guide 30, book.py L596)" % E["thumb_base"])
    put("thumb_rotor", "thumb_base", ez * E["thumb_rotor"], sk["thumb"][0],
        "+Z %.0f off the thumb base (guide 30, book.py L599)" % E["thumb_rotor"])
    put("thumb_pinion", "thumb_base", ez * E["thumb_rotor"], np.asarray(Tl["thumb_pinion"])[:3, 3],
        "+Z %.0f off the thumb base (guide 30, book.py L599)" % E["thumb_rotor"])
    am, ym = ax("thumb_metacarpal", 2), ax("thumb_metacarpal", 1)
    put("thumb_metacarpal", "thumb_rotor", am * E["thumb_meta"], sk["thumb"][1],
        "metacarpal +Z %.0f off the rotor (guide 22, book.py L631)" % E["thumb_meta"])
    put("thumb_proximal", "thumb_metacarpal", am * E["thumb_prox"], sk["thumb"][2],
        "metacarpal +Z %.0f (guide 16, book.py L620-626)" % E["thumb_prox"])
    put("thumb_distal", "thumb_proximal", am * E["thumb_dist"], sk["thumb"][3],
        "metacarpal +Z %.0f off the proximal (guide 16, book.py L620-626)" % E["thumb_dist"])
    xm = ax("thumb_metacarpal", 0)
    put("thumb_coupler", "thumb_metacarpal", xm * E["thumb_coupler"], pivot_a("thumb", "thumb_metacarpal"),
        "metacarpal +X %.0f along the journal axis, like the finger links (the guide's metacarpal -Y 18, book.py "
        "L620-626, would run into the index link in this view); trace through pivot A on the ear (cad/coupler.py)"
        % E["thumb_coupler"])
    put("thumb_pad", "thumb_distal", -ym * E["thumb_pad"], centre("thumb_pad"),
        "metacarpal -Y %.0f off the distal (guide 14, book.py L620-626)" % E["thumb_pad"])
    for f in FINGERS:
        a = ax(f + "_knuckle", 2)
        put("knuckle_" + f, "palm", a * E["knuckle"], sk[f][0],
            "knuckle +Z %.0f out of the palm slot (guide 34, book.py L554)" % E["knuckle"])
        put(f + "_proximal", "knuckle_" + f, a * E["proximal"], sk[f][1],
            "knuckle +Z %.0f (guide 16, book.py s6)" % E["proximal"])
        put(f + "_intermediate", f + "_proximal", a * E["intermediate"], sk[f][2],
            "knuckle +Z %.0f (guide 16, book.py s3)" % E["intermediate"])
        put(f + "_distal", f + "_intermediate", a * E["distal"], sk[f][3],
            "knuckle +Z %.0f (guide 14, book.py s4)" % E["distal"])
        side = JOINT_SIDE[f]
        put(f + "_coupler", f + "_proximal", side * ax(f + "_proximal", 0) * E["coupler"], pivot_a(f, f + "_proximal"),
            "proximal %sX %.0f (guide +X 12, book.py L485); trace through pivot A on the ear (cad/coupler.py)"
            % ("+" if side > 0 else "-", E["coupler"]))
        put(f + "_pad", f + "_distal", -ax(f + "_distal", 1) * E["pad"], centre(f + "_pad"),
            "distal -Y %.0f (guide 14, book.py L511)" % E["pad"])
    # ----- forearm stack: spine fixed
    put("forearm_spine", None, np.zeros(3), centre("forearm_spine"), "fixed (forearm stack datum)")
    for nm in ("forearm_shell_dorsal_wrist", "forearm_shell_dorsal_hub"):
        put(nm, "forearm_spine", ey * E["shell_dorsal"], centre(nm),
            "+Y %.0f (guide 30 then 62, book.py L884-890)" % E["shell_dorsal"])
    for nm in ("forearm_shell_palmar_wrist", "forearm_shell_palmar_hub"):
        put(nm, "forearm_spine", -ey * E["shell_palmar"], centre(nm),
            "-Y %.0f (guide 30 then 62, book.py L884-890)" % E["shell_palmar"])
    for i in range(1, 16):
        nm = "spool_J%02d" % i
        c = centre(nm)
        s = 1.0 if c[1] > 0 else -1.0
        put(nm, "forearm_spine", s * ey * E["spool"], c,
            "%sY %.0f (guide 24, book.py L774)" % ("+" if s > 0 else "-", E["spool"]))
    put("spool_J16", "forearm_spine", ey * E["wspool"], centre("spool_J16"), "+Y %.0f (guide 30, book.py L795)" % E["wspool"])
    put("spool_J17", "forearm_spine", -ey * E["wspool"], centre("spool_J17"), "-Y %.0f (guide 30, book.py L795)" % E["wspool"])
    for nm in ("wrist_fork_dorsal", "wrist_sheave_cross_dorsal"):
        put(nm, "forearm_spine", ey * E["bay"], centre(nm), "+Y %.0f (guide 34, book.py L833)" % E["bay"])
    for nm in ("wrist_fork_palmar", "wrist_yaw_bracket_radial", "wrist_yaw_bracket_ulnar", "wrist_sheave_cross_palmar",
               "wrist_sheave_yaw_radial", "wrist_sheave_yaw_ulnar"):
        put(nm, "forearm_spine", -ey * E["bay"], centre(nm), "-Y %.0f (guide 34, book.py L834)" % E["bay"])
    put("roll_hub", "forearm_spine", -ez * E["hub"], (0.0, 0.0, -270.0), "-Z %.0f off the spine (guide 34, book.py L1369)" % E["hub"])
    put("roll_coil_floor", "roll_hub", -ez * E["floor"], (0.0, 0.0, -296.0),
        "-Z %.0f off the hub (guide 40, book.py L1366)" % E["floor"])
    put("roll_base", "roll_coil_floor", -ez * E["rbase"], (0.0, 0.0, -297.0),
        "-Z %.0f off the coil floor (guide 70, book.py L1374)" % E["rbase"])
    missing = sorted(set(inst) - set(off))
    if missing:
        raise SystemExit("no explode rule for %r" % missing)
    return off, parent, attach, rule


def joint_badges(K, P, sk, off):
    """(code, name, servo, world point at the joint between parent and child explode positions)."""
    pairs = {}
    for f in FINGERS:
        pairs[f + "_mcp_abd"] = (sk[f][0], "palm", "knuckle_" + f)
        pairs[f + "_mcp_flex"] = (sk[f][1], "knuckle_" + f, f + "_proximal")
        pairs[f + "_pip_flex"] = (sk[f][2], f + "_proximal", f + "_intermediate")
    pairs["thumb_cmc_rot"] = (sk["thumb"][0], "thumb_base", "thumb_rotor")
    pairs["thumb_cmc_abd"] = (sk["thumb"][1], "thumb_rotor", "thumb_metacarpal")
    pairs["thumb_mcp_flex"] = (sk["thumb"][2], "thumb_metacarpal", "thumb_proximal")
    pairs["wrist_pitch"] = (np.zeros(3), "wrist_base", "wrist_ring")
    pairs["wrist_yaw"] = (np.zeros(3), "wrist_ring", "wrist_hand_mount")
    pairs["forearm_roll"] = (np.array([0.0, 0.0, -296.0]), "roll_coil_floor", "roll_hub")
    links = {i.name: i.link for i in K.INSTANCES}
    out = []
    for j in P.JOINTS:
        p, a, b = pairs[j.name]
        out.append({"code": j.code, "name": j.name, "servo": j.servo, "parent": a, "child": b,
                    "parent_link": links[a], "child_link": links[b],
                    "p_parent": np.asarray(p) + off[a], "p_child": np.asarray(p) + off[b],
                    "stack": "forearm" if j.name == "forearm_roll" else "hand"})
    if len(out) != 18 or sum(o["servo"] == "MG90S" for o in out) != 15:
        raise SystemExit("joint table changed")
    # the joint's parent and child parts must ride on different links, and the link pose
    # of the child must be the parent's pose times the joint rotation (cad/kinematics.py)
    for o in out:
        if o["parent_link"] == o["child_link"]:
            raise SystemExit("%s parent and child parts share link %s" % (o["code"], o["parent_link"]))
    return out


# ---------------------------------------------------------------------------
# Layout-grid helpers (inches, y up; the grid has row 0 at the top)
# ---------------------------------------------------------------------------
def sat(mask):
    s = np.zeros((mask.shape[0] + 1, mask.shape[1] + 1), dtype=np.int64)
    s[1:, 1:] = mask.astype(np.int64).cumsum(0).cumsum(1)
    return s


def box_sum(s, r0, r1, c0, c1):
    r0, c0 = max(int(r0), 0), max(int(c0), 0)
    r1, c1 = min(int(r1), s.shape[0] - 1), min(int(c1), s.shape[1] - 1)
    if r1 <= r0 or c1 <= c0:
        return 0
    return int(s[r1, c1] - s[r0, c1] - s[r1, c0] + s[r0, c0])


def grid_rc(box, dpi=LDPI):
    x0, y0, x1, y1 = box
    return (math.floor((H - y1) * dpi), math.ceil((H - y0) * dpi), math.floor(x0 * dpi), math.ceil(x1 * dpi))


def at(field, P, dpi=LDPI):
    P = np.atleast_2d(np.asarray(P, dtype=float))
    r = np.clip(((H - P[:, 1]) * dpi).astype(np.int64), 0, field.shape[0] - 1)
    c = np.clip((P[:, 0] * dpi).astype(np.int64), 0, field.shape[1] - 1)
    return field[r, c]


def expand(b, e):
    return (b[0] - e, b[1] - e, b[2] + e, b[3] + e)


def boxes_overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def box_point_dist(b, p):
    dx = max(b[0] - p[0], 0.0, p[0] - b[2])
    dy = max(b[1] - p[1], 0.0, p[1] - b[3])
    return math.hypot(dx, dy)


def in_box(P, b):
    return (P[:, 0] >= b[0]) & (P[:, 0] <= b[2]) & (P[:, 1] >= b[1]) & (P[:, 1] <= b[3])


def runs_of(mask):
    """(first, last) index pairs of the True runs of a 1-d mask."""
    d = np.diff(np.concatenate([[0], np.asarray(mask, dtype=np.int8), [0]]))
    return list(zip(np.flatnonzero(d == 1).tolist(), (np.flatnonzero(d == -1) - 1).tolist()))


def to_in(view, mp, s, P):
    """World mm to canvas inches for one stack (exact, independent of any raster)."""
    cam = np.atleast_2d(np.asarray(P, dtype=float)) @ view[:2].T
    return mp["X"][None, :] + (cam - mp["c"][None, :]) * s


def frame_for(view, mp, s, rect, dpi):
    """Frame for the whole-pixel axes rect at `dpi` that honours the stack's canvas mapping."""
    x0, y0, w, h = rect
    x0p, y0p, wp, hp = round(x0 * dpi), round(y0 * dpi), round(w * dpi), round(h * dpi)
    origin = np.array([mp["c"][0] - (mp["X"][0] - x0p / dpi) / s,
                       mp["c"][1] + ((y0p + hp) / dpi - mp["X"][1]) / s])
    return R.Frame(int(wp), int(hp), float(s * dpi), origin, view), (x0p, y0p, wp, hp)


def lite(items):
    return [dataclasses.replace(it, pixel_normals=False) for it in items]


LINE_STATS = {}


def drop_short_lines(r, key=None):
    """Drop silhouette/crease polylines (output px) shorter than LINE_MIN_PX in total; see EDGE_PIECE_MIN_PX."""
    stats = {}
    for kind in ("sil", "crease", "outline", "ghost_sil"):
        lines = getattr(r, kind)
        keep = [ln for ln in lines if float(np.hypot(*np.diff(ln, axis=0).T).sum()) >= LINE_MIN_PX]
        stats[kind] = {"polylines": len(keep), "dropped": len(lines) - len(keep)}
        setattr(r, kind, keep)
    if key is not None:
        LINE_STATS[key] = stats
    return stats


# ---------------------------------------------------------------------------
# Trace lines and badges
# ---------------------------------------------------------------------------
def trace_segments(stacks, parent, attach, off, view, maps, s, dist):
    segs = []
    for k in ORDER:
        for it in stacks[k]:
            par = parent[it.name]
            if par is None:
                continue
            wa, wb = attach[it.name] + off[par], attach[it.name] + off[it.name]
            a, b = to_in(view, maps[k], s, [wa, wb])
            ln = float(np.hypot(*(b - a)))
            n = max(2, int(math.ceil(ln / 0.003)) + 1)
            t = np.linspace(0.0, 1.0, n)
            P = a[None, :] + t[:, None] * (b - a)[None, :]
            segs.append({"name": it.name, "parent": par, "stack": k, "world": (wa, wb), "a": a, "b": b,
                         "len": ln, "P": P, "t": t, "ground": at(dist, P) >= CLR_TRACE})
    return segs


def badge_segments(badges, segs):
    """Index of the trace segment each badge sits on: the segment whose world end points
    are the joint point at the parent's and at the child's explode offsets."""
    out = {}
    for bd in badges:
        hits = []
        for i, sg in enumerate(segs):
            wa, wb = sg["world"]
            if ((np.allclose(wa, bd["p_parent"], atol=1e-9) and np.allclose(wb, bd["p_child"], atol=1e-9))
                    or (np.allclose(wa, bd["p_child"], atol=1e-9) and np.allclose(wb, bd["p_parent"], atol=1e-9))):
                hits.append(i)
        if len(hits) != 1:
            raise SystemExit("%s matches %d trace segments" % (bd["code"], len(hits)))
        out[bd["code"]] = hits[0]
    return out


def label_metrics(fig, A, labels):
    """Per label, offsets (x0, y0, x1, y1) in inches from the text anchor (ha=left,
    va=baseline at (0, 0)): 'window' is matplotlib's window extent (measured at 600 dpi
    whatever the output dpi) and 'ink' the extent of the glyph outlines (TextPath of the
    same font and size). Parts, lines and markers keep clear of the ink box; labels keep
    their window extents apart (the layout check compares those)."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    keep = fig.dpi
    fig.set_dpi(600)
    ren = fig.canvas.get_renderer()
    inv = A.ax.transData.inverted()
    out = {}
    for s_ in labels:
        t = A.ax.text(0.0, 0.0, s_, fontsize=FS, ha="left", va="baseline")
        bb = t.get_window_extent(renderer=ren)
        (x0, y0), (x1, y1) = inv.transform([(bb.x0, bb.y0), (bb.x1, bb.y1)])
        prop = FontProperties(family=t.get_fontfamily(), style=t.get_fontstyle(), weight=t.get_fontweight(),
                              size=FS)
        t.remove()
        ext = TextPath((0.0, 0.0), s_, size=FS, prop=prop).get_extents()
        out[s_] = {"window": tuple(round(float(v), 4) for v in (x0, y0, x1, y1)),
                   "ink": tuple(round(float(v) / 72.0, 4) for v in (ext.x0, ext.y0, ext.x1, ext.y1))}
    fig.set_dpi(keep)
    return out


def label_anchor(typ, M, rm, ib, u):
    """Text anchor (x, baseline) that puts the ink box ib of a label beside a marker at M:
    R/L level with the marker, diagonals off its corner, U/D centred on the badge's own
    line (which is then clipped around the label)."""
    d = rm + L.GAP_LABEL
    q = 0.7071 * d
    cx, cy, hy = (ib[0] + ib[2]) / 2.0, (ib[1] + ib[3]) / 2.0, ib[3] - ib[1]
    if typ == "R":
        return M[0] + d - ib[0], M[1] - cy
    if typ == "L":
        return M[0] - d - ib[2], M[1] - cy
    if typ == "NE":
        return M[0] + q - ib[0], M[1] + q - ib[1]
    if typ == "NW":
        return M[0] - q - ib[2], M[1] + q - ib[1]
    if typ == "SE":
        return M[0] + q - ib[0], M[1] - q - ib[3]
    if typ == "SW":
        return M[0] - q - ib[2], M[1] - q - ib[3]
    if abs(u[1]) < 0.5:
        return None
    yc = M[1] + (d + hy / 2.0) * (1.0 if typ == "U" else -1.0)
    xl = M[0] + (yc - M[1]) * u[0] / u[1]
    return xl - cx, yc - cy


def _bp_dist(B, P):
    """Distances (len(B) x len(P)) from boxes B (n x 4) to points P (m x 2)."""
    dx = np.maximum(np.maximum(B[:, None, 0] - P[None, :, 0], 0.0), P[None, :, 0] - B[:, None, 2])
    dy = np.maximum(np.maximum(B[:, None, 1] - P[None, :, 1], 0.0), P[None, :, 1] - B[:, None, 3])
    return np.hypot(dx, dy)


def _overlaps(A_, B_):
    return ~((A_[:, None, 2] <= B_[None, :, 0]) | (B_[None, :, 2] <= A_[:, None, 0])
             | (A_[:, None, 3] <= B_[None, :, 1]) | (B_[None, :, 3] <= A_[:, None, 1]))


def place_badges(badges, segs, seg_of, dist, near_sat, lab):
    """Marker and label of every badge, chosen jointly. Each badge's candidates obey the
    static rules (marker on its own line's ground run clear of parts and other lines;
    label ink clear of parts, of every other line and of the figure edge; some own line
    visible beside the marker). A branch-and-bound search over each group of badges whose
    candidates can conflict (markers too close, a label near another badge's marker,
    labels too close) then picks the conflict-free set with the lowest total score."""
    from scipy.spatial import cKDTree
    SP = np.vstack([sg["P"][sg["ground"]] for sg in segs])
    SID = np.concatenate([np.full(int(sg["ground"].sum()), i) for i, sg in enumerate(segs)])
    tree = cKDTree(SP)
    info = {}
    for bd in badges:
        si = seg_of[bd["code"]]
        sg = segs[si]
        a, b, ln = sg["a"], sg["b"], sg["len"]
        u = (b - a) / ln
        rm = R_MARK[bd["servo"]]
        n = max(1, int(ln / STEP_M))
        sm = (np.arange(n) + 0.5) * ln / n
        M = a[None, :] + sm[:, None] * u[None, :]
        on_ground = at(dist, M) >= rm + CLR_MARK
        ok = on_ground.copy()
        for i, lst in enumerate(tree.query_ball_point(M, rm + CLR_MARK)):
            if ok[i] and any(SID[j] != si for j in lst):
                ok[i] = False
        runs = [(float(sg["t"][i0] * ln), float(sg["t"][i1] * ln)) for i0, i1 in runs_of(sg["ground"])]
        info[bd["code"]] = dict(si=si, u=u, rm=rm, s=sm[ok], M=M[ok], runs=runs, servo=bd["servo"],
                                n_steps=int(n), n_ground=int(on_ground.sum()))

    def static(code, why):
        I = info[code]
        si, u, rm = I["si"], I["u"], I["rm"]
        ib0, wb0 = lab[code]["ink"], lab[code]["window"]
        up = 1.0 if u[1] > 0 else -1.0          # +s runs up the picture when u[1] > 0
        out = []

        def no(reason):
            why[reason] = why.get(reason, 0) + 1

        for s_, M in zip(I["s"], I["M"]):
            run = next(((r0, r1) for r0, r1 in I["runs"] if r0 - 1e-9 <= s_ <= r1 + 1e-9), None)
            if run is None:
                no("marker off run")
                continue
            lo_len, hi_len = s_ - rm - run[0], run[1] - (s_ + rm)
            for typ in TYPES:
                g = label_anchor(typ, M, rm, ib0, u)
                if g is None:
                    continue
                x, yb = g
                ib = (x + ib0[0], yb + ib0[1], x + ib0[2], yb + ib0[3])
                wb = (x + wb0[0], yb + wb0[1], x + wb0[2], yb + wb0[3])
                if wb[0] < EDGE or wb[1] < EDGE or wb[2] > W - EDGE or wb[3] > H - EDGE:
                    no("edge")
                    continue
                if box_sum(near_sat, *grid_rc(ib)):
                    no("label near part")
                    continue
                eb = expand(ib, CLR_LABEL_TRACE)
                idx = tree.query_ball_point(((eb[0] + eb[2]) / 2.0, (eb[1] + eb[3]) / 2.0),
                                            math.hypot(eb[2] - eb[0], eb[3] - eb[1]) / 2.0)
                idx = [j for j in idx if eb[0] <= SP[j, 0] <= eb[2] and eb[1] <= SP[j, 1] <= eb[3]]
                if typ in ("U", "D"):
                    idx = [j for j in idx if SID[j] != si]
                if idx:
                    no("label on a line")
                    continue
                if typ == "U":
                    beside = lo_len if up > 0 else hi_len
                elif typ == "D":
                    beside = hi_len if up > 0 else lo_len
                else:
                    beside = max(lo_len, hi_len)
                if beside < LINE_BESIDE:
                    no("no line beside")
                    continue
                if typ in ("U", "D"):
                    s_lab = s_ + ((ib[1] + ib[3]) / 2.0 - M[1]) / u[1]
                    mid = (s_ + s_lab) / 2.0
                else:
                    mid = s_
                score = TYPE_PEN[typ] + 0.6 * abs(mid - (run[0] + run[1]) / 2.0)
                out.append({"score": round(float(score), 6), "type": typ, "M": M, "xy": (float(x), float(yb)),
                            "box": ib, "wbox": wb, "s": float(s_)})
        return out

    cand, n_free, why_alone = {}, {}, {}
    for code in info:
        why_alone[code] = {"steps": info[code]["n_steps"], "on ground": info[code]["n_ground"],
                           "clear of lines": int(len(info[code]["s"]))}
        cs = sorted(static(code, why_alone[code]), key=lambda c: (c["score"], c["s"], TYPES.index(c["type"])))
        n_free[code] = len(cs)
        seen, thin = set(), []
        for c in cs:                                    # best candidate per (side, 2-step bucket)
            key = (c["type"], int(round(c["s"] / (2.0 * STEP_M))))
            if key not in seen:
                seen.add(key)
                thin.append(c)
        cand[code] = thin[:KEEP]

    codes = [c for c in info if cand[c]]
    arr = {c: (np.array([k["M"] for k in cand[c]]), np.array([k["box"] for k in cand[c]]),
               np.array([k["wbox"] for k in cand[c]])) for c in codes}
    clash = {}
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            (Ma, Ba, Wa), (Mb, Bb, Wb) = arr[a], arr[b]
            ra, rb = info[a]["rm"], info[b]["rm"]
            m = np.hypot(Ma[:, None, 0] - Mb[None, :, 0], Ma[:, None, 1] - Mb[None, :, 1]) < ra + rb + MARK_GAP
            m |= _bp_dist(Ba, Mb) < max(rb + CLR_MARK, OTHER_MARK)
            m |= (_bp_dist(Bb, Ma) < max(ra + CLR_MARK, OTHER_MARK)).T
            e = CLR_LABEL_LABEL / 2.0
            m |= _overlaps(Ba + np.array([-e, -e, e, e]), Bb + np.array([-e, -e, e, e]))
            m |= _overlaps(Wa, Wb)
            if m.any():
                clash[(a, b)], clash[(b, a)] = m, m.T
    # groups of badges that can conflict
    group = {c: c for c in codes}

    def root(c):
        while group[c] != c:
            group[c] = group[group[c]]
            c = group[c]
        return c

    for a, b in clash:
        group[root(a)] = root(b)
    comps = {}
    for c in codes:
        comps.setdefault(root(c), []).append(c)
    comps = sorted((sorted(v) for v in comps.values()), key=lambda v: v[0])

    def solve(comp):
        sc = {a: np.array([k["score"] for k in cand[a]]) for a in comp}
        best, nodes = [math.inf, None], [0]

        def rec(assign, masks, total):
            nodes[0] += 1
            if nodes[0] > NODE_LIMIT:
                return
            un = [a for a in comp if a not in assign]
            if not un:
                if total < best[0] - 1e-12:
                    best[0], best[1] = total, dict(assign)
                return
            lb = total
            for a in un:
                if not masks[a].any():
                    return
                lb += float(sc[a][masks[a]].min())
            if lb >= best[0] - 1e-12:
                return
            a = min(un, key=lambda c_: (int(masks[c_].sum()), c_))
            idx = np.flatnonzero(masks[a])
            for ci in idx[np.argsort(sc[a][idx], kind="stable")]:
                nm = dict(masks)
                for b in un:
                    if b != a and (a, b) in clash:
                        nm[b] = masks[b] & ~clash[(a, b)][ci]
                assign[a] = int(ci)
                rec(assign, nm, total + float(sc[a][ci]))
                del assign[a]

        rec({}, {a: np.ones(len(cand[a]), dtype=bool) for a in comp}, 0.0)
        return best[1], nodes[0]

    placed, failed, search = {}, [c for c in info if not cand[c]], []
    for comp in comps:
        sol, nodes = solve(comp)
        search.append({"badges": comp, "nodes": nodes, "complete": nodes <= NODE_LIMIT,
                       "solved": sol is not None})
        if sol is None:
            failed += comp
            continue
        for code, ci in sol.items():
            c = cand[code][ci]
            placed[code] = {"type": c["type"], "marker": c["M"], "text": c["xy"], "box": c["box"],
                            "wbox": c["wbox"], "s": c["s"], "seg": info[code]["si"], "rm": info[code]["rm"],
                            "servo": info[code]["servo"], "score": c["score"], "free_candidates": n_free[code],
                            "ground_runs_in": [round(r1 - r0, 4) for r0, r1 in info[code]["runs"]]}
    return placed, sorted(failed), n_free, SP, SID, info, why_alone, search


def trace_runs(segs, dist, clips):
    """Drawn stretches (segment index, p0, p1) of every trace line: on the ground at least
    CLR_TRACE from parts and at least MIN_RUN long. clips holds (segment index, ink box) of
    the inline (U/D) labels: their own line stops CLIP_LABEL short of the label. Other
    lines never come near a label (CLR_LABEL_TRACE, enforced when placing)."""
    out = []
    for si, sg in enumerate(segs):
        a, b, ln = sg["a"], sg["b"], sg["len"]
        n = max(2, int(math.ceil(ln / 0.002)) + 1)
        t = np.linspace(0.0, 1.0, n)
        P = a[None, :] + t[:, None] * (b - a)[None, :]
        keep = at(dist, P) >= CLR_TRACE
        for sj, bb in clips:
            if sj == si:
                keep &= ~in_box(P, expand(bb, CLIP_LABEL))
        for i0, i1 in runs_of(keep):
            if (t[i1] - t[i0]) * ln >= MIN_RUN:
                out.append((si, P[i0].copy(), P[i1].copy()))
    return out


# ---------------------------------------------------------------------------
# Inset and triad
# ---------------------------------------------------------------------------
def place_inset(occ, SP, label_boxes, marks, wI, hI, x_wall, y_top_subject):
    """Inset frame (x0, y0, w, h): subject top level with the hand's subject top (or lower),
    centred in the free band between the figure's left edge and everything else."""
    m_y = (1.0 - INSET_FILL) / 2.0 * hI
    for y_top in np.arange(y_top_subject, hI, -0.02):
        y1 = y_top + m_y
        y0 = y1 - hI
        if y1 > H or y0 < 0.0:
            continue
        r0, r1 = math.floor((H - y1) * LDPI), math.ceil((H - y0) * LDPI)
        cols = np.flatnonzero(occ[max(r0, 0):min(r1, occ.shape[0])].any(axis=0))
        x_lim = min(x_wall, cols[0] / LDPI if len(cols) else W)
        sel = (SP[:, 1] >= y0) & (SP[:, 1] <= y1)
        if sel.any():
            x_lim = min(x_lim, float(SP[sel, 0].min()))
        for bb in label_boxes:
            if bb[3] >= y0 and bb[1] <= y1:
                x_lim = min(x_lim, bb[0])
        for m, mr in marks:
            if y0 - mr <= m[1] <= y1 + mr:
                x_lim = min(x_lim, m[0] - mr)
        x_lim -= 0.06
        if x_lim - wI >= 0.0:
            x0 = (x_lim - wI) / 2.0
            return (round(float(x0), 4), round(float(y0), 4), wI, hI)
    raise SystemExit("no room for the inset")


def place_triad(occ_near_sat, SP, label_boxes, marks, inset_rect, x_pref, y_bottom, view):
    arms = {k: np.array([view[0] @ e, view[1] @ e]) for k, e in
            (("x", np.array([1.0, 0, 0])), ("y", np.array([0, 1.0, 0])), ("z", np.array([0, 0, 1.0])))}
    s_arm = 0.25 / max(np.hypot(*a) for a in arms.values())
    ib = (inset_rect[0], inset_rect[1], inset_rect[0] + inset_rect[2], inset_rect[1] + inset_rect[3])
    for oy in np.arange(y_bottom + 0.19, H - 0.45, 0.02):
        for dx in sorted(np.arange(-1.6, 1.6001, 0.02), key=lambda v: (abs(v), v)):
            ox = x_pref + dx
            bx = (ox - 0.28, oy - 0.19, ox + 0.28, oy + 0.39)
            if bx[0] < EDGE or bx[2] > W - EDGE or bx[1] < EDGE or bx[3] > H - EDGE:
                continue
            if box_sum(occ_near_sat, *grid_rc(bx)):
                continue
            if in_box(SP, expand(bx, 0.02)).any():
                continue
            if any(boxes_overlap(bx, expand(bb, 0.02)) for bb in label_boxes):
                continue
            if any(box_point_dist(bx, m) < mr + 0.02 for m, mr in marks):
                continue
            if boxes_overlap(bx, expand(ib, 0.02)):
                continue
            return np.array([round(float(ox), 3), round(float(oy), 3)]), arms, s_arm, bx
    raise SystemExit("no clear place for the triad")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    from scipy import ndimage
    tk = C.setup_style()
    pal = tk.TK_PALETTE
    if not DRAFT and not PREVIEW and DPI != 600:
        raise SystemExit("final fig01 renders at 600 dpi")
    K, P, man, meshes, mesh_src, counts = load_geometry()
    Ti = {k: np.asarray(v, dtype=float) for k, v in K.instance_transforms().items()}
    Tl = {k: np.asarray(v, dtype=float) for k, v in K.link_transforms().items()}
    sk = {k: np.asarray(v, dtype=float) for k, v in K.skeleton().items()}
    off, parent, attach, rule = explode_plan(K, P, meshes, Ti, Tl)
    badges = joint_badges(K, P, sk, off)
    view = R.view_from(VIEW_DIR)
    stl_of = {i.name: i.stl for i in K.INSTANCES}
    link_of = {i.name: i.link for i in K.INSTANCES}
    total_faces = sum(len(meshes[i.stl].faces) for i in K.INSTANCES)

    stacks = {"hand": [], "forearm": []}
    for inst in K.INSTANCES:
        T = tmat(off[inst.name]) @ Ti[inst.name]
        if np.linalg.det(T[:3, :3]) <= 0.0:
            raise SystemExit("%s transform mirrors" % inst.name)
        stacks[stack_of(inst.stl)].append(R.Item(meshes[inst.stl], T, ramps=(ramp_of(inst.stl),), name=inst.name,
                                                 pixel_normals=not PREVIEW))
    boxes = {k: R.bbox_cam(v, view) for k, v in stacks.items()}
    spans = {k: hi - lo for k, (lo, hi) in boxes.items()}
    s_in = FILL * H / max(sp[1] for sp in spans.values())        # one common scale, in/mm
    widths = {k: spans[k][0] * s_in / FILL for k in ORDER}
    heights = {k: spans[k][1] * s_in / FILL for k in ORDER}
    x = W - sum(widths.values()) - GUTTER
    frames, maps = {}, {}
    for k in ORDER:
        frames[k] = (round(x, 4), round((H - heights[k]) / 2.0, 4), round(widths[k], 4), round(heights[k], 4))
        lo, hi = boxes[k]
        x0, y0, w_, h_ = frames[k]
        maps[k] = {"c": (lo + hi) / 2.0, "X": np.array([x0 + w_ / 2.0, y0 + h_ / 2.0 + LIFT * h_])}
        x += widths[k] + GUTTER
    print("spans mm", {k: np.round(v, 1).tolist() for k, v in spans.items()}, "scale in/mm %.5f" % s_in)
    print("frames", frames)

    # ---------------------------------------------------------------- layout grid
    WL, HL = round(W * LDPI), round(H * LDPI)
    occ = np.zeros((HL, WL), dtype=bool)
    vis_L, frL = {}, {}
    for k in ORDER:
        frL[k], _ = frame_for(view, maps[k], s_in, (0.0, 0.0, W, H), LDPI)
        r = R.render(lite(stacks[k]), frL[k], ss=1)
        occ |= r.item_buf >= 0
        vis_L[k] = r.visible_counts(len(stacks[k]))
        del r
        gc.collect()
    dist = ndimage.distance_transform_edt(~occ).astype(np.float32) / LDPI
    near_sat = sat(dist < CLR_LABEL)
    segs = trace_segments(stacks, parent, attach, off, view, maps, s_in, dist)
    seg_of = badge_segments(badges, segs)

    fig = C.manual_figure(W, H)
    fig.set_dpi(DPI)
    A = L.Annot(fig, W, H)
    lab = label_metrics(fig, A, [bd["code"] for bd in badges])
    placed, failed, n_free, SP, SID, binfo, why_alone, search = place_badges(badges, segs, seg_of, dist, near_sat,
                                                                             lab)
    for bd in badges:
        p = placed.get(bd["code"])
        I = binfo[bd["code"]]
        print("BADGE %s %-15s free %4d  %s runs %s  %s" % (
            bd["code"], bd["name"], n_free[bd["code"]],
            "FAILED" if p is None else "%-2s marker (%.3f, %.3f) score %.3f" % (
                p["type"], p["marker"][0], p["marker"][1], p["score"]),
            [(round(r0, 3), round(r1, 3)) for r0, r1 in I["runs"]],
            why_alone[bd["code"]] if n_free[bd["code"]] < 20 else ""))
    print("search", search)
    if failed and not PREVIEW:
        raise SystemExit("badges without a place: %r" % failed)
    if not all(g["complete"] for g in search):
        print("WARNING: badge search hit the node limit; best found kept")
    label_boxes = [p["box"] for p in placed.values()]
    label_wboxes = [p["wbox"] for p in placed.values()]
    marks = [(p["marker"], p["rm"]) for p in placed.values()]
    clips = [(p["seg"], p["box"]) for p in placed.values() if p["type"] in ("U", "D")]
    runs = trace_runs(segs, dist, clips)
    for si, p0, p1 in runs:                    # drawn dashes keep clear of every label's ink
        n = max(2, int(np.hypot(*(p1 - p0)) / 0.002) + 1)
        Pq = p0[None, :] + np.linspace(0.0, 1.0, n)[:, None] * (p1 - p0)[None, :]
        for code, p in placed.items():
            lim = CLIP_LABEL if (p["seg"] == si and p["type"] in ("U", "D")) else CLR_LABEL_TRACE
            if in_box(Pq, expand(p["box"], lim - 0.001)).any():
                raise SystemExit("trace line of %s runs into label %s" % (segs[si]["name"], code))

    # inset: assembled HOME at INSET_RATIO of the main scale, flat t1 tones, no creases
    asm = []
    for inst in K.INSTANCES:
        t1 = R.hex_rgb(ramp_of(inst.stl)[1])
        nf = len(meshes[inst.stl].faces)
        asm.append(R.Item(meshes[inst.stl], Ti[inst.name], ramps=(ramp_of(inst.stl),), name=inst.name,
                          face_rgb=np.repeat(t1[None, :], nf, axis=0), creases=False))
    lo_a, hi_a = R.bbox_cam(asm, view)
    s_I = s_in * INSET_RATIO
    wI, hI = (hi_a - lo_a) * s_I / INSET_FILL
    hand_top = maps["hand"]["X"][1] + spans["hand"][1] * s_in / 2.0
    hand_bot = maps["hand"]["X"][1] - spans["hand"][1] * s_in / 2.0
    inset = place_inset(occ, SP, label_wboxes, marks, round(float(wI), 4), round(float(hI), 4),
                        frames["hand"][0], hand_top)
    mpI = {"c": (lo_a + hi_a) / 2.0, "X": np.array([inset[0] + inset[2] / 2.0, inset[1] + inset[3] / 2.0])}
    occ_near_sat = sat(dist < 0.04)
    tri_o, arms, s_arm, tri_box = place_triad(occ_near_sat, SP, label_wboxes, marks, inset,
                                              inset[0] + inset[2] / 2.0, hand_bot, view)
    print("inset", inset, "triad", tri_o.tolist())

    # visible fraction of every instance on the layout grid (composite / alone)
    vis_frac = {}
    if not PREVIEW:
        for k in ORDER:
            for it, c in zip(stacks[k], vis_L[k]):
                ra = R.render(lite([it]), frL[k], ss=1)
                alone = int((ra.item_buf >= 0).sum())
                del ra
                vis_frac[it.name] = round(float(c) / alone, 4) if alone else 0.0
            gc.collect()
    del near_sat, occ_near_sat
    gc.collect()

    # ---------------------------------------------------------------- final renders
    HP, WP = round(H * DPI), round(W * DPI)
    occ_D = np.zeros((HP, WP), dtype=bool)
    framing, lay_problems, px_rects = {}, [], {}
    for k in ORDER:
        fr, rect_px = frame_for(view, maps[k], s_in, frames[k], DPI)
        axk = C.axes_at_px(fig, *frames[k], DPI)
        if tuple(axk._p09_px) != (fr.w, fr.h):
            raise SystemExit("axes and frame disagree for %s" % k)
        r = R.render(stacks[k] if not PREVIEW else lite(stacks[k]), fr, ss=SS, edge_pixels_min=EDGE_PIECE_MIN_PX)
        drop_short_lines(r, k)
        r.zbuf = None
        r.tri_buf = None
        R.draw(axk, r)
        framing[k] = R.framing_report(r)
        occ_px = (r.item_buf >= 0).reshape(r.h, r.ss, r.w, r.ss).any(axis=(1, 3))
        if not (r.rgb[~occ_px] == 255).all():
            lay_problems.append("%s ground is not pure white" % k)
        x0p, y0p, wp, hp = rect_px
        occ_D[HP - (y0p + hp):HP - y0p, x0p:x0p + wp] |= occ_px
        px_rects[k] = rect_px
        r.item_buf = None
        del occ_px
        gc.collect()
        fl = framing[k]
        if not 0.78 <= fl["fill_limiting"] <= 0.86 or min(fl["margins"].values()) < 0.06:
            lay_problems.append("%s framing %r" % (k, fl))
    frI, rectI_px = frame_for(view, mpI, s_I, inset, DPI)
    axI = C.axes_at_px(fig, *inset, DPI)
    rI = R.render(asm, frI, ss=SS, edge_pixels_min=EDGE_PIECE_MIN_PX)
    drop_short_lines(rI, "inset")
    rI.zbuf = None
    rI.tri_buf = None
    R.draw(axI, rI, sil_pt=0.5)
    framing["inset"] = R.framing_report(rI)
    occI = (rI.item_buf >= 0).reshape(rI.h, rI.ss, rI.w, rI.ss).any(axis=(1, 3))
    if not (rI.rgb[~occI] == 255).all():
        lay_problems.append("inset ground is not pure white")
    rI.item_buf = None
    fl = framing["inset"]
    if not 0.78 <= fl["fill_limiting"] <= 0.86 or min(fl["margins"].values()) < 0.06:
        lay_problems.append("inset framing %r" % (fl,))
    for k in ORDER:
        x0, y0, w_, h_ = frames[k]
        if boxes_overlap((inset[0], inset[1], inset[0] + inset[2], inset[1] + inset[3]), (x0, y0, x0 + w_, y0 + h_)):
            lay_problems.append("inset frame overlaps the %s frame" % k)

    # Subtle hairline frame and scale label around the 0.4x assembled inset
    from matplotlib.patches import Rectangle
    ix0, iy0, iw_, ih_ = inset
    pad_f = 0.03
    A.ax.add_patch(Rectangle((ix0 - pad_f, iy0 - pad_f), iw_ + 2 * pad_f, ih_ + 2 * pad_f,
                             fill=False, edgecolor=pal["hair"], lw=0.5, zorder=5, clip_on=False))
    A.text(ix0 + iw_ / 2.0, iy0 - pad_f - 0.10, "0.4\u00d7 assembled",
           fs=FS, color=tk.SLATEDEEP, ha="center", va="baseline", zorder=6)

    # ---------------------------------------------------------------- vector overlay
    slate = tk.SLATE
    for si, p0, p1 in runs:
        A.ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=slate, lw=tk.LINE_WIDTHS_PT["leader"],
                  linestyle=(0, TRACE_DASH), dash_capstyle="butt", zorder=5, clip_on=False)
    texts = []
    for bd in badges:
        p = placed.get(bd["code"])
        if p is None:
            continue
        mk, ms = MARKER[bd["servo"]]
        A.ax.plot([p["marker"][0]], [p["marker"][1]], linestyle="none", marker=mk, markersize=ms,
                  markeredgewidth=0.0, color=tk.INK, zorder=7, clip_on=False)
        t = A.text(p["text"][0], p["text"][1], bd["code"], fs=FS, ha="left", va="baseline", zorder=8)
        texts.append((bd["code"], t))
    for k_, colname in (("x", "vermilion"), ("y", "green"), ("z", "cobalt")):
        e = tri_o + s_arm * arms[k_]
        A.ax.plot([tri_o[0], e[0]], [tri_o[1], e[1]], color=pal[colname], lw=0.9, linestyle="-",
                  solid_capstyle="butt", zorder=6, clip_on=False)
        u = arms[k_] / np.hypot(*arms[k_])
        A.text(e[0] + 0.045 * u[0], e[1] + 0.045 * u[1], k_, fs=FS, fontstyle="italic", ha="center", va="center")

    if PREVIEW:
        out = os.path.join(os.environ.get("P09_DRAFT") or ".", STEM + "_preview.png")
        fig.savefig(out, dpi=DPI)
        print("preview", out, "framing", framing)
        print("problems", A.problems() + lay_problems)
        return

    # ---------------------------------------------------------------- checks at output resolution
    rad = max(1, round(0.004 * DPI))
    yy, xx = np.mgrid[-rad:rad + 1, -rad:rad + 1]
    near_D = ndimage.binary_dilation(occ_D, structure=(xx ** 2 + yy ** 2) <= rad ** 2)
    trace_hits = 0
    for si, p0, p1 in runs:
        n = max(2, int(np.hypot(*(p1 - p0)) * DPI * 2) + 1)
        tt = np.linspace(0.0, 1.0, n)
        Pq = p0[None, :] + tt[:, None] * (p1 - p0)[None, :]
        k_hit = int(at(near_D, Pq, DPI).sum())
        if k_hit:
            trace_hits += k_hit
            lay_problems.append("trace line of %s within 0.004 in of a part (%d samples)" % (segs[si]["name"], k_hit))
    del near_D
    S_D = sat(occ_D)
    # Window extents in overlay inches at 600 dpi, as label_metrics() planned them (fig.draw_without_rendering()
    # would leave fig.dpi at 72: the house save format is pdf).
    fig.set_dpi(600)
    ren = fig.canvas.get_renderer()
    inv = A.ax.transData.inverted()
    for code, t in texts:
        bb = t.get_window_extent(renderer=ren)
        (bx0, by0), (bx1, by1) = inv.transform([(bb.x0, bb.y0), (bb.x1, bb.y1)])
        wb = placed[code]["wbox"]
        dev = max(abs(bx0 - wb[0]), abs(by0 - wb[1]), abs(bx1 - wb[2]), abs(by1 - wb[3]))
        if dev > 0.004:
            lay_problems.append("label %s extent differs from its planned box by %.4f in" % (code, dev))
        box = expand(placed[code]["box"], CLR_LABEL - 0.012)
        if box_sum(S_D, *grid_rc(box, DPI)):
            lay_problems.append("label %s ink within %.3f in of a part" % (code, CLR_LABEL - 0.012))
    fig.set_dpi(DPI)
    for code, p in placed.items():
        m, rm = p["marker"], p["rm"] + 0.004
        if box_sum(S_D, *grid_rc((m[0] - rm, m[1] - rm, m[0] + rm, m[1] + rm), DPI)):
            r0, r1, c0, c1 = grid_rc((m[0] - rm, m[1] - rm, m[0] + rm, m[1] + rm), DPI)
            sub = occ_D[max(r0, 0):r1, max(c0, 0):c1]
            ys, xs = np.nonzero(sub)
            cx_ = (xs + max(c0, 0) + 0.5) / DPI
            cy_ = H - (ys + max(r0, 0) + 0.5) / DPI
            if (np.hypot(cx_ - m[0], cy_ - m[1]) < rm).any():
                lay_problems.append("badge %s marker touches a part" % code)
    ib = (inset[0], inset[1], inset[0] + inset[2], inset[1] + inset[3])
    if box_sum(S_D, *grid_rc(ib, DPI)):
        lay_problems.append("inset frame covers part of the main plate")
    if box_sum(S_D, *grid_rc(tri_box, DPI)):
        lay_problems.append("triad box touches a part")
    del S_D, occ_D
    gc.collect()
    if min(vis_frac.values()) <= 0.0:
        lay_problems.append("instances hidden: %r" % [n for n, v in vis_frac.items() if v <= 0.0])

    paths = A.finish(STEM, DPI, lay_problems)
    write_sidecars(paths, tk, dict(
        counts=counts, mesh_src=mesh_src, total_faces=total_faces, off=off, parent=parent, attach=attach, rule=rule,
        stl_of=stl_of, link_of=link_of, stacks={k: [it.name for it in v] for k, v in stacks.items()},
        badges=badges, placed=placed, n_free=n_free, segs=segs, seg_of=seg_of, runs=runs, frames=frames,
        search=search,
        maps=maps, s_in=s_in, spans=spans, framing=framing, inset=inset, s_I=s_I, tri_o=tri_o,
        vis_frac=vis_frac, lab=lab, view=view, span_asm=hi_a - lo_a, trace_hits=trace_hits))
    print("ok", [os.path.basename(p) for p in paths], "framing", framing, "inset", inset, "triad", tri_o.tolist(),
          "min visible fraction %.4f (%s)" % min((v, n) for n, v in vis_frac.items()))


def write_sidecars(paths, tk, v):
    pal = tk.TK_PALETTE
    view = v["view"]
    groups = sorted({hand_group(s) for s in v["stl_of"].values()})
    tones = {g: list(C.chain_ramp(g) if g in C.CHAINS else C.ramp("neutral")) for g in groups}
    explode = []
    for name in sorted(v["off"]):
        explode.append({"instance": name, "stl": "stl/" + v["stl_of"][name], "link": v["link_of"][name],
                        "stack": stack_of(v["stl_of"][name]), "parent": v["parent"][name],
                        "offset_mm": [round(float(c), 4) for c in v["off"][name]],
                        "attach_mm": [round(float(c), 4) for c in v["attach"][name]], "rule": v["rule"][name]})
    badges = []
    for bd in v["badges"]:
        p = v["placed"][bd["code"]]
        sg = v["segs"][v["seg_of"][bd["code"]]]
        badges.append({
            "code": bd["code"], "joint": bd["name"], "servo": bd["servo"],
            "marker": "filled %s %.1f pt, ink" % ("circle" if bd["servo"] == "MG90S" else "square",
                                                   MARKER[bd["servo"]][1]),
            "parent_part": bd["parent"], "child_part": bd["child"], "parent_link": bd["parent_link"],
            "child_link": bd["child_link"], "trace_segment_of": sg["name"],
            "joint_point_at_parent_mm": [round(float(c), 4) for c in bd["p_parent"]],
            "joint_point_at_child_mm": [round(float(c), 4) for c in bd["p_child"]],
            "marker_in": [round(float(c), 4) for c in p["marker"]],
            "label_in": [round(float(c), 4) for c in p["text"]], "label_position": p["type"],
            "label_ink_box_in": [round(float(c), 4) for c in p["box"]],
            "label_window_box_in": [round(float(c), 4) for c in p["wbox"]],
            "score": round(float(p["score"]), 4),
            "ground_runs_in": p["ground_runs_in"], "candidates_alone": int(v["n_free"][bd["code"]])})
    layout = {"width_in": W, "height_in": H, "dpi_png": DPI, "layout_grid_dpi": LDPI,
              "column_frames_in": {k: list(f) for k, f in v["frames"].items()},
              "framing": v["framing"], "scale_in_per_mm": round(v["s_in"], 6),
              "scale_px_per_mm": round(v["s_in"] * DPI, 4),
              "inset_frame_in": list(v["inset"]), "inset_scale_ratio": INSET_RATIO,
              "inset_scale_in_per_mm": round(v["s_I"], 6), "triad_origin_in": v["tri_o"].tolist(),
              "spans_camera_mm": {k: np.round(s, 2).tolist() for k, s in v["spans"].items()},
              "assembled_span_camera_mm": np.round(v["span_asm"], 2).tolist(),
              "trace_runs_drawn": len(v["runs"]), "trace_segments": len(v["segs"]),
              "rules": {"trace_clear_of_parts_in": CLR_TRACE, "trace_min_run_in": MIN_RUN,
                        "trace_clip_around_labels_in": CLIP_LABEL, "marker_clear_in": CLR_MARK,
                        "label_clear_of_parts_in": CLR_LABEL, "label_clear_of_trace_in": CLR_LABEL_TRACE,
                        "label_to_label_in": CLR_LABEL_LABEL, "marker_to_marker_gap_in": MARK_GAP,
                        "label_to_other_marker_centre_in": OTHER_MARK, "label_to_figure_edge_in": EDGE,
                        "own_line_beside_marker_in": LINE_BESIDE, "marker_step_in": STEP_M,
                        "label_box": "glyph ink extents (TextPath) for clearances; window extents never overlap",
                        "label_gap_pt": 1.5, "label_types_penalty": TYPE_PEN,
                        "score": "type penalty + 0.6 x distance (in) of the marker (inline labels: the midpoint of "
                                 "marker and label) from the middle of its ground run",
                        "candidates_kept_per_badge": KEEP, "search_node_limit": NODE_LIMIT},
              "badge_search": [{"badges": [str(c) for c in g["badges"]], "nodes": int(g["nodes"]),
                                "complete": bool(g["complete"]), "solved": bool(g["solved"])}
                               for g in v["search"]]}
    numbers = [
        {"printed": "J01-J18 (badge codes)", "class": "copied from cad/parameters.py JOINTS (code, name, servo)",
         "value": [{"code": b["code"], "joint": b["joint"], "servo": b["servo"]} for b in badges]},
        {"printed": "none (the caption's counts)", "class": "computed from stl/manifest.csv and cad/kinematics.py "
         "INSTANCES", "value": dict(v["counts"], instances=70, faces_total=v["total_faces"])},
    ]
    discrepancies = [
        "cad_plate_spec.md section 14 (hand1) says '54 printable part files'; stl/manifest.csv has 55 rows "
        "(70 prints) at both the render commit f8315ea and the paper pin 764b939, matching the caption.",
        "The caption says the meshes are rendered 'by the repository's hidden-line vector renderer'. The plate uses "
        "the house posterised hidden-line renderer of these figures (_p09_render.py, adapted from tkhand "
        "tools/guide/render.py: same z-buffer visibility and silhouette/crease rule, plus the house tone ramps and "
        "2x supersampling). Suggested wording: 'by a posterised hidden-line renderer adapted from the repository's "
        "tools/guide/render.py'.",
        "The caption says 'at revision 764b939'; the meshes were read at f8315ea, and every one of the 55 STL blobs "
        "is identical at 764b939 (checked per file), as are the HOME pose and the instance transforms used here.",
        "The caption does not mention that the plate shows two sub-assemblies at one common scale (hand with "
        "gimbal; forearm), the orthographic three-quarter view, the dashed trace lines, or the inset scale "
        "(%.1f of the main scale); cad_plate_spec section 15 also asks for the words 'digital render' and the "
        "commit." % INSET_RATIO,
    ]
    deviations = [
        "Plate type P3 (exploded view, orthographic house view) as the hero instead of P1/P8: the caption asks for "
        "an exploded plate with joint badges, which a perspective hero cannot carry legibly.",
        "Two sub-assemblies at one common scale side by side (hand stack with the palm fixed, including the thumb, "
        "palm cover and Cardan gimbal; forearm stack with the spine fixed). No trace line joins the two stacks.",
        "Explode directions follow tools/guide/book.py; magnitudes are larger than the guide's per-page values "
        "(table 'explode' lists every offset and rule). Coupler links leave along their journal axis: index and "
        "middle along +X of the proximal (the side the link sits on, as in the guide); ring and pinky along -X, "
        "which keeps them off the neighbouring finger in this view; the thumb link along metacarpal +X (the "
        "guide's -Y would run it into the index link here).",
        "Trace lines are drawn on the white ground only (not over parts) and are clipped %.3f in from parts and "
        "%.3f in around labels; stretches shorter than %.2f in are omitted. Dash pattern %r pt." % (
            CLR_TRACE, CLIP_LABEL, MIN_RUN, TRACE_DASH),
        "Badge design (filled circle 4.2 pt / filled square 3.8 pt on the joint's trace line, 7 pt code beside or "
        "inline) is this figure's own: no badge code exists in tools/guide. The 18 codes are keyed identifiers "
        "defined in the caption, so the six-callout limit of section 9 does not apply to them.",
        "Inset: assembled HOME (all 70 instances, T = instance_transforms()) at %.1f of the main scale, flat t1 "
        "tone per ramp (unlit), no creases, silhouettes 0.5 pt (0.9 pt would fill the small parts); no text." % (
            INSET_RATIO,),
        "No scale bar (house iso view, section 9).",
    ]
    sources = v["mesh_src"] + [
        C.repo_source("cad/kinematics.py", note="INSTANCES (70), HOME, instance_transforms(), link_transforms(), "
                                                "skeleton() at HOME"),
        C.repo_source("cad/parameters.py", note="JOINTS: codes J01-J18, joint names and servo types; COUPLER and "
                                                "FINGER_LENGTHS for pivot A"),
        C.repo_source("cad/coupler.py", note="linkage(): pivot A (a0 from P.COUPLER), the ear journal each coupler "
                                             "link hooks onto; anchor of the five coupler trace lines"),
        C.repo_source("stl/manifest.csv", note="55 files, 70 prints, materials (65 PETG, 5 TPU 95A)"),
        C.repo_source("tools/guide/book.py", note="assembly (explode) directions cited per instance"),
        C.repo_source("tools/guide/render.py", note="reference hidden-line renderer adapted by _p09_render.py"),
        C.paper_source(TEX, "L12 caption; L25"),
    ]
    prov = {
        "figure_type": "P3 exploded plate of repository geometry (hero), with an assembled inset",
        "sources": sources,
        "method": (
            "The 70 instances of cad/kinematics.py INSTANCES (55 STL files, each checked against its git blob at the "
            "render commit and at the paper pin) are posed at HOME with instance_transforms() and offset by the "
            "explode table (tools/guide/book.py directions). Hand stack: palm fixed; forearm stack: spine fixed. Both "
            "are rendered orthographically from (1, 1, 0.6) at one common scale (%.5f in/mm) by the house posterised "
            "hidden-line renderer (four tones per ramp, key light only, per-pixel crease-aware normals, 2x "
            "supersampling, silhouettes 0.9 pt, creases > 28 deg 0.5 pt). Every visible edge piece is kept and "
            "chained silhouette and crease polylines shorter than %.1f px are dropped (the renderer's default, as in "
            "tools/guide/render.py, drops each edge piece shorter than 0.3 px, which broke the outline of the "
            "dorsal hub shell where its finely tessellated rim is seen end-on). Each trace line joins an instance's "
            "attachment point (assembled world point) at its parent's offset to the same point at its own offset; "
            "the attachment point is a joint point of skeleton(), a fixed axis point, pivot A on the ear for the five "
            "coupler links (cad/coupler.py), or else the instance's bounding-box centre (table 'explode'). "
            "Badge J_k sits on the trace segment whose end points are joint k's point at its parent part's and at its "
            "child part's offsets (checked to match exactly one segment). Placement uses a %d dpi occupancy grid of "
            "the same geometry: markers on ground at least %.3f in from parts and other lines; labels (measured "
            "by their glyph ink) at least %.3f in from parts and %.3f in from other lines. Each candidate is "
            "scored by label side (right, left, diagonal, inline) and centring in its ground run; interacting "
            "badges are placed together by an exhaustive branch-and-bound search for the least summed score, "
            "subject to markers %.3f in apart, labels %.3f in apart and every label at least %.3f in from any "
            "other badge's marker. The final raster is checked at its own resolution (trace lines, labels, "
            "markers, inset and triad clear of parts; ground pure white)."
            % (v["s_in"], LINE_MIN_PX, LDPI, CLR_MARK, CLR_LABEL, CLR_LABEL_TRACE, MARK_GAP, CLR_LABEL_LABEL,
               OTHER_MARK)),
        "checks": {"counts": v["counts"], "instances": 70, "faces_total": v["total_faces"],
                   "visible_fraction_layout_grid": v["vis_frac"],
                   "visible_fraction_min": min(v["vis_frac"].values()),
                   "trace_samples_near_parts_at_output_dpi": v["trace_hits"],
                   "layout_problems": "none (A.finish raises otherwise)"},
        "numbers": numbers,
        "discrepancies": discrepancies,
        "deviations": deviations,
        "orientation": "+Y is dorsal and +X radial (cad/kinematics.py); the camera (1, 1, 0.6) looks from the "
                       "dorsal-radial side and above, so the thumb is at the left of the hand stack and the pinky at "
                       "the right; the triad shows the world axes.",
        "colours": {"text": [tk.INK], "chain_ramps": {c: list(C.chain_ramp(c)) for c in C.CHAINS},
                    "neutral_ramp": list(C.ramp("neutral")), "trace": tk.SLATE, "badges": tk.INK,
                    "triad": {"x": pal["vermilion"], "y": pal["green"], "z": pal["cobalt"]}},
        "layout": layout,
        "badges": badges,
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(pth, C.PAPER_DIR) if not DRAFT else os.path.basename(pth) for pth in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)

    plate = {
        "type": "P3 exploded view (hero; recorded deviation from P1/P8)",
        "view": "exploded",
        "subject": "hand1: 70 instances of the 55 printed STL files, two sub-assemblies at one scale",
        "sources": v["mesh_src"] + sources[len(v["mesh_src"]):len(v["mesh_src"]) + 5],
        "pose": {"source": "cad/kinematics.py", "name": "HOME", "joints_deg": "all 18 at 0",
                 "transforms": "instance_transforms() then the explode offset of each instance"},
        "camera": {"projection": "orthographic", "direction": list(VIEW_DIR), "up": [0.0, 0.0, 1.0],
                   "roll_deg": 0.0, "fovy_deg": None, "view_rows": np.round(view, 6).tolist()},
        "tones": {"source": "tk_plot_style TK_PLATE_TONES (subject ramp turned to each chain hue; neutral)",
                  "per_group": tones, "levels": R.TONES,
                  "inset": "flat t1 of each ramp, unlit"},
        "edges": {"crease_deg": R.CREASE_DEG, "depth_eps_mm": R.DEPTH_EPS, "silhouette_pt": 0.9, "crease_pt": 0.5,
                  "inset_silhouette_pt": 0.5, "inset_creases": False,
                  "edge_piece_min_px": EDGE_PIECE_MIN_PX, "polyline_min_px": LINE_MIN_PX,
                  "polylines_drawn": LINE_STATS,
                  "trace_line": {"pt": tk.LINE_WIDTHS_PT["leader"], "colour": tk.SLATE,
                                 "dash_pt": list(TRACE_DASH), "drawn_on": "white ground only"}},
        "explode": explode,
        "explode_magnitudes_mm": E,
        "stacks": v["stacks"],
        "badges": badges,
        "visible_fraction": v["vis_frac"],
        "framing": v["framing"],
        "scale": {"in_per_mm": round(v["s_in"], 6), "inset_ratio": INSET_RATIO, "scale_bar": None},
        "layout": layout,
        "output": {"width_in": W, "height_in": H, "dpi": DPI, "supersample": SS,
                   "supersample_method": "2x grid averaged down by area", "formats": ["pdf", "png"]},
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
    }
    C.assert_no_abs_paths(plate)
    C.write_plate_sidecar(STEM, plate)


if __name__ == "__main__":
    main()
