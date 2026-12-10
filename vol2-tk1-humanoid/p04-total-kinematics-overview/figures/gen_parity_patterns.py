#!/usr/bin/env python3
"""Figure parity_patterns: how each custom robot keeps simulation and firmware on one code path.

(a) Shared code, two targets.
    tk1 (robot 744e8cc0). Every command passes SafeRobot -> RobotIO
    (``lowlevel/safety.py:681``; ``lowlevel/robot.py``, where only SafeRobot
    may call ``RobotIO.write``) and reaches one ``Hardware`` interface
    (``lowlevel/hardware.py``): ``lowlevel.real.RealHardware`` opens SocketCAN
    and serial ports and ``sim.world.SimRobot`` implements the same interface
    on MuJoCo, so a control loop runs the same code path in both.
    dog1 (27fecef). The firmware's kinematics, joint guard, gait and sensing
    sources are built for the host as a library (``sim/firmware_lib.py``
    through ``firmware/host/dog1_host.cpp``, ``-std=c++17`` with the firmware
    warning flags) that runs the 1 kHz MuJoCo trot of ``sim/dog1_sim.py``
    (``docs/decisions.md:1315``; README lines 26, 99 and 128), and for the
    Teensy 4.1 by PlatformIO (``firmware/platformio.ini``, ``build_src_flags``
    ``-Wall -Wextra -Wdouble-promotion -Werror``; flash size from the council
    R28 dog1 firmware reports, warning count from ``tests/test_firmware.py``).
    The 0.4417 m/s is the travel speed of the site's motion clip of that trot
    (totalkinematics.tech 65bfe3f ``public/dog1/motion.json``; the clip was
    made at dog1 55c53c0 with uniform travel removed). No sanitizer flag
    appears anywhere in dog1 at 27fecef or 3471847, and the repository has no
    CI workflow, hence the caveat under the dog1 sources.
(b) Differential-twin replay. hand1 (tkhand 764b939) and glove1 build
    ``firmware/src/controller.cpp`` on the host (``-std=c++17``) and replay
    scripts in lockstep against the Python twin ``app/sim.py``
    (``tests/firmware_replay.cpp``). hand1 numbers come from the council R10,
    R18, R21, R31 and R34 hand1 firmware-app reports; glove1 numbers from the
    R10, R19, R32 and R33 glove1 firmware-app reports (R33 at be72db4).
    No language standard is printed for the board builds: the repositories
    pin ``-std=c++17`` only for their host builds.

Every printed number comes from ``data/parity_patterns.json``.

Run from the paper folder:
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
    VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 python3 -B figures/gen_parity_patterns.py
"""
from __future__ import annotations

import math

from p04_common import (LW, P, PT, Canvas, FancyArrowPatch, Numbers, finish, line_box, plt,
                        rows_width, text_size_in)

STEM = "parity_patterns"
W = 4.6
EDGE = 0.02
F7, F8 = 7.0, 8.0
STEP = F7 * 1.25 * PT       # baseline pitch of stacked 7 pt lines
PAD_X, PAD_Y = 0.07, 0.05   # text inset inside a box
HEAD_GAP = 0.06             # panel letter to its name
HEAD_BELOW = 0.07           # panel head to the first row
ROW_GAP = 0.15              # between repository rows
PANEL_GAP = 0.22            # panel a to panel b
REPO_GAP = 0.10             # repository label to its left box
TRUNK = 0.16                # source box to the fork
TGT_GAP = 0.09              # between the two targets of a fork
CLR = 0.035                 # connector to the label above it
EV_CLR = 0.05               # replay connector to the evidence under it
LAB_DX = 0.07               # fork to its branch labels
LAB_ROOM = 0.10             # branch label to the arrowhead's box
NOTE_GAP = 0.05             # source box to the caveat under it
LINE = 0.8                  # connector and left-box edge width (pt)
HEAD_SPEC = "head_length=0.44,head_width=0.22"
HEAD_LEN = 0.44 * 10 * PT   # arrowhead length at mutation_scale 10 (in)
HEAD_A, HEAD_B = "shared code, two targets", "differential-twin replay"
REPLAY = "lockstep replay"


