"""Figure 4: bit-exact differential replay of the hand1 firmware core against app/sim.py.

(a) The shared pipeline: one deterministic script, `_script(seed)`, drives the
    production C++17 Controller + LineReader (compiled on the host through
    tests/firmware_replay.cpp with -ffp-contract=off and ASan+UBSan) and the
    pure-Python SimulatedHand; `_same()` compares every output line as a string.
(b) The complete transcript raster: one cell per output line, 8 seeds x 837
    lines, coloured by line kind (pulse readout, accepted reply, refused reply),
    with the script's three blocks and the five 400 ms silences marked.
(c) Per-seed counts of accepted and refused replies for each command class,
    plus the lines on the NaN and clamping paths.

Every number is computed from figures/data/replay_lines.csv and
replay_summary.json, written by `extract_data.py replay`, which re-ran the
replay read-only at 336cc74 (R32) for seeds 0-7 with Apple clang and
-fsanitize=address,undefined. Every printed code anchor is re-checked with
`git show` against the tkhand repository at the same commit.
"""

import math

import numpy as np

import _common as C

STEM = "fig04_replay_parity"
SHA = "336cc74"
APP = "tests/test_app.py"
REP = "tests/firmware_replay.cpp"
SIM = "app/sim.py"
CPP = "firmware/src/controller.cpp"

ANCHORS = {
    APP: ((50, "def _script(seed: int = 3)"), (51, "rng = np.random.default_rng(seed)"),
          (61, "fixed = ["), (127, "return out"), (130, "def _same(a: str, b: str) -> bool:"),
          (132, "return a == b"), (141, "\"-ffp-contract=off\"")),
    REP: ((13, "struct Fake : hand1::Output {"), (32, "};"),
          (73, "switch (reader.feed('\\n')) {"), (75, "0 ERR line too long"),
          (78, "0 ERR bad byte in line")),
    SIM: ((33, "def _f32("), (161, "class SimulatedHand:")),
    CPP: ((227, "\"ERR too many fields\""), (231, "\"ERR empty command\""),
          (235, "\"ERR unknown command\""), (415, "\"ERR unknown command or wrong arguments\"")),
}
LINES_SIM, LINES_REP = 368, 91          # tex section 6: app/sim.py 368 LOC, firmware_replay.cpp 91

N_SEEDS, N_LINES = 8, 837
BLOCKS = (("fixed", "edge cases"), ("rail", "rail, board faults"),
          ("random", "300 random commands, 5 silences"))
CLASSES = (("S", "S", "set one joint"), ("P", "P", "set all joints"), ("C", "C", "calibration"),
           ("Q", "Q", "query state"), ("H", "H", "heartbeat"), ("E", "E", "enable outputs"),
           ("VLX", "V L X", "sync, list, stop"), ("framing", "", "framing, syntax"))

# raster geometry in device pixels at 300 dpi, so every line is exactly 2 px wide
PX = 72.0 / 300.0                       # one pixel in points
COL_PX, ROW_PX, GAP_PX = 2, 32, 5
RASTER_X0_PX = 114


def verify_sources():
    n = {}
    for path, exp in ANCHORS.items():
        n[path] = C.check_source(SHA, path, exp)
    assert n[SIM] == LINES_SIM and n[REP] == LINES_REP, n
    # The edge-case and fault blocks of _script use no randomness: the generator
    # is only drawn from inside the 300-command loop (test_app.py:50-127).
    src = C.git_show(SHA, APP).decode("utf-8").split("\n")[49:127]
    body = "\n".join(src)
    loop = body.index("for k in range(300):")
    assert body.count("rng.") == body[loop:].count("rng.") > 0
    return n


