"""fig10 print-set contact sheet: every committed dog1 STL at one scale in the house iso view (an
orthographic three-quarter view), with its print status from docs/assembly.md.

This is a digital render of the committed STLs at the pinned dog1 commit, made with the house plate
renderer (_plate.py): orthographic house iso view, four posterised neutral tones under the key light,
vector outlines and a white ground. No dog1 part has been ordered, printed, machined or assembled.

Layout follows cad_plate_spec section 8 for contact sheets:
* one camera-plane scale for every part, stated once (in the key);
* views share baselines, and whitespace separates them; there are no boxes, rules or hatching;
* parts run in the order of the print table in docs/assembly.md.

Each part has a 7 pt label under it: its exact STL stem, plus " xn" when more than one is printed. A
status dot sits before the label. It is filled bluish green when docs/assembly.md clears the part to
print and hollow when the document holds it.

Row breaks come from a dynamic programme over the fixed order. It minimises the sheet height, plus a
cost for ragged rows and for breaks inside a print-table group. Every row is justified to the content
width, and the key closes the last row. The scale is the largest round ratio whose sheet stays within
the height cap.
"""
import sys

sys.dont_write_bytecode = True

import math  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402

import numpy as np  # noqa: E402
from matplotlib import text as mtext  # noqa: E402

import _common as C  # noqa: E402
import _plate as PL  # noqa: E402

STEM = "fig10_print_set"
SCRIPT = "fig10_print_set.py"
DPI = C.tk.HERO_DPI
W = int(round(C.tk.WIDE_WIDTH_IN * DPI))
PT = DPI / 72.0                 # canvas px per point
DEBUG = bool(os.environ.get("FIG10_DEBUG"))
DOC = "docs/assembly.md"

RATIOS = (8, 10, 12, 15, 20)    # candidate drawing scales 1:N at the native 6.5 in width
H_MAX_IN = 5.5                  # height cap for the sheet
FILL = 0.84                     # content fill of each dimension (house band 0.78 to 0.86)
TOP_SHARE = 0.45                # share of the vertical margin above the content: a little above centre
PAD = 10                        # px of white around each part inside its render box
FS = C.FS["tick"]               # 7 pt, the house size for dense labels
DOT_R = 2.0                     # status dot radius, pt
DOT_GAP = 2.0                   # dot to text, pt
EDGE_CLEARED = 0.4              # ink edge of the filled dot, pt
EDGE_HELD = 0.8                 # slatedeep edge of the hollow dot, pt
LABEL_GAP = 4.0                 # lowest outline of a row to the label ascent line, pt
ROW_GAP = 12.0                  # label descent line to the highest outline of the next row, pt
GUTTER = 9.0                    # minimum gap between cells in a row, pt
KEY_GAP = 18.0                  # minimum gap between the last part cell and the key, pt
KEY_LINE = 1.3                  # key line pitch, in font sizes
LAMBDA = 600.0                  # px: weight of the squared row slack (fraction of the content width)
KAPPA = 120.0                   # px: cost of a row break inside a print-table group
CLEAR_PT = 2.0                  # label and key clearance from every part outline, checked after drawing
HS = 0.5 * C.LW["silhouette"] * PT   # silhouette half width, px


def debug(*args):
    if DEBUG:
        print(*args, file=sys.stderr)


def jsonable(x):
    """Plain Python types for the sidecar (numpy scalars and arrays, tuples)."""
    if isinstance(x, dict):
        return {str(k): jsonable(val) for k, val in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(val) for val in x]
    if isinstance(x, np.ndarray):
        return [jsonable(val) for val in x.tolist()]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return round(float(x), 6)
    return x


