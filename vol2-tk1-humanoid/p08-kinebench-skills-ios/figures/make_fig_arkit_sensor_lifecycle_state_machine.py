"""Figure: ARKit session lifecycle state machine of ios/TK1Face/SensorsState.swift (T2).

A schematic of code, not of data. Every state, guard and constant below is read
from SensorsState.swift. The pure ``SensorsState`` struct (lines 1-187) is
identical at a48b3d02 and 96587d73; the dash-dot frame marks
``SensorsController<Frame>``, the lock-guarded executor appended in 96587d73
(Round 21, review pending), which owns run(), the world UUID and the latest frame
(the same duties Sensors.swift performed at a48b3d02).

Constants (SensorsState.swift): resetWindow 0.25 s, relocalizeLimit 10 s,
maxBackoff 10 s, frameMaxAge 0.2 s, frameSkew 0.02 s. The app was never built for
or run on an iPhone; the pure logic runs in macOS unit tests.
"""

from __future__ import annotations

import _p08_common as C

C.setup_style()

STEM = "fig_arkit_sensor_lifecycle_state_machine"

# Every printed constant comes from data/p08_constants.json (extract_p08_constants.py
# reads it from SensorsState.swift at a48b3d02 and 96587d73); nothing is hand-typed.
K = "ios.SensorsState."
RS, RL, MB = C.const(K + "resetWindow"), C.const(K + "relocalizeLimit"), C.const(K + "maxBackoff")
FMA, FSK = C.const(K + "frameMaxAge"), C.const(K + "frameSkew")
for _k in ("resetWindow", "relocalizeLimit", "maxBackoff"):
    assert C.const(K + "r21." + _k) == C.const(K + _k), "SensorsState.%s changed in R21" % _k
assert C.const(K + "backoff_rule") == "min(Self.maxBackoff, pow(2.0, Double(failureCount - 1)))"
assert C.const("kb.phone.FRAME_MAX_AGE") == FMA and C.const("kb.phone.FRAME_SKEW") == FSK


def _g(v):
    return "%g" % v


RESET_WINDOW = "%s s" % _g(RS)                                            # 0.25 s
RELOCALIZE_LIMIT = "%s s" % _g(RL)                                        # 10 s
BACKOFF = "%s s" % ", ".join(_g(min(MB, 2.0 ** (n - 1))) for n in range(1, 6))   # 1, 2, 4, 8, 10 s
assert min(MB, 2.0 ** 5) == MB, "the backoff list must reach the cap by n = 5"
FRESH = "[\u2212%s, %s] s" % (_g(FSK), _g(FMA))                           # [-0.02, 0.2] s
MIN_RULE = "min(%s, 2\u207f\u207b\u00b9) s = %s;" % (_g(MB), BACKOFF)