def load():
    summ = C.load_json("replay_summary.json")
    assert summ["sha"] == SHA
    assert summ["total_lines"] == N_SEEDS * N_LINES == 6696 and summ["total_mismatches"] == 0
    for s in range(N_SEEDS):
        v = summ["seeds"][str(s)]
        assert v["lines"] == v["fw_lines"] == N_LINES and v["mismatches"] == 0
        assert v["sanitizer_stderr_bytes"] == 0
    for f in ("-std=c++17", "-O1", "-ffp-contract=off", "-fsanitize=address,undefined"):
        assert f in summ["flags"], f
    rows = C.load_csv("replay_lines.csv")
    assert len(rows) == 6696 and all(r["match"] == "1" for r in rows)

    cat = np.zeros((N_SEEDS, N_LINES), dtype=int)       # 0 pulse line, 1 accepted, 2 refused
    seen = np.zeros((N_SEEDS, N_LINES), dtype=bool)
    blk = {}
    silence = {s: [] for s in range(N_SEEDS)}
    acc = {k: [0] * N_SEEDS for k, _, _ in CLASSES}
    ref = {k: [0] * N_SEEDS for k, _, _ in CLASSES}
    nan_a, nan_r, clamp = [0] * N_SEEDS, [0] * N_SEEDS, [0] * N_SEEDS
    head = {}
    for r in rows:
        s, i = int(r["seed"]), int(r["i"])
        assert not seen[s, i]
        seen[s, i] = True
        blk.setdefault(i, set()).add(r["block"])
        if r["kind"] == "O":
            assert r["cls"] == "O" and r["ok"] == ""
        else:
            ok = r["ok"] == "1"
            assert r["ok"] in ("0", "1")
            cat[s, i] = 1 if ok else 2
            (acc if ok else ref)[r["cls"]][s] += 1
            if r["nan"] == "1":
                if ok:
                    nan_a[s] += 1
                else:
                    nan_r[s] += 1
            if r["clamped"] == "1":
                assert ok
                clamp[s] += 1
        if r["silence"] == "1":
            silence[s].append(i)
        if i < 227:
            head.setdefault(i, set()).add((r["kind"], r["cls"], r["ok"], r["reply"]))
    assert seen.all()

    # block spans, identical for every seed: 63 fixed commands -> 125 lines,
    # 64 rail items -> 102 lines, 300 random commands + 5 silences -> 610 lines
    assert all(len(b) == 1 for b in blk.values())
    order = [next(iter(blk[i])) for i in range(N_LINES)]
    spans = {}
    for name, _ in BLOCKS:
        idx = [i for i, b in enumerate(order) if b == name]
        assert idx == list(range(idx[0], idx[-1] + 1))
        spans[name] = (idx[0], idx[-1])
    assert spans == {"fixed": (0, 124), "rail": (125, 226), "random": (227, 836)}, spans
    assert summ["n_fixed_commands"] == 63 and summ["n_rail_items"] == 64
    n_o = int((cat == 0).sum(axis=1)[0])
    assert all(int(v) == 432 for v in (cat == 0).sum(axis=1)) and n_o > 300   # tex: > 300 O rows
    # the deterministic head of the script gives the same lines in every seed
    assert all(len(v) == 1 for v in head.values())
    # silences: the Q and its O after every 60th random command
    sil = [347, 348, 469, 470, 591, 592, 713, 714, 835, 836]
    assert all(silence[s] == sil for s in range(N_SEEDS))
    q_sil = sil[0::2]
    assert all(cat[s, i] == 1 for s in range(N_SEEDS) for i in q_sil)
    for s in range(N_SEEDS):
        assert sum(acc[k][s] + ref[k][s] for k in acc) == N_LINES - n_o == 405
    assert acc["framing"] == [0] * N_SEEDS
    return dict(summ=summ, cat=cat, spans=spans, q_sil=q_sil, acc=acc, ref=ref,
                nan_a=nan_a, nan_r=nan_r, clamp=clamp)


def span_text(vals):
    lo, hi = min(vals), max(vals)
    return "%d" % lo if lo == hi else u"%d\u2013%d" % (lo, hi)


YT_C = 232.0          # baseline row of the panel (c) header


def yt_c_min(y_sum):
    """The raster note keeps a full 7 pt line pitch above the panel (c) header."""
    return YT_C - y_sum >= 9.0


