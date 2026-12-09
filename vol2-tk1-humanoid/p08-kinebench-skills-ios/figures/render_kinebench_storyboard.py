"""Render the seven KineBench scenes (seed 0, initial pose) as clean CAD-plate digital renders.

Follows ``papers/_design_system/cad_plate_spec.md`` (Sections 1, 4, 5, 6, 13):
  * pure ``#FFFFFF`` background (no MuJoCo checker floor, no skybox, no shadows,
    no reflections, no fog/haze);
  * flat 4-tone technical posterised ramps from ``TK_PLATE_TONES`` and ``TK_PALETTE``
    (robot structure: ``neutral``; actuators/grippers/feet: ``metal``; table context:
    ``ghost``; props: muted house-palette ramps);
  * crisp ``tkink`` outer silhouettes and ``tkslatedeep`` internal creases stroked in
    the 2x supersampled buffer (``928 x 696`` px, exact 2x of the ``464 x 348`` px
    300 dpi output tile so ``make_fig_kinebench_task_storyboard_grid.py`` downsamples
    with an exact 2x2 area box filter, never Lanczos).

Read-only with respect to the robot repository: the pinned commit is exported with
``git archive`` into a temporary directory, imported from there, and deleted afterwards.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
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
OUT = HERE / "data" / "storyboard"
DESIGN_DIR = HERE.parents[2] / "_design_system"
if str(DESIGN_DIR) not in sys.path:
    sys.path.insert(0, str(DESIGN_DIR))

import tk_plot_style as tk  # noqa: E402

# Exact 2x supersampling of the 464 x 348 px 300 dpi final tile (cad_plate_spec.md §4).
RENDER_W, RENDER_H = 928, 696
# Exact 2x supersampling of the 144 x 108 px 300 dpi depth-camera inset.
INSET_RENDER_W, INSET_RENDER_H = 288, 216


def _hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _hex_float(h: str) -> tuple[float, float, float]:
    r, g, b = _hex_rgb(h)
    return (r / 255.0, g / 255.0, b / 255.0)


def _mix_rgb(c_hex: str, paper_frac: float) -> tuple[int, int, int]:
    r, g, b = _hex_rgb(c_hex)
    return (
        int(round(255 * paper_frac + r * (1.0 - paper_frac))),
        int(round(255 * paper_frac + g * (1.0 - paper_frac))),
        int(round(255 * paper_frac + b * (1.0 - paper_frac))),
    )


def _shade_rgb(c_hex: str, dark_frac: float) -> tuple[int, int, int]:
    r, g, b = _hex_rgb(c_hex)
    ir, ig, ib = _hex_rgb(tk.TK_PALETTE["ink"])
    return (
        int(round(r * (1.0 - dark_frac) + ir * dark_frac)),
        int(round(g * (1.0 - dark_frac) + ig * dark_frac)),
        int(round(b * (1.0 - dark_frac) + ib * dark_frac)),
    )


# House 4-tone ramps (t0 lightest .. t3 darkest), strictly from TK_PLATE_TONES & TK_PALETTE.
RAMPS = {
    "neutral": [_hex_rgb(c) for c in tk.TK_PLATE_TONES["neutral"]],
    "metal": [_hex_rgb(c) for c in tk.TK_PLATE_TONES["metal"]],
    "ghost": [_hex_rgb(c) for c in tk.TK_PLATE_TONES["ghost"]],
    "subject": [_hex_rgb(c) for c in tk.TK_PLATE_TONES["subject"]],
    "alert": [_hex_rgb(c) for c in tk.TK_PLATE_TONES["alert"]],
    "blue": [_hex_rgb(c) for c in tk.TK_PLATE_TONES["subject"]],
    "orange": [_hex_rgb(c) for c in tk.TK_PLATE_TONES["alert"]],
    "red": [_hex_rgb(c) for c in tk.TK_PLATE_TONES["alert"]],
    "green": [
        _mix_rgb(tk.TK_PALETTE["green"], 0.62),
        _mix_rgb(tk.TK_PALETTE["green"], 0.36),
        _mix_rgb(tk.TK_PALETTE["green"], 0.12),
        _shade_rgb(tk.TK_PALETTE["green"], 0.22),
    ],
    "yellow": [
        _mix_rgb(tk.TK_PALETTE["amber"], 0.65),
        _mix_rgb(tk.TK_PALETTE["amber"], 0.35),
        _mix_rgb(tk.TK_PALETTE["amber"], 0.10),
        _shade_rgb(tk.TK_PALETTE["amber"], 0.20),
    ],
    "purple": [
        _mix_rgb(tk.TK_PALETTE["mauve"], 0.62),
        _mix_rgb(tk.TK_PALETTE["mauve"], 0.32),
        _mix_rgb(tk.TK_PALETTE["mauve"], 0.08),
        _shade_rgb(tk.TK_PALETTE["mauve"], 0.22),
    ],
}
INK_RGB = _hex_rgb(tk.TK_PALETTE["ink"])
CREASE_RGB = _hex_rgb(tk.TK_PALETTE["slatedeep"])
METAL_TOKENS = ("shoulder_pitch", "hip_yaw", "ankle", "hand_g1", "finger", "foot")


def git(repo, *args, binary=False):
    out = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), *args], check=True,
                         capture_output=True)
    return out.stdout if binary else out.stdout.decode().strip()


def export_tree(repo, sha, dest):
    data = git(repo, "archive", "--format=tar", sha, binary=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")
    return hashlib.sha256(data).hexdigest()


def free_camera(mujoco, lookat, distance, azimuth, elevation):
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.lookat[:] = lookat
    cam.distance = distance
    cam.azimuth = azimuth
    cam.elevation = elevation
    return cam


def frame_for(task_id, setup, np):
    """Camera per tile. STAND tiles share one three-quarter view of the work table; LEGS tiles get a side view
    framed on the robot and the props."""
    if setup.body.lower == "stand":
        return dict(lookat=[0.21, 0.0, 0.74], distance=1.16, azimuth=198.0, elevation=-44.0, fovy=40.0)
    pts = [np.array([0.0, 0.0, 0.0])]
    for p in setup.props:
        pts.append(np.array(p.pos, dtype=float))
    pts = np.array(pts)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    centre = (lo + hi) / 2.0
    centre[2] = 0.48
    span = float(np.linalg.norm(hi[:2] - lo[:2]))
    distance = 0.95 + 0.72 * span
    if task_id == "walk-and-pick":
        centre[0] += 0.12
        distance += 0.3
    return dict(lookat=centre.tolist(), distance=distance, azimuth=104.0, elevation=-24.0, fovy=40.0)


def _dilate_bool(mask, radius: int, np):
    if radius <= 0:
        return mask
    h, w = mask.shape
    out = np.zeros_like(mask, dtype=bool)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx * dx + dy * dy > radius * radius + 0.5:
                continue
            ys_src = slice(max(0, -dy), h - max(0, dy))
            xs_src = slice(max(0, -dx), w - max(0, dx))
            ys_dst = slice(max(0, dy), h - max(0, -dy))
            xs_dst = slice(max(0, dx), w - max(0, -dx))
            out[ys_dst, xs_dst] |= mask[ys_src, xs_src]
    return out


def _prop_colour_map(setup):
    truth = setup.truth
    cmap = {}
    items = list(truth.get("items", [])) or ([truth["item"]] if "item" in truth else [])
    pads = list(truth.get("pads", [])) or ([truth["pad"]] if "pad" in truth else [])
    for it in items:
        cmap[it.name] = it.colour
    for pd in pads:
        cmap[pd.name] = pd.colour
    if "ball" in truth:
        cmap["ball"] = "orange"
    return cmap


def _configure_clean_plate_model(mujoco, model, prop_colours):
    """Apply cad_plate_spec.md clean-plate styling in-memory (never modifies repo XML)."""
    geom_ramps = {}
    model.mat_reflectance[:] = 0.0
    model.mat_specular[:] = 0.05
    model.mat_shininess[:] = 0.10
    if model.nlight > 0:
        model.light_castshadow[:] = 0
        # Quiet key light from upper-left; no cast shadows, no glare.
        model.light_diffuse[0] = [0.60, 0.60, 0.60]
        model.light_ambient[0] = [0.22, 0.22, 0.22]
        model.light_specular[0] = [0.02, 0.02, 0.02]
    model.vis.headlight.ambient[:] = [0.28, 0.28, 0.28]
    model.vis.headlight.diffuse[:] = [0.45, 0.45, 0.45]
    model.vis.headlight.specular[:] = [0.02, 0.02, 0.02]
    model.vis.rgba.haze[:] = [1.0, 1.0, 1.0, 0.0]

    for gid in range(model.ngeom):
        gname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, gid) or ""
        bname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, model.geom_bodyid[gid]) or ""
        if gname == "floor" or bname == "world" and model.geom_type[gid] == int(mujoco.mjtGeom.mjGEOM_PLANE):
            model.geom_rgba[gid] = [1.0, 1.0, 1.0, 0.0]
            model.geom_group[gid] = 5
            model.geom_matid[gid] = -1
            continue
        model.geom_matid[gid] = -1
        if bname == "table" or gname == "table":
            ramp = "ghost"
        elif bname in prop_colours:
            ramp = prop_colours[bname]
        elif any(tok in gname or tok in bname for tok in METAL_TOKENS):
            ramp = "metal"
        else:
            ramp = "neutral"
        geom_ramps[gid] = ramp
        # Render flat white albedo in MuJoCo so pixel luminance directly measures pure diffuse lighting n.L!
        model.geom_rgba[gid] = [0.92, 0.92, 0.92, 1.0]
    return geom_ramps


def _disable_staging_flags(mujoco, renderer):
    for name in ("mjRND_SKYBOX", "mjRND_REFLECTION", "mjRND_SHADOW", "mjRND_FOG", "mjRND_HAZE"):
        flag = getattr(mujoco.mjtRndFlag, name, None)
        if flag is not None:
            renderer.scene.flags[flag] = 0


def _render_plate_image(mujoco, model, data, cam, w, h, geom_ramps, prop_names, np):
    """Render pure-white-ground, 4-tone posterised technical plate with crisp ink silhouettes & creases."""
    opt = mujoco.MjvOption()
    opt.geomgroup[5] = 0  # exclude hidden floor group from RGB, depth, and segmentation

    renderer = mujoco.Renderer(model, h, w)
    _disable_staging_flags(mujoco, renderer)
    renderer.update_scene(data, camera=cam, scene_option=opt)
    _disable_staging_flags(mujoco, renderer)
    lit_rgb = renderer.render().copy()

    renderer.enable_segmentation_rendering()
    renderer.update_scene(data, camera=cam, scene_option=opt)
    seg = renderer.render().copy()
    renderer.disable_segmentation_rendering()

    renderer.enable_depth_rendering()
    renderer.update_scene(data, camera=cam, scene_option=opt)
    depth = renderer.render().copy()
    renderer.disable_depth_rendering()
    renderer.close()

    is_geom = seg[:, :, 1] == int(mujoco.mjtObj.mjOBJ_GEOM)
    gid_map = np.where(is_geom, seg[:, :, 0], -1)
    fg = gid_map >= 0

    # Convert MuJoCo neutral-albedo luminance into 4 flat posterised tones (cad_plate_spec.md §5).
    lum = (0.2126 * lit_rgb[:, :, 0] + 0.7152 * lit_rgb[:, :, 1] + 0.0722 * lit_rgb[:, :, 2]) / 255.0
    out = np.full((h, w, 3), 255, dtype=np.uint8)

    # Normalise luminance per-scene foreground so shading spans all 4 tones cleanly without clipping.
    if fg.any():
        lo_l = float(np.percentile(lum[fg], 4))
        hi_l = float(np.percentile(lum[fg], 98))
        span = max(hi_l - lo_l, 0.22)
        rel = np.clip((lum - lo_l) / span, 0.0, 1.0)
    else:
        rel = np.zeros_like(lum)
    tone_idx = np.clip(np.floor((1.0 - rel) * 4.0).astype(np.int32), 0, 3)

    prop_gids = set()
    for gid, ramp_name in geom_ramps.items():
        bname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, model.geom_bodyid[gid]) or ""
        if bname in prop_names:
            prop_gids.add(gid)
        m = gid_map == gid
        if not m.any():
            continue
        ramp = RAMPS[ramp_name]
        # Keep the tabletop slightly shaded (t1..t3) so its flat surface stays distinct from the #FFFFFF ground.
        if ramp_name == "ghost":
            t_map = [ramp[1], ramp[2], ramp[3], ramp[3]]
        else:
            t_map = ramp
        for t in range(4):
            mt = m & (tone_idx == t)
            if mt.any():
                out[mt] = t_map[t]

    # Compute outer silhouette (fg vs bg) and internal creases (geom boundary + depth/tone fold).
    sil = np.zeros((h, w), dtype=bool)
    sil[:-1, :] |= (fg[:-1, :] != fg[1:, :])
    sil[:, :-1] |= (fg[:, :-1] != fg[:, 1:])

    # Geom-id transitions inside foreground (part creases).
    g_edge = np.zeros((h, w), dtype=bool)
    g_edge[:-1, :] |= fg[:-1, :] & fg[1:, :] & (gid_map[:-1, :] != gid_map[1:, :])
    g_edge[:, :-1] |= fg[:, :-1] & fg[:, 1:] & (gid_map[:, :-1] != gid_map[:, 1:])

    # Depth-gradient creases (box edges / face folds within one geom, e.g., table & torso faces).
    d_valid = fg & np.isfinite(depth) & (depth > 0)
    d_edge = np.zeros((h, w), dtype=bool)
    if d_valid.any():
        dx2 = np.abs(depth[:, 2:] - 2.0 * depth[:, 1:-1] + depth[:, :-2])
        dy2 = np.abs(depth[2:, :] - 2.0 * depth[1:-1, :] + depth[:-2, :])
        d_edge[:, 1:-1] |= d_valid[:, :-2] & d_valid[:, 1:-1] & d_valid[:, 2:] & (dx2 > 0.0014)
        d_edge[1:-1, :] |= d_valid[:-2, :] & d_valid[1:-1, :] & d_valid[2:, :] & (dy2 > 0.0014)
        # Also catch flat box face folds (e.g., table front edge & torso edges) via sharp luminance jumps on box geoms.
        box_mask = np.zeros((h, w), dtype=bool)
        for gid in geom_ramps:
            if model.geom_type[gid] == int(mujoco.mjtGeom.mjGEOM_BOX):
                box_mask |= (gid_map == gid)
        l_dx = np.abs(lum[:, 1:] - lum[:, :-1])
        l_dy = np.abs(lum[1:, :] - lum[:-1, :])
        d_edge[:, :-1] |= box_mask[:, :-1] & box_mask[:, 1:] & (gid_map[:, :-1] == gid_map[:, 1:]) & (l_dx > 0.045)
        d_edge[:-1, :] |= box_mask[:-1, :] & box_mask[1:, :] & (gid_map[:-1, :] == gid_map[1:, :]) & (l_dy > 0.045)

    # Stroke creases (0.5 pt -> ~1 px radius in 2x buffer) then silhouettes (0.9 pt -> ~2 px radius in 2x buffer).
    crease_px = _dilate_bool(g_edge | d_edge, 1, np)
    sil_px = _dilate_bool(sil, 1, np)
    # Keep tiny props crisp (1 px radius on silhouettes keeps 3 cm blocks legible without blobbing).
    out[crease_px] = CREASE_RGB
    out[sil_px] = INK_RGB

    # Guarantee pure white outer 2-pixel border where no geometry exists.
    return out, seg


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--robot-repo", default=os.environ.get("TK1_ROBOT_REPO"),
                    help="robot git repository (read-only; or TK1_ROBOT_REPO)")
    ap.add_argument("--sha", default="a48b3d02", help="KineBench commit to render (default a48b3d02)")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    if not args.robot_repo:
        ap.error("--robot-repo (or TK1_ROBOT_REPO) is required")

    full = git(args.robot_repo, "rev-parse", "--verify", args.sha + "^{commit}")
    if not full.startswith(args.sha):
        raise SystemExit("commit %s did not resolve to itself (%s)" % (args.sha, full))
    tmp = Path(tempfile.mkdtemp(prefix="p08-storyboard-"))
    try:
        tar_sha = export_tree(args.robot_repo, full, tmp)
        # Hash source geometry/task files for the cad_plate_spec.md §11 sidecar.
        src_hashes = {}
        for rel_p in ("spec/robot.py", "sim/model.py", "sim/world.py", "kinebench/tasks.py"):
            fp = tmp / rel_p
            if fp.is_file():
                src_hashes[rel_p] = hashlib.sha256(fp.read_bytes()).hexdigest()

        sys.path.insert(0, str(tmp))
        os.chdir(tmp)

        import mujoco
        import numpy as np
        from PIL import Image

        import kinebench.tasks as T
        from sim.world import SimRobot

        T._save_reach_cache = lambda *a, **k: None

        OUT.mkdir(parents=True, exist_ok=True)
        for old in OUT.glob("*.png"):
            old.unlink()
        tiles = []
        for task_id, task in T.TASKS.items():
            setup = task.setup(np.random.default_rng(args.seed))
            sim = SimRobot(body=setup.body, props=setup.props)
            model, data = sim.model, sim.data
            mujoco.mj_forward(model, data)
            prop_colours = _prop_colour_map(setup)
            geom_ramps = _configure_clean_plate_model(mujoco, model, prop_colours)

            cam_spec = frame_for(task_id, setup, np)
            model.vis.global_.offwidth = max(int(model.vis.global_.offwidth), RENDER_W)
            model.vis.global_.offheight = max(int(model.vis.global_.offheight), RENDER_H)
            model.vis.global_.fovy = cam_spec["fovy"]
            cam = free_camera(mujoco, cam_spec["lookat"], cam_spec["distance"], cam_spec["azimuth"],
                              cam_spec["elevation"])
            rgb, seg = _render_plate_image(mujoco, model, data, cam, RENDER_W, RENDER_H,
                                           geom_ramps, set(prop_colours), np)
            Image.fromarray(rgb, mode="RGB").save(OUT / ("%s.png" % task_id))

            truth = setup.truth
            items = list(truth.get("items", [])) or ([truth["item"]] if "item" in truth else [])
            pads = list(truth.get("pads", [])) or ([truth["pad"]] if "pad" in truth else [])
            target = truth.get("target")
            props = []
            geom_body = np.asarray(model.geom_bodyid)
            for prop in setup.props:
                name = prop.name
                bid = model.body(name).id
                geoms = np.flatnonzero(geom_body == bid)
                mask = (seg[:, :, 1] == int(mujoco.mjtObj.mjOBJ_GEOM)) & np.isin(seg[:, :, 0], geoms)
                rec = dict(name=name, visible_px=int(mask.sum()))
                if mask.any():
                    ys, xs = np.nonzero(mask)
                    rec.update(centroid=[float(xs.mean()), float(ys.mean())],
                               bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
                    Image.fromarray((mask * 255).astype(np.uint8)).convert("1").save(
                        OUT / ("%s__%s.png" % (task_id, name)))
                item = next((i for i in items if i.name == name), None)
                pad = next((p for p in pads if p.name == name), None)
                if item is not None:
                    rec.update(kind="item", colour=item.colour, object_kind=item.kind.name, label=item.label,
                               xy=[round(float(v), 4) for v in item.xy],
                               target=bool(target is not None and target.name == name))
                elif pad is not None:
                    rec.update(kind="pad", colour=pad.colour, label="%s pad" % pad.colour,
                               xy=[round(float(v), 4) for v in pad.xy], target=False)
                elif name == "ball":
                    rec.update(kind="ball", colour="orange", label="orange ball", target=True,
                               xy=[round(float(v), 4) for v in truth["ball"]])
                elif name == "table":
                    rec.update(kind="table", label="table")
                props.append(rec)
            tile = dict(
                task=task_id,
                summary=task.summary,
                instruction=setup.instruction,
                body=setup.body.lower.upper(),
                robot_seconds=float(task.robot_seconds),
                max_calls=int(task.max_calls),
                chance=float(task.chance),
                image="%s.png" % task_id,
                size_px=[RENDER_W, RENDER_H],
                camera=cam_spec,
                props=props,
            )
            if task_id == "pick-named":
                # Render the robot's depth camera in the same clean white-ground plate style (no checker floor/skybox).
                dcam_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, "depth")
                fovy_d = float(model.cam_fovy[dcam_id])
                dimg, _ = _render_plate_image(mujoco, model, data, "depth", INSET_RENDER_W, INSET_RENDER_H,
                                              geom_ramps, set(prop_colours), np)
                Image.fromarray(dimg, mode="RGB").save(OUT / "pick-named__depthcam.png")
                tile["depth_camera"] = dict(image="pick-named__depthcam.png", width=640,
                                            height=480, fovy_degrees=fovy_d,
                                            camera="depth", tool="look")
            sim.close()
            tiles.append(tile)

        legend = dict(
            kinds=[dict(name=k.name, shape=k.shape, size_m=list(k.size), width_m=k.width) for k in T.KINDS],
            mass_kg=0.15,
            pad_half_m=T.Pad.half, pad_side_m=2 * T.Pad.half,
            region_m=[list(T.REGION[0]), list(T.REGION[1])],
            spacing_m=T.SPACING,
            table_top_m=T.TABLE_TOP,
        )
        meta = dict(
            commit=full,
            git_archive_sha256=tar_sha,
            source_sha256=src_hashes,
            seed=args.seed,
            reach_digest=T._reach_digest(),
            versions=dict(python=platform.python_version(), mujoco=mujoco.__version__, numpy=np.__version__,
                          tk_plot_style=tk.__version__),
            gl=os.environ.get("MUJOCO_GL", "default"),
            render_px=[RENDER_W, RENDER_H],
            inset_render_px=[INSET_RENDER_W, INSET_RENDER_H],
            plate_style="cad_plate_spec.md: white #FFFFFF ground, floor/skybox/shadow/reflection disabled, "
                        "4-tone house ramps, tkink silhouettes, tkslatedeep creases, 2x box-filter downsample",
            tiles=tiles,
            legend=legend,
            note="Initial pose after SimRobot construction and mj_forward; no physics step, daemon, agent or MCP "
                 "server. Digital render; no physical hardware exists.",
        )
        (OUT / "scene.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
        print("rendered %d clean plate tiles (%dx%d) at %s (reach digest %s)" % (
            len(tiles), RENDER_W, RENDER_H, full[:8], meta["reach_digest"]))
    finally:
        os.chdir(HERE)
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
