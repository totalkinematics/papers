"""Signature plate of hand1: palmar and dorsal principal orthographic views (P2).

Per cad_plate_spec.md section 14 (hand1):
  * palmar (-Y) and dorsal (+Y) principal views side by side at one common true scale;
  * all 70 printable instances of the 55 committed STL files posed at HOME;
  * four posterised house tones (neutral palm/wrist/forearm, L*-matched digit chain
    ramps), 0.9 pt tkink silhouettes, 0.5 pt tkslatedeep creases (> 28 deg);
  * round-value 100 mm scale bar (15-25% of plate width) at lower right;
  * 4.6 in text-measure width, delivered as figures/plates/hand1-palmar-dorsal-front.pdf.
"""

from __future__ import annotations

import gc
import hashlib
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import _p09_common as C  # noqa: E402
import _p09_layout as L  # noqa: E402
import _p09_render as R  # noqa: E402

STEM = "plates/hand1-palmar-dorsal-front"
W, H = 4.6, 3.90
DPI = 600
SS = 2
FILL = 0.84
SCALE_MM = 200.0
VIEWS = (
    ("palmar", (0.0, -1.0, 0.0)),
    ("dorsal", (0.0, 1.0, 0.0)),
)


def ramp_of(stl: str):
    g = stl.split("/")[0]
    return C.chain_ramp(g) if g in C.CHAINS else C.ramp("neutral")


def load_assembled():
    import trimesh
    root = C.import_repo()
    from cad import kinematics as K
    if any(float(v) != 0.0 for v in K.HOME.values()) or len(K.HOME) != 18:
        raise SystemExit("HOME is not 18 zero joint angles")
    rows = C.git_show(C.RENDER_COMMIT, "stl/manifest.csv").decode().replace("\r", "").strip().splitlines()
    head = rows[0].split(",")
    man = [dict(zip(head, r.split(","))) for r in rows[1:]]
    qty = {m["file"]: int(m["qty"]) for m in man}
    mat = {m["file"]: m["material"] for m in man}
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
        if blob != tree[rel] or C.git_blob(C.PAPER_COMMIT, rel) != blob:
            raise SystemExit("%s differs between render commit and paper pin" % rel)
        m = trimesh.load(os.path.join(root, rel), force="mesh")
        meshes[stl] = m
        mesh_src.append({
            "repo": C.REPO_NAME,
            "commit": C.RENDER_COMMIT,
            "path": rel,
            "blob": blob,
            "sha256": C.sha256_bytes(data),
            "licence": C.LICENCE,
            "note": "%d print(s), %s, %d faces; identical at paper pin 764b939"
                    % (qty[stl], mat[stl], len(m.faces)),
        })
    Ti = K.instance_transforms(K.HOME)
    items = [
        R.Item(
            mesh=meshes[inst.stl],
            T=np.asarray(Ti[inst.name], dtype=np.float64),
            ramps=(ramp_of(inst.stl),),
            name=inst.name,
            creases=True,
            pixel_normals=True,
        )
        for inst in K.INSTANCES
    ]
    return items, mesh_src


