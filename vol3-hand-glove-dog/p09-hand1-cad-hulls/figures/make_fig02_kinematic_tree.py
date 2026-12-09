"""Figure 2: kinematic tree and actuator channel map of hand1.

The tree is cad/kinematics.py LINK_PARENT (30 rigid links). The joint that
moves each link is read off link_transforms itself: each of the 18 joints is
nudged by +1 degree from HOME, and a link whose rotation relative to its
parent changes is driven by that joint. A turn of exactly one degree about a
single body axis marks the servo joint of that link; any other ratio marks a
passive coupling (the closed four-bar distal links and couplers of _couple,
and the geared thumb pinion). Ranges, servo models, PCA9685 addresses and the
cross terms come from cad/parameters.py JOINTS and are checked against Table
tab02_joints (sections/03_system_overview.tex) before anything is drawn. The
tree, the joint table and link_transforms are also checked to be unchanged
from the paper pin 764b939.
"""

import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402

STEM = "fig02_kinematic_tree"
ROWS = ("thumb", "index", "middle", "ring", "pinky")
CAP_EM = 0.7275          # Inter cap height per em (capHeight 1490 / unitsPerEm 2048)
FS = 7.0                 # body text, pt
FS_HEAD = 8.0            # chain headers, pt
CAPH = CAP_EM * FS / 72.0

# geometry, inches
LM, RM, TOPM = 0.05, 0.07, 0.04
PADX, PADT, PADB, LP = 0.055, 0.048, 0.052, 0.118
GI = 0.082               # glyph indent inside servo badges
BH = PADT + CAPH + LP + PADB
NH, NPADX = 0.16, 0.06
GBN = 0.035              # badge bottom to its link node
GS = 0.10                # node bottom to a hanging (passive) child
GB = 0.10                # hanging child to the next row's badges
GR = 0.08                # root column: badge top to the parent node
ARC = 0.215              # room above the top row for its cross-term arc and label
RP = NH / 2 + GBN + BH + NH / 2 + GS + NH + GB   # row pitch
DASH = (2.0, 1.4)
LW_EDGE, LW_BOX, LW_NODE, LW_ARC = 0.6, 0.6, 0.5, 0.5
UNICODE_MINUS = "\u2212"


# ---------------------------------------------------------------------------
# What the repository says
# ---------------------------------------------------------------------------
def rotation_delta(Ta, Tb):
    """Angle (deg) and unit axis of Ra^T Rb: the extra turn, in the link's own frame."""
    D = Ta[:3, :3].T @ Tb[:3, :3]
    v = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]])
    s = np.linalg.norm(v) / 2.0
    c = (np.trace(D) - 1.0) / 2.0
    axis = v / (2.0 * s) if s > 0 else np.zeros(3)
    return float(np.degrees(np.arctan2(s, c))), axis


def classify_links(K, P, step=1.0):
    """Driving joint of every non-root link from link_transforms (see module docstring)."""
    T0 = K.link_transforms({})
    rel0 = {l: np.linalg.inv(T0[p]) @ T0[l] for l, p in K.LINK_PARENT.items() if p}
    found = {l: [] for l in rel0}
    for j in P.JOINTS:
        T1 = K.link_transforms({j.name: j.home + step})
        for l, p in K.LINK_PARENT.items():
            if p:
                ang, axis = rotation_delta(rel0[l], np.linalg.inv(T1[p]) @ T1[l])
                if ang > 1e-9:
                    found[l].append((j.name, ang / step, axis))
    servo, passive = {}, {}
    for l, hits in found.items():
        if len(hits) != 1:
            raise SystemExit("link %s turns with %d joints" % (l, len(hits)))
        name, ratio, axis = hits[0]
        k = int(np.argmax(np.abs(axis)))
        if abs(ratio - 1.0) < 1e-9 and abs(abs(axis[k]) - 1.0) < 1e-9:
            servo[l] = {"joint": name, "axis": "xyz"[k], "sense": int(np.sign(axis[k]))}
        else:
            passive[l] = {"joint": name, "turn_per_deg_at_home": round(ratio, 6)}
    by_joint = {}
    for l, rec in servo.items():
        by_joint.setdefault(rec["joint"], []).append(l)
    if sorted(by_joint) != sorted(j.name for j in P.JOINTS) or any(len(v) != 1 for v in by_joint.values()):
        raise SystemExit("servo joints do not map one to one onto links: %r" % by_joint)
    expect_passive = {"thumb_pinion"} | {"%s_%s" % (c, n) for c in C.CHAINS for n in ("distal", "coupler")}
    if set(passive) != expect_passive:
        raise SystemExit("passive links differ: %r" % sorted(passive))
    for c in C.CHAINS:
        drv = "thumb_mcp_flex" if c == "thumb" else "%s_pip_flex" % c
        for n in ("distal", "coupler"):
            if passive["%s_%s" % (c, n)]["joint"] != drv:
                raise SystemExit("%s_%s is not driven by %s" % (c, n, drv))
    pin = passive["thumb_pinion"]
    if pin["joint"] != "thumb_cmc_rot" or abs(pin["turn_per_deg_at_home"] - P.THUMB_GEAR_RATIO) > 1e-9:
        raise SystemExit("thumb pinion is not geared %.3f : 1 to J13: %r" % (P.THUMB_GEAR_RATIO, pin))
    return servo, passive