def content(N):
    """Rows of both panels; every number is a registry entry."""
    ink, sd = P["ink"], P["slatedeep"]
    b = "bold"
    panel_a = [
        dict(repo="tk1",
             src=[("SafeRobot → RobotIO", ink, b), ("Hardware interface", sd)],
             targets=[("SimRobot", [("MuJoCo physics", ink, b)]),
                      ("RealHardware", [("SocketCAN and serial ports", ink, b)])],
             note=None),
        dict(repo="dog1",
             src=[("firmware C++ sources", ink, b), ("kinematics · joint guard", sd),
                  ("gait · sensing", sd)],
             targets=[("host C++ library",
                       [(f"{N('dog1_fil_rate')} FIL MuJoCo", ink, b),
                        (f"{N('dog1_trot_avg')} over {N('dog1_trot_window')}", ink),
                        (f"{N('dog1_trot_ss')} site-clip speed", ink),
                        (f"{N('dog1_kp')} joint stiffness", ink)]),
                      ("PlatformIO",
                       [("Teensy 4.1 build", ink, b),
                        (f"{N('dog1_flash')} flash · {N('dog1_warnings')}", ink),
                        ("-Wall -Wextra", sd),
                        ("-Wdouble-promotion -Werror", sd)])],
             note=("no ASan/UBSan build", P["amberdeep"])),
    ]
    twin = [("Python twin", ink, b), ("app/sim.py", sd)]
    panel_b = [
        dict(repo="hand1",
             fw=[("RP2040 firmware", ink, b),
                 (f"{N('hand1_flash')} flash · {N('hand1_sram')} RAM", ink),
                 ("host build of controller.cpp", sd)],
             twin=twin,
             evidence=[f"{N('hand1_diff_lines')} replay lines ({N('hand1_diff_split')})",
                       f"{N('hand1_rollover')} wraparound fuzz",
                       f"{N('hand1_asan')} ASan/UBSan · {N('hand1_pytest')} pytest"]),
        dict(repo="glove1",
             fw=[("OpenRB-150 firmware", ink, b),
                 (f"{N('glove1_flash')} flash · {N('glove1_ram')} RAM", ink),
                 ("host build of controller.cpp", sd)],
             twin=twin,
             evidence=[f"{N('glove1_replies')} replies match",
                       f"{N('glove1_scripts')} at -O0 and -O2",
                       f"{N('glove1_quant')} quantization checks",
                       f"{N('glove1_mutants')} mutants killed · {N('glove1_pytest')} pytest"]),
    ]
    return panel_a, panel_b


def connector(cv, pts, color, group, ends):
    """A polyline with one filled head at its last point.

    The whole polyline is one stroke with mitred corners (no seam where a
    final arrow segment would meet it); the line stops half a head short of
    the tip so its butt end never shows beside the point, and a head-only
    arrow patch sits on the last few hundredths of an inch.
    """
    (xa, ya), (xb, yb) = pts[-2], pts[-1]
    seg = math.hypot(xb - xa, yb - ya)
    ux, uy = (xb - xa) / seg, (yb - ya) / seg
    line = list(pts[:-1]) + [(xb - ux * HEAD_LEN / 2, yb - uy * HEAD_LEN / 2)]
    xs, ys = zip(*line)
    cv.ax.plot(xs, ys, color=color, lw=LINE, ls="-", solid_joinstyle="miter",
               solid_capstyle="butt", zorder=3)
    tail = 0.05
    cv.ax.add_patch(FancyArrowPatch((xb - ux * tail, yb - uy * tail), (xb, yb),
                                    arrowstyle=f"-|>,{HEAD_SPEC}", mutation_scale=10,
                                    color=color, lw=LINE, ls="-", zorder=3, shrinkA=0,
                                    shrinkB=0, joinstyle="miter", capstyle="butt"))
    cv.edges.append({"pts": [tuple(map(float, p)) for p in pts], "group": group, "ends": ends})


