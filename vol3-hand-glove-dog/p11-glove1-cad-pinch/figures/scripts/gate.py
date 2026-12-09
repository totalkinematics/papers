"""Fail-closed validation gate for the tk2026p11 clearance figures (sections/06 l.24).

Stage `witness` (before any sweep): at every recorded witness and every revision, python-fcl d_links /
d_all through the p11sweep evaluator, Scene.pinch entries, exact re-certification, and reproduction of
the witness middle abduction by bisection. Checks against the recorded values; writes
data/witnesses.json and data/gate_log.json (stage witness). Exit 1 on any failure.

Stage `slices` (after p11sweep.py all): every R12 panel argmin (refined) must sit at or above the
full-domain R12 minima of Table tab:floors_and_r12_minima (2.621 M / 4.014 L links; 2.165 M / 2.589 L
all-arm). Adds stage slices to data/gate_log.json. Exit 1 on any failure.

    python3 -B figures/scripts/gate.py witness
    python3 -B figures/scripts/gate.py slices
"""
import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p11common as pc  # noqa: E402

GATE_LOG = pc.DATADIR / "gate_log.json"
WITNESS_JSON = pc.DATADIR / "witnesses.json"
TOL_MM = 0.03  # sections/06 l.24
TOL_ABD_DEG = 0.01

# Recorded values (sections/05 l.21, l.25, l.45-46, l.55, l.69; sections/06 l.24, l.55-67; sections/09 l.24-31)
EXPECT_PINCH_R11 = {  # Scene.pinch body pair and rounded clearance at R11 (sections/06 l.24)
    "r11_M_F4_min": ("ring_link1", "middle_middle", 0.56),
    "r11_M_F4_simple": ("ring_link1", "middle_middle", 1.24),
    "r11_M_F1_min": ("index_link2", "middle_middle", 0.65),
    "r11_L_F1_min": ("index_link2", "middle_middle", 1.99),
}
EXPECT_4DP_R11 = {"r11_M_F4_min": 0.5618, "r11_M_F1_min": 0.6452, "r11_L_F1_min": 1.9938}
EXPECT_R10 = {  # (FCL, exact, body, segment)
    "r10_M_F4_es": (1.5669, 1.5944, "ring_link1", "middle_proximal"),
    "r10_M_F1_es": (1.8009, 1.8276, "index_link2", "middle_middle"),
}
EXPECT_R12 = {  # tilted barrel (R12), item
    "r12_M_F4_barrel": (3.2489, "ring_link2_barrel", "middle_middle"),
    "r12_M_F4_pip30": (2.9874, "ring_link2_barrel", "middle_middle"),
}
EXPECT_R12_UNTILTED = {"r12_M_F4_barrel": 1.81}
R12_DOMAIN_MIN = {"M": {"links": 2.621, "all": 2.165}, "L": {"links": 4.014, "all": 2.589}}
BISECT_WITNESSES = ("r11_M_F4_min", "r11_M_F1_min", "r11_L_F1_min")


def worker(rev):
    import numpy as np
    import p11sweep as SW
    out = {"rev": rev, "commit": pc.COMMITS[rev], "witnesses": {}}
    evs = {}
    for name, W in SW.WITNESSES.items():
        size, fam = W["size"], W["fam"]
        F = SW.FAMILIES[fam]
        if size not in evs:
            evs[size] = SW.Evaluator(rev, size)
        ev = evs[size]
        q = dict(W["q"])
        rec = {"hand_gap": float(ev.C.hand_gap(size, q)), "status": SW.STATUS[ev.classify(q)]}
        r = ev.dist(q, F["flex"], F["nb"], data=True)
        rec["fcl"] = {k: r[k] for k in ("d_links", "link_item", "link_seg", "d_ball", "ball_seg", "d_all")}
        rec["fcl"]["link_points"] = r.get("link_points")
        ex = ev.exact(q, F["flex"], F["nb"])
        rec["exact"] = {k: ex[k] for k in ("d_links", "link_item", "link_seg", "d_ball", "d_all")}
        rec["exact"]["rows"] = ex["rows"]
        rec["pinch"] = [[a, b, d] for a, b, d in ev.scene.pinch(q)]
        if name.startswith("r12_") and ev.has_tilt:
            ru = ev.dist(q, F["flex"], F["nb"], barrel_local=np.eye(4))
            rec["fcl_untilted_barrel"] = {"d_links": ru["d_links"], "link_item": ru["link_item"], "link_seg": ru["link_seg"]}
            bar_u = None
            hmgr, _ = ev._set_nb(q, F["nb"])
            ev.scene.pose(q)
            bar_u = float(hmgr.min_distance_single(ev.scene._finger_link2_barrel, ev.scene._last_frames["ring_link2"]))
            rec["fcl_untilted_barrel"]["barrel_only"] = bar_u
        if name in BISECT_WITNESSES:
            base = {k: v for k, v in q.items() if k != "%s_abd" % F["nb"]}
            base.setdefault("%s_abd" % F["other"], F["other_abd"])
            a, n = ev.bisect_nb(base, F["nb"], F["nb_sign"])
            rec["bisect"] = {"recorded": q["%s_abd" % F["nb"]], "reproduced": a, "halvings": n, "tol_deg": SW.BISECT_TOL}
        out["witnesses"][name] = rec
        print(rev, name, "fcl %.4f (%s/%s) exact %.4f status %s" % (
            r["d_links"], r["link_item"], r["link_seg"], ex["d_links"], rec["status"]), flush=True)
    out["backend"] = {"distance": "python-fcl via trimesh.collision.CollisionManager.min_distance_single",
                      "tools": pc.tool_versions()}
    pc.dump_json(pc.DATADIR / ("witness_%s.json" % rev), out)