def tex_joint_table():
    path = os.path.join(C.PAPER_DIR, "sections", "03_system_overview.tex")
    with open(path, encoding="utf-8") as fh:
        tex = fh.read()
    pat = re.compile(r"\\texttt\{(J\d\d)\}\s*&\s*\\texttt\{([a-z\\_]+)\}\s*&\s*(MG90S|MG996R)\s*&\s*"
                     r"\\texttt\{(?:0x)?(4[01])\}\s*/\s*(?:\\num\{)?(\d+)\}?\s*&\s*\$\[([-+]?\d+),\s*([-+]?\d+)\]\$"
                     r"([^\n]*)")
    rows = {}
    for m in pat.finditer(tex):
        code, name, servo, board, ch, lo, hi, rest = m.groups()
        cross = re.search(r"\$([+-]\d\.\d{4})\$\s*\(\\texttt\{(J\d\d)\}\)", rest)
        rows[code] = {"name": name.replace("\\_", "_"), "servo": servo, "board": int(board, 16) - 0x40,
                      "channel": int(ch), "lo": float(lo), "hi": float(hi),
                      "cross": (float(cross.group(1)), cross.group(2)) if cross else None}
    return rows


def check_against_tex(P):
    rows = tex_joint_table()
    if sorted(rows) != sorted(j.code for j in P.JOINTS):
        raise SystemExit("tab02_joints lists %r" % sorted(rows))
    for j in P.JOINTS:
        r = rows[j.code]
        cross = (round(j.cross, 4), P.JOINT_BY_NAME[j.cross_from].code) if j.cross_from else None
        mine = {"name": j.name, "servo": j.servo, "board": j.board, "channel": j.channel,
                "lo": float(j.lo), "hi": float(j.hi), "cross": cross}
        if mine != r:
            raise SystemExit("%s differs from tab02_joints: repo %r, tex %r" % (j.code, mine, r))
    return len(rows)


def check_paper_pin(K, P):
    """LINK_PARENT, link_transforms and every parameters.py constant equal at 764b939."""
    P0 = C.load_module_from_commit(C.PAPER_COMMIT, "cad/parameters.py", "p09_parameters_764b939")
    K0 = C.load_module_from_commit(C.PAPER_COMMIT, "cad/kinematics.py", "p09_kinematics_764b939")
    names = sorted(k for k in vars(P) if k.isupper())
    if names != sorted(k for k in vars(P0) if k.isupper()):
        raise SystemExit("parameters.py constants differ in name at 764b939")
    diff = [k for k in names if repr(getattr(P, k)) != repr(getattr(P0, k))]
    if diff:
        raise SystemExit("parameters.py constants differ at 764b939: %r" % diff)
    if K0.LINK_PARENT != K.LINK_PARENT:
        raise SystemExit("LINK_PARENT differs at 764b939")
    rng = np.random.default_rng(20261208)
    poses = [{}, {j.name: 0.5 * (j.lo + j.hi) for j in P.JOINTS}]
    poses += [{j.name: float(rng.uniform(j.lo, j.hi)) for j in P.JOINTS} for _ in range(3)]
    worst = 0.0
    for q in poses:
        A, B = K.link_transforms(q), K0.link_transforms(q)
        worst = max(worst, max(float(np.abs(A[l] - B[l]).max()) for l in A))
    if worst > 0.0:
        raise SystemExit("link_transforms differs at 764b939 by %g" % worst)
    return {"parameters_constants_compared": len(names), "link_transforms_poses_compared": len(poses),
            "max_abs_difference": worst}


