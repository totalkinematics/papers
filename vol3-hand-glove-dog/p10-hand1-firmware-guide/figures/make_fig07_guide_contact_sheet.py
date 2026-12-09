"""Figure 7: compact 73-page overview strip and three uniform 0.87x crops
of the committed hand1 build guide PDF (031f657).

(a) Compact two-row overview of all 73 US Letter pages across the 13 stages,
    composited onto a single opaque pure-white RGB canvas (zero alpha / SMask),
    with 3 px cobalt frames marking the three cropped pages (p33, p62, p72).
(b) Complete unclipped Step 27 crop of page 33 at 0.87x print scale: step
    heading, intact parts box, CAD z-buffer wrist-anchor illustration, check/
    tools block, and the tightest 1.68 mm DOM footer clearance above e61408b.
(c) Step 64 tools/source crop of page 62 at 0.87x print scale with the two tool
    items added at 031f657 highlighted in cobalt tint and direct-labelled.
(d) Full-width page 72 header crop at 0.87x print scale with the verbatim
    hardware-honesty disclosure highlighted in amber tint and direct-labelled.

Every embedded raster is rendered at 302.0 dpi in opaque DeviceRGB and placed
at exact array-derived extents (arr.shape[1]/PT_TO_PX x arr.shape[0]/PT_TO_PX),
guaranteeing exact 302.00 x 302.00 dpi (>= 300.5 dpi on both axes) and zero
/SMask objects in the output PDF.
"""

import math

import numpy as np
import pymupdf

import _common as C

STEM = "fig07_guide_contact_sheet"
SHA, SHA_R14 = "031f657", "764b939"
SRC, SRC_R14 = "e61408b", "1b875b0"
PDF = "docs/guide/hand1-build-guide.pdf"
N_PAGES = 73
DPI = 302.0
PT_TO_PX = DPI / 72.0

TOOLS64 = "Tools Hex keys for M2, M3 and M4 socket screws \u00b7 Small spanner"
ADDED64 = ("Small cross-head screwdriver", "Computer with uv, arduino-cli and the RP2040 core")
HONESTY_LINES = ("Not verified on hardware", "No hand has been built from these files yet.")


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


def norm(s):
    return " ".join(s.split())


def page_blocks(page):
    return [b for b in page.get_text("blocks") if b[6] == 0]


def tools64(page):
    hits = [b for b in page_blocks(page) if b[4].startswith(TOOLS64)]
    assert len(hits) == 1, len(hits)
    return hits[0]


def load():
    gb = C.load_json("guide_build.json")["R15"]
    assert gb["sha"].startswith(SHA)
    raw = C.git_show(SHA, PDF)
    assert len(raw) == gb["pdf_bytes"] == 7350758, len(raw)
    doc = pymupdf.open(stream=raw, filetype="pdf")
    assert doc.page_count == gb["pdf_pages"] == N_PAGES == len(gb["page_map"])
    assert gb["mediaboxes"] == {"0.0 0.0 612.0 792.0": N_PAGES}
    for page in doc:
        r = page.mediabox
        assert (r.x0, r.y0, r.x1, r.y1) == (0, 0, 612, 792), page.number
    C.check_stages(gb["page_map"])
    assert sum(b - a + 1 for a, b, _ in C.STAGES) == N_PAGES
    for p in range(2, N_PAGES + 1):
        assert "%s \u00b7 2026-12-08" % SRC in doc[p - 1].get_text(), p

    doc14 = pymupdf.open(stream=C.git_show(SHA_R14, PDF), filetype="pdf")
    assert "%s \u00b7 2026-12-08" % SRC_R14 in doc14[61].get_text()
    t15, t14 = norm(tools64(doc[61])[4]), norm(tools64(doc14[61])[4])
    assert all(a in t15 for a in ADDED64) and not any(a in t14 for a in ADDED64), (t14, t15)

    p62 = doc[61]
    clip64 = pymupdf.Rect(tools64(p62)[:4])
    hl62 = []
    for q in ADDED64:
        hit = p62.search_for(q, clip=clip64)
        assert hit, q
        hl62 += [(r.x0, r.y0, r.x1, r.y1) for r in hit]

    p72 = doc[71]
    txt72 = norm(p72.get_text())
    hl72 = []
    for q in HONESTY_LINES:
        assert q in txt72, q
        hit = p72.search_for(q)
        assert hit, q
        hl72 += [(r.x0, r.y0, r.x1, r.y1) for r in hit]

    meas = C.load_json("guide_measure.json")["R15"]
    p33_dom = -next(p["slack_raw_mm"] for p in meas["pages"] if p["page"] == 33)
    assert round(p33_dom, 2) == 1.68, p33_dom
    ink = C.load_json("guide_pdf_ink.json")
    p33_ink = -next(p["ink_slack_mm"] for p in ink["pages"] if p["page"] == 33)
    assert round(p33_ink, 2) == 6.01, p33_ink

    return gb, doc, hl62, hl72, p33_dom, p33_ink