def main():
    cv = C.Canvas("text", 3.30)
    W, H = cv.W, cv.H

    # --- SensorsController<Frame> standalone bar (no nested box, no monospace title, no badge pills; Opus M003, M005, m016)
    barx0, barx1, bary0, bary1 = 20.0, W - 20.0, 205.0, 232.0
    bar_mid = (bary0 + bary1) / 2.0
    cv.rect(barx0, bary0, barx1 - barx0, bary1 - bary0, fc=C.TINT, ec=C.SLATEDEEP, lw=0.75, r=3.0, z=3)
    cv.runs((barx0 + barx1) / 2.0, 221.0, [
        ("SensorsController<Frame>", {"mono": True, "weight": "bold"}),
        ("  (96587d73, @unchecked Sendable, NSLock)", {"color": C.SLATEDEEP})], ha="center")
    cv.runs((barx0 + barx1) / 2.0, 210.5, [
        ("start / restart:  ", {"color": C.SLATEDEEP}),
        ("run()", {"mono": True}),
        ("  new world UUID, latest frame cleared", {})], ha="center")

    # --- active-session superstate ----------------------------------------------------
    cx0, cy0, cx1, cy1 = 14.0, 126.0, W - 14.0, 198.0
    cv.rect(cx0, cy0, cx1 - cx0, cy1 - cy0, fc=C.mix(C.SLATE, 0.05), ec=C.SLATE, lw=0.6, r=5.0, z=1)

    ny, nh = 133.0, 48.0
    w_await, w_run, w_reloc, inset = 64.0, 58.0, 62.0, 7.0
    x_await = cx0 + inset
    x_reloc = cx1 - inset - w_reloc
    gap2 = 47.2                                   # running <-> relocalizing
    x_run = x_reloc - gap2 - w_run
    gap1 = x_run - (x_await + w_await)            # awaiting reset -> running
    node = dict(role="ios", title_size=C.LABEL, leading=8.2)
    cv.node(x_await, ny, w_await, nh, "awaiting reset", ["pre-reset", "frames", "discarded"], lw=0.8, **node)
    cv.node(x_run, ny, w_run, nh, "running", ["frames", "accepted;", "failure count", "reset to 0"],
            lw=1.3, **node)
    cv.node(x_reloc, ny, w_reloc, nh, "relocalizing", ["frames", "accepted;", "timed against",
                                                        "the %s limit" % RELOCALIZE_LIMIT], lw=0.8, **node)

    ymid = ny + nh / 2.0
    a_r, r_l, r_r, l_l = x_await + w_await, x_run, x_run + w_run, x_reloc
    cv.arrow([(a_r, ymid), (r_l, ymid)], lw=0.7)
    g1 = (a_r + r_l) / 2.0
    cv.text(g1, ymid + 3.2, "\u2265 %s" % RESET_WINDOW, ha="center")
    cv.text(g1, ymid - 9.0, "or tracking not", ha="center", color=C.SLATEDEEP)
    cv.text(g1, ymid - 17.0, "yet initialized", ha="center", color=C.SLATEDEEP)
    assert max(cv.tw("or tracking not"), cv.tw("yet initialized")) + 6.0 < gap1
    cv.arrow([(r_r, ymid + 6.0), (l_l, ymid + 6.0)], lw=0.7)
    g2 = (r_r + l_l) / 2.0
    cv.text(g2, ymid + 10.5, "relocalizing", ha="center")
    cv.arrow([(l_l, ymid - 6.0), (r_r, ymid - 6.0)], lw=0.7)
    cv.text(g2, ymid - 16.0, "recovered", ha="center")
    assert cv.tw("relocalizing") + 6.0 < gap2

    # run() -> awaiting reset ; relocalizing (> 10 s) -> run()
    x_in = x_await + 14.0
    cv.arrow([(x_in, bary0), (x_in, ny + nh)], lw=0.8)
    cv.text(x_in + 5.0, 188.6, "active session: foreground and not interrupted", color=C.SLATEDEEP)
    x_up = x_reloc + w_reloc - 16.0
    cv.arrow([(x_up, ny + nh), (x_up, bary0)], lw=0.8)
    cv.text(x_up - 3.5, 188.6, "> %s" % RELOCALIZE_LIMIT, ha="right")

    # --- lower states -------------------------------------------------------------------
    ly, lh = 52.0, 46.0
    ix0, iw = 18.0, 136.0
    fx0, fw = W - 18.0 - 136.0, 136.0
    low = dict(role="ios", lw=0.8, title_size=C.LABEL, leading=8.3)
    cv.node(ix0, ly, iw, lh, "interrupted",
            ["camera interruption or app", "backgrounded: frames refused,", "latest frame cleared, any",
             "scheduled retry cancelled"], **low)
    cv.node(fx0, ly, fw, lh, "failed",
            ["ARSession error, from any state;", "n-th failure retries after",
             MIN_RULE, "deferred while backgrounded"], **low)

    # Superstate <-> interrupted / failed (labels sit right of their arrows).
    gy0, gy1 = ly + lh, cy0
    l1, l2 = gy0 + 15.6, gy0 + 7.6
    x_dn, x_res, x_fail = 64.0, 126.0, 198.0
    cv.arrow([(x_dn, gy1), (x_dn, gy0)], lw=0.7)
    cv.text(x_dn + 3.5, l1, "interruption")
    cv.text(x_dn + 3.5, l2, "or background")
    cv.arrow([(x_res, gy0), (x_res, gy1)], lw=0.7)
    cv.text(x_res + 3.5, l1, "ended, nothing")
    cv.text(x_res + 3.5, l2, "pending: resume")
    cv.arrow([(x_fail, gy1), (x_fail, gy0)], lw=0.7)
    cv.text(x_fail + 3.5, gy0 + 11.6, "didFail()", mono=True)

    # Restart channels around the superstate into run().
    yl = ly + lh / 2.0
    xl, xr = 7.0, W - 7.0
    cv.arrow([(ix0, yl), (xl, yl), (xl, bar_mid), (barx0, bar_mid)], lw=0.8, r=4.0)
    cv.text(xl + 3.5, l1, "ended, restart")
    cv.text(xl + 3.5, l2, "pending")
    cv.arrow([(fx0 + fw, yl), (xr, yl), (xr, bar_mid), (barx1, bar_mid)], lw=0.8, r=4.0)
    cv.text(xr - 3.5, l1, "retry timer, or", ha="right")
    cv.text(xr - 3.5, l2, "back in foreground", ha="right")

    # --- output gates (compact state predicates; full narrative in caption) ------------
    gx0, gyb, gx1, gyt = 3.0, 4.0, W - 3.0, 42.0
    cv.rect(gx0, gyb, gx1 - gx0, gyt - gyb, fc=C.PAPER, ec=C.SLATEDEEP, lw=0.6, r=3.0, z=1)
    cv.text(9.0, gyt - 11.0, "Output gates", weight="bold")
    cv.runs(9.0, gyt - 20.8, [("captureIfFresh", {"mono": True}),
                              (": age in %s, finite (else stale)" % FRESH, {})])
    cv.runs(9.0, gyt - 30.4, [("allowsDepth", {"mono": True}), (": tracking not in {", {}),
                              (".notAvailable", {"mono": True}), (", ", {}), (".initializing", {"mono": True}), ("}", {})])

    C.save(cv.fig, STEM)
    write_provenance(W, H)
    print("wrote %s (%.2f x %.2f in)" % (STEM, W / 72.0, H / 72.0))


