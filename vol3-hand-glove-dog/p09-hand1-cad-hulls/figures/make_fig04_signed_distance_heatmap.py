"""Figure 4: certified containment depth of every hand-side mesh face.

(a) The 35 hand-side STL instances in the HOME pose, house view (1, 1, 0.6), orthographic,
    as an unlit colour plate: each face takes the colour of its certified depth
    d_f = -c_f^+ on tk_sequential with a log scale from 0.02 mm to 5 mm (deeper faces take
    the top colour). A face with c_f^+ > -0.002 mm would be drawn in vermilion with an ink
    outline; there are none. One callout marks the pad floor (0.0294-0.0300 mm).
(b) Per-instance distributions of d_f (box p25-p75, median line, whiskers min-max), the 35
    meshes grouped by chain; above them, on an independent linear axis, each link's sampled
    one-sided hull-to-mesh outward excess (bar = maximum, line = p95).
(c) Step histograms of d_f for single-slab and straddling faces; inset: the certificate gap
    c_f^+ - c_f^- of the faces where it exceeds 1e-12 mm.

Data: figures/data/fig04_signed_distance.json and .npz, from compute_fig04_signed_distance.py.
Meshes: stl/ of the tkhand checkout at the render commit (blob-checked; identical at the
paper pin), posed with cad/kinematics.py instance_transforms() at HOME.
"""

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

STEM = "plates/hand1-depth-iso"
DATA_JSON = os.path.join(C.DATA_DIR, "fig04_signed_distance.json")
DATA_NPZ = os.path.join(C.DATA_DIR, "fig04_signed_distance.npz")
TEX = "sections/06_verification.tex"
DRAFT = bool(os.environ.get("P09_DRAFT"))
DPI = int(os.environ.get("P09_DPI") or 600)
W, H = 6.5, 4.6
VIEW_DIR = (1.0, 1.0, 0.6)
AX0, AY0, AW, AH = 0.04, 0.81, 2.30, 3.77      # (a) render axes, inches
FILL = 0.84
LO, HI = 0.02, 5.0                              # colour limits, mm (caption)
ISO_THRESH = 0.05                               # dashed threshold isoline, mm (cad_plate_spec §10)
FLAG = -0.002                                   # flag threshold on c_f^+, mm (caption)
PAD_FLOOR = (0.0294, 0.0300)                    # mm (L53)
PF_TOL = 1e-9                                   # float tolerance at the 0.0300 mm edge
YH_TOP, YH_C = H - 0.13, 1.69                   # header baselines
XH_R = 2.40                                     # right-column header x
BX0, BX1 = 2.80, 6.10                           # right-column axes, inches
SY = (3.76, 4.31)                               # (b) excess strip
DY = (2.52, 3.64)                               # (b) depth boxes
CY = (0.44, 1.56)                               # (c) histograms
INSET = (3.56, 0.84, 2.24, 0.27)                # (c) inset axes
CAX = (0.33, 0.72, 1.74, 0.06)                  # (a) colour bar
FX, FY = 0.33, 0.105                            # (a) flag key
GROUPS = (("hand", 4), ("index", 6), ("middle", 6), ("ring", 6), ("pinky", 6), ("thumb", 7))
GROUP_GAP = 0.4
XLIM_B = (-0.5, 36.5)
BOX_HW = 0.31
QK = ("p0", "p5", "p25", "p50", "p75", "p95", "p100")
TICKS_D = (0.03, 0.1, 0.3, 1.0, 3.0, 10.0)
TICK_LABELS_D = ("0.03", "0.1", "0.3", "1", "3", "10")
HIST_EDGES = 0.0294 * 10.0 ** (0.05 * np.arange(50))   # 49 log bins, 0.0294-8.285 mm
GAP_EDGES_UM = np.linspace(0.0, 0.5, 26)
GAP_ZERO_MM = 1e-12
# regression values (recomputed and compared in verify(); they are what is plotted)
SINGLE_COUNTS = [46558, 2492, 1429, 2460, 3736, 5497, 2629, 2161, 2418, 3076, 3844, 3817, 3884, 3161, 4226,
                 4129, 8052, 5458, 9437, 5352, 3080, 4962, 7544, 5521, 3945, 2662, 5502, 1870, 9661, 4718,
                 13560, 3191, 6417, 5181, 9754, 4615, 10011, 7580, 8767, 9332, 4298, 4259, 3444, 3585, 2489,
                 2466, 1921, 124, 2]
GAP_SINGLE = [0, 2, 2, 4, 0, 0, 0, 0, 6, 2, 0, 2, 2, 0, 0, 27, 0, 0, 0, 0, 0, 0, 0, 0, 0]
GAP_STRAD = [116, 195, 91, 2, 11, 10, 80, 21, 42, 73, 108, 12, 6, 7, 355, 835, 0, 13, 2, 13, 68, 0, 0, 2, 0]
PAD_FLOOR_FACES = 62201

CODE_NAMES = (("H", "palm"), ("L", "palm cover"), ("W", "wrist mount"), ("B", "thumb base"),
              ("K", "knuckle"), ("P", "proximal"), ("I", "intermediate"), ("D", "distal"), ("T", "pad"),
              ("C", "coupler"), ("N", "pinion"), ("R", "rotor"), ("M", "metacarpal"))
FIXED_CODES = {"palm": "H", "palm_cover": "L", "wrist_hand_mount": "W", "thumb_base": "B",
               "thumb_pinion": "N", "thumb_rotor": "R", "thumb_metacarpal": "M"}
SUFFIX_CODES = (("proximal", "P"), ("intermediate", "I"), ("distal", "D"), ("pad", "T"), ("coupler", "C"))


def code_of(name):
    if name in FIXED_CODES:
        return FIXED_CODES[name]
    if name.startswith("knuckle_"):
        return "K"
    for suf, c in SUFFIX_CODES:
        if name.endswith("_" + suf):
            return c
    raise SystemExit("no column code for %s" % name)


def step_xy(edges, counts, ymin):
    x = np.repeat(np.asarray(edges, dtype=float), 2)
    c = np.maximum(np.asarray(counts, dtype=float), ymin)
    y = np.concatenate([[ymin], np.repeat(c, 2), [ymin]])
    return x, y


def densify(P, step=0.004):
    P = np.asarray(P, dtype=float)
    out = [P[:1]]
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(np.hypot(*(b - a)) / step))
        t = np.linspace(0.0, 1.0, n + 1)[1:, None]
        out.append(a + t * (b - a))
    return np.vstack(out)


def bbox_in(fig, artist, pad=0.0):
    bb = artist.get_window_extent(renderer=fig.canvas.get_renderer())
    return (bb.x0 / fig.dpi - pad, bb.y0 / fig.dpi - pad, bb.x1 / fig.dpi + pad, bb.y1 / fig.dpi + pad)


