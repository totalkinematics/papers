"""Figure 10: logging replay of the committed causal-acknowledgement fuzzer.

Data: figures/data/fig06_seed0.csv, figures/data/fig06_seed10000.csv and
figures/data/fig06_replay.json, written by figures/src/fig06_replay.py from the
pinned dog1 commit.

Panels (a) and (b) show default seed 0 and saturate seed 10000 without internal
chart titles (described in the caption); vertical lane spacing keeps adjacent
y-ticks cleanly separated.
"""

from __future__ import annotations

import csv
import json
import math

import numpy as np

import _p14common as pc

tk = pc.setup()

STEM = "fig10_causal_ack_fuzz_trace"
SEEDS = (0, 10000)
N_STEPS = 220
X_POST0 = N_STEPS + 5.0
X_POST_PITCH = 5.0
X_MAX = N_STEPS + 26.0
X_MIN = -2.0

C = pc.C
INK, SLATEDEEP, SLATE, HAIR, GRID = pc.INK, pc.SLATEDEEP, pc.SLATE, pc.HAIR, pc.GRID


def load_summary():
    path = pc.DATA_DIR / "fig06_replay.json"
    s = json.loads(path.read_text(encoding="utf-8"))
    gate = s["equality_gate"]
    if (s["verbatim_check"] != "pass" or s["pytest_exit_code"] != 0
            or gate["final_rng_state_sha256_match"] != 160 or gate["seeds"] != 160
            or s["assertions"]["violations"] != 0 or s["pin"] != pc.PIN_FULL):
        raise SystemExit("fig06_replay.json does not record a passing equality gate")
    for seed in SEEDS:
        tr = s["traces"][str(seed)]
        csv_path = pc.PAPER_DIR / tr["csv"]
        if pc.sha256(csv_path) != tr["csv_sha256"]:
            raise SystemExit("%s changed after the replay" % csv_path.name)
        if tr["steps"] != N_STEPS:
            raise SystemExit("seed %d has %d steps" % (seed, tr["steps"]))
    return s


