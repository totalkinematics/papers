"""Figure: torque-gate utilization of the shipped walk.onnx, leg joint by leg joint (fig_walk_eval_torque_gate_margins).

Panels (a) and (b) are the gate tools/walk_eval.py applies: for each of the 12 leg joints, the RMS and the peak of the
torque the drive applied in every physics step, divided by the gate's limits (rated torque / RATED_MARGIN and peak
torque / PEAK_MARGIN, from the anchor's spec.robot and tools.walk_eval), so 1 is the limit. The numbers are a T1
simulation rerun at the anchor (raw_materials/walk_eval_T1.json, written by dump_walk_eval_t1.py): run() for 40 s over
its six commanded segments, and carry() for 20 s with 0.5 kg in the left hand and then in the right. The open squares
are the policy before the retrain, which the repository records only in prose (T2): docs/plan.md:166 and the Torques
docstring in tools/walk_eval.py. That text names no side, so the squares sit in a row of their own. Panel (c) is the
separate static check tools/torque_check.py (a T1 solve at the anchor on the CAD inertias,
raw_materials/torque_check_T1.json): the stance hip roll's cyclic figure, static x sqrt(duty), against the RS03
standstill rating. Simulation and static solves only; no hardware exists.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import math  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402
import _diagram as D  # noqa: E402

STEM = "fig_walk_eval_torque_gate_margins"
HEIGHT = 3.125
RAW_OUT = C.RAW / "walk_eval_torque_gate_margins.json"
T1_WALK = C.RAW / "walk_eval_T1.json"
T1_STATIC = C.RAW / "torque_check_T1.json"

PAIRS = (("hip yaw", "hip_yaw"), ("hip roll", "hip_roll"), ("hip pitch", "hip_pitch"), ("knee", "knee"),
         ("ankle pitch", "ankle_pitch"), ("ankle roll", "ankle_roll"))
"""Rows top to bottom: joint type, then left over right."""

# The prior policy, as the repository's prose gives it (T2). Each needle is matched on its line at the anchor and the
# numbers are read out of the match, never typed here.
PLAN_LINE = 166
KNEE_RE = (r"the knee peaks at (?P<now>[\d.]+) N·m \(the limit is (?P<peak>\d+) / (?P<margin>[\d.]+) = (?P<limit>\d+); "
           r"the policy before it reached (?P<before>[\d.]+)\)")
ANKLE_RE = (r"with (?P<kg>[\d.]+) kg in either hand the ankle roll runs at most (?P<now>[\d.]+) N·m RMS "
            r"\(limit (?P<rated>\d+) / (?P<margin>[\d.]+) = (?P<limit>[\d.]+); before, (?P<before>[\d.]+)\)")
STEP_LINES = (127, 128)
STEP_RE = r"the knee's peak read (?P<period>[\d.]+) N·m per period against\s+(?P<step>[\d.]+) N·m per step"
TEST_LINE = 95
TEST_NEEDLE = "the old policy's 51.9 N·m knee spike"

# Layout (inches). Rows: ROW from L to R within a pair, PAIR from one pair to the next, the run marker SUB above the
# row line and the carry pair SUB below it; the prior policy's row sits GHOST_GAP under the last pair.
ROW, PAIR, SUB, GHOST_GAP = 0.135, 0.33, 0.03, 0.25
TOP_PAD, BOTTOM_PAD = 0.10, 0.11
AXES_H = TOP_PAD + 5 * PAIR + ROW + GHOST_GAP + BOTTOM_PAD
AXES_BOTTOM = 0.70
LABEL_W = 0.90
PANEL_A, PANEL_B, PANEL_W = 0.90, 2.86, 1.80
XMAX = 1.15
STATIC_LEFT, STATIC_W, STATIC_H = 5.22, 1.18, 0.66
STATIC_X = (12.7, 13.5)


def compute() -> dict:
    walk_eval = C.anchor_import("tools.walk_eval")
    robot = C.anchor_import("spec.robot")
    t1, tc = C.read_json(T1_WALK), C.read_json(T1_STATIC)
    onnx = C.PINNED["assets/policies/walk.onnx"]
    for record in (t1, tc):
        assert record["commit"] == C.ANCHOR and record["policy"]["sha256"] == onnx, "T1 record of another commit/policy"
    rated_margin, peak_margin = walk_eval.RATED_MARGIN, walk_eval.PEAK_MARGIN
    legs = robot.LEG_JOINTS
    assert len(legs) == 12
    run, carry = t1["run"], t1["carry"]
    assert run["survived"] and run["walks"] and run["torque_failures"] == [] and run["seconds"] == 40.0
    assert len(run["segments"]) == len(walk_eval.SEGMENTS) and all(seg["ok"] for seg in run["segments"])
    assert tuple(carry) == walk_eval.HANDS
    for side in walk_eval.HANDS:
        c = carry[side]
        assert c["failures"] == [] and c["kg"] == walk_eval.CARRY_KG and c["speed"] == walk_eval.LONG_SPEED
        assert c["seconds"] == 20.0

    joints = []
    for joint in legs:
        act = joint.actuator
        entry = {"joint": joint.name, "actuator": act.model, "rated_Nm": act.rated_torque, "peak_Nm": act.peak_torque,
                 "rms_limit_Nm": act.rated_torque / rated_margin, "peak_limit_Nm": act.peak_torque / peak_margin}
        for key, record in (("run", run), ("carry_left", carry["left"]), ("carry_right", carry["right"])):
            rms, peak = record["rms"][joint.name], record["peak"][joint.name]
            rms_u, peak_u = rms * rated_margin / act.rated_torque, peak * peak_margin / act.peak_torque
            # the gate's verdict restated: no failure was recorded, so every utilization sits under 1
            assert math.isfinite(rms_u) and math.isfinite(peak_u) and rms_u < 1.0 and peak_u < 1.0, (joint.name, key)
            entry[key] = {"rms_Nm": rms, "peak_Nm": peak, "rms_util": rms_u, "peak_util": peak_u}
        joints.append(entry)
    by_name = {j["joint"]: j for j in joints}

    # the prior policy (T2 prose)
    plan = C.anchor_bytes("docs/plan.md").decode("utf-8").splitlines()[PLAN_LINE - 1]
    src = C.anchor_bytes("tools/walk_eval.py").decode("utf-8").splitlines()
    test = C.anchor_bytes("tests/test_walk_eval.py").decode("utf-8").splitlines()[TEST_LINE - 1]
    knee_m, ankle_m = re.search(KNEE_RE, plan), re.search(ANKLE_RE, plan)
    step_m = re.search(STEP_RE, " ".join(src[n - 1].strip() for n in STEP_LINES))
    assert knee_m and ankle_m and step_m and TEST_NEEDLE in test
    knees = [robot.JOINT_BY_NAME[f"{s}_knee"].actuator for s in walk_eval.HANDS]
    ankles = [robot.JOINT_BY_NAME[f"{s}_ankle_roll"].actuator for s in walk_eval.HANDS]
    assert len({(a.model, a.peak_torque, a.rated_torque) for a in knees + ankles}) == 2
    knee, ankle = knees[0], ankles[0]
    # the prose's limits are the gate's: 60 / 1.2 = 50 and 5 / 1.3 = 3.85
    assert float(knee_m["peak"]) == knee.peak_torque and float(knee_m["margin"]) == peak_margin
    assert abs(float(knee_m["limit"]) - knee.peak_torque / peak_margin) < 1e-9
    assert float(ankle_m["rated"]) == ankle.rated_torque and float(ankle_m["margin"]) == rated_margin
    assert float(ankle_m["limit"]) == round(ankle.rated_torque / rated_margin, 2)
    assert float(ankle_m["kg"]) == walk_eval.CARRY_KG
    knee_before = sorted({float(step_m["step"]), float(knee_m["before"])})
    ghosts = {
        "knee_peak": {
            "Nm": knee_before,
            "peak_util": [v * peak_margin / knee.peak_torque for v in knee_before],
            "sources": [f"tools/walk_eval.py:{STEP_LINES[0]}-{STEP_LINES[1]}: {step_m.group(0)}",
                        f"docs/plan.md:{PLAN_LINE}: {knee_m.group(0)}",
                        f"tests/test_walk_eval.py:{TEST_LINE}: {TEST_NEEDLE}"],
        },
        "ankle_roll_carry_rms": {
            "Nm": float(ankle_m["before"]),
            "rms_util": float(ankle_m["before"]) * rated_margin / ankle.rated_torque,
            "sources": [f"docs/plan.md:{PLAN_LINE}: {ankle_m.group(0)}"],
        },
    }
    assert all(u > 1.0 for u in ghosts["knee_peak"]["peak_util"]) and ghosts["ankle_roll_carry_rms"]["rms_util"] > 1.0
    # what the same prose says of the shipped policy, beside the T1 rerun (reported, not asserted equal)
    knee_t1 = max(by_name[f"{s}_knee"]["run"]["peak_Nm"] for s in walk_eval.HANDS)
    ankle_t1 = max(by_name[f"{s}_ankle_roll"][k]["rms_Nm"] for s in walk_eval.HANDS
                   for k in ("carry_left", "carry_right"))
    t2_vs_t1 = {
        "knee_peak_run_Nm": {"t2_text": float(knee_m["now"]), "t1_rerun": knee_t1},
        "ankle_roll_carry_rms_max_Nm": {"t2_text_at_most": float(ankle_m["now"]), "t1_rerun": ankle_t1,
                                        "t1_within_t2_text": ankle_t1 <= float(ankle_m["now"])},
    }

    # (c) the static check, outside walk_eval
    hip = robot.JOINT_BY_NAME["right_hip_roll"]
    stall = hip.actuator.stall_torque
    meta = tc["right_hip_roll"]
    assert meta["model"] == hip.actuator.model == "RS03" and meta["stall_Nm"] == stall == meta["limit_cyclic_Nm"]
    duty = tc["duty"]
    static_rows = []
    for key in ("payload_0_5_kg", "payload_0_3_kg"):
        p = tc[key]
        cyclic = p["right_hip_roll_cyclic_Nm"]
        assert abs(cyclic - p["right_hip_roll_static_Nm"] * math.sqrt(duty)) < 1e-9
        static_rows.append({"payload_kg": p["payload_kg"], "static_Nm": p["right_hip_roll_static_Nm"],
                            "cyclic_Nm": cyclic, "verdict": "FAIL" if cyclic > stall else "pass"})
    assert [r["verdict"] for r in static_rows] == ["FAIL", "pass"] and static_rows[0]["payload_kg"] == 0.5
    listed = tc["table"]["left_hip_roll"]  # torque_check prints the bilateral pair under the left row's key
    assert listed["verdict"] == "FAIL" and tc["failing_rows"] == ["left_hip_roll"] and tc["run_exit_code"] == 1
    assert abs(listed["cyclic"] - round(static_rows[0]["cyclic_Nm"], 2)) < 1e-9 and listed["cyclic_limit"] == stall
    assert STATIC_X[0] < min(r["cyclic_Nm"] for r in static_rows) and max(r["cyclic_Nm"] for r in static_rows) < STATIC_X[1]

    return {
        "provenance": ("T1 simulation rerun of tools/walk_eval.py run() and carry() and T1 static solve of "
                       "tools/torque_check.py at the anchor; prior-policy values are T2 repository prose; no hardware"),
        "commit": C.ANCHOR,
        "policy": {"path": "assets/policies/walk.onnx", "sha256": onnx},
        "inputs": {C.paper_rel(T1_WALK): C.sha256(T1_WALK), C.paper_rel(T1_STATIC): C.sha256(T1_STATIC)},
        "gate": {"rated_margin": rated_margin, "peak_margin": peak_margin,
                 "rule": "rms * rated_margin <= rated_torque and peak * peak_margin <= peak_torque, per leg joint, "
                         "on the torque each drive applied in every physics step"},
        "run": {"seconds": run["seconds"], "segments": [s["name"] for s in run["segments"]],
                "torque_failures": run["torque_failures"]},
        "carry": {side: {"kg": carry[side]["kg"], "seconds": carry[side]["seconds"], "speed": carry[side]["speed"],
                         "failures": carry[side]["failures"]} for side in walk_eval.HANDS},
        "joints": joints,
        "prior_policy_t2": ghosts,
        "t2_text_vs_t1_rerun": t2_vs_t1,
        "static_check": {"scenario": tc["scenario"], "joint": "right_hip_roll", "code": meta["code"],
                         "actuator": meta["model"], "standstill_Nm": stall, "duty": duty, "rows": static_rows,
                         "console_row": {"key": "left_hip_roll", **listed}},
    }


def _row_y() -> dict[str, float]:
    """Row line of each leg joint (and 'prior') in the panels' inch coordinates."""
    rows = {}
    for k, (_label, key) in enumerate(PAIRS):
        for s, side in enumerate(("left", "right")):
            rows[f"{side}_{key}"] = AXES_H - TOP_PAD - k * PAIR - s * ROW
    rows["prior"] = BOTTOM_PAD
    assert abs(rows["right_ankle_roll"] - GHOST_GAP - rows["prior"]) < 1e-12
    return rows