def stage_witness():
    procs = []
    for rev in ("r10", "r11", "r12"):
        procs.append(subprocess.Popen([sys.executable, "-B", __file__, "worker", rev], env=os.environ.copy()))
    rcs = [p.wait() for p in procs]
    if any(rcs):
        raise SystemExit("a witness worker failed: %s" % rcs)
    import p11sweep as SW
    per = {rev: json.loads((pc.DATADIR / ("witness_%s.json" % rev)).read_text()) for rev in ("r10", "r11", "r12")}
    checks = []

    def check(name, ok, got, want, note=""):
        checks.append({"check": name, "pass": bool(ok), "got": got, "want": want, "note": note})

    w11 = per["r11"]["witnesses"]
    for name, (part, hand, val) in EXPECT_PINCH_R11.items():
        pin = [e for e in w11[name]["pinch"] if e[0] == part and e[1] == hand]
        check("R11 Scene.pinch %s %s-%s" % (name, part, hand), pin and abs(pin[0][2] - val) < 1e-9,
              pin[0] if pin else None, [part, hand, val])
        f = w11[name]["fcl"]
        check("R11 evaluator pair and rounding %s" % name,
              f["link_item"] == part and f["link_seg"] == hand and round(f["d_links"], 2) == val,
              [f["link_item"], f["link_seg"], round(f["d_links"], 4)], [part, hand, val])
    for name, val in EXPECT_4DP_R11.items():
        f = w11[name]["fcl"]["d_links"]
        e = w11[name]["exact"]["d_links"]
        check("R11 four-decimal localisation %s (FCL)" % name, abs(f - val) <= TOL_MM, round(f, 4), val,
              "exact %.4f" % e)
        check("R11 exact >= FCL %s" % name, e >= f - 1e-6 and e - f <= TOL_MM, round(e - f, 4), "0 <= exact-FCL <= 0.03")
    for name in BISECT_WITNESSES:
        b = w11[name]["bisect"]
        check("bisection reproduces middle abd %s" % name, abs(b["reproduced"] - b["recorded"]) <= TOL_ABD_DEG,
              round(b["reproduced"], 5), b["recorded"], "tolerance %.2f deg" % TOL_ABD_DEG)
    w10 = per["r10"]["witnesses"]
    for name, (fv, ev_, part, hand) in EXPECT_R10.items():
        f, e = w10[name]["fcl"], w10[name]["exact"]
        check("R10 %s FCL" % name, abs(f["d_links"] - fv) <= 5e-4 and f["link_item"] == part and f["link_seg"] == hand,
              [f["link_item"], f["link_seg"], round(f["d_links"], 4)], [part, hand, fv])
        check("R10 %s exact" % name, abs(e["d_links"] - ev_) <= 5e-3, round(e["d_links"], 4), ev_,
              "independent numpy capsule-to-triangle solver; recorded exact solver may differ in the 3rd decimal")
    w12 = per["r12"]["witnesses"]
    for name, (val, part, hand) in EXPECT_R12.items():
        f = w12[name]["fcl"]
        check("R12 %s tilted barrel" % name, abs(f["d_links"] - val) <= 5e-4 and f["link_item"] == part and f["link_seg"] == hand,
              [f["link_item"], f["link_seg"], round(f["d_links"], 4)], [part, hand, val])
    for name, val in EXPECT_R12_UNTILTED.items():
        u = w12[name]["fcl_untilted_barrel"]["barrel_only"]
        check("R12 %s untilted barrel" % name, round(u, 2) == val, round(u, 4), val)
    for name in ("r12_M_F4_barrel", "r12_M_F4_pip30"):
        check("R12 %s admissible" % name, w12[name]["status"] == "ok", w12[name]["status"], "ok")

    witnesses = {}
    for name, W in SW.WITNESSES.items():
        witnesses[name] = {"label": W["label"], "size": W["size"], "family": W["fam"], "q": W["q"], "source": W["src"],
                           "by_revision": {}}
        for rev in ("r10", "r11", "r12"):
            r = per[rev]["witnesses"][name]
            witnesses[name]["by_revision"][rev] = {
                "commit": pc.COMMITS[rev], "status": r["status"], "hand_gap": round(r["hand_gap"], 5),
                "d_links_fcl": round(r["fcl"]["d_links"], 4), "link_item": r["fcl"]["link_item"],
                "link_seg": r["fcl"]["link_seg"], "d_all_fcl": round(r["fcl"]["d_all"], 4),
                "d_links_exact": round(r["exact"]["d_links"], 4), "d_all_exact": round(r["exact"]["d_all"], 4),
                "exact_item": r["exact"]["link_item"], "exact_seg": r["exact"]["link_seg"],
                "link_points_fcl": r["fcl"]["link_points"],
                "pinch_on_neighbour": [e for e in r["pinch"] if e[1].startswith(SW.FAMILIES[W["fam"]]["nb"])],
                **({"untilted_barrel_fcl": round(r["fcl_untilted_barrel"]["barrel_only"], 4)} if "fcl_untilted_barrel" in r else {}),
                **({"bisect": r["bisect"]} if "bisect" in r else {}),
            }
    passed = all(c["pass"] for c in checks)
    pc.dump_json(WITNESS_JSON, {"schema": "tk-p11-witnesses/1", "commits": pc.COMMITS,
                                "definition": "d_links / d_all as test_clash._min_arm_pinch (R12 l.424-450); exact = numpy "
                                              "capsule-to-triangle, capsule-to-ball and capsule-to-cylinder distances",
                                "backend": per["r11"]["backend"], "witnesses": witnesses})
    log = json.loads(GATE_LOG.read_text()) if GATE_LOG.exists() else {}
    log["witness"] = {"pass": passed, "checks": checks, "tolerances": {"mm": TOL_MM, "abd_deg": TOL_ABD_DEG}}
    pc.dump_json(GATE_LOG, log)
    for c in checks:
        print("%s  %s  got %s want %s %s" % ("PASS" if c["pass"] else "FAIL", c["check"], c["got"], c["want"], c["note"]))
    if not passed:
        raise SystemExit("gate (witness stage) FAILED")
    print("gate witness stage passed (%d checks)" % len(checks))