def build():
    verify_sources()
    d = load()
    H_IN = 5.05
    fig, ax, W, H = C.canvas("wide", H_IN)
    assert abs(W - 468.0) < 1e-6
    H_PX = round(H_IN * 300)
    assert abs(H_PX - H_IN * 300) < 1e-9

    def Y(yt):
        return H - yt

    def T(x, yt, s, **kw):
        return C.label(ax, x, Y(yt), s, **kw)

    def R(x, yt, parts, ha="left", **kw):
        return C.rich(ax, x, Y(yt), parts, ha=ha, **kw)

    def hline(x0, x1, yt, **kw):
        ax.plot([x0, x1], [Y(yt), Y(yt)], **kw)

    def vline(x, yt0, yt1, **kw):
        ax.plot([x, x], [Y(yt0), Y(yt1)], **kw)

    def header(yt, letter):
        T(0.5, yt, letter, ha="left", weight="bold", size=8.0)
        return 11.0

    def lines_in(x, yt_mid, lines, pitch, room):
        n = len(lines)
        for j, (s, col, wt, sz) in enumerate(lines):
            assert C.layout_width(s, sz, wt) <= room, (s, C.layout_width(s, sz, wt), room)
            T(x, yt_mid + (j - (n - 1) / 2.0) * pitch, s, ha="left", color=col, weight=wt,
              size=sz)

    grid = dict(color=C.GRID, lw=0.5, ls=(0, (2, 2)), zorder=0.5)
    axis = dict(color=C.SLATEDEEP, lw=0.6, ls="-", zorder=3, solid_capstyle="butt")
    pad = 6.0

    # ================================================================ (a) pipeline
    header(5.5, "a")
    top, bot = 13.0, 97.0
    xs0, xs1 = 1.0, 112.0               # script
    xm0, xm1 = 134.0, 300.0             # the two implementations
    xo0, xo1 = 322.0, W - 1.0           # oracle
    f_top, f_bot = top, 53.0
    p_top, p_bot = 57.0, bot
    yf, yp = (f_top + f_bot) / 2.0, (p_top + p_bot) / 2.0

    C.role_box(ax, xs0, Y(bot), xs1 - xs0, bot - top, "neutral")
    lines_in(xs0 + pad, (top + bot) / 2.0, (
        ("_script(seed)", C.INK, "bold", 7.5),
        ("tests/test_app.py:50-127", C.SLATEDEEP, "normal", 7.0),
        (u"seeds 0\u20137, %d lines each" % N_LINES, C.INK, "normal", 7.0),
        ("five primitives:", C.SLATEDEEP, "normal", 7.0),
        ("T <ms>, C <ms> <cmd>, O,", C.INK, "normal", 7.0),
        ("R <volts>, B <board> <0|1|2>", C.INK, "normal", 7.0),
    ), 9.4, xs1 - xs0 - 2 * pad)

    C.role_box(ax, xm0, Y(f_bot), xm1 - xm0, f_bot - f_top, "core")
    lines_in(xm0 + pad, yf, (
        ("Compiled firmware core, C++17", C.INK, "bold", 7.5),
        ("%s, %d lines" % (REP, LINES_REP), C.SLATEDEEP, "normal", 7.0),
        ("Controller + LineReader, Fake output :13-32", C.INK, "normal", 7.0),
        ("clang++ -O1 -ffp-contract=off, ASan+UBSan", C.SLATEDEEP, "normal", 7.0),
    ), 8.6, xm1 - xm0 - 2 * pad)

    C.role_box(ax, xm0, Y(p_bot), xm1 - xm0, p_bot - p_top, "host")
    lines_in(xm0 + pad, yp, (
        ("Python simulator", C.INK, "bold", 7.5),
        ("%s, %d lines" % (SIM, LINES_SIM), C.SLATEDEEP, "normal", 7.0),
        ("SimulatedHand :161, pure-Python mirror", C.INK, "normal", 7.0),
        ("binary32 rounding via struct.pack :33", C.SLATEDEEP, "normal", 7.0),
    ), 8.6, xm1 - xm0 - 2 * pad)

    C.role_box(ax, xo0, Y(bot), xo1 - xo0, bot - top, "plain")
    room = xo1 - xo0 - 2 * pad
    mid = (top + bot) / 2.0
    total, n_bad = d["summ"]["total_lines"], d["summ"]["total_mismatches"]
    o_lines = (
        ("_same(a, b): a == b", C.INK, "bold", 7.5),
        ("tests/test_app.py:130-132", C.SLATEDEEP, "normal", 7.0),
        ("exact string equality per line", C.INK, "normal", 7.0),
        ("<ok:0|1> <reply>, O <18 pulse_us>", C.SLATEDEEP, "normal", 7.0),
        ("%s/%s identical" % (C.fmt_int(total - n_bad), C.fmt_int(total)), C.INK, "bold", 7.5),
        ("sanitizer stderr: 0 bytes", C.SLATEDEEP, "normal", 7.0),
    )
    o_pitch, o_rule = 9.2, 3.0
    span = o_pitch * 5 + o_rule
    for j, (s, col, wt, sz) in enumerate(o_lines):
        assert C.layout_width(s, sz, wt) <= room, s
        yt = mid - span / 2.0 + j * o_pitch + (o_rule if j >= 4 else 0.0)
        T(xo0 + pad, yt, s, ha="left", color=col, weight=wt, size=sz)
    y_rule = mid - span / 2.0 + 3 * o_pitch + (o_pitch + o_rule) / 2.0
    hline(xo0 + pad, xo1 - pad, y_rule, color=C.HAIR, lw=0.5, ls="-", zorder=3)

    for yt in (yf, yp):
        C.route(ax, [(xs1, Y(yt)), (xm0, Y(yt))], color=C.INK, lw=C.LW_FLOW)
        C.route(ax, [(xm1, Y(yt)), (xo0, Y(yt))], color=C.INK, lw=C.LW_FLOW)

    # ============================================================ (b) raster
    yt_b = 108.0
    header(yt_b, "b")

    def tri(x, yt_tip, w=4.4, h=3.6):
        ax.add_patch(C.Polygon([(x, Y(yt_tip)), (x - w / 2.0, Y(yt_tip - h)),
                                (x + w / 2.0, Y(yt_tip - h))], closed=True, facecolor=C.INK,
                               edgecolor="none", zorder=4))

    x0 = RASTER_X0_PX * PX
    w_px = N_LINES * COL_PX
    x1 = x0 + w_px * PX
    h_px = N_SEEDS * ROW_PX + (N_SEEDS - 1) * GAP_PX
    r_top_px = 580
    r_top = r_top_px * PX
    r_bot = r_top + h_px * PX

    def XL(i):
        return x0 + i * COL_PX * PX

    # High-contrast greyscale + CVD separation:
    # pulse = pale grey (#E2E6EC, L~0.90), accepted = light sky tint (L~0.72),
    # refused = bold vermilion striped with ink caps (L~0.24 + distinct pattern)
    acc_hex = C.tint("sky", 0.72)
    pal = np.array([[int(h[k:k + 2], 16) for k in (1, 3, 5)]
                    for h in (C.GRID, acc_hex, C.VERMILION)], dtype=np.uint8)
    ink_rgb = np.array([int(C.INK[k:k + 2], 16) for k in (1, 3, 5)], dtype=np.uint8)
    img = np.full((h_px, w_px, 3), 255, dtype=np.uint8)
    cells = np.repeat(pal[d["cat"]], COL_PX, axis=1)
    ref_mask = np.repeat(d["cat"] == 2, COL_PX, axis=1)
    for s in range(N_SEEDS):
        r0 = s * (ROW_PX + GAP_PX)
        block = np.broadcast_to(cells[s][None, :, :], (ROW_PX, w_px, 3)).copy()
        # Dark ink top/bottom caps + central notch on refused columns for unmistakable
        # luminance (~0.24 vs 0.72) and texture separation in greyscale printing
        m = ref_mask[s]
        for yband in (slice(0, 7), slice(14, 18), slice(25, 32)):
            block[yband, m] = ink_rgb
        img[r0:r0 + ROW_PX] = block
    ax.imshow(img, extent=(x0, x1, Y(r_bot), Y(r_top)), interpolation="nearest",
              aspect="auto", zorder=2, origin="upper")
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    # the image edges sit on whole device pixels (exact 2 px columns)
    assert abs(x0 / PX - round(x0 / PX)) < 1e-9 and abs(x1 / PX - round(x1 / PX)) < 1e-9
    assert (H_PX - r_top_px - h_px) > 0

    def row_mid(s):
        return r_top + (s * (ROW_PX + GAP_PX) + ROW_PX / 2.0) * PX

    seeds = d["summ"]["seeds"]
    for s in range(N_SEEDS):
        w = C.layout_width("seed %d" % s)
        assert x0 - 3.5 - w >= 0.5
        T(x0 - 3.5, row_mid(s), "seed %d" % s, ha="right", color=C.SLATEDEEP)
        v = seeds[str(s)]
        T(x1 + 4.0, row_mid(s), "%d/%d" % (v["lines"] - v["mismatches"], v["lines"]), ha="left")
    pitch = (ROW_PX + GAP_PX) * PX
    assert pitch >= 8.5

    # blocks: brackets and two-line labels above the raster; the silence triangles sit
    # between the bracket ticks and the raster with a clear gap, so neither reads as an arrow
    tri_tip, tri_h = r_top - 1.0, 3.3
    y_br = r_top - 10.0
    assert (tri_tip - tri_h) - (y_br + 2.6) >= 3.0
    y_l2 = y_br - 6.0
    y_l1 = y_l2 - 8.8
    T(x1 + 4.0, y_l2, "identical", ha="left", color=C.SLATEDEEP)
    extents = []
    for name, title in BLOCKS:
        a, b = d["spans"][name]
        xa, xb = XL(a) + 0.8, XL(b + 1) - 0.8
        hline(xa, xb, y_br, color=C.SLATEDEEP, lw=0.6, ls="-", zorder=3,
              solid_capstyle="butt")
        for xx in (xa, xb):
            vline(xx, y_br, y_br + 2.6, color=C.SLATEDEEP, lw=0.6, ls="-", zorder=3,
                  solid_capstyle="butt")
        n = b - a + 1
        sub = "%d lines" % n if name != "random" else "%d lines, default_rng(seed)" % n
        xc = (xa + xb) / 2.0
        T(xc, y_l1, title)
        T(xc, y_l2, sub, color=C.SLATEDEEP)
        half = max(C.layout_width(title), C.layout_width(sub)) / 2.0
        extents.append((xc - half, xc + half))
    for (a0, a1), (b0, b1) in zip(extents, extents[1:]):
        assert b0 - a1 >= 6.0, (a1, b0)
    assert extents[0][0] >= 0.5

    # the five silences: a triangle over each Q line, directly labelled on the first
    for idx_q, i in enumerate(d["q_sil"]):
        xq = XL(i + 0.5)
        tri(xq, tri_tip, w=4.0, h=tri_h)
        if idx_q == 0:
            T(xq + 4.5, tri_tip - 2.0, "Q after 400 ms", ha="left", color=C.SLATEDEEP)

    # direct callout labels pointing into bottom row (seed 7) cells instead of a legend
    s7 = d["cat"][N_SEEDS - 1]
    i_ref = next(i for i in range(40, 120) if s7[i] == 2)
    i_acc = next(i for i in range(260, 400) if s7[i] == 1)
    i_o = next(i for i in range(480, 620) if s7[i] == 0)
    y_sum = r_bot + 10.5
    for idx_cell, lab_txt in ((i_ref, "refused reply"), (i_acc, "accepted reply"),
                              (i_o, "pulse line O")):
        xc = XL(idx_cell + 0.5)
        C.route(ax, [(xc, Y(y_sum - 4.0)), (xc, Y(r_bot - 1.0))], color=C.SLATEDEEP,
                lw=C.LW_LEADER, head=None, z=6.0)
        T(xc, y_sum, lab_txt, ha="center")
    assert x1 + 4.0 + C.layout_width("837/837") <= W - 0.5
    assert yt_c_min(y_sum)

    # ====================================================== (c) command classes
    yt_c = YT_C
    header(yt_c, "c")
    xa0, xa1, a_max = 92.0, 206.0, 140.0
    xr0, xr1, r_max = 256.0, 314.0, 16.0

    def XA(v):
        return xa0 + (xa1 - xa0) * v / a_max

    def XR(v):
        return xr0 + (xr1 - xr0) * v / r_max

    y_colh = yt_c + 11.0
    T(xa0, y_colh, "accepted replies", ha="left")
    T(xr0, y_colh, "refused replies", ha="left")
    rp = 8.6
    y0 = yt_c + 21.0
    rows_yt = [y0 + k * rp for k in range(len(CLASSES))]
    y_div = rows_yt[-1] + 5.5
    f_rows = [y_div + 5.5, y_div + 5.5 + rp]
    y_ax = f_rows[-1] + 5.0
    assert all(max(d["acc"][k]) <= a_max for k in d["acc"])
    assert all(max(d["ref"][k]) <= r_max for k in d["ref"])

    for v in (0, 50, 100):
        vline(XA(v), y0 - 5.0, y_ax, **grid)
    for v in (0, 5, 10, 15):
        vline(XR(v), y0 - 5.0, y_ax, **grid)

    def strip(yt, vals, kind):
        if vals is None:
            T((xa1 if kind == "a" else xr1) + 5.0, yt, u"\u2014", ha="left",
              color=C.SLATEDEEP)
            return
        if kind == "a":
            ax.plot([XA(v) for v in vals], [Y(yt)] * len(vals), ls="none", marker="o",
                    ms=3.8, mfc=C.SKY, mec=C.COBALT, mew=0.6, zorder=4)
            T(xa1 + 5.0, yt, span_text(vals), ha="left")
        else:
            ax.plot([XR(v) for v in vals], [Y(yt)] * len(vals), ls="none", marker="s",
                    ms=3.4, mfc=C.VERMILION, mec=C.VERMILION, mew=0.0, zorder=4)
            T(xr1 + 5.0, yt, span_text(vals), ha="left")

    def guides(yt):
        hline(xa0, xa1, yt, **grid)
        hline(xr0, xr1, yt, **grid)

    for (key_, verb, desc), yt in zip(CLASSES, rows_yt):
        if verb:
            T(0.5, yt, verb, ha="left", weight="bold")
        T(24.0, yt, desc, ha="left", color=C.SLATEDEEP)
        assert 24.0 + C.layout_width(desc) <= xa0 - 4.0
        guides(yt)
        strip(yt, None if key_ == "framing" else d["acc"][key_], "a")
        strip(yt, d["ref"][key_], "r")
    hline(0.5, xr1 + 26.0, y_div, color=C.HAIR, lw=0.5, ls="-", zorder=1)
    for (desc, va, vr), yt in zip((("of which NaN", d["nan_a"], d["nan_r"]),
                                   ("of which clamped", d["clamp"], None)), f_rows):
        T(24.0, yt, desc, ha="left", color=C.SLATEDEEP)
        assert 24.0 + C.layout_width(desc) <= xa0 - 4.0
        guides(yt)
        strip(yt, va, "a")
        strip(yt, vr, "r")

    for xa_, xb_, ticks, X in ((xa0, xa1, (0, 50, 100), XA), (xr0, xr1, (0, 5, 10, 15), XR)):
        hline(xa_, xb_, y_ax, **axis)
        for v in ticks:
            vline(X(v), y_ax, y_ax + 3.0, color=C.SLATEDEEP, lw=0.6, ls="-", zorder=3,
                  solid_capstyle="butt")
            T(X(v), y_ax + 8.5, "%d" % v, color=C.SLATEDEEP)
    T((xa0 + xa1) / 2.0, y_ax + 18.0, "accepted lines (count)", size=8.0)
    T((xr0 + xr1) / 2.0, y_ax + 18.0, "refused lines (count)", size=8.0)
    assert y_ax + 18.0 + 4.6 <= H - 0.5, (y_ax, H)

    note = ("Parity between two software", "implementations, not a hardware",
            "test: ReplyTx, firmware.ino,", "pca9685.cpp and physical timing",
            "are not replayed.")
    w_note = max(C.layout_width(s) for s in note) + 2 * 0.38 * 7.0
    assert W - 4.0 - w_note >= xr1 + 26.0, (W - 4.0 - w_note)
    # frame (pad 0.38 x 7 pt plus the stroke) stays >= 1 pt inside the canvas
    C.honesty_note(ax, W - 4.0, 4.0, "\n".join(note), ha="right", va="bottom")
    return fig


if __name__ == "__main__":
    C.finish(build, STEM)