def draw(d: dict):
    from matplotlib.patches import Rectangle

    tk = C.tk()
    P = C.palette()
    fig = D.figure(C.WIDE, HEIGHT)
    rows = _row_y()
    joints = {j["joint"]: j for j in d["joints"]}
    top = AXES_BOTTOM + AXES_H
    gate_ls = tk.linestyle_for("vermilion")

    # the row labels, shared by (a) and (b)
    lab = D.inch_axes(fig, 0.0, AXES_BOTTOM, LABEL_W, AXES_H)
    for label, key in PAIRS:
        y_l, y_r = rows[f"left_{key}"], rows[f"right_{key}"]
        D.text(lab, 0.70, (y_l + y_r) / 2.0, label, ha="right")
        D.text(lab, 0.86, y_l, "L", ha="right", color="slatedeep")
        D.text(lab, 0.86, y_r, "R", ha="right", color="slatedeep")
    D.text(lab, 0.86, rows["prior"] + 0.0625, "prior policy", ha="right")
    D.text(lab, 0.86, rows["prior"] - 0.0625, "(T2)", ha="right", color="slatedeep")

    def panel(left: float, metric: str):
        ax = D.data_axes(fig, left, AXES_BOTTOM, PANEL_W, AXES_H)
        for y in rows.values():
            ax.axhline(y, color=P["grid"], lw=0.5, ls="-", zorder=0)
        ax.axvline(1.0, color=P["vermilion"], lw=0.8, ls=gate_ls, zorder=1)
        for name, j in joints.items():
            y = rows[name]
            ax.plot([j["run"][metric]], [y + SUB], ls="none", marker="o", ms=3.4, mfc=P["cobalt"], mec=P["cobalt"],
                    mew=0.0, zorder=4, clip_on=False)
            ax.plot([j["carry_left"][metric], j["carry_right"][metric]], [y - SUB, y - SUB], color=P["amber"], lw=1.2,
                    ls="-", marker="D", ms=3.0, mfc=P["amber"], mec=P["amber"], mew=0.0, solid_capstyle="butt",
                    zorder=3, clip_on=False)
        ax.set_xlim(0.0, XMAX)
        ax.set_ylim(0.0, AXES_H)
        ax.set_xticks([0.0, 0.5, 1.0])
        ax.set_xticklabels(["0", "0.5", "1.0"])
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.grid(False)
        ax.text(1.0, AXES_H + 0.025, "gate", transform=ax.transData, ha="center", va="bottom", fontsize=7,
                color=P["slatedeep"], clip_on=False)
        return ax

    ax_a = panel(PANEL_A, "rms_util")
    ax_b = panel(PANEL_B, "peak_util")
    ax_a.set_xlabel(r"RMS utilization $1.3\,\tau_{\mathrm{RMS}}/\tau_{\mathrm{rated}}$")
    ax_b.set_xlabel(r"peak utilization $1.2\,\tau_{\mathrm{peak}}/\tau_{\mathrm{peak,spec}}$")

    # direct labels for the two series, on the hip-yaw pair where every value is small
    first, second = joints["left_hip_yaw"], joints["right_hip_yaw"]
    ax_a.annotate("40 s run", xy=(first["run"]["rms_util"], rows["left_hip_yaw"] + SUB), xytext=(5.5, 0.0),
                  textcoords="offset points", ha="left", va="center", fontsize=7, color=P["cobalt"])
    carry_end = max(second["carry_left"]["rms_util"], second["carry_right"]["rms_util"])
    ax_a.annotate("carrying 0.5 kg", xy=(carry_end, rows["right_hip_yaw"] - SUB), xytext=(5.5, 0.0),
                  textcoords="offset points", ha="left", va="center", fontsize=7, color=P["amberdeep"])

    # the prior policy (T2 prose), in its own row
    ghost = dict(ls="none", marker="s", ms=3.4, mfc=P["paper"], mec=P["slatedeep"], mew=0.8, zorder=4, clip_on=False)
    ankle = d["prior_policy_t2"]["ankle_roll_carry_rms"]
    ax_a.plot([ankle["rms_util"]], [rows["prior"]], **ghost)
    ax_a.annotate(f"ankle roll carrying, {ankle['Nm']:.2f} N\u00b7m", xy=(ankle["rms_util"], rows["prior"]),
                  xytext=(-5.5, 0.0), textcoords="offset points", ha="right", va="center", fontsize=7,
                  color=P["slatedeep"])
    knee = d["prior_policy_t2"]["knee_peak"]
    ax_b.plot(knee["peak_util"], [rows["prior"]] * 2, color=P["slatedeep"], lw=0.8, ls="-", zorder=3,
              solid_capstyle="butt", clip_on=False)
    ax_b.plot(knee["peak_util"], [rows["prior"]] * 2, **ghost)
    lo, hi = knee["Nm"]
    ax_b.annotate(f"knee, {lo:.1f}\u2013{hi:.1f} N\u00b7m", xy=(knee["peak_util"][0], rows["prior"]),
                  xytext=(-5.5, 0.0), textcoords="offset points", ha="right", va="center", fontsize=7,
                  color=P["slatedeep"])

    # (c) the static check, outside walk_eval
    sc = d["static_check"]
    ax_c = D.data_axes(fig, STATIC_LEFT, top - STATIC_H, STATIC_W, STATIC_H)
    x0, x1 = STATIC_X
    ax_c.add_patch(Rectangle((sc["standstill_Nm"], 0.0), x1 - sc["standstill_Nm"], STATIC_H, facecolor=P["paper"],
                             edgecolor=P["slate"], lw=0.0, hatch="//////", zorder=0))
    ax_c.axvline(sc["standstill_Nm"], color=P["vermilion"], lw=0.8, ls=gate_ls, zorder=1)
    static_y = {0.5: 0.43, 0.3: 0.19}
    knock = dict(boxstyle="square,pad=0.12", facecolor=P["paper"], edgecolor="none")
    for r in sc["rows"]:
        y = static_y[r["payload_kg"]]
        ax_c.axhline(y, color=P["grid"], lw=0.5, ls="-", zorder=0.5)
        ax_c.plot([r["cyclic_Nm"]], [y], ls="none", marker="o", ms=3.8, mfc=P["ink"], mec=P["paper"], mew=0.8,
                  zorder=4, clip_on=False)
        fail = r["verdict"] == "FAIL"
        ax_c.annotate(f"{r['cyclic_Nm']:.2f}", xy=(r["cyclic_Nm"], y), xytext=(5.0 if fail else -5.0, 0.0),
                      textcoords="offset points", ha="left" if fail else "right", va="center", fontsize=7,
                      color=P["ink"], bbox=knock if fail else None, zorder=5)
    ax_c.text((sc["standstill_Nm"] + x1) / 2.0, 0.60, "FAIL", ha="center", va="center", fontsize=7, color=P["ink"],
              fontweight="bold", bbox=knock, zorder=5)
    ax_c.text((x0 + sc["standstill_Nm"]) / 2.0, 0.60, "pass", ha="center", va="center", fontsize=7,
              color=P["slatedeep"], zorder=5)
    ax_c.set_xlim(x0, x1)
    ax_c.set_ylim(0.0, STATIC_H)
    ax_c.set_xticks([12.8, 13.0, 13.2, 13.4])
    ax_c.set_xticklabels(["12.8", "13.0", "13.2", "13.4"])
    ax_c.set_yticks([])
    ax_c.spines["left"].set_visible(False)
    ax_c.grid(False)
    ax_c.set_xlabel("cyclic torque (N\u00b7m)")
    ax_c.text(sc["standstill_Nm"], STATIC_H + 0.025, f"{sc['actuator']} standstill {sc['standstill_Nm']:.2f}",
              transform=ax_c.transData, ha="center", va="bottom", fontsize=7, color=P["slatedeep"], clip_on=False)
    side = D.inch_axes(fig, 4.80, 0.75, C.WIDE - 4.80, top - 0.75)
    for r in sc["rows"]:
        D.text(side, 5.17 - 4.80, static_y[r["payload_kg"]] + (top - STATIC_H) - 0.75, f"{r['payload_kg']:.1f} kg",
               ha="right")
    p5 = sc["rows"][0]
    notes = ("T1 static solve, CAD inertias", "stance hip roll (right leg),", "load in the left hand",
             f"cyclic = static \u00d7 \u221a{sc['duty']:g};", f"{p5['static_Nm']:.2f} N\u00b7m static at {p5['payload_kg']:g} kg",
             "tools/torque_check.py,", "outside the walk_eval gate")
    for k, line in enumerate(notes):
        D.text(side, 0.06, (top - 0.75) - STATIC_H - 0.50 - 0.13 * k, line, ha="left", va="baseline",
               color="slate" if k else "slatedeep")

    # provenance tags and the footnote
    head = D.inch_axes(fig, 0.0, top, C.WIDE, HEIGHT - top)
    for x in (PANEL_A, PANEL_B):
        D.text(head, x, 0.025, f"T1 simulation rerun, {C.ANCHOR[:7]}", ha="left", va="bottom", color="slate")
    foot = D.inch_axes(fig, 0.0, 0.0, C.WIDE, 0.32)
    lines = (
        "Amber pair: carry() with 0.5 kg in the left hand and in the right, 20 s each at 0.3 m/s; walk.onnx "
        f"{d['policy']['sha256'][:7]}.",
        "Open squares: the prior policy in the repository's text (T2: docs/plan.md:166, tools/walk_eval.py:127\u2013128); "
        "no side is named.",
    )
    for k, line in enumerate(lines):
        D.text(foot, 0.012, 0.19 - 0.13 * k, line, ha="left", va="baseline", color="slate")
    for left_in, letter in ((0.012, "a"), (PANEL_B - 0.13, "b"), (4.86, "c")):
        D.panel_letter(fig, left_in, top + 0.012, letter)
    D.report_layout(fig, STEM)
    return fig


def main() -> list[Path]:
    C.tk()
    data = compute()
    C.write_json(RAW_OUT, data)
    C.assert_all_from_anchor()
    return C.save(draw(data), STEM)


if __name__ == "__main__":
    for path in main():
        print(C.paper_rel(path))