# ---------------------------------------------------------------------------
# Drawing on an inch canvas
# ---------------------------------------------------------------------------
class Canvas:
    def __init__(self, tk, W, H):
        self.tk = tk
        self.W, self.H = W, H
        self.fig = C.manual_figure(W, H)
        self.ax = self.fig.add_axes([0.0, 0.0, 1.0, 1.0])
        self.ax.set_xlim(0.0, W)
        self.ax.set_ylim(0.0, H)
        self.ax.set_axis_off()
        self.rects = []          # free-standing elements, for the overlap check
        self._renderer = self.fig.canvas.get_renderer()

    def width(self, s, size=FS, weight="normal"):
        t = self.ax.text(0.0, 0.0, s, fontsize=size, fontweight=weight)
        w = t.get_window_extent(renderer=self._renderer).width / self.fig.dpi
        t.remove()
        return w

    def text(self, x, y, s, size=FS, weight="normal", color=None, ha="left", rect=None, z=6):
        """Text with its baseline at y; registers its box for the overlap check if rect."""
        t = self.ax.text(x, y, s, fontsize=size, fontweight=weight, color=color or self.tk.INK,
                         ha=ha, va="baseline", zorder=z)
        if rect:
            w = self.width(s, size, weight)
            x0 = {"left": x, "center": x - w / 2.0, "right": x - w}[ha]
            self.rects.append((rect, x0, y - 0.2 * size / 72.0, x0 + w, y + CAP_EM * size / 72.0))
        return t

    def box(self, x0, y0, w, h, fc, ec, lw, dashed=False, rounding=0.035, z=4):
        from matplotlib.patches import FancyBboxPatch
        p = FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0,rounding_size=%g" % rounding,
                           fc=fc, ec=ec, lw=lw, linestyle=(0, DASH) if dashed else "-",
                           zorder=z, joinstyle="round")
        self.ax.add_patch(p)

    def line(self, xs, ys, dashed=False, color=None, lw=LW_EDGE, z=2):
        self.ax.plot(xs, ys, color=color or self.tk.INK, lw=lw,
                     linestyle=(0, DASH) if dashed else "-", solid_capstyle="butt",
                     dash_capstyle="butt", zorder=z)

    def glyph(self, x, y, kind, z=7):
        ms = 3.3 if kind == "o" else 3.0
        self.ax.plot([x], [y], marker=kind, ms=ms, color=self.tk.INK, mec="none",
                     linestyle="none", zorder=z)

    def arc(self, a, b, rad, z=5):
        from matplotlib.patches import FancyArrowPatch
        p = FancyArrowPatch(a, b, connectionstyle="arc3,rad=%g" % rad, arrowstyle="-|>",
                            mutation_scale=6.0, lw=LW_ARC, color=self.tk.SLATEDEEP,
                            shrinkA=0.0, shrinkB=0.0, zorder=z)
        self.ax.add_patch(p)

    def check_overlaps(self, clearance=0.025):
        bad = []
        for i in range(len(self.rects)):
            for k in range(i + 1, len(self.rects)):
                a, b = self.rects[i], self.rects[k]
                if (a[1] < b[3] + clearance and b[1] < a[3] + clearance and
                        a[2] < b[4] + clearance and b[2] < a[4] + clearance):
                    bad.append((a[0], b[0]))
        if bad:
            raise SystemExit("overlapping elements: %r" % bad)
        inside = all(LM - 1e-6 <= r[1] and r[3] <= self.W - 0.02 and 0.02 <= r[2] and r[4] <= self.H - 0.02
                     for r in self.rects)
        if not inside:
            raise SystemExit("an element leaves the figure")