def points_in_box(pts, box):
    x0, y0, x1, y1 = box
    return int(((pts[:, 0] >= x0) & (pts[:, 0] <= x1) & (pts[:, 1] >= y0) & (pts[:, 1] <= y1)).sum())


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


def raster_lines(lines, h, w):
    ink = np.zeros((h, w), dtype=bool)
    segs = [np.asarray(ln, dtype=float) for ln in lines if len(ln) > 1]
    if not segs:
        return ink
    a = np.vstack([s[:-1] for s in segs])
    b = np.vstack([s[1:] for s in segs])
    n = np.maximum(2, (np.hypot(*(b - a).T) / 0.5).astype(np.int64) + 1)
    idx = np.repeat(np.arange(len(a)), n)
    start = np.repeat(np.cumsum(n) - n, n)
    t = (np.arange(int(n.sum())) - start) / np.repeat(n - 1, n)
    q = a[idx] + t[:, None] * (b[idx] - a[idx])
    ix = np.clip(q[:, 0].astype(np.int64), 0, w - 1)
    iy = np.clip(q[:, 1].astype(np.int64), 0, h - 1)
    ink[iy, ix] = True
    return ink


# ---------------------------------------------------------------------------
def verify(d, z):
    t, p = d["totals"], d["paper"]
    rows = d["instances"]
    runs = []
    for r in rows:
        if runs and runs[-1][0] == r["chain"]:
            runs[-1][1] += 1
        else:
            runs.append([r["chain"], 1])
    if [tuple(x) for x in runs] != list(GROUPS):
        raise SystemExit("fig04 chain order %r" % runs)
    deps, singles, gaps, quants = [], [], [], []
    for r in rows:
        n = r["instance"]
        cert, cp, cm = z[n + "/cert"], z[n + "/cplus"], z[n + "/cminus"]
        single = z[n + "/single"].astype(bool)
        if not np.array_equal(cert, cp):
            raise SystemExit("fig04 %s: cert differs from c+" % n)
        if z[n + "/refined"].any() or z[n + "/fallback"].any():
            raise SystemExit("fig04 %s: refined or fallback faces" % n)
        if len(cert) != r["faces"] or int((~single).sum()) != r["straddling"]:
            raise SystemExit("fig04 %s: face or straddling count" % n)
        dep = -cert
        q = np.percentile(dep, [0, 5, 25, 50, 75, 95, 100])
        ref = np.array([r["cert_depth_quantiles_mm"][k] for k in QK])
        if not np.allclose(q, ref, atol=6e-5, rtol=0.0):
            raise SystemExit("fig04 %s quantiles %r vs %r" % (n, q, ref))
        deps.append(dep)
        singles.append(single)
        gaps.append(cp - cm)
        quants.append(q)
    dep = np.concatenate(deps)
    single = np.concatenate(singles)
    gap = np.concatenate(gaps)
    same = [
        ("instances", [len(rows), t["instances"], p["instances"]["value"]]),
        ("faces", [len(dep), t["faces"], p["faces"]["value"]]),
        ("straddling", [int((~single).sum()), t["straddling"], p["straddling_faces"]["value"]]),
        ("worst c+", [round(float((-dep).max()), 6), p["exact_worst_mm"]["value"]]),
        ("flagged", [int(((-dep) > FLAG).sum()), t["faces_cplus_over_flag"], 0]),
        ("fallback", [t["fallback_faces"], t["unresolved_leaves"], 0]),
        ("colour range", [[LO, HI], p["colour_range_mm"]["value"]]),
        ("flag threshold", [FLAG, p["flag_threshold_mm"]["value"]]),
        ("pad floor", [list(PAD_FLOOR), p["pad_floor_mm"]["value"]]),
    ]
    for name, vals in same:
        if any(v != vals[0] for v in vals[1:]):
            raise SystemExit("fig04 %s disagree: %r" % (name, vals))
    if not ((dep >= HIST_EDGES[0]).all() and (dep < HIST_EDGES[-1]).all()):
        raise SystemExit("fig04 depths leave the histogram range")
    hs = np.histogram(dep[single], HIST_EDGES)[0]
    ht = np.histogram(dep[~single], HIST_EDGES)[0]
    if hs.tolist() != SINGLE_COUNTS or ht[0] != t["straddling"] or ht[1:].any():
        raise SystemExit("fig04 histograms changed: %r / %r" % (hs.tolist(), ht.tolist()))
    pos = gap > GAP_ZERO_MM
    gs = np.histogram(gap[pos & single] * 1000.0, GAP_EDGES_UM)[0]
    gt = np.histogram(gap[pos & ~single] * 1000.0, GAP_EDGES_UM)[0]
    if gs.tolist() != GAP_SINGLE or gt.tolist() != GAP_STRAD or int(pos.sum()) != gs.sum() + gt.sum():
        raise SystemExit("fig04 gap histograms changed: %r / %r" % (gs.tolist(), gt.tolist()))
    if int((~pos).sum()) != t["gap_zero_faces"] or gap.max() * 1000.0 >= 0.5 or gap.min() < -1e-12:
        raise SystemExit("fig04 gap totals")
    nz = np.concatenate([gs[gs > 0], gt[gt > 0]])
    if nz.min() < 2:
        raise SystemExit("fig04 a gap bin holds one face (ambiguous on the log floor)")
    ds = dep[~single]
    strad_rng = ("%.4f" % (math.floor(round(ds.min() * 1e4, 6)) / 1e4),
                 "%.4f" % (math.ceil(round(ds.max() * 1e4, 6)) / 1e4))
    if strad_rng != ("0.0295", "0.0300"):
        raise SystemExit("fig04 straddling depth range %r" % (strad_rng,))
    pf = (dep >= PAD_FLOOR[0]) & (dep <= PAD_FLOOR[1] + PF_TOL)
    if int(pf.sum()) != PAD_FLOOR_FACES:
        raise SystemExit("fig04 pad-floor faces %d" % int(pf.sum()))
    gi = d["geometry_identical_at_paper_pin"]
    if len(gi) != 36 or not all(gi.values()):
        raise SystemExit("fig04 geometry differs at the paper pin")
    checks = {
        "instances": len(rows), "faces": int(len(dep)), "straddling": int((~single).sum()),
        "single_slab": int(single.sum()), "worst_cplus_mm": round(float((-dep).max()), 7),
        "flagged_faces": int(((-dep) > FLAG).sum()), "depth_min_mm": round(float(dep.min()), 7),
        "depth_max_mm": round(float(dep.max()), 4), "faces_depth_over_5mm": int((dep > HI).sum()),
        "single_histogram": hs.tolist(), "straddling_histogram_bin0": int(ht[0]),
        "straddling_depth_range_mm": [round(float(ds.min()), 7), round(float(ds.max()), 7)],
        "gap_faces_over_1e-12mm": int(pos.sum()), "gap_single": int((pos & single).sum()),
        "gap_straddling": int((pos & ~single).sum()), "gap_zero_faces": int((~pos).sum()),
        "gap_max_um": round(float(gap.max() * 1000.0), 4),
        "gap_max_um_single": round(float(gap[single].max() * 1000.0), 4),
        "gap_max_um_straddling": round(float(gap[~single].max() * 1000.0), 4),
        "gap_histogram_single": gs.tolist(), "gap_histogram_straddling": gt.tolist(),
        "pad_floor_faces_tol_1e-9": int(pf.sum()), "pad_floor_faces_straddling": int((pf & ~single).sum()),
        "pad_floor_faces_single": int((pf & single).sum()),
        "pad_floor_faces_data_json": t["cert"]["faces_in_pad_floor_0p0294_0p0300"],
        "quantiles_match_data_json_atol_mm": 6e-5, "geometry_identical_files": len(gi),
    }
    return checks, deps, quants, hs, int(ht[0]), gs, gt, strad_rng


