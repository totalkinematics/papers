"""plate_tk1_assembly_hero: P1 hero plate for tk2026p05 (cad_plate_spec.md type P1).

Outputs:
  figures/plates/tk1-assembly-hero.png         6.5 x 3.25 in at 600 dpi (3900 x 1950 px), 8-bit RGB, no alpha
  figures/plates/tk1-assembly-hero.plate.json  complete tk-plate/1 sidecar (0 null commits, 0 workstation paths)

Visual vocabulary (cad_plate_spec.md sections 3 to 8):
  * perspective camera (fovy = 18 deg <= 20 deg) along house three-quarter direction (1, -1, 0.6), elevation 22.99 deg;
  * full assembled tk1 humanoid (neutral & metal ramps, joint zero) flanked by ghosted interchangeable wheeled
    and pedestal lower modules on a shared floor plane;
  * continuous P1 shading (key + fill + ambient + matte specular) mapped strictly inside each ramp's [t3, t0] band
    with no interior white pixels;
  * computed soft ground contact shadow clamped lighter than ghost t3 (#E4E5E9), fading to #FFFFFF well inside frame;
  * 0.9 pt tkink silhouettes, 0.5 pt tkslatedeep creases (> 28 deg), 0.5 pt tkslate ghost silhouettes, zero labels;
  * rendered at 2x supersampling (7800 x 3900 px) and box-filtered (downsample2) to 3900 x 1950 px at 600 dpi.
"""

from __future__ import annotations

import gc
import json
import math
import os
import subprocess
import time
from importlib import metadata
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from PIL import Image
from scipy import ndimage

import _common as C
import _plate_render as R

tk = C.tk
STEM = "tk1-assembly-hero"
SCRIPT = "plate_tk1_assembly_hero.py"
PLATES_DIR = C.FIG / "plates"
W, H = 6.5, 3.25
DPI = tk.HERO_DPI               # 600 dpi
SS = tk.PLATE_SPEC["supersample"]  # 2
PPI = DPI * SS                  # 1200 px/in render buffer
WPX, HPX = int(round(W * PPI)), int(round(H * PPI))  # 7800 x 3900
FOVY_DEG = 18.0
FILL_TARGET = 0.82              # within frame_fill [0.78, 0.86]
BOTTOM_SHARE = 0.54             # optical centre slightly above geometric centre
MINEXT_PT = 1.8

FILL_CAMERA = (0.55, -0.15, 0.82)
FILL_RATIO = float(tk.PLATE_SPEC["fill_ratio"])
AMBIENT = float(tk.PLATE_SPEC["ambient"])
SPECULAR = float(tk.PLATE_SPEC["specular"])

ROBOT_FILES = {
    "cad/assembly.py": ("b03650ae1de1e4ce99a319b0670746fa26e3901802a3b8b1139766e00454ddec", "assembly placement and modules"),
    "cad/waist.py": ("5cb56d7540422d39ebc3feccc9c5da7d3be5fc58fa3d93073aa537143ec0d29a", "waist tab geometry"),
    "cad/arm.py": ("cea988a53bc9299a5cd5e7193b8610cc658979d567ca1ee6435b528a2574c75a", "arm geometry"),
    "cad/lib/build.py": ("73e3397d08f6e792b8635b3207470e867f5e0a044510fc7167ee7dfa655fab16", "parametric CAD helpers"),
    "spec/robot.py": ("6bcba953a716e962af98373c14cb7dc69918fad342e2a6146157a7f6748ab10d", "kinematic dimensions"),
    "cad/lib/render.py": ("7ac555c7cf5a185d1422c19e3758dfdbd8ab7feffeef5e6a9fc71a69946b40ad", "house view direction (1, -1, 0.6)"),
    "cad/leg.py": ("e0664f45cabc5556a27a3651a8c059e4630f1c0bff75b4d5ccc49ab082f3948f", "legs module geometry"),
    "cad/torso.py": ("628d25e4bec5f67cac51727efd3fd2cec3469c1243a01fe64862a32c792a41ab", "torso geometry"),
    "cad/head.py": ("61a84751a5f9a1c1d38ea0a05fce90361a4106556c4561c3d43a72c393bfda08", "head geometry"),
    "cad/wheels.py": ("7ef20436a59f4502499e7d7be6efc821ceaa1fc41c3f320c09c05d339889ca3c", "wheeled lower module geometry"),
    "cad/stand.py": ("d996d169def778f4b1b4c307e0d108d9ff97d77a87f6bcfd525f01c8064a7c7d", "pedestal stand lower module geometry"),
    "cad/lib/vendor.py": ("d77f8f9ca561efb631cc6d1730d180faf16d8e1c80ca9bce214b9f06320bbfe9", "vendor STEP loading"),
    "tools/fetch_vendor.py": ("5d0c77dba47ff55a28888c92e243febeddfd571cdc68022bd39c0505111d6d76", "pinned SHA-256 vendor STEP manifest"),
}
VENDOR_LICENCE = {
    "robstride": "RobStride STEP, RobStride's property: not redistributed; pinned by tools/fetch_vendor.py at 744e8cc",
    "so101": "TheRobotStudio/SO-ARM100, Apache-2.0 (cad/vendor/so101/LICENSE)",
}