def load_trace(seed):
    rows = list(csv.DictReader((pc.DATA_DIR / ("fig06_seed%d.csv" % seed)).open(encoding="utf-8")))
    main = [r for r in rows if int(r["step"]) < N_STEPS]
    post = [r for r in rows if int(r["step"]) >= N_STEPS]
    states = [r for r in main if r["kind"] == "state"]
    if len(states) != N_STEPS:
        raise SystemExit("seed %d: %d step states" % (seed, len(states)))

    def num(v):
        return float(v) if v != "" else math.nan

    tr = {"seed": seed}
    x_state = [0.0] + [int(r["step"]) + 1.0 for r in states]
    applied = [math.nan] + [num(r["cmd_applied_u"]) if r["cmd_applied_valid"] == "1" else math.nan
                            for r in states]
    ack = [math.nan] + [num(r["cmd_ack"]) for r in states]
    quar = [0.0] + [num(r["quarantine_cmd"]) for r in states]
    t_end = [0.0] + [float(r["t_s"]) for r in states]

    x_post, xp = [], X_POST0
    post_alloc_x = []
    for r in post:
        if r["kind"] == "state_final":
            x_post.append((xp, r))
            xp += X_POST_PITCH
        elif r["kind"] == "alloc":
            post_alloc_x.append((xp, r))
    for x, r in x_post:
        x_state.append(x)
        applied.append(num(r["cmd_applied_u"]) if r["cmd_applied_valid"] == "1" else math.nan)
        ack.append(num(r["cmd_ack"]))
        quar.append(num(r["quarantine_cmd"]))
        t_end.append(float(r["t_s"]))
    x_state.append(X_MAX)
    applied.append(applied[-1])
    ack.append(ack[-1])
    quar.append(quar[-1])
    tr.update(x_state=np.array(x_state), applied=np.array(applied), ack=np.array(ack),
              quar=np.array(quar), t_end=np.array(t_end))

    by_step: dict[int, list] = {}
    for r in main:
        if r["kind"] == "alloc" and r["ch"] == "cmd":
            by_step.setdefault(int(r["step"]), []).append(r)
    ax_, au, asent, ac = [], [], [], []
    for s, lst in by_step.items():
        n = len(lst)
        for k, r in enumerate(lst):
            ax_.append(s + (k + 0.5) / n)
            au.append(int(r["u"]))
            ac.append(int(r["cseq"]))
            asent.append(r["sent"] == "1")
    for x, r in post_alloc_x:
        if r["ch"] == "cmd":
            ax_.append(x)
            au.append(int(r["u"]))
            ac.append(int(r["cseq"]))
            asent.append(True)
    tr.update(alloc_x=np.array(ax_), alloc_u=np.array(au), alloc_c=np.array(ac),
              alloc_sent=np.array(asent, dtype=bool))
    tr["n_alloc_all"] = sum(1 for r in rows if r["kind"] == "alloc")

    s0 = sorted({int(r["step"]) + 0.5 for r in main if r["kind"] == "alloc"}
                | {x for x, r in post_alloc_x})
    tr["s0_x"] = np.array(s0)
    tr["s1_x"] = np.array([int(r["step"]) + 0.5 for r in main if r["kind"] == "S1"])
    l1 = [r for r in post if r["kind"] == "L1"]
    if len(l1) != 1:
        raise SystemExit("seed %d: expected one L1 check" % seed)
    tr["l1_x"] = x_post[-1][0]
    tr["probes"] = len(x_post) - 1

    ev = {k: [] for k in ("stall", "telemetry", "takeover", "reopen", "reboot")}
    for r in states:
        if float(r["dt_s"]) > 2.0:
            ev["stall"].append(int(r["step"]) + 0.5)
    for r in main:
        if r["kind"] in ev and r["kind"] != "stall":
            ev[r["kind"]].append(int(r["step"]) + 0.5)
    tr["events"] = {k: np.array(v) for k, v in ev.items()}

    until, active = -math.inf, []
    outage_rows = {}
    for r in main:
        if r["kind"] == "outage":
            outage_rows.setdefault(int(r["step"]), []).append(float(r["until_s"]))
    tele_steps = {int(r["step"]) for r in main if r["kind"] == "telemetry"}
    for r in states:
        s = int(r["step"])
        if s in outage_rows:
            until = outage_rows[s][-1]
        on = float(r["t_s"]) < until
        if on and s in tele_steps:
            raise SystemExit("seed %d: telemetry during an outage at step %d" % (seed, s))
        active.append(on)
    spans, start = [], None
    for s, on in enumerate(active + [False]):
        if on and start is None:
            start = s
        if not on and start is not None:
            spans.append((start, s))
            start = None
    tr["outage_spans"] = spans
    tr["t_main_end"] = float(states[-1]["t_s"])
    tr["n_telemetry"] = len(ev["telemetry"])
    tr["n_stall"] = len(ev["stall"])
    tr["published_in_loop"] = int(np.isfinite(np.array(
        [num(r["cmd_ack"]) for r in states] + [num(r["sync_ack"]) for r in states])).sum())
    return tr


XTICKS = [0, 50, 100, 150, 200]


def nice_top(vmax, n_max=2):
    for step in (5, 10, 20, 25, 50, 100, 150, 200, 250, 500):
        n = int(round(vmax / step))
        if n <= n_max and step * n >= 0.75 * vmax and n >= 1:
            return max(step * n, vmax), [step * k for k in range(n + 1)]
    raise ValueError(vmax)


def annotate_to(ax, text, xy, xytext):
    fig = ax.figure
    p0 = ax.transData.transform(xy)
    p1 = ax.transData.transform(xytext)
    k = 72.0 / fig.dpi
    return tk.tk_annotate(ax, text, xy, offset=((p1[0] - p0[0]) * k, (p1[1] - p0[1]) * k),
                          fontsize=7)


def style_lane(ax, ylim, yticks):
    ax.set_xlim(X_MIN, X_MAX)
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    ax.tick_params(axis="x", labelbottom=False, length=0)
    ax.grid(axis="y", which="major")
    ax.set_xticks(XTICKS)
    ax.spines["bottom"].set_visible(False)


def post_band(ax):
    ax.axvspan(N_STEPS + 1.0, X_MAX, facecolor=pc.TINT, edgecolor="none", zorder=0)