# --------------------------------------------------------------------------- sources
def print_table():
    """Groups of the print table in docs/assembly.md, in order: [(group, line, [(part, qty), ...])]."""
    lines = C.pinned_text(DOC).split("\n")
    head = C.find_line(DOC, "| Group | Parts (qty) | Material |")
    groups = []
    for k in range(head + 1, len(lines) + 1):
        row = lines[k - 1]
        if not row.startswith("|"):
            break
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if set(cells[0]) <= set("-: "):
            continue
        names = re.findall(r"`([a-z0-9_]+)`", cells[1])
        each = re.search(r"\((\d+) each\)\s*$", cells[1])
        if each:
            qty = {n: int(each.group(1)) for n in names}
        else:
            qty = {m.group(1): int(m.group(2)) for m in re.finditer(r"`([a-z0-9_]+)`\s*\((\d+)\)", cells[1])}
        if not names or set(qty) != set(names):
            raise AssertionError("cannot read the quantities in %s" % C.cite(DOC, k))
        groups.append((cells[0], k, [(n, qty[n]) for n in names]))
    return head, groups


def cleared_from_doc():
    """Parts named between "**Safe to print now**" and the first "**Hold**", and that line range."""
    start = C.find_line(DOC, "**Safe to print now**")
    stop = C.find_line(DOC, "**Hold**", start)
    block = "\n".join(C.pinned_text(DOC).split("\n")[start - 1:stop])
    block = block.split("**Safe to print now**", 1)[1].split("**Hold**", 1)[0]
    return set(re.findall(r"`([a-z0-9_]+)`", block)), (start, stop)


# --------------------------------------------------------------------------- text metrics
def text_metrics(strings):
    """Width, ascent and descent (canvas px at DPI) of each string at FS, from the Agg renderer."""
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(C.tk.WIDE_WIDTH_IN, 1.0), dpi=DPI)
    renderer = fig.canvas.get_renderer()
    base = 0.5 * fig.bbox.height
    out = {}
    for s in strings:
        t = fig.text(0.0, 0.5, s, fontsize=FS, ha="left", va="baseline")
        bb = t.get_window_extent(renderer)
        out[s] = (float(bb.width), float(bb.y1 - base), float(base - bb.y0))
        t.remove()
    plt.close(fig)
    return out


def x_height_px():
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    import matplotlib
    prop = FontProperties(family=matplotlib.rcParams["font.family"], size=FS)
    return float(TextPath((0.0, 0.0), "x", size=FS, prop=prop).get_extents().y1) * PT


# --------------------------------------------------------------------------- layout
def dot_extent():
    return 2.0 * (DOT_R + 0.5 * EDGE_HELD) * PT


def pack(parts, s, metrics, key):
    """Row breaks and row heights at scale `s` (px per camera mm). Returns a dict with the rows (lists
    of part indices), each row's height, the content height and the cost terms."""
    g, n = GUTTER * PT, len(parts)
    cw = [max(p["du"] * s + 2.0 * HS, p["group_w"]) for p in parts]
    vh = [p["dv"] * s + 2.0 * HS for p in parts]
    asc, desc = metrics["asc"], metrics["desc"]
    width_avail = W * FILL

    def row(i, j):
        last = j == n
        width = sum(cw[i:j]) + g * (j - i - 1) + ((KEY_GAP * PT + key["w"]) if last else 0.0)
        above = max(vh[i:j]) + LABEL_GAP * PT + asc
        if last:
            above = max(above, key["above"])
        return width, above, above + desc

    best = [math.inf] * (n + 1)
    arg = [None] * (n + 1)
    best[0] = 0.0
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            width, above, height = row(i, j)
            if width > width_avail:
                if j - i > 1:
                    break
                raise AssertionError("%s does not fit the content width" % parts[i]["name"])
            slack = (width_avail - width) / width_avail
            brk = KAPPA if (i > 0 and parts[i]["group"] == parts[i - 1]["group"]) else 0.0
            cost = best[i] + height + (ROW_GAP * PT if i > 0 else 0.0) + LAMBDA * slack ** 2 + brk
            if cost < best[j] - 1e-9:
                best[j], arg[j] = cost, i
    if not math.isfinite(best[n]):
        raise AssertionError("no feasible packing at %.4f px/mm" % s)
    rows, j = [], n
    while j > 0:
        i = arg[j]
        rows.insert(0, list(range(i, j)))
        j = i
    heights = [row(r[0], r[-1] + 1)[2] for r in rows]
    content = sum(heights) + ROW_GAP * PT * (len(rows) - 1)
    return {"rows": rows, "heights": heights, "content_h": content, "cost": best[n], "cell_w": cw,
            "vis_h": vh}