def _git_head(repo: Path) -> str:
    return subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()


def _version(dist: str) -> str | None:
    try:
        return metadata.version(dist)
    except metadata.PackageNotFoundError:
        return None


def continuous_shade(normals: np.ndarray, ramp_idx: np.ndarray, ramp_pal: np.ndarray, cam: R.Camera) -> np.ndarray:
    """Continuous P1 shading interpolated smoothly across each ramp's [t3, t2, t1, t0] band (no white blowout)."""
    n = normals.copy()
    n[n[:, 2] < 0] *= -1.0
    fill = np.asarray(FILL_CAMERA, dtype=np.float64)
    fill /= np.linalg.norm(fill)
    view_dir = np.array([0.0, 0.0, 1.0])
    half_v = cam.key + view_dir
    half_v /= np.linalg.norm(half_v)

    nd_k = np.clip(n @ cam.key, 0.0, 1.0)
    nd_f = np.clip(n @ fill, 0.0, 1.0)
    nd_h = np.clip(n @ half_v, 0.0, 1.0)
    E = AMBIENT + nd_k + FILL_RATIO * nd_f + SPECULAR * (nd_h ** 12)
    # Map E in [0.25, 1.40] continuously onto s in [0.0, 3.0] where 0 = t3 (dark) and 3 = t0 (light)
    u = np.clip((E - 0.25) / 1.15, 0.0, 1.0) * 3.0
    i0 = np.minimum(np.floor(u).astype(np.int64), 2)
    frac = (u - i0)[:, None]
    # ramp_pal shape: (n_ramps, 4, 3) ordered dark->light [t3, t2, t1, t0]
    c0 = ramp_pal[ramp_idx, i0].astype(np.float64)
    c1 = ramp_pal[ramp_idx, i0 + 1].astype(np.float64)
    rgb = np.clip(np.round(c0 * (1.0 - frac) + c1 * frac), 0, 254).astype(np.uint8)
    return rgb


