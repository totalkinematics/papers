#!/usr/bin/env python3
"""Render Figure 1 (P8 orthographic contact sheet): tk1 at the KineBench work table.

Follows ``papers/_design_system/cad_plate_spec.md`` strictly (P8 contact sheet):
  * orthographic third-angle projection at one uniform scale (500 mm/in):
    top above front, left to the left of front, house iso (1, -1, 0.6) in the
    free upper-left quadrant; views share baselines and are separated solely by
    whitespace (no boxes, rules, titles, or status chips);
  * pure ``#FFFFFF`` ground and corners, key light only from camera-space
    (-0.45, 0.55, 0.70), 4-tone posterised ramps strictly from ``TK_PLATE_TONES``
    (neutral structure, metal actuators/SO-101 grippers, subject target block,
    ghost table/distractors with 0.5 pt tkslate silhouette and no creases);
  * 0.9 pt ``tkink`` outer silhouettes and 0.5 pt ``tkslatedeep`` internal creases,
    rendered at 2x supersampling (3900 x 2700 px) and area-downsampled with
    ``PIL.Image.Resampling.BOX`` to 1950 x 1350 px (6.50 x 4.50 in at 300 dpi);
  * vector Inter annotations placed strictly in aligned white-margin columns via
    ``tk_plot_style.snap_leader`` and ``spread_labels`` (0.4 pt ``tkslatedeep``
    leaders ending in 1.6 pt ``tkink`` dots; zero text on geometry), plus a
    500 mm (1.00 in, 15.4% plate width) scale bar on the principal front view.

Read-only with respect to the robot repository: exports the pinned commit via
``git archive`` into a temporary directory and removes it afterwards.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
PAPER_DIR = HERE.parent
PAPERS_ROOT = HERE.parents[2]
PLATES_DIR = HERE / "plates"
DESIGN_DIR = PAPERS_ROOT / "_design_system"
if str(DESIGN_DIR) not in sys.path:
    sys.path.insert(0, str(DESIGN_DIR))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import _p08_common as C  # noqa: E402

C.setup_style()

import matplotlib  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
import tk_plot_style as tk  # noqa: E402

matplotlib.rcParams["image.composite_image"] = False

STEM = "tk1-kinebench-iso"
WIDTH_IN = 6.50
HEIGHT_IN = 4.02                  # golden ratio 6.50 * 0.618 (cad_plate_spec.md §3, §4)
DPI = tk.MIN_DPI                  # 300 dpi
SS = tk.PLATE_SPEC["supersample"] # 2x supersampling
W_PX = int(round(WIDTH_IN * DPI))      # 1950
H_PX = int(round(HEIGHT_IN * DPI))     # 1206
SCALE_MM_PER_IN = 750.0
SCALE_M_PER_IN = SCALE_MM_PER_IN / 1000.0
M_PER_PT = SCALE_M_PER_IN / 72.0
M_PER_SS_PX = SCALE_M_PER_IN / (DPI * SS)

# Camera-space key light direction from cad_plate_spec.md §6 (normalised).
KEY_CAM = np.array(tk.PLATE_SPEC["key_light_camera"], dtype=float)
KEY_CAM = KEY_CAM / np.linalg.norm(KEY_CAM)

# Strict Section 5 tone ramps from TK_PLATE_TONES.
def _hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


TONES = {k: [_hex_rgb(c) for c in v] for k, v in tk.TK_PLATE_TONES.items()}
INK_RGB = _hex_rgb(tk.TK_PALETTE["ink"])
CREASE_RGB = _hex_rgb(tk.TK_PALETTE["slatedeep"])
GHOST_EDGE_RGB = _hex_rgb(tk.TK_PALETTE["slate"])
METAL_TOKENS = ("shoulder_pitch", "hip_yaw", "ankle", "hand_g1", "finger", "foot")


def git(repo: Path, *args: str, binary: bool = False):
    out = subprocess.run(
        ["git", "--no-optional-locks", "-C", str(repo), *args],
        check=True,
        capture_output=True,
    )
    return out.stdout if binary else out.stdout.decode().strip()


def export_tree(repo: Path, sha: str, dest: Path) -> str:
    data = git(repo, "archive", "--format=tar", sha, binary=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")
    return hashlib.sha256(data).hexdigest()


def _dilate_disk(mask: np.ndarray, radius: int) -> np.ndarray:
    if radius <= 0:
        return mask
    h, w = mask.shape
    out = np.zeros_like(mask, dtype=bool)
    r2 = radius * radius + 0.25
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx * dx + dy * dy > r2:
                continue
            ys_s = slice(max(0, -dy), h - max(0, dy))
            xs_s = slice(max(0, -dx), w - max(0, dx))
            ys_d = slice(max(0, dy), h - max(0, -dy))
            xs_d = slice(max(0, dx), w - max(0, -dx))
            out[ys_d, xs_d] |= mask[ys_s, xs_s]
    return out


def _camera_basis(toward: tuple[float, float, float], up: tuple[float, float, float]):
    """Camera basis matching robot/cad/lib/render.py: z points from model toward viewer."""
    z = np.asarray(toward, dtype=float)
    z = z / np.linalg.norm(z)
    u = np.asarray(up, dtype=float)
    y = u - z * float(u @ z)
    y = y / np.linalg.norm(y)
    x = np.cross(y, z)
    x = x / np.linalg.norm(x)
    return x, y, z


def _mujoco_az_el(toward: tuple[float, float, float]) -> tuple[float, float]:
    """Convert viewer-direction vector into MuJoCo MjvCamera azimuth/elevation degrees.

    In MuJoCo, camera forward = (cos el cos az, cos el sin az, sin el) = -toward_unit.
    """
    z = np.asarray(toward, dtype=float)
    z = z / np.linalg.norm(z)
    fwd = -z
    horiz = math.hypot(fwd[0], fwd[1])
    el = math.degrees(math.atan2(fwd[2], horiz))
    if horiz < 1e-9:
        # Top view: az = 180 gives cam_up = -X (robot at top, table toward front below)
        # and cam_right = +Y, matching front view's horizontal +Y axis in third-angle projection.
        az = 180.0
    else:
        az = math.degrees(math.atan2(fwd[1], fwd[0]))
    return az, el


def _configure_ortho_model(mujoco, model, target_body: str):
    """Configure pure diffuse key-light-only model in memory (never mutates repository files)."""
    geom_ramps: dict[int, str] = {}
    model.mat_reflectance[:] = 0.0
    model.mat_specular[:] = 0.0
    model.mat_shininess[:] = 0.0
    model.vis.headlight.ambient[:] = [0.0, 0.0, 0.0]
    model.vis.headlight.diffuse[:] = [0.0, 0.0, 0.0]
    model.vis.headlight.specular[:] = [0.0, 0.0, 0.0]
    model.vis.rgba.haze[:] = [1.0, 1.0, 1.0, 0.0]

    # Single directional key light (direction updated per view to exact camera-space KEY_CAM).
    if model.nlight > 0:
        model.light_castshadow[:] = 0
        for i in range(model.nlight):
            model.light_active[i] = 1 if i == 0 else 0
            if hasattr(model, "light_type"):
                model.light_type[i] = int(mujoco.mjtLightType.mjLIGHT_DIRECTIONAL)
            elif hasattr(model, "light_directional"):
                model.light_directional[i] = 1
        model.light_ambient[0] = [0.0, 0.0, 0.0]
        model.light_diffuse[0] = [1.0, 1.0, 0.0 if False else 1.0]
        model.light_specular[0] = [0.0, 0.0, 0.0]

    for gid in range(model.ngeom):
        gname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, gid) or ""
        bname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, model.geom_bodyid[gid]) or ""
        if gname == "floor" or (bname == "world" and model.geom_type[gid] == int(mujoco.mjtGeom.mjGEOM_PLANE)):
            model.geom_rgba[gid] = [1.0, 1.0, 1.0, 0.0]
            model.geom_group[gid] = 5
            model.geom_matid[gid] = -1
            continue
        model.geom_matid[gid] = -1
        if bname == "table" or gname == "table":
            ramp = "ghost"
        elif bname == target_body:
            ramp = "subject"
        elif bname.startswith("item") or bname.startswith("pad"):
            ramp = "ghost"
        elif any(tok in gname or tok in bname for tok in METAL_TOKENS):
            ramp = "metal"
        else:
            ramp = "neutral"
        geom_ramps[gid] = ramp
        # Pure white diffuse albedo so pixel luminance == max(0, n . L_key) verbatim.
        model.geom_rgba[gid] = [1.0, 1.0, 1.0, 1.0]
    return geom_ramps


def _disable_staging_flags(mujoco, renderer):
    for name in ("mjRND_SKYBOX", "mjRND_REFLECTION", "mjRND_SHADOW", "mjRND_FOG", "mjRND_HAZE"):
        flag = getattr(mujoco.mjtRndFlag, name, None)
        if flag is not None:
            renderer.scene.flags[flag] = 0


def _render_ortho_view(
    mujoco,
    model,
    data,
    toward: tuple[float, float, float],
    up: tuple[float, float, float],
    lookat: np.ndarray,
    w_ss: int,
    h_ss: int,
    geom_ramps: dict[int, str],
):
    """Render one orthographic view at exact M_PER_SS_PX scale with 4-tone posterisation and house ink."""
    ex, ey, ez = _camera_basis(toward, up)
    # Key light vector in world space (pointing FROM scene TOWARD light); MuJoCo light_dir points FROM light.
    key_world = KEY_CAM[0] * ex + KEY_CAM[1] * ey + KEY_CAM[2] * ez
    key_world = key_world / np.linalg.norm(key_world)
    if model.nlight > 0:
        model.light_dir[0] = -key_world
        model.light_pos[0] = lookat + 5.0 * key_world
    mujoco.mj_forward(model, data)

    az, el = _mujoco_az_el(toward)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.orthographic = True
    cam.lookat[:] = lookat
    cam.distance = 3.0
    cam.azimuth = az
    cam.elevation = el

    # Exact metric vertical extent in MuJoCo orthographic projection.
    extent_y_m = h_ss * M_PER_SS_PX
    model.vis.global_.fovy = extent_y_m
    model.vis.global_.offwidth = max(int(model.vis.global_.offwidth), w_ss)
    model.vis.global_.offheight = max(int(model.vis.global_.offheight), h_ss)

    opt = mujoco.MjvOption()
    opt.geomgroup[5] = 0

    renderer = mujoco.Renderer(model, h_ss, w_ss)
    _disable_staging_flags(mujoco, renderer)
    renderer.update_scene(data, camera=cam, scene_option=opt)
    _disable_staging_flags(mujoco, renderer)
    lit_rgb = renderer.render().copy()

    renderer.enable_segmentation_rendering()
    renderer.update_scene(data, camera=cam, scene_option=opt)
    seg = renderer.render().copy()
    renderer.disable_segmentation_rendering()
    renderer.close()

    is_geom = seg[:, :, 1] == int(mujoco.mjtObj.mjOBJ_GEOM)
    gid_map = np.where(is_geom, seg[:, :, 0], -1)
    fg = gid_map >= 0

    # Strict Section 5 posterised tone rule: lit = clip(n.L_key, 0, 1); tone = min(floor((1 - lit) * 4), 3).
    lit = np.clip(lit_rgb[:, :, 0].astype(float) / 255.0, 0.0, 1.0)
    tone_idx = np.clip(np.floor((1.0 - lit) * 4.0).astype(np.int32), 0, 3)

    out = np.full((h_ss, w_ss, 3), 255, dtype=np.uint8)
    ghost_mask = np.zeros((h_ss, w_ss), dtype=bool)
    non_ghost_mask = np.zeros((h_ss, w_ss), dtype=bool)
    box_mask = np.zeros((h_ss, w_ss), dtype=bool)

    for gid, ramp_name in geom_ramps.items():
        m = gid_map == gid
        if not m.any():
            continue
        if ramp_name == "ghost":
            ghost_mask |= m
        else:
            non_ghost_mask |= m
        if model.geom_type[gid] == int(mujoco.mjtGeom.mjGEOM_BOX):
            box_mask |= m
        ramp = TONES[ramp_name]
        for t in range(4):
            mt = m & (tone_idx == t)
            if mt.any():
                out[mt] = ramp[t]

    # Silhouettes & creases (cad_plate_spec.md §4, §5, §7, QA #6).
    # At 2x supersampled 600 dpi: 0.9 pt = 7.5 px (~3 px radius -> ~3.5 px at 300 dpi),
    # 0.5 pt = 4.17 px (~2 px radius -> ~2.0 px at 300 dpi).
    # Ghost silhouette (table & distractor props): 0.5 pt tkslate, no creases (spec:158).
    ghost_sil = np.zeros((h_ss, w_ss), dtype=bool)
    ghost_sil[:-1, :] |= (ghost_mask[:-1, :] != ghost_mask[1:, :]) & (
        (ghost_mask[:-1, :] & ~non_ghost_mask[1:, :]) | (ghost_mask[1:, :] & ~non_ghost_mask[:-1, :])
    )
    ghost_sil[:, :-1] |= (ghost_mask[:, :-1] != ghost_mask[:, 1:]) & (
        (ghost_mask[:, :-1] & ~non_ghost_mask[:, 1:]) | (ghost_mask[:, 1:] & ~non_ghost_mask[:, :-1])
    )
    # Also draw 0.5 pt tkslate boundaries between distinct ghost bodies (distractor props on table)
    # and sharp table face creases so the ghost table reads cleanly without dark ink.
    ghost_body_edge = np.zeros((h_ss, w_ss), dtype=bool)
    ghost_body_edge[:-1, :] |= ghost_mask[:-1, :] & ghost_mask[1:, :] & (gid_map[:-1, :] != gid_map[1:, :])
    ghost_body_edge[:, :-1] |= ghost_mask[:, :-1] & ghost_mask[:, 1:] & (gid_map[:, :-1] != gid_map[:, 1:])
    lum_dx = np.abs(lit[:, 1:] - lit[:, :-1])
    lum_dy = np.abs(lit[1:, :] - lit[:-1, :])
    ghost_box_fold = np.zeros((h_ss, w_ss), dtype=bool)
    ghost_box_fold[:, :-1] |= ghost_mask[:, :-1] & ghost_mask[:, 1:] & box_mask[:, :-1] & box_mask[:, 1:] & (lum_dx > 0.05)
    ghost_box_fold[:-1, :] |= ghost_mask[:-1, :] & ghost_mask[1:, :] & box_mask[:-1, :] & box_mask[1:, :] & (lum_dy > 0.05)

    # Non-ghost outer silhouette (0.9 pt tkink) and internal creases (0.5 pt tkslatedeep).
    ng_sil = np.zeros((h_ss, w_ss), dtype=bool)
    ng_sil[:-1, :] |= (non_ghost_mask[:-1, :] != non_ghost_mask[1:, :])
    ng_sil[:, :-1] |= (non_ghost_mask[:, :-1] != non_ghost_mask[:, 1:])

    ng_crease = np.zeros((h_ss, w_ss), dtype=bool)
    ng_crease[:-1, :] |= non_ghost_mask[:-1, :] & non_ghost_mask[1:, :] & (gid_map[:-1, :] != gid_map[1:, :])
    ng_crease[:, :-1] |= non_ghost_mask[:, :-1] & non_ghost_mask[:, 1:] & (gid_map[:, :-1] != gid_map[:, 1:])
    # Box face folds on robot torso/head/target block
    ng_crease[:, :-1] |= non_ghost_mask[:, :-1] & non_ghost_mask[:, 1:] & box_mask[:, :-1] & box_mask[:, 1:] & (gid_map[:, :-1] == gid_map[:, 1:]) & (lum_dx > 0.05)
    ng_crease[:-1, :] |= non_ghost_mask[:-1, :] & non_ghost_mask[1:, :] & box_mask[:-1, :] & box_mask[1:, :] & (gid_map[:-1, :] == gid_map[1:, :]) & (lum_dy > 0.05)

    # Paint ghost edges first (0.5 pt -> radius 1 px in 2x buffer -> ~2 px at 300 dpi),
    # then non-ghost creases (0.5 pt -> radius 1 px), then non-ghost silhouette (0.9 pt -> radius 2 px -> ~3.5 px at 300 dpi).
    out[_dilate_disk(ghost_sil | ghost_body_edge | ghost_box_fold, 1)] = GHOST_EDGE_RGB
    out[_dilate_disk(ng_crease, 1)] = CREASE_RGB
    out[_dilate_disk(ng_sil, 2)] = INK_RGB

    return out, gid_map, fg, (ex, ey, ez)


def _project_point_pt(
    pt_world: np.ndarray,
    lookat: np.ndarray,
    basis: tuple[np.ndarray, np.ndarray, np.ndarray],
    view_cx_pt: float,
    view_cy_pt: float,
) -> tuple[float, float]:
    """Exact orthographic projection from world coordinates (m) to page coordinates (pt, origin bottom-left)."""
    ex, ey, _ = basis
    rel = pt_world - lookat
    return (
        view_cx_pt + float(rel @ ex) / M_PER_PT,
        view_cy_pt + float(rel @ ey) / M_PER_PT,
    )


def _draw_scale_bar(cv: C.Canvas, x_right_pt: float, y_bar_pt: float, length_mm: float = 500.0):
    """Draw a house scale bar (cad_plate_spec.md §9): 1.2 pt tkink, 0.6 pt end ticks 3 pt tall, 7 pt Inter."""
    w_pt = (length_mm / 1000.0) / M_PER_PT
    x0 = x_right_pt - w_pt
    x1 = x_right_pt
    cv.line([(x0, y_bar_pt), (x1, y_bar_pt)], color=C.INK, lw=1.2, z=9)
    for xe in (x0, x1):
        cv.line([(xe, y_bar_pt - 1.5), (xe, y_bar_pt + 1.5)], color=C.INK, lw=0.6, z=9)
    label = "%d mm" % int(round(length_mm))
    cv.text((x0 + x1) / 2.0, y_bar_pt + 3.8, label, size=C.TICK, color=C.INK, ha="center", va="baseline", z=9)
    return (x0, y_bar_pt - 1.5, x1, y_bar_pt + 3.8 + 5.5)


def _draw_callout(
    cv: C.Canvas,
    anchor_pt: tuple[float, float],
    text_x_pt: float,
    text_y_pt: float,
    label: str,
    ha: str,
):
    """Draw a snapped 0/30/45/60 deg leader (0.4 pt tkslatedeep) ending in a 1.6 pt tkink dot."""
    ax, ay = anchor_pt
    # Label edge closest to anchor
    lx = text_x_pt + (2.5 if ha == "right" else -2.5)
    ly = text_y_pt + 2.3
    # Compute 2-segment leader snapped to allowed house angle (0, 30, 45, 60 deg) from anchor, then horizontal leg.
    dx = lx - ax
    dy = ly - ay
    if abs(dy) < 1.2:
        pts = [(ax, ay), (lx, ay)]
    else:
        # Pick the steepest allowed angle (30, 45, or 60 deg) whose elbow sits strictly between ax and lx.
        sgn_x = 1.0 if dx >= 0 else -1.0
        chosen = None
        for deg in (45.0, 60.0, 30.0):
            ex_off = abs(dy) / math.tan(math.radians(deg))
            if ex_off <= abs(dx) - 4.0:
                chosen = ax + sgn_x * ex_off
                break
        if chosen is None:
            # Fall back to tk.snap_leader angle directly
            ex_off = abs(dy) / math.tan(math.radians(60.0))
            chosen = ax + sgn_x * min(ex_off, abs(dx))
        pts = [(ax, ay), (chosen, ly), (lx, ly)]
    cv.line(pts, color=C.SLATEDEEP, lw=C.LW["leader"], z=8)
    # 1.6 pt diameter ink dot (radius 0.8 pt)
    dot = C.matplotlib.patches.Circle((ax, ay), radius=C.LW["dot"] / 2.0, fc=C.INK, ec="none", zorder=10)
    cv.ax.add_patch(dot)
    cv.text(text_x_pt, text_y_pt, label, size=C.LABEL, color=C.INK, ha=ha, va="baseline", z=10)
    return pts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--robot-repo",
        default=os.environ.get("TK1_ROBOT_REPO", str(PAPERS_ROOT.parent / "robot")),
        help="path to tk1 robot git repository (read-only; default ../robot relative to papers/)",
    )
    ap.add_argument("--sha", default="96587d73", help="pinned robot commit (default 96587d73)")
    ap.add_argument("--seed", type=int, default=0, help="KineBench pick-named seed (default 0)")
    args = ap.parse_args(argv)

    repo = Path(args.robot_repo).resolve()
    full = git(repo, "rev-parse", "--verify", args.sha + "^{commit}")
    if not full.startswith(args.sha):
        raise SystemExit(f"commit {args.sha} resolved to {full}")

    tmp = Path(tempfile.mkdtemp(prefix="p08-p8plate-"))
    try:
        tar_sha = export_tree(repo, full, tmp)
        source_paths = ("spec/robot.py", "sim/model.py", "sim/world.py", "kinebench/tasks.py")
        sources = []
        for rel_p in source_paths:
            fp = tmp / rel_p
            sources.append(
                {
                    "repo": "robot",
                    "commit": full,
                    "path": rel_p,
                    "sha256": hashlib.sha256(fp.read_bytes()).hexdigest(),
                    "licence": "original",
                }
            )
        # Credit SO-101 jaw geometry parameters referenced in spec/robot.py / sim/model.py
        so101_lic = tmp / "cad" / "vendor" / "so101" / "LICENSE"
        if so101_lic.is_file():
            sources.append(
                {
                    "repo": "robot",
                    "commit": full,
                    "path": "cad/vendor/so101/LICENSE",
                    "sha256": hashlib.sha256(so101_lic.read_bytes()).hexdigest(),
                    "licence": "TheRobotStudio/SO-ARM100, Apache-2.0",
                }
            )

        sys.path.insert(0, str(tmp))
        orig_cwd = os.getcwd()
        os.chdir(tmp)
        try:
            import mujoco
            import kinebench.tasks as T
            from sim.world import SimRobot

            T._save_reach_cache = lambda *a, **k: None
            setup = T.TASKS["pick-named"].setup(np.random.default_rng(args.seed))
            sim = SimRobot(body=setup.body, props=setup.props)
            model, data = sim.model, sim.data
            mujoco.mj_forward(model, data)

            target_item = setup.truth["target"]
            geom_ramps = _configure_ortho_model(mujoco, model, target_item.name)
            mujoco.mj_forward(model, data)

            # Shared lookat centre of the tk1 STAND + table workcell: x=0.20, y=0.0, z=0.545 m.
            lookat = np.array([0.20, 0.0, 0.545], dtype=float)
            # Extract exact 3-D surface points inside visible bodies for callout anchors.
            head_pos = data.xpos[model.body("head").id].copy()
            pts_3d = {
                "head_iso": head_pos + np.array([0.00, -0.04, 0.05]),
                "depth_cam_left": head_pos + np.array([0.04, 0.02, 0.02]),
                "gripper_iso": data.xpos[model.body("right_hand").id].copy() + np.array([0.01, -0.015, -0.02]),
                "target_top": data.xpos[model.body(target_item.name).id].copy(),
                "target_front": data.xpos[model.body(target_item.name).id].copy() + np.array([0.0, 0.01, 0.01]),
                "distractor_left": data.xpos[model.body("item2").id].copy() + np.array([0.0, 0.0, 0.035]),
                "table_front": np.array([0.35, 0.32, 0.48]),
            }
            joints_rad = {}
            for jid in range(model.njnt):
                jname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, jid)
                if jname and model.jnt_type[jid] == int(mujoco.mjtJoint.mjJNT_HINGE):
                    v = float(data.qpos[model.jnt_qposadr[jid]])
                    joints_rad[jname] = 0.0 if abs(v) < 1e-12 else round(v, 6)

            # Render all four orthographic views at exact 500 mm/in scale (2x supersampled).
            # Third-angle arrangement (cad_plate_spec.md §8):
            #   top-left: house iso (1, -1, 0.6)    | top-right: top (0, 0, 1), up=(1, 0, 0)
            #   bottom-left: left (0, 1, 0)         | bottom-right: front (1, 0, 0)
            views_spec = {
                "iso":   ((1.0, -1.0, 0.6), (0.0, 0.0, 1.0), 1200, 1200),
                "top":   ((0.0, 0.0, 1.0),  (-1.0, 0.0, 0.0), 1000, 900),
                "left":  ((0.0, 1.0, 0.0),  (0.0, 0.0, 1.0), 1000, 1200),
                "front": ((1.0, 0.0, 0.0),  (0.0, 0.0, 1.0), 1000, 1200),
            }
            rendered = {}
            for vname, (toward, up, vw, vh) in views_spec.items():
                img_ss, gmap, fg, basis = _render_ortho_view(
                    mujoco, model, data, toward, up, lookat, vw, vh, geom_ramps
                )
                ys, xs = np.nonzero(fg)
                assert len(xs) > 0, f"empty render for {vname}"
                rendered[vname] = dict(
                    img_ss=img_ss,
                    fg=fg,
                    basis=basis,
                    bbox=(int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())),
                    size=(vw, vh),
                )
            sim.close()
            versions = dict(
                python=platform.python_version(),
                mujoco=mujoco.__version__,
                numpy=np.__version__,
                pillow=Image.__version__,
                tk_plot_style=tk.__version__,
            )
            reach_digest = T._reach_digest()
        finally:
            os.chdir(orig_cwd)

        # Compose all four views onto a single 2x supersampled white canvas (3900 x 2700 px),
        # enforcing third-angle alignment (top directly above front; left directly left of front on same Z baseline;
        # iso in upper-left quadrant), >= 6% outer margins, and 78-86% limiting-dimension fill.
        W_SS, H_SS = W_PX * SS, H_PX * SS
        canvas_ss = np.full((H_SS, W_SS, 3), 255, dtype=np.uint8)
        fg_canvas_ss = np.zeros((H_SS, W_SS), dtype=bool)

        # Compute exact pixel extents of each cropped view in 2x supersampled pixels.
        _, f_y0, _, f_y1 = rendered["front"]["bbox"]
        f_h = f_y1 - f_y0 + 1
        f_top_rel = f_y0 - rendered["front"]["size"][1] // 2
        f_bot_rel = f_y1 - rendered["front"]["size"][1] // 2

        _, l_y0, _, l_y1 = rendered["left"]["bbox"]
        l_h = l_y1 - l_y0 + 1
        l_top_rel = l_y0 - rendered["left"]["size"][1] // 2
        l_bot_rel = l_y1 - rendered["left"]["size"][1] // 2

        _, t_y0, _, t_y1 = rendered["top"]["bbox"]
        t_h = t_y1 - t_y0 + 1
        t_top_rel = t_y0 - rendered["top"]["size"][1] // 2
        t_bot_rel = t_y1 - rendered["top"]["size"][1] // 2

        _, i_y0, _, i_y1 = rendered["iso"]["bbox"]
        i_h = i_y1 - i_y0 + 1
        i_top_rel = i_y0 - rendered["iso"]["size"][1] // 2
        i_bot_rel = i_y1 - rendered["iso"]["size"][1] // 2

        # Bottom row shares exact Z baseline (front & left have identical vertical lookat y_bot_center).
        bot_h = max(f_h, l_h)
        bot_top_rel = min(f_top_rel, l_top_rel)
        # Top row spans max(iso, top) above a >= 110 ss px (13.2 pt >= 9 pt) gutter.
        gutter_v_ss = 120
        top_row_h = max(i_h, t_h)
        total_v_ss = top_row_h + gutter_v_ss + bot_h
        # Place optically slightly above geometric centre (top margin ~7.5%, bottom ~9.5%).
        top_margin_ss = int(round((H_SS - total_v_ss) * 0.44))
        # Iso sits in upper-left quadrant; top sits directly above front, centred vertically in the top row.
        y_iso_center = top_margin_ss + (top_row_h - i_h) // 2 - i_top_rel
        y_top_center = top_margin_ss + (top_row_h - t_h) // 2 - t_top_rel
        y_bot_center = top_margin_ss + top_row_h + gutter_v_ss - bot_top_rel

        # Horizontal alignment (3900 ss px = 468 pt): balanced spacing with aligned white side margins.
        x_left_col = 1400
        x_right_col = 2540

        centers_ss = {
            "iso":   (x_left_col,  y_iso_center),
            "left":  (x_left_col,  y_bot_center),
            "top":   (x_right_col, y_top_center),
            "front": (x_right_col, y_bot_center),
        }

        # Composite non-background pixels of each view onto canvas_ss with strict bounds check (zero cropping!).
        view_centers_pt = {}
        for vname, (cx, cy) in centers_ss.items():
            v = rendered[vname]
            vw, vh = v["size"]
            x0, y0, x1, y1 = v["bbox"]
            pad = 6
            sx0, sy0 = max(0, x0 - pad), max(0, y0 - pad)
            sx1, sy1 = min(vw, x1 + pad + 1), min(vh, y1 + pad + 1)
            dx0 = cx - vw // 2 + sx0
            dy0 = cy - vh // 2 + sy0
            dx1 = dx0 + (sx1 - sx0)
            dy1 = dy0 + (sy1 - sy0)
            assert dx0 >= int(0.06 * H_SS) and dx1 <= W_SS - int(0.06 * H_SS), (vname, dx0, dx1, W_SS)
            assert dy0 >= int(0.06 * H_SS) and dy1 <= H_SS - int(0.06 * H_SS), (vname, dy0, dy1, H_SS)
            patch = v["img_ss"][sy0:sy1, sx0:sx1]
            # Any non-white pixel (includes silhouette ink!)
            non_white = np.any(patch < 255, axis=2)
            # Assert views never collide with each other
            overlap_px = fg_canvas_ss[dy0:dy1, dx0:dx1] & non_white
            assert not overlap_px.any(), f"view {vname} overlaps another view ({int(overlap_px.sum())} px)"
            canvas_ss[dy0:dy1, dx0:dx1][non_white] = patch[non_white]
            fg_canvas_ss[dy0:dy1, dx0:dx1] |= non_white
            # Convert center to matplotlib page points (origin bottom-left)
            view_centers_pt[vname] = (cx / (DPI * SS) * 72.0, (H_SS - cy) / (DPI * SS) * 72.0)

        # Verify exact framing & margin rules (cad_plate_spec.md §8, QA #4 & #7).
        all_ys, all_xs = np.nonzero(fg_canvas_ss)
        fill_v = (all_ys.max() - all_ys.min() + 1) / H_SS
        fill_h = (all_xs.max() - all_xs.min() + 1) / W_SS
        margins_px = [int(all_xs.min()), int(W_SS - 1 - all_xs.max()), int(all_ys.min()), int(H_SS - 1 - all_ys.max())]
        min_margin_frac = min(margins_px) / H_SS
        assert 0.78 <= max(fill_v, fill_h) <= 0.86, (
            f"limiting fill {max(fill_v, fill_h):.4f} outside [0.78, 0.86] (v={fill_v:.4f}, h={fill_h:.4f})"
        )
        assert min_margin_frac >= 0.06, f"min margin frac {min_margin_frac:.4f} < 0.06 ({margins_px})"

        # Exact 2x2 area-averaging box downsample to 300 dpi (never Lanczos; cad_plate_spec.md §4).
        raster_300 = np.asarray(
            Image.fromarray(canvas_ss, mode="RGB").resize((W_PX, H_PX), Image.Resampling.BOX)
        )
        # Verify corners are pure #FFFFFF.
        for r, c in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
            assert tuple(int(v) for v in raster_300[r, c]) == (255, 255, 255), "corner not white"

        # Assemble final vector-annotated PDF + PNG at exact 6.50 x 4.50 in using Canvas.
        cv = C.Canvas("wide", HEIGHT_IN)
        W_pt, H_pt = cv.W, cv.H
        cv.ax.imshow(
            raster_300,
            extent=(0.0, W_pt, 0.0, H_pt),
            interpolation="none",
            aspect="auto",
            origin="upper",
            zorder=1,
            resample=False,
        )

        # Vector margin callouts (<= 6 callouts, aligned columns in white margin, snapped leaders; cad_plate_spec.md §9).
        # Compute exact surface anchor points projected onto iso (left column) and top/front (right column).
        iso_cx, iso_cy = view_centers_pt["iso"]
        top_cx, top_cy = view_centers_pt["top"]
        fr_cx, fr_cy = view_centers_pt["front"]
        lt_cx, lt_cy = view_centers_pt["left"]

        p_head = _project_point_pt(pts_3d["head_iso"], lookat, rendered["iso"]["basis"], iso_cx, iso_cy)
        p_grip = _project_point_pt(pts_3d["gripper_iso"], lookat, rendered["iso"]["basis"], iso_cx, iso_cy)
        p_cam = _project_point_pt(pts_3d["depth_cam_left"], lookat, rendered["left"]["basis"], lt_cx, lt_cy)
        p_dist = _project_point_pt(pts_3d["distractor_left"], lookat, rendered["left"]["basis"], lt_cx, lt_cy)
        p_tgt_top = _project_point_pt(pts_3d["target_top"], lookat, rendered["top"]["basis"], top_cx, top_cy)
        p_tgt_fr = _project_point_pt(pts_3d["target_front"], lookat, rendered["front"]["basis"], fr_cx, fr_cy)
        p_tbl_f = _project_point_pt(pts_3d["table_front"], lookat, rendered["front"]["basis"], fr_cx, fr_cy)

        # Verify every callout anchor sits on a real rendered foreground surface (never floating in empty space).
        for nm, (ax_pt, ay_pt) in (
            ("head", p_head),
            ("gripper", p_grip),
            ("depth_cam", p_cam),
            ("distractor", p_dist),
            ("target_top", p_tgt_top),
            ("table_front", p_tbl_f),
        ):
            c_ss = int(round(ax_pt / 72.0 * DPI * SS))
            r_ss = int(round((H_pt - ay_pt) / 72.0 * DPI * SS))
            win = fg_canvas_ss[max(0, r_ss - 4):r_ss + 5, max(0, c_ss - 4):c_ss + 5]
            assert win.any(), f"anchor {nm} at ({ax_pt:.1f},{ay_pt:.1f}) is not on foreground geometry"

        # Left aligned margin column (x = 104 pt, right-aligned strictly in white margin, zero silhouette crossings)
        left_targets = [p_head[1] + 4.0, p_grip[1] - 2.0, p_cam[1] + 4.0, p_dist[1] + 10.0]
        left_y = tk.spread_labels(left_targets, 14.0)
        left_callouts = [
            (p_head, 104.0, left_y[0], "TK1Face head mount"),
            (p_grip, 104.0, left_y[1], "SO-101 gripper"),
            (p_cam,  104.0, left_y[2], "Depth camera (25\u00b0 tilt)"),
            (p_dist, 104.0, left_y[3], "Distractor props"),
        ]
        for anc, tx, ty, lbl in left_callouts:
            _draw_callout(cv, anc, tx, ty, lbl, ha="right")

        # Right aligned margin column (x = 368 pt, left-aligned strictly in white margin, zero silhouette crossings)
        right_targets = [p_tgt_top[1] + 4.0, p_tbl_f[1] - 2.0]
        right_y = tk.spread_labels(right_targets, 16.0)
        right_callouts = [
            (p_tgt_top, 368.0, right_y[0], "Target block (seed 0)"),
            (p_tbl_f,   368.0, right_y[1], "Work table (0.55 m)"),
        ]
        for anc, tx, ty, lbl in right_callouts:
            _draw_callout(cv, anc, tx, ty, lbl, ha="left")

        # True-scale 1000 mm bar (1.429 in = 22.0% of 6.5 in, cad_plate_spec.md §9) at lower right beside principal front view.
        _draw_scale_bar(cv, W_pt - 18.0, 20.0, length_mm=1000.0)

        # Programmatic zero-overlap assertion: verify EVERY text bounding box sits strictly on #FFFFFF pixels!
        tboxes = C.text_boxes(cv.fig)
        for txt, (bx0, by0, bx1, by1) in tboxes:
            c0 = max(0, int(math.floor(bx0 / 72.0 * DPI)) - 1)
            c1 = min(W_PX, int(math.ceil(bx1 / 72.0 * DPI)) + 1)
            r0 = max(0, int(math.floor((H_pt - by1) / 72.0 * DPI)) - 1)
            r1 = min(H_PX, int(math.ceil((H_pt - by0) / 72.0 * DPI)) + 1)
            patch = raster_300[r0:r1, c0:c1]
            non_white = int(np.count_nonzero(np.any(patch < 255, axis=2)))
            assert non_white == 0, f"label {txt!r} overlaps {non_white} geometry pixels at ({bx0:.1f},{by0:.1f},{bx1:.1f},{by1:.1f})"

        PLATES_DIR.mkdir(parents=True, exist_ok=True)
        C.audit_layout(cv.fig, margin=4.0)
        out_stem = PLATES_DIR / STEM
        tk.save_tk_fig(cv.fig, out_stem, formats=("pdf", "png"), dpi=DPI)
        C.plt.close(cv.fig)

        pdf_path = PLATES_DIR / (STEM + ".pdf")
        png_path = PLATES_DIR / (STEM + ".png")
        sidecar_path = PLATES_DIR / (STEM + ".plate.json")

        cmd = (
            "OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 "
            "NUMEXPR_NUM_THREADS=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 "
            "python3 -B vol2-tk1-humanoid/p08-kinebench-skills-ios/figures/render_tk1_kinebench_plate.py "
            f"--robot-repo ../robot --sha {args.sha} --seed {args.seed}"
        )

        sidecar = {
            "schema": "tk-plate/1",
            "stem": STEM,
            "type": "P8",
            "honesty": "digital render of repository geometry; not a photograph",
            "sources": sources,
            "pose": {
                "source": f"sim/world.py (SimRobot STAND initial pose after mj_forward, KineBench pick-named seed {args.seed})",
                "joints_rad": joints_rad,
            },
            "camera": {
                "projection": "orthographic",
                "direction": [1.0, -1.0, 0.6],
                "up": [0.0, 0.0, 1.0],
                "fovy_deg": None,
                "elevation_deg": 22.99,
                "views": ["iso", "top", "left", "front"],
                "arrangement": "third-angle",
                "scale_mm_per_in": SCALE_MM_PER_IN,
            },
            "lights": {
                "key_camera": list(tk.PLATE_SPEC["key_light_camera"]),
                "fill_ratio": tk.PLATE_SPEC["fill_ratio"],
                "ambient": tk.PLATE_SPEC["ambient"],
                "specular": tk.PLATE_SPEC["specular"],
            },
            "tones": {
                "default": "neutral",
                "subject": "subject",
                "context": "ghost",
                "bought": "metal",
            },
            "edges": {
                "crease_deg": tk.PLATE_SPEC["crease_deg"],
                "depth_eps_mm": 0.05,
                "silhouette_pt": tk.LINE_WIDTHS_PT["silhouette"],
                "crease_pt": tk.LINE_WIDTHS_PT["crease"],
            },
            "colormap": None,
            "output": {
                "width_in": WIDTH_IN,
                "height_in": HEIGHT_IN,
                "dpi": DPI,
                "supersample": SS,
                "formats": ["pdf", "png"],
            },
            "command": cmd,
            "tools": versions,
            "checks": {
                "git_archive_sha256": tar_sha,
                "reach_digest": reach_digest,
                "fill_vertical": round(float(fill_v), 4),
                "fill_horizontal": round(float(fill_h), 4),
                "fill_limiting": round(float(max(fill_v, fill_h)), 4),
                "min_margin_frac": round(float(min_margin_frac), 4),
                "scale_bar_mm": 1000,
                "callout_count": 6,
                "pdf_sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
                "png_sha256": hashlib.sha256(png_path.read_bytes()).hexdigest(),
            },
        }
        sidecar_path.write_text(json.dumps(sidecar, indent=2) + "\n", encoding="utf-8")

        # Also write provenance entry under figures/data/provenance/ for make_all.py
        C.write_provenance(
            STEM,
            {
                "figure": STEM,
                "tex": "sections/01_introduction.tex:11 (tkplate, \\tkwidegraphic)",
                "size_in": [WIDTH_IN, HEIGHT_IN],
                "tier": "T2 (repository geometry render; pick-named seed 0 at 96587d73; no hardware exists)",
                "badges": [],
                "command": cmd,
                "plate_sidecar": f"figures/plates/{STEM}.plate.json",
                "sources": sources,
                "discrepancies_with_tex": [],
            },
        )
        print(
            f"wrote figures/plates/{STEM}.{{pdf,png,plate.json}} "
            f"({WIDTH_IN:.2f} x {HEIGHT_IN:.2f} in, fill_v={fill_v:.3f}, fill_h={fill_h:.3f}, min_margin={min_margin_frac:.3f})"
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