def render_crop_rgb(doc, page_no, clip_rect, target_w_pt, highlights=(), tint_hex=None,
                    tint_alpha=0.22):
    """Opaque 302 dpi RGB array with exact array-derived placed width and height."""
    target_h_pt = target_w_pt * (clip_rect.height / clip_rect.width)
    w_px = int(math.ceil(target_w_pt * PT_TO_PX))
    h_px = int(math.ceil(target_h_pt * PT_TO_PX))
    sx = w_px / clip_rect.width
    sy = h_px / clip_rect.height
    pix = doc[page_no - 1].get_pixmap(clip=clip_rect, matrix=pymupdf.Matrix(sx, sy),
                                      colorspace=pymupdf.csRGB, alpha=False)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, 3).copy()
    if highlights:
        tint = hex_rgb(tint_hex if tint_hex is not None else C.COBALT)
        sx_act = arr.shape[1] / clip_rect.width
        sy_act = arr.shape[0] / clip_rect.height
        for rx0, ry0, rx1, ry1 in highlights:
            ix0 = max(0, int(round((rx0 - clip_rect.x0) * sx_act)) - 2)
            ix1 = min(arr.shape[1], int(round((rx1 - clip_rect.x0) * sx_act)) + 2)
            iy0 = max(0, int(round((ry0 - clip_rect.y0) * sy_act)) - 1)
            iy1 = min(arr.shape[0], int(round((ry1 - clip_rect.y0) * sy_act)) + 1)
            if ix1 > ix0 and iy1 > iy0:
                region = arr[iy0:iy1, ix0:ix1].astype(np.float64)
                arr[iy0:iy1, ix0:ix1] = np.clip(
                    np.round(region * (1.0 - tint_alpha) + tint * tint_alpha), 0, 255
                ).astype(np.uint8)
    w_exact = arr.shape[1] / PT_TO_PX
    h_exact = arr.shape[0] / PT_TO_PX
    assert arr.shape[1] / w_exact * 72.0 >= 300.5
    assert arr.shape[0] / h_exact * 72.0 >= 300.5
    return arr, w_exact, h_exact