def stage_slices():
    import p11sweep as SW
    checks = []
    for p in sorted(SW.SWEEPDIR.glob("r12_*.json")):
        meta = json.loads(p.read_text())
        ref = meta.get("refined")
        size = meta["size"]
        if not ref:
            checks.append({"check": p.stem, "pass": False, "got": None, "want": "refined argmin"})
            continue
        on_slice = meta["nb_mcp"] == -10 and meta["nb_pip"] == 0
        lim = R12_DOMAIN_MIN[size]
        for key, val in (("links", min(ref["d_links_fcl"], meta["grid_min"]["d_links"])),
                         ("all", meta["grid_min_all"]["d_all"])):
            ok = val >= lim[key] - 1e-9
            checks.append({"check": "%s %s slice min >= domain min" % (p.stem, key), "pass": bool(ok),
                           "got": round(val, 4), "want": ">= %.3f" % lim[key],
                           "note": "witness slice" if on_slice else "neighbour-posture slice"})
    passed = bool(checks) and all(c["pass"] for c in checks)
    log = json.loads(GATE_LOG.read_text()) if GATE_LOG.exists() else {}
    log["slices"] = {"pass": passed, "checks": checks, "domain_minima": R12_DOMAIN_MIN,
                     "source": "sections/06 Table tab:floors_and_r12_minima (l.55-67)"}
    pc.dump_json(GATE_LOG, log)
    for c in checks:
        print("%s  %s  got %s want %s" % ("PASS" if c["pass"] else "FAIL", c["check"], c["got"], c["want"]))
    if not passed:
        raise SystemExit("gate (slices stage) FAILED")
    print("gate slices stage passed (%d checks)" % len(checks))


def require(stage):
    """Figure scripts call this before plotting: refuse to draw unless the gate stage passed."""
    if not GATE_LOG.exists():
        raise SystemExit("run figures/scripts/gate.py %s first" % stage)
    log = json.loads(GATE_LOG.read_text())
    if not log.get(stage, {}).get("pass"):
        raise SystemExit("gate stage %s has not passed; refusing to plot" % stage)
    return log


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "worker":
        worker(sys.argv[2])
    elif len(sys.argv) >= 2 and sys.argv[1] == "slices":
        stage_slices()
    else:
        stage_witness()