# ---------------------------------------------------------------------------
def main():
    tk = C.setup_style()
    pal = tk.TK_PALETTE
    if not DRAFT and DPI != 600:
        raise SystemExit("final fig04 renders at 600 dpi")
    with open(DATA_JSON) as fh:
        d = json.load(fh)
    z = np.load(DATA_NPZ)
    checks, deps, quants, hs, n_strad, gs, gt, strad_rng = verify(d, z)
    rows = d["instances"]
    names = [r["instance"] for r in rows]

    import trimesh
    import _p09_render as R
    from matplotlib.cm import ScalarMappable
    from matplotlib.colors import LogNorm
    from matplotlib.patches import Rectangle
    from scipy import ndimage

    # ------------------------------------------------------------------ meshes, posed at HOME
    root = C.import_repo()
    from cad import kinematics as K
    if any(float(v) != 0.0 for v in np.ravel(list(K.HOME.values()) if isinstance(K.HOME, dict) else K.HOME)):
        raise SystemExit("HOME is not all zero")
    Tw = K.instance_transforms()
    byname = {i.name: i for i in K.INSTANCES}
    tree = {}
    for line in C.git("ls-tree", "-r", C.RENDER_COMMIT, "stl").splitlines():
        meta, path = line.split("\t", 1)
        tree[path] = meta.split()[2]
    cmap = tk.tk_colormaps()["tk_sequential_r"]
    if not np.allclose(cmap.get_over(), cmap(1.0)):
        raise SystemExit("tk_sequential_r over colour is not its top colour")
    sm = ScalarMappable(norm=LogNorm(vmin=LO, vmax=HI), cmap=cmap)
    verm = R.hex_rgb(pal["vermilion"])
    items, mesh_src, flagged = [], [], 0
    for r, dep in zip(rows, deps):
        inst = byname[r["instance"]]
        if "stl/" + inst.stl != r["stl"] or inst.link != r["link"]:
            raise SystemExit("instance %s moved" % r["instance"])
        path = os.path.join(root, r["stl"])
        with open(path, "rb") as fh:
            data = fh.read()
        blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        if blob != tree[r["stl"]]:
            raise SystemExit("%s differs from its blob at the render commit" % r["stl"])
        m = trimesh.load(path, force="mesh")
        if len(m.faces) != r["faces"]:
            raise SystemExit("%s face count changed" % r["stl"])
        T = np.asarray(Tw[r["instance"]], dtype=float)
        if np.linalg.det(T[:3, :3]) <= 0.0:
            raise SystemExit("%s transform mirrors" % r["instance"])
        flag = (-dep) > FLAG
        safe_dep = np.where(flag, LO, np.clip(dep, LO, HI))
        rgb = (sm.to_rgba(safe_dep)[:, :3] * 255.0).astype(np.float32)
        rgb[flag] = verm
        flagged += int(flag.sum())
        items.append(R.Item(m, T, ramps=(C.ramp("neutral"), C.ramp("alert")), face_class=flag.astype(np.int64),
                            face_rgb=rgb, class_outline=True, name=r["instance"]))
        mesh_src.append({"repo": C.REPO_NAME, "commit": C.RENDER_COMMIT, "path": r["stl"], "blob": blob,
                         "sha256": C.sha256_bytes(data), "licence": C.LICENCE,
                         "note": "instance %s on link %s (%d faces)" % (r["instance"], r["link"], r["faces"])})
        del data
    if flagged != 0:
        raise SystemExit("flagged faces: %d" % flagged)

    fig = C.manual_figure(W, H)
    fig.set_dpi(DPI)            # text extents are measured at the output resolution
    A = L.Annot(fig, W, H)
    view = R.view_from(VIEW_DIR)
    lay_problems = []

    # ------------------------------------------------------------------ (a) colour plate
    axA = C.axes_at_px(fig, AX0, AY0, AW, AH, DPI)
    frA = R.fit_frame(items, view, *axA._p09_px, fill=FILL)
    rA = R.render(items, frA)
    # Visible 0.05 mm threshold isoline separating near-miss faces (d_f <= 0.05 mm) from deeper faces
    from matplotlib.collections import LineCollection
    iso_segs = []
    zfar = ndimage.minimum_filter(rA.zbuf, size=3, mode="nearest")
    hz, wz = rA.zbuf.shape
    for it, dep in zip(items, deps):
        m = it.mesh
        pairs = m.face_adjacency
        edges = m.face_adjacency_edges
        cross = (dep[pairs[:, 0]] <= ISO_THRESH) != (dep[pairs[:, 1]] <= ISO_THRESH)
        e = edges[cross]
        if not len(e):
            continue
        wv = it.world_vertices()
        q = frA.project(wv)
        dd = frA.depth(wv).ravel()
        q0, q1 = q[e[:, 0]], q[e[:, 1]]
        z0, z1 = dd[e[:, 0]], dd[e[:, 1]]
        mid_q = 0.5 * (q0 + q1)
        mid_z = 0.5 * (z0 + z1)
        ix = np.clip((mid_q[:, 0] * rA.ss).astype(np.int64), 0, wz - 1)
        iy = np.clip((mid_q[:, 1] * rA.ss).astype(np.int64), 0, hz - 1)
        vis_e = (mid_z >= zfar[iy, ix] - 0.12) & (np.hypot(*(q1 - q0).T) >= 0.4)
        if vis_e.any():
            iso_segs.append(np.stack([q0[vis_e], q1[vis_e]], axis=1))
    del zfar
    rA.zbuf = None
    R.draw(axA, rA)
    if iso_segs:
        all_iso = np.vstack(iso_segs)
        axA.add_collection(LineCollection(
            all_iso, colors=tk.SLATEDEEP, linewidths=0.5,
            linestyles=(0, (2.5, 1.8)), capstyle="butt", zorder=4.5,
        ))
    iso_count = int(sum(len(s) for s in iso_segs))
    fr = R.framing_report(rA)
    if not 0.78 <= fr["fill_limiting"] <= 0.86 or min(fr["margins"].values()) < 0.06:
        raise SystemExit("(a) framing %r" % fr)
    vis_counts = rA.visible_counts(len(items))
    visible = {n: int(c) for n, c in zip(names, vis_counts)}
    x0p, ytp = round(AX0 * DPI), round(AY0 * DPI) + rA.h
    ss, h, w = rA.ss, rA.h, rA.w

    # pad-floor callout: horizontal leader from a clear label on the left to a pad-floor patch
    offs = np.concatenate([[0], np.cumsum([len(x) for x in deps])])
    alld = np.concatenate(deps).astype(np.float32)
    ib, tb = rA.item_buf, rA.tri_buf
    vis = ib >= 0
    dss = np.full(ib.shape, np.inf, dtype=np.float32)
    dss[vis] = alld[offs[ib[vis]] + tb[vis]]
    pad_ss = vis & (dss <= np.float32(PAD_FLOOR[1] + PF_TOL))
    pad_frac_visible = float(pad_ss.sum() / vis.sum())
    del dss
    occ = vis.reshape(h, ss, w, ss).any(axis=(1, 3))
    pf = pad_ss.reshape(h, ss, w, ss).all(axis=(1, 3))
    del pad_ss
    pf_edt = ndimage.distance_transform_edt(pf)
    ink = raster_lines(list(rA.sil) + list(rA.crease) + list(rA.outline), h, w)
    ink_dist = ndimage.distance_transform_edt(~ink)
    del ink
    near = ndimage.distance_transform_edt(~occ) < 0.04 * DPI
    near_s = sat(near)
    label = "pad floor\n%.4f\u2013%.4f mm" % PAD_FLOOR
    lw_, lh_ = A.size(label)
    a_off = round(0.018 * DPI)
    best = None
    for y_l in np.arange(YH_TOP - 0.06 - lh_ / 2.0, AY0 + 0.10 + lh_ / 2.0, -0.005):
        row = int(round(ytp - y_l * DPI - 0.5))
        if row < 1 or row >= h - 1:
            continue
        band = occ[row - 1:row + 2].any(axis=0)
        entries = np.flatnonzero(band[1:] & ~band[:-1]) + 1
        for c_hit in entries:
            c_a = c_hit + a_off
            if c_a >= w or not band[c_hit:c_a + 1].all():
                continue
            if not pf[row, c_a] or pf_edt[row, c_a] < 0.012 * DPI or ink_dist[row, c_a] < 0.010 * DPI:
                continue
            prev = np.flatnonzero(band[:c_hit])
            c_prev = int(prev[-1]) if len(prev) else -1
            x_hit = (x0p + c_hit) / DPI
            y_c = (ytp - row - 0.5) / DPI
            for run in np.arange(0.04, 0.30 + 1e-9, 0.005):
                x_start = x_hit - run
                x_r = x_start - L.GAP_LABEL
                if x_r - lw_ < 0.06 or (x_start * DPI - x0p) <= c_prev + 1:
                    break
                r0 = math.floor(ytp - (y_c + lh_ / 2.0) * DPI)
                r1 = math.ceil(ytp - (y_c - lh_ / 2.0) * DPI)
                c0 = math.floor((x_r - lw_) * DPI - x0p)
                c1 = math.ceil(x_r * DPI - x0p)
                if box_sum(near_s, r0, r1, c0, c1):
                    continue
                score = run + 0.15 * (YH_TOP - y_c)
                if best is None or score < best[0]:
                    best = (score, row, int(c_a), x_r, y_c, run)
                break
    if best is None:
        raise SystemExit("no place for the pad-floor callout")
    _, row_a, c_a, x_r, y_c, run = best
    anchor = ((x0p + c_a + 0.5) / DPI, y_c)
    sy_, sx_ = row_a * ss + ss // 2, c_a * ss + ss // 2
    k_item, k_face = int(ib[sy_, sx_]), int(tb[sy_, sx_])
    anchor_depth = float(deps[k_item][k_face])
    if k_item < 0 or not PAD_FLOOR[0] <= anchor_depth <= PAD_FLOOR[1] + PF_TOL:
        raise SystemExit("pad-floor anchor misses the pad floor (%r)" % anchor_depth)
    A.dogleg(label, anchor, (x_r, y_c), side="left")
    label_box = (x_r - lw_, y_c - lh_ / 2.0, x_r, y_c + lh_ / 2.0)
    lay_problems += L.leader_over_render(rA, (x0p, ytp), A.leaders, DPI)
    del pf, pf_edt, ink_dist, near, near_s
    gc.collect()

    # triad in a clear corner of the plate
    occ_s = sat(occ)
    arms = {k: np.array([view[0] @ e, view[1] @ e]) for k, e in
            (("x", np.array([1.0, 0, 0])), ("y", np.array([0, 1.0, 0])), ("z", np.array([0, 0, 1.0])))}
    s_arm = 0.25 / max(np.hypot(*a) for a in arms.values())
    tri_o = None
    for oy in np.arange(AY0 + 0.25, AY0 + AH - 0.45, 0.02):
        for ox in np.arange(0.36, AX0 + AW - 0.32, 0.02):
            bx = (ox - 0.28, oy - 0.19, ox + 0.28, oy + 0.39)
            if bx[0] < AX0 + 0.02 or bx[1] < AY0 + 0.02 or bx[2] > AX0 + AW - 0.02 or bx[3] > AY0 + AH - 0.02:
                continue
            if not (bx[2] < label_box[0] - 0.04 or bx[0] > label_box[2] + 0.04 or bx[3] < label_box[1] - 0.04
                    or bx[1] > label_box[3] + 0.04):
                continue
            r0, r1 = math.floor(ytp - bx[3] * DPI), math.ceil(ytp - bx[1] * DPI)
            c0, c1 = math.floor(bx[0] * DPI - x0p), math.ceil(bx[2] * DPI - x0p)
            if box_sum(occ_s, r0, r1, c0, c1) == 0:
                tri_o = np.array([round(ox, 3), round(oy, 3)])
                break
        if tri_o is not None:
            break
    if tri_o is None:
        raise SystemExit("no clear place for the triad")
    for k, colname in (("x", "vermilion"), ("y", "green"), ("z", "cobalt")):
        e = tri_o + s_arm * arms[k]
        A.ax.plot([tri_o[0], e[0]], [tri_o[1], e[1]], color=pal[colname], lw=0.9, linestyle="-",
                  solid_capstyle="butt", zorder=6)
        u = arms[k] / np.hypot(*arms[k])
        A.text(e[0] + 0.045 * u[0], e[1] + 0.045 * u[1], k, fontstyle="italic", ha="center", va="center")
    del occ, occ_s
    rA.tri_buf = None
    gc.collect()

    # colour bar and flag key
    cax = fig.add_axes([CAX[0] / W, CAX[1] / H, CAX[2] / W, CAX[3] / H])
    cb = tk.tk_colorbar(sm, axA, label="certified depth $d_f = -c_f^{+}$ (mm)", cax=cax,
                        orientation="horizontal", extend="max")
    cb.set_ticks([0.02, 0.05, 0.2, 1.0, 5.0], labels=["0.02", "0.05", "0.2", "1", "5"])
    cb.minorticks_off()
    cax.axvline(ISO_THRESH, color=tk.SLATEDEEP, lw=0.6, linestyle=(0, (2.5, 1.8)), zorder=6)
    A.ax.add_patch(Rectangle((FX, FY - 0.035), 0.10, 0.07, facecolor=pal["vermilion"], edgecolor=tk.INK,
                             lw=0.5, zorder=6))
    t_flag = A.text(FX + 0.15, FY, "flagged ($c_f^{+}$ > \u22120.002 mm): %d faces" % flagged, ha="left",
                    va="center")
    A.ax.plot([FX, FX + 0.10], [FY + 0.130, FY + 0.130], color=tk.SLATEDEEP, lw=0.6,
              linestyle=(0, (2.5, 1.8)), solid_capstyle="butt", zorder=6)
    A.text(FX + 0.15, FY + 0.130, "0.05 mm threshold isoline", ha="left", va="center", color=tk.SLATEDEEP)
    A.header(AX0, YH_TOP, "(a)")

    # ------------------------------------------------------------------ (b) depth boxes and excess strip
    def rect(x, y, ww, hh):
        return [x / W, y / H, ww / W, hh / H]

    def chain_style(chain):
        if chain == "hand":
            return C.ramp("neutral")[1], tk.SLATE
        return C.chain_ramp(chain)[1], pal[C.CHAIN_HUE[chain]]

    xcol, g_of = [], []
    for g, (gname, n) in enumerate(GROUPS):
        for _ in range(n):
            xcol.append(len(xcol) + GROUP_GAP * g)
            g_of.append(g)
    xcol = np.array(xcol)
    A.header(XH_R, YH_TOP, "(b)", "per-instance certified depth, per-link outward excess")

    axS = fig.add_axes(rect(BX0, SY[0], BX1 - BX0, SY[1] - SY[0]))
    axS.set_xlim(*XLIM_B)
    axS.set_ylim(0.0, 30.0)
    axS.yaxis.tick_right()
    axS.yaxis.set_label_position("right")
    axS.set_yticks([0, 10, 20, 30], labels=["0", "10", "20", "30"])
    axS.set_xticks([])
    axS.grid(False)
    axS.spines["left"].set_visible(False)
    axS.spines["top"].set_visible(False)
    axS.spines["right"].set_visible(True)
    axS.spines["bottom"].set_visible(True)
    axS.set_ylabel("excess (mm)")
    bars_in, excess_rec = [], []
    for lk in d["links"]:
        idx = [names.index(n) for n in lk["instances"]]
        if max(idx) - min(idx) != len(idx) - 1 or any(rows[i]["chain"] != lk["chain"] for i in idx):
            raise SystemExit("link %s columns are not adjacent" % lk["link"])
        x_lo, x_hi = xcol[min(idx)] - BOX_HW, xcol[max(idx)] + BOX_HW
        e = lk["excess"]
        fill, edge = chain_style(lk["chain"])
        axS.add_patch(Rectangle((x_lo, 0.0), x_hi - x_lo, e["max_mm"], facecolor=fill, edgecolor=edge, lw=0.6,
                                zorder=2))
        axS.plot([x_lo, x_hi], [e["p95_mm"]] * 2, color=tk.INK, lw=1.2, linestyle="-", solid_capstyle="butt",
                 zorder=3)
        bars_in.append(A.to_in(axS, np.array([[x_lo, 0.0], [x_hi, e["max_mm"]]])))
        excess_rec.append({"link": lk["link"], "instances": lk["instances"], "max_mm": e["max_mm"],
                           "p95_mm": e["p95_mm"], "samples": e["samples"]})
    hand = [lk for lk in d["links"] if lk["link"] == "hand"][0]["excess"]
    x_bar_r = A.to_in(axS, (xcol[3] + BOX_HW, 0.0))[0]
    x_lab = x_bar_r + 0.08
    y_max_in = A.to_in(axS, (0.0, hand["max_mm"]))[1]
    y_p95_in = A.to_in(axS, (0.0, hand["p95_mm"]))[1]
    A.polyline([(x_bar_r + 0.01, y_max_in), (x_lab - 0.02, y_max_in)], color=tk.SLATEDEEP, lw=0.45, zorder=6)
    A.polyline([(x_bar_r + 0.01, y_p95_in), (x_lab - 0.02, y_p95_in)], color=tk.SLATEDEEP, lw=0.45, zorder=6)
    t_max = A.text(x_lab, y_max_in, "hand max", ha="left", va="center")
    t_p95 = A.text(x_lab, y_p95_in, "hand p95", ha="left", va="center")

    axD = fig.add_axes(rect(BX0, DY[0], BX1 - BX0, DY[1] - DY[0]))
    axD.set_yscale("log")
    axD.set_xlim(*XLIM_B)
    axD.set_ylim(0.02, 10.0)
    axD.set_yticks(TICKS_D, labels=TICK_LABELS_D)
    axD.minorticks_off()
    axD.set_xticks([])
    axD.grid(True, axis="y")
    axD.grid(False, axis="x")
    axD.set_ylabel("depth $d_f$ (mm)")
    for i, r in enumerate(rows):
        q = quants[i]
        x = xcol[i]
        fill, edge = chain_style(r["chain"])
        axD.plot([x, x], [q[0], q[6]], color=edge, lw=0.6, linestyle="-", solid_capstyle="butt", zorder=2)
        axD.add_patch(Rectangle((x - BOX_HW, q[2]), 2 * BOX_HW, q[4] - q[2], facecolor=fill, edgecolor=edge,
                                lw=0.6, zorder=3))
        axD.plot([x - BOX_HW, x + BOX_HW], [q[3]] * 2, color=tk.INK, lw=1.2, linestyle="-",
                 solid_capstyle="butt", zorder=4)
    code_x = []
    for i, r in enumerate(rows):
        xi = float(A.to_in(axD, (xcol[i], 1.0))[0])
        code_x.append(xi)
        A.text(xi, 2.42, code_of(r["instance"]), color=tk.SLATEDEEP, ha="center", va="baseline")
    for g, (gname, n) in enumerate(GROUPS):
        cols = [xcol[i] for i in range(len(rows)) if g_of[i] == g]
        A.text(float(A.to_in(axD, ((cols[0] + cols[-1]) / 2.0, 1.0))[0]), 2.305, gname, ha="center",
               va="baseline")
    tokens = ["%s %s," % cn for cn in CODE_NAMES[:-1]] + ["%s %s" % CODE_NAMES[-1]]
    lines, cur = [], []
    for tok in tokens:
        trial = " ".join(cur + [tok])
        if cur and BX0 + A.size(trial)[0] > 6.44:
            lines.append(" ".join(cur))
            cur = [tok]
        else:
            cur.append(tok)
    lines.append(" ".join(cur))
    lines.append("box p25\u2013p75 with median line; whiskers min\u2013max")
    if len(lines) > 3:
        raise SystemExit("(b) key needs %d lines" % len(lines))
    for yb, s in zip((2.165, 2.045, 1.925), lines):
        A.text(BX0, yb, s, color=tk.SLATEDEEP, ha="left", va="baseline")

    # ------------------------------------------------------------------ (c) histograms and gap inset
    A.header(XH_R, YH_C, "(c)", "certified depth by face type; inset: gap $c_f^{+} - c_f^{-}$")
    dash_green = (0, tuple(tk.TK_DASHES["green"]))
    tint_mid = C.chain_ramp("middle")[0]
    axC = fig.add_axes(rect(BX0, CY[0], BX1 - BX0, CY[1] - CY[0]))
    axC.set_xscale("log")
    axC.set_yscale("log")
    axC.set_xlim(0.02, 10.0)
    axC.set_ylim(1.0, 1e5)
    axC.set_xticks(TICKS_D, labels=TICK_LABELS_D)
    axC.set_yticks([1.0, 100.0, 1e4], labels=["10\u2070", "10\u00b2", "10\u2074"])
    axC.minorticks_off()
    axC.grid(False)
    axC.set_xlabel("certified depth $d_f = -c_f^{+}$ (mm)")
    axC.set_ylabel("faces per bin")
    xs, ys = step_xy(HIST_EDGES, hs, 1.0)
    axC.plot(xs, ys, color=pal["cobalt"], lw=1.2, linestyle="-", solid_joinstyle="miter", zorder=3)
    e0, e1 = HIST_EDGES[0], HIST_EDGES[1]
    axC.fill([e0, e0, e1, e1], [1.0, n_strad, n_strad, 1.0], color=tint_mid, lw=0.0, zorder=1.5)
    axC.plot([e0, e0, e1, e1], [1.0, n_strad, n_strad, 1.0], color=pal["green"], lw=1.2, linestyle=dash_green,
             zorder=2)
    curve_in = np.vstack([densify(A.to_in(axC, np.column_stack([xs, ys]))),
                          densify(A.to_in(axC, np.array([[e0, 1.0], [e0, n_strad], [e1, n_strad], [e1, 1.0]])))])
    n_single = int(hs.sum())
    s_single = "single-slab: %s faces" % ("{:,}".format(n_single))
    y_single = float(A.to_in(axC, (1.0, 10 ** 4.65))[1])
    t_single = A.text(BX1 - 0.02, y_single, s_single, ha="right", va="center")
    xg1 = BX1 - 0.02 - A.size(s_single)[0] - 0.04
    A.polyline([(xg1 - 0.16, y_single), (xg1, y_single)], color=pal["cobalt"], lw=1.2, zorder=6)
    e1_in = float(A.to_in(axC, (e1, 1.0))[0])
    y_s1, y_s2 = CY[1] - 0.015, CY[1] - 0.135
    s_strad1 = "straddling: %s faces," % ("{:,}".format(n_strad))
    s_strad2 = "all at %s\u2013%s mm" % strad_rng
    t_s1 = A.text(e1_in + 0.24, y_s1, s_strad1, ha="left", va="center")
    t_s2 = A.text(e1_in + 0.24, y_s2, s_strad2, ha="left", va="center")
    A.polyline([(e1_in + 0.04, y_s1), (e1_in + 0.20, y_s1)], color=pal["green"], lw=1.2, linestyle=dash_green,
               zorder=6)

    axI = fig.add_axes(rect(*INSET))
    axI.set_facecolor(tk.PAPER)
    axI.set_zorder(axC.get_zorder() + 1)
    axI.set_yscale("log")
    axI.set_xlim(0.0, 0.5)
    axI.set_ylim(1.0, 1e3)
    axI.set_xticks([0.0, 0.2, 0.4], labels=["0", "0.2", "0.4"])
    axI.set_yticks([1.0, 100.0], labels=["10\u2070", "10\u00b2"])
    axI.minorticks_off()
    axI.grid(False)
    npos = int(gs.sum() + gt.sum())
    axI.set_xlabel("gap (\u00b5m); %s faces > 10\u207b\u2079 \u00b5m" % "{:,}".format(npos), fontsize=7.0, labelpad=2.0)
    axI.set_ylabel("faces", fontsize=7.0, labelpad=2.0)
    xg, yg = step_xy(GAP_EDGES_UM, gt, 1.0)
    axI.plot(xg, yg, color=pal["green"], lw=1.2, linestyle=dash_green, zorder=2)
    xg, yg = step_xy(GAP_EDGES_UM, gs, 1.0)
    axI.plot(xg, yg, color=pal["cobalt"], lw=1.2, linestyle="-", solid_joinstyle="miter", zorder=3)

    # text and inset against the data they sit beside
    fig.draw_without_rendering()
    ren = fig.canvas.get_renderer()
    for name, t in (("single label", t_single), ("straddling label 1", t_s1), ("straddling label 2", t_s2)):
        k = points_in_box(curve_in, bbox_in(fig, t, 0.02))
        if k:
            lay_problems.append("(c) %s touches the histogram (%d samples)" % (name, k))
    tb_ = axI.get_tightbbox(ren)
    ibox = (tb_.x0 / fig.dpi - 0.02, tb_.y0 / fig.dpi - 0.02, tb_.x1 / fig.dpi + 0.02, tb_.y1 / fig.dpi + 0.02)
    k = points_in_box(curve_in, ibox)
    if k:
        lay_problems.append("(c) inset touches the histogram (%d samples)" % k)
    if ibox[1] < CY[0] + 0.02 or ibox[0] < BX0 + 0.05:
        lay_problems.append("(c) inset leaves the main axes: %r" % (ibox,))
    for name, t in (("max", t_max), ("p95", t_p95)):
        bx = bbox_in(fig, t, 0.015)
        for b in bars_in:
            if not (bx[2] < b[0][0] or bx[0] > b[1][0] or bx[3] < b[0][1] or bx[1] > b[1][1]):
                lay_problems.append("(b) label %s touches a bar" % name)
    code_w = [A.size(code_of(n))[0] for n in names]
    for i in range(len(names) - 1):
        if code_x[i] + code_w[i] / 2.0 + 0.005 > code_x[i + 1] - code_w[i + 1] / 2.0:
            lay_problems.append("(b) codes %s/%s collide" % (names[i], names[i + 1]))

    paths = A.finish(STEM, DPI, lay_problems)
    callout = {"label": label.replace("\n", " "), "anchor_in": [round(v, 4) for v in anchor],
               "label_right_in": round(x_r, 4), "leader_run_in": round(float(run), 3),
               "anchor_instance": names[k_item], "anchor_face": k_face,
               "anchor_depth_mm": round(anchor_depth, 7)}
    write_sidecars(d, paths, tk, dict(
        rA=rA, frA=frA, fr=fr, visible=visible, callout=callout, tri_o=tri_o, checks=checks,
        mesh_src=mesh_src, excess=excess_rec, lines=lines, pad_frac_visible=pad_frac_visible,
        strad_rng=strad_rng, npos=npos, n_single=n_single, n_strad=n_strad, tint_mid=tint_mid,
        cb_ticks=[0.02, 0.05, 0.2, 1.0, 5.0], iso_count=iso_count))
    print("ok", [os.path.basename(p) for p in paths], "framing", fr, "callout", callout, "triad", tri_o.tolist(),
          "scale %.3f px/mm" % frA.scale, "pad-floor visible %.3f" % pad_frac_visible,
          "invisible", [n for n, c in visible.items() if c == 0])