def build_overview_strip_rgb(doc, strip_w_pt, highlighted_pages):
    """Single opaque RGB image of all 73 pages in 2 compact rows (37 + 36) on white."""
    cols = 37
    gap_pt = 1.6
    tw_pt = (strip_w_pt - (cols - 1) * gap_pt) / cols
    th_pt = tw_pt * 792.0 / 612.0
    row_gap_pt = 10.5
    top_pad_pt = 9.5
    bot_pad_pt = 2.0
    strip_h_pt = top_pad_pt + th_pt + row_gap_pt + th_pt + bot_pad_pt

    W_px = int(math.ceil(strip_w_pt * PT_TO_PX))
    H_px = int(math.ceil(strip_h_pt * PT_TO_PX))
    canvas = np.full((H_px, W_px, 3), 255, dtype=np.uint8)

    band_rgb = np.array([242, 244, 247], dtype=np.uint8)
    hair_rgb = np.array([201, 207, 216], dtype=np.uint8)
    cob_rgb = np.array([44, 88, 150], dtype=np.uint8)

    def slot_pt(p):
        i = p - 1
        row, col = i // cols, i % cols
        x = col * (tw_pt + gap_pt)
        y = top_pad_pt + row * (th_pt + row_gap_pt)
        return x, y

    stage_labels = []
    for a, b, name in C.STAGES:
        p = a
        while p <= b:
            row_end = ((p - 1) // cols + 1) * cols
            q = min(b, row_end)
            xa, yt = slot_pt(p)
            xb = slot_pt(q)[0] + tw_pt
            bx0 = max(0, int(round((xa - 0.6) * PT_TO_PX)))
            bx1 = min(W_px, int(round((xb + 0.6) * PT_TO_PX)))
            by0 = max(0, int(round((yt - 9.5) * PT_TO_PX)))
            by1 = min(H_px, int(round((yt + th_pt + 1.5) * PT_TO_PX)))
            canvas[by0:by1, bx0:bx1] = band_rgb
            if xb - xa >= 20.0:
                stage_labels.append((xa + 0.5, yt - 5.0, name, xb - xa - 1.0))
            p = q + 1

    w_px = max(2, int(round(tw_pt * PT_TO_PX)))
    h_px = max(2, int(round(th_pt * PT_TO_PX)))
    sx, sy = w_px / 612.0, h_px / 792.0
    for p in range(1, N_PAGES + 1):
        x, y = slot_pt(p)
        pix = doc[p - 1].get_pixmap(matrix=pymupdf.Matrix(sx, sy), colorspace=pymupdf.csRGB,
                                    alpha=False)
        thumb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, 3)
        ix0 = int(round(x * PT_TO_PX))
        iy0 = int(round(y * PT_TO_PX))
        th_h = min(thumb.shape[0], H_px - iy0)
        th_w = min(thumb.shape[1], W_px - ix0)
        canvas[iy0:iy0 + th_h, ix0:ix0 + th_w] = thumb[:th_h, :th_w]
        # 1 px hairline frame (or 3 px cobalt outline for cropped pages)
        if p in highlighted_pages:
            bdr = 3
            c0 = max(0, ix0 - 2)
            c1 = min(W_px, ix0 + th_w + 2)
            r0 = max(0, iy0 - 2)
            r1 = min(H_px, iy0 + th_h + 2)
            canvas[r0:r0 + bdr, c0:c1] = cob_rgb
            canvas[r1 - bdr:r1, c0:c1] = cob_rgb
            canvas[r0:r1, c0:c0 + bdr] = cob_rgb
            canvas[r0:r1, c1 - bdr:c1] = cob_rgb
        else:
            canvas[iy0:iy0 + 1, ix0:ix0 + th_w] = hair_rgb
            canvas[iy0 + th_h - 1:iy0 + th_h, ix0:ix0 + th_w] = hair_rgb
            canvas[iy0:iy0 + th_h, ix0:ix0 + 1] = hair_rgb
            canvas[iy0:iy0 + th_h, ix0 + th_w - 1:ix0 + th_w] = hair_rgb

    w_exact = canvas.shape[1] / PT_TO_PX
    h_exact = canvas.shape[0] / PT_TO_PX
    assert canvas.shape[1] / w_exact * 72.0 >= 300.5
    assert canvas.shape[0] / h_exact * 72.0 >= 300.5
    return canvas, w_exact, h_exact, stage_labels, slot_pt, tw_pt, th_pt


