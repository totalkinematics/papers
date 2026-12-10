"""dog1 stand pose assembled from the committed STLs, for the fig01 hero plate.

Placement only, no new geometry. Every printed part is a committed STL at the pinned commit
(_plate.stl). Parts are posed with values read from the pinned cad/parameters.py and with the
firmware's planar five-bar kinematics (firmware/src/kinematics.cpp, ported here in double precision).
The pose is the gait neutral foot point (firmware/src/gait.cpp neutralFoot), so the stand height is
STANDING_HEIGHT_NOM.

Bought parts have no STL. The pitch and ab/ad motors and the foot balls are drawn as plain
envelopes: a MOTOR_DIA x MOTOR_HEIGHT cylinder and a FOOT_BALL_DIAMETER sphere. They are named as
envelopes in the sidecar. Bearings, shafts, pins, ropes and fasteners are not modelled solids, so
they are not drawn.

Frames. The pitch-plane coordinates (u, w) follow the firmware: u is forward (+X), w is up (+Z),
the clock angle is 0 straight down and +90 forward. A pitch-plane point maps to body
(hip_x + u, y, hip_z + w). The left-leg stations along Y come from the pitch stack in
cad/parameters.py; the right leg mirrors them. Left parts and the mirrored right STLs (drums,
leg_distal_rear_right) use the same rotation. Parts shared by both sides (cranks, front distal link,
foot cup, small drums) are turned 180 degrees about their long axis on the right, so their outboard
face stays outboard. Every placement is a proper rotation.
"""
import sys

sys.dont_write_bytecode = True

import math  # noqa: E402
from functools import lru_cache  # noqa: E402

import numpy as np  # noqa: E402
import trimesh  # noqa: E402

import _common as C  # noqa: E402
import _plate as PL  # noqa: E402

PARAMS = "cad/parameters.py"
KIN = "firmware/src/kinematics.cpp"
GAIT = "firmware/src/gait.cpp"
LEGS = ("FL", "FR", "BL", "BR")
PARAM_NAMES = (
    "LEG_UPPER_LINK_C", "LEG_LOWER_LINK_D", "FOOT_BALL_OFFSET_M", "FOOT_ANGLE_PHI",
    "FOOT_BALL_DIAMETER", "LEG_ZERO_REACH", "BODY_LENGTH", "BODY_HEIGHT", "ABAD_AXIS_Y",
    "ABAD_AXIS_Z", "CRANK_A_Y0", "PITCH_DRUM_INNER_Y", "DRUM_B_Y0", "DISTAL_FRONT_Y0", "CRANK_B_Y0",
    "DISTAL_REAR_Y0", "FOOT_CENTRE_Y", "FOOT_ABAD_OFFSET", "LINK_THICK", "FOOT_SPIGOT_LEN",
    "FOOT_CUP_THICK", "ROPE_PLANE_A_Y", "ROPE_PLANE_B_Y", "PITCH_MOTOR_PLATE_Y1",
    "PITCH_MOTOR_FACE_Y", "ABAD_DRUM_GAP", "SMALL_DRUM_B_HUB_EXT", "SMALL_DRUM_HUB_TO_CORE_MID",
    "CAPSTAN_CENTRE_DIST", "MOTOR_DIA", "MOTOR_HEIGHT", "STANDING_HEIGHT_NOM",
    "GAIT_FOOT_NEUTRAL_OFFSET_X", "CAPSTAN_SMALL_DRUM_D_EFF", "CAPSTAN_LARGE_DRUM_D_EFF",
    "ROPE_DIAMETER", "CAPSTAN_TANGENT_DEG", "CRANK_DRUM_CLOCK_DEG", "EBOX_HEIGHT",
)


@lru_cache(maxsize=None)
def params():
    """Values read from the pinned cad/parameters.py (imported from a temporary extract)."""
    with C.pinned_tree(("cad",)):
        import cad.parameters as prm
        v = {n: float(getattr(prm, n)) for n in PARAM_NAMES}
        v["ZERO_HALF_DEG"] = float(prm.zero_pose_crank_half_angle_deg())
        v["hips"] = {k: tuple(float(x) for x in p) for k, p in prm.hip_positions().items()}
        v["motor_clock_deg"] = {(e, j): float(prm.pitch_motor_clock_deg(e, j))
                                for e in ("front", "rear") for j in "AB"}
        v["sector_offset_deg"] = {(e, j): float(prm.pitch_drum_sector_offset_deg(e, j))
                                  for e in ("front", "rear") for j in "AB"}
        v["small_drum_len"] = {"A": float(prm.small_drum_length()),
                               "B": float(prm.small_drum_length(prm.SMALL_DRUM_B_HUB_EXT))}
        v["abad"] = {s: {k: float(x) for k, x in prm.abad_drive(s).items()} for s in (1, -1)}
    return v