def short_joint(name):
    parts = name.split("_")
    if parts[0] in C.CHAINS:
        parts = parts[1:]
    up = {"mcp": "MCP", "pip": "PIP", "cmc": "CMC", "ip": "IP", "dip": "DIP"}
    return " ".join(up.get(p, p) for p in parts)


def range_text(j):
    if j.lo == -j.hi:
        return "\u00b1%g\u00b0" % j.hi
    return "%g\u2013%g\u00b0" % (j.lo, j.hi)


def address(j):
    return "0x%x/%d" % (0x40 + j.board, j.channel)


def signed(v, fmt="%+.4f"):
    return (fmt % v).replace("-", UNICODE_MINUS)


def main():
    tk = C.setup_style()
    C.import_repo()
    from cad import kinematics as K
    from cad import parameters as P

    links = list(K.LINK_PARENT)
    if len(links) != 30 or len(P.JOINTS) != 18:
        raise SystemExit("expected 30 links and 18 joints, found %d and %d" % (len(links), len(P.JOINTS)))
    n_tex = check_against_tex(P)
    pin_check = check_paper_pin(K, P)
    servo, passive = classify_links(K, P)
    J = P.JOINT_BY_NAME

    # ---- what each row shows, verified against LINK_PARENT ------------------------
    rows = {}
    for ch in ROWS:
        if ch == "thumb":
            main_ = ["thumb_rotor", "thumb_metacarpal", "thumb_proximal", "thumb_distal"]
            hang = {0: "thumb_pinion", 1: "thumb_coupler"}
        else:
            main_ = ["%s_%s" % (ch, n) for n in ("knuckle", "proximal", "intermediate", "distal")]
            hang = {1: "%s_coupler" % ch}
        rows[ch] = (main_, hang)
    root = ["base", "forearm", "ring", "hand"]
    shown = set(root)
    edges = [(root[i], root[i + 1]) for i in range(3)]
    for ch, (main_, hang) in rows.items():
        edges.append(("hand", main_[0]))
        edges += [(main_[i], main_[i + 1]) for i in range(3)]
        for c, l in hang.items():
            edges.append((K.LINK_PARENT[l] if l != "thumb_pinion" else "hand", l))
        shown |= set(main_) | set(hang.values())
    if shown != set(links):
        raise SystemExit("links not drawn: %r" % sorted(set(links) - shown))
    for p, l in edges:
        if K.LINK_PARENT[l] != p:
            raise SystemExit("drawn edge %s -> %s is not in LINK_PARENT" % (p, l))
    if len(edges) != 29:
        raise SystemExit("expected 29 edges, drew %d" % len(edges))

    node_label = {l: l.split("_", 1)[1] if "_" in l and l.split("_")[0] in C.CHAINS else l for l in links}
    node_label["ring"] = "wrist ring"   # the gimbal ring link, not the ring finger

    def badge_spec(link, chain):
        if link in servo:
            j = J[servo[link]["joint"]]
            return {"bold": j.code, "rest": short_joint(j.name), "l2": "%s \u00b7 %s" % (range_text(j), address(j)),
                    "glyph": "o" if j.servo == "MG90S" else "s", "joint": j, "chain": chain, "passive": False}
        if link.endswith("_distal"):
            thumb = link.startswith("thumb")
            ratio = P.THUMB_IP_RATIO if thumb else P.PIP_DIP_RATIO
            return {"bold": "IP" if thumb else "DIP",
                    "rest": "\u2248 %s \u00d7 %s" % (("%.3f" % ratio) if thumb else ("%.2f" % ratio),
                                                    "MCP" if thumb else "PIP"),
                    "l2": "4-bar, passive", "glyph": None, "joint": None, "chain": chain, "passive": True}
        return None

    # ---- measure -----------------------------------------------------------------
    W = tk.WIDE_WIDTH_IN
    BOTM = 0.05
    yn0_from_top = TOPM + ARC + BH + GBN + NH / 2
    H = yn0_from_top + 4 * RP + NH / 2 + GS + NH + BOTM
    H = float(np.ceil(H * 20.0) / 20.0)
    cv = Canvas(tk, W, H)
    pal = tk.TK_PALETTE

    def badge_w(spec):
        l1 = cv.width(spec["bold"], weight="bold") + 0.045 + cv.width(spec["rest"])
        return 2 * PADX + (GI if spec["glyph"] else 0.0) + max(l1, cv.width(spec["l2"]))

    def node_w(link):
        return cv.width(node_label[link]) + 2 * NPADX

    root_badges = {l: badge_spec(l, None) for l in root[1:]}
    root_w = max([badge_w(s) for s in root_badges.values()] + [node_w(l) for l in root])
    x_root = LM + root_w / 2.0
    x_bus = LM + root_w + 0.26
    SW = 0.075
    head_w = max(SW + 0.045 + cv.width(ch, FS_HEAD, "bold") for ch in ROWS)
    L0 = x_bus + 0.07 + head_w + 0.08
    specs = {ch: [badge_spec(l, ch) for l in rows[ch][0]] for ch in ROWS}
    cw = []
    for c in range(4):
        ws = []
        for ch in ROWS:
            main_, hang = rows[ch]
            ws += [badge_w(specs[ch][c]), node_w(main_[c])]
            if c in hang:
                ws.append(node_w(hang[c]))
        cw.append(max(ws))
    gap = (W - RM - L0 - sum(cw)) / 3.0
    if gap < 0.22:
        raise SystemExit("columns too tight (gap %.3f in)" % gap)
    xc = [L0 + cw[0] / 2.0]
    for c in range(1, 4):
        xc.append(xc[-1] + cw[c - 1] / 2.0 + gap + cw[c] / 2.0)

    yn = [H - yn0_from_top - r * RP for r in range(5)]
    ys = [y - NH / 2 - GS - NH / 2 for y in yn]

    # ---- primitives ----------------------------------------------------------------
    badge_rect = {}

    def draw_badge(spec, x_centre, y_bottom, key):
        w = badge_w(spec)
        x0, y1 = x_centre - w / 2.0, y_bottom + BH
        chain = spec["chain"]
        if spec["passive"]:
            fc, ec = "white", tk.SLATE
        elif chain is None:
            fc, ec = "#" + tk.TK_PLATE_TONES["neutral"][0], tk.SLATEDEEP
        else:
            fc, ec = C.chain_ramp(chain)[0], pal[C.CHAIN_HUE[chain]]
        cv.box(x0, y_bottom, w, BH, fc, ec, LW_BOX, dashed=spec["passive"])
        xt = x0 + PADX + (GI if spec["glyph"] else 0.0)
        b1 = y1 - PADT - CAPH
        if spec["glyph"]:
            cv.glyph(x0 + PADX + 0.028, b1 + CAPH / 2.0, spec["glyph"])
        cv.text(xt, b1, spec["bold"], weight="bold")
        cv.text(xt + cv.width(spec["bold"], weight="bold") + 0.045, b1, spec["rest"])
        cv.text(xt, b1 - LP, spec["l2"], color=tk.SLATEDEEP)
        cv.rects.append((key, x0, y_bottom, x0 + w, y1))
        badge_rect[key] = (x0, y_bottom, x0 + w, y1)
        return x0, x0 + w

    def draw_node(link, x_centre, y_centre):
        w = node_w(link)
        cv.box(x_centre - w / 2.0, y_centre - NH / 2.0, w, NH, "white", tk.SLATE, LW_NODE, rounding=0.03)
        cv.text(x_centre, y_centre - CAPH / 2.0, node_label[link], ha="center")
        cv.rects.append(("node " + link, x_centre - w / 2.0, y_centre - NH / 2.0,
                         x_centre + w / 2.0, y_centre + NH / 2.0))
        return x_centre - w / 2.0, x_centre + w / 2.0

    # ---- root column (base -> forearm -> wrist ring -> hand) ------------------------
    y_hand = 0.5 * (yn[1] + yn[2])
    level = NH / 2 + GBN + BH + GR + NH / 2
    yr = {"hand": y_hand, "ring": y_hand + level, "forearm": y_hand + 2 * level, "base": y_hand + 3 * level}
    for l in root:
        draw_node(l, x_root, yr[l])
    for parent, child in edges[:3]:
        cv.line([x_root, x_root], [yr[parent] - NH / 2, yr[child] + NH / 2])
        draw_badge(root_badges[child], x_root, yr[child] + NH / 2 + GBN, "badge " + child)
    hand_right = x_root + node_w("hand") / 2.0
    cv.line([hand_right, x_bus], [y_hand, y_hand])
    cv.line([x_bus, x_bus], [yn[-1], yn[0]])

    # ---- chain rows ----------------------------------------------------------------
    cross_src = {}
    for r, ch in enumerate(ROWS):
        main_, hang = rows[ch]
        y = yn[r]
        spans = [draw_node(l, xc[c], y) for c, l in enumerate(main_)]
        # header: swatch + chain name above the branch from the bus
        hx = x_bus + 0.07
        cv.box(hx, y + 0.045, SW, SW, pal[C.CHAIN_HUE[ch]], pal[C.CHAIN_HUE[ch]], 0.0, rounding=0.012)
        cv.text(hx + SW + 0.045, y + 0.045, ch, size=FS_HEAD, weight="bold", rect="head " + ch)
        # edges along the row
        cv.line([x_bus, spans[0][0]], [y, y])
        for c in range(3):
            cv.line([spans[c][1], spans[c + 1][0]], [y, y], dashed=main_[c + 1] in passive)
        # badges above their links
        for c, l in enumerate(main_):
            spec = specs[ch][c]
            yb = y + NH / 2 + GBN
            draw_badge(spec, xc[c], yb, "badge " + l)
            ec = tk.SLATE if spec["passive"] else pal[C.CHAIN_HUE[ch]]
            cv.line([xc[c], xc[c]], [y + NH / 2, yb], dashed=False, color=ec, lw=LW_BOX)
            if spec["joint"] is not None:
                cross_src[spec["joint"].name] = "badge " + l
        # hanging passive children
        for c, l in hang.items():
            xs0, xs1 = draw_node(l, xc[c], ys[r])
            if l == "thumb_pinion":
                cv.line([x_bus, xs0], [ys[r], ys[r]], dashed=True)
                lab = "gear %.1f \u00d7 %s" % (P.THUMB_GEAR_RATIO, J["thumb_cmc_rot"].code)
                cv.text(0.5 * (x_bus + xs0), ys[r] + 0.035, lab, ha="center", color=tk.SLATEDEEP,
                        rect="pinion label")
            else:
                cv.line([xc[c], xc[c]], [y - NH / 2, ys[r] + NH / 2], dashed=True)

    # ---- cross-coupling arcs (proximal joint -> distal joint) ---------------------
    arcs = []
    for j in P.JOINTS:
        if not j.cross_from:
            continue
        a = badge_rect[cross_src[j.cross_from]]
        b = badge_rect[cross_src[j.name]]
        pa, pb = (a[2] - 0.11, a[3] + 0.004), (b[0] + 0.11, b[3] + 0.004)
        rad = -0.36
        cv.arc(pa, pb, rad)
        dx = pb[0] - pa[0]
        apex = pa[1] + abs(rad) * dx / 2.0
        cv.text(0.5 * (pa[0] + pb[0]), apex + 0.028, signed(j.cross), ha="center",
                rect="cross " + j.code)
        arcs.append({"from": J[j.cross_from].code, "to": j.code, "printed": signed(j.cross)})

    # ---- key, in the free corner under the root column -------------------------------
    # (kind, glyph, lines); listed top to bottom, the last line sits on the bottom margin.
    # One text column; symbols are centred in the column to its left. The "note" entry
    # explains the slate second line of every servo badge.
    key = [("glyph", "o", ["MG90S servo joint"]),
           ("glyph", "s", ["MG996R servo joint"]),
           ("note", None, ["range \u00b7 PCA9685", "board/channel"]),
           ("dash", None, ["passive coupling"]),
           ("arc", None, ["tendon cross term", "(servo \u00b0 per joint \u00b0)"])]
    KEY_LP, KEY_GAP, IND = 0.125, 0.06, 0.17
    SYM = IND - 0.05
    n_lines = sum(len(k[2]) for k in key)
    yl = BOTM + 0.03 + (n_lines - 1) * KEY_LP + (len(key) - 1) * KEY_GAP
    key_right = 0.0
    xt = LM + IND
    for kind, g, lines in key:
        ym = yl + CAPH / 2.0
        if kind == "glyph":
            cv.glyph(LM + SYM / 2.0, ym, g)
        elif kind == "dash":
            cv.line([LM, LM + SYM], [ym, ym], dashed=True)
        elif kind == "arc":
            cv.arc((LM, yl + 0.004), (LM + SYM, yl + 0.004), -0.36)
        for i, s in enumerate(lines):
            colour = tk.SLATEDEEP if (i > 0 or kind == "note") else tk.INK
            cv.text(xt, yl, s, color=colour, rect="key " + s[:14])
            key_right = max(key_right, xt + cv.width(s))
            yl -= KEY_LP
        yl -= KEY_GAP
    if key_right > x_bus - 0.08 or BOTM + 0.03 + n_lines * KEY_LP + len(key) * KEY_GAP > y_hand - 0.25:
        raise SystemExit("key does not fit under the root column (right edge %.2f in, bus %.2f in)"
                         % (key_right, x_bus))

    cv.check_overlaps()
    C.assert_text_inside(cv.fig)
    paths = C.save(cv.fig, STEM)

    prov = {
        "figure_type": "schematic generated from repository code (no measured data)",
        "sources": [
            C.repo_source("cad/kinematics.py", note="LINK_PARENT, link_transforms, _couple"),
            C.repo_source("cad/parameters.py", note="JOINTS, CROSS_RATIOS, PIP_DIP_RATIO, THUMB_IP_RATIO, "
                                                     "THUMB_GEAR_RATIO"),
            C.repo_source("cad/kinematics.py", commit=C.PAPER_COMMIT, note="paper pin; checked equivalent"),
            C.repo_source("cad/parameters.py", commit=C.PAPER_COMMIT, note="paper pin; checked equivalent"),
            C.paper_source("sections/03_system_overview.tex",
                           "Table tab02_joints parsed and matched joint by joint before drawing"),
        ],
        "method": ("Tree from LINK_PARENT (30 links, 29 edges, each drawn once and checked against "
                   "LINK_PARENT). Each joint was nudged +1 deg from HOME through link_transforms; the link "
                   "whose rotation relative to its parent changed is the one it drives. Exactly 1 deg about "
                   "one body axis = servo joint (18 links, one per joint); any other ratio = passive "
                   "(5 distal links and 5 couplers via the closed four-bar of _couple, and the thumb pinion "
                   "at THUMB_GEAR_RATIO). Badge text from JOINTS; DIP/IP badges print the nominal "
                   "PIP_DIP_RATIO and THUMB_IP_RATIO (the four-bar tracks them, Fig. 10), hence the "
                   "approximately-equal sign."),
        "checks": {"links": len(links), "edges": len(edges), "servo_links": len(servo),
                   "passive_links": len(passive), "tab02_rows_matched": n_tex,
                   "unchanged_at_paper_pin": pin_check},
        "servo_links": {l: dict(rec, code=J[rec["joint"]].code) for l, rec in sorted(servo.items())},
        "passive_links": passive,
        "cross_terms": arcs,
        "display_names": {"ring": "wrist ring (link key 'ring')",
                          "chain links": "chain prefix omitted inside each chain row"},
        "numbers": [
            {"printed": "ranges, servo models, board/channel", "class": "repository constants",
             "anchor": "cad/parameters.py JOINTS = sections/03 Table tab02_joints"},
            {"printed": ", ".join(a["printed"] for a in arcs), "class": "repository constants",
             "anchor": "cad/parameters.py CROSS_RATIOS = tab02_joints cross column"},
            {"printed": "\u2248 0.70 x PIP, \u2248 0.875 x MCP", "class": "repository constants (nominal)",
             "anchor": "cad/parameters.py PIP_DIP_RATIO, THUMB_IP_RATIO"},
            {"printed": "gear 1.5 x J13", "class": "repository constant, confirmed by link_transforms",
             "anchor": "cad/parameters.py THUMB_GEAR_RATIO"},
        ],
        "layout": {"width_in": W, "height_in": H, "column_gap_in": round(gap, 3)},
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(p, C.PAPER_DIR) for p in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)
    print("ok", paths, "H=%.2f gap=%.3f" % (H, gap))


if __name__ == "__main__":
    main()