def build():
    gb, doc, hl62, hl72, p33_dom, p33_ink = load()
    W = 6.5 * 72.0  # 468.0 pt
    M = 1.5
    # Exact shared right edge for every panel row (derived from 302 dpi grid)
    target_full_w = W - 2.0 * M  # 465.0 pt

    # Uniform 0.87x print scale across all three page crops (b, c, d)
    rect_b = pymupdf.Rect(38.0, 410.0, 572.0, 772.0)  # 534 x 362 pt (intact Step 27 parts box + body)
    scale = target_full_w / rect_b.width              # 0.8708x

    # (a) 73-page overview strip
    strip_rgb, strip_w, strip_h, stage_labels, slot_pt, tw_pt, th_pt = build_overview_strip_rgb(
        doc, target_full_w, highlighted_pages=(33, 62, 72))

    # (b) p33 complete Step 27 at 0.87x: heading, intact parts box, CAD render, check/tools, footer gap
    rgb_b, w_b, h_b = render_crop_rgb(doc, 33, rect_b, target_full_w)

    # (c) p62 Step 64 tools/source block at 0.87x (cobalt tint = added at 031f657)
    rect_c = pymupdf.Rect(242.0, 141.8, 574.0, 185.0)  # 332 x 43.2 pt (clean gap below prose)
    rgb_c, w_c, h_c = render_crop_rgb(
        doc, 62, rect_c, rect_c.width * scale, highlights=hl62, tint_hex=C.COBALT, tint_alpha=0.22)

    # (d) p72 verbatim hardware-honesty header at 0.87x full page width (amber tint = honesty text)
    rect_d = pymupdf.Rect(38.0, 49.5, 572.0, 104.5)    # 534 x 55.0 pt (same width as b -> flush right)
    rgb_d, w_d, h_d = render_crop_rgb(
        doc, 72, rect_d, target_full_w, highlights=hl72, tint_hex=C.AMBER, tint_alpha=0.26)

    right_edge = M + max(strip_w, w_b, w_d)
    assert right_edge <= W - 0.5, right_edge

    # Vertical layout (pt from top)
    ya_head = 5.0
    ya_img = 10.0
    yb_head = ya_img + strip_h + 4.5
    yb_img = yb_head + 4.5
    yc_head = yb_img + h_b + 4.5
    yc_img = yc_head + 4.5
    yd_head = yc_img + h_c + 4.5
    yd_img = yd_head + 4.5
    foot_y = yd_img + h_d + 8.5
    H_in = round((foot_y + 7.5) / 72.0, 3)

    fig, ax, W_, H = C.canvas("wide", H_in)
    assert abs(W_ - W) < 1e-6

    def Y(yt):
        return H - yt

    def T(x, yt, s, **kw):
        return C.label(ax, x, Y(yt), s, **kw)

    def place_rgb(arr, x, yt, w, h, z=2.0):
        ax.imshow(arr, extent=(x, x + w, Y(yt + h), Y(yt)), origin="upper", aspect="auto",
                  interpolation="none", zorder=z)
        ax.add_patch(C.Rectangle((x, Y(yt + h)), w, h, facecolor="none", edgecolor=C.HAIR,
                                 linewidth=0.5, zorder=z + 0.2))

    # (a) compact 73-page overview strip
    T(M, ya_head, "a", ha="left", weight="bold", size=8.0)
    T(M + 10.0, ya_head,
      "73-page overview across 13 stages (cobalt frames mark cropped pages p33, p62, p72)",
      ha="left", color=C.SLATEDEEP)
    ax.imshow(strip_rgb, extent=(M, M + strip_w, Y(ya_img + strip_h), Y(ya_img)),
              origin="upper", aspect="auto", interpolation="none", zorder=2.0)
    short_stage = {
        "Front matter": "Front matter (p1\u2013p16)",
        "Pre-build checks": "Pre-build",
        "Fingers": "Fingers",
        "Forearm": "Forearm",
        "Tendons": "Tendons",
        "Wiring": "Wiring",
        "Roll base": "Roll base",
        "Calibration": "Calibration",
        "Safety": "Safety",
        "Reference": "Ref.",
    }
    placed_x_by_row = {0: -1e9, 1: -1e9}
    for sx, sy, sname, avail_w in stage_labels:
        lab = short_stage.get(sname, sname)
        lw = C.layout_width(lab, 7.0)
        row_id = 0 if sy < 20.0 else 1
        if lw <= avail_w and sx >= placed_x_by_row[row_id] + 4.0:
            T(M + sx, ya_img + sy, lab, ha="left", color=C.SLATEDEEP)
            placed_x_by_row[row_id] = sx + lw

    # (b) p33 complete Step 27 crop (0.87x)
    T(M, yb_head, "b", ha="left", weight="bold", size=8.0)
    T(M + 10.0, yb_head,
      "p33 \u00b7 Step 27 Yaw anchors (0.87\u00d7 scale; tightest DOM footer clearance)",
      ha="left", color=C.SLATEDEEP)
    place_rgb(rgb_b, M, yb_img, w_b, h_b)
    scale_b_x = w_b / rect_b.width
    scale_b_y = h_b / rect_b.height
    gap_y0 = yb_img + (744.6 - rect_b.y0) * scale_b_y
    gap_y1 = yb_img + (759.5 - rect_b.y0) * scale_b_y
    gap_x = M + (222.0 - rect_b.x0) * scale_b_x
    ax.plot([gap_x, gap_x], [Y(gap_y0), Y(gap_y1)], color=C.VERMILION, lw=C.LW_SERIES, zorder=5)
    C.route(ax, [(gap_x + 2.0, Y(0.5 * (gap_y0 + gap_y1))),
                 (gap_x + 24.0, Y(0.5 * (gap_y0 + gap_y1)))],
            color=C.VERMILION, lw=C.LW_LEADER, head="start", head_len=3.4, head_w=1.5, z=5)
    T(gap_x + 26.5, 0.5 * (gap_y0 + gap_y1),
      "DOM clearance %.2f mm (ink %.2f mm)" % (p33_dom, p33_ink),
      ha="left", color=C.INK, weight="bold")

    # (c) p62 Step 64 tools crop (0.87x) + direct in-panel callout (no separate key box)
    T(M, yc_head, "c", ha="left", weight="bold", size=8.0)
    T(M + 10.0, yc_head,
      "p62 \u00b7 Step 64 tools block (0.87\u00d7 scale; two items added at 031f657)",
      ha="left", color=C.SLATEDEEP)
    place_rgb(rgb_c, M, yc_img, w_c, h_c)

    # Direct callout pointing straight to the rightmost cobalt-highlighted addition in (c)
    scale_c_x = w_c / rect_c.width
    scale_c_y = h_c / rect_c.height
    hl_right = max(hl62, key=lambda r: r[2])
    cx_tip = M + (hl_right[2] - rect_c.x0) * scale_c_x + 2.0
    cy_tip = yc_img + (0.5 * (hl_right[1] + hl_right[3]) - rect_c.y0) * scale_c_y
    cx_lbl = M + w_c + 16.0
    C.route(ax, [(cx_tip, Y(cy_tip)), (cx_lbl - 3.0, Y(cy_tip))],
            color=C.COBALT, lw=C.LW_LEADER, head="start", head_len=3.4, head_w=1.5, z=5)
    T(cx_lbl, cy_tip,
      "Cobalt tint: two tools added at 031f657\n(screwdriver; computer)",
      ha="left", va="center", color=C.INK)

    # (d) p72 verbatim hardware-honesty disclosure crop (0.87x, flush right) + direct callout
    T(M, yd_head, "d", ha="left", weight="bold", size=8.0)
    T(M + 10.0, yd_head,
      "p72 \u00b7 Reference disclosure (0.87\u00d7 scale; verbatim pre-fabrication notice)",
      ha="left", color=C.SLATEDEEP)
    place_rgb(rgb_d, M, yd_img, w_d, h_d)
    scale_d_x = w_d / rect_d.width
    scale_d_y = h_d / rect_d.height
    dx_tip = M + (hl72[0][2] - rect_d.x0) * scale_d_x + 3.0
    dy_tip = yd_img + (0.5 * (hl72[0][1] + hl72[0][3]) - rect_d.y0) * scale_d_y
    C.route(ax, [(dx_tip, Y(dy_tip)), (dx_tip + 20.0, Y(dy_tip))],
            color=C.AMBER, lw=C.LW_LEADER, head="start", head_len=3.4, head_w=1.5, z=5)
    T(dx_tip + 23.0, dy_tip, "Amber tint: verbatim pre-fabrication notice",
      ha="left", va="center", color=C.AMBERDEEP)

    # Amber honesty note cleanly placed inside canvas trim margin
    C.honesty_note(ax, M + 3.5, Y(foot_y),
                   "Renders of a generated document (031f657), not photographs of physical hardware.",
                   ha="left", va="center")
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    return fig


if __name__ == "__main__":
    C.finish(build, STEM)