def write_provenance(W, H):
    commits = C.load_json("p08_constants.json")["commits"]
    path = "ios/TK1Face/SensorsState.swift"
    at21 = "%s@%s" % (path, commits["kb_r21"]["sha"][:8])
    C.write_provenance(STEM, {
        "figure": STEM,
        "tex": "sections/06_appendix.tex (figure, width=\\linewidth)",
        "size_in": [round(W / 72.0, 2), round(H / 72.0, 2)],
        "tier": "T2 (repository-documented); schematic of ios/TK1Face/SensorsState.swift at 96587d73 (T1 iPhoneOS typechecked)",
        "badges": [],
        "command": "python3 -B make_fig_arkit_sensor_lifecycle_state_machine.py",
        "sources": [
            {"repo": "tk1 robot, KineBench/iOS branch", "commit": commits["kb_r21"]["sha"],
             "path": path, "lines": "1-328",
             "role": "SensorsState FSM and SensorsController<Frame> wrapper at 96587d73"},
        ],
        "printed_values": [
            {"text": "\u2265 %s or tracking not yet initialized" % RESET_WINDOW, "source": at21 + ":158-186"},
            {"text": "relocalizing / recovered; > %s back to run()" % RELOCALIZE_LIMIT, "source": at21 + ":158-186"},
            {"text": "failed: n-th failure retries after " + MIN_RULE.rstrip(";"), "source": at21 + ":141-156"},
            {"text": "captureIfFresh / allowsDepth output gates", "source": at21 + ":54-76"},
        ],
        "simplifications": [
            "Tracking cases .limitedOther and .normal are drawn as running; .relocalizing is drawn explicitly.",
        ],
        "discrepancies_with_tex": [],
    })


if __name__ == "__main__":
    main()