# --------------------------------------------------------------------------- drawing helpers
def draw_dot(ax, xy, cleared):
    if cleared:
        face, edge, ew = C.P["green"], C.P["ink"], EDGE_CLEARED
    else:
        face, edge, ew = C.P["paper"], C.P["slatedeep"], EDGE_HELD
    ax.plot([xy[0]], [xy[1]], linestyle="none", marker="o", markersize=2.0 * DOT_R, markerfacecolor=face,
            markeredgecolor=edge, markeredgewidth=ew, zorder=6, clip_on=False)


def canvas_bbox(fig, renderer, artist):
    bb = mtext.Text.get_window_extent(artist, renderer)
    k = DPI / fig.dpi
    fh = fig.bbox.height
    return (bb.x0 * k, (fh - bb.y1) * k, bb.x1 * k, (fh - bb.y0) * k)


def rect_gap(r, q):
    """Gap between two rectangles (x0, y0, x1, y1); negative when they overlap."""
    dx = max(q[0] - r[2], r[0] - q[2])
    dy = max(q[1] - r[3], r[1] - q[3])
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return math.hypot(max(dx, 0.0), max(dy, 0.0))


def union(rects):
    return (min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects),
            max(r[3] for r in rects))


# --------------------------------------------------------------------------- figure
def main():
    C.style()

    # ---- parts, quantities and status, cross-checked between the pinned docs and the extracted CSV
    head, groups = print_table()
    order = [(grp, line, name, qty) for grp, line, items in groups for name, qty in items]
    csv_rows = {r["part"]: r for r in C.read_csv(C.DATA_DIR / "fig10_printset.csv")}
    names = [o[2] for o in order]
    if len(names) != len(set(names)) or set(names) != set(csv_rows):
        raise AssertionError("the print table and fig10_printset.csv list different parts")
    for _, _, name, qty in order:
        if int(csv_rows[name]["qty"]) != qty:
            raise AssertionError("quantity of %s differs between the print table and the CSV" % name)
    summary = C.read_json(C.DATA_DIR / "extract_summary.json")["fig10"]
    cleared, clear_lines = cleared_from_doc()
    if cleared != {n for n, r in csv_rows.items() if r["cleared"] == "1"} or sorted(cleared) != summary["cleared"]:
        raise AssertionError("cleared parts differ between docs/assembly.md, the CSV and the summary")
    if len(names) != summary["parts"] or sum(o[3] for o in order) != summary["qty"]:
        raise AssertionError("part or print counts differ from the extract summary")
    for name in names:
        rec = PL.stl_source(name)
        if rec["path"] != csv_rows[name]["stl"] or rec["sha256"] != csv_rows[name]["stl_sha256"]:
            raise AssertionError("stl/%s.stl differs from the CSV record" % name)
    cite_clear = "%s:%d-%d" % (C.cite(DOC), clear_lines[0], clear_lines[1])
    if cite_clear != summary["cleared_citation"]:
        raise AssertionError("cleared-to-print citation moved: %s vs %s" % (cite_clear, summary["cleared_citation"]))

    # ---- labels and their metrics
    labels = [name if qty == 1 else "%s \u00d7%d" % (name, qty) for _, _, name, qty in order]
    key_lines = ["cleared to print", "held"]
    scale_lines = {N: "all parts at one scale, 1:%d" % N for N in RATIOS}
    tm = text_metrics(labels + key_lines + list(scale_lines.values()))
    asc = max(v[1] for v in tm.values())
    desc = max(v[2] for v in tm.values())
    metrics = {"asc": asc, "desc": desc}
    xh = x_height_px()
    dot_w = dot_extent()
    gap = DOT_GAP * PT
    pitch = KEY_LINE * FS * PT

    parts = []
    for (grp, line, name, qty), lab in zip(order, labels):
        cam = PL.stl(name).vertices @ PL.ISO.T
        lo, hi = cam[:, :2].min(axis=0), cam[:, :2].max(axis=0)
        parts.append({"name": name, "qty": qty, "group": grp, "table_line": line, "cleared": name in cleared,
                      "label": lab, "text_w": tm[lab][0], "group_w": dot_w + gap + tm[lab][0],
                      "window": (float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])),
                      "du": float(hi[0] - lo[0]), "dv": float(hi[1] - lo[1])})

    # ---- scale: the largest round ratio whose sheet fits the height cap
    trials = {}
    for N in RATIOS:
        s = DPI / (25.4 * N)
        key = {"w": max(dot_w + gap + tm[key_lines[0]][0], dot_w + gap + tm[key_lines[1]][0],
                        tm[scale_lines[N]][0]),
               "above": 2.0 * pitch + asc}
        res = pack(parts, s, metrics, key)
        H = int(math.ceil(res["content_h"] / FILL))
        trials[N] = (s, key, res, H)
        debug("1:%d  %.4f px/mm  rows %d  content %.0f px  H %d px = %.3f in  cost %.0f"
              % (N, s, len(res["rows"]), res["content_h"], H, H / DPI, res["cost"]))
        for r, h in zip(res["rows"], res["heights"]):
            used = sum(res["cell_w"][i] for i in r) + GUTTER * PT * (len(r) - 1)
            debug("    h %4.0f  used %4.0f  %s" % (h, used, ", ".join(parts[i]["name"] for i in r)))
    fits = [N for N in RATIOS if trials[N][3] <= H_MAX_IN * DPI]
    if not fits:
        raise AssertionError("no candidate scale fits the %.1f in height cap" % H_MAX_IN)
    N = min(fits)
    s, key, res, H = trials[N]
    rows, heights = res["rows"], res["heights"]
    cw, vh = res["cell_w"], res["vis_h"]
    CW = W * FILL
    x_left = 0.5 * (W - CW)
    y = TOP_SHARE * (H - res["content_h"])

    # ---- positions: justified rows, parts bottom-aligned on each row's baseline
    place = {}
    key_pos = None
    row_info = []
    for k, (r, h) in enumerate(zip(rows, heights)):
        last = k == len(rows) - 1
        used = sum(cw[i] for i in r) + GUTTER * PT * (len(r) - 1)
        if last:
            used += KEY_GAP * PT + key["w"]
            extra = (CW - used) / len(r)
        else:
            extra = (CW - used) / (len(r) - 1) if len(r) > 1 else 0.0
        band = max(vh[i] for i in r)
        above = band + LABEL_GAP * PT + asc
        if last:
            above = max(above, key["above"])
        baseline = y + above                       # label baseline of the row
        fill_bottom = baseline - asc - LABEL_GAP * PT - HS
        x = x_left if (len(r) > 1 or last) else x_left + 0.5 * (CW - cw[r[0]])
        for i in r:
            place[i] = {"cx": x + 0.5 * cw[i], "fill_bottom": fill_bottom, "baseline": baseline, "row": k}
            x += cw[i] + GUTTER * PT + extra
        if last:   # x is one gutter past the last part cell; the key gap takes the same extra share
            key_pos = {"x": x - GUTTER * PT + KEY_GAP * PT, "baseline": baseline}
        row_info.append({"parts": [parts[i]["name"] for i in r], "top_px": round(y, 2),
                         "label_baseline_px": round(baseline, 2), "height_px": round(h, 2),
                         "gutter_px": round(GUTTER * PT + extra, 2)})
        y += h + ROW_GAP * PT
    if abs(key_pos["x"] + key["w"] - (x_left + CW)) > 0.5:
        raise AssertionError("the key does not close the last row at the content edge")

    # ---- renders
    panels = []
    for i, p in enumerate(parts):
        pw, ph = p["du"] * s, p["dv"] * s
        bw, bh = int(math.ceil(pw)) + 2 * PAD, int(math.ceil(ph)) + 2 * PAD
        x0 = int(round(place[i]["cx"] - 0.5 * bw))
        y0 = int(round(place[i]["fill_bottom"] - 0.5 * ph - 0.5 * bh))
        if x0 < 0 or y0 < 0 or x0 + bw > W or y0 + bh > H:
            raise AssertionError("%s falls off the canvas" % p["name"])
        item = PL.Item(PL.stl(p["name"]), PL.pose(), "neutral", p["name"], "stl/%s.stl" % p["name"])
        panels.append(PL.Panel([item], PL.ISO, (x0, y0, bw, bh), scale=s, lift=0.0, window=p["window"],
                               cull_dense=True, dpi=DPI))
    renders = [PL.render(pn) for pn in panels]
    canvas = PL.compose(renders, (W, H))
    fig, ax = PL.plate_figure(canvas, DPI)
    fig.set_dpi(DPI)    # measure text in the checks at the output resolution, as the layout did
    for rr in renders:
        PL.draw_lines(ax, rr)

    # ---- labels with status dots
    artists = []
    for i, p in enumerate(parts):
        left = place[i]["cx"] - 0.5 * p["group_w"]
        yb = place[i]["baseline"]
        dot_xy = (left + 0.5 * dot_w, yb - 0.5 * xh)
        draw_dot(ax, dot_xy, p["cleared"])
        t = ax.text(left + dot_w + gap, yb, p["label"], fontsize=FS, color=C.P["ink"], ha="left",
                    va="baseline", zorder=6, clip_on=False)
        artists.append((i, t, dot_xy))

    # ---- key: two status lines and the scale, last line on the last row's label baseline
    kx, kb = key_pos["x"], key_pos["baseline"]
    key_art = []
    for j, (txt, status) in enumerate(((key_lines[0], True), (key_lines[1], False))):
        yb = kb - (2 - j) * pitch
        draw_dot(ax, (kx + 0.5 * dot_w, yb - 0.5 * xh), status)
        key_art.append(ax.text(kx + dot_w + gap, yb, txt, fontsize=FS, color=C.P["ink"], ha="left",
                               va="baseline", zorder=6, clip_on=False))
    key_art.append(ax.text(kx, kb, scale_lines[N], fontsize=FS, color=C.P["slatedeep"], ha="left",
                           va="baseline", zorder=6, clip_on=False))

    # ---- checks on the drawn result
    renderer = fig.canvas.get_renderer()
    clear = CLEAR_PT * PT
    part_rects = [tuple(rr.stats["bbox_px"]) for rr in renders]
    label_rects = []
    for i, t, dot_xy in artists:
        tb = canvas_bbox(fig, renderer, t)
        rad = (DOT_R + 0.5 * EDGE_HELD) * PT
        label_rects.append((min(tb[0], dot_xy[0] - rad), min(tb[1], dot_xy[1] - rad), tb[2],
                            max(tb[3], dot_xy[1] + rad)))
    key_rect = union([canvas_bbox(fig, renderer, t) for t in key_art]
                     + [(kx, kb - 2 * pitch - 0.5 * xh - DOT_R * PT, kx + dot_w, kb - pitch - 0.5 * xh + DOT_R * PT)])
    for a in range(len(parts)):
        bottom = place[a]["fill_bottom"] + HS
        if abs(part_rects[a][3] - bottom) > 1.5:
            raise AssertionError("%s is off its row baseline by %.2f px" % (parts[a]["name"], part_rects[a][3] - bottom))
        for b in range(a + 1, len(parts)):
            if rect_gap(part_rects[a], part_rects[b]) < GUTTER * PT - 1.0:
                raise AssertionError("%s and %s are closer than the gutter" % (parts[a]["name"], parts[b]["name"]))
            if rect_gap(label_rects[a], label_rects[b]) < GUTTER * PT - 1.0:
                raise AssertionError("labels of %s and %s are too close" % (parts[a]["name"], parts[b]["name"]))
        for b in range(len(parts)):
            if rect_gap(label_rects[a], part_rects[b]) < clear:
                raise AssertionError("label of %s is within %.1f pt of %s" % (parts[a]["name"], CLEAR_PT, parts[b]["name"]))
        if rect_gap(key_rect, part_rects[a]) < clear or rect_gap(key_rect, label_rects[a]) < GUTTER * PT - 1.0:
            raise AssertionError("the key crowds %s" % parts[a]["name"])
    content = union(part_rects + label_rects + [key_rect])
    fill_w, fill_h = (content[2] - content[0]) / W, (content[3] - content[1]) / H
    margins = [content[0], W - content[2], content[1], H - content[3]]
    min_margin = min(margins) / min(W, H)
    lo, hi = C.tk.PLATE_SPEC["frame_fill"]
    if not (lo <= max(fill_w, fill_h) <= hi) or min_margin < C.tk.PLATE_SPEC["min_margin_frac"]:
        raise AssertionError("framing outside the house band: fill %.3f x %.3f, margin %.3f"
                             % (fill_w, fill_h, min_margin))
    centre_offset = ((H / 2) - 0.5 * (content[1] + content[3])) / H
    if centre_offset < 0:
        raise AssertionError("the content sits below the centre")
    debug("fill %.4f x %.4f  margins %s  centre offset %.4f" % (fill_w, fill_h, [round(float(m), 1) for m in margins],
                                                                 centre_offset))

    report = C.save(fig, STEM, dpi=DPI)

    # ---- sidecar
    tol = summary["stl_tolerance"]
    exp = "cad/export_all.py"
    find = C.find_line
    iso = np.asarray(C.tk.PLATE_SPEC["iso_direction"], dtype=float)
    iso_u = iso / np.linalg.norm(iso)
    foreshorten = {ax_name: round(float(math.sqrt(1.0 - iso_u[k] ** 2)), 4) for k, ax_name in enumerate("xyz")}
    part_out = []
    for i, p in enumerate(parts):
        rr = renders[i]
        part_out.append({
            "part": p["name"], "qty": p["qty"], "group": p["group"], "table_line": C.cite(DOC, p["table_line"]),
            "status": "cleared to print" if p["cleared"] else "held",
            "label": p["label"], "row": place[i]["row"],
            "camera_extent_mm": [round(p["du"], 2), round(p["dv"], 2)],
            "box_px": list(panels[i].box), "bbox_px": rr.stats["bbox_px"],
            "label_rect_px": [round(v, 1) for v in label_rects[i]],
            "faces": rr.stats["faces"], "crease_segments_culled": rr.stats.get("crease_segments_culled", 0),
            "stl_sha256": csv_rows[p["name"]]["stl_sha256"]})
    payload = {
        "schema": "tk-plate/1",
        "stem": STEM,
        "type": ("P8 contact sheet, print-set variant: every committed STL once, house iso view "
                 "(orthographic three-quarter), one scale"),
        "honesty": ("digital render of repository geometry; not a photograph. No dog1 part has been ordered, "
                    "printed, machined or assembled."),
        "hardware_status": "none: no dog1 hardware exists",
        "sources": [PL.stl_source(p["name"]) for p in parts] + [C.source_record(DOC)],
        "data": {"path": "figures/data/fig10_printset.csv",
                 "sha256": C.sha256_file(C.DATA_DIR / "fig10_printset.csv"),
                 "summary": "figures/data/extract_summary.json (fig10)",
                 "manifest_sha256": summary["manifest_sha256"]},
        "pose": "each STL in its export frame as committed (body frame for the chassis, e-box, battery, hip, "
                "carrier, camera and ToF parts; flat local frame for drums, links and the foot cup), not "
                "its print orientation",
        "camera": {"projection": "orthographic", "direction": list(C.tk.PLATE_SPEC["iso_direction"]),
                   "up": [0.0, 0.0, 1.0], "fovy_deg": None,
                   "scale_px_per_mm": round(s, 6), "ratio": "1:%d" % N,
                   "mm_per_inch": round(25.4 * N, 3),
                   "scale_note": ("one camera-plane scale for every part; the ratio holds at the native 6.5 in "
                                  "width; the house iso view foreshortens lengths along the body axes by "
                                  "%.4f (x), %.4f (y) and %.4f (z), so no scale bar is drawn"
                                  % (foreshorten["x"], foreshorten["y"], foreshorten["z"])),
                   "ratio_rule": ("the largest of 1:%s whose sheet is at most %.1f in tall"
                                  % (", 1:".join(str(v) for v in RATIOS), H_MAX_IN)),
                   "trials": {"1:%d" % k: {"rows": len(v[2]["rows"]), "height_in": round(v[3] / DPI, 3)}
                              for k, v in trials.items()}},
        "lights": {"key_camera": list(C.tk.PLATE_SPEC["key_light_camera"]), "fill_ratio": None,
                   "ambient": None, "specular": None,
                   "model": "key light only, posterised: tone = min(floor((1 - clip(n.L, 0, 1)) x 4), 3)"},
        "tones": {"default": "neutral", "subject": None, "cap": None, "context": None},
        "edges": {"crease_deg": PL.CREASE_DEG, "depth_eps_mm": PL.DEPTH_EPS, "silhouette_pt": C.LW["silhouette"],
                  "crease_pt": C.LW["crease"], "dense_crease_rule": PL.dense_rule(DPI)},
        "colormap": None,
        "status": {
            "meaning": {"filled bluish-green dot": "cleared to print", "hollow slatedeep dot": "held"},
            "dot": {"radius_pt": DOT_R, "cleared": {"fill": "green", "edge": "ink", "edge_pt": EDGE_CLEARED},
                    "held": {"fill": "paper", "edge": "slatedeep", "edge_pt": EDGE_HELD},
                    "centre": "half the x-height above the label baseline"},
            "cleared": sorted(cleared), "held_count": len(parts) - len(cleared),
            "citation": cite_clear, "proviso": summary["cleared_proviso"],
            "source_rule": ("parts named between \"**Safe to print now**\" and the first \"**Hold**\" in the "
                            "pinned docs/assembly.md; every other part in the print table is held"),
            "greyscale": "filled mid-grey dot against a hollow ring with a dark edge"},
        "labels": {"text": "exact STL stem; \" \u00d7n\" appended when the print table lists more than one",
                   "fontsize_pt": FS, "colour": "ink", "key_scale_line_colour": "slatedeep",
                   "leaders": "none: each label sits centred under its own view (view labels, not callouts)",
                   "order": "print table order, %s to %s" % (C.cite(DOC, groups[0][1]), C.cite(DOC, groups[-1][1])),
                   "table_header": C.cite(DOC, head)},
        "layout": {"content_width_px": round(CW, 1), "fill_target": FILL, "top_share_of_margin": TOP_SHARE,
                   "gutter_min_pt": GUTTER, "row_gap_pt": ROW_GAP, "label_gap_pt": LABEL_GAP,
                   "key_gap_min_pt": KEY_GAP, "pad_px": PAD,
                   "packing": ("dynamic programme over the fixed order minimising the content height plus "
                               "%.0f px x (row slack / content width)^2 per row plus %.0f px per break inside "
                               "a print-table group; rows justified, key closing the last row" % (LAMBDA, KAPPA)),
                   "rows": row_info,
                   "key_rect_px": [round(v, 1) for v in key_rect]},
        "framing": {"content_bbox_px": [round(v, 1) for v in content], "fill_w": round(fill_w, 4),
                    "fill_h": round(fill_h, 4), "min_margin_frac_of_short_side": round(min_margin, 4),
                    "centre_offset_frac_of_height": round(centre_offset, 4)},
        "parts": part_out,
        "output": {"width_in": C.tk.WIDE_WIDTH_IN, "height_in": round(H / DPI, 6), "dpi": DPI, "px": [W, H],
                   "supersample": PL.SS, "formats": ["pdf", "png"], "checks": report},
        "stl_vs_step": ("rendered from the committed STLs, not the STEP files; %s exports both from the same "
                        "CadQuery solid (STL %s, STEP %s) with an STL chordal tolerance of %s mm and an angular "
                        "tolerance of %s rad (%s)"
                        % (exp, C.cite(exp, find(exp, 'exportType="STL"')), C.cite(exp, find(exp, 'exportType="STEP"')),
                           "%g" % tol["linear_mm"], "%g" % tol["angular_rad"], tol["citation"])),
        "command": C.command_for(SCRIPT),
        "tools": C.tool_versions(),
    }
    C.write_sidecar(STEM, jsonable(payload))
    debug("saved", report)


if __name__ == "__main__":
    main()
