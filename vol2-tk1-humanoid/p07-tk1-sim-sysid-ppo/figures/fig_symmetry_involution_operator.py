"""Figure: exact left-right symmetry involution and mirror loss (fig_symmetry_involution_operator).

Code structure, not data: no trajectory, sensor or hardware value is drawn. Every index, sign and window is read
from the anchor's code at run time and checked before it is drawn:

(a) the 12 leg joints of spec.robot.LEG_JOINTS with their axes, and the mirror pairing i <-> i+6 with signs s_i from
    sim.train.symmetry.JOINT_PERMUTATION and JOINT_SIGN;
(b) the gait clock and swing windows of sim.train.env.clock and expected_swing, scanned on a 20 000-point phase
    grid: -c(phi) = c(phi + 1/2) to 1e-12 and the two windows swap exactly;
(c) the 47 x 47 observation mirror M_o, probed column by column from mirror_observation(e_k): a signed permutation
    with M_o^2 = I exactly, block by block S_cmd, S_gyro, S_grav, M_a, M_a, M_a and -I_2, in the order
    WalkEnv.observe concatenates the observation;
(d) the update path of sim.train.ppo: update_normalizers fits the actor normalizer on [o; M_o o] (checked on a small
    torch model, whose normalizer mean is mirror-invariant only with symmetry on) and leaves the 52-D critic input
    unmirrored; the loss compares mu(M_o o) with the detached M_a mu(o), weighted by train.py's --symmetry default.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import _diagram as D  # noqa: E402

STEM = "fig_symmetry_involution_operator"
HEIGHT = 4.70
RAW_OUT = C.RAW / "symmetry_involution_map.json"
GRID = 20000
BLOCKS = ("cmd", "gyro", "grav", "q", "dq", "a", "clock")


def argparse_defaults(source: str) -> dict:
    """Literal defaults of every parser.add_argument("--flag", default=...) call in a module's source."""
    import ast

    out = {}
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        if node.func.attr != "add_argument" or not node.args or not isinstance(node.args[0], ast.Constant):
            continue
        for keyword in node.keywords:
            if keyword.arg == "default":
                try:
                    out[node.args[0].value] = ast.literal_eval(keyword.value)
                except ValueError:
                    pass
    return out