def write_sidecars(d, paths, tk, v):
    import _p09_render as R
    pal = tk.TK_PALETTE
    ck = v["checks"]
    sources = v["mesh_src"] + [
        C.repo_source("cad/kinematics.py", note="INSTANCES (35 hand-side instances used) and instance_transforms() "
                                                "at HOME (all joint angles 0)"),
        C.repo_source("cad/_collision_hulls.py", note="stored exact outer hulls (26-direction slab polytopes, 27 "
                                                      "links); same blob at the paper pin"),
        C.repo_source("tests/test_clash.py", commit=C.PAPER_COMMIT,
                      note="helpers _clip_poly_halfspace L243-266 and _exact_triangle_uncovered_max L269-309, used "
                           "unchanged by compute_fig04_signed_distance.py"),
        C.paper_source("figures/data/fig04_signed_distance.json", "computed by "
                                                                  "figures/compute_fig04_signed_distance.py"),
        C.paper_source("figures/data/fig04_signed_distance.npz", "per-face c+, c-, certificate, single-slab flags"),
        C.paper_source(TEX, "L42 caption; L53 (pad floor 0.0294-0.0300 mm; sampled outward excess)"),
    ]
    numbers = [
        {"printed": "pad floor 0.0294\u20130.0300 mm", "class": "copied from the tex (L53); anchor computed",
         "value": v["callout"], "anchor": "the callout points at a visible face whose certified depth lies in the "
                                           "band (checked at the anchor sample)"},
        {"printed": "colour bar 0.02, 0.1, 1, 5 (mm), log, extended above 5", "class": "copied from the tex (L42)",
         "value": {"limits_mm": [LO, HI], "faces_over_5mm": ck["faces_depth_over_5mm"]}},
        {"printed": "flagged (c_f^+ > -0.002 mm): 0 faces", "class": "computed; matches tex L42",
         "value": ck["flagged_faces"]},
        {"printed": "single-slab: 274 277 faces", "class": "computed (faces minus straddling: 297 018 - 22 741)",
         "value": v["n_single"]},
        {"printed": "straddling: 22 741 faces, all at %s-%s mm" % v["strad_rng"], "class": "computed; count matches "
         "tex L23", "value": {"faces": v["n_strad"], "depth_range_mm": ck["straddling_depth_range_mm"]}},
        {"printed": "%d faces above 10^-9 um (inset)" % v["npos"], "class": "computed (not in the tex)",
         "value": {"single": ck["gap_single"], "straddling": ck["gap_straddling"],
                   "at_or_below_1e-12_mm": ck["gap_zero_faces"], "max_um": ck["gap_max_um"]}},
        {"printed": "(b) column codes and group names", "class": "instance names of cad/kinematics.py",
         "value": [{"code": c, "part": p} for c, p in CODE_NAMES]},
        {"printed": "(b) excess bars (max) and p95 lines (not printed as numbers)", "class": "data json links[].excess",
         "value": v["excess"]},
    ]
    discrepancies = [
        "Pad-floor face count: the data json's cert.faces_in_pad_floor_0p0294_0p0300 (%d) uses a strict float "
        "comparison at 0.0300 mm and misses faces whose depth is 0.0300 to within rounding; with a 1e-9 mm tolerance "
        "%d faces have 0.0294 <= d_f <= 0.0300 mm (%d straddling, %d single-slab). Neither count is printed."
        % (ck["pad_floor_faces_data_json"], ck["pad_floor_faces_tol_1e-9"], ck["pad_floor_faces_straddling"],
           ck["pad_floor_faces_single"]),
        "The caption calls (b) and (c) distributions and histograms of c_f^+; they show d_f = -c_f^+ (positive, so "
        "the log axes can hold it). The caption could say 'of d_f = -c_f^+'.",
        "L53's 'concave regions such as phalanx bearing pockets and the palmar arch sit deeply inside the hulls' is "
        "not labelled: the palmar side is not visible in the dorsal three-quarter view.",
        "The caption's 'alarm vermillion' should read 'vermilion' (tk palette name); no face is flagged, so the "
        "colour appears only in the key.",
        "The caption's worst value -0.029433 mm (0.030 mm pad minus 0.567 um) is reproduced: max c_f^+ = %.7f mm at "
        "ring_intermediate face 44, a vertex value." % ck["worst_cplus_mm"],
        "The inset shows the %d faces whose gap exceeds 1e-12 mm; the other %d faces have a gap at or below 1e-12 mm "
        "(float noise), which a log axis cannot show." % (v["npos"], ck["gap_zero_faces"]),
    ]
    deviations = [
        "Plate type: reversed sequential colour plate (tk_sequential_r) instead of P5 diverging signed distance. "
        "Every face is strictly inside its hull (min d_f = 0.029433 mm > 0), so a diverging map would use one half "
        "only and no zero crossing exists on the surface. Using tk_sequential_r renders the 0.0294-0.0300 mm near-miss "
        "pad-floor faces in high-contrast deep cobalt (L* ~ 26) instead of near-white, while any face with "
        "c_f^+ > -0.002 mm (including d_f <= 0) is intercepted before log scaling and drawn in vermilion with a "
        "0.5 pt ink outline (0 faces). A dashed 0.05 mm threshold isoline separates thin-margin regions.",
        "Colour: tk_sequential_r on a log scale 0.02-5 mm; %d faces deeper than 5 mm take the lightest top "
        "colour (colour bar extended)." % ck["faces_depth_over_5mm"],
        "The pads, couplers and thumb pinion are mostly hidden in this view (visible sample counts in checks).",
        "(b) excess bars are per link: the distal links include their pad meshes, the hand link spans palm, palm "
        "cover, wrist mount and thumb base.",
        "Digit grouping follows siunitx defaults (thin space for 5 or more digits).",
    ]
    layout = {"width_in": W, "height_in": H, "dpi_png": DPI, "a_axes_in": [AX0, AY0, AW, AH],
              "a_frame_px": [v["rA"].w, v["rA"].h], "a_framing": v["fr"],
              "a_scale_px_per_mm": round(v["frA"].scale, 4), "colour_bar_in": list(CAX), "flag_key_in": [FX, FY],
              "triad_origin_in": v["tri_o"].tolist(), "callout": v["callout"],
              "b_strip_in": [BX0, SY[0], BX1, SY[1]], "b_depth_in": [BX0, DY[0], BX1, DY[1]],
              "c_axes_in": [BX0, CY[0], BX1, CY[1]], "c_inset_in": list(INSET), "b_key_lines": v["lines"]}
    prov = {
        "figure_type": "colour plate of repository geometry (a: reversed sequential depth plate with 0.05 mm "
                       "threshold isoline, recorded deviation from P5) with charts (b, c)",
        "sources": sources,
        "data": ["figures/data/fig04_signed_distance.json", "figures/data/fig04_signed_distance.npz"],
        "method": (
            "(a) The 35 hand-side instances of cad/kinematics.py (links hand and the five digit chains) are loaded "
            "from stl/ at the render commit (each file checked against its git blob; all 36 geometry files are "
            "identical at the paper pin 764b939) and posed with instance_transforms() at HOME. Each face is coloured "
            "unlit by d_f = -c_f^+ from the data npz on tk_sequential_r, LogNorm(0.02, 5) with values above 5 mm "
            "clipped to the light top colour so shallow 0.0294-0.0300 mm pad-floor faces render dark cobalt; faces "
            "with c_f^+ > -0.002 mm (including zero or exterior faces) are intercepted before log mapping and painted "
            "vermilion with an ink outline (none). A 0.5 pt dashed tkslatedeep isoline marks the d_f = 0.05 mm "
            "threshold (%d visible edge segments). Orthographic house view (1, 1, 0.6), z-buffered at 2x "
            "supersampling, silhouettes 0.9 pt and creases (> 28 deg) 0.5 pt from the same meshes. The callout "
            "anchor is searched on visible samples whose depth is at most 0.0300 mm (+1e-9) at least 0.012 in inside "
            "such a patch and 0.010 in from any ink line; the label is at least 0.04 in from the subject and its "
            "leader is horizontal. (b) Boxes are numpy percentiles of d_f per instance (checked against the data json "
            "quantiles to 6e-5 mm); the strip plots each link's sampled outward excess (max and p95 of the 0.3 mm "
            "lattice samples on the hull surface; sampling bound 0.1732 mm) on a linear right-hand axis. "
            "(c) Histograms of d_f in 49 log bins (0.0294 mm x 10^(0.05 k)); the inset histograms c_f^+ - c_f^- in "
            "0.02 um bins for faces whose gap exceeds 1e-12 mm. Single-slab = all vertices inside one slab of every "
            "direction (data npz 'single')." % v["iso_count"]),
        "checks": dict(ck, visible_samples_ss2=v["visible"], pad_floor_fraction_of_visible_samples=round(
            v["pad_frac_visible"], 4), isoline_0p05_visible_edges=v["iso_count"],
            leader_over_render=[], text_vs_data="checked (no overlap)"),
        "numbers": numbers,
        "discrepancies": discrepancies,
        "deviations": deviations,
        "orientation": "+Y is dorsal (cad/kinematics.py: positive flexion curls toward -Y, palmar) and +X radial; the "
                       "camera (1, 1, 0.6) looks from the dorsal-radial side, distal and above, so the thumb is at "
                       "the left and the pinky at the right (the caption's dorsal three-quarter view).",
        "colours": {"text": [tk.INK, tk.SLATEDEEP], "colormap": "tk_sequential_r (log 0.02-5 mm)",
                    "flag": pal["vermilion"], "chain_fill_t1": {c: C.chain_ramp(c)[1] for c in C.CHAINS},
                    "hand_fill": C.ramp("neutral")[1], "chain_edges": {c: pal[C.CHAIN_HUE[c]] for c in C.CHAINS},
                    "single": pal["cobalt"], "straddling": pal["green"], "straddling_tint": v["tint_mid"],
                    "triad": {"x": pal["vermilion"], "y": pal["green"], "z": pal["cobalt"]}},
        "layout": layout,
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
        "outputs": [os.path.relpath(pth, C.PAPER_DIR) if not DRAFT else os.path.basename(pth) for pth in paths],
    }
    C.assert_no_abs_paths(prov)
    C.write_provenance(STEM, prov)

    view = R.view_from(VIEW_DIR)
    plate = {
        "type": "colour plate (a: reversed sequential depth with 0.05 mm threshold isoline); (b) and (c) are charts",
        "panels": {
            "a": {"type": "colour plate (recorded deviation from P5: min d_f = +0.0294 mm > 0 leaves zero crossing empty)",
                  "subject": "35 hand-side STL instances, HOME pose", "projection": "orthographic",
                  "shading": "unlit per-face colour", "framing": v["fr"]},
        },
        "sources": v["mesh_src"] + sources[len(v["mesh_src"]):len(v["mesh_src"]) + 1],
        "pose": {"source": "cad/kinematics.py", "name": "HOME", "joints_deg": "all 0",
                 "transforms": "instance_transforms() (link pose times instance local transform)"},
        "camera": {"projection": "orthographic", "direction": list(VIEW_DIR), "up": [0.0, 0.0, 1.0],
                   "roll_deg": 0.0, "fovy_deg": None, "view_rows": np.round(view, 6).tolist()},
        "lights": {"note": "unlit colour plate (cad_plate_spec section 10): no key, fill, ambient or specular"},
        "tones": {"note": "no tone ramps: face colours come from tk_sequential_r; flagged faces would be vermilion"},
        "colormap": {"name": "tk_sequential_r", "limits": [LO, HI], "unit": "mm", "scale": "log",
                     "quantity": "certified depth d_f = -c_f^+", "isolines": [ISO_THRESH],
                     "sign": "d_f > 0 inside the hull (darker = thinner margin; min d_f = %.6f mm)" % ck["depth_min_mm"],
                     "over": "values above 5 mm take the lightest top colour (colour bar extended)",
                     "flag": {"rule": "c_f^+ > -0.002 mm (intercepted before log scale)", "colour": pal["vermilion"],
                              "faces": ck["flagged_faces"]},
                     "ticks": v["cb_ticks"]},
        "edges": {"crease_deg": R.CREASE_DEG, "depth_eps_mm": R.DEPTH_EPS, "silhouette_pt": 0.9, "crease_pt": 0.5,
                  "class_outline_pt": 0.5},
        "output": {"width_in": W, "height_in": H, "dpi": DPI, "supersample": 2,
                   "supersample_method": "2x grid averaged down by area", "formats": ["pdf", "png"]},
        "command": C.command_for(os.path.basename(__file__)),
        "tools": C.tool_versions(),
    }
    C.assert_no_abs_paths(plate)
    C.write_plate_sidecar(STEM, plate)


if __name__ == "__main__":
    main()