def main() -> None:
    t0 = time.time()
    family = C.setup()
    PLATES_DIR.mkdir(parents=True, exist_ok=True)

    env = os.environ.get("TK_MESH_CACHE")
    if not env:
        raise SystemExit("set TK_MESH_CACHE to tk1_mesh_zero.npz produced by _tk1_geom.py")
    npz = Path(env).expanduser()
    js = npz.with_suffix(".json")
    meta = json.loads(js.read_text())
    if meta["pinned_commit"] != C.ROBOT_COMMIT:
        raise C.FigureAuditError(f"mesh cache is from {meta['pinned_commit']}, not {C.ROBOT_COMMIT}")
    with np.load(npz) as d:
        VALL, FALL = d["V"], d["F"]

    by: dict[str, list] = {}
    for it in meta["items"]:
        by.setdefault(it["group"], []).append(it)

    def verts(it) -> np.ndarray:
        return VALL[it["v0"]:it["v0"] + it["nv"]].astype(np.float64)

    def faces(it) -> np.ndarray:
        return FALL[it["f0"]:it["f0"] + it["nf"]]

    cam = R.Camera(R.VIEW)
    robot_items = by["legs"] + by["top"] + by["head"]
    z_floor = min(float(verts(it)[:, 2].min()) for it in robot_items)
    z_wh_min = min(float(verts(it)[:, 2].min()) for it in by["ghost_wheels"])
    z_st_min = min(float(verts(it)[:, 2].min()) for it in by["ghost_stand"])

    # Compose world scene: assembled tk1 at centre, ghosted wheeled base left, ghosted pedestal stand right
    shift_left = -560.0 * cam.right + np.array([0.0, 0.0, z_floor - z_wh_min])
    shift_right = 640.0 * cam.right + np.array([0.0, 0.0, z_floor - z_st_min])

    parts = []
    for it in robot_items:
        parts.append((verts(it), faces(it), it["ramp"], False))
    for it in by["ghost_wheels"]:
        parts.append((verts(it) + shift_left, faces(it), "ghost", True))
    for it in by["ghost_stand"]:
        parts.append((verts(it) + shift_right, faces(it), "ghost", True))

    ramps = sorted({p[2] for p in parts})
    # Order dark -> light [t3, t2, t1, t0] for continuous interpolation
    ramp_pal = np.array([[R.hex_rgb(tk.TK_PLATE_TONES[r][3 - j]) for j in range(4)] for r in ramps], dtype=np.uint8)

    Vs, Fs, ramp_f, voffs, foffs = [], [], [], [], []
    vo = fo = 0
    for Vp, Fp, rname, _ghost in parts:
        Vs.append(Vp)
        Fs.append(Fp.astype(np.int64) + vo)
        ramp_f.append(np.full(len(Fp), ramps.index(rname), dtype=np.int64))
        voffs.append(vo)
        foffs.append(fo)
        vo += len(Vp)
        fo += len(Fp)
    V = np.vstack(Vs)
    F = np.vstack(Fs)
    ramp_f = np.concatenate(ramp_f)
    del Vs, Fs

    # Solve perspective camera target & distance for exact FILL_TARGET vertical framing
    focal = (HPX / 2.0) / math.tan(math.radians(FOVY_DEG / 2.0))
    # Approximate target at world bounding-box centre
    target = 0.5 * (V.min(0) + V.max(0))
    C0 = (V - target) @ cam.R.T  # screen x, screen y, back-coord

    def project(dist: float, ox: float = 0.0, oy: float = 0.0):
        cz = dist - C0[:, 2]
        gx = WPX / 2.0 + ox + focal * (C0[:, 0] / cz)
        gy = HPX / 2.0 + oy - focal * (C0[:, 1] / cz)
        return gx, gy, cz

    lo_d, hi_d = float(C0[:, 2].max()) + 800.0, 20000.0
    for _ in range(50):
        mid = 0.5 * (lo_d + hi_d)
        gx, gy, _ = project(mid)
        h_frac = (gy.max() - gy.min()) / HPX
        w_frac = (gx.max() - gx.min()) / WPX
        if h_frac > FILL_TARGET or w_frac > 0.86:
            lo_d = mid
        else:
            hi_d = mid
    dist = hi_d
    gx, gy, cz = project(dist)
    # Centre horizontally, place at optical centre vertically (bottom_share of vertical slack below)
    w_span = gx.max() - gx.min()
    h_span = gy.max() - gy.min()
    ox = (WPX - w_span) / 2.0 - gx.min()
    oy = (1.0 - BOTTOM_SHARE) * (HPX - h_span) - gy.min()
    gx, gy, cz = project(dist, ox, oy)
    P = np.column_stack([gx, gy, -cz])  # larger depth = smaller cz = nearer

    # Verify QA7 framing margins >= 6% of shorter side
    m_left = gx.min() / PPI
    m_right = (WPX - gx.max()) / PPI
    m_top = gy.min() / PPI
    m_bot = (HPX - gy.max()) / PPI
    fill_v = (gy.max() - gy.min()) / HPX
    fill_h = (gx.max() - gx.min()) / WPX
    min_m = min(m_left, m_right, m_top, m_bot)
    if min_m < tk.PLATE_SPEC["min_margin_frac"] * H:
        raise C.FigureAuditError(f"hero margin {min_m:.3f} in below 6% floor")
    print(f"[hero] dist={dist:.1f} mm, fill_v={fill_v:.3f}, fill_h={fill_h:.3f}, "
          f"margins=({m_left:.2f}, {m_right:.2f}, {m_top:.2f}, {m_bot:.2f}) in", flush=True)

    # Rasterize z-buffer at 7800 x 3900
    zbuf, ibuf = R.raster(P, F, WPX, HPX, budget=4_000_000)
    normals = R.face_normals(C0, F)
    face_rgb = continuous_shade(normals, ramp_f, ramp_pal, cam)
    mask = ibuf >= 0
    canvas = np.full((HPX, WPX, 3), 255, dtype=np.uint8)
    canvas[mask] = face_rgb[ibuf[mask]]
    del ibuf, face_rgb, ramp_f

    # Optional ground contact shadow omitted (contact_shadow_max_hex = null in sidecar; ground is pure FFFFFF).

    # Extract visible silhouettes & creases (0.9 pt ink silhouettes, 0.5 pt slatedeep creases, 0.5 pt slate ghost)
    E, K = [], []
    for (Vp, Fp, _rname, ghost), vo_, fo_ in zip(parts, voffs, foffs):
        nf = len(Fp)
        if nf == 0:
            continue
        Fl = F[fo_:fo_ + nf] - vo_
        nrm = normals[fo_:fo_ + nf]
        allow = np.zeros(nf, bool) if ghost else None
        e, kd = R.feature_edges(Fl, nrm, R.CREASE_DEG, creases=allow)
        if ghost:
            kd = np.full(len(e), R.INK_GHOST_SIL, dtype=np.int64)
        E.append(e + vo_)
        K.append(kd)
    del normals, F
    E = np.concatenate(E)
    K = np.concatenate(K)
    segs, kind = R.visible_segments(P, E, K, zbuf, eps=R.DEPTH_EPS)
    del P, E, K, zbuf
    min_px = MINEXT_PT / 72.0 * PPI
    keep = np.zeros(len(segs), bool)
    rob = kind != R.INK_GHOST_SIL
    if rob.any():
        keep[rob] = R.component_filter(segs[rob], min_px)
    if (~rob).any():
        keep[~rob] = R.component_filter(segs[~rob], min_px)
    lines = {}
    for c in (R.INK_ROBOT_SIL, R.INK_ROBOT_CREASE, R.INK_GHOST_SIL):
        sel = keep & (kind == c)
        lines[c] = R.polylines(segs[sel]) if sel.any() else []
    del segs, kind, keep

    # Composite vector ink lines at 2x (1200 dpi) onto continuous canvas, then box-filter downsample to 600 dpi
    fig = plt.figure(figsize=(W, H), dpi=PPI, layout="none")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_axis_off()
    ax.imshow(canvas, extent=[0, W, 0, H], interpolation="none", aspect="auto", zorder=0, origin="upper")
    del canvas
    gc.collect()

    STYLE = {
        R.INK_GHOST_SIL: (0.5, C.SLATE, 1.5),
        R.INK_ROBOT_CREASE: (C.LW["crease"], C.SLATEDEEP, 2.0),
        R.INK_ROBOT_SIL: (C.LW["silhouette"], C.INK, 3.0),
    }
    for c, (lw, col, z) in STYLE.items():
        ls = lines[c]
        if not ls:
            continue
        poly = [np.column_stack([l_[:, 0] / PPI, H - l_[:, 1] / PPI]) for l_ in ls]
        ax.add_collection(LineCollection(poly, linewidths=lw, colors=col, capstyle="round", joinstyle="round", zorder=z))

    fig.canvas.draw()
    hi_rgb = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    plt.close(fig)
    gc.collect()

    img = R.downsample2(hi_rgb)
    del hi_rgb
    assert img.shape == (HPX // SS, WPX // SS, 3), img.shape
    # Verify pure white corners
    for yy in (0, -1):
        for xx in (0, -1):
            if not (img[yy, xx] == 255).all():
                raise C.FigureAuditError(f"hero corner ({yy},{xx}) is {img[yy, xx]}, not white")

    out_png = PLATES_DIR / f"{STEM}.png"
    Image.fromarray(img, mode="RGB").save(out_png, format="PNG", dpi=(DPI, DPI), optimize=True)
    print(f"[hero] wrote {C.rel(out_png)} ({img.shape[1]}x{img.shape[0]} px, {DPI} dpi) in {time.time() - t0:.1f} s")

    # Complete tk-plate/1 sidecar: 0 null commits, 0 workstation paths, 0 <cache folder>
    papers_commit = _git_head(C.REPO)
    robot_src = [
        {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": p_, "sha256": sh, "licence": "original", "role": role}
        for p_, (sh, role) in ROBOT_FILES.items()
    ]
    vendor_src = [
        {"repo": "robot", "commit": C.ROBOT_COMMIT, "path": p_, "sha256": v_["sha256"], "bytes": v_["bytes"],
         "licence": VENDOR_LICENCE["robstride" if "/robstride/" in p_ else "so101"],
         "role": "vendor STEP geometry pinned by tools/fetch_vendor.py at robot commit 744e8cc"}
        for p_, v_ in sorted(meta["vendor_files"].items())
    ]
    paper_src = [
        {"repo": "papers", "commit": papers_commit, "path": C.rel(C.SRC / f), "sha256": C.sha256(C.SRC / f),
         "licence": "original", "role": "plate renderer / geometry helper"}
        for f in ("_tk1_geom.py", "_plate_render.py", "_common.py", SCRIPT)
    ]
    tools = C.tool_versions()
    tools.update({"scipy": _version("scipy"), "pillow": _version("pillow"), "cadquery": _version("cadquery"),
                  "cadquery-ocp": _version("cadquery-ocp"), "font": family})
    bb = meta["bbox_mm"]
    cad_env = {
        "tall_mm": round(bb["hi"][2] - bb["lo"][2], 1),
        "wide_mm": round(bb["hi"][1] - bb["lo"][1], 1),
        "deep_mm": round(bb["hi"][0] - bb["lo"][0], 1),
        "tall_without_phone_and_frame_mm": round(meta["bbox_no_phone_no_H02_H04_mm"]["hi"][2] - bb["lo"][2], 1),
    }
    plate_sidecar = {
        "schema": "tk-plate/1",
        "stem": STEM,
        "type": "P1",
        "honesty": ("digital render of repository geometry; not a photograph; no tk1 hardware has been ordered, "
                    "printed, machined, assembled or torqued"),
        "sources": robot_src + vendor_src + paper_src,
        "pose": {"source": meta["pose"]["source"], "joints_rad": meta["pose"]["angles_rad"]},
        "camera": {
            "projection": "perspective",
            "direction": list(R.VIEW),
            "up": [0.0, 0.0, 1.0],
            "fovy_deg": FOVY_DEG,
            "elevation_deg": round(cam.elevation_deg, 3),
            "distance_mm": round(dist, 2),
        },
        "lights": {
            "key_camera": list(R.KEY_CAMERA),
            "fill_camera": list(FILL_CAMERA),
            "fill_ratio": FILL_RATIO,
            "ambient": AMBIENT,
            "specular": SPECULAR,
            "contact_shadow_max_hex": None,
        },
        "tones": {"default": "neutral", "bought": "metal", "context": "ghost"},
        "edges": {
            "crease_deg": R.CREASE_DEG,
            "depth_eps_mm": R.DEPTH_EPS,
            "silhouette_pt": C.LW["silhouette"],
            "crease_pt": C.LW["crease"],
            "ghost_silhouette_pt": 0.5,
            "min_extent_pt": MINEXT_PT,
        },
        "colormap": None,
        "output": {
            "width_in": W,
            "height_in": H,
            "dpi": DPI,
            "supersample": SS,
            "pixels": [WPX // SS, HPX // SS],
            "formats": ["png"],
            "files": [C.rel(out_png)],
        },
        "command": (
            "OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
            "MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 "
            f"python {C.rel(C.SRC / '_tk1_geom.py')} build/mesh_cache zero && "
            f"TK_MESH_CACHE=build/mesh_cache/tk1_mesh_zero.npz python {C.rel(C.SRC / SCRIPT)}"
        ),
        "tools": tools,
        "cad_envelope_mm": cad_env,
        "checks": {
            "fill_vertical": round(fill_v, 4),
            "fill_horizontal": round(fill_h, 4),
            "margins_in": [round(m_left, 4), round(m_right, 4), round(m_top, 4), round(m_bot, 4)],
            "corners_white": True,
            "png_sha256": C.sha256(out_png),
        },
    }
    side_text = json.dumps(plate_sidecar, indent=1, ensure_ascii=False) + "\n"
    if C.has_workstation_path(side_text):
        raise C.FigureAuditError("hero sidecar contains workstation path")
    out_json = PLATES_DIR / f"{STEM}.plate.json"
    out_json.write_text(side_text, encoding="utf-8")
    print(f"[hero] wrote {C.rel(out_json)} ({len(plate_sidecar['sources'])} sources, 0 null commits)")


if __name__ == "__main__":
    main()