def compute() -> dict:
    import numpy as np

    robot = C.anchor_import("spec.robot")
    sym = C.anchor_import("sim.train.symmetry")
    control = C.anchor_import("lowlevel.control")
    env = C.anchor_import("sim.train.env")
    ppo = C.anchor_import("sim.train.ppo")

    # (a) joints, axes, pairing and signs
    legs = robot.LEG_JOINTS
    n = len(legs)
    half = n // 2
    names = [j.name for j in legs]
    letter = {tuple(robot.X): "X", tuple(robot.Y): "Y", tuple(robot.Z): "Z"}
    axes = [letter[tuple(j.axis)] for j in legs]
    perm = [int(i) for i in sym.JOINT_PERMUTATION]
    sign = [int(s) for s in sym.JOINT_SIGN]
    assert n == 12 and sym.N == n
    assert all(m.startswith("left_") for m in names[:half]) and all(m.startswith("right_") for m in names[half:])
    assert perm == [*range(half, n), *range(half)]  # i <-> i + 6: disjoint transpositions
    for i in range(n):
        partner = names[i].replace("left_", "R_").replace("right_", "left_").replace("R_", "right_")
        assert names[perm[i]] == partner
        assert (sign[i] > 0) == (axes[i] == "Y") and sign[i] == sign[perm[i]]
    assert sign[:half] == [-1, -1, 1, 1, 1, -1]  # the s the manuscript states

    # (c) the observation mirror, probed column by column
    size = control.OBSERVATION_SIZE
    widths = {"cmd": 3, "gyro": 3, "grav": 3, "q": n, "dq": n, "a": n, "clock": 2}
    sizes = [widths[b] for b in BLOCKS]
    assert sum(sizes) == size == 47
    env_source = C.anchor_bytes("sim/train/env.py").decode("utf-8")
    assert "[self.command, gyro, gravity, q, dq, self.last_action, clock(self.phase)]" in env_source
    assert "[policy, velocity, (self.contact_time > 0).astype(np.float32)]" in env_source
    m_o = np.stack([sym.mirror_observation(np.eye(size)[k]) for k in range(size)], axis=1)
    m_a = np.stack([sym.mirror_action(np.eye(n)[k]) for k in range(n)], axis=1)
    for m in (m_o, m_a):
        assert set(np.unique(m).tolist()) <= {-1.0, 0.0, 1.0}
        assert (np.count_nonzero(m, axis=0) == 1).all() and (np.count_nonzero(m, axis=1) == 1).all()
        assert np.array_equal(m @ m, np.eye(len(m)))  # an involution, exactly
    src = [int(k) for k in np.argmax(np.abs(m_o), axis=1)]  # entry d of M_o o is sgn[d] * o[src[d]]
    sgn = [int(m_o[k, src[k]]) for k in range(size)]
    starts = [int(s) for s in np.cumsum([0, *sizes[:-1]])]
    fixed = {"cmd": sym.COMMAND_SIGN, "gyro": sym.GYRO_SIGN, "grav": sym.GRAVITY_SIGN, "clock": -np.ones(2)}
    for block, start, width in zip(BLOCKS, starts, sizes):
        span = slice(start, start + width)
        local = [s - start for s in src[span]]
        if block in fixed:
            assert local == list(range(width)) and sgn[span] == [int(v) for v in fixed[block]], block
        else:
            assert local == perm and sgn[span] == sign, block
            assert np.array_equal(m_o[span, span], m_a)
    assert sym.COMMAND_SIGN.tolist() == [1, -1, -1] and sym.GYRO_SIGN.tolist() == [-1, 1, -1]
    assert sym.GRAVITY_SIGN.tolist() == [1, -1, 1]

    # (b) the clock and the swing windows
    phase = (np.arange(GRID) + 0.5) / GRID
    shifted = (phase + 0.5) % 1.0
    assert float(np.max(np.abs(-env.clock(phase) - env.clock(shifted)))) < 1e-12
    swing = env.expected_swing(phase)
    assert np.array_equal(env.expected_swing(shifted), swing[:, ::-1])  # the half-stride shift swaps the feet
    windows = []
    for foot in range(2):
        on = swing[:, foot].astype(int)
        edges = np.flatnonzero(np.diff(on))
        assert len(edges) == 2 and on[0] == 0 and on[-1] == 0
        windows.append(tuple(round(float(phase[i] + phase[i + 1]) / 2.0, 4) for i in edges))
    assert windows == [(0.05, 0.45), (0.55, 0.95)]

    # (d) the update path
    assert env.PRIVILEGED_SIZE == size + 3 + 2 == 52
    weight = float(argparse_defaults(C.anchor_bytes("sim/train/train.py").decode("utf-8"))["--symmetry"])
    assert weight == 1.0 and ppo.Config().symmetry == 0.0 and ppo.MAX_SYMMETRY == 1.0e6
    ppo_source = C.anchor_bytes("sim/train/ppo.py").decode("utf-8")
    for needle in (
        "observation = torch.cat([observation, mirrored])",
        "model.actor_norm.update(observation)",
        "model.critic_norm.update(privileged.reshape(-1, privileged.shape[-1]))",
        "expected = torch.from_numpy(mirror_action(distribution.mean.detach().numpy())).float()",
        "symmetry_loss = ((self.model.mean(mirrored) - expected) ** 2).mean()",
        "loss = loss + c.symmetry * symmetry_loss",
        "return self.actor(self.actor_norm(observation))",
    ):
        assert needle in ppo_source, needle

    import torch

    torch.set_num_threads(1)
    torch.manual_seed(0)
    rng = np.random.default_rng(20261209)
    obs = rng.normal(size=(512, size)) * rng.uniform(0.2, 3.0, size) + rng.normal(size=size)
    priv = rng.normal(size=(512, env.PRIVILEGED_SIZE)) + 0.5
    asym = {}
    for symmetric in (True, False):
        model = ppo.ActorCritic(size, env.PRIVILEGED_SIZE, n, ppo.Config().initial_std)
        linear = [(m.in_features, m.out_features) for m in model.actor if isinstance(m, torch.nn.Linear)]
        critic = [(m.in_features, m.out_features) for m in model.critic if isinstance(m, torch.nn.Linear)]
        assert linear[0][0] == size and linear[-1][1] == n and critic[0][0] == 52 and critic[-1][1] == 1
        ppo.update_normalizers(model, torch.from_numpy(obs).float(), torch.from_numpy(priv).float(), symmetric)
        mean = model.actor_norm.mean.numpy().astype(np.float64)
        var = model.actor_norm.var.numpy().astype(np.float64)
        asym[symmetric] = (float(np.max(np.abs(sym.mirror_observation(mean) - mean))),
                           float(np.max(np.abs(np.abs(m_o) @ var - var))))
        critic_mean = model.critic_norm.mean.numpy().astype(np.float64)
        assert float(np.max(np.abs(critic_mean - priv.astype(np.float32).mean(0)))) < 1e-4  # never mirrored
    assert asym[True][0] < 1e-5 and asym[True][1] < 1e-4 and asym[False][0] > 0.1

    return {
        "names": names, "axes": axes, "perm": perm, "sign": sign, "size": size, "sizes": sizes, "starts": starts,
        "src": src, "sgn": sgn, "windows": windows, "privileged": int(env.PRIVILEGED_SIZE), "weight": weight,
        "half": half,
    }