def draw_panel(fig, rects, tr, first):
    axes = {}
    ax = fig.add_axes(rects["u"])
    post_band(ax)
    ax.plot(tr["alloc_x"], tr["alloc_u"], linestyle="none", marker="o",
            markersize=1.9, markeredgewidth=0.0, color=C["amber"], zorder=3)
    ax.step(tr["x_state"], tr["applied"], where="post", color=C["sky"], lw=1.2,
            linestyle=(0, pc.SEQ["applied"]["dashes"]), zorder=4, solid_joinstyle="miter")
    style_lane(ax, (-9, 264), [1, 128, 255])
    if first:
        annotate_to(ax, "allocated u", (112.4, float(np.interp(112.4, tr["alloc_x"], tr["alloc_u"]))),
                    (88.0, 160.0))
        ia = int(np.searchsorted(tr["x_state"], 140.0, side="right")) - 1
        if not np.isfinite(tr["applied"][ia]):
            raise SystemExit("no applied value at the callout step")
        annotate_to(ax, "applied u", (140.0, tr["applied"][ia]), (146.0, 24.0))
    pc.label(ax, X_MAX, 1.0, "post-loop", size=7, color=SLATE, ha="right", va="bottom",
             transform=ax.get_xaxis_transform(), clip_on=False)
    axes["u"] = ax

    ax = fig.add_axes(rects["c"])
    post_band(ax)
    ax.plot(tr["alloc_x"], tr["alloc_c"], linestyle="none", marker="o", markersize=1.7,
            markeredgewidth=0.4, markerfacecolor="white", markeredgecolor=C["cobalt"], zorder=3)
    ax.step(tr["x_state"], tr["ack"], where="post", color=C["cobalt"], lw=1.2, linestyle="-",
            zorder=4, clip_on=False)
    top, ticks = nice_top(float(np.nanmax(tr["alloc_c"])))
    ytop = top * 1.6
    style_lane(ax, (0, ytop), ticks)
    i = int(np.flatnonzero(np.isfinite(tr["ack"]))[0])
    xa, ya = tr["x_state"][i], tr["ack"][i]
    if tr["published_in_loop"]:
        raise SystemExit("seed %d publishes an ack inside the loop; revise the callout" % tr["seed"])
    annotate_to(ax, "first published ack", (xa, ya), (xa - 14.0, ytop * 0.84))
    if first:
        sel = np.flatnonzero(tr["alloc_x"] < 12)
        j = int(sel[np.argmax(tr["alloc_c"][sel])])
        annotate_to(ax, "client requests", (tr["alloc_x"][j], tr["alloc_c"][j]),
                    (tr["alloc_x"][j] + 9.0, ytop * 0.84))
    axes["c"] = ax

    ax = fig.add_axes(rects["q"])
    post_band(ax)
    ax.fill_between(tr["x_state"], 0, tr["quar"], step="post", facecolor=HAIR,
                    edgecolor="none", zorder=2)
    ax.step(tr["x_state"], tr["quar"], where="post", color=SLATE, lw=0.6, linestyle="-",
            zorder=3)
    qtop, qticks = nice_top(float(np.nanmax(tr["quar"])), n_max=2)
    style_lane(ax, (0, qtop * 1.1), qticks)
    axes["q"] = ax

    ax = fig.add_axes(rects["ev"])
    post_band(ax)
    ax.set_xlim(X_MIN, X_MAX)
    n_rows = len(ROWS)
    ax.set_ylim(n_rows - 0.5, -0.5)
    ax.set_yticks([])
    ax.grid(False)
    for name in ("left", "top", "right"):
        ax.spines[name].set_visible(False)
    ax.set_xticks(XTICKS)
    for i in range(n_rows):
        ax.axhline(i, color=GRID, lw=0.4, zorder=0, linestyle=(0, (2, 2)))
    y = {name: i for i, name in enumerate(ROWS)}
    ev = tr["events"]
    tick = dict(linestyle="none", marker="|", markersize=5.0, markeredgewidth=0.7, zorder=3,
                clip_on=False)
    ax.plot(ev["stall"], [y["stall"]] * len(ev["stall"]), color=SLATEDEEP, **tick)
    ax.plot(ev["telemetry"], [y["telemetry"]] * len(ev["telemetry"]), color=INK, **tick)
    for a, b in tr["outage_spans"]:
        ax.plot([a, b], [y["outage"]] * 2, color=SLATE, lw=3.0, linestyle="-",
                solid_capstyle="butt", zorder=2)
    glyph = dict(linestyle="none", markersize=3.6, markeredgewidth=0.6, zorder=3, clip_on=False)
    ax.plot(ev["takeover"], [y["takeover"]] * len(ev["takeover"]), marker="v",
            markerfacecolor="white", markeredgecolor=INK, **glyph)
    ax.plot(ev["reopen"], [y["reopen"]] * len(ev["reopen"]), marker="D",
            markerfacecolor="white", markeredgecolor=INK, **dict(glyph, markersize=3.0))
    ax.plot(ev["reboot"], [y["reboot"]] * len(ev["reboot"]), marker="x", color=INK, **glyph)
    ok = dict(linestyle="none", marker="|", markersize=5.0, markeredgewidth=0.7,
              color=C["green"], zorder=3)
    ax.plot(tr["s0_x"], [y["S0"]] * len(tr["s0_x"]), **ok)
    if len(tr["s1_x"]):
        ax.plot(tr["s1_x"], [y["S1"]] * len(tr["s1_x"]), **ok)
    else:
        note = "none evaluated: no ack published in loop"
        w_pt, _ = pc.text_size_pt(fig, note, size=7, style="italic")
        x_end = 3.0 + w_pt / (ax.get_position().width * fig.get_size_inches()[0] * 72.0) \
            * (X_MAX - X_MIN)
        if x_end > N_STEPS:
            raise SystemExit("S1 note runs into the post-loop band")
        pc.label(ax, 3.0, y["S1"], note, size=7, color=SLATEDEEP, ha="left", style="italic")
    ax.plot([tr["l1_x"]], [y["L1"]], **dict(ok, markersize=6.0, markeredgewidth=1.2))
    ax.tick_params(axis="x", labelbottom=True)
    ax.set_xlabel("Fuzzer step")
    axes["ev"] = ax
    return axes