# --------------------------------------------------------------------------- kinematics
def at_clock(r, th):
    return np.array([r * math.sin(th), -r * math.cos(th)])


def clock_of(p):
    return math.atan2(p[0], -p[1])


def rotate(p, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([c * p[0] - s * p[1], s * p[0] + c * p[1]])


def wrap_pi(a):
    while a > math.pi:
        a -= 2.0 * math.pi
    while a <= -math.pi:
        a += 2.0 * math.pi
    return a


class Kinematics:
    """Double-precision port of the planar five-bar in firmware/src/kinematics.cpp."""

    def __init__(self, v):
        self.c, self.d, self.m = v["LEG_UPPER_LINK_C"], v["LEG_LOWER_LINK_D"], v["FOOT_BALL_OFFSET_M"]
        self.phi = math.radians(v["FOOT_ANGLE_PHI"])
        self.half = math.radians(v["ZERO_HALF_DEG"])
        self.alpha = math.atan2(self.m * math.sin(self.phi), self.d + self.m * math.cos(self.phi))
        self.reach = math.sqrt(self.d ** 2 + self.m ** 2 + 2.0 * self.d * self.m * math.cos(self.phi))

    def far_knee(self, ea, eb):
        span = eb - ea
        dist = float(np.hypot(*span))
        if not (1e-3 < dist < 2.0 * self.d):
            raise AssertionError("elbows out of reach")
        h = math.sqrt(self.d ** 2 - 0.25 * dist * dist)
        mid = 0.5 * (ea + eb)
        n = np.array([-span[1], span[0]]) / dist
        k1, k2 = mid + n * h, mid - n * h
        return k1 if np.hypot(*k1) > np.hypot(*k2) else k2

    def crank_toward(self, target, reach, branch):
        r = float(np.hypot(*target))
        cg = (self.c ** 2 + r * r - reach * reach) / (2.0 * self.c * r)
        if not -1.0 <= cg <= 1.0:
            raise AssertionError("target out of reach")
        return clock_of(target) + branch * math.acos(cg)

    def forward(self, qa, qb):
        ea = at_clock(self.c, self.half + qa)
        eb = at_clock(self.c, -self.half + qb)
        knee = self.far_knee(ea, eb)
        el = (knee - eb) / self.d
        en = np.array([-el[1], el[0]])
        foot = knee + el * self.m * math.cos(self.phi) + en * self.m * math.sin(self.phi)
        return {"ea": ea, "eb": eb, "knee": knee, "foot": foot}

    def inverse(self, foot):
        tb = self.crank_toward(foot, self.reach, -1.0)
        eb = at_clock(self.c, tb)
        to_foot = foot - eb
        el = rotate(to_foot / np.hypot(*to_foot), -self.alpha)
        knee = eb + el * self.d
        ta = self.crank_toward(knee, self.d, 1.0)
        return wrap_pi(ta - self.half), wrap_pi(tb + self.half), knee


# --------------------------------------------------------------------------- frames
X, Y, Z = np.eye(3)


def cols(*v):
    return np.column_stack(v)


def envelope_motor(v):
    return trimesh.creation.cylinder(radius=0.5 * v["MOTOR_DIA"], height=v["MOTOR_HEIGHT"], sections=64)


def envelope_ball(v):
    return trimesh.creation.icosphere(subdivisions=4, radius=0.5 * v["FOOT_BALL_DIAMETER"])


def _body(hip, uw, y):
    return np.array([hip[0] + uw[0], y, hip[2] + uw[1]])


def _dir3(uw):
    e = np.asarray(uw, dtype=float) / np.hypot(*uw)
    return np.array([e[0], 0.0, e[1]])


def _link_R(e3, side, mirrored):
    """Link frame: local +X along the link, local +Z along +Y (left) or its mirror (right)."""
    n3 = np.array([e3[2], 0.0, -e3[0]])
    if side > 0 or mirrored:
        return cols(e3, n3, Y)
    return cols(e3, -n3, -Y)


def citations():
    find = C.find_line
    return {
        "pose": C.cite(GAIT, find(GAIT, "Vec3 neutralFoot(Leg leg)")),
        "kinematics_forward": C.cite(KIN, find(KIN, "bool planarForward")),
        "kinematics_inverse": C.cite(KIN, find(KIN, "bool planarInverse")),
        "kinematics_far_knee": C.cite(KIN, find(KIN, "bool farKnee")),
        "abad_origin": C.cite(KIN, find(KIN, "Vec3 abadOrigin(Leg leg)")),
        "hip_positions": C.cite(PARAMS, find(PARAMS, "def hip_positions")),
        "zero_half_angle": C.cite(PARAMS, find(PARAMS, "def zero_pose_crank_half_angle_deg")),
        "pitch_stack": C.cite(PARAMS, find(PARAMS, "PITCH_STACK_W = ")),
        "pitch_motor_clock": C.cite(PARAMS, find(PARAMS, "def pitch_motor_clock_deg")),
        "pitch_drum_sector": C.cite(PARAMS, find(PARAMS, "def pitch_drum_sector_offset_deg")),
        "pitch_motor_face": C.cite(PARAMS, find(PARAMS, "PITCH_MOTOR_FACE_Y = ")),
        "small_drum_length": C.cite(PARAMS, find(PARAMS, "def small_drum_length")),
        "abad_drive": C.cite(PARAMS, find(PARAMS, "def abad_drive")),
        "motor_envelope": C.cite(PARAMS, find(PARAMS, "MOTOR_HEIGHT = ")),
        "ball_envelope": C.cite(PARAMS, find(PARAMS, "FOOT_BALL_DIAMETER = ")),
        "drive_stations": C.cite("cad/build_hip.py", find("cad/build_hip.py", "def drive_stations")),
        "pitch_parts": C.cite("cad/build_hip.py", find("cad/build_hip.py", "def pitch_parts")),
        "pitch_drum_centre": C.cite("cad/build_capstan.py", find("cad/build_capstan.py", "def pitch_drum_centre_deg")),
        "distal_rear_handedness": C.cite("docs/assembly.md",
                                         find("docs/assembly.md", "`leg_distal_rear_right` on FR and BR")),
    }


def sector_clock_deg(item, hip, r_min=60.0):
    """Clock angle of a placed large drum's rim sector: opposite the widest gap between rim vertices."""
    p = item.vertices()
    u, w = p[:, 0] - hip[0], p[:, 2] - hip[2]
    rim = np.hypot(u, w) > r_min
    ang = np.sort(np.degrees(np.arctan2(u[rim], -w[rim])) % 360.0)
    gaps = np.diff(np.concatenate([ang, ang[:1] + 360.0]))
    k = int(np.argmax(gaps))
    return float((ang[k] + 0.5 * gaps[k] + 180.0) % 360.0)


# --------------------------------------------------------------------------- assembly
def build():
    """Items for the full stand-pose assembly plus per-leg geometry for overlays and the sidecar."""
    v = params()
    kin = Kinematics(v)
    items, legs = [], {}

    def add(mesh, R, t, ramp, name, source):
        items.append(PL.Item(mesh, PL.pose(R, t), ramp, name, source))

    def add_stl(stl_name, R, t, ramp, name):
        add(PL.stl(stl_name), R, t, ramp, name, "stl/%s.stl" % stl_name)

    # body: STLs already in the body frame, plus the electronics box stack on the chassis top
    for name in ("chassis_core_front", "chassis_core_rear", "hip_block_front", "hip_block_rear",
                 "battery_cradle", "cam_mount", "tof_mount"):
        add_stl(name, None, (0.0, 0.0, 0.0), "neutral", "body/" + name)
    add_stl("ebox", None, (0.0, 0.0, 0.5 * v["BODY_HEIGHT"]), "neutral", "body/ebox")
    add_stl("ebox_lid", None, (0.0, 0.0, 0.5 * v["BODY_HEIGHT"] + v["EBOX_HEIGHT"]), "neutral", "body/ebox_lid")

    motor, ball = envelope_motor(v), envelope_ball(v)
    stand_z = -v["STANDING_HEIGHT_NOM"] + 0.5 * v["FOOT_BALL_DIAMETER"]
    for leg in LEGS:
        front, side = leg[0] == "F", (1 if leg[1] == "L" else -1)
        end, sx = ("front", 1.0) if front else ("rear", -1.0)
        hip = v["hips"][leg]
        tag = leg + "/"
        add_stl("carrier_" + leg.lower(), None, (0.0, 0.0, 0.0), "neutral", tag + "carrier")

        # pose: gait neutral foot, ab/ad 0 (firmware inverseKinematics reduces to the planar case)
        foot_body = np.array([sx * (0.5 * v["BODY_LENGTH"] + v["GAIT_FOOT_NEUTRAL_OFFSET_X"]),
                              side * (v["ABAD_AXIS_Y"] + v["FOOT_ABAD_OFFSET"]), stand_z])
        uw_foot = np.array([foot_body[0] - hip[0], foot_body[2] - v["ABAD_AXIS_Z"]])
        lat = v["FOOT_ABAD_OFFSET"]
        dy, dz = foot_body[1] - side * v["ABAD_AXIS_Y"], foot_body[2] - v["ABAD_AXIS_Z"]
        w = -math.sqrt(dy * dy + dz * dz - lat * lat)
        abad = wrap_pi(math.atan2(dz, dy) - math.atan2(w, side * lat))
        if abs(abad) > 1e-12 or abs(w - uw_foot[1]) > 1e-9:
            raise AssertionError("stand pose is not at ab/ad zero")
        qa, qb, knee_inv = kin.inverse(uw_foot)
        g = kin.forward(qa, qb)
        if np.hypot(*(g["foot"] - uw_foot)) > 1e-9 or np.hypot(*(g["knee"] - knee_inv)) > 1e-9:
            raise AssertionError("forward(inverse(foot)) does not close")
        ea, eb, knee = g["ea"], g["eb"], g["knee"]
        o = np.zeros(2)

        # links (left stations; right mirrored)
        def link(stl_name, p, q, y0, mirrored, name, extra=None):
            e3 = _dir3(q - p)
            R = _link_R(e3, side, mirrored)
            t = _body(hip, p, side * y0)
            T = PL.pose(R, t)
            if extra is not None:
                T = T @ extra
            items.append(PL.Item(PL.stl(stl_name), T, "neutral", tag + name, "stl/%s.stl" % stl_name))
            return T

        link("leg_crank", o, ea, v["CRANK_A_Y0"], False, "crank A")
        link("leg_distal_front", ea, knee, v["DISTAL_FRONT_Y0"], False, "distal front")
        link("leg_crank", o, eb, v["CRANK_B_Y0"], False, "crank B")
        rear_name = "leg_distal_rear_left" if side > 0 else "leg_distal_rear_right"
        T_dr = link(rear_name, eb, knee, v["DISTAL_REAR_Y0"], True, "distal rear")

        # foot cup on the rear distal link's spigot, ball outboard of it
        m, phi = v["FOOT_BALL_OFFSET_M"], math.radians(v["FOOT_ANGLE_PHI"])
        boss = (v["LEG_LOWER_LINK_D"] + m * math.cos(phi), -m * math.sin(phi))
        spigot = v["LINK_THICK"] + v["FOOT_SPIGOT_LEN"]
        if side > 0:
            T_cup = T_dr @ PL.pose(None, (boss[0], boss[1], spigot))
        else:
            T_cup = T_dr @ PL.pose(np.diag([1.0, -1.0, -1.0]), (boss[0], boss[1], -spigot))
        items.append(PL.Item(PL.stl("leg_foot_cup"), T_cup, "neutral", tag + "foot cup", "stl/leg_foot_cup.stl"))
        ball_c = _body(hip, g["foot"], side * v["FOOT_CENTRE_Y"])
        if abs(ball_c[2] - stand_z) > 1e-9 or abs(ball_c[0] - foot_body[0]) > 1e-9:
            raise AssertionError("ball centre is off the neutral foot point")
        cup_face = T_cup[:3, :3] @ np.array([0.0, 0.0, v["FOOT_CUP_THICK"]]) + T_cup[:3, 3]
        if abs(abs(cup_face[1]) + 0.5 * v["FOOT_BALL_DIAMETER"] - v["FOOT_CENTRE_Y"]) > 1e-9:
            raise AssertionError("foot cup face does not meet the ball")
        add(ball, None, ball_c, "metal", tag + "ball", "envelope: sphere, FOOT_BALL_DIAMETER")

        # large drums on the cranks, sector towards the motor
        drums = {}
        for joint, e_tip, y0 in (("A", ea, v["PITCH_DRUM_INNER_Y"]), ("B", eb, v["DRUM_B_Y0"])):
            e3 = _dir3(e_tip)
            n3 = np.array([e3[2], 0.0, -e3[0]])
            R = cols(n3, -e3, Y)
            name = "capstan_drum_%s_%s" % (leg.lower(), joint.lower())
            add_stl(name, R, _body(hip, o, side * y0), "subject", tag + "drum " + joint)
            drums[joint] = items[-1]

        # pitch motors (envelopes) and their small drums
        axes = {}
        for joint in "AB":
            clock = math.radians(v["motor_clock_deg"][(end, joint)])
            uw = at_clock(v["CAPSTAN_CENTRE_DIST"], clock)
            axes[joint] = uw
            centre = _body(hip, uw, side * (v["PITCH_MOTOR_FACE_Y"] - 0.5 * v["MOTOR_HEIGHT"]))
            add(motor, cols(X, -Z, Y), centre, "metal", tag + "motor " + joint,
                "envelope: cylinder, MOTOR_DIA x MOTOR_HEIGHT")
            hub_y = side * (v["PITCH_MOTOR_PLATE_Y1"] + v["ABAD_DRUM_GAP"])
            R = cols(X, -Z, Y) if side > 0 else cols(X, Z, -Y)
            add_stl("capstan_small_drum_" + joint.lower(), R, _body(hip, uw, hub_y), "subject",
                    tag + "small drum " + joint)
            core = abs(hub_y) + v["SMALL_DRUM_HUB_TO_CORE_MID"] + (v["SMALL_DRUM_B_HUB_EXT"] if joint == "B" else 0.0)
            rope = v["ROPE_PLANE_A_Y"] if joint == "A" else v["ROPE_PLANE_B_Y"]
            if abs(core - rope) > 1e-9:
                raise AssertionError("small drum core is off its rope plane")

        # sector check: the placed rim sector is centred on its motor, turned by the joint angle
        sector = {}
        for joint, q in (("A", qa), ("B", qb)):
            got = sector_clock_deg(drums[joint], hip)
            want = v["motor_clock_deg"][(end, joint)] + math.degrees(q)
            sector[joint] = round((got - want + 180.0) % 360.0 - 180.0, 3)
            if abs(sector[joint]) > 0.5:
                raise AssertionError("%s drum %s sector misses its motor by %.1f deg" % (leg, joint, sector[joint]))

        legs[leg] = {
            "hip": hip, "side": side, "end": end, "joints_rad": {"abad": 0.0, "a": qa, "b": qb},
            "ea": ea, "eb": eb, "knee": knee, "foot": g["foot"], "ball_centre": ball_c,
            "motor_axes_uw": axes, "sector_check_deg": sector,
        }

    # ab/ad drives on the hip blocks: motor envelope and small drum A; the large sector is part of
    # the carrier STL. Rear end mirrored fore-aft.
    for sx, end in ((1.0, "front"), (-1.0, "rear")):
        for side in (1, -1):
            d = v["abad"][side]
            s = d["facing"]
            sb = s * sx
            tag = "%s/abad %s " % (end, "left" if side > 0 else "right")
            centre = np.array([sx * d["motor_face_x"] + sb * 0.5 * v["MOTOR_HEIGHT"], d["motor_y"], d["motor_z"]])
            add(motor, cols(Y, Z, X), centre, "metal", tag + "motor", "envelope: cylinder, MOTOR_DIA x MOTOR_HEIGHT")
            hub = np.array([sx * (d["plate_inner_x"] - s * v["ABAD_DRUM_GAP"]), d["motor_y"], d["motor_z"]])
            add_stl("capstan_small_drum_a", cols(Y, -sb * Z, -sb * X), hub, "subject", tag + "small drum A")
            core_x = hub[0] - sb * v["SMALL_DRUM_HUB_TO_CORE_MID"]
            if abs(core_x - sx * d["rope_x"]) > 1e-9:
                raise AssertionError("ab/ad small drum core is off its rope plane")

    return {"items": items, "legs": legs, "params": v}


def leg_module(asm, leg):
    """Items of one leg module: its carrier and everything it carries."""
    return [it for it in asm["items"] if it.name.startswith(leg + "/")]


def sources(items):
    """Source records for every committed STL among `items`, in path order."""
    paths = sorted({it.source for it in items if it.source.startswith("stl/")})
    return [PL.stl_source(p[4:-4]) for p in paths]


def envelopes(items):
    return sorted({(it.name.split("/")[-1].rstrip(" AB").strip(), it.source) for it in items
                   if it.source.startswith("envelope")})