def joint_label(name: str) -> str:
    return name.split("_", 1)[1].replace("_", " ")


def draw(d: dict):
    import numpy as np
    from matplotlib.patches import Circle

    tk = C.tk()
    P = C.palette()
    subject, neutral = C.tones("subject"), C.tones("neutral")
    fig = D.figure(C.TEXT, HEIGHT)

    def style(s: int):
        """(fill, edge, text) of a +1 or a -1 entry: +1 keeps cobalt, -1 is neutral grey."""
        return (subject[0], "cobalt", "cobalt") if s > 0 else (neutral[1], "slatedeep", "ink")

    def signed(s: int) -> str:
        return ("+" if s > 0 else "\u2212") + "1"

    # (a) the leg ladder mirrored through the XZ plane ------------------------------------------------------------
    ax = D.inch_axes(fig, 0.0, 3.05, 2.85, 1.50)
    xl, xr, xm, rad = 0.95, 1.90, 1.425, 0.058
    rows = [1.17 - 0.18 * i for i in range(d["half"])]
    pelvis, foot = 1.30, 0.17
    D.line(ax, [(xm, 0.13), (xm, 1.36)], ls=D.DASHED, color="slate", lw=0.6, zorder=1)
    D.text(ax, xl, 1.43, "left leg")
    D.text(ax, xm, 1.43, "XZ plane", color="slatedeep")
    D.text(ax, xr, 1.43, "right leg")
    D.line(ax, [(xl, pelvis), (xr, pelvis)], color="slatedeep", lw=1.6, zorder=2)
    for x in (xl, xr):
        D.line(ax, [(x, pelvis), (x, foot)], color="slatedeep", lw=0.9, zorder=2)
        D.line(ax, [(x - 0.13, foot), (x + 0.13, foot)], color="slatedeep", lw=1.6, zorder=2)
    for i, y in enumerate(rows):
        j = d["perm"][i]
        fill, edge, ink = style(d["sign"][i])
        D.line(ax, [(xl + rad, y), (xr - rad, y)], ls=D.DOTTED, color="slate", lw=0.5, zorder=1)
        for x, k in ((xl, i), (xr, j)):
            ax.add_patch(Circle((x, y), rad, facecolor=fill, edgecolor=P[edge], lw=0.6, zorder=4, clip_on=False))
            D.text(ax, x, y, d["axes"][k], color=ink, zorder=5)
        D.chip(ax, xm, y, signed(d["sign"][i]), fill=fill, color=ink, edge=edge, w=0.25, h=0.135)
        D.text(ax, xl - rad - 0.06, y, f"{joint_label(d['names'][i])}  {i}", ha="right")
        D.text(ax, xr + rad + 0.06, y, f"{j}  {joint_label(d['names'][j])}", ha="left")
    D.text(ax, xm, 0.04, r"chip $s_i$ = +1 if axis is Y (pitch), else " + "\u22121  \u00b7  spec/robot.py",
           color="slate")

    # (b) the gait clock: negation is a half-stride shift ---------------------------------------------------------
    ax = D.inch_axes(fig, 2.95, 3.05, 1.65, 1.50)
    cx, cy, R = 0.83, 0.70, 0.46

    def at(phi: float, r: float = R):
        return cx + r * np.sin(2.0 * np.pi * phi), cy + r * np.cos(2.0 * np.pi * phi)

    ring = np.linspace(0.0, 1.0, 721)
    ax.plot(*at(ring), color=P["slate"], lw=0.5, ls="-", zorder=1, clip_on=False)
    for (a, b), name in zip(d["windows"], ("cobalt", "green")):
        arc = np.linspace(a, b, 241)
        ax.plot(*at(arc), color=P[name], lw=2.0, ls=tk.linestyle_for(name), solid_capstyle="butt",
                dash_capstyle="butt", zorder=2, clip_on=False)
    for phi in (0.0, *d["windows"][0], *d["windows"][1]):
        D.line(ax, [at(phi, R - 0.035), at(phi, R + 0.035)], color="slatedeep", lw=0.6, zorder=3)
        x, y = at(phi, R + 0.10)
        side = "center" if phi == 0.0 else ("left" if np.sin(2.0 * np.pi * phi) > 0 else "right")
        D.text(ax, float(x), float(y), "0" if phi == 0.0 else f"{phi:.2f}", ha=side, color="slatedeep")
    phi = 0.2
    p, q = at(phi), at(phi + 0.5)
    D.line(ax, [p, q], color="slatedeep", lw=0.6, zorder=3)
    ax.plot([p[0]], [p[1]], ls="none", marker="o", ms=3.4, color=P["ink"], zorder=5, clip_on=False)
    ax.plot([q[0]], [q[1]], ls="none", marker="o", ms=3.4, mfc=P["paper"], mec=P["ink"], mew=0.8, zorder=5,
            clip_on=False)
    D.text(ax, *map(float, at(phi, R + 0.10)), r"$\phi$", ha="left")
    D.text(ax, *map(float, at(phi + 0.5, R + 0.10)), r"$\phi + \frac{1}{2}$", ha="right")
    D.text(ax, cx + 0.20, cy - 0.13, "left\nswing", linespacing=1.1)
    D.text(ax, cx - 0.20, cy + 0.13, "right\nswing", linespacing=1.1)
    D.text(ax, cx, 1.42, r"$-c(\phi) = c(\phi + \frac{1}{2})$")
    D.text(ax, cx, 0.05, "sim/train/env.py, code", color="slate")

    # (c) the 47-D observation and its mirror image ----------------------------------------------------------------
    ax = D.inch_axes(fig, 0.0, 1.62, C.TEXT, 1.22)
    x0, cw, gap = 0.58, 0.078, 0.032
    top, bottom, ch = 0.82, 0.36, 0.13
    left = []
    x = x0
    for width in d["sizes"]:
        left.extend(x + k * cw for k in range(width))
        x += width * cw + gap
    centre = [v + cw / 2.0 for v in left]
    for k in range(d["size"]):
        D.line(ax, [(centre[d["src"][k]], top), (centre[k], bottom + ch)], color="slatedeep", lw=0.4, zorder=1)
    for k in range(d["size"]):
        D.box(ax, left[k], top, cw, ch, fill=neutral[0], edge="slatedeep", lw=0.4)
        s = d["sgn"][k]
        fill = subject[0] if s > 0 else neutral[2]
        D.box(ax, left[k], bottom, cw, ch, "+" if s > 0 else "\u2212", fill=fill, edge="slatedeep", lw=0.4,
              color="cobalt" if s > 0 else "ink")
    D.text(ax, x0 - 0.08, top + ch / 2.0, r"$o$", ha="right")
    D.text(ax, x0 - 0.08, bottom + ch / 2.0, r"$M_o\,o$", ha="right")
    title = {"cmd": "cmd", "gyro": "gyro", "grav": "grav", "q": r"position $q$", "dq": r"velocity $\dot{q}$",
             "a": r"last action $a$", "clock": "clock"}
    operator = {"cmd": r"$S_{\mathrm{cmd}}$", "gyro": r"$S_{\mathrm{gyro}}$", "grav": r"$S_{\mathrm{grav}}$",
                "clock": r"$-I_2$"}
    joint_op = r"$M_a$: $i$ " + "\u2194" + r" $i{+}" + str(d["half"]) + r"$, " + "\u00d7" + r" $s_i$"
    for block, start, width in zip(BLOCKS, d["starts"], d["sizes"]):
        mid = (left[start] + left[start + width - 1] + cw) / 2.0
        D.text(ax, mid, top + ch + 0.04, f"{start}\u2013{start + width - 1}", va="bottom", color="slate")
        D.text(ax, mid, top + ch + 0.17, title[block], va="bottom")
        D.text(ax, mid, bottom - 0.05, operator.get(block, joint_op), va="top",
               color="slatedeep")
    D.text(ax, C.TEXT / 2.0, 0.02, "columns probed from mirror_observation(" + r"$e_k$" +
           "): one signed permutation, " + r"$M_o^2 = I$" + " exactly", va="bottom", color="slate")

    # (d) the update path ---------------------------------------------------------------------------------------
    ax = D.inch_axes(fig, 0.0, 0.02, C.TEXT, 1.43)
    r1, r2, r3, bh = 1.06, 0.64, 0.19, 0.22
    lo, hi = r2 - bh / 2.0, r1 + bh / 2.0
    mid = (r1 + r2) / 2.0
    D.box(ax, 0.04, r1 - bh / 2.0, 0.46, bh, r"$o$  (" + str(d["size"]) + ")", fill=neutral[0])
    D.box(ax, 0.56, r2 - bh / 2.0, 0.30, bh, r"$M_o$", fill=subject[0], edge="cobalt", color="cobalt")
    D.arrow(ax, [(0.27, r1 - bh / 2.0), (0.27, r2), (0.56, r2)])
    D.arrow(ax, [(0.50, r1), (1.00, r1)])
    D.arrow(ax, [(0.86, r2), (1.00, r2)])
    D.box(ax, 1.00, lo, 0.80, hi - lo, fill=neutral[0])
    D.text(ax, 1.40, mid + 0.07, "actor norm")
    D.text(ax, 1.40, mid - 0.07, r"fits $[o;\, M_o o]$", color="slatedeep")
    for r in (r1, r2):
        D.arrow(ax, [(1.80, r), (1.96, r)])
    D.box(ax, 1.96, lo, 0.56, hi - lo, fill=subject[0], edge="cobalt")
    D.text(ax, 2.24, mid + 0.07, r"actor $\mu_\theta$")
    D.text(ax, 2.24, mid - 0.07, r"shared $\theta$", color="slatedeep")
    D.arrow(ax, [(2.52, r1), (2.86, r1)])
    D.text(ax, 2.69, r1 + 0.03, r"$\mu_\theta(o)$", va="bottom")
    D.box(ax, 2.86, r1 - bh / 2.0, 0.28, bh, r"$M_a$", fill=subject[0], edge="cobalt", color="cobalt")
    D.arrow(ax, [(3.14, r1), (3.28, r1)])
    D.box(ax, 3.28, r1 - bh / 2.0, 0.42, bh, "sg[\u00b7]", fill=neutral[1])
    D.text(ax, 3.76, r1, "stop-gradient", ha="left", color="slatedeep")
    D.arrow(ax, [(3.49, r1 - bh / 2.0), (3.49, r2 + bh / 2.0)], ls=D.DASHED)
    D.arrow(ax, [(2.52, r2), (3.28, r2)])
    D.text(ax, 2.90, r2 + 0.03, r"$\mu_\theta(M_o o)$", va="bottom")
    D.box(ax, 3.28, r2 - bh / 2.0, 0.42, bh, "MSE", fill=neutral[0])
    D.arrow(ax, [(3.70, r2), (3.86, r2)])
    D.text(ax, 3.90, r2, r"$L_{\mathrm{sym}}$" + f" \u00d7 {d['weight']:.1f}", ha="left")
    D.box(ax, 0.04, r3 - bh / 2.0, 0.82, bh, r"$o_{\mathrm{priv}}$  (" + str(d["privileged"]) + ")",
          fill=neutral[0], color="slatedeep")
    D.arrow(ax, [(0.86, r3), (1.00, r3)], color="slate")
    D.box(ax, 1.00, r3 - bh / 2.0, 0.80, bh, "critic norm", fill=neutral[0], color="slatedeep")
    D.arrow(ax, [(1.80, r3), (1.96, r3)], color="slate")
    D.box(ax, 1.96, r3 - bh / 2.0, 0.56, bh, r"critic $V$", fill=neutral[0], color="slatedeep")
    D.text(ax, 2.62, r3 + 0.04, "not mirrored", ha="left", va="bottom")
    D.text(ax, 2.62, r3 - 0.02, f"{d['privileged']} = {d['size']} + 3 base velocity + 2 contacts", ha="left",
           va="top", color="slatedeep")
    D.text(ax, C.TEXT - 0.02, 1.40, "sim/train/ppo.py; weight: train.py --symmetry default (code)", ha="right",
           va="top", color="slate")

    for left_in, top_in, letter in ((0.012, 4.555, "a"), (2.95, 4.555, "b"), (0.012, 2.86, "c"), (0.012, 1.47, "d")):
        D.panel_letter(fig, left_in, top_in, letter)
    D.report_layout(fig, STEM)
    return fig


def main() -> list[Path]:
    C.tk()
    data = compute()
    C.write_json(RAW_OUT, data)
    C.assert_all_from_anchor()
    return C.save(draw(data), STEM)


if __name__ == "__main__":
    for path in main():
        print(C.paper_rel(path))