ROWS = ("stall", "telemetry", "outage", "takeover", "reopen", "reboot", "S0", "S1", "L1")
ROW_LABELS = {
    "stall": "Stall > 2 s",
    "telemetry": "Telemetry frame",
    "outage": "Downlink outage",
    "takeover": "Driver takeover",
    "reopen": "Link reopen",
    "reboot": "Teensy reboot",
    "S0": "S0  wire seq valid",
    "S1": "S1  no fabricated ack",
    "L1": "L1  post-drain liveness",
}


def main():
    load_summary()
    pc.require_in_tex("\\tkpath{tests/test_pi.py}:2620", "seed~0", "seed~10000",
                      "\\num{220} steps each", "\\num{160}")
    traces = [load_trace(seed) for seed in SEEDS]

    W, H = tk.WIDE_WIDTH_IN, 3.84
    fig, ax0 = tk.tk_figure("wide", height=H)
    fig.set_layout_engine("none")
    ax0.remove()

    left_lab = 1.36
    gap = 0.40
    right = 0.06
    pw = (W - left_lab - gap - right) / 2.0
    top = H - 0.24
    lanes = (("u", 0.78), ("c", 0.48), ("q", 0.40))
    vgap = 0.15       # generous inter-lane gap prevents tick '0' / '200' crowding
    ev_h = 9 * 0.112
    rects_y = {}
    y = top
    for name, h in lanes:
        y -= h
        rects_y[name] = (y, h)
        y -= vgap
    rects_y["ev"] = (y - ev_h, ev_h)

    all_axes = []
    for col, (tr, seed) in enumerate(zip(traces, SEEDS)):
        x0 = left_lab + col * (pw + gap)
        rects = {k: (x0 / W, yy / H, pw / W, hh / H) for k, (yy, hh) in rects_y.items()}
        axes = draw_panel(fig, rects, tr, col == 0)
        all_axes.append(axes)
        letter = "ab"[col]
        # Panel letter only (no internal chart titles; seeds named in caption).
        tk.tk_panel_label(axes["u"], letter, dx_pt=-2.0, dy_pt=6.0)

    a = all_axes[0]
    fx = 0.06 / W
    lane_names = {"u": "Wire seq u", "c": "Client seq c", "q": "Quarantine (bytes)"}
    for k, text in lane_names.items():
        r = a[k].get_position()
        fig.text(fx, r.y0 + r.height / 2, text, ha="left", va="center", fontsize=8, color=INK)
    evp = a["ev"].get_position()
    n = len(ROWS)
    for i, name in enumerate(ROWS):
        yc = evp.y1 - (i + 0.5) / n * evp.height
        fig.text(fx, yc, ROW_LABELS[name], ha="left", va="center", fontsize=7,
                 color=INK if name in ("S0", "S1", "L1") else SLATEDEEP)

    pc.save(fig, STEM, sidecar={
        "kind": "data graphic",
        "data": ["figures/data/fig06_seed0.csv", "figures/data/fig06_seed10000.csv",
                 "figures/data/fig06_replay.json"],
        "generator": "figures/src/fig06_replay.py",
    })
    print("wrote %s (%.2f x %.2f in)" % (STEM, W, H))


if __name__ == "__main__":
    main()