def main():
    tk = C.setup_style()
    items, mesh_src = load_assembled()
    views = {name: R.view_from(vdir) for name, vdir in VIEWS}
    boxes = {name: R.bbox_cam(items, vw) for name, vw in views.items()}
    spans = {name: hi - lo for name, (lo, hi) in boxes.items()}
    max_h_mm = max(float(sp[1]) for sp in spans.values())
    max_w_mm = max(float(sp[0]) for sp in spans.values())

    # Common true scale: subject height fills FILL of the panel frame height
    y_bot = 0.36
    fh = H - y_bot - 0.10
    s_in = FILL * fh / max_h_mm
    scale_px = s_in * DPI
    bar_w = SCALE_MM * s_in
    if not 0.15 <= bar_w / W <= 0.25:
        raise SystemExit("scale bar %.3f in is %.1f%% of plate width (must be 15-25%%)" % (bar_w, 100.0 * bar_w / W))

    fw = max_w_mm * s_in / 0.76
    gap = 0.36
    x_start = 0.45
    rects = {
        "palmar": (round(x_start, 4), round(y_bot, 4), round(fw, 4), round(fh, 4)),
        "dorsal": (round(x_start + fw + gap, 4), round(y_bot, 4), round(fw, 4), round(fh, 4)),
    }

    fig = C.manual_figure(W, H)
    fig.set_dpi(DPI)
    A = L.Annot(fig, W, H)
    framing = {}
    lay_problems = []

    for name, _ in VIEWS:
        x0, y0, ww, hh = rects[name]
        ax = C.axes_at_px(fig, x0, y0, ww, hh, DPI)
        w_px, h_px = ax._p09_px
        lo, hi = boxes[name]
        ctr = 0.5 * (lo + hi)
        fr = R.Frame(
            view=views[name],
            w=w_px,
            h=h_px,
            scale=scale_px,
            origin=np.array([ctr[0] - 0.5 * w_px / scale_px, ctr[1] + 0.5 * h_px / scale_px]),
        )
        r = R.render(items, fr, ss=SS)
        r.zbuf = None
        r.tri_buf = None
        R.draw(ax, r)
        fl = R.framing_report(r)
        framing[name] = fl
        occ_px = (r.item_buf >= 0).reshape(r.h, r.ss, r.w, r.ss).any(axis=(1, 3))
        if not (r.rgb[~occ_px] == 255).all():
            lay_problems.append("%s ground is not pure white" % name)
        r.item_buf = None
        if not 0.78 <= fl["fill_limiting"] <= 0.86 or min(fl["margins"].values()) < 0.06:
            lay_problems.append("%s framing %r" % (name, fl))
        A.text(x0 + ww / 2.0, 0.14, name, fs=8.0, color=tk.INK, ha="center", va="baseline")
        gc.collect()

    # Scale bar at lower right, inside the margin (cad_plate_spec §9)
    A.scalebar(W - 0.16 - bar_w, W - 0.16, 0.22, "%.0f mm" % SCALE_MM)

    paths = A.finish(STEM, DPI, lay_problems)
    sources = mesh_src + [
        C.repo_source("stl/manifest.csv", note="55 files, 70 printable instances; identical at 764b939"),
        C.repo_source("cad/kinematics.py", note="HOME pose (all 18 joints 0 deg) and instance_transforms()"),
    ]
    plate = {
        "schema": "tk-plate/1",
        "stem": os.path.basename(STEM),
        "type": "P2",
        "honesty": "digital render of repository geometry; not a photograph",
        "sources": sources,
        "pose": {"source": "cad/kinematics.py", "name": "HOME", "joints_deg": "all 0"},
        "camera": {
            "projection": "orthographic",
            "views": {
                "palmar": {"direction": [0.0, -1.0, 0.0], "up": [0.0, 0.0, 1.0]},
                "dorsal": {"direction": [0.0, 1.0, 0.0], "up": [0.0, 0.0, 1.0]},
            },
            "fovy_deg": None,
            "common_scale_in_per_mm": round(s_in, 6),
        },
        "tones": {
            "default": "neutral (palm, Cardan wrist, forearm)",
            "digits": "L*-matched chain ramps (index=cobalt, middle=green, ring=mauve, pinky=sky, thumb=amber)",
        },
        "framing": framing,
        "scale_bar_mm": SCALE_MM,
        "output": {
            "width_in": W, "height_in": H, "dpi": DPI, "supersample": SS,
            "supersample_method": "2x grid averaged down by area", "formats": ["pdf", "png"],
        },
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
    }
    C.assert_no_abs_paths(plate)
    C.write_plate_sidecar(STEM, plate)

    prov = {
        "figure_type": "P2 signature plate: palmar and dorsal principal views at one common scale with scale bar",
        "sources": sources,
        "framing": framing,
        "scale_in_per_mm": round(s_in, 6),
        "scale_bar_mm": SCALE_MM,
        "scale_bar_width_frac": round(bar_w / W, 4),
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(p, C.PAPER_DIR) for p in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)
    print("ok", [os.path.basename(p) for p in paths], "framing", framing, "bar_frac %.3f" % (bar_w / W))


if __name__ == "__main__":
    main()