def double_arrow(cv, p, q, color, group, ends):
    """A straight connector with a filled head at both ends."""
    cv.ax.add_patch(FancyArrowPatch(p, q, arrowstyle=f"<|-|>,{HEAD_SPEC}", mutation_scale=10,
                                    color=color, lw=LINE, ls="-", zorder=3, shrinkA=0,
                                    shrinkB=0, joinstyle="miter", capstyle="butt"))
    cv.edges.append({"pts": [tuple(map(float, p)), tuple(map(float, q))], "group": group,
                     "ends": ends})


def main() -> None:
    N = Numbers(STEM)
    panel_a, panel_b = content(N)
    ink, sl = P["ink"], P["slate"]

    # ---- measure --------------------------------------------------------
    scratch = Canvas(W, 2.0)
    mf = scratch.fig
    lh, ld = line_box(mf, F7)
    lh8, ld8 = line_box(mf, F8)
    repo_w = max(text_size_in(mf, r["repo"], F7, "bold")[0] for r in panel_a + panel_b)
    left_need = rows_width(mf, [row for r in panel_a for row in r["src"]] +
                           [row for r in panel_b for row in r["fw"]], F7)
    tgt_need = rows_width(mf, [row for r in panel_a for _lab, rows in r["targets"]
                               for row in rows], F7)
    lab_w = max(text_size_in(mf, lab, F7)[0] for r in panel_a for lab, _rows in r["targets"])
    note_w = max(text_size_in(mf, r["note"][0], F7)[0] for r in panel_a if r["note"])
    twin_need = rows_width(mf, [row for r in panel_b for row in r["twin"]], F7)
    ev_w = max(text_size_in(mf, e, F7)[0] for r in panel_b for e in r["evidence"])
    replay_w = text_size_in(mf, REPLAY, F7)[0]
    head_w = {k: text_size_in(mf, k, F8, "bold")[0] for k in "ab"}
    plt.close(mf)

    # ---- horizontal layout ----------------------------------------------
    x_left = EDGE + repo_w + REPO_GAP
    left_w = left_need + 2 * PAD_X
    x_left_r = x_left + left_w
    tgt_w = tgt_need + 2 * PAD_X
    x_tgt = W - EDGE - tgt_w
    x_fork = x_left_r + TRUNK
    if x_fork + LAB_DX + lab_w > x_tgt - LAB_ROOM:
        raise AssertionError("branch labels do not fit between the fork and the targets")
    if note_w > left_w:
        raise AssertionError("caveat wider than the source box")
    twin_w = twin_need + 2 * PAD_X
    x_twin = W - EDGE - twin_w
    if max(ev_w, replay_w) + 2 * 0.08 > x_twin - x_left_r:
        raise AssertionError("replay evidence does not fit between firmware and twin")
    x_mid = (x_left_r + x_twin) / 2
    x_ev = x_mid - ev_w / 2

    # ---- vertical layout, as depth below the top edge ---------------------
    def box_h(n: int) -> float:
        return lh + (n - 1) * STEP + 2 * PAD_Y

    # a connector label sits CLR above a title line's centre and so pokes
    # above the box that the connector enters
    poke = max(0.0, CLR + lh / 2 - PAD_Y)
    d = EDGE
    head_a = d + (lh8 - ld8)
    d += lh8 + HEAD_BELOW
    rows_a = []
    for k, r in enumerate(panel_a):
        d += ROW_GAP if k else 0.0
        h0, h1 = (box_h(len(rows)) for _lab, rows in r["targets"])
        t0 = d + poke
        t1 = t0 + h0 + TGT_GAP
        b0, b1 = t0 + PAD_Y + lh / 2, t1 + PAD_Y + lh / 2
        trunk = (b0 + b1) / 2
        hs = box_h(len(r["src"]))
        s_top = trunk - PAD_Y - lh / 2   # the trunk leaves the source box's title line
        if s_top < d - 1e-9:
            raise AssertionError(f"{r['repo']}: source box above its row")
        bottom = max(t1 + h1, s_top + hs)
        note_base = None
        if r["note"]:
            note_top = s_top + hs + NOTE_GAP
            note_base = note_top + (lh - ld)
            bottom = max(bottom, note_top + lh)
        rows_a.append(dict(r=r, tops=(t0, t1), branch=(b0, b1), trunk=trunk, s_top=s_top,
                           note_base=note_base))
        d = bottom
    d += PANEL_GAP
    head_b = d + (lh8 - ld8)
    d += lh8 + HEAD_BELOW
    rows_b = []
    for k, r in enumerate(panel_b):
        d += ROW_GAP if k else 0.0
        top = d + poke
        arrow = top + PAD_Y + lh / 2
        ev_top = arrow + EV_CLR
        n = len(r["evidence"])
        bottom = max(top + box_h(len(r["fw"])), top + box_h(len(r["twin"])),
                     ev_top + lh + (n - 1) * STEP)
        rows_b.append(dict(r=r, top=top, arrow=arrow, ev_base=ev_top + (lh - ld)))
        d = bottom
    H = math.ceil((d + EDGE) * 100 - 1e-9) / 100.0

    # ---- draw -----------------------------------------------------------
    cv = Canvas(W, H)
    fig = cv.fig

    def Y(depth: float) -> float:
        return H - depth

    def head(letter: str, name: str, depth: float) -> None:
        cv.text(EDGE, Y(depth), letter, size=F8, weight="bold")
        cv.text(EDGE + head_w[letter] + HEAD_GAP, Y(depth), name, size=F8)

    def boxed(name: str, x: float, top: float, w: float, rows, **kw) -> None:
        h = box_h(len(rows))
        cv.box(name, x, Y(top) - h, w, h, **kw)
        cv.lines(x + PAD_X, Y(top) - PAD_Y - (lh - ld), rows, size=F7, container=name)

    def repo_label(repo: str, box_top: float) -> None:
        # on the baseline of the left box's title line
        cv.text(EDGE, Y(box_top + PAD_Y + lh - ld), repo, size=F7, weight="bold")

    left_style = dict(fc=P["tint"], ec=P["cobalt"], lw=LINE)
    right_style = dict(fc=P["paper"], ec=P["slatedeep"], lw=LW["axis"])

    head("a", HEAD_A, head_a)
    for g in rows_a:
        r = g["r"]
        repo = r["repo"]
        src = f"src_{repo}"
        boxed(src, x_left, g["s_top"], left_w, r["src"], **left_style)
        repo_label(repo, g["s_top"])
        y_trunk = Y(g["trunk"])
        for k, ((lab, rows), top, br) in enumerate(zip(r["targets"], g["tops"], g["branch"])):
            tgt = f"tgt_{repo}_{k}"
            boxed(tgt, x_tgt, top, tgt_w, rows, **right_style)
            y_br = Y(br)
            start = [(x_left_r, y_trunk), (x_fork, y_trunk)] if k == 0 else [(x_fork, y_trunk)]
            connector(cv, start + [(x_fork, y_br), (x_tgt, y_br)], P["cobalt"],
                      group=f"fork_{repo}", ends=(src, tgt))
            cv.text(x_fork + LAB_DX, y_br + CLR + ld, lab, size=F7, color=sl)
        if g["note_base"] is not None:
            text, color = r["note"]
            cv.text(x_left, Y(g["note_base"]), text, size=F7, color=color)

    head("b", HEAD_B, head_b)
    for g in rows_b:
        r = g["r"]
        repo = r["repo"]
        fw, tw = f"fw_{repo}", f"twin_{repo}"
        boxed(fw, x_left, g["top"], left_w, r["fw"], **left_style)
        boxed(tw, x_twin, g["top"], twin_w, r["twin"], **right_style)
        repo_label(repo, g["top"])
        y_ar = Y(g["arrow"])
        double_arrow(cv, (x_left_r, y_ar), (x_twin, y_ar), P["cobalt"], group=f"pair_{repo}",
                     ends=(fw, tw))
        cv.text(x_mid, y_ar + CLR + ld, REPLAY, size=F7, color=sl, ha="center")
        cv.lines(x_ev, Y(g["ev_base"]), [(e, ink) for e in r["evidence"]], size=F7)

    finish(fig, STEM, N, canvas=cv)


if __name__ == "__main__":
    main()
